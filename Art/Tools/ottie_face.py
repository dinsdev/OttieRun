"""Eyes, lids, smile and rigid frames for the Storybook sculpt."""

from math import copysign, cos, pi, sin

import bmesh
import bpy
from mathutils import Vector
from ottie_rig import SIDES, drive, prop
from ottie_skin import follow, ramp


def local_limits(bone, low, high):
    con = bone.constraints.new("LIMIT_LOCATION")
    con.name = "Travel | local"
    con.owner_space = "LOCAL"
    con.use_transform_limit = True
    for axis, a, b in zip("xyz", low, high):
        setattr(con, "use_min_" + axis, True)
        setattr(con, "use_max_" + axis, True)
        setattr(con, "min_" + axis, a)
        setattr(con, "max_" + axis, b)


def surface(rig, name, group, material, points, quads):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], quads)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    # The extra surfaces use plain materials. Give them distinct UV islands
    # for future painting, even on the undersides of the closed shells.
    uv = mesh.uv_layers.new(name="UVMap")
    if group == "Eyes":
        cols, rows = 25, 11
        for poly in mesh.polygons:
            layers = {idx // (cols * rows) for idx in poly.vertices}
            cross = len(layers) > 1
            horizontal = len({idx % cols for idx in poly.vertices}) > 1
            for li in poly.loop_indices:
                layer, idx = divmod(mesh.loops[li].vertex_index, cols * rows)
                row, col = divmod(idx, cols)
                if cross:
                    if horizontal:
                        uv.uv[li].vector = (
                            0.04 + 0.43 * col / (cols - 1),
                            0.03 + 0.04 * layer + 0.9 * row / (rows - 1),
                        )
                    else:
                        uv.uv[li].vector = (
                            0.53 + 0.43 * row / (rows - 1),
                            0.03 + 0.04 * layer + 0.9 * col / (cols - 1),
                        )
                    continue
                uv.uv[li].vector = (
                    0.05 + 0.5 * layer + 0.40 * col / (cols - 1),
                    0.12 + 0.76 * row / (rows - 1),
                )
    else:
        for poly in mesh.polygons:
            ring = [idx % 16 for idx in poly.vertices]
            for li in poly.loop_indices:
                row, col = divmod(mesh.loops[li].vertex_index, 16)
                if len(poly.vertices) > 4:
                    angle = 2 * pi * col / 16
                    uv.uv[li].vector = (
                        0.18 + row * 0.02 + 0.08 * cos(angle),
                        0.89 + 0.08 * sin(angle),
                    )
                else:
                    if col == 0 and 15 in ring:
                        col = 16
                    uv.uv[li].vector = (0.04 + 0.92 * row / 30, 0.04 + 0.7 * col / 16)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.data.collections[group].objects.link(obj)
    follow(obj, rig, "Head")
    mod = obj.modifiers.new("Contour", "SUBSURF")
    mod.levels = mod.render_levels = 1
    return obj


def key(rig, obj, name, points, formula, variables):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    frame = obj.shape_key_add(name=name, from_mix=False)
    for vert, pt in zip(frame.data, points, strict=True):
        vert.co = pt
    drive(frame, "value", rig, formula, variables)


def blink(rig, obj, side, sample):
    # Relative shapes at five positions approximate an arc about the eye
    # instead of passing the lid straight through the iris at half blink.
    count = 5
    for step in range(1, count + 1):
        key(
            rig,
            obj,
            f"Close {step}",
            sample(step / count),
            f"max(0,1-abs({count}*min(1,both+single)-{step}))",
            {"both": ("Face", '["Blink"]'), "single": ("Face", f'["Wink.{side}"]')},
        )


def eyelid(rig, sign, side, upper, material):
    # Two nested curved shells disappear under the mask in the open pose.
    # Each is closed along all four borders for stable normals in profile.
    width, rows = 25, 11
    d = 1 if upper else -1

    def sample(t):
        for outer in (True, False):
            for j in range(rows):
                f = j / (rows - 1)
                seam = -0.185 if upper else -0.123
                start = (1 - t) * d * (1.75 if t == 0 else 1.08) + t * seam
                a = start + (d * 2.37 - start) * f
                for i in range(width):
                    u = (2 * i / (width - 1) - 1) * 1.53
                    inset = 1.0 if outer else 0.89
                    yield (
                        sign * (0.108 + 0.077 * sin(u) * inset),
                        -0.174
                        - (0.087 if upper else 0.085) * cos(u) * cos(a) * inset
                        + 0.011 * t * t * cos(u),
                        0.872 + 0.069 * cos(u) * sin(a) * inset,
                    )

    count = width * rows
    faces = []
    for start in (0, count):
        for j in range(rows - 1):
            for i in range(width - 1):
                a = start + j * width + i
                faces.append((a, a + 1, a + width + 1, a + width))
    for start, step, n in (
        (0, 1, width),
        (count - width, 1, width),
        (0, width, rows),
        (width - 1, width, rows),
    ):
        for j in range(n - 1):
            a = start + step * j
            faces.append((a, a + step, a + step + count, a + count))
    name = ("Upper lid." if upper else "Lower lid.") + side
    obj = surface(rig, name, "Eyes", material, list(sample(0)), faces)
    blink(rig, obj, side, sample)


def lash(rig, sign, side):
    obj = bpy.data.objects["Eyelid." + side]
    # Each of the seven rings in the original upper lash has ten vertices.
    rings = [
        (-1.08, 0.0016),
        (-0.87, 0.004),
        (-0.48, 0.008),
        (0, 0.009),
        (0.45, 0.008),
        (0.9, 0.006),
        (1.30, 0.0015),
    ]

    def sample(t):
        a = 1.08 * (1 - t) - 0.17 * t
        for j, (u, w) in enumerate(rings):
            center = Vector(
                (
                    sign * (0.108 + 0.077 * sin(u)),
                    -0.174 - 0.090 * cos(a) * cos(u) + 0.011 * t * t * cos(u),
                    0.872 + 0.069 * sin(a) * cos(u),
                )
            )
            tangent = Vector(
                (
                    sign * 0.077 * cos(u),
                    0.090 * cos(a) * sin(u),
                    -0.069 * sin(a) * sin(u),
                )
            ).normalized()
            across = tangent.cross(Vector((0, 1, 0))).normalized()
            depth = across.cross(tangent).normalized()
            for i in range(10):
                phase = 2 * pi * i / 10
                point = (
                    center
                    + w * (cos(phase) * across + sin(phase) * depth)
                    - obj.location
                )
                yield obj.data.vertices[10 * j + i].co.lerp(point, min(1, t * 2.0))

    blink(rig, obj, side, sample)


def expressions(rig):
    pose = rig.pose.bones
    face = pose["Face"]
    prop(face, "Blink", "Close both eyes")
    local_limits(face, (-0.11, 0, -0.075), (0.11, 0, 0.075))
    local_limits(pose["Glasses"], (0, 0, 0), (0, 0, 0.009))
    mat = bpy.data.materials.new("Walnut | eyelids")
    mat.diffuse_color = (0.235, 0.074, 0.033, 1)
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = 0.67
    shader.inputs["Specular IOR Level"].default_value = 0.18
    for sign, side in SIDES:
        prop(face, "Wink." + side, "Close just this eyelid")
        local_limits(pose["Brow." + side], (-0.009, 0, -0.017), (0.009, 0, 0.018))
        eye = pose["MCH-Eye." + side]
        for i, ax, formula in (
            (0, 2, "-max(-.15,min(.15,2.0*look))"),
            (2, 0, "max(-.22,min(.22,2.0*look))"),
        ):
            drive(
                eye,
                "rotation_euler",
                rig,
                formula,
                {"look": ("Face", f".location[{ax}]")},
                i,
            )
        for upper in (True, False):
            eyelid(rig, sign, side, upper, mat)
        lash(rig, sign, side)
        for piece in ("Sclera.", "Honey.", "Glint 1.", "Glint 2."):
            obj = bpy.data.objects[piece + side]
            key(
                rig,
                obj,
                "Settle",
                [v.co + Vector((0, 0.012, 0)) for v in obj.data.vertices],
                "min(1,both+single)*min(1,both+single)",
                {"both": ("Face", '["Blink"]'), "single": ("Face", f'["Wink.{side}"]')},
            )
    mouth(rig, face)
    rig.update_tag()
    bpy.context.view_layer.update()


def mouth(rig, face):
    """Open a rounded smile below the original paired incisors. The two
    colored forms are tucked inside the head at rest and follow its curve.
    """
    prop(face, "Open", "Part the smile below the incisors")
    prop(face, "Smile", "Soften the corners or lift into a grin", low=-1.0)
    for _, side in SIDES:
        obj = bpy.data.objects["Smile." + side]
        for label, direction in (("Lift", 1), ("Soften", -1)):

            def pts(obj=obj, direction=direction):
                for v in obj.data.vertices:
                    x = abs((v.co + obj.location).x)
                    f = max(0, min(1, (x - 0.035) / 0.073))
                    yield v.co + Vector(
                        (
                            0,
                            0.002 * f,
                            0.012 * f * f if direction > 0 else -0.028 * f * f,
                        )
                    )

            key(
                rig,
                obj,
                label,
                pts(),
                f"max(0,{direction}*smile)",
                {"smile": ("Face", '["Smile"]')},
            )

    jaw = bpy.data.objects["Head | face and nape"]

    def lower():
        for v in jaw.data.vertices:
            x, y, z = v.co + jaw.location
            influence = (
                ramp(-y, 0.088, 0.214)
                * (1 - ramp(abs(x), 0.077, 0.176))
                * (1 - ramp(z, 0.655, 0.732))
            )
            yield v.co + Vector((0, -0.003, -0.017)) * influence

    key(rig, jaw, "Jaw", lower(), "gap", {"gap": ("Face", '["Open"]')})

    width, around = 31, 16
    faces = [
        (
            i * around + j,
            i * around + (j + 1) % around,
            (i + 1) * around + (j + 1) % around,
            (i + 1) * around + j,
        )
        for i in range(width - 1)
        for j in range(around)
    ]
    faces.extend(
        (tuple(range(around)), tuple(range((width - 1) * around, width * around)))
    )
    for tongue in (False, True):
        name = "Tongue" if tongue else "Inside smile"
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (
            (0.49, 0.086, 0.065, 1) if tongue else (0.043, 0.007, 0.006, 1)
        )
        bs = mat.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = mat.diffuse_color
        bs.inputs["Roughness"].default_value = 0.62
        bs.inputs["Specular IOR Level"].default_value = 0.17

        def points(t, tongue=tongue):
            w = 0.055 + 0.025 * t
            for i in range(width):
                u = sin((2 * i / (width - 1) - 1) * 1.54)
                rel = u * (0.53 if tongue else 1)
                x = w * rel
                top = 0.749 - 0.001 * sin(pi * abs(rel)) + 0.003 * rel**2
                h = (0.010 + 0.062 * t) * (1 - rel**2) ** 0.66
                bottom = top - h
                for j in range(around):
                    a = 2 * pi * j / around
                    if tongue:
                        z = bottom + max(t, 0.05) * (
                            0.014 + 0.011 * (1 - u * u) ** 0.68 * sin(a)
                        )
                    else:
                        z = bottom + 0.5 * h * (1 + sin(a))
                    inset = max(0, 1 - 10 * t) * 0.04
                    depth = 0.018 * (1 - copysign(abs(cos(a)) ** 0.6, cos(a)))
                    # Keep the thin mouth edge nestled under the muzzle.
                    y = -0.280 + x * x * 1.23 + 0.19 * (0.736 - z) + inset
                    y += depth * (1 - 0.36 * abs(u)) + 0.011 * u**8
                    if tongue:
                        y -= 0.001 * t
                    yield (x, y, z)

        rest = list(points(0.001))
        obj = surface(rig, name, "Face", mat, rest, faces)
        times = (0, 0.1, 0.35, 0.7, 1.0)
        for i, t in enumerate(times[1:], 1):
            prev = times[i - 1]
            after = times[i + 1] if i + 1 < len(times) else 2
            k = f"max(0,min((gap-{prev})/{t - prev},({after}-gap)/{after - t}))"
            key(rig, obj, f"Open {i}", points(t), k, {"gap": ("Face", '["Open"]')})
