"""Turn the finished film Luna into light skinned meshes and motion for the game.

Blender --factory-startup -b Art/Characters/Luna.blend \
    --python-exit-code 1 -P Art/Tools/export_luna_game.py [-- near far motion tone]

Writes Game/Assets/Characters/Luna. The open file is never saved. Without words
after the dashes everything is written. A mesh needs the motion file, because
its soft shade is measured over several poses.

Her film rig blends bone matrices and does not preserve volume, unlike Ottie's.
`deform` therefore blends linearly by default. The files are the same for both.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import export_ottie_phone as phone
import luna_bound
import luna_head as head
import luna_run
import luna_tag
import luna_yarn
from build_ottie_film import closed, lattice
from coat_paint import lit, paint, smoothed, worth
from export_ottie_phone import MORPH, gather, join, multiply, occlusion, pack
from luna import ACTOR, ROOT, UNIT
from luna_coat import KEPT, Keepout, named
from luna_moves import FINE
from luna_rig import RIG, SKIN
from luna_tag_partner import stand
from ottie_groom import array, normalize

NAME = "Luna"
OUT = ROOT / "Game/Assets/Characters" / NAME
WORK = ROOT / ".work/p5/luna"
MAGIC = 0x3152544F
INFLUENCES = 8
SKIN8 = np.dtype([("bones", "u1", 8), ("weights", "<u2", 8), ("morphs", "<u4")])
PARTS = ("fur", "bare", "eyes", "hairs")
CLIPS = {
    "Idle": (360, True),
    "Run": (30, True),
    "Crouch": (240, True),
    "Bound": (56, False),
    "Tag": (183, False),
    # Not in Luna.blend. Its recipe lays it on her Run. New clips go last, so every old row stays.
    "Yarn": (luna_yarn.FRAMES, True),
}
FEET = ("Front toes.L", "Front toes.R", "Hind toes.L", "Hind toes.R")
# Standing, gathered and stretched in the run, crouched, patting and at rest after.
SHADE = (
    ("Idle", 0),
    ("Idle", 180),
    ("Run", 9),
    ("Run", 25),
    ("Crouch", 60),
    ("Tag", 23),
    ("Tag", 90),
)
# Triangles left in the parts without rows and columns. Pads count for all four paws.
TRIANGLES = {
    "near": {SKIN: 86000, "Nose": 6000, "Pad main": 620, "Pad": 240},
    "far": {SKIN: 33500, "Nose": 1100, "Pad main": 150, "Pad": 56},
}
# Hairs, their width and the height their tips float in meters, and how far their
# color evens out. Distant ones are fewer and about a pixel wide, and single pale
# or dark ones would read as wire.
PAINT = {"near": 2048, "far": 1024}  # Pixels across the painted coat
HAIRS = {"near": (76000, 0.0010, 0.0011, 0), "far": (12000, 0.0026, 0.0018, 0.75)}
# How her pigment looks as a deep coat, fitted to film pictures of her in the grove.
# CoatLight.cs undoes the gain.
LOOK = (
    ((0.829, 0.014, -0.005), (0.372, 0.869, -0.252), (0.075, 1.006, 0.129)),
    (1 / 0.5, 1 / 0.35, 1 / 0.35),
)
SCLERA, IRIS, SPARK = 0, 1, 2


# Motion


def shape_name(obj, key):
    """One name for all shapes that share a driver. The bake checks that they do."""
    side = obj[-1]
    if obj.startswith(("Upper lid", "Lower lid", "Lid rim", "Tear line")):
        return f"Eyelids.{side}/{key}"
    if obj.startswith("Pad main"):
        return f"{SKIN}/{key}.{side}"
    if obj.startswith("Sclera"):
        return f"{SKIN}/{key}"
    return f"{obj}/{key}"


def keyed(actor):
    """Every driven shape: (object, key) and the name it goes by."""
    return {
        (o.name, k.name): shape_name(o.name, k.name)
        for o in actor.all_objects
        if o.type == "MESH" and o.data.shape_keys
        for k in o.data.shape_keys.key_blocks[1:]
    }


def twin(name):
    """The same thing on the other side of her."""
    swap = {".L": ".R", ".R": ".L"}
    for a, b in swap.items():
        if name.endswith(a) or a + "/" in name:
            return name.replace(a, b)
    return name


def ground():
    """Her root in meters and radians, and the way covered, for each row of a clip."""
    out = {}
    for name, (frames, _) in CLIPS.items():
        t = np.arange(frames + 1)
        root = np.zeros((frames + 1, 4))
        if name in ("Run", "Yarn"):
            root[:, 3] = t * luna_run.STEP / UNIT
        elif name in ("Bound", "Tag"):
            path = (luna_bound if name == "Bound" else luna_tag).travel()
            place = np.array([path.at(i) for i in t * FINE])
            place[:, :2] /= UNIT
            root[:, :3] = place
            step = np.linalg.norm(np.diff(place[:, :2], axis=0), axis=1)
            root[1:, 3] = np.cumsum(step)
        if name == "Tag":
            for i, (x, y, a) in enumerate(place):
                seen = stand(x * UNIT, y * UNIT, a, i, luna_tag.TAP)
                root[i, :2] = seen.translation[:2]
        out[name] = root
    return out


def use(rig, name):
    action = bpy.data.actions[name]
    rig.animation_data.use_nla = False
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]


def bake(rig, bones, keys, names):
    """A row for each frame: rotation and offset per bone, shapes, root, travel."""
    scene, actor = bpy.context.scene, bpy.data.collections[ACTOR]
    holders = {obj for obj, _ in keys}
    # Hair and rigid parts drive nothing and cost most of the time.
    idle = [o for o in actor.all_objects if o != rig and o.name not in holders]
    shown = {o: o.hide_viewport for o in idle}
    for obj in idle:
        obj.hide_viewport = True
    rest = [rig.data.bones[b].matrix_local.inverted() for b in bones]
    roots = ground()
    rows, stretch, apart = [], 0.0, 0.0
    for clip, (frames, loop) in CLIPS.items():
        use(rig, clip)
        part = np.zeros((frames + 1, len(bones) * 8 + len(names) + 4))
        for k in range(frames + 1):
            scene.frame_set(1 + k)
            graph = bpy.context.evaluated_depsgraph_get()
            pose = rig.evaluated_get(graph).pose.bones
            for i, (bone, inverse) in enumerate(zip(bones, rest)):
                move = pose[bone].matrix @ inverse
                stretch = max(stretch, *(abs(s - 1) for s in move.to_scale()))
                q = np.array(move.to_quaternion())[[1, 2, 3, 0]]
                if k and q @ part[k - 1, i * 8 : i * 8 + 4] < 0:
                    q = -q
                part[k, i * 8 : i * 8 + 4] = q
                part[k, i * 8 + 4 : i * 8 + 7] = move.translation
            found = {}
            for obj in holders:
                data = bpy.data.objects[obj].evaluated_get(graph).data
                for block in data.shape_keys.key_blocks[1:]:
                    found.setdefault(keys[obj, block.name], []).append(block.value)
            for name, values in found.items():
                apart = max(apart, max(values) - min(values))
                part[k, len(bones) * 8 + names.index(name)] = values[0]
        if loop:
            seam = np.abs(np.abs(part[-1]) - np.abs(part[0])).max()
            print(f"LUNA {clip} closes within {seam:.2e}")
            assert seam < 1e-4, f"{clip} does not close"
        part[:, -4:] = roots[clip]
        rows.append(part)
    for obj, state in shown.items():
        obj.hide_viewport = state
    print(f"LUNA largest bone scale is off by {stretch:.1e}, shared shapes {apart:.1e}")
    assert stretch < 1e-4 and apart < 1e-6
    rows = np.concatenate(rows).astype("<f4")
    assert np.isfinite(rows).all()
    return rows


def starts():
    first = np.cumsum([0] + [f + 1 for f, _ in CLIPS.values()])
    return dict(zip(CLIPS, first.tolist()))


# Skin


def blend(turn, shift, picks, weight):
    """Rotations as matrices and offsets, blended by weight."""
    x, y, z, w = turn.T
    m = np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    ).transpose(2, 0, 1)
    return (
        np.einsum("ij,ijkl->ikl", weight, m[picks]),
        np.einsum("ij,ijk->ik", weight, shift[picks]),
    )


def deform(v, skin, morph, row, bones, normals=slice(4, 7), linear=True):
    """The game's skinning for any number of influences. Positions and normals.

    `linear` is what her film rig does. Without it this repeats the dual
    quaternions of Ottie's `deform`, with the sign fix against the first bone.
    """
    co = v[:, :3].astype(float).copy()
    n = v[:, normals].astype(float).copy()
    shapes = row[bones * 8 : -4]
    first, count = (part.astype(int) for part in np.divmod(skin["morphs"], 32))
    owner = np.repeat(np.arange(len(v)), count)
    if len(owner):
        index = np.arange(len(owner)) + np.repeat(
            first - np.cumsum(count) + count, count
        )
        used = morph[index.astype(int)]
        amount = shapes[used["target"]][:, None]
        np.add.at(co, owner, used["move"] * amount)
        np.add.at(n, owner, used["turn"] * amount)
    pose = row[: bones * 8].reshape(-1, 8).astype(float)
    turn, shift = pose[:, :4], pose[:, 4:7]
    picks, weight = skin["bones"].astype(int), skin["weights"] / 65535
    if linear:
        m, offset = blend(turn, shift, picks, weight)
        moved = np.einsum("ijk,ik->ij", m, co) + offset
        return moved, normalize(np.einsum("ijk,ik->ij", m, n))
    dual = multiply(np.column_stack([shift, np.zeros(bones)]), turn) * 0.5
    sign = np.where(
        np.einsum("ijk,ik->ij", turn[picks], turn[picks[:, 0]]) < 0, -weight, weight
    )
    real = np.einsum("ij,ijk->ik", sign, turn[picks])
    imaginary = np.einsum("ij,ijk->ik", sign, dual[picks])
    size = np.linalg.norm(real, axis=1, keepdims=True)
    real, imaginary = real / size, imaginary / size
    q, w = real[:, :3], real[:, 3:]
    slide = w * imaginary[:, :3] - imaginary[:, 3:] * q + np.cross(q, imaginary[:, :3])
    moved = co + 2 * np.cross(q, np.cross(q, co) + w * co) + 2 * slide
    return moved, normalize(n + 2 * np.cross(q, np.cross(q, n) + w * n))


class Host:
    """One film part in its neutral shape, with its bones and facial shapes."""

    def __init__(self, obj, bones, keys, names):
        self.obj, data = obj, obj.data
        data.calc_loop_triangles()
        self.offset = np.array(obj.location)
        self.co = array(data.vertices, "co", 3) + self.offset
        self.normal = array(data.vertices, "normal", 3)
        self.tris = array(data.loop_triangles, "vertices", 3, np.int32)
        a, b, c = self.co[self.tris].transpose(1, 0, 2)
        self.face = normalize(np.cross(b - a, c - a))
        self.tree = BVHTree.FromPolygons(
            self.co.tolist(), self.tris.tolist(), all_triangles=True
        )
        groups = [bones.index(g.name) for g in obj.vertex_groups]
        self.weights = np.zeros((len(self.co), len(bones)))
        for v in data.vertices:
            for g in v.groups:
                self.weights[v.index, groups[g.group]] = g.weight
        assert (self.weights.sum(axis=1) > 0.99).all(), f"{obj.name} has loose skin"
        self.shapes = []
        for block in data.shape_keys.key_blocks[1:] if data.shape_keys else ():
            moved = array(block.data, "co", 3) + self.offset
            flat = np.array(block.normals_vertex_get(), np.float32).reshape(-1, 3)
            index = names.index(keys[obj.name, block.name])
            self.shapes.append((index, moved - self.co, flat - self.normal))

    def look(self, points, normals):
        """Corners and shares of the nearest skin that faces the same way."""
        index = np.empty(len(points), int)
        for i, (p, n) in enumerate(zip(points.tolist(), normals)):
            _, _, k, far = self.tree.find_nearest(p)
            if self.face[k] @ n < 0.2:
                # The wrong side of a thin part, or the far wall of a crease.
                near = self.tree.find_nearest_range(p, far + 0.006)
                fits = [h for h in near if self.face[h[2]] @ n > 0.2]
                k = min(fits, key=lambda h: h[3])[2] if fits else k
            index[i] = k
        corner = self.tris[index]
        a, b, c = self.co[corner].transpose(1, 0, 2)
        e, f, off = b - a, c - a, points - a
        face = np.cross(e, f)
        face /= np.maximum(np.sum(face**2, axis=1, keepdims=True), 1e-20)
        u = np.sum(np.cross(off, f) * face, axis=1).clip(0, 1)
        v = np.sum(np.cross(e, off) * face, axis=1).clip(0, 1)
        total = np.maximum(u + v, 1)
        u, v = u / total, v / total
        return corner, np.column_stack([1 - u - v, u, v])

    def read(self, values, corner, share):
        return np.einsum("ij,ijk->ik", share, values[corner])

    def carry(self, corner, share):
        """Skin rows, and for each point its list of facial offsets."""
        weights = self.read(self.weights, corner, share)
        best = np.argsort(-weights, axis=1, kind="stable")[:, :INFLUENCES]
        top = np.take_along_axis(weights, best, axis=1)
        top /= top.sum(axis=1, keepdims=True)
        whole = np.round(top * 65535).astype(int)
        whole[:, 0] += 65535 - whole.sum(axis=1)
        skin = np.zeros(len(corner), SKIN8)
        skin["bones"], skin["weights"] = np.where(whole, best, 0), whole
        lists = []
        for target, move, turn in self.shapes:
            shift = self.read(move, corner, share)
            swing = self.read(turn, corner, share)
            far = np.flatnonzero(np.linalg.norm(shift, axis=1) > 2e-5)
            lists.append((target, far, shift[far], swing[far]))
        return skin, lists


def own(index):
    """Corners and shares for points that are vertices of the film part."""
    return np.repeat(np.asarray(index)[:, None], 3, 1), np.tile(
        [1.0, 0, 0], (len(index), 1)
    )


# Meshes


def picks(total, count):
    """Evenly spread rows, with the first and the last."""
    return np.unique(np.round(np.linspace(0, total - 1, count)).astype(int))


def turns(total, count):
    """Evenly spread columns around a tube."""
    return np.unique(np.round(np.arange(count) * total / count).astype(int))


def triangles(faces):
    return np.array(
        [(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)]
    )


def woven(host, near):
    """Fewer rows and columns of a part that was built as a lattice.

    Picks real vertices, so skin weights, blinks and edges stay exact and the
    lids, their rim and the wet line keep fitting each other. Returns vertices,
    triangles and, for the eyes, a number that tells the pieces apart.
    """
    word = host.obj.name.split(".")[0]
    first, kind = 0, None

    def grid(total, columns, rows, cols, faces):
        nonlocal first
        assert total * columns + first <= len(host.co), word
        index = (np.asarray(rows)[:, None] * columns + np.asarray(cols)).ravel() + first
        first += total * columns
        return index, triangles(faces(len(rows), len(cols)))

    if word == "Ear":
        rows = [26, 30, 11, 11] if near else [26, 30, 5, 5]
        rows = np.r_[picks(rows[0], rows[2]), 26 + picks(rows[1], rows[3])]
        pieces = [grid(56, 140, rows, turns(140, 64 if near else 26), closed)]
    elif word == "Ear rim":
        n = len(host.co) // 28
        cut = (62, 14) if near else (24, 7)
        pieces = [grid(n, 28, picks(n, cut[0]), turns(28, cut[1]), closed)]
    elif word == "Brow":
        cut = (30, 14) if near else (12, 8)
        pieces = [grid(48, 24, picks(48, cut[0]), turns(24, cut[1]), closed)]
    elif word in ("Upper lid", "Lower lid"):
        # A blink stretches the outer side, and long steps there would cut the ball.
        rows = (0, 4, 8, 12, 15, 17, 18, 19, 20) if near else (0, 7, 15, 18, 20)
        rows = (*rows, 21, 22, 24, 26, 28, 30, 33, 36)
        cols = picks(85, 43 if near else 17)
        pieces = [grid(37, 85, rows, cols, head.lid_faces)]
    elif word == "Lid rim":
        cut = (100, 12) if near else (40, 6)
        wheel = turns(200, cut[0])

        def ring(rows, columns):
            both = lattice(rows + 1, columns)
            return [tuple(i % (rows * columns) for i in f) for f in both]

        pieces = [grid(200, 12, wheel, turns(12, cut[1]), ring)]
    elif word == "Tear line":
        cut = (30, 6) if near else (15, 4)
        pieces = [grid(60, 12, picks(60, cut[0]), turns(12, cut[1]), closed)]
    elif word == "Smile":
        cut = (40, 8, 8) if near else (20, 4, 4)
        pieces = [
            grid(79, 12, picks(79, cut[0]), turns(12, cut[1]), closed),
            grid(12, 12, picks(12, cut[2]), turns(12, cut[1]), closed),
        ]
    elif word == "Sclera":
        # Past the first three rings, which line the cup behind the iris, and
        # only as far back as she can ever turn into view.
        rows = 3 + picks(40, 20 if near else 9)
        pieces = [grid(59, 96, rows, turns(96, 48 if near else 24), lattice)]
    elif word == "Iris":

        def disk(rows, columns):
            return closed(rows, columns)[:-1]

        rows = picks(34, 9 if near else 4)
        pieces = [grid(37, 96, rows, turns(96, 48 if near else 24), disk)]
    elif word == "Catchlight":

        def disk(rows, columns):
            return closed(rows, columns)[:-1]

        cut = (6, 20) if near else (4, 10)
        pieces = []
        for _ in range(2):
            pieces.append(grid(26, 40, picks(13, cut[0]), turns(40, cut[1]), disk))
        kind = np.repeat([0, 1], [len(i) for i, _ in pieces])
    index = np.concatenate([i for i, _ in pieces])
    bases = np.cumsum([0] + [len(i) for i, _ in pieces])
    tris = np.concatenate([t + b for (_, t), b in zip(pieces, bases)])
    a, b, c = host.co[index[tris]].transpose(1, 0, 2)
    face = np.cross(b - a, c - a)
    keep = np.linalg.norm(face, axis=1) > 1e-12
    if np.sum(face * host.normal[index[tris]].mean(axis=1)) < 0:
        tris = tris[:, ::-1]
    return index, tris[keep], kind


def careful(host):
    """How much of the skin's detail to keep, 0 to 1, for the collapse."""
    _, y, z = (host.co * UNIT).T
    even = host.co * UNIT * np.where(host.co[:, :1] < 0, [-1, 1, 1], [1, 1, 1])
    # The sockets open and close behind the lids and need the most points.
    eyes = np.linalg.norm(even - head.EYE_CENTER, axis=1) < 50
    face = (z > 330) & (y < -60)
    paws = z < 46
    # Joints bend the most, so they need rows of points across them.
    legs = (z < 215) & (z > 46)
    return np.select([eyes, face, paws, legs], [1.0, 0.78, 0.78, 0.55], 0.3)


def thinned(host, count):
    """Collapse edges of a sculpted part. Returns points, normals and triangles."""
    data = host.obj.data.copy()
    obj = bpy.data.objects.new("Thin", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.shape_key_clear()
    thin = obj.modifiers.new("Thin", "DECIMATE")
    thin.ratio = min(1, count / len(host.tris))
    if host.obj.name == SKIN:
        for group in list(obj.vertex_groups):
            obj.vertex_groups.remove(group)
        group = obj.vertex_groups.new(name="Keep")
        share = careful(host)
        for value in np.unique(share):
            group.add(np.flatnonzero(share == value).tolist(), float(value), "REPLACE")
        thin.vertex_group, thin.vertex_group_factor = "Keep", 0.6
        # The modifier takes most away where the weight is high.
        thin.invert_vertex_group = True
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    mesh.calc_loop_triangles()
    co = array(mesh.vertices, "co", 3) + host.offset
    normal = array(mesh.vertices, "normal", 3)
    tris = array(mesh.loop_triangles, "vertices", 3, np.int32)
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(data)
    return co.astype(float), normalize(normal), tris


# Coat


class Hair:
    """The film hairs of one part: root, middle and tip, color and skin below."""

    def __init__(self, obj, host):
        self.host, data = host, obj.data
        # Hair hangs on its part, so only the world matrix tells where it grows.
        points = array(data.position_data, "vector", 3)
        points = points + np.array(obj.matrix_world.translation)
        first = np.empty(len(data.curves), np.int32)
        data.curves.foreach_get("first_point_index", first)
        size = np.diff(np.r_[first, len(points)])
        middle = np.where(size == 4, 2, 1)
        self.line = points[np.stack([first, first + middle, first + size - 1], 1)]
        layers = data.attributes
        self.up = normalize(array(layers["Coat Normal"].data, "vector", 3))
        self.tint = array(layers["Tint"].data, "color", 4)[:, :3]
        self.corner = array(layers["Anchor vertices"].data, "vector", 3).astype(int)
        self.share = array(layers["Anchor weights"].data, "vector", 3)
        offset = self.line[:, 2] - self.line[:, 0]
        self.length = np.linalg.norm(offset, axis=1)
        self.lift = np.einsum("ij,ij->i", offset, self.up)
        self.lean = offset - self.lift[:, None] * self.up
        self.tree = KDTree(len(first))
        for i, p in enumerate(self.line[:, 0].tolist()):
            self.tree.insert(p, i)
        self.tree.balance()

    def around(self, co, normal, reach=22, keep=14):
        """Color, height and lean of the coat at each vertex of the light mesh."""
        near = np.array(
            [[h[1] for h in self.tree.find_n(p, reach)] for p in co.tolist()]
        )
        facing = np.einsum("ijk,ik->ij", self.up[near], normal) > 0.25
        rank = np.cumsum(facing, axis=1) <= keep
        use = facing & rank
        use[~use.any(axis=1)] = True
        total = use.sum(axis=1)[:, None]
        color = np.einsum("ij,ijk->ik", use, self.tint[near]) / total
        lean = np.einsum("ij,ijk->ik", use, self.lean[near]) / total
        lean -= np.einsum("ij,ij->i", lean, normal)[:, None] * normal
        lift = np.where(use, self.lift[near], np.nan)
        return color, np.nanquantile(lift, 0.7, axis=1).clip(0.0006, 0.02), lean


def wanted(hair):
    """Odds of keeping a hair: more on the face, on locks and on the outline."""
    _, y, z = (hair.line[:, 0] * UNIT).T
    odds = np.sqrt(hair.length / 0.03)
    face = (z > 330) & (y < -60)
    odds *= np.where(face, 1.5, 1.0) * np.where(face & (y < -150), 1.35, 1.0)
    # Cheek, brow and crown locks stand off the head and make its outline.
    out = np.abs(hair.up[:, 0]) > 0.75
    odds *= np.where(face & out, 1.25, 1.0)
    odds *= np.where((hair.up[:, 2] > 0.6) | (y > 150), 1.2, 1.0)
    # The mask of very short paw fur is as fine as the shells.
    return odds * np.where(z < 40, 0.8, 1.0)


def combed(hairs, count, spread, clear_of, even, rng):
    """Real film hairs, thinned out and widened to cover the same coat.

    `clear_of` lifts them off the light mesh, which cuts corners the film skin
    does not. `even` pulls their color toward the coat around them.
    """
    line = np.concatenate([h.line for h in hairs])
    up, tint = (np.concatenate([getattr(h, k) for h in hairs]) for k in ("up", "tint"))
    length = np.concatenate([h.length for h in hairs])
    host = np.repeat(np.arange(len(hairs)), [len(h.line) for h in hairs])
    odds = np.concatenate([wanted(h) for h in hairs])
    width = spread * np.clip(length / 0.03, 0.5, 1.15)
    # Draw more than needed. Some come too close to the eyes, nose or mouth now
    # that they are wider, and those stay out.
    keep = rng.choice(len(line), int(count * 1.25), False, odds / odds.sum())
    keepout = Keepout(named(*KEPT))
    clear = keepout.clear(line[keep] * UNIT, spread * UNIT * 0.55)
    keep = keep[clear][:count]
    assert len(keep) == count, f"Only {len(keep)} hairs are clear of the face"
    rise = clear_of * np.array([0, 0.7, 1])
    points = line[keep] + up[keep][:, None] * rise[None, :, None]
    blank, tone = np.zeros(count), rng.uniform(0.88, 1.12, count)
    columns = [points[:, 0], width[keep], points[:, 1], blank + 1, points[:, 2], tone]
    columns += [up[keep], blank, tint[keep], blank]
    v = np.hstack([c.reshape(count, -1) for c in columns]).astype(np.float32)
    corner = np.concatenate([h.corner for h in hairs])[keep]
    share = np.concatenate([h.share for h in hairs])[keep]
    skin, lists = np.zeros(count, SKIN8), []
    for i, hair in enumerate(hairs):
        mine = np.flatnonzero(host[keep] == i)
        if len(mine):
            if even:
                own_coat = hair.around(line[keep][mine, 0], up[keep][mine])[0]
                v[mine, 16:19] += (own_coat - v[mine, 16:19]) * even
            part, shapes = hair.host.carry(corner[mine], share[mine])
            skin[mine] = part
            lists += [(t, mine[far], a, b) for t, far, a, b in shapes]
    return v, (skin, lists)


# Shade


def ambient(sets, packed, fixed, motion, bones):
    """Soft shade over several poses, so none of it is stuck to one of them.

    The open poses count most, as for Ottie. Skin that a pose folds away is not
    seen there, and the live shadow adds what the current pose hides.
    """
    first, found = starts(), []
    for turn, (clip, frame) in enumerate(SHADE):
        row = motion[first[clip] + frame]
        points, tris, base, skins = [], [], 0, []
        for (v, t), (skin, morph) in list(zip(sets, packed))[:3]:
            co, normal = deform(v, skin, morph, row, bones)
            points.append(co)
            tris.append(t + base)
            base += len(co)
            skins.append((co, normal))
        tree = BVHTree.FromPolygons(
            np.concatenate(points).tolist(), np.concatenate(tris).tolist()
        )
        v = sets[3][0].copy()
        # Light each hair at its middle. Many roots hide under a lock.
        v[:, :3] = (v[:, 4:7] + v[:, 8:11]) / 2
        skins.append(deform(v, *packed[3], row, bones, slice(12, 15)))
        found.append([occlusion(*skins[i], tree, 12, turn) for i in (0, 1, 3)])
    for slot, index in enumerate((0, 1, 3)):
        every = np.sort([f[slot] for f in found], axis=0)
        value = 0.5 * every[-3:].mean(axis=0) + 0.5 * every.mean(axis=0)
        v, tris = sets[index]
        if index < 3:
            value = smoothed(value, tris.astype(int), 3)
            value = np.where(np.isnan(fixed[index]), value, fixed[index])
        v[:, 7] = value
    # A hair whose middle dips under the coat is still lit like its skin.
    skin, hairs = sets[0][0], sets[3][0]
    tree = KDTree(len(skin))
    for i, p in enumerate(skin[:, :3].tolist()):
        tree.insert(p, i)
    tree.balance()
    under = [tree.find(p)[1] for p in hairs[:, :3].tolist()]
    hairs[:, 7] = 0.35 * hairs[:, 7] + 0.65 * skin[under, 7]


# Files


def principled(obj):
    """Color and gloss of a plain film material. Uses `Shade` where it has one."""
    shader = obj.data.materials[0].node_tree.nodes["Principled BSDF"]
    color = np.array(shader.inputs["Base Color"].default_value[:3])
    return color, 1 - shader.inputs["Roughness"].default_value


def painted(obj):
    layer = obj.data.color_attributes.get("Shade")
    return array(layer.data, "color", 4) if layer else None


def eye_uv(host, co):
    """Where a point lies in the painted iris, seen along the resting gaze."""
    sign = np.sign(host.offset[0])
    axis = head.gaze_axis()
    right = normalize(np.cross([0, 0, 1.0], -axis)[None])[0]
    top = np.cross(right, axis)
    top *= np.sign(top[2])
    flat = co * UNIT * [sign, 1, 1] - head.EYE_CENTER
    u, v = flat @ right, flat @ top
    uv = np.column_stack((u, v)) / head.IRIS_RADIUS / 2.12 + 0.5
    if sign < 0:
        uv[:, 0] = 1 - uv[:, 0]
    return uv


def eye(host, near):
    """Sclera, iris or catchlight, with its place in the iris picture."""
    index, tris, kind = woven(host, near)
    co, normal = host.co[index].astype(float), host.normal[index]
    comb = np.zeros((len(co), 3))
    comb[:, :2] = eye_uv(host, co)
    shade = painted(host.obj)
    if host.obj.name.startswith("Iris"):
        color, gloss, part = np.ones(3), 0.5, IRIS
        loops = array(host.obj.data.loops, "vertex_index", 1, np.int32)[:, 0]
        film = np.zeros((len(host.co), 2))
        film[loops] = array(host.obj.data.uv_layers[0].uv, "vector", 2)
        assert np.abs(film[index] - comb[:, :2]).max() < 1e-3, "The iris moved"
    elif host.obj.name.startswith("Sclera"):
        color, gloss, part = shade[index, :3], 0.66, SCLERA
    else:
        color, gloss, part = np.array([1, 0.95, 0.88]) * 1.3, shade[index, 3], SPARK
        # Its place in its own round glow, from the middle at 0.5.
        for spot in (0, 1):
            mine = kind == spot
            comb[mine, :2] -= comb[mine, :2].mean(axis=0)
            comb[mine, :2] *= 0.5 / np.linalg.norm(comb[mine, :2], axis=1).max()
        comb[:, :2] += 0.5
    color = np.broadcast_to(color, (len(co), 3))
    return (pack(co, 0, normal, 1, color, gloss, comb, part), tris), host.carry(
        *own(index)
    )


def export(level, hosts, hairs, motion, bones):
    near, budget = level == "near", TRIANGLES[level]
    made = {k: [] for k in PARTS}
    coats = []
    skins = {k: [] for k in PARTS}
    fixed = {0: [], 1: [], 2: []}
    for name, host in hosts.items():
        word = name.split(".")[0]
        if word in ("Sclera", "Iris", "Catchlight"):
            part, skin = eye(host, near)
            made["eyes"].append(part)
            skins["eyes"].append(skin)
            continue
        count = budget.get(word, budget["Pad"] if word.startswith("Pad") else None)
        if count:
            co, facing, tris = thinned(host, count)
            place = host.look(co, facing)
            normal = normalize(host.read(host.normal, *place))
        else:
            index, tris, _ = woven(host, near)
            co, normal, place = (
                host.co[index].astype(float),
                host.normal[index],
                own(index),
            )
        ao = np.full(len(co), np.nan)
        if name in hairs:
            color, height, lean = hairs[name].around(co, normal)
            # A coat has no gloss. The shader reads its share of the rim light there, all of it.
            kind, values = "fur", (height, normal, 1, color, 1, lean, 0)
            film = hairs[name]
            coats.append((co, normal, tris, None, (film.line, film.up, lit(film.tint, *LOOK)), lit(color, *LOOK)))
            if "lid" in word:
                # Hidden while the eye is open, and few rows, so no baked shade.
                ao[:] = 0.86
        else:
            color, gloss = principled(host.obj)
            shade = painted(host.obj)
            if shade is not None:
                shade = host.read(shade, *place)
                color, gloss = shade[:, :3], gloss * shade[:, 3]
            elif word == "Tear line":
                # Glass for the most part. What shows is the white behind it.
                color = np.array([0.80, 0.62, 0.55])
            color = np.broadcast_to(color, (len(co), 3))
            kind = "bare"
            values = (0, normal, 1, color, gloss, np.zeros((len(co), 3)), 0)
        made[kind].append((pack(co, *values), tris))
        skins[kind].append(host.carry(*place))
        fixed[PARTS.index(kind)].append(ao)

    rng = np.random.default_rng(41)
    v, skin = combed(list(hairs.values()), *HAIRS[level], rng)
    sets = [join(made[k]) for k in PARTS[:3]] + [(v, np.zeros(0, np.uint32))]
    packed = [gather_wide(skins[k]) for k in PARTS[:3]] + [gather_wide([skin])]
    ambient(sets, packed, [np.concatenate(fixed[i]) for i in (0, 1)], motion, bones)
    # The coat's color comes from the painting, so its place there takes the color's room.
    room = worth(sets[0][0][:, 7], sets[0][0][:, 4:7], not near)
    room = np.split(room, np.cumsum([len(c[0]) for c in coats])[:-1])
    coats = [(*c[:3], r, *c[4:]) for c, r in zip(coats, room)]
    sets[3][0][:, 16:19] = lit(sets[3][0][:, 16:19], *LOOK)
    src, tris, uv = paint(coats, PAINT[level], OUT / f"{NAME}-{level}-coat.png")
    fur = sets[0][0][src]
    fur[:, 8:10] = uv
    sets[0] = fur, tris
    packed[0] = packed[0][0][src], packed[0][1]
    counts = [n for (v, t), _ in zip(sets, PARTS) for n in (len(v), t.size)]
    head_row = [MAGIC, INFLUENCES, *counts, *(len(m) for _, m in packed), 0, 0]
    with open(OUT / f"{NAME}-{level}.bytes", "wb") as f:
        np.array(head_row, "<u4").tofile(f)
        for (v, t), (skin, morphs) in zip(sets, packed):
            assert len(skin) == len(v) and np.isfinite(v).all()
            assert not t.size or t.max() < len(v)
            v.astype("<f4").tofile(f)
            t.astype("<u4").tofile(f)
            skin.tofile(f)
            morphs.tofile(f)
        size = f.tell()
    total = sum(t.size // 3 for _, t in sets)
    print(
        f"LUNA {level}: {total:,} triangles, {len(sets[3][0]):,} hairs, {size:,} bytes, "
        + ", ".join(f"{k} {len(v):,}/{t.size // 3:,}" for k, (v, t) in zip(PARTS, sets))
    )


def gather_wide(blocks):
    """`gather` for eight influences, with no run left for a part without shapes."""
    skins, morphs = gather(blocks)
    return skins, morphs if (skins["morphs"] > 0).any() else np.zeros(0, MORPH)


def tone():
    """The film's color transform and the painted iris."""
    phone.OUT = WORK
    phone.film_colors()
    (OUT / f"{NAME}-tone.bytes").write_bytes((WORK / "cube.bin").read_bytes())
    (WORK / "cube.bin").unlink()
    data = bpy.data.images["Luna iris depth"].packed_file.data
    assert data[:4] == b"\x89PNG"
    (OUT / f"{NAME}-iris.png").write_bytes(data)


def describe(rig, bones, names):
    """Names, clips and the numbers the game needs, for Unity's plain JSON reader."""

    def spot(bone):
        return [round(v, 6) for v in rig.data.bones[bone].head_local]

    def parent(bone):
        above = [b.name for b in rig.data.bones[bone].parent_recursive]
        return next((bones.index(b) for b in above if b in bones), -1)

    first, eyes = starts(), head.EYE_CENTER / UNIT
    feet = ["DEF-" + f for f in FEET]
    rest = [rig.data.bones[b].matrix_local for b in bones]
    turns = [m.to_quaternion() for m in rest]
    return {
        "name": NAME,
        "influences": INFLUENCES,
        "linear": 1,
        "velvet": 1,
        "bones": bones,
        "parents": [parent(b) for b in bones],
        "heads": [v for m in rest for v in m.translation],
        "turns": [v for q in turns for v in (q.x, q.y, q.z, q.w)],
        "shapes": names,
        "mirrorBones": [bones.index(twin(b)) for b in bones],
        "mirrorShapes": [names.index(twin(s)) for s in names],
        "clips": [
            {"name": k, "start": first[k], "frames": n, "loop": loop}
            for k, (n, loop) in CLIPS.items()
        ],
        "head": bones.index("DEF-Head"),
        "hips": bones.index("DEF-Pelvis"),
        "feet": [bones.index(f) for f in feet],
        "feetAt": [v for f in feet for v in spot(f)],
        "hipsAt": spot("DEF-Pelvis"),
        "headAt": spot("DEF-Head"),
        "tap": luna_tag.TAP,
        "eyes": [bones.index("DEF-Eye.L"), bones.index("DEF-Eye.R")],
        "eyeAt": [v for s in (1, -1) for v in (eyes * [s, 1, 1]).tolist()],
        "eyeAxis": [
            v for s in (1, -1) for v in (head.gaze_axis() * [s, 1, 1]).tolist()
        ],
        "eyeRadius": head.EYE_RADIUS / UNIT,
        "irisRadius": head.IRIS_RADIUS / UNIT,
        "irisScale": 1 / 2.12,
        "irisDepth": [0.5 / UNIT, 3.3 / UNIT],
        "corneaBase": head.EYE_RADIUS * 1.008 / UNIT,
        "corneaRise": 2.4 / UNIT,
        "corneaAngle": float(np.arcsin(head.IRIS_RADIUS / head.EYE_RADIUS) * 1.18),
        "corneaPower": 1.6,
        "corneaIndex": 1.376,
        "corneaGlass": 0.07,
        "blink": [
            names.index(f"Eyelids.{s}/Close {k}") for s in "LR" for k in range(1, 7)
        ],
    }


def main():
    assert bpy.app.background, "Export from a separate background session."
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    given = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    given = given or ["motion", "tone", "near", "far"]
    rig, actor = bpy.data.objects[RIG], bpy.data.collections[ACTOR]
    bones = [b.name for b in rig.data.bones if b.use_deform]
    keys = keyed(actor)
    names = list(dict.fromkeys(keys.values()))
    assert len(bones) < 256 and all(b.startswith("DEF-") for b in bones)
    if "motion" in given:
        luna_yarn.build(rig)
        rows = bake(rig, bones, keys, names)
        rows.tofile(OUT / f"{NAME}-motion.bytes")
        meta = describe(rig, bones, names)
        (OUT / f"{NAME}.json").write_text(json.dumps(meta, indent=1) + "\n")
        print("LUNA", len(bones), "bones", len(names), "shapes", len(rows), "rows")
    if "tone" in given:
        tone()
    levels = [k for k in ("near", "far") if k in given]
    if not levels:
        return
    motion = np.fromfile(OUT / f"{NAME}-motion.bytes", "<f4")
    motion = motion.reshape(-1, len(bones) * 8 + len(names) + 4)
    hosts = {
        o.name: Host(o, bones, keys, names)
        for o in sorted(actor.all_objects, key=lambda o: o.name)
        if o.type == "MESH" and not o.name.startswith(("Claw", "Cornea"))
    }
    hairs = {
        o.parent.name: Hair(o, hosts[o.parent.name])
        for o in actor.all_objects
        if o.type == "CURVES"
    }
    for level in levels:
        export(level, hosts, hairs, motion, len(bones))


if __name__ == "__main__":
    main()
