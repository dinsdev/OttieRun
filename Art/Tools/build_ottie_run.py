"""Author the in-place Run on the saved Ottie rig. Output goes to .work/run."""

import sys
from math import cos, radians, sin, tau
from pathlib import Path

import bpy
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot
from mathutils import Euler, Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from ottie_poses import channels, controls, move, turn
from ottie_rig import LEG, RIG, SIDES

WORK = TOOLS.parents[1] / ".work/run"
FPS, FRAMES = 60, 24
SPEED = 8.0
STRIKE = -0.195


def channel(bag, bone, path, index, keys, slopes=None):
    """The artist can edit a single period. Match both handles across the cut."""
    curve = bag.fcurves.new(
        bone.path_from_id() + path, index=index, group_name=bone.name
    )
    curve.auto_smoothing = "NONE"
    if len(keys) == 1:
        curve.keyframe_points.insert(1, next(iter(keys.values())))
        return
    keys = {**keys, FRAMES: keys[0]}
    points = curve.keyframe_points
    points.add(len(keys))
    for key, (t, value) in zip(points, sorted(keys.items())):
        key.co = (1 + t, value)
        key.interpolation = "BEZIER"
        key.handle_left_type = key.handle_right_type = "AUTO_CLAMPED"
    curve.modifiers.new("CYCLES")
    curve.update()
    # The foot travels at belt speed all the way from heel strike to toe off.
    for k, point in enumerate(points):
        t = int(point.co.x - 1) % FRAMES
        if slopes and t in slopes:
            left = points[k - 1].co.x if k else points[-2].co.x - FRAMES
            right = (
                points[k + 1].co.x if k + 1 < len(points) else points[1].co.x + FRAMES
            )
            tangent = Vector((1, slopes[t])) / 3
            point.handle_left_type = point.handle_right_type = "FREE"
            point.handle_left = point.co - tangent * (point.co.x - left)
            point.handle_right = point.co + tangent * (right - point.co.x)
    curve.update()


def legs(bag, pose):
    # Relative to one landing. Hold the ball down through the push, curl the
    # heel up behind, tuck under the hips and show the sole before the catch.
    # Airborne targets are ankle Y and Z in mm, pitch and remaining ball roll.
    flight = (
        (4, 210, 136, 50, 35),
        (5, 234, 181, 76, 26),
        (6, 245, 205, 105, 10),
        (8, 229, 214, 123, 0),
        (10, 158, 215, 97, 0),
        (12, 83, 175, 41, 0),
        (14, 14, 135, 12, 0),
        (16, -70, 130, -4, 0),
        (18, -147, 151, -20, 0),
        (20, -197, 174, -34, 0),
        (22, -232, 151, -32, 0),
        (23, -226, 117, -25, 0),
    )
    ankle = Vector(LEG[2])
    ball = Vector(LEG[3])
    for sign, side in SIDES:
        shift = 0 if sign == 1 else FRAMES // 2
        foot = pose["Foot IK." + side]
        extension = {0: 0, 2: 0, 4: 0.14, 6: 0.17, 8: 0.15, 11: 0.14, 12: 0.1, 20: 0}
        channel(
            bag,
            pose["Body"],
            f'["Extension.{side}"]',
            0,
            {(t + shift) % FRAMES: v for t, v in extension.items()},
        )
        path = {}
        for t, heel, roll in ((0, -14, 0), (1, 0, 0), (2, 0, 9), (3, 0, 34)):
            path[t] = (0, STRIKE + SPEED * t / FPS, 0, 0, radians(heel), radians(roll))
        for t, y, z, pitch, roll in flight:
            # Undo the two nested pivots to place the IK control at the sole.
            pitch, roll = radians(pitch), radians(roll)
            offset = Euler((pitch - roll, 0, 0)).to_matrix() @ ball + Euler(
                (pitch, 0, 0)
            ).to_matrix() @ (ankle - ball)
            spread = 0.028 * sin((t - 3) * tau / 42) ** 2 + 0.014 * max(
                0, sin((t - 3) * tau / 18)
            )
            path[t] = (
                sign * spread,
                y / 1000 - offset.y,
                z / 1000 - offset.z,
                pitch - roll,
                0,
                roll,
            )
        for i, (bone, prop, axis) in enumerate(
            (
                (foot, ".location", 0),
                (foot, ".location", 1),
                (foot, ".location", 2),
                (foot, ".rotation_euler", 0),
                (pose["Heel." + side], ".rotation_euler", 0),
                (pose["Roll." + side], ".rotation_euler", 0),
            )
        ):
            speed = {(shift + t): SPEED / FPS for t in range(4)} if i == 1 else None
            keys = {(shift + t) % FRAMES: value[i] for t, value in path.items()}
            channel(bag, bone, prop, axis, keys, speed)


def upper_body(bag, pose):
    """Opposing shoulder and hip arcs. Let the ear tips and tail arrive late."""
    tracks = {}

    def key(name, prop, values):
        for i, value in enumerate(values):
            tracks.setdefault((name, prop, i), {})[t] = value

    def rotate(name, x=0, y=0, z=0):
        bone = pose[name]
        turn(bone, Euler(tuple(radians(a) for a in (x, y, z))).to_matrix())
        if bone.rotation_mode == "QUATERNION":
            key(name, ".rotation_quaternion", bone.rotation_quaternion)
        else:
            key(name, ".rotation_euler", bone.rotation_euler)

    def offset(name, x=0, y=0, z=0):
        move(pose[name], (x, y, z))
        key(name, ".location", pose[name].location)

    heights = (
        -0.008,
        -0.037,
        -0.030,
        -0.004,
        0.016,
        0.031,
        0.041,
        0.046,
        0.046,
        0.041,
        0.030,
        0.014,
    )
    for t in range(FRAMES):
        a = tau * (t - 1.5) / FRAMES
        offset("Body", 0.018 * cos(a), 0.006 * sin(2 * a), heights[t % 12])
        if t % 2:
            continue
        lead = -sin(a)
        impact = cos(2 * a)
        rotate("Hips", 16, -3.8 * cos(a), -21 * lead)
        rotate("Spine", 10 + 1.4 * impact, 1.4 * cos(a), 5 * lead)
        rotate("Chest", 5 + 1.1 * sin(2 * a), 2 * cos(a), 8 * lead)
        rotate("Neck", -4 - 0.9 * impact, -1.4 * cos(a), -5 * lead)
        rotate("Head", -7 - 1.5 * sin(2 * a), -3 * cos(a - 0.5), -6 * lead)
        rotate("Crest", 5 + 5 * sin(2 * a - 0.9), 3 * sin(a))
        for sign, side in SIDES:
            back = -sign * sin(a - 0.21)
            offset("Shoulder." + side, sign * 0.012, 0.028 * back, 0.01 * back**2)
            rotate(
                "Arm." + side,
                11 + 68 * back,
                -sign * (14 - 3 * back),
                -sign * (12 - 14 * back),
            )
            rotate("Forearm." + side, -59 + 7 * sign * cos(a), sign * 5, sign * 11)
            rotate("Paw." + side, -23 + 6 * sign * cos(a - 0.4), 0, sign * 6)
            rotate("Ear." + side, 7 + 5 * sin(2 * a - 0.5), sign * (3 + 3 * impact))
        key("Tail", '["Sweep"]', (0.5 + 0.211 * sin(a - 1.0),))
        rotate("Tail", 8 - 2 * cos(2 * a - 0.55), 0, 15 * lead - 8)
        for i, bend in enumerate((3, 0, -12, -11, -5, -2), 1):
            rotate(
                f"Tail {i:02d}",
                bend + 2.5 * sin(2 * a - 0.64 * i),
                0,
                3 * sin(a - i * 0.35),
            )
    for (name, prop, i), values in tracks.items():
        if max(values.values()) - min(values.values()) < 1e-6:
            if abs(values[0]) < 1e-6:
                continue
            values = {0: values[0]}
        channel(bag, pose[name], prop, i, values)

    channel(bag, pose["Face"], '["Smile"]', 0, {0: 1.0})
    channel(
        bag,
        pose["Face"],
        '["Open"]',
        0,
        {0: 0.79, 3: 0.71, 8: 0.9, 12: 0.79, 15: 0.71, 20: 0.9},
    )
    channel(bag, pose["Face"], ".location", 2, {0: 0.009})


def animate():
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    action = bpy.data.actions.new("Run")
    action.use_fake_user = True
    action.use_frame_range = True
    action.frame_start, action.frame_end = 1, FRAMES + 1
    action.use_cyclic = True
    slot = action.slots.new(rig.id_type, rig.name)
    bag = action_ensure_channelbag_for_slot(action, slot)
    legs(bag, rig.pose.bones)
    upper_body(bag, rig.pose.bones)
    # A library pose can leave a mode, an IK pole or an expression active.
    # Reset the remaining controls once, leaving the ground root for placement.
    for bone in controls(rig):
        if bone.name == "Root":
            continue
        for path, index, value in channels(bone):
            if bag.fcurves.find(bone.path_from_id() + path, index=index) is None:
                channel(bag, bone, path, index, {0: value})
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = slot
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.frame_set(1)


BELT = "Run | Ground marks"
CAMERAS = ("Run | Three quarter", "Run | Profile", "Run | Chase")


def isolate_run():
    """Let the original tests and renderer read Run from a multi-clip draft."""
    if not bpy.app.background:
        raise ValueError("Isolate the stride only in a temporary background session.")
    anim = bpy.data.objects[RIG].animation_data
    if not anim.nla_tracks:
        return  # Original Run-only file.
    strip = anim.nla_tracks["Run"].strips["Run"]
    if (
        strip.action != bpy.data.actions["Run"]
        or (strip.frame_start, strip.frame_end) != (1, FRAMES + 1)
        or (strip.action_frame_start, strip.action_frame_end) != (1, FRAMES + 1)
        or strip.scale != 1
        or strip.repeat != 1
    ):
        raise ValueError("The saved Run strip has changed.")
    anim.use_nla = False
    anim.action = strip.action
    anim.action_slot = strip.action_slot
    scene = bpy.context.scene
    scene.use_preview_range = False
    scene.frame_start, scene.frame_end = 1, FRAMES
    # A bound marker would override the profile and chase cameras when seeking.
    scene.timeline_markers.clear()
    scene.frame_set(1)


def ground():
    """One ochre dash at each footfall. Only the profile proof needs the marks."""
    vertices, faces, colors = [], [], []
    step = SPEED * FRAMES / FPS / 2
    for n in range(-12, 13):
        for distance, width, length in (
            (0, 0.045, 0.31),
            (0.44, 0.023, 0.16),
            (0.8, 0.026, 0.22),
            (1.16, 0.023, 0.16),
        ):
            y = STRIKE + n * step + distance
            for side in (-1, 1):
                x = side * 0.265
                p = len(vertices)
                vertices.extend(
                    (x + side * dx, y + dy * width, 0)
                    for dx, dy in ((0, -0.5), (length, -0.5), (length, 0.5), (0, 0.5))
                )
                faces.append(tuple(range(p, p + 4))[::side])
                colors.append(int(distance == 0))
    mesh = bpy.data.meshes.new(BELT)
    mesh.from_pydata(vertices, [], faces)
    for name, color in (
        ("Tick", (0.34, 0.22, 0.16, 1)),
        ("Step", (0.69, 0.225, 0.052, 1)),
    ):
        mat = bpy.data.materials.new("Run | " + name)
        mat.diffuse_color = color
        if not mat.node_tree:
            mat.use_nodes = True
        mat.node_tree.nodes.get("Principled BSDF").inputs[
            "Base Color"
        ].default_value = color
        mesh.materials.append(mat)
    for face, material in zip(mesh.polygons, colors):
        face.material_index = material
    obj = bpy.data.objects.new(BELT, mesh)
    bpy.data.collections["Studio"].objects.link(obj)
    obj.location.z = 0.00015
    driver = obj.driver_add("location", 1).driver
    driver.expression = f"(frame - 1) * {SPEED} / {FPS}"
    obj.hide_set(True)
    obj.hide_render = True


def setup():
    scene = bpy.context.scene
    scene.name = "Ottie | Run"
    scene.sync_mode = "FRAME_DROP"
    scene.render.filepath = "//../../.work/run/studio/"
    for t, label in (
        (1, "L"),
        (4, "Push L"),
        (9, "Flight"),
        (13, "R"),
        (16, "Push R"),
        (21, "Flight"),
    ):
        scene.timeline_markers.new(label, frame=t)
    for name, az, el, center, scale in (
        (CAMERAS[0], 56, 5, (0, 0.265, 0.616), 1.63),
        (CAMERAS[1], 90, 6, (0, 0.263, 0.608), 1.68),
        (CAMERAS[2], 180, 14, (0, 0, 0.604), 1.76),
    ):
        a, b = radians(az), radians(el)
        direction = Vector((sin(a) * cos(b), cos(a) * cos(b), -sin(b)))
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.data.collections["Studio"].objects.link(cam)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = scale
        cam.location = Vector(center) - 4 * direction
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        cam.hide_set(True)
    scene.camera = bpy.data.objects[CAMERAS[0]]
    for area in bpy.data.screens["Layout"].areas:
        if area.type == "VIEW_3D":
            sp = area.spaces.active
            sp.overlay.show_overlays = False
            sp.show_region_asset_shelf = False
            view = sp.region_3d
            view.view_rotation = scene.camera.rotation_euler.to_quaternion()
            view.view_location = (0, 0.265, 0.616)
            view.view_distance = 2.42
    guide = bpy.data.texts["Ottie | Start here.txt"]
    notes = guide.as_string()
    guide.from_string(
        """OTTIE   /   RUN

Space plays frames 1 through 24 at 60 fps. The pose at 25 repeats 1.
The left foot lands at 1 and the right at 13. Root stays at the origin.
The speed for the matching ground is 8 m/s. One stride spans 3.2 m.

Shift Option Z reveals the handles. Use Animation to edit the Run action.
The eye and camera toggles on Studio > Run | Ground marks enable a moving
ruler for the profile. Leave it out of exports. The groom renders with F12.
For the neutral rig and pose library, open Ottie-Rig.blend separately.

"""
        + notes[notes.index("Gold moves") :].replace(
            "No action is assigned at startup.\nStart a new action for production work. Keep a separate copy of this rig.",
            "Save a copy before editing this action.",
        )
    )
    guide.cursor_set(0)
    scene.frame_set(9)


def build():
    source = TOOLS.parent / "Characters/Ottie-Rig.blend"
    if not bpy.app.background or Path(bpy.data.filepath).resolve() != source:
        raise ValueError(
            "Use the original Ottie-Rig.blend in a fresh background session."
        )
    if bpy.data.objects[RIG].animation_data.action or "Run" in bpy.data.actions:
        raise ValueError("Start from a neutral rig without an assigned action.")
    animate()
    ground()
    setup()
    WORK.mkdir(exist_ok=True, parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "animation.blend"), compress=True)


if __name__ == "__main__":
    build()
