"""Builds dark_mode.svg and light_mode.svg: a neofetch-style profile card.

Run locally (public data only) or in GitHub Actions, where GITHUB_TOKEN adds
contribution counts via the GraphQL API. Edit PROFILE / ART to change the card.
"""
import datetime as dt
import json
import os
import urllib.request
from xml.sax.saxutils import escape

USER = "Dalbonden"
HANDLE = "dalbonden@github"
WIDTH = 57  # characters in the right-hand column

# Original ASCII art (left column). Keep lines <= 38 chars.
ART = r"""
        .------------------------.
        |  .------------------.  |
        |  |  > _             |  |
        |  |                  |  |
        |  |   [#]      [#]   |  |
        |  |                  |  |
        |  |   \__________/   |  |
        |  |                  |  |
        |  |  build . ship .  |  |
        |  |  repeat_         |  |
        |  '------------------'  |
        |     _____    o  o      |
        '------------------------'
               |        |
          _____|________|_____
         /  []  []  []  []  []\
        /  []  []  []  []  [] \
       '------------------------'

         ~ code / games / 3d ~
""".strip("\n").splitlines()

# Right column. ("key", "value") pairs; None = blank line; ("#", "Title") = section rule.
PROFILE = [
    ("OS", "Windows 11, Linux (cloud VMs)"),
    ("Uptime", "{uptime}"),
    ("Host", "Self-taught developer"),
    ("Kernel", "Roblox . Web apps . Bots . 3D"),
    ("IDE", "VS Code, Roblox Studio, Blender"),
    None,
    ("Languages.Programming", "Luau, Python, TypeScript, JS"),
    ("Languages.Computer", "HTML, CSS, SQL, JSON"),
    ("Languages.Real", "English"),
    None,
    ("Hobbies.Software", "Game Dev, Trading Bots, Tools"),
    ("Hobbies.Creative", "3D Modeling, Game Design"),
    None,
    ("#", "Contact"),
    ("GitHub", USER),
    None,
    ("#", "GitHub Stats"),
    ("Repos", "{repos} {{Stars: {stars}}}"),
    ("Contributions", "{contribs} | Followers: {followers}"),
    ("Top Language", "{toplang}"),
]

THEMES = {
    "dark_mode.svg": dict(bg="#161b22", text="#c9d1d9", key="#ffa657", value="#a5d6ff", dim="#616e7f"),
    "light_mode.svg": dict(bg="#f6f8fa", text="#24292f", key="#953800", value="#0a3069", dim="#c2cfde"),
}


def api(url, token=None, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None)
    req.add_header("User-Agent", "profile-card")
    if token:
        req.add_header("Authorization", f"bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def uptime(since):
    today = dt.date.today()
    y = today.year - since.year
    m = today.month - since.month
    d = today.day - since.day
    if d < 0:
        m -= 1
        prev = (today.replace(day=1) - dt.timedelta(days=1))
        d += prev.day
    if m < 0:
        y -= 1
        m += 12
    plural = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return f"{plural(y, 'year')}, {plural(m, 'month')}, {plural(d, 'day')}"


def stats():
    token = os.environ.get("GITHUB_TOKEN")
    user = api(f"https://api.github.com/users/{USER}", token)
    repos = api(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner", token)
    created = dt.date.fromisoformat(user["created_at"][:10])
    langs = {}
    for r in repos:
        if r.get("language") and not r.get("fork"):
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    contribs = "-"
    if token:
        total = 0
        for year in range(created.year, dt.date.today().year + 1):
            q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
                   contributionsCollection(from:$f,to:$t){contributionCalendar{totalContributions}}}}"""
            v = {"u": USER, "f": f"{year}-01-01T00:00:00Z", "t": f"{year}-12-31T23:59:59Z"}
            data = api("https://api.github.com/graphql", token, {"query": q, "variables": v})
            total += data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        contribs = f"{total:,}"
    return dict(
        uptime=uptime(created),
        repos=user["public_repos"],
        stars=sum(r["stargazers_count"] for r in repos),
        followers=user["followers"],
        contribs=contribs,
        toplang=max(langs, key=langs.get) if langs else "-",
    )


def line(key, value):
    """'. Key: ....... value' padded with dot leaders to WIDTH."""
    dots = WIDTH - len(key) - len(value) - 4
    return key, " " + "." * max(dots, 1) + " ", value


def build(theme, s):
    lh, x_art, x_txt, y0 = 20, 15, 390, 30
    out = []
    for i, row in enumerate(ART):
        out.append(f'<tspan x="{x_art}" y="{y0 + i * lh}">{escape(row)}</tspan>')
    y = y0
    out.append(f'<tspan x="{x_txt}" y="{y}" class="key">{HANDLE}</tspan>')
    y += lh
    out.append(f'<tspan x="{x_txt}" y="{y}" class="dim">{"-" * WIDTH}</tspan>')
    for item in PROFILE:
        y += lh
        if item is None:
            continue
        k, v = item
        if k == "#":
            out.append(f'<tspan x="{x_txt}" y="{y}">- {v} </tspan><tspan class="dim">{"-" * (WIDTH - len(v) - 3)}</tspan>')
            continue
        v = v.format(**s)
        key, dots, val = line(k, v)
        out.append(
            f'<tspan x="{x_txt}" y="{y}">. </tspan><tspan class="key">{escape(key)}</tspan>:'
            f'<tspan class="dim">{dots}</tspan><tspan class="value">{escape(val)}</tspan>'
        )
    height = max(y, y0 + len(ART) * lh) + 25
    t = THEMES[theme]
    return f"""<?xml version="1.0" encoding="utf-8"?>
<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,monospace" width="985px" height="{height}px" font-size="16px">
<style>
@font-face {{ src: local('Consolas'), local('Consolas Bold'); font-family: 'ConsolasFallback'; font-display: swap; -webkit-size-adjust: 109%; size-adjust: 109%; }}
.key {{fill: {t['key']};}}
.value {{fill: {t['value']};}}
.dim {{fill: {t['dim']};}}
text, tspan {{white-space: pre;}}
</style>
<rect width="985px" height="{height}px" fill="{t['bg']}" rx="15"/>
<text x="{x_art}" y="{y0}" fill="{t['text']}">
{chr(10).join(out)}
</text>
</svg>
"""


if __name__ == "__main__":
    s = stats()
    for name in THEMES:
        with open(name, "w", encoding="utf-8") as f:
            f.write(build(name, s))
    print("updated", s)
