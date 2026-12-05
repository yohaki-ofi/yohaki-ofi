"""Wrap one piece of the profile (the pass, the logbook, the postcard, a tag) into an SVG."""

from . import log, postcard, tags, ticket
from .data import Numbers
from .kit import MID, NARROW, WIDE, Kit, Layout, embed_fonts, esc

__all__ = ["MID", "NARROW", "WIDE", "describe", "render", "render_tag"]


def word(count: int, one: str, many: str | None = None) -> str:
    return f"{count} {one if count == 1 else (many or one + 's')}"


def describe(config: dict, n: Numbers, piece: str = "ticket", shown: list | None = None) -> tuple[str, str]:
    c = config["identity"]
    if piece == "postcard":
        pc = config["postcard"]
        lines = " ".join(f"{line['label']}: {line['text']}" for line in pc["lines"])
        postscripts = " ".join(f"P.S. {quote['text']} — {quote['by']}." for quote in pc["ps"])
        return (f"{pc['greeting']}, {n.today:%-d %B %Y}",
                (f"A postcard from {c['name']}. Written {pc['written']:%-d %B %Y}. "
                 f"{lines} {postscripts} {pc['sent_from']}"))
    if piece == "log":
        bench = len([d for d in n.active if not n.opened or d >= n.opened])
        desc = (f"{word(n.year_total, 'contribution')} in {n.year}, "
                f"{word(n.repos, 'public repository', 'public repositories')}, "
                f"{word(n.stars, 'star')}, {word(n.followers, 'follower')}. "
                f"Streak {word(n.streak, 'day')}, longest {n.longest}. "
                f"{bench} of {word(n.day, 'day')} at the bench.")
        if len(n.languages) >= 2:
            desc += " Languages: " + ", ".join(f"{name} {round(share * 100)}%" for name, share in n.languages[:4] if share >= 0.01) + "."
        if shown:
            desc += " Work: " + ", ".join(r["name"] for r in shown) + "."
        return f"{c['name']}'s logbook", desc
    stack = ", ".join(config["ticket"]["carry_on"])
    title = f"{c['name']}, {c['line']}"
    desc = (f"Boarding pass for {c['name']}. {c['role']} Day {n.day} of the atelier, "
            f"status: {ticket.STATUS[n.status[1]].lower()}. Carry-on: {stack}.")
    return title, desc


BASE = """
*{box-sizing:border-box;margin:0;padding:0}
.page{position:relative;font-family:G,sans-serif}
.page>.obj,.obj{position:absolute}
"""

PIECES = {
    "ticket": (lambda kit, n, shown: ticket.ticket(kit, n), ticket.css),
    "log": (log.log, log.css),
    "postcard": (lambda kit, n, shown: postcard.postcard(kit, n), postcard.css),
}


def document(layout: Layout, markup: str, height: int, css: str, title: str, desc: str) -> str:
    """One self-contained SVG: the piece placed with room for its shadow, fonts inside."""
    total = layout.top + height + layout.bottom
    placed = f'<div class="obj" style="left:{layout.margin}px;top:{layout.top}px">{markup}</div>'
    css = BASE + css
    fonts = embed_fonts(placed + css)
    W = layout.width
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{total}" viewBox="0 0 {W} {total}" '
        f'role="img" aria-labelledby="t d"><title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
        f'<foreignObject width="{W}" height="{total}"><div xmlns="http://www.w3.org/1999/xhtml">'
        f"<style>{fonts}{css}</style>"
        f'<div class="page {layout.name}" style="width:{W}px;height:{total}px">{placed}</div>'
        f"</div></foreignObject></svg>\n"
    )


def render(config: dict, n: Numbers, layout: Layout, piece: str = "ticket", shown: list | None = None) -> str:
    kit = Kit(config, layout)
    make, style = PIECES[piece]
    markup, height = make(kit, n, shown or [])
    title, desc = describe(config, n, piece, shown)
    return document(layout, markup, height, style(kit), title, desc)


def render_tag(config: dict, link: dict, shelf: tags.Shelf, width: int, left: int, right: int) -> str:
    layout = tags.layout(shelf, width, left, right)
    kit = Kit(config, layout)
    markup, height = tags.tag(kit, link, shelf, width)
    return document(layout, markup, height, tags.css(kit), link["label"], f"{link['label']}: {link['handle']}")
