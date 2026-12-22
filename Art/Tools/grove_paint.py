"""Paint the trail, its relief and two detail swatches in local UV space.

The soil and moss swatches come from imagegen. Everything placed on the trail,
including the ruts, pebbles and ragged border, is painted here at known heights.
"""

from math import tau

import bpy
import numpy as np
from grove_ground import (
    DETAIL,
    EARTH,
    FRINGE,
    GRAIN,
    MOSS,
    PAINT,
    PILE,
    RELIEF,
    RISE,
    STEP,
    SWATCH,
    SWATCHES,
    TINT,
    TUFTS,
    border,
)
from ottie_coat import grid, mix, packed_image, rgb, soft


def wash(u, v, nx, ny, seed):
    """A smooth, repeating field. The tile edges pass through the same brushwork."""
    rng = np.random.default_rng(seed)
    field = rng.random((ny, nx), dtype=np.float32) * 2 - 1
    u, v = u * nx, v * ny
    x, y = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    a, b = soft(0, 1, u - np.floor(u)), soft(0, 1, v - np.floor(v))
    x, y = x % nx, y % ny
    xx, yy = (x + 1) % nx, (y + 1) % ny
    low = field[y, x] * (1 - a) + field[y, xx] * a
    high = field[yy, x] * (1 - a) + field[yy, xx] * a
    return low + b * (high - low)


def blur(field, sigma):
    """A Gaussian that wraps around both edges."""
    h, w = field.shape[:2]
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    falloff = np.exp(-2 * (np.pi * sigma) ** 2 * (fx**2 + fy**2))
    spectrum = np.fft.rfft2(field, axes=(0, 1))
    if field.ndim == 3:
        falloff = falloff[:, :, None]
    return np.fft.irfft2(spectrum * falloff, s=(h, w), axes=(0, 1)).astype(np.float32)


def swatch(file, spread, gain):
    """Turn a generated picture into a repeating detail map around middle gray.

    The shader multiplies by twice this value, so the map adds grain and small
    hue shifts without moving the painted color underneath.
    """
    source = bpy.data.images.load(str(SWATCHES / file))
    w, h = source.size
    pixels = np.empty((h, w, 4), np.float32)
    source.pixels.foreach_get(pixels.ravel())
    bpy.data.images.remove(source)
    field = pixels[:, :, :3] ** 2.2
    field = field / field.mean(axis=(0, 1))
    # Cross-fade opposite edges. Keep the contrast level through the overlap.
    for _ in range(2):
        pad = field.shape[0] // 9
        t = soft(0, 1, np.arange(pad, dtype=np.float32) / pad)[:, None, None]
        keep = np.sqrt(t**2 + (1 - t) ** 2)
        mean = field.mean(axis=(0, 1))
        a, b = field[-pad:] - mean, field[:pad] - mean
        field[:pad] = mean + (a * (1 - t) + b * t) / keep
        field = field[:-pad].transpose(1, 0, 2)
    # Resample on the wrapped grid.
    n = field.shape[0]
    at = (np.arange(SWATCH) + 0.5) * n / SWATCH - 0.5
    i, f = np.floor(at).astype(int), (at % 1).astype(np.float32)
    field = (
        field[i % n] * (1 - f)[:, None, None] + field[(i + 1) % n] * f[:, None, None]
    )
    field = (
        field[:, i % n] * (1 - f)[None, :, None]
        + field[:, (i + 1) % n] * f[None, :, None]
    )
    # Remove broad patches that would give away the repeat.
    field = field / blur(field, spread * SWATCH)
    field = 1 + (field / field.mean(axis=(0, 1)) - 1) * gain
    # Bright tips clip. Rebalance so the average stays at middle gray.
    field = field / 2
    for _ in range(6):
        field = np.clip(field, 0, 1)
        field *= 0.5 / field.mean(axis=(0, 1))
    return np.clip(field, 0, 1)


def pebbles(shape):
    """Half-buried stones, thickest at the verge and in the shoulders of the ruts."""
    h, w = shape
    ppm = w / 6
    rng = np.random.default_rng(41)
    rise = np.zeros(shape, np.float32)
    cover = np.zeros(shape, np.float32)
    ring = np.zeros(shape, np.float32)
    color = np.zeros((*shape, 3), np.float32)
    tones = [rgb(c) for c in ("e3c79a", "cda577", "b98d66", "f0dcb8", "a98468")]
    spots = []
    while len(spots) < 620:
        kind = rng.random()
        side = rng.choice((-1, 1))
        s = rng.uniform(0, STEP)
        if kind < 0.60:
            x = side * (border(side, s) - abs(rng.normal(0, 0.17)))
            size = rng.uniform(0.012, 0.036)
        elif kind < 0.86:
            x = side * (1 + rng.choice((-1, 1)) * rng.uniform(0.07, 0.24))
            size = rng.uniform(0.008, 0.019)
        else:
            x = rng.uniform(-2.6, 2.6)
            size = rng.uniform(0.007, 0.017)
        # Leave the cores of both ruts clear so the lanes stay unbroken.
        if abs(abs(x) - 1) < 0.045 + size:
            continue
        if any(
            abs(x - a) < size + c and abs((s - b + 8) % 16 - 8) < size + c
            for a, b, c in spots
        ):
            continue
        spots.append((x, s, size))
        reach = int(np.ceil(size * 1.9 * ppm)) + 2
        cx, cy = (x + 3) * ppm, s * ppm
        ix = np.arange(int(cx) - reach, int(cx) + reach + 1)
        iy = np.arange(int(cy) - reach, int(cy) + reach + 1)
        keep = (ix >= 0) & (ix < w)
        ix = ix[keep]
        dx, dy = np.meshgrid((ix + 0.5 - cx) / ppm, (iy + 0.5 - cy) / ppm)
        turn, flat = rng.uniform(0, tau), rng.uniform(0.62, 0.95)
        a = dx * np.cos(turn) + dy * np.sin(turn)
        b = (dy * np.cos(turn) - dx * np.sin(turn)) / flat
        angle = np.arctan2(b, a)
        lobes = (
            1 + 0.09 * np.sin(2 * angle + turn) + 0.06 * np.sin(3 * angle + 5 * turn)
        )
        r = np.hypot(a, b) / (size * lobes)
        edge = 0.7 / (size * ppm)
        body = soft(1 + edge, 1 - edge, r)
        dome = np.sqrt(np.clip(1 - r**2, 0, 1)) * size * 0.55
        at = np.ix_(iy % h, ix)
        tone = tones[rng.integers(len(tones))] * rng.uniform(0.92, 1.06)
        shade = tone * (0.86 + 0.18 * np.clip(1 - r**2, 0, 1))[:, :, None]
        color[at] = color[at] * (1 - body[:, :, None]) + shade * body[:, :, None]
        cover[at] = np.maximum(cover[at], body)
        rise[at] = np.maximum(rise[at], dome)
        ring[at] = np.maximum(ring[at], np.exp(-(((r - 1.05) / 0.42) ** 2)))
    return rise, cover, ring * (1 - cover), color


def trail():
    """Paint 6 by 16 m of soil with a matching map of heights and moss cover."""
    u, v = grid(*PAINT)
    across, s = 6 * u - 3, STEP * v
    x = abs(across)
    drift = wash(u, v, 5, 13, 26)
    broad = wash(u, v, 3, 7, 5)
    a = u + 0.020 * drift + 0.004 * wash(u, v, 41, 109, 27)
    b = v + 0.006 * wash(u, v, 18, 37, 28)
    dust = wash(a, b, 15, 23, 7)
    clump = wash(a, b, 37, 97, 8)
    crumb = wash(a, b, 131, 349, 2)
    grit = wash(u, v, 383, 1021, 23)
    # Long, faint scrapes in the direction of travel.
    scrape = wash(a, b, 59, 23, 71) * soft(-0.1, 0.7, wash(u, v, 9, 17, 72))

    # Dry, pale soil where feet polish each lane, darker crumbs between them.
    polish = soft(0.86, 0.12, abs(abs(x - 1) - 1)) * 0.5 + 0.25 * soft(1, 0, x)
    tone = 0.40 + 0.30 * polish + 0.17 * broad + 0.12 * drift + 0.14 * dust
    color = mix(rgb("b88450"), rgb("ecc68c"), tone + 0.07 * clump + 0.05 * scrape)
    dusty = soft(0.30, 0.95, dust + 0.45 * clump + 0.2 * broad)
    color = mix(color, rgb("f5dcac"), 0.22 * dusty)

    # Two soft ruts wander 2 cm either way. Their crumbling sides vary in width.
    near = np.where(across > 0, 1, -1)
    sway = 0.010 * np.sin(2 * tau * v + near) + 0.006 * np.sin(tau * 5 * v - near)
    dist = abs(x - 1 - sway + 0.012 * clump + 0.008 * crumb)
    width = 0.066 + 0.014 * drift + 0.012 * dust + 0.012 * clump + 0.010 * crumb
    # Crumbs have slid in from both walls, so the soft shade breaks into grains.
    groove = np.exp(-((dist / width) ** 2))
    worn = groove * np.clip(0.70 + 0.30 * clump + 0.42 * crumb + 0.22 * grit, 0.62, 1.2)
    shoulder = np.exp(-(((dist - 0.155 - 0.03 * dust) / 0.055) ** 2))
    loose = soft(0.05, 0.75, crumb + 0.35 * grit) * np.exp(-((dist / 0.19) ** 2))
    color = mix(color, rgb("8a5836"), 0.58 * worn + 0.10 * loose)
    color = mix(color, rgb("f3d6a4"), 0.20 * shoulder * soft(-0.5, 0.6, clump))

    # Damp soil and moss break up the last few hand widths of the trail.
    edge = np.where(across > 0, border(1, s), border(-1, s))
    ragged = 0.045 * clump + 0.030 * crumb + 0.016 * grit
    damp = soft(edge - 0.52, edge + 0.02, x + 0.10 * dust + ragged)
    color = mix(color, rgb("87603c"), 0.62 * damp)
    cover = soft(-0.022, 0.022, x + ragged - edge)
    cover = np.maximum(cover, soft(2.965, 2.99, x))

    rise, stone, ring, mineral = pebbles(x.shape)
    clear = 1 - cover
    color = mix(color, rgb("74502f"), 0.32 * ring * clear)
    color = mix(color, mineral, stone * clear)
    color = color * (1 + (0.030 * crumb + 0.022 * grit) * (1 - stone))[:, :, None]

    height = (
        0.5
        + (
            -0.021 * groove
            + 0.006 * shoulder
            + 0.0045 * clump
            + 0.004 * dust
            + 0.0022 * crumb
            + 0.0012 * grit
            + 0.002 * scrape
            + 0.006 * loose
            + 0.007 * groove * crumb
            + rise * clear
            + 0.012 * cover
        )
        / RISE[RELIEF]
    )
    # The ends of the tile repeat. Along both sides the bank takes over at Z = 0.
    height = 0.5 + (height - 0.5) * soft(3, 2.96, x)
    return color, np.dstack((height, cover, stone * clear))


class Shader:
    """Small helpers for a readable node tree with the shared air at the end."""

    chart, tint = "Ground UV", TINT

    def __init__(self, name, viewport):
        self.mat = bpy.data.materials.new(name)
        self.mat.diffuse_color = (*rgb(viewport) ** 2.2, 1)
        self.tree = self.mat.node_tree
        self.surface = self.tree.nodes["Principled BSDF"]
        self.surface.location = (400, 380)
        self.column = 0

    def node(self, kind, name, **values):
        n = self.tree.nodes.new(kind)
        n.name = n.label = name
        for key, value in values.items():
            setattr(n, key, value)
        n.location = (-1500 + 230 * (self.column // 3), 500 - 330 * (self.column % 3))
        self.column += 1
        return n

    def link(self, a, b):
        self.tree.links.new(a, b)

    def math(self, name, operation, a, b):
        n = self.node("ShaderNodeMath", name, operation=operation)
        for value, socket in zip((a, b), n.inputs):
            if isinstance(value, (int, float, tuple)):
                socket.default_value = value
            else:
                self.link(value, socket)
        return n.outputs[0]

    def blend(self, name, mode, factor, a, b):
        n = self.node("ShaderNodeMixRGB", name, blend_type=mode)
        for value, socket in zip((factor, a, b), n.inputs):
            if isinstance(value, (int, float, tuple)):
                socket.default_value = value
            else:
                self.link(value, socket)
        return n.outputs[0]

    def picture(self, image, uv=None):
        n = self.node("ShaderNodeTexImage", image.name, image=image)
        n.extension, n.interpolation = "REPEAT", "Linear"
        if uv:
            mapping = self.node("ShaderNodeMapping", f"{image.name} scale")
            coords = self.node("ShaderNodeUVMap", f"{image.name} chart")
            coords.uv_map = self.chart
            mapping.inputs["Scale"].default_value = (*uv[:2], 1)
            mapping.inputs["Location"].default_value = (uv[2], 0, 0)
            self.link(coords.outputs[0], mapping.inputs[0])
            self.link(mapping.outputs[0], n.inputs[0])
        return n.outputs["Color"]

    def dye(self):
        n = self.node("ShaderNodeVertexColor", self.tint, layer_name=self.tint)
        return n.outputs["Color"]

    def detail(self, name, color, swatch, amount=1.0):
        """Scale the product so a middle gray swatch leaves the color alone."""
        product = self.blend(name, "MULTIPLY", amount, color, swatch)
        n = self.node("ShaderNodeVectorMath", f"{name} gain", operation="SCALE")
        n.inputs["Scale"].default_value = 1 / (1 - amount / 2)
        self.link(product, n.inputs[0])
        return n.outputs[0]

    def finish(self, color, height, *, glow, roughness, specular, sheen=0):
        s = self.surface
        s.inputs["Roughness"].default_value = roughness
        s.inputs["Specular IOR Level"].default_value = specular
        s.inputs["Sheen Weight"].default_value = sheen
        s.inputs["Sheen Roughness"].default_value = 0.45
        s.inputs["Sheen Tint"].default_value = (0.75, 1, 0.42, 1)
        s.inputs["Emission Strength"].default_value = glow
        self.link(color, s.inputs["Base Color"])
        self.link(color, s.inputs["Emission Color"])
        if height is None:
            # Blades have no thickness. Give both sides the same upward normal.
            facing = self.node("ShaderNodeNewGeometry", "Facing")
            flip = self.math("Flip", "MULTIPLY_ADD", facing.outputs["Backfacing"], -2.0)
            self.tree.nodes["Flip"].inputs[2].default_value = 1
            up = self.node("ShaderNodeVectorMath", "Turf normal", operation="SCALE")
            self.link(facing.outputs["Normal"], up.inputs[0])
            self.link(flip, up.inputs["Scale"])
            self.link(up.outputs[0], s.inputs["Normal"])
        else:
            bump = self.node("ShaderNodeBump", "Height in meters")
            bump.inputs["Strength"].default_value = 1
            bump.inputs["Distance"].default_value = 1
            self.link(height, bump.inputs["Height"])
            self.link(bump.outputs["Normal"], s.inputs["Normal"])
        depth = self.tree.nodes.new("ShaderNodeGroup")
        depth.node_tree = bpy.data.node_groups["Depth | Sunlit air"]
        depth.location = (680, 380)
        output = self.tree.nodes["Material Output"]
        output.location = (900, 380)
        self.link(s.outputs[0], depth.inputs[0])
        self.link(depth.outputs[0], output.inputs[0])
        return self.mat


def palette():
    """Three materials share four maps. Section tints live in the vertex colors."""
    color, relief = trail()
    earth = packed_image(EARTH, color)
    heights = packed_image(RELIEF, relief, data=True)
    grain = packed_image(GRAIN, swatch("Soil.png", 0.09, 1.25), data=True)
    pile = packed_image(PILE, swatch("Moss.png", 0.16, 0.80), data=True)
    repeat = 4 / TUFTS

    soil = Shader(EARTH, "dcae72")
    dye = soil.dye()
    wash_ = soil.blend("Section tint", "MIX", 0.90, dye, soil.picture(earth))
    fine = soil.picture(grain, (6 / DETAIL, STEP / DETAIL, 0))
    ground = soil.detail("Fine grain", wash_, fine)
    # Continue the bank's own moss chart across the border.
    tufts = soil.picture(pile, (6 / TUFTS, STEP / TUFTS, -3 / TUFTS))
    moss = soil.detail("Moss tufts", dye, tufts)
    split = soil.node("ShaderNodeSeparateColor", "Height, moss, stone")
    soil.link(soil.picture(heights), split.inputs[0])
    base = soil.math("Trail height", "MULTIPLY", split.outputs[0], RISE[RELIEF])
    bare = soil.math("Bare soil", "SUBTRACT", 1.0, split.outputs[1])
    sand = soil.math("Grain height", "MULTIPLY", fine, RISE[GRAIN])
    sand = soil.math("Grain on soil", "MULTIPLY", sand, bare)
    fluff = soil.math("Tuft height", "MULTIPLY", tufts, RISE[PILE])
    fluff = soil.math("Tufts on moss", "MULTIPLY", fluff, split.outputs[1])
    height = soil.math(
        "Relief", "ADD", soil.math("Soil relief", "ADD", base, sand), fluff
    )
    color = soil.blend("Broken border", "MIX", split.outputs[1], ground, moss)

    bank = Shader(MOSS, "75a73a")
    tufts = bank.picture(pile, (repeat, repeat, 0))
    # Let the tufts melt together with distance, before their repeat shows.
    eye = bank.node("ShaderNodeCameraData", "Distance")
    fade = bank.node("ShaderNodeMapRange", "Tufts near the camera")
    for socket, value in zip(fade.inputs[1:5], (9, 40, 1, 0.22)):
        socket.default_value = value
    bank.link(eye.outputs["View Z Depth"], fade.inputs[0])
    tufts = bank.blend("Soft tufts", "MIX", fade.outputs[0], (0.5, 0.5, 0.5, 1), tufts)
    plush = bank.detail("Moss tufts", bank.dye(), tufts)
    # A larger copy breaks up the two-meter repeat on the long slopes.
    broad = bank.picture(pile, (repeat / 4, repeat / 4, 0.37))
    plush = bank.detail("Broad tufts", plush, broad, 0.45)
    fluff = bank.math("Tuft height", "MULTIPLY", tufts, RISE[PILE])

    blade = Shader(FRINGE, "8dbb45")
    return (
        soil.finish(color, height, glow=0.10, roughness=0.9, specular=0.14),
        bank.finish(plush, fluff, glow=0.09, roughness=0.88, specular=0.12, sheen=0.22),
        blade.finish(blade.dye(), None, glow=0.10, roughness=0.62, specular=0.22),
    )
