import sys
import unittest
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from region_visibility import report


class VisibilityTest(unittest.TestCase):
    def test_counts_only_tagged_pixels_inside_the_crop(self):
        a = Image.new("RGB", (3, 4), "black")
        b = a.copy()
        a.putpixel((1, 1), (255, 0, 255))
        b.putpixel((1, 1), (255, 0, 255))
        b.putpixel((1, 2), (220, 11, 240))
        b.putpixel((1, 3), (255, 0, 255))
        b.putpixel((2, 1), (210, 88, 223))
        self.assertEqual(report(a, b, (0, 0, 3, 3)),
                         dict(baseline_px=1, candidate_px=2,
                              delta_px=1, relative_delta=1))

    def test_undefined_percentage_on_zero_baseline(self):
        a = Image.new("RGB", (2, 2), "black")
        b = Image.new("RGB", (2, 2), "magenta")
        self.assertEqual(report(a, b)["delta_px"], 4)
        self.assertIsNone(report(a, b)["relative_delta"])

    def test_rejects_mismatched_frames_and_outside_crop(self):
        a = Image.new("RGB", (2, 2))
        with self.assertRaises(ValueError):
            report(a, Image.new("RGB", (2, 3)))
        with self.assertRaises(ValueError):
            report(a, a, (0, 0, 3, 2))
