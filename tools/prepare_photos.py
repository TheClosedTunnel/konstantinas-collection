#!/usr/bin/env python3
"""Make public copies of the original photos.

Usage: python3 tools/prepare_photos.py "/path/to/Musical equipment" [slug ...]

Reads tools/photos.json, applies crop / blur / rotate, strips all metadata
(EXIF, GPS) and writes photos/<slug>/01.jpg, 02.jpg ... (max 1600 px).
Never point this at anything that must stay private.
"""
import json, sys, shutil
from pathlib import Path
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
MAX = 1600


def process(src: Path, spec: dict) -> Image.Image:
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    for box in spec.get("blur", []):
        region = im.crop(tuple(box))
        r = max(8, min(region.size) // 3)
        region = region.filter(ImageFilter.GaussianBlur(r)).filter(ImageFilter.GaussianBlur(r))
        im.paste(region, tuple(box[:2]))
    if "crop" in spec:
        im = im.crop(tuple(spec["crop"]))
    if spec.get("rotate"):
        im = im.rotate(spec["rotate"], expand=True)
    im.thumbnail((MAX, MAX), Image.LANCZOS)
    return im


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    originals = Path(sys.argv[1])
    only = set(sys.argv[2:])
    spec = json.loads((ROOT / "tools/photos.json").read_text())
    for slug, photos in spec.items():
        if slug.startswith("_") or (only and slug not in only):
            continue
        out = ROOT / "photos" / slug
        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)
        for i, p in enumerate(photos, 1):
            im = process(originals / p["src"], p)
            im.save(out / f"{i:02d}.jpg", "JPEG", quality=84, progressive=True)  # no exif passed => stripped
        print(f"{slug}: {len(photos)} photos")


if __name__ == "__main__":
    main()
