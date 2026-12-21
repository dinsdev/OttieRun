"""Cut the eleven Phase 1 actions together at their original 60 fps."""

import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np
from review_ottie_motion import COLOR, FFMPEG, SIDE, frames, probe

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / "Art/Review/Ottie"
MOVIE = ROOT / ".work/tag/review/Phase-1.mp4"

# Follow part of each lane change, leaving room for the lateral push to read.
# Centers of the crossings are 31.5 and 91.5 frames into the wide rear shot.
LEFT = "clip((n-24.5)/14,0,1)"
RIGHT = "clip((n-84.5)/14,0,1)"
LANES = f"crop=960:960:x='480+420*cos(PI*({LEFT}+{RIGHT}))':y=0,"
CHASE = "crop=ih:ih:iw-ih:0,"

# Movie, zero-based first frame, length and optional reframing.
# Run.mp4 opens on Run 9. Start on the left heel and cut to Dodge on Run 13.
# The right dodge finishes on Run 7, where the jump preview starts. After
# Recovery the rear shot takes Run 1 through 6 plus two complete strides.
CUTS = (
    ("Idle-Ready", 0, 480, ""),
    ("Run", 16, 60, ""),
    ("Dodge", 0, 114, LANES),
    ("Jump", 0, 106, ""),
    ("Slide", 0, 96, ""),
    ("Trip", 0, 90, ""),
    ("Run-contacts", 0, 54, CHASE),
    ("Tag", 0, 180, ""),
)


def encode():
    sources = []
    graph = []
    labels = []
    for i, (name, start, count, crop) in enumerate(CUTS):
        sources.extend(["-threads", "2", "-i", str(REVIEW / f"{name}.mp4")])
        labels.append(f"[p{i}]")
        graph.append(
            f"[{i}:v]trim=start_frame={start}:end_frame={start + count},"
            f"settb=1/60,setpts=N,{crop}scale=1024:1024:flags=lanczos,setsar=1[p{i}]"
        )
    graph.append(
        "".join(labels)
        + f"concat=n={len(CUTS)}:v=1:a=0,settb=1/60,setpts=N,fps=60,"
        + f"format=yuv420p,setparams=range=limited:{COLOR}"
    )
    MOVIE.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        FFMPEG
        + sources
        + ["-filter_complex_threads", "2", "-filter_complex", ";".join(graph)]
        + ["-c:v", "libx264", "-threads", "3", "-preset", "slow", "-crf", "14"]
        + [
            "-color_primaries",
            "bt709",
            "-colorspace",
            "bt709",
            "-color_trc",
            "iec61966-2-1",
        ]
        + ["-movflags", "+faststart", "-an", str(MOVIE)],
        check=True,
    )


def verify():
    """Check timestamps and match the finished edit to each source separately."""
    data = probe(MOVIE)
    (stream,) = data["streams"]
    total = sum(c[2] for c in CUTS)
    tick = Fraction(stream["time_base"])
    if (
        (stream["width"], stream["height"]) != (1024, 1024)
        or Fraction(stream["avg_frame_rate"]) != 60
        or tick * stream["duration_ts"] != Fraction(total, 60)
        or [tick * f["best_effort_timestamp"] for f in data["frames"]]
        != [Fraction(i, 60) for i in range(total)]
    ):
        raise ValueError(f"Unexpected size or timing in {MOVIE}")
    reel = frames(["-i", str(MOVIE)])
    cursor = 0
    for name, start, count, crop in CUTS:
        vf = (
            f"select='between(n,{start},{start + count - 1})',{crop}"
            f"scale={SIDE}:{SIDE}:flags=area:in_range=tv:out_range=full,format=gray"
        )
        raw = subprocess.check_output(
            FFMPEG
            + ["-threads", "2", "-i", str(REVIEW / f"{name}.mp4")]
            + ["-vf", vf, "-frames:v", str(count), "-fps_mode", "passthrough"]
            + ["-f", "rawvideo", "-"]
        )
        ref = np.frombuffer(raw, np.uint8).reshape(count, SIDE, SIDE)
        actual = reel[cursor : cursor + count].astype(np.float32)
        rms = np.sqrt(np.mean((actual - ref) ** 2, axis=(1, 2)))
        if rms.max() > 1.5:
            raise ValueError(f"{name} at {start + rms.argmax()} off by {rms.max():.4f}")
        print(
            f"{name} at {cursor / 60:.3f} s | {count} frames, peak RMS {rms.max():.4f}"
        )
        cursor += count
    print(f"{MOVIE.name} | {total} frames at 60 fps, 1024 by 1024")


if __name__ == "__main__":
    encode()
    verify()
