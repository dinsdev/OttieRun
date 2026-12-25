"""The strawberry, the firefly jar, the ball of yarn and the dewdrop, drawn from their pictures in Art/Concept/Powerups.

Heights and widths are read off the front view of each picture in pixels and turned into
meters here. X is right, Y is up and Z is away from the camera, as in Unity. So the front
faces -Z. Each shape comes in levels, from one that fills a hand to a few faces far away.
"""

from math import pi, tau

import bmesh
import numpy as np

# Meters for one pixel of the picture, the middle column and the height that floats at the pickup's place.
BERRY = (0.34 / 516, 361, 545)
JAR = (0.72 / 730, 346, 480)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def linear(c):
    c = np.asarray(c, float) / 255
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def through(knots, t):
    """A smooth line through the knots, at t from 0 to 1."""
    k = np.asarray(knots, float)
    k = np.concatenate((2 * k[:1] - k[1:2], k, 2 * k[-1:] - k[-2:-1]))
    at = np.clip(np.asarray(t, float), 0, 1) * (len(k) - 3)
    i = np.minimum(at.astype(int), len(k) - 4)
    f = (at - i)[:, None]
    a, b, c, d = k[i], k[i + 1], k[i + 2], k[i + 3]
    return 0.5 * (
        2 * b
        + (c - a) * f
        + (2 * a - 5 * b + 4 * c - d) * f**2
        + (3 * b - a - 3 * c + d) * f**3
    )


class Shape:
    """Parts with their own smooth normals, side by side in one mesh."""

    def __init__(self, scale):
        self.scale, self.count, self.parts = scale, 0, []

    def add(self, points, faces, tone, shine=0.0, glow=(0, 0, 0), least=0.0, toward=None, normals=None, rim=0.0):
        """`points` in pixels around the pickup's place. `toward` is what the outside faces away from."""
        p = np.asarray(points, float) * self.scale
        f = np.asarray(faces, int)
        n = len(p)
        a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
        flat = np.cross(b - a, c - a)
        keep = np.linalg.norm(flat, axis=1) > 1e-10
        f, flat = f[keep], flat[keep]
        if toward is not None:
            out = p[f].mean(axis=1) - np.broadcast_to(np.asarray(toward, float) * self.scale, (len(f), 3))
            wrong = (flat * out).sum(axis=1) < 0
            f[wrong] = f[wrong][:, ::-1]
            flat[wrong] *= -1
        normal = np.zeros((n, 3))
        for k in range(3):
            np.add.at(normal, f[:, k], flat)
        self.parts.append(
            {
                "xyz": p,
                "normal": unit(normal) if normals is None else normals,
                "tone": np.broadcast_to(np.asarray(tone, float), (n, 3)).copy(),
                "shine": np.broadcast_to(np.asarray(shine, float), n).copy(),
                "glow": np.broadcast_to(np.asarray(glow, float), (n, 3)).copy(),
                "least": np.full(n, float(least)),
                "rim": np.full(n, float(rim)),
                "tris": f + self.count,
            }
        )
        self.count += n

    def whole(self):
        return {k: np.concatenate([p[k] for p in self.parts]) for k in self.parts[0]}


def hull(points):
    """The faces around points that all lie on a round shape."""
    mesh = bmesh.new()
    verts = [mesh.verts.new(p) for p in points]
    mesh.verts.index_update()
    bmesh.ops.convex_hull(mesh, input=verts)
    bmesh.ops.triangulate(mesh, faces=mesh.faces[:])
    faces = np.array([[v.index for v in f.verts] for f in mesh.faces])
    mesh.free()
    return faces


def grid(rows, cols, closed=False):
    """Two triangles for every cell. A closed one joins its last column to the first."""
    out = []
    for i in range(rows - 1):
        for j in range(cols if closed else cols - 1):
            k = (j + 1) % cols
            a, b, c, d = i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j
            out += [(a, b, c), (a, c, d)]
    return np.array(out)


def spun(profile, sides, turn=0.0):
    """A line of radius and height turned around the middle."""
    around = tau * (np.arange(sides) + turn) / sides
    r, y = np.asarray(profile, float).T
    points = np.stack(
        (r[:, None] * np.sin(around), np.repeat(y[:, None], sides, 1), -r[:, None] * np.cos(around)), -1
    )
    return points.reshape(-1, 3), grid(len(r), sides, True)


def tube(path, wide, sides, start=0.0):
    """A round stem along a line, closed at its far end."""
    path, wide = np.asarray(path, float), np.broadcast_to(np.asarray(wide, float), len(path))
    along = unit(np.gradient(path, axis=0))
    side = unit(np.cross(along, [0.05, 0.03, 1.0]))
    up = np.cross(side, along)
    a = tau * np.arange(sides) / sides + start
    rings = path[:, None] + wide[:, None, None] * (np.cos(a)[:, None] * side[:, None] + np.sin(a)[:, None] * up[:, None])
    points = np.concatenate((rings.reshape(-1, 3), path[-1:] + along[-1:] * wide[-1] * 0.6))
    last = (len(path) - 1) * sides
    cap = [(last + i, last + (i + 1) % sides, len(points) - 1) for i in range(sides)]
    # Which way the outside is, for every face.
    faces = np.concatenate((grid(len(path), sides, True), cap))
    middle = np.concatenate((np.repeat(path, sides, 0), path[-1:]))
    return points, faces, middle[faces].mean(axis=1)


# The strawberry

# Radius of the fruit by the height in the picture, top to tip.
FRUIT = np.array(
    [(0, 316), (95, 321), (152, 333), (200, 357), (235, 394), (253, 436), (258, 482), (254, 525), (242, 568),
     (222, 612), (194, 660), (158, 710), (117, 757), (76, 795), (38, 818), (0, 826)], float
)  # fmt: skip
# Height, how many around, and where the first one sits.
SEEDS = [(478, 9, 0.5), (590, 9, 0.0), (697, 6, 0.5), (775, 3, 0.0)]
RED, DEEP, PALE = linear((224, 46, 70)), linear((190, 28, 50)), linear((234, 62, 84))
GOLD, HONEY = linear((255, 220, 128)), linear((240, 180, 78))
LEAF, LIME, SHADY = linear((136, 180, 30)), linear((162, 200, 52)), linear((78, 118, 14))


def fruit_at(y):
    """Radius at a height, and how steep the side is there, on a curve without corners."""
    t = np.linspace(0, 1, 400)
    line = through(FRUIT, t)
    order = np.argsort(line[:, 1])
    r = np.interp(y, line[order, 1], line[order, 0])
    ahead = np.interp(np.asarray(y) + 2, line[order, 1], line[order, 0])
    behind = np.interp(np.asarray(y) - 2, line[order, 1], line[order, 0])
    return np.maximum(r, 0), (ahead - behind) / 4


def on_fruit(around, y):
    r, _ = fruit_at(y)
    return np.stack((r * np.sin(around), BERRY[2] - y, -r * np.cos(around)), -1)


def fruit(shape, detail):
    around, heights, seed = [], [], []
    ring = (7, 4, 0)[detail]
    if ring:
        number = 0
        for y, count, turn in SEEDS:
            r, steep = fruit_at(y)
            for k in range(count):
                middle = tau * (k + turn) / count
                # Seeds point to the tip and get a little smaller there.
                size = np.interp(y, (478, 775), (1.0, 0.82))
                for j in range(ring):
                    a = tau * (j + 0.5 * (ring == 4)) / ring if ring != 4 else tau * j / 4
                    across, down = 24 * size * np.sin(a), -37 * size * np.cos(a)
                    heights.append(y + down / np.hypot(1, steep))
                    around.append(middle + across / r)
                    seed.append(number)
                number += 1
    if detail == 0:
        # A second ring around each seed, where the dent has faded out.
        for y, count, turn in SEEDS[:-1]:
            r, steep = fruit_at(y)
            wide = 1.62 * np.interp(y, (478, 775), (1.0, 0.82))
            for k in range(count):
                for a in tau * (np.arange(7) + 0.5) / 7:
                    heights.append(y - 34 * wide * np.cos(a) / np.hypot(1, steep))
                    around.append(tau * (k + turn) / count + 26 * wide * np.sin(a) / r)
    filler = {
        0: [(330, 8, 0), (362, 12, 0.5), (400, 12, 0), (742, 6, 0.5), (812, 5, 0)],
        1: [(340, 7, 0), (400, 9, 0), (535, 9, 0.5), (650, 6, 0), (815, 3, 0)],
        2: [(345, 6, 0), (440, 8, 0.5), (590, 7, 0), (735, 5, 0.5)],
    }[detail]
    for y, count, turn in filler:
        for k in range(count):
            here = tau * (k + turn) / count
            # Not where a seed already is.
            if seed and min(
                np.hypot(((here - a + pi) % tau - pi) * fruit_at(y)[0], y - h) for a, h in zip(around, heights)
            ) < 14:
                continue
            around.append(here)
            heights.append(y)
    around, heights = np.r_[around, 0, 0], np.r_[heights, 316.5, 825.5]
    points = on_fruit(around, heights)
    faces = hull(points * [1, 1, 1])
    n = len(seed)
    seed = np.r_[np.array(seed, int), -np.ones(len(points) - n, int)]
    part = seed[faces]
    mine = (part[:, 0] >= 0) & (part[:, 0] == part[:, 1]) & (part[:, 0] == part[:, 2])
    out = unit(points - [0, -20, 0])
    down = np.clip((heights - 340) / 480, 0, 1)[:, None]
    tone = PALE * (1 - down) ** 2 * 0.6 + RED * (1 - (1 - down) ** 2 * 0.6)
    tone = tone + (DEEP - tone) * down**2 * 0.75
    sunk = points.copy()
    if n:
        sunk[:n] -= out[:n] * (5 if detail == 0 else 0)
        tone[:n] *= 0.62 if detail == 0 else 0.92
    else:
        # From far away the seeds are only a lighter red.
        tone = tone * 0.93 + GOLD * 0.07
    # The side leans in toward the tip and the shoulder. The dents of the seeds are only painted.
    r, steep = fruit_at(heights)
    steep = np.where(r > 2, steep, np.sign(heights - 500) * -4)
    smooth = unit(np.column_stack((np.sin(around), steep, -np.cos(around))))
    if n:
        # Around a seed the skin dips toward it.
        middle = np.array([points[seed == k].mean(axis=0) for k in range(seed.max() + 1)])[seed[:n]]
        smooth[:n] = unit(smooth[:n] + 0.35 * unit(middle - points[:n]) * (detail == 0))
    shape.add(sunk, faces[~mine], tone, 1.0, toward=(0, 0, 0), least=0.45, normals=smooth)
    if detail == 0:
        count = n // ring
        rim = points[:n] - out[:n] * 4
        middle = rim.reshape(count, ring, 3).mean(axis=1)
        tops = middle + unit(middle - [0, -20, 0]) * 13
        fan = [(i * ring + j, i * ring + (j + 1) % ring, n + i) for i in range(count) for j in range(ring)]
        color = np.concatenate((np.tile(HONEY, (n, 1)), np.tile(GOLD * 1.05, (count, 1))))
        shape.add(np.concatenate((rim, tops)), fan, color, 0.35, toward=(0, 0, 0), least=0.6)
    elif n:
        shape.add(points[:n], faces[mine], GOLD * 0.96, 0.25, toward=(0, 0, 0), least=0.7)


# Two ways for a leaf to run from the stem, as distance from the middle and height in the picture.
HANGS = [(16, 284), (100, 256), (186, 278), (246, 340), (276, 428)]
CURLS = [(16, 284), (96, 250), (172, 276), (226, 318), (262, 320), (286, 284)]


def leaf(shape, turn, path, detail, wide=104):
    rows, across = ((7, 5), (4, 3), (3, 2))[detail]
    t = np.linspace(0, 1, rows) ** 0.92
    line = through(path, t)
    ahead = unit(np.gradient(line, axis=0) * [1, -1])
    # Up from the leaf, seen from the side.
    lift = np.stack((-ahead[:, 1], ahead[:, 0]), -1)
    spread = wide * np.sin(pi * np.clip(0.13 + 0.87 * t, 0, 1) ** 1.05) ** 0.72
    spread[-1] = 7
    v = np.linspace(-1, 1, across)
    top = 24 * (1 - 0.8 * v**2) - (17 * (np.abs(v) < 0.1) if detail == 0 else 0)
    points, tone = [], []
    for i in range(rows):
        thick = np.sin(pi * np.clip(0.2 + 0.75 * t[i], 0, 1)) ** 0.5
        for j in range(across):
            off = top[j] * thick - 0.20 * spread[i] * v[j] ** 2
            points.append((spread[i] * v[j], line[i, 0] + off * lift[i, 0], line[i, 1] - off * lift[i, 1]))
            c = LEAF + (LIME - LEAF) * min(1, 1.3 * t[i]) * (0.5 + 0.5 * abs(v[j]))
            c = c + (SHADY - c) * (0.8 * (1 - t[i]) ** 2 + (0.55 * (abs(v[j]) < 0.1) * (1 - 0.6 * t[i]) ** 2 if detail == 0 else 0.1))
            tone.append(c)
    faces = grid(rows, across)
    if detail == 0:
        # The side below, so a curled tip is thick from every side.
        n = len(points)
        for i in range(rows):
            off = -13 * np.sin(pi * np.clip(0.2 + 0.75 * t[i], 0, 1)) ** 0.5
            points.append((0, line[i, 0] + off * lift[i, 0], line[i, 1] - off * lift[i, 1]))
            tone.append(SHADY * 0.9)
        under = []
        for i in range(rows - 1):
            a, b = i * across, (i + 1) * across
            for edge, flip in ((0, True), (across - 1, False)):
                q = [(a + edge, n + i, n + i + 1), (a + edge, n + i + 1, b + edge)]
                under += [f[::-1] for f in q] if flip else q
        tip = (rows - 1) * across
        under += [(tip + j, tip + j + 1, n + rows - 1) for j in range(across - 1)]
        faces = np.concatenate((faces, np.array(under)))
    p = np.array(points)
    s, r, y = p.T
    out = np.array([np.sin(turn), 0, -np.cos(turn)])
    side = np.array([np.cos(turn), 0, np.sin(turn)])
    xyz = r[:, None] * out + s[:, None] * side
    xyz[:, 1] = BERRY[2] - y
    # The first face shows which way round the upper side goes.
    a, b, c = xyz[faces[0]]
    if np.cross(b - a, c - a)[1] < 0:
        faces = faces[:, ::-1]
    shape.add(xyz, faces, np.array(tone), 0.16, least=0.5)


def strawberry(detail):
    shape = Shape(BERRY[0])
    fruit(shape, detail)
    for k, path in enumerate((HANGS, CURLS, HANGS, HANGS, CURLS)):
        leaf(shape, tau * k / 5, path, detail)
    rows, sides = ((6, 6), (4, 4), (3, 3))[detail]
    line = through([(-3, 292), (-3, 236), (8, 190), (32, 157), (58, 148)], np.linspace(0, 1, rows))
    path = np.column_stack((line[:, 0], BERRY[2] - line[:, 1], np.zeros(rows)))
    points, faces, middle = tube(path, np.interp(np.linspace(0, 1, rows), (0, 0.4, 1), (31, 25, 28)), sides, 0.4)
    share = np.clip((points[:, 1] - path[0, 1]) / (path[-1, 1] - path[0, 1]), 0, 1)[:, None]
    shape.add(points, faces, SHADY + (LEAF - SHADY) * share**0.6, 0.12, toward=middle, least=0.5)
    return shape.whole()


# The jar

GLASS = np.array(
    [(0, 811), (118, 812), (168, 808), (204, 792), (238, 752), (261, 697), (271, 625), (265, 562), (243, 502),
     (212, 455), (193, 426), (191, 412), (198, 403), (199, 390), (194, 380)], float
)  # fmt: skip
LID = np.array(
    [(180, 402), (208, 398), (221, 384), (224, 366), (216, 336), (196, 300), (164, 264), (118, 236), (62, 219), (0, 213)],
    float,
)
AMBER, SUNNY, OLIVE, EDGE = linear((186, 116, 20)), linear((246, 186, 46)), linear((160, 138, 74)), linear((232, 212, 140))
BARK, DUSK, WARM = linear((172, 92, 44)), linear((108, 52, 22)), linear((198, 114, 60))
WHITE = linear((255, 252, 240))


def glass_at(y):
    t = np.linspace(0, 1, 400)
    line = through(GLASS[4:12], t)
    order = np.argsort(line[:, 1])
    return np.interp(y, line[order, 1], line[order, 0])


def glass(shape, detail):
    sides = (30, 14)[detail]
    line = GLASS if detail == 0 else GLASS[[0, 2, 4, 6, 8, 11, 13]]
    points, faces = spun(np.column_stack((line[:, 0], JAR[2] - line[:, 1])), sides)
    y = JAR[2] - points[:, 1]
    # Light pools at the bottom and around the fireflies. The shoulder is pale and clear.
    low = np.clip((y - 440) / 330, 0, 1)[:, None]
    tone = OLIVE + (AMBER - OLIVE) * np.clip(low * 2.4, 0, 1)
    tone = tone + (SUNNY - tone) * np.clip((low - 0.72) / 0.28, 0, 1)
    rim = (y < 411)[:, None] | ((y > 780) & (y < 810))[:, None]
    tone = np.where(rim, EDGE * 0.8 + tone * 0.2, tone)
    around = np.exp(-(((y - 640) / 130) ** 2))[:, None]
    glow = np.array([0.30, 0.13, 0.004]) * (0.2 + 0.8 * around) * np.clip(low * 3, 0.1, 1)
    glow = glow + np.array([0.42, 0.23, 0.02]) * np.clip((low - 0.8) / 0.2, 0, 1)
    shape.add(points, faces, tone, 0.8, glow, 0.8, toward=(0, JAR[2] - 600, 0), rim=1)
    # Windows shine on the glass, a long one on the left and a short one on the right.
    for a, b, wide in (((-222, 540), (-140, 440), 17), ((160, 448), (210, 508), 11)):
        rows = (9, 4)[detail]
        t = (0.5 - 0.5 * np.cos(np.linspace(0, pi, rows)))[:, None]
        mid = np.array(a) + (np.array(b) - np.array(a)) * t
        side = unit(np.array([-(b[1] - a[1]), b[0] - a[0]], float))
        w = wide * np.sqrt(np.clip(1 - np.abs(2 * t - 1) ** 3.2, 0.01, 1))
        spots = np.stack((mid - side * w, mid + side * w), 1).reshape(-1, 2)
        r = glass_at(spots[:, 1]) + 3
        x = np.clip(spots[:, 0], -r * 0.985, r * 0.985)
        xyz = np.column_stack((x, JAR[2] - spots[:, 1], -np.sqrt(r**2 - x**2)))
        shape.add(xyz, grid(rows, 2), WHITE, 0.0, (0.75, 0.72, 0.62), 1, toward=(0, JAR[2] - 600, 0))


def lid_at(s):
    """A place on the lid by the share of the way from the top to the brim, with its outside."""
    t = np.linspace(0, 1, 300)
    line = through(LID[::-1][:7], t)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    s = np.asarray(s, float) * far[-1]
    r, y = np.interp(s, far, line[:, 0]), np.interp(s, far, line[:, 1])
    r2, y2 = np.interp(s + 3, far, line[:, 0]), np.interp(s + 3, far, line[:, 1])
    r1, y1 = np.interp(s - 3, far, line[:, 0]), np.interp(s - 3, far, line[:, 1])
    d = unit(np.stack((r2 - r1, y2 - y1), -1))
    return r, y, d, far[-1]


def scale(shape, turn, top, low, wide, lift, tone, detail):
    """One wooden scale. It comes out from under the row above and its round end stands off the lid."""
    b = np.array([0, 0.40, 0.74, 0.93, 1.0]) if detail == 0 else np.array([0, 0.6, 1.0])
    w = np.array([0.62, 0.95, 0.94, 0.62, 0.22]) if detail == 0 else np.array([0.7, 1.0, 0.35])
    a = np.array([-1, 0, 1.0])
    s = top + (low - top) * b
    r, y, d, _ = lid_at(s)
    points, shade = [], []
    for i in range(len(b)):
        for j in a:
            off = lift * (0.35 + 0.65 * b[i]) * (1 - 0.45 * j * j)
            points.append((r[i], y[i], j * wide * w[i], off, i))
            shade.append(0.80 + 0.25 * b[i] - 0.10 * abs(j))
    faces = grid(len(b), 3)
    rim = [0, *[3 * i for i in range(1, len(b))], 3 * len(b) - 2, *[3 * i + 2 for i in range(len(b) - 1, -1, -1)]]
    if detail == 0:
        n = len(points)
        for k in rim:
            p = points[k]
            points.append((p[0], p[1], p[2] * 1.02, -4, p[4]))
            shade.append(0.45)
        faces = np.concatenate((faces, [f for i in range(len(rim) - 1) for f in ((rim[i], n + i, rim[i + 1]), (rim[i + 1], n + i, n + i + 1))]))
    xyz = []
    for r_, y_, across, off, i in points:
        angle = turn + across / max(r_, 45)
        out = np.array([np.sin(angle), 0, -np.cos(angle)])
        n_ = out * -d[i][1] * -1 + np.array([0, d[i][0], 0])
        xyz.append(out * r_ + [0, JAR[2] - y_, 0] + n_ * off)
    shape.add(xyz, faces, tone * np.array(shade)[:, None], 0.10, least=0.35, toward=(0, JAR[2] - 420, 0))


def lid(shape, detail):
    line = LID if detail == 0 else LID[[0, 2, 4, 6, 9]]
    points, faces = spun(np.column_stack((line[:, 0], JAR[2] - line[:, 1])), (24, 12)[detail])
    shape.add(points, faces, DUSK * 1.15, 0.05, least=0.4, toward=(0, JAR[2] - 420, 0))
    rng = np.random.default_rng(3)
    rows = [(14, 0.66, 0.985, 50, 7, 0.5), (12, 0.44, 0.84, 58, 11, 0.0), (8, 0.16, 0.60, 62, 14, 0.5)]
    for count, top, low, wide, lift, turn in rows:
        for k in range(count):
            tone = BARK + (WARM - BARK) * rng.random()
            scale(shape, tau * (k + turn) / count, top, low, wide, lift, tone, detail)
    # A round one on top of them all.
    n = (12, 7)[detail]
    r, y, _, _ = lid_at(np.array([0.27, 0.2, 0.0]))
    disc, faces = spun(np.column_stack((r, JAR[2] - y + [6, 17, 21])), n)
    shape.add(disc, faces, np.repeat([DUSK * 1.4, BARK, WARM], n, 0), 0.10, least=0.4, toward=(0, JAR[2] - 420, 0))


def handle(shape, detail):
    n, sides = ((22, 6), (9, 4))[detail]
    t = np.linspace(0, 1, n)
    a = pi * (1.06 - 1.12 * t)
    path = np.column_stack((103 * np.cos(a) + 4, JAR[2] - 198 + 104 * np.sin(a), np.zeros(n)))
    out = np.column_stack((np.cos(a), np.sin(a), np.zeros(n)))
    for k in range(2 if detail == 0 else 1):
        twist = tau * 2.6 * t + pi * k
        off = 11 if detail == 0 else 0
        line = path + off * (np.cos(twist)[:, None] * out + np.sin(twist)[:, None] * [0, 0, 1])
        points, faces, middle = tube(line, 14 if detail == 0 else 21, sides)
        shape.add(points, faces, LEAF * (0.92 if k else 1.05), 0.14, toward=middle, least=0.45)
    # A leaf with five lobes where each end meets the lid.
    for side in (-1, 1):
        count = 20 if detail == 0 else 10
        turn = tau * np.arange(count) / count
        lobes = 0.76 + 0.24 * np.cos(5 * turn)
        far = 60 * lobes * (1 + 0.18 * np.cos(turn))
        up = np.array([side * 0.42, 0.88, -0.10])
        across = np.array([0.90, -side * 0.40, 0.30 * side])
        face = unit(np.cross(across, up))
        face = face if face[2] < 0 else -face
        middle = np.array([side * 134, JAR[2] - 214, -52])
        flat = lambda r: middle + (r * np.cos(turn))[:, None] * up + (r * np.sin(turn))[:, None] * across  # noqa: E731
        edge, inner = flat(far), flat(far * 0.55) + face * 15
        points = np.concatenate((edge, inner, [middle + face * 11]))
        faces = [*grid(2, count, True), *[(count + i, count + (i + 1) % count, 2 * count) for i in range(count)]]
        tone = np.concatenate((LIME + (LEAF - LIME) * (1 - lobes[:, None]) * 2, np.tile(LEAF, (count, 1)), [SHADY]))
        shape.add(points, faces, tone, 0.14, least=0.5, toward=middle - face * 60)


def jar(detail):
    shape = Shape(JAR[0])
    glass(shape, detail)
    lid(shape, detail)
    handle(shape, detail)
    return shape.whole()


# The ball of yarn

# How far the loose end hangs below the ball in the picture sets the size. All of it is as tall as the jar.
YARN = 0.72 / 712
BALL, STRAND = 298, 80
PINK, ROSE, WINE = linear((246, 52, 122)), linear((255, 112, 162)), linear((160, 14, 66))
# Every band goes once around the ball: the way it looks out at, how many strands, how far from the middle it runs and
# how high it lies on the others. The last ones lie on top.
BANDS = [
    ((0.10, 0.99, 0.10), 5, 0.0, 0.845),
    ((0.96, 0.10, 0.26), 5, 0.0, 0.860),
    ((0.15, -0.35, 0.92), 4, 0.1, 0.875),
    ((-0.70, 0.35, 0.62), 3, -0.3, 0.900),
    ((0.62, 0.30, 0.72), 3, 0.5, 0.910),
    ((0.90, -0.42, 0.10), 4, 0.2, 0.925),
    ((0.50, 0.84, -0.20), 3, 0.1, 1.0),
]
# `rim` is 1 for the warm edge of the jar's glass. Half of that is a pale edge in the shape's own color.
FUZZ = 0.5


def wound(shape, detail, middle):
    """Strands around a ball. Only the outer half of each is there."""
    around, across = ((34, 5), (20, 3))[detail]
    solid, faces = spun([(BALL * 0.80 * np.sin(a), -BALL * 0.80 * np.cos(a)) for a in np.linspace(0.02, pi - 0.02, 7)], 12)
    shape.add(solid + middle, faces, WINE * 0.8, 0.0, toward=middle, least=0.25)
    for number, (look, count, off, high) in enumerate(BANDS):
        axis = unit(np.array(look, float))
        side = unit(np.cross(axis, [0.3, 0.2, 0.93]))
        up = np.cross(axis, side)
        for k in range(count):
            # The strands lie side by side on the ball.
            lean = (k - (count - 1) / 2 + off) * STRAND * 0.97 / (BALL * high)
            turn = tau * (np.arange(around)) / around
            # A little uneven, as if by hand.
            tilt = lean + 0.030 * np.sin(2 * turn + number)
            out = np.cos(tilt)[:, None] * (np.cos(turn)[:, None] * side + np.sin(turn)[:, None] * up) + np.sin(tilt)[:, None] * axis
            way = unit(np.cross(np.roll(out, -1, 0) - np.roll(out, 1, 0), out))
            a = np.linspace(-1.25, 1.25, across)
            thick = STRAND / 2
            points = out[:, None] * (BALL * high - thick + thick * np.cos(a)[:, None]) + way[:, None] * (thick * 1.04 * np.sin(a)[:, None])
            normal = out[:, None] * np.cos(a)[:, None] + way[:, None] * np.sin(a)[:, None]
            # Three thin strands twisted into one show as slanted stripes.
            ply = 0.5 + 0.5 * np.cos(tau * (np.arange(around)[:, None] / 2 + np.arange(across) / (across - 1)))
            tone = PINK + (ROSE - PINK) * (0.30 * ply + 0.25 * np.cos(a)[None] ** 2)[..., None]
            tone = tone + (WINE - tone) * (0.62 * np.abs(np.sin(a))[None] ** 5)[..., None]
            shape.add(
                points.reshape(-1, 3) + middle, grid(around + 1, across) % (around * across), tone.reshape(-1, 3), 0.04,
                toward=middle, normals=normal.reshape(-1, 3), least=0.30, rim=FUZZ,
            )  # fmt: skip


def seen(d, middle, far):
    """Leave out what lies under other strands. Nobody ever sees it."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    tree = BVHTree.FromPolygons(d["xyz"].tolist(), d["tris"].tolist())
    k = (np.arange(48) + 0.5) / 48
    a = np.arange(48) * pi * (3 - 5**0.5)
    dome = np.stack((np.sqrt(1 - (1 - 2 * k) ** 2) * np.cos(a), np.sqrt(1 - (1 - 2 * k) ** 2) * np.sin(a), 1 - 2 * k), -1)
    p = d["xyz"][d["tris"]]
    spots = np.concatenate((p.mean(axis=1, keepdims=True), p * 0.8 + p.mean(axis=1, keepdims=True) * 0.2), 1)
    keep = np.zeros(len(p), bool)
    for i, four in enumerate(spots):
        for spot in four:
            out = unit(spot - middle)
            if any(tree.ray_cast(Vector(spot + 0.0015 * w), Vector(w), far)[0] is None for w in dome[dome @ out > 0.25]):
                keep[i] = True
                break
    tris = d["tris"][keep]
    used, new = np.unique(tris, return_inverse=True)
    return {k: v[used] for k, v in d.items() if k != "tris"} | {"tris": new.reshape(-1, 3)}


def yarn(detail, loose=True):
    """The ball with its loose end, or the ball alone with its middle at 0 for his back and for Luna."""
    shape = Shape(YARN)
    middle = np.array([0, 58.0 if loose else 0, 0])
    wound(shape, detail, middle)
    if loose:
        rows, sides = ((11, 7), (5, 4))[detail]
        line = through([(12, -200), (24, -262), (66, -308), (128, -318), (176, -290), (190, -252), (172, -226)], np.linspace(0, 1, rows))
        path = np.column_stack((line, np.zeros(rows)))
        points, faces, inside = tube(path, 23, sides)
        ply = 0.5 + 0.5 * np.cos(pi * (np.arange(len(points)) // sides + np.arange(len(points)) % sides))
        shape.add(points, faces, PINK + (ROSE - PINK) * 0.4 * ply[:, None], 0.04, toward=inside, least=0.5, rim=FUZZ)
    return seen(shape.whole(), middle * YARN, 0.12)


# The dewdrop

# Height in the picture, then where the outline is on the left and on the right.
DROP = np.array(
    [(191, 408, 412), (197, 387, 430), (212, 367, 439), (238, 336, 435), (262, 310, 420), (290, 283, 415), (325, 252, 425),
     (365, 219, 447), (405, 187, 478), (445, 159, 512), (485, 138, 536), (525, 127, 548), (560, 126, 549), (595, 135, 541),
     (630, 153, 523), (662, 180, 497), (690, 220, 459), (712, 275, 403), (724, 325, 351)], float
)  # fmt: skip
DEW = (0.72 / 534, 338, 458)
SKY_BLUE, DEEP_BLUE, CYAN, ICE = linear((14, 158, 250)), linear((0, 92, 246)), linear((40, 205, 255)), linear((190, 240, 255))


def dewdrop(detail):
    shape = Shape(DEW[0])
    rows, sides = ((26, 26), (12, 12))[detail]
    t = 0.5 - 0.5 * np.cos(np.linspace(0, pi, rows)) * (1 - 0.25 * np.sin(np.linspace(0, pi, rows)))
    line = through(DROP, np.clip(t, 0, 1))
    y, middle, wide = line[:, 0], (line[:, 1] + line[:, 2]) / 2 - DEW[1], (line[:, 2] - line[:, 1]) / 2
    around = tau * np.arange(sides) / sides
    points = np.stack(
        (middle[:, None] + wide[:, None] * np.sin(around), np.repeat(DEW[2] - y[:, None], sides, 1), -wide[:, None] * np.cos(around)), -1
    ).reshape(-1, 3)
    ends = np.array([(middle[0], DEW[2] - y[0] + 1, 0), (middle[-1], DEW[2] - y[-1] - 1, 0)])
    n = len(points)
    caps = [(n, i, (i + 1) % sides) for i in range(sides)] + [(n + 1, n - sides + i, n - sides + (i + 1) % sides) for i in range(sides)]
    points = np.concatenate((points, ends))
    faces = np.concatenate((grid(rows, sides, True), caps))
    centers = np.column_stack((np.interp(points[:, 1], (DEW[2] - y)[::-1], middle[::-1]), points[:, 1], np.zeros(n + 2)))
    down = np.clip((DEW[2] - points[:, 1] - 191) / 533, 0, 1)[:, None]
    # Dark blue pools low on the left, and light that came through gathers low on the right.
    right = ((points[:, 0] - centers[:, 0]) / 212)[:, None]
    pool = np.exp(-(((down - 0.80) / 0.13) ** 2) - ((right + 0.25) / 0.55) ** 2)
    light = np.exp(-(((down - 0.80 + 0.22 * (right - 0.6)) / 0.11) ** 2) - ((right - 0.70) / 0.26) ** 2)
    tone = SKY_BLUE + (CYAN - SKY_BLUE) * (0.35 * np.exp(-(((down - 0.42) / 0.2) ** 2)))
    tone = tone + (DEEP_BLUE - tone) * pool
    tone = tone + (CYAN - tone) * light
    glow = np.array([0.0, 0.12, 0.34]) + np.array([0.26, 0.40, 0.62]) * light
    shape.add(points, faces, tone, 0.6, glow, 0.8, toward=centers[faces].mean(axis=1), rim=FUZZ)
    # A window with four panes shines on it, up on the left. The other side has one too.
    for back in (1, -1):
        for a, b, c, d in (((262, 333), (287, 329), (272, 381), (241, 384)), ((293, 329), (321, 328), (308, 381), (278, 381)),
                           ((236, 390), (266, 387), (247, 446), (199, 452)), ((272, 387), (300, 387), (283, 443), (240, 447))):  # fmt: skip
            m = (4, 2)[detail]
            u, v = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, m))
            u, v = u.reshape(-1, 1), v.reshape(-1, 1)
            spots = (np.array(a) * (1 - u) + np.array(b) * u) * (1 - v) + (np.array(d) * (1 - u) + np.array(c) * u) * v
            mid, r = (np.interp(spots[:, 1], y, k) for k in (middle, wide))
            r = r + 3.5
            x = np.clip(spots[:, 0] - DEW[1] - mid, -r * 0.985, r * 0.985)
            xyz = np.column_stack((mid + back * x, DEW[2] - spots[:, 1], -back * np.sqrt(r**2 - x**2)))
            shape.add(xyz, grid(m, m), ICE, 0.0, np.array([0.62, 0.72, 0.74]) * (1 - 0.30 * v), 1, toward=(0, DEW[2] - 500, 0))
    if detail == 0:
        for at, r in (((220, 276), 27), ((527, 391), 26), ((131, 636), 24)):
            here = np.array([at[0] - DEW[1], DEW[2] - at[1], -20.0])
            a = np.linspace(0.05, pi - 0.05, 6)
            ball, faces = spun(np.column_stack((r * np.sin(a), r * np.cos(a))), 9)
            low = (0.5 - ball[:, 1:2] / r / 2)
            shape.add(ball + here, faces, SKY_BLUE + (CYAN - SKY_BLUE) * low, 1.0, np.array([0.0, 0.12, 0.30]) + 0.25 * low, 0.9, toward=here, rim=FUZZ)
    return shape.whole()


def splash():
    """A flying drop with a bent tail, one meter long. Its round head flies toward +Y."""
    shape = Shape(1.0)
    t = np.array([0, 0.18, 0.36, 0.52, 0.65, 0.76, 0.85, 0.92, 0.97])
    line = through([(0.20, -0.62), (0.05, -0.36), (-0.03, -0.08), (-0.02, 0.17), (0.02, 0.38)], np.linspace(0, 1, 9))
    # A thin neck and a round head.
    line = np.column_stack([np.interp(t, np.linspace(0, 1, 9), line[:, k]) for k in range(2)])
    wide = np.array([0.030, 0.034, 0.042, 0.058, 0.092, 0.128, 0.138, 0.112, 0.062])
    points, faces, inside = tube(np.column_stack((line, np.zeros(9))), wide, 10)
    along = np.concatenate((np.repeat(t, 10), [1]))[:, None]
    tone = CYAN + (SKY_BLUE - CYAN) * along
    tone = tone + (DEEP_BLUE - tone) * 0.35 * np.exp(-(((along - 0.62) / 0.12) ** 2))
    shape.add(points, faces, tone, 1.0, np.array([0.02, 0.16, 0.34]), 0.9, toward=inside, rim=FUZZ)
    # The light on its head.
    a = tau * np.arange(7) / 7
    for back in (1, -1):
        spot = np.column_stack((-0.050 + 0.024 * np.cos(a), 0.27 + 0.046 * np.sin(a), np.full(7, -0.128 * back)))
        shape.add(np.concatenate((spot, [(-0.050, 0.27, -0.138 * back)])), [(i, (i + 1) % 7, 7) for i in range(7)], ICE, 0, (0.7, 0.8, 0.8), 1, toward=(0, 0.1, 0))
    return shape.whole()
