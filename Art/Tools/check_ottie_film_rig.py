"""Read-only checks for the film character's rig. Run in background.

Pass one or more sections after --. They are independent, so separate Blender
sessions can run them side by side: controls, neutral, poses, eyes, feet.
"""

import sys
from itertools import product
from math import radians
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from check_ottie import check
from check_ottie_rig import (
    components,
    evaluated,
    keying_checks,
    library_checks,
    matched_checks,
    max_length,
    positions,
    show_groom,
)
from ottie_film_rig import flexible
from ottie_fur_binding import arr
from ottie_poses import POSES, move, test_pose
from ottie_rig import COAT, RIG

NEUTRAL = TOOLS.parent / "Characters/Ottie.blend"
SKINNED = (COAT, "Film hand.L", "Film hand.R", "Film foot.L", "Film foot.R")
GROUND = ("Film foot", "Ball pad", "Toe pad", "Claw")


def shape(name):
    """World points, triangles and a search tree for one evaluated surface."""
    obj = bpy.data.objects[name]
    mesh = evaluated(obj).data
    mesh.calc_loop_triangles()
    tris = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get("vertices", tris.ravel())
    xyz = positions(obj)
    check(np.isfinite(xyz).all(), name)
    return (
        xyz,
        tris,
        BVHTree.FromPolygons(xyz.tolist(), tris.tolist(), all_triangles=True),
    )


def crossings(name, geo):
    """Count skin folds that pass through each other, outside the hidden caps."""
    _, tris, tree = geo
    pairs = np.array([p for p in tree.overlap(tree) if p[0] < p[1]])
    if len(pairs) and name != COAT:
        # The top of each paw is a closed cap buried inside the limb.
        z = np.array([v.co.z for v in bpy.data.objects[name].data.vertices])
        top = 0.444 if "hand" in name else 0.116
        pairs = pairs[z[tris[pairs[:, 0]]].min(axis=1) < top]
    if len(pairs) and name == COAT:
        # In a deep slide the nape rests on the back, out of sight below the head.
        rest = np.array(
            [v.co for v in bpy.data.objects["Rest | " + COAT].data.vertices]
        )
        x, y, z = np.abs(rest[tris[pairs]].mean(axis=2)).transpose(2, 0, 1)
        crease = (x < 0.05) & (y > 0.15) & (z > 0.32) & (z < 0.62)
        pairs = pairs[~crease.all(axis=1)]
    if not len(pairs):
        return 0
    a, b = tris[pairs[:, 0]], tris[pairs[:, 1]]
    shared = (a[:, :, None] == b[:, None, :]).any(axis=(1, 2))
    return int((~shared).sum())


def named(*starts):
    return [
        o.name
        for o in bpy.data.collections["Ottie"].all_objects
        if o.type == "MESH" and o.name.startswith(starts)
    ]


def neutral():
    """Rest pose against Ottie.blend, structure, weights and root carry."""
    dest = bpy.data.filepath
    bpy.ops.wm.open_mainfile(filepath=str(NEUTRAL), load_ui=False)
    reference = {o.name: positions(o) for o in components()}
    bpy.ops.wm.open_mainfile(filepath=dest, load_ui=False)
    show_groom()
    rig = bpy.data.objects[RIG]
    for name, xyz in reference.items():
        limit = 0.00012 if bpy.data.objects[name].type == "CURVES" else 0.000006
        gap = max_length(positions(bpy.data.objects[name]) - xyz)
        check(gap < limit, f"{name} moved {gap * 1000:.4f} mm in neutral")
    print(f"{len(reference)} neutral parts match")
    for name in named(""):
        obj = bpy.data.objects[name]
        if obj.parent_type == "BONE":
            continue
        check(obj.modifiers[0].type == "ARMATURE", f"{name} is not on the rig")
        for v in obj.data.vertices:
            total = sum(g.weight for g in v.groups)
            check(
                1 <= len(v.groups) <= 4 and abs(total - 1) < 1e-5,
                f"{name} weights {v.index}",
            )
    root = rig.pose.bones["Root"]
    move(root, (0.38, 1.06, 0.22))
    root.rotation_euler.z = radians(126)
    bpy.context.view_layer.update()
    m = np.asarray(root.matrix)
    start = {}
    for name in reference:
        start[name] = positions(bpy.data.objects[name])
    for name, xyz in reference.items():
        gap = max_length(start[name] - (xyz @ m[:3, :3].T + m[:3, 3]))
        check(gap < 0.00015, f"{name} did not follow Root, {gap * 1000:.3f} mm")
    print("Every part follows Root")


def hair_follows():
    """Every flexible root stays on its triangle and no strand stretches."""
    worst = 0.0
    for obj in bpy.data.collections["Groom"].objects:
        if obj.name == "Whiskers" or not flexible(obj.parent):
            continue
        data = evaluated(obj).data
        check(len(data.curves) == len(obj.data.curves), f"{obj.name} lost hair")
        skin = arr(evaluated(obj.parent).data.vertices, "co")
        rest = arr(bpy.data.objects["Rest | " + obj.parent.name].data.vertices, "co")
        index = arr(obj.data.attributes["Anchor vertices"].data).astype(np.int32)
        w = arr(obj.data.attributes["Anchor weights"].data)
        now = np.einsum("ij,ijk->ik", w, skin[index])
        was = np.einsum("ij,ijk->ik", w, rest[index])
        a = arr(data.position_data).reshape(-1, 4, 3)
        b = arr(obj.data.position_data).reshape(-1, 4, 3)
        # The root keeps its small distance from the anchor.
        drift = np.abs(
            np.linalg.norm(a[:, 0] - now, axis=1)
            - np.linalg.norm(b[:, 0] - was, axis=1)
        )
        worst = max(worst, drift.max())
        check(drift.max() < 5e-6, f"Detached {obj.name} by {drift.max()}")
        check(
            np.allclose(
                np.linalg.norm(np.diff(a, axis=1), axis=2),
                np.linalg.norm(np.diff(b, axis=1), axis=2),
                atol=2e-6,
            ),
            f"Stretched {obj.name}",
        )
    return worst


def surfaces(label, floor=True):
    """Skin folds, seams between parts, floor and glasses for the current pose."""
    failed = []
    geo = {n: shape(n) for n in SKINNED}
    for name, g in geo.items():
        count = crossings(name, g)
        # A crossing or two in a bent finger or toe crease sits under the fur.
        if count > (0 if name == COAT else 3):
            failed.append(f"{label}: {name} crosses itself {count} times")
    for side in "LR":
        hand, foot = geo[f"Film hand.{side}"], geo[f"Film foot.{side}"]
        for name, part in (("hand", hand), ("foot", foot)):
            if not part[2].overlap(geo[COAT][2]):
                failed.append(f"{label}: {name}.{side} left the coat")
        for part in named("Palm", "Finger", "Thumb"):
            if part.endswith(side) and not shape(part)[2].overlap(hand[2]):
                failed.append(f"{label}: {part} left the hand")
        for part in named("Ball", "Toe pad", "Claw"):
            if part.endswith(side) and not shape(part)[2].overlap(foot[2]):
                failed.append(f"{label}: {part} left the foot")
    if floor:
        low = min(positions(bpy.data.objects[n])[:, 2].min() for n in named(""))
        if low < -0.0008:
            failed.append(f"{label}: {low * 1000:.2f} mm under the floor")
    frames = [shape(o.name)[2] for o in bpy.data.collections["Glasses"].objects]
    eyes = [o.name for o in bpy.data.collections["Eyes"].objects]
    for name in [*eyes, "Film hand.L", "Film hand.R"]:
        tree = geo[name][2] if name in geo else shape(name)[2]
        if any(tree.overlap(f) for f in frames):
            failed.append(f"{label}: {name} touches the glasses")
    return failed


def poses(rig):
    show_groom()
    failed, peak = [], 0.0
    for name in POSES:
        for t in (0.5, 1.0) if name != "Rest" else (1.0,):
            test_pose(rig, name, t)
            failed += surfaces(f"{name} {t:g}")
        peak = max(peak, hair_follows())
    print(f"Peak root drift {peak * 1000:.5f} mm")
    return failed


def eyes(rig):
    """Gaze, blink and lifted frames in every combination."""
    failed = []
    face = rig.pose.bones["Face"]
    for dx, dz, shut in product((-0.11, 0, 0.11), (-0.075, 0, 0.075), (0, 0.5, 1)):
        test_pose(rig, "Rest")
        move(face, (dx, 0, dz))
        face["Blink"] = float(shut)
        rig.pose.bones["Glasses"].location.z = 0.009 * shut
        rig.update_tag()
        bpy.context.view_layer.update()
        label = f"Gaze {dx} {dz} blink {shut}"
        for side in "LR":
            ball = {
                n: shape(f"{n}.{side}")
                for n in ("Sclera", "Iris", "Cornea", "Upper lid", "Lower lid")
            }
            if ball["Iris"][2].overlap(ball["Cornea"][2]):
                failed.append(f"{label}: iris pierces cornea.{side}")
            for lid in ("Upper lid", "Lower lid"):
                # Rows 4 to 8 of the fold face outward. Its inner rows are
                # buried in the ball by design, as on the neutral model.
                face_rows = ball[lid][0][:671].reshape(11, 61, 3)[4:9, 6:55]
                for p in face_rows.reshape(-1, 3).tolist():
                    hit, normal, _, gap = ball["Cornea"][2].find_nearest(p)
                    inside = sum((a - b) * c for a, b, c in zip(p, hit, normal)) < 0
                    if inside and gap > 0.0001:
                        failed.append(
                            f"{label}: cornea through {lid}.{side} {gap * 1000:.2f} mm"
                        )
                        break
            if shut == 1:
                # From the front, only lids may cover the iris.
                points = ball["Iris"][0]
                front = points[points[:, 1] < points[:, 1].mean()][::12]
                for p in front:
                    start = (p[0], -0.6, p[2])
                    hits = [
                        ball[n][2].ray_cast(start, (0, 1, 0))[3]
                        for n in ("Upper lid", "Lower lid")
                    ]
                    if all(h is None or h > p[1] + 0.6 for h in hits):
                        failed.append(f"{label}: iris.{side} shows through the lids")
                        break
        frames = [shape(o.name)[2] for o in bpy.data.collections["Glasses"].objects]
        for o in bpy.data.collections["Eyes"].objects:
            tree = shape(o.name)[2]
            if any(tree.overlap(f) for f in frames):
                failed.append(f"{label}: {o.name} touches the glasses")
    return failed


def feet(rig):
    """Rock through heel strike and push-off, then lift the body."""
    failed, worst = [], 0.0
    for control, stop in (("Heel", -23), ("Roll", 40), ("Toes", 35)):
        for angle in np.linspace(0, stop, 13):
            test_pose(rig, "Rest")
            for side in "LR":
                rig.pose.bones[f"{control}.{side}"].rotation_euler.x = radians(angle)
            rig.update_tag()
            bpy.context.view_layer.update()
            for side in "LR":
                low = min(
                    positions(bpy.data.objects[n])[:, 2].min()
                    for n in named(*GROUND)
                    if n.endswith(side)
                )
                worst = max(worst, abs(low))
                if abs(low) > 0.0008:
                    failed.append(f"{control}.{side} {angle:.0f}: {low * 1000:.2f} mm")
    print(f"Largest gap or penetration while rocking {worst * 1000:.3f} mm")
    test_pose(rig, "Rest")
    soles = {n: positions(bpy.data.objects[n]) for n in named("Ball", "Toe pad")}
    drift = 0.0
    for height in np.linspace(0, 0.08, 17):
        move(rig.pose.bones["Body"], (0, 0, height))
        bpy.context.view_layer.update()
        for name, xyz in soles.items():
            drift = max(drift, max_length(positions(bpy.data.objects[name]) - xyz))
    print(f"Largest pad drift while the body lifts {drift * 1000:.4f} mm")
    if drift > 0.0001:
        failed.append(f"Pads drift {drift * 1000:.3f} mm")
    return failed


def main():
    check(bpy.app.background and RIG in bpy.data.objects, "Open the film rig")
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    known = ("controls", "neutral", "poses", "eyes", "feet")
    check(set(args) <= set(known), f"Sections are {known}")
    failed = []
    for section in args or known:
        rig = bpy.data.objects[RIG]
        if section == "controls":
            library_checks(rig)
            matched_checks(rig)
            keying_checks(rig)
        elif section == "neutral":
            neutral()
        else:
            failed += {"poses": poses, "eyes": eyes, "feet": feet}[section](rig)
        print(f"{section} done", flush=True)
    check(not failed, "\n".join(failed))
    print("PASS", *(args or known))


if __name__ == "__main__":
    main()
