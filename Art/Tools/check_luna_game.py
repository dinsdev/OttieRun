"""Decode Luna's game files and compare them with her film model.

Blender --factory-startup -b Art/Characters/Luna.blend \
    --python-exit-code 1 -P Art/Tools/check_luna_game.py

Reads only what the game reads, repeats its skinning in NumPy and measures how
far every point lands from Blender's own surface over all six actions. It then
writes .work/p5/luna/truth.npz and Luna-truth.json for a test in Unity.
"""

import itertools
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_bound
import luna_crouch
import luna_run
import luna_tag
import luna_yarn
from export_luna_game import MAGIC, NAME, OUT, PARTS, SCLERA, SKIN8, WORK, deform, use
from export_ottie_phone import MORPH
from luna import ACTOR, UNIT
from luna_rig import RIG
from luna_tag_partner import road
from ottie_groom import array, normalize

MM = 1000
FRAMES = {
    "Idle": (0, 97, 200),
    "Run": (0, 5, 9, 13, 20, 25),
    "Crouch": (0, 60, 120, 190),
    "Bound": (8, 20, 32, 45),
    "Tag": (4, 11, 21, 30, 67, 120, 183),
    "Yarn": (0, 10, 25, 40, 55),
}
# Farthest allowed median, 99th percentile and worst miss, in millimeters.
LIMIT = {"near": (0.4, 2.0, 9.0), "far": (0.8, 4.5, 16.0)}
TRUTH = {"fur": 200, "bare": 100, "eyes": 60, "hairs": 100}
TRUTH_ROWS = (
    ("Idle", 97),
    ("Run", 9),
    ("Run", 25),
    ("Crouch", 60),
    ("Bound", 32),
    ("Tag", 21),
)
# Where a viewer may stand, from her head: ahead, to either side, above and below.
VIEWS = ((0, -1, 0), (0.7, -1, 0), (-0.7, -1, 0), (0, -1, 0.5), (0, -1, -0.4))
FAILED = []


def expect(ok, text):
    print(("ok    " if ok else "FAIL  ") + text, flush=True)
    if not ok:
        FAILED.append(text)


# Reading


def load(level):
    """Vertices, triangles, skin and shapes of each part, straight from the file."""
    data = (OUT / f"{NAME}-{level}.bytes").read_bytes()
    counts = np.frombuffer(data, "<u4", 16)
    assert counts[0] == MAGIC and counts[1] == 8, counts[:2]
    offset, parts = 64, {}
    for i, name in enumerate(PARTS):
        rows, corners, morphs = (int(counts[k]) for k in (2 + i * 2, 3 + i * 2, 10 + i))
        width = 20 if name == "hairs" else 16
        v = np.frombuffer(data, "<f4", rows * width, offset).reshape(-1, width)
        offset += v.nbytes
        t = np.frombuffer(data, "<u4", corners, offset).reshape(-1, 3).astype(int)
        offset += corners * 4
        skin = np.frombuffer(data, SKIN8, rows, offset)
        offset += skin.nbytes
        morph = np.frombuffer(data, MORPH, morphs, offset)
        offset += morph.nbytes
        parts[name] = v, t, skin, morph
    assert offset == len(data), "The file has bytes left over"
    return parts


def read():
    meta = json.loads((OUT / f"{NAME}.json").read_text())
    width = len(meta["bones"]) * 8 + len(meta["shapes"]) + 4
    motion = np.fromfile(OUT / f"{NAME}-motion.bytes", "<f4").reshape(-1, width)
    return meta, motion, {k["name"]: k for k in meta["clips"]}


def turned(row, points, bone):
    """Points that ride one bone, in a row of the motion file."""
    x, y, z, w, *shift = row[bone * 8 : bone * 8 + 7].astype(float)
    q = np.array([x, y, z])
    return points + 2 * np.cross(q, np.cross(q, points) + w * points) + shift


# Film surface


def surface(names, graph):
    """Blender's evaluated points and triangles of some parts, and a search tree."""
    points, tris, base = [], [], 0
    for name in names:
        evaluated = bpy.data.objects[name].evaluated_get(graph)
        mesh = evaluated.to_mesh()
        mesh.calc_loop_triangles()
        world = np.array(evaluated.matrix_world)
        co = array(mesh.vertices, "co", 3) @ world[:3, :3].T + world[:3, 3]
        points.append(co)
        tris.append(array(mesh.loop_triangles, "vertices", 3, np.int32) + base)
        base += len(co)
        evaluated.to_mesh_clear()
    points, tris = np.concatenate(points), np.concatenate(tris)
    return points, tree(points, tris)


def tree(points, tris):
    return BVHTree.FromPolygons(points.tolist(), tris.tolist(), all_triangles=True)


def gaps(points, surface_tree):
    return np.array([surface_tree.find_nearest(p)[3] for p in points.tolist()]) * MM


def spread(gap):
    return np.array([np.median(gap), np.quantile(gap, 0.99), gap.max()])


def compare(rig, levels, motion, clips, bones):
    """Both ways: light mesh to film surface, and film points to the light mesh."""
    actor = bpy.data.collections[ACTOR]
    names = [o.name for o in actor.all_objects if o.type == "MESH"]
    names = [n for n in names if not n.startswith(("Claw", "Cornea"))]
    eyes = [n for n in names if n.startswith(("Sclera", "Iris", "Catchlight"))]
    fur = [o.parent.name for o in actor.all_objects if o.type == "CURVES"]
    groups = {"fur": fur, "eyes": eyes}
    groups["bare"] = [n for n in names if n not in fur + eyes]
    for obj in actor.all_objects:
        obj.hide_viewport = obj != rig and obj.name not in names
    found, rng = {}, np.random.default_rng(5)
    for clip, frames in FRAMES.items():
        use(rig, clip)
        for frame in frames:
            bpy.context.scene.frame_set(1 + frame)
            graph = bpy.context.evaluated_depsgraph_get()
            row = motion[clips[clip]["start"] + frame]
            film = {k: surface(v, graph) for k, v in groups.items()}
            for level, parts in levels.items():
                line = []
                for name, (v, t, skin, morph) in parts.items():
                    co = deform(v, skin, morph, row, bones)[0]
                    points, target = film["fur" if name == "hairs" else name]
                    # Hair roots float half a millimeter at most, by their design.
                    miss = spread(gaps(co, target))
                    found.setdefault((level, name), []).append(miss)
                    line.append(f"{name} " + "/".join(f"{m:.2f}" for m in miss))
                    if name in ("fur", "bare"):
                        some = rng.choice(len(points), min(9000, len(points)), False)
                        back = spread(gaps(points[some], tree(co, t)))
                        found.setdefault((level, name + " back"), []).append(back)
                    if name == "fur":
                        dual = deform(v, skin, morph, row, bones, linear=False)[0]
                        dual = spread(gaps(dual, target))
                        found.setdefault((level, "fur dual"), []).append(dual)
                print(f"      {clip} {frame} {level}, mm:", ", ".join(line), flush=True)
    for (level, name), rows in found.items():
        median, high, worst = np.max(rows, axis=0)
        text = f"{level} {name}: median {median:.2f}, 99th {high:.2f}, worst {worst:.2f} mm"
        if name == "fur dual":
            print("      With dual quaternions instead,", text)
            continue
        limit = LIMIT[level]
        if name.endswith("back"):
            # Film points inside folded lids or behind the ears have no twin here.
            limit = (limit[0] * 2, limit[1] * 2, 1e3)
        expect(median < limit[0] and high < limit[1] and worst < limit[2], text)


# Files


def sound(levels, meta, motion):
    """Finite numbers, whole weights, indices in range and faces turned outward."""
    bones = len(meta["bones"])
    expect(np.isfinite(motion).all(), "Motion is finite")
    q = motion[:, : bones * 8].reshape(len(motion), -1, 8)
    size = np.linalg.norm(q[:, :, :4], axis=2)
    expect(np.abs(size - 1).max() < 1e-5, "Rotations have length one")
    shapes = motion[:, bones * 8 : -4]
    expect(
        shapes.min() >= 0 and shapes.max() <= 1.2 + 1e-6,
        f"Shapes run from {shapes.min():.2f} to {shapes.max():.2f}",
    )
    for clip in meta["clips"]:
        rows = q[clip["start"] : clip["start"] + clip["frames"] + 1]
        same = np.sum(rows[1:, :, :4] * rows[:-1, :, :4], axis=2).min()
        expect(same >= 0, f"{clip['name']} rotations keep their sign, {same:.3f}")
        if clip["loop"]:
            a = motion[clip["start"], :-4]
            b = motion[clip["start"] + clip["frames"], :-4]
            gap = np.abs(a - b).max()
            expect(gap < 1e-5, f"{clip['name']} closes within {gap:.1e}")
    for level, parts in levels.items():
        total = 0
        for name, (v, t, skin, morph) in parts.items():
            good = np.isfinite(v).all()
            for field in ("move", "turn"):
                good &= np.isfinite(morph[field]).all()
            good &= (skin["weights"].astype(int).sum(axis=1) == 65535).all()
            good &= skin["bones"].max() < bones
            last = skin["morphs"] // 32 + skin["morphs"] % 32
            good &= last.max() <= len(morph)
            good &= not len(morph) or morph["target"].max() < len(meta["shapes"])
            good &= not len(t) or t.max() < len(v)
            up = v[:, 12:15] if name == "hairs" else v[:, 4:7]
            good &= np.abs(np.linalg.norm(up, axis=1) - 1).max() < 1e-3
            ao = v[:, 7]
            text = f"{level} {name}: {len(v):,} rows, {len(t):,} triangles, shade {ao.min():.2f} to {ao.max():.2f}"
            if len(t):
                a, b, c = v[t, :3].transpose(1, 0, 2)
                face = np.cross(b - a, c - a)
                facing = np.sum(face * v[t, 4:7].mean(axis=1), axis=1) > 0
                # Weighed by size. The point of a tuft may fold on itself.
                size = np.linalg.norm(face, axis=1)
                share = size[~facing].sum() / size.sum()
                good &= share < 0.004
                text += f", {share:.3%} of the surface turned in"
            expect(good, text)
            total += len(t)
        print(f"      {level} holds {total:,} triangles")


# Motion


def soles(parts, label, low=0.012):
    """Points of each part under one paw, at rest."""
    leg, side = label.split(".")
    out = {}
    for name in ("fur", "bare"):
        x, y, z = parts[name][0][:, :3].T
        part = (z < low) & ((x > 0) == (side == "L")) & ((y < 0) == (leg == "Front"))
        out[name] = np.flatnonzero(part)
    return out


def posed(parts, under, row, bones):
    out = []
    for name, index in under.items():
        v, _, skin, morph = parts[name]
        out.append(deform(v[index], skin[index], morph, row, bones)[0])
    return np.concatenate(out)


def on_ground(row, points, clip, t):
    """Points in the world as she runs there, from the root columns of the file."""
    x, y, yaw, _ = row[-4:].astype(float)
    if clip == "Tag":
        # That root is as Ottie sees it, and he moves ahead himself.
        y -= float(road(t, luna_tag.TAP)[0]) / UNIT
    c, s = np.cos(yaw), np.sin(yaw)
    px, py, pz = points.T
    return np.column_stack([c * px - s * py + x, s * px + c * py + y, pz])


def planted(parts, motion, clips, bones):
    """Paws on the ground hold still there, and no sole sinks or floats."""

    def stand(clip, label, start, end, name):
        first, under = clips[clip]["start"], soles(parts, label)
        frames = clips[clip]["frames"]
        cloud = []
        for t in range(start, end + 1):
            row = motion[first + (t % frames if clip == "Run" else t)]
            p = posed(parts, under, row, bones)
            if clip == "Run":
                p[:, 1] -= (t - start) * 8 / 60
            else:
                p = on_ground(row, p, clip, t)
            cloud.append(p)
        slip = [0]
        for p, q in itertools.pairwise(cloud):
            # A rolling paw changes its point of support. Follow the loaded one.
            j = np.argmin(p[:, 2] + q[:, 2])
            slip.append(np.linalg.norm(q[j, :2] - p[j, :2]) * MM)
        low = np.array([p[:, 2].min() for p in cloud]) * MM
        return clip, label, max(slip), low.min(), low.max(), name

    runs = [
        stand("Run", label, land, land + luna_run.STANCE, f"{label} at 8 m/s")
        for label, land in luna_run.LANDS.items()
    ]
    others = [
        stand(
            module.NAME, paw.label, p.start, p.end, f"{paw.label} {p.start} to {p.end}"
        )
        for module in (luna_crouch, luna_bound, luna_tag)
        for paw in module.clip().paws
        for p in paw.plants
    ]
    for clip in ("Run", "Crouch", "Bound", "Tag"):
        rows = [r for r in runs + others if r[0] == clip]
        slip = max(rows, key=lambda r: r[2])
        low, high = min(r[3] for r in rows), max(r[4] for r in rows)
        expect(
            slip[2] < 3 and low > -3 and high < 3,
            f"{clip}: {len(rows)} plants slip at most {slip[2]:.2f} mm a frame ({slip[5]}), "
            f"soles {low:+.2f} to {high:+.2f} mm",
        )
    first, low = clips["Idle"]["start"], []
    for k in range(0, clips["Idle"]["frames"], 20):
        for label in luna_run.LANDS:
            p = posed(parts, soles(parts, label), motion[first + k], bones)
            low.append(p[:, 2].min() * MM)
    expect(np.abs(low).max() < 3, f"Idle soles {min(low):+.2f} to {max(low):+.2f} mm")
    worst = min(
        posed(parts, soles(parts, label), row, bones)[:, 2].min()
        for row in motion[::3]
        for label in luna_run.LANDS
    )
    expect(worst > -0.004, f"Lowest sole over every clip {worst * MM:+.2f} mm")


def patted(rig, meta, motion, clips):
    """The pads meet the places on Ottie's right shoulder that her Tag aims at."""
    bone = meta["bones"].index("DEF-Wrist.L")
    # The middle of the pads, from the control of the paw.
    pads = np.array(rig.data.bones["Front paw.L"].head_local)
    pads = pads + np.array([0, *luna_tag.PADS]) / UNIT
    for t, (x, y, z, *_) in luna_tag.PAT.items():
        row = motion[clips["Tag"]["start"] + t]
        p = on_ground(row, turned(row, pads, bone)[None], "Ottie", t)[0]
        miss = np.linalg.norm(p - np.array([x, y, z]) / UNIT) * MM
        expect(
            miss < 4, f"Tag {t}: pads {miss:.2f} mm from their place on his shoulder"
        )
    behind = motion[clips["Tag"]["start"] + luna_tag.TAP, -3]
    expect(
        abs(behind - luna_tag.CLOSE / UNIT) < 0.002,
        f"She taps from {behind:.3f} m behind",
    )


def travelled(motion, clips):
    run, bound = clips["Run"], clips["Bound"]
    way = motion[run["start"] + run["frames"], -1]
    expect(abs(way - 4) < 1e-3, f"A stride covers {way:.3f} m")
    rows = motion[bound["start"] : bound["start"] + bound["frames"] + 1]
    expect(np.abs(rows[0, -4:]).max() == 0, "Bound starts at zero")
    speed = -(rows[-1, -3] - rows[-2, -3]) * 60
    expect(
        abs(speed - 8) < 0.05,
        f"Bound leaves at {speed:.2f} m/s after {-rows[-1, -3]:.2f} m",
    )


# Mirror


def mirrored(rows, meta):
    """A clip played by the other side, from the two lists in the JSON file."""
    bones = len(meta["bones"])
    pose = rows[:, : bones * 8].reshape(len(rows), bones, 8)[:, meta["mirrorBones"]]
    pose = pose * np.array([1, -1, -1, 1, -1, 1, 1, 0], np.float32)
    shapes = rows[:, bones * 8 : -4][:, meta["mirrorShapes"]]
    root = rows[:, -4:] * np.array([-1, 1, -1, 1], np.float32)
    return np.hstack([pose.reshape(len(rows), -1), shapes, root])


def mirror(rig, levels, meta, motion, clips):
    flip = np.array([-1.0, 1, 1])
    twin = meta["mirrorBones"]
    rest = np.array([rig.data.bones[b].head_local for b in meta["bones"]])
    tail = np.array([rig.data.bones[b].tail_local for b in meta["bones"]])
    away = max(np.abs(p - p[twin] * flip).max() for p in (rest, tail)) * MM
    expect(away < 1, f"The skeleton is even within {away:.4f} mm")
    for key in ("mirrorBones", "mirrorShapes"):
        pairs = meta[key]
        expect([pairs[i] for i in pairs] == list(range(len(pairs))), f"{key} pair up")
    odd = [
        (a, meta["shapes"][i])
        for a, i in zip(meta["shapes"], meta["mirrorShapes"])
        if a.translate({76: 82}) != meta["shapes"][i].translate({76: 82})
    ]
    expect(not odd, f"Shapes swap sides only {odd}")
    tag = clips["Tag"]
    rows = motion[tag["start"] : tag["start"] + tag["frames"] + 1]
    other = mirrored(rows, meta)
    worst = 0
    for row, back in zip(rows, other):
        for i in range(len(twin)):
            for p in (rest, tail):
                was = turned(row, p[twin[i]], twin[i]) * flip
                worst = max(worst, np.linalg.norm(turned(back, p[i], i) - was) * MM)
    expect(
        worst < 0.1,
        f"Mirrored Tag is the mirror image of her bones within {worst:.4f} mm",
    )
    for level, parts in levels.items():
        v, t, skin, morph = parts["fur"]
        # Her crown and cheek locks differ on purpose. Compare what has a twin.
        even = gaps(v[:, :3] * flip, tree(v[:, :3], t)) < (
            0.5 if level == "near" else 2
        )
        found = []
        for k in (11, 21, 67):
            co = deform(v, skin, morph, rows[k], len(twin))[0] * flip
            moved = deform(v, skin, morph, other[k], len(twin))[0]
            found.append(spread(gaps(moved[even], tree(co, t))))
        median, high, worst = np.max(found, axis=0)
        expect(
            high < 6,
            f"Mirrored {level} coat, {even.mean():.0%} of it: median {median:.2f}, 99th {high:.2f}, worst {worst:.2f} mm",
        )


# Lids


def white(parts, row, bones, head_bone):
    """Share of the whites that a viewer in front of her face can see."""
    points, tris, base = [], [], 0
    for v, t, skin, morph in (parts["fur"], parts["bare"]):
        points.append(deform(v, skin, morph, row, bones)[0])
        tris.append(t + base)
        base += len(v)
    lids = tree(np.concatenate(points), np.concatenate(tris))
    v, t, skin, morph = parts["eyes"]
    t = t[(v[t, 15] == SCLERA).all(axis=1)]
    # The middles count too, since a flat triangle can poke out of a round lid.
    corners = deform(v, skin, morph, row, bones)[0][t]
    spots = np.concatenate([corners.reshape(-1, 3), corners.mean(axis=1)])
    facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    facing = np.concatenate([np.repeat(facing, 3, axis=0), facing])
    seen = np.zeros(len(spots), bool)
    for view in VIEWS:
        ray = turned(row, np.array([view, (0, 0, 0)], float), head_bone)
        ray = normalize(ray[:1] - ray[1:])[0]
        for i in np.flatnonzero(~seen & (facing @ ray > 0)):
            seen[i] = lids.ray_cast((spots[i] + ray * 1e-5).tolist(), ray)[0] is None
    return seen.mean()


def shut(levels, meta, motion):
    """No white shows through or over the lids while her eyes are closed."""
    bones, at = len(meta["bones"]), meta["shapes"].index("Eyelids.L/Close 6")
    closed = motion[motion[:, bones * 8 + at] > 0.999]
    head_bone = meta["bones"].index("DEF-Head")
    for level, parts in levels.items():
        most = max(white(parts, row, bones, head_bone) for row in closed)
        # An open eye must show, or the search itself would be blind.
        opened = white(parts, motion[0], bones, head_bone)
        expect(
            most < 0.002 and opened > 0.05,
            f"{level} lids: {most:.2%} of the white shows shut, {opened:.1%} open",
        )


# Truth for Unity


def truth(levels, motion, clips, bones):
    """Where some points must land, for a test of the game's own skinning."""
    rng = np.random.default_rng(11)
    rows = np.array([clips[c]["start"] + f for c, f in TRUTH_ROWS])
    out = {"rows": rows}
    for level, parts in levels.items():
        for name, count in TRUTH.items():
            v, _, skin, morph = parts[name]
            index = np.sort(rng.choice(len(v), count, False))
            out[f"{level}_{name}"] = index
            for word, linear in (("", True), ("_dual", False)):
                spots = []
                for row in motion[rows]:
                    for first in (0, 4, 8) if name == "hairs" else (0,):
                        # A hair moves as a whole: root, middle and tip in turn.
                        p = v[index].copy()
                        p[:, :3] = v[index, first : first + 3]
                        spots.append(
                            deform(p, skin[index], morph, row, bones, linear=linear)[0]
                        )
                shape = (len(rows), -1, count, 3)
                out[f"{level}_{name}{word}_at"] = np.array(spots, np.float32).reshape(
                    shape
                )
    np.savez_compressed(WORK / "truth.npz", **out)
    plain = {k: np.asarray(v).ravel().tolist() for k, v in out.items()}
    plain = {k: [round(x, 6) for x in v] for k, v in plain.items()}
    (WORK / "Luna-truth.json").write_text(json.dumps(plain))
    print(f"      Truth for {len(rows)} rows of motion in {WORK}")


def files():
    cube = np.fromfile(OUT / f"{NAME}-tone.bytes", np.uint8)
    expect(cube.size == 33**3 * 4, "The tone cube has 33 steps")
    cube = cube.reshape(33, 33, 33, 4).astype(int)
    gray = cube[range(33), range(33), range(33), :3]
    expect(
        (np.diff(gray, axis=0) >= 0).all() and np.ptp(gray, axis=1).max() < 4,
        "Grays rise evenly",
    )
    expect(cube[8, 8, 24, 0] > cube[8, 8, 24, 2], "Red runs fastest in the cube")
    expect(
        (OUT / f"{NAME}-iris.png").stat().st_size > 1000, "The iris picture is there"
    )


def main():
    rig = bpy.data.objects[RIG]
    luna_yarn.build(rig)
    meta, motion, clips = read()
    bones = len(meta["bones"])
    levels = {k: load(k) for k in ("near", "far")}
    total = sum(c["frames"] + 1 for c in meta["clips"])
    expect(
        total == len(motion), f"{len(motion)} rows of motion, {motion.nbytes:,} bytes"
    )
    sound(levels, meta, motion)
    files()
    travelled(motion, clips)
    for level, parts in levels.items():
        print(f"      Paws of the {level} mesh")
        planted(parts, motion, clips, bones)
    patted(rig, meta, motion, clips)
    mirror(rig, levels, meta, motion, clips)
    shut(levels, meta, motion)
    compare(rig, levels, motion, clips, bones)
    white = [parts["eyes"][0] for parts in levels.values()]
    expect(all((v[:, 15] == SCLERA).any() for v in white), "Eyes carry their kinds")
    truth(levels, motion, clips, bones)
    if FAILED:
        raise SystemExit(f"{len(FAILED)} checks failed")
    print("PASS Luna's game files")


if __name__ == "__main__":
    main()
