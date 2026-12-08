import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from engine.visual_assets import category_for, svg_for, apply_scene_visuals

class VisualAssetTests(unittest.TestCase):
    def test_semantic_categories(self):
        self.assertEqual(category_for("كيف تعمل الأقمار الصناعية في المدار؟"), "satellite")
        self.assertEqual(category_for("حماية البيانات والتشفير"), "security")
        self.assertEqual(category_for("تطبيق أندرويد على الهاتف"), "phone")

    def test_svg_is_topic_specific_and_well_formed(self):
        sat = svg_for("satellite", {})
        code = svg_for("code", {})
        ET.fromstring(sat)
        ET.fromstring(code)
        self.assertIn("ellipse", sat)
        self.assertIn("path", code)
        self.assertNotEqual(sat, code)

    def test_creative_palette_changes_generated_svg(self):
        default = svg_for("code", {})
        custom = svg_for("code", {"c1": "#123456"})
        self.assertNotEqual(default, custom)
        self.assertIn("#123456", custom)

    def test_scene_visuals_add_real_project_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "script.txt").write_text("كيف تعمل الأقمار الصناعية؟", encoding="utf-8")
            sb = {"meta": {"theme": "midnight"}, "script": "script.txt",
                  "scenes": [{"id": "sat", "lines": [1], "kind": "big-text", "icon": "globe"}]}
            count = apply_scene_visuals(root, sb)
            self.assertEqual(count, 1)
            self.assertIsNone(sb["scenes"][0]["icon"])
            src = sb["scenes"][0]["elements"][0]["src"]
            self.assertTrue((root / src).is_file())
            self.assertEqual(sb["scenes"][0]["visual_category"], "satellite")

if __name__ == "__main__":
    unittest.main()
