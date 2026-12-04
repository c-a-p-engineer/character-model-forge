import unittest

from scripts.linear_chain_skin import chain_skin


class ChainSkinTest(unittest.TestCase):
    def test_endpoints_use_a_single_joint(self):
        stations = (0., .31, .65, 1.)
        joints = (2, 5, 6, 7)
        for t, j in zip(stations, joints):
            self.assertEqual(chain_skin(t, stations, joints), ([j, 0, 0, 0], [1., 0., 0., 0.]))

    def test_neighbor_interpolation_and_slot_padding(self):
        for k in range(1, 32):
            js, ws = chain_skin(k/32, (0., .31, .65, 1.), (7, 8, 9, 10))
            self.assertEqual(len(js), 4)
            self.assertIn(js[:2], [[7, 8], [8, 9], [9, 10]])
            self.assertAlmostEqual(sum(ws), 1.)
            self.assertEqual(js[2:], [0, 0])
            self.assertEqual(ws[2:], [0., 0.])

    def test_bad_stations_and_sample_fail(self):
        for p, stations in ((.2, (0, .6, .6, 1)), (-.01, (0,.3,.7,1)), (.4, (0,.4,.3,1))):
            with self.assertRaises(ValueError):
                chain_skin(p, stations, (2,3,4,5))


if __name__ == "__main__":
    unittest.main()
