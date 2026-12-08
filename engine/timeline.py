"""Shared scene/line/word timing utilities.

Word timing is estimated only as a fallback. A word_timing.json sidecar can
supply manually reviewed or external forced-aligner intervals for each word.
"""
import json
import math
import re
from pathlib import Path

_CUE = re.compile(r"^([LW])(\d+)(?:\.(\d+))?(e)?((?:[+-]\d*\.?\d+)*)$")

def _words(text):
    text = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text)
    text = re.sub(r"[….:،,!?؟؛]", " ", text)
    return text.split()

def word_intervals(lines, segments, explicit=None):
    if len(lines) != len(segments):
        raise ValueError("عدد أسطر النص لا يطابق عدد مقاطع التوقيت")
    if explicit is not None and len(explicit) != len(lines):
        raise ValueError("word_timing.json: عدد صفوف الكلمات لا يطابق عدد الأسطر")
    result = []
    for i, (line, segment) in enumerate(zip(lines, segments)):
        try:
            start, end = map(float, segment)
        except (TypeError, ValueError):
            raise ValueError(f"توقيت السطر {i + 1} يجب أن يكون [start,end] رقميًا")
        if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end):
            raise ValueError(f"توقيت السطر {i + 1} غير صالح")
        words = _words(line)
        if explicit is not None:
            row = explicit[i]
            if not isinstance(row, list) or len(row) != len(words):
                raise ValueError(f"word_timing.json: السطر {i + 1} يحتاج {len(words)} توقيت كلمة")
            clean, previous = [], start
            for j, pair in enumerate(row):
                if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                    raise ValueError(f"word_timing.json: توقيت الكلمة {i + 1}.{j} يجب أن يكون [start,end]")
                try:
                    a, b = map(float, pair)
                except (TypeError, ValueError):
                    raise ValueError(f"word_timing.json: توقيت الكلمة {i + 1}.{j} غير رقمي")
                if not (math.isfinite(a) and math.isfinite(b) and start - .03 <= a < b <= end + .03):
                    raise ValueError(f"word_timing.json: توقيت الكلمة {i + 1}.{j} خارج حدود السطر")
                if a < previous - .02:
                    raise ValueError(f"word_timing.json: تداخل أو ترتيب خاطئ في السطر {i + 1}")
                clean.append([round(a, 4), round(b, 4)])
                previous = b
            result.append(clean)
            continue
        if not words:
            result.append([])
            continue
        weights = [len(w) + 0.6 for w in words]
        total = sum(weights)
        cursor = start
        row = []
        for weight in weights:
            a = cursor
            cursor += (end - start) * weight / total
            row.append([round(a, 4), round(cursor, 4)])
        row[-1][1] = round(end, 4)
        result.append(row)
    return result

def load_word_timing(project_dir, lines, segments):
    path = Path(project_dir) / "word_timing.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"تعذر قراءة word_timing.json: {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("lines"), list):
        raise ValueError("word_timing.json يجب أن يحتوي على مصفوفة lines")
    rows = word_intervals(lines, segments, data["lines"])
    return {"lines": rows, "method": str(data.get("method", "manual-or-external-aligner")),
            "confidence": str(data.get("confidence", "review-required"))}

def resolve_cue(value, lines, segments, explicit=None):
    """Resolve seconds, L<n>[e], or W<line>.<zero-based-word>[e] plus offsets."""
    if isinstance(value, (int, float)):
        n = float(value)
        if not math.isfinite(n) or n < 0:
            raise ValueError("التوقيت الرقمي يجب ألا يكون سالبًا")
        return n
    raw = str(value).strip()
    try:
        n = float(raw)
        if math.isfinite(n) and n >= 0:
            return n
    except ValueError:
        pass
    m = _CUE.fullmatch(raw)
    if not m:
        raise ValueError(f"cue غير صالح: {value}")
    kind, line_s, word_s, end_flag, offsets = m.groups()
    line = int(line_s) - 1
    if not 0 <= line < len(lines) or line >= len(segments):
        raise ValueError(f"cue يشير إلى سطر غير موجود: {value}")
    if kind == "L":
        point = float(segments[line][1 if end_flag else 0])
    else:
        intervals = word_intervals([lines[line]], [segments[line]],
                                   [explicit[line]] if explicit is not None else None)[0]
        word = int(word_s or 0)
        if not 0 <= word < len(intervals):
            raise ValueError(f"cue يشير إلى كلمة غير موجودة: {value}")
        point = intervals[word][1 if end_flag else 0]
    if offsets:
        point += sum(float(x) for x in re.findall(r"[+-]\d*\.?\d+", offsets))
    return max(0.0, round(point, 4))
