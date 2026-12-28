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

## Why I made Gob

I love birds and I love technology, and when I saw
[Fugleramme](https://github.com/arnegiacomo/fugleramme) I wanted one straight
away. I still do, and I still plan to build one.

Pricing up the parts, I kept chasing a better microphone, a better screen, a
better everything, until it was more than I could afford and likely to sit on a
shelf unfinished. So I started looking for a way to get the same result without
a Raspberry Pi or a microphone. Public listening stations like BirdWeather
already hear the birds. I just needed something to show them on.

Then I found paperlesspaper: an open-source e-ink frame with an app that anyone
can point at an integration's address, no tech skills needed. That was it: old
plates of Irish birds, the birds actually being heard nearby, and nothing to
build or run at home.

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
| Test page | Temporary: one fixed page for comparing on the frame, original vs corrected colours, six versions side by side for three birds, plain vs a leaf frame, the four seasonal leaf frames, or four paper warmths |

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
- **Tall plates cropped.** Where a long branch or reed bed made the bird small,
  the plate is cropped top and bottom, more for landscape pages, with the cut
  ends faded into the paper (Wren, Goldfinch, Brambling, Reed Bunting, Siskin,
  Blue Tit, Chaffinch). The crops are listed in `tools/crop_plate.py`.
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
| `art_edits/` | Plates corrected to the Irish race, and tall plates cropped |
| `app/test/` | Test pages: eight birds in original and corrected colours (three also as six-version compare pages), six birds plain and with a leaf frame, the Robin and Long-eared Owl with each season's plants, and the Robin and Barn Owl on four paper warmths, and an ink chart |
| `data/colour_lut.npz` | The colour correction table |
| `tools/` | The page builder, colour table builder and plate-editing scripts (need a Fugleramme checkout) |

## Status

Built and verified against paperlesspaper's renderer. Testing on the physical
frame is in progress, including the colour correction and a leaf frame
whose plants change with the season (the Test page setting). Changes by
version: [`CHANGELOG.md`](CHANGELOG.md). Planned: more Irish species, and choosing any
BirdWeather station in Ireland.

## What's next

Gob is still being tested on a real frame. Once it's settled, I'd like to offer
it to paperlesspaper as an official integration, so anyone can pick it from the
app without pasting an address.

## Credits and licences

- **Code:** MIT, see [`LICENSE`](LICENSE).
- **Bird plates:** from [Fugleramme](https://github.com/arnegiacomo/fugleramme)
  by Arne Giacomo Munthe-Kaas, cut from public-domain plates by Gould,
  von Wright, Dresser and others. CC BY-SA 4.0. The rendered pages and the
  edited plates are released under the same licence. Per-plate sources:
  [`ATTRIBUTION.md`](ATTRIBUTION.md).
- **Leaf frame (test pages):** oak, hawthorn, birch, blackthorn, cherry, pine
  and juniper sprigs from Fugleramme's perch art, cut from public-domain plates
  in Palmstruch's *Svensk Botanik*, Michaux and Köhler. CC BY-SA 4.0. Ivy,
  holly, sloe and rowan cut from Thomé's *Flora von Deutschland, Österreich
  und der Schweiz* (1885, plates by Walther Müller), public domain; the cut-outs
  are released under CC BY-SA 4.0. Sources in `ATTRIBUTION.md`.
- **Page layout and dithering:** adapted from Fugleramme (MIT).
- **Bird detections:** [BirdWeather](https://app.birdweather.com) station 5152.
- **Integration runtime** (`app/paperless.*`): from paperlesspaper's
  `@paperlesspaper/openintegration`, copied in as its guide instructs.
- **Irish names:** the national bird list and BirdWatch Ireland.
