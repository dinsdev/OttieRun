"""Make a Quick Look copy from Ottie's packed textures and a sparse outer coat."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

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
    mask = (rng.random(len(points)) < 0.12 + 0.16 * (lift > 0.007)) & (length > 0.007)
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


def portable_coat(actor):
    graph = bpy.context.evaluated_depsgraph_get()
    rng = np.random.default_rng(919)
    sampled = [
        sample_tips(obj, graph, rng) for obj in bpy.data.collections["Groom"].objects
    ]
    verts, normals, colors = map(np.concatenate, zip(*sampled))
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


assert bpy.app.background, "Export from a separate background session."
root = Path(__file__).resolve().parents[2]
target = root / (".work" if "draft" in sys.argv else "Art/Characters") / "Ottie.usdz"
(root / ".work").mkdir(exist_ok=True)
actor = bpy.data.collections["Ottie"]
for obj in bpy.context.scene.objects:
    obj.select_set(False)
for obj in actor.all_objects:
    if obj.type == "CURVES":
        continue
    obj.select_set(True)
    for mod in obj.modifiers:
        if mod.type == "SUBSURF":
            mod.levels = mod.render_levels = min(mod.render_levels, 1)
portable_coat(actor)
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
