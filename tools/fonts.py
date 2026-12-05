"""Cut the card's fonts down to the characters it can use.

The card embeds its fonts, so they are kept small: Latin and punctuation for
Geist and Maple Mono, kana plus every character of config.yml for the brush
face. Run this after adding new kanji to the config:

    uv run tools/fonts.py --google DIR --maple DIR
"""

import argparse
from pathlib import Path

import yaml
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "fonts"

LATIN = "".join(chr(c) for c in range(0x20, 0x7F))
LATIN += " °·×–—‘’“”…•→←↗★"
# Accented Latin and Cyrillic too, so a new link or line in another language
# builds in CI without this script (fonts that lack a letter just skip it).
LATIN += "№" + "".join(chr(c) for c in range(0xA0, 0x180)) + "".join(chr(c) for c in range(0x400, 0x460))
MONO_EXTRA = "▌●○◆─│▁▂▃▄▅▆▇█"
KANA = "".join(chr(c) for c in range(0x3041, 0x3097)) + "".join(chr(c) for c in range(0x30A1, 0x30FB))
KANA += "ー、。「」・"
LABELS_JP = "乗車券余白工房日誌葉書"  # Japanese printed on the pass, logbook and postcard
SEASONS = "春夏秋冬"  # the postcard stamp's kanji


def config_text() -> str:
    chars = set()

    def walk(node):
        if isinstance(node, str):
            chars.update(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8")))
    return "".join(sorted(chars))


def cut(source: Path, target: Path, text: str, axes: dict | None = None):
    font = TTFont(source, recalcTimestamp=False)
    if axes:
        font = instancer.instantiateVariableFont(font, axes)
    options = subset.Options()
    options.layout_features = ["kern", "liga", "calt", "palt", "ccmp", "locl", "mark", "mkmk"]
    options.name_IDs = ["*"]
    options.notdef_outline = True
    options.glyph_names = False
    options.flavor = None
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=text)
    subsetter.subset(font)
    font.flavor = None
    font.save(target)
    print(f"{target.name}: {len(font.getGlyphOrder())} glyphs, {target.stat().st_size // 1024} KB")


def build(google: Path, maple: Path):
    OUT.mkdir(exist_ok=True)
    words = config_text()
    cut(google / "geist/Geist[wght].ttf", OUT / "geist.ttf", LATIN + words)
    cut(maple / "maple-mono-400.woff2", OUT / "maple-400.ttf", LATIN + MONO_EXTRA + words)
    cut(maple / "maple-mono-600.woff2", OUT / "maple-600.ttf", LATIN + MONO_EXTRA + words)
    cut(google / "yujisyuku/YujiSyuku-Regular.ttf", OUT / "yuji.ttf", KANA + SEASONS + words)
    cut(google / "zenkakugothicnew/ZenKakuGothicNew-Bold.ttf", OUT / "gothic.ttf", KANA + LABELS_JP + words)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--google", type=Path, required=True)
    parser.add_argument("--maple", type=Path, required=True)
    args = parser.parse_args()
    build(args.google, args.maple)
