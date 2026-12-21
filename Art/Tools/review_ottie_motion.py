"""Build the motion replays and check every decoded pose against its Cycles render."""

import json
import subprocess
import sys
from fractions import Fraction
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

FFMPEG = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
SIDE = 192
COLOR = "color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709"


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


def pixels(image, rows, cols):
    size = f"{cols * SIDE}:{rows * SIDE}"
    args = [
        "-i",
        str(image),
        "-vf",
        f"scale={size}:flags=lanczos,format=rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    data = subprocess.check_output(FFMPEG + args)
    return np.frombuffer(data, np.uint8).reshape(rows * SIDE, cols * SIDE, 3)


class Replay:
    """One real-time pass, followed by four times its length in replays."""

    def __init__(self, name, hero, start, end, keys, *, webp_all_keyframes=False):
        self.name = name
        self.hero = hero
        self.quick = False
        self.webp_all_keyframes = webp_all_keyframes
        self.work = Path(__file__).resolve().parents[2] / ".work" / name.lower()
        self.out = self.work / "review"
        self.live = end + 1 - start
        self.half, self.quarter = self.live * 2, self.live * 4
        self.total = self.live + self.quarter
        self.indices = [(frame - start) * 4 for frame in keys]
        if self.live % 2 or any(
            k != int(k) or not 0 <= k < self.quarter for k in self.indices
        ):
            raise ValueError(
                "Use an even number of playback frames and poses on the quarter frames."
            )

    def source(self, shot, rate=60):
        return [
            "-framerate",
            str(rate),
            "-start_number",
            "1",
            "-i",
            str(self.work / shot / "%04d.png"),
        ]

    def encode(self, movie, contacts):
        # Full renders include the subframes. For a quick review, hold each
        # native frame two or four times, then sample the live pass as usual.
        rate = (15 if contacts else 30) if self.quick else 60
        if contacts:
            inputs = self.source("profile", rate) + self.source("chase", rate)
            sequence = (
                "[0:v][1:v]hstack,fps=60,split[real][slow];"
                "[real]select='not(mod(n,4))',setpts=N[live];"
                "[live][slow]concat=n=2:v=1:a=0"
            )
        else:
            inputs = self.source(self.hero, rate) + self.source("front", rate)
            sequence = (
                "[0:v]fps=60,split[real][slow];[1:v]fps=60[front];"
                "[real]select='not(mod(n,2))',setpts=N[live];"
                "[live][front][slow]concat=n=3:v=1:a=0"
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

    def compare(self, decoded, shot, expected, webp=False):
        """Every decoded frame must be closer to its own source than either neighbor."""
        ref = frames(self.source(shot), png=True, webp=webp)
        contacts = shot in ("profile", "chase")
        count = self.quarter if contacts else self.half
        if self.quick:
            count = self.live
            expected = np.asarray(expected) // (4 if contacts else 2)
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

    def loop(self):
        """Make a small, repeating 30 fps preview for the project page."""
        movie = self.out / f"{self.name}-loop.webp"
        # WebP timestamps are integral milliseconds. Round accumulated time to
        # avoid shortening the loop by using a fixed 33 ms per image.
        times = [round(1000 * i / 30) for i in range(self.live // 2 + 1)]
        with TemporaryDirectory(dir=self.work) as folder:
            step = 2 if self.quick else 4
            vf = f"select='not(mod(n,{step}))',scale=480:480:flags=lanczos"
            subprocess.run(
                FFMPEG
                + self.source(self.hero)
                + ["-vf", vf, "-fps_mode", "passthrough", f"{folder}/%04d.png"],
                check=True,
            )
            cmd = ["img2webp", "-loop", "0"]
            if self.webp_all_keyframes:
                # An orbit changes the light across the whole backdrop. Reusing
                # patches from earlier frames leaves the old gradient behind.
                cmd.extend(["-kmin", "0", "-kmax", "1"])
            cmd.extend(["-sharp_yuv", "-lossy", "-q", "91", "-m", "6"])
            for i, (start, end) in enumerate(pairwise(times), 1):
                cmd.extend(["-d", str(end - start), f"{folder}/{i:04d}.png"])
            subprocess.run(cmd + ["-o", movie], check=True)
        data = probe(movie)
        (stream,) = data["streams"]
        if (stream["width"], stream["height"], stream["time_base"]) != (
            480,
            480,
            "1/1000",
        ):
            raise ValueError(stream)
        if [(f["best_effort_timestamp"], f["duration"]) for f in data["frames"]] != [
            (a, b - a) for a, b in pairwise(times)
        ]:
            raise ValueError("Unexpected WebP timing")
        self.compare(
            frames(["-i", str(movie)]), self.hero, range(0, self.half, 4), webp=True
        )

    def verify(self, movie, contacts):
        data = probe(movie)
        (stream,) = data["streams"]
        size = (1792, 896) if contacts else (1280, 1280)
        if self.quick:
            size = (1024, 512) if contacts else (768, 768)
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
            or tick * stream["duration_ts"] != Fraction(self.total, 60)
            or times != [Fraction(i, 60) for i in range(self.total)]
        ):
            raise ValueError(f"Playback timing or frame count in {movie}")
        decoded = frames(["-i", str(movie)], SIDE * 2 if contacts else SIDE)
        if contacts:
            expected = [*range(0, self.quarter, 4), *range(self.quarter)]
            self.compare(decoded[:, :, :SIDE], "profile", expected)
            self.compare(decoded[:, :, SIDE:], "chase", expected)
        else:
            self.compare(
                np.concatenate(
                    (decoded[: self.live], decoded[self.live + self.half :])
                ),
                self.hero,
                [*range(0, self.half, 2), *range(self.half)],
            )
            self.compare(
                decoded[self.live : self.live + self.half], "front", range(self.half)
            )
        print(
            f"{movie.name} | {self.total} timestamps at 60 fps, {size[0]} by {size[1]}"
        )

    def poses(self):
        """Pair the same eight instants in profile and from behind."""
        select = "+".join(f"eq(n,{int(k)})" for k in self.indices)
        graph = (
            f"[0:v][1:v]vstack,select='{select}',"
            f"scale=192:384:flags=lanczos,tile={len(self.indices)}x1"
        )
        subprocess.run(
            FFMPEG
            + self.source("profile")
            + self.source("chase")
            + ["-filter_complex", graph, "-frames:v", "1", "-compression_level", "9"]
            + ["-pred", "mixed", str(self.out / f"{self.name}-poses.png")],
            check=True,
        )

        # Decode the finished sheet and compare each tile to an independently
        # scaled source. Allow for Lanczos filtering across the row boundary.
        sheet = pixels(self.out / f"{self.name}-poses.png", 2, len(self.indices))
        for row, shot in enumerate(("profile", "chase")):
            for col, k in enumerate(self.indices):
                image = self.work / shot / f"{int(k) + 1:04d}.png"
                tile = sheet[
                    row * SIDE : (row + 1) * SIDE, col * SIDE : (col + 1) * SIDE
                ]
                delta = tile.astype(np.float32) - pixels(image, 1, 1)
                if np.sqrt(np.mean(delta**2)) > 1.5:
                    raise ValueError(f"Wrong pose at row {row + 1}, column {col + 1}")
        print(f"{2 * len(self.indices)} poses matched at {SIDE} px")

    def run(self):
        shots = {
            "loop": (self.hero,),
            self.name.lower(): (self.hero, "front"),
            "contacts": ("profile", "chase"),
        }
        args = sys.argv[1:]
        self.quick = args[-1:] == ["--quick"]
        if self.quick:
            args.pop()
        if len(args) != 1 or args[0] not in shots:
            raise ValueError(
                f"Use loop, {self.name.lower()} or contacts, optionally followed by --quick"
            )
        task = args[0]
        contacts = task == "contacts"
        count = self.quarter if contacts else self.half
        if self.quick:
            self.work /= "quick"
            self.out = self.work / "review"
            count = self.live
            if contacts:
                if any(k % 4 for k in self.indices):
                    raise ValueError("Subframe poses need the full contact renders")
                self.indices = [k // 4 for k in self.indices]
        for shot in shots[task]:
            actual = sorted((self.work / shot).glob("*.png"))
            if actual != [self.work / shot / f"{i + 1:04d}.png" for i in range(count)]:
                raise ValueError(f"Expected {count} consecutive renders for {shot}")
        self.out.mkdir(parents=True, exist_ok=True)
        if task == "loop":
            self.loop()
            return
        movie = self.out / (
            f"{self.name}-contacts.mp4" if contacts else f"{self.name}.mp4"
        )
        self.encode(movie, contacts)
        self.verify(movie, contacts)
        if contacts:
            self.poses()
