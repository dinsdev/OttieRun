"""Give the approved 2C grove its film materials, moss, sky and light in a draft."""

import sys
from math import radians, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_grove_forest import Bed, Plant, triangles
from check_grove_forest import surface, world
from check_ottie import read_values
from forest_film import CURLED, FIBRE, build_all
from forest_forms import UP, Clay, noise, unit
from grove import ACTOR, OTTIE
from grove_forest import BEYOND, EDGE, ENTRY, EXIT, GLADE, HALL, HEADROOM, LIBRARY, VAULTS
from grove_forest import SCENE as FOREST
from grove_ground import STEP, TILES, TINT, tile_name
from grove_light import AIR, BEAMS, CARPET, DRAFT, GRADE, INNER, OUTER, SCENE, SUNWARD, WORK
from ottie_coat import mix, rgb, soft

LIGHTS = "08 | Broad light"
SKY = "07 | Beyond the run"
# The stretch the camera can see closely during the 64 m run.
TUFTED = [s for s in TILES if -16 <= s <= 64]


def linear(hex_color, gain=1.0):
    return (*(rgb(hex_color) ** 2.2 * gain).tolist(), 1)


def air():
    """Cool blue-green haze with depth, warmer when looking toward the sun."""
    tree = bpy.data.node_groups[AIR]
    nodes, link = tree.nodes, tree.links.new
    falloff = next(n for n in nodes if n.type == "MAP_RANGE")
    falloff.interpolation_type = "SMOOTHSTEP"
    for name, value in (("From Min", 11), ("From Max", 112), ("To Max", 0.86)):
        falloff.inputs[name].default_value = value
    hue = next(n for n in nodes if n.type == "MIX_RGB")
    hue.name = hue.label = "Haze"
    hue.inputs[1].default_value = (0.34, 0.60, 0.42, 1)
    hue.inputs[2].default_value = (0.66, 0.96, 0.84, 1)
    tint = next(n for n in nodes if n.type == "EMISSION")
    ray = nodes.new("ShaderNodeNewGeometry")
    toward = nodes.new("ShaderNodeVectorMath")
    toward.operation = "DOT_PRODUCT"
    toward.inputs[1].default_value = -SUNWARD
    toward.name = toward.label = "Toward the sun"
    link(ray.outputs["Incoming"], toward.inputs[0])
    glow = nodes.new("ShaderNodeMapRange")
    glow.interpolation_type = "SMOOTHSTEP"
    glow.name = glow.label = "Sun glow"
    for name, value in (("From Min", 0.62), ("From Max", 1.0), ("To Max", 0.7)):
        glow.inputs[name].default_value = value
    link(toward.outputs["Value"], glow.inputs[0])
    warm = nodes.new("ShaderNodeMixRGB")
    warm.name = warm.label = "Warm haze"
    warm.inputs[2].default_value = (1.35, 1.12, 0.62, 1)
    link(glow.outputs[0], warm.inputs[0])
    link(hue.outputs[0], warm.inputs[1])
    link(warm.outputs[0], tint.inputs[0])


def sky(scene):
    """A clear blue morning, pale at the horizon and golden beside the sun."""
    world = scene.world
    world.name = "Film morning"
    tree = world.node_tree
    nodes, link = tree.nodes, tree.links.new
    fill = next(n for n in nodes if n.type == "MIX_RGB")
    fill.inputs[1].default_value = (0.98, 1.06, 1.12, 1)
    band = next(n for n in nodes if n.type == "VALTORGB")
    levels = band.color_ramp.elements
    for level, (at, color) in zip(
        levels,
        [
            (0.0, (0.62, 0.95, 1.02, 1)),
            (0.16, (0.30, 0.70, 1.12, 1)),
            (0.46, (0.055, 0.30, 0.92, 1)),
        ],
        strict=True,
    ):
        level.position, level.color = at, color
    direction = next(n for n in nodes if n.type == "NEW_GEOMETRY")
    toward = nodes.new("ShaderNodeVectorMath")
    toward.operation = "DOT_PRODUCT"
    toward.inputs[1].default_value = -SUNWARD
    link(direction.outputs["Incoming"], toward.inputs[0])
    halo = nodes.new("ShaderNodeMapRange")
    halo.interpolation_type = "SMOOTHSTEP"
    for name, value in (("From Min", 0.74), ("From Max", 1.0), ("To Max", 0.85)):
        halo.inputs[name].default_value = value
    link(toward.outputs["Value"], halo.inputs[0])
    warm = nodes.new("ShaderNodeMixRGB")
    warm.name = warm.label = "Halo"
    warm.inputs[2].default_value = (2.2, 1.75, 0.95, 1)
    link(halo.outputs[0], warm.inputs[0])
    link(band.outputs[0], warm.inputs[1])
    link(warm.outputs[0], fill.inputs[2])


def lights(scene):
    sun = bpy.data.objects["Morning sun"]
    sun.location = 18 * Vector(SUNWARD)
    sun.rotation_euler = Vector(SUNWARD).to_track_quat("Z", "Y").to_euler()
    sun.data.angle = radians(1.7)
    sun.data.energy = 6.0
    sun.data.color = (1, 0.85, 0.56)
    # Sky light on the shaded face of the first arch, still a painted accent.
    front = bpy.data.objects["Wash | 24 m"].data
    front.energy, front.size, front.color = 1500, 6, (1, 0.90, 0.60)
    # The sun now faces the camera, so a soft sky bounce lifts Ottie's back.
    for name, spot, power, size, color in [
        ("Bounce", (-0.9, 2.9, 2.6), 170, 2.2, (1, 0.88, 0.74)),
        ("Bounce.001", (1.6, 2.2, 1.4), 60, 2.0, (0.86, 0.93, 1)),
    ]:
        lamp = bpy.data.objects[name]
        lamp.location = spot
        aim = Vector((0, 0, 0.62)) - Vector(spot)
        lamp.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
        lamp.data.energy, lamp.data.size, lamp.data.color = power, size, color
        assert lamp.parent == bpy.data.objects[ACTOR]


def tunnel():
    """Golden pools on the trail, cool roots and warm light along their tops."""
    group = bpy.data.collections[LIGHTS]
    for ob in group.objects:
        if ob.name.startswith("Opening"):
            ob.data.energy, ob.data.color = 1900, (1, 0.74, 0.34)
        elif ob.name.startswith("Wash") and 26 < -ob.location.y < 60:
            ob.data.energy *= 1.15
            ob.data.color = (0.42, 0.78, 1)
    for s in (38.5, 45.0, 51.1, 56.9, 62.6):
        lamp = bpy.data.lights.new(f"Moss light | {s:g} m", "AREA")
        lamp.shape, lamp.size = "DISK", 1.6
        lamp.energy, lamp.color = 1050, (1, 0.84, 0.42)
        ob = bpy.data.objects.new(lamp.name, lamp)
        ob.location = (5.2, -s + 3.6, 10.2)
        aim = Vector((2.9, -s, 7.0)) - ob.location
        ob.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
        group.objects.link(ob)


def beams(scene):
    """Soft sheets of light along the sun's own direction, above every obstacle."""
    group = bpy.data.collections.new(BEAMS)
    scene.collection.children.link(group)
    mat = bpy.data.materials.new("Light | Sunbeam")
    tree = mat.node_tree
    tree.nodes.remove(tree.nodes["Principled BSDF"])
    dye = tree.nodes.new("ShaderNodeVertexColor")
    dye.layer_name = "Fade"
    ray = tree.nodes.new("ShaderNodeLightPath")
    seen = tree.nodes.new("ShaderNodeMath")
    seen.operation = "MULTIPLY"
    shine = tree.nodes.new("ShaderNodeEmission")
    shine.inputs[0].default_value = (1, 0.76, 0.36, 1)
    clear = tree.nodes.new("ShaderNodeBsdfTransparent")
    both = tree.nodes.new("ShaderNodeAddShader")
    link = tree.links.new
    link(dye.outputs["Color"], seen.inputs[0])
    link(ray.outputs["Is Camera Ray"], seen.inputs[1])
    link(seen.outputs[0], shine.inputs["Strength"])
    link(shine.outputs[0], both.inputs[0])
    link(clear.outputs[0], both.inputs[1])
    link(both.outputs[0], tree.nodes["Material Output"].inputs[0])
    rng = np.random.default_rng(12)
    down = -SUNWARD / SUNWARD[2]
    # Each cluster falls through one gap between the roots.
    for s in (35.6, 41.8, 48.1, 54.0, 59.8):
        for j in range(2):
            top = np.array([3.5 + 1.5 * j + rng.uniform(-0.25, 0.25), 0, 7.7])
            top[1] = -s - 1.3 + 0.5 * j
            long = top[2] - HEADROOM - 0.12
            wide = rng.uniform(0.75, 1.15)
            u, v = np.meshgrid(np.linspace(-1, 1, 49), np.linspace(0, 1, 25))
            xyz = top + v[..., None] * long * down
            xyz = xyz + u[..., None] * wide * (0.75 + 0.5 * v[..., None]) * [1, 0, 0]
            fade = (1 - u**2) ** 2 * soft(0, 0.45, v) * soft(1, 0.35, v)
            # Soft streaks, as if leaves above had split the light.
            a, b = rng.uniform(0, tau, 2)
            fade = fade * (0.62 + 0.24 * np.sin(7 * u + a) + 0.14 * np.sin(17 * u + b))
            fade = fade * rng.uniform(0.22, 0.30)
            index = np.arange(u.size).reshape(u.shape)
            quads = np.stack(
                (index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]), -1
            )
            name = f"Sunbeam | {s:g} m | {j + 1}"
            data = bpy.data.meshes.new(name)
            data.from_pydata(xyz.reshape(-1, 3), [], quads.reshape(-1, 4).tolist())
            layer = data.color_attributes.new("Fade", "FLOAT_COLOR", "POINT")
            value = np.repeat(fade.ravel()[:, None], 4, axis=1).astype(np.float32)
            layer.data.foreach_set("color", value.ravel())
            data.materials.append(mat)
            ob = bpy.data.objects.new(name, data)
            ob.visible_shadow = False
            group.objects.link(ob)


def thin(name, amount, boost, glow):
    """Let sunlight through from behind. The color deepens as it passes."""
    mat = bpy.data.materials[f"Forest | {name}"]
    tree = mat.node_tree
    surface = tree.nodes["Principled BSDF"]
    surface.inputs["Emission Strength"].default_value = glow
    dye = next(n for n in tree.nodes if n.type == "VERTEX_COLOR")
    through = tree.nodes.new("ShaderNodeBsdfTranslucent")
    through.name = through.label = "Sunlight through"
    warm = tree.nodes.new("ShaderNodeMixRGB")
    warm.blend_type = "MULTIPLY"
    warm.inputs[0].default_value = 1
    warm.inputs[2].default_value = (*boost, 1)
    tree.links.new(dye.outputs["Color"], warm.inputs[1])
    tree.links.new(warm.outputs[0], through.inputs["Color"])
    both = tree.nodes.new("ShaderNodeMixShader")
    both.name = both.label = "Thin"
    both.inputs[0].default_value = amount
    depth = next(n for n in tree.nodes if n.type == "GROUP")
    tree.links.new(surface.outputs[0], both.inputs[1])
    tree.links.new(through.outputs[0], both.inputs[2])
    tree.links.new(both.outputs[0], depth.inputs[0])


def materials():
    thin("Leaves", 0.52, (2.3, 1.95, 0.75), 0.11)
    thin("Moss pile", 0.36, (1.8, 1.6, 0.7), 0.08)
    thin("Petal", 0.42, (1.25, 1.20, 1.15), 0.14)
    thin("Lining", 0.40, (1.40, 1.15, 0.75), 0.22)
    thin("Flesh", 0.26, (1.45, 1.12, 0.72), 0.13)
    wool = Plant("Forest | Wool", "d8403c")
    wool.finish(wool.dye(), None, glow=0.04, roughness=0.95, specular=0.04, sheen=0.4)
    wool.surface.inputs["Sheen Tint"].default_value = (1, 0.55, 0.45, 1)
    thin("Wool", 0.35, (1.5, 1.6, 1.6), 0.22)
    cap = bpy.data.materials["Forest | Cap"].node_tree.nodes["Principled BSDF"]
    cap.inputs["Emission Strength"].default_value = 0.04
    bark = bpy.data.materials["Forest | Bark"].node_tree
    bark.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.04
    # Deeper grain, and a calmer moss print now that real sprigs cover it.
    bark.nodes["Grain height"].inputs[1].default_value = 0.085
    mixed = bark.nodes["Moss over bark"]
    print_ = mixed.inputs[2].links[0].from_socket
    calm = bark.nodes.new("ShaderNodeMixRGB")
    calm.name = calm.label = "Calm moss print"
    calm.inputs[0].default_value = 0.72
    calm.inputs[2].default_value = (0.5, 0.5, 0.5, 1)
    bark.links.new(print_, calm.inputs[1])
    bark.links.new(calm.outputs[0], mixed.inputs[2])
    cloud = bpy.data.materials.new("Cloud | Soft")
    tree = cloud.node_tree
    tree.nodes.remove(tree.nodes["Principled BSDF"])
    facing = tree.nodes.new("ShaderNodeNewGeometry")
    lit = tree.nodes.new("ShaderNodeVectorMath")
    lit.operation = "DOT_PRODUCT"
    # Broad painted light keeps the shape soft without a real volume.
    lit.inputs[1].default_value = unit(np.array([0.45, -0.1, 0.88]))
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    spread = tree.nodes.new("ShaderNodeMapRange")
    spread.inputs["From Min"].default_value = -1
    levels = ramp.color_ramp.elements
    levels[0].position, levels[0].color = 0.10, (0.42, 0.66, 0.98, 1)
    levels[1].position, levels[1].color = 0.82, (1.25, 1.20, 1.10, 1)
    levels.new(0.46).color = (0.84, 0.96, 1.08, 1)
    shine = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(facing.outputs["Normal"], lit.inputs[0])
    tree.links.new(lit.outputs["Value"], spread.inputs[0])
    tree.links.new(spread.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], shine.inputs[0])
    tree.links.new(shine.outputs[0], tree.nodes["Material Output"].inputs[0])
    cloud.diffuse_color = (1, 1, 1, 1)


def compact(data):
    """Keep one rounded normal per vertex. The file shrinks and shading holds."""
    loops = read_values(data.loops, "vertex_index", 1, np.int32).ravel()
    normals = np.zeros((len(data.vertices), 3), np.float32)
    normals[loops] = read_values(data.corner_normals, "vector", 3)
    data.attributes.remove(data.attributes["custom_normal"])
    free = data.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
    free.data.foreach_set("vector", (np.round(normals * 32) / 32).ravel())
    # Half a millimeter is far below anything the camera can see.
    xyz = read_values(data.vertices, "co", 3)
    data.vertices.foreach_set(
        "co", (np.round(xyz * 2048) / 2048).astype(np.float32).ravel()
    )
    data.update()


def swap():
    """Replace source meshes in place. Every linked copy keeps its position."""
    for name, (make, kind) in build_all().items():
        source = bpy.data.objects[name]
        old = source.data
        fresh = make(kind).make(f"{name} | film")
        users = [ob for ob in bpy.data.objects if ob.data == old]
        data = fresh.data
        compact(data)
        for ob in users:
            ob.data = data
        bpy.data.objects.remove(fresh)
        bpy.data.meshes.remove(old)
        data.name = name
        xyz = read_values(data.vertices, "co", 3)
        low, high = xyz.min(axis=0), xyz.max(axis=0)
        size = (*(high - low)[:2], high[2])
        source["Above ground (m)"] = [round(float(v), 2) for v in size]
        source["Triangles"] = triangles(data)
        print(f"{name:24} {source['Triangles']:>8,}  {len(users) - 1} copies")


def clouds(scene):
    group = bpy.data.collections[SKY]
    for ob in [o for o in group.objects if o.name.startswith("Cloud")]:
        data = ob.data
        bpy.data.objects.remove(ob)
        if not data.users:
            bpy.data.meshes.remove(data)
    rng = np.random.default_rng(77)
    for i, (x, s, z, k) in enumerate(
        [
            (-3.6, 62, 23.5, 1.9),
            (4.6, 78, 21.5, 1.15),
            (-7.0, 132, 25.0, 2.3),
            (5.0, 150, 21.0, 1.8),
        ]
    ):
        bpy.ops.object.select_all(action="DESELECT")
        parts = []
        for j in range(13):
            # One tall heap off center, then smaller puffs out to both ends.
            t = -1 + 2 * (j + rng.uniform(0.2, 0.8)) / 13
            r = (1.15 - 0.80 * abs(t - 0.12) ** 1.1) * rng.uniform(0.88, 1.06)
            spot = (t * 2.5, rng.uniform(-0.4, 0.4), 0.62 * r)
            bpy.ops.mesh.primitive_uv_sphere_add(
                segments=20, ring_count=12, radius=r * 0.72, location=spot
            )
            parts.append(bpy.context.object)
        for ob in parts:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        ob = bpy.context.object
        bpy.ops.object.transform_apply()
        for kind, values in [
            ("REMESH", {"mode": "VOXEL", "voxel_size": 0.09}),
            ("SMOOTH", {"iterations": 9, "factor": 0.6}),
        ]:
            mod = ob.modifiers.new(kind, kind)
            for key, value in values.items():
                setattr(mod, key, value)
        graph = bpy.context.evaluated_depsgraph_get()
        data = bpy.data.meshes.new_from_object(ob.evaluated_get(graph))
        co = read_values(data.vertices, "co", 3)
        # A flat, slightly lifted base like the approved studies.
        co[:, 2] = np.where(co[:, 2] < 0.1, 0.1 + (co[:, 2] - 0.1) * 0.25, co[:, 2])
        data.vertices.foreach_set("co", (co * k).astype(np.float32).ravel())
        data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), bool))
        data.materials.clear()
        data.materials.append(bpy.data.materials["Cloud | Soft"])
        data.name = f"Cloud {i + 1}"
        bpy.data.objects.remove(ob)
        new = bpy.data.objects.new(f"Cloud {i + 1}", data)
        new.location = (x, -s, z)
        new.visible_shadow = False
        group.objects.link(new)


def carpet(scene):
    """Moss sprigs, fallen leaves and twigs that sit on the real banks."""
    group = bpy.data.collections.new(CARPET)
    scene.collection.children.link(group)
    made = {}
    for start in TUFTED:
        kind = TILES[start]
        if kind not in made:
            made[kind] = tufts(scene.objects[tile_name(start)], kind, len(made))
        ob = bpy.data.objects.new(f"{start:03d} m | {kind} tufts", made[kind])
        ob.location = (0, -start, 0)
        group.objects.link(ob)


def tufts(tile, kind, seed):
    mesh = tile.data
    clay = Clay(700 + seed)
    rng = clay.rng
    xyz = read_values(mesh.vertices, "co", 3)
    tris = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
    tree = BVHTree.FromPolygons(xyz.tolist(), tris.tolist())
    dye = np.zeros((len(xyz), 3))
    loops = read_values(mesh.loops, "vertex_index", 1, np.int32).ravel()
    dye[loops] = read_values(mesh.color_attributes[TINT].data, "color_srgb", 4)[:, :3]

    def ground(x, y):
        at, up, tone = [], [], []
        for a, b in zip(x, y):
            p, n, i, _ = tree.ray_cast(Vector((a, b, 30)), Vector((0, 0, -1)))
            at.append(p)
            up.append(n)
            corner = tris[i]
            near = np.linalg.norm(xyz[corner] - np.array(p), axis=1).argmin()
            tone.append(dye[corner[near]])
        return np.array(at), np.array(up), np.array(tone)

    n = 22000
    side = rng.choice((-1, 1), n)
    reach = INNER + 0.12 + (OUTER - INNER) * rng.random(n) ** 1.8
    y = -STEP * rng.random(n)
    at, up, tone = ground(side * reach, y)
    clump = noise(at * [1, 1, 1], 5.5, 31)
    tall = noise(at, 1.7, 33)
    keep = clump + 0.5 * tall > -0.62
    at, up, tone, clump, tall = (v[keep] for v in (at, up, tone, clump, tall))
    n = len(at)
    size = rng.uniform(0.055, 0.115, n) * (1 + 0.35 * clump + 0.25 * tall)
    size = np.minimum(size, (abs(at[:, 0]) - INNER + 0.02) / 1.05)
    light = 1.02 + 0.20 * clump + rng.normal(0, 0.09, n)
    tone = np.clip(tone * light[:, None], 0, 1)
    tone = mix(tone, rgb("d6e25a"), 0.30 * soft(0.1, 0.9, clump))
    clay.leaves(
        at - up * 0.006,
        0.9 * up + 0.35 * UP + rng.normal(0, 0.42, (n, 3)),
        unit(np.cross(up, rng.normal(size=(n, 3)))),
        size,
        np.clip(tone * 0.60, 0, 1),
        np.clip(tone * 1.12, 0, 1),
        "Moss pile",
        FIBRE | {"width": (0.17, 0.20, 0.02)},
        normal=up,
    )

    # Fallen leaves gather low on the bank, where plants meet the ground.
    n = 150
    side = rng.choice((-1, 1), n)
    at, up, _ = ground(
        side * (3.24 + 1.9 * rng.random(n) ** 1.6), -0.2 - (STEP - 0.4) * rng.random(n)
    )
    colors = np.array(
        [rgb(c) for c in ("c98a3c", "a8662e", "dba848", "8f9a3c", "b5532c", "7d5a34")]
    )
    tone = colors[rng.integers(len(colors), size=n)] * rng.uniform(0.85, 1.1, (n, 1))
    clay.leaves(
        at + up * 0.045,
        rng.normal(0, 1, (n, 3)) * [1, 1, 0.12],
        up + rng.normal(0, 0.22, (n, 3)),
        rng.uniform(0.09, 0.17, n),
        tone * 0.8,
        np.clip(tone * 1.05, 0, 1),
        "Leaves",
        CURLED,
    )
    for _ in range(34):
        x = rng.choice((-1, 1)) * rng.uniform(3.35, 5.0)
        y = rng.uniform(-STEP + 0.6, -0.6)
        a, long = rng.uniform(0, tau), rng.uniform(0.18, 0.42)
        t = np.linspace(-0.5, 0.5, 4)
        xs = np.sign(x) * np.maximum(abs(x + np.cos(a) * long * t), 3.12)
        p, up, _ = ground(xs, y + np.sin(a) * long * t)
        p = p + up * 0.022 + rng.normal(0, 0.008, p.shape)
        r = np.array([0.013, 0.012, 0.009, 0.004])
        clay.tube(
            np.column_stack((p, r)),
            (rgb("4a3426"), rgb("96704c")),
            "Bark",
            count=8,
            sides=5,
            flutes=2,
            rooted=False,
        )
    # Thin roots rise out of the moss and dive back in.
    for _ in range(9):
        x = rng.choice((-1, 1)) * rng.uniform(3.7, 4.7)
        y = rng.uniform(-STEP + 1.4, -1.4)
        t = np.linspace(-1, 1, 7)
        long = rng.uniform(0.55, 1.05)
        xs = x + 0.10 * np.sin(3 * t + rng.uniform(0, tau)) - 0.20 * np.sign(x) * t
        p, up, _ = ground(xs, y + long * t)
        thick = rng.uniform(0.035, 0.065)
        p = p + up * (0.055 - 0.16 * t[:, None] ** 4)
        clay.tube(
            np.column_stack((p, thick * (1.1 - 0.5 * (t + 1) / 2))),
            (rgb("2c2a2c"), rgb("8d7054")),
            "Bark",
            count=26,
            sides=9,
            flutes=3,
            rough=0.12,
            rooted=False,
        )
    ob = clay.make(f"{kind} tufts")
    data = ob.data
    compact(data)
    bpy.data.objects.remove(ob)
    return data


def reseat(bed):
    """Fuller plants step back from the trail by the same rule as in 2C."""
    names = {ob.data: name for name, ob in bed.sources.items()}
    changed = set(build_all())
    moved = 0
    for name in (GLADE, ENTRY, HALL, EXIT, BEYOND):
        for ob in bpy.data.collections[name].objects:
            asset = names.get(ob.data)
            if asset not in changed or asset.startswith("Root arch"):
                continue
            turn = np.array(ob.matrix_world.to_3x3())
            shape = bed.shape[asset] @ turn.T
            foot = shape[bed.feet[asset]]
            x, y, z = ob.location
            for _ in range(6):
                low = shape[shape[:, 2] + z < HEADROOM + 0.05]
                near = (low[:, 0] * np.sign(x)).min() + abs(x) if len(low) else EDGE
                if near >= EDGE:
                    break
                x += np.sign(x) * (EDGE - near + 0.01)
                levels = [(bed.height(x + p[0], y + p[1]), p[2]) for p in foot]
                z = min(h - p - 0.02 for h, p in levels if h is not None)
            else:
                raise ValueError(f"No room for {ob.name}")
            moved += x != ob.location.x
            ob.location = (x, y, z)
    print(f"{moved} plants stepped back from the trail")


def untangle(scene):
    """Shift a landmark that now touches a root by the smallest clear step."""
    arches = [surface([scene.objects[name]]) for name in VAULTS]
    kinds = ("Red cap", "Blue bells | Trio", "Fern | Curl")
    data = {o.data: o.name for o in bpy.data.scenes[LIBRARY].objects}
    marks = [
        ob
        for ob in scene.objects
        if data.get(ob.data, "").startswith(kinds) and not ob.name.startswith("Fern")
    ]
    trees = {ob: surface([ob]) for ob in marks}
    steps = sorted(
        ((a / 10, b / 10) for a in range(7) for b in range(-10, 11)),
        key=lambda d: np.hypot(*d),
    )
    for ob in marks:
        home = ob.location.copy()
        for dx, ds in steps:
            ob.location = home + Vector((np.sign(home.x) * -dx, ds, -0.25 * dx))
            bpy.context.view_layer.update()
            shape = world(ob)
            low = shape[shape[:, 2] < HEADROOM, 0]
            if abs(low).min() < EDGE:
                continue
            trees[ob] = surface([ob])
            rest = [*arches, *(t for o, t in trees.items() if o is not ob)]
            if not any(trees[ob].overlap(t) for t in rest):
                break
        else:
            raise ValueError(f"No clear spot for {ob.name}")
        if dx or ds:
            print(f"{ob.name} shifted {dx:.1f} m inward and {ds:+.1f} m along")


def shade(scene):
    """A little out-of-frame foliage dapples the opening stretch of trail."""
    group = bpy.data.collections[GLADE]
    sources = {o.name: o for o in bpy.data.scenes[LIBRARY].objects}
    bed = Bed(sources)
    reseat(bed)
    for x, s, kind, scale, turn in [
        (8.0, 1.0, "Broad", 0.90, 0.9),
    ]:
        bed.put(group, f"Broadleaf | {kind}", x, s, yaw=turn, scale=scale)


def grade(scene):
    """A gentle glow on highlights, cooler shadows and warmer lights."""
    tree = scene.compositing_node_group = bpy.data.node_groups.new(
        GRADE, "CompositorNodeTree"
    )
    tree.interface.new_socket(
        name="Image", in_out="OUTPUT", socket_type="NodeSocketColor"
    )
    layers = tree.nodes.new("CompositorNodeRLayers")
    glow = tree.nodes.new("CompositorNodeGlare")
    for name, value in {
        "Type": "Bloom",
        "Quality": "High",
        "Threshold": 0.95,
        "Smoothness": 0.35,
        "Strength": 0.22,
        "Size": 0.55,
    }.items():
        glow.inputs[name].default_value = value
    glow.inputs["Tint"].default_value = (1, 0.90, 0.72, 1)
    tone = tree.nodes.new("CompositorNodeColorBalance")
    tone.inputs["Type"].default_value = "Offset/Power/Slope (ASC-CDL)"
    colors = {i.name: i for i in tone.inputs if i.type == "RGBA"}
    colors["Offset"].default_value = (-0.001, 0.001, 0.004, 1)
    colors["Power"].default_value = (1.01, 1.02, 1.03, 1)
    colors["Slope"].default_value = (1.12, 1.03, 0.88, 1)
    out = tree.nodes.new("NodeGroupOutput")
    tree.links.new(layers.outputs["Image"], glow.inputs["Image"])
    tree.links.new(glow.outputs["Image"], tone.inputs["Image"])
    tree.links.new(tone.outputs["Image"], out.inputs[0])
    for i, node in enumerate((layers, glow, tone, out)):
        node.location = (300 * i, 0)


def build():
    scene = bpy.context.scene
    if not bpy.app.background or not bpy.data.filepath or scene.name != FOREST:
        raise ValueError("Open the approved 2C grove in a fresh background session.")
    (lib,) = bpy.data.libraries
    if lib.is_missing or Path(bpy.path.abspath(lib.filepath)).resolve() != OTTIE:
        raise ValueError("Expected the neutral Ottie collection from Art/Characters.")
    lib.filepath = bpy.path.relpath(str(OTTIE))
    WORK.mkdir(parents=True, exist_ok=True)
    air()
    sky(scene)
    lights(scene)
    tunnel()
    beams(scene)
    materials()
    swap()
    clouds(scene)
    carpet(scene)
    shade(scene)
    untangle(scene)
    grade(scene)
    for mat in list(bpy.data.materials):
        if not mat.users and not mat.library:
            bpy.data.materials.remove(mat)
    scene.name = SCENE
    scene.cycles.max_bounces = 6
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 32
    scene.view_settings.exposure = 0
    bpy.context.window.scene = scene
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DRAFT), compress=True, relative_remap=True)


if __name__ == "__main__":
    build()
