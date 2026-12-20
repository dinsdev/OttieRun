"""Paint Ottie's coat in the model's UV charts.

The grayscale image supplies small groups of hairs. The comb direction,
color boundaries and broad variation live here in the character's own
coordinates. Blender and the portable preview use the same baked maps.
"""

import struct
import zlib
from math import tau
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SWATCH = ROOT / "Art" / "Textures" / "Ottie" / "Coat-grain.png"
WORK = ROOT / ".work"


def rgb(h):
    return np.frombuffer(bytes.fromhex(h), dtype=np.uint8).astype(np.float32) / 255


def mix(a, b, k):
    return a + (b - a) * np.clip(k, 0, 1)[..., None]


def soft(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grid(w, h):
    return np.meshgrid(
        (np.arange(w, dtype=np.float32) + 0.5) / w,
        (np.arange(h, dtype=np.float32) + 0.5) / h,
    )


def packed_image(name, pixels, *, data=False):
    """Store exactly the colors supplied, independent of the render view transform."""
    h, w = pixels.shape[:2]
    rows = np.zeros((h, w * 3 + 1), dtype=np.uint8)
    rows[:, 1:] = (
        np.clip(pixels[::-1] * 255 + 0.5, 0, 255).astype(np.uint8).reshape(h, -1)
    )

    def chunk(tag, content):
        return (
            struct.pack(">I", len(content))
            + tag
            + content
            + struct.pack(">I", zlib.crc32(tag + content))
        )

    path = WORK / (name.replace(" ", "_") + ".png")
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">2I5B", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows.tobytes(), 4))
        + chunk(b"IEND", b"")
    )
    img = bpy.data.images.load(str(path))
    img.name = name
    if data:
        img.colorspace_settings.name = "Non-Color"
    img.pack()
    img.filepath = "//Paint/" + path.name
    path.unlink()
    return img


class Pelt:
    """Sample the image as a relief pattern with overlapping repeats."""

    def __init__(self):
        texture = bpy.data.images.load(str(SWATCH))
        texture.colorspace_settings.name = "Non-Color"
        w, h = texture.size
        values = np.empty((h, w, 4), np.float32)
        texture.pixels.foreach_get(values.ravel())
        bpy.data.images.remove(texture)
        field = values[:, :, 0]
        # Overlap the edges in both chart directions so repeats have no hard line.
        for _ in range(2):
            pad = field.shape[0] // 12
            blend = soft(0, 1, np.arange(pad, dtype=np.float32) / pad)[:, None]
            field[:pad] = field[-pad:] * (1 - blend) + field[:pad] * blend
            field = field[:-pad].T
        self.pattern = (field - field.mean()) / field.std()

    def sample(self, u, v):
        h, w = self.pattern.shape
        x = (u % 1) * w
        y = (v % 1) * h
        a = x.astype(np.int32) % w
        b = y.astype(np.int32) % h
        fx = x - np.floor(x)
        fy = y - np.floor(y)
        c = (a + 1) % w
        d = (b + 1) % h
        return (1 - fy) * (
            (1 - fx) * self.pattern[b, a] + fx * self.pattern[b, c]
        ) + fy * ((1 - fx) * self.pattern[d, a] + fx * self.pattern[d, c])

    def grain(self, u, v, phase=0.0):
        # Break up parallel brushes at both lock and individual hair scales.
        s = (
            u
            + 0.008 * np.sin(u * 16 + v * 14 + phase)
            + 0.003 * np.cos(u * 31 - v * 39)
        )
        t = v + 0.018 * np.sin(21 * u + v * 7 + phase)
        return (
            self.sample(s + phase, t) * 0.84
            + self.sample(s * 0.47 + 0.71, t * 0.6 + 0.22) * 0.43
            + self.sample(s * 1.81 + 0.37, t * 1.68 - 0.18) * 0.22
        )

    @staticmethod
    def bake(name, base, grain, strength=0.095, relief=0.24):
        tone = base * (1 + np.clip(grain, -2.85, 2.85)[..., None] * strength)
        # Tangent space normals follow the same fibers as the albedo. A short
        # cross filter keeps the thinnest strokes stable at grazing angles.
        relief_map = 0.66 * grain + 0.17 * (
            np.roll(grain, 1, 0) + np.roll(grain, -1, 0)
        )
        dy, dx = np.gradient(relief_map)
        norm = np.stack((-relief * dx, -relief * dy, np.ones_like(dx)), axis=-1)
        norm /= np.linalg.norm(norm, axis=-1, keepdims=True)
        return (
            packed_image(name, tone),
            packed_image(name + " normal", 0.5 + 0.5 * norm, data=True),
        )

    def face(self, sections):
        u, v = grid(2048, 1024)
        a = (u - 0.5) * tau / 0.98
        z = np.interp(
            v, np.linspace(0.04, 0.96, len(sections)), np.array(sections)[:, 0]
        ).astype(np.float32)
        # Fan out from the muzzle, sweep up the forehead, converge under the nape.
        fan = soft(306, 395, z) * soft(468, 407, z)
        direction = a - 0.22 * np.sin(2 * a) * fan + 0.095 * np.sin(a) * (z - 415) / 145
        sweep = 0.10 * np.sin(6 * a + z * 0.025) + 0.032 * np.sin(11 * a + z * 0.09)
        grain = self.grain(
            (direction + 0.23 * sweep) * 2.6 / tau,
            z / 355 + 0.046 * np.cos(2 * a),
            0.58,
        )
        boundary = (
            358 + 49 * np.cos(a) + 13 * np.cos(2 * a) - 24 * np.exp(-a * a / 0.056)
        )
        boundary += 8 * np.cos(a * 3) + 2 * np.sin(a * 11) + grain * 1.8
        back = soft(1.33, 2.37, abs(a))
        boundary += back * (55 - 16 * np.exp(-(((np.pi - abs(a)) / 0.29) ** 2)))
        base = mix(
            rgb("693a28"),
            rgb("a8623d"),
            0.08 + 0.61 * soft(387, 560, z) + 0.23 * np.cos(a) + sweep,
        )
        cream = mix(
            rgb("a46040"),
            rgb("eaab74"),
            0.54 + 0.24 * np.cos(a) + 0.05 * np.cos(z * 0.108) + sweep,
        )
        base = mix(base, cream, soft(boundary + 20, boundary - 19, z))
        mask = np.exp(-(((abs(a) - 0.47) / 0.41) ** 2) - ((z - 443) / 36) ** 2)
        base = mix(base, rgb("583025"), mask * 0.58)
        # A lighter crescent frames the lower half of each eye.
        orbital = np.exp(-(((abs(a) - 0.45) / 0.40) ** 4) - ((z - 403) / 19) ** 2)
        base = mix(base, rgb("e6a37d"), orbital * 0.72)
        grain *= 1 - 0.69 * mask
        return self.bake("Face and bib", base, grain, 0.076, 0.21)

    def body(self, trunk):
        size = 2048
        canvas = np.zeros((size, size, 3), np.float32) + rgb("723d28")
        grain = np.zeros((size, size), np.float32)

        def paint(box, fn):
            a, b, c, d = [round(k * size) for k in box]
            u, v = grid(c - a, d - b)
            base, touch = fn(u, v)
            pad = ((18, 18), (14, 14))
            canvas[b - 18 : d + 18, a - 14 : c + 14] = np.pad(
                base, (*pad, (0, 0)), mode="edge"
            )
            grain[b - 18 : d + 18, a - 14 : c + 14] = np.pad(touch, pad, mode="edge")

        def chest(u, v):
            z = np.interp(
                v, np.linspace(0, 1, len(trunk)), np.array(trunk)[:, 0]
            ).astype(np.float32)
            a = (u - 0.5) * tau
            width = np.interp(
                z,
                [85, 108, 135, 179, 238, 296, 340],
                [0.22, 0.43, 0.60, 0.63, 0.65, 0.66, 0.76],
            ).astype(np.float32)
            # Along the spine the two halves form a subtle herringbone.
            flow = (
                a
                + 0.27 * np.sin(2 * a) * (z - 190) / 145
                + 0.022 * np.sin(5 * a + 0.044 * z)
            )
            texture = self.grain(2 * flow / tau, z / 363 - 0.06 * np.cos(a), 0.38)
            ridge = 0.044 * np.sin(z * 0.082 - 7 * np.cos(a))
            # Overlapping locks form a soft chevron on the shoulder blades.
            along = (np.pi - abs(a)) * 68
            fans = np.zeros_like(a)
            for i, top in enumerate((322, 281, 247, 212, 181)):
                phase = along + 0.53 * (z - top)
                line = (z - top) * 0.066 + along * 0.045
                group = np.exp(-((phase / (24 + 4 * (i % 2))) ** 2))
                fans += group * (0.23 * np.cos(line) - 0.13 * np.cos(line * 2))
            ridge += fans * soft(132, 182, z)
            coat = mix(
                rgb("502d25"),
                rgb("945139"),
                0.28
                + 0.23 * np.cos(a)
                - 0.14 * np.cos(2 * a)
                + 0.20 * soft(310, 130, z)
                + ridge,
            )
            angle = abs(a) + 0.013 * np.sin(z * 0.07 + 2 * a) + texture * 0.014
            bib = mix(
                rgb("bd754d"),
                rgb("ffbf86"),
                0.91 - angle * 0.81 + 0.08 * np.sin(z * 0.04) + ridge + texture * 0.05,
            )
            return mix(coat, bib, soft(width + 0.18, width - 0.2, angle)), texture

        def leg(u, v):
            fur = mix(
                rgb("623125"), rgb("82412b"), 0.35 + 0.24 * np.cos((u - 0.04) * tau)
            )
            grain = self.grain(0.76 * u, -v * 0.47, 0.31)
            return mix(fur, rgb("562d21"), soft(0.09, 0.39, v)), grain * soft(
                0.7, 0.21, v
            ) * 0.85

        def arm(u, v):
            fur = mix(rgb("562e23"), rgb("874734"), 0.44 + 0.14 * np.sin(tau * u))
            grain = self.grain(0.52 * u + 0.024 * np.sin(6 * v), -0.53 * v, 0.13)
            return mix(fur, rgb("562c1f"), soft(0.4, 0.69, v)), grain * (
                1 - 0.66 * soft(0.48, 0.79, v)
            )

        def tail(u, v):
            fur = mix(
                rgb("502f25"), rgb("754331"), 0.22 + 0.10 * np.sin(tau * u) + 0.62 * v
            )
            grain = self.grain(u + 0.023 * np.sin(12 * v + tau * u), -v * 1.07, 0.25)
            return fur, grain

        paint((0.02, 0.55, 0.98, 0.966), chest)
        paint((0.02, 0.04, 0.45, 0.48), tail)
        for off in (0, 0.24):
            paint((0.48 + off, 0.04, 0.70 + off, 0.22), leg)
            paint((0.48 + off, 0.29, 0.70 + off, 0.48), arm)

        def join(box, us, vs):
            # Crossfade the first rings of each branch with the exact edge
            # colors on the trunk, including the light bib at the leg opening.
            x0, y0, x1, _ = [round(p * size) for p in box]
            u = np.linspace(0, 1, x1 - x0)
            a = np.interp(u, np.linspace(0, 1, len(us)), us)
            b = np.interp(u, np.linspace(0, 1, len(vs)), vs)
            source = (
                np.round(size * (0.55 + 0.416 * b)).astype(int),
                np.round(size * (0.02 + 0.96 * ((a + 0.5) % 1))).astype(int),
            )
            for array in [canvas, grain]:
                edge = array[source]
                for row in range(-18, 60):
                    t = soft(0, 60, row)
                    line = array[row + y0, x0:x1]
                    line[:] = edge * (1 - t) + line * t

        for off in (0, 0.24):
            join(
                (0.48 + off, 0.04, 0.70 + off, 0.22),
                np.r_[np.arange(17) / 32, np.linspace(0.5, 0, 9)[1:]],
                [0, 0],
            )
            join(
                (0.48 + off, 0.29, 0.70 + off, 0.48),
                np.array([6, 10, 10, 6, 6]) / 32,
                np.array([9, 9, 13, 13, 9]) / 16,
            )
        join(
            (0.02, 0.04, 0.45, 0.48),
            np.array([14, 18, 18, 14, 14]) / 32,
            np.array([1, 1, 5, 5, 1]) / 16,
        )
        return self.bake("River coat", canvas, grain, 0.08, 0.23)

    def accent(self, kind, base):
        # For swept locks, V runs from root to tip. Keep the darker root
        # and lighter outer edges even in viewers with simple lighting.
        u, v = grid(512, 512)
        t = (u - 0.01) / 0.98
        along = (v - 0.04) / 0.92
        if kind == "ears":
            tone = mix(
                mix(rgb("552719"), rgb("a65932"), soft(0.13, 0.39, v)),
                rgb("703a27"),
                soft(0.47, 0.93, v),
            )
            grain = self.grain(t * 0.61, -v * 0.44, 0.76)
        elif kind == "muzzle":
            tone = base * (0.93 + 0.07 * np.sin(v * np.pi))[..., None]
            grain = self.grain(t * 0.56, v * 0.43, 0.83)
        elif kind == "toes":
            tone = base * (0.88 + 0.12 * v)[..., None]
            grain = self.grain(u * 0.45, v * 0.25, 0.4)
        else:
            seed = {"brows": 0.71, "cheeks": 0.16, "nape": 0.35, "crown": 0.48}[kind]
            size = {"brows": 0.36, "cheeks": 0.64, "nape": 0.52, "crown": 0.53}[kind]
            grain = self.grain(
                t * size + 0.02 * np.sin(7 * along + tau * t), -along * 0.5, seed
            )
            brightness = (
                0.85
                + 0.2 * soft(0.05, 0.69, along)
                + 0.04 * np.cos(t * tau * 4 - 3 * along)
            )
            tone = base * brightness[..., None]
        gentle = kind in ("toes", "muzzle")
        return self.bake(
            kind.title() + " " + "".join(f"{int(i * 255 + 0.5):02x}" for i in base),
            tone,
            grain,
            0.042 if gentle else 0.074,
            0.21,
        )
