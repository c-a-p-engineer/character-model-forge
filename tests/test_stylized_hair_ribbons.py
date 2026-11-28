from math import pi
import unittest

from stylized_hair_ribbons import hem_offset, ribbon_rows


class RearHairTests(unittest.TestCase):
    def test_cap_keeps_crown_and_front_with_local_rear_tips(self):
        guides = [[(.4, .2, .03), (.5, .9, .002)]]
        self.assertEqual(hem_offset(pi/2, 1., guides), 0.)
        self.assertEqual(hem_offset(1.5*pi, .3, guides), 0.)
        self.assertGreater(hem_offset(1.5*pi, 1., guides), 0.)
        self.assertLess(hem_offset(1.3*pi, 1., guides), 0.)

    def test_ribbon_has_buried_root_and_tapered_tip(self):
        guide = [(0.5, .2, .02), (.5, .7, .08), (.5, .9, .002)]
        def surface(height, angle):
            return angle, height, 0.
        def samples(stations, _):
            return iter(stations)
        root, middle, tip = ribbon_rows(guide, surface, samples)
        width = lambda row: max(v[0] for v in row)-min(v[0] for v in row)
        self.assertTrue(all(p[2] > 0 for p in root))
        self.assertLess(width(tip), .05*width(middle))
        self.assertGreater(tip[0][1], 9.)
