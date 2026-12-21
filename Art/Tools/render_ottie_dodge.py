"""Wide studio views at half-frame intervals and two fixed contact views."""

import sys
from pathlib import Path

import bpy

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_dodge import CAMERA, END, FPS, GROUND, START, WORK
from build_ottie_jump import isolate_dodge
from build_ottie_run import BELT, CAMERAS
from build_ottie_slide import isolate_jump
from render_ottie_ready import morning
from render_ottie_rig import detail, render, studio


def wide(shot, offset):
    """Follow some of the lateral travel in front. Lock both lanes from behind."""
    if shot == "lanes":
        detail(180, 14, (offset, 0, 0.604), 3.68)
    else:
        detail(0, 6, (0.62 * offset, 0, 0.598), 3.08)


def main():
    isolate_jump()
    isolate_dodge()
    scene = bpy.context.scene
    if not bpy.app.background or (
        scene.frame_preview_start,
        scene.frame_preview_end,
        scene.render.fps / scene.render.fps_base,
        scene.camera.name,
    ) != (START, END, FPS, CAMERA):
        raise ValueError("Open the saved dodge review in a fresh background session.")
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(args) not in (1, 3) or args[0] not in ("lanes", "front", "profile", "chase"):
        raise ValueError(
            "Use -- lanes, front, profile or chase, optionally followed by first and last output index."
        )
    shot = args[0]
    double = shot in ("lanes", "front")
    step = 2 if double else 1
    count = (END + 1 - START) * step
    first, last = map(int, args[1:]) if len(args) == 3 else (1, count)
    if not 1 <= first <= last <= count:
        raise ValueError(f"Expected output indices in 1..{count}")
    scene.timeline_markers.clear()
    marks = bpy.data.objects[GROUND]
    marks.driver_remove("hide_render")
    marks.hide_render = shot != "lanes"
    if shot == "profile":
        # A side elevation collapses the two lanes. Show a single ruler.
        belt = bpy.data.objects[BELT]
        belt.hide_render = False
        belt.driver_remove("location", 1)
    size, samples = (960, 32) if double else (800, 24)
    with studio(size, samples):
        if double:
            scene.render.resolution_x = 2 * size
            morning(164 if shot == "lanes" else 0)
        else:
            scene.camera = bpy.data.objects[CAMERAS[1 if shot == "profile" else 2]]
        for i in range(first, last + 1):
            t = (i - 1) / step
            scene.frame_set(START + int(t), subframe=t % 1)
            if double:
                wide(shot, 1 + marks.location.x)
            if shot == "profile":
                belt.location.y = marks.location.y
            render(WORK / shot / f"{i:04d}.png")


if __name__ == "__main__":
    main()
