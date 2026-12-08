"""Pitch-preserving narration tempo adjustment."""
import os
import subprocess
from pathlib import Path

def _duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True, check=True
    )
    return float(result.stdout.strip())

def change_tempo(audio_path, speed):
    path = Path(audio_path)
    speed = float(speed)
    if not 0.85 <= speed <= 1.25:
        raise ValueError("audio_speed يجب أن يكون بين 0.85 و1.25")
    if path.suffix.lower() != ".wav":
        raise ValueError("تعديل السرعة الحالي يتطلب ملف WAV")
    before = _duration(path)
    if abs(speed - 1.0) < 0.0001:
        return {"changed": False, "speed": 1.0, "before": before, "after": before}
    temp = path.with_name(path.stem + ".tempo.tmp.wav")
    try:
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path),
             "-vn", "-filter:a", f"atempo={speed:.4f}", "-c:a", "pcm_s16le", str(temp)],
            check=True, capture_output=True
        )
        after = _duration(temp)
        if after <= 0 or after >= before:
            raise RuntimeError("لم ينتج تعديل السرعة مدة صوت صحيحة")
        os.replace(temp, path)
        return {"changed": True, "speed": speed, "before": before, "after": after}
    finally:
        if temp.exists():
            temp.unlink()

def adjust_project_audio(project_dir):
    from .project import Project, ProjectError
    project = Project(project_dir)
    speed = float(project.meta.get("audio_speed", 1.0))
    if abs(speed - 1.0) < 0.0001:
        return {"changed": False, "speed": 1.0}
    if not project.audio or not project.audio.is_file():
        raise ProjectError("تعديل السرعة يحتاج ملف صوت موجودًا")
    try:
        return change_tempo(project.audio, speed)
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        raise ProjectError(f"فشل تعديل سرعة التعليق: {exc}") from exc
