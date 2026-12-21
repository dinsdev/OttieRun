"""Geometry, paint and plant contact checks called by check_grove.py for 2B."""

from collections import namedtuple
from itertools import product

import bpy
import numpy as np
from check_ottie import check, read_values
from grove_ground import EARTH, HILLS, MOSS, RIDGE, STEP, TILES, TINT, TRAIL, tile_name

Borders = namedtuple("Borders", "entry exit right left peak")


def paint(name, size):
    """Follow the actual color input and check the packed, repeating image."""
    mat = bpy.data.materials[name]
    tree = mat.node_tree

    def source(node, socket, kind):
        (link,) = node.inputs[socket].links
        src = link.from_node
        check(
            link.is_valid
            and link.from_socket == src.outputs[0]
            and src.type == kind
            and not src.mute,
            f"{name} needs {kind}",
        )
        return src

    depth = source(tree.nodes["Material Output"], "Surface", "GROUP")
    surface = source(depth, 0, "BSDF_PRINCIPLED")
    color = source(surface, "Base Color", "MIX_RGB")
    mode, factor = ("MIX", 0.86) if name == EARTH else ("MULTIPLY", 1)
    check(
        color.blend_type == mode
        and not color.inputs[0].is_linked
        and abs(color.inputs[0].default_value - factor) < 1e-6,
        f"Paint mix on {name}",
    )
    check(source(surface, "Emission Color", "MIX_RGB") == color, "Unpainted emission")
    check(source(color, 1, "VERTEX_COLOR").layer_name == TINT, "Missing vertex wash")
    texture = source(color, 2, "TEX_IMAGE")
    bump = source(surface, "Normal", "BUMP")
    check(source(bump, "Height", "TEX_IMAGE") == texture, "Relief lost the paint")
    image = texture.image
    check(
        image
        and image.name == name
        and image.packed_file
        and not image.is_missing
        and image.size[:] == size
        and image.colorspace_settings.name == "sRGB"
        and texture.extension == "REPEAT"
        and texture.interpolation == "Linear"
        and not texture.inputs["Vector"].is_linked,
        f"{name} texture or UV sampling",
    )
    w, h = size
    rgba = np.empty((h, w, 4), np.float32)
    image.pixels.foreach_get(rgba.ravel())
    value = rgba[:, :, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    for rows in [value, value.T] if name == MOSS else [value]:
        edge = np.mean(abs(rows[0] - rows[-1]))
        mean = np.mean(abs(np.diff(rows, axis=0)))
        check(0 < mean and edge < 2 * mean, f"Paint discontinuity on {name}: {edge}")
    if name == EARTH:
        x = (np.arange(w) + 0.5) * 6 / w - 3
        for seam in (-1, 1):
            dx = x - seam
            core = value[:, abs(dx) < 0.023].mean(axis=1)
            flanks = [
                value[:, (side * dx > 0.13) & (side * dx < 0.21)].mean(axis=1)
                for side in (-1, 1)
            ]
            drop = np.minimum(*flanks) - core
            check(
                drop.min() > 0 and 0.07 < drop.mean() < 0.23,
                f"Wear lost at X = {seam}, row {drop.argmin()}",
            )
            print(
                f"X = {seam:+} m, all {h:,} paint rows darker than both shoulders, "
                f"mean drop {255 * drop.mean():.2f}/255"
            )
    return mat


def profile_equal(a, b, label):
    check(
        a.shape == b.shape
        and np.array_equal(a[..., :2], b[..., :2])
        and np.allclose(a[..., 2:5], b[..., 2:5], atol=2e-6, rtol=0)
        and np.array_equal(a[..., 5:], b[..., 5:]),
        f"Position, normal, paint or UV mismatch at {label}",
    )


def surface(obj, start, limits, mats):
    """Prove complete, non-overlapping coverage in XY before comparing the borders."""
    mesh = obj.data
    name = obj.name
    check(
        obj.visible_get()
        and obj.visible_camera
        and not obj.hide_render
        and not (
            obj.parent
            or obj.modifiers
            or obj.animation_data
            or obj.constraints
            or mesh.animation_data
            or mesh.shape_keys
        ),
        f"Hidden or moving ground: {name}",
    )
    check([slot.material for slot in obj.material_slots] == mats, f"Paint on {name}")
    expected = np.eye(4)
    expected[1, 3] = -start
    check(np.array_equal(obj.matrix_world, expected), f"Section origin: {name}")
    xyz = read_values(mesh.vertices, "co", 3)
    xs, ds = np.unique(xyz[:, 0]), np.unique(-xyz[:, 1])
    rows, cols = len(ds), len(xs)
    check(
        np.isfinite(xyz).all()
        and rows * cols == len(xyz)
        and (xs[0], xs[-1], ds[0], ds[-1]) == limits,
        f"Grid or extents: {name}",
    )
    grid = xyz.reshape(rows, cols, 3)
    check(
        (grid[:, :, 0] == xs).all() and (-grid[:, :, 1] == ds[:, None]).all(),
        f"Gap or crossing: {name}",
    )
    first = np.arange(len(xyz)).reshape(rows, cols)[:-1, :-1].ravel()
    quads = first[:, None] + [0, cols, cols + 1, 1]
    loops = read_values(mesh.loops, "vertex_index", 1, np.int32).ravel()
    check(
        len(quads) == len(mesh.polygons)
        and np.array_equal(loops, quads.ravel())
        and all(
            f.loop_total == 4 and f.use_smooth and f.normal.z > 0 for f in mesh.polygons
        ),
        f"Missing, doubled, inverted or flat-shaded face: {name}",
    )

    soil = (abs(xyz[quads, 0].mean(axis=1)) < 3) & (name != RIDGE)
    slots = read_values(mesh.polygons, "material_index", 1, np.int32).ravel()
    check(np.array_equal(slots, ~soil), f"Bank or earth in wrong place: {name}")
    if limits[0] < 0 < limits[1] and name != RIDGE:
        lanes = xyz[abs(xyz[:, 0]) <= 3]
        check(
            set(range(-3, 4)).issubset(xs) and not lanes[:, 2].any(),
            f"Uneven surface or missing lanes: {name}",
        )
        check(
            obj["Length (m)"] == STEP and obj["Join (local XYZ)"][:] == (0, -STEP, 0),
            f"Join metadata: {name}",
        )
        for group, mask in [
            ("Start", xyz[:, 1] == 0),
            ("End", xyz[:, 1] == -STEP),
            ("Trail", abs(xyz[:, 0]) <= 3),
        ]:
            index = obj.vertex_groups[group].index
            selected = [
                v.index
                for v in mesh.vertices
                for g in v.groups
                if g.group == index and g.weight == 1
            ]
            check(
                np.array_equal(selected, np.flatnonzero(mask)), f"{name} group {group}"
            )

    chart = mesh.uv_layers.active
    check(
        chart and chart.active_render and chart.name == "Ground UV", f"UV layer: {name}"
    )
    uv = read_values(chart.uv, "vector", 2)
    x, y, z = xyz[loops].T
    inside = np.repeat(soil, 4)
    expected = np.column_stack((x / 4, -y / 4))
    expected[inside] = np.column_stack(((x[inside] + 3) / 6, -y[inside] / STEP))
    check(np.allclose(uv, expected, atol=1e-6, rtol=0), f"UV mapping: {name}")
    dye = mesh.color_attributes.active_color
    check(dye and dye.name == TINT and dye.domain == "CORNER", f"Vertex wash: {name}")
    tint = read_values(dye.data, "color_srgb", 4)
    normals = read_values(mesh.corner_normals, "vector", 3)
    # Compare both corners of every border segment, including the two UV
    # islands and their distinct corner colors at each edge of the path.
    profile = np.column_stack((z, normals, tint, uv % 1))
    ends = np.column_stack((x, profile)).reshape(rows - 1, cols - 1, 4, -1)
    sides = np.column_stack((-y + start, profile)).reshape(ends.shape)
    return Borders(
        ends[0, :, [0, 3]],
        ends[-1, :, [1, 2]],
        sides[:, 0][:, [0, 1]],
        sides[:, -1][:, [3, 2]],
        z.max(),
    )


def contacts(scene):
    """All vertices of each stem's bottom face must be below its supporting bank."""
    depths = []
    count = 0
    for obj in scene.objects:
        if obj.type != "MESH" or not (
            {"Bell", "Red"}.intersection(obj.data.materials.keys())
            or "curl" in obj.name.lower()
        ):
            continue
        for face in obj.data.polygons:
            if len(face.vertices) < 10:
                continue
            points = [obj.matrix_world @ obj.data.vertices[i].co for i in face.vertices]
            if max(p.z for p in points) >= 0.6:
                continue
            count += 1
            for x, y, z in points:
                start = STEP * int(-y // STEP)
                tile = scene.objects[tile_name(start)]
                hit, p, _, _ = tile.ray_cast((x, y + start, 6), (0, 0, -1))
                check(hit and p.z >= z, f"Exposed stem base: {obj.name}")
                depths.append(p.z - z)
    check(
        count == 31 and len(depths) == 364,
        "Expected seven red caps, 18 bells and six curls",
    )
    print(f"All {count} stem bases embedded, minimum rim depth {min(depths):.4f} m")


def ground(scene):
    group = bpy.data.collections[TRAIL]
    tiles = {s: scene.objects[tile_name(s)] for s in TILES}
    hills = [scene.objects[f"{HILLS} | {side}"] for side in ("Right", "Left")]
    ridge = scene.objects[RIDGE]
    surfaces = set(tiles.values()) | set(hills) | {ridge}
    check(
        not group.hide_render and set(group.all_objects) == surfaces,
        "Hidden or unexpected ground object",
    )
    check(
        {im.name for im in bpy.data.images if im.source == "FILE" and not im.library}
        == {EARTH, MOSS},
        "Expected exactly two local packed maps",
    )
    mats = [paint(EARTH, (1536, 4096)), paint(MOSS, (1024, 1024))]
    check(list(tiles) == list(range(-16, 192, 16)) and STEP == 16, "Ground coverage")
    pieces = {}
    left, right = [], []
    last = None
    for start, obj in tiles.items():
        check(obj.data.name == TILES[start], f"Unexpected module at {start} m")
        # Linked copies still have their own origin, groups and material slots.
        piece = surface(obj, start, (-10, 10, 0, STEP), mats)
        pieces[obj.data] = piece
        if last is not None:
            profile_equal(last, piece.entry, f"{start} m")
        last = piece.exit
        left.append(piece.left)
        right.append(piece.right)
    check(len(pieces) == 5, "Five reusable ground meshes")
    for a, b in product(pieces, repeat=2):
        profile_equal(pieces[a].exit, pieces[b].entry, f"{a.name} to {b.name}")
    print(
        f"{len(tiles)} sections from -16 to 192 m, {len(tiles) - 1} joins and "
        f"{len(pieces) ** 2} ordered combinations. Flat six-meter trail."
    )
    ends = []
    for ob, bank, limits in zip(hills, [right, left], [(-48, -10), (10, 48)]):
        result = surface(ob, 192, (*limits, -208, 0), mats)
        ends.append(result.exit)
        inner = result.left if limits[1] < 0 else result.right
        profile_equal(np.concatenate(bank), inner, ob.name)
        print(f"{ob.name} matches all bank edges, crest Z = {result.peak:.3f} m")
    # The end of the trail meets the meadow. The material changes there,
    # while the two sides still match the banks' paint and UVs.
    far = surface(ridge, 192, (-48, 48, 0, 32), mats)
    check(far.peak > 5, "Missing distant skyline")
    terminal = np.concatenate([ends[0], last, ends[1]], axis=1)
    profile_equal(terminal[:, :, :5], far.entry[:, :, :5], RIDGE)
    moss = abs(terminal[:, :, 0].mean(axis=0)) > 3
    profile_equal(terminal[:, moss], far.entry[:, moss], RIDGE)
    print(f"Back ridge meets all three surfaces at 192 m, crest Z = {far.peak:.3f} m")
    contacts(scene)
    return surfaces
