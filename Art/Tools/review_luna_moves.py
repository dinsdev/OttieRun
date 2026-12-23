"""Cut the film of Luna's crouch, bound and tag from the frames already drawn.

    python3 Art/Tools/review_luna_moves.py [FRAMES] [OUTPUT]

Needs ffmpeg and the frames from `render_luna_moves.py`. Writes the film, one
short movie for each move and three strips of key moments. `Leap` and `Touch`
were drawn at four frames for each one in the game, so they play at quarter speed.
"""

import sys
from pathlib import Path

from review_luna_film import OUTPUT, ROOT, ffmpeg, movie

FRAMES = ROOT / ".work/luna/moves/film/frames"
# Shots of each movie in order. Every shot plays once.
CUTS = {
    "Moves.mp4": ("Crouch", "Stare", "Spring", "Leap", "Tag", "Touch", "Smug", "Chase"),
    "Crouch.mp4": ("Crouch", "Stare"),
    "Bound.mp4": ("Spring", "Leap"),
    "Tag.mp4": ("Tag", "Touch", "Smug", "Chase"),
}
# Pictures to show in each strip, by number in the shot, then the columns.
STRIPS = {
    "Crouch-strip.png": ("Crouch", (1, 61, 91, 101, 111, 121, 151, 201), 4),
    "Bound-strip.png": ("Spring", (51, 60, 66, 70, 76, 82, 88, 96), 4),
    "Tag-strip.png": ("Tag", (31, 43, 52, 58, 70, 98, 140, 213), 4),
}


def pictures(frames, shot):
    return sorted(
        p for p in (frames / shot).glob("*.png") if not p.name.endswith(".part.png")
    )


def strip(frames, shot, picks, columns, path):
    inputs = [a for k in picks for a in ("-i", frames / shot / f"{k:04d}.png")]
    n = len(picks)
    joined = "".join(f"[{k}:v]" for k in range(n))
    ffmpeg(*inputs, "-filter_complex",
           f"{joined}concat=n={n}:v=1:a=0,scale=640:-1:flags=lanczos,tile={columns}x{-(-n // columns)}",
           "-frames:v", 1, path)  # fmt: skip
    print(path.name)


def main():
    frames = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else FRAMES
    out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    for name, shots in CUTS.items():
        movie([(s, len(pictures(frames, s)), 1) for s in shots], frames, out / name)
    for name, (shot, picks, columns) in STRIPS.items():
        strip(frames, shot, picks, columns, out / name)


if __name__ == "__main__":
    main()
