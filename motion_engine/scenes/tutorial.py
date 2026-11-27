"""Self-explaining tutorial video (9 slides, ~61 s). One DOM, one timeline: frame(t) is a pure function.
Every effect the narration describes is the effect actually used on screen (easing, spring, stagger,
motion blur, parallax, glass card, transitions). Only features that exist in the engine are explained."""
from __future__ import annotations
import html, math, random
from pathlib import Path
from ..core.timeline import (spring, ease_out_cubic, ease_in_cubic, ease_in_out_cubic, ease_out_expo,
                             ease_out_back, clamp)
from .hook import load_theme

W, H = 1080, 1920
STARTS = [0.0, 5.0, 12.5, 20.0, 26.5, 33.5, 40.5, 47.5, 54.5]
END = 61.0
TR = 0.7
TRANS = {1: ("reveal_c", "كشف دائري"), 2: ("whip_x", "سحب سريع"), 3: ("zoom", "تكبير عبر المشهد"),
         4: ("wipe_v", "مسح عمودي"), 5: ("whip_up", "سحب سريع للأعلى"), 6: ("reveal_k", "كشف من الزاوية"),
         7: ("zoom", "تكبير عبر المشهد"), 8: ("dissolve", "تلاشٍ")}
TITLES = {1: ("١", "الإيزينغ: لا حركة خطية"), 2: ("٢", "فيزياء الزنبرك"), 3: ("٣", "التتابع والحركة الثانوية"),
          4: ("٤", "تمويه الحركة"), 5: ("٥", "الكاميرا والعمق"), 6: ("٦", "الزجاج والإضاءة"),
          7: ("٧", "خط الإنتاج والأدوات"), 8: ("٨", "ما الجاهز وما القادم")}
CAPTIONS = {
    1: "الخطي يبدو ميكانيكيًا. الإيزينغ يسرّع ويبطّئ كالواقع، والزنبرك يتجاوز الهدف ثم يستقر.",
    2: "القوة والكتلة ثابتتان، والتخميد وحده يغيّر الإحساس: اهتزاز، أو تجاوز خفيف، أو استقرار مباشر.",
    3: "كل عنصر يتأخر 0.11 ثانية عن سابقه، ويتجاوز موضعه قليلًا قبل أن يستقر.",
    4: "كل إطار يُرسم 4 مرات بلحظات متقاربة ثم تُمزج: تمويه حركة حقيقي بغالق 180 درجة.",
    5: "الكاميرا تتحرك فتتحرك الطبقات القريبة أكثر من البعيدة، وهكذا يظهر العمق.",
    6: "طمس حقيقي للخلفية، وظل ناعم، وحد شفاف، ثم تعتيم للأطراف وحبيبات فيلم خفيفة.",
    7: "الخطوات نفسها لكل إطار، والنتيجة حتمية: نفس المدخلات تعطي نفس الإطارات بلا عشوائية.",
    8: "هذا الفيديو نفسه رُندر بهذا المحرك.",
}
CAP_TOP = {8: 1400}
C = {"pink": "#ff5fa2", "orange": "#ffb347", "cyan": "#4dd2ff", "green": "#7cf29c", "grey": "#8a93b2", "dim": "#e6eafb"}
FF = "'Cairo','Tajawal','Noto Sans Arabic','IBM Plex Sans Arabic','Amiri','DejaVu Sans',sans-serif"

CSS = """
__FONTFACE__
:root{--ff:__FF__}
html,body{margin:0;padding:0;width:__OW__px;height:__OH__px;overflow:hidden;background:__BG0__}
#stage{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:0 0;overflow:hidden;background:__BG0__;
 font-family:var(--ff);color:#fff;direction:rtl}
#world{position:absolute;inset:0;transform-origin:50% 50%}
.sbg{position:absolute;inset:0;background:radial-gradient(60% 45% at 30% 25%,__BG1__,__BG0__ 72%),__BG0__}
.blob{position:absolute;border-radius:50%;filter:blur(3px);opacity:.30}
.slide{position:absolute;left:0;top:0;width:1080px;height:1920px;display:none;transform-origin:50% 50%}
.hdr{position:absolute;right:70px;top:250px;display:flex;align-items:center;gap:26px}
.badge{width:96px;height:96px;border-radius:50%;display:flex;align-items:center;justify-content:center;font:800 54px/1 var(--ff);
 background:linear-gradient(135deg,__A1__,__A2__);color:#0b1020;flex:none}
.ttl{font:800 62px/1.2 var(--ff);text-shadow:0 8px 28px rgba(0,0,0,.45)}
.cap{position:absolute;left:70px;right:70px;top:1310px;box-sizing:border-box;padding:34px 40px;border-radius:44px;
 background:rgba(11,16,32,.66);backdrop-filter:blur(30px);-webkit-backdrop-filter:blur(30px);border:2px solid rgba(255,255,255,.22);
 box-shadow:0 30px 70px rgba(0,0,0,.5);display:flex;flex-wrap:wrap;gap:4px 14px;font:600 46px/1.5 var(--ff)}
.cw{display:inline-block}
.chip{position:absolute;padding:10px 26px;border-radius:30px;background:rgba(11,16,32,.85);border:2px solid rgba(255,255,255,.3);
 font:700 36px/1.3 var(--ff);white-space:nowrap}
#tchip{position:absolute;left:50%;top:168px;margin-left:-260px;width:520px;text-align:center;padding:10px 0;border-radius:34px;
 background:rgba(11,16,32,.85);border:2px solid rgba(255,255,255,.35);font:700 36px/1.3 var(--ff);opacity:0}
#vig{position:absolute;inset:0;pointer-events:none;background:radial-gradient(75% 65% at 50% 50%,transparent 55%,rgba(0,0,0,.55) 100%)}
.c0{position:absolute;left:70px;right:70px;text-align:center}
.trk{position:absolute;left:130px;width:560px;height:6px;border-radius:3px;background:rgba(255,255,255,.18)}
.ball{position:absolute;left:0;top:0;width:72px;height:72px;border-radius:50%}
.lab{position:absolute;right:70px;width:290px;display:flex;flex-direction:column;line-height:1.2}
.la{font:800 42px/1.2 var(--ff)}.le{font:600 30px/1.2 var(--ff);color:__DIM__;direction:ltr;text-align:right}
.note{position:absolute;right:70px;font:600 32px/1.3 var(--ff);color:__DIM__}
.leg{position:absolute;right:70px;display:flex;align-items:center;gap:20px;font:700 40px/1.2 var(--ff)}
.leg i{width:34px;height:34px;border-radius:50%;flex:none}
.c6{position:absolute;top:0;left:0;width:120px;height:120px;border-radius:50%;display:flex;align-items:center;justify-content:center;
 font:800 60px/1 var(--ff);color:#0b1020}
.dl{position:absolute;top:0;left:0;width:150px;text-align:center;font:600 30px/1.2 var(--ff);color:__DIM__;direction:ltr}
.dot{position:absolute;top:0;left:0;width:26px;height:26px;border-radius:50%;background:#fff}
.frame{position:absolute;left:90px;top:450px;width:900px;height:740px;border-radius:40px;overflow:hidden;
 border:2px solid rgba(255,255,255,.25);background:linear-gradient(180deg,#0e1738,#0b1020)}
.ly{position:absolute;left:-230px;top:0;width:1360px;height:740px}
.ly div{position:absolute;border-radius:50%}
.stg{position:absolute;left:90px;top:430px;width:900px;height:760px;border-radius:40px;overflow:hidden;
 border:2px solid rgba(255,255,255,.2);background:#0b1020}
.sb{position:absolute;left:0;top:0;border-radius:50%;filter:blur(2px)}
.gc{position:absolute;left:240px;top:620px;width:600px;height:320px;box-sizing:border-box;border-radius:56px;
 background:rgba(11,16,32,.66);backdrop-filter:blur(30px);-webkit-backdrop-filter:blur(30px);
 border:2px solid rgba(255,255,255,.35);box-shadow:0 40px 90px rgba(0,0,0,.6);display:flex;flex-direction:column;
 align-items:center;justify-content:center;gap:6px}
.gc b{font:800 62px/1.2 var(--ff);direction:ltr}.gc span{font:600 38px/1.3 var(--ff)}
.ovl{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:visible}
.node{position:absolute;left:100px;width:880px;height:118px;box-sizing:border-box;border-radius:30px;padding:0 36px;
 background:rgba(11,16,32,.8);border:2px solid rgba(255,255,255,.22);display:flex;align-items:center;gap:30px}
.node b{font:800 40px/1.2 var(--ff);direction:ltr;flex:none;min-width:290px;text-align:right;white-space:nowrap}
.node span{font:600 32px/1.3 var(--ff);white-space:nowrap}
.tools{position:absolute;left:70px;right:70px;top:1195px;text-align:center;direction:ltr;font:700 32px/1.3 var(--ff);color:__DIM__;white-space:nowrap}
.pill{position:absolute;right:70px;padding:8px 34px;border-radius:30px;font:800 44px/1.3 var(--ff);color:#0b1020}
.it{position:absolute;right:70px;display:flex;align-items:center;gap:22px;font:600 38px/1.3 var(--ff)}
.it i{width:22px;height:22px;border-radius:50%;flex:none}
"""


def _r(x, n=3): return round(x, n)
def L(s): return f"<bdi>{html.escape(s)}</bdi>"
def tf(x=0.0, y=0.0, s=1.0, rot=0.0): return f"translate({x:.2f}px,{y:.2f}px) rotate({rot:.2f}deg) scale({s:.3f})"
def blur(b): return f"blur({b:.2f}px)" if b > 0.05 else "none"


def trans_style(kind, u, enter):
    e = ease_in_out_cubic(u)
    if kind == "reveal_c": return {"c": f"circle({e * 1300:.1f}px at 50% 50%)"} if enter else {}
    if kind == "reveal_k": return {"c": f"circle({e * 2400:.1f}px at 100% 0%)"} if enter else {}
    if kind == "wipe_v": return {"c": f"inset({(1 - e) * 100:.2f}% 0% 0% 0%)"} if enter else {}
    b = 20 * math.sin(math.pi * u)
    if kind == "whip_x":
        return {"t": f"translateX({-(1 - e) * 1080:.1f}px)", "f": blur(b)} if enter else {"t": f"translateX({e * 1080:.1f}px)", "f": blur(b)}
    if kind == "whip_up":
        return {"t": f"translateY({(1 - e) * 1920:.1f}px)", "f": blur(b)} if enter else {"t": f"translateY({-e * 1920:.1f}px)", "f": blur(b)}
    if kind == "zoom":
        return ({"t": f"scale({0.7 + 0.3 * e:.4f})", "o": _r(e), "f": blur(8 * (1 - e))} if enter
                else {"t": f"scale({1 + 1.4 * e:.4f})", "o": _r(1 - e), "f": blur(10 * e)})
    if kind == "dissolve":
        return {"o": _r(e), "t": f"scale({1.05 - 0.05 * e:.4f})"} if enter else {"o": _r(1 - e)}
    return {}


Y1 = [470 + k * 165 for k in range(5)]
S1_ROWS = [("خطي", "Linear", C["grey"]), ("تباطؤ ناعم", "Cubic", C["cyan"]), ("تباطؤ حاد", "Expo", C["green"]),
           ("تجاوز", "Back", C["orange"]), ("زنبرك", "Spring", C["pink"])]
DAMPS = [6.0, 15.0, 2 * math.sqrt(180.0)]
S2_COL = [C["pink"], C["orange"], C["green"]]
S2_TXT = ["damping = 6 — يهتز كثيرًا", "damping = 15 — تجاوز خفيف", "damping ≈ 26.8 — استقرار بلا ارتداد"]
CH_COL = [C["pink"], C["orange"], C["green"], C["cyan"], "#b69cff", "#ffe066"]
NODES = [("Timeline", "حالة كل عنصر عند اللحظة t"), ("Chromium", "رسم الإطار بعربية سليمة"),
         ("Motion Blur", "دمج 4 لقطات فرعية"), ("Grain + Dither", "حبيبات ببذرة ثابتة"),
         ("ffmpeg", "H.264 · CRF 16 · bt709")]
READY = ["فيزياء الزنبرك والإيزينغ", "التتابع والحركة الثانوية", "تمويه حركة حقيقي", "بطاقات زجاجية وكاميرا وعمق",
         "٥ انتقالات: كشف وسحب وتكبير ومسح وتلاشٍ", "رندر حتمي ومتوازٍ"]
SOON = ["الصوت والموسيقى ومعايرة LUFS", "مزامنة الكلام وKaraoke", "الثيمات والمكتبة والقوالب", "المخطط التلقائي والتحقق الشامل"]
CHART = dict(x0=20, w=860, y0=500, h=480, ymax=1.7, T=2.0)


def _py(v): return CHART["y0"] - v / CHART["ymax"] * CHART["h"]
def _px(t): return CHART["x0"] + t / CHART["T"] * CHART["w"]


class TutorialScene:
    lw, lh = W, H

    def __init__(self, theme: str = "tech"):
        self.duration = END
        self.theme = load_theme(theme)
        rnd = random.Random(11)
        self.far = [(rnd.uniform(-200, 1100), rnd.uniform(20, 700), rnd.uniform(10, 22)) for _ in range(16)]
        self.mid = [(rnd.uniform(-200, 1060), rnd.uniform(40, 640), rnd.uniform(60, 100)) for _ in range(9)]
        self.near = [(rnd.uniform(-180, 1000), rnd.uniform(100, 640), rnd.uniform(170, 260)) for _ in range(5)]
        self.words = {i: c.split() for i, c in CAPTIONS.items()}

    # ------------------------------------------------------------------ HTML
    def _hdr(self, i):
        n, t = TITLES[i]
        return f'<div class="hdr" id="h{i}"><span class="badge">{n}</span><span class="ttl">{html.escape(t)}</span></div>'

    def _cap(self, i):
        w = "".join(f'<span class="cw" id="c{i}_{j}">{html.escape(x)}</span>' for j, x in enumerate(self.words[i]))
        top = CAP_TOP.get(i, 1310)
        return f'<div class="cap" id="cap{i}" style="top:{top}px">{w}</div>'

    def _slide(self, i, inner):
        bg = ('<div class="sbg"></div>'
              f'<div class="blob" id="bb0_{i}" style="width:420px;height:420px;left:58%;top:12%;background:linear-gradient(135deg,{C["pink"]},{C["orange"]})"></div>'
              f'<div class="blob" id="bb1_{i}" style="width:320px;height:320px;left:4%;top:64%;background:linear-gradient(135deg,{C["orange"]},{C["pink"]})"></div>')
        return f'<section class="slide" id="sl{i}" style="z-index:{i}">{bg}{inner}</section>'

    def _s0(self):
        ring = ('<svg id="ring0" style="position:absolute;left:340px;top:430px" width="400" height="400" viewBox="0 0 400 400" fill="none">'
                f'<circle cx="200" cy="200" r="185" stroke="{C["cyan"]}" stroke-width="6" stroke-linecap="round" stroke-dasharray="260 900" opacity=".9"/>'
                f'<circle cx="200" cy="200" r="185" stroke="{C["pink"]}" stroke-width="6" stroke-linecap="round" stroke-dasharray="180 980" stroke-dashoffset="-520" opacity=".9"/></svg>')
        orb = (f'<div id="orb0" style="position:absolute;left:390px;top:480px;width:300px;height:300px;border-radius:50%;'
               f'background:linear-gradient(135deg,{C["pink"]},{C["orange"]});box-shadow:0 30px 80px rgba(255,95,162,.35)"></div>')
        txt = ('<div class="c0" id="t0a" style="top:880px;font:800 112px/1.1 var(--ff);direction:ltr">Motion Engine</div>'
               '<div class="c0" id="t0b" style="top:1040px;font:800 84px/1.2 var(--ff)">فيديو يشرح نفسه</div>'
               f'<div class="c0" id="t0c" style="top:1200px;font:600 46px/1.5 var(--ff);color:{C["dim"]}">كل حركة تراها مرسومة بالكود: بلا برامج مونتاج وبلا أي {L("API")}</div>')
        return self._slide(0, orb + ring + txt)

    def _s1(self):
        s = self._hdr(1)
        for k, (ar, en, col) in enumerate(S1_ROWS):
            cy = Y1[k]
            s += f'<div class="trk" id="trk1_{k}" style="top:{cy - 3}px"></div>'
            s += f'<div class="ball" id="b1_{k}" style="background:{col};box-shadow:0 0 40px {col}66"></div>'
            s += f'<div class="lab" id="lab1_{k}" style="top:{cy - 46}px"><span class="la">{ar}</span><span class="le">{L(en)}</span></div>'
        return self._slide(1, s + self._cap(1))

    def _s2(self):
        s = self._hdr(2)
        s += f'<div class="note" id="note2" style="top:410px;direction:ltr">stiffness = 180 · mass = 1</div>'
        paths = ""
        for k, d in enumerate(DAMPS):
            pts = " L".join(f"{_px(i * 0.02):.1f},{_py(spring(i * 0.02, 180, d)):.1f}" for i in range(101))
            paths += (f'<path id="pa2_{k}" d="M{pts}" pathLength="1" stroke="{S2_COL[k]}" stroke-width="7" fill="none" '
                      f'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1" stroke-dashoffset="1"/>')
        dots = "".join(f'<circle id="d2_{k}" r="13" fill="{S2_COL[k]}" cx="20" cy="500" opacity="0"/>' for k in range(3))
        yt = _py(1.0)
        svg = (f'<svg id="chart2" style="position:absolute;left:90px;top:470px" width="900" height="520" viewBox="0 0 900 520">'
               f'<line x1="20" y1="{yt:.1f}" x2="880" y2="{yt:.1f}" stroke="#fff" stroke-opacity=".35" stroke-dasharray="10 10" stroke-width="3"/>'
               f'<line x1="20" y1="500" x2="880" y2="500" stroke="#fff" stroke-opacity=".25" stroke-width="3"/>'
               f'{paths}<line id="cur2" x1="20" y1="10" x2="20" y2="505" stroke="#fff" stroke-opacity=".55" stroke-width="3"/>{dots}</svg>')
        s += svg
        for k in range(3):
            s += (f'<div class="leg" id="leg2_{k}" style="top:{1030 + k * 76}px"><i style="background:{S2_COL[k]}"></i>'
                  f'<span>{html.escape(S2_TXT[k])}</span></div>')
        return self._slide(2, s + self._cap(2))

    def _s3(self):
        s = self._hdr(3)
        for k in range(6):
            s += f'<div class="c6" id="ch3_{k}" style="background:linear-gradient(135deg,{CH_COL[k]},#ffffff55)">{"١٢٣٤٥٦"[k]}</div>'
            s += f'<div class="dl" id="dl3_{k}">+{L(f"{k * 0.11:.2f}")}s</div>'
            s += f'<div class="dot" id="dt3_{k}"></div>'
        s += '<div id="tl3" style="position:absolute;left:155px;width:770px;top:1000px;height:4px;border-radius:2px;background:rgba(255,255,255,.2)"></div>'
        return self._slide(3, s + self._cap(3))

    def _s4(self):
        s = self._hdr(4)
        s += '<div class="trk" id="trk4" style="top:617px;left:100px;width:880px"></div>'
        s += f'<div class="note" id="note4" style="top:540px">رسم مُضخَّم للتوضيح</div>'
        for k in range(4):
            s += f'<div class="ball" id="g4_{k}" style="width:100px;height:100px;background:{C["pink"]}"></div>'
        s += f'<div class="ball" id="b4" style="width:100px;height:100px;background:{C["orange"]};box-shadow:0 0 50px {C["orange"]}88"></div>'
        for k in range(4):
            s += f'<div class="ball" id="s4_{k}" style="width:80px;height:80px;background:{C["pink"]}"></div>'
        s += (f'<div class="ball" id="res4" style="width:200px;height:90px;border-radius:50%;background:linear-gradient(90deg,{C["pink"]},{C["orange"]});filter:blur(12px)"></div>')
        s += '<svg id="arr4" style="position:absolute;left:470px;top:1010px" width="110" height="60" viewBox="0 0 110 60" fill="none"><path d="M100 30H12M36 8L10 30L36 52" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        s += '<div class="note" id="n4a" style="top:1110px;right:200px">٤ لقطات فرعية</div>'
        s += '<div class="note" id="n4b" style="top:1110px;right:690px">إطار واحد ممزوج</div>'
        return self._slide(4, s + self._cap(4))

    def _s5(self):
        s = self._hdr(5)
        far = "".join(f'<div style="left:{x:.0f}px;top:{y:.0f}px;width:{r_:.0f}px;height:{r_:.0f}px;background:rgba(143,164,255,.55)"></div>' for x, y, r_ in self.far)
        mid = "".join(f'<div style="left:{x:.0f}px;top:{y:.0f}px;width:{r_:.0f}px;height:{r_:.0f}px;border-radius:22%;background:rgba(77,210,255,.6)"></div>' for x, y, r_ in self.mid)
        cols = [C["pink"], C["orange"]]
        near = "".join(f'<div style="left:{x:.0f}px;top:{y:.0f}px;width:{r_:.0f}px;height:{r_:.0f}px;background:{cols[n % 2]};opacity:.6;filter:blur(6px)"></div>' for n, (x, y, r_) in enumerate(self.near))
        s += f'<div class="frame"><div class="ly" id="ly0">{far}</div><div class="ly" id="ly1">{mid}</div><div class="ly" id="ly2">{near}</div></div>'
        for k, (txt, col) in enumerate([("بعيد ×0.25", "#8fa4ff"), ("متوسط ×0.6", C["cyan"]), ("قريب ×1.2", C["pink"])]):
            s += (f'<div class="leg" id="leg5_{k}" style="top:1215px;right:{70 + k * 320}px;font-size:34px"><i style="background:{col}"></i>'
                  f'<span>{html.escape(txt)}</span></div>')
        return self._slide(5, s + self._cap(5))

    def _s6(self):
        s = self._hdr(6)
        bl = "".join(f'<div class="sb" id="sb6_{k}" style="width:{w}px;height:{w}px;background:{c}"></div>'
                     for k, (w, c) in enumerate([(360, C["pink"]), (320, C["orange"]), (300, C["cyan"])]))
        s += f'<div class="stg" id="stg6">{bl}</div>'
        s += '<div class="gc" id="gc6"><b>Glassmorphism</b><span>زجاج حقيقي</span></div>'
        paths = [("M770 528 L800 618", 0), ("M250 528 L330 700", 1), ("M770 1118 L760 972", 2)]
        s += '<svg class="ovl" viewBox="0 0 1080 1920">' + "".join(
            f'<path id="co6_{k}" d="{d}" pathLength="1" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" stroke-dasharray="1" stroke-dashoffset="1"/>'
            for d, k in paths) + '</svg>'
        for k, (txt, x, y) in enumerate([("حد شفاف", 640, 470), ("طمس الخلفية", 100, 470), ("ظل ناعم", 640, 1118)]):
            s += f'<div class="chip" id="cl6_{k}" style="left:{x}px;top:{y}px">{txt}</div>'
        return self._slide(6, s + self._cap(6))

    def _s7(self):
        s = self._hdr(7)
        for k, (en, ar) in enumerate(NODES):
            top = 430 + k * 152
            s += f'<div class="node" id="n7_{k}" style="top:{top}px"><b>{html.escape(en)}</b><span>{html.escape(ar)}</span></div>'
            if k < 4:
                s += (f'<svg id="ar7_{k}" style="position:absolute;left:520px;top:{top + 122}px" width="40" height="26" viewBox="0 0 40 26">'
                      f'<path d="M4 4L20 22L36 4" stroke="#fff" stroke-opacity=".7" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')
        s += '<div class="tools" id="tools7">Python · Playwright · NumPy · ffmpeg</div>'
        return self._slide(7, s + self._cap(7))

    def _s8(self):
        s = self._hdr(8)
        s += f'<div class="pill" id="pl8_0" style="top:375px;background:{C["green"]}">جاهز الآن</div>'
        for k, txt in enumerate(READY):
            s += f'<div class="it" id="it8_{k}" style="top:{465 + k * 60}px"><i style="background:{C["green"]}"></i><span>{html.escape(txt)}</span></div>'
        s += f'<div class="pill" id="pl8_1" style="top:905px;background:{C["grey"]}">قادم</div>'
        for k, txt in enumerate(SOON):
            s += f'<div class="it" id="it8_{6 + k}" style="top:{995 + k * 60}px"><i style="background:{C["grey"]}"></i><span>{html.escape(txt)}</span></div>'
        return self._slide(8, s + self._cap(8))

    def html(self, out_w: int, out_h: int, fonts_dir: Path | None = None) -> str:
        c = self.theme["colors"]
        fontface = ""
        if fonts_dir and fonts_dir.exists():
            for f in sorted(fonts_dir.glob("*.ttf")) + sorted(fonts_dir.glob("*.otf")):
                fam = f.stem.split("-")[0]
                w = 700 if "Bold" in f.stem or "SemiBold" in f.stem else 400
                fontface += f"@font-face{{font-family:'{fam}';font-weight:{w};src:url('file://{f.resolve()}')}}\n"
        css = CSS
        for k, v in {"__FONTFACE__": fontface, "__FF__": FF, "__OW__": out_w, "__OH__": out_h, "__BG0__": c["bg0"], "__BG1__": c["bg1"],
                     "__A1__": c["accent1"], "__A2__": c["accent2"], "__DIM__": C["dim"]}.items():
            css = css.replace(k, str(v))
        slides = "".join([self._s0(), self._s1(), self._s2(), self._s3(), self._s4(), self._s5(), self._s6(), self._s7(), self._s8()])
        chip = '<div id="tchip"><span>انتقال: </span><b id="tchipx"></b></div>'
        js = """const E={};window.setScale=k=>{document.getElementById('stage').style.transform='scale('+k+')'};
window.setState=s=>{for(const id in s){const e=E[id]||(E[id]=document.getElementById(id));if(!e)continue;const d=s[id];
 if(d.t!==undefined)e.style.transform=d.t;if(d.o!==undefined)e.style.opacity=d.o;if(d.f!==undefined)e.style.filter=d.f;
 if(d.c!==undefined)e.style.clipPath=d.c;if(d.d!==undefined)e.style.display=d.d;
 if(d.s){for(const k in d.s)e.style[k]=d.s[k];}
 if(d.a){for(const k in d.a)e.setAttribute(k,d.a[k]);}
 if(d.x!==undefined&&e.textContent!==d.x)e.textContent=d.x;}};"""
        return (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>'
                f'<div id="stage"><div id="world">{slides}</div>{chip}<div id="vig"></div></div><script>{js}</script></body></html>')

    # ----------------------------------------------------------------- state(t)
    def state(self, t: float) -> dict:
        st = {"world": {"t": tf(8 * math.sin(0.5 * t), 6 * math.sin(0.7 * t), 1 + 0.012 * math.sin(0.4 * t + 1), 0.25 * math.sin(0.3 * t))},
              }
        b0 = {"t": tf(70 * math.sin(0.5 * t), 50 * math.cos(0.4 * t), 1 + 0.06 * math.sin(1.1 * t))}
        b1 = {"t": tf(-60 * math.cos(0.45 * t), 40 * math.sin(0.5 * t + 2), 1 + 0.05 * math.sin(0.9 * t + 1))}
        for i in range(9):
            a = STARTS[i]
            b = STARTS[i + 1] + TR if i < 8 else END + 1
            if not (a <= t < b):
                st[f"sl{i}"] = {"d": "none"}
                continue
            base = {"d": "block", "t": "none", "o": 1, "f": "none", "c": "none"}
            if i >= 1 and t < a + TR:
                base.update(trans_style(TRANS[i][0], (t - a) / TR, True))
            if i < 8 and t >= STARTS[i + 1]:
                base.update(trans_style(TRANS[i + 1][0], (t - STARTS[i + 1]) / TR, False))
            st[f"sl{i}"] = base
            st[f"bb0_{i}"], st[f"bb1_{i}"] = b0, b1
            st.update(getattr(self, f"_c{i}")(t - a))
            if i >= 1:
                st.update(self._std(i, t - a))
        # transition label chip
        show, label = 0.0, ""
        for j, (_, name) in TRANS.items():
            lo, hi = STARTS[j] - 0.15, STARTS[j] + TR + 0.15
            if lo <= t <= hi:
                show = min(clamp((t - lo) / 0.2), clamp((hi - t) / 0.2)); label = name
        st["tchip"] = {"o": _r(show)}
        if label:
            st["tchipx"] = {"x": label}
        return st

    def _std(self, i, lt):
        st = {}
        p = spring(lt - 0.45, 200, 17)
        st[f"h{i}"] = {"t": tf(0, (1 - p) * 70), "o": _r(ease_out_cubic((lt - 0.45) / 0.4))}
        p0 = ease_out_expo((lt - 0.9) / 0.5)
        st[f"cap{i}"] = {"t": tf(0, (1 - p0) * 60), "o": _r(clamp(p0 * 1.4))}
        for j in range(len(self.words[i])):
            wl = lt - 1.1 - j * 0.085
            pw = spring(wl, 220, 18)
            op = ease_out_cubic(wl / 0.3)
            st[f"c{i}_{j}"] = {"t": tf(0, (1 - pw) * 40, 0.9 + 0.1 * pw), "o": _r(op), "f": blur((1 - op) * 8)}
        return st

    def _c0(self, lt):
        p = spring(lt - 0.2, 120, 14)
        st = {"orb0": {"t": tf(0, 0, 0.4 + 0.6 * p + 0.03 * math.sin(lt * 1.8)), "o": _r(clamp(lt / 0.4))},
              "ring0": {"t": tf(0, 0, 1 + 0.04 * math.sin(lt * 1.3), lt * 25), "o": _r(clamp((lt - 0.2) / 0.5))}}
        for key, s0 in (("t0a", 0.7), ("t0b", 1.1), ("t0c", 1.7)):
            q = spring(lt - s0, 170, 15)
            st[key] = {"t": tf(0, (1 - q) * 80), "o": _r(ease_out_cubic((lt - s0) / 0.4))}
        return st

    def _c1(self, lt):
        st = {}
        for k in range(5):
            e = lt - 0.8 - k * 0.1
            st[f"lab1_{k}"] = {"t": tf((1 - ease_out_cubic(e / 0.5)) * 60, 0), "o": _r(ease_out_cubic(e / 0.4))}
            st[f"trk1_{k}"] = {"o": _r(ease_out_cubic(e / 0.4))}
            ph = (lt - 1.6) % 3.4
            u = clamp(ph / 2.4)
            pr = [u, ease_out_cubic(u), ease_out_expo(u), ease_out_back(u), spring(ph, 60, 7.5)][k]
            cx = 670 - 510 * pr
            vis = clamp(ph / 0.2) * (1 - clamp((ph - 3.0) / 0.4)) if lt >= 1.6 else 0.0
            st[f"b1_{k}"] = {"t": tf(cx - 36, Y1[k] - 36, 1 + 0.03 * math.sin(lt * 4 + k)), "o": _r(vis)}
        return st

    def _c2(self, lt):
        st = {"note2": {"o": _r(ease_out_cubic((lt - 0.7) / 0.4))}, "chart2": {"o": _r(ease_out_cubic((lt - 0.6) / 0.4))}}
        lt0 = lt - 1.0
        k_cycle = math.floor(lt0 / 2.8) if lt0 >= 0 else -1
        c = min(lt0 % 2.8, CHART["T"]) if lt0 >= 0 else 0.0
        vis = 0.0 if lt0 < 0 else clamp(c / 0.15) * (1 - clamp((lt0 % 2.8 - 2.3) / 0.4))
        for k, d in enumerate(DAMPS):
            off = 1.0 if lt0 < 0 else (1 - clamp(c / CHART["T"]) if k_cycle == 0 else 0.0)
            st[f"pa2_{k}"] = {"a": {"stroke-dashoffset": f"{off:.4f}"}}
            st[f"d2_{k}"] = {"a": {"cx": f"{_px(c):.1f}", "cy": f"{_py(spring(c, 180, d)):.1f}"}, "o": _r(vis)}
            e = lt - 1.4 - k * 0.15
            st[f"leg2_{k}"] = {"t": tf((1 - ease_out_cubic(e / 0.5)) * 60, 0), "o": _r(ease_out_cubic(e / 0.4))}
        st["cur2"] = {"a": {"x1": f"{_px(c):.1f}", "x2": f"{_px(c):.1f}"}, "o": _r(vis * 0.8)}
        return st

    def _c3(self, lt):
        st = {}
        c = (lt - 1.0) % 3.8 if lt >= 1.0 else -1.0
        for k in range(6):
            cx = 925 - k * 154
            e = c - k * 0.11
            p = spring(e, 170, 13) if c >= 0 else 0.0
            op = ease_out_cubic(e / 0.25) if c >= 0 else 0.0
            q = ease_in_cubic((c - 3.0 - k * 0.06) / 0.35) if c >= 0 else 0.0
            yoff = (1 - p) * 260 + q * 60
            op *= 1 - q
            sc = (0.6 + 0.4 * p) * (1 + 0.025 * math.sin(lt * 3 + k))
            st[f"ch3_{k}"] = {"t": tf(cx - 60, 760 - 60 + yoff, sc), "o": _r(op)}
            st[f"dl3_{k}"] = {"t": tf(cx - 75, 880), "o": _r(clamp(op * 1.2))}
            lit = clamp(e / 0.2) * (1 - q) if c >= 0 else 0.0
            st[f"dt3_{k}"] = {"t": tf(cx - 13, 989, 0.5 + 0.7 * lit), "o": _r(0.25 + 0.75 * lit)}
        st["tl3"] = {"o": _r(ease_out_cubic((lt - 0.8) / 0.4))}
        return st

    def _c4(self, lt):
        st = {"trk4": {"o": _r(ease_out_cubic((lt - 0.8) / 0.4))}, "note4": {"o": _r(ease_out_cubic((lt - 0.9) / 0.4))}}
        ph = (lt - 1.2) % 2.4 if lt >= 1.2 else -1.0

        def pos(tt):
            return 940 - 820 * ease_in_out_cubic(clamp(tt / 0.9))
        vis = 0.0 if ph < 0 else clamp(ph / 0.15) * (1 - clamp((ph - 1.4) / 0.4))
        x = pos(max(ph, 0.0))
        st["b4"] = {"t": tf(x - 50, 617 - 50 + 3), "o": _r(vis)}
        for k in range(4):
            xk = pos(max(ph + (k - 1.5) * 0.045, 0.0))
            st[f"g4_{k}"] = {"t": tf(xk - 50, 617 - 50 + 3), "o": _r(0.3 * vis)}
        pc = (lt - 1.5) % 1.6
        for k in range(4):
            pulse = math.exp(-(((pc / 0.4) - k - 0.5) * 1.3) ** 2)
            st[f"s4_{k}"] = {"t": tf(770 + (1.5 - k) * 34 - 40, 1010 - 40 + 30, 1 + 0.15 * pulse), "o": _r(0.4 + 0.6 * pulse)}
        st["res4"] = {"t": tf(330 - 100, 1040 - 45 + 30, 1 + 0.05 * math.sin(lt * 3)), "o": _r(clamp((lt - 1.0) / 0.4) * 0.95)}
        st["arr4"] = {"o": _r(clamp((lt - 1.0) / 0.4)), "t": tf(0, 30)}
        st["n4a"] = {"o": _r(clamp((lt - 1.0) / 0.4))}
        st["n4b"] = {"o": _r(clamp((lt - 1.0) / 0.4))}
        return st

    def _c5(self, lt):
        cam = 150 * math.sin(0.9 * lt - 0.5)
        st = {f"ly{k}": {"t": f"translateX({-cam * f:.2f}px)"} for k, f in enumerate((0.25, 0.6, 1.2))}
        for k in range(3):
            e = lt - 1.3 - k * 0.15
            st[f"leg5_{k}"] = {"t": tf(0, (1 - ease_out_cubic(e / 0.5)) * 40), "o": _r(ease_out_cubic(e / 0.4))}
        return st

    def _c6(self, lt):
        st = {}
        for k in range(3):
            st[f"sb6_{k}"] = {"t": tf(120 + 280 * math.sin(0.8 * lt + k * 2.1) + k * 120,
                                       80 + 220 * math.cos(0.65 * lt + k * 1.7) + k * 90, 1 + 0.08 * math.sin(lt + k))}
        e = lt - 0.7
        st["stg6"] = {"o": _r(ease_out_cubic(e / 0.4))}
        pg = spring(e - 0.15, 170, 15)
        st["gc6"] = {"t": tf(0, (1 - pg) * 90, 0.9 + 0.1 * pg + 0.01 * math.sin(lt * 1.4)), "o": _r(ease_out_cubic((e - 0.1) / 0.4))}
        for k in range(3):
            ec = lt - 1.8 - k * 0.5
            st[f"co6_{k}"] = {"a": {"stroke-dashoffset": f"{1 - ease_out_cubic(ec / 0.5):.4f}"}}
            st[f"cl6_{k}"] = {"t": tf(0, (1 - spring(ec + 0.2, 200, 18)) * 30), "o": _r(ease_out_cubic((ec + 0.2) / 0.3))}
        return st

    def _c7(self, lt):
        st = {}
        ph = ((lt - 1.2) % 3.4) / 0.62 if lt >= 1.2 else -9.0
        for k in range(5):
            e = lt - 0.8 - k * 0.12
            p = spring(e, 190, 17)
            pulse = math.exp(-((ph - (k + 0.5)) * 1.4) ** 2) if ph > -5 else 0.0
            st[f"n7_{k}"] = {"t": tf((1 - p) * 140, 0), "o": _r(ease_out_cubic(e / 0.3)),
                              "s": {"borderColor": f"rgba(255,255,255,{0.22 + 0.55 * pulse:.3f})",
                                    "boxShadow": f"0 0 {55 * pulse:.1f}px rgba(255,95,162,{0.75 * pulse:.3f})"}}
            if k < 4:
                st[f"ar7_{k}"] = {"o": _r(ease_out_cubic((e - 0.1) / 0.3) * (0.5 + 0.5 * math.exp(-((ph - (k + 1.0)) * 1.4) ** 2) if ph > -5 else 0.5))}
        st["tools7"] = {"o": _r(ease_out_cubic((lt - 1.6) / 0.4))}
        return st

    def _c8(self, lt):
        st = {}
        for k in range(2):
            e = lt - (0.7 if k == 0 else 1.9)
            st[f"pl8_{k}"] = {"t": tf((1 - spring(e, 200, 17)) * 120, 0), "o": _r(ease_out_cubic(e / 0.3))}
        for k in range(10):
            e = lt - (1.0 if k < 6 else 2.1) - (k if k < 6 else k - 6) * 0.11
            st[f"it8_{k}"] = {"t": tf((1 - spring(e, 190, 17)) * 120, 0), "o": _r(ease_out_cubic(e / 0.3))}
        return st
