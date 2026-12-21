"""Add the feet-first Slide to the saved Jump and Landing timeline."""

import sys
from math import radians
from pathlib import Path

import bpy
from mathutils import Euler, Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_ottie_jump as jump
from build_ottie_run import FPS, FRAMES, SPEED
from build_ottie_run import STRIKE as HEEL_Y
from ottie_motion import RunTransition, review_camera, review_track, workspace
from ottie_rig import LEG, RIG, SIDES

WORK = TOOLS.parents[1] / ".work/slide"
TRACK = "Slide"
CAMERA = "Slide | Three quarter"
GAUGE = "Slide | Clearance"
START = jump.END + 2  # Keep the closing key at 733.
STRIKE = START + 30  # Time zero, the right step before the slide.
SLIDE = STRIKE - FRAMES // 2
SKID, CATCH = 11, 48  # From first sliding heel to first running heel.
EXIT = STRIKE + CATCH + FRAMES // 2
END = EXIT + 5
CLEARANCE = 0.98
PASS = STRIKE + 29


def legs(c):
    # The right leg takes the weight and pushes low. Reach with the left
    # heel, then sit into both legs. Curl forward over the right step.
    c.mm(
        "Body",
        0,
        [
            (-3, -9),
            (1, -21),
            (6, -8),
            (12, 12),
            (18, 5),
            (30, 0),
            (39, -3),
            (46, -14),
            (49, -21),
            (54, -2),
            (57, 8),
        ],
    )
    c.mm(
        "Body",
        1,
        [
            (-2, -6),
            (1, 2),
            (6, -10),
            (11, -27),
            (18, -36),
            (29, -42),
            (38, -34),
            (46, -13),
            (49, -2),
            (52, 4),
        ],
    )
    c.mm(
        "Body",
        2,
        [
            (-3, 33),
            (0, -9),
            (1.5, -47),
            (3, -32),
            (6, -17),
            (9, -36),
            (11, -60),
            (14, -78),
            (19, -76),
            (28, -79),
            (36, -78),
            (42, -68),
            (46, -40),
            (48, -11),
            (49.5, -44),
            (51, -16),
            (54, 43),
            (56, 48),
        ],
    )
    c.rotate(
        "Hips",
        [
            (-4, 16, 1, 20),
            (0, 16, 3, 9),
            (3, 16, 3, -10),
            (6, 13, 1, -17),
            (10, 2, -2, -10),
            (15, -7, 0, -3),
            (22, -10, 0, -1),
            (30, -12, 0, -1),
            (37, -10, 0, 0),
            (43, -4, 2, 3),
            (48, 11, 4, 10),
            (51, 16, 3, -6),
            (55, 16, 1, -20),
        ],
    )
    for sign, side in SIDES:
        lead = sign == 1
        c.key(
            "Body",
            f'["Extension.{side}"]',
            0,
            [
                (-2, 0.14),
                (1, 0.08),
                (5, 0.05),
                (10, 0.17),
                (14, 0.25),
                (32, 0.26),
                (43, 0.23),
                (46, 0.18),
                (48, 0.12),
                (50, 0.01),
                (56, 0),
            ]
            if lead
            else [
                (0, 0),
                (2, 0),
                (4, 0.14),
                (7, 0.12),
                (11, 0.08),
                (16, 0.22),
                (29, 0.24),
                (39, 0.22),
                (44, 0.1),
                (48, 0),
                (50, 0),
                (52, 0.14),
                (54, 0.17),
            ],
        )
        # Turn the knee pole up as the whole leg comes forward.
        t = 0 if lead else 5
        c.mm(
            "Knee." + side,
            0,
            [
                (t, 0),
                (t + 6, sign * 26),
                (t + 13, sign * 14),
                (32, sign * 21),
                (42, sign * 16),
                (49, 0),
            ],
        )
        c.mm(
            "Knee." + side,
            2,
            [
                (t, 0),
                (t + 6, 95),
                (t + 12, 310),
                (30, 331),
                (41, 303),
                (47, 190 if lead else 52),
                (50, 98 if lead else 0),
                (53, 0),
            ],
        )
    # Airborne paths are (time, spread, ankle Y, ankle height, pitch, ball roll).
    # Gliding paths are (time, spread, ankle Y) at a constant sole pitch.
    foot(
        c,
        "L",
        -68,
        [
            (-2, 28, 158, 215, 97, 0),
            (0, 29, 83, 175, 41, 0),
            (2, 32, 4, 132, 11, 0),
            (4, 36, -98, 128, -11, 0),
            (7, 37, -210, 148, -47, 0),
            (9, 36, -243, 127, -64, 0),
            (10, 34, -244, 112, -68, 0),
            (49, 32, -131, 118, -53, 0),
            (50, 34, -98, 125, -27, 0),
            (51, 34, -70, 132, -6, 0),
            (52, 32, -71, 155, 2, 0),
            (54, 28, -120, 179, -19, 0),
            (56, 15, -197, 174, -34, 0),
        ],
        [
            (SKID, 32, -241),
            (15, 28, -228),
            (21, 26, -231),
            (30, 20, -239),
            (37, 28, -232),
            (43, 34, -210),
            (46, 32, -185),
            (CATCH, 30, -161),
        ],
    )
    foot(
        c,
        "R",
        -74,
        [
            (4, 4, 204, 136, 51, 34),
            (5, 13, 213, 166, 74, 23),
            (7, 33, 161, 199, 86, 0),
            (9, 44, 65, 176, 42, 0),
            (11, 46, -29, 113, 6, 0),
            (13, 41, -120, 118, -35, 0),
            (15, 35, -194, 113, -71, 0),
            (43, 31, -196, 113, -68, 0),
            (45, 23, -213, 148, -45, 0),
            (46, 15, -226, 145, -34, 0),
            (47, 6, -224, 116, -25, 0),
            (52, 4, 206, 136, 52, 35),
            (53, 11, 230, 179, 77, 26),
            (54, 18, 245, 205, 105, 10),
        ],
        [
            (16, 31, -207),
            (21, 26, -214),
            (28, 34, -219),
            (36, 32, -208),
            (42, 33, -196),
        ],
    )


def foot(c, side, angle, air, glide):
    """Place the actual rounded heel on the floor throughout the glide.

    The rear support vertex of Ottie's subdivided sole at these angles is
    92.928 mm back and 5.740 mm above the rest plane. Keep the regular heel
    and ball pivots for running, outside the steep part of the slide.
    """
    sign = 1 if side == "L" else -1
    ankle, ball = Vector(LEG[2]), Vector(LEG[3])
    path = {}
    speeds = {}
    if side == "R":
        for start in (0, CATCH):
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
        pitch, roll = radians(pitch), radians(roll)
        delta = Euler((pitch - roll, 0, 0)).to_matrix() @ ball + Euler(
            (pitch, 0, 0)
        ).to_matrix() @ (ankle - ball)
        path[t] = (
            sign * spread / 1000,
            y / 1000 - delta.y,
            z / 1000 - delta.z,
            pitch - roll,
            0,
            roll,
        )
    r = Euler((radians(angle), 0, 0)).to_matrix()
    support = r @ Vector((0, 0.092928, 0.005740))
    for t, spread, y in glide:
        path[t] = (
            sign * spread / 1000,
            y / 1000 - (r @ ankle).y,
            -support.z,
            radians(angle),
            0,
            0,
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
        c.key(
            name + "." + side,
            prop,
            axis,
            [(t, v[i]) for t, v in path.items()],
            speeds if i == 1 else None,
        )


def upper_body(c):
    # Sink behind the leading heel. Keep the chin tucked while the shoulders
    # drop, then lead with the head as the right foot turns into a step.
    c.rotate(
        "Spine",
        [
            (-5, 10, 0, -5),
            (-1, 15, -1, -3),
            (3, 6, -1, 1),
            (8, -13, 2, 4),
            (12, -31, 1, 2),
            (17, -42, 0, 1),
            (23, -46, 0, 0),
            (30, -49, 0, 0),
            (36, -46, 0, 0),
            (40, -39, -1, -1),
            (45, -16, -2, -4),
            (49, 7, -2, -3),
            (52, 16, 0, 2),
            (56, 10, 1, 5),
        ],
    )
    c.rotate(
        "Chest",
        [
            (-4, 6, -1, -8),
            (0, 8, -2, -4),
            (5, -1, 0, 8),
            (10, -11, 3, 11),
            (15, -20, 2, 7),
            (21, -23, 0, 2),
            (29, -26, -1, -2),
            (36, -24, -2, -3),
            (41, -18, -3, -6),
            (45, -4, -2, -11),
            (49, 7, -2, -3),
            (52, 9, 0, 4),
            (56, 4, 1, 8),
        ],
    )
    c.rotate(
        "Neck",
        [
            (-3, -4, 0, 4),
            (1, -8, 1, 1),
            (6, -1, -1, -3),
            (12, 8, -2, -4),
            (18, 15, -1, -3),
            (26, 17, 0, -1),
            (34, 17, 1, 2),
            (41, 15, 1, 4),
            (46, 9, 1, 6),
            (50, -6, 0, 0),
            (54, -4, 0, -5),
        ],
    )
    c.rotate(
        "Head",
        [
            (-6, -6, 1, 6),
            (-2, -10, 3, 3),
            (4, -8, 2, 0),
            (9, 2, -2, -4),
            (13, 11, -2, -6),
            (19, 20, 1, -2),
            (26, 23, 3, 4),
            (32, 22, 4, 6),
            (38, 21, 3, 3),
            (43, 22, 1, 6),
            (47, 10, -2, 7),
            (50, -3, 1, 1),
            (53, -11, 3, -2),
            (57, -7, 0, -6),
        ],
    )
    c.rotate(
        "Crest",
        [
            (-3, 0, 1, 0),
            (2, 9, 3, 0),
            (8, -12, 4, 0),
            (14, -18, 0, 0),
            (18, -6, -4, 0),
            (26, 4, -2, 0),
            (33, -4, 4, 0),
            (41, 5, 3, 0),
            (48, 22, -2, 0),
            (54, 0, -3, 0),
            (57, 2, -3, 0),
        ],
    )
    c.mm("Face", 0, [(-4, 0), (8, 9), (18, 23), (29, 10), (38, -13), (48, -4), (54, 0)])
    c.mm(
        "Face",
        2,
        [
            (-7, 10),
            (-3, 36),
            (2, 44),
            (7, 15),
            (13, -31),
            (19, -40),
            (25, -22),
            (31, -33),
            (38, -46),
            (44, -31),
            (50, 15),
            (55, 9),
        ],
    )
    c.key(
        "Face",
        '["Blink"]',
        0,
        [
            (-4, 0),
            (1, 0.16),
            (5, 0),
            (10, 0),
            (14, 0.43),
            (19, 0),
            (30, 0),
            (33, 0.15),
            (38, 0),
            (45, 0),
            (49, 0.26),
            (53, 0),
        ],
    )
    c.key(
        "Face",
        '["Smile"]',
        0,
        [
            (-7, 1),
            (0, 0.37),
            (8, 0.19),
            (13, -0.25),
            (19, 0.34),
            (27, 1),
            (37, 1),
            (46, 0.61),
            (51, 0.74),
            (56, 1),
        ],
    )
    c.key(
        "Face",
        '["Open"]',
        0,
        [
            (-4, 0.68),
            (1, 0.39),
            (6, 0.78),
            (11, 0.58),
            (15, 0.19),
            (21, 0.58),
            (29, 0.97),
            (36, 0.85),
            (45, 0.46),
            (49, 0.25),
            (54, 0.9),
        ],
    )
    for sign, side in SIDES:
        c.mm(
            "Brow." + side,
            2,
            [
                (-5, 0),
                (-1, 6),
                (5, 12),
                (13, -6),
                (20, 8 + sign * 3),
                (28, 13 + sign * 2),
                (38, 4 - sign * 2),
                (48, -6),
                (54, 1),
                (57, 0),
            ],
        )
        c.rotate(
            "Ear." + side,
            [
                (-4, 4, sign * 3, 0),
                (0, 17, sign * 6, 0),
                (5, 3, sign * 10, 0),
                (12, -13, sign * 12, 0),
                (17, 16, sign * 5, 0),
                (23, 9, sign * 4, 0),
                (31 + sign, 1, sign * 7, 0),
                (39, 7, sign * 2, 0),
                (45, 20, sign * 3, 0),
                (50, 9, sign * 9, 0),
                (53, -3, sign * 7, 0),
                (57, 6, sign * 1, 0),
            ],
        )
        arms(c, sign, side)


def arms(c, sign, side):
    # Throw the paws out to balance the drop. Trail the near paw, bring
    # the far one forward, then reverse the reach for the right heel catch.
    beats = [
        (-4, -54, 76, 15, -58, -25),
        (0, -25, 51, 18, -56, -24),
        (5, 45, -29, 26, -48, -20),
        (10, 76, -24, 40, -31, -13),
        (15, 87, 15, 47, -18, -8),
        (21, 91, 11, 44, -14, -13),
        (28, 96, 3, 47, -17, -15),
        (35, 87, 17, 43, -16, -16),
        (41, 39, 72, 43, -22, -12),
        (46, -19, 64, 34, -39, -16),
        (49, -35, 51, 23, -54, -23),
        (52, 8, 14, 19, -59, -26),
        (56, 77, -54, 14, -57, -24),
    ]
    swings = [(t, l if sign == 1 else r, w) for t, l, r, w, _, _ in beats]
    c.mm(
        "Shoulder." + side,
        0,
        [
            (-1, sign * 12),
            (8, sign * 25),
            (15, sign * 36),
            (26, sign * 23),
            (38, sign * 28),
            (45, sign * 21),
            (52, sign * 14),
        ],
    )
    c.mm("Shoulder." + side, 1, [(t, a * 0.36) for t, a, _ in swings])
    c.mm(
        "Shoulder." + side,
        2,
        [
            (1, 4),
            (8, 17),
            (15, 9),
            (21, 2),
            (30, -4),
            (40, 4),
            (47, 17),
            (51, 0),
            (55, 7),
        ],
    )
    c.rotate(
        "Arm." + side,
        [(t, a, -sign * w, sign * (min(0, a * 0.29) - 3)) for t, a, w in swings],
    )
    c.rotate(
        "Forearm." + side,
        [(t, flex + sign * 3, sign * 5, sign * 9) for t, _, _, _, flex, _ in beats],
    )
    c.rotate("Paw." + side, [(t, curl, 0, sign * 6) for t, *_, curl in beats])


def tail(c):
    # Undulate toward the outside of the slide, keeping the heavy middle
    # clear of the ground. Let the last joint follow the root into the run.
    c.key(
        "Tail",
        '["Sweep"]',
        0,
        [
            (-3, 0.69),
            (1, 0.66),
            (7, 0.44),
            (14, 0.30),
            (22, 0.24),
            (32, 0.31),
            (40, 0.38),
            (47, 0.57),
            (51, 0.53),
            (56, 0.31),
        ],
    )
    c.rotate(
        "Tail",
        [
            (-2, 8, 0, -20),
            (2, 9, 0, -8),
            (7, 4, 0, 1),
            (13, 10, 0, 3),
            (19, 12, 0, -2),
            (26, 13, 0, -5),
            (32, 15, 0, -7),
            (38, 13, 0, -9),
            (43, 12, 0, -13),
            (48, 11, 0, -15),
            (52, 6, 0, -4),
            (56, 9, 0, 5),
        ],
    )
    for i, (run, low) in enumerate(
        zip((3, 0, -12, -11, -5, -2), (0, 2, 5, 3, -3, -5)), 1
    ):
        weight = (0, 0.35, 1, 1, 0.7, 0.45)[i - 1]
        c.rotate(
            f"Tail {i:02d}",
            [
                (-2, run + 1, 0, 2),
                (4 + i * 0.5, run - weight * 4, 0, 3),
                (10 + i * 0.65, low + weight * 5, 0, 2),
                (16 + i * 0.8, low - weight * 5, 0, -3),
                (25 + i, low + weight * 3, 0, -1),
                (33 + i, low - weight * 4, 0, 3),
                (40 + i * 0.55, low, 0, 2),
                (46 + i * 0.6, run + weight * 3, 0, -1),
                (51 + i * 0.45, run - weight * 5, 0, -3),
                (56, run, 0, -2),
            ],
        )


def clearance():
    """Hang a thinner version of the studio jump bar above the path."""
    mesh = bpy.data.objects[jump.GAUGE].data.copy()
    mesh.name = GAUGE
    radius = 0.09
    for v in mesh.vertices:
        v.co.y *= 2 * radius / jump.HEIGHT
        v.co.z *= 2 * radius / jump.HEIGHT
    bar = bpy.data.objects.new(GAUGE, mesh)
    bpy.data.collections["Studio"].objects.link(bar)
    bar.location.z = CLEARANCE + radius
    for prop in ("hide_render", "hide_viewport"):
        bar.driver_add(
            prop
        ).driver.expression = f"frame < {START} or frame >= {END + 1}"
    bar.driver_add(
        "location", 1
    ).driver.expression = f"(frame - {PASS}) * {SPEED} / {FPS}"


def view(shot):
    return {
        "slide": (-38, 3.1, (0, 0.32, 0.648), 1.66),
        "front": (0, 12, (0, 0, 0.58), 1.54),
        "profile": (-90, 4, (0, 0.242, 0.60), 1.66),
        "chase": (180, 14, (0, 0.05, 0.55), 1.58),
    }[shot]


INTRO = """OTTIE   /   FEET-FIRST SLIDE

Press Space. The left heel skims the ground at 775. The right joins it
at 780, then takes the first running step at 812. Watch the tail tip
settle into the next stride. Set the Timeline preview to replay a clip.

Timeline    Action          Local frames
734 - 829   Run into Slide and back to Run
752 - 823   Slide             1 - 72

Slide 1 and 73 match Run 1. Exclude the closing key from playback.
Root stays fixed. Use Body for height, Foot IK for the gliding heels
and the heel and ball pivots for each running step. Studio > Slide |
Clearance moves at 8 m/s, 98 cm above the ground. Omit it on export.

"""


def setup(scene, rig, action):
    run = bpy.data.actions["Run"]
    review_track(
        rig,
        TRACK,
        (
            (run, START, 7, SLIDE - START),
            (action, SLIDE, 1, EXIT - SLIDE),
            (run, EXIT, 1, END + 1 - EXIT),
        ),
    )
    for label, frame in (
        ("Slide", SLIDE),
        ("Push R", STRIKE + 3),
        ("Heel L", STRIKE + SKID),
        ("Heel R", STRIKE + 16),
        ("Under", PASS + 3),
        ("Step R", STRIKE + CATCH),
        ("Run", EXIT),
    ):
        scene.timeline_markers.new(label, frame=frame)
    scene.name = "Ottie | Feet-first slide"
    scene.frame_end = scene.frame_preview_end = END
    scene.frame_preview_start = START
    scene.render.filepath = "//../../.work/slide/studio/"
    clearance()
    review_camera(scene, CAMERA, view("slide"), START, "Approach")
    workspace(scene, INTRO, view("slide")[2])


def isolate_jump():
    """Restore the preceding review in memory for its tests and renderer."""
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
        raise ValueError("Use the saved slide preview in a fresh background session.")
    scene.frame_preview_start = jump.START
    scene.frame_preview_end = scene.frame_end = jump.END
    scene.frame_set(jump.START)


def build():
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    if not bpy.app.background or (
        (scene.frame_start, scene.frame_end) != (1, jump.END)
        or scene.camera.name != jump.CAMERA
        or scene.render.fps / scene.render.fps_base != FPS
        or rig.animation_data.action
        or set(rig.animation_data.nla_tracks.keys())
        != {"Run", "Idle + Ready", "Dodges", jump.TRACK}
        or "Slide" in bpy.data.actions
    ):
        raise ValueError(
            "Start with the saved Jump and Landing preview in Blender background."
        )
    c = RunTransition(rig)
    legs(c)
    upper_body(c)
    tail(c)
    (action,) = c.finish(("Slide", SLIDE - STRIKE, EXIT - STRIKE))
    setup(scene, rig, action)
    WORK.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / "animation.blend"), compress=True)


if __name__ == "__main__":
    build()
