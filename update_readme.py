#!/usr/bin/env python3
"""Refresh the 'Recently pushed' block in README.md from your public repos (stdlib only)."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_USER", "iftikharsanusi")
TOKEN = os.environ.get("GITHUB_TOKEN")
LIMIT = 5
README = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "README.md")
START, END = "<!-- recent_pushes starts -->", "<!-- recent_pushes ends -->"


def fetch_repos():
    url = f"https://api.github.com/users/{USER}/repos?type=owner&sort=pushed&direction=desc&per_page=50"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-updater"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as resp:
        return json.load(resp)


def ago(iso):
    then = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    days = (datetime.now(timezone.utc) - then).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 30:
        return f"{days}d ago"
    if days < 365:
        return f"{days // 30}mo ago"
    return f"{days // 365}y ago"


def build(repos):
    rows = []
    for r in repos:
        if r["fork"] or r["archived"] or r["private"] or r["name"].lower() == USER.lower():
            continue
        lang = f" · `{r['language']}`" if r.get("language") else ""
        desc = (r.get("description") or "").strip()
        line = f"- [**{r['name']}**]({r['html_url']}){lang} · {ago(r['pushed_at'])}"
        rows.append(line + (f"<br>{desc}" if desc else ""))
        if len(rows) == LIMIT:
            break
    return rows


def main():
    rows = build(fetch_repos())
    if not rows:
        print("No public repos to list; leaving README unchanged.")
        return
    with open(README, encoding="utf-8") as f:
        text = f.read()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        raise SystemExit("recent_pushes markers not found in README.md")
    block = START + "\n\n" + "\n".join(rows) + "\n\n" + END
    new = pattern.sub(lambda _: block, text)
    if new != text:
        with open(README, "w", encoding="utf-8") as f:
            f.write(new)
        print(f"Updated with {len(rows)} repos.")
    else:
        print("No changes.")


if __name__ == "__main__":
    main()
