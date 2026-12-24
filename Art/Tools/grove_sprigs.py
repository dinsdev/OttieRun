"""Paint the moss picture that lies under the grove's real sprigs.

In the film the moss is a calm carpet of fine tufts with clusters of small pointed leaves on
it. The real sprigs stand where the film's do. This picture gives the moss between them the
same fine grain and a few quiet leaves. It repeats, and pack_grove_game.py writes it as
Moss.png.
"""

import numpy as np

SIZE = 1024
# How many tufts and leaves, their length and half width as shares of the picture, and how
# far a leaf stands out from the moss around it.
TUFTS, LEAVES = (15000, 0.017, 0.30, 0.40), (1500, 0.050, 0.21, 0.62)
# Average brightness. The shaders double the picture, so this leaves the light alone.
MEAN = 0.48


def soft(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def waves(rng, x, y, least, most, count=9):
    """Smooth random hills that repeat with the picture, about -1 to 1."""
    out = 0
    for _ in range(count):
        way, long = rng.uniform(0, 2 * np.pi), rng.uniform(least, most)
        a, b = np.round(long * np.cos(way)), np.round(long * np.sin(way))
        out = out + np.sin(2 * np.pi * (a * x + b * y) / SIZE + rng.uniform(0, 2 * np.pi))
    return out / count**0.5


def lay(tone, rng, spot, long, wide, strong):
    """Put leaves on the picture. Each one is a little lighter than what it covers, and shades it."""
    count = len(spot)
    x, y = spot.T
    # Leaves near each other point much the same way, as if combed.
    turn = np.pi / 2 + 0.7 * waves(rng, x, y, 1, 3) + rng.normal(0, 0.45, count)
    size = long * SIZE * rng.uniform(0.7, 1.35, count)
    light = rng.uniform(0.88, 1.12, count)
    for i in range(count):
        reach = int(size[i] * 0.75) + 4
        cx, cy = np.floor(spot[i]).astype(int)
        gx, gy = np.meshgrid(np.arange(-reach, reach + 1), np.arange(-reach, reach + 1))
        px, py = gx + cx - x[i], gy + cy - y[i]
        c, s = np.cos(turn[i]), np.sin(turn[i])
        k = (px * c + py * s) / size[i] + 0.5
        across = (-px * s + py * c) / size[i]
        half = wide * np.interp(k, (0, 0.15, 0.42, 0.75, 1), (0.30, 0.82, 1, 0.52, 0))
        edge = np.minimum((half - abs(across)) * size[i], np.minimum(k, 1 - k) * size[i])
        cover = np.clip(edge + 0.5, 0, 1)
        rows, cols = (gy + cy) % SIZE, (gx + cx) % SIZE
        # The shade falls below the tip, where the leaf stands clear of the moss.
        shade = 0.55 * strong * soft(-0.16 * size[i], 1, edge) * soft(0.1, 0.9, k)
        under = tone[rows, cols] * (1 - shade)
        fold = 1 + 0.10 * np.tanh(across * 40)
        leaf = 0.5 * (1 - strong + strong * (0.62 + 0.62 * np.clip(k, 0, 1))) * fold * light[i]
        tone[rows, cols] = under + (leaf - under) * cover


def sprig_picture(seed=4):
    rng = np.random.default_rng(seed)
    tone = np.full((SIZE, SIZE), 0.42)
    count, *look = TUFTS
    lay(tone, rng, rng.random((count, 2)) * SIZE, *look)
    # The larger leaves gather in clusters and leave the moss plain between them.
    count, *look = LEAVES
    spot = rng.random((count * 4, 2)) * SIZE
    crowd = waves(rng, *spot.T, 3, 7) + rng.normal(0, 0.25, len(spot))
    lay(tone, rng, spot[np.sort(np.argsort(-crowd)[:count])], *look)
    # Even out broad light and dark, so the repeat does not show on a long root.
    f = np.fft.rfft2(tone)
    fy, fx = np.fft.fftfreq(SIZE)[:, None] * SIZE, np.arange(SIZE // 2 + 1)[None]
    f *= np.where(np.hypot(fx, fy) < 3.5, 0.25, 1)
    f[0, 0] = tone.sum()
    tone = np.fft.irfft2(f, s=tone.shape)
    return np.clip(tone * MEAN / tone.mean(), 0.03, 1)
