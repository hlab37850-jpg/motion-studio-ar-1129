import json, re
from pathlib import Path
from .project import Project, ROOT, FORMATS, ProjectError, scan_assets

CUE = re.compile(r"^(?:(S|E)|([LW])(\d+)(?:\.(\d+))?(e)?)((?:[+-]\d*\.?\d+)*)$")
CUE_FIELDS = ("at", "until", "typeAt", "sendAt", "mergeAt", "zoomUntil", "dotsUntil", "headlineAt", "moveAt")

def registry():
    return json.loads((ROOT / "engine" / "registry.json").read_text(encoding="utf-8"))

def validate(project):
    p = Project(project)
    reg = registry()
    err, warn = [], []
    sb, N = p.sb, len(p.lines)
    meta = sb.get("meta", {})
    if meta.get("format", "9:16") not in FORMATS:
        err.append(f"meta.format غير مدعوم: {meta.get('format')} (المتاح: {', '.join(FORMATS)})")
    if not (ROOT / "themes" / f"{meta.get('theme','midnight')}.json").exists():
        err.append(f"meta.theme غير موجود: {meta.get('theme')}")
    scenes = sb.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        err.append("scenes مطلوبة (قائمة غير فارغة).")
        return err, warn, p
    assets = set(scan_assets(p.dir)[0].keys())
    covered, prev_a, ids = set(), 0, set()

    def check_cue(c, where, nl=N):
        if isinstance(c, (int, float)):
            return
        m = CUE.match(str(c))
        if not m:
            err.append(f"{where}: cue غير صالح «{c}» (أمثلة: 1.2 | S+0.5 | L3 | L3e-0.2 | W4.2 | E-1)")
            return
        if m.group(2) and not (1 <= int(m.group(3)) <= nl):
            err.append(f"{where}: cue «{c}» يشير إلى سطر خارج 1..{nl}")
        if m.group(2) == "W" and m.group(3) and 1 <= int(m.group(3)) <= nl:
            words = len(re.sub(r"[\u064B-\u065F\u0670\u0640]", "", p.lines[int(m.group(3)) - 1]).replace("…", " ").replace(".", " ").split())
            if m.group(4) and int(m.group(4)) >= words:
                err.append(f"{where}: cue «{c}»: السطر {m.group(3)} فيه {words} كلمات فقط")

    def check_el(el, where):
        if not isinstance(el, dict):
            err.append(f"{where}: العنصر يجب أن يكون كائنًا")
            return
        t = el.get("type")
        if t not in reg["elements"]:
            err.append(f"{where}: نوع عنصر غير معروف «{t}» (المتاح: {', '.join(reg['elements'])})")
            return
        for f in CUE_FIELDS:
            if f in el:
                check_cue(el[f], f"{where}.{f}")
        if t == "icon" and el.get("name") not in reg["icons"]:
            err.append(f"{where}: أيقونة غير معروفة «{el.get('name')}»")
        for it in el.get("items", []) if isinstance(el.get("items"), list) else []:
            if isinstance(it, dict):
                if "at" in it:
                    check_cue(it["at"], f"{where}.items.at")
                if it.get("icon") and it["icon"] not in reg["icons"]:
                    err.append(f"{where}: أيقونة غير معروفة «{it['icon']}»")
        for k, lst in (("in", "in"), ("out", "out")):
            if el.get(k) and el[k] not in reg["anims"][lst]:
                err.append(f"{where}: حركة {k} غير معروفة «{el[k]}» (المتاح: {', '.join(reg['anims'][lst])})")
        lp = el.get("loop")
        if lp:
            nm = lp if isinstance(lp, str) else lp.get("name")
            if nm not in reg["anims"]["loop"]:
                err.append(f"{where}: loop غير معروف «{nm}»")
        if t in ("image", "logo") and el.get("src") and el["src"] not in assets:
            err.append(f"{where}: الملف «{el['src']}» غير موجود في assets/ (الموجود: {sorted(assets) or 'لا شيء'})")
        if t == "image" and not el.get("src"):
            err.append(f"{where}: image تحتاج src")
        if t == "text" and not str(el.get("text", "")).strip():
            err.append(f"{where}: text فارغ")
        if isinstance(el.get("size"), (int, float)) and t == "text" and el["size"] < 30 and not el.get("mono"):
            warn.append(f"{where}: حجم الخط {el['size']} صغير للجوال (الأدنى 30)")
        for k, ch in enumerate(el.get("children", []) or []):
            check_el(ch, f"{where}.children[{k}]")

    for i, s in enumerate(scenes):
        w = f"scene[{i}]" + (f" «{s.get('id')}»" if s.get("id") else "")
        if s.get("id"):
            if s["id"] in ids:
                err.append(f"{w}: id مكرر")
            ids.add(s["id"])
        ln = s.get("lines")
        if not (isinstance(ln, list) and 1 <= len(ln) <= 2 and all(isinstance(x, int) for x in ln)):
            err.append(f"{w}: lines يجب أن تكون [سطر] أو [من, إلى] أرقام صحيحة تبدأ من 1")
            continue
        a, b = ln[0], ln[-1]
        if not (1 <= a <= b <= N):
            err.append(f"{w}: lines {ln} خارج 1..{N}")
            continue
        if a < prev_a:
            err.append(f"{w}: المشاهد يجب أن تكون مرتبة زمنيًا (يبدأ من سطر {a} بعد مشهد بدأ من {prev_a})")
        prev_a = a
        covered.update(range(a, b + 1))
        for f in ("headlineAt", "moveAt", "sendAt", "inputAt", "typeAt", "at"):
            if f in s:
                check_cue(s[f], f"{w}.{f}")
        cam = s.get("camera")
        if cam is not None:
            if not isinstance(cam, dict):
                err.append(f"{w}: camera يجب أن تكون كائنًا")
            else:
                if cam.get("easing", "io") not in ("io", "linear"):
                    err.append(f"{w}: camera.easing يجب أن تكون io أو linear")
                for point in ("from", "to"):
                    pos = cam.get(point, {})
                    if not isinstance(pos, dict):
                        err.append(f"{w}: camera.{point} يجب أن تكون كائنًا")
                        continue
                    for axis in ("x", "y"):
                        value = pos.get(axis, 0)
                        if not isinstance(value, (int, float)) or abs(value) > 120:
                            err.append(f"{w}: camera.{point}.{axis} يجب أن تكون رقمًا بين -120 و120")
                    zoom = pos.get("zoom", 1)
                    if not isinstance(zoom, (int, float)) or not 0.8 <= zoom <= 1.5:
                        err.append(f"{w}: camera.{point}.zoom يجب أن تكون بين 0.8 و1.5")
        if s.get("kind") and s["kind"] not in reg["macros"]:
            err.append(f"{w}: kind غير معروف «{s['kind']}» (المتاح: {', '.join(reg['macros'])})")
        if not s.get("kind") and not s.get("elements"):
            err.append(f"{w}: مشهد فارغ (أضف kind أو elements)")
        if s.get("accent") and s["accent"] not in ("c1", "c2", "c3", "c4") and not str(s["accent"]).startswith("#"):
            err.append(f"{w}: accent يجب أن يكون c1..c4 أو لون hex")
        h = s.get("headline")
        if isinstance(h, str) and len(h.split()) > 7:
            warn.append(f"{w}: العنوان طويل ({len(h.split())} كلمات) — الأفضل ≤ 6 كلمات")
        for k, it in enumerate(s.get("items", []) if isinstance(s.get("items"), list) else []):
            if isinstance(it, dict):
                if "at" in it:
                    check_cue(it["at"], f"{w}.items[{k}].at")
                if it.get("icon") and it["icon"] not in reg["icons"]:
                    err.append(f"{w}.items[{k}]: أيقونة غير معروفة «{it['icon']}»")
        if s.get("src") and s["src"] not in assets:
            err.append(f"{w}: الملف «{s['src']}» غير موجود في assets/")
        for k, el in enumerate(s.get("elements", []) or []):
            check_el(el, f"{w}.elements[{k}]")
        for k, hh in enumerate(s.get("highlights", []) or []):
            if "at" in hh:
                check_cue(hh["at"], f"{w}.highlights[{k}].at")
    missing = [x for x in range(1, N + 1) if x not in covered]
    if missing:
        err.append(f"أسطر غير مغطاة بأي مشهد: {missing} — كل سطر من التعليق يجب أن يقع داخل مشهد.")
    if scenes and isinstance(scenes[0].get("lines"), list) and scenes[0]["lines"][0] != 1:
        err.append("أول مشهد يجب أن يبدأ من السطر 1 (وإلا يبقى بداية الفيديو فارغًا).")
    if (p.dir / "word_timing.json").exists():
        try:
            from .timeline import load_word_timing
            load_word_timing(p.dir, p.lines, p.timing()["segments"])
        except (ValueError, ProjectError) as e:
            err.append(f"word_timing.json: {e}")
    if sb.get("audio_mix"):
        try:
            from .audio_mix import build_audio_mix
            build_audio_mix(p)
        except ProjectError as e:
            err.append(f"audio_mix: {e}")
    if p.audio is None and not p.audio_pending:
        warn.append("لا يوجد audio: سيُستخدم توقيت تقديري من طول النص.")
    else:
        t = p.timing()
        for w_ in t.get("warnings", []):
            warn.append("توقيت: " + w_)
    return err, warn, p
