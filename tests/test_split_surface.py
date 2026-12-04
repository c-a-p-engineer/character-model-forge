import unittest
import numpy as np
from split_surface import split_surface

class SplitSurfaceTest(unittest.TestCase):
    def test_crossing_edge_shared_and_attributes_interpolated(self):
        pos=np.array([[0,0,0],[2,0,0],[0,2,0]],float)
        pieces,cuts=split_surface(pos,[pos[:,:2]*2],[[0,1,2]],[1,-1,1])
        self.assertEqual(len(cuts),2)
        self.assertEqual(set(pieces[0][2])&set(pieces[1][2]),set(cuts.values()))
        area=0.
        for (p,u),tri,_ in pieces:
            np.testing.assert_allclose(u,p[:,:2]*2)
            area+=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])[:,2].sum()/2
        self.assertAlmostEqual(area,2.)

    def test_coplanar_assigned_once(self):
        p=np.array([[0,0,0],[1,0,0],[0,1,0]],float)
        out,cuts=split_surface(p,[],[[0,1,2]],[0,0,0])
        self.assertEqual([len(r[1]) for r in out],[1,0])
        self.assertFalse(cuts)

    def test_on_plane_vertex_reused(self):
        p=np.array([[0,0,0],[1,0,0],[0,1,0]],float)
        out,cuts=split_surface(p,[],[[0,1,2]],[0,-1,1])
        self.assertEqual(set(out[0][2])&set(out[1][2]),{0,*cuts.values()})
        self.assertEqual([len(r[1]) for r in out],[1,1])
if __name__=='__main__': unittest.main()
