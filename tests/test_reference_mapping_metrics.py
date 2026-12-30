import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
try:
    import numpy as np
    from PIL import Image
    import reference_mapping_metrics as m
except ModuleNotFoundError as exc:
    DEPENDENCY_ERROR = str(exc)
else:
    DEPENDENCY_ERROR = None


@unittest.skipIf(DEPENDENCY_ERROR is not None, "Optional mapping dependencies unavailable: " + str(DEPENDENCY_ERROR))
class ReferenceMetricsTest(unittest.TestCase):
    def setUp(self):
        self.a = np.zeros((24, 24), dtype=bool)
        self.a[5:15, 5:15] = True
        self.rgb = np.full((24, 24, 3), (140, 90, 30), dtype=np.uint8)

    def test_same(self):
        q = m.compare((self.rgb, self.a), (self.rgb, self.a))["geometry"]
        self.assertEqual(q["mask_iou"], 1)
        self.assertEqual(q["overlap_deltaE76_mean"], 0)
        self.assertEqual(q["boundary_distance"]["symmetric_p95_px"], 0)

    def test_color_only(self):
        q = m.compare((self.rgb, self.a), (255-self.rgb, self.a))["geometry"]
        self.assertEqual(q["mask_iou"], 1)
        self.assertGreater(q["overlap_deltaE76_mean"], 10)

    def test_shape_only(self):
        b=np.roll(self.a, 3, axis=1)
        q = m.compare((self.rgb, self.a), (self.rgb, b))["geometry"]
        self.assertAlmostEqual(q["mask_iou"], 70/130)
        self.assertAlmostEqual(q["reference_overlap_fraction"], .7)
        self.assertEqual(q["overlap_deltaE76_mean"], 0)
        self.assertGreater(q["boundary_distance"]["symmetric_mean_px"], 0)

    def test_empty_overlap(self):
        q = m.compare((self.rgb, self.a), (self.rgb, np.roll(self.a,12,0)))["geometry"]
        self.assertEqual(q["mask_iou"], 0)
        self.assertIsNone(q["overlap_deltaE76_mean"])

    def test_semantic_and_landmarks(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            b = np.roll(self.a, 3, axis=1)
            for name, mask in [("a.png", self.a), ("b.png", b)]:
                Image.fromarray(mask.astype("uint8")*255).save(d/name)
            cfg={"regions":[{"name":"roi","box_xyxy":[5,5,15,15]},
                            {"name":"part","reference_mask":"a.png","candidate_mask":"b.png"}],
                 "landmarks":{"anchor":{"reference":[1,1],"candidate":[4,5]}}}
            q=m.compare((self.rgb,self.a),(self.rgb,b),cfg,d)
            self.assertEqual(q["regions"]["roi"]["kind"],"foreground_roi_not_part_mask")
            self.assertEqual(q["regions"]["part"]["kind"],"explicit_part_mask")
            self.assertEqual(q["landmarks"]["anchor"]["distance_px"],5)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            m.compare((self.rgb,self.a),(self.rgb[:10],self.a[:10]))
        with self.assertRaises(ValueError):
            m.compare((self.rgb,self.a),(self.rgb,self.a),{"regions":[{"name":"bad","box_xyxy":[0,0,25,25]}]})
        with self.assertRaises(ValueError):
            m.compare((self.rgb,self.a),(self.rgb,self.a),{"regions":[{"name":"bad","reference_mask":"missing.png"}]})
        with self.assertRaises(ValueError):
            m.compare((self.rgb,self.a),(self.rgb,self.a),{"landmarks":{"bad":{"reference":[0,0],"candidate":[float("nan"),1]}}})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            Image.fromarray(self.rgb).save(d/"reference.png")
            Image.fromarray(self.a.astype("uint8")*255).save(d/"mask.png")
            Image.fromarray(np.dstack([self.rgb,self.a.astype("uint8")*255])).save(d/"candidate.png")
            cmd=[sys.executable, str(Path(m.__file__)), str(d/"reference.png"),str(d/"candidate.png")]
            fail=subprocess.run(cmd,capture_output=True)
            self.assertNotEqual(fail.returncode,0)
            good=subprocess.run(cmd+["--reference-mask",str(d/"mask.png")],capture_output=True,check=True)
            self.assertEqual(json.loads(good.stdout)["geometry"]["mask_iou"],1)

if __name__=="__main__":
    unittest.main()
