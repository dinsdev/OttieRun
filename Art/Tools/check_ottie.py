"""Read-only Blender check for the unrigged, Z-up Ottie model.

Blender --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/check_ottie.py
"""

import sys
from collections import Counter
from itertools import pairwise, product
from math import isfinite, radians
from pathlib import Path
from zipfile import ZipFile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_turn(model):
    """Test the whole model pivot, restoring the neutral transform afterwards."""
    root = bpy.data.objects["Turn Ottie"]
    meshes = [obj for obj in model.all_objects if obj.type == "MESH"]
    check(all(m.parent == root for m in meshes), "A mesh is outside the turn control")
    groom = set(bpy.data.collections["Groom"].all_objects)
    curves = {obj for obj in model.all_objects if obj.type == "CURVES"}
    check(groom and groom == curves, "Ottie's curves must all be in Groom")
    for obj in groom:
        check(
            obj.parent in meshes and obj.parent == obj.data.surface,
            f"{obj.name} must follow its own surface",
        )
    initial = root.rotation_euler.copy()
    start = {obj: obj.matrix_world.copy() for obj in [*meshes, *groom]}
    try:
        for angle in range(0, 361, 15):
            root.rotation_euler.z = initial.z + radians(angle)
            bpy.context.view_layer.update()
            rotation = Matrix.Rotation(radians(angle), 4, "Z")
            for obj, matrix in start.items():
                expected = rotation @ matrix
                check(
                    np.allclose(expected, obj.matrix_world, atol=1e-5),
                    f"{obj.name} drifted at {angle} degrees",
                )
    finally:
        root.rotation_euler = initial
        bpy.context.view_layer.update()
    print(f"Complete turn verified for {len(start)} parts in 15 degree steps")
    return groom


def check_maps(surface):
    """Trace the active coat shader all the way to its packed color and relief."""

    def source(node, socket, expected):
        links = node.inputs[socket].links
        link = links[0] if links else None
        check(
            link
            and link.is_valid
            and link.from_node.type == expected
            and not link.from_node.mute
            and link.from_socket == link.from_node.outputs[0],
            f"{surface.name} needs {expected} feeding {socket}",
        )
        return link.from_node

    output = surface.active_material.node_tree.get_output_node("CYCLES")
    check(output, f"{surface.name} has no active Cycles output")
    shader = source(output, "Surface", "BSDF_PRINCIPLED")
    color = source(shader, "Base Color", "TEX_IMAGE").image
    basis = source(shader, "Normal", "NORMAL_MAP")
    normal = source(basis, "Color", "TEX_IMAGE").image
    check(
        color
        and normal
        and color.packed_file
        and normal.packed_file
        and color.colorspace_settings.name == "sRGB"
        and normal.colorspace_settings.is_data
        and basis.space == "TANGENT"
        and basis.inputs["Strength"].default_value > 0,
        f"{surface.name} needs packed albedo and tangent-space normals",
    )


def read_values(data, key, width, dtype=np.float32):
    values = np.empty((len(data), width), dtype=dtype)
    data.foreach_get(key, values.ravel())
    return values


def groom_bounds(obj, tree, unit):
    """Check every strand once, then give the orbit check just eight corners."""
    hair = obj.data
    # The sculpted coat has painted maps. Paws and lids carry color in the hair.
    if not hair.surface.active_material.name.startswith(("Mocha", "Walnut | lids")):
        check_maps(hair.surface)
    check(
        hair.surface_uv_map == hair.surface.data.uv_layers.active.name,
        f"{obj.name} has no matching surface UV map",
    )
    offsets = read_values(hair.curve_offset_data, "value", 1, np.int32).ravel()
    check(
        len(hair.curves) and (np.diff(offsets) == 4).all(),
        f"{obj.name} needs four points per strand",
    )

    def attribute(name, domain, key, width):
        layer = hair.attributes.get(name)
        check(layer and layer.domain == domain, f"{obj.name} needs {name} on {domain}")
        values = read_values(layer.data, key, width)
        check(np.isfinite(values).all(), f"{obj.name} has invalid {name}")
        return values

    uv = attribute("surface_uv_coordinate", "CURVE", "vector", 2)
    tint = attribute("Tint", "CURVE", "color", 4)
    normals = attribute("Coat Normal", "CURVE", "vector", 3)
    check(
        np.allclose(np.linalg.norm(normals, axis=1), 1, atol=1e-5),
        f"{obj.name} lacks unit coat normals",
    )
    check(
        0 <= uv.min() < uv.max() <= 1 and np.ptp(uv, axis=0).all(),
        f"{obj.name} has invalid root UVs",
    )
    check(0 <= tint.min() <= tint.max() <= 1, f"{obj.name} has invalid pigment")
    radius = attribute("radius", "POINT", "value", 1).reshape(-1, 4)
    check(
        radius.min() > 0 and (np.diff(radius, axis=1) < 0).all(),
        f"{obj.name} has nonpositive or untapered radii",
    )
    transform = np.asarray(obj.matrix_world)
    local = attribute("position", "POINT", "vector", 3)
    points = (local @ transform[:3, :3].T + transform[:3, 3]).reshape(-1, 4, 3)
    check(np.isfinite(points).all(), f"{obj.name} has invalid world coordinates")
    # Roots sit 0.3 mm inside the smooth surface. The nearest facet can be closer.
    for index, point in enumerate(points[:, 0].tolist()):
        hit, normal, _, distance = tree.find_nearest(point)
        if distance * unit > 0.00031 or (Vector(point) - hit).dot(normal) * unit > 1e-6:
            raise ValueError(
                f"{obj.name} root {index} detached ({distance * unit * 1000:.4f} mm)"
            )

    # Catmull-Rom cubic handles extend by at most a third of the largest step.
    # Include that envelope for both the centerline and the strand radius.
    pad = np.abs(np.diff(points, axis=1)).max(axis=(0, 1)) / 3
    pad += (4 / 3) * radius.max() * np.linalg.norm(transform[:3, :3], axis=1)
    low = points.min(axis=(0, 1)) - pad
    high = points.max(axis=(0, 1)) + pad
    return np.array(list(product(*zip(low, high))))


def whisker_bounds(obj, surfaces, unit):
    """Each long whisker starts in the muzzle and keeps clear of the glasses."""
    points = read_values(obj.data.position_data, "vector", 3)
    transform = np.asarray(obj.matrix_world)
    points = (points @ transform[:3, :3].T + transform[:3, 3]).reshape(-1, 11, 3)
    check(len(points) == 16 and np.isfinite(points).all(), "Expected 16 whiskers")
    frames = [t for n, t in surfaces.items() if n.startswith(("Orbit", "Temple"))]
    for i, line in enumerate(points):
        side = "R" if line[0, 0] < 0 else "L"
        hit, normal, _, gap = surfaces[f"Muzzle.{side}"].find_nearest(line[0])
        check(
            gap * unit < 0.003 and (Vector(line[0]) - hit).dot(normal) < 0,
            f"Whisker {i} is loose",
        )
        for a, b in pairwise(line):
            step = Vector(b - a)
            check(
                all(not t.ray_cast(a, step, step.length)[0] for t in frames),
                f"Whisker {i} crosses the glasses",
            )
    return np.array(
        list(product(*zip(points.min(axis=(0, 1)), points.max(axis=(0, 1)))))
    )


def inspect(obj, depsgraph):
    """Read the evaluated mesh without applying modifiers or modifying the source."""
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
    bm = bmesh.new()
    try:
        check(mesh.polygons and mesh.uv_layers.active, f"{obj.name} lacks faces or UVs")
        check(mesh.materials and all(mesh.materials), f"{obj.name} lacks a material")
        for layer in mesh.uv_layers:
            uv = read_values(layer.uv, "vector", 2)
            check(np.isfinite(uv).all(), f"{obj.name} has invalid UVs in {layer.name}")
            check(
                np.ptp(uv, axis=0).all(),
                f"{obj.name} has collapsed UVs in {layer.name}",
            )

        bm.from_mesh(mesh)
        check(
            all(e.is_manifold for e in bm.edges), f"{obj.name} has non-manifold edges"
        )
        check(all(e.is_contiguous for e in bm.edges), f"{obj.name} has mixed winding")
        # Test orientation in local space so mirrored object transforms are valid.
        volume = bm.calc_volume(signed=True)
        check(isfinite(volume) and volume > 0, f"{obj.name} signed volume is {volume}")
        check(
            evaluated.matrix_world.determinant() != 0,
            f"{obj.name} has a singular transform",
        )
        bm.transform(evaluated.matrix_world)
        xyz = np.array([v.co[:] for v in bm.verts])
        check(np.isfinite(xyz).all(), f"{obj.name} has invalid vertex positions")
        tree = BVHTree.FromBMesh(bm)
        bm.faces.ensure_lookup_table()
        pairs = [
            (i, j)
            for i, j in tree.overlap(tree)
            if i < j and not set(bm.faces[i].verts).intersection(bm.faces[j].verts)
        ]
        check(not pairs, f"{obj.name} has {len(pairs)} self-intersections")
        return xyz, len(mesh.loop_triangles), tree
    finally:
        bm.free()
        evaluated.to_mesh_clear()


def main():
    scene = bpy.context.scene
    units = scene.unit_settings
    check(units.system == "METRIC", "Scene needs metric units")
    missing = {
        p
        for p in bpy.utils.blend_paths(absolute=True, packed=False)
        if not Path(p).exists()
    }
    check(not missing, f"Missing external dependencies {sorted(missing)}")
    model = bpy.data.collections["Ottie"]
    for image in bpy.data.images:
        if image.source == "FILE":
            check(
                image.packed_file and min(image.size) > 0,
                f"Unpacked or empty texture {image.name}",
            )
    groom = check_turn(model)
    groups = {
        name: set(bpy.data.collections[name].all_objects)
        for name in ("Glasses", "Eyes")
    }
    trees = {name: {} for name in groups}
    graph = bpy.context.evaluated_depsgraph_get()
    points = []
    surfaces = {}
    triangles = 0
    for obj in model.all_objects:
        if obj.type != "MESH":
            continue
        check(obj.name in scene.objects, f"{obj.name} is outside the scene")
        memberships = [name for name, members in groups.items() if obj in members]
        coords, count, tree = inspect(obj, graph)
        surfaces[obj.name] = tree
        triangles += count
        points.append(coords)
        for name in memberships:
            trees[name][obj.name] = tree

    check(points, "Ottie has no meshes")
    xyz = np.concatenate(points) * units.scale_length
    check(xyz[:, 2].min() >= -0.0001, "Geometry extends below the ground plane")
    print(f"Ottie has {len(points)} evaluated meshes and {triangles:,} triangles")
    print("World bounds XYZ (m)", xyz.min(axis=0), "to", xyz.max(axis=0))
    print("Width, depth, height (m)", np.ptp(xyz, axis=0))
    # In the neutral stance the soles are the lowest points on either side of X=0.
    for side in (-1, 1):
        half = xyz[xyz[:, 0] * side > 0]
        check(len(half), f"No geometry on X side {side:+d}")
        lowest = half[half[:, 2].argmin()]
        print(f"Lowest point on X side {side:+d} (m)", lowest)
        check(abs(lowest[2]) <= 0.0001, "Foot contact exceeds 0.1 mm tolerance")

    boxes = [
        whisker_bounds(h, surfaces, units.scale_length)
        if h.name == "Whiskers"
        else groom_bounds(h, surfaces[h.parent.name], units.scale_length)
        for h in groom
    ]
    xyz = np.vstack((xyz, np.concatenate(boxes) * units.scale_length))
    check(xyz[:, 2].min() >= -0.0001, "Coat extends below the ground plane")
    print(
        f"Checked {sum(len(h.data.curves) for h in groom):,} strands on {len(groom)} surfaces"
    )
    print("Conservative bounds with fur (m)", xyz.min(axis=0), "to", xyz.max(axis=0))
    check(all(trees.values()), "Ottie needs meshes in both Glasses and Eyes")
    for frame, frame_tree in trees["Glasses"].items():
        for eye, eye_tree in trees["Eyes"].items():
            check(not frame_tree.overlap(eye_tree), f"{frame} intersects {eye}")
    for name in ("Orbit.L", "Orbit.R"):
        overlaps = [
            o for o, t in surfaces.items() if o != name and surfaces[name].overlap(t)
        ]
        print(f"{name} joins {sorted(overlaps)}")
        check(
            set(overlaps) == {"Keyhole bridge", "Temple." + name[-1]},
            f"{name} placement",
        )
    # Every sculpted detail should touch the main assembly through at least one part.
    reached = {"Ottie | continuous coat"}
    pending = list(reached)
    while pending:
        t = surfaces[pending.pop()]
        for name in surfaces.keys() - reached:
            if t.overlap(surfaces[name]):
                reached.add(name)
                pending.append(name)
    check(len(reached) == len(surfaces), f"Floating parts: {surfaces.keys() - reached}")
    cam = bpy.data.objects["Orbit"]
    xyz /= units.scale_length  # Camera transforms operate in scene units.
    initial = scene.frame_current
    max_extent = 0
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        transform = np.array(cam.matrix_world.inverted())[:2]
        for row in transform:
            coords = xyz @ row[:3] + row[3]
            max_extent = max(max_extent, abs(coords.min()), abs(coords.max()))
    scene.frame_set(initial)
    margin = 0.5 - max_extent / cam.data.ortho_scale
    print(f"Turntable border with fur at least {margin:.1%} of the frame")
    check(margin > 0.025, "Orbit too tight")
    print(
        f"Passed {len(trees['Glasses']) * len(trees['Eyes'])} frame and eye surface checks"
    )


def check_portable(path):
    """Read the exported package back and test its tapered triangles in world space."""
    check(
        bpy.app.background and not bpy.data.filepath, "Use a blank background session"
    )
    with ZipFile(path) as archive:
        check(archive.testzip() is None, "Corrupt USDZ member")
        maps = [name for name in archive.namelist() if name.endswith(".png")]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.usd_import(filepath=str(path), import_textures_mode="IMPORT_PACK")
    images = [img for img in bpy.data.images if img.packed_file and min(img.size) > 0]
    check(len(images) == len(maps) and images, "Some maps did not survive USDZ import")
    parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    tips = next(o for o in parts if o.name.startswith("Guard_hairs"))
    check(
        tips.active_material and tips.data.uv_layers.active,
        "Missing portable strand paint",
    )

    def geometry(obj):
        mesh = obj.data
        mesh.calc_loop_triangles()
        points = [obj.matrix_world @ v.co for v in mesh.vertices]
        triangles = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
        return BVHTree.FromPolygons(points, triangles.tolist(), all_triangles=True)

    tree = geometry(tips)
    count = len(tips.data.loop_triangles)
    check(count > 0, "Missing portable coat")
    # Look straight at each iris from the front. Nothing may cover it.
    solids = {o.name: geometry(o) for o in parts}
    irises = [o for o in parts if o.name.startswith("Iris")]
    check(len(irises) == 2, "Expected two portable irises")
    for obj in irises:
        points = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
        low, high = points.min(axis=0), points.max(axis=0)
        middle, reach = (low + high) / 2, (high - low) / 2
        seen = Counter()
        for u, v in product((-0.5, -0.25, 0, 0.25, 0.5), repeat=2):
            eye = Vector((middle[0] + u * reach[0], -5, middle[2] + v * reach[2]))
            hits = {
                name: hit[3]
                for name, solid in solids.items()
                if (hit := solid.ray_cast(eye, Vector((0, 1, 0))))[0]
            }
            seen[min(hits, key=hits.get)] += 1
        clear = sum(n for k, n in seen.items() if k.startswith(("Iris", "Catchlight")))
        check(clear >= 20, f"{obj.name} is covered: {dict(seen)}")
    contacts = set()
    protected = (
        "Orbit",
        "Keyhole",
        "Temple",
        "Hinge",
        "Iris",
        "Catchlight",
        "Sclera",
        "Nose",
        "Follicle",
        "Lower_lid",
        "Tear_line",
        "Incisor",
        "Smile",
    )
    for obj in parts:
        if obj == tips:
            continue
        hits = tree.overlap(geometry(obj))
        if obj.name.startswith(protected):
            check(not hits, f"Portable hairs cross {obj.name}")
        contacts.update(i for i, _ in hits)
    check(len(contacts) == count, f"Found {count - len(contacts)} loose portable hairs")
    print(
        f"Reimported {len(parts)} meshes and {len(images)} maps. All {count:,} tips touch the coat and clear the face details."
    )


if __name__ == "__main__":
    if "usdz" in sys.argv:
        root = Path(__file__).resolve().parents[2]
        check_portable(root / "Art/Characters/Ottie.usdz")
    else:
        main()
