import unittest
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from ortho_silhouette_compare import compare,foreground

def rect(box):
    im=Image.new('L',(100,100))
    ImageDraw.Draw(im).rectangle(box,fill=255)
    return im

class TestOrthographicComparison(unittest.TestCase):
    def test_identical(self):
        a=rect((20,10,40,79))
        r=compare(a,a,True)
        self.assertEqual((r['raw_iou'],r['height_normalized_iou']),(1,1))
    def test_translation_is_not_mislabeled_shape_error(self):
        a,b=rect((20,10,39,79)),rect((32,17,51,86))
        r=compare(a,b,True)
        self.assertLess(r['raw_iou'],1)
        self.assertEqual(r['height_normalized_iou'],1)
    def test_width_error_left_visible_after_normalization(self):
        a,b=rect((20,10,39,79)),rect((10,10,49,79))
        r=compare(a,b,True)
        self.assertEqual(r['height_normalized_iou'],0.5)
        self.assertEqual(r['width_ratio_after_height_normalization'],2)
    def test_invalid_rgb_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'rgb.png'
            Image.new('RGB',(10,10)).save(p)
            with self.assertRaises(ValueError):
                foreground(p)
    def test_viewports_must_match(self):
        with self.assertRaises(ValueError):
            compare(rect((0,0,8,8)),Image.new('L',(201,200)))
if __name__=='__main__':
    unittest.main()
