import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from registered_surface import surface_points


class RegisteredSurfaceTest(unittest.TestCase):
    def setUp(self):
        self.uv = np.array([[0, 0], [1, 0], [0, 1], [1, 1]])
        self.xyz = np.column_stack([self.uv, [0, 0, 0, 1]])
        self.triangles = [[0, 1, 2], [3, 2, 1], [0, 0, 1]]

    def test_follows_actual_diagonal_and_shared_edge(self):
        actual = surface_points(self.xyz, self.uv, self.triangles, [[.2, .4], [.9, .9], [.5, .5]])
        np.testing.assert_allclose(actual, [[.2, .4, 0], [.9, .9, .8], [.5, .5, 0]])

    def test_missing_chart_is_reported(self):
        with self.assertRaisesRegex(ValueError, 'outside'):
            surface_points(self.xyz, self.uv, self.triangles, [[1.1, .3]])

    def test_stacked_uvs_with_different_positions_are_ambiguous(self):
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            surface_points(np.vstack([self.xyz, self.xyz + [0, 0, 1]]),
                           np.tile(self.uv, (2, 1)), [[0, 1, 2], [4, 5, 6]], [[.2, .2]])
