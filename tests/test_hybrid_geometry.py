import unittest
from collections import Counter

from PIL import Image, ImageDraw

from hybrid_geometry import relief_mesh


class ReliefGeometryTests(unittest.TestCase):
    def test_scaled_silhouette_has_closed_edges_and_normalized_skin(self):
        for scale in (1,2,4):
            with self.subTest(scale=scale):
                image = Image.new("RGBA",(80*scale,60*scale))
                ImageDraw.Draw(image).ellipse((7*scale,8*scale,72*scale,52*scale),fill="#876cab")
                points = [(x*scale,y*scale) for y in (0,30,60) for x in (0,40,80)]
                faces = [(0,1,4,3),(1,2,5,4),(3,4,7,6),(4,5,8,7)]
                weights = [(("chest",1-y/(60*scale)),("head",y/(60*scale))) for x,y in points]
                vertices, polygons = relief_mesh(image,(0,0),(points,[],faces,weights))
                self.assertGreater(len(vertices),20)
                edge_counts = Counter(tuple(sorted((a,b))) for face in polygons
                                      for a,b in zip(face,(*face[1:],face[0]),strict=True))
                self.assertEqual(set(edge_counts.values()),{2})
                self.assertTrue(all(abs(sum(w for _,w in skin)-1)<1e-10 for _,skin,_ in vertices))
                self.assertTrue(all(0<x<image.width and 0<y<image.height for (x,y),_,_ in vertices))
                self.assertAlmostEqual(max(depth for _,_,depth in vertices)/scale,5.625,delta=.03)
