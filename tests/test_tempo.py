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

    def test_project_tempo_is_idempotent_and_updates_sentence_timing(self):
        from engine.tempo import adjust_project_audio
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "build").mkdir()
            audio = root / "voice.wav"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(audio)], check=True)
            storyboard = {"meta": {"audio_speed": 1.25}, "audio": "voice.wav",
                          "script": ["الجملة الأولى", "الجملة الثانية"], "scenes": []}
            (root / "storyboard.json").write_text(json.dumps(storyboard, ensure_ascii=False), encoding="utf-8")
            original_segments = [[0.2, 0.8], [1.0, 1.8]]
            timing_path = root / "timing.json"
            timing_path.write_text(json.dumps({"duration": 2.0, "segments": original_segments,
                "audio_size": audio.stat().st_size, "method": "test"}), encoding="utf-8")

            first = adjust_project_audio(root)
            self.assertTrue(first["changed"])
            self.assertAlmostEqual(first["after"], 1.6, delta=0.08)
            timing = json.loads(timing_path.read_text(encoding="utf-8"))
            self.assertEqual(timing["segments"], [[0.16, 0.64], [0.8, 1.44]])
            self.assertEqual(timing["audio_size"], audio.stat().st_size)

            second = adjust_project_audio(root)
            self.assertFalse(second["changed"])
            self.assertAlmostEqual(second.get("after", first["after"]), 1.6, delta=0.08)
            again = json.loads(timing_path.read_text(encoding="utf-8"))
            self.assertEqual(again["segments"], timing["segments"])

            storyboard["meta"]["audio_speed"] = 1.0
            (root / "storyboard.json").write_text(json.dumps(storyboard), encoding="utf-8")
            restored = adjust_project_audio(root)
            self.assertTrue(restored["restored"])
            self.assertEqual(restored["before"], restored["after"])
            self.assertEqual(json.loads(timing_path.read_text(encoding="utf-8"))["segments"], original_segments)

if __name__ == "__main__":
    unittest.main()
