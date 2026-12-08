import json
from pathlib import Path
from .project import Project
from .render import open_page

def sample_times(scenes, dur):
    ts = []
    for s in scenes:
        d = s["end"] - s["start"]
        for k in (0.35, 0.7, 0.95):
            t = s["start"] + max(0.4, d * k) if k < 0.95 else s["end"] - 0.45
            t = min(max(t, s["start"] + 0.2), dur - 0.05)
            ts.append(round(t, 2))
    return sorted(set(ts))

def preview(project, scale=0.5, per_scene=True, strict=False):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    p = Project(project)
    inp = p.runtime_input()
    out = p.build / "preview"
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.jpg"):
        f.unlink()
    issues, shots = [], []
    with sync_playwright() as pw:
        b, pg = open_page(pw, inp, scale)
        scenes = pg.evaluate("window.__scenes()")
        for t in sample_times(scenes, inp["duration"]):
            issues += pg.evaluate(f"window.__lint({t})")
        for s in scenes:
            d = s["end"] - s["start"]
            t = round(min(inp["duration"] - .05, s["start"] + max(.6, d * .6)), 2)
            pg.evaluate(f"seek({t})")
            f = out / f"{s['id']}_{t:06.2f}.jpg"
            pg.screenshot(path=str(f), type="jpeg", quality=85)
            shots.append((s["id"], t, f))
        rt = pg.evaluate('window.__errors')
        b.close()
    if rt:
        raise RuntimeError('أخطاء تشغيل:\n  - ' + '\n  - '.join(rt))
    # contact sheet(s)
    ims = [Image.open(f) for _, _, f in shots]
    if ims:
        tw = 360
        th = int(ims[0].height * tw / ims[0].width)
        cols = 6 if ims[0].height >= ims[0].width else 3
        rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rows * th), (10, 10, 30))
        for i, im in enumerate(ims):
            sheet.paste(im.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
        sheet.save(out / "sheet.jpg", quality=85)
    uniq = {}
    for i in issues:
        uniq.setdefault((i["scene"], i["issue"], i["kind"]), i)
    result = {"dir": str(out), "sheet": str(out / "sheet.jpg"), "shots": [(a, b) for a, b, _ in shots], "issues": list(uniq.values())}
    if strict and result["issues"]:
        details = "\\n".join(str(x) for x in result["issues"])
        raise RuntimeError("فشلت معاينة التخطيط الصارمة؛ أصلح الملاحظات قبل الرندر:\\n" + details)
    return result
