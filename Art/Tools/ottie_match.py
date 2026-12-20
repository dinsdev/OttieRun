"""Ottie | Match a limb before switching between IK and FK.

Optional, manual operation. Choose a limb control in Pose Mode, then run
this text with Alt P in the Text Editor. Key the result if you want to keep
the change on the timeline. This script registers nothing and writes no files.
"""

import bpy
from mathutils import Matrix, Vector


def update(rig):
    rig.update_tag()
    bpy.context.view_layer.update()


def local(rig, pb, matrix):
    return rig.convert_space(
        pose_bone=pb, matrix=matrix, from_space="POSE", to_space="LOCAL"
    )


def set_rotation(pb, matrix):
    q = matrix.to_quaternion()
    if pb.rotation_mode == "QUATERNION":
        q.make_compatible(pb.rotation_quaternion)
        pb.rotation_quaternion = q
    else:
        pb.rotation_euler = q.to_euler(pb.rotation_mode, pb.rotation_euler)


def aligned(pb, desired):
    delta = pb.matrix.to_quaternion().rotation_difference(desired.to_quaternion())
    return Vector(delta[1:]).length < 1.0e-6


def match(rig, arm, side):
    """Fit the inactive branch to the visible joints without switching."""
    pose = rig.pose.bones
    body = pose["Body"]
    suffix = "." + side
    labels = ("Arm", "Forearm", "Paw") if arm else ("Thigh", "Shin", "Foot", "Toes")
    goal = pose[labels[2] + " IK" + suffix]
    pole = pose[("Elbow" if arm else "Knee") + suffix]
    keys = ("Upper twist", "Lower twist")
    state = body[goal.name]
    if state not in (0.0, 1.0):
        raise ValueError("Match at either end of the IK slider.")
    matrices = [pose["DEF-" + label + suffix].matrix.copy() for label in labels]
    if state:
        # Freeze the length the solver needed before leaving automatic reach.
        if not arm:
            body["Extension" + suffix] = max(
                0.0, min(0.30, pose["Thigh" + suffix].scale.y - 1.0)
            )
            update(rig)
        for label, desired in zip(labels, matrices):
            name = ("Toes FK" if label == "Toes" else label) + suffix
            pb = pose[name]
            set_rotation(pb, local(rig, pb, desired))
            update(rig)
        return
    if arm:
        # A fully extended arm has no unique bend plane. If the hidden
        # controls already give this pose, keep that pole and target intact.
        current = [pose["MCH-Twist " + label + suffix] for label in labels[:2]]
        if (current[1].tail - matrices[2].translation).length < 1e-6 and all(
            aligned(pb, desired) for pb, desired in zip([*current, goal], matrices)
        ):
            return
    # Match a rigid wrist or sole and reconstruct the pole from the bend
    # plane. Clear any previous roll before fitting a new foot.
    if not arm:
        for stem in ("Heel", "Roll"):
            pose[stem + suffix].rotation_euler.zero()
    end = pose["DEF-" + labels[2] + suffix]
    desired = matrices[2] @ end.bone.matrix_local.inverted() @ goal.bone.matrix_local
    target = local(rig, goal, desired)
    goal.location = target.to_translation()
    set_rotation(goal, target)
    a, b, c = [m.to_translation() for m in matrices[:3]]
    if not arm and body["Auto reach"] > 0.0:
        # Near full extension the soft IK knee would introduce extra bend.
        # Keep contact enabled, but release that bend on this leg only.
        length = sum(pose[label + suffix].bone.length for label in labels[:2])
        d = (c - a).length / length
        if d > body["Extension" + suffix] + 0.97:
            goal["Knee ease"] = 0.0
    axis = (c - a).normalized()
    bend = (b - a) - axis * (b - a).dot(axis)
    if bend.length > 1e-6:
        point = b + bend.normalized() * (0.275 if arm else 0.30)
        displacement = Matrix.Translation(point - pole.head)
        pole.location = local(rig, pole, displacement @ pole.matrix).to_translation()
    update(rig)
    # A nearly straight limb amplifies a tiny endpoint error at the knee
    # or elbow. Refine the goal using the actual two-bone solver residual.
    solved_end = pose["MCH-" + labels[1] + suffix]
    for _ in range(4):
        correction = c - solved_end.tail
        if correction.length < 5.0e-8:
            break
        target = Matrix.Translation(correction) @ goal.matrix
        goal.location = local(rig, goal, target).to_translation()
        update(rig)
    if not arm:
        toes = pose["Toes" + suffix]
        set_rotation(toes, local(rig, toes, matrices[3]))
    # A pole and a target place the joints but leave the axial twist of
    # each segment underdetermined. Carry the illustrated twist over too.
    for label, wanted, key in zip(labels, matrices, keys):
        solved = pose["MCH-" + label + suffix].matrix
        relative = solved.to_quaternion().inverted() @ wanted.to_quaternion()
        goal[key] = relative.to_swing_twist("Y")[1]
    update(rig)


def switch(rig, control):
    """Switch only the specified limb. Leave the other three limbs alone."""
    parts = control.rsplit(".", 1)
    if len(parts) != 2 or parts[1] not in ("L", "R"):
        raise ValueError("Select a left or right limb handle first.")
    stem, side = parts
    arm = stem in ("Shoulder", "Arm", "Forearm", "Paw", "Paw IK", "Elbow", "Thumb")
    if not arm and stem not in (
        "Thigh",
        "Shin",
        "Knee",
        "Foot",
        "Toes FK",
        "Foot IK",
        "Heel",
        "Roll",
        "Toes",
    ):
        raise ValueError("Choose an arm or leg control.")
    pose = rig.pose.bones
    body = pose["Body"]
    name = ("Paw IK." if arm else "Foot IK.") + side
    state = body[name]
    match(rig, arm, side)
    body[name] = 1.0 - state
    update(rig)
    dest = ("Paw." if arm else "Foot.") + side if state else name
    for pb in pose:
        pb.select = False
    rig.data.bones.active = pose[dest].bone
    pose[dest].select = True


if __name__ == "__main__":
    rig = bpy.context.object
    if not (
        rig and rig.type == "ARMATURE" and rig.mode == "POSE" and rig.data.bones.active
    ):
        raise ValueError("Choose a limb handle on Ottie in Pose Mode.")
    switch(rig, rig.data.bones.active.name)
