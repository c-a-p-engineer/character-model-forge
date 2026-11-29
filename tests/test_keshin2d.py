import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

OPTIONAL = all(importlib.util.find_spec(name) for name in ("cv2", "numpy", "PIL"))


@unittest.skipUnless(OPTIONAL, "install the optional Keshin2D image dependencies")
class Keshin2DPartsTest(unittest.TestCase):
    def test_mask_preserves_transparency_and_uses_exclusions(self):
        from PIL import Image
        from keshin2d.build import layer_from

        plate = Image.new("RGBA", (10, 10), (42, 70, 200, 255))
        plate.putpixel((2, 2), (255, 10, 45, 0))
        layer = layer_from(plate, {"include": [[[1, 1], [8, 1], [8, 8], [1, 8]]],
                                  "exclude": [[[5, 5], [7, 5], [7, 7], [5, 7]]]})
        self.assertEqual(layer.getpixel((1, 1)), (42, 70, 200, 255))
        for location in ((0, 0), (2, 2), (6, 6)):
            self.assertEqual(layer.getpixel(location)[3], 0)

    def test_mouth_keys_share_sampling_and_have_exact_closed_state(self):
        from keshin2d.build import mouth_shape

        rest, _, _ = mouth_shape(100, 100, 25, 0, 0, "#21151d")
        opened, tex, _ = mouth_shape(100, 100, 25, 44, 0, "#21151d")
        self.assertFalse(rest["open"])
        self.assertTrue(opened["open"])
        self.assertEqual(rest["U"], rest["Lo"])
        self.assertEqual(len(opened["U"]), 65)
        self.assertEqual(opened["U"][0], opened["Lo"][0])
        self.assertGreater(opened["Lo"][32], opened["U"][32])
        self.assertIsNotNone(tex.getchannel("A").getbbox())
