"""Assemble and check the 2D views beside their 2C renders and approved concepts."""

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check
from grove import LANES, ROOT, SPEED, STOPS
from grove_forest import REVIEW as FOREST
from grove_light import REVIEW, WORK
from review_grove import TITLES, dimensions, rgb, sheet, write
from review_grove_ground import luma, phone, rms

OUT = WORK / "review"
CONCEPTS = {
    name: ROOT / f"Art/Concept/Grove/{file}.png"
    for name, file in {
        "Glade": "01-strawberry-glade",
        "Approach": "04-approach",
        "First-arch": "05-first-arch",
        "Cathedral": "02-root-cathedral",
        "Daylight": "06-daylight",
    }.items()
}
SAMPLES = ("Glade", "Cathedral", "Daylight")
VIEWS = {name: "Center" for name in STOPS} | {
    f"{stop}-{lane}": lane for stop in SAMPLES for lane in LANES if lane != "Center"
}
WAYS = {"Into-tunnel": (18, 21, 24, 27), "Out-of-tunnel": (50, 54, 59, 62)}


def gray(pixels):
    return np.repeat(np.round(luma(pixels)).astype(np.uint8)[..., None], 3, axis=2)


def comparisons(folder):
    """Each sheet with its panels in order."""
    after = {n: folder / f"{n}.png" for n in STOPS}
    far = {n: f"{d} m    /    {d / SPEED:g} s" for n, d in STOPS.items()}
    yield "Film.png", 405, [(after[n], TITLES[n], far[n]) for n in STOPS]
    yield (
        "Film-gray.png",
        405,
        [(folder / f"{n}-gray.png", TITLES[n], far[n]) for n in STOPS],
    )
    yield (
        "Concepts.png",
        405,
        [(CONCEPTS[n], TITLES[n], "Approved concept") for n in STOPS],
    )
    for n in ("Glade", "Cathedral"):
        yield (
            f"{n}-before-after.png",
            540,
            [
                (FOREST / f"{n}.png", "Before", "Phase 2C"),
                (after[n], "After", "Phase 2D"),
                (CONCEPTS[n], "Concept", "Approved reference"),
            ],
        )
    for stop in SAMPLES:
        yield (
            f"{stop}-lanes.png",
            540,
            [
                (
                    folder / f"{stop if lane == 'Center' else f'{stop}-{lane}'}.png",
                    f"{lane} lane",
                    f"{STOPS[stop]} m",
                )
                for lane in LANES
            ],
        )


def stills():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in VIEWS:
        raw = WORK / f"portraits/{name}.png"
        check(dimensions(raw) == (1080, 1920), raw)
        write(f"{name}.png", rgb(raw), OUT)
    for name in STOPS:
        write(f"{name}-gray.png", gray(rgb(OUT / f"{name}.png")), OUT)
    for file, width, columns in comparisons(OUT):
        sheet(file, columns, width, OUT)
    for name, stops in WAYS.items():
        columns = [
            (WORK / f"transitions/{d}.png", f"{d} m", f"{d / SPEED:g} s") for d in stops
        ]
        sheet(f"{name}.png", columns, 405, OUT)


def verify(folder):
    for name, lane in VIEWS.items():
        check(dimensions(folder / f"{name}.png") == (1080, 1920), name)
        light = luma(rgb(folder / f"{name}.png", (324, 576)))
        diff = phone(light, lane)
        check((diff > 0).all(), f"Missing seam in {name}")
        note = f"{name} | seams darker by at least {diff.min():.2f}/255"
        if lane == "Center":
            # His back against the trail on both sides, without help from color.
            back = np.median(light[440:485, 150:175])
            soil = [np.median(light[440:485, a : a + 22]) for a in (106, 196)]
            gap = min(soil) - back
            check(gap > 25, f"Ottie blends into the trail in {name}: {gap:.1f}")
            note += f", Ottie darker than the trail by {gap:.1f}/255"
        print(note)
    for name in STOPS:
        check(
            np.array_equal(
                rgb(folder / f"{name}-gray.png"), gray(rgb(folder / f"{name}.png"))
            ),
            f"Grayscale {name} differs from its color view",
        )
    count = 0
    for file, width, columns in comparisons(folder):
        panels = rgb(folder / file)
        height, margin = width * 16 // 9, width // 36
        for i, (path, *_) in enumerate(columns):
            x = margin + i * (margin + width)
            tile = panels[margin : margin + height, x : x + width]
            check(rms(tile, rgb(path, (width, height))) < 1, f"Panel {i} of {file}")
            count += 1
    for name in WAYS:
        check((folder / f"{name}.png").is_file(), f"Missing {name}")
    print(f"{count} comparison panels match their sources")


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
