"""Deterministic per-project creative direction and similarity audit."""
import hashlib
import json
import re
from pathlib import Path

PROFILES = {
    "technology": {
        "theme": "midnight", "motion": "precision-kinetic", "pacing": "fast",
        "sound": "electronic-pulse", "arc": ["question", "reveal", "system", "result"],
        "palette": {"bg1": "#071426", "bg2": "#102C4D", "bg3": "#06101E", "c1": "#38D8FF", "c2": "#66F0B5", "c3": "#FFC857", "c4": "#FF6685"},
        "typography": "geometric-bold"
    },
    "product_ad": {
        "theme": "advertising", "motion": "cinematic-product-reveal", "pacing": "confident",
        "sound": "cinematic-brand", "arc": ["hook", "desire", "demonstration", "benefit", "cta"],
        "palette": {"bg1": "#201044", "bg2": "#32136A", "bg3": "#110A2A", "c1": "#9B83FF", "c2": "#35E0C1", "c3": "#FFCB57", "c4": "#FF5B8A"},
        "typography": "premium-display"
    },
    "story": {
        "theme": "documentary", "motion": "slow-atmospheric-camera", "pacing": "dramatic",
        "sound": "warm-documentary", "arc": ["context", "tension", "discovery", "reflection"],
        "palette": {"bg1": "#17212B", "bg2": "#263746", "bg3": "#101820", "c1": "#65B9D5", "c2": "#B4C98C", "c3": "#E5B86B", "c4": "#D97865"},
        "typography": "editorial-humanist"
    },
    "education": {
        "theme": "education", "motion": "clear-stepwise", "pacing": "measured",
        "sound": "soft-focus", "arc": ["goal", "explanation", "example", "recap"],
        "palette": {"bg1": "#F3F8F7", "bg2": "#E4F2EF", "bg3": "#D4E8E3", "c1": "#277DA1", "c2": "#43AA8B", "c3": "#F9C74F", "c4": "#F94144"},
        "typography": "high-legibility"
    }
}
KEYWORDS = {
    "technology": ("ذكاء اصطناعي", "برمجة", "كود", "تطبيق", "اندرويد", "تقنية", "ai", "code", "python", "android", "software", "api", "github", "terminal", "server"),
    "product_ad": ("اعلان", "تسويق", "منتج", "تطبيقنا", "اشترك", "حمل الان", "جرّب", "اطلب", "ميزة", "تطبيق", "product", "launch", "download", "buy", "app"),
    "story": ("قصة", "حكاية", "رحلة", "وثائقي", "تاريخ", "شخصية", "ذكريات", "حياة", "story", "documentary", "history", "journey"),
    "education": ("تعلم", "شرح", "درس", "خطوات", "كيف", "تعليمي", "دليل", "tutorial", "lesson", "learn", "guide", "how to")
}

def _norm(s):
    s = re.sub(r"[\\u064B-\\u065F\\u0670\\u0640]", "", str(s)).lower()
    return s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")

def classify(text):
    value = _norm(text)
    scores = {kind: sum(value.count(_norm(k)) for k in terms) for kind, terms in KEYWORDS.items()}
    # Prefer explicit story/ad intent; otherwise technology, then education.
    priority = {"product_ad": 0, "story": 1, "technology": 2, "education": 3}
    return sorted(scores, key=lambda k: (scores[k], -priority[k]), reverse=True)[0] if max(scores.values()) else "technology"

def build_profile(project_dir, storyboard):
    root = Path(project_dir)
    meta = storyboard.get("meta", {})
    script = storyboard.get("script", "script.txt")
    if isinstance(script, list):
        text = " ".join(map(str, script))
    else:
        path = root / str(script)
        text = path.read_text(encoding="utf-8") if path.exists() else ""
    text += " " + str(meta.get("title", "")) + " " + str(meta.get("description", ""))
    category = classify(text)
    base = dict(PROFILES[category])
    seed = hashlib.sha256(_norm(text).encode("utf-8")).hexdigest()[:12]
    profile = {
        "version": 1, "category": category, "seed": seed,
        "theme": base["theme"], "palette": base["palette"],
        "typography": base["typography"], "motion": base["motion"],
        "pacing": base["pacing"], "sound": base["sound"], "narrative_arc": base["arc"],
        "fingerprint": hashlib.sha256(json.dumps(base, sort_keys=True).encode()).hexdigest()[:16]
    }
    return profile

def apply_creative_dna(project_dir):
    from .project import Project
    project = Project(project_dir)
    profile = build_profile(project.dir, project.sb)
    meta = project.sb.setdefault("meta", {})
    # Preserve explicit manual art direction; automatic direction is the default.
    override = meta.get("creative_dna_override", {})
    for key in ("theme", "palette", "typography", "motion", "pacing", "sound"):
        if key in override:
            profile[key] = override[key]
    meta["theme"] = profile["theme"]
    meta["colors"] = dict(profile["palette"])
    meta["creative_dna"] = profile
    if "audio_design" not in meta:
        meta["audio_design"] = True
    (project.dir / "creative_profile.json").write_text(
        json.dumps(profile, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    (project.dir / "storyboard.json").write_text(
        json.dumps(project.sb, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    audit = audit_project(project.dir, profile)
    project.build.mkdir(parents=True, exist_ok=True)
    (project.build / "creative-audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    return profile, audit

def audit_project(project_dir, profile):
    root = Path(project_dir)
    projects_root = root.parent
    comparisons = []
    for other in sorted(projects_root.glob("*/creative_profile.json")):
        if other.parent.resolve() == root.resolve():
            continue
        try:
            old = json.loads(other.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        fields = ("category", "theme", "motion", "pacing", "sound", "typography")
        similarity = sum(profile.get(k) == old.get(k) for k in fields) / len(fields)
        comparisons.append({"project": other.parent.name, "similarity": round(similarity, 3),
                            "same_fingerprint": profile.get("fingerprint") == old.get("fingerprint")})
    max_similarity = max((x["similarity"] for x in comparisons), default=0.0)
    return {"status": "warning" if max_similarity >= 0.8 else "pass",
            "profile": profile.get("category"), "comparisons": comparisons,
            "max_similarity": max_similarity,
            "note": "المقارنة تقيس إعدادات الهوية، ولا تثبت وحدها التشابه البصري أو السمعي."}
