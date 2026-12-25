"""Draw the profile's pixel headings, name and buttons.

Run by hand after a change: python scripts/update_profile.py
"""

import json
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GLYPHS = json.loads((ROOT / "assets/pixel-glyphs.json").read_text(encoding="utf-8"))
# Headings sit on the page itself, so this blue reads on white and on dark.
BLUE = "#5b8fe0"
# Cards are little pastel windows with navy text.
TEXT = "#1b3163"
MUTED = "#50618a"
LAVENDER = "#9485dc"
PAPER = "#eef4fe"
EDGE = "#24407a"
TITLES = ["#a9cdf7", "#d2c9f8", "#f9d0dd"]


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


def svg(width, height, title, description, content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            'role="img" aria-labelledby="title desc">'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>'
            + content + "</svg>\n")


def static_assets():
    assets = {}
    for name, label in [("toolkit", "Toolkit"), ("projects", "Projects"), ("activity", "A little play")]:
        assets[f"heading-{name}.svg"] = svg(890, 44, label, label, pixel_text(label, 0, 30, 21, BLUE))
    identity = pixel_text("IMANE WAKRIM", 445, 63, 52, BLUE, anchor="middle")
    identity += pixel_text("AI & SOFTWARE ENGINEER", 445, 104, 14, LAVENDER, anchor="middle")
    assets["identity.svg"] = svg(890, 124, "Imane Wakrim", "Imane Wakrim, AI and software engineer.", identity)
    assets["footer.svg"] = svg(890, 40, "Thanks for visiting", "Thanks for stopping by.",
        pixel_text("Thanks for stopping by >_", 445, 27, 13, LAVENDER, anchor="middle"))
    for name, label, color in [("linkedin", "LINKEDIN", TITLES[0]), ("instagram", "INSTAGRAM", TITLES[2]), ("email", "EMAIL", TITLES[1])]:
        if name == "linkedin":
            icon = '<rect x="16" y="13" width="20" height="20" rx="1" fill="#3565b5"/><text x="18" y="29" fill="white" font-family="Arial,sans-serif" font-size="18" font-weight="bold">in</text>'
        elif name == "email":
            icon = '<path d="M16 15h20v16H16zM16 16l10 9 10-9" fill="none" stroke="#24407a" stroke-width="2"/>'
        else:
            icon = '<g fill="none" stroke="#24407a" stroke-width="2"><rect x="17" y="14" width="18" height="18" rx="5"/><circle cx="26" cy="23" r="4"/></g><circle cx="31" cy="18" r="1.2" fill="#24407a"/>'
        content = f'<rect x=".5" y=".5" width="149" height="45" fill="{color}" stroke="{EDGE}"/>' + icon
        content += pixel_text(label, 45, 29, 13)
        assets[f"social-{name}.svg"] = svg(150, 46, label, "Email Imane" if name == "email" else f"Imane on {label}", content)
    return assets


def main():
    assets = static_assets()
    for name, content in assets.items():
        ET.fromstring(content)
        (ROOT / "assets" / name).write_text(content, encoding="utf-8", newline="\n")
    print(f"Drew {len(assets)} pixel SVGs")


if __name__ == "__main__":
    main()
