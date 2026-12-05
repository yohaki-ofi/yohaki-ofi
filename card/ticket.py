"""The boarding pass: who travels, from where to where, and today's numbers.

The stub's barcode is the last 30 days: a tall bar for a day with work.
"""

from .data import Numbers
from .emblem import branch, star
from .kit import Kit, esc, f
from .measure import wrap


def outline(w: float, h: float, r: float, cut: tuple[str, float], nr: float = 11,
            step: float = 8, hole: float = 1.6) -> str:
    """Card outline with half-round notches at the perforation and its holes.

    cut: ("x", position) for a vertical perforation, ("y", position) for a
    horizontal one. Use with fill-rule / clip-rule evenodd.
    """
    axis, at = cut
    d = [f"M{f(r)} 0"]
    if axis == "x":
        d.append(f"L{f(at - nr)} 0A{f(nr)} {f(nr)} 0 0 0 {f(at + nr)} 0")
    d.append(f"L{f(w - r)} 0A{f(r)} {f(r)} 0 0 1 {f(w)} {f(r)}")
    if axis == "y":
        d.append(f"L{f(w)} {f(at - nr)}A{f(nr)} {f(nr)} 0 0 0 {f(w)} {f(at + nr)}")
    d.append(f"L{f(w)} {f(h - r)}A{f(r)} {f(r)} 0 0 1 {f(w - r)} {f(h)}")
    if axis == "x":
        d.append(f"L{f(at + nr)} {f(h)}A{f(nr)} {f(nr)} 0 0 0 {f(at - nr)} {f(h)}")
    d.append(f"L{f(r)} {f(h)}A{f(r)} {f(r)} 0 0 1 0 {f(h - r)}")
    if axis == "y":
        d.append(f"L0 {f(at + nr)}A{f(nr)} {f(nr)} 0 0 0 0 {f(at - nr)}")
    d.append(f"L0 {f(r)}A{f(r)} {f(r)} 0 0 1 {f(r)} 0Z")
    # perforation holes as little circles
    length = (h if axis == "x" else w) - 2 * (nr + 10)
    count = int(length // step)
    for i in range(count + 1):
        t = nr + 10 + i * length / count
        cx, cy = (at, t) if axis == "x" else (t, at)
        d.append(f"M{f(cx - hole)} {f(cy)}a{f(hole)} {f(hole)} 0 1 0 {f(2 * hole)} 0"
                 f"a{f(hole)} {f(hole)} 0 1 0 {f(-2 * hole)} 0Z")
    return "".join(d)


def mark(size: float, colour: str, uid: str) -> str:
    """The emblem without its disc: star and laurel, for printing on the stub."""
    c = size / 2
    r = size * 0.36
    gid = f"mk-{uid}"
    stem_l, leaves_l = branch(c, c, r, 100, 236, 8, r * 0.36)
    stem_r, leaves_r = branch(c, c, r, 80, -56, 8, r * 0.36)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(size)}" height="{f(size)}" '
            f'viewBox="0 0 {f(size)} {f(size)}">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="#F2D29E"/><stop offset=".52" stop-color="{colour}"/>'
            f'<stop offset="1" stop-color="#B57E43"/></linearGradient></defs>'
            f'<g fill="none" stroke="url(#{gid})" stroke-width="{f(size * 0.012)}" stroke-linecap="round">'
            f'<path d="{stem_l}"/><path d="{stem_r}"/></g>'
            f'<g fill="url(#{gid})"><path d="{leaves_l}"/><path d="{leaves_r}"/>'
            f'<path d="{star(c, c - r * 0.06, r * 0.42, r * 0.62)}"/></g></svg>')


def barcode(n: Numbers, width: float, height: float, gold: str) -> str:
    bars = len(n.spark)
    gap = 1.5 if width < 150 else 1.6
    bw = (width - gap * (bars - 1)) / bars
    top = max([c for _, c in n.spark] + [1])
    total_h = height + 7
    out = []
    for i, (d, count) in enumerate(n.spark):
        x = i * (bw + gap)
        cx = x + bw / 2
        today_bar = i == bars - 1
        if count:
            h = height * (0.62 + 0.38 * count / top)
            w = bw
            fill_attr = f' fill="{gold}"' if today_bar else ""
            opacity = 1
        elif today_bar:
            h = height * 0.44
            w = max(1.3, bw * 0.56)
            x += (bw - w) / 2
            fill_attr = f' fill="{gold}"'
            opacity = 0.88
        else:
            h = height * 0.34
            w = max(1.0, bw * 0.42)
            x += (bw - w) / 2
            fill_attr = ""
            opacity = 0.52
        out.append(f'<rect x="{f(x)}" y="{f(height - h)}" width="{f(w)}" height="{f(h)}" '
                   f'rx="{f(min(w, 2) / 2)}"{fill_attr} opacity="{opacity}"/>')
        if today_bar:
            out.append(f'<path d="M{f(cx)} {f(height + 2)}l2.4 4.2h-4.8z" fill="{gold}"/>')
        elif d.weekday() == 0:
            out.append(f'<circle cx="{f(cx)}" cy="{f(height + 4.2)}" r="1" opacity=".42"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="barcode" width="{f(width)}" height="{f(total_h)}" '
            f'viewBox="0 0 {f(width)} {f(total_h)}" fill="currentColor">{"".join(out)}</svg>')


STATUS = {2: "At the bench", 1: "Nearby", 0: "Away"}  # from the last day with work


def fields(kit: Kit, n: Numbers) -> list[tuple[str, str]]:
    """What the pass says about today; the numbers themselves are in the logbook."""
    t = kit.c["ticket"]
    return [
        ("Date", f"{n.today:%-d %b %Y}"),
        ("Day", f"{n.day:03d}"),
        ("Status", STATUS[n.status[1]]),
        ("Seat", t["seat"]),
    ]


def carry_on(kit: Kit, width: float) -> tuple[str, int]:
    """The stack I reach for, as small equal-weight tags of hand luggage."""
    rows, row, used = [], [], 0.0
    for tool in kit.c["ticket"]["carry_on"]:
        w = kit.mono_width(tool, 12) + 28
        if row and used + 6 + w > width:
            rows.append(row)
            row, used = [], 0.0
        row.append(tool)
        used += (6 if len(row) > 1 else 0) + w
    if row:
        rows.append(row)
    tags = "".join('<div class="tags">' + "".join(
        f'<span class="tag"><i></i>{esc(t)}</span>' for t in r) + "</div>" for r in rows)
    return (f'<div class="carry"><span class="lbl">Carry-on</span>{tags}</div>',
            16 + 4 + len(rows) * 24 + (len(rows) - 1) * 6)


def route(kit: Kit, width: float, size: float) -> str:
    t, p = kit.c["ticket"], kit.p
    dest = (f'<svg xmlns="http://www.w3.org/2000/svg" class="node dest" width="10" height="14" viewBox="0 0 10 14">'
            f'<path d="{star(5, 7, 4.2, 5.8)}" fill="{p["vermilion"]}"/></svg>')
    track = (f'<div class="track"><i class="node orig"></i>'
             f'<svg xmlns="http://www.w3.org/2000/svg" class="rail" width="100%" height="14" '
             f'preserveAspectRatio="none" viewBox="0 0 100 14">'
             f'<line x1="0" y1="7" x2="100" y2="7" stroke="{p["ink_soft"]}" stroke-width="1.2" '
             f'stroke-dasharray="2 3" vector-effect="non-scaling-stroke"/></svg>'
             f'{dest}<i class="runner"></i></div>')
    return (f'<div class="route" style="width:{f(width)}px">'
            f'<div class="stop"><span class="lbl">From</span><b style="font-size:{size}px">{esc(t["from"]["en"])}'
            f'<em>{esc(t["from"]["jp"])}</em></b></div>{track}'
            f'<div class="stop to"><span class="lbl">To</span><b style="font-size:{size}px">{esc(t["to"]["en"])}'
            f'<em>{esc(t["to"]["jp"])}</em></b></div></div>')


def ticket(kit: Kit, n: Numbers) -> tuple[str, int]:
    p, c, t, L = kit.p, kit.c["identity"], kit.c["ticket"], kit.L
    w = L.inner
    brand = (f'<div class="brand"><svg xmlns="http://www.w3.org/2000/svg" width="14" height="18" viewBox="0 0 14 18">'
             f'<path d="{star(7, 9, 5, 8)}" fill="{p["vermilion"]}"/></svg>{esc(c["line"])}</div>'
             f'<div class="kind">{esc(t["kind"])}<em>{esc(t["kind_jp"])}</em></div>')
    seal_s = 30 if L.wide else 26
    seal = f'<span class="seal">{kit.glyph_svg(kit.brush, c["seal"], seal_s, 4.4 if L.wide else 3.8, p["white"])}</span>'
    dot = f'<i class="dot lv{n.status[1]}"></i>'
    cells = "".join(f'<div class="cell"><span class="lbl">{esc(a)}</span><b>{dot if a == "Status" else ""}{esc(b)}</b></div>'
                    for a, b in fields(kit, n))
    pass_no = f'<span class="lbl">Pass no.</span><b class="no">{n.day:04d}</b>'
    code_lbl = '<span class="lbl code-lbl">30 days · 1 bar / day</span>'

    if L.horizontal:
        stub_w = 214 if L.wide else 168
        pad = 30 if L.wide else 22
        px = w - stub_w
        main_w = px - 2 * pad
        role_size = 14.5 if L.wide else 14
        role = wrap(kit.g400, c["role"], role_size, main_w)
        carry, carry_h = carry_on(kit, main_w)
        head_h = 60 if L.wide else 50
        y_pass = 70 if L.wide else 66
        y_route = y_pass + 16 + head_h + 4 + 20 * len(role) + (20 if L.wide else 16)
        y_carry = y_route + (72 if L.wide else 64)
        y_fields = y_carry + carry_h + 24
        fields_h = 38 if L.wide else (2 * 36 + 12)
        h = y_fields + fields_h + (22 if L.wide else 20)
        mark_s = 96 if L.wide else 78
        bar_w = stub_w - (44 if L.wide else 30)
        bar_h = 42 if L.wide else 36
        f_cls = "t-fields" if L.wide else "t-fields grid"
        body = (
            f'<div class="t-top" style="left:{pad}px;top:20px;width:{main_w}px">{brand}</div>'
            f'<i class="rule" style="left:{pad}px;top:54px;width:{main_w}px"></i>'
            f'<div class="t-pass" style="left:{pad}px;top:{y_pass}px;width:{main_w}px">'
            f'<span class="lbl">Passenger</span><div class="who"><span class="name">{esc(c["name"])}</span>{seal}</div>'
            f'<div class="role">{"<br/>".join(esc(x) for x in role)}</div></div>'
            f'<div style="position:absolute;left:{pad}px;top:{y_route}px">{route(kit, main_w, 21 if L.wide else 16.5)}</div>'
            f'<i class="rule" style="left:{pad}px;top:{y_carry - 12}px;width:{main_w}px"></i>'
            f'<div style="position:absolute;left:{pad}px;top:{y_carry}px;width:{main_w}px">{carry}</div>'
            f'<i class="rule" style="left:{pad}px;top:{y_fields - 12}px;width:{main_w}px"></i>'
            f'<div class="{f_cls}" style="left:{pad}px;top:{y_fields}px;width:{main_w}px">{cells}</div>'
            # stub
            f'<div class="stub" style="left:{px}px;width:{stub_w}px;height:{h}px">'
            f'<div class="s-no" style="top:22px">{pass_no}</div>'
            f'<i class="s-rule" style="top:76px;left:{round((stub_w - bar_w) / 2)}px;width:{bar_w}px"></i>'
            f'<div class="s-mark" style="top:{round((82 + h - 146) / 2 - mark_s / 2)}px">{mark(mark_s, p["gold"], "m")}</div>'
            f'<div class="s-code" style="top:{h - 142}px">{barcode(n, bar_w, bar_h, p["gold"])}{code_lbl}</div>'
            f'<i class="s-rule" style="top:{h - 58}px;left:{round((stub_w - bar_w) / 2)}px;width:{bar_w}px"></i>'
            f'<div class="s-name" style="top:{h - 46}px">{esc(c["name"])}<span>{n.today:%d.%m.%y}</span></div></div>'
        )
        shape = outline(w, h, 16, ("x", px))
        stub_paint = (f'<rect x="{px}" y="0" width="{stub_w}" height="{h}"/>'
                      f'<line x1="{px}" y1="12" x2="{px}" y2="{h - 12}" stroke="rgba(36,21,15,.16)" stroke-width="1"/>')
    else:
        stub_h = 154
        main_w = w - 40
        role = wrap(kit.g400, c["role"], 14, main_w)
        carry, carry_h = carry_on(kit, main_w)
        y_pass = stub_h + 64
        y_route = y_pass + 16 + 48 + 2 + 20 * len(role) + 18
        y_carry = y_route + 66
        y_fields = y_carry + carry_h + 24
        h = y_fields + 2 * 36 + 12 + 20
        body = (
            f'<div class="stub" style="top:0;left:0;width:{w}px;height:{stub_h}px">'
            f'<div class="s-mark" style="top:14px;left:14px;width:auto">{mark(76, p["gold"], "m")}</div>'
            f'<div class="s-no" style="top:20px;right:22px;left:auto;width:auto;text-align:right">{pass_no}'
            f'<span class="date">{n.today:%d.%m.%y}</span></div>'
            f'<div class="s-code" style="top:95px;left:22px;right:22px;width:auto">{barcode(n, w - 44, 24, p["gold"])}'
            f'{code_lbl}</div></div>'
            f'<div class="t-top" style="left:20px;top:{stub_h + 18}px;width:{main_w}px">{brand}</div>'
            f'<i class="rule" style="left:20px;top:{stub_h + 50}px;width:{main_w}px"></i>'
            f'<div class="t-pass" style="left:20px;top:{y_pass}px;width:{main_w}px">'
            f'<span class="lbl">Passenger</span><div class="who"><span class="name">{esc(c["name"])}</span>{seal}</div>'
            f'<div class="role">{"<br/>".join(esc(x) for x in role)}</div></div>'
            f'<div style="position:absolute;left:20px;top:{y_route}px">{route(kit, main_w, 16)}</div>'
            f'<i class="rule" style="left:20px;top:{y_carry - 12}px;width:{main_w}px"></i>'
            f'<div style="position:absolute;left:20px;top:{y_carry}px;width:{main_w}px">{carry}</div>'
            f'<i class="rule" style="left:20px;top:{y_fields - 12}px;width:{main_w}px"></i>'
            f'<div class="t-fields grid" style="left:20px;top:{y_fields}px;width:{main_w}px">{cells}</div>'
        )
        shape = outline(w, h, 16, ("y", stub_h))
        stub_paint = (f'<rect x="0" y="0" width="{w}" height="{stub_h}"/>'
                      f'<line x1="12" y1="{stub_h}" x2="{w - 12}" y2="{stub_h}" stroke="rgba(36,21,15,.16)" stroke-width="1"/>')

    bg = (f'<svg xmlns="http://www.w3.org/2000/svg" class="t-bg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
          f'<defs><clipPath id="t-shape"><path clip-rule="evenodd" d="{shape}"/></clipPath>'
          f'<radialGradient id="t-warm" cx="{"88%" if L.horizontal else "80%"}" cy="0%" r="70%">'
          f'<stop offset="0" stop-color="{p["vermilion"]}" stop-opacity=".07"/>'
          f'<stop offset="1" stop-color="{p["vermilion"]}" stop-opacity="0"/></radialGradient></defs>'
          f'<g clip-path="url(#t-shape)"><rect width="{w}" height="{h}" fill="{p["paper"]}"/>'
          f'<rect width="{w}" height="{h}" fill="url(#t-warm)"/>'
          f'<line x1="0" y1="1" x2="{w}" y2="1" stroke="rgba(255,252,248,.7)" stroke-width="1.5"/>'
          f'<g fill="{p["vermilion"]}">{stub_paint}</g>'
          f'<path d="{shape}" fill="none" stroke="rgba(36,21,15,.13)" stroke-width="2"/></g></svg>')
    return (f'<div class="ticket {L.name}" style="width:{w}px;height:{h}px">{bg}{body}</div>', h)


def css(kit: Kit) -> str:
    p, L = kit.p, kit.L
    wide = L.wide
    return f"""
.ticket{{position:relative;filter:drop-shadow(0 1px 1px rgba(40,18,10,.22)) drop-shadow(0 8px 14px rgba(40,18,10,.18));color:{p['ink']}}}
.ticket>*{{position:absolute}}
.t-bg{{left:0;top:0}}
.ticket .lbl{{display:block;font:400 11px/16px M,monospace;color:{p['ink_soft']};letter-spacing:.02em}}
.ticket .code-lbl{{font-size:10.5px;letter-spacing:.01em}}
.ticket .rule{{height:1px;background:{p['paper_line']};box-shadow:0 1px 0 rgba(255,252,248,.55)}}
.t-top{{display:flex;justify-content:space-between;align-items:center;height:22px}}
.brand{{display:flex;align-items:center;gap:8px;font:600 {14 if wide else 13}px/22px G,sans-serif;letter-spacing:-.005em}}
.kind{{font:400 {12 if wide else 11}px/22px M,monospace;color:{p['ink_soft']}}}
.kind em{{font:700 {12 if wide else 11.5}px/22px K,sans-serif;font-style:normal;margin-left:{8 if wide else 6}px;color:{p['ink_mid']}}}
.who{{display:flex;align-items:center;gap:{12 if wide else 10}px;height:{60 if wide else (50 if L.mid else 48)}px}}
.name{{font:600 {56 if wide else (46 if L.mid else 44)}px/1 G,sans-serif;letter-spacing:-.035em}}
.seal{{display:inline-flex;align-items:center;justify-content:center;width:{30 if wide else 26}px;height:{30 if wide else 26}px;
  border-radius:6px;background:{p['vermilion']};margin-top:{6 if wide else 4}px}}
.seal svg{{display:block}}
.role{{font:400 {14.5 if wide else 14}px/20px G,sans-serif;color:{p['ink_mid']};margin-top:{4 if wide else 2}px}}
.route{{display:flex;align-items:flex-end;gap:{16 if wide else 9}px}}
.stop b{{display:block;font-weight:600;font-family:G,sans-serif;line-height:1.2;letter-spacing:-.02em;white-space:nowrap}}
.stop em{{font:700 {13 if wide else 11.5}px/1 K,sans-serif;font-style:normal;color:{p['vermilion']};margin-left:{8 if wide else 5}px;letter-spacing:.04em}}
.stop.to{{text-align:right}}
.track{{position:relative;flex:1;display:flex;align-items:center;gap:4px;height:14px;margin-bottom:{5 if wide else 3}px}}
.track .rail{{flex:1;min-width:0;display:block}}
.node{{flex:none;display:block}}
.node.orig{{width:6.5px;height:6.5px;border-radius:50%;border:1.4px solid {p['ink_mid']};background:{p['paper']}}}
.runner{{position:absolute;top:3.5px;left:10px;width:7px;height:7px;border-radius:50%;background:{p['vermilion']};
  box-shadow:0 0 0 3px rgba(226,58,2,.18)}}
.t-fields{{display:flex;justify-content:space-between}}
.carry .tags{{display:flex;gap:6px;margin-top:4px}}
.carry .tags+.tags{{margin-top:6px}}
.tag{{display:inline-flex;align-items:center;gap:6px;height:24px;padding:0 11px 0 9px;border-radius:12px;font:400 12px/22px M,monospace;color:{p['ink']};
  border:1px solid {p['paper_line']};background:rgba(255,252,248,.48);box-shadow:inset 0 1px 0 rgba(255,255,255,.65);white-space:nowrap}}
.tag i{{display:block;width:4.5px;height:4.5px;border-radius:50%;background:{p['vermilion']};opacity:.72;flex:none}}
.t-fields.grid{{display:grid;grid-template-columns:1fr 1fr;row-gap:12px;column-gap:10px}}
.cell b{{display:flex;align-items:center;gap:7px;font:600 {15 if wide else 14.5}px/20px G,sans-serif;letter-spacing:-.01em;white-space:nowrap}}
.dot{{display:block;width:7px;height:7px;border-radius:50%;flex:none}}
.dot.lv2{{background:{p['vermilion']};box-shadow:0 0 0 3px rgba(226,58,2,.16)}}
.dot.lv1{{border:1.5px solid {p['vermilion']}}}
.dot.lv0{{border:1.5px solid {p['ink_soft']}}}
.stub{{color:{p['white']}}}
.stub>*{{position:absolute;left:0;width:100%;text-align:center}}
.stub .lbl{{color:rgba(251,241,232,.74)}}
.stub .s-rule{{height:1px;background:rgba(251,241,232,.22)}}
.stub .no{{display:block;font:600 {30 if wide else 26}px/1.15 G,sans-serif;letter-spacing:.02em}}
.stub .date{{display:block;font:400 11px/16px M,monospace;color:rgba(251,241,232,.72);margin-top:2px}}
.s-mark{{display:flex;justify-content:center}}
.s-code{{display:flex;flex-direction:column;align-items:center;gap:3px;color:{p['white']}}}
.s-name{{font:600 13px/18px G,sans-serif}}
.s-name span{{display:block;font:400 11px/16px M,monospace;color:rgba(251,241,232,.72)}}
@keyframes run{{0%{{left:10px;opacity:0}}10%{{opacity:1}}86%{{opacity:1}}100%{{left:calc(100% - 19px);opacity:0}}}}
@keyframes pulse{{0%,100%{{box-shadow:0 0 0 2.5px rgba(226,58,2,.14)}}50%{{box-shadow:0 0 0 4.5px rgba(226,58,2,.26)}}}}
@media (prefers-reduced-motion:no-preference){{
  .runner{{animation:run 5.5s cubic-bezier(.45,0,.35,1) infinite}}
  .dot.lv2{{animation:pulse 4s ease-in-out infinite}}
}}
@media (prefers-reduced-motion:reduce){{.runner{{left:calc(100% - 19px)}}}}
"""
