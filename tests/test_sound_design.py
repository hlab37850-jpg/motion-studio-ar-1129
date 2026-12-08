import hashlib
import math
import shutil
import struct
import tempfile
import unittest
import wave
from pathlib import Path
from engine.sound_design import generate_sound_assets

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class SoundDesignTests(unittest.TestCase):
    def test_profiles_generate_distinct_audio_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            profiles = ("electronic-pulse", "cinematic-brand", "warm-documentary", "soft-focus")
            hashes = []
            for profile in profiles:
                result = generate_sound_assets(tmp, 2.5, profile)
                self.assertEqual(result["sound_profile"], profile)
                hashes.append(hashlib.sha256(Path(result["music"]).read_bytes()).hexdigest())
            self.assertEqual(len(set(hashes)), len(profiles))


    def test_music_bed_has_no_slow_beating_or_level_pumping(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = generate_sound_assets(tmp, 12.0, "electronic-pulse")
            with wave.open(str(result["music"]), "rb") as wav:
                rate, channels, width = wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
                self.assertEqual((rate, channels, width), (48000, 2, 2))
                raw = wav.readframes(wav.getnframes())
            samples = struct.unpack("<" + "h" * (len(raw) // 2), raw)
            levels = []
            for second in range(2, 7):
                start = second * rate * channels
                chunk = samples[start:start + rate * channels]
                rms = math.sqrt(sum(x*x for x in chunk) / len(chunk))
                levels.append(20 * math.log10(max(rms, 1) / 32767))
            self.assertLess(max(levels) - min(levels), 0.5, levels)

    def test_generates_original_music_and_transition_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = generate_sound_assets(tmp, 4.0)
            self.assertTrue(Path(result["music"]).is_file())
            self.assertTrue(Path(result["whoosh"]).is_file())
            self.assertTrue(Path(result["chime"]).is_file())
            self.assertAlmostEqual(result["music_duration"], 4.0, delta=0.15)
            self.assertGreater(result["whoosh_duration"], 0.3)
            self.assertLess(result["whoosh_duration"], 1.0)
            self.assertGreater(result["chime_duration"], 0.5)
            self.assertLess(result["chime_duration"], 1.2)

if __name__ == "__main__":
    unittest.main()
