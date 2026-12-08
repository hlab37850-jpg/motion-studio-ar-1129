"""Generate topic-specific, dependency-free SVG illustrations for automatic storyboards."""
import html
import json
import re
from pathlib import Path

RULES = [
    ("satellite", ("قمر صناعي", "الأقمار", "مدار", "satellite", "orbit", "space")),
    ("server", ("خادم", "سيرفر", "server", "hosting", "استضافة", "مركز بيانات")),
    ("phone", ("هاتف", "جوال", "موبايل", "تطبيق", "android", "iphone", "mobile", "app")),
    ("code", ("كود", "برمج", "شفرة", "code", "python", "javascript", "terminal")),
    ("security", ("أمان", "حماية", "خصوصية", "تشفير", "security", "privacy", "encrypt")),
    ("data", ("بيانات", "إحصاء", "نسبة", "تحليل", "data", "analytics", "chart", "statistics")),
    ("cloud", ("سحابة", "سحابي", "إنترنت", "شبكة", "cloud", "internet", "network")),
    ("money", ("مال", "ربح", "سعر", "تكلفة", "money", "price", "revenue", "payment")),
    ("ai", ("ذكاء اصطناعي", "ذكاء", "تعلم آلي", "شبكة عصبية", "ai", "machine learning", "neural")),
    ("idea", ("فكرة", "ابتكار", "ابدأ", "idea", "innovation")),
]

def _norm(value):
    value = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", str(value)).lower()
    return value.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")

def category_for(text):
    value = _norm(text)
    for category, terms in RULES:
        if any(_norm(term) in value for term in terms):
            return category
    return "concept"

def _art(category):
    art = {
      "satellite": '<ellipse cx="400" cy="400" rx="300" ry="170" transform="rotate(-28 400 400)" fill="none" stroke="url(#a)" stroke-width="9" stroke-dasharray="18 18"/><g transform="rotate(-18 400 400)"><rect x="330" y="320" width="140" height="160" rx="26" fill="url(#a)" stroke="#fff" stroke-opacity=".8" stroke-width="8"/><rect x="95" y="345" width="210" height="110" rx="14" fill="#162b59" stroke="#5de0ff" stroke-width="9"/><path d="M125 345v110m55-110v110m55-110v110M495 345h210v110H495m55-110v110m55-110v110m55-110v110" stroke="#5de0ff" stroke-width="5"/><path d="M400 320v-80m-34 0h68m-34 0v-45" stroke="#fff" stroke-width="12" stroke-linecap="round"/></g><circle cx="650" cy="190" r="16" fill="#fff"/><path d="M610 230q70 15 95 75" stroke="#5de0ff" stroke-width="7" fill="none"/>',
      "server": '<g fill="#10204a" stroke="url(#a)" stroke-width="10"><rect x="205" y="150" width="390" height="150" rx="28"/><rect x="205" y="325" width="390" height="150" rx="28"/><rect x="205" y="500" width="390" height="150" rx="28"/></g><g fill="#5de0ff"><circle cx="260" cy="225" r="18"/><circle cx="260" cy="400" r="18"/><circle cx="260" cy="575" r="18"/></g><g stroke="#dcecff" stroke-width="12" stroke-linecap="round"><path d="M320 225h210M320 400h210M320 575h210"/></g><path d="M400 90v-42m-45 42h90" stroke="#fff" stroke-width="10" stroke-linecap="round"/>',
      "phone": '<rect x="270" y="80" width="260" height="640" rx="55" fill="#0e1c40" stroke="url(#a)" stroke-width="18"/><rect x="295" y="145" width="210" height="500" rx="22" fill="#142d5c"/><rect x="355" y="105" width="90" height="12" rx="6" fill="#fff" opacity=".7"/><g fill="url(#a)"><rect x="325" y="195" width="70" height="70" rx="20"/><rect x="410" y="195" width="70" height="70" rx="20"/><rect x="325" y="285" width="70" height="70" rx="20"/><rect x="410" y="285" width="70" height="70" rx="20"/></g><path d="M330 410h140m-140 55h110m-110 55h130" stroke="#dcecff" stroke-width="13" stroke-linecap="round"/><circle cx="400" cy="680" r="12" fill="#5de0ff"/>',
      "code": '<rect x="105" y="165" width="590" height="470" rx="34" fill="#0c1736" stroke="url(#a)" stroke-width="12"/><path d="M105 250h590" stroke="#5de0ff" stroke-width="9"/><circle cx="155" cy="210" r="14" fill="#ff6584"/><circle cx="205" cy="210" r="14" fill="#ffc93c"/><circle cx="255" cy="210" r="14" fill="#4ce3a4"/><path d="m260 345-80 65 80 65m280-130 80 65-80 65M450 320l-65 180" fill="none" stroke="url(#a)" stroke-width="20" stroke-linecap="round" stroke-linejoin="round"/><path d="M190 560h420" stroke="#5de0ff" stroke-opacity=".45" stroke-width="8" stroke-linecap="round"/>',
      "security": '<path d="M400 90 650 190v180c0 170-105 265-250 340-145-75-250-170-250-340V190Z" fill="#11234c" stroke="url(#a)" stroke-width="18" stroke-linejoin="round"/><path d="m270 405 90 95 180-205" fill="none" stroke="#68edb4" stroke-width="34" stroke-linecap="round" stroke-linejoin="round"/><circle cx="400" cy="400" r="285" fill="none" stroke="#5de0ff" stroke-opacity=".25" stroke-width="8" stroke-dasharray="16 24"/>',
      "data": '<path d="M135 650V170M135 650h530" stroke="#dcecff" stroke-width="12" stroke-linecap="round"/><g fill="url(#a)"><rect x="205" y="440" width="80" height="210" rx="18"/><rect x="340" y="340" width="80" height="310" rx="18"/><rect x="475" y="245" width="80" height="405" rx="18"/></g><path d="m210 340 125-90 120 35 125-140" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><g fill="#fff"><circle cx="210" cy="340" r="14"/><circle cx="335" cy="250" r="14"/><circle cx="455" cy="285" r="14"/><circle cx="580" cy="145" r="14"/></g>',
      "cloud": '<path d="M245 545h330c100 0 150-60 150-135 0-80-65-140-145-140-30-115-125-175-225-145-75 22-120 80-135 150-85 0-145 60-145 140 0 75 65 130 170 130Z" fill="#122956" stroke="url(#a)" stroke-width="18"/><path d="M400 555V330m-85 85 85-85 85 85" fill="none" stroke="#fff" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/><path d="M290 650h220" stroke="#5de0ff" stroke-width="14" stroke-linecap="round"/>',
      "money": '<circle cx="400" cy="400" r="270" fill="#18284d" stroke="url(#a)" stroke-width="20"/><circle cx="400" cy="400" r="210" fill="none" stroke="#ffc93c" stroke-width="8" stroke-dasharray="18 18"/><path d="M450 250c-35-35-150-30-150 55 0 110 210 45 210 165 0 100-130 125-215 70m105-390v500" stroke="#ffc93c" stroke-width="25" stroke-linecap="round" fill="none"/><path d="m520 150 80-55 65 80" stroke="#5de0ff" stroke-width="12" fill="none" stroke-linecap="round"/>',
      "ai": '<g stroke="url(#a)" stroke-width="12" fill="none" stroke-linecap="round"><path d="M400 400 220 220m180 180 180-180M400 400 210 580m190-180 190 180M400 400V145m0 255v255M220 220 400 145l180 75 0 360-180 75-190-75Z"/></g><g fill="#122956" stroke="#5de0ff" stroke-width="12"><circle cx="400" cy="145" r="55"/><circle cx="220" cy="220" r="55"/><circle cx="580" cy="220" r="55"/><circle cx="210" cy="580" r="55"/><circle cx="590" cy="580" r="55"/><circle cx="400" cy="655" r="55"/><circle cx="400" cy="400" r="95" fill="url(#a)"/></g><circle cx="400" cy="400" r="25" fill="#fff"/>',
      "idea": '<path d="M400 120c-140 0-230 100-230 220 0 90 50 145 110 205 30 30 40 65 40 100h160c0-35 10-70 40-100 60-60 110-115 110-205 0-120-90-220-230-220Z" fill="#15274e" stroke="url(#a)" stroke-width="18"/><path d="M325 650h150m-130 45h110m-90 45h70" stroke="#5de0ff" stroke-width="15" stroke-linecap="round"/><path d="M400 205v170m-80-85h160" stroke="#ffc93c" stroke-width="18" stroke-linecap="round"/>',
      "concept": '<circle cx="400" cy="400" r="255" fill="#13264e" stroke="url(#a)" stroke-width="16"/><circle cx="400" cy="400" r="180" fill="none" stroke="#5de0ff" stroke-width="10" stroke-dasharray="18 18"/><path d="m300 420 75 75 145-180" fill="none" stroke="#fff" stroke-width="28" stroke-linecap="round" stroke-linejoin="round"/>'
    }
    return art.get(category, art["concept"])

def svg_for(category, colors):
    c1 = colors.get("c1", "#3DD6FF")
    c2 = colors.get("c2", "#4CE3A4")
    c3 = colors.get("c3", "#FFC93C")
    label = html.escape(category)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800" role="img" aria-label="{label}">'
            f'<defs><linearGradient id="a" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{c1}"/><stop offset=".55" stop-color="{c2}"/><stop offset="1" stop-color="{c3}"/></linearGradient>'
            '<radialGradient id="g"><stop stop-color="#5de0ff" stop-opacity=".22"/><stop offset="1" stop-color="#5de0ff" stop-opacity="0"/></radialGradient>'
            '<filter id="glow"><feGaussianBlur stdDeviation="18" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
            '<circle cx="400" cy="400" r="365" fill="url(#g)"/><g opacity=".16" stroke="#b9d7ff" stroke-width="2">'
            + ''.join(f'<path d="M{x} 35V765M35 {x}H765"/>' for x in range(100, 800, 100)) +
            '</g><g filter="url(#glow)">' + _art(category) + '</g></svg>')

def apply_scene_visuals(project_dir, storyboard):
    project_dir = Path(project_dir)
    meta = storyboard.get("meta", {})
    theme_path = Path(__file__).resolve().parents[1] / "themes" / f"{meta.get('theme', 'midnight')}.json"
    colors = json.loads(theme_path.read_text(encoding="utf-8")).get("colors", {}) if theme_path.exists() else {}
    colors.update(meta.get("colors", {}))
    dna = meta.get("creative_dna", {})\n    motion = dna.get("motion", "precision-kinetic")\n    entrance, duration = {\n        "precision-kinetic": ("zoom", 0.55),\n        "cinematic-product-reveal": ("pop", 0.85),\n        "slow-atmospheric-camera": ("fade", 1.15),\n        "clear-stepwise": ("slide-up", 0.75),\n    }.get(motion, ("zoom", 0.8))\n    out = project_dir / "assets" / "generated"
    out.mkdir(parents=True, exist_ok=True)
    count = 0
    for index, scene in enumerate(storyboard.get("scenes", []), 1):
        is_big = scene.get("kind") == "big-text"
        if not is_big and not scene.get("auto_visual"):
            continue
        if any(el.get("type") == "image" and str(el.get("src", "")).startswith("assets/generated/") for el in scene.get("elements", []) if isinstance(el, dict)):
            continue
        line_numbers = scene.get("lines", [index])
        text = ""
        script_path = storyboard.get("script", "script.txt")
        if isinstance(script_path, str):
            file_path = project_dir / script_path
            if file_path.exists():
                lines = [x.strip() for x in file_path.read_text(encoding="utf-8").splitlines() if x.strip()]
                text = " ".join(lines[n - 1] for n in line_numbers if isinstance(n, int) and 1 <= n <= len(lines))
        elif isinstance(script_path, list):
            text = " ".join(str(script_path[n - 1]) for n in line_numbers if isinstance(n, int) and 1 <= n <= len(script_path))
        category = category_for(text or scene.get("headline", ""))
        safe_id = re.sub(r"[^A-Za-z0-9_-]+", "-", str(scene.get("id") or f"scene-{index}")).strip("-") or f"scene-{index}"
        theme_id = re.sub(r"[^A-Za-z0-9_-]+", "-", str(meta.get("theme", "midnight")))
        rel = f"assets/generated/{safe_id}-{category}-{theme_id}.svg"
        target = project_dir / rel
        if not target.exists():
            target.write_text(svg_for(category, colors), encoding="utf-8")
        if is_big:
            scene["icon"] = None
            image = {"type": "image", "src": rel, "w": 560, "h": 560, "fit": "contain",
                     "y": 15, "at": "S+0.12", "in": entrance, "dur": duration, "out": "fade"}
        else:
            image = {"type": "image", "src": rel, "w": 200, "h": 200, "fit": "contain",
                     "x": 370, "y": -250, "opacity": 0.82, "at": "S+0.12", "in": "zoom", "dur": 0.8, "out": "fade"}
        scene.setdefault("elements", []).append(image)
        scene["visual_category"] = category
        count += 1
    return count
