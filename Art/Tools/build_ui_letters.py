"""Carve the letters that go on the wooden signs, and pack them into one picture.

uv run --no-project --python 3.12 --with-requirements Art/Tools/ui-requirements.txt Art/Tools/build_ui_letters.py

Then run OttieRun.RunSceneBuilder.Build in Unity, which reads where each letter is. Reads Lilita One from
Game/Assets/UI and writes letters.png and letters.json to Game/Assets/UI/Art.

Every letter is a groove cut into a board, lit by a sun at the upper left. The upper
and left walls drop a shadow into the cut. The lower and right walls catch the light,
and so does the thin rim of wood just outside them. Darker wood grain runs along the
floor. The part outside the letter is see-through, so one picture sits on any wood.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import repeat
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / "Game/Assets/UI/LilitaOne-Regular.ttf"
OUT = ROOT / "Game/Assets/UI/Art"

# Atlas pixels in a point, enough for a Pro Max.
PIXELS = 3.3
WIDTH = 2048
# Empty pixels between two pictures, so a scaled one never picks up its neighbour.
GAP = 6
# Letters are carved about this many pixels tall, then reduced.
CARVE = 900
# Every digit takes this much of the size, so the number stays still as it counts.
DIGIT = 0.55
# Digits are drawn a touch wider or narrower toward this, so the gaps look even.
DIGIT_INK, DIGIT_GIVE = 0.505, 0.1
# The number and its m sit closer than two words do. The first is the font's own.
WORD_SPACE, NUMBER_SPACE = 0.188, 0.09
# Cuts look thinner than print, because the bright rim eats into them.
BOLDER = 0.006
# Toward the sun, across the board. Y points down.
SUN = np.array([-0.50, -0.87])

DIGITS = "0123456789m"


@dataclass
class Style:
    """One size of carving. Lengths are in points at that size."""

    name: str
    size: float
    letters: str
    rim: float  # the bright line of wood below and right of the cut
    wall: float  # how wide the sloping wall looks from above
    shadow: float  # how far the shadow reaches across the floor
    grain: float  # how strongly the grain shows
    space: float = WORD_SPACE
    honey: bool = False


STYLES = [
    Style("result", 92, DIGITS, 0.8, 1.3, 6.2, 0.6, NUMBER_SPACE),
    Style("honey", 92, DIGITS, 0.8, 1.0, 2.6, 0.4, NUMBER_SPACE, honey=True),
    Style("title", 75, "Paused", 0.75, 1.15, 5.2, 0.6),
    Style("run", 43, DIGITS, 0.6, 0.85, 3.1, 0.5, NUMBER_SPACE),
    Style("line", 40, "".join(sorted(set("TagLunagotyouNewbestB!" + DIGITS))), 0.58, 0.8, 2.7, 0.5),
    Style("small", 22, "Best" + DIGITS, 0.52, 0.55, 1.5, 0.3),
    # New sizes go last. The grain of a letter follows from its place in this list.
    Style("settings", 56, "".join(dict.fromkeys("Settings")), 0.66, 0.95, 3.8, 0.55),
    Style("row", 32, "".join(sorted(set("MusicSoundsVibration"))), 0.55, 0.68, 2.1, 0.4),
]

# Read from the approved signs.
FLOOR = np.array([90, 35, 1.0])
FLOOR_LIGHT = np.array([128, 56, 10.0])
FLOOR_DARK = np.array([58, 19, 0.0])
SHADE = np.array([30, 9, 0.0])
LIT_WALL = np.array([172, 92, 28.0])
LIP = np.array([166, 88, 16.0])
RIM = np.array([255, 241, 202.0])
HONEY = np.array([253, 178, 14.0])
HONEY_TOP = np.array([255, 208, 30.0])
HONEY_DEEP = np.array([230, 122, 2.0])
HONEY_SHINE = np.array([255, 248, 200.0])


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, amount):
    return a + (b - a) * amount[..., None]


def distance(mask):
    """Pixels to the edge, positive inside."""
    return ndimage.distance_transform_edt(mask) - ndimage.distance_transform_edt(~mask)


def rounded(mask, radius):
    """Blunt the corners the way a round chisel leaves them."""
    outer = distance(distance(mask) > radius) > -radius
    return distance(outer) > 0


def one_foot(draw, origin, scale):
    """The 1 on the approved signs stands on a short foot, which also fills its space."""
    x, base = origin
    draw.rectangle([x + 88 * scale, base - 128 * scale, x + 446 * scale, base], fill=255)


def outline(style, letter, scale, pad):
    """The letter as a mask, with the baseline and pen position in pixels."""
    em = style.size * PIXELS * scale
    font = ImageFont.truetype(str(FONT), em, layout_engine=ImageFont.Layout.BASIC)
    width = int(font.getlength(letter)) + 2 * pad
    base = int(em * 0.76) + pad
    picture = Image.new("L", (width, int(em * 1.02) + 2 * pad), 0)
    draw = ImageDraw.Draw(picture)
    draw.text((pad, base), letter, font=font, fill=255, anchor="ls")
    if letter == "1":
        one_foot(draw, (pad, base), em / 1000)
    if letter.isdigit():
        left, _, right, _ = picture.getbbox()
        give = np.clip(DIGIT_INK * em / (right - left), 1 - DIGIT_GIVE, 1 + DIGIT_GIVE)
        picture = picture.resize((round(width * give), picture.height), Image.BICUBIC)
    return np.asarray(picture) > 127, pad, base


def wood_grain(shape, unit, seed):
    """Fibres along the board, from -1 to 1. Unit is pixels in a point."""
    rng = np.random.default_rng(seed)
    height, width = shape
    total = np.zeros(shape)
    for along, across, weight in ((26, 0.42, 0.9), (14, 0.9, 0.8), (40, 2.6, 0.7), (9, 6, 0.35)):
        # Drawn small and stretched, because the fibres are long.
        step_x, step_y = max(1, along * unit / 6), max(1, across * unit / 3)
        small = rng.normal(size=(int(height / step_y) + 8, int(width / step_x) + 8))
        small = ndimage.gaussian_filter(small, 1.1)
        y, x = np.mgrid[0:height, 0:width].astype(np.float32)
        # A slow bend, so the fibres are not ruled lines.
        bend = 1.1 * unit * np.sin(x / (17 * unit) + seed) + 0.5 * unit * np.sin(x / (6.3 * unit) + 2 * seed)
        layer = ndimage.map_coordinates(small, [(y + bend) / step_y + 3, x / step_x + 3], order=1, mode="reflect")
        total += weight * layer / layer.std()
    return np.clip(total / 2.6, -1, 1)


def toward_sun(depth, unit):
    """How squarely the wall under each pixel faces the sun, -1 to 1."""
    soft = ndimage.gaussian_filter(depth, 0.35 * unit)
    down, across = np.gradient(soft)
    length = np.hypot(down, across) + 1e-6
    return (across * SUN[0] + down * SUN[1]) / length


def cast_shadow(mask, reach):
    """The shadow the upper left wall drops on the floor. 1 is darkest."""
    solid = 1 - mask.astype(np.float32)
    total = np.zeros(mask.shape)
    for part, weight in ((0.18, 0.36), (0.42, 0.30), (0.72, 0.22), (1.0, 0.12)):
        slide = -SUN * reach * part
        moved = ndimage.shift(solid, (slide[1], slide[0]), order=1, mode="nearest")
        total += weight * ndimage.gaussian_filter(moved, reach * part * 0.42)
    # Every wall keeps some light out, even on the sunny side.
    corner = ndimage.gaussian_filter(solid, reach * 0.35)
    return np.clip(total + 0.30 * corner, 0, 1)


def carve(style, mask, unit, seed):
    """Colour and cover for a cut, before it is reduced."""
    depth = distance(mask)
    facing = toward_sun(depth, unit)
    grain = wood_grain(mask.shape, unit, seed) * style.grain
    floor = mix(mix(np.broadcast_to(FLOOR, (*mask.shape, 3)), FLOOR_LIGHT, np.clip(grain, 0, 1) * 0.8),
                FLOOR_DARK, np.clip(-grain, 0, 1) * 0.8)

    shadow = cast_shadow(mask, style.shadow * unit)
    cut = mix(floor, SHADE, np.clip(shadow * 1.35, 0, 0.97))
    wall = style.wall * unit
    slope = 1 - smooth(0.25 * wall, 1.15 * wall, depth)
    cut = mix(cut, SHADE * 0.7, slope * smooth(0.0, 0.6, -facing) * 0.85)
    cut = mix(cut, LIT_WALL, slope * smooth(-0.05, 0.75, facing) * 0.8)

    # The rounded lip outside: bright where it faces the sun, scorched where it turns away.
    out = -depth
    rim = style.rim * unit
    bright = 0.95 * smooth(-0.05, 0.65, facing) * (1 - smooth(0.5 * rim, 1.5 * rim, out))
    dark = smooth(0.0, 0.7, -facing)
    lip = dark * (0.92 * (1 - smooth(0.9 * rim, 1.9 * rim, out)) + 0.07 * (1 - smooth(0, 4 * rim, out)))
    cover = np.where(mask, 1, np.maximum(bright, lip))
    outside = mix(np.broadcast_to(LIP, cut.shape), RIM, bright / (bright + lip + 1e-6))
    return np.where(mask[..., None], cut, outside), cover


def pour_honey(colour, mask, unit):
    """Fill the cut to the brim, with a soft shine along the top."""
    depth = distance(mask)
    round_off = 6.8 * unit
    t = np.clip(depth / round_off, 0, 1)
    height = ndimage.gaussian_filter(np.sqrt(1 - (1 - t) ** 2) * round_off * 0.8, 0.9 * unit)
    down, across = np.gradient(height)
    up = 1 / np.sqrt(down**2 + across**2 + 1)
    light = np.array([SUN[0] * 0.62, SUN[1] * 0.62, 0.785])
    lit = (-across * light[0] - down * light[1] + light[2]) * up
    rows = np.nonzero(mask.any(1))[0]
    fall = np.clip((np.arange(len(mask)) - rows[0]) / (rows[-1] - rows[0]), 0, 1)[:, None] * np.ones(mask.shape)
    honey = mix(np.broadcast_to(HONEY_TOP, (*mask.shape, 3)), HONEY, smooth(0, 0.55, fall))
    honey = mix(honey, HONEY_DEEP, np.clip(smooth(0.86, 0.22, lit) * 0.95 + 0.18 * smooth(0.6, 1, fall), 0, 1))
    # The sky is wider than the sun, so the shine follows every upper edge.
    gleam = np.maximum(across * 0.20 + down * 0.60, across * 0.45 + down * 0.45) * up + 0.775 * up
    shine = smooth(0.925, 0.99, gleam) * smooth(0.4 * unit, 1.2 * unit, depth) * (1 - 0.35 * fall)
    honey = mix(honey, HONEY_SHINE, ndimage.gaussian_filter(shine, 0.35 * unit))
    cover = smooth(-0.12 * unit, 0.12 * unit, depth)
    return mix(colour, honey, cover)


def reduce(colour, cover, scale):
    """Average down to atlas pixels, keeping hidden pixels the colour of the nearest edge."""
    height, width = (n // scale for n in cover.shape)
    weight = cover.reshape(height, scale, width, scale)
    total = weight.mean((1, 3))
    paint = (colour * cover[..., None]).reshape(height, scale, width, scale, 3).mean((1, 3))
    seen = total > 4 / 255
    paint = np.where(seen[..., None], paint / np.maximum(total, 1e-6)[..., None], 0)
    near = ndimage.distance_transform_edt(~seen, return_distances=False, return_indices=True)
    paint = paint[near[0], near[1]]
    return np.dstack([paint, np.where(seen, total * 255, 0)]).round().clip(0, 255).astype(np.uint8)


def make_letter(style, letter, metrics, seed):
    scale = max(4, round(CARVE / (style.size * PIXELS)))
    unit = PIXELS * scale
    pad = int(6 * PIXELS) * scale
    mask, pen, base = outline(style, letter, scale, pad)
    em = style.size * unit
    mask = distance(rounded(mask, (0.056 if style.honey else 0.045) * em)) > -BOLDER * em
    if style.honey:
        cut = distance(mask) > -0.014 * em
        colour, cover = carve(style, cut, unit, seed)
        colour = pour_honey(colour, distance(mask) > 0.018 * em, unit)
        solid = cut
    else:
        colour, cover = carve(style, mask, unit, seed)
        solid = mask
    # Crop on whole atlas pixels.
    shape = [n // scale * scale for n in cover.shape]
    picture = reduce(colour[: shape[0], : shape[1]], cover[: shape[0], : shape[1]], scale)
    rows, columns = (np.nonzero((picture[..., 3] > 0).any(axis))[0] for axis in (1, 0))
    top, bottom, left, right = rows[0] - 1, rows[-1] + 2, columns[0] - 1, columns[-1] + 2
    picture = picture[top:bottom, left:right]

    advance = metrics["advance"][letter] * style.size
    start = (left * scale - pen) / unit
    if letter.isdigit():
        ink = np.nonzero(solid.any(0))[0]
        middle = ((ink[0] + ink[-1] + 1) / 2 - pen) / unit
        advance = DIGIT * style.size
        start += advance / 2 - middle
    return picture, {
        "letter": letter,
        "w": picture.shape[1],
        "h": picture.shape[0],
        "left": round(float(start), 3),
        "top": round((base - top * scale) / unit, 3),
        "advance": round(advance, 3),
    }


def font_metrics():
    """Widths and kerning from the font, as parts of the size."""
    font = TTFont(FONT)
    em, names = font["head"].unitsPerEm, font.getBestCmap()
    letters = sorted({letter for style in STYLES for letter in style.letters})
    named = {names[ord(letter)]: letter for letter in letters}
    kerns = {}
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for table in lookup.SubTable:
            for first, pairs in zip(table.Coverage.glyphs, table.PairSet):
                for pair in pairs.PairValueRecord:
                    if first in named and pair.SecondGlyph in named and pair.Value1:
                        kerns[named[first] + named[pair.SecondGlyph]] = pair.Value1.XAdvance / em
    return {
        "advance": {letter: font["hmtx"][names[ord(letter)]][0] / em for letter in letters},
        "kerns": kerns,
        "cap": font["glyf"][names[ord("H")]].yMax / em,
    }


def pack(pictures):
    """Rows of pictures, tallest first. Returns the sheet and where each one went."""
    order = sorted(range(len(pictures)), key=lambda i: -pictures[i].shape[0])
    x, y, row, places = GAP, GAP, 0, {}
    for i in order:
        height, width = pictures[i].shape[:2]
        if x + width + GAP > WIDTH:
            x, y, row = GAP, y + row + GAP, 0
        places[i] = (x, y)
        x, row = x + width + GAP, max(row, height)
    # Phones compress pictures in square blocks, so keep the height a multiple of 4.
    sheet = np.zeros((-(-(y + row + GAP) // 4) * 4, WIDTH, 4), np.uint8)
    filled = np.zeros(sheet.shape[:2], bool)
    for i, (x, y) in places.items():
        height, width = pictures[i].shape[:2]
        sheet[y : y + height, x : x + width] = pictures[i]
        filled[y : y + height, x : x + width] = True
    near = ndimage.distance_transform_edt(~filled, return_distances=False, return_indices=True)
    sheet[..., :3] = sheet[near[0], near[1], :3]
    return sheet, places


def main():
    metrics = font_metrics()
    jobs = [(style, letter) for style in STYLES for letter in dict.fromkeys(style.letters)]
    with ProcessPoolExecutor() as pool:
        made = list(pool.map(make_letter, *zip(*jobs), repeat(metrics), range(1, len(jobs) + 1)))
    pictures, every = [picture for picture, _ in made], [glyph for _, glyph in made]
    styles = []
    for style in STYLES:
        glyphs = [glyph for (owner, _), glyph in zip(jobs, every) if owner is style]
        # Digits all take the same space, so only letters are kerned.
        kerns = [{"pair": pair, "by": round(by * style.size, 3)} for pair, by in sorted(metrics["kerns"].items())
                 if set(pair) <= set(style.letters) and not any(c.isdigit() for c in pair)]
        styles.append({"name": style.name, "size": style.size, "cap": round(metrics["cap"] * style.size, 3),
                       "space": round(style.space * style.size, 3),
                       "digit": round(DIGIT * style.size, 3), "glyphs": glyphs, "kerns": kerns})
    sheet, places = pack(pictures)
    for i, glyph in enumerate(every):
        glyph["x"], glyph["y"] = places[i]
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(sheet).save(OUT / "letters.png", optimize=True)
    data = {"pixels": PIXELS, "width": sheet.shape[1], "height": sheet.shape[0], "styles": styles}
    (OUT / "letters.json").write_text(json.dumps(data, indent=1) + "\n")
    print(f"{len(every)} letters, {sheet.shape[1]} by {sheet.shape[0]}")


if __name__ == "__main__":
    main()
