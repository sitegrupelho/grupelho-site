"""Remove hidden metadata (GPS position, camera, software, comments) from the site's images.

The repository is public, so photos must not carry anything beyond the picture itself.
JPEGs are rewritten without re-compressing them; a rotation stored in the metadata is applied
to the pixels first, so pictures keep their orientation. Colour profiles are kept.

Usage: python3 tools/strip_metadata.py            (all of src/assets/media)
Needs: Python 3.9+, Pillow, `jpegtran` (libjpeg-turbo).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "src" / "assets" / "media"
ORIENTATION_TAG = 0x0112
# EXIF orientation value -> jpegtran transform that makes the pixels upright
JPEG_TRANSFORMS: dict[int, list[str]] = {
    2: ["-flip", "horizontal"],
    3: ["-rotate", "180"],
    4: ["-flip", "vertical"],
    5: ["-transpose"],
    6: ["-rotate", "90"],
    7: ["-transverse"],
    8: ["-rotate", "270"],
}


def strip_jpeg(path: Path) -> None:
    with Image.open(path) as im:
        orientation = int(im.getexif().get(ORIENTATION_TAG, 1))
    tmp = path.with_suffix(path.suffix + ".tmp")
    cmd = [
        "jpegtran",
        "-copy",
        "icc",
        *JPEG_TRANSFORMS.get(orientation, []),
        "-outfile",
        str(tmp),
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not tmp.is_file():
        tmp.unlink(missing_ok=True)
        raise RuntimeError(
            f"jpegtran failed: path={path} status={res.returncode} stderr={res.stderr.strip()!r}"
        )
    tmp.replace(path)


def strip_reencoded(path: Path) -> None:
    """PNG (lossless) and WebP (high quality): save the pixels again without metadata."""
    with Image.open(path) as im:
        im.load()
        orientation = int(im.getexif().get(ORIENTATION_TAG, 1))
        if orientation not in (0, 1):
            raise RuntimeError(
                f"unexpected stored rotation in a non-JPEG image: path={path} orientation={orientation}"
            )
        options: dict[str, object] = {}
        if im.info.get("icc_profile"):
            options["icc_profile"] = im.info["icc_profile"]
        if path.suffix.lower() == ".webp":
            options.update(quality=95, method=6)
        tmp = path.with_suffix(path.suffix + ".tmp")
        im.save(tmp, format=im.format, **options)
    tmp.replace(path)


def has_metadata(path: Path) -> bool:
    with Image.open(path) as im:
        extras = set(im.info) & {
            "exif",
            "photoshop",
            "comment",
            "XML:com.adobe.xmp",
            "xmp",
        }
        return bool(len(im.getexif()) or extras)


def main() -> None:
    changed = 0
    for path in sorted(p for p in MEDIA.rglob("*") if p.is_file()):
        suffix = path.suffix.lower()
        if suffix not in (".jpg", ".jpeg", ".png", ".webp") or not has_metadata(path):
            continue
        if suffix in (".jpg", ".jpeg"):
            strip_jpeg(path)
        else:
            strip_reencoded(path)
        if has_metadata(path):
            raise RuntimeError(f"metadata still present after stripping: path={path}")
        changed += 1
    print(f"{changed} images cleaned")


if __name__ == "__main__":
    main()
