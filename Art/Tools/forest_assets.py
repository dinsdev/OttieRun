"""The Phase 2C plants. Each function returns the clay for one editable source."""

from math import cos, pi, radians, sin, tau

import numpy as np
from forest_forms import (
    CLOVER,
    LEAF,
    PETAL,
    PINNA,
    UP,
    Clay,
    foliage,
    noise,
    spline,
    spread,
    stalk,
    unit,
)
from grove_forest import NAP
from ottie_coat import mix, rgb, soft

SUNNY = ("4c9a34", "9ad143", "ecf57c")
FRESH = ("5aa53a", "add94c", "f2f68c")
SHADY = ("15565a", "2f9478", "93d78a")
PALE = ("6fb07c", "a5d580", "e6f2a0")
SUN_MOSS = {"low": "3f7a2a", "high": "c3dc48", "cover": 0.12, "thick": 0.11}
SHADE_MOSS = {"low": "17635a", "high": "a3cf4c", "cover": 0.28, "thick": 0.10}


def sun_bark(t):
    """Warm honey brown, a little cooler where the trunk meets the moss."""
    low = mix(rgb("4d3a33"), rgb("5f3d2a"), soft(0, 0.3, t))
    high = mix(rgb("a07a58"), rgb("c08a58"), soft(0, 0.3, t))
    return low, high


def blue_bark(t):
    low = mix(rgb("142a3c"), rgb("1a3247"), soft(0, 0.4, t))
    high = mix(rgb("4d6470"), rgb("5a7c91"), soft(0, 0.4, t))
    return low, high


def flare(clay, radius, paint, moss, count=6, reach=1.9, seed=0):
    """Roots gripping the bank around the foot of a trunk."""
    for i in range(count):
        a = tau * i / count + clay.rng.uniform(-0.3, 0.3)
        way = np.array([cos(a), sin(a)])
        bend = np.array([-sin(a), cos(a)]) * clay.rng.uniform(-0.4, 0.4) * radius
        far = radius * reach * clay.rng.uniform(0.85, 1.2)
        knots = [
            (*(way * far * 1.15 + bend), -0.75 * radius - 0.5, 0.12 * radius),
            (*(way * far + bend), -0.12, 0.20 * radius),
            (*(way * radius * 1.18 + bend * 0.4), 0.34 * radius, 0.32 * radius),
            (*(way * radius * 0.62), 1.5 * radius, 0.36 * radius),
            (*(way * radius * 0.15), 2.4 * radius, 0.08 * radius),
        ]
        clay.tube(
            knots,
            paint,
            "Bark",
            count=20,
            sides=14,
            flutes=3,
            rough=0.08,
            moss=moss,
            seed=seed + i,
        )


def broadleaf(seed, trunk, limbs, crowns, palette=SUNNY, leaf=0.52, dense=1.0):
    """A real trunk, visible forks and round clumps of broad leaves."""
    clay = Clay(seed)
    radius = trunk[1][3]
    clay.tube(
        trunk, sun_bark, "Bark", count=54, sides=30, flutes=5, twist=0.35, rough=0.10
    )
    flare(clay, radius, sun_bark, dict(SUN_MOSS, tufts=90, cover=0.35), seed=seed)
    for limb in limbs:
        clay.tube(
            limb,
            sun_bark,
            "Bark",
            count=24,
            sides=14,
            flutes=3,
            twist=0.3,
            rooted=False,
        )
    top = max(c[2] for c, _ in crowns)
    low = min(c[2] for c, _ in crowns)
    for center, r in crowns:
        glow = 0.26 * ((center[2] - low) / max(top - low, 1) - 0.5)
        count = int(dense * 150 * r**2 / (leaf / 0.52) ** 2)
        foliage(clay, center, (r, r * 0.95, r * 0.76), count, leaf, palette, glow, -0.9)
    return clay


def broad():
    return broadleaf(
        11,
        [
            (0, 0, -1.1, 1.05),
            (0, 0, 0.6, 0.88),
            (-0.2, 0.1, 3.4, 0.64),
            (0.15, 0, 6.2, 0.52),
            (-0.2, 0, 8.8, 0.22),
        ],
        [
            [(-0.1, 0, 4.1, 0.42), (-1.5, 0.3, 5.9, 0.30), (-2.9, 0.4, 7.4, 0.13)],
            [(0.0, 0, 4.8, 0.40), (1.6, -0.2, 6.6, 0.28), (2.9, -0.2, 8.2, 0.12)],
            [(0.1, 0, 5.6, 0.34), (0.3, 1.3, 7.2, 0.22), (0.2, 2.2, 8.3, 0.1)],
        ],
        [
            ((-2.9, 0.5, 7.7), 1.65),
            ((-1.6, 1.4, 9.1), 1.75),
            ((0.1, 1.9, 8.0), 1.45),
            ((0.0, 0.1, 10.6), 2.05),
            ((1.6, 1.1, 9.4), 1.7),
            ((3.0, 0.1, 8.4), 1.65),
            ((1.7, -1.4, 9.0), 1.6),
            ((-1.5, -1.5, 9.4), 1.7),
        ],
    )


def leaning():
    return broadleaf(
        12,
        [
            (0, 0, -1.1, 1.1),
            (0, 0, 0.5, 0.86),
            (0.55, 0.1, 2.7, 0.66),
            (0.1, 0.1, 5.2, 0.55),
            (-1.2, 0.1, 7.4, 0.36),
            (-2.1, 0, 9.0, 0.16),
        ],
        [
            [(0.3, 0, 4.0, 0.42), (1.7, 0.3, 5.5, 0.28), (2.6, 0.3, 6.6, 0.12)],
            [(-0.4, 0, 6.2, 0.36), (-2.2, 0.3, 6.9, 0.25), (-3.5, 0.4, 7.7, 0.11)],
            [(-1.0, 0, 7.0, 0.3), (-0.3, 0.6, 8.6, 0.2), (0.3, 0.8, 9.6, 0.1)],
        ],
        [
            ((-3.6, 0.5, 8.0), 1.55),
            ((-2.4, 1.2, 9.2), 1.6),
            ((-2.1, -1.0, 9.4), 1.65),
            ((-0.8, 0.4, 10.3), 1.85),
            ((0.7, 0.9, 9.4), 1.45),
            ((2.7, 0.4, 6.9), 1.35),
            ((1.7, -0.5, 7.7), 1.2),
        ],
        FRESH,
    )


def tall():
    return broadleaf(
        13,
        [
            (0, 0, -1.2, 1.0),
            (0, 0, 0.6, 0.78),
            (-0.3, 0, 4.0, 0.58),
            (0.25, 0, 8.0, 0.46),
            (0.0, 0, 12.2, 0.18),
        ],
        [
            [(0.0, 0, 6.0, 0.34), (-1.4, 0.2, 7.6, 0.22), (-2.3, 0.3, 8.7, 0.1)],
            [(0.2, 0, 7.4, 0.32), (1.5, 0.2, 8.9, 0.2), (2.3, 0.2, 10.1, 0.1)],
        ],
        [
            ((-2.3, 0.4, 9.0), 1.45),
            ((-1.0, 1.2, 10.4), 1.55),
            ((1.0, 1.2, 9.7), 1.4),
            ((2.3, 0.2, 10.5), 1.5),
            ((0.9, -0.9, 11.6), 1.65),
            ((-1.1, -0.6, 12.0), 1.65),
            ((0.0, 0.3, 13.5), 1.75),
        ],
    )


def shade_tree(kind):
    """Heavy blue trunks that close in the sides of the cathedral."""
    twist = kind == "Twist"
    clay = Clay(22 if twist else 21)
    knots = [
        (0, 0, -1.2, 1.7),
        (0, 0, 0.6, 1.25),
        (-0.35 if twist else 0.1, 0.1, 3.4, 0.98),
        (0.45 if twist else -0.25, 0, 6.3, 0.86),
        (-1.3 if twist else -0.5, 0, 9.4, 0.5),
    ]
    moss = dict(SHADE_MOSS, cover=0.45)
    clay.tube(
        knots,
        blue_bark,
        "Bark",
        count=64,
        sides=40,
        flutes=6 if twist else 7,
        twist=1.1 if twist else 0.4,
        rough=0.15,
        moss=moss,
        seed=3,
    )
    flare(clay, 1.25, blue_bark, dict(SHADE_MOSS, tufts=170), 7, 1.75, seed=40)
    for limb in (
        [(0, 0, 5.0, 0.62), (-2.0, 0.4, 6.8, 0.46), (-4.0, 0.7, 7.9, 0.2)],
        [(0, 0, 5.8, 0.56), (1.8, 0.5, 7.6, 0.4), (3.0, 0.4, 9.1, 0.18)],
    ):
        clay.tube(
            limb,
            blue_bark,
            "Bark",
            count=26,
            sides=18,
            twist=0.5,
            moss=dict(SHADE_MOSS, tufts=150),
            rooted=False,
        )
    for center, r in [
        ((-3.6, 0.6, 8.9), 1.8),
        ((-1.5, 0.9, 10.1), 2.1),
        ((1.2, 0.7, 10.6), 2.1),
        ((3.2, 0.4, 9.7), 1.8),
        ((0, -1.5, 9.8), 1.9),
    ]:
        foliage(clay, center, (r, r, r * 0.7), int(115 * r**2), 0.6, SHADY, low=-0.9)
    return clay


def rope(
    clay,
    main,
    strands,
    twist,
    paint,
    moss,
    seed,
    girth=0.62,
    count=110,
    ease=160,
    groove=None,
):
    """Wind several roots around one shared arch. Feet splay as they reach the bank."""
    path = spline(main, count)
    # Relax the control points into one continuous bow. The feet stay put.
    for _ in range(ease):
        path[1:-1] += 0.5 * ((path[:-2] + path[2:]) / 2 - path[1:-1])
    along = unit(np.gradient(path[:, :3], axis=0))
    # The arch crosses the trail, so travel supplies a steady second axis.
    depth = np.array([0.0, 1.0, 0.0])
    side = unit(np.cross(along, depth))
    depth = np.cross(side, along)
    t = np.linspace(0, 1, count)
    ends = 1 + 0.35 * (soft(0.16, 0, t) + soft(0.84, 1, t))
    for i in range(strands):
        a = tau * i / strands + twist * tau * t + 0.25 * np.sin(4 * t * pi + i)
        wide = path[:, 3] * 0.50 * ends
        center = (
            path[:, :3]
            + side * (np.cos(a) * wide)[:, None]
            + depth * (np.sin(a) * wide * 1.25)[:, None]
        )
        r = path[:, 3] * girth * clay.rng.uniform(0.84, 1.1)
        clay.tube(
            np.column_stack((center, r))[::3],
            paint,
            "Bark",
            count=count,
            moss=moss,
            seed=seed + 7 * i,
            **(groove or {"sides": 26, "flutes": 4, "twist": 0.8, "rough": 0.13}),
        )


def arch(kind, paint=blue_bark, plush=None, groove=None, slim=1.0):
    """High weight-bearing roots. The low branch in 2E needs a different outline."""
    h, skew, seed = {
        "Entrance": (7.25, -0.48, 31),
        "Crossing": (8.45, -0.92, 32),
        "Bow": (7.75, 0.35, 33),
    }[kind]
    first = kind == "Entrance"
    clay = Clay(seed)
    # The same knots as the approved 2A vaults, as (X, along the trail, Z, radius).
    main = [
        (6.75, -2.3, -1.4, 2.0),
        (6.1, -1.65, 2.1, 1.55),
        (5.2, -1.42, h * 0.61, 1.34),
        (2.6 + skew, -0.49, h * 0.90, 1.22),
        (skew - 0.96, 0.76, h, 1.18),
        (-3.52, 1.49, h * 0.93, 1.18),
        (-5.85, 1.42, h * 0.53, 1.22),
        (-6.75, 2.15, -1.2, 1.95),
    ]
    if first:
        main[2:5] = [
            (5.2, -2.05, 4.1, 1.32),
            (2.9, -1.6, 6.15, 1.22),
            (-1.4, -0.5, 7.5, 1.25),
        ]
        # The far side sweeps back so the last red caps stand in front of it.
        main[5:] = [
            (-4.2, 3.0, 6.6, 1.15),
            (-6.0, 5.0, 3.9, 1.15),
            (-6.7, 5.8, -1.2, 1.8),
        ]
    main = [(x, -s, z, r) for x, s, z, r in main]
    girth = 0.62 * slim
    moss = dict(
        SUN_MOSS if first else SHADE_MOSS,
        thick=0.15,
        clump=3.4,
        cover=-0.05 if first else 0.22,
        spill=0.42,
    )
    moss.update(plush or {})
    rope(clay, main, 5, 0.62, paint, moss, seed, girth, groove=groove)
    second = [
        (-6.6, 1.2, -1.2, 1.25),
        (-5.8, 0.4, 2.6, 0.95),
        (-5.0, 1.7, h * 0.74, 0.72),
        (-3.0, 1.7, h + 0.5, 0.58),
        (-0.6, 0.8, h + 1.95, 0.50),
        (2.4, -1.0, h + 1.75, 0.42),
        (6.0, -3.2, h * 0.86, 0.36),
        (7.6, -4.3, 2.0, 0.4),
        (8.0, -4.6, -1.0, 0.5),
    ]
    if first:
        # Here Y points back up the trail, so the thin root follows with a minus.
        second[:4] = [
            (-7.0, -5.2, -1.2, 1.25),
            (-6.3, -4.6, 2.6, 0.9),
            (-5.6, -3.4, 5.6, 0.72),
            (-3.4, -1.0, h + 0.5, 0.58),
        ]
    rope(clay, second, 2, 1.3, paint, moss, seed + 60, 0.7 * slim, 90, 40, groove)
    return clay


def runner():
    """A single exposed root draped along a bank."""
    clay = Clay(41)
    clay.tube(
        [
            (0.35, 1.9, -0.65, 0.28),
            (0.15, 1.35, 0.12, 0.34),
            (0.3, 0.5, 0.55, 0.40),
            (-0.05, -0.4, 0.42, 0.38),
            (0.25, -1.3, 0.25, 0.3),
            (0.2, -2.0, -0.6, 0.22),
        ],
        blue_bark,
        "Bark",
        count=54,
        sides=24,
        flutes=4,
        twist=0.8,
        rough=0.14,
        moss=dict(SHADE_MOSS, tufts=420, cover=0.15),
    )
    return clay


def red_cap(kind):
    """A plush cap, pleated gills and a stem that swells into the moss."""
    radius, height, tilt, seed, peak, cone, spots = {
        "Parasol": (
            3.2,
            5.75,
            -0.15,
            51,
            0.98,
            1.45,
            ((9, 0.40), (12, 0.72), (5, 0.17)),
        ),
        "Dome": (1.85, 3.05, 0.10, 52, 0.78, 1.8, ((10, 0.74), (7, 0.43), (3, 0.16))),
        "Button": (0.96, 1.75, -0.08, 53, 0.86, 2.0, ((8, 0.70), (5, 0.36), (1, 0.0))),
    }[kind]
    clay = Clay(seed)
    r, lean = radius, np.sign(tilt)
    # The foot leans out from under the cap, as in the approved studies.
    foot = -lean * 0.24 * r
    neck = (0, 0, height + 0.10 * r)
    _points, _ = clay.tube(
        [
            (foot * 1.1, 0, -0.5 - 0.1 * r, 0.40 * r),
            (foot, 0, 0.02 * r, 0.33 * r),
            (foot * 0.25 - lean * 0.02 * r, 0, 0.34 * height, 0.205 * r),
            (0.09 * lean * r, 0, 0.70 * height, 0.175 * r),
            (*neck[:2], neck[2], 0.25 * r),
        ],
        lambda t: (
            mix(rgb("d2bd8a"), rgb("eadcb0"), soft(0, 0.4, t)),
            mix(rgb("f1e4bd"), rgb("fff6d8"), soft(0, 0.4, t)),
        ),
        "Flesh",
        count=40,
        sides=56,
        flutes=12,
        twist=0.10,
        rough=0.045,
    )
    around, sides = 40, 240
    a = np.linspace(0, tau, sides, endpoint=False)
    wobble = 0.018 * np.cos(3 * a + seed) + 0.012 * np.cos(5 * a + 2 * seed)
    u = np.linspace(0, 1, around)
    ring = np.sin(u * pi / 2) ** 0.92 * (0.985 + 0.015 * np.cos(u * pi))

    # A broad cone that rounds over into a steep rim.
    def crest(q):
        return peak * r * (1 - np.clip(q, 0, 1) ** cone) ** 0.80

    dome = crest(np.sin(u * pi / 2) ** 0.92)
    lip = np.linspace(0, 1, 9)[1:] * pi
    # Roll the rim under before the gills begin.
    ring = np.r_[ring, 0.955 + 0.045 * np.cos(lip)]
    rise = np.r_[dome, -0.045 * r * np.sin(lip * 0.62)]
    shape = np.stack(
        (
            np.outer(ring, np.cos(a) * (1 + wobble)) * r,
            np.outer(ring, np.sin(a) * (1 + wobble)) * r,
            rise[:, None] + np.outer(ring**3, 0.03 * r * np.cos(2 * a + seed)),
        ),
        -1,
    )
    shape = (
        shape
        + unit(shape + [0, 0, 0.4 * r])
        * (0.007 * r * noise(shape / r, 9, seed))[..., None]
    )
    turn = np.array([[cos(tilt), 0, sin(tilt)], [0, 1, 0], [-sin(tilt), 0, cos(tilt)]])
    tip = radians(9)  # Lift the near rim a little so the gills catch the camera.
    pitch = np.array([[1, 0, 0], [0, cos(tip), -sin(tip)], [0, sin(tip), cos(tip)]])
    turn = pitch @ turn

    def pose(p):
        return p @ turn.T + np.array([0, 0, height])

    level = np.clip(rise / (peak * r), 0, 1)
    red = mix(rgb("a51f26"), rgb("e2322c"), soft(0, 0.45, level))
    red = mix(red, rgb("f0503a"), soft(0.6, 1, level))
    felt = noise(shape / r, 14, seed + 3)[..., None] * 0.035
    chart = np.stack(
        (
            np.outer(ring, np.cos(np.r_[a, tau])),
            np.outer(ring, np.sin(np.r_[a, tau])),
        ),
        -1,
    ) * (r * 1.25 / NAP)
    # Rings run outward and down, so reverse the columns to face out.
    clay.grid(
        pose(shape)[:, ::-1],
        np.clip(red[:, None] + felt, 0, 1)[:, ::-1],
        "Cap",
        wrap=True,
        uv=chart[:, ::-1],
    )
    # Deep rounded pleats from the rim to the neck.
    pleats, k = 40, np.linspace(0, 1, 14)
    out = 0.915 + (0.17 - 0.915) * k
    fold = abs(np.sin(a * pleats / 2 + 0.22 * np.sin(3 * a)))
    depth = 0.062 * r * np.sin(np.clip(k * 1.04, 0, 1) * pi) ** 0.5
    base = -0.035 * r + 0.16 * r * np.sin(k * pi / 2)
    under = np.stack(
        (
            np.outer(out, np.cos(a) * (1 + wobble)) * r,
            np.outer(out, np.sin(a) * (1 + wobble)) * r,
            base[:, None]
            - np.outer(depth, fold - 0.5)
            + np.outer(out**3, 0.03 * r * np.cos(2 * a + seed)),
        ),
        -1,
    )
    shade = 0.15 + 0.85 * fold[None] ** 0.8 * (0.62 + 0.38 * soft(1, 0.1, k)[:, None])
    gill = mix(rgb("d8923f"), rgb("ffe39a"), shade)
    clay.grid(pose(under)[:, ::-1], gill[:, ::-1], "Flesh", wrap=True)
    # Raised cream spots sit on the actual surface and bend with it.
    for count, at in spots:
        for j in range(count):
            spin = tau * j / count + 2.1 * at + clay.rng.uniform(-0.12, 0.12)
            where = np.clip(at + clay.rng.uniform(-0.04, 0.04), 0, 0.88)
            size = clay.rng.uniform(0.070, 0.112) * r
            grid_u, grid_a = np.meshgrid(
                np.r_[1.0, 0.97, 0.82, 0.5, 0.02],
                np.linspace(0, tau, 18, endpoint=False),
                indexing="ij",
            )
            stretch = clay.rng.uniform(1.0, 1.35)

            def cap(v, ang):
                q = np.sin(v * pi / 2) ** 0.92 * (0.985 + 0.015 * np.cos(v * pi))
                z = crest(
                    np.sin(np.clip(v, 0, 1) * pi / 2) ** 0.92
                ) + 0.03 * r * q**3 * np.cos(2 * ang + seed)
                wide = 1 + 0.018 * np.cos(3 * ang + seed)
                wide = wide + 0.012 * np.cos(5 * ang + 2 * seed)
                return np.stack(
                    (q * r * np.cos(ang) * wide, q * r * np.sin(ang) * wide, z), -1
                )

            c = cap(np.array(where + 1e-3), np.array(spin))
            e = 0.01
            du = unit(cap(np.array(where + e), np.array(spin)) - c)
            da = unit(np.cross(UP, c) + 1e-6)
            n = unit(np.cross(du, da))
            n = n * np.sign(n @ (c + [0, 0, 0.3 * r]))
            flat = (
                c
                + (grid_u * np.cos(grid_a))[..., None] * du * size
                + (grid_u * np.sin(grid_a))[..., None] * da * size * stretch
            )
            # Drop each point back onto the cap along the normal direction.
            q = np.hypot(flat[..., 0], flat[..., 1]) / r
            v = np.interp(q, np.sin(u * pi / 2) ** 0.92, u)
            sat = cap(np.clip(v, 0, 0.985), np.arctan2(flat[..., 1], flat[..., 0]))
            puff = np.array([-0.018, 0.007, 0.019, 0.027, 0.029])[:, None, None] * r
            spot = sat + n * puff
            cream = mix(rgb("e9cf9c"), rgb("fff7dc"), np.r_[0, 0.35, 0.8, 1, 1])
            cream = np.broadcast_to(cream[:, None], spot.shape)
            flip = np.sign(np.cross(du, da) @ n)
            order = slice(None) if flip > 0 else slice(None, None, -1)
            clay.grid(pose(spot)[:, order], cream, "Flesh", wrap=True)
            tip_ring = pose(spot)[-1][order]
            clay.close(tip_ring, cream[-1, 0], "Flesh")
    return clay


def bell(clay, at, r, tilt):
    """A pleated skirt with a frilled hem and a lit cream lining."""
    sides, lobes = 72, 9
    a = np.linspace(0, tau, sides, endpoint=False)
    k = np.linspace(0, 1, 15)
    width = np.interp(
        k,
        (0, 0.10, 0.3, 0.55, 0.8, 0.93, 1),
        (0.04, 0.24, 0.40, 0.52, 0.72, 0.95, 1.04),
    )
    drop = np.interp(k, (0, 0.10, 0.5, 0.9, 1), (0.32, 0.27, -0.16, -0.62, -0.63))
    lobe = np.cos(lobes * a)
    frill = np.outer(soft(0.35, 1, k), 0.075 * lobe)
    wide = width[:, None] * (1 + frill)
    hem = np.outer(soft(0.65, 1, k), -0.075 * lobe + 0.03 * np.cos(2 * lobes * a))
    turn = np.array([[cos(tilt), 0, sin(tilt)], [0, 1, 0], [-sin(tilt), 0, cos(tilt)]])

    def skirt(scale, lift):
        p = np.stack(
            (
                wide * np.cos(a) * scale,
                wide * np.sin(a) * scale,
                drop[:, None] + hem + lift,
            ),
            -1,
        )
        return p * r @ turn.T + np.asarray(at)

    outer = mix(rgb("4d4fc4"), rgb("8f90f6"), soft(0, 0.6, k))
    outer = mix(outer, rgb("d8dcff"), soft(0.72, 1, k))
    fold = 0.87 + 0.13 * np.outer(soft(0.05, 0.5, k), lobe) + 0.0
    outer = np.clip(outer[:, None] * fold[..., None], 0, 1)
    clay.grid(skirt(1, 0)[:, ::-1], outer[:, ::-1], "Petal", wrap=True)
    lining = mix(rgb("f0a85c"), rgb("fff0c4"), soft(0.2, 0.95, k))
    lining = np.broadcast_to(lining[:, None], outer.shape) * (
        0.9 + 0.1 * lobe[None, :, None]
    )
    clay.grid(skirt(0.965, -0.012), np.clip(lining, 0, 1), "Lining", wrap=True)
    # A small clapper hangs just above the hem.
    clay.ball(
        np.asarray(at) + turn @ np.array([0, 0, -0.42]) * r,
        np.array([0.10, 0.10, 0.17]) * r,
        rgb("ffe0a0"),
        "Lining",
        7,
        10,
    )


def bells(kind):
    clay = Clay(61 if kind == "Trio" else 62)
    # Head X, travel, height, radius, then the X of its root.
    heads = {
        "Trio": [
            (-0.88, 0.0, 3.75, 0.66, 0.05),
            (-0.72, 0.95, 2.55, 0.52, 0.22),
            (-0.55, -0.72, 1.75, 0.38, 0.12),
        ],
        "Pair": [(-0.62, 0.1, 2.25, 0.46, 0.05), (-0.45, -0.62, 1.45, 0.34, 0.1)],
    }[kind]
    for x, y, z, r, root in heads:
        stalk(
            clay,
            [
                (root + 0.05, y * 0.4, -0.75, 0.085 * r + 0.03),
                (root, y * 0.45, 0.05, 0.085 * r + 0.02),
                (root + 0.16 * r, y * 0.8, 0.55 * z, 0.08 * r),
                (x + 0.85 * r, y, z + 0.72 * r, 0.07 * r),
                (x + 0.42 * r, y, z + 1.08 * r, 0.065 * r),
                (x + 0.05 * r, y, z + 0.78 * r, 0.06 * r),
                (x, y, z + 0.28 * r, 0.075 * r),
            ],
            "7f8fb0",
            "dbe6f4",
            count=34,
            sides=10,
        )
        bell(clay, (x, y, z), r, 0.12)
    n = 9
    a = clay.rng.uniform(0, tau, n)
    way = np.column_stack((np.cos(a), np.sin(a), np.full(n, 0.9)))
    clay.leaves(
        np.column_stack((0.1 + 0.12 * np.cos(a), 0.12 * np.sin(a), np.full(n, -0.12))),
        way,
        UP - 0.3 * way,
        clay.rng.uniform(0.32, 0.55, n),
        rgb("1c5f58"),
        rgb("5db585"),
        "Leaves",
        dict(LEAF, width=(0.05, 0.13, 0.17, 0.11, 0.01), droop=0.45),
    )
    return clay


def fiddlehead(clay, x, y, size, lean=0.0):
    """One tapering spiral with small buds along its outer edge."""
    knots = [
        (x + 0.30 * size, y, -0.55, 0.12 * size),
        (x + 0.26 * size, y, 0.0, 0.115 * size),
        (x + 0.42 * size, y, 0.8 * size, 0.10 * size),
        (x + 0.40 * size + lean, y, 1.45 * size, 0.092 * size),
    ]
    center = np.array([x - 0.22 * size + lean, 1.95 * size])
    for i in range(22):
        a = -0.12 + i * 0.44
        r = 0.60 * size * (1 - i / 25) ** 1.15
        knots.append(
            (
                center[0] + r * cos(a),
                y,
                center[1] + r * sin(a),
                size * (0.088 - 0.0029 * i),
            )
        )
    points, _out = clay.tube(
        knots,
        lambda t: (
            mix(rgb("3f7f34"), rgb("5aa63c"), t),
            mix(rgb("8fc452"), rgb("d3ea70"), t),
        ),
        "Stem",
        count=120,
        sides=14,
        flutes=2,
        rough=0.05,
    )
    middle = points.mean(axis=1)
    along = unit(np.gradient(middle, axis=0))
    pick = np.arange(8, 110, 2)
    edge = unit(np.cross(along, [0, 1, 0]))[pick]
    edge = (
        edge
        * np.sign(((middle[pick][:, [0, 2]] - center) * edge[:, [0, 2]]).sum(1) + 1e-6)[
            :, None
        ]
    )
    for side in (-1, 1):
        clay.leaves(
            middle[pick] + edge * 0.05 * size,
            edge + 0.9 * along[pick] + [0, 0.8 * side, 0],
            np.cross(along[pick], edge) * side + 0.4 * edge,
            0.105 * size,
            rgb("6fae44"),
            rgb("cfe873"),
            "Leaves",
            PINNA | {"width": (0.2, 0.38, 0.05)},
        )


def curls(kind):
    clay = Clay(71)
    fiddlehead(clay, 0, 0, 0.92)
    if kind == "Curl pair":
        fiddlehead(clay, 0.30, 0.55, 0.60)
    fronds(clay, 5, 0.50, SHADY, 9, seed=0.5)
    return clay


def fronds(clay, count, length, palette, pairs, seed=0.0, lift=0.9):
    """Arching blades with paired leaflets that shrink toward the tip."""
    dark, mid, light = (rgb(c) for c in palette)
    for i in range(count):
        a = tau * i / count + seed + clay.rng.uniform(-0.2, 0.2)
        long = length * clay.rng.uniform(0.82, 1.15)
        way = np.array([cos(a), sin(a)])
        up = lift * clay.rng.uniform(0.8, 1.15)
        knots = [
            (*(way * 0.02 * long), -0.35, 0.016 * long + 0.004),
            (*(way * 0.05 * long), 0.03, 0.015 * long + 0.004),
            (*(way * 0.35 * long), 0.52 * up * long, 0.012 * long),
            (*(way * 0.78 * long), 0.62 * up * long, 0.008 * long),
            (*(way * 1.12 * long), 0.36 * up * long, 0.003 * long),
        ]
        _points, _ = clay.tube(
            knots, (dark, mid), "Stem", count=18, sides=5, flutes=2, rough=0.0
        )
        fine = spline([k[:3] for k in knots], 80)[24:]
        at = np.linspace(0, len(fine) - 2, pairs).astype(int)
        along = unit(np.gradient(fine, axis=0))[at]
        k = np.linspace(0, 1, pairs)
        size = 0.44 * long * (np.sin((0.16 + 0.80 * k) * pi) ** 0.75) + 0.02
        side = unit(np.cross(along, UP))
        tone = mix(mid, light, 0.15 + 0.75 * k)
        for hand in (-1, 1):
            clay.leaves(
                fine[at],
                side * hand + 0.42 * along,
                np.cross(side, along) + 0.05 * UP,
                size,
                mix(dark, mid, 0.3 + 0.6 * k),
                tone,
                "Leaves",
                PINNA,
            )
        clay.leaves(
            fine[at[-1:]],
            along[-1:],
            np.cross(side, along)[-1:],
            0.2 * long,
            mid,
            light,
            "Leaves",
            PINNA,
        )


def fern(kind):
    clay = Clay(74 if kind == "Crown" else 75)
    if kind == "Crown":
        fronds(clay, 9, 1.15, ("14595a", "2f9474", "93d58a"), 13)
        fronds(clay, 5, 0.75, ("2f8a66", "5fb56a", "c1e884"), 11, 0.4, 1.35)
    else:
        fronds(clay, 7, 0.72, ("2a7a4a", "5cab4e", "b9dd68"), 10, 0.2, 0.75)
    return clay


def clover(kind):
    clay = Clay(81 if kind == "Tall" else 82)
    heads = (
        [(0, 0, 0.98, 0.52), (0.42, 0.40, 0.70, 0.42), (-0.05, -0.50, 0.60, 0.40)]
        + [(0.55, -0.30, 0.44, 0.33), (-0.32, 0.36, 0.40, 0.30)]
        if kind == "Tall"
        else [
            (0.42 * cos(a) * k, 0.55 * sin(a) * k, 0.18 + 0.16 * (1 - k), 0.21)
            for a, k in zip(np.arange(12) * 2.4, np.linspace(0.1, 1.25, 12))
        ]
    )
    for i, (x, y, z, size) in enumerate(heads):
        lean = np.array([-0.16, 0.30, 1.0]) + clay.rng.normal(0, 0.12, 3)
        up = unit(lean)
        stalk(
            clay,
            [
                (x * 0.35, y * 0.35, -0.38, 0.035 * size + 0.006),
                (x * 0.45, y * 0.45, 0.0, 0.035 * size + 0.006),
                (x * 0.9, y * 0.9, 0.62 * z, 0.032 * size + 0.004),
                (x, y, z, 0.03 * size + 0.003),
            ],
            "4f8f36",
            "a9d25c",
            sides=6,
        )
        n = 4 if i % 3 == 0 else 3
        a = tau * np.arange(n) / n + clay.rng.uniform(0, tau)
        east = unit(np.cross(up, [0, 1, 0]))
        north = np.cross(up, east)
        way = np.cos(a)[:, None] * east + np.sin(a)[:, None] * north + 0.16 * up
        tone = clay.rng.uniform(0.9, 1.08)
        clay.leaves(
            np.tile([x, y, z], (n, 1)),
            way,
            np.tile(up, (n, 1)),
            size,
            rgb("c5e27a") * tone,
            rgb("56b03a") * tone,
            "Leaves",
            CLOVER,
        )
    return clay


def daisy(kind):
    clay = Clay(85 if kind == "Trio" else 86)
    heads = [(0, 0, 0.66, 0.27), (0.24, -0.34, 0.50, 0.22), (0.18, 0.38, 0.42, 0.20)]
    for x, y, z, size in heads if kind == "Trio" else heads[1:]:
        up = unit(np.array([-0.38, 0.62, 0.9]) + clay.rng.normal(0, 0.12, 3))
        at = np.array([x, y, z])
        stalk(
            clay,
            [
                (x * 0.5, y * 0.5, -0.35, 0.016),
                (x * 0.6, y * 0.6, 0, 0.015),
                (x * 1.0, y - 0.03, 0.66 * z, 0.013),
                (*(at - up * 0.02), 0.013),
            ],
            "4f8f36",
            "a9d25c",
            sides=6,
        )
        east = unit(np.cross(up, [0, 1, 0]))
        north = np.cross(up, east)
        for layer, n in enumerate((13, 9)):
            a = tau * (np.arange(n) + 0.5 * layer) / n
            way = np.cos(a)[:, None] * east + np.sin(a)[:, None] * north
            clay.leaves(
                at + way * 0.10 * size + up * 0.012 * layer,
                way + (0.12 + 0.18 * layer) * up,
                np.tile(up, (n, 1)),
                size * (1 - 0.12 * layer),
                rgb("e8e6d8"),
                rgb("ffffff"),
                "Petal",
                PETAL,
            )
        # A domed yolk faces the same way as its petals.
        start = len(clay.points)
        clay.ball(
            (0, 0, 0),
            np.array([0.27, 0.27, 0.17]) * size,
            lambda out: mix(rgb("e08a1c"), rgb("ffd84a"), soft(-0.1, 0.8, out[..., 2])),
            "Petal",
            7,
            14,
            0.05,
        )
        turn = np.stack((east, north, up), axis=1)
        clay.points[start] = clay.points[start] @ turn.T + at + up * 0.03
    n = 12
    a = clay.rng.uniform(0, tau, n)
    way = np.column_stack((np.cos(a), np.sin(a), np.full(n, 0.55)))
    clay.leaves(
        np.column_stack((0.12 * np.cos(a) + 0.1, 0.18 * np.sin(a), np.full(n, -0.05))),
        way,
        UP - 0.2 * way,
        clay.rng.uniform(0.18, 0.30, n),
        rgb("3f7f34"),
        rgb("9ccf52"),
        "Leaves",
        LEAF,
    )
    return clay


def bush(kind):
    sun = kind == "Sun"
    clay = Clay(91 if sun else 92)
    colors = SUNNY if sun else SHADY
    for i in range(3):
        a = tau * i / 3
        stalk(
            clay,
            [
                (0.08 * cos(a), 0.08 * sin(a), -0.45, 0.06),
                (0.1 * cos(a), 0.1 * sin(a), 0.1, 0.05),
                (0.3 * cos(a), 0.3 * sin(a), 0.6, 0.03),
            ],
            "4d3a33",
            "8a6a4c",
        )
    for x, y, z, r in [
        (0, 0, 0.72, 0.66),
        (0.52, 0.34, 0.50, 0.50),
        (-0.42, 0.46, 0.44, 0.45),
        (0.18, -0.62, 0.46, 0.50),
        (-0.48, -0.32, 0.40, 0.42),
    ]:
        size = 0.21 if sun else 0.24
        foliage(clay, (x, y, z), (r, r, 0.86 * r), int(480 * r**2), size, colors)
    return clay


def cushion(kind):
    """A springy pad covered in leaflets. The knoll shows an old root underneath."""
    clay = Clay({"Cushion": 95, "Jade cushion": 96, "Knoll": 97}[kind])
    colors = {
        "Cushion": ("41802d", "8fbe3c", "d8e85e"),
        "Jade cushion": ("165c5c", "2f9184", "8fd3a4"),
        "Knoll": ("2b6a3c", "7fae3c", "cfe256"),
    }[kind]
    dark, mid, light = (rgb(c) for c in colors)
    pads = [
        ((0, 0, 0.05), (0.62, 0.78, 0.50)),
        ((0.30, 0.62, 0.0), (0.42, 0.46, 0.36)),
        ((0.12, -0.70, 0.0), (0.46, 0.5, 0.33)),
    ]
    if kind == "Knoll":
        clay.tube(
            [
                (0.35, 1.0, -0.6, 0.5),
                (0.2, 0.55, 0.05, 0.62),
                (0.1, -0.1, 0.28, 0.66),
                (0.2, -0.7, 0.05, 0.55),
                (0.3, -1.1, -0.6, 0.42),
            ],
            blue_bark,
            "Bark",
            count=36,
            sides=26,
            flutes=5,
            twist=0.7,
            rough=0.14,
        )
        pads = [((0.12, 0.05, 0.55), (0.66, 0.92, 0.44))]
    for center, radii in pads:
        center, radii = np.array(center), np.array(radii)
        clay.ball(center, radii, dark, "Moss pile", 14, 22, 0.05, 4)
        n = int(1500 * radii[0] * radii[1])
        out = unit(spread(n, -0.35) + clay.rng.normal(0, 0.05, (n, 3)))
        # Round tufts across the pad, darker in the creases between them.
        tuft = noise(out, 7.5, 12)
        lift = np.clip(
            0.36 + 0.42 * out[:, 2] + 0.35 * tuft + clay.rng.normal(0, 0.08, n), 0, 1
        )
        tone = mix(mix(dark, mid, soft(0, 0.5, lift)), light, soft(0.5, 1, lift))
        fall = unit(-UP - out * (out @ -UP)[:, None] + 1e-3)
        way = 0.6 * fall + 0.75 * out + clay.rng.normal(0, 0.35, (n, 3))
        clay.leaves(
            center + out * radii * (0.97 + 0.06 * tuft)[:, None],
            way,
            out,
            clay.rng.uniform(0.085, 0.15, n),
            tone * 0.75,
            tone * 1.06,
            "Moss pile",
            LEAF | {"rows": (0, 0.55, 1), "width": (0.14, 0.32, 0.05)},
            normal=out,
        )
    # A buried ring keeps the pad seated on a slope.
    clay.roots[0] = clay.points[0][:, 2] < clay.points[0][:, 2].min() + 0.08
    return clay


def canopy(kind):
    """Background trees with fewer, larger leaves and a paler wash."""
    clay = Clay({"Rounded": 101, "Layered": 102, "Thicket": 103}[kind])
    h = {"Rounded": 8.0, "Layered": 10.5, "Thicket": 3.2}[kind]
    paint = (rgb("6d6a5c"), rgb("a99a78"))
    if kind != "Thicket":
        clay.tube(
            [
                (0, 0, -1.5, 1.0),
                (0, 0, 0.6, 0.72),
                (0.3, 0, 0.5 * h, 0.5),
                (0, 0, h, 0.2),
            ],
            paint,
            "Bark",
            count=20,
            sides=14,
            rough=0.08,
        )
    masses = {
        "Rounded": [
            ((-1.9, 0.3, 7.0), 2.0),
            ((1.9, 0.3, 7.3), 2.0),
            ((0, 0.8, 8.4), 2.3),
            ((0.3, -1.0, 9.6), 2.1),
        ],
        "Layered": [
            ((-2.1, 0.4, 7.2), 1.8),
            ((1.9, 0.4, 8.4), 1.9),
            ((-1.0, 0.5, 9.9), 1.9),
            ((0.9, 0, 11.3), 2.0),
            ((-0.2, 0, 12.9), 1.6),
        ],
        "Thicket": [
            ((-1.9, 0.2, 0.7), 1.5),
            ((0.2, 0.4, 1.4), 1.9),
            ((2.1, 0, 0.8), 1.6),
        ],
    }[kind]
    if kind == "Thicket":
        clay.tube(
            [(0, 0, -1.2, 0.35), (0, 0, 0.2, 0.3), (0.1, 0, 1.2, 0.2)],
            paint,
            "Bark",
            count=8,
            sides=8,
        )
    for center, r in masses:
        foliage(
            clay, center, (r, r * 0.9, r * 0.8), int(52 * r**2), 0.80, PALE, low=-0.7
        )
    return clay


def build_all():
    makers = {
        "Broadleaf | Broad": broad,
        "Broadleaf | Leaning": leaning,
        "Broadleaf | Tall": tall,
        "Root | Runner": runner,
        "Fern | Curl": lambda: curls("Curl"),
        "Fern | Curl pair": lambda: curls("Curl pair"),
    }
    families = {
        "Shade tree": shade_tree,
        "Root arch": arch,
        "Red cap": red_cap,
        "Blue bells": bells,
        "Fern": fern,
        "Clover": clover,
        "Daisy": daisy,
        "Bush": bush,
        "Moss": cushion,
        "Canopy": canopy,
    }

    def make(name):
        family, kind = name.split(" | ")
        clay = makers[name]() if name in makers else families[family](kind)
        return clay.make(name)

    return make
