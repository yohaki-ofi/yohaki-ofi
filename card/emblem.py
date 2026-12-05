"""The atelier's marks, taken from the avatar's cup: the four-point star of
the cup and the diadem, and the laurel wreath around it."""

import math


def f(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def star(cx: float, cy: float, rx: float, ry: float, pinch: float = 0.15) -> str:
    """Four-point star with concave sides."""
    px, py = rx * pinch, ry * pinch
    return (
        f"M{f(cx)} {f(cy - ry)}"
        f"C{f(cx + px)} {f(cy - py)} {f(cx + px)} {f(cy - py)} {f(cx + rx)} {f(cy)}"
        f"C{f(cx + px)} {f(cy + py)} {f(cx + px)} {f(cy + py)} {f(cx)} {f(cy + ry)}"
        f"C{f(cx - px)} {f(cy + py)} {f(cx - px)} {f(cy + py)} {f(cx - rx)} {f(cy)}"
        f"C{f(cx - px)} {f(cy - py)} {f(cx - px)} {f(cy - py)} {f(cx)} {f(cy - ry)}Z"
    )


def leaf(x: float, y: float, angle: float, length: float, width: float) -> str:
    """A pointed laurel leaf from (x, y) along angle (degrees)."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    tx, ty = x + ux * length, y + uy * length
    c1 = (x + ux * length * 0.35 + nx * width, y + uy * length * 0.35 + ny * width)
    c2 = (x + ux * length * 0.75 + nx * width * 0.8, y + uy * length * 0.75 + ny * width * 0.8)
    c3 = (x + ux * length * 0.75 - nx * width * 0.8, y + uy * length * 0.75 - ny * width * 0.8)
    c4 = (x + ux * length * 0.35 - nx * width, y + uy * length * 0.35 - ny * width)
    return (f"M{f(x)} {f(y)}C{f(c1[0])} {f(c1[1])} {f(c2[0])} {f(c2[1])} {f(tx)} {f(ty)}"
            f"C{f(c3[0])} {f(c3[1])} {f(c4[0])} {f(c4[1])} {f(x)} {f(y)}Z")


def branch(cx: float, cy: float, radius: float, start: float, end: float, leaves: int,
           size: float) -> tuple[str, str]:
    """A laurel branch along an arc from start to end (degrees, 90 = down).

    Returns (stem path, leaves path)."""
    stem = []
    out = []
    for k in range(leaves + 1):
        t = k / leaves
        ang = math.radians(start + (end - start) * t)
        x, y = cx + radius * math.cos(ang), cy + radius * math.sin(ang)
        stem.append((x, y))
        if k == 0:
            continue
        direction = 1 if end > start else -1
        tangent = math.degrees(ang) + 90 * direction
        grow = size * (1.05 - 0.4 * t)  # leaves shrink toward the tip
        out.append(leaf(x, y, tangent - 38 * direction, grow, grow * 0.34))  # outer
        out.append(leaf(x, y, tangent + 34 * direction, grow * 0.9, grow * 0.3))  # inner
    sweep = 1 if end > start else 0
    (x0, y0), (x1, y1) = stem[0], stem[-1]
    d = f"M{f(x0)} {f(y0)}A{f(radius)} {f(radius)} 0 0 {sweep} {f(x1)} {f(y1)}"
    return d, "".join(out)
