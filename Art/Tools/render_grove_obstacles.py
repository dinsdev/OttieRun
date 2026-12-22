"""Render the 2E lane views, or plain studies of each obstacle, from the saved scene."""

import argparse
import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import ACTOR, LANES, STOPS, frame
from grove_obstacles import (
    HAZARDS,
    LIBRARY,
    MIXED,
    OBSTACLES,
    SAMPLES,
    SCENE,
    WORK,
)
from render_grove import cycles, render

ANGLES = {"Player": (0, 4), "Side": (90, 4), "Above": (32, 24)}


def studies(scene, out, args):
    """Each source on a plain floor, from the same distance and lens."""
    room = bpy.data.scenes[LIBRARY]
    bpy.context.window.scene = room
    room.render.engine = "CYCLES"
    cycles(room)
    room.cycles.samples = 24 if args.quick else 96
    room.cycles.use_denoising = True
    room.view_settings.view_transform = scene.view_settings.view_transform
    room.view_settings.look = scene.view_settings.look
    room.render.resolution_x = room.render.resolution_y = 360 if args.quick else 720
    air = bpy.data.worlds.new("Study light")
    air.color = (0.36, 0.42, 0.40)
    room.world = air
    floor = bpy.data.meshes.new("Study floor")
    floor.from_pydata(
        [(-90, -90, 0), (90, -90, 0), (90, 90, 0), (-90, 90, 0)], [], [(0, 1, 2, 3)]
    )
    paint = bpy.data.materials.new("Study floor")
    paint.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (
        0.2,
        0.27,
        0.23,
        1,
    )
    floor.materials.append(paint)
    room.collection.objects.link(bpy.data.objects.new("Study floor", floor))
    sun = bpy.data.objects.new("Study sun", bpy.data.lights.new("Study sun", "SUN"))
    sun.data.energy, sun.data.angle = 3, 0.12
    sun.rotation_euler = (radians(-45), radians(25), 0)
    room.collection.objects.link(sun)
    eye = bpy.data.objects.new("Study camera", bpy.data.cameras.new("Study camera"))
    eye.data.type, eye.data.ortho_scale = "ORTHO", 3.0
    room.collection.objects.link(eye)
    room.camera = eye
    for name in OBSTACLES:
        for other in OBSTACLES:
            bpy.data.objects[other].hide_render = other != name
        target = bpy.data.objects[name].location + Vector((0, 0, 1.2))
        for view, (turn, lift) in ANGLES.items():
            a, b = radians(turn), radians(lift)
            way = Vector((sin(a) * cos(b), cos(a) * cos(b), sin(b)))
            eye.location = target + 12 * way
            eye.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
            render(room, out / f"studies/{name.split(' | ')[1]}-{view}.png")


def main():
    scene = bpy.context.scene
    if not (bpy.app.background and bpy.data.filepath and scene.name == SCENE):
        raise ValueError("Open the 2E grove in a fresh background session.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["lanes", "studies", "mixed"])
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--stops", nargs="+", choices=SAMPLES, default=SAMPLES)
    parser.add_argument("--lanes", nargs="+", choices=list(LANES), default=[*LANES])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = WORK / "quick" if args.quick else WORK
    if args.mode == "studies":
        studies(scene, out, args)
        return
    cycles(scene)
    scene.cycles.samples = 16 if args.quick else 64
    scene.render.resolution_percentage = 40 if args.quick else 100
    if args.mode == "mixed":
        # Rearrange the same copies in memory. The saved rows stay put.
        for ob, (source, lane, s) in zip(bpy.data.collections[HAZARDS].objects, MIXED):
            ob.data = bpy.data.objects[source].data
            ob.location = (LANES[lane], -s, 0)
        scene.frame_set(frame(STOPS["Glade"]))
        render(scene, out / "Mixed.png")
        return
    for name in args.stops:
        scene.frame_set(frame(STOPS[name]))
        for lane in args.lanes:
            scene.objects[ACTOR].location.x = LANES[lane]
            render(scene, out / f"lanes/{name}-{lane}.png")


if __name__ == "__main__":
    main()
