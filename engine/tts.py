"""توليد التعليق الصوتي بنموذج Supertonic (محلي، مفتوح الأوزان) بتوقيت دقيق لكل سطر.

كل سطر يُولَّد وحده، فيُعرف زمن بدايته ونهايته بالضبط (بلا تخمين من الصمت)،
ثم تُجمع الأسطر مع وقفات ثابتة في voice.wav ويُكتب timing.json.
"""
import array, hashlib, json, re, subprocess, wave
from pathlib import Path
from .project import Project, ProjectError

SR = 44100
DEFAULTS = {"engine": "supertonic", "voice": "M5", "speed": 1.0, "steps": 8, "gap": 1.0, "lead": 0.4, "tail": 0.8,
            "diacritics": "keep", "ellipsis": "comma", "normalize": True}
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

def needed(project: Project):
    """هل يجب توليد الصوت؟ (meta.tts موجود والملف غير موجود، أو tts.regenerate=true)"""
    cfg = project.tts_cfg
    if not cfg:
        return False
    f = project.dir / (project.audio_name or "voice.wav")
    return bool(cfg.get("regenerate")) or not f.exists()

def _load_engine():
    try:
        from supertonic import TTS
    except ImportError:
        raise ProjectError("حزمة supertonic غير مثبتة. نفّذ: pip install supertonic  (تعمل على Linux/macOS/Windows وعلى GitHub Actions؛ غير مضمونة على Termux)")
    return TTS(auto_download=True)

def _norm_wav(src, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(dst)], check=True)

def _read_pcm(path):
    with wave.open(str(path), "rb") as w:
        assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2
        a = array.array("h"); a.frombytes(w.readframes(w.getnframes()))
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
    if cfg["engine"] != "supertonic":
        raise ProjectError(f"محرك صوت غير مدعوم: {cfg['engine']}")
    tts = (factory or _load_engine)()
    style = tts.get_voice_style(voice_name=cfg["voice"])
    cache = p.build / "tts_cache"; cache.mkdir(parents=True, exist_ok=True)
    pcm, segs, t = array.array("h"), [], cfg["lead"]
    pcm.extend([0] * int(cfg["lead"] * SR))
    for i, line in enumerate(p.lines, 1):
        text = prep_text(line, cfg)
        key = hashlib.md5(json.dumps([text, cfg["voice"], cfg["speed"], cfg["steps"], cfg["lang"]], ensure_ascii=False).encode()).hexdigest()[:16]
        norm = cache / f"{key}.wav"
        if not norm.exists():
            raw = cache / f"{key}.raw.wav"
            wav, _ = tts.synthesize(text, voice_style=style, total_steps=int(cfg["steps"]), speed=float(cfg["speed"]), lang=cfg["lang"])
            tts.save_audio(wav, str(raw))
            _norm_wav(raw, norm); raw.unlink()
        a = _trim(_read_pcm(norm))
        if len(a) < SR * 0.2:
            raise ProjectError(f"السطر {i} أنتج صوتًا قصيرًا جدًا/صامتًا: «{text[:40]}»")
        s = len(pcm) / SR
        pcm.extend(a)
        segs.append([round(s, 3), round(len(pcm) / SR, 3)])
        if i < len(p.lines):
            pcm.extend([0] * int(cfg["gap"] * SR))
        log(f"  سطر {i:>2}/{len(p.lines)}  {segs[-1][0]:7.2f} → {segs[-1][1]:7.2f}")
    pcm.extend([0] * int(cfg["tail"] * SR))
    out = p.dir / (p.audio_name or "voice.wav")
    tmp = p.build / "voice_raw.wav"
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    if cfg["normalize"]:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", str(out)], check=True)
    else:
        tmp.replace(out)
    tmp.unlink(missing_ok=True)
    from .audio import probe_duration
    dur = probe_duration(out)
    (p.dir / "timing.json").write_text(json.dumps({"duration": round(dur, 3), "segments": segs, "method": "tts-exact", "audio_size": out.stat().st_size,
                                                    "tts": {k: cfg[k] for k in ("engine", "voice", "speed", "steps", "lang")}}, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"audio": str(out), "duration": dur, "segments": segs, "voice": cfg["voice"]}
