"""Generate GitHub-safe pixel SVGs; analytics come from public GitHub Readme Stats."""

import json
import math
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GLYPHS = json.loads((ROOT / "assets/pixel-glyphs.json").read_text(encoding="utf-8"))
BLUE = "#70b7ff"
TEXT = "#d3e7ff"
MUTED = "#9eb9da"
COLORS = [BLUE, "#a4cfff", "#4e90d0", TEXT, "#38679b", "#8ca5c0"]
STAT_LABELS = {
    "stars": "Stars",
    "commits": "Commits / last year",
    "prs": "Pull requests",
    "issues": "Issues",
    "contribs": "Repos contributed / last year",
}


def pixel_text(text, x, y, size=14, color=TEXT, anchor="start"):
    scale = size / GLYPHS["unitsPerEm"]
    glyphs = [GLYPHS["glyphs"][char] for char in text]
    width = sum(glyph["advance"] for glyph in glyphs) * scale
    if anchor == "end":
        x -= width
    elif anchor == "middle":
        x -= width / 2
    paths = []
    cursor = 0
    for glyph in glyphs:
        if glyph["path"]:
            paths.append(f'<path transform="translate({cursor} 0)" d="{glyph["path"]}"/>')
        cursor += glyph["advance"]
    return (f'<g fill="{color}" transform="translate({x:g} {y:g}) scale({scale:g} {-scale:g})">'
            + "".join(paths) + "</g>")


def svg(width, height, title, description, content, card=False):
    background = (f'<rect x="0.5" y="0.5" width="{width-1}" height="{height-1}" '
                  'fill="#101f35" stroke="#497fb5"/>') if card else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            'role="img" aria-labelledby="title desc">'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>'
            + background + content + "</svg>\n")


def parse_sources(stats_xml, languages_xml):
    stats_root = ET.fromstring(stats_xml)
    language_root = ET.fromstring(languages_xml)
    stats = {}
    languages = []
    for node in stats_root.iter():
        key = node.get("data-testid")
        if key in STAT_LABELS:
            value = "".join(node.itertext()).strip()
            if not re.fullmatch(r"\d+(?:\.\d+)?[kKmMbB]?", value):
                raise ValueError(f"Invalid statistic: {key}")
            stats[key] = value
    if stats.keys() != STAT_LABELS.keys():
        raise ValueError("Stats source is incomplete; keeping existing cards")
    for node in language_root.iter():
        if node.get("data-testid") == "lang-name":
            match = re.fullmatch(r"(.+?)\s+(\d+(?:\.\d+)?)%", "".join(node.itertext()).strip())
            if not match:
                raise ValueError("Invalid language source")
            percent = float(match[2])
            if not math.isfinite(percent) or not 0 <= percent <= 100:
                raise ValueError("Language percentage out of range")
            languages.append((match[1], percent))
    if not 1 <= len(languages) <= 6 or not 99 <= sum(p for _, p in languages) <= 101:
        raise ValueError("Language source is incomplete; keeping existing cards")
    return stats, languages


def analytics_assets(stats, languages, updated):
    description = f"Public-profile snapshot updated {updated}. Source: GitHub Readme Stats; upstream and GitHub image caching may delay updates."
    content = pixel_text("GitHub Stats", 20, 37, 19, BLUE)
    for index, (key, label) in enumerate(STAT_LABELS.items()):
        y = 86 + index * 44
        content += pixel_text(label, 20, y, 12, MUTED)
        content += pixel_text(stats[key], 420, y, 15, anchor="end")
    content += pixel_text("Updated " + updated[:10] + " UTC", 20, 321, 10, MUTED)
    stats_svg = svg(440, 342, "GitHub Stats", description + " " + "; ".join(
        f"{STAT_LABELS[key]}: {stats[key]}" for key in STAT_LABELS), content, card=True)
    content = pixel_text("Top Languages", 20, 37, 19, BLUE)
    for index, (name, percent) in enumerate(languages):
        y = 76 + index * 35
        content += pixel_text(name, 20, y, 12)
        content += pixel_text(f"{percent:.2f}%", 420, y, 12, anchor="end")
        content += f'<rect x="20" y="{y+9}" width="400" height="5" fill="#17283f"/>'
        content += f'<rect x="20" y="{y+9}" width="{4*percent:g}" height="5" fill="{COLORS[index]}"/>'
    content += pixel_text("Repository code share, not proficiency.", 20, 306, 10, MUTED)
    content += pixel_text("Updated " + updated[:10] + " UTC", 20, 325, 10, MUTED)
    languages_svg = svg(440, 342, "Top Languages", description + " Repository code share, not proficiency. " +
                        "; ".join(f"{name}: {percent:.2f}%" for name, percent in languages), content, card=True)
    return {"github-stats.svg": stats_svg, "top-languages.svg": languages_svg}


def static_assets():
    assets = {}
    for name, label in [("toolkit", "01 / TOOLKIT"), ("projects", "02 / PROJECTS"), ("stats", "03 / GITHUB STATS")]:
        assets[f"heading-{name}.svg"] = svg(890, 44, label, label, pixel_text(label, 0, 30, 21, BLUE))
    intro = pixel_text("I build AI tools, web apps, and mobile experiences.", 445, 27, 19, anchor="middle")
    intro += pixel_text("Currently exploring local LLMs & AI agents", 445, 62, 15, BLUE, anchor="middle")
    assets["intro.svg"] = svg(890, 85, "About Imane", "I build AI tools, web apps, and mobile experiences. Currently exploring local LLMs & AI agents.", intro)
    projects = [
        ("sina", "SINA", "Object detection with spoken guidance.", "VISION / MOBILE"),
        ("simple-shell", "simple_shell", "A command-line shell built in C.", "C / SYSTEMS"),
    ]
    for name, title, summary, tag in projects:
        content = '<path d="M0 .5H890M0 89.5H890" stroke="#304963"/>'
        content += pixel_text(">", 8, 50, 20, BLUE)
        content += pixel_text(title, 52, 36, 19)
        content += pixel_text(summary, 52, 63, 14)
        content += pixel_text(tag, 882, 48, 11, BLUE, anchor="end")
        assets[f"project-{name}.svg"] = svg(890, 90, title, f"{summary} {tag}.", content)
    assets["footer.svg"] = svg(890, 40, "Connect", "Open to useful ideas and collaborations.",
        pixel_text("Open to useful ideas and collaborations.", 445, 27, 13, MUTED, anchor="middle"))
    for name, label in [("linkedin", "LINKEDIN"), ("instagram", "INSTAGRAM")]:
        if name == "linkedin":
            icon = '<rect x="16" y="13" width="20" height="20" rx="1" fill="#0a86bd"/><text x="18" y="29" fill="white" font-family="Arial,sans-serif" font-size="18" font-weight="bold">in</text>'
        else:
            icon = '<g fill="none" stroke="#70b7ff" stroke-width="2"><rect x="17" y="14" width="18" height="18" rx="5"/><circle cx="26" cy="23" r="4"/></g><circle cx="31" cy="18" r="1.2" fill="#70b7ff"/>'
        content = '<rect x=".5" y=".5" width="149" height="45" fill="#172d49" stroke="#497fb5"/>' + icon
        content += pixel_text(label, 45, 29, 13)
        assets[f"social-{name}.svg"] = svg(150, 46, label, f"Imane on {label}", content)
    return assets


def fetch_source(endpoint):
    request = urllib.request.Request("https://github-readme-stats.vercel.app/" + endpoint,
                                     headers={"User-Agent": "imanewkm-profile-analytics", "Accept": "image/svg+xml"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def main():
    stats, languages = parse_sources(
        fetch_source("api?username=imanewkm&show_icons=true&hide_rank=true&disable_animations=true"),
        fetch_source("api/top-langs/?username=imanewkm&layout=compact&langs_count=6&disable_animations=true"),
    )
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    # Validate and render everything before replacing the last successful snapshots.
    assets = {**static_assets(), **analytics_assets(stats, languages, updated)}
    for name, content in assets.items():
        ET.fromstring(content)
    for name, content in assets.items():
        target = ROOT / "assets" / name
        temporary = target.with_suffix(".tmp")
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, target)
    print(f"Updated {len(assets)} pixel SVGs at {updated}")


if __name__ == "__main__":
    main()
