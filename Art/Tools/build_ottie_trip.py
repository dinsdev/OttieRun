"""Add a missed left step and a separate scrambling recovery to Ottie's run."""

import sys
from math import radians
from pathlib import Path

import bpy

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_ottie_jump as jump
import build_ottie_slide as slide
from build_ottie_run import FPS, FRAMES, SPEED
from ottie_motion import RunTransition, review_camera, review_track, workspace
from ottie_rig import RIG, SIDES

WORK = TOOLS.parents[1] / ".work/trip"
TRACK = "Trip + Recovery"
CAMERA = "Trip | Three quarter"
GAUGE = "Trip | Toe bar"
START = slide.END + 2
STRIKE = START + 30  # Time zero is the last regular right heel strike.
TRIP = STRIKE - FRAMES // 2
SNAG = 4
STEPS = (14, 21, 29, 38, 48)  # Right again, then progressively longer steps.
RECOVER = STRIKE + STEPS[0]
EXIT = STRIKE + STEPS[-1] + FRAMES // 2
END = EXIT + 5
RADIUS = 0.045
BAR_Y = -0.244


def stride(c):
    # The body carries on past the caught toe. Take the weight on the
    # right again, staying low for the two short steps under the chest.
    c.mm(
        "Body",
        0,
        [
            (1, -18),
            (4, -14),
            (8, 2),
            (11, 10),
            (14, -9),
            (16, -23),
            (19, -6),
            (22, 26),
            (26, 1),
            (30, -22),
            (34, -4),
            (39, 19),
            (44, 4),
            (49, -18),
            (54, -6),
        ],
    )
    c.mm(
        "Body",
        1,
        [
            (1, -2),
            (4, 6),
            (7, 14),
            (10, 8),
            (14, -13),
            (16, -24),
            (20, -18),
            (23, -12),
            (28, -5),
            (32, -1),
            (39, -4),
            (44, 5),
            (48, -5),
            (52, 4),
        ],
    )
    c.mm(
        "Body",
        2,
        [
            (2, -30),
            (3, -4),
            (5, 51),
            (6.5, 72),
            (8, 73),
            (10, 58),
            (12, 24),
            (14, -8),
            (15.5, -59),
            (17, -31),
            (19, -7),
            (21, -23),
            (22.5, -57),
            (24, -25),
            (26.5, 2),
            (29, -16),
            (30.5, -48),
            (32, -18),
            (35, 21),
            (38, -12),
            (39.5, -43),
            (41, -8),
            (44, 37),
            (45, 39),
            (48, -8),
            (49.25, -38),
            (51, -3),
            (54, 42),
        ],
    )
    c.rotate(
        "Hips",
        [
            (2, 16, 3, -3),
            (4, 16, 3, -13),
            (7, 19, 0, -7),
            (11, 23, -4, 14),
            (14, 22, 3, 11),
            (17, 19, 5, -10),
            (21, 17, -4, -11),
            (24, 20, -4, 10),
            (27, 19, 1, 16),
            (29, 20, 4, 9),
            (32, 19, 4, -8),
            (35, 17, 0, -19),
            (38, 16, -4, -9),
            (41, 16, -4, 8),
            (45, 16, 1, 20),
            (48, 16, 4, 8),
            (52, 16, 3, -13),
        ],
    )
    c.key(
        "Body",
        '["Extension.L"]',
        0,
        [
            (0, 0.10),
            (4, 0.02),
            (7, 0.09),
            (11, 0.19),
            (14, 0.04),
            (15, 0),
            (17, 0),
            (21, 0),
            (23, 0.03),
            (26, 0.15),
            (29, 0.14),
            (32, 0.07),
            (38, 0),
            (40, 0.02),
            (43, 0.16),
            (46, 0.15),
            (48, 0.1),
        ],
    )
    c.key(
        "Body",
        '["Extension.R"]',
        0,
        [
            (2, 0),
            (4, 0.14),
            (6, 0.16),
            (9, 0.10),
            (12, 0.03),
            (14, 0),
            (16, 0.02),
            (19, 0.11),
            (21, 0.03),
            (22, 0),
            (25, 0.04),
            (29, 0),
            (31, 0.02),
            (34, 0.15),
            (37, 0.15),
            (40, 0.08),
            (44, 0),
            (48, 0),
        ],
    )
    for sign, side in SIDES:
        c.mm(
            "Knee." + side,
            0,
            [
                (3, 0),
                (7, sign * 25),
                (11, sign * 29),
                (14, sign * 13),
                (17, sign * 21),
                (21, sign * 10),
                (29, sign * 8),
                (36, 0),
            ],
        )
    # The left foot knocks back, toes down. The right ankle passes it
    # in the air. Avoid a second kick as the left leg swings through.
    c.foot(
        "L",
        (21, 38),
        [
            (0, 29, 83, 175, 41, 0),
            (2, 32, 10, 142, 13, 0),
            (3, 33, -37, 141, 6, 0),
            (4, 34, -78, 167.1, 8, 0),
            (5, 40, -27, 188, 12, 0),
            (6, 45, 47, 215, 24, 0),
            (7, 51, 126, 233, 37, 0),
            (8, 55, 184, 241, 57, 0),
            (10, 54, 249, 235, 99, 0),
            (12, 51, 252, 218, 114, 0),
            (14, 64, 204, 217, 86, 0),
            (15, 76, 160, 184, 52, 0),
            (16, 77, 66, 133, 19, 0),
            (17, 59, -32, 110, 0, 0),
            (18, 37, -117, 111, -14, 0),
            (19, 26, -186, 114, -21, 0),
            (20, 10, -217, 100, -19, 0),
            (25, 5, 204, 140, 47, 35),
            (26, 14, 220, 180, 72, 27),
            (28, 28, 197, 204, 108, 0),
            (29, 31, 157, 202, 75, 0),
            (31, 29, 40, 145, 20, 0),
            (32, 26, -24, 117, 2, 0),
            (34, 20, -149, 143, -23, 0),
            (36, 12, -225, 153, -32, 0),
            (37, 6, -222, 114, -24, 0),
            (42, 5, 211, 139, 52, 35),
            (43, 12, 231, 176, 76, 26),
            (44, 15, 241, 197, 104, 10),
            (46, 25, 215, 210, 106, 0),
            (48, 29, 96, 186, 51, 0),
            (50, 30, 15, 137, 11, 0),
        ],
    )
    c.foot(
        "R",
        (0, 14, 29, 48),
        [
            (4, 4, 207, 143, 48, 33),
            (5, 14, 227, 196, 49, 21),
            (6, 26, 193, 246, 39, 7),
            (7, 29, 111, 225, 23, 0),
            (8, 34, 23, 181, 10, 0),
            (9, 39, -52, 172, 1, 0),
            (11, 32, -177, 162, -23, 0),
            (12, 21, -224, 150, -32, 0),
            (13, 8, -229, 116, -25, 0),
            (18, 6, 190, 139, 45, 34),
            (19, 14, 205, 182, 70, 27),
            (21, 33, 154, 200, 69, 0),
            (22, 43, 99, 176, 43, 0),
            (23, 45, 29, 128, 14, 0),
            (24, 29, -45, 107, -3, 0),
            (26, 22, -168, 131, -20, 0),
            (27, 15, -209, 137, -30, 0),
            (28, 6, -224, 111, -24, 0),
            (33, 4, 209, 137, 50, 35),
            (34, 12, 224, 174, 75, 24),
            (36, 26, 220, 205, 110, 0),
            (38, 30, 128, 195, 61, 0),
            (40, 30, 24, 138, 13, 0),
            (42, 25, -94, 129, -9, 0),
            (44, 19, -171, 162, -26, 0),
            (46, 10, -231, 150, -32, 0),
            (47, 6, -226, 116, -25, 0),
            (52, 4, 210, 136, 50, 35),
            (53, 11, 234, 181, 76, 26),
        ],
    )


def upper_body(c):
    # Pelvis, chest and head rotate in succession. The nose continues
    # down after the heel catch. The eyes find the trail before the hips rise.
    c.rotate(
        "Spine",
        [
            (2, 11, -1, 0),
            (4, 10, -1, 3),
            (7, 16, 2, 4),
            (11, 32, 7, -2),
            (14, 41, 6, -4),
            (16, 41, 2, -3),
            (19, 36, -3, 3),
            (22, 34, -6, 4),
            (26, 28, -1, -1),
            (30, 31, 3, -5),
            (34, 19, 2, 1),
            (39, 10, -2, 5),
            (43, 3, -3, 1),
            (48, 9, -1, -3),
            (52, 11, 0, 4),
        ],
    )
    c.rotate(
        "Chest",
        [
            (2, 5, -2, 1),
            (5, 5, -1, 6),
            (8, 9, 3, 6),
            (11, 13, 5, 2),
            (14, 16, 4, -6),
            (17, 18, -1, -7),
            (21, 16, -4, 5),
            (25, 11, -2, 8),
            (30, 14, 3, -7),
            (35, 8, 2, 2),
            (39, 4, -3, 7),
            (44, 1, -2, -3),
            (49, 6, -2, -3),
            (53, 6, 0, 6),
        ],
    )
    c.rotate(
        "Neck",
        [
            (2, -5, 1, 0),
            (5, -4, 1, -3),
            (9, -3, -3, -3),
            (14, -9, -3, 3),
            (17, -10, 1, 4),
            (21, -13, 3, -1),
            (25, -10, 2, -4),
            (30, -8, -2, 4),
            (35, -8, -1, 1),
            (40, -5, 1, -4),
            (44, -2, 1, 1),
            (49, -5, 1, 2),
            (54, -4, 0, -5),
        ],
    )
    c.rotate(
        "Head",
        [
            (1, -7, 3, 1),
            (5, -8, 3, -4),
            (8, -5, -2, -5),
            (11, -9, -4, -7),
            (14, -15, -1, -2),
            (17, -10, 5, 4),
            (20, -17, 7, 5),
            (23, -21, 5, 3),
            (27, -17, 1, 1),
            (31, -15, -5, -2),
            (36, -14, -6, -3),
            (40, -9, -1, -5),
            (44, -6, 4, 1),
            (48, -5, 4, 4),
            (52, -9, 1, -3),
            (55, -7, -2, -6),
        ],
    )
    c.rotate(
        "Crest",
        [
            (1, 7, 1, 0),
            (5, 5, -2, 0),
            (9, -12, -6, 0),
            (14, -9, -4, 0),
            (18, 21, 5, 0),
            (22, 2, 6, 0),
            (26, -13, 2, 0),
            (31, 16, -6, 0),
            (36, -7, -4, 0),
            (41, 12, 4, 0),
            (46, -4, 3, 0),
            (51, 7, 0, 0),
            (55, 7, -3, 0),
        ],
    )
    c.mm(
        "Face",
        0,
        [
            (3, 0),
            (8, 21),
            (14, 24),
            (18, 14),
            (21, -4),
            (29, -10),
            (36, 2),
            (47, 0),
        ],
    )
    c.mm(
        "Face",
        2,
        [
            (3, 9),
            (6, -25),
            (9, -49),
            (14, -20),
            (17, -15),
            (20, 41),
            (24, 59),
            (31, 40),
            (37, 16),
            (42, 2),
            (48, 9),
        ],
    )
    c.key(
        "Face",
        '["Blink"]',
        0,
        [
            (4, 0),
            (6, 0.27),
            (9, 0),
            (14, 0),
            (16, 0.98),
            (17, 1),
            (20, 0),
            (29, 0),
            (31, 0.28),
            (35, 0),
            (40, 0),
            (42, 0.53),
            (45, 0),
        ],
    )
    c.key(
        "Face",
        '["Smile"]',
        0,
        [
            (3, 1),
            (7, 0.07),
            (11, -0.64),
            (14, -0.87),
            (18, -0.95),
            (24, -0.68),
            (31, -0.41),
            (37, 0.05),
            (44, 0.77),
            (51, 1),
        ],
    )
    c.key(
        "Face",
        '["Open"]',
        0,
        [
            (3, 0.71),
            (6, 0.31),
            (10, 0.92),
            (14, 1.0),
            (17, 0.11),
            (22, 0.87),
            (27, 0.61),
            (31, 0.27),
            (37, 0.44),
            (42, 0.22),
            (48, 0.81),
            (52, 0.74),
        ],
    )
    for sign, side in SIDES:
        c.mm(
            "Brow." + side,
            2,
            [
                (3, 0),
                (6, 5),
                (10, 15 + sign * 2),
                (14, 14 + sign * 3),
                (17, -8),
                (21, 12 - sign * 3),
                (26, 9 - sign * 5),
                (31, 1 - sign * 5),
                (38, 7 + sign * 4),
                (42, -3),
                (46, 6),
                (52, 0),
            ],
        )
        c.rotate(
            "Ear." + side,
            [
                (2, 9, sign * 5, 0),
                (5, 7, sign * 2, 0),
                (9, -14, sign * 6, 0),
                (14, -9, sign * 11, 0),
                (18, 23, sign * 14, 0),
                (22 + sign, 5, sign * 7, 0),
                (26, -8, sign * 5, 0),
                (31, 20, sign * 8, 0),
                (36, -5, sign * 6, 0),
                (41, 13, sign * 4, 0),
                (45, -2, sign * 2, 0),
                (50, 10, sign * 6, 0),
                (54, 10, sign * 1, 0),
            ],
        )
        # Lift the inside ends of the brows as the left toes fold under.
        c.key(
            "Brow." + side,
            ".rotation_euler",
            1,
            [
                (t, sign * radians(a))
                for t, a in (
                    (4, 0),
                    (9, 12),
                    (14, 16),
                    (17, 0),
                    (22, 14),
                    (31, 9),
                    (44, 0),
                )
            ],
        )
        arms(c, sign, side)


def arms(c, sign, side):
    # Time, left and right swing, spread, flexion, wrist and shoulder lift.
    # The right paw reaches first. Throw the other forward to break the fall,
    # then windmill the arms out of phase as each foot takes weight.
    beats = [
        (2, 7, 15, 14, -59, -23, 1),
        (5, 68, -45, 17, -57, -23, 6),
        (8, 44, -62, 25, -27, -15, 8),
        (11, -20, -81, 34, -19, -5, 7),
        (14, -82, -94, 34, -17, 5, 6),
        (17, -84, -91, 29, -13, 9, 2),
        (21, -65, -51, 38, -22, 4, 2),
        (25, -41, -17, 56, -31, -14, 8),
        (29, -61, 24, 45, -38, -23, 16),
        (33, -27, -18, 39, -50, -27, 2),
        (37, 59, -54, 31, -52, -21, 10),
        (40, 68, -36, 24, -55, -20, 7),
        (44, -9, 38, 22, -58, -24, 1),
        (48, -33, 55, 17, -59, -26, 5),
        (52, 39, -16, 14, -59, -24, 3),
    ]
    rows = [
        (t, l if sign == 1 else r, w, flex, curl, h)
        for t, l, r, w, flex, curl, h in beats
    ]
    c.mm(
        "Shoulder." + side,
        0,
        [
            (3, sign * 12),
            (9, sign * 28),
            (14, sign * 35),
            (18, sign * 31),
            (25, sign * 42),
            (32, sign * 27),
            (40, sign * 20),
            (48, sign * 12),
        ],
    )
    c.mm("Shoulder." + side, 1, [(t, a * 0.39) for t, a, *_ in rows])
    c.mm(
        "Shoulder." + side,
        2,
        [(t, h - (17 if sign == 1 and t in (17, 21) else 0)) for t, *_, h in rows],
    )
    # Turn the elbows out on the brace to clear the cheek locks.
    yaw = {
        2: (-12, -11),
        5: (-2, -14),
        8: (3, 23),
        11: (16, 56),
        14: (43, 65),
        17: (52, 45),
        21: (44, 31),
        25: (19, 16),
        29: (-4, 12),
        33: (-2, 2),
        37: (5, -9),
        40: (2, -8),
        44: (-2, 1),
        48: (-11, -2),
        52: (-6, -17),
    }
    c.rotate(
        "Arm." + side,
        [
            (t, a, -sign * w, sign * yaw[t][0 if sign == 1 else 1])
            for t, a, w, *_ in rows
        ],
    )
    c.rotate(
        "Forearm." + side,
        [(t, flex + sign * 3, sign * 5, sign * 10) for t, _, _, flex, _, _ in rows],
    )
    c.rotate("Paw." + side, [(t, curl, 0, sign * 6) for t, _, _, _, curl, _ in rows])


def tail(c):
    # Counter the forward pitch, then let the tip overtake the base when
    # the right foot takes the weight. Dampen the swings over the quick steps.
    c.key(
        "Tail",
        '["Sweep"]',
        0,
        [
            (2, 0.69),
            (6, 0.55),
            (10, 0.36),
            (14, 0.29),
            (18, 0.31),
            (23, 0.50),
            (28, 0.68),
            (34, 0.5),
            (39, 0.31),
            (43, 0.39),
            (49, 0.68),
            (53, 0.55),
            (56, 0.375),
        ],
    )
    c.rotate(
        "Tail",
        [
            (2, 7, 0, -7),
            (5, 7, 0, 2),
            (9, 17, 0, -4),
            (14, 23, 0, -10),
            (18, 24, 0, 2),
            (21, 21, 0, 6),
            (24, 14, 0, -8),
            (28, 11, 0, -20),
            (32, 14, 0, -7),
            (37, 8, 0, 6),
            (42, 8, 0, -12),
            (46, 10, 0, -22),
            (50, 7, 0, -7),
            (54, 9, 0, 6),
        ],
    )
    for i, bend in enumerate((3, 0, -12, -11, -5, -2), 1):
        w = (0, 0.35, 1, 1, 0.7, 0.45)[i - 1]
        c.rotate(
            f"Tail {i:02d}",
            [
                (2, bend + 1, 0, 2),
                (4 + i * 0.5, bend + 2 * w, 0, 3),
                (8 + i * 0.7, bend - 6 * w, 0, 2),
                (14, bend - 2 * w, 0, -2),
                (16 + i * 0.65, bend + 8 * w, 0, -3),
                (22 + i * 0.7, bend + w, 0, -1),
                (27 + i * 0.5, bend - 6 * w, 0, 3),
                (31 + i * 0.7, bend + 5 * w, 0, 1),
                (37 + i * 0.6, bend - 4 * w, 0, -2),
                (41 + i * 0.6, bend + 4 * w, 0, -2),
                (46 + i * 0.65, bend - 4 * w, 0, 3),
                (51 + i * 0.5, bend + 2 * w, 0, 1),
                (56, bend, 0, -2),
            ],
        )


def toe_bar():
    """A low Studio reference with the same bands as the jump bar."""
    mesh = bpy.data.objects[jump.GAUGE].data.copy()
    mesh.name = GAUGE
    for v in mesh.vertices:
        v.co.x *= 0.75
        v.co.y *= 2 * RADIUS / jump.HEIGHT
        v.co.z *= 2 * RADIUS / jump.HEIGHT
    bar = bpy.data.objects.new(GAUGE, mesh)
    bpy.data.collections["Studio"].objects.link(bar)
    bar.location.z = RADIUS
    for prop in ("hide_render", "hide_viewport"):
        bar.driver_add(
            prop
        ).driver.expression = f"frame < {START} or frame >= {END + 1}"
    bar.driver_add(
        "location", 1
    ).driver.expression = f"{BAR_Y} + (frame - {STRIKE + SNAG}) * {SPEED} / {FPS}"


def view(shot):
    return {
        "trip": (-47, 6, (0, 0.16, 0.61), 1.84),
        "front": (0, 6, (0, 0, 0.61), 1.54),
        "profile": (-90, 6, (0, 0.10, 0.61), 1.94),
        "chase": (180, 14, (0, 0.05, 0.57), 1.60),
    }[shot]


INTRO = """OTTIE   /   TRIP AND RECOVERY

Press Space for the stumble. At 865 the left toes clip the low bar.
Watch the same right heel land at 861 and 875. The paws reach out,
the tail lifts and the left foot finally lands at 882.

Timeline    Action          Local frames
831 - 926   Run into Trip and Recovery, then back to Run
849 - 874   Trip              1 - 26
875 - 920   Recovery          1 - 46

Trip 27 matches Recovery 1. Recovery 47 matches Run 1. Keep the last
keys for their tangents and exclude them from playback. Root is fixed.
Use Body for weight, Foot IK for the snag and Heel and Roll for the
steps. Omit Studio from exports. The low bar moves at 8 m/s.

"""


def setup(scene, rig, trip, recovery):
    run = bpy.data.actions["Run"]
    review_track(
        rig,
        TRACK,
        (
            (run, START, 7, TRIP - START),
            (trip, TRIP, 1, RECOVER - TRIP),
            (recovery, RECOVER, 1, EXIT - RECOVER),
            (run, EXIT, 1, END + 1 - EXIT),
        ),
    )
    for label, t in (
        ("Trip", TRIP),
        ("Step R", STRIKE),
        ("Snag L", STRIKE + SNAG),
        ("Catch R", RECOVER),
        ("Step L", STRIKE + 21),
        ("Step R", STRIKE + 29),
        ("Step L", STRIKE + 38),
        ("Step R", STRIKE + 48),
        ("Run", EXIT),
    ):
        scene.timeline_markers.new(label, frame=t)
    scene.name = "Ottie | Trip and recovery"
    scene.frame_end = scene.frame_preview_end = END
    scene.frame_preview_start = START
    scene.render.filepath = "//../../.work/trip/studio/"
    toe_bar()
    review_camera(scene, CAMERA, view("trip"), START, "Approach")
    workspace(scene, INTRO, view("trip")[2])


def build():
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    if not bpy.app.background or (
        (scene.frame_start, scene.frame_end) != (1, slide.END)
        or not scene.use_preview_range
        or (scene.frame_preview_start, scene.frame_preview_end)
        != (slide.START, slide.END)
        or scene.frame_current != slide.START
        or scene.camera.name != slide.CAMERA
        or scene.render.fps / scene.render.fps_base != FPS
        or rig.animation_data.action
        or set(rig.animation_data.nla_tracks.keys())
        != {"Run", "Idle + Ready", "Dodges", jump.TRACK, slide.TRACK}
        or any(name in bpy.data.actions for name in ("Trip", "Recovery"))
    ):
        raise ValueError("Start with the saved slide preview in Blender background.")
    c = RunTransition(rig)
    stride(c)
    upper_body(c)
    tail(c)
    trip, recovery = c.finish(
        ("Trip", TRIP - STRIKE, STEPS[0]), ("Recovery", STEPS[0], EXIT - STRIKE)
    )
    setup(scene, rig, trip, recovery)
    WORK.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "animation.blend"), compress=True)


if __name__ == "__main__":
    build()
