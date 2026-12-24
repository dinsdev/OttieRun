"""Paint the leaf shade that lies on the trail under "Tap to run".

    uv run --no-project --python 3.12 --with-requirements Art/Tools/ui-requirements.txt Art/Tools/build_opening_shade.py

It is the shade of a branch above the camera, with soft flecks of sun between the leaves. The
picture holds what is left of the light, so the game multiplies the trail by it. It covers 6 m
across and 4 m along, and its lower edge is 0 m, by Ottie's feet.
"""

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

OUT = Path(__file__).resolve().parents[2] / "Game/Assets/UI/Art/shade-ground.png"
DOT = 128  # Pixels in a meter
WIDE, LONG = 6, 4
# What the shade leaves of red, green and blue. It keeps the soil golden, as in the approved picture.
SHADE = np.array([0.41, 0.30, 0.18])
# Where the words lie, how far around them the sun flecks fade, and how much of a fleck stays.
WORDS, REACH, FAINT = (0.56, 1.25), (0.75, 0.36), 0.12


def soft(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def main():
    rng = np.random.default_rng(2)
    z, x = (np.mgrid[0 : LONG * DOT, 0 : WIDE * DOT] + 0.5) / DOT
    x = x - WIDE / 2

    def noise(size):
        cloud = gaussian_filter(rng.standard_normal(z.shape), size * DOT, mode="wrap")
        return cloud / cloud.std()

    # Gaps between leaves, in loose groups between branches.
    gaps = 0.75 * noise(0.04) + 0.55 * noise(0.07) + 0.18 * noise(0.30)
    gaps /= gaps.std()
    edge = 0.12 * noise(0.4)
    inside = soft(z + edge, 0.0, 0.9) * soft(z + edge, 3.7, 2.4) * soft(np.abs(x) + edge, 2.9, 2.1)
    # Toward the edge the gaps open until there is only sun.
    sun = soft(gaps, *(3.0 * inside - 2.9 + s for s in (0.0, 1.5)))
    sun = gaussian_filter(sun, (0.016 * DOT, 0.024 * DOT))
    near = np.exp(-((((x - WORDS[0]) / REACH[0]) ** 2 + ((z - WORDS[1]) / REACH[1]) ** 2) ** 2))
    sun *= 1 - near * (1 - FAINT)
    left = sun[..., None] + (1 - sun[..., None]) * SHADE
    shown = np.where(left <= 0.0031308, 12.92 * left, 1.055 * left ** (1 / 2.4) - 0.055)
    pixels = np.clip(np.round(shown * 255 + rng.uniform(-0.5, 0.5, shown.shape)), 0, 255).astype(np.uint8)
    # The edges stay clean, so no line shows where the picture ends.
    pixels[[0, -1]] = pixels[:, [0, -1]] = 255
    Image.fromarray(pixels[::-1]).save(OUT, optimize=True)
    print(f"{OUT.name} {pixels.shape[1]} x {pixels.shape[0]}, darkest {pixels.min(axis=(0, 1))}")


if __name__ == "__main__":
    main()
