import importlib.util
import tempfile
import unittest
from pathlib import Path

OPTIONAL = all(importlib.util.find_spec(m) for m in ('numpy', 'skimage', 'trimesh'))
if OPTIONAL:
    import numpy as np
    import trimesh
    from sculpt_probe import build, smooth_min


@unittest.skipUnless(OPTIONAL, 'optional sculpt dependencies not installed')
class SculptProbeTest(unittest.TestCase):
    def test_union(self):
        a = np.array([-1., 0., 2.])
        b = np.array([1., 0., 3.])
        np.testing.assert_allclose(smooth_min(a, b, 0), [-1., 0., 2.])
        np.testing.assert_allclose(smooth_min(a, b, .12), [-1., -.03, 2.])

    def test_geometry_and_roundtrip(self):
        hard, smooth = build(48, 0), build(48, .12)
        self.assertGreater(smooth.volume, hard.volume)
        for mesh in (hard, smooth):
            self.assertTrue(mesh.is_watertight and mesh.is_winding_consistent)
            self.assertGreater(mesh.volume, 0)
            self.assertEqual(len(mesh.split(only_watertight=False)), 1)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'model.glb'
                mesh.export(path)
                loaded = trimesh.load(path, force='mesh', process=False)
                self.assertTrue(loaded.is_watertight and loaded.is_winding_consistent)
                self.assertAlmostEqual(mesh.volume, loaded.volume, places=5)

    def test_invalid_resolution_and_blend(self):
        for n, k in [(23, 0), (161, 0), (48, -.01), (48, .2)]:
            with self.assertRaises(ValueError):
                build(n, k)


if __name__ == '__main__':
    unittest.main()
