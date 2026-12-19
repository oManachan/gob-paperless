"""Landscape page with the name set low in the paper the bird leaves empty.

The bird is never smaller than on Fugleramme's own page (name underneath at its
default size). Within that, the name goes wherever there is clear paper big
enough for it: beside the bird, or in the empty corner over a long tail or under
a raised head. Order of preference: the name at the size asked for, then the
bigger bird, then a name close to the bird and level with it. A long name may be
broken onto two lines; it is set smaller only when nothing else fits."""
import sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import namesize as N
from fugleramme.render import plate as P, fonts
from fugleramme.render.page import blank, fit, stamp, text_mask, SECOND_LANGUAGE
from fugleramme.render.paper import PAD, process_sprite

RES = (800, 480)
MIN_MM = 5.0
STEP = 4  # search grid, px


def _balanced(words):
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        s = max(len(a), len(b))
        if best is None or s < best[0]:
            best = (s, a, b)
    return [best[1], best[2]]


def caption_variants(ga, en):
    g = _balanced(ga.split()) if " " in ga else [ga]
    e = _balanced(en.split()) if " " in en else [en]
    seen = []
    for v in ([ga], [en]), (g, [en]), ([ga], e), (g, e):
        if v not in seen:
            seen.append(v)
            yield v


def caption_mask(first, second, px):
    """Irish lines at `px`, English at Fugleramme's second-language share, centred."""
    big = fonts.load(fonts.DEFAULT_FONT, px)
    small = fonts.load(fonts.DEFAULT_FONT, max(1, round(px * SECOND_LANGUAGE)))
    masks = [text_mask(t, big, True) for t in first] + [text_mask(t, small, True) for t in second]
    gap, extra = round(px * 0.12), round(px * 0.15)
    w = max(m.width for m in masks)
    h = sum(m.height for m in masks) + gap * (len(masks) - 1) + extra
    out = Image.new("L", (w, h), 0)
    y = 0
    for k, m in enumerate(masks):
        if k == len(first):
            y += extra
        out.paste(m, ((w - m.width) // 2, y))
        y += m.height + gap
    return out


def _free(occupied, cw, ch):
    """Top-left corners (on the search grid) where a cw x ch box touches nothing."""
    ii = cv2.integral(occupied.astype(np.uint8))
    H, W = occupied.shape
    ys = np.arange(0, H - ch + 1, STEP)
    xs = np.arange(0, W - cw + 1, STEP)
    if len(ys) == 0 or len(xs) == 0:
        return None
    Y, X = np.meshgrid(ys, xs, indexing="ij")
    s = ii[Y + ch, X + cw] - ii[Y, X + cw] - ii[Y + ch, X] + ii[Y, X]
    ok = s == 0
    return Y[ok], X[ok]


def layout(art, ga, en, mm=7.0, floor=1.0):
    x0, y0, x1, y1 = P.effective_margin(P.NO_MARGIN).window(RES)
    W, H = x1 - x0, y1 - y0
    b0 = N.bird_size(art, f"{ga}\n{en}", RES, N.DEFAULT_PX)
    base = (b0[0], round(b0[1] * floor))
    tall = fit(art, (W, H))
    alpha_full = np.asarray(art.getchannel("A")) > 40
    best = None
    m = mm
    while m >= MIN_MM and (best is None or best["score"][0] == 2):
        px = N.px_for_mm(m)
        clear = round(px * 0.5) + PAD  # paper kept between bird (and its halo) and the name
        caps = [(v, caption_mask(*v, px)) for v in caption_variants(ga, en)]
        for scale in np.linspace(1.0, base[1] / tall.height, 6):
            bw, bh = round(tall.width * scale), round(tall.height * scale)
            if bh < base[1]:
                continue
            a = cv2.resize(alpha_full.astype(np.uint8), (bw, bh), interpolation=cv2.INTER_AREA) > 0
            for bx in sorted({int(v) for v in np.linspace(0, W - bw, 9)}):
                by = (H - bh) // 2
                occ = np.zeros((H, W), np.uint8)
                occ[by:by + bh, bx:bx + bw] = a
                occ = cv2.dilate(occ, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * clear + 1,) * 2))
                for v, cap in caps:
                    f = _free(occ, cap.width, cap.height)
                    if f is None or len(f[0]) == 0:
                        continue
                    ys, xs = f
                    # low on the page, close beside the bird: reads as its label without
                    # sitting up against its head or back
                    cx = xs + cap.width / 2
                    d = abs(cx - (bx + bw / 2)) / W + 1.6 * (H - (ys + cap.height)) / H
                    # rank the places: along the foot of the page first, then lower half
                    bottom = (ys + cap.height) / H
                    tier = np.where(bottom >= 0.85, 0, np.where(bottom >= 0.55, 1, 2))
                    t = int(tier.min())
                    d = np.where(tier == t, d, np.inf)
                    k = int(np.argmin(d))
                    lines = sum(map(len, v))
                    off = round(abs(bx + bw / 2 - W / 2) / W, 3)  # bird as near the middle as it can be
                    score = (t, -m, lines, -bh, off, float(d[k]))
                    if best is None or score < best["score"]:
                        best = dict(score=score, px=px, mm=m, cap=cap, bird=(bw, bh), bx=bx, by=by,
                                    cx=int(xs[k]), cy=int(ys[k]), base=base, lines=v, occ=occ)
        m -= 0.5
    if best is not None:
        _balance(best)
    return best


def _balance(L):
    """Centre the name in the run of clear paper it sits in, at its height, so it
    stands in the middle of the empty space rather than tucked against the bird."""
    cap, occ = L["cap"], L.pop("occ")
    ys, xs = _free(occ, cap.width, cap.height)
    row = np.sort(xs[ys == L["cy"]])
    if len(row) == 0:
        return
    breaks = np.where(np.diff(row) > STEP)[0]
    starts = np.concatenate(([0], breaks + 1))
    ends = np.concatenate((breaks, [len(row) - 1]))
    for a, b in zip(starts, ends):
        if row[a] <= L["cx"] <= row[b]:
            mid = (row[a] + row[b]) / 2
            L["cx"] = int(row[np.argmin(abs(row[a:b + 1] - mid)) + a])
            return


def render(art, ga, en, mm=7.0):
    L = None
    for floor in (1.0, 0.95, 0.9, 0.85):  # a very long, low bird may give up a little size
        L = layout(art, ga, en, mm, floor)
        if L is not None:
            break
    if L is None:
        return None, None
    x0, y0, x1, y1 = P.effective_margin(P.NO_MARGIN).window(RES)
    canvas = blank(RES, False)
    bird = art.resize(L["bird"], Image.Resampling.LANCZOS)
    # centre the bird and its name together, so the paper either side evens out
    W = x1 - x0
    bb = bird.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox() or (0, 0, *bird.size)
    gx0 = min(L["bx"] + bb[0], L["cx"])
    gx1 = max(L["bx"] + bb[2], L["cx"] + L["cap"].width)
    shift = int((W - gx0 - gx1) / 2)
    shift = max(-gx0, min(W - gx1, shift))
    L["bx"] += shift
    L["cx"] += shift
    origin = (x0 + L["bx"] - PAD, y0 + L["by"] - PAD)
    proc = process_sprite(bird, origin, textured=False)
    canvas.paste(proc, origin, proc)
    stamp(canvas, L["cap"], (x0 + L["cx"], y0 + L["cy"]), False)
    return canvas, L
