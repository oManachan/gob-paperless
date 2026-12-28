# Changelog

Version numbers follow MAJOR.MINOR.PATCH. While Gob is on 0.x, anything can
still change, including the settings.

## Unreleased

- **Website easier on the eyes.** The project page now has warm paper colours
  in light mode and soft charcoal in dark mode, following the reader's own
  setting (`_layouts/default.html`). The frame integration is unchanged.

## 0.2.2 (December 2026)

- **The panel measured.** The ink chart photographed in RAW on a real frame
  (`data/panel_measurement.json`). The panel's white is cooler and its blue
  and green brighter and bluer than paperlesspaper's published colours, and
  black dots spread into their neighbours (fine black-and-white patterns come
  out about a third darker than the inks alone predict).
- **New colour table built on those measurements**, including the dot spread
  (`tools/colour_lut.py`, `data/colour_lut_measured.npz`), plus a variant that
  judges colours against true white instead of the panel's own white
  (`data/colour_lut_measured_truewhite.npz`). The bird pages still use the old
  table (`data/colour_lut.npz`) until the frame test picks one.
- **Colour compare pages.** Robin, Goldfinch and Kingfisher, six versions side
  by side on one page so they share the same light: original, old table, new
  table, new table against true white, half strength, warm colours only.
  They replace 0.2.1's separate half-strength and warm-only pages.
- Corrected colour test pages and the paper test pages now use the new table.

## 0.2.1 (December 2026)

- **Settings show plain English.** The paperlesspaper app shows each option's
  value rather than its label, so the dropdowns showed things like
  "birdOfDay" and "erithacus-rubecula/corrected". The options are now
  readable sentences. Older short values still work.
- **Paper test pages.** The Robin and the Barn Owl on four paper warmths, from
  the current paper (about 4% yellow dots) to the warmest (about 20% yellow
  and 3% red), because on the real panel the page reads blue-grey rather
  than old paper.
- **Two gentler colour corrections to test.** Robin, Goldfinch and Kingfisher
  also at half strength (each colour moved halfway to its corrected version)
  and warm colours only (full correction for light oranges and reds such as
  breasts, everything else left as the original), because on the frame the
  full correction fixed orange breasts but dulled brown backs and blue wings.
- **Ink chart test page.** The six inks as solid blocks plus four mixes, for
  photographing the real panel and measuring its colours.

## 0.2.0 (December 2026)

- **Tall plates cropped.** Eight plates (Wren, Goldfinch, Brambling, Reed
  Bunting ×2, Siskin, Blue Tit, Chaffinch) cropped top and bottom so the birds
  are drawn bigger, more so in landscape. 14 pages changed.
- **Leaf frame test pages.** Six birds, plain and with a leaf frame, picked
  for having very little or lots of free space around the bird.
- **Seasonal plants test pages.** The Robin and the Long-eared Owl with each
  season's plants: spring blossom (blackthorn, cherry, hawthorn), summer
  leaves and rowan flowers, autumn berries (rowan, sloe, ivy flowers), and
  winter holly and ivy.
- Test page setting extended with the new pages.

## 0.1.0 (December 2026)

- First release: birds heard at BirdWeather station 5152 as Fugleramme
  plates, with a seasonal Irish bird of the day when it's quiet. Irish names
  first, English second. Portrait and landscape.
- Colour correction table, measured against the panel's six inks.
- Test page setting for comparing original and corrected colours on the frame.
