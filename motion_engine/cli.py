from __future__ import annotations
import argparse, json, os, re, subprocess, tempfile, time
from pathlib import Path
from .core.render import render_video
from .scenes.hook import HookScene, ASPECTS
from .scenes.tutorial import TutorialScene


def main(argv=None):
    p = argparse.ArgumentParser(prog="motion_engine", description="Motion Engine (M1): render Hook scenes")
    p.add_argument("--text", required=False, default="", help="استخدم | أو سطرًا جديدًا للفصل بين المشاهد (مشهد لكل مقطع)")
    p.add_argument("--tutorial", action="store_true", help="فيديو تعليمي يشرح المحرك (~61 ث، يتجاهل --text/--duration)")
    p.add_argument("--out", default="out/demo.mp4")
    p.add_argument("--duration", type=float, default=4.0, help="المدة الكلية بالثواني (تُقسَّم بالتساوي على المشاهد)")
    p.add_argument("--audio", help="مدعوم لمشهد واحد فقط حاليًا")
    p.add_argument("--theme", default="tech")
    p.add_argument("--aspect", default="9:16", choices=list(ASPECTS))
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--workers", type=int, default=1, help="0 = كل أنوية المعالج")
    p.add_argument("--subframes", type=int, default=4, help="motion-blur sub-frames (1 = off)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--preview", action="store_true", help="half resolution, no motion blur")
    a = p.parse_args(argv)
    workers = a.workers or os.cpu_count() or 1
    if a.tutorial:
        info = render_video(TutorialScene(a.theme), a.out, a.fps, a.preview, None, workers, a.subframes, seed=a.seed)
        print(json.dumps(info, ensure_ascii=False, indent=2)); return
    if not a.text:
        p.error("--text مطلوب (أو استخدم --tutorial)")
    chunks = [c.strip() for c in re.split(r"[|\n]+", a.text) if c.strip()]
    if len(chunks) == 1:
        scene = HookScene(chunks[0], a.duration, a.theme, a.aspect)
        info = render_video(scene, a.out, a.fps, a.preview, a.audio, workers, a.subframes, seed=a.seed)
        print(json.dumps(info, ensure_ascii=False, indent=2)); return
    if a.audio:
        p.error("--audio مع عدة مشاهد غير مدعوم بعد (M2/M6)")
    t0 = time.perf_counter()
    total = round(a.duration * a.fps)
    bounds = [round(i * total / len(chunks)) for i in range(len(chunks) + 1)]
    tmp = Path(tempfile.mkdtemp(prefix="me_scenes_"))
    parts, frames = [], 0
    for i, c in enumerate(chunks):
        n = bounds[i + 1] - bounds[i]
        scene = HookScene(c, n / a.fps, a.theme, a.aspect, variant=i)
        seg = tmp / f"scene{i:03d}.mp4"
        info = render_video(scene, str(seg), a.fps, a.preview, None, workers, a.subframes, seed=a.seed + i)
        parts.append(seg); frames += info["frames"]
        print(f"scene {i + 1}/{len(chunks)} done ({info['frames']} frames, {info['seconds']}s)", flush=True)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in parts))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                           "-c", "copy", "-movflags", "+faststart", a.out])
    el = time.perf_counter() - t0
    print(json.dumps({"scenes": len(chunks), "frames": frames, "fps": a.fps, "workers": workers,
                      "seconds": round(el, 1), "sec_per_frame": round(el / frames, 3), "out": a.out},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
