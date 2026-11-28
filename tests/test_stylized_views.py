import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from stylized_surface import counts, lock_section
from stylized_views import fit_rear_hair, fit_rear_width, fit_visible_cheeks, load_views


class ViewFitTests(unittest.TestCase):
    def test_rear_width_ignores_alpha_fringe_and_limits_correction(self):
        front = Image.new("L", (100, 20))
        rear = Image.new("L", (100, 20), 160)
        ImageDraw.Draw(front).rectangle((20, 5, 79, 14), fill=240)
        ImageDraw.Draw(rear).rectangle((26, 5, 73, 14), fill=240)
        registration = {"vertical_scale": 1., "vertical_translation_px": 0.}
        self.assertEqual(fit_rear_width(rear, registration, front, 10), .82)
        self.assertEqual(fit_rear_width(rear, registration, front, 16), 1.)

    def test_scale_alignment_changes_back_depth_only(self):
        front={"image":"front.png","landmarks":{"crown":[50,10],"floor":[50,90],"chin":[50,40]}}
        side={"image":"side.png","landmarks":{"crown":[45,20],"floor":[45,180],"chin":[45,80]},
              "facing":"left","depth_axis_x":45}
        with tempfile.TemporaryDirectory() as work:
            work=Path(work)
            for name,h,box in (("front",100,(25,10,75,90)),("side",200,(21,20,83,180))):
                image=Image.new("RGBA",(100,h)); ImageDraw.Draw(image).rectangle(box,fill="white")
                image.save(work/f"{name}.png")
            manifest=work/"views.json"
            manifest.write_text(json.dumps({"front":front,"side":side}))
            data,report=load_views(manifest)
            self.assertEqual(report["side"]["vertical_scale"],.5)
            (row,)=fit_rear_hair([(50,30,-4,17,10)],data,report,100)
            self.assertAlmostEqual(row[2]+row[4],6)
            self.assertLess(row[2]-row[4],-14)
            side["landmarks"]["chin"][1]=98
            manifest.write_text(json.dumps({"front":front,"side":side}))
            with self.assertRaisesRegex(ValueError,"disagree"):
                load_views(manifest)

    def test_cheek_fit_ignores_disconnected_similar_hair_color(self):
        image=Image.new("RGBA",(120,120))
        draw=ImageDraw.Draw(image)
        draw.rectangle((30,50,90,100),fill="#fce2d1")
        draw.rectangle((4,50,23,100),fill="#fbe1ce")
        draw.rectangle((97,50,114,100),fill="#fbe1ce")
        (row,),measurements=fit_visible_cheeks([(60,78,5,42,20)],image,image.size,
            (60,65),[(55,82),(65,82),(65,90)])
        self.assertEqual(measurements[0]["visible_half_width_px"],30)
        self.assertLess(row[3],42)
        self.assertEqual(row[2],5)

    def test_budget_and_lens_profile(self):
        self.assertLess(counts(80,8,30000,"body")[0],counts(80,8,66000,"body")[0])
        self.assertGreaterEqual(counts(80,8,30000,"face")[0],counts(80,8,30000,"body")[0])
        from math import pi
        self.assertAlmostEqual(lock_section(pi/2,4,3)[1],3)
        self.assertAlmostEqual(lock_section(3*pi/2,4,3)[1],-1.71)
