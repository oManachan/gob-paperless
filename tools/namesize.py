"""Plate pages with the name at a chosen size (cap height in mm on the 7.3" panel),
built from Fugleramme's own pieces exactly as render_plate does, so the only
change is the name's size. Also finds, per plate and orientation, the largest
name that leaves the bird the same size it is at Fugleramme's default."""
import sys
from pathlib import Path
import os
# Fugleramme's src folder: the first argument of the calling script, or $FUGLERAMME_SRC
_src = sys.argv[1] if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir() else os.environ.get("FUGLERAMME_SRC", "")
if _src:
    sys.path.insert(0, _src)
from fugleramme.render import plate as P, fonts
from fugleramme.render.page import blank, fit, trim, stamp, label_px, _cap
from fugleramme.render.paper import PAD, process_sprite

MM_PER_PX = 7.3 * 25.4 / (800 ** 2 + 480 ** 2) ** 0.5  # ~0.199 mm per panel pixel
_CAP_RATIO = _cap(fonts.load(fonts.DEFAULT_FONT, 1000)) / 1000


def px_for_mm(mm: float) -> int:
    """Font size whose capitals stand `mm` tall on the panel."""
    return round(mm / MM_PER_PX / _CAP_RATIO)


def mm_for_px(px: int) -> float:
    return px * _CAP_RATIO * MM_PER_PX


DEFAULT_PX = round(label_px(480, 800, fonts.DEFAULT_LABEL_SIZE) * P._NAME_SCALE)


def layout(art_img, label, res, name_px):
    x0, y0, x1, y1 = P.effective_margin(P.NO_MARGIN).window(res)
    lines = P._fitted(label, "", name_px, fonts.DEFAULT_FONT, True, x1 - x0)
    caption = sum(m.height + g for m, g in lines)
    box = (x1 - x0, max(1, y1 - y0 - caption))
    return lines, caption, box, (x0, y0, x1, y1)


def bird_size(art_img, label, res, name_px):
    _, _, box, _ = layout(art_img, label, res, name_px)
    s = min(box[0] / art_img.width, box[1] / art_img.height)
    return round(art_img.width * s), round(art_img.height * s)


def max_px_same_bird(art_img, label, res, cap_px=400):
    """Largest name size at which the bird is no smaller than at the default."""
    base = bird_size(art_img, label, res, DEFAULT_PX)
    best = DEFAULT_PX
    for px in range(DEFAULT_PX, cap_px):
        if bird_size(art_img, label, res, px) >= base:
            best = px
        else:
            break
    return best


def render(art_img, label, res, name_px):
    canvas = blank(res, False)
    lines, caption, box, (x0, y0, x1, y1) = layout(art_img, label, res, name_px)
    art = fit(art_img, box)
    y = y0 + (y1 - y0 - art.height - caption) // 2
    origin = (x0 + (x1 - x0 - art.width) // 2 - PAD, y - PAD)
    proc = process_sprite(art, origin, textured=False)
    canvas.paste(proc, origin, proc)
    y += art.height
    for m, g in lines:
        y += g
        stamp(canvas, m, (x0 + (x1 - x0 - m.width) // 2, y), False)
        y += m.height
    return canvas


def load(path):
    return trim(path)
