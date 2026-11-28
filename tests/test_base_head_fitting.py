import math
import unittest

from base_head_fitting import HeadFit


class HeadFitTest(unittest.TestCase):
    def test_ordered_landmarks_and_depth_prior(self):
        fit = HeadFit((-1, -0.5, 1), (1, 0.5, 5), (-2, -1, 2), (2, 3, 6), (2, 3), (2.5, 4.8))
        self.assertEqual(fit((0, 0, 2)), (0, 0, 2.5))
        self.assertEqual(fit((1, 0.5, 3)), (2, 1, 4.8))
        self.assertEqual(fit((-1, -0.5, 5)), (-2, -1, 6))
        self.assertLess(fit((0, 0, 0.8))[2], 2)
        self.assertGreater(fit((0, 0, 5.2))[2], 6)

    def test_tightly_spaced_landmarks_do_not_fold(self):
        fit = HeadFit((-1, -1, 0), (1, 1, 1), (-1, -1, 0), (1, 1, 1),
                      (0.15, 0.17, 0.8), (0.1, 0.78, 0.81))
        heights = [fit((0, 0, i / 1000))[2] for i in range(1001)]
        self.assertTrue(all(a < b for a, b in zip(heights, heights[1:])))

    def test_rejects_ambiguous_registration(self):
        bounds = ((-1, -1, 0), (1, 1, 1), (-1, -1, 0), (1, 1, 1))
        for source, target in [((0.4,), ()), ((0.4, 0.4), (0.2, 0.6)), ((0.4,), (math.nan,)),
                               ((0.4,), (1,))]:
            with self.subTest(source=source, target=target), self.assertRaises(ValueError):
                HeadFit(*bounds, source, target)


if __name__ == "__main__":
    unittest.main()
