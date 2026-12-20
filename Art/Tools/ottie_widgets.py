"""Lightweight wire handles and a posing layout. No run-time scripts."""

from math import cos, radians, sin

import bpy
from mathutils import Vector
from ottie_poses import controls
from ottie_rig import SIDES, drive

CORE = (1.0, 0.74, 0.17)
TAIL = (0.38, 0.95, 0.52)
FACE = (0.91, 0.66, 1.0)
LEFT = (0.18, 0.86, 1.0)
RIGHT = (1.0, 0.5, 0.47)


def arc(a, b, center=(0, 0, 0), plane="XY", lo=0, hi=360, steps=40):
    """Draw around the origin in one of the rest planes."""
    offsets = []
    for i in range(steps + 1):
        angle = radians(lo + (hi - lo) * i / steps)
        p = Vector(center)
        p["XYZ".index(plane[0])] += a * cos(angle)
        p["XYZ".index(plane[1])] += b * sin(angle)
        offsets.append(p)
    return offsets


def loop(*points):
    return [*points, points[0]]


def handle(pb, color, *paths, aligned=False, width=2.0):
    # The pose bone itself owns this object, so the shapes are saved without
    # adding any selectable prop meshes to the character or the render layer.
    name = "WGT | " + pb.name
    mesh = bpy.data.meshes.new(name)
    points, edges = [], []
    inverse = pb.bone.matrix_local.to_3x3().inverted()
    for path in paths:
        start = len(points)
        for p in path:
            points.append(p if aligned else inverse @ Vector(p))
        edges.extend((n - 1, n) for n in range(start + 1, len(points)))
    mesh.from_pydata(points, edges, [])
    ob = bpy.data.objects.new(name, mesh)
    ob.hide_render = True
    ob.hide_select = True
    pb.custom_shape = ob
    pb.use_custom_shape_bone_size = False
    pb.custom_shape_wire_width = width
    shade = pb.bone.color
    shade.palette = "CUSTOM"
    shade.custom.normal = color
    shade.custom.select = (1.0, 0.98, 0.40)
    shade.custom.active = (1.0, 1.0, 1.0)


def collar(pb, color, radius, f=0.52, width=2.0):
    mid = pb.bone.length * f
    handle(pb, color, arc(radius, radius, (0, mid, 0), "XZ"), aligned=True, width=width)


def pole(pb, color):
    r = 0.029
    handle(
        pb,
        color,
        loop((-r, 0, 0), (0, 0, r), (r, 0, 0), (0, 0, -r)),
        [(0, 0, r), (0, r, 0), (0, 0, -r), (0, -r, 0), (0, 0, r)],
        width=2.2,
    )


def limbs(rig, sign, side):
    color = LEFT if sign == 1 else RIGHT

    def b(name):
        return rig.pose.bones[name + "." + side]

    def flag(stem, prop, hide_when):
        drive(b(stem), "hide", rig, hide_when, {"mix": ("Body", f'["{prop}.{side}"]')})

    for name in ("Arm", "Forearm", "Paw"):
        flag(name, "Paw IK", "mix >= 1")
    for name in ("Paw IK", "Elbow"):
        flag(name, "Paw IK", "mix <= 0")
    for name in ("Thigh", "Shin", "Foot", "Toes FK"):
        flag(name, "Foot IK", "mix >= 1")
    for name in ("Foot IK", "Knee", "Heel", "Roll", "Toes"):
        flag(name, "Foot IK", "mix <= 0")

    # A short rail over the shoulder and bands around each swinging joint.
    handle(
        b("Shoulder"),
        color,
        loop(
            (0, -0.051, 0.073),
            (sign * 0.051, -0.051, 0.083),
            (sign * 0.111, -0.051, 0.035),
            (sign * 0.105, -0.051, 0.013),
            (sign * 0.045, -0.051, 0.058),
            (0, -0.051, 0.054),
        ),
    )
    collar(b("Arm"), color, 0.089, 0.59)
    collar(b("Forearm"), color, 0.078, 0.55)
    handle(b("Paw"), color, arc(0.067, 0.072, (0, 0, -0.019), "XZ"))
    collar(b("Thumb"), color, 0.029, 0.65)
    for name in ("Elbow", "Knee"):
        pole(b(name), color)
    handle(
        b("Paw IK"),
        color,
        arc(0.064, 0.064, (0, 0.042, 0), "XZ"),
        arc(0.064, 0.073, (0, 0.042, 0), "XY"),
        arc(0.073, 0.064, (0, 0.042, 0), "YZ"),
        aligned=True,
    )
    for name, r in (
        ("Thigh", 0.119),
        ("Shin", 0.106),
        ("Foot", 0.09),
        ("Toes FK", 0.068),
    ):
        collar(b(name), color, r)
    handle(
        b("Foot IK"),
        color,
        loop(
            (-0.08, 0.116, 0),
            (-0.11, 0.065, 0),
            (-0.11, -0.14, 0),
            (-0.085, -0.202, 0),
            (-0.054, -0.218, 0),
            (0.054, -0.218, 0),
            (0.085, -0.202, 0),
            (0.11, -0.14, 0),
            (0.11, 0.065, 0),
            (0.08, 0.116, 0),
        ),
        width=2.4,
    )
    handle(b("Heel"), color, arc(0.073, 0.057, (0, 0.022, 0.018), "XZ", 0, 180, 24))
    handle(b("Roll"), color, arc(0.099, 0.091, (0, 0, 0.018), "XZ", 0, 180, 24))
    handle(b("Toes"), color, arc(0.076, 0.05, (0, -0.079, 0.01), "XZ", 0, 180, 24))
    handle(b("Ear"), FACE, arc(0.073, 0.082, (sign * 0.042, 0, 0.039), "XZ"))
    handle(b("Brow"), FACE, arc(0.06, 0.019, (0, -0.024, 0.023), "XZ"))


def widgets(rig):
    pose = rig.pose.bones
    handle(
        pose["Root"],
        CORE,
        arc(0.396, 0.349, (0, -0.025, 0), "XY", -76, 256, 66),
        [(-0.0958, -0.3636, 0), (0, -0.453, 0), (0.0958, -0.3636, 0)],
        width=2.4,
    )
    handle(
        pose["Body"],
        CORE,
        loop(
            (-0.235, -0.174, 0),
            (-0.183, -0.247, 0),
            (0.183, -0.247, 0),
            (0.235, -0.174, 0),
            (0.235, 0.174, 0),
            (0.183, 0.247, 0),
            (-0.183, 0.247, 0),
            (-0.235, 0.174, 0),
        ),
        [(-0.046, -0.247, 0), (0, -0.286, 0), (0.046, -0.247, 0)],
        width=2.6,
    )
    for name, a, b, z in (
        ("Hips", 0.237, 0.211, -0.052),
        ("Spine", 0.212, 0.195, 0.026),
        ("Chest", 0.204, 0.17, 0.041),
        ("Neck", 0.168, 0.151, 0.044),
    ):
        handle(pose[name], CORE, arc(a, b, (0, 0, z)), width=1.75)
    # Leave the eyes and mouth completely free when viewing from the front.
    handle(
        pose["Head"],
        CORE,
        arc(0.359, 0.349, (0, 0, 0.223), "XZ", -32, 212, 68),
        width=2.2,
    )
    handle(
        pose["Face"],
        FACE,
        arc(0.083, 0.043, (0, 0, 0.406), "XZ"),
        arc(0.027, 0.027, (0, 0, 0.406), "XZ"),
        width=2.5,
    )
    handle(
        pose["Glasses"],
        FACE,
        loop(
            (-0.035, -0.316, 0.116),
            (0, -0.316, 0.127),
            (0.035, -0.316, 0.116),
            (0, -0.316, 0.10),
        ),
    )
    handle(pose["Crest"], FACE, arc(0.124, 0.116, (0, 0, 0.123), "XY"))
    for sign, side in SIDES:
        limbs(rig, sign, side)
    # Draw the large sweep handle beyond the tip so it stays accessible
    # when the base is behind a full belly. Rotation still pivots at the rump.
    pose["Tail"].custom_shape_transform = pose["Tail 06"]
    handle(
        pose["Tail"],
        TAIL,
        loop((0, 0.111, 0), (0, 0.169, -0.051), (0, 0.227, 0), (0, 0.169, 0.051)),
        loop((0, 0.111, 0), (0.051, 0.169, 0), (0, 0.227, 0), (-0.051, 0.169, 0)),
        aligned=True,
        width=2.3,
    )
    for k, r in enumerate((0.146, 0.134, 0.118, 0.102, 0.080, 0.054), 1):
        collar(pose[f"Tail {k:02d}"], TAIL, r, 0.57, 1.8)
    for pb in controls(rig):
        if pb.custom_shape is None:
            raise ValueError("Missing control shape on " + pb.name)
    rig.update_tag()
    bpy.context.view_layer.update()


GUIDE = """OTTIE   /   POSING IN BLENDER

Start in Layout. The bottom shelf holds individual test poses.
Right-click 00 Rest and choose Deselect Pose Bones, then click a
thumbnail to pose the whole character. The first one resets everything.
With bones selected, only those controls take the pose.

Gold moves the center of the body. Cyan is Ottie's left, coral his right.
Root is the ground outline. Body is the angular ring at the waist.
Move Body with G Z to bend the legs above the feet. Rotate Hips and
Chest separately. R turns the head arch. Use R twice for trackball.

N opens the sidebar. Under Item, expand Properties for the active bone.
Body holds the IK sliders. At 0 rotate the joints individually. At 1
move a target, then its elbow or knee diamond. Auto reach keeps the
feet planted within a 30 percent leg extension. Set it to 0 for fixed
lengths. Each Extension value adds reach to that leg independently.
On either Foot IK, Knee ease softens the end of the stride. The match
tool turns that setting down for a nearly straight leg. The IK targets
also have Upper twist and Lower twist for roll along each limb.

The green diamond beyond the tail tip pivots at the rump. Its Sweep
straightens at 0.5 and mirrors the original curve at 1. The armature
properties on the right contain optional Bone Collections.
    Tail joints    Six extra bends along the tail.
    Foot roll      Heel X down to -23 degrees. Roll X up to 40.
                   Toes turn separately. Use these in foot IK.
    Details        Ears, crown and thumbs.
    Face           Move the eye handle in local X and Z for gaze.
                   Its sliders drive Blink, each Wink, Open and Smile.
                   Lift Glasses in local Z up to 9 mm. Adjust each brow.

The two modes match at the saved poses. After posing by hand, select
the limb to change. In this Text Editor choose Match limb.py, then
press Alt P over its source. This optional tool matches and switches
one limb without inserting keys. Use a fully on or off IK slider first.
It never runs on open. The handles and poses work without any script.

Use the Keying popover in the Timeline. Choose Ottie | Whole pose
to include IK and expression properties. Footwork, Tail and
Expression are narrower sets. No action is assigned at startup.
Start a new action for production work. Keep a separate copy of this rig.

Shift Option Z toggles overlays. F12 renders the studio with the full coat.
The Groom eye under Ottie is off for posing. Keep Contour at level 2
on the body and head. Rebind the fur if their topology changes.
"""


def include_notes():
    from pathlib import Path

    guide = bpy.data.texts.new("Ottie | Start here.txt")
    guide.write(GUIDE)
    guide.cursor_set(0)
    helper = bpy.data.texts.new("Match limb.py")
    helper.write(Path(__file__).with_name("ottie_match.py").read_text())
    helper.cursor_set(0)
    helper.use_module = False
    for area in bpy.data.screens["Scripting"].areas:
        if area.type == "TEXT_EDITOR":
            sp = area.spaces.active
            sp.text = guide
            sp.show_line_numbers = False
            sp.show_word_wrap = True
            sp.top = 0
    for name in ("Layout", "Scripting", "Animation"):
        bpy.data.workspaces[name].object_mode = "POSE"


def prepare_workspace(rig):
    """Keep the groom available to F12 without slowing down posing."""
    include_notes()
    layer = bpy.context.view_layer
    layer.layer_collection.children["Ottie"].children["Groom"].hide_viewport = True
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    rig.select_set(True)
    layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="DESELECT")
    rig.data.bones.active = rig.data.bones["Body"]
    for screen in bpy.data.screens:
        if screen.name not in ("Layout", "Animation"):
            continue
        for area in screen.areas:
            sp = area.spaces.active
            if area.type == "PROPERTIES":
                sp.context = "DATA"
            if area.type != "VIEW_3D":
                continue
            sp.shading.type = "MATERIAL"
            ov = sp.overlay
            ov.show_overlays = ov.show_bones = True
            for key in (
                "axis_x",
                "axis_y",
                "cursor",
                "extras",
                "floor",
                "ortho_grid",
                "relationship_lines",
                "outline_selected",
                "object_origins",
            ):
                setattr(ov, "show_" + key, False)
            view = sp.region_3d
            view.view_perspective = "ORTHO"
            view.view_location = Vector((0.172, 0, 0.58))
            az, el = radians(-13), radians(10)
            direction = Vector((sin(az) * cos(el), cos(az) * cos(el), -sin(el)))
            view.view_rotation = direction.to_track_quat("-Z", "Y")
            view.view_distance = 2.18
    layer.update()
    # Set the shelf in the context of its own viewport, after all other
    # workspaces have been configured. Background mode has no current area.
    area = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D")
    with bpy.context.temp_override(
        area=area, region=next(r for r in area.regions if r.type == "WINDOW")
    ):
        sp = area.spaces.active
        # Blender 5.2 lazily instantiates the pose shelf on the first update.
        sp.show_region_asset_shelf = True
        if not sp.show_region_asset_shelf:
            sp.show_region_asset_shelf = True
        if not sp.show_region_asset_shelf:
            raise RuntimeError("Cannot open the pose asset shelf")
