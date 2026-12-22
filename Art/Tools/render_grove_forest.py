"""Render the 2C phone views, lane comparisons and one tile per library asset."""

import argparse
import json
import sys
from math import radians
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import read_values
from grove import ACTOR, LANES, STOPS, frame
from grove_forest import ASSETS, LIBRARY, SCENE, WORK
from render_grove import cycles, render

TILE = 640


def portraits(scene, out, args):
    scene.cycles.samples = 12 if args.quick else 64
    scene.render.resolution_percentage = 40 if args.quick else 100
    for name in args.stops or STOPS:
        scene.frame_set(frame(STOPS[name]))
        for lane, x in LANES.items():
            # The two dressed samples also need both outside lanes.
            if x and name not in ("Glade", "Cathedral"):
                continue
            if lane not in args.lanes:
                continue
            scene.objects[ACTOR].location.x = x
            label = name if not x else f"{name}-{lane}"
            render(scene, out / f"{label}.png")


def assets(scene, out, args):
    """Isolate each source under the grove's own sun with a plain backdrop."""
    stage = bpy.data.scenes[LIBRARY]
    bpy.context.window.scene = stage
    stage.render.engine = "CYCLES"
    cycles(stage)
    stage.cycles.samples = 12 if args.quick else 32
    stage.cycles.use_denoising = True
    stage.view_settings.view_transform = scene.view_settings.view_transform
    stage.render.resolution_x = stage.render.resolution_y = TILE
    stage.render.image_settings.color_mode = "RGB"
    world = stage.world = bpy.data.worlds.new("Sheet")
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.42, 0.45, 1)
    sun = scene.objects["Morning sun"].copy()
    stage.collection.objects.link(sun)
    sun.rotation_euler = (radians(42), 0, radians(145))
    camera = bpy.data.objects.new("Sheet", bpy.data.cameras.new("Sheet"))
    stage.collection.objects.link(camera)
    stage.camera = camera
    camera.data.type = "ORTHO"
    camera.data.clip_end = 400
    plain = bpy.data.materials.new("Sheet floor")
    plain.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (
        0.10,
        0.19,
        0.20,
        1,
    )
    bpy.ops.mesh.primitive_plane_add(size=600)
    floor = bpy.context.object
    floor.data.materials.append(plain)
    # The same slightly raised front view for every plant.
    view = Vector((0.36, 0.86, 0.34)).normalized()
    camera.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
    # The studio backdrop has no distance haze.
    air = bpy.data.node_groups["Depth | Sunlit air"]
    haze = next(n for n in air.nodes if n.type == "MAP_RANGE")
    haze.inputs["From Min"].default_value = 1e4
    haze.inputs["From Max"].default_value = 2e4
    notes = {}
    for name in args.assets or ASSETS:
        ob = stage.objects[name]
        for other in stage.objects:
            if other.type == "MESH" and other is not floor:
                other.hide_render = other is not ob
        xyz = read_values(ob.data.vertices, "co", 3) + np.array(ob.location)
        xyz = xyz[xyz[:, 2] > ob.location.z - 0.02]
        low, high = xyz.min(axis=0), xyz.max(axis=0)
        frame_ = np.array(camera.rotation_euler.to_matrix())
        flat = xyz @ frame_[:, :2]
        size = np.ptp(flat, axis=0).max() * 1.16
        middle = (flat.min(axis=0) + flat.max(axis=0)) / 2
        target = frame_[:, :2] @ middle
        camera.location = Vector(target) + view * 120
        camera.data.ortho_scale = size
        # Shift along the view so the camera stays above the floor.
        bpy.context.view_layer.update()
        render(stage, out / f"{name.replace(' | ', '-').replace(' ', '-')}.png")
        spot = world_to_camera_view(stage, camera, ob.location)
        notes[name] = {
            "size": [round(float(v), 2) for v in (*(high - low)[:2], high[2])],
            "scale": round(float(size), 4),
            "origin": [round(spot.x, 4), round(1 - spot.y, 4)],
            "triangles": len(ob.data.loop_triangles),
        }
    path = out / "assets.json"
    old = json.loads(path.read_text()) if path.is_file() else {}
    path.write_text(json.dumps(old | notes, indent=1))


def main():
    scene = bpy.context.scene
    if not (bpy.app.background and bpy.data.filepath and scene.name == SCENE):
        raise ValueError("Open the 2C grove in a fresh background session.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["portraits", "assets"])
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--stops", nargs="+", choices=list(STOPS))
    parser.add_argument("--lanes", nargs="+", choices=list(LANES), default=[*LANES])
    parser.add_argument("--assets", nargs="+", choices=ASSETS)
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    cycles(scene)
    out = (WORK / "quick" if args.quick else WORK) / args.mode
    {"portraits": portraits, "assets": assets}[args.mode](scene, out, args)


if __name__ == "__main__":
    main()
