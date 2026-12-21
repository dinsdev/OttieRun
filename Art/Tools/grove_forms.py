"""Simple editable volumes for the grove blockout. Points are (X, distance, Z)."""

from math import cos, sin, tau

import bmesh
import bpy
from mathutils import Matrix, Vector


def world(point):
    x, distance, z = point
    return Vector((x, -distance, z))


def place(group, name, position, data=None, parent=None):
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    obj.parent = parent
    obj.location = world(position)
    if data is None:
        obj.empty_display_size = 0.35
    return obj


def sphere(level):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=level, radius=1)
    bm.verts.index_update()
    points = [v.co.copy() for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return points, faces


NEAR, FAR = sphere(3), sphere(2)


def smooth_path(knots, steps):
    """Sample the center and radius together through the stated control points."""
    keys = [Vector(p) for p in knots]
    expanded = [keys[0], *keys, keys[-1]]
    for i in range(len(keys) - 1):
        a, b, c, d = expanded[i : i + 4]
        for j in range(steps):
            t = j / steps
            yield b + 0.5 * t * (
                c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))
            )
    yield keys[-1]


class Forms:
    """Keep related shapes in one mesh, with an origin at the landmark's base."""

    def __init__(self):
        self.points, self.faces, self.slots = [], [], []
        self.materials = []

    def paint(self, color):
        if color not in self.materials:
            self.materials.append(color)
        self.slots.extend(
            [self.materials.index(color)] * (len(self.faces) - len(self.slots))
        )

    def ball(self, color, center, radii, tilt=0):
        start = len(self.points)
        location = world(center)
        matrix = Matrix.Rotation(tilt, 3, "Y") @ Matrix.Diagonal(Vector(radii))
        # Keep the off-trail canopy and distant banks light for scrubbing.
        vertices, faces = FAR if center[1] > 85 or abs(center[0]) > 12 else NEAR
        self.points.extend(location + matrix @ v for v in vertices)
        self.faces.extend(tuple(i + start for i in face) for face in faces)
        self.paint(color)

    def rings(self, coords, colors):
        loops = []
        for ring in coords:
            start = len(self.points)
            self.points.extend(ring)
            loops.append(list(range(start, len(self.points))))
        self.faces.append(loops[0][::-1])
        for a, b, color in zip(loops, loops[1:], colors):
            for j in range(len(a)):
                self.faces.append((a[j - 1], a[j], b[j], b[j - 1]))
            self.paint(color)
        self.faces.append(loops[-1])
        self.paint(colors[-1])

    def sweep(self, color, knots, depth=1, steps=4, sides=16):
        """A tapered stroke through the XZ plane, with optional depth along the trail."""
        path = list(smooth_path(knots, steps))
        centers = [world(k.xyz) for k in path]
        rings = []
        for i, (k, center) in enumerate(zip(path, centers)):
            tangent = (
                centers[min(i + 1, len(path) - 1)] - centers[max(i - 1, 0)]
            ).normalized()
            across = tangent.cross(Vector((0, 1, 0))).normalized()
            along = across.cross(tangent)
            rings.append(
                [
                    center
                    + k.w
                    * (
                        along * depth * cos(tau * j / sides)
                        + across * sin(tau * j / sides)
                    )
                    for j in range(sides)
                ]
            )
        self.rings(rings, [color] * (len(rings) - 1))

    def turn(self, center, profile, tilt=0, sides=32):
        """Each (height, radius, swatch) row colors the band above it."""
        p = world(center)
        rot = Matrix.Rotation(tilt, 3, "Y")
        rings = [
            [
                p
                + rot @ Vector((r * cos(tau * j / sides), r * sin(tau * j / sides), h))
                for j in range(sides)
            ]
            for h, r, _ in profile
        ]
        self.rings(rings, [color for _, _, color in profile[:-1]])

    def make(self, group, name, origin, parent=None):
        data = bpy.data.meshes.new(name)
        base = world(origin)
        data.from_pydata([v - base for v in self.points], [], self.faces)
        for color in self.materials:
            data.materials.append(bpy.data.materials[color])
        data.polygons.foreach_set("material_index", self.slots)
        data.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        data.update()
        return place(group, name, origin, data, parent)
