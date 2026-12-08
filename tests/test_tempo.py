import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from engine.tempo import change_tempo

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class TempoTests(unittest.TestCase):
    def test_atempo_reduces_duration_without_changing_container(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "voice.wav"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
                "-c:a", "pcm_s16le", str(path)], check=True)
            result = change_tempo(path, 1.1)
            self.assertTrue(result["changed"])
            self.assertAlmostEqual(result["after"], 4 / 1.1, delta=0.12)
            self.assertTrue(path.exists())
            self.assertFalse(Path(tmp, "voice.tempo.tmp.wav").exists())

    def test_rejects_extreme_speed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "voice.wav"
            path.write_bytes(b"")
            with self.assertRaises(ValueError):
                change_tempo(path, 2.0)

if __name__ == "__main__":
    unittest.main()
