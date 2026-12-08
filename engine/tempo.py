"""Idempotent, timing-aware narration tempo adjustment."""
import json
import os
import shutil
import subprocess
from pathlib import Path


def _duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True
    )
    return float(result.stdout.strip())


def change_tempo(audio_path, speed):
    """Standalone tempo conversion helper retained for callers and regression tests."""
    path = Path(audio_path)
    speed = float(speed)
    if not 0.85 <= speed <= 1.25:
        raise ValueError("audio_speed يجب أن يكون بين 0.85 و1.25")
    if path.suffix.lower() != ".wav":
        raise ValueError("تعديل السرعة الحالي يتطلب ملف WAV")
    before = _duration(path)
    if abs(speed - 1.0) < 0.0001:
        return {"changed": False, "speed": 1.0, "before": before, "after": before}
    temp = path.with_name(path.stem + ".tempo.tmp.wav")
    try:
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path),
             "-vn", "-filter:a", f"atempo={speed:.4f}", "-c:a", "pcm_s16le", str(temp)],
            check=True, capture_output=True
        )
        after = _duration(temp)
        expected = before / speed
        if after <= 0 or abs(after - expected) > max(0.15, expected * 0.02):
            raise RuntimeError(f"مدة الصوت غير متوقعة: {after:.3f}s، المتوقع {expected:.3f}s")
        os.replace(temp, path)
        return {"changed": True, "speed": speed, "before": before, "after": after}
    finally:
        temp.unlink(missing_ok=True)


def _read_timing(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"تعذرت قراءة توقيت التعليق: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("segments"), list):
        raise RuntimeError("timing.json لا يحتوي segments صالحة")
    return data


def _write_timing(path, data):
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def adjust_project_audio(project_dir):
    from .project import Project, ProjectError
    project = Project(project_dir)
    if not project.audio or not project.audio.is_file():
        raise ProjectError("تعديل السرعة يحتاج ملف صوت موجودًا")
    speed = float(project.meta.get("audio_speed", 1.0))
    if not 0.85 <= speed <= 1.25:
        raise ProjectError("audio_speed يجب أن يكون بين 0.85 و1.25")

    timing_path = project.dir / "timing.json"
    try:
        timing = _read_timing(timing_path)
        audio = project.audio
        applied = timing.get("tempo") if isinstance(timing.get("tempo"), dict) else None
        backup = project.build / "voice.pre_tempo.wav"
        project.build.mkdir(parents=True, exist_ok=True)
        current_size = audio.stat().st_size

        # Same speed + matching size means this exact audio has already been processed.
        if applied and timing.get("audio_size") == current_size:
            if abs(float(applied.get("speed", 1.0)) - speed) < 0.0001:
                return {"changed": False, "speed": speed, "reason": "already_applied"}

        # A newly synthesized voice has fresh timing.json without tempo metadata.
        if not applied:
            shutil.copy2(audio, backup)
            base_segments = timing["segments"]
            source_duration = _duration(audio)
        else:
            if not backup.is_file():
                raise ProjectError("ملف الصوت الأصلي قبل تغيير السرعة مفقود؛ أعد توليد التعليق الصوتي")
            base_segments = applied.get("source_segments")
            source_duration = float(applied.get("source_duration", 0))
            if not isinstance(base_segments, list) or source_duration <= 0:
                raise ProjectError("بيانات مصدر التوقيت غير مكتملة؛ أعد توليد التعليق الصوتي")

        # Restore original source and original timestamps when speed returns to 1x.
        if abs(speed - 1.0) < 0.0001:
            temp = audio.with_name(audio.stem + ".restore.tmp.wav")
            shutil.copy2(backup, temp)
            os.replace(temp, audio)
            timing["segments"] = base_segments
            timing["duration"] = round(source_duration, 3)
            timing["audio_size"] = audio.stat().st_size
            timing.pop("tempo", None)
            _write_timing(timing_path, timing)
            return {"changed": True, "speed": 1.0, "before": source_duration, "after": source_duration, "restored": True}

        # Every speed render starts from the pristine WAV, never from a previous atempo result.
        source = audio.with_name(audio.stem + ".source.tmp.wav")
        output = audio.with_name(audio.stem + ".tempo.tmp.wav")
        shutil.copy2(backup, source)
        try:
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
                 "-vn", "-filter:a", f"atempo={speed:.4f}", "-c:a", "pcm_s16le", str(output)],
                check=True, capture_output=True
            )
            after = _duration(output)
            expected = source_duration / speed
            if after <= 0 or abs(after - expected) > max(0.15, expected * 0.02):
                raise RuntimeError(f"مدة الصوت غير متوقعة: {after:.3f}s، المتوقع {expected:.3f}s")
            os.replace(output, audio)
        finally:
            source.unlink(missing_ok=True)
            output.unlink(missing_ok=True)

        scaled = []
        for pair in base_segments:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise RuntimeError("يوجد توقيت جملة غير صالح في timing.json")
            start, end = float(pair[0]), float(pair[1])
            scaled.append([round(start / speed, 3), round(end / speed, 3)])

        timing["segments"] = scaled
        timing["duration"] = round(after, 3)
        timing["audio_size"] = audio.stat().st_size
        timing["tempo"] = {
            "speed": speed,
            "source_duration": source_duration,
            "source_segments": base_segments,
            "method": "atempo-from-pristine-source-v1"
        }
        _write_timing(timing_path, timing)
        return {"changed": True, "speed": speed, "before": source_duration, "after": after}
    except ProjectError:
        raise
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        raise ProjectError(f"فشل تعديل سرعة التعليق: {exc}") from exc
