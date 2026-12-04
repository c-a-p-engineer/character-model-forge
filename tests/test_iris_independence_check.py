import sys
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from iris_independence_check import measure

RED={"hue_degrees":[345,15],"min_saturation":.7,"min_value":.35}


class IrisIndependenceTest(unittest.TestCase):
    def test_independent_motion_and_detection_of_baked_pigment(self):
        frames=[Image.new("RGBA",(12,8), "white") for _ in range(4)]
        for im,x in zip(frames,(4,2,8,4)):
            im.putpixel((x,3),(180,20,40,255))
        got=measure(frames,[(0,0,10,7)],RED)[0]
        self.assertEqual(got["screen_right_minus_left_px"],6)
        self.assertEqual(got["hidden"]["pixels"],1)

    def test_no_hidden_pigment_and_null_when_iris_is_occluded(self):
        neutral,left,right,hidden=[Image.new("RGBA",(10,8)) for _ in range(4)]
        for im,x in [(neutral,4),(right,6)]:
            im.putpixel((x,3),(180,20,40,255))
        got=measure((neutral,left,right,hidden),[(0,0,10,7)],RED)[0]
        self.assertIsNone(got["screen_right_minus_left_px"])
        self.assertEqual(got["hidden"]["pixels"],0)

    def test_rejects_wrong_viewport_or_missing_eye_box(self):
        im=Image.new("RGBA",(10,8))
        with self.assertRaises(ValueError):
            measure([im]*4,[],RED)
        with self.assertRaises(ValueError):
            measure([im]*3+[Image.new("RGBA",(10,9))],[(0,0,2,2)],RED)
