"""Render Idle into Ready. Effects on the studio are local to this process."""

import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_dodge import isolate_ready
from build_ottie_jump import isolate_dodge
from build_ottie_ready import CAMERAS, END, FPS, START, WORK
from build_ottie_run import CAMERAS as RUN_CAMERAS
from build_ottie_slide import isolate_jump
from render_ottie_rig import render, studio


def morning(azimuth):
    """Warm edge light like the Storybook turnaround. No changes to the coat."""
    scene = bpy.context.scene
    a = radians(-azimuth)

    def softbox(name, location, watts, size, color):
        lamp = bpy.data.objects["Softbox | " + name]
        x, y, z = location
        lamp.location = (x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z)
        lamp.rotation_euler = (
            (Vector((0, 0, 0.7)) - lamp.location).to_track_quat("-Z", "Y").to_euler()
        )
        lamp.data.energy, lamp.data.size, lamp.data.color = watts, size, color

    softbox("window", (-1.6, -2.27, 2.57), 168, 1.9, (0.86, 0.91, 1))
    softbox("bounce", (1.9, -1.77, 1.63), 133, 1.62, (1, 0.79, 0.57))
    softbox("sun", (1.1, 1.87, 2.1), 416, 1.04, (1, 0.58, 0.27))
    softbox("edge", (-1.71, 1.38, 2.4), 280, 1.05, (1, 0.69, 0.43))
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.31
    floor = bpy.data.materials["Studio | chalk"].node_tree.nodes
    mat = floor["Principled BSDF"].inputs
    mat["Base Color"].default_value = (0.63, 0.469, 0.325, 1)
    mat["Emission Color"].default_value = (1, 0.657, 0.41, 1)
    fall = floor["Map Range"].inputs
    fall["To Min"].default_value = 0.31
    fall["To Max"].default_value = 1.24
    fall["From Max"].default_value = 5.1


def main():
    isolate_jump()
    isolate_dodge()
    isolate_ready()
    scene = bpy.context.scene
    if not bpy.app.background or (
        scene.frame_preview_start,
        scene.frame_preview_end,
        scene.render.fps / scene.render.fps_base,
    ) != (START["Idle"], END, FPS):
        raise ValueError("Open the saved Idle and Ready preview in background.")
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(args) not in (1, 3) or args[0] not in ("story", "profile", "chase"):
        raise ValueError(
            "Use -- story, profile or chase, optionally followed by first and last scene frame."
        )
    shot = args[0]
    first, last = map(int, args[1:]) if len(args) == 3 else (START["Idle"], END)
    if not START["Idle"] <= first <= last <= END:
        raise ValueError("Frame range outside Idle and Ready.")
    story = shot == "story"
    if not story:
        scene.timeline_markers.clear()
    size, samples = (1200, 36) if story else (576, 16)
    with studio(size, samples):
        if not story:
            scene.camera = bpy.data.objects[RUN_CAMERAS[1 if shot == "profile" else 2]]
        for f in range(first, last + 1):
            scene.frame_set(f)
            if story:
                ready = f >= START["Ready"]
                if scene.camera.name != CAMERAS[int(ready)]:
                    raise ValueError(f"Wrong camera at {f}")
                if f == first or f == START["Ready"]:
                    morning(46 if ready else -21)
            render(WORK / shot / f"{f:04d}.png")


if __name__ == "__main__":
    main()
