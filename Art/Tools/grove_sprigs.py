"""Paint the moss picture that lies under the grove's real sprigs.

The film grows up to 12,500 sprigs on one root. The phone draws the ones that show most,
and this picture fills the space between them with the same small folded leaves, dark
where one covers another. It repeats, and pack_grove_game.py writes it as Moss.png.
"""

import numpy as np

SIZE, COUNT = 1024, 4200
# Leaf length and half width as in the film's sprigs, as shares of the picture.
LONG, WIDE = 0.060, 0.26
# Average brightness. The shaders double the picture, so this leaves the light alone.
MEAN = 0.48


def soft(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def sprig_picture(seed=4):
    rng = np.random.default_rng(seed)
    tone = np.full((SIZE, SIZE), 0.06)
    # Deep leaves first. Each one that lies higher is lighter and shades the ones below.
    depth = (np.arange(COUNT) + 0.5) / COUNT
    # Leaves near each other point much the same way, as if combed.
    spot = rng.random((COUNT, 2)) * SIZE
    waves = rng.uniform(0, 2 * np.pi, 4)
    x, y = (spot / SIZE * 2 * np.pi).T
    lay = 1.1 * np.sin(x + waves[0] + np.cos(y + waves[1])) + 0.9 * np.sin(2 * y - x + waves[2])
    turn = lay + rng.normal(0, 0.75, COUNT)
    size = LONG * SIZE * rng.uniform(0.72, 1.3, COUNT)
    light = rng.uniform(0.84, 1.16, COUNT)
    for i in range(COUNT):
        reach = int(size[i] * 1.1) + 3
        cx, cy = np.floor(spot[i]).astype(int)
        gx, gy = np.meshgrid(np.arange(-reach, reach + 1), np.arange(-reach, reach + 1))
        px, py = gx + cx - spot[i, 0], gy + cy - spot[i, 1]
        c, s = np.cos(turn[i]), np.sin(turn[i])
        k = (px * c + py * s) / size[i] + 0.5
        across = (-px * s + py * c) / size[i]
        half = WIDE * np.interp(k, (0, 0.18, 0.5, 0.8, 1), (0.35, 0.86, 1, 0.55, 0.0))
        edge = np.minimum((half - abs(across)) * size[i], np.minimum(k, 1 - k) * size[i])
        cover = np.clip(edge + 0.5, 0, 1)
        shade = 0.5 * depth[i] * soft(-9, 2, edge)
        rows, cols = (gy + cy) % SIZE, (gx + cx) % SIZE
        under = tone[rows, cols] * (1 - shade)
        # Dark at the stalk, bright at the tip, with one side of the fold turned to the sun.
        fold = 1 + 0.17 * np.tanh(across * 40)
        leaf = (0.16 + 0.84 * depth[i] ** 1.5) * (0.40 + 0.75 * np.clip(k, 0, 1) ** 0.8)
        tone[rows, cols] = under + (leaf * fold * light[i] - under) * cover
    # Even out broad light and dark, so the repeat does not show on a long root.
    f = np.fft.rfft2(tone)
    fy, fx = np.fft.fftfreq(SIZE)[:, None] * SIZE, np.arange(SIZE // 2 + 1)[None]
    f *= np.where(np.hypot(fx, fy) < 3.5, 0.25, 1)
    f[0, 0] = tone.sum()
    tone = np.fft.irfft2(f, s=tone.shape)
    return np.clip(tone * MEAN / tone.mean(), 0.03, 1)
