"""Render every bird page for the frame.

Portrait, one plate:  name 7 mm, Irish over English, set low with a short rule
                      above it and the paper shared evenly above, between and
                      below. A tall bird that fills the page keeps as much of its
                      size as it can; its name goes down to 5 mm at the least.
Portrait, two plates: the pair chosen in species.json "stack", name 6 mm under them.
Landscape:            name 7 mm in the empty paper low beside the bird (see sidelayout).

Colours go through the correction table (colour_lut.py), then pages are
dithered with Fugleramme's own dither and saved in paperlesspaper's
six device colours, so the frame shows them as they are.
Usage: python -I build_pages.py <fugleramme src> <artwork dir> <species.json> <out dir> [slug ...]"""
import json
import os
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw
import namesize as N
import sidelayout as S
from fugleramme.render import plate as P, fonts
from fugleramme.render.page import blank, fit, stamp
from fugleramme.render.paper import PAD, process_sprite
from fugleramme.render.dither import dither
from colour_lut import correct

art_dir, species_file, out = Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
only = set(sys.argv[5:])
out.mkdir(parents=True, exist_ok=True)
EDITS = Path(os.environ.get("GOB_EDITS", Path(__file__).resolve().parent.parent / "art_edits"))
# Fugleramme's ink order: black, white, yellow, red, blue, green -> device colours
DEVICE = [(0, 0, 0), (255, 255, 255), (255, 255, 0), (255, 0, 0), (0, 0, 255), (0, 255, 0)]
PORTRAIT, LANDSCAPE = (480, 800), (800, 480)
SINGLE_MM, STACK_MM, LAND_MM = 7.0, 6.0, 7.0
MIN_PX = N.px_for_mm(5.0)


def src(plate, orient=""):
    """The plate to draw: an edited copy if there is one. A plate can also have a
    landscape-only edit (name.landscape.webp), e.g. a tall branch cropped so the
    bird can be drawn bigger on a wide page."""
    name = Path(plate)
    if orient:
        e = EDITS / f"{name.stem}.{orient}{name.suffix}"
        if e.exists():
            return e
    e = EDITS / name.name
    return e if e.exists() else art_dir / "classic" / plate


def save(page, name):
    img = dither(correct(page))  # colour table first: see colour_lut.py
    img.putpalette([v for c in DEVICE for v in c] + [0, 0, 0] * (256 - len(DEVICE)))
    img.save(out / name)


def window(res):
    return P.effective_margin(P.NO_MARGIN).window(res)


def _lines(label, px, width):
    return P._fitted(label, "", px, fonts.DEFAULT_FONT, True, width)


def portrait_single(art, label):
    x0, y0, x1, y1 = window(PORTRAIT)
    W, H = x1 - x0, y1 - y0
    base = N.bird_size(art, label, PORTRAIT, N.DEFAULT_PX)[1] * 0.98
    px = N.px_for_mm(SINGLE_MM)
    while True:
        lines = _lines(label, px, W)
        cap = sum(m.height for m, _ in lines) + sum(g for _, g in lines[1:])
        rg, rh = round(px * 0.45), 2
        bird = fit(art, (W, H - cap - round(px * 0.5) - rh - rg))
        if bird.height >= base or px <= MIN_PX:
            break  # a tall bird that fills the page: name no smaller than 5 mm
        px -= 1
    c = blank(PORTRAIT, False)
    g = (H - bird.height - cap - rh - rg) // 3
    by = y0 + g
    o = (x0 + (W - bird.width) // 2 - PAD, by - PAD)
    pr = process_sprite(bird, o, textured=False)
    c.paste(pr, o, pr)
    cy = by + bird.height + g + rh + rg
    rw = round(W * 0.28)
    ImageDraw.Draw(c).rectangle([x0 + (W - rw) // 2, cy - rg - rh, x0 + (W + rw) // 2, cy - rg - 1], fill=(0, 0, 0))
    y = cy
    for k, (m, gap) in enumerate(lines):
        if k:
            y += gap
        stamp(c, m, (x0 + (W - m.width) // 2, y), False)
        y += m.height
    return c


def portrait_stack(arts, label):
    x0, y0, x1, y1 = window(PORTRAIT)
    W, H = x1 - x0, y1 - y0
    lines = _lines(label, N.px_for_mm(STACK_MM), W)
    cap = sum(m.height + g for m, g in lines)
    gap = round(0.04 * PORTRAIT[1])
    room = H - cap - gap
    arts = [fit(a, (W, room // 2)) for a in arts]
    c = blank(PORTRAIT, False)
    y = y0 + (H - (sum(a.height for a in arts) + gap + cap)) // 2
    for i, a in enumerate(arts):
        o = (x0 + (W - a.width) // 2 - PAD, y - PAD)
        pr = process_sprite(a, o, textured=False)
        c.paste(pr, o, pr)
        y += a.height + (gap if i == 0 else 0)
    for m, g in lines:
        y += g
        stamp(c, m, (x0 + (W - m.width) // 2, y), False)
        y += m.height
    return c


def landscape(art, ga, en):
    page, L = S.render(art, ga, en, LAND_MM)
    if page is None:  # the odd very long, low bird: name under it, Fugleramme's way
        page = N.render(art, f"{ga}\n{en}", LANDSCAPE, N.DEFAULT_PX)
    return page


species = json.loads(species_file.read_text(encoding="utf-8"))
for b in species:
    if only and b["id"] not in only:
        continue
    label = f'{b["ga"]}\n{b["en"]}'  # Irish first, as on Irish road signs
    arts = [N.load(src(p)) for p in b["plates"]]
    for i, a in enumerate(arts):
        save(portrait_single(a, label), f'{b["id"]}-{i}-p.png')
        wide = N.load(src(b["plates"][i], "landscape"))
        save(landscape(wide, b["ga"], b["en"]), f'{b["id"]}-{i}-l.png')
    if "stack" in b:
        save(portrait_stack([arts[i] for i in b["stack"]], label), f'{b["id"]}-stack-p.png')
    print(b["id"], len(arts), flush=True)
