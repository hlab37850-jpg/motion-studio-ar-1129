import time, json, sys
from playwright.sync_api import sync_playwright
CHROME="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"
HTML = """<!doctype html><meta charset=utf-8><style>
html,body{margin:0;background:#0b1020}
#s{width:1080px;height:1920px;position:relative;overflow:hidden;
 background:radial-gradient(900px 900px at 30% 25%,#2b3a8f,#0b1020 70%)}
.card{position:absolute;left:90px;top:600px;width:900px;height:520px;border-radius:48px;
 background:rgba(255,255,255,.10);backdrop-filter:blur(28px);border:2px solid rgba(255,255,255,.25);
 box-shadow:0 40px 80px rgba(0,0,0,.45)}
.blob{position:absolute;left:560px;top:420px;width:380px;height:380px;border-radius:50%;
 background:linear-gradient(135deg,#ff5fa2,#ffb347);filter:blur(2px)}
h1{position:absolute;direction:rtl;right:130px;top:700px;margin:0;color:#fff;font:700 96px/1.3 'DejaVu Sans',sans-serif;
 text-shadow:0 8px 30px rgba(0,0,0,.5)}
p{position:absolute;direction:rtl;right:130px;top:900px;margin:0;color:#dfe6ff;font:400 56px/1.4 'DejaVu Sans',sans-serif}
</style><div id=s><div class=blob id=b></div><div class=card></div>
<h1>مرحبًا بالعالم الرقمي</h1><p>لا تنسَ: الأرقام ١٢٣ و 2026 داخل النص</p></div>
<script>window.setT=t=>{document.getElementById('b').style.transform=`translate(${Math.sin(t*2)*120}px,${t*60}px) scale(${1+.1*Math.sin(t*3)})`}</script>"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--disable-gpu","--font-render-hinting=none","--force-color-profile=srgb"])
    pg = b.new_page(viewport={"width":1080,"height":1920})
    pg.set_content(HTML)
    ts=[]; hashes=[]
    import hashlib
    for i in range(10):
        t0=time.perf_counter(); pg.evaluate(f"setT({i/30})")
        png = pg.screenshot(type="png"); ts.append(time.perf_counter()-t0)
        if i==0: open("chromium_frame0.png","wb").write(png)
        hashes.append(hashlib.sha256(png).hexdigest()[:12])
    # determinism: re-render frame 3
    pg.evaluate("setT(3/30)"); h3=hashlib.sha256(pg.screenshot(type="png")).hexdigest()[:12]
    print(json.dumps({"sec_per_frame_mean":sum(ts)/len(ts),"sec_per_frame_min":min(ts),"determinism_frame3_same":h3==hashes[3]}))
    b.close()
