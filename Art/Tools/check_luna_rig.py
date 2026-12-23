"""Test Luna's rig and draw its test poses in clay. The rig file is only read.

    blender --factory-startup -b --python-exit-code 1 -P check_luna_rig.py -- [RIG] [PICTURES] [SECTIONS]

RIG defaults to .work/luna/rig/Luna-Rig.blend and PICTURES to the poses folder
beside it. SECTIONS picks from: structure weights neutral paws mirror switches
gallop lifts parts eyes bare_eyes pictures. Without them everything runs, in a few minutes.
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_luna
import luna
import luna_head
import luna_rig as lr
from luna import ACTOR, UNIT, WORK

RIGGED = WORK / "rig/Luna-Rig.blend"
FAILED = []


def expect(ok, text):
    print("ok  " if ok else "FAIL", text, flush=True)
    if not ok:
        FAILED.append(text)


def meshes():
    return [o for o in bpy.data.collections[ACTOR].all_objects if o.type == "MESH"]


def moved(obj):
    """Points of a part in the current pose, in units."""
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = ev.data
    co = np.empty(len(data.vertices) * 3, np.float32)
    data.vertices.foreach_get("co", co)
    m = np.array(ev.matrix_world)
    return (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]).astype(float) * UNIT


def triangles(obj):
    obj.data.calc_loop_triangles()
    tris = np.empty(len(obj.data.loop_triangles) * 3, np.int32)
    obj.data.loop_triangles.foreach_get("vertices", tris)
    return tris.reshape(-1, 3)


def tree_of(obj, points=None):
    points = moved(obj) if points is None else points
    return BVHTree.FromPolygons(
        points.tolist(), triangles(obj).tolist(), all_triangles=True
    )


def inside(tree, point):
    """Count how often three rays leave a closed surface. Creases cannot fool this."""
    votes = 0
    for way in ((0.31, 0.22, 0.92), (-0.54, 0.77, 0.33), (0.12, -0.45, -0.88)):
        way = Vector(way).normalized()
        start, crossed = Vector(point), 0
        while (hit := tree.ray_cast(start, way)[0]) is not None:
            start, crossed = hit + way * 1e-3, crossed + 1
        votes += crossed % 2
    return votes >= 2


def depth(tree, points):
    """How deep points sit under a surface. Negative is outside."""
    return np.array(
        [
            tree.find_nearest(q)[3] * (1 if inside(tree, q) else -1)
            for q in points.tolist()
        ]
    )


def joints(rig):
    return {
        b.name: np.array(b.matrix) for b in rig.pose.bones if b.name.startswith("DEF-")
    }


def structure(rig):
    drivers = [d.driver for d in rig.animation_data.drivers]
    for key in bpy.data.shape_keys:
        if key.animation_data:
            drivers += [d.driver for d in key.animation_data.drivers]
    expect(
        all(d.is_valid and d.is_simple_expression for d in drivers),
        f"All {len(drivers)} drivers work without running scripts",
    )
    bones = [b for b in rig.data.bones if b.use_deform]
    loose = [
        b.name
        for b in bones
        if not (b.parent and (b.parent.name == "Root" or b.parent.use_deform))
    ]
    expect(not loose, f"{len(bones)} deform bones form one chain under Root {loose}")
    named = all(b.name.startswith("DEF-") for b in bones)
    expect(named, "Every deform bone is named DEF-")


def weights(rig):
    most, worst, wrong = 0, 0.0, []
    for obj in meshes():
        p = lr.points_of(obj)
        names = [g.name for g in obj.vertex_groups]
        w = np.zeros((len(p), len(names)))
        for v in obj.data.vertices:
            for g in v.groups:
                w[v.index, g.group] = g.weight
        most = max(most, int((w > 0).sum(axis=1).max()))
        worst = max(worst, np.abs(w.sum(axis=1) - 1).max())
        edges = np.array([e.vertices[:] for e in obj.data.edges])
        for k, name in enumerate(names):
            bone = rig.data.bones.get(name)
            if bone is None or not bone.use_deform:
                wrong.append(f"{obj.name}: {name} is not a deform bone")
                continue
            used = w[:, k] > 0.05
            if not used.any():
                continue
            # A share must stay near its joint and on its own side.
            a, b = np.array(bone.head_local) * UNIT, np.array(bone.tail_local) * UNIT
            t = np.clip((p[used] - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            far = np.linalg.norm(p[used] - a - t[:, None] * (b - a), axis=1).max()
            if far > (215 if name in ("DEF-Head", "DEF-Chest") else 140):
                wrong.append(f"{obj.name}: {name} reaches {far:.0f} units")
            if name[-2:] in (".L", ".R"):
                over = (p[used, 0] * (-1 if name[-1] == "L" else 1)).max()
                if over > 25:
                    wrong.append(f"{obj.name}: {name} crosses the middle by {over:.0f}")
            if obj.name == lr.SKIN and not name.startswith(("DEF-Spine", "DEF-Pelvis")):
                # Each joint owns one patch of skin. The haunches part the waist.
                e = edges[used[edges].all(axis=1)]
                root = np.arange(len(p))
                while True:
                    low = root.copy()
                    np.minimum.at(low, e[:, 0], root[e[:, 1]])
                    np.minimum.at(low, e[:, 1], root[e[:, 0]])
                    low = low[low]
                    if np.array_equal(low, root):
                        break
                    root = low
                _, size = np.unique(root[used], return_counts=True)
                if size.max() < 0.97 * size.sum():
                    wrong.append(
                        f"{name} has {len(size)} patches, largest {size.max()} of {size.sum()}"
                    )
    expect(worst < 1e-4, f"Weights sum to one within {worst:.1e}")
    expect(most <= lr.JOINTS, f"No point uses more than {most} joints")
    expect(not wrong, "No stray weights" + "".join("\n     " + q for q in wrong))


def neutral(rig):
    lr.reset(rig)
    lr.refresh(rig)
    source = Path(bpy.context.scene.get("Sculpt", ""))
    if not source.is_file():
        expect(False, f"Sculpt {source} is missing, so rest cannot be compared")
        return
    names = {o.name: moved(o) for o in meshes()}
    hair = {
        o.name: o for o in bpy.data.collections[ACTOR].all_objects if o.type == "CURVES"
    }
    with bpy.data.libraries.load(str(source)) as (_, loaded):
        loaded.objects = [*names, *(["Whiskers"] if hair else [])]
    worst = ("", 0.0)
    for name, obj in zip(names, loaded.objects):
        co = np.empty(len(obj.data.vertices) * 3, np.float32)
        obj.data.vertices.foreach_get("co", co)
        want = (co.reshape(-1, 3) + np.array(obj.location)) * UNIT
        if want.shape != names[name].shape:
            expect(False, f"{name} no longer has the sculpt's points")
            continue
        gap = np.linalg.norm(want - names[name], axis=1).max()
        worst = max(worst, (name, gap), key=lambda q: q[1])
    mm = worst[1] / UNIT * 1000
    expect(mm < 0.01, f"{len(names)} parts match the sculpt at rest, worst {mm:.5f} mm")
    if hair:
        old = loaded.objects[-1].data
        count = sum(len(o.data.points) for o in hair.values())
        expect(count == len(old.points), f"All {len(old.curves)} whiskers are kept")
    else:
        print("     This sculpt has no whiskers")
    for obj in loaded.objects:
        bpy.data.objects.remove(obj)


def paws(rig):
    """Planted feet under body motion, then rolling on the floor."""
    skin = bpy.data.objects[lr.SKIN]
    rest = lr.points_of(skin)
    low = rest[:, 2] < 18
    pads = [o for o in meshes() if o.name.startswith("Pad")]
    lr.reset(rig)
    lr.refresh(rig)
    start = [moved(o) for o in pads]
    rng = np.random.default_rng(4)
    drift = sole = 0.0
    for _ in range(40):
        lr.apply(rig, {
            "Body": {"move": rng.uniform((-28, -45, -85), (28, 45, 25)), "turn": rng.uniform(-12, 12, 3)},
            "Hips": {"move": rng.uniform(-14, 14, 3), "turn": rng.uniform(-14, 14, 3)},
            "Chest": {"move": rng.uniform(-14, 14, 3), "turn": rng.uniform(-14, 14, 3)},
            "Scapula.L": {"turn": (rng.uniform(-10, 10), 0, 0)},
        })  # fmt: skip
        for obj, was in zip(pads, start):
            drift = max(drift, np.linalg.norm(moved(obj) - was, axis=1).max())
        sole = max(sole, np.linalg.norm(moved(skin)[low] - rest[low], axis=1).max())
    expect(drift < 0.05, f"Planted pads drift {drift * 2:.4f} mm over 40 body moves")
    expect(
        sole < 2.0, f"Skin on the soles drifts {sole * 2:.3f} mm over the same moves"
    )
    gap = 0.0
    for angle in np.linspace(-20, 50, 15):
        lr.apply(
            rig,
            {
                f"{leg} roll.{s}": {"turn": (angle, 0, 0)}
                for leg in lr.LEGS
                for s in "LR"
            },
        )
        for tag in ("FL", "FR", "HL", "HR"):
            depth = min(moved(o)[:, 2].min() for o in pads if o.name.endswith(tag))
            gap = max(gap, abs(depth))
    expect(
        gap < 3, f"Pads stay within {gap * 2:.2f} mm of the floor from heel to toe roll"
    )


def mirror(rig):
    flip = np.diag([-1.0, 1, 1, 1])
    worst = ("", 0.0)
    rng = np.random.default_rng(9)
    for name in (*lr.POSES, "random"):
        settings = lr.POSES.get(name) or {
            b.name: {"move": rng.uniform(-9, 9, 3) * [not q for q in b.lock_location],
                     "turn": rng.uniform(-9, 9, 3) * [not q for q in b.lock_rotation]}
            for b in lr.controls(rig) if "roll" not in b.name
        }  # fmt: skip
        lr.apply(rig, settings)
        first = joints(rig)
        lr.apply(rig, lr.mirrored(settings))
        second = joints(rig)
        for bone, m in first.items():
            twin = (
                bone[:-1] + {"L": "R", "R": "L"}[bone[-1]] if bone[-2] == "." else bone
            )
            gap = np.abs(flip @ m @ flip - second[twin])
            gap = max(gap[:3, 3].max() * UNIT, gap[:3, :3].max() * 30)
            worst = max(worst, (f"{name}, {bone}", gap), key=lambda q: q[1])
    expect(
        worst[1] < 0.02,
        f"Mirrored controls give mirrored joints, worst {worst[1] * 2:.4f} mm in {worst[0]}",
    )


def turned(a, b):
    """Degrees between two joints."""
    apart = np.linalg.norm(a[:3, :3].astype(float) - b[:3, :3])
    return np.degrees(2 * np.arcsin(min(1, apart / 8**0.5)))


def switches(rig):
    """Head, tail and gaze that hold steady, leg stretch, and every control in use."""
    lr.reset(rig)
    lr.refresh(rig)
    rest = joints(rig)
    sway = {
        "Body": {"move": (12, 10, -30), "turn": (10, 6, 14)},
        "Chest": {"turn": (8, 0, 10)},
    }

    def after(bone, **sliders):
        lr.apply(rig, sway | {k.replace("_", " "): v for k, v in sliders.items()})
        m = joints(rig)[bone]
        return turned(rest[bone], m), np.linalg.norm(
            m[:3, 3] - rest[bone][:3, 3]
        ) * UNIT * 2

    loose = after("DEF-Head")[0]
    steady = after("DEF-Head", Head={"Steady": 1})[0]
    expect(
        loose > 10 and steady < 0.05,
        f"Head turns {loose:.1f} degrees with the body, {steady:.3f} when Steady",
    )
    far = after("DEF-Head", Head={"Steady": 1, "Float": 1})[1]
    expect(far < 0.05, f"Head drifts {far:.4f} mm with Float on")
    loose = after("DEF-Tail 1")[0]
    steady = after("DEF-Tail 1", Tail={"Steady": 1})[0]
    expect(
        loose > 10 and steady < 0.05,
        f"Tail turns {loose:.1f} degrees with the body, {steady:.3f} when Steady",
    )
    # With a steady look the eyes counter a small turn of the head.
    gaze = []
    for value in (0, 1):
        lr.apply(rig, {"Head": {"turn": (0, 0, 8)}, "Look": {"Steady": value}})
        gaze.append(
            max(turned(rest[f"DEF-Eye.{s}"], joints(rig)[f"DEF-Eye.{s}"]) for s in "LR")
        )
    expect(
        gaze[1] < 0.4 * gaze[0],
        f"Eyes turn {gaze[0]:.1f} degrees with the head, {gaze[1]:.1f} when Steady",
    )
    for leg, name in (("Front paw.L", "Forearm.L"), ("Hind paw.R", "Shank.R")):
        size = []
        for value in (0, 1):
            lr.apply(rig, {leg: {"move": (0, -260, 60), "Stretch": value}})
            now = joints(rig)
            a, b = (
                now[f"DEF-{n}"][:3, 3]
                for n in (name, {"F": "Wrist.L", "S": "Hock.R"}[name[0]])
            )
            size.append(np.linalg.norm(a - b) * UNIT)
        a, b = (
            rest[f"DEF-{n}"][:3, 3]
            for n in (name, {"F": "Wrist.L", "S": "Hock.R"}[name[0]])
        )
        full = np.linalg.norm(a - b) * UNIT
        expect(abs(size[0] / full - 1) < 1e-3 and size[1] / full > 1.05,
               f"{leg} out of reach: length {size[0] / full:.3f} without Stretch, {size[1] / full:.3f} with it")  # fmt: skip
    # Every control and slider has to move something.
    watched = [o for o in meshes() if not o.name.startswith(("Claw", "Pad"))]
    lr.reset(rig)
    lr.refresh(rig)
    still = {o.name: moved(o) for o in watched}
    idle = []
    base = {
        "Head": {"Steady": sway, "Float": sway},
        "Tail": {"Steady": sway},
        "Look": {"Steady": {"Head": {"turn": (0, 0, 8)}}},
    }
    for b in lr.controls(rig):
        tries = [("move", (6, 6, 6))] if not all(b.lock_location) else []
        tries += [("turn", (12, 12, 12))] if not all(b.lock_rotation) else []
        tries += [(k, 1.0) for k in tuple(b.keys()) if isinstance(b[k], float)]
        for key, value in tries:
            start, ways = still, {}
            if key in ("Stretch", "Follow"):
                continue  # Measured above, or only a share of another control.
            if key in base.get(b.name, {}):
                ways = {k: dict(v) for k, v in base[b.name][key].items()}
                lr.apply(rig, ways)
                start = {o.name: moved(o) for o in watched}
            ways[b.name] = ways.get(b.name, {}) | {key: value}
            lr.apply(rig, ways)
            most = max(np.abs(moved(o) - start[o.name]).max() for o in watched)
            assert np.isfinite(most)
            if most < 0.3:
                idle.append(f"{b.name} {key}")
    expect(not idle, f"Every control and slider moves something {idle}")


def gallop(rig):
    """Sweep all paws through a wide gallop circle, with the back flexing."""
    step, bend, last = 0.0, 1.0, None
    count = 96
    for i in range(count + 1):
        a = 2 * np.pi * i / count
        s, c = np.sin(a), np.cos(a)
        pose = {
            "Body": {"move": (0, 0, 15 + 25 * s), "turn": (8 * c, 0, 0)},
            "Hips": {"turn": (-10 + 28 * s, 0, 0), "move": (0, 24 * s, 0)},
            "Chest": {"turn": (6 - 20 * s, 0, 0), "move": (0, -26 * s, 0)},
        }
        for k, side in enumerate("LR"):
            b = a - 0.5 * k
            swing, lift = np.sin(b), max(0, np.cos(b))
            pose[f"Front paw.{side}"] = {"move": (0, -50 - 160 * swing, 60 * lift + 55 * abs(swing)), "turn": (22 - 32 * swing, 0, 0)}  # fmt: skip
            pose[f"Hind paw.{side}"] = {"move": (0, 40 + 165 * swing, 60 * lift + 55 * abs(swing)), "turn": (34 + 54 * swing, 0, 0)}  # fmt: skip
        lr.apply(rig, pose)
        now = joints(rig)
        assert all(np.isfinite(m).all() for m in now.values())
        if last:
            for name, m in now.items():
                step = max(step, turned(m, last[name]))
        last = now
        for side in "LR":
            # The knee must stay ahead of the leg's own line and the elbow behind.
            for chain, way in (
                (("Thigh", "Shank", "Hock"), -1),
                (("Upper arm", "Forearm", "Wrist"), 1),
            ):
                p = [now[f"DEF-{n}.{side}"][:3, 3] for n in chain]
                across = np.cross(p[2] - p[0], p[1] - p[0])[0] * way
                bend = min(bend, across / np.linalg.norm(p[2] - p[0]) ** 2)
    expect(
        step < 16,
        f"No joint turns more than {step:.1f} degrees between {count} gallop samples",
    )
    expect(bend > 0, f"Knees and elbows never flip, smallest bend {bend:.5f}")


def lifts(rig):
    """Carry lifted paws past the hip and shoulder, then look for crushed skin."""
    gathered = {
        "Hips": {"turn": (-38, 0, 0), "move": (0, -30, -6)},
        "Body": {"move": (0, 0, -10)},
    }
    worst, tight = (0.0, ""), (180.0, "")
    for leg, chain in (
        ("Hind", ("Thigh", "Shank", "Hock")),
        ("Front", ("Upper arm", "Forearm", "Wrist")),
    ):
        for body in ({}, gathered):
            for tilt in (0, 40):
                for lift in (60, 90, 120, 160):
                    last = None
                    for y in range(-160, 161, 4):
                        paw = {
                            f"{leg} paw.L": {"move": (0, y, lift), "turn": (tilt, 0, 0)}
                        }
                        lr.apply(rig, body | paw)
                        now = [
                            np.array(rig.pose.bones[f"DEF-{n}.L"].matrix) for n in chain
                        ]
                        where = f"{leg} paw at y {y}, z {lift}, turn {tilt}{', gathered' if body else ''}"
                        if last:
                            step = max(turned(a, b) for a, b in zip(now[:2], last))
                            worst = max(worst, (step, where))
                        last = now
                        a, b, c = (m[:3, 3] for m in now)
                        u, v = a - b, c - b
                        angle = np.degrees(
                            np.arccos(u @ v / np.linalg.norm(u) / np.linalg.norm(v))
                        )
                        tight = min(tight, (angle, where))
    expect(
        worst[0] < 9,
        f"No leg flips over a lifted paw: {worst[0]:.1f} degrees per 4 units ({worst[1]})",
    )
    expect(
        tight[0] > 50,
        f"Knees and elbows stay open past {tight[0]:.0f} degrees ({tight[1]})",
    )
    skin = bpy.data.objects[lr.SKIN]
    tris = triangles(skin)

    def size(points):
        a, b, c = points[tris].transpose(1, 0, 2)
        return np.linalg.norm(np.cross(b - a, c - a), axis=1)

    lr.reset(rig)
    lr.refresh(rig)
    full, low = size(moved(skin)), {}
    for y, z, tilt in (
        (0, 60, 30),
        (0, 80, 30),
        (0, 100, 30),
        (0, 120, 30),
        (80, 120, 70),
        (0, 130, 0),
    ):
        lr.apply(
            rig,
            {f"Hind paw.{s}": {"move": (0, y, z), "turn": (tilt, 0, 0)} for s in "LR"},
        )
        low[y, z] = int((size(moved(skin)) < 0.15 * full).sum())
    expect(
        max(low.values()) < 100,
        f"Skin behind the knee keeps its area, crushed triangles by (y, z): {low}",
    )


def bare_eyes(rig):
    """The coat never shows inside the eye opening, whatever the gaze or blink."""
    objects = bpy.data.objects
    names = ("Iris", "Sclera", "Tear line", "Lid rim", "Upper lid", "Lower lid", "Coat")
    grid = [(i, j) for i in np.arange(-36, 37, 1.5) for j in np.arange(-28, 29, 1.5)]
    views = [
        Vector(v).normalized()
        for v in ((0.1, -1, 0.03), (0.7, -1, 0), (-0.25, -1, 0.1), (0.4, -1, 0.35))
    ]

    def open_rays(now):
        """Eye rays right beside bare coat, where the dark rim should lie between."""
        count = 0
        for (k, i, j), name in now.items():
            sides = [
                now.get((k, i + a, j + b))
                for a, b in ((1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5))
            ]
            count += name == "" or (name in ("Iris", "Sclera") and "Coat" in sides)
        return count

    def seen(side, s):
        trees = {
            n: tree_of(objects[lr.SKIN if n == "Coat" else f"{n}.{side}"])
            for n in names
        }
        out = {}
        for k, v in enumerate(views):
            v = Vector((v.x * s, v.y, v.z))
            right = Vector((-v.y, v.x, 0)).normalized()
            up = right.cross(v)
            up *= 1 if up.z > 0 else -1
            for i, j in grid:
                start = Vector((38 * s, -200, 408)) + v * 200 + right * i * s + up * j
                hits = {n: t.ray_cast(start, -v)[3] for n, t in trees.items()}
                hits = {n: d for n, d in hits.items() if d is not None}
                out[k, i, j] = min(hits, key=hits.get) if hits else ""
        return out

    lr.reset(rig)
    lr.refresh(rig)
    rest = {side: seen(side, s) for s, side in lr.SIDES}
    ball = names[:3]
    total = sum(v in ball for r in rest.values() for v in r.values())
    shown, count, where, gap = 0, 0, "", (0, "")
    before = {side: open_rays(rest[side]) for side in rest}
    looks = [
        (x, z) for x in (-110, -60, -20, 0, 20, 60, 110) for z in (-80, -40, 0, 60)
    ]
    tries = [({"move": (x, 0, z)}, 0) for x, z in looks]
    tries += [
        ({"move": (x, 0, z)}, b)
        for x, z in ((0, 0), (110, -80), (-110, 0))
        for b in (0.25, 0.45, 0.7, 1)
    ]
    for look, blink in tries:
        lr.apply(rig, {"Look": look, "Face": {"Blink": blink}})
        for s, side in lr.SIDES:
            now = seen(side, s)
            bad = sum(rest[side][k] in ball and now[k] == "Coat" for k in now)
            count += bad
            if bad > shown:
                shown, where = bad, f"{look['move']}, blink {blink}, {side}"
            gap = max(
                gap,
                (
                    open_rays(now) - before[side],
                    f"{look['move']}, blink {blink}, {side}",
                ),
            )
    expect(count == 0, f"The coat stays out of the open eye over {len(tries)} gazes and blinks: "
           f"{count} of {total * len(tries)} rays {where}")  # fmt: skip
    expect(gap[0] == 0, f"The rim always lies between eye and coat: {gap[0]} rays more than at rest, "
           f"where the sculpt has {before} {gap[1]}")  # fmt: skip


ATTACHED = {
    # Furthest a part may drift from the skin that touches it, in units.
    "Nose": 0.6, "Smile": 0.6, "Brow": 0.6, "Follicle": 0.8, "Pad": 3.5,
    "Claw": 2.0, "Lid rim": 2.5,
}  # fmt: skip


def parts(rig):
    """Follow the skin beside each part, and measure folds and volume."""
    skin = bpy.data.objects[lr.SKIN]
    rest, tris = lr.points_of(skin), triangles(skin)
    tree = BVHTree.FromPolygons(rest.tolist(), tris.tolist(), all_triangles=True)
    held = []
    for obj in meshes():
        limit = next((v for k, v in ATTACHED.items() if obj.name.startswith(k)), None)
        if limit is None:
            continue
        p = lr.points_of(obj)
        chosen = np.arange(len(p))[:: max(1, len(p) // 400)]
        near = [(i, *tree.find_nearest(p[i])) for i in chosen]
        near = [(i, q, k) for i, q, _, k, gap in near if gap < 2.5]
        if obj.name.startswith("Lid rim"):
            # Skip the hidden socket wall, which clears the ball on purpose.
            # bare_eyes looks for gaps that this could open beside the rim.
            eye = Vector(
                luna_head.EYE_CENTER * [1 if obj.name.endswith("L") else -1, 1, 1]
            )
            wall = [
                min((Vector(rest[v]) - eye).length for v in tris[k]) < lr.SOCKET[1]
                for *_, k in near
            ]
            near = [n for n, hidden in zip(near, wall) if not hidden]
        if not near:
            expect(False, f"{obj.name} does not touch the skin")
            continue
        index, spot, face = (np.array(q) for q in zip(*near))
        a, b, c = rest[tris[face]].transpose(1, 0, 2)
        e, f, d = b - a, c - a, spot - a
        n = np.cross(e, f)
        size = np.sum(n * n, axis=1)
        v = np.sum(np.cross(d, f) * n, axis=1) / size
        w = np.sum(np.cross(e, d) * n, axis=1) / size
        held.append(
            (
                obj,
                limit,
                index,
                p[index] - spot,
                tris[face],
                np.column_stack((1 - v - w, v, w)),
            )
        )
    ends = {}
    for side in "LR":
        # The rim is a closed tube. Its two end caps are the only large faces.
        rim = bpy.data.objects[f"Ear rim.{side}"]
        caps = [list(f.vertices) for f in rim.data.polygons if len(f.vertices) > 4]
        points = lr.points_of(rim)
        ends[side] = [(cap, float(depth(tree, points[cap]).min())) for cap in caps]
        expect(len(caps) == 2, f"Ear rim.{side} has {len(caps)} ends")
    a, b, c = rest[tris].transpose(1, 0, 2)
    full = np.einsum("ij,ij->", a, np.cross(b, c)) / 6
    edges = np.array([e.vertices[:] for e in skin.data.edges])
    long = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
    worst, finite, volume, stretch, buried = {}, True, {}, {}, (99, "")
    for name in lr.POSES:
        lr.pose(rig, name)
        now = moved(skin)
        finite &= bool(np.isfinite(now).all())
        a, b, c = now[tris].transpose(1, 0, 2)
        volume[name] = np.einsum("ij,ij->", a, np.cross(b, c)) / 6 / full
        size = np.linalg.norm(now[edges[:, 0]] - now[edges[:, 1]], axis=1) / long
        stretch[name] = np.percentile(size, (0.1, 99.9))
        hull = tree_of(skin, now)
        for side in "LR":
            p = moved(bpy.data.objects[f"Ear rim.{side}"])
            for cap, deep in ends[side]:
                now_deep = float(depth(hull, p[cap]).min())
                # A cap that starts level with the skin only has to stay there.
                buried = min(buried, (now_deep - min(deep, 0), name))
        for obj, limit, index, off, face, bary in held:
            if "Face" in lr.POSES[name] and obj.name.startswith("Lid rim"):
                continue
            p = moved(obj)
            finite &= bool(np.isfinite(p).all())
            spot = np.einsum("ij,ijk->ik", bary, now[face])
            slip = np.abs(
                np.linalg.norm(p[index] - spot, axis=1) - np.linalg.norm(off, axis=1)
            ).max()
            kind = next(k for k in ATTACHED if obj.name.startswith(k))
            worst[kind] = max(worst.get(kind, (0, "")), (slip, f"{obj.name} in {name}"))
    expect(finite, f"No broken numbers in {len(lr.POSES)} poses")
    for kind, (slip, where) in worst.items():
        expect(
            slip < ATTACHED[kind],
            f"{kind.strip('.')} stays on, slips {slip * 2:.2f} mm ({where})",
        )
    expect(
        buried[0] > -1,
        f"Ear rim ends stay in the head with {buried[0] * 2:.1f} mm to spare ({buried[1]})",
    )
    small, big = min(volume, key=volume.get), max(volume, key=volume.get)
    expect(0.85 < volume[small] and volume[big] < 1.15,
           f"Volume runs from {volume[small]:.1%} in {small} to {volume[big]:.1%} in {big}")  # fmt: skip
    thin = min(stretch, key=lambda k: stretch[k][0])
    wide = max(stretch, key=lambda k: stretch[k][1])
    print(f"     Skin edges: 99.8% lie between {stretch[thin][0]:.2f} ({thin}) and "
          f"{stretch[wide][1]:.2f} ({wide}) of their length")  # fmt: skip


def eyes(rig):
    """Nothing of the eye shows in a blink, and the cornea stays under the lids."""
    ball = ("Cornea", "Iris", "Sclera", "Catchlight")
    cover = ("Upper lid", "Lower lid", "Lid rim")
    objects = bpy.data.objects
    seen, poke, where = [], 0.0, ""
    looks = [(x, z) for x in (-110, 0, 110) for z in (-80, 0, 80)]
    for x, z in looks:
        look = {"move": (x, 0, z)}
        lr.apply(rig, {"Face": {"Blink": 1}, "Look": look})
        skin = tree_of(objects[lr.SKIN])
        for side in "LR":
            lids = [tree_of(objects[f"{n}.{side}"]) for n in cover] + [skin]
            for name in ball:
                p = moved(objects[f"{name}.{side}"])
                p = p[p[:, 1] < luna_head.EYE_CENTER[1] + 12][::11]
                for yaw in (-60, -30, 0, 30, 60):
                    for pitch in (-25, 0, 25):
                        a, b = np.radians((yaw, pitch))
                        out = Vector(
                            (np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b))
                        )
                        own = (
                            tree_of(objects[f"Sclera.{side}"])
                            if name == "Sclera"
                            else None
                        )
                        for q in p:
                            start = Vector(q) + out * 0.05
                            if any(t.ray_cast(start, out)[0] for t in lids):
                                continue
                            # A ray can slip exactly between two triangles. A real
                            # gap lets its neighbors 0.05 mm away through as well.
                            slips = [Vector(q) * 0.025 for q in np.eye(3)]
                            if any(
                                t.ray_cast(start + d, out)[0]
                                for t in lids
                                for d in slips
                            ):
                                continue
                            if own and own.ray_cast(Vector(q) + out * 0.5, out)[0]:
                                continue
                            seen.append((name, side, x, z, yaw, pitch))
        for amount in (0, 0.25, 0.5, 0.75, 1):
            lr.apply(rig, {"Face": {"Blink": amount}, "Look": look})
            for s, side in lr.SIDES:
                center = Vector(luna_head.EYE_CENTER * [s, 1, 1])
                lids = [tree_of(objects[f"{n}.{side}"]) for n in cover]
                p = moved(objects[f"Cornea.{side}"])[::7]
                for q in p[p[:, 1] < center.y - 8]:
                    ray = Vector(q) - center
                    far = ray.length
                    ray.normalize()
                    hits = [t.ray_cast(center + ray * 60, -ray) for t in lids]
                    top = max(
                        ((h[0] - center).length for h in hits if h[0] and h[3] < 40),
                        default=None,
                    )
                    if top is not None and far - top > poke:
                        poke, where = (
                            far - top,
                            f"look {x} {z}, blink {amount}, {np.round(q)}",
                        )
    expect(
        not seen,
        f"{len(seen)} eye points show in a full blink, over {len(looks)} gazes and 15 views {seen[:4]}",
    )
    expect(
        poke < 0.05,
        f"Cornea stays under the lids at every gaze and blink, worst {poke * 2:.3f} mm {where}",
    )


SHOTS = {
    "Side": ((-1, 0, 0.05), (0, 10, 262), 830),
    "Three-quarter": ((0.72, -1, 0.12), (0, 10, 256), 830),
    "Behind": ((0.12, 1, 0.2), (0, 0, 256), 830),
}
FACE = {
    "Side": ((-1, -0.1, 0.03), (0, -160, 400), 330),
    "Three-quarter": ((0.5, -1, 0.05), (0, -160, 400), 330),
    "Behind": ((0, -1, 0.03), (0, -160, 400), 330),
}


def pictures(rig, folder, size=560):
    """Clay views of every pose. Face poses get close views and color as well."""
    folder.mkdir(parents=True, exist_ok=True)
    scene, layer = bpy.context.scene, bpy.context.view_layer
    luna.gpu()
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.max_bounces = 24, 4
    scene.render.use_persistent_data = True
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    clay = build_luna.clay()
    glass = [o for o in bpy.data.objects if o.name.startswith(("Cornea", "Catchl"))]
    rig.hide_render = True
    for name in lr.POSES:
        close = name in ("Blink", "Half lids", "Smile")
        lr.pose(rig, name)
        rows = []
        for mat in (clay, None) if close else (clay,):
            layer.material_override = mat
            for obj in glass:
                obj.hide_render = mat is not None
            row = []
            for view, shot in (FACE if close else SHOTS).items():
                scene.camera = luna.camera("Shot " + view, *shot)
                path = folder / "part.png"
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                image = bpy.data.images.load(str(path), check_existing=False)
                row.append(luna.pixels(image).copy())
                bpy.data.images.remove(image)
            rows.append(np.concatenate(row, axis=1))
        sheet = np.concatenate(rows, axis=0)
        image = bpy.data.images.new(name, sheet.shape[1], sheet.shape[0])
        image.pixels.foreach_set(sheet[::-1].astype(np.float32).ravel())
        image.filepath_raw, image.file_format = str(folder / f"{name}.png"), "PNG"
        image.save()
        bpy.data.images.remove(image)
    (folder / "part.png").unlink()
    print(f"Pictures of {len(lr.POSES)} poses in {folder}")


SECTIONS = (
    structure,
    weights,
    neutral,
    paws,
    mirror,
    switches,
    gallop,
    lifts,
    parts,
    eyes,
    bare_eyes,
)


def main():
    given = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    known = {f.__name__: f for f in SECTIONS} | {"pictures": pictures}
    wanted = [g for g in given if g in known] or list(known)
    files = [Path(g).resolve() for g in given if g not in known]
    source = files[0] if files else RIGGED
    folder = files[1] if len(files) > 1 else source.parent / "poses"
    bpy.ops.wm.open_mainfile(filepath=str(source))
    rig = bpy.data.objects[lr.RIG]
    for name in wanted:
        if name == "pictures":
            pictures(rig, folder)
        else:
            known[name](rig)
    if FAILED:
        raise SystemExit("FAILED\n" + "\n".join(FAILED))
    print("PASS", *wanted)


if __name__ == "__main__":
    main()
