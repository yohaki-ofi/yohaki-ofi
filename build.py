"""Build the profile from config.yml and stats.json: the pass, the logbook and
the postcard at three widths, a luggage tag per link for each window
width, and the README that puts them in order.

    uv run build.py            # render from stats.json
    uv run build.py --fetch    # refresh stats.json from GitHub first (needs GH_TOKEN)
    uv run build.py --check    # fail if the committed files are stale
    uv run build.py --date 2026-12-01   # render as if it were that day
    uv run build.py --out DIR  # write a preview with relative image paths
"""

import argparse
import hashlib
import sys
from datetime import date
from pathlib import Path

import yaml

from card import data, links, tags, works
from card.config import validate
from card.page import MID, NARROW, WIDE, describe, render, render_tag

ROOT = Path(__file__).resolve().parent
STATS = ROOT / "stats.json"
RAW = "https://raw.githubusercontent.com/{login}/{login}/main/assets/{name}?v={token}"
SECTIONS = ("ticket", "links", "log", "postcard")
GENERATED = ("ticket-", "log-", "postcard-", "tag-", "work-")  # asset prefixes the build owns
STALE_NOTE = 60  # days after which the build reminds you the postcard is old

PICTURE = """<div align="center"><picture>
  <source media="(max-width: 879px)" srcset="{narrow}">
  <source media="(max-width: 1159px)" srcset="{mid}">
  <img src="{wide}" alt="{alt}">
</picture></div>"""


def load_config(path: Path = ROOT / "config.yml") -> dict:
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    return validate(config)


def numbers(config: dict, stats: dict, today: date) -> data.Numbers:
    opened = date.fromisoformat(str(config["identity"]["opened"]))
    return data.numbers(stats, config["login"], opened, today)


def render_all(config: dict, today: date, stats: dict | None = None, *, local_assets: bool = False) -> dict[str, str]:
    stats = data.load(STATS) if stats is None else stats
    n = numbers(config, stats, today)
    shown = works.pick(stats.get("repos", []), config["login"], config.get("works", {}))
    files = {}
    for piece in ("ticket", "log", "postcard"):
        files[f"assets/{piece}-wide.svg"] = render(config, n, WIDE, piece, shown)
        files[f"assets/{piece}-mid.svg"] = render(config, n, MID, piece, shown)
        files[f"assets/{piece}-narrow.svg"] = render(config, n, NARROW, piece, shown)
    found = links.resolve_all(config.get("links", []))
    for shelf in tags.SHELVES.values():
        for link, (width, left, right) in zip(found, tags.plan(len(found), shelf)):
            files[f"assets/tag-{link['slug']}-{shelf.name}.svg"] = render_tag(config, link, shelf, width, left, right)
    files["README.md"] = readme(config, files, n, found, shown, local_assets=local_assets)
    return files


def readme(config: dict, files: dict, n: data.Numbers, found: list[dict], shown: list[dict],
           *, local_assets: bool = False) -> str:
    login = config["login"]

    def url(name: str) -> str:
        if local_assets:
            return f"assets/{name}"
        token = hashlib.sha256(files[f"assets/{name}"].encode()).hexdigest()[:10]
        return RAW.format(login=login, name=name, token=token)

    def alt(text: str) -> str:
        return text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")

    def picture(piece: str) -> str:
        title, desc = describe(config, n, piece, shown)
        return PICTURE.format(narrow=url(f"{piece}-narrow.svg"), mid=url(f"{piece}-mid.svg"),
                              wide=url(f"{piece}-wide.svg"), alt=alt(f"{title}. {desc}"))

    def tag(link: dict, first: bool) -> str:
        """A tag for each window width; the rows come from the widths alone, so
        nothing may stand between two tags, not even a space: the line breaks
        sit inside the opening <a ...> tags where HTML5 allows whitespace."""
        s = link["slug"]
        open_a = '<a href="' if first else '<a\n  href="'
        return (f'{open_a}{alt(link["url"])}"><picture>'
                f'<source media="(max-width: 879px)" srcset="{url(f"tag-{s}-narrow.svg")}">'
                f'<source media="(max-width: 1159px)" srcset="{url(f"tag-{s}-mid.svg")}">'
                f'<source media="(max-width: 1279px)" srcset="{url(f"tag-{s}-laptop.svg")}">'
                f'<img src="{url(f"tag-{s}-wide.svg")}" align="top" alt="{alt(link["label"] + ": " + link["handle"])}">'
                f'</picture></a>')

    parts = {
        "ticket": picture("ticket"),
        "log": picture("log"),
        "postcard": picture("postcard"),
        "links": ('<p align="center">' + "".join(tag(link, i == 0) for i, link in enumerate(found)) + "\n</p>") if found else "",
    }
    order = config.get("sections", list(SECTIONS))
    unknown = set(order) - set(SECTIONS)
    if unknown:
        raise SystemExit(f"config.yml sections: unknown {', '.join(sorted(unknown))}; use {', '.join(SECTIONS)}")
    body = "\n\n".join(parts[s] for s in order if parts[s])
    return "<!-- Built by build.py from config.yml; edit those, not this file. -->\n" + body + "\n"


def notes(config: dict, today: date, stats: dict | None = None) -> list[str]:
    """Gentle reminders printed after a build; they never fail it."""
    out = []
    if stats is not None:
        fetched = stats.get("fetched")
        if not fetched:
            out.append("snapshot has no fetch date; live numbers are not verified")
        elif (today - date.fromisoformat(fetched)).days > 1:
            out.append(f"GitHub snapshot is from {fetched}; use --fetch to refresh numbers")
    written = config.get("postcard", {}).get("written")
    if written and (today - written).days > STALE_NOTE:
        out.append(f"the postcard was written {(today - written).days} days ago; "
                   "a new Now line and postcard.written would keep it honest")
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build the Yohaki profile.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fetch", action="store_true", help="refresh stats.json from GitHub")
    mode.add_argument("--check", action="store_true", help="read-only check for stale generated files")
    parser.add_argument("--date", type=date.fromisoformat, help="render as of this day")
    parser.add_argument("--out", type=Path, default=ROOT, help="write a local preview elsewhere (default: the repository)")
    parser.add_argument("--config", type=Path, default=ROOT / "config.yml")
    parser.add_argument("--stats", type=Path, default=STATS)
    args = parser.parse_args(argv)

    config = load_config(args.config)
    today = args.date or data.today_in(config["timezone"])
    stats = data.fetch(config["login"], config.get("orgs", []), today) if args.fetch else data.load(args.stats)
    out = args.out
    files = render_all(config, today, stats, local_assets=out.resolve() != ROOT)
    stale = [path for path, text in files.items()
             if not (out / path).exists() or (out / path).read_text(encoding="utf-8") != text]
    # pieces the build made before and no longer makes: a link or a work that left
    gone = [path for path in (out / "assets").glob("*.svg")
            if path.name.startswith(GENERATED) and f"assets/{path.name}" not in files] \
        if (out / "assets").exists() else []
    if args.check:
        if stale or gone:
            names = stale + [f"assets/{p.name}" for p in gone]
            print("stale:", ", ".join(names), "- run `uv run build.py`", file=sys.stderr)
            return 1
        print("up to date")
        return 0
    (out / "assets").mkdir(parents=True, exist_ok=True)
    for path in stale:
        (out / path).write_text(files[path], encoding="utf-8")
    for path in gone:
        path.unlink()
        print(f"assets/{path.name}: removed")
    if args.fetch:
        snapshot = args.stats if out.resolve() == ROOT else out / "stats.json"
        data.save(snapshot, stats)
    for path, text in files.items():
        print(f"{path}: {len(text.encode()) // 1024} KB{' (updated)' if path in stale else ''}")
    for note in notes(config, today, stats):
        print("note:", note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
