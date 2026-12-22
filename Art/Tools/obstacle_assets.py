"""The three gameplay obstacles. Local +Y faces the player, +X is screen left."""

from math import pi, tau

import numpy as np
from forest_film import ROUND, sprigs, warm_bark
from forest_forms import UP, Clay, foliage, noise, unit
from grove_obstacles import BRANCH, LOG, OPENING, SIZES, TRUNK
from ottie_coat import mix, rgb, soft

MOSS = {"low": "3c7a26", "high": "a9cf43"}
PALE, RING = "f6d88c", "bf8240"


def dark_bark(t):
    """Deeper than the scenery, so the shape stands out on the honey trail."""
    low, high = warm_bark(t)
    return low * 0.80, high * 0.74


def mossy(clay, part, sides, mask, thick, n, long):
    """Lay a chosen patch of moss over a finished tube, then grow its sprigs."""
    p = clay.points[part].reshape(-1, sides, 3)
    out = unit(p - p.mean(axis=1, keepdims=True))
    mask = np.clip(mask, 0, 1)
    swell = 0.75 + 0.5 * noise(p, 7, 5)
    clay.points[part] = (p + out * (mask * thick * swell)[..., None]).reshape(-1, 3)
    lift = np.clip(0.5 + 0.35 * out[..., 2] + 0.35 * (swell - 0.75), 0, 1)
    green = mix(rgb(MOSS["low"]), rgb(MOSS["high"]), lift).reshape(-1, 3)
    clay.tones[part] = mix(clay.tones[part], green, mask.ravel())
    clay.covers[part] = np.maximum(clay.covers[part], mask.ravel())
    sprigs(clay, part, sides, n, long)


def rings(r, angle, count, seed):
    """Growth rings on a cut end, wavy enough to look grown."""
    wobble = 0.05 * np.sin(3 * angle + seed) + 0.03 * np.sin(5 * angle + 2 * seed)
    line = 0.5 + 0.5 * np.cos(tau * count * r * (1 + wobble))
    return mix(rgb(PALE), rgb(RING), 0.80 * soft(0.62, 0.95, line))


def shard(clay, angle, radius, wide, thick, low, high, slant):
    """One blunt splinter with rounded edges and a sloping top."""
    a = np.linspace(0, tau, 20, endpoint=False)
    # A rounded rectangle holds a chunky bevel at this scale.
    box = np.stack((np.cos(a), np.sin(a)), -1)
    box = np.sign(box) * abs(box) ** 0.28
    out = np.array([np.cos(angle), np.sin(angle), 0])
    side = np.array([-out[1], out[0], 0])
    rows = [(0, 1), (0.40, 1), (0.42, 1), (0.70, 0.90), (0.95, 0.74), (0.985, 0.70)]
    rows += [(1, 0.60)]
    points, tone = [], []
    for k, s in rows:
        flat = box[:, :1] * 0.5 * wide * s
        deep = box[:, 1:] * 0.5 * thick * s
        z = low + (high - low) * k + slant * k * flat[:, 0]
        center = out * (radius + 0.05 * k)
        points.append(center + side * flat + out * deep + UP * z[:, None])
        grain = 0.5 + 0.5 * np.sin(9 * a + 2 * k + angle)
        shade = mix(rgb("d79a50"), rgb(PALE), np.clip(1.25 * k, 0, 1))
        tone.append(mix(shade, rgb(RING), 0.22 * soft(0.5, 1, grain)))
    points, tone = np.array(points), np.array(tone)
    clay.grid(points, tone, "Cut wood", wrap=True)
    clay.close(points[-1], rgb("fbe6a8"), "Cut wood")


def trunk():
    clay = Clay(201)
    sides = 72
    clay.tube(
        [(0, 0, -0.30, 0.74), (0, 0, 0.05, 0.66), (0.01, 0, 0.45, 0.575)]
        + [(-0.02, 0, 1.2, 0.545), (0.02, 0, 2.05, 0.56)],
        dark_bark,
        "Bark",
        count=46,
        sides=sides,
        flutes=9,
        twist=0.10,
        rough=0.085,
        seed=3,
    )
    # The bark tears at a different height all the way around.
    p = clay.points[0].reshape(-1, sides, 3)
    a = np.arctan2(p[..., 1], p[..., 0])
    tear = 0.10 * np.sin(2 * a + 2.6) + 0.07 * np.sin(5 * a) + 0.03 * np.sin(11 * a)
    p[..., 2] += tear * soft(1.2, 2.05, p[..., 2])
    rim = clay.points[1]
    rim[:-1] = p[-1]
    rim[-1] = (0.02, 0, 1.70)
    clay.tones[1] = np.broadcast_to(rgb("5b3a24"), rim.shape)
    # Pale heartwood fills the break, lower at the front so the crown shows.
    for angle, wide, high, slant in [
        (-1.62, 0.46, 2.52, 0.45),
        (-0.62, 0.40, 2.30, -0.75),
        (0.34, 0.36, 2.20, 0.85),
        (1.28, 0.40, 2.12, -0.60),
        (2.30, 0.40, 2.26, 0.80),
        (3.36, 0.44, 2.44, -0.70),
    ]:
        shard(clay, angle, 0.36, wide, 0.24, 1.72, high, slant)
    b = np.linspace(0, tau, 40, endpoint=False)
    k = np.linspace(0.001, 1, 12)[:, None]
    disc = np.stack(
        (0.42 * k * np.cos(b), 0.42 * k * np.sin(b), 2.03 + 0.03 * np.cos(4 * b) * k),
        -1,
    )
    clay.grid(disc, rings(k, b, 4, 1), "Cut wood", wrap=True)
    # Short toes hug the ground inside one lane.
    for i, angle in enumerate((0.35, 1.30, 2.25, 3.35, 4.35, 5.45)):
        way = np.array([np.cos(angle), np.sin(angle)])
        toe = [
            (*(way * 0.80), -0.22, 0.07),
            (*(way * 0.74), 0.015, 0.12),
            (*(way * 0.60), 0.16, 0.18),
            (*(way * 0.43), 0.50, 0.19),
            (*(way * 0.30), 0.95, 0.08),
        ]
        part = len(clay.points)
        clay.tube(
            toe,
            dark_bark,
            "Bark",
            count=18,
            sides=20,
            flutes=3,
            rough=0.07,
            seed=20 + i,
        )
        if i in (0, 2, 3, 5):
            q = clay.points[part].reshape(-1, 20, 3)
            up = unit(q - q.mean(axis=1, keepdims=True))[..., 2]
            mask = soft(0.15, 0.6, up + 0.3 * noise(q, 5, i))
            mask = mask * soft(0.52, 0.32, q[..., 2])
            mossy(clay, part, 20, mask, 0.02, 700, 0.085)
    # A sawn knot on the player's side stays well inside the lane.
    clay.tube(
        [(-0.26, 0.40, 1.22, 0.17), (-0.32, 0.52, 1.28, 0.135)]
        + [(-0.37, 0.64, 1.34, 0.115)],
        dark_bark,
        "Bark",
        count=10,
        sides=24,
        flutes=4,
        rough=0.05,
        rooted=False,
        seed=31,
    )
    saw(clay, clay.points[-1][:-1].copy(), np.array([0, 0, 1.2]), 0.86, 2, 3)
    # Moss drapes over the left shoulder.
    p = clay.points[0].reshape(-1, sides, 3)
    a = np.arctan2(p[..., 1], p[..., 0])
    turn = abs((a - 0.62 + pi) % tau - pi)
    hem = 1.52 + 0.55 * soft(0.25, 1.15, turn) + 0.09 * np.sin(6 * a)
    mask = soft(hem, hem + 0.07, p[..., 2]) * soft(1.25, 1.0, turn)
    mossy(clay, 0, sides, mask, 0.045, 2600, 0.085)
    return clay


def log():
    clay = Clay(202)
    sides, r = 64, 0.192
    clay.tube(
        [(-0.90, 0, 0.165, r), (-0.45, 0, 0.162, r), (0.2, 0, 0.167, r)]
        + [(0.90, 0, 0.165, r * 0.985)],
        dark_bark,
        "Bark",
        count=60,
        sides=sides,
        flutes=9,
        twist=0.05,
        rough=0.045,
        rooted=False,
        seed=6,
    )
    p = clay.points[0].reshape(-1, sides, 3)
    # Both saw cuts turn toward the player, so a pale face shows from behind.
    ends = 0.80 * (p[..., 1] + 0.2)
    p[..., 0] -= np.sign(p[..., 0]) * ends * soft(0.45, 0.90, abs(p[..., 0]))
    # Settle the underside into the soil.
    low = p[..., 2] < 0.02
    p[..., 2] = np.where(low, -0.02 + 0.25 * (p[..., 2] + 0.03), p[..., 2])
    clay.roots[0] = low.ravel()
    clay.points[1][:-1] = p[-1]
    clay.points[1][-1] = p[-1].mean(axis=0)
    clay.close(p[0][::-1], rgb("5b3a24"), "Bark")
    ring_a, ring_b = p[-1].copy(), p[0].copy()
    body = p.mean(axis=(0, 1))
    for loop, seed in ((ring_a, 1), (ring_b, 4)):
        saw(clay, loop, body, 0.87, 3, seed)
    # One flush knot breaks up the long face.
    a = np.linspace(0, tau, 28, endpoint=False)
    knot = np.stack(
        (-0.16 + 0.072 * np.cos(a), np.full(28, 0.206), 0.19 + 0.058 * np.sin(a)), -1
    )
    saw(clay, knot, body * [0, 1, 1] + [-0.16, 0, 0.03], 1.0, 2, 2)
    q = clay.points[0].reshape(-1, sides, 3)
    up = unit(q - q.mean(axis=1, keepdims=True))[..., 2]
    mask = soft(0.70, 0.90, up + 0.20 * noise(q, 6, 12))
    mask = mask * soft(0.86, 0.76, abs(q[..., 0]))
    mossy(clay, 0, sides, mask, 0.012, 2600, 0.045)
    return clay


def saw(clay, loop, body, share, count, seed):
    """A sawn face on any loop, facing away from the body of the wood."""
    middle = loop.mean(axis=0)
    face = unit(np.cross(loop[0] - middle, loop[len(loop) // 4] - middle))
    face = face * np.sign(face @ (middle - body))
    a = np.linspace(0, tau, len(loop), endpoint=False)
    k = np.r_[np.linspace(0.002, 1, 14), 1.04]
    points = middle + (loop - middle) * share * k[:, None, None]
    points = points + face * np.where(k > 1, -0.006, 0.006)[:, None, None]
    clay.grid(points, rings(k[:, None], a, count, seed), "Cut wood", wrap=True)


def branch():
    clay = Clay(203)
    wide, clear = OPENING
    x = wide / 2 + 0.115
    # One bough rises, crosses the lane and comes down. Bends run along the trail.
    path = [
        (-x, 0.02, -0.20, 0.095),
        (-x, 0.00, 0.03, 0.082),
        (-x + 0.025, -0.05, 0.36, 0.068),
        (-x - 0.030, 0.06, 0.74, 0.070),
        (-x + 0.02, 0.14, 1.08, 0.078),
        (-0.62, 0.25, 1.27, 0.086),
        (0.00, 0.30, 1.245, 0.088),
        (0.62, 0.25, 1.27, 0.086),
        (x - 0.02, 0.14, 1.08, 0.078),
        (x + 0.030, -0.04, 0.70, 0.070),
        (x - 0.025, 0.05, 0.36, 0.068),
        (x, 0.00, 0.03, 0.082),
        (x, 0.02, -0.20, 0.095),
    ]
    clay.tube(
        path,
        warm_bark,
        "Bark",
        count=120,
        sides=22,
        flutes=4,
        twist=2.2,
        rough=0.10,
        seed=9,
    )
    last = np.zeros((120, 22), bool)
    last[[0, -1]] = True
    clay.roots[0] = last.ravel()
    # Small toes point out and along the trail, never into the opening.
    for s in (-1, 1):
        for along in (-1, 1):
            clay.tube(
                [(s * x, along * 0.02, 0.20, 0.030), (s * x, along * 0.07, 0.07, 0.036)]
                + [(s * (x + 0.02), along * 0.17, 0.005, 0.026)]
                + [(s * (x + 0.02), along * 0.24, -0.06, 0.012)],
                warm_bark,
                "Bark",
                count=12,
                sides=10,
                flutes=2,
                rough=0.05,
                rooted=False,
                seed=40,
            )
    # Three overlapping masses make one solid dome above the bough.
    leaves = ("4f9434", "93cc42", "dcef6a")
    for center, radii, n in [
        ((0, -0.08, 1.74), (0.56, 0.36, 0.52), 170),
        ((-0.46, -0.08, 1.55), (0.42, 0.34, 0.42), 105),
        ((0.46, -0.08, 1.55), (0.42, 0.34, 0.42), 105),
        ((-0.77, 0.02, 1.36), (0.20, 0.27, 0.27), 46),
        ((0.77, 0.02, 1.36), (0.20, 0.27, 0.27), 46),
    ]:
        foliage(clay, center, radii, n, 0.25, leaves, low=-0.62)
    lift(clay, 15)
    # The bright hem marks the slide height on both faces.
    for y, tilt, shift in ((0.27, 0.10, 0), (0.12, 0.0, 0.5), (-0.10, -0.16, 0.25)):
        n = 9
        at = (np.arange(n) + shift) / (n - 0.5) * 2 - 1
        at = at[abs(at) <= 1] * (wide / 2 - 0.085)
        n = len(at)
        size = clay.rng.uniform(0.215, 0.245, n)
        base = np.stack((at, np.full(n, y), clear + 0.008 + size), -1)
        way = np.stack((np.zeros(n), np.full(n, tilt), np.full(n, -1.0)), -1)
        face = np.stack((clay.rng.normal(0, 0.35, n), np.full(n, 1.0), 0 * at), -1)
        tone = rgb("c3dd3e") * clay.rng.uniform(0.86, 1.06, n)[:, None]
        clay.leaves(
            base,
            way,
            face,
            size,
            tone * 0.52,
            np.clip(tone * 1.12, 0, 1),
            "Leaves",
            ROUND | {"droop": 0.10},
            normal=unit(face + 0.35 * UP),
        )
    lift(clay, 18)
    return clay


def lift(clay, corners):
    """Raise whole leaves that dip into the opening."""
    wide, clear = OPENING
    for i, p in enumerate(clay.points):
        if clay.materials[clay.slots[i][0]] != "Leaves" or len(p) % corners:
            continue
        leaves = p.reshape(-1, corners, 3)
        over = (abs(leaves[..., 0]) < wide / 2 + 0.02).any(axis=1)
        dip = np.maximum(clear + 0.004 - leaves[..., 2].min(axis=1), 0) * over
        leaves[..., 2] += dip[:, None]


def fit(clay, name):
    """Trim the finished shape to its recorded size. The ground stays at zero."""
    points = np.concatenate(clay.points)
    width, depth, height = SIZES[name]
    low, high = points.min(axis=0), points.max(axis=0)
    size = np.array([*(high - low)[:2], high[2]])
    print(f"{name}: modeled {size.round(3)}")
    if name == BRANCH:
        # Scaling height would move the slide line, so only the top moves.
        top = high[2]

        def trim(p):
            z = p[:, 2]
            above = 1.30 + (z - 1.30) * (height - 1.30) / (top - 1.30)
            p[:, 2] = np.where(z > 1.30, above, z)
            wide = np.where(p[:, 0] < 0, -low[0], high[0])
            x = abs(p[:, 0])
            edge = 0.90 + (x - 0.90) * (width / 2 - 0.90) / (wide - 0.90)
            p[:, 0] = np.sign(p[:, 0]) * np.where(x > 0.90, edge, x)

    else:
        middle = (low + high)[:2] / 2
        scale = np.array([width / size[0], 1, height / size[2]])
        if name == TRUNK:
            scale[1] = min(1, depth / size[1])

        def trim(p):
            p[:, 0] -= middle[0]
            p *= scale

    for p in clay.points:
        trim(p)
    return clay


def build_all():
    return {
        name: fit(make(), name)
        for name, make in ((TRUNK, trunk), (LOG, log), (BRANCH, branch))
    }
