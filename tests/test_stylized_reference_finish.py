import unittest

from PIL import Image, ImageDraw

from stylized_reference_finish import fit_shirt_rows


class ReferenceFinishTests(unittest.TestCase):
    def test_bounds_width_changes_and_ignores_separate_white_parts(self):
        image = Image.new("RGBA", (100, 100))
        draw = ImageDraw.Draw(image)
        draw.rectangle((29, 25, 71, 83), fill=(249, 246, 252, 255))
        draw.rectangle((7, 42, 16, 79), fill=(249, 246, 252, 255))
        controls = [(50, 20, 0, 12, 10), (50, 53, 0, 19, 10), (50, 88, 0, 20, 12)]
        fitted, evidence = fit_shirt_rows(controls,image,(100,100))
        self.assertEqual(fitted[0], controls[0])
        self.assertEqual(fitted[-1], controls[-1])
        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0]["observed_half_width"], 21.)
        self.assertLess(fitted[1][3], 19*1.14)
        self.assertGreater(fitted[1][3], 19)

    def test_lacks_supported_fabric_when_only_fringe_or_skin_matches(self):
        image = Image.new("RGBA", (100, 100), (252, 248, 252, 130))
        ImageDraw.Draw(image).rectangle((10, 40, 90, 80), fill=(255, 210, 180, 255))
        controls = [(50, 20, 0, 12, 10), (50, 53, 0, 19, 10), (50, 88, 0, 20, 12)]
        self.assertEqual(fit_shirt_rows(controls,image,(100,100)),(controls,[]))
