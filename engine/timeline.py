"""Shared scene/line/word timing utilities.

Word boundaries are estimated from character weights unless an upstream
aligner supplies explicit intervals. Line boundaries come from timing.json.
"""
import math
import re

_CUE = re.compile(r"^([LW])(\d+)(?:\.(\d+))?(e)?((?:[+-]\d*\.?\d+)*)$")

def _words(text):
    text = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text)
    text = re.sub(r"[\u2026.:،,!?؟؛]", " ", text)
    return text.split()

def word_intervals(lines, segments):
    if len(lines) != len(segments):
        raise ValueError("عدد أسطر النص لا يطابق عدد مقاطع التوقيت")
    result = []
    for line, segment in zip(lines, segments):
        start, end = map(float, segment)
        words = _words(line)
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

def resolve_cue(value, lines, segments):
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
        intervals = word_intervals([lines[line]], [segments[line]])[0]
        word = int(word_s or 0)
        if not 0 <= word < len(intervals):
            raise ValueError(f"cue يشير إلى كلمة غير موجودة: {value}")
        point = intervals[word][1 if end_flag else 0]
    if offsets:
        point += sum(float(x) for x in re.findall(r"[+-]\d*\.?\d+", offsets))
    return max(0.0, round(point, 4))
