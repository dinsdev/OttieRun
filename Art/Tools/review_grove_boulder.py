"""Set the boulder beside its approved picture, and redraw the game file to prove it.

B=/Applications/Blender.app/Contents/MacOS/Blender
$B --factory-startup -b .work/grove-10/Grove.blend --python-exit-code 1 -P Art/Tools/review_grove_boulder.py -- film
$B --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/review_grove_boulder.py -- game

`film` turns the boulder of the open file by quarters, first in a light like the picture's,
then in the grove's own light, with the sun behind it. `game` reads the three levels back from
.work/grove-10/Boulder.grove and lights them with ball-light.json, as the game does. The sheets
land in .work/grove-10. Nothing is saved.
"""

import json
import struct
import sys
from math import pi, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boulder_assets import R, grain
from export_boulder_game import SUN, WORK, basis, matte
from forest_forms import unit
from grove import ROOT
from grove_obstacles import BOULDER
from pack_grove_game import develop, display, png
from render_grove import cycles

PICTURE = ROOT / "Art/Concept/Boulder/05-fieldstone-v2.png"
SIZE = 560
# The left ball of the picture, in pixels from the top left, with the same air around it.
CROP = (52, 282, 430)
TURNS = (0, 90, 180, 270)
SAGE = (0.355, 0.40, 0.335, 1)


def load(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    w, h = image.size
    flat = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(flat)
    bpy.data.images.remove(image)
    return flat.reshape(h, w, 4)[::-1, :, :3]


def scaled(value, size):
    """A square picture at another size, by area of nearby pixels."""
    at = (np.arange(size) + 0.5) / size * len(value) - 0.5
    low = np.clip(np.floor(at).astype(int), 0, len(value) - 2)
    t = np.clip(at - low, 0, 1)
    rows = value[low] * (1 - t)[:, None, None] + value[low + 1] * t[:, None, None]
    return rows[:, low] * (1 - t)[None, :, None] + rows[:, low + 1] * t[None, :, None]


def approved():
    x, y, wide = CROP
    return scaled(load(PICTURE)[y : y + wide, x : x + wide], SIZE)


def rolled(turn, aside=0):
    middle = Vector((0, 0, R))
    way = Matrix.Rotation(radians(aside), 4, "Z") @ Matrix.Rotation(
        -radians(turn), 4, "X"
    )
    return Matrix.Translation(middle) @ way @ Matrix.Translation(-middle)


def camera(scene):
    eye = bpy.data.objects.new("Review", bpy.data.cameras.new("Review"))
    scene.collection.objects.link(eye)
    eye.location, eye.rotation_euler = (0, 12, R + 0.02), (pi / 2, 0, pi)
    # The picture's ball fills 0.92 of the crop.
    eye.data.type, eye.data.ortho_scale = "ORTHO", 2 * R * CROP[2] / 395.4
    scene.camera = eye
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    return eye


def film(scene):
    ob = bpy.data.objects[BOULDER].copy()
    for other in scene.objects:
        other.hide_render = not (other.type == "LIGHT" and other.data.type == "SUN")
    scene.collection.objects.link(ob)
    eye = camera(scene)
    eye.location.y = 7
    # The floor lifts the light as the picture's does. The wall only fills the frame.
    floor, wall = (
        [(-40, 40, 0), (-40, -40, 0), (40, -40, 0), (40, 40, 0)],
        [(-9, -2.2, -9), (9, -2.2, -9), (9, -2.2, 9), (-9, -2.2, 9)],
    )
    for name, points in (("Floor", floor), ("Wall", wall)):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points, [], [(0, 1, 2, 3)])
        mesh.materials.append(matte(name, SAGE))
        plane = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(plane)
        if name == "Wall":
            shine = mesh.materials[0].node_tree.nodes["Principled BSDF"]
            shine.inputs["Base Color"].default_value = (0, 0, 0, 1)
            shine.inputs["Emission Color"].default_value = SAGE
            shine.inputs["Emission Strength"].default_value = 1
            for ray in ("diffuse", "glossy", "transmission", "shadow"):
                setattr(plane, f"visible_{ray}", False)
    cycles(scene)
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    sun = next(o for o in scene.objects if o.type == "LIGHT" and not o.hide_render)
    home = sun.matrix_world.copy()
    power, shade, wide = sun.data.energy, sun.data.color[:], sun.data.angle
    rows = []
    for light in ("picture", "grove"):
        turn = Vector((0.62, 0.62, 0.95)).to_track_quat("Z", "Y").to_matrix().to_4x4()
        sun.matrix_world = turn if light == "picture" else home
        # The picture has soft, white daylight and no film grade.
        sun.data.energy, sun.data.color = (
            (0.30 * power, (1, 1, 1)) if light == "picture" else (power, shade)
        )
        sun.data.angle = 0.3 if light == "picture" else wide
        scene.render.use_compositing = light == "grove"
        row = [approved()]
        for angle in TURNS:
            ob.matrix_world = rolled(angle)
            path = WORK / f"film-{light}-{angle}.png"
            scene.render.filepath = str(path)
            scene.render.image_settings.file_format = "PNG"
            bpy.ops.render.render(write_still=True)
            row.append(load(path))
        rows.append(np.concatenate(row, axis=1))
    png(WORK / "film-sheet.png", np.round(np.concatenate(rows) * 255))
    png(WORK / "film-front.png", np.round(rows[0][:, : 2 * SIZE] * 255))


def unpack(path):
    """Each level straight from the bytes: place, paint, normal, chart, own light and faces."""
    raw = path.read_bytes()
    if raw[:4] != b"GROV":
        raise ValueError("Not a grove file")
    (long,) = struct.unpack("<I", raw[4:8])
    info, blob = json.loads(raw[8 : 8 + long]), raw[8 + long :]
    kind = [
        ("place", "<f4", 3),
        ("sun", "u1", 4),
        ("sky", "u1", 4),
        ("chart", "<u2", 2),
        ("own", "u1", 4),
    ]
    levels = []
    for m in info["meshes"]:
        rows = np.frombuffer(blob, np.dtype(kind), m["points"], m["pointsAt"])
        if rows.dtype.itemsize != m["stride"]:
            raise ValueError("Unexpected point layout")
        size = "<u4" if m["wide"] else "<u2"
        levels.append(
            (
                rows,
                np.frombuffer(blob, size, m["indices"], m["indicesAt"])
                .reshape(-1, 3)
                .astype(int),
            )
        )
    return info, levels


def plate(scene, name, faces, place, values, turn, aside, samples=32):
    """One property of a level as the camera sees it, untouched by light."""
    mesh = bpy.data.meshes.new(name)
    # Back from Unity's axes.
    mesh.from_pydata(
        np.column_stack((-place[:, 0], -place[:, 2], place[:, 1])).tolist(),
        [],
        faces.tolist(),
    )
    layer = mesh.color_attributes.new("Value", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set(
        "color",
        np.column_stack((values, np.ones(len(values)))).astype(np.float32).ravel(),
    )
    stuff = bpy.data.materials.new(name)
    tree = stuff.node_tree
    dye, glow = (
        tree.nodes.new("ShaderNodeVertexColor"),
        tree.nodes.new("ShaderNodeEmission"),
    )
    dye.layer_name = "Value"
    tree.links.new(dye.outputs[0], glow.inputs[0])
    tree.links.new(glow.outputs[0], tree.nodes["Material Output"].inputs[0])
    mesh.materials.append(stuff)
    ob = bpy.data.objects.new(name, mesh)
    ob.matrix_world = rolled(turn, aside)
    scene.collection.objects.link(ob)
    path = WORK / "plate.exr"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    flat = np.empty(SIZE * SIZE * 4, np.float32)
    image.pixels.foreach_get(flat)
    bpy.data.images.remove(image)
    bpy.data.objects.remove(ob)
    path.unlink()
    return flat.reshape(SIZE, SIZE, 4)[::-1].astype(float)


def drawn(scene, light, level, turn, aside=0, sun=1.0, extra=None):
    """The game's own sum: paint, times grain, times sky, bounce and sun."""
    rows, faces = level
    paint = (rows["sun"][:, :3] / 255.0) ** 2
    normal = rows["sky"][:, :3] / 255.0 * 2 - 1
    chart = rows["chart"] / 65535.0 * 32 - 8
    more = np.column_stack(
        (
            rows["own"][:, 3] / 255.0,
            rows["sun"][:, 3] / 255.0,
            rows["sky"][:, 3] / 255.0,
        )
    )
    place = rows["place"]
    a, n, m, uv = (
        plate(scene, k, faces, place, v, turn, aside)
        for k, v in (
            ("Paint", paint),
            ("Normal", normal),
            ("More", more),
            ("Chart", np.column_stack((chart, chart[:, 0] * 0))),
        )
    )
    cover = np.clip(a[..., 3:], 0, 1)
    over = np.maximum(cover, 1e-4)
    a, n, m, uv = (v[..., :3] / over for v in (a, n, m, uv))
    # The ball turns, so its normals turn too: about X toward the player, then aside.
    x, y, z = np.moveaxis(n, -1, 0)
    blender = np.stack((-x, -z, y), -1) @ np.array(rolled(turn, aside))[:3, :3].T
    n = unit(np.stack((-blender[..., 0], blender[..., 2], -blender[..., 1]), -1))
    b = basis(n.reshape(-1, 3))
    sky, bounce = (
        np.maximum(b @ np.array(light[k]), 0).reshape(SIZE, SIZE, 3)
        for k in ("sky_seen", "bounce_seen")
    )
    around = sky * light["sky_open"] + sun * bounce * light["sun_open"]
    # GroveBoulder.hlsl takes the soil's color out of the stone and deepens the side away from the sun.
    gray = (around @ [0.3, 0.5, 0.2])[..., None] * [0.93, 1.0, 1.13]
    around = around + (gray - around) * 0.8 * m[..., 1:2]
    around = around * (0.5 + 0.75 * (0.5 + 0.5 * n @ SUN))[..., None]
    direct = np.maximum(n @ SUN, 0)[..., None] / SUN[1] * light["sun_open"]
    dark = m[..., :1]
    spot = np.floor(uv[..., :2] / 0.5 * len(GRAIN)).astype(int) % len(GRAIN)
    fleck = 1 + (2 * GRAIN[spot[..., 1], spot[..., 0]] - 1)[..., None] * m[..., 1:2]
    color = a * fleck * (around * dark + sun * direct * (0.5 + 0.5 * dark))
    ground = np.array([0.30, 0.34, 0.28])
    return display(develop(color * cover + ground * (1 - cover))), a, m, cover


GRAIN = grain()


def game(scene):
    for other in scene.objects:
        other.hide_render = True
    camera(scene)
    scene.render.film_transparent = True
    scene.render.use_compositing = False
    cycles(scene)
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "32"
    info, levels = unpack(WORK / "Boulder.grove")
    light = json.loads((WORK / "ball-light.json").read_text())
    sheet, green = [], []
    for k, level in enumerate(levels):
        row, share = [], []
        for turn, aside in [(t, 0) for t in TURNS] + [(0, 90), (0, -90)]:
            tone, _, m, cover = drawn(scene, light, level, turn, aside)
            row.append(tone)
            share.append(float((m[..., 2] * cover[..., 0]).sum() / cover.sum()))
        sheet.append(np.concatenate(row, axis=1))
        green.append(share)
        print(
            f"Level {k}: {len(level[1]):,} triangles, moss share by view {np.round(share, 3)}"
        )
    png(WORK / "game-sheet.png", np.concatenate(sheet))
    shade = np.concatenate(
        [drawn(scene, light, levels[0], t, sun=0.0)[0] for t in TURNS], axis=1
    )
    png(WORK / "game-shade.png", shade)


def main():
    if not bpy.app.background:
        raise ValueError("Use a fresh background session.")
    steps = {"film": film, "game": game}
    (name,) = sys.argv[sys.argv.index("--") + 1 :]
    steps[name](bpy.context.scene)


if __name__ == "__main__":
    main()
