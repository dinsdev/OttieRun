"""Render studio thumbnails and deformation studies from the rig controls."""

import sys
from contextlib import contextmanager
from math import cos, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from ottie_fur_binding import arr
from ottie_poses import POSES, test_pose
from ottie_rig import RIG

WORK = TOOLS.parents[1] / ".work/rig"
ANGLES = {
    "Rest": (-14, 6),
    "Reach": (-21, 6),
    "Look back": (147, 7),
    "Push": (38, 6),
    "Stride": (-48, 6),
    "Tuck": (18, 7),
    "Plant": (-17, 8),
    "Bank": (176, 13),
    "Slide": (57, 6),
    "Wink": (10, 4),
    "Blink": (-7, 5),
}


def vertices():
    graph = bpy.context.evaluated_depsgraph_get()
    result = []
    for ob in bpy.data.collections["Ottie"].all_objects:
        if ob.type != "MESH":
            continue
        evaluated = ob.evaluated_get(graph)
        world = np.asarray(evaluated.matrix_world)
        result.append(
            arr(evaluated.data.vertices, "co") @ world[:3, :3].T + world[:3, 3]
        )
    return np.concatenate(result)


def camera(azimuth, elevation, frames, margin=1.16):
    """One orthographic framing for a whole shot, including the sweeping tail."""
    cam = bpy.context.scene.camera
    a, b = radians(azimuth), radians(elevation)
    direction = Vector((sin(a) * cos(b), cos(a) * cos(b), -sin(b)))
    orientation = direction.to_track_quat("-Z", "Y")
    cam.rotation_euler = orientation.to_euler()
    # Transform mesh points to camera-local coordinates before fitting.
    rot = np.array(orientation.to_matrix())
    planes = [p @ rot[:, :2] for p in frames]
    low = np.min([p.min(axis=0) for p in planes], axis=0)
    high = np.max([p.max(axis=0) for p in planes], axis=0)
    cam.data.ortho_scale = max(high - low) * margin
    cam.location = orientation @ Vector((*((low + high) / 2), 4))


def detail(azimuth, elevation, center, scale):
    cam = bpy.context.scene.camera
    a, b = radians(azimuth), radians(elevation)
    direction = Vector((sin(a) * cos(b), cos(a) * cos(b), -sin(b)))
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = scale
    cam.location = Vector(center) - 4 * direction


@contextmanager
def studio(size, samples):
    scene = bpy.context.scene
    render = scene.render
    settings = []

    def temporary(obj, prop, value):
        settings.append((obj, prop, getattr(obj, prop)))
        setattr(obj, prop, value)

    source = bpy.data.objects["Portrait"]
    cam = source.copy()
    cam.data = source.data.copy()
    scene.collection.objects.link(cam)
    temporary(scene, "camera", cam)
    temporary(render, "resolution_x", size)
    temporary(render, "resolution_y", size)
    temporary(render, "resolution_percentage", 100)
    temporary(scene.cycles, "samples", samples)
    temporary(render, "use_persistent_data", True)
    temporary(render, "filepath", "")
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        if any(dev.type == "METAL" for dev in prefs.get_devices_for_type("METAL")):
            prefs.compute_device_type = "METAL"
            for dev in prefs.devices:
                dev.use = dev.type == "METAL"
            temporary(scene.cycles, "device", "GPU")
        yield
    finally:
        for obj, prop, value in reversed(settings):
            setattr(obj, prop, value)
        data = cam.data
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.data.cameras.remove(data)


def render(path):
    path.parent.mkdir(exist_ok=True, parents=True)
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def still(name, folder, portrait=False):
    test_pose(bpy.data.objects[RIG], name)
    angles = ANGLES[name]
    if name in ("Wink", "Blink"):
        detail(*angles, (0, -0.05, 0.875), 0.824)
    elif name == "Reach" and portrait:
        detail(*angles, (0, -0.04, 0.824), 0.91)
    else:
        camera(*angles, [vertices()], 1.14)
    render(folder / (name + ".png"))


def thumbnails(rig, folder):
    with studio(320, 12):
        for name in POSES:
            still(name, folder, True)
    test_pose(rig, "Rest")


if __name__ == "__main__":
    thumbnails(bpy.data.objects[RIG], WORK / "thumbnails")
