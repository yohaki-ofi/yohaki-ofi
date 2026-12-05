"""A postcard from the atelier: what is on the bench, a P.S. that changes every
few seconds, and a postmark with today's date and the day of the atelier.
"""

import math

from .data import Numbers
from .emblem import star
from .kit import Kit, esc, f
from .measure import wrap
from .ticket import mark

PS_SECONDS = 6  # each P.S. stays this long
SEASONS = "冬冬春春春夏夏夏秋秋秋冬"  # the stamp's kanji, by month


def season(day) -> str:
    return SEASONS[day.month - 1]


def waves(x0: float, x1: float, ys: list[float], amp: float = 2.4, length: float = 15) -> str:
    """The cancellation lines a postmark drags across the card."""
    if x1 - x0 < length:
        return ""
    half = length / 2
    count = int((x1 - x0) // half)
    out = []
    for y in ys:
        out.append(f"M{f(x0)} {f(y)}q{f(half / 2)} {f(-amp)} {f(half)} 0" + f"t{f(half)} 0" * (count - 1))
    return "".join(out)


def arc_chars(cx: float, cy: float, radius: float, text: str, top: bool, size: float, step_deg: float) -> str:
    """Place characters evenly along the top or bottom arc, immune to <textPath> engine differences."""
    out = []
    mid = (len(text) - 1) / 2
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        deg = (-90 + (i - mid) * step_deg) if top else (90 + (mid - i) * step_deg)
        rad = math.radians(deg)
        x, y = cx + radius * math.cos(rad), cy + radius * math.sin(rad)
        rot = (deg + 90) if top else (deg - 90)
        out.append(f'<text x="{f(x)}" y="{f(y)}" font-size="{f(size)}" text-anchor="middle" '
                   f'transform="rotate({f(rot)} {f(x)} {f(y)})">{esc(ch)}</text>')
    return "".join(out)


def postmark(kit: Kit, n: Numbers, r: float) -> str:
    p = kit.p
    s = 2 * r + 4
    c = s / 2
    day = f"{n.today:%d %b}".upper()
    ring_size = r * 0.19
    top_arc = arc_chars(c, c, r - 8.2, "· YHK ATELIER ·", True, ring_size, 7.6)
    bot_arc = arc_chars(c, c, r - 3.6, f"· DAY {n.day:03d} ·", False, ring_size, 8.2)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(s)}" height="{f(s)}" viewBox="0 0 {f(s)} {f(s)}">'
        f'<g fill="none" stroke="{p["ink"]}"><circle cx="{f(c)}" cy="{f(c)}" r="{f(r)}" stroke-width="1.45"/>'
        f'<circle cx="{f(c)}" cy="{f(c)}" r="{f(r - 11.8)}" stroke-width=".8"/></g>'
        f'<g fill="{p["ink"]}" class="pm-type" aria-label="YHK ATELIER · DAY {n.day:03d}">'
        f'{top_arc}{bot_arc}'
        f'<text x="{f(c)}" y="{f(c + 1)}" font-size="{f(r * 0.29)}" font-weight="600" text-anchor="middle">'
        f'{day}</text>'
        f'<text x="{f(c)}" y="{f(c + r * 0.29)}" font-size="{f(r * 0.21)}" text-anchor="middle">{n.today:%Y}</text>'
        f'</g></svg>'
    )


def stamp(kit: Kit, n: Numbers, w: float, h: float) -> str:
    """A stamp with perforated edges: the atelier's laurel on vermilion, and
    the season's kanji, so the stamp changes four times a year."""
    p = kit.p
    hole, step = 2.4, 7.2
    holes = []
    for x0, y0, x1, y1 in ((0, 0, w, 0), (0, h, w, h), (0, 0, 0, h), (w, 0, w, h)):
        length = max(x1 - x0, y1 - y0)
        count = round(length / step)
        for i in range(count + 1):
            t = i / count
            holes.append(f'<circle cx="{f(x0 + (x1 - x0) * t)}" cy="{f(y0 + (y1 - y0) * t)}" r="{hole}"/>')
    m = min(w, h) * 0.66
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="pc-stamp" width="{f(w)}" height="{f(h)}" '
        f'viewBox="0 0 {f(w)} {f(h)}"><defs><mask id="pc-perf"><rect width="{f(w)}" height="{f(h)}" fill="#fff"/>'
        f'<g fill="#000">{"".join(holes)}</g></mask></defs>'
        f'<g mask="url(#pc-perf)"><rect width="{f(w)}" height="{f(h)}" fill="{p["white"]}"/>'
        f'<rect x="6" y="6" width="{f(w - 12)}" height="{f(h - 12)}" fill="{p["vermilion"]}"/>'
        f'<g transform="translate({f((w - m) / 2)} {f((h - m) / 2 - 2)})">{mark(m, p["gold"], "s")}</g>'
        f'<text x="12" y="19.5" fill="{p["white"]}" class="st-yhk">YHK</text>'
        f'<text x="{f(w - 11.5)}" y="{f(h - 12.5)}" fill="{p["white"]}" text-anchor="end" class="st-seal">'
        f'{season(n.today)}</text></g></svg>'
    )


def rows(kit: Kit, width: float, inline_labels: bool) -> tuple[str, int]:
    """Now, on the side, and the P.S.: label and text."""
    pc = kit.c["postcard"]
    size, lead = (15, 22) if inline_labels else (14, 20)
    label_w = 96 if inline_labels else 0
    text_w = width - label_w
    out, y = [], 0
    gap = 14 if inline_labels else 12
    label_h = 0 if inline_labels else 18
    label_style = f' style="width:{label_w}px"' if inline_labels else ""

    for line in pc["lines"]:
        lines = wrap(kit.g400, line["text"], size, text_w)
        out.append(f'<div class="pc-row" style="top:{y}px;width:{f(width)}px">'
                   f'<span class="lbl"{label_style}>{esc(line["label"])}</span>'
                   f'<p style="width:{f(text_w)}px">{"<br/>".join(esc(x) for x in lines)}</p></div>')
        y += label_h + lead * len(lines) + gap

    if not pc["ps"]:
        return "".join(out), max(0, y - gap)

    quotes, tallest = [], 0
    for q in pc["ps"]:
        face = kit.stack(kit.g400, kit.gothic)
        lines = wrap(face, q["text"], size, text_w)
        tallest = max(tallest, lead * len(lines) + 20)
        quotes.append(f'<div class="pc-q"><p>{"<br/>".join(esc(x) for x in lines)}</p>'
                      f'<span class="by">— {esc(q["by"])}</span></div>')
    dots = ('<span class="ps-dots">' + "<i></i>" * len(pc["ps"]) + "</span>"
            if len(pc["ps"]) > 1 else "")
    ps_lbl = (f'<div class="ps-meta"{label_style}><span class="lbl">P.S.</span>'
              f'{dots}</div>')
    out.append(f'<div class="pc-row pc-ps" style="top:{y}px;width:{f(width)}px">'
               f'{ps_lbl}'
               f'<div class="pc-qs" style="width:{f(text_w)}px;height:{tallest}px">{"".join(quotes)}</div></div>')
    y += label_h + tallest
    return "".join(out), y


def card_shape(w: float, h: float, r: float = 14) -> str:
    return (f"M{r} 0H{f(w - r)}A{r} {r} 0 0 1 {f(w)} {r}V{f(h - r)}A{r} {r} 0 0 1 {f(w - r)} {f(h)}"
            f"H{r}A{r} {r} 0 0 1 0 {f(h - r)}V{r}A{r} {r} 0 0 1 {r} 0Z")


def postcard(kit: Kit, n: Numbers) -> tuple[str, int]:
    p, c, pc, L = kit.p, kit.c["identity"], kit.c["postcard"], kit.L
    w = L.inner
    pad = 30 if L.wide else 22 if L.mid else 20
    atelier = c["line"].removesuffix(" Line")
    hagaki = (f'<svg xmlns="http://www.w3.org/2000/svg" width="11" height="14" viewBox="0 0 14 18">'
              f'<path d="{star(7, 9, 5, 7.6)}" fill="{p["vermilion"]}"/></svg>'
              f'<span>{esc(pc["kind"]).upper()}</span><em>{esc(pc["kind_jp"])}</em>')

    if L.wide:
        left_w = 430
        divider = pad + left_w + 30
        right_x = divider + 30
        sw, sh = 94, 114
        sx, sy = w - pad - sw, 28
        r = 41
        pm = (sx - 18, sy + sh - 18)  # date sits cleanly on paper; right arc cancels the stamp
        y_kicker, y_greet = 26, 48
        greet_size = 27
        inline_labels = True
        head = f'<div class="pc-hagaki center" style="left:{divider - 90}px;top:17px;width:180px">{hagaki}</div>'
    elif L.mid:
        left_w = 276
        divider = pad + left_w + 20
        right_x = divider + 18
        sw, sh = 78, 96
        sx, sy = w - pad - sw, 24
        r = 33
        pm = (sx - 14, sy + sh - 14)
        y_kicker, y_greet = 22, 42
        greet_size = 21
        inline_labels = False
        head = f'<div class="pc-hagaki center" style="left:{divider - 80}px;top:15px;width:160px">{hagaki}</div>'
    else:
        left_w = w - 2 * pad
        sw, sh = 76, 94
        sx, sy = w - pad - sw, 22
        r = 32
        pm = (sx - 14, sy + sh - 14)
        y_kicker = 22
        y_greet = sy + sh + 24
        greet_size = 22
        inline_labels = False
        head = f'<div class="pc-hagaki" style="left:{pad}px;top:20px">{hagaki}</div>'

    kicker = (f'<div class="pc-kicker" style="left:{pad}px;top:{y_kicker}px">{esc(atelier)}</div>'
              if L.horizontal else "")
    greet_room = left_w - (80 if L.wide else 74)
    greet_lines = wrap(kit.g600, pc["greeting"], greet_size, greet_room, -0.02)
    greet = (f'<div class="pc-greet" style="left:{pad}px;top:{y_greet}px;width:{left_w}px;font-size:{greet_size}px">'
             f'{"<br/>".join(esc(x) for x in greet_lines)}<em>{esc(pc["greeting_jp"])}</em></div>')
    y_rows = y_greet + round(greet_size * 1.3) * len(greet_lines) + (18 if L.wide else 15)
    body, rows_h = rows(kit, left_w, inline_labels)
    y_sig = y_rows + rows_h + (12 if L.wide else 14)
    sig_x = pad + (96 if inline_labels else 0)
    written = pc["written"]
    seal_svg = kit.glyph_svg(kit.brush, c["seal"], 22, 3.2, p["white"])
    sign = (f'<div class="pc-sign" style="left:{sig_x}px;top:{y_sig}px">{esc(c["name"])}'
            f'<span class="seal">{seal_svg}</span>'
            f'<span class="when">{written:%-d %b %Y}</span></div>')
    y_sent = y_sig + 30 + (14 if L.wide else 12)
    sent_lines = wrap(kit.mono, pc["sent_from"], 11, left_w)
    sent = (f'<div class="pc-sent" style="left:{pad}px;top:{y_sent}px;width:{left_w}px">'
            f'{"<br/>".join(esc(x) for x in sent_lines)}</div>')
    left_end = y_sent + 16 * len(sent_lines)

    pm_size = 2 * r + 4
    wave_ys = [pm[1] + d for d in (-12, -4, 4, 12)]
    wave_x0 = right_x if L.horizontal else pad
    wave_path = waves(wave_x0, pm[0] - r - 3, wave_ys)
    lines_svg = (f'<svg xmlns="http://www.w3.org/2000/svg" class="pc-waves" width="{w}" height="{f(pm[1] + 24)}" '
                 f'viewBox="0 0 {w} {f(pm[1] + 24)}"><path d="{wave_path}" '
                 f'fill="none" stroke="{p["ink"]}" stroke-width="1.15" stroke-linecap="round"/></svg>'
                 if wave_path else "")
    guide = (f'<svg xmlns="http://www.w3.org/2000/svg" class="pc-guide" style="left:{sx + 2}px;top:{sy - 2}px" '
             f'width="{sw}" height="{sh}" viewBox="0 0 {sw} {sh}">'
             f'<rect x="3" y="3" width="{sw - 6}" height="{sh - 6}" rx="2" fill="none" '
             f'stroke="{p["paper_line"]}" stroke-width="1" stroke-dasharray="3 2.5"/></svg>')
    post = (f'{guide}'
            f'<div class="pc-stampbox" style="left:{sx}px;top:{sy}px">{stamp(kit, n, sw, sh)}</div>'
            f'<div class="pc-cancel" style="left:0;top:0;width:{w}px;height:{{CH}}px;'
            f'transform-origin:{f(pm[0])}px {f(pm[1])}px">'
            + (f'<div class="pc-mark" style="left:0;top:0">{lines_svg}</div>' if lines_svg else "")
            + f'<div class="pc-mark pm" style="left:{f(pm[0] - pm_size / 2)}px;top:{f(pm[1] - pm_size / 2)}px">'
              f'{postmark(kit, n, r)}</div></div>')

    extra = ""
    right_end = 0
    if L.horizontal:
        to = pc["to"]
        to_step = 36 if L.wide else 32
        line_ys = [left_end + 2 - to_step * (len(to) - 1 - i) for i in range(len(to))]
        spine_top = 46 if L.wide else 42
        extra = (f'<i class="rule v" style="left:{divider}px;top:{spine_top}px;height:{{H}}px"></i>' +
                 "".join(f'<i class="rule" style="left:{right_x}px;top:{y}px;width:{w - pad - right_x}px"></i>'
                         for y in line_ys) +
                 "".join(f'<div class="pc-to" style="left:{right_x + 2}px;top:{y - 25}px">{esc(t)}</div>'
                         for y, t in zip(line_ys, to)))
        right_end = line_ys[-1]

    h = max(left_end, right_end) + (28 if L.wide else 22)
    post = post.replace("{CH}", str(h))
    if L.horizontal:
        spine_top = 46 if L.wide else 42
        extra = extra.replace("{H}", str(h - spine_top - (28 if L.wide else 22)))
    shape = card_shape(w, h, 14)
    paint = (f'<svg xmlns="http://www.w3.org/2000/svg" class="pc-bg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
             f'<defs><clipPath id="pc-shape"><path d="{shape}"/></clipPath>'
             f'<radialGradient id="pc-warm" cx="{"84%" if L.horizontal else "78%"}" cy="0%" r="70%">'
             f'<stop offset="0" stop-color="{p["vermilion"]}" stop-opacity=".07"/>'
             f'<stop offset="1" stop-color="{p["vermilion"]}" stop-opacity="0"/></radialGradient></defs>'
             f'<g clip-path="url(#pc-shape)"><rect width="{w}" height="{h}" fill="{p["paper"]}"/>'
             f'<rect width="{w}" height="{h}" fill="url(#pc-warm)"/>'
             f'<line x1="0" y1="1" x2="{w}" y2="1" stroke="rgba(255,252,248,.7)" stroke-width="1.5"/>'
             f'<path d="{shape}" fill="none" stroke="rgba(36,21,15,.13)" stroke-width="2"/></g></svg>')
    rows_box = f'<div class="pc-rows" style="left:{pad}px;top:{y_rows}px;width:{left_w}px">{body}</div>'
    markup = paint + head + kicker + extra + post + greet + rows_box + sign + sent
    return f'<div class="postcard {L.name}" style="width:{w}px;height:{h}px">{markup}</div>', h


def css(kit: Kit) -> str:
    p, L = kit.p, kit.L
    wide = L.wide
    inline_labels = L.wide
    count = len(kit.c["postcard"]["ps"])
    period = max(1, count) * PS_SECONDS
    share = 100 / max(1, count)
    fade = 0.6 / period * 100
    delays = "".join(
        f".pc-q:nth-child({i + 1}),.ps-dots i:nth-child({i + 1}){{animation-delay:{f(i * PS_SECONDS - 0.6)}s}}"
        for i in range(count)
    )
    rotation = f"""
@keyframes ps{{0%{{opacity:0;transform:translateY(3px)}}{f(fade)}%{{opacity:1;transform:none}}{f(share - fade)}%{{opacity:1;transform:none}}{f(share)}%{{opacity:0}}100%{{opacity:0}}}}
@keyframes psdot{{0%,{f(share)}%{{background:{p['vermilion']}}}{f(share + 0.1)}%,100%{{background:{p['paper_line']}}}}}
@media (prefers-reduced-motion:no-preference){{
  .pc-q{{opacity:0;animation:ps {period}s linear infinite}}
  .ps-dots i{{background:{p['paper_line']};animation:psdot {period}s linear infinite}}{delays}
}}
""" if count > 1 else ""
    return f"""
.postcard{{position:relative;filter:drop-shadow(0 1px 1px rgba(40,18,10,.22)) drop-shadow(0 8px 14px rgba(40,18,10,.18));color:{p['ink']}}}
.postcard>*{{position:absolute}}
.pc-bg{{left:0;top:0}}
.postcard .lbl{{display:block;font:400 11px/16px M,monospace;color:{p['ink_soft']};letter-spacing:.02em}}
.postcard .rule{{height:1px;background:{p['paper_line']};box-shadow:0 1px 0 rgba(255,252,248,.55)}}
.postcard .rule.v{{width:1px;height:auto;box-shadow:1px 0 0 rgba(255,252,248,.55)}}
.pc-hagaki{{display:flex;align-items:center;gap:6px;font:400 11px/18px M,monospace;color:{p['ink_soft']};letter-spacing:.08em}}
.pc-hagaki.center{{justify-content:center}}
.pc-hagaki em{{font:700 12px/18px K,sans-serif;font-style:normal;color:{p['ink_mid']};letter-spacing:.04em;margin-left:2px}}
.pc-kicker{{font:400 11px/16px M,monospace;color:{p['ink_soft']};letter-spacing:.02em}}
.pc-greet{{font-family:G,sans-serif;font-weight:600;line-height:1.28;letter-spacing:-.02em}}
.pc-greet em{{font:400 {17 if wide else 15}px/1 B,serif;font-style:normal;color:{p['vermilion']};margin-left:{10 if wide else 8}px;letter-spacing:.04em;white-space:nowrap}}
.pc-rows{{position:absolute}}
.pc-row{{position:absolute;left:0;display:flex;{'' if inline_labels else 'flex-direction:column;'}}}
.pc-row .lbl{{flex:none;line-height:{22 if inline_labels else 18}px}}
.ps-meta{{flex:none;display:flex;{'flex-direction:column;gap:5px;' if inline_labels else 'align-items:center;gap:8px;'}}}
.ps-dots{{display:inline-flex;gap:4px;align-items:center}}
.ps-dots i{{display:block;width:4px;height:4px;border-radius:50%;background:{p['paper_line']}}}
.ps-dots i:first-child{{background:{p['vermilion']}}}
.pc-row p{{font:400 {15 if inline_labels else 14}px/{22 if inline_labels else 20}px G,K,sans-serif;color:{p['ink']}}}
.pc-qs{{position:relative}}
.pc-q{{position:absolute;left:0;top:0;opacity:0}}
.pc-q:first-child{{opacity:1}}
.pc-q p{{color:{p['ink_mid']}}}
.pc-q .by{{display:block;font:400 11px/16px M,monospace;color:{p['ink_soft']};margin-top:3px}}
.pc-sign{{display:flex;align-items:center;gap:8px;font:600 {22 if wide else 20}px/30px G,sans-serif;letter-spacing:-.03em}}
.seal{{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:5px;
  background:{p['vermilion']};margin-top:3px;letter-spacing:0}}
.seal svg{{display:block}}
.pc-sign .when{{font:400 11px/16px M,monospace;color:{p['ink_soft']};letter-spacing:.02em;margin:5px 0 0 6px}}
.pc-sent{{font:400 11px/16px M,monospace;color:{p['ink_soft']}}}
.pc-to{{font:500 {15.5 if wide else 14}px/22px G,sans-serif;color:{p['ink_mid']};letter-spacing:-.01em;white-space:nowrap}}
.pc-guide{{position:absolute}}
.pc-stampbox{{transform:rotate(-1.6deg)}}
.pc-stamp{{display:block;filter:drop-shadow(0 1px 2px rgba(40,18,10,.30))}}
.st-yhk{{font:600 9px G,sans-serif;letter-spacing:.06em}}
.st-seal{{font:400 15px B,serif}}
.pc-cancel{{position:absolute;transform:rotate(-3.6deg)}}
.pc-cancel>*{{position:absolute}}
.pc-mark{{opacity:.68}}
.pc-mark svg{{display:block}}
.pm-type{{font-family:M,monospace}}
{rotation}
"""
