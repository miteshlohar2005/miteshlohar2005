"""Local preview of the profile (dark & light modes), before anything is pushed.

Usage: python3 scripts/preview_profile.py .
"""
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.request


def token():
    if os.environ.get("GITHUB_TOKEN"):
        return os.environ["GITHUB_TOKEN"]
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit("Needs a GitHub token: run `gh auth login`, or set GITHUB_TOKEN.")


def api(path, tok, data=None, accept="application/json"):
    req = urllib.request.Request("https://api.github.com" + path, data=data, headers={
        "Authorization": f"bearer {tok}", "Accept": accept, "User-Agent": "github-profile-alive",
        **({"Content-Type": "application/json"} if data else {})})
    return urllib.request.urlopen(req, timeout=60).read()


def main():
    out = pathlib.Path(sys.argv[1]).resolve()
    cfg = json.loads((out / "profile.json").read_text(encoding="utf-8"))
    login = cfg["username"]
    tok = token()
    env = {**os.environ, "GITHUB_TOKEN": tok}

    for script, stem in (("city.py", "city-3d"), ("fish.py", "fish"), ("pacman.py", "pacman")):
        for theme, acc in (("dark", "#58A6FF"), ("light", "#0969DA")):
            target = out / "profile" / f"{stem}-{theme}.svg"
            subprocess.run(
                [sys.executable, str(out / "scripts" / script), login, str(target), "--accent", acc, "--theme", theme],
                check=True, env=env,
            )

    md = (out / "README.md").read_text(encoding="utf-8")
    body = api("/markdown", tok, json.dumps({"text": md, "mode": "gfm", "context": f"{login}/{login}"}).encode(), "text/html").decode("utf-8")
    body = re.sub(r'(src|srcset)="[^"]*?/((?:assets|profile)/[^"]+)"', r'\1="../\2"', body)
    body = re.sub(r'(src|srcset)="((?:assets|profile)/[^"]+)"', r'\1="../\2"', body)

    u = json.loads(api(f"/users/{login}", tok))
    bio = u.get("bio") or ""
    loc = u.get("location") or ""
    page = f"""<!doctype html><html data-theme="dark"><head><meta charset="utf-8"><title>{login} · preview</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/github-markdown-css/5.8.1/github-markdown.min.css">
<style>
:root,[data-theme="dark"]{{--bg:#0d1117;--fg:#f0f6fc;--mu:#8b949e;--bd:#30363d;--card:#161b22}}
[data-theme="light"]{{--bg:#ffffff;--fg:#1f2328;--mu:#656d76;--bd:#d0d7de;--card:#f6f8fa}}
body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
.bar{{border-bottom:1px solid var(--bd);background:var(--card);padding:10px 24px;display:flex;justify-content:space-between;align-items:center}}
.bar span{{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:var(--mu)}}
.btns{{display:flex;gap:8px}}
.btns button{{background:var(--bg);color:var(--fg);border:1px solid var(--bd);border-radius:6px;padding:4px 12px;font-size:12px;cursor:pointer}}
.btns button.active{{border-color:#58a6ff;color:#58a6ff}}
.wrap{{max-width:1280px;margin:0 auto;padding:28px 24px;display:flex;gap:24px}}
.side{{width:296px;flex:none}} .side img{{width:296px;height:296px;border-radius:50%;border:1px solid var(--bd)}}
.side h1{{margin:16px 0 0;font-size:24px;line-height:1.25}} .login{{font-size:20px;font-weight:300;color:var(--mu)}}
.bio{{margin:14px 0;font-size:15px}} .meta{{color:var(--mu);font-size:13px}} .main{{flex:1;min-width:0}}
.box{{border:1px solid var(--bd);border-radius:8px;padding:24px;background:var(--bg)}}
.hd{{font-size:12px;color:var(--mu);margin-bottom:16px;font-family:ui-monospace,Menlo,monospace}}
.markdown-body{{background:transparent}} .markdown-body p{{margin-bottom:12px}}
@media (max-width:760px){{.wrap{{flex-direction:column;padding:16px}} .side{{width:auto}} .side img{{width:84px;height:84px}} .box{{padding:14px}}}}
</style></head><body>
<div class="bar"><span>LOCAL PREVIEW · Nothing pushed to GitHub</span><div class="btns"><button id="b-dark" class="active" onclick="setTheme('dark')">Dark (#0D1117)</button><button id="b-light" onclick="setTheme('light')">Light (#FFFFFF)</button></div></div>
<div class="wrap">
<div class="side"><img src="{u['avatar_url']}" alt=""><h1>{html.escape(u.get('name') or login)}<div class="login">{login}</div></h1>
<div class="bio">{html.escape(bio)}</div><div class="meta">{u['followers']} followers · {u['following']} following<br>{html.escape(loc)}</div></div>
<div class="main"><div class="box"><div class="hd">{login} / README.md</div><article class="markdown-body">{body}</article></div></div>
</div>
<script>
function setTheme(mode){{
  document.documentElement.setAttribute('data-theme', mode);
  document.getElementById('b-dark').classList.toggle('active', mode === 'dark');
  document.getElementById('b-light').classList.toggle('active', mode === 'light');
  document.querySelectorAll('picture').forEach(pic => {{
    const darkSrc = pic.querySelector('source[media*="dark"], source[data-theme="dark"]');
    const lightSrc = pic.querySelector('source[media*="light"], source[data-theme="light"]');
    if (darkSrc) {{ darkSrc.setAttribute('data-theme', 'dark'); darkSrc.media = (mode === 'dark') ? 'all' : 'not all'; }}
    if (lightSrc) {{ lightSrc.setAttribute('data-theme', 'light'); lightSrc.media = (mode === 'light') ? 'all' : 'not all'; }}
  }});
}}
setTheme(window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark');
</script>
</body></html>"""
    (out / "preview").mkdir(exist_ok=True)
    (out / "preview/index.html").write_text(page, encoding="utf-8")
    print(f"preview: {out / 'preview/index.html'}")


if __name__ == "__main__":
    main()
