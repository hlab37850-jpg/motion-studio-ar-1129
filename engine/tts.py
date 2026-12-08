"""Deterministic Arabic narration using the proven Supertonic voice path.
Narration is synthesized per sentence for exact timing, concatenated untouched,
then mastered once as a complete programme. No per-sentence gain or limiter.
"""
import array, hashlib, json, re, subprocess, wave
from pathlib import Path
from .project import Project, ProjectError

SR = 44100
DEFAULTS = {
    "engine": "supertonic", "voice": "M5", "speed": 1.0, "steps": 8,
    "gap": 1.0, "lead": 0.4, "tail": 0.8,
    "diacritics": "keep", "ellipsis": "comma", "normalize": True,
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
    payload = {
        "lines": project.lines, "engine": cfg["engine"], "voice": cfg["voice"],
        "speed": cfg["speed"], "lang": cfg["lang"], "gap": cfg["gap"],
        "lead": cfg["lead"], "tail": cfg["tail"], "steps": cfg["steps"],
        "diacritics": cfg["diacritics"], "ellipsis": cfg["ellipsis"],
        "normalize": cfg["normalize"], "mastering": "whole-program-loudnorm-v1",
    }
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

def needed(project: Project):
    cfg = config(project)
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

def _norm_wav(src, dst):
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
        "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(dst)
    ], check=True)

def _read_pcm(path):
    with wave.open(str(path), "rb") as w:
        if w.getframerate() != SR or w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise ProjectError(f"صيغة WAV غير متوقعة: {path}")
        a = array.array("h")
        a.frombytes(w.readframes(w.getnframes()))
    return a

def _trim(a, thr=250, pad=0.05):
    n = len(a)
    s = next((i for i in range(n) if abs(a[i]) > thr), 0)
    e = next((i for i in range(n - 1, -1, -1) if abs(a[i]) > thr), n - 1)
    p = int(pad * SR)
    return a[max(0, s - p):min(n, e + 1 + p)]

def synthesize_project(project, overrides=None, factory=None, log=print):
    p = Project(project, need_audio=False)
    cfg = config(p, overrides)
    engine = cfg["engine"]
    if engine != "supertonic":
        raise ProjectError("مسار الإنتاج المستقر يتطلب Supertonic؛ لا تستخدم محركًا مختلفًا دون اختبار مرجعي.")
    tts = (factory or _load_engine)()
    style = tts.get_voice_style(voice_name=cfg["voice"])
    cache = p.build / "tts_cache"
    cache.mkdir(parents=True, exist_ok=True)
    pcm, segs = array.array("h"), []
    pcm.extend([0] * int(float(cfg["lead"]) * SR))
    for i, line in enumerate(p.lines, 1):
        text = prep_text(line, cfg)
        key_data = ["supertonic-whole-program-v1", text, cfg["voice"], cfg["speed"], cfg["steps"], cfg["lang"]]
        key = hashlib.sha256(json.dumps(key_data, ensure_ascii=False).encode()).hexdigest()[:24]
        norm = cache / f"{key}.wav"
        if not norm.exists():
            raw = cache / f"{key}.raw.wav"
            wav, _ = tts.synthesize(
                text, voice_style=style, total_steps=int(cfg["steps"]),
                speed=float(cfg["speed"]), lang=cfg["lang"]
            )
            tts.save_audio(wav, str(raw))
            _norm_wav(raw, norm)
            raw.unlink(missing_ok=True)
        a = _trim(_read_pcm(norm))
        if len(a) < SR * 0.2:
            raise ProjectError(f"السطر {i} أنتج صوتًا قصيرًا جدًا/صامتًا: «{text[:40]}»")
        start = len(pcm) / SR
        pcm.extend(a)
        segs.append([round(start, 3), round(len(pcm) / SR, 3)])
        if i < len(p.lines):
            pcm.extend([0] * int(float(cfg["gap"]) * SR))
        log(f"  سطر {i:>2}/{len(p.lines)}  {segs[-1][0]:7.2f} → {segs[-1][1]:7.2f}")
    pcm.extend([0] * int(float(cfg["tail"]) * SR))
    out = p.dir / (p.audio_name or "voice.wav")
    tmp = p.build / "voice_raw.wav"
    p.build.mkdir(parents=True, exist_ok=True)
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    if cfg["normalize"]:
        # One programme-level pass: no sentence-by-sentence makeup gain or limiting.
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(out)
        ], check=True)
    else:
        tmp.replace(out)
    tmp.unlink(missing_ok=True)
    from .audio import probe_duration
    dur = probe_duration(out)
    timing_data = {
        "duration": round(dur, 3), "segments": segs, "method": "tts-exact",
        "audio_size": out.stat().st_size,
        "tts": {**{k: cfg.get(k) for k in ("engine", "voice", "speed", "steps", "lang")},
                "signature": _signature(p, cfg), "mastering": "whole-program-loudnorm-v1"},
    }
    (p.dir / "timing.json").write_text(
        json.dumps(timing_data, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    if p.tts_cfg and p.tts_cfg.get("regenerate"):
        p.tts_cfg["regenerate"] = False
        (p.dir / "storyboard.json").write_text(
            json.dumps(p.sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return {"audio": str(out), "duration": dur, "segments": segs,
            "voice": cfg["voice"], "engine": engine}
