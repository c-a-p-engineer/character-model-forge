import unittest
from motion_clearance import compare_gaps


class MotionClearanceTest(unittest.TestCase):
    def test_detects_change_even_when_total_counts_match(self):
        x=compare_gaps([[-.002,.004]], [[.003,-.001]], tolerance=.0005)
        self.assertEqual(x['penetrations'], [1,1])
        self.assertEqual(x['new_penetrations'], [(0,1)])
        self.assertEqual(x['paired'], 2)

    def test_missing_is_not_safe(self):
        x=compare_gaps([[.003,None]], [[None,.002]])
        self.assertEqual(x['paired'], 0)
        self.assertEqual(x['misses'], [1,1])
        self.assertEqual(x['new_misses'], [(0,0)])

    def test_rejects_nonnumeric_and_unmatched_capture(self):
        for a,b in [([[.1]], [[float('nan')]]), ([[.1],[0.,.2]], [[.2],[0.]]), ([[False]], [[0.]])]:
            with self.assertRaises(ValueError):
                compare_gaps(a,b)
