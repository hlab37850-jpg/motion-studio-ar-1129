import json, re, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from .project import Project, FORMATS
from . import audio as A

def verify(project, video=None, scale=1.0):
    p = Project(project)
    v = Path(video) if video else p.build / "video.mp4"
    res, ok = [], True
    warnings = []
    audio_balance = {}
    def chk(name, cond, detail=""):
        nonlocal ok
        passed = bool(cond)
        ok &= passed
        res.append({"passed": passed, "name": name, "detail": str(detail or "")})
    if not v.exists():
        return False, [("❌", "الملف موجود", str(v))]
    data = json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(v)],
                                     capture_output=True, text=True, check=True).stdout)
    vs = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    if not vs:
        return False, [("❌", "مسار الفيديو", "لم يعثر ffprobe على مسار فيديو")]
    W, H = FORMATS[p.format]
    chk("ترميز H.264", vs.get("codec_name") == "h264", vs.get("codec_name"))
    chk("الأبعاد", abs(vs["width"] - W * scale) <= 2 and abs(vs["height"] - H * scale) <= 2,
        f"{vs['width']}x{vs['height']} (المتوقع {int(W*scale)}x{int(H*scale)})")
    num, den = vs["r_frame_rate"].split("/")
    fps = float(num) / float(den)
    chk("معدل الإطارات", abs(fps - p.fps) < .01, vs["r_frame_rate"])
    duration = float(data["format"]["duration"])
    if p.audio:
        audio_duration = A.probe_duration(p.audio)
        chk("وجود مسار الصوت", au is not None)
        chk("ترميز الصوت AAC", au is not None and au.get("codec_name") == "aac", au and au.get("codec_name"))
        chk("المدة تطابق الصوت (±0.1ث)", abs(duration - audio_duration) <= .1,
            f"فيديو {duration:.2f}ث / صوت {audio_duration:.2f}ث")
        measured = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(v), "-vn", "-af", "volumedetect", "-f", "null", "-"],
                                  capture_output=True, text=True)
        match = re.search(r"max_volume:\s*(-?[\d.]+)\s*dB", measured.stderr)
        if match:
            peak = float(match.group(1))
            chk("ذروة الصوت دون تشبع", peak <= -0.1, f"{peak:.1f} dBFS")
            chk("الصوت غير صامت", peak > -48.0, f"{peak:.1f} dBFS")
        else:
            chk("قياس مستوى الصوت", False, "تعذر استخراج max_volume من FFmpeg")
        # Measure each spoken sentence in the final encoded MP4, not the pre-mix WAV.
        timing_path = p.dir / "timing.json"
        sentence_levels = []
        if timing_path.is_file():
            try:
                timing_data = json.loads(timing_path.read_text(encoding="utf-8"))
                segments = timing_data.get("segments", [])
                if "audio_size" in timing_data:
                    chk("توقيت الصوت يطابق ملف WAV", timing_data["audio_size"] == p.audio.stat().st_size,
                        f"timing={timing_data['audio_size']} bytes / audio={p.audio.stat().st_size} bytes")
                if timing_data.get("duration") is not None:
                    chk("مدة التوقيت تطابق الصوت", abs(float(timing_data["duration"]) - audio_duration) <= 0.15,
                        f"timing {float(timing_data['duration']):.2f}s / audio {audio_duration:.2f}s")
                chk("عدد توقيتات الجمل صحيح", len(segments) == len(p.lines),
                    f"{len(segments)} توقيتًا / {len(p.lines)} جملة")
                for index, pair in enumerate(segments, 1):
                    if not isinstance(pair, list) or len(pair) != 2:
                        continue
                    start, end = float(pair[0]), float(pair[1])
                    if start < 0 or end <= start or end > audio_duration + 0.05 or end - start < 0.20:
                        continue
                    part = subprocess.run(
                        ["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{start:.3f}", "-i", str(v),
                         "-t", f"{end-start:.3f}", "-vn", "-af", "volumedetect", "-f", "null", "-"],
                        capture_output=True, text=True
                    )
                    level = re.search(r"mean_volume:\s*(-?[\d.]+)\s*dB", part.stderr)
                    if level:
                        sentence_levels.append({"line": index, "mean_db": round(float(level.group(1)), 2)})
            except (OSError, ValueError, TypeError):
                warnings.append("تعذر تحليل مستوى التعليق الصوتي لكل جملة.")
        else:
            chk("ملف توقيت جمل التعليق موجود", False, "timing.json غير موجود")
        if sentence_levels:
            first_start, first_end = map(float, segments[0])
            first_window = min(1.5, first_end - first_start)
            first_check = subprocess.run(
                ["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{first_start:.3f}", "-i", str(v),
                 "-t", f"{first_window:.3f}", "-vn", "-af", "volumedetect", "-f", "null", "-"],
                capture_output=True, text=True
            )
            first_mean = re.search(r"mean_volume:\\s*(-?[\\d.]+)\\s*dB", first_check.stderr)
            chk("وضوح بداية التعليق في الفيديو النهائي",
                bool(first_mean) and float(first_mean.group(1)) > -35.0,
                f"متوسط أول نافذة كلام {float(first_mean.group(1)):.1f} dBFS" if first_mean else "تعذر قياس بداية التعليق")
        chk("قياس جميع جمل التعليق", len(sentence_levels) == len(p.lines),
            f"{len(sentence_levels)} من {len(p.lines)} جملة")
        if len(sentence_levels) >= 2:
            values = [item["mean_db"] for item in sentence_levels]
            spread = max(values) - min(values)
            audio_balance = {"sentence_mean_volume_db": sentence_levels, "spread_db": round(spread, 2)}
            chk("توازن مستوى جمل التعليق", spread <= 6.0, f"أكبر فرق بين الجمل {spread:.2f} dB (الحد 6 dB)")
            if spread > 3.5:
                warnings.append(f"تفاوت مستوى جمل التعليق {spread:.1f} dB؛ راجعها سمعيًا.")
    else:
        chk("المدة", duration > 1, f"{duration:.2f}ث")
    p.build.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        frames, stds, means = [], [], []
        for k in range(8):
            timestamp = duration * (k + .5) / 8
            frame = Path(td) / f"{k}.png"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{timestamp:.3f}", "-i", str(v),
                            "-frames:v", "1", "-vf", "scale=270:-1", str(frame)], check=True)
            if not frame.exists():
                continue
            im = Image.open(frame).convert("L")
            frames.append(im.copy())
            stats = ImageStat.Stat(im)
            stds.append(stats.stddev[0])
            means.append(stats.mean[0])
        chk("لقطات غير فارغة", bool(stds) and min(stds) > 8,
            "انحراف معياري أدنى " + (f"{min(stds):.1f}" if stds else "غير متاح"))
        chk("لا توجد لقطات سوداء", bool(means) and min(means) > 3,
            "متوسط إضاءة أدنى " + (f"{min(means):.1f}" if means else "غير متاح"))
        diffs = [ImageStat.Stat(ImageChops.difference(frames[i-1], frames[i])).mean[0]
                 for i in range(1, len(frames))]
        motion = max(diffs, default=0.0)
        chk("تغيّر بصري عبر الفيديو", motion > 0.08, f"أعلى فرق بين عينات متتابعة {motion:.3f}")
    thumbnail = p.build / "thumbnail.jpg"
    thumb_time = max(0.0, min(duration - .05, duration * .38))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{thumb_time:.3f}", "-i", str(v),
                    "-frames:v", "1", "-q:v", "2", str(thumbnail)], check=True)
    alignment = None
    word_path = p.dir / "word_timing.json"
    if p.meta.get("word_alignment"):
        if not word_path.is_file():
            chk("ملف توقيت الكلمات", False, "word_timing.json غير موجود رغم تفعيل المحاذاة")
        else:
            alignment = json.loads(word_path.read_text(encoding="utf-8"))
            ratio = float(alignment.get("match_ratio", 1.0))
            chk("سلامة توقيت الكلمات", isinstance(alignment.get("lines"), list) and len(alignment["lines"]) == len(p.lines),
                f"طريقة {alignment.get('method', 'unknown')}")
            if ratio < .55:
                warnings.append(f"نسبة تطابق التعرف الصوتي منخفضة: {ratio:.1%}")
    report = {"status": "passed" if ok else "failed", "video": str(v), "duration_seconds": round(duration, 3),
              "checks": res, "warnings": warnings, "audio_balance": audio_balance, "word_alignment": alignment}
    (p.build / "quality-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    metadata = {"title": p.meta.get("title", p.dir.name), "description": p.meta.get("description", ""),
                "tags": p.meta.get("tags", []), "format": p.format, "width": vs["width"], "height": vs["height"],
                "fps": fps, "duration_seconds": round(duration, 3), "video_codec": vs.get("codec_name"),
                "audio_codec": au.get("codec_name") if au else None, "video_bytes": v.stat().st_size,
                "thumbnail": thumbnail.name, "quality_status": report["status"], "audio_speed": p.meta.get("audio_speed", 1.0), "audio_design": bool(p.meta.get("audio_design")),
                "word_alignment": ({"confidence": alignment.get("confidence"), "match_ratio": alignment.get("match_ratio"),
                                    "engine": alignment.get("engine"), "model": alignment.get("model")} if alignment else None)}
    (p.build / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    publish = {"title": metadata["title"], "description": metadata["description"], "tags": metadata["tags"],
               "platforms": ["YouTube Shorts", "TikTok", "Instagram Reels"],
               "duration_seconds": round(duration, 3), "aspect_ratio": p.meta.get("format", "9:16"),
               "fps": fps, "video": "video.mp4", "thumbnail": thumbnail.name}
    (p.build / "publish.json").write_text(json.dumps(publish, ensure_ascii=False, indent=2), encoding="utf-8")
    return ok, [("✅" if x["passed"] else "❌", x["name"], x["detail"]) for x in res]
