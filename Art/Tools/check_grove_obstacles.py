"""Shape, placement and independence checks called by check_grove.py for 2E."""

import bpy
import numpy as np
from check_grove_forest import still, surface, world
from check_ottie import check, read_values
from grove_forest import CHART, WASH
from grove_ground import TRAIL
from grove_light import AIR
from grove_obstacles import (
    BIG_LOG,
    BOULDER,
    BRANCH,
    HAZARDS,
    JUMP,
    LIBRARY,
    LOG,
    OBSTACLES,
    OPENING,
    SIZES,
    SLIDE,
    TRUNK,
    WOOD,
    spots,
)
from mathutils import Vector


def shapes():
    """Measure every vertex of the three editable sources."""
    room = bpy.data.scenes[LIBRARY]
    # check_grove_boulder.py looks after the boulder and check_grove_big_log.py after the big log.
    names = {o.name for o in room.objects} - {BOULDER, *BIG_LOG.values()}
    check(names == set(OBSTACLES), "Obstacle sources")
    for name in OBSTACLES:
        ob = room.objects[name]
        mesh = ob.data
        check(still(ob) and not mesh.library and ob.asset_data, f"{name} source")
        check(
            WASH in mesh.color_attributes
            and CHART in mesh.uv_layers
            and all(m and m.name.startswith("Forest | ") for m in mesh.materials),
            f"Paint on {name}",
        )
        xyz = read_values(mesh.vertices, "co", 3)
        check(np.isfinite(xyz).all() and xyz[:, 2].min() < 0, f"{name} floats")
        size = np.array([*np.ptp(xyz, axis=0)[:2], xyz[:, 2].max()])
        check(np.allclose(ob["Above ground (m)"][:], size, atol=1e-3), "Recorded size")
        width, _, height = SIZES[name]
        check(
            abs(size[0] - width) < 0.002 and abs(size[2] - height) < 0.002,
            f"{name} measures {size}",
        )
        # Nothing reaches into the next lane.
        check(abs(xyz[:, 0]).max() <= 1.001, f"{name} is wider than its lane")
        print(f"{name}: {size.round(3)} m, {len(mesh.loop_triangles):,} triangles")
        if name == LOG:
            check(size[2] <= JUMP + 0.001, "Log above the jump limit")
        if name == TRUNK:
            check(size[2] > 2.2, "Trunk looks jumpable")
        if name == BRANCH:
            inside = abs(xyz[:, 0]) < OPENING[0] / 2
            low = xyz[inside, 2].min()
            check(low >= SLIDE, f"A leaf hangs at {low:.3f} m")
            stems = xyz[(xyz[:, 2] > 0) & (xyz[:, 2] < SLIDE), 0]
            gap = stems[stems > 0].min() - stems[stems < 0].max()
            check(gap >= OPENING[0], f"Opening only {gap:.3f} m wide")
            print(f"  Opening {gap:.3f} m wide and {low:.3f} m high")


def placed(where, rows):
    """Each copy stands alone in its lane and touches nothing but the soil."""
    group = bpy.data.collections[where]
    want = {name: (source, x, s) for name, source, x, s in rows}
    check({o.name for o in group.objects} == set(want), "Obstacle rows")
    ground = surface(bpy.data.collections[TRAIL].objects)
    for ob in group.objects:
        source, x, s = want[ob.name]
        check(
            ob.data == bpy.data.objects[source].data
            and still(ob)
            and [c.name for c in ob.users_collection] == [where]
            and np.allclose(
                ob.matrix_world,
                np.array([[1, 0, 0, x], [0, 1, 0, -s], [0, 0, 1, 0], [0, 0, 0, 1]]),
            ),
            f"Placement of {ob.name}",
        )
        xyz = world(ob)
        foot = xyz[xyz[:, 2] < -0.01]
        check(len(foot) > 0, f"{ob.name} has no footing")
        for p in foot:
            hit, *_ = ground.ray_cast(Vector((p[0], p[1], 5)), Vector((0, 0, -1)))
            check(hit and hit.z > p[2], f"Exposed footing on {ob.name}")
    count = len({s for *_, s in want.values()})
    print(f"{where}: {len(want)} separate copies in {count} rows, all grounded")


def moves(scene):
    """Move each copy alone. No sibling, source, ground or plant may follow."""
    objects = [o for o in scene.objects if o.type == "MESH"]
    objects += [bpy.data.objects[n] for n in OBSTACLES]
    for ob in bpy.data.collections[HAZARDS].objects:
        before = {o: o.matrix_world.copy() for o in objects}
        home = ob.location.copy()
        ob.location = (-home.x + 0.5, home.y - 3, 0)
        bpy.context.view_layer.update()
        moved = [o for o in objects if o.matrix_world != before[o]]
        check(moved == [ob], f"Moving {ob.name} also moved {moved}")
        ob.location = home
        bpy.context.view_layer.update()
    print("Moved every copy alone")


def cut_wood():
    (link,) = (
        bpy.data.materials[WOOD].node_tree.nodes["Material Output"].inputs[0].links
    )
    check(link.from_node.node_tree.name == AIR, "Air on the cut wood")


def obstacles(scene):
    cut_wood()
    shapes()
    check(not bpy.data.collections[HAZARDS].hide_render, "Hidden obstacles")
    placed(HAZARDS, spots())
    moves(scene)
