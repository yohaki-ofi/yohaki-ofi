"""Luggage tags: one per link, each its own image so the README can make it a link.

A tag carries what a tag always carries, a name and where to find its owner.
It is cut from the pass's stock: a vermilion stub with the eyelet and the
icon, a perforation, and the paper part with the words.

The tags hang in rows that start and end exactly where the pass does, at any
number of links: a row of three, two rows of two, three and two, and so on.
Each window width gets its own set of rows (see SHELVES), because a row is
made of separate images and GitHub only shrinks them one by one.
"""

from dataclasses import dataclass

from .emblem import star
from .icons import MARKS
from .kit import Kit, Layout, esc, f


@dataclass(frozen=True)
class Shelf:
    """How the tags hang at one window width."""
    name: str
    column: int     # the width a row fills
    edge: int       # room outside the first and last tag, as the pass has
    gap: int        # between two tags, across and down
    most: int       # tags in a row at most
    height: int     # of a tag
    stub: int       # its vermilion end
    widest: int     # a tag alone in its row stops growing here
    label: tuple    # font sizes to try for the name, largest first
    handle: tuple   # and for the handle
    top: int = 4    # room above; the rest of the gap and the shadow go below


SHELVES = {
    # from a 1280 px window up: the 846 px column, edges where the pass has them
    "wide": Shelf("wide", 846, 16, 18, 3, 74, 74, 400, (16, 15, 14), (11, 10.5, 10)),
    # 1160 to 1279 px: smaller laptop windows, still three full handles on one row
    "laptop": Shelf("laptop", 740, 12, 12, 3, 68, 62, 355, (15, 14, 13.5), (10.5, 10, 9.5)),
    # 880 to 1159 px: split-screen / tablet windows, matching the 556 px mid cards
    "mid": Shelf("mid", 556, 14, 14, 2, 68, 66, 360, (15, 14), (11, 10.5, 10)),
    # phones and narrow windows: one tag a row, at the narrow pass's width
    "narrow": Shelf("narrow", 360, 16, 12, 1, 62, 62, 328, (16, 15), (11.5, 11), top=2),
}


def rows(count: int, most: int = 3) -> list[int]:
    """How many tags go on each row: as even as possible, the fuller rows first."""
    if not count:
        return []
    lines = -(-count // most)
    base, extra = divmod(count, lines)
    return [base + 1] * extra + [base] * (lines - extra)


def plan(count: int, shelf: Shelf) -> list[tuple[int, int, int]]:
    """(tag width, room on the left, room on the right) for each tag in order.

    A full row adds up to the column exactly, so the next tag cannot squeeze
    in and starts a row of its own; the README needs no line breaks."""
    out = []
    for k in rows(count, shelf.most):
        room = shelf.column - 2 * shelf.edge - (k - 1) * shelf.gap
        if k == 1:
            w = min(room, shelf.widest)
            out.append((w, shelf.edge, shelf.edge))
            continue
        base, extra = divmod(room, k)
        for i in range(k):
            left = shelf.edge if i == 0 else shelf.gap // 2
            right = shelf.edge if i == k - 1 else shelf.gap - shelf.gap // 2
            out.append((base + (1 if i < extra else 0), left, right))
    return out


def layout(shelf: Shelf, width: int, left: int, right: int) -> Layout:
    bottom = shelf.gap - shelf.top
    return Layout(shelf.name, left + width + right, left, top=shelf.top, bottom=bottom, right=right)


DRAWN_MARKS = {
    "atelier": lambda ink, paper: (
        f'<path d="M21.26 1.68L21.31 4.84L20.77 5.88L20.44 6.21L19.91 6.54L18.55 7.23L17.73 7.79L17.37 7.89'
        f'L15.71 8.95L14.99 9.74L14.43 10.83L14.38 9.39L14.44 9.26L14.44 8.01L14.72 7.16L15.05 6.5L15.52 5.91'
        f'L16.31 5.18L17.4 4.62L18.09 4.13L18.39 4.03L19.51 3.23L20.2 2.61L20.5 2.44ZM2.71 1.75L3 1.81L4.36 3.17'
        f'L4.72 3.33L4.95 3.56L6.73 4.69L7.43 4.98L8.22 5.64L8.62 6.3L8.7 6.68L8.68 9.9L8.02 8.81L7.16 7.89'
        f'L4.89 6.73L4.16 6.27L3.3 5.48L2.84 4.69L2.69 4.18ZM11.09 5.05L13.25 5.03L13.32 5.1L13.4 14.26L13.5 14.26'
        f'L14.72 13.24L16.74 12.15L17.1 11.85L17.66 11.62L18.55 10.99L19.11 10.76L19.48 10.4L19.97 10.1L20.83 9.24'
        f'L21.19 8.68L21.24 11.7L20.77 12.68L19.97 13.4L19.11 13.87L18.62 14.03L17.66 14.66L17.3 14.76L16.41 15.32'
        f'L15.58 15.68L15.35 15.91L14.72 16.28L14 17L13.47 17.93L13.32 18.37L13.24 21.66L11.14 21.67L11.08 21.21'
        f'L11.08 15.73L11.01 15.6L10.99 13.24L10.13 13.8L9.44 14.1L6.93 15.55L6.24 16.11L5.68 16.41L5.18 16.9'
        f'L4.95 17L4.16 17.79L3.99 18.22L3.63 18.72L3.04 20.04L2.74 21.06L2.69 16.33L2.9 15.48L3.37 14.69L4.16 13.9'
        f'L11.06 9.97ZM8.65 15.68L8.68 21.66L6.52 21.67L6.45 21.61L6.47 17L7.2 16.47Z" fill="{paper}"/>'
        f'<path d="M15.38 16.41L17.35 16.92L18.26 17.07L19.97 18.06L20.77 18.92L21.31 20.15L21.43 22.45'
        f'L18.69 21.46L17.5 20.67L16.7 19.81L16.31 19.15L15.71 17.63Z" fill="#F0CFA0"/>'),
    "cup": lambda ink, paper: (
        f'<path d="M8.6 2.6c-1.1 1.3 1 2.2 0 3.6M12.4 2.6c-1.1 1.3 1 2.2 0 3.6" fill="none" stroke="{paper}" '
        f'stroke-width="1.5" stroke-linecap="round"/>'
        f'<path d="M3.6 8.6h13.2v3.6a6.6 6.6 0 0 1-13.2 0z" fill="{paper}"/>'
        f'<path d="M16.8 10.2h1.4a2.7 2.7 0 0 1 0 5.4h-2.2" fill="none" stroke="{paper}" stroke-width="1.6"/>'
        f'<path d="M3 21.2h16.4" stroke="{paper}" stroke-width="1.6" stroke-linecap="round"/>'
        f'<path d="M10.2 15.6l-2-1.9a1.2 1.2 0 0 1 2-1.3 1.2 1.2 0 0 1 2 1.3z" fill="{ink}"/>'),
    "star": lambda ink, paper: f'<path d="{star(12, 12, 7.4, 10.6)}" fill="{paper}"/>',
    "x": lambda ink, paper: (
        f'<path d="M3.6 3.2h5l11.8 17.6h-5z" fill="{paper}"/>'
        f'<path d="M19.6 3.4l-6.4 7.3M10.8 13.3l-6.4 7.3" stroke="{paper}" stroke-width="1.9" stroke-linecap="round"/>'),
    "bluesky": lambda ink, paper: (
        f'<path d="M12 10.6C10.3 7.2 6.6 3.1 4.2 3.2 2.4 3.3 2.6 5.6 3.1 7.7 3.6 9.8 5.3 11.3 8.1 11.6 5.3 12 3.6 13.6 '
        f'5.6 15.9 8.5 19.2 10.6 15.7 12 12.9 13.4 15.7 15.5 19.2 18.4 15.9 20.4 13.6 18.7 12 15.9 11.6 18.7 11.3 '
        f'20.4 9.8 20.9 7.7 21.4 5.6 21.6 3.3 19.8 3.2 17.4 3.1 13.7 7.2 12 10.6Z" fill="{paper}"/>'),
    "tiktok": lambda ink, paper: (
        f'<path d="M16.4 2.8h-3.3v12.1a2.9 2.9 0 1 1-2.9-2.9c.3 0 .6 0 .9.1V8.8a6.3 6.3 0 1 0 5.3 6.1V9a7.6 7.6 '
        f'0 0 0 4.4 1.4V7.1a4.4 4.4 0 0 1-4.4-4.3z" fill="{paper}"/>'),
    "polar": lambda ink, paper: (
        f'<path fill-rule="evenodd" d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zm2.2 3.2a5.8 5.8 0 1 1-4.4 10.7 '
        f'5.8 5.8 0 0 1 4.4-10.7z" fill="{paper}"/>'
        f'<circle cx="12" cy="12" r="2.3" fill="{paper}"/>'),
}


def glyph(link: dict, ink: str, paper: str) -> str:
    """The link's mark in white on a 24 unit grid; its first letter when it has none."""
    icon = link["icon"]
    if icon in DRAWN_MARKS:
        return DRAWN_MARKS[icon](ink, paper)
    if icon in MARKS:
        return f'<path d="{MARKS[icon]}" fill="{paper}"/>'
    return (f'<text x="12" y="18.4" text-anchor="middle" fill="{paper}" class="tg-letter">'
            f'{esc(link["label"][:1].upper())}</text>')


def outline(w: float, h: float, stub: float, hole: tuple[float, float]) -> str:
    """The tag: softly rounded cut corners at the eyelet end, round ones at the
    other, the eyelet's hole and the perforation between stub and paper."""
    c, r, b = round(h * 0.2), 10, 2.6
    s = 0.7071 * b  # bevel corner smoothing along the 45-degree chamfer
    hx, hy = hole
    hr = 4.5
    d = [
        (f"M{f(c + b)} 0L{f(w - r)} 0A{r} {r} 0 0 1 {f(w)} {r}"
        f"L{f(w)} {f(h - r)}A{r} {r} 0 0 1 {f(w - r)} {f(h)}"
        f"L{f(c + b)} {f(h)}Q{f(c)} {f(h)} {f(c - s)} {f(h - s)}"
        f"L{f(s)} {f(h - c + s)}Q0 {f(h - c)} 0 {f(h - c - b)}"
        f"L0 {f(c + b)}Q0 {f(c)} {f(s)} {f(c - s)}"
         f"L{f(c - s)} {f(s)}Q{f(c)} 0 {f(c + b)} 0Z"),
        f"M{f(hx - hr)} {f(hy)}a{hr} {hr} 0 1 0 {f(2 * hr)} 0a{hr} {hr} 0 1 0 {f(-2 * hr)} 0Z",
    ]
    holes = max(6, round((h - 16) / 6.6))
    for i in range(holes + 1):
        y = 8 + i * (h - 16) / holes
        d.append(f"M{f(stub - 1.3)} {f(y)}a1.3 1.3 0 1 0 2.6 0a1.3 1.3 0 1 0 -2.6 0Z")
    return "".join(d)


def fit(face, text: str, sizes: tuple, room: float) -> tuple[str, float]:
    """The largest size at which text fits, else the smallest size with an ellipsis."""
    for size in sizes:
        if face.width(text, size) <= room:
            return text, size
    size = sizes[-1]
    while text and face.width(text + "…", size) > room:
        text = text[:-1]
    return text.rstrip(" ./-_") + "…", size


def tag(kit: Kit, link: dict, shelf: Shelf, w: int) -> tuple[str, int]:
    p = kit.p
    h, stub = shelf.height, shelf.stub
    hx, hy = round(stub * 0.27), h / 2
    text_x = stub + (15 if stub >= 70 else 12)
    room = w - text_x - (28 if stub >= 66 else 22)
    label, label_size = fit(kit.g600, link["label"], shelf.label, room)
    handle, handle_size = fit(kit.mono, link["handle"], shelf.handle, room)
    lead = round(label_size * 1.25)
    block = lead + round(handle_size * 1.6)

    icon_x = (hx + 9 + stub) / 2  # midway between the eyelet and the perforation
    shape = outline(w, h, stub, (hx, hy))
    ax, ay = w - (21 if stub >= 66 else 16), hy - 4.5
    arrow = (f'<g transform="translate({f(ax)} {f(ay)})" fill="none" stroke="{p["ink_soft"]}" '
             f'stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" opacity=".52">'
             f'<path d="M1.5 7.5L7.5 1.5M3 1.5h4.5V6"/></g>')
    paint = (f'<svg xmlns="http://www.w3.org/2000/svg" class="tg-bg" width="{w}" height="{h}" '
             f'viewBox="0 0 {w} {h}">'
             f'<defs><clipPath id="tg-shape"><path clip-rule="evenodd" d="{shape}"/></clipPath>'
             f'<linearGradient id="tg-warm" x1="0" y1="0" x2="1" y2="1">'
             f'<stop offset="0" stop-color="{p["white"]}"/><stop offset="1" stop-color="{p["paper"]}"/>'
             f'</linearGradient>'
             f'<linearGradient id="tg-brass" x1="0" y1="0" x2="1" y2="1">'
             f'<stop offset="0" stop-color="#F0CFA0"/><stop offset=".5" stop-color="{p["gold"]}"/>'
             f'<stop offset="1" stop-color="#B57E43"/></linearGradient></defs>'
             f'<g clip-path="url(#tg-shape)"><rect width="{w}" height="{h}" fill="url(#tg-warm)"/>'
             f'<line x1="{stub}" y1="1" x2="{w}" y2="1" stroke="rgba(255,252,248,.75)" stroke-width="1.5"/>'
             f'<rect width="{stub}" height="{h}" fill="{p["vermilion"]}"/>'
             f'<line x1="{stub}" y1="6" x2="{stub}" y2="{h - 6}" stroke="rgba(36,21,15,.16)" stroke-width="1"/>'
             f'<path d="{shape}" fill="none" stroke="rgba(36,21,15,.13)" stroke-width="2"/></g>'
             f'<circle cx="{hx}" cy="{f(hy)}" r="6.1" fill="none" stroke="url(#tg-brass)" stroke-width="3.1"/>'
             f'<circle cx="{hx}" cy="{f(hy)}" r="7.7" fill="none" stroke="rgba(90,42,16,.45)" stroke-width=".65"/>'
             f'<circle cx="{hx}" cy="{f(hy)}" r="4.5" fill="none" stroke="rgba(90,42,16,.35)" stroke-width=".6"/>'
             f'<g transform="translate({f(icon_x - 12)} {f(hy - 12)})">'
             f'{glyph(link, p["vermilion"], p["white"])}</g>{arrow}</svg>')
    body = (f'{paint}<div class="tg-text" style="left:{text_x}px;top:{f(hy - block / 2)}px">'
            f'<b style="font-size:{label_size}px;line-height:{lead}px">{esc(label)}</b>'
            f'<span style="font-size:{handle_size}px">{esc(handle)}</span></div>')
    return f'<div class="tg" style="width:{w}px;height:{h}px">{body}</div>', h


def css(kit: Kit) -> str:
    p = kit.p
    return f"""
.tg{{position:relative;color:{p['ink']}}}
.tg>*{{position:absolute}}
.tg-bg{{left:0;top:0;filter:drop-shadow(0 1px 1px rgba(40,18,10,.22)) drop-shadow(0 4px 6px rgba(40,18,10,.16))}}
.tg-text b{{display:block;font-weight:600;font-family:G,sans-serif;letter-spacing:-.01em;white-space:nowrap}}
.tg-letter{{font:600 19px G,sans-serif}}
.tg-text span{{display:block;font-weight:400;font-family:M,monospace;line-height:1.6;color:{p['ink_soft']};white-space:nowrap}}
"""
