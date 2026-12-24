"""Comb the film's own hairs into one painted picture of a character's coat.

Both game exporters use this. The iPhone cannot draw every film hair, so each one is
laid flat on the light mesh here. Color holds what a viewer sees from above, with the
tips over the roots. Opacity holds how high the coat stands at that point, which the fur
shells cut out strand by strand. The picture follows the skin and has smaller sizes, so
the strands neither slide nor sparkle.
"""

import struct
import zlib

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ANGLE = 75  # Degrees a piece of the flattened coat may turn before it is cut
STEPS = 8  # Points along a hair that look for the skin below them.
SIZE = 2048  # Pixels across the painting. A distant model keeps a smaller copy.
BARE = 0.003, 0.007  # Skin this far from any root starts to show, and is all there is, in meters


def corners(mesh):
    """Every triangle corner: its vertex and its place in the flat picture."""
    uv = np.empty((len(mesh.loops), 2), np.float32)
    mesh.uv_layers.active.uv.foreach_get("vector", uv.ravel())
    vertex = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", vertex)
    key = np.column_stack([vertex, np.round(uv * 65536).astype(np.int64)])
    _, first, split = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return vertex, uv, first, split.reshape(-1, 3)


def unwrap(co, tris, worth):
    """Flatten the coat. Returns the source of each new vertex, triangles and places.

    Pieces of skin that are worth less get less room in the picture.
    """
    mesh = bpy.data.meshes.new("Coat")
    mesh.from_pydata(co.tolist(), [], tris.tolist())
    obj = bpy.data.objects.new("Coat", mesh)
    bpy.context.scene.collection.objects.link(obj)
    for other in bpy.context.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    mesh.uv_layers.new(name="Coat")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(ANGLE), island_margin=0.001)
    bpy.ops.object.mode_set(mode="OBJECT")
    vertex, uv, first, split = corners(mesh)
    piece = pieces(len(first), split)[split].ravel()
    count = np.bincount(piece)
    middle = np.column_stack([np.bincount(piece, uv[:, i]) / count for i in (0, 1)])
    scale = np.bincount(piece, worth[vertex]) / count
    uv = middle[piece] + (uv - middle[piece]) * scale[piece, None]
    mesh.uv_layers.active.uv.foreach_set("vector", uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(
        rotate=True, margin_method="FRACTION", margin=0.0018, shape_method="CONCAVE"
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    assert len(mesh.polygons) == len(tris), "The unwrap dropped a triangle"
    vertex, uv, first, split = corners(mesh)
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    a, b, c = uv[first][split].transpose(1, 0, 2)
    print(f"COAT {np.abs(np.cross(b - a, c - a)).sum() / 2:.0%} of the picture is coat")
    return vertex[first], split.astype(np.uint32), uv[first]


def landed(tree, co, tris, uv, normal, points, up):
    """Where each point falls in the picture, and how high it floats above the skin."""
    at = np.full((len(points), 2), np.nan)
    rise = np.zeros(len(points))
    hit = np.full(len(points), -1)
    near = np.zeros((len(points), 3))
    for i, p in enumerate(points.tolist()):
        spot, _, k, _ = tree.find_nearest(p)
        hit[i], near[i] = k, spot
    corner = tris[hit]
    a, b, c = co[corner].transpose(1, 0, 2)
    e, f, off = b - a, c - a, near - a
    face = np.cross(e, f)
    face /= np.maximum(np.sum(face**2, axis=1, keepdims=True), 1e-20)
    u = np.sum(np.cross(off, f) * face, axis=1)
    v = np.sum(np.cross(e, off) * face, axis=1)
    share = np.column_stack([1 - u - v, u, v])
    at = np.einsum("ij,ijk->ik", share, uv[corner])
    facing = np.einsum("ij,ijk->ik", share, normal[corner])
    rise = np.einsum("ij,ij->i", points - near, facing)
    # A lock lies over the scalp. Its underside is not the skin this hair grows from.
    return at, rise, np.einsum("ij,ij->i", facing, up) > 0.1


def comb(parts, src, tris, uv, size, rng):
    """Lay every hair on the picture. Returns color sums, weights and heights."""
    total = np.zeros((size * size, 5))  # Color, height and weight
    first = np.cumsum([0] + [len(p[0]) for p in parts])
    owner = np.searchsorted(first, src[tris[:, 0]], "right") - 1
    for part, (co, normal, _, _, strands, skin) in enumerate(parts):
        lines, up, tint = strands
        mine = tris[owner == part].astype(int)
        used, mine = np.unique(mine, return_inverse=True)
        mine = mine.reshape(-1, 3)
        local = src[used] - first[part]
        tree = BVHTree.FromPolygons(
            co[local].tolist(), mine.tolist(), all_triangles=True
        )
        # Evenly spaced along the line through its few points.
        t = np.linspace(0, lines.shape[1] - 1, STEPS)
        low = np.minimum(t.astype(int), lines.shape[1] - 2)
        path = lines[:, low] + (lines[:, low + 1] - lines[:, low]) * (t - low)[:, None]
        at, rise, ok = landed(
            tree,
            co[local],
            mine,
            uv[used],
            normal[local],
            path.reshape(-1, 3),
            np.repeat(up, STEPS, axis=0),
        )
        at = at.reshape(-1, STEPS, 2) * size
        rise, ok = rise.reshape(-1, STEPS), ok.reshape(-1, STEPS)
        tone = rng.uniform(0.88, 1.12, len(lines))
        for k in range(STEPS - 1):
            a, b = at[:, k], at[:, k + 1]
            gap = np.linalg.norm(b - a, axis=1)
            # A long jump is a seam between two pieces of the picture.
            whole = ok[:, k] & ok[:, k + 1] & (gap < size * 0.03)
            count = int(np.clip(np.quantile(gap[whole], 0.98), 1, 14)) + 1
            for j in range(count):
                s = (j + 0.5) / count
                spot = (a + (b - a) * s)[whole]
                high = (rise[:, k] + (rise[:, k + 1] - rise[:, k]) * s)[whole]
                along = (k + s) / (STEPS - 1)
                x, y = np.floor(spot).astype(int).clip(0, size - 1).T
                # What lies on top covers the rest, and roots sit in the shade of the tips.
                weight = np.exp(np.clip(high, -0.002, 0.012) / 0.0022)
                shade = tone[whole] * (0.70 + 0.42 * along)
                row = np.column_stack(
                    [tint[whole] * shade[:, None], high, np.ones(len(high))]
                )
                index = y * size + x
                for c in range(5):
                    total[:, c] += np.bincount(index, row[:, c] * weight, size * size)
        show_skin(total, co[local], mine, uv[used] * size, skin[local], lines[:, 0], size, rng)
    return total.reshape(size, size, 5)


def show_skin(total, co, tris, at, skin, roots, size, rng):
    """Paint the skin where no hair grows, such as the soles of his feet."""
    tree = KDTree(len(roots))
    for i, p in enumerate(roots.tolist()):
        tree.insert(p, i)
    tree.balance()

    def bald(points):
        far = np.array([tree.find(p)[2] for p in points.tolist()])
        t = np.clip((far - BARE[0]) / (BARE[1] - BARE[0]), 0, 1)
        return t * t * (3 - 2 * t)

    some = tris[(bald(co) > 0)[tris].any(axis=1)]
    if not len(some):
        return
    a, b, c = at[some].transpose(1, 0, 2)
    area = np.abs(np.cross(b - a, c - a)) / 2
    pick = np.repeat(np.arange(len(some)), np.ceil(area * 3).astype(int) + 1)
    u, v = rng.random((2, len(pick)))
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    share = np.column_stack([1 - u - v, u, v])
    spot, place, color = (
        np.einsum("ij,ijk->ik", share, field[some[pick]]) for field in (co, at, skin)
    )
    weight = bald(spot)
    x, y = np.floor(place).astype(int).clip(0, size - 1).T
    row = np.column_stack([color, np.zeros(len(color)), np.ones(len(color))])
    for k in range(5):
        total[:, k] += np.bincount(y * size + x, row[:, k] * weight, size * size)


def spread(total):
    """Fill the gaps between hairs, and the margin around each piece, from wider views."""
    if len(total) == 1:
        return total / np.maximum(total[..., -1:], 1e-9)
    n = len(total) // 2
    # Each step keeps the balance of the finer weights but never lets one hair win.
    small = total / np.maximum(total[..., -1:], 1e-9) * np.minimum(total[..., -1:], 1)
    small = small.reshape(n, 2, n, 2, -1).sum(axis=(1, 3))
    wide = spread(small)
    near = np.arange(len(total))
    # Between the four nearest, so the filling has no squares in it.
    pos = (near + 0.5) / 2 - 0.5
    low = np.floor(pos).astype(int)
    part = pos - low
    a, b = low.clip(0, n - 1), (low + 1).clip(0, n - 1)
    wide = wide[a] * (1 - part)[:, None, None] + wide[b] * part[:, None, None]
    wide = wide[:, a] * (1 - part)[:, None] + wide[:, b] * part[:, None]
    sure = np.minimum(total[..., -1:], 1)
    return total / np.maximum(total[..., -1:], 1e-9) * sure + wide * (1 - sure)


def smoothed(values, tris, passes):
    """Even out the grain of the rays over the mesh."""
    a = np.r_[tris[:, 0], tris[:, 1], tris[:, 2]]
    b = np.r_[tris[:, 1], tris[:, 2], tris[:, 0]]
    count = np.maximum(np.bincount(np.r_[a, b], minlength=len(values)), 1)
    for _ in range(passes):
        total = np.bincount(np.r_[a, b], np.r_[values[b], values[a]], len(values))
        values = (values + total / count) / 2
    return values


def pieces(count, tris):
    """Which connected piece of the mesh each vertex belongs to."""
    label = np.arange(count)
    while True:
        low = label[tris].min(axis=1)
        new = label.copy()
        np.minimum.at(new, tris.ravel(), np.repeat(low, 3))
        new = new[new]
        if (new == label).all():
            return np.unique(label, return_inverse=True)[1]
        label = new


def worth(shade, normal, behind):
    """How much room skin deserves: little where it is folded away or, for the model that
    is mostly seen from behind, on his front."""
    room = np.clip(shade * 1.8, 0.3, 1)
    return room * np.where(normal[:, 1] < -0.4, 0.6, 1) if behind else room


def blur(field, reach):
    """A soft average over a few points, twice along each side."""
    for axis in (0, 1):
        for _ in range(2):
            run = np.cumsum(np.take(field, np.arange(-reach - 1, len(field) + reach), axis, mode="wrap"), axis)
            field = np.diff(
                np.stack([np.take(run, np.arange(len(field)), axis),
                          np.take(run, np.arange(len(field)) + 2 * reach + 1, axis)]),
                axis=0,
            )[0] / (2 * reach + 1)
    return field


def save(path, pixels):
    """An eight bit picture with opacity, packed well. Blender's own writer leaves it a third
    larger."""
    rows = np.round(pixels[::-1] * 255).astype(np.uint8).reshape(len(pixels), -1)
    left = np.pad(rows, ((0, 0), (4, 0)))[:, :-4].astype(int)
    up = np.pad(rows, ((1, 0), (0, 0)))[:-1].astype(int)
    slant = np.pad(up, ((0, 0), (4, 0)))[:, :-4]
    # The five ways a PNG may guess each byte from the ones before it.
    guess = left + up - slant
    far = np.abs(np.stack([guess - left, guess - up, guess - slant]))
    paeth = np.choose(far.argmin(axis=0), [left, up, slant])
    ways = np.stack([left * 0, left, up, (left + up) // 2, paeth])
    ways = (rows - ways).astype(np.uint8)
    best = np.abs(ways.view(np.int8).astype(int)).sum(axis=2).argmin(axis=0)
    lines = np.column_stack([best.astype(np.uint8), ways[best, np.arange(len(rows))]])

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    size = struct.pack(">IIBBBBB", len(rows), len(rows), 8, 6, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", size)
        + chunk(b"IDAT", zlib.compress(lines.tobytes(), 9))
        + chunk(b"IEND", b"")
    )


def lit(color, power, gain):
    """How bright a dense coat of this pigment looks.

    Light passes through many hairs before it comes back. That lifts dark coats and deepens
    their color, and it was measured from the film: each channel is a product of powers.
    """
    return np.exp(np.log(np.maximum(color, 0.004)) @ np.transpose(power)) * gain


def paint(parts, kept, path):
    """Unwrap and paint a coat, and save it `kept` pixels across.

    `parts` lists points, normals, triangles, how much of the picture each point is worth, the
    hairs and the color of the skin at each point. Hairs are lines of a few points, the way out
    of the skin and a color. Returns the source of each new vertex, the new triangles and the
    place of each vertex in the picture.
    """
    base = np.cumsum([0] + [len(p[0]) for p in parts])
    co = np.concatenate([p[0] for p in parts])
    tris = np.concatenate([p[2] + b for p, b in zip(parts, base)]).astype(int)
    src, tris, uv = unwrap(co, tris, np.concatenate([p[3] for p in parts]))
    total = comb(parts, src, tris, uv, SIZE, np.random.default_rng(7))
    done = spread(total)
    high = done[..., 3]
    # How far each strand stands above its neighbors, not above the skin.
    here = np.minimum(total[..., 4], 1)

    def around(field, reach):
        return blur(field * here, reach) / np.maximum(blur(here, reach), 1e-3)

    level = (high - around(high, max(2, SIZE // 200))) * here
    level = 0.5 + level / (2.6 * np.sqrt(around(level**2, SIZE // 60)) + 1e-6)
    level = np.clip(level, 0, 1)
    color = np.clip(done[..., :3] * (0.88 + 0.24 * level[..., None]), 0, 1)
    step = SIZE // kept
    color, level = (
        field.reshape(kept, step, kept, step, -1).mean(axis=(1, 3)) for field in (color, level)
    )
    shown = np.where(color < 0.0031308, color * 12.92, 1.055 * color ** (1 / 2.4) - 0.055)
    # The height needs few steps. Finer ones would drown in the strands and swell the file.
    save(path, np.dstack([shown, np.round(level * 15) / 15]))
    return src, tris, uv
