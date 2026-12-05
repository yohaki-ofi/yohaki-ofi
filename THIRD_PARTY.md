# Third-party resources

## Text fonts

The bundled fonts are reduced character subsets. The generator further subsets
and embeds them as WOFF2 in each SVG; it does not download fonts at render time.

| Files | Upstream | License copy |
| --- | --- | --- |
| `fonts/geist.ttf` | [Geist](https://github.com/vercel/geist-font) | `fonts/OFL-geist.txt` |
| `fonts/maple-400.ttf`, `fonts/maple-600.ttf` | [Maple Mono](https://github.com/subframe7536/maple-font) | `fonts/OFL-maplemono.txt` |
| `fonts/yuji.ttf` | [Yuji Syuku](https://github.com/Kinutafontfactory/Yuji) | `fonts/OFL-yujisyuku.txt` |
| `fonts/gothic.ttf` | [Zen Kaku Gothic New](https://github.com/googlefonts/zen-kakugothic) | `fonts/OFL-zenkakugothicnew.txt` |

All four families include their upstream SIL Open Font License 1.1 notices.
`tools/fonts.py` documents the character selection and weight instancing.

## Link marks

`card/icons.py` contains 36 outlines extracted by `tools/icons.py` from
JetBrains Mono Nerd Font 3.5.1. Every stored outline was compared with that source
on 2026-12-04. The extraction fits each glyph into a 24-unit square, flips the
font coordinate system and rounds coordinates; it does not include the full font.

| Glyph source | Marks | Attribution and license |
| --- | --- | --- |
| Font Awesome Free | All `fa-` entries in `tools/icons.py` | Fonticons, Inc.; [upstream terms](https://fontawesome.com/license/free), copied in `licenses/font-awesome.txt` |
| Material Design Icons | `devto` (`md-dev_to`), `matrix` (`md-matrix`) | Pictogrammers; `licenses/material-design-icons.txt` and `licenses/Apache-2.0.txt` |
| Font Logos | `codeberg` (`linux-codeberg`) | [Font Logos](https://github.com/lukas-w/font-logos); Unlicense in `licenses/font-logos.txt` |

The Font Awesome and Material Design license notices were taken from the
[Nerd Fonts 3.5.1 glyph sources](https://github.com/ryanoasis/nerd-fonts/tree/v3.5.1/src/glyphs).
Font Awesome distinguishes its icon and font distributions in its supplied terms.
Material Design also notes that individual redistributed marks can have separate
terms; brand names and logos remain subject to their respective owners' rights.
These links identify destinations and do not imply endorsement.

`card/tags.py` draws the atelier, cup, star and other marks listed in
`card/links.py:DRAWN` separately. They are not extracted by `tools/icons.py`.

The local preview avatar is profile artwork, not a bundled font or icon-library
asset. This document does not grant a separate reuse license for that artwork,
the profile identity or third-party trademarks.
