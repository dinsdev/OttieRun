"""Idle and Ready on the existing rig. Work on a draft, never overwrite the input."""

import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot
from mathutils import Euler, Quaternion, Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_run import FPS, FRAMES
from ottie_poses import channels, controls, test_pose, turn
from ottie_rig import RIG, SIDES

WORK = TOOLS.parents[1] / ".work/ready"
IDLE, READY = 264, 216
START = {"Run": 1, "Idle": FRAMES + 1, "Ready": FRAMES + IDLE + 1}
END = FRAMES + IDLE + READY
TRACK = "Idle + Ready"
CAMERAS = ("Idle | Portrait", "Ready | Look back")
GRIP = (35, 60)


class Clip:
    """Sparse control keys in local time. Tick 0 is Blender frame 1."""

    def __init__(self, rig, name, duration, cyclic=False):
        self.pose = rig.pose.bones
        self.duration = duration
        self.cyclic = cyclic
        self.action = action = bpy.data.actions.new(name)
        action.use_fake_user = True
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, duration + 1
        action.use_cyclic = cyclic
        slot = action.slots.new(rig.id_type, rig.name)
        self.bag = action_ensure_channelbag_for_slot(action, slot)
        # Both clips must also work after a shelf pose or a running stride.
        self.rest = {
            (bone.name, path, index): value
            for bone in controls(rig)
            if bone.name != "Root"
            for path, index, value in channels(bone)
        }

    def curve(self, bone, path, index, keys, speed=0):
        address = (bone, path, index)
        if address not in self.rest or keys[0][0] != 0:
            raise ValueError(address)
        del self.rest[address]
        if max(y for _, y in keys) - min(y for _, y in keys) < 1e-7:
            keys = keys[:1]
        elif keys[-1][0] < self.duration:
            keys = [*keys, (self.duration, keys[0][1])]
        if keys[-1][0] > self.duration or keys[0][1] != keys[-1][1]:
            raise ValueError(f"Unmatched endpoints for {bone} {path}")
        curve = self.bag.fcurves.new(
            self.pose[bone].path_from_id() + path, index=index, group_name=bone
        )
        curve.auto_smoothing = "NONE"
        pts = curve.keyframe_points
        pts.add(len(keys))
        for p, (t, y) in zip(pts, keys):
            p.co = (1 + t, y)
            p.interpolation = "BEZIER"
            p.handle_left_type = p.handle_right_type = "AUTO_CLAMPED"
        if len(keys) == 1:
            curve.update()
            return
        if self.cyclic:
            curve.modifiers.new("CYCLES")
        curve.update()
        # Match velocity across both the breathing loop and the cut to Ready.
        for point in (pts[0], pts[-1]):
            slope = Vector((1, speed))
            point.handle_left_type = point.handle_right_type = "FREE"
            point.handle_left = point.co - slope * (pts[-1].co.x - pts[-2].co.x) / 3
            point.handle_right = point.co + slope * (pts[1].co.x - pts[0].co.x) / 3
        curve.update()

    def prop(self, bone, key, keys, speed=0):
        self.curve(bone, f'["{key}"]', 0, keys, speed)

    def mm(self, bone, axis, keys, speed=0):
        self.curve(
            bone, ".location", axis, [(t, v / 1000) for t, v in keys], speed / 1000
        )

    def rotate(self, bone, keys):
        """Angles are in degrees about the upright character axes."""
        pb = self.pose[bone]
        quaternion = pb.rotation_mode == "QUATERNION"
        path = ".rotation_quaternion" if quaternion else ".rotation_euler"
        rotations = []
        for t, *angles in keys:
            if len(angles) == 4:
                rotation = Quaternion(angles).normalized()
            else:
                turn(pb, Euler(tuple(map(radians, angles))).to_matrix())
                rotation = (
                    pb.rotation_quaternion if quaternion else pb.rotation_euler
                ).copy()
            if quaternion and rotations and rotation.dot(rotations[-1][1]) < 0:
                rotation.negate()
            rotations.append((t, rotation))
        for i in range(len(rotations[0][1])):
            self.curve(bone, path, i, [(t, v[i]) for t, v in rotations])

    def finish(self):
        for (bone, path, index), value in list(self.rest.items()):
            self.curve(bone, path, index, [(0, value)])
        return self.action


def idle(c):
    # Slow exhale into the right hip. The next breath lifts the other shoulder.
    c.mm(
        "Body",
        0,
        [(0, -5), (38, -15), (74, -10), (102, -13), (162, 17), (203, 14), (243, 2)],
        -0.31,
    )
    c.mm("Body", 1, [(0, 1), (48, 6), (107, -3), (158, 4), (229, -2)])
    c.mm(
        "Body",
        2,
        [(0, -10), (40, 4), (60, 2), (105, -16), (124, -15), (168, 1), (228, -13)],
        0.18,
    )
    c.rotate(
        "Hips",
        [
            (0, 1, 0, 0),
            (56, 0, 2, 2),
            (101, 2, 1, 1),
            (165, 0, -2, -3),
            (221, 2, -1, -1),
        ],
    )
    c.rotate(
        "Spine",
        [
            (0, 2, 1, 0),
            (43, 0, 2, -2),
            (103, 3, 1, -1),
            (156, 0, -2, 3),
            (220, 3, -1, 1),
        ],
    )
    c.rotate(
        "Chest",
        [
            (0, 0, -1, 2),
            (39, -2, -2, 3),
            (102, 1, -2, 1),
            (152, -1, 3, 6),
            (220, 1, 0, 2),
        ],
    )
    c.rotate(
        "Neck",
        [
            (0, 0, 0, -1),
            (52, 1, 1, 0),
            (104, 1, 2, -2),
            (152, -1, 0, 4),
            (206, 2, -1, 0),
        ],
    )
    c.rotate(
        "Head",
        [
            (0, -3, 3, 0),
            (51, -2, 1, -1),
            (92, -2, -2, -2),
            (110, 1, -3, -2),
            (122, -1, -2, 0),
            (145, -6, -7, 9),
            (167, -5, -5, 7),
            (193, -4, -5, 6),
            (211, 2, 1, -2),
            (228, -3, 4, 0),
        ],
    )
    c.rotate(
        "Crest",
        [
            (0, 0, 1, 0),
            (48, 3, 2, 1),
            (105, -2, -1, 0),
            (158, 5, -4, -3),
            (207, 2, 2, 2),
            (222, -4, 3, 1),
            (238, 2, 1, 0),
        ],
    )
    for s, side in SIDES:
        # The near arm swings a little later. Leave room between the paws and bib.
        d = 5 if s == 1 else 0
        c.mm(
            "Shoulder." + side,
            2,
            [(0, 0), (45 + d, 6), (110 + d, -2), (155 + d, 4), (225 + d, -1)],
        )
        c.rotate(
            "Arm." + side,
            [
                (0, 4 * s, -3 * s, 0),
                (45 + d, 2 + 8 * s, -5 * s, 0),
                (109 + d, -3 + 5 * s, -2 * s, 0),
                (161 + d, 1 - 6 * s, -6 * s, 2 * s),
                (227 + d, 2 * s, -3 * s, 0),
            ],
        )
        c.rotate(
            "Forearm." + side,
            [
                (0, -12, 0, 0),
                (50 + d, -10, 0, 0),
                (115 + d, -15, 0, 0),
                (165 + d, -19 + s * 5, 0, 0),
                (225 + d, -11, 0, 0),
            ],
        )
        c.rotate(
            "Paw." + side,
            [
                (0, -6, 0, 0),
                (62 + d, 1, 0, 0),
                (122 + d, -9, 0, 0),
                (175 + d, -5, 0, 0),
                (235 + d, -8, 0, 0),
            ],
        )
        c.rotate(
            "Ear." + side,
            [
                (0, 1, 2 * s, 0),
                (49 + d, -2, s, 0),
                (104 + d, 3, 4 * s, 0),
                (116 + d, 0, 2 * s, 0),
                (122 + d, -12 if s > 0 else -3, -9 if s > 0 else 0, -8 if s > 0 else 0),
                (128 + d, 5, 6 * s, 1),
                (140 + d, -3, -s, 0),
                (166 + d, -2, s, 0),
                (212 + d, 5, 6 * s, 0),
                (230 + d, -1, 2 * s, 0),
            ],
        )
        c.mm(
            "Brow." + side,
            2,
            [
                (0, 1),
                (60, 3),
                (112, 0),
                (134, 8 + 5 * s),
                (165, 6 + 3 * s),
                (191, 5),
                (208, -6),
                (224, 2),
            ],
        )
    c.mm(
        "Face",
        0,
        [
            (0, 0),
            (50, 0),
            (55, -27),
            (99, -27),
            (118, -17),
            (124, 82),
            (145, 27),
            (183, 30),
            (188, -37),
            (205, -37),
            (211, 0),
        ],
    )
    c.mm(
        "Face",
        2,
        [
            (0, 6),
            (50, 6),
            (55, 0),
            (112, 0),
            (124, 38),
            (148, 16),
            (184, 16),
            (190, 5),
            (213, 6),
        ],
    )
    c.prop(
        "Face",
        "Blink",
        [
            (0, 0),
            (70, 0),
            (74, 1),
            (76, 1),
            (82, 0),
            (202, 0),
            (207, 1),
            (210, 1),
            (217, 0),
        ],
    )
    c.prop(
        "Face",
        "Smile",
        [(0, 0.28), (56, 0.44), (119, 0.22), (144, 0.68), (181, 0.56), (211, 0.15)],
    )
    c.prop(
        "Face",
        "Open",
        [
            (0, 0.12),
            (46, 0.22),
            (106, 0.1),
            (134, 0.18),
            (157, 0.39),
            (178, 0.35),
            (218, 0.1),
        ],
    )
    c.prop(
        "Tail",
        "Sweep",
        [
            (0, 0.12),
            (43, 0.215),
            (109, 0.06),
            (148, 0.1),
            (168, 0.19),
            (205, 0.23),
            (251, 0.099),
        ],
        0.0022,
    )
    c.rotate(
        "Tail",
        [
            (0, 8, 0, -2),
            (68, 12, 0, 2),
            (126, 6, 0, -3),
            (164, 12, 0, -4),
            (229, 6, 0, 0),
        ],
    )
    for j in range(1, 7):
        d = 4 * j
        c.rotate(
            f"Tail {j:02d}",
            [
                (0, 0, 0, 0),
                (40 + d, 0.9, 0, 0.7),
                (100 + d, -1, 0, -0.8),
                (139 + d, 1.5, 0, 0.3),
                (171 + d, -0.6, 0, 0.6),
                (206 + d, 0.5, 0, -0.6),
            ],
        )


def hands(c, rig):
    """The last few millimeters belong to the frames and both shoulders together."""
    test_pose(rig, "Reach")
    lift = [(0, 0), (39, 0), (47, 8.6), (54, 5.4), (58, 6.3), (65, 6.3), (81, 0)]
    c.mm("Glasses", 2, lift)
    for s, side in SIDES:
        # Reuse the fitted grip, not the linear reach study. Lead with one elbow
        # on the way up and let that hand peel away first on the way down.
        shoulder = "Shoulder." + side
        early = 3 if s == 1 else 0
        touch, let_go = GRIP[0] - early, GRIP[1] + 3 - early
        c.mm(
            shoulder,
            0,
            [
                (0, 0),
                (10, 4 * s),
                (23 - early, 55 * s),
                (29 - early, 74 * s),
                (touch, 71 * s),
                (let_go, 71 * s),
                (71 - early, 70 * s),
                (86 - early, 13 * s),
                (99, 0),
            ],
        )
        c.mm(
            shoulder,
            1,
            [
                (0, 0),
                (10, 13),
                (21 - early, 2),
                (touch, 31),
                (let_go, 31),
                (76 - early, 10),
                (92, 0),
                (123, -s * 7),
                (180, -s * 5),
                (205, 0),
            ],
        )
        c.mm(
            shoulder,
            2,
            [
                (0, 0),
                (10, -4),
                (25 - early, 26),
                (touch, 58),
                *((t, 58 + v) for t, v in lift[1:5]),
                (let_go, 64.3),
                (74 - early, 27),
                (88 - early, -3),
                (116, 4),
                (150, -2),
                (182, 2),
                (200, 0),
            ],
        )
        for label, rest, wind, loose, back, settle in (
            (
                "Arm",
                (4 * s, -3 * s, 0),
                (19, -8 * s, -6 * s),
                (-14, -13 * s, 0),
                (14, -7, 1) if s == 1 else (-36, 12, 8),
                (11 * s, -8 * s, 3 * s),
            ),
            (
                "Forearm",
                (-12, 0, 0),
                (-26, 0, 0),
                (-28, 0, 0),
                (-12, 0, 0) if s == 1 else (-38, 3, 3),
                (-12 + 3 * s, 0, 0),
            ),
            (
                "Paw",
                (-6, 0, 0),
                (-13, 0, -4 * s),
                (-14, 0, 0),
                (-11, 0, -3 * s),
                (-3, 0, 0),
            ),
        ):
            name = label + "." + side
            ctrl = c.pose[name]
            grip = ctrl.rotation_quaternion.copy()
            turn(ctrl, Euler(tuple(map(radians, wind))).to_matrix())
            up = ctrl.rotation_quaternion.copy()
            turn(ctrl, Euler(tuple(map(radians, loose))).to_matrix())
            down = ctrl.rotation_quaternion.copy()
            if s < 0:
                lower = {"Arm": (-17, 9, 4), "Forearm": (-23, 0, 0), "Paw": (7, 0, -3)}[
                    label
                ]
                bounce = {
                    "Arm": (-23, 10, 5),
                    "Forearm": (-27, 0, 0),
                    "Paw": (-3, 0, 0),
                }[label]
            else:
                lower = {"Arm": (8, -5, 1), "Forearm": (-16, 0, 0), "Paw": (-4, 0, 0)}[
                    label
                ]
                bounce = back
            c.rotate(
                name,
                [
                    (0, *rest),
                    (10, *wind),
                    (19 - early, *up.slerp(grip, 0.35)),
                    (27 - early, *up.slerp(grip, 0.86)),
                    (touch, *grip),
                    (let_go, *grip),
                    (69 - early, *grip.slerp(down, 0.13)),
                    (79 - early, *grip.slerp(down, 0.76)),
                    (90 - early, *loose),
                    (98, *rest),
                    (120, *back),
                    (145, *lower),
                    (159, *bounce),
                    (174, *lower),
                    (198, *settle),
                ],
            )


def ready(c, rig):
    hands(c, rig)
    # During contact all the nod comes from below the shoulders. Keep the neck
    # and head still relative to the elbows until the paws are clear.
    c.mm(
        "Body",
        0,
        [
            (0, -5),
            (17, -9),
            (38, 1),
            (59, 5),
            (86, 12),
            (101, 15),
            (123, -19),
            (142, -16),
            (164, -22),
            (185, -9),
            (204, -1),
        ],
        -0.31,
    )
    c.mm(
        "Body",
        1,
        [
            (0, 1),
            (12, -4),
            (29, 4),
            (40, -4),
            (52, 7),
            (90, 3),
            (102, -7),
            (119, 6),
            (160, 3),
            (180, -4),
            (203, 1),
        ],
    )
    c.mm(
        "Body",
        2,
        [
            (0, -10),
            (11, -32),
            (28, -6),
            (40, -22),
            (49, 13),
            (59, 1),
            (67, 4),
            (89, -9),
            (102, -38),
            (117, -4),
            (128, -19),
            (147, -12),
            (157, -23),
            (169, -15),
            (181, -30),
            (199, 2),
            (209, -11),
        ],
        0.18,
    )
    c.rotate(
        "Hips",
        [
            (0, 1, 0, 0),
            (14, 3, 1, 1),
            (48, 0, -1, 0),
            (89, 2, -2, 2),
            (105, 4, -3, -1),
            (128, -1, 1, -8),
            (165, 0, 3, -7),
            (185, 3, 2, -7),
            (202, 1, 0, 1),
        ],
    )
    c.rotate(
        "Spine",
        [
            (0, 2, 1, 0),
            (11, 6, 1, 1),
            (30, 1, -1, 0),
            (40, 5, 0, 0),
            (50, -2, 0, -1),
            (62, 0, -1, -1),
            (87, 2, -1, 2),
            (101, 6, 1, 3),
            (120, -5, -2, -24),
            (136, -4, -1, -21),
            (168, -5, -2, -22),
            (181, 0, -2, -20),
            (202, 1, 1, 2),
        ],
    )
    c.rotate(
        "Chest",
        [
            (0, 0, -1, 2),
            (12, 3, 1, -1),
            (31, 1, 0, 0),
            (40, 3, 0, 1),
            (48, -5, -1, 0),
            (59, -2, 0, 0),
            (78, 0, 2, 1),
            (96, 1, 0, 2),
            (117, -3, 1, -31),
            (133, -3, 1, -27),
            (151, -4, 0, -29),
            (166, -3, 0, -28),
            (178, -2, 1, -28),
            (198, -1, -1, 4),
        ],
    )
    c.rotate(
        "Neck",
        [
            (0, 0, 0, -1),
            (12, 1, 1, 0),
            (28, 0, 0, 0),
            (70, 0, 0, 0),
            (82, -2, 2, -2),
            (96, 2, 2, -6),
            (114, -1, 0, -27),
            (130, -2, 0, -23),
            (165, 0, 0, -24),
            (176, 0, 0, -24),
            (196, 0, 1, 4),
        ],
    )
    c.rotate(
        "Head",
        [
            (0, -3, 3, 0),
            (11, 3, 4, -2),
            (20, -3, 1, 0),
            (29, 0, 0, 0),
            (69, 0, 0, 0),
            (81, -4, 6, -1),
            (94, -3, 7, -9),
            (100, 2, 4, -18),
            (113, 1, -3, -57),
            (125, 4, -7, -53),
            (143, 2, -10, -55),
            (155, 6, -14, -55),
            (165, 3, -10, -53),
            (173, 3, -10, -53),
            (183, 10, -4, -28),
            (194, -4, 6, 5),
            (205, -1, 4, 0),
        ],
    )
    c.rotate(
        "Crest",
        [
            (0, 0, 1, 0),
            (15, -5, 2, 0),
            (27, 5, 1, 0),
            (44, -7, 0, 0),
            (54, 9, 0, 0),
            (64, -2, 0, 0),
            (83, 2, 3, 0),
            (107, -6, 1, 9),
            (120, 6, -5, -6),
            (133, -1, 0, 1),
            (159, -4, -4, 0),
            (168, 2, 0, 0),
            (187, -8, 0, -8),
            (200, 5, 4, 4),
            (210, -1, 2, 0),
        ],
    )
    c.prop(
        "Tail",
        "Sweep",
        [
            (0, 0.12),
            (23, 0.24),
            (49, 0.19),
            (87, 0.21),
            (105, 0.27),
            (132, 0.058),
            (166, 0.1),
            (178, 0.065),
            (195, 0.18),
            (207, 0.108),
        ],
        0.0022,
    )
    c.rotate(
        "Tail",
        [
            (0, 8, 0, -2),
            (17, 5, 0, -3),
            (36, 10, 0, 3),
            (47, 5, 0, 2),
            (62, 11, 0, 0),
            (95, 6, 0, 4),
            (110, 12, 0, -3),
            (136, 8, 0, -1),
            (165, 11, 0, 2),
            (190, 5, 0, -1),
            (201, 10, 0, 2),
        ],
    )
    for j in range(1, 7):
        d = 2 * j
        c.rotate(
            f"Tail {j:02d}",
            [
                (0, 0, 0, 0),
                (14 + d, -0.5, 0, 0.2),
                (33 + d, 1, 0, 0.3),
                (46 + d, -1, 0, -1),
                (60 + d, 1, 0, -0.5),
                (90 + d, -1, 0, 1),
                (108 + d, 1, 0, 2),
                (126 + d, -0.7, 0, -2),
                (150 + d, 1.5, 0, 0.2),
                (178 + d, -0.8, 0, 1),
                (195 + d, 1, 0, -0.5),
            ],
        )

    # Ears prick, pupils snap across, then the shoulders follow. One small
    # asymmetric squeeze after recognition is the only wink in the sequence.
    c.mm(
        "Face",
        0,
        [
            (0, 0),
            (14, 0),
            (31, 2),
            (66, 2),
            (76, 0),
            (82, -106),
            (99, -106),
            (117, -66),
            (132, -90),
            (141, -44),
            (172, -44),
            (176, 90),
            (192, 71),
            (201, 0),
        ],
    )
    c.mm(
        "Face",
        2,
        [
            (0, 6),
            (8, -32),
            (18, -38),
            (29, 28),
            (40, 50),
            (52, 24),
            (63, 6),
            (76, 6),
            (82, 21),
            (103, 24),
            (119, 6),
            (133, 8),
            (141, 14),
            (168, 14),
            (181, -5),
            (197, 6),
        ],
    )
    c.prop(
        "Face",
        "Blink",
        [
            (0, 0),
            (36, 0),
            (43, 0.32),
            (46, 1),
            (49, 1),
            (56, 0),
            (178, 0),
            (182, 1),
            (185, 1),
            (191, 0),
        ],
    )
    c.prop("Face", "Wink.R", [(0, 0), (148, 0), (153, 1), (158, 1), (165, 0)])
    c.prop(
        "Face",
        "Smile",
        [
            (0, 0.28),
            (12, 0.05),
            (38, 0.31),
            (50, 0.67),
            (63, 0.53),
            (86, -0.26),
            (110, -0.14),
            (123, 0.57),
            (140, 1),
            (164, 1),
            (191, 0.64),
        ],
    )
    c.prop(
        "Face",
        "Open",
        [
            (0, 0.12),
            (14, 0.06),
            (38, 0.08),
            (52, 0.25),
            (65, 0.22),
            (87, 0.34),
            (110, 0.19),
            (121, 0.42),
            (136, 0.91),
            (146, 0.86),
            (157, 0.58),
            (169, 0.81),
            (183, 0.33),
            (203, 0.12),
        ],
    )
    for s, side in SIDES:
        d = 3 if s == 1 else 0
        c.rotate(
            "Ear." + side,
            [
                (0, 1, 2 * s, 0),
                (14 + d, 7, 6 * s, 0),
                (31 + d, 1, s, 0),
                (46 + d, 9, 9 * s, 0),
                (55 + d, -6, -4 * s, 0),
                (66 + d, 1, 2 * s, 0),
                (72 + d, 2, 3 * s, 0),
                (78 + d, -12, -10 * s, 6 * s),
                (84 + d, -4, -3 * s, 0),
                (95 + d, -6, -6 * s, 0),
                (108 + d, 7, 8 * s, 0),
                (121 + d, -6, -5 * s, 1),
                (134 + d, 1, s, 0),
                (146 + d, -2, -2 * s, 0),
                (156 + d, 7 - 5 * s, 7 * s, 0),
                (166 + d, -3, -3 * s, 0),
                (185 + d, 9, 6 * s, 0),
                (199 + d, -4, -4 * s, 0),
                (207 + d, 2, 2 * s, 0),
            ],
        )
        c.mm(
            "Brow." + side,
            2,
            [
                (0, 1),
                (14, -3),
                (33, 8),
                (46, -9),
                (57, 6),
                (71, 3),
                (84, 11 - 4 * s),
                (100, 6 - 4 * s),
                (120, 14),
                (143, 11 + 4 * s),
                (155, 2 + 13 * s),
                (166, 9 + 3 * s),
                (184, -4),
                (197, 5),
            ],
        )


def cameras(scene):
    """Start close enough to read the lift. Come round the shoulder with him."""
    studio = bpy.data.collections["Studio"]
    for name in CAMERAS:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        studio.objects.link(cam)
        cam.data.type = "ORTHO"
        cam.data.passepartout_alpha = 1
        cam.hide_set(True)
    still, follow = (bpy.data.objects[n] for n in CAMERAS)
    a, b = radians(-21), radians(6)
    forward = Vector((sin(a) * cos(b), cos(a) * cos(b), -sin(b)))
    still.data.ortho_scale = 1.43
    still.location = Vector((0.175, 0.09, 0.593)) - 4 * forward
    still.rotation_euler = forward.to_track_quat("-Z", "Y").to_euler()
    pivot = bpy.data.objects.new("Studio | Ready pivot", None)
    studio.objects.link(pivot)
    pivot.hide_set(True)
    pivot.location.z = 0.6
    follow.parent = pivot
    follow.rotation_euler.x = radians(90)
    follow.location = (0, -4, 0)
    for t, az, el in ((50, 17, 5), (143, 146, 7), (169, 146, 7), (215, 180, 10)):
        pivot.rotation_euler = (-radians(el), 0, -radians(az))
        pivot.keyframe_insert("rotation_euler", frame=START["Ready"] + t)
    for prop, keys in (
        (
            "ortho_scale",
            [(53, 1.055), (102, 1.63), (143, 1.47), (169, 1.47), (215, 1.49)],
        ),
        (
            "shift_x",
            [
                (60, 0),
                (102, -0.166),
                (121, -0.183),
                (145, -0.178),
                (169, -0.178),
                (215, -0.075),
            ],
        ),
        (
            "shift_y",
            [(53, 0.154), (98, -0.016), (143, -0.007), (169, -0.007), (215, -0.005)],
        ),
    ):
        for t, v in keys:
            setattr(follow.data, prop, v)
            follow.data.keyframe_insert(prop, frame=START["Ready"] + t)
    pivot.animation_data.action.name = "Studio | Ready orbit"
    follow.data.animation_data.action.name = "Studio | Ready framing"
    scene.timeline_markers["L"].camera = scene.camera
    for frame, name, shot in (
        (START["Idle"], "Idle", still),
        (START["Ready"], "Ready", follow),
        (START["Ready"] + 47, "Lift", None),
        (START["Ready"] + 98, "Turn", None),
        (START["Ready"] + 153, "Wink", None),
        (START["Ready"] + 186, "Settle", None),
    ):
        marker = scene.timeline_markers.new(name, frame=frame)
        marker.camera = shot
    scene.camera = still


def workspace(scene):
    for area in bpy.data.screens["Layout"].areas:
        if area.ui_type == "TIMELINE":
            region = next(r for r in area.regions if r.type == "WINDOW")
            with bpy.context.temp_override(area=area, region=region):
                bpy.ops.action.view_all()
        if area.type == "VIEW_3D":
            sp = area.spaces.active
            sp.camera = scene.camera
            view = sp.region_3d
            view.view_rotation = scene.camera.rotation_euler.to_quaternion()
            view.view_location = (0.155, 0.09, 0.593)
            view.view_distance = 2.4
            view.view_perspective = "CAMERA"
            view.view_camera_zoom = 2
    animation = bpy.data.screens["Animation"]
    # The smaller pane follows the shot without handles while the larger
    # one remains free to orbit and edit the rig.
    monitor = min(
        (a for a in animation.areas if a.type == "VIEW_3D"), key=lambda a: a.width
    ).spaces.active
    monitor.camera = scene.camera
    monitor.overlay.show_overlays = False
    monitor.region_3d.view_perspective = "CAMERA"
    monitor.region_3d.view_camera_zoom = 20
    editor = next(a for a in animation.areas if a.type == "DOPESHEET_EDITOR")
    with bpy.context.temp_override(screen=animation, area=editor):
        editor.type = "NLA_EDITOR"
        editor.spaces.active.show_region_ui = False
        editor.spaces.active.dopesheet.show_only_selected = True
        region = next(r for r in editor.regions if r.type == "WINDOW")
        with bpy.context.temp_override(region=region):
            bpy.ops.nla.view_all()
    guide = bpy.data.texts["Ottie | Start here.txt"]
    text = guide.as_string()
    guide.from_string(
        """OTTIE   /   IDLE + READY

Space plays Idle, then Ready at 60 fps. Both soles stay planted.
Change Start and End in the Timeline to loop one clip.
Animation shows the shot on the left and the rig on the right.
Select a strip and press Tab over it to edit its keys.
Press Tab again to leave the strip. Save edits in a working copy.

Timeline    Action          Local frames
  1 -  24   Run               1 - 24
 25 - 288   Idle              1 - 264
289 - 504   Ready             1 - 216

The glasses reach their high point at 336. The wink starts closing at 437.
The close-up begins at 289. Orbit to leave the camera view.

"""
        + "Shift Option Z reveals the handles.\n"
        + text[text.index("The eye and camera") :].replace(
            "Save a copy before editing this action.", ""
        )
    )
    guide.cursor_set(0)


def setup(scene, rig, run, breathing, gesture):
    # Blender samples both ends of a strip. On a single track, Run's repeated
    # contact at 25 would replace the first pose of Idle for a frame.
    for name, actions in (("Run", (run,)), (TRACK, (breathing, gesture))):
        track = rig.animation_data.nla_tracks.new()
        track.name = name
        for action in actions:
            strip = track.strips.new(action.name, START[action.name], action)
            strip.extrapolation = "NOTHING"
            strip.select = False
    scene.name = "Ottie | Idle and Ready"
    scene.frame_start, scene.frame_end = 1, END
    scene.use_preview_range = True
    scene.frame_preview_start, scene.frame_preview_end = START["Idle"], END
    scene.render.filepath = "//../../.work/ready/studio/"
    cameras(scene)
    scene.frame_set(START["Idle"])
    workspace(scene)


def build():
    source = Path(bpy.data.filepath).resolve()
    if not bpy.app.background or source not in (
        TOOLS.parent / "Characters/Ottie-Animation.blend",
        TOOLS.parents[1] / ".work/run/animation.blend",
    ):
        raise ValueError("Start from the animated Ottie in a new background session.")
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    run = rig.animation_data.action
    if (
        not run
        or run.name != "Run"
        or rig.animation_data.nla_tracks
        or any(n in bpy.data.actions for n in ("Idle", "Ready"))
        or scene.render.fps / scene.render.fps_base != FPS
    ):
        raise ValueError(
            "Expected just the original Run. Rebuild the run draft from Ottie-Rig.blend."
        )
    rig.animation_data.action = None
    test_pose(rig, "Rest")
    breathing = Clip(rig, "Idle", IDLE, cyclic=True)
    idle(breathing)
    test_pose(rig, "Rest")
    gesture = Clip(rig, "Ready", READY)
    ready(gesture, rig)
    test_pose(rig, "Rest")
    setup(scene, rig, run, breathing.finish(), gesture.finish())
    WORK.mkdir(exist_ok=True, parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "animation.blend"), compress=True)


if __name__ == "__main__":
    build()
