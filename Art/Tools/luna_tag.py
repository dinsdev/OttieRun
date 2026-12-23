"""Luna's Tag: one last bound, a pat on Ottie's shoulder, and all innocence after.

    blender --factory-startup -b --python-exit-code 1 -P luna_tag.py -- [RIG] [OUTPUT] [PICTURES] [VIEWS] [TIMES]

It leaves her Run on frame 1 and ends in her Idle. The path is on the ground
Ottie runs on. He is at zero on the frame of the tap and `road` tells where he
is before and after.
"""

import itertools
import sys
from math import cos, radians, sin
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_idle
import luna_moves as moves
import luna_rig as lr
import luna_run
from luna_tag_partner import road

NAME = "Tag"
TAP = 21
FRAMES = TAP + 162

BEHIND = 1150.0  # Units from her root to his when the clip starts.
CLOSE = 262.0  # The same at the tap.
REST = (
    316.0,
    -328.0,
    25.0,
)  # Behind him, to his left (so she is on his right) and turned, at the end.
FAR = (-340.0, 18.0)  # To his left and turned where she stops first, clear of his arms.
STROLL = (102, 148)  # When she wanders closer, looking elsewhere.

# Where the paws stand in her Idle: x and y from their home and the heading.
IDLE = {
    label: (*luna_idle.STANCE[f"{label[:-2]} paw{label[-2:]}"]["move"][:2],
            luna_idle.STANCE[f"{label[:-2]} paw{label[-2:]}"]["turn"][2])
    for label in moves.LIMBS
}  # fmt: skip


def travel():
    """Her path over the ground."""
    t = np.arange(FRAMES * moves.FINE + 1) / moves.FINE
    early = t <= TAP
    # Faster than the run by some, scaled so she arrives beside him in time.
    keys = {0: 0, 2: 0.9, 5: 3.1, 9: 7.2, 13.5: 7.3, 18: 3.7, TAP: 2.8}
    more = moves.cover(FRAMES, keys | {FRAMES: 2.8}, {0: 0.0, TAP: -0.35, FRAMES: 0.0})
    i = TAP * moves.FINE
    more *= (BEHIND - CLOSE) / more[i]
    run = luna_run.STEP * t
    ahead = run + more
    ahead -= ahead[i] + CLOSE
    speed = (ahead[i] - ahead[i - 1]) * moves.FINE * moves.FPS / moves.UNIT
    brake = moves.cover(
        FRAMES,
        {
            0: speed,
            TAP: speed,
            24: 8.9,
            28: 5.7,
            32: 2.9,
            36: 1.2,
            42: 0.35,
            48: 0,
            FRAMES: 0,
        },
        {TAP: -0.7, 48: 0.0},
    )
    go = np.where(early, ahead, ahead[i] + brake - brake[i])
    end = float(road(FRAMES, TAP)[0])
    # She stops short of him and strolls the rest of the way.
    stop = go[50 * moves.FINE]
    go += moves.ease((t - STROLL[0]) / (STROLL[1] - STROLL[0])) * (end - REST[0] - stop)
    side = moves.Curve(
        {0: 0, 4: -18, 12: -200, 18: -280, TAP: -292, 29: -343, 38: FAR[0], 46: FAR[0], STROLL[0]: FAR[0],
         STROLL[1]: REST[1], FRAMES: REST[1]},
        {46: 0.0, STROLL[0]: 0.0, STROLL[1]: 0.0},
    )(t)  # fmt: skip
    yaw = moves.Curve(
        {0: 0, 6: -9, 13: 0, TAP: 24, 30: 22, 40: FAR[1], STROLL[0]: FAR[1], STROLL[1]: REST[2], FRAMES: REST[2]},
        {40: 0.0, STROLL[0]: 0.0, STROLL[1]: 0.0},
    )(t)  # fmt: skip
    return moves.Path(FRAMES, go, side, yaw)


def seen(path, t, x, y):
    """A point in the space around him, as seen from her root."""
    i = round(t * moves.FINE)
    return path.to_root((x, y - float(road(t, TAP)[0])), i)


# Where the pads of the patting paw go on his shoulder: time, then x, y, z in
# the space around him, the pitch of the paw and its heading there.
PAT = {
    21: (-76, 9, 279, -72, 44),
    22: (-83, 11, 262, -70, 45),
    23: (-94, 13, 249, -68, 46),
    24: (-97.3, 6.7, 246, -70, 48),
}
PADS = (-15.0, 2.0)  # Middle of the pads from the paw control, along and up.
BALL = (3, -25.5, 16)  # The ball of the left front paw from its control.


def press(x, y, z, pitch, yaw):
    """A flight row of the left front paw with its pads at a point seen from her root."""
    a, w = radians(pitch), radians(yaw)
    dx, dy, dz = BALL[0], BALL[1] - PADS[0], BALL[2] - PADS[1]
    dy, dz = dy * cos(a) - dz * sin(a), dy * sin(a) + dz * cos(a)
    x += cos(w) * dx - sin(w) * dy - moves.HOME["Front.L"][0] - BALL[0]
    y += sin(w) * dx + cos(w) * dy
    return x, y, z + dz - BALL[2], pitch, 0, yaw


def held(keys):
    """Keys that each come to rest, so a hold between two of them stays put."""
    return keys, dict.fromkeys(map(float, keys), 0.0)


def legs(clip):
    path = clip.path

    def on(label, start, end, x, y, yaw, **more):
        """A plant given by where the paw stands from its home as it lands."""
        home = moves.HOME[label]
        spot = path.to_ground((home[0] + x, home[1] + y), start * moves.FINE)
        turn = yaw + path.yaw[start * moves.FINE]
        return moves.Plant(start, end, float(spot[0]), float(spot[1]), turn, **more)

    def stand(label, start, end, x, y, yaw):
        """Plants on one spot, given by where it is once she has come to rest.

        A long hold is cut into short plants while she moves over it. The check
        looks at 60 steps of a plant, and rounds them to the grid of the path.
        """
        home = moves.HOME[label]
        i = 60 * moves.FINE if end < FRAMES else -1
        spot = path.to_ground((home[0] + x, home[1] + y), i)
        spot = float(spot[0]), float(spot[1]), yaw + path.yaw[i]
        cuts = {
            start,
            end,
            *(
                c
                for c in range(start + 12, end, 12)
                if c < 60 or STROLL[0] <= c < STROLL[1] + 12
            ),
        }
        cuts = sorted(cuts | ({STROLL[0]} if start < STROLL[0] < end else set()))
        out = []
        for a, b in itertools.pairwise(cuts):
            roll = {a: 0}
            if a == start:
                roll = {a: -4, a + 2: 0, a + 3: 0, b: 0}
            if b == end < FRAMES:
                roll = (
                    roll | {b - 4: 0, b - 3: 0, b: 24}
                    if b - a > 7
                    else {a: 0, b - 3: 1, b: 24}
                )
            out.append(moves.Plant(a, b, *spot, roll=roll))
        return out

    def rock(start, end, most=38):
        """Heel first, flat, then off over the ball."""
        n = end - start
        return {
            start: -5,
            start + min(1, n / 4): 0,
            start + 0.55 * n: 4,
            start + 0.8 * n: most * 0.5,
            end: most,
        }

    clip.paw("Hind.R", [
        moves.Plant(0, 3, roll={0: -5, 1: 0, 2: 12, 3: 38}, lift=(-85, 16)),
        on("Hind.R", 22, 25, -40, -155, -4, roll=rock(22, 25, 26), land=(-20, -12), lift=(-14, 8)),
        on("Hind.R", 30, 38, -30, -146, -4, roll=rock(30, 38, 30), land=(-8, -10), lift=(-16, 9)),
        *stand("Hind.R", 45, STROLL[0] + 3, -8, 2, -8),
        *stand("Hind.R", STROLL[0] + 14, FRAMES, *IDLE["Hind.R"]),
    ], {
        5: (0, 258, 42, 66, 22), 8: (0, 300, 104, 88, 2), 12: (2, 282, 112, 84, 0),
        16: (4, 196, 82, 60, 0), 19: (-12, 122, 56, 36, 0),
        27.5: (-14, 58, 20, 22, 6),
        41: (0, 96, 24, 26, 4),
        STROLL[0] + 8.5: (-2, 92, 22, 16, 4),
    })  # fmt: skip
    clip.paw("Hind.L", [
        on("Hind.L", 2, 5, 0, -160, 0, roll={2: -5, 3: 0, 4: 14, 5: 38}, land=(-12, -11), lift=(-90, 17)),
        on("Hind.L", 24, 27, 24, -180, 4, roll=rock(24, 27, 26), land=(-16, -12), lift=(-30, 9)),
        on("Hind.L", 33, 41, 28, -126, 6, roll=rock(33, 41, 30), land=(-8, -10), lift=(-10, 8)),
        *stand("Hind.L", 49, STROLL[0] + 20, 10, -14, 8),
        *stand("Hind.L", STROLL[0] + 32, FRAMES, *IDLE["Hind.L"]),
    ], {
        7: (0, 268, 40, 68, 20), 10: (0, 300, 84, 86, 2), 14: (0, 268, 100, 76, 0),
        18: (2, 160, 60, 50, 0), 21: (4, 44, 30, 14, 0),
        30: (12, 74, 9, 14, 6),
        45: (6, 100, 22, 22, 4),
        STROLL[0] + 26: (4, 90, 22, 16, 4),
    })  # fmt: skip
    clip.paw("Front.R", [
        on("Front.R", 18, 20, -8, -110, -10, roll={18: -4, 18.75: 0, 20: 38}, land=(-16, -14), lift=(-46, 18)),
        on("Front.R", 30, 38, -12, -84, -6, roll=rock(30, 38, 32), land=(-14, -12), lift=(-22, 10)),
        *stand("Front.R", 44, STROLL[0] + 8, 6, -14, -6),
        *stand("Front.R", STROLL[0] + 19, FRAMES, *IDLE["Front.R"]),
    ], {
        4: (0, -262, 104, 0, 0), 8: (0, -276, 100, 0, 0), 12: (0, -276, 76, -4, 0), 15.5: (-8, -266, 40, -8, 0),
        21.5: (22, -54, 72, 59, 2), 23.25: (12, -92, 70, 46, 0), 25.5: (0, -138, 62, 26, 0),
        41: (0, -96, 28, 24, 4),
        STROLL[0] + 13.5: (0, -148, 26, 14, 2),
    })  # fmt: skip

    # A little wave from the wrist, right as he looks at her.
    clip.track(
        "Front paw.L",
        "turn y",
        *held({50: 0, 67: 22, 72: -24, 77: 17, 82: -9, 87: 2, 100: 0}),
    )

    pats = {}
    for t, (x, y, z, pitch, yaw) in PAT.items():
        px, py = seen(path, t, x, y)
        pats[t] = press(px, py, z, pitch, yaw - path.yaw[t * moves.FINE])
    clip.paw("Front.L", [
        on("Front.L", 38, 45, 30, -54, 4, roll={38: -4, 39.5: 0, 41: 0, 45: 18}),
        *stand("Front.L", 104, STROLL[0] + 26, 10, -52, 4),
        *stand("Front.L", STROLL[0] + 38, FRAMES, *IDLE["Front.L"]),
    ], {
        4: (0, -262, 110, -4, 0), 8: (2, -256, 190, -28, 0, 2), 11: (4, -238, 282, -42, 0, 4),
        15.5: (28, -262, 300, -52, 0, 14), 18.5: (24, -286, 318, -64, 0, 20),
        **pats,
        26: (30, -248, 316, -62, 0, 14), 28.5: (18, -236, 296, -50, 0, 6), 31.5: (16, -228, 240, -28, 0, 2),
        51: (22, -198, 110, -30, 0, 4), 57: (56, -238, 306, -84, 0, 8), 62: (74, -238, 350, -96, 0, -8),
        67: (88, -236, 343, -93, 0, -4), 72: (60, -240, 350, -93, 0, -16), 77: (86, -237, 344, -92, 0, -6),
        82: (72, -238, 347, -93, 0, -11), 90: (72, -238, 341, -92, 0, -10), 96: (56, -226, 232, -64, 0, 0),
        101: (18, -190, 60, -10, 0, 3),
        STROLL[0] + 32: (2, -176, 24, 14, 2),
    })  # fmt: skip


def body(clip):
    s = clip.signals
    k = clip.track
    k("Body", "z", {4: -26, 9: 6, 14: 5, 18: -14, 21: -7, 24: -3, 27: -14, 32: -23, 37: -19, 41: -12, 46: -15, 52: -2,
                    58: -8, 64: -13, 72: -10, 80: -13, 94: -10, 102: -16, 110: -10, 122: -14, 134: -9,
                    146: -15, 157: -3, 170: -12})  # fmt: skip
    k("Body", "y", {4: 12, 9: 4, 14: -4, 21: -2, 27: 12, 33: 20, 40: 10, 48: 14, 58: 20, 90: 18, 104: 6, 120: 2, 150: 0})  # fmt: skip
    k("Body", "x", {10: 0, 21: 0, 34: -4, 48: -10, 60: -14, 78: -12, 92: -13, 106: 2, 118: 7, 130: -5, 142: 6, 156: 4, 168: -5})  # fmt: skip
    k("Body", "turn x", {4: -8, 9: -8, 14: -7, 18: -7, 21: -13, 25: -16, 30: -17, 36: -11, 42: -1, 47: -4, 54: -13.5, 62: -11,
                         78: -11.5, 92: -11, 104: -1, 116: -2, 150: -1})  # fmt: skip
    k(
        "Body",
        "turn y",
        {8: -4, 16: 3, 21: 6, 28: 3, 40: 0, 56: -4, 90: -4, 106: 0, 120: 1, 140: 0},
    )
    k("Hips", "turn x", {4: -6, 9: 20, 14: 8, 18: -14, 21: -26, 24: -22, 29: -30, 37: -14, 46: -8, 54: -12, 62: -8,
                         92: -8, 106: -1, 150: 0})  # fmt: skip
    k(
        "Hips",
        "y",
        {
            4.5: 6,
            9.5: 27,
            14: 18,
            19: -10,
            23: -20,
            29: -20,
            38: -6,
            50: 0,
            60: 0,
            150: 0,
        },
    )
    k(
        "Hips",
        "z",
        {
            4: -6,
            9: 4,
            20: 13,
            25: 0,
            32: -11,
            37: -8,
            41: -6,
            48: -4,
            58: -13,
            92: -12,
            106: -2,
            150: 0,
        },
    )
    k(
        "Hips",
        "x",
        {
            21: 0,
            48: 0,
            60: 6,
            67: 1,
            73: 7,
            80: 3,
            94: 5,
            106: 0,
            114: 5,
            126: -5,
            138: 4,
            150: 2,
            168: -4,
        },
    )
    k(
        "Hips",
        "turn z",
        {
            4: -6,
            12: 3,
            21: 8,
            30: 2,
            42: -3,
            56: -4,
            90: -3,
            108: 3,
            120: -3,
            132: 2,
            150: 0,
        },
    )
    k(
        "Hips",
        "turn y",
        {
            12: -3,
            21: 3,
            31: -6,
            40: 0,
            48: 2,
            60: 5,
            92: 4,
            110: -4,
            122: 4,
            136: -3,
            150: -3,
            168: 4,
        },
    )
    k("Chest", "turn x", {4: 6, 9: 0, 14: -4, 18: -4, 21: -9, 25: -8, 29: 3, 36: 10, 42: 10, 50: -8, 57: -12, 66: -9,
                          92: -10, 106: -2, 126: -3, 142: -2, 157: -9, 171: -1})  # fmt: skip
    k(
        "Chest",
        "y",
        {
            4: -4,
            9: -26,
            14: -30,
            18: -22,
            21: -24,
            26: -4,
            33: 8,
            42: 4,
            54: -4,
            92: -4,
            106: 0,
            150: 0,
        },
    )
    k("Chest", "z", {8: 2, 14: 0, 18: -3, 21: 5, 24.5: 6, 29: -6, 36: -4, 42: -8, 53: 6, 62: 8, 92: 8,
                     106: 0, 124: 2, 142: 0, 157: 10, 171: -2})  # fmt: skip
    k(
        "Chest",
        "x",
        {21: 4, 34: 0, 58: -4, 68: -7, 74: 0, 82: -4, 92: -4, 106: 0, 150: 0},
    )
    k(
        "Chest",
        "turn z",
        {
            8: -4,
            15: 2,
            21: 14,
            26: 10,
            34: 0,
            46: 0,
            56: 9,
            92: 8,
            106: -3,
            124: -5,
            146: 2,
            160: 1,
        },
    )
    k("Chest", "turn y", {12: -3, 21: -5, 30: 2, 56: -4, 92: -3, 106: 1, 150: 0})
    k(
        "Back",
        "z",
        {4: 6, 9: -10, 16: 4, 22: 12, 30: 24, 40: 10, 50: -4, 60: 0, 106: 0, 150: -2},
    )
    k(
        "Neck",
        "turn x",
        {8: 4, 21: -6, 30: 4, 40: 8, 52: 0, 60: 5, 92: 4, 110: -7, 140: -6, 160: -3},
    )
    k("Head", "Float", {5: 0.9, 16: 0, 20: 0, 100: 0, 160: 0}, {16: 0.0})
    k("Head", "Steady", {8: 1, 24: 0.9, 60: 0.85, 160: 0.85})
    k(
        "Head",
        "y",
        {
            5: -46,
            10: -34,
            16: -8,
            21: 10,
            31: 14,
            40: -4,
            52: -8,
            61: -30,
            90: -28,
            104: 0,
            150: 0,
        },
    )
    k("Head", "z", {5: -46, 10: -30, 16: 0, 21: 4, 34: -4, 44: -8, 52: -6, 61: -20, 69: -25, 74: -18, 79: -23, 90: -19,
                    104: 0, 150: 0})  # fmt: skip
    k(
        "Scapula.L",
        "y",
        {6: 0, 14: -14, 21: -18, 28: 4, 34: -8, 46: 4, 58: -10, 92: -8, 106: 0, 150: 0},
    )
    k(
        "Scapula.R",
        "y",
        {6: 0, 14: -14, 21: -6, 28: 4, 34: -8, 46: 4, 58: 4, 92: 4, 106: 0, 150: 0},
    )
    k(
        "Scapula.L",
        "z",
        {10: 0, 19: 6, 24: 7, 29: 3, 42: 8, 54: 6, 62: 16, 91: 14, 106: 3, 150: 2},
    )
    k(
        "Scapula.R",
        "z",
        {10: 0, 19: 13, 24: 4, 29: 13, 42: 8, 54: 13, 62: 9, 91: 6, 106: 3, 150: 2},
    )

    # Head and gaze, in degrees from the way she faces. She watches him, then
    # looks anywhere else, then the eyes come back before the head does.
    path = clip.path
    t = clip.t
    x, y = path.to_root((np.zeros(len(t)), -5 - road(t, TAP)))
    him = np.degrees(np.arctan2(x, -(y + 150)))
    him = np.clip(him, -10, 60)
    head_on = s.route((3, 16, 0.55), (17, 24, 0.15), (28, 44, 0.75), (48, 62, 0.8), (97, 113, 0.0),
                      (139, 150, 0.72), (165, 182, 0.0), first=0)  # fmt: skip
    away = s.route(
        (97, 114, -26), (115, 122, -30), (125, 135, -12), (139, 150, 0), first=0
    )
    head = s.follow(head_on * him + away, 5, 0.75)
    look_on = s.route(
        (1, 6, 1.0), (90.5, 99, 0.0), (128, 138, 1.0), (165, 172, 0), first=0
    )
    dart = s.route(
        (90.5, 99, -30), (111, 115, -46), (120, 125, -38), (128, 138, 0), first=0
    )
    gaze = look_on * him + dart
    # The eyes go as far as they can for the glance out of the corner.
    most = 14 + 4 * moves.ease((t - 126) / 9)
    eye = most * np.tanh((gaze - head) / most)
    clip.track("Look", "x", 300 * np.tan(np.radians(eye)))
    clip.track("Neck", "turn z", 0.25 * s.later(head, 2))
    clip.track("Head", "turn z", 0.78 * head)
    chin = moves.Curve({0: 2, 8: 2, 21: -6, 30: 0, 41: 6, 50: -6, 60: -4, 76: -3, 90: -4, 97: 2, 112: -13, 124: -16, 137: -11,
                        149: -2, 158: -3, 166: -9, 173: -7, 183: -3})(t)  # fmt: skip
    clip.track("Head", "turn x", chin)
    clip.track(
        "Look",
        "z",
        {
            6: 10,
            21: 14,
            40: 12,
            60: 8,
            92: 8,
            98: 44,
            114: 62,
            127: 54,
            137: 14,
            168: 6,
        },
    )
    clip.track("Head", "turn y", {8: 0, 16: 5, 24: 3, 40: -2, 59: 10, 68.5: 15, 74: 9.5, 80: 13, 90: 11,
                                  104: -3, 118: -6, 140: -5, 156: 6, 170: 3})  # fmt: skip


def tail(clip):
    s = clip.signals
    # It streams through the bound, whips forward over her back in the braking,
    # then curls high like a question mark.
    lift = moves.Curve({0: 0, 5: -10, 12: 4, 18: -14, 24: 10, 31: 30, 38: 28, 46: -14, 55: 14, 66: 8, 80: 11, 94: 6, 106: 12, 124: 5,
                        140: 11, 158: 2, 183: 0})(clip.t)  # fmt: skip
    swing = moves.Curve({0: 0, 8: 6, 16: -8, 24: 4, 31: -3, 40: 20, 53: -8, 64: 10, 73: -13, 82: 11, 93: -7, 105: 8, 117: -8,
                         131: 7, 146: -6, 162: 4, 183: 0})(clip.t)  # fmt: skip
    clip.track("Tail", "turn x", {5: -14, 12: -4, 18: -8, 24: 10, 31: 44, 37: 34, 45: 4, 54: 18, 66: 14, 92: 14, 108: 12, 150: 4})  # fmt: skip
    clip.track("Tail", "turn z", 0.8 * swing)
    braking, whip = s.bump(28, 38, 64, 0.8), s.bump(28, 40, 58)
    # Each joint follows the one before, later still while she brakes.
    for i in range(1, lr.TAIL_JOINTS + 1):
        out = (i / lr.TAIL_JOINTS) ** 0.8
        late = i * (1.5 + braking)
        hook = 9 * out**2 * s.later(whip, i)
        clip.track(
            f"Tail {i}", "turn x", (0.12 + 0.34 * out) * s.later(lift, late) + hook
        )
        clip.track(
            f"Tail {i}", "turn z", (0.3 + 0.9 * out) * s.later(swing, late + 0.6 * i)
        )
    clip.track("Tail", "Straight", {10: 0.6, 20: 0.4, 32: 0.3, 48: 0.1, 60: 0, 150: 0})
    clip.track(
        "Tail",
        "Curl",
        {10: 0.1, 22: 0.1, 34: 0.84, 45: 1.45, 54: 0.9, 64: 0.4, 100: 0.3, 150: 0.1},
    )
    clip.track("Tail", "Steady", {24: 0.5, 100: 0.4})


def face(clip):
    s = clip.signals
    k = clip.track
    for side, sign in (("L", 1), ("R", -1)):
        k(f"Look aim.{side}", "x", {90: sign * lr.SPLAY})
        lag = 0 if sign > 0 else 2
        k(f"Ear.{side}", "turn x", {6 + lag: -36, 14 + lag: -20, 21 + lag: 6, 27 + lag: -26, 34 + lag: -8, 44 + lag: 12,
                                    52 + lag: -14, 60 + lag: 6, 76: 3, 90: 5, 100 + lag: -16, 112: -6, 134: -8, 146 + lag: 6, 160: 2})  # fmt: skip
        k(f"Ear tip.{side}", "turn x", {8 + lag: -14, 17 + lag: -8, 24 + lag: 4, 30 + lag: -15, 38: -4, 47: 4, 56 + lag: -10,
                                        64: 0, 92: 0, 103: -9, 116: -2, 160: -2})  # fmt: skip
    lids = (
        0.02
        + s.bump(20, 24, 33, 0.35)
        + s.bump(40, 44.5, 54, 0.9, 1)
        + s.bump(90, 94, 103, 0.92, 1)
    )
    lids = (
        lids
        + s.bump(104, 116, 136, 0.28, 12)
        + s.bump(160, 167, 179.5, 0.9, 4)
        + 0.1 * moves.ease((clip.t - 50) / 20)
    )
    k("Face", "Blink", np.clip(lids, 0, 1))
    k(
        "Face",
        "Squint",
        {
            14: 0.2,
            23: 0.6,
            34: 0.2,
            58: 0.4,
            90: 0.45,
            100: 0.1,
            134: 0.1,
            148: 0.4,
            165: 0.5,
        },
    )
    k(
        "Face",
        "Smile",
        {
            12: 1,
            24: 1,
            40: 0.5,
            56: 0.9,
            90: 0.9,
            102: 0.15,
            130: 0.1,
            143: 0.35,
            156: 0.4,
            172: 0.65,
        },
    )
    sly = s.route((134, 144, 1.0), (167, 183, 0.0), first=0)
    grin = s.route((94, 104, 0.0), first=1.0)
    k("Face", "Blink.R", 0.13 * sly)
    k("Mouth.R", "z", 9.5 * grin + 13 * sly)
    k("Mouth.R", "x", -5 * grin - 4.5 * sly)
    k("Mouth.L", "z", -6 * grin - 6 * sly)
    up = s.route((96, 108, 1.0), (129, 138, 0.0), first=0)
    k("Brow.L", "z", 4.5 * up - 2.5 * sly)
    k("Brow.R", "z", 4.5 * up + 2 * sly)
    k("Brow inner.R", "z", 7 * grin + 1 * up + 6 * sly)
    k("Brow outer.R", "z", 5 * grin + 5 * sly)
    k("Brow inner.L", "z", {20: 1.5, 160: 1.5})
    k("Chest", "Breath", {10: 0.6, 24: 0.3, 40: -0.8, 52: 0.8, 70: -0.5, 88: 0.8, 104: -0.4, 122: 0.7, 140: -0.6, 158: 1.0, 172: -0.4})  # fmt: skip
    k("Front toes.L", "turn x", *held({8: 4, 14: -8, 20: -10, 22: 6, 24: 10, 27: -8, 33: 10, 37: -5, 41: 0, 45: 0, 52: 12, 58: -10, 63: -6,
                                 68: 12, 73: -9, 78: 8, 83: -8, 92: -6, 100: 4, 106: -4, 110: 0, 128: 0, 134: 10, 141: -4, 145: 0}))  # fmt: skip
    k("Front toes.R", "turn x", *held({8: 0, 13: -10, 18: 0, 20: 0, 23: 14, 29: -4, 32: 0, 38: 0, 41: 8, 43: -3, 46: 0, 112: 0, 117: 8, 123: -4, 126: 0}))  # fmt: skip
    for side, land in (("R", 22), ("L", 24)):
        k(f"Hind toes.{side}", "turn x", *held({4 if side == "R" else 5: 0, 8: 14, 14: 18, land - 3: -6, land + 1: 0, land + 4: 0, 50: 0, 160: 0}))  # fmt: skip


def clip():
    out = moves.Clip(NAME, FRAMES, (luna_run, 1), (luna_idle, 1), travel())
    legs(out)
    body(out)
    tail(out)
    face(out)
    return out


def check(rig, clip, expect, at):
    """The pat meets his shoulder, and nothing else of her ever touches him."""
    import bpy
    import luna_tag_partner as partner
    from check_luna_moves import MM, tree
    from check_luna_run import shapes

    _, group = partner.bring(TAP)
    graph = bpy.context.evaluated_depsgraph_get()
    skin = bpy.data.objects[lr.SKIN]
    rest = lr.points_of(skin)

    def faces(mesh):
        mesh.calc_loop_triangles()
        out = np.empty(len(mesh.loop_triangles) * 3, np.int32)
        mesh.loop_triangles.foreach_get("vertices", out)
        return out.reshape(-1, 3)

    def solid(objects):
        """The evaluated surface of a few objects as one tree, in units."""
        points, tris, count = [], [], 0
        for obj in objects:
            shape = obj.evaluated_get(graph)
            tris.append(faces(shape.to_mesh()) + count)
            shape.to_mesh_clear()
            points.append(shapes(graph, obj))
            count += len(points[-1])
        return tree(np.concatenate(points), np.concatenate(tris))

    # The clear lenses are left out, and so is what lies inside his head.
    inside = ("ens", "ornea", "Follicle", "Iris", "Catchlight", "Tongue", "Inside", "Sclera", "Tear")  # fmt: skip
    him = [o for o in group.all_objects
           if o.type == "MESH" and not any(k in o.name for k in inside)]  # fmt: skip
    coat = [o for o in him if o.name == partner.SKIN]
    pads = [
        o
        for o in bpy.data.objects
        if o.name.startswith("Pad") and o.name.endswith("FL")
    ]
    hers = faces(skin.data)
    x, y, z = rest[hers].mean(axis=1).T
    paw = (z < 70) & (x > 0) & (y < 0)
    head = np.flatnonzero((rest[:, 2] > 350) & (rest[:, 1] < -60))[::23]
    lead = max(PAT)

    def moved(points, t):
        m = np.array(partner.beside(clip.path, t, TAP))
        return points @ m[:3, :3].T + m[:3, 3] * moves.UNIT

    def depth(surface, points):
        """How far points are off a surface in millimeters. Below zero is inside."""
        out = []
        for p in points:
            spot, normal, _, away = surface.find_nearest(p)
            out.append(away * MM * (1 if (p - np.array(spot)) @ normal >= 0 else -1))
        return np.array(out)

    contact = {}
    for t in np.arange(TAP - 2, lead + 3, 0.5):
        at(t)
        surface = solid(coat)
        palm = np.concatenate([shapes(graph, o) for o in pads])
        part = np.unique(hers[paw])
        gaps = [
            depth(surface, moved(p, t)).min() for p in (palm, shapes(graph, skin)[part])
        ]
        contact[t] = gaps
        print(
            f"      {t:g}: pads {gaps[0]:+.1f} mm from his shoulder, skin of the paw {gaps[1]:+.1f} mm"
        )
    gap = contact[TAP][0]
    expect(-8 < gap < 6, f"Pads meet his shoulder at the tap: {gap:+.1f} mm")
    held = [contact[t][0] for t in np.arange(TAP, lead + 0.1, 0.5)]
    expect(
        max(held) < 6,
        f"The paw follows the shoulder to {lead}: pads {min(held):+.1f} to {max(held):+.1f} mm",
    )
    low = min(min(v) for v in contact.values())
    expect(low > -8, f"The pat stays soft: {low:+.1f} mm at the deepest")
    before = min(contact[t][0] for t in (TAP - 2, TAP - 1.5))
    expect(before > 6 and contact[lead + 2][0] > 6,
           f"The paw arrives and leaves: {before:+.1f} mm two frames before, {contact[lead + 2][0]:+.1f} mm two after")  # fmt: skip

    hits, near = [], (1e9, 0)
    for t in np.arange(0, FRAMES + 0.1, 1):
        at(t)
        theirs = solid(him)
        co = moved(shapes(graph, skin), t)
        near = min(near, (min(theirs.find_nearest(p)[3] for p in co[head]) * MM, t))
        for name, part in (("paw", hers[paw]), ("body", hers[~paw])):
            if name == "paw" and TAP - 1 <= t <= lead + 1:
                continue
            found = tree(co, part).overlap(theirs)
            if found:
                k = part[[a for a, _ in found]].ravel()
                hits.append(
                    f"{name} {t:g}: {len(found)}, sculpt point {rest[k].mean(0).round()}"
                )
    expect(
        not hits,
        "She never passes through him" + "".join(f"\n        {h}" for h in hits),
    )
    expect(
        near[0] > 10,
        f"Her face stays clear of him, {near[0]:.0f} mm at the closest, at {near[1]:g}",
    )


def build(rig):
    return clip().build(rig)


if __name__ == "__main__":
    moves.main(sys.modules[__name__])
