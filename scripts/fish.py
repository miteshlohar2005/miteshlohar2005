"""Draws profile/fish-{theme}.svg: a fish tank built from the last 12 months of the contribution graph.
Every day with contributions stays as it is. The fish swims only through the empty days and eats
a small food dot in each one, then the food comes back and it loops.
Real data from the GitHub GraphQL API. Standard library only.

Usage: GITHUB_TOKEN=... python3 scripts/fish.py <github-user> <output.svg> [--accent "#58A6FF"] [--theme dark|light]
"""
import math
import os
import sys
from collections import deque

from city import fetch, level

P, S = 15, 12
GX, GY = 34, 62
SPEED = 68.0
SCALE = 1.25
ACCENT = "#58A6FF"
MONO = 'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace"'

THEMES = {
    "dark": {
        "bg": "#0D1117",
        "border": "#30363D",
        "muted": "#8B949E",
        "dim": "#6E7681",
        "blue": "#58A6FF",
        "cyan": "#22D3EE",
        "food": "#79C0FF",
        "bubble": "#22D3EE",
        "cells": ["#161B22", "#0E4429", "#006D32", "#26A641", "#39D353"],
        "wash": ".06",
    },
    "light": {
        "bg": "#FFFFFF",
        "border": "#D0D7DE",
        "muted": "#656D76",
        "dim": "#8C959F",
        "blue": "#0969DA",
        "cyan": "#0891B2",
        "food": "#0969DA",
        "bubble": "#0891B2",
        "cells": ["#EBEDF0", "#9BE9A8", "#40C463", "#30A14E", "#216E39"],
        "wash": ".05",
    },
}


def center(c, r):
    return GX + c * P + S / 2, GY + r * P + S / 2


def route_through_empty(empty, start_xy):
    left = set(empty)
    cur = min(left, key=lambda e: math.dist(center(*e), start_xy))
    order = [cur]
    left.discard(cur)
    while left:
        seen, q, found = {cur: None}, deque([cur]), None
        while q:
            node = q.popleft()
            if node in left:
                found = node
                break
            c, r = node
            for nb in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
                if nb in empty and nb not in seen:
                    seen[nb] = node
                    q.append(nb)
        if found is None:
            found = min(left, key=lambda e: math.dist(center(*e), center(*cur)))
            hop = [found]
        else:
            hop, node = [], found
            while node != cur:
                hop.append(node)
                node = seen[node]
            hop.reverse()
        for h in hop:
            order.append(h)
            left.discard(h)
        cur = found
    return order


def smooth(points, rc=6.5):
    def qlen(a, b, c):
        n, total, prev = 12, 0.0, a
        for i in range(1, n + 1):
            t = i / n
            p = ((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * b[0] + t * t * c[0],
                 (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * b[1] + t * t * c[1])
            total += math.dist(prev, p)
            prev = p
        return total

    d = [f"M{points[0][0]:.1f} {points[0][1]:.1f}"]
    at, pos, dist = [0.0], points[0], 0.0
    for i in range(1, len(points)):
        v = points[i]
        if i == len(points) - 1:
            dist += math.dist(pos, v)
            d.append(f"L{v[0]:.1f} {v[1]:.1f}")
            at.append(dist)
            break
        a, b = points[i - 1], points[i + 1]
        lin, lout = math.dist(a, v), math.dist(v, b)
        if lin == 0 or lout == 0:
            at.append(dist)
            continue
        r = min(rc, lin / 2, lout / 2)
        p1 = (v[0] + (a[0] - v[0]) / lin * r, v[1] + (a[1] - v[1]) / lin * r)
        p2 = (v[0] + (b[0] - v[0]) / lout * r, v[1] + (b[1] - v[1]) / lout * r)
        dist += math.dist(pos, p1)
        d.append(f"L{p1[0]:.1f} {p1[1]:.1f}")
        ql = qlen(p1, v, p2)
        at.append(dist + ql / 2)
        dist += ql
        d.append(f"Q{v[0]:.1f} {v[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}")
        pos = p2
    return " ".join(d), dist, at


def fish_shape(bg_col):
    return (
        '<g><polygon points="-21,0 -32,-10 -28,0 -32,10" fill="#f78166">'
        '<animateTransform attributeName="transform" type="rotate" values="-14 -21 0;14 -21 0;-14 -21 0" dur=".7s" repeatCount="indefinite"/></polygon></g>'
        '<path d="M-15 -6 Q-10 -15 -3 -6 Z M-15 6 Q-10 15 -3 6 Z" fill="#f78166"/>'
        '<ellipse cx="-10" cy="0" rx="12" ry="8" fill="#ffa657"/>'
        '<path d="M-15 -6 Q-12 0 -15 6" stroke="#ffffff" stroke-opacity=".45" stroke-width="1.4" fill="none"/>'
        '<circle cx="-5" cy="0" r="2.6" fill="#ffffff"/><circle cx="-4.4" cy="0" r="1.3" fill="#0d1117"/>'
        f'<polygon points="-2,0 2.5,-1 2.5,1" fill="{bg_col}">'
        '<animate attributeName="points" values="-2,0 2.5,-1 2.5,1;-3,0 2.5,-4.5 2.5,4.5;-2,0 2.5,-1 2.5,1" dur=".45s" repeatCount="indefinite"/></polygon>'
    )


def render(weeks, total, theme="dark"):
    t = THEMES[theme]
    cells = t["cells"]
    n = len(weeks)
    W = GX * 2 + n * P - (P - S)
    H = GY + 7 * P - (P - S) + 48
    days = {}
    for c, wk in enumerate(weeks):
        for d in wk["contributionDays"]:
            days[(c, d["weekday"])] = d["contributionCount"]
    empty = {k for k, v in days.items() if v == 0}
    active = len(days) - len(empty)

    entry = (-50.0, GY + 3 * P + S / 2)
    order = route_through_empty(empty, entry) if empty else []
    pts = [entry] + [center(*e) for e in order] + [(W + 50.0, center(*order[-1])[1] if order else entry[1])]
    path, L, at = smooth(pts)
    move = L / SPEED
    T = move + 2.5
    eaten = {}
    for i, e in enumerate(order):
        eaten.setdefault(e, at[i + 1] / SPEED / T)
    back = (move + .4) / T

    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="Fish tank: a fish swims through the empty days of the contribution graph and eats the food in them.">',
        f'<defs><clipPath id="panel"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'<linearGradient id="water" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{t["bg"]}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{t["cyan"]}" stop-opacity="{t["wash"]}"/></linearGradient></defs>',
        f'<g clip-path="url(#panel)"><rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
        f'<rect width="{W}" height="{H}" fill="url(#water)"/>',
    ]

    # Subtle swaying caustic shafts at 3.5% opacity
    for i, x in enumerate((150, 440, 710)):
        o.append(
            f'<polygon points="{x},0 {x + 56},0 {x + 112},{H} {x + 18},{H}" fill="{t["cyan"]}" fill-opacity=".03">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;{14 - i * 7} 0;0 0" dur="{10 + i * 2}s" repeatCount="indefinite"/></polygon>'
        )

    for i in range(8):
        x = 50 + (i * 109) % (W - 100)
        o.append(
            f'<circle cx="{x}" cy="{H + 10}" r="{1.5 + i % 2}" fill="none" stroke="{t["bubble"]}" stroke-opacity=".3">'
            f'<animate attributeName="cy" values="{H + 10};-10" dur="{7.5 + i % 3 * 1.8:.1f}s" begin="{i * .9:.1f}s" repeatCount="indefinite"/></circle>'
        )

    for (c, r), cnt in days.items():
        x, y = GX + c * P, GY + r * P
        fill = cells[level(cnt)] if cnt else cells[0]
        o.append(f'<rect x="{x}" y="{y}" width="{S}" height="{S}" rx="2.5" fill="{fill}"/>')

    for (c, r), k in eaten.items():
        cx, cy = center(c, r)
        g = min(back + c / max(n, 1) * .06, .985)
        o.append(
            f'<circle cx="{cx}" cy="{cy}" r="1.7" fill="{t["food"]}" opacity=".8">'
            f'<animate attributeName="opacity" values=".8;.8;0;0;.8;.8" keyTimes="0;{k:.4f};{k + .002:.4f};{g:.4f};{min(g + .01, .995):.4f};1" dur="{T:.2f}s" repeatCount="indefinite"/></circle>'
        )

    motion = f'path="{path}" rotate="auto" keyPoints="0;1;1" keyTimes="0;{move / T:.4f};1" calcMode="linear" dur="{T:.2f}s" repeatCount="indefinite"'
    for i in range(1, 4):
        o.append(
            f'<circle cx="{-34 * SCALE - i * 8}" cy="{(-1) ** i * 2.5}" r="{2.8 - i * .55}" fill="none" stroke="{t["bubble"]}" stroke-opacity="{.45 - i * .08:.2f}" stroke-width="1.1">'
            f'<animateMotion {motion}/></circle>'
        )
    o.append(f'<g><g transform="scale({SCALE})">{fish_shape(t["bg"])}</g><animateMotion {motion}/></g>')

    o.append(f'<text x="{GX}" y="36" {MONO} font-size="12" font-weight="600" letter-spacing="1" fill="{t["cyan"]}">// fish-tank</text>')
    o.append(f'<text x="{W - GX}" y="36" {MONO} font-size="11.5" fill="{t["muted"]}" text-anchor="end">swims through empty days · commits stay</text>')
    o.append(f'<text x="{GX}" y="{H - 18}" {MONO} font-size="11.5" fill="{t["muted"]}">{active} active days · {total:,} contributions · {len(empty)} empty days</text>')
    o.append(f'<text x="{W - GX}" y="{H - 18}" {MONO} font-size="11.5" fill="{t["dim"]}" text-anchor="end">refilled daily</text>')
    o.append(f'</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{t["border"]}" stroke-width="1"/></svg>')
    return "".join(o)


if __name__ == "__main__":
    args = sys.argv[1:]
    theme = "dark"
    if "--accent" in args:
        i = args.index("--accent")
        ACCENT = args[i + 1]
        del args[i:i + 2]
    if "--theme" in args:
        i = args.index("--theme")
        theme = args[i + 1]
        del args[i:i + 2]
    login, out = args[0], args[1]
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN")
    data = fetch(login, token)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(data["weeks"], data["total"], theme=theme))
    print(f"wrote {out}")
