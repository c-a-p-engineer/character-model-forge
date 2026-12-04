import sys
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from blink_angle_check import examine

RED = {"hue_degrees": [345, 15], "min_saturation": .7, "min_value": .4}


class BlinkAngleTest(unittest.TestCase):
    def test_counts_detached_visible_fragments_without_counting_transparent_rgb(self):
        opened = Image.new("RGBA", (5, 5), (224, 196, 180, 255))
        closed = opened.copy()
        for x in range(4):
            opened.putpixel((x, 1), (210, 10, 20, 255))
        for x in (0, 2):
            closed.putpixel((x, 1), (210, 10, 20, 255))
        closed.putpixel((4, 1), (210, 10, 20, 0))
        got = examine(opened, opened, closed, [(0, 0, 5, 2)], RED)
        self.assertTrue(got["open_rgba_identical"])
        self.assertEqual(got["eyes"][0]["closed_residual_px"], 2)
        self.assertEqual(got["eyes"][0]["residual_fraction"], .5)

    def test_no_visible_iris_is_not_evidence_of_full_closure(self):
        b = Image.new("RGBA", (3, 3))
        c = b.copy()
        c.putpixel((0, 0), (0, 200, 0, 255))
        got = examine(b, c, b, [(0, 0, 1, 1)], RED)
        self.assertFalse(got["open_rgba_identical"])
        self.assertIsNone(got["eyes"][0]["residual_fraction"])

    def test_rejects_cropped_or_mismatched_inputs(self):
        im = Image.new("RGBA", (2, 2))
        with self.assertRaises(ValueError):
            examine(im, im, im, [(-1, 0, 1, 1)], RED)
        with self.assertRaises(ValueError):
            examine(im, im, Image.new("RGBA", (3, 2)), [(0, 0, 1, 1)], RED)
