"""Make a Quick Look copy from Ottie's packed textures and a sparse outer coat."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ottie_coat import packed_image
from ottie_groom import SCATTER_TINT, array, normalize


def sample_tips(obj, graph, rng):
    """Use one tapered triangle for a long hair. Keep the denser fibers in the maps."""
    data = obj.data
    points = array(data.position_data, "vector", 3).reshape(-1, 4, 3)
    normal = array(data.attributes["Coat Normal"].data, "vector", 3)
    tint = array(data.attributes["Tint"].data, "color", 4)[:, :3]
    tangent = points[:, 3] - points[:, 0]
    length = np.linalg.norm(tangent, axis=1)
    lift = (tangent * normal).sum(axis=1)
    # The layered coat is denser than the original, so keep a smaller share.
    share = 0.06 + 0.09 * (lift > 0.007)
    mask = (rng.random(len(points)) < share) & (length > 0.007)
    if obj.parent.name.startswith("Head"):
        # Leave the short facial coat to the maps to avoid crossing the muzzle.
        x, y, z = (points[:, 0] + np.array(obj.matrix_world.translation)).T
        mask &= (abs(x) > 0.19) | (y > -0.1) | (z > 0.94)
    normal = normal[mask]
    tangent = tangent[mask]
    chosen = points[mask]
    across = normalize(np.cross(normal, tangent))
    roll = rng.uniform(-0.68, 0.68, len(chosen))[:, None]
    width = (
        across * np.cos(roll) + np.cross(normalize(tangent), across) * np.sin(roll)
    ) * 0.00088
    root = chosen[:, 0] - normal * 0.0012
    tip = chosen[:, 3] * 0.53 + chosen[:, 2] * 0.47
    # The export has fewer subdivisions. Require a centerline crossing
    # of the actual export surface so neither loose nor buried tips remain.
    surface = BVHTree.FromObject(obj.parent, graph)
    rays = tip - root
    contact = np.array(
        [
            surface.ray_cast(a, b, r)[0] is not None
            for a, b, r in zip(root, rays, np.linalg.norm(rays, axis=1))
        ],
        dtype=bool,
    )
    vertices = np.stack([root - width, tip, root + width], axis=1)[contact]
    return (
        vertices + np.array(obj.matrix_world.translation),
        normal[contact],
        tint[mask][contact],
    )


def tips_material(mesh, colors):
    """Sample a small color table in a single draw, with a little ambient fill."""
    n = len(colors)
    w = 512
    h = (n + w - 1) // w
    pixels = np.zeros((h, w, 3))
    pixels.reshape(-1, 3)[:n] = np.clip(colors / SCATTER_TINT, 0, 1)
    uv = mesh.uv_layers.new(name="UVMap")
    i = np.arange(n)
    center = np.stack([(i % w + 0.5) / w, (i // w + 0.5) / h], axis=1)
    uv.data.foreach_set("uv", np.repeat(center, 3, axis=0).astype(np.float32).ravel())
    mat = bpy.data.materials.new("Warm tips")
    mat.use_backface_culling = True
    tree = mat.node_tree
    bs = tree.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.74
    bs.inputs["Specular IOR Level"].default_value = 0.165
    bs.inputs["Emission Strength"].default_value = 1.0
    # USD Preview Surface has no separate emission multiplier.
    for socket, factor in (("Base Color", 0.83), ("Emission Color", 0.145)):
        linear = pixels * factor
        srgb = np.where(
            linear <= 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055
        )
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = packed_image("Tips " + socket, srgb)
        tree.links.new(tex.outputs[0], bs.inputs[socket])
    mesh.materials.append(mat)


def clear_of_details(verts, actor, graph):
    """Find the hairs that miss the bare skin around the eyes and whiskers."""
    hairs = BVHTree.FromPolygons(
        verts.reshape(-1, 3).tolist(),
        np.arange(len(verts) * 3).reshape(-1, 3).tolist(),
        all_triangles=True,
    )
    clear = np.ones(len(verts), dtype=bool)
    for obj in actor.all_objects:
        if not obj.name.startswith(("Lower lid", "Tear line", "Follicle")):
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        points = [obj.matrix_world @ v.co for v in mesh.vertices]
        faces = [tuple(p.vertices) for p in mesh.polygons]
        evaluated.to_mesh_clear()
        for i, _ in hairs.overlap(BVHTree.FromPolygons(points, faces)):
            clear[i] = False
    return clear


def portable_coat(actor):
    graph = bpy.context.evaluated_depsgraph_get()
    rng = np.random.default_rng(919)
    sampled = [
        sample_tips(obj, graph, rng)
        for obj in bpy.data.collections["Groom"].objects
        if obj.name != "Whiskers"
    ]
    verts, normals, colors = map(np.concatenate, zip(*sampled))
    bare = clear_of_details(verts, actor, graph)
    verts, normals, colors = verts[bare], normals[bare], colors[bare]
    n = len(verts)
    mesh = bpy.data.meshes.new("Guard hairs")
    mesh.from_pydata(
        verts.reshape(-1, 3).tolist(), [], np.arange(n * 3).reshape(-1, 3).tolist()
    )
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", np.ones(n, dtype=bool))
    mesh.normals_split_custom_set_from_vertices(np.repeat(normals, 3, axis=0).tolist())
    tips_material(mesh, colors)
    obj = bpy.data.objects.new(mesh.name, mesh)
    obj.parent = bpy.data.objects["Turn Ottie"]
    actor.objects.link(obj)
    obj.select_set(True)
    print(f"Added {n:,} tapered tips to the portable copy")


def bake_shade(obj):
    """Project vertex colors from the front into a small map Quick Look can read."""
    layer = obj.data.color_attributes.get("Shade")
    if not layer:
        return
    size = 256
    co = array(obj.data.vertices, "co", 3)[:, [0, 2]]
    normal = array(obj.data.vertices, "normal", 3)
    depth = array(obj.data.vertices, "co", 3)[:, 1]
    color = array(layer.data, "color", 4)[:, :3]
    low = co.min(axis=0)
    span = np.ptp(co, axis=0)
    place = 0.02 + 0.96 * (co - low) / span
    # Skip hidden backs, and prefer the frontmost point at each texel.
    front = np.flatnonzero((normal[:, 1] < -0.2) & (depth < np.median(depth) + 0.02))
    front = front[np.argsort(depth[front])]
    cells = (place[front] * size).astype(int)
    _, first = np.unique(cells[:, 0] * size + cells[:, 1], return_index=True)
    front = front[first]
    tree = KDTree(len(front))
    for i, k in enumerate(front):
        tree.insert((*place[k], 0), i)
    tree.balance()
    grid = (np.arange(size) + 0.5) / size
    pixels = np.array(
        [[color[front[tree.find((u, v, 0))[1]]] for u in grid] for v in grid]
    )
    srgb = np.where(
        pixels <= 0.0031308,
        12.92 * pixels,
        1.055 * np.maximum(pixels, 1e-6) ** (1 / 2.4) - 0.055,
    )
    loops = array(obj.data.loops, "vertex_index", 1, np.int32)[:, 0]
    obj.data.uv_layers.active.uv.foreach_set(
        "vector", place[loops].astype(np.float32).ravel()
    )
    mat = obj.active_material.copy()
    mat.name = obj.name + " paint"
    obj.data.materials[0] = mat
    shader = mat.node_tree.nodes["Principled BSDF"]
    for key in ("Specular IOR Level", "Coat Weight", "Normal"):
        for link in list(shader.inputs[key].links):
            mat.node_tree.links.remove(link)
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = packed_image("Portable " + obj.name, np.clip(srgb, 0, 1))
    mat.node_tree.links.new(tex.outputs[0], shader.inputs["Base Color"])


def portable_whiskers(actor):
    """Give each whisker a slim tapered tube."""
    source = bpy.data.objects["Whiskers"]
    points = array(source.data.position_data, "vector", 3).reshape(-1, 11, 3)
    points = points + np.array(source.matrix_world.translation)
    radii = array(source.data.attributes["radius"].data, "value", 1).reshape(-1, 11)
    verts, faces = [], []
    for line, radius in zip(points, radii):
        along = normalize(np.gradient(line, axis=0))
        side = normalize(np.cross(along, [0.03, 0.05, 1.0]))
        up = np.cross(side, along)
        base = len(verts)
        for i in range(11):
            for a in np.arange(5) * 2 * np.pi / 5:
                spoke = np.cos(a) * side[i] + np.sin(a) * up[i]
                verts.append(line[i] + spoke * radius[i])
        for i in range(10):
            for k in range(5):
                a, b = base + i * 5 + k, base + i * 5 + (k + 1) % 5
                faces.append((b, a, a + 5, b + 5))
    mesh = bpy.data.meshes.new("Whisker tubes")
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.shade_smooth()
    mat = bpy.data.materials.new("Portable straw")
    shader = mat.node_tree.nodes["Principled BSDF"]
    tint = array(source.data.attributes["Tint"].data, "color", 4)[0]
    shader.inputs["Base Color"].default_value = tint
    shader.inputs["Roughness"].default_value = 0.4
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(mesh.name, mesh)
    obj.parent = bpy.data.objects["Turn Ottie"]
    actor.objects.link(obj)
    obj.select_set(True)


assert bpy.app.background, "Export from a separate background session."
root = Path(__file__).resolve().parents[2]
target = root / (".work" if "draft" in sys.argv else "Art/Characters") / "Ottie.usdz"
(root / ".work").mkdir(exist_ok=True)
actor = bpy.data.collections["Ottie"]
for obj in bpy.context.scene.objects:
    obj.select_set(False)
for obj in actor.all_objects:
    # The USD exporter writes clear shells as opaque, which would hide the iris.
    if obj.type == "CURVES" or obj.name.startswith("Cornea"):
        continue
    obj.select_set(True)
    for mod in obj.modifiers:
        if mod.type == "SUBSURF":
            mod.levels = mod.render_levels = min(mod.render_levels, 1)
    if obj.type != "MESH":
        continue
    bake_shade(obj)
    if obj.name.startswith(("Iris", "Sclera")):
        # Without the clear shell, the eye itself carries the wet shine.
        shader = obj.active_material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = 0.08
    # The sampled sculpts are far denser than a preview needs.
    ratio = {"Nose": 0.12, "Film": 0.3}.get(obj.name.split(".")[0].split(" ")[0])
    if ratio:
        thin = obj.modifiers.new("Portable", "DECIMATE")
        thin.ratio = ratio
portable_coat(actor)
portable_whiskers(actor)
bpy.ops.wm.usd_export(
    filepath=str(target),
    selected_objects_only=True,
    export_subdivision="TESSELLATE",
    export_lights=False,
    export_curves=False,
    export_hair=False,
    export_cameras=False,
    convert_world_material=False,
    export_custom_properties=False,
    convert_orientation=True,
    export_global_forward_selection="NEGATIVE_Z",
    export_global_up_selection="Y",
    export_textures_mode="NEW",
    relative_paths=True,
    check_existing=False,
)
