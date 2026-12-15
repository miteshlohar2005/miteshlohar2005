"""Build balanced, handcrafted SVG panels (dark & light) and README.md from profile.json.

Design system: 75% neutral dark surfaces (#0D1117 / #161B22), 20% selective accents
(blue, cyan, muted violet), 5% subtle atmospheric craft (5-8% opacity washes,
faint technical grid, wireframe sphere, career timeline, distinct project & achievement identities).

Usage: python3 scripts/build_panels.py profile.json .
"""
import base64
import html
import json
import pathlib
import sys
import textwrap
import urllib.request

SANS = 'font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif"'
MONO = 'font-family="ui-monospace,SFMono-Regular,\'SF Mono\',Menlo,Consolas,monospace"'

THEMES = {
    "dark": {
        "bg": "#0D1117",
        "card": "#161B22",
        "elevated": "#1C2128",
        "border": "#30363D",
        "divider": "#21262D",
        "fg": "#F0F6FC",
        "muted": "#8B949E",
        "dim": "#6E7681",
        "blue": "#58A6FF",
        "cyan": "#22D3EE",
        "violet": "#8B7CF6",
        "green": "#3FB950",
        "gold": "#E3B341",
        "red": "#E5534B",
        "grid_op": ".045",
        "wash_op": ".07",
    },
    "light": {
        "bg": "#FFFFFF",
        "card": "#F6F8FA",
        "elevated": "#FFFFFF",
        "border": "#D0D7DE",
        "divider": "#EAECEF",
        "fg": "#1F2328",
        "muted": "#656D76",
        "dim": "#8C959F",
        "blue": "#0969DA",
        "cyan": "#0891B2",
        "violet": "#6E40C9",
        "green": "#1A7F37",
        "gold": "#9A6700",
        "red": "#CF222E",
        "grid_op": ".05",
        "wash_op": ".06",
    },
}


def esc(s):
    return html.escape(str(s), quote=True)


def fit(text, size, max_w, em=.54):
    return round(min(size, max_w / max(1, len(text) * em)), 1)


def hero(p, t):
    W, H = 1200, 260
    name = p["name"]
    ns = fit(name, 46, 780, .55)
    cmd = p.get("hero_cmd", "./mitesh --stack fullstack-ai")
    cw = len(cmd) * 7.9
    roles = p["roles"]
    role_svg = f' <tspan fill="{t["blue"]}">/</tspan> '.join(esc(r) for r in roles)
    badge = p.get("hero_badge", "1× Hackathon Winner")
    bw = round(len(badge) * 7.6 + 44)

    # Wireframe isometric lattice + rotating orbit + constellation nodes on the right
    sphere = (
        f'<g transform="translate(1010 132)">'
        f'<circle r="86" fill="none" stroke="{t["border"]}" stroke-width="1" stroke-dasharray="3 5"/>'
        f'<circle r="62" fill="none" stroke="{t["blue"]}" stroke-opacity=".28" stroke-width="1"/>'
        f'<ellipse rx="62" ry="22" fill="none" stroke="{t["cyan"]}" stroke-opacity=".35" stroke-width="1" transform="rotate(-24)"/>'
        f'<ellipse rx="62" ry="22" fill="none" stroke="{t["violet"]}" stroke-opacity=".32" stroke-width="1" transform="rotate(28)"/>'
        f'<ellipse rx="24" ry="62" fill="none" stroke="{t["blue"]}" stroke-opacity=".24" stroke-width="1"/>'
        f'<line x1="-74" y1="0" x2="74" y2="0" stroke="{t["border"]}" stroke-width="1" stroke-opacity=".6"/>'
        f'<line x1="0" y1="-74" x2="0" y2="74" stroke="{t["border"]}" stroke-width="1" stroke-opacity=".6"/>'
        f'<g><circle cx="62" cy="0" r="3.5" fill="{t["cyan"]}"/>'
        f'<circle cx="-62" cy="0" r="2.8" fill="{t["violet"]}"/>'
        f'<animateTransform attributeName="transform" type="rotate" from="0 0 0" to="360 0 0" dur="22s" repeatCount="indefinite"/></g>'
        f'<g><circle cx="0" cy="-86" r="3" fill="{t["blue"]}"/>'
        f'<animateTransform attributeName="transform" type="rotate" from="40 0 0" to="-320 0 0" dur="30s" repeatCount="indefinite"/></g>'
        f'<circle r="14" fill="{t["bg"]}" stroke="{t["blue"]}" stroke-opacity=".5" stroke-width="1.2"/>'
        f'<text y="4" text-anchor="middle" {MONO} font-size="11" font-weight="700" fill="{t["blue"]}">&lt;/&gt;</text>'
        f'</g>'
    )

    trophy = (
        f'<path d="M4 2h8v4a4 4 0 0 1-8 0V2Zm-2 1h2v3a2 2 0 0 1-2-2V3Zm10 0h2v1a2 2 0 0 1-2 2V3ZM7 10h2v3H7v-3Zm-2 3h6v1.5H5V13Z" '
        f'fill="{t["gold"]}" transform="translate(52 187) scale(.95)"/>'
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(name)}. {esc(" / ".join(roles))}.">'
        f'<defs>'
        f'<clipPath id="hc"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'<pattern id="hg" width="28" height="28" patternUnits="userSpaceOnUse">'
        f'<path d="M28 0H0V28" fill="none" stroke="{t["fg"]}" stroke-opacity="{t["grid_op"]}" stroke-width="1"/></pattern>'
        f'<radialGradient id="hw" cx="84%" cy="35%" r="55%">'
        f'<stop offset="0" stop-color="{t["blue"]}" stop-opacity="{t["wash_op"]}"/>'
        f'<stop offset=".55" stop-color="{t["violet"]}" stop-opacity=".03"/>'
        f'<stop offset="1" stop-color="{t["bg"]}" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="ht"><rect x="70" y="30" width="0" height="24">'
        f'<animate attributeName="width" values="0;{cw:.1f}" dur="1.3s" begin=".2s" fill="freeze"/></rect></clipPath>'
        f'</defs>'
        f'<g clip-path="url(#hc)">'
        f'<rect width="{W}" height="{H}" fill="{t["card"]}"/>'
        f'<rect width="{W}" height="{H}" fill="url(#hg)"/>'
        f'<rect width="{W}" height="{H}" fill="url(#hw)"/>'
        f'<g {MONO} font-size="13">'
        f'<text x="40" y="48" fill="{t["cyan"]}">~ $</text>'
        f'<text x="71" y="48" fill="{t["muted"]}" clip-path="url(#ht)">{esc(cmd)}</text>'
        f'<rect x="71" y="36" width="7" height="14" rx="1" fill="{t["blue"]}">'
        f'<animate attributeName="x" values="71;{73 + cw:.1f}" dur="1.3s" begin=".2s" fill="freeze"/>'
        f'<animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/></rect></g>'
        f'<text x="40" y="108" {SANS} font-size="{ns}" font-weight="700" letter-spacing="-1" fill="{t["fg"]}">{esc(name)}</text>'
        f'<text x="40" y="146" {SANS} font-size="18.5" font-weight="500" fill="{t["muted"]}">{role_svg}</text>'
        f'<rect x="40" y="178" width="{bw}" height="34" rx="8" fill="{t["bg"]}" stroke="{t["gold"]}" stroke-opacity=".45" stroke-width="1"/>'
        f'{trophy}'
        f'<text x="74" y="200" {SANS} font-size="13.5" font-weight="600" fill="{t["fg"]}">{esc(badge)}</text>'
        f'<circle cx="{40 + bw + 22}" cy="195" r="4" fill="{t["green"]}"><animate attributeName="opacity" values="1;.45;1" dur="2.2s" repeatCount="indefinite"/></circle>'
        f'<text x="{40 + bw + 34}" y="200" {SANS} font-size="13.5" fill="{t["muted"]}">Open to SWE &amp; AI Engineering roles</text>'
        f'{sphere}'
        f'</g>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{t["border"]}" stroke-width="1"/>'
        f'</svg>'
    )


def social_icon(kind, t):
    if kind == "linkedin":
        c = "#0A66C2" if t["bg"] == "#FFFFFF" else t["blue"]
        return (
            f'<rect x="-11" y="-11" width="22" height="22" rx="5" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-opacity=".45" stroke-width="1"/>'
            f'<text y="4.5" text-anchor="middle" {SANS} font-size="12.5" font-weight="700" fill="{c}">in</text>',
            c,
        )
    if kind == "website":
        c = t["cyan"]
        return (
            f'<circle r="11" fill="{c}" fill-opacity=".14" stroke="{c}" stroke-opacity=".45" stroke-width="1"/>'
            f'<circle r="6.5" fill="none" stroke="{c}" stroke-width="1.3"/>'
            f'<ellipse rx="3" ry="6.5" fill="none" stroke="{c}" stroke-width="1.1"/>'
            f'<path d="M-6.5 0 H6.5" stroke="{c}" stroke-width="1.1"/>',
            c,
        )
    c = t["fg"]
    gh_path = (
        "M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 "
        "0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13"
        "-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66"
        ".07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15"
        "-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 "
        "1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 "
        "1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 "
        "1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0 0 16 8c0-4.42-3.58-8-8-8Z"
    )
    return f'<g transform="translate(-8 -8) scale(1)"><path d="{gh_path}" fill="{c}"/></g>', t["violet"]


def link_button(link, t):
    W, H = 390, 56
    icon_svg, accent = social_icon(link["kind"], t)
    handle = link["handle"]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(link["label"])}: {esc(handle)}">'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="10" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>'
        f'<rect x="1" y="12" width="3" height="{H - 24}" rx="1.5" fill="{accent}" fill-opacity=".85"/>'
        f'<g transform="translate(30 {H / 2})">{icon_svg}</g>'
        f'<text x="54" y="24" {SANS} font-size="11.5" font-weight="500" fill="{t["muted"]}">{esc(link["label"])}</text>'
        f'<text x="54" y="42" {SANS} font-size="{fit(handle, 14, 280, .54)}" font-weight="600" fill="{t["fg"]}">{esc(handle)}</text>'
        f'<text x="{W - 18}" y="{H / 2 + 5}" text-anchor="end" {MONO} font-size="14" fill="{accent}">-&gt;</text>'
        f'</svg>'
    )


def about(p, t):
    W, H = 1200, 162
    head = p.get("headline", "")
    parts = p.get("about_parts", [])
    spans = "".join(f'<tspan fill="{t.get(part["tone"], t["muted"])}" font-weight="{"500" if part["tone"] != "muted" else "400"}">{esc(part["text"])}</tspan>' for part in parts)
    now = p.get("now", "")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(head)}">'
        f'<defs><linearGradient id="ab" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{t["blue"]}"/><stop offset=".5" stop-color="{t["cyan"]}"/><stop offset="1" stop-color="{t["violet"]}"/></linearGradient></defs>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>'
        f'<rect x="1" y="20" width="3" height="{H - 40}" rx="1.5" fill="url(#ab)"/>'
        f'<text x="32" y="36" {MONO} font-size="12" font-weight="600" fill="{t["blue"]}">// about</text>'
        f'<text x="32" y="68" {SANS} font-size="19.5" font-weight="600" fill="{t["fg"]}">{esc(head)}</text>'
        f'<text x="32" y="98" {SANS} font-size="15" fill="{t["muted"]}">{spans}</text>'
        f'<circle cx="37" cy="130" r="3.8" fill="{t["green"]}"/>'
        f'<text x="50" y="134" {SANS} font-size="13.5" fill="{t["muted"]}">Exploring: <tspan fill="{t["fg"]}" font-weight="500">{esc(now)}</tspan></text>'
        f'</svg>'
    )


def exp_icon(kind, c):
    if kind == "code":
        return f'<path d="M-4 -3.5 L-7.5 0 L-4 3.5 M4 -3.5 L7.5 0 L4 3.5 M1.5 -5 L-1.5 5" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    if kind == "layers":
        return f'<path d="M0 -6 L7 -2 L0 2 L-7 -2 Z M-7 2 L0 6 L7 2" fill="none" stroke="{c}" stroke-width="1.4" stroke-linejoin="round"/>'
    return f'<path d="M0 -7 L1.8 -1.8 L7 0 L1.8 1.8 L0 7 L-1.8 1.8 L-7 0 L-1.8 -1.8 Z" fill="none" stroke="{c}" stroke-width="1.4" stroke-linejoin="round"/>'


def ach_icon(kind, t):
    if kind == "trophy":
        c = t["gold"]
        return f'<path d="M-4 -6h8v3.5a4 4 0 0 1-8 0V-6Zm-2.5 1H-4v3a2 2 0 0 1-2.5-2v-1Zm10.5 0h2.5v1a2 2 0 0 1-2.5 2v-3ZM-1 2.5h2v3h-2v-3ZM-3.5 5.5h7V7h-7V5.5Z" fill="{c}"/>', c
    if kind == "google":
        c = t["blue"]
        return (
            '<circle cx="-3.5" cy="-3.5" r="2.2" fill="#4285F4"/>'
            '<circle cx="3.5" cy="-3.5" r="2.2" fill="#EA4335"/>'
            '<circle cx="-3.5" cy="3.5" r="2.2" fill="#FBBC05"/>'
            '<circle cx="3.5" cy="3.5" r="2.2" fill="#34A853"/>'
        ), c
    if kind == "ribbon":
        c = t["red"]
        return f'<path d="M-3 -6 C-3 -8, 3 -8, 3 -6 C3 -3, 0 0, -4.5 6.5 L-6 5 C-2 -0.5, 0.5 -3.5, 0.5 -5.5 C0.5 -6.2, -0.5 -6.2, -0.5 -5.5 C-0.5 -3.5, 2 -0.5, 6 5 L4.5 6.5 C0 0, -3 -3, -3 -6 Z" fill="{c}"/>', c
    c = t["blue"]
    return f'<path d="M0 -6 L8 -2 L0 2 L-8 -2 Z M-5 0.5 V4.5 C-5 6, 5 6, 5 4.5 V0.5 M7 -1.5 V4.5" fill="none" stroke="{c}" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round"/>', c


def experience_and_achievements(p, t):
    W, H = 1200, 344
    exps = p.get("experience", [])
    achs = p.get("achievements", [])

    # Left: Vertical Career Timeline
    tl = [
        f'<defs><linearGradient id="tl" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{t["cyan"]}"/><stop offset=".5" stop-color="{t["blue"]}"/><stop offset="1" stop-color="{t["violet"]}"/></linearGradient></defs>',
        f'<text x="2" y="20" {MONO} font-size="12" font-weight="600" letter-spacing="1" fill="{t["blue"]}">CAREER TIMELINE</text>',
        f'<line x1="20" y1="86" x2="20" y2="278" stroke="url(#tl)" stroke-width="2" stroke-opacity=".55"/>',
    ]
    for i, item in enumerate(exps):
        cy = 86 + i * 96
        top = cy - 38
        col = t[item.get("tone", "blue")]
        tl.append(
            f'<circle cx="20" cy="{cy}" r="11" fill="{t["bg"]}" stroke="{col}" stroke-width="1.8"/>'
            f'<g transform="translate(20 {cy})">{exp_icon(item.get("icon", "code"), col)}</g>'
            f'<line x1="31" y1="{cy}" x2="48" y2="{cy}" stroke="{t["border"]}" stroke-width="1.2"/>'
            f'<rect x="48.5" y="{top + .5}" width="570" height="76" rx="10" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<rect x="49" y="{top + 14}" width="3" height="48" rx="1.5" fill="{col}"/>'
            f'<text x="68" y="{top + 31}" {SANS} font-size="{fit(item["company"], 16.5, 290, .55)}" font-weight="600" fill="{t["fg"]}">{esc(item["company"])}</text>'
            f'<text x="600" y="{top + 31}" text-anchor="end" {MONO} font-size="12" fill="{col}">{esc(item["period"])}</text>'
            f'<text x="68" y="{top + 54}" {SANS} font-size="14" fill="{t["muted"]}">{esc(item["role"])}</text>'
        )

    # Right: Distinct Achievement Identity Cards
    ac = [f'<text x="652" y="20" {MONO} font-size="12" font-weight="600" letter-spacing="1" fill="{t["violet"]}">ACHIEVEMENTS &amp; LEADERSHIP</text>']
    for i, item in enumerate(achs):
        top = 48 + i * 72
        svg_ic, col = ach_icon(item["kind"], t)
        ac.append(
            f'<rect x="652.5" y="{top + .5}" width="547" height="60" rx="10" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<rect x="653" y="{top + 12}" width="3" height="36" rx="1.5" fill="{col}" fill-opacity=".85"/>'
            f'<rect x="670" y="{top + 13}" width="34" height="34" rx="8" fill="{col}" fill-opacity=".10" stroke="{col}" stroke-opacity=".28" stroke-width="1"/>'
            f'<g transform="translate(687 {top + 30})">{svg_ic}</g>'
            f'<text x="718" y="{top + 27}" {SANS} font-size="{fit(item["title"], 14.8, 464, .54)}" font-weight="600" fill="{t["fg"]}">{esc(item["title"])}</text>'
            f'<text x="718" y="{top + 46}" {SANS} font-size="12.5" fill="{t["muted"]}">{esc(item["sub"])}</text>'
        )

    label = "Career timeline and achievements"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">'
        f'{"".join(tl)}{"".join(ac)}</svg>'
    )


def section_header(title, sub, accent_key, t):
    W, H = 1200, 38
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(title)}: {esc(sub)}">'
        f'<text x="2" y="22" {MONO} font-size="12" font-weight="600" letter-spacing="1" fill="{t[accent_key]}">{esc(title)}</text>'
        f'<text x="{W - 2}" y="22" text-anchor="end" {SANS} font-size="13" fill="{t["muted"]}">{esc(sub)}</text>'
        f'<line x1="0" y1="36" x2="{W}" y2="36" stroke="{t["border"]}" stroke-width="1"/></svg>'
    )


def project_icon(kind, c):
    if kind == "brain":
        return f'<circle cx="0" cy="-4" r="2.2" fill="{c}"/><circle cx="-5" cy="3" r="2.2" fill="{c}"/><circle cx="5" cy="3" r="2.2" fill="{c}"/><path d="M0 -4 L-5 3 M0 -4 L5 3 M-5 3 L5 3" stroke="{c}" stroke-width="1.3"/>'
    if kind == "shield":
        return f'<path d="M0 -7 L6 -4.5 V0.5 C6 4.5, 3 6.8, 0 7.8 C-3 6.8, -6 4.5, -6 0.5 V-4.5 Z" fill="none" stroke="{c}" stroke-width="1.5" stroke-linejoin="round"/><circle cx="0" cy="0" r="1.6" fill="{c}"/>'
    if kind == "map":
        return f'<path d="M0 -7 C-3.3 -7, -6 -4.3, -6 -1 C-6 3.2, 0 7.5, 0 7.5 C0 7.5, 6 3.2, 6 -1 C6 -4.3, 3.3 -7, 0 -7 Z" fill="none" stroke="{c}" stroke-width="1.5"/><circle cx="0" cy="-1" r="2" fill="{c}"/>'
    return f'<rect x="-5.5" y="-6.5" width="11" height="10.5" rx="2.5" fill="none" stroke="{c}" stroke-width="1.4"/><line x1="-5.5" y1="-1" x2="5.5" y2="-1" stroke="{c}" stroke-width="1.2"/><path d="M-3.5 4 L-5.5 7 M3.5 4 L5.5 7" stroke="{c}" stroke-width="1.4" stroke-linecap="round"/>'


def project_card(pr, t, user):
    W, H = 588, 174
    name = pr["repo"]
    col = t[pr.get("tone", "blue")]
    lines = textwrap.wrap(pr.get("description", ""), 54)[:2]
    desc = "".join(f'<text x="26" y="{82 + i * 21}" {SANS} font-size="14.2" fill="{t["muted"]}">{esc(line)}</text>' for i, line in enumerate(lines))

    # Language + tags along bottom row
    lang, lc = pr.get("language", ""), pr.get("language_color", t["muted"])
    tags_svg = [
        f'<circle cx="31" cy="142" r="4.5" fill="{lc}"/>',
        f'<text x="42" y="146" {SANS} font-size="12.5" font-weight="500" fill="{t["fg"]}">{esc(lang)}</text>',
    ]
    tx = round(42 + len(lang) * 7.2 + 16)
    for tag in pr.get("tags", [])[:3]:
        tw = round(len(tag) * 7.0 + 18)
        tags_svg.append(
            f'<rect x="{tx}" y="130" width="{tw}" height="23" rx="6" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="{tx + tw / 2:.1f}" y="145.5" text-anchor="middle" {MONO} font-size="11" fill="{t["muted"]}">{esc(tag)}</text>'
        )
        tx += tw + 8

    gh_mark = (
        "M6 0C2.68 0 0 2.68 0 6c0 2.65 1.72 4.9 4.1 5.69.3.06.41-.13.41-.29 "
        "0-.14-.01-.62-.01-1.12-1.51.28-1.9-.37-2.02-.71-.07-.17-.36-.71-.61-.85"
        "-.21-.11-.51-.39-.01-.4.47-.01.81.44.92.62.54.91 1.4.65 1.75.5.05-.39"
        ".21-.65.38-.8-1.33-.15-2.73-.67-2.73-2.96 0-.65.23-1.19.62-1.61-.06-.15"
        "-.27-.77.06-1.6 0 0 .5-.16 1.65.62.48-.13.99-.2 1.5-.2.51 0 1.02.07 "
        "1.5.2 1.15-.78 1.65-.62 1.65-.62.33.83.12 1.45.06 1.6.39.42.62.96.62 "
        "1.61 0 2.3-1.4 2.81-2.74 2.96.22.19.41.55.41 1.11 0 .8-.01 1.45-.01 "
        "1.65 0 .16.11.35.41.29A6.01 6.01 0 0 0 12 6c0-3.32-2.68-6-6-6Z"
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(name)}: {esc(pr.get("description", ""))}">'
        f'<defs><clipPath id="pc"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
        f'<radialGradient id="pw" cx="92%" cy="10%" r="55%"><stop offset="0" stop-color="{col}" stop-opacity=".07"/><stop offset="1" stop-color="{t["card"]}" stop-opacity="0"/></radialGradient></defs>'
        f'<g clip-path="url(#pc)">'
        f'<rect width="{W}" height="{H}" fill="{t["card"]}"/>'
        f'<rect width="{W}" height="{H}" fill="url(#pw)"/>'
        f'<rect x="0" y="0" width="{W}" height="2.5" fill="{col}" fill-opacity=".85"/>'
        f'<rect x="26" y="22" width="34" height="34" rx="8" fill="{col}" fill-opacity=".11" stroke="{col}" stroke-opacity=".35" stroke-width="1"/>'
        f'<g transform="translate(43 39)">{project_icon(pr.get("icon", "brain"), col)}</g>'
        f'<text x="72" y="38" {SANS} font-size="18" font-weight="600" fill="{t["fg"]}">{esc(name)}</text>'
        f'<text x="72" y="54" {MONO} font-size="11.5" fill="{t["dim"]}">{esc(user)}/{esc(name)}</text>'
        f'<g transform="translate({W - 50} 26)"><path d="{gh_mark}" fill="{t["muted"]}"/></g>'
        f'<text x="{W - 22}" y="37" text-anchor="end" {MONO} font-size="13" fill="{col}">-&gt;</text>'
        f'{desc}'
        f'{"".join(tags_svg)}'
        f'</g>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{t["border"]}" stroke-width="1"/>'
        f'</svg>'
    )


def fetch_icon_group(ids, theme_name):
    url = f"https://skillicons.dev/icons?i={','.join(ids)}&theme={theme_name}"
    req = urllib.request.Request(url, headers={"User-Agent": "github-profile-alive"})
    b64 = base64.b64encode(urllib.request.urlopen(req, timeout=30).read()).decode()
    w = (len(ids) * 300 - 44) * 48 / 256
    return b64, w, 48.0


def tools(p, t, theme_name):
    W, H = 1200, 316
    cats = p["skill_categories"]
    lang_b64, lw, lh = fetch_icon_group(cats["languages"], theme_name)
    fe_b64, fw, fh = fetch_icon_group(cats["frontend"], theme_name)
    be_b64, bw, bh = fetch_icon_group(cats["backend"], theme_name)
    db_b64, dw, dh = fetch_icon_group(cats["databases"], theme_name)

    def cat_box(x, y, w, h, title, col, inner):
        return (
            f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="12" fill="{t["card"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="{x + 22}" y="{y + 30}" {MONO} font-size="11.5" font-weight="600" letter-spacing=".8" fill="{col}">{esc(title)}</text>'
            f'{inner}'
        )

    # Row 1: Programming Languages (0..384), Frontend (404..668), Backend (688..1200)
    b1 = f'<image x="22" y="54" width="{lw}" height="{lh}" href="data:image/svg+xml;base64,{lang_b64}"/>'
    b2 = f'<image x="426" y="54" width="{fw}" height="{fh}" href="data:image/svg+xml;base64,{fe_b64}"/>'

    be_pills = []
    for i, tag in enumerate(cats["backend_tags"]):
        py = 48 + i * 32
        tw = round(len(tag) * 7.4 + 24)
        be_pills.append(
            f'<rect x="946" y="{py}" width="{tw}" height="26" rx="6" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="{946 + tw / 2:.1f}" y="{py + 17}" text-anchor="middle" {MONO} font-size="11.5" fill="{t["fg"]}">{esc(tag)}</text>'
        )
    b3 = f'<image x="710" y="54" width="{bw}" height="{bh}" href="data:image/svg+xml;base64,{be_b64}"/>' + "".join(be_pills)

    # Row 2: Databases & Infrastructure (0..668), AI & Generative AI (688..1200)
    b4 = (
        f'<image x="22" y="218" width="{dw}" height="{dh}" href="data:image/svg+xml;base64,{db_b64}"/>'
        f'<text x="380" y="246" {SANS} font-size="13" fill="{t["muted"]}">SQL · NoSQL · Caching · Containers · VCS</text>'
    )

    ai_pills = []
    ax = 710
    for tag in cats["ai_tags"]:
        tw = round(len(tag) * 8.2 + 30)
        ai_pills.append(
            f'<rect x="{ax}" y="224" width="{tw}" height="34" rx="8" fill="{t["violet"]}" fill-opacity=".12" stroke="{t["violet"]}" stroke-opacity=".45" stroke-width="1"/>'
            f'<text x="{ax + tw / 2:.1f}" y="245" text-anchor="middle" {MONO} font-size="12.5" font-weight="600" fill="{t["fg"]}">{esc(tag)}</text>'
        )
        ax += tw + 12

    b5 = (
        f'<text x="710" y="206" {SANS} font-size="13.5" fill="{t["muted"]}">Production retrieval pipelines, multi-agent orchestration &amp; APIs</text>'
        + "".join(ai_pills)
    )

    svg_body = (
        cat_box(0, 10, 384, 134, "PROGRAMMING LANGUAGES", t["blue"], b1) +
        cat_box(404, 10, 264, 134, "FRONTEND DEVELOPMENT", t["cyan"], b2) +
        cat_box(688, 10, 512, 134, "BACKEND DEVELOPMENT", t["green"], b3) +
        cat_box(0, 166, 668, 134, "DATABASES & INFRASTRUCTURE", t["blue"], b4) +
        cat_box(688, 166, 512, 134, "AI & GENERATIVE AI", t["violet"], b5)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        f'aria-label="Technical skills across Programming Languages, Frontend, Backend, Databases &amp; Infrastructure, and AI &amp; Generative AI.">'
        f'{svg_body}</svg>'
    )


def picture(dark_src, light_src, alt, width="100%"):
    return (
        f'  <picture>\n'
        f'    <source media="(prefers-color-scheme: dark)" srcset="{esc(dark_src)}">\n'
        f'    <source media="(prefers-color-scheme: light)" srcset="{esc(light_src)}">\n'
        f'    <img src="{esc(dark_src)}" width="{width}" alt="{esc(alt)}">\n'
        f'  </picture>'
    )


def linked_picture(href, dark_src, light_src, alt, width):
    return (
        f'  <a href="{esc(href)}">'
        f'<picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="{esc(dark_src)}">'
        f'<source media="(prefers-color-scheme: light)" srcset="{esc(light_src)}">'
        f'<img src="{esc(dark_src)}" width="{width}" alt="{esc(alt)}">'
        f'</picture></a>'
    )


def main():
    cfg_path, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    p = json.loads(cfg_path.read_text(encoding="utf-8"))
    user = p["username"]

    (out / "assets").mkdir(parents=True, exist_ok=True)
    (out / "profile").mkdir(exist_ok=True)

    for theme_name, t in THEMES.items():
        (out / f"assets/hero-{theme_name}.svg").write_text(hero(p, t), encoding="utf-8")
        for i, l in enumerate(p.get("links", [])[:4]):
            (out / f"assets/link-{i + 1}-{theme_name}.svg").write_text(link_button(l, t), encoding="utf-8")
        (out / f"assets/about-{theme_name}.svg").write_text(about(p, t), encoding="utf-8")
        (out / f"assets/experience-{theme_name}.svg").write_text(experience_and_achievements(p, t), encoding="utf-8")
        (out / f"assets/section-projects-{theme_name}.svg").write_text(
            section_header("FEATURED PROJECTS", "Selected engineering work", "cyan", t), encoding="utf-8"
        )
        for i, pr in enumerate(p.get("projects", [])[:4]):
            (out / f"assets/project-{i + 1}-{theme_name}.svg").write_text(project_card(pr, t, user), encoding="utf-8")
        (out / f"assets/section-skills-{theme_name}.svg").write_text(
            section_header("TECHNICAL SKILLS", "Categorized stack & AI capabilities", "blue", t), encoding="utf-8"
        )
        (out / f"assets/tools-{theme_name}.svg").write_text(tools(p, t, theme_name), encoding="utf-8")
        (out / f"assets/section-activity-{theme_name}.svg").write_text(
            section_header("CONTRIBUTION ACTIVITY", "Interactive real-time visualizations · updated daily", "violet", t), encoding="utf-8"
        )

    links = p.get("links", [])[:4]
    lw = f"{96 // len(links)}%"
    projects = p.get("projects", [])[:4]
    roles_str = " / ".join(p["roles"])

    md = [
        '<p align="center">\n' + picture("assets/hero-dark.svg", "assets/hero-light.svg", f'{p["name"]} — {roles_str}') + '\n</p>',
        '<p align="center">\n' + "\n".join(
            linked_picture(l["url"], f"assets/link-{i + 1}-dark.svg", f"assets/link-{i + 1}-light.svg", f'{l["label"]} {l["handle"]}', lw)
            for i, l in enumerate(links)
        ) + '\n</p>',
        '<p align="center">\n' + picture("assets/about-dark.svg", "assets/about-light.svg", p.get("headline", "")) + '\n</p>',
        '<p align="center">\n' + picture("assets/experience-dark.svg", "assets/experience-light.svg", "Career timeline and achievements") + '\n</p>',
        '<p align="center">\n' + picture("assets/section-projects-dark.svg", "assets/section-projects-light.svg", "Featured projects") + '\n</p>',
        '<p align="center">\n' + "\n".join(
            linked_picture(f'https://github.com/{user}/{pr["repo"]}', f"assets/project-{i + 1}-dark.svg", f"assets/project-{i + 1}-light.svg", f'{pr["repo"]}: {pr.get("description", "")}', "49%")
            for i, pr in enumerate(projects)
        ) + '\n</p>',
        '<p align="center">\n' + picture("assets/section-skills-dark.svg", "assets/section-skills-light.svg", "Technical skills") + '\n</p>',
        '<p align="center">\n' + picture("assets/tools-dark.svg", "assets/tools-light.svg", "Technical skills categorized across languages, frontend, backend, databases, and AI") + '\n</p>',
        '<p align="center">\n' + picture("assets/section-activity-dark.svg", "assets/section-activity-light.svg", "Contribution activity") + '\n</p>',
        '<p align="center">\n' + picture(
            "profile/city-3d-dark.svg",
            "profile/city-3d-light.svg",
            f"{user}'s last 12 months of contributions as an animated 3D city with real GitHub statistics. Updated daily.",
        ) + '\n</p>',
        '<p align="center">\n' + picture(
            "profile/fish-dark.svg",
            "profile/fish-light.svg",
            f"Fish tank: a fish swims through the empty days of {user}'s contribution graph while committed days stay. Updated daily.",
        ) + '\n</p>',
        '<p align="center">\n' + picture(
            "profile/pacman-dark.svg",
            "profile/pacman-light.svg",
            f"Pac-Man contribution grid across {user}'s 52-week contribution graph. Updated daily.",
        ) + '\n</p>',
        '<p align="center">\n' + picture(
            f"https://raw.githubusercontent.com/{user}/{user}/output/github-contribution-grid-snake-dark.svg",
            f"https://raw.githubusercontent.com/{user}/{user}/output/github-contribution-grid-snake.svg",
            "Contribution Snake animation",
        ) + '\n</p>',
    ]
    (out / "README.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    print(f"built {out}/README.md and {len(list((out / 'assets').glob('*.svg')))} dark/light panels")


if __name__ == "__main__":
    main()
