"""Draw the frames of Luna's film. Finished frames are kept, so it can resume.

    blender --factory-startup -b ANIMATION --python-exit-code 1 -P render_luna_film.py -- [SHOTS]

SHOTS is a list such as `Idle,Side`, or everything when left out. Options:
    --every 5       draw every fifth frame
    --samples 24    samples per pixel
    --height 900    picture height, always 16 by 9
    --folder NAME   where the frames go inside .work/luna/film
Nothing is saved to the animation file. `review_luna_film.py` joins the frames.
"""

import argparse
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna
import luna_rig as lr

FPS, SPEED = 60, 8.0  # Frames per second, and the run in meters per second.
STRIDE = 30  # Frames in a stride.
PATCH = STRIDE * SPEED / FPS  # The ground repeats after one stride.
LENS = 85
SHADE = (0.80, 0.78, 0.78, 1)  # Each streak darkens the floor under it.

# action, camera, aim (meters), first frame, last frame, step.
SHOTS = {
    "Idle": ("Idle", (-2.75, -4.45, 0.95), (0.0, 0.02, 0.535), 1, 360, 1),
    "Face": ("Idle", (-1.15, -4.10, 0.98), (0.0, -0.22, 0.80), 56, 330, 1),
    "Front": ("Run", (-3.30, -4.55, 0.85), (0.0, 0.05, 0.50), 1, 30, 1),
    "Side": ("Run", (-6.50, -1.05, 0.62), (0.0, 0.10, 0.48), 1, 30, 1),
    "Chase": ("Run", (0.20, 6.00, 1.75), (0.0, -0.05, 0.47), 1, 30, 1),
    "Slow": ("Run", (-4.70, -2.35, 0.42), (0.0, 0.08, 0.48), 1, 30.99, 0.25),
}


# From behind, the two back lights sit beside the camera and wash her back out.
BACK_LIGHTS, BEHIND = ("Softbox | sun", "Softbox | edge"), 0.65


def ground():
    """Soft streaks that slide past her, so the run covers ground.

    They are stretched along the travel because short marks at this speed
    would strobe. The pattern repeats every stride and so hides the loop.
    """
    rng = np.random.default_rng(5)
    verts, faces = [], []
    ring = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    for _ in range(150):
        x, y = rng.uniform(-6, 6), rng.uniform(0, PATCH)
        long, wide = rng.uniform(0.25, 0.60), rng.uniform(0.003, 0.007)
        for k in range(-2, 1):
            start = len(verts)
            verts += [
                (x + wide * np.cos(a), y + k * PATCH + long * np.sin(a), 0.0002)
                for a in ring
            ]
            faces.append(range(start, start + len(ring)))
    mesh = bpy.data.meshes.new("Film | ground")
    mesh.from_pydata(verts, [], [tuple(f) for f in faces])
    paint = bpy.data.materials.new("Film | ground")
    paint.use_nodes = True
    nodes, links = paint.node_tree.nodes, paint.node_tree.links
    nodes.clear()
    tint = nodes.new("ShaderNodeBsdfTransparent")
    tint.inputs["Color"].default_value = SHADE
    links.new(tint.outputs[0], nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    mesh.materials.append(paint)
    obj = bpy.data.objects.new("Film | ground", mesh)
    bpy.data.collections["Studio"].objects.link(obj)
    return obj


def backdrop():
    """A round studio wall that melts into the floor from every camera.

    Only the camera sees it, so the light on her stays as approved.
    """
    turns = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    bend = np.linspace(0, np.pi / 2, 24)
    out = np.concatenate([[8.0], 8.0 + 9 * np.sin(bend), [17.0]])
    up = np.concatenate([[0.0001], 0.0001 + 9 * (1 - np.cos(bend)), [30.0]])
    verts = [
        (r * np.cos(a), r * np.sin(a), z)
        for r, z in zip(out, up, strict=True)
        for a in turns
    ]
    n = len(turns)
    faces = [
        (k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
        for k in range(len(out) - 1)
        for i in range(n)
    ]
    mesh = bpy.data.meshes.new("Film | backdrop")
    mesh.from_pydata(verts, [], faces)
    mesh.shade_smooth()
    mesh.materials.append(bpy.data.objects["Studio floor"].data.materials[0])
    obj = bpy.data.objects.new("Film | backdrop", mesh)
    bpy.data.collections["Studio"].objects.link(obj)
    for ray in ("diffuse", "glossy", "transmission", "shadow", "volume_scatter"):
        setattr(obj, f"visible_{ray}", False)


def options(shots=SHOTS):
    parser = argparse.ArgumentParser(prog="render_luna_film.py")
    parser.add_argument("shots", nargs="?", default=",".join(shots))
    parser.add_argument("--every", type=int, default=1)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--folder", default="frames")
    given = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    return parser.parse_args(given)


def main():
    args = options()
    scene, rig = bpy.context.scene, bpy.data.objects[lr.RIG]
    luna.gpu()
    render = scene.render
    render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.max_bounces = args.samples, 8
    render.resolution_x, render.resolution_y = args.height * 16 // 9, args.height
    render.resolution_percentage = 100
    render.image_settings.file_format = "PNG"
    eye = bpy.data.objects.new("Film", bpy.data.cameras.new("Film"))
    bpy.data.collections["Studio"].objects.link(eye)
    eye.data.lens, eye.data.clip_end = LENS, 300
    backdrop()
    scene.camera, marks = eye, ground()
    power = {name: bpy.data.objects[name].data.energy for name in BACK_LIGHTS}
    for shot in args.shots.split(","):
        for name in BACK_LIGHTS:
            dim = BEHIND if shot == "Chase" else 1
            bpy.data.objects[name].data.energy = power[name] * dim
        action, place, aim, first, last, step = SHOTS[shot]
        rig.animation_data.action = bpy.data.actions[action]
        rig.animation_data.action_slot = bpy.data.actions[action].slots[0]
        marks.hide_render = action != "Run"
        eye.location = place
        eye.rotation_euler = (
            (Vector(aim) - eye.location).to_track_quat("-Z", "Y").to_euler()
        )
        out = luna.WORK / "film" / args.folder / shot
        out.mkdir(parents=True, exist_ok=True)
        times = np.arange(first, last + 1e-6, step)
        begin, drawn = time.time(), 0
        for k in range(0, len(times), args.every):
            path = out / f"{k + 1:04d}.png"
            if path.exists():
                continue
            whole = int(times[k])
            scene.frame_set(whole, subframe=float(times[k] - whole))
            marks.location.y = ((times[k] - 1) * SPEED / FPS) % PATCH
            # A stopped render must not leave half a picture behind.
            render.filepath = str(path.with_suffix(".part.png"))
            bpy.ops.render.render(write_still=True)
            Path(render.filepath).rename(path)
            drawn += 1
        if drawn:
            print(f"{shot}: {drawn} frames, {(time.time() - begin) / drawn:.1f} s each")


if __name__ == "__main__":
    main()
