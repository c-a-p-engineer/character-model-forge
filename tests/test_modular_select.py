import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from modular_select import head_boundary, iris_color, select


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples/fixtures/blonde-red-eyes"
CATALOG = ROOT / "examples/experiments/modular-catalog.json"


class ModularSelectionTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads(CATALOG.read_text())

    def test_multiview_and_front_only_record_different_proportions(self):
        first = select(FIXTURE/"blonde-red-eyes-4heads.png", self.catalog,
                       FIXTURE/"blonde-red-eyes-4heads-side.png", FIXTURE/"blonde-red-eyes-4heads-back.png")
        second = select(FIXTURE/"blonde-red-eyes-6heads.png", self.catalog)
        self.assertEqual(first["selected_hair"], "vivi-bob")
        self.assertEqual(first["build_mode"], "B")
        self.assertEqual(set(first["references"]), {"front", "side", "rear"})
        self.assertTrue(first["references"]["side"]["head_fraction_consistent"])
        self.assertTrue(first["references"]["rear"]["head_fraction_consistent"])
        self.assertEqual(set(second["references"]), {"front"})
        self.assertGreater(first["head_fraction"], second["head_fraction"] + .10)
        red, green, blue = first["appearance_evidence"]["iris_srgb"]
        self.assertGreater(red, max(green, blue) * 2)
        self.assertIn("clothing", first["unresolved"])

    def test_pruning_requires_part_license_and_rig_compatibility(self):
        native, replacement = self.catalog["hair_options"]
        replacement["silhouette_asymmetry"] = .016
        native["silhouette_asymmetry"] = .90
        front = FIXTURE / "blonde-red-eyes-4heads.png"
        result = select(front, self.catalog)
        self.assertEqual(result["hair_part"]["file"], "Darkness_Shibu.vrm")
        self.assertEqual(result["build_mode"], "C")
        for field,bad in (("compatible_base","unverified-rig"),("license_source","")):
            with self.subTest(field=field):
                part = replacement.copy()
                replacement[field] = bad
                self.assertEqual(select(front, self.catalog)["selected_hair"], "vivi-bob")
                replacement.update(part)
        self.catalog["base"].pop("license_source")
        with self.assertRaisesRegex(ValueError,"CC0 evidence"):
            select(front, self.catalog)

    def test_unsupported_input_does_not_invent_eye_or_head_data(self):
        square = Image.new("RGBA",(100,100),(200,125,30,255))
        self.assertIsNone(head_boundary(square))
        neutral = Image.new("RGBA",(100,100),(190,190,190,255))
        ImageDraw.Draw(neutral).rectangle((25,60,35,70), fill=(40,90,180,255))
        self.assertIsNone(iris_color(neutral))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "opaque.png"
            square.save(path)
            with self.assertRaisesRegex(ValueError,"transparent"):
                select(path,self.catalog)
