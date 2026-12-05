"""Measure text with the bundled fonts, so every block has a known height.

The card is HTML inside an SVG <foreignObject>, and an SVG needs its height
up front. Text is therefore shaped here with HarfBuzz using the very fonts
that are embedded in the card, and lines are broken in Python instead of by
the browser.
"""

from functools import cached_property, lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

SHORT_WORDS = {"a", "an", "the", "of", "to", "and", "or", "in", "on", "at", "for", "with", "by", "is"}


class MissingGlyph(ValueError):
    pass


class Face:
    def __init__(self, path: Path, weight: float | None = None):
        self.path = Path(path)
        data = self.path.read_bytes()
        self.tt = TTFont(self.path)
        self.cmap = self.tt.getBestCmap()
        self.upm = self.tt["head"].unitsPerEm
        self.font = hb.Font(hb.Face(data))
        if weight is not None and "fvar" in self.tt:
            self.font.set_variations({"wght": weight})

    def check(self, text: str):
        missing = sorted({c for c in text if not c.isspace() and ord(c) not in self.cmap})
        if missing:
            raise MissingGlyph(
                f"{self.path.name} has no glyph for {' '.join(missing)!r}; "
                "run `uv run tools/fonts.py` to rebuild the font subsets"
            )

    @cached_property
    def advance(self):
        return lru_cache(maxsize=4096)(self._advance)

    def _advance(self, text: str) -> float:
        """Width of text in em, without tracking."""
        if not text:
            return 0.0
        self.check(text)
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {})
        return sum(p.x_advance for p in buf.glyph_positions) / self.upm

    def width(self, text: str, size: float, tracking: float = 0.0) -> float:
        """Width in px at size, with CSS letter-spacing in em."""
        return (self.advance(text) + tracking * len(text)) * size


def wrap(face: Face, text: str, size: float, width: float, tracking: float = 0.0) -> list[str]:
    """Break text into lines no wider than width.

    Chooses the breaks with the least raggedness, avoids ending a line on a
    short function word, and keeps the last line from being much shorter.
    """
    words = text.split()
    n = len(words)
    if not n:
        return []

    def measure(i, j):
        return face.width(" ".join(words[i:j]), size, tracking)

    inf = float("inf")
    best = [0.0] + [inf] * n
    cut = [0] * (n + 1)
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            w = measure(i, j)
            if w > width and j - i > 1:
                break
            if j == n:
                cost = (max(0.0, 0.55 - w / width) * 3) ** 2 if i else 0.0
            else:
                cost = (max(0.0, width - w) / width) ** 2
                if words[j - 1].lower().strip(",.;:") in SHORT_WORDS:
                    cost += 4
            if best[i] + cost < best[j]:
                best[j], cut[j] = best[i] + cost, i
    lines, j = [], n
    while j > 0:
        lines.append(" ".join(words[cut[j]:j]))
        j = cut[j]
    return list(reversed(lines))


class Stack:
    """A CSS font stack: each character comes from the first face that has it."""

    def __init__(self, *faces: Face):
        self.faces = faces

    def check(self, text: str):
        missing = sorted({c for c in text if not c.isspace()
                          and not any(ord(c) in f.cmap for f in self.faces)})
        if missing:
            raise MissingGlyph(f"no bundled font has {' '.join(missing)!r}; "
                               "run `uv run tools/fonts.py` to rebuild the font subsets")

    def width(self, text: str, size: float, tracking: float = 0.0) -> float:
        self.check(text)
        total, run, face = 0.0, "", None
        for ch in text:
            owner = next((f for f in self.faces if ord(ch) in f.cmap), self.faces[0])
            if ch.isspace():
                owner = face or owner
            if owner is not face and run:
                total += face.width(run, size)
                run = ""
            face = owner
            run += ch
        if run:
            total += face.width(run, size)
        return total + tracking * len(text) * size
