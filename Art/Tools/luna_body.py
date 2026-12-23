"""Luna below the head: one distance sculpt, plus her paw pads and claws.

`body_field` covers the neck stump, chest, torso, haunches, legs, paws and
tail. Everything is in drawing units, forward is -Y and her left is +X. Limbs
are written for her left side and mirrored through abs(x). The skin sits about
4 units inside the turnaround, and closer at the paws where the fur is short.
"""

import sys
from functools import lru_cache
from itertools import pairwise
from math import pi
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_ottie_film import closed, extract, linear, outward, pebbled, smin
from ottie_groom import normalize

UNIT = 500
SIDES = ((-1, "R"), (1, "L"))
NECK, TORSO, FRONT_LEG, FRONT_PAW, HIND_LEG, HIND_PAW, TAIL = range(7)

# Lofts: a path through each form with a half width in X and a half depth in
# the plane of the path. Rows are x, y, z, width, depth.
TRUNK = (
    (0, 84, 236.6, 70, 44.5),
    (0, 52, 240.9, 78, 66),
    (0, 8, 235.8, 77, 66.5),
    (0, -40, 230.2, 75, 71.6),
    (0, -92, 237.6, 63, 59.4),
)
THROAT = (
    (0, -114, 228, 73.1, 53.4),
    (0, -116, 262, 84.9, 61.5),
    (0, -119, 296, 78, 62),
    (0, -123, 330, 63, 61.5),
    (0, -127, 362, 60.6, 60.4),
)
ARM = (
    (51.7, -91.6, 232, 31.5, 47.9),
    (51.4, -96.2, 196, 34.8, 49.2),
    (47.9, -94, 160, 37.2, 46),
    (47.4, -93.9, 120, 33.7, 39.7),
    (47.2, -95.6, 80, 31.8, 35.8),
    (46.2, -97.4, 44, 34.1, 35.4),
    (47.1, -104.7, 24, 37.8, 38.9),
)
THIGH = (
    (58.1, 86.6, 236, 42.2, 53.1),
    (57.8, 85.5, 208, 45.2, 52.3),
    (53.2, 91.6, 176, 43, 45.6),
    (53.7, 103.6, 146, 34.3, 31.5),
)
SHANK = (
    (53.5, 113.9, 138, 33.4, 30),
    (55.2, 127.4, 112, 37, 34.9),
    (57, 132.2, 82, 35.4, 36.5),
    (58.4, 133.2, 48, 40.6, 37.3),
    (61.7, 129.4, 24, 41.5, 30.6),
)
BRUSH = (
    (0, 111.3, 277.1, 38, 18.4),
    (0, 144.7, 287.3, 36, 27.6),
    (0, 167.8, 310.1, 35, 31),
    (0, 178.2, 342.9, 35, 32.5),
    (0, 183.8, 369.9, 35, 32.5),
    (0, 196.8, 393.1, 34, 30),
)
CURL = (
    (0, 189.4, 393.3, 33, 26),
    (0, 210.2, 408.1, 35, 33.5),
    (0, 238.1, 412.3, 36, 36.5),
    (0, 262, 402.2, 36, 36.5),
    (0, 278.4, 387.8, 35.5, 35),
)

# Soft masses: center, half sizes and a tilt about X in degrees.
CHEST = ((0, -118.6, 250.4), (53, 60.5, 65.4), -8)
KEEL = ((0, -90, 191.4), (38, 48.3, 32.4), 6)
SHOULDER = ((60.7, -93.1, 216), (30.1, 50, 64), 12)
WITHERS = ((42, -64, 271), (38, 46, 28), 0)
RUMP = ((0, 80, 254.4), (70.5, 42.1, 50.6), 0)
HAUNCH = ((57.7, 84.5, 209.9), (45.2, 55.7, 62), -14)
KNEE = ((60, 65.2, 159.8), (34, 20.1, 30), 35)
HOCK = ((56, 146, 109.4), (22, 17, 24), 0)

# Toes from the inside out: center, half sizes and a turn about Z in degrees.
FRONT_TOES = (
    ((22.4, -138.3, 22), (15.5, 29, 30), -3),
    ((49.7, -142.6, 22), (16, 31.5, 34.5), 0),
    ((73, -138, 22), (15.5, 31, 33), 7),
    ((92, -121, 20), (14.5, 28, 28.5), 15),
)
HIND_TOES = (
    ((25.5, 96, 21), (16, 30, 29.5), -4),
    ((50.5, 88.5, 22), (16.5, 31.5, 33), 0),
    ((77, 96, 21), (16, 31, 32.5), 7),
    ((96.5, 118.5, 19), (15, 28, 28), 15),
)
FRONT_PALM = ((59.3, -106, 19), (42.1, 42, 32), 0)
HIND_PALM = ((63.7, 128, 19), (45.4, 43, 32), 0)
SOLE = 0.8  # Skin height at the rim of a paw, just above the pads' contact.


# Distance to simple forms


def ellipse(q, r):
    """Near distance to an ellipsoid at the origin, exact in sign."""
    r = np.asarray(r, float)
    q = q / r
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / r, axis=-1)
    middle = k0 < 1e-4
    d = k0 * (k0 - 1) / np.where(middle, 1, k1)
    return np.where(middle, -np.min(r, axis=-1), d)


def turned(q, degrees, axis):
    """Undo a rotation about X or Z."""
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    u, v = ((1, 2), (0, 1))[axis == "z"]
    out = q.copy()
    out[..., u] = c * q[..., u] + s * q[..., v]
    out[..., v] = -s * q[..., u] + c * q[..., v]
    return out


def fade(low, high, v):
    """Smooth ramp from 0 at `low` to 1 at `high`."""
    t = np.clip((v - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def loaf(q, r, n=2.4):
    """An ellipsoid with squarer sides, so neighboring toes meet in a crease."""
    u = np.abs(q[..., 0]) / r[0]
    v = np.hypot(q[..., 1] / r[1], q[..., 2] / r[2]) + 1e-9
    k = (u**n + v**n) ** (1 / n)
    across, around = (u / k) ** (n - 1) / r[0], (v / k) ** (n - 1) / v
    slope = np.hypot(q[..., 1] / r[1] ** 2, q[..., 2] / r[2] ** 2) * around
    return (k - 1) / np.maximum(np.hypot(across, slope), 1e-4)


def mass(p, form, axis="x"):
    center, size, tilt = form
    return ellipse(turned(p - np.array(center, float), tilt, axis), size)


@lru_cache(maxsize=64)
def spline(rows):
    """Knots and cubic coefficients of a smooth curve through every row."""
    y = np.array(rows, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(y[:, :3], axis=0), axis=1))]
    h, n = np.diff(t), len(t)
    a, b = np.eye(n), np.zeros_like(y)
    for i in range(1, n - 1):
        a[i, i - 1 : i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        b[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    m = np.linalg.solve(a, b)
    h = h[:, None]
    slope = np.diff(y, axis=0) / h - h * (2 * m[:-1] + m[1:]) / 6
    return t, np.stack((y[:-1], slope, m[:-1] / 2, np.diff(m, axis=0) / (6 * h)))


def follow(where, t, poly, order=0):
    """Value or derivative of the curve at each arc position."""
    i = np.clip(np.searchsorted(t, where, side="right") - 1, 0, len(t) - 2)
    u = (where - t[i])[..., None]
    c = poly[:, i]
    if order == 0:
        return c[0] + u * (c[1] + u * (c[2] + u * c[3]))
    if order == 1:
        return c[1] + u * (2 * c[2] + 3 * u * c[3])
    return 2 * c[2] + 6 * u * c[3]


def closest(p, rows, per=6):
    """Arc position of the nearest point: a coarse search, then Newton steps."""
    t, poly = spline(rows)
    s = np.unique(np.concatenate([np.linspace(*e, per + 1) for e in pairwise(t)]))
    curve = follow(s, t, poly)[:, :3]
    best = np.full(p.shape[:-1], np.inf)
    where = np.zeros(p.shape[:-1])
    for i, (a, b) in enumerate(pairwise(curve)):
        d = b - a
        q = p - a
        u = np.clip(q @ d / (d @ d), 0, 1)
        gap = q - u[..., None] * d
        far = np.einsum("...i,...i->...", gap, gap)
        near = far < best
        best = np.where(near, far, best)
        where = np.where(near, s[i] + u * (s[i + 1] - s[i]), where)
    position = poly[..., :3]
    for _ in range(2):
        gap = follow(where, t, position) - p
        d1, d2 = follow(where, t, position, 1), follow(where, t, position, 2)
        speed = np.einsum("...i,...i->...", d1, d1)
        bend = speed + np.einsum("...i,...i->...", gap, d2)
        step = np.einsum("...i,...i->...", gap, d1) / np.maximum(bend, 0.25 * speed)
        where = np.clip(where - np.clip(step, -4, 4), 0, t[-1])
    return where


def loft(p, rows):
    """An oval tube through the rows with rounded ends."""
    row = follow(closest(p, rows), *spline(rows))
    gap = p - row[..., :3]
    oval = np.stack((gap[..., 0], np.hypot(gap[..., 1], gap[..., 2])), axis=-1)
    return ellipse(oval, row[..., 3:])


# The sculpt


def within(p, low, high, field, margin=42):
    """Evaluate a form near its box only. Farther away the box is close enough."""
    low, high = np.array(low, float), np.array(high, float)
    out = np.maximum(np.maximum(low - p, p - high), 0)
    d = np.asarray(np.linalg.norm(out, axis=-1) + 1.0)
    near = d < margin
    if near.any():
        d[near] = field(p[near])
    return d


def left(p, soften=0.0):
    """Fold her right side onto her left. Softening keeps the midline smooth."""
    q = np.array(p, float)
    q[..., 0] = np.sqrt(q[..., 0] ** 2 + soften**2)
    return q


def trunk_field(p):
    q = left(p)
    d = smin(loft(q, TRUNK), mass(q, RUMP), 30)
    d = smin(d, mass(q, CHEST), 34)
    return smin(d, mass(q, KEEL), 26)


def paw_field(q, toes, palm):
    """Four chunky toes around a low palm, before the sole is cut flat."""
    cluster = None
    for toe in toes:
        center, size, turn = toe
        t = loaf(turned(q - np.array(center, float), turn, "z"), size)
        cluster = t if cluster is None else smin(cluster, t, 4)
    return smin(cluster, mass(q, palm), 7)


def flat(d, q, paw):
    """Cut a level sole with a soft rim and a shallow hollow around each pad."""
    low = q[..., 2] < 24  # The cut only matters near the floor.
    out = d.copy()
    forms, lobes = pads(*paw)
    spots = [*forms.values(), *lobes]
    near = None
    for center, size, turn in spots:
        gap = ellipse(turned(q[low] - center, turn, "z")[..., :2], size[:2])
        near = gap if near is None else smin(near, gap, 4)
    floor = q[low][..., 2] - SOLE - 3.4 * fade(9, -1, near)
    out[low] = -smin(-d[low], floor, 8)
    return out


def front_field(q):
    d = smin(loft(q, ARM), paw_field(q, FRONT_TOES, FRONT_PALM), 13)
    return flat(d, q, paw_forms()[0])


def hind_field(q):
    d = smin(loft(q, THIGH), loft(q, SHANK), 22)
    d = smin(d, mass(q, HOCK), 16)
    d = smin(d, mass(q, KNEE), 22)
    d = smin(d, paw_field(q, HIND_TOES, HIND_PALM), 13)
    return flat(d, q, paw_forms()[1])


def tail_field(q):
    return smin(loft(q, BRUSH), loft(q, CURL), 26)


# Folded boxes that hold each form: its low corner, high corner and field.
FORMS = {
    "trunk": ((0, -190, 145), (84, 160, 318), trunk_field),
    "throat": ((0, -200, 160), (82, -20, 440), lambda q: loft(q, THROAT)),
    "tail": ((0, 85, 240), (42, 325, 460), tail_field),
    "front": ((8, -185, 0), (112, -40, 290), front_field),
    "hind": ((8, 45, 0), (125, 180, 300), hind_field),
}


def part(q, name):
    return within(q, *FORMS[name])


def body_field(p):
    """Signed distance to the skin below the head, negative inside."""
    p = np.asarray(p, float)
    q, soft = left(p), left(p, 14)
    d = smin(part(q, "trunk"), part(q, "throat"), 30)
    d = smin(d, mass(soft, SHOULDER), 24)
    # Fill the hollow where the neck meets the shoulder blade.
    d = smin(d, mass(soft, WITHERS), 34)
    d = smin(d, mass(soft, HAUNCH), 24)
    d = smin(d, part(q, "front"), 9)
    d = smin(d, part(q, "hind"), 20)
    return smin(d, part(q, "tail"), 18)


# Zones and fur direction


def zones(q):
    """Soft membership of folded points in the neck, limbs, paws and tail."""
    y, z = q[..., 1], q[..., 2]
    trunk, front, hind, tail = (part(q, n) for n in ("trunk", "front", "hind", "tail"))
    # The torso keeps the tops of the shoulder and haunch.
    arm = fade(-7, 7, trunk - front) * fade(236, 206, z)
    thigh = fade(-7, 7, trunk - hind) * fade(238, 208, z)
    return {
        "neck": fade(282, 306, z + 0.35 * (y + 120)) * fade(-30, -50, y),
        "arm": np.where(y < 0, arm, 0),
        "front paw": np.where(y < 0, fade(4, -4, z - 46 + 0.28 * (y + 96)), 0),
        "thigh": np.where(y > 0, thigh, 0),
        "hind paw": np.where(y > 0, fade(4, -4, z - 46 + 0.28 * (y - 134)), 0),
        "tail": fade(-5, 5, np.minimum(trunk, hind) - tail) * fade(104, 124, y),
    }


def region(p):
    """Zone number of each point: see NECK to TAIL at the top."""
    w = zones(left(p))
    out = np.full(np.shape(p)[:-1], TORSO)
    for name, label in (
        ("neck", NECK),
        ("arm", FRONT_LEG),
        ("front paw", FRONT_PAW),
        ("thigh", HIND_LEG),
        ("hind paw", HIND_PAW),
        ("tail", TAIL),
    ):
        out[w[name] > 0.5] = label
    return out


def comb(p, n):
    """Unit tangents along the fur: back, down each leg and out along the tail."""
    p, n = np.asarray(p, float), np.asarray(n, float)
    q = left(p)
    y, z = p[..., 1], p[..., 2]
    w = zones(q)
    side = p[..., 0] / np.sqrt(p[..., 0] ** 2 + 14**2)  # Eases through the midline.
    zero = np.zeros_like(y)

    def mix(flow, other, amount):
        a = np.asarray(amount)[..., None]
        return flow * (1 - a) + normalize(np.stack(other, axis=-1)) * a

    # Along the spine, sweeping lower across the ribs.
    flank = fade(0.15, 0.85, np.abs(n[..., 0])) * fade(-0.6, 0.1, n[..., 2])
    flow = mix(np.zeros_like(p), (zero, zero + 1, -0.75 * flank), zero + 1)
    # Down over the shoulder and the haunch, turning with the form.
    outer = np.abs(n[..., 0])
    shoulder = fade(-26, -62, y) * fade(0.2, 0.8, outer + 0.4 * fade(300, 240, z))
    flow = mix(flow, (0.12 * side, zero + 0.5, zero - 1), shoulder)
    outer = np.hypot(outer, np.maximum(n[..., 1], 0))
    haunch = fade(30, 74, y) * fade(0.25, 0.9, outer)
    flow = mix(flow, (0.1 * side, zero + 0.55, zero - 1), haunch)
    # The chest parts at the midline, then falls straight.
    chest = fade(0.1, 0.75, -n[..., 1]) * fade(-96, -128, y)
    part_line = 0.42 * side * fade(190, 285, z)
    flow = mix(flow, (part_line, zero + 0.1, zero - 1), chest)
    flow = mix(flow, (0.12 * side, zero + 0.35, zero - 1), w["neck"])
    flow = mix(flow, (zero, zero + 0.2, zero - 1), w["arm"])
    flow = mix(flow, (zero, zero + 0.3, zero - 1), w["thigh"])
    # Over the knuckles and down the front of each toe, straight down the heel.
    for name, ankle in (("front paw", -112), ("hind paw", 118)):
        forward = fade(12, -14, y - ankle)
        fan = 0.012 * (q[..., 0] - 57) * np.sign(p[..., 0])
        flow = mix(flow, (fan * forward, -0.6 * forward, zero - 1), w[name])
    line = (*BRUSH[:-1], *CURL[1:])
    where = closest(np.where(w["tail"][..., None] > 0, q, 0.0), line)
    path = follow(where, *spline(line), 1)[..., :3]
    a = w["tail"][..., None]
    flow = flow * (1 - a) + normalize(path) * a
    # Lay it on the skin. Where it points straight in, run back or down instead.
    spare = np.where(np.abs(n[..., 1:2]) < 0.7, [0.0, 1, 0], [0.0, 0, -1])
    flat_flow = flow - n * np.einsum("...i,...i->...", flow, n)[..., None]
    weak = fade(0.25, 0.05, np.linalg.norm(flat_flow, axis=-1))[..., None]
    flow = flow + spare * weak
    return normalize(flow - n * np.einsum("...i,...i->...", flow, n)[..., None])


# Pads and claws


def paw_forms():
    """Tag, toes and palm center of the front and hind paw on her left."""
    return (("F", FRONT_TOES, FRONT_PALM[0]), ("H", HIND_TOES, HIND_PALM[0]))


def toe_frame(toe):
    """Center, half sizes and the direction a toe points along the floor."""
    center, size, turn = toe
    a = np.radians(turn)
    return np.array(center, float), size, np.array([np.sin(a), -np.cos(a), 0])


def cushion(q, center, size, turn=0.0):
    """A plump oval that rests on the floor with a small level contact."""
    d = ellipse(turned(q - np.array(center, float), turn, "z"), size)
    return -smin(-d, q[..., 2], 2.5)


def pads(tag, toes, palm):
    """Fields for the four toe pads and the heart-shaped main pad of one paw."""
    forms = {}
    for i, toe in enumerate(toes):
        center, size, ahead = toe_frame(toe)
        spot = (center + ahead * 0.06 * size[1]) * [1, 1, 0] + [0, 0, 8.0]
        spot[0] += 0.10 * (palm[0] - spot[0])  # Clear of the rim.
        shape = (size[0] * 0.63, size[1] * 0.44, 8.4)
        forms[f"Pad {i + 1}"] = (spot, shape, toe[2])
    # The main pad mirrors about the paw's own axis, which turns out a little.
    turn = np.mean([toe[2] for toe in toes])
    a = np.radians(turn)
    across, back = (
        np.array([np.cos(a), np.sin(a), 0]),
        np.array([-np.sin(a), np.cos(a), 0]),
    )
    middle = np.array([palm[0] - 1.0, palm[1] + 4, 8.0])
    wide = 1.08 if tag == "F" else 1.15
    heel = (13.5 * wide, 12.5, 8.8)
    lobes = (
        (middle - 8 * back, (17 * wide, 14.5, 8.8), turn),
        (middle - 12.0 * wide * across + 8 * back, heel, turn),
        (middle + 12.0 * wide * across + 8 * back, heel, turn),
    )
    return forms, lobes


def main_pad(q, lobes):
    d = None
    for center, size, turn in lobes:
        e = ellipse(turned(q - center, turn, "z"), size)
        d = e if d is None else smin(d, e, 8)
    return -smin(-d, q[..., 2], 2.5)


def pad_field(p):
    """Distance to the nearest pad, to keep fur off the leather."""
    q = left(p)
    d = np.full(q.shape[:-1], np.inf)
    for paw in paw_forms():
        forms, lobes = pads(*paw)
        for form in forms.values():
            d = np.minimum(d, cushion(q, *form))
        d = np.minimum(d, main_pad(q, lobes))
    return d


def material(name, tint, **values):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat, False
    mat = bpy.data.materials.new(name)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*linear(tint), 1)
    mat.diffuse_color = (*linear(tint), 1)
    for key, value in values.items():
        shader.inputs[key.replace("_", " ")].default_value = value
    return mat, True


def solid(name, points, faces, mat, group):
    """A smooth closed mesh in meters, with outward normals and a flat map."""
    faces = outward(points, faces, points.mean(axis=0))
    data = bpy.data.meshes.new(name)
    data.from_pydata((points / UNIT).tolist(), [], faces)
    data.materials.append(mat)
    data.shade_smooth()
    loops = np.empty(len(data.loops), np.int32)
    data.loops.foreach_get("vertex_index", loops)
    uv = (points[:, :2] / 400 + 0.5).astype(np.float32)
    data.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv[loops].ravel())
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    return obj


def claw(toe):
    """A short blunt hook that leaves the front of a toe and dips."""
    center, size, ahead = toe_frame(toe)
    start = center + ahead * size[1] * 0.92
    start[2] = 0.8 * center[2]
    t = np.sin(np.linspace(0, pi / 2, 16))[:, None]
    path = start + ahead * (-4 + 8.0 * t) - np.array([0, 0, 3.0]) * t**2.2
    slope = normalize(np.gradient(path, axis=0) + [0, 0, -1e-6])
    across = np.array([-ahead[1], ahead[0], 0])
    up = np.cross(across, slope)
    a = np.arange(16) * 2 * pi / 16
    r = np.sqrt(np.maximum(1 - t**2.8, 0.002))[:, None]
    ring = np.cos(a)[None, :, None] * across * 1.8 + (
        np.sin(a)[None, :, None] * up[:, None] * 2.2
    )
    return (path[:, None] + ring * r).reshape(-1, 3), closed(len(path), len(a))


def parts(group):
    """Leather pads and tiny claws for all four paws. Returns the objects."""
    if isinstance(group, str):
        group = bpy.data.collections[group]
    leather, fresh = material(
        "Leather | mauve pads", "8d6e78", Roughness=0.52, Subsurface_Weight=0.12
    )
    if fresh:
        shader = leather.node_tree.nodes["Principled BSDF"]
        shader.inputs["Subsurface Radius"].default_value = (0.006, 0.003, 0.003)
        shader.inputs["Subsurface Scale"].default_value = 1
        pebbled(leather, 420, 0.32, 0.0008)
    horn, _ = material("Horn | soft claws", "37313f", Roughness=0.36, Coat_Weight=0.2)
    made = []
    for paw in paw_forms():
        tag, toes, _ = paw
        forms, lobes = pads(*paw)
        shapes = {}
        for name, form in forms.items():
            reach = np.array(form[1]) + 5
            shapes[name] = (lambda p, f=form: cushion(p, *f), form[0], reach)
        reach = np.array([40, 36, 13])
        shapes["Pad main"] = (lambda p, k=lobes: main_pad(p, k), lobes[0][0], reach)
        built = {}
        for name, (field, middle, reach) in shapes.items():
            points, faces = extract(field, middle - reach, middle + reach, 1.0)
            points[:, 2] -= points[:, 2].min()  # Rest exactly on the floor.
            built[name] = (points, faces, leather)
        for i, toe in enumerate(toes):
            built[f"Claw {i + 1}"] = (*claw(toe), horn)
        for s, side in SIDES:
            for name, (points, faces, mat) in built.items():
                label = f"{name}.{tag}{side}"
                made.append(solid(label, points * [s, 1, 1], faces, mat, group))
    return made
