#!/usr/bin/env python3
"""Draw the seasonal SVG art (fir branches, string lights) into assets/xmas/.
Deterministic (fixed random seed), so re-running gives the same files."""
import math, random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets/xmas"
SRC = Path(__file__).resolve().parent / "xmas-src"  # big branch SVGs; rendered to .webp for the site
OUT.mkdir(parents=True, exist_ok=True)
GREENS = ["#1d4a2f", "#245a37", "#2c6b40", "#1a3f29", "#33784a", "#3f8a55"]


def branch(rnd, x0, y0, angle, length, width, depth=0):
    """Return list of SVG path strings for a fir branch with needles."""
    out = []
    a = math.radians(angle)
    bend = rnd.uniform(-0.18, 0.18)
    pts = []
    steps = 40
    for i in range(steps + 1):
        t = i / steps
        aa = a + bend * t
        pts.append((x0 + math.cos(aa) * length * t, y0 + math.sin(aa) * length * t, aa, t))
    d = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y, _, _ in pts)
    out.append(f'<path d="{d}" stroke="#5a3b22" stroke-width="{max(1.2, width * 0.5):.0f}" fill="none" stroke-linecap="round"/>')
    # needles
    for x, y, aa, t in pts[1:]:
        nl = width * 9.5 * (1 - 0.5 * t) * rnd.uniform(0.85, 1.15)
        for side in (-1, 1):
            for k in range(3):
                na = aa + side * math.radians(rnd.uniform(38, 62)) + rnd.uniform(-0.05, 0.05)
                ox, oy = x + rnd.uniform(-1.5, 1.5), y + rnd.uniform(-1.5, 1.5)
                ex, ey = ox + math.cos(na) * nl, oy + math.sin(na) * nl
                c = rnd.choice(GREENS)
                out.append(f'<path d="M{ox:.0f},{oy:.0f} L{ex:.0f},{ey:.0f}" stroke="{c}" stroke-width="{rnd.uniform(1.8, 2.8):.0f}" stroke-linecap="round"/>')
        # tip needles
    tx, ty, ta, _ = pts[-1]
    for k in range(5):
        na = ta + rnd.uniform(-0.5, 0.5)
        nl = width * 4
        out.append(f'<path d="M{tx:.0f},{ty:.0f} L{tx + math.cos(na) * nl:.0f},{ty + math.sin(na) * nl:.0f}" stroke="{rnd.choice(GREENS)}" stroke-width="1.8" stroke-linecap="round"/>')
    # side twigs
    if depth < 1:
        for t in (0.25, 0.45, 0.65):
            x, y, aa, _ = pts[int(t * steps)]
            for side in (-1, 1):
                if rnd.random() < 0.8:
                    out += branch(rnd, x, y, math.degrees(aa) + side * rnd.uniform(35, 50), length * (0.42 - t * 0.25), width * 0.8, depth + 1)
    return out


def ornament(cx, cy, r, color, light):
    gid = f"g{abs(hash((cx, cy, color))) % 10**6}"
    return (f'<defs><radialGradient id="{gid}" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="{light}"/>'
            f'<stop offset="1" stop-color="{color}"/></radialGradient></defs>'
            f'<path d="M{cx},{cy - r - 14} L{cx},{cy - r}" stroke="#b8893f" stroke-width="1.2"/>'
            f'<rect x="{cx - 4}" y="{cy - r - 5}" width="8" height="6" rx="1.5" fill="#c9a24e"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid})"/>'
            f'<ellipse cx="{cx - r * 0.35}" cy="{cy - r * 0.4}" rx="{r * 0.22}" ry="{r * 0.14}" fill="#fff" opacity=".55"/>')


def corner(name, seed, ornaments):
    rnd = random.Random(seed)
    W, H = 520, 300
    paths = []
    paths += branch(rnd, -30, 30, 12, 430, 2.6)
    paths += branch(rnd, -20, 110, -4, 300, 2.2)
    paths += branch(rnd, 40, -20, 38, 260, 2.0)
    orn = "".join(ornament(*o) for o in ornaments)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
           f'<g>{"".join(paths)}</g>{orn}</svg>')
    SRC.mkdir(exist_ok=True)
    (SRC / name).write_text(svg)


corner("branch-left.svg", 7, [(210, 92, 17, "#a3201b", "#ee6b5a"), (330, 70, 13, "#b8893f", "#f6d98d"), (120, 150, 12, "#1f5a8a", "#7fb6e0")])
corner("branch-right.svg", 11, [(250, 85, 16, "#b8893f", "#f6d98d"), (150, 135, 13, "#a3201b", "#ee6b5a")])

# String lights: one tile = 4 bulbs on a sagging wire; tile repeats horizontally.
COLORS = [("#ff5a4e", "#ffb3a8"), ("#ffd166", "#fff1c2"), ("#5fd38d", "#c9f5d9"), ("#5aa9ff", "#c7e2ff")]
TW, TH = 240, 44
seg = TW / 4


def wire_y(x):
    # sag between hooks every `seg` px
    t = (x % seg) / seg
    return 6 + 10 * 4 * t * (1 - t)


def bulbs(which, glow):
    s = []
    for i, (c, cl) in enumerate(COLORS):
        if which is not None and i % 2 != which:
            continue
        x = seg * i + seg / 2
        y = wire_y(x) + 2
        if glow:
            s.append(f'<circle cx="{x}" cy="{y + 12}" r="13" fill="{c}" opacity=".45" filter="url(#b)"/>'
                     f'<ellipse cx="{x}" cy="{y + 12}" rx="5.5" ry="8.5" fill="{cl}"/>')
        else:
            s.append(f'<rect x="{x - 3.5}" y="{y - 1}" width="7" height="6" rx="1.5" fill="#2b2622"/>'
                     f'<ellipse cx="{x}" cy="{y + 12}" rx="5.5" ry="8.5" fill="{c}"/>'
                     f'<ellipse cx="{x - 1.8}" cy="{y + 8.5}" rx="1.6" ry="3" fill="#fff" opacity=".6"/>')
    return "".join(s)


wire = "M0,6 " + " ".join(f"Q{seg * i + seg / 2},{6 + 20} {seg * (i + 1)},6" for i in range(4))
head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {TW} {TH}" width="{TW}" height="{TH}">'
blur = '<defs><filter id="b" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="4"/></filter></defs>'
(OUT / "lights.svg").write_text(head + f'<path d="{wire}" stroke="#7a6a5a" stroke-width="1.6" fill="none"/>' + bulbs(None, False) + "</svg>")
(OUT / "glow-a.svg").write_text(head + blur + bulbs(0, True) + "</svg>")
(OUT / "glow-b.svg").write_text(head + blur + bulbs(1, True) + "</svg>")
print("ok", [p.name for p in OUT.iterdir()])
