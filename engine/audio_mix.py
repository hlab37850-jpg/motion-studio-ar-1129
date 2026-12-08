"""Transparent narration-first mix; no dynamic gain control or pumping."""
from pathlib import Path
import math
import subprocess
from .project import ProjectError

class AudioMixError(ProjectError):
    pass

def _asset(project, value, label):
    if not isinstance(value, str) or not value.strip():
        raise AudioMixError(f"{label}: مسار الملف مطلوب")
    root = project.dir.resolve()
    path = (root / value).resolve()
    if root not in path.parents:
        raise AudioMixError(f"{label}: يجب أن يبقى الملف داخل مجلد المشروع")
    if not path.is_file():
        raise AudioMixError(f"{label}: الملف غير موجود: {value}")
    return path

def _gain(value, default, label):
    try:
        n = float(default if value is None else value)
    except (TypeError, ValueError):
        raise AudioMixError(f"{label}: يجب أن تكون قيمة رقمية")
    if not math.isfinite(n) or not 0 <= n <= 2:
        raise AudioMixError(f"{label}: القيمة يجب أن تكون بين 0 و2")
    return n

def build_audio_mix(project):
    """Return (extra_input_paths, filter_complex, output_label), or None."""
    cfg = project.sb.get("audio_mix")
    if not cfg:
        return None
    if not project.audio or not project.audio.is_file():
        raise AudioMixError("audio_mix يحتاج إلى ملف تعليق صوتي موجود")
    if not isinstance(cfg, dict):
        raise AudioMixError("audio_mix يجب أن يكون كائنًا")
    inputs = []
    chains = ["[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[narration]"]
    base = "narration"
    music = cfg.get("music")
    if music:
        path = _asset(project, music, "audio_mix.music")
        gain = _gain(cfg.get("music_gain"), 0.08, "music_gain")
        inputs.append(path)
        chains.append(f"[2:a]aresample=48000,volume={gain:.4f}[music]")
        chains.append("[narration][music]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[mixbed]")
        base = "mixbed"
    sfx = cfg.get("sfx", [])
    if not isinstance(sfx, list):
        raise AudioMixError("audio_mix.sfx يجب أن تكون قائمة")
    if sfx:
        # Effects can mask words and are deliberately rejected in the stable narration profile.
        raise AudioMixError("المؤثرات الصوتية معطلة في ملف الصوت المستقر؛ احذف audio_mix.sfx")
    chains.append(f"[{base}]anull[aout]")
    return inputs, ";".join(chains), "[aout]"
