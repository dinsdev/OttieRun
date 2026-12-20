"""Ottie's skeleton. Measurements are in meters, in the neutral object's space.

Controls and solver bones branch off the same ground root as the DEF chain.
Only that root and its DEF descendants need baking for a future game export.
"""

import itertools
from math import atan2, pi, radians

import bpy
from mathutils import Vector

SIDES = ((1, "L"), (-1, "R"))
RIG = "Ottie | Rig"
COAT = "Ottie | continuous coat"
# Centerlines measured from the relaxed shoulder and haunch loops.
LEG = (
    (0.116, 0.006, 0.241),
    (0.124, -0.042, 0.151),
    (0.131, 0.003, 0.059),
    (0.134, -0.101, 0.0),
    (0.134, -0.176, 0.0),
)
ARM = (
    (0.144, 0.004, 0.546),
    (0.235, -0.008, 0.464),
    (0.276, -0.044, 0.38),
    (0.260, -0.050, 0.314),
)
TAIL = (
    (0, 0.178, 0.27),
    (0.017, 0.299, 0.232),
    (0.098, 0.427, 0.214),
    (0.235, 0.523, 0.23),
    (0.395, 0.575, 0.278),
    (0.49, 0.622, 0.292),
    (0.572, 0.684, 0.274),
)


def mirror(point, sign):
    x, y, z = point
    return Vector((x * sign, y, z))


def prop(pose, name, description, default=0.0, low=0.0, high=1.0):
    pose[name] = float(default)
    pose.id_properties_ui(name).update(
        min=low, max=high, default=default, description=description
    )


def drive(owner, prop_name, rig, expression, variables, index=-1):
    """Only simple Blender expressions. No registered functions or auto-run."""
    driver = owner.driver_add(prop_name, index).driver
    driver.type = "SCRIPTED"
    for name, (bone, path) in variables.items():
        var = driver.variables.new()
        var.name = name
        var.type = "SINGLE_PROP"
        target = var.targets[0]
        target.id = rig
        target.data_path = rig.pose.bones[bone].path_from_id() + path
    driver.expression = expression
    return driver


def foot_rock(rig, side):
    """Heel strike and push-off pivots, separate from free ankle rotation."""
    heel = "Heel." + side
    for name, start, stop in ((heel, -23, 0), ("Roll." + side, 0, 40)):
        limit = rig.pose.bones[name].constraints.new("LIMIT_ROTATION")
        limit.name = "Ground pivot"
        limit.owner_space = "LOCAL"
        limit.use_transform_limit = True
        limit.use_limit_x = True
        limit.min_x, limit.max_x = radians(start), radians(stop)
    # Rolling a rounded heel about a fixed point briefly raises the whole
    # sole. Compensate along the foot normal with the support envelope of
    # the subdivided rear profile (offset from pivot and height in mm).
    profile = (
        (39, 0),
        (30, 0.0052),
        (19.36, 0.0417),
        (11.53, 0.1406),
        (5.55, 0.3333),
        (0.987, 0.6667),
        (-2.43, 1.25),
        (-4.92, 2.208),
    )
    lines = ",".join(f"{dy}*tan(x)-{z}" for dy, z in profile)
    drive(
        rig.pose.bones["MCH-Sole." + side],
        "location",
        rig,
        f".001*cos(x)*min(0,max(-.85,{lines}))",
        {"x": (heel, ".rotation_euler[0]")},
        2,
    )


def skeleton():
    data = bpy.data.armatures.new(RIG)
    rig = bpy.data.objects.new(RIG, data)
    bpy.data.collections["Ottie"].objects.link(rig)
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    rig.show_in_front = True
    data.display_type = "STICK"
    data.show_names = False
    for label in (
        "Body",
        "Arms",
        "Legs",
        "Face",
        "Foot roll",
        "Tail joints",
        "Details",
        "Deform",
        "Mechanism",
    ):
        data.collections.new(label)
    bpy.ops.object.mode_set(mode="EDIT")
    bones = data.edit_bones
    channels = {}
    copies = []
    limbs = []
    sweep = []
    twist = {}
    lengths = {}

    def bone(
        name,
        start,
        parent,
        group,
        end=None,
        *,
        roll=None,
        move=False,
        turn=True,
        connect=False,
    ):
        b = bones.new(name)
        b.head = start
        b.tail = Vector(start) + Vector((0, 0.06, 0)) if end is None else end
        b.use_deform = name == "Root" or name.startswith("DEF-")
        if parent:
            b.parent = bones[parent]
            b.use_connect = connect
        if roll is not None:
            b.align_roll(roll)
        data.collections[group].assign(b)
        channels[name] = (move, turn)
        return name

    def deform(name, parent, src=None):
        src = src or name
        source = bones[src]
        dest = bone("DEF-" + name, source.head, parent, "Deform", source.tail)
        bones[dest].roll = source.roll
        copies.append((dest, src))
        return dest

    root = bone("Root", (0, 0, 0), None, "Body", move=True)
    body = bone("Body", (0, 0.006, 0.252), root, "Body", move=True)
    hips = bone("Hips", (0, 0.006, 0.252), body, "Body")
    spine = bone("Spine", (0, 0.004, 0.326), body, "Body", (0, 0.004, 0.45))
    chest = bone("Chest", (0, 0.004, 0.45), spine, "Body", (0, 0.004, 0.575))
    neck = bone("Neck", (0, 0.004, 0.575), chest, "Body", (0, 0.004, 0.660))
    head = bone("Head", (0, 0.004, 0.66), neck, "Body", (0, 0.004, 0.985))
    pelvis = deform(hips, root)
    # A separate upper body pivot keeps chest arcs independent of hip counter-rotation.
    back = deform(spine, pelvis)
    ribs = deform(chest, back)
    skull = deform(head, deform(neck, ribs))
    bone("Face", (0, -0.393, 0.914), head, "Face", move=(True, False, True), turn=False)
    frames = bone(
        "Glasses", (0, 0.03, 0.834), head, "Face", move=(False, False, True), turn=False
    )
    deform(frames, skull)
    deform(bone("Crest", (0, 0, 1.018), head, "Details"), skull)

    def limb(sign, side, arm):
        chain = ARM if arm else LEG
        points = [mirror(p, sign) for p in chain]
        a, b, c, d = points[:4]
        axis = (c - a).normalized()
        bend = (b - a) - axis * (b - a).dot(axis)
        roll = bend.cross(axis).normalized()
        end = "." + side
        if arm:
            group = "Arms"
            labels = ("Arm", "Forearm", "Paw")
            base = bone("Shoulder" + end, a, chest, group, move=True)
            parent = deform(base, ribs)
            pole = bone(
                "Elbow" + end,
                b + bend.normalized() * 0.275,
                chest,
                group,
                move=True,
                turn=False,
            )
            goal = bone("Paw IK" + end, c, root, group, d, roll=roll, move=True)
        else:
            group = "Legs"
            labels = ("Thigh", "Shin", "Foot")
            base, parent = hips, pelvis
            pivot = bone("Foot IK" + end, (sign * 0.134, 0, 0), root, group, move=True)
            heel = bone(
                "Heel" + end,
                (sign * 0.134, 0.085, 0),
                pivot,
                "Foot roll",
                turn=(True, False, False),
            )
            sole = bone("MCH-Sole" + end, bones[heel].head, pivot, "Mechanism")
            ball = bone(
                "Roll" + end,
                (sign * 0.134, -0.101, 0),
                sole,
                "Foot roll",
                turn=(True, False, False),
            )
            goal = bone("MCH-Ankle" + end, c, ball, "Mechanism", d, roll=roll)
            # This gauge is outside both solver chains. Reading its local Y
            # scale measures reach even when the armature object is resized.
            bone("MCH-Reach" + end, a, hips, "Mechanism", c)
            pole = bone(
                "Knee" + end,
                b + bend.normalized() * 0.30,
                root,
                group,
                move=True,
                turn=False,
            )

        fk_parent = ik_parent = base
        for i, label in enumerate(labels):
            name = label + end
            p, q = points[i : i + 2]
            fk = bone(name, p, fk_parent, group, q, roll=roll, connect=i > 0)
            if i < 2:
                ik = bone(
                    "MCH-" + name,
                    p,
                    ik_parent,
                    "Mechanism",
                    q,
                    roll=roll,
                    connect=i > 0,
                )
                ik_parent = ik
                # Apply axial roll after the pole solver. Rotating a solver
                # link itself would move the elbow or knee off target.
                offset = bone("MCH-Twist " + name, p, ik, "Mechanism", q, roll=roll)
                bones[offset].inherit_scale = "NONE"
                twist[ik] = (offset, "Upper twist" if i == 0 else "Lower twist")
            else:
                ik = goal
            dest = bone(
                "DEF-" + name, p, parent, "Deform", q, roll=roll, connect=arm and i > 0
            )
            if not arm:
                # Lengthen the solver and the FK guides along local Y only.
                # Translate the matching deform pivots along the parent axis
                # so the feet and the export chain inherit no scale or shear.
                if i:
                    bones[fk].inherit_scale = "NONE"
                    lengths[dest] = bones[parent].length
                if i < 2:
                    bones[ik].inherit_scale = "NONE"
                    lengths[fk] = lengths[ik] = 0.0
            parent, fk_parent = dest, fk
            limbs.append(
                (
                    dest,
                    fk,
                    ik,
                    "Paw IK" + end if arm else "Foot IK" + end,
                    goal if i == 1 else None,
                    pole,
                )
            )
        if arm:
            # Attach the thumb to the blended wrist so it works in either mode.
            thumb = bone(
                "Thumb" + end,
                mirror((0.276, -0.056, 0.392), sign),
                parent,
                "Details",
                mirror((0.246, -0.082, 0.342), sign),
            )
            deform(thumb, parent)
        else:
            # Toe rotation is independent of the heel lift. IK rolls over a planted ball.
            toe = bone("Toes" + end, d, sole, "Foot roll", points[4], roll=(0, 0, 1))
            toe_fk = bone(
                "Toes FK" + end,
                d,
                fk_parent,
                group,
                points[4],
                roll=(0, 0, 1),
                connect=True,
            )
            dest = bone(
                "DEF-Toes" + end,
                d,
                parent,
                "Deform",
                points[4],
                roll=(0, 0, 1),
                connect=True,
            )
            limbs.append((dest, toe_fk, toe, "Foot IK" + end, None, pole))

    for sign, side in SIDES:
        for arm in (True, False):
            limb(sign, side, arm)
        for label, start, group in (
            ("Ear", (0.212, 0.05, 0.916), "Details"),
            ("Brow", (0.116, -0.188, 1.004), "Face"),
            ("Eye", (0.108, -0.165, 0.872), "Mechanism"),
        ):
            name = label + "." + side
            ctrl = bone(
                ("MCH-" if label == "Eye" else "") + name,
                mirror(start, sign),
                head,
                group,
                mirror(start, sign) + Vector((-0.033 * sign, 0.06, -0.042))
                if label == "Brow"
                else None,
                roll=(0, 0, 1) if label == "Brow" else None,
                move=(True, False, True) if label == "Brow" else False,
                turn=(False, True, False) if label == "Brow" else True,
            )
            deform(name, skull, ctrl)

    # Match the sculpted off-center curl exactly. The additive yaw per link
    # straightens at 0.5 and reflects at 1 without flipping the whole pelvis.
    tail = bone("Tail", TAIL[0], hips, "Body")
    parent, yaw = pelvis, 0
    for i, (p, q) in enumerate(itertools.pairwise(TAIL), 1):
        link = bone(f"MCH-Fan {i}", p, tail, "Mechanism")
        angle = atan2(q[0] - p[0], q[1] - p[1])
        sweep.append((link, 2 * (angle - yaw)))
        yaw = angle
        tail = bone(f"Tail {i:02d}", p, link, "Tail joints", q, roll=(0, 0, 1))
        parent = deform(tail, parent)

    bpy.ops.object.mode_set(mode="POSE")
    pose = rig.pose.bones
    for name, (move, turn) in channels.items():
        pb = pose[name]
        pb.rotation_mode = (
            "QUATERNION"
            if name.startswith(("Arm.", "Forearm.", "Paw.", "Paw IK."))
            else "XYZ"
        )
        pb.lock_scale = (True, True, True)
        for field, flags in (("lock_location", move), ("lock_rotation", turn)):
            flags = flags if isinstance(flags, tuple) else (flags,) * 3
            setattr(pb, field, tuple(not x for x in flags))
        pb.bone.hide_select = name.startswith(("DEF-", "MCH-"))

    def constraint(dest, src, kind, title):
        con = pose[dest].constraints.new(kind)
        con.name = title
        con.target = rig
        con.subtarget = src
        if kind != "IK":
            con.owner_space = con.target_space = "POSE"
        return con

    for dest, src in copies:
        constraint(dest, src, "COPY_TRANSFORMS", "Follow " + src)
    prop(
        pose[body],
        "Auto reach",
        "Ease into extra length to keep planted feet in reach. Use 0 for fixed-length IK.",
        1.0,
    )
    for sign, side in SIDES:
        gauge = constraint(
            "MCH-Reach." + side,
            "MCH-Ankle." + side,
            "STRETCH_TO",
            "Measure hip to ankle",
        )
        gauge.volume = "NO_VOLUME"
        gauge.rest_length = sum(
            (Vector(b) - Vector(a)).length for a, b in itertools.pairwise(LEG[:3])
        )
        prop(
            pose["Foot IK." + side],
            "Knee ease",
            "Keep a little knee bend near full extension. Use 0 for a straight knee.",
            1.0,
        )
        foot_rock(rig, side)
        constraint(
            "MCH-Sole." + side, "Heel." + side, "COPY_ROTATION", "Follow heel pivot"
        )
        prop(
            pose[body],
            "Paw IK." + side,
            "0 for free arm swing, 1 for paw target and elbow pole",
        )
        prop(
            pose[body],
            "Foot IK." + side,
            "1 for planted foot, 0 for free leg swing",
            1.0,
        )
        prop(
            pose[body],
            "Extension." + side,
            "Optional extra stride length on this leg, up to 30 percent",
            high=0.30,
        )
    for name, length in lengths.items():
        side = name[-1]
        source = {
            "ext": (body, f'["Extension.{side}"]'),
            "plant": (body, f'["Foot IK.{side}"]'),
            "auto": (body, '["Auto reach"]'),
            "soft": ("Foot IK." + side, '["Knee ease"]'),
        }
        # Ease in over the last few millimeters to retain a little bend
        # instead of snapping straight at full extension. Cap at 30 percent.
        reach = "((d-.97)*(d-.97)*12.5 if .97<d<1.01 else d-.99)"
        ext = f"max(ext,auto*plant*min(.30,soft*{reach}+(1-soft)*(d-1)))"
        if length:
            # Drive the whole length. Blender can round an animated location
            # below 0.1 mm down to zero, disturbing a planted ankle.
            con = constraint(
                name, pose[name].parent.name, "LIMIT_DISTANCE", "Segment length"
            )
            con.limit_mode = "LIMITDIST_ONSURFACE"
            con.distance = length
            driver = drive(con, "distance", rig, f"{length:.10f}*(1+{ext})", source)
        else:
            driver = drive(pose[name], "scale", rig, "1+" + ext, source, 1)
        var = driver.variables.new()
        var.name = "d"
        var.type = "TRANSFORMS"
        target = var.targets[0]
        target.id = rig
        target.bone_target = "MCH-Reach." + side
        target.transform_type = "SCALE_Y"
        target.transform_space = "LOCAL_SPACE"
    for dest, fk, ik, switch, goal, pole in limbs:
        if goal:
            solve = constraint(ik, goal, "IK", "Two joints | no stretch")
            solve.pole_target, solve.pole_subtarget = rig, pole
            solve.chain_count = 2
            solve.use_stretch = False
            solve.iterations = 128
        constraint(dest, fk, "COPY_ROTATION", "Free swing")
        if ik in twist:
            ik, key = twist[ik]
            prop(
                pose[switch],
                key,
                "Axial roll after solving the joint",
                low=-pi,
                high=pi,
            )
            pose[switch].id_properties_ui(key).update(subtype="ANGLE")
            drive(
                pose[ik],
                "rotation_euler",
                rig,
                "angle",
                {"angle": (switch, f'["{key}"]')},
                1,
            )
        blend = constraint(dest, ik, "COPY_ROTATION", "Target")
        drive(blend, "influence", rig, "mix", {"mix": (body, f'["{switch}"]')})
    prop(
        pose["Tail"],
        "Sweep",
        "0 for the sculpted curve, 0.5 for straight back, 1 for the reflected curve",
    )
    for name, fraction in sweep:
        drive(
            pose[name],
            "rotation_euler",
            rig,
            f"{fraction:.10f}*arc",
            {"arc": ("Tail", '["Sweep"]')},
            2,
        )
    for group in ("Foot roll", "Tail joints", "Deform", "Mechanism", "Details", "Face"):
        data.collections[group].is_visible = False
    data.collections.active = data.collections["Body"]
    data.bones.active = data.bones[body]
    bpy.ops.pose.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    return rig
