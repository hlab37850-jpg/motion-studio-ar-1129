import shutil
import tempfile
import unittest
from pathlib import Path
from engine.sound_design import generate_sound_assets

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class SoundDesignTests(unittest.TestCase):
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
