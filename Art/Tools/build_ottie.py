"""Build the neutral Storybook Ottie in a new Blender background session.

Distances below follow the front sheet in drawing units, 500 units per meter.
The z coordinate is height from the soles. Positive Y points towards the tail.
"""

import math
import struct
import sys
import zlib
from math import cos, exp, pi, sin, sqrt
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".work"
WORK.mkdir(exist_ok=True)
UNIT = 1 / 500
TAU = 2 * pi
DRAFT = "draft" in sys.argv
assert bpy.app.background and not bpy.data.filepath, "Start a blank background session."
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Ottie | Storybook"
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "METERS"


def collection(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


actor = collection("Ottie", scene.collection)
body = collection("Coat and paws", actor)
face = collection("Face", actor)
eyes = collection("Eyes", actor)
specs = collection("Glasses", actor)
locks = collection("Crown and cheeks", actor)
studio = collection("Studio", scene.collection)


def rgb(h):
    return np.frombuffer(bytes.fromhex(h), dtype=np.uint8) / 255.0


def color(h):
    return (*(((rgb(h) + 0.055) / 1.055) ** 2.4), 1)


def mix(a, b, k):
    return a + (b - a) * np.clip(k, 0, 1)[..., None]


def soft(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grid(w, h):
    return np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)


def packed_image(name, pixels):
    """Encode sRGB paint values directly and pack into the blend for transport."""
    h, w = pixels.shape[:2]
    rows = np.zeros((h, w * 3 + 1), dtype=np.uint8)
    rows[:, 1:] = (
        np.clip(pixels[::-1] * 255 + 0.5, 0, 255).astype(np.uint8).reshape(h, -1)
    )

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    path = WORK / (name.replace(" ", "_") + ".png")
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">2I5B", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows.tobytes(), 5))
        + chunk(b"IEND", b"")
    )
    img = bpy.data.images.load(str(path))
    img.name = name
    img.pack()
    img.filepath = "//Paint/" + path.name
    path.unlink()
    return img


def material(name, hex_value, rough=0.57, image=None, coat=0, velvet=0, glow=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = color(hex_value)
    tree = m.node_tree
    bs = tree.nodes.get("Principled BSDF")

    def val(key, v):
        bs.inputs[key].default_value = v

    val("Base Color", m.diffuse_color)
    val("Roughness", rough)
    val("Specular IOR Level", 0.23 if velvet else 0.32)
    val("Coat Weight", coat)
    val("Coat Roughness", 0.24)
    val("Sheen Weight", velvet * 0.13)
    if glow:
        val("Emission Color", m.diffuse_color)
        val("Emission Strength", glow)
    if image:
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.location = (-480, 320)
        tree.links.new(tex.outputs[0], bs.inputs["Base Color"])
        tree.nodes.active = tex
    if velvet:
        # Fine grooves follow the strand UVs and break up the specular highlight.
        uv = tree.nodes.new("ShaderNodeTexCoord")
        uv.location = (-1260, -80)
        mapping = tree.nodes.new("ShaderNodeVectorMath")
        mapping.operation = "MULTIPLY"
        mapping.location = (-1040, -80)
        mapping.inputs[1].default_value = (210, 26, 1) if image else (58, 11, 1)
        tree.links.new(uv.outputs["UV"], mapping.inputs[0])
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.location = (-810, -80)
        noise.inputs["Scale"].default_value = 2.4
        noise.inputs["Detail"].default_value = 2
        noise.inputs["Distortion"].default_value = 0.19
        tree.links.new(mapping.outputs[0], noise.inputs[0])
        bump = tree.nodes.new("ShaderNodeBump")
        bump.location = (-465, -110)
        bump.inputs["Strength"].default_value = 0.24
        bump.inputs["Distance"].default_value = 0.00085
        tree.links.new(noise.outputs[0], bump.inputs["Height"])
        tree.links.new(bump.outputs[0], bs.inputs["Normal"])
    return m


def sp(x, p):
    return math.copysign(abs(x) ** p, x)


def xyz(p):
    return Vector(p) * UNIT


class Surface:
    """Quad strips, either closed or capped. Branches can share a boundary loop."""

    def __init__(self):
        self.v = []
        self.f = []
        self.uv = []

    def points(self, positions):
        indices = []
        for p in positions:
            indices.append(len(self.v))
            self.v.append(tuple(p))
        return indices

    def polygon(self, ids, coords):
        self.f.append(ids)
        self.uv.extend(coords)

    def strip(
        self,
        rings,
        box=(0.01, 0.04, 0.99, 0.96),
        skip=None,
        cap=(True, True),
        shift=0,
        closed=False,
        levels=None,
    ):
        n = len(rings[0])
        assert all(len(r) == n for r in rings)
        x0, y0, x1, y1 = box
        last = len(rings) if closed else len(rings) - 1
        if levels is None:
            levels = [i / last for i in range(last + 1)]

        def uv(i, j):
            return (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * levels[j])

        for j in range(last):
            low, high = rings[j], rings[(j + 1) % len(rings)]
            for i in range(n):
                a = (i + shift) % n
                b = (a + 1) % n
                if skip and skip(a, j):
                    continue
                self.polygon(
                    [low[a], low[b], high[b], high[a]],
                    [uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)],
                )
        if not closed:
            for k, active in enumerate(cap):
                if active:
                    offset = 0.014 if k else -0.014
                    cy = (y1 if k else y0) + offset
                    self.polygon(
                        rings[-1 if k else 0],
                        [
                            (
                                (x0 + x1) / 2 + 0.009 * cos(TAU * i / n),
                                cy + 0.009 * sin(TAU * i / n),
                            )
                            for i in range(n)
                        ],
                    )

    def object(self, name, mat, group, sub=1):
        data = bpy.data.meshes.new(name)
        data.from_pydata([xyz(v) for v in self.v], [], self.f)
        data.update()
        layer = data.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.asarray(self.uv, dtype=np.float32).ravel())
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.delete(
            bm, geom=[v for v in bm.verts if not v.link_edges], context="VERTS"
        )
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(data)
        bm.free()
        data.update()
        data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), dtype=bool))
        data.materials.append(mat)
        obj = bpy.data.objects.new(name, data)
        group.objects.link(obj)
        if sub:
            mod = obj.modifiers.new("Contour", "SUBSURF")
            mod.levels = sub
            mod.render_levels = sub
            mod.uv_smooth = "PRESERVE_BOUNDARIES"
            mod.show_only_control_edges = True
        return obj


def sweep(name, mat, group, rows, n=12, sub=2, **kwargs):
    s = Surface()
    s.strip([s.points(row(TAU * i / n) for i in range(n)) for row in rows], **kwargs)
    return s.object(name, mat, group, sub)


def oval(name, mat, group, c, r, p=1.0, n=16, m=10, sub=1):
    def section(t):
        def pt(a):
            return (
                c[0] + r[0] * sp(sin(t) * sin(a), p),
                c[1] - r[1] * sp(sin(t) * cos(a), p),
                c[2] - r[2] * sp(cos(t), p),
            )

        return pt

    return sweep(
        name,
        mat,
        group,
        [section(t) for t in np.linspace(0.035, pi - 0.035, m + 1)],
        n,
        sub,
    )


def strand(name, mat, group, guide, axis=(0, 1, 0), n=12, sub=2, p=1.0):
    """A sculpted tapered lock or tube. Last two columns describe the cross section."""
    centers = [Vector(g[:3]) for g in guide]
    rows = []
    for j, (_, _, _, w, d) in enumerate(guide):
        tangent = (
            centers[min(j + 1, len(guide) - 1)] - centers[max(0, j - 1)]
        ).normalized()
        u = tangent.cross(Vector(axis)).normalized()
        v = u.cross(tangent).normalized()
        rows.append(
            lambda a, c=centers[j], x=w * u, y=d * v: (
                c + x * sp(cos(a), p) + y * sp(sin(a), p)
            )
        )
    return sweep(name, mat, group, rows, n, sub)


def brush(u, v):
    """Low contrast, tapered directional striations in the color map."""
    phase = TAU * (u + 0.007 * np.sin(12 * v + 8 * u) + 0.002 * np.sin(33 * v - 26 * u))
    fibers = np.zeros_like(phase)
    for j in (31, 47, 79, 108, 178, 213, 263):
        fibers += np.sin(
            j * phase + 0.8 * np.sin(17 * j * u + 33 * v) + j * 0.11 * v
        ) * np.sin(4 * j * u + 24 * v)
    return fibers * 0.009


# The torso has four shoulder/leg openings and one lumbar opening.
# Each branch shares its first loop with the trunk.
trunk = [
    (85, 116, 83, 0),
    (96, 118, 92, 0),
    (110, 121, 101, 0),
    (132, 123, 106, 0),
    (158, 120, 105, 0),
    (178, 113, 99, 0),
    (194, 105, 93, 0),
    (210, 94, 87, 0),
    (224, 86, 82, 1),
    (238, 79, 78, 1),
    (256, 74, 73, 2),
    (276, 73, 68, 3),
    (296, 69, 64, 3),
    (309, 66, 62, 3),
    (321, 64, 60, 3),
    (340, 62, 58, 2),
    (352, 49, 48, 2),
]
sides = [(-1, "R"), (1, "L")]


def coat_paint():
    size = 1024
    canvas = np.zeros((size, size, 3), float) + rgb("934d2a")

    def add(box, fn):
        a, b, c, d = [round(k * size) for k in box]
        u, v = grid(c - a, d - b)
        result = fn(u, v) + brush(u, v)[..., None]
        canvas[b - 10 : d + 10, a - 8 : c + 8] = np.pad(
            result, ((10, 10), (8, 8), (0, 0)), mode="edge"
        )

    def chest(u, v):
        z = np.interp(v, np.linspace(0, 1, len(trunk)), np.array(trunk)[:, 0])
        t = (u - 0.5) * TAU
        coat = mix(rgb("693622"), rgb("a65b30"), 0.19 + 0.42 * np.cos(t) + z * 0.001)
        width = np.interp(
            z,
            [85, 108, 135, 179, 238, 296, 340],
            [0.11, 0.54, 0.67, 0.69, 0.60, 0.64, 0.84],
        )
        angle = abs(t) + 0.02 * np.sin(z * 0.07 + 2 * t) + brush(u * 2, v) * 1.3
        bib = mix(
            rgb("e3a668"), rgb("f9ce92"), 0.9 - angle * 0.97 + 0.14 * np.sin(z * 0.042)
        )
        return mix(coat, bib, soft(width + 0.105, width - 0.07, angle))

    def leg(u, v):
        fur = mix(rgb("763d25"), rgb("9f5330"), 0.15 + 0.4 * np.cos((u - 0.04) * TAU))
        # Cream continues down into the crotch at the two inside corners.
        stripe = soft(0.026, 0.002, abs((u + 0.12) % 1 - 0.12)) * soft(0.07, 0, v)
        fur = mix(fur, rgb("e5ad75"), stripe)
        return mix(fur, rgb("603021"), soft(0.08, 0.39, v))

    def arm(u, v):
        fur = mix(rgb("874323"), rgb("b65d2e"), 0.18 + 0.21 * np.sin(u * TAU))
        return mix(fur, rgb("6a3623"), soft(0.4, 0.71, v))

    def tail(u, v):
        return mix(
            rgb("693622"), rgb("9a4d29"), 0.10 + 0.14 * np.sin(TAU * u) + 0.55 * v
        )

    add((0.02, 0.55, 0.98, 0.966), chest)
    add((0.02, 0.04, 0.45, 0.48), tail)
    for off in (0, 0.24):
        add((0.48 + off, 0.04, 0.70 + off, 0.22), leg)
        add((0.48 + off, 0.29, 0.70 + off, 0.48), arm)
    # Match the actual shared boundary colors, including the bottom of the bib.
    for offset in (0, 0.24):

        def blend_edge(box, us, vs):
            x0, y0, x1, _ = [round(p * size) for p in box]
            u = np.linspace(0, 1, x1 - x0)
            a = np.interp(u, np.linspace(0, 1, len(us)), us)
            b = np.interp(u, np.linspace(0, 1, len(vs)), vs)
            edge = canvas[
                np.round(size * (0.55 + 0.416 * b)).astype(int),
                np.round(size * (0.02 + 0.96 * ((a + 0.5) % 1))).astype(int),
            ]
            for row in range(-10, 39):
                line = canvas[row + y0, x0:x1]
                t = soft(0, 30, row)
                line[:] = edge * (1 - t) + line * t

        blend_edge(
            (0.48 + offset, 0.04, 0.70 + offset, 0.22),
            np.r_[np.arange(17) / 32, np.linspace(0.5, 0, 9)[1:]],
            [0, 0],
        )
        blend_edge(
            (0.48 + offset, 0.29, 0.70 + offset, 0.48),
            np.array([6, 10, 10, 6, 6]) / 32,
            np.array([9, 9, 13, 13, 9]) / 16,
        )
    return material(
        "Chestnut | body",
        "a25931",
        image=packed_image("River coat", canvas),
        velvet=0.11,
    )


def make_body():
    s = Surface()
    rings = []
    for index, (z, rx, ry, y) in enumerate(trunk):

        def sample(t, rx=rx, y=y, ry=ry, z=z, index=index):
            return (
                rx * sin(t),
                y - ry * cos(t),
                z - (23 if index == 0 else 0) * abs(cos(t)) ** 8,
            )

        rings.append(s.points(sample(TAU * i / 32) for i in range(32)))

    def hole(i, j):
        return (14 <= i < 18 and 1 <= j < 5) or (i % 16 in range(6, 10) and 9 <= j < 13)

    s.strip(rings, (0.02, 0.55, 0.98, 0.966), skip=hole, shift=16, cap=(False, True))

    def patch(i, j):
        return (
            [rings[j][i + t] for t in range(4)]
            + [rings[j + t][i + 4] for t in range(4)]
            + [rings[j + 4][i + 4 - t] for t in range(4)]
            + [rings[j + 4 - t][i] for t in range(4)]
        )

    crotch = s.points(
        (0, 80 * cos(a), 62 - 5 * sin(a)) for a in np.arange(1, 8) * pi / 8
    )
    for sign, side in sides:
        off = 0 if sign == 1 else 0.24
        rows = [[rings[0][sign * i] for i in range(17)] + crotch]
        # Small paw, wide ball and nearly flat plantar surface.
        for x, y, z, w, d, p in [
            (56, -2, 67, 55, 75, 0.91),
            (61, -1, 50, 44, 55, 0.95),
            (64, 4, 33, 38, 45, 0.93),
            (65, -1, 26, 39, 46, 0.88),
            (66, -13, 20, 44, 58, 0.78),
            (67, -14, 7, 46, 62, 0.71),
            (67, -14, 1, 45, 61, 0.71),
            (67, -14, 0, 40, 56, 0.71),
            (67, -14, 0, 26, 40, 0.77),
        ]:

            def leg(a, sign=sign, x=x, y=y, z=z, w=w, d=d, p=p):
                return (sign * (x + w * sp(sin(a), p)), y - d * sp(cos(a), p), z)

            rows.append(s.points(leg((i - 2) * TAU / 24) for i in range(24)))
        s.strip(rows, (0.48 + off, 0.04, 0.70 + off, 0.22), cap=(False, True))

        loop = patch(6 if sign == 1 else 22, 9)
        if sign < 0:
            loop = [loop[(4 - i) % 16] for i in range(16)]
        rows = [loop]
        for x, y, z, radius, depth, angle in [
            (87, 1, 269, 31, 29, 8),
            (100, 0, 258, 30, 28, 28),
            (114, -4, 240, 28, 27, 47),
            (125, -10, 222, 25, 25, 58),
            (134, -16, 202, 22, 23, 64),
            (138, -22, 190, 19, 21, 74),
            (139, -25, 178, 18, 20, 89),
            (137, -26, 166, 15, 18, 108),
            (133, -26, 159, 10, 14, 116),
            (130, -25, 157, 5, 9, 119),
        ]:

            def arm(
                a, radius=radius, angle=angle, sign=sign, x=x, y=y, z=z, depth=depth
            ):
                k = radius * sin(a)
                return (
                    sign * (x + sin(angle * pi / 180) * k),
                    y - depth * cos(a),
                    z + cos(angle * pi / 180) * k,
                )

            rows.append(s.points(arm((-i - 2) * TAU / 16) for i in range(16)))
        s.strip(rows, (0.48 + off, 0.29, 0.70 + off, 0.48), cap=(False, True))

    # Each tail ring lies normal to the spine, with a parallel left-right axis.
    rows = [patch(14, 1)]
    for x, y, z, w, h, yaw, pitch in [
        (0, 114, 129, 50, 53, 2, -16),
        (3, 135, 118, 52, 52, 12, -14),
        (16, 164, 112, 54, 52, 24, -10),
        (36, 198, 107, 53, 52, 37, -2),
        (64, 231, 107, 52, 50, 48, 7),
        (98, 254, 109, 52, 48, 65, 14),
        (139, 269, 122, 48, 43, 75, 16),
        (179, 277, 135, 43, 37, 80, 14),
        (215, 298, 143, 37, 30, 71, 7),
        (245, 311, 146, 29, 22, 64, -5),
        (270, 328, 144, 17, 13, 55, -18),
        (283, 339, 139, 8, 6, 52, -28),
        (286, 342, 137, 3, 2, 52, -28),
    ]:
        a = yaw * pi / 180
        b = pitch * pi / 180

        def tail(t, w=w, h=h, x=x, y=y, z=z, a=a, b=b):
            dx, dz = w * cos(t), h * sin(t)
            return (
                x + dx * cos(a) - dz * sin(b) * sin(a),
                y - dx * sin(a) - dz * sin(b) * cos(a),
                z + dz * cos(b),
            )

        rows.append(s.points(tail(-(i + 2) * TAU / 16) for i in range(16)))
    s.strip(rows, (0.02, 0.04, 0.45, 0.48), cap=(False, True))
    # Relax the collar, haunch and shoulder transitions across the shared loops.
    adjacency = [set() for p in s.v]
    for f in s.f:
        for a, b in zip(f, f[1:] + f[:1]):
            adjacency[a].add(b)
            adjacency[b].add(a)
    for _ in range(3):
        prev = [Vector(v) for v in s.v]
        for i, here in enumerate(prev):
            x, y, z = here
            if not adjacency[i]:
                continue
            wt = 0.51 * exp(-(((z - 83) / 36) ** 2)) if y < 107 else 0
            if z > 205 and abs(x) > 44:
                wt = 0.56 * exp(-(((z - 266) / 60) ** 2))
            if y >= 90 and y < 165 and z < 195:
                wt = 0.45
            avg = sum((prev[k] for k in adjacency[i]), Vector()) / len(adjacency[i])
            s.v[i] = here.lerp(avg, wt if z > 33 else 0)
    return s.object("Ottie | continuous coat", coat_paint(), body, 2)


make_body()
paw = material("Mocha | toes", "6b3726", velvet=0.07)
for sign, side in sides:
    for i, (x, y, w, z) in enumerate(
        [(40, -65, 18, 35), (67, -70, 18, 36), (94, -62, 17, 32)]
    ):
        # Flatten the contact area without protruding below the sole.
        oval(
            f"Toe {i + 1}.{side}",
            paw,
            body,
            (sign * x, y, z * 0.5 + 0.18),
            (w, 21, z * 0.5),
            0.80,
            16,
            12,
            2,
        )
    strand(
        "Thumb." + side,
        paw,
        body,
        [
            (sign * x, y, z, w, d)
            for x, y, z, w, d in [
                (139, -28, 198, 5, 6),
                (133, -35, 190, 11, 10),
                (126, -41, 180, 10, 10),
                (123, -42, 173, 7, 7),
                (123, -41, 171, 3, 3),
            ]
        ],
    )


head_sections = [
    (313, 24, 23, -23),
    (317, 49, 61, -23),
    (324, 75, 88, -20),
    (336, 102, 105, -17),
    (353, 121, 119, -13),
    (375, 134, 130, -7),
    (392, 134, 129, 0),
    (405, 131, 130, 2),
    (419, 130, 127, 2),
    (435, 129, 123, 4),
    (452, 126, 123, 5),
    (467, 123, 121, 5),
    (484, 119, 110, 7),
    (501, 111, 104, 7),
    (517, 98, 94, 7),
    (533, 79, 78, 6),
    (546, 53, 54, 5),
    (552, 31, 33, 5),
    (554, 12, 14, 5),
]


def head_paint():
    u, v = grid(1024, 768)
    a = (u - 0.5) * TAU
    z = np.interp(
        v, np.linspace(0.04, 0.96, len(head_sections)), np.array(head_sections)[:, 0]
    )
    noise = brush(u, v)
    fur = mix(
        rgb("75371c"), rgb("bd6c36"), 0.15 + 0.59 * soft(387, 555, z) + 0.17 * np.cos(a)
    )
    # Light muzzle sweeps back toward the nape and up beneath the cheek tufts.
    boundary = 366 + 48 * np.cos(a) + 9 * np.cos(2 * a) - 31 * np.exp(-a * a / 0.050)
    boundary += 2 * np.sin(a * 13) + noise * 98
    cream = mix(
        rgb("dc9662"), rgb("f7be81"), 0.72 + 0.27 * np.cos(a) + 0.12 * np.cos(z * 0.105)
    )
    fur = mix(fur, cream, soft(boundary + 10, boundary - 10, z))
    mask = np.exp(-(((abs(a) - 0.44) / 0.41) ** 2) - ((z - 433) / 40) ** 2)
    return packed_image(
        "Face and bib", mix(fur, rgb("6d3626"), mask * 0.62) + noise[..., None]
    )


def skull(row):
    z, rx, ry, y = row

    def point(a):
        x = rx * sin(a)
        f = cos(a)
        dent = (
            10 * exp(-(((abs(x) - 55) / 28) ** 2) - ((z - 436) / 24) ** 2)
            if f > 0
            else 0
        )
        return (x, y - ry * f * (1 + 0.275 * sin(a) ** 2) + dent, z)

    return point


headmat = material("Walnut | mask", "ad6238", image=head_paint(), velvet=0.105)
sweep(
    "Head | face and nape",
    headmat,
    face,
    [skull(k) for k in head_sections],
    56,
    2,
    shift=28,
)
cream = material("Biscuit | cheeks", "efb476", velvet=0.11)
muzzle = material("Vanilla | muzzle", "ffce90", velvet=0.09)
sepia = material("Cocoa | smile", "451e16", 0.62)
nose = material("Chestnut | nose", "592b20", 0.36, coat=0.13)
nostril = material("Nostril", "23100d")
tooth = material("Porcelain", "fff4d8", 0.35)
brow = material("Cocoa | brows", "71371e", 0.65, velvet=0.08)
shell = material("Lacquer | frames", "211e22", 0.32, coat=0.24)
hinge = material("Graphite | hinges", "373034", 0.31, coat=0.22)
white = material("Ivory | sclera", "fff4eb", 0.32)
spark = material("Pin light", "fff9ed", 0.24, glow=0.72)


def iris_paint():
    u, v = grid(512, 192)
    a = u * TAU
    r = np.clip((v - 0.04) / 0.63, 0, 1)
    grain = (
        0.08 * np.sin(a * 39 + 4 * r)
        + 0.04 * np.cos(a * 83 - 7 * r)
        + 0.11 * np.cos(a * 23 + 2 * r)
    )
    honey = (0.45 - 0.46 * np.sin(a)) * (0.36 + 0.75 * r) + grain
    hue = mix(rgb("4c1e0b"), rgb("ffa91c"), honey)
    hue = mix(hue, rgb("210f0a"), soft(0.84, 0.99, r))
    hue = mix(rgb("160e14"), hue, soft(0.626, 0.67, r))
    return packed_image("Amber starburst", hue)


iris = material("Amber | eyes", "93552c", 0.3, image=iris_paint(), coat=0.09)
for s, side in sides:
    oval(
        "Sclera." + side,
        white,
        eyes,
        (s * 54, -94, 436),
        (36, 29, 31),
        n=32,
        m=18,
        sub=2,
    )

    # Iris follows the curvature of the sclera, with a slight inward gaze.
    def eyeball(x, z):
        return -94 - 29 * sqrt(
            max(0.04, 1 - ((x - 54) / 36) ** 2 - ((z - 436) / 31) ** 2)
        )

    def iris_section(r, behind=False, s=s):
        def pt(a):
            x = 50.5 + 19.9 * r * cos(a)
            z = 435 + 20.7 * r * sin(a)
            y = eyeball(x, z) + (5 if behind else -1.2 - 1.6 * (1 - r * r))
            return (s * x, y, z)

        return pt

    radii = [0.015, 0.16, 0.32, 0.48, 0.62, 0.76, 0.88, 0.97, 1]
    rows = [iris_section(r) for r in radii] + [
        iris_section(r, True) for r in [1, 0.71, 0.4, 0.08]
    ]
    sweep(
        "Honey." + side,
        iris,
        eyes,
        rows,
        32,
        1,
        levels=[r * 0.68478 for r in radii] + [0.72, 0.8, 0.9, 1],
    )
    for j, (ix, iz, r) in enumerate(
        [(50.5 - 7 * s, 444, 3.7), (50.5 + 8 * s, 442.5, 1.40)]
    ):
        oval(
            f"Glint {j + 1}.{side}",
            spark,
            eyes,
            (ix * s, eyeball(ix, iz) - 2.7, iz),
            (r, r * 0.61, r),
            n=12,
            m=8,
        )
    # Top lid folds over the white.
    strand(
        "Eyelid." + side,
        sepia,
        eyes,
        [
            (s * x, y, z, w, w)
            for x, y, z, w in [
                (19, -114, 435, 0.8),
                (21, -114, 449, 2),
                (33, -112, 461, 4.2),
                (52, -109, 466, 5),
                (69, -106, 464, 4.5),
                (87, -98, 449, 3),
                (90, -96, 433, 0.75),
            ]
        ],
        n=10,
    )
    strand(
        "Brow." + side,
        brow,
        face,
        [
            (s * x, y, z, w, d)
            for x, y, z, w, d in [
                (28, -101, 490, 2, 2),
                (37, -102, 501, 8, 6),
                (57, -94, 509, 9, 7),
                (76, -82, 506, 7, 6),
                (91, -66, 493, 2, 3),
            ]
        ],
    )

    # The frames bow back toward the hinges to follow the cheeks.
    def rim(a, s=s):
        def point(t):
            r = 50.4 + 7.75 * sp(cos(t), 0.52)
            x = 66 + r * cos(a)
            return (
                s * x,
                -145 + 0.00168 * x * x + 7 * sp(sin(t), 0.52),
                448 + r * sin(a),
            )

        return point

    sweep(
        "Orbit." + side,
        shell,
        specs,
        [rim(TAU * i / 48) for i in range(48)],
        12,
        2,
        closed=True,
    )

    def arm_section(x, y, z, w, h, s=s):
        return lambda a: (s * (x + w * sp(cos(a), 0.41)), y, z + h * sp(sin(a), 0.41))

    sweep(
        "Temple." + side,
        shell,
        specs,
        [
            arm_section(*row)
            for row in [
                (118, -129, 452, 5, 10),
                (119, -128, 452, 11, 14),
                (122, -124, 452, 11, 15),
                (128, -114, 451, 8, 13),
                (131, -105, 450, 7, 12),
                (132, -84, 446, 6.5, 12),
                (132, -47, 437, 6.5, 12),
                (132, -13, 429, 7, 14),
                (131, 17, 421, 7, 15),
                (129, 38, 416, 6, 14),
                (128, 42, 415, 5, 12),
                (127, 44, 415, 3, 9),
            ]
        ],
        16,
    )
    oval("Hinge." + side, hinge, specs, (132 * s, -108, 450), (7.9, 4, 13.6), 0.35)
strand(
    "Keyhole bridge",
    shell,
    specs,
    [
        (-17, -144, 452, 7, 6),
        (-11, -145, 457, 8, 7),
        (0, -146, 461, 7, 7),
        (11, -145, 457, 8, 7),
        (17, -144, 452, 7, 6),
    ],
    n=12,
    p=0.55,
)

for s, side in sides:
    oval(
        "Muzzle." + side,
        muzzle,
        face,
        (s * 20, -126, 384.5),
        (32, 25, 16.5),
        0.90,
        24,
        16,
        2,
    )
    oval(
        "Incisor." + side,
        tooth,
        face,
        (s * 7.7, -136, 370),
        (7.9, 7, 10),
        0.43,
        16,
        12,
        2,
    )
    strand(
        "Smile." + side,
        sepia,
        face,
        [
            (s * x, y, z, w, w)
            for x, y, z, w in [
                (0, -139, 373, 1.7),
                (12, -141, 370, 2.2),
                (27, -139, 368.4, 2.5),
                (41, -135, 373, 2.4),
                (51, -130, 380, 1.8),
                (55, -125, 385, 0.6),
            ]
        ],
        n=8,
    )
    for j, (x, z, r) in enumerate([(29, 391, 1.3), (37, 387, 1.1), (29, 383, 1)]):
        y = (
            -127
            - 24
            * (1 - (abs(x - 20) / 32) ** 2.22 - (abs(z - 384.5) / 16.5) ** 2.22) ** 0.45
        )
        oval(
            f"Freckle {j + 1}.{side}",
            brow,
            face,
            (s * x, y, z),
            (r, r * 0.68, r),
            n=8,
            m=6,
        )


def nose_row(z, w, d, y):
    return lambda a: (w * sp(sin(a), 0.86), y - d * cos(a), z)


sweep(
    "Nose",
    nose,
    face,
    [
        nose_row(*row)
        for row in [
            (381, 5, 6, -153),
            (384, 10, 10, -153),
            (390, 21, 14, -152),
            (397, 28, 19, -153),
            (405, 24, 18, -152),
            (412, 17, 14, -150),
            (414, 8, 7, -149),
        ]
    ],
    28,
    2,
)
for s, side in sides:
    oval(
        "Nostril." + side,
        nostril,
        face,
        (s * 14, -165.8, 393),
        (4.5, 2.8, 4.0),
        n=14,
        m=10,
    )


def ear_paint():
    _, v = grid(256, 256)
    return packed_image(
        "Ear cups",
        mix(
            mix(rgb("733222"), rgb("a25127"), soft(0.13, 0.37, v)),
            rgb("8a4124"),
            soft(0.55, 0.9, v),
        ),
    )


ears = material("Cinnamon | ears", "a4562d", image=ear_paint(), velvet=0.1)
for s, side in sides:

    def ear_section(w, h, d, s=s):
        def pt(a):
            b = w * cos(a)
            return (
                s * (118 + 0.86 * b + 0.51 * d),
                29 + 0.51 * b - 0.86 * d,
                461 + h * sin(a) + b * 0.14,
            )

        return pt

    sweep(
        "Ear." + side,
        ears,
        face,
        [
            ear_section(*row)
            for row in [
                (3, 4, 5),
                (12, 13, 6),
                (18, 19, 13),
                (18, 20, 22),
                (24, 26, 27),
                (30, 31, 23),
                (34, 34, 12),
                (34, 34, 0),
                (31, 32, -11),
                (23, 24, -21),
                (11, 12, -24),
                (5, 5, -24),
            ]
        ],
        24,
    )
    for j, rows in enumerate(
        [
            [
                (53, -105, 386, 19, 12),
                (77, -97, 387, 28, 28),
                (103, -76, 390, 25, 32),
                (124, -45, 385, 16, 23),
                (135, -23, 373, 1.2, 3),
            ],
            [
                (45, -107, 367, 12, 12),
                (72, -93, 366, 23, 26),
                (97, -78, 366, 21, 31),
                (122, -51, 359, 17, 28),
                (126, -32, 343, 1.5, 4),
            ],
            [
                (37, -99, 357, 11, 13),
                (66, -88, 352, 22, 22),
                (85, -76, 350, 18, 22),
                (101, -50, 340, 12, 19),
                (110, -26, 331, 2, 4),
            ],
        ]
    ):
        strand(
            f"Ruff {j + 1}.{side}",
            cream,
            locks,
            [(s * x, y, z, w, d) for x, y, z, w, d in rows],
            axis=(0.68 * s, -0.74, 0),
        )

auburn = material("Chestnut | crown", "ab582b", velvet=0.12)
sun = material("Amber | crown", "be6837", velvet=0.13)
low = material("Walnut | crown", "954620", velvet=0.11)
crest = [
    [
        (-78, -13, 506, 9, 22),
        (-61, -8, 542, 20, 35),
        (-29, -4, 562, 22, 33),
        (7, 20, 576, 12, 22),
        (38, 50, 581, 1.1, 2),
    ],
    [
        (-67, -28, 515, 10, 22),
        (-37, -36, 541, 23, 32),
        (2, -22, 558, 21, 30),
        (44, -7, 560, 14, 20),
        (81, 57, 547, 1, 2),
    ],
    [
        (-46, -54, 512, 15, 20),
        (-15, -64, 534, 18, 25),
        (32, -53, 542, 19, 26),
        (69, -34, 537, 14, 24),
        (99, 28, 522, 1, 2),
    ],
    [(-69, -42, 518, 9, 17), (-43, -76, 526, 14, 16), (-29, -94, 491, 1, 3)],
    [
        (-39, -57, 518, 12, 14),
        (6, -83, 528, 15, 16),
        (54, -78, 533, 10, 11),
        (82, -63, 524, 1, 2),
    ],
    [
        (-43, 19, 536, 14, 20),
        (-3, 49, 547, 23, 36),
        (62, 73, 545, 19, 24),
        (99, 85, 515, 1, 2),
    ],
    [
        (-26, 69, 528, 17, 13),
        (27, 89, 517, 24, 19),
        (83, 98, 501, 18, 24),
        (110, 89, 466, 2, 4),
    ],
    [
        (-12, 70, 525, 19, 21),
        (4, 105, 503, 24, 16),
        (46, 128, 483, 20, 15),
        (57, 123, 447, 2, 4),
    ],
    [
        (-39, 28, 537, 11, 19),
        (-54, 54, 519, 23, 31),
        (-73, 84, 493, 18, 28),
        (-87, 98, 463, 1, 2),
    ],
    [
        (-35, 82, 506, 12, 22),
        (-39, 98, 496, 21, 21),
        (-29, 115, 473, 21, 15),
        (-2, 127, 435, 1, 2),
    ],
    [(-30, 89, 500, 12, 17), (-48, 98, 480, 21, 18), (-66, 112, 450, 1, 2)],
    [(16, 77, 505, 12, 17), (63, 92, 480, 22, 16), (94, 97, 448, 1, 2)],
]
for i, guide in enumerate(crest):
    strand(
        f"Crown {i + 1:02d}",
        [sun, auburn, sun, low, auburn, auburn, low, low, auburn, low, auburn, auburn][
            i
        ],
        locks,
        guide,
    )


# Keep component pivots local, with a single turn control at ground level.
control = bpy.data.objects.new("Turn Ottie", None)
actor.objects.link(control)
control.empty_display_size = 0.08
for part in list(actor.all_objects):
    if part == control:
        continue
    part.parent = control
    if part.name.startswith("Ottie |"):
        continue
    origin = sum((Vector(p) for p in part.bound_box), Vector()) / 8
    for vertex in part.data.vertices:
        vertex.co -= origin
    part.location = origin
control.select_set(True)
bpy.context.view_layer.objects.active = control


def item(name, data, loc):
    obj = bpy.data.objects.new(name, data)
    studio.objects.link(obj)
    obj.location = loc
    return obj


def aim(obj, target):
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


def softbox(name, pos, power, size, tint):
    lamp = bpy.data.lights.new(name, "AREA")
    lamp.energy = power
    lamp.shape = "DISK"
    lamp.size = size
    lamp.color = tint
    light = item(name, lamp, pos)
    aim(light, (0, 0, 0.66))


def camera(name, az, el, scale, center=(0, 0, 0.58)):
    a, b = math.radians(az), math.radians(el)
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = scale
    data.lens = 58
    pos = Vector(center) + 4 * Vector((-sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
    obj = item(name, data, pos)
    aim(obj, center)
    return obj


camera("Front", 0, 3, 1.38, (0.058, 0, 0.59))
camera("Profile", 90, 3, 1.38, (0, 0.114, 0.59))
camera("Rear", 180, 3, 1.38, (0.06, 0, 0.58))
camera("Three quarter", 34, 5, 1.40)
scene.camera = camera("Portrait", -17, 5, 1.41, (0.176, 0, 0.59))
camera("Face detail", 12, 3, 0.765, (0, -0.09, 0.879))
camera("Chase", 180, 16, 1.76, (0.08, 0, 0.59))
orbit_center = (0.115, 0.125, 0.585)
orbit = camera("Orbit", -17, 6, 1.66, orbit_center)
pivot = item("Studio orbit", None, orbit_center)
orbit.parent = pivot
orbit.location -= Vector(orbit_center)
for frame, theta in [(1, 0), (121, TAU)]:
    pivot.rotation_euler.z = theta
    pivot.keyframe_insert("rotation_euler", index=2, frame=frame)
action = pivot.animation_data.action
for curve in action.layers[0].strips[0].channelbags[0].fcurves:
    for point in curve.keyframe_points:
        point.interpolation = "LINEAR"
scene.frame_set(1)
softbox("Softbox | window", (-1.95, -2.45, 3.3), 246, 1.85, (1, 0.87, 0.75))
softbox("Softbox | bounce", (2.4, -1.5, 1.64), 74, 2.1, (0.8, 0.90, 1))
softbox("Softbox | sun", (0.8, 1.6, 2.7), 320, 1.35, (1, 0.72, 0.46))
softbox("Softbox | edge", (-1.72, 1.1, 1.5), 68, 1.1, (0.86, 0.89, 1))
floor = bpy.data.meshes.new("Sweep")
floor.from_pydata(
    [(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)]
)
floor.materials.append(material("Studio | chalk", "bbaea6", 0.87, glow=0.34))
item("Studio floor", floor, (0, 0, -0.00012))
world = bpy.data.worlds.new("Studio sky")
scene.world = world
world.node_tree.nodes.get("Background").inputs[0].default_value = (0.84, 0.85, 0.95, 1)
world.node_tree.nodes.get("Background").inputs[1].default_value = 0.43
scene.render.engine = "CYCLES"
scene.cycles.samples = 40
scene.cycles.max_bounces = 5
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.48
scene.render.resolution_x = scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.fps = 24
scene.frame_end = 120
for obj in studio.objects:
    obj.hide_set(True)
for sc in bpy.data.screens:
    for area in sc.areas:
        if area.type != "VIEW_3D":
            continue
        view = area.spaces.active
        view.region_3d.view_location = (0.064, 0, 0.58)
        view.region_3d.view_rotation = scene.camera.rotation_euler.to_quaternion()
        view.region_3d.view_distance = 2.45
        view.region_3d.view_perspective = "ORTHO"
        view.overlay.show_overlays = False
        view.show_gizmo = True
        view.shading.type = "MATERIAL"
        view.shading.studio_light = "studio.exr"
        view.shading.studiolight_background_alpha = 0
        view.shading.studiolight_rotate_z = 0.35
bpy.context.preferences.filepaths.save_version = 0
scene["Reference"] = "Storybook v2 | 05-storybook-v2-turnaround.png"
scene["Axes"] = "Forward -Y | Up Z | Origin between paws"
dest = WORK / "draft.blend" if DRAFT else ROOT / "Art" / "Characters" / "Ottie.blend"
dest.parent.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
