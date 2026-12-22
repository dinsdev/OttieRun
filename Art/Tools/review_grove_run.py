"""Assemble the 2F review and check the finished grove in stills and in motion.

Open the 2F grove in background. `stills` and `travel` build the review from fresh
renders. `check` repeats every measurement on the saved review.
"""

import argparse
import subprocess
import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check, read_values
from grove import FPS, LANES, LENGTH, SIGHT, SPEED, STOPS, frame
from grove_forest import VAULTS
from grove_ground import STEP, TILES
from grove_light import REVIEW as LIT
from grove_obstacles import SAMPLES
from grove_run import (
    CROSS,
    MOVES,
    REVIEW,
    ROUTE,
    SCENE,
    WORK,
    lane_at,
    route_spots,
    show_tests,
)
from render_grove_run import JOINS, PPM, SPAN, START, WIDE
from review_grove import (
    TITLES,
    check_stops,
    compare,
    dimensions,
    encode,
    rgb,
    sheet,
    with_references,
    write,
)
from review_grove_ground import DIM, GOLD, TICK, WHITE, luma, phone, rms, study
from review_grove_light import gray
from review_grove_obstacles import VIEWS, verify
from review_ottie_motion import FFMPEG, frames

OUT = WORK / "review"
MOVIE = "Travel.mp4"
# Only 9 m to each side stays below the cut through the hills.
NEAR = 9


def caption(d):
    return f"{d} m    /    {d / SPEED:g} s"


def trail_map():
    """Two views of the same 104 m, with sections, stops, arches and obstacles."""
    top, low = WIDE * PPM, 2 * NEAR * PPM
    y1, y2 = 206, 206 + top + 214
    pixels = np.full((y2 + low + 170, SPAN * PPM + 128, 3), (12, 32, 42), np.uint8)
    wide = pixels.shape[1]
    pixels[y1 : y1 + top, 64:-64] = rgb(WORK / "map/Canopy.png")
    edge = (top - low) // 2
    pixels[y2 : y2 + low, 64:-64] = rgb(WORK / "map/Trail.png")[edge : top - edge]
    labels = [
        ("The finished grove from above", 51, 64, 76, WHITE, "left"),
        ("Travel to the right     /     30 m across", 32, wide - 64, 76, GOLD, "right"),
        ("Below the canopy", 47, 64, y2 - 92, WHITE, "left"),
        (
            "One varied run     /     Cut at 3.1 m     /     18 m across",
            32,
            wide - 64,
            y2 - 92,
            GOLD,
            "right",
        ),
    ]

    def x(s):
        return round(64 + (s - START) * PPM)

    for s in range(0, START + SPAN + 1, STEP):
        for y in (y1 - 20, y2 + low):
            pixels[y : y + 20, x(s) - 2 : x(s) + 2] = TICK
        labels.append((f"{s} m", 28, x(s), y2 + low + 58, GOLD, "center"))
        if s + STEP <= START + SPAN:
            color = WHITE if s < LENGTH else DIM
            labels.append((TILES[s], 34, x(s + STEP / 2), y1 - 32, color, "center"))
    for name in VAULTS:
        s = -bpy.data.objects[name].location.y
        labels.append((name, 25, x(s), y1 + top + 40, DIM, "center"))
    for s, row in ROUTE.items():
        names = " + ".join(
            row[lane].split(" | ")[1] if lane in row else "open" for lane in LANES
        )
        labels.append((names, 25, x(s), y2 - 22, WHITE, "center"))
    for name, s in STOPS.items():
        labels.append((TITLES[name], 27, x(s), y2 + low + 112, WHITE, "center"))
        pixels[y2 + low + 128 : y2 + low + 134, x(s) - 40 : x(s) + 40] = TICK
    study("Map.png", pixels, labels, OUT)


def joins():
    """Each join from above, checked for a line across it and both unbroken ruts."""
    pixels = np.full((1890, 2496, 3), (12, 32, 42), np.uint8)
    labels = [
        ("Joins in the finished grove", 51, 64, 80, WHITE, "left"),
        (
            "Travel upward     /     Gold ticks mark the join",
            32,
            2432,
            80,
            GOLD,
            "right",
        ),
    ]
    for i, s in enumerate(JOINS):
        tile = rgb(WORK / f"map/Join-{s:03d}.png")
        check(tile.shape == (480, 1152, 3), f"Join {s}")
        x, y = 64 + (i % 2) * 1216, 174 + (i // 2) * 586
        pixels[y : y + 480, x : x + 1152] = tile
        for edge in (x - 26, x + 1152):
            pixels[y + 237 : y + 243, edge : edge + 26] = TICK
        labels.append(
            (f"{TILES[s - STEP]} to {TILES[s]}", 35, x, y - 23, WHITE, "left")
        )
        labels.append((f"{s} m", 34, x + 1152, y - 23, GOLD, "right"))
    study("Joins.png", pixels, labels, OUT)


def ruts(tile, label):
    """Both ruts stay darker than the soil beside them in every row.

    The older ground check averages both sides, which suits its even light. Where a
    shadow edge falls along a rut, compare with the side that is still in the sun.
    """
    light, edges = luma(tile), 0
    for x in (-1, 1):
        off = (np.arange(tile.shape[1]) + 0.5 - tile.shape[1] / 2 - x * 128) / 128
        core = light[:, abs(off) < 0.03].mean(axis=1)
        sides = [
            light[:, (way * off > 0.12) & (way * off < 0.23)].mean(axis=1)
            for way in (-1, 1)
        ]
        soil, sunny = np.mean(sides, axis=0), np.max(sides, axis=0)
        edge = 1 - np.min(sides, axis=0) / sunny > 0.15
        check((np.where(edge, sunny, soil) > core).all(), f"Broken rut at {label}")
        edges += edge.sum()
    return edges


def check_joins(folder):
    sheet_ = rgb(folder / "Joins.png")
    for i, s in enumerate(JOINS):
        x, y = 64 + (i % 2) * 1216, 174 + (i // 2) * 586
        tile = sheet_[y : y + 480, x : x + 1152]
        edges = ruts(tile, f"{s} m")
        # Compare the step across the join with every other row of bare trail.
        soil = luma(tile[:, 576 - 340 : 576 + 340])
        step = np.abs(np.diff(soil, axis=0)).mean(axis=1)
        ratio = step[239] / np.median(step)
        check(ratio < 1.5, f"Line across the join at {s} m: {ratio:.2f}")
        print(
            f"{s} m join | both ruts unbroken, step {ratio:.2f} of a usual row, "
            f"a shadow edge on {edges} of 960 rut rows"
        )


def sheets(folder):
    """Every five-view or three-lane sheet with its panels in order."""
    run = [(folder / f"{n}.png", TITLES[n], caption(d)) for n, d in STOPS.items()]
    yield "Run.png", 405, run
    yield "Clear.png", 405, [(folder / f"{p.stem}-clear.png", *t) for p, *t in run]
    for stop in SAMPLES:
        yield (
            f"{stop}-lanes.png",
            540,
            [
                (folder / f"{stop}-{lane}.png", f"{lane} lane", TITLES[stop])
                for lane in LANES
            ],
        )
    for kind in ("", "-gray"):
        yield (
            f"Lights{kind}.png",
            540,
            [
                (
                    folder / f"{stop}-Center{kind}.png",
                    TITLES[stop],
                    f"{SIGHT} m ahead",
                )
                for stop in SAMPLES
            ],
        )


def stills():
    OUT.mkdir(parents=True, exist_ok=True)
    views = [(f"portraits/{n}", n) for n in STOPS]
    views += [(f"clear/{n}", f"{n}-clear") for n in STOPS]
    views += [(f"lanes/{stop}-{lane}", f"{stop}-{lane}") for stop, lane in VIEWS]
    for source, name in views:
        raw = WORK / f"{source}.png"
        check(dimensions(raw) == (1080, 1920), raw)
        write(f"{name}.png", rgb(raw), OUT)
    for stop in SAMPLES:
        write(f"{stop}-Center-gray.png", gray(rgb(OUT / f"{stop}-Center.png")), OUT)
    for name, width, columns in sheets(OUT):
        sheet(name, columns, width, OUT)
    write("Concepts.png", with_references(rgb(OUT / "Clear.png")), OUT)
    trail_map()
    joins()


def portraits(folder):
    """Seams, silhouette and a match with the light Din approved in 2D."""
    for name in STOPS:
        clear = rgb(folder / f"{name}-clear.png", (324, 576))
        light = luma(clear)
        diff = phone(light, "Center").min()
        check(diff > 0, f"Missing seam in {name}")
        back = np.median(light[440:485, 150:175])
        gap = min(np.median(light[440:485, a : a + 22]) for a in (106, 196)) - back
        check(gap > 25, f"Ottie blends into the trail in {name}")
        drift = rms(clear, rgb(LIT / f"{name}.png", (324, 576)))
        # New plants past the tunnel may only change the last view.
        check(name == "Daylight" or drift < 4, f"{name} drifted by {drift:.2f}")
        print(
            f"{name} | seams darker by at least {diff:.2f}/255, Ottie by {gap:.1f}, "
            f"{drift:.2f} RMS from the approved 2D view"
        )
    count = 0
    for file, width, columns in sheets(folder):
        panels = rgb(folder / file)
        height, margin = width * 16 // 9, width // 36
        for i, (path, *_) in enumerate(columns):
            x = margin + i * (margin + width)
            tile = panels[margin : margin + height, x : x + width]
            check(rms(tile, rgb(path, (width, height))) < 1, f"Panel {i} of {file}")
            count += 1
    print(f"{count} panels match their sources")


def depth(light, x):
    """How much darker each rut is than the soil beside it, 2 to 12 m ahead.

    This follows the 2B phone test, with the shadow edges handled as in `ruts`.
    """
    angle, focal = radians(5.5), 576 * 30 / 36
    h = (np.arange(288, 576) + 0.5 - 288) / focal
    d = 2.89 * (cos(angle) - h * sin(angle)) / (sin(angle) + h * cos(angle))
    keep = (d >= 5.3 + 2) & (d <= 5.3 + SIGHT)
    rows, d = np.arange(288, 576)[keep], d[keep]
    ppm = (focal / (d * cos(angle) + 2.89 * sin(angle)))[:, None]
    centers = 162 - (np.array([1, -1]) - x * 0.625) * ppm
    off = (np.arange(324) + 0.5 - centers[:, :, None]) / ppm[:, :, None]

    def band(mask):
        weights = mask / mask.sum(axis=-1, keepdims=True)
        return np.einsum("yx,ykx->yk", light[rows], weights)

    sides = [band((way * off > 0.10) & (way * off < 0.21)) for way in (-1, 1)]
    soil, sunny = np.mean(sides, axis=0), np.max(sides, axis=0)
    edge = 1 - np.min(sides, axis=0) / sunny > 0.15
    return np.where(edge, sunny, soil) - band(abs(off) < 0.03)


def uncovered():
    """Rut points ahead of Ottie that no obstacle or Ottie himself covers."""
    solids = {}
    for name, source, x, s in route_spots():
        mesh = bpy.data.objects[source].data
        xyz = read_values(mesh.vertices, "co", 3) + [x, -s, 0]
        tris = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
        solids[name] = s, BVHTree.FromPolygons(xyz.tolist(), tris.tolist())
    angle, focal = radians(5.5), 576 * 30 / 36
    h = (np.arange(288, 576) + 0.5 - 288) / focal
    far = 2.89 * (cos(angle) - h * sin(angle)) / (sin(angle) + h * cos(angle))
    far = far[(far >= 5.3 + 2) & (far <= 5.3 + SIGHT)]
    free = np.ones((frame(LENGTH) - 1, 2, len(far)), bool)
    for f in range(len(free)):
        s = f * SPEED / FPS
        ox = lane_at(s)
        eye = Vector((ox * 0.625, 5.3 - s, 2.89))
        near = [t for at, t in solids.values() if -6.5 < at - s < SIGHT + 1.2]
        for side, rut in enumerate((1, -1)):
            for k, d in enumerate(far):
                for off in np.linspace(-0.24, 0.24, 9):
                    way = Vector((rut + off, 5.3 - s - d, 0)) - eye
                    t = 5.3 / d
                    if abs(eye.x + t * way.x - ox) < 0.6 and 2.89 * (1 - t) < 1.4:
                        free[f, side, k] = False
                        break
                    size = way.length
                    way.normalize()
                    if any(b.ray_cast(eye, way, size)[0] for b in near):
                        free[f, side, k] = False
                        break
    return free


def on_time(decoded, folder):
    """Each still matches its own movie frame better than any other close to it."""
    for name, distance in STOPS.items():
        path = folder / f"{name}.png"
        still = frames(["-xerror", "-i", str(path)], width=108, png=True)[0]
        f = frame(distance) - 1
        start = max(f - 8, 0)
        delta = decoded[start : f + 9].astype(np.float32) - still
        errors = np.sqrt(np.mean(delta**2, axis=(1, 2)))
        others = np.delete(errors, f - start).min()
        check(errors[f - start] < 0.8 * others, f"{name} matches the wrong frame")
        print(
            f"{name} | next best frame {others:.2f} RMS against {errors[f - start]:.2f}"
        )


def motion(movie):
    """Look for flashes, jumps at the joins and lost ruts in every frame."""
    small = frames(["-xerror", "-i", str(movie)], width=108).astype(np.float32)
    # How far each frame sits from the average of its neighbors.
    jolt = np.sqrt(
        np.mean((small[1:-1] - (small[:-2] + small[2:]) / 2) ** 2, axis=(1, 2))
    )
    usual = np.array(
        [np.median(jolt[max(i - 12, 0) : i + 13]) for i in range(len(jolt))]
    )
    # The camera slides sideways for 12 frames in a lane change, so every pixel moves
    # faster. Compare those frames with the ones right around them.
    for start, _ in MOVES:
        for i in range(frame(start) - 3, frame(start + CROSS)):
            usual[i] = np.median(jolt[i - 3 : i + 4])
    ratio = jolt / usual
    worst = ratio.argmax()
    print(
        f"Travel | sharpest frame {worst + 2}, {ratio[worst]:.2f} times its neighbors"
    )
    check(ratio.max() < 2, f"A flash at frame {worst + 2}")
    # A flash also changes the brightness of a frame against both of its neighbors.
    mean = small.mean(axis=(1, 2))
    spike = abs(mean[1:-1] - (mean[:-2] + mean[2:]) / 2)
    print(f"Travel | brightness never jumps more than {spike.max():.2f}/255 in a frame")
    check(spike.max() < 0.6, f"Flicker at frame {spike.argmax() + 2}")
    for s in range(STEP, LENGTH, STEP):
        at = frame(s) - 2
        peak = ratio[at - 2 : at + 3].max()
        check(peak < 1.6, f"A jump at the {s} m join")
        print(f"Travel | {s} m join passes at {peak:.2f} times the usual change")
    raw = subprocess.check_output(
        FFMPEG
        + ["-xerror", "-i", str(movie), "-vf"]
        + ["scale=324:576:flags=lanczos:in_range=tv:out_range=full,format=gray"]
        + ["-f", "rawvideo", "-"]
    )
    light = np.frombuffer(raw, np.uint8).reshape(-1, 576, 324)
    free = uncovered()
    low, tested, lost = (np.inf, 0), 0, 0
    for f, picture in enumerate(light):
        x = lane_at(f * SPEED / FPS)
        if x not in LANES.values():
            continue
        diff = depth(picture, x)[free[f].T]
        tested += diff.size
        lost += (diff <= 0).sum()
        low = min(low, (diff.min(), f + 1))
    print(
        f"Travel | {tested:,} open rut samples, {lost} not darker than the soil, "
        f"weakest {low[0]:.2f}/255 at frame {low[1]}"
    )
    check(lost < 0.001 * tested, "Ruts lost in motion")


def travel():
    OUT.mkdir(parents=True, exist_ok=True)
    count = frame(LENGTH) - 1
    folder = WORK / "travel"
    want = [folder / f"{i:04d}.png" for i in range(1, count + 1)]
    check(sorted(folder.glob("*.png")) == want, f"Expected {count} renders")
    source = ["-xerror", "-framerate", str(FPS), "-start_number", "1"]
    source += ["-i", str(folder / "%04d.png")]
    encode(source, OUT / MOVIE)
    compare(
        frames(["-xerror", "-i", str(OUT / MOVIE)], width=108),
        frames(source, width=108, png=True),
    )
    # The same joins as the player meets them, 4 m ahead.
    columns = [
        (
            folder / f"{frame(s - 4):04d}.png",
            f"{TILES[s - STEP]} to {TILES[s]}",
            f"{s} m",
        )
        for s in JOINS
        if s <= LENGTH
    ]
    sheet("Joins-ahead.png", columns, 405, OUT)


def main():
    scene = bpy.context.scene
    check(bpy.app.background and scene.name == SCENE, "Open the 2F grove")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["stills", "travel", "check"])
    parser.add_argument("--part", choices=["stills", "lights", "travel"])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    folder = REVIEW if args.mode == "check" else OUT
    if args.mode == "stills":
        stills()
    if args.mode == "travel":
        travel()
    part = args.part or (args.mode if args.mode == "travel" else None)
    if args.mode == "stills" or part in (None, "stills"):
        portraits(folder)
        check_joins(folder)
    if args.mode == "stills" or part in (None, "lights"):
        show_tests(bpy.context)
        verify(folder)
    if args.mode != "stills" and part in (None, "travel"):
        # The movie skips the plants' own faint light, so its leaves are about 1.4/255
        # brighter than the stills. Timing gets a stricter test to make up for it.
        on_time(check_stops(folder / MOVIE, folder, limit=3.5), folder)
        motion(folder / MOVIE)


if __name__ == "__main__":
    main()
