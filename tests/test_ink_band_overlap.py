import importlib.util
import unittest

if importlib.util.find_spec("numpy") is None:
    raise unittest.SkipTest("Optional NumPy dependency for ink bands")

import numpy as np
from ink_band_overlap import overlapping_band_columns


class InkBandOverlapTest(unittest.TestCase):
    def test_detects_two_bands(self):
        a = np.zeros((18, 7), dtype=bool)
        a[2:5, :] = True
        a[10:13, 2:6] = True
        self.assertEqual(overlapping_band_columns(a), [2, 3, 4, 5])

    def test_ignores_tiny_runs_and_bands_too_far(self):
        a = np.zeros((48, 7), dtype=bool)
        a[1:4, :] = True
        a[10, :] = True
        a[41:45, :] = True
        self.assertEqual(overlapping_band_columns(a), [])

    def test_threshold_and_margin(self):
        a = np.zeros((10, 7), dtype=bool)
        a[:2, :] = True
        a[4:6, :] = True
        self.assertEqual(overlapping_band_columns(a, min_gap=2, margin=2), [2, 3, 4])
        with self.assertRaises(ValueError):
            overlapping_band_columns(a, min_gap=4, max_gap=1)
