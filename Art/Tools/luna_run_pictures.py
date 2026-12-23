"""Contact sheets and motion paths for Luna's Run, with Workbench on the bare rig."""

import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_rig as lr
import luna_run as run

VIEWS = {
    # Camera direction, target and frame size in units.
    "side": ((-1, 0, 0.06), (0, 10, 215), (1000, 560)),
    "front": ((-0.75, -1, 0.16), (0, 0, 225), (900, 640)),
    "rear": ((0, 1, 0.34), (0, 60, 215), (760, 640)),
    "chase": ((-0.55, 1, 0.3), (0, 30, 215), (900, 640)),
}
NEAR, FAR = (0.36, 0.40, 0.56), (0.17, 0.19, 0.33)


def tint():
    """Flat colors that part her two sides. Her left limbs are darker."""
    flat = {"Sclera": (0.95, 0.93, 0.9), "Iris": (0.8, 0.34, 0.03), "Pad": (0.5, 0.3, 0.36),
            "Brow": (0.03, 0.03, 0.06), "Lid rim": (0.02, 0.02, 0.04), "Smile": (0.02, 0.02, 0.04),
            "Nose": (0.2, 0.15, 0.2), "Ear rim": (0.45, 0.47, 0.9), "Claw": (0.1, 0.08, 0.12),
            "Catchlight": (1, 1, 1), "Tear": (0.6, 0.5, 0.45)}  # fmt: skip
    for obj in list(bpy.data.collections["Luna"].all_objects):
        if obj.type != "MESH":
            continue
        if obj.name.startswith("Cornea"):
            obj.hide_render = True
            continue
        n = len(obj.data.vertices)
        color = np.ones((n, 4), np.float32)
        color[:, :3] = next(
            (c for k, c in flat.items() if obj.name.startswith(k)), NEAR
        )
        if obj.name == lr.SKIN:
            p = lr.points_of(obj)
            limb = np.clip((225 - p[:, 2]) / 50, 0, 1) * np.clip(
                (p[:, 0] - 5) / 25, 0, 1
            )
            color[:, :3] += (np.array(FAR) - NEAR) * limb[:, None]
        layer = obj.data.color_attributes.new("Tint", "FLOAT_COLOR", "POINT")
        layer.data.foreach_set("color", color.ravel())
        obj.data.color_attributes.active_color = layer
        obj.data.color_attributes.render_color_index = (
            len(obj.data.color_attributes) - 1
        )


def belt():
    """Bars on the ground that travel with it."""
    points, faces = [], []
    step = run.STEP * run.FRAMES / 10
    for k in range(-14, 15):
        wide = 14 if k % 5 == 0 else 5
        n = len(points)
        y = k * step
        points += [
            (-230, y, -0.4),
            (230, y, -0.4),
            (230, y + wide, -0.4),
            (-230, y + wide, -0.4),
        ]
        faces.append(range(n, n + 4))
    mesh = bpy.data.meshes.new("Run | belt")
    mesh.from_pydata(
        [tuple(c / lr.UNIT for c in p) for p in points], [], [tuple(f) for f in faces]
    )
    obj = bpy.data.objects.new("Run | belt", mesh)
    bpy.context.scene.collection.objects.link(obj)
    layer = mesh.color_attributes.new("Tint", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set(
        "color", np.tile(np.array([0.42, 0.2, 0.12, 1], np.float32), len(points))
    )
    return obj


def studio():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light, shading.color_type = "STUDIO", "VERTEX"
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.show_shadows = True
    shading.shadow_intensity = 0.35
    shading.show_specular_highlight = shading.show_backface_culling = False
    scene.display.render_aa = "5"
    scene.view_settings.view_transform = "Standard"
    scene.world.color = (0.86, 0.72, 0.62)
    shading.background_type = "WORLD"
    for obj in bpy.data.collections["Studio"].objects:
        if obj.type == "MESH":
            obj.hide_render = True
    tint()
    return belt()


def aim(view):
    direction, target, size = VIEWS[view]
    cam = bpy.data.objects.get("Run | camera")
    if cam is None:
        cam = bpy.data.objects.new("Run | camera", bpy.data.cameras.new("Run | camera"))
        bpy.context.scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", size[0] / lr.UNIT
    goal = Vector(target) / lr.UNIT
    cam.location = goal + 6 * Vector(direction).normalized()
    cam.rotation_euler = (goal - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return size


def frames(ground, view, folder, times, width):
    scene = bpy.context.scene
    size = aim(view)
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * size[1] / size[0] / 2) * 2
    scene.render.resolution_percentage = 100
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    made = []
    for k, t in enumerate(times):
        scene.frame_set(int(t) + 1, subframe=t % 1)
        ground.location.y = (t * run.STEP % (run.STEP * run.FRAMES / 2)) / lr.UNIT
        scene.render.filepath = str(folder / f"{view}-{k:03d}.png")
        bpy.ops.render.render(write_still=True)
        made.append(scene.render.filepath)
    return made


def tile(folder, view, count, columns, out):
    """Frames read left to right, then down."""
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-start_number", "0", "-i", f"{folder}/{view}-%03d.png",
         "-vf", f"tile={columns}x{-(-count // columns)}:padding=2", "-frames:v", "1", str(out)],
        check=True,
    )  # fmt: skip


def sheets(
    rig,
    folder,
    views=("side", "front", "rear"),
    times=None,
    columns=5,
    width=480,
    ground=None,
):
    ground = ground or studio()
    folder = Path(folder)
    times = list(range(0, run.FRAMES, 2)) if times is None else times
    for view in views:
        scratch = folder / "frames"
        made = frames(ground, view, scratch, times, width)
        tile(scratch, view, len(times), columns, folder / f"{view}.png")
        for path in made:
            Path(path).unlink()
    return ground


def arcs(rig, ground, folder, view="side", width=1200, near=8):
    """Dots at every frame along the paths of the paws, hips, chest, head and tail."""
    marks = {
        "MCH-Hind ball.R": (0.9, 0.25, 0.1), "MCH-Hind ball.L": (0.55, 0.12, 0.08),
        "MCH-Front ball.R": (0.1, 0.45, 0.9), "MCH-Front ball.L": (0.06, 0.2, 0.5),
        "DEF-Pelvis": (0.95, 0.75, 0.1), "DEF-Chest": (0.1, 0.65, 0.3), "DEF-Head": (0.6, 0.2, 0.7),
        "DEF-Tail 9": (0, 0, 0), "DEF-Tail 5": (0.4, 0.4, 0.4),
    }  # fmt: skip
    points, faces, colors = [], [], []
    aim(view)
    bpy.context.view_layer.update()
    m = np.array(bpy.context.scene.camera.matrix_world)
    right, up, back = m[:3, 0], m[:3, 1], m[:3, 2]
    for t in np.arange(0, run.FRAMES, 0.25):
        bpy.context.scene.frame_set(int(t) + 1, subframe=t % 1)
        for name, color in marks.items():
            c = np.array(rig.pose.bones[name].matrix)[:3, 3] + back * 1.5
            r = (3.4 if t % 1 == 0 else 1.0) / lr.UNIT
            n = len(points)
            points += [
                tuple(c + r * (right * a + up * b))
                for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))
            ]
            faces.append((n, n + 1, n + 2, n + 3))
            colors += [(*color, 1)] * 4
    mesh = bpy.data.meshes.new("Run | arcs")
    mesh.from_pydata(points, [], faces)
    obj = bpy.data.objects.new("Run | arcs", mesh)
    bpy.context.scene.collection.objects.link(obj)
    layer = mesh.color_attributes.new("Tint", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", np.array(colors, np.float32).ravel())
    made = frames(ground, view, Path(folder), [near], width)[0]
    Path(made).replace(Path(folder) / f"arcs-{view}.png")
    bpy.data.objects.remove(obj)


def film(ground, folder, views=("side", "front", "rear"), width=640, loops=8, slow=3):
    """One movie per view: full speed, then a few strides at quarter speed."""
    folder = Path(folder)
    for view in views:
        made = frames(ground, view, folder / "frames", range(run.FRAMES), width)
        n = run.FRAMES
        steps = (
            f"loop=loop={loops + slow - 1}:size={n},settb=expr=1/{run.FPS},"
            f"setpts='if(lt(N,{n * loops}),N,{n * loops}+(N-{n * loops})*4)',fps={run.FPS},format=yuv420p"
        )
        subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-y", "-framerate", str(run.FPS), "-i",
             f"{folder}/frames/{view}-%03d.png", "-vf", steps, "-c:v", "libx264", "-threads", "3",
             "-preset", "fast", "-crf", "17", "-movflags", "+faststart", f"{folder}/{view}.mp4"],
            check=True,
        )  # fmt: skip
        for path in made:
            Path(path).unlink()
