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
    def test_invalid_camera_zoom(self):
        self.sb["scenes"][0]["camera"] = {"from": {"zoom": 1}, "to": {"zoom": 2}}
        self.save()
        err, _, _ = validate(self.d)
        self.assertTrue(any("camera.to.zoom" in e for e in err))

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
        sbf = d / "storyboard.json"
        sb = json.loads(sbf.read_text(encoding="utf-8"))
        sb["scenes"][0]["camera"] = {"from": {"x": 0, "y": 0, "zoom": 1}, "to": {"x": 12, "y": -6, "zoom": 1.04}, "easing": "io"}
        sbf.write_text(json.dumps(sb, ensure_ascii=False), encoding="utf-8")
        out = subprocess.run([sys.executable, "-m", "engine.cli", "render", str(d), "--scale", "0.25", "--limit", "2"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertTrue((d / "build/video.mp4").exists())
    def test_render_9x16(self): self._smoke("9:16", "midnight")
    def test_render_16x9(self): self._smoke("16:9", "daylight")
    def test_render_1x1(self): self._smoke("1:1", "sunset")
    def test_verify_emits_quality_bundle(self):
        d = make_project(Path(tempfile.mkdtemp()) / "p")
        sbf = d / "storyboard.json"
        sb = json.loads(sbf.read_text(encoding="utf-8"))
        sb["audio"] = None
        sbf.write_text(json.dumps(sb, ensure_ascii=False), encoding="utf-8")
        rendered = subprocess.run([sys.executable, "-m", "engine.cli", "render", str(d), "--scale", "0.25", "--limit", "2"],
                                  cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(rendered.returncode, 0, rendered.stdout + rendered.stderr)
        checked = subprocess.run([sys.executable, "-m", "engine.cli", "verify", str(d), "--scale", "0.25"],
                                 cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        for name in ("quality-report.json", "metadata.json", "thumbnail.jpg"):
            self.assertTrue((d / "build" / name).is_file(), name)
        report = json.loads((d / "build/quality-report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "passed")

    def test_runtime_error_is_reported(self):
        d = make_project(Path(tempfile.mkdtemp()) / "p")
        sb = json.loads((d / "storyboard.json").read_text(encoding="utf-8")); sb["scenes"][0]["elements"] = [{"type": "icon", "name": "nonexistent-icon"}]
        (d / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False), encoding="utf-8")
        out = subprocess.run([sys.executable, "-m", "engine.cli", "preview", str(d)], cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(out.returncode, 0); self.assertIn("أيقونة غير معروفة", out.stdout + out.stderr)


class FakeTTS:
    """بديل لـ supertonic لاختبار خط الأنابيب دون تنزيل النموذج."""
    calls = []
    def get_voice_style(self, voice_name): self.voice = voice_name; return {"voice": voice_name}
    def synthesize(self, text, voice_style=None, total_steps=8, speed=1.0, lang="en", **kw):
        FakeTTS.calls.append((text, voice_style["voice"], lang))
        return ([0.0] * 10, len(text) * 0.05)
    def save_audio(self, wav, path):
        import math, struct, wave
        text_len = 20
        sr = 24000; dur = 1.0
        frames = [0] * int(0.2 * sr) + [int(8000 * math.sin(2 * math.pi * 400 * k / sr)) for k in range(int(dur * sr))] + [0] * int(0.3 * sr)
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(struct.pack("<%dh" % len(frames), *frames))

class TTSTests(unittest.TestCase):
    def setUp(self):
        from helpers import make_project
        self.d = make_project(Path(tempfile.mkdtemp()) / "p")
        (self.d / "voice.wav").unlink()
        sb = json.loads((self.d / "storyboard.json").read_text(encoding="utf-8"))
        sb["meta"]["tts"] = {"engine": "supertonic", "voice": "M5", "gap": 1.0, "lead": 0.4, "tail": 0.8}
        (self.d / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False), encoding="utf-8")
        FakeTTS.calls.clear()
    def test_prep_text(self):
        from engine.tts import prep_text, DEFAULTS
        c = dict(DEFAULTS)
        self.assertEqual(prep_text("هل جرّبت... فأعطاك؟", c), "هل جرّبت، فأعطاك؟")
        c["diacritics"] = "strip"; self.assertEqual(prep_text("جَرَّبْتَ", c), "جربت")
    def test_pending_audio_allows_validate_and_needed(self):
        from engine.tts import needed
        from engine.project import Project
        p = Project(self.d, need_audio=False)
        self.assertTrue(p.audio_pending); self.assertTrue(needed(p))
        err, warn, _ = validate(self.d); self.assertEqual(err, []); self.assertTrue(any("Supertonic" in w for w in warn))
    def test_exact_timing_and_cache(self):
        from engine.tts import synthesize_project, needed
        from engine.project import Project
        r = synthesize_project(self.d, factory=FakeTTS, log=lambda *a: None)
        self.assertEqual(len(r["segments"]), 8); self.assertEqual({c[1] for c in FakeTTS.calls}, {"M5"})
        self.assertEqual({c[2] for c in FakeTTS.calls}, {"ar"})
        segs = r["segments"]
        self.assertAlmostEqual(segs[0][0], 0.4, delta=0.01)                              # بعد lead مباشرة
        for i in range(7): self.assertAlmostEqual(segs[i + 1][0] - segs[i][1], 1.0, delta=0.001)   # الوقفة بين الأسطر
        self.assertAlmostEqual(r["duration"], segs[-1][1] + 0.8, delta=0.25)             # يشمل loudnorm
        p = Project(self.d); t = p.timing(); self.assertEqual(t["method"], "tts-exact")
        self.assertFalse(needed(p))
        n = len(FakeTTS.calls); synthesize_project(self.d, factory=FakeTTS, log=lambda *a: None)
        self.assertEqual(len(FakeTTS.calls), n)                                          # الكاش: لا إعادة توليد
        out = subprocess.run([sys.executable, "-m", "engine.cli", "verify", str(self.d)], cwd=ROOT, capture_output=True, text=True)
    def test_stale_timing_ignored_when_audio_replaced(self):
        from engine.tts import synthesize_project
        from engine.project import Project
        synthesize_project(self.d, factory=FakeTTS, log=lambda *a: None)
        from helpers import make_audio
        make_audio(self.d / "voice.wav", 8)          # المستخدم استبدل الصوت بتسجيله
        t = Project(self.d).timing(); self.assertNotEqual(t["method"], "tts-exact")

if __name__ == "__main__":
    unittest.main()
