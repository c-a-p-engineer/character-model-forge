import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from portrait_review import measure, review


GUIDE = {
    "art_eyes": [[10, 8], [24, 8]],
    "baseline_eyes": [[24, 20], [52, 20]],
    "eye_boxes": {"screen_left": [14, 11, 37, 31], "screen_right": [42, 11, 65, 31]},
    "pigment": {"hue_degrees": [335, 20], "min_saturation": 0.6, "min_value": 0.4},
}


def portrait(size, eyes, radius):
    image = Image.new("RGBA", size, "#fff4df")
    for x, y in eyes:
        ImageDraw.Draw(image).ellipse((x-radius, y-radius, x+radius, y+radius), fill="#c42c54")
    return image


class PortraitReviewTests(unittest.TestCase):
    def test_candidate_shift_is_preserved_and_closure_is_independent(self):
        art = portrait((40, 30), GUIDE["art_eyes"], 2)
        base = portrait((80, 60), GUIDE["baseline_eyes"], 5)
        candidate = portrait(base.size, [(30, 20)], 5)
        report, _ = review(art, base, candidate, GUIDE)
        self.assertEqual(report["art_to_viewport"], {"scale": 2, "translation_px": [4, 4]})
        left = report["images"]["candidate"]["screen_left"]
        self.assertEqual(left["width_px"], 11)
        self.assertEqual(left["bounds_px"][0] - report["images"]["baseline"]["screen_left"]["bounds_px"][0], 6)
        self.assertFalse(left["touches_roi"])
        self.assertEqual(report["images"]["candidate"]["screen_right"]["area_px"], 0)
        self.assertGreater(report["images"]["reference"]["screen_right"]["area_px"], 0)

    def test_transparency_clipping_and_disconnected_pigment(self):
        crop = Image.new("RGBA", (12, 8), (255, 0, 0, 0))
        draw = ImageDraw.Draw(crop)
        draw.rectangle((0, 3, 3, 5), fill="#ff0033")
        draw.point((9, 3), fill="#ff3300")
        metric, mask = measure(crop, (0, 0, 12, 8), GUIDE["pigment"])
        self.assertEqual(metric["area_px"], 12)
        self.assertTrue(metric["touches_roi"])
        self.assertEqual(mask.getpixel((9, 3)), 0)
        blue, _ = measure(crop, (0, 0, 12, 8), {**GUIDE["pigment"], "hue_degrees": [190, 250]})
        self.assertIsNone(blue["bounds_px"])

    def test_invalid_framing_is_rejected(self):
        im = portrait((80, 60), GUIDE["baseline_eyes"], 5)
        with self.assertRaisesRegex(ValueError, "viewport"):
            review(im, im, im.crop((0, 0, 40, 60)), GUIDE)
        with self.assertRaisesRegex(ValueError, "increasing x"):
            review(im, im, im, {**GUIDE, "art_eyes": [[1, 2], [1, 3]]})
        with self.assertRaisesRegex(ValueError, "ROI"):
            measure(im, (0, 2, 81, 3), GUIDE["pigment"])

    def test_cli_writes_review_and_coordinates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            im = portrait((80, 60), GUIDE["baseline_eyes"], 5)
            im.save(root / "render.png")
            foreground = portrait((40, 30), GUIDE["art_eyes"], 2)
            foreground.save(root / "art.png")
            (root / "guide.json").write_text(json.dumps(GUIDE))
            subprocess.run([sys.executable, SCRIPTS/"portrait_review.py", root/"guide.json",
                            root/"art.png", root/"render.png", root/"render.png", root/"out"], check=True)
            with Image.open(root/"out/portrait.png") as sheet:
                self.assertEqual(sheet.width, 240)
                sheet.verify()
            measurements = json.loads((root/"out/measurements.json").read_text())
            self.assertEqual(measurements["images"]["candidate"], measurements["images"]["baseline"])
