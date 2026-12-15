"""Draws profile/pacman-{theme}.svg: an arcade Pac-Man animation on the last 12 months
of the contribution graph with restrained dark/light surface styling. Standard library only.

Usage: GITHUB_TOKEN=... python3 scripts/pacman.py <github-user> <output.svg> [--accent "#58A6FF"] [--theme dark|light]
"""
import os
import sys

from city import fetch, level

P, S = 15, 12
GX, GY = 34, 62
SPEED = 115.0
ACCENT = "#58A6FF"
MONO = 'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace"'

THEMES = {
    "dark": {
        "bg": "#0D1117",
        "border": "#30363D",
        "rail": "#21262D",
        "muted": "#8B949E",
        "dim": "#6E7681",
        "blue": "#58A6FF",
        "violet": "#8B7CF6",
        "pellet": "#8B949E",
        "eye": "#0D1117",
        "cells": ["#161B22", "#0E4429", "#006D32", "#26A641", "#39D353"],
        "ghosts": ("#F78166", "#22D3EE", "#8B7CF6"),
        "wash": ".055",
    },
    "light": {
        "bg": "#FFFFFF",
        "border": "#D0D7DE",
        "rail": "#EAECEF",
        "muted": "#656D76",
        "dim": "#8C959F",
        "blue": "#0969DA",
        "violet": "#6E40C9",
        "pellet": "#8C959F",
        "eye": "#1F2328",
        "cells": ["#EBEDF0", "#9BE9A8", "#40C463", "#30A14E", "#216E39"],
        "ghosts": ("#CF222E", "#0891B2", "#6E40C9"),
        "wash": ".045",
    },
}


def center(c, r):
    return GX + c * P + S / 2, GY + r * P + S / 2


def serpentine_cells(n, days):
    order = []
    for c in range(n):
        rows = range(7) if c % 2 == 0 else range(6, -1, -1)
        for r in rows:
            if (c, r) in days:
                order.append((c, r))
    return order


def ghost_svg(color, eye_col):
    return (
        f'<g>'
        f'<path d="M-6.5 1 A6.5 6.5 0 0 1 6.5 1 L6.5 6.5 L4 4.2 L1.3 6.5 L-1.3 4.2 L-4 6.5 L-6.5 4.2 Z" fill="{color}"/>'
        f'<circle cx="-2.2" cy="-1.4" r="1.9" fill="#ffffff"/>'
        f'<circle cx="2.2" cy="-1.4" r="1.9" fill="#ffffff"/>'
        f'<circle cx="-1.3" cy="-1.4" r="1.0" fill="{eye_col}"/>'
        f'<circle cx="3.1" cy="-1.4" r="1.0" fill="{eye_col}"/>'
        f'</g>'
    )


def pacman_svg(eye_col):
    return (
        '<g>'
        '<path d="M0 0 L8.5 -4.5 A9 9 0 1 0 8.5 4.5 Z" fill="#E3B341">'
        '<animate attributeName="d" values='
        '"M0 0 L9 -0.5 A9 9 0 1 0 9 0.5 Z;'
        'M0 0 L7.2 -6 A9 9 0 1 0 7.2 6 Z;'
        'M0 0 L9 -0.5 A9 9 0 1 0 9 0.5 Z" dur=".32s" repeatCount="indefinite"/>'
        '</path>'
        f'<circle cx="-1" cy="-4" r="1.3" fill="{eye_col}"/>'
        '</g>'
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

    order = serpentine_cells(n, days) or [(0, 0)]
    entry = (-40.0, center(*order[0])[1])
    exit_pt = (W + 40.0, center(*order[-1])[1])
    pts = [entry] + [center(*e) for e in order] + [exit_pt]

    seg_d = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    dist = 0.0
    at = [0.0]
    for i in range(1, len(pts)):
        x0, y0 = pts[i - 1]
        x1, y1 = pts[i]
        dist += ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        seg_d.append(f"L{x1:.1f} {y1:.1f}")
        at.append(dist)
    path = " ".join(seg_d)

    move = dist / SPEED
    T = move + 2.2
    active = sum(1 for v in days.values() if v > 0)

    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="Pac-Man contribution grid: Pac-Man moves across the 52-week contribution graph.">',
        f'<defs><clipPath id="ppanel"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'<linearGradient id="pwash" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{t["blue"]}" stop-opacity="{t["wash"]}"/>'
        f'<stop offset="1" stop-color="{t["violet"]}" stop-opacity="{t["wash"]}"/></linearGradient></defs>',
        f'<g clip-path="url(#ppanel)"><rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
        f'<rect width="{W}" height="{H}" fill="url(#pwash)"/>',
    ]

    for r in range(8):
        ry = GY + r * P - 1.5
        o.append(f'<line x1="{GX - 4}" y1="{ry:.1f}" x2="{W - GX + 4}" y2="{ry:.1f}" stroke="{t["rail"]}" stroke-width="1"/>')

    back = (move + 0.35) / T
    for idx, (c, r) in enumerate(order):
        cnt = days[(c, r)]
        x, y = GX + c * P, GY + r * P
        k = max(0.001, min(0.95, at[idx + 1] / SPEED / T))
        g = min(back + c / max(n, 1) * 0.05, 0.985)
        if cnt:
            fill = cells[level(cnt)]
            o.append(
                f'<rect x="{x}" y="{y}" width="{S}" height="{S}" rx="2.5" fill="{fill}">'
                f'<animate attributeName="opacity" values="1;1;0.15;0.15;1;1" '
                f'keyTimes="0;{k:.4f};{k + .002:.4f};{g:.4f};{min(g + .01, .995):.4f};1" '
                f'dur="{T:.2f}s" repeatCount="indefinite"/></rect>'
            )
        else:
            o.append(f'<rect x="{x}" y="{y}" width="{S}" height="{S}" rx="2.5" fill="{cells[0]}"/>')
            cx, cy = center(c, r)
            o.append(
                f'<circle cx="{cx}" cy="{cy}" r="1.4" fill="{t["pellet"]}" opacity=".55">'
                f'<animate attributeName="opacity" values=".55;.55;0;0;.55;.55" '
                f'keyTimes="0;{k:.4f};{k + .002:.4f};{g:.4f};{min(g + .01, .995):.4f};1" '
                f'dur="{T:.2f}s" repeatCount="indefinite"/></circle>'
            )

    motion = f'path="{path}" rotate="auto" keyPoints="0;1;1" keyTimes="0;{move / T:.4f};1" calcMode="linear" dur="{T:.2f}s" repeatCount="indefinite"'
    o.append(f'<g>{pacman_svg(t["eye"])}<animateMotion {motion}/></g>')

    for g_idx, g_col in enumerate(t["ghosts"]):
        delay = (g_idx + 1) * 0.42
        o.append(
            f'<g opacity="0"><set attributeName="opacity" to="1" begin="{delay:.2f}s"/>{ghost_svg(g_col, t["eye"])}'
            f'<animateMotion path="{path}" rotate="0" keyPoints="0;1;1" keyTimes="0;{move / T:.4f};1" '
            f'calcMode="linear" dur="{T:.2f}s" begin="{delay:.2f}s" repeatCount="indefinite"/></g>'
        )

    o.append(f'<text x="{GX}" y="36" {MONO} font-size="12" font-weight="600" letter-spacing="1" fill="{t["blue"]}">// pacman-grid</text>')
    o.append(f'<text x="{W - GX}" y="36" {MONO} font-size="11.5" fill="{t["muted"]}" text-anchor="end">52-week arcade traversal</text>')
    o.append(f'<text x="{GX}" y="{H - 18}" {MONO} font-size="11.5" fill="{t["muted"]}">{active} active days · {total:,} contributions · {len(order)} cells</text>')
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
