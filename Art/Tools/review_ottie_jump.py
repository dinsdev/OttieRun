"""Build the jump replays and check every decoded pose against its Cycles render."""

import json
import subprocess
import sys
from fractions import Fraction
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

WORK = Path(__file__).resolve().parents[2] / ".work/jump"
OUT = WORK / "review"
FFMPEG = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
LIVE = 106  # Frames 627 through 732, before the duplicate closing pose.
HALF, QUARTER = LIVE * 2, LIVE * 4
TOTAL = LIVE + QUARTER
SIDE = 192
COLOR = "color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709"


def source(shot):
    return [
        "-framerate",
        "60",
        "-start_number",
        "1",
        "-i",
        str(WORK / shot / "%04d.png"),
    ]


def encode(movie, contacts):
    # Sample every second or fourth render for full speed, then use all
    # subframes for the replays. Reset timestamps after joining the segments.
    if contacts:
        inputs = source("profile") + source("chase")
        sequence = (
            "[0:v][1:v]hstack,split[real][slow];"
            "[real]select='not(mod(n,4))',setpts=N[live];"
            "[live][slow]concat=n=2:v=1:a=0"
        )
    else:
        inputs = source("leap") + source("front")
        sequence = (
            "[0:v]split[real][slow];"
            "[real]select='not(mod(n,2))',setpts=N[live];"
            "[live][1:v][slow]concat=n=3:v=1:a=0"
        )
    graph = sequence + (
        ",settb=1/60,setpts=N,fps=60,scale=in_range=full:out_range=tv:out_color_matrix=bt709,"
        f"format=yuv420p,setparams=range=limited:{COLOR}"
    )
    subprocess.run(
        FFMPEG
        + inputs
        + ["-filter_complex", graph, "-c:v", "libx264", "-threads", "3"]
        + ["-preset", "slow", "-crf", "15", "-color_primaries", "bt709"]
        + ["-colorspace", "bt709", "-color_trc", "iec61966-2-1"]
        + ["-movflags", "+faststart", "-an", str(movie)],
        check=True,
    )


def frames(args, width=SIDE, png=False, webp=False):
    # Compare luminance in the same matrix and range on both sides of the encode.
    convert = ""
    if png:
        matrix = "bt601" if webp else "bt709"
        if webp:
            convert = "scale=480:480:flags=lanczos,format=rgb24,"
        convert += f"scale=in_range=full:out_range=tv:out_color_matrix={matrix},format=yuv420p,"
    data = subprocess.check_output(
        FFMPEG
        + args
        + [
            "-vf",
            f"{convert}scale={width}:{SIDE}:flags=area:in_range=tv:out_range=full,format=gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(data, np.uint8).reshape(-1, SIDE, width)


def compare(decoded, shot, expected, webp=False):
    """Every decoded frame must be closer to its own source than either neighbor."""
    ref = frames(source(shot), png=True, webp=webp)
    count = QUARTER if shot in ("profile", "chase") else HALF
    if len(ref) != count or len(decoded) != len(expected):
        raise ValueError("Image count for " + shot)
    worst = 0
    for i, (frame, k) in enumerate(zip(decoded, expected)):
        diff = frame.astype(np.float32) - ref[[k - 1, k, (k + 1) % count]]
        prev, current, following = np.sqrt(np.mean(diff * diff, axis=(1, 2)))
        if current > 1.5 or current >= min(prev, following):
            raise ValueError(
                f"{shot} replay index {i} differs from source {k + 1} by {current:.3f} or is out of order"
            )
        worst = max(worst, current)
    print(
        f"{shot} | {len(decoded)} frames in order, peak RMS {worst:.4f} of 255 at {SIDE} px"
    )


def probe(movie):
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                (
                    "stream=width,height,time_base,duration_ts,avg_frame_rate,codec_name,"
                    "color_range,color_transfer,color_primaries,color_space,pix_fmt:"
                    "frame=best_effort_timestamp,duration"
                ),
                "-of",
                "json",
                str(movie),
            ]
        )
    )


def loop():
    """Make a small, repeating 30 fps preview for the project page."""
    movie = OUT / "Jump-loop.webp"
    # WebP timestamps are integral milliseconds. Round accumulated time to
    # avoid shortening a 53-frame loop by using a fixed 33 ms per image.
    times = [round(1000 * i / 30) for i in range(LIVE // 2 + 1)]
    with TemporaryDirectory(dir=WORK) as folder:
        vf = "select='not(mod(n,4))',scale=480:480:flags=lanczos"
        subprocess.run(
            FFMPEG
            + source("leap")
            + ["-vf", vf, "-fps_mode", "passthrough", f"{folder}/%04d.png"],
            check=True,
        )
        cmd = ["img2webp", "-loop", "0", "-sharp_yuv", "-lossy", "-q", "91", "-m", "6"]
        for i, (start, end) in enumerate(pairwise(times), 1):
            cmd.extend(["-d", str(end - start), f"{folder}/{i:04d}.png"])
        subprocess.run(cmd + ["-o", movie], check=True)
    data = probe(movie)
    (stream,) = data["streams"]
    if (stream["width"], stream["height"], stream["time_base"]) != (480, 480, "1/1000"):
        raise ValueError(stream)
    if [(f["best_effort_timestamp"], f["duration"]) for f in data["frames"]] != [
        (a, b - a) for a, b in pairwise(times)
    ]:
        raise ValueError("Unexpected WebP timing")
    compare(frames(["-i", str(movie)]), "leap", range(0, HALF, 4), webp=True)


def verify(movie, contacts):
    data = probe(movie)
    (stream,) = data["streams"]
    size = (1792, 896) if contacts else (1280, 1280)
    if (stream["width"], stream["height"]) != size or (
        stream["codec_name"],
        stream["color_range"],
        stream["color_transfer"],
        stream["color_primaries"],
        stream["color_space"],
        stream["pix_fmt"],
    ) != ("h264", "tv", "iec61966-2-1", "bt709", "bt709", "yuv420p"):
        raise ValueError(stream)
    tick = Fraction(stream["time_base"])
    times = [tick * f["best_effort_timestamp"] for f in data["frames"]]
    if (
        Fraction(stream["avg_frame_rate"]) != 60
        or tick * stream["duration_ts"] != Fraction(TOTAL, 60)
        or times != [Fraction(i, 60) for i in range(TOTAL)]
    ):
        raise ValueError(f"Playback timing or frame count in {movie}")
    decoded = frames(["-i", str(movie)], SIDE * 2 if contacts else SIDE)
    if contacts:
        expected = [*range(0, QUARTER, 4), *range(QUARTER)]
        compare(decoded[:, :, :SIDE], "profile", expected)
        compare(decoded[:, :, SIDE:], "chase", expected)
    else:
        compare(
            np.concatenate((decoded[:LIVE], decoded[LIVE + HALF :])),
            "leap",
            [*range(0, HALF, 2), *range(HALF)],
        )
        compare(decoded[LIVE : LIVE + HALF], "front", range(HALF))
    print(f"{movie.name} | {TOTAL} timestamps at 60 fps, {size[0]} by {size[1]}")


def poses():
    """Pair the same eight instants in profile and from behind."""
    keys = (657, 660, 669, 681.5, 695, 703, 705, 710)
    select = "+".join(f"eq(n,{int((frame - 627) * 4)})" for frame in keys)
    graph = (
        f"[0:v][1:v]vstack,select='{select}',"
        f"scale=192:384:flags=lanczos,tile={len(keys)}x1"
    )
    subprocess.run(
        FFMPEG
        + source("profile")
        + source("chase")
        + ["-filter_complex", graph, "-frames:v", "1", "-compression_level", "9"]
        + ["-pred", "mixed", str(OUT / "Jump-poses.png")],
        check=True,
    )


def main():
    shots = {
        "loop": ("leap",),
        "jump": ("leap", "front"),
        "contacts": ("profile", "chase"),
    }
    if len(sys.argv) != 2 or sys.argv[1] not in shots:
        raise ValueError("Use loop, jump or contacts")
    task = sys.argv[1]
    contacts = task == "contacts"
    for shot in shots[task]:
        count = QUARTER if contacts else HALF
        actual = sorted((WORK / shot).glob("*.png"))
        if actual != [WORK / shot / f"{i + 1:04d}.png" for i in range(count)]:
            raise ValueError(f"Expected {count} consecutive renders for {shot}")
    OUT.mkdir(parents=True, exist_ok=True)
    if task == "loop":
        loop()
        return
    movie = OUT / ("Jump-contacts.mp4" if contacts else "Jump.mp4")
    encode(movie, contacts)
    verify(movie, contacts)
    if contacts:
        poses()


if __name__ == "__main__":
    main()
