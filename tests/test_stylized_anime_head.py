import math
import unittest

from stylized_anime_head import cap_hem, face_relief, layered_lens


class AnimeHeadTests(unittest.TestCase):
    def test_profile_relief_stays_on_front_and_within_a_small_depth(self):
        for x in range(150,283,5):
            for y in range(170,227,2):
                self.assertEqual(face_relief(x,y,216,-1),0.)
                self.assertLess(abs(face_relief(x,y,216,1)),5.)
        self.assertGreater(face_relief(216,188,216,1),face_relief(231,188,216,1))

    def test_hem_preserves_crown_and_returns_under_the_front(self):
        for i in range(48):
            angle = 2*math.pi*i/48
            self.assertEqual(cap_hem(135,angle),(0.,0.))
        inset,rise = cap_hem(222,math.pi/2)
        self.assertLess(inset,0)
        self.assertLess(rise,0)
        rear = [cap_hem(219,math.pi*(1+i/80))[1] for i in range(80)]
        self.assertLess(min(rear),-2)
        self.assertGreater(max(rear),2)

    def test_lenticular_section_keeps_width_with_shallow_underside(self):
        self.assertEqual(layered_lens(0,10,3),(10,0))
        self.assertAlmostEqual(layered_lens(math.pi/2,10,3)[1],3.)
        self.assertAlmostEqual(layered_lens(3*math.pi/2,10,3)[1],-1.32)
