import tempfile, unittest, wave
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
        self.p = SimpleNamespace(dir=self.d, audio=self.voice, sb={"audio_mix": {
            "music": "music.wav", "music_gain": 0.2, "duck_ratio": 8,
            "sfx": [{"src": "whoosh.wav", "at": 2.5, "gain": 0.6}]
        }})

    def test_music_ducking_and_sfx_graph(self):
        inputs, graph, label = build_audio_mix(self.p)
        self.assertEqual([x.name for x in inputs], ["music.wav", "whoosh.wav"])
        self.assertIn("sidechaincompress", graph)
        self.assertIn("adelay=2500|2500", graph)
        self.assertEqual(label, "[aout]")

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
