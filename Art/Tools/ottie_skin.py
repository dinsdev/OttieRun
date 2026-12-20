"""Skin the sculpt before subdivision. The coat's five branches share their
socket vertices with the trunk. Rig only the branch loops, never nearby tufts.
"""

from math import sqrt

import bpy
import numpy as np
from mathutils import Matrix
from ottie_fur_binding import bind, nodes
from ottie_rig import COAT, SIDES


def ramp(v, a, b):
    t = max(0.0, min(1.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def blend(a, b, t):
    result = {name: w * (1 - t) for name, w in a.items()}
    for name, w in b.items():
        result[name] = result.get(name, 0.0) + t * w
    return result


def back(z):
    w = {"Hips": 1.0}
    for name, lo, hi in (
        ("Spine", 0.292, 0.414),
        ("Chest", 0.396, 0.516),
        ("Neck", 0.554, 0.646),
        ("Head", 0.627, 0.699),
    ):
        w = blend(w, {name: 1.0}, ramp(z, lo, hi))
    return w


def leg(x, y, z, side, falloff):
    """Blend over the full haunch. A tight band at this tiny knee can invert."""
    # A gradual falloff over the belly avoids a hinge at the waist on tucks.
    falloff *= 1 - ramp(z, 0.04, 0.11) * (
        0.25 * ramp(-y, 0.02, 0.17)
        + 0.18 * ramp(y, 0, 0.16) * (1 - ramp(z, 0.06, 0.33))
    )
    hip = 1 - ramp(z, 0.035, 0.39)
    knee = 1 - ramp(z, 0.03, 0.345)
    ankle = 1 - ramp(z, 0.045, 0.16)
    thigh = (1 - ankle) * (1 - knee) * hip
    shin = (1 - ankle) * knee
    foot = ankle
    # Tighten the transition at the ball on the sole. Soften the instep.
    band = 0.012 + 0.023 * ramp(z, 0.002, 0.045)
    toes = foot * ramp(-y, 0.101 - band, 0.101 + band) * (1 - ramp(z, 0.035, 0.08))
    if x < 0.00001:
        # Share the central crotch without assigning every leg bone twice.
        key = "Thigh" if z > 0.16 else "Shin"
        return {key + "." + s: (thigh + shin + foot) * falloff * 0.5 for _, s in SIDES}
    return {
        key + "." + side: w * falloff
        for key, w in (
            ("Thigh", thigh),
            ("Shin", shin),
            ("Foot", foot - toes),
            ("Toes", toes),
        )
    }


def trunk(x, y, z, side):
    weights = back(z)
    if z < 0.42:
        factor = 0.30 + 0.70 * ramp(x, -0.02, 0.07) if x > 0.00001 else 0.60
        legs = leg(x, y, z, side, factor)
        weights = {k: w * (1 - sum(legs.values())) for k, w in weights.items()}
        weights.update(legs)
    else:
        # Move a small cap of the chest when the clavicle lifts or protracts.
        distance = sqrt((x - 0.15) ** 2 + (y - 0.004) ** 2 + (0.83 * (z - 0.543)) ** 2)
        shoulder = 0.76 * (1 - ramp(distance, 0.038, 0.133))
        weights = blend(
            weights, {"Shoulder." + side: 0.61, "Arm." + side: 0.39}, shoulder
        )
    return weights


def arm(row, side):
    # Upper arm to forearm to the mitten. Give the elbow a broad transition,
    # but keep the base of the separate thumb attached when the wrist rotates.
    upper = ramp(row, -0.68, 4.1)
    fore = ramp(row, 1.45, 5.45)
    paw = ramp(row, 4.4, 6.8)
    weights = {"Shoulder." + side: 1 - upper, "Arm." + side: upper}
    weights = blend(weights, {"Forearm." + side: 1.0}, fore)
    return blend(weights, {"Paw." + side: 1.0}, paw)


def tail(row):
    # Midpoints follow the sculpted arc, including the shorter tip rings.
    weights = {"Hips": 1.0}
    for i, t in enumerate((0.25, 2.42, 4.47, 6.48, 8.49, 10.06), 1):
        w = ramp(row, t - 1.69, t + 1.69)
        weights = blend(weights, {f"Tail {i:02d}": 1.0}, w)
    return weights


def coat_weights(mesh):
    if len(mesh.vertices) != 1484:
        raise ValueError("The coat topology changed. Check make_body() before binding.")
    # Read the UV strips rather than guessing which branch a point belongs to
    # from its distance to a bone. The inside and outside of a bent armpit
    # can be only a few millimeters apart. Skip cap UVs and the first row.
    branch = {}
    for face in mesh.polygons:
        if len(face.vertices) != 4:
            continue
        for li in face.loop_indices:
            u, v = mesh.uv_layers.active.uv[li].vector
            i = mesh.loops[li].vertex_index
            if v > 0.53:
                continue
            if u < 0.46:
                region, row = "tail", round((v - 0.04) * 13 / 0.44)
            elif v < 0.25:
                region, row = "leg", round((v - 0.04) * 9 / 0.18)
            else:
                region, row = "arm", round((v - 0.29) * 10 / 0.19)
            if row > 0:
                branch[i] = (region, row)
    if len(branch) != 2 * (216 + 160) + 208:
        raise ValueError("The limb UV strips differ from the measured model.")
    for vertex in mesh.vertices:
        x, y, z = vertex.co
        side = "L" if x > 0 else "R"
        x = abs(x)
        region, row = branch.get(vertex.index, ("back", 0))
        if region == "arm":
            w = arm(row, side)
        elif region == "leg":
            f = 0.5 + 0.5 * ramp(x, -0.02, 0.07) if row == 1 else 1
            w = leg(x, y, z, side, f)
            w["Hips"] = 1 - sum(w.values())
        elif region == "tail":
            w = tail(row)
        else:
            w = trunk(x, y, z, side)
        yield w


def relaxed(mesh):
    """Ease transitions over neighboring loops of the haunch.

    Shorter edges carry more weight. Stop at the ankle, upper chest and
    tail root to keep planted soles and the limb controls independent.
    """
    source = list(coat_weights(mesh))
    keys = sorted({key for row in source for key in row})
    weights = np.asarray([[row.get(k, 0.0) for k in keys] for row in source])
    edges = np.asarray([e.vertices[:] for e in mesh.edges])
    i, j = np.concatenate((edges, edges[:, ::-1])).T
    points = np.array([v.co[:] for v in mesh.vertices])
    distance = np.linalg.norm(points[i] - points[j], axis=1, keepdims=True)

    def amount(w, p):
        _, y, z = p
        if any(
            k.startswith(("Arm.", "Forearm.", "Paw.")) and value
            for k, value in w.items()
        ):
            return 0.0
        return (
            0.56
            * ramp(z, 0.054, 0.125)
            * (1 - ramp(z, 0.402, 0.51))
            * (1 - ramp(y, 0.214, 0.33))
        )

    support = weights > 1.0e-6
    strength = np.array([amount(row, p) for row, p in zip(source, points)])[:, None]
    for _ in range(5):
        neighbors = np.zeros_like(weights)
        np.add.at(neighbors, i, weights[j] / distance)
        # Do not introduce cross-body weights through the shared crotch.
        neighbors *= support
        neighbors /= neighbors.sum(axis=1, keepdims=True)
        weights += strength * (neighbors - weights)
    for row in weights:
        yield {k: w for k, w in zip(keys, row) if w > 1e-6}


def skin(obj, rig, weights):
    obj.parent = rig
    for i, values in enumerate(weights):
        ranked = sorted(values.items(), key=lambda kv: -kv[1])
        kept = [(k, w) for k, w in ranked[:4] if w > 1.0e-5]
        total = sum(w for _, w in kept)
        if total < 0.94:
            raise ValueError(f"Too many influences on {obj.name} vertex {i}: {ranked}")
        for key, w in kept:
            name = "DEF-" + key
            group = obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
            group.add([i], w / total, "REPLACE")
    mod = obj.modifiers.new("Skin | Ottie", "ARMATURE")
    mod.object = rig
    mod.use_deform_preserve_volume = True
    obj.modifiers.move(len(obj.modifiers) - 1, 0)


def follow(obj, rig, bone):
    """Keep the component origin. Bone parenting is relative to its tail."""
    b = rig.data.bones["DEF-" + bone]
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = b.name
    obj.matrix_parent_inverse = (
        b.matrix_local @ Matrix.Translation((0, b.length, 0))
    ).inverted()


def bind_character(rig, groom=True):
    actor = bpy.data.collections["Ottie"]
    parts = [o for o in actor.all_objects if o.type == "MESH"]
    if len(parts) != 74:
        raise ValueError("Expected the neutral, 74-piece Ottie.")
    # Bind the hairs on the original evaluated surface, before the skeleton
    # changes it at all. Rigid parts carry both their meshes and child hair.
    if groom:
        graph = bpy.context.evaluated_depsgraph_get()
        node_group = nodes()
        for name in ("Fur | Ottie", "Fur | Head"):
            hair = bpy.data.objects[name]
            bind(hair, hair.parent.evaluated_get(graph).data, node_group)
    for obj in parts:
        name = obj.name
        side = name[-2:]
        if name == COAT:
            skin(obj, rig, relaxed(obj.data))
            # The original underside caps sample orange atlas padding. Keep
            # both caps inside the dark paw swatch as the heels swing up.
            for face in obj.data.polygons:
                if (
                    len(face.vertices) == 24
                    and max(obj.data.vertices[i].co.z for i in face.vertices) < 0.00001
                ):
                    for li in face.loop_indices:
                        obj.data.uv_layers.active.uv[li].vector.y -= 0.028
            continue
        if name in bpy.data.collections["Glasses"].objects:
            target = "Glasses"
        elif name.startswith("Toe "):
            target = "Toes" + side
        elif name.startswith(("Thumb.", "Brow.", "Ear.")):
            target = name
        elif name.startswith(("Honey.", "Glint ")):
            target = "Eye" + side
        elif name.startswith("Crown "):
            target = "Crest"
        else:
            target = "Head"
        follow(obj, rig, target)
    bpy.data.objects.remove(bpy.data.objects["Turn Ottie"], do_unlink=True)
    bpy.context.view_layer.update()
