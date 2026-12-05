"""Shared pieces: fonts (measured here, embedded in the SVG), escaping, layouts."""

import base64
import html
import io
import re
from dataclasses import dataclass
from functools import cached_property, lru_cache
from pathlib import Path

from fontTools import subset
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from .measure import Face, Stack

FONTS = Path(__file__).resolve().parent.parent / "fonts"
MONO = 0.6  # advance of Maple Mono, in em

# family name in CSS, file, weight range
EMBED = [
    ("G", "geist.ttf", "100 900"),
    ("M", "maple-400.ttf", "400"),
    ("M", "maple-600.ttf", "600"),
    ("B", "yuji.ttf", "400"),
    ("K", "gothic.ttf", "700"),
]


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def css_string(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\A ") + '"'


def f(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


@dataclass(frozen=True)
class Layout:
    name: str
    width: int     # document width, px
    margin: int    # room left and right of the piece for its shadow
    top: int = 6
    bottom: int = 30  # the shadow falls downwards
    right: int | None = None  # when the room on the right differs from the left

    @property
    def wide(self) -> bool:
        return self.name == "wide"

    @property
    def mid(self) -> bool:
        return self.name == "mid"

    @property
    def narrow(self) -> bool:
        return self.name == "narrow"

    @property
    def horizontal(self) -> bool:
        return self.name in ("wide", "mid")

    @property
    def inner(self) -> int:
        return self.width - self.margin - (self.margin if self.right is None else self.right)


# The README column is 846 px from 1280 up, ~558-680 on split-screen / laptop
# windows (880..1139), and stacked single-column on phones.
WIDE = Layout("wide", 846, 16)
MID = Layout("mid", 556, 14)
NARROW = Layout("narrow", 360, 16)


class Kit:
    """Everything a component needs: config, palette, layout and fonts."""

    def __init__(self, config: dict, layout: Layout):
        self.c = config
        self.p = config["palette"]
        self.L = layout

    @cached_property
    def g400(self):
        return Face(FONTS / "geist.ttf", 400)

    @cached_property
    def g500(self):
        return Face(FONTS / "geist.ttf", 500)

    @cached_property
    def g600(self):
        return Face(FONTS / "geist.ttf", 600)

    @cached_property
    def mono(self):
        return Face(FONTS / "maple-400.ttf")

    @cached_property
    def brush(self):
        return Face(FONTS / "yuji.ttf")

    @cached_property
    def gothic(self):
        return Face(FONTS / "gothic.ttf")

    def stack(self, *faces):
        return Stack(*faces)

    def mono_width(self, text: str, size: float, tracking: float = 0.0) -> float:
        self.mono.check(text)
        return len(text) * (MONO + tracking) * size

    def glyph_svg(self, face: Face, ch: str, box: float, pad: float, fill: str) -> str:
        """Render a single glyph as a centered vector <svg>, immune to engine line-height quirks."""
        face.check(ch)
        glyphs = face.tt.getGlyphSet()
        gname = face.cmap[ord(ch)]
        bounds = BoundsPen(glyphs)
        glyphs[gname].draw(bounds)
        x0, y0, x1, y1 = bounds.bounds
        scale = (box - 2 * pad) / max(x1 - x0, y1 - y0)
        dx = (box - (x1 - x0) * scale) / 2 - x0 * scale
        dy = (box - (y1 - y0) * scale) / 2 + y1 * scale
        pen = SVGPathPen(glyphs, ntos=f)
        glyphs[gname].draw(TransformPen(pen, (scale, 0, 0, -scale, dx, dy)))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(box)}" height="{f(box)}" '
                f'viewBox="0 0 {f(box)} {f(box)}" aria-label="{esc(ch)}">'
                f'<path d="{pen.getCommands()}" fill="{fill}"/></svg>')


@lru_cache(maxsize=512)
def woff2(path: Path, text: str) -> str:
    font = TTFont(path, recalcTimestamp=False)
    options = subset.Options()
    # Maple Mono's ligatures would turn "->" into an arrow and weigh more than
    # the letters; the card's mono text wants plain letters.
    plain = path.name.startswith("maple")
    options.layout_features = [] if plain else ["kern", "liga", "calt", "palt", "ccmp", "locl", "mark", "mkmk"]
    options.flavor = "woff2"
    options.notdef_outline = True
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=text)
    subsetter.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def embed_fonts(text: str) -> str:
    """@font-face rules for the families this document names, carrying only
    the characters it uses."""
    chars = "".join(sorted(set(text)))
    used = {family for family, _, _ in EMBED if re.search(rf"[\s:,]{family}\s*,", text)}
    bold_mono = bool(
        re.search(r"\{[^}]*(?:font:\s*600[^;}]*\bM\b|font-family:M\b[^}]*font-weight:600|font-weight:600[^}]*font-family:M\b)", text)
        or ('class="pm-type"' in text and 'font-weight="600"' in text)
        or ".sc-n.done{" in text
    )
    return "".join(
        f"@font-face{{font-family:{family};font-weight:{weight};"
        f"src:url(data:font/woff2;base64,{woff2(FONTS / file, chars)}) format('woff2')}}"
        for family, file, weight in EMBED
        if family in used and not (file == "maple-600.ttf" and not bold_mono)
    )


def mono_wrap(text: str, chars: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > chars:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + ([line] if line else [])
