import json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from engine.tts import config, needed, prep_text

class NeuralVoiceTests(unittest.TestCase):
    def test_default_is_yemeni_male_neural_voice(self):
        cfg = config(SimpleNamespace(tts_cfg=None, meta={"lang":"ar"}))
        self.assertEqual(cfg["engine"], "edge")
        self.assertEqual(cfg["voice"], "ar-YE-SalehNeural")
        self.assertEqual(cfg["rate"], "-5%")
        self.assertEqual(cfg["pitch"], "-2Hz")

    def test_voice_change_invalidates_existing_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "voice.wav").write_bytes(b"existing audio")
            (root / "timing.json").write_text(json.dumps({"tts":{"engine":"supertonic","voice":"M5"}}))
            project = SimpleNamespace(
                tts_cfg={"engine":"edge","voice":"ar-YE-SalehNeural"},
                dir=root, audio_name="voice.wav"
            )
            self.assertTrue(needed(project))

    def test_matching_voice_keeps_existing_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "voice.wav").write_bytes(b"existing audio")
            (root / "timing.json").write_text(json.dumps({"tts":{"engine":"edge","voice":"ar-YE-SalehNeural"}}))
            project = SimpleNamespace(
                tts_cfg={"engine":"edge","voice":"ar-YE-SalehNeural"},
                dir=root, audio_name="voice.wav"
            )
            self.assertFalse(needed(project))

    def test_arabic_script_preparation_preserves_diacritics(self):
        cfg = config(SimpleNamespace(tts_cfg=None, meta={"lang":"ar"}))
        self.assertEqual(prep_text("  مَرْحَبًا... بِكُم  ", cfg), "مَرْحَبًا، بِكُم")

if __name__ == "__main__":
    unittest.main()
