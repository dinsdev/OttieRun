"""Cut the painted signs, vines, Luna and the honey bar out of their flat key color.

uv run --no-project --python 3.12 --with-requirements Art/Tools/ui-requirements.txt Art/Tools/build_ui_sprites.py

Reads Art/UI/Source, and the strawberry from Art/Concept/Powerups. Writes Game/Assets/UI/Art/*.png with straight alpha at 3.3 pixels
per point, and Art/UI/parts.json, which says where each picture's board, bare wood and
hanging points are. Measures in parts.json are points from the sprite's top left corner.
"""

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "Art/UI/Source"
OUT = ROOT / "Game/Assets/UI/Art"
PARTS = ROOT / "Art/UI/parts.json"
SCALE = 3.3
PAD = 14
SHADE = (30, 14, 4)
CARVED = np.array((74, 27, 1), float)
WOOD_LIGHT = np.array((255, 240, 200), float)

parts = {}


def points(*values):
    return [round(float(v) / SCALE, 2) for v in values]


# Keying


def read(name):
    return np.asarray(Image.open(SOURCE / f"{name}.png").convert("RGB")).astype(float)


def spread(color, known, soft=2.0):
    """Carry the known colors outward to every other pixel."""
    near = ndi.distance_transform_edt(~known, return_distances=False, return_indices=True)
    out = color[near[0], near[1]]
    smooth = np.stack([ndi.gaussian_filter(out[..., i], soft) for i in range(3)], 2)
    return np.where(known[..., None], color, smooth)


def cut(rgb, reach=7):
    """Return color and alpha for a picture on a flat blue or green ground.

    Only pixels within `reach` of the ground are touched, so a blue thing painted well
    inside the sign keeps its color. Each edge pixel is a mix of the ground and the paint
    just inside it, so the mix is solved and the ground is taken back out.
    """
    ground = np.median(rgb[:24, :24].reshape(-1, 3), 0)
    key = int(np.argmax(ground))
    others = [i for i in range(3) if i != key]

    def excess(c):
        return c[..., key] - c[..., others].max(-1)

    full = excess(ground[None])[0]
    level = excess(rgb) / full
    # Shaded ground between moss blades is dark, but still pure key color.
    pure = excess(rgb) / np.maximum(rgb[..., key], 1)
    far = ndi.distance_transform_edt(~((level > 0.86) | ((pure > 0.72) & (level > 0.2))))
    zone = far <= reach
    known = ~zone
    alpha = np.where(zone, 0.0, 1.0)
    for _ in range(3):
        paint = spread(rgb, known)
        mix = (full - excess(rgb)) / (full - excess(paint))
        least = 1 - rgb[..., key] / ground[key]
        alpha = np.where(zone, np.clip(np.maximum(mix, least), 0, 1), 1.0)
        known = ~zone | ((alpha > 0.97) & (level < 0.02))
    alpha = np.clip((alpha - 0.05) / 0.9, 0, 1)
    paint = spread(rgb, known)
    clean = (rgb - (1 - alpha[..., None]) * ground) / np.maximum(alpha, 0.05)[..., None]
    trust = np.clip((alpha - 0.25) / 0.5, 0, 1)[..., None]
    clean = np.clip(clean * trust + paint * (1 - trust), 0, 255)
    if key == 1:  # Nothing on Luna is green, so green may never lead.
        most = clean[..., others].mean(-1) * 0.98
    else:  # Sunlit edges are cream and keep some blue. Darker ones follow the paint inside.
        share = np.clip(paint[..., key] / np.maximum(paint[..., others].max(-1), 1), 0, 0.9)
        glow = np.clip((clean[..., others].min(-1) - 185) / 50, 0, 1)
        most = clean[..., others].min(-1) * (share * 1.12 + np.maximum(0.84 - share * 1.12, 0) * glow) + 3
        deep = spread(rgb, ~zone)
        cream = (deep[..., 0] > deep[..., 1] * 1.12) & (clean[..., 2] > clean[..., 1] * 0.45)
        clean[..., 1] = np.where(zone & cream, np.minimum(clean[..., 1], clean[..., 0] * 0.95), clean[..., 1])
        clean[..., 2] = np.where(zone & cream, np.minimum(clean[..., 2], clean[..., 0] * 0.68), clean[..., 2])
    clean[..., key] = np.minimum(clean[..., key], most)
    keep, count = ndi.label(alpha > 0.2)
    sizes = ndi.sum(alpha > 0.2, keep, range(1, count + 1))
    big = ndi.binary_dilation(np.isin(keep, 1 + np.flatnonzero(sizes > 400)), iterations=3)
    return np.where((zone | (key == 1))[..., None], clean, rgb), alpha * big


def bounds(alpha, level=0.35):
    rows = np.flatnonzero((alpha > level).any(1))
    cols = np.flatnonzero((alpha > level).any(0))
    return cols[0], rows[0], cols[-1] + 1, rows[-1] + 1


# Placing


def resize(plane, size, box):
    return np.asarray(Image.fromarray(plane.astype(np.float32)).resize(size, Image.LANCZOS, box=box))


def place(rgb, alpha, zoom, origin, size):
    """Draw at `zoom` with source point `origin` in the top left corner of a new sprite."""
    x0, y0 = origin
    x1, y1 = x0 + size[0] / zoom, y0 + size[1] / zoom
    h, w = alpha.shape
    room = [int(np.ceil(max(0, v))) for v in (-y0, y1 - h, -x0, x1 - w)]
    solid = np.dstack([rgb * alpha[..., None], alpha])
    solid = np.pad(solid, ((room[0], room[1]), (room[2], room[3]), (0, 0)))
    box = (x0 + room[2], y0 + room[0], x1 + room[2], y1 + room[0])
    out = np.stack([resize(solid[..., i], size, box) for i in range(4)], 2)
    a = np.clip(out[..., 3], 0, 1)
    a[a < 0.01] = 0
    color = np.clip(out[..., :3] / np.maximum(a, 0.01)[..., None], 0, 255)
    return color, a


def shadow(color, alpha, shift, soft, strength):
    """Put one soft shadow underneath, down and to the right of the light."""
    dark = ndi.shift(alpha, (shift[1] * SCALE, shift[0] * SCALE), order=1)
    dark = ndi.gaussian_filter(dark, soft * SCALE) * strength
    h, w = alpha.shape
    y, x = np.mgrid[:h, :w]
    rim = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y]) / (4 * SCALE)
    dark *= np.clip(rim, 0, 1)
    total = alpha + dark * (1 - alpha)
    mixed = color * alpha[..., None] + np.array(SHADE) * (dark * (1 - alpha))[..., None]
    return mixed / np.maximum(total, 1e-4)[..., None], total


def save(name, color, alpha, pad=(0, 0, 0, 0), thing=None, **more):
    """Write one sprite, with its color carried into the clear pixels, and note its measures."""
    alpha8 = np.round(np.clip(alpha, 0, 1) * 255).astype(np.uint8)
    color = spread(color, alpha8 > 5, 1.0)
    rgba = np.dstack([np.clip(np.round(color), 0, 255).astype(np.uint8), alpha8])
    Image.fromarray(rgba).save(OUT / f"{name}.png", optimize=True)
    h, w = alpha8.shape
    if thing is None:
        thing = (pad[0], pad[1], w - pad[0] - pad[2], h - pad[1] - pad[3])
    parts[name] = {
        "pixels": [w, h],
        "size": points(w, h),
        "padding": points(*pad),
        "object": points(*thing),
        **more,
    }
    print(name, parts[name])
    return rgba


# Color, measured against the approved pictures


def calm(rgb, amount, only=None):
    """Take some saturation out, everywhere or only where `only` is 1."""
    grey = rgb @ np.array((0.3, 0.59, 0.11))
    amount = amount if only is None else (amount * only)[..., None]
    return rgb + (grey[..., None] - rgb) * amount


def bark(rgb):
    """How much each pixel is brown bark rather than pale wood, moss or petals."""
    r, g = rgb[..., 0], rgb[..., 1]
    return np.clip((0.76 - g / np.maximum(r, 1)) / 0.08, 0, 1) * np.clip((225 - r) / 60, 0, 1)


# Bare wood


def heartwood(color, alpha, red=212, green=140):
    """Find the pale face: inside the rim, clear of moss, petals, leaves and ink."""
    c = np.stack([ndi.gaussian_filter(color[..., i], 1.5) for i in range(3)], 2)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    pale = (alpha > 0.99) & (r > red) & (g > green) & (r - g > 18) & (b < 200) & (b > 70)
    pale = ndi.binary_opening(pale, iterations=3)
    marks, _ = ndi.label(pale)
    h, w = pale.shape
    middle = np.bincount(marks[h // 3 : 2 * h // 3, w // 3 : 2 * w // 3].ravel())
    middle[0] = 0
    face = ndi.binary_closing(marks == middle.argmax(), iterations=4)
    return ndi.binary_erosion(ndi.binary_fill_holes(face), iterations=round(SCALE))


def largest(mask):
    """Largest upright rectangle that fits inside the mask, as x, y, width and height."""
    best, found = 0, (0, 0, 0, 0)
    height = np.zeros(mask.shape[1], int)
    for row, line in enumerate(mask):
        height = np.where(line, height + 1, 0)
        stack = []
        for x, tall in enumerate([*height, 0]):
            start = x
            while stack and stack[-1][1] >= tall:
                start, high = stack.pop()
                if high * (x - start) > best:
                    best, found = high * (x - start), (start, row - high + 1, x - start, high)
            stack.append((start, tall))
    return found


# Sprites


def object_sprite(rgb, alpha, zoom, pad):
    """Place a cut picture with `pad` pixels on every side of what is visible."""
    x0, y0, x1, y1 = bounds(alpha)
    size = (round((x1 - x0) * zoom) + 2 * pad, round((y1 - y0) * zoom) + 2 * pad)
    origin = (x0 - pad / zoom, y0 - pad / zoom)
    color, a = place(rgb, alpha, zoom, origin, size)
    return color, a, origin, size


def sign(name, source, width, drop, **more):
    """One blank board with its moss and shadow. Returns how it was placed."""
    rgb, alpha = cut(read(source))
    rgb = calm(rgb, 0.16, bark(rgb))
    x0, y0, x1, y1 = bounds(alpha)
    zoom = more.pop("zoom", None) or width * SCALE / (x1 - x0)
    tall = more.pop("tall", None)
    if tall:  # The painted sign is a hair taller than the approved one
        size = (alpha.shape[1], round(alpha.shape[0] * tall * SCALE / zoom / (y1 - y0)))
        rgb = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
        alpha = cv2.resize(alpha, size, interpolation=cv2.INTER_AREA)
    color, a, origin, size = object_sprite(rgb, alpha, zoom, round(PAD * SCALE))
    face = heartwood(color, a)
    ink = more.pop("ink", None)
    if ink:
        rect = largest(face)
        more["wood"] = points(*rect)
        _, print_alpha, at = paw(ink, source, zoom, origin, size)
        x, y = at
        h, w = print_alpha.shape
        face[y : y + h, x : x + w] &= ndi.maximum_filter(print_alpha, 5) < 0.05
    more["face"] = points(*largest(face))
    save(name, *shadow(color, a, *drop), pad=(round(PAD * SCALE),) * 4, **more)
    return zoom, origin


INK = np.array((44, 30, 74), float)


def paw(source, blank, zoom, origin, size):
    """Lift Luna's ink off the board by comparing the picture with and without it."""
    inked, bare = read(source), read(blank)
    toward = INK - bare
    amount = ((inked - bare) * toward).sum(2) / np.maximum((toward**2).sum(2), 1)
    amount = np.clip(amount, 0, 1)
    solid = ndi.binary_opening(ndi.gaussian_filter(amount, 1.5) > 0.4, iterations=5)
    marks, count = ndi.label(solid)
    sizes = ndi.sum(solid, marks, range(1, count + 1))
    solid = np.isin(marks, 1 + np.argsort(sizes)[-5:])
    solid = ndi.binary_fill_holes(solid)
    # Ink covers the bark evenly, and nothing outside the five pads is ink.
    amount = np.maximum(amount, 0.94 * ndi.gaussian_filter(ndi.binary_erosion(solid, iterations=6).astype(float), 2))
    near = ndi.gaussian_filter(ndi.binary_dilation(solid, iterations=2).astype(float), 1.0)
    alpha = amount * np.clip(near * 2 - 0.5, 0, 1)
    alpha[alpha < 0.06] = 0
    color = (inked - (1 - alpha[..., None]) * bare) / np.maximum(alpha, 0.05)[..., None]
    color = np.where(alpha[..., None] > 0.3, np.clip(color, 0, 255), INK)
    color = np.clip(calm(color, 0.32) * 1.12, 0, 255)
    color, a = place(color, alpha, zoom, origin, size)
    x0, y0, x1, y1 = bounds(a, 0.02)
    x0, y0, x1, y1 = x0 - 4, y0 - 4, x1 + 4, y1 + 4
    return color[y0:y1, x0:x1], a[y0:y1, x0:x1], (x0, y0)


def same_board(source, target):
    """How much to enlarge the source so both boards match, and one point they share.

    Only the bark and bare wood are compared, since moss and flowers differ.
    """
    shapes = []
    for name in (source, target):
        rgb = read(name)
        blue = rgb[..., 2] - rgb[..., :2].max(2) > 120
        shapes.append(cv2.GaussianBlur(np.where(blue, 0, rgb.mean(2) + 40).astype(np.float32), (0, 0), 4))
    board = np.zeros(shapes[0].shape, np.uint8)
    for left, top, right, bottom in ((1150, 130, 1480, 960), (520, 700, 1480, 1000), (60, 330, 330, 560)):
        board[top:bottom, left:right] = 255
    steps = (3, 300, 1e-7)
    start = np.float32([[1, 0, 0], [0, 1, 0]])
    match, move = cv2.findTransformECC(shapes[1], shapes[0], start, cv2.MOTION_AFFINE, steps, board, 5)
    print("boards match", round(match, 4))
    middle = np.array((760.0, 520.0))
    return 2 / (move[0, 0] + move[1, 1]), move[:, :2] @ middle + move[:, 2], middle


HANG = {
    "vines": [[45.3, 24], [99, 26]],
    "tag": [19.6, 65.3],
    "luna": {"head": [89, -5], "pawLeft": [69, 11], "pawRight": [128, 17], "turn": 6},
}


def signs():
    big, small = ((3, 4.5), 3.2, 0.5), ((2, 3.2), 2.4, 0.5)
    sign("sign-paused", "pause", 321, big)

    zoom, origin = sign("sign-result", "result-blank", 334, big, ink="result")
    size = parts["sign-result"]["pixels"]
    color, a, at = paw("result", "result-blank", zoom, origin, size)
    save("paw-result", color, a, (4, 4, 4, 4), on="sign-result", at=points(*at))

    grow, here, there = same_board("best-blank", "result-blank")
    best_zoom, best_origin = sign("sign-best", "best-blank", None, big, zoom=zoom * grow, ink="best")
    size = parts["sign-best"]["pixels"]
    color, a, at = paw("best", "best-blank", best_zoom, best_origin, size)
    save("paw-best", color, a, (4, 4, 4, 4), on="sign-best", at=points(*at))
    corner = [(there[i] - origin[i]) * zoom - (here[i] - best_origin[i]) * best_zoom for i in (0, 1)]
    parts["sign-best"]["fromResult"] = points(*corner)

    sign("sign-run", "run", 155, small, tall=76)
    # Measured on HUD/04, but the tag is wider than it was there. `vines` are where the two vines go under the moss. The rest are the
    # top left corners of the other sprites when this sprite's corner is at 0, 0.
    parts["sign-run"].update(HANG)


def tag():
    rgb, alpha = cut(read("tag"))
    rgb = calm(rgb, 0.1)
    x0, y0, x1, y1 = bounds(alpha)
    zoom = 124 * SCALE / (x1 - x0)
    pad = round(PAD * SCALE)
    color, a, origin, _ = object_sprite(rgb, alpha, zoom, pad)
    wide = (a > 0.5).sum(1)
    top = int(np.flatnonzero(wide > 0.6 * wide.max())[0])
    bottom = int(np.flatnonzero(wide > 0.2 * wide.max())[-1]) + 1
    loops = a[pad + 3 : top - 6] > 0.5
    cols = np.flatnonzero(loops.any(0))
    half = a.shape[1] // 2
    knots = [[*points(cols[side].mean(), pad + 2.5 * SCALE)] for side in (cols < half, cols >= half)]
    save(
        "tag-run",
        *shadow(color, a, (1.5, 2.6), 2.0, 0.5),
        pad=(pad,) * 4,
        plank=points(pad, top, a.shape[1] - 2 * pad, bottom - top),
        face=points(*largest(heartwood(color, a))),
        loops=knots,
    )


def berries():
    """The strawberry from its approved picture, and the wider plank under the result sign."""
    picture = Image.open(ROOT / "Art/Concept/Powerups/01-strawberry.png").convert("RGB")
    rgb = np.asarray(picture).astype(float)[100:840, 80:645]
    # The ground is grey, and nothing on the berry is but the shine well inside it.
    fresh = np.clip((rgb.max(2) - rgb.min(2) - 34) / 40, 0, 1)
    solid = ndi.binary_fill_holes(fresh > 0.5)
    alpha = np.where(ndi.binary_erosion(solid, iterations=3), 1.0, fresh * ndi.binary_dilation(solid, iterations=2))
    paint = spread(rgb, alpha > 0.97)
    x0, y0, x1, y1 = bounds(alpha)
    pad = 10
    color, a, _, _ = object_sprite(paint, alpha, 27.5 * SCALE / (y1 - y0), pad)
    save("berry", *shadow(color, a, (0.7, 1.2), 0.9, 0.45), pad=(pad,) * 4)

    # The wood between the loops is stretched. Its grain runs that way, so it does not show.
    rgb, alpha = cut(read("tag"))
    rgb = calm(rgb, 0.1)
    x0, _, x1, _ = bounds(alpha)
    zoom = 124 * SCALE / (x1 - x0)
    pad = round(PAD * SCALE)
    color, a, _, _ = object_sprite(rgb, alpha, zoom, pad)
    left, right, more = round(48 * SCALE), round(104 * SCALE), round(78 * SCALE)
    solid = np.dstack([color * a[..., None], a * 255]).astype(np.float32)
    middle = cv2.resize(solid[:, left:right], (right - left + more, solid.shape[0]), interpolation=cv2.INTER_CUBIC)
    wide = np.hstack([solid[:, :left], middle, solid[:, right:]])
    a = np.clip(wide[..., 3] / 255, 0, 1)
    color = np.clip(wide[..., :3] / np.maximum(a, 0.02)[..., None], 0, 255)
    save("tag-result", *shadow(color, a, (1.5, 2.6), 2.0, 0.5), pad=(pad,) * 4, face=points(*largest(heartwood(color, a))))


def engrave(color, mask):
    """Sink a shape into the wood: dark upper left wall, lit lower right rim, grain on the floor."""
    grain = color.mean(2)
    grain = grain / np.maximum(ndi.gaussian_filter(grain, 6), 1)
    floor = CARVED * np.clip(1 + (grain - 1) * 4, 0.7, 1.4)[..., None]
    lit = np.clip(mask - ndi.shift(mask, (-0.9 * SCALE, -0.7 * SCALE), order=1), 0, 1)
    floor = floor + ndi.gaussian_filter(lit, 0.8)[..., None] * np.array((70, 42, 16))
    wall = ndi.gaussian_filter(1 - ndi.shift(mask, (0.9 * SCALE, 0.8 * SCALE), order=1), 1.6)
    floor = floor * (1 - 0.72 * np.clip(wall, 0, 1))[..., None]
    rim = np.clip(ndi.shift(mask, (0.8 * SCALE, 0.6 * SCALE), order=1) - mask, 0, 1)
    rim = ndi.gaussian_filter(rim, 0.7)[..., None] * 0.85
    wood = color * (1 - rim) + WOOD_LIGHT * rim
    return wood * (1 - mask[..., None]) + floor * mask[..., None]


def log():
    rgb, alpha = cut(read("log"))
    rgb = calm(rgb, 0.12)
    x0, y0, x1, y1 = bounds(alpha)
    pad = round(PAD * SCALE)
    for name, width, drop in (
        ("log-small", 44, ((1.6, 2.8), 2.2, 0.5)),
        ("log-large", 132, ((3, 4.5), 3.2, 0.5)),
    ):
        zoom = width * SCALE / max(x1 - x0, y1 - y0)
        color, a, _, _ = object_sprite(rgb, alpha, zoom, pad)
        face = points(*largest(heartwood(color, a)))
        save(name, *shadow(color, a, *drop), pad=(pad,) * 4, face=face)
        if name == "log-small":
            h, w = a.shape
            y, x = np.mgrid[:h, :w] / SCALE
            mask = np.zeros((h, w))
            for side in (-4.6, 4.6):
                dx = np.abs(x - w / 2 / SCALE - side)
                dy = np.maximum(np.abs(y - h / 2 / SCALE + 0.4) - 5.7, 0)
                mask = np.maximum(mask, np.clip((2.6 - np.hypot(dx, dy)) * SCALE + 0.5, 0, 1))
            save("log-pause", *shadow(engrave(color, mask), a, *drop), pad=(pad,) * 4, face=face)


def vines():
    """Two vines, 52 points apart, with their leaves just above the sign.

    The painted leaves sit near the top, so the lower end of each vine is moved above the
    upper end and joined where the two twists match.
    """
    rgb, alpha = cut(read("vines"))
    # The approved vines have darker stems than leaves.
    rgb = rgb * (0.84 + 0.14 * np.clip((rgb.mean(2, keepdims=True) - 95) / 40, 0, 1))
    zoom = SCALE * 5.6 / 29
    tall, room, apart = round(216 * SCALE), 18, 53.7
    long = round(tall / zoom)
    half = rgb.shape[1] // 2
    solid = np.dstack([rgb * alpha[..., None], alpha * 255])
    strips = []
    for side, last in ((slice(0, half), 665), (slice(half, None), 730)):
        vine = solid[:, side]
        first, blend = 30, 24
        want = vine[first : first + blend]
        fits = []
        for y in range(1120, 1536 - blend):
            for dx in range(-8, 9):
                fits.append((np.abs(np.roll(vine[y : y + blend], dx, 1) - want).mean(), y, dx))
        off, y, dx = min(fits)
        print("vine joined at", y, "moved", dx, "difference", round(float(off), 2))
        upper = np.roll(vine[: y + blend], dx, 1)
        ease = np.linspace(0, 1, blend)[:, None, None]
        ease = ease * ease * (3 - 2 * ease)
        joined = np.vstack([upper[:y], upper[y:] * (1 - ease) + want * ease, vine[first + blend : last]])
        strips.append(joined[-long:])
    centers = [np.average(np.arange(s.shape[1]), weights=s[-60:, :, 3].sum(0)) for s in strips]
    reach = [int(max(c, s.shape[1] - c)) for c, s in zip(centers, strips)]
    side = round(room * SCALE)
    size = (round(apart * SCALE) + 2 * side, tall)
    color, a = np.zeros((*size[::-1], 3)), np.zeros(size[::-1])
    for strip, center, x in zip(strips, centers, (side, size[0] - side)):
        cover = strip[..., 3] / 255
        paint = strip[..., :3] / np.maximum(cover, 0.02)[..., None]
        c, b = place(paint, cover, zoom, (center - x / zoom, 0), size)
        color = color * (1 - b[..., None]) + c * b[..., None]
        a = np.maximum(a, b)
        color = np.where(a[..., None] > 0, color, c)
    ends = [points(side, tall), points(size[0] - side, tall)]
    save("vines", color, a, ends=ends)


def luna():
    rgb, alpha = cut(read("luna"), reach=9)
    # Her sunlit fur is painted peach. On the approved sign it is lavender like her ears.
    light = rgb.mean(2, keepdims=True)
    warm = np.clip((rgb[..., :1] - rgb[..., 2:] + 12) / 40, 0, 1) * np.clip(light / 90, 0, 1)
    rgb = rgb + (np.clip(light * np.array((0.97, 0.86, 1.17)), 0, 255) - rgb) * warm * 0.85
    rgb *= 1 - np.clip((light - 140) / 115, 0, 1) * 0.2
    rgb += np.array((6, 8, 7)) * np.clip((130 - light) / 60, 0, 1)
    split = 612
    head = alpha.copy()
    head[split:] = 0
    # The painted head stops at a straight cut. Carry the fur down so the sign can cover it.
    end, more = bounds(head)[3] - 5, 120
    fur = spread(rgb, head > 0.9)
    fur[: end] = rgb[: end]
    fur[end : end + more] = fur[end - more : end][::-1] * np.linspace(1, 0.72, more)[:, None, None]
    head[end : end + more] = head[end - 1]
    paws = [alpha.copy(), alpha.copy()]
    paws[0][:split] = paws[1][:split] = 0
    paws[0][:, 768:] = 0
    paws[1][:, :768] = 0
    for name, paint, a, width in (
        ("luna-head", fur, head, 57),
        ("luna-paw-left", rgb, paws[0], 24.4),
        ("luna-paw-right", rgb, paws[1], 24),
    ):
        x0, _, x1, _ = bounds(a)
        color, a, _, _ = object_sprite(paint, a, width * SCALE / (x1 - x0), 6)
        save(name, color, a, (6,) * 4)


# The groove of the bar in the source picture: left, top, right, bottom
GROOVE = (105, 475, 1443, 554.5)
# The approved honey from its top edge to its bottom edge, read off Loading/08-chase-honey.png
HONEY = (
    (0.00, (196, 104, 6)),
    (0.05, (226, 138, 8)),
    (0.10, (250, 181, 42)),
    (0.16, (254, 212, 96)),
    (0.22, (255, 229, 137)),
    (0.28, (255, 222, 100)),
    (0.35, (255, 212, 45)),
    (0.45, (255, 200, 12)),
    (0.55, (254, 183, 9)),
    (0.66, (247, 160, 9)),
    (0.78, (228, 132, 9)),
    (0.88, (212, 113, 7)),
    (0.95, (200, 100, 7)),
    (1.00, (160, 70, 6)),
)


def stadium(shape, box, grow=0.0):
    """Signed distance in pixels to a bar with fully round ends. Negative is inside."""
    x0, y0, x1, y1 = box
    r = (y1 - y0) / 2
    y, x = np.mgrid[: shape[0], : shape[1]] + 0.5
    dx = np.maximum(np.maximum(x0 + r - x, x - (x1 - r)), 0)
    return np.hypot(dx, y - (y0 + y1) / 2) - r - grow


def bar():
    """The empty branch, its rim alone, and the honey that slides between the two."""
    rgb, alpha = cut(read("bar"))
    x0, _, x1, _ = bounds(alpha)
    zoom = 310 * SCALE / (x1 - x0)
    pad = round(9 * SCALE)
    color, a, origin, size = object_sprite(rgb, alpha, zoom, pad)
    groove = [(GROOVE[i] - origin[i % 2]) * zoom for i in range(4)]
    gx, gy, gr, gb = groove
    # The approved branch is lit from above, so its lower half falls into shade.
    down = (np.arange(a.shape[0]) - (gy + gb) / 2) / (a.shape[0] - pad - (gy + gb) / 2)
    color = color * (1 - 0.38 * np.clip((down - 0.5) * 2, 0, 1))[:, None, None]
    drop = ((0.8, 3.2), 2.2, 0.75)
    save("bar-empty", *shadow(color, a, *drop), pad=(pad,) * 4, groove=points(gx, gy, gr - gx, gb - gy))

    hole = np.clip(0.5 - stadium(a.shape, groove), 0, 1)
    moss = np.clip((color[..., 1] - color[..., 0] * 0.8) / 14, 0, 1) * (color[..., 1] > 45)
    moss *= np.arange(a.shape[1]) < gx + 40 * SCALE
    inside = stadium(a.shape, groove)
    lip = np.clip(1 + inside / (1.1 * SCALE), 0, 1) ** 2 * 0.62
    cover = np.maximum(1 - hole, np.maximum(moss, lip * hole)) * a
    dark = np.where((hole * (1 - moss))[..., None] > 0.5, np.array((40, 14, 2), float), color)
    save("bar-rim", dark, cover, pad=(pad,) * 4, groove=points(gx, gy, gr - gx, gb - gy))

    honey(gr - gx, gb - gy)


def honey(long, tall):
    """The whole length of honey. Its left end is square and hides under the rim."""
    tuck, clear = round(5 * SCALE), round(2 * SCALE)
    w, h = round(long) + tuck + clear, round(tall) + 2 * clear
    box = (-tall * 2, clear - 0.6, tuck + round(long), clear + round(tall) + 0.6)
    away = stadium((h, w), box)
    y, x = np.mgrid[:h, :w] + 0.5
    r = (box[3] - box[1]) / 2
    middle = (box[1] + box[3]) / 2
    nose = np.clip((x - (box[2] - r)) / r, 0, 1)
    room = np.sqrt(np.clip(1 - nose**2, 0.02, 1))
    across = np.clip((y - middle) / (r * (0.35 * room + 0.65)) / 2 + 0.5, 0, 1)
    stops = [s for s, _ in HONEY]
    color = np.stack([np.interp(across, stops, [c[i] for _, c in HONEY]) for i in range(3)], 2)
    edge = np.clip(1 + away / (2.4 * SCALE), 0, 1) ** 2 * np.clip(nose * 1.8, 0, 1)
    color = color * (1 - 0.55 * edge[..., None]) + np.array((205, 112, 3)) * 0.55 * edge[..., None]
    glint = np.exp(-(((away + 2.1 * SCALE) / (0.8 * SCALE)) ** 2)) * np.clip(nose * 2.2 - 0.5, 0, 1)
    glint = glint * np.clip((middle - y) / r * 1.4 + 0.75, 0, 1)
    color = color + (np.array((255, 226, 130)) - color) * (glint * 0.6)[..., None]
    drift = ndi.gaussian_filter(np.random.default_rng(4).normal(size=(h, w)), (2, 30))
    color = color * (1 + 0.012 * drift / drift.std())[..., None]
    a = np.clip(0.5 - away, 0, 1)
    dark = np.exp(-np.maximum(away, 0) / (0.75 * SCALE)) * 0.95 * (nose > 0)
    dark *= np.clip((w - x) / (0.8 * SCALE), 0, 1)
    dark *= (y > clear) & (y < h - clear)
    total = a + dark * (1 - a)
    color = (color * a[..., None] + np.array((22, 8, 0)) * (dark * (1 - a))[..., None]) / np.maximum(total, 1e-3)[..., None]
    save(
        "bar-honey", color, total, (0, clear, clear, clear), (0, clear, w - clear, h - 2 * clear),
        tuck=points(tuck)[0], sliceRight=round(tall / 2) + clear + 6,
    )


def shade():
    """A pool of leaf shade, so white words read on a bright path."""
    pick = np.random.default_rng(11)
    w, h = round(380 * SCALE), round(130 * SCALE)
    y, x = np.mgrid[:h, :w]
    u, v = (x / w - 0.5) * 2, (y / h - 0.5) * 2
    leaves = np.zeros((h, w), np.float32)
    for _ in range(150):
        cx, cy = pick.normal(0.5, 0.21) * w, pick.normal(0.5, 0.19) * h
        long = pick.uniform(13, 27) * SCALE
        turn = np.radians(pick.uniform(-28, 28))
        t = np.linspace(0, 2 * np.pi, 40)
        px, py = np.cos(t) * long, np.sin(t) * np.abs(np.sin(t)) ** 0.5 * long * pick.uniform(0.28, 0.42)
        ring = np.stack([cx + px * np.cos(turn) - py * np.sin(turn), cy + px * np.sin(turn) + py * np.cos(turn)], 1)
        layer = np.zeros((h, w), np.float32)
        cv2.fillPoly(layer, [ring.astype(np.int32)], 1.0, cv2.LINE_AA)
        leaves += layer * pick.uniform(0.35, 0.7)
    leaves = 1 - np.exp(-ndi.gaussian_filter(leaves, 3.2 * SCALE))
    pool = np.clip(1 - (np.abs(u) ** 2.4 + np.abs(v) ** 2.2), 0, 1) ** 0.9
    pool = ndi.gaussian_filter(pool, 4 * SCALE) * np.clip((1 - np.abs(u)) * 8, 0, 1) * np.clip((1 - np.abs(v)) * 5, 0, 1)
    a = pool * (0.17 + 0.36 * leaves)
    a *= 0.46 / np.percentile(a[h // 3 : 2 * h // 3, w // 4 : 3 * w // 4], 80)
    save("shade", np.full((h, w, 3), (58, 32, 8), float), np.clip(a, 0, 0.5))


def opening():
    """Boards for the real grove. Its own sun makes their shadow."""
    for name, source, width, border in (("sign-opening", "opening", 355, 8), ("arrow-opening", "arrow", 148, 8)):
        rgb, alpha = cut(read(source))
        x0, y0, x1, y1 = bounds(alpha)
        zoom = width * SCALE / (x1 - x0)
        size = [round((x1 - x0) * zoom) + 2 * border, round((y1 - y0) * zoom) + 2 * border]
        more = {}
        if source == "opening":
            y1 = alpha.shape[0] - 2
            size[1] = int((y1 - y0) * zoom) + border
        color, a = place(rgb, alpha, zoom, (x0 - border / zoom, y0 - border / zoom), tuple(size))
        if source == "arrow":
            more["face"] = points(*largest(heartwood(color, a, 190, 120)))
            span = np.arange(size[0] // 5, size[0] * 7 // 10)
            solid = a[:, span] > 0.5
            edges = (solid.argmax(0), size[1] - solid[::-1].argmax(0))
            slope = np.mean([np.polyfit(span, edge, 1)[0] for edge in edges])
            more["turn"] = round(float(np.degrees(np.arctan(slope))), 1)
        under = 0 if source == "opening" else border
        save(name, color, a, (border, border, border, under), **more)


def cog(shape, middle, size):
    """A chunky gear with six soft teeth and a round hole, `size` points across. 1 is inside."""
    y, x = np.mgrid[: shape[0], : shape[1]] / SCALE
    x, y = x - middle[0], y - middle[1]
    away = np.hypot(x, y)
    out = away - 0.335 * size
    for turn in np.radians(np.arange(6) * 60 + 30):
        along, side = x * np.cos(turn) + y * np.sin(turn), np.abs(x * -np.sin(turn) + y * np.cos(turn))
        # Each tooth is a short bar with round corners, a little narrower at its end.
        dx = np.maximum(along - 0.44 * size, 0)
        dy = np.maximum(side - (0.075 - 0.12 * np.clip(along / size - 0.3, 0, 1)) * size, 0)
        out = np.minimum(out, np.where(along > 0, np.hypot(dx, dy) - 0.05 * size, 99))
    out = np.maximum(ndi.gaussian_filter(out, 0.35 * SCALE), 0.15 * size - away)
    return np.clip(0.5 - out * SCALE, 0, 1)


def settings():
    """The board, the round button with its gear and short vines, and a switch in three parts.

    A switch is the dark groove, the same groove full of moss, and the peg that slides between its ends.
    """
    sign("sign-settings", "settings", 339, ((3, 4.5), 3.2, 0.5), tall=275)

    rgb, alpha = cut(read("log"))
    rgb = calm(rgb, 0.12)
    x0, y0, x1, y1 = bounds(alpha)
    pad = round(PAD * SCALE)
    color, a, _, _ = object_sprite(rgb, alpha, 44 * SCALE / max(x1 - x0, y1 - y0), pad)
    h, w = a.shape
    mask = cog(a.shape, (w / 2 / SCALE, h / 2 / SCALE), 24)
    save("log-gear", *shadow(engrave(color, mask), a, (1.6, 2.8), 2.2, 0.5), pad=(pad,) * 4)

    # The loops that hold the little "Best" plank also hold the button.
    rgb, alpha = cut(read("tag"))
    x0, y0, x1, y1 = bounds(alpha)
    zoom = 124 * SCALE / (x1 - x0)
    color, a, _, _ = object_sprite(calm(rgb, 0.1), alpha, zoom, 6)
    wide = (a > 0.5).sum(1)
    top = int(np.flatnonzero(wide > 0.6 * wide.max())[0])
    loops = a[:top] * np.clip((top - 2 - np.arange(top)) / 2, 0, 1)[:, None]
    half = a.shape[1] // 2
    x0, y0, x1, y1 = bounds(loops[:, :half])
    piece = (slice(y0, y1), slice(x0 - 3, x1 + 3))
    one, cover = color[piece], loops[piece]
    apart, room = round(15 * SCALE), one.shape[1]
    both = np.zeros((one.shape[0], apart + room, 3)), np.zeros((one.shape[0], apart + room))
    for at, flip in ((0, 1), (apart, -1)):
        both[0][:, at : at + room] = one[:, ::flip]
        both[1][:, at : at + room] = cover[:, ::flip]
    save("vines-gear", *both)

    rgb, alpha = cut(read("switches"))
    zoom, tall, long = 104 * SCALE / 1123, 366, 1140
    pegs = {}
    for name, (cx, cy), peg in (("switch-on", (766.5, 300.5), 1134.5), ("switch-off", (766.5, 724.5), 395.5)):
        left, over = round(cx - long / 2), round(cy - tall / 2)
        box = (slice(over, over + tall), slice(left, left + long))
        paint, a = rgb[box], alpha[box]
        y, x = np.mgrid[:tall, :long] + 0.5
        round_peg = np.hypot((x - (peg - left)) / 155, (y - tall / 2) / 150.5)
        pegs[name] = paint, np.clip((1 - round_peg) * 150 + 0.2, 0, 1), peg - left
        # The empty end is a mirror of the other one, and hides under the peg at rest.
        gone = np.clip((1.42 - round_peg) / 0.12, 0, 1)[..., None]
        full = paint * (1 - gone) + paint[:, ::-1] * gone
        size = (round(long * zoom), round(tall * zoom))
        color, a = place(full, a, zoom, (0, 0), size)
        save(name, color, a)
    paint, a, middle = pegs["switch-on"]
    size = round(38 * SCALE)
    color, a = place(paint, a, zoom, (middle - size / 2 / zoom, tall / 2 - size / 2 / zoom), (size, size))
    save("switch-peg", *shadow(color, a, (0.8, 1.6), 1.4, 0.55), travel=points((1134.5 - 395.5) * zoom)[0])


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    signs()
    tag()
    berries()
    log()
    vines()
    luna()
    bar()
    shade()
    opening()
    settings()
    PARTS.write_text(json.dumps({"pixels": SCALE, "sprites": parts}, indent=1) + "\n")
