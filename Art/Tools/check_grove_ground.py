"""Geometry, paint and plant contact checks called by check_grove.py for 2B."""

from collections import namedtuple
from itertools import product

import bpy
import numpy as np
from check_ottie import check, read_values
from grove_forest import BARK, FELT, SCENE
from grove_ground import (
    BLADE,
    DETAIL,
    EARTH,
    FRINGE,
    GRAIN,
    HILLS,
    LEAN,
    MOSS,
    PAINT,
    PILE,
    RELIEF,
    RIDGE,
    RISE,
    STEP,
    SWATCH,
    TILES,
    TINT,
    TRAIL,
    TUFTS,
    VERGE,
    bank_chart,
    tile_name,
    verge_name,
)
from grove_light import SCENE as LIT
from grove_obstacles import GRANITE
from grove_obstacles import SCENE as PLAYED
from grove_run import SCENE as ASSEMBLED

Borders = namedtuple("Borders", "entry exit right left peak")


def upstream(tree, socket):
    """Every node that feeds this socket through live links."""
    found, queue = set(), [socket]
    while queue:
        for link in queue.pop().links:
            node = link.from_node
            check(link.is_valid and not node.mute, f"Dead link from {node.name}")
            if node not in found:
                found.add(node)
                queue.extend(node.inputs)
    return found


def values(image, size, space):
    check(
        image.packed_file
        and not image.is_missing
        and image.size[:] == size
        and image.colorspace_settings.name == space,
        f"{image.name} is not a packed {size} {space} map",
    )
    w, h = size
    rgba = np.empty((h, w, 4), np.float32)
    image.pixels.foreach_get(rgba.ravel())
    return rgba[:, :, :3]


def repeats(field, name, across):
    """The step over each repeating edge must look like any other row."""
    for rows in [field, field.swapaxes(0, 1)] if across else [field]:
        edge = np.mean(abs(rows[0] - rows[-1]))
        mean = np.mean(abs(np.diff(rows, axis=0)))
        check(0 < mean and edge < 2 * mean, f"Paint discontinuity on {name}: {edge}")


def material(name, maps):
    """Follow the shader back from the output and check each picture's scale."""
    mat = bpy.data.materials[name]
    tree = mat.node_tree
    (out,) = tree.nodes["Material Output"].inputs["Surface"].links
    check(out.from_node.node_tree.name == "Depth | Sunlit air", f"Air on {name}")
    (feed,) = out.from_node.inputs[0].links
    surface = feed.from_node
    check(surface.type == "BSDF_PRINCIPLED", f"Surface of {name}")
    color = upstream(tree, surface.inputs["Base Color"])
    normal = upstream(tree, surface.inputs["Normal"])
    glow = upstream(tree, surface.inputs["Emission Color"])
    check(color == glow, f"Emission differs from the paint on {name}")
    check(
        0 < surface.inputs["Emission Strength"].default_value < 0.1 + 1e-6,
        f"{name} glows enough to flatten its own shading",
    )
    check(
        TINT in {n.layer_name for n in color if n.type == "VERTEX_COLOR"},
        f"Missing vertex wash on {name}",
    )
    seen = set()
    for node in color | normal:
        if node.type != "TEX_IMAGE":
            continue
        check(
            node.extension == "REPEAT" and node.interpolation == "Linear",
            f"Sampling of {node.image.name} on {name}",
        )
        scale = (1.0, 1.0)
        if node.inputs["Vector"].is_linked:
            mapping = node.inputs["Vector"].links[0].from_node
            check(
                mapping.type == "MAPPING"
                and not any(mapping.inputs["Rotation"].default_value)
                and mapping.inputs["Vector"].links[0].from_node.uv_map == "Ground UV",
                f"Mapping of {node.image.name} on {name}",
            )
            scale = tuple(mapping.inputs["Scale"].default_value[:2])
        # Whole repeats along each 16 m section keep the joins continuous.
        turns = scale[1] * (1 if name == EARTH else STEP / 4)
        check(abs(turns - round(turns)) < 1e-5, f"{node.image.name} breaks at joins")
        seen.add((node.image.name, tuple(round(v, 4) for v in scale)))
    check(seen == maps, f"Maps on {name}: {seen}")
    if maps:
        bump = surface.inputs["Normal"].links[0].from_node
        check(
            bump.type == "BUMP"
            and bump.inputs["Strength"].default_value == 1
            and bump.inputs["Distance"].default_value == 1,
            f"Relief on {name} is not in meters",
        )
    return mat


def paint():
    """Check the maps themselves, then how the three materials use them."""
    images = {im.name: im for im in bpy.data.images if im.source == "FILE"}
    earth = values(images[EARTH], PAINT, "sRGB")
    relief = values(images[RELIEF], PAINT, "Non-Color")
    for name in (GRAIN, PILE):
        detail = values(images[name], (SWATCH, SWATCH), "Non-Color")
        repeats(detail, name, True)
        # Middle gray on average, so the swatch cannot shift the painted color.
        check(abs(detail.mean() - 0.5) < 0.02, f"{name} changes the overall color")
    value = earth @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    repeats(value, EARTH, False)
    repeats(relief, RELIEF, False)
    w, h = PAINT
    x = (np.arange(w) + 0.5) * 6 / w - 3
    height = (relief[:, :, 0] - 0.5) * RISE[RELIEF]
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
            f"Wear lost at X = {seam}, row {drop.argmin()}: {drop.min()}, {drop.mean()}",
        )
        sunk = height[:, (abs(dx) > 0.16) & (abs(dx) < 0.21)].mean() - (
            height[:, abs(dx) < 0.023].mean()
        )
        check(0.01 < sunk < 0.03, f"Rut depth at X = {seam}: {sunk}")
        print(
            f"X = {seam:+} m, all {h:,} paint rows darker than both shoulders, "
            f"mean drop {255 * drop.mean():.2f}/255, rut {100 * sunk:.1f} cm deep"
        )
    moss, stone = relief[:, :, 1], relief[:, :, 2]
    inner = abs(x) < 2.35
    check(moss[:, inner].max() < 0.01, "Moss reaches the running lanes")
    check(moss[:, abs(x) > 2.99].min() > 0.99, "Bare soil touches the bank")
    print(
        f"Moss stays {abs(x[moss.max(axis=0) > 0.01]).min():.2f} m from the center, "
        f"stones cover {stone[:, inner].mean():.2%} of the lanes"
    )
    return [
        material(
            EARTH,
            {
                (EARTH, (1, 1)),
                (RELIEF, (1, 1)),
                (GRAIN, (6 / DETAIL, STEP / DETAIL)),
                (PILE, (round(6 / TUFTS, 4), round(STEP / TUFTS, 4))),
            },
        ),
        material(
            MOSS,
            {
                (PILE, (round(4 / TUFTS, 4),) * 2),
                (PILE, (round(1 / TUFTS, 4),) * 2),
            },
        ),
        material(FRINGE, set()),
    ]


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
    expected = np.column_stack(bank_chart(x, y, z))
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


def verge(scene, blades):
    """Grass and stones stay low, off the lanes and rooted in their own section."""
    objects = {s: scene.objects[verge_name(s)] for s in TILES}
    group = bpy.data.collections[VERGE]
    check(
        not group.hide_render and set(group.all_objects) == set(objects.values()),
        "Hidden or unexpected object in the verge",
    )
    meshes = {}
    for start, ob in objects.items():
        check(
            ob.data.name == f"{TILES[start]} verge"
            and [slot.material for slot in ob.material_slots] == [blades]
            and ob.visible_get()
            and not ob.hide_render
            and not (ob.parent or ob.modifiers or ob.constraints or ob.animation_data),
            f"Changed verge at {start} m",
        )
        expected = np.eye(4)
        expected[1, 3] = -start
        check(np.array_equal(ob.matrix_world, expected), f"Verge origin at {start} m")
        meshes[TILES[start]] = ob.data
    inner, top, count = np.inf, 0, 0
    for name, mesh in meshes.items():
        xyz = read_values(mesh.vertices, "co", 3)
        tile = next(scene.objects[tile_name(s)] for s in TILES if TILES[s] == name)
        check(np.isfinite(xyz).all() and not mesh.shape_keys, f"{name} verge geometry")
        check(
            abs(xyz[:, 0]).max() < 3.7
            and -STEP - 0.25 < xyz[:, 1].min()
            and xyz[:, 1].max() < 0.25,
            f"{name} verge leaves its section",
        )
        inner = min(inner, abs(xyz[:, 0]).min())
        tris = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
        count = max(count, len(tris))
        for x, y, z in xyz:
            y = np.clip(y, -STEP + 1e-4, -1e-4)
            hit, p, _, _ = tile.ray_cast((x, y, 6), (0, 0, -1))
            check(hit, f"No ground below the {name} verge")
            top = max(top, z - p.z)
    check(inner > LEAN, f"Grass reaches the lanes at {inner:.3f} m")
    check(top < BLADE, f"Grass stands {top:.3f} m tall")
    print(
        f"{len(objects)} verges from {len(meshes)} meshes, nearest blade "
        f"{inner:.3f} m from the center, tallest {top:.3f} m, "
        f"at most {count:,} triangles per section"
    )
    return set(objects.values())


def ground(scene):
    forest = scene.name in (SCENE, LIT, PLAYED, ASSEMBLED)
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
        # The boulder brings one more picture, and check_grove_boulder.py looks after it.
        {im.name for im in bpy.data.images if im.source == "FILE" and not im.library}
        - {GRANITE}
        == {EARTH, RELIEF, GRAIN, PILE} | ({BARK, FELT} if forest else set()),
        "Unexpected or missing local packed map",
    )
    *mats, blades = paint()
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
    if not forest:
        contacts(scene)
    return surfaces | verge(scene, blades)
