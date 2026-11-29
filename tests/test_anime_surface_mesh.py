import math
import unittest

from anime_surface_mesh import leaf_offsets, rear_panels


class AnimeSurfaceMeshTests(unittest.TestCase):
    def test_leaf_profile_has_edges_and_shallow_underside(self):
        for extruded in (False, True):
            with self.subTest(extruded=extruded):
                points = leaf_offsets(12, 8, extruded)
                self.assertEqual(len(set(points)), 8)
                self.assertEqual(points[0], (-12, 0))
                self.assertEqual(points[4], (12, 0))
                depth = [v for _, v in points]
                self.assertLess(max(depth) - min(depth), 6)
                self.assertLess(0, max(depth))
                self.assertLess(min(depth), 0)

    def test_panels_narrow_and_stay_on_the_rear(self):
        profile = [(0, y, -8, 30, 25) for y in range(20, 50, 5)]
        bands = rear_panels(profile, 3, [(-3, .02), (1, 0), (5, -.02)])
        self.assertEqual(len(bands), 3)
        for band in bands:
            self.assertEqual([len(row) for row in band], [8] * 6)
            self.assertLess(math.dist(band[-1][0], band[-1][4]), math.dist(band[2][0], band[2][4]) / 10)
            self.assertTrue(all(z < 0 for row in band for _, _, z in row))
        self.assertEqual([band[-1][0][1] for band in bands], [42, 46, 50])

    def test_invalid_station_count(self):
        with self.assertRaises(ValueError):
            rear_panels([], 3, [(0, 0)] * 3)
