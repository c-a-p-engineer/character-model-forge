import unittest

from PIL import Image, ImageDraw

from paper_joints import limb_mesh


class ContinuousLimbTests(unittest.TestCase):
    def test_dense_hinge_loops_and_normalized_skin_at_different_scales(self):
        for factor in (1, 2, 3):
            with self.subTest(scale=factor):
                image = Image.new("RGBA", (130 * factor, 30 * factor))
                ImageDraw.Draw(image).rectangle((4 * factor, 9 * factor, 126 * factor, 21 * factor),
                                                fill=(180, 140, 125, 255))
                pivots = [(x * factor, 15 * factor) for x in (12, 62, 104)]
                points, uvs, faces, weights = limb_mesh(image, (0, 0), pivots, ("a", "b", "c"))
                self.assertEqual(len(points), len(uvs))
                centers = [point[0] / factor for point in points[2::5]]
                self.assertGreaterEqual(sum(abs(x - 62) < 13 for x in centers), 5)
                self.assertLess(sum(12 < x < 39 for x in centers), 4)
                self.assertTrue(all(abs(sum(weight for _, weight in row) - 1) < 1e-10
                                    for row in weights))
                self.assertTrue(all(weight >= 0 for row in weights for _, weight in row))
                self.assertTrue(set(faces[0]) & set(faces[4]))
