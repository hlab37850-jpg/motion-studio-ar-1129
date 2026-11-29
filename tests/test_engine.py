import json, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests"))
from helpers import make_audio, make_project, LINES
from engine import audio as A
from engine.validate import validate
from engine.project import ProjectError

class AudioTests(unittest.TestCase):
    def test_silence_segmentation_matches_expected(self):
        d = Path(tempfile.mkdtemp()); exp = make_audio(d / "v.wav", 8)
        r = A.analyze(d / "v.wav", LINES)
        self.assertEqual(len(r["segments"]), 8)
        self.assertEqual(r["confidence"], "high")
        for (s, e), (es, ee) in zip(r["segments"], exp):
            self.assertAlmostEqual(s, es, delta=0.15); self.assertAlmostEqual(e, ee, delta=0.15)

    def test_fallback_when_not_enough_pauses(self):
        d = Path(tempfile.mkdtemp()); make_audio(d / "v.wav", 3)
        r = A.analyze(d / "v.wav", LINES[:8])  # asks for 8 lines but only 3 bursts exist
        self.assertEqual(r["confidence"], "low"); self.assertEqual(len(r["segments"]), 8); self.assertTrue(r["warnings"])

class ValidateTests(unittest.TestCase):
    def setUp(self):
        self.d = make_project(Path(tempfile.mkdtemp()) / "p")
        self.sbf = self.d / "storyboard.json"; self.sb = json.loads(self.sbf.read_text(encoding="utf-8"))
    def save(self): self.sbf.write_text(json.dumps(self.sb, ensure_ascii=False), encoding="utf-8")
    def test_valid(self):
        err, _, _ = validate(self.d); self.assertEqual(err, [])
    def test_uncovered_line(self):
        self.sb["scenes"].pop(); self.save()
        err, _, _ = validate(self.d); self.assertTrue(any("غير مغطاة" in e for e in err))
    def test_unknown_type_cue_icon_anim_asset(self):
        self.sb["scenes"][1]["elements"] = [{"type": "nope"}, {"type": "icon", "name": "zzz", "at": "L99"}, {"type": "text", "text": "x", "in": "boom", "at": "banana"}, {"type": "image", "src": "assets/none.png"}]
        self.save(); err, _, _ = validate(self.d); txt = "\n".join(err)
        for k in ("نوع عنصر غير معروف", "أيقونة غير معروفة", "خارج 1..", "حركة in غير معروفة", "cue غير صالح", "غير موجود في assets"):
            self.assertIn(k, txt)
    def test_bad_json_message(self):
        self.sbf.write_text("{bad", encoding="utf-8")
        with self.assertRaises(ProjectError): validate(self.d)

class RenderTests(unittest.TestCase):
    def test_registry_in_sync_with_runtime(self):
        r = subprocess.run([sys.executable, "-m", "engine.cli", "registry", "--check"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
    def _smoke(self, fmt, theme):
        d = make_project(Path(tempfile.mkdtemp()) / "p", fmt, theme)
        out = subprocess.run([sys.executable, "-m", "engine.cli", "render", str(d), "--scale", "0.25", "--limit", "2"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertTrue((d / "build/video.mp4").exists())
    def test_render_9x16(self): self._smoke("9:16", "midnight")
    def test_render_16x9(self): self._smoke("16:9", "daylight")
    def test_render_1x1(self): self._smoke("1:1", "sunset")
    def test_runtime_error_is_reported(self):
        d = make_project(Path(tempfile.mkdtemp()) / "p")
        sb = json.loads((d / "storyboard.json").read_text(encoding="utf-8")); sb["scenes"][0]["elements"] = [{"type": "icon", "name": "nonexistent-icon"}]
        (d / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False), encoding="utf-8")
        out = subprocess.run([sys.executable, "-m", "engine.cli", "preview", str(d)], cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(out.returncode, 0); self.assertIn("أيقونة غير معروفة", out.stdout + out.stderr)

if __name__ == "__main__":
    unittest.main()
