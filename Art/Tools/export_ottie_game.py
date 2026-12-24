"""Repack the approved iPhone Ottie for Unity, with his clips cut for the game.

    blender --factory-startup -b Art/Characters/Ottie-Film-Animation.blend \
        --python-exit-code 1 -P Art/Tools/export_ottie_game.py

Run `export_ottie_phone.py` first. The meshes, hairs, poses and iris are the ones Din
approved on the phone. The coat is painted here from every film hair, because the
phone's color for each vertex was too coarse to show how it is combed. The open file is
only read, for those hairs and for the rest pose of each joint.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_ottie_tag import TAP
from build_ottie_tag import ground as braking
from coat_paint import lit, paint, pieces, smoothed, worth
from export_ottie_phone import (
    MORPH,
    PAWS,
    SKIN,
    array,
    deform,
    flat_material,
    paw_color,
    strands,
)
from mathutils.kdtree import KDTree
from ottie_groom import normalize
from ottie_poses import test_pose
from ottie_rig import RIG

ROOT = Path(__file__).resolve().parents[2]
PHONE = ROOT / ".work/phone/assets"
OUT = ROOT / "Game/Assets/Characters/Ottie"
MAGIC = 0x3152544F
# First and last frame on the reel, and the frame that closes the clip.
CLIPS = {
    "Idle": (25, 288, 25),
    "Ready": (289, 504, 25),
    "Run": (1, 24, 1),
    "Dodge left": (524, 559, 19),
    "Dodge right": (584, 619, 7),
    "Jump": (645, 702, 703),
    "Landing": (703, 726, 1),
    "Slide": (752, 823, 1),
    "Trip": (849, 920, 1),
    "Tag": (946, 1107, 1107),
}
LOOPS = "Idle", "Run"
# The share of the phone's hairs to draw, and their width beside the phone's.
DRAWN = {"hero": (0.5, 1.0), "game": (0.5, 1.0)}
PAINT = {"hero": 2048, "game": 2048}  # Pixels across the painted coat
# How his pigment looks as a deep coat, fitted to the film's stops and studio pictures.
# The gain keeps cream inside the picture's range, and CoatLight.cs undoes it.
LOOK = (
    ((1.323, 0.034, -0.571), (0.545, 0.747, -0.488), (0.211, 0.576, -0.121)),
    (1 / 2.2, 1 / 1.2, 1 / 0.85),
)
# The film's pale fur is less yellow at his nape and under the back of his head.
PALE = {"Head | face and nape": (0.80, 0.78, 0.85), "": (0.72, 0.92, 1.15)}


def phone_rows(names, shapes):
    """The baked reel, one row a frame."""
    rows = np.fromfile(PHONE / "poses.bin", "<f4").reshape(1107, -1)
    assert rows.shape[1] == len(names) * 8 + len(shapes) + 1
    return rows


def cut(rows, bones):
    """Copy each clip out of the reel, with its closing key and its way over the ground."""
    made, clips = [], []
    for name, (first, last, close) in CLIPS.items():
        frames = [*range(first, last + 1), close]
        clip = np.zeros((len(frames), rows.shape[1] + 3), np.float32)
        clip[:, : rows.shape[1] - 1] = rows[np.array(frames) - 1, :-1]
        for i in range(1, len(clip)):
            # A quaternion and its negative are the same turn. Blending needs one sign.
            now = clip[i, : bones * 8].reshape(bones, 8)
            was = clip[i - 1, : bones * 8].reshape(bones, 8)
            flip = np.sum(now[:, :4] * was[:, :4], axis=1) < 0
            now[flip, :4] *= -1
        step = np.arange(len(clip))
        if name == "Tag":
            clip[:, -1] = [braking(f)[0] for f in step]
            assert first == TAP
        elif name not in ("Idle", "Ready"):
            clip[:, -1] = step * 8 / 60
        clips.append(
            {
                "name": name,
                "start": sum(len(m) for m in made),
                "frames": len(clip) - 1,
                "loop": name in LOOPS,
            }
        )
        made.append(clip)
    return np.concatenate(made), clips


def read(level):
    """One phone mesh as four parts of vertices, indices, skins and offsets."""
    data = (PHONE / f"{level}.bin").read_bytes()
    counts = np.frombuffer(data, "<u4", 12)
    at, parts = 48, []

    def take(kind, count):
        nonlocal at
        found = np.frombuffer(data, kind, count, at)
        at += found.nbytes
        return found

    for i in range(4):
        rows, wide = int(counts[i * 2]), 20 if i == 3 else 16
        vertices = take("<f4", rows * wide).reshape(rows, wide)
        indices = take("<u4", int(counts[i * 2 + 1]))
        parts.append(
            (vertices, indices, take(SKIN, rows), take(MORPH, int(counts[8 + i])))
        )
    assert at == len(data)
    return parts


def shown(name, root, tint):
    """The color of a hair as the camera sees it in the deep coat.

    Most of a hair's own color is lost among its neighbors.
    """
    color = lit(0.4 * tint + 0.6 * tint[nearest(root, root, 10)].mean(axis=1), *LOOK)
    pale = np.clip((tint[:, 1] - 0.12) / 0.1, 0, 1) * np.clip(root[:, 1] / 0.04, 0, 1)
    return color * (1 + pale[:, None] * (np.array(PALE.get(name, PALE[""])) - 1))


def film_hairs():
    """Every hair of the film coat by the part it grows on: line, way out and color."""
    found = {}
    for obj in bpy.data.collections["Groom"].all_objects:
        if obj.name == "Whiskers" or obj.data.materials[0].name == "Guard hair":
            continue
        host = obj.parent
        points, up, tint = strands(obj)
        if host.name in PAWS:
            shade = host.data.color_attributes.get("Shade")
            skin = array(shade.data, "color", 4)[:, :3] if shade else None
            skin = flat_material(host)[0] if skin is None else skin.mean(axis=0)
            tint = paw_color(host.name, points[:, 0], tint, skin)
        found.setdefault(host.name, []).append((points, up, tint))
    found = {k: [np.concatenate(x) for x in zip(*v)] for k, v in found.items()}
    return {
        k: (line, up, shown(k, line[:, 0], tint)) for k, (line, up, tint) in found.items()
    }


def nearest(points, spots, count):
    tree = KDTree(len(points))
    for i, p in enumerate(points.tolist()):
        tree.insert(p, i)
    tree.balance()
    return np.array([[h[1] for h in tree.find_n(p, count)] for p in spots.tolist()])


def under_leg(height, top):
    """Shade for the top of a foot. It lies under the leg, but its bake saw the foot alone."""
    return 1 - 0.8 * np.clip((height - top) / 0.05 + 1, 0, 1)


def coat(part, full, hairs, size, path):
    """Give the fur its painting, even shade and the fuller mesh's roundness."""
    v, t, skin, morphs = part
    v, t = v.copy(), t.reshape(-1, 3).astype(int)
    v[:, 7] = smoothed(v[:, 7], t, 6)
    if len(full) > len(v):
        # Thinned out triangles tilt their normals, which lit the back in patches.
        near = nearest(full[:, :3], v[:, :3], 6)
        same = np.einsum("ijk,ik->ij", full[near, 4:7], v[:, 4:7]) > 0.5
        smooth = np.einsum("ij,ijk->ik", same, full[near, 4:7])
        v[:, 4:7] = np.where(same.any(axis=1)[:, None], normalize(smooth), v[:, 4:7])
    piece = pieces(len(v), t)
    # Each part is one piece, in the order the phone's meshes were joined.
    names = [o.name for o in bpy.data.collections["Ottie"].all_objects if o.name in hairs]
    assert len(names) == piece.max() + 1, "A part of the coat has come apart"
    room = worth(v[:, 7], v[:, 4:7], len(full) > len(v))
    parts, order = [], []
    for k, name in enumerate(names):
        mine = np.flatnonzero(piece == k)
        local = np.full(len(v), -1)
        local[mine] = np.arange(len(mine))
        faces = local[t[piece[t[:, 0]] == k]]
        parts.append((v[mine, :3], v[mine, 4:7], faces, room[mine], hairs[name]))
        order.append(mine)
        if name.startswith("Film foot"):
            v[mine, 7] *= under_leg(v[mine, 2], v[mine, 2].max())
    src, tris, uv = paint(parts, size, path)
    src = np.concatenate(order)[src]
    v = v[src]
    v[:, 8:10] = uv
    return v, tris.ravel(), skin[src], morphs


def write(level, name, hairs):
    parts = read(level)
    full = parts[0][0] if level == "hero" else read("hero")[0][0]
    parts[0] = coat(parts[0], full, hairs, PAINT[level], OUT / f"Ottie-{name}-coat.png")
    v, _, skins, morphs = parts[3]
    share, wide = DRAWN[level]
    keep = int(len(v) * share)
    v = v.copy()
    v[:, 3] *= wide
    if level == "game":
        v[:, 11] = 1 + (v[:, 11] - 1) * 0.4  # A pixel each, so strong tones would sparkle
    # The color of the film hairs around each one, so none stands out as wire.
    roots, tint = (np.concatenate([h[k] for h in hairs.values()]) for k in (0, 2))
    near = nearest(roots[:, 0], v[:keep, :3], 8)
    host = np.repeat(list(hairs), [len(h[0]) for h in hairs.values()])[near[:, 0]]
    for foot in ("Film foot.L", "Film foot.R"):
        mine = np.flatnonzero(host == foot)
        v[mine, 7] *= under_leg(v[mine, 2], hairs[foot][0][:, 0, 2].max())
    v[:keep, 16:19] = 0.35 * tint[near[:, 0]] + 0.65 * tint[near].mean(axis=1)
    used = skins[:keep]["morphs"]
    last = int((used // 32 + used % 32).max())
    # The offsets are stored in the order of the hairs, so the unused ones are at the end.
    parts[3] = (v[:keep], np.zeros(0, "<u4"), skins[:keep], morphs[: max(1, last)])
    head = np.zeros(16, "<u4")
    head[:2] = MAGIC, 4
    head[2:10] = [n for p in parts for n in (len(p[0]), len(p[1]))]
    head[10:14] = [len(p[3]) for p in parts]
    with open(OUT / f"Ottie-{name}.bytes", "wb") as f:
        head.tofile(f)
        for part in parts:
            for block in part:
                block.tofile(f)
    print(
        f"GAME {name}: {(head[3] + head[5] + head[7]) // 3:,} triangles, {keep:,} hairs"
    )
    return parts


def reach(parts, motion, bones):
    """The lowest and highest point of his body in every row, in meters."""
    low, high = [], []
    solid = [(p[0], p[2], p[3]) for p in parts[:2]]
    for row in motion:
        # `deform` expects one closing column, as on the phone.
        z = [deform(v, s, m, row[:-3], bones)[0][:, 2] for v, s, m in solid]
        low.append(min(a.min() for a in z))
        high.append(max(a.max() for a in z))
    return low, high


def partner(name):
    """The same joint or shape on his other side. Looking left becomes looking right."""
    thing, _, key = name.partition("/")
    swap = {"L": "R", "R": "L"}
    if thing[-2:] in (".L", ".R"):
        thing = thing[:-1] + swap[thing[-1]]
    key = {"Left": "Right", "Right": "Left"}.get(key, key)
    return f"{thing}/{key}" if key else thing


def main():
    assert bpy.app.background, "Export from a separate background session."
    OUT.mkdir(parents=True, exist_ok=True)
    rig = bpy.data.objects[RIG]
    names = [b.name for b in rig.data.bones if b.name.startswith("DEF-")]
    shapes = [
        f"{o.name}/{k.name}"
        for o in bpy.data.collections["Ottie"].all_objects
        if o.type == "MESH" and not o.name.startswith(("Iris", "Sclera", "Catchlight"))
        if o.data.shape_keys
        for k in o.data.shape_keys.key_blocks[1:]
    ]
    phone = json.loads((PHONE / "ottie.json").read_text())
    assert (phone["bones"], phone["targets"]) == (len(names), len(shapes))
    motion, clips = cut(phone_rows(names, shapes), len(names))
    motion.tofile(OUT / "Ottie-motion.bytes")
    rig.animation_data.use_nla = False
    bpy.context.scene.frame_set(1)
    test_pose(rig, "Rest")
    hairs = film_hairs()
    write("hero", "near", hairs)
    low, high = reach(write("game", "far", hairs), motion, len(names))
    rest = [rig.data.bones[n].matrix_local for n in names]
    data = {
        "name": "Ottie",
        "influences": 4,
        "linear": 0,
        "bones": names,
        "parents": [
            names.index(rig.data.bones[n].parent.name) if i else -1
            for i, n in enumerate(names)
        ],
        "heads": [c for m in rest for c in m.translation],
        "turns": [
            c for m in rest for q in [m.to_quaternion()] for c in (q.x, q.y, q.z, q.w)
        ],
        "shapes": shapes,
        "mirrorBones": [names.index(partner(n)) for n in names],
        "mirrorShapes": [shapes.index(partner(s)) for s in shapes],
        "clips": clips,
        "low": low,
        "high": high,
        "head": phone["head"],
        "hips": phone["hips"],
        "hipsAt": phone["hipsAt"],
        "feet": phone["feet"],
        "feetAt": [v for foot in phone["feetAt"] for v in foot],
        "ball": phone["ball"],
        "radii": phone["radii"],
        "iris": [phone["iris"][0], phone["irisDepth"], phone["iris"][1]],
        "irisRadius": phone["irisRadius"],
        "gaze": phone["gaze"],
        "blink": phone["blink"][0] + phone["blink"][1],
    }
    (OUT / "Ottie.json").write_text(json.dumps(data, indent=1) + "\n")
    (OUT / "Ottie-tone.bytes").write_bytes((PHONE / "cube.bin").read_bytes())
    (OUT / "Ottie-iris.png").write_bytes((PHONE / "iris.png").read_bytes())
    for clip in clips:
        rows = slice(clip["start"], clip["start"] + clip["frames"] + 1)
        print(
            f"GAME {clip['name']}: {clip['frames']} frames, lowest point "
            f"{min(low[rows]):.3f} to {max(low[rows]):.3f} m, top {min(high[rows]):.3f} to {max(high[rows]):.3f} m"
        )


if __name__ == "__main__":
    main()
