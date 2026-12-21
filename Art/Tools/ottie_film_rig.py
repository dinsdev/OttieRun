"""Rig the film character on the controls and joints of the Storybook rig.

The body keeps the approved weights. The film hands and feet are continuous
skins, the neck tufts bend with the neck, the lids close over a bulging cornea
and the gaze slides each eye within its own ellipsoid instead of turning it.
"""

from math import radians

import bpy
import numpy as np
from build_ottie_film import BALL, DIGITS, RADII, SIDES, UNIT, lid_edge
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from mathutils.kdtree import KDTree
from ottie_face import key, local_limits, mouth
from ottie_fur_binding import arr, nodes
from ottie_rig import COAT, drive, prop
from ottie_skin import blend, follow, leg, ramp, relaxed, skin, trunk

HEAD = "Head | face and nape"
STORYBOOK = "Ottie-Storybook.blend"
# Eye handle to eye angle, in radians, as on the Storybook rig.
GAZE = {"Right": (0, -1, 0.22), "Left": (0, 1, 0.22)}
GAZE |= {"Down": (2, -1, 0.15), "Up": (2, 1, 0.15)}
AXIS = np.array([50.5, 0, 435.0])
FOOT = ("Film foot", "Ball pad", "Toe pad", "Claw")


# Controls


def fingers(rig):
    """One curl for the three fingers. The thumb already has its own control."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    bones = rig.data.edit_bones
    knuckle = np.mean([d[0] for d in DIGITS[:3]], axis=0) / UNIT
    tip = np.mean([d[2] for d in DIGITS[:3]], axis=0) / UNIT
    for s, side in SIDES:
        for name, parent, group in (
            ("Fingers.", "DEF-Paw.", "Details"),
            ("DEF-Fingers.", "DEF-Paw.", "Deform"),
        ):
            b = bones.new(name + side)
            b.head, b.tail = knuckle * [s, 1, 1], tip * [s, 1, 1]
            b.align_roll((0, -1, 0))
            b.parent = bones[parent + side]
            b.use_deform = name.startswith("DEF-")
            rig.data.collections[group].assign(b)
    bpy.ops.object.mode_set(mode="POSE")
    for _, side in SIDES:
        pb = rig.pose.bones["Fingers." + side]
        pb.rotation_mode = "XYZ"
        pb.lock_scale = pb.lock_location = (True, True, True)
        dest = rig.pose.bones["DEF-Fingers." + side]
        dest.rotation_mode = "XYZ"
        dest.lock_scale = (True, True, True)
        dest.bone.hide_select = True
        con = dest.constraints.new("COPY_TRANSFORMS")
        con.name, con.target = "Follow fingers", rig
        con.subtarget = pb.name
        con.owner_space = con.target_space = "POSE"
    bpy.ops.pose.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")


def rolling_heel(rig):
    """Keep the lowest point of the tilted foot on the floor.

    The furred heel hangs a few millimeters above the pads, so the whole foot
    has to settle as the weight rocks back onto it.
    """
    for _, side in SIDES:
        points = np.concatenate(
            [
                arr(o.data.vertices, "co").astype(float) * 1000
                for o in bpy.data.collections["Coat and paws"].objects
                if o.name.startswith(FOOT) and o.name.endswith(side)
            ]
        )
        ahead, height = 85 - points[:, 1], points[:, 2]
        angles = np.radians(np.linspace(0, 23, 200))
        lift = ahead * np.tan(angles)[:, None] + height
        chosen = []
        envelope = lift.min(axis=1)
        # Add support points until the envelope is within 0.05 mm everywhere.
        while len(chosen) < 9:
            now = lift[:, chosen].min(axis=1) if chosen else np.full(200, 99.0)
            error = now - envelope
            if error.max() < 0.05:
                break
            chosen.append(int(lift[error.argmax()].argmin()))
        terms = ",".join(f"{ahead[i]:.1f}*t+{height[i]:.2f}" for i in sorted(chosen))
        sole = rig.pose.bones["MCH-Sole." + side]
        sole.driver_remove("location", 2)
        text = f"-.001*cos(x)*min({terms})".replace("*t+", "*tan(-x)+")
        if len(text) > 255:
            raise ValueError(f"Heel driver is too long: {len(text)}")
        driver = drive(
            sole,
            "location",
            rig,
            text,
            {"x": ("Heel." + side, ".rotation_euler[0]")},
            2,
        )
        print(f"Heel.{side} profile has {len(chosen)} points, valid {driver.is_valid}")


# Skin


def storybook_weights():
    """Weights belong to the approved sculpt, before the film paws replaced it."""
    path = str(bpy.path.abspath("//" + STORYBOOK))
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [COAT]
    old = dst.objects[0]
    weights = list(relaxed(old.data))
    points = [v.co.copy() for v in old.data.vertices]
    faces = [tuple(p.vertices) for p in old.data.polygons]
    data = old.data
    bpy.data.objects.remove(old)
    bpy.data.meshes.remove(data)
    # The import also brought the old coat's painted maps.
    bpy.data.orphans_purge(do_recursive=True)
    return points, faces, weights


def limb_map(points, faces, weights, side, labels):
    """Look up weights at the nearest point of one limb on the approved coat."""

    def share(i):
        return sum(
            w for k, w in weights[i].items() if k[:-2] in labels and k[-1] == side
        )

    tris = []
    for f in faces:
        if len(f) == 4 and min(share(i) for i in f) > 0.2:
            tris += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
    tree = BVHTree.FromPolygons(points, tris, all_triangles=True)
    corners = [Vector(e) for e in np.eye(3)]

    def look(p):
        hit, _, i, _ = tree.find_nearest(p)
        bary = barycentric_transform(hit, *(points[j] for j in tris[i]), *corners)
        result = {}
        for j, b in zip(tris[i], bary):
            for k, w in weights[j].items():
                result[k] = result.get(k, 0) + w * max(b, 0)
        total = sum(result.values())
        return {k: w / total for k, w in result.items()}

    return look


def segment(p, a, b):
    t = max(0, min(1, (p - a) @ (b - a) / ((b - a) @ (b - a))))
    return np.linalg.norm(p - a - t * (b - a))


def hand_weights(obj, side, look):
    s = 1 if side == "L" else -1
    chains = [np.array(d, float) for d in DIGITS]
    for v in obj.data.vertices:
        p = np.array(v.co) * UNIT * [s, 1, 1]
        w = look(v.co)
        # Everything past the wrist follows the paw, then the digits split off.
        w = blend(w, {"Paw." + side: 1.0}, 1 - ramp(p[2], 180, 206))
        gap = [min(segment(p, *c[:2]), segment(p, *c[1:])) for c in chains]
        thumb = 1 - ramp(gap[3] - min(gap[:3]), -7, 5)
        thumb *= ramp((p - chains[3][0]) @ (chains[3][2] - chains[3][0]) / 17.4, -5, 9)
        curl = (1 - ramp(p[2], 163, 179)) * (1 - thumb)
        w = blend(w, {"Fingers." + side: 1.0}, curl)
        yield blend(w, {"Thumb." + side: 1.0}, thumb)


def foot_weights(obj, side, look):
    s = 1 if side == "L" else -1
    for v in obj.data.vertices:
        x, y, z = v.co
        low = leg(max(s * x, 0.0001), y, z, side, 1)
        low["Hips"] = max(0.0, 1 - sum(low.values()))
        yield blend(low, look(v.co), ramp(z, 0.05, 0.085))


def rounded(values, step):
    return np.round(np.asarray(values, float) * step) / step


def slim(hair):
    """Drop digits nobody can see. They stop the file from compressing."""
    data = hair.data
    # Root UVs only served the neutral builder. The coat shader never reads them.
    data.attributes.remove(data.attributes["surface_uv_coordinate"])
    for name, field, width, step in (
        ("Coat Normal", "vector", 3, 2**10),
        ("Tint", "color", 4, 2**10),
        ("radius", "value", 1, 2**24),
    ):
        layer = data.attributes[name].data
        values = np.empty(len(layer) * width, np.float32)
        layer.foreach_get(field, values)
        layer.foreach_set(field, rounded(values, step).astype(np.float32))


def blend_cuffs():
    """Fade the short paw fur into the color of the coat it grows out of."""
    coat = [o for o in bpy.data.collections["Groom"].objects if o.parent.name == COAT]

    def read(hair):
        n = len(hair.data.curves)
        first = np.empty(n, np.int32)
        hair.data.curves.foreach_get("first_point_index", first)
        tint = np.empty(n * 4, np.float32)
        hair.data.attributes["Tint"].data.foreach_get("color", tint)
        root = arr(hair.data.position_data)[first] + np.array(hair.parent.location)
        return root * UNIT, tint.reshape(-1, 4)

    parts = [read(o) for o in coat]
    points = np.concatenate([p for p, _ in parts])
    color = np.concatenate([c for _, c in parts])
    for obj in bpy.data.collections["Groom"].objects:
        name = obj.parent.name
        if not name.startswith(("Film hand", "Film foot")):
            continue
        low, high = (188, 214) if "hand" in name else (30, 52)
        side = 1 if name.endswith("L") else -1
        near = (points[:, 0] * side > 4) & (points[:, 2] > low - 6)
        near &= points[:, 2] < high + 34
        if "hand" in name:
            near &= np.abs(points[:, 0]) > 104
        tree = KDTree(int(near.sum()))
        for i, p in enumerate(points[near].tolist()):
            tree.insert(p, i)
        tree.balance()
        root, tint = read(obj)
        mean = np.array(
            [
                color[near][[hit[1] for hit in tree.find_n(p, 8)], :3].mean(axis=0)
                for p in root.tolist()
            ]
        )
        t = np.clip((root[:, 2] - low) / (high - low), 0, 1)[:, None]
        t = t * t * (3 - 2 * t)
        tint[:, :3] += (mean - tint[:, :3]) * t
        obj.data.attributes["Tint"].data.foreach_set("color", tint.ravel())


def rest_copy(obj, graph):
    """A hidden copy of the neutral surface, shared by all hair on that part."""
    data = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
    data.name = "Rest | " + obj.name
    data.materials.clear()
    for layer in list(data.uv_layers):
        data.uv_layers.remove(layer)
    for layer in list(data.color_attributes):
        data.color_attributes.remove(layer)
    rest = bpy.data.objects.new(data.name, data)
    rest.hide_render = rest.hide_select = True
    return rest


def bind_hair(hair, rest, group):
    """Store the surface triangle and the place on it under every root."""
    mesh = rest.data
    mesh.calc_loop_triangles()
    co = arr(mesh.vertices, "co").astype(np.float64)
    tri = arr(mesh.loop_triangles, "vertices", np.int32)
    tree = BVHTree.FromPolygons(co.tolist(), tri.tolist(), all_triangles=True)
    first = np.empty(len(hair.data.curves), np.int32)
    hair.data.curves.foreach_get("first_point_index", first)
    root = arr(hair.data.position_data)[first].astype(np.float64)
    index = np.array([tree.find_nearest(p)[2] for p in root.tolist()], np.int32)
    a, b, c = co[tri[index]].transpose(1, 0, 2)
    e, f, off = b - a, c - a, root - a
    face = np.cross(e, f)
    face /= np.sum(face**2, axis=1, keepdims=True)
    u = rounded(np.sum(np.cross(off, f) * face, axis=1).clip(0, 1), 256)
    v = rounded(np.sum(np.cross(e, off) * face, axis=1).clip(0, 1), 256)
    v = np.minimum(v, 1 - u)
    for name, values in (
        ("Anchor vertices", tri[index]),
        ("Anchor weights", np.column_stack([1 - u - v, u, v])),
    ):
        layer = hair.data.attributes.new(name, "FLOAT_VECTOR", "CURVE")
        layer.data.foreach_set("vector", np.ascontiguousarray(values, "f4").ravel())
    mod = hair.modifiers.new("Comb follows skin", "NODES")
    mod.node_group = group
    for label, value in (
        ("Surface", hair.parent),
        ("Rest surface", rest),
        ("Bind vertices", len(mesh.vertices)),
    ):
        socket = group.interface.items_tree[label].identifier
        getattr(mod.properties.inputs, socket).value = value


FLEXIBLE = ("Ottie |", "Head |", "Bib", "Film hand", "Film foot", "Upper lid")


def flexible(obj):
    return obj.name.startswith(FLEXIBLE)


def bind_film(rig):
    parts = [o for o in bpy.data.collections["Ottie"].all_objects if o.type == "MESH"]
    if len(parts) != 118:
        raise ValueError(f"Expected the 118 pieces of the film Ottie, not {len(parts)}")
    points, faces, weights = storybook_weights()
    graph = bpy.context.evaluated_depsgraph_get()
    group = nodes(rest_surface=True)
    blend_cuffs()
    rests = {}
    for hair in bpy.data.collections["Groom"].objects:
        host = hair.parent
        if hair.name != "Whiskers":
            slim(hair)
        if flexible(host):
            if host.name not in rests:
                rests[host.name] = rest_copy(host, graph)
            bind_hair(hair, rests[host.name], group)
    arms = ("Shoulder", "Arm", "Forearm", "Paw")
    legs = ("Thigh", "Shin", "Foot", "Toes")
    for obj in parts:
        name, side = obj.name, obj.name[-1]
        if name == COAT:
            if len(obj.data.vertices) != len(weights):
                raise ValueError("The film coat no longer shares the approved cage")
            skin(obj, rig, weights)
        elif name.startswith("Bib"):
            rows = []
            for v in obj.data.vertices:
                x, y, z = v.co + obj.location
                rows.append(trunk(abs(x), y, z, "L" if x > 0 else "R"))
            skin(obj, rig, rows)
        elif name.startswith("Film hand"):
            look = limb_map(points, faces, weights, side, arms)
            skin(obj, rig, hand_weights(obj, side, look))
        elif name.startswith("Film foot"):
            look = limb_map(points, faces, weights, side, legs)
            skin(obj, rig, foot_weights(obj, side, look))
        elif name.startswith("Ball pad"):
            rows = []
            for v in obj.data.vertices:
                w = leg(abs(v.co.x), v.co.y, v.co.z, side, 1)
                rows.append({k: q / sum(w.values()) for k, q in w.items()})
            skin(obj, rig, rows)
        else:
            follow(obj, rig, rigid_target(name, side))
    bpy.data.objects.remove(bpy.data.objects["Turn Ottie"], do_unlink=True)
    bpy.context.view_layer.update()


def rigid_target(name, side):
    if name in bpy.data.collections["Glasses"].objects:
        return "Glasses"
    for start, bone in (
        ("Toe pad", "Toes."),
        ("Claw", "Toes."),
        ("Palm", "Paw."),
        ("Finger", "Fingers."),
        ("Thumb", "Thumb."),
        ("Brow", "Brow."),
        ("Ear", "Ear."),
    ):
        if name.startswith(start):
            return bone + side
    return "Crest" if name.startswith("Crown ") else "Head"


# Eyes


def turned(points, yaw, pitch):
    """Slide points around the ellipsoid. The white keeps its own outline."""
    turn = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(-pitch, 3, "X")
    return BALL + ((points - BALL) / RADII) @ np.array(turn).T * RADII


def bulge(points, yaw=0.0, pitch=0.0):
    """How far the cornea stands proud of the white under each lid point."""
    unit = (points - BALL) / RADII
    unit = unit / np.linalg.norm(unit, axis=1, keepdims=True)
    # Measure from the iris center after undoing the gaze.
    turn = np.array(Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(-pitch, 3, "X"))
    rest = BALL + unit @ turn * RADII
    d = np.hypot(rest[:, 0] - AXIS[0], rest[:, 2] - AXIS[2])
    return np.where(unit[:, 1] < 0, np.clip(1 - (d / 24) ** 2, 0, 1) ** 2, 0) * 4.6


def lid_closer(points, upper):
    """Swing the free edge to a shared seam. The buried edge stays put."""
    unit = (points - BALL) / RADII
    k = np.linalg.norm(unit, axis=1)
    x = np.clip(unit[:, 0] / k, -0.999, 0.999)
    angle = np.degrees(np.arctan2(unit[:, 2], -unit[:, 1]))
    tilt = 2 - 4 * x
    start = lid_edge(x) if upper else tilt - 44.5 * (1 - np.abs(x) ** 3)
    # A relaxed, deeply bowed seam below the pupil, as on a sleepy smile.
    seam = tilt - 30 * (1 - np.abs(x) ** 3)
    away = np.clip((angle - start) * (1 if upper else -1), -4, 84)
    share = np.clip(1 - away / 84, 0, 1) ** 1.2
    share[away < 0] = 1
    overlap = 1.4 if upper else 0.0

    def sample(t):
        f = np.radians(angle + t * share * (seam - overlap - start))
        rho = np.sqrt(1 - x**2) * k
        out = np.column_stack((x * k, -rho * np.cos(f), rho * np.sin(f)))
        out = BALL + out * RADII
        # Ride over the cornea, and thicken a little so the sweep clears it.
        out[:, 1] -= min(1, 3 * t) * (bulge(out) + 0.6 * share)
        return out

    return sample


def expressions(rig):
    pose = rig.pose.bones
    face = pose["Face"]
    prop(face, "Blink", "Close both eyes")
    local_limits(face, (-0.11, 0, -0.075), (0.11, 0, 0.075))
    local_limits(pose["Glasses"], (0, 0, 0), (0, 0, 0.009))
    for s, side in SIDES:
        prop(face, "Wink." + side, "Close just this eyelid")
        local_limits(pose["Brow." + side], (-0.009, 0, -0.017), (0.009, 0, 0.018))
        flip = np.array([s, 1, 1])
        shut = {
            "both": ("Face", '["Blink"]'),
            "single": ("Face", f'["Wink.{side}"]'),
        }

        def points(obj, flip=flip):
            return arr(obj.data.vertices, "co").astype(float) * UNIT * flip

        def store(obj, name, values, formula, variables, flip=flip):
            key(rig, obj, name, (values * flip / UNIT).tolist(), formula, variables)

        def looks(s=s):
            for name, (axis, sign, limit) in GAZE.items():
                yaw = limit * sign * s if axis == 0 else 0.0
                pitch = limit * sign if axis == 2 else 0.0
                formula = f"max(0,min(1,{sign * 2 / limit:.6f}*look))"
                yield (
                    name,
                    yaw,
                    pitch,
                    formula,
                    {"look": ("Face", f".location[{axis}]")},
                )

        for part in ("Sclera.", "Iris.", "Cornea.", "Catchlight."):
            obj = bpy.data.objects[part + side]
            rest = points(obj)
            for name, yaw, pitch, formula, var in looks():
                store(obj, name, turned(rest, yaw, pitch), formula, var)
            if part == "Catchlight.":
                store(
                    obj,
                    "Hide",
                    rest + [0, 7, 0],
                    "min(1,2.5*(both+single))",
                    shut,
                )
        for part in ("Upper lid.", "Lower lid.", "Tear line."):
            obj = bpy.data.objects[part + side]
            rest = points(obj)
            close = lid_closer(rest, part == "Upper lid.")
            drift = rest - close(0.0)
            for step in range(1, 7):
                store(
                    obj,
                    f"Close {step}",
                    close(step / 6) + drift * (1 - step / 6),
                    f"max(0,1-abs(6*min(1,both+single)-{step}))",
                    shut,
                )
            for name, yaw, pitch, formula, var in looks():
                push = bulge(rest, yaw, pitch) - bulge(rest)
                moved = rest - np.outer(np.maximum(push, 0), [0, 1, 0])
                store(obj, name, moved, formula, var)
    mouth(rig, face)
    rig.update_tag()
    bpy.context.view_layer.update()


def finger_widgets(rig):
    from ottie_widgets import LEFT, RIGHT, collar

    for s, side in SIDES:
        collar(rig.pose.bones["Fingers." + side], LEFT if s == 1 else RIGHT, 0.042)


def relax_hands(rig, curl=0):
    for _, side in SIDES:
        rig.pose.bones["Fingers." + side].rotation_euler.x = radians(curl)
