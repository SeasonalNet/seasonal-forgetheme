"""Check that icon generation preserves the supplied transparent artwork."""

import base64
import io
import re
import runpy
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/source"
OUTPUTS = runpy.run_path(str(ROOT / "tools/generate-assets.py"))["outputs"]()


class AssetTests(unittest.TestCase):
    def test_full_size_artwork_is_copied_without_pixel_changes(self):
        for output, source in {
            "logo.png": "sn-newlog-wob.png",
            "logo-dark.png": "sn-newlog-wob.png",
            "logo-light.png": "sn-newlog-bow.png",
            "seasonalforge/wordmark-black.png": "sn-header-bow.png",
            "seasonalforge/wordmark-white.png": "sn-header-wob.png",
            "seasonalforge/forgejo-black.png": "forgejo-black.png",
            "seasonalforge/forgejo-white.png": "forgejo-white.png",
        }.items():
            with self.subTest(output=output):
                self.assertEqual(OUTPUTS[output], (SOURCE / source).read_bytes())

    def test_svg_embeds_original_png_without_tile_or_outline(self):
        for output, source in {
            "logo.svg": "sn-newlog-wob.png",
            "logo-dark.svg": "sn-newlog-wob.png",
            "logo-light.svg": "sn-newlog-bow.png",
            "favicon.svg": "sn-newlog-wob.png",
        }.items():
            with self.subTest(output=output):
                svg = OUTPUTS[output]
                self.assertNotIn(b"<rect", svg)
                self.assertEqual(svg.count(b"<image"), 1)
                match = re.search(rb'href="data:image/png;base64,([^"]+)"', svg)
                assert match is not None
                self.assertEqual(base64.b64decode(match[1]), (SOURCE / source).read_bytes())

    def test_resized_browser_icons_retain_transparent_background(self):
        for output, size in {"favicon.png": 32, "apple-touch-icon.png": 180}.items():
            with self.subTest(output=output), Image.open(io.BytesIO(OUTPUTS[output])) as image:
                self.assertEqual(image.size, (size, size))
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.getchannel("A").getpixel((0, 0)), 0)
                self.assertEqual(image.getchannel("A").getextrema(), (0, 255))


if __name__ == "__main__":
    unittest.main()
