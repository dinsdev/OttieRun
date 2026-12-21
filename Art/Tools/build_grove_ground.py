"""Replace only the Phase 2A ground in a draft copy of the approved grove."""

import sys
from math import tau
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import GROVE, OTTIE, ROAD
from grove_forms import place
from grove_ground import DRAFT, HILLS, RIDGE, STEP, TILES, TINT, TRAIL, tile_name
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
    np.arange(3.8, 5.9, 0.15),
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
    lip = 3.11 + 0.073 * wave + 0.08 * curl + 0.08 * eddy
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
    tuft = 0.08 * np.sin(7 * v + side + r * 4.5 + curl * 2)
    fleck = 0.066 * np.sin(13 * v - r * 7 + 2 * eddy)
    crown = 0.15 + 0.48 * z + 0.10 * curl + tuft + fleck + ramp * 0.24 * patch
    sunny = mix(rgb("386d36"), rgb("c2df4b"), crown)
    hollow = mix(rgb("14545a"), rgb("74c975"), crown)
    tone = mix(sunny, hollow, cool)
    toe = soft(3, np.maximum(3.04, lip + 0.04 + 0.61 * fleck), r)
    tone = mix(rgb("a55432"), tone, toe)
    # The banks meet the fixed, longer hills without T-junctions.
    outer_z, outer_color = outer(x, s)
    blend = soft(6.5 + 0.7 * wave, 9.75, r)
    return z * (1 - blend) + outer_z * blend, mix(tone, outer_color, blend)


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
    uv = np.stack((x / 4, s / 4), axis=-1).reshape(-1, 2)[loops]
    tint = tone.reshape(-1, 3)[loops]
    if not moss.all():
        soil = np.repeat(~moss, 4)
        xx, yy = points[loops[soil], :2].T
        uv[soil] = np.column_stack(((xx + 3) / 6, -yy / STEP))
        # Each tile has a different wash. The vertex colors also keep the
        # seams visible in Solid mode without loading the packed paint.
        turn = list(SWELLS).index(name) + 1
        glaze = np.sin(0.85 * xx + turn + 0.82 * yy) * np.sin(yy * np.pi / STEP) ** 2
        color = mix(rgb("da813e"), rgb("ffbb51"), 0.58 + 0.42 * glaze)
        wear = np.exp(-(((abs(xx) - 1) / 0.066) ** 2))
        tint[soil] = mix(color, rgb("83462b"), wear * 0.51 + soft(2.54, 3, abs(xx)))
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
    bank, tint = banks(x, np.zeros_like(x), "Glade")
    slope, hill = outer(x, np.full_like(x, 192))
    z = np.where(abs(x) <= 10, bank, slope)
    tone = np.where((abs(x) <= 10)[:, :, None], tint, hill)
    # The trail ends in a meadow. Taper the patch of bare earth beyond it.
    trail = abs(x) < 3
    tone[trail] = mix(rgb("e2af60"), rgb("83462b"), soft(2.3, 3, abs(x[trail])))
    roll = 5.2 + 2.8 * soft(3, 24, abs(x)) + 1.55 * np.sin(0.18 * x + 0.09 * distance)
    roll += 1.25 * np.cos(0.32 * x - 0.25 * distance) + 1.15 * np.sin(0.44 * distance)
    fade = soft(0.5, 18 + 4 * np.sin(x * 0.24), distance)
    crest = mix(rgb("5a9c78"), rgb("bedc68"), soft(4, 12, roll))
    z += (roll - z) * fade
    tone = mix(tone, crest, soft(0.5, 6, distance))
    data = grid_mesh(RIDGE, x, distance, z, tone, materials)
    place(group, RIDGE, (0, 192, 0), data)


def landscape(group):
    materials = palette()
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
        z, tone = banks(x, s, name)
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
