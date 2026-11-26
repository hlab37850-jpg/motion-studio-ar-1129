"""Deterministic renderer: Chromium (Playwright) draws frame(t); N sub-frames are averaged for
true motion blur (shutter 180deg => shutter=0.5); a seeded film-grain/dither pass removes banding;
frames are piped to ffmpeg (libx264 CRF16, yuv420p, bt709, faststart). Chunks render in parallel."""
from __future__ import annotations
import io, json, math, os, subprocess, sys, tempfile, time
import multiprocessing as mp
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "default=nw=1:nk=1", path], text=True)
    return float(out.strip())


class ChromiumBackend:
    def __init__(self, scene, out_w: int, out_h: int):
        self.scene, self.w, self.h = scene, out_w, out_h
        self._cache_key, self._cache = None, None

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        exe = os.environ.get("MOTION_CHROME") or None
        self._browser = self._pw.chromium.launch(
            executable_path=exe,
            args=["--disable-gpu", "--font-render-hinting=none", "--force-color-profile=srgb",
                  "--disable-lcd-text", "--hide-scrollbars"])
        self._page = self._browser.new_page(viewport={"width": self.w, "height": self.h}, device_scale_factor=1)
        build = Path(tempfile.mkdtemp(prefix="me_"))
        f = build / "scene.html"
        f.write_text(self.scene.html(self.w, self.h, ROOT / "fonts"), encoding="utf-8")
        self._page.goto(f.as_uri())
        self._page.evaluate("document.fonts.ready")
        self._page.evaluate(f"setScale({self.w / self.scene.lw})")
        return self

    def __exit__(self, *a):
        self._browser.close(); self._pw.stop()

    def draw(self, state: dict) -> np.ndarray:
        key = json.dumps(state, sort_keys=True)
        if key == self._cache_key:            # unchanged state -> reuse frame (spec: frame reuse)
            return self._cache
        self._page.evaluate("s=>setState(s)", state)
        png = self._page.screenshot(type="png")
        arr = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
        self._cache_key, self._cache = key, arr
        return arr


def postprocess(frame_f: np.ndarray, idx: int, seed: int, grain: float = 1.2) -> np.ndarray:
    """Film grain + dither, deterministic: RNG seeded by (seed, frame index). grain in 8-bit levels."""
    rng = np.random.default_rng([seed, idx])
    noise = rng.standard_normal(frame_f.shape[:2]).astype(np.float32)[..., None] * grain
    dither = rng.random(frame_f.shape, dtype=np.float32) - 0.5      # +-0.5 LSB dither kills banding
    return np.clip(np.rint(frame_f + noise + dither), 0, 255).astype(np.uint8)


def _ffmpeg_cmd(w, h, fps, out, crf):
    return ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
            "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-crf", str(crf), "-preset", "medium", "-colorspace", "bt709",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-movflags", "+faststart", str(out)]


def _chunk(args):
    scene, w, h, fps, start, end, seg, subframes, shutter, seed, crf, grain, tag = args
    dt = 1.0 / fps
    proc = subprocess.Popen(_ffmpeg_cmd(w, h, fps, seg, crf), stdin=subprocess.PIPE)
    with ChromiumBackend(scene, w, h) as be:
        for i in range(start, end):
            t = i * dt
            acc = None
            for k in range(subframes):
                tk = t + (((k + 0.5) / subframes) - 0.5) * shutter * dt if subframes > 1 else t
                f = be.draw(scene.state(tk)).astype(np.float32)
                acc = f if acc is None else acc + f
            frame = postprocess(acc / subframes, i, seed, grain)
            proc.stdin.write(frame.tobytes())
            if tag and (i - start) % 15 == 0:
                print(f"[{tag}] frame {i - start + 1}/{end - start}", file=sys.stderr, flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    return seg


def render_video(scene, out: str, fps: int = 30, preview: bool = False, audio: str | None = None,
                 workers: int = 1, subframes: int = 4, shutter: float = 0.5, seed: int = 0, crf: int = 16,
                 grain: float = 1.2) -> dict:
    t0 = time.perf_counter()
    lw, lh = scene.lw, scene.lh
    k = 0.5 if preview else 1.0
    w, h = int(lw * k) // 2 * 2, int(lh * k) // 2 * 2
    if preview:
        subframes = 1
    dur = scene.duration
    if audio:
        dur = ffprobe_duration(audio)
    n = math.ceil(dur * fps - 1e-9)
    scene.duration = n / fps                       # scene length follows the audio (<= 1 frame beyond it)
    workers = max(1, min(workers, n))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="me_seg_"))
    bounds = [round(i * n / workers) for i in range(workers + 1)]
    jobs = [(scene, w, h, fps, bounds[i], bounds[i + 1], tmp / f"seg{i:03d}.mp4", subframes, shutter, seed, crf,
             grain, f"w{i}") for i in range(workers)]
    if workers == 1:
        segs = [_chunk(jobs[0])]
    else:
        with mp.get_context("spawn").Pool(workers) as pool:
            segs = pool.map(_chunk, jobs)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segs))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst)]
    if audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]   # audio untouched in time
    cmd += ["-c:v", "copy", "-movflags", "+faststart", str(out)]
    subprocess.check_call(cmd)
    el = time.perf_counter() - t0
    return {"frames": n, "size": f"{w}x{h}", "fps": fps, "subframes": subframes, "workers": workers,
            "seconds": round(el, 1), "sec_per_frame": round(el / n, 3), "out": str(out)}
