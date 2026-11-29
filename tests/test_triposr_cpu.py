from pathlib import Path
import tempfile
import unittest

from PIL import Image

from run_triposr_cpu import prepare_image


class TripoSRInputTests(unittest.TestCase):
    def test_centers_subject_and_ignores_low_alpha_distant_pixel(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.png"
            original = Image.new("RGBA", (100, 80))
            original.paste((200, 30, 50, 254), (68, 10, 88, 60))
            original.putpixel((0, 0), (30, 10, 80, 1))
            original.save(source)
            initial = source.read_bytes()
            prepared = prepare_image(source)
            self.assertEqual(prepared.mode, "RGB")
            self.assertEqual(prepared.size, (512, 512))
            self.assertEqual(prepared.getpixel((0, 0)), (128, 128, 128))
            self.assertEqual(prepared.getpixel((256, 256)), (200, 30, 50))
            self.assertEqual(source.read_bytes(), initial)

    def test_rejects_images_without_trustworthy_alpha(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.png"
            for alpha in (0, 4, 255):
                Image.new("RGBA", (10, 10), (255, 255, 255, alpha)).save(path)
                with self.subTest(alpha=alpha), self.assertRaises(ValueError):
                    prepare_image(path)
