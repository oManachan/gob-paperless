"""Paint the Irish/British Long-tailed Tit's broad black eye-band onto Fugleramme's
two (northern, white-headed) plates. Inside a hand-drawn polygon per plate, the
white head feathers are darkened to the plate's own mantle black, keeping the
feather strokes as slightly lighter texture; the eye is left untouched and the
band's edge is feathered so it reads as painted, not pasted.
Usage: python -I ltt_stripe.py <artwork classic/birds dir> <out dir>"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

PLATES = {
    "aegithalos-caudatus.webp": {
        "band": [(50, 36), (64, 31), (88, 28), (112, 29), (137, 36), (159, 48), (176, 64),
                 (189, 82), (198, 98), (206, 112), (185, 108), (162, 98), (138, 84),
                 (112, 68), (92, 57), (85, 46), (77, 38), (66, 38), (57, 42), (51, 44)],
        "eye": ((73, 48), 12),
        "mantle": (200, 110, 260, 150),
        "grain": 4,
    },
    "aegithalos-caudatus-2.webp": {
        "band": [(86, 62), (104, 53), (128, 49), (155, 52), (180, 62), (202, 80), (220, 104),
                 (232, 130), (242, 160), (215, 166), (188, 156), (165, 134), (150, 114),
                 (141, 97), (133, 81), (120, 76), (106, 80), (94, 75), (88, 70)],
        "eye": ((124, 93), 18),
        "mantle": (160, 180, 230, 220),
        "grain": 16,  # this plate is stippled, so the band is too
    },
}

for name, p in PLATES.items():
    im = Image.open(src / name).convert("RGBA")
    a = np.asarray(im).astype(np.float32)
    rgb, alpha = a[..., :3], a[..., 3]
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    d.polygon(p["band"], fill=255)
    (ex, ey), er = p["eye"]
    d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=0)  # keep the eye as painted
    x0, y0, x1, y1 = p["mantle"]
    patch = rgb[y0:y1, x0:x1]
    black = patch.reshape(-1, 3)[patch.reshape(-1, 3).sum(1) < 200].mean(0)  # the plate's own mantle black
    # keep the plate's own fine grain/strokes (high-frequency detail of the head),
    # plus a gentle uneven wash, so the band looks printed in the same lithograph
    lum = Image.fromarray(rgb.mean(-1).astype(np.uint8))
    hf = np.asarray(lum).astype(np.float32) - np.asarray(lum.filter(ImageFilter.GaussianBlur(2))).astype(np.float32)
    rng = np.random.default_rng(7)
    wash = np.asarray(Image.fromarray((rng.random(rgb.shape[:2]) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32)
    wash = (wash - wash.mean()) / (wash.std() + 1e-6)
    grain = rng.normal(0, 1, rgb.shape[:2]) * p["grain"]
    tex = (hf * 1.1 + wash * 5 + grain)[..., None]
    # a ragged, feathery edge: soft mask nudged by the same grain
    soft = np.asarray(mask.filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    m = np.clip((soft - 0.5) * 2.0 + 0.5 + hf / 60 + wash * 0.05, 0, 1)
    m *= (alpha > 200)  # never paint the cut-out's paper halo
    painted = np.clip(black + tex, 0, 255)
    new = rgb * (1 - m[..., None]) + painted * m[..., None]
    a[..., :3] = new
    Image.fromarray(a.astype(np.uint8), "RGBA").save(out / name, lossless=True)
    print("painted", name, "mantle black", black.round())
