"""Add two editable side steps to the saved Run, Idle and Ready draft."""

import sys
from math import radians
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion, Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_ready import END as READY_END
from build_ottie_ready import START as READY_START
from build_ottie_run import CAMERAS, FPS, FRAMES, SPEED, STRIKE
from ottie_rig import LEG, RIG, SIDES

WORK = TOOLS.parents[1] / ".work/dodge"
START = READY_END + 2  # Leave Ready's closing key at 505 untouched.
END = START + 119
STEPS = (("Dodge Left", START + 18, 7, 1), ("Dodge Right", START + 78, 19, -1))
DURATION = 36
TRACK = "Dodges"
CAMERA = "Dodge | Chase"
GROUND = "Dodge | Ground"
LANE = 2.0


def curves(action):
    return action.layers[0].strips[0].channelbags[0].fcurves


def keyed(curve, values, speeds):
    """A prescribed speed is in units per frame. Give the rest soft extrema."""
    pts = curve.keyframe_points
    pts.clear()
    curve.auto_smoothing = "NONE"
    pts.add(len(values))
    for p, (x, y) in zip(pts, values):
        p.co = x, y
        p.interpolation = "BEZIER"
        p.handle_left_type = p.handle_right_type = "AUTO_CLAMPED"
    curve.update()
    for i, p in enumerate(pts):
        if p.co.x in speeds:
            slope = Vector((1, speeds[p.co.x])) / 3
            p.handle_left_type = p.handle_right_type = "FREE"
            p.handle_left = p.co - slope * (p.co.x - pts[max(0, i - 1)].co.x)
            p.handle_right = p.co + slope * (
                pts[min(len(pts) - 1, i + 1)].co.x - p.co.x
            )
    curve.update()


def stride_curve(dst, src, phase):
    """Unroll just the Run interval we need, keeping the original handles."""
    pts = src.keyframe_points
    if len(pts) == 1:
        return
    dst.modifiers.remove(dst.modifiers[0])
    series = [
        (p.co.x + offset, p)
        for offset in range(1 - phase, DURATION + FRAMES + 1, FRAMES)
        for p in pts[:-1]
    ]
    # Extension and jaw keys can straddle the edit. Retain the outer
    # handles and specify the exact export interval on the action.
    first = max(i for i, (f, _) in enumerate(series) if f <= 1)
    last = next(i for i, (f, _) in enumerate(series) if f >= DURATION + 1)
    out = dst.keyframe_points
    out.clear()
    out.add(last - first + 1)
    for target, (frame, point) in zip(out, series[first : last + 1]):
        offset = Vector((frame - point.co.x, 0))
        target.co = point.co + offset
        target.interpolation = "BEZIER"
        target.handle_left_type = target.handle_right_type = "FREE"
        target.handle_left = point.handle_left + offset
        target.handle_right = point.handle_right + offset
    dst.update()


def pulse(t, start, peak, release, stop):
    """Ease in, optionally hold, then ease back to the running stride."""
    u = max(0, min(1, (t - start) / (peak - start), (stop - t) / (stop - release)))
    return u * u * (3 - 2 * u)


class Step:
    """Time zero is local frame 1. Start and end on different halves of Run."""

    def __init__(self, rig, name, phase):
        self.pose = rig.pose.bones
        self.run = bpy.data.actions["Run"]
        self.action = self.run.copy()
        self.action.name = name
        self.action.use_cyclic = False
        self.action.use_fake_user = True
        self.action.frame_end = DURATION + 1
        for c, src in zip(curves(self.action), curves(self.run)):
            stride_curve(c, src, phase)

    def get(self, bone, prop, i):
        path = self.pose[bone].path_from_id() + prop
        return curves(self.action).find(path, index=i)

    def write(self, bone, path, axis, values, speeds=None):
        """Use Run's actual values and velocities at both cuts."""
        c = self.get(bone, path, axis)
        pts = c.keyframe_points
        a, b = pts[0], pts[-1]
        v, w = a.handle_right - a.co, b.co - b.handle_left
        if len(pts) > 1 and (a.co.x != 1 or b.co.x != DURATION + 1):
            raise ValueError("Missing Run boundary keys on " + bone)
        slopes = {
            1: v.y / v.x if len(pts) > 1 else 0,
            DURATION + 1: w.y / w.x if len(pts) > 1 else 0,
        }
        slopes.update({t + 1: s for t, s in (speeds or {}).items()})
        keys = [
            (1, a.co.y),
            *((t + 1, val) for t, val in values),
            (DURATION + 1, b.co.y),
        ]
        keyed(c, keys, slopes)

    def offset(self, name, prop, axis, amount, interval=2):
        c = self.get(name, prop, axis)
        values = [
            (t, c.evaluate(1 + t) + amount(t))
            for t in range(interval, DURATION, interval)
        ]
        self.write(name, prop, axis, values)

    def rotate(self, name, angles):
        """Layer a turn about the character axes onto the moving control."""
        pb = self.pose[name]
        quaternion = pb.rotation_mode == "QUATERNION"
        prop = ".rotation_quaternion" if quaternion else ".rotation_euler"
        src = [self.get(name, prop, i) for i in range(4 if quaternion else 3)]
        basis = pb.bone.matrix_local.to_quaternion()
        result = []
        for t in range(2, DURATION, 2):
            r = [c.evaluate(1 + t) for c in src]
            delta = Euler(tuple(map(radians, angles(t)))).to_quaternion()
            step = basis.inverted() @ delta @ basis
            if quaternion:
                value = step @ Quaternion(r)
            else:
                value = (step @ Euler(r).to_quaternion()).to_euler("XYZ", Euler(r))
            result.append((t, value))
        for i in range(len(src)):
            self.write(name, prop, i, [(t, r[i]) for t, r in result])


def trailing_paw(c, side):
    """Open the angle behind the ankle as the recovering leg swings wide."""
    name = "Foot IK." + side
    pitch = c.get(name, ".rotation_euler", 0)
    roll = c.get("Roll." + side, ".rotation_euler", 0)
    forward = c.get(name, ".location", 1)
    height = c.get(name, ".location", 2)
    ball, ankle = Vector(LEG[3]), Vector(LEG[2])
    for i, p in enumerate(pitch.keyframe_points):
        f = p.co.x
        angle = radians(-32 * pulse(f - 1, 9, 13, 15, 20))
        if not angle:
            continue

        # Undo the nested heel and ball transforms to pivot about the ankle.
        def offset(a, f=f):
            return Euler((a, 0, 0)).to_matrix() @ ball + Euler(
                (a + roll.evaluate(f), 0, 0)
            ).to_matrix() @ (ankle - ball)

        correction = offset(p.co.y) - offset(p.co.y + angle)
        for curve, delta in (
            (pitch, angle),
            (forward, correction.y),
            (height, correction.z),
        ):
            key = curve.keyframe_points[i]
            key.co.y += delta
            key.handle_left.y += delta
            key.handle_right.y += delta
    for curve in (pitch, forward, height):
        curve.update()


def footwork(c, sign):
    # The outside toe rolls off at tick 9. The opposite heel arrives at
    # tick 18. Derive support compensation from the cubic on the ruler.
    # At half of the opening ease the distance is 3/16 of the eased span.
    _, d, v = lane_keys()[1]
    catch = 0.5 * d - 3 * v / 8
    speed = d / 2 - v / 4
    for s, side in SIDES:
        foot = "Foot IK." + side
        original = c.get(foot, ".location", 0)
        if s == sign:
            path = (
                (2, 0.026),
                (6, 0.044),
                (9, 0.072),
                (12, 0.116),
                (14, 0.129),
                (16, 0.118),
                (17, 0.113),
                (18, 0.016 + catch),
                (19.5, 0.016),
                (21, 0.016),
                (23, 0.024),
                (26, 0.038),
            )
            slopes = {18: -sign * speed, 19.5: 0, 21: 0}
            end = 28
        else:
            trailing_paw(c, side)
            path = (
                (2, 0.012),
                (4, 0.014),
                (6, 0.021),
                (7.5, 0.021),
                (9, 0.021 + catch),
                (10, 0.112),
                (12, 0.112),
                (14, 0.105),
                (16, 0.086),
                (18, 0.058),
                (20, 0.04),
            )
            slopes = {6: 0, 7.5: 0, 9: -sign * speed}
            end = 22
        values = [(t, s * x) for t, x in path]
        values.extend((t, original.evaluate(t + 1)) for t in range(end, DURATION))
        c.write(foot, ".location", 0, values, slopes)
        c.offset(
            "Knee." + side,
            ".location",
            0,
            lambda t, s=s: s * 0.087 * pulse(t, 2, 11, 16, 26),
        )
    # Load the outside leg, keep a low arc, then sink into the catch.
    c.offset(
        "Body",
        ".location",
        0,
        lambda t: (
            sign
            * (
                -0.012 * pulse(t, 0, 5, 5, 8)
                + 0.022 * pulse(t, 6, 10, 12, 16)
                + 0.034 * pulse(t, 13, 18, 20, 25)
                - 0.008 * pulse(t, 21, 25, 25, 30)
            )
        ),
        1,
    )
    c.offset(
        "Body",
        ".location",
        2,
        lambda t: (
            -0.016 * pulse(t, 6, 8, 8, 11)
            - 0.009 * pulse(t, 8, 12, 16, 20)
            - 0.020 * pulse(t, 18, 20, 20, 24)
            + 0.006 * pulse(t, 21, 25, 25, 30)
        ),
        1,
    )


def bank(c, sign):
    def lean(t):
        return sign * (
            pulse(t, 1, 9, 12, 19)
            - 0.48 * pulse(t, 15, 20, 20, 27)
            + 0.10 * pulse(t, 23, 27, 27, 34)
        )

    def aim(t):
        return sign * pulse(t, 0, 6, 9, 17)

    def brace(t):
        return pulse(t, 1, 6, 7, 13) + 0.8 * pulse(t, 15, 19, 19, 25)

    c.rotate("Hips", lambda t: (0, -2 * lean(t), -4 * aim(t - 3)))
    c.rotate("Spine", lambda t: (3 * brace(t), 16 * lean(t), 5 * aim(t - 1)))
    c.rotate("Chest", lambda t: (3 * brace(t), 12 * lean(t + 1), 6 * aim(t)))
    c.rotate("Neck", lambda t: (-3 * brace(t), -4 * lean(t), 6 * aim(t)))
    c.rotate("Head", lambda t: (-2 * brace(t), -9 * lean(t - 1), 10 * aim(t + 1)))
    c.rotate("Crest", lambda t: (7 * brace(t - 2), -10 * lean(t - 2), 0))
    c.offset(
        "Face",
        ".location",
        0,
        lambda t: (
            sign * (0.075 * pulse(t, 0, 3, 5, 12) - 0.022 * pulse(t, 11, 15, 16, 22))
        ),
    )
    c.offset("Face", '["Smile"]', 0, lambda t: -0.74 * pulse(t, 1, 6, 11, 21))

    def balance(s, side):
        inside = s == sign
        c.offset(
            "Brow." + side,
            ".location",
            2,
            lambda t: (
                (0.009 if inside else -0.005) * pulse(t, 0, 5, 8, 15) - 0.004 * brace(t)
            ),
        )
        c.rotate(
            "Ear." + side,
            lambda t: (
                (12 if inside else 21) * pulse(t, 4, 11, 13, 19) - 9 * brace(t - 3),
                -12 * lean(t - 3),
                0,
            ),
        )

        # Lift the elbow on the leading side. Open the other arm late
        # to arrest the bank as the leading heel comes down.
        def flare(t):
            return pulse(t, 3, 10, 13, 20) if inside else pulse(t, 6, 12, 17, 25)

        c.offset("Shoulder." + side, ".location", 0, lambda t: s * 0.022 * flare(t))
        c.rotate(
            "Arm." + side,
            lambda t: (
                (-17 if inside else 9) * flare(t),
                -s * (25 if inside else 40) * flare(t),
                s * (8 if inside else 21) * flare(t),
            ),
        )
        c.rotate(
            "Forearm." + side,
            lambda t: ((19 if inside else 11) * flare(t - 1), -s * 8 * flare(t - 1), 0),
        )
        c.rotate("Paw." + side, lambda t: (12 * flare(t - 2), s * 7 * flare(t - 2), 0))

    for s, side in SIDES:
        balance(s, side)


def counterweight(c, sign):
    # Let the rump lead. Roll the change of direction down six joints,
    # then carry the tip past center after the heel has taken the weight.
    def drag(t):
        return sign * (pulse(t, 4, 12, 16, 23) - 0.85 * pulse(t, 18, 24, 25, 33))

    sweep = c.get("Tail", '["Sweep"]', 0)
    values = []
    for t in range(2, DURATION, 2):
        weight = pulse(t, 3, 10, 26, 34)
        rest = sweep.evaluate(t + 1)
        values.append((t, rest + weight * (0.58 + 0.32 * drag(t) - rest)))
    c.write("Tail", '["Sweep"]', 0, values)
    c.rotate("Tail", lambda t: (0, 0, 5 * drag(t + 1)))
    for i in range(1, 7):
        c.rotate(
            f"Tail {i:02d}",
            lambda t, i=i: (
                0.8 * pulse(t - i / 2, 7, 12, 14, 20),
                0,
                (0, 1.5, 6, 7, 5, 1)[i - 1] * drag(t - i / 2),
            ),
        )


def dodge(rig, name, phase, sign):
    c = Step(rig, name, phase)
    footwork(c, sign)
    bank(c, sign)
    counterweight(c, sign)
    return c.action


def isolate_ready():
    """Restore the earlier preview in memory, keeping its strips and markers."""
    scene = bpy.context.scene
    if TRACK not in bpy.data.objects[RIG].animation_data.nla_tracks:
        return
    if (
        not bpy.app.background
        or not scene.use_preview_range
        or (scene.frame_start, scene.frame_end) != (1, END)
        or (scene.frame_preview_start, scene.frame_preview_end) != (START, END)
        or scene.frame_current != START
        or scene.camera.name != CAMERA
    ):
        raise ValueError("Open the saved Dodges preview in a fresh background session.")
    scene.frame_preview_start = READY_START["Idle"]
    scene.frame_preview_end = scene.frame_end = READY_END
    scene.frame_set(READY_START["Idle"])


def chalk(name, opacity):
    """Fade the rulers into the floor before they cross the face in projection."""
    mat = bpy.data.materials["Run | " + name].copy()
    mat.name = "Dodge | " + name
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    position = nodes.new("ShaderNodeNewGeometry")
    axis = nodes.new("ShaderNodeSeparateXYZ")
    fade = nodes.new("ShaderNodeMapRange")
    position.location, axis.location, fade.location = (-920, 0), (-710, 0), (-510, 0)
    fade.interpolation_type = "SMOOTHERSTEP"
    fade.inputs["From Min"].default_value = -2.35
    fade.inputs["From Max"].default_value = -0.25
    fade.inputs["To Max"].default_value = opacity
    links.new(position.outputs["Position"], axis.inputs[0])
    links.new(axis.outputs["Y"], fade.inputs[0])
    links.new(fade.outputs[0], nodes["Principled BSDF"].inputs["Alpha"])
    return mat


def ground():
    """Two moving rulers. The rig stays in place for controller-driven travel."""
    studio = bpy.data.collections["Studio"]
    verts, faces, indices = [], [], []
    for lane in (0, LANE):
        for j in range(-17, 8):
            # One pair of ochre ticks per strike. A shorter pair at midstep.
            for dy, length, width in ((0, 0.19, 0.058), (0.8, 0.076, 0.035)):
                y = STRIKE + j * SPEED * FRAMES / FPS / 2 + dy
                for sign in (-1, 1):
                    x = lane + sign * 0.34
                    k = len(verts)
                    for u, v in ((0, -1), (length, -1), (length, 1), (0, 1)):
                        verts.append((x + sign * u, y + width * v / 2, 0))
                    faces.append(tuple(range(k, k + 4))[::sign])
                    indices.append(int(dy == 0))
    mesh = bpy.data.meshes.new(GROUND)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(chalk("Tick", 0.40))
    mesh.materials.append(chalk("Step", 0.74))
    for poly, index in zip(mesh.polygons, indices):
        poly.material_index = index
    marks = bpy.data.objects.new(GROUND, mesh)
    studio.objects.link(marks)
    marks.location.z = 0.00015
    for prop in ("hide_render", "hide_viewport"):
        marks.driver_add(
            prop
        ).driver.expression = f"frame < {START} or frame >= {END + 1}"
    marks.driver_add(
        "location", 1
    ).driver.expression = f"(frame - {START}) * {SPEED} / {FPS}"
    # Ease over three frames, coast for six, then brake for three. Opposite
    # slopes on the planted feet cancel the last part of each ease exactly.
    marks.keyframe_insert("location", index=0, frame=START)
    action = marks.animation_data.action
    action.name = "Studio | Lane travel"
    keys, slopes = [], {}
    for _, frame, _, sign in STEPS:
        origin = 0 if sign == 1 else -LANE
        for t, distance, speed in lane_keys():
            keys.append((frame + t, origin - sign * distance))
            slopes[frame + t] = -sign * speed
    keyed(curves(action)[0], keys, slopes)

    cam = bpy.data.objects[CAMERAS[2]].copy()
    cam.data = cam.data.copy()
    cam.name = cam.data.name = CAMERA
    studio.objects.link(cam)
    cam.hide_set(True)
    cam.data.ortho_scale = 2.12
    cam.data.passepartout_alpha = 1
    # The square Blender view follows part of the crossing. The wide review
    # uses the full distance to keep the lanes fixed in screen space.
    driver = cam.driver_add("location", 0).driver
    variable = driver.variables.new()
    variable.type, variable.name = "SINGLE_PROP", "offset"
    variable.targets[0].id = marks
    variable.targets[0].data_path = "location[0]"
    driver.expression = f"0.38 * ({LANE / 2} + offset)"
    return cam


def lane_keys():
    # Each three-frame ramp covers 1.2 frames' worth of peak travel.
    # Leave six frames in the middle at full speed (6 + 2 * 1.2 = 8.4).
    v = LANE / 8.4
    return ((7.5, 0, 0), (10.5, 1.2 * v, v), (16.5, LANE - 1.2 * v, v), (19.5, LANE, 0))


def workspace(scene):
    for name in ("Layout", "Animation"):
        screen = bpy.data.screens[name]
        for area in screen.areas:
            if area.type == "VIEW_3D":
                sp = area.spaces.active
                if sp.region_3d.view_perspective == "CAMERA":
                    sp.camera = scene.camera
                    sp.region_3d.view_rotation = (
                        scene.camera.rotation_euler.to_quaternion()
                    )
                    sp.region_3d.view_location = (0, 0, 0.6)
            if area.ui_type == "TIMELINE" or area.type == "NLA_EDITOR":
                region = next(r for r in area.regions if r.type == "WINDOW")
                with bpy.context.temp_override(screen=screen, area=area, region=region):
                    if area.type == "NLA_EDITOR":
                        bpy.ops.nla.view_all()
                    else:
                        bpy.ops.action.view_all()
    guide = bpy.data.texts["Ottie | Start here.txt"]
    old = guide.as_string()
    guide.from_string(
        """OTTIE   /   LEFT AND RIGHT

Space plays the two-second loop from behind. Follow the outside foot
as it pushes and the opposite heel as it catches. The tail arrives last.
Set Start and End to the range you want to review.

Timeline    Action          Local frames
506 - 625   Dodges with Run between steps
524 - 559   Dodge Left        1 - 36
584 - 619   Dodge Right       1 - 36

The two dodges are one-shots. Key 37 rejoins Run. The travel spans
local frames 8.5 to 20.5. Root stays still. Studio > Dodge | Ground
carries the forward belt and lateral offset. Keep Studio out of exports.
In Animation, select a strip, then press Tab over it to edit the keys.
Press Tab again to leave it. Save edits in a working copy.

"""
        + old[old.index("Timeline    Action") :]
    )
    guide.cursor_set(0)


def setup(scene, rig, actions):
    track = rig.animation_data.nla_tracks.new()
    track.name = TRACK
    run = bpy.data.actions["Run"]
    # Align the Run instances to their real footfalls. The source curves
    # cycle beyond 25, so the long middle strip needs no new action.
    for name, offset, first, count in (
        ("Approach", 0, 13, 18),
        ("Between", 54, 19, 24),
        ("Exit", 114, 7, 6),
    ):
        strip = track.strips.new(name, START + offset, run)
        strip.name = name
        strip.action_frame_end = first + count
        strip.action_frame_start = first
        strip.frame_start = START + offset
        strip.frame_end = START + offset + count
        strip.extrapolation = "NOTHING"
        strip.select = False
    for action, (name, frame, _, _) in zip(actions, STEPS):
        strip = track.strips.new(name, frame, action)
        strip.extrapolation = "NOTHING"
        strip.select = False
        for t, event in ((0, name), (9, "Push"), (18, "Catch")):
            scene.timeline_markers.new(event, frame=frame + t)
    scene.name = "Ottie | Dodges"
    scene.frame_end = END
    scene.frame_preview_end = END
    scene.frame_preview_start = START
    scene.render.filepath = "//../../.work/dodge/studio/"
    scene.timeline_markers.new("Approach", frame=START).camera = ground()
    scene.frame_set(START)
    workspace(scene)


def build():
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    if not bpy.app.background or (
        (scene.frame_start, scene.frame_end) != (1, READY_END)
        or scene.render.fps / scene.render.fps_base != FPS
        or rig.animation_data.action
        or set(rig.animation_data.nla_tracks.keys()) != {"Run", "Idle + Ready"}
        or any(name in bpy.data.actions for name, *_ in STEPS)
    ):
        raise ValueError(
            "Start with the Run, Idle and Ready file in Blender background."
        )
    actions = [dodge(rig, name, phase, sign) for name, _, phase, sign in STEPS]
    setup(scene, rig, actions)
    WORK.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "animation.blend"), compress=True)


if __name__ == "__main__":
    build()
