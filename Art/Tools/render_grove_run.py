"""Render the 2F portraits, light test, overhead map, joins or camera pass."""

import argparse
import sys
from math import pi
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import ACTOR, FPS, LANES, LENGTH, SPEED, STOPS, frame
from grove_forest import BEYOND
from grove_obstacles import HAZARDS, SAMPLES
from grove_run import SCENE, WORK, lane_at, show_tests
from render_grove import cycles, render

# The map covers 104 m at 24 pixels per meter, 15 m to each side.
START, SPAN, PPM, WIDE = -8, 104, 24, 30
# Just under the sunbeams and above every obstacle.
CUT = 3.1
JOINS = (16, 32, 48, 64, 80, 96)


def calm():
    """Stop treating faintly glowing plants as lamps. The glow itself still shows.

    Millions of leaf triangles otherwise go into the light tree on every frame,
    which doubles the time of the camera pass.
    """
    for mat in bpy.data.materials:
        mat.cycles.emission_sampling = "NONE"


def above(scene, out):
    """Look straight down on the finished grove, then again below the canopy."""
    for ob in bpy.data.collections[BEYOND].objects:
        if ob.name.startswith("Cloud"):
            ob.hide_render = True
    camera = bpy.data.objects.new("Map", bpy.data.cameras.new("Map"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type, camera.data.sensor_fit = "ORTHO", "HORIZONTAL"
    camera.data.clip_start = 0.01
    camera.data.ortho_scale = SPAN
    camera.rotation_euler = (0, 0, -pi / 2)
    size = scene.render
    size.resolution_x, size.resolution_y = SPAN * PPM, WIDE * PPM
    for name, height in (("Canopy", 30), ("Trail", CUT)):
        camera.location = (0, -(START + SPAN / 2), height)
        render(scene, out / f"map/{name}.png")
    # Travel runs upward on the joins, 128 pixels per meter.
    bpy.data.collections[HAZARDS].hide_render = True
    scene.objects[ACTOR].hide_render = True
    camera.rotation_euler = (0, 0, pi)
    camera.data.ortho_scale = 9
    size.resolution_x, size.resolution_y = 1152, 480
    for s in JOINS:
        camera.location = (0, -s, CUT)
        render(scene, out / f"map/Join-{s:03d}.png")


def main():
    scene = bpy.context.scene
    if not (bpy.app.background and bpy.data.filepath and scene.name == SCENE):
        raise ValueError("Open the 2F grove in a fresh background session.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["portraits", "lanes", "above", "travel"])
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--stops", nargs="+", choices=list(STOPS), default=[*STOPS])
    parser.add_argument("--frames", nargs=2, type=int, metavar=("FIRST", "LAST"))
    parser.add_argument("--step", type=int, default=1)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    cycles(scene)
    out = WORK / "quick" if args.quick else WORK
    scene.cycles.samples = 16 if args.quick else 64
    if args.quick and args.mode != "above":
        scene.render.resolution_percentage = 40
    actor = scene.objects[ACTOR]
    if args.mode == "above":
        above(scene, out)
    elif args.mode == "portraits":
        # The run as it stands, then the clear trail beside the approved images.
        for folder, hidden in (("portraits", False), ("clear", True)):
            bpy.data.collections[HAZARDS].hide_render = hidden
            for name in args.stops:
                scene.frame_set(frame(STOPS[name]))
                render(scene, out / f"{folder}/{name}.png")
    elif args.mode == "lanes":
        show_tests(bpy.context)
        for name in SAMPLES:
            scene.frame_set(frame(STOPS[name]))
            for lane, x in LANES.items():
                actor.location.x = x
                render(scene, out / f"lanes/{name}-{lane}.png")
    else:
        calm()
        first, last = args.frames or (1, frame(LENGTH) - 1)
        if not 1 <= first <= last < frame(LENGTH):
            parser.error("Frames must be in the playback range.")
        scene.render.resolution_x, scene.render.resolution_y = 720, 1280
        if not args.quick:
            scene.cycles.samples = 24
        for f in range(first, last + 1, args.step):
            scene.frame_set(f)
            actor.location.x = lane_at((f - 1) * SPEED / FPS)
            render(scene, out / f"travel/{f:04d}.png")


if __name__ == "__main__":
    main()
