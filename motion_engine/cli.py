from __future__ import annotations
import argparse, json, os
from .core.render import render_video
from .scenes.hook import HookScene, ASPECTS


def main(argv=None):
    p = argparse.ArgumentParser(prog="motion_engine", description="Motion Engine (M1): render the Hook scene")
    p.add_argument("--text", required=True)
    p.add_argument("--out", default="out/demo.mp4")
    p.add_argument("--duration", type=float, default=4.0, help="seconds (ignored when --audio is given)")
    p.add_argument("--audio")
    p.add_argument("--theme", default="tech")
    p.add_argument("--aspect", default="9:16", choices=list(ASPECTS))
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--workers", type=int, default=1, help="0 = all CPU cores")
    p.add_argument("--subframes", type=int, default=4, help="motion-blur sub-frames (1 = off)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--preview", action="store_true", help="half resolution, no motion blur")
    a = p.parse_args(argv)
    scene = HookScene(a.text, a.duration, a.theme, a.aspect)
    info = render_video(scene, a.out, a.fps, a.preview, a.audio, a.workers or os.cpu_count() or 1, a.subframes, seed=a.seed)
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
