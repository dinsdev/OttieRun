"""Film versions of the 2C plants. Trunks, feet and origins stay where they were."""

from math import tau

import forest_assets as base
import numpy as np
from forest_forms import UP, Clay, noise, spline, spread, unit
from ottie_coat import mix, rgb, soft

ROUND = {
    "rows": (0, 0.16, 0.40, 0.66, 0.87, 1),
    "width": (0.03, 0.17, 0.40, 0.50, 0.40, 0.12),
    "across": (-1, 0, 1),
    "cup": 0.26,
    "droop": 0.26,
    "vein": 0.16,
}
CURLED = ROUND | {"cup": 0.75, "droop": 0.62}
# Small, narrow blades for moss and felt.
PILE = {
    "rows": (0, 0.55, 1),
    "width": (0.13, 0.17, 0.02),
    "across": (-1, 0, 1),
    "cup": 0.25,
    "droop": 0.30,
}
FIBRE = {
    "rows": (0, 0.6, 1),
    "width": (0.07, 0.06, 0.01),
    "across": (-1, 1),
    "cup": 0.0,
    "droop": 0.45,
}
SUNNY = ("5c9c34", "a0d048", "e4f27a")
FRESH = ("65a838", "b0d650", "eef486")
SHADE = ("2b7a5c", "66b57a", "cdea92")
FAR = ("5c9f5c", "93c65f", "dbe98a")


def warm_bark(t):
    low = mix(rgb("3a2a26"), rgb("4a3022"), soft(0, 0.3, t))
    high = mix(rgb("a37a55"), rgb("bd8a58"), soft(0, 0.3, t))
    return low, high


def old_root(brown):
    """Cool shade in the grooves and weathered brown along the ridges."""

    def paint(t):
        low = mix(rgb("14202f"), rgb("1b2a3a"), soft(0, 0.4, t))
        cool, warm = rgb("46627c"), rgb("9a7654")
        return low, np.broadcast_to(cool + (warm - cool) * brown, low.shape)

    return paint


def tones(clay, lift, palette, worn=0.03):
    """Leaves differ in hue as well as value. A few have started to turn."""
    dark, mid, light = (rgb(c) for c in palette)
    n = len(lift)
    tone = mix(mix(dark, mid, soft(0, 0.5, lift)), light, soft(0.45, 1, lift))
    tone = tone * clay.rng.uniform(0.90, 1.08, n)[:, None]
    tone = mix(tone, rgb("4fae5a"), 0.30 * clay.rng.random(n))
    tone = mix(tone, rgb("f0d95a"), 0.55 * (clay.rng.random(n) < 0.07))
    return mix(tone, rgb("b98238"), 0.75 * (clay.rng.random(n) < worn))


def crown(clay, center, r, leaf, palette, flat=0.55, density=19, low=-0.30):
    """A loose pad of leaf rosettes. Gaps between pads show branches and sky."""
    center = np.asarray(center, float)
    n = max(8, int(density * r**2 * (0.55 / leaf) ** 2))
    out = unit(spread(n, low) + clay.rng.normal(0, 0.16, (n, 3)))
    lobe = 1 + 0.20 * noise(out, 3.0, int(clay.rng.integers(1e6)))
    deep = clay.rng.uniform(0.72, 1.04, n)
    base_ = center + out * [r, r * 0.95, r * flat] * (lobe * deep)[:, None]
    axis = unit(out * [0.75, 0.75, 0.9] + 0.45 * UP + clay.rng.normal(0, 0.18, (n, 3)))
    east = unit(np.cross(axis, [0.3, 1, 0.1]))
    north = np.cross(axis, east)
    k = 5
    a = tau * np.arange(k) / k + clay.rng.uniform(0, tau, (n, 1))
    a = a + clay.rng.normal(0, 0.16, a.shape)
    way = np.cos(a)[..., None] * east[:, None] + np.sin(a)[..., None] * north[:, None]
    way = (way + 0.30 * axis[:, None] - 0.18 * UP).reshape(-1, 3)
    up = np.repeat(axis, k, axis=0)
    at = np.repeat(base_, k, axis=0) + 0.08 * leaf * way
    size = leaf * clay.rng.uniform(0.70, 1.15, n * k)
    lift = 0.44 + 0.34 * out[:, 2] + 0.30 * (deep - 0.88) / 0.16
    lift = np.clip(np.repeat(lift, k) + clay.rng.normal(0, 0.12, n * k), 0, 1)
    tone = tones(clay, lift, palette)
    # Leaf normals lean toward the pad, so a crown still reads as one soft form.
    shade = unit(0.55 * np.repeat(out, k, axis=0) + 0.60 * up)
    curl = clay.rng.random(n * k) < 0.08
    for pick, shape in ((~curl, ROUND), (curl, CURLED)):
        clay.leaves(
            at[pick],
            way[pick],
            up[pick],
            size[pick],
            tone[pick] * 0.82,
            tone[pick] * 1.05,
            "Leaves",
            shape,
            normal=shade[pick],
        )


def branch(clay, start, end, r, paint, sag=0.12):
    """A bent limb with two finer twigs that reach into its crown."""
    start, end = np.asarray(start, float), np.asarray(end, float)
    long = np.linalg.norm(end - start)
    side = clay.rng.normal(0, 0.10 * long, 3)
    knots = [
        (*start, r),
        (*(start + 0.35 * (end - start) + side - [0, 0, sag * long]), 0.74 * r),
        (*(start + 0.72 * (end - start) + 0.6 * side), 0.46 * r),
        (*end, 0.13 * r),
    ]
    clay.tube(
        knots,
        paint,
        "Bark",
        count=18,
        sides=10,
        flutes=3,
        twist=0.3,
        rough=0.10,
        rooted=False,
    )
    fork = spline([k[:3] for k in knots], 20)[13]
    for _ in range(2):
        # Twigs stop inside the leaves, so no bare spikes show on the outline.
        tip = end + np.clip(clay.rng.normal(0, 0.4, 3), -0.6, 0.6) * [1, 1, 0.4]
        clay.tube(
            [(*fork, 0.30 * r), (*((fork + tip) / 2), 0.20 * r), (*tip, 0.05 * r)],
            paint,
            "Bark",
            count=8,
            sides=6,
            flutes=2,
            rooted=False,
        )


TREES = {
    "Broad": (
        11,
        SUNNY,
        [(0, 0, -1.1, 1.05), (0, 0, 0.6, 0.88), (-0.2, 0.1, 3.4, 0.64)]
        + [(0.15, 0, 6.2, 0.50), (-0.2, 0, 9.2, 0.16)],
        [
            ((-3.4, 0.5, 7.2), 1.65, 3.6),
            ((-2.1, 1.7, 9.0), 1.60, 5.2),
            ((0.3, 2.3, 7.4), 1.35, 4.6),
            ((-0.2, 0.1, 11.1), 2.00, 8.4),
            ((2.1, 1.3, 9.5), 1.60, 6.0),
            ((3.5, 0.1, 7.7), 1.55, 4.4),
            ((1.9, -1.8, 8.9), 1.50, 5.6),
            ((-1.9, -1.8, 9.6), 1.60, 6.4),
        ],
    ),
    "Leaning": (
        12,
        FRESH,
        [(0, 0, -1.1, 1.1), (0, 0, 0.5, 0.86), (0.55, 0.1, 2.7, 0.66)]
        + [(0.1, 0.1, 5.2, 0.54), (-1.2, 0.1, 7.4, 0.35), (-2.1, 0, 9.2, 0.14)],
        [
            ((-4.0, 0.5, 7.6), 1.55, 5.8),
            ((-2.9, 1.6, 9.4), 1.50, 7.2),
            ((-2.3, -1.5, 9.8), 1.55, 7.6),
            ((-0.6, 0.4, 11.0), 1.75, 8.6),
            ((1.1, 1.0, 9.0), 1.40, 6.0),
            ((3.0, 0.4, 6.4), 1.40, 3.6),
            ((1.9, -0.9, 7.8), 1.15, 4.8),
        ],
    ),
    "Tall": (
        13,
        SUNNY,
        [(0, 0, -1.2, 1.0), (0, 0, 0.6, 0.78), (-0.3, 0, 4.0, 0.58)]
        + [(0.25, 0, 8.0, 0.44), (0.0, 0, 12.6, 0.14)],
        [
            ((-2.7, 0.4, 8.4), 1.45, 5.6),
            ((-1.4, 1.5, 10.4), 1.45, 7.6),
            ((1.4, 1.4, 9.4), 1.35, 6.8),
            ((2.7, 0.2, 10.7), 1.45, 7.8),
            ((1.0, -1.3, 12.0), 1.55, 9.6),
            ((-1.4, -0.9, 12.6), 1.50, 10.4),
            ((0.1, 0.2, 14.3), 1.65, 12.2),
        ],
    ),
}


def broadleaf(kind):
    seed, palette, trunk, crowns = TREES[kind]
    clay = Clay(seed)
    clay.tube(
        trunk,
        warm_bark,
        "Bark",
        count=60,
        sides=44,
        flutes=7,
        twist=0.45,
        rough=0.17,
    )
    moss = dict(base.SUN_MOSS, tufts=260, cover=0.30, leaf=0.12)
    base.flare(clay, trunk[1][3], warm_bark, moss, seed=seed)
    path = spline(trunk, 200)
    for center, r, height in crowns:
        start = path[abs(path[:, 2] - height).argmin()]
        end = np.array(center) - [0, 0, 0.12 * r]
        branch(clay, start[:3], end, max(0.62 * start[3], 0.13), warm_bark)
        crown(clay, center, r, 0.56, palette)
        # Smaller side pads break the outline into layers.
        for _ in range(2):
            way = clay.rng.uniform(0, tau)
            shift = [np.cos(way) * r, np.sin(way) * r, clay.rng.uniform(-0.6, 0.25) * r]
            crown(clay, np.array(center) + shift, 0.55 * r, 0.50, palette)
    return clay


def canopy(kind):
    """Background trees keep the same open pads with fewer, larger leaves."""
    clay = Clay({"Rounded": 101, "Layered": 102, "Thicket": 103}[kind])
    paint = (rgb("5f584c"), rgb("a08c6c"))
    if kind == "Thicket":
        clay.tube(
            [(0, 0, -1.2, 0.35), (0, 0, 0.2, 0.3), (0.1, 0, 1.2, 0.2)],
            paint,
            "Bark",
            count=8,
            sides=8,
        )
        pads = [
            ((-2.0, 0.2, 0.9), 1.5),
            ((0.1, 0.4, 1.8), 1.8),
            ((2.1, 0, 1.0), 1.5),
            ((-0.9, -0.7, 0.9), 1.2),
            ((1.1, -0.8, 0.8), 1.2),
        ]
        for center, r in pads:
            crown(clay, center, r, 0.70, FAR, 0.80, 24, -0.6)
        return clay
    top = {"Rounded": 8.0, "Layered": 11.5}[kind]
    trunk = [(0, 0, -1.5, 1.0), (0, 0, 0.6, 0.72), (0.3, 0, 0.5 * top, 0.5)]
    trunk.append((0, 0, top, 0.16))
    clay.tube(trunk, paint, "Bark", count=22, sides=16, rough=0.13)
    pads = {
        "Rounded": [
            ((-2.4, 0.3, 6.4), 1.75, 4.0),
            ((2.4, 0.3, 6.9), 1.75, 4.4),
            ((0.1, 1.5, 7.9), 1.75, 5.4),
            ((-1.2, -1.0, 8.6), 1.70, 5.8),
            ((1.0, -0.6, 9.7), 1.85, 6.8),
        ],
        "Layered": [
            ((-2.5, 0.4, 6.8), 1.65, 4.4),
            ((2.3, 0.4, 8.0), 1.70, 5.4),
            ((-1.5, 0.6, 9.6), 1.70, 7.0),
            ((1.3, -0.3, 11.2), 1.75, 8.4),
            ((-0.3, 0, 13.0), 1.60, 10.2),
        ],
    }[kind]
    path = spline(trunk, 200)
    for center, r, height in pads:
        start = path[abs(path[:, 2] - height).argmin()]
        clay.tube(
            [
                (*start[:3], 0.55 * start[3]),
                (*((start[:3] + center) / 2 - [0, 0, 0.3]), 0.36 * start[3]),
                (*center, 0.05),
            ],
            paint,
            "Bark",
            count=8,
            sides=7,
            rooted=False,
        )
        crown(clay, center, r, 0.74, FAR, 0.62, 23, -0.5)
    return clay


def bush():
    clay = Clay(91)
    for i in range(3):
        a = tau * i / 3
        way = np.array([np.cos(a), np.sin(a)])
        base.stalk(
            clay,
            [(*(way * 0.08), -0.45, 0.06), (*(way * 0.1), 0.1, 0.05)]
            + [(*(way * 0.3), 0.6, 0.03)],
            "4d3a33",
            "8a6a4c",
        )
    for x, y, z, r in [
        (0, 0, 0.74, 0.64),
        (0.52, 0.34, 0.50, 0.50),
        (-0.42, 0.46, 0.44, 0.45),
        (0.18, -0.62, 0.46, 0.50),
        (-0.48, -0.32, 0.40, 0.42),
    ]:
        crown(clay, (x, y, z), r, 0.21, FRESH, 0.88, 26, -0.75)
    return clay


def arch(kind):
    """The 2C arches with deeper grooves and thousands of moss sprigs."""
    first = kind == "Entrance"
    plush = {
        "tufts": 0,
        "low": "2f6420" if first else "1d5a44",
        "high": "a9cb3f" if first else "8fbd47",
    }
    groove = {"sides": 44, "flutes": 6, "twist": 0.8, "rough": 0.20}
    # Slimmer roots leave room for the taller ridges and the sprigs.
    clay = base.arch(kind, old_root(0.85 if first else 0.30), plush, groove, 0.93)
    for i in range(len(clay.points)):
        if clay.covers[i].max() > 0.4:
            sprigs(clay, i, 44, *((12500, 0.125) if first else (4600, 0.155)))
    return clay


def sprigs(clay, part, sides, n, long):
    """Grow clumps of fine moss from the covered side of one root."""
    p = clay.points[part].reshape(-1, sides, 3)
    along = np.gradient(p, axis=0)
    around = (np.roll(p, -1, 1) - np.roll(p, 1, 1)) / 2
    normal = np.cross(along, around)
    area = np.linalg.norm(normal, axis=-1)
    normal = unit(normal)
    outward = p - p.mean(axis=1, keepdims=True)
    normal = normal * np.sign((normal * outward).sum(-1, keepdims=True))
    cover = clay.covers[part].reshape(-1, sides)
    weight = (area * np.clip(cover - 0.25, 0, None)).ravel()
    pick = clay.rng.choice(weight.size, n, p=weight / weight.sum())
    jitter = clay.rng.uniform(-0.5, 0.5, (n, 2))
    at, out, a, b = (v.reshape(-1, 3)[pick] for v in (p, normal, along, around))
    at = at + a * jitter[:, :1] + b * jitter[:, 1:]
    clump = noise(at, 4.2, 61) + 0.5 * noise(at, 10, 62)
    fall = unit(-UP - out * (out @ -UP)[:, None] + 1e-3)
    size = long * (1 + 0.55 * clump) * clay.rng.uniform(0.75, 1.3, n)
    # Clump tops catch the light. The creases between them stay deep green.
    lift = clay.tones[part][pick] * (1.02 + 0.30 * clump)[:, None]
    lift = lift * clay.rng.uniform(0.88, 1.12, n)[:, None]
    tip = mix(lift, rgb("d2e25a"), 0.38 * soft(0.0, 0.9, clump))
    clay.leaves(
        at - out * 0.01,
        0.62 * out + 0.70 * fall + clay.rng.normal(0, 0.34, (n, 3)),
        out,
        np.maximum(size, 0.04),
        np.clip(lift * 0.60, 0, 1),
        np.clip(tip * 1.10, 0, 1),
        "Moss pile",
        FIBRE | {"width": (0.20, 0.24, 0.03)},
        normal=out,
    )


def red_cap(kind):
    """Brush short wool over the cap. Spots sit higher, so they stay clean."""
    clay = base.red_cap(kind)
    r = {"Parasol": 3.2, "Dome": 1.85, "Button": 0.96}[kind]
    # The cap is the only sheet of 48 rings and 240 columns.
    (part,) = [i for i, p in enumerate(clay.points) if len(p) == 48 * 240]
    p = clay.points[part].reshape(48, 240, 3)
    paint = clay.tones[part].reshape(48, 240, 3)
    down = np.gradient(p, axis=0)
    around = (np.roll(p, -1, 1) - np.roll(p, 1, 1)) / 2
    normal = np.cross(down, around)
    area = np.linalg.norm(normal, axis=-1)
    normal = unit(normal)
    if (normal[10] @ UP).mean() < 0:
        normal = -normal
    n = {"Parasol": 38000, "Dome": 20000, "Button": 10000}[kind]
    weight = area * (np.arange(48) > 0)[:, None]
    pick = clay.rng.choice(area.size, n, p=weight.ravel() / weight.sum())
    jitter = clay.rng.uniform(-0.5, 0.5, (n, 2))
    flat = [v.reshape(-1, 3)[pick] for v in (p, normal, down, around)]
    at = flat[0] + flat[2] * jitter[:, :1] + flat[3] * jitter[:, 1:]
    out, fall = flat[1], unit(flat[2])
    # Neighbouring fibres swirl together into small curls.
    swirl = 2.4 * noise(at / r, 11, 9)[:, None]
    lay = np.cos(swirl) * fall + np.sin(swirl) * np.cross(out, fall)
    size = (0.017 * r + 0.018) * clay.rng.uniform(0.6, 1.35, n)
    clump = noise(at / r, 17, 4)
    tone = mix(paint.reshape(-1, 3)[pick], rgb("f2605a"), np.full(n, 0.72))
    tone = tone * (1 + 0.12 * clump)[:, None]
    clay.leaves(
        at - out * 0.004,
        lay + 0.75 * out + clay.rng.normal(0, 0.28, (n, 3)),
        out,
        size,
        np.clip(tone * 0.80, 0, 1),
        np.clip(mix(tone, rgb("ff9a86"), np.full(n, 0.34)), 0, 1),
        "Wool",
        FIBRE,
        normal=out,
    )
    return clay


def keep(clay, test):
    """Copy the parts whose material name and points pass the test."""
    fresh = Clay(clay.rng.integers(1e6))
    start = np.cumsum([0, *map(len, clay.points)])
    for i, points in enumerate(clay.points):
        name = clay.materials[clay.slots[i][0]]
        if test(name, points):
            fresh.add(
                points,
                clay.faces[i] - start[i],
                clay.tones[i],
                name,
                clay.normals[i],
                clay.roots[i],
                clay.charts[i],
                clay.covers[i],
            )
    return fresh


def shade_tree(kind):
    """The 2C trunks and limbs under open, layered crowns."""
    clay = keep(base.shade_tree(kind), lambda name, _: name != "Leaves")
    for center, r in [
        ((-4.0, 0.7, 8.4), 1.55),
        ((-2.2, 1.2, 10.2), 1.65),
        ((0.7, 0.9, 11.2), 1.75),
        ((3.3, 0.4, 9.6), 1.55),
        ((0.3, -1.7, 9.4), 1.50),
        ((-2.0, -0.9, 11.6), 1.45),
    ]:
        crown(clay, center, r, 0.60, SHADE)
    return clay


def bells(kind):
    """Pale blue skirts that let the light through."""
    clay = base.bells(kind)
    for i, slot in enumerate(clay.slots):
        if clay.materials[slot[0]] == "Petal":
            tone = clay.tones[i]
            clay.tones[i] = mix(tone, rgb("a9bcff"), np.full(len(tone), 0.58))
    return clay


def cushion(kind):
    """Dense, fine moss over the same pads."""
    clay = base.cushion(kind)
    dark, mid, light = {
        "Cushion": ("356f25", "86b43a", "d3e25c"),
        "Jade cushion": ("165650", "3b9179", "9bd4a0"),
        "Knoll": ("275f36", "78a83c", "c8dc58"),
    }[kind]
    pads = (
        [((0.12, 0.05, 0.55), (0.66, 0.92, 0.44))]
        if kind == "Knoll"
        else [
            ((0, 0, 0.05), (0.62, 0.78, 0.50)),
            ((0.30, 0.62, 0.0), (0.42, 0.46, 0.36)),
            ((0.12, -0.70, 0.0), (0.46, 0.5, 0.33)),
        ]
    )
    # Drop the broad 2C leaflets. The solid pads underneath remain.
    fresh = keep(clay, lambda name, p: name != "Moss pile" or len(p) == 14 * 22)
    for center, radii in pads:
        center, radii = np.array(center), np.array(radii)
        n = int(5200 * radii[0] * radii[1])
        out = unit(spread(n, -0.35) + fresh.rng.normal(0, 0.03, (n, 3)))
        tuft = noise(out, 8.5, 12)
        lift = 0.36 + 0.40 * out[:, 2] + 0.38 * tuft + fresh.rng.normal(0, 0.07, n)
        lift = np.clip(lift, 0, 1)
        tone = mix(rgb(dark), rgb(mid), soft(0, 0.5, lift))
        tone = mix(tone, rgb(light), soft(0.5, 1, lift))
        fresh.leaves(
            center + out * radii * (0.97 + 0.07 * tuft)[:, None],
            out * 0.95 + 0.25 * UP + fresh.rng.normal(0, 0.38, (n, 3)),
            unit(np.cross(out, fresh.rng.normal(size=(n, 3)))),
            fresh.rng.uniform(0.07, 0.125, n),
            tone * 0.62,
            tone * 1.08,
            "Moss pile",
            PILE,
            normal=out,
        )
    return fresh


def build_all():
    """Return makers for every source whose mesh changes in 2D."""
    makers = {f"Broadleaf | {k}": (broadleaf, k) for k in TREES}
    makers |= {f"Canopy | {k}": (canopy, k) for k in ("Rounded", "Layered", "Thicket")}
    makers |= {f"Root arch | {k}": (arch, k) for k in ("Entrance", "Crossing", "Bow")}
    makers |= {f"Red cap | {k}": (red_cap, k) for k in ("Parasol", "Dome", "Button")}
    makers |= {
        f"Moss | {k}": (cushion, k) for k in ("Cushion", "Jade cushion", "Knoll")
    }
    makers |= {f"Shade tree | {k}": (shade_tree, k) for k in ("Buttress", "Twist")}
    makers |= {f"Blue bells | {k}": (bells, k) for k in ("Trio", "Pair")}
    makers["Bush | Sun"] = (lambda _: bush(), "Sun")
    return makers

