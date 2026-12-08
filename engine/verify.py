import json, subprocess, statistics, tempfile, os
from pathlib import Path
from .project import Project, FORMATS
from . import audio as A

def verify(project, video=None, scale=1.0):
    p = Project(project)
    v = Path(video) if video else p.build / "video.mp4"
    res, ok = [], True
    def chk(name, cond, detail=""):
        nonlocal ok
        ok &= bool(cond)
        res.append((("✅" if cond else "❌"), name, detail))
    if not v.exists():
        return False, [("❌", "الملف موجود", str(v))]
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(v)], capture_output=True, text=True).stdout)
    vs = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    W, H = FORMATS[p.format]
    chk("ترميز H.264", vs and vs["codec_name"] == "h264", vs and vs["codec_name"])
    chk("الأبعاد", vs and abs(vs["width"] - W * scale) <= 2 and abs(vs["height"] - H * scale) <= 2, f"{vs['width']}x{vs['height']} (المتوقع {int(W*scale)}x{int(H*scale)})")
    num, den = vs["r_frame_rate"].split("/")
    chk("معدل الإطارات", abs(float(num) / float(den) - p.fps) < .01, vs["r_frame_rate"])
    dur = float(j["format"]["duration"])
    if p.audio:
        ad = A.probe_duration(p.audio)
        chk("وجود مسار الصوت", au is not None)
        chk("ترميز الصوت AAC", au is not None and au.get("codec_name") == "aac", au and au.get("codec_name"))
        chk("المدة تطابق الصوت (±0.1ث)", abs(dur - ad) <= .1, f"فيديو {dur:.2f}ث / صوت {ad:.2f}ث")
    else:
        chk("المدة", dur > 1, f"{dur:.2f}ث")
    # frames not blank / not frozen
    with tempfile.TemporaryDirectory() as td:
        stds, means = [], []
        from PIL import Image, ImageStat
        for k in range(6):
            t = dur * (k + .5) / 6
            f = os.path.join(td, f"{k}.png")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(v), "-frames:v", "1", "-vf", "scale=270:-1", f], check=True)
            im = Image.open(f).convert("L")
            stats = ImageStat.Stat(im)
            stds.append(stats.stddev[0])
            means.append(stats.mean[0])
        chk("لقطات غير فارغة", min(stds) > 8, "انحراف معياري أدنى " + f"{min(stds):.1f}")
        chk("لا توجد لقطات سوداء", min(means) > 3, "متوسط إضاءة أدنى " + f"{min(means):.1f}")
    return ok, res
