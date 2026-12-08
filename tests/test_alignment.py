import unittest
from engine.align import align_line

class AlignmentTests(unittest.TestCase):
    def test_matching_word_timestamps_are_preserved(self):
        rows, matched = align_line("hello world", 0.0, 2.0, [
            ("hello", 0.1, 0.45), ("world", 0.9, 1.5)
        ])
        self.assertEqual(matched, 2)
        self.assertEqual(rows, [[0.1, 0.45], [0.9, 1.5]])

    def test_unmatched_words_are_interpolated_inside_line(self):
        rows, matched = align_line("hello bright world", 1.0, 3.0, [
            ("hello", 1.1, 1.4), ("world", 2.3, 2.8)
        ])
        self.assertEqual(matched, 2)
        self.assertEqual(len(rows), 3)
        self.assertLessEqual(rows[0][0], rows[1][0])
        self.assertLessEqual(rows[1][1], rows[2][1])
        self.assertGreaterEqual(rows[0][0], 1.0)
        self.assertLessEqual(rows[-1][1], 3.0)

    def test_asr_word_outside_line_is_clipped_and_interpolated(self):
        rows, matched = align_line("hello world", 0.0, 1.0, [
            ("hello", 0.1, 0.4), ("world", 1.02, 1.1)
        ])
        self.assertEqual(matched, 1)
        self.assertEqual(len(rows), 2)
        self.assertLess(rows[1][0], rows[1][1])
        self.assertLessEqual(rows[1][1], 1.0)

    def test_long_asr_word_leaves_time_for_unmatched_script_words(self):
        rows, matched = align_line("one two three four", 0.0, 1.0, [
            ("one", 0.1, 1.2)
        ])
        self.assertEqual(matched, 1)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(0 <= x[0] < x[1] <= 1.0 for x in rows))
        self.assertTrue(all(rows[i][1] <= rows[i+1][0] + .001 for i in range(3)))

    def test_no_asr_words_falls_back_to_estimated_intervals(self):
        rows, matched = align_line("hello world", 2.0, 4.0, [])
        self.assertEqual(matched, 0)
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows[0][0], 2.0)
        self.assertAlmostEqual(rows[-1][1], 4.0)

if __name__ == "__main__":
    unittest.main()
