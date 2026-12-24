"""The big log he can run on, in three pieces of 4 m. Local +Y faces the player, +X is screen
left, the ground is at zero.

`ramp` has the way up, `blunt` the ringed face, and `middle` repeats until the log is long
enough. All three take their bark and moss from rules that repeat every 4 m, so any piece can
follow any other. One recipe makes the film mesh and the three game levels. Here `s` counts
meters along the log, away from the player.
"""

from math import pi, tau
from types import SimpleNamespace

import numpy as np
from forest_film import warm_bark
from forest_forms import unit
from ottie_coat import mix, rgb, soft

# The rules' numbers, from BigLogSize in MoveSettings.cs.
WIDE, HIGH, RAMP, CURVE = 1.70, 1.00, 3.0, 0.6
PIECE = 4.0
PIECES = ("ramp", "blunt", "middle")
BARK, CUT, PILE = "Bark", "Cut wood", "Moss pile"
CREAM, RING = rgb("f7cb7a"), rgb("bd7a30")
LOW, FULL = rgb("4f8f1c"), rgb("b2d83a")
# Where the log is widest, and the middle of the rings.
BELLY = 0.45
# Half the width of the moss, and how deep the bark's grooves are.
STRIP, GROOVE = 0.52, 0.026
# Meters in one repeat of the bark picture.
GRAIN = 2.0

FILM = SimpleNamespace(
    step=0.05, side=48, pad=22, cut=28, tufts=11000, edge=1800, leaf=0.066, rings=4
)
LEVELS = (
    SimpleNamespace(
        step=0.2, side=18, pad=9, cut=7, tufts=1600, edge=300, leaf=0.088, rings=4
    ),
    SimpleNamespace(
        step=0.4, side=8, pad=6, cut=5, tufts=640, edge=140, leaf=0.12, rings=4
    ),
    SimpleNamespace(
        step=1.0, side=5, pad=4, cut=1, tufts=50, edge=30, leaf=0.28, rings=2
    ),
)


def rise(s):
    """The height of the ramp, like BigLogSize.Rise."""
    s = np.asarray(s, float)
    k = HIGH / (RAMP - CURVE)
    middle = k * (s - CURVE / 2)
    foot = k * s * s / (2 * CURVE)
    head = HIGH - k * (RAMP - s) ** 2 / (2 * CURVE)
    out = np.where(s < CURVE, foot, np.where(s <= RAMP - CURVE, middle, head))
    return np.where(s <= 0, 0, np.where(s >= RAMP, HIGH, out))


def outline():
    """One side of the round log from the ground up to the middle of its top."""
    a = np.linspace(0, 1, 400)
    low = np.linspace(0, BELLY, 200)
    x = WIDE / 2 * (1 - ((BELLY - low) / 0.85) ** 2.5) ** 0.4
    b = np.sin(a * pi / 2)
    top = np.cos(a * pi / 2) ** (2 / 2.6) * WIDE / 2
    high = BELLY + (HIGH - 0.008 - BELLY) * b ** (2 / 2.6)
    p = np.vstack((np.column_stack((x, low))[:-1], np.column_stack((top, high))))
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return p, way


SHAPE, WAY = outline()
# Where bark gives way to the moss on top.
INNER = np.interp(-0.42, -SHAPE[199:, 0], WAY[199:])


def around(way):
    """The point this many meters up the side."""
    return np.stack((np.interp(way, WAY, SHAPE[:, 0]), np.interp(way, WAY, SHAPE[:, 1])), -1)


def over(x):
    """Height of the round top this far from the middle."""
    return np.interp(abs(np.asarray(x)), SHAPE[199:, 0][::-1], SHAPE[199:, 1][::-1])


def climb(z):
    """How far up the side a height is. The top counts as reached a little early."""
    return np.minimum(np.interp(z, SHAPE[:, 1], WAY), INNER)


def lid(kind, s):
    return rise(s) if kind == "ramp" else np.full_like(np.asarray(s, float), 9.0)


def waves(s, seed, count=3):
    """A soft line that comes back to where it began after one piece."""
    rng = np.random.default_rng(seed)
    total = 0
    for k in range(1, count + 1):
        total = total + np.sin(tau * k * s / PIECE + rng.uniform(0, tau)) / k**0.7
    return total / count**0.5


def grooves(way, s, hand):
    """Broad bands of bark that wander along the log, from 0 in a groove to 1 on a band."""
    seed = 11 if hand > 0 else 23
    bend = 0.24 * waves(s, seed, 2) + 0.09 * waves(s + way * 0.5, seed + 1, 3)
    phase = 4.3 * way / WAY[-1] + bend + 0.3 * (hand > 0)
    band = abs(np.sin(pi * phase))
    return soft(0, 0.7, band), band


def flare(kind, s, z, edge):
    """The foot of the ramp spreads out a little."""
    if kind != "ramp":
        return 0
    return 0.115 * soft(1.7, 0, s) ** 1.4 * np.clip(z / np.maximum(edge, 1e-3), 0, 1)


def bevel(kind, s):
    """The bark turns in at the blunt end."""
    return 0.040 * (1 - np.sqrt(1 - np.clip(1 - s / 0.09, 0, 1) ** 2)) if kind == "blunt" else 0


def side(kind, s, share, hand):
    """Bark from the ground to its upper edge. `share` runs from 0 to 1 between them."""
    top = climb(np.minimum(lid(kind, s), 9))
    way = share * top
    p = around(way)
    out = np.stack(
        (np.interp(way, WAY, np.gradient(SHAPE[:, 1], WAY)), -np.interp(way, WAY, np.gradient(SHAPE[:, 0], WAY))),
        -1,
    )
    ridge, band = grooves(way, s, hand)
    # A sawn edge is straight, so the grooves run out there.
    calm = np.where(lid(kind, s) < HIGH - 0.03, soft(1, 0.86, share), 1) * soft(0, 0.05, way)
    p = p - out * ((1 - ridge) * GROOVE * calm + bevel(kind, s))[..., None]
    p[..., 0] += flare(kind, s, p[..., 1], lid(kind, s))
    return np.stack((hand * p[..., 0], -s, np.maximum(p[..., 1], 0)), -1), way, ridge, band


def grid(at, s, k, wrap=1.0):
    """Points and rounded normals of a sheet. `at(s, k)` gives a point for any s and k."""
    e = 0.012
    S, K = np.meshgrid(s, k, indexing="ij")
    p = at(S, K)
    along = at(S + e, K) - at(S - e, K)
    across = at(S, np.clip(K + e, -1, 1)) - at(S, np.clip(K - e, -1, 1))
    return p, unit(np.cross(across, along)) * wrap, S, K


def quads(rows, cols):
    i = np.arange(rows * cols).reshape(rows, cols)
    return np.stack((i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]), -1).reshape(-1, 4)


def rows(kind, step, first=0.0, last=PIECE):
    s = np.linspace(first, last, max(2, int(round((last - first) / step)) + 1))
    if kind == "ramp" and step > 0.3:
        s = np.unique(np.r_[s, 0.3, 0.9, 2.5, RAMP])
    if kind == "blunt" and first < 0.05:
        s = np.unique(np.r_[s, 0.03, 0.09])
    return s


def sheet(p, normal, tone, material, uv, cover, sort):
    shape = p.shape[:2]
    return SimpleNamespace(
        points=p.reshape(-1, 3),
        normals=normal.reshape(-1, 3),
        tones=np.clip(np.broadcast_to(tone, p.shape), 0, 1).reshape(-1, 3),
        uv=np.broadcast_to(uv, (*shape, 2)).reshape(-1, 2),
        cover=np.broadcast_to(cover, shape).ravel(),
        faces=quads(*shape),
        material=material,
        sort=sort,
    )


def facing(faces, points, normals):
    """Turn faces around where they look the other way than their points."""
    a, b, c = (points[faces[:, i]] for i in range(3))
    back = (np.cross(b - a, c - a) * normals[faces].mean(axis=1)).sum(axis=1) < 0
    faces[back] = faces[back][:, ::-1]
    return faces


def bark(kind, d, hand):
    s = rows(kind, d.step)
    # One more row under the next piece hides the crack where two levels of detail meet.
    s = np.r_[s, PIECE + 0.05]
    share = np.linspace(0, 1, d.side + 1)
    p, normal, S, K = grid(lambda a, b: side(kind, a, b, hand)[0], s, share)
    normal = normal * np.sign((normal * [hand, 0, 0.4]).sum(-1, keepdims=True) + 1e-9)
    p[-1] -= normal[-1] * 0.012
    _, way, ridge, band = side(kind, S, K, hand)
    low, high = (c[0] for c in warm_bark(np.ones((1, 1))))
    low, high = low * 0.72, high * 0.84
    lift = 0.04 + 0.70 * ridge * (0.90 + 0.10 * waves(S + way, 5)) + 0.26 * band**5
    if d.side < 10:
        # Too few points for every band, so each keeps some of its neighbors' color.
        lift = 0.45 * lift + 0.55 * 0.58
    tone = mix(low, high, np.clip(lift, 0, 1))
    chart = np.stack((hand * way / GRAIN, S / GRAIN), -1)
    return sheet(p, normal, tone, BARK, chart, 0.0, "bark")


def sawn(kind, d, hand):
    """The pale cut on one side of the moss, up the ramp."""
    last = float(np.interp(over(0.42) - 0.002, rise(np.linspace(1, RAMP, 500)), np.linspace(1, RAMP, 500)))
    # The same steps as the bark beside it, so no crack opens between them.
    s = rows(kind, d.step)
    s = np.r_[s[s < last - 0.02], last]

    def at(S, K):
        edge = side(kind, S, np.ones_like(S), hand)[0]
        x = 0.30 + (hand * edge[..., 0] - 0.30) * np.clip(K, 0, 1)
        return np.stack((hand * x, -S, np.maximum(edge[..., 2], 0) + 0.004 * soft(0, 0.1, S)), -1)

    p, normal, S, K = grid(at, s, np.linspace(0, 1, d.cut + 1))
    normal = normal * np.sign(normal[..., 2:] + 1e-9)
    # The grain follows the edge of the cut and spreads out with it.
    grain = 0.5 - 0.5 * np.cos(pi * 7 * K) if d.cut != 5 else 0.5 - 0.5 * np.cos(pi * 5 * K)
    tone = mix(CREAM, RING, 0.30 * grain * soft(0, 0.1, K) if d.cut > 1 else np.full_like(K, 0.12))
    return sheet(p, normal, tone, CUT, np.zeros(2), 0.0, "cut")


def border(s, hand):
    """Half the width of the moss, ragged and different on the two sides."""
    seed = 41 if hand > 0 else 53
    return STRIP + 0.028 * waves(s, seed, 4) + 0.012 * waves(s, seed + 2, 9)


def bed(kind, S, x):
    """The height of the wood under the moss."""
    return np.minimum(over(x), lid(kind, S) + 0.004)


def moss_at(kind, S, K):
    half = np.where(K < 0, border(S, -1), border(S, 1))
    x = K * half
    pad = 0.020 * (1 - np.clip(abs(K), 0, 1) ** 8) - 0.012 * abs(K) ** 8
    if kind == "blunt":
        # Its front edge hangs over the rim.
        pad = pad - 0.03 * soft(0.12, 0.0, S)
    pad = pad + 0.004 * waves(S * 3 + 2 * x, 61, 5)
    return np.stack((x, -S, np.maximum(bed(kind, S, x) + pad, 0)), -1)


def green(S, x, seed):
    clump = 0.5 + 0.3 * waves(S * 3 + 5 * x, seed, 6) + 0.2 * np.sin(9 * x + 3 * waves(S, seed + 1))
    return mix(LOW, FULL, np.clip(0.60 + 0.35 * (clump - 0.5), 0, 1))


def moss(kind, d):
    s = rows("middle", d.step, 0.035 if kind == "blunt" else 0.0)
    if kind == "ramp" and d.step > 0.3:
        s = np.unique(np.r_[s, 0.3, 0.9, 2.5, RAMP])
    s = np.r_[s, PIECE + 0.05]
    k = np.linspace(-1, 1, d.pad + 1)
    k = np.sign(k) * abs(k) ** 0.8
    p, normal, S, K = grid(lambda a, b: moss_at(kind, a, b), s, k)
    normal = unit(normal * np.sign(normal[..., 2:] + 1e-9) + [0, 0, 0.6])
    p[-1, :, 2] -= 0.01
    chart = np.stack((p[..., 0] / GRAIN, S / GRAIN), -1)
    return sheet(p, normal, green(S, p[..., 0], 71) * 0.80, BARK, chart, 1.0, "moss")


def tufts(kind, d, seed=3):
    """Small leaves that make the moss soft and its edge ragged. Four points each."""
    rng = np.random.default_rng(seed)
    n, m = d.tufts, d.edge
    start = 0.05 if kind == "blunt" else 0.02
    s = np.r_[rng.uniform(start, PIECE, n), np.linspace(start, PIECE, m, endpoint=False) + rng.uniform(0, 0.05, m)]
    hand = np.r_[rng.choice((-1, 1), n), np.tile((-1, 1), m)[:m]]
    k = np.r_[rng.uniform(0, 0.93, n), rng.uniform(0.92, 1.0, m)] * hand
    outer = np.r_[np.zeros(n), np.ones(m)]
    if kind == "blunt":
        front = max(8, m // 5)
        s = np.r_[s, np.full(front, 0.05)]
        k = np.r_[k, np.linspace(-0.96, 0.96, front)]
        hand = np.r_[hand, np.sign(k[-front:])]
        outer = np.r_[outer, np.full(front, 2)]
    e = 0.01
    base = moss_at(kind, s, k)
    along = moss_at(kind, s + e, k) - moss_at(kind, s - e, k)
    normal = np.cross(moss_at(kind, s, np.clip(k + e, -1, 1)) - moss_at(kind, s, np.clip(k - e, -1, 1)), along)
    normal = unit(normal * np.sign(normal[:, 2:] + 1e-9))
    forward = -unit(along)
    count = len(s)
    way = forward * rng.uniform(0.5, 1.0, (count, 1)) + normal * rng.uniform(0.18, 0.45, (count, 1))
    way += np.array([1, 0, 0]) * rng.normal(0, 0.45, (count, 1))
    hang = outer == 1
    way[hang] = (
        forward[hang] * rng.uniform(0.2, 0.7, (hang.sum(), 1))
        + np.column_stack((hand[hang], np.zeros(hang.sum()), np.full(hang.sum(), -0.30)))
    )
    lip = outer == 2
    way[lip] = forward[lip] * 0.35 + [0, 0, -0.9] + rng.normal(0, 0.2, (lip.sum(), 3))
    way = unit(way)
    size = d.leaf * rng.uniform(0.75, 1.25, count) * np.where(outer > 0, 0.85, 1)
    # Sideways growth may not leave the lane's own log or stand above the soles.
    across = unit(np.cross(way, normal))
    width = size * 0.34
    base = base - normal * 0.012
    tip = base + way * size[:, None]
    above = tip[:, 2] - bed(kind, -tip[:, 1], tip[:, 0]) - 0.036
    tip[:, 2] -= np.maximum(above, 0) * (outer == 0)
    middle = base + (tip - base) * 0.45 + normal * (size * 0.16)[:, None]
    tip[:, 2] = np.maximum(tip[:, 2], 0.004)
    points = np.stack((base, middle + across * width[:, None], tip, middle - across * width[:, None]), 1)
    inside = points[outer == 0]
    points[outer == 0, :, 2] = np.minimum(inside[..., 2], bed(kind, -inside[..., 1], inside[..., 0]) + 0.036)
    points[..., 2] = np.maximum(points[..., 2], 0.002)
    shade = unit(normal + 0.35 * way + [0, 0, 0.35])
    tone = green(s, base[:, 0], 71) * rng.uniform(0.90, 1.08, (count, 1))
    tone = np.stack((tone * 0.74, tone * 0.96, np.minimum(tone * 1.08, 1), tone * 0.96), 1)
    i = np.arange(count)[:, None] * 4
    faces = np.concatenate((i + [0, 1, 2, 3],))
    return SimpleNamespace(
        points=points.reshape(-1, 3),
        normals=np.repeat(shade, 4, axis=0),
        tones=np.clip(tone, 0, 1).reshape(-1, 3),
        uv=np.zeros((count * 4, 2)),
        cover=np.ones(count * 4),
        faces=faces,
        material=PILE,
        sort="tuft",
    )


def closed(p):
    """Mirror one side and close it along the ground, with points there too."""
    other = (p * [-1, 1])[::-1][1:]
    ground = np.linspace(other[-1], p[0], 8)[1:]
    return np.vstack((p, other, ground))


def knots(d):
    """Where the outline of the blunt end has points: the same ones as the bark behind it, so no gap opens."""
    return np.r_[np.linspace(0, INNER, d.side + 1), np.linspace(INNER, WAY[-1], 4)[1:]]


def loop(d, share):
    """The outline of the blunt end, pulled in to this share, rounder further in."""
    p = around(knots(d)) - [0, BELLY]
    right = closed(p)
    a = np.arctan2(right[:, 1], right[:, 0])
    round_ = np.column_stack((np.cos(a) * 0.78, np.sin(a) * 0.61))
    r = mix(round_, right, np.full(len(a), soft(0.70, 0.86, share)))
    return r * share + [0, BELLY + 0.03 * (1 - share)]


def blunt_face(d):
    """The rim of the bark, then pale wood with rings painted on their own loops."""
    out = []
    way = knots(d)
    first = side("blunt", np.zeros(len(way)), way / INNER, 1)[0]
    edge = closed(first[:, [0, 2]])
    rim = np.stack((edge, loop(d, 0.875)))
    low, high = (c[0] for c in warm_bark(np.ones((1, 1))))
    p = np.stack((rim[..., 0], np.full(rim.shape[:2], 0.0), np.maximum(rim[..., 1], 0)), -1)
    facing_ = np.broadcast_to([0.0, 1.0, 0.0], p.shape)
    tone = np.stack((np.tile(mix(low, high, np.array(0.45)), (rim.shape[1], 1)), np.tile(low * 0.7, (rim.shape[1], 1))))
    out.append(sheet(p, facing_, tone, BARK, np.zeros(2), 0.0, "rim"))
    lines = np.linspace(0.70, 0.13, d.rings) if d.rings > 2 else np.array([0.62, 0.30])
    half = 0.017 if d.rings > 2 else 0.035
    shares, tones = [0.89, 0.86], [RING * 0.8, CREAM]
    for r in lines:
        shares += [r + half + 0.006, r + half, r - half, r - half - 0.006]
        tones += [CREAM, RING, RING, CREAM]
    shares, tones = shares + [0.004], tones + [CREAM]
    wood = np.array([loop(d, r) for r in shares])
    p = np.stack((wood[..., 0], np.full(wood.shape[:2], -0.014), np.maximum(wood[..., 1], 0)), -1)
    p[0, :, 1] = -0.03
    tone = np.broadcast_to(np.array(tones)[:, None], p.shape)
    out.append(sheet(p, np.broadcast_to([0.0, 1.0, 0.0], p.shape), tone, CUT, np.zeros(2), 0.0, "cut"))
    return out


def big_log(kind, d=FILM):
    """The parts of one piece."""
    parts = [bark(kind, d, 1), bark(kind, d, -1), moss(kind, d), tufts(kind, d)]
    if kind == "ramp":
        parts += [sawn(kind, d, 1), sawn(kind, d, -1)]
    if kind == "blunt":
        parts += blunt_face(d)
    for p in parts:
        p.faces = facing(p.faces, p.points, p.normals)
    return parts
