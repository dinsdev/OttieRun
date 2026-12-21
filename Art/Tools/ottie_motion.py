"""Key a movement between running steps and set up the Blender review."""

from math import cos, radians, sin

import bpy
from build_ottie_dodge import curves, keyed
from build_ottie_run import FPS, FRAMES, SPEED
from build_ottie_run import STRIKE as HEEL_Y
from mathutils import Euler, Vector
from ottie_rig import LEG


class RunTransition:
    """Time zero is the last right strike. Start and end on Run 1."""

    def __init__(self, rig):
        self.pose = rig.pose.bones
        self.run = bpy.data.actions["Run"]
        self.keys = {}

    def key(self, name, path, axis, values, speeds=None):
        address = (self.pose[name].path_from_id() + path, axis)
        if address in self.keys or not values:
            raise ValueError(address)
        self.keys[address] = (dict(values), speeds or {})

    def mm(self, name, axis, values):
        self.key(name, ".location", axis, [(t, v / 1000) for t, v in values])

    def rotate(self, name, angles):
        """Use character-space angles in degrees, including on rolled controls."""
        pb = self.pose[name]
        basis = pb.bone.matrix_local.to_3x3()
        quat = pb.rotation_mode == "QUATERNION"
        prop = ".rotation_quaternion" if quat else ".rotation_euler"
        rotations = []
        for t, x, y, z in angles:
            delta = Euler(tuple(map(radians, (x, y, z)))).to_matrix()
            local = basis.inverted() @ delta @ basis
            value = local.to_quaternion() if quat else local.to_euler()
            if quat and rotations and value.dot(rotations[-1][1]) < 0:
                value.negate()
            rotations.append((t, value))
        for i in range(len(value)):
            self.key(name, prop, i, [(t, r[i]) for t, r in rotations])

    def foot(self, side, strikes, air, *, glide=None, heights=None, ground_speeds=None):
        """Roll on the ground at belt speed and key the ankle during flight.

        Air rows give time, outward spread, ankle Y and Z in mm, total pitch
        and remaining toe roll in degrees. An optional height in meters raises
        the whole path during a jump. Glide supplies other ground poses,
        with optional Y speeds in meters per frame for a braking step.
        """
        sign = 1 if side == "L" else -1
        ankle, ball = Vector(LEG[2]), Vector(LEG[3])
        path = dict(glide or {})
        speeds = dict(ground_speeds or {})
        for start in strikes:
            for j, heel, roll in ((0, -14, 0), (1, 0, 0), (2, 0, 9), (3, 0, 34)):
                path[start + j] = (
                    0,
                    HEEL_Y + j * SPEED / FPS,
                    0,
                    0,
                    radians(heel),
                    radians(roll),
                )
                speeds[start + j] = SPEED / FPS
        for t, spread, y, z, pitch, roll in air:
            if t in path:
                raise ValueError(f"Overlapping foot poses on {side} at {t}")
            pitch, roll = radians(pitch), radians(roll)
            # Undo the ball and foot pivots to place the sole control.
            delta = Euler((pitch - roll, 0, 0)).to_matrix() @ ball + Euler(
                (pitch, 0, 0)
            ).to_matrix() @ (ankle - ball)
            h = heights[t] if heights is not None else 0
            path[t] = (
                sign * spread / 1000,
                y / 1000 - delta.y,
                h + z / 1000 - delta.z,
                pitch - roll,
                0,
                roll,
            )
        for i, (name, prop, axis) in enumerate(
            (
                ("Foot IK", ".location", 0),
                ("Foot IK", ".location", 1),
                ("Foot IK", ".location", 2),
                ("Foot IK", ".rotation_euler", 0),
                ("Heel", ".rotation_euler", 0),
                ("Roll", ".rotation_euler", 0),
            )
        ):
            self.key(
                name + "." + side,
                prop,
                axis,
                [(t, v[i]) for t, v in path.items()],
                speeds if i == 1 else None,
            )

    def finish(self, *segments):
        """Calculate tangents before splitting the movement into named actions."""
        cuts = [segments[0][1]]
        actions = []
        for name, start, stop in segments:
            if cuts[-1] != start or stop <= start:
                raise ValueError(f"Expected contiguous segments at {name}")
            action = self.run.copy()
            action.name = name
            action.use_cyclic = False
            action.frame_end = stop - start + 1
            action.use_fake_user = True
            actions.append(action)
            cuts.append(stop)
        for src, *targets in zip(curves(self.run), *map(curves, actions)):
            address = (src.data_path, src.array_index)
            if address not in self.keys:
                if len(src.keyframe_points) != 1:
                    raise ValueError(f"Missing motion for {address}")
                continue
            for dst in targets:
                for m in list(dst.modifiers):
                    dst.modifiers.remove(m)
            splice(src, targets, cuts, *self.keys.pop(address))
        if self.keys:
            raise ValueError(f"Unknown channels {self.keys.keys()}")
        return actions


def splice(src, targets, cuts, values, speeds):
    """Keep Run's exact keys and handles outside the authored interval."""
    pts = src.keyframe_points
    first, last = min(values), max(values)
    before, after = cuts[0], cuts[-1]
    if not before < first <= last < after or any(t not in values for t in cuts[1:-1]):
        raise ValueError(f"Check action boundaries and shared keys on {src.data_path}")
    source = {}
    if len(pts) == 1:
        values[before] = values[after] = pts[0].co.y
        speeds = {before: 0, after: 0, **speeds}
    else:
        for p in pts:
            for t in (p.co.x - 1 + before, p.co.x - 1 + after - FRAMES):
                if before <= t < first or last < t <= after:
                    source[t] = p
                    values[t] = p.co.y
    if max(values.values()) - min(values.values()) < 1e-7:
        for dst in targets:
            dst.keyframe_points.clear()
            dst.keyframe_points.insert(1, values[before])
        return

    up = targets[0]
    keyed(up, sorted(values.items()), speeds)
    data = []
    for i, p in enumerate(up.keyframe_points):
        t = p.co.x
        left, right = p.handle_left - p.co, p.handle_right - p.co
        if t in source and t not in speeds:
            original = source[t]
            if t in (before, after) or (
                up.keyframe_points[i - 1].co.x in source
                and up.keyframe_points[i + 1].co.x in source
            ):
                left = original.handle_left - original.co
                right = original.handle_right - original.co
        data.append((t, p.co.y, left, right))
    for dst, start, stop in zip(targets, cuts, cuts[1:]):
        keys = [v for v in data if start <= v[0] <= stop]
        out = dst.keyframe_points
        out.clear()
        out.add(len(keys))
        for p, (t, y, left, right) in zip(out, keys):
            p.co = (1 + t - start, y)
            p.interpolation = "BEZIER"
            p.handle_left_type = p.handle_right_type = "FREE"
            p.handle_left, p.handle_right = p.co + left, p.co + right
        dst.update()


def review_track(rig, name, segments):
    track = rig.animation_data.nla_tracks.new()
    track.name = name
    for action, frame, first, count in segments:
        clip = track.strips.new(action.name, frame, action)
        clip.action_frame_end = first + count
        clip.action_frame_start = first
        clip.frame_start = frame
        clip.frame_end = frame + count
        clip.extrapolation = "NOTHING"
        clip.select = False


def review_camera(scene, name, shot, frame, label):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.data.collections["Studio"].objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.passepartout_alpha = 1
    cam.hide_set(True)
    az, el, target, scale = shot
    a, b = map(radians, (az, el))
    direction = Vector((sin(a) * cos(b), cos(a) * cos(b), -sin(b)))
    cam.data.ortho_scale = scale
    cam.location = Vector(target) - 4 * direction
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.timeline_markers.new(label, frame=frame).camera = cam
    scene.frame_set(frame)


def workspace(scene, intro, center):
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
                    sp.region_3d.view_location = center
            if area.ui_type == "TIMELINE" or area.type == "NLA_EDITOR":
                region = next(r for r in area.regions if r.type == "WINDOW")
                with bpy.context.temp_override(screen=screen, area=area, region=region):
                    if area.type == "NLA_EDITOR":
                        bpy.ops.nla.view_all()
                    else:
                        bpy.ops.action.view_all()
    guide = bpy.data.texts["Ottie | Start here.txt"]
    old = guide.as_string()
    guide.from_string(intro + old[old.index("Timeline    Action") :])
    guide.cursor_set(0)
