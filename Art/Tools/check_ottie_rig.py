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
from ottie_poses import POSES, move, test_pose
from ottie_rig import COAT, RIG

NEUTRAL = TOOLS.parent / "Characters/Ottie.blend"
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


def main():
    check(
        bpy.app.background and RIG in bpy.data.objects,
        "Use the saved rig in background",
    )
    reference = compare_source()
    rig = bpy.data.objects[RIG]
    structure(rig)
    control_checks(rig)
    dynamic_checks(rig, reference)
    test_pose(rig, "Rest")
    print("Ottie rig checks passed")


if __name__ == "__main__":
    main()
