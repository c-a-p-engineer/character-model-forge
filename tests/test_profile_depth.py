from unittest import TestCase,main
from profile_depth import localized_depth as f
class TestDepth(TestCase):
    def test_front_back_anchor(self):
        self.assertEqual(f(1,-4,12,0,10),-4)
        self.assertEqual(f(-1,-4,12,0,10),12)
    def test_lateral_stability(self):
        self.assertEqual(f(0,-4,12,0,10),5)
        self.assertAlmostEqual(f(.5,-4,10,0,10)-f(.5,0,10,0,10),-4*.5**8)
    def test_no_correction_means_original_ellipse(self):
        for c in [-1,-.7,0,.3,1]:self.assertAlmostEqual(f(c,-2,8,-2,8),3-5*c)
    def test_reject_invalid(self):
        for args in [(1.2,0,1,0,1),(0,2,1,0,1),(0,0,1,2,1),(0,0,1,0,1,.5,2)]:
            with self.assertRaises(ValueError):f(*args)
if __name__=='__main__':main()
