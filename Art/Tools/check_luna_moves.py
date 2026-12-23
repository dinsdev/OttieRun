"""Hard facts about Luna's Crouch, Bound and Tag. Every number is measured on the skin.

    blender --factory-startup -b --python-exit-code 1 -P check_luna_moves.py -- BLEND MODULE [table]

BLEND comes from the file named by MODULE, for example `luna_crouch`. `table`
also prints the legs and the main masses for every frame.
"""

import importlib
import itertools
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_moves as moves
import luna_rig as lr
from check_luna_run import bone, shapes, spot
from luna import UNIT

MM = 1000 / UNIT
FAILED = []
# Largest change of a control in one frame, and of that change to the next one.
# Paws have their own test, because a landing is a corner on purpose.
PACE = {"move": (14, 6), "turn": (13, 6.5), "slider": (0.2, 0.15)}
SNAP = {
    "Blink": (0.45, 0.35), "Look": (42, 32), "Ear": (24, 26), "Brow": (2.5, 1.5),
    "Mouth": (2.5, 1.5), "Front toes": (12, 9), "Hind toes": (12, 9),
    "Front ankle": (12, 9), "Hind ankle": (12, 9), "Swing": (0.6, 0.3), "Curl": (0.6, 0.3),
}  # fmt: skip


def expect(ok, text):
    print(("ok    " if ok else "FAIL  ") + text, flush=True)
    if not ok:
        FAILED.append(text)


def at(t):
    """Show a time in frames after the start of the clip."""
    bpy.context.scene.frame_set(int(np.floor(t + 1e-9)) + 1, subframe=max(0, t % 1))


def use(rig, action):
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]


def ends(rig, clip, skin, graph):
    """The clip repeats, or meets the actions on both sides in pose and speed."""
    action = bpy.data.actions[clip.name]
    expect(action.use_cyclic == clip.loop, f"Loops: {clip.loop}")
    if clip.loop:
        pairs = [("the start", (action, 1, 1), (action, clip.frames + 1, -1))]
    else:
        (a, fa), (b, fb) = clip.start, clip.end
        pairs = [
            (f"{a.NAME} {fa}", (bpy.data.actions[a.NAME], fa, 1), (action, 1, 1)),
            (f"{b.NAME} {fb}", (action, clip.frames + 1, -1), (bpy.data.actions[b.NAME], fb, -1)),
        ]  # fmt: skip
    for what, first, second in pairs:
        cloud, speed = [], []
        for act, frame, side in (first, second):
            use(rig, act)
            speed.append(moves.join(rig, act, frame, side))
            bpy.context.scene.frame_set(frame)
            cloud.append(shapes(graph, skin))
        gap = np.linalg.norm(cloud[0] - cloud[1], axis=1).max() * MM
        rush, worst = max(
            (abs(speed[0][k][1] - speed[1][k][1]), k)
            for k in speed[0]
            if k[1] in ("move", "turn")
        )
        expect(gap < 0.25, f"Meets {what}: skin within {gap:.4f} mm")
        expect(
            rush < 0.35,
            f"Meets {what}: speeds within {rush:.3f} a frame, worst {worst}",
        )
    use(rig, action)


def soles(skin):
    """Points of each paw's underside: skin and pads, at rest."""
    rest = lr.points_of(skin)
    out = {}
    for label in moves.LIMBS:
        leg, side = label.split(".")
        s = 1 if side == "L" else -1
        part = (rest[:, 2] < 14) & (rest[:, 0] * s > 0)
        part &= (rest[:, 1] < 0) == (leg == "Front")
        pads = [o for o in bpy.data.objects
                if o.name.startswith("Pad") and o.name.endswith(leg[0] + side)]  # fmt: skip
        out[label] = np.flatnonzero(part), pads
    return out


def ground(rig, clip, skin, graph):
    """Planted paws hold their spot in the world, and nothing sinks into the floor."""
    under = soles(skin)
    lowest, worst = {}, {}
    # Quarter frames on short plants, where paws roll. Longer holds barely move.
    for paw in clip.paws:
        index, pads = under[paw.label]
        for plant in paw.plants:
            span = plant.end - plant.start
            steps = np.linspace(plant.start, plant.end, min(span * 4, 60) + 1)
            # The path is stored in fine steps. Between them a still paw seems to slip.
            steps = np.unique(np.round(steps * moves.FINE)) / moves.FINE
            cloud = []
            for t in steps:
                at(t)
                p = np.concatenate(
                    [shapes(graph, skin)[index], *(shapes(graph, o) for o in pads)]
                )
                i = min(round(t * moves.FINE), len(clip.path.go) - 1)
                x, y = clip.path.to_ground((p[:, 0], p[:, 1]), i)
                cloud.append(np.stack([x, y, p[:, 2]], 1))
            slip = 0
            for p, q in itertools.pairwise(cloud):
                # A rolling paw changes its point of support. Follow the loaded one.
                j = np.argmin(p[:, 2] + q[:, 2])
                slip += np.linalg.norm(q[j, :2] - p[j, :2]) * MM
            low = np.array([p[:, 2].min() for p in cloud]) * MM
            expect(slip < 3 and np.abs(low).max() < 2,
                   f"{paw.label} on the ground {plant.start} to {plant.end}: slips {slip:.2f} mm, "
                   f"lowest point {low.min():+.2f} to {low.max():+.2f} mm")  # fmt: skip
    rest = lr.points_of(skin)
    feet = np.unique(np.concatenate([i for i, _ in under.values()]))
    other = np.setdiff1d(np.arange(len(rest)), feet)
    step = 0.5 if clip.frames < 100 else 2
    for t in np.arange(0, clip.frames + 1e-6, step):
        at(t)
        z = shapes(graph, skin)[:, 2]
        for name, part in (("body", other), ("paws", feet)):
            k = part[z[part].argmin()]
            low = z[k] * MM
            if low < worst.get(name, (99,))[0]:
                worst[name] = (low, t, rest[k].round())
        for label, (_, pads) in under.items():
            low = min(shapes(graph, o)[:, 2].min() for o in pads) * MM
            if low < lowest.get(label, (99, 0))[0]:
                lowest[label] = low, t
    expect(worst["body"][0] > -1 and worst["paws"][0] > -2,
           "Lowest skin: " + ", ".join(f"{k} {v:+.1f} mm at {t:g}, sculpt point {p}" for k, (v, t, p) in worst.items()))  # fmt: skip
    expect(min(v for v, _ in lowest.values()) > -2,
           "Lowest pads: " + ", ".join(f"{k} {v:+.1f} mm at {t:g}" for k, (v, t) in lowest.items()))  # fmt: skip


def reach(rig, clip, table):
    """No leg overreaches, snaps straight or bends the wrong way."""
    times = np.arange(0, clip.frames + 1e-6, 0.5 if clip.frames < 100 else 1)
    angle = np.zeros((len(times), 4))
    size, way = np.ones_like(angle), np.ones_like(angle)
    for i, t in enumerate(times):
        at(t)
        for k, label in enumerate(moves.LIMBS):
            leg, side = label.split(".")
            top, low, paw = lr.LEGS[leg][:3]
            a, b, c = (spot(rig, f"MCH-{n}.{side}") for n in (top, low, paw))
            u, v = a - b, c - b
            angle[i, k] = np.degrees(
                np.arccos(u @ v / np.linalg.norm(u) / np.linalg.norm(v))
            )
            size[i, k] = np.linalg.norm(bone(rig, f"MCH-{top}.{side}")[:3, 1])
            across = bone(rig, f"MCH-{leg} plane.{side}")[:3, 0]
            sign = -1 if leg == "Hind" else 1
            way[i, k] = (
                np.cross(c - a, b - a) @ across * sign / np.linalg.norm(c - a) ** 2
            )
    if table:
        print("time  " + "  ".join(f"{k:>7} bend size" for k in moves.LIMBS))
        for t, a, s in zip(times, angle, size):
            print(f"{t:5.1f} " + "  ".join(f"{x:12.0f} {y:.3f}" for x, y in zip(a, s)))

    def when(values, pick):
        i = getattr(values, pick)(axis=0)
        return ", ".join(
            f"{n} {values[j, k]:.3g} at {times[j]:g}"
            for k, (n, j) in enumerate(zip(moves.LIMBS, i))
        )

    expect(size.max() < 1.10, "Longest legs " + when(size, "argmax"))
    expect(size.min() > 0.80, "Shortest legs " + when(size, "argmin"))
    expect(angle.min() > 50, "Sharpest bends " + when(angle, "argmin"))
    snap = np.abs(np.diff(angle, axis=0)) / (times[1] - times[0])
    expect(
        snap.max() < 60,
        "Fastest knees and elbows, degrees a frame: " + when(snap, "argmax"),
    )


def triangles(skin):
    """Parts of the skin that may not pass through each other."""
    rest = lr.points_of(skin)
    skin.data.calc_loop_triangles()
    tris = np.empty(len(skin.data.loop_triangles) * 3, np.int32)
    skin.data.loop_triangles.foreach_get("vertices", tris)
    tris = tris.reshape(-1, 3)
    x, y, z = rest[tris].mean(axis=1).T
    sets = {
        label: tris[
            (z < 85) & (x * (1 if label[-1] == "L" else -1) > 0)
            & ((y < 0) == label.startswith("Front"))
        ]
        for label in moves.LIMBS
    }  # fmt: skip
    sets["belly"] = tris[(z > 150) & (np.abs(y) < 60) & (np.abs(x) < 60)]
    sets["tail"] = tris[(y > 150) & (z > 330)]
    sets["head"] = tris[(z > 350) & (y < -60)]
    return sets


def tree(co, tris):
    used, back = np.unique(tris, return_inverse=True)
    return BVHTree.FromPolygons(
        co[used].tolist(), back.reshape(-1, 3).tolist(), all_triangles=True
    )


def crossing(clip, skin, graph):
    """Triangles of one paw inside another, the belly, the head or the tail."""
    sets = triangles(skin)
    hits, bad = {}, 0
    for t in np.arange(0, clip.frames + 1e-6, 0.5 if clip.frames < 100 else 2):
        at(t)
        co = shapes(graph, skin)
        trees = {k: tree(co, q) for k, q in sets.items()}
        for a, b in itertools.combinations(sets, 2):
            if (a, b) == ("belly", "head"):
                continue  # The locks on her nape rest on her back.
            n = len(trees[a].overlap(trees[b]))
            if n:
                hits.setdefault((a, b), []).append(f"{t:g}:{n}")
                bad += n
    for (a, b), found in hits.items():
        print(f"      {a} and {b} touch at {' '.join(found[:24])}")
    expect(
        bad == 0,
        f"Paws, belly, head and tail clear each other, {bad} crossing triangles",
    )


def pace(rig, clip, table):
    """No control jumps, and the main masses speed up and slow down evenly."""
    frames = np.arange(1, clip.frames + 2)
    quick, paws = [], []
    for curve in moves.curves(bpy.data.actions[clip.name]):
        if len(curve.keyframe_points) == 1:
            continue
        name, path = curve.group.name, curve.data_path
        kind = {"location": "move", "rotation_euler": "turn"}.get(path.split(".")[-1])
        kind = kind or path.split('["')[-1][:-2]
        size = {"move": UNIT, "turn": 180 / np.pi}.get(kind, 1)
        v = np.array([curve.evaluate(f) for f in frames]) * size
        d = np.diff(v)
        dd = np.diff(d)
        if any(k in name for k in (" paw", " roll")):
            paws.append((np.abs(d).max(), kind, name, "xyz"[curve.array_index], int(np.abs(d).argmax())))  # fmt: skip
            continue
        limits = next((v for k, v in SNAP.items() if name.startswith(k) or kind.startswith(k)), None)  # fmt: skip
        limits = limits or PACE.get(kind, PACE["slider"])
        for what, found, limit in (("step", d, limits[0]), ("change", dd, limits[1])):
            i = int(np.abs(found).argmax())
            if abs(found[i]) > limit:
                quick.append(f"{name} {kind} {'xyz'[curve.array_index]} {what} {found[i]:.2f} over {limit} at {i}")  # fmt: skip
    expect(
        not quick,
        "No control jumps" + "".join(f"\n        {q}" for q in sorted(quick)),
    )
    for kind, limit in (("move", 95), ("turn", 45)):
        f = max((p for p in paws if p[1] == kind), default=(0, kind, "", "", 0))
        expect(
            f[0] < limit,
            f"Fastest paw {kind}: {f[2]} {f[3]} {f[0]:.0f} a frame at {f[4]}",
        )
    names = ("Pelvis", "Chest", "Head", "Tail 9")
    path = []
    for f in frames:
        at(f - 1.0)
        path.append([spot(rig, "DEF-" + n) for n in names])
    path = np.array(path)
    step = np.linalg.norm(np.diff(path, axis=0), axis=2)
    if table:
        print("frame " + " ".join(f"{n:>20}" for n in names) + "   (x, y, z, travel)")
        for i, f in enumerate(frames[:-1]):
            print(f"{f - 1:5d} " + " ".join(f"{p[0]:5.0f}{p[1]:5.0f}{p[2]:5.0f}{s:5.1f}" for p, s in zip(path[i], step[i])))  # fmt: skip
    # Second differences of the place itself, so a change of direction counts.
    shove = np.linalg.norm(np.diff(path, n=2, axis=0), axis=2)
    for k, n in enumerate(names):
        i = int(shove[:, k].argmax())
        limit = 14 if n == "Tail 9" else 7
        expect(
            shove[:, k].max() < limit,
            f"{n} is pushed at most {shove[i, k]:.1f} units a frame each frame, at {i + 1}",
        )
    still = np.array(rig.pose.bones["Root"].matrix) - np.array(
        rig.data.bones["Root"].matrix_local
    )
    expect(np.abs(still).max() < 1e-6, "Root stays put")


def check(rig, module, table=False):
    bpy.context.scene.render.use_simplify = False
    rig.data.pose_position = "POSE"
    skin = bpy.data.objects[lr.SKIN]
    clip = module.clip()
    use(rig, bpy.data.actions[clip.name])
    graph = bpy.context.evaluated_depsgraph_get()
    ends(rig, clip, skin, graph)
    ground(rig, clip, skin, graph)
    reach(rig, clip, table)
    crossing(clip, skin, graph)
    pace(rig, clip, table)
    if hasattr(module, "check"):
        module.check(rig, clip, expect, at)
    name = clip.name
    print(f"{len(FAILED)} {name} checks failed" if FAILED else f"{name} checks passed")
    return FAILED


def main():
    given = sys.argv[sys.argv.index("--") + 1 :]
    bpy.ops.wm.open_mainfile(filepath=str(Path(given[0]).resolve()))
    module = importlib.import_module(given[1])
    if check(bpy.data.objects[lr.RIG], module, "table" in given):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
