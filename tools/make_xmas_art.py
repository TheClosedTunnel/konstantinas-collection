#!/usr/bin/env python3
"""Draw the Christmas 'watermark paper' tiles into assets/season/.

Line-art motifs (snowflakes, holly, fir sprigs, stars, baubles) scattered on a
square tile that repeats behind the page text, like watermarked stationery.
Two tiles: one for the light paper, one for the dark bands.
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets/season"
OUT.mkdir(parents=True, exist_ok=True)
S = 460  # tile size


def p(x, y):
    return f"{x:.1f},{y:.1f}"


def rot(x, y, a):
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def snowflake(r):
    d = []
    for k in range(6):
        a = k * math.pi / 3
        ex, ey = rot(0, -r, a)
        d.append(f"M0,0 L{p(ex, ey)}")
        for f, l in ((0.45, 0.28), (0.72, 0.2)):
            bx, by = rot(0, -r * f, a)
            for s in (-1, 1):
                tx, ty = rot(s * r * l * 0.8, -r * f - r * l * 0.6, a)
                d.append(f"M{p(bx, by)} L{p(tx, ty)}")
    return f'<path d="{" ".join(d)}"/><circle r="{r * 0.12:.1f}"/>'


def star(r, n=8):
    pts = []
    for k in range(n * 2):
        rr = r if k % 2 == 0 else r * 0.42
        x, y = rot(0, -rr, k * math.pi / n)
        pts.append(p(x, y))
    return f'<path d="M{" L".join(pts)} Z"/>'


def holly_leaf(L):
    # spiky leaf outline along +x
    top, bot = [], []
    n = 4
    for i in range(n + 1):
        t = i / n
        x = t * L
        w = math.sin(t * math.pi) * L * 0.22
        spike = (L * 0.06) if 0 < i < n else 0
        top.append(p(x, -w - spike))
        if i < n:
            xm = (i + 0.5) / n * L
            wm = math.sin((i + 0.5) / n * math.pi) * L * 0.22
            top.append(p(xm, -wm * 0.72))
    for i in range(n, -1, -1):
        t = i / n
        x = t * L
        w = math.sin(t * math.pi) * L * 0.22
        spike = (L * 0.06) if 0 < i < n else 0
        bot.append(p(x, w + spike))
        if i > 0:
            xm = (i - 0.5) / n * L
            wm = math.sin((i - 0.5) / n * math.pi) * L * 0.22
            bot.append(p(xm, wm * 0.72))
    return f'<path d="M{" L".join(top + bot)} Z"/><path d="M0,0 L{p(L * 0.95, 0)}"/>'


def holly(L):
    return (f'<g transform="rotate(-150)">{holly_leaf(L)}</g><g transform="rotate(-30)">{holly_leaf(L)}</g>'
            f'<circle cx="-5" cy="6" r="{L * 0.11:.1f}"/><circle cx="6" cy="7" r="{L * 0.11:.1f}"/><circle cx="0" cy="-3" r="{L * 0.11:.1f}"/>')


def fir(L):
    d = [f"M0,0 Q{p(L * 0.5, -L * 0.06)} {p(L, 0)}"]
    n = 14
    for i in range(1, n):
        t = i / n
        x, y = t * L, -L * 0.06 * 4 * t * (1 - t) * 0.5
        nl = L * 0.16 * (1 - 0.6 * t)
        for s in (-1, 1):
            a = math.radians(50) * s
            d.append(f"M{p(x, y)} L{p(x + math.cos(a) * nl, y + math.sin(a) * nl)}")
    return f'<path d="{" ".join(d)}"/>'


def bauble(r):
    return (f'<circle cx="0" cy="0" r="{r}"/><rect x="{-r * 0.28:.1f}" y="{-r * 1.22:.1f}" width="{r * 0.56:.1f}" height="{r * 0.25:.1f}" rx="1"/>'
            f'<path d="M0,{-r * 1.22:.1f} Q{r * 0.3:.1f},{-r * 1.7:.1f} 0,{-r * 1.9:.1f}"/>'
            f'<path d="M{-r},0 Q0,{r * 0.35:.1f} {r},0 M{-r * 0.86:.1f},{-r * 0.5:.1f} Q0,{-r * 0.2:.1f} {r * 0.86:.1f},{-r * 0.5:.1f}"/>')


def sparkle(r):
    return f'<path d="M0,{-r} Q0,0 {r},0 Q0,0 0,{r} Q0,0 {-r},0 Q0,0 0,{-r} Z"/>'


# (motif, x, y, rotation, size) — placed so the tile repeats without seams
LAYOUT = [
    (snowflake, 70, 80, 10, 30), (holly, 300, 60, 15, 34), (fir, 170, 210, -25, 120),
    (star, 400, 200, 0, 16), (bauble, 80, 330, -12, 20), (snowflake, 330, 350, 25, 22),
    (sparkle, 230, 120, 0, 8), (sparkle, 420, 420, 0, 6), (sparkle, 30, 200, 0, 6),
    (holly, 210, 410, -40, 26), (star, 160, 30, 0, 9), (snowflake, 440, 30, 0, 12),
    (sparkle, 360, 260, 0, 5), (fir, 20, 440, -60, 70),
]


def tile(color, opacity, width):
    parts = []
    for fn, x, y, r, s in LAYOUT:
        g = f'<g transform="translate({x},{y}) rotate({r})">{fn(s)}</g>'
        parts.append(g)
        # wrap copies so motifs crossing the edge continue on the other side
        for dx in (-S, 0, S):
            for dy in (-S, 0, S):
                if (dx or dy) and (x + dx > -80 and x + dx < S + 80 and y + dy > -80 and y + dy < S + 80):
                    parts.append(f'<g transform="translate({x + dx},{y + dy}) rotate({r})">{fn(s)}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}">'
            f'<g fill="none" stroke="{color}" stroke-opacity="{opacity}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">'
            + "".join(parts) + "</g></svg>")


(OUT / "watermark-light.svg").write_text(tile("#7a5f3a", 0.21, 1.4))
(OUT / "watermark-dark.svg").write_text(tile("#e9d9b8", 0.11, 1.4))
print("ok")
