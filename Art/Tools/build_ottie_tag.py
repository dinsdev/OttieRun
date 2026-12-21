"""Stop on a playful shoulder tag. The last pose is the end of the chase."""

import sys
from itertools import pairwise
from math import radians
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_ottie_trip as trip
from build_ottie_dodge import curves, keyed
from build_ottie_run import FPS, SPEED, STRIKE
from ottie_motion import RunTransition, review_camera, review_track, workspace
from ottie_rig import RIG, SIDES, prop

WORK = TOOLS.parents[1] / ".work/tag"
TRACK = "Tag"
CAMERA = "Tag | Shoulder"
START = trip.END + 2
TAP = START + 18
END = START + 179
DURATION = END + 1 - TAP
BRAKE, STOP = 3, 25


def ground(t):
    """Distance and speed relative to the tap. Decelerate after pushing off."""
    dt = min(t, STOP)
    span = STOP - BRAKE
    braking = max(0, dt - BRAKE)
    return (
        SPEED / FPS * (dt - braking**2 / (2 * span)),
        SPEED / FPS * (1 - braking / span),
    )


def one_shot(c):
    """Match Run at the left heel, including the incoming velocity. Finish at rest."""
    action = c.run.copy()
    action.name = TRACK
    action.use_cyclic = False
    action.use_fake_user = True
    action.frame_end = DURATION + 1
    for src, dst in zip(curves(c.run), curves(action), strict=True):
        address = (src.data_path, src.array_index)
        pts = src.keyframe_points
        if address not in c.keys:
            if len(pts) != 1:
                raise ValueError(f"Missing motion for {address}")
            continue
        values, speeds = c.keys.pop(address)
        if not 0 < min(values) <= max(values) <= DURATION:
            raise ValueError(address)
        for mod in list(dst.modifiers):
            dst.modifiers.remove(mod)
        first = pts[0]
        direction = first.handle_right - first.co
        slope = direction.y / direction.x if len(pts) > 1 else 0
        values[0] = first.co.y
        values[DURATION] = values[max(values)]
        if max(values.values()) - min(values.values()) < 1e-7:
            dst.keyframe_points.clear()
            dst.keyframe_points.insert(1, first.co.y)
            continue
        keyed(
            dst,
            [(t + 1, v) for t, v in sorted(values.items())],
            {1: slope, **{1 + t: v for t, v in speeds.items()}, DURATION + 1: 0},
        )
    if c.keys:
        raise ValueError(f"Unknown motion channels {c.keys.keys()}")
    return action


def gasp(rig, action):
    """Draw the corners in under the cheeks. Keep the teeth and frames rigid."""
    # The open mouth in Run is a broad grin even with the corners relaxed.
    # A separate shape lets Tag round the opening without changing the earlier
    # facial poses. The rig object owns this channel on the Tag strip alone.
    prop(rig, "Gasp", "Round the open mouth for the shoulder tag")
    curve = curves(action).new('["Gasp"]', index=0, group_name="Face")
    keys = [
        (0, 0),
        (2, 0),
        (6, 0.9),
        (10, 1),
        (18, 1),
        (26, 0.78),
        (39, 0.93),
        (48, 0.87),
        (59, 0.59),
        (68, 0.08),
        (74, 0),
        (DURATION, 0),
    ]
    keyed(curve, [(t + 1, v) for t, v in keys], {1: 0, DURATION + 1: 0})
    gasp_shapes(rig)


def gasp_shapes(rig):
    for name in ("Smile.L", "Smile.R", "Inside smile", "Tongue"):
        obj = bpy.data.objects[name]
        shape = obj.shape_key_add(name="Gasp", from_mix=False)
        if name.startswith("Smile."):
            for p in shape.data:
                p.co.y += 0.035
        else:
            # Match the width of the tongue to the opening, retaining the
            # muzzle's curvature as the sides draw together.
            wide = obj.data.shape_keys.key_blocks["Open 4"]
            for p, q in zip(shape.data, wide.data, strict=True):
                x = q.co.x
                width = 0.37 + 0.24 * min(1, max(0, (0.747 - q.co.z) / 0.043))
                p.co.x -= (1 - width) * x
                p.co.y -= 1.23 * (x * x - (width * x) ** 2) + 0.0018
        # The default two mapping keys snap near-zero and near-one values
        # to the endpoints. Pass the property straight through at subframes.
        mapping = shape.driver_add("value")
        mapping.keyframe_points.clear()
        driver = mapping.driver
        driver.type = "AVERAGE"
        variable = driver.variables.new()
        variable.type = "SINGLE_PROP"
        target = variable.targets[0]
        target.id = rig
        target.data_path = '["Gasp"]'


def step(c, side, air, contacts, turns):
    # Sole origins move by the same integral as the marks. A turn happens
    # only in flight, with the knee diamond following the new toe direction.
    path = {}
    speeds = {}
    for start, spread, y, rocks in contacts:
        for i, (heel, roll) in enumerate(rocks):
            t = start + i
            if t == 0:  # The first key and velocity come from Run.
                continue
            travel, speeds[t] = ground(t)
            path[t] = (
                spread / 1000,
                y + travel - ground(start)[0],
                0,
                0,
                radians(heel),
                radians(roll),
            )
    c.foot(side, (), air, glide=path, ground_speeds=speeds)
    c.key("Foot IK." + side, ".rotation_euler", 2, [(t, radians(a)) for t, a in turns])


def braking(c):
    # The left heel at time zero is already in Run. Keep its push, take
    # a shorter step on the right, then set down left and open the right toe.
    step(
        c,
        "L",
        [
            (4, 4, 210, 137, 50, 35),
            (5, 12, 233, 183, 74, 26),
            (7, 23, 226, 199, 102, 3),
            (9, 31, 168, 203, 85, 0),
            (11, 35, 119, 169, 46, 0),
            (13, 38, 62, 127, 19, 0),
            (16, 21, -66, 139, -4, 0),
            (18, 3, -145, 136, -20, 0),
            (20, -13, -151, 100, -18, 0),
        ],
        [
            (0, 0, STRIKE, ((-14, 0), (0, 0), (0, 9), (0, 34))),
            (21, -17, -0.137, ((-11, 0), (-4, 0), (0, 0), (0, 0), (0, 0))),
        ],
        [(13, 0), (17, -8), (21, -22)],
    )
    step(
        c,
        "R",
        [
            (2, 31, 4, 132, 9, 0),
            (4, 27, -99, 145, -12, 0),
            (6, 16, -183, 165, -29, 0),
            (8, 7, -226, 147, -33, 0),
            (9, 3, -216, 111, -23, 0),
            (16, 3, 198, 141, 43, 28),
            (18, 15, 197, 182, 63, 14),
            (21, 30, 169, 189, 62, 0),
            (23, 41, 141, 162, 39, 0),
            (26, 33, 76, 115, 8, 0),
            (29, 9, 65, 89, -8, 0),
            (30, -5, 74, 77, -6, 0),
        ],
        [
            (10, 0, STRIKE, ((-14, 0), (-5, 0), (0, 0), (0, 3), (0, 14), (0, 30))),
            (31, 16, 0.081, ((-4, 0), (0, 0))),
        ],
        [(17, 0), (22, -9), (27, -35), (31, -49)],
    )
    for side, offset, depth, stretch in (
        (
            "L",
            -143,
            59,
            [
                (2, 0),
                (4, 0.14),
                (7, 0.15),
                (10, 0.06),
                (12, 0.01),
                (14, 0.025),
                (19, 0),
            ],
        ),
        (
            "R",
            -213,
            142,
            [(2, 0.06), (6, 0.10), (9, 0.03), (12, 0), (16, 0.09), (20, 0.05), (25, 0)],
        ),
    ):
        c.key("Body", f'["Extension.{side}"]', 0, stretch)
        c.mm(
            "Knee." + side,
            0,
            [(11, 0), (19, offset * 0.1), (32, offset * 0.88), (45, offset)],
        )
        c.mm("Knee." + side, 1, [(15, 0), (28, depth * 0.68), (42, depth)])

    c.mm(
        "Body",
        0,
        [
            (2, 19),
            (6, 13),
            (11, -26),
            (14, -32),
            (17, -15),
            (22, 36),
            (26, 39),
            (31, -14),
            (36, -26),
            (48, -16),
            (62, -12),
            (83, 23),
            (102, 30),
            (118, 22),
            (139, -14),
            (154, -19),
            (162, -16),
        ],
    )
    c.mm(
        "Body",
        1,
        [
            (2, 3),
            (6, 3),
            (10, 1),
            (14, 13),
            (20, 4),
            (24, -22),
            (32, 12),
            (39, 18),
            (49, 7),
            (68, 4),
            (82, -22),
            (101, -14),
            (116, -8),
            (142, 10),
            (162, 7),
        ],
    )
    c.mm(
        "Body",
        2,
        [
            (1, -39),
            (2, -44),
            (4, 23),
            (7, 65),
            (8, 58),
            (10, -7),
            (12, -54),
            (14, -26),
            (17, 29),
            (19, 26),
            (21, -9),
            (23, -46),
            (27, -12),
            (31, -18),
            (34, -38),
            (43, 3),
            (50, -14),
            (59, -8),
            (70, -18),
            (83, -26),
            (93, -10),
            (102, -23),
            (110, 4),
            (117, -10),
            (123, -6),
            (133, -22),
            (145, -4),
            (156, -14),
            (162, -12),
        ],
    )
    c.rotate(
        "Body",
        [
            (16, 0, 0, 0),
            (21, 0, 0, -8),
            (31, 0, 0, -32),
            (44, 0, 0, -39),
            (59, 0, 0, -36),
            (82, 0, 0, -33),
            (108, 0, 0, -39),
            (130, 0, 0, -37),
            (150, 0, 0, -38),
        ],
    )
    c.rotate(
        "Hips",
        [
            (2, 16, -4, 4),
            (6, 16, -2, 21),
            (10, 13, 3, 12),
            (14, 9, 4, -6),
            (19, 10, 0, -10),
            (22, 6, -4, -4),
            (28, 8, -3, 2),
            (34, 3, 3, -3),
            (46, -1, 1, -2),
            (68, 1, 2, 1),
            (85, 4, -2, 4),
            (109, 0, -3, 0),
            (133, 3, 1, 2),
            (152, 0, 2, -1),
            (162, 1, 2, 0),
        ],
    )


def reaction(c):
    # Right shoulder folds first, ears and crown follow. Keep the neck quiet
    # relative to the grip during the little nod that pushes up the glasses.
    c.rotate(
        "Spine",
        [
            (2, 12, -3, 4),
            (4, 14, -5, 8),
            (9, -1, 0, 4),
            (13, -6, 3, -1),
            (19, 0, 3, 0),
            (24, 6, -1, 2),
            (30, 3, -2, -4),
            (41, -3, -1, -20),
            (50, -4, -2, -23),
            (63, -2, -2, -21),
            (78, 3, 3, -16),
            (92, 0, 4, -23),
            (103, 4, 4, -24),
            (111, -4, 2, -25),
            (120, -1, 1, -24),
            (134, 2, -1, -20),
            (146, -4, -1, -22),
            (162, -3, -1, -21),
        ],
    )
    c.rotate(
        "Chest",
        [
            (2, 6, -7, 7),
            (4, 7, -9, 9),
            (8, -4, 1, 0),
            (12, -9, 5, -6),
            (17, -2, 2, -3),
            (23, 4, -2, 0),
            (28, 1, -3, -9),
            (40, -4, 0, -29),
            (49, -2, 2, -32),
            (59, -3, 1, -28),
            (75, 3, 1, -24),
            (89, 2, -2, -29),
            (102, 4, -3, -31),
            (110, -4, -5, -33),
            (118, -1, -4, -31),
            (132, 3, -1, -24),
            (144, -2, 0, -30),
            (162, -2, 1, -29),
        ],
    )
    c.rotate(
        "Neck",
        [
            (3, -3, 3, -3),
            (7, -2, 0, -1),
            (13, 4, -1, 4),
            (21, -3, 0, 0),
            (26, -2, 0, -8),
            (37, -1, 0, -23),
            (46, 1, 0, -21),
            (67, 1, 1, -21),
            (79, 0, 2, -9),
            (91, 0, 0, 0),
            (126, 0, 0, 0),
            (136, -1, 2, -12),
            (145, 0, 0, -20),
            (162, 0, 0, -18),
        ],
    )
    c.rotate(
        "Head",
        [
            (2, -6, 3, -3),
            (5, 5, 5, -6),
            (10, -5, -3, -3),
            (14, 3, -7, 3),
            (19, -3, -5, 4),
            (23, 2, -1, 2),
            (29, -5, 2, -19),
            (38, -3, -3, -44),
            (45, 4, -6, -42),
            (55, 1, -4, -40),
            (66, 7, -11, -38),
            (75, 11, -9, -27),
            (86, 1, -2, -4),
            (91, 0, 0, 0),
            (126, 0, 0, 0),
            (133, 5, -3, -20),
            (144, 0, -12, -39),
            (153, 4, -9, -35),
            (162, 3, -10, -36),
        ],
    )
    c.rotate(
        "Crest",
        [
            (2, 5, -2, 0),
            (6, 19, -8, -3),
            (10, -15, 0, 4),
            (15, 13, 5, 3),
            (21, -6, -3, -2),
            (26, 9, -1, 7),
            (34, -7, 3, 11),
            (44, 9, -4, -7),
            (55, -4, 2, 3),
            (68, 3, -2, 0),
            (78, -4, 2, -6),
            (93, 5, 1, 2),
            (105, -5, 3, 1),
            (114, 8, -2, 0),
            (123, -2, 0, 0),
            (136, -6, 1, 5),
            (146, 5, -1, -5),
            (154, -2, -1, 1),
            (162, 0, 0, 0),
        ],
    )
    # Let the eyes arrive before the nose. Look down for a beat on the grin
    # and find Luna again as the right paw peels away from the temple.
    c.mm(
        "Face",
        0,
        [
            (4, 0),
            (10, -24),
            (19, -17),
            (24, -108),
            (36, -108),
            (46, -53),
            (58, -58),
            (64, -21),
            (76, -18),
            (82, -87),
            (98, -80),
            (106, -40),
            (116, -53),
            (122, -54),
            (127, -106),
            (140, -65),
            (151, -40),
            (162, -46),
        ],
    )
    c.mm(
        "Face",
        2,
        [
            (2, 8),
            (6, -26),
            (12, 20),
            (20, 3),
            (24, 11),
            (38, 19),
            (46, 7),
            (57, 10),
            (64, -43),
            (73, -47),
            (83, 26),
            (101, 28),
            (111, 17),
            (119, 8),
            (128, 23),
            (141, 16),
            (152, 10),
            (162, 12),
        ],
    )
    c.key(
        "Face",
        '["Blink"]',
        0,
        [
            (1, 0),
            (3, 0.96),
            (4, 1),
            (6, 1),
            (10, 0),
            (23, 0),
            (27, 0.19),
            (31, 0),
            (58, 0),
            (63, 0.28),
            (73, 0.14),
            (80, 0),
            (100, 0),
            (106, 0.37),
            (109, 0.84),
            (111, 0.89),
            (117, 0.04),
            (123, 0),
            (133, 0),
            (137, 0.22),
            (142, 0),
        ],
    )
    c.key(
        "Face",
        '["Smile"]',
        0,
        [
            (1, 0.99),
            (5, -0.45),
            (11, -0.91),
            (17, -0.74),
            (26, -0.64),
            (44, -0.36),
            (54, -0.31),
            (63, 0.12),
            (72, 0.7),
            (82, 0.96),
            (106, 0.76),
            (118, 0.97),
            (133, 0.79),
            (146, 1),
            (162, 0.96),
        ],
    )
    c.key(
        "Face",
        '["Open"]',
        0,
        [
            (2, 0.36),
            (4, 0.09),
            (11, 1),
            (16, 0.96),
            (25, 0.52),
            (35, 0.37),
            (43, 0.47),
            (57, 0.29),
            (64, 0.08),
            (71, 0.16),
            (80, 0.56),
            (88, 0.59),
            (99, 0.39),
            (110, 0.2),
            (120, 0.43),
            (134, 0.24),
            (146, 0.73),
            (157, 0.53),
            (162, 0.54),
        ],
    )
    for s, side in SIDES:
        d = 2 if s == 1 else 0
        c.mm(
            "Brow." + side,
            2,
            [
                (1, 2),
                (4, -10),
                (11, 17),
                (17, 14),
                (24, 12 - 4 * s),
                (35, 13 - 3 * s),
                (46, 10 + 6 * s),
                (57, 8 + 6 * s),
                (67, 2 + 5 * s),
                (79, 8 + 6 * s),
                (96, 6 + 7 * s),
                (110, -5 + 4 * s),
                (120, 11 + 3 * s),
                (135, 4 - 2 * s),
                (145, 11 + 4 * s),
                (162, 8 + 4 * s),
            ],
        )
        c.key(
            "Brow." + side,
            ".rotation_euler",
            1,
            [
                (t, s * radians(a))
                for t, a in (
                    (1, 0),
                    (6, 11),
                    (14, 4),
                    (28, 7),
                    (46, 2),
                    (61, 13),
                    (76, 16),
                    (93, 12),
                    (111, 7),
                    (121, 13),
                    (139, 11),
                    (151, 8),
                    (162, 10),
                )
            ],
        )
        c.rotate(
            "Ear." + side,
            [
                (2, 10, s * 4, 0),
                (5 + d, 23, s * 11, -6 * s),
                (10 + d, -13, -5 * s, 5 * s),
                (16 + d, 12, s * 6, 0),
                (21 + d, 1, -s, 0),
                (26 + d, -12 if s < 0 else 7, -8 * s, 7 * s),
                (36 + d, 2, 4 * s, 0),
                (46 + d, -11, -6 * s, 4 * s),
                (54 + d, -4, -3 * s, 0),
                (67 + d, 12, 10 * s, -5 * s),
                (78 + d, 7, 7 * s, 0),
                (89 + d, -3, -4 * s, 0),
                (103 + d, 6, 4 * s, 0),
                (113 + d, -8, -4 * s, 0),
                (121 + d, 4, 3 * s, 0),
                (137 + d, 8, 5 * s, 4 * s),
                (146 + d, -7, -4 * s, -3 * s),
                (156 + d, 1, 3 * s, 0),
                (162, 0, s, 0),
            ],
        )


def right_lift(c, name, angles, wind, loose):
    """Use the fitted right-hand grip in Ready. Swing in from the side."""
    pb = c.pose[name]
    path = ".rotation_quaternion"
    grip = Quaternion(
        tuple(
            curves(bpy.data.actions["Ready"])
            .find(pb.path_from_id() + path, index=i)
            .evaluate(43)
            for i in range(4)
        )
    ).normalized()
    basis = pb.bone.matrix_local.to_3x3()

    def local(angles):
        turn = Euler(tuple(map(radians, angles))).to_matrix()
        return (basis.inverted() @ turn @ basis).to_quaternion()

    start, finish = local(wind), local(loose)
    poses = [
        *((t, local(a)) for t, *a in angles if t < 81),
        (81, start),
        (88, start.slerp(grip, 0.29)),
        (95, start.slerp(grip, 0.84)),
        (101, grip),
        (120, grip),
        (126, grip.slerp(finish, 0.13)),
        (136, grip.slerp(finish, 0.77)),
        (144, finish),
        *((t, local(a)) for t, *a in angles if t > 144),
    ]
    for (_, a), (_, b) in pairwise(poses):
        if a.dot(b) < 0:
            b.negate()
    for i in range(4):
        c.key(name, path, i, [(t, q[i]) for t, q in poses])


def paws(c):
    # The hit compresses just the right side. Let both elbows fly out past
    # the silhouette, the left a fraction earlier than the tapped shoulder.
    lift = [(104, 0), (110, 8.4), (115, 5.1), (118, 6)]
    c.mm("Glasses", 2, [(101, 0), *lift, (125, 6), (142, 0)])
    for s, side in SIDES:
        left = side == "L"
        d = 0 if left else 2
        # Beat, swing, spread, yaw, flexion, wrist.
        beats = [
            (2, 12 if left else 8, 14, -12, -60, -24),
            (4, 31 if left else -13, 27, 2, -45, -24),
            (8 + d, -6, 78, 6 if left else 21, -15, -2),
            (12 + d, -5, 92 if left else 85, 10 if left else 29, -14, 12),
            (18 + d, -9, 77, 5 if left else 25, -27, 4),
            (24 + d, -14, 76, 4 if left else 18, -21, 9),
            (34 + d, -14 if left else -26, 32, -4, -34, -4),
            (45 + d, 11 if left else -35, 9, 4, -19 if left else -36, -12),
            (57 + d, 6 if left else -24, 8, 1, -16 if left else -25, -7),
            (73 + d, -4 if left else 4, 11, -3, -19, -6),
            (87, -22, 9, -8, -32, -9),
            (102, -32, 7, -9, -43, -5),
            (114, -25, 10, -7, -34, -8),
            (128, -16, 8, 0, -28, -11),
            (141, 8, 7, 1, -18, -5),
            (152, 10 if left else -26, 7, 1, -17 if left else -30, -10),
            (162, 7 if left else -22, 6, 2, -16 if left else -29, -9),
        ]
        shoulder = "Shoulder." + side
        c.mm(
            shoulder,
            0,
            [
                (2, s * 13),
                (6 + d, s * 35),
                (12 + d, 65 if left else -56),
                (24 + d, s * 45),
                (37 + d, s * 19),
                (48 + d, s * 7),
                (72, s * 3),
                *(
                    [(89, 6), (120, 9), (148, 2)]
                    if left
                    else [
                        (81, -5),
                        (92, -63),
                        (95, -81),
                        (101, -71),
                        (120, -71),
                        (131, -70),
                        (141, -15),
                        (152, -5),
                    ]
                ),
            ],
        )
        c.mm(
            shoulder,
            1,
            [
                (3, 9 if left else -19),
                (10 + d, -13),
                (22 + d, -9),
                (38 + d, -4),
                (52, 6 if left else -8),
                (73, 0),
                *(
                    [(96, -17), (119, -12), (148, 7)]
                    if left
                    else [
                        (81, 13),
                        (90, 2),
                        (101, 31),
                        (120, 31),
                        (135, 10),
                        (148, -7),
                    ]
                ),
            ],
        )
        c.mm(
            shoulder,
            2,
            [
                (3, 10 if left else -33),
                (6, 17 if left else -12),
                (12 + d, 47 if left else 36),
                (18 + d, 24),
                (24 + d, 25),
                (39 + d, -3),
                (51 + d, 4),
                (69 + d, -7),
                *(
                    [(87, 0), (101, 7), (116, 3), (135, -5), (150, 3), (162, 1)]
                    if left
                    else [
                        (81, -4),
                        (94, 26),
                        (101, 58),
                        *((t, 58 + z) for t, z in lift),
                        (120, 64),
                        (130, 27),
                        (143, -3),
                        (152, 4),
                        (162, 2),
                    ]
                ),
            ],
        )
        for bone, angles, wind, loose in (
            (
                "Arm",
                [(t, a, -s * w, s * yaw) for t, a, w, yaw, _, _ in beats],
                (19, 8, 6),
                (-14, 13, 0),
            ),
            (
                "Forearm",
                [
                    (t, flex, s * (4 - max(0, w - 55) * 0.79), 7 * s)
                    for t, _, w, _, flex, _ in beats
                ],
                (-26, 0, 0),
                (-28, 0, 0),
            ),
            (
                "Paw",
                [(t, curl, 0, 4 * s) for t, *_, curl in beats],
                (-13, 0, 4),
                (-14, 0, 0),
            ),
        ):
            name = bone + "." + side
            if left:
                c.rotate(name, angles)
            else:
                right_lift(c, name, angles, wind, loose)


def tail(c):
    # A wave runs out along the six joints. Counter the turn with a broader
    # curl, then let the tuft bob once more with the push on the glasses.
    c.key(
        "Tail",
        '["Sweep"]',
        0,
        [
            (2, 0.31),
            (6, 0.39),
            (13, 0.65),
            (18, 0.60),
            (24, 0.42),
            (33, 0.30),
            (46, 0.19),
            (58, 0.25),
            (74, 0.35),
            (88, 0.28),
            (102, 0.20),
            (119, 0.15),
            (138, 0.29),
            (151, 0.22),
            (162, 0.19),
        ],
    )
    c.rotate(
        "Tail",
        [
            (2, 7, 0, -9),
            (6, 5, 0, 0),
            (10, 16, 0, 1),
            (14, 21, 0, -4),
            (20, 9, 0, -6),
            (25, 16, 0, -9),
            (33, 9, 0, 1),
            (44, 13, 0, 7),
            (58, 9, 0, 2),
            (75, 6, 0, -1),
            (91, 11, 0, 4),
            (106, 7, 0, 0),
            (119, 12, 0, 2),
            (133, 7, 0, 4),
            (145, 12, 0, 1),
            (162, 9, 0, 2),
        ],
    )
    for j, (bend, weight) in enumerate(
        zip((3, 0, -12, -11, -5, -2), (0.1, 0.5, 1, 1, 0.72, 0.45)), 1
    ):
        d = j * 0.76
        c.rotate(
            f"Tail {j:02d}",
            [
                (2, bend + 2, 0, -1),
                (4 + d, bend - 4 * weight, 0, -3),
                (10 + d, bend + 9 * weight, 0, -1),
                (17 + d, bend - 5 * weight, 0, 3),
                (23 + d, bend + 7 * weight, 0, 1),
                (30 + d, bend * 0.38 - 3 * weight, 0, -2),
                (39 + 2 * d, 3 * weight, 0, 2),
                (49 + 2 * d, -2 * weight, 0, 1),
                (60 + 2 * d, weight, 0, -1),
                (76 + 2 * d, -1.7 * weight, 0, 1),
                (92 + 2 * d, 2 * weight, 0, 0),
                (105 + d, -2 * weight, 0, 1),
                (113 + d, 3 * weight, 0, 1),
                (122 + d, -weight, 0, -1),
                (136 + 2 * d, 1.7 * weight, 0, -1),
                (147 + 2 * d, -1.3 * weight, 0, 1),
                (162, 0.5 * weight, 0, 0),
            ],
        )


def view(shot, t=0):
    if shot == "front":
        if t < 32:
            return (19, 5, (-0.055, 0.036, 0.793), 1.25)

        # Move far enough to see the second pupil past the rim while he
        # adjusts the glasses. Settle back for the grin over his shoulder.
        def ease(start, stop):
            u = min(1, max(0, (t - start) / (stop - start)))
            return u * u * (3 - 2 * u)

        az = 135 - 21 * ease(51, 86) + 26 * ease(117, 148)
        return (az, 6, (0, 0.045, 0.815), 1.015)
    return {
        "tag": (39, 6, (0, 0.235, 0.617), 1.61),
        "profile": (90, 6, (0, 0.18, 0.617), 1.85),
        "chase": (180, 14, (0.207, 0.04, 0.62), 1.7),
    }[shot]


def camera(scene):
    # Follow his turn once the paws have opened. The marks and the fixed
    # cameras used to review the footwork are separate from this shot.
    opening = view("tag")
    review_camera(scene, CAMERA, opening, START, "Approach")
    cam = scene.camera
    pivot = bpy.data.objects.new("Studio | Tag pivot", None)
    bpy.data.collections["Studio"].objects.link(pivot)
    pivot.hide_set(True)
    cam.parent = pivot
    cam.location = (0, -4, 0)
    cam.rotation_euler = (radians(90), 0, 0)
    for t, az, el, target in [
        (14, *opening[:3]),
        (67, 125, 7, (0.185, 0.216, 0.606)),
    ]:
        pivot.location = target
        pivot.rotation_euler = (-radians(el), 0, -radians(az))
        for path in ("location", "rotation_euler"):
            pivot.keyframe_insert(path, frame=TAP + t)
    pivot.animation_data.action.name = "Studio | Tag orbit"
    scene.frame_set(START)


INTRO = """OTTIE   /   TAG

Press Space for a run into the tag. The right shoulder dips at
946, both paws fly up and Ottie looks back. The right paw nudges
the glasses up at 1056. The last pose cuts back to the approach.

Timeline    Action          Local frames
928 - 945   Run               7 - 24
946 - 1107  Tag               1 - 162

Tag starts on the left heel. Hold key 163 to stay on the grin.
Root stays fixed. Body turns over the planted feet. Use the rig's Gasp
property for the round mouth before the grin. Keep the shoulder
and glasses together during the lift. Omit Studio from exports.
Select Tag in Animation and press Tab over the strip to edit its keys.

"""


def build():
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    if not bpy.app.background or (
        (scene.frame_start, scene.frame_end) != (1, trip.END)
        or not scene.use_preview_range
        or (scene.frame_preview_start, scene.frame_preview_end)
        != (trip.START, trip.END)
        or scene.frame_current != trip.START
        or scene.camera.name != trip.CAMERA
        or scene.render.fps / scene.render.fps_base != FPS
        or rig.animation_data.action
        or set(rig.animation_data.nla_tracks.keys())
        != {
            "Run",
            "Idle + Ready",
            "Dodges",
            "Jump + Landing",
            "Slide",
            trip.TRACK,
        }
        or TRACK in bpy.data.actions
    ):
        raise ValueError("Open the saved Trip and Recovery preview in background.")
    c = RunTransition(rig)
    braking(c)
    reaction(c)
    paws(c)
    tail(c)
    action = one_shot(c)
    gasp(rig, action)
    review_track(
        rig,
        TRACK,
        (
            (c.run, START, 7, TAP - START),
            (action, TAP, 1, DURATION),
        ),
    )
    for t, label in [
        (0, "Tag R"),
        (4, "Blink"),
        (10, "Brake R"),
        (14, "Paws up"),
        (21, "Plant L"),
        (31, "Plant R"),
        (46, "Look back"),
        (74, "Grin"),
        (101, "Touch R"),
        (110, "Lift"),
        (120, "Release"),
        (146, "Caught"),
    ]:
        scene.timeline_markers.new(label, frame=TAP + t)
    scene.name = "Ottie | Tag"
    scene.frame_end = scene.frame_preview_end = END
    scene.frame_preview_start = START
    scene.render.filepath = "//../../.work/tag/studio/"
    camera(scene)
    workspace(scene, INTRO, view("tag")[2])
    WORK.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "animation.blend"), compress=True)


if __name__ == "__main__":
    build()
