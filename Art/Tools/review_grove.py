"""Assemble and verify the Phase 2A stills and travel pass from Cycles renders."""

import argparse
import struct
import subprocess
import sys
from fractions import Fraction
from math import cos, radians, sin
from pathlib import Path

import blf
import imbuf
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check
from grove import FPS, LANES, LENGTH, ROOT, SIGHT, SPEED, STOPS, WORK, frame
from review_ottie_motion import COLOR, FFMPEG, frames, probe

OUT = WORK / "review"
TITLES = {
    "Glade": "Strawberry Glade",
    "Approach": "Approach",
    "First-arch": "First arch",
    "Cathedral": "Root Cathedral",
    "Daylight": "Daylight",
}
REFERENCES = (
    "01-strawberry-glade.png",
    "04-approach.png",
    "05-first-arch.png",
    "02-root-cathedral.png",
    "06-daylight.png",
)
COLUMNS = ("Left-fixed", "Left", "Center", "Right", "Right-fixed")


def dimensions(path):
    with path.open("rb") as f:
        header = f.read(24)
    check(header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR", path)
    return struct.unpack(">II", header[16:])


def rgb(path, size=None, *, crop=None):
    w, h = size or dimensions(path)
    filters = [f"crop={crop}"] if crop else []
    if size:
        filters.append(f"scale={w}:{h}:flags=lanczos")
    args = ["-vf", ",".join(filters)] if filters else []
    data = subprocess.check_output(
        FFMPEG
        + ["-xerror", "-i", str(path)]
        + args
        + ["-pix_fmt", "rgb24", "-frames:v", "1", "-f", "rawvideo", "-"]
    )
    return np.frombuffer(data, np.uint8).reshape(h, w, 3)


def write(name, pixels, folder=OUT):
    """Keep the rendered RGB values and remove local Blender file metadata."""
    h, w, _ = pixels.shape
    path = folder / name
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


def sheet(name, columns, width, folder=OUT):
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
        write(name, np.asarray(buffer)[::-1, :, :3], folder)


def post_contrast(path, column, *, crop=None):
    """Sample each post and its stripe at 324 by 576, including the bright exit."""
    lane, _, fixed = column.partition("-")
    camera_x = 0 if fixed else LANES[lane] * 0.625
    image = rgb(path, (324, 576), crop=crop)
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


def with_references(trail):
    """Align each approved view above the corresponding camera stop."""
    top = np.full_like(trail[:731], (12, 32, 42))
    for i, ref in enumerate(REFERENCES):
        x = 11 + 416 * i
        top[11:, x : x + 405] = rgb(ROOT / "Art/Concept/Grove" / ref, (405, 720))
    return np.concatenate([top, trail])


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
            contrasts.extend(post_contrast(path, column))
            caption = "Fixed camera" if fixed else "1.25 m follow"
            if lane == "Center":
                caption = f"{title}    /    {distance} m"
            lanes.append((path, f"{lane} lane", caption))
        sheet(f"{name}-lanes.png", lanes, 540)
        print(f"{title} | portrait, five lane views, 15 posts")
    sheet("Trail.png", trail, 405)
    write("Comparison.png", with_references(rgb(OUT / "Trail.png")))
    print(
        f"{len(contrasts)} posts at 324 px wide, minimum stripe difference {min(contrasts):.2f}/255"
    )


def encode(source, movie):
    convert = (
        "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,"
        f"setsar=1,setparams=range=limited:{COLOR}"
    )
    subprocess.run(
        FFMPEG
        + source
        + ["-vf", convert, "-c:v", "libx264", "-threads", "3", "-g", str(FPS)]
        + ["-preset", "slow", "-crf", "14", "-color_primaries", "bt709"]
        + ["-colorspace", "bt709", "-color_trc", "iec61966-2-1"]
        + ["-movflags", "+faststart", "-an", str(movie)],
        check=True,
    )


def check_movie(movie, count):
    info = probe(movie)
    (stream,) = info["streams"]
    check(
        (stream["width"], stream["height"]) == (720, 1280)
        and (
            stream["codec_name"],
            stream["color_range"],
            stream["color_transfer"],
            stream["color_primaries"],
            stream["color_space"],
            stream["pix_fmt"],
        )
        == ("h264", "tv", "iec61966-2-1", "bt709", "bt709", "yuv420p"),
        stream,
    )
    tick = Fraction(stream["time_base"])
    times = [tick * f["best_effort_timestamp"] for f in info["frames"]]
    check(
        Fraction(stream["avg_frame_rate"]) == FPS
        and tick * stream["duration_ts"] == Fraction(count, FPS)
        and times == [Fraction(i, FPS) for i in range(count)],
        f"Timing or frame count in {movie}",
    )
    print(f"{movie.name} | {count} timestamps at {FPS} fps, 720 by 1280")


def compare(decoded, original):
    """Every frame must match its own source more closely than either neighbor."""
    check(decoded.shape == original.shape, "Different frame counts")
    worst = 0
    for i, sample in enumerate(decoded):
        start = max(0, i - 1)
        delta = sample.astype(np.float32) - original[start : i + 2]
        errors = np.sqrt(np.mean(delta**2, axis=(1, 2)))
        rms = errors[i - start]
        check(
            rms < 1.5 and rms < np.delete(errors, i - start).min(),
            f"Unexpected picture at frame {i + 1}, RMS {rms:.4f}",
        )
        worst = max(worst, rms)
    print(
        f"{len(decoded)} frames in order, peak luma RMS {worst:.4f}/255 at 108 by 192"
    )


def check_stops(movie, portraits, limit=3):
    """Compare the movie to five independent, higher-resolution renders."""
    check_movie(movie, frame(LENGTH) - 1)
    decoded = frames(["-xerror", "-i", str(movie)], width=108)
    check(len(decoded) == frame(LENGTH) - 1, "Incomplete decode")
    check(np.any(decoded[1:] != decoded[:-1], axis=(1, 2)).all(), "Repeated frame")
    for name, distance in STOPS.items():
        path = portraits / f"{name}.png"
        still = frames(["-xerror", "-i", str(path)], width=108, png=True)[0]
        f = frame(distance)
        rms = np.sqrt(np.mean((decoded[f - 1].astype(np.float32) - still) ** 2))
        check(rms < limit, f"Frame {f} differs from {name}, RMS {rms:.4f}")
        print(f"{name} | frame {f}, portrait RMS {rms:.4f}/255")
    return decoded


def check_sheets(folder):
    """Recheck the saved panels and marker positions without any render scratch files."""
    trail = rgb(folder / "Trail.png")
    check(trail.shape == (825, 2091, 3), "Trail sheet dimensions")
    paired = rgb(folder / "Comparison.png")
    delta = paired.astype(np.float32) - with_references(trail)
    check(np.sqrt(np.mean(delta**2)) < 1, "Reference pairing or order changed")
    contrasts = []
    for i, name in enumerate(STOPS):
        portrait = folder / f"{name}.png"
        check(dimensions(portrait) == (1080, 1920), portrait.name)
        x = 11 + 416 * i
        tile = trail[11:731, x : x + 405]
        error = tile.astype(np.float32) - rgb(portrait, (405, 720))
        check(np.sqrt(np.mean(error**2)) < 1, f"Wrong portrait at stop {name}")
        lanes = folder / f"{name}-lanes.png"
        check(dimensions(lanes) == (2790, 1101), lanes.name)
        for j, column in enumerate(COLUMNS):
            crop = f"540:960:{15 + 555 * j}:15"
            contrasts.extend(post_contrast(lanes, column, crop=crop))
    print(f"Five portraits matched, {len(contrasts)} striped posts visible at 324 px")


def travel(work=WORK, out=OUT):
    count = frame(LENGTH) - 1
    folder = work / "travel"
    renders = sorted(folder.glob("*.png"))
    check(
        renders == [folder / f"{i:04d}.png" for i in range(1, count + 1)],
        f"Expected exactly {count} numbered renders in {folder}",
    )
    for path in renders:
        check(dimensions(path) == (720, 1280), f"Wrong dimensions for {path.name}")
    source = [
        "-xerror",
        "-framerate",
        str(FPS),
        "-start_number",
        "1",
        "-i",
        str(folder / "%04d.png"),
    ]
    movie = out / "Travel.mp4"
    encode(source, movie)
    decoded = check_stops(movie, work / "portraits")
    compare(decoded, frames(source, width=108, png=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["stills", "travel", "check"])
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    if args.mode == "check":
        folder = ROOT / "Art/Review/Grove/2A"
        check_sheets(folder)
        check_stops(folder / "Travel.mp4", folder)
        return
    OUT.mkdir(parents=True, exist_ok=True)
    if args.mode == "stills":
        stills()
        check_sheets(OUT)
    else:
        travel()


if __name__ == "__main__":
    main()
