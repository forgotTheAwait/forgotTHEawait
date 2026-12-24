import json
import os
import urllib.request
from html import escape
from pathlib import Path

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection { contributionCalendar { totalContributions } }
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


def card(title, rows):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="350" height="180" '
        'font-family="Segoe UI, Ubuntu, sans-serif" font-size="14">'
        '<rect width="350" height="180" rx="8" fill="#1e1e2e"/>'
        f'<text x="20" y="32" fill="#cba6f7" font-size="17" font-weight="bold">{title}</text>'
        f"{rows}</svg>"
    )


def text(x, y, value, anchor="start"):
    return f'<text x="{x}" y="{y}" fill="#cdd6f4" text-anchor="{anchor}">{escape(str(value))}</text>'


def stats_card(user):
    repos = user["repositories"]
    items = [
        ("Contributions (last year)",
         user["contributionsCollection"]["contributionCalendar"]["totalContributions"]),
        ("Public repositories", repos["totalCount"]),
        ("Stars earned", sum(r["stargazerCount"] for r in repos["nodes"])),
        ("Followers", user["followers"]["totalCount"]),
    ]
    rows = "".join(
        text(20, 65 + i * 30, label) + text(330, 65 + i * 30, value, "end")
        for i, (label, value) in enumerate(items)
    )
    return card("GitHub Stats", rows)


def languages_card(user):
    sizes, colors = {}, {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#6c7086"

    total = sum(sizes.values())
    top = sorted(sizes, key=sizes.get, reverse=True)[:5]
    rows = "" if top else text(20, 65, "No code yet")
    for i, name in enumerate(top):
        y = 60 + i * 24
        share = sizes[name] / total
        rows += text(20, y, name)
        rows += f'<rect x="130" y="{y - 9}" width="{150 * share:.1f}" height="8" rx="4" fill="{colors[name]}"/>'
        rows += text(330, y, f"{share:.0%}", "end")
    return card("Top Languages", rows)


def main():
    user = fetch(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    out = Path("profile")
    out.mkdir(exist_ok=True)
    (out / "stats.svg").write_text(stats_card(user), encoding="utf-8")
    (out / "top-langs.svg").write_text(languages_card(user), encoding="utf-8")


if __name__ == "__main__":
    main()