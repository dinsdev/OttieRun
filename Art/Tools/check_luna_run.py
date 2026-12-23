"""Hard facts about Luna's Run: the loop, planted paws, reach, contacts and spacing.

    blender --factory-startup -b --python-exit-code 1 -P check_luna_run.py -- [BLEND] [table]

BLEND is an output of `luna_run.py`. `table` also prints numbers for every frame.
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import itertools

import luna_rig as lr
import luna_run as run

MM = 1000 / lr.UNIT  # Millimeters in a unit.
FAILED = []


def expect(ok, text):
    print(("ok    " if ok else "FAIL  ") + text)
    if not ok:
        FAILED.append(text)


def at(t):
    """Show a time in frames after the first right hind landing."""
    bpy.context.scene.frame_set(int(np.floor(t)) + 1, subframe=t % 1)


def bone(rig, name):
    return np.array(rig.pose.bones[name].matrix)


def spot(rig, name):
    return bone(rig, name)[:3, 3] * lr.UNIT


def shapes(graph, obj):
    twin = obj.evaluated_get(graph)
    co = np.empty(len(twin.data.vertices) * 3, np.float32)
    twin.data.vertices.foreach_get("co", co)
    m = np.array(twin.matrix_world)
    return (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) * lr.UNIT


def curves(rig):
    return rig.animation_data.action.layers[0].strips[0].channelbags[0].fcurves


def loop(rig, skin, graph):
    scene, action = bpy.context.scene, rig.animation_data.action
    expect(
        action.name == run.NAME and action.use_cyclic,
        "The run is the active looping action",
    )
    expect(
        (scene.frame_start, scene.frame_end) == (1, run.FRAMES),
        f"Plays 1 to {run.FRAMES}",
    )
    expect(
        scene.render.fps / scene.render.fps_base == run.FPS,
        f"{run.FPS} frames a second",
    )
    value = slope = 0.0
    moving = 0
    for curve in curves(rig):
        points = curve.keyframe_points
        if len(points) == 1:
            continue
        moving += 1
        a, b = points[0], points[-1]
        assert a.co.x == 1 and b.co.x == run.FRAMES + 1, curve.data_path
        p, q = a.handle_right - a.co, b.co - b.handle_left
        value = max(value, abs(a.co.y - b.co.y))
        # A paw that lands on frame 1 changes speed there on purpose.
        lands = any(f"{leg.split('.')[0]} {part}.{leg[-1]}" in curve.data_path
                    for leg, t in run.LANDS.items() if t == 0 for part in ("paw", "roll"))  # fmt: skip
        if not lands:
            slope = max(slope, abs(p.y / p.x - q.y / q.x))
    expect(
        value < 1e-6 and slope < 1e-3,
        f"{moving} moving channels match in value {value:.1e} and slope {slope:.1e}",
    )
    at(0)
    first, names = (
        shapes(graph, skin),
        [b.name for b in rig.pose.bones if b.bone.use_deform],
    )
    joints = np.array([bone(rig, n) for n in names])
    at(run.FRAMES)
    gap = np.linalg.norm(shapes(graph, skin) - first, axis=1).max() * MM
    expect(
        gap < 0.01,
        f"The skin at frame {run.FRAMES + 1} repeats frame 1 within {gap:.4f} mm",
    )
    turn = np.abs(np.array([bone(rig, n) for n in names]) - joints).max()
    expect(turn < 1e-5, f"The joints repeat within {turn:.1e}")


def soles(skin):
    """Points of each paw's underside: skin and pads, at rest."""
    rest = lr.points_of(skin)
    out = {}
    for label in run.LANDS:
        leg, side = label.split(".")
        s = 1 if side == "L" else -1
        part = (
            (rest[:, 2] < 14)
            & (rest[:, 0] * s > 0)
            & ((rest[:, 1] < 0) == (leg == "Front"))
        )
        pads = [
            o
            for o in bpy.data.objects
            if o.name.startswith("Pad") and o.name.endswith(leg[0] + side)
        ]
        out[label] = np.flatnonzero(part), pads
    return out


def ground(rig, skin, graph):
    """Planted paws travel with the ground and stay on it."""
    under = soles(skin)
    for label, land in run.LANDS.items():
        index, pads = under[label]
        path, control = [], []
        times = np.arange(0, run.STANCE + 1e-6, 0.25)
        for t in times:
            at(land + t)
            cloud = [shapes(graph, skin)[index], *(shapes(graph, p) for p in pads)]
            path.append(np.concatenate(cloud) - [0, run.STEP * t, 0])
            control.append(
                spot(rig, f"{label.split('.')[0]} paw.{label[-1]}")
                - [0, run.STEP * t, 0]
            )
        path, control = np.array(path), np.array(control)
        low = path[:, :, 2].min(axis=1) * MM
        slip = 0
        for p, q in itertools.pairwise(path):
            # A rolling paw changes its point of support. Follow the loaded one.
            j = np.argmin(p[:, 2] + q[:, 2])
            slip += np.linalg.norm(q[j, :2] - p[j, :2]) * MM
        drift = np.linalg.norm(control - control[0], axis=1).max() * MM
        expect(slip < 2 and np.abs(low).max() < 1.5,
               f"{label} slips {slip:.2f} mm, lowest point {low.min():+.2f} to {low.max():+.2f} mm, control nudged {drift:.1f} mm")  # fmt: skip
    worst = {}
    for t in np.arange(0, run.FRAMES, 0.5):
        at(t)
        co = shapes(graph, skin)
        for label, (index, pads) in under.items():
            local = (t - run.LANDS[label]) % run.FRAMES
            if local <= run.STANCE:
                continue
            low = (
                min(co[index, 2].min(), *(shapes(graph, p)[:, 2].min() for p in pads))
                * MM
            )
            if low < worst.get(label, (99, 0))[0]:
                worst[label] = low, t
    expect(min(v for v, _ in worst.values()) > -1.5,
           "Lowest in the air: " + ", ".join(f"{k} {v:.1f} mm at {t:g}" for k, (v, t) in worst.items()))  # fmt: skip


def reach(rig, table):
    """No leg overreaches, snaps straight or bends the wrong way."""
    rows, least, longest, shortest, wrong = [], {}, {}, {}, 9
    for t in np.arange(0, run.FRAMES, 0.5):
        at(t)
        row = [t]
        for label in run.LANDS:
            leg, side = label.split(".")
            top, low, paw = lr.LEGS[leg][:3]
            chain = [spot(rig, f"MCH-{k}.{side}") for k in (top, low, paw)]
            a, b, c = chain
            u, v = a - b, c - b
            angle = np.degrees(np.arccos(u @ v / np.linalg.norm(u) / np.linalg.norm(v)))
            scale = np.linalg.norm(bone(rig, f"MCH-{top}.{side}")[:3, 1])
            way = -1 if leg == "Hind" else 1
            wrong = min(
                wrong, np.cross(c - a, b - a)[0] * way / np.linalg.norm(c - a) ** 2
            )
            least[label] = min(least.get(label, 999), angle)
            longest[label] = max(longest.get(label, 0), scale)
            shortest[label] = min(shortest.get(label, 9), scale)
            row += [angle, scale]
        rows.append(row)
    if table:
        print("time  " + "  ".join(f"{k:>7} bend size" for k in run.LANDS))
        for r in rows:
            print(
                f"{r[0]:4.1f}  "
                + "  ".join(f"{a:12.0f} {s:.3f}" for a, s in zip(r[1::2], r[2::2]))
            )
    expect(
        max(longest.values()) < 1.10,
        "Longest legs " + ", ".join(f"{k} {v:.3f}" for k, v in longest.items()),
    )
    # A paw held too close makes the rig shorten the leg, which reads as a frozen fold.
    expect(
        min(shortest.values()) > 0.85,
        "Shortest legs " + ", ".join(f"{k} {v:.3f}" for k, v in shortest.items()),
    )
    expect(
        min(least.values()) > 50,
        "Sharpest bends " + ", ".join(f"{k} {v:.0f}" for k, v in least.items()),
    )
    expect(
        wrong > 0, f"Knees and elbows keep their direction, smallest bend {wrong:.3f}"
    )
    rows = np.array(rows)
    snap = (
        np.abs(np.diff(np.concatenate([rows, rows[:1]])[:, 1::2], axis=0)).max(axis=0)
        * 2
    )
    # At 8 m/s the ground takes a landing paw 13 cm a frame, about the length of her
    # forearm, so the elbow has to give fast. Past 60 it would read as a pop.
    expect(
        snap.max() < 60,
        "Fastest knees and elbows "
        + ", ".join(f"{k} {v:.0f}" for k, v in zip(run.LANDS, snap))
        + " degrees a frame",
    )


def crossing(skin, graph):
    """Triangles of one paw inside another, the belly or the tail."""
    rest = lr.points_of(skin)
    skin.data.calc_loop_triangles()
    tris = np.empty(len(skin.data.loop_triangles) * 3, np.int32)
    skin.data.loop_triangles.foreach_get("vertices", tris)
    tris = tris.reshape(-1, 3)
    mid = rest[tris].mean(axis=1)
    sets = {}
    for label in run.LANDS:
        leg, side = label.split(".")
        s = 1 if side == "L" else -1
        sets[label] = tris[
            (mid[:, 2] < 85)
            & (mid[:, 0] * s > 0)
            & ((mid[:, 1] < 0) == (leg == "Front"))
        ]
    sets["belly"] = tris[
        (mid[:, 2] > 150) & (np.abs(mid[:, 1]) < 60) & (np.abs(mid[:, 0]) < 60)
    ]
    # Her tail, past the part that grows out of the rump.
    sets["tail"] = tris[(mid[:, 1] > 150) & (mid[:, 2] > 330)]
    pairs = [(a, b) for k, a in enumerate(sets) for b in list(sets)[k + 1 :]]
    bad, first = 0, {}
    for t in np.arange(0, run.FRAMES, 0.5):
        at(t)
        co = shapes(graph, skin)
        trees = {}
        for k, q in sets.items():
            used, back = np.unique(q, return_inverse=True)
            trees[k] = BVHTree.FromPolygons(
                co[used].tolist(), back.reshape(-1, 3).tolist(), all_triangles=True
            )
        for a, b in pairs:
            n = len(trees[a].overlap(trees[b]))
            if n:
                first.setdefault((a, b), []).append(f"{t:g}:{n}")
                bad += n
    for (a, b), hits in first.items():
        print(f"      {a} and {b} touch at {' '.join(hits)}")
    expect(
        bad == 0,
        f"Paws clear each other, the belly and the tail, {bad} crossing triangles",
    )


def spacing(rig, table):
    """Speed and change of speed of every control and of the main masses."""
    times = np.arange(0, run.FRAMES, 1.0)
    fast = []
    for curve in curves(rig):
        if len(curve.keyframe_points) == 1:
            continue
        v = np.array([curve.evaluate(1 + t) for t in times])
        turn = "rotation" in curve.data_path
        v = np.degrees(v) if turn else v * lr.UNIT
        d = np.diff(np.append(v, v[0]))
        dd = np.diff(np.append(d, d[0]))
        name = curve.data_path.split('"')[1]
        fast.append(
            (np.abs(d).max(), np.abs(dd).max(), name, "xyz"[curve.array_index], turn)
        )
    other = [f for f in fast if not any(k in f[2] for k in ("paw", "roll", "toes"))]
    top = max(f[0] for f in other), max(f[1] for f in other)
    expect(
        top[0] < 12 and top[1] < 5,
        f"Body controls move at most {top[0]:.1f} a frame, and change by {top[1]:.1f}",
    )
    paws = [f for f in fast if f not in other]
    for turn, limit in ((False, 90), (True, 40)):
        f = max(f for f in paws if f[4] == turn)
        expect(
            f[0] < limit,
            f"Fastest paw channel {f[2]} {f[3]} {f[0]:.0f} {'degrees' if turn else 'units'} a frame",
        )
    names = [
        "Hips",
        "Chest",
        "Head",
        "Tail 9",
        "Front toes.L",
        "Front toes.R",
        "Hind toes.L",
        "Hind toes.R",
    ]
    path = []
    for t in times:
        at(t)
        path.append([spot(rig, f"DEF-{n.replace('Hips', 'Pelvis')}") for n in names])
    path = np.array(path)
    step = np.linalg.norm(np.roll(path, -1, axis=0) - path, axis=2)
    if table:
        print(
            "frame "
            + " ".join(f"{n[:13]:>14}" for n in names)
            + "   (y, z and travel to the next)"
        )
        for k, t in enumerate(times):
            print(
                f"{t + 1:5.0f} "
                + " ".join(
                    f"{p[1]:5.0f}{p[2]:5.0f}{s:4.0f}" for p, s in zip(path[k], step[k])
                )
            )
    for k, n in enumerate(names[:4]):
        y, z = np.ptp(path[:, k, 1]), np.ptp(path[:, k, 2])
        jerk = np.abs(np.roll(step[:, k], -1) - step[:, k]).max()
        print(
            f"      {n} travels {y:.0f} along and {z:.0f} up, spacing changes by {jerk:.1f} at most"
        )
    still = np.linalg.norm(
        np.array(rig.pose.bones["Root"].matrix)
        - np.array(rig.data.bones["Root"].matrix_local)
    )
    expect(still < 1e-6, "Root stays put")


def check(rig, table=False):
    bpy.context.scene.render.use_simplify = False
    skin, graph = bpy.data.objects[lr.SKIN], bpy.context.evaluated_depsgraph_get()
    loop(rig, skin, graph)
    ground(rig, skin, graph)
    reach(rig, table)
    crossing(skin, graph)
    spacing(rig, table)
    print(
        f"{len(FAILED)} of the run checks failed"
        if FAILED
        else "Luna Run checks passed"
    )
    return FAILED


def main():
    given = sys.argv[sys.argv.index("--") + 1 :]
    bpy.ops.wm.open_mainfile(filepath=str(Path(given[0]).resolve()))
    if check(bpy.data.objects[lr.RIG], "table" in given):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
