"""Natural neural male Arabic narration (Edge TTS) with exact per-line timing.
Supertonic remains available as an offline/local alternative. The preferred production voice is the Yemeni male neural voice.
"""
import array, asyncio, hashlib, json, re, subprocess, wave
from pathlib import Path
from .project import Project, ProjectError

SR = 44100
DEFAULTS = {
    "engine": "edge",
    "voice": "ar-YE-SalehNeural",
    "speed": 1.0,
    "rate": "-5%",
    "pitch": "-2Hz",
    "steps": 8,
    "gap": 0.45,
    "lead": 0.08,
    "tail": 0.65,
    "diacritics": "keep",
    "ellipsis": "comma",
    "normalize": True,
}
TASHKEEL = re.compile(r"[\u064B-\u065F\u0670\u0640]")

def config(project: Project, overrides=None):
    c = dict(DEFAULTS)
    c.update(project.tts_cfg or {})
    c.update({k: v for k, v in (overrides or {}).items() if v is not None})
    c["lang"] = c.get("lang") or project.meta.get("lang", "ar")
    return c

def prep_text(line, cfg):
    t = line.strip()
    if cfg["diacritics"] == "strip":
        t = TASHKEEL.sub("", t)
    if cfg["ellipsis"] == "comma":
        t = re.sub(r"\s*(\.{3,}|\u2026)\s*", "، ", t)
    return re.sub(r"\s+", " ", t).strip()

def _signature(project, cfg):
    payload = {"lines": project.lines, "engine": cfg["engine"], "voice": cfg["voice"],
               "speed": cfg["speed"], "rate": cfg["rate"], "pitch": cfg["pitch"],
               "lang": cfg["lang"], "gap": cfg["gap"], "lead": cfg["lead"],
               "tail": cfg["tail"], "steps": cfg["steps"],
               "diacritics": cfg["diacritics"], "ellipsis": cfg["ellipsis"],
               "normalize": cfg["normalize"], "normalizer": "static-rms-v3"}
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def needed(project: Project):
    cfg = config(project)
    if not cfg:
        return False
    f = project.dir / (project.audio_name or "voice.wav")
    if cfg.get("regenerate") or not f.exists():
        return True
    timing = project.dir / "timing.json"
    if not timing.exists():
        return True
    try:
        recorded = json.loads(timing.read_text(encoding="utf-8")).get("tts", {})
    except (OSError, ValueError):
        return True
    return recorded.get("signature") != _signature(project, cfg)

def _load_engine():
    try:
        from supertonic import TTS
    except ImportError:
        raise ProjectError("حزمة supertonic غير مثبتة. نفّذ pip install supertonic")
    return TTS(auto_download=True)

async def _edge_save(text, voice, target, rate, pitch):
    try:
        import edge_tts
    except ImportError:
        raise ProjectError("حزمة edge-tts غير مثبتة. نفّذ pip install edge-tts")
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(target))

def _edge_synthesize(text, voice, target, rate, pitch):
    try:
        asyncio.run(_edge_save(text, voice, target, rate, pitch))
    except RuntimeError as exc:
        raise ProjectError(f"تعذر تشغيل Edge TTS: {exc}")

def _norm_wav(src, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(dst)], check=True)

def _balance_segment(src, dst):
    """Apply fixed RMS gain per sentence; avoid dynamic loudness ramp at speech onset."""
    measured = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", str(src), "-vn",
        "-af", "volumedetect", "-f", "null", "-"
    ], capture_output=True, text=True)
    match = re.search(r"mean_volume:\\s*(-?[\\d.]+)\\s*dB", measured.stderr)
    if not match:
        raise ProjectError(f"تعذر قياس مستوى الجملة الصوتية: {src}")
    mean_db = float(match.group(1))
    if not (-90.0 < mean_db < 0.0):
        raise ProjectError(f"الجملة الصوتية صامتة أو غير صالحة: {src}")
    gain_db = max(-18.0, min(18.0, -18.0 - mean_db))
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
        "-af", f"volume={gain_db:.3f}dB,alimiter=limit=0.93:attack=5:release=80",
        "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(dst)
    ], check=True)

def _read_pcm(path):
    with wave.open(str(path), "rb") as w:
        assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2
        a = array.array("h"); a.frombytes(w.readframes(w.getnframes()))
    return a

def _trim(a, thr=35, pad=0.16):
    n = len(a)
    peak = max((abs(x) for x in a), default=0)
    thr = max(18, min(int(thr), int(peak * 0.0015)))
    s = next((i for i in range(n) if abs(a[i]) > thr), 0)
    e = next((i for i in range(n - 1, -1, -1) if abs(a[i]) > thr), n - 1)
    p = int(pad * SR)
    return a[max(0, s - p):min(n, e + 1 + p)]

def synthesize_project(project, overrides=None, factory=None, log=print):
    p = Project(project, need_audio=False)
    cfg = config(p, overrides)
    engine = cfg["engine"]
    if engine not in ("edge", "supertonic"):
        raise ProjectError(f"محرك صوت غير مدعوم: {engine}")
    tts = (factory or _load_engine)() if engine == "supertonic" else None
    style = tts.get_voice_style(voice_name=cfg["voice"]) if tts else None
    cache = p.build / "tts_cache"; cache.mkdir(parents=True, exist_ok=True)
    pcm, segs = array.array("h"), []
    pcm.extend([0] * int(float(cfg["lead"]) * SR))
    for i, line in enumerate(p.lines, 1):
        text = prep_text(line, cfg)
        key_data = ["static-rms-v3", engine, text, cfg["voice"], cfg["speed"], cfg.get("rate"), cfg.get("pitch"), cfg["steps"], cfg["lang"]]
        key = hashlib.sha256(json.dumps(key_data, ensure_ascii=False).encode()).hexdigest()[:20]
        norm = cache / f"{key}.wav"
        if not norm.exists():
            if engine == "edge":
                raw = cache / f"{key}.mp3"
                _edge_synthesize(text, cfg["voice"], raw, cfg["rate"], cfg["pitch"])
                _norm_wav(raw, norm); raw.unlink(missing_ok=True)
            else:
                raw = cache / f"{key}.raw.wav"
                wav, _ = tts.synthesize(text, voice_style=style, total_steps=int(cfg["steps"]), speed=float(cfg["speed"]), lang=cfg["lang"])
                tts.save_audio(wav, str(raw))
                _norm_wav(raw, norm); raw.unlink(missing_ok=True)
        balanced = cache / f"{key}.balanced.wav"
        if not balanced.exists():
            _balance_segment(norm, balanced)
        a = _trim(_read_pcm(balanced))
        if len(a) < SR * 0.2:
            raise ProjectError(f"السطر {i} أنتج صوتًا قصيرًا جدًا/صامتًا: «{text[:40]}»")
        s = len(pcm) / SR
        pcm.extend(a)
        segs.append([round(s, 3), round(len(pcm) / SR, 3)])
        if i < len(p.lines):
            pcm.extend([0] * int(float(cfg["gap"]) * SR))
        log(f"  سطر {i:>2}/{len(p.lines)}  {segs[-1][0]:7.2f} → {segs[-1][1]:7.2f}")
    pcm.extend([0] * int(float(cfg["tail"]) * SR))
    out = p.dir / (p.audio_name or "voice.wav")
    tmp = p.build / "voice_raw.wav"
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    if cfg["normalize"]:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-af", "alimiter=limit=0.93:attack=5:release=80", "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(out)], check=True)
    else:
        tmp.replace(out)
    tmp.unlink(missing_ok=True)
    from .audio import probe_duration
    dur = probe_duration(out)
    timing_data = {"duration": round(dur, 3), "segments": segs, "method": "tts-exact", "audio_size": out.stat().st_size,
                   "tts": {**{k: cfg.get(k) for k in ("engine", "voice", "speed", "rate", "pitch", "lang")}, "signature": _signature(p, cfg), "normalizer": "static-rms-v3"}}
    (p.dir / "timing.json").write_text(json.dumps(timing_data, ensure_ascii=False, indent=1), encoding="utf-8")
    # A one-shot regeneration request is consumed after successful synthesis.
    if p.tts_cfg and p.tts_cfg.get("regenerate"):
        p.tts_cfg["regenerate"] = False
        (p.dir / "storyboard.json").write_text(json.dumps(p.sb, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"audio": str(out), "duration": dur, "segments": segs, "voice": cfg["voice"], "engine": engine}
