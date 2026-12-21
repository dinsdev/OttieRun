"""Reduce the default Ottie to light meshes for the iPhone coat and eye test.

Blender --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 \
    -P Art/Tools/export_ottie_phone.py

Writes .work/phone/assets. The open file is never saved. Each vertex keeps the
average color, lift and direction of the hairs around it, so a phone shader can
regrow the coat from one mesh.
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
from build_ottie_film import BALL, IRIS, IRIS_R, RADII, UNIT
from ottie_groom import SCATTER_TINT, array, normalize

OUT = Path(__file__).resolve().parents[2] / ".work/phone/assets"
# Collapse ratios after one subdivision level. Sampled sculpts start far denser.
LEVELS = {"hero": 1.0, "game": 0.36}
SCULPTED = {"Nose": 0.05, "Film": 0.1, "Ball": 0.08, "Toe": 0.15, "Palm": 0.12}
SCULPTED |= {"Finger": 0.3, "Thumb": 0.3, "Cornea": 0.5, "Incisor": 0.5}
RAYS = 40


def strands(obj):
    """World roots, offsets to the tips and natural color for one hair object."""
    data = obj.data
    points = array(data.position_data, "vector", 3).reshape(-1, 4, 3)
    points = points + np.array(obj.matrix_world.translation)
    tint = array(data.attributes["Tint"].data, "color", 4)[:, :3]
    normal = array(data.attributes["Coat Normal"].data, "vector", 3)
    return points, normal, np.clip(tint / SCATTER_TINT, 0, 1)


def reduced(obj, level):
    """Evaluate one subdivision level and a collapse, in world space."""
    word = obj.name.split(".")[0].split(" ")[0]
    ratio = SCULPTED.get(word, 1.0) * (level if len(obj.data.polygons) > 60 else 1)
    for mod in obj.modifiers:
        if mod.type == "SUBSURF":
            mod.levels = mod.render_levels = 1
    thin = obj.modifiers.new("Phone", "DECIMATE") if ratio < 1 else None
    if thin:
        thin.ratio = ratio
    graph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    world = np.array(obj.matrix_world)
    co = array(mesh.vertices, "co", 3) @ world[:3, :3].T + world[:3, 3]
    normal = normalize(array(mesh.vertices, "normal", 3) @ np.linalg.inv(world[:3, :3]))
    tris = array(mesh.loop_triangles, "vertices", 3, np.int32)
    if np.linalg.det(world[:3, :3]) < 0:
        tris = tris[:, ::-1]
    shade = mesh.color_attributes.get("Shade")
    color = array(shade.data, "color", 4)[:, :3] if shade else None
    evaluated.to_mesh_clear()
    if thin:
        obj.modifiers.remove(thin)
    return co, normal, tris, color


def coat_values(co, normal, hairs):
    """Average the 14 nearest hairs around each vertex."""
    points, up, tint = (np.concatenate(x) for x in zip(*hairs))
    tree = KDTree(len(points))
    for i, p in enumerate(points[:, 0].tolist()):
        tree.insert(p, i)
    tree.balance()
    near = np.array([[h[1] for h in tree.find_n(p, 14)] for p in co.tolist()])
    offset = points[:, 3] - points[:, 0]
    lift = np.einsum("ij,ij->i", offset, up)
    along = offset[near].mean(axis=1)
    along -= np.einsum("ij,ij->i", along, normal)[:, None] * normal
    height = np.clip(np.quantile(lift[near], 0.7, axis=1), 0.0012, 0.022)
    return tint[near].mean(axis=1), height, along


def flat_material(obj):
    shader = obj.active_material.node_tree.nodes["Principled BSDF"]
    color = np.array(shader.inputs["Base Color"].default_value[:3])
    return color, 1 - shader.inputs["Roughness"].default_value


def occlusion(co, normal, tree, count=RAYS):
    """Share of the sky each vertex sees, with the ground below."""
    rng = np.random.default_rng(7)
    rays = normalize(rng.normal(size=(count, 3)))
    result = np.empty(len(co))
    for i, (p, n) in enumerate(zip(co, normal)):
        aim = normalize(rays + n * 1.02)
        origin = Vector(p + n * 0.004)
        hits = 0
        for d in aim.tolist():
            grounded = d[2] < 0 and -origin.z / d[2] < 0.35
            hits += grounded or tree.ray_cast(origin, d, 0.35)[0] is not None
        result[i] = 1 - hits / count
    return result


def pack(co, extra, normal, ao, color, gloss, comb, part):
    """Sixteen floats per vertex, in the order the shader reads them."""
    n = len(co)
    columns = [co, extra, normal, ao, color, gloss, comb, part]
    return np.hstack(
        [
            np.broadcast_to(np.asarray(c), (n,)).reshape(n, 1) if np.ndim(c) < 2 else c
            for c in columns
        ]
    ).astype(np.float32)


def join(parts):
    vertices, triangles, base = [], [], 0
    for v, t in parts:
        vertices.append(v)
        triangles.append(t + base)
        base += len(v)
    return np.concatenate(vertices), np.concatenate(triangles).astype(np.uint32)


def whiskers():
    data = bpy.data.objects["Whiskers"].data
    points = array(data.position_data, "vector", 3).reshape(-1, 11, 3)
    points = points + np.array(bpy.data.objects["Whiskers"].matrix_world.translation)
    parts = []
    for line in points:
        along = normalize(np.gradient(line, axis=0))
        side = normalize(np.cross(along, [0.03, 0.05, 1.0]))
        up = np.cross(side, along)
        ring = np.arange(4) * np.pi / 2
        spokes = np.cos(ring)[None, :, None] * side[:, None]
        spokes = spokes + np.sin(ring)[None, :, None] * up[:, None]
        width = np.linspace(0.0009, 0.0002, 11)[:, None, None]
        co = (line[:, None] + spokes * width).reshape(-1, 3)
        tris = []
        for i in range(10):
            for k in range(4):
                a, b = i * 4 + k, i * 4 + (k + 1) % 4
                tris += [(b, a, a + 4), (b, a + 4, b + 4)]
        color = np.array([0.82, 0.70, 0.52])
        v = pack(
            co,
            0,
            spokes.reshape(-1, 3),
            1,
            np.tile(color, (44, 1)),
            0.5,
            np.zeros((44, 3)),
            0,
        )
        parts.append((v, np.array(tris)))
    return parts


def combed(hairs, tree, count, spread, rng):
    """Full length film hairs, thinned out and widened to cover the same coat."""
    points, up, tint = (np.concatenate(x) for x in zip(*hairs))
    length = np.linalg.norm(points[:, 3] - points[:, 0], axis=1)
    # Random order lets the app draw any share of them.
    keep = rng.choice(len(points), count, replace=False, p=length / length.sum())
    line = points[keep][:, [0, 2, 3]]
    # Float the tips just clear of the shells.
    line += up[keep][:, None] * np.array([0.0, 0.0006, 0.0009])[None, :, None]
    # Measure light at each hair, since many roots hide under an overlapping lock.
    ao = occlusion(line[:, 1:].mean(axis=1), up[keep], tree, 16)
    width = spread * np.clip(length[keep] / 0.027, 0.45, 1.1)
    tone = rng.uniform(0.86, 1.14, count)
    blank = np.zeros(count)
    # Five rows of four floats, matching Hair in the shader.
    columns = [line[:, 0], width, line[:, 1], ao, line[:, 2], tone]
    columns += [up[keep], blank, tint[keep], blank]
    v = np.hstack([c.reshape(count, -1) for c in columns]).astype(np.float32)
    tris = np.array([(0, 1, 3), (0, 3, 2), (2, 3, 4)])
    tris = tris[None] + np.arange(count)[:, None, None] * 5
    return v, tris.reshape(-1, 3).astype(np.uint32)


def film_colors():
    """Save the film scene's color transform as a 33 step cube."""
    n = 33
    step = 2.0 ** (np.arange(n) / (n - 1) * 14 - 10)
    b, g, r = np.meshgrid(step, step, step, indexing="ij")
    pixels = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    image = bpy.data.images.new("Cube", n * n, n, float_buffer=True)
    image.colorspace_settings.name = "Linear Rec.709"
    image.pixels.foreach_set(pixels.transpose(1, 0, 2, 3).ravel())
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    path = OUT / "cube.png"
    image.save_render(str(path), scene=scene)
    saved = bpy.data.images.load(str(path))
    saved.colorspace_settings.name = "Non-Color"
    flat = np.empty(n**3 * 4, np.float32)
    saved.pixels.foreach_get(flat)
    cube = flat.reshape(n, n, n, 4).transpose(1, 0, 2, 3)
    (np.clip(cube, 0, 1) * 255 + 0.5).astype(np.uint8).tofile(OUT / "cube.bin")
    path.unlink()
    print("PHONE cube, middle gray becomes", cube[18, 18, 18, :3].round(3))


def export(level):
    actor = bpy.data.collections["Ottie"]
    grooms = {}
    for obj in bpy.data.collections["Groom"].all_objects:
        if obj.name != "Whiskers" and obj.data.materials[0].name != "Guard hair":
            grooms.setdefault(obj.parent.name, []).append(strands(obj))
    raw, faces, base = {}, [], 0
    for obj in actor.all_objects:
        if obj.type != "MESH" or obj.name.startswith(("Iris", "Sclera", "Catchlight")):
            continue
        raw[obj.name] = reduced(obj, LEVELS[level])
    solid = [raw[n] for n in raw if not n.startswith("Follicle")]
    corners = np.concatenate([co for co, *_ in solid])
    for co, _, tris, _ in solid:
        faces.append(tris + base)
        base += len(co)
    tree = BVHTree.FromPolygons(corners.tolist(), np.concatenate(faces).tolist())

    fur, bare, eyes = [], [], []
    for name, (co, normal, tris, shade) in raw.items():
        obj = bpy.data.objects[name]
        zero = np.zeros((len(co), 3))
        if name.startswith("Cornea"):
            # The back of each ball is never seen.
            tris = tris[co[tris].mean(axis=1)[:, 1] < (BALL[1] + 6) / UNIT]
            used, tris = np.unique(tris, return_inverse=True)
            tris = tris.reshape(-1, 3)
            co, normal, zero = co[used], normal[used], zero[used]
            v = pack(co, 0, normal, 1, zero + 0.9, 1, zero, 0)
            eyes.append((v, tris))
            continue
        ao = occlusion(co, normal, tree)
        if name in grooms:
            color, height, along = coat_values(co, normal, grooms[name])
            fur.append((pack(co, height, normal, ao, color, 0.2, along, 0), tris))
        else:
            color, gloss = flat_material(obj)
            color = shade if shade is not None else np.tile(color, (len(co), 1))
            bare.append((pack(co, 0, normal, ao, color, gloss, zero, 0), tris))
    bare += whiskers()

    rng = np.random.default_rng(41)
    every = [h for group in grooms.values() for h in group]
    # Distant hairs are fewer and wider, about one pixel across in the chase view.
    count, spread = (80000, 0.00095) if level == "hero" else (16000, 0.0026)
    hairs = combed(every, tree, count, spread, rng)
    sets = [join(fur), join(bare), join(eyes), hairs]
    with open(OUT / f"{level}.bin", "wb") as f:
        np.array([n for v, t in sets for n in (len(v), t.size)], np.uint32).tofile(f)
        for v, t in sets:
            v.tofile(f)
            t.astype(np.uint32).tofile(f)
    for label, (v, t) in zip(("fur", "bare", "eyes", "hairs"), sets):
        corners = len(v) * (5 if label == "hairs" else 1)
        assert np.isfinite(v).all() and t.max() < corners, label
        print(f"PHONE {level} {label}: {len(v):,} rows, {len(t):,} triangles")


def main():
    assert bpy.app.background, "Export from a separate background session."
    OUT.mkdir(parents=True, exist_ok=True)
    for level in LEVELS:
        export(level)
    film_colors()
    image = bpy.data.images["Film iris"]
    (OUT / "iris.png").write_bytes(image.packed_file.data)
    iris = bpy.data.objects["Iris.L"]
    y = array(iris.data.vertices, "co", 3)[:, 1]
    meta = {
        "ball": (BALL / UNIT).tolist(),
        "radii": (RADII / UNIT).tolist(),
        "iris": (IRIS / UNIT).tolist(),
        "irisRadius": IRIS_R / UNIT,
        "irisDepth": float(y.min()) + 4.0 / UNIT,
    }
    (OUT / "eyes.json").write_text(json.dumps(meta, indent=1))
    print("PHONE eyes", meta)


if __name__ == "__main__":
    main()
