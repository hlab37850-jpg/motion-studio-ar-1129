import tempfile, unittest, wave, subprocess, shutil
from pathlib import Path
from types import SimpleNamespace
from engine.audio_mix import build_audio_mix, AudioMixError

class AudioMixTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.voice = self.d / "voice.wav"
        for p in (self.voice, self.d / "music.wav", self.d / "whoosh.wav"):
            with wave.open(str(p), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 800)
        self.p = SimpleNamespace(dir=self.d, audio=self.voice, lines=["hello world"], timing=lambda: {"segments": [[0, 1]]}, sb={"audio_mix": {
            "music": "music.wav", "music_gain": 0.2, "duck_ratio": 8,
            "sfx": [{"src": "whoosh.wav", "at": "W1.1", "gain": 0.6}]
        }})

    def test_voice_only_graph_has_no_unused_sidechain_output(self):
        self.p.sb["audio_mix"] = {"normalize": True}
        inputs, graph, label = build_audio_mix(self.p)
        self.assertEqual(inputs, [])
        self.assertEqual(label, "[aout]")
        self.assertNotIn("asplit=2", graph)
        self.assertNotIn("narr_sc", graph)
        self.assertNotIn("acompressor=", graph)
        self.assertIn("[narr_mix]", graph)

    def test_music_ducking_and_sfx_graph(self):
        inputs, graph, label = build_audio_mix(self.p)
        self.assertEqual([x.name for x in inputs], ["music.wav", "whoosh.wav"])
        self.assertNotIn("sidechaincompress", graph)
        self.assertNotIn("narr_sc", graph)
        self.assertIn("volume=0.2000[music]", graph)
        self.assertIn("[narr_mix][music]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[base]", graph)
        self.assertNotIn("acompressor=", graph)
        self.assertIn("alimiter=limit=0.93", graph)
        self.assertNotIn("loudnorm=", graph)
        self.assertIn("adelay=500|500", graph)
        self.assertEqual(label, "[aout]")
        self.assertIn("alimiter", graph)  # all fixtures are silent; do not feed NaN to AAC

    def test_ffmpeg_accepts_mixed_audio_graph(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg unavailable")
        inputs, graph, label = build_audio_mix(self.p)
        out = self.d / "mixed.mp4"
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=0.5:r=10", "-i", str(self.voice)]
        for path in inputs:
            cmd += ["-i", str(path)]
        cmd += ["-filter_complex", graph, "-map", "0:v:0", "-map", label, "-c:v", "libx264", "-c:a", "aac", "-shortest", str(out)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(out.is_file())

    def test_reject_path_traversal(self):
        self.p.sb["audio_mix"]["music"] = "../outside.wav"
        with self.assertRaises(AudioMixError): build_audio_mix(self.p)

    def test_reject_invalid_gain(self):
        self.p.sb["audio_mix"]["music_gain"] = 4
        with self.assertRaises(AudioMixError): build_audio_mix(self.p)

    def test_reject_missing_voice(self):
        self.p.audio = None
        with self.assertRaises(AudioMixError): build_audio_mix(self.p)

if __name__ == "__main__":
    unittest.main()
