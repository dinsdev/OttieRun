"""Repack the approved iPhone Ottie for Unity, with his clips cut for the game.

    blender --factory-startup -b Art/Characters/Ottie-Film-Animation.blend \
        --python-exit-code 1 -P Art/Tools/export_ottie_game.py

Run `export_ottie_phone.py` first. The meshes, hairs, poses, colors and iris are
the ones Din approved on the phone. Only the hairs that were never drawn are left
out. The open file is only read, for the rest pose of each joint.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_ottie_tag import TAP
from build_ottie_tag import ground as braking
from export_ottie_phone import MORPH, SKIN, deform
from ottie_rig import RIG

ROOT = Path(__file__).resolve().parents[2]
PHONE = ROOT / ".work/phone/assets"
OUT = ROOT / "Game/Assets/Characters/Ottie"
SHARED = OUT.parent / "Shared"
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
# The share of the hairs that the approved "Comb M" coat draws.
DRAWN = 0.5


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


def write(level, name):
    parts = read(level)
    v, _, skins, morphs = parts[3]
    keep = int(len(v) * DRAWN)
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


def strands():
    """A tiling block of strand cross sections with every smaller size after it.

    Red is closeness to a hair and green a random tone, as `growStrands` makes on the phone.
    """
    cells, wide = 24, 128
    grid = np.stack(np.meshgrid(*[np.arange(cells)] * 3, indexing="ij"), -1).astype(
        np.uint32
    )
    h = grid[..., 0] * 73856093 ^ grid[..., 1] * 19349663 ^ grid[..., 2] * 83492791
    jitter = np.empty((cells, cells, cells, 3))
    for i in range(3):
        h = (h ^ (h >> 15)) * np.uint32(2246822519)
        h ^= h >> 13
        jitter[..., i] = (h & 0xFFFF) / 65535
    p = (np.arange(wide) + 0.5) / wide * cells
    p = np.stack(np.meshgrid(p, p, p, indexing="ij"), -1)
    base = np.floor(p).astype(int)
    best, tone = np.full((wide,) * 3, 9.0), np.zeros((wide,) * 3)
    for shift in np.ndindex(3, 3, 3):
        cell = base + np.array(shift) - 1
        r = jitter[tuple(np.moveaxis(cell % cells, -1, 0))]
        d = np.linalg.norm(p - cell - r, axis=-1)
        near = d < best
        best[near] = d[near]
        tone[near] = np.modf(r[..., 0] * 7 + r[..., 1] * 3)[0][near]
    block = np.stack([np.clip(1.12 - best, 0, 1), tone], -1)
    with open(SHARED / "Strands.bytes", "wb") as f:
        while True:
            # Red runs along x, so x is the fastest axis in the file.
            np.round(block.transpose(2, 1, 0, 3) * 255).astype(np.uint8).tofile(f)
            n = len(block) // 2
            if not n:
                break
            block = block.reshape(n, 2, n, 2, n, 2, 2).mean(axis=(1, 3, 5))


def main():
    assert bpy.app.background, "Export from a separate background session."
    OUT.mkdir(parents=True, exist_ok=True)
    SHARED.mkdir(exist_ok=True)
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
    write("hero", "near")
    low, high = reach(write("game", "far"), motion, len(names))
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
    strands()
    for clip in clips:
        rows = slice(clip["start"], clip["start"] + clip["frames"] + 1)
        print(
            f"GAME {clip['name']}: {clip['frames']} frames, lowest point "
            f"{min(low[rows]):.3f} to {max(low[rows]):.3f} m, top {min(high[rows]):.3f} to {max(high[rows]):.3f} m"
        )


if __name__ == "__main__":
    main()
