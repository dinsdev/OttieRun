"""Check the big log in the draft or the published grove, and that nothing else changed.

git cat-file --filters HEAD:Art/World/Grove.blend > .work/grove-11/Head.blend
Blender --factory-startup -b .work/grove-11/Grove.blend --python-exit-code 1 \
    -P Art/Tools/check_grove_big_log.py -- .work/grove-11/Head.blend

Without the second file it checks only the log. The three packed pieces in .work/grove-11 are
checked too, every level against the height and the width that the rules use. Nothing is saved.
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_grove_boulder as boulder
from big_log_assets import HIGH, PIECE, PIECES, RAMP, WIDE, big_log, over, rise
from check_ottie import check, read_values
from grove import ROOT
from grove_obstacles import BIG_LOG, HAZARDS, LIBRARY
from review_grove_boulder import unpack

WORK = ROOT / ".work/grove-11"
# Triangles of one piece, near, further off and far away. The trunk's near level has 10,045.
MOST = (8000, 3400, 900)
# How far what he runs on may lie under and over the height in the rules, on each level.
UNDER, OVER = (0.03, 0.04, 0.07), (0.05, 0.05, 0.06)


def rule(kind, s):
    return rise(s) if kind == "ramp" else np.full(np.shape(s), HIGH)


def walk(kind, points, faces, under, over, what):
    """Rays from above. His feet stay within 0.3 m of the middle, and cross the round shoulder only on the way off."""
    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist())
    low, high = 9, -9
    for s in np.linspace(0.12, PIECE - 0.02, 60):
        for x in np.linspace(-0.45, 0.45, 13):
            spot, _, _, _ = tree.ray_cast(Vector((x, -s, 3)), Vector((0, 0, -1)))
            check(spot is not None, f"{what} has a hole at {x:.2f}, {s:.2f}")
            off = spot.z - float(rule(kind, s))
            check(-0.08 < off < over, f"{what} lies {off:.3f} m off the rule at {x:.2f}, {s:.2f}")
            if abs(x) < 0.31:
                low, high = min(low, off), max(high, off)
    check(low > -under and high < over, f"{what} lies {low:.3f} to {high:.3f} m off the rule")
    return low, high


def shut(kind, points, faces, what, far):
    """No ray from the front or from either side gets into the log. A loose leaf does not count as a wall.

    The game draws both sides of a face. Far off, one that is folded over at the foot of the ramp may stay.
    """
    faces = faces[np.bincount(faces.ravel())[faces].max(axis=1) > 2]
    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist())
    a, b, c = (points[faces[:, i]] for i in range(3))
    out = np.cross(b - a, c - a)
    rays = []
    for s in np.linspace(0.1, PIECE - 0.05, 40):
        top = float(rule(kind, s))
        for z in np.linspace(0.04, max(top - 0.06, 0.05), 8):
            if z < top - 0.05:
                rays += [((hand * 2, -s, z), (-hand, 0, 0)) for hand in (1, -1)]
    if kind != "middle":
        for x in np.linspace(-0.68, 0.68, 25):
            for z in np.linspace(0.06, 0.88, 20):
                if z < over(x) - 0.08:
                    rays.append(((x, 3, z), (0, -1, 0)))
    for start, way in rays:
        spot, _, face, _ = tree.ray_cast(Vector(start), Vector(way))
        if spot is None:
            check(False, f"{what} has a hole seen from {np.round(start, 2)}")
        check(far or out[face] @ np.array(way) < 1e-9, f"{what} shows its inside from {np.round(start, 2)}")


def halves(points, s):
    """The cut through the log at s, as the widest and highest point near it."""
    near = abs(-points[:, 1] - s) < 0.03
    return abs(points[near, 0]).max(), points[near, 2].max()


def library():
    room = bpy.data.scenes[LIBRARY]
    for kind, name in BIG_LOG.items():
        ob = room.objects[name]
        check([s.name for s in ob.users_scene] == [LIBRARY], f"{name} belongs only in the library")
        check(name not in bpy.data.collections[HAZARDS].objects, f"{name} stands on the trail")
        check(ob.data.name == name and ob.asset_data and not ob.modifiers and not ob.parent, f"{name} must be plain")
        others = [o for o in room.objects if o.name != name and o.type == "MESH" and not o.parent]
        check(all(abs(o.location.x - ob.location.x) > 1.9 for o in others), f"{name} overlaps a neighbor")
        mesh = ob.data
        mesh.calc_loop_triangles()
        xyz = read_values(mesh.vertices, "co", 3)
        tris = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
        check(np.isfinite(xyz).all(), "Broken points")
        check(abs(xyz[:, 0]).max() <= 0.91, f"{name} is {abs(xyz[:, 0]).max():.3f} m to a side")
        check(xyz[:, 2].min() > -0.001 and xyz[:, 2].max() < HIGH + 0.07, f"{name} reaches from {xyz[:, 2].min():.3f} to {xyz[:, 2].max():.3f} m")
        low, high = walk(kind, xyz, tris, 0.03, 0.07, name)
        print(f"{name}: {len(tris):,} triangles, {abs(xyz[:, 0]).max():.3f} m to a side, what he runs on is {low:.3f} to {high:.3f} m off the rule")


def packed():
    ends = {}
    for kind in PIECES:
        info, levels = unpack(WORK / f"Big log {kind}.grove")
        check(info["name"] == f"Big log {kind}" and len(levels) == 3, "Header")
        for k, (rows, faces) in enumerate(levels):
            what = f"Big log {kind}, level {k}"
            p = rows["place"].astype(float)
            xyz = np.column_stack((-p[:, 0], -p[:, 2], p[:, 1]))
            check(len(faces) <= MOST[k], f"{what} has {len(faces):,} triangles")
            check(abs(xyz[:, 0]).max() <= 0.91 and abs(xyz[:, 0]).max() > WIDE / 2 - 0.05, f"{what} is {abs(xyz[:, 0]).max():.3f} m to a side")
            low, high = walk(kind, xyz, faces, UNDER[k], OVER[k], what)
            shut(kind, xyz, faces, what, k == 2)
            for s in (0, PIECE):
                if s or kind == "middle":
                    ends[kind, k, s] = halves(xyz, s)
            print(f"{what}: {len(faces):,} triangles, {abs(xyz[:, 0]).max():.3f} m to a side, {low:.3f} to {high:.3f} m off the rule")
        if kind != "middle":
            cells = int(len(info["under"]) ** 0.5)
            under = np.array(info["under"]).reshape(cells, cells)
            check(under.min() < 0.45 and under[0].min() == 1 and under[:, [0, -1]].min() == 1, f"Shade under the {kind}")
    every = np.array(list(ends.values()))
    check(np.ptp(every, axis=0).max() < 0.05, f"The pieces do not meet, {np.ptp(every, axis=0).round(3)}")
    # The way up and the wall must not look alike: pale wood in the middle of one, moss on the other.
    look = {k: {p.sort: p for p in big_log(k)} for k in ("ramp", "blunt")}
    ramp, blunt = look["ramp"]["cut"], look["blunt"]["cut"]
    check(abs(ramp.points[:, 0]).min() > 0.29 and abs(blunt.points[:, 0]).min() < 0.01, "The two ends")
    check((-ramp.points[:, 1]).max() > RAMP * 0.6 and np.ptp(blunt.points[:, 1]) < 0.05, "The two ends")


def main():
    if not (bpy.app.background and bpy.data.filepath):
        raise ValueError("Open the draft or the published grove in a fresh background session.")
    words = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    boulder.linked()
    library()
    packed()
    if words:
        names = set(BIG_LOG.values())
        boulder.NEW = {"objects": names, "meshes": names}
        now = boulder.snapshot()
        bpy.ops.wm.open_mainfile(filepath=str(Path(words[0]).resolve()), load_ui=False)
        before = boulder.snapshot()
        extra, gone = sorted(set(now) - set(before)), sorted(set(before) - set(now))
        changed = sorted(k for k in now.keys() & before.keys() if now[k] != before[k])
        check(not (extra or gone or changed), f"New {extra[:9]}, gone {gone[:9]}, changed {changed[:9]}")
        print(f"Unchanged since HEAD: {len(now)} blocks")
    print("BIG LOG OK")


if __name__ == "__main__":
    main()
