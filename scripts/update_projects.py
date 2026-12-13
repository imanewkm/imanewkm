"""Refresh README project cards from unauthenticated public GitHub metadata."""

import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path
from urllib.parse import quote

try:
    from .update_profile import GLYPHS, MUTED, TEXT, pixel_text
except ImportError:
    from update_profile import GLYPHS, MUTED, TEXT, pixel_text

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- RECENT-PROJECTS:START -->"
END = "<!-- RECENT-PROJECTS:END -->"
CARD_DIR = "assets/projects"
CARD_WIDTH = 286
CARD_HEIGHT = 204
# Rendered width; three fit the 846px profile column, one per row below it.
DISPLAY_WIDTH = 265
BLUE = "#70b7ff"
LINE = "#497fb5"
TITLE_LINES = 2
DESCRIPTION_LINES = 2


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


def glyph(char):
    return GLYPHS["glyphs"].get(char) or GLYPHS["glyphs"]["?"]


def text_width(text, size):
    return sum(glyph(char)["advance"] for char in text) * size / GLYPHS["unitsPerEm"]


def wrap(text, size, limit, lines):
    """Greedy word wrap; overflow past the last line becomes an ellipsis."""
    rows, row = [], ""
    for word in text.split():
        while text_width(word, size) > limit:
            cut = max(1, int(len(word) * limit / text_width(word, size)))
            while cut > 1 and text_width(word[:cut], size) > limit:
                cut -= 1
            if row:
                rows.append(row)
                row = ""
            rows.append(word[:cut])
            word = word[cut:]
        candidate = f"{row} {word}" if row else word
        if text_width(candidate, size) <= limit:
            row = candidate
            continue
        if row:
            rows.append(row)
        row = word
    if row:
        rows.append(row)
    if len(rows) > lines:
        rows = rows[:lines]
        while rows[-1] and text_width(rows[-1] + "...", size) > limit:
            rows[-1] = rows[-1][:-1]
        rows[-1] = rows[-1].rstrip() + "..."
    return [row for row in rows if row]


def fitted_title(name, limit, size=16):
    """Shrink, then truncate, so a title always fits its two lines."""
    display = name.replace("_", " ")
    while size > 10 and text_width(display, size) > limit * TITLE_LINES:
        size -= 1
    while display and text_width(display, size) > limit * TITLE_LINES:
        display = display[:-1]
        if text_width(display + "...", size) <= limit * TITLE_LINES:
            display = display.rstrip() + "..."
            break
    return display, size


def card_svg(repo, index):
    name = repo["name"]
    description = (repo.get("description") or "").strip()
    language = (repo.get("language") or "").strip()
    limit = CARD_WIDTH - 2 * 16
    content = (f'<rect x=".5" y=".5" width="{CARD_WIDTH-1}" height="{CARD_HEIGHT-1}" fill="#101f35" stroke="{LINE}"/>'
               f'<rect x="1" y="1" width="{CARD_WIDTH-2}" height="33" fill="#172d49"/>'
               f'<path d="M1 34H{CARD_WIDTH-1}" stroke="{LINE}"/>'
               '<rect x="15" y="13" width="7" height="7" fill="#70b7ff"/>')
    content += pixel_text(f"PROJECT / {index:02d}", 31, 23, 8, MUTED)
    display, size = fitted_title(name, limit)
    for row, line in enumerate(wrap(display, size, limit, TITLE_LINES)):
        content += pixel_text(line, 16, 63 + row * 24, size, TEXT)
    if description:
        for row, line in enumerate(wrap(description, 10.5, limit, DESCRIPTION_LINES)):
            content += pixel_text(line, 16, 119 + row * 17, 10.5, MUTED)
    if language:
        language_size = 8.5
        while language_size > 6 and text_width(language, language_size) > limit - 8:
            language_size -= 0.5
        content += (f'<rect x="15" y="160" width="255" height="26" fill="#172d49" stroke="#304963"/>'
                    f'<path d="M15 160V186" stroke="{BLUE}" stroke-width="2"/>')
        content += pixel_text(language, 24, 181, language_size, BLUE)
    title = escape(name)
    summary = " ".join(part for part in (description, language) if part)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_WIDTH}" height="{CARD_HEIGHT}" '
            f'viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" role="img" aria-labelledby="title desc">'
            f'<title id="title">{title}</title><desc id="desc">{escape(summary)}</desc>'
            f'{content}</svg>\n')


def slug_for(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def write_cards(projects, directory):
    """Write every card, then drop cards for projects no longer shown."""
    directory.mkdir(parents=True, exist_ok=True)
    written = set()
    for index, repo in enumerate(projects, start=1):
        content = card_svg(repo, index)
        ET.fromstring(content)
        target = directory / (slug_for(repo["name"]) + ".svg")
        temporary = target.with_suffix(".tmp")
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, target)
        written.add(target.name)
    return written


def remove_stale_cards(directory, keep):
    for card in directory.glob("*.svg"):
        if card.name not in keep:
            card.unlink()


def render_projects(projects):
    cards = []
    for repo in projects:
        name = escape(repo["name"])
        url = "https://github.com/imanewkm/" + quote(repo["name"], safe="")
        summary = " ".join(part for part in (repo.get("description") or "", repo.get("language") or "") if part)
        alt = escape(f"{repo['name']}: {summary}" if summary else repo["name"])
        cards.append(f'<a href="{url}"><img src="{CARD_DIR}/{slug_for(repo["name"])}.svg" '
                     f'width="{DISPLAY_WIDTH}" alt="{alt}"></a>')
    return '<p align="center">' + " ".join(cards) + "</p>" if cards else "<p>No recent public projects to display.</p>"


def main():
    target = ROOT / "README.md"
    readme = target.read_text(encoding="utf-8")
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("Expected one recent-projects block")
    projects = fetch_projects()
    cards = write_cards(projects, ROOT / CARD_DIR)
    before, rest = readme.split(START)
    _, after = rest.split(END)
    updated = before + START + "\n\n" + render_projects(projects) + "\n\n" + END + after
    temporary = target.with_suffix(".tmp")
    temporary.write_text(updated, encoding="utf-8")
    os.replace(temporary, target)
    remove_stale_cards(ROOT / CARD_DIR, cards)
    print(f"Updated {len(projects)} project cards")


if __name__ == "__main__":
    main()
