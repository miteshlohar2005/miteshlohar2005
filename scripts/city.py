"""Draws profile/city-3d-{theme}.svg: the last 12 months of contributions as an animated 3D city,
with stars, forks, repos, top languages, commits, PRs and streaks. Real data from the GitHub
GraphQL API. Standard library only.

Usage: GITHUB_TOKEN=... python3 scripts/city.py <github-user> <output.svg> [--accent "#58A6FF"] [--theme dark|light]
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

ACCENT = "#58A6FF"

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    name
    login
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100, after: $after) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount weekday date } }
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "bg": "#0D1117",
        "card": "#161B22",
        "border": "#30363D",
        "fg": "#F0F6FC",
        "muted": "#8B949E",
        "dim": "#6E7681",
        "blue": "#58A6FF",
        "cyan": "#22D3EE",
        "violet": "#8B7CF6",
        "empty": ((22, 27, 34), (17, 21, 27), (13, 17, 23)),
        "wash": ".07",
    },
    "light": {
        "bg": "#FFFFFF",
        "card": "#F6F8FA",
        "border": "#D0D7DE",
        "fg": "#1F2328",
        "muted": "#656D76",
        "dim": "#8C959F",
        "blue": "#0969DA",
        "cyan": "#0891B2",
        "violet": "#6E40C9",
        "empty": ((235, 237, 240), (221, 225, 230), (208, 215, 222)),
        "wash": ".055",
    },
}


def shade(rgb, factor):
    return "#" + "".join(f"{max(0, min(255, round(c * factor))):02x}" for c in rgb)


def fetch(login, token):
    repos, after, user = [], None, None
    while True:
        body = json.dumps({"query": QUERY, "variables": {"login": login, "after": after}}).encode()
        req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
            "Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-city"})
        data = json.load(urllib.request.urlopen(req, timeout=60))
        if data.get("errors"):
            raise SystemExit(f"GitHub API error: {data['errors']}")
        user = data["data"]["user"]
        page = user["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    cc = user["contributionsCollection"]
    weeks = cc["contributionCalendar"]["weeks"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            size, color = langs.get(n, (0, e["node"]["color"] or "#8b949e"))
            langs[n] = (size + e["size"], color)
    days = [d for w in weeks for d in w["contributionDays"]]
    best, run = 0, 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        best = max(best, run)
    peak = max(days, key=lambda d: d["contributionCount"])
    return {
        "name": user["name"] or user["login"],
        "weeks": weeks,
        "total": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "forks": sum(r["forkCount"] for r in repos),
        "repos": user["repositories"]["totalCount"],
        "streak": best,
        "active": sum(1 for d in days if d["contributionCount"]),
        "peak": peak,
        "langs": sorted(langs.items(), key=lambda kv: -kv[1][0]),
    }


def level(cnt):
    return 0 if cnt == 0 else 1 if cnt < 3 else 2 if cnt < 6 else 3 if cnt < 10 else 4


FONT = 'font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif"'
MONO = 'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace"'


def countup(x, y, value, begin, size, fill, anchor="start", weight=700, suffix=""):
    steps = max(2, min(14, value + 1))
    out = []
    for k in range(steps):
        frac = 1 - (1 - k / (steps - 1)) ** 3
        v = round(value * frac)
        t = begin + k * .06
        nxt = f'<set attributeName="opacity" to="0" begin="{t + .06:.2f}s"/>' if k < steps - 1 else ""
        out.append(f'<text x="{x}" y="{y}" {FONT} font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" opacity="0">'
                   f'{v:,}{suffix}<set attributeName="opacity" to="1" begin="{t:.2f}s"/>{nxt}</text>')
    return "".join(out)


def appear(inner, begin, dy=10):
    return (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{begin:.2f}s" dur=".4s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" from="0 {dy}" to="0 0" begin="{begin:.2f}s" dur=".4s" fill="freeze"/>{inner}</g>')


def render(d, theme="dark"):
    t = THEMES[theme]
    accent = ACCENT if theme == "dark" else t["blue"]
    W, H = 1200, 680
    weeks = d["weeks"]
    n = len(weeks)
    wx, wy, dx, dy = 11.0, 6.4, -11.0, 6.4
    ox, oy, HMAX = 232, 224, 112
    mx = max(c["contributionCount"] for w in weeks for c in w["contributionDays"]) or 1
    cells = [(c, day["weekday"], day["contributionCount"], day["date"]) for c, w in enumerate(weeks) for day in w["contributionDays"]]
    cells.sort(key=lambda e: (e[0] + e[1], e[0]))

    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="3D contribution city with {d["total"]} contributions, {d["commits"]} commits, {d["prs"]} pull requests, and {d["streak"]} day streak.">',
        f'<defs><clipPath id="cc"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'<radialGradient id="cw" cx="38%" cy="46%" r="52%">'
        f'<stop offset="0" stop-color="{t["cyan"]}" stop-opacity="{t["wash"]}"/>'
        f'<stop offset=".55" stop-color="{t["violet"]}" stop-opacity=".03"/>'
        f'<stop offset="1" stop-color="{t["bg"]}" stop-opacity="0"/></radialGradient></defs>',
        f'<g clip-path="url(#cc)"><rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
        f'<rect width="{W}" height="{H}" fill="url(#cw)"/>',
    ]

    def P(c, r, h=0.0):
        return (ox + c * wx + r * dx, oy + c * wy + r * dy - h)

    def pts(ps):
        return " ".join(f"{round(a)},{round(b)}" for a, b in ps)

    # Subtle isometric horizon grid lines
    for row in (0, 7):
        x0, y0 = P(0, row)
        x1, y1 = P(n, row)
        o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{t["border"]}" stroke-opacity=".35" stroke-width="1"/>')

    LOOP, RIPPLE_START = 5.5, 3.8
    peak_xy = None
    for c, r, cnt, date in cells:
        lv = level(cnt)
        h = 2.0 if cnt == 0 else 8 + (HMAX - 8) * (cnt / mx) ** .6
        lift = 5 if cnt == 0 else 20
        # Restrained cyan (185) -> blue (212) -> violet (256) architectural ramp across the year
        hue = 188 + (c / max(n - 1, 1)) * 68
        sat = 64 if theme == "dark" else 68
        lt = 42 + 6 * lv if theme == "dark" else 56 - 5 * lv

        def faces(hh):
            A, B, C, D = P(c, r, hh), P(c + 1, r, hh), P(c + 1, r + 1, hh), P(c, r + 1, hh)
            b, cc_, dd = P(c + 1, r), P(c + 1, r + 1), P(c, r + 1)
            return [pts([A, B, C, D]), pts([B, C, cc_, b]), pts([D, C, cc_, dd])]

        flat, full, up = faces(0), faces(h), faces(h + lift)
        begin = .35 + c * .035
        p = .03 + c / max(n - 1, 1) * .8
        kt = f"0;{p:.3f};{p + .06:.3f};{p + .13:.3f};1"

        if lv == 0:
            face_cols = [shade(rgb, 1.0) for rgb in t["empty"]]
        else:
            face_cols = [
                f"hsl({hue:.0f},{sat}%,{lt}%)",
                f"hsl({hue:.0f},{sat}%,{max(lt - 11, 12)}%)",
                f"hsl({hue:.0f},{sat}%,{max(lt - 19, 8)}%)",
            ]

        g = []
        for i, (col, f0, f1, f2) in enumerate(zip(face_cols, flat, full, up)):
            flash = (
                f'<animate attributeName="fill" values="{col};{col};hsl({hue:.0f},85%,{min(lt + 18, 86)}%);{col};{col}" '
                f'keyTimes="{kt}" dur="{LOOP}s" begin="{RIPPLE_START}s" repeatCount="indefinite"/>'
                if (i == 0 and lv > 0) else ""
            )
            g.append(
                f'<polygon points="{f0}" fill="{col}">'
                f'<animate attributeName="points" from="{f0}" to="{f1}" begin="{begin:.2f}s" dur=".6s" fill="freeze"/>'
                f'<animate attributeName="points" values="{f1};{f1};{f2};{f1};{f1}" keyTimes="{kt}" dur="{LOOP}s" begin="{RIPPLE_START}s" repeatCount="indefinite"/>'
                f'{flash}</polygon>'
            )
        o.append("".join(g))
        if date == d["peak"]["date"]:
            peak_xy = (P(c + .5, r + .5, h), begin)

    if peak_xy and d["peak"]["contributionCount"]:
        (px, py), b = peak_xy
        day = dt.date.fromisoformat(d["peak"]["date"]).strftime("%d %b %Y").lstrip("0")
        left = px > 580
        lx = px - 196 if left else px + 26
        ly = max(130, py - 56)
        inner = (
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="8" fill="{t["cyan"]}" fill-opacity=".22">'
            f'<animate attributeName="r" values="6;13;6" dur="2.2s" repeatCount="indefinite"/></circle>'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="{t["cyan"]}"/>'
            f'<path d="M{px:.1f} {py:.1f} L{lx + (168 if left else 0):.1f} {ly + 23:.1f}" stroke="{t["cyan"]}" stroke-width="1.2" stroke-dasharray="3 3"/>'
            f'<rect x="{lx:.1f}" y="{ly:.1f}" width="168" height="46" rx="8" fill="{t["card"]}" stroke="{t["cyan"]}" stroke-opacity=".5" stroke-width="1"/>'
            f'<text x="{lx + 12:.1f}" y="{ly + 19:.1f}" {MONO} font-size="11" fill="{t["cyan"]}">peak · {day}</text>'
            f'<text x="{lx + 12:.1f}" y="{ly + 37:.1f}" {FONT} font-size="14" font-weight="600" fill="{t["fg"]}">{d["peak"]["contributionCount"]} contributions</text>'
        )
        o.append(appear(inner, b + 1.0, 6))

    # Header
    o.append(f'<text x="36" y="46" {MONO} font-size="12" font-weight="600" letter-spacing="1" fill="{t["cyan"]}">// 3d-contribution-city</text>')
    o.append(countup(36, 94, d["total"], .3, 40, t["fg"]))
    o.append(appear(f'<text x="36" y="120" {FONT} font-size="15" fill="{t["muted"]}">contributions in the last 12 months · {d["active"]} active days</text>', .9, 4))

    # Stat tiles
    tiles = [
        ("Commits", d["commits"], "12 months", accent),
        ("Pull requests", d["prs"], "12 months", t["cyan"]),
        ("Stars earned", d["stars"], "public repos", t["fg"]),
        ("Forks", d["forks"], "public repos", t["fg"]),
        ("Public repos", d["repos"], "owned", t["fg"]),
        ("Best streak", d["streak"], "days in a row", t["violet"]),
    ]
    x0, y0, tw, th, gap = 860, 72, 148, 82, 12
    for i, (label, val, sub, val_col) in enumerate(tiles):
        x, y = x0 + (i % 2) * (tw + gap), y0 + (i // 2) * (th + gap)
        b = .7 + i * .12
        inner = (
            f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="8" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="{x + 14}" y="{y + 23}" {FONT} font-size="12.5" fill="{t["muted"]}">{label}</text>'
            f'<text x="{x + 14}" y="{y + 71}" {MONO} font-size="10.5" fill="{t["dim"]}">{sub}</text>'
        )
        o.append(appear(inner, b, 6))
        o.append(countup(x + 14, y + 54, val, b + .2, 24, val_col))

    # Top languages donut
    total = sum(v[0] for _, v in d["langs"]) or 1
    top = d["langs"][:5]
    rest = total - sum(v[0] for _, v in top)
    parts = [(nm, v[0], v[1]) for nm, v in top] + ([("Other", rest, t["dim"])] if rest > 0 else [])
    cx, cy, R = 918, 520, 52
    circ = 2 * math.pi * R
    o.append(appear(
        f'<text x="{x0}" y="{cy - 86}" {FONT} font-size="14" font-weight="600" fill="{t["fg"]}">Top languages</text>'
        f'<text x="{x0 + 308}" y="{cy - 86}" {MONO} font-size="11" fill="{t["dim"]}" text-anchor="end">by code size</text>',
        1.4, 4
    ))
    seg, acc = [], 0.0
    for i, (nm, size, color) in enumerate(parts):
        ln = size / total * circ
        b = 1.6 + i * .14
        seg.append(
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{color}" stroke-width="16" '
            f'stroke-dasharray="0 {circ:.1f}" stroke-dashoffset="{-acc:.1f}">'
            f'<animate attributeName="stroke-dasharray" from="0 {circ:.1f}" to="{max(ln - 2, .5):.1f} {circ:.1f}" begin="{b:.2f}s" dur=".5s" fill="freeze"/></circle>'
        )
        acc += ln
        ly = cy - 58 + i * 23
        o.append(appear(
            f'<circle cx="{x0 + 132}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{x0 + 144}" y="{ly}" {FONT} font-size="13" fill="{t["fg"]}">{nm}</text>'
            f'<text x="{x0 + 308}" y="{ly}" {MONO} font-size="12" fill="{t["muted"]}" text-anchor="end">{size / total * 100:.1f}%</text>',
            b, 4
        ))
    o.append(f'<g transform="rotate(-90 {cx} {cy})">{"".join(seg)}</g>')
    o.append(f'<text x="{cx}" y="{cy + 5}" {FONT} font-size="17" font-weight="700" fill="{t["fg"]}" text-anchor="middle">{len(d["langs"])}</text>')
    o.append(f'<text x="{cx}" y="{cy + 20}" {FONT} font-size="10.5" fill="{t["muted"]}" text-anchor="middle">languages</text>')

    o.append(f'<text x="36" y="{H - 24}" {MONO} font-size="11.5" fill="{t["dim"]}">One building per day · height reflects daily contributions · updated {dt.date.today():%d %b %Y}</text>')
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
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(fetch(login, token), theme=theme))
    print(f"wrote {out}")
