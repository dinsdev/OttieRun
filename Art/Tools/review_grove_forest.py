"""Assemble and check the 2C asset sheet, sample lanes and five trail views."""

import argparse
import json
import sys
from pathlib import Path

import blf
import imbuf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check
from grove import LANES, SPEED, STOPS
from grove_forest import ASSETS, REVIEW, WORK
from review_grove import TITLES, dimensions, rgb, sheet, write
from review_grove_ground import luma, phone, rms

OUT = WORK / "review"
COLUMNS, TILE, GAP, NOTE, TOP = 6, 480, 24, 118, 130
GOLD, WHITE, DIM = (1, 0.76, 0.40), (0.98, 0.96, 0.92), (0.62, 0.76, 0.78)
SAMPLES = ("Glade", "Cathedral")


def view(stop, lane):
    return stop if lane == "Center" else f"{stop}-{lane}"


def cell(i):
    row, column = divmod(i, COLUMNS)
    return GAP + column * (TILE + GAP), TOP + row * (TILE + NOTE + GAP)


def slug(name):
    return name.replace(" | ", "-").replace(" ", "-")


def catalog():
    """Each plant has its own scale. The gold bar is always the stated length."""
    notes = json.loads((WORK / "assets/assets.json").read_text())
    check(set(notes) == set(ASSETS), "Render every asset first")
    rows = -(-len(ASSETS) // COLUMNS)
    width = GAP + COLUMNS * (TILE + GAP)
    height = TOP + rows * (TILE + NOTE + GAP)
    pixels = np.full((height, width, 3), (12, 32, 42), np.uint8)
    labels = [
        ("Forest asset library", 50, GAP, 82, WHITE, 0),
        (
            "Width × depth × height above ground     /     Gold cross marks the origin",
            28,
            width - GAP,
            82,
            GOLD,
            1,
        ),
    ]
    for i, name in enumerate(ASSETS):
        x, y = cell(i)
        note = notes[name]
        pixels[y : y + TILE, x : x + TILE] = rgb(
            WORK / f"assets/{slug(name)}.png", (TILE, TILE)
        )
        ox, oy = (round(v * TILE) for v in note["origin"])
        check(0 < ox < TILE and 0 < oy < TILE, f"Origin of {name} out of view")
        gold = (255, 194, 102)
        pixels[y + oy - 1 : y + oy + 2, x + max(ox - 13, 0) : x + ox + 14] = gold
        pixels[y + max(oy - 13, 0) : y + oy + 14, x + ox - 1 : x + ox + 2] = gold
        # A round length that stays between a tenth and a third of the tile.
        bar = next(b for b in (5, 2, 1, 0.5, 0.2, 0.1) if b / note["scale"] < 0.34)
        long = round(bar / note["scale"] * TILE)
        pixels[y + TILE - 22 : y + TILE - 17, x + 16 : x + 16 + long] = gold
        text = f"{bar:g} m"
        labels.append((text, 21, x + 16, y + TILE - 30, GOLD, 0))
        size = " × ".join(f"{v:.2f}" for v in note["size"]) + " m"
        labels.append((name.replace(" | ", ", "), 29, x, y + TILE + 36, WHITE, 0))
        labels.append((size, 23, x, y + TILE + 70, GOLD, 0))
        labels.append(
            (f"{note['triangles']:,} triangles", 21, x, y + TILE + 100, DIM, 0)
        )
    image = imbuf.new((width, height))
    with image.with_buffer(write=True) as data:
        np.asarray(data)[:, :, :3] = pixels[::-1]
        np.asarray(data)[:, :, 3] = 255
    with blf.bind_imbuf(0, image):
        for text, size, x, y, color, right in labels:
            blf.size(0, size)
            wide = blf.dimensions(0, text)[0]
            left = round(x - wide * right)
            check(0 <= left <= width - wide, f"Caption too wide: {text}")
            blf.color(0, *color, 1)
            blf.position(0, left, height - y, 0)
            blf.draw_buffer(0, text)
    with image.with_buffer() as data:
        write("Assets.png", np.asarray(data)[::-1, :, :3], OUT)


def stills():
    OUT.mkdir(parents=True, exist_ok=True)
    names = [*STOPS, *(view(s, n) for s in SAMPLES for n in LANES if n != "Center")]
    for name in names:
        raw = WORK / f"portraits/{name}.png"
        check(dimensions(raw) == (1080, 1920), raw)
        write(f"{name}.png", rgb(raw), OUT)
    sheet(
        "Forest.png",
        [
            (OUT / f"{n}.png", TITLES[n], f"{d} m    /    {d / SPEED:g} s")
            for n, d in STOPS.items()
        ],
        405,
        OUT,
    )
    for stop in SAMPLES:
        sheet(
            f"{stop}-lanes.png",
            [
                (OUT / f"{view(stop, n)}.png", f"{n} lane", f"{STOPS[stop]} m")
                for n in LANES
            ],
            540,
            OUT,
        )
    catalog()


def panels(folder, file, names, width):
    image = rgb(folder / file)
    margin, height = width // 36, width * 16 // 9
    for i, name in enumerate(names):
        x = margin + i * (margin + width)
        tile = image[margin : margin + height, x : x + width]
        source = rgb(folder / f"{name}.png", (width, height))
        check(rms(tile, source) < 1, f"Wrong panel for {name} in {file}")


def verify(folder):
    panels(folder, "Forest.png", STOPS, 405)
    views = {name: "Center" for name in STOPS}
    for stop in SAMPLES:
        names = {view(stop, lane): lane for lane in LANES}
        panels(folder, f"{stop}-lanes.png", names, 540)
        views |= names
    for name, lane in views.items():
        check(dimensions(folder / f"{name}.png") == (1080, 1920), name)
        diff = phone(luma(rgb(folder / f"{name}.png", (324, 576))), lane)
        check((diff > 0).all(), f"Missing seam in {name}")
        print(f"{name} | 324 px, both seams darker by at least {diff.min():.2f}/255")
    image = rgb(folder / "Assets.png")
    for i, name in enumerate(ASSETS):
        x, y = cell(i)
        tile = image[y : y + TILE, x : x + TILE].astype(np.float32)
        check(tile.shape == (TILE, TILE, 3), f"No tile for {name}")
        # The plant must stand out from the plain backdrop and stay inside its tile.
        plain = np.median(tile[:12], axis=(0, 1))
        busy = (abs(tile - plain).max(axis=2) > 45).mean()
        check(busy > 0.05, f"{name} is missing from the sheet")
    print(f"Sheet shows all {len(ASSETS)} assets")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["stills", "check"])
    mode = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ).mode
    if mode == "stills":
        stills()
    verify(OUT if mode == "stills" else REVIEW)


if __name__ == "__main__":
    main()
