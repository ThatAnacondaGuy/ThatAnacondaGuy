"""Redraws the live parts of the profile from GitHub data.

Needs only Python and a GITHUB_TOKEN. The pictures in art/ are the owner's own
pixel art; this script places them and writes the numbers.
"""
import base64
import datetime as dt
import json
import os
import pathlib
import random
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART, OUT = ROOT / "art", ROOT / "assets"
USER = os.environ.get("PROFILE_USER", "ThatAnacondaGuy")
LEETCODE, CODEFORCES = "ThatAnacondaGuy", "DevOpsDreamer"
ENOUGH = 10  # solved problems before a card shows numbers

PANEL, EDGE, GOLD, LEAF, TEXT, MUTED = "#0e1a12", "#2f5d34", "#e0a92e", "#6cbf4b", "#d7e6d0", "#8fae8a"
STILL = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

# 5x7 pixel letters, one row per group
FONT = {k: v.split() for k, v in {
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01111 10000 10000 10000 10000 10000 01111", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01111 10000 10000 10011 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    ".": "00000 00000 00000 00000 00000 01100 01100", ",": "00000 00000 00000 00000 01100 00100 01000",
    "%": "11001 11001 00010 00100 01000 10011 10011", "-": "00000 00000 00000 11111 00000 00000 00000",
    "+": "00000 00100 00100 11111 00100 00100 00000", "#": "01010 01010 11111 01010 11111 01010 01010",
    "'": "00100 00100 00000 00000 00000 00000 00000", "/": "00001 00001 00010 00100 01000 10000 10000",
}.items()}


def width(text, size):
    return max(0, (6 * len(text) - 1) * size)


def words(text, x, y, size=2, fill=TEXT, anchor="start"):
    """Pixel text with its top left corner at x, y."""
    text = text.upper()
    x -= {"start": 0, "middle": width(text, size) / 2, "end": width(text, size)}[anchor]
    d = "".join(
        f"M{x + (i * 6 + run.start()) * size:g} {y + j * size:g}h{len(run[0]) * size:g}v{size:g}h-{len(run[0]) * size:g}z"
        for i, ch in enumerate(text) for j, row in enumerate(FONT.get(ch, [])) for run in re.finditer("1+", row))
    return f"<path d='{d}' fill='{fill}'/>"


def panel(w, h, fill=PANEL, edge=EDGE, x=0, y=0, s=4):
    """A box with stepped pixel corners."""
    def shape(i):
        a, b, c, d = x + i, y + i, x + w - i, y + h - i
        return f"M{a + s} {b}H{c - s}v{s}h{s}V{d - s}h-{s}v{s}H{a + s}v-{s}h-{s}V{b + s}h{s}z"
    return f"<path d='{shape(0)}' fill='{edge}'/><path d='{shape(s / 2)}' fill='{fill}'/>"


def svg(w, h, label, body, css=""):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w:g} {h:g}' role='img' aria-label='{label}'>"
            f"<style>{css}{STILL}</style>{body}</svg>")


def art(name):
    return "data:image/png;base64," + base64.b64encode((ART / f"{name}.png").read_bytes()).decode()


# ---------------------------------------------------------------- GitHub data
def ask(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-updater"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    return data["data"]


def fetch():
    who = f"author:{USER} is:pr is:public"
    data = ask("""query($u:String!,$all:String!,$merged:String!){
      all:search(type:ISSUE,query:$all){issueCount} merged:search(type:ISSUE,query:$merged){issueCount}
      user(login:$u){
        repositoriesContributedTo(privacy:PUBLIC,contributionTypes:[COMMIT,PULL_REQUEST]){totalCount}
        repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
          nodes{languages(first:20){edges{size node{name}}}}}
        contributionsCollection{contributionYears contributionCalendar{totalContributions
          weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}""",
               u=USER, all=who, merged=who + " is:merged")
    user, year = data["user"], data["user"]["contributionsCollection"]
    commits = 0
    for y in year["contributionYears"]:
        commits += ask("""query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){
          contributionsCollection(from:$a,to:$b){totalCommitContributions}}}""",
                       u=USER, a=f"{y}-01-01T00:00:00Z", b=f"{y}-12-31T23:59:59Z"
                       )["user"]["contributionsCollection"]["totalCommitContributions"]
    langs = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            langs[edge["node"]["name"]] = langs.get(edge["node"]["name"], 0) + edge["size"]
    return {
        "commits": commits, "prs": data["all"]["issueCount"], "merged": data["merged"]["issueCount"],
        "contributed": user["repositoriesContributedTo"]["totalCount"], "repos": user["repositories"]["totalCount"],
        "languages": langs, "total": year["contributionCalendar"]["totalContributions"],
        "days": [{"date": d["date"], "n": d["contributionCount"], "level": LEVELS[d["contributionLevel"]],
                  "week": w, "day": d["weekday"]}
                 for w, week in enumerate(year["contributionCalendar"]["weeks"]) for d in week["contributionDays"]],
    }


# ---------------------------------------------------------------- problem solving sites
def get(url, body=None):
    headers = {"User-Agent": "Mozilla/5.0 (profile-updater)", "Content-Type": "application/json", "Referer": url}
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, headers)
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.load(res)


def leetcode():
    data = get("https://leetcode.com/graphql", {"variables": {"u": LEETCODE}, "query": """query($u:String!){
      matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}}}
      userContestRanking(username:$u){rating}}"""})["data"]
    n = {d["difficulty"]: d["count"] for d in data["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]}
    contest = data["userContestRanking"]
    return {"solved": n["All"], "big": f"{n['All']:,}", "label": "solved", "rows": [("Easy", n["Easy"]), ("Medium", n["Medium"]), ("Hard", n["Hard"])]
            + ([("Contest", round(contest["rating"]))] if contest else [])}


def codeforces():
    api = "https://codeforces.com/api/"
    user = get(f"{api}user.info?handles={CODEFORCES}")["result"][0]
    runs = get(f"{api}user.status?handle={CODEFORCES}")["result"]
    solved = len({(x["problem"].get("contestId"), x["problem"]["index"]) for x in runs if x.get("verdict") == "OK"})
    contests = len(get(f"{api}user.rating?handle={CODEFORCES}")["result"])
    if "rating" in user:
        return {"solved": solved, "rated": True, "big": str(user["rating"]), "label": user["rank"],
                "rows": [("Best", user["maxRating"]), ("Solved", solved), ("Contests", contests)]}
    return {"solved": solved, "big": f"{solved:,}", "label": "solved", "rows": [("Contests", contests)]}


def solver_card(site, handle, data):
    w, h = 407, 150
    body = panel(w, h) + words(site, 20, 18, 2.6, GOLD) + words(handle, 20, 45, 1.6, MUTED)
    if data["solved"] < ENOUGH and not data.get("rated"):
        body += words("Just hatched", 20, 78, 3, LEAF) + words("Numbers grow here as I solve", 20, 114, 1.8, TEXT)
        return svg(w, h, f"{site}: {handle}, just getting started", body)
    body += words(data["big"], 20, 72, 5, TEXT)
    body += words(data["label"], 20, 118, min(2, 180 / width(data["label"], 1)), LEAF)
    for i, (name, value) in enumerate(data["rows"]):
        y = 28 + i * 27
        body += f"<path d='M214 {y + 4}h6v6h-6z' fill='{LEAF}'/>" + words(name, 230, y, 2, TEXT) + words(str(value), w - 20, y, 2, GOLD, "end")
    return svg(w, h, f"{site}: {handle}, " + ", ".join(f"{a} {b}" for a, b in data["rows"]), body)


# ---------------------------------------------------------------- pictures
def stats_card(data):
    w, h = 440, 176
    rows = [("Commits", data["commits"]), ("Pull requests", data["prs"]), ("Merged", data["merged"]),
            ("Contributed to", data["contributed"]), ("Public repos", data["repos"])]
    body = panel(w, h) + words("Aniket's GitHub stats", 20, 18, 2, GOLD)
    for i, (name, value) in enumerate(rows):
        y = 50 + i * 23
        body += f"<path d='M20 {y + 4}h6v6h-6z' fill='{LEAF}'/>" + words(name, 36, y, 2, TEXT) + words(f"{value:,}", 278, y, 2, GOLD, "end")
    total = sum(data["languages"].values())
    if total:
        top = max(data["languages"], key=data["languages"].get)
        share = data["languages"][top] / total
        cx, cy, r, n = 358, 98, 52, 28
        import math
        for i in range(n):
            a = -math.pi / 2 + 2 * math.pi * i / n
            x, y = round((cx + r * math.cos(a)) / 2) * 2, round((cy + r * math.sin(a)) / 2) * 2
            body += f"<path d='M{x - 4} {y - 4}h8v8h-8z' fill='{GOLD if i < round(share * n) else '#24402a'}'/>"
        body += words(f"{share * 100:.0f}%", cx, cy - 16, 3, TEXT, "middle") + words(top, cx, cy + 12, 2, MUTED, "middle")
    return svg(w, h, "GitHub stats: " + ", ".join(f"{a} {b}" for a, b in rows), body)


def language_card(data):
    colours = {"Python": "#f2c230", "TypeScript": "#3d8fd9", "HTML": "#e2662f", "JavaScript": "#a9cc3a", "C++": "#d8557f",
               "CSS": "#9067d6", "C": "#7f9aa8", "Shell": "#5fb08a", "TeX": "#5aa23c"}
    total = sum(data["languages"].values())
    if not total:
        return None
    top = sorted(data["languages"].items(), key=lambda kv: -kv[1])[:6]
    w, h, cells = 830, 116, 88
    body = panel(w, h) + words("Most used languages", 20, 18, 2, GOLD)
    ends, run = [], 0
    for name, size in top:
        run += size / total
        ends.append((run, colours.get(name, MUTED)))
    for i in range(cells):
        colour = next((c for end, c in ends if (i + .5) / cells <= end), "#24402a")
        body += f"<path d='M{20 + i * 9} 46h8v14h-8z' fill='{colour}'/>"
    x = 20
    for name, size in top:
        label = f"{name} {size / total * 100:.0f}%"
        body += f"<path d='M{x} 80h10v10h-10z' fill='{colours.get(name, MUTED)}'/>" + words(label, x + 16, 79, 1.6, TEXT)
        x += 16 + width(label, 1.6) + 20
    return svg(w, h, "Most used languages: " + ", ".join(f"{n} {s / total * 100:.0f}%" for n, s in top), body)


def jungle_year(data):
    rng = random.Random(3)
    days, dx, dy = data["days"], 33.5, 16.9
    weeks = max(d["week"] for d in days) + 1
    ox, oy, tall = 7 * dx + 6, 80, 160
    w, h = (weeks + 7) * dx + 30, oy + (weeks + 5) * dy + tall + 6
    grow = {2: (44, 103, 1.25), 3: (44, 97, 1.55), 4: (44, 97, 1.5)}
    defs = "".join(f"<image id='{k}' width='88' height='{tall}' href='{art(k)}'/>" for k in ("t0", "f1", "u2", "u3", "u4"))

    def block(level, x, y, cls=True):
        delay = f" style='animation-delay:-{rng.uniform(0, 6):.1f}s'"
        if level == 1:
            return f"<g transform='translate({x:.1f} {y:.1f})'><use href='#f1' class='n'{delay}/></g>"
        px, py, k = grow[level]
        return (f"<g transform='translate({x:.1f} {y:.1f}) translate({px} {py}) scale({k}) translate({-px} {-py})'>"
                f"<use href='#u{level}' class='s{level}'{delay}/></g>")

    ground, plants = "", ""
    for d in sorted(days, key=lambda d: (d["week"] + d["day"], d["week"])):
        x, y = ox + (d["week"] - d["day"]) * dx - 10, oy + (d["week"] + d["day"]) * dy
        ground += f"<use href='#t0' x='{x:.1f}' y='{y:.1f}'/>"
        if d["level"]:
            plants += block(d["level"], x, y)
    best = max(days, key=lambda d: d["n"])
    months = {}
    for d in days:
        months[d["date"][:7]] = months.get(d["date"][:7], 0) + d["n"]
    busiest = max(months, key=months.get)
    day = lambda s: dt.date.fromisoformat(s)
    tx, out = w * .565, words("This year in the jungle", w * .565, 40, 5.2, LEAF)
    for i, (n, label) in enumerate([
            (data["total"], "contributions"), (sum(d["n"] > 0 for d in days), "days active"),
            (best["n"], f"on the biggest day, {day(best['date']).day} {day(best['date']):%b}"),
            (months[busiest], f"in the busiest month, {day(busiest + '-01'):%b}")]):
        y = 104 + i * 48
        out += words(str(n), tx, y, 4.4, GOLD) + words(label, tx + width(str(n), 4.4) + 24, y, 4.4, "#7d8f7a")
    seen = set()
    for d in days:
        if d["day"] == 0 and int(d["date"][8:]) <= 7 and d["date"][:7] not in seen:
            seen.add(d["date"][:7])
            out += words(f"{day(d['date']):%b}", ox + (d["week"] - 6) * dx - 22, oy + (d["week"] + 6) * dy + 130, 3.6, "#7d8f7a", "end")
    # key: what each block means
    kx, ky = 60, h - 320
    out += words("quiet", kx, ky + 118, 3.6, "#7d8f7a")
    for level in range(5):
        x = kx + 110 + level * 118
        out += f"<use href='#t0' x='{x}' y='{ky}'/>" + (block(level, x, ky) if level else "")
    out += words("busy", kx + 110 + 5 * 118, ky + 118, 3.6, "#7d8f7a")
    css = "".join(f".s{k}{{transform-origin:44px {o}px;animation:s{k} {t}s ease-in-out infinite alternate}}"
                  f"@keyframes s{k}{{from{{transform:skewX(-{a}deg)}}to{{transform:skewX({a}deg)}}}}"
                  for k, o, t, a in ((2, 103, 4.2, 3.2), (3, 97, 5, 2.2), (4, 97, 6, 1.9)))
    css += (".n{animation:n 3.4s ease-in-out infinite alternate}"
            "@keyframes n{from{transform:translateX(-2px)}to{transform:translateX(2.5px)}}")
    return svg(round(w), round(h), f"{data['total']} contributions in the last year, drawn as a jungle",
               f"<defs>{defs}</defs>{ground}{plants}{out}", css)


TECH = [
    ("Fruit", "AI and machine learning", "#e0a92e", "#2b210c", ["PyTorch", "LightGBM", "scikit-learn", "Transformers", "Ollama"]),
    ("Leaves", "what people see", "#6cbf4b", "#12260f", ["React", "TypeScript", "Tailwind", "Vite", "HTML", "CSS"]),
    ("Trunk", "the logic", "#b9814a", "#26180d", ["Python", "FastAPI", "Node.js", "Express", "C++"]),
    ("Roots", "data and hardware", "#9a7a62", "#1d1511", ["DuckDB", "MongoDB", "InfluxDB", "Redis", "Docker", "MQTT", "ESP32"]),
]


def tech_tree():
    w, h, k = 830, 446, 2.75
    body = panel(w, h)
    body += (f"<g transform='translate(6 8) scale({k})'><image width='88' height='160' href='{art('t0')}' style='image-rendering:pixelated'/>"
             f"<image class='s' width='88' height='160' href='{art('u4')}' style='image-rendering:pixelated'/></g>")
    left, y = 276, 24
    for name, about, colour, fill, tools in TECH:
        body += words(name, left, y, 2.6, colour) + words(about, left + width(name, 2.6) + 18, y + 4, 2, MUTED)
        x, line = left, y + 30
        for tool in tools:
            cw = width(tool, 2) + 18
            if x + cw > w - 16:
                x, line = left, line + 36
            body += panel(cw, 30, fill, colour, x, line) + words(tool, x + 9, line + 8, 2, TEXT)
            x += cw + 6
        y = line + 52
    css = ".s{transform-origin:44px 97px;animation:s 6s ease-in-out infinite alternate}@keyframes s{from{transform:skewX(-1.6deg)}to{transform:skewX(1.6deg)}}"
    return svg(w, h, "Tech stack. " + " ".join(f"{n}: {', '.join(t)}." for n, _, _, _, t in TECH), body, css)


def counter(number):
    """The still copy used until the live counter is online."""
    digits = f"{min(number, 99999):05d}"
    return re.sub(r"\{\{(\d),([\d.]+),([\d.]+)\}\}",
                  lambda m: words(digits[int(m[1])], float(m[2]) - 5, float(m[3]) - 7, 2, "#3a2c22"),
                  (ROOT / "counter" / "template.svg").read_text())


def main():
    data = fetch()
    OUT.mkdir(exist_ok=True)
    pictures = {"stats": stats_card(data), "languages": language_card(data), "jungle-year": jungle_year(data), "tech-tree": tech_tree()}
    if not (OUT / "counter.svg").exists() or "--counter" in sys.argv:
        pictures["counter"] = counter(0)
    for name, site, handle, load in (("leetcode", "LeetCode", LEETCODE, leetcode), ("codeforces", "Codeforces", CODEFORCES, codeforces)):
        try:
            pictures[name] = solver_card(site, handle, load())
        except Exception as problem:  # the site is down or refused: keep the last card
            print(f"{site} skipped: {type(problem).__name__}")
    for name, picture in pictures.items():
        if picture:
            (OUT / f"{name}.svg").write_text(picture)
    print({k: v for k, v in data.items() if k not in ("days", "languages")})


if __name__ == "__main__":
    main()
