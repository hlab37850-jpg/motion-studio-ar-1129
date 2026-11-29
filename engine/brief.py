import json
from pathlib import Path
from .project import Project, ROOT
from .validate import registry

def brief(project):
    p = Project(project)
    t = p.timing()
    reg = registry()
    from .project import scan_assets
    assets = scan_assets(p.dir)[0]
    L = []
    L.append(f"# مهمة: صمّم سيناريو فيديو موشن جرافيك\n\nالمشروع: `{p.dir.name}` — الصيغة {p.format} — الثيم `{p.meta.get('theme','midnight')}` — {len(p.lines)} سطرًا — المدة {t['duration']:.1f} ثانية.\n")
    L.append("اقرأ **الدليل (DIRECTOR)** أدناه كاملًا ثم اكتب ملف `storyboard.json` فقط (بدون شرح)، وشغّل بعده `validate` و`preview` وأصلح كل ما يظهر.\n")
    L.append("## نص التعليق مع التوقيت (ثوانٍ) — الأرقام هي أرقام الأسطر المستخدمة في `lines` و`cue`\n")
    L.append("| # | بداية | نهاية | كلمات | النص |\n|---|---|---|---|---|")
    for i, (l, (s, e)) in enumerate(zip(p.lines, t["segments"]), 1):
        L.append(f"| {i} | {s:.2f} | {e:.2f} | {len(l.split())} | {l} |")
    if t.get("warnings"):
        L.append("\n⚠️ تنبيهات التوقيت:\n" + "\n".join("- " + w for w in t["warnings"]))
    L.append("\n## الملفات المتاحة في assets/ (استخدم المسار كما هو في `src`)\n")
    L.append("\n".join(f"- `{k}` ({int(v['w'])}×{int(v['h'])})" for k, v in assets.items()) or "- لا توجد صور/شعار. لا تستخدم image/logo(src).")
    L.append(f"\n## المتاح في المحرك\n- macros (`kind`): {', '.join(reg['macros'])}\n- elements (`type`): {', '.join(reg['elements'])}\n- icons: {', '.join(reg['icons'])}\n- in: {', '.join(reg['anims']['in'])}\n- out: {', '.join(reg['anims']['out'])}\n- loop: {', '.join(reg['anims']['loop'])}\n- formats: {', '.join(reg['formats'])}\n")
    L.append("---\n\n" + (ROOT / "DIRECTOR.md").read_text(encoding="utf-8"))
    out = p.build
    out.mkdir(exist_ok=True)
    f = out / "BRIEF.md"
    f.write_text("\n".join(L), encoding="utf-8")
    return f
