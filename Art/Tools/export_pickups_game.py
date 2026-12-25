"""Pack the strawberry, the firefly jar, the ball of yarn, the dewdrop and a splash for Unity.

/Applications/Blender.app/Contents/MacOS/Blender --factory-startup -b --python-exit-code 1 \
    -P Art/Tools/export_pickups_game.py [-- NAMES]

Writes Berry, Jar, Yarn, Dewdrop and Splash into Game/Assets/Grove from the recipe in pickup_assets.py, or only
the ones that are named. They
float and turn, so like the boulder they store their paint, their normals and the shade in their
own folds, and the game lights them. The jar also stores the light it gives.
"""

import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pack_grove_game import OUT, Pack, code
from pickup_assets import dewdrop, jar, splash, strawberry, unit, yarn

RAYS, REACH, BOUNCE = 256, 0.12, 0.45


def shade(points, normals, tree):
    """How open each point is to empty space, with the pickup alone."""
    k = (np.arange(RAYS) + 0.5) / RAYS
    a = np.arange(RAYS) * np.pi * (3 - 5**0.5)
    dome = np.stack((np.sqrt(k) * np.cos(a), np.sqrt(k) * np.sin(a), np.sqrt(1 - k)), -1)
    side = unit(np.cross(normals, [0.31, 0.17, 0.94]))
    up = np.cross(normals, side)
    out = np.empty(len(points))
    for i, (p, n) in enumerate(zip(points, normals)):
        ways = dome[:, :1] * side[i] + dome[:, 1:2] * up[i] + dome[:, 2:] * n
        out[i] = sum(tree.ray_cast(Vector(p + 0.002 * n), Vector(w), REACH)[0] is None for w in ways) / RAYS
    return out / (1 - BOUNCE * (1 - out))


def byte(v):
    return np.round(np.clip(v, 0, 1) * 255).astype(np.uint8)


def pack(name, levels):
    every = np.concatenate([d["xyz"] for d in levels])
    file = Pack(name, every.min(axis=0), every.max(axis=0))
    said = []
    for i, d in enumerate(levels):
        tree = BVHTree.FromPolygons(d["xyz"].tolist(), d["tris"].tolist())
        open_ = d["least"] + (1 - d["least"]) * shade(d["xyz"], d["normal"], tree)
        n = len(open_)
        vertex = [
            ("place", ("<f4", 3), d["xyz"]),
            ("dye", ("u1", 4), byte(np.column_stack((np.sqrt(d["tone"]), d["shine"])))),
            ("faces", ("u1", 4), byte(np.column_stack((d["normal"] * 0.5 + 0.5, d["rim"])))),
            ("chart", ("<u2", 2), np.zeros((n, 2), "<u2")),
            ("own", ("u1", 4), np.column_stack((code(d["glow"]), byte(open_)))),
        ]
        said.append(file.add(f"Level {i}", vertex, d["xyz"], [d["tris"]]))
    size = file.save(OUT / f"{name}.grove")
    low, high = every.min(axis=0), every.max(axis=0)
    print(f"{name}: {said} faces, {size // 1024} KB, {np.round(low, 3)} to {np.round(high, 3)} m")


MODELS = {
    "Berry": lambda: [strawberry(i) for i in range(3)],
    "Jar": lambda: [jar(i) for i in range(2)],
    # The last one is the ball alone.
    "Yarn": lambda: [yarn(0), yarn(1), yarn(0, loose=False)],
    "Dewdrop": lambda: [dewdrop(i) for i in range(2)],
    "Splash": lambda: [splash()],
}

if __name__ == "__main__":
    given = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    for name in given or MODELS:
        pack(name, MODELS[name]())
