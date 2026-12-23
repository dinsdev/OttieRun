"""Luna's Bound: from the crouch in one long, low leap into the gallop.

    blender --factory-startup -b --python-exit-code 1 -P luna_bound.py -- [RIG] [OUTPUT] [PICTURES] [VIEWS] [TIMES]

Times are frames from the start. From `TOUCH` on she plays the end of a Run
stride, so the clip runs into Run frame 1 without a seam.

    0 to 12    sinks onto her haunches and coils, chest and head stay low
    12, 14     the front paws leave, left first, and reach
    13 to 21   both hind paws drive, the left one leaves at 20, the right at 21
    21 to 40   one flight of 2.5 m, highest at 32
    40 to 44   left front paw       43 to 47  right front paw
    47 to 56   gathered flight, up to the landing of the right hind paw
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_crouch
import luna_moves as moves
import luna_run as run

NAME = "Bound"
FRAMES = 56
OFF = {"Front.L": 12, "Front.R": 14, "Hind.L": 20, "Hind.R": 21}
GONE = OFF["Hind.R"]
SHIFT = FRAMES - run.FRAMES  # Clip time of the start of the Run stride.
TOUCH = SHIFT + run.LANDS["Front.L"]
RISE = 60  # Units the leap lifts her over a straight line from takeoff to landing.


def arc(t):
    """Height the leap adds to a paw, as a thrown weight flies."""
    u = min(max((t - GONE) / (TOUCH - GONE), 0), 1)
    return 4 * RISE * u * (1 - u)


def travel():
    """She rocks back a little, then gains nearly all her speed in the last frames of the push."""
    speeds = {
        0: 0,
        4: -0.2,
        10: 0,
        17: 2.25,
        GONE: 7.35,
        23: run.SPEED,
        FRAMES: run.SPEED,
    }
    go = moves.cover(FRAMES, speeds, {23: 0})
    return moves.Path(FRAMES, go)


def into_run(loop, keys, start, slopes=None):
    """Keys that play a Run track exactly from `start` on, after some of our own."""
    keys, slopes = dict(keys), dict(slopes or {})
    e = 1e-4
    t = start - SHIFT
    keys[start] = loop(t)
    slopes[start] = (loop(t + e) - loop(t - e)) / (2 * e)
    for t, value, before, after in zip(
        loop.t, loop.v, loop.before, loop.after, strict=True
    ):
        at = t % run.FRAMES + SHIFT
        if start < at < FRAMES:
            keys[at], slopes[at] = value, (before, after)
    return keys, slopes


# Our own keys before the Run takes over: (control, channel): (start, keys).
BODY = {
    # Shaped so that her center of mass sinks, speeds up until takeoff and then falls freely.
    ("Body", "z"): (51, {5: -62, 10: -74, 13: -76, 16: -71, 19: -48, GONE: -23,
                         26: 33, 31: 43, 36: 29, TOUCH: -10, 44: -37}),
    ("Body", "y"): (TOUCH, {6: 16, 11: 14, 16: 12, 22: 4, 29: -3}),
    ("Body", "x"): (TOUCH, {5: 3, 12: -2}),
    ("Body", "turn x"): (TOUCH, {8: 9, 13: 6, 21: -19, 27: -12, 34: 1}),
    ("Body", "turn y"): (TOUCH, {11: 0, 20: -1, 30: -4}),
    ("Hips", "turn x"): (TOUCH, {10: -30, 15: -20, 22: 16, 26: 20, 34: 9}),
    ("Hips", "y"): (TOUCH, {6: -4, 11: -10, 15: -8, 21: 30, 27: 33, 34: 24}),
    ("Hips", "z"): (TOUCH, {10: 5, 15: 11, 21: 16, 28: 4}),
    ("Hips", "turn z"): (TOUCH, {5: 5, 14: 0, 21: -4, 30: -1}),
    ("Hips", "turn y"): (TOUCH, {5: 3, 14: 4, 20: 2, 30: -4}),
    ("Chest", "turn x"): (TOUCH, {8: -2, 15: -6, 22: -6, 30: -2}),
    ("Chest", "y"): (TOUCH, {8: 0, 12: 2, 21: -32, 28: -34, 35: -30}),
    ("Chest", "z"): (TOUCH, {5: -50, 14: -50, 22: -44, 31: -20}),
    ("Chest", "turn z"): (TOUCH, {11: -3, 21: 5, 30: 2}),
    ("Chest", "turn y"): (TOUCH, {21: -3, 30: 0}),
    ("Back", "z"): (TOUCH, {10: 30, 15: 16, 23: -14, 34: -2}),
    ("Neck", "turn x"): (TOUCH, {8: 12, 15: 14, 23: 10}),
    ("Head", "y"): (TOUCH, {9: -44, 15: -62, 23: -124, 31: -98}),
    ("Head", "z"): (48, {5: -231, 10: -220, 23: -68, 27: -27, 32: -14, TOUCH: -44, 44: -60}),
    ("Head", "turn x"): (TOUCH, {9: 2, 20: -6, 30: 0}),
    ("Tail", "turn x"): (TOUCH, {8: 37, 15: 25, 27: -17, 35: -8}),
    ("Tail", "turn z"): (TOUCH, {8: -4}),
}  # fmt: skip
SLOPES = {("Body", "z"): {GONE: 13, TOUCH: -12}}
BALL = -126.2375  # Where the ball of a front paw rests, front to back.


def clip():
    path = travel()
    out = moves.Clip(NAME, FRAMES, (luna_crouch, 1), (run, 31), path)
    tracks = run.body_tracks()
    for key, (start, keys) in BODY.items():
        out.track(*key, *into_run(tracks[key], keys, start, SLOPES.get(key)))

    for side, s in ("L", 1), ("R", -1):
        late = 0.5 - s / 2
        out.track(f"Scapula.{side}", "y", *into_run(
            tracks[f"Scapula.{side}", "y"], {8: -4, 13 + late: 2, 22: -12, 30: -14}, TOUCH - 2))  # fmt: skip
        out.track(f"Scapula.{side}", "z", *into_run(
            tracks[f"Scapula.{side}", "z"], {9: 6, 20: 0}, TOUCH - 3))  # fmt: skip
        out.track(f"Ear.{side}", "turn x", *into_run(
            tracks[f"Ear.{side}", "turn x"], {8 + late: 8, 15 + late: -30, 21: -38, 29: -24}, TOUCH))  # fmt: skip
        out.track(f"Ear tip.{side}", "turn x", *into_run(
            tracks[f"Ear tip.{side}", "turn x"], {10 + late: 3, 18 + late: -14, 23: -18, 31: -6}, TOUCH))  # fmt: skip
    for i in range(1, 10):
        # The whip runs down the tail, a little later at every joint.
        d = 0.8 * i
        keys = {6 + d: 7.5 - 0.7 * i, 16 + d: 2, 24 + d: -3 + 0.5 * i}
        out.track(
            f"Tail {i}", "turn x", *into_run(tracks[f"Tail {i}", "turn x"], keys, TOUCH)
        )
        out.track(
            f"Tail {i}",
            "turn z",
            *into_run(tracks[f"Tail {i}", "turn z"], {8 + d: 2}, TOUCH),
        )

    slider = {
        ("Tail", "Straight"): {8: 0.0, 28: 0.5, 34: 0.5, 44: 0.5},
        ("Tail", "Curl"): {9: 0.4, 15: 0.35, 29: 0.1, 38: -0.12, 44: -0.15},
        ("Face", "Smile"): {9: 0.2, 15: 0.25, 20: 1.0, 34: 1.0, 46: 0.9},
        ("Face", "Squint"): {9: 0.5, 16: 0.35, 19: 0.05, 24: 0.35, 34: 0.35, 44: 0.2},
        ("Face", "Blink"): {8: 0.1, 16: 0.0, 42: 0.0},
        ("Mouth.R", "z"): {9: 0, 15: 1, 21: 14, 32: 12, 44: 9.5},
        ("Mouth.R", "x"): {9: 0, 20: -6, 44: -5},
        ("Mouth.L", "z"): {9: -1, 15: 0, 20: 10, 30: 7, 44: -6},
        ("Brow inner.R", "z"): {9: -3, 14: -3, 20: 8, 42: 7},
        ("Brow outer.R", "z"): {9: 0, 14: 0, 20: 7, 42: 5},
        ("Brow inner.L", "z"): {9: -4, 14: -4, 20: 7, 30: 6, 44: 1.5},
        ("Brow outer.L", "z"): {9: 0, 14: 0, 20: 5, 30: 4, 44: 0},
    }  # fmt: skip
    for key, keys in slider.items():
        out.track(*key, keys)

    # The Run leaves these alone, so whatever the Crouch does with them is gone by then.
    for control in ("Neck", "Elbow.L", "Elbow.R"):
        for channel in "xyz":
            if (control, channel) != ("Neck", "x"):
                out.track(control, channel, {28: 0, 34: 0, TOUCH: 0, 48: 0})

    paws(out)
    return out


class Push(moves.Plant):
    """The second half of a stand, on the spot where the first half put the paw.

    One long plant would do, but the check samples plants over 15 frames too coarsely.
    """

    def __init__(self, before, end, roll):
        super().__init__(before.end, end, roll=roll)
        self.before = before

    # The spot is only known once the first half is solved.
    x = property(lambda self: self.before.place[0], lambda self, _: None)
    y = property(lambda self: self.before.place[1], lambda self, _: None)
    yaw = property(lambda self: self.before.place[2], lambda self, _: None)


def of_run(label, first):
    """Flight rows of the Run for one paw, from `first` frames after its landing."""
    table, ahead = run.PAWS[label]
    s = 1 if label.endswith("L") else -1
    x = run.Loop(table["x"], {0: 0.0, run.STANCE: 0.0})
    land = SHIFT + run.LANDS[label]
    if first >= run.STANCE and land + first > FRAMES:
        land -= run.FRAMES
    return {
        land + t: (s * float(x(t)), y + ahead, z, pitch, roll, 0)
        for t, (y, z, pitch, roll) in table["flight"].items()
        if t >= first
    }


class Shifted:
    """A Run loop timed from the landing of a paw, on the clock of the stride."""

    def __init__(self, loop, land):
        self.loop, self.land = loop, land
        self.t = loop.t + land
        self.v, self.before, self.after = loop.v, loop.before, loop.after

    def __call__(self, t):
        return self.loop(t - self.land)


# The reach of the front paws and the trail of the hind ones, before the Run.
# Time: x outward, y, height without the leap, pitch, roll and yaw outward.
REACH = {
    "Front.L": {15: (4, -276, 34, 16, 0, 0), 18: (3, -296, 76, 12, 0, 0), 22: (2, -322, 92, 8, 0, 0),
                28: (1, -330, 84, 5, 0, 0), 33: (0, -318, 72, 0, 0, 0)},
    "Front.R": {16: (2, -262, 30, 18, 0, 0), 19: (0, -302, 90, 14, 0, 0), 23: (0, -348, 122, 8, 0, 0),
                29: (0, -358, 114, 6, 0, 0), 35: (0, -328, 96, 0, 0, 0)},
    "Hind.L": {22: (6, 286, 30, 62, 24, 0), 25: (2, 306, 60, 80, 4, 4), 29: (-2, 294, 72, 74, 0, 8),
               34: (0, 262, 78, 62, 0, 8), 39: (4, 226, 74, 58, 0, 4)},
    "Hind.R": {23: (6, 290, 30, 62, 24, 0), 26: (8, 318, 74, 84, 4, 6), 31: (12, 326, 120, 92, 0, 14),
               36: (9, 294, 116, 84, 0, 10)},
}  # fmt: skip
# Degrees each paw has rocked over its ball while it is still on the ground.
ROLL = {
    "Front.L": {0: 0, 5: 0, 7: 0, 9: 3, 12: 34},
    "Front.R": {0: 0, 6: 0, 9: 0, 11: 3, 14: 34},
    "Hind.L": {10: 0, 14: 2, 17: 13, 20: 40},
    "Hind.R": {11: 0, 17: 3, 19: 11, 20: 22, 21: 42},
}


def paws(out):
    for label, rows in REACH.items():
        s = 1 if label.endswith("L") else -1
        front = label.startswith("Front")
        if front:
            plants = [moves.Plant(0, OFF[label], roll=ROLL[label])]
        else:
            plants = [moves.Plant(0, min(ROLL[label]))]
            plants.append(Push(plants[0], OFF[label], ROLL[label]))
        flight = {
            t: (s * x, y, z + arc(t), pitch, roll, s * yaw)
            for t, (x, y, z, pitch, roll, yaw) in rows.items()
        }
        if front:
            land = SHIFT + run.LANDS[label]
            table, ahead = run.PAWS[label]
            home = moves.HOME[label]
            # The Run places the ball of the paw, a plant the control behind it.
            y = home[1] + table["y"] + ahead - BALL
            x, y = out.path.to_ground((home[0], y), land * moves.FINE)
            plants.append(moves.Plant(
                land, land + run.STANCE, x, y, 0,
                {land + t: r for t, (_, r) in table["stance"].items()},
                land=(-12.0, -11.0), lift=(-run.STEP, 14.0)))  # fmt: skip
            flight |= of_run(label, run.STANCE)
            y, z, pitch, roll = table["flight"][27]
            flight[land - 3] = 0, y + ahead, z + arc(land - 3) / 2, pitch, roll, 0
            toes = {OFF[label] + 4: 12, 23: 0, land - 4: -10}
            start = land
        else:
            # The left hind paw folds early, so the two never trail as twins.
            flight |= of_run(label, 13 if label == "Hind.R" else 16)
            toes = {OFF[label] + 4: 18}
            start = TOUCH - 4
        flight = {t: row for t, row in flight.items() if t < FRAMES}
        out.paw(label, plants, flight)
        loop = run.Loop(run.PAWS[label][0]["toes"])
        shifted = Shifted(loop, run.LANDS[label])
        leg, side = label.split(".")
        out.track(f"{leg} toes.{side}", "turn x", *into_run(
            shifted, toes | {OFF[label] / 2: 0, OFF[label]: 0}, start, {OFF[label]: 0}))  # fmt: skip


def build(rig):
    return clip().build(rig)


if __name__ == "__main__":
    moves.main(sys.modules[__name__])
