"""Rig range tests. Poses use the same animator controls available in Blender.
Each pose starts from neutral and tests an independent range of motion.
"""

from math import radians

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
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
            offset("Shoulder." + side, sign * 0.071, 0.031, 0.064)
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
        offset("Body", z=0.095)
        pose["Body"]["Extension.L"] = 0.27
        pose["Body"]["Extension.R"] = 0.19
        rot("Hips", z=-6)
        rot("Spine", 10, 0, 8)
        rot("Chest", 6, 0, 9)
        rot("Head", -10, 4, -14)
        leg("L", -57, -64, -40, -6)
        leg("R", 40, 62, 82, 6)
        rot("Arm.L", 57, -14, 4)
        rot("Forearm.L", -22)
        rot("Arm.R", -58, 12, 26)
        rot("Forearm.R", -59)
        rot("Paw.R", -13)
        rot("Crest", 5)
        tail(0.12, 13, 5)
        face(0.014, 0.015, 0.95, 0.76, brow=0.004)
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
        rot("Spine", -26)
        rot("Chest", -15)
        rot("Head", 25)
        for sign, side in SIDES:
            leg(side, -84, -57, -71, -sign * 5)
            rot("Arm." + side, 15, -sign * 30)
        tail(0.88, 4, 7)
        face(0.03, -0.036, -0.3, 0.24, brow=0.007)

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
        arc = 0.41 if name == "Slide" else 0.27
        pose["Root"].location.z = arc * amount**2 * (1 - amount)
    rig.update_tag()
    bpy.context.view_layer.update()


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
        test_pose(rig, name)
        action = bpy.data.actions.new(f"{i:02d} {name}")
        slot = action.slots.new(rig.id_type, rig.name)
        bag = action_ensure_channelbag_for_slot(action, slot)

        def sample(pb, path, index, value, bag=bag):
            curve = bag.fcurves.new(
                pb.path_from_id() + path, index=index, group_name=pb.name
            )
            curve.keyframe_points.insert(1, value)
            curve.update()

        for pb in controls(rig):
            for j, v in enumerate(pb.location):
                if not pb.lock_location[j]:
                    sample(pb, ".location", j, v)
            if pb.rotation_mode == "QUATERNION":
                for j, v in enumerate(pb.rotation_quaternion):
                    sample(pb, ".rotation_quaternion", j, v)
            else:
                for j, v in enumerate(pb.rotation_euler):
                    if not pb.lock_rotation[j]:
                        sample(pb, ".rotation_euler", j, v)
            for key, v in pb.items():
                sample(pb, f'["{key}"]', 0, v)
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
