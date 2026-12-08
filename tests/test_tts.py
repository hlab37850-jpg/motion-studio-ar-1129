import json, tempfile, unittest, math, shutil, wave, struct
from pathlib import Path
from types import SimpleNamespace
from engine.tts import config, needed, prep_text, _balance_segment, _trim, SR

class NeuralVoiceTests(unittest.TestCase):
    def test_sentence_normalizer_balances_different_input_levels(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = []
            for idx, amplitude in enumerate((0.04, 0.35)):
                src, dst = root / f"in{idx}.wav", root / f"out{idx}.wav"
                samples = [int(32767 * amplitude * math.sin(2 * math.pi * 220 * n / 44100)) for n in range(44100 * 2)]
                with wave.open(str(src), "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
                    w.writeframes(struct.pack("<" + "h" * len(samples), *samples))
                _balance_segment(src, dst)
                with wave.open(str(dst), "rb") as w:
                    data = struct.unpack("<" + "h" * w.getnframes(), w.readframes(w.getnframes()))
                rms = math.sqrt(sum(x * x for x in data) / len(data))
                outputs.append(20 * math.log10(max(rms, 1) / 32767))
            self.assertLess(abs(outputs[0] - outputs[1]), 3.0, outputs)

    def test_trim_preserves_quiet_initial_consonant(self):
        samples = [0] * int(SR * 0.25) + [25] * int(SR * 0.03) + [900] * int(SR * 0.25)
        trimmed = _trim(samples)
        self.assertGreaterEqual(len(trimmed), int(SR * 0.40))
        self.assertEqual(trimmed[0], 0)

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
                dir=root, audio_name="voice.wav", meta={"lang":"ar"}, lines=["hello"]
            )
            self.assertTrue(needed(project))

    def test_matching_voice_keeps_existing_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "voice.wav").write_bytes(b"existing audio")
            project = SimpleNamespace(tts_cfg={"engine":"edge","voice":"ar-YE-SalehNeural"},
                                      dir=root, audio_name="voice.wav", meta={"lang":"ar"}, lines=["hello"])
            from engine.tts import _signature
            (root / "timing.json").write_text(json.dumps({"tts":{"signature":_signature(project, config(project))}}))
            self.assertFalse(needed(project))

    def test_arabic_script_preparation_preserves_diacritics(self):
        cfg = config(SimpleNamespace(tts_cfg=None, meta={"lang":"ar"}))
        self.assertEqual(prep_text("  مَرْحَبًا... بِكُم  ", cfg), "مَرْحَبًا، بِكُم")

if __name__ == "__main__":
    unittest.main()
