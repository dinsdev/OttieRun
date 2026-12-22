"""Assemble and check the measured 2B ground studies and the original camera pass."""

import argparse
import subprocess
import sys
from math import cos, radians, sin
from pathlib import Path

import blf
import imbuf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check
from grove import LANES, LENGTH, SIGHT, SPEED, STOPS, frame
from grove_ground import REVIEW, STEP, TILES, WORK
from review_grove import TITLES, check_stops, dimensions, rgb, sheet, travel, write
from review_ottie_motion import FFMPEG

OUT = WORK / "review"
TERRAIN = WORK / "terrain"
JOINS = list(TILES)[1:]
# Display the first occurrence of each distinct transition. Check every placement.
DETAILS = sorted({(TILES[s - STEP], TILES[s]): s for s in reversed(JOINS)}.values())
GOLD, WHITE, DIM = (1, 0.76, 0.40), (0.98, 0.96, 0.92), (0.62, 0.76, 0.78)
TICK = (255, 194, 102)
RUN_Y, ROUTE_Y = 184, 1426
# Trial offsets along the full plan, in its 12 pixels per meter.
SLIDES = (-12, -6, -3, 0, 3, 6, 12)


def study(name, pixels, labels, folder=OUT):
    """Use top-left image coordinates for both the panels and the text baselines."""
    h, w, _ = pixels.shape
    image = imbuf.new((w, h))
    with image.with_buffer(write=True) as data:
        np.asarray(data)[:, :, :3] = pixels[::-1]
        np.asarray(data)[:, :, 3] = 255
    with blf.bind_imbuf(0, image):
        for text, size, x, y, color, align in labels:
            blf.size(0, size)
            width = blf.dimensions(0, text)[0]
            left = round(x - width * {"left": 0, "center": 0.5, "right": 1}[align])
            check(
                0 <= left <= w - width and size <= y < h,
                f"Caption outside {name}: {text}",
            )
            blf.color(0, *color, 1)
            blf.position(0, left, h - y, 0)
            blf.draw_buffer(0, text)
    with image.with_buffer() as data:
        write(name, np.asarray(data)[::-1, :, :3], folder)


def plan():
    """Keep the exact 32 and 12 pixels per meter of the two orthographic views."""
    pixels = np.full((2074, 2624, 3), (12, 32, 42), np.uint8)
    labels = [
        ("The 64 m camera run", 51, 64, 80, WHITE, "left"),
        ("Three 2 m lanes     /     Travel to the right", 33, 2560, 80, GOLD, "right"),
        ("All 13 sections", 47, 64, 1310, WHITE, "left"),
        ("208 m of ground     /     16 m per section", 32, 2560, 1310, GOLD, "right"),
    ]
    for name, y, height, start, ppm, stops in [
        ("Run", RUN_Y, 960, -7, 32, range(0, LENGTH + 1, STEP)),
        ("Route", ROUTE_Y, 552, min(TILES), 12, [*TILES, max(TILES) + STEP]),
    ]:
        pixels[y : y + height, 64:-64] = rgb(TERRAIN / f"{name}.png")
        large = name == "Run"
        for s in stops:
            x = 64 + (s - start) * ppm
            end = y + height
            pixels[y - 23 : y, x - 2 : x + 2] = TICK
            pixels[end : end + 19, x - 2 : x + 2] = TICK
            text = f"{s} m".replace("-", "−")
            if large:
                text += f"    /    {s / SPEED:g} s"
            labels.append((text, 31 if large else 26, x, end + 59, GOLD, "center"))
            if s != stops[-1]:
                title = TILES[s] + (f"    /    {STEP} m" if large else "")
                color = WHITE if 0 <= s < LENGTH else DIM
                labels.append(
                    (
                        title,
                        35 if large else 27,
                        x + STEP * ppm // 2,
                        y - 34,
                        color,
                        "center",
                    )
                )
    study("Plan.png", pixels, labels)


def place(i):
    return 64 + (i % 2) * 1216, 174 + (i // 2) * 586


def details(route):
    pixels = np.full((1890, 2496, 3), (12, 32, 42), np.uint8)
    labels = [
        ("Trail joins", 51, 64, 80, WHITE, "left"),
        (
            "9 × 3.75 m per view     /     Travel upward     /     Gold ticks mark the join",
            32,
            2432,
            80,
            GOLD,
            "right",
        ),
    ]
    for s in JOINS:
        tile = rgb(TERRAIN / f"Join-{s:03d}.png")
        check_join(tile, s, route)
        if s not in DETAILS:
            continue
        x, y = place(DETAILS.index(s))
        pixels[y : y + 480, x : x + 1152] = tile
        for edge in (x - 26, x + 1152):
            pixels[y + 237 : y + 243, edge : edge + 26] = TICK
        labels.append(
            (f"{TILES[s - STEP]} to {TILES[s]}", 35, x, y - 23, WHITE, "left")
        )
        labels.append((f"{s} m", 34, x + 1152, y - 23, GOLD, "right"))
    print(f"All {len(JOINS)} rendered joins registered against the full plan.")
    study("Joins.png", pixels, labels)


def exit_view(lane):
    return "Daylight" if lane == "Center" else f"Daylight-{lane}"


def stills():
    run, lanes = [], []
    for name, distance in STOPS.items():
        run.append(
            (
                OUT / f"{name}.png",
                TITLES[name],
                f"{distance} m    /    {distance / SPEED:g} s",
            )
        )
    for lane in LANES:
        lanes.append(
            (OUT / f"{exit_view(lane)}.png", f"{lane} lane", "Daylight    /    58 m")
        )
    for path in dict.fromkeys(path for path, *_ in run + lanes):
        raw = WORK / "portraits" / path.name
        check(dimensions(raw) == (1080, 1920), raw)
        write(path.name, rgb(raw), OUT)
    sheet("Ground.png", run, 405, OUT)
    sheet("Exit-lanes.png", lanes, 540, OUT)
    write("Hills.png", rgb(TERRAIN / "Hills.png"), OUT)
    plan()
    details(rgb(TERRAIN / "Route.png"))


def luma(im):
    return im @ [0.2126, 0.7152, 0.0722]


def rms(a, b):
    return np.sqrt(np.mean((a.astype(np.float32) - b) ** 2))


def blocks(im, size):
    """Area average to compare the same ground at four pixels per meter."""
    h, w, _ = im.shape
    return im.reshape(h // size, size, w // size, size, 3).mean(axis=(1, 3))


def match(a, b):
    """Correlate the pattern alone. Relief shades more softly in a smaller render."""
    a, b = (im - im.mean(axis=(0, 1)) for im in (a, b))
    return float((a * b).sum() / np.sqrt((a**2).sum() * (b**2).sum()))


def seams(im, ppm, label):
    """Compare each core with its flanks along the entire orthographic strip."""
    light = luma(im)
    for x in (-1, 1):
        side = abs(np.arange(im.shape[1]) + 0.5 - im.shape[1] / 2 - x * ppm) / ppm
        # Even at 12 pixels/m, include the two pixels straddling the seam.
        core = light[:, side < max(0.03, 0.51 / ppm)].mean(axis=1)
        soil = light[:, (side > 0.12) & (side < 0.23)].mean(axis=1)
        check((soil > core).all(), f"Broken seam at {label}, X = {x}")


def check_join(tile, distance, route):
    """Test across the exact split and find the same banks in the full plan."""
    check(tile.shape == (480, 1152, 3), f"Detail dimensions at {distance} m")
    seams(tile, 128, f"{distance} m")
    delta = np.abs(np.diff(luma(tile), axis=0)).mean(axis=1)
    check(delta[239] < 1.5 * np.median(delta), f"Line across join at {distance} m")
    # A 9 m by 3 m centered patch avoids half pixels at the lower scale.
    patch = blocks(np.rot90(tile[48:-48], -1), 32)

    def fit(s, slide=0):
        x = (s - min(TILES)) * 12 + slide
        return match(patch, blocks(route[222:330, x - 18 : x + 18], 3))

    # The plan must fit best exactly here. A quarter meter off, or any other
    # pair of sections, has to fit worse.
    here = fit(distance)
    pair = TILES[distance - STEP], TILES[distance]
    others = [fit(distance, d) for d in SLIDES if d]
    others += [fit(s) for s in JOINS if (TILES[s - STEP], TILES[s]) != pair]
    print(f"{distance} m | match {here:.3f}, next best {max(others):.3f}")
    check(
        here > 0.97 and here > max(others),
        f"Wrong join or location at {distance} m",
    )


def check_terrain(folder):
    hills = folder / "Hills.png"
    check(dimensions(hills) == (2304, 1080), hills)
    # Sample broad patches in the oblique view, away from the verge and horizon.
    red, green, blue = rgb(hills, (576, 270)).astype(np.float32).transpose(2, 0, 1)
    check(
        (blue - red)[:15, :500].mean() > 30
        and (green - red)[150:240, :140].mean() > 20
        and (green - red)[110:180, 400:540].mean() > 20
        and (red - green)[240:255, 390:420].mean() > 30,
        "Sky, hillside or trail missing in the landscape view",
    )
    plan_image = rgb(folder / "Plan.png")
    check(plan_image.shape == (2074, 2624, 3), "Plan dimensions")
    run = plan_image[RUN_Y : RUN_Y + 960, 64:-64]
    route = plan_image[ROUTE_Y : ROUTE_Y + 552, 64:-64]
    seams(np.rot90(run), 32, "camera run")
    seams(np.rot90(route), 12, "full plan")
    # The larger view spans distances -7 to 71 and X = -15 to +15 m.
    small = blocks(run, 8)
    fits = {
        d: match(small, blocks(route[96:-96, 108 + d : 1044 + d], 3)) for d in SLIDES
    }
    print(f"Plans | match {fits[0]:.3f}, next best {sorted(fits.values())[-2]:.3f}")
    check(fits[0] > 0.9 and max(fits, key=fits.get) == 0, "Plans disagree")
    images = rgb(folder / "Joins.png")
    check(images.shape == (1890, 2496, 3), "Join sheet dimensions")
    for i, s in enumerate(DETAILS):
        x, y = place(i)
        check_join(images[y : y + 480, x : x + 1152], s, route)
    print(
        f"Both plans and all {len(DETAILS)} distinct joins agree. Two continuous seams."
    )


def phone(light, lane):
    """Project X = ±1 m through the 30 mm lens at each scanline 2 to 12 m ahead."""
    angle = radians(5.5)
    focal = 576 * 30 / 36
    y = np.arange(288, 576)
    h = (y + 0.5 - 288) / focal
    d = 2.89 * (cos(angle) - h * sin(angle)) / (sin(angle) + h * cos(angle))
    keep = (d >= 5.3 + 2) & (d <= 5.3 + SIGHT)
    rows, d = y[keep], d[keep]
    ppm = (focal / (d * cos(angle) + 2.89 * sin(angle)))[:, None]
    centers = 162 - (np.array([1, -1]) - LANES[lane] * 0.625) * ppm
    off = abs((np.arange(324) + 0.5 - centers[:, :, None]) / ppm[:, :, None])

    def bands(mask):
        weights = mask / mask.sum(axis=-1, keepdims=True)
        return np.einsum("...yx,ykx->...yk", light[..., rows, :], weights)

    return bands((off > 0.10) & (off < 0.21)) - bands(off < 0.03)


def check_phones(folder):
    views = [(name, "Center") for name in STOPS]
    exits = [(exit_view(lane), lane) for lane in LANES]
    for file, width, items in [
        ("Ground.png", 405, views),
        ("Exit-lanes.png", 540, exits),
    ]:
        panels = rgb(folder / file)
        height, margin = width * 16 // 9, width // 36
        check(
            panels.shape
            == (
                height + margin + width * 7 // 30,
                (margin + width) * len(items) + margin,
                3,
            ),
            file,
        )
        for i, (name, _) in enumerate(items):
            src = folder / f"{name}.png"
            check(dimensions(src) == (1080, 1920), src)
            x = margin + i * (margin + width)
            tile = panels[margin : margin + height, x : x + width]
            check(rms(tile, rgb(src, (width, height))) < 1, f"Wrong panel for {name}")
    for name, lane in dict.fromkeys(views + exits):
        small = rgb(folder / f"{name}.png", (324, 576))
        diff = phone(luma(small), lane)
        check((diff > 0).all(), f"Missing seam in {name}")
        print(f"{name} | 324 px, both seams darker by at least {diff.min():.2f}/255")


def motion(movie):
    raw = subprocess.check_output(
        FFMPEG
        + [
            "-xerror",
            "-i",
            str(movie),
            "-vf",
            "scale=324:576:flags=lanczos:in_range=tv:out_range=full,format=gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    gray = np.frombuffer(raw, np.uint8).reshape(frame(LENGTH) - 1, 576, 324)
    diff = phone(gray, "Center")
    worst = np.unravel_index(np.argmin(diff), diff.shape)[0] + 1
    print(f"Travel | minimum seam difference {diff.min():.2f}/255 at frame {worst}")
    check((diff > 0).all(), f"Missing lane seam near frame {worst}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["stills", "travel", "check"])
    mode = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ).mode
    if mode == "check":
        check_terrain(REVIEW)
        check_phones(REVIEW)
        check_stops(REVIEW / "Travel.mp4", REVIEW)
        motion(REVIEW / "Travel.mp4")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    if mode == "stills":
        stills()
        check_terrain(OUT)
        check_phones(OUT)
    else:
        travel(WORK, OUT)
        motion(OUT / "Travel.mp4")


if __name__ == "__main__":
    main()
