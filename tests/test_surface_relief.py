import math
import unittest
from surface_relief import relief_band, blend_relief


class SurfaceReliefTest(unittest.TestCase):
    def test_uniform_base_and_shoulder_slope(self):
        for edge, side in [(-.1, -1), (.16, 1)]:
            self.assertEqual(relief_band(edge, .1, .16, .005), 0)
            eps = 1.e-7
            slope = relief_band(edge-side*eps, .1, .16, .005)/eps
            self.assertLess(slope, .00001)

    def test_overlapping_bands_are_not_additive(self):
        heights = [.004, .004, .001]
        out = blend_relief(heights)
        self.assertGreaterEqual(out, max(heights))
        self.assertLess(out, sum(heights))
        self.assertAlmostEqual(out, .004 * (2 + .25**5)**.2, places=7)
        self.assertEqual(blend_relief([]), 0)
        self.assertEqual(blend_relief([0., 0.]), 0)
        self.assertAlmostEqual(blend_relief([8e-300, 2e-300]), 8.001562e-300, delta=1e-305)

    def test_periodic_asymmetric_sweep(self):
        a = math.pi - .03
        def weight(u, t):
            offset = (u - a + .11*t + math.pi) % math.tau - math.pi
            return relief_band(offset, .12, .077, max(0., t-.20)**2*.03, 1.8)
        self.assertAlmostEqual(weight(-math.pi, .55), weight(math.pi, .55))
        self.assertEqual(weight(a, 0), 0)
        self.assertGreater(weight(a-.085, .55), weight(a+.085, .55))

    def test_invalid_inputs(self):
        for bad in [float('nan'), float('inf'), -.1]:
            with self.assertRaises(ValueError):
                blend_relief([.2, bad])
        with self.assertRaises(ValueError):
            relief_band(0, 1, 0, 1)
        with self.assertRaises(ValueError):
            relief_band(0, 1, 1, 1, 1)

if __name__ == "__main__":
    unittest.main()
