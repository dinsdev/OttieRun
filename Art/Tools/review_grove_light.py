"""Assemble and check the 2D glade beside its 2C render and approved concept."""

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check
from grove import LANES, ROOT
from grove_forest import REVIEW as FOREST
from grove_light import REVIEW, WORK
from review_grove import dimensions, rgb, sheet, write
from review_grove_ground import luma, phone, rms

OUT = WORK / "review"
CONCEPT = ROOT / "Art/Concept/Grove/01-strawberry-glade.png"
VIEWS = {"Glade" if n == "Center" else f"Glade-{n}": n for n in LANES}


def gray(pixels):
    return np.repeat(np.round(luma(pixels)).astype(np.uint8)[..., None], 3, axis=2)


def stills():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in VIEWS:
        raw = WORK / f"portraits/{name}.png"
        check(dimensions(raw) == (1080, 1920), raw)
        write(f"{name}.png", rgb(raw), OUT)
    write("Glade-gray.png", gray(rgb(OUT / "Glade.png")), OUT)
    sheet(
        "Glade-before-after.png",
        [
            (FOREST / "Glade.png", "Before", "Phase 2C"),
            (OUT / "Glade.png", "After", "Phase 2D glade"),
            (CONCEPT, "Concept", "Approved reference"),
        ],
        540,
        OUT,
    )
    sheet(
        "Glade-lanes.png",
        [(OUT / f"{v}.png", f"{lane} lane", "0 m") for v, lane in VIEWS.items()],
        540,
        OUT,
    )


def verify(folder):
    for name, lane in VIEWS.items():
        check(dimensions(folder / f"{name}.png") == (1080, 1920), name)
        diff = phone(luma(rgb(folder / f"{name}.png", (324, 576))), lane)
        check((diff > 0).all(), f"Missing seam in {name}")
        print(f"{name} | 324 px, both seams darker by at least {diff.min():.2f}/255")
    check(
        np.array_equal(
            rgb(folder / "Glade-gray.png"), gray(rgb(folder / "Glade.png"))
        ),
        "Grayscale view differs from the color view",
    )
    panels = rgb(folder / "Glade-before-after.png")
    for i, path in enumerate((FOREST / "Glade.png", folder / "Glade.png", CONCEPT)):
        x = 15 + i * 555
        source = rgb(path, (540, 960))
        check(rms(panels[15:975, x : x + 540], source) < 1, f"Wrong panel {i}")
    print("Comparison panels match their sources")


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
