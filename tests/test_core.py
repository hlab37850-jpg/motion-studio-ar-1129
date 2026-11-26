import math, unittest
from motion_engine.core.timeline import spring, Track, ease_out_back, EASINGS, stagger, sequence
from motion_engine.design.color import hex_to_rgb, contrast_ratio, over
from motion_engine.scenes.hook import load_theme, HookScene


class TestTimeline(unittest.TestCase):
    def test_easing_endpoints(self):
        for name, f in EASINGS.items():
            self.assertAlmostEqual(f(0.0), 0.0, places=6, msg=name)
            self.assertAlmostEqual(f(1.0), 1.0, places=6, msg=name)

    def test_spring_settles_and_overshoots(self):
        vals = [spring(i / 100) for i in range(0, 300)]
        self.assertGreater(max(vals), 1.0)              # under-damped -> overshoot
        self.assertAlmostEqual(vals[-1], 1.0, places=2)  # settles
        self.assertEqual(spring(-1), 0.0)

    def test_spring_regimes_continuous(self):
        for damping in (5.0, 2 * math.sqrt(180.0), 60.0):   # under / critical / over
            self.assertAlmostEqual(spring(5.0, 180.0, damping), 1.0, places=3)
            self.assertAlmostEqual(spring(0.0, 180.0, damping), 0.0, places=6)

    def test_track(self):
        tr = Track([(0, 0), (1, 10, "linear"), (2, 0, "linear")])
        self.assertAlmostEqual(tr(0.5), 5.0); self.assertAlmostEqual(tr(1.5), 5.0)
        self.assertEqual(tr(-3), 0); self.assertEqual(tr(9), 0)

    def test_helpers(self):
        for a, b in zip(stagger(3, 0.1, 1.0), [1.0, 1.1, 1.2]):
            self.assertAlmostEqual(a, b)
        self.assertEqual(sequence([1, 2], gap=0.5), [0.0, 1.5])


class TestScene(unittest.TestCase):
    def test_state_is_pure(self):
        s = HookScene("مرحبا بكم في المحرك", 3.0)
        self.assertEqual(s.state(1.234), s.state(1.234))

    def test_always_moving(self):
        # spec: no static shot > 400ms -> state must differ between t and t+0.4 everywhere
        s = HookScene("مرحبا بكم في المحرك", 4.0)
        for i in range(0, 36):
            t = i * 0.1
            self.assertNotEqual(s.state(t)["cam"], s.state(t + 0.4)["cam"], t)


class TestContrast(unittest.TestCase):
    def test_text_on_glass_card_AAA_worst_case(self):
        th = load_theme("tech"); c = th["colors"]
        card, text = hex_to_rgb(c["card"]), hex_to_rgb(c["text"])
        for backdrop in ("accent1", "accent2", "bg1", "bg0"):
            comp = over(card, th["card_alpha"], hex_to_rgb(c[backdrop]))
            self.assertGreaterEqual(contrast_ratio(text, comp), 7.0, backdrop)


if __name__ == "__main__":
    unittest.main()
