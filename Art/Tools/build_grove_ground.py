"""Replace only the Phase 2A ground in a draft copy of the approved grove."""

import sys
from math import tau
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import GROVE, OTTIE, ROAD
from grove_forms import place, sphere
from grove_ground import (
    DRAFT,
    HILLS,
    LEAN,
    RIDGE,
    STEP,
    TILES,
    TINT,
    TRAIL,
    VERGE,
    bank_chart,
    border,
    tile_name,
    verge_name,
)
from grove_paint import palette, wash
from ottie_coat import mix, rgb, soft

# Dense at the rolled edge of the moss, wider steps behind the trunks.
BANK = np.r_[
    3,
    3.04,
    3.10,
    3.17,
    3.25,
    3.34,
    3.44,
    3.55,
    3.67,
    np.arange(3.78, 6, 0.11),
    np.arange(6, 9.6, 0.3),
    9.75,
    10,
]
SLOPE = np.r_[10, 10.25, 10.6, 11.2, 12, 13, 14, 15.25, 16.5:48.5:1.5]
PITCH = 0.125
TRACK = [0.84, 0.94, 0.98, 1, 1.02, 1.06, 1.16, 2, 2.6, 2.84, 2.96]
# Distance along the tile, distance from center, height and length of the swell.
# A positive X is camera left. Stagger the two sides around the landmark bases.
SWELLS = {
    "Glade": [(3, 6, 1.7, 3), (7, -7, 1.5, 4), (11, 6.8, 1.85, 3), (14, -5.8, 0.7, 2)],
    "Approach": [
        (2, -6.8, 1.25, 2),
        (7, 6.5, 2.3, 4),
        (11, -5.8, 1, 2.5),
        (14, 5.7, 0.7, 2),
    ],
    "Cathedral": [(4, -6.1, 1.6, 3), (8, 6, 1.7, 3), (13, -6.4, 2.0, 4)],
    "Daylight": [
        (3.5, 6.3, 2, 3),
        (7, -6.2, 1.8, 2.5),
        (11, 6.2, 1, 3),
        (14, -5.8, 1.35, 3),
    ],
    "Clearing": [
        (3, -6, 1.7, 2.6),
        (6, 5.8, 1.5, 2.7),
        (10, -6.8, 1.65, 4),
        (14, 7.4, 1, 4),
    ],
}


def end_profile(s):
    """Ease over the first and last few rows so adjoining normals match."""
    local = s % STEP
    d = np.minimum(local, STEP - local)
    t = d * soft(PITCH, 0.65, d)
    return np.where(local > STEP / 2, STEP - t, t) % STEP


def outer(x, s):
    """Let the long ridges change direction independently of the modular banks."""
    s = np.where(s >= 192 - PITCH, 192, s)
    side = np.sign(x)
    r = np.maximum(abs(x) - 10.25, 0)
    v = end_profile(s) * tau / STEP
    edge = 1.84 + 0.31 * np.cos(v + side) + 0.19 * np.sin(2 * v - 1.2 * side)
    valley = s + 6.7 * np.sin(0.073 * s - side) + r * 0.28
    turn = r + 3.1 * np.sin(0.15 * s + side) + 1.3 * np.sin(0.25 * s + 0.27 * r)
    near = (1.35 + 1.15 * np.sin(0.27 * valley + side)) * np.exp(
        -(((turn - 4.6) / 4.1) ** 2)
    )
    middle = (3.3 + 2.1 * np.sin(0.19 * s + side)) * np.exp(-(((turn - 14) / 6.8) ** 2))
    far = (8 + 3.4 * np.cos(valley * 0.13 - side)) * np.exp(-(((turn - 32) / 9.5) ** 2))
    depth = soft(0, 7, r)
    z = edge * (1 - depth) + depth * 1.15 + soft(0, 4, r) * (near + middle + far)
    light = 0.073 * np.sin(v + side + 0.9 * np.cos(v)) * (1 - depth)
    light += depth * (
        0.23 * np.sin(0.35 * valley - 0.69 * r) + 0.19 * np.cos(s * 0.23 + side)
    )
    meadow = mix(rgb("357756"), rgb("b3d354"), soft(0.08, 3.75, z) + light)
    hills = mix(rgb("267f83"), rgb("abd777"), soft(1.4, 9.7, z) + light)
    return z, mix(meadow, hills, soft(2, 23, r))


def cushions(r, s, side, name):
    """Overlapping round pads of moss. Return their height and the creases between."""
    rng = np.random.default_rng([list(SWELLS).index(name), 1 + int(side > 0)])
    dome = np.zeros_like(r)
    for row, across in enumerate(np.arange(3.40, 7.6, 0.56)):
        for along in np.arange(0.35 * (row % 2), STEP, 0.78):
            cx = across + rng.uniform(-0.17, 0.17)
            cs = along + rng.uniform(-0.24, 0.24)
            wide = rng.uniform(0.34, 0.60)
            long = wide * rng.uniform(1.0, 1.45)
            tall = rng.uniform(0.6, 1) * wide / 0.6
            d = ((r - cx) / wide) ** 2 + ((s - cs) / long) ** 2
            dome = np.maximum(dome, tall * np.sqrt(np.clip(1 - d, 0, 1)))
    fade = soft(PITCH, 0.9, np.minimum(s, STEP - s)) * soft(8.2, 6.6, r)
    return dome * fade, fade


def banks(x, s, name):
    """Roll up from the trail. Every module has the same transverse end profile."""
    side, r = np.sign(x), abs(x)
    # Hold the last segment level across each boundary. This matches the normals
    # there even if the mesh is duplicated, or the next tile is a different one.
    d = np.minimum(s, STEP - s)
    t = end_profile(s)
    ramp = soft(PITCH, 1.85, d)
    phase = (list(SWELLS).index(name) + 1) * 1.29 * side
    v = tau * t / STEP
    wave = np.sin(2 * v + 1.9 * side + r * 0.4)
    curl = np.sin(4 * v + side * 2.1 + r * 1.7)
    eddy = ramp * np.sin(1.13 * s + phase + np.sin(r * 2.2 + s * 0.47))
    z = 0.58 + 0.07 * wave + 0.06 * curl + 0.09 * eddy
    z += 0.37 * soft(4.1, 5.9, r) + 0.12 * np.cos(2.2 * r + 2.7 * side + v)
    z *= soft(3.04, 4.61 + 0.29 * eddy, r)
    # Lower, rounded cushions of different sizes at the shoulder.
    for i in range(8):
        center = (i + 0.47 + 0.31 * np.sin(phase + i * 7.5)) * STEP / 8
        radius = 0.63 + 0.15 * np.cos(phase + 5 * i)
        inset = 3.89 + 0.31 * np.sin(phase * 2 + i * 2)
        height = 0.36 + 0.16 * np.sin(i * 3.76 + phase)
        cross = (r - inset + 0.23 * (s - center)) / radius
        z += ramp * height * np.exp(-(cross**2 + ((s - center) / (1.57 * radius)) ** 2))
    # The broad shared mound carries across the join. The two big glade caps
    # also need a little extra soil under their tilted stem bases.
    z += 0.31 * np.exp(
        -(
            ((r - 3.98 - 0.13 * side) / 0.69) ** 2
            + (np.minimum(t, STEP - t) / 1.32) ** 2
        )
    )
    if name in {"Glade", "Clearing"}:
        at = 10.15 if name == "Glade" else 9.63
        z += ramp * 0.47 * np.exp(-(((x - 3.53) / 0.55) ** 2 + ((s - at) / 1.12) ** 2))
    # Leave a continuous shelf under the mushroom and bell stems.
    z = z * soft(3.04, 3.45, r) + soft(3.04, 3.55, r) * 0.08
    z = np.maximum(z, soft(3.42, 4.52, r) * 0.49)
    for at, across, height, length in SWELLS[name]:
        turn = 0.26 * (s - at) * np.cos(at)
        swell = ((x - across + turn) / 2.45) ** 2 + ((s - at) / length) ** 2
        z += ramp * 0.85 * height * np.exp(-swell) * soft(4.48, 6.55, r)
    pads, padded = np.zeros_like(r), np.zeros_like(r)
    for hand in (-1, 1):
        dome, fade = cushions(r, s, hand, name)
        pads, padded = (
            np.where(side == hand, dome, pads),
            np.where(side == hand, fade, padded),
        )
    z += 0.27 * pads * soft(3.02, 3.3, r)

    # Keep the sunlit crests at the opening and carry blue-green hollows back
    # out of the tunnel, especially under the last bells on camera right.
    shade = {
        "Glade": -0.47,
        "Approach": soft(6, 14, t) - 0.46,
        "Cathedral": 0.60,
        "Daylight": 0.54 - 0.34 * soft(10, 15, t),
        "Clearing": -0.47 + 0.95 * (side < 0) * soft(6, 1, t),
    }[name]
    pocket = wash(x / 24 + 0.03 * wave, t / STEP, 7, 5, 82)
    patch = wash(x / 24, t / STEP, 11, 7, 76 + list(SWELLS).index(name))
    feather = 1.63 + 0.78 * side * np.cos(r * 1.24 + s * 0.2) + 0.45 * wave
    brush = soft(PITCH, feather, d)
    edge = 0.35 + 0.16 * side * np.sin(1.4 * r + wave)
    cool = (1 - brush) * edge + brush * (0.47 + shade + 0.26 * patch)
    cool += 0.25 * pocket + 0.18 * eddy
    tuft = 0.06 * np.sin(7 * v + side + r * 1.9 + curl * 2)
    crown = 0.15 + 0.48 * z + 0.10 * curl + tuft + ramp * 0.24 * patch
    # Light catches the top of each pad. The creases fall back to deep green.
    crown += padded * (0.62 * pads - 0.27)
    cool += padded * (0.16 - 0.24 * pads)
    sunny = mix(rgb("3b7233"), rgb("c6dc4e"), crown)
    hollow = mix(rgb("16565a"), rgb("76c577"), crown)
    tone = mix(sunny, hollow, cool)
    # The banks meet the fixed, longer hills without T-junctions.
    outer_z, outer_color = outer(x, s)
    blend = soft(6.5 + 0.7 * wave, 9.75, r)
    return z * (1 - blend) + outer_z * blend, mix(tone, outer_color, blend), cool


def grid_mesh(name, x, s, z, tone, materials):
    """One continuous quad grid. UVs and paint separate at the earth/moss line."""
    rows, cols = z.shape
    points = np.stack((x, -s, z), axis=-1).reshape(-1, 3)
    start = np.arange(rows * cols).reshape(rows, cols)[:-1, :-1].ravel()
    faces = start[:, None] + [0, cols, cols + 1, 1]
    data = bpy.data.meshes.new(name)
    data.from_pydata(points.tolist(), [], faces.tolist())
    for material in materials:
        data.materials.append(material)
    data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    moss = (abs(points[faces, 0].mean(axis=1)) > 3) | (name == RIDGE)
    data.polygons.foreach_set("material_index", moss.astype(np.int32))
    loops = faces.ravel()
    uv = np.stack(bank_chart(x, -s, z), axis=-1).reshape(-1, 2)[loops]
    tint = tone.reshape(-1, 3)[loops]
    if not moss.all():
        soil = np.repeat(~moss, 4)
        xx, yy = points[loops[soil], :2].T
        uv[soil] = np.column_stack(((xx + 3) / 6, -yy / STEP))
        # Each tile has a different wash. The vertex colors also keep the
        # ruts visible in Solid mode without loading the packed paint. The bank's
        # own moss color carries inward under the broken border.
        turn = list(SWELLS).index(name) + 1
        glaze = np.sin(0.85 * xx + turn + 0.82 * yy) * np.sin(yy * np.pi / STEP) ** 2
        color = mix(rgb("c18f5a"), rgb("ecca92"), 0.58 + 0.42 * glaze)
        wear = np.exp(-(((abs(xx) - 1) / 0.066) ** 2))
        color = mix(color, rgb("83583a"), wear * 0.55)
        tint[soil] = mix(color, tint[soil], soft(2.45, 2.62, abs(xx)))
    chart = data.uv_layers.new(name="Ground UV")
    chart.uv.foreach_set("vector", uv.astype(np.float32).ravel())
    dye = data.color_attributes.new(name=TINT, type="BYTE_COLOR", domain="CORNER")
    rgba = np.column_stack((tint, np.ones(len(tint)))).astype(np.float32)
    dye.data.foreach_set("color_srgb", rgba.ravel())
    data.update()
    return data


def skyline(group, across, materials):
    """Close the horizon past the final section. No part rises on the track."""
    x, distance = np.meshgrid(
        np.r_[-SLOPE[:0:-1], -across[::-1], 0, across, SLOPE[1:]],
        np.r_[0, PITCH, 0.5:32.5:0.5],
    )
    bank, tint, _ = banks(x, np.zeros_like(x), "Glade")
    slope, hill = outer(x, np.full_like(x, 192))
    z = np.where(abs(x) <= 10, bank, slope)
    tone = np.where((abs(x) <= 10)[:, :, None], tint, hill)
    # The trail ends in a meadow. Taper the patch of bare earth beyond it.
    trail = abs(x) < 3
    soil = rgb("d9b47c") * np.ones((*x.shape, 1))
    tone = np.where(trail[:, :, None], mix(soil, tone, soft(2.3, 3, abs(x))), tone)
    roll = 5.2 + 2.8 * soft(3, 24, abs(x)) + 1.55 * np.sin(0.18 * x + 0.09 * distance)
    roll += 1.25 * np.cos(0.32 * x - 0.25 * distance) + 1.15 * np.sin(0.44 * distance)
    fade = soft(0.5, 18 + 4 * np.sin(x * 0.24), distance)
    crest = mix(rgb("5a9c78"), rgb("bedc68"), soft(4, 12, roll))
    z += (roll - z) * fade
    tone = mix(tone, crest, soft(0.5, 6, distance))
    data = grid_mesh(RIDGE, x, distance, z, tone, materials)
    place(group, RIDGE, (0, 192, 0), data)


def tufts(name, material):
    """Grass and a few stones along both borders of one section, as one mesh."""
    rng = np.random.default_rng(97 + list(SWELLS).index(name))
    points, faces, colors, normals = [], [], [], []

    def add(xyz, quads, tone, up):
        start = len(points)
        points.extend(xyz)
        faces.extend([tuple(i + start for i in f) for f in quads])
        colors.extend(tone)
        normals.extend(up)

    ball, shell = sphere(2)
    ball = np.array(ball)
    for side in (1, -1):
        s = 0.06
        while s < STEP - 0.05:
            # Dense drifts of grass with short gaps of bare moss between them.
            lush = 0.5 + 0.5 * np.sin(tau * 5 * s / STEP + 1.3 * side) * np.sin(
                tau * 3 * s / STEP + side
            )
            inward = rng.random() < 0.72
            r = border(side, s) + (
                rng.uniform(-0.02, 0.10) if inward else rng.uniform(0.10, 0.28)
            )
            root = np.array([[side * r]]), np.array([[s]])
            z, tone, cool = banks(*root, name)
            z, tone, cool = z[0, 0], tone[0, 0], np.clip(cool[0, 0], 0, 1)
            tip = mix(rgb("c9de58"), rgb("83cf86"), np.array(cool))
            base = tone * 0.85
            for _ in range(int(rng.integers(7, 11) + 5 * lush)):
                turn = rng.uniform(0, tau)
                foot = np.array([side * r, -s, z - 0.02]) + [
                    rng.normal(0, 0.036),
                    rng.normal(0, 0.034),
                    0,
                ]
                tall = rng.uniform(0.085, 0.165) * (0.75 + 0.5 * lush)
                # Higher on the bank, stay upright instead of hanging over the slope.
                lean = tall * rng.uniform(0.25, 0.85) * (1 if inward else 0.4)
                # Let the outer blades fall toward the light over the trail.
                out = np.array([np.cos(turn) - 0.45 * side, np.sin(turn), 0])
                out /= np.linalg.norm(out)
                wide = np.array([-out[1], out[0], 0]) * rng.uniform(0.0065, 0.0115)
                rows = [
                    foot + out * lean * k**1.9 + [0, 0, tall * (k - 0.24 * k**3)]
                    for k in (0, 0.4, 0.75, 1)
                ]
                blade = [
                    p + sign * wide * w
                    for p, w in zip(rows[:3], (0.8, 1, 0.68))
                    for sign in (-1, 1)
                ] + [rows[3]]
                hue = tip * rng.uniform(0.86, 1.08)
                shade = [
                    np.clip(base + (hue - base) * k, 0, 1)
                    for k in (0, 0, 0.5, 0.5, 0.86, 0.86, 1)
                ]
                # Light the blades with the ground so they read as soft turf.
                up = np.array([0, 0, 1]) + 0.35 * out
                add(
                    blade,
                    [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)],
                    shade,
                    [up / np.linalg.norm(up)] * 7,
                )
            s += rng.uniform(0.036, 0.070) + 0.035 * (1 - lush)
        for _ in range(11):
            s, size = rng.uniform(0.2, STEP - 0.2), rng.uniform(0.022, 0.05)
            r = border(side, s) + rng.uniform(0.02, 0.16)
            z = banks(np.array([[side * r]]), np.array([[s]]), name)[0][0, 0]
            shape = size * np.array(
                [rng.uniform(0.8, 1.2), rng.uniform(0.9, 1.35), rng.uniform(0.5, 0.72)]
            )
            bumps = 1 + 0.10 * np.sin(
                ball @ rng.normal(0, 2.6, 3) + rng.uniform(0, tau)
            )
            stone = ball * bumps[:, None] * shape
            tone = rgb(rng.choice(["d8bd94", "bb9a78", "ab9180", "e6d3b0"]))
            shade = tone * (0.80 + 0.20 * soft(-0.4, 0.8, ball[:, 2]))[:, None]
            up = ball / shape
            up /= np.linalg.norm(up, axis=1)[:, None]
            add(stone + [side * r, -s, z + 0.25 * shape[2]], shell, shade, up)
    points = np.array(points)
    # Never let a blade reach the space Ottie runs through.
    points[:, 0] = np.sign(points[:, 0]) * np.maximum(abs(points[:, 0]), LEAN + 0.02)
    data = bpy.data.meshes.new(f"{name} verge")
    data.from_pydata(points.tolist(), [], faces)
    data.materials.append(material)
    data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    dye = data.color_attributes.new(name=TINT, type="BYTE_COLOR", domain="POINT")
    rgba = np.column_stack((colors, np.ones(len(colors)))).astype(np.float32)
    dye.data.foreach_set("color_srgb", rgba.ravel())
    data.update()
    data.normals_split_custom_set_from_vertices(np.array(normals).tolist())
    return data


def verge(scene, material):
    """Keep the grass apart from the ground so it can be thinned or swapped."""
    group = bpy.data.collections.new(VERGE)
    scene.collection.children.link(group)
    meshes = {name: tufts(name, material) for name in SWELLS}
    for start, name in TILES.items():
        place(group, verge_name(start), (0, start, 0), meshes[name])


def landscape(group):
    *materials, blades = palette()
    verge(bpy.context.scene, blades)
    across = np.r_[TRACK, BANK]
    x, s = np.meshgrid(
        np.r_[-across[::-1], 0, across], np.arange(0, STEP + PITCH, PITCH)
    )
    originals = {}
    for start, name in TILES.items():
        if name in originals:
            obj = originals[name].copy()
            group.objects.link(obj)
            obj.name = tile_name(start)
            obj.location.y = -start
            continue
        z, tone, _ = banks(x, s, name)
        data = grid_mesh(name, x, s, z, tone, materials)
        obj = place(group, tile_name(start), (0, start, 0), data)
        originals[name] = obj
        obj["Length (m)"] = STEP
        obj["Join (local XYZ)"] = (0, -STEP, 0)
        for label, mask in [
            ("Start", s == 0),
            ("End", s == STEP),
            ("Trail", abs(x) <= 3),
        ]:
            obj.vertex_groups.new(name=label).add(
                np.flatnonzero(mask).tolist(), 1, "REPLACE"
            )
    for side, label in [(1, "Left"), (-1, "Right")]:
        x, s = np.meshgrid(
            side * SLOPE[::side],
            np.arange(min(TILES), max(TILES) + STEP + PITCH, PITCH),
        )
        z, tone = outer(x, s)
        name = f"{HILLS} | {label}"
        # Put both long slopes' origins at the skyline joint. Small local
        # coordinates here keep Blender's computed normals in agreement.
        data = grid_mesh(name, x, s - 192, z, tone, materials)
        place(group, name, (0, 192, 0), data)
    skyline(group, across, materials)


def build():
    scene = bpy.context.scene
    if (
        not bpy.app.background
        or not bpy.data.filepath
        or scene.name != "Grove | Phase 2A"
    ):
        raise ValueError("Open the approved 2A grove in a fresh background session.")
    # A clean rebuild can start from a temporary copy of 2A with a symlink to
    # the approved character. Keep the saved draft independent of that copy.
    (library,) = bpy.data.libraries
    if (
        library.is_missing
        or Path(bpy.path.abspath(library.filepath)).resolve() != OTTIE
    ):
        raise ValueError("Expected the neutral Ottie collection from Art/Characters.")
    library.filepath = bpy.path.relpath(str(OTTIE))
    group = bpy.data.collections[TRAIL]
    for obj in list(scene.objects):
        if obj.name.startswith("Bank | ") or obj.name in {
            ROAD,
            "Undergrowth",
            "Last shaded banks",
            "Distant clearing",
        }:
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(data)
    for name in ("Honey", "Divider"):
        bpy.data.materials.remove(bpy.data.materials[name])
    DRAFT.parent.mkdir(parents=True, exist_ok=True)
    landscape(group)
    for image in bpy.data.images:
        if not image.library and image.packed_file:
            target = GROVE.parent / "Paint" / Path(image.filepath).name
            # The PNG is already packed. Repoint its unpack location without
            # asking Blender to reload the deleted scratch file.
            image.filepath_raw = bpy.path.relpath(str(target))
            image.packed_files[0].filepath = "//Paint/" + target.name
    for screen in ("Layout", "Animation"):
        for area in bpy.data.screens[screen].areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.color_type = "VERTEX"
    scene.name = "Grove | Phase 2B"
    scene["Ground"] = "16 m pieces. Origin at entry, next origin at local (0, -16, 0)."
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DRAFT), compress=True, relative_remap=True)


if __name__ == "__main__":
    build()
