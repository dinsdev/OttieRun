"""Rig range tests. Poses use the same animator controls available in Blender.
Each pose starts from neutral and tests an independent range of motion.
"""

from math import radians

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
from ottie_match import match
from ottie_rig import SIDES

POSES = (
    "Rest",
    "Reach",
    "Look back",
    "Push",
    "Stride",
    "Tuck",
    "Plant",
    "Bank",
    "Slide",
    "Wink",
    "Blink",
)


def controls(rig):
    return [b for b in rig.pose.bones if not b.name.startswith(("MCH-", "DEF-"))]


def move(pb, offset):
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(offset)


def turn(pb, rotation):
    # Convert a rotation about the character's rest axes into the current
    # control's frame, even when the roll was chosen for an IK pole.
    rest = pb.bone.matrix_local.to_3x3()
    local = rest.inverted() @ rotation @ rest
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = local.to_quaternion()
    else:
        pb.rotation_euler = local.to_euler()


def test_pose(rig, name, amount=1.0):
    """Blend a stress pose from neutral. Can also run in a reopened file."""
    if name not in POSES:
        raise ValueError(name)
    pose = rig.pose.bones
    for pb in controls(rig):
        pb.matrix_basis = Matrix.Identity(4)
        for key in tuple(pb.keys()):
            pb[key] = pb.id_properties_ui(key).as_dict()["default"]

    def rot(label, x=0, y=0, z=0):
        turn(pose[label], Euler(tuple(radians(a) for a in (x, y, z))).to_matrix())

    def offset(label, x=0, y=0, z=0):
        move(pose[label], (x, y, z))

    def leg(side, thigh, shin, foot, spread=0):
        pose["Body"]["Foot IK." + side] = 0.0
        rot("Thigh." + side, thigh, spread)
        rot("Shin." + side, shin - thigh)
        rot("Foot." + side, foot - shin)

    def tail(arc, lift, bend=0):
        pose["Tail"]["Sweep"] = float(arc)
        rot("Tail", lift)
        for i, f in enumerate((0, 0.3, 0.65, 0.3, -0.35, -0.67), 1):
            rot(f"Tail {i:02d}", bend * f)

    def face(x=0, z=0, smile=0, gap=0, blink=0, brow=0):
        ctrl = pose["Face"]
        offset("Face", x, 0, z)
        ctrl["Smile"] = float(smile)
        ctrl["Open"] = float(gap)
        ctrl["Blink"] = float(blink)
        for _, side in SIDES:
            pose["Brow." + side].location.z = brow

    if name == "Wink":
        face(0.035, 0.018, 1, 0.72, brow=0.008)
        pose["Face"]["Wink.L"] = 1.0
        pose["Brow.L"].location.z = -0.009
        rot("Head", -2, 9, 9)
        rot("Ear.L", 10, 8)
        rot("Ear.R", -8, 6)
        rot("Crest", 4, -4)
        rot("Arm.L", 0, -8)
        rot("Forearm.L", -23)
        rot("Arm.R", -48, 17, 19)
        rot("Forearm.R", -53)
        rot("Paw.R", -16)
        tail(0.22, 9)
    if name == "Blink":
        face(smile=-0.65, gap=0.34, blink=1, brow=-0.009)
        rot("Head", 11)
        rot("Ear.L", 12, 9)
        rot("Ear.R", 12, -9)
        rot("Crest", -6)
    if name == "Plant":
        face(0, -0.042, -0.55, 0.16, 0.28, -0.008)
        offset("Body", 0, 0.017, -0.064)
        rot("Spine", 13)
        rot("Chest", 10)
        rot("Head", -16)
        tail(0.49, 20, 6)
        for sign, side in SIDES:
            rot("Arm." + side, 32, -sign * 18, -sign * 7)
            rot("Forearm." + side, -25)
            rot("Ear." + side, 6, sign * 8)
    if name == "Reach":
        # Swing in an outward arc. The upper arms pass to either side of the
        # cheeks. A shrug makes the two mitten tips meet the temples.
        for sign, side in SIDES:
            # The FK rotations were matched from an outward-pole IK reach.
            # The last 6 mm carry both paws and the frames up together.
            # The film hands are fuller, so they meet the temples further out.
            wide = 0.0095 if "Fingers." + side in pose else 0.0
            offset("Shoulder." + side, sign * (0.071 + wide), 0.031, 0.064)
            for label, q in (
                ("Arm", (0.309333, -0.571441 * sign, -0.741718 * sign, 0.166201)),
                ("Forearm", (0.946298, 0, 0, 0.323294)),
                ("Paw", (0.939238, -0.154141 * sign, -0.306454 * sign, -0.012565)),
            ):
                pose[label + "." + side].rotation_quaternion = Quaternion(
                    q
                ).normalized()
        offset("Glasses", z=0.006)
        tail(0.17, 6)
        face(0, 0.04, 0.46, 0.04, brow=0.007)
    if name == "Stride":
        offset("Body", z=0.118)
        pose["Body"]["Extension.L"] = 0.29
        pose["Body"]["Extension.R"] = 0.29
        rot("Hips", z=-22)
        rot("Spine", 11, 0, 9)
        rot("Chest", 8, 0, 11)
        rot("Head", -16, 0, -8)
        leg("L", -59, -48, -38, -7)
        leg("R", 42, 62, 128, 7)
        offset("Shoulder.L", 0.012, 0.024, 0.025)
        rot("Arm.L", 79, -12, 1)
        rot("Forearm.L", -61, 14, 19)
        rot("Paw.L", -26, 8, 8)
        offset("Shoulder.R", -0.019, -0.019, 0.018)
        rot("Arm.R", -62, 18, 26)
        rot("Forearm.R", -56, 0, -16)
        rot("Paw.R", -26, 8, 7)
        rot("Crest", 5)
        pose["Tail"]["Sweep"] = 0.085
        rot("Tail", 19, 0, -4)
        for i, bend in enumerate((0, 6, 7, 0, -7, -10), 1):
            rot(f"Tail {i:02d}", bend)
        face(0.008, 0.012, 1, 0.96, brow=0.004)
    if name == "Bank":
        offset("Body", 0.035, 0, -0.031)
        rot("Spine", 8, 14, -7)
        rot("Chest", 0, 14, 10)
        rot("Head", -7, -13, 13)
        rot("Arm.L", 41, -22)
        rot("Arm.R", -32, 23)
        rot("Forearm.R", -55)
        tail(1, 8, 8)
        face(0.083, 0.012, -0.5, 0.15, brow=-0.002)
    if name == "Look back":
        offset("Body", z=-0.018)
        rot("Hips", z=-8)
        rot("Spine", -5, 0, -22)
        rot("Chest", -3, 0, -28)
        rot("Neck", 0, 0, -25)
        rot("Head", 6, -7, -54)
        rot("Arm.L", 12, -3)
        rot("Arm.R", -35, 7)
        rot("Forearm.R", -30)
        rot("Ear.L", 6, -10)
        tail(0.03, 9)
        face(-0.094, 0.013, 0.8, 0.58, brow=0.012)
    if name == "Tuck":
        offset("Body", z=0.123)
        leg("L", -72, 0, -24, -8)
        leg("R", -54, 25, 18, 6)
        rot("Spine", 18)
        rot("Chest", 8)
        rot("Head", -20)
        for sign, side in SIDES:
            rot("Arm." + side, -30, -sign * 20)
            rot("Forearm." + side, -62)
        tail(0.3, 17, -6)
        face(0, -0.06, 0.9, 1, brow=0.013)
    if name == "Push":
        offset("Body", 0, -0.037, 0.02)
        rot("Roll.L", 29)
        offset("Foot IK.R", 0, -0.09, 0.074)
        rot("Foot IK.R", -12)
        rot("Spine", 14)
        rot("Head", -9)
        rot("Arm.R", 42, 8)
        rot("Arm.L", -45, -14)
        rot("Forearm.L", -47)
        tail(0.67, 9)
        face(0, 0.02, 0.6, 0.3)
    if name == "Slide":
        offset("Body", z=-0.07848)
        pose["Body"]["Extension.L"] = 0.25
        pose["Body"]["Extension.R"] = 0.25
        rot("Spine", -38)
        # Share the chin tuck between neck and head. This keeps the gaze
        # forward without burying the lower cheek in the top of the bib.
        rot("Chest", -28)
        rot("Neck", 18)
        rot("Head", 22, 0, -6)
        for sign, side in SIDES:
            leg(side, -84, -57, -71, -sign * 5)
            rot("Arm." + side, 53, -sign * 29)
            rot("Forearm." + side, -16)
        tail(0.88, -1, 7)
        rot("Tail", -1, 0, -4)
        face(0.03, -0.061, -0.3, 0.42, brow=0.007)

    reach = min(1.0, amount / 0.85) if name == "Reach" else amount
    if reach < 1.0:
        for pb in controls(rig):
            pb.location *= reach
            if pb.rotation_mode == "QUATERNION":
                pb.rotation_quaternion = Quaternion().slerp(
                    pb.rotation_quaternion, reach
                )
            else:
                pb.rotation_euler = (
                    Quaternion()
                    .slerp(pb.rotation_euler.to_quaternion(), reach)
                    .to_euler()
                )
            for key in tuple(pb.keys()):
                base = pb.id_properties_ui(key).as_dict()["default"]
                pb[key] = base + reach * (pb[key] - base)
    if name == "Reach":
        # Make contact before lifting the bridge. During the last part of
        # the probe lock the arms and translate the shrug with the frames.
        lift = max(0.0, (amount - 0.85) / 0.15) * 0.006
        for _, side in SIDES:
            pose["Shoulder." + side].location.z = 0.058 * reach + lift
        pose["Glasses"].location.z = lift
    if name in ("Stride", "Slide"):
        # In the probe sweep, lift between poses so neither paw drags through
        # the floor as the sole rotates. The endpoints stay in place.
        arc = 0.41 if name == "Slide" else 0.49
        pose["Root"].location.z = arc * amount**2 * (1 - amount)
    rig.update_tag()
    bpy.context.view_layer.update()


def channels(pb):
    """The unlocked, animator-owned values used by both assets and keying sets."""
    for j, v in enumerate(pb.location):
        if not pb.lock_location[j]:
            yield ".location", j, v
    if pb.rotation_mode == "QUATERNION":
        for j, v in enumerate(pb.rotation_quaternion):
            yield ".rotation_quaternion", j, v
    else:
        for j, v in enumerate(pb.rotation_euler):
            if not pb.lock_rotation[j]:
                yield ".rotation_euler", j, v
    for key, v in pb.items():
        yield f'["{key}"]', 0, v


def keying_sets(rig):
    """Optional native sets. Leave the animator's normal insert shortcut alone."""
    scene = bpy.context.scene
    for token, description in (
        ("All", "Whole pose"),
        ("Feet", "Footwork"),
        ("Tail", "Tail"),
        ("Face", "Expression"),
    ):
        keys = scene.keying_sets.new(
            idname="Ottie" + token, name="Ottie | " + description
        )
        for pb in controls(rig):
            group = pb.bone.collections[0].name
            if (
                token == "Face"
                and group != "Face"
                and not pb.name.startswith(("Ear.", "Crest"))
            ):
                continue
            if token == "Tail" and not pb.name.startswith("Tail"):
                continue
            if (
                token == "Feet"
                and group not in ("Legs", "Foot roll")
                and pb.name not in ("Body", "Hips")
            ):
                continue
            for path, index, _ in channels(pb):
                if token == "Feet" and "Paw IK." in path:
                    continue
                keys.paths.add(
                    rig,
                    pb.path_from_id() + path,
                    index=index,
                    group_method="NAMED",
                    group_name=pb.name,
                )
    scene.keying_sets.active_index = -1
    scene.tool_settings.use_keyframe_insert_auto = False


def prepare_pose(rig, name):
    test_pose(rig, name)
    if name != "Rest":
        for _, side in SIDES:
            for arm in (True, False):
                match(rig, arm, side)


def make_library(rig, previews):
    """Native, single-frame pose assets with no assigned action on the rig."""
    from bpy_extras.anim_utils import action_ensure_channelbag_for_slot

    summary = {
        "Rest": "Reset all controls and properties to the neutral sculpt.",
        "Reach": "Lift the glasses 6 mm with both paws at the temples.",
        "Look back": "Turn from the hips up with the feet planted.",
        "Push": "Raise the left heel while the ball and toes stay down.",
        "Stride": "Long airborne extension and opposing arm swing. Both legs in FK.",
        "Tuck": "Draw both knees up and spread the arms. Both legs in FK.",
        "Plant": "Drop the center of mass over two planted soles.",
        "Bank": "Shift weight left while the tail balances to the right.",
        "Slide": "Lean back over the haunches with the heels forward. Both legs in FK.",
        "Wink": "Lift a paw, cock the head and close the left eye.",
        "Blink": "Close both eyelids, settle the ears and soften the mouth.",
    }
    for i, name in enumerate(POSES):
        prepare_pose(rig, name)
        action = bpy.data.actions.new(f"{i:02d} {name}")
        slot = action.slots.new(rig.id_type, rig.name)
        bag = action_ensure_channelbag_for_slot(action, slot)

        for pb in controls(rig):
            for path, index, value in channels(pb):
                curve = bag.fcurves.new(
                    pb.path_from_id() + path, index=index, group_name=pb.name
                )
                curve.keyframe_points.insert(1, value)
                curve.update()
        action.asset_mark()
        action.use_fake_user = True
        action.asset_data.description = (
            summary[name] + " Deselect all bones to apply the full pose."
        )
        action.asset_data.tags.new("Ottie")
        with bpy.context.temp_override(id=action):
            result = bpy.ops.ed.lib_id_load_custom_preview(
                filepath=str(previews / (name + ".png"))
            )
        if "FINISHED" not in result:
            raise RuntimeError("Could not embed preview " + name)
    test_pose(rig, "Rest")
