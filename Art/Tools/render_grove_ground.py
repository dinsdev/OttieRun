"""Render the 2B phone views or isolate the ground for the measured studies."""

import argparse
import sys
from math import pi
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import ACTOR, LANES, STOPS, frame
from grove_ground import TILES, TRAIL, VERGE, WORK
from render_grove import cycles, render


def portraits(scene, out, quick):
    scene.cycles.samples = 8 if quick else 48
    scene.render.resolution_percentage = 30 if quick else 100
    for shot, distance in STOPS.items():
        scene.frame_set(frame(distance))
        render(scene, out / f"{shot}.png")
    scene.frame_set(frame(STOPS["Daylight"]))
    for lane, x in LANES.items():
        if x:
            scene.objects[ACTOR].location.x = x
            render(scene, out / f"Daylight-{lane}.png")


def terrain(scene, out, quick):
    """Only in this process, take the blockout and all local fills off the ground."""
    ground = {
        *bpy.data.collections[TRAIL].objects,
        *bpy.data.collections[VERGE].objects,
    }
    for ob in scene.objects:
        if ob not in ground and ob.name != "Morning sun":
            ob.hide_render = True
    camera = bpy.data.objects.new("Ground study", bpy.data.cameras.new("Study"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.sensor_fit = "HORIZONTAL"
    scene.cycles.samples = 8 if quick else 32
    scene.render.resolution_percentage = 50 if quick else 100

    def shot(name, w, h):
        scene.render.resolution_x, scene.render.resolution_y = w, h
        render(scene, out / f"{name}.png")

    camera.location = (12.4, 1.6, 7.4)
    camera.rotation_euler = (
        (Vector((0, -27, 2.1)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    camera.data.lens = 26
    shot("Hills", 2304, 1080)
    camera.data.type = "ORTHO"
    # Looking straight down. Travel is rightward on the plans and upward on the joins.
    camera.rotation_euler = (0, 0, -pi / 2)
    camera.location = (0, -32, 17)
    camera.data.ortho_scale = 78
    shot("Run", 2496, 960)
    camera.location = (0, -88, 17)
    camera.data.ortho_scale = 208
    shot("Route", 2496, 552)
    camera.rotation_euler = (0, 0, pi)
    camera.data.ortho_scale = 9
    for distance in list(TILES)[1:]:
        camera.location = (0, -distance, 17)
        shot(f"Join-{distance:03}", 1152, 480)


def main():
    scene = bpy.context.scene
    if not (
        bpy.app.background and bpy.data.filepath and scene.name == "Grove | Phase 2B"
    ):
        raise ValueError("Open the 2B ground in a fresh background session.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["portraits", "terrain"])
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    cycles(scene)
    out = WORK / "quick" if args.quick else WORK
    fn = portraits if args.mode == "portraits" else terrain
    fn(scene, out / args.mode, args.quick)


if __name__ == "__main__":
    main()
