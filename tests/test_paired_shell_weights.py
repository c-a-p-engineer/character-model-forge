import unittest
from paired_shell_weights import pair_mismatches

class PairTest(unittest.TestCase):
    def test_slots_reordered_or_duplicated(self):
        self.assertEqual(pair_mismatches([[0,2,99],[2,0,2]],[[.5,.5,0],[.2,.5,.3]], [(0,1)]), [])
    def test_wrong_joint_or_weight(self):
        self.assertEqual(pair_mismatches([[0,2],[0,3],[0,2]],[[.6,.4],[.6,.4],[.61,.39]],[(0,1),(0,2)]), [(0,1),(0,2)])
    def test_invalid_weight_rejected(self):
        for row in ([1.01,0],[-.01,1.01],[float('nan'),1]):
            with self.assertRaises(ValueError):
                pair_mismatches([[0,1],[0,1]],[row,[1,0]],[(0,1)])
    def test_invalid_pair_rejected(self):
        with self.assertRaises(IndexError):
            pair_mismatches([[0]],[[1]],[(-1,0)])

if __name__ == '__main__':
    unittest.main()
