"""The logbook: a page from the atelier's ring binder with the numbers.

Contributions this year, public repositories, stars and followers; the streak,
the longest one and the days at the bench since the first entry; a stamp card
with a stamp for each day with work. Languages and works join the page once
there is something to show: languages from two up, works from the first public
repository that is not this profile.
"""

from datetime import timedelta

from .data import Numbers
from .emblem import star
from .kit import Kit, esc, f
from .works import since

WEEKS = 5                                     # rows on the stamp card
SHADES = ("vermilion", "ink", "ink_mid", "gold")  # languages, in order of size
OTHER = "#CDB3A2"


def count(n: int) -> str:
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def days(n: int) -> str:
    return f"{n} {'day' if n == 1 else 'days'}"


def shorten(face, text: str, size: float, room: float) -> str:
    if face.width(text, size) <= room:
        return text
    while text and face.width(text + "…", size) > room:
        text = text[:-1]
    return text.rstrip(" ,.;:-") + "…"


def punch_positions(h: float, L) -> tuple[float, float, list[float]]:
    """(cx, radius, y_positions) for the binder holes, centered vertically."""
    cx, r, step = (22, 6.2, 82) if L.wide else (18, 5.4, 76) if L.mid else (13.5, 4.8, 72)
    n = max(2, int((h - 68) // step) + 1)
    first = (h - (n - 1) * step) / 2
    return cx, r, [first + i * step for i in range(n)]


def holes(h: float, L) -> str:
    """The binder's punched holes down the left edge, as cut-outs."""
    cx, r, ys = punch_positions(h, L)
    return "".join(f"M{f(cx - r)} {f(y)}a{r} {r} 0 1 0 {f(2 * r)} 0a{r} {r} 0 1 0 {f(-2 * r)} 0Z" for y in ys)


def hole_rings(h: float, L, colour: str) -> str:
    """Subtle reinforcement rings around each punched hole."""
    cx, r, ys = punch_positions(h, L)
    rr = r + 3.2
    return "".join(f'<circle cx="{f(cx)}" cy="{f(y)}" r="{f(rr)}" fill="none" stroke="{colour}" stroke-width="1" opacity=".75"/>'
                   for y in ys)


def page(w: float, h: float, r: float = 14) -> str:
    return (f"M{r} 0H{f(w - r)}A{r} {r} 0 0 1 {f(w)} {r}V{f(h - r)}A{r} {r} 0 0 1 {f(w - r)} {f(h)}"
            f"H{r}A{r} {r} 0 0 1 0 {f(h - r)}V{r}A{r} {r} 0 0 1 {r} 0Z")


def stamp_card(kit: Kit, n: Numbers, cell: float) -> tuple[str, float, float]:
    """A calendar of the last few weeks, Monday first, a stamp on each day with work."""
    p = kit.p
    monday = n.today - timedelta(days=n.today.weekday())
    first = monday - timedelta(weeks=WEEKS - 1)
    pad = 14 if cell >= 25 else 12
    gw, gh = 7 * cell, WEEKS * cell
    w = gw + 2 * pad
    y_week = pad + 16 + 8
    y_grid = y_week + 15
    h = y_grid + gh + pad - 3
    r = cell * 0.39
    num = round(cell * 0.38, 1)
    last = first + timedelta(days=7 * WEEKS - 1)
    months = f"{first:%b}" if first.month == last.month else f"{first:%b}–{last:%b}"

    marks = []
    for i in range(7 * WEEKS):
        d = first + timedelta(days=i)
        cx = pad + (i % 7 + 0.5) * cell
        cy = y_grid + (i // 7 + 0.5) * cell
        label = f'<text x="{f(cx)}" y="{f(cy + num * 0.36)}" class="sc-n{{}}">{d.day}</text>'
        if n.opened and d < n.opened:
            marks.append(label.format(" before"))
        elif d > n.today:
            marks.append(label.format(" later"))
        elif d in n.active:
            ring = (f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r + 2.6)}" class="sc-today"/>' if d == n.today else "")
            marks.append(f'{ring}<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{p["vermilion"]}"/>'
                         f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r - 2.1)}" class="sc-inner"/>'
                         + label.format(" done"))
        elif d == n.today:
            marks.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" class="sc-today"/>' + label.format(" now"))
        else:
            marks.append(label.format(" past") + f'<circle cx="{f(cx)}" cy="{f(cy + r * 0.72)}" r="1" class="sc-dot"/>')
    week = "".join(f'<text x="{f(pad + (i + 0.5) * cell)}" y="{y_week + 9}" class="sc-wd{" wknd" if i >= 5 else ""}">{c}</text>'
                   for i, c in enumerate("MTWTFSS"))
    rule = f'<line x1="{pad}" y1="{y_week - 3}" x2="{f(w - pad)}" y2="{y_week - 3}" stroke="{p["paper_line"]}" stroke-width="1"/>'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(w)}" height="{f(h)}" viewBox="0 0 {f(w)} {f(h)}" '
           f'style="--n:{num}px">{rule}{week}{"".join(marks)}</svg>')
    head = (f'<div class="sc-head" style="left:{pad}px;top:{pad - 2}px;width:{f(gw)}px">'
            f'<b>Stamp card</b><span>{esc(months)}</span></div>')
    return f'<div class="sc" style="width:{f(w)}px;height:{f(h)}px">{svg}{head}</div>', w, h


def cells(items: list[tuple[str, str]], cls: str) -> str:
    return "".join(f'<div class="{cls}"><span class="lbl">{esc(a)}</span><b>{esc(b)}</b></div>' for a, b in items)


def languages(kit: Kit, n: Numbers, width: float, wide: bool) -> tuple[str, int]:
    p = kit.p
    shown = [(name, share) for name, share in n.languages if share >= 0.01][: len(SHADES)]
    rest = 1 - sum(share for _, share in shown)
    parts = [(name, share, p[SHADES[i]]) for i, (name, share) in enumerate(shown)]
    if rest > 0.005:
        parts.append(("Other", rest, OTHER))
    gap = 2
    room = width - gap * (len(parts) - 1)
    bar, x = [], 0.0
    for _, share, colour in parts:
        seg = max(3.0, room * share)
        bar.append(f'<rect x="{f(x)}" width="{f(seg)}" height="8" fill="{colour}"/>')
        x += seg + gap
    def pct(share):
        return "<1%" if share < 0.01 else f"{round(share * 100)}%"
    legend = "".join(f'<span><i style="background:{colour}"></i>{esc(name)}<em>{esc(pct(share))}</em></span>'
                     for name, share, colour in parts)
    rows, used = 1, 0.0
    for name, share, _ in parts:
        item_width = 22 + kit.mono_width(name + pct(share), 11)
        if used and used + 18 + item_width > width:
            rows += 1
            used = 0.0
        used += (18 if used else 0) + item_width
    title = "Languages, by code in public repositories" if wide else "Languages, by code"
    html = (f'<span class="lbl">{title}</span>'
            f'<svg xmlns="http://www.w3.org/2000/svg" class="lg-bar" width="{f(width)}" height="8" '
            f'viewBox="0 0 {f(width)} 8"><clipPath id="lg-round"><rect width="{f(width)}" height="8" rx="4"/></clipPath>'
            f'<g clip-path="url(#lg-round)">{"".join(bar)}</g></svg><div class="lg-key">{legend}</div>')
    return html, 16 + 8 + 8 + 10 + rows * 16 + (rows - 1) * 4


def works(kit: Kit, n: Numbers, shown: list[dict], width: float, L) -> tuple[str, int]:
    login = kit.c["login"].lower()
    p = kit.p
    s_mark = (f'<svg xmlns="http://www.w3.org/2000/svg" class="wk-s" width="9" height="11" viewBox="0 0 10 12">'
              f'<path d="{star(5, 6, 4.2, 5.4)}" fill="{p["vermilion"]}"/></svg>')
    rows, total_h = [], 0
    if L.horizontal:
        head = '<div class="wk-head"><span class="lbl">Public works</span><span class="lbl">Language · Updated · Stars</span></div>'
        total_h = 20
        for repo in shown:
            owner = "" if repo.get("owner", login).lower() == login else repo["owner"] + "/"
            name = repo["name"]
            lang = repo.get("language") or ""
            when = since(repo.get("pushed", ""), n.today).removeprefix("updated ")
            stars = repo.get("stars", 0)
            meta_left = "  ·  ".join(x for x in (lang, when) if x)
            meta_html = (f'{esc(meta_left)}  ·  {s_mark}{stars}' if meta_left else f'{s_mark}{stars}')
            desc_raw = (repo.get("description") or "").strip()
            if desc_raw:
                desc = shorten(kit.g400, desc_raw, 13.5, width - 8)
                rows.append(
                    f'<div class="wk-entry two">'
                    f'<div class="wk-line"><span class="wk-title"><i>{esc(owner)}</i><b>{esc(name)}</b></span>'
                    f'<span class="wk-m">{meta_html}</span></div>'
                    f'<p class="wk-desc">{esc(desc)}</p></div>'
                )
                total_h += 54
            else:
                rows.append(
                    f'<div class="wk-entry one">'
                    f'<div class="wk-line"><span class="wk-title"><i>{esc(owner)}</i><b>{esc(name)}</b></span>'
                    f'<span class="wk-m">{meta_html}</span></div></div>'
                )
                total_h += 36
        return f'<div class="wk wide">{head}{"".join(rows)}</div>', total_h

    for repo in shown:
        stars = repo.get("stars", 0)
        star_w = kit.mono_width(str(stars), 11) + 14
        name = shorten(kit.g600, repo["name"], 14.5, width - star_w - 12)
        desc_raw = (repo.get("description") or "").strip()
        meta = " · ".join(x for x in (repo.get("language"), since(repo.get("pushed", ""), n.today).removeprefix("updated ")) if x)
        if desc_raw:
            desc = shorten(kit.g400, desc_raw, 13.5, width)
            rows.append(f'<div class="wk-card"><div class="wk-top"><b>{esc(name)}</b><span>{s_mark}{stars}</span></div>'
                        f'<p>{esc(desc)}</p><span class="wk-meta">{esc(meta)}</span></div>')
            total_h += 68
        else:
            rows.append(f'<div class="wk-card compact"><div class="wk-top"><b>{esc(name)}</b><span>{s_mark}{stars}</span></div>'
                        f'<span class="wk-meta">{esc(meta)}</span></div>')
            total_h += 48
    return f'<div class="wk narrow"><span class="lbl">Public works</span>{"".join(rows)}</div>', 16 + 4 + total_h - 8


def log(kit: Kit, n: Numbers, shown: list[dict]) -> tuple[str, int]:
    p, c, L = kit.p, kit.c["identity"], kit.L
    w = L.inner
    x0, pad = (68, 30) if L.wide else (52, 22) if L.mid else (42, 18)
    cw = w - x0 - pad
    margin_x = 44 if L.wide else 34 if L.mid else 28
    owner = c["name"]  # the numbers are the personal account's, so the logbook is too

    top = (f'<div class="lb-top" style="left:{x0}px;top:{20 if L.wide else 18}px;width:{cw}px">'
           f'<div class="brand"><svg xmlns="http://www.w3.org/2000/svg" width="14" height="18" viewBox="0 0 14 18">'
           f'<path d="{star(7, 9, 5, 8)}" fill="{p["vermilion"]}"/></svg>{esc(owner)}</div>'
           f'<div class="kind">{n.year} · Logbook<em>日誌</em></div></div>'
           f'<i class="rule" style="left:{x0}px;top:{54 if L.wide else 50}px;width:{cw}px"></i>')

    bench = len([d for d in n.active if not n.opened or d >= n.opened])
    big = [("Contributions", count(n.year_total)), ("Repositories", count(n.repos)),
           ("Stars", count(n.stars)), ("Followers", count(n.followers))]
    small = [("Streak", days(n.streak)), ("Longest streak", days(n.longest)),
             ("At the bench", f"{bench} of {days(n.day)}"),
             ("First entry", f"{n.opened:%-d %b %Y}" if n.opened else "")]

    parts = [top]
    if L.wide:
        card, sw, sh = stamp_card(kit, n, 27)
        y0 = 74
        sx = w - pad - sw
        left_w = sx - 32 - x0
        parts.append(f'<div class="obj" style="left:{f(sx)}px;top:{y0}px">{card}</div>')
        parts.append(f'<div class="lb-grid" style="left:{x0}px;top:{y0 + 18}px;width:{f(left_w)}px;'
                     f'height:{f(sh - 36)}px">{cells(big, "big")}<i class="rule span"></i>{cells(small, "small")}</div>')
        y = y0 + sh
    elif L.mid:
        card, sw, sh = stamp_card(kit, n, 22)
        y0 = 68
        sx = w - pad - sw
        left_w = sx - 20 - x0
        left_h = 2 * 48 + 10 + 24 + 2 * 34 + 8
        sc_top = y0 + max(0, round((left_h - sh) / 2))
        parts.append(f'<div class="obj" style="left:{f(sx)}px;top:{sc_top}px">{card}</div>')
        parts.append(f'<div class="lb-pair" style="left:{x0}px;top:{y0}px;width:{f(left_w)}px">{cells(big, "big")}</div>')
        yr = y0 + 2 * 48 + 10 + 12
        parts.append(f'<i class="rule" style="left:{x0}px;top:{yr}px;width:{f(left_w)}px"></i>')
        parts.append(f'<div class="lb-pair" style="left:{x0}px;top:{yr + 12}px;width:{f(left_w)}px">{cells(small, "small")}</div>')
        y = max(y0 + left_h, sc_top + sh)
    else:
        y0 = 68
        parts.append(f'<div class="lb-pair" style="left:{x0}px;top:{y0}px;width:{cw}px">{cells(big, "big")}</div>')
        y = y0 + 2 * 52 + 12 + 16
        parts.append(f'<i class="rule" style="left:{x0}px;top:{y}px;width:{cw}px"></i>')
        y += 14
        parts.append(f'<div class="lb-pair" style="left:{x0}px;top:{y}px;width:{cw}px">{cells(small, "small")}</div>')
        y += 2 * 36 + 10 + 18
        card, sw, sh = stamp_card(kit, n, (cw - 24) // 7)
        parts.append(f'<div class="obj" style="left:{f(x0 + (cw - sw) / 2)}px;top:{y}px">{card}</div>')
        y += sh

    extra = []
    if len(n.languages) >= 2:
        extra.append(languages(kit, n, cw, L.wide))
    if shown:
        extra.append(works(kit, n, shown, cw, L))
    for html, height in extra:
        y += 20
        parts.append(f'<i class="rule" style="left:{x0}px;top:{y}px;width:{cw}px"></i>')
        y += 16
        parts.append(f'<div class="lb-sec" style="left:{x0}px;top:{y}px;width:{cw}px">{html}</div>')
        y += height
    h = y + (26 if L.wide else 22)

    shape = f"{page(w, h)}{holes(h, L)}"
    paint = (f'<svg xmlns="http://www.w3.org/2000/svg" class="lb-bg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
             f'<defs><clipPath id="lb-shape"><path clip-rule="evenodd" d="{shape}"/></clipPath>'
             f'<radialGradient id="lb-warm" cx="{"86%" if L.horizontal else "80%"}" cy="0%" r="70%">'
             f'<stop offset="0" stop-color="{p["vermilion"]}" stop-opacity=".07"/>'
             f'<stop offset="1" stop-color="{p["vermilion"]}" stop-opacity="0"/></radialGradient></defs>'
             f'<g clip-path="url(#lb-shape)"><rect width="{w}" height="{h}" fill="{p["paper"]}"/>'
             f'<rect width="{w}" height="{h}" fill="url(#lb-warm)"/>'
             f'<line x1="0" y1="1" x2="{w}" y2="1" stroke="rgba(255,252,248,.7)" stroke-width="1.5"/>'
             f'{hole_rings(h, L, p["paper_line"])}'
             f'<rect x="{margin_x}" width="1" height="{h}" fill="{p["vermilion"]}" opacity=".36"/>'
             f'<path d="{shape}" fill="none" stroke="rgba(36,21,15,.13)" stroke-width="2"/></g></svg>')
    markup = paint + "".join(parts)
    return f'<div class="logbook {L.name}" style="width:{w}px;height:{h}px">{markup}</div>', h


def css(kit: Kit) -> str:
    p, L = kit.p, kit.L
    wide = L.wide
    return f"""
.logbook{{position:relative;filter:drop-shadow(0 1px 1px rgba(40,18,10,.22)) drop-shadow(0 8px 14px rgba(40,18,10,.18));color:{p['ink']}}}
.logbook>*{{position:absolute}}
.lb-bg{{left:0;top:0}}
.logbook .lbl{{display:block;font:400 11px/16px M,monospace;color:{p['ink_soft']};letter-spacing:.02em;white-space:nowrap}}
.logbook .rule{{height:1px;background:{p['paper_line']};box-shadow:0 1px 0 rgba(255,252,248,.55)}}
.lb-top{{display:flex;justify-content:space-between;align-items:center;height:22px}}
.brand{{display:flex;align-items:center;gap:8px;font:600 {14 if wide else 13}px/22px G,sans-serif;letter-spacing:-.005em}}
.kind{{font:400 {12 if wide else 11}px/22px M,monospace;color:{p['ink_soft']}}}
.kind em{{font:700 {12 if wide else 11.5}px/22px K,sans-serif;font-style:normal;margin-left:8px;color:{p['ink_mid']}}}
.lb-grid{{display:grid;grid-template-columns:repeat(4,1fr);grid-template-rows:auto 1fr auto;column-gap:0;align-content:space-between}}
.lb-grid>.big:not(:first-child),.lb-grid>.small:nth-child(n+7){{border-left:1px solid {p['paper_line']};padding-left:14px}}
.lb-grid .rule.span{{grid-column:1/-1;align-self:center;display:block}}
.lb-pair{{display:grid;grid-template-columns:1fr 1fr;row-gap:{12 if L.mid else 14}px;column-gap:0}}
.lb-pair>:nth-child(even){{border-left:1px solid {p['paper_line']};padding-left:14px}}
.big b{{display:block;font:600 {44 if wide else (32 if L.mid else 34)}px/{50 if wide else (34 if L.mid else 38)}px G,sans-serif;letter-spacing:-.035em;font-variant-numeric:tabular-nums}}
.small b{{display:block;font:600 {15 if wide else 14}px/{20 if wide else 18}px G,sans-serif;letter-spacing:-.01em;white-space:nowrap}}
.sc{{position:relative;border-radius:10px;background:{p['white']};box-shadow:0 0 0 1px {p['paper_line']},0 1px 2px rgba(40,18,10,.08)}}
.sc svg{{position:absolute;left:0;top:0}}
.sc-head{{position:absolute;display:flex;justify-content:space-between;align-items:baseline}}
.sc-head b{{font:600 {13 if wide else 12}px/18px G,sans-serif;letter-spacing:-.01em}}
.sc-head span{{font:400 {11 if wide else 10.5}px/18px M,monospace;color:{p['ink_soft']}}}
.sc-wd{{font:400 10px M,monospace;fill:{p['ink_soft']};text-anchor:middle}}
.sc-wd.wknd{{fill:{p['vermilion']};opacity:.65}}
.sc-n{{font-family:M,monospace;font-size:var(--n);text-anchor:middle;fill:{p['ink_mid']}}}
.sc-n.past{{fill:{p['ink']};opacity:.78}}
.sc-n.before{{fill:{p['ink_soft']};opacity:.35}}
.sc-n.later{{fill:{p['ink_soft']};opacity:.42}}
.sc-n.done{{fill:{p['white']};font-weight:600}}
.sc-n.now{{fill:{p['vermilion']};font-weight:600}}
.sc-dot{{fill:{p['paper_line']}}}
.sc-today{{fill:none;stroke:{p['vermilion']};stroke-width:1.4}}
.sc-inner{{fill:none;stroke:{p['white']};stroke-width:.8;opacity:.5}}
.lb-sec{{position:absolute}}
.lg-bar{{display:block;margin-top:8px}}
.lg-key{{display:flex;flex-wrap:wrap;gap:4px 18px;margin-top:10px;font:400 11px/16px M,monospace;color:{p['ink_mid']}}}
.lg-key span{{display:flex;align-items:center;gap:6px;white-space:nowrap}}
.lg-key i{{display:block;width:8px;height:8px;border-radius:2px}}
.lg-key em{{font-style:normal;color:{p['ink_soft']};margin-left:2px}}
.wk-head{{display:flex;justify-content:space-between;align-items:center;height:16px;margin-bottom:4px}}
.wk-entry{{border-top:1px solid {p['paper_line']};display:flex;flex-direction:column;justify-content:center}}
.wk-entry.two{{height:54px}}
.wk-entry.one{{height:36px}}
.wk-line{{display:flex;justify-content:space-between;align-items:baseline;gap:12px}}
.wk-title{{white-space:nowrap;overflow:hidden}}
.wk-title b{{font:600 14.5px/20px G,sans-serif;color:{p['ink']};letter-spacing:-.01em}}
.wk-title i{{font:400 12px/20px M,monospace;font-style:normal;color:{p['ink_soft']}}}
.wk-m{{display:inline-flex;align-items:center;gap:4px;font:400 11.5px/20px M,monospace;color:{p['ink_soft']};white-space:nowrap;flex:none}}
.wk-s{{display:inline-block;vertical-align:-1px;margin-right:3px}}
.wk-desc{{font:400 13.5px/19px G,sans-serif;color:{p['ink_mid']};white-space:nowrap;margin-top:2px}}
.wk-card{{height:60px;margin-top:8px;padding-top:8px;border-top:1px solid {p['paper_line']}}}
.wk-card.compact{{height:40px}}
.wk.narrow .lbl+.wk-card{{margin-top:4px}}
.wk-top{{display:flex;justify-content:space-between;align-items:center}}
.wk-top b{{font:600 14.5px/20px G,sans-serif;letter-spacing:-.01em;white-space:nowrap}}
.wk-top span,.wk-meta{{display:inline-flex;align-items:center;font:400 11px/16px M,monospace;color:{p['ink_soft']};white-space:nowrap}}
.wk-card p{{font:400 13.5px/18px G,sans-serif;color:{p['ink_mid']};white-space:nowrap}}
"""
