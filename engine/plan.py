import json, re
from pathlib import Path
KW = [("هاتف","phone"),("جوال","phone"),("تطبيق","phone"),("كود","code"),("برمج","code"),("ملف","folder"),("اوامر","terminal"),("امر","terminal"),("فكر","bulb"),("ذكاء","spark"),("مشروع","rocket"),("تعليق","chat"),("رساله","mail"),("مال","money"),("ربح","money"),("نمو","chart"),("احصاء","chart"),("امان","shield"),("حماي","shield"),("سرع","bolt"),("وقت","clock"),("كتاب","book"),("تعلم","book"),("فيديو","play"),("صور","image"),("كاميرا","camera"),("انترنت","globe"),("موقع","globe"),("سحاب","cloud"),("تحميل","download"),("هدي","gift"),("شراء","cart"),
      ("phone","phone"),("app","phone"),("code","code"),("file","folder"),("idea","bulb"),("money","money"),("growth","chart"),("secure","shield"),("fast","bolt"),("time","clock"),("book","book"),("video","play"),("photo","image")]
def norm(s):
    s = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", s)
    return s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي").lower()
def icon_for(line):
    n = norm(line)
    for k, ic in KW:
        if k in n:
            return ic
    return "spark"
def visual_spec(line, duration, final=False):
    """Choose a safe built-in visual macro from clear Arabic intent signals."""
    n = norm(line)
    if any(k in n for k in ("ثلاث خطوات", "خطوات", "مراحل")) and duration >= 1.8:
        return {"kind": "pipeline", "items": ["الفكرة", "الشاشة", "القيود"], "headline": "ثلاث خطوات واضحة"}
    if final and duration >= 2.5 and any(k in n for k in ("اكتب", "التعليقات", "شارك", "جرب", "تابع")):
        return {"kind": "cta", "icon": "chat", "typed": "اكتب فكرتك هنا", "result": "بانتظار فكرتك", "headline": False}
    return {"kind": "big-text", "icon": icon_for(line)}

def auto_storyboard(lines, timing, audio=None, title="", theme="midnight", fmt="9:16", lang="ar"):
    scenes, i, N = [], 0, len(lines)
    seg = timing
    while i < N:
        a = i + 1
        b = a
        if seg[i][1] - seg[i][0] < 1.0 and i + 1 < N:
            b = a + 1
        words = re.sub(r"[.\u2026:]", " ", re.sub(r"[\u064B-\u065F\u0670\u0640]", "", lines[a - 1])).split()
        pan = -18 if len(scenes) % 2 == 0 else 18
        visual = visual_spec(lines[a - 1], seg[i][1] - seg[i][0], final=(i == N - 1))
        scene = {"id": f"s{len(scenes)+1}", "lines": [a] if a == b else [a, b], "headline": visual.pop("headline", " ".join(words[:5])), "camera": {"from": {"x": 0, "y": 0, "zoom": 1.0}, "to": {"x": pan, "y": 0, "zoom": 1.035}, "easing": "io"}}
        scene.update(visual)
        scenes.append(scene)
        i = b
    sb = {"meta": {"title": title, "format": fmt, "theme": theme, "lang": lang, "fps": 30}, "captions": {"mode": "karaoke"}, "scenes": scenes}
    if audio:
        sb["audio"] = audio
    sb["script"] = "script.txt"
    return sb
