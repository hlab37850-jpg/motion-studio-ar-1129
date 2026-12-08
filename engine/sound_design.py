"""Generate original, profile-specific ambient music and transition effects."""
import subprocess
from pathlib import Path

PRESETS = {
    "electronic-pulse": {"tones":[110,164.81,220,329.63,440],"tremolo":0.32,"noise":0.50,"chime":880,"lowpass":3200},
    "cinematic-brand": {"tones":[82.41,123.47,164.81,246.94,392],"tremolo":0.12,"noise":0.30,"chime":659.25,"lowpass":4200},
    "warm-documentary": {"tones":[73.42,110,146.83,196,293.66],"tremolo":0.07,"noise":0.18,"chime":523.25,"lowpass":2200},
    "soft-focus": {"tones":[130.81,196,261.63,329.63,392],"tremolo":0.16,"noise":0.22,"chime":783.99,"lowpass":3000},
}

def _run(args):
    subprocess.run(args, check=True, capture_output=True)

def _duration(path):
    result = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
        "-of","default=nw=1:nk=1",str(path)],capture_output=True,text=True,check=True)
    return float(result.stdout.strip())

def generate_sound_assets(project_dir, duration, sound_profile="electronic-pulse"):
    root = Path(project_dir)
    out = root/"assets"/"audio"
    out.mkdir(parents=True,exist_ok=True)
    duration = max(2.0,float(duration))
    preset = PRESETS.get(sound_profile,PRESETS["electronic-pulse"])
    safe = sound_profile.replace("-","_")
    music = out/f"music-{safe}.wav"
    whoosh = out/f"transition-{safe}.wav"
    chime = out/f"accent-{safe}.wav"
    fade = min(3.0,duration/3.0)
    fade_start = max(0.0,duration-fade)
    if not music.exists():
        a,b,c,d,e = preset["tones"]
        expr = (f"0.080*sin(2*PI*{a}*t)+0.060*sin(2*PI*{b}*t)+"
                f"0.040*sin(2*PI*{c}*t)+0.025*sin(2*PI*{d}*t)+0.015*sin(2*PI*{e}*t)")
        _run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","lavfi","-i",
              f"aevalsrc={expr}:s=48000:d={duration:.3f}",
              "-af",f"tremolo=f={preset['tremolo']}:d=0.22,lowpass=f={preset['lowpass']},highpass=f=45,"
                    f"aecho=0.8:0.6:65:0.18,afade=t=in:st=0:d=1.5,afade=t=out:st={fade_start:.3f}:d={fade:.3f}",
              "-t",f"{duration:.3f}","-ar","48000","-ac","2","-c:a","pcm_s16le",str(music)])
    if not whoosh.exists():
        _run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","lavfi","-i",
              "anoisesrc=color=pink:sample_rate=48000:duration=0.65",
              "-af",f"highpass=f=180,lowpass=f={preset['lowpass']+2500},"
                    f"afade=t=in:st=0:d=0.12,afade=t=out:st=0.2:d=0.45,volume={preset['noise']}",
              "-ar","48000","-ac","2","-c:a","pcm_s16le",str(whoosh)])
    if not chime.exists():
        freq = preset["chime"]
        expr = (f"0.28*sin(2*PI*{freq}*t)*exp(-3.2*t)+"
                f"0.18*sin(2*PI*{freq*1.26:.2f}*t)*exp(-3.2*t)+"
                f"0.12*sin(2*PI*{freq*1.5:.2f}*t)*exp(-3.2*t)")
        _run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","lavfi","-i",
              f"aevalsrc={expr}:s=48000:d=0.9",
              "-af","lowpass=f=5500,afade=t=in:st=0:d=0.01,afade=t=out:st=0.35:d=0.5",
              "-ar","48000","-ac","2","-c:a","pcm_s16le",str(chime)])
    return {"music":music,"whoosh":whoosh,"chime":chime,
            "music_duration":_duration(music),"whoosh_duration":_duration(whoosh),
            "chime_duration":_duration(chime),"sound_profile":sound_profile}

def apply_project_sound_design(project_dir):
    from .project import Project, ProjectError
    project = Project(project_dir)
    if not project.meta.get("audio_design"):
        return {"enabled":False}
    timing = project.timing()
    duration = float(timing.get("duration",0))
    if duration <= 0:
        raise ProjectError("تعذر تحديد مدة الصوت لتوليد الموسيقى")
    dna = project.meta.get("creative_dna",{})
    sound_profile = dna.get("sound","electronic-pulse")
    assets = generate_sound_assets(project.dir,duration,sound_profile)
    cues = []
    scenes = project.sb.get("scenes",[])
    for index,scene in enumerate(scenes):
        lines = scene.get("lines") or []
        if lines and index > 0:
            cues.append({"src":str(assets["whoosh"].relative_to(project.dir)).replace("\\","/"),
                         "at":f"L{int(lines[0])}","gain":0.12 if sound_profile=="warm-documentary" else 0.16})
    if scenes:
        last = scenes[-1]
        if last.get("lines"):
            cues.append({"src":str(assets["chime"].relative_to(project.dir)).replace("\\","/"),
                         "at":f"L{int(last['lines'][0])}","gain":0.16})
    project.sb["audio_mix"] = {
        "music":str(assets["music"].relative_to(project.dir)).replace("\\","/"),
        "music_gain":0.16 if sound_profile=="warm-documentary" else 0.20,
        "duck_ratio":9,"duck_attack_ms":160,"duck_release_ms":750,
        "sfx":cues,"normalize":True
    }
    (project.dir/"storyboard.json").write_text(
        __import__("json").dumps(project.sb,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
    return {"enabled":True,"duration":duration,"sfx_count":len(cues),**assets}
