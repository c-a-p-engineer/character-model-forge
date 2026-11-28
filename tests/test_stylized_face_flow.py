from math import pi
import unittest

from stylized_face_flow import orbital_depth, orbital_guides, orbital_rows, rear_hair_offset


class OrbitalFlowTests(unittest.TestCase):
    def setUp(self):
        self.eyes = orbital_guides([[(140, 151), (182, 151), (182, 177), (140, 177)]])

    def test_recess_preserves_hidden_and_remote_head_surfaces(self):
        x, y, _, _ = self.eyes[0]
        self.assertLess(orbital_depth(x, y, 1., self.eyes), -2.)
        self.assertEqual(orbital_depth(x, y, -1., self.eyes), 0.)
        self.assertEqual(orbital_depth(x, y+80, 1., self.eyes), 0.)
        self.assertLess(orbital_depth(x, y, .55, self.eyes), 0.)

    def test_local_loops_keep_their_original_outer_limits(self):
        levels, angles = orbital_rows([(216,75,0,25,23),(216,165,8,65,57),(216,227,5,7,10)],
                                      40,self.eyes)
        self.assertEqual((levels[0],levels[-1]),(75,227))
        self.assertIn(164,levels)
        self.assertTrue(all(0.<=t<2*pi for t in angles))
        self.assertGreater(len(angles),40)

    def test_rear_grooves_fade_at_the_front_and_crown(self):
        self.assertEqual(rear_hair_offset(145,pi/2),(0.,0.))
        self.assertEqual(rear_hair_offset(145,2*pi),(0.,0.))
        self.assertEqual(rear_hair_offset(55,1.5*pi),(0.,0.))
        samples=[rear_hair_offset(168,pi*i/100)[0] for i in range(100,200)]
        self.assertLess(min(samples),-2.)
        self.assertLessEqual(max(samples),0.)
