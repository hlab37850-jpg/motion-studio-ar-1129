"""Optional free CPU word-timestamp alignment using faster-whisper ASR."""
import difflib
import hashlib
import json
import re
import subprocess
from pathlib import Path

def _norm(word):
    value = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", str(word)).lower()
    value = re.sub(r"^[^\w\u0600-\u06FF]+|[^\w\u0600-\u06FF]+$", "", value)
    return value.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")

def _tokens(line):
    return [x for x in re.split(r"\s+", re.sub(r"[….:،,!?؟؛]", " ", line).strip()) if x]

def align_line(line, start, end, observed):
    """Match recognized word timestamps to the script; interpolate only unmatched tokens."""
    expected = _tokens(line)
    if not expected:
        return [], 0
    norm_expected = [_norm(x) for x in expected]
    norm_observed = [_norm(x[0]) for x in observed]
    matcher = difflib.SequenceMatcher(a=norm_expected, b=norm_observed, autojunk=False)
    mapped = {}
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                a, b = max(start, min(end, observed[j][1])), max(start, min(end, observed[j][2]))
                if b > a:
                    mapped[i] = [a, b]
        elif tag == "replace":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                similarity = difflib.SequenceMatcher(a=norm_expected[i], b=norm_observed[j]).ratio()
                if similarity >= 0.58:
                    a, b = max(start, min(end, observed[j][1])), max(start, min(end, observed[j][2]))
                    if b > a:
                        mapped[i] = [a, b]
    # Reserve a small positive interval for every unmatched token before accepting an anchor.
    previous_index, previous_end = -1, start
    for i in sorted(list(mapped)):
        a, b = mapped[i]
        missing_before = i - previous_index - 1
        a = max(a, previous_end + missing_before * .005, start + i * .005)
        b = min(b, end - (len(expected) - i - 1) * .005)
        if b - a < .005:
            del mapped[i]
        else:
            mapped[i] = [a, b]
            previous_index, previous_end = i, b
    anchors = sorted((i, pair) for i, pair in mapped.items() if pair[1] > pair[0])
    rows = [None] * len(expected)
    for i, pair in anchors:
        rows[i] = [round(pair[0], 4), round(pair[1], 4)]
    boundaries = [(-1, [start, start])] + anchors + [(len(expected), [end, end])]
    for (left_i, left), (right_i, right) in zip(boundaries, boundaries[1:]):
        missing = list(range(left_i + 1, right_i))
        if not missing:
            continue
        a, b = left[1], right[0]
        if b <= a:
            a, b = left[1], max(left[1] + .01, right[1])
        weights = [len(expected[k]) + .6 for k in missing]
        total = sum(weights) or len(missing)
        cursor = a
        for k, weight in zip(missing, weights):
            nxt = cursor + (b - a) * weight / total
            rows[k] = [round(cursor, 4), round(nxt, 4)]
            cursor = nxt
    previous = start
    for i, row in enumerate(rows):
        if row is None:
            row = [previous, min(end, previous + .005)]
        a, z = row
        a = max(start, previous, a)
        z = min(end, max(a + .005, z))
        if z <= a:
            weights = [len(x) + .6 for x in expected]
            total = sum(weights)
            cursor = start
            fallback = []
            for weight in weights:
                nxt = cursor + (end - start) * weight / total
                fallback.append([round(cursor, 4), round(nxt, 4)])
                cursor = nxt
            fallback[-1][1] = round(end, 4)
            return fallback, 0
        rows[i] = [round(a, 4), round(z, 4)]
        previous = z
    return rows, len(anchors)

def align_project(project_dir, model_size=None):
    from .project import Project, ProjectError
    p = Project(project_dir)
    cfg = p.meta.get("word_alignment") or {}
    if cfg is True:
        cfg = {}
    if isinstance(cfg, str):
        cfg = {"engine": cfg}
    if not isinstance(cfg, dict) or cfg.get("engine", "faster-whisper") != "faster-whisper":
        raise ProjectError("meta.word_alignment.engine يجب أن يكون faster-whisper")
    if not p.audio or not p.audio.is_file():
        raise ProjectError("محاذاة الكلمات تحتاج ملف صوت موجودًا")
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise ProjectError("ثبت faster-whisper أولاً: pip install faster-whisper") from exc
    model_size = model_size or cfg.get("model", "tiny")
    language = cfg.get("language", p.meta.get("lang", "ar"))
    model = WhisperModel(model_size, device="cpu", compute_type="int8", cpu_threads=4, num_workers=1)
    import numpy as np
    decoded = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(p.audio), "-vn",
                              "-ac", "1", "-ar", "16000", "-f", "f32le", "-acodec", "pcm_f32le", "pipe:1"],
                             capture_output=True, check=True).stdout
    audio = np.frombuffer(decoded, dtype=np.float32)
    if audio.size == 0:
        raise ProjectError("تعذر فك ملف الصوت لمحاذاة الكلمات")
    segments, _info = model.transcribe(audio, language=language, word_timestamps=True, vad_filter=False)
    observed = []
    for segment in segments:
        for word in (segment.words or []):
            if word.start is not None and word.end is not None:
                observed.append((word.word, float(word.start), float(word.end)))
    timing = p.timing()
    line_rows, matched, total = [], 0, 0
    for line, (start, end) in zip(p.lines, timing["segments"]):
        candidates = [w for w in observed if (w[1] + w[2]) / 2 >= start - .12 and (w[1] + w[2]) / 2 <= end + .12]
        row, count = align_line(line, float(start), float(end), candidates)
        line_rows.append(row)
        matched += count
        total += len(_tokens(line))
    ratio = matched / max(1, total)
    confidence = "high" if ratio >= .8 else ("medium" if ratio >= .55 else "low")
    script_digest = hashlib.sha256("\n".join(p.lines).encode("utf-8")).hexdigest()
    audio_digest = hashlib.sha256(p.audio.read_bytes()).hexdigest()
    payload = {"method": "faster-whisper-word-timestamps", "engine": "faster-whisper",
               "model": model_size, "language": language, "confidence": confidence,
               "match_ratio": round(ratio, 3), "script_sha256": script_digest,
               "audio_sha256": audio_digest, "lines": line_rows}
    path = Path(project_dir) / "word_timing.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path), "words": total, "matched": matched, "confidence": confidence, "match_ratio": ratio}

def alignment_needed(project_dir):
    from .project import read_json
    p = Path(project_dir)
    sb = read_json(p / "storyboard.json")
    cfg = sb.get("meta", {}).get("word_alignment")
    if not cfg:
        return False
    if isinstance(cfg, dict) and cfg.get("regenerate"):
        return True
    sidecar = p / "word_timing.json"
    if not sidecar.exists():
        return True
    try:
        from .project import Project
        project = Project(project_dir)
        payload = json.loads(sidecar.read_text(encoding="utf-8"))
        script_digest = hashlib.sha256("\n".join(project.lines).encode("utf-8")).hexdigest()
        audio_digest = hashlib.sha256(project.audio.read_bytes()).hexdigest() if project.audio else ""
        return payload.get("script_sha256") != script_digest or payload.get("audio_sha256") != audio_digest
    except Exception:
        return True
