"""Build the default Ottie: film character face, paws, neck and layered fur.

Run on Ottie-Storybook.blend, the original sculpt. `build` writes a draft to
.work and `publish` replaces Art/Characters/Ottie.blend. The original is never
written. `render` draws the open file, so both versions share cameras and lights.
"""

import hashlib
import sys
from collections import Counter
from itertools import pairwise
from math import pi
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).parent))
from ottie_coat import mix, packed_image, rgb, soft
from ottie_groom import (
    SCATTER_TINT,
    array,
    attach,
    comb,
    grow,
    normalize,
    protection,
    roots,
)

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "Art" / "Characters" / "Ottie-Storybook.blend"
DEFAULT = SOURCE.with_name("Ottie.blend")
DRAFT = ROOT / ".work" / "Ottie.blend"
UNIT = 500  # Drawing units per meter, as in build_ottie.py.
SIDES = ((-1, "R"), (1, "L"))
BALL = np.array([54.0, -94.0, 436.0])
RADII = np.array([36.0, 29.0, 31.0])
IRIS = np.array([50.5, 435.0])
IRIS_R = 20.0


def linear(h):
    c = rgb(h)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# Meshes and materials


def outward(points, faces, center):
    """Wind a consistent surface so its normals face away from the center."""
    volume = 0.0
    p = np.asarray(points) - center
    for size in {len(f) for f in faces}:
        f = np.array([f for f in faces if len(f) == size])
        for i in range(1, size - 1):
            volume += np.einsum(
                "ij,ij->", p[f[:, 0]], np.cross(p[f[:, i]], p[f[:, i + 1]])
            )
    return faces if volume > 0 else [f[::-1] for f in faces]


def mesh(name, points, faces, mat, group, shade=None, uv=None, center=None):
    points = np.asarray(points)
    faces = outward(points, faces, points.mean(axis=0) if center is None else center)
    data = bpy.data.meshes.new(name)
    data.from_pydata((np.asarray(points) / UNIT).tolist(), [], faces)
    data.materials.append(mat)
    data.shade_smooth()
    if shade is not None:
        layer = data.color_attributes.new("Shade", "FLOAT_COLOR", "POINT")
        rgba = np.column_stack((shade, np.ones(len(shade)))).astype(np.float32)
        layer.data.foreach_set("color", rgba.ravel())
    if uv is None:
        uv = np.asarray(points)[:, :2] / 400 + 0.5
    loops = np.empty(len(data.loops), np.int32)
    data.loops.foreach_get("vertex_index", loops)
    data.uv_layers.new(name="UVMap").uv.foreach_set(
        "vector", np.asarray(uv, np.float32)[loops].ravel()
    )
    data.validate()
    obj = bpy.data.objects.new(name, data)
    bpy.data.collections[group].objects.link(obj)
    obj.parent = bpy.data.objects["Turn Ottie"]
    return obj


def lattice(rows, columns, wrap=True):
    """Quads for `rows` rings that each hold `columns` points."""
    faces = []
    for j in range(rows - 1):
        for i in range(columns if wrap else columns - 1):
            k = (i + 1) % columns
            f = (
                j * columns + i,
                j * columns + k,
                (j + 1) * columns + k,
                (j + 1) * columns + i,
            )
            faces.append(f)
    return faces


def closed(rows, columns):
    """A lattice with a small cap over the first and last ring."""
    last = (rows - 1) * columns
    return [
        *lattice(rows, columns),
        tuple(range(columns))[::-1],
        tuple(range(last, last + columns)),
    ]


def fold(rows, columns):
    """A lid: a closed profile swept from corner to corner."""
    faces = lattice(rows, columns, wrap=False)
    back = (rows - 1) * columns
    faces += [(back + i, back + i + 1, i + 1, i) for i in range(columns - 1)]
    faces.append(tuple(j * columns for j in range(rows)))
    faces.append(tuple(j * columns + columns - 1 for j in range(rows))[::-1])
    return faces


def surface(name, tint=None, **values):
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    for key, value in values.items():
        shader.inputs[key.replace("_", " ")].default_value = value
    if tint is None:
        shade = tree.nodes.new("ShaderNodeAttribute")
        shade.attribute_name = "Shade"
        tree.links.new(shade.outputs["Color"], shader.inputs["Base Color"])
    else:
        shader.inputs["Base Color"].default_value = (*linear(tint), 1)
        mat.diffuse_color = (*linear(tint), 1)
    return mat


def pebbled(mat, scale, strength, depth):
    """Fine cells for nose leather and paw pads."""
    tree = mat.node_tree
    space = tree.nodes.new("ShaderNodeTexCoord")
    cells = tree.nodes.new("ShaderNodeTexVoronoi")
    cells.feature = "SMOOTH_F1"
    cells.inputs["Scale"].default_value = scale
    bump = tree.nodes.new("ShaderNodeBump")
    bump.invert = True
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = depth
    shader = tree.nodes.get("Principled BSDF")
    tree.links.new(space.outputs["Object"], cells.inputs["Vector"])
    tree.links.new(cells.outputs["Distance"], bump.inputs["Height"])
    tree.links.new(bump.outputs[0], shader.inputs["Normal"])
    return mat


def clear_material():
    """Refract for the camera. Let lamps through so the iris stays lit."""
    mat = bpy.data.materials.new("Clear | cornea")
    tree = mat.node_tree
    tree.nodes.remove(tree.nodes.get("Principled BSDF"))
    glass = tree.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Roughness"].default_value = 0.015
    glass.inputs["IOR"].default_value = 1.376
    # Weaken the mirror so the bright studio does not grey the pupils.
    bend = tree.nodes.new("ShaderNodeBsdfRefraction")
    bend.inputs["Roughness"].default_value = 0.0
    bend.inputs["IOR"].default_value = 1.376
    calm = tree.nodes.new("ShaderNodeMixShader")
    calm.inputs[0].default_value = 0.78
    tree.links.new(glass.outputs[0], calm.inputs[1])
    tree.links.new(bend.outputs[0], calm.inputs[2])
    clear = tree.nodes.new("ShaderNodeBsdfTransparent")
    ray = tree.nodes.new("ShaderNodeLightPath")
    either = tree.nodes.new("ShaderNodeMath")
    either.operation = "MAXIMUM"
    blend = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(ray.outputs["Is Shadow Ray"], either.inputs[0])
    tree.links.new(ray.outputs["Is Diffuse Ray"], either.inputs[1])
    tree.links.new(either.outputs[0], blend.inputs[0])
    tree.links.new(calm.outputs[0], blend.inputs[1])
    tree.links.new(clear.outputs[0], blend.inputs[2])
    out = tree.nodes.get("Material Output")
    tree.links.new(blend.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    return mat


def tube(name, path, radius, mat, group, n=14):
    path = np.asarray(path, float)
    radius = np.broadcast_to(radius, len(path))
    along = normalize(np.gradient(path, axis=0))
    side = normalize(np.cross(along, [0.03, 0.05, 1.0]))
    up = np.cross(side, along)
    a = np.arange(n) * 2 * pi / n
    ring = (
        np.cos(a)[None, :, None] * side[:, None]
        + np.sin(a)[None, :, None] * (up[:, None])
    )
    points = (path[:, None] + ring * radius[:, None, None]).reshape(-1, 3)
    faces = lattice(len(path), n)
    faces += [tuple(range(n))[::-1], tuple(range(len(points) - n, len(points)))]
    return mesh(name, points, faces, mat, group)


def world_tree(name):
    obj = bpy.data.objects[name]
    graph = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(graph)
    data = ev.to_mesh()
    points = [(obj.matrix_world @ v.co) * UNIT for v in data.vertices]
    tree = BVHTree.FromPolygons(points, [tuple(p.vertices) for p in data.polygons])
    ev.to_mesh_clear()
    return tree


def front(tree, x, z):
    """Depth of the first surface seen from the front."""
    hit = tree.ray_cast(Vector((x, -400, z)), Vector((0, 1, 0)))[0]
    return hit.y if hit else 1e3


# Eyes


def ball_front(x, z):
    k = 1 - ((x - BALL[0]) / RADII[0]) ** 2 - ((z - BALL[2]) / RADII[2]) ** 2
    return BALL[1] - RADII[1] * np.sqrt(np.maximum(k, 0))


def lid_edge(x):
    """Angle of the upper lid, open and lifted toward the nose to stay friendly."""
    return 2 - 4 * x + 46 * (1 - np.abs(x) ** 3)


def iris_paint():
    n = 1024
    x, y = np.meshgrid(*[np.linspace(-1.06, 1.06, n, dtype=np.float32)] * 2)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    rng = np.random.default_rng(41)
    fiber = np.zeros_like(r)
    for f in rng.integers(18, 150, 34):
        drift = rng.uniform(-3.5, 3.5) * r + 0.5 * np.sin(5 * r + rng.uniform(0, 6))
        fiber += np.cos(f * a + drift + rng.uniform(0, 6)) / np.sqrt(f)
    fiber /= fiber.std()
    ragged = 0.018 * np.sin(9 * a) + 0.013 * np.sin(23 * a + 1) + 0.008 * fiber
    hue = mix(rgb("6e2f0c"), rgb("d98a1f"), soft(0.98, 0.62, r + 0.4 * ragged))
    hue = mix(hue, rgb("f5ae35"), 0.5 * soft(0.09, 0.0, abs(r - 0.70 + ragged)))
    hue = hue * (1 + 0.17 * fiber * soft(0.5, 0.66, r))[..., None]
    # Light pools at the bottom of the iris, opposite the brow.
    hue = hue * (0.98 - 0.36 * np.clip(y, -1, 1))[..., None]
    hue = mix(hue, rgb("241009"), soft(0.83, 1.0, r + 0.5 * ragged))
    hue = mix(rgb("080506"), hue, soft(0.585, 0.63, r + 0.25 * ragged))
    # Image rows run upward in the UV map.
    return packed_image("Film iris", np.clip(hue, 0, 1))


def eyes():
    wet = surface("Porcelain | sclera", Roughness=0.34, Subsurface_Weight=0.18, IOR=1.4)
    wet.node_tree.nodes["Principled BSDF"].inputs[
        "Subsurface Scale"
    ].default_value = 0.006
    iris = surface("Amber | film iris", "93552c", Roughness=0.55)
    tex = iris.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = iris_paint()
    iris.node_tree.links.new(
        tex.outputs[0],
        iris.node_tree.nodes["Principled BSDF"].inputs["Base Color"],
    )
    clear = clear_material()
    lid = surface("Walnut | lids", Roughness=0.6, Subsurface_Weight=0.1)
    tear = surface("Tear line", "f1ddd2", Roughness=0.04, Transmission_Weight=0.85)

    n, m = 96, 56
    a = np.arange(n) * 2 * pi / n
    edge = np.stack((IRIS[0] + IRIS_R * np.cos(a), IRIS[1] + IRIS_R * np.sin(a)), 1)
    edge_y = ball_front(*edge.T)
    unit_edge = (np.column_stack((edge[:, 0], edge_y, edge[:, 1])) - BALL) / RADII
    axis = normalize(
        ((np.array([IRIS[0], ball_front(*IRIS), IRIS[1]])) - BALL)[None] / RADII
    )[0]
    start = np.arccos(np.clip(unit_edge @ axis, -1, 1))
    around = normalize(unit_edge - (unit_edge @ axis)[:, None] * axis)

    def disk_ring(k, drop):
        """A ring at a fraction of the iris radius, set back from the white."""
        y = edge_y * k + edge_y.mean() * (1 - k) + drop
        return np.column_stack(
            (
                IRIS[0] + (edge[:, 0] - IRIS[0]) * k,
                y,
                IRIS[1] + (edge[:, 1] - IRIS[1]) * k,
            )
        )

    lids = []
    for s, side in SIDES:
        for name in ("Sclera", "Honey", "Glint 1", "Glint 2", "Eyelid"):
            bpy.data.objects.remove(bpy.data.objects[f"{name}.{side}"])
        flip = np.array([s, 1, 1])
        rows = []
        for t in np.linspace(0, 1, m) ** 1.25:
            theta = start + (pi - 0.01 - start) * t
            rows.append(np.cos(theta)[:, None] * axis + np.sin(theta)[:, None] * around)
        unit = np.array(rows).reshape(-1, 3)
        pts = BALL + unit * RADII
        d = np.hypot(pts[:, 0] - IRIS[0], pts[:, 2] - IRIS[1])
        shade = mix(linear("6a4a3c"), linear("f3e6d9"), soft(IRIS_R - 0.4, 23.2, d))
        corner = np.abs(unit[:, 0])
        shade = mix(shade, linear("d59a87"), 0.62 * soft(0.66, 1.0, corner))
        # Close the white with a cup behind the iris.
        cup = [disk_ring(k, drop) for k, drop in ((0.05, 8), (0.55, 8), (0.97, 4.5))]
        pts = np.concatenate([*cup, pts])
        shade = np.concatenate([np.tile(linear("6a4a3c"), (3 * n, 1)), shade])
        mesh(f"Sclera.{side}", pts * flip, closed(m + 3, n), wet, "Eyes", shade)

        disk = [
            disk_ring(k, 0.6 + 3.8 * (1 - min(k, 1) ** 2))
            for k in np.linspace(0.004, 1.04, 34)
        ]
        disk += [disk_ring(k, 5.6) for k in (1.0, 0.5, 0.02)]
        disk = np.concatenate(disk)
        uv = (
            np.column_stack((disk[:, 0] - IRIS[0], disk[:, 2] - IRIS[1]))
            / IRIS_R
            / 2.12
            + 0.5
        )
        mesh(
            f"Iris.{side}",
            disk * flip,
            closed(37, n),
            iris,
            "Eyes",
            uv=uv,
            center=BALL * flip,
        )

        # One clear shell: thin over the white, bulging over the iris.
        shell = []
        for theta in np.linspace(0.003, pi - 0.003, 90):
            shell.append(np.cos(theta) * axis + np.sin(theta) * around)
        unit = np.array(shell).reshape(-1, 3)
        pts = BALL + unit * RADII * 1.012
        d = np.hypot(pts[:, 0] - IRIS[0], pts[:, 2] - IRIS[1])
        rise = np.where(unit[:, 1] < 0, np.clip(1 - (d / 24) ** 2, 0, 1) ** 2, 0)
        pts += axis * (4.6 * rise)[:, None]
        mesh(f"Cornea.{side}", pts * flip, closed(90, n), clear, "Eyes")

        # One small catchlight keeps him lively in dim or flat light.
        x, z = IRIS[0] - 6.5 * s, IRIS[1] + 8.0
        t = np.linspace(0.01, pi - 0.01, 14)[:, None]
        q = np.stack(
            (
                x + 3.0 * np.sin(t) * np.cos(a),
                ball_front(x, z) - 4.4 + 0.8 * np.sin(t) * np.sin(a),
                z + 3.3 * np.cos(t) * np.ones(n),
            ),
            axis=-1,
        ).reshape(-1, 3)
        spark = bpy.data.materials["Pin light"]
        mesh(f"Catchlight.{side}", q * flip, closed(14, n), spark, "Eyes")

        # The upper lid is a real fold that shades the ball beneath it.
        profile = [
            (1.02, 24),
            (1.022, 4),
            (1.03, 0.6),
            (1.055, -1.2),
            (1.085, 0),
            (1.108, 4),
            (1.12, 13),
            (1.118, 28),
            (1.10, 46),
            (1.04, 66),
            (0.9, 84),
        ]
        cols = np.linspace(-0.985, 0.985, 61)
        phi = lid_edge(cols)
        pts, shade = [], []
        for j, (k, rise) in enumerate(profile):
            f = np.radians(phi + rise)
            rho = np.sqrt(1 - cols**2)
            unit = np.column_stack((cols, -rho * np.cos(f), rho * np.sin(f)))
            pts.append(BALL + unit * RADII * k)
            edge_mix = np.full(len(cols), soft(1, 8, rise) if j > 3 else 0.0)
            shade.append(mix(linear("3a1b13"), linear("9a5435"), edge_mix))
        pts, shade = np.concatenate(pts), np.concatenate(shade)
        obj = mesh(
            f"Upper lid.{side}",
            pts * flip,
            fold(len(profile), len(cols)),
            lid,
            "Eyes",
            shade,
            center=BALL * flip,
        )
        mod = obj.modifiers.new("Smooth fold", "SUBSURF")
        mod.levels = mod.render_levels = 2
        lids.append(obj)

        # The lower lid cups the ball. A thin wet line catches light on its edge.
        low = 2 - 4 * cols - 44.5 * (1 - np.abs(cols) ** 3)
        rho = np.sqrt(1 - cols**2)

        def along(k, degrees, cols=cols, rho=rho):
            f = np.radians(degrees)
            unit = np.column_stack((cols, -rho * np.cos(f), rho * np.sin(f)))
            return BALL + unit * RADII * k

        pts = np.concatenate([along(k, low - rise) for k, rise in profile])
        tone = [
            soft(0, 9, rise) if j > 3 else 0.0 for j, (_, rise) in enumerate(profile)
        ]
        shade = mix(linear("a05c45"), linear("e0a57e"), np.repeat(tone, len(cols)))
        obj = mesh(
            f"Lower lid.{side}",
            pts * flip,
            fold(len(profile), len(cols)),
            lid,
            "Eyes",
            shade,
            center=BALL * flip,
        )
        mod = obj.modifiers.new("Smooth fold", "SUBSURF")
        mod.levels = mod.render_levels = 2
        taper = np.sqrt(np.clip(1 - np.abs(cols) ** 6, 0.02, 1))
        tube(
            f"Tear line.{side}",
            along(1.03, low + 0.9) * flip,
            0.5 * taper,
            tear,
            "Eyes",
        )
    # The approved skin crosses the recessed iris. Sink it behind each ball.
    skin = bpy.data.objects["Head | face and nape"]
    offset = np.array(skin.location)
    moved = 0
    for v in skin.data.vertices:
        x, y, z = (np.array(v.co) + offset) * UNIT
        reach = np.hypot((abs(x) - BALL[0]) / RADII[0], (z - BALL[2]) / RADII[2])
        if y < 0 and reach < 0.92:
            v.co.y += 13 / UNIT
            moved += 1
    print("Socket vertices", moved)
    return lids


# Nose and whiskers


def segment_distance(p, a, b):
    d = b - a
    t = np.clip((p - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * d, axis=1), t


def nose():
    for name in ("Nose", "Nostril.R", "Nostril.L"):
        bpy.data.objects.remove(bpy.data.objects[name])
    n, m = 420, 260
    a = np.arange(n) * 2 * pi / n
    v = np.linspace(0.004, pi - 0.004, m)
    a, v = [q.ravel() for q in np.meshgrid(a, v)]

    def power(q, k):
        return np.sign(q) * np.abs(q) ** k

    x = power(np.sin(v), 0.9) * power(np.sin(a), 0.92)
    y = -power(np.sin(v), 0.9) * power(np.cos(a), 0.92)
    z = np.cos(v)
    # A broad pad, full at the nostrils and pinched toward the lip.
    width = 29.5 * (1 - 0.42 * soft(-0.05, -1, z) - 0.10 * soft(0.3, 1, z))
    p = np.column_stack((x * width, -149.5 + 21 * y, 397.5 + 17 * z))
    p[:, 2] -= 1.6 * np.exp(-((p[:, 0] / 8) ** 2)) * soft(0.2, 1, z)
    face = soft(0.05, -0.5, y)
    flat = np.column_stack((np.abs(p[:, 0]), p[:, 2]))
    t = np.linspace(0, 1, 15)
    line = np.column_stack(
        (10.5 + 11 * t, 391.8 - 1.3 * np.sin(pi * t * 0.8) + 5.2 * t**2.4)
    )
    size = 0.7 + 2.3 * np.sin(pi * (0.16 + 0.80 * t)) ** 0.9
    gap = np.full(len(p), 99.0)
    for i in range(len(t) - 1):
        d, k = segment_distance(flat, line[i], line[i + 1])
        gap = np.minimum(gap, d - (size[i] + (size[i + 1] - size[i]) * k))
    hole = soft(1.3, -1.9, gap) * face
    lip = np.exp(-(((gap - 2.6) / 1.7) ** 2)) * face
    groove = np.exp(-((p[:, 0] / 1.5) ** 2)) * face * soft(396, 386, p[:, 2])
    p[:, 1] += 6 * hole - 0.7 * lip + 2.4 * groove
    shade = mix(linear("4a241a"), linear("6b3627"), 0.8 * soft(0.1, 0.9, z))
    shade = mix(shade, linear("0d0505"), np.maximum(hole, 0.6 * groove))
    mat = surface(
        "Leather | nose",
        Roughness=0.37,
        Subsurface_Weight=0.08,
        Coat_Weight=0.3,
        Coat_Roughness=0.22,
    )
    mat.node_tree.nodes["Principled BSDF"].inputs[
        "Subsurface Scale"
    ].default_value = 0.004
    pebbled(mat, 420, 0.33, 0.0011)
    obj = mesh("Nose", p, closed(m, n), mat, "Face", shade)
    # Alpha marks open leather. The nostrils stay matte and dark inside.
    layer = obj.data.color_attributes["Shade"].data
    rgba = np.column_stack((shade, 1 - hole)).astype(np.float32)
    layer.foreach_set("color", rgba.ravel())
    tree = mat.node_tree
    source = next(q for q in tree.nodes if q.type == "ATTRIBUTE")
    for key, amount in (("Specular IOR Level", 0.5), ("Coat Weight", 0.3)):
        scale = tree.nodes.new("ShaderNodeMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = amount
        tree.links.new(source.outputs["Alpha"], scale.inputs[0])
        tree.links.new(scale.outputs[0], tree.nodes["Principled BSDF"].inputs[key])
    return obj


def whiskers():
    mat = bpy.data.materials.new("Straw | whiskers")
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    tint = tree.nodes.new("ShaderNodeAttribute")
    tint.attribute_name = "Tint"
    tree.links.new(tint.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.34
    rng = np.random.default_rng(23)
    strands, radii, dots = [], [], []
    follicle = bpy.data.materials["Cocoa | brows"]
    for s, side in SIDES:
        muzzle = world_tree(f"Muzzle.{side}")
        for x, z, length, lift in [
            (29, 391, 62, 0.30),
            (37, 387, 74, 0.14),
            (44, 384, 58, 0.08),
            (29, 383, 78, 0.0),
            (37, 379.5, 82, -0.10),
            (44.5, 377.5, 60, -0.16),
            (32, 375.5, 66, -0.26),
            (22, 387, 44, 0.16),
        ]:
            x, z = x + rng.normal(0, 0.35), z + rng.normal(0, 0.3)
            root = np.array([s * x, front(muzzle, s * x, z) + 0.9, z])
            t = np.linspace(0, 1, 11)[:, None]
            length *= rng.uniform(0.74, 0.9)
            out = normalize(np.array([[s, -0.62, lift + rng.normal(0, 0.04)]]))
            bend = np.array([[0.02 * s, 0.46, -0.42 + rng.normal(0, 0.05)]])
            strands.append(root + length * (out * t + bend * t**2))
            radii.append(0.37 * (1 - 0.9 * t[:, 0] ** 1.2))
            dots.append((root, side))
    strands, radii = np.array(strands), np.array(radii)
    tints = np.tile(linear("f3dcb8"), (len(strands), 1))
    group = bpy.data.collections["Groom"]
    host = bpy.data.objects["Nose"]
    attach(
        host,
        group,
        mat,
        strands,
        radii,
        tints,
        np.full((len(strands), 2), 0.5),
        np.tile([0.0, -1.0, 0.0], (len(strands), 1)),
    )
    hair = bpy.data.objects["Fur | Nose"]
    hair.name = hair.data.name = "Whiskers"
    for i, (root, side) in enumerate(dots):
        tube(
            f"Follicle {i % 8 + 1}.{side}",
            root + np.array([[0, 0.5, 0], [0, -0.9, 0], [0, -1.3, 0]]),
            [0.85, 0.8, 0.3],
            follicle,
            "Face",
            10,
        )
    for _, side in SIDES:
        for i in (1, 2, 3):
            bpy.data.objects.remove(bpy.data.objects[f"Freckle {i}.{side}"])


# Paw. Smooth distance fields give toes, webbing and pads without seams.


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def ellipsoid(p, center, r):
    q = (p - center) / r
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / r, axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def capsule(p, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip((p - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)


TOES = [
    # base, knuckle, tip
    ((42, -44, 20), (35, -62, 19.5), (31, -74, 14.2)),
    ((59, -48, 21), (56, -70, 20.5), (54.5, -84, 14.4)),
    ((76, -48, 21), (79, -70, 20.5), (80, -83, 14.4)),
    ((91, -44, 20), (99, -61, 19.5), (103.5, -72, 14.2)),
]


def foot_field(p):
    d = ellipsoid(p, (62, 2, 40), (37, 43, 25))
    d = smin(d, ellipsoid(p, (64, 20, 18), (31, 30, 19)), 10)
    d = smin(d, ellipsoid(p, (66, -22, 19), (40, 44, 19)), 11)
    toes = None
    for base, knuckle, tip in TOES:
        t = smin(
            capsule(p, base, knuckle, 13, 12.6),
            capsule(p, knuckle, tip, 12.5, 11.6),
            3,
        )
        toes = t if toes is None else smin(toes, t, 1.6)
    for left, right in pairwise(TOES):
        mid = (np.array(left[1]) + right[1]) / 2 + [0, 2, -8]
        toes = smin(toes, ellipsoid(p, mid, (12, 15, 5)), 3)
    d = smin(d, toes, 7)
    return -smin(-d, p[..., 2] - 2.8, 3)


def big_pad_field(p):
    d = ellipsoid(p, (67, -36, 4.6), (23, 13, 4.6))
    for x, y in ((46, -45), (67, -52), (88, -45)):
        d = smin(d, ellipsoid(p, (x, y, 4.6), (12.5, 11, 4.6)), 4)
    return d


def crossings(points, faces):
    bm = bmesh.new()
    verts = [bm.verts.new(p / UNIT) for p in points]
    for f in faces:
        bm.faces.new([verts[i] for i in f])
    bm.verts.index_update()
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return any(
        i < j and not set(faces[i]).intersection(faces[j])
        for i, j in tree.overlap(tree)
    )


def extract(field, low, high, step):
    """Nudge the sampling grid until every edge joins exactly two faces."""
    for shift in np.linspace(0, 0.9, 19):
        offset = step * shift * np.array([1, 0.6, 0.8])
        points, faces = sample_field(field, np.array(low) - offset, high, step)
        edges = Counter(tuple(sorted(e)) for f in faces for e in zip(f, f[1:] + f[:1]))
        if set(edges.values()) != {2}:
            continue
        # Mirrored copies split their quads the other way, so test both.
        if not any(crossings(points * [k, 1, 1], faces) for k in (1, -1)):
            return points, faces
    raise RuntimeError("No watertight sampling for this shape")


def sample_field(field, low, high, step):
    """Surface nets, then pull each vertex onto the exact field."""
    axes = [np.arange(a, b, step) for a, b in zip(low, high)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1)
    f = field(grid)
    inside = f < 0
    shape = np.array(f.shape) - 1
    corners = sum(
        inside[i : i + shape[0], j : j + shape[1], k : k + shape[2]].astype(int)
        for i in (0, 1)
        for j in (0, 1)
        for k in (0, 1)
    )
    active = (corners > 0) & (corners < 8)
    index = np.full(active.shape, -1)
    index[active] = np.arange(active.sum())
    pts = np.argwhere(active) * step + np.array(low) + step / 2
    faces = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        lo = [slice(None)] * 3
        hi = [slice(None)] * 3
        lo[ax], hi[ax] = slice(None, -1), slice(1, None)
        a, b = inside[tuple(lo)], inside[tuple(hi)]
        for c in np.argwhere(a != b):
            quad = []
            for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                q = c.copy()
                q[u] += du
                q[v] += dv
                quad.append(int(index[tuple(q)]))
            faces.append(tuple(quad if a[tuple(c)] else quad[::-1]))
    for _ in range(8):
        value = field(pts)
        grad = (
            np.stack(
                [field(pts + e) - field(pts - e) for e in np.eye(3) * 0.05], axis=-1
            )
            / 0.1
        )
        pts -= np.clip(value, -1, 1)[:, None] * normalize(grad)
    return pts, faces


DIGITS = [
    # Three fingers and a thumb, hanging with the palm toward the thigh.
    ((136, -38, 174), (138, -42, 165), (134.5, -43.5, 159)),
    ((138, -26, 173), (140.5, -26.5, 162), (136.5, -27, 155)),
    ((136, -14, 174), (138, -10.5, 165), (134.5, -9.5, 159)),
    ((130, -38, 188), (124.5, -46, 182), (121, -48.5, 176)),
]


def hand_field(p):
    d = capsule(p, (128, -14, 214), (135, -24, 188), 20.5, 17.5)
    d = smin(d, ellipsoid(p, (135, -26, 182), (17, 21.5, 18)), 9)
    digits = None
    for i, (base, knuckle, tip) in enumerate(DIGITS):
        slim = 0.8 if i == 3 else 0
        t = smin(
            capsule(p, base, knuckle, 10.5 - slim, 10.2 - slim),
            capsule(p, knuckle, tip, 10.2 - slim, 9.6 - slim),
            3,
        )
        digits = t if digits is None else smin(digits, t, 1.8)
    return smin(d, digits, 6)


def vertex_uv(data):
    uv = np.zeros((len(data.vertices), 2), np.float32)
    loops = array(data.loops, "vertex_index", 1, np.int32)[:, 0]
    uv[loops] = array(data.uv_layers.active.uv, "vector", 2)
    return uv


def on_arm(uv):
    return (uv[:, 0] > 0.47) & (uv[:, 1] > 0.285) & (uv[:, 1] < 0.52)


def tuck_limbs():
    """Hide the approved feet and mittens inside the new paws."""
    body = bpy.data.objects["Ottie | continuous coat"]
    offset = np.array(body.location)
    arm = on_arm(vertex_uv(body.data))
    for v, is_arm in zip(body.data.vertices, arm):
        p = (np.array(v.co) + offset) * UNIT
        flip = np.array([1 if p[0] > 0 else -1, 1, 1])
        x, y, z = p * flip
        if is_arm and z < 200:
            k = 1 - 0.5 * float(soft(202, 184, z))
            q = np.array([134 + (x - 134) * k, -25 + (y + 25) * k, max(z, 172)])
        elif not is_arm and x > 4 and y < 80 and z < 50:
            k = 1 - 0.42 * float(soft(50, 34, z))
            q = np.array([62 + (x - 62) * k, y * k, 9 + z * 0.82])
        else:
            continue
        v.co = q * flip / UNIT - offset


def paws():
    tuck_limbs()
    skin = surface("Mocha | film paw", "56301f", Roughness=0.62, Subsurface_Weight=0.06)
    pad = pebbled(
        surface(
            "Leather | pads",
            "5b332b",
            Roughness=0.5,
            Subsurface_Weight=0.12,
            Coat_Weight=0.08,
        ),
        330,
        0.4,
        0.0012,
    )
    horn = surface(
        "Horn | claws", "3a2620", Roughness=0.3, Coat_Weight=0.25, Coat_Roughness=0.2
    )
    group = "Coat and paws"
    shapes = {
        "Film foot": (
            *extract(foot_field, (10, -118, -4), (130, 62, 74), 1.3),
            skin,
        ),
        "Ball pad": (
            *extract(big_pad_field, (24, -72, -3), (110, -16, 14), 0.9),
            pad,
        ),
        "Film hand": (
            *extract(hand_field, (100, -64, 130), (164, 14, 240), 1.2),
            skin,
        ),
    }

    def blob(name, center, radii, step=0.8):
        center, radii = np.array(center, float), np.array(radii, float)
        margin = radii + 3
        shapes[name] = (
            *extract(
                lambda p: ellipsoid(p, center, radii),
                center - margin,
                center + margin,
                step,
            ),
            pad,
        )

    claws = {}
    t = np.linspace(0, 1, 9)
    for i, (_, _, (x, y, _)) in enumerate(TOES):
        blob(f"Toe pad {i + 1}", (x, y + 5.5, 3.6), (7.4, 8.4, 3.5))
        lean = (x - 67) / 260
        path = np.column_stack(
            (x + lean * 14 * t, y - 8.5 - 8 * t, 18 + 0.8 * t - 5.5 * t**2)
        )
        claws[f"Claw {i + 1}"] = (path, 2.35)
    blob("Palm pad", (119.8, -27, 181), (4, 11, 9))
    for i, (_, knuckle, tip) in enumerate(DIGITS):
        name = "Thumb" if i == 3 else f"Finger {i + 1}"
        aim = np.array(tip, float) - knuckle
        aim /= np.linalg.norm(aim)
        blob(f"{name} pad", np.array(tip) + [-7.4, 0, 0.5], (3, 5.4, 5.6), 0.6)
        # Nails leave the back of each fingertip and curl toward the palm.
        start = np.array(tip) + aim * 6.8 + [3.4, 0, 0]
        path = start + aim * (5.0 * t)[:, None] - np.outer(2.6 * t**2, [1, 0, 0])
        claws[f"{name} claw"] = (path, 1.6)
    # Rest the pads exactly on the floor.
    for name, (points, _, _) in shapes.items():
        if name.startswith(("Ball", "Toe")):
            points[:, 2] -= points[:, 2].min()
    feet, hands = [], []
    for s, side in SIDES:
        flip = np.array([s, 1, 1])
        for i in (1, 2, 3):
            bpy.data.objects.remove(bpy.data.objects[f"Toe {i}.{side}"])
        bpy.data.objects.remove(bpy.data.objects[f"Thumb.{side}"])
        for name, (points, faces, mat) in shapes.items():
            obj = mesh(f"{name}.{side}", points * flip, faces, mat, group)
            if name == "Film foot":
                feet.append(obj)
            elif name == "Film hand":
                hands.append(obj)
        for name, (path, r) in claws.items():
            radius = r * np.sqrt(1 - 0.93 * t**2.6)
            tube(f"{name}.{side}", path * flip, radius, horn, group)
    return feet, hands


# Fur for the new surfaces


def cull(name, keep):
    data = bpy.data.objects[name].data
    bad = np.flatnonzero(~keep)
    if len(bad):
        data.remove_curves(indices=bad.tolist())
    return len(bad)


def curve_points(obj):
    """Root to tip points per curve. Every coat strand has four."""
    raw = np.empty(len(obj.data.points) * 3, np.float32)
    obj.data.position_data.foreach_get("vector", raw)
    world = np.array(obj.matrix_world)
    return (raw.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]).reshape(
        -1, 4, 3
    ) * UNIT


def set_points(obj, strands):
    world = np.array(obj.matrix_world)
    local = (strands.reshape(-1, 3) / UNIT - world[:3, 3]) @ world[:3, :3]
    # Steps of 4 micrometers compress far better and stay invisible.
    local = np.round(local * 2**18) / 2**18
    obj.data.position_data.foreach_set("vector", local.astype(np.float32).ravel())


def curve_uv(obj):
    return array(obj.data.attributes["surface_uv_coordinate"].data, "vector", 2)


def tints(obj):
    return array(obj.data.attributes["Tint"].data, "color", 4)


def nearest(points, queries):
    tree = KDTree(len(points))
    for i, p in enumerate(points):
        tree.insert(p, i)
    tree.balance()
    return np.array([tree.find(p)[1] for p in queries])


def clump(strands, size, amount, rng):
    """Draw nearby tips together into the small damp points an otter's coat makes."""
    anchor = strands[:, 0]
    picks = anchor[rng.choice(len(anchor), max(1, int(len(anchor) / size)), False)]
    pull = picks[nearest(picks, anchor)] - anchor
    t = np.linspace(0, 1, strands.shape[1])[None, :, None] ** 1.4
    return strands + pull[:, None] * t * amount


def new_fur(obj, density, length, flow, tint, mat, clear, rng, bunch=0.42):
    graph = bpy.context.evaluated_depsgraph_get()
    root, n, uv, _ = roots(obj, graph, rng, density)
    size = length(root, n)
    tangent = flow(root)
    tangent = normalize(tangent - np.sum(tangent * n, axis=1, keepdims=True) * n)
    strands, radii, value = grow(root, n, tangent, size, 60, rng)
    keep = (size > 0.8) & (strands[:, :, 2].min(axis=1) > 0.5)
    strands, radii = clump(strands[keep], 9, bunch, rng), radii[keep]
    color = tint(root[keep]) * value[keep, None] * SCATTER_TINT
    ok = clear(strands)
    if not ok.any():
        raise RuntimeError(f"No clear hairs on {obj.name}")
    attach(
        obj,
        bpy.data.collections["Groom"],
        mat,
        strands[ok],
        radii[ok] * 0.85,
        np.clip(color[ok], 0, 0.98),
        uv[keep][ok],
        n[keep][ok],
    )
    return int(ok.sum())


def layer(obj, zone, density, mat, clear, rng, *, size, width, shade, spread=0.0):
    """Add one more kind of hair along the approved comb."""
    graph = bpy.context.evaluated_depsgraph_get()
    root, n, uv, flow = roots(obj, graph, rng, density)
    old = bpy.data.objects["Fur | " + obj.name.split(" | ")[0]]
    tangent, length, curvature = comb(zone, root, n, uv, flow)
    length = size(length, uv)
    if spread:
        tangent = normalize(
            tangent + spread * rng.standard_normal(root.shape) + 0.1 * n
        )
    strands, radii, value = grow(root, n, tangent, length, curvature, rng)
    keep = (length > 1.2) & (strands[:, :, 2].min(axis=1) > 0.6)
    keep[keep] = clear(strands[keep])
    if zone == "body":
        keep &= ~replaced(root, uv)
    source = nearest(curve_points(old)[:, 0], root[keep])
    color = shade(tints(old)[source, :3]) * value[keep, None]
    attach(
        obj,
        bpy.data.collections["Groom"],
        mat,
        strands[keep],
        radii[keep] * width,
        np.clip(color, 0, 0.98),
        uv[keep],
        n[keep],
    )
    return int(keep.sum())


def replaced(p, uv):
    """Coat that belonged to the approved feet and mittens."""
    foot = (np.abs(p[:, 0]) > 4) & (p[:, 1] < 80) & (p[:, 2] < 45)
    return foot | (on_arm(uv) & (p[:, 2] < 198))


def thicken(p):
    """Widen the neck into the head. Fades out over the shoulders."""
    axis = np.array([0, 3])
    out = p[..., :2] - axis
    r = np.linalg.norm(out, axis=-1, keepdims=True)
    z = p[..., 2:]
    push = 19 * soft(232, 306, z) * soft(128, 74, r)
    q = p.copy()
    q[..., :2] += out / np.maximum(r, 1) * push
    return q


def sink(p):
    out = p[..., :2] - np.array([0, -10])
    q = p.copy()
    drop = 13 * soft(368, 335, p[..., 2:])
    q[..., :2] -= out / np.linalg.norm(out, axis=-1, keepdims=True) * drop
    return q


def neck():
    body = bpy.data.objects["Ottie | continuous coat"]
    offset = np.array(body.location) * UNIT
    co = array(body.data.vertices, "co", 3) * UNIT + offset
    co = (thicken(co) - offset) / UNIT
    body.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
    body.data.update()
    for obj in bpy.data.collections["Groom"].objects:
        if obj.parent == body:
            set_points(obj, thicken(curve_points(obj)))


def soften_colors(rng):
    """Trade tints between neighbors so markings meet hair by hair."""
    coat = [
        o
        for o in bpy.data.collections["Groom"].objects
        if o.parent.name.startswith(("Ottie", "Head", "Bib"))
    ]
    base = [o for o in coat if not o.name.endswith(tuple(f".{i:03}" for i in range(9)))]
    points = np.concatenate([curve_points(o)[:, 0] for o in base])
    color = np.concatenate([tints(o) for o in base])
    tree = KDTree(len(points))
    for i, p in enumerate(points):
        tree.insert(p, i)
    tree.balance()

    def pick(root):
        collar = soft(268, 306, root[:, 2]) * soft(366, 338, root[:, 2])
        jitter = rng.standard_normal(root.shape) * 4.0
        jitter[:, 2] += rng.standard_normal(len(root)) * 17 * collar
        found = color[[tree.find(p)[1] for p in root + jitter], :3]
        # The approved cream V at the nape is now a marking in the fur.
        x, y, z = (root + 0.8 * rng.standard_normal(root.shape) * [4, 1, 5]).T
        inside = soft(-5, 5, 58 * np.clip((z - 262) / 62, 0, 1) - np.abs(x))
        inside *= soft(15, 40, y) * soft(258, 268, z) * soft(366, 350, z)
        return mix(found, linear("df9a6b") * SCATTER_TINT, 0.88 * inside)

    for obj in base:
        mixed = tints(obj)
        mixed[:, :3] = pick(curve_points(obj)[:, 0])
        obj.data.attributes["Tint"].data.foreach_set("color", mixed.ravel())
    return pick


def seat(groom):
    """Plant every root 0.3 mm inside its surface after the shape changes."""
    graph = bpy.context.evaluated_depsgraph_get()
    dropped = 0
    trees = {}
    for obj in groom:
        if obj.name == "Whiskers":
            continue
        host = obj.parent
        if host.name not in trees:
            bm = bmesh.new()
            ev = host.evaluated_get(graph)
            bm.from_mesh(ev.to_mesh())
            ev.to_mesh_clear()
            bm.transform(host.matrix_world)
            bm.transform(Matrix.Scale(UNIT, 4))
            trees[host.name] = BVHTree.FromBMesh(bm)
            bm.free()
        strands = curve_points(obj)
        hits = [trees[host.name].find_nearest(p) for p in strands[:, 0]]
        root = np.array([h[0] - 0.15 * h[1] for h in hits])
        strands += (root - strands[:, 0])[:, None]
        set_points(obj, strands)
        keep = np.array([h[3] for h in hits]) < 6
        keep &= strands[:, :, 2].min(axis=1) > 0.3
        dropped += cull(obj.name, keep)
    print("Unseated hairs", dropped)


def coat(lids, feet, hands):
    rng = np.random.default_rng(2112)
    groom = bpy.data.collections["Groom"].objects
    mat = bpy.data.objects["Fur | Ottie"].active_material
    guard = mat.copy()
    guard.name = "Guard hair"
    gloss = next(q for q in guard.node_tree.nodes if q.type == "BSDF_HAIR_PRINCIPLED")
    gloss.inputs["Roughness"].default_value = 0.3
    gloss.inputs["Radial Roughness"].default_value = 0.4
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    groups = [bpy.data.collections[n].objects for n in ("Eyes", "Glasses")]
    hard = [o for g in groups for o in g if not o.name.startswith(("Upper", "Lower"))]
    hard += [
        o
        for o in bpy.data.collections["Face"].objects
        if o.name.startswith(("Nose", "Smile", "Incisor", "Follicle"))
    ]
    clear = protection(graph, hard)
    for name in ("Fur | Head", "Fur | Muzzle.R", "Fur | Muzzle.L"):
        print("Culled", name, cull(name, clear(curve_points(bpy.data.objects[name]))))
    body_fur = bpy.data.objects["Fur | Ottie"]
    gone = replaced(curve_points(body_fur)[:, 0], curve_uv(body_fur))
    print("Culled limbs", cull("Fur | Ottie", ~gone))

    # Shorten the shins toward the paws, then gather every tip into clumps.
    strands = curve_points(body_fur)
    root = strands[:, :1]
    shin = 0.42 + 0.58 * soft(44, 96, root[..., 2:])
    shin = np.where(root[..., 1:2] < 80, shin, 1)
    set_points(body_fur, root + (strands - root) * shin)
    originals = [o for o in groom if o.name != "Whiskers"]
    for obj in originals:
        zone = obj.parent.active_material.name.split(" | ")[-1]
        if zone in ("body", "mask", "cheeks", "nape", "crown"):
            set_points(obj, clump(curve_points(obj), 15, 0.36, rng))

    # Pale underfur fills the gaps. Sparse dark guard hairs break the surface.
    cream = linear("dba377")
    for obj, zone in (
        (body_fur.parent, "body"),
        (bpy.data.objects["Head | face and nape"], "mask"),
    ):
        down = layer(
            obj,
            zone,
            0.15,
            mat,
            clear,
            rng,
            size=lambda length, uv: 0.5 * length,
            width=1.25,
            shade=lambda c: np.maximum(c * 0.78 + cream * 0.2, c * 0.97),
        )
        long = layer(
            obj,
            zone,
            0.05,
            guard,
            clear,
            rng,
            size=lambda length, uv: np.where(length > 6, 1.55 * length, 0),
            width=0.95,
            shade=lambda c: c * (0.6 + 0.36 * soft(0.16, 0.42, c[:, 1:2])),
        )
        print("Underfur and guard hairs", obj.name, down, long)

    # Fray the crown, cheeks and nape so the locks stop reading as carved.
    frayed = 0
    for obj in originals:
        zone = obj.parent.active_material.name.split(" | ")[-1]
        if zone not in ("cheeks", "nape", "crown"):
            continue
        # Keep the swept crown crisp. Let the cheeks and nape feather out.
        loose = zone != "crown"
        reach = 16 if loose else 10
        frayed += layer(
            obj.parent,
            zone,
            0.4 if loose else 0.2,
            mat,
            clear,
            rng,
            size=lambda length, uv, k=reach: k * soft(0.28, 0.6, uv[:, 1]),
            width=0.9,
            shade=lambda c: c,
            spread=0.2 if loose else 0.09,
        )
    print("Frayed lock hairs", frayed)

    # Sink the nape tufts so their fur, not their edges, carries the pale V.
    for obj in groom:
        if not obj.parent.name.startswith("Bib"):
            continue
        set_points(obj, sink(curve_points(obj)))
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name.startswith("Bib"):
            offset = np.array(obj.matrix_world.translation) * UNIT
            for v in obj.data.vertices:
                v.co = (sink(np.array(v.co) * UNIT + offset) - offset) / UNIT
    neck()
    pick = soften_colors(rng)

    def collar_length(p, n):
        rise = p[:, 2]
        return 17 * soft(286, 312, rise) * soft(352, 338, rise)

    def outward_down(p):
        return np.column_stack(
            (p[:, 0] * 0.006, (p[:, 1] - 3) * 0.006, -np.ones(len(p)))
        )

    def jaw_length(p, n):
        # Leave the chin short beneath the smile.
        back = soft(-62, -8, p[:, 1])
        return 19 * back * soft(372, 348, p[:, 2])

    for obj, length in (
        (body_fur.parent, collar_length),
        (bpy.data.objects["Head | face and nape"], jaw_length),
    ):
        count = new_fur(
            obj,
            0.75,
            length,
            outward_down,
            lambda p: pick(p) / SCATTER_TINT,
            mat,
            clear,
            rng,
            0.3,
        )
        print("Collar hairs", obj.name, count)

    def lid_length(p, n):
        q = (p * [np.sign(p[:, 0].mean()), 1, 1] - BALL) / RADII
        rise = np.degrees(np.arctan2(q[:, 2], -q[:, 1]))
        edge = lid_edge(np.clip(q[:, 0] / 1.1, -1, 1))
        outside = np.linalg.norm(q, axis=1) > 1.06
        return np.where(outside, 4.2 * soft(3, 14, rise - edge), 0)

    for obj in lids:
        s = 1 if obj.name.endswith("L") else -1
        count = new_fur(
            obj,
            1.5,
            lid_length,
            lambda p, s=s: np.column_stack(
                ((p[:, 0] - s * 40) * 0.03, np.full(len(p), 0.3), np.ones(len(p)))
            ),
            lambda p: np.tile(linear("a55c39"), (len(p), 1)),
            mat,
            clear,
            rng,
        )
        print("Lid hairs", obj.name, count)

    claws = [
        o
        for o in bpy.data.collections["Coat and paws"].objects
        if "law" in o.name or " pad" in o.name
    ]
    clear_paw = protection(graph, claws)

    def foot_length(p, n):
        top = soft(-0.55, -0.1, n[:, 2]) * soft(3, 8, p[:, 2])
        toe = soft(-52, -78, p[:, 1])
        return top * (6.2 - 3.0 * toe + 4.5 * soft(30, 48, p[:, 2]))

    def foot_flow(p):
        # Forward over the toes, straight down around the heel.
        heel = soft(-5, 22, p[:, 1])
        x = p[:, 0] - np.sign(p[:, 0]) * 67
        return np.column_stack((x * 0.009, -1 + 0.85 * heel, -0.12 - 0.88 * heel))

    def foot_tint(p):
        top = soft(8, 50, p[:, 2]) * soft(-95, -20, p[:, 1])
        return mix(linear("633524"), linear("8a482e"), top)

    def hand_length(p, n):
        palm = soft(0.35, 0.75, -n[:, 0] * np.sign(p[:, 0])) * soft(200, 190, p[:, 2])
        return (2.7 + 5.5 * soft(172, 206, p[:, 2])) * (1 - palm)

    def hand_flow(p):
        return np.column_stack(
            (np.zeros(len(p)), np.full(len(p), -0.12), -np.ones(len(p)))
        )

    def hand_tint(p):
        return mix(linear("633524"), linear("85442d"), soft(158, 206, p[:, 2]))

    for obj in feet:
        count = new_fur(
            obj, 1.7, foot_length, foot_flow, foot_tint, mat, clear_paw, rng
        )
        print("Foot hairs", obj.name, count)
    for obj in hands:
        count = new_fur(
            obj, 1.7, hand_length, hand_flow, hand_tint, mat, clear_paw, rng
        )
        print("Hand hairs", obj.name, count)
    seat(groom)


# Comparison views


def cameras():
    studio = bpy.data.collections["Studio"].objects
    for name, direction, target, scale in [
        ("Study eyes", (0.15, -1, 0.04), (0, -0.24, 0.85), 0.36),
        ("Study eye", (0.30, -1, 0.06), (0.108, -0.22, 0.872), 0.17),
        ("Study nose", (0.55, -1, 0.02), (0.03, -0.27, 0.79), 0.24),
        ("Study paw", (-0.35, -1, 0.45), (-0.134, -0.05, 0.05), 0.42),
        ("Study hand", (-0.5, -1, 0.1), (-0.27, -0.06, 0.36), 0.3),
        ("Study neck", (1, 0.35, 0.05), (0, 0, 0.64), 0.62),
        ("Study back", (0.35, 1, 0.12), (0, 0.05, 0.78), 0.95),
        ("Study sole", (-0.25, -0.55, -1), (-0.134, -0.05, 0.03), 0.36),
    ]:
        if name in bpy.data.objects:
            continue
        data = bpy.data.cameras.new(name)
        data.type = "ORTHO"
        data.ortho_scale = scale
        obj = bpy.data.objects.new(name, data)
        studio.link(obj)
        obj.location = Vector(target) + 3 * Vector(direction).normalized()
        obj.rotation_euler = (
            (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
        )
        obj.hide_set(True)


def render(label, names, size, samples):
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if any(d.type == "METAL" for d in prefs.get_devices_for_type("METAL")):
        prefs.compute_device_type = "METAL"
        for d in prefs.devices:
            d.use = d.type == "METAL"
        scene.cycles.device = "GPU"
    cameras()
    out = ROOT / ".work" / "film"
    out.mkdir(parents=True, exist_ok=True)
    glow = bpy.data.lights.new("Sole fill", "AREA")
    glow.energy, glow.size = 34, 1.2
    fill = bpy.data.objects.new("Sole fill", glow)
    bpy.data.collections["Studio"].objects.link(fill)
    fill.matrix_world = bpy.data.objects["Study sole"].matrix_world
    fill.location.x -= 0.8
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 8
    scene.render.resolution_x = scene.render.resolution_y = size
    for name in names:
        scene.camera = bpy.data.objects[name]
        sole = name == "Study sole"
        bpy.data.objects["Studio floor"].hide_render = sole
        fill.hide_render = not sole
        scene.render.filepath = str(out / f"{label} {name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects["Studio floor"].hide_render = False


def check():
    """Report contact and clearance on the saved model."""
    graph = bpy.context.evaluated_depsgraph_get()
    objects = bpy.data.objects
    failed = []

    def points(obj):
        ev = obj.evaluated_get(graph)
        data = ev.to_mesh()
        co = np.array([(obj.matrix_world @ v.co) * UNIT for v in data.vertices])
        ev.to_mesh_clear()
        return co

    new = [
        o
        for o in objects
        if o.name.startswith(
            (
                "Sclera",
                "Iris",
                "Cornea",
                "Catchlight",
                "Upper lid",
                "Lower lid",
                "Tear line",
                "Nose",
                "Film",
                "Ball pad",
                "Toe pad",
                "Claw",
                "Palm pad",
                "Finger",
                "Thumb",
            )
        )
    ]
    trees = {o.name: world_tree(o.name) for o in new}
    frames = {
        o.name: world_tree(o.name) for o in bpy.data.collections["Glasses"].objects
    }
    for name, tree in trees.items():
        for frame, other in frames.items():
            if tree.overlap(other):
                failed.append(f"{name} touches {frame}")
    for side in ("R", "L"):
        gap = min(
            frames[f"Orbit.{side}"].find_nearest(Vector(p))[3]
            for p in points(objects[f"Cornea.{side}"])[::3]
        )
        print(f"Cornea.{side} to frame: {gap / UNIT * 1000:.1f} mm")
        if trees[f"Iris.{side}"].overlap(trees[f"Cornea.{side}"]):
            failed.append(f"Iris.{side} pierces its cornea")
    lowest = {}
    for name in trees:
        if name.startswith(("Film foot", "Ball pad", "Toe pad", "Claw")):
            low = points(objects[name])[:, 2].min()
            lowest[name] = low / UNIT * 1000
            if low < -0.05 or ("pad" in name and low > 0.5):
                failed.append(f"{name} misses the ground")
    pads = [v for k, v in lowest.items() if "pad" in k]
    print(f"Pads meet the floor from {min(pads):.2f} to {max(pads):.2f} mm")
    trunk = world_tree("Ottie | continuous coat")
    for name, tree in trees.items():
        if name.startswith(("Palm", "Finger", "Thumb")) and tree.overlap(trunk):
            failed.append(f"{name} touches the body")
    right = points(objects["Film foot.R"])[:, 0].max()
    left = points(objects["Film foot.L"])[:, 0].min()
    print(f"Gap between feet: {(left - right) / UNIT * 1000:.1f} mm")
    whisker = objects["Whiskers"]
    raw = np.empty(len(whisker.data.points) * 3, np.float32)
    whisker.data.position_data.foreach_get("vector", raw)
    raw = raw.reshape(-1, 11, 3) * UNIT
    for i, line in enumerate(raw):
        for a, b in pairwise(line):
            step = Vector(b - a)
            for frame, tree in frames.items():
                if tree.ray_cast(Vector(a), step.normalized(), step.length)[0]:
                    failed.append(f"Whisker {i} crosses {frame}")

    digest = hashlib.sha256()
    for o in sorted(new, key=lambda o: o.name):
        digest.update(np.round(points(o), 3).tobytes())
    for o in sorted(bpy.data.collections["Groom"].objects, key=lambda o: o.name):
        raw = np.empty(len(o.data.points) * 3, np.float32)
        o.data.position_data.foreach_get("vector", raw)
        digest.update(raw.tobytes())
    print("Geometry", digest.hexdigest()[:16])
    print(
        "Hairs", sum(len(o.data.curves) for o in bpy.data.collections["Groom"].objects)
    )
    missing = [
        i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file
    ]
    if missing:
        failed.append(f"Unpacked images {missing}")
    if failed:
        raise SystemExit("FAILED\n" + "\n".join(sorted(set(failed))))
    print("PASS")


def build(dest):
    if Path(bpy.data.filepath).resolve() != SOURCE:
        raise SystemExit("Open Ottie-Storybook.blend to build the default Ottie")
    lids = eyes()
    nose()
    whiskers()
    feet, hands = paws()
    coat(lids, feet, hands)
    cameras()
    bpy.context.scene.cycles.max_bounces = 8
    bpy.context.scene["Version"] = "Film character | face, paws, neck and layered fur"
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    dest.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    if args[0] in ("build", "publish"):
        build(DEFAULT if args[0] == "publish" else DRAFT)
    elif args[0] == "check":
        check()
    elif args[0] == "render":
        label, size, samples, *names = args[1:]
        render(label, names, int(size), int(samples))
    else:
        raise SystemExit(
            "Use build, publish, check, or render LABEL SIZE SAMPLES CAMERA..."
        )
