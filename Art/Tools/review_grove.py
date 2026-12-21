"""Assemble and verify the Phase 2A stills and travel pass from Cycles renders."""

import argparse
import struct
import subprocess
import sys
from math import cos, radians, sin
from pathlib import Path

import blf
import imbuf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check
from grove import LANES, SIGHT, SPEED, STOPS, WORK
from review_ottie_motion import FFMPEG

OUT = WORK / "review"
TITLES = {
    "Glade": "Strawberry Glade",
    "Approach": "Approach",
    "First-arch": "First arch",
    "Cathedral": "Root Cathedral",
    "Daylight": "Daylight",
}
COLUMNS = ("Left-fixed", "Left", "Center", "Right", "Right-fixed")


def dimensions(path):
    with path.open("rb") as f:
        header = f.read(24)
    check(header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR", path)
    return struct.unpack(">II", header[16:])


def rgb(path, size=None):
    w, h = size or dimensions(path)
    args = ["-vf", f"scale={w}:{h}:flags=lanczos"] if size else []
    data = subprocess.check_output(
        FFMPEG
        + ["-xerror", "-i", str(path)]
        + args
        + ["-pix_fmt", "rgb24", "-frames:v", "1", "-f", "rawvideo", "-"]
    )
    return np.frombuffer(data, np.uint8).reshape(h, w, 3)


def write(name, pixels):
    """Keep the rendered RGB values and remove local Blender file metadata."""
    h, w, _ = pixels.shape
    path = OUT / name
    subprocess.run(
        FFMPEG
        + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-"]
        + [
            "-vf",
            "setsar=1,setparams=range=full:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=gbr",
        ]
        + ["-frames:v", "1", "-compression_level", "6", "-pred", "paeth", str(path)],
        input=pixels.tobytes(),
        check=True,
    )
    check(np.array_equal(rgb(path), pixels), f"Image changed during export: {name}")


def sheet(name, columns, width):
    """Add a caption below each uncropped frame. ImBuf rows start at the bottom."""
    height = width * 16 // 9
    margin, footer = width // 36, width * 7 // 30
    image = imbuf.new(
        ((width + margin) * len(columns) + margin, height + footer + margin)
    )
    with image.with_buffer(write=True) as buffer:
        np.asarray(buffer)[:] = (12, 32, 42, 255)
    for i, (path, title, subtitle) in enumerate(columns):
        x = i * (width + margin) + margin
        tile = rgb(
            path, (width, height) if dimensions(path) != (width, height) else None
        )
        with image.with_buffer(write=True) as buffer:
            np.asarray(buffer)[footer : footer + height, x : x + width, :3] = tile[::-1]
        with blf.bind_imbuf(0, image):
            for text, size, y, color in [
                (title, 38, 69, (0.98, 0.96, 0.92)),
                (subtitle, 28, 26, (1, 0.76, 0.40)),
            ]:
                blf.size(0, round(size * width / 540))
                line = blf.dimensions(0, text)[0]
                check(line < width - margin, f"Caption too long: {text}")
                blf.position(0, x + (width - line) / 2, round(y * width / 540), 0)
                blf.color(0, *color, 1)
                blf.draw_buffer(0, text)
    with image.with_buffer() as buffer:
        write(name, np.asarray(buffer)[::-1, :, :3])


def post_contrast(path, camera_x):
    """Sample each post and its stripe at 324 by 576, including the bright exit."""
    image = rgb(path, (324, 576))
    tilt = radians(5.5)
    focal = 576 * 30 / 36

    def sample(x, z):
        # Front of a 40 cm diameter post, projected through the saved lens.
        d, h = SIGHT + 5.3 - 0.2, 2.89 - z
        depth = d * cos(tilt) + h * sin(tilt)
        col = int(162 - focal * (x - camera_x) / depth)
        row = int(288 + focal * (h * cos(tilt) - d * sin(tilt)) / depth)
        return image[row - 1 : row + 2, col - 1 : col + 2].mean(axis=(0, 1))

    for x in LANES.values():
        base, stripe = sample(x, 0.33), sample(x, 0.68)
        difference = (stripe - base) @ [0.2126, 0.7152, 0.0722]
        check(
            base[2] > base[0] and stripe[0] > stripe[2] and difference > 100,
            f"Indistinct sight marker at X = {x} in {path.name}",
        )
        yield difference


def stills():
    trail, contrasts = [], []
    for name, distance in STOPS.items():
        title = TITLES[name]
        portrait = WORK / "portraits" / f"{name}.png"
        check(dimensions(portrait) == (1080, 1920), portrait)
        write(portrait.name, rgb(portrait))
        trail.append((portrait, title, f"{distance} m    /    {distance / SPEED:g} s"))
        lanes = []
        for column in COLUMNS:
            lane, _, fixed = column.partition("-")
            path = WORK / "lanes" / f"{name}-{column}.png"
            check(dimensions(path) == (540, 960), path)
            camera_x = 0 if fixed else LANES[lane] * 0.625
            contrasts.extend(post_contrast(path, camera_x))
            caption = "Fixed camera" if fixed else "1.25 m follow"
            if lane == "Center":
                caption = f"{title}    /    {distance} m"
            lanes.append((path, f"{lane} lane", caption))
        sheet(f"{name}-lanes.png", lanes, 540)
        print(f"{title} | portrait, five lane views, 15 posts")
    sheet("Trail.png", trail, 405)
    print(
        f"{len(contrasts)} posts at 324 px wide, minimum stripe difference {min(contrasts):.2f}/255"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["stills"])
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    OUT.mkdir(parents=True, exist_ok=True)
    if args.mode == "stills":
        stills()


if __name__ == "__main__":
    main()
