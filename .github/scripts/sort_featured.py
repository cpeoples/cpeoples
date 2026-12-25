#!/usr/bin/env python3
"""Rebuild the Featured work table in README.md, sorted by star count.

Star and fork counts are fetched once from the GitHub API and baked into
static shields.io badges. Static badges carry the value in the URL, so they
never call GitHub at render time and cannot show the "invalid" fallback that
the live ``shields.io/github/stars`` endpoint produces when GitHub rate-limits
shields. The API read uses bounded exponential backoff; a repo that still
fails keeps its last committed counts.
"""

import json
import os
import pathlib
import re
import time
import urllib.error
import urllib.request

OWNER = "cpeoples"
ROOT = pathlib.Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
DATA = ROOT / ".github" / "featured.json"
START = "<!-- FEATURED:START -->"
END = "<!-- FEATURED:END -->"

MAX_ATTEMPTS = 5
BASE_DELAY = 2.0

# Last known counts, so a transient API failure keeps the committed value
# instead of resetting a card to zero.
_LAST_STARS = re.compile(
    r"badge/-(\d+)-3fb950\?logo=github&label=%E2%98%85[^\"]*\"\s+alt=\"([a-zA-Z0-9._-]+) stars\""
)
_LAST_FORKS = re.compile(
    r"badge/Forks-(\d+)-58a6ff\?logo=github[^\"]*\"\s+alt=\"([a-zA-Z0-9._-]+) forks\""
)


def _get(url):
    req = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json", "User-Agent": OWNER}
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    for attempt in range(MAX_ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            # 404 is terminal; retrying will not help.
            if isinstance(exc, urllib.error.HTTPError) and exc.code == 404:
                raise
            if attempt == MAX_ATTEMPTS - 1:
                raise
            time.sleep(BASE_DELAY * (2**attempt))
    raise RuntimeError("unreachable")


def counts(repo, fallback):
    """(stars, forks) for ``repo``; the last committed counts on failure."""
    try:
        data = _get(f"https://api.github.com/repos/{OWNER}/{repo}")
        return data.get("stargazers_count", 0), data.get("forks_count", 0)
    except Exception:
        return fallback.get(repo, (0, 0))


def read_last_counts():
    text = README.read_text()
    out = {}
    for n, repo in _LAST_STARS.findall(text):
        out[repo] = (int(n), out.get(repo, (0, 0))[1])
    for n, repo in _LAST_FORKS.findall(text):
        out[repo] = (out.get(repo, (0, 0))[0], int(n))
    return out


def card(item, stars, forks):
    repo = item["repo"]
    url = f"https://github.com/{OWNER}/{repo}"
    # Static badges: the count is in the URL, so GitHub is never queried at
    # render time. %E2%98%85 is a star glyph label.
    stars_badge = f"https://img.shields.io/badge/-{stars}-3fb950?logo=github&label=%E2%98%85&labelColor=30363d"
    forks_badge = f"https://img.shields.io/badge/Forks-{forks}-58a6ff?logo=github&labelColor=30363d"
    return (
        '    <td width="50%" valign="top">\n'
        f'      <p><img src="{item["icon"]}" height="{item["icon_height"]}" align="top" alt="" /> '
        f'&nbsp;<b><a href="{url}">{repo}</a></b></p>\n'
        f'      <p>{item["desc"]}</p>\n'
        "      <p>\n"
        f'        <img src="{item["lang_badge"]}" alt="{item["lang_alt"]}" />\n'
        f'        <img src="{stars_badge}" alt="{repo} stars" />\n'
        f'        <img src="{forks_badge}" alt="{repo} forks" />\n'
        "      </p>\n"
        "    </td>"
    )


def table(items, counts_by_repo):
    rows = []
    for i in range(0, len(items), 2):
        pair = items[i : i + 2]
        cards = [card(x, *counts_by_repo[x["repo"]]) for x in pair]
        rows.append("  <tr>\n" + "\n".join(cards) + "\n  </tr>")
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def main():
    items = json.loads(DATA.read_text())
    fallback = read_last_counts()
    counts_by_repo = {x["repo"]: counts(x["repo"], fallback) for x in items}

    items.sort(key=lambda x: counts_by_repo[x["repo"]][0], reverse=True)
    block = f"{START}\n{table(items, counts_by_repo)}\n{END}"

    text = README.read_text()
    before, rest = text.split(START, 1)
    _, after = rest.split(END, 1)
    README.write_text(before + block + after)


if __name__ == "__main__":
    main()
