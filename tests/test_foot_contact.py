import math
import unittest

from scripts.foot_contact import measure_contact


class FootContactTest(unittest.TestCase):
    def test_planted_sole_with_signed_ground_velocity_and_wrap(self):
        for onset in (0.0, 0.5, 0.91):
            with self.subTest(onset=onset):
                samples = []
                for k in range(64):
                    phase = k / 64
                    delta = (phase - onset) % 1
                    y = 0.2 if delta < 0.025 or delta > 0.575 else 0.001
                    samples.append((phase * 0.8, y, 0.24 - 1.3 * 0.8 * delta))
                result = measure_contact(
                    samples, period=0.8, onset=onset, stance=0.6, ground_vz=-1.3
                )
                self.assertAlmostEqual(result["fore_aft_spread_m"], 0)
                self.assertAlmostEqual(result["sole_min_y_m"], 0.001)
                self.assertAlmostEqual(result["sole_max_y_m"], 0.001)

    def test_stationary_ground_keeps_actual_slide(self):
        result = measure_contact(
            [(0.2, 0.002, 0.09), (0.3, 0.004, 0.11)], period=1, onset=0, stance=0.5
        )
        self.assertAlmostEqual(result["fore_aft_spread_m"], 0.02)
        self.assertAlmostEqual(result["sole_max_y_m"], 0.004)

    def test_rejects_bad_or_insufficient_samples(self):
        for samples in ([(0.2, math.nan, 0)], [(0.2, 0, 0)] * 2, [(0.2, 0, 0)]):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                measure_contact(samples, period=1, onset=0, stance=0.5)


if __name__ == "__main__":
    unittest.main()
