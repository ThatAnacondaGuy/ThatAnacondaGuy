"""Redraws the live parts of the profile from GitHub data.

Needs only Python and a GITHUB_TOKEN.
"""
import base64
import datetime as dt
import json
import math
import os
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART, OUT = ROOT / "art", ROOT / "assets"
USER = os.environ.get("PROFILE_USER", "ThatAnacondaGuy")
LEETCODE, CODEFORCES = "ThatAnacondaGuy", "DevOpsDreamer"
ENOUGH = 10  # solved problems before a card shows numbers

# colours taken from the avatar: black hoodie, gold python
PANEL, LINE, GOLD, CREAM, MUTED = "#070506", "#2b2522", "#e9b44c", "#f6eedd", "#a99d8f"
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
WIDTHS = json.loads((ART / "widths.json").read_text())
FONT = base64.b64encode((ART / "hanken-grotesk.woff2").read_bytes()).decode()
CSS = ("@font-face{font-family:HG;font-weight:300 700;src:url(data:font/woff2;base64," + FONT + ") format('woff2')}"
       "text{font-family:HG,'Segoe UI',Helvetica,Arial,sans-serif;font-kerning:none}")
STILL = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"

# Lucide icons (ISC licence), 24x24
ICONS = {
    "commit": "<circle cx='12' cy='12' r='3'/><path d='M3 12h6M15 12h6'/>",
    "pull": "<circle cx='18' cy='18' r='3'/><circle cx='6' cy='6' r='3'/><path d='M13 6h3a2 2 0 0 1 2 2v7M6 9v12'/>",
    "merge": "<circle cx='18' cy='18' r='3'/><circle cx='6' cy='6' r='3'/><path d='M6 21V9a9 9 0 0 0 9 9'/>",
    "users": "<path d='M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M16 3.128a4 4 0 0 1 0 7.744M22 21v-2a4 4 0 0 0-3-3.87'/><circle cx='9' cy='7' r='4'/>",
    "repo": "<path d='M18 19a5 5 0 0 1-5-5v8M9 20H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H20a2 2 0 0 1 2 2v5'/><circle cx='13' cy='12' r='2'/><circle cx='20' cy='19' r='2'/>",
}

# 5x7 pixel digits for the cards the snakes hold
DIGITS = {k: v.split() for k, v in {
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
}.items()}


def width(text, size, weight=500):
    return sum(WIDTHS[str(weight)].get(c, 560) for c in str(text)) * size / 1000


def text(x, y, content, size=15, weight=500, fill=CREAM, anchor="start"):
    content = str(content).replace("&", "&amp;").replace("<", "&lt;")
    return f"<text x='{x:g}' y='{y:g}' font-size='{size:g}' font-weight='{weight}' fill='{fill}' text-anchor='{anchor}'>{content}</text>"


def icon(name, x, y, size=18):
    return (f"<g transform='translate({x} {y}) scale({size / 24:g})' fill='none' stroke='{GOLD}' stroke-width='2' "
            f"stroke-linecap='round' stroke-linejoin='round'>{ICONS[name]}</g>")


def panel(w, h):
    return f"<rect width='{w:g}' height='{h:g}' rx='12' fill='{PANEL}'/>"


def svg(w, h, label, body, css=""):
    label = label.replace("&", "&amp;").replace("'", "&#39;")
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w:g} {h:g}' width='{w:g}' height='{h:g}' role='img' "
            f"aria-label='{label}'><style>{CSS}{css}{STILL}</style>{body}</svg>")


def day(value):
    return dt.date.fromisoformat(value)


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
    w, h = 407, 132
    body = panel(w, h) + text(24, 38, site, 19, 700, GOLD) + text(w - 24, 38, handle, 13.5, 500, MUTED, "end")
    if data["solved"] < ENOUGH and not data.get("rated"):
        body += text(24, 84, "Just hatched", 24, 700) + text(24, 108, "Numbers grow here as I solve", 14, 500, MUTED)
        return svg(w, h, f"{site}: {handle}, just getting started", body)
    body += text(24, 88, data["big"], 36, 700) + text(24, 110, data["label"][:1].upper() + data["label"][1:], 13.5, 500, MUTED)
    x = w - 24
    for name, value in reversed(data["rows"]):
        body += text(x, 86, value, 19, 700, CREAM, "end") + text(x, 110, name, 12.5, 500, MUTED, "end")
        x -= max(width(value, 19, 700), width(name, 12.5)) + 16
    return svg(w, h, f"{site}: {handle}, " + ", ".join(f"{a} {b}" for a, b in data["rows"]), body)


# ---------------------------------------------------------------- pictures
def mix(a, b, t):
    p, q = (([int(c[i:i + 2], 16) for i in (1, 3, 5)]) for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(p, q))


def gold(t):
    """Sleepy brown to bright gold, for how busy a day was."""
    stops = [(0, "#7d5626"), (.35, "#b8802e"), (.7, "#e9b44c"), (1, "#ffdf90")]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if t <= b:
            return mix(ca, cb, (t - a) / (b - a))
    return stops[-1][1]


def highlights(data):
    best = max(data["days"], key=lambda d: d["n"])
    months, weekdays, run, longest = {}, [0] * 7, 0, 0
    for d in data["days"]:
        months[d["date"][:7]] = months.get(d["date"][:7], 0) + d["n"]
        weekdays[d["day"]] += d["n"]
        run = run + 1 if d["n"] else 0
        longest = max(longest, run)
    month = max(months, key=months.get)
    return {"best": best["n"], "best_day": f"{day(best['date']).day} {day(best['date']):%B}", "month": months[month],
            "month_name": f"{day(month + '-01'):%B}", "active": sum(d["n"] > 0 for d in data["days"]), "streak": longest,
            "weekday": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][weekdays.index(max(weekdays))]}


def stats_card(data):
    w, h, facts = 500, 366, highlights(data)
    rows = [("commit", "Commits", data["commits"]), ("pull", "Pull requests", data["prs"]), ("merge", "Merged", data["merged"]),
            ("users", "Contributed to", data["contributed"]), ("repo", "Public repos", data["repos"])]
    body = panel(w, h) + text(28, 46, "Aniket's GitHub Stats", 21, 700, GOLD)
    for i, (sign, name, value) in enumerate(rows):
        y = 84 + i * 29
        body += icon(sign, 28, y - 14) + text(58, y, name, 16) + text(292, y, f"{value:,}", 16, 700, CREAM, "end")
    total, cx, cy = sum(data["languages"].values()), 404, 126
    if total:
        top = max(data["languages"], key=data["languages"].get)
        share, n = data["languages"][top] / total, 30
        for i in range(n):  # a ring of scales
            lit = i < round(share * n)
            body += (f"<path d='M0 -8.5L5.6 0L0 8.5L-5.6 0z' transform='translate({cx} {cy}) rotate({360 / n * (i + .5):.1f}) translate(0 -57)' "
                     f"fill='{gold(.45 + .55 * i / max(1, share * n)) if lit else '#241d1a'}'/>")
        body += text(cx, cy + 6, f"{share * 100:.0f}%", 31, 700, CREAM, "middle") + text(cx, cy + 26, top, 14.5, 500, MUTED, "middle")
    body += f"<path d='M28 234H472M178.500 254V342M321.500 254V342' stroke='{LINE}' fill='none'/>"
    for x, value, name, when in ((103, f"{data['total']:,}", "Contributions", "Last 12 months"),
                                 (250, facts["best"], "Biggest day", facts["best_day"]),
                                 (397, facts["month"], "Best month", facts["month_name"])):
        body += text(x, 288, value, 35, 700, GOLD, "middle") + text(x, 315, name, 15, 500, CREAM, "middle") + text(x, 335, when, 13, 500, MUTED, "middle")
    label = "GitHub stats: " + ", ".join(f"{a} {b}" for _, a, b in rows)
    return svg(w, h, f"{label}. {data['total']} contributions in the last 12 months, biggest day {facts['best']} on {facts['best_day']}", body)


def skin(data):
    """The year as python skin: one scale per day, taller and brighter when busier."""
    w, h, dx, dy, ox, oy = 846, 486, 13, 6.6, 114, 78
    days, facts, tall = data["days"], highlights(data), 74
    most = max(d["n"] for d in days) or 1
    body, weeks = panel(w, h), {}
    for d in days:
        weeks.setdefault(d["week"], []).append(d)
    for week, group in sorted(weeks.items()):
        out = ""
        for d in sorted(group, key=lambda d: d["day"]):
            x, y = ox + (week - d["day"]) * dx, oy + (week + d["day"]) * dy
            if d["n"]:
                t = math.sqrt(d["n"] / most)
                up, face = 5 + t * tall, gold(t)
                left, right = mix(face, "#7a4205", .62), mix(face, "#3a1d04", .78)
            else:  # quiet days show the skin itself: dark blotches, left and right in turn
                r = min(math.hypot((week - c) / 2.3, (d["day"] - side) / 2.4) for k in range(-1, 14) for c, side in ((k * 5, 6 * (k % 2)),))
                up, face = 3, "#1b1411" if r < 1 else "#4d3721"
                left, right = mix(face, "#000000", .4), mix(face, "#000000", .6)
            a, b, y = dx * .9, dy * .9, y - up
            out += (f"<path d='M{x - a:.1f} {y:.1f}v{up:.1f}l{a:.1f} {b:.1f}v-{up:.1f}z' fill='{left}'/>"
                    f"<path d='M{x + a:.1f} {y:.1f}v{up:.1f}l-{a:.1f} {b:.1f}v-{up:.1f}z' fill='{right}'/>"
                    f"<path d='M{x:.1f} {y - b:.1f}l{a:.1f} {b:.1f}l-{a:.1f} {b:.1f}l-{a:.1f} -{b:.1f}z' fill='{face}'/>")
        body += f"<g class='w' style='animation-delay:{week * .11 - 9:.2f}s'>{out}</g>"
    seen = set()
    for d in days:
        if d["day"] == 0 and int(d["date"][8:]) <= 7 and d["date"][:7] not in seen:
            seen.add(d["date"][:7])
            body += text(ox + (d["week"] - 7) * dx - 4, oy + (d["week"] + 7) * dy + 14, f"{day(d['date']):%b}", 12.5, 500, MUTED, "end")
    x = 512
    body += text(x, 50, "My year in scales", 24, 700, GOLD) + text(x, 74, "One scale is one day. Busy days rise and turn gold.", 13.5, 500, MUTED)
    for i, (value, name) in enumerate(((facts["active"], "days active"), (facts["streak"], "days in a row, my best"), (facts["weekday"], "is my busiest day"))):
        y = 110 + i * 27
        body += text(x, y, value, 18, 700) + text(x + width(value, 18, 700) + 8, y, name, 15, 500, MUTED)
    total = sum(data["languages"].values())
    if total:
        top = sorted(data["languages"].items(), key=lambda kv: -kv[1])[:5]
        body += text(28, 326, "Languages", 17, 700, GOLD)
        for i, (name, size) in enumerate(top):
            y, long = 353 + i * 23, max(4, 112 * size / top[0][1])
            body += (text(28, y, name, 14) + f"<rect x='116' y='{y - 9}' width='{long:.1f}' height='8' rx='4' fill='{GOLD}'/>"
                     + text(124 + long, y, f"{size / total * 100:.0f}%", 13, 500, MUTED))
    css = ".w{animation:w 7s ease-in-out infinite}@keyframes w{0%,38%,100%{transform:translateY(0)}19%{transform:translateY(-4px)}}"
    return svg(w, h, f"{data['total']} contributions in the last year, drawn as python skin with one scale per day. "
               f"{facts['active']} days active, best streak {facts['streak']} days, busiest on {facts['weekday']}s", body, css)


TECH = [
    ("Fangs", "AI and machine learning", ["PyTorch", "LightGBM", "scikit-learn", "Transformers", "Ollama"]),
    ("Skin", "What people see", ["React", "TypeScript", "Tailwind", "Vite", "HTML", "CSS"]),
    ("Spine", "The logic", ["Python", "FastAPI", "Node.js", "Express", "C++"]),
    ("Belly", "Data and hardware", ["DuckDB", "MongoDB", "InfluxDB", "Redis", "Docker", "MQTT", "ESP32"]),
]


def tech_card():
    w, left, y, body = 846, 230, 28, ""
    for i, (name, about, tools) in enumerate(TECH):
        if i:
            body += f"<path d='M28 {y - 20}H{w - 28}' stroke='{LINE}'/>"
        body += text(28, y + 17, name, 21, 700, GOLD) + text(28, y + 38, about, 14, 500, MUTED)
        x, line = left, y
        for tool in tools:
            cw = width(tool, 15) + 26
            if x + cw > w - 28:
                x, line = left, line + 44
            body += (f"<rect x='{x + .5:.1f}' y='{line + .5}' width='{cw:.1f}' height='35' rx='8' fill='#171211' stroke='#3d3128'/>"
                     + text(x + .5 + cw / 2, line + 23.5, tool, 15, 500, CREAM, "middle"))
            x += cw + 9
        y = line + 36 + 40
    h = y - 12
    return svg(w, h, "Tech stack. " + " ".join(f"{n}, {a}: {', '.join(t)}." for n, a, t in TECH), panel(w, h) + body)


def divider():
    """A short run of scales between sections."""
    body = "".join(f"<path class='d' style='animation-delay:{abs(i) * .18:.2f}s' d='M{120 + i * 15} {12 - s}l{s * .72:.1f} {s}l-{s * .72:.1f} {s}l-{s * .72:.1f} -{s}z' fill='{gold(1 - abs(i) / 8)}'/>"
                   for i in range(-6, 7) for s in (9 - abs(i) * 1.1,))
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 240 24' width='240' height='24' role='img' aria-label=''>"
            f"<style>.d{{animation:d 5s ease-in-out infinite}}@keyframes d{{0%,30%,100%{{opacity:1}}12%{{opacity:.45}}}}{STILL}</style>{body}</svg>")


def counter(number):
    """The still copy used until the live counter is online."""
    digits = f"{min(number, 99999):05d}"

    def card(m):
        x, y = float(m[2]) - 5, float(m[3]) - 7
        d = "".join(f"M{x + i * 2:g} {y + j * 2:g}h2v2h-2z" for j, row in enumerate(DIGITS[digits[int(m[1])]]) for i, on in enumerate(row) if on == "1")
        return f"<path d='{d}' fill='#3a2c22'/>"
    return re.sub(r"\{\{(\d),([\d.]+),([\d.]+)\}\}", card, (ROOT / "counter" / "template.svg").read_text())


def main():
    data = fetch()
    OUT.mkdir(exist_ok=True)
    pictures = {"stats": stats_card(data), "year": skin(data), "tech": tech_card(), "divider": divider()}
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
