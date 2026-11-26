"""Hook scene (M1 reference scene): glass card + word-by-word spring reveal over a drifting,
parallax background with slow camera motion. frame(t) is a pure function of t."""
from __future__ import annotations
import html, json, math
from pathlib import Path
from ..core.timeline import Track, spring, ease_out_cubic, ease_in_out_cubic, stagger, clamp
from ..design.color import hex_to_rgb

HERE = Path(__file__).parent
THEMES = HERE.parent / "design" / "themes"
ASPECTS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}


def load_theme(name: str) -> dict:
    return json.loads((THEMES / f"{name}.json").read_text(encoding="utf-8"))


def _r(x: float) -> float:
    return round(x, 3)


class HookScene:
    def __init__(self, text: str, duration: float = 4.0, theme: str = "tech", aspect: str = "9:16", variant: int = 0):
        self.variant = variant
        self.sgn = -1.0 if variant % 2 else 1.0
        self.text, self.duration, self.theme_name, self.aspect = text, duration, theme, aspect
        self.theme = load_theme(theme)
        self.words = text.split()
        if not self.words:
            raise ValueError("text is empty")
        self.lw, self.lh = ASPECTS[aspect]
        m = self.theme["motion"]
        self.starts = stagger(len(self.words), m["stagger"], start=0.35)
        z0, z1 = (1.0, 1.07) if variant % 2 == 0 else (1.07, 1.0)
        self.cam_scale = Track([(0, z0), (duration, z1, "in_out_cubic")])
        self.card_in = Track([(0, 0.0), (0.45, 1.0, "out_expo")])

    # ---- pure frame(t) -> state ----
    def state(self, t: float) -> dict:
        m = self.theme["motion"]
        d = max(self.duration, 1e-6)
        u = clamp(t / d)
        cam = {"x": _r(self.sgn * 18 * math.sin(t * 0.55)), "y": _r(-26 * u + 10 * math.sin(t * 0.8 + 1.0)),
               "rot": _r(self.sgn * 0.5 * math.sin(t * 0.37)), "scale": _r(self.cam_scale(t))}
        # parallax: background layers move with different depth factors; "breathing" scale
        blobs = [
            {"x": _r(self.sgn * (70 * math.sin(t * 0.9) - 40 * u * 1.6)), "y": _r(50 * math.cos(t * 0.7) - 90 * u),
             "s": _r(1.0 + 0.06 * math.sin(t * 1.6))},
            {"x": _r(self.sgn * (-60 * math.cos(t * 0.6) + 30 * u)), "y": _r(40 * math.sin(t * 0.85 + 2.0) - 40 * u),
             "s": _r(1.0 + 0.05 * math.sin(t * 1.3 + 1.0))},
        ]
        ci = self.card_in(t)
        card = {"opacity": _r(clamp(ci * 1.4)), "y": _r((1 - ci) * 70), "scale": _r(0.92 + 0.08 * ci + 0.01 * math.sin(t * 1.4))}
        words = []
        for s0 in self.starts:
            lt = t - s0
            p = spring(lt, m["stiffness"], m["damping"])           # overshoot = secondary motion
            op = ease_out_cubic(lt / 0.35)
            words.append({"opacity": _r(op), "y": _r((1 - p) * 90), "scale": _r(0.85 + 0.15 * p),
                          "blur": _r((1 - op) * 14)})
        return {"cam": cam, "blobs": blobs, "card": card, "words": words}

    # ---- HTML ----
    def html(self, out_w: int, out_h: int, fonts_dir: Path | None = None) -> str:
        th, c = self.theme, self.theme["colors"]
        vertical = self.aspect == "9:16"
        fontface = ""
        if fonts_dir and fonts_dir.exists():
            for f in sorted(fonts_dir.glob("*.ttf")) + sorted(fonts_dir.glob("*.otf")):
                fam = f.stem.split("-")[0]
                w = 700 if "Bold" in f.stem or "SemiBold" in f.stem else 400
                fontface += f"@font-face{{font-family:'{fam}';font-weight:{w};src:url('file://{f.resolve()}')}}\n"
        words = "".join(f'<span class="w">{html.escape(w)}</span>' for w in self.words)
        base = min(self.lw, self.lh)
        rep = {
            "__FONTFACE__": fontface, "__OW__": out_w, "__OH__": out_h, "__LW__": self.lw, "__LH__": self.lh,
            "__BG0__": c["bg0"], "__BG1__": c["bg1"], "__A1__": c["accent1"], "__A2__": c["accent2"], "__TEXT__": c["text"],
            "__B0__": int(base * 0.36), "__B1__": int(base * 0.28),
            "__SAFE_TOP__": 150 if vertical else 60, "__SAFE_BOT__": 300 if vertical else 60,
            "__PAD__": int(base * 0.06), "__RADIUS__": th["radius"], "__GAP__": 8, "__WGAP__": 26,
            "__CARD_RGB__": ",".join(map(str, hex_to_rgb(c["card"]))), "__CARD_A__": th["card_alpha"],
            "__FS__": int(base * 0.092), "__WORDS__": words,
        }
        s = (HERE / "hook.html").read_text(encoding="utf-8")
        for k, v in rep.items():
            s = s.replace(k, str(v))
        return s
