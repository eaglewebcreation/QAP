"""Draws the winding road that edges the home hero photo (the curve echoes the road in the logo's Q).

Run by hand only when the curve changes:  python3 _build/hero/make_road.py
Writes road-desktop.svg and road-phone.svg next to this file; build.py inlines them.
The SVG paints the panel color over the photo up to the curve, then the road on top,
so the photo itself stays a normal, undistorted <picture>.
"""
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = 24


def curve(pts):
    out = []
    last = len(pts) - 4
    for i in range(0, len(pts) - 1, 3):
        a, b, c, d = pts[i:i + 4]
        for k in range(STEPS + (i == last)):
            t = k / STEPS
            u = 1 - t
            out.append(tuple(u**3 * a[j] + 3 * u * u * t * b[j] + 3 * u * t * t * c[j] + t**3 * d[j] for j in (0, 1)))
    return out


def road(pts, w0, w1, power=1.6):
    """Road that widens from w0 to w1 like it does in the logo. Returns both edges and the center."""
    c = curve(pts)
    run = [0]
    for a, b in zip(c, c[1:]):
        run.append(run[-1] + math.dist(a, b))
    one, two, mid = [], [], []
    for i, (x, y) in enumerate(c):
        a, b = c[max(0, i - 1)], c[min(len(c) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        m = math.hypot(dx, dy) or 1
        nx, ny = -dy / m, dx / m
        w = w0 + (w1 - w0) * (run[i] / run[-1]) ** power
        one.append((x + nx * w / 2, y + ny * w / 2))
        two.append((x - nx * w / 2, y - ny * w / 2))
        mid.append((x, y, nx, ny, w, run[i]))
    return one, two, mid, run[-1]


def path(pts):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def dashes(mid, total, thick=.085, length=1.15, space=.85):
    def at(s):
        for a, b in zip(mid, mid[1:]):
            if a[5] <= s <= b[5]:
                t = (s - a[5]) / ((b[5] - a[5]) or 1)
                return [a[j] + (b[j] - a[j]) * t for j in range(6)]
        return mid[-1]
    s, out = 6, []
    while s < total:
        w = at(s)[4]
        e = s + w * length
        if e > total - 14:
            break
        q = [at(s + (e - s) * j / 6) for j in range(7)]
        a = [(x + nx * w * thick / 2, y + ny * w * thick / 2) for x, y, nx, ny, w, _ in q]
        b = [(x - nx * w * thick / 2, y - ny * w * thick / 2) for x, y, nx, ny, w, _ in q]
        out.append(path(a + b[::-1]) + "Z")
        s = e + w * space
    return "".join(out)


def svg(name, pts, w0, w1, box, corners, gap):
    one, two, mid, total = road(pts, w0, w1)
    x, y, w, h = box
    band = path(one + two[::-1]) + "Z"
    panel = path([p[:2] for p in mid] + corners) + "Z"
    out = (f'<svg class="hero-road hero-road-{name}" viewBox="{x} {y} {w} {h}" aria-hidden="true" focusable="false">'
           f'<defs><pattern id="asphalt-{name}" width="120" height="120" patternUnits="userSpaceOnUse"><rect width="120" height="120" fill="#1D1F21"/>'
           f'<image href="/assets/rail/rolled.jpg" width="120" height="120" preserveAspectRatio="xMidYMid slice"/></pattern></defs>'
           f'<path class="hr-panel" d="{panel}"/><path class="hr-gap" stroke-width="{gap}" d="{band}"/>'
           f'<path fill="url(#asphalt-{name})" d="{band}"/><path class="hr-dash" d="{dashes(mid, total)}"/></svg>')
    with open(os.path.join(HERE, f"road-{name}.svg"), "w") as f:
        f.write(out + "\n")


svg("desktop",
    [(752, -12), (762, 60), (806, 92), (800, 168), (790, 268), (640, 296), (622, 440), (610, 545), (640, 630), (676, 722)],
    12, 86, (580, 0, 260, 700), [(570, 722), (570, -12)], 12)
svg("phone",
    [(380, 198), (330, 191), (300, 215), (250, 222), (180, 232), (150, 196), (96, 209), (50, 220), (30, 243), (-14, 250)],
    7, 32, (0, 180, 368, 98), [(-14, 300), (380, 300)], 8)
