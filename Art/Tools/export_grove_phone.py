"""Reduce the finished grove to a light, prelit world for the iPhone test.

Blender --factory-startup -b Art/World/Grove.blend --python-exit-code 1 \
    -P Art/Tools/export_grove_phone.py -- meshes bake pack

`meshes` keeps the outline of every leaf with far fewer triangles. `bake` stores
the film light in each vertex and in one map for the trail. `pack` drops faces
the runner can never see and writes .work/phone/grove. The open file is not saved.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import read_values
from forest_forms import unit
from grove import LENGTH, ROOT
from grove_forest import BARK, BEYOND, CHART, ENTRY, EXIT, FELT, GLADE, HALL, WASH
from grove_ground import (
    EARTH,
    FRINGE,
    GRAIN,
    MOSS,
    PILE,
    RELIEF,
    STEP,
    TILES,
    TINT,
    TRAIL,
    VERGE,
)
from grove_light import BEAMS, CARPET, SUNWARD
from grove_obstacles import HAZARDS
from grove_run import CROSS, MOVES, SCENE

OUT = ROOT / ".work/phone/grove"
WORK = ROOT / ".work/phone/grove-work"
PLANTS = (GLADE, ENTRY, HALL, EXIT, BEYOND)
KINDS = {"plain": 0, "bark": 1, "felt": 2, "bank": 3, "trail": 4, "cloud": 5}
SURFACE = {
    "Forest | Bark": "bark",
    "Forest | Cut wood": "plain",
    "Forest | Cap": "felt",
    MOSS: "bank",
    EARTH: "trail",
    "Cloud | Soft": "cloud",
}
# Small blades that may be thinned with distance. They draw in random order.
SMALL = {"Forest | Moss pile", "Forest | Wool", FRINGE}


def grid(rows, cols, wide):
    """Vertices kept from one leaf, and the triangles between them."""
    keep = [r * wide + c for r in rows for c in cols]
    n, tris = len(cols), []
    for i in range(len(rows) - 1):
        for j in range(n - 1):
            a = i * n + j
            tris += [(a, a + 1, a + n + 1), (a, a + n + 1, a + n)]
    return keep, tris


def kite(*keep):
    return list(keep), [(0, 1, 3), (0, 3, 2)]


def pointed(*keep):
    """A leaf in four triangles: base, two broad pairs and a tip."""
    return list(keep), [(0, 1, 2), (1, 3, 4), (1, 4, 2), (3, 5, 4)]


BLADE = ([0, 1, 4], [(0, 1, 2)])
TIP = ([0, 1, 6], [(0, 1, 2)])
# The moss on arches and obstacles comes close to the camera, so it keeps its shape.
SPRIG = ([0, 1, 2, 3, 4], [(0, 1, 3), (0, 3, 2), (2, 3, 4)])
SPRIGS = "Root arch", "Obstacle"
DART = kite(1, 3, 5, 7)
# Film leaves by (points, faces), then what to keep near, further off and far away.
LEAVES = {
    (18, 10): (
        grid((0, 2, 4, 5), (0, 2), 3),
        pointed(1, 6, 8, 12, 14, 16),
        kite(1, 9, 11, 16),
    ),
    (15, 8): (
        grid((0, 2, 4), (0, 1, 2), 3),
        pointed(1, 3, 5, 9, 11, 13),
        kite(1, 6, 8, 13),
    ),
    (30, 20): (
        grid((0, 2, 3, 5), (0, 2, 4), 5),
        grid((0, 3, 5), (0, 2, 4), 5),
        grid((0, 3, 5), (0, 2, 4), 5),
    ),
    (9, 4): (DART, DART, DART),
    (6, 2): (BLADE, BLADE, BLADE),
    (7, 3): (TIP, TIP, TIP),
}
# Share of small blades to keep, near and far. The rest grow to fill the gaps.
SHARE = {"Forest | Moss pile": (0.55, 0.25), "Forest | Wool": (0.22, 0.1)}
SHARE[FRINGE] = (0.7, 0.3)
# First ring of a cap that belongs to its rolled edge, of 48. The wool thins out over the rings above.
RIM, ABOVE = 36, 13
# Triangles left for the trunks, caps and stems of one plant.
SOLID = {
    "Broadleaf": 3200,
    "Shade tree": 4200,
    "Root arch": 15000,
    "Root": 1500,
    "Red cap": 9000,
    "Blue bells": 2600,
    "Fern": 1400,
    "Clover": 380,
    "Daisy": 500,
    "Bush": 240,
    "Moss": 420,
    "Canopy": 420,
    "Obstacle": 4200,
    "tufts": 2600,
    "Cloud": 1500,
    "Section": 9000,
    "Slope": 9000,
}


def faces_mesh(name, xyz, tris, slots, materials, normal=None, color=None, uv=None):
    data = bpy.data.meshes.new(name)
    data.vertices.add(len(xyz))
    data.vertices.foreach_set("co", xyz.astype(np.float32).ravel())
    data.loops.add(tris.size)
    data.loops.foreach_set("vertex_index", tris.astype(np.int32).ravel())
    data.polygons.add(len(tris))
    data.polygons.foreach_set("loop_start", np.arange(0, tris.size, 3, np.int32))
    for m in materials:
        data.materials.append(m)
    data.polygons.foreach_set("material_index", slots.astype(np.int32))
    data.polygons.foreach_set("use_smooth", np.ones(len(tris), bool))
    if color is not None:
        dye = data.color_attributes.new(name="Dye", type="FLOAT_COLOR", domain="POINT")
        dye.data.foreach_set("color", color.astype(np.float32).ravel())
    if uv is not None:
        layer = data.uv_layers.new(name=CHART)
        layer.uv.foreach_set("vector", uv.astype(np.float32).ravel())
    data.update(calc_edges=True)
    if normal is not None:
        free = data.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
        free.data.foreach_set("vector", normal.astype(np.float32).ravel())
        data.update()
    return data


def dyes(mesh):
    """Linear paint per vertex, with moss cover in alpha."""
    layer = mesh.color_attributes.get(WASH) or mesh.color_attributes.get(TINT)
    if layer is None:
        return np.ones((len(mesh.vertices), 4), np.float32)
    value = read_values(layer.data, "color", 4)
    if layer.domain == "POINT":
        return value
    out = np.zeros((len(mesh.vertices), 4), np.float32)
    out[read_values(mesh.loops, "vertex_index", 1, np.int32).ravel()] = value
    return out


def weld(xyz, normal, color, uv, slots):
    """Corner values to shared vertices. Seams in the chart stay split."""
    corner = np.column_stack(
        (np.round(xyz * 4096), np.round(normal * 40), np.round(uv * 512))
    ).astype(np.int32)
    corner = np.column_stack((corner, np.repeat(slots, 3))).astype(np.int32)
    view = np.ascontiguousarray(corner).view([("", np.int32)] * corner.shape[1])
    _, first, back = np.unique(view.ravel(), return_index=True, return_inverse=True)
    return xyz[first], normal[first], color[first], uv[first], back.reshape(-1, 3)


def inverted(xyz, tris, part, count):
    """Faces of obstacle parts that the player mostly sees from behind.

    A render shades whichever side it sees. The bake only ever shades the front.
    """
    tree = BVHTree.FromPolygons(xyz.tolist(), tris.tolist())
    a, b, c = (xyz[tris[:, i]] for i in range(3))
    way, middle = np.cross(b - a, c - a), (a + b + c) / 3
    votes = np.zeros(count)
    for eye in ((0, 12, 2.89), (2, 6, 2.89), (-2, 6, 2.89)):
        ray = np.array(eye) - middle
        size = np.linalg.norm(way, axis=1)
        side = np.sign((ray * way).sum(axis=1)) * size
        for i, spot in enumerate(middle):
            line = Vector(spot) - Vector(eye)
            hit = tree.ray_cast(Vector(eye), line.normalized(), line.length + 0.01)[2]
            if hit == i:
                votes[part[i]] += side[i]
    return (votes < 0)[part]


def at_rim(xyz, roots, first, size):
    """How much each fibre belongs to the rolled edge of a cap, as 0 to 1. Paint shows the wool above."""
    rings, sides = 48, 240
    (cap,) = np.flatnonzero(size == rings * sides)
    tree = KDTree(rings * sides)
    for i, p in enumerate(xyz[first[cap] : first[cap] + rings * sides]):
        tree.insert(p, i)
    tree.balance()
    near = np.array([tree.find(p)[1] for p in xyz[roots]])
    return np.clip((near // sides - RIM + ABOVE) / ABOVE, 0, 1)


def light(source, budget, far, seed, whole=False):
    """One film mesh as points, normals, dye, chart, triangles, slots and small.

    `whole` is for the game. Its sprigs keep the film's dark stalks, since they stand
    close enough together to hide them.
    """
    mesh = source.data
    names = [m.name for m in mesh.materials]
    rng = np.random.default_rng(seed)
    xyz = read_values(mesh.vertices, "co", 3)
    dye = dyes(mesh)
    loops = read_values(mesh.loops, "vertex_index", 1, np.int32).ravel()
    normals = np.zeros_like(xyz)
    normals[loops] = read_values(mesh.corner_normals, "vector", 3)
    start = read_values(mesh.polygons, "loop_start", 1, np.int32).ravel()
    slot = read_values(mesh.polygons, "material_index", 1, np.int32).ravel()
    low = np.minimum.reduceat(loops, start)
    high = np.maximum.reduceat(loops, start)
    # Parts were added one after another, so a gap in the spans splits them.
    span = np.zeros(len(xyz) + 1, np.int64)
    np.add.at(span, low, 1)
    np.add.at(span, high, -1)
    part = np.r_[0, np.cumsum(np.cumsum(span)[: len(xyz) - 1] == 0)]
    count = part[-1] + 1
    first = np.searchsorted(part, np.arange(count))
    size = np.bincount(part, minlength=count)
    quads = np.bincount(part[low], minlength=count)
    look = np.zeros(count, np.int32)
    look[part[low]] = slot
    blade = np.isin(look, [i for i, n in enumerate(names) if n not in SURFACE])
    out, base, leaves = [], 0, 0
    done = np.zeros(count, bool)
    for shape, versions in LEAVES.items():
        for k, name in enumerate(names):
            pick = np.flatnonzero(
                blade & (look == k) & (size == shape[0]) & (quads == shape[1])
            )
            done[pick] = True
            keep, tris = versions[far]
            full = shape == (6, 2) and not far and name == "Forest | Moss pile"
            full = full and mesh.name.startswith(SPRIGS) and not whole
            if full:
                keep, tris = SPRIG
            if whole and name == "Forest | Wool" and len(pick):
                edge = at_rim(xyz, first[pick], first, size)
                pick = pick[rng.random(len(pick)) < edge**1.5]
            if name in SHARE and len(pick) > 40:
                share = 0.45 if full else SHARE[name][min(far, 1)]
                pick = rng.permutation(pick)[: int(len(pick) * share)]
                grow = min(max(share, 0.01) ** -0.5, 1.6)
            else:
                grow = 1
            if not len(pick) or not keep:
                continue
            ids = first[pick][:, None] + np.array(keep)
            points = xyz[ids]
            foot = xyz[first[pick]][:, None]
            if whole and name == "Forest | Wool" and len(pick):
                # Short on the edge and shorter still where it thins out.
                grow = (0.45 + 0.3 * at_rim(xyz, first[pick], first, size))[:, None, None]
            points = foot + (points - foot) * grow
            paint = dye[ids]
            if whole and shape in ((6, 2), (7, 3)):
                # One half of each leaf turns to the light, so neighbors stay apart.
                paint[:, 1, :3] *= 0.90
                paint[:, 2, :3] *= 1.07
                # Four corners cover less than the film's six or seven, so the leaf is a little broader.
                points[:, 1:3] += 0.25 * (points[:, 1:3] - points[:, 1:3].mean(axis=1, keepdims=True))
            elif shape in ((6, 2), (7, 3)):
                # The dark root of a sprig would show as a black fleck.
                paint[:, :2] = 0.45 * paint[:, :2] + 0.55 * paint[:, 2:4]
                if name == "Forest | Moss pile":
                    # Clear the reduced moss, which can sit above the film surface.
                    points = points + 0.02 * normals[ids]
            faces = np.arange(len(pick))[:, None, None] * len(keep) + np.array(tris)
            out.append(
                (
                    points.reshape(-1, 3),
                    normals[ids].reshape(-1, 3),
                    paint.reshape(-1, 4),
                    np.zeros((ids.size, 2)),
                    faces.reshape(-1, 3),
                    np.full(len(pick) * len(tris), k),
                    np.full(len(pick) * len(tris), name in SMALL),
                    np.repeat(np.arange(len(pick)), len(keep)) + leaves,
                )
            )
            leaves += len(pick)
    tris = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
    owner = read_values(mesh.loop_triangles, "polygon_index", 1, np.int32).ravel()
    rest = ~done[part[tris[:, 0]]]
    tris = tris.copy()
    inside = np.zeros(len(tris), bool)
    if mesh.name.startswith("Obstacle"):
        inside = rest & inverted(xyz, tris, part[tris[:, 0]], count)
    tris[inside] = tris[inside][:, ::-1]
    if inside.any():
        print(f"{source.name}: turned {inside.sum():,} faces the right way out")
    chart = np.zeros((len(loops), 2))
    if CHART in mesh.uv_layers:
        chart = read_values(mesh.uv_layers[CHART].uv, "vector", 2)
    corners = read_values(mesh.loop_triangles, "loops", 3, np.int32).copy()
    corners[inside] = corners[inside][:, ::-1]
    # Each material is reduced alone, so its border and paint stay sharp.
    for k, name in enumerate(names):
        pick = rest & (slot[owner] == k)
        if pick.any():
            share = 1 if name == EARTH else budget / rest.sum()
            shape = xyz, dye, chart[corners[pick]].reshape(-1, 2), tris[pick]
            out.append(lean(*shape, k, share))
    for p in out:
        # The bake turns black where a face winds against its normals.
        a, b, c = (p[0][p[4][:, i]] for i in range(3))
        wrong = (np.cross(b - a, c - a) * p[1][p[4]].sum(axis=1)).sum(axis=1) < 0
        p[4][wrong] = p[4][wrong][:, ::-1]
    merged = []
    for i in range(8):
        merged.append([p[i] for p in out])
    for p in out:
        p[4][:] += base
        base += len(p[0])
    return [np.concatenate(v) for v in merged], names


def lean(xyz, dye, chart, tris, slot, share):
    """Collapse one solid surface to this share of its triangles."""
    used, tris = np.unique(tris, return_inverse=True)
    tris = tris.reshape(-1, 3)
    data = faces_mesh(
        "Solid", xyz[used], tris, np.zeros(len(tris)), [], None, dye[used], chart
    )
    ob = bpy.data.objects.new("Solid", data)
    bpy.context.scene.collection.objects.link(ob)
    if share < 1:
        ob.modifiers.new("Light", "DECIMATE").ratio = share
    graph = bpy.context.evaluated_depsgraph_get()
    fresh = ob.evaluated_get(graph).to_mesh()
    fresh.calc_loop_triangles()
    corners = read_values(fresh.loop_triangles, "loops", 3, np.int32).ravel()
    verts = read_values(fresh.loop_triangles, "vertices", 3, np.int32).ravel()
    *shape, faces = weld(
        read_values(fresh.vertices, "co", 3)[verts],
        read_values(fresh.corner_normals, "vector", 3)[corners],
        read_values(fresh.color_attributes["Dye"].data, "color", 4)[verts],
        read_values(fresh.uv_layers[CHART].uv, "vector", 2)[corners],
        np.zeros(len(corners) // 3, np.int32),
    )
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(data)
    # Welding can fold a sliver flat.
    faces = faces[(faces != np.roll(faces, 1, axis=1)).all(axis=1)]
    leaf = np.full(len(shape[0]), -1)
    return *shape, faces, np.full(len(faces), slot), np.zeros(len(faces), bool), leaf


def section(s):
    """The 16 m piece that holds this distance. Slopes and sky share the last one."""
    return int(np.clip(np.floor(s / STEP), -1, len(TILES) - 2)) + 1


def gather(scene):
    """Every visible copy in the grove, as (object, mesh budget, far, section)."""
    for name in PLANTS:
        for ob in bpy.data.collections[name].objects:
            if ob.type != "MESH":
                continue
            asset = ob.data.name.split(" | ")[0].split(".")[0]
            family = asset if asset in SOLID else ob.name.split()[0]
            # 0 is beside the trail, 1 stands behind and 2 closes the view.
            far = int(abs(ob.location.x) > 8.5)
            if family == "Canopy" or -ob.location.y > LENGTH + 40:
                far = 2
            yield ob, SOLID.get(family, 4000), int(far), section(-ob.location.y)
    for name in (CARPET, VERGE, HAZARDS, TRAIL):
        for ob in bpy.data.collections[name].objects:
            far = -ob.location.y > LENGTH + 16 and name in (CARPET, VERGE)
            long = name == TRAIL and abs(ob.location.y) > 190
            budget = SOLID[{CARPET: "tufts", HAZARDS: "Obstacle"}.get(name, "Section")]
            spot = len(TILES) if long else section(-ob.location.y)
            yield ob, budget, int(far), spot


def meshes(scene):
    WORK.mkdir(parents=True, exist_ok=True)
    made, sections, table = {}, {}, []
    film = 0
    for ob, budget, far, spot in gather(scene):
        ob.data.calc_loop_triangles()
        film += len(ob.data.loop_triangles)
        key = ob.data.name, far
        if key not in made:
            made[key] = light(ob, budget, far, len(made))
            tris = made[key][0][4]
            table.append((key, len(ob.data.loop_triangles), len(tris)))
            print(
                f"{key[0]:34} {('near', 'mid', 'far')[far]:4} "
                f"{table[-1][1]:>8,} to {len(tris):>7,}"
            )
        sections.setdefault(spot, []).append((ob, made[key]))
    looks = sorted({n for _, names in made.values() for n in names})
    total = 0
    for spot, items in sorted(sections.items()):
        parts, base, leaves = [], 0, 0
        for ob, (arrays, names) in items:
            xyz, normal, dye, uv, tris, slots, small, leaf = arrays
            m = np.array(ob.matrix_world)
            turn = m[:3, :3]
            slots = np.array([looks.index(n) for n in names])[slots]
            height = np.maximum(xyz[:, 2], 0) * np.linalg.norm(turn[:, 2])
            parts.append(
                (
                    xyz @ turn.T + m[:3, 3],
                    unit(normal @ np.linalg.inv(turn)),
                    dye,
                    uv,
                    tris + base,
                    slots,
                    small,
                    height,
                    np.where(leaf >= 0, leaf + leaves, -1),
                )
            )
            base += len(xyz)
            leaves += leaf.max() + 1
        arrays = [np.concatenate(v) for v in zip(*parts, strict=True)]
        total += len(arrays[4])
        keys = [
            "xyz",
            "normal",
            "dye",
            "uv",
            "tris",
            "slots",
            "small",
            "height",
            "leaf",
        ]
        named = dict(zip(keys, arrays, strict=True))
        np.savez(WORK / f"section-{spot:02d}.npz", **named)
        print(f"Section {spot}: {len(arrays[0]):,} points, {len(arrays[4]):,} faces")
    (WORK / "looks.json").write_text(json.dumps(looks))
    print(f"PHONE meshes, {film:,} film triangles to {total:,}")


def probe(d):
    """Faces whose middle records light: all solid ones and the largest of each leaf.

    Corners are poor places to look from. Leaves start inside the moss or branch
    they grow on, so a corner there is black.
    """
    xyz, tris = d["xyz"], d["tris"]
    a, b, c = (xyz[tris[:, i]] for i in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    leaf = d["leaf"][tris[:, 0]]
    order = np.lexsort((-area, leaf))
    first = np.r_[True, np.diff(leaf[order]) != 0]
    best = np.zeros(len(tris), bool)
    best[order[first]] = True
    # Broad leaves are read on every face, so light can fall off along them.
    best |= np.bincount(leaf + 1, minlength=leaf.max() + 2)[leaf + 1] >= 4
    return np.flatnonzero((leaf < 0) | best)


def lean_in(d, corners):
    """Corner weights. Leaves are read near the tip, since moss buries their base."""
    leaf = d["leaf"][corners] >= 0
    tip = corners == corners.max(axis=1)[:, None]
    small = np.bincount(d["leaf"] + 1)[d["leaf"][corners] + 1] < 6
    return np.where(leaf & small, np.where(tip, 0.7, 0.15), 1 / 3)[..., None]


def split(d, pick):
    """Add a point in the middle of each picked face, fanned to its corners."""
    tris, slots, n = d["tris"], d["slots"], len(d["xyz"])
    corners = tris[pick]
    middle = np.arange(n, n + len(pick))
    fans = np.stack([corners[:, 0], corners[:, 1], middle], 1)
    rest = [
        np.stack([corners[:, i], corners[:, (i + 1) % 3], middle], 1) for i in (1, 2)
    ]
    tris = tris.copy()
    tris[pick] = fans
    tris = np.concatenate((tris, *rest))
    slots = np.concatenate((slots, slots[pick], slots[pick]))
    w = lean_in(d, corners)
    mean = [np.concatenate((d[k], (d[k][corners] * w).sum(1))) for k in ("xyz", "dye")]
    normal = np.concatenate((d["normal"], unit((d["normal"][corners] * w).sum(axis=1))))
    # Read single blades 3 cm up, clear of whatever they grow on.
    blade = w.max(axis=(1, 2)) > 0.5
    mean[0][n:] += 0.03 * blade[:, None] * normal[n:]
    return mean[0], normal, mean[1], tris, slots


def unbury(d, corners, light):
    """Give a blade that was read inside its moss most of the light on that moss."""
    blade = lean_in(d, corners).max(axis=(1, 2)) > 0.5
    solid = d["leaf"][corners[:, 0]] < 0
    if not blade.any() or not solid.any():
        return light
    middle = d["xyz"][corners].mean(axis=1)
    way = unit(d["normal"][corners].sum(axis=1))
    ground = np.flatnonzero(solid)
    tree = KDTree(len(ground))
    for i in ground:
        tree.insert(middle[i], i)
    tree.balance()
    out, lifted = light.copy(), 0
    for i in np.flatnonzero(blade):
        near = [j for _, j, _ in tree.find_n(middle[i], 8)]
        near = [j for j in near if way[j] @ way[i] > 0.3] or near
        floor = 0.7 * light[near].mean(axis=0)
        lifted += (light[i] < floor).all()
        out[i] = np.maximum(light[i], floor)
    print(f"  lifted {lifted / blade.sum():.1%} of {blade.sum():,} blades")
    return out


def spread(d, pick, seen):
    """Share the light from the middles with each point, then lay its own paint on."""
    xyz, tris, dye = d["xyz"], d["tris"], np.maximum(d["dye"][:, :3], 0.004)
    corners = tris[pick]
    light = seen / (dye[corners] * lean_in(d, corners)).sum(axis=1)
    light = unbury(d, corners, light)
    a, b, c = (xyz[corners[:, i]] for i in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) + 1e-9
    leaf = d["leaf"]
    # A leaf is one group. Solid points gather from every face around them, and
    # points at the same spot share, so seams in the chart do not show.
    group = np.where(leaf >= 0, leaf, 0).astype(np.int64)
    hard = np.flatnonzero(leaf < 0)
    if len(hard):
        spot = np.column_stack(
            (np.round(xyz[hard] * 512), np.round(d["normal"][hard] * 3))
        ).astype(np.int64)
        _, same = np.unique(spot, axis=0, return_inverse=True)
        group[hard] = leaf.max() + 1 + same.ravel()
    total = np.zeros((group.max() + 1, 3))
    weight = np.zeros(group.max() + 1)
    for i in range(3):
        at = group[corners[:, i]]
        weight += np.bincount(at, area, len(weight))
        for k in range(3):
            total[:, k] += np.bincount(at, area * light[:, k], len(weight))
    whole = (total / np.maximum(weight, 1e-9)[:, None])[group]
    near = np.zeros((len(xyz), 3))
    load = np.zeros(len(xyz))
    for i in range(3):
        load += np.bincount(corners[:, i], area, len(xyz))
        for k in range(3):
            near[:, k] += np.bincount(corners[:, i], area * light[:, k], len(xyz))
    own = (leaf >= 0) & (load > 0)
    whole[own] = 0.4 * whole[own] + 0.6 * near[own] / load[own][:, None]
    return whole * dye


def plain(name):
    """The film material without haze, picture detail or bump, for the bake."""
    mat = bpy.data.materials[name].copy()
    mat.name = f"Bake | {name}"
    tree = mat.node_tree
    out = tree.nodes["Material Output"]
    surface = tree.nodes.get("Principled BSDF")
    if surface is None:
        return mat
    link = tree.links.new
    dye = tree.nodes.new("ShaderNodeVertexColor")
    dye.layer_name = "Dye"
    for node in list(tree.nodes):
        if node.type == "VERTEX_COLOR" and node is not dye:
            for wire in list(node.outputs["Color"].links):
                link(dye.outputs["Color"], wire.to_socket)
        if node.type == "GROUP" and node.inputs and node.inputs[0].links:
            link(node.inputs[0].links[0].from_socket, out.inputs[0])
    if name != EARTH:
        for socket in ("Base Color", "Emission Color"):
            link(dye.outputs["Color"], surface.inputs[socket])
    # Blades keep the node that gives both of their sides one upward normal.
    for wire in list(surface.inputs["Normal"].links):
        if wire.from_node.name != "Turf normal":
            tree.links.remove(wire)
    mat.cycles.emission_sampling = "NONE"
    return mat


def stage(scene):
    """Replace the film scenery with the light copies."""
    looks = json.loads((WORK / "looks.json").read_text())
    stuff = [plain(n) for n in looks]
    for ob in scene.objects:
        if ob.type != "LIGHT":
            ob.hide_render = True
    group = bpy.data.collections.new("Phone")
    scene.collection.children.link(group)
    made, starts = {}, {}
    for path in sorted(WORK.glob("section-*.npz")):
        d = np.load(path)
        pick = probe(d)
        starts[path.stem] = len(d["xyz"])
        xyz, normal, dye, tris, slots = split(d, pick)
        chart = np.zeros((tris.size, 2))
        data = faces_mesh(path.stem, xyz, tris, slots, stuff, normal, dye, chart)
        ob = bpy.data.objects.new(path.stem, data)
        group.objects.link(ob)
        layer = data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
        data.color_attributes.active_color = layer
        made[path.stem] = ob
    return group, made, starts


def bake(scene):
    """Keep the film light that falls on the light copies."""
    group, made, starts = stage(scene)
    cycles(scene)
    settings = scene.render.bake
    settings.target = "VERTEX_COLORS"
    settings.use_pass_direct = settings.use_pass_indirect = True
    settings.use_pass_emit = settings.use_pass_diffuse = True
    settings.use_pass_transmission = settings.use_pass_glossy = True
    settings.use_clear = True
    # Light each piece as the runner sees it, from a little way before it.
    settings.view_from = "ACTIVE_CAMERA"
    eye = bpy.data.objects.new("Bake view", bpy.data.cameras.new("Bake view"))
    scene.collection.objects.link(eye)
    scene.camera = eye
    for name, ob in made.items():
        only(ob)
        # Sections start at -16 m. The slopes and skyline are seen from the glade.
        spot = int(name.split("-")[1])
        start = (spot - 1) * STEP if spot < len(TILES) else 0
        eye.location = (0, 9 - start, 2.89)
        bpy.ops.object.bake(type="COMBINED")
        value = read_values(ob.data.color_attributes["Light"].data, "color", 4)[:, :3]
        value = value[starts[name] :]
        np.save(WORK / f"{name.replace('section', 'raw')}.npy", value)
        print(f"PHONE baked {name}, mean {value.mean(axis=0).round(3)}", flush=True)
    trail(scene, group)


def cycles(scene):
    from render_grove import cycles as metal

    metal(scene)
    if ROUGH:
        scene.cycles.device = "CPU"
    scene.cycles.samples = 4 if ROUGH else 160
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.sample_clamp_indirect = 4


def only(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


# `rough` bakes on the processor in a couple of minutes, to test the path to the phone.
ROUGH = "rough" in sys.argv
# The trail map covers 6.4 m by 144 m, from -16 to 128 m.
MAP = (192, 4096)
ACROSS, FROM, ALONG = 6.4, -16, 144


def trail(scene, group):
    """White paper just above the trail records its light, with and without the sun."""
    x, y0, y1 = ACROSS / 2, -FROM, -FROM - ALONG
    data = bpy.data.meshes.new("Paper")
    data.from_pydata(
        [(-x, y0, 0.004), (-x, y1, 0.004), (x, y1, 0.004), (x, y0, 0.004)],
        [],
        [(0, 1, 2, 3)],
    )
    chart = data.uv_layers.new(name="Map")
    # The image runs from the start at the top to the far end at the bottom.
    chart.uv.foreach_set("vector", [0, 1, 0, 0, 1, 0, 1, 1])
    mat = bpy.data.materials.new("Paper")
    surface = mat.node_tree.nodes["Principled BSDF"]
    surface.inputs["Base Color"].default_value = (1, 1, 1, 1)
    surface.inputs["Roughness"].default_value = 1
    surface.inputs["Specular IOR Level"].default_value = 0
    image = bpy.data.images.new("Map", *MAP, float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    picture = mat.node_tree.nodes.new("ShaderNodeTexImage")
    picture.image = image
    mat.node_tree.nodes.active = picture
    data.materials.append(mat)
    paper = bpy.data.objects.new("Paper", data)
    for ray in ("camera", "diffuse", "glossy", "transmission", "shadow"):
        setattr(paper, f"visible_{ray}", False)
    group.objects.link(paper)
    if data.polygons[0].normal.z < 0:
        data.flip_normals()
    settings = scene.render.bake
    settings.target, settings.margin = "IMAGE_TEXTURES", 2
    settings.view_from = "ABOVE_SURFACE"
    settings.use_pass_color = False
    scene.cycles.samples = 16 if ROUGH else 384
    only(paper)

    def record(name, passes):
        bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes)
        flat = np.empty(MAP[0] * MAP[1] * 4, np.float32)
        image.pixels.foreach_get(flat)
        value = flat.reshape(MAP[1], MAP[0], 4)[::-1, :, :3]
        np.save(WORK / f"{name}.npy", value)
        print(f"PHONE baked {name}, mean {value.mean(axis=(0, 1)).round(3)}")

    record("trail-all", {"DIRECT", "INDIRECT"})
    for ob in scene.objects:
        if ob.type == "LIGHT" and ob.data.type != "SUN":
            ob.hide_render = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    record("trail-sun", {"DIRECT"})


VERTEX = np.dtype(
    [
        ("place", "<u2", 3),
        ("sway", "u1"),
        ("kind", "u1"),
        ("light", "<f2", 3),
        ("cover", "<f2"),
        ("chart", "<f4", 2),
        ("normal", "i1", 3),
        ("tone", "u1"),
    ]
)


def seen(xyz, tris):
    """Faces turned toward the chase camera at some point of the approach."""
    a, b, c = (xyz[tris[:, i]] for i in range(3))
    way, middle = np.cross(b - a, c - a), (a + b + c) / 3
    keep = np.zeros(len(tris), bool)
    for x in (-1.6, 0, 1.6):
        for back in (90, 45, 24, 14, 8, 5, 3, 1.5, 0.6, 0):
            eye = np.column_stack(
                (np.full(len(tris), x), middle[:, 1] + back, np.full(len(tris), 2.89))
            )
            keep |= ((eye - middle) * way).sum(axis=1) > 0
    return keep


def picture(name, path, size=None, gray=False):
    image = bpy.data.images[name].copy()
    if size:
        image.scale(*size)
    w, h = image.size
    flat = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(flat)
    value = flat.reshape(h, w, 4)[::-1]
    value = np.clip(value * 255 + 0.5, 0, 255).astype(np.uint8)
    value = value[:, :, :1] if gray else value
    (OUT / path).write_bytes(value.tobytes())
    return [w, h, value.shape[2]]


def soften(value):
    """Blur by about 5 cm in both directions."""
    kernel = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2)
    kernel /= kernel.sum()
    for axis in (0, 1):
        pad = [(4, 4) if i == axis else (0, 0) for i in range(3)]
        wide = np.pad(value, pad, mode="edge")
        parts = [
            k * np.take(wide, range(i, i + value.shape[axis]), axis)
            for i, k in enumerate(kernel)
        ]
        value = np.sum(parts, axis=0)
    return value


def pack(scene):
    OUT.mkdir(parents=True, exist_ok=True)
    looks = json.loads((WORK / "looks.json").read_text())
    kinds = np.array([KINDS[SURFACE.get(n, "plain")] for n in looks])
    leafy = np.array([n not in SURFACE for n in looks])
    rng = np.random.default_rng(1)
    chunks, blob, offset = [], [], 0
    before = after = 0
    for path in sorted(WORK.glob("section-*.npz")):
        d = np.load(path)
        raw = np.load(WORK / f"{path.stem.replace('section', 'raw')}.npy")
        glow = spread(d, probe(d), raw)
        xyz, tris, slots, small = d["xyz"], d["tris"], d["slots"], d["small"]
        before += len(tris)
        kind = np.zeros(len(xyz), np.uint8)
        kind[tris] = kinds[slots][:, None]
        # The trail keeps its paint. Its light comes from the map.
        glow = np.where((kind == KINDS["trail"])[:, None], d["dye"][:, :3], glow)
        sky = kind == KINDS["cloud"]
        if sky.any():
            glow = np.where(sky[:, None], cloud(d["normal"]), glow)
        keep = leafy[slots] | seen(xyz, tris)
        # Nothing under the ground or behind the hills needs drawing.
        keep &= xyz[tris][:, :, 2].max(axis=1) > -0.05
        parts = []
        for group in (~small, small):
            t = tris[keep & group]
            parts.append(rng.permutation(t) if group is small else t)
        used, flat = np.unique(np.concatenate(parts), return_inverse=True)
        faces = flat.reshape(-1, 3)
        after += len(faces)
        low, high = xyz[used].min(axis=0), xyz[used].max(axis=0)
        v = np.zeros(len(used), VERTEX)
        v["place"] = np.round((xyz[used] - low) / (high - low) * 65535)
        loose = np.zeros(len(xyz), bool)
        loose[tris[leafy[slots]]] = True
        v["sway"] = np.where(loose, np.clip(d["height"] * 40, 0, 255), 0)[used]
        v["kind"] = kind[used]
        v["light"] = np.clip(glow[used], 0, 60)
        v["cover"] = d["dye"][used, 3]
        v["chart"] = d["uv"][used]
        v["normal"] = np.round(d["normal"][used] * 127)
        data = v.tobytes(), faces.astype(np.uint32).tobytes()
        chunks.append(
            {
                "low": low.tolist(),
                "high": high.tolist(),
                "vertices": len(v),
                "at": offset,
                "solid": len(parts[0]) * 3,
                "small": len(parts[1]) * 3,
            }
        )
        blob += data
        offset += len(data[0]) + len(data[1])
        print(f"{path.stem}: {len(v):,} points, {len(faces):,} of {len(tris):,} drawn")
    (OUT / "world.bin").write_bytes(b"".join(blob))
    both = np.load(WORK / "trail-all.npy"), np.load(WORK / "trail-sun.npy")
    # Sky light changes slowly. Smooth away its noise and leave the sun's edges alone.
    both = soften(both[0] - both[1]) + both[1], both[1]
    for name, value in zip(("trail-all", "trail-sun"), both, strict=True):
        rgba = np.ones((*value.shape[:2], 4), np.float16)
        rgba[..., :3] = value
        (OUT / f"{name}.bin").write_bytes(rgba.tobytes())
    images = {
        "earth": picture(EARTH, "earth.bin", (1024, 4096)),
        "relief": picture(RELIEF, "relief.bin", (1024, 4096)),
        "soil": picture(GRAIN, "soil.bin", gray=True),
        "moss": picture(PILE, "moss.bin", gray=True),
        "bark": picture(BARK, "bark.bin", gray=True),
        "felt": picture(FELT, "felt.bin", gray=True),
    }
    info = {
        "chunks": chunks,
        "images": images,
        "sun": SUNWARD.tolist(),
        "map": {"size": MAP, "across": ACROSS, "from": FROM, "along": ALONG},
        "moves": [[s, {"Left": 2, "Center": 0, "Right": -2}[k]] for s, k in MOVES],
        "cross": CROSS,
        "length": LENGTH,
        "beams": beams(),
    }
    (OUT / "world.json").write_text(json.dumps(info))
    print(f"PHONE packed {after:,} of {before:,} triangles, {offset / 1e6:.1f} MB")


def cloud(normal):
    """The same three-step ramp as the film clouds."""
    t = (normal @ unit(np.array([0.45, -0.1, 0.88])) + 1) / 2
    at = (0.10, 0.46, 0.82)
    steps = np.array([(0.42, 0.66, 0.98), (0.84, 0.96, 1.08), (1.25, 1.20, 1.10)])
    return np.column_stack([np.interp(t, at, steps[:, i]) for i in range(3)])


def beams():
    """Each sheet of light on a coarse grid, as x, y, z and strength."""
    rows = []
    for ob in bpy.data.collections[BEAMS].objects:
        xyz = read_values(ob.data.vertices, "co", 3).reshape(25, 49, 3)
        fade = read_values(ob.data.color_attributes["Fade"].data, "color", 4)[:, 0]
        both = np.dstack((xyz, fade.reshape(25, 49)))[::3, ::2]
        rows.append(np.round(both, 4).tolist())
    return rows


def main():
    scene = bpy.context.scene
    if not (bpy.app.background and scene.name == SCENE):
        raise ValueError("Open the 2F grove in a fresh background session.")
    steps = {"meshes": meshes, "bake": bake, "pack": pack}
    for name in sys.argv[sys.argv.index("--") + 1 :]:
        if name != "rough":
            steps[name](scene)


if __name__ == "__main__":
    main()
