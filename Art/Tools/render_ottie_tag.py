"""Show the tag in motion, in close-up and against a decelerating floor."""

import sys
from pathlib import Path

import bpy

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_ottie_tag as tag
from build_ottie_run import FPS, SPEED, STRIKE
from render_ottie_motion import marks, render_range
from render_ottie_ready import morning
from render_ottie_rig import detail, render, studio


def ruler():
    """Place a long mark at each footfall. The final pair stays under the soles."""
    steps = [(t, STRIKE) for t in (-36, -24, -12, 0, 10)]
    steps.extend([(21, -0.137), (31, 0.081)])
    hits = [y - tag.ground(t)[0] for t, y in steps]
    ticks = [(y, True) for y in hits]
    for i in range(-9, 12):
        y = STRIKE + 0.4 * i
        if min(abs(y - hit) for hit in hits) > 0.15:
            ticks.append((y, False))
    t = f"min(frame - {tag.TAP}, {tag.STOP})"
    dt = f"max(0, {t} - {tag.BRAKE})"
    return marks(
        tag.TRACK,
        ticks,
        f"({t} - {dt} * {dt} / {2 * (tag.STOP - tag.BRAKE)}) * {SPEED} / {FPS}",
    )


def compose(shot, frame):
    """Use the saved orbit, an eye-level close-up or one of the fixed views."""
    scene = bpy.context.scene
    scene.frame_set(int(frame), subframe=frame % 1)
    if shot == "tag":
        scene.camera = bpy.data.objects[tag.CAMERA]
    else:
        detail(*tag.view(shot, frame - tag.TAP))
    if shot == "tag":
        morning(77)
    elif shot == "front":
        morning(19 if frame - tag.TAP < 32 else 126)


def main():
    shot, _, step, size, samples, work, indices = render_range(tag, "tag")
    if shot == "profile":
        ruler()
    with studio(size, samples):
        for index in indices:
            compose(shot, tag.START + (index - 1) / step)
            render(work / shot / f"{index:04d}.png")


if __name__ == "__main__":
    main()
