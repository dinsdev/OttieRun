"""Cut Luna's film from the frames that `render_luna_film.py` drew.

    python3 Art/Tools/review_luna_film.py [FRAMES] [OUTPUT]

Needs ffmpeg. Writes the film, two short loops and a strip of the gallop.
Each run shot is one stride, repeated here. The slow shot was drawn at four
frames for each one in the run, so it plays at quarter speed without repeats.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRAMES = ROOT / ".work/luna/film/frames"
OUTPUT = ROOT / "Art/Review/Luna"
STRIDE = 30

# Shot, how many pictures it has, how often to play it.
CUT = [
    ("Idle", 360, 1),
    ("Face", 275, 1),
    ("Front", STRIDE, 6),
    ("Side", STRIDE, 5),
    ("Slow", 4 * STRIDE, 2),
    ("Chase", STRIDE, 6),
]
CODEC = [
    "-c:v",
    "libx264",
    "-threads",
    "4",
    "-preset",
    "slow",
    "-crf",
    "16",
    "-color_primaries",
    "bt709",
    "-colorspace",
    "bt709",
    "-color_trc",
    "bt709",
    "-movflags",
    "+faststart",
    "-an",
]
COLOR = "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p"


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def movie(cut, frames, path):
    """Join the shots in order into one movie at 60 frames a second."""
    inputs, chains = [], []
    for k, (shot, count, times) in enumerate(cut):
        found = len([p for p in (frames / shot).glob("*.png") if ".part" not in p.name])
        if found != count:
            raise SystemExit(
                f"{shot} has {found} pictures, not {count}. Draw it first."
            )
        inputs += [
            "-framerate",
            60,
            "-start_number",
            1,
            "-i",
            frames / shot / "%04d.png",
        ]
        repeat = f"loop=loop={times - 1}:size={count}," if times > 1 else ""
        chains.append(f"[{k}:v]{repeat}setpts=N/60/TB,{COLOR}[s{k}]")
    joined = "".join(f"[s{k}]" for k in range(len(cut)))
    graph = ";".join([*chains, f"{joined}concat=n={len(cut)}:v=1:a=0,fps=60[out]"])
    ffmpeg(*inputs, "-filter_complex", graph, "-map", "[out]", *CODEC, path)
    count = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
         "stream=nb_read_frames", "-of", "csv=p=0", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout.strip().strip(",")  # fmt: skip
    wanted = sum(n * times for _, n, times in cut)
    if int(count) != wanted:
        raise SystemExit(f"{path.name} has {count} frames, not {wanted}")
    print(f"{path.name}: {wanted / 60:.1f} s, {path.stat().st_size / 1e6:.1f} MB")


def strip(frames, path):
    """Ten moments of one stride from the side."""
    pick = "not(mod(n,3))"
    ffmpeg("-start_number", 1, "-i", frames / "Side/%04d.png", "-vf",
           f"select='{pick}',scale=640:-1:flags=lanczos,tile=5x2", "-frames:v", 1, path)  # fmt: skip
    print(path.name)


def main():
    frames = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else FRAMES
    out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    movie(CUT, frames, out / "Luna.mp4")
    movie([("Idle", 360, 2)], frames, out / "Idle.mp4")
    movie(
        [("Front", STRIDE, 8), ("Side", STRIDE, 8), ("Chase", STRIDE, 8)],
        frames,
        out / "Run.mp4",
    )
    strip(frames, out / "Run-strip.png")


if __name__ == "__main__":
    main()
