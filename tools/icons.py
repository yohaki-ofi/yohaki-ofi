"""Copy brand marks out of a Nerd Font into card/icons.py.

The tags draw a link's mark on their stub. The marks come from Font Awesome
Free (CC BY 4.0, Fonticons Inc.) and Material Design Icons (Apache 2.0,
Pictogrammers) as shipped inside any Nerd Font, so the build itself needs no
icon font. Run it again only to add a mark:

    uv run tools/icons.py [--font PATH]
"""

import argparse
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONT = Path("/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf")
BOX, PAD = 24.0, 1.5  # marks are fitted into a 24 unit square, this far from its edges

# name used in config.yml -> glyph name in the Nerd Font
MARKS = {
    "github": "fa-github", "gitlab": "fa-gitlab", "codeberg": "linux-codeberg",
    "telegram": "fa-telegram", "reddit": "fa-reddit_alien", "discord": "fa-discord",
    "youtube": "fa-youtube_play", "twitch": "fa-twitch", "instagram": "fa-instagram",
    "mastodon": "fa-mastodon", "facebook": "fa-facebook_f", "vk": "fa-vk", "whatsapp": "fa-whatsapp",
    "linkedin": "fa-linkedin_in", "medium": "fa-medium", "devto": "md-dev_to",
    "patreon": "fa-patreon", "paypal": "fa-paypal",
    "behance": "fa-behance", "dribbble": "fa-dribbble", "figma": "fa-figma", "artstation": "fa-artstation",
    "deviantart": "fa-deviantart", "pinterest": "fa-pinterest_p", "codepen": "fa-codepen", "npm": "fa-npm",
    "itch": "fa-itch_io", "steam": "fa-steam_symbol",
    "spotify": "fa-spotify", "soundcloud": "fa-soundcloud", "bandcamp": "fa-bandcamp",
    "matrix": "md-matrix", "rss": "fa-rss", "mail": "fa-envelope", "web": "fa-globe", "link": "fa-link",
}


def fitted(font: TTFont, glyph: str) -> str:
    glyphs = font.getGlyphSet()
    bounds = BoundsPen(glyphs)
    glyphs[glyph].draw(bounds)
    x0, y0, x1, y1 = bounds.bounds
    scale = (BOX - 2 * PAD) / max(x1 - x0, y1 - y0)
    dx = (BOX - (x1 - x0) * scale) / 2 - x0 * scale
    dy = (BOX - (y1 - y0) * scale) / 2 + y1 * scale  # font y points up, SVG y down
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    glyphs[glyph].draw(TransformPen(pen, (scale, 0, 0, -scale, dx, dy)))
    return pen.getCommands()


def build(font_path: Path):
    font = TTFont(font_path)
    names = set(font.getGlyphOrder())
    lines = [
        '"""Brand marks on a 24 unit square, written by tools/icons.py; do not edit.',
        "",
        "Font Awesome Free by Fonticons, Inc. (CC BY 4.0, fontawesome.com/license/free),",
        "Material Design Icons by Pictogrammers (Apache 2.0), Codeberg from Font Logos",
        '(Unlicense), all as packed in Nerd Fonts."""',
        "",
        "MARKS = {",
    ]
    for name, glyph in MARKS.items():
        if glyph not in names:
            raise SystemExit(f"{font_path.name} has no glyph {glyph}")
        lines.append(f'    "{name}": "{fitted(font, glyph)}",')
    lines.append("}")
    (ROOT / "card/icons.py").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"card/icons.py: {len(MARKS)} marks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--font", type=Path, default=FONT)
    build(parser.parse_args().font)
