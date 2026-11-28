import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from forge import ALPHA, compare, detached_alpha, evaluate
from rig import Renderer, build, compose, local_png, transform_point


ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "examples/fixtures/blonde-red-eyes/rig-4heads.json"


class ForgeTest(unittest.TestCase):
    def test_child_pivot_follows_parent(self):
        parent = compose((1, 0, 0, 0, 1, 0), 90, (10, 10))
        child = compose(parent, -40, (30, 10))
        a = transform_point(parent, (30, 10))
        b = transform_point(child, (30, 10))
        for first, second in zip(a, b, strict=True):
            self.assertAlmostEqual(first, second)

    def test_detached_alpha(self):
        mask = Image.new("L", (48, 48))
        draw = ImageDraw.Draw(mask)
        draw.rectangle((0, 0, 23, 23), fill=255)
        draw.rectangle((32, 32, 39, 39), fill=255)
        self.assertEqual(detached_alpha(mask), 4)

    def test_asset_cannot_escape_root(self):
        with self.assertRaises(ValueError):
            local_png(Path("parts"), "../outside.png")

    def test_fixture_build_and_motion(self):
        source_path = GUIDE.with_name("blonde-red-eyes-4heads.png")
        before = source_path.read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            builds = {}
            for variant in ("cutouts", "bridged"):
                model = Path(temp) / variant
                _, source = build(GUIDE, model, variant)
                builds[variant] = evaluate(model, source)
            self.assertLess(builds["bridged"]["total_missing_samples"],
                            builds["cutouts"]["total_missing_samples"])
            self.assertTrue(builds["bridged"]["passed"])
            renderer = Renderer(Path(temp) / "bridged")
            neutral, _ = renderer.render({"id": "neutral"})
            self.assertEqual(compare(source, neutral), {
                "silhouette_iou": 1.0, "rgb_mae_on_background": 0.0, "changed_alpha_pixels": 0,
            })
            left, _ = renderer.render({"gaze": -1})
            right, _ = renderer.render({"gaze": 1})
            self.assertNotEqual(left.tobytes(), neutral.tobytes())
            self.assertNotEqual(right.tobytes(), neutral.tobytes())
            self.assertNotEqual(left.tobytes(), right.tobytes())
            self.assertEqual(left.getchannel("A").tobytes(), neutral.getchannel("A").tobytes())
            for name in ("head", "arm_l", "forearm_r", "hand_l", "thigh_r", "shin_l", "foot_r"):
                posed, transforms = renderer.render({"angles": {name: 12}})
                self.assertNotEqual(neutral.getchannel("A").tobytes(), posed.getchannel("A").tobytes())
                self.assertNotEqual(transforms[name], transforms["torso"])
        self.assertEqual(before, source_path.read_bytes())


    def test_additional_proportions_use_the_same_rendering_controls(self):
        for proportion in (2, 6):
            with self.subTest(proportion=proportion), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "model"
                guide = GUIDE.with_name(f"rig-{proportion}heads.json")
                _, source = build(guide, path, "bridged")
                renderer = Renderer(path)
                neutral, _ = renderer.render({})
                self.assertEqual(compare(source, neutral)["rgb_mae_on_background"], 0)
                left, _ = renderer.render({"gaze": -1})
                right, _ = renderer.render({"gaze": 1})
                self.assertNotEqual(left.tobytes(), right.tobytes())
                self.assertEqual(left.getchannel("A").tobytes(), neutral.getchannel("A").tobytes())
                posed, _ = renderer.render({"angles": {"arm_r": -31, "shin_l": 12}})
                self.assertNotEqual(posed.getchannel("A").tobytes(), neutral.getchannel("A").tobytes())
                for angle in (-13, 13):
                    hair, _ = renderer.render({"angles": {"hair_tuft": angle}})
                    self.assertGreater(hair.getchannel("A").point(ALPHA).getbbox()[1], 0)


if __name__ == "__main__":
    unittest.main()
