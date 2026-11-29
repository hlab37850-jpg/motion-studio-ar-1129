import json, math, struct, wave, tempfile
from pathlib import Path

def make_audio(path, n_lines=8, seg=1.6, gap=0.9, lead=0.5, sr=16000):
    """Synthetic 'voice': tone bursts separated by silence. Returns expected [[s,e],...]."""
    frames, expected, t = [], [], lead
    frames += [0] * int(lead * sr)
    for i in range(n_lines):
        f = 300 + 40 * i
        n = int(seg * sr)
        frames += [int(9000 * math.sin(2 * math.pi * f * k / sr) * (0.6 + 0.4 * math.sin(k / 900))) for k in range(n)]
        expected.append([round(t, 2), round(t + seg, 2)])
        t += seg
        if i < n_lines - 1:
            frames += [0] * int(gap * sr)
            t += gap
    frames += [0] * int(0.5 * sr)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack("<%dh" % len(frames), *frames))
    return expected

def make_png(path, w=600, h=1200, color=(40, 80, 200)):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (w, h), color)
    d = ImageDraw.Draw(im)
    for i in range(0, h, 80):
        d.rectangle([40, i + 20, w - 40, i + 60], fill=(255, 255, 255))
    im.save(path)

LINES = ["السطر الأول في الاختبار", "السطر الثاني للعناصر", "السطر الثالث للقوائم", "السطر الرابع للمقارنة", "السطر الخامس للخريطة", "السطر السادس للمدار", "السطر السابع للعرض", "السطر الثامن للختام"]

def make_project(root: Path, fmt="9:16", theme="midnight"):
    root.mkdir(parents=True, exist_ok=True)
    (root / "assets").mkdir(exist_ok=True)
    make_audio(root / "voice.wav")
    make_png(root / "assets/shot.png"); make_png(root / "assets/logo.png", 400, 400, (250, 180, 30))
    (root / "script.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
    sb = {"meta": {"title": "اختبار", "format": fmt, "theme": theme, "lang": "ar", "fps": 30, "logo": {"src": "assets/logo.png", "corner": "tr", "size": 110}},
          "audio": "voice.wav", "script": "script.txt", "captions": {"mode": "karaoke"},
          "scenes": [
           {"id": "a", "lines": [1], "kind": "big-text", "icon": "phone", "text": "عنوان كبير", "headline": "البداية"},
           {"id": "b", "lines": [2], "headline": "عناصر", "elements": [
              {"type": "counter", "from": 0, "to": 98, "suffix": "%", "y": -200},
              {"type": "bars", "items": [{"label": "أ", "value": .7}, {"label": "ب", "value": .4, "color": "c2"}], "y": 20, "w": 500},
              {"type": "gauge", "value": .5, "y": 220, "size": 300},
              {"type": "code", "lines": ["def f(x):", "  return x * 2  # ok"], "w": 700, "h": 300, "y": 300, "scale": .7, "at": "S+0.3"},
              {"type": "terminal", "lines": ["$ pip install x", "OK done"], "w": 600, "h": 260, "y": -330, "scale": .7, "at": "S+0.3"}]},
           {"id": "c", "lines": [3], "kind": "steps", "items": ["الأول", "الثاني", "الثالث"], "headline": "قائمة"},
           {"id": "d", "lines": [4], "kind": "compare", "bad": {"text": "قديم", "icon": "clock"}, "good": {"text": "جديد", "icon": "bolt"}, "headline": "مقارنة"},
           {"id": "e", "lines": [5], "kind": "roadmap", "items": [{"text": "أ", "icon": "bulb"}, {"text": "ب", "icon": "code"}, {"text": "ج", "icon": "rocket"}, {"text": "د", "icon": "star"}], "headline": "خريطة"},
           {"id": "f", "lines": [6], "kind": "orbit", "items": ["chat", "code", "image", "mic"], "headline": "مدار"},
           {"id": "g", "lines": [7], "kind": "showcase", "src": "assets/shot.png", "frame": "phone", "zoom": {"from": 1, "to": 1.2}, "highlights": [{"x": 0, "y": -100, "w": 300, "h": 60, "label": "هنا", "at": "S+0.6"}], "headline": "لقطة"},
           {"id": "h", "lines": [8], "kind": "outro", "logo": {"src": "assets/logo.png", "size": 260}, "title": "شكرًا", "subtitle": "إلى اللقاء", "headline": False}]}
    (root / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False, indent=1), encoding="utf-8")
    return root
