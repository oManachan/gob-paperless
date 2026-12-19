# Gob

**Irish birds on an e-ink frame, as hand-coloured 19th-century plates.**

*Gob* is Irish for a bird's beak. This is an integration for the
[paperlesspaper](https://paperlesspaper.de) OpenPaper 7, a 7.3" colour e-ink
picture frame. It shows the birds being heard right now at a public
[BirdWeather](https://app.birdweather.com) listening station in Dublin, drawn
as old natural-history plates with their names in Irish and English. When the
station is quiet or offline, it shows a seasonal Irish bird of the day instead.

There is no microphone, Raspberry Pi or server to run at home: the frame reads
the public station directly.

<p align="center">
  <img src="docs/robin-portrait.png" width="30%" alt="Robin, portrait">
  <img src="docs/robin-stacked.png" width="30%" alt="Robin, two plates stacked">
</p>
<p align="center">
  <img src="docs/robin-landscape.png" width="45%" alt="Robin, landscape">
  <img src="docs/heron-landscape.png" width="45%" alt="Grey Heron, landscape">
</p>

*Previews are coloured to match how the panel's six inks look on the glass.*

## What it does

- **Live birds.** Reads the station's species list for the last day (or week)
  and shows one heard bird at a time, either taking turns each hour or the most
  recent one.
- **Only real Irish birds.** Bird-call AI makes mistakes, so every species is
  checked against its status in Ireland. Birds that don't occur here are
  dropped, and each kept bird carries the months it is actually here, so a
  summer bird never appears in December.
- **Scarce-bird rule.** Uncommon birds, which are also the ones the AI most
  often gets wrong, need at least three detections before they are shown.
- **Never blank.** If the station is offline, slow (5-second timeout) or has
  heard nothing that passes the rules, the frame shows an Irish bird of the day
  that is in season, the same bird for everyone on that day, in Irish time.
- **Irish first.** Names are set Irish over English, as on Irish road signs,
  and large enough to read across a room (7 mm capitals).
- **Portrait or landscape.** The page picks its layout from the frame's shape.
  In landscape the name sits in the empty paper beside the bird, so the bird
  gets the full height of the page.
- **Two plates at once.** In portrait, 55 species can show two matching plates
  stacked. A setting chooses: alternate day by day, always stacked, or always
  one big plate.

## Settings

| Setting | Options |
| --- | --- |
| What to show | Birds heard at the station, or the Irish bird of the day only |
| Station | BirdWeather station ID (default 5152, Dublin) |
| Which heard bird | Take turns each hour, or the latest |
| Period | Last 24 hours, or last 7 days |
| Bird of the day | Once or twice a day |
| Portrait pages | Alternate, always two plates, or always one big plate |
| Colour test | Temporary: one fixed page in original or corrected colours, for comparing on the frame |

## How it works

```
BirdWeather API ──> render.html (in the frame's renderer)
                       │  filter: on the Irish list? in season? scarce → 3+ detections?
                       │  pick: take turns / latest, else seasonal bird of the day
                       └─> ./birds/<species>-<plate>-<p|l>.png   (pre-rendered page)
```

The pages are **rendered in advance**, not live. `tools/build_pages.py` lays
out every plate in both orientations using
[Fugleramme](https://github.com/arnegiacomo/fugleramme)'s own page pieces,
runs the colours through a correction table (below), dithers with
Fugleramme's dither, then saves each page in the frame's six exact ink colours. The
page tells paperlesspaper not to dither it again, so the frame shows the dot
pattern exactly as built.

That was **verified**: pages run through paperlesspaper's own renderer came
out pixel-for-pixel identical to the pre-rendered files, in both orientations.

## Decisions worth noting

- **Speckled buff paper, not white.** On a near-white page, white plumage
  turns to flat panel white and its edges vanish. Fugleramme's toned paper
  dithers into a fine stipple, so gulls, terns and the Barn Owl stay readable.
- **Plates corrected to Irish birds.** Many plates come from a Swedish book,
  and some Irish birds are a different race:
  - Greenland White-fronted Goose: bills recoloured orange (the plates show
    the pink-billed European race).
  - Long-tailed Tit: the black eye-band of the Irish race painted on.
  - Pied Wagtail, Bullfinch, Jay: only the plates that match Irish
    birds are used.
- **Colour correction, measured not guessed.** With only six inks, the dither
  pushes some hues off course: a robin's dark olive back came out brown.
  `tools/colour_lut.py` dithers a flat patch of every colour on a grid,
  measures what it really becomes on the glass, and builds a 3D lookup table
  that pre-adjusts each source colour so it lands on the plate's own hue.
  Lightness and colourfulness stay as Fugleramme sets them, greys and black are
  left alone, and dark colours get some of their lightness back. The source
  colours it feeds the dither look odd on a screen; on the panel they come out
  right. paperlesspaper's own processing was tested too: it kept the backs
  olive but turned the robin's breast yellow.
- **Name matching.** Scientific names change; a small alias table means a
  station using an older or newer name (e.g. *Corvus* / *Coloeus monedula*)
  still matches.
- **Names that fit.** The name size, line breaks and position are worked out
  per plate so a bird is never made smaller than on Fugleramme's own page.

## Repository

| Path | What |
| --- | --- |
| `app/` | The integration: `config.json`, `render.html`, `birds.json`, the pre-rendered pages and icon |
| `data/species.json` | The 96 species: names, months, scarce flag, plates, stacked pair, credits |
| `art_edits/` | Plates corrected to the Irish race |
| `app/test/` | Colour-test pages: eight birds in original and corrected colours |
| `data/colour_lut.npz` | The colour correction table |
| `tools/` | The page builder, colour table builder and plate-editing scripts (need a Fugleramme checkout) |

## Status

Built and verified against paperlesspaper's renderer. Testing on the physical
frame is in progress, including the colour correction (the Colour test
setting). Planned: more Irish species, and choosing any
BirdWeather station in Ireland.

## Credits and licences

- **Code:** MIT, see [`LICENSE`](LICENSE).
- **Bird plates:** from [Fugleramme](https://github.com/arnegiacomo/fugleramme)
  by Arne Giacomo Munthe-Kaas, cut from public-domain plates by Gould,
  von Wright, Dresser and others. CC BY-SA 4.0. The rendered pages and the
  edited plates are released under the same licence. Per-plate sources:
  [`ATTRIBUTION.md`](ATTRIBUTION.md).
- **Page layout and dithering:** adapted from Fugleramme (MIT).
- **Bird detections:** [BirdWeather](https://app.birdweather.com) station 5152.
- **Integration runtime** (`app/paperless.*`): from paperlesspaper's
  `@paperlesspaper/openintegration`, copied in as its guide instructs.
- **Irish names:** the national bird list and BirdWatch Ireland.
