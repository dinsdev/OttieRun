"""Check the boulder in the draft or the published grove, and that nothing else changed.

git cat-file --filters HEAD:Art/World/Grove.blend > .work/grove-10/Head.blend
Blender --factory-startup -b .work/grove-10/Grove.blend --python-exit-code 1 \
    -P Art/Tools/check_grove_boulder.py -- .work/grove-10/Head.blend

Without the second file it checks only the boulder. If .work/grove-10/Boulder.grove exists,
its three levels are checked too. Nothing is saved.
"""

import hashlib
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boulder_assets import STONE, R
from check_grove_light import paint
from check_ottie import check, read_values
from export_boulder_game import WORK
from forest_forms import spread
from grove import GROVE, OTTIE
from grove_forest import CHART, WASH
from grove_obstacles import BOULDER, GRANITE, HAZARDS, LIBRARY, OBSTACLES
from review_grove_boulder import unpack

NEW = {
    "objects": {BOULDER},
    "meshes": {BOULDER},
    "materials": {f"Forest | {STONE}"},
    "images": {GRANITE},
}
# The trunk's three levels. The boulder may not cost more.
TRUNK = (10045, 8446, 3314)
MOST = (8000, 3500, 900)
# Coarser levels cut a little more off the round, and stand far away.
SLACK = (0.003, 0.010, 0.016)
MIDDLE = np.array([0, 0, R])
KIND = {
    "FLOAT": ("value", 1, np.float32),
    "INT": ("value", 1, np.int32),
    "BOOLEAN": ("value", 1, bool),
    "FLOAT2": ("vector", 2, np.float32),
    "FLOAT_VECTOR": ("vector", 3, np.float32),
    "FLOAT_COLOR": ("color", 4, np.float32),
    "BYTE_COLOR": ("color", 4, np.float32),
    "INT16_2D": ("value", 2, np.int32),
    "INT32_2D": ("value", 2, np.int32),
    "INT8": ("value", 1, np.int32),
}


def digest(*parts):
    out = hashlib.sha256()
    for p in parts:
        out.update(p if isinstance(p, bytes) else repr(p).encode())
    return out.hexdigest()


def plain(value):
    """A property as text that does not depend on the session."""
    if hasattr(value, "name") and hasattr(value, "bl_rna"):
        return value.name
    if isinstance(value, float):
        return round(value, 6)
    if isinstance(value, (int, str, bool)) or value is None:
        return value
    try:
        return [plain(v) for v in value]
    except TypeError:
        return type(value).__name__


def settings(thing, skip=()):
    """Every plain setting of a block. Counters and session state are left out."""
    never = {
        "rna_type",
        "session_uid",
        "users",
        "is_evaluated",
        "tag",
        "select",
        "location_absolute",
        "dimensions",
    }
    never |= {
        "name_full",
        "library_weak_reference",
        "asset_data",
        "filepath",
        "filepath_raw",
        "show_expanded",
    }
    out = []
    for p in thing.bl_rna.properties:
        if (
            p.identifier in never
            or p.identifier in skip
            or p.identifier.startswith("is_")
        ):
            continue
        if p.type in {"BOOLEAN", "INT", "FLOAT", "STRING", "ENUM"}:
            out.append((p.identifier, plain(getattr(thing, p.identifier))))
        elif p.type == "POINTER" and hasattr(getattr(thing, p.identifier), "name"):
            out.append((p.identifier, getattr(thing, p.identifier).name))
    return out


def nodes(tree):
    """Nodes, their values and their links."""
    if tree is None:
        return None
    rows = []
    for n in tree.nodes:
        values = [
            plain(getattr(s, "default_value", None)) for s in (*n.inputs, *n.outputs)
        ]
        ramp = getattr(n, "color_ramp", None)
        stops = [(e.position, plain(e.color)) for e in ramp.elements] if ramp else None
        rows.append((settings(n), values, stops))
    links = [
        (
            a.from_node.name,
            a.from_socket.identifier,
            a.to_node.name,
            a.to_socket.identifier,
        )
        for a in tree.links
    ]
    return rows, links


def mesh_parts(mesh):
    """Points, faces, colors, charts, normals and materials, byte for byte."""
    parts = [len(mesh.vertices), len(mesh.edges), len(mesh.loops), len(mesh.polygons)]
    parts += [[m.name if m else None for m in mesh.materials]]
    for a in sorted(mesh.attributes, key=lambda a: a.name):
        if a.data_type not in KIND:
            raise ValueError(f"Cannot compare {a.data_type} on {mesh.name}")
        field, wide, dtype = KIND[a.data_type]
        value = np.empty(len(a.data) * wide, dtype)
        a.data.foreach_get(field, value)
        parts += [a.name, a.data_type, a.domain, value.tobytes()]
    corner = np.empty(len(mesh.loops) * 3, np.float32)
    mesh.corner_normals.foreach_get("vector", corner)
    parts.append(corner.tobytes())
    return parts


def snapshot():
    """One hash for everything the file itself holds, by kind and name."""
    out = {}
    for kind in (
        "objects",
        "meshes",
        "materials",
        "node_groups",
        "images",
        "lights",
        "cameras",
        "worlds",
        "actions",
    ):
        for block in getattr(bpy.data, kind):
            if block.library or block.name in NEW.get(kind, ()):
                continue
            if kind == "meshes":
                parts = mesh_parts(block)
            elif kind == "images":
                parts = [list(block.size), block.colorspace_settings.name]
                parts += [block.packed_file.data if block.packed_file else None]
            else:
                parts = [settings(block, skip=("active_material_index",))]
                parts.append(sorted((k, plain(block[k])) for k in block.keys()))
                tree = (
                    block
                    if kind == "node_groups"
                    else getattr(block, "node_tree", None)
                )
                parts.append(nodes(tree))
            if kind == "objects":
                parts.append([list(map(float, row)) for row in block.matrix_world])
                parts.append(
                    [
                        (type(m).__name__, settings(m))
                        for m in (*block.modifiers, *block.constraints)
                    ]
                )
                parts.append([g.name for g in block.vertex_groups])
            out[kind, block.name] = digest(*parts)
    for group in bpy.data.collections:
        if not group.library:
            children = sorted(c.name for c in group.children)
            out["collections", group.name] = digest(
                sorted(o.name for o in group.objects), children, group.hide_render
            )
    for scene in bpy.data.scenes:
        if scene.library:
            continue
        held = sorted(o.name for o in scene.collection.objects if o.name not in NEW["objects"])
        rows = [
            settings(v)
            for v in (scene, scene.render, scene.view_settings, scene.cycles)
        ]
        out["scenes", scene.name] = digest(
            held, rows, scene.world.name if scene.world else None
        )
    return out


def lowest(xyz, faces):
    """The least height of its middle over flat ground, however it is turned."""
    p = (xyz - MIDDLE)[np.unique(faces)]
    return (spread(4000, -1) @ p.T).max(axis=1).min()


def closed(way, faces):
    """Every edge joins exactly two faces that agree on which side is out."""
    _, spot = np.unique(np.round(way * 4096).astype(int), axis=0, return_inverse=True)
    t = spot.ravel()[faces]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    edges = Counter(zip(t.ravel(), np.roll(t, -1, 1).ravel()))
    return all(n == 1 and edges.get((b, a)) == 1 for (a, b), n in edges.items())


def greenery(points, faces, green):
    """Share of the ball that shows moss, and the outline's radii, from rays straight in."""
    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist())
    hits = 0
    ways = spread(6000, -1)
    for w in ways:
        spot, _, face, _ = tree.ray_cast(Vector(MIDDLE + 2 * w), Vector(-w))
        check(spot is not None, "A ray finds a hole in the boulder")
        hits += green[face]
    return hits / len(ways)


def boulder():
    room = bpy.data.scenes[LIBRARY]
    ob = room.objects[BOULDER]
    mesh = ob.data
    check(
        [s.name for s in ob.users_scene] == [LIBRARY],
        "The boulder belongs only in the library",
    )
    check(
        BOULDER not in bpy.data.collections[HAZARDS].objects,
        "The boulder stands on the trail",
    )
    check(mesh.name == BOULDER and not mesh.library and ob.asset_data, "Boulder source")
    check(
        not (ob.parent or ob.modifiers or ob.constraints or ob.animation_data),
        "Boulder must be plain",
    )
    check(
        np.allclose(np.array(ob.matrix_world)[:3, :3], np.eye(3))
        and ob.location.yz.length == 0,
        "Boulder is turned",
    )
    check(
        all(abs(ob.location.x - room.objects[n].location.x) > 2 for n in OBSTACLES),
        "Boulder overlaps a neighbor",
    )
    check(
        WASH in mesh.color_attributes and CHART in mesh.uv_layers,
        "Paint on the boulder",
    )
    names = [m.name for m in mesh.materials]
    check(
        set(names) == {f"Forest | {STONE}", "Forest | Moss pile"}, f"Materials {names}"
    )
    mesh.calc_loop_triangles()
    xyz = read_values(mesh.vertices, "co", 3)
    tris = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
    slot = read_values(mesh.loop_triangles, "material_index", 1, np.int32).ravel()
    rock = slot == names.index(f"Forest | {STONE}")
    check(np.isfinite(xyz).all(), "Broken points")
    far = np.linalg.norm(xyz - MIDDLE, axis=1)
    on = np.unique(tris[rock])
    check(
        0.78 < np.percentile(far[on], 95) <= R + 0.001 and far[on].max() <= R + 0.001,
        "Stone is not 1.6 m across",
    )
    check(far[on].min() > 0.75, f"A facet or crack sinks to {far[on].min():.3f} m")
    check(far.max() <= 0.83, f"Moss stands {far.max() - R:.3f} m out")
    check(closed(xyz, tris[rock]), "The stone has a hole")
    a, b, c = (xyz[tris[rock][:, i]] for i in range(3))
    check(
        ((np.cross(b - a, c - a) * (a - MIDDLE)).sum(axis=1) > 0).all(),
        "A stone face looks inward",
    )
    low = lowest(xyz, tris[rock])
    check(
        low >= R - 0.03,
        f"The stone floats {R - low:.3f} m over the ground at some turn",
    )
    cover = read_values(mesh.color_attributes[WASH].data, "color", 4)[:, 3]
    share = greenery(xyz, tris, ~rock | (cover[tris].mean(axis=1) > 0.5))
    check(0.15 < share < 0.26, f"Moss covers {share:.1%}")
    check(
        np.allclose(ob["Above ground (m)"][:2], np.ptp(xyz, axis=0)[:2], atol=1e-3),
        "Recorded size",
    )
    print(
        f"{BOULDER}: {np.ptp(xyz, axis=0).round(3)} m, lowest point {xyz[:, 2].min():.3f} m"
    )
    print(
        f"  Stone {far[on].min():.3f} to {far[on].max():.3f} m from its middle, half of it past {np.median(far[on]):.3f} m"
    )
    print(f"  Its middle stays {low:.3f} to {R:.2f} m over flat ground at every turn")
    print(f"  Moss reaches {far.max():.3f} m and covers {share:.1%}")
    print(f"  {len(tris):,} triangles, {rock.sum():,} of them stone, closed all around")


def linked():
    paths = {
        Path(p).resolve() for p in bpy.utils.blend_paths(absolute=True, packed=False)
    }
    check(paths == {OTTIE} and OTTIE.is_file(), f"External files: {paths}")
    (lib,) = bpy.data.libraries
    check(not lib.is_missing and lib.filepath.startswith("//"), "Broken link to Ottie")
    if Path(bpy.data.filepath).resolve() == GROVE:
        check(
            lib.filepath == "//../Characters/Ottie.blend", f"Link reads {lib.filepath}"
        )
    print(f"One linked library, {lib.filepath}, and no missing files")


def game(path):
    info, levels = unpack(path)
    check(
        [m["name"] for m in info["meshes"]] == ["Level 0", "Level 1", "Level 2"],
        "Levels",
    )
    check(
        info["name"] == "Boulder"
        and info["sheet"] == 3.2
        and len(info["under"]) == 65 * 65,
        "Header",
    )
    shares = []
    for k, (rows, faces) in enumerate(levels):
        p = rows["place"].astype(float)
        xyz = np.column_stack((-p[:, 0], -p[:, 2], p[:, 1]))
        far = np.linalg.norm(xyz - MIDDLE, axis=1)
        normal = rows["sky"][:, :3] / 127.5 - 1
        out = (xyz - MIDDLE) / far[:, None]
        # In Unity's axes, like the points.
        unity = np.column_stack((-out[:, 0], out[:, 2], -out[:, 1]))
        lean = (normal * unity).sum(axis=1)
        rock = rows["sun"][:, 3].astype(int) + rows["sky"][:, 3] >= 254
        leaf = (rows["sky"][:, 3] == 255) & (rows["chart"] == round(65535 / 4)).all(
            axis=1
        )
        stone = ~leaf[faces].any(axis=1)
        check(rock.all(), "Grain and moss must add up")
        check(np.allclose(np.linalg.norm(normal, axis=1), 1, atol=0.02), "Normals")
        check(
            lean[~leaf].min() > 0.75 and lean.min() > 0.15,
            f"A normal looks inward, {lean.min():.2f}",
        )
        check(closed(xyz, faces[stone]), f"Level {k} has a hole in its stone")
        check(
            len(faces) <= min(MOST[k], TRUNK[k]),
            f"Level {k} has {len(faces):,} triangles",
        )
        check(
            far.max() <= 0.83 and far[~leaf].max() <= R + SLACK[k],
            f"Level {k} is too big",
        )
        low = lowest(xyz, faces[stone])
        check(
            low >= R - 0.03 - SLACK[k],
            f"Level {k} floats {R - low:.3f} m over the ground",
        )
        green = rows["sky"][:, 3][faces].mean(axis=1) > 127
        shares.append(greenery(xyz, faces, green))
        chart = rows["chart"] / 65535 * 32 - 8
        print(
            f"Level {k}: {len(faces):,} triangles ({stone.sum():,} stone), {len(rows):,} points, "
            f"stone {far[~leaf].min():.3f} to {far[~leaf].max():.3f} m, lowest {low:.3f} m, moss {shares[-1]:.1%}, "
            f"open {rows['own'][:, 3].min()} to {rows['own'][:, 3].max()}, chart {chart.min():.2f} to {chart.max():.2f}"
        )
    check(
        max(shares) - min(shares) < 0.03,
        f"Moss changes between levels, {np.round(shares, 3)}",
    )
    under = np.array(info["under"]).reshape(65, 65)
    check(
        under.min() < 0.2
        and under[[0, -1]].min() == 1
        and under[:, [0, -1]].min() == 1,
        "Shade under the ball",
    )


def main():
    if not (bpy.app.background and bpy.data.filepath):
        raise ValueError(
            "Open the draft or the published grove in a fresh background session."
        )
    words = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    linked()
    boulder()
    paint()
    if (WORK / "Boulder.grove").is_file():
        game(WORK / "Boulder.grove")
    if words:
        now = snapshot()
        bpy.ops.wm.open_mainfile(filepath=str(Path(words[0]).resolve()), load_ui=False)
        before = snapshot()
        extra = sorted(set(now) - set(before))
        gone = sorted(set(before) - set(now))
        changed = sorted(k for k in now.keys() & before.keys() if now[k] != before[k])
        check(
            not (extra or gone or changed),
            f"New {extra[:9]}, gone {gone[:9]}, changed {changed[:9]}",
        )
        kinds = Counter(k for k, _ in now)
        print("Unchanged since HEAD:", ", ".join(f"{v} {k}" for k, v in kinds.items()))
    print("BOULDER OK")


if __name__ == "__main__":
    main()
