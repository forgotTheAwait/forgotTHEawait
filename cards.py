import json
import os
import urllib.request
from html import escape
from pathlib import Path

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection { contributionCalendar {
      totalContributions
      weeks { contributionDays { date contributionCount } }
    } }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if "errors" in result:
        raise SystemExit(result["errors"])
    return result["data"]["user"]


FONT = "ui-monospace, SFMono-Regular, Consolas, Menlo, monospace"


def card(command, body, width=350, height=190):
    """Draw a terminal window with a shell command as its heading."""
    dots = "".join(
        f'<circle cx="{18 + i * 16}" cy="16" r="5" fill="{c}"/>'
        for i, c in enumerate(("#f38ba8", "#f9e2af", "#a6e3a1"))
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}" font-size="13">'
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" '
        'fill="#1e1e2e" stroke="#313244"/>'
        f'{dots}<path d="M1 32H{width - 1}" stroke="#313244"/>'
        f'<text x="20" y="57" fill="#cba6f7"><tspan fill="#a6e3a1">$ </tspan>{command}</text>'
        f"{body}</svg>"
    )


def text(x, y, value, anchor="start", color="#cdd6f4"):
    return f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>'


def stats_card(user):
    repos = user["repositories"]
    items = [
        ("Contributions (1 year)",
         user["contributionsCollection"]["contributionCalendar"]["totalContributions"]),
        ("Public repositories", repos["totalCount"]),
        ("Stars earned", sum(r["stargazerCount"] for r in repos["nodes"])),
        ("Followers", user["followers"]["totalCount"]),
    ]
    rows = "".join(
        text(20, 88 + i * 27, label) + text(330, 88 + i * 27, value, "end", "#f9e2af")
        for i, (label, value) in enumerate(items)
    )
    return card("git stats", rows)


def languages_card(user):
    sizes, colors = {}, {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#6c7086"

    total = sum(sizes.values())
    top = sorted(sizes, key=sizes.get, reverse=True)[:5]
    rows = "" if top else text(20, 88, "No code yet")
    for i, name in enumerate(top):
        y = 86 + i * 22
        share = sizes[name] / total
        rows += text(20, y, name)
        filled = max(1, round(share * 16))
        for block in range(16):
            fill = colors[name] if block < filled else "#313244"
            rows += f'<rect x="{135 + block * 9}" y="{y - 10}" width="7" height="11" fill="{fill}"/>'
        rows += text(330, y, f"{share:.0%}", "end")
    return card("du --languages", rows)


def activity_card(user):
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]][-31:]
    peak = max([d["contributionCount"] for d in days] + [1])
    bars = text(680, 57, f"busiest day: {peak if any(d['contributionCount'] for d in days) else 0}", "end")
    for i, day in enumerate(days):
        count = day["contributionCount"]
        height = max(3, 90 * count / peak)
        color = "#cba6f7" if count else "#313244"
        bars += (f'<rect x="{20 + i * 660 / len(days):.1f}" y="{170 - height:.1f}" '
                 f'width="15" height="{height:.1f}" rx="2" fill="{color}"/>')
    bars += text(20, 190, days[0]["date"], color="#7f849c")
    bars += text(680, 190, days[-1]["date"], "end", "#7f849c")
    return card("git log --since='31 days ago'", bars, width=700, height=205)


def main():
    user = fetch(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    out = Path("profile")
    out.mkdir(exist_ok=True)
    (out / "stats.svg").write_text(stats_card(user), encoding="utf-8")
    (out / "top-langs.svg").write_text(languages_card(user), encoding="utf-8")
    (out / "activity.svg").write_text(activity_card(user), encoding="utf-8")


if __name__ == "__main__":
    main()