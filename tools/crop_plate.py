"""Crop tall plates whose bird is small against a long branch, so the bird can be
drawn bigger. Each entry keeps a band of rows from the plate (in the plate's own
pixels); the cut ends fade out so they melt into the paper like the plate's own
edges. A plate can have a heavier crop for landscape pages, saved as
<name>.landscape.webp, which build_pages.py uses for landscape only.

Usage: python -I crop_plate.py <artwork/classic/birds dir> <art_edits dir>"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

FADE = 40  # px over which a cut end fades out

# plate file: {"portrait": (top, bottom), "landscape": (top, bottom)}
CROPS = {
    "troglodytes-troglodytes.webp": {"portrait": (200, 1060), "landscape": (370, 890)},  # Gould's Wren
    "carduelis-carduelis.webp": {"portrait": (150, 1020), "landscape": (230, 990)},  # Gould's Goldfinch: keep the berries
    "fringilla-montifringilla.webp": {"portrait": (90, 960), "landscape": (110, 900)},  # Brambling: rowan spray below
    "emberiza-schoeniclus.webp": {"portrait": (180, 1010), "landscape": (250, 960)},  # Reed Bunting: reeds
    "emberiza-schoeniclus-2.webp": {"portrait": (150, 1080), "landscape": (240, 1030)},  # Reed Bunting: reeds
    "spinus-spinus.webp": {"portrait": (150, 1000), "landscape": (250, 920)},  # Siskin: foliage
    "cyanistes-caeruleus.webp": {"portrait": (40, 1000), "landscape": (80, 880)},  # Blue Tit: keep the tree hole
    "fringilla-coelebs.webp": {"portrait": (150, 1100), "landscape": (240, 1040)},  # Chaffinch: blossom sprigs
}


def crop(im, top, bottom, fade=FADE):
    c = im.crop((0, top, im.width, bottom))
    a = np.asarray(c).copy()
    ramp = np.ones(a.shape[0])
    if top > 0:
        ramp[:fade] = np.linspace(0, 1, fade)
    if bottom < im.height:
        ramp[-fade:] = np.minimum(ramp[-fade:], np.linspace(1, 0, fade))
    a[..., 3] = (a[..., 3] * ramp[:, None]).astype(np.uint8)
    out = Image.fromarray(a)
    return out.crop(out.getchannel("A").getbbox())


if __name__ == "__main__":
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    for name, bands in CROPS.items():
        im = Image.open(src / name).convert("RGBA")
        stem = Path(name).stem
        for orient, (top, bottom) in bands.items():
            out = dst / (name if orient == "portrait" else f"{stem}.{orient}.webp")
            crop(im, top, bottom).save(out, lossless=True)
            print(out.name)
