"""The rolling boulder. Local +Y faces the player, +X is screen left, the ground is at zero.

One recipe makes the film mesh and the three game levels, so facets, cracks and moss stand
in the same places at any distance. It turns as it rolls, so no part may depend on which
side is down. `seen` places a point where the front view of the approved picture shows it.
"""

from itertools import combinations
from math import pi
from types import SimpleNamespace

import numpy as np
from forest_forms import noise, spline, unit
from mathutils.geometry import delaunay_2d_cdt
from ottie_coat import mix, rgb, soft

R = 0.80
STONE, PILE = "Stone", "Moss pile"
# How far the middle of a facet may sink under the ball, and how far moss may stand over it.
SINK, PROUD = 0.0225, 0.029
# Distance from a ridge to where a facet is flat.
FLAT = 0.34
# How far each point's normal turns to the way its whole facet faces, so planes read from afar.
PLANE = 0.52
# Facets on the outline of the front view stay rounder.
ROUND = "GHKLMN"
# Sizes in meters. `leaf` is the leaf's shape, `grow` makes fewer leaves cover the same moss.
FILM = SimpleNamespace(
    step=0.022, fill=0.045, edge=0.030, bevel=0.0055, leaves=720, grow=1.0, leaf="film"
)
LEVELS = (
    SimpleNamespace(
        step=0.062,
        fill=0.125,
        edge=0.075,
        bevel=0.0055,
        leaves=560,
        grow=1.08,
        leaf="near",
    ),
    SimpleNamespace(
        step=0.125,
        fill=0.21,
        edge=0.14,
        bevel=0.0065,
        leaves=400,
        grow=1.18,
        leaf="middle",
    ),
    SimpleNamespace(
        step=0.21, fill=0.27, edge=0.27, bevel=0, leaves=270, grow=1.38, leaf="far"
    ),
)


def seen(x, y):
    """A direction from the front view, in pixels of the picture's left ball at three times its size."""
    u, v = (x - 645) / 593, (662 - y) / 593
    q = np.hypot(u, v)
    if q > 0.999:
        u, v, q = u * 0.999 / q, v * 0.999 / q, 0.999
    return np.array([-u, (1 - q * q) ** 0.5, v])


# Where three facets meet. Each letter is a facet. The first fifteen come from the picture.
CORNERS = {
    "ABE": seen(365, 690),
    "ABC": seen(900, 490),
    "BCD": seen(920, 825),
    "BDF": seen(540, 1055),
    "BEF": seen(360, 985),
    "ACH": seen(985, 350),
    "CGH": seen(1160, 478),
    "CDG": seen(1075, 835),
    "AEL": seen(95, 700),
    "EFL": seen(225, 955),
    "DFM": seen(600, 1210),
    "FLM": seen(462, 1163),
    "DGM": seen(960, 1155),
    "AHN": seen(800, 160),
    "GHN": seen(1070, 300),
    "AKL": (0.94, 0.28, 0.14),
    "AKN": (-0.04, 0.40, 0.92),
    "GMS": (-0.53, 0.01, -0.85),
    "GNQ": (-0.83, -0.03, 0.56),
    "GQS": (-0.72, -0.63, -0.29),
    "KLO": (0.93, -0.16, 0.30),
    "KNU": (0.06, -0.06, 1.00),
    "KOU": (0.62, -0.38, 0.68),
    "LMT": (0.23, -0.04, -0.97),
    "LOT": (0.94, -0.30, -0.16),
    "MST": (0.08, -0.24, -0.97),
    "NPQ": (-0.50, -0.53, 0.68),
    "NPU": (-0.21, -0.43, 0.88),
    "OPR": (0.34, -0.92, 0.21),
    "OPU": (0.38, -0.62, 0.68),
    "ORT": (0.61, -0.77, -0.19),
    "PQR": (-0.35, -0.93, 0.13),
    "QRS": (-0.42, -0.90, -0.11),
    "RST": (0.17, -0.72, -0.67),
}
CORNERS = {k: unit(np.array(v, float)) for k, v in CORNERS.items()}
FACETS = sorted(set("".join(CORNERS)))
# A small step in color from facet to facet, darkest at -1. The front ones follow the picture.
TONES = dict(A=0.9, B=-0.1, C=-0.5, D=-0.8, E=0.4, F=0.0, G=0.1, H=0.3, K=-0.1, L=-0.5)
TONES |= dict(M=0.3, N=-0.6, O=0.7, P=-0.6, Q=0.6, R=0.2, S=-0.7, T=-0.2, U=0.5)
# Ridges that bend between two corners.
BENDS = {
    "AB": [seen(570, 578), seen(700, 548), seen(815, 516)],
    "AE": [seen(245, 682)],
    "BC": [seen(930, 690)],
    "BD": [seen(780, 912), seen(595, 1008)],
    "BE": [seen(338, 770)],
    "EF": [seen(290, 962)],
    "CH": [seen(1090, 405)],
    "CG": [seen(1180, 560), seen(1145, 670), seen(1100, 760)],
    "CD": [seen(985, 850), seen(1030, 826)],
    "EL": [seen(155, 830)],
    "DG": [seen(1062, 960), seen(1010, 1080)],
    "HN": [seen(880, 165), seen(1010, 262)],
    "AH": [seen(900, 228)],
}
# Cracked edges, with how open each one is at its two ends, in the order of the corners below.
CRACKS = {
    ("AEL", "EFL"): (1, 1),
    ("EFL", "FLM"): (1, 1),
    ("FLM", "DFM"): (1, 0),
    ("CGH", "CDG"): (1, 1),
    ("CDG", "DGM"): (1, 0.1),
    ("CDG", "BCD"): (1, 0),
    ("GHN", "CGH"): (0.8, 1),
    ("AHN", "GHN"): (0.35, 0.8),
    ("KLO", "LOT"): (0, 1),
    ("LOT", "ORT"): (1, 1),
    ("ORT", "RST"): (1, 0),
    ("PQR", "OPR"): (1, 0.3),
    ("PQR", "NPQ"): (1, 0),
    ("QRS", "PQR"): (0.7, 1),
    ("GQS", "GMS"): (1, 1),
    ("GQS", "GNQ"): (1, 0),
}
# Small breaks along the ridges: where, how long, how wide, and how deep, in meters.
CHIPS = [
    (seen(822, 520), 0.026, 0.026, 0.007),
    (seen(545, 1045), 0.034, 0.024, 0.006),
    (seen(940, 428), 0.026, 0.014, 0.005),
    (seen(690, 962), 0.022, 0.014, 0.004),
    (seen(355, 720), 0.022, 0.014, 0.003),
    (unit(np.array([-0.62, -0.30, 0.62])), 0.045, 0.030, 0.008),
    (unit(np.array([0.47, -0.86, 0.02])), 0.050, 0.030, 0.008),
    (unit(np.array([-0.15, -0.80, -0.40])), 0.040, 0.026, 0.007),
    (unit(np.array([-0.80, -0.35, 0.15])), 0.040, 0.026, 0.007),
    (unit(np.array([0.60, -0.20, -0.62])), 0.045, 0.028, 0.008),
]


def turned(points, seed, size=0.0045):
    """Ridges are broken, not drawn with a ruler."""
    way = np.stack([noise(points * R, 17, seed + i) for i in range(3)], -1)
    return unit(points + way * size / R)


def ridge(a, b, step):
    """Points from corner a to corner b, dense enough for one level."""
    pair = "".join(sorted(set(a) & set(b)))
    p, q = CORNERS[a], CORNERS[b]
    bends = sorted(BENDS.get(pair, []), key=lambda v: v @ (q - p))
    knots, out, soft_ends = [p, *bends, q], [p], [0.0]
    for u, v in zip(knots, knots[1:]):
        far = np.arccos(np.clip(u @ v, -1, 1)) * R
        n = max(1, round(far / step))
        for i in range(1, n + 1):
            out.append(unit(u + (v - u) * i / n))
            soft_ends.append(np.sin(pi * i / n) if n > 1 else 0.0)
    out = np.array(out)
    k = np.array(soft_ends)[:, None]
    return unit(out + (turned(out, ord(pair[0]) * 7 + ord(pair[1])) - out) * k)


def around(name):
    """The corners of a facet in order, counterclockwise from outside."""
    left = [c for c in CORNERS if name in c]
    walk = [left.pop(0)]
    while left:
        after = next(c for c in left if len(set(c) & set(walk[-1])) == 2)
        left.remove(after)
        walk.append(after)
    p = np.array([CORNERS[c] for c in walk])
    turn = np.cross(p, np.roll(p, -1, 0)).sum(axis=0) @ p.mean(axis=0)
    return walk if turn > 0 else walk[::-1]


class Facet:
    """One worn face. It falls away from its rim, then lies almost flat."""

    def __init__(self, name):
        self.name = name
        corners = around(name)
        # The same fine rim for every level, so they all have one shape.
        lines = [
            ridge(a, b, 0.012)[:-1] for a, b in zip(corners, corners[1:] + corners[:1])
        ]
        self.rim = np.concatenate(lines)
        self.middle = unit(self.rim.mean(axis=0))
        a = unit(np.cross(self.middle, [0.31, 0.17, 0.94]))
        self.side, self.up = a, np.cross(self.middle, a)
        order = FACETS.index(name)
        self.seed = 300 + 11 * order
        rng = np.random.default_rng(60 + order)
        self.tone = TONES[name]
        self.shift = rng.uniform(1, 3, 2)
        # A small facet sinks less, or it would turn into a dent.
        self.wide = min(FLAT, self.inside(self.middle[None])[0])
        self.deep = min(SINK, 0.42 * self.wide**2 / R) * (0.85 if name in ROUND else 1)

    def inside(self, way):
        """Distance to the rim in meters, rounded off where two sides are equally near."""
        a, b = self.rim, np.roll(self.rim, -1, 0)
        run = b - a
        t = ((way[:, None] - a) * run).sum(-1) / (run**2).sum(-1)
        off = (
            np.linalg.norm(
                way[:, None] - a - np.clip(t, 0, 1)[..., None] * run, axis=-1
            )
            * R
        )
        near = off.min(axis=1)
        length = np.linalg.norm(run, axis=1) * R
        smooth = (pi / 2 / (length / np.maximum(off, 0.004) ** 4).sum(axis=1)) ** (
            1 / 3
        )
        return near + (smooth - near) * soft(0.012, 0.035, near)

    def radius(self, way):
        t = np.clip(self.inside(way) / self.wide, 0, 1)
        worn = 0.0025 * noise(way * R, 5.5, self.seed) * t
        return (
            R
            - 0.0015
            - 0.0015 * noise(way * R, 6, 4)
            - self.deep * (1 - (1 - t) ** 2)
            + worn
        )

    def at(self, way):
        return way * self.radius(way)[:, None]

    def normal(self, way):
        """The facet's own normal, so its edges stay crisp."""
        a = unit(np.cross(way, [0.31, 0.17, 0.94]))
        b = np.cross(way, a)
        h = 0.012
        # Near the rim, look only toward the middle.
        inward = unit(self.middle - way * (way @ self.middle)[:, None] + 1e-9) * 0.030
        way = unit(way + inward)
        x = self.at(unit(way + h * a)) - self.at(unit(way - h * a))
        y = self.at(unit(way + h * b)) - self.at(unit(way - h * b))
        return unit(unit(np.cross(x, y)) * (1 - PLANE) + self.middle * PLANE)

    def flat(self, way):
        """True distances and directions from the facet's middle, in meters."""
        x, y, z = way @ self.side, way @ self.up, way @ self.middle
        far = np.arccos(np.clip(z, -1, 1)) * R / np.maximum(np.hypot(x, y), 1e-9)
        return np.stack((x * far, y * far), -1)

    def chart(self, way):
        return self.flat(way) + self.shift


# Moss: points along the middle of each patch, and its half width there, in meters.
def cap():
    """The big cap. Its lower hem follows the picture and its other edge runs over the top."""
    hem = [
        (72, 742, 0.05),
        (98, 650, 0.42),
        (170, 562, 0.62),
        (255, 460, 0.77),
        (385, 385, 0.86),
    ]
    hem += [(520, 272, 0.86), (640, 195, 0.70), (742, 152, 0.46), (832, 150, 0.06)]
    low = np.array([seen(x, y) for x, y, _ in hem])
    wide = np.array([w for *_, w in hem])
    along = unit(np.gradient(low, axis=0))
    out = unit(np.cross(low, along))
    out *= np.sign((out @ np.array([0.7, -0.4, 0.6])))[:, None]
    return unit(low + out * np.tan(wide / 2 / R)[:, None]), wide / 2


def strip(points, wide):
    return unit(np.array(points, float)), np.array(wide) / 2


PATCHES = [
    # Middle line, half width, length of a leaf, and where along it the leaves part.
    (*cap(), 0.138, 0.72),
    (
        *strip(
            [seen(1172, 488), seen(1176, 560), seen(1142, 655), seen(1103, 755)]
            + [seen(1078, 830), seen(1076, 900), seen(1068, 940)],
            (0.02, 0.075, 0.105, 0.095, 0.035, 0.030, 0.012),
        ),
        0.084,
        0.0,
    ),
    (
        *strip(
            [seen(205, 935), seen(250, 995), seen(318, 1048), seen(385, 1095)]
            + [seen(428, 1130), seen(455, 1158)],
            (0.02, 0.070, 0.095, 0.080, 0.045, 0.012),
        ),
        0.080,
        0.0,
    ),
    # The sides and back are not in the picture. This broad patch passes on the far side.
    (
        *strip(
            [CORNERS["OPR"], (0.02, -0.95, 0.17), CORNERS["PQR"], (-0.49, -0.77, 0.38)]
            + [CORNERS["NPQ"], (-0.36, -0.46, 0.81)],
            (0.04, 0.20, 0.34, 0.27, 0.15, 0.02),
        ),
        0.122,
        0.45,
    ),
    # A narrow one low on the left side, and a shorter one low on the right.
    (
        *strip(
            [(0.95, -0.12, 0.10), CORNERS["LOT"], (0.80, -0.56, -0.18), CORNERS["ORT"]]
            + [(0.47, -0.77, -0.38)],
            (0.02, 0.13, 0.17, 0.13, 0.02),
        ),
        0.080,
        0.0,
    ),
    (
        *strip(
            [
                (-0.80, -0.55, 0.02),
                CORNERS["GQS"],
                (-0.62, -0.56, -0.52),
                (-0.52, -0.38, -0.76),
            ],
            (0.03, 0.18, 0.20, 0.03),
        ),
        0.084,
        1.0,
    ),
]


def patches():
    """Each patch as a fine line with its half width and the way it runs."""
    for middle, half, size, part in PATCHES:
        fine = spline(np.column_stack((middle, half)), 160)
        line, half = unit(fine[:, :3]), np.maximum(fine[:, 3], 0.004)
        yield line, half, unit(np.gradient(line, axis=0)), size, part


def moss(way):
    """How far inside the moss a direction lies: 1 in the middle, 0 at the hem, less outside.

    Also the patch, the place along it and the signed place across it.
    """
    best = np.full(len(way), -9.0)
    owner, along, across = (
        np.zeros(len(way), int),
        np.zeros(len(way)),
        np.zeros(len(way)),
    )
    for i, (line, half, run, *_) in enumerate(patches()):
        near = way @ line.T
        k = near.argmax(axis=1)
        off = way - line[k]
        side = np.cross(line[k], run[k])
        t = (off * side).sum(axis=1) * R
        past = np.abs((off * run[k]).sum(axis=1)) * R
        # Past either end only the distance counts.
        t = np.where(
            (k == 0) | (k == len(line) - 1), np.sign(t + 1e-9) * np.hypot(t, past), t
        )
        inside = 1 - np.abs(t) / half[k]
        better = inside > best
        best[better], owner[better] = inside[better], i
        along[better], across[better] = (
            k[better] / (len(line) - 1),
            (t / half[k])[better],
        )
    return best, owner, along, across


def ragged(way, inside, owner):
    """Break the hem into lobes about as big as a few leaves."""
    wide = np.array([p[1].max() for p in PATCHES])[owner]
    return inside + 0.05 / np.maximum(wide, 0.05) * 0.5 * noise(way * R, 15, 23)


def swell(detail):
    """Flat triangles cut inside a round shape. A coarser level grows by what it would lose."""
    return 1.2 * (detail.fill**2 - FILM.fill**2) / (8 * R)


def stone(detail):
    """The closed stone as points, normals, colors, moss cover, charts and faces."""
    step, bevel = detail.step, detail.bevel
    edges = {}
    for a, b in combinations(CORNERS, 2):
        if len(set(a) & set(b)) == 2:
            edges[a, b] = ridge(a, b, step)
    out = SimpleNamespace(
        way=[], points=[], normals=[], tones=[], faces=[], charts=[], size=0
    )

    def add(way, points, normals, tone):
        first = out.size
        out.way.append(way)
        out.points.append(points)
        out.normals.append(normals)
        out.tones.append(tone)
        out.size += len(way)
        return np.arange(first, out.size)

    def face(ids, facet, ways):
        out.faces.append(ids)
        out.charts.append(facet.chart(np.asarray(ways)))

    cracked = {}
    for (a, b), (i, j) in CRACKS.items():
        cracked[(a, b) if (a, b) in edges else (b, a)] = (
            (i, j) if (a, b) in edges else (j, i)
        )
    facets, rows = {}, {}
    for name in FACETS:
        corners = around(name)
        loop, tags = [], []
        for a, b in zip(corners, corners[1:] + corners[:1]):
            key = (a, b) if (a, b) in edges else (b, a)
            line = edges[key] if key == (a, b) else edges[key][::-1]
            order = range(len(line)) if key == (a, b) else range(len(line) - 1, -1, -1)
            loop += list(line[:-1])
            tags += [(key, i) for i in list(order)[:-1]]
        loop = np.array(loop)
        facet = facets[name] = Facet(name)
        run = unit(np.roll(loop, -1, 0) - loop)
        back = np.roll(run, 1, 0)
        half = np.sqrt(np.clip((1 + (run * back).sum(axis=1)) / 2, 0.05, 1))
        inward = unit(np.cross(loop, unit(run + back)))
        wide, dent = np.full(len(loop), bevel), np.zeros(len(loop))
        if bevel:
            wide = bevel * (1 + 0.35 * noise(loop * R, 30, facet.seed))
            wide = wide * np.array([1.4 if key in cracked else 1 for key, _ in tags])
            for spot, long, broad, deep in CHIPS:
                near = np.exp(
                    -((np.linalg.norm(loop - spot, axis=1) * R / long) ** 2) * 1.6
                )
                # One side of a chip always breaks off wider than the other.
                bias = 1.3 if np.sin(facet.seed + 9 * spot[0]) > 0 else 0.45
                wide = wide + near * 1.5 * broad * bias * (1 if step < 0.1 else 0.4)
                dent = dent + near * deep * (1 if step < 0.1 else 0)
        rim = unit(loop + inward * (wide / R / half)[:, None])
        points, normals = facet.at(rim) - rim * dent[:, None], facet.normal(rim)
        ids = add(rim, points, normals, np.full(len(rim), facet.tone))
        for k, tag in enumerate(tags):
            rows[name, tag] = ids[k], rim[k], dent[k]
        # A corner closes one edge and opens the next, so note it for both.
        for k, c in enumerate(corners):
            n = next(i for i, p in enumerate(loop) if np.allclose(p, CORNERS[c]))
            for key, line in edges.items():
                if c in key and name in key[0] and name in key[1]:
                    rows[name, (key, 0 if key[0] == c else len(line) - 1)] = (
                        ids[n],
                        rim[n],
                        dent[n],
                    )
        # Fill the inside with points, closer together along the hem of the moss.
        flat = facet.flat(rim)
        inner = fill(facet, rim, flat, detail)
        inside = add(
            inner, facet.at(inner), facet.normal(inner), np.full(len(inner), facet.tone)
        )
        both, ways = np.concatenate((ids, inside)), np.concatenate((rim, inner))
        spots = np.concatenate((flat, facet.flat(inner)))
        ring = [(i, (i + 1) % len(flat)) for i in range(len(flat))]
        _, _, tris, old, *_ = delaunay_2d_cdt(spots.tolist(), ring, [], 1, 1e-7)
        if len(old) != len(spots) or any(len(o) != 1 for o in old):
            raise ValueError(f"Facet {name} crosses itself")
        back = [o[0] for o in old]
        for t in tris:
            t = [back[i] for i in t]
            a, b, c = spots[t]
            if (b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0] < 0:
                t = t[::-1]
            face(both[t], facet, ways[t])
    seams(out, edges, facets, rows, cracked, add, face, bevel)
    way, points = np.concatenate(out.way), np.concatenate(out.points)
    points = points + way * swell(detail)
    normals, tone = np.concatenate(out.normals), np.concatenate(out.tones)
    cover = moss(way)
    inside = ragged(way, *cover[:2])
    # Far apart, points near the hem would smear the green out over the stone.
    wide = np.array([p[1].max() for p in PATCHES])[cover[1]]
    cover = soft(
        0.0, 0.28, inside - 0.28 * max(detail.edge - 0.08, 0) / np.maximum(wide, 0.05)
    )
    dry = color(way, tone)
    damp = mix(rgb("3f7a1e"), rgb("66a02c"), soft(-0.6, 0.8, noise(way * R, 9, 41)))
    return SimpleNamespace(
        way=way,
        points=points,
        normals=normals,
        tones=np.clip(mix(dry, damp, cover), 0, 1),
        cover=cover,
        crack=tone > 1.5,
        faces=np.array(out.faces),
        charts=np.array(out.charts),
        edges=edges,
    )


def color(way, tone):
    """Pale silver granite. A crack's tone is 2 or more, and darker as it opens."""
    crack = np.clip(tone - 2, 0, 1) * (tone > 1.5)
    even = np.where(tone > 1.5, 0, tone)
    pale = mix(
        rgb("bfcad9"), rgb("dfe6ee"), 0.54 + 0.36 * even + 0.14 * noise(way * R, 3.2, 8)
    )
    return mix(pale, rgb("535c6d"), crack)


def fill(facet, rim, flat, detail):
    """Points inside one facet, thinned until none stand too close together."""
    n = 5200
    z = 1 - (np.arange(n) + 0.5) / n * 2
    a = np.arange(n) * pi * (3 - 5**0.5)
    r = np.sqrt(1 - z * z)
    way = np.stack((r * np.cos(a), r * np.sin(a), z), -1)
    way = way[way @ facet.middle > 0.05]
    p = facet.flat(way)
    a, b = flat, np.roll(flat, -1, 0)
    # Even-odd test against the rim.
    cross = (a[None, :, 1] > p[:, None, 1]) != (b[None, :, 1] > p[:, None, 1])
    slope = (p[:, None, 1] - a[None, :, 1]) / np.where(
        b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1]
    )
    x = a[None, :, 0] + slope * (b - a)[None, :, 0]
    inside = (cross & (p[:, None, 0] < x)).sum(axis=1) % 2 == 1
    way, p = way[inside], p[inside]
    if not len(way):
        return np.empty((0, 3))
    deep, owner, *_ = moss(way)
    hem = np.abs(deep) * np.array([q[1].max() for q in PATCHES])[owner]
    space = detail.edge + (detail.fill - detail.edge) * soft(0.03, 0.12, hem)
    run = b - a
    t = np.clip(
        ((p[:, None] - a) * run).sum(-1) / np.maximum((run**2).sum(-1), 1e-12), 0, 1
    )
    off = np.linalg.norm(p[:, None] - a - t[..., None] * run, axis=-1).min(axis=1)
    order = np.argsort(
        np.where(hem < 0.05, 0, 1)
        + 0.5 * np.random.default_rng(facet.seed).random(len(p))
    )
    keep = []
    for i in order:
        if off[i] < 0.62 * space[i]:
            continue
        if keep and (np.linalg.norm(p[keep] - p[i], axis=1) < 0.9 * space[i]).any():
            continue
        keep.append(i)
    return way[keep]


def seams(out, edges, facets, rows, cracked, add, face, bevel):
    """Join the facets with a narrow worn edge, or with a crack that runs along it."""
    if not bevel:
        return
    hubs = {}
    for c, way in CORNERS.items():
        ids, ways = [], []
        for name in c:
            key, line = next(
                (k, v)
                for k, v in edges.items()
                if c in k and name in k[0] and name in k[1]
            )
            i, w, _ = rows[name, (key, 0 if key[0] == c else len(line) - 1)]
            ids.append(i)
            ways.append(w)
        if np.cross(ways[1] - ways[0], ways[2] - ways[0]) @ way < 0:
            ids, ways = ids[::-1], ways[::-1]
        opened = [v[0] if k[0] == c else v[1] for k, v in cracked.items() if c in k]
        if not opened:
            facet = facets[c[0]]
            face(np.array(ids), facet, ways)
            continue
        deep = max(opened)
        normal = unit(np.sum([facets[n].normal(way[None])[0] for n in c], axis=0))
        hub = add(
            way[None],
            (way * (R - 0.004 - 0.007 * deep))[None],
            normal[None],
            np.array([2 + deep]),
        )[0]
        hubs[c] = hub, way
        letters = c if ids[0] == rows_id(rows, edges, c, c[0]) else c[::-1]
        for i in range(3):
            pair = {letters[i], letters[(i + 1) % 3]}
            if any(c in k and pair == set(k[0]) & set(k[1]) for k in cracked):
                continue
            t = np.array([ids[i], ids[(i + 1) % 3], hub])
            face(t, facets[letters[i]], [ways[i], ways[(i + 1) % 3], way])
    for key, line in edges.items():
        a, b = sorted(set(key[0]) & set(key[1]))
        left = [rows[a, (key, i)] for i in range(len(line))]
        right = [rows[b, (key, i)] for i in range(len(line))]
        run = line[-1] - line[0]
        if np.cross(run, left[0][1] - right[0][1]) @ line[0] > 0:
            a, b, left, right = b, a, right, left
        # Seen from outside, `left` now lies to the right of the way the edge runs.
        chart = facets[a]
        if key in cracked:
            t = np.linspace(0, 1, len(line))
            open_ = cracked[key][0] + (cracked[key][1] - cracked[key][0]) * t
            wander = 0.0022 * noise(line * R, 40, 77)[:, None]
            across = unit(np.cross(line, np.gradient(line, axis=0)))
            mid = unit(line + across * wander / R)
            n = unit(facets[a].normal(line) + facets[b].normal(line))
            radius = R - 0.004 - 0.007 * open_
            ids = add(
                mid[1:-1],
                (mid * radius[:, None])[1:-1],
                n[1:-1],
                2 + open_[1:-1] * 0.95,
            )
            ids = [hubs[key[0]][0], *ids, hubs[key[1]][0]]
            strips = [([x[0] for x in left], [x[1] for x in left], ids, list(mid))]
            strips += [(ids, list(mid), [x[0] for x in right], [x[1] for x in right])]
        else:
            strips = [
                (
                    [x[0] for x in left],
                    [x[1] for x in left],
                    [x[0] for x in right],
                    [x[1] for x in right],
                )
            ]
        for p, pw, q, qw in strips:
            for i in range(len(line) - 1):
                face(
                    np.array([p[i], p[i + 1], q[i + 1]]),
                    chart,
                    [pw[i], pw[i + 1], qw[i + 1]],
                )
                face(np.array([p[i], q[i + 1], q[i]]), chart, [pw[i], qw[i + 1], qw[i]])


def rows_id(rows, edges, c, name):
    key, line = next(
        (k, v) for k, v in edges.items() if c in k and name in k[0] and name in k[1]
    )
    return rows[name, (key, 0 if key[0] == c else len(line) - 1)][0]


# Leaves by rows from foot to tip: how far along, how broad, and points across.
SHAPES = {
    "film": (
        (0, 0.16, 0.36, 0.58, 0.78, 0.92, 1),
        (0.10, 0.30, 0.44, 0.43, 0.29, 0.13, 0.01),
    ),
    "near": ((0, 0.34, 0.68, 1), (0, 0.47, 0.36, 0)),
    "middle": ((0, 0.45, 1), (0, 0.54, 0)),
    "far": ((0, 0.42, 1), (0, 0.58, 0)),
}


def spots(count):
    """Where leaves grow, best first, so any number of them covers all the moss evenly."""
    rng = np.random.default_rng(12)
    way = unit(rng.normal(size=(60000, 3)))
    inside, owner, along, across = moss(way)
    keep = ragged(way, inside, owner) > 0.10
    way, inside, owner, along, across = (
        v[keep] for v in (way, inside, owner, along, across)
    )
    size = np.array([p[2] for p in PATCHES])[owner]
    # Take the spot that lies farthest from all earlier ones, measured in leaves.
    order, gap = [], np.full(len(way), np.inf)
    pick = int(np.argmax(inside))
    for _ in range(count):
        order.append(pick)
        gap = np.minimum(gap, np.linalg.norm(way - way[pick], axis=1) * R / size)
        pick = int(np.argmax(gap))
    return [v[order] for v in (way, inside, owner, along, across, size)]


MASTER = 720


def leaves(detail):
    """Broad overlapping leaves that flow out from the crest of each patch toward its hem."""
    way, inside, owner, along, across, size = (
        v[: detail.leaves] for v in spots(MASTER)
    )
    n = len(way)
    rng = np.random.default_rng(31)
    dice = rng.normal(size=(MASTER, 6))[:n]
    lines = list(patches())
    run = np.array([lines[o][2][round(a * 159)] for o, a in zip(owner, along)])
    run = unit(run - way * (run * way).sum(axis=1)[:, None])
    side = np.cross(way, run)
    part = np.array([lines[o][4] for o in owner])
    # The leaves part at the crest and run toward both ends.
    ahead = np.tanh((along - part) * 9)
    ahead = np.where(part == 0, 1, ahead)
    t = np.clip(across, -1, 1)
    flow = unit(
        run * (0.85 * ahead)[:, None]
        + side * (1.15 * t + 0.10 * dice[:, 0])[:, None]
        + 1e-4
    )
    flow = unit(
        flow + side * (0.20 * dice[:, 1])[:, None] + run * (0.18 * dice[:, 2])[:, None]
    )
    inner = np.clip(inside, 0, 1)
    clump = noise(way * R, 10, 62)
    lift = 0.17 + 0.05 * inner + 0.05 * dice[:, 3]
    long = size * detail.grow * np.clip(1 + 0.13 * dice[:, 4] + 0.10 * clump, 0.7, 1.35)
    long = long * (0.80 + 0.20 * soft(0, 0.35, inner))
    high = 0.002 + 0.009 * inner + swell(detail)
    # A leaf stands on the stone under it, not on the round ball.
    floor = ground(way)
    foot = way * (floor + high)[:, None] - flow * (0.38 * long)[:, None]
    ahead = unit(flow + way * lift[:, None])
    beside = unit(np.cross(ahead, way))
    up = np.cross(beside, ahead)
    rows, width = SHAPES[detail.leaf]
    points, shade, tones, faces = [], [], [], []
    k_tone = np.clip(
        0.52 + 0.30 * clump + 0.17 * dice[:, 5] + 0.22 * (inner - 0.4), 0, 1
    )
    tip = mix(
        mix(rgb("55a026"), rgb("86c636"), 2 * k_tone), rgb("acd848"), 2 * k_tone - 1
    )
    root = tip * np.array([0.38, 0.50, 0.38])
    grid, count = [], 0
    for k, w in zip(rows, width):
        grid.append([])
        single = w == 0 or (detail.leaf == "film" and k in (0, 1) and w < 0.05)
        middle = detail.leaf == "far"
        for c in (0,) if single else ((-1, 1) if middle else (-1, 0, 1)):
            # The blade cups along its fold and droops back to the moss at its tip.
            rise = -0.20 * abs(c) * w - 0.10 * k**2.4
            p = foot + long[:, None] * (k * ahead + 0.94 * c * w * beside + rise * up)
            points.append(p)
            lean = up + 0.55 * c * beside + 0.40 * (k - 0.35) * ahead
            shade.append(unit(0.60 * way + 0.55 * lean))
            glow = 1 + 0.07 * (1 - 2 * abs(c)) + 0.05 * c
            tones.append(
                np.clip(mix(root, tip * 1.04, np.full(n, k**0.75)) * glow, 0, 1)
            )
            grid[-1].append(count)
            count += 1
    for a, b in zip(grid, grid[1:]):
        if len(a) == 1:
            faces += [(a[0], b[i], b[i + 1]) for i in range(len(b) - 1)]
        elif len(b) == 1:
            faces += [(a[i], b[0], a[i + 1]) for i in range(len(a) - 1)]
        else:
            faces += [
                f
                for i in range(len(a) - 1)
                for f in ((a[i], b[i], b[i + 1]), (a[i], b[i + 1], a[i + 1]))
            ]
    points = np.stack(points, 1)
    far = np.linalg.norm(points, axis=-1, keepdims=True)
    # Nothing may stand out so far that the ball would look bigger than it is.
    top = R + PROUD
    points = (
        points
        * np.where(
            far > top - 0.012, top - 0.012 * np.exp(-(far - top + 0.012) / 0.012), far
        )
        / far
    )
    faces = np.array(faces)[None] + np.arange(n)[:, None, None] * count
    faces = faces.reshape(-1, 3)
    points, normals = points.reshape(-1, 3), np.stack(shade, 1).reshape(-1, 3)
    a, b, c = (points[faces[:, i]] for i in range(3))
    wrong = (np.cross(b - a, c - a) * normals[faces].sum(axis=1)).sum(axis=1) < 0
    faces[wrong] = faces[wrong][:, ::-1]
    return SimpleNamespace(
        points=points,
        normals=normals,
        tones=np.stack(tones, 1).reshape(-1, 3),
        faces=faces,
        each=count,
    )


_FLOOR = []


def ground(way):
    """How far the stone's surface lies from the middle of the ball in some directions."""
    if not _FLOOR:
        s = stone(FILM)
        _FLOOR.append((s.way, np.linalg.norm(s.points, axis=1)))
    known, radius = _FLOOR[0]
    near = np.argsort(-(way @ known.T), axis=1)[:, :4]
    return radius[near].mean(axis=1)


def boulder(detail=FILM):
    """Stone and leaves of one level, standing on the ground."""
    rock, pile = stone(detail), leaves(detail)
    for part in (rock, pile):
        part.points = part.points + [0, 0, R]
    return rock, pile


def grain(size=512, seed=8):
    """Fine granite, repeating every half meter, around middle gray."""
    rng = np.random.default_rng(seed)
    tone = np.zeros((size, size))
    # Short soft flecks, mostly quiet, with a few dark pits.
    for count, long, wide, strong in (
        (5200, 10, 3.4, 0.055),
        (1600, 17, 6, 0.050),
        (420, 4.5, 3.4, -0.22),
    ):
        for _ in range(count):
            cx, cy, turn = (
                rng.uniform(0, size),
                rng.uniform(0, size),
                rng.uniform(0, pi),
            )
            reach = int(long * 1.6) + 2
            gx, gy = np.meshgrid(
                np.arange(-reach, reach + 1), np.arange(-reach, reach + 1)
            )
            u = gx * np.cos(turn) + gy * np.sin(turn)
            v = gy * np.cos(turn) - gx * np.sin(turn)
            body = np.exp(-((2 * u / long) ** 2) - (2 * v / wide) ** 2)
            at = np.ix_((gy[:, 0] + int(cy)) % size, (gx[0] + int(cx)) % size)
            tone[at] += (
                body * strong * (rng.normal() if strong > 0 else rng.uniform(0.4, 1))
            )
    return np.clip(0.5 + tone - tone.mean(), 0.05, 0.95)
