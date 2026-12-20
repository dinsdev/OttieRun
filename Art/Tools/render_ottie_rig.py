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
    "Stride": (-61, 4),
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


# One test per cut, or consecutive tests that meet at neutral. Each segment
# is (pose, incoming frames, hold, release). All poses use the saved rig.
SHOTS = (
    ((151, 8), (("Look back", 28, 10, 0),)),
    ((-18, 5), (("Reach", 26, 6, 17),)),
    ((-73, 4), (("Push", 16, 6, 8),)),
    ((-63, 4), (("Stride", 21, 10, 0),)),
    ((15, 6), (("Tuck", 15, 5, 13), ("Plant", 8, 4, 11))),
    ((179, 12), (("Bank", 24, 6, 17),)),
    ((60, 4), (("Slide", 22, 8, 0),)),
    ((4, 4), (("Blink", 5, 1, 5), ("Wink", 15, 8, 14))),
)
SHEET = ("Reach", "Look back", "Stride", "Tuck", "Bank", "Slide")


def sweep(probes):
    def ease(t):
        return t * t * (3 - 2 * t)

    for name, up, hold, down in probes:
        for frame in range(up):
            yield name, ease(frame / (up - 1))
        for _ in range(hold):
            yield name, 1.0
        for frame in range(down):
            yield name, ease((down - frame - 1) / down)


def frame_shot(angles, probes):
    rig = bpy.data.objects[RIG]
    first = probes[0][0]
    if first == "Blink":
        detail(*angles, (0, -0.05, 0.869), 0.858)
    elif first == "Reach":
        detail(*angles, (0, -0.05, 0.78), 1.037)
    else:
        points = []
        for name, *_ in probes:
            for t in np.linspace(0, 1, 9):
                test_pose(rig, name, float(t))
                points.append(vertices())
        camera(*angles, points, 1.14)
    bpy.context.view_layer.update()


def render_reel(folder, proof=False):
    from shutil import copyfile

    rig = bpy.data.objects[RIG]
    folder.mkdir(exist_ok=True, parents=True)
    index = 0
    with studio(416 if proof else 1024, 8 if proof else 24):
        for angles, probes in SHOTS:
            frame_shot(angles, probes)
            last = None
            for frame, (name, amount) in enumerate(sweep(probes)):
                if proof and frame % 5:
                    continue
                index += 1
                current = folder / f"{index:04d}.png"
                if (name, amount) == last:
                    copyfile(folder / f"{index - 1:04d}.png", current)
                else:
                    test_pose(rig, name, amount)
                    render(current)
                last = name, amount
    print(f"Wrote {index} frames to {folder}")


def run():
    if not bpy.app.background or RIG not in bpy.data.objects:
        raise ValueError("Render from the rigged file in background.")
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if not args or any(a not in {"sheet", "proof", "reel"} for a in args):
        raise ValueError("Use -- sheet, -- proof or -- reel.")
    if "sheet" in args:
        with studio(1024, 48):
            for name in SHEET:
                still(name, WORK / "sheet", True)
    for name in ("proof", "reel"):
        if name in args:
            render_reel(WORK / name, proof=name == "proof")


if __name__ == "__main__":
    run()
