"""Sculpt Luna's head: one distance field for the skin, plus her separate parts.

`head_field` covers the skull, face and neck collar for the skin that the
assembler joins to `luna_body.body_field`. `parts` adds ears, eyes, brows,
nose, mouth line and whiskers. The cheek and crown locks are part of the skin. `region` and `comb` guide the fur.
Everything is measured from the front and side views of the turnaround, whose
face heights differ by 15 units. This head sits midway between them.
"""

import sys
from functools import lru_cache
from math import pi
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_ottie_film import (
    capsule,
    clear_material,
    closed,
    ellipsoid,
    extract,
    fold,
    linear,
    outward,
    pebbled,
    smin,
    surface,
)
from luna import SIDES, UNIT
from ottie_coat import mix, packed_image, rgb, soft
from ottie_groom import attach, normalize

# Each eye is a true sphere, so gaze is a plain turn about its center. The
# sclera, iris and cornea objects have their origins there.
EYE_CENTER = np.array([36.0, -181.0, 400.0])
EYE_RADIUS = 38.0
IRIS_RADIUS = 19.2
GAZE = (4.5, -5.8)  # Resting turn in degrees, outward and up.
# Visible opening as (turn outward from straight ahead in degrees, height above
# the center), inner corner first. It wraps well round to the side of the head.
UPPER = (
    (-20, -21),
    (-15, -7),
    (-8.5, 3.6),
    (0, 11.8),
    (12, 17.8),
    (28, 21.4),
    (46, 22),
    (64, 19.6),
    (80, 14.5),
    (91, 6.5),
)
LOWER = (
    (-20, -21),
    (-4, -22),
    (13, -21),
    (30, -17.8),
    (46, -13),
    (60, -8.5),
    (75, -4),
    (87, 1.5),
    (91, 6.5),
)
BROW = ((26.5, 428), (34, 438), (45, 447), (57, 450.5), (70, 446), (83, 434))
SMILE = (
    (0, 342.5),
    (8, 339.6),
    (17, 338),
    (28, 340),
    (37.5, 345),
    (44, 352.5),
    (48.5, 359.5),
    (52, 362.5),
)
# The ear opening lies in a plane that faces halfway between front and side.
EAR_TURN = np.radians(41)  # How far the opening faces out to the side.
EAR_ORIGIN = np.array([98.0, -107.0, 470.0])
EAR_NORMAL = normalize(np.array([[np.sin(EAR_TURN), -np.cos(EAR_TURN), 0.065]]))[0]
EAR_ACROSS = np.array([np.cos(EAR_TURN), np.sin(EAR_TURN), 0.0])
EAR_UP = np.cross(EAR_NORMAL, EAR_ACROSS)
# Outer edge of the rim as (across, height). The last points close inside the skull.
EAR_EDGE = (
    (-63, 484),
    (-28, 513),
    (4, 529),
    (28, 535),
    (45, 527),
    (54, 510),
    (58, 486),
    (57, 468),
    (48, 439),
    (25, 401),
    (2, 388),
    (-30, 394),
    (-58, 410),
    (-76, 430),
    (-77, 462),
)
EAR_PIVOT = np.array([84.0, -104.0, 440.0])
RIM = 5.4


# Curves


def spline(points, n, loop=False):
    """Even samples along a Catmull-Rom curve."""
    p = np.asarray(points, float)
    if loop:
        p = np.concatenate([p[-1:], p, p[:2]])
    else:
        p = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    t = np.linspace(0, 1, 24, endpoint=False)[:, None]
    dense = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        dense.append(
            0.5
            * (
                2 * b
                + (c - a) * t
                + (2 * a - 5 * b + 4 * c - d) * t**2
                + (3 * b - a - 3 * c + d) * t**3
            )
        )
    dense = np.concatenate([*dense, p[-2:-1]])
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
    at = np.linspace(0, far[-1], n, endpoint=not loop)
    return np.column_stack([np.interp(at, far, q) for q in dense.T])


def smax(a, b, k):
    return -smin(-a, -b, k)


def near(p, low, high):
    return np.all((p >= low) & (p <= high), axis=-1)


# Eye frame. `s` runs from the inner corner at -1 to the outer corner at 1 and
# `e` is elevation above the line between them, both as seen from the center.


def on_ball(turn, height):
    """Direction from the eye center: degrees outward, and units of height."""
    turn = np.radians(turn)
    flat = np.sqrt(np.maximum(EYE_RADIUS**2 - np.square(height), 1.0))
    q = np.stack((flat * np.sin(turn), -flat * np.cos(turn), height), -1)
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


_inner, _outer = on_ball(*UPPER[0]), on_ball(*UPPER[-1])
EYE_FORWARD = (_inner + _outer) / np.linalg.norm(_inner + _outer)
EYE_RIGHT = (_outer - _inner) / np.linalg.norm(_outer - _inner)
EYE_TOP = np.cross(EYE_RIGHT, EYE_FORWARD)
EYE_TOP *= np.sign(EYE_TOP[2])
EYE_SPAN = np.arccos(_inner @ _outer) / 2


def eye_angles(p):
    """Radius, position between the corners, and elevation of points."""
    q = np.asarray(p, float) - EYE_CENTER
    r = np.linalg.norm(q, axis=-1)
    s = np.arctan2(q @ EYE_RIGHT, q @ EYE_FORWARD) / EYE_SPAN
    return r, s, np.arcsin(np.clip(q @ EYE_TOP / np.maximum(r, 1e-6), -1, 1))


def eye_points(s, e, r):
    a = np.asarray(s) * EYE_SPAN
    flat = np.cos(a)[..., None] * EYE_FORWARD + np.sin(a)[..., None] * EYE_RIGHT
    e = np.asarray(e)[..., None]
    return EYE_CENTER + np.asarray(r)[..., None] * (
        np.cos(e) * flat + np.sin(e) * EYE_TOP
    )


def _fit(edge):
    p = spline(edge, 60)
    _, s, e = eye_angles(EYE_CENTER + EYE_RADIUS * on_ball(*p.T))
    keep = np.abs(s) < 0.985
    base = (1 - s[keep] ** 2) ** 0.5
    return np.polynomial.polynomial.polyfit(s[keep], e[keep] / base, 4, w=base)


_UPPER, _LOWER = _fit(UPPER), _fit(LOWER)


LID_END = 1.42  # Elevation where the lids end, deep in the socket.


def lid_edge(s, upper=True):
    """Elevation of an open lid. It crosses the other one at both corners."""
    s = np.asarray(s, float)
    c = np.clip(s, -1, 1)
    e = np.polynomial.polynomial.polyval(c, _UPPER if upper else _LOWER)
    beyond = np.maximum(np.abs(s) - 1, 0) * (-1.5 if upper else 1.5)
    return e * np.sqrt(1 - c**2) + beyond


def _track(p, line, up, full=False):
    """Distance from a curve, positive on its `up` side.

    By default it counts only the part along `up`, so depth into a surface that
    carries the curve does not matter. `full` keeps the whole distance.
    """
    best = np.full(len(p), 1e6)
    signed = np.full(len(p), 1e3)
    for a, b, ua, ub in zip(line, line[1:], up, up[1:]):
        d = b - a
        t = np.clip((p - a) @ d / (d @ d), 0, 1)[:, None]
        v = p - a - t * d
        far = np.einsum("ij,ij->i", v, v)
        side = np.einsum("ij,ij->i", v, ua + (ub - ua) * t)
        near = far < best
        best = np.where(near, far, best)
        signed = np.where(near, side, signed)
    return np.sign(signed) * np.sqrt(best) if full else signed


@lru_cache(1)
def _outline():
    """The open lids as a closed loop of directions, and which way leads out."""
    a = np.sin(np.linspace(-1, 1, 49) * pi / 2)
    s = np.r_[a, a[-2::-1]]
    e = np.r_[lid_edge(a), lid_edge(a[-2::-1], False)]
    loop = eye_points(s, e, np.ones(len(s))) - EYE_CENTER
    step = np.roll(loop[:-1], -1, 0) - np.roll(loop[:-1], 1, 0)
    step = np.concatenate([step, step[:1]])
    return loop, normalize(np.cross(loop, step))


def rim_width(s, e):
    """Width of the dark rim around an open eye, in units."""
    above = soft(-0.1, 0.16, e)
    low = 1.8 + 0.6 * soft(0.4, 1, s)
    high = 2.2 + 3.6 * soft(-1.0, -0.1, s)
    # A small soft corner instead of a wing.
    corner = 2.2 * np.exp(-(((s - 1) / 0.12) ** 2) - ((e - 0.05) / 0.12) ** 2)
    return low + (high - low) * above + corner


def past_lids(p):
    """Distance outside the eye opening, on a sphere through each point."""
    q = np.asarray(p, float) - EYE_CENTER
    r = np.linalg.norm(q, axis=-1)
    loop, out = _outline()
    ray = q / np.maximum(r, 1e-6)[:, None]
    away = _track(ray, loop, out, full=True)
    # The loop may run either way round. The middle of the opening is inside.
    middle = _track(loop.mean(0)[None] / np.linalg.norm(loop.mean(0)), loop, out)
    return away * -np.sign(middle[0]) * np.clip(r, 20, 60)


# Skin


def _form(p):
    """Skull, cheeks, muzzle and neck before the mouth and eyes are cut."""
    d = ellipsoid(p, (0, -131, 414), (101, 88, 76))
    # A broad flat crown and a rounded forehead over a straight bridge.
    d = smin(d, ellipsoid(p, (0, -140, 455), (83, 66, 40)), 16)
    d = smin(d, ellipsoid(p, (0, -172, 437), (68, 62, 45)), 16)
    d = smin(d, capsule(p, (0, -213, 436), (0, -217, 402), 26, 24.5), 14)
    d = smin(d, capsule(p, (0, -219, 402), (0, -236, 378), 23, 20), 10)
    d = smin(d, ellipsoid(p, (0, -234, 370), (25, 22, 12)), 7)
    # Full cheeks that carry the tufts, over a wide soft jaw.
    d = smin(d, ellipsoid(p, (52, -150, 362), (52, 50, 42)), 22)
    d = smin(d, ellipsoid(p, (66, -170, 369), (24, 24, 17)), 16)
    d = smin(d, capsule(p, (0, -126, 372), (0, -118, 300), 58, 50), 14)
    # A short broad muzzle over a round chin.
    d = smin(d, ellipsoid(p, (0, -192, 351), (62, 48, 30)), 14)
    d = smin(d, ellipsoid(p, (0, -200, 335), (52, 42, 17)), 16)
    pads = ellipsoid(p, (14, -229.5, 356), (25, 29, 20))
    pads = smin(pads, ellipsoid(p, (31, -205, 358), (26, 27, 19)), 12)
    d = smin(d, pads, 5)
    # A little fur laps over the foot of the ear rim.
    d = smin(d, ellipsoid(p, (47, -146, 484), (17, 15, 10)), 9)
    # The mane fills out the back of the skull.
    return smin(d, ellipsoid(p, (0, -98, 398), (80, 51, 62)), 18)


def _ridge(p, d):
    """The brow ridge rises above each eye and falls toward the temple."""
    line = _brow_path()
    ridge = np.full(d.shape, 1e3)
    size = 9 - 5 * np.abs(np.linspace(-1, 1, len(line))) ** 2
    for a, b, ra, rb in zip(line, line[1:], size, size[1:]):
        ridge = np.minimum(ridge, capsule(p, a, b, ra, rb))
    return smin(d, ridge, 9)


@lru_cache(1)
def _brow_path():
    path = spline(BROW, 11) + [0, 4]
    y = _depth(_form, path[:, 0], path[:, 1])
    line = np.column_stack((path[:, 0], y, path[:, 1]))
    # Both ends sink so the ridge melts into the forehead.
    t = np.linspace(-1, 1, 11)
    sink = 5.5 + np.where(t > 0, 11, 6) * np.abs(t) ** 2.5
    return line - slope(_form, line) * sink[:, None]


def _depth(field, x, z, start=-330.0, way=-1):
    """Walk in from the front, or with `way` 1 from behind, to the field."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    p = np.stack((np.abs(x), np.full(x.shape, start), z), -1)
    for _ in range(120):
        p[..., 1] -= way * np.clip(field(p), -2, 20) * 0.9
    return p[..., 1]


@lru_cache(1)
def _smile_path():
    """The mouth line laid on the skin."""
    line = spline(SMILE, 26)
    return np.column_stack((line[:, 0], _depth(bare_field, *line.T), line[:, 1]))


def _smile_distance(p):
    """Distance along the skin from the mouth line. Positive above it."""
    line = _smile_path()
    along = np.gradient(line, axis=0)
    up = normalize(np.cross(slope(bare_field, line), along))
    return _track(p, line, up * np.sign(up[:, 2:]))


def _mouth(p, d):
    """Tuck the lower lip under the pads and press the smile line in."""
    mask = near(p, (-1, -300, 306), (76, -160, 388))
    if not mask.any():
        return d
    q, d = p[mask], d.copy()
    gap = _smile_distance(q)
    fade = soft(51.5, 36, q[:, 0]) * soft(-170, -190, q[:, 1])
    lip = soft(-18, -3, gap) * soft(3.4, -2.6, gap) * fade
    crease = np.exp(-((gap / 2.6) ** 2)) * soft(57, 48, q[:, 0])
    crease *= soft(-170, -190, q[:, 1])
    philtrum = np.exp(-((q[:, 0] / 2.6) ** 2)) * soft(341, 344, q[:, 2])
    philtrum *= soft(362, 356, q[:, 2]) * soft(-225, -240, q[:, 1])
    # A dimple where the line turns up into the cheek.
    dimple = np.exp(-(np.sum((q - _smile_path()[-1]) ** 2, axis=1) / 40))
    d[mask] += 2.0 * lip + 1.5 * crease + 1.4 * philtrum + 1.8 * dimple
    return d


def _eyes(p, d):
    """Wrap the lids over each ball, then open them."""
    mask = near(p, (-1, -260, 340), (112, -110, 462))
    if not mask.any():
        return d
    q, d = p[mask], d.copy()
    r, s, e = eye_angles(q)
    face = smin(d[mask], r - (EYE_RADIUS + 4.4), 8)
    past = past_lids(q)
    # The dark rim lies over this edge, so it stops short under it.
    gap = past - np.maximum(rim_width(s, e) - 1.6, 0.6)
    # A soft fold follows the upper lid just above its dark margin.
    fold = past - 11.5
    face = face + 0.9 * np.exp(-((fold / 2.0) ** 2)) * soft(1.0, 0.6, s) * soft(
        -0.9, -0.3, s
    ) * soft(0, 0.25, e)
    # Leave the back of the socket solid.
    gap = np.maximum(gap, (EYE_RADIUS - 9) - r)
    gap = np.maximum(gap, 60 * (np.abs(s) - 1.3))
    # Cut only the lids, not the muzzle further down the same line of sight.
    gap = np.maximum(gap, r - (EYE_RADIUS + 13))
    d[mask] = smax(face, -gap, 2.6)
    return d


def head_field(p):
    p = np.asarray(p, float)
    shape = p.shape[:-1]
    p = p.reshape(-1, 3) * [1, 1, 1]
    p[:, 0] = np.abs(p[:, 0])
    d = _ridge(p, _form(p))
    for lock in paired_locks():
        d = lock.join(p, d)
    d = _mouth(p, d)
    return _eyes(p, d).reshape(shape)


def bare_field(p):
    """The skin without the eye openings, for seating parts."""
    p = np.asarray(p, float).copy()
    p[..., 0] = np.abs(p[..., 0])
    return _ridge(p, _form(p))


def slope(field, p, h=0.6):
    return normalize(
        np.stack([field(p + e) - field(p - e) for e in np.eye(3) * h], -1).reshape(
            -1, 3
        )
    ).reshape(np.shape(p))


def land(p, field=bare_field):
    """Nearest points on the skin, and the normals there."""
    p = np.array(p, float)
    for _ in range(12):
        p -= field(p)[:, None] * slope(field, p)
    return p, slope(field, p)


def relax(points, faces, field=head_field, steps=4):
    """Even out a quad mesh from `sample_field` without leaving the surface.

    The mesher leaves a few pinched or flipped quads. This slides them open.
    """
    quads = np.asarray(faces)
    start = np.concatenate([quads.T.ravel()] * 2)
    end = np.concatenate([np.roll(quads, k, 1).T.ravel() for k in (-1, 1)])
    count = np.bincount(start, minlength=len(points))[:, None]
    points = np.array(points, float)
    for _ in range(steps):
        total = np.zeros_like(points)
        np.add.at(total, start, points[end])
        move = total / count - points
        n = slope(field, points)
        points += 0.6 * (move - np.sum(move * n, axis=1, keepdims=True) * n)
        for _ in range(2):
            points -= np.clip(field(points), -1, 1)[:, None] * slope(field, points)
    return points


# Locks. Each is a fat curved mass, sculpted into the skin so its root melts away
# and only its rounded tip stands clear. Rows are a path, half width, half
# thickness and how the tip curls off the coat.

CHEEKS = (
    (
        (
            (74, -178, 393),
            (97, -153, 402),
            (115, -124, 400),
            (125, -100, 387),
            (128, -80, 366),
        ),
        15,
        14,
    ),
    (
        (
            (66, -190, 373),
            (92, -167, 378),
            (108, -142, 370),
            (115, -120, 353),
            (108, -107, 332),
        ),
        17,
        15,
    ),
    (
        (
            (54, -196, 350),
            (77, -182, 354),
            (90, -164, 346),
            (93, -148, 333),
            (83, -138, 316),
        ),
        17,
        14,
    ),
)
# Seen from behind, lowest layer first. All of it streams out of one whorl.
# (x, z), lift at the tip, half width, half thickness, melt at the tip.
CROWN = (
    (((-46, 432), (-52, 404), (-38, 374), (-10, 350), (20, 334)), 14, 24, 12, 7),
    (((44, 424), (63, 396), (71, 370), (68, 345)), 3, 20, 11, 10),
    (((-32, 484), (-64, 456), (-82, 420), (-84, 384), (-74, 348)), 11, 24, 11, 5),
    (((26, 478), (54, 456), (74, 430), (84, 402)), 2, 19, 10, 10),
    (
        ((-20, 488), (-37, 460), (-28, 424), (8, 397), (46, 381), (80, 360)),
        17,
        24,
        12,
        5,
    ),
    (((2, 492), (20, 470), (40, 440), (58, 408)), 12, 18, 10, 6),
    (((10, 494), (40, 486), (72, 464)), 5, 14, 8, 5),
    (((-12, 491), (-24, 474), (-15, 455), (10, 436)), 9, 14, 9, 8),
)
TUFTS = (
    # Two small tufts on top, seen from the front.
    (((34, -98, 480), (18, -112, 491), (-2, -124, 497), (-23, -134, 501)), 15, 8),
    (((0, -92, 480), (18, -108, 489), (36, -121, 492), (53, -131, 488)), 14, 8),
)


class Lock:
    """Distance to one tapered mass along a curve, oval across it."""

    def __init__(self, path, face, width, thick, blend=9, crisp=1.6, rows=22):
        self.line = spline(path, rows)
        t = np.linspace(0, 1, rows)
        self.along = normalize(np.gradient(self.line, axis=0))
        face = spline(face, rows)
        face = face - np.sum(face * self.along, axis=1, keepdims=True) * self.along
        self.face = normalize(face)
        self.across = np.cross(self.along, self.face)
        # Broad to past the middle, then a quick round taper to a blunt tip.
        body = np.sqrt(np.clip(1 - np.clip((t - 0.45) / 0.55, 0, 1) ** 2.3, 0, 1))
        self.wide = np.maximum(width * (0.8 + 0.2 * soft(0, 0.4, t)) * body, 3.4)
        self.thick = np.maximum(thick * body**0.85, 3.0)
        self.cap = np.maximum(thick * body, 1.4)  # Reach past the end, kept short.
        self.blend, self.crisp = blend, crisp
        reach = max(width, thick) + blend + 6
        self.low, self.high = self.line.min(0) - reach, self.line.max(0) + reach

    def __call__(self, p):
        """Distance, and how far along the lock each point lies."""
        best = np.full(len(p), np.inf)
        at = np.zeros(len(p))
        for i, (a, b) in enumerate(zip(self.line, self.line[1:])):
            d = b - a
            t = np.clip((p - a) @ d / (d @ d), 0, 1)
            v = p - a - t[:, None] * d
            far = np.einsum("ij,ij->i", v, v)
            closer = far < best
            best = np.where(closer, far, best)
            at = np.where(closer, i + t, at)
        i = np.minimum(at.astype(int), len(self.line) - 2)
        f = (at - i)[:, None]

        def here(rows):
            return rows[i] * (1 - f) + rows[i + 1] * f

        v = p - here(self.line)
        size = here(np.column_stack((self.wide, self.thick, self.cap)))
        q = np.stack(
            [
                np.einsum("ij,ij->i", v, here(k))
                for k in (self.across, self.face, self.along)
            ],
            -1,
        )
        k0 = np.linalg.norm(q / size, axis=1)
        k1 = np.linalg.norm(q / size**2, axis=1)
        d = np.where(k0 < 1e-3, -size[:, 1], k0 * (k0 - 1) / np.maximum(k1, 1e-6))
        t = at / (len(self.line) - 1)
        # Two shallow grooves part the outer face into strands.
        groove = np.cos(q[:, 0] / size[:, 0] * 4.6 + 1.2 * t)
        d = d + 0.7 * groove * soft(0.15, 0.5, t) * soft(
            -0.2, 0.4, q[:, 1] / size[:, 1]
        )
        return 0.92 * d, t

    def join(self, p, d):
        """Melt the root into `d` and leave the tip crisp."""
        mask = near(p, self.low, self.high)
        if not mask.any():
            return d
        gap, t = self(p[mask])
        d = d.copy()
        k = self.blend + (self.crisp - self.blend) * soft(0.05, 0.42, t)
        d[mask] = smin(d[mask], gap, k)
        return d


@lru_cache(1)
def paired_locks():
    """Cheek locks on her left, lowest first so upper ones overlap."""
    made = []
    for path, width, thick in reversed(CHEEKS):
        # Turned partly forward, so they read broad from the front and the side.
        path = np.array(path, float)
        face = normalize(slope(bare_field, path) + [0.25, -0.45, 0.1])
        made.append(Lock(path, face, width, thick))
    return made


@lru_cache(1)
def crown_locks():
    """The swept crown. These are the only forms that differ side to side."""
    made = []
    t = np.linspace(0, 1, 20)[:, None]
    for path, lift, width, thick, melt in CROWN:
        path = np.array(path, float)
        guide = spline(path, 20)
        seat = np.column_stack(
            (guide[:, 0], _depth(bare_field, *guide.T, 60.0, 1), guide[:, 1])
        )
        n = slope(bare_field, seat)
        rise = lift * t**1.4 - 0.55 * thick
        made.append(Lock(seat + n * rise, n, width, thick, 8, melt))
    for path, width, thick in TUFTS:
        face = np.tile([0.0, -0.4, 0.92], (len(path), 1))
        made.append(Lock(path, face, width, thick, 12, 4.0))
    return made


def crown(p, d):
    """Join the crown locks to a skin distance. Not mirrored."""
    p = np.asarray(p, float)
    shape = np.shape(d)
    p, d = p.reshape(-1, 3), np.array(d, float).reshape(-1)
    for lock in crown_locks():
        d = lock.join(p, d)
    return d.reshape(shape)


def lock_flow(p):
    """Direction along the nearest lock, and how much it should rule the fur."""
    p = np.asarray(p, float)
    fold = np.where(p[:, :1] < 0, -1.0, 1.0) * [1, 0, 0] + [0, 1, 1]
    flow, best = np.zeros_like(p), np.full(len(p), 1e3)
    for locks, flip in ((paired_locks(), fold), (crown_locks(), 1.0)):
        for lock in locks:
            q = p * flip
            mask = near(q, lock.low, lock.high)
            if not mask.any():
                continue
            gap, t = lock(q[mask])
            gap = gap + 6 * soft(0.25, 0, t)
            closer = gap < best[mask]
            where = np.flatnonzero(mask)[closer]
            row = np.round(t[closer] * (len(lock.line) - 1)).astype(int)
            flow[where] = lock.along[row] * (flip[where] if np.ndim(flip) else 1.0)
            best[where] = gap[closer]
    return flow, soft(5, 0.5, best)


# Fur guides


def region(p):
    """10 skull, 11 face mask, 12 muzzle and chin, 13 cheek, 14 locks."""
    p = np.asarray(p, float)
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    label = np.full(x.shape, 10)
    label[(y < -120) & (z < 372) & (x > 40)] = 13
    label[(y < -150) & (z > 345) & (z < 462) & (x < 92)] = 11
    muzzle = ((x / 56) ** 2 + ((z - 340) / 30) ** 2 < 1) & (y < -195)
    label[muzzle] = 12
    flat = p.reshape(-1, 3)
    label[(lock_flow(flat)[1] > 0.5).reshape(x.shape)] = 14
    return label


def comb(p, n):
    """Fur flow: back from the nose, up the brow, out and back on the cheeks."""
    p, n = np.asarray(p, float), np.asarray(n, float)
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    side = np.sign(p[:, 0])
    front = soft(-120, -205, y)
    brow = soft(392, 440, z)
    low = soft(372, 335, z)
    chin = soft(338, 318, z) * soft(-190, -215, y)
    # Straight up the bridge between the eyes.
    bridge = soft(36, 14, x) * soft(364, 376, z) * front
    out = (0.2 * np.clip(x / 10, 0, 1) + 1.05 * soft(0, 60, x)) * (1 - 0.55 * brow)
    flow = np.column_stack(
        (
            side * (front * out + (1 - front) * 0.12 * soft(0, 30, x)),
            0.45 + 0.65 * np.clip(x / 90, 0, 1) * front + 0.3 * brow,
            front * (1.25 * brow - 0.25 * (1 - brow) - 0.5 * low)
            + (1 - front) * -(0.35 + 0.8 * soft(470, 400, z)),
        )
    )
    flow[:, 2] -= 0.8 * chin
    flow[:, 0] *= 1 - 0.5 * chin
    # Part around the eye.
    q = np.column_stack((x - EYE_CENTER[0] - 12, z - EYE_CENTER[2]))
    push = np.exp(-(((np.hypot(q[:, 0] / 36, q[:, 1] / 25) - 1) / 0.4) ** 2)) * front
    flow[:, 0] += 0.4 * push * side * np.tanh(q[:, 0] / 10)
    flow[:, 2] += 0.4 * push * np.tanh(q[:, 1] / 8)
    flow[:, 0] *= 1 - 0.6 * bridge
    flow[:, 2] += (1.3 - flow[:, 2]) * bridge
    # The collar falls down the neck.
    neck = soft(332, 306, z)
    flow = flow * (1 - neck[:, None]) + neck[:, None] * np.array([0, 0.1, -1.0])
    # Locks carry their own flow.
    along, rule = lock_flow(p)
    flow = normalize(flow) * (1 - rule[:, None]) + along * rule[:, None]
    flow -= np.sum(flow * n, axis=1, keepdims=True) * n
    return normalize(flow)


# Meshes


def group_of(group):
    return bpy.data.collections[group] if isinstance(group, str) else group


def mesh(name, points, faces, mat, group, shade=None, uv=None, center=None, pivot=None):
    """Like Ottie's helper, with an optional origin at `pivot` in units."""
    points = np.asarray(points, float)
    faces = outward(points, faces, points.mean(axis=0) if center is None else center)
    pivot = np.zeros(3) if pivot is None else np.asarray(pivot, float)
    data = bpy.data.meshes.new(name)
    data.from_pydata(((points - pivot) / UNIT).tolist(), [], faces)
    for m in mat if isinstance(mat, (list, tuple)) else [mat]:
        data.materials.append(m)
    data.shade_smooth()
    if shade is not None:
        layer = data.color_attributes.new("Shade", "FLOAT_COLOR", "POINT")
        rgba = np.column_stack((shade, np.ones(len(shade)))).astype(np.float32)
        layer.data.foreach_set("color", rgba.ravel())
    if uv is None:
        uv = points[:, [0, 2]] / 600 + 0.5
    loops = np.empty(len(data.loops), np.int32)
    data.loops.foreach_get("vertex_index", loops)
    data.uv_layers.new(name="UVMap").uv.foreach_set(
        "vector", np.asarray(uv, np.float32)[loops].ravel()
    )
    data.validate()
    obj = bpy.data.objects.new(name, data)
    obj.location = pivot / UNIT
    group.objects.link(obj)
    return obj


def grid_uv(rows, columns):
    """Around in U and along in V, as the fur tools expect on locks."""
    u = np.abs(np.linspace(-1, 1, columns, endpoint=False))
    v = np.linspace(0, 1, rows)
    return np.column_stack((np.tile(u, rows), np.repeat(v, columns)))


# Ears


def ear_space(uv, w=0.0):
    """(across, height) in the plane of the opening to units."""
    uv = np.asarray(uv, float)
    curl = 5.0 * ((uv[..., 0] + 4) / 70) ** 2
    return (
        EAR_ORIGIN
        + uv[..., :1] * EAR_ACROSS
        + (uv[..., 1:] - EAR_ORIGIN[2]) * EAR_UP
        + (np.asarray(w) + curl)[..., None] * EAR_NORMAL
    )


def ears(group, mats):
    n = 140
    edge = spline(EAR_EDGE, n, loop=True)
    step = normalize(np.roll(edge, -1, 0) - np.roll(edge, 1, 0))
    line = edge - RIM * np.column_stack((-step[:, 1], step[:, 0])) * np.sign(
        np.cross(edge[1] - edge[0], edge[n // 2] - edge[0])
    )
    if np.ptp(line[:, 0]) > np.ptp(edge[:, 0]):
        line = 2 * edge - line
    focus = np.array([-6.0, 446.0])
    made = []
    # The bowl leans in toward the crown so the rim still leads from the side.
    hollow = normalize(np.array([[-0.86, 0.44, 0.10]]))[0]
    # Shell: the cup in front, then the furred back, joined under the rim.
    cup, back = np.linspace(0.02, 1, 26), np.linspace(1, 0.02, 30)
    rings = [
        ear_space(focus + (line - focus) * k) + hollow * 20 * (1 - k**4) ** 0.8
        for k in cup
    ]
    rings += [
        ear_space(focus + (line - focus) * k)
        + hollow * (20 * (1 - k**4) ** 0.8 + 13 * (1 - k**5) ** 0.6 + 0.4)
        for k in back
    ]
    shell = np.concatenate(rings)
    rows = len(rings)
    tone = np.repeat(np.r_[np.ones(len(cup)), np.zeros(len(back))], n)
    shade = mix(linear("2a2a44"), linear("15162a"), tone)
    height = (shell[:, 2] - 384) / 151
    uv = np.column_stack(
        (
            0.25 + 0.5 * tone + 0.2 * np.tile(np.cos(np.arange(n) * 2 * pi / n), rows),
            height,
        )
    )
    # The rim is an open sweep whose ends sit inside the skull.
    keep = np.r_[np.arange(int(n * 0.86), n), np.arange(0, int(n * 0.79))]
    track = ear_space(line[keep])
    along = normalize(np.gradient(track, axis=0))
    out = normalize(np.cross(along, EAR_NORMAL))
    up = np.cross(out, along)
    m = 28
    a = np.arange(m) * 2 * pi / m
    c, s = [np.sign(f) * np.abs(f) ** 0.88 for f in (np.cos(a), np.sin(a))]
    rim = (
        track[:, None]
        + RIM * c[None, :, None] * out[:, None]
        + 5.2 * s[None, :, None] * up[:, None]
    ).reshape(-1, 3)
    for sign, side in SIDES:
        flip = np.array([sign, 1, 1])
        made.append(
            mesh(
                f"Ear.{side}",
                shell * flip,
                closed(rows, n),
                [mats["fur"], mats["cup"]],
                group,
                shade,
                uv,
                pivot=EAR_PIVOT * flip,
            )
        )
        poly = made[-1].data.polygons
        slot = np.zeros(len(poly), np.int32)
        first = np.array([q.vertices[0] for q in poly]) // n
        slot[first < len(cup) - 1] = 1
        poly.foreach_set("material_index", slot)
        made.append(
            mesh(
                f"Ear rim.{side}",
                rim * flip,
                closed(len(track), m),
                mats["rim"],
                group,
                uv=grid_uv(len(track), m),
                pivot=EAR_PIVOT * flip,
            )
        )
    return made


def brows(group, mat):
    path = spline(BROW, 16)
    base = np.column_stack((path[:, 0], _depth(bare_field, *path.T), path[:, 1]))
    seat, n = land(base)
    rows, m = 48, 24
    # Rows crowd toward the inner end so it closes round.
    t = np.linspace(0, 1, rows) ** 1.5
    seat, n = spline(seat, 200), spline(n, 200)
    at = np.linspace(0, 1, 200)
    line, normal = [
        np.column_stack([np.interp(t, at, q) for q in v.T]) for v in (seat, n)
    ]
    normal = normalize(normal)
    along = normalize(np.gradient(line, axis=0))
    across = np.cross(along, normal)
    size = (0.7 + 0.3 * soft(0, 0.45, t)) * np.clip(1 - t**4, 0, 1) ** 0.8
    round_end = np.clip(1 - np.clip(1 - t / 0.07, 0, 1) ** 2, 0, 1) ** 0.5
    size = np.maximum(size * round_end, 0.03)
    a = np.arange(m) * 2 * pi / m
    points = (
        line[:, None]
        + across[:, None] * (4.9 * size[:, None] * np.cos(a)[None])[..., None]
        + normal[:, None] * (2.6 * size[:, None] * np.sin(a)[None] + 0.4)[..., None]
    ).reshape(-1, 3)
    return [
        mesh(
            f"Brow.{side}",
            points * [s, 1, 1],
            closed(rows, m),
            mat,
            group,
            uv=grid_uv(rows, m),
        )
        for s, side in SIDES
    ]


# Eyes


def iris_paint():
    """Amber fibers, a dark limbal ring and a large warm-black pupil."""
    n = 1024
    x, y = np.meshgrid(*[np.linspace(-1.06, 1.06, n, dtype=np.float32)] * 2)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    rng = np.random.default_rng(17)
    fiber = np.zeros_like(r)
    for f in rng.integers(20, 170, 36):
        drift = rng.uniform(-3, 3) * r + 0.5 * np.sin(5 * r + rng.uniform(0, 6))
        fiber += np.cos(f * a + drift + rng.uniform(0, 6)) / np.sqrt(f)
    fiber /= fiber.std()
    ragged = 0.014 * np.sin(9 * a) + 0.010 * np.sin(23 * a + 1) + 0.006 * fiber
    hue = mix(rgb("6e3603"), rgb("bd7c06"), soft(1.0, 0.66, r + 0.4 * ragged))
    hue = mix(hue, rgb("dc9c14"), 0.5 * soft(0.10, 0.0, abs(r - 0.78 + ragged)))
    hue = hue * (1 + 0.06 * fiber * soft(0.5, 0.66, r))[..., None]
    # Light pools at the bottom of the iris, opposite the brow.
    hue = hue * (0.98 - 0.34 * np.clip(y, -1, 1))[..., None]
    hue = mix(hue, rgb("1c0d06"), soft(0.88, 1.0, r + 0.4 * ragged))
    pupil = np.hypot(x, y / 1.05)
    dark = mix(
        rgb("060405"), rgb("2c1406"), soft(0.1, -0.62, y) * soft(0.2, 0.6, pupil)
    )
    hue = mix(dark, hue, soft(0.645, 0.675, pupil + 0.2 * ragged))
    return packed_image("Luna iris", np.clip(hue, 0, 1))


def gaze_axis():
    yaw, pitch = np.radians(GAZE)
    return np.array(
        [np.sin(yaw) * np.cos(pitch), -np.cos(yaw) * np.cos(pitch), np.sin(pitch)]
    )


def dome(theta):
    """Radius of the cornea at an angle from the line of sight."""
    limbus = np.arcsin(IRIS_RADIUS / EYE_RADIUS)
    rise = np.clip(1 - (theta / (limbus * 1.18)) ** 2, 0, 1) ** 1.6
    return EYE_RADIUS * 1.008 + 2.4 * rise


def eyes(group, mats):
    made = []
    n, m = 96, 56
    a = np.arange(n) * 2 * pi / n
    axis = gaze_axis()
    right = normalize(np.cross([0, 0, 1.0], -axis)[None])[0]
    top = np.cross(right, axis)
    top *= np.sign(top[2])
    around = np.cos(a)[:, None] * right + np.sin(a)[:, None] * top
    limbus = np.arcsin(IRIS_RADIUS / EYE_RADIUS)
    depth = EYE_RADIUS * np.cos(limbus)

    def disk(k, drop):
        return EYE_CENTER + axis * (depth - drop) + around * IRIS_RADIUS * k

    def tuck(theta):
        """Narrow the hidden back so the two eyes never meet."""
        return 1 - 0.14 * soft(1.75, 2.5, theta)

    white = []
    for theta in limbus + (pi - 0.01 - limbus) * np.linspace(0, 1, m) ** 1.25:
        ray = np.cos(theta) * axis + np.sin(theta) * around
        white.append(EYE_CENTER + ray * EYE_RADIUS * tuck(theta))
    white = np.concatenate(white)
    ball = white - EYE_CENTER
    off = np.arccos(np.clip(normalize(ball) @ axis, -1, 1)) * EYE_RADIUS
    start = limbus * EYE_RADIUS
    shade = mix(linear("54382c"), linear("eee0d0"), soft(start - 0.3, start + 2.6, off))
    _, s, _ = eye_angles(white)
    shade = mix(shade, linear("d9a18f"), 0.22 * soft(0.72, 1.1, np.abs(s)))
    cups = np.concatenate(
        [disk(k, drop) for k, drop in ((0.05, 8), (0.55, 8), (0.97, 4.5))]
    )
    white = np.concatenate([cups, white])
    shade = np.concatenate([np.tile(linear("54382c"), (3 * n, 1)), shade])

    rings = [
        (k, 0.5 + 2.8 * (1 - min(k, 1) ** 2)) for k in np.linspace(0.004, 1.03, 34)
    ]
    rings += [(1.0, 5.6), (0.5, 5.6), (0.02, 5.6)]
    iris = np.concatenate([disk(k, drop) for k, drop in rings])
    flat = iris - EYE_CENTER
    iris_uv = np.column_stack((flat @ right, flat @ top)) / IRIS_RADIUS / 2.12 + 0.5

    # One clear shell: thin over the white, bulging over the iris.
    shell = []
    for theta in np.linspace(0.003, pi - 0.003, 90):
        ray = np.cos(theta) * axis + np.sin(theta) * around
        shell.append(EYE_CENTER + ray * dome(theta)[..., None] * tuck(theta))
    shell = np.concatenate(shell)

    # Columns gather near the corners, where the opening turns fastest.
    cols = np.sin(np.linspace(-1, 1, 81) * pi / 2)
    cols = np.r_[-1.06, -1.03, cols, 1.03, 1.06]
    # Height over the ball and distance from the edge, in units. At rest the
    # rim and the skin hide all of this. It slides out when she blinks.
    away = np.linspace(54, 5, 16)
    profile = (
        *((1.1, far) for far in away),
        (0.8, 1.4),
        (1.0, 0.7),
        (1.7, 0.5),
        (2.4, 1.0),
        (2.8, 2.5),
        *((2.8 - 0.4 * soft(14, 24, far), far) for far in away[::-1]),
    )
    lids = {}
    for name, upper in (("Upper lid", True), ("Lower lid", False)):
        edge = lid_edge(cols, upper)
        way = 1 if upper else -1
        points = []
        for k, far in profile:
            e = np.clip(edge + way * far / EYE_RADIUS, -LID_END, LID_END)
            q = eye_points(cols, e, np.full(len(cols), EYE_RADIUS))
            points.append(over_cornea(q, k, axis))
        # Dark near the margin, where the inside of the rim shows.
        reach = np.repeat([soft(2, 5, far) for _, far in profile], len(cols))
        lids[name] = (
            np.concatenate(points),
            mix(linear("0b0a11"), linear("2e2e4a"), reach),
        )
    rim, rim_faces = lid_rim(axis)
    s = np.linspace(-0.94, 0.95, 60)
    wet = eye_points(
        s, lid_edge(s, False) + 0.35 / EYE_RADIUS, np.full(60, EYE_RADIUS + 0.75)
    )

    made += catchlight(group, mats["spark"], axis)
    for sign, side in SIDES:
        flip = np.array([sign, 1, 1])
        center = EYE_CENTER * flip
        uv = (
            iris_uv if sign > 0 else np.column_stack((1 - iris_uv[:, 0], iris_uv[:, 1]))
        )
        made.append(
            mesh(
                f"Sclera.{side}",
                white * flip,
                closed(m + 3, n),
                mats["white"],
                group,
                shade,
                pivot=center,
            )
        )
        made.append(
            mesh(
                f"Iris.{side}",
                iris * flip,
                closed(37, n),
                mats["iris"],
                group,
                uv=uv,
                center=center,
                pivot=center,
            )
        )
        made.append(
            mesh(
                f"Cornea.{side}",
                shell * flip,
                closed(90, n),
                mats["clear"],
                group,
                pivot=center,
            )
        )
        for name, (points, tone) in lids.items():
            obj = mesh(
                f"{name}.{side}",
                points * flip,
                lid_faces(len(profile), len(cols)),
                mats["lid"],
                group,
                tone,
                center=center,
                pivot=center,
            )
            made.append(obj)
        made.append(
            mesh(
                f"Lid rim.{side}",
                rim * flip,
                rim_faces,
                mats["ink"],
                group,
                center=center,
                pivot=center,
            )
        )
        points, faces = sweep(wet, 0.42 * np.sqrt(np.clip(1 - np.abs(s) ** 6, 0.02, 1)))
        made.append(
            mesh(
                f"Tear line.{side}",
                points * flip,
                faces,
                mats["tear"],
                group,
                pivot=center,
            )
        )
    return made


def over_cornea(points, k, axis):
    """Points `k` above the ball, lifted where the cornea bulges higher."""
    ray = normalize(points - EYE_CENTER)
    clear = dome(np.arccos(np.clip(ray @ axis, -1, 1))) + 0.35 + 0.15 * k
    return EYE_CENTER + ray * np.maximum(EYE_RADIUS + k, clear)[:, None]


def lid_faces(rows, columns):
    """A folded sheet closed at both ends with narrow strips, not flat caps."""
    faces = fold(rows, columns)[:-2]
    for start, step in ((0, 1), (columns - 1, -1)):
        for i in range(rows // 2):
            strip = (i, i + 1, rows - 2 - i, rows - 1 - i)
            strip = list(dict.fromkeys(strip))[::step]
            if len(strip) > 2:
                faces.append(tuple(j * columns + start for j in strip))
    return faces


def lid_rim(axis):
    """The dark rim: one unbroken soft roll around the whole opening."""
    n = 200
    loop, out = _outline()
    middle = normalize(loop.mean(0)[None])
    if np.sum(out[:-1] * (loop[:-1] - middle)) < 0:
        out = -out
    # Even steps around the loop, then a little smoothing to round the corners.
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))]
    at = np.linspace(0, far[-1], n, endpoint=False)
    loop, out = [
        np.column_stack([np.interp(at, far, q) for q in v.T]) for v in (loop, out)
    ]
    for _ in range(10):
        loop, out = [
            normalize(np.roll(v, 1, 0) + 2 * v + np.roll(v, -1, 0)) for v in (loop, out)
        ]
    _, s, e = eye_angles(EYE_CENTER + EYE_RADIUS * loop)
    width = rim_width(s, e)
    for _ in range(12):
        width = (np.roll(width, 1) + 2 * width + np.roll(width, -1)) / 4
    # Height over the ball, then distance out as a share of the width and in units.
    section = (
        (0.5, 0.3, 0),
        (0.5, 0, 0.1),
        (1.0, 0, -0.25),
        (2.0, 0, -0.35),
        (3.2, 0, -0.1),
        (4.4, 0.12, 0),
        (5.3, 0.32, 0),
        (5.6, 0.55, 0),
        (5.2, 0.8, 0),
        (4.3, 1, 0),
        (3.0, 1, 0.3),
        (1.4, 0.8, 0),
    )
    rings = []
    for k, share, off in section:
        a = (share * width + off) / EYE_RADIUS
        ray = normalize(loop * np.cos(a)[:, None] + out * np.sin(a)[:, None])
        rings.append(over_cornea(EYE_CENTER + ray, k, axis))
    m = len(section)
    points = np.stack(rings, axis=1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
    a, b = (i + 1) % n, (j + 1) % m
    quads = np.stack((i * m + j, a * m + j, a * m + b, i * m + b), -1)
    return points, [tuple(q) for q in quads.reshape(-1, 4).tolist()]


def catchlight(group, mat, axis):
    """A soft round glint lying in the wet surface, above and outside the pupil."""
    n, rings = 40, 9
    aim = normalize(axis[None] + [[0.17, 0, 0.25]])[0]
    right = normalize(np.cross([0, 0, 1.0], aim)[None])[0]
    up = np.cross(aim, right)
    a = np.arange(n) * 2 * pi / n
    around = np.cos(a)[:, None] * right + np.sin(a)[:, None] * up
    points, glow = [], []
    for lift in (0.10, 0.05):
        ks = np.linspace(0.02, 1, rings)
        for k in ks if lift > 0.07 else ks[::-1]:
            ray = normalize(aim + around * 3.2 * k / EYE_RADIUS)
            far = dome(np.arccos(np.clip(ray @ axis, -1, 1))) + lift
            points.append(EYE_CENTER + ray * far[:, None])
            glow.append(np.full(n, soft(1.0, 0.62, k)))
    points, glow = np.concatenate(points), np.concatenate(glow)
    rgba = np.column_stack((np.ones((len(glow), 3)), glow)).astype(np.float32)
    made = []
    for sign, side in SIDES:
        flip = np.array([sign, 1, 1])
        obj = mesh(
            f"Catchlight.{side}",
            points * flip,
            closed(2 * rings, n),
            mat,
            group,
            rgba[:, :3],
            pivot=EYE_CENTER * flip,
        )
        obj.data.color_attributes["Shade"].data.foreach_set("color", rgba.ravel())
        made.append(obj)
    return made


def sweep(path, radius, n=12):
    """Points and faces of a tapered round tube."""
    path = np.asarray(path, float)
    radius = np.broadcast_to(radius, len(path))
    along = normalize(np.gradient(path, axis=0))
    side = normalize(np.cross(along, [0.03, 1.0, 0.05]))
    up = np.cross(side, along)
    a = np.arange(n) * 2 * pi / n
    ring = (
        np.cos(a)[None, :, None] * side[:, None]
        + np.sin(a)[None, :, None] * up[:, None]
    )
    return (path[:, None] + ring * radius[:, None, None]).reshape(-1, 3), closed(
        len(path), n
    )


def close_lids(points, amount, upper=True):
    """Slide lid points toward a blink. `amount` 1 meets the other lid.

    Takes points on her left side. The margin travels all the way and the top of
    the lid stays in the socket, so the lid stretches over the ball. It also
    swells a little to clear the bulge of the cornea. Hide the catchlight once
    the lid passes it.
    """
    r, s, e = eye_angles(points)
    top, low = lid_edge(s), lid_edge(s, False)
    meet = low + 0.12 * (top - low)
    edge = top if upper else low
    follow = np.clip((LID_END - np.abs(e)) / (LID_END - np.abs(edge)), 0, 1)
    travel = np.where(np.abs(s) < 1, meet - edge, 0) * follow
    middle = np.clip(1 - s**2, 0, 1) * follow * (r > EYE_RADIUS + 1.5)
    return eye_points(s, e + amount * travel, r + 1.6 * amount * middle)


# Nose, mouth and whiskers


NOSTRIL = ((9.4, 357.6), (11.6, 359.8), (14.2, 361.0), (17.0, 360.8))


def _leather(p):
    """A small soft heart: two rounded wings that meet in a blunt lower tip."""
    p = np.stack((np.abs(p[..., 0]), p[..., 1], p[..., 2]), -1)
    d = ellipsoid(p, (0, -253.5, 368.5), (18, 14.5, 7.8))
    d = smin(d, ellipsoid(p, (14, -253, 367), (9, 12.5, 8.3)), 5)
    d = smin(d, ellipsoid(p, (0, -254, 360), (8.6, 12.5, 9)), 7)
    # A shallow dip between the wings and a crease running into the lip.
    d = d + 0.8 * np.exp(-((p[..., 0] / 7) ** 2)) * soft(369, 375, p[..., 2])
    crease = np.exp(-((p[..., 0] / 1.7) ** 2)) * soft(362, 355, p[..., 2])
    return d + 0.8 * crease


@lru_cache(1)
def _slot():
    """Centers, radii and depth of a nostril, deep inside and fading outward."""
    path, t = spline(NOSTRIL, 9), np.linspace(0, 1, 9)
    line = np.column_stack((path[:, 0], _depth(_leather, *path.T), path[:, 1]))
    return line, 1.15 - 0.5 * np.abs(2 * t - 0.8) ** 2, np.full(9, 2.0)


def _slot_distance(p):
    q = np.asarray(p, float).copy()
    q[..., 0] = np.abs(q[..., 0])
    line, size, deep = _slot()
    inner = line + np.outer(deep, [0, 1, 0])
    gap = np.full(q.shape[:-1], 1e3)
    for i in range(len(line) - 1):
        for path in (line, inner):
            gap = np.minimum(
                gap, capsule(q, path[i], path[i + 1], size[i], size[i + 1])
            )
    return gap


def nose_field(p):
    p = np.asarray(p, float)
    return smax(_leather(p), -_slot_distance(p), 1.5)


def nose(group, mat):
    points, faces = extract(nose_field, (-27, -273, 346), (27, -232, 382), 0.65)
    z = points[:, 2]
    hole = soft(0.7, -0.1, _slot_distance(points))
    shade = mix(linear("26233a"), linear("3a3653"), soft(353, 372, z))
    shade = mix(shade, linear("07060c"), hole)
    obj = mesh(
        "Nose",
        points,
        faces,
        mat,
        group,
        shade,
        uv=points[:, [0, 2]] / 60 + [0.5, -5.5],
    )
    # Alpha marks open leather. The nostrils stay matte and dark inside.
    rgba = np.column_stack((shade, 1 - hole)).astype(np.float32)
    obj.data.color_attributes["Shade"].data.foreach_set("color", rgba.ravel())
    tree = mat.node_tree
    source = next(q for q in tree.nodes if q.type == "ATTRIBUTE")
    for key, amount in (("Specular IOR Level", 0.22),):
        scale = tree.nodes.new("ShaderNodeMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = amount
        tree.links.new(source.outputs["Alpha"], scale.inputs[0])
        tree.links.new(scale.outputs[0], tree.nodes["Principled BSDF"].inputs[key])
    return obj


def smile(group, mat):
    """Thin dark lines resting in the mouth crease and philtrum."""
    line = spline(SMILE, 40)
    line = np.concatenate([line[::-1] * [-1, 1], line[1:]])
    y = _depth(lambda p: _mouth(p, bare_field(p)), line[:, 0], line[:, 1])
    t = np.abs(np.linspace(-1, 1, len(line)))
    size = 0.95 * np.sqrt(np.clip(1 - t**4, 0.01, 1))
    a = sweep(np.column_stack((line[:, 0], y - 0.25, line[:, 1])), size)
    z = np.linspace(342.5, 355, 12)
    y = _depth(lambda p: _mouth(p, bare_field(p)), np.zeros(12), z)
    y = np.minimum(y, np.polyval(np.polyfit(z, y, 2), z))
    b = sweep(np.column_stack((np.zeros(12), y - 1.0, z)), np.full(12, 0.9))
    points = np.concatenate([a[0], b[0]])
    faces = a[1] + [tuple(i + len(a[0]) for i in f) for f in b[1]]
    return mesh("Smile", points, faces, mat, group)


WHISKERS = (
    # x, z, length, lift
    (28, 363, 62, 0.34),
    (35, 361, 70, 0.18),
    (26, 357.5, 74, 0.11),
    (33, 355.5, 78, 0.03),
    (40, 357, 60, -0.02),
    (29, 351, 70, -0.07),
    (37, 350.5, 60, -0.15),
)


def whiskers(host, group, mat, dot):
    rng = np.random.default_rng(23)
    strands, radii, made = [], [], []
    for i, (x, z, length, lift) in enumerate(WHISKERS):
        x, z = x + rng.normal(0, 0.4), z + rng.normal(0, 0.3)
        root = np.array([x, float(_depth(bare_field, x, z)) + 0.9, z])
        t = np.linspace(0, 1, 11)[:, None]
        out = normalize(np.array([[1, -0.5, lift + rng.normal(0, 0.015)]]))
        bend = np.array([[0.0, 0.42, -0.32 + rng.normal(0, 0.02)]])
        line = root + length * rng.uniform(0.82, 0.96) * (out * t + bend * t**2)
        stem = root + np.array([[0, 0.5, 0], [0, -0.9, 0], [0, -1.2, 0]])
        points, faces = sweep(stem, [0.7, 0.62, 0.2], 10)
        for s, side in SIDES:
            flip = np.array([s, 1, 1])
            strands.append(line * flip)
            radii.append(0.16 * (1 - 0.9 * t[:, 0] ** 1.2))
            made.append(
                mesh(f"Follicle {i + 1}.{side}", points * flip, faces, dot, group)
            )
    strands = np.array(strands)
    attach(
        host,
        group,
        mat,
        strands,
        np.array(radii),
        np.tile(linear("54587c"), (len(strands), 1)),
        np.full((len(strands), 2), 0.5),
        np.tile([0.0, -1.0, 0.0], (len(strands), 1)),
    )
    hair = bpy.data.objects["Fur | Nose"]
    hair.name = hair.data.name = "Whiskers"
    return [*made, hair]


# Assembly


def cornea():
    """Ottie's cornea with a calmer mirror, so her pupils stay deep."""
    mat = clear_material()
    mat.name = "Clear | Luna cornea"
    calm = next(q for q in mat.node_tree.nodes if q.type == "MIX_SHADER")
    calm.inputs[0].default_value = 0.93
    return mat


def materials():
    mats = {
        "fur": surface("Velvet | ears", Roughness=0.85, Specular_IOR_Level=0.2),
        "cup": surface("Midnight | inner ear", Roughness=0.8),
        "rim": surface(
            "Periwinkle | ear rim", "7d80d8", Roughness=0.62, Subsurface_Weight=0.12
        ),
        "brow": surface("Ink | brows", "15152a", Roughness=0.7),
        "ink": surface("Ink | lid rim", "0b0a11", Roughness=0.7),
        "lid": surface("Velvet | lids", Roughness=0.8, Subsurface_Weight=0.04),
        "white": surface(
            "Porcelain | Luna sclera", Roughness=0.34, Subsurface_Weight=0.16, IOR=1.4
        ),
        "iris": surface("Amber | Luna iris", "c98210", Roughness=0.5),
        "clear": cornea(),
        "tear": surface(
            "Tear line | Luna", "f1ddd2", Roughness=0.04, Transmission_Weight=0.85
        ),
        "nose": surface(
            "Leather | Luna nose",
            Roughness=0.78,
            Subsurface_Weight=0.08,
        ),
        "mouth": surface("Ink | mouth line", "0f0d18", Roughness=0.6),
        "dot": surface("Ink | follicles", "2a2840", Roughness=0.7),
        "whisker": surface("Slate | whiskers", "5c6085", Roughness=0.5),
    }
    for key, scale in (
        ("rim", 0.005),
        ("white", 0.006),
        ("nose", 0.004),
        ("lid", 0.003),
    ):
        mats[key].node_tree.nodes["Principled BSDF"].inputs[
            "Subsurface Scale"
        ].default_value = scale
    pebbled(mats["nose"], 420, 0.2, 0.0009)
    for key in ("brow", "mouth", "ink"):
        mats[key].node_tree.nodes["Principled BSDF"].inputs[
            "Specular IOR Level"
        ].default_value = 0.2
    tree = mats["iris"].node_tree
    tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.08
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = iris_paint()
    tree.links.new(tex.outputs[0], tree.nodes["Principled BSDF"].inputs["Base Color"])
    spark = bpy.data.materials.new("Luna catchlight")
    tree = spark.node_tree
    glow = tree.nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (1, 0.95, 0.88, 1)
    glow.inputs["Strength"].default_value = 3.0
    edge = tree.nodes.new("ShaderNodeAttribute")
    edge.attribute_name = "Shade"
    blend = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(edge.outputs["Alpha"], blend.inputs[0])
    tree.links.new(
        tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0], blend.inputs[1]
    )
    tree.links.new(glow.outputs[0], blend.inputs[2])
    tree.links.new(blend.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    mats["spark"] = spark
    return mats


def parts(group_face, group_eyes):
    """Build every separate piece of the head. Returns the new objects."""
    face, eye = group_of(group_face), group_of(group_eyes)
    mats = materials()
    made = ears(face, mats) + brows(face, mats["brow"])
    made += eyes(eye, mats)
    snout = nose(face, mats["nose"])
    made += [snout, smile(face, mats["mouth"])]
    made += whiskers(snout, face, mats["whisker"], mats["dot"])
    return made


def tone(p):
    """Suggested linear skin color: blue-black with a paler muzzle."""
    p = np.asarray(p, float)
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    pale = soft(1.35, 0.75, np.hypot(x / 52, (z - 338) / 30)) * soft(-185, -215, y)
    pale *= soft(376, 362, z + 0.1 * x)
    color = mix(linear("2a2a44"), linear("46425f"), pale)
    _, s, e = eye_angles(np.stack((x, y, z), -1))
    r = np.linalg.norm(np.stack((x, y, z), -1) - EYE_CENTER, axis=-1)
    lid = soft(56, 46, r) * soft(1.3, 1.0, np.abs(s)) * soft(-0.1, 0.3, e)
    return mix(color, linear("2e2e4a"), 0.8 * lid)
