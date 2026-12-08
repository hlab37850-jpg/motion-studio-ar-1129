import argparse, json, sys, shutil
from pathlib import Path
from .project import Project, ProjectError, ROOT

def _p(path):
    return str(Path(path))

def cmd_init(a):
    d = Path(a.project)
    (d / "assets").mkdir(parents=True, exist_ok=True)
    if not (d / "script.txt").exists():
        (d / "script.txt").write_text("اكتب هنا نص التعليق، كل جملة/فقرة قصيرة في سطر مستقل.\nيجب أن يكون بين الأسطر وقفة صمت واضحة في ملف الصوت.\n", encoding="utf-8")
    print(f"✅ أُنشئ {d}/ — ضع voice.wav (أو mp3) داخله وعدّل script.txt ثم شغّل: python -m engine.cli plan {d} --audio voice.wav")

def cmd_analyze(a):
    p = Project(a.project)
    t = p.timing(force=True)
    print(f"المدة {t['duration']:.2f}ث | الطريقة: {t['method']} | الثقة: {t.get('confidence')}")
    for i, (l, (s, e)) in enumerate(zip(p.lines, t["segments"]), 1):
        print(f"{i:>3}  {s:7.2f} → {e:7.2f}   {l[:60]}")
    for w in t.get("warnings", []):
        print("⚠️ ", w)

def cmd_plan(a):
    from .plan import auto_storyboard
    d = Path(a.project)
    sbf = d / "storyboard.json"
    if sbf.exists() and not a.force:
        sys.exit("storyboard.json موجود. استخدم --force للاستبدال.")
    lines = [l.strip() for l in (d / "script.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    tmp = {"meta": {}, "script": "script.txt", "audio": a.audio, "scenes": []}
    sbf.write_text(json.dumps(tmp, ensure_ascii=False), encoding="utf-8")
    t = Project(d).timing(force=True)
    sb = auto_storyboard(lines, t["segments"], a.audio, a.title or d.name, a.theme, a.format, a.lang)
    from .visual_assets import apply_scene_visuals
    generated = apply_scene_visuals(d, sb)
    sbf.write_text(json.dumps(sb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ {sbf} ({len(sb['scenes'])} مشهدًا أوليًا، {generated} رسوم SVG مخصصة). التخطيط آلي قائم على قواعد دلالية؛ راجعه قبل النشر.")

def cmd_creative_dna(a):
    from .creative_dna import apply_creative_dna
    profile, audit = apply_creative_dna(a.project)
    print(f"Creative DNA: {profile['category']} | theme={profile['theme']} | motion={profile['motion']} | sound={profile['sound']}")
    print(f"Creative audit: {audit['status']} | max similarity={audit['max_similarity']:.3f}")
    if audit["status"] == "warning":
        print("⚠️ تشابه مرتفع في إعدادات الهوية مع مشروع سابق؛ راجع build/creative-audit.json")

def cmd_sound_design(a):
    from .sound_design import apply_project_sound_design
    result = apply_project_sound_design(a.project)
    if result.get("enabled"):
        print(f"تم إنشاء موسيقى أصلية ومؤثرات انتقالية: {result['sfx_count']} مؤثرات، مدة {result['duration']:.2f}s")
    else:
        print("تصميم الصوت غير مفعّل لهذا المشروع")

def cmd_tempo(a):
    from .tempo import adjust_project_audio
    result = adjust_project_audio(a.project)
    if result.get("changed"):
        print(f"تم ضبط سرعة التعليق {result['speed']:.2f}x: {result['before']:.2f}s → {result['after']:.2f}s")
    else:
        print("سرعة التعليق الافتراضية؛ لا حاجة للتعديل")

def cmd_align_needed(a):
    from .align import alignment_needed
    sys.exit(0 if alignment_needed(a.project) else 1)

def cmd_align(a):
    from .align import align_project
    result = align_project(a.project, a.model)
    print(f"محاذاة الكلمات: {result['matched']}/{result['words']} — الثقة: {result['confidence']} — نسبة التطابق: {result['match_ratio']:.1%}")
    print(f"✅ {result['path']}")

def cmd_visuals(a):
    from .visual_assets import apply_scene_visuals
    p = Project(a.project)
    count = apply_scene_visuals(p.dir, p.sb)
    (p.dir / "storyboard.json").write_text(json.dumps(p.sb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ أُنشئت/حُدّثت {count} رسوم SVG دلالية داخل assets/generated")

def cmd_brief(a):
    from .brief import brief
    f = brief(a.project)
    print(f"✅ {f}\nانسخ محتواه إلى أي مساعد ذكاء اصطناعي (مع صور اللقطات إن وُجدت) واطلب منه كتابة storyboard.json.")

def cmd_validate(a):
    from .validate import validate
    err, warn, _ = validate(a.project)
    for w in warn:
        print("⚠️ ", w)
    for e in err:
        print("❌", e)
    print("النتيجة:", "صالح ✅" if not err else f"{len(err)} خطأ ❌")
    sys.exit(1 if err else 0)

def cmd_preview(a):
    from .preview import preview
    r = preview(a.project, a.scale, strict=a.strict)
    print("لقطات المعاينة:", r["dir"], "\nورقة التلخيص:", r["sheet"])
    for i in r["issues"]:
        print(f"⚠️  [{i['scene']}] t={i['t']}: {i['issue']} ({i['kind']})")
    print(f"{len(r['issues'])} ملاحظة تخطيط." if r["issues"] else "لا ملاحظات تخطيط ✅")

def cmd_render(a):
    from .render import render
    r = render(a.project, a.out, a.scale, a.workers, a.keep_frames, a.limit)
    print(f"✅ {r['video']} — {r['frames']} إطارًا في {r['seconds']}ث")

def cmd_verify(a):
    from .verify import verify
    ok, res = verify(a.project, a.video, a.scale)
    for s, n, d in res:
        print(s, n, d)
    sys.exit(0 if ok else 1)

def cmd_all(a):
    from .tts import needed, synthesize_project
    if needed(Project(a.project, need_audio=False)):
        r = synthesize_project(a.project); print(f"✅ توليد الصوت ({r['voice']}): {r['duration']:.1f}ث")
    from .validate import validate
    from .render import render
    from .verify import verify
    err, warn, _ = validate(a.project)
    for w in warn: print("⚠️ ", w)
    if err:
        for e in err: print("❌", e)
        sys.exit(1)
    r = render(a.project, None, a.scale, a.workers)
    print(f"✅ رندر {r['frames']} إطارًا في {r['seconds']}ث")
    ok, res = verify(a.project, None, a.scale)
    for s, n, d in res: print(s, n, d)
    sys.exit(0 if ok else 1)

def cmd_tts(a):
    from .tts import synthesize_project
    r = synthesize_project(a.project, {"voice": a.voice, "speed": a.speed, "steps": a.steps, "gap": a.gap, "diacritics": a.diacritics, "lang": a.lang})
    print(f"✅ {r['audio']} — {r['duration']:.2f}ث — الصوت {r['voice']} — التوقيت دقيق (timing.json)")

def cmd_tts_needed(a):
    from .tts import needed
    sys.exit(0 if needed(Project(a.project, need_audio=False)) else 1)

def cmd_registry(a):
    from playwright.sync_api import sync_playwright
    from .render import open_page
    inp = {"storyboard": {"meta": {}, "scenes": [{"lines": [1], "elements": []}]}, "lines": ["x"], "timing": [[0, 1]], "duration": 1.0, "assets": {}, "fontCss": "", "fontFamilies": [], "theme": json.loads((ROOT / "themes/midnight.json").read_text()), "dir": "rtl", "captions": {}}
    with sync_playwright() as pw:
        b, pg = open_page(pw, inp)
        reg = pg.evaluate("window.__registry()")
        b.close()
    f = ROOT / "engine" / "registry.json"
    if a.check:
        cur = json.loads(f.read_text(encoding="utf-8"))
        sys.exit(0 if cur == reg else (print("registry.json قديم: شغّل registry بدون --check") or 1))
    f.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
    print("✅ حُدّث", f)

def main(argv=None):
    ap = argparse.ArgumentParser(prog="engine", description="Motion Engine")
    sp = ap.add_subparsers(dest="cmd", required=True)
    def add(name, fn, **kw):
        s = sp.add_parser(name, **kw); s.set_defaults(fn=fn); return s
    s = add("init", cmd_init); s.add_argument("project")
    s = add("analyze", cmd_analyze); s.add_argument("project")
    s = add("plan", cmd_plan); s.add_argument("project"); s.add_argument("--audio"); s.add_argument("--title"); s.add_argument("--theme", default="midnight"); s.add_argument("--format", default="9:16"); s.add_argument("--lang", default="ar"); s.add_argument("--force", action="store_true")
    s = add("brief", cmd_brief); s.add_argument("project")
    s = add("visuals", cmd_visuals); s.add_argument("project")
    s = add("creative-dna", cmd_creative_dna); s.add_argument("project")\n    s = add("sound-design", cmd_sound_design); s.add_argument("project")
    s = add("tempo", cmd_tempo); s.add_argument("project")
    s = add("align-needed", cmd_align_needed); s.add_argument("project")
    s = add("align", cmd_align); s.add_argument("project"); s.add_argument("--model", default="tiny")
    s = add("validate", cmd_validate); s.add_argument("project")
    s = add("preview", cmd_preview); s.add_argument("project"); s.add_argument("--scale", type=float, default=0.5); s.add_argument("--strict", action="store_true", help="افشل إذا ظهرت أي ملاحظة تخطيط")
    s = add("render", cmd_render); s.add_argument("project"); s.add_argument("--out"); s.add_argument("--scale", type=float, default=1.0); s.add_argument("--workers", type=int, default=1); s.add_argument("--keep-frames", action="store_true"); s.add_argument("--limit", type=float, help="ثوانٍ فقط (اختبار)")
    s = add("verify", cmd_verify); s.add_argument("project"); s.add_argument("--video"); s.add_argument("--scale", type=float, default=1.0)
    s = add("all", cmd_all); s.add_argument("project"); s.add_argument("--scale", type=float, default=1.0); s.add_argument("--workers", type=int, default=1)
    s = add("tts", cmd_tts); s.add_argument("project"); s.add_argument("--voice", help="M1..M5 أو F1..F5"); s.add_argument("--speed", type=float); s.add_argument("--steps", type=int); s.add_argument("--gap", type=float, help="وقفة بين الأسطر بالثواني"); s.add_argument("--diacritics", choices=["keep", "strip"]); s.add_argument("--lang")
    s = add("tts-needed", cmd_tts_needed); s.add_argument("project")
    s = add("registry", cmd_registry); s.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    try:
        a.fn(a)
    except ProjectError as e:
        print("❌", e); sys.exit(2)

if __name__ == "__main__":
    main()
