"""Film light, thin materials and bank moss checks called by check_grove.py for 2D."""

import bpy
import numpy as np
from check_grove_forest import surface, world
from check_ottie import check
from grove_forest import HEADROOM
from grove_ground import TRAIL
from grove_light import AIR, BEAMS, CARPET, GRADE, INNER, SUNWARD
from grove_run import SCENE as ASSEMBLED
from mathutils import Vector

THIN = ("Leaves", "Moss pile", "Petal", "Lining", "Flesh", "Wool")


def light(scene):
    """One sun, ahead of Ottie and to screen left, for the whole trail."""
    suns = [o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN"]
    check(len(suns) == 1 and not suns[0].hide_render, "Expected one sun")
    toward = np.array(suns[0].matrix_world.to_3x3())[:, 2]
    check(np.allclose(toward, SUNWARD, atol=1e-4), f"Sun direction {toward}")
    check(toward[0] > 0 > toward[1], "Sun must stand ahead and to the left")
    tree = scene.compositing_node_group
    check(tree and tree.name == GRADE, "Missing film grade")
    check(
        {"CompositorNodeGlare", "CompositorNodeColorBalance"}
        <= {n.bl_idname for n in tree.nodes}
        and all(link.is_valid for link in tree.links),
        "Broken film grade",
    )
    check(not scene.camera.data.dof.use_dof, "Unexpected background blur")
    print(f"One sun, {np.degrees(np.arcsin(toward[2])):.0f} degrees high, with grade")


def paint():
    """Light passes through thin parts. Every plant still ends in the shared air."""
    for mat in bpy.data.materials:
        if not mat.name.startswith("Forest | "):
            continue
        (link,) = mat.node_tree.nodes["Material Output"].inputs["Surface"].links
        check(link.from_node.node_tree.name == AIR, f"Air on {mat.name}")
        feed = link.from_node.inputs[0].links[0].from_node
        thin = mat.name.removeprefix("Forest | ") in THIN
        check(thin == (feed.type == "MIX_SHADER"), f"Light through {mat.name}")
    print(f"{len(THIN)} thin materials pass sunlight")


def moss(scene):
    """Tufts and litter sit on the banks and never lean over the trail edge."""
    group = bpy.data.collections[CARPET]
    count = 8 if scene.name == ASSEMBLED else 6
    check(len(group.objects) == count and not group.hide_render, "Stretches of moss")
    ground = surface(bpy.data.collections[TRAIL].objects)
    nearest, high, low, total = np.inf, -np.inf, np.inf, 0
    rng = np.random.default_rng(5)
    for ob in group.objects:
        xyz = world(ob)
        nearest = min(nearest, abs(xyz[:, 0]).min())
        total += len(ob.data.loop_triangles)
        for x, y, z in xyz[rng.choice(len(xyz), 12000, replace=False)]:
            hit, *_ = ground.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)))
            if hit is None:
                # A few tips lean past the open end behind the start.
                check(y > 15.9, f"{ob.name} leaves the ground")
                continue
            high, low = max(high, z - hit.z), min(low, z - hit.z)
    check(nearest > INNER - 0.03, f"Moss reaches the trail at {nearest:.3f} m")
    # The ends of small roots dive into the bank on purpose.
    check(high < 0.40 and low > -0.45, f"Floating or sunken moss: {low}, {high}")
    print(
        f"{total:,} triangles of moss and litter, nearest {nearest:.3f} m from the "
        f"center, within {100 * high:.0f} cm of the bank, measured straight down"
    )


def beams():
    """Sunbeams follow the sun and fade out above the height of any obstacle."""
    group = bpy.data.collections[BEAMS]
    check(len(group.objects) == 10 and not group.hide_render, "Expected 10 sunbeams")
    low = np.inf
    for ob in group.objects:
        xyz = world(ob).reshape(25, 49, 3)
        way = xyz[-1, 24] - xyz[0, 24]
        check(
            np.allclose(way / np.linalg.norm(way), -SUNWARD, atol=1e-3),
            f"{ob.name} does not follow the sun",
        )
        low = min(low, xyz[..., 2].min())
    check(low > HEADROOM, f"A sunbeam drops to {low:.2f} m")
    print(f"{len(group.objects)} sunbeams follow the sun and end above {low:.2f} m")


def film(scene):
    light(scene)
    beams()
    paint()
    moss(scene)
