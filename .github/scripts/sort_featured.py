#!/usr/bin/env python3
"""Rebuild the Featured work table in README.md, sorted by star count."""

import json
import os
import pathlib
import urllib.request

OWNER = "cpeoples"
ROOT = pathlib.Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
DATA = ROOT / ".github" / "featured.json"
START = "<!-- FEATURED:START -->"
END = "<!-- FEATURED:END -->"


def stars(repo):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{OWNER}/{repo}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": OWNER},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("stargazers_count", 0)


def card(item):
    repo = item["repo"]
    url = f"https://github.com/{OWNER}/{repo}"
    stars_badge = (
        f"https://img.shields.io/github/stars/{OWNER}/{repo}"
        "?logo=github&label=&color=3fb950"
    )
    forks_badge = (
        f"https://img.shields.io/github/forks/{OWNER}/{repo}"
        "?logo=github&label=Forks&color=58a6ff"
    )
    return (
        '    <td width="50%" valign="top">\n'
        f'      <p><img src="{item["icon"]}" height="{item["icon_height"]}" align="top" alt="" /> '
        f'&nbsp;<b><a href="{url}">{repo}</a></b></p>\n'
        f'      <p>{item["desc"]}</p>\n'
        "      <p>\n"
        f'        <img src="{item["lang_badge"]}" alt="{item["lang_alt"]}" />\n'
        f'        <img src="{stars_badge}" alt="Stars" />\n'
        f'        <img src="{forks_badge}" alt="Forks" />\n'
        "      </p>\n"
        "    </td>"
    )


def table(items):
    rows = []
    for i in range(0, len(items), 2):
        pair = items[i : i + 2]
        rows.append("  <tr>\n" + "\n".join(card(x) for x in pair) + "\n  </tr>")
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def main():
    items = json.loads(DATA.read_text())
    items.sort(key=lambda x: stars(x["repo"]), reverse=True)
    block = f"{START}\n{table(items)}\n{END}"

    text = README.read_text()
    before, rest = text.split(START, 1)
    _, after = rest.split(END, 1)
    README.write_text(before + block + after)


if __name__ == "__main__":
    main()
