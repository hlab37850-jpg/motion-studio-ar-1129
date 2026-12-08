import unittest
from engine.timeline import word_intervals, resolve_cue

class TimelineTests(unittest.TestCase):
    def test_word_intervals_cover_line(self):
        rows = word_intervals(["hello world"], [[1.0, 3.0]])
        self.assertEqual(len(rows[0]), 2)
        self.assertAlmostEqual(rows[0][0][0], 1.0)
        self.assertAlmostEqual(rows[0][-1][1], 3.0)

    def test_explicit_word_intervals_override_estimate(self):
        rows = word_intervals(["hello world"], [[1.0, 3.0]], [[[1.0, 1.4], [1.8, 3.0]]])
        self.assertEqual(rows[0], [[1.0, 1.4], [1.8, 3.0]])

    def test_explicit_intervals_are_checked(self):
        with self.assertRaises(ValueError):
            word_intervals(["hello world"], [[1.0, 3.0]], [[[1.0, 2.0]]])
        with self.assertRaises(ValueError):
            word_intervals(["hello world"], [[1.0, 3.0]], [[[1.0, 2.5], [2.2, 3.0]]])
        with self.assertRaises(ValueError):
            word_intervals(["hello world"], [[1.0, 3.0]], [[[1.0, None], [2.2, 3.0]]])

    def test_line_cues_and_offsets(self):
        lines = ["first line", "second line"]
        segs = [[0.4, 1.8], [2.2, 4.0]]
        self.assertEqual(resolve_cue("L2", lines, segs), 2.2)
        self.assertEqual(resolve_cue("L2e-0.2", lines, segs), 3.8)

    def test_word_cue_uses_manual_alignment(self):
        lines = ["hello world"]
        segs = [[0.0, 2.0]]
        explicit = [[[0.0, .3], [.9, 2.0]]]
        self.assertAlmostEqual(resolve_cue("W1.1", lines, segs, explicit), .9, places=3)
        self.assertAlmostEqual(resolve_cue("W1.1e", lines, segs, explicit), 2.0, places=3)

    def test_word_timing_sidecar_loads_reviewed_intervals(self):
        import json, tempfile
        from pathlib import Path
        from engine.timeline import load_word_timing
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "word_timing.json").write_text(json.dumps({
                "method": "manual-reviewed", "confidence": "high",
                "lines": [[[0.0, 0.3], [0.8, 1.0]]]
            }), encoding="utf-8")
            result = load_word_timing(tmp, ["hello world"], [[0.0, 1.0]])
            self.assertEqual(result["method"], "manual-reviewed")
            self.assertEqual(result["lines"], [[[0.0, 0.3], [0.8, 1.0]]])

    def test_invalid_cues(self):
        with self.assertRaises(ValueError): resolve_cue("W1.9", ["hello"], [[0, 1]])
        with self.assertRaises(ValueError): resolve_cue("L2", ["hello"], [[0, 1]])

if __name__ == "__main__":
    unittest.main()
