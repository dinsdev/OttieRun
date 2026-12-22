"""Library, contact and clearance checks called by check_grove.py for 2C."""

from collections import Counter
from itertools import product

import bpy
import numpy as np
from check_ottie import check, read_values
from grove_forest import (
    ASSETS,
    BARK,
    BEYOND,
    CHART,
    ENTRY,
    EXIT,
    FAMILIES,
    FELT,
    GLADE,
    HALL,
    HEADROOM,
    LIBRARY,
    ROOTS,
    VAULTS,
    WASH,
)
from grove_ground import SWATCH, TRAIL
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DOWN = Vector((0, 0, -1))
# Families that must stand in each dressed sample.
SAMPLES = {
    GLADE: {"Broadleaf", "Red cap", "Clover", "Daisy", "Bush", "Moss", "Fern"},
    HALL: {"Shade tree", "Root arch", "Root", "Blue bells", "Fern", "Moss", "Bush"},
}


def still(ob):
    return not (
        ob.parent
        or ob.modifiers
        or ob.constraints
        or ob.animation_data
        or ob.data.shape_keys
    )


def world(ob):
    mat = np.array(ob.matrix_world)
    return read_values(ob.data.vertices, "co", 3) @ mat[:3, :3].T + mat[:3, 3]


def surface(objects):
    points, faces, start = [], [], 0
    for ob in objects:
        points.append(world(ob))
        faces.append(
            read_values(ob.data.loop_triangles, "vertices", 3, np.int32) + start
        )
        start += len(points[-1])
    return BVHTree.FromPolygons(
        np.concatenate(points).tolist(), np.concatenate(faces).tolist()
    )


def library():
    """One finished mesh per asset, with a color wash, a chart and marked roots."""
    scene = bpy.data.scenes[LIBRARY]
    check({o.name for o in scene.objects} == set(ASSETS), "Library contents")
    roots = {}
    for name in ASSETS:
        ob = scene.objects[name]
        mesh = ob.data
        family = name.split(" | ")[0]
        check(
            ob.type == "MESH"
            and not mesh.library
            and still(ob)
            and ob.asset_data
            and [c.name for c in ob.users_collection] == [f"Source | {family}"],
            f"{name} is not an editable source",
        )
        check(
            np.allclose(ob.matrix_world.to_3x3(), np.eye(3)),
            f"Unapplied turn on {name}",
        )
        xyz = read_values(mesh.vertices, "co", 3)
        check(
            np.isfinite(xyz).all() and xyz[:, 2].min() < 0 < xyz[:, 2].max(),
            f"Origin of {name} is not at the ground",
        )
        size = [*np.ptp(xyz, axis=0)[:2], xyz[:, 2].max()]
        check(
            np.allclose(ob["Above ground (m)"][:], size, atol=0.006)
            and ob["Triangles"] == len(mesh.loop_triangles),
            f"Recorded size of {name}",
        )
        check(
            WASH in mesh.color_attributes
            and CHART in mesh.uv_layers
            and all(m and m.name.startswith("Forest | ") for m in mesh.materials),
            f"Paint on {name}",
        )
        index = ob.vertex_groups[ROOTS].index
        roots[mesh.name] = np.array(
            [any(g.group == index for g in v.groups) for v in mesh.vertices]
        )
        check(roots[mesh.name].any(), f"No marked roots on {name}")
    for name in (BARK, FELT):
        im = bpy.data.images[name]
        check(im.packed_file and im.size[:] == (SWATCH, SWATCH), f"Unpacked {name}")
    total = sum(scene.objects[n]["Triangles"] for n in ASSETS)
    print(f"{len(ASSETS)} sources in {len(FAMILIES)} families, {total:,} triangles")
    return roots


def copies(scene, roots):
    """Each plant is its own object, shares a source mesh and only turns about Z."""
    sources = {bpy.data.objects[n].data.name: n for n in ASSETS}
    plants, used, spots = {}, {}, set()
    for name in (GLADE, ENTRY, HALL, EXIT, BEYOND):
        group = bpy.data.collections[name]
        check(not group.hide_render, f"Hidden {name}")
        used[name] = Counter()
        for ob in group.objects:
            if ob.name.startswith("Cloud"):
                continue
            check(ob.data.name in sources, f"{ob.name} is not from the library")
            turn = ob.rotation_euler
            check(
                still(ob)
                and ob.visible_get()
                and not ob.hide_render
                and turn.x == turn.y == 0
                and ob.scale.x == ob.scale.y == ob.scale.z > 0,
                f"Placement of {ob.name}",
            )
            spot = tuple(round(v, 3) for v in ob.location)
            check(spot not in spots, f"Doubled plant {ob.name}")
            spots.add(spot)
            plants[ob] = sources[ob.data.name]
            used[name][plants[ob]] += 1
    missing = set(ASSETS) - set(plants.values())
    check(not missing, f"Unused assets: {missing}")
    for name, families in SAMPLES.items():
        found = {asset.split(" | ")[0] for asset in used[name]}
        check(families <= found, f"{name} lacks {families - found}")
        print(f"{name}: {sum(used[name].values())} plants, {len(used[name])} assets")
    check(len(roots) == len(sources), "Shared source mesh")
    placed = sum(len(ob.data.loop_triangles) for ob in plants)
    print(f"{len(plants)} linked copies, {placed:,} triangles placed")
    return plants


def seated(plants, roots, arches):
    """All marked root vertices end below the bank, or inside the arch they grow on."""
    ground = surface(bpy.data.collections[TRAIL].objects)
    perch = surface(arches)
    depth, count, outside = np.inf, 0, 0
    for ob in plants:
        bed = perch if ob.name.startswith("Clover on the arch") else ground
        for x, y, z in world(ob)[roots[ob.data.name]]:
            hit, *_ = bed.ray_cast(Vector((x, y, 40)), DOWN)
            if hit is None:
                # Some far canopies overhang the outside of the modeled hills.
                outside += 1
                continue
            check(hit.z >= z, f"Exposed root on {ob.name} by {z - hit.z:.3f} m")
            depth = min(depth, hit.z - z)
            count += 1
    check(outside == 0, f"{outside} roots beyond the ground")
    print(f"{count:,} root vertices embedded, shallowest {100 * depth:.1f} cm")


def clearance(plants, arches):
    """Measure the free corridor again from the vertices of every plant."""
    nearest, who, over = np.inf, None, np.inf
    for ob in plants:
        xyz = world(ob)
        low = xyz[xyz[:, 2] < HEADROOM]
        if len(low):
            # Nothing may sit across the trail, so the closest vertex decides.
            gap = abs(low[:, 0]).min()
            if gap < nearest:
                nearest, who = gap, ob.name
        if ob in arches:
            over = min(over, xyz[abs(xyz[:, 0]) < 3, 2].min())
    check(nearest > 3, f"{who} reaches the trail at {nearest:.3f} m")
    check(over > 4, f"An arch drops to {over:.2f} m over the trail")
    print(
        f"Nearest foliage {nearest:.3f} m from the center ({who}). "
        f"Arches clear the trail by {over:.2f} m"
    )


def landmarks(scene, plants, arches):
    """Caps, bells and curls clear the arches and one another."""
    names = [
        ob
        for ob, asset in plants.items()
        if asset.startswith(("Red cap", "Blue bells | Trio", "Fern | Curl"))
        and ob.users_collection[0].name != BEYOND
        and not ob.name.startswith("Fern")
    ]
    kinds = Counter(plants[ob].split(" | ")[0] for ob in names)
    check(
        kinds == {"Red cap": 8, "Blue bells": 6, "Fern": 6}, f"Landmark count: {kinds}"
    )
    shapes = {ob.name: surface([ob]) for ob in [*arches, *names]}
    for a, b in product(names, [*arches, *names]):
        if a is not b:
            check(
                not shapes[a.name].overlap(shapes[b.name]),
                f"{a.name} cuts through {b.name}",
            )
    print(f"{len(names)} landmarks clear the six arches and each other")


def independent(scene, plants):
    """Move one copy of a shared plant. Its siblings and source must stay put."""
    asset, n = Counter(plants.values()).most_common(1)[0]
    family = [ob for ob in plants if plants[ob] == asset] + [bpy.data.objects[asset]]
    before = [ob.matrix_world.copy() for ob in family]
    family[0].location.x += 0.5
    bpy.context.view_layer.update()
    after = [ob.matrix_world.copy() for ob in family]
    check(
        after[0] != before[0] and after[1:] == before[1:],
        "Moving one copy moved another",
    )
    family[0].location.x -= 0.5
    bpy.context.view_layer.update()
    print(f"Moved one of {n} copies of {asset} without moving the rest")


def forest(scene):
    roots = library()
    plants = copies(scene, roots)
    arches = [scene.objects[name] for name in VAULTS]
    check(
        [plants[ob].split(" | ")[0] for ob in arches] == ["Root arch"] * 6
        and all(ob.location.x == 0 for ob in arches),
        "Six arches over the trail",
    )
    seated(plants, roots, arches)
    clearance(plants, arches)
    landmarks(scene, plants, arches)
    independent(scene, plants)
