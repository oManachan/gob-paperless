"""Colour correction for the panel, built by measuring our own dither.

Fugleramme's dither gets the lightness of a plate right on the panel but some
hues drift on the way: dark olive (a robin's back) comes out brown, because the
nearest inks for it are black and red. This builds a 3D lookup table that
nudges each source colour so that, once dithered, it lands on the plate's own
hue.

  1. Forward model: dither a flat patch of every colour on a grid and average
     the inks as they look on the glass. The ink colours and the dot gain were
     measured on a real OpenPaper 7 panel (Gob ink chart, RAW photo in
     daylight, flat-fielded against the white mount).
  2. Target: keep the lightness and colourfulness the dither already gives each
     colour (Fugleramme's look), but turn its hue back to the plate's hue.
     Hues are compared against each side's own paper, the plate's cream and
     the panel's dithered paper, so paper stays paper. Greys are left alone.
  3. Inverse: for every grid colour, search for the source colour whose
     dithered result is nearest the target, staying close to where it started.

The table is saved to data/colour_lut.npz; correct(page) applies it before the
dither. Run once: python -I colour_lut.py <fugleramme src>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
LUT_FILE = HERE.parent / "data" / "colour_lut.npz"

# Ink order as in Fugleramme's dither: black, white, yellow, red, blue, green.
# Measured on the panel (scaled so white's green matches paperlesspaper's figure).
GLASS = ["382F42", "B6C7CE", "BDB948", "80292A", "3F72BA", "436E61"]
GLASS_PUBLISHED = ["1F2226", "B9C7C9", "C1BB1E", "62201E", "233F8E", "35563A"]  # paperlesspaper's
# Dot gain: a black or red dot darkens each of its 4 neighbours by this share
# (per R, G, B). Measured from 1-pixel checkerboards of black+white and yellow+red.
DOTGAIN = {0: (0.088, 0.096, 0.066), 3: (0.0, 0.037, 0.0)}
PLATE_PAPER = (233, 225, 202)

GRID = 17          # forward samples per channel
OUT_GRID = 33      # lookup table size per channel
LIFT = 1.0         # share of the plate's lightness given back to dark colours
PATCH, INNER = 40, 24


# ---------------------------------------------------------------- colour maths
def _lin(c):
    c = np.asarray(c, np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


_M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])


def _xyz(lin):
    return lin @ _M.T


def _lab(xyz, white_xyz):
    t = xyz / white_xyz
    f = np.where(t > 216 / 24389, np.cbrt(t), (24389 / 27 * t + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _glass_lin():
    return _lin([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in GLASS])


def reflectance(idx):
    """Linear glass colour of every pixel of a dithered page (ink indices),
    with dot gain: dark dots spread into their 4 neighbours."""
    glass = _glass_lin()
    d = np.zeros((6, 3))
    for k, v in DOTGAIN.items():
        d[k] = v
    D = d[idx]
    S = np.zeros_like(D)
    S[1:] += D[:-1]; S[:-1] += D[1:]; S[:, 1:] += D[:, :-1]; S[:, :-1] += D[:, 1:]
    return glass[idx] * np.clip(1 - S, 0, 1)


# --------------------------------------------------------------- forward model
def forward_grid(dither):
    """Glass colour (linear RGB) that each grid colour becomes after the dither."""
    v = np.linspace(0, 255, GRID)
    cols = np.stack(np.meshgrid(v, v, v, indexing="ij"), -1).reshape(-1, 3)
    per_row = 70
    rows = -(-len(cols) // per_row)
    big = np.zeros((rows * PATCH, per_row * PATCH, 3), np.uint8)
    for i, c in enumerate(cols):
        r, q = divmod(i, per_row)
        big[r * PATCH:(r + 1) * PATCH, q * PATCH:(q + 1) * PATCH] = np.rint(c)
    idx = np.asarray(dither(Image.fromarray(big)))
    refl = reflectance(idx)
    o = (PATCH - INNER) // 2
    out = np.empty((len(cols), 3))
    for i in range(len(cols)):
        r, q = divmod(i, per_row)
        out[i] = refl[r * PATCH + o:r * PATCH + o + INNER, q * PATCH + o:q * PATCH + o + INNER].reshape(-1, 3).mean(0)
    return out.reshape(GRID, GRID, GRID, 3)


def _interp(grid, rgb):
    """Trilinear lookup of a (G,G,G,k) grid at rgb values 0-255."""
    g = grid.shape[0]
    x = np.clip(np.asarray(rgb, np.float64) / 255.0 * (g - 1), 0, g - 1 - 1e-9)
    i = np.floor(x).astype(int)
    f = x - i
    out = 0
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = (f[..., 0] if dr else 1 - f[..., 0]) * (f[..., 1] if dg else 1 - f[..., 1]) * (f[..., 2] if db else 1 - f[..., 2])
                out = out + w[..., None] * grid[i[..., 0] + dr, i[..., 1] + dg, i[..., 2] + db]
    return out


# ------------------------------------------------------------------- the table
def build(dither, lift=LIFT, out=None, white="panel"):
    """white="panel": hues are judged against each side's own paper (the panel's
    dithered paper and the plate's cream), so the panel's cool cast is ignored.
    white="true": hues are judged against neutral white on both sides, so the
    table also works against the panel's cool cast. The paper colour itself is
    left alone either way (the paper test sets its warmth)."""
    fwd_lin = forward_grid(dither)
    panel_white = _xyz(_interp(fwd_lin, PLATE_PAPER))  # the plate's paper, as the panel shows it
    plate_white = _xyz(_lin(PLATE_PAPER))
    if white == "true":
        d65 = _xyz(np.ones(3))
        panel_white = d65 * panel_white[1] / d65[1]
        plate_white = d65 * plate_white[1] / d65[1]
    fwd_lab = _lab(_xyz(fwd_lin), panel_white)

    v = np.linspace(0, 255, OUT_GRID)
    src = np.stack(np.meshgrid(v, v, v, indexing="ij"), -1).reshape(-1, 3)
    orig = _lab(_xyz(_lin(src)), plate_white)
    now = _lab(_xyz(_interp(fwd_lin, src)), panel_white)

    # Target: today's lightness and chroma, the plate's hue.
    c_now = np.hypot(now[:, 1], now[:, 2])
    c_orig = np.hypot(orig[:, 1], orig[:, 2])
    h_orig = np.arctan2(orig[:, 2], orig[:, 1])
    # Greys have no hue to keep, and black stays black: fade the correction in from chroma 6 to 16.
    w = np.clip((c_orig - 6) / 10, 0, 1)
    if white == "true":  # leave the plate's paper and colours near it as they are
        w = w * np.clip((np.linalg.norm(src - np.array(PLATE_PAPER), axis=1) - 12) / 20, 0, 1)
    w = w[:, None]
    # Dark colours: give back part of the plate's own lightness, so dark olive
    # and brown read as colour rather than near-black. Pale colours keep
    # Fugleramme's darkening, which is what lets pale plumage take ink.
    dark = np.clip((50 - now[:, 0]) / 20, 0, 1)
    L_t = now[:, 0] + lift * dark * w[:, 0] * np.clip(orig[:, 0] - now[:, 0], 0, None)
    tgt = np.stack([L_t, c_now * np.cos(h_orig), c_now * np.sin(h_orig)], -1)
    tgt[:, 1:] = now[:, 1:] + w * (tgt[:, 1:] - now[:, 1:])

    # Inverse: gradient steps on |F(x) - target|^2 + a pull back towards the start.
    x = src.copy()
    lam, h, step = 0.02, 2.0, 6.0
    def F(p):
        return _lab(_xyz(_interp(fwd_lin, p)), panel_white)
    for it in range(300):
        e = F(x) - tgt
        grad = np.zeros_like(x)
        for k in range(3):
            d = np.zeros(3); d[k] = h
            grad[:, k] = ((F(x + d) - F(x - d)) / (2 * h) * e).sum(1)
        grad += lam * (x - src)
        n = np.linalg.norm(grad, axis=1, keepdims=True) + 1e-9
        x = np.clip(x - step * grad / np.maximum(n, 1.0) * (0.995 ** it), 0, 255)
    before = np.linalg.norm(now - tgt, axis=1)
    after = np.linalg.norm(F(x) - tgt, axis=1)
    lut = x.reshape(OUT_GRID, OUT_GRID, OUT_GRID, 3).astype(np.float32)
    LUT_FILE.parent.mkdir(exist_ok=True)
    np.savez_compressed(out or LUT_FILE, lut=lut)
    return before, after, w[:, 0]


_LUT = None


def correct(page: Image.Image, lut_file=None) -> Image.Image:
    """Apply the table to a page before it is dithered."""
    global _LUT
    if lut_file is not None:
        _LUT = np.load(lut_file)["lut"].astype(np.float64)
    elif _LUT is None:
        _LUT = np.load(LUT_FILE)["lut"].astype(np.float64)
    rgb = np.asarray(page.convert("RGB"))
    out = np.empty_like(rgb)
    for top in range(0, rgb.shape[0], 64):
        out[top:top + 64] = np.clip(np.rint(_interp(_LUT, rgb[top:top + 64])), 0, 255)
    return Image.fromarray(out)


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    from fugleramme.render.dither import dither
    white = sys.argv[2] if len(sys.argv) > 2 else "panel"
    out = sys.argv[3] if len(sys.argv) > 3 else None
    b, a, w = build(dither, white=white, out=out)
    m = w > 0.5
    print("hue/target error (dE) on coloured grid points: before median %.1f p90 %.1f -> after median %.1f p90 %.1f"
          % (np.median(b[m]), np.percentile(b[m], 90), np.median(a[m]), np.percentile(a[m], 90)))
