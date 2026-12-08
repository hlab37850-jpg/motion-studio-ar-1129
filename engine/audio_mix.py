"""Optional music + sound-effect mixing with voice-aware ducking."""
from pathlib import Path
import math
import re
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

def _has_signal(paths):
    """Avoid loudnorm NaN on all-silent inputs while still mastering real audio."""
    for path in paths:
        result = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"],
                                capture_output=True, text=True)
        match = re.search(r"max_volume:\s*(-?[\d.]+)\s*dB", result.stderr)
        if match and float(match.group(1)) > -55.0:
            return True
    return False

def build_audio_mix(project):
    """Return (extra_input_paths, filter_complex, output_label), or None."""
    cfg = project.sb.get("audio_mix")
    if not cfg:
        return None
    if not project.audio or not project.audio.is_file():
        raise AudioMixError("audio_mix يحتاج إلى ملف تعليق صوتي موجود")
    if not isinstance(cfg, dict):
        raise AudioMixError("audio_mix يجب أن يكون كائنًا")
    from .timeline import resolve_cue, load_word_timing
    inputs = []
    music = cfg.get("music")
    voice_chain = (
        "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
        "acompressor=threshold=0.08:ratio=2.5:attack=15:release=220:makeup=2,"
        "alimiter=limit=0.93"
    )
    if music:
        chains = [f"[1:a]{voice_chain},asplit=2[narr_sc][narr_mix]"]
    else:
        chains = [f"[1:a]{voice_chain}[narr_mix]"]
    base = "narr_mix"
    if music:
        path = _asset(project, music, "audio_mix.music")
        gain = _gain(cfg.get("music_gain"), 0.18, "music_gain")
        inputs.append(path)
        chains.append(f"[2:a]aresample=48000,volume={gain:.4f}[music]")
        try:
            ratio = float(cfg.get("duck_ratio", 8))
            attack = int(cfg.get("duck_attack_ms", 20))
            release = int(cfg.get("duck_release_ms", 350))
        except (TypeError, ValueError):
            raise AudioMixError("إعدادات خفض الموسيقى يجب أن تكون رقمية")
        if not math.isfinite(ratio) or not 1 <= ratio <= 20:
            raise AudioMixError("duck_ratio يجب أن يكون بين 1 و20")
        if not 1 <= attack <= 2000 or not 20 <= release <= 5000:
            raise AudioMixError("قيم duck_attack_ms/release_ms خارج الحدود")
        chains.append(f"[music][narr_sc]sidechaincompress=threshold=0.03:ratio={ratio:.3f}:attack={attack}:release={release}[ducked]")
        chains.append("[narr_mix][ducked]amix=inputs=2:duration=first:dropout_transition=2[base]")
        base = "base"
    sfx = cfg.get("sfx", [])
    if not isinstance(sfx, list):
        raise AudioMixError("audio_mix.sfx يجب أن تكون قائمة")
    for i, item in enumerate(sfx):
        if not isinstance(item, dict):
            raise AudioMixError(f"sfx[{i}] يجب أن يكون كائنًا")
        path = _asset(project, item.get("src"), f"sfx[{i}].src")
        try:
            timing = project.timing()
            explicit = load_word_timing(project.dir, project.lines, timing["segments"])
            at = resolve_cue(item.get("at", 0), project.lines, timing["segments"], explicit["lines"] if explicit else None)
        except (TypeError, ValueError, IndexError) as e:
            raise AudioMixError(f"sfx[{i}].at: {e}")
        gain = _gain(item.get("gain"), 0.7, f"sfx[{i}].gain")
        inputs.append(path)
        idx = 2 + len(inputs) - 1
        delay = int(round(at * 1000))
        chains.append(f"[{idx}:a]aresample=48000,volume={gain:.4f},adelay={delay}|{delay}[sfx{i}]")
        chains.append(f"[{base}][sfx{i}]amix=inputs=2:duration=first:dropout_transition=0[mix{i}]")
        base = f"mix{i}"
    if cfg.get("normalize", True) and _has_signal([project.audio, *inputs]):
        chains.append(f"[{base}]loudnorm=I=-16:TP=-1.5:LRA=8[aout]")
    elif cfg.get("normalize", True):
        chains.append(f"[{base}]alimiter=limit=0.95[aout]")
    else:
        chains.append(f"[{base}]anull[aout]")
    return inputs, ";".join(chains), "[aout]"
