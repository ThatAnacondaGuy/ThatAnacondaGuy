"""Redraws the live parts of the profile from GitHub data.

Needs only Python and a GITHUB_TOKEN.
"""
import base64
import datetime as dt
import json
import math
import os
import pathlib
import random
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

# line icons from Lucide, tool logos from Simple Icons and LightGBM (see art/LICENSES.md)
ICONS = json.loads((ART / "icons.json").read_text())


def width(text, size, weight=500):
    return sum(WIDTHS[str(weight)].get(c, 560) for c in str(text)) * size / 1000


def text(x, y, content, size=15, weight=500, fill=CREAM, anchor="start"):
    content = str(content).replace("&", "&amp;").replace("<", "&lt;")
    return f"<text x='{x:g}' y='{y:g}' font-size='{size:g}' font-weight='{weight}' fill='{fill}' text-anchor='{anchor}'>{content}</text>"


def icon(name, x, y, size=18, fill=GOLD):
    return (f"<g transform='translate({x:g} {y:g}) scale({size / 24:g})' fill='none' stroke='{fill}' stroke-width='2' "
            f"stroke-linecap='round' stroke-linejoin='round'>{ICONS['line'][name]}</g>")


def fact(sign, x, y, line, size=15, fill=GOLD):
    """An icon and a line of text; the part between * marks stands out."""
    parts = line.replace("&", "&amp;").replace("<", "&lt;").split("*")
    words = "".join(f"<tspan font-weight='700' fill='{CREAM}'>{p}</tspan>" if i % 2 else p for i, p in enumerate(parts))
    return (icon(sign, x, y - size * .87, size + 2, fill)
            + f"<text x='{x + size + 11:g}' y='{y:g}' font-size='{size:g}' font-weight='500' fill='{MUTED}'>{words}</text>")


def clip(name, size, room):
    while width(name, size) > room:
        name = name[:-2].rstrip() + "\u2026"
    return name


def short(n):
    return f"{n:,}" if n < 10000 else f"{n / 1000:.1f}k" if n < 1000000 else f"{n / 1000000:.1f}M"


def many(n, word):
    return f"*{short(n)}* {word}{'' if n == 1 else 's'}"


def panel(w, h, name):
    """The black card, with the weather behind whatever is written on it."""
    card = f"<rect width='{w:g}' height='{h:g}' rx='12' fill='{PANEL}'/>"
    if SEASON != "winter":
        return card
    css, flakes = snow(w, h, name)
    lower = f"<rect y='5' width='{w:g}' height='{h - 5:g}' rx='12' fill='{PANEL}'/>"  # leaves room for the snow on top
    return (f"{lower}<style>{css}</style><clipPath id='card'>{lower}</clipPath>"
            f"<g clip-path='url(#card)'>{''.join(flakes)}</g>{snow_cap(w, name, 5)}")


def svg(w, h, label, body, css=""):
    label = label.replace("&", "&amp;").replace("'", "&#39;")
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w:g} {h:g}' width='{w:g}' height='{h:g}' role='img' "
            f"aria-label='{label}'><style>{CSS}{css}{STILL}</style>{body}</svg>")


def day(value):
    return dt.date.fromisoformat(value)


# ---------------------------------------------------------------- seasons
def season(today):
    """Only winter has weather so far. The months are India's."""
    return "winter" if today.month in (12, 1, 2) else ""


SEASON = season((dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).date())


def snow(w, h, name, zoom=1, more=1):
    """Three sheets of snow, far to near, that fall and start again without a jump.
    The same name always gives the same snow. zoom is for pictures shown smaller than they are drawn."""
    pick, tall = random.Random(name), h + 16 * zoom
    drift, sheets = tall * .12, []
    for i, (area, size, speed, seen) in enumerate(((26000, 2.8, 11, .3), (32000, 4.4, 17, .42), (95000, 6.5, 23, .42))):
        spots, wide = [], w + 2 * drift
        for _ in range(max(2, round(wide * tall / zoom ** 2 / area * more))):
            tries = [(pick.uniform(-drift, w + drift), pick.uniform(0, tall)) for _ in range(8)]
            spots.append(max(tries, key=lambda p: min((math.dist(p, q) for q in spots), default=0)))  # keeps them apart
        d = ""
        for x, y in spots:
            turn = pick.uniform(0, math.pi / 3)
            for px, py in ((x, y - 8 * zoom), (x - drift, y - 8 * zoom - tall)):
                if i < 2:
                    d += f"M{px:.1f} {py:.1f}h0"
                    continue
                for k in range(6):  # six arms, each with two small twigs
                    a, r = turn + k * math.pi / 3, size * zoom
                    bx, by = px + math.cos(a) * r * .55, py + math.sin(a) * r * .55
                    d += f"M{px:.1f} {py:.1f}L{px + math.cos(a) * r:.1f} {py + math.sin(a) * r:.1f}"
                    d += "".join(f"M{bx:.1f} {by:.1f}l{math.cos(a + s) * r * .36:.1f} {math.sin(a + s) * r * .36:.1f}" for s in (-.95, .95))
        sheets.append(f"<g class='sway' style='animation-duration:{8 + i * 2}s'><path class='fall' style='animation-duration:{tall / speed / zoom:.1f}s' d='{d}' "
                      f"fill='none' stroke='#fff' stroke-opacity='{seen}' stroke-width='{(size if i < 2 else 1.1) * zoom:.2f}' stroke-linecap='round'/></g>")
    css = (f".fall{{animation:fall linear infinite}}@keyframes fall{{to{{transform:translate({drift:.1f}px,{tall:g}px)}}}}"
           f".sway{{animation:sway ease-in-out infinite alternate}}@keyframes sway{{from{{transform:translateX({-4 * zoom:g}px)}}to{{transform:translateX({4 * zoom:g}px)}}}}")
    return css, sheets


def snow_cap(w, name, top, corner=12, deep=5):
    """A thin, uneven layer of snow lying on the top edge of a card. top is where the card starts."""
    pick, x, upper, lower, under = random.Random(name + " cap"), corner * .3, [], [], []
    waves = [(size, pick.uniform(.8, 1.25) * long, pick.uniform(0, 6.3)) for size, long in ((.24, 52), (.14, 21), (.07, 7))]
    step = (w - 2 * x) / round((w - 2 * x) / 5)
    while x < w - corner * .3 + .1:
        side = min(x, w - x)
        edge = top + .4 + (corner - math.sqrt(corner ** 2 - (corner - side) ** 2) if side < corner else 0)  # follows the round corner
        thick = deep * (.5 + sum(size * math.sin(x / long + turn) for size, long, turn in waves)) * min(1, max(0, side - corner * .3) / corner / 1.6) ** .6
        upper.append((x, edge - thick))
        lower.append((x, edge))
        under.append((x, edge + thick * .9))
        x += step
    def curve(points):
        middle = [((a + c) / 2, (b + d) / 2) for (a, b), (c, d) in zip(points[1:], points[2:])]
        return "".join(f"Q{a:.1f} {b:.2f} {c:.1f} {d:.2f}" for (a, b), (c, d) in zip(points[1:-1], middle[:-1] + points[-1:]))
    def shape(over, below, fill):
        (x1, y1), (x2, y2) = over[0], below[-1]
        return f"<path d='M{x1:.1f} {y1:.2f}{curve(over)}L{x2:.1f} {y2:.2f}{curve(below[::-1])}z' fill='url(#{fill})'/>"
    return ("<linearGradient id='cap' x2='0' y2='1'><stop stop-color='#fff'/><stop offset='1' stop-color='#d3deed'/></linearGradient>"
            "<linearGradient id='frost' x2='0' y2='1'><stop stop-color='#dfe8f5' stop-opacity='.5'/><stop offset='1' stop-color='#dfe8f5' stop-opacity='0'/></linearGradient>"
            + shape(lower, under, "frost") + shape(upper, lower, "cap"))


def avatar():
    """The portrait, with snow falling behind and in front, but never over the face."""
    art = (ART / "avatar.svg").read_text()
    if SEASON != "winter":
        return art
    css, behind = snow(560, 864, "avatar", 1.87, 3)
    _, (_, *front) = snow(560, 864, "avatar front", 1.87, 1.6)
    masks = ("<filter id='blur' x='-20%' y='-20%' width='140%' height='140%'><feGaussianBlur stdDeviation='16'/></filter>"
             "<mask id='back'><rect x='26' y='26' width='508' height='812' fill='#fff' filter='url(#blur)'/></mask>"
             "<mask id='front'><g filter='url(#blur)'><rect x='26' y='26' width='508' height='812' fill='#fff'/><ellipse cx='356' cy='158' rx='92' ry='104'/></g></mask>")
    start = art.index("<image")
    return (art[:start] + f"<style>{css}</style>{masks}<g mask='url(#back)'>{''.join(behind)}</g>"
            + art[start:].replace("</svg>", f"<g mask='url(#front)'>{''.join(front)}</g></svg>"))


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


def count(field):
    """A total that GitHub may refuse to share with the updater: None when it does."""
    try:
        return ask("query($u:String!){user(login:$u){x:%s{totalCount}}}" % field, u=USER)["user"]["x"]["totalCount"]
    except Exception as problem:
        print(f"{field} not available: {type(problem).__name__}")


def streaks(history):
    """Current and longest run of active days. Today only counts once something has happened."""
    runs, run = [], []
    for date in sorted(history):
        if history[date]:
            run = run + [date]
        elif run:
            runs, run = runs + [run], []
    last = sorted(history)[-1]
    if not run and runs and (day(last) - day(runs[-1][-1])).days == 1:
        run = runs[-1]
    best = max(runs + [run], key=len)
    return {"now": len(run), "now_from": run[0] if run else last, "now_to": run[-1] if run else last,
            "best": len(best), "best_from": best[0] if best else last, "best_to": best[-1] if best else last}


def fetch():
    mine, own = f"author:{USER} is:public", f"user:{USER} is:public"
    searches = {
        "prs": f"{mine} is:pr", "issues": f"{mine} is:issue",
        "issue_open": f"{own} is:issue is:open", "issue_shut": f"{own} is:issue is:closed",
        "issue_skipped": f'{own} is:issue reason:"not planned"',
        "pr_open": f"{own} is:pr is:open draft:false", "pr_draft": f"{own} is:pr is:open draft:true",
        "pr_merged": f"{own} is:pr is:merged", "pr_closed": f"{own} is:pr is:closed is:unmerged"}
    data = ask("query($u:String!){" + " ".join(f"{k}:search(type:ISSUE,query:{json.dumps(v)}){{issueCount}}" for k, v in searches.items()) + """
      user(login:$u){createdAt followers{totalCount} following{totalCount} issueComments{totalCount}
        starredRepositories{totalCount} watching(privacy:PUBLIC){totalCount}
        year:repositoriesContributedTo(privacy:PUBLIC,contributionTypes:[COMMIT,PULL_REQUEST]){totalCount}
        ever:repositoriesContributedTo(privacy:PUBLIC,includeUserRepositories:true,contributionTypes:[COMMIT,ISSUE,PULL_REQUEST,REPOSITORY]){totalCount}
        repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount totalDiskUsage
          nodes{isFork stargazerCount forkCount watchers{totalCount} releases{totalCount} licenseInfo{spdxId}
            languages(first:30){edges{size node{name}}}}}
        contributionsCollection{contributionYears contributionCalendar{totalContributions
          weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}""", u=USER)
    user, year = data["user"], data["user"]["contributionsCollection"]
    days = [{"date": d["date"], "n": d["contributionCount"], "level": LEVELS[d["contributionLevel"]], "week": w, "day": d["weekday"]}
            for w, week in enumerate(year["contributionCalendar"]["weeks"]) for d in week["contributionDays"]]
    commits, reviews, history = 0, 0, {}
    for y in year["contributionYears"]:
        past = ask("""query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){contributionsCollection(from:$a,to:$b){
          totalCommitContributions totalPullRequestReviewContributions
          contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}""",
                   u=USER, a=f"{y}-01-01T00:00:00Z", b=f"{y}-12-31T23:59:59Z")["user"]["contributionsCollection"]
        commits += past["totalCommitContributions"]
        reviews += past["totalPullRequestReviewContributions"]
        history.update({d["date"]: d["contributionCount"] for w in past["contributionCalendar"]["weeks"]
                        for d in w["contributionDays"] if d["date"] <= days[-1]["date"]})
    history.update({d["date"]: d["n"] for d in days})
    repos, langs, licences = user["repositories"]["nodes"], {}, {}
    for repo in repos:
        name = (repo["licenseInfo"] or {}).get("spdxId")
        if name and name != "NOASSERTION":
            licences[name] = licences.get(name, 0) + 1
        for edge in [] if repo["isFork"] else repo["languages"]["edges"]:
            langs[edge["node"]["name"]] = langs.get(edge["node"]["name"], 0) + edge["size"]
    return {
        **{k: data[k]["issueCount"] for k in searches}, "commits": commits, "reviews": reviews,
        "comments": user["issueComments"]["totalCount"], "contributed": user["year"]["totalCount"], "contributed_ever": user["ever"]["totalCount"],
        "joined": user["createdAt"][:10], "followers": user["followers"]["totalCount"], "following": user["following"]["totalCount"],
        "starred": user["starredRepositories"]["totalCount"], "watching": user["watching"]["totalCount"],
        **{k: count(k) for k in ("organizations", "sponsoring", "sponsors", "packages")},
        "repos": user["repositories"]["totalCount"], "disk": user["repositories"]["totalDiskUsage"],
        "stars": sum(r["stargazerCount"] for r in repos), "forks": sum(r["forkCount"] for r in repos),
        "watchers": sum(r["watchers"]["totalCount"] for r in repos), "releases": sum(r["releases"]["totalCount"] for r in repos),
        "licence": max(licences, key=licences.get) if licences else None, "languages": langs,
        "total": year["contributionCalendar"]["totalContributions"], "total_ever": sum(history.values()),
        "since": min((d for d in history if history[d]), default=days[-1]["date"]), "streak": streaks(history), "days": days,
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
    body = panel(w, h, site) + text(24, 38, site, 19, 700, GOLD) + text(w - 24, 38, handle, 13.5, 500, MUTED, "end")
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
    weekdays = [0] * 7
    for d in data["days"]:
        weekdays[d["day"]] += d["n"]
    return {"best": max(d["n"] for d in data["days"]), "average": data["total"] / len(data["days"]), "active": sum(d["n"] > 0 for d in data["days"]),
            "weekday": ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"][weekdays.index(max(weekdays))]}


def when(a, b):
    """Two dates as short words: 9 to 14 Oct, or 28 Sep to 3 Oct."""
    a, b = day(a), day(b)
    if a == b:
        return f"{b.day} {b:%b}"
    return f"{a.day} to {b.day} {b:%b}" if (a.year, a.month) == (b.year, b.month) else f"{a.day} {a:%b} to {b.day} {b:%b}"


def stats_card(data):
    w, h, run = 500, 366, data["streak"]
    rows = [("star", "Stars earned", data["stars"], ""), ("commit", "Commits", data["commits"], ""), ("pull", "Pull requests", data["prs"], ""),
            ("issue", "Issues", data["issues"], ""), ("fork", "Contributed to", data["contributed"], "last year")]
    body = panel(w, h, "stats") + text(28, 46, "Aniket's GitHub Stats", 21, 700, GOLD)
    for i, (sign, name, value, note) in enumerate(rows):
        y = 84 + i * 29
        body += icon(sign, 28, y - 14) + text(58, y, name, 16) + text(296, y, short(value), 16, 700, CREAM, "end")
        body += text(66 + width(name, 16), y, note, 13, 500, MUTED) if note else ""
    total, cx, cy = sum(data["languages"].values()), 404, 126
    if total:
        top = max(data["languages"], key=data["languages"].get)
        share, n = data["languages"][top] / total, 30
        for i in range(n):  # a ring of scales
            lit = i < round(share * n)
            body += (f"<path d='M0 -8.5L5.6 0L0 8.5L-5.6 0z' transform='translate({cx} {cy}) rotate({360 / n * (i + .5):.1f}) translate(0 -57)' "
                     f"fill='{gold(.45 + .55 * i / max(1, share * n)) if lit else '#241d1a'}'/>")
        body += text(cx, cy + 6, f"{share * 100:.0f}%", 31, 700, CREAM, "middle") + text(cx, cy + 26, clip(top, 14.5, 84), 14.5, 500, MUTED, "middle")
    body += f"<path d='M28 234H472M178.500 254V342M321.500 254V342' stroke='{LINE}' fill='none'/>"
    since = day(data["since"])
    for x, value, name, note in ((103, data["total_ever"], "Contributions", f"Since {since.day} {since:%b %Y}"),
                                 (250, run["now"], "Current streak", when(run["now_from"], run["now_to"]) if run["now"] else "Starts today"),
                                 (397, run["best"], "Longest streak", when(run["best_from"], run["best_to"]) if run["best"] else "Not yet")):
        value, shift = f"{value:,}", 0
        if name == "Current streak":
            shift = 14
            body += f"<g class='f'>{icon('flame', x - width(value, 35, 700) / 2 - 18, 261, 28)}</g>"
        body += text(x + shift, 288, value, 35, 700, GOLD, "middle") + text(x, 315, name, 15, 500, CREAM, "middle") + text(x, 335, note, 13, 500, MUTED, "middle")
    label = "GitHub stats: " + ", ".join(f"{a} {b}" for _, a, b, _ in rows)
    return svg(w, h, f"{label}. {data['total_ever']} contributions since {data['since']}, current streak {run['now']}, longest streak {run['best']}", body,
               ".f{animation:f 3s ease-in-out infinite}@keyframes f{0%,100%{opacity:1}50%{opacity:.55}}")


def bar(x, y, wide, parts):
    """One bar split into parts, with a small gap between them."""
    parts = [(n, c) for n, c in parts if n]
    if not parts:
        return f"<rect x='{x:g}' y='{y:g}' width='{wide:g}' height='8' rx='4' fill='#241d1a'/>"
    total, room, out = sum(n for n, _ in parts), wide - 2 * (len(parts) - 1), ""
    for n, colour in parts:
        long = room * n / total
        out += f"<rect x='{x:.1f}' y='{y:g}' width='{max(long, 1):.1f}' height='8' rx='{min(4, long / 2):.1f}' fill='{colour}'/>"
        x += long + 2
    return out


def info_card(data, small=False):
    """Everything else about the account. The small one is for phones and narrow windows."""
    w, size, step = (440, 14, 26) if small else (846, 15, 27)
    left, middle, right = (20, 226, 20) if small else (28, 286, 540)
    wide = w - right - (20 if small else 28)

    def block(x, y, facts):
        facts = [f for f in facts if f]
        return "".join(fact(sign, x, y + i * step, line, size) for i, (sign, line) in enumerate(facts))

    def known(key, sign, line):  # skip what GitHub would not tell us
        return None if data[key] is None else (sign, line(data[key]))

    years = (day(data["days"][-1]["date"]) - day(data["joined"])).days // 365
    disk = data["disk"] / 1024
    top = 42 if small else 48
    y = top
    body = text(left, y, "Aniket on GitHub", 20 if small else 21, 700, GOLD) + text(middle, y, "My last 14 days", 13, 500, MUTED)
    body += block(left, y + 30, [("clock", f"Joined {many(years, 'year')} ago" if years else "Joined this year"), ("users", many(data["followers"], "follower"))])
    fortnight = data["days"][-14:]
    most = max(d["n"] for d in fortnight) or 1
    for i, d in enumerate(fortnight):
        colour = gold(math.sqrt(d["n"] / most)) if d["n"] else "#33261c"
        body += f"<path class='d' style='animation-delay:{i * .12:.2f}s' d='M{middle + 5 + i * 14} {y + 15}l5.500 9.500l-5.500 9.500l-5.500 -9.500z' fill='{colour}'/>"
    body += block(middle, y + 30 + step, [("fork", f"Contributed to {many(data['contributed_ever'], 'repo')}")])
    y += 30 + step + (42 if small else 45)
    body += text(left, y, "Activity", 17, 700, GOLD) + text(middle, y, "Community", 17, 700, GOLD)
    body += block(left, y + step + 2, [("commit", many(data["commits"], "commit")), ("review", many(data["reviews"], "pull request") + " reviewed"),
                                       ("pull", many(data["prs"], "pull request") + " opened"), ("issue", many(data["issues"], "issue") + " opened"),
                                       ("chat", many(data["comments"], "issue comment"))])
    body += block(middle, y + step + 2, [known("organizations", "org", lambda n: f"Member of {many(n, 'organization')}"), ("follow", f"Following {many(data['following'], 'user')}"),
                                         known("sponsoring", "heart", lambda n: f"Sponsoring {many(n, 'repo')}"), ("star", f"Starred {many(data['starred'], 'repo')}"),
                                         ("eye", f"Watching {many(data['watching'], 'repo')}")])
    y += step * 5 + (44 if small else 45)
    shelf = y
    body += text(left, y, f"{short(data['repos'])} {'repository' if data['repos'] == 1 else 'repositories'}", 17, 700, GOLD)
    body += block(left, y + step + 2, [("licence", f"Prefers *{data['licence']}* license" if data["licence"] else "No license picked yet"), ("tag", many(data["releases"], "release")),
                                       known("packages", "package", lambda n: many(n, "package")),
                                       ("disk", f"*{disk / 1024:.1f}* GB used" if disk >= 1024 else f"*{disk:.0f}* MB used")])
    body += block(middle, y + step + 2, [known("sponsors", "heart", lambda n: many(n, "sponsor")), ("star", many(data["stars"], "stargazer")),
                                         ("fork", many(data["forks"], "forker")), ("eye", many(data["watchers"], "watcher"))])
    end = y + step * 4 + 2
    # issues and pull requests on my own repositories
    y = end + 46 if small else top
    body += text(right, y, "Issues and pull requests", 17, 700, GOLD) + text(right, y + 22, "On my own repositories", 13, 500, MUTED)
    fresh, done, dull, faint = "#ffe9b8", GOLD, "#a8702a", "#6f5a48"
    y += 56
    for title, room, parts in (("Issues", 3, [("issue", data["issue_open"], "open", fresh), ("review", data["issue_shut"] - data["issue_skipped"], "closed", done), ("skipped", data["issue_skipped"], "skipped", dull)]),
                               ("Pull requests", 4 if small else 2, [("pull", data["pr_open"], "open", fresh), ("merge", data["pr_merged"], "merged", done), ("closed", data["pr_closed"], "closed", dull), ("draft", data["pr_draft"], "drafts", faint)])):
        body += text(right, y, title, 14.5, 700) + bar(right, y + 11, wide, [(n, c) for _, n, _, c in parts])
        for i, (sign, n, name, colour) in enumerate(parts):
            body += fact(sign, right + wide / room * (i % room), y + 43 + 25 * (i // room), f"*{short(n)}* {name}", 13.5, colour)
        y += 80
    # languages
    y = y + 12 if small else shelf
    langs, total = sorted(data["languages"].items(), key=lambda kv: -kv[1]), sum(data["languages"].values())
    body += text(right, y, f"{len(langs)} language{'' if len(langs) == 1 else 's'}", 17, 700, GOLD)
    shades = ["#ffdf90", "#e9b44c", "#c78d35", "#9c6b2a", "#7d5626", "#5d452c"]
    body += bar(right, y + 14, wide, [(n, c) for (_, n), c in zip(langs, shades)])
    half = wide / 2
    for i, ((name, n), colour) in enumerate(zip(langs, shades)):
        x, line = right + half * (i % 2), y + 48 + step * (i // 2)
        share, end_x = f"{n / total * 100:.0f}%" if n / total >= .01 else "<1%", half - (0 if i % 2 else 14)
        body += (f"<path d='M{x + 5:.1f} {line - 12.5:.1f}l4.500 7.500l-4.500 7.500l-4.500 -7.500z' fill='{colour}'/>" + text(x + 16, line, clip(name, 14, end_x - 22 - width(share, 13)), 14)
                 + text(x + end_x, line, share, 13, 500, MUTED, "end"))
    h = (y + 48 + step * 2 if small else end) + 28
    label = (f"Aniket on GitHub: {data['commits']} commits, {data['prs']} pull requests, {data['issues']} issues, {data['repos']} repositories, {data['stars']} stars, "
             f"{data['followers']} followers. Most used languages: " + ", ".join(f"{a} {b / total * 100:.0f}%" for a, b in langs[:5]))
    return svg(w, h, label, panel(w, h, "info") + body, ".d{animation:d 5s ease-in-out infinite}@keyframes d{0%,30%,100%{opacity:1}12%{opacity:.45}}")


def skin(data):
    """The year as python skin: one scale per day, taller and brighter when busier."""
    w, h, dx, dy, ox, oy = 846, 486, 13, 6.6, 114, 78
    days, facts, run, tall = data["days"], highlights(data), data["streak"], 74
    most = max(d["n"] for d in days) or 1
    body, weeks = panel(w, h, "year"), {}
    for d in days:
        weeks.setdefault(d["week"], []).append(d)
    for week, group in weeks.items():  # a week that has just begun still gets its whole row, or its first block would stand outside the skin
        group += [{"n": 0, "day": day} for day in range(7) if day not in {d["day"] for d in group}]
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
                up, face = 3, "#2b2019" if r < 1 else "#4d3721"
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
    for i, (value, name) in enumerate(((facts["active"], "days active" if facts["active"] != 1 else "day active"), (facts["weekday"], "is my busiest day"))):
        y = 110 + i * 27
        body += text(x, y, value, 18, 700) + text(x + width(value, 18, 700) + 8, y, name, 15, 500, MUTED)
    for y, title, lines in ((322, "Contribution streaks", (("flame", f"Current streak {many(run['now'], 'day')}"), ("star", f"Best streak {many(run['best'], 'day')}"))),
                            (412, "Contributions per day", (("up", f"Highest in a day *{facts['best']}*"), ("commit", f"Average per day *{facts['average']:.1f}*")))):
        body += text(28, y, title, 17, 700, GOLD) + "".join(fact(sign, 28, y + 27 + i * 25, line) for i, (sign, line) in enumerate(lines))
    css = ".w{animation:w 7s ease-in-out infinite}@keyframes w{0%,38%,100%{transform:translateY(0)}19%{transform:translateY(-4px)}}"
    return svg(w, h, f"{data['total']} contributions in the last year, drawn as python skin with one scale per day. "
               f"{facts['active']} days active, best streak {run['best']} days, most in a day {facts['best']}, busiest on {facts['weekday']}s", body, css)


TECH = [
    ("Fangs", "AI and machine learning", ["PyTorch", "LightGBM", "scikit-learn", "Transformers", "Ollama"]),
    ("Skin", "What people see", ["React", "TypeScript", "Tailwind", "Vite", "HTML", "CSS"]),
    ("Spine", "The logic", ["Python", "FastAPI", "Node.js", "Express", "C++"]),
    ("Belly", "Data and hardware", ["DuckDB", "MongoDB", "InfluxDB", "Redis", "Docker", "MQTT", "ESP32"]),
]


def tech_card(small=False):
    """A shelf of logos per part of the snake. The small one is for phones and narrow windows."""
    w, pad, y, body = 440 if small else 846, 20 if small else 28, 24, ""
    left, tile, tall = (pad, 74, 72) if small else (230, 78, 74)
    gap = 7.5 if small else 7
    fit, k = int((w - pad - left + gap + .01) // (tile + gap)), 0
    for i, (name, about, tools) in enumerate(TECH):
        if i:
            body += f"<path d='M{pad} {y - 16:g}H{w - pad}' stroke='{LINE}'/>"
        if small:
            body += text(pad, y + 16, name, 19, 700, GOLD) + text(pad + width(name, 19, 700) + 10, y + 16, about, 13.5, 500, MUTED)
            y += 30
        else:
            body += text(pad, y + 34, name, 21, 700, GOLD) + text(pad, y + 55, about, 14, 500, MUTED)
        for j, tool in enumerate(tools):
            x, line, logo = left + (tile + gap) * (j % fit), y + (tall + gap) * (j // fit), ICONS["logos"][tool]
            size = min(12.5, 12.5 * (tile - 8) / width(tool, 12.5))
            body += (f"<rect x='{x + .5:g}' y='{line + .5:g}' width='{tile - 1}' height='{tall - 1}' rx='9' fill='#171211' stroke='#33281f'/>"
                     f"<g class='l' style='animation-delay:{k * .16:.2f}s'><svg x='{x + tile / 2 - 14:g}' y='{line + 13:g}' width='28' height='28' viewBox='{logo['box']}'>{logo['art']}</svg></g>"
                     + text(x + tile / 2, line + 60, tool, round(size, 1), 500, CREAM, "middle"))
            k += 1
        y += (tall + gap) * ((len(tools) - 1) // fit + 1) - gap + 32
    h = y - 8
    return svg(w, h, "Tech stack. " + " ".join(f"{n}, {a}: {', '.join(t)}." for n, a, t in TECH), panel(w, h, "tech") + body,
               ".l{animation:l 8s ease-in-out infinite}@keyframes l{0%,16%,100%{transform:translateY(0)}8%{transform:translateY(-3px)}}")


LINKS = ["Resume", "LinkedIn", "LeetCode", "Kaggle", "Hugging Face", "Deep-ML"]  # the web addresses are in README.md


def link_tile(name, place):
    """A logo and a name. One picture each, because every tile opens its own page.
    The empty 2 above and below keep stacked rows apart."""
    w, h, first = 134, 50, name == "Resume"  # the resume is the one people should open first, so it is gold
    weight = 700 if first else 500
    x = (w - 22 - 9 - width(name, 15, weight)) / 2
    if first:
        sign = f"<g class='l'>{icon('resume', x, 14, 22, PANEL)}</g>"
    else:
        logo = ICONS["logos"]["Transformers" if name == "Hugging Face" else name]  # they share a logo
        sign = f"<svg class='l' style='animation-delay:{place * .3:.1f}s' x='{x:.1f}' y='14' width='22' height='22' viewBox='{logo['box']}'>{logo['art']}</svg>"
    return svg(w, h, name, f"<rect x='.5' y='2.5' width='{w - 1}' height='{h - 5}' rx='9' fill='{GOLD if first else PANEL}' stroke='{GOLD if first else '#4a3a24'}'/>"
               + (snow_cap(w, name, 2.6, 9, 3) if SEASON == "winter" else "")
               + sign + text(round(x + 31, 1), 30.2, name, 15, weight, PANEL if first else CREAM),
               ".l{animation:l 8s ease-in-out infinite}@keyframes l{0%,16%,100%{transform:translateY(0)}8%{transform:translateY(-2px)}}")


def divider():
    """A short run of scales between sections."""
    body = "".join(f"<path class='d' style='animation-delay:{abs(i) * .18:.2f}s' d='M{120 + i * 15} {12 - s}l{s * .72:.1f} {s}l-{s * .72:.1f} {s}l-{s * .72:.1f} -{s}z' fill='{gold(1 - abs(i) / 8)}'/>"
                   for i in range(-6, 7) for s in (9 - abs(i) * 1.1,))
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 240 24' width='240' height='24' role='img' aria-label=''>"
            f"<style>.d{{animation:d 5s ease-in-out infinite}}@keyframes d{{0%,30%,100%{{opacity:1}}12%{{opacity:.45}}}}{STILL}</style>{body}</svg>")


def main():
    data = fetch()
    OUT.mkdir(exist_ok=True)
    pictures = {"stats": stats_card(data), "info": info_card(data), "info-small": info_card(data, True), "year": skin(data),
                "tech": tech_card(), "tech-small": tech_card(True), "divider": divider(), "avatar": avatar()}
    pictures.update({f"link-{name.lower().replace(' ', '-')}": link_tile(name, i) for i, name in enumerate(LINKS)})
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
