"""Comb short, tapered Blender hair over Ottie's evaluated, painted surfaces.

The static groom belongs to the neutral model. Each set carries its own
surface UVs so the artist can select a lock and edit it in Curves Sculpt.
Distances below use the same drawing units as the base sculpture.
"""

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from ottie_coat import soft

# Hair scattering adds light compared with the mesh shader. Undo this tint
# when sampling the groom for portable, surface-shaded guard hairs.
SCATTER_TINT = np.array([0.73, 0.76, 0.75])


def normalize(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-8)


def strand_material():
    mat = bpy.data.materials.new("Fur | groom")
    mat.diffuse_color = (0.34, 0.12, 0.055, 1)
    tree = mat.node_tree

    def node(kind, x, y):
        obj = tree.nodes.new("ShaderNode" + kind)
        obj.location = (x, y)
        return obj

    pigment = node("Attribute", -720, 250)
    pigment.attribute_name = "Tint"
    pigment.label = "Pigment from root UV"
    hair = node("BsdfHairPrincipled", -165, 220)
    hair.parametrization = "COLOR"
    for key, v in [
        ("Roughness", 0.54),
        ("Radial Roughness", 0.53),
        ("IOR", 1.31),
        ("Random Roughness", 0.13),
    ]:
        hair.inputs[key].default_value = v
    visible = tree.nodes.get("Principled BSDF")
    visible.location = (-165, -150)
    visible.inputs["Roughness"].default_value = 0.68
    visible.inputs["Specular IOR Level"].default_value = 0.15
    tree.links.new(pigment.outputs["Color"], hair.inputs["Color"])
    # A viewport ribbon faces the camera. Light it from the surface below
    # the roots so the cheeks have the same volume while orbiting in Eevee.
    root_normal = node("Attribute", -730, -110)
    root_normal.attribute_name = "Coat Normal"
    normal = node("VectorTransform", -445, -100)
    normal.vector_type = "NORMAL"
    normal.convert_from = "OBJECT"
    normal.convert_to = "WORLD"
    tree.links.new(root_normal.outputs["Vector"], normal.inputs[0])
    tree.links.new(normal.outputs[0], visible.inputs["Normal"])
    tree.links.new(pigment.outputs["Color"], visible.inputs["Base Color"])
    visible.inputs["Sheen Weight"].default_value = 0.086
    visible.inputs["Sheen Tint"].default_value = (1, 0.67, 0.45, 1)
    tree.nodes.get("Material Output").target = "EEVEE"
    out = node("OutputMaterial", 250, 420)
    out.target = "CYCLES"
    tree.links.new(hair.outputs[0], out.inputs[0])
    return mat


def array(data, field, width, dtype=np.float32):
    result = np.empty((len(data), width), dtype)
    data.foreach_get(field, result.ravel())
    return result


def roots(obj, graph, rng, density):
    """Area sample the subdivision surface, retaining its UV comb tangent."""
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh(preserve_all_data_layers=True, depsgraph=graph)
    try:
        mesh.calc_loop_triangles()
        co = array(mesh.vertices, "co", 3) * 500
        normal = array(mesh.vertices, "normal", 3)
        uv = array(mesh.uv_layers.active.uv, "vector", 2)
        tri = array(mesh.loop_triangles, "vertices", 3, np.int32)
        loops = array(mesh.loop_triangles, "loops", 3, np.int32)
    finally:
        ev.to_mesh_clear()
    a, b, c = co[tri].transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) * 0.5
    count = round(areas.sum() * density)
    index = rng.choice(len(tri), count, p=areas / areas.sum())
    s, t = rng.random((2, count), dtype=np.float32)
    s, t = np.where(s + t > 1, (1 - s, 1 - t), (s, t))
    weight = np.stack((1 - s - t, s, t), axis=1)[..., None]

    def sample(values, tris):
        return np.sum(values[tris[index]] * weight, axis=1)

    points = sample(co, tri) + np.asarray(obj.location, dtype=np.float32) * 500
    axes = normalize(sample(normal, tri))
    coords = sample(uv, loops)
    u, v, w = uv[loops].transpose(1, 0, 2)
    du, dv = (v - u).T
    eu, ev = (w - u).T
    # The UV winding is opposite on the other side of a mirrored lock.
    dv_dir = (du[:, None] * (c - a) - eu[:, None] * (b - a)) * np.sign(
        du * ev - eu * dv
    )[:, None]
    return points, axes, coords, normalize(dv_dir[index])


def pigment(obj, uv, cache):
    tree = obj.active_material.node_tree
    image = (
        tree.nodes.get("Principled BSDF").inputs["Base Color"].links[0].from_node.image
    )
    w, h = image.size
    if image.name not in cache:
        pixels = np.empty((h, w, 4), np.float32)
        image.pixels.foreach_get(pixels.ravel())
        cache[image.name] = pixels
    x, y = (uv * [w, h]).astype(np.int32).T
    rgb = cache[image.name][y, x, :3]
    return ((rgb + 0.055) / 1.055) ** 2.4 * SCATTER_TINT


def comb(zone, root, n, uv, flow):
    """Fan the cheeks away from the nose and the shoulders down from the spine."""
    x, y, z = root.T
    u, v = uv.T
    side = np.tanh(x / 21)
    if zone == "body":
        chest = v > 0.53
        tail = (u < 0.46) & ~chest
        arm = (u > 0.46) & (v > 0.25) & ~chest
        leg = ~(chest | arm | tail)
        down = np.column_stack(
            (
                (0.47 + 0.16 * np.cos(0.16 * z + 0.09 * abs(x))) * side
                + 0.067 * np.sin(z * 0.06 + 0.04 * x),
                np.full_like(x, 0.06),
                -np.ones_like(x),
            )
        )
        # Comb through the branch rings instead of radiating away from the UV cuts.
        weight = np.select(
            [arm, tail, leg],
            [soft(0.293, 0.348, v), soft(0.04, 0.105, v), soft(0.04, 0.085, v)],
            default=0,
        )
        down[arm, 0] = 0.56 * side[arm]
        down[tail, 0] = 0.06
        down[tail, 1] = 0.53
        flow = down + (flow - down) * weight[:, None]
        # Curl around the outside of the tail root. Looking down the local
        # axis would otherwise show an abrupt change in highlight direction.
        flow[tail, 0] += 0.65 * soft(0.226, 0.055, v[tail])
        flow[tail, 2] -= 0.58 * soft(0.225, 0.081, v[tail])
        # Short velvet at the mitts and paws, longer guard hairs on the tail.
        length = np.select(
            [tail, arm, leg],
            [
                18 - 11 * soft(0.32, 0.48, v),
                14 - 12 * soft(0.35, 0.405, v),
                11 - 9 * soft(0.052, 0.113, v),
            ],
            default=16,
        )
        length *= soft(20, 52, z) * soft(348, 307, z)
        length[tail] *= 0.32 + 0.68 * soft(0.089, 0.212, v[tail])
        curvature = np.where(tail, 130, 120)
    elif zone == "mask":
        front = soft(36, -44, y)
        lower = soft(433, 388, z)
        cheek = soft(330, 402, z)
        fringe = soft(456, 515, z)
        flow[:, 0] = (
            side * (front * (0.38 + 1.35 * lower * cheek) - 0.43 * (1 - front))
            + 0.41 * fringe
        )
        flow[:, 1] = 0.59 + 0.68 * fringe
        flow[:, 2] = -1 + front * (fringe * 1.7 + 0.54 * lower * cheek)
        eye = np.hypot((np.abs(x) - 54) / 36, (z - 436) / 31)
        cut = soft(1.02, 2.03, eye)
        cut *= 1 - 0.88 * soft(68, 38, abs(x)) * soft(39, 10, abs(z - 384))
        length = (15 - 4 * fringe + 6 * soft(365, 320, z) * (1 - front)) * (
            1 - front + front * cut
        )
        curvature = 115
    elif zone == "muzzle":
        flow[:, 0] = side
        flow[:, 1] = -0.14
        flow[:, 2] = -0.26
        length = 3 + 1.6 * soft(20, 52, abs(x))
        curvature = 26
    elif zone == "ears":
        length = 3.4 + 4.2 * soft(0.23, 0.48, v)
        curvature = 30
    else:
        length = {"cheeks": 13, "nape": 15, "crown": 15, "brows": 4.3}[zone] * (
            1 - 0.73 * soft(0.64, 0.97, v)
        )
        curvature = 85
    tangent = normalize(flow - np.sum(flow * n, axis=1, keepdims=True) * n)
    return tangent, length, curvature


def grow(root, n, tangent, length, curvature, rng):
    # Nearby strands converge and follow the same bend, with a small
    # independent variation. A few longer hairs soften the rim in backlight.
    binormal = np.cross(tangent, n)
    x, y, z = root.T
    count = len(x)

    def variation():
        return rng.standard_normal(count, dtype=np.float32)

    wave = np.sin(0.197 * x + 0.057 * y + 0.092 * z) + 0.54 * np.sin(
        0.17 * y - 0.34 * x + 0.073 * z
    )
    cluster = np.sin(0.59 * x - 0.42 * y + 0.063 * z + 0.66 * wave)
    guard = rng.random(count) < 0.065
    length = length * np.clip(0.91 + 0.14 * variation() + 0.32 * guard, 0.53, 1.59)
    rise = length * np.clip(
        0.203 + 0.045 * variation() + 0.185 * guard + 0.028 * wave, 0.105, 0.55
    )
    bend = 0.087 * wave + 0.044 * cluster + 0.077 * variation()
    radius = (0.115 + 0.077 * soft(4, 16, length)) * np.clip(
        1 + 0.15 * variation(), 0.62, 1.4
    )
    radius *= np.where(guard, 0.68, 1)
    strands = []
    for t in (0, 1 / 3, 2 / 3, 1):
        run = t * length
        height = rise * t * (1.8 - 0.8 * t) - 0.15 - run * run / (2 * curvature)
        across = run * (bend + 0.1 * (1 - t) * wave)
        strands.append(
            root
            + tangent * run[:, None]
            + n * height[:, None]
            + binormal * across[:, None]
        )
    points = np.stack(strands, axis=1)
    radii = radius[:, None] * np.array([1, 0.948, 0.63, 0.052])
    value = np.clip(
        1 + 0.103 * variation() + 0.035 * wave + 0.032 * cluster + 0.16 * guard,
        0.64,
        1.52,
    )
    return points, radii, value


def attach(obj, group, mat, strands, radii, tints, uv, normals):
    name = "Fur | " + obj.name.split(" | ")[0]
    data = bpy.data.hair_curves.new(name)
    data.add_curves([strands.shape[1]] * len(strands))
    data.set_types(type="CATMULL_ROM")

    def flat(xs):
        return np.ascontiguousarray(xs, np.float32).ravel()

    local = strands / 500 - np.asarray(obj.location)
    data.position_data.foreach_set("vector", flat(local))
    rad = data.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", flat(radii / 500))
    tint = data.attributes.new("Tint", "FLOAT_COLOR", "CURVE")
    tint.data.foreach_set("color", flat(np.column_stack((tints, np.ones(len(tints))))))
    direction = data.attributes.new("Coat Normal", "FLOAT_VECTOR", "CURVE")
    direction.data.foreach_set("vector", flat(normals))
    data.surface = obj
    data.surface_uv_map = "UVMap"
    layer = data.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE")
    layer.data.foreach_set("vector", flat(uv))
    data.materials.append(mat)
    hair = bpy.data.objects.new(name, data)
    hair.parent = obj
    group.objects.link(hair)


def protection(graph, objects):
    """One spatial index for the frames, eyes and features of the smile."""
    positions = []
    faces = []
    offset = 0
    for obj in objects:
        ev = obj.evaluated_get(graph)
        mesh = ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            co = array(mesh.vertices, "co", 3) + np.array(obj.location)
            positions.append(co * 500)
            faces.append(array(mesh.loop_triangles, "vertices", 3, np.int32) + offset)
            offset += len(co)
        finally:
            ev.to_mesh_clear()
    points = np.concatenate(positions)
    tree = BVHTree.FromPolygons(
        points.tolist(), np.concatenate(faces).tolist(), all_triangles=True
    )
    low = points.min(axis=0) - 1
    high = points.max(axis=0) + 1

    def clear(strands):
        inside = np.all(
            (strands.max(axis=1) >= low) & (strands.min(axis=1) <= high), axis=1
        )
        ok = np.ones(len(strands), bool)
        # Probe between keys too. The added margin covers the strand radius
        # and rounding of the Catmull-Rom interpolation at this spacing.
        indices = np.flatnonzero(inside)
        close = strands[indices]
        samples = [close[:, 0]]
        for a, b in zip(close.transpose(1, 0, 2), close.transpose(1, 0, 2)[1:]):
            samples.extend(a + (b - a) * step for step in (0.25, 0.5, 0.75, 1))
        for i, line in zip(indices, np.stack(samples, axis=1)):
            for p in line:
                near, normal, _, gap = tree.find_nearest(p)
                if gap < 0.62 or normal.dot(Vector(p) - near) < 0:
                    ok[i] = False
                    break
        return ok

    return clear


def groom():
    bpy.context.scene.render.hair_type = "STRIP"
    bpy.context.view_layer.update()
    actor = bpy.data.collections["Ottie"]
    group = bpy.data.collections.new("Groom")
    actor.children.link(group)
    mat = strand_material()
    sources = list(actor.all_objects)
    graph = bpy.context.evaluated_depsgraph_get()
    density = {
        "mask": 0.41,
        "body": 0.395,
        "cheeks": 0.66,
        "nape": 0.56,
        "crown": 0.53,
        "ears": 0.64,
        "brows": 0.75,
        "muzzle": 0.76,
    }
    protected = list(bpy.data.collections["Eyes"].objects) + list(
        bpy.data.collections["Glasses"].objects
    )
    protected.extend(
        o
        for o in bpy.data.collections["Face"].objects
        if o.name.startswith(("Nose", "Nostril", "Smile", "Incisor", "Freckle"))
    )
    clear = protection(graph, protected)
    rng = np.random.default_rng(314159)
    cache = {}
    for obj in sources:
        if obj.type != "MESH" or obj.name.startswith("Freckle"):
            continue
        zone = obj.active_material.name.split(" | ")[-1]
        if zone not in density:
            continue
        root, n, uv, flow = roots(obj, graph, rng, density[zone])
        tangent, length, curvature = comb(zone, root, n, uv, flow)
        strands, radii, value = grow(root, n, tangent, length, curvature, rng)
        keep = (length > 1.2) & (strands[:, :, 2].min(axis=1) > 0.6)
        keep &= clear(strands)
        tints = pigment(obj, uv, cache) * value[:, None]
        attach(
            obj,
            group,
            mat,
            strands[keep],
            radii[keep],
            np.clip(tints[keep], 0, 0.98),
            uv[keep],
            n[keep],
        )
    print("Strands", sum(len(c.data.curves) for c in group.objects))
