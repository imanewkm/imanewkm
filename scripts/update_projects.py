"""Refresh the README project list from unauthenticated public GitHub metadata."""

import json
import os
import urllib.request
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- RECENT-PROJECTS:START -->"
END = "<!-- RECENT-PROJECTS:END -->"


def fetch_projects():
    projects = []
    page = 1
    while len(projects) < 3:
        request = urllib.request.Request(
            f"https://api.github.com/users/imanewkm/repos?type=owner&sort=pushed&direction=desc&per_page=100&page={page}",
            headers={"User-Agent": "imanewkm-public-profile", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            repositories = json.load(response)
        if not isinstance(repositories, list):
            raise ValueError("Expected public repository list")
        for repo in repositories:
            if not repo["private"] and not repo["fork"] and not repo["archived"] and repo["name"] != "imanewkm":
                projects.append(repo)
                if len(projects) == 3:
                    break
        if len(repositories) < 100:
            break
        page += 1
    return projects


def render_projects(projects):
    entries = []
    for repo in projects:
        name = escape(repo["name"])
        url = "https://github.com/imanewkm/" + quote(repo["name"], safe="")
        description = escape(repo.get("description") or "")
        language = escape(repo.get("language") or "")
        content = f'<a href="{url}"><strong>{name}</strong></a>'
        if description:
            content += "<br>" + description
        if language:
            content += "<br><sub>" + language + "</sub>"
        entries.append("<p>" + content + "</p>")
    return "\n\n".join(entries) or "<p>No recent public projects to display.</p>"


def main():
    target = ROOT / "README.md"
    readme = target.read_text(encoding="utf-8")
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("Expected one recent-projects block")
    before, rest = readme.split(START)
    _, after = rest.split(END)
    updated = before + START + "\n\n" + render_projects(fetch_projects()) + "\n\n" + END + after
    temporary = target.with_suffix(".tmp")
    temporary.write_text(updated, encoding="utf-8")
    os.replace(temporary, target)
    print("Updated recent public projects")


if __name__ == "__main__":
    main()
