"""Editable plant shapes. Local +X points away from a trail on the right.

Everything is in meters with the origin where the plant meets the ground. Copies
face the other bank with a half turn, so no placement needs a negative scale.
"""

from math import pi, tau

import bpy
import numpy as np
from grove_forest import CHART, GRAIN, ROOTS, WASH
from ottie_coat import mix, rgb, soft

UP = np.array([0.0, 0.0, 1.0])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def noise(p, scale, seed):
    """A soft, irregular field between about -1 and 1."""
    rng = np.random.default_rng(seed)
    total = 0
    for i in range(6):
        way = unit(rng.normal(size=3)) * scale * (1 + 0.45 * i)
        total = total + np.sin(p @ way + rng.uniform(0, tau)) / (1 + 0.35 * i)
    return total / 3.2


def spline(knots, count):
    """Even samples through the control points, including radius if it is given."""
    k = np.asarray(knots, float)
    k = np.vstack((2 * k[0] - k[1], k, 2 * k[-1] - k[-2]))
    at = np.linspace(0, len(k) - 3 - 1e-9, count)
    i, t = at.astype(int), (at % 1)[:, None]
    a, b, c, d = k[i], k[i + 1], k[i + 2], k[i + 3]
    return b + 0.5 * t * (
        c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))
    )


def frames(center):
    """Carry one pair of cross-section axes along the curve without extra roll."""
    along = unit(np.gradient(center, axis=0))
    side = np.zeros_like(center)
    first = np.array([0, 1, 0]) if abs(along[0, 1]) < 0.9 else np.array([1, 0, 0])
    last = unit(np.cross(along[0], first))
    for i, t in enumerate(along):
        last = unit(last - t * (last @ t))
        side[i] = last
    return along, side, np.cross(along, side)


class Clay:
    """Collect the parts of one plant in a single mesh."""

    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)
        self.points, self.tones, self.normals, self.roots = [], [], [], []
        self.faces, self.slots, self.materials = [], [], []
        self.charts, self.covers = [], []
        self.size = 0

    def add(
        self, points, faces, tone, material, normal=None, root=None, uv=None, cover=None
    ):
        points = np.asarray(points, float).reshape(-1, 3)
        n = len(points)
        if material not in self.materials:
            self.materials.append(material)
        self.points.append(points)
        self.tones.append(np.broadcast_to(tone, (n, 3)))
        # Zero keeps the computed normal.
        self.normals.append(np.zeros((n, 3)) if normal is None else normal)
        self.roots.append(np.zeros(n, bool) if root is None else root)
        faces = np.asarray(faces, np.int32) + self.size
        self.faces.append(faces)
        self.slots.append(np.full(len(faces), self.materials.index(material)))
        self.charts.append(np.zeros((faces.size, 2)) if uv is None else uv)
        # Alpha blends the bark or felt swatch into the moss swatch.
        self.covers.append(np.zeros(n) if cover is None else cover)
        self.size += n

    def grid(self, points, tone, material, wrap=False, root=None, uv=None, cover=None):
        """Quads over a sheet of points. A wrapped chart has one extra column."""
        rows, cols = points.shape[:2]
        i = np.arange(rows * cols).reshape(rows, cols)
        j = np.roll(i, -1, axis=1) if wrap else i[:, 1:]
        i = i if wrap else i[:, :-1]
        quads = np.stack((i[:-1], j[:-1], j[1:], i[1:]), axis=-1).reshape(-1, 4)
        if uv is not None:
            chart = np.stack((uv[:-1, :-1], uv[:-1, 1:], uv[1:, 1:], uv[1:, :-1]), 2)
            uv = chart.reshape(-1, 2)
        self.add(points, quads, tone.reshape(-1, 3), material, None, root, uv, cover)

    def close(self, ring, tone, material):
        """A shallow cone across an open end."""
        n = len(ring)
        points = np.vstack((ring, ring.mean(axis=0)))
        fan = np.stack((np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)), axis=-1)
        self.add(points, fan, tone, material)

    def tube(
        self,
        knots,
        paint,
        material,
        *,
        count=48,
        sides=28,
        flutes=5,
        twist=0.0,
        rough=0.1,
        moss=None,
        rooted=True,
        seed=0,
    ):
        """A tapered limb. Ridges wind around it and catch the lighter paint."""
        path = spline(knots, count)
        center, radius = path[:, :3], np.maximum(path[:, 3], 0.002)
        _, side, up = frames(center)
        a = np.linspace(0, tau, sides, endpoint=False)
        t = np.linspace(0, 1, count)[:, None]
        phase = self.rng.uniform(0, tau, 3)
        wind = twist * tau * t + 0.35 * np.sin(5 * t + phase[0])
        ridge = (
            0.58 * np.cos(flutes * a + wind * flutes + phase[0])
            + 0.28 * np.cos((2 * flutes + 1) * a + wind * 2 * flutes + phase[1])
            + 0.16 * np.cos((3 * flutes + 2) * a + wind * 3 * flutes + phase[2])
        )
        ridge = 1 - 2 * (0.5 - 0.5 * np.clip(ridge, -1, 1)) ** 1.6
        out = np.cos(a)[:, None] * side[:, None] + np.sin(a)[:, None] * up[:, None]
        points = (
            center[:, None] + out * (radius[:, None] * (1 + rough * ridge))[:, :, None]
        )
        grain = noise(points, 2.1 / max(radius.max(), 0.05), seed + 5)
        dark, light = paint(t) if callable(paint) else paint
        tone = mix(dark, light, np.clip(0.5 + 0.45 * ridge + 0.16 * grain, 0, 1))
        mask = np.zeros((count, sides))
        if moss:
            cover = moss.get("cover", 0.25)
            patch = noise(points, moss.get("scale", 0.9), seed + 9)
            # Moss also spills down the two broad faces of an arch.
            facing = out[:, :, 2] + moss.get("spill", 0) * abs(out[:, :, 1])
            mask = soft(cover, cover + 0.34, facing + 0.33 * patch)
            mask = mask * soft(0, 0.05, t) * soft(1, 0.96, t)
            swell = 0.8 + 0.6 * noise(points, moss.get("clump", 5.5), seed + 13)
            points = points + out * (mask * moss["thick"] * swell)[:, :, None]
            lift = np.clip(
                0.42 + 0.42 * out[:, :, 2] + 0.3 * patch + 0.3 * (swell - 0.8), 0, 1
            )
            green = mix(rgb(moss["low"]), rgb(moss["high"]), lift)
            tone = mix(tone, green, mask)
        root = np.zeros((count, sides), bool)
        root[0] = rooted
        # Whole turns of bark around the limb, and true meters along it.
        turns = max(1, round(tau * radius.mean() / GRAIN))
        step = np.linalg.norm(np.diff(center, axis=0), axis=1)
        chart = np.meshgrid(
            np.linspace(0, turns, sides + 1), np.r_[0, np.cumsum(step)] / GRAIN
        )
        chart = np.stack(chart, axis=-1)
        chart[..., 0] += twist * turns * t
        self.grid(
            points,
            np.clip(tone, 0, 1),
            material,
            wrap=True,
            root=root.ravel(),
            uv=chart,
            cover=mask.ravel(),
        )
        self.close(points[-1], np.clip(tone[-1].mean(axis=0), 0, 1), material)
        if moss and moss.get("tufts"):
            self.tufts(points, out, mask, tone, moss)
        return points, out

    def tufts(self, points, out, mask, tone, moss):
        """Short overlapping leaflets turn the smooth moss into a plush pile."""
        weight = np.clip(mask - 0.35, 0, None).ravel()
        if weight.sum() < 1:
            return
        n = moss["tufts"]
        pick = self.rng.choice(weight.size, n, p=weight / weight.sum())
        p, normal = points.reshape(-1, 3)[pick], out.reshape(-1, 3)[pick]
        size = moss.get("leaf", 0.15) * self.rng.uniform(0.7, 1.3, n)
        p = p + self.rng.normal(0, 0.05, (n, 3)) - normal * 0.03
        fall = unit(-UP - normal * (normal @ -UP)[:, None] + 1e-4)
        way = unit(fall + self.rng.normal(0, 0.55, (n, 3)) + normal * 0.55)
        # Start from the pad's own color so the pile melts into the moss.
        tone = tone.reshape(-1, 3)[pick] * self.rng.uniform(0.92, 1.12, n)[:, None]
        self.leaves(
            p, way, normal, size, tone * 0.55, tone * 0.82, "Moss pile", TUFT, normal
        )

    def leaves(self, base, way, up, size, inner, outer, material, shape, normal=None):
        """Place a batch of cupped leaves. Base and tip colors blend along each one."""
        way, n = unit(np.asarray(way, float)), len(base)
        side = unit(np.cross(way, up))
        up = np.cross(side, way)
        k, c = np.meshgrid(shape["rows"], shape["across"], indexing="ij")
        w = np.interp(k, shape["rows"], shape["width"])
        rise = shape["cup"] * abs(c) * w - shape["droop"] * k**2
        reach = k - shape.get("round", 0) * abs(c) ** 2 * k**2
        reach = reach - shape.get("notch", 0) * (1 - abs(c)) ** 1.5 * k**6
        size = np.broadcast_to(size, n)[:, None, None, None]
        points = base[:, None, None] + size * (
            reach[..., None] * way[:, None, None]
            + (c * w)[..., None] * side[:, None, None]
            + rise[..., None] * up[:, None, None]
        )
        rows, cols = k.shape
        i = np.arange(rows * cols).reshape(rows, cols)
        quad = np.stack((i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]), axis=-1)
        faces = quad.reshape(1, -1, 4) + np.arange(n)[:, None, None] * rows * cols
        inner = np.broadcast_to(inner, (n, 3))[:, None, None]
        outer = np.broadcast_to(outer, (n, 3))[:, None, None]
        # A pale vein on the fold and a slightly darker margin.
        vein = 1 + shape.get("vein", 0.08) * (0.5 - abs(c))[..., None]
        tone = np.clip(mix(inner, outer, k**0.8) * vein, 0, 1)
        shade = up if normal is None else unit(normal + 0.45 * up)
        shade = (
            shade[:, None, None]
            - 0.3 * shape["cup"] * c[..., None] * (side[:, None, None])
        )
        self.add(
            points,
            faces.reshape(-1, 4),
            tone.reshape(-1, 3),
            material,
            normal=unit(np.broadcast_to(shade, points.shape)).reshape(-1, 3),
        )

    def ball(self, center, radii, tone, material, rows=9, cols=14, lumps=0.0, seed=0):
        """A closed pebble or pad. `tone` may depend on the outward direction."""
        v, u = np.meshgrid(
            np.linspace(0.001, pi - 0.001, rows),
            np.linspace(0, tau, cols, endpoint=False),
            indexing="ij",
        )
        out = np.stack((np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v)), -1)
        r = 1 + lumps * noise(out, 3.2, seed)
        points = np.asarray(center) + out * np.asarray(radii) * r[..., None]
        shade = tone(out) if callable(tone) else np.broadcast_to(tone, out.shape)
        self.grid(points[:, ::-1], np.clip(shade, 0, 1)[:, ::-1], material, wrap=True)

    def make(self, name):
        data = bpy.data.meshes.new(name)
        points = np.concatenate(self.points)
        faces = [f.tolist() for block in self.faces for f in block]
        data.from_pydata(points.tolist(), [], faces)
        for material in self.materials:
            data.materials.append(bpy.data.materials[f"Forest | {material}"])
        data.polygons.foreach_set("material_index", np.concatenate(self.slots))
        data.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        dye = data.color_attributes.new(name=WASH, type="BYTE_COLOR", domain="POINT")
        rgba = np.column_stack(
            (np.concatenate(self.tones), np.concatenate(self.covers))
        )
        dye.data.foreach_set(
            "color_srgb", np.clip(rgba, 0, 1).astype(np.float32).ravel()
        )
        chart = data.uv_layers.new(name=CHART)
        chart.uv.foreach_set(
            "vector", np.concatenate(self.charts).astype(np.float32).ravel()
        )
        data.update()
        data.normals_split_custom_set_from_vertices(
            np.concatenate(self.normals).tolist()
        )
        obj = bpy.data.objects.new(name, data)
        root = np.flatnonzero(np.concatenate(self.roots))
        obj.vertex_groups.new(name=ROOTS).add(root.tolist(), 1, "REPLACE")
        return obj


THREE = (-1, 0, 1)
LEAF = {
    "rows": (0, 0.22, 0.52, 0.8, 1),
    "width": (0.05, 0.31, 0.45, 0.36, 0.07),
    "across": THREE,
    "cup": 0.24,
    "droop": 0.22,
}
TUFT = {
    "rows": (0, 0.55, 1),
    "width": (0.14, 0.30, 0.04),
    "across": THREE,
    "cup": 0.2,
    "droop": 0.35,
}
PINNA = {
    "rows": (0, 0.45, 1),
    "width": (0.10, 0.19, 0.02),
    "across": THREE,
    "cup": 0.15,
    "droop": 0.2,
}
CLOVER = {
    "rows": (0, 0.2, 0.45, 0.7, 0.88, 1),
    "width": (0.03, 0.24, 0.47, 0.57, 0.50, 0.33),
    "across": (-1, -0.5, 0, 0.5, 1),
    "cup": 0.22,
    "droop": 0.18,
    "round": 0.1,
    "notch": 0.17,
    "vein": 0.26,
}
PETAL = {
    "rows": (0, 0.3, 0.65, 0.9, 1),
    "width": (0.07, 0.15, 0.2, 0.16, 0.05),
    "across": THREE,
    "cup": 0.16,
    "droop": 0.14,
    "vein": 0.03,
}


def spread(n, low=-0.45):
    """Even directions over a dome, down to the given height."""
    z = 1 - (np.arange(n) + 0.5) / n * (1 - low)
    a = np.arange(n) * pi * (3 - 5**0.5)
    r = np.sqrt(1 - z * z)
    return np.stack((r * np.cos(a), r * np.sin(a), z), axis=-1)


def foliage(clay, center, radii, count, size, palette, glow=0.0, low=-0.45):
    """Shingled leaves over a dark core. Their normals follow the round mass."""
    dark, mid, light = (rgb(c) for c in palette)
    center, radii = np.asarray(center, float), np.asarray(radii, float)
    clay.ball(center, radii * 0.86, mix(dark, mid, 0.25) * 0.8, "Leaves", 10, 16, 0.08)
    out = unit(spread(count, low) + clay.rng.normal(0, 0.09, (count, 3)))
    # Break the ball into lobes so the edge of the crown reads as clumps.
    lobe = 1 + 0.12 * noise(out, 3.4, int(clay.rng.integers(1e6)))
    base = center + out * radii * (0.80 * lobe)[:, None]
    fall = unit(-UP - out * (out @ -UP)[:, None] + 1e-3)
    way = fall * 0.75 + out * 0.62 + clay.rng.normal(0, 0.30, (count, 3))
    lift = 0.42 + 0.42 * out[:, 2] + glow + clay.rng.normal(0, 0.13, count)
    lift = np.clip(lift + 1.1 * (lobe - 1), 0, 1)
    tone = mix(mix(dark, mid, soft(0, 0.5, lift)), light, soft(0.45, 1, lift))
    clay.leaves(
        base,
        way,
        out + 0.1 * UP,
        size * clay.rng.uniform(0.78, 1.25, count),
        tone * 0.80,
        tone * 1.05,
        "Leaves",
        LEAF,
        normal=out,
    )


def stalk(clay, knots, dark, light, count=14, sides=8, rooted=True):
    return clay.tube(
        knots,
        (rgb(dark), rgb(light)),
        "Stem",
        count=count,
        sides=sides,
        flutes=3,
        rough=0.04,
        rooted=rooted,
    )
