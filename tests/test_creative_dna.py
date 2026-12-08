import json
import tempfile
import unittest
from pathlib import Path
from engine.creative_dna import build_profile, apply_creative_dna

class CreativeDNATests(unittest.TestCase):
    def _project(self, root, name, title, script):
        p = root / name
        p.mkdir()
        (p / "script.txt").write_text(script, encoding="utf-8")
        sb = {"meta": {"title": title}, "script": "script.txt", "scenes": [{"lines": [1]}]}
        (p / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False), encoding="utf-8")
        return p

    def test_three_genres_receive_distinct_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tech = self._project(root, "tech", "تقنية", "كيف يعمل الذكاء الاصطناعي وكتابة الكود وبناء تطبيق أندرويد")
            ad = self._project(root, "ad", "إعلان", "حمّل التطبيق الآن واكتشف المنتج والميزات الجديدة")
            story = self._project(root, "story", "قصة", "هذه حكاية رحلة إنسان وتفاصيل قصة وثائقية")
            profiles = [build_profile(p, json.loads((p / "storyboard.json").read_text())) for p in (tech, ad, story)]
            self.assertEqual([p["category"] for p in profiles], ["technology", "product_ad", "story"])
            self.assertEqual(len({p["theme"] for p in profiles}), 3)
            self.assertEqual(len({p["motion"] for p in profiles}), 3)
            self.assertEqual(len({p["sound"] for p in profiles}), 3)

    def test_apply_writes_profile_without_forcing_audio_design(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self._project(Path(tmp), "demo", "شرح برمجة", "تعلم كتابة الكود")
            profile, audit = apply_creative_dna(p)
            sb = json.loads((p / "storyboard.json").read_text(encoding="utf-8"))
            self.assertEqual(sb["meta"]["creative_dna"]["fingerprint"], profile["fingerprint"])
            self.assertFalse(sb["meta"]["audio_design"])
            self.assertTrue((p / "creative_profile.json").is_file())
            self.assertTrue((p / "build" / "creative-audit.json").is_file())
            self.assertEqual(audit["status"], "pass")

if __name__ == "__main__":
    unittest.main()
