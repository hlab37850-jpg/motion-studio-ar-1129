import re, unittest
from motion_engine.scenes import tutorial as T
from motion_engine.design.color import hex_to_rgb, contrast_ratio, over
from motion_engine.scenes.hook import load_theme


class TestTutorial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = T.TutorialScene()
        cls.ids = set(re.findall(r'id="([^"]+)"', cls.s.html(1080, 1920, None)))

    def test_every_state_key_has_an_element(self):
        missing = set()
        n = int(T.END * 10)
        for i in range(n + 1):
            for k in self.s.state(i / 10).keys():
                if k not in self.ids: missing.add(k)
        self.assertEqual(missing, set())

    def test_ids_are_unique(self):
        all_ids = re.findall(r'id="([^"]+)"', self.s.html(1080, 1920, None))
        dup = {i for i in all_ids if all_ids.count(i) > 1}
        self.assertEqual(dup, set())

    def test_slides_cover_whole_timeline(self):
        for i in range(int(T.END * 20)):
            t = i / 20
            active = [k for k in range(9) if self.s.state(t)[f"sl{k}"].get("d") == "block"]
            self.assertTrue(active, f"no active slide at t={t}")

    def test_transitions_overlap_only_two_slides(self):
        for i in range(int(T.END * 20)):
            t = i / 20
            self.assertLessEqual(sum(1 for k in range(9) if self.s.state(t)[f"sl{k}"].get("d") == "block"), 2)

    def test_always_moving(self):
        for i in range(0, int(T.END * 5)):
            t = i / 5
            self.assertNotEqual(self.s.state(t)["world"], self.s.state(t + 0.4)["world"])

    def test_pure(self):
        self.assertEqual(self.s.state(17.77), self.s.state(17.77))

    def test_captions_short_enough_for_3_lines(self):
        for i, c in T.CAPTIONS.items():
            self.assertLessEqual(len(c), 100, i)

    def test_caption_and_dim_text_contrast_AAA(self):
        th = load_theme("tech"); c = th["colors"]
        card = hex_to_rgb(c["card"])
        for bd in ("accent1", "accent2", "bg1", "bg0"):
            comp = over(card, 0.66, hex_to_rgb(c[bd]))
            self.assertGreaterEqual(contrast_ratio((255, 255, 255), comp), 7.0, bd)
        # dim text sits on the dark background dimmed blobs (opacity .38 max over bg0)
        for ac in ("accent1", "accent2"):
            worst = over(hex_to_rgb(c[ac]), 0.30, hex_to_rgb(c["bg0"]))
            self.assertGreaterEqual(contrast_ratio(hex_to_rgb(T.C["dim"]), worst), 7.0, ac)
            self.assertGreaterEqual(contrast_ratio((255, 255, 255), worst), 7.0, ac)


if __name__ == "__main__":
    unittest.main()
