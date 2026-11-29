import unittest

import numpy as np
from PIL import Image

from neural_hair_fit import falloff_fit
from neural_part_inputs import extract


def rectangle(left, top, right, bottom):
    return [[left, top], [right, top], [right, bottom], [left, bottom]]


class NeuralPartsTests(unittest.TestCase):
    def test_rectangle_and_semantic_mask_share_frame(self):
        image = Image.new("RGBA", (25, 25), (200, 100, 40, 230))
        image.putpixel((5, 5), (10, 20, 30, 120))
        spec = {"include": [rectangle(5, 5, 19, 19)],
                "exclude": [rectangle(8, 8, 13, 13)]}
        part, crop, frame, bounds = extract(image, spec)
        self.assertEqual(part.size, crop.size)
        self.assertEqual(frame, (3, 3, 22, 22))
        self.assertEqual(bounds, (5, 5, 20, 20))
        self.assertEqual(part.getpixel((7, 7))[3], 0)
        self.assertEqual(crop.getpixel((7, 7)), (200, 100, 40, 230))
        self.assertEqual(image.getpixel((10, 10)), crop.getpixel((7, 7)))
        self.assertEqual(part.getpixel((2, 2))[3], 120)

    def test_depth_falloff_keeps_front_anchor_and_updates_normals(self):
        points = np.array([[0.2, 0.4, -0.3], [0.2, 0.4, -0.15], [0.2, 0.4, 0.1]])
        normals = np.tile([2**-.5, 0, 2**-.5], (3, 1))
        xy = points[:, :2].copy()
        falloff_fit(points, normals, anchor=0, displacement=-0.02)
        np.testing.assert_allclose(points[:, 2], [-0.32, -0.16, 0.1])
        np.testing.assert_equal(points[:, :2], xy)
        np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1)
        self.assertLess(normals[1, 2], normals[0, 2])

    def test_depth_falloff_rejects_foldovers(self):
        points = np.array([[0., 0., -0.2], [0., 0., 0.1]])
        with self.assertRaises(ValueError):
            falloff_fit(points, np.ones_like(points), anchor=0, displacement=0.15)
