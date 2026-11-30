"""Import a user's starred GitHub repositories as links (first draft)."""
import json
import os
import urllib.request

API = "https://api.github.com/users/{user}/starred?per_page=100"


def fetch_starred(user: str) -> list[dict]:
    token = os.environ["LINKSHELF_GITHUB_TOKEN"]
    req = urllib.request.Request(API.format(user=user), headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def to_links(repos: list[dict]) -> list[dict]:
    return [{"url": r["html_url"], "title": r["full_name"], "tags": ["github"]} for r in repos]
