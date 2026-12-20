"""Read-only Blender check for the unrigged, Z-up Ottie model.

Blender --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/check_ottie.py
"""

from math import isfinite, radians
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_turn(model):
    """Test the whole model pivot, restoring the neutral transform afterwards."""
    root = bpy.data.objects["Turn Ottie"]
    meshes = [obj for obj in model.all_objects if obj.type == "MESH"]
    check(all(m.parent == root for m in meshes), "A mesh is outside the turn control")
    initial = root.rotation_euler.copy()
    start = {obj: obj.matrix_world.copy() for obj in meshes}
    try:
        for angle in range(0, 361, 15):
            root.rotation_euler.z = initial.z + radians(angle)
            bpy.context.view_layer.update()
            rotation = Matrix.Rotation(radians(angle), 4, "Z")
            for obj in meshes:
                expected = rotation @ start[obj]
                check(
                    np.allclose(expected, obj.matrix_world, atol=1e-5),
                    f"{obj.name} drifted at {angle} degrees",
                )
    finally:
        root.rotation_euler = initial
        bpy.context.view_layer.update()
    print("Complete turn verified in 15 degree steps")


def inspect(obj, depsgraph):
    """Read the evaluated mesh without applying modifiers or modifying the source."""
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=depsgraph)
    bm = bmesh.new()
    try:
        check(mesh.polygons and mesh.uv_layers.active, f"{obj.name} lacks faces or UVs")
        check(mesh.materials and all(mesh.materials), f"{obj.name} lacks a material")
        for layer in mesh.uv_layers:
            uv = np.empty((len(mesh.loops), 2), dtype=np.float32)
            layer.uv.foreach_get("vector", uv.ravel())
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
    check_turn(model)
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
    print(f"Minimum turntable border {margin:.1%} of the frame")
    check(margin > 0.025, "Orbit too tight")
    print(
        f"Passed {len(trees['Glasses']) * len(trees['Eyes'])} frame and eye surface checks"
    )


if __name__ == "__main__":
    main()
