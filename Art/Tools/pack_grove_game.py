"""Reduce the lit grove to what the chase camera can see, and pack it for Unity.

Blender --factory-startup -b --python-exit-code 1 -P Art/Tools/pack_grove_game.py -- see
swift Art/Tools/see_grove_game.swift .work/grove-game
Blender --factory-startup -b Art/World/Grove.blend --python-exit-code 1 \
    -P Art/Tools/pack_grove_game.py -- pack hazards paint

`see` writes each piece for the visibility test. `pack` drops everything the camera
never sees and orders the leaves, so a distant tile can draw a few larger ones.
`hazards` does the same for the three obstacles. `paint` writes the ground, moss, felt
and bark pictures and the horizon. Everything goes to Game/Assets/Grove. Unity's
axes are X right, Y up and Z along the trail.
"""

import json
import struct
import sys
import zlib
from math import tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_grove_phone as phone
from export_grove_game import FIRST, NAMED, SHEET, WORK
from grove import ROOT
from grove_forest import BARK
from grove_ground import DETAIL, EARTH, GRAIN, RELIEF, RISE, STEP
from grove_light import SUNWARD
from grove_obstacles import WOOD
from grove_sprigs import sprig_picture

OUT = ROOT / "Game/Assets/Grove"
OPEN_SUN = np.array([1.545, 1.313, 0.865])
# Brighter light than this is white on screen.
BRIGHT = 6.0
# Leaves draw in this order, in four parts, so a distant tile can skip whole parts.
PARTS = (0, 0.07, 0.22, 0.52, 1)
# A sprig is a loose piece small enough to shrink away on its own.
SPRIG_FACES, SPRIG_SIZE = 420, 0.75
# Tiles that stand behind Ottie in the opening view.
BEHIND = ("Glade 1", "Approach", "Clearing", "Exit 1", "Daylight 2", "Cathedral 2")
# Ground runs this far under the next tile, so no hairline opens between them.
LAP = 0.03
# How far the sprigs on the roots are lifted.
LIFT = 0.032
# How much longer than in the bake a cap's fibres are. Short ones see the light of the cap they lie on.
WOOL = 1.3
# Smallest visible size of a leaf near the camera, in pixels on an iPhone 17 Pro.
SPECK = 14
# Light left at the stalk, both sides and the tip of a small blade.
DEEP = 0.56, 0.88, 0.96, 1.12
# Color of the border grass in the shade and in the sun, and how much broader than the film's.
SHADY, SUNNY, BROAD = np.array([0.74, 1.08, 1.5]), np.array([0.36, 0.47, 0.45]), 1.25
WOOLLY = 0.9, 0.38, 0.38
# The same for the broad leaves of `rounded` in export_grove_game.py, by how many points they have.
CROWN = (0.55, 0.78, 0.78, 0.96, 0.90, 0.96, 1.04, 1.04, 1.07)
CROWN = {13: (*CROWN, 0.88, 1.07, 1.07, 0.88), 11: (*CROWN, 1.07, 1.07)}
# Plainer versions of those leaves, in eight and four triangles.
PLAIN = (0, 2, 1), (1, 4, 3), (1, 2, 4), (2, 5, 4), (3, 4, 6), (4, 8, 6), (4, 7, 8), (4, 5, 7)
HALF = (0, 5, 3), (3, 5, 7), (3, 7, 6), (6, 7, 8)
KIND = {"Forest | Bark": 1, "Forest | Cap": 2}
# Pixels a broad leaf must cover near the camera to keep its round outline.
ROUND = 300
# The shaders know these too. How far a leaf reaches from its stalk, and the paint's chart.
REACH, CHART_LOW, CHART_SIZE = 2.4, -8.0, 32.0
# The leafy branch is lit alone on bare soil, which leaves it redder and darker than in the film.
# Its top leaves look at the open sky there, which the film's roots keep off them.
LEAFY = np.array([1.0, 1.24, 1.4])
CROWNED = {"sun": np.array([0.9, 1.0, 0.9]), "sky": np.array([0.70, 0.74, 0.42])}
# Brightness, as Blender takes it from a color.
GRAY = np.array([0.2126, 0.7152, 0.0722])


def start(name):
    return (NAMED.index(name) + FIRST) * STEP


def loose(xyz, tris, solid):
    """Which connected piece each solid face belongs to."""
    spot = np.round(xyz * 2048).astype(np.int64)
    _, same = np.unique(spot, axis=0, return_inverse=True)
    t = same.ravel()[tris[solid]]
    label = np.arange(same.max() + 1)
    while True:
        low = label[t].min(axis=1)
        before = label.copy()
        for i in range(3):
            np.minimum.at(label, t[:, i], low)
        label = label[label]
        if (label == before).all():
            return label[t[:, 0]]


def sprigs(d, looks):
    """A number for every small loose piece, leaf or stem, and -1 for the big forms."""
    tris, xyz = d["tris"], d["xyz"]
    group = d["leaf"][tris[:, 0]].astype(np.int64)
    ground = np.isin(d["slots"], [looks.index(n) for n in ("Moss banks", EARTH) if n in looks])
    solid = np.flatnonzero((group < 0) & ~ground)
    if len(solid):
        piece = loose(xyz, tris, solid)
        _, piece, count = np.unique(piece, return_inverse=True, return_counts=True)
        middle = xyz[tris[solid]].mean(axis=1)
        low = np.full((len(count), 3), np.inf)
        high = -low
        np.minimum.at(low, piece, middle)
        np.maximum.at(high, piece, middle)
        small = (count <= SPRIG_FACES) & ((high - low).max(axis=1) < SPRIG_SIZE * 1.6)
        group[solid] = np.where(small[piece], piece + group.max() + 1, -1)
    return group, ground


def raised(d, looks):
    """Lift the sprigs on the roots, whose lighter shape bulges over more of them than the film's does.

    A cap's fibres get their full length here.
    """
    tris, leaf = d["tris"], d["leaf"]
    bark = (d["slots"] == looks.index("Forest | Bark")) & (leaf[tris[:, 0]] < 0)
    tree = BVHTree.FromPolygons(d["xyz"].tolist(), tris[bark].tolist())
    on = np.unique(tris[d["slots"] == looks.index("Forest | Moss pile")])
    _, first, mine = np.unique(leaf[on], return_index=True, return_inverse=True)
    near = np.array([tree.find_nearest(Vector(p), 0.12)[0] is not None for p in d["xyz"][on[first]]])
    d["xyz"][on] += (LIFT * near[:, None] * d["normal"][on[first]])[mine]
    on = np.unique(tris[d["slots"] == looks.index("Forest | Wool")])
    if len(on):
        _, first, mine = np.unique(leaf[on], return_index=True, return_inverse=True)
        foot = d["xyz"][on[first]][mine]
        d["xyz"][on] = foot + (d["xyz"][on] - foot) * WOOL


def see():
    looks = json.loads((WORK / "looks.json").read_text())
    for old in WORK.glob("*.see"):
        old.unlink()
    for path in [WORK / f"strip-{ONLY}.npz"] if ONLY else (*WORK.glob("strip-*.npz"), *WORK.glob("hazard-*.npz")):
        d = np.load(path)
        name = path.stem.split("-", 1)[1]
        hazard = path.stem.startswith("hazard")
        if not hazard:
            d = dict(d)
            raised(d, looks)
        head = struct.pack(
            "<IIfI",
            len(d["xyz"]),
            len(d["tris"]),
            0 if hazard else -start(name),
            hazard + 2 * (name in BEHIND),
        )
        body = d["xyz"].astype("<f4").tobytes() + d["tris"].astype("<u4").tobytes()
        (WORK / f"{name}.see").write_bytes(head + body)
    print("GAME wrote pieces for", len(looks), "materials")


def unity(xyz, s):
    return np.column_stack((-xyz[:, 0], xyz[:, 2], -xyz[:, 1] - s))


def code(light):
    """Light as 8 bits a channel, finer in the dark."""
    return np.round(np.sqrt(np.clip(light / BRIGHT, 0, 1)) * 255).astype(np.uint8)


class Pack:
    """One file of meshes that share a box, so points fit in 16 bits."""

    def __init__(self, name, low, high):
        self.low, self.size = low - 0.01, high - low + 0.02
        self.blob, self.at = [], 0
        self.info = {"name": name, "low": self.low.tolist(), "size": self.size.tolist()}
        self.info |= {"bright": BRIGHT, "meshes": []}

    def write(self, data):
        data += b"\0" * (-len(data) % 4)
        self.blob.append(data)
        at, self.at = self.at, self.at + len(data)
        return at

    def add(self, name, vertex, xyz, parts, **more):
        """Vertex columns are written side by side. Parts are lists of faces."""
        used, flat = np.unique(np.concatenate(parts).ravel(), return_inverse=True)
        rows = np.zeros(len(used), np.dtype([(n, *t) for n, t, _ in vertex]))
        for n, _, value in vertex:
            rows[n] = value[used]
        wide = len(used) > 65535
        faces = flat.reshape(-1, 3).astype("<u4" if wide else "<u2")
        ends = np.cumsum([0] + [len(p) for p in parts]) * 3
        place = xyz[used]
        self.info["meshes"].append(
            {
                "name": name,
                "points": len(used),
                "stride": rows.dtype.itemsize,
                "pointsAt": self.write(rows.tobytes()),
                "indices": faces.size,
                "wide": bool(wide),
                "indicesAt": self.write(faces.tobytes()),
                "ends": ends.tolist(),
                "low": place.min(axis=0).tolist(),
                "high": place.max(axis=0).tolist(),
                **more,
            }
        )
        return len(faces)

    def place(self, xyz, w):
        q = np.clip((xyz - self.low) / self.size, 0, 1)
        return np.round(np.column_stack((q, w)) * 65535).astype("<u2")

    def save(self, path):
        text = json.dumps(self.info).encode()
        text += b" " * (-len(text) % 4)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"GROV" + struct.pack("<I", len(text)) + text + b"".join(self.blob))
        return path.stat().st_size


def charted(uv):
    q = (uv - CHART_LOW) / CHART_SIZE
    if q.min() < 0 or q.max() > 1:
        raise ValueError(f"Paint chart out of range, {uv.min()} to {uv.max()}")
    return np.round(q * 65535).astype("<u2")


def order(weight, rng):
    """A random order where pieces that show more tend to come first, as 0 to 1."""
    key = np.log(rng.random(len(weight))) / np.maximum(weight, 1e-3)
    rank = np.empty(len(weight))
    rank[np.argsort(-key)] = np.arange(len(weight)) / max(1, len(weight))
    return rank


def reduced(d, glow, pick, share, looks):
    """Collapse the picked solid faces, one material at a time."""
    out = []
    paint = np.column_stack((glow, d["dye"][:, 3]))
    for k, name in enumerate(looks):
        mine = pick & (d["slots"] == k)
        if mine.sum() < 4:
            continue
        kind = KIND.get(name, 0)
        x, _, c, uv, t, *_ = phone.lean(
            d["xyz"], paint, d["uv"][d["tris"][mine]].reshape(-1, 2), d["tris"][mine], k, share
        )
        if len(t):
            out.append((x, c, uv, t, kind))
    return out


def grown(tris, chosen, rings, xyz):
    """The chosen faces and their neighbors, so no gap opens at an edge of sight."""
    _, same = np.unique(np.round(xyz * 2048).astype(np.int64), axis=0, return_inverse=True)
    t = same.ravel()[tris]
    for _ in range(rings):
        near = np.zeros(same.max() + 1, bool)
        near[t[chosen]] = True
        chosen = near[t].any(axis=1)
    return chosen


def bank(d, glow, name, ground):
    """Banks and hills as a grid. Every tile uses the same columns, so edges meet."""
    s0 = start(name)
    xyz, tris = d["xyz"], d["tris"][ground]
    tree = BVHTree.FromPolygons(xyz.tolist(), tris.tolist())
    across = np.r_[2.96, np.linspace(3.1, 6.6, 15), np.linspace(7.2, 10, 6), 11.5, 13.5, 16, 19, 23, 28, 34, 41, 47.9]
    along = np.linspace(0, STEP, 65)
    points, tones = [], []
    for side in (1, -1):
        for v in along:
            for u in across:
                y = -(s0 + min(max(v, 0.02), STEP - 0.02))
                hit = tree.ray_cast(Vector((side * u, y, 60)), Vector((0, 0, -1)))
                if hit[0] is None:
                    hit = tree.find_nearest(Vector((side * u, y, 2)))
                corner = tris[hit[2]]
                a, b, c = (Vector(xyz[i]) for i in corner)
                n = (b - a).cross(c - a)
                w = np.array([(c - b).cross(hit[0] - b).dot(n), (a - c).cross(hit[0] - c).dot(n), 0])
                w /= max(n.dot(n), 1e-12)
                w[2] = 1 - w[0] - w[1]
                w = np.clip(w, 0, 1) / max(np.clip(w, 0, 1).sum(), 1e-6)
                points.append((side * u, -(s0 + (v + LAP if v == STEP else v)), hit[0].z))
                tones.append(w @ glow[corner])
    points, tones = np.array(points), np.array(tones)
    wide, tall = len(across), len(along)
    # Under the border grass the bank dips below the trail, which runs on beneath it.
    points[np.abs(points[:, 0]) < 3, 2] = -0.02
    # Tiles near and far use different grids. A skirt under each end closes the cracks between.
    n = len(points)
    ends = np.concatenate([np.arange(wide) + side * wide * tall + row * wide for side in (0, 1) for row in (0, tall - 1)])
    points = np.concatenate((points, points[ends] - [0, 0, 0.4]))
    tones = np.concatenate((tones, tones[ends]))
    levels = []
    # The first two are the same, so nothing moves where a tile comes near.
    for step in (1, 1, 4):
        cols = sorted({*range(0, wide, step), wide - 1})
        rows = list(range(0, tall, step))
        faces = []
        for side in (0, 1):
            base = side * wide * tall
            for i, j in zip(rows, rows[1:]):
                for p, q in zip(cols, cols[1:]):
                    a, b, c, e = (base + r * wide + k for r, k in ((i, p), (i, q), (j, q), (j, p)))
                    faces += [(a, b, c), (a, c, e)]
        for k in range(4):
            for p, q in zip(cols, cols[1:]):
                a, b, c, e = ends[k * wide + p], ends[k * wide + q], n + k * wide + q, n + k * wide + p
                faces += [(a, b, c), (a, c, e)]
        levels.append(np.array(faces))
    return points, tones, levels


def floor(d, name, looks):
    """The trail as a flat grid with the soil's own dye. The paint adds the detail."""
    s0, wide, tall = start(name), 25, 33
    mine = d["tris"][d["slots"] == looks.index(EARTH)]
    tree = BVHTree.FromPolygons(d["xyz"].tolist(), mine.tolist())
    points, tones = [], []
    for v in np.linspace(0, STEP, tall):
        for u in np.linspace(-phone.ACROSS / 2, phone.ACROSS / 2, wide):
            corner = mine[tree.find_nearest(Vector((u, -(s0 + v), 0)))[2]]
            points.append((u, -(s0 + (v + LAP if v == STEP else v)), 0))
            tones.append(d["dye"][corner, :3].mean(axis=0))
    faces = []
    for i in range(tall - 1):
        for j in range(wide - 1):
            a = i * wide + j
            faces += [(a, a + 1, a + wide + 1), (a, a + wide + 1, a + wide)]
    return np.array(points), np.array(tones), np.array(faces)


def matte(d, glow, looks):
    """Shade the moss and grass for the game.

    Take the bluish sheen off sunlit moss. It was recorded for one camera and looks pale from others.
    """
    dye = np.maximum(d["dye"][:, :3], 0.004)
    look = np.zeros(len(glow), int)
    look[d["tris"]] = d["slots"][:, None]
    blade = (d["leaf"] >= 0) & np.isin(look, [looks.index(n) for n in ("Forest | Moss pile", "Verge grass")])
    moss = np.where(look == looks.index("Forest | Bark"), np.clip(d["dye"][:, 3], 0, 1), blade)[:, None]
    light = glow / dye
    most = light[:, 1] * np.interp(light[:, 1], (0.3, 0.8), (1, 0.58))
    # The sheen is as strong on a dark sprig as on a pale one, so there it takes over the hue.
    yellow = dye[:, 1] / dye[:, 2] * np.interp(light[:, 1], (0.8, 1.3), (1, 0.10))
    pile = blade & (look == looks.index("Forest | Moss pile"))
    most = np.where(pile, np.minimum(most, light[:, 1] * yellow), most)
    calm = np.column_stack((light[:, :2], np.minimum(light[:, 2], most)))
    glow = glow + (calm * dye - glow) * moss
    # The film's grade turns very bright green pale. Held just under that, moss and sprigs stay yellow-green.
    peak = np.maximum(glow[:, 1:2], 1e-4)
    glow *= np.where((moss > 0.5) & (peak > 0.9), (0.9 + 0.4 * (peak - 0.9)) / peak, 1)
    # Bright hairs would show as dots along a cap's edge.
    glow[look == looks.index("Forest | Wool")] *= WOOLLY
    hair = np.flatnonzero((d["leaf"] >= 0) & (look == looks.index("Forest | Wool")))
    if len(hair):
        # Nor may one be much brighter than the cap at its foot. It stands clear of the shaded edge and catches more light.
        cap = d["tris"][(d["slots"] == looks.index("Forest | Cap")) & (d["leaf"][d["tris"][:, 0]] < 0)]
        tree = BVHTree.FromPolygons(d["xyz"].tolist(), cap.tolist())
        _, first, mine = np.unique(d["leaf"][hair], return_index=True, return_inverse=True)
        foot = np.array([tree.find_nearest(Vector(p))[2] for p in d["xyz"][hair[first]]])
        glow[hair] = np.minimum(glow[hair], 1.2 * glow[cap[foot]].mean(axis=1)[mine])
    # Each blade was lit as one piece. In the film its stalk sinks into the shade between its neighbors.
    # The whole blade takes the hue of its tip, because a pale stalk looks dead.
    on = np.flatnonzero(blade)
    _, first, many = np.unique(d["leaf"][on], return_index=True, return_counts=True)
    first = on[first[many == 4]]
    tip = glow[first + 3]
    for i, deep in enumerate(DEEP):
        tone = np.minimum(glow[first + i, 1] / np.maximum(tip[:, 1], 1e-4), 1.1)
        glow[first + i] = tip * (tone * deep)[:, None]
    grass = first[look[first] == looks.index("Verge grass")]
    sunny = np.interp(light[grass + 3, 1], (0.9, 1.7), (0, 1))[:, None]
    middle = d["xyz"][grass + 1] / 2 + d["xyz"][grass + 2] / 2
    for i in range(4):
        glow[grass + i] *= SHADY + (SUNNY - SHADY) * sunny
    for i in (1, 2):
        d["xyz"][grass + i] = middle + (d["xyz"][grass + i] - middle) * BROAD
    on = np.flatnonzero((d["leaf"] >= 0) & (look == looks.index("Forest | Leaves")))
    _, first, many = np.unique(d["leaf"][on], return_index=True, return_counts=True)
    for points, tones in CROWN.items():
        for i, deep in enumerate(tones):
            glow[on[first[many == points]] + i] *= deep
    return glow


def clumps(xyz, s0):
    """Where the bank's sprigs stand in a clump, 1, or in a pocket between clumps, 0. Joins at every tile's end."""
    rng = np.random.default_rng(11)
    out = np.zeros(len(xyz))
    for _ in range(12):
        long, turn = rng.uniform(1.0, 1.9), rng.uniform(0, np.pi)
        along = np.round(STEP / long * np.cos(turn)) / STEP
        out += np.sin(2 * np.pi * (xyz[:, 0] / long * np.sin(turn) + (-xyz[:, 1] - s0) * along + rng.random()))
    out = np.clip(0.55 + out / 12**0.5 * 0.55, 0, 1)
    return out * out * (3 - 2 * out)


def crowd(tips, xyz, cell=0.14):
    """How many of the tips stand around each point, blended smoothly between the cells of a grid."""
    low = np.minimum(tips.min(axis=0), xyz.min(axis=0)) - cell
    size = np.ceil((np.maximum(tips.max(axis=0), xyz.max(axis=0)) - low) / cell).astype(int) + 3

    def corners(p):
        at = (p - low) / cell
        base = np.floor(at).astype(int)
        for k in np.ndindex(2, 2, 2):
            share = np.abs(1 - np.array(k) - (at - base)).prod(axis=1)
            yield np.ravel_multi_index((base + k).T, size), share

    full = np.zeros(size.prod(), np.float32)
    for at, share in corners(tips):
        full += np.bincount(at, share, len(full)).astype(np.float32)
    return sum(full[at] * share for at, share in corners(xyz))


def settle(d, points, faces, ground):
    """How far each blade and sprig on the banks moves, to stand on the grid instead of the film's bank."""
    xyz, leaf = d["xyz"], d["leaf"]
    film = BVHTree.FromPolygons(xyz.tolist(), d["tris"][ground].tolist())
    grid = BVHTree.FromPolygons(points.tolist(), faces.tolist())
    on = np.flatnonzero(leaf >= 0)
    _, first, mine = np.unique(leaf[on], return_index=True, return_inverse=True)
    move = np.zeros(len(first))
    for i, (x, y, z) in enumerate(xyz[on[first]]):
        if not 2.97 < abs(x) < 7:
            continue
        a, b = (t.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))[0] for t in (film, grid))
        if a and b and abs(z - a.z) < 0.06:
            move[i] = b.z - a.z
    out = np.zeros(len(xyz))
    out[on] = move[mine]
    return out


def tile(name, looks, rng):
    path = WORK / f"strip-{name}.npz"
    d = dict(np.load(path))
    s0 = start(name)
    glow = phone.spread(d, phone.probe(d), np.load(WORK / f"raw-{name}.npy"))
    glow = np.clip(matte(d, glow, looks), 0, BRIGHT)
    raised(d, looks)
    tris, xyz = d["tris"], d["xyz"]
    seen = np.fromfile(WORK / f"{name}.seen", "<u4").reshape(-1, 4).astype(float)
    group, ground = sprigs(d, looks)
    points, tones, levels = bank(d, glow, name, d["slots"] == looks.index("Moss banks"))
    move = settle(d, points, levels[0], ground)
    xyz[:, 2] += move
    # Sprigs in the pockets lie in the shade of the clumps around them.
    pile = np.isin(np.arange(len(xyz)), tris[d["slots"] == looks.index("Forest | Moss pile")]) & (move != 0)
    root = np.full(d["leaf"].max() + 1, len(xyz))
    np.minimum.at(root, d["leaf"][pile], np.flatnonzero(pile))
    clump = clumps(xyz, s0)
    clump[pile] = clump[root[d["leaf"][pile]]]
    glow[pile] *= (0.66 + 0.62 * clump[pile])[:, None]
    ends = tris.max(axis=1)[pile[tris[:, 0]]]
    glow[np.unique(ends)] *= 1.15
    # Moss under a cluster of sprigs on a root lies in their shade.
    clear = np.isin(d["slots"], looks.index("Forest | Moss pile")) & (seen[:, :2].max(axis=1) > 0) & ~pile[tris[:, 0]]
    root = np.unique(tris[(d["slots"] == looks.index("Forest | Bark")) & (d["leaf"][tris[:, 0]] < 0)])
    many = crowd(xyz[np.unique(tris[clear].max(axis=1))], xyz[root])
    glow[root] *= (1.08 - 0.40 * np.clip(many / 2.5, 0, 1) * np.clip(d["dye"][root, 3], 0, 1))[:, None]
    tones *= (0.48 + 0.68 * clumps(points, s0))[:, None]
    here = unity(xyz, s0)
    rays = [np.array(r) for r in json.loads((WORK / "beams.json").read_text()).get(name[:-2], [])]
    air = [unity(r.reshape(-1, 4)[:, :3], 0) for r in rays]
    every = np.concatenate([here, *air, [(0, 0, STEP + LAP)]])
    pack = Pack(name, every.min(axis=0), every.max(axis=0))
    count = {}

    def leaves(label, chosen, weight):
        """Loose pieces as one mesh in four parts, nearest-only pieces last."""
        faces = np.flatnonzero((group >= 0) & chosen[np.maximum(group, 0)] & ~spare)
        ids, mine = np.unique(group[faces], return_inverse=True)
        rank = order(weight[ids], rng)
        # A cap never loses its spots, and its wool goes first.
        rank = np.where(spots[ids], rank * 0.06, np.where(wool[ids], 0.75 + rank / 4, rank))
        # A point can belong to one piece only.
        owner = np.full(len(xyz), -1)
        owner[tris[faces]] = mine[:, None]
        low = np.full((len(ids), 3), np.inf)
        keep = np.flatnonzero(owner >= 0)
        # Leaves shrink toward their stalk, which is their first point.
        first = np.full(len(ids), len(xyz))
        np.minimum.at(first, owner[keep], keep)
        low = here[first]
        reach = np.zeros_like(here)
        reach[keep] = here[keep] - low[owner[keep]]
        if np.abs(reach).max() > REACH:
            raise ValueError(f"{name} has a leaf {np.abs(reach).max():.2f} m long")
        ranks = np.zeros(len(xyz))
        ranks[keep] = rank[owner[keep]]
        still = np.zeros(len(xyz), bool)
        still[keep] = (spots | wool)[ids[owner[keep]]]
        sway = np.where((d["leaf"] >= 0) & ~still, np.clip(d["height"] * 40 / 255, 0, 1), 0)
        light = np.column_stack((code(glow), np.floor(ranks * 255.99).astype(np.uint8)))
        # Only small leaves may grow with distance. A shrub's whole heart would show as a blot.
        extent = np.zeros(len(ids))
        np.maximum.at(extent, owner[keep], np.linalg.norm(reach[keep], axis=1))
        grows = np.zeros(len(xyz))
        grows[keep] = np.clip((0.45 - extent[owner[keep]]) / 0.25, 0, 1) * ~still[keep]
        arm = np.round(np.column_stack((reach / REACH, grows)) * 127).astype(np.int8)
        part = np.searchsorted(PARTS, rank, side="right") - 1
        rows = [faces[part[mine] == k] for k in range(4)]
        # Keep each leaf's faces together.
        vertex = [("place", ("<u2", 4), pack.place(here, sway)), ("light", ("u1", 4), light), ("arm", ("i1", 4), arm)]
        made = 0
        for k, r in enumerate(rows):
            if len(r):
                r = r[np.argsort(rank[np.searchsorted(ids, group[r])], kind="stable")]
                made += pack.add(f"{label} {k}", vertex, here, [tris[r]])
        return made

    def solid(label, pieces):
        if not pieces:
            return 0
        x = np.concatenate([p[0] for p in pieces])
        c = np.concatenate([p[1] for p in pieces])
        uv = np.concatenate([p[2] for p in pieces])
        at = np.cumsum([0] + [len(p[0]) for p in pieces])
        parts = [[p[3] + a for p, a in zip(pieces, at) if p[4] == k] for k in range(3)]
        parts = [np.concatenate(p) if p else np.zeros((0, 3), int) for p in parts]
        u = unity(x, s0)
        light = np.column_stack((code(c[:, :3]), np.zeros(len(x), np.uint8)))
        chart = charted(uv)
        vertex = [("place", ("<u2", 4), pack.place(u, np.clip(c[:, 3], 0, 1))), ("light", ("u1", 4), light), ("chart", ("<u2", 2), chart)]
        return pack.add(label, vertex, u, parts)

    # Pixels each loose piece covers at its best, near, further off and far away.
    pieces = group.max() + 1
    px = np.stack([np.bincount(group[group >= 0], seen[group >= 0, b], pieces) for b in range(4)], 1)
    faces = np.bincount(group[group >= 0], minlength=pieces)
    show = np.maximum(px[:, 0] / 6, np.maximum(px[:, 1], px[:, 2] * 4))
    look = np.zeros(pieces, int)
    look[group[group >= 0]] = d["slots"][group >= 0]
    spots = np.isin(look, [looks.index("Forest | Flesh")]) & (faces == 90)
    wool = look == looks.index("Forest | Wool")
    # Single hairs are thin. Together they make the soft edge of a cap.
    chosen = np.where(wool, px[:, 0] > 3, show * 6 / SPECK > np.maximum(1, faces / 6))
    # In the film even the tips of sunken sprigs break up the moss.
    chosen |= (look == looks.index("Forest | Moss pile")) & (show * 6 / SPECK > 0.5)
    # A broad leaf that never comes near keeps its outline in fewer triangles.
    spare = np.zeros(len(tris), bool)
    broad = look == looks.index("Forest | Leaves")
    large, small = px[:, 0] > ROUND, (px[:, 0] < 60) & (px[:, 1] < 260)
    for many in (12, 10):
        for pick, plain in ((~large & ~small, PLAIN), (small, HALF)):
            thin = np.flatnonzero((group >= 0) & (broad & pick & (faces == many))[np.maximum(group, 0)])
            thin = thin[np.argsort(group[thin], kind="stable")].reshape(-1, many)
            tris[thin[:, : len(plain)]] = tris[thin].min(axis=(1, 2))[:, None, None] + np.array(plain)
            spare[thin[:, len(plain) :]] = True
    # A big plain leaf is worth more than a small one with many faces.
    weight = np.maximum(px[:, 1] + 4 * px[:, 2], 0.02 * px[:, 0]) / np.sqrt(faces + 1)
    count["leaves"] = leaves("Leaves", chosen, weight)
    big = (group < 0) & ~ground
    near = grown(tris, big & (seen[:, :3].max(axis=1) > 0), 1, xyz) & big
    middle = grown(tris, big & (seen[:, 1:3].max(axis=1) > 0), 1, xyz) & big
    away = grown(tris, big & (seen[:, 2] > 1), 1, xyz) & big
    # No version is simplified, only cut down to what shows. A simpler root would jump where it swaps.
    for label, pick in (("Solid 0", near), ("Solid 1", middle), ("Solid 2", away)):
        count[label] = solid(label, reduced(d, glow, pick, 1, looks))
    if name in BEHIND:
        extra = (px[:, 3] > SPECK * 1.5) & ~chosen
        if extra.any():
            count["back leaves"] = leaves("Back leaves", extra, px[:, 3])
        back = grown(tris, big & (seen[:, 3] > 3), 1, xyz) & big & ~near
        count["back solid"] = solid("Back solid", reduced(d, glow, back, 0.5, looks))
    u = unity(points, s0)
    light = np.column_stack((code(tones), np.zeros(len(u), np.uint8)))
    vertex = [("place", ("<u2", 4), pack.place(u, np.zeros(len(u)))), ("light", ("u1", 4), light), ("chart", ("<u2", 2), np.zeros((len(u), 2)))]
    for k, level in enumerate(levels):
        count[f"bank {k}"] = pack.add(f"Bank {k}", vertex, u, [level])
    points, tones, faces = floor(d, name, looks)
    u = unity(points, s0)
    light = np.column_stack((np.round(np.sqrt(np.clip(tones, 0, 1)) * 255), np.zeros(len(u)))).astype(np.uint8)
    vertex = [("place", ("<u2", 4), pack.place(u, np.zeros(len(u)))), ("light", ("u1", 4), light), ("chart", ("<u2", 2), np.zeros((len(u), 2)))]
    pack.add("Trail", vertex, u, [faces])
    if rays:
        places, sheets, at = [], [], 0
        for r, u in zip(rays, air):
            tall, wide = r.shape[:2]
            a = (np.arange(tall - 1)[:, None] * wide + np.arange(wide - 1)).ravel() + at
            sheets.append(np.concatenate((np.column_stack((a, a + 1, a + wide + 1)), np.column_stack((a, a + wide + 1, a + wide)))))
            places.append(pack.place(u, np.clip(r[..., 3].ravel(), 0, 1)))
            at += len(u)
        u, zero = np.concatenate(air), np.zeros((at, 4))
        vertex = [("place", ("<u2", 4), np.concatenate(places)), ("light", ("u1", 4), zero), ("chart", ("<u2", 2), zero[:, :2])]
        pack.add("Beams", vertex, u, [np.concatenate(sheets)])
    size = pack.save(OUT / f"Tiles/{name}.grove")
    before = len(tris)
    print(f"GAME {name}: {before:,} faces, " + ", ".join(f"{k} {v:,}" for k, v in count.items()) + f", {size / 1e6:.1f} MB")
    return pack


def simpler(tris, leaf, group):
    """The branch's canopy leaves in four triangles for a distance. The rest stays as it is."""
    owner = leaf[tris[:, 0]]
    sizes = np.bincount(leaf[leaf >= 0], minlength=1)
    canopy = (owner >= 0) & (sizes[np.maximum(owner, 0)] == 12)
    ids = np.unique(owner[canopy])
    foot = np.array([np.argmax(leaf == i) for i in ids], int).reshape(-1, 1, 1)
    # Its foot, its lower and upper shoulders and its tip.
    fresh = foot + np.array([(0, 3, 1), (1, 3, 9), (1, 9, 7), (7, 9, 10)])
    return np.concatenate((tris[~canopy], fresh.reshape(-1, 3))), np.concatenate((group[~canopy], np.repeat(ids, 4))), ids


def hazard(name):
    rng = np.random.default_rng(6)
    d = dict(np.load(WORK / f"hazard-{name}.npz"))
    looks = d.pop("looks").tolist()
    lit = {}
    for lamp in ("sun", "sky"):
        glow = np.clip(phone.spread(d, phone.probe(d), d[lamp]), 0, 60)
        lit[lamp] = np.clip(glow / d[f"{lamp}-open"].mean(axis=0), 0, BRIGHT)
    group, _ = sprigs(d, looks)
    tris, xyz = d["tris"], d["xyz"]
    if "Forest | Leaves" in looks:
        # The round cores under the leaves are small, but they never thin out or grow like a sprig.
        group[(d["slots"] == looks.index("Forest | Leaves")) & (d["leaf"][tris[:, 0]] < 0)] = -1
    here = unity(xyz, 0)
    seen = np.fromfile(WORK / f"{name}.seen", "<u4").reshape(-1, 4).astype(float)
    pack = Pack(name, here.min(axis=0) - 0.2, here.max(axis=0) + 0.2)
    pieces = max(group.max() + 1, 1)
    px = np.stack([np.bincount(group[group >= 0], seen[group >= 0, b], pieces) for b in range(3)], 1)
    rank = order(px[:, 1] + 0.05 * px[:, 0], rng)
    # The highest leaf stays at any distance, so the obstacle never looks lower than its rule.
    crown = group[np.argmax(np.where(group >= 0, xyz[tris, 2].max(axis=1), -np.inf))]
    # Toes and knots are small enough to count as sprigs, and still have bark.
    wood = np.zeros(len(xyz), bool)
    wood[tris[d["slots"] == looks.index("Forest | Bark")]] = True
    # The bake sees a sawn off end from its dark inside. It takes the light of the nearest open bark.
    ends = np.flatnonzero(wood & ~d["uv"].any(axis=1))
    beside = np.flatnonzero(wood & d["uv"].any(axis=1) & (d["dye"][:, 3] < 0.1))
    beside = beside[lit["sky"][beside, 1] >= np.median(lit["sky"][beside, 1])]
    near = beside[[np.argmin(((xyz[beside] - xyz[i]) ** 2).sum(axis=1)) for i in ends]]
    own = d["dye"][:, :3] * d["glow"][:, None]
    for lamp, light in lit.items():
        # The film's bark is dark where it shows around a saw cut, which keeps the pale face clear of the trail.
        light[ends] = 0.4 * light[near]
        if "Forest | Leaves" in looks:
            leaves = np.unique(tris[d["slots"] == looks.index("Forest | Leaves")])
            top = np.interp(xyz[leaves, 2], (1.8, 2.0), (0, 1))[:, None]
            light[leaves] *= LEAFY + (CROWNED[lamp] - LEAFY) * top
            # The round cores show between the leaves. In the film light passes through to them.
            light[leaves[d["leaf"][leaves] < 0]] *= 2.5
    if "Forest | Moss pile" in looks:
        # The film's moss is thicker than this one, so it holds more shade, most of all where it hangs.
        moss = np.unique(tris[d["slots"] == looks.index("Forest | Moss pile")])
        lit["sun"][moss] *= 0.7 if name == "Log" else 0.55
        lit["sky"][moss] *= 1.12 if name == "Log" else 0.95
    if name == "Log":
        # Its cut faces look away from the sun. Alone in the bake they catch light from sunny soil all around.
        cut = np.unique(tris[d["slots"] == looks.index(WOOD)])
        lit["sun"][cut] *= 0.4
        lit["sky"][cut] *= 0.9
    paint = np.column_stack((lit["sun"], lit["sky"], own, d["dye"][:, 3]))
    fewer, owner, canopy = simpler(tris, d["leaf"], group)
    leafy = np.isin(np.arange(pieces), canopy)
    pile = np.zeros(pieces, bool)
    if "Forest | Moss pile" in looks:
        pile[group[(group >= 0) & (d["slots"] == looks.index("Forest | Moss pile"))]] = True
    # Splinters, knots and flaps of bark are loose too. They all stay, at their own size, or the trunk would
    # change its outline and show holes where it gets simpler.
    hard = np.zeros(pieces, bool)
    hard[group[(group >= 0) & (d["leaf"][tris[:, 0]] < 0)]] = True
    said = []
    # Near the camera the branch spends its triangles on the leaves.
    close = 2100 if len(canopy) else 6000
    for level, (budget, share, grow) in enumerate(((close, 1, 1), (1700, 0.45, 1.35), (420, 0.14, 2.0))):
        band = seen[:, level:3].max(axis=1)
        big = grown(tris, (group < 0) & (band > 0), 1, xyz) & (group < 0)
        out = []
        for k, look in enumerate(looks):
            mine = big & (d["slots"] == k)
            if mine.sum() < 4:
                continue
            chart = d["uv"][tris[mine]].reshape(-1, 2)
            ratio = min(1, budget / big.sum())
            if look == WOOD and not level:
                ratio = 1  # The painted rings live on its points.
            # Two passes, because a point carries only four numbers through the reducer.
            x, _, c, uv, t, *_ = phone.lean(xyz, np.column_stack((paint[:, :3], paint[:, 9])), chart, tris[mine], k, ratio)
            tree = BVHTree.FromPolygons(xyz.tolist(), tris[mine].tolist())
            rest = np.empty((len(x), 6))
            for i, p in enumerate(x):
                spot, _, face, _ = tree.find_nearest(Vector(p))
                corner = tris[mine][face]
                w = 1 / (np.linalg.norm(xyz[corner] - np.array(spot), axis=1) + 1e-5)
                rest[i] = (w / w.sum()) @ paint[corner, 3:9]
            out.append((x, c[:, :3], rest, c[:, 3], uv, t, look == "Forest | Bark"))
        chosen = (px[:, level:].max(axis=1) > (SPECK / 2, 4, 1)[level]) & (rank < share)
        # Sprigs are small, but together they make the moss. Most stay where the trunk gets simpler, so it keeps its shape.
        if level < 2:
            chosen |= pile & (px.max(axis=1) > 2) & (rank < (1, 0.75)[level])
        # The branch's leaves are few and cheap further off, and without them its dark core shows.
        chosen |= leafy & (px.max(axis=1) > 0) & (rank < (1, 1, 0.6)[level])
        chosen |= hard & (px[:, level:].max(axis=1) > 0)
        chosen[crown] = True
        faced, part = (fewer, owner) if level else (tris, group)
        faces = np.flatnonzero((part >= 0) & chosen[np.maximum(part, 0)])
        if len(faces):
            used, flat = np.unique(faced[faces], return_inverse=True)
            owns = np.empty(len(xyz), int)
            owns[faced[faces]] = part[faces][:, None]
            first = np.full(pieces, len(xyz))
            np.minimum.at(first, owns[used], used)
            root = xyz[first[owns[used]]]
            # A sprig stops growing where it would pass the outline. An obstacle never looks bigger
            # than it is, and the gap under the branch stays open.
            arm, low, high = xyz[used] - root, xyz[used].min(axis=0), xyz[used].max(axis=0)
            room = np.where(arm > 1e-6, high - root, np.where(arm < -1e-6, low - root, np.inf))
            room = (room / np.where(np.abs(arm) > 1e-6, arm, 1)).min(axis=1)
            # Most canopy leaves and sprigs stay, so each grows less.
            most = np.where(leafy | (pile & (level < 2)), np.sqrt(grow), np.where(hard, 1.0, grow))
            np.minimum.at(most, owns[used], room)
            x = root + arm * np.maximum(most, 1)[owns[used]][:, None]
            out.append((x, paint[used, :3], paint[used, 3:9], d["dye"][used, 3] * wood[used], d["uv"][used], flat.reshape(-1, 3), wood[used]))
        at = np.cumsum([0] + [len(p[0]) for p in out])
        x, sun, rest, cover, uv = (np.concatenate([p[i] for p in out]) for i in range(5))
        # A sawn off end has no chart, so it takes no grain.
        bark = np.concatenate([np.full(len(p[0]), p[6]) for p in out]) & uv.any(axis=1)
        t = np.concatenate([p[5] + a for p, a in zip(out, at)])
        u = unity(x, 0)
        # The crown of a trunk, which gets more light under the roots than the trail does.
        crowned = np.interp(x[:, 2], (1.2, 2.2), (0, 1)) * (name == "Trunk")
        crowned = np.round(crowned**2 * (3 - 2 * crowned) * 255)
        vertex = [
            ("place", ("<f4", 3), u),
            ("sun", ("u1", 4), np.column_stack((code(sun), bark * 255))),
            ("sky", ("u1", 4), np.column_stack((code(rest[:, :3]), np.round(np.clip(cover, 0, 1) * 255)))),
            ("chart", ("<u2", 2), charted(uv)),
            ("own", ("u1", 4), np.column_stack((code(rest[:, 3:]), crowned))),
        ]
        said.append(pack.add(f"Level {level}", vertex, u, [t]))
    pack.info["sheet"] = SHEET
    # The shade fades out before the edge of its picture, so no straight line shows.
    side = (np.arange(len(d["under"])) + 0.5) / len(d["under"]) * SHEET
    side = np.clip(np.minimum(side, SHEET - side) / 0.5 - 0.1, 0, 1)
    under = 1 - (1 - d["under"]) * np.minimum.outer(side, side)
    if under[[0, -1]].min() < 1 or under[:, [0, -1]].min() < 1 or not np.isfinite(under).all():
        raise ValueError(f"{name} has no clean shade picture")
    pack.info["under"] = np.round(np.clip(under, 0, 1), 3)[::-1, ::-1].ravel().tolist()
    size = pack.save(OUT / f"Hazards/{name}.grove")
    print(f"GAME {name}: {len(tris):,} faces to {said}, {size / 1e6:.2f} MB")


def pack():
    looks = json.loads((WORK / "looks.json").read_text())
    rng = np.random.default_rng(6)
    if ONLY:
        return tile(ONLY, looks, rng)
    for name in NAMED:
        tile(name, looks, rng)
    trail()


def hazards():
    for name in ("Trunk", "Log", "Branch"):
        hazard(name)


def trail():
    """The light on the trail. Sky light in color, and how much of the sun arrives."""
    both, sun = np.load(WORK / "trail-all.npy"), np.load(WORK / "trail-sun.npy")
    sky = np.maximum(both - sun, 0)
    # Smooth the sky light's noise and leave the sun's edges alone.
    sky = phone.soften(phone.soften(sky))
    open_ = np.clip((sun / OPEN_SUN).mean(axis=2), 0, 1)
    # The margin under the border grass is black. Carry the light out from the trail.
    x = (np.arange(192) + 0.5) / 192 * phone.ACROSS - phone.ACROSS / 2
    clear = np.flatnonzero(np.abs(x) < 2.85)
    nearest = np.clip(np.arange(192), clear[0], clear[-1])
    sky, open_ = sky[:, nearest], open_[:, nearest]
    rgba = np.dstack((code(sky), np.round(open_ * 255).astype(np.uint8)))
    # From Blender's left to right into Unity's, where X runs the other way.
    rgba = rgba[:, ::-1]
    info = {"name": "Trail light", "bright": BRIGHT, "across": phone.ACROSS, "meshes": []}
    info |= {"wide": 192, "long": 512, "tiles": NAMED, "joins": [f"{a}>{b}" for a, b in JOINS]}
    text = json.dumps(info).encode()
    text += b" " * (-len(text) % 4)
    (OUT / "Trail light.grove").write_bytes(b"GROV" + struct.pack("<I", len(text)) + text + rgba.tobytes())
    joins = []
    for i, a in enumerate(NAMED):
        for j, b in enumerate(NAMED):
            if (a, b) in JOINS:
                before, after = both[(i + 1) * 512 - 4 : (i + 1) * 512].mean(0), both[j * 512 : j * 512 + 4].mean(0)
                joins.append((a, b, np.abs(before - after)[16:-16].mean()))
    for a, b, off in joins:
        print(f"GAME join {a} to {b}: light differs by {off:.3f}")


# Every pair the game may join. Trail.cs holds the same list, and a test compares them.
JOINS = [
    ("Exit 1", "Clearing"),
    ("Clearing", "Glade 1"),
    ("Glade 1", "Approach"),
    ("Approach", "Cathedral 1"),
    ("Cathedral 1", "Daylight 1"),
    ("Cathedral 1", "Daylight 2"),
    ("Daylight 1", "Cathedral 2"),
    ("Cathedral 2", "Daylight 2"),
    ("Daylight 2", "Exit 1"),
    ("Daylight 2", "Exit 2"),
    ("Exit 2", "Glade 2"),
    ("Glade 2", "Approach"),
]


def png(path, value):
    """An 8-bit picture, top row first."""
    value = np.ascontiguousarray(value, np.uint8)
    if value.ndim == 2:
        value = value[..., None]
    tall, wide, deep = value.shape
    rows = np.concatenate((np.zeros((tall, 1), np.uint8), value.reshape(tall, -1)), 1)

    def part(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    head = struct.pack(">IIBBBBB", wide, tall, 8, {1: 0, 3: 2, 4: 6}[deep], 0, 0, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head) + part(b"IDAT", zlib.compress(rows.tobytes(), 6)) + part(b"IEND", b""))


def pixels(name, size=None):
    image = bpy.data.images[name].copy()
    if size:
        image.scale(*size)
    w, h = image.size
    flat = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(flat)
    return flat.reshape(h, w, 4)[::-1]


def develop(c):
    """The film grade, then its view transform, as in the iPhone test."""
    c = np.maximum(c * [1.12, 1.03, 0.88] + [-0.001, 0.001, 0.004], 0) ** np.array([1.01, 1.02, 1.03])
    low = c.min(axis=-1, keepdims=True)
    c = c - np.where(low < 0.08, low - 6.25 * low * low, 0.04)
    peak = c.max(axis=-1, keepdims=True)
    fresh = 1 - 0.0576 / (peak + 0.24 - 0.76)
    d = c * fresh / np.maximum(peak, 1e-6)
    d = d + (fresh - d) * (1 - 1 / (0.15 * (peak - fresh) + 1))
    return np.clip(np.where(peak < 0.76, c, d), 0, 1)


def display(c):
    c = np.clip(c, 0, 1)
    return np.round(np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255)


def sunk(height, cell):
    """What a bump does to light, as the film's shader works it out from a height in meters.

    The first number is the light it loses by turning away. The others are its lean along
    the chart, for the shader to turn to the sun.
    """
    across = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * cell)
    # The first row is the top of the chart.
    along = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) / (2 * cell)
    keep = 1 / np.sqrt(1 + across**2 + along**2)
    return keep, across * keep, along * keep


def strands(n, count, rng):
    """Short tufts of wool, repeating, that all point about to the right. Their light, and where one lies."""
    # Slow waves turn the comb a little. Whole numbers of them fit, so the edges meet.
    waves = [(rng.integers(-6, 7, 2), rng.uniform(0, tau)) for _ in range(6)]
    # The felt under the wool is dark, with a fine speckle.
    light, cover = 0.31 * rng.uniform(0.86, 1.14, (n, n)), np.zeros((n, n))
    for _ in range(count):
        x, y = rng.uniform(0, n, 2)
        turn = 0.26 * sum(np.sin(tau * (k @ (x, y)) / n + at) for k, at in waves) + rng.normal(0, 0.45)
        long, wide = 0.029 * n * rng.uniform(0.6, 1.35), 0.0025 * n * rng.uniform(0.8, 1.2)
        bend = rng.uniform(-0.6, 0.6)
        half = int(long / 2) + 5
        iy, ix = np.mgrid[-half : half + 1, -half : half + 1]
        a = (ix * np.cos(turn) + iy * np.sin(turn)) / long + 0.5
        b = iy * np.cos(turn) - ix * np.sin(turn) - bend * long * (a - 0.5) ** 2
        body = np.clip(wide * np.clip(1.1 * (1 - np.clip(a, 0, 1)), 0, 1) ** 0.7 - abs(b) + 0.5, 0, 1)
        body *= (a > 0) & (a < 1)
        # Each tuft throws a little shade on the ones below it.
        under = np.clip(1.6 * wide - abs(b - 1.5 * wide) + 0.5, 0, 1) * (a > 0.1) * (a < 1)
        at = np.ix_((iy[:, 0] + int(y)) % n, (ix[0] + int(x)) % n)
        light[at] *= 1 - 0.18 * under
        # Dark at the root, with most of the light near the tip.
        up = np.clip(a, 0, 1) ** 1.3
        tone = (0.27 + 0.62 * up) * rng.uniform(0.82, 1.18)
        light[at] += body * (tone - light[at])
        cover[at] = np.maximum(cover[at] * (1 - 0.5 * under), body * up)
    return light, cover


def paint():
    folder = OUT / "Paint"
    earth, relief = pixels(EARTH), pixels(RELIEF)
    soil = pixels(GRAIN)[..., :3]
    sun = SUNWARD
    # How far each grain leans to the low sun, worked out once instead of on the phone.
    r = relief[..., 0] * RISE[RELIEF]
    wide, tall = 6 / r.shape[1], STEP / r.shape[0]
    lean = (np.roll(r, -1, 1) - r) / wide * sun[0] + (np.roll(r, -1, 0) - r) / tall * sun[1]
    lean[:, -1:] = 0
    # The film takes the height of a grain from its brightness.
    r = soil @ GRAY * RISE[GRAIN]
    cell = DETAIL / soil.shape[1]
    fine = ((np.roll(r, -1, 1) - r) * sun[0] + (np.roll(r, -1, 0) - r) * sun[1]) / cell
    lean, fine = (np.round(np.clip(0.5 + 0.5 * v / sun[2], 0, 1) * 255) for v in (lean, fine))
    # Flipped left to right, because Unity's X runs the other way.
    png(folder / "Earth.png", np.dstack((np.round(earth[..., :3] * 255), np.round(relief[..., 1] * 255)))[:, ::-1])
    png(folder / "Lean.png", lean[:, ::-1])
    png(folder / "Soil.png", np.dstack((np.round(soil * 255), fine))[:, ::-1])
    png(folder / "Moss.png", np.round(sprig_picture() * 255))
    bark = pixels(BARK)[..., :3] @ GRAY
    keep, across, along = sunk(bark * 0.05, 2 / len(bark))
    png(folder / "Bark.png", np.round(np.clip(np.dstack((bark * keep, 0.5 + across / 2, 0.5 + along / 2)), 0, 1) * 255))
    # The felt itself is finer than a pixel, so its picture shows the wool that lies on it.
    light, cover = strands(1024, 7000, np.random.default_rng(9))
    png(folder / "Felt.png", np.round(np.clip(np.dstack((light, cover, np.zeros_like(light))), 0, 1) * 255))
    for name in ("front", "wide"):
        image = bpy.data.images.load(str(WORK / f"far-{name}.exr"))
        w, h = image.size
        flat = np.empty(w * h * 4, np.float32)
        image.pixels.foreach_get(flat)
        value = flat.reshape(h, w, 4)[::-1].astype(float)
        cover = np.clip(value[..., 3:], 0, 1)
        tone = display(develop(value[..., :3] / np.maximum(cover, 1e-3)))
        # Carry the nearest color out past each edge, so filtering never picks up black.
        gone = cover[..., 0] < 0.02
        for _ in range(12):
            near = [np.roll(tone, k, a) * ~np.roll(gone, k, a)[..., None] for a in (0, 1) for k in (1, -1)]
            count = sum((~np.roll(gone, k, a)).astype(int) for a in (0, 1) for k in (1, -1))
            fill = gone & (count > 0)
            tone[fill] = (sum(near) / np.maximum(count, 1)[..., None])[fill]
            gone &= ~fill
        # Unity's X runs the other way, but so does the view, so the picture stays as it is.
        png(folder / f"Horizon {name}.png", np.dstack((tone, np.round(cover * 255))))
    print("GAME painted", sorted(p.name for p in folder.glob("*.png")))


def main():
    global ONLY
    steps = {"see": see, "pack": pack, "hazards": hazards, "paint": paint}
    names = sys.argv[sys.argv.index("--") + 1 :]
    # `pack "Cathedral 1"` does one tile, after `bake` did the same.
    ONLY = names.pop() if names[-1] in NAMED else None
    for name in names:
        steps[name]()


if __name__ == "__main__":
    main()
