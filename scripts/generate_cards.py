#!/usr/bin/env python3
"""
Generate animated GitHub profile cards as SVG:
  assets/stats.svg          - commits / PRs / issues / stars / repos as stacked squares
  assets/languages.svg      - 10x10 waffle of most-used languages
  assets/contributions.svg  - contribution heatmap with current and longest streak

The animation is pure CSS @keyframes, so it plays when GitHub shows the SVG
as an <img> in a README. Standard library only, no pip installs needed.

Env vars:
  GH_TOKEN        token for the GitHub GraphQL API (GITHUB_TOKEN also works)
  GH_USER         GitHub username (default: Om072005)
  OUT_DIR         output folder (default: assets)
  EXCLUDE_LANGS   comma-separated languages to leave out, e.g. "HTML,CSS"

Run with --sample to render made-up data without calling the API.
"""
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "Om072005")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
OUT = Path(os.environ.get("OUT_DIR", "assets"))
EXCLUDE = {s.strip().lower() for s in os.environ.get("EXCLUDE_LANGS", "").split(",") if s.strip()}

# ---------------------------------------------------------------- look
PANEL = "#313338"    # Discord chat background
BORDER = "#3f4147"
TEXT = "#f2f3f5"
MUTED = "#949ba4"
ACCENT = "#22d3ee"
# empty, then cyan getting darker as activity goes up
LEVELS = ["#41434a", "#a5f3fc", "#67e8f9", "#06b6d4", "#0e7490"]
LANG_SHADES = ["#06b6d4", "#cffafe", "#0e7490", "#7dd3fc", "#164e63", "#6d717a"]
HIGHLIGHT = "#ecfeff"  # outline for longest-streak days
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
LOOP = 11.0  # seconds per animation cycle


class Delays:
    """Hands out CSS classes for animation-delay, quantised so the CSS stays small."""

    STEP = 0.02

    def __init__(self):
        self.used = set()

    def __call__(self, seconds):
        n = max(0, round(seconds / self.STEP))
        self.used.add(n)
        return f"d{n}"

    def css(self):
        return "".join(f".d{n}{{animation-delay:{n * self.STEP:.2f}s}}" for n in sorted(self.used))


def style(delays):
    p = lambda s: f"{s / LOOP * 100:.2f}%"
    hold, gone = p(9.3), p(9.65)
    return (
        "<style>"
        f"text{{font-family:{FONT}}}"
        f"@keyframes pop{{0%{{opacity:0;transform:scale(.2)}}{p(.28)}{{opacity:1;transform:scale(1.18)}}"
        f"{p(.45)},{hold}{{opacity:1;transform:scale(1)}}{gone},100%{{opacity:0;transform:scale(.2)}}}}"
        f"@keyframes fade{{0%{{opacity:0;transform:translateY(6px)}}"
        f"{p(.45)},{hold}{{opacity:1;transform:translateY(0)}}{gone},100%{{opacity:0;transform:translateY(6px)}}}}"
        f"@keyframes drop{{0%{{opacity:0;transform:translateY(-70px)}}{p(.3)}{{opacity:1;transform:translateY(4px)}}"
        f"{p(.5)},{hold}{{opacity:1;transform:translateY(0)}}{gone},100%{{opacity:0;transform:translateY(-70px)}}}}"
        f".pop,.fade,.drop{{animation-duration:{LOOP}s;animation-timing-function:ease-out;"
        "animation-iteration-count:infinite;animation-fill-mode:backwards;"
        "transform-box:fill-box;transform-origin:center}"
        ".pop{animation-name:pop}.fade{animation-name:fade}.drop{animation-name:drop}"
        + delays.css()
        + "@media (prefers-reduced-motion:reduce){.pop,.fade,.drop{animation:none}}"
        "</style>"
    )


def svg(w, h, title, body, delays):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>{style(delays)}'
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{PANEL}" stroke="{BORDER}"/>'
        f"{body}</svg>"
    )


def header(x, y, title, sub, d):
    icon = "".join(
        f'<rect x="{x + c * 6}" y="{y - 11 + r * 6}" width="4.5" height="4.5" rx="1" fill="{LEVELS[2 + (r + c) % 3]}"/>'
        for r in range(2) for c in range(2)
    )
    sub_x = x + 18 + len(title) * 9.3 + 10
    return (
        f'<g class="fade {d(0)}">{icon}'
        f'<text x="{x + 18}" y="{y}" fill="{TEXT}" font-size="15" font-weight="700">{escape(title)}</text>'
        f'<text x="{sub_x:.0f}" y="{y}" fill="{MUTED}" font-size="11">{escape(sub)}</text></g>'
    )


def fmt_num(n):
    return f"{n:,}"


# ---------------------------------------------------------------- stats
def stats_card(s):
    W, H = 630, 400
    d = Delays()
    metrics = [("Commits", s["commits"]), ("PRs", s["prs"]), ("Issues", s["issues"]),
               ("Stars", s["stars"]), ("Repos", s["repos"])]
    vmax = max(v for _, v in metrics) or 1
    max_rows, cell, pitch, base = 13, 13, 16, 318
    col_w = (W - 48) / len(metrics)
    out = [header(24, 40, "Stats", "last 12 months", d)]
    out.append(f'<line x1="24" y1="{base + 7}" x2="{W - 24}" y2="{base + 7}" stroke="{BORDER}" '
               f'stroke-width="1.5" stroke-dasharray="2 3"/>')
    for i, (label, v) in enumerate(metrics):
        rows = 0 if v <= 0 else max(1, round(max_rows * math.log1p(v) / math.log1p(vmax)))
        cx = 24 + col_w * i + col_w / 2
        x0 = cx - (3 * pitch - 3) / 2
        t0 = 0.15 + i * 0.18
        for r in range(rows):
            lvl = 4 if rows == 1 else 1 + round(3 * r / (rows - 1))
            y = base - (r + 1) * pitch
            for c in range(3):
                out.append(f'<rect class="drop {d(t0 + r * 0.04)}" x="{x0 + c * pitch:.1f}" y="{y}" '
                           f'width="{cell}" height="{cell}" rx="2" fill="{LEVELS[lvl]}"/>')
        top = base - rows * pitch - 12
        out.append(f'<text class="fade {d(t0 + rows * 0.04 + 0.1)}" x="{cx:.1f}" y="{top}" fill="{TEXT}" '
                   f'font-size="15" font-weight="700" text-anchor="middle">{fmt_num(v)}</text>')
        out.append(f'<text class="fade {d(t0)}" x="{cx:.1f}" y="{base + 30}" fill="{MUTED}" '
                   f'font-size="12" text-anchor="middle">{label}</text>')
    out.append(f'<text class="fade {d(1.2)}" x="{W / 2}" y="{H - 24}" fill="{MUTED}" font-size="10" '
               f'text-anchor="middle">log scale · stars and repos are all-time</text>')
    return svg(W, H, "GitHub stats: commits, pull requests, issues, stars and repositories", "".join(out), d)


# ---------------------------------------------------------------- languages
def languages_card(langs):
    W, H = 630, 400
    d = Delays()
    total = sum(langs.values()) or 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1])
    top, rest = ranked[:5], sum(v for _, v in ranked[5:])
    items = top + ([("Other", rest)] if rest else [])
    # largest-remainder rounding so the squares add up to exactly 100
    raw = [v / total * 100 for _, v in items]
    pct = [math.floor(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: -(raw[i] - pct[i]))[: 100 - sum(pct)]:
        pct[i] += 1

    out = [header(24, 40, "Languages", "by code size", d)]
    colors = []
    for i, n in enumerate(pct):
        colors += [LANG_SHADES[i]] * n
    colors += [LEVELS[0]] * (100 - len(colors))
    cell, pitch, gx, gy = 19, 23, 28, 68
    for k, color in enumerate(colors):
        r, c = divmod(k, 10)
        out.append(f'<rect class="pop {d(0.15 + (r + c) * 0.06)}" x="{gx + c * pitch}" y="{gy + r * pitch}" '
                   f'width="{cell}" height="{cell}" rx="3" fill="{color}"/>')
    out.append(f'<text class="fade {d(1.2)}" x="{gx}" y="{gy + 10 * pitch + 22}" fill="{MUTED}" '
               f'font-size="10">1 square = 1%</text>')
    lx, ly = 318, 92
    for i, ((name, _), p) in enumerate(zip(items, pct)):
        y = ly + i * 36
        out.append(
            f'<g class="fade {d(0.4 + i * 0.12)}">'
            f'<rect x="{lx}" y="{y - 12}" width="14" height="14" rx="3" fill="{LANG_SHADES[i]}"/>'
            f'<text x="{lx + 26}" y="{y}" fill="{TEXT}" font-size="13">{escape(name[:22])}</text>'
            f'<text x="{W - 32}" y="{y}" fill="{TEXT}" font-size="13" font-weight="700" '
            f'text-anchor="end">{p}%</text></g>'
        )
    return svg(W, H, "Most used languages", "".join(out), d)


# ---------------------------------------------------------------- contributions
def streaks(days):
    """days: list of (date, count) sorted by date. Returns (current, longest) as (len, start, end)."""
    best, run, run_start = (0, None, None), 0, None
    for day, n in days:
        if n > 0:
            run_start = day if run == 0 else run_start
            run += 1
            if run > best[0]:
                best = (run, run_start, day)
        else:
            run = 0
    cur, end, i = 0, None, len(days) - 1
    if i >= 0 and days[i][1] == 0:  # today with no contributions yet doesn't break the streak
        i -= 1
    while i >= 0 and days[i][1] > 0:
        end = end or days[i][0]
        cur += 1
        i -= 1
    current = (cur, days[i + 1][0] if cur else None, end)
    return current, best


def date_range(a, b):
    if not a:
        return "no active streak"
    if a.year == b.year:
        return f"{a:%b} {a.day} – {b:%b} {b.day}, {b.year}"
    return f"{a:%b} {a.day}, {a.year} – {b:%b} {b.day}, {b.year}"


def contributions_card(cal):
    W, H = 1280, 330
    d = Delays()
    weeks = cal["weeks"]
    days = [(dt.date.fromisoformat(x["date"]), x["contributionCount"]) for w in weeks for x in w["contributionDays"]]
    (cur_n, cur_a, cur_b), (best_n, best_a, best_b) = streaks(days)
    in_best = set()
    if best_n:
        in_best = {best_a + dt.timedelta(days=k) for k in range(best_n)}
    level_of = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

    cell, pitch, x0, y0 = 14, 17, 62, 92
    out = [header(24, 40, "Contributions", "last 12 months", d)]
    # day labels
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text class="fade {d(0.1)}" x="24" y="{y0 + r * pitch + 11}" fill="{MUTED}" font-size="10">{name}</text>')
    # month labels, placed where a new month starts (skip a cramped first label)
    prev = None
    for i, w in enumerate(weeks):
        m = dt.date.fromisoformat(w["contributionDays"][0]["date"]).month
        if m != prev:
            nxt = next((j for j in range(i + 1, len(weeks))
                        if dt.date.fromisoformat(weeks[j]["contributionDays"][0]["date"]).month != m), len(weeks))
            if not (i == 0 and nxt - i < 3):
                label = dt.date(2000, m, 1).strftime("%b")
                out.append(f'<text class="fade {d(0.1 + i * 0.022)}" x="{x0 + i * pitch}" y="{y0 - 10}" '
                           f'fill="{MUTED}" font-size="10">{label}</text>')
            prev = m
    # heatmap
    for i, w in enumerate(weeks):
        for x in w["contributionDays"]:
            r = x["weekday"]
            day = dt.date.fromisoformat(x["date"])
            lvl = level_of.get(x.get("contributionLevel"), 0)
            if "contributionLevel" not in x:  # fallback when level is missing
                n = x["contributionCount"]
                lvl = 0 if n == 0 else 1 if n < 3 else 2 if n < 6 else 3 if n < 10 else 4
            hl = f' stroke="{HIGHLIGHT}" stroke-width="1.3"' if day in in_best else ""
            out.append(f'<rect class="pop {d(0.15 + i * 0.022 + r * 0.015)}" x="{x0 + i * pitch}" '
                       f'y="{y0 + r * pitch}" width="{cell}" height="{cell}" rx="2.5" fill="{LEVELS[lvl]}"{hl}/>')
    grid_right = x0 + len(weeks) * pitch - 3
    ly = y0 + 7 * pitch + 24
    out.append(f'<g class="fade {d(1.3)}">'
               f'<rect x="{x0}" y="{ly - 10}" width="11" height="11" rx="2" fill="{LEVELS[3]}" stroke="{HIGHLIGHT}" stroke-width="1.3"/>'
               f'<text x="{x0 + 18}" y="{ly}" fill="{MUTED}" font-size="10">longest streak</text>')
    lx = grid_right - 5 * 15 - 30
    out.append(f'<text x="{lx - 8}" y="{ly}" fill="{MUTED}" font-size="10" text-anchor="end">Less</text>')
    for k in range(5):
        out.append(f'<rect x="{lx + k * 15}" y="{ly - 10}" width="11" height="11" rx="2" fill="{LEVELS[k]}"/>')
    out.append(f'<text x="{lx + 5 * 15 + 4}" y="{ly}" fill="{MUTED}" font-size="10">More</text></g>')
    total = cal["totalContributions"]
    out.append(f'<text class="fade {d(1.4)}" x="{x0}" y="{ly + 40}" fill="{TEXT}" font-size="13" '
               f'font-weight="700">{fmt_num(total)} contributions in the last year</text>')

    # right panel
    px = grid_right + 34
    out.append(f'<line x1="{px - 14}" y1="70" x2="{px - 14}" y2="{H - 24}" stroke="{BORDER}" '
               f'stroke-width="1.5" stroke-dasharray="2 3"/>')
    first = days[0][0] if days else dt.date.today()
    blocks = [
        ("Total contributions", fmt_num(total), f"{first:%b} {first.day}, {first.year} – Present", TEXT),
        ("Current streak", f"{cur_n} day{'s' if cur_n != 1 else ''}", date_range(cur_a, cur_b), TEXT),
        ("Longest streak", f"{best_n} day{'s' if best_n != 1 else ''}", date_range(best_a, best_b), ACCENT),
    ]
    for k, (label, value, sub, color) in enumerate(blocks):
        y = 92 + k * 78
        out.append(f'<g class="fade {d(0.5 + k * 0.25)}">'
                   f'<text x="{px}" y="{y}" fill="{MUTED}" font-size="11">{label}</text>'
                   f'<text x="{px}" y="{y + 30}" fill="{color}" font-size="26" font-weight="700">{value}</text>'
                   f'<text x="{px}" y="{y + 49}" fill="{MUTED}" font-size="10.5">{sub}</text></g>')
    return svg(W, H, "Contribution graph with current and longest streak", "".join(out), d)


# ---------------------------------------------------------------- data
def gql(query, variables):
    if not TOKEN:
        sys.exit("Set GH_TOKEN (or GITHUB_TOKEN) to call the GitHub API, or run with --sample.")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                 "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]


CONTRIB_Q = """query($login:String!){user(login:$login){contributionsCollection{
  totalCommitContributions totalPullRequestContributions totalIssueContributions
  contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""

REPOS_Q = """query($login:String!,$after:String){user(login:$login){
  repositories(ownerAffiliations:OWNER,isFork:false,first:100,after:$after){
    totalCount pageInfo{hasNextPage endCursor}
    nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""


def fetch():
    cc = gql(CONTRIB_Q, {"login": USER})["user"]["contributionsCollection"]
    stars, repos, langs, after = 0, 0, {}, None
    while True:
        page = gql(REPOS_Q, {"login": USER, "after": after})["user"]["repositories"]
        repos = page["totalCount"]
        for node in page["nodes"]:
            stars += node["stargazerCount"]
            for e in node["languages"]["edges"]:
                name = e["node"]["name"]
                if name.lower() not in EXCLUDE:
                    langs[name] = langs.get(name, 0) + e["size"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    stats = {"commits": cc["totalCommitContributions"], "prs": cc["totalPullRequestContributions"],
             "issues": cc["totalIssueContributions"], "stars": stars, "repos": repos}
    return stats, langs, cc["contributionCalendar"]


def sample():
    rnd = random.Random(7)
    today = dt.date.today()
    start = today - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)  # back to Sunday, like GitHub
    weeks, week, total, day = [], [], 0, start
    while day <= today:
        n = 0 if rnd.random() < 0.6 else rnd.choice([1, 1, 2, 3, 4, 6, 9])
        total += n
        lvl = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"][
            0 if n == 0 else 1 if n < 3 else 2 if n < 5 else 3 if n < 8 else 4]
        week.append({"date": day.isoformat(), "weekday": (day.weekday() + 1) % 7,
                     "contributionCount": n, "contributionLevel": lvl})
        if len(week) == 7:
            weeks.append({"contributionDays": week})
            week = []
        day += dt.timedelta(days=1)
    if week:
        weeks.append({"contributionDays": week})
    stats = {"commits": 218, "prs": 1, "issues": 0, "stars": 4, "repos": 12}
    langs = {"Python": 860, "TypeScript": 70, "Jupyter Notebook": 30, "CSS": 20, "JavaScript": 20}
    return stats, langs, {"totalContributions": total, "weeks": weeks}


def main():
    stats, langs, cal = sample() if "--sample" in sys.argv else fetch()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stats.svg").write_text(stats_card(stats), encoding="utf-8")
    (OUT / "languages.svg").write_text(languages_card(langs), encoding="utf-8")
    (OUT / "contributions.svg").write_text(contributions_card(cal), encoding="utf-8")
    print(f"Wrote cards for {USER} to {OUT}/")


if __name__ == "__main__":
    main()
