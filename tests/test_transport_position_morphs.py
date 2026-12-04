import unittest
from transport_position_morphs import transport_position_morphs
import numpy as np

class MorphTransportTest(unittest.TestCase):
    def test_nonlinear_endpoint(self):
        x=np.array([[2.,0.,0.]])
        dx=np.array([[1.,0.,0.]])
        moved,delta=transport_position_morphs(x,[dx],lambda p:p*p)
        np.testing.assert_allclose(moved,[[4,0,0]])
        np.testing.assert_allclose(delta[0],[[5,0,0]])
        self.assertNotEqual((moved+.5*delta[0])[0,0],(2+.5)**2)
    def test_translation_does_not_translate_delta(self):
        b=np.zeros((3,3));a=np.ones((3,3))
        moved,delta=transport_position_morphs(b,[a,-a],lambda p:p+[2,3,4])
        np.testing.assert_allclose(delta,[a,-a])
    def test_shape_mismatch(self):
        with self.assertRaises(ValueError):
            transport_position_morphs(np.zeros((2,3)),[np.zeros((3,3))],lambda p:p)
if __name__=='__main__':unittest.main()
