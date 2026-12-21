"""Read-only motion and binding checks for a saved rig. Run in background."""

import sys
from itertools import product
from math import radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from check_ottie import check, check_maps, inspect
from ottie_fur_binding import arr
from ottie_poses import POSES, controls, move, prepare_pose, test_pose
from ottie_rig import COAT, RIG

NEUTRAL = TOOLS.parent / "Characters/Ottie-Storybook.blend"
HEAD = "Head | face and nape"


def evaluated(obj):
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())


def positions(obj):
    ev = evaluated(obj)
    co = (
        arr(ev.data.vertices, "co") if ev.type == "MESH" else arr(ev.data.position_data)
    )
    world = np.asarray(ev.matrix_world)
    return co @ world[:3, :3].T + world[:3, 3]


def max_length(x):
    return float(np.linalg.norm(x, axis=-1).max())


def components():
    return [
        o
        for o in bpy.data.collections["Ottie"].all_objects
        if o.type in {"CURVES", "MESH"}
    ]


def show_groom():
    group = bpy.data.collections["Groom"]
    group.hide_viewport = False
    layer = bpy.context.view_layer.layer_collection.children["Ottie"].children["Groom"]
    layer.hide_viewport = False
    for obj in group.objects:
        obj.hide_set(False)
    bpy.context.view_layer.update()


def compare_source():
    # Reload the rig from disk after reading the independent reference file.
    dest = bpy.data.filepath
    bpy.ops.wm.open_mainfile(filepath=str(NEUTRAL), load_ui=False)
    reference = {o.name: positions(o) for o in components()}
    textures = {
        im.name: bytes(im.packed_file.data) for im in bpy.data.images if im.packed_file
    }
    bpy.ops.wm.open_mainfile(filepath=dest, load_ui=False)
    show_groom()
    check(len(reference) == 110 and len(textures) == 23, "Unexpected source")
    for k, data in textures.items():
        check(
            bytes(bpy.data.images[k].packed_file.data) == data, f"Changed texture {k}"
        )
    for kind in ("MESH", "CURVES"):
        diff = {
            k: max_length(positions(bpy.data.objects[k]) - p)
            for k, p in reference.items()
            if bpy.data.objects[k].type == kind
        }
        worst = max(diff, key=diff.get)
        print(
            f"{kind} | worst neutral difference {1e3 * diff[worst]:.6f} mm on {worst}"
        )
        check(diff[worst] < 0.000006, f"{worst} moved in neutral")
    return reference


def structure(rig):
    missing = {
        p
        for p in bpy.utils.blend_paths(absolute=True, packed=False)
        if not Path(p).exists()
    }
    check(not missing, f"Missing {missing}")
    bones = rig.data.bones
    check(
        [b.name for b in bones if not b.parent] == ["Root"], "Expected one ground root"
    )
    for b in bones:
        if b.name.startswith("DEF-"):
            check(b.use_deform and b.parent.use_deform, b.name)
        elif b.name != "Root":
            check(not b.use_deform, f"{b.name} influences skin")
    for obj in components():
        if obj.type == "CURVES":
            check(
                obj.data.surface == obj.parent and obj.data.surface_uv_map == "UVMap",
                obj.name,
            )
            check_maps(obj.parent)
        else:
            if obj.name != COAT:
                check(
                    obj.parent == rig
                    and obj.parent_type == "BONE"
                    and obj.parent_bone.startswith("DEF-"),
                    obj.name,
                )
            inspect(obj, bpy.context.evaluated_depsgraph_get())
    coat = bpy.data.objects[COAT]
    check(
        coat.modifiers[0].object == rig
        and coat.modifiers[0].use_deform_preserve_volume,
        "Armature stack",
    )
    for v in coat.data.vertices:
        check(
            1 <= len(v.groups) <= 4 and abs(sum(g.weight for g in v.groups) - 1) < 1e-6,
            f"Coat weights {v.index}",
        )
        for group in v.groups:
            bone = bones[coat.vertex_groups[group.group].name]
            check(bone.use_deform and group.weight > 0, bone.name)
    print(
        f"{len(bones)} bones, {len(coat.data.vertices)} weighted cage vertices, 1 to 4 influences"
    )


def geometry(obj):
    """All surfaces have quads after the final subdivision."""
    ev = evaluated(obj)
    mesh = ev.data
    faces = np.empty((len(mesh.polygons), 4), np.int32)
    mesh.loops.foreach_get("vertex_index", faces.ravel())
    xyz = positions(obj)
    check(np.isfinite(xyz).all(), obj.name)
    return xyz, faces, BVHTree.FromPolygons(xyz.tolist(), faces.tolist())


def check_self(label, geometry):
    _, faces, tree = geometry
    hits = [
        (a, b)
        for a, b in tree.overlap(tree)
        if a < b and not set(faces[a]).intersection(faces[b])
    ]
    check(not hits, f"{label} has {len(hits)} self-intersections")


def coat_follows():
    """Check every curved strand on the articulated surfaces in local space.

    Hair on rigid parts has the same evaluated object transform as its skin.
    The two flexible surfaces instead carry a triangle and rest frame per root.
    """
    count = 0
    maximum = 0.0
    for obj in bpy.data.collections["Groom"].objects:
        data = evaluated(obj).data
        count += len(data.curves)
        check(len(data.curves) == len(obj.data.curves), obj.name)
        skin = evaluated(obj.parent)
        check(
            np.allclose(evaluated(obj).matrix_world, skin.matrix_world, atol=1e-6),
            obj.name,
        )
        if obj.parent.name not in (COAT, HEAD):
            check(not obj.modifiers, obj.name)
            continue
        index = arr(obj.data.attributes["Anchor vertices"].data).astype(np.int32)
        weights = arr(obj.data.attributes["Anchor weights"].data)
        expected = np.einsum(
            "ij,ijk->ik", weights, arr(skin.data.vertices, "co")[index]
        )
        points = arr(data.position_data).reshape(-1, 4, 3)
        normal = arr(data.attributes["Coat Normal"].data)
        delta = points[:, 0] + 0.0003 * normal - expected
        maximum = max(maximum, max_length(delta))
        check(max_length(delta) < 0.000002, f"Detached {obj.name}")
        edges = np.diff(points, axis=1)
        rest = np.diff(arr(obj.data.position_data).reshape(-1, 4, 3), axis=1)
        check(
            np.allclose(
                np.linalg.norm(edges, axis=2), np.linalg.norm(rest, axis=2), atol=1e-6
            ),
            f"Stretched {obj.name}",
        )
    check(count == 405399, f"Strand count {count}")
    return maximum


def contacts(label, body, extreme=False):
    tree = body[2]
    for side in "LR":
        for part in ("Thumb", "Toe 1", "Toe 2", "Toe 3"):
            ob = bpy.data.objects[f"{part}.{side}"]
            check(tree.overlap(geometry(ob)[2]), f"{label} detached {ob.name}")
    if not extreme:
        return
    frames = {o.name: geometry(o) for o in bpy.data.collections["Glasses"].objects}
    eyes = {o.name: geometry(o) for o in bpy.data.collections["Eyes"].objects}
    for (f, (_, _, a)), (e, (_, _, b)) in product(frames.items(), eyes.items()):
        check(not a.overlap(b), f"{label} {f} intersects {e}")
    for side in "LR":
        rim = frames["Orbit." + side][2]
        check(
            rim.overlap(frames["Keyhole bridge"][2])
            and rim.overlap(frames["Temple." + side][2]),
            label,
        )
        check(
            not tree.overlap(frames["Temple." + side][2]), f"{label} paw clips temple"
        )
        if label == "Reach":
            gap = min(tree.find_nearest(p)[3] for p in frames["Temple." + side][0])
            check(gap < 0.001, f"Missed temple {side} by {gap} m")
            print(
                f"Reach {side} | nearest sampled temple point {gap * 1000:.3f} mm from mitten"
            )
    for n, m in eyes.items():
        check_self(label + " " + n, m)
    for name in ("Inside smile", "Tongue", "Smile.L", "Smile.R", HEAD):
        check_self(label + " " + name, geometry(bpy.data.objects[name]))


def dynamic_checks(rig, reference):
    pose = rig.pose.bones
    body = bpy.data.objects[COAT]
    base = reference[COAT]
    sole = base[:, 2] < 1.0e-7
    check(sole.any(), "Ground plane")
    max_drift = max_anchor = 0.0
    for linear in (False, True):
        body.modifiers[0].use_deform_preserve_volume = not linear
        steps = 0
        for name in POSES:
            samples = [1] if name == "Rest" else [i / 10 for i in range(1, 11)]
            for t in samples:
                test_pose(rig, name, t)
                label = f"{name} {t:g}"
                g = geometry(body)
                check_self(label, g)
                check(
                    g[0][:, 2].min() > -0.00015,
                    f"{label} coat under floor {g[0][:, 2].min()}",
                )
                for side in "LR":
                    for j in (1, 2, 3):
                        foot = positions(bpy.data.objects[f"Toe {j}.{side}"])
                        check(
                            foot[:, 2].min() > -0.0001,
                            f"{label} toe through floor {side} {foot[:, 2].min()}",
                        )
                    if pose["Body"]["Foot IK." + side] == 1.0:
                        gap = (
                            pose["DEF-Foot." + side].head
                            - pose["MCH-Ankle." + side].head
                        ).length
                        check(gap < 0.00001, f"{label} {side} missed IK goal by {gap}")
                if name in {"Plant", "Bank", "Look back", "Reach", "Wink", "Blink"}:
                    drift = max_length(g[0][sole] - base[sole])
                    max_drift = max(max_drift, drift)
                    check(drift < 0.00001, f"{label} sole drift {drift}")
                if not linear and t == 1:
                    contacts(name, g, True)
                    max_anchor = max(max_anchor, coat_follows())
                steps += 1
        print(f"{'Linear' if linear else 'Preserve volume'} | {steps} pose samples")
    body.modifiers[0].use_deform_preserve_volume = True
    print(
        f"Peak sole drift {max_drift * 1000:.6f} mm, peak root residual {max_anchor * 1000:.6f} mm"
    )


def control_checks(rig):
    """Move the master and solve both sides independently of the pose library."""
    pose = rig.pose.bones
    test_pose(rig, "Rest")
    neutral = {o.name: positions(o) for o in components()}
    root = pose["Root"]
    move(root, (0.38, 1.06, 0.22))
    root.rotation_euler.z = radians(126)
    bpy.context.view_layer.update()
    m = np.asarray(root.matrix)
    for name, xyz in neutral.items():
        residual = max_length(
            positions(bpy.data.objects[name]) - (xyz @ m[:3, :3].T + m[:3, 3])
        )
        check(residual < 0.000006, f"Root carry {name} {residual}")
    print(f"Root carried {len(neutral)} meshes and hair objects")
    test_pose(rig, "Rest")
    original = pose["DEF-Tail 06"].tail.copy()
    for f in (0.5, 1.0):
        pose["Tail"]["Sweep"] = f
        rig.update_tag()
        bpy.context.view_layer.update()
        if f == 0.5:
            for i in range(1, 7):
                check(abs(pose[f"DEF-Tail {i:02d}"].tail.x) < 1.0e-6, "Straight tail")
        else:
            check(
                (
                    pose["DEF-Tail 06"].tail
                    - Vector((-original.x, original.y, original.z))
                ).length
                < 1.0e-6,
                "Mirrored tail",
            )
    for ext in (0.0, 0.15, 0.30):
        test_pose(rig, "Rest")
        move(pose["Body"], (0, 0, 0.14 * ext))
        for sign, s in ((1, "L"), (-1, "R")):
            pose["Body"]["Paw IK." + s] = 1.0
            pose["Body"]["Extension." + s] = ext
            move(pose["Paw IK." + s], (-0.009 * sign, -0.05, 0.068))
            move(pose["Elbow." + s], (0.024 * sign, -0.02, 0.025))
            move(pose["Knee." + s], (0.03 * sign, 0, 0))
        rig.update_tag()
        bpy.context.view_layer.update()
        for s in "LR":
            for driven, target in (
                ("DEF-Paw.", "Paw IK."),
                ("DEF-Foot.", "MCH-Ankle."),
            ):
                check(
                    (pose[driven + s].head - pose[target + s].head).length < 1.0e-5,
                    f"{target + s} at {ext}",
                )
        for pb in pose:
            if pb.bone.use_deform:
                rot = np.asarray(pb.matrix)[:3, :3]
                check(
                    np.allclose(rot.T @ rot, np.eye(3), atol=1e-5),
                    f"Shear in {pb.name}",
                )
        check_self(f"Extension at {ext}", geometry(bpy.data.objects[COAT]))
    print("Symmetric tail, paw IK, knee poles, leg extension and deform scales passed")
    test_pose(rig, "Rest")
    for dx, dz in product((-0.11, 0, 0.11), (-0.075, 0, 0.075)):
        move(pose["Face"], (dx, 0, dz))
        for blink in (0.0, 0.5, 1.0):
            pose["Face"]["Blink"] = blink
            pose["Glasses"].location.z = 0.009 * blink
            rig.update_tag()
            bpy.context.view_layer.update()
            contacts(
                f"Gaze {dx} {dz} and blink {blink}",
                geometry(bpy.data.objects[COAT]),
                True,
            )
    print("27 gaze, blink and frame lift combinations passed")
    test_pose(rig, "Rest")
    for name, xyz in neutral.items():
        check(
            max_length(positions(bpy.data.objects[name]) - xyz) < 0.000006,
            "Reset " + name,
        )


def library_checks(rig):
    """Compare every embedded pose with its source, including hidden controls."""
    check(rig.mode == "POSE" and bpy.context.object == rig, "Start in Pose Mode")
    for workspace in ("Layout", "Animation", "Scripting"):
        check(
            bpy.data.workspaces[workspace].object_mode == "POSE",
            workspace + " must keep Pose Mode",
        )
    check(not rig.animation_data.action, "Unexpected animation on the timeline")
    check(not any(b.select for b in rig.pose.bones), "Deselect all controls at startup")
    check(
        next(
            a.spaces.active for a in bpy.context.screen.areas if a.type == "VIEW_3D"
        ).show_region_asset_shelf,
        "Missing pose shelf",
    )
    layer = bpy.context.view_layer.layer_collection.children["Ottie"].children["Groom"]
    check(
        layer.hide_viewport and not layer.collection.hide_render,
        "Groom display defaults",
    )
    text = bpy.data.texts["Match limb.py"]
    check(
        text.as_string() == (TOOLS / "ottie_match.py").read_text()
        and not text.use_module,
        "Match helper differs or auto-runs",
    )
    check(
        "00 Rest" in bpy.data.texts["Ottie | Start here.txt"].as_string(),
        "In-file help",
    )
    buttons = controls(rig)
    for pb in buttons:
        shape = pb.custom_shape
        check(
            shape
            and len(shape.data.edges)
            and shape.hide_render
            and not shape.users_collection,
            pb.name,
        )
    for datablock in (rig, *bpy.data.shape_keys):
        for fcurve in datablock.animation_data.drivers:
            check(
                fcurve.driver.is_valid
                and fcurve.driver.is_simple_expression
                and fcurve.is_valid,
                fcurve.data_path,
            )

    def state():
        bones = np.array([b.matrix.copy() for b in rig.pose.bones])
        properties = [v for pb in buttons for v in pb.values()]
        return bones, np.array(properties)

    def apply(label):
        action = bpy.data.actions[label]
        check(
            action.asset_data and tuple(action.preview.image_size) == (256, 256),
            "Preview " + label,
        )
        check(len(action.slots) == 1 and tuple(action.frame_range) == (1, 1), label)
        rig.pose.apply_pose_from_action(action, evaluation_time=1.0)
        rig.update_tag()
        bpy.context.view_layer.update()

    for i, name in enumerate(POSES):
        prepare_pose(rig, name)
        expected, props = state()
        test_pose(rig, POSES[(i + 4) % len(POSES)])
        label = f"{i:02d} {name}"
        apply(label)
        check(
            rig.pose.bones["Foot IK.L"].hide == (name in ("Slide", "Stride", "Tuck")),
            "IK display " + name,
        )
        check(
            rig.pose.bones["Thigh.L"].hide != rig.pose.bones["Foot IK.L"].hide,
            "FK display " + name,
        )
        joints, loaded = state()
        check(np.max(np.abs(joints - expected)) < 1.0e-5, label + " transforms")
        check(np.max(np.abs(loaded - props)) < 1.0e-6, label + " properties")
    apply("00 Rest")
    for side in "LR":
        rig.pose.bones["Body"]["Paw IK." + side] = 1.0
        rig.update_tag()
        bpy.context.view_layer.update()
        check(
            rig.pose.bones["Arm." + side].hide
            and not rig.pose.bones["Paw IK." + side].hide,
            "Paw display " + side,
        )
    apply("00 Rest")
    print(
        f"{len(buttons)} selectable controls, {len(POSES)} pose assets and automatic IK / FK visibility passed"
    )


def reach_checks(rig):
    """Check the soft transition to a longer reach, and its explicit opt-out."""
    pose = rig.pose.bones
    test_pose(rig, "Rest")
    body = bpy.data.objects[COAT]
    neutral = positions(body)
    sole = neutral[:, 2] < 1e-7
    peak = 0.0
    for height in np.linspace(0, 0.08, 41):
        move(pose["Body"], (0, 0, height))
        bpy.context.view_layer.update()
        geo = geometry(body)
        check_self(f"Reach at {height} m", geo)
        peak = max(peak, max_length(geo[0][sole] - neutral[sole]))
        for side in "LR":
            check(1.0 <= pose["Thigh." + side].scale.y < 1.301, "Automatic reach limit")
    check(peak < 1.0e-5, f"Foot contact on rise {peak}")
    pose["Body"]["Auto reach"] = 0.0
    move(pose["Body"], (0, 0, 0.03))
    rig.update_tag()
    bpy.context.view_layer.update()
    for side in "LR":
        check(pose["Thigh." + side].scale.y == 1.0, "Free thigh")
        check(pose["DEF-Foot." + side].head.z > 0.065, "Unconstrained foot")
    print(
        f"41 body lifts | maximum sole drift {peak * 1.0e3:.6f} mm with automatic reach"
    )
    test_pose(rig, "Rest")


def rock_checks(rig):
    body = bpy.data.objects[COAT]
    worst = 0.0
    for origin, angle in (("Heel", -23), ("Roll", 40), ("Toes", 35)):
        test_pose(rig, "Rest")
        for theta in np.linspace(0, angle, 13):
            for side in "LR":
                pb = rig.pose.bones[origin + "." + side]
                pb.rotation_euler.x = radians(theta)
            bpy.context.view_layer.update()
            geo = geometry(body)
            check_self(f"{origin} {theta:g}", geo)
            for sign in (-1, 1):
                one = geo[0][sign * geo[0][:, 0] > 0.05]
                gap = abs(one[:, 2].min())
                worst = max(worst, gap)
                check(gap < 0.00015, f"{origin} ground contact {theta:g} {gap}")
            if theta == angle:
                contacts(origin, geo)
    print(
        f"39 paired foot pivot samples | maximum distance from floor {1000 * worst:.4f} mm"
    )
    test_pose(rig, "Rest")


def matched_checks(rig):
    """Stored poses should hold when switching. Manually matched limbs too."""
    from ottie_match import switch

    def state():
        return np.array([b.matrix.copy() for b in rig.pose.bones if b.bone.use_deform])

    body = rig.pose.bones["Body"]
    worst = 0.0
    for i, name in enumerate(POSES):
        test_pose(rig, name)
        reference = state()
        action = bpy.data.actions[f"{i:02d} {name}"]
        rig.pose.apply_pose_from_action(action, evaluation_time=1.0)
        rig.update_tag()
        bpy.context.view_layer.update()
        check(
            np.max(np.abs(state() - reference)) < 1e-5,
            "Asset changed visible joints " + name,
        )
        for _ in range(2):
            for side in "LR":
                for target in ("Foot IK.", "Paw IK."):
                    key = target + side
                    body[key] = 1.0 - body[key]
                    rig.update_tag()
                    bpy.context.view_layer.update()
                    worst = max(worst, float(np.max(np.abs(state() - reference))))
                    check(worst < 1e-5, f"Preset switch {name} {key} {worst}")
        test_pose(rig, name)
        for _ in range(2):
            for control in ("Thigh.R", "Thigh.L", "Arm.L", "Arm.R"):
                switch(rig, control)
                worst = max(worst, float(np.max(np.abs(state() - reference))))
                check(worst < 1e-5, f"Manual match {name} {control} {worst}")
        for pb in rig.pose.bones:
            pb.select = False
    test_pose(rig, "Rest")
    print(
        f"88 preset and 88 manual IK / FK changes | maximum matrix difference {worst:.8f}"
    )

    # Additional off-library checks. Aim a nearly straight leg with a moving
    # root, then round-trip through a foot rock and a rotated paw target.
    from mathutils import Matrix
    from ottie_poses import turn

    pose = rig.pose.bones
    for angle in (-70, -60, -55, -54, -50, -40, -30):
        test_pose(rig, "Rest")
        pose["Root"].rotation_euler.z = radians(24)
        pose["Body"]["Foot IK.L"] = 0.0
        turn(pose["Shin.L"], Matrix.Rotation(radians(angle), 3, "X"))
        rig.update_tag()
        bpy.context.view_layer.update()
        reference = state()
        switch(rig, "Shin.L")
        check(pose["Foot IK.L"]["Knee ease"] == 0.0, "Straight knee match")
        check(np.max(np.abs(state() - reference)) < 5e-5, f"Straight knee {angle}")
    for control in ("Roll.R", "Paw IK.L"):
        test_pose(rig, "Rest")
        pose["Roll.R"].rotation_euler.x = radians(25)
        pose["Body"]["Paw IK.L"] = 1.0
        move(pose["Paw IK.L"], (-0.032, -0.084, 0.109))
        pose["Paw IK.L"]["Upper twist"] = 0.3
        turn(pose["Paw IK.L"], Matrix.Rotation(0.2, 3, "X"))
        rig.update_tag()
        bpy.context.view_layer.update()
        reference = state()
        for _ in range(2):
            switch(rig, control)
            check(
                np.max(np.abs(state() - reference)) < 1.0e-5,
                "Off-library match " + control,
            )
    for pb in pose:
        pb.select = False
    test_pose(rig, "Rest")
    print("Near-straight knees, rolled foot and rotated paw match passed")


def keying_checks(rig):
    """Key, scrub and inspect new actions in memory only. No writes to disk."""
    from bpy_extras.anim_utils import action_get_channelbag_for_slot

    scene = bpy.context.scene
    check(
        scene.keying_sets.active is None
        and not scene.tool_settings.use_keyframe_insert_auto,
        "Keying defaults",
    )
    area = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    sets = list(scene.keying_sets)
    check(len(sets) == 4, "Expected four custom keying sets")
    for ks in sets:
        test_pose(rig, "Rest")
        with bpy.context.temp_override(area=area, region=region):
            for frame, name in (
                (1, "Rest"),
                (13, "Wink"),
                (25, "Stride"),
                (37, "Rest"),
            ):
                scene.frame_set(frame)
                test_pose(rig, name)
                result = bpy.ops.anim.keyframe_insert_by_name(type=ks.bl_idname)
                check("FINISHED" in result, "Failed to key " + ks.bl_label)
        action = rig.animation_data.action
        bag = action_get_channelbag_for_slot(action, rig.animation_data.action_slot)
        check(len(bag.fcurves) == len(ks.paths), ks.bl_label)
        for fc in bag.fcurves:
            check(
                len(fc.keyframe_points) == 4
                and "DEF-" not in fc.data_path
                and "MCH-" not in fc.data_path,
                fc.data_path,
            )
        for frame in (1, 7, 13, 19, 25, 31, 37):
            scene.frame_set(frame)
            if ks.bl_idname in ("OttieFace", "OttieAll"):
                if frame in (1, 13, 25, 37):
                    check(
                        abs(rig.pose.bones["Face"]["Wink.L"] - float(frame == 13))
                        < 1.0e-5,
                        "Wink key",
                    )
                if frame == 7:
                    check(
                        0.1 < rig.pose.bones["Face"]["Wink.L"] < 0.9,
                        "Blink interpolation",
                    )
            if ks.bl_idname in ("OttieFeet", "OttieAll") and frame in (13, 25, 37):
                check(
                    rig.pose.bones["Thigh.L"].hide == (frame != 25),
                    "Keyed IK visibility",
                )
            if ks.bl_idname in ("OttieTail", "OttieAll") and frame == 25:
                check(abs(rig.pose.bones["Tail"]["Sweep"] - 0.085) < 1e-5, "Tail key")
        print(f"{ks.bl_label} | keyed and scrubbed {len(ks.paths)} channels")
        rig.animation_data.action = None
        bpy.data.actions.remove(action)
    scene.frame_set(1)
    test_pose(rig, "Rest")


def frame_margin(xyz):
    cam = bpy.context.scene.camera
    m = np.asarray(cam.matrix_world.inverted())
    uv = (xyz @ m[:2, :3].T + m[:2, 3]) / cam.data.ortho_scale
    return 0.5 - np.max(np.abs(uv))


def reel_checks(rig):
    """Check the exact control samples and framing used for the review."""
    from render_ottie_rig import SHOTS, frame_shot, sweep, vertices

    body = bpy.data.objects[COAT]
    test_pose(rig, "Rest")
    rest = positions(body)
    margin = 1.0
    for name in POSES:
        test_pose(rig, name)
        margin = min(margin, frame_margin(vertices()))
    check(margin > 0.04, f"Default studio framing {margin}")
    print(f"F12 mesh margin across library {margin:.1%}")
    margin = 1.0
    for linear in (False, True):
        body.modifiers[0].use_deform_preserve_volume = not linear
        count = sampled = 0
        for angles, probes in SHOTS:
            if not linear:
                frame_shot(angles, probes)
            previous = None
            for name, amount in sweep(probes):
                count += 1
                if (name, amount) == previous:
                    continue
                previous = (name, amount)
                sampled += 1
                test_pose(rig, name, amount)
                g = geometry(body)
                label = f"Review {count} | {name}"
                check_self(label, g)
                contacts(label, g)
                if linear:
                    floor = min(
                        positions(o)[:, 2].min()
                        for o in bpy.data.collections["Coat and paws"].objects
                    )
                else:
                    xyz = vertices()
                    floor = xyz[:, 2].min()
                    # Upper body close-ups intentionally crop the limbs.
                    if name in ("Reach", "Wink", "Blink"):
                        xyz = np.concatenate(
                            [
                                positions(o)
                                for group in (
                                    "Face",
                                    "Glasses",
                                    "Eyes",
                                    "Crown and cheeks",
                                )
                                for o in bpy.data.collections[group].objects
                            ]
                        )
                    margin = min(margin, frame_margin(xyz))
                    check(margin > 0.025, f"{label} crop {margin}")
                check(floor > -0.00015, f"{label} floor {floor}")
                # The neckline is designed to meet the skull. No other
                # point of the body or tail should enter the head.
                head = geometry(bpy.data.objects[HEAD])[2]
                neck = g[2].overlap(head)
                check(
                    neck and rest[g[1][np.asarray(neck)[:, 0]], 2].min() > 0.51,
                    label + " head contact",
                )
                if name in ("Reach", "Stride", "Wink", "Tuck", "Slide"):
                    hands = [
                        g[2],
                        *(geometry(bpy.data.objects["Thumb." + s])[2] for s in "LR"),
                    ]
                    for collection in ("Glasses", "Eyes"):
                        for part in bpy.data.collections[collection].objects:
                            tree = geometry(part)[2]
                            check(
                                not any(a.overlap(tree) for a in hands),
                                label + " hand vs " + part.name,
                            )
            print(f"Through {count} | {probes[-1][0]}", flush=True)
        print(f"Linear={linear} | {count} frames including holds, {sampled} evaluated")
    print(f"Studio review mesh margin {margin:.1%}")


def main():
    check(
        bpy.app.background and RIG in bpy.data.objects,
        "Use the saved rig in background",
    )
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if args == ["reel"]:
        reel_checks(bpy.data.objects[RIG])
        return
    if args:
        raise ValueError(
            "Use no arguments for rig checks or -- reel for review frame checks."
        )
    library_checks(bpy.data.objects[RIG])
    matched_checks(bpy.data.objects[RIG])
    keying_checks(bpy.data.objects[RIG])
    rock_checks(bpy.data.objects[RIG])
    reach_checks(bpy.data.objects[RIG])
    reference = compare_source()
    rig = bpy.data.objects[RIG]
    structure(rig)
    control_checks(rig)
    dynamic_checks(rig, reference)
    test_pose(rig, "Rest")
    print("Ottie rig checks passed")


if __name__ == "__main__":
    main()
