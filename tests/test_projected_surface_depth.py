import importlib.util
import unittest

if importlib.util.find_spec("numpy") is None:
    raise unittest.SkipTest("Optional NumPy dependency for projected surface depth")

from projected_surface_depth import ProjectedSurfaceDepth


class ProjectedSurfaceDepthTest(unittest.TestCase):
    def test_interpolates_the_tessellated_plane(self):
        probe = ProjectedSurfaceDepth([[(0, 0, 0), (1, 0, 2), (0, 1, 4)]])
        self.assertAlmostEqual(probe.front(.25, .5), 2.5)
        self.assertIsNone(probe.front(.75, .75))

    def test_frontmost_and_any_winding(self):
        back = [(0, 0, 9), (0, 1, 9), (1, 0, 9)]
        front = [(0, 0, 3), (1, 0, 4), (0, 1, 5)]
        probe = ProjectedSurfaceDepth([back, front])
        self.assertAlmostEqual(probe.front(.5, .5), 4.5)

    def test_edge_on_triangles_do_not_override_hit(self):
        edge = [(0, 0, 0), (0, 0, 1), (1, 1, 0)]
        probe = ProjectedSurfaceDepth([edge, [(0, 0, 2), (0, 1, 2), (1, 0, 2)]])
        self.assertEqual(probe.front(0, 0), 2)
        with self.assertRaisesRegex(ValueError, "nondegenerate"):
            ProjectedSurfaceDepth([edge])

    def test_shared_diagonal_stably_hits_tessellated_fold(self):
        a, b, c, d = (0, 0, 7), (1, 0, 1), (0, 1, 3), (1, 1, 6)
        probe = ProjectedSurfaceDepth([[a, b, c], [b, d, c]])
        self.assertAlmostEqual(probe.front(.5, .5), 2)
