"""Add a running jump and a separate heel-first landing to Ottie's animation."""

import sys
from math import cos, radians, sin, tau
from pathlib import Path

import bpy
from mathutils import Euler, Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_dodge import CAMERA as DODGE_CAMERA
from build_ottie_dodge import END as DODGE_END
from build_ottie_dodge import START as DODGE_START
from build_ottie_dodge import curves, keyed
from build_ottie_run import FPS, FRAMES, SPEED
from build_ottie_run import STRIKE as HEEL_Y
from ottie_rig import LEG, RIG, SIDES

WORK = TOOLS.parents[1] / ".work/jump"
TRACK = "Jump + Landing"
CAMERA = "Jump | Three quarter"
GAUGE = "Jump | Clearance"
START = DODGE_END + 2  # Keep the closing pose of the previous preview.
STRIKE = START + 30
PUSH, TOUCH = 3, 46  # Offsets from the last right heel strike, in frames.
APEX = (PUSH + TOUCH) / 2
JUMP = STRIKE - FRAMES // 2
LAND = STRIKE + TOUCH
EXIT = LAND + FRAMES
END = EXIT + 5
HEIGHT = 0.42


def lift(t):
    """Hip height relative to rest. Both ends of the flight have equal height."""
    return 0.008 + 4.905 * (t - PUSH) * (TOUCH - t) / FPS**2


def velocity(t):
    return 9.81 * (APEX - t) / FPS**2


class Leap:
    """Shape one continuous movement, then split its curves at heel contact.

    Time zero is the right heel strike. Before the load and after recovery,
    reuse Run's exact handles. The action boundaries both land on Run 1.
    """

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

    def finish(self):
        jump, landing = self.run.copy(), self.run.copy()
        for a, name, duration in (
            (jump, "Jump", LAND - JUMP),
            (landing, "Landing", EXIT - LAND),
        ):
            a.name = name
            a.use_cyclic = False
            a.frame_end = duration + 1
            a.use_fake_user = True
        for src, up, down in zip(curves(self.run), curves(jump), curves(landing)):
            address = (src.data_path, src.array_index)
            if address not in self.keys:
                if len(src.keyframe_points) != 1:
                    raise ValueError(f"Missing motion for {address}")
                continue
            for dst in (up, down):
                for m in list(dst.modifiers):
                    dst.modifiers.remove(m)
            splice(src, up, down, *self.keys.pop(address))
        if self.keys:
            raise ValueError(f"Unknown channels {self.keys.keys()}")
        return jump, landing


def splice(src, up, down, values, speeds):
    """Include enough of Run to match the incoming and outgoing stride exactly."""
    pts = src.keyframe_points
    first, last = min(values), max(values)
    before, after = -FRAMES // 2, TOUCH + FRAMES
    if not before < first <= TOUCH <= last < after:
        raise ValueError(f"{src.data_path} must include the landing seam")
    source = {}
    if len(pts) == 1:
        values[before] = values[after] = pts[0].co.y
        speeds = {before: 0, after: 0, **speeds}
    else:
        for p in pts:
            for t in (p.co.x - 13, p.co.x - 1 + TOUCH):
                if before <= t < first or last < t <= after:
                    source[t] = p
                    values[t] = p.co.y
    if TOUCH not in values:
        raise ValueError(f"No heel key on {src.data_path}")
    if max(values.values()) - min(values.values()) < 1e-7:
        for dst in (up, down):
            dst.keyframe_points.clear()
            dst.keyframe_points.insert(1, values[before])
        return

    # Calculate automatic tangents once, with both sides of touchdown present.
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
    for dst, start, stop in ((up, before, TOUCH), (down, TOUCH, after)):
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


def stride(c):
    # Lean into the right foot, float across the centerline, catch on the left.
    c.mm(
        "Body",
        0,
        [(-2, -11), (1, -19), (6, -13), (24, 1), (40, 11), (46, 17), (48, 21), (52, 8)],
    )
    c.mm("Body", 1, [(-2, -6), (1, 1), (5, -4), (24, 0), (42, 2), (46, -4), (49, 5)])
    c.key(
        "Body",
        ".location",
        2,
        [
            (-4, 0.044),
            (-2, 0.020),
            (0, -0.008),
            (1.25, -0.054),
            (PUSH, lift(PUSH)),
            (APEX, lift(APEX)),
            (TOUCH, lift(TOUCH)),
            (47.8, -0.061),
            (49, -0.024),
            (50, 0.008),
            (53, 0.051),
            (54, 0.051),
        ],
        {0: -0.033, PUSH: velocity(PUSH), APEX: 0, TOUCH: velocity(TOUCH), 49: 0.035},
    )
    c.key(
        "Body",
        '["Extension.L"]',
        0,
        [(-2, 0.14), (1, 0.08), (5, 0.03), (12, 0), (39, 0.08), (46, 0.0)],
    )
    c.key(
        "Body",
        '["Extension.R"]',
        0,
        [(0, 0), (2, 0.02), (4, 0.18), (7, 0.14), (14, 0), (42, 0.11), (46, 0.10)],
    )
    c.rotate(
        "Hips",
        [
            (-2, 16, 3, 15),
            (1, 16, 4, 2),
            (4, 16, 3, -14),
            (10, 9, 0, -20),
            (22, 2, -3, -7),
            (30, 3, -4, -3),
            (39, 11, -4, -14),
            (43, 15, -4, -19),
            (46, 16, -3.5, -8),
            (48, 16, -4, 3),
            (51, 16, -2, 17),
        ],
    )

    # Each row is time, outward offset, ankle Y and height relative to the
    # body lift (millimeters), total pitch and residual ball roll (degrees).
    # The left knee lifts first. The right heel folds in behind it, then
    # swings under the body while the left leg opens for the catch.
    foot(
        c,
        "L",
        [
            (-2, 28, 158, 185, 97, 0),
            (0, 29, 85, 187, 44, 0),
            (1, 30, 52, 193, 26, 0),
            (2, 30, 17, 166, 12, 0),
            (3, 30, -9, 168, 5, 0),
            (5, 29, -74, 172, -13, 0),
            (8, 25, -136, 185, -28, 0),
            (12, 20, -148, 193, -35, 0),
            (17, 15, -116, 198, -31, 0),
            (23, 17, -77, 188, -24, 0),
            (27, 19, -64, 183, -20, 0),
            (32, 21, -79, 165, -18, 0),
            (36, 24, -129, 143, -23, 0),
            (40, 23, -197, 119, -32, 0),
            (43, 16, -223, 108, -35, 0),
            (44, 12, -225, 104, -32, 0),
            (45, 7, -211, 91, -23, 0),
        ],
    )
    foot(
        c,
        "R",
        [
            (4, 3, 206, 113, 54, 32),
            (5, 8, 226, 139, 72, 22),
            (7, 20, 240, 159, 98, 6),
            (10, 30, 206, 165, 107, 0),
            (14, 34, 140, 162, 84, 0),
            (19, 30, 62, 169, 53, 0),
            (24, 22, 9, 178, 27, 0),
            (29, 18, -20, 180, 13, 0),
            (33, 19, -4, 169, 17, 0),
            (38, 21, 65, 159, 40, 0),
            (42, 24, 134, 145, 64, 0),
            (44, 27, 144, 144, 69, 0),
            (46, 28, 95, 168, 44, 0),
            (47, 28, 55, 188, 23, 0),
            (48, 27, 17, 166, 8, 0),
            (49, 26, -28, 164, 3, 0),
            (50, 24, -69, 129, -4, 0),
        ],
    )


def foot(c, side, targets):
    sign = 1 if side == "L" else -1
    ankle, ball = Vector(LEG[2]), Vector(LEG[3])
    start = TOUCH if side == "L" else 0
    path = {}
    for j, heel, roll in ((0, -14, 0), (1, 0, 0), (2, 0, 9), (3, 0, 34)):
        path[start + j] = (
            0,
            HEEL_Y + j * SPEED / FPS,
            0,
            0,
            radians(heel),
            radians(roll),
        )
    # Estimated height on the loading and recovery beats outside free flight.
    height = {
        -2: 0.020,
        0: -0.008,
        1: -0.052,
        2: -0.042,
        47: -0.043,
        48: -0.060,
        49: -0.024,
        50: 0.008,
    }
    for t, spread, y, z, angle, roll in targets:
        pitch, roll = radians(angle), radians(roll)
        # Invert both pivots to key the sole control from the ankle path.
        delta = Euler((pitch - roll, 0, 0)).to_matrix() @ ball + Euler(
            (pitch, 0, 0)
        ).to_matrix() @ (ankle - ball)
        h = lift(t) if PUSH <= t <= TOUCH else height[t]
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
        speeds = {start + j: SPEED / FPS for j in range(4)} if i == 1 else {}
        c.key(
            name + "." + side, prop, axis, [(t, v[i]) for t, v in path.items()], speeds
        )
    c.mm(
        "Knee." + side,
        0,
        [(1, 0), (10, sign * 25), (24, sign * 9), (37, sign * 14), (46, 0)],
    )
    # The pole must rise with the pelvis. Give the folded leg more clearance.
    lead = side == "L"
    c.mm(
        "Knee." + side,
        2,
        [
            (2, 0),
            (6, 186 if lead else 140),
            (14, 598 if lead else 452),
            (23, 860 if lead else 735),
            (30, 786 if lead else 770),
            (39, 420),
            (46, 0),
        ],
    )


def upper_body(c):
    # Fold forward to load the stride. Open the chest as the leading knee
    # rises, curl over the feet, then reach into the next running step.
    c.rotate(
        "Spine",
        [
            (-4, 10, 0, -5),
            (1, 18, -2, 0),
            (6, 5, -1, 5),
            (12, 3, 1, 6),
            (24, 17, 3, 1),
            (30, 16, 2, 0),
            (39, 7, 0, 3),
            (46, 12, 1, 2),
            (48, 19, 2, -1),
            (52, 10, 1, -5),
        ],
    )
    c.rotate(
        "Chest",
        [
            (-3, 6, -1, -8),
            (1, 9, -2, 1),
            (7, 1, 0, 11),
            (13, 3, 2, 9),
            (22, 8, 2, 3),
            (29, 9, 0, -2),
            (40, 3, -3, 5),
            (46, 6, 2, 4),
            (49, 10, 3, -4),
            (53, 5, 0, -8),
        ],
    )
    c.rotate(
        "Neck",
        [
            (-3, -4, 0, 5),
            (1, -8, 1, -1),
            (7, -4, 0, -6),
            (17, -5, -1, -3),
            (25, -7, -2, -1),
            (36, -4, 1, -1),
            (46, -6, -1, -2),
            (49, -9, -2, 3),
            (53, -4, 0, 5),
        ],
    )
    c.rotate(
        "Head",
        [
            (-5, -6, 0, 5),
            (-1, -10, 2, 1),
            (4, -9, 2, -5),
            (10, -5, 0, -9),
            (17, -7, -4, -5),
            (25, -11, -6, -2),
            (32, -10, -4, 3),
            (39, -6, 1, -5),
            (46, -8, -2, -3),
            (49, -10, -4, 4),
            (54, -7, 0, 5),
        ],
    )
    # The eyes find the landing early. Let the grin return during the tuck.
    c.mm(
        "Face",
        2,
        [
            (-6, 9),
            (-2, 33),
            (6, 40),
            (15, -25),
            (22, -60),
            (30, -53),
            (39, -8),
            (46, 9),
            (50, 20),
            (54, 9),
        ],
    )
    c.key(
        "Face",
        '["Blink"]',
        0,
        [(-4, 0), (1, 0.21), (5, 0), (44, 0), (46, 0.15), (48, 0.42), (52, 0)],
    )
    c.key(
        "Face",
        '["Smile"]',
        0,
        [
            (-6, 1),
            (0, 0.24),
            (6, 0.45),
            (17, 1),
            (29, 1),
            (41, 0.55),
            (46, 0.32),
            (51, 0.92),
            (55, 1),
        ],
    )
    c.key(
        "Face",
        '["Open"]',
        0,
        [
            (-3, 0.63),
            (1, 0.21),
            (8, 0.84),
            (18, 1),
            (28, 0.95),
            (39, 0.5),
            (46, 0.32),
            (48, 0.17),
            (53, 0.87),
        ],
    )
    c.rotate(
        "Crest",
        [
            (-2, 0, 2, 0),
            (3, 12, 3, 0),
            (8, -6, 1, 0),
            (16, 1, -3, 0),
            (27, 12, -3, 0),
            (37, 4, 2, 0),
            (46, -6, 0, 0),
            (50, 18, -4, 0),
            (54, 3, -1, 0),
        ],
    )
    for s, side in SIDES:
        c.mm(
            "Brow." + side,
            2,
            [
                (-4, 0),
                (1, -6),
                (8, 9),
                (20, 13 + s * 2),
                (32, 9 - s * 3),
                (42, 2),
                (46, -3),
                (49, -8),
                (54, 2),
                (57, 0),
            ],
        )
        c.rotate(
            "Ear." + side,
            [
                (-3, 5, s * 2, 0),
                (2, -6, s * 9, 0),
                (8, 26, s * 2, 0),
                (16, 14, -s * 5, 0),
                (25 + s, 2, -s * 6, 0),
                (35, 1, s * 3, 0),
                (46, 18, s * 5, 0),
                (49, -11, s * 12, 0),
                (53, 14, s * 3, 0),
                (57, 5, s * 4, 0),
            ],
        )
        arms(c, s, side)


def arms(c, s, side):
    # Time, shoulder pitch on each side, spread, elbow flexion, wrist curl.
    # The right arm opposes the left knee. Both paws draw in at the apex,
    # then the elbows open to check the fall.
    beats = [
        (-4, -55, 76, 15, -60, -23),
        (1, 9, 26, 18, -56, -24),
        (6, 62, -44, 18, -58, -31),
        (10, 56, -59, 23, -49, -22),
        (16, 10, -43, 27, -57, -24),
        (23, -26, -31, 19, -65, -31),
        (28, -31, -23, 18, -68, -27),
        (34, -10, 3, 43, -49, -18),
        (40, 38, -19, 53, -28, -13),
        (44, 56, -36, 35, -45, -17),
        (46, 52, -28, 25, -55, -22),
        (49, 1, 27, 28, -59, -30),
        (52, -44, 67, 19, -60, -21),
    ]
    lead = s == 1
    c.mm(
        "Shoulder." + side,
        0,
        [
            (0, s * 15),
            (10, s * 21),
            (24, s * 9),
            (39, s * 32),
            (46, s * 18),
            (51, s * 14),
        ],
    )
    c.mm(
        "Shoulder." + side, 1, [(t, (l if lead else r) * 0.35) for t, l, r, *_ in beats]
    )
    c.mm(
        "Shoulder." + side,
        2,
        [
            (1, 3),
            (10, 17 if lead else 27),
            (24, 14),
            (40, 22),
            (46, 9),
            (49, -4),
            (53, 7),
        ],
    )
    c.rotate(
        "Arm." + side,
        [
            (t, a, -s * width, s * (min(0, a * 0.29) - 3))
            for t, l, r, width, _, _ in beats
            for a in [l if lead else r]
        ],
    )
    c.rotate(
        "Forearm." + side,
        [(t, flex + s * 3, s * 5, s * 9) for t, _, _, _, flex, _ in beats],
    )
    c.rotate("Paw." + side, [(t, curl, 0, s * 6) for t, *_, curl in beats])


def follow_through(c):
    # The tail trails the launch, clears the tucked feet in a long sweep,
    # floats up as the body drops, then settles after the heel catch.
    c.key(
        "Tail",
        '["Sweep"]',
        0,
        [
            (-2, 0.69),
            (3, 0.62),
            (10, 0.42),
            (21, 0.27),
            (33, 0.31),
            (43, 0.34),
            (46, 0.32),
            (49, 0.31),
            (56, 0.655),
        ],
    )
    c.rotate(
        "Tail",
        [
            (-2, 9, 0, -19),
            (2, 9, 0, -5),
            (8, 1, 0, 2),
            (16, 24, 0, -3),
            (21, 28, 0, -6),
            (26, 27, 0, -7),
            (36, 21, 0, -2),
            (43, 13, 0, 4),
            (46, 12, 0, -1),
            (51, 4, 0, -18),
            (56, 7, 0, -18),
        ],
    )
    for i, bend in enumerate((3, 0, -12, -11, -5, -2), 1):
        weight = (0, 0.35, 1, 1, 0.7, 0.45)[i - 1]
        c.rotate(
            f"Tail {i:02d}",
            [
                (-2, bend + 1, 0, 2),
                (3 + i * 0.5, bend + weight * 4, 0, 3),
                (7 + i * 0.75, bend - weight * 8, 0, 2),
                (17 + i, bend + weight * 3, 0, -3),
                (27 + i, bend + weight * 6, 0, -2),
                (37 + i, bend + weight * 3, 0, 2),
                (46, bend + weight * 4, 0, 0),
                (47 + i * 0.5, bend + weight * 7, 0, -3),
                (51 + i * 0.5, bend - weight * 6, 0, -2),
                (56, bend + weight, 0, 1),
            ],
        )


def clearance():
    """One rounded practice bar in Studio, independent of the character."""
    radius = HEIGHT / 2
    profile = [
        (0, radius, 0),
        (0.54, radius, 0),
        (0.56, radius, 1),
        (0.592, radius, 0),
        (0.644, radius, 1),
        (0.688, radius, 0),
    ]
    for j in range(1, 9):
        a = tau * j / 32
        profile.append((0.688 + 0.032 * sin(a), radius - 0.032 * (1 - cos(a)), 0))
    profile.extend(
        [(0.72, 0.163, 0), (0.72, 0.151, 1), (0.72, 0.142, 0), (0.72, 0.0, 2)]
    )
    verts, faces, slots = [], [], []
    n = 96
    for sign in (1, -1):
        previous = 0
        for j, (x, r, slot) in enumerate(profile):
            if sign == -1 and j == 0:
                continue
            start = len(verts)
            for i in range(1 if r == 0 else n):
                a = tau * i / n
                verts.append((sign * x, r * cos(a), r * sin(a)))
            if j == 0:
                continue
            for i in range(n):
                k, m = start + i, start + (i + 1) % n
                edge = (k, m) if r else (start,)
                faces.append(
                    ((previous + i, previous + (i + 1) % n) + edge[::-1])[::sign]
                )
                slots.append(slot)
            previous = start
    mesh = bpy.data.meshes.new(GAUGE)
    mesh.from_pydata(verts, [], faces)
    for name, color in (
        ("Spruce", (0.048, 0.213, 0.176, 1)),
        ("Cream", (0.96, 0.77, 0.435, 1)),
        ("Honey", (0.7, 0.321, 0.093, 1)),
    ):
        mat = bpy.data.materials.new("Jump | " + name)
        mat.diffuse_color = color
        if not mat.node_tree:
            mat.use_nodes = True
        shader = mat.node_tree.nodes["Principled BSDF"].inputs
        shader["Base Color"].default_value = color
        shader["Roughness"].default_value = 0.51
        mesh.materials.append(mat)
    for poly, index in zip(mesh.polygons, slots):
        poly.use_smooth = True
        poly.material_index = index
    obj = bpy.data.objects.new(GAUGE, mesh)
    bpy.data.collections["Studio"].objects.link(obj)
    obj.location.z = radius
    for prop in ("hide_render", "hide_viewport"):
        obj.driver_add(
            prop
        ).driver.expression = f"frame < {START} or frame >= {END + 1}"
    obj.driver_add(
        "location", 1
    ).driver.expression = f"(frame - {STRIKE + APEX}) * {SPEED} / {FPS}"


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
                    sp.region_3d.view_location = (0, 0.19, 0.9)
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
        """OTTIE   /   JUMP AND LANDING

Press Space for a running jump. Follow the right toes at 660, the tuck
at 681 and the left heel at 703. The knees give as the tail rises.
Set the Timeline preview to the range you want to play.

Timeline    Action          Local frames
627 - 732   Run into Jump and Landing, then back to Run
645 - 702   Jump              1 - 58
703 - 726   Landing           1 - 24

Jump 59 matches Landing 1. Landing 25 rejoins Run 1. Exclude duplicate
endpoints from playback. The airborne interval is 43 frames at 60 fps.
Root stays fixed. Body, both Foot IK controls and both knees carry the
arc. Studio > Jump | Clearance is a 42 cm reference moving at 8 m/s.
Keep Studio out of exports.

"""
        + old[old.index("Timeline    Action") :]
    )
    guide.cursor_set(0)


def view(shot):
    """Azimuth, elevation, target and square ortho scale for each review."""
    return {
        "leap": (-45, 7, (0, 0.218, 0.90), 2.18),
        "profile": (-90, 4, (0, 0.25, 0.90), 2.2),
        "chase": (180, 14, (0, 0, 0.90), 2.22),
        "front": (0, 5, (0, 0, 0.90), 2.14),
    }[shot]


def setup(scene, rig, jump, landing):
    track = rig.animation_data.nla_tracks.new()
    track.name = TRACK
    run = bpy.data.actions["Run"]
    for action, frame, first, count in (
        (run, START, 7, JUMP - START),
        (jump, JUMP, 1, LAND - JUMP),
        (landing, LAND, 1, EXIT - LAND),
        (run, EXIT, 1, END + 1 - EXIT),
    ):
        clip = track.strips.new(action.name, frame, action)
        clip.action_frame_end = first + count
        clip.action_frame_start = first
        clip.frame_start = frame
        clip.frame_end = frame + count
        clip.extrapolation = "NOTHING"
        clip.select = False
    for label, frame in (
        ("Jump", JUMP),
        ("Push R", STRIKE + PUSH),
        ("Tuck", int(STRIKE + APEX)),
        ("Landing", LAND),
        ("Run", EXIT),
    ):
        scene.timeline_markers.new(label, frame=frame)
    scene.name = "Ottie | Jump and Landing"
    scene.frame_end = scene.frame_preview_end = END
    scene.frame_preview_start = START
    scene.render.filepath = "//../../.work/jump/studio/"
    clearance()
    cam = bpy.data.objects.new(CAMERA, bpy.data.cameras.new(CAMERA))
    bpy.data.collections["Studio"].objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.passepartout_alpha = 1
    cam.hide_set(True)
    az, el, target, scale = view("leap")
    a, b = map(radians, (az, el))
    direction = Vector((sin(a) * cos(b), cos(a) * cos(b), -sin(b)))
    cam.data.ortho_scale = scale
    cam.location = Vector(target) - 4 * direction
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.timeline_markers.new("Run up", frame=START).camera = cam
    scene.frame_set(START)
    workspace(scene)


def isolate_dodge():
    """Restore the earlier preview in memory while keeping all strips intact."""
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
        raise ValueError("Use the saved jump preview in a fresh background session.")
    scene.frame_preview_start = DODGE_START
    scene.frame_preview_end = scene.frame_end = DODGE_END
    scene.frame_set(DODGE_START)


def build():
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    if not bpy.app.background or (
        (scene.frame_start, scene.frame_end) != (1, DODGE_END)
        or scene.camera.name != DODGE_CAMERA
        or scene.render.fps / scene.render.fps_base != FPS
        or rig.animation_data.action
        or set(rig.animation_data.nla_tracks.keys())
        != {"Run", "Idle + Ready", "Dodges"}
        or any(name in bpy.data.actions for name in ("Jump", "Landing"))
    ):
        raise ValueError("Start with the saved dodge preview in Blender background.")
    c = Leap(rig)
    stride(c)
    upper_body(c)
    follow_through(c)
    setup(scene, rig, *c.finish())
    WORK.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "animation.blend"), compress=True)


if __name__ == "__main__":
    build()
