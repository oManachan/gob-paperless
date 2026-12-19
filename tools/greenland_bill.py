"""Recolour the pink bills on White-fronted Goose plates to the orange bill of the
Greenland race that winters in Ireland. Each bill is outlined by hand (like Krita's
polygon selection); inside it, light/mid tones become orange with their shading kept,
dark ink lines (outline, nostril) are left alone."""
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
src, out = Path(sys.argv[1]), Path(sys.argv[2])
BILLS = {
    "anser-albifrons-2.webp": [[(116,150),(125,140),(150,130),(180,115),(200,98),(210,90),(217,96),(219,120),(222,150),(217,162),(190,161),(150,158),(125,156)]],
    "anser-albifrons-3.webp": [[(1010,70),(1030,78),(1060,93),(1090,105),(1115,113),(1123,120),(1112,126),(1080,126),(1050,129),(1020,129),(1008,122),(1004,100),(1005,80)]],
    "anser-albifrons-5.webp": [[(114,133),(125,126),(150,113),(175,98),(192,87),(200,90),(203,110),(206,132),(195,140),(165,143),(135,142),(118,138)]],
    "anser-albifrons.webp": [[(204,122),(212,110),(240,97),(265,85),(283,74),(292,73),(296,95),(298,112),(285,120),(250,123),(220,124),(208,124)],
                             [(32,481),(38,465),(50,447),(65,428),(80,408),(88,400),(97,410),(100,430),(103,447),(88,455),(65,463),(48,474),(38,482)]],
}
def hsv_to_rgb(h, s, v):
    c = v * s; x = c * (1 - np.abs((h / 60) % 2 - 1)); m = v - c
    z = np.zeros_like(h); k = (h // 60).astype(int) % 6
    rgb = np.select([k[..., None] == i for i in range(6)],
                    [np.stack(t, -1) for t in [(c,x,z),(x,c,z),(z,c,x),(z,x,c),(x,z,c),(c,z,x)]])
    return rgb + m[..., None]
for name, polys in BILLS.items():
    im = Image.open(src / name).convert("RGBA"); a = np.asarray(im).astype(float) / 255
    rgb = a[..., :3]
    mask = Image.new("L", im.size, 0); d = ImageDraw.Draw(mask)
    for p in polys: d.polygon(p, fill=255)
    m = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255
    v = rgb.max(-1)
    sat = np.clip(0.78 - np.clip(v - 0.85, 0, 1) * 2.5, 0.35, 0.78)        # highlights stay paler
    orange = hsv_to_rgb(np.full_like(v, 30.0), sat, np.clip(v * 0.97, 0, 1))
    keep_ink = np.clip((0.45 - v) / 0.15, 0, 1)                                # dark lines untouched
    w = (m * (1 - keep_ink))[..., None]
    o = rgb * (1 - w) + orange * w
    Image.fromarray((np.concatenate([o, a[..., 3:]], -1) * 255).round().astype(np.uint8), "RGBA").save(out / name, lossless=True)
    print(name, "done")
