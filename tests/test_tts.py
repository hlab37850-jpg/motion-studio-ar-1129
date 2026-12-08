import json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from engine.tts import config, needed, prep_text, _trim, _signature, SR

class NarrationRegressionTests(unittest.TestCase):
    def test_defaults_restore_proven_supertonic_profile(self):
        cfg = config(SimpleNamespace(tts_cfg=None, meta={"lang":"ar"}))
        self.assertEqual(cfg["engine"], "supertonic")
        self.assertEqual(cfg["voice"], "M5")
        self.assertEqual(cfg["speed"], 1.0)
        self.assertEqual(cfg["steps"], 8)
        self.assertEqual(cfg["gap"], 1.0)
        self.assertEqual(cfg["lead"], 0.4)
        self.assertEqual(cfg["tail"], 0.8)

    def test_trim_keeps_preroll_and_small_leading_pad(self):
        samples = [0] * int(SR * 0.25) + [300] * int(SR * 0.03) + [900] * int(SR * 0.25)
        trimmed = _trim(samples)
        self.assertGreaterEqual(len(trimmed), int(SR * 0.30))
        self.assertEqual(trimmed[0], 0)

    def test_arabic_script_preparation_preserves_diacritics(self):
        cfg = config(SimpleNamespace(tts_cfg=None, meta={"lang":"ar"}))
        self.assertEqual(prep_text("  مَرْحَبًا... بِكُم  ", cfg), "مَرْحَبًا، بِكُم")

    def test_new_mastering_signature_invalidates_legacy_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "voice.wav").write_bytes(b"existing audio")
            project = SimpleNamespace(
                tts_cfg={"engine":"supertonic","voice":"M5","speed":1.0,"steps":8,"gap":1.0,"lead":0.4,"tail":0.8},
                dir=root, audio_name="voice.wav", meta={"lang":"ar"}, lines=["hello"]
            )
            (root / "timing.json").write_text(json.dumps({"tts":{"engine":"edge","voice":"ar-YE-SalehNeural"}}))
            self.assertTrue(needed(project))
            cfg = config(project)
            (root / "timing.json").write_text(json.dumps({"tts":{"signature":_signature(project,cfg)}}))
            self.assertFalse(needed(project))

if __name__ == "__main__":
    unittest.main()
