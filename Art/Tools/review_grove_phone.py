"""Compare the live grove with the film, stop by stop, and assemble its movie.

Run in background after the test app has saved its frames with `grove filmed`. Pass
the folder of saved frames after `--`. The film portraits come from the 2F review.
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check
from grove import FPS, ROOT, STOPS
from grove_run import REVIEW as FILM
from review_grove import TITLES, dimensions, encode, rgb, sheet, write
from review_grove_ground import rms

OUT = ROOT / "Art/Review/Grove-Phone"
FRAMES = 480


def main():
    check(bpy.app.background, "Run in background")
    shots = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    for stop in STOPS:
        for kind, size in (("", (1080, 1920)), ("-screen", (1206, 2622))):
            check(dimensions(shots / f"{stop}{kind}.png") == size, f"{stop}{kind}")
        write(f"{stop}.png", rgb(shots / f"{stop}.png"), OUT)
        film, live = (
            rgb(folder / f"{stop}.png", (54, 96)).astype(float)
            for folder in (FILM, OUT)
        )
        # Ottie stands still in the film and runs here, so leave out his column.
        keep = np.ones((96, 54), bool)
        keep[60:92, 14:40] = False
        a, b = film[keep], live[keep]
        print(
            f"{stop:10} | average film {a.mean(axis=0).round().astype(int)}, "
            f"live {b.mean(axis=0).round().astype(int)}, {rms(a, b):.1f} RMS at 54 x 96"
        )
    write("Screen.png", rgb(shots / "Glade-screen.png"), OUT)
    columns = [
        (OUT / f"{stop}.png", TITLES[stop], f"{s} m") for stop, s in STOPS.items()
    ]
    sheet("Live.png", columns, 405, OUT)
    columns = [
        (folder / f"{stop}.png", TITLES[stop], label)
        for stop in ("Glade", "First-arch", "Cathedral")
        for folder, label in ((FILM, "Blender film"), (OUT, "Live in the simulator"))
    ]
    sheet("Film-and-live.png", columns, 405, OUT)
    want = [shots / f"{i:04d}.jpg" for i in range(FRAMES)]
    if want[0].is_file():
        check(sorted(shots.glob("*.jpg")) == want, f"Expected {FRAMES} frames")
        source = ["-xerror", "-framerate", str(FPS), "-start_number", "0"]
        encode(source + ["-i", str(shots / "%04d.jpg")], OUT / "Live.mp4")


if __name__ == "__main__":
    main()
