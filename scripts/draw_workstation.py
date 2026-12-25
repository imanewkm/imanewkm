"""Draw the desk at the top of the profile: a day version and a night version.

Everything is painted on a small grid, then written as SVG with one path per colour.
Run it by hand after changing the drawing: python scripts/draw_workstation.py
"""

import math
import random
from pathlib import Path

try:
    from .update_profile import pixel_text
except ImportError:
    from update_profile import pixel_text

ASSETS = Path(__file__).resolve().parents[1] / "assets"
WIDTH, HEIGHT, PIXEL = 280, 104, 3
DESK = 84  # the row where things stand

DAY = dict(ink="#24407a", body="#dbe8fd", light="#ffffff", shade="#b4cdf5", deep="#8db1e8", bezel="#5b8fe0",
           sky=["#8dbcf3", "#a5cbf7", "#bfd8fb", "#d9e4fd", "#fbe4ef"], cloud=["#d3ddfa", "#edf1ff", "#ffffff"],
           paper="#fdfdff", line="#8db1e8", bar="#f5f8ff", desk="#a9c6f2", desk_light="#cfe0fb", desk_dark="#7fa5e3", spark="#8db1e8")
NIGHT = dict(ink="#4a6fc0", body="#c3d5f7", light="#eaf1ff", shade="#95b2e6", deep="#6f93d6", bezel="#4a78cc",
             sky=["#0a1233", "#121f4e", "#1b2d66", "#2f4690", "#5a66b4"], cloud=["#263a75", "#33498a", "#465fa6"],
             paper="#1f3160", line="#6f93d6", bar="#182750", desk="#5d82c9", desk_light="#86a7e3", desk_dark="#4062a8", spark="#a9cdf7")

CAT = [
    "....kk......kk....", "....kbk....kbk....", "....kpbkkkkbpk....", "....kbbbbbbbbk....", "...kbbbbbbbbbbk...",
    "...kbbbbbbbbbbk...", "...kbbbbwwbbbbk...", "...kbbwwnnwwbbk...", "....kbwwwwwwbk....", "....ksqsqsqsqk....",
    "....kqsqsqsqsk....", "....kbbsqsbbbk.kk.", "...kbbbqsqbbbbkbbk", "...kbbbwwwwbbbkkbk", "...kbbbwwwwbbbkkbk",
    "...kbbbwwwwbbbkbbk", "...kbbkwwwwkbbbbk.", "...kwwkwwwwkwwkk..", "....kkkkkkkkkkk...",
]
COAT = dict(b="#93aedd", w="#f8faff", p="#f8c9d8", s="#d6ccfa", q="#ab9cec", n="#e58fab")


class Layer(dict):
    """Coloured cells, addressed by column and row."""

    def rect(self, x, y, w, h, color):
        for j in range(h):
            for i in range(w):
                self[x + i, y + j] = color

    def box(self, x, y, w, h, fill, ink):
        """A filled box with a one-cell outline and cut corners."""
        self.rect(x + 1, y, w - 2, h, ink)
        self.rect(x, y + 1, w, h - 2, ink)
        self.rect(x + 1, y + 1, w - 2, h - 2, fill)

    def disc(self, cx, cy, r, paint):
        for y in range(math.floor(cy - r), math.ceil(cy + r) + 1):
            for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
                if math.hypot(x - cx, y - cy) <= r:
                    color = paint(x - cx, y - cy)
                    if color:
                        self[x, y] = color

    def svg(self, attributes=""):
        runs = {}
        for y in range(HEIGHT):
            x = 0
            while x < WIDTH:
                color, start = self.get((x, y)), x
                while x < WIDTH and self.get((x, y)) == color:
                    x += 1
                if color:
                    runs.setdefault(color, []).append(
                        f"M{start*PIXEL} {y*PIXEL}h{(x-start)*PIXEL}v{PIXEL}h-{(x-start)*PIXEL}z")
        return f"<g{attributes}>" + "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in runs.items()) + "</g>"


def cloud(layer, puffs, base, tones, clip):
    for cx, cy, r in puffs:
        def paint(dx, dy):
            x, y = round(cx + dx), round(cy + dy)
            if y > base or not (clip[0] <= x < clip[2] and clip[1] <= y < clip[3]):
                return None
            glow = -dy / r - dx / r * 0.4
            return tones[2 if glow > 0.25 else 1 if glow > -0.5 else 0]
        layer.disc(cx, cy, r, paint)


def screen(back, glow, balloon, c, night):
    left, top, right, bottom = 99, 10, 181, 60
    for y in range(top, bottom):
        for x in range(left, right):
            at = (y - top) / (bottom - top) * 4.6 + ((x + y) % 2) * 0.35
            back[x, y] = c["sky"][min(4, int(at))]
    clip = (left, top, right, bottom - 5)
    if night:
        pick = random.Random(8)
        for i in range(120):
            target = glow if i % 3 == 0 else back
            x, y = pick.randrange(left + 1, right - 1), pick.randrange(top + 1, bottom - 16)
            color = pick.choice(["#ffffff", "#cfe0ff", "#f9d6e4"])
            # Keep stars off the shortcuts, the window, the moon and the balloon.
            if not (x < 108 or 110 <= x <= 153 and y >= 14 or x >= 158):
                target[x, y] = color
        back.disc(172, 17, 4.4, lambda dx, dy: "#fdfaf0" if math.hypot(dx - 2.2, dy + 1.2) > 3.9 else "#33498a")
    else:
        cloud(back, [(168, 17, 3), (172, 15.5, 3.4), (176, 17.5, 2.6)], 18, c["cloud"], clip)
    cloud(back, [(103, 53, 6), (111, 50, 6.5), (119, 54, 5.5), (127, 56, 5)], 60, c["cloud"], clip)
    cloud(back, [(150, 56, 5), (158, 53, 6), (167, 50.5, 6.5), (176, 53, 6.5)], 60, c["cloud"], clip)
    # Shortcuts, as on the portfolio
    for row, color in enumerate(["#5b8fe0", "#fffdfa", "#b5e6d3", "#f8c9d8", "#c9bff5"]):
        back.rect(101, 12 + row * 7, 6, 6, "#24407a" if not night else "#0a1233")
        back.rect(102, 13 + row * 7, 4, 4, color)
        back.rect(102, 13 + row * 7, 4, 1, "#ffffff")
    # A window with code and a small neural network
    ink = "#24407a" if not night else "#0a1233"
    back.rect(111, 15, 42, 32, ink)
    back.rect(112, 16, 40, 4, "#d2c9f8")
    back.rect(114, 17, 2, 2, "#7a6cc4")
    for i in range(3):
        back.rect(142 + i * 3, 17, 2, 2, ["#f9d0dd", "#bfe9d9", "#8fbcf5"][i])
    back.rect(112, 21, 40, 25, c["paper"])
    for row, (indent, parts) in enumerate([(0, [(5, "#ab9cec"), (7, "#8db1e8")]), (2, [(4, "#e895af"), (6, "#8db1e8")]),
                                           (2, [(8, "#6cc3a2")]), (4, [(3, "#8db1e8"), (4, "#ab9cec")]), (0, [(6, "#e895af")])]):
        x = 114 + indent
        for size, color in parts:
            back.rect(x, 24 + row * 4, size, 2, color)
            x += size + 1
    columns = [(132, [29, 38]), (140, [25, 33, 42]), (148, [33])]
    for (ax, a), (bx, b) in zip(columns, columns[1:]):
        for y0 in a:
            for y1 in b:
                for s in range(1, 16):
                    back[round(ax + (bx - ax) * s / 16), round(y0 + (y1 - y0) * s / 16)] = "#b9cdf2" if not night else "#40598f"
    for index, (x, rows) in enumerate(columns):
        for y in rows:
            back.rect(x - 1, y - 1, 3, 3, ["#5b8fe0", "#ab9cec", "#e895af"][index])
    glow.rect(121, 40, 2, 3, c["line"])
    # Taskbar
    back.rect(left, bottom - 5, right - left, 5, c["bar"])
    back.rect(left, bottom - 5, right - left, 1, ink)
    back.rect(left + 1, bottom - 3, 9, 2, "#a9cdf7")
    back.rect(left + 12, bottom - 3, 6, 2, "#d2c9f8")
    back.rect(right - 7, bottom - 3, 5, 2, c["line"])
    # Balloon
    for y in range(15):
        wide = math.sqrt(max(0, 1 - ((y - 6.5) / 6.8) ** 2)) * 6.6 if y < 8 else 6.4 * math.cos((y - 7) / 7.6 * 1.25)
        for x in range(-7, 8):
            if abs(x) <= wide:
                stripe = int((math.asin(max(-1, min(1, x / (wide + 0.4)))) / math.pi + 0.5) * 5)
                balloon[166 + x, 23 + y] = ink if abs(x) > wide - 1 else ["#a9cdf7", "#f9f6ff", "#5b8fe0", "#f9f6ff", "#8db1e8"][min(4, stripe)]
    for y in range(38, 41):
        balloon[164, y] = balloon[168, y] = ink if not night else "#a9bdec"
    balloon.rect(164, 41, 5, 3, "#d9ae84")
    balloon.rect(164, 41, 5, 1, "#f3d9bd")


def computer(back, c):
    ink = c["ink"]
    # Stand
    back.box(126, 72, 28, 4, c["shade"], ink)
    back.rect(127, 73, 26, 1, c["deep"])
    back.box(112, 75, 56, 5, c["body"], ink)
    back.rect(113, 76, 54, 1, c["light"])
    # Case: light from the top left, shade on the right and below
    back.box(91, 2, 98, 71, c["body"], ink)
    back.rect(92, 3, 96, 2, c["light"])
    back.rect(92, 3, 2, 69, c["light"])
    back.rect(186, 4, 2, 68, c["shade"])
    back.rect(93, 70, 95, 2, c["shade"])
    back.rect(97, 8, 86, 54, c["bezel"])
    back.rect(97, 8, 86, 1, c["ink"])
    back.rect(97, 8, 1, 54, c["ink"])
    back.rect(98, 9, 84, 52, "#14234c")
    # Chin: vents, name plate, lights
    for i in range(7):
        back.rect(98 + i * 3, 65, 2, 3, c["deep"])
    back.rect(132, 65, 16, 3, c["light"])
    back.rect(134, 66, 12, 1, c["deep"])
    back.rect(170, 65, 3, 3, "#f9b9cb")
    back.rect(175, 65, 3, 3, "#d2c9f8")


def keyboard(back, c):
    back.box(101, 77, 70, 8, c["shade"], c["ink"])
    back.rect(102, 78, 68, 1, c["light"])
    pastel = {(0, 0): "#f9b9cb", (0, 16): "#d2c9f8", (1, 16): "#a9cdf7", (1, 0): "#bfe9d9"}
    for row in range(2):
        for key in range(17):
            back.rect(103 + key * 4 - row, 80 + row * 2, 3, 1, pastel.get((row, key), "#ffffff" if (key + row) % 5 else c["body"]))
    back.rect(120, 82, 26, 1, "#ffffff")
    back.box(177, 78, 10, 7, "#d2c9f8", c["ink"])
    back.rect(178, 79, 8, 1, "#eae5fd")
    back.rect(181, 79, 1, 3, "#7a6cc4")


def left_side(back, c):
    ink = c["ink"]
    for index, (x, w, color, spine, page) in enumerate([(42, 37, "#a9cdf7", "#5b8fe0", 0), (46, 31, "#f9d0dd", "#e895af", 1), (43, 34, "#d2c9f8", "#8f80dc", 0)]):
        y = DESK - 5 - index * 5
        back.rect(x, y - 1, w, 6, ink)
        back.rect(x + 1, y, w - 2, 4, color)
        back.rect(x + 1, y, 5, 4, spine)
        back.rect(x + 2, y + 1, 1, 2, "#ffffff")
        back.rect(x + 9, y + 1, w - 17, 1, "#ffffff")
        back.rect(x + w - 5, y, 4, 4, "#fffdf6")
        back.rect(x + w - 5, y + 1, 4, 1, "#dcd6ea")
    # Yarn ball with a needle
    for i in range(15):
        back[14 + i, 60 + i * 15 // 24] = back[14 + i, 61 + i * 15 // 24] = "#8f80dc" if i > 2 else "#5b8fe0"
    back.rect(12, 58, 4, 4, "#5b8fe0")

    def wool(dx, dy):
        far = math.hypot(dx, dy)
        if far > 8.2:
            return ink
        line = math.sin((dx * 0.5 + dy) * 1.5) if dx * 0.7 - dy < 1 else math.sin((dx - dy * 0.55) * 1.5)
        return "#7fb0f2" if line > 0.35 else "#a9cdf7" if dx + dy < 4 else "#8fbcf5"
    back.disc(27, DESK - 9, 9.2, wool)
    for i in range(12):
        back[36 + i // 2, DESK - 1 - (1 if 3 < i < 8 else 0)] = "#7fb0f2"


def right_side(back, steam, c):
    ink = c["ink"]
    # Cup
    back.box(206, 72, 9, 9, c["paper"] if c is DAY else "#1a2747", ink)
    back.rect(207, 74, 5, 5, "#00000000")
    for y in range(74, 79):
        for x in range(207, 212):
            back.pop((x, y), None)
    back.box(193, 69, 16, 15, "#bfe9d9", ink)
    back.rect(194, 70, 14, 2, "#8a6a5c")
    back.rect(194, 72, 2, 11, "#e6f8f1")
    back.rect(206, 72, 2, 11, "#93d3bb")
    for x, y in [(199, 76), (202, 76), (198, 77), (199, 77), (200, 77), (201, 77), (202, 77), (203, 77), (199, 78), (200, 78), (201, 78), (202, 78), (200, 79), (201, 79)]:
        back[x, y] = "#f3a9bf"
    for x0 in (198, 203):
        for i in range(8):
            steam[x0 + [0, 0, 1, 1, 0, 0, -1, -1][i], 65 - i] = c["spark"]
    # Rubik's Cube
    colors = ["#f3a9bf", "#a9cdf7", "#fdf0cd", "#bfe9d9", "#ffffff", "#d2c9f8", "#a9cdf7", "#f3a9bf", "#bfe9d9"]
    back.rect(220, 71, 13, 13, ink)
    for i, color in enumerate(colors):
        back.rect(221 + i % 3 * 4, 72 + i // 3 * 4, 3, 3, color)


def cat(back, eyes, c):
    left, top = 240, DESK - 19
    if c is NIGHT:
        for y, row in enumerate(CAT):
            for x, cell in enumerate(row):
                if cell != ".":
                    for dx, dy in [(1, 0), (-1, 0), (0, -1)]:
                        back.setdefault((left + x + dx, top + y + dy), "#dbe6ff")
    for y, row in enumerate(CAT):
        for x, cell in enumerate(row):
            if cell != ".":
                back[left + x, top + y] = COAT.get(cell, "#1b2f5e")
    eyes.rect(left + 6, top + 5, 1, 2, "#1b2f5e")
    eyes.rect(left + 11, top + 5, 1, 2, "#1b2f5e")


def desk(back, c):
    back.rect(6, DESK, 268, 6, c["ink"])
    back.rect(7, DESK + 1, 266, 1, c["desk_light"])
    back.rect(7, DESK + 2, 266, 3, c["desk"])
    for x in range(12, 268, 19):
        back.rect(x, DESK + 3, 7 + x % 5, 1, c["desk_dark"])
    for x in (16, 254):
        back.rect(x, DESK + 6, 10, 14, c["ink"])
        back.rect(x + 1, DESK + 5, 8, 14, c["desk"])
        back.rect(x + 7, DESK + 5, 2, 14, c["desk_dark"])
        back.rect(x + 1, DESK + 5, 8, 1, c["desk_dark"])


def draw(c, name):
    night = c is NIGHT
    back, glow, balloon, steam, eyes, sparks = (Layer() for _ in range(6))
    desk(back, c)
    computer(back, c)
    screen(back, glow, balloon, c, night)
    keyboard(back, c)
    left_side(back, c)
    right_side(back, steam, c)
    cat(back, eyes, c)
    for x, y in [(80, 14), (30, 34), (206, 14), (262, 20)]:
        for dx, dy in [(0, -2), (0, 2), (-2, 0), (2, 0), (0, -1), (0, 1), (-1, 0), (1, 0)]:
            sparks[x + dx, y + dy] = c["spark"]
    # Pixel's speech bubble
    bubble = Layer()
    bubble.box(203, 40, 71, 17, "#fdfdff", c["ink"])
    bubble.rect(247, 56, 5, 1, "#fdfdff")
    for i in range(3):
        bubble.rect(246 + i, 57 + i, 7 - i * 2, 1, c["ink"])
        if i < 2:
            bubble.rect(247 + i, 57 + i, 5 - i * 2, 1, "#fdfdff")
    words = pixel_text("Click the computer!", 716, 150, 15, "#1b3163", anchor="middle")
    style = ("@media(prefers-reduced-motion:no-preference){.glow{animation:glow 1.6s steps(1) infinite}@keyframes glow{50%{opacity:.25}}"
             ".balloon{animation:bob 5s ease-in-out infinite alternate}@keyframes bob{to{transform:translateY(-6px)}}"
             ".steam{animation:rise 3s ease-in-out infinite}@keyframes rise{0%{opacity:0;transform:translateY(5px)}50%{opacity:.9}100%{opacity:0;transform:translateY(-6px)}}"
             ".eyes{animation:shut 4.6s steps(1) infinite}@keyframes shut{96%{opacity:0}}}")
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH*PIXEL} {HEIGHT*PIXEL}" role="img" aria-labelledby="scene-title scene-desc" shape-rendering="crispEdges">'
            f"<style>{style}</style><title id=\"scene-title\">Imane's desk</title>"
            '<desc id="scene-desc">A pastel computer showing a sky with a hot-air balloon and a window of code, with yarn, books, a cup, a Rubik\'s Cube and Pixel the blue cat, who says: click the computer!</desc>'
            + sparks.svg() + back.svg() + glow.svg(' class="glow"') + balloon.svg(' class="balloon"')
            + bubble.svg() + words + steam.svg(' class="steam"') + eyes.svg(' class="eyes"') + "</svg>\n")
    (ASSETS / name).write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    draw(DAY, "workstation.svg")
    draw(NIGHT, "workstation-dark.svg")
