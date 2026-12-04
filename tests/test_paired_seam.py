"""Boundary matching for separately UV-mapped head and body surfaces."""
import sys
import unittest
from pathlib import Path
from importlib.util import find_spec

if find_spec("numpy") is None:
    raise unittest.SkipTest("Optional numpy dependency for paired_seam")

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from paired_seam import align_cycle, boundary_cycles


class PairedSeamTest(unittest.TestCase):
    def test_uv_split_vertex_is_one_boundary_point(self):
        points = np.array([[0, 0, 0], [2, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 0]], dtype=float)
        vertices, inverse, rings = boundary_cycles(points, [[0, 1, 2], [4, 2, 3]])
        self.assertEqual(inverse[0], inverse[4])
        self.assertEqual([len(ring) for ring in rings], [4])
        ring = vertices[rings[0]]
        for offset in range(4):
            fixed = np.roll(ring[::-1], offset, axis=0) + [0, 0, .01]
            np.testing.assert_allclose(align_cycle(ring, fixed), ring + [0, 0, .01])

    def test_unequal_tessellation_is_rejected(self):
        with self.assertRaises(ValueError):
            align_cycle(np.zeros((4, 3)), np.zeros((5, 3)))

    def test_branched_boundary_is_not_a_cycle(self):
        points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]], dtype=float)
        _, _, rings = boundary_cycles(points, [[0, 1, 2], [0, 3, 4]])
        self.assertEqual(rings, [])


if __name__ == "__main__":
    unittest.main()
