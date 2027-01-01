"""Preserve transparent source artwork; resize only the browser PNG icons."""

import argparse
import base64
import binascii
import hashlib
import io
import struct
import zlib
from pathlib import Path

from PIL import Image, __version__

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/source"
TARGET = ROOT / "custom/public/assets/img"
HASHES = {
    "sn-header-bow.png": "2c7defaf1281fa737640afcf4fd7bc008b3fcca88e98125d549618788424c815",
    "sn-header-wob.png": "3cbb5f3e5aeae0d2d358b7cad674a8f95c9ebd40295717978665cf3f68eb1c09",
    "sn-newlog-bow.png": "7a4bd1ef6fba4fd76473ea526581d02eae0ee95c8cdb8f4de0e45ffb2cbdcbfe",
    "sn-newlog-wob.png": "61c8e41b234d48cb36b849940c1d64fd29f2aeade0f1e80e209e8d6378941e86",
    "forgejo-black.png": "a256478275ff3e5035462747e28730fc17b50823c484bffeff83c85ba78efaa4",
    "forgejo-white.png": "a232a89bfcbb2d40ea00097d300d943f13f99639b9739142da585744e59f0ce4",
}


def png(image):
    """Encode RGBA PNG bytes without platform-dependent libpng output."""
    if image.mode != "RGBA":
        raise ValueError("PNG encoder requires RGBA input")
    raw = b"".join(
        b"\0" + image.crop((0, y, image.width, y + 1)).tobytes()
        for y in range(image.height)
    )
    compressed = zlib.compress(raw, level=0)

    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", image.width, image.height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")


def svg_wrapper(data):
    encoded = base64.b64encode(data).decode("ascii")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">'
        '<title>SeasonalNet</title>'
        f'<image width="512" height="512" href="data:image/png;base64,{encoded}"/>'
        '</svg>\n'
    ).encode()


def outputs():
    if __version__ != "12.3.0":
        raise RuntimeError("Use the locked Pillow==12.3.0 development dependency from pyproject.toml for reproducible images")
    for name, digest in HASHES.items():
        if hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Original artwork changed: {name}")
    dark = (SOURCE / "sn-newlog-wob.png").read_bytes()
    light = (SOURCE / "sn-newlog-bow.png").read_bytes()
    dark_svg = svg_wrapper(dark)
    light_svg = svg_wrapper(light)
    with Image.open(io.BytesIO(dark)) as original:
        mark = original.convert("RGBA")
    return {
        "logo.svg": dark_svg,
        "logo-dark.svg": dark_svg,
        "logo-light.svg": light_svg,
        "favicon.svg": dark_svg,
        "logo.png": dark,
        "logo-dark.png": dark,
        "logo-light.png": light,
        "favicon.png": png(mark.resize((32, 32), Image.Resampling.LANCZOS)),
        "apple-touch-icon.png": png(mark.resize((180, 180), Image.Resampling.LANCZOS)),
        "seasonalforge/wordmark-black.png": (SOURCE / "sn-header-bow.png").read_bytes(),
        "seasonalforge/wordmark-white.png": (SOURCE / "sn-header-wob.png").read_bytes(),
        "seasonalforge/forgejo-black.png": (SOURCE / "forgejo-black.png").read_bytes(),
        "seasonalforge/forgejo-white.png": (SOURCE / "forgejo-white.png").read_bytes(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, data in outputs().items():
        path = TARGET / name
        if args.check:
            actual = path.read_bytes() if path.is_file() else None
            if actual != data:
                expected_hash = hashlib.sha256(data).hexdigest()
                actual_hash = hashlib.sha256(actual).hexdigest() if actual is not None else "missing"
                raise RuntimeError(
                    f"Generated asset is stale: {path.relative_to(ROOT)} "
                    f"(expected sha256={expected_hash}, actual sha256={actual_hash})"
                )
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    print("Assets verified" if args.check else "Assets generated")


if __name__ == "__main__":
    main()
