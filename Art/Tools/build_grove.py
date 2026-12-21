"""Build the Phase 2A composition study in a clean background session."""

import random
import sys
from math import cos, pi, radians, sin, tau
from pathlib import Path

import bpy
from mathutils import Color, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import (
    ACTOR,
    DOLLY,
    DRAFT,
    FOLLOW,
    FPS,
    GUIDES,
    LANES,
    LENGTH,
    OTTIE,
    ROAD,
    SIGHT,
    STOPS,
    frame,
)
from grove_forms import Forms, place, world

rng = random.Random(2102)
vary = rng.uniform


def air():
    """Use one distance cue on the block colors to keep the far opening legible."""
    tree = bpy.data.node_groups.new("Depth | Sunlit air", "ShaderNodeTree")
    for kind in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(
            name="Surface", in_out=kind, socket_type="NodeSocketShader"
        )

    def node(kind, x, y):
        n = tree.nodes.new(kind)
        n.location = (x, y)
        return n

    link = tree.links.new
    cam = node("ShaderNodeCameraData", -930, 280)
    falloff = node("ShaderNodeMapRange", -680, 280)
    falloff.interpolation_type = "SMOOTHSTEP"
    falloff.inputs["From Min"].default_value = 18
    falloff.inputs["From Max"].default_value = 128
    link(cam.outputs["View Z Depth"], falloff.inputs[0])
    camera = node("ShaderNodeLightPath", -680, -80)
    factor = node("ShaderNodeMath", -440, 280)
    factor.operation = "MULTIPLY"
    link(falloff.outputs[0], factor.inputs[0])
    link(camera.outputs["Is Camera Ray"], factor.inputs[1])
    hue = node("ShaderNodeMixRGB", -435, -40)
    hue.inputs[1].default_value = (0.11, 0.28, 0.36, 1)
    hue.inputs[2].default_value = (1.51, 1.75, 0.92, 1)
    link(falloff.outputs[0], hue.inputs[0])
    tint = node("ShaderNodeEmission", -220, -80)
    link(hue.outputs[0], tint.inputs[0])
    blend = node("ShaderNodeMixShader", 20, 180)
    link(factor.outputs[0], blend.inputs[0])
    link(node("NodeGroupInput", -220, 100).outputs[0], blend.inputs[1])
    link(tint.outputs[0], blend.inputs[2])
    link(blend.outputs[0], node("NodeGroupOutput", 250, 180).inputs[0])


def swatch(name, hex_color, glow=0.165):
    material = bpy.data.materials.new(name)
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    pigment = Color([((v + 0.055) / 1.055) ** 2.4 for v in rgb])
    pigment.s *= 0.955
    material.diffuse_color = (*pigment, 1)
    surface = material.node_tree.nodes["Principled BSDF"]
    inputs = surface.inputs
    inputs["Base Color"].default_value = material.diffuse_color
    inputs["Specular IOR Level"].default_value = 0.17
    inputs["Roughness"].default_value = 0.81
    inputs["Emission Color"].default_value = material.diffuse_color
    inputs["Emission Strength"].default_value = glow
    tree = material.node_tree
    depth = tree.nodes.new("ShaderNodeGroup")
    depth.node_tree = bpy.data.node_groups["Depth | Sunlit air"]
    depth.location = (420, 320)
    output = tree.nodes["Material Output"]
    output.location = (660, 320)
    tree.links.new(surface.outputs[0], depth.inputs[0])
    tree.links.new(depth.outputs[0], output.inputs[0])
    return material


def palette():
    air()
    # Flat swatches for judging the big masses from the chase camera.
    for name, color in {
        "Sun bark": "875340",
        "Root": "263e53",
        "Petrol": "1d5c67",
        "Moss": "6d9c40",
        "Jade": "137166",
        "Celadon": "46a67d",
        "Deep": "104753",
        "Mint": "82c866",
        "Leaf": "94c934",
        "Lime": "d4e543",
        "Lichen": "5e9c46",
        "Distant": "82b994",
        "Red": "ea3029",
        "Ivory": "fff1bd",
        "Butter": "ffc672",
        "Bell": "7977ec",
        "Pearl": "c7dfff",
        "Guide": "273469",
        "Band": "ffe459",
    }.items():
        swatch(name, color)
    swatch("Cloud", "fffefe", 2.5)
    swatch("Honey", "f6a23f", 0.215)
    swatch("Divider", "d2812b", 0.215)


def travel(scene, rig, guides):
    track = place(rig, DOLLY, (0, 0, 0))
    for s in (0, LENGTH):
        track.location.y = -s
        track.keyframe_insert("location", index=1, frame=frame(s))
    action = track.animation_data.action
    action.name = "Grove | 64 m in eight seconds"
    curve = action.layers[0].strips[0].channelbags[0].fcurves[0]
    for key in curve.keyframe_points:
        key.interpolation = "LINEAR"
    for name, s in STOPS.items():
        scene.timeline_markers.new(f"{s} m | {name.replace('-', ' ')}", frame=frame(s))
    # Only the neutral collection is linked. The empty carries the lane offset.
    with bpy.data.libraries.load(str(OTTIE), link=True) as (_, linked):
        linked.collections = ["Ottie"]
    actor = place(rig, ACTOR, (0, 0, 0), parent=track)
    actor.instance_type = "COLLECTION"
    actor.instance_collection = linked.collections[0]
    actor.lock_location = (False, True, True)
    actor.lock_scale = actor.lock_rotation = (True, True, True)
    data = bpy.data.cameras.new("Chase | 9 by 16")
    data.sensor_fit = "VERTICAL"
    data.sensor_height = 36
    data.lens = 30
    data.clip_end = 240
    data.passepartout_alpha = 1
    camera = place(rig, "Chase", (0, -5.3, 2.89), data, track)
    camera.rotation_euler = (radians(84.5), 0, pi)
    follow = camera.constraints.new("COPY_LOCATION")
    follow.name, follow.target = FOLLOW, actor
    follow.use_y = follow.use_z = False
    follow.influence = 0.625
    scene.camera = camera
    scene.frame_set(1)
    for lane, x in LANES.items():
        marker = Forms()
        marker.turn(
            (x, SIGHT, 0),
            [
                (0, 0.20, "Guide"),
                (0.60, 0.20, "Band"),
                (0.76, 0.20, "Guide"),
                (0.83, 0.20, "Guide"),
                (0.9, 0.15, "Guide"),
            ],
        )
        marker.make(guides, f"12 m | {lane}", (x, SIGHT, 0), track)
    guides.hide_render = True
    bpy.context.view_layer.layer_collection.children[guides.name].hide_viewport = True


def ground(group):
    # One planar strip with two temporary guide bands. No section joins or textures.
    xs = [-3, -1.035, -0.965, 0.965, 1.035, 3]
    data = bpy.data.meshes.new(ROAD)
    data.from_pydata(
        [(x, y, 0) for x in xs for y in (-185, 10)],
        [],
        [(i, i + 2, i + 3, i + 1) for i in range(0, 10, 2)],
    )
    for name in ("Honey", "Divider"):
        data.materials.append(bpy.data.materials[name])
    for i in (1, 3):
        data.polygons[i].material_index = 1
    place(group, ROAD, (0, 0, 0), data)
    base = bpy.data.meshes.new("Undergrowth")
    base.from_pydata(
        [(-40, -185, -0.16), (40, -185, -0.16), (40, 10, -0.16), (-40, 10, -0.16)],
        [],
        [(0, 1, 2, 3)],
    )
    base.materials.append(bpy.data.materials["Jade"])
    place(group, base.name, (0, 0, 0), base)


def verge(group, side, start, stop, cool):
    # Overlapping cushions outside the trail.
    f = Forms()
    low, mid, light = ("Deep", "Jade", "Celadon") if cool else ("Moss", "Leaf", "Lime")
    s = start
    while s < stop:
        r = vary(1.0, 1.9)
        height = vary(0.49, 1.06)
        f.ball(low, (side * (3.03 + r), s, -0.14), (r, 3.2, height))
        f.ball(mid, (side * (4.6 + r), s + 0.3, 0.1), (r * 1.6, 3, height * 1.6))
        for _ in range(4):
            a = vary(0.34, 0.74)
            f.ball(
                rng.choice([mid, mid, low, light]),
                (
                    side * (3.04 + a + vary(0, 0.9)),
                    s + vary(-1.2, 1.2),
                    vary(0, height * 0.58),
                ),
                (a, a * 1.25, a * vary(0.58, 1.06)),
            )
        s += vary(1.6, 2.8)
    f.make(
        group,
        f"Bank | {'Left' if side > 0 else 'Right'} | {start} m",
        (side * 3, start, 0),
    )


def tree(group, x, s, height, radius, lean, cool=False, far=False):
    f = Forms()
    bark = "Root" if cool else "Sun bark"
    if far:
        bark = "Distant"
        x = max(abs(x), 3.2 + radius * 1.4) * (1 if x > 0 else -1)
    f.sweep(
        bark,
        [
            (x, s, -0.9, radius * 1.4),
            (x, s, 1.3, radius),
            (x - 0.25 * lean, s + 0.45, 0.42 * height, 0.7 * radius),
            (x + 0.25 * lean, s, 0.71 * height, 0.56 * radius),
            (x + lean, s, height, radius * 0.36),
        ],
    )
    for sign in (-1, 1):
        reach = vary(1.8, 3.6) * sign
        f.sweep(
            bark,
            [
                (x, s, height * 0.5, radius * 0.48),
                (x + lean * 0.42 + reach * 0.68, s, height * 0.72, radius * 0.33),
                (x + lean + reach, s, height * 0.92, radius * 0.15),
            ],
        )
    dark, mid, bright = (
        ("Deep", "Jade", "Celadon") if cool else ("Lichen", "Leaf", "Lime")
    )
    if far:
        dark, mid, bright = "Distant", "Mint", "Lime"
    f.ball(mid, (x + lean, s, height), (3.65, 3, 2.24))
    for i in range(8):
        angle = i * tau / 8
        r = vary(1.1, 2.02)
        k = vary(-0.7, 0.8)
        f.ball(
            bright if k > 0.3 else mid if k > -0.4 else dark,
            (x + lean + 2.94 * cos(angle), s + 2.04 * sin(angle), height + k),
            (1.25 * r, r, 0.92 * r),
            vary(-0.4, 0.4),
        )
    f.make(group, f"Tree | {'Left' if x > 0 else 'Right'} | {s:g} m", (x, s, 0))


def toadstool(group, name, x, s, z, r, tilt):
    """One tilted silhouette, with broad cream discs to distinguish the sunny caps."""
    f = Forms()
    x0 = x - tilt * z * 0.35
    f.sweep(
        "Ivory",
        [
            (x0, s, 0, 0.37 * r),
            (x0 - tilt * r * 0.31, s, 0.31 * z, 0.215 * r),
            (x + tilt * r * 0.31, s, z * 0.79, 0.23 * r),
            (x, s, z + r * 0.22, 0.46 * r),
        ],
    )
    profile = [
        (0.09, 0.13, "Butter"),
        (-0.025, 0.59, "Butter"),
        (-0.075, 0.88, "Butter"),
        (-0.02, 0.98, "Red"),
        (0.05, 1.0, "Red"),
        (0.15, 0.96, "Red"),
        (0.45, 0.70, "Red"),
        (0.70, 0.52, "Red"),
        (0.87, 0.32, "Red"),
        (0.94, 0.16, "Red"),
        (0.95, 0.04, "Red"),
    ]
    first = len(f.points)
    f.turn((x, s, z), [(h * r, w * r, c) for h, w, c in profile], tilt)
    for count, h, w, offset in [
        (10, 0.29, 0.818, 0),
        (7, 0.62, 0.557, 0.42),
        (4, 0.86, 0.289, 0),
    ]:
        for j in range(count):
            a = j * tau / count + offset
            dx = w * r * cos(a)
            b = r * vary(0.074, 0.116)
            f.ball(
                "Ivory",
                (
                    x + cos(tilt) * dx + sin(tilt) * h * r,
                    s + w * r * sin(a),
                    z - sin(tilt) * dx + cos(tilt) * h * r,
                ),
                (b, b, b),
            )
    # Tip each rim a little higher at the near side.
    pivot = world((x, s, z))
    roll = Matrix.Rotation(0.22 if x > 0 else 0.14, 3, "X")
    for i in range(first, len(f.points)):
        f.points[i] = pivot + roll @ (f.points[i] - pivot)
    f.make(group, name, (x0, s, 0))


def bells(group, name, side, s, size, inset=0):
    f = Forms()
    for i, scale in enumerate((1.0, 0.7, 0.46)):
        x = side * (3.85 + i * 0.18)
        d = s + (0, 1.6, -0.8)[i]
        r = size * scale
        z = 0.65 + 2.94 * r
        f.sweep(
            "Pearl",
            [
                (side * 4.8, d, 0.35, 0.076 * r),
                (side * 4.47, d, 0.6 * z, 0.053 * r),
                (x + 0.54 * side * r, d, z + 0.51 * r, 0.04 * r),
                (x + 0.16 * side * r, d, z + 0.62 * r, 0.04 * r),
                (x, d, z, 0.045 * r),
            ],
            sides=10,
        )
        f.turn(
            (x, d, z),
            [
                (-0.43 * r, 0.07 * r, "Ivory"),
                (-0.55 * r, 0.59 * r, "Pearl"),
                (-0.46 * r, 0.59 * r, "Bell"),
                (-0.23 * r, 0.39 * r, "Bell"),
                (0.10 * r, 0.29 * r, "Bell"),
                (0.22 * r, 0.17 * r, "Bell"),
                (0.25 * r, 0.04 * r, "Bell"),
            ],
            -0.13 * side,
        )
    obj = f.make(group, name, (side * 4.8, s, 0))
    obj.location.x -= side * inset


def curl(group, name, side, s, size):
    f = Forms()
    knots = [
        (side * 4.32, s, 0, 0.11 * size),
        (side * 4.36, s, 1.37 * size, 0.085 * size),
    ]
    for i in range(15):
        a = i * 0.58
        r = (0.61 - 0.036 * i) * size
        knots.append(
            (
                side * (3.75 + r * cos(a)),
                s,
                size * 2.1 + r * sin(a),
                size * (0.102 - 0.003 * i),
            )
        )
    f.sweep("Mint", knots, sides=12)
    f.make(group, name, (side * 4.32, s, 0))


def vault(group, name, s, h, hand, skew):
    """One weight-bearing curve, its green crown and a crossing root."""
    f = Forms()
    wood = "Root" if hand == 1 else "Petrol"
    path = [
        (6.25, -2.3, -1, 2.3),
        (5.53, -1.65, 2.35, 1.83),
        (4.73, -1.42, h * 0.61, 1.57),
        (2.51 + skew, -0.49, h * 0.89, 1.44),
        (skew - 0.96, 0.76, h, 1.42),
        (-3.52, 1.49, h * 0.93, 1.38),
        (-5.25, 1.42, h * 0.53, 1.33),
        (-6.15, 2.15, 0, 2.24),
    ]
    if s < 34:
        path[2:5] = [
            (4.66, -2.05, 4.02, 1.40),
            (2.33, -1.45, 5.64, 1.21),
            (-1.65, 0.25, 7.34, 1.36),
        ]
    f.sweep(wood, [(x * hand, s + d, z, r) for x, d, z, r in path], 1.34, sides=24)
    moss = "Moss" if s < 34 else "Jade"
    f.sweep(
        moss,
        [(x * hand, s + d - 1.39, z + 0.84, r * 0.64) for x, d, z, r in path],
        1.28,
        sides=24,
    )
    f.sweep(
        "Root" if s < 34 or hand == -1 else "Petrol",
        [
            (-6.5 * hand, s - 1.2, -0.8, 2.1),
            (-5.66 * hand, s - 0.4, 2.45, 1.6),
            (-4.4 * hand, s - 1.2, h * 0.64, 1.22),
            (-2.35 * hand, s - 1.5, h * 0.87, 0.93),
            (-0.88 * hand, s - 0.82, h + 1.09, 0.66),
            (2.1 * hand, s + 2.2, h + 1.60, 0.45),
            (6.3 * hand, s + 3.6, h * 0.71, 0.52),
        ],
        1.35,
    )
    f.sweep(
        "Celadon" if s > 34 else "Leaf",
        [
            (-5.77 * hand, s - 1.25, 1.1, 0.74),
            (-5.08 * hand, s - 2.03, h * 0.61, 0.56),
            (-2.72 * hand, s - 2.3, h * 0.89, 0.5),
            (-0.87 * hand, s - 1.56, h + 1.17, 0.38),
            (0.32 * hand, s - 0.25, h + 1.64, 0.23),
        ],
    )
    # A second, thinner rib peels away from the underside, then rejoins it.
    f.sweep(
        "Petrol" if hand > 0 else "Root",
        [
            (5.68 * hand, s - 2.61, 0.18, 1.56),
            (4.65 * hand, s - 2.74, h * 0.43, 0.87),
            (3.32 * hand, s - 2.51, h * 0.65, 0.71),
            (0.86 * hand, s - 2.06, h * 0.81, 0.73),
            (-2.92 * hand, s - 0.74, h * 0.95, 0.55),
            (-5.4 * hand, s + 1.11, h * 0.53, 0.32),
        ],
        depth=1.4,
        sides=24,
    )
    if s < 34:
        # Let the bells and the cap sit in the opening, ahead of the two feet.
        for v in f.points:
            v.y -= max(0, min(1, -v.x / 3)) * 3.2
            v.x += max(0, min(1, v.x / 3)) * 0.65
            v.y += 1.32 * max(0, min(1, (v.z - 4.01) / 1.81))
    if s > 61:
        for v in f.points:
            v.z += 0.27 * min(1, v.z / 5) * max(0, min(1, v.x / 2.4))
    f.make(group, name, (0, s, 0))


def landscape(scene):
    road = section(scene, "02 | Trail")
    glade = section(scene, "03 | Strawberry Glade")
    entry = section(scene, "04 | Into the shade")
    hall = section(scene, "05 | Root Cathedral")
    exit_group = section(scene, "06 | Back into daylight")
    beyond = section(scene, "07 | Beyond the run")
    ground(road)
    for side in (1, -1):
        for group, start, end, cool in [
            (glade, -7, 24, False),
            (entry, 24, 36, True),
            (hall, 36, 58, True),
            (exit_group, 58, 65, True),
            (exit_group, 65, 85, False),
            (beyond, 85, 137, False),
        ]:
            verge(group, side, start, end, cool)
    # The clearings are asymmetric. The same cap pair and blue bells stay in
    # place as the dolly passes from the sun through the mouth of the tunnel.
    toadstool(glade, "Glade | Parasol", 4.12, 10.15, 5.83, 3.27, -0.16)
    toadstool(glade, "Glade | Companion", -5.26, 14.03, 3.51, 2.12, 0.15)
    toadstool(entry, "Last red | Parasol", -4.47, 30.38, 4.02, 2.16, 0.18)
    toadstool(entry, "Last red | Button", -4.07, 32.81, 1.84, 0.98, -0.15)
    bells(entry, "First bells", 1, 34.17, 1.22, 0.14)
    curl(entry, "First curl", 1, 34.75, 0.83)
    for s, h, direction, offset, name in [
        (32.7, 7.11, 1, -0.48, "Entrance"),
        (38.53, 7.93, -1, 0.92, "West root"),
        (45.0, 8.45, 1, -0.92, "Crossing"),
        (51.1, 8.26, -1, -0.42, "East root"),
        (56.9, 7.35, 1, 0.07, "Last bend"),
        (62.57, 7.32, -1, -0.65, "Final arch"),
    ]:
        vault(hall, name, s, h, direction, offset)
    # Stagger the bell groups between root feet so their stems stay visible.
    for side, s, size, inset, fern in [
        (-1, 41.1, 1.00, 0.26, 42.02),
        (1, 47.0, 1.10, 0.21, 47.89),
        (-1, 52.5, 1.25, 0.13, 53.38),
        (1, 58.1, 0.74, 0.10, 59.85),
    ]:
        bells(hall, f"Bells | {s:g} m", side, s, size, inset)
        curl(hall, f"Curl | {fern:g} m", side, fern, size * 0.92)
    bells(exit_group, "Last bells", -1, 64.97, 1.29)
    curl(exit_group, "Last curl", -1, 65.17, 0.94)
    toadstool(exit_group, "Daylight | Parasol", 4.08, 73.63, 4.46, 2.63, -0.175)
    toadstool(exit_group, "Daylight | Twins", -4.96, 77.25, 2.84, 1.79, 0.14)
    toadstool(exit_group, "Daylight | Little twin", -4.05, 82.4, 1.85, 0.94, -0.06)
    for x, s, h, r, lean in [
        (7.76, 12.5, 12.5, 0.88, -0.74),
        (-6.75, 9, 9.5, 1.05, 0.73),
        (-7.4, 30.5, 11.9, 1.18, 0.57),
        (7.9, 32.2, 11.7, 1.26, -1.47),
        (8.76, 83.9, 9.25, 1.12, -0.03),
        (-7.55, 71.8, 9.51, 0.97, 0.72),
        (8.55, 11.6, 11.12, 1.2, -1.27),
        (-8.4, 13, 12.1, 1.34, 1.3),
        (9.11, 21.4, 9.47, 1.05, -0.8),
        (-8.7, 23.2, 10.75, 1.11, -0.64),
        (9.86, 26.2, 14.9, 1.5, -1.2),
        (-11.4, 27.8, 16.6, 1.51, 1.19),
        (10.75, 69.4, 11.33, 1.3, 0.05),
        (-8.97, 74.2, 10.69, 1.25, -1.35),
        (7.72, 81.61, 8.66, 1.19, 0.89),
        (-9.9, 83.6, 13.9, 1.05, 2.02),
    ]:
        tree(glade if s < 30 else entry if s < 35 else exit_group, x, s, h, r, lean)
    for side in (1, -1):
        for s in (36, 40, 46, 51, 58, 62):
            tree(
                hall,
                side * vary(8.2, 9.1),
                s,
                vary(6.4, 9.2),
                vary(1.2, 1.7),
                -side * vary(0.2, 1.4),
                cool=True,
            )
        for s in range(89, 132, 8):
            tree(
                beyond,
                side * vary(6.2, 10.4),
                s,
                vary(7, 14),
                vary(0.9, 1.6),
                side * vary(-1.5, 2),
                far=True,
            )
        for s in range(9, 121, 10):
            tree(
                beyond,
                side * vary(13, 19),
                s,
                vary(10, 18),
                2.2,
                side * vary(-3, 3),
                far=True,
            )
    f = Forms()
    f.ball("Jade", (-4.96, 65.13, 0.45), (1.92, 3.18, 1.44))
    f.ball("Deep", (-4.37, 63.99, 0.65), (1.37, 2.82, 1.13))
    f.ball("Moss", (5.02, 70.53, 0.45), (1.98, 3.16, 1.1))
    f.make(exit_group, "Last shaded banks", (0, 65, 0))
    f = Forms()
    for x in range(-24, 25, 4):
        f.ball("Distant", (x, vary(168, 176), 0.55), (6.8, 6, vary(1.5, 5.7)))
    f.make(beyond, "Distant clearing", (0, 172, 0))
    for side in (1, -1):
        verge(beyond, side, 137, 174, False)
        for s in (135, 145, 155, 165):
            tree(
                beyond,
                side * vary(6.1, 11.2),
                s,
                vary(6.5, 14.5),
                vary(1.7, 2.7),
                -side * vary(0.4, 1.8),
                far=True,
            )
    for x, s, z, k in [
        (-1.97, 39.9, 14.13, 1.39),
        (2.76, 42, 12.8, 0.69),
        (-2.9, 99, 11.8, 1.25),
        (6.16, 102, 10.3, 0.81),
    ]:
        cloud = Forms()
        for i, h, r in [(-1.05, 0, 0.82), (0.11, 0.33, 1.14), (1.36, 0, 0.57)]:
            cloud.ball(
                "Cloud", (x + i * k, s, z + h * k), (k * r * 1.5, k, k * r * 0.78)
            )
        cloud.make(beyond, "Cloud", (x, s, z))


def light(scene, group):
    sky = scene.world = bpy.data.worlds.new("Morning")
    nodes, links = sky.node_tree.nodes, sky.node_tree.links
    background = nodes["Background"]
    mix = nodes.new("ShaderNodeMixRGB")
    mix.location = (-260, 200)
    mix.inputs[1].default_value = (0.46, 0.64, 0.9, 1)
    direction = nodes.new("ShaderNodeNewGeometry")
    direction.location = (-1160, -150)
    up = nodes.new("ShaderNodeVectorMath")
    up.operation = "DOT_PRODUCT"
    up.inputs[1].default_value = (0, 0, -1)
    up.location = (-950, -150)
    links.new(direction.outputs["Incoming"], up.inputs[0])
    band = nodes.new("ShaderNodeValToRGB")
    band.location = (-700, -220)
    levels = band.color_ramp.elements
    levels[0].color = (1.74, 2.32, 0.74, 1)
    levels[1].position = 0.38
    levels[1].color = (0.029, 0.385, 1.43, 1)
    levels.new(0.142).color = (0.19, 0.9, 2.1, 1)
    links.new(up.outputs[1], band.inputs[0])
    links.new(band.outputs[0], mix.inputs[2])
    ray = nodes.new("ShaderNodeLightPath")
    ray.location = (-520, 200)
    links.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(mix.outputs[0], background.inputs["Color"])
    sun = bpy.data.lights.new("Morning sun", "SUN")
    sun.energy = 5.45
    sun.angle = radians(8)
    sun.color = (1, 0.9, 0.63)
    key = place(group, sun.name, (5.8, 2.86, 14), sun)
    key.rotation_euler = (-key.location).to_track_quat("-Z", "Y").to_euler()
    for s, offset in ((30.9, -1), (38, 1), (46.2, -1), (53, 0)):
        ray = bpy.data.lights.new("Opening", "SPOT")
        ray.energy = 2790
        ray.color = (1, 0.81, 0.44)
        ray.spot_size = radians(40)
        ray.spot_blend = 0.81
        ray.shadow_soft_size = 0.25
        obj = place(group, ray.name, (2.18, s - 1, 4.67), ray)
        obj.rotation_euler = (
            (world((offset, s + 3, 0)) - obj.location)
            .to_track_quat("-Z", "Y")
            .to_euler()
        )
    exit_light = bpy.data.lights.new("Daylight", "SPOT")
    exit_light.spot_size = radians(34)
    exit_light.spot_blend = 1
    exit_light.energy = 3100
    exit_light.shadow_soft_size = 0.51
    exit_light.color = (1, 0.77, 0.37)
    spill = place(group, exit_light.name, (-0.8, 65.8, 4.4), exit_light)
    spill.rotation_euler = (
        (world((0.25, 60.2, 0)) - spill.location).to_track_quat("-Z", "Y").to_euler()
    )
    # A pair of soft fills follows only the linked scale reference.
    for x, d, h, power, tint in [
        (-1.3, -1.8, 2.8, 136, (1, 0.86, 0.72)),
        (1.2, 1.15, 2.53, 154, (1, 0.91, 0.63)),
    ]:
        lamp = bpy.data.lights.new("Bounce", "AREA")
        lamp.size = 1.7
        lamp.energy = power
        lamp.color = tint
        obj = place(group, lamp.name, (x, d, h), lamp, bpy.data.objects[ACTOR])
        obj.light_linking.receiver_collection = bpy.data.collections["01 | Chase"]
        obj.rotation_euler = (
            (world((0, 0, 0.68)) - obj.location).to_track_quat("-Z", "Y").to_euler()
        )
    for origin, target, size, power, color in [
        ((2.4, 31.32, 4.3), (3.8, 35, 2.1), 3.4, 174, (0.68, 0.91, 1)),
        ((3, 24, 8.3), (0, 31, 6.6), 4.5, 535, (1, 0.82, 0.42)),
        ((-1.5, 28, 3.94), (1, 33, 7.5), 4, 159, (0.45, 0.88, 1)),
        ((1.7, 35.8, 4.54), (0, 43, 6.3), 3.5, 177, (0.42, 0.89, 1)),
        ((-1.6, 42, 4.34), (1, 48, 6.0), 4, 253, (0.45, 0.89, 1)),
        ((1.64, 48, 4.0), (1, 54, 6.1), 3, 138, (0.43, 0.85, 1)),
        ((-1.3, 55, 4.29), (0, 60, 6.0), 4, 137, (0.35, 0.77, 1)),
        ((1.5, 68, 7.8), (3.9, 73, 5), 3, 330, (1, 0.81, 0.48)),
    ]:
        light = bpy.data.lights.new(f"Wash | {origin[1]:g} m", "AREA")
        light.shape = "DISK"
        light.size = size
        light.energy = power
        light.color = color
        obj = place(group, light.name, origin, light)
        obj.rotation_euler = (
            (world(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
        )


def section(scene, name):
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group


def layout(scene):
    for screen in (bpy.data.screens["Layout"], bpy.data.screens["Animation"]):
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            view = area.spaces.active
            view.region_3d.view_distance = 9
            view.region_3d.view_location = (0, -2, 1.2)
            view.region_3d.view_rotation = scene.camera.rotation_euler.to_quaternion()
            view.region_3d.view_perspective = "CAMERA"
            view.region_3d.view_camera_zoom = 18
            view.overlay.show_overlays = False
            view.shading.type = "SOLID"
            view.shading.color_type = "MATERIAL"
            view.shading.background_type = "VIEWPORT"
            view.shading.background_color = (0.19, 0.49, 0.78)
            view.shading.studio_light = "outdoor.sl"
            view.shading.show_object_outline = False
            view.shading.show_cavity = True
            view.shading.cavity_type = "WORLD"
    timeline = next(a for a in bpy.context.screen.areas if a.type == "DOPESHEET_EDITOR")
    region = next(r for r in timeline.regions if r.type == "WINDOW")
    with bpy.context.temp_override(area=timeline, region=region):
        bpy.ops.action.view_all()
    scene["Scale"] = "1 m per unit. Forward is -Y. Screen left is +X."
    scene["Compare"] = (
        "Ottie | Lane X = 2, 0 or -2. Set Chase > Side follow influence to 0 for fixed center."
    )
    scene["Sight"] = (
        "Unhide 12 m | Sight markers in the viewport and render to compare the three lanes."
    )


def build():
    if not bpy.app.background or bpy.data.filepath:
        raise ValueError("Start from a fresh background session.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Grove | Phase 2A"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.file_format = "PNG"
    scene.render.fps = FPS
    scene.sync_mode = "FRAME_DROP"
    scene.frame_start, scene.frame_end = 1, frame(LENGTH) - 1
    scene.cycles.samples = 48
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.exposure = -0.12
    palette()
    travel(scene, section(scene, "01 | Chase"), section(scene, GUIDES))
    landscape(scene)
    light(scene, section(scene, "08 | Broad light"))
    layout(scene)
    bpy.context.preferences.filepaths.save_version = 0
    DRAFT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(DRAFT), compress=True, relative_remap=True)


if __name__ == "__main__":
    build()
