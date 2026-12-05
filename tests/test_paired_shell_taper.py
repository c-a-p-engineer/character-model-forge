from math import dist
import unittest

from paired_shell_taper import taper_inner


class TaperTest(unittest.TestCase):
    def test_amount_preserves_paired_direction(self):
        self.assertEqual(taper_inner((4,1,2), (0,3,2), .75, .1), (3,1.5,2))
        self.assertEqual(taper_inner((4,1,2), (0,3,2), 0, .1), (0,3,2))

    def test_minimum_prevents_coincidence(self):
        self.assertAlmostEqual(dist(taper_inner((0,0,0),(0,4,0),1,1.25), (0,0,0)), 1.25)
        with self.assertRaises(ValueError):
            taper_inner((0,0,0),(0,1,0),.5,1.25)

    def test_same_affine_deformation_retains_linear_pair_ratio(self):
        a,b=(.3,.5,.1),(.5,.6,.4)
        # A shared affine map (as induced by equal linear skin weights).
        def deform(p):
            return (p[0]+.27*p[1]+2, .31*p[0]+.93*p[1]-1, p[2]*.98)
        b2=taper_inner(a,b,.6,.01)
        self.assertAlmostEqual(dist(deform(a),deform(b2)),.4*dist(deform(a),deform(b)))

    def test_bad_arguments_fail(self):
        with self.assertRaises(ValueError):
            taper_inner((0.,0,0),(1,0,0),float('nan'),.1)
        with self.assertRaises(ValueError):
            taper_inner((0.,0,0),(1,0,0),-.1,.1)

if __name__ == '__main__':
    unittest.main()
