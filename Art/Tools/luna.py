"""Luna's shared measurements, studio, cameras and likeness test.

Distances are drawing units, 500 per meter as for Ottie. One unit is one pixel
of Art/Concept/Luna/05-velvet-v2-turnaround.png. The origin is on the floor,
midway between the front and hind paws. Forward is -Y, up is +Z and her left
is +X. Measured points give her left side; mirror X for the right.
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "Art/Concept/Luna/05-velvet-v2-turnaround.png"
STUDIO = ROOT / "Art/Characters/Ottie.blend"
MODEL = ROOT / "Art/Characters/Luna.blend"
RIGGED = ROOT / "Art/Characters/Luna-Rig.blend"
WORK = ROOT / ".work/luna"
UNIT = 500
SIDES = ((-1, "R"), (1, "L"))
ACTOR = "Luna"
GROUPS = ("Coat and paws", "Face", "Eyes", "Groom")

# Read from the sheet, in units, as (x, y, z). Fur adds to a silhouette, so the
# skin sits a few units inside these outlines.
EYE = (39, -200, 395)  # Center of the visible opening, about 57 wide and 46 tall.
NOSE = (0, -262, 366)  # About 48 wide and 21 tall.
CHIN = (0, -232, 321)
CROWN = (0, -125, 495)
EAR_TIP = (124, -74, 532)
EAR_INNER = (50, -149, 492)  # Where the rim meets the crown.
EAR_OUTER = (106, -86, 404)  # Where the rim meets the cheek.
# Joint guides through the middle of each limb, shoulder or hip down to the toes.
FRONT_LEG = (
    (62, -108, 238),
    (64, -96, 142),
    (64, -94, 44),
    (64, -128, 14),
    (64, -168, 10),
)
HIND_LEG = (
    (58, 92, 212),
    (62, 74, 146),
    (62, 134, 74),
    (64, 108, 14),
    (64, 66, 10),
)
SPINE = (
    (0, 112, 250),
    (0, 40, 246),
    (0, -50, 242),
    (0, -112, 266),
    (0, -128, 336),
    (0, -140, 390),
)
TAIL = (
    (0, 126, 284),
    (0, 164, 302),
    (0, 178, 336),
    (0, 186, 372),
    (0, 202, 404),
    (0, 232, 426),
    (0, 266, 418),
    (0, 286, 388),
)
TAIL_RADIUS = (40, 38, 37, 37, 38, 39, 38, 34)

# Cell column, row, horizontal origin and floor row in the sheet.
VIEWS = {
    "Front": (0, 0, 314.0, 577, (0, -1, 0), 1),
    "Side": (1, 0, 329.0, 574, (-1, 0, 0), -1),
    "Back": (0, 1, 316.5, 575, (0, 1, 0), -1),
}
CELL = 627


def start(name="Luna"):
    """Ottie's studio without Ottie, so both characters share light and lens."""
    bpy.ops.wm.open_mainfile(filepath=str(STUDIO))
    for obj in list(bpy.data.collections["Ottie"].all_objects):
        bpy.data.objects.remove(obj)
    actor = bpy.data.collections["Ottie"]
    for child in list(actor.children_recursive):
        bpy.data.collections.remove(child)
    actor.name = ACTOR
    bpy.data.orphans_purge(do_recursive=True)
    for text in list(bpy.data.texts):
        bpy.data.texts.remove(text)
    for label in GROUPS:
        actor.children.link(bpy.data.collections.new(label))
    scene = bpy.context.scene
    scene.name = f"{name} | Velvet"
    cameras()
    return actor


def camera(name, direction, target, scale):
    """An orthographic view aimed at a target in units. `scale` is the frame width."""
    obj = bpy.data.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.data.collections["Studio"].objects.link(obj)
    obj.data.type = "ORTHO"
    obj.data.ortho_scale = scale / UNIT
    goal = Vector(target) / UNIT
    # Far enough back that a level view starts above the floor, not under it.
    obj.location = goal + 10 * Vector(direction).normalized()
    obj.data.clip_end = 200
    obj.rotation_euler = (goal - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def cameras():
    keep = {"Front", "Profile", "Rear", "Three quarter", "Portrait", "Face detail"}
    for obj in list(bpy.data.collections["Studio"].objects):
        if obj.type == "CAMERA" and obj.name.startswith("Study"):
            bpy.data.objects.remove(obj)
    assert keep <= set(bpy.data.objects.keys())
    for row in (
        ("Front", (0, -1, 0.02), (0, 0, 268), 690),
        ("Profile", (-1, 0, 0.02), (0, 14, 268), 690),
        ("Rear", (0, 1, 0.02), (0, 0, 268), 690),
        ("Three quarter", (-0.72, -1, 0.10), (0, 0, 268), 720),
        ("Portrait", (0.72, -1, 0.12), (0, 0, 268), 720),
        ("Face detail", (-0.30, -1, 0.05), (0, -150, 410), 390),
        ("Chase", (0.02, 1, 0.44), (0, 30, 250), 880),
        ("Study eyes", (0.15, -1, 0.04), (0, -200, 396), 190),
        ("Study nose", (0.55, -1, 0.02), (6, -230, 356), 150),
        ("Study ear", (-0.5, -1, 0.1), (-100, -100, 465), 190),
        ("Study paw", (-0.45, -1, 0.5), (-64, -120, 26), 210),
        ("Study sole", (-0.25, -0.55, -1), (-64, -120, 14), 180),
        ("Study neck", (1, 0.35, 0.05), (0, -100, 320), 330),
        ("Study back", (0.35, 1, 0.25), (0, -60, 400), 430),
        ("Study tail", (-1, 0.4, 0.15), (0, 210, 370), 330),
    ):
        camera(*row)


def gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if any(d.type == "METAL" for d in prefs.get_devices_for_type("METAL")):
        prefs.compute_device_type = "METAL"
        for d in prefs.devices:
            d.use = d.type == "METAL"
        bpy.context.scene.cycles.device = "GPU"


def render(names, folder, size=1200, samples=32, label=""):
    """Draw saved cameras to .work/luna/<folder>. Returns the paths."""
    scene = bpy.context.scene
    gpu()
    out = WORK / folder
    out.mkdir(parents=True, exist_ok=True)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 8
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    paths = []
    for name in names:
        scene.camera = bpy.data.objects[name]
        bpy.data.objects["Studio floor"].hide_render = name == "Study sole"
        path = out / f"{label}{name}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        paths.append(path)
    bpy.data.objects["Studio floor"].hide_render = False
    return paths


def pixels(image):
    w, h = image.size
    raw = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(raw)
    return raw.reshape(h, w, 4)[::-1]


def sheet_masks():
    image = bpy.data.images.load(str(SHEET), check_existing=False)
    rgb = pixels(image)[..., :3] * 255
    bpy.data.images.remove(image)
    # Dark coat, periwinkle rims and the warm whites of her eyes.
    solid = (rgb.sum(2) < 430) | (abs(rgb[..., 2] - rgb[..., 0]) > 19)
    return {
        k: solid[r * CELL : (r + 1) * CELL, c * CELL : (c + 1) * CELL]
        for k, (c, r, *_) in VIEWS.items()
    }


def likeness(folder="likeness", fur=False):
    """Overlap of Luna's outline with the sheet. 1.0 is identical.

    Saves an overlay per view: grey is shared, red is only on the sheet and
    blue is only on the model. Skin alone should score a little low because
    fur fills out the edge.
    """
    scene = bpy.context.scene
    render_state = scene.render
    picture = render_state.image_settings
    saved = (render_state.engine, render_state.film_transparent, scene.camera)
    mode, picture.color_mode = picture.color_mode, "RGBA"
    render_state.engine = "BLENDER_WORKBENCH"
    render_state.film_transparent = True
    render_state.resolution_x = render_state.resolution_y = CELL
    render_state.resolution_percentage = 100
    floor = bpy.data.objects["Studio floor"]
    floor.hide_render = True
    hair = [o for o in bpy.data.objects if o.type == "CURVES"]
    shown = [o.hide_render for o in hair]
    for o in hair:
        o.hide_render = o.hide_render or not fur
    out = WORK / folder
    out.mkdir(parents=True, exist_ok=True)
    masks, scores = sheet_masks(), {}
    for name, (_, _, middle, ground, direction, sign) in VIEWS.items():
        # Put the sheet's own origin and floor at the same pixel.
        across, up = (CELL / 2 - middle) * sign, ground - CELL / 2
        target = (0, across, up) if name == "Side" else (across, 0, up)
        cam = camera("Likeness", direction, target, CELL)
        scene.camera = cam
        path = out / f"{name}.png"
        render_state.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        mine = pixels(image)[..., 3] > 0.5
        want = masks[name]
        # Leave out the contact shadows along the floor.
        want[ground - 5 :] = mine[ground - 5 :] = False
        scores[name] = round(float((mine & want).sum() / (mine | want).sum()), 4)
        both = np.ones((CELL, CELL, 4), np.float32)
        both[mine & want, :3] = 0.55
        both[want & ~mine, :3] = (0.9, 0.15, 0.1)
        both[mine & ~want, :3] = (0.1, 0.3, 0.95)
        image.pixels.foreach_set(both[::-1].ravel())
        image.filepath_raw, image.file_format = str(path), "PNG"
        image.save()
        bpy.data.images.remove(image)
    bpy.data.objects.remove(bpy.data.objects["Likeness"])
    for o, hidden in zip(hair, shown):
        o.hide_render = hidden
    floor.hide_render = False
    picture.color_mode = mode
    render_state.engine, render_state.film_transparent, scene.camera = saved
    print("Likeness", scores)
    return scores


FACES = {
    # Cell column and row, then the head's box in that cell: left, top, size.
    "Front": (0, 0, (0, -1, 0), (155, 25, 310)),
    "Side": (1, 0, (-1, 0, 0), (316, 25, 310)),
    # Labelled a three-quarter view, but the drawing is turned about 37 degrees.
    "Angle": (1, 1, (-0.602, -0.799, 0), (225, 20, 310)),
}


def faces(folder="faces", size=930, samples=16):
    """Her head at the sheet's scale and angle, beside and over the drawing.

    Each picture shows the sheet, the model, then both blended. The model is
    slid to its best outline match first, so differences left are of shape.
    """
    scene = bpy.context.scene
    gpu()
    out = WORK / folder
    out.mkdir(parents=True, exist_ok=True)
    state = scene.render
    state.engine = "CYCLES"
    scene.cycles.samples = samples
    state.resolution_percentage = 100
    image = bpy.data.images.load(str(SHEET), check_existing=False)
    sheet = pixels(image)[..., :3].copy()
    bpy.data.images.remove(image)
    floor = bpy.data.objects["Studio floor"]
    for name, (c, r, direction, (left, top, box)) in FACES.items():
        cell = sheet[r * CELL : (r + 1) * CELL, c * CELL : (c + 1) * CELL]
        want = cell.sum(2) < 430 / 255
        want |= abs(cell[..., 2] - cell[..., 0]) > 19 / 255
        # An outline pass over the whole cell finds the sideways and up offset.
        cam = camera("Face match", direction, (0, 0, CELL / 2 - 50), CELL)
        scene.camera, floor.hide_render = cam, True
        state.engine, state.film_transparent = "BLENDER_WORKBENCH", True
        mode, state.image_settings.color_mode = (
            state.image_settings.color_mode,
            "RGBA",
        )
        state.resolution_x = state.resolution_y = CELL
        path = out / f"{name}.png"
        state.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        mine = pixels(image)[..., 3] > 0.5
        bpy.data.images.remove(image)
        best = max(
            (
                (np.roll(mine, (dy, dx), (0, 1)) & want)[: top + box].sum()
                - (np.roll(mine, (dy, dx), (0, 1)) & ~want)[: top + box].sum(),
                dx,
                dy,
            )
            for dx in range(-60, 61, 2)
            for dy in range(-12, 13, 2)
        )
        _, dx, dy = best
        state.engine, state.film_transparent = "CYCLES", False
        state.image_settings.color_mode = mode
        floor.hide_render = False
        # Aim at the middle of the head's box after undoing the offset.
        axis = Vector(direction).normalized()
        right = Vector((-axis.y, axis.x, 0))
        across = left + box / 2 - dx - CELL / 2
        up = CELL / 2 - 50 + CELL / 2 - (top + box / 2 - dy)
        camera("Face match", direction, right * across + Vector((0, 0, up)), box)
        state.resolution_x = state.resolution_y = size
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        drawn = pixels(image)[..., :3].copy()
        bpy.data.images.remove(image)
        step = (np.arange(size) * box / size).astype(int)
        crop = cell[top : top + box, left : left + box][step][:, step]
        row = np.concatenate((crop, drawn, (crop + drawn) / 2), axis=1)
        rgba = np.dstack((row, np.ones(row.shape[:2], np.float32)))
        image = bpy.data.images.new("Faces", size * 3, size)
        image.pixels.foreach_set(rgba[::-1].astype(np.float32).ravel())
        image.filepath_raw, image.file_format = str(path), "PNG"
        image.save()
        bpy.data.images.remove(image)
        print(f"{name} face slid {dx} across and {dy} down")
    bpy.data.objects.remove(bpy.data.objects["Face match"])
