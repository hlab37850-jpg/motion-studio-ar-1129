"""Generate original, royalty-free ambient music and transition effects."""
import json
import subprocess
from pathlib import Path

def _run(args):
    subprocess.run(args, check=True, capture_output=True)

def _duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True
    )
    return float(result.stdout.strip())

def generate_sound_assets(project_dir, duration):
    root = Path(project_dir)
    out = root / "assets" / "audio"
    out.mkdir(parents=True, exist_ok=True)
    duration = max(2.0, float(duration))
    music = out / "ambient-tech.wav"
    whoosh = out / "soft-whoosh.wav"
    chime = out / "success-chime.wav"
    fade = min(3.0, duration / 3.0)
    fade_start = max(0.0, duration - fade)
    if not music.exists():
        expr = ("0.080*sin(2*PI*110*t)+0.060*sin(2*PI*164.81*t)+"
                "0.040*sin(2*PI*220*t)+0.025*sin(2*PI*329.63*t)+0.015*sin(2*PI*440*t)")
        _run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
              "-i", f"aevalsrc={expr}:s=48000:d={duration:.3f}",
              "-af", f"tremolo=f=0.18:d=0.22,lowpass=f=2600,highpass=f=60,"
                     f"aecho=0.8:0.6:65:0.18,afade=t=in:st=0:d=1.5,"
                     f"afade=t=out:st={fade_start:.3f}:d={fade:.3f}",
              "-t", f"{duration:.3f}", "-ar", "48000", "-ac", "2",
              "-c:a", "pcm_s16le", str(music)])
    if not whoosh.exists():
        _run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
              "-i", "anoisesrc=color=pink:sample_rate=48000:duration=0.65",
              "-af", "highpass=f=300,lowpass=f=6500,afade=t=in:st=0:d=0.12,"
                     "afade=t=out:st=0.2:d=0.45,volume=0.45",
              "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(whoosh)])
    if not chime.exists():
        expr = ("0.28*sin(2*PI*880*t)*exp(-3.2*t)+"
                "0.18*sin(2*PI*1108.73*t)*exp(-3.2*t)+"
                "0.12*sin(2*PI*1318.51*t)*exp(-3.2*t)")
        _run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
              "-i", f"aevalsrc={expr}:s=48000:d=0.9",
              "-af", "lowpass=f=5000,afade=t=in:st=0:d=0.01,afade=t=out:st=0.35:d=0.5",
              "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(chime)])
    return {"music": music, "whoosh": whoosh, "chime": chime,
            "music_duration": _duration(music), "whoosh_duration": _duration(whoosh),
            "chime_duration": _duration(chime)}

def apply_project_sound_design(project_dir):
    from .project import Project, ProjectError
    project = Project(project_dir)
    if not project.meta.get("audio_design"):
        return {"enabled": False}
    timing = project.timing()
    duration = float(timing.get("duration", 0))
    if duration <= 0:
        raise ProjectError("تعذر تحديد مدة الصوت لتوليد الموسيقى")
    assets = generate_sound_assets(project.dir, duration)
    cues = []
    transition_ids = {"build-blocks", "ai-tools", "build-app", "partner"}
    for scene in project.sb.get("scenes", []):
        if scene.get("id") in transition_ids:
            lines = scene.get("lines") or []
            if lines:
                cues.append({"src": "assets/audio/soft-whoosh.wav",
                             "at": f"L{int(lines[0])}", "gain": 0.16})
    last = next((s for s in project.sb.get("scenes", []) if s.get("id") == "cta"), None)
    if last and last.get("lines"):
        cues.append({"src": "assets/audio/success-chime.wav",
                     "at": f"L{int(last['lines'][0])}", "gain": 0.20})
    project.sb["audio_mix"] = {
        "music": "assets/audio/ambient-tech.wav", "music_gain": 0.20,
        "duck_ratio": 9, "duck_attack_ms": 160, "duck_release_ms": 750,
        "sfx": cues, "normalize": True
    }
    (project.dir / "storyboard.json").write_text(
        json.dumps(project.sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"enabled": True, "duration": duration, "sfx_count": len(cues), **assets}
