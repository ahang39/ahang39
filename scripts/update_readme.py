#!/usr/bin/env python3
"""Update the Recent Releases section in README.md from GitHub's public API."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "ahang39")
REPOS = [
    "MacRemote",
    "orca-relay-next",
    "vscode-copilot-open-provider",
    "chatgpt-sidebar-tools",
    "virtualmic",
]


def api_get(path: str) -> dict | None:
    req = urllib.request.Request(
        f"https://api.github.com/{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"{OWNER}-profile-updater",
            **(
                {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"}
                if os.environ.get("GITHUB_TOKEN")
                else {}
            ),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def main() -> None:
    items: list[tuple[str, str]] = []
    for repo in REPOS:
        rel = api_get(f"repos/{OWNER}/{repo}/releases/latest")
        if not rel or rel.get("draft") or rel.get("prerelease"):
            continue
        published = (rel.get("published_at") or rel.get("created_at") or "")[:10]
        tag = rel["tag_name"]
        label = tag[len("orca-"):] if tag.startswith("orca-v") else tag
        url = rel["html_url"]
        items.append((published, f"- [{repo} **{label}**]({url}) — {published}"))

    items.sort(key=lambda pair: pair[0], reverse=True)
    block = "\n".join(line for _, line in items)

    readme = Path("README.md")
    text = readme.read_text(encoding="utf-8")
    updated = re.sub(
        r"(<!-- recent_releases starts -->\n).*?(\n<!-- recent_releases ends -->)",
        rf"\1{block}\2",
        text,
        flags=re.DOTALL,
    )
    if updated != text:
        readme.write_text(updated, encoding="utf-8")
        print(f"Updated README.md with {len(items)} releases.")
    else:
        print("README.md already up to date.")


if __name__ == "__main__":
    main()
