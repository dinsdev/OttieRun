"""Luna's Run: an in-place rotary gallop at 60 fps for ground moving +Y at 8 m/s.

    blender --factory-startup -b --python-exit-code 1 -P luna_run.py -- [RIG] [OUT] [PICTURES]

RIG is a neutral rig from `build_luna_rig.py`. It is only read. OUT gets the
rig with the action. PICTURES, when given, is a folder for contact sheets.

One stride is 30 frames and 4 m. Ottie takes 24 frames and 3.2 m, so she covers
a quarter more ground with every bound and the two meet on the same beat every
two seconds. Times below count frames from the landing of the right hind paw,
so time 0 is frame 1. Moves are in units, 500 per meter, and turns in degrees.

    0 to 4   right hind paw       14 to 18  left front paw
    2 to 6   left hind paw        17 to 21  right front paw
    6 to 14  stretched flight     21 to 30  gathered flight

Each paw is down for 4 frames, 0.53 m of ground, which is all her short legs can
span without lifting off the pads. `check_luna_run.py` tests the result.
"""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_rig as lr

NAME, FPS, FRAMES = "Run", 60, 30
SPEED = 8.0  # Meters per second.
STEP = SPEED / FPS * lr.UNIT  # Units the ground travels in one frame.
STANCE = 4  # Frames a paw stays down.
LANDS = {"Hind.R": 0, "Hind.L": 2, "Front.L": 14, "Front.R": 17}


class Loop:
    """A smooth closed curve through a few keys, with even changes of speed.

    Speed and its rate of change both run through every key. `slopes` pins the
    speed at a key, as one number or as a pair for the two sides of a landing.
    """

    def __init__(self, keys, slopes=None):
        self.t = np.array(sorted(keys), float)
        self.v = np.array([keys[t] for t in sorted(keys)], float)
        slopes = slopes or {}
        n = len(self.t)
        gap = np.diff(np.append(self.t, self.t[0] + FRAMES))
        rise = np.diff(np.append(self.v, self.v[0])) / gap
        a, b = np.eye(2 * n), np.zeros(2 * n)  # Speed before each key, then after.
        for k, t in enumerate(self.t):
            before, after = k, n + k
            if t in slopes:
                pair = slopes[t]
                pair = pair if isinstance(pair, tuple) else (pair, pair)
                b[before], b[after] = pair
                continue
            last, following = (k - 1) % n, (k + 1) % n
            h, g = gap[last], gap[k]
            a[after] = 0
            a[after, [n + last, before, after, following]] = 1 / h, 2 / h, 2 / g, 1 / g
            b[after] = 3 * (rise[last] / h + rise[k] / g)
            a[before, after] = -1
        solved = np.linalg.solve(a, b)
        self.before, self.after, self.gap = solved[:n], solved[n:], gap

    def __call__(self, t):
        t = (t - self.t[0]) % FRAMES + self.t[0]
        k = int(np.searchsorted(self.t, t + 1e-9) - 1)
        m = (k + 1) % len(self.t)
        g, u = self.gap[k], (t - self.t[k]) / self.gap[k]
        w = 1 - u
        return (self.v[k] * (1 + 2 * u) * w * w + self.v[m] * u * u * (3 - 2 * u)
                + g * u * w * (self.after[k] * w - self.before[m] * u))  # fmt: skip


def wave(middle, size, peak, beats=1):
    """Keys of a plain swing that is highest at `peak`."""
    count = 6 * beats
    times = [k * FRAMES / count for k in range(count)]
    return {t: middle + size * cos(2 * pi * beats * (t - peak) / FRAMES) for t in times}


# Paws. Each row places the ball of the paw, the joint behind the toes.
# Time from its landing: y, height above standing, pitch of the paw (toes down
# is positive) and how much of that pitch the toes give back by staying flat.
# From 0 to 4 the paw is on the ground and only pitch and roll apply.

HIND = {
    "y": -44,
    "stance": {0: (0, -5), 1: (0, 0), 2: (6, 6), 3: (22, 22), 4: (40, 40)},
    "flight": {
        5.5: (274, 36, 68, 22), 7.5: (301, 82, 86, 4), 10: (299, 110, 90, 0),
        13: (264, 102, 80, 0), 16: (222, 78, 66, 0), 19: (181, 60, 52, 0),
        22: (142, 54, 38, 0), 24: (94, 48, 22, 0), 26: (30, 42, 4, 0),
        28: (-32, 28, -12, 0),
    },
    "x": {0: 0, 4: 0, 10: 2, 18: 6, 24: 9, 28: 4},
    "toes": {0: -4, 1: 0, 4: 0, 8: 16, 14: 20, 20: 12, 26: -8},
}  # fmt: skip
# The left hind paw leads: a lower kick, an earlier swing, a landing further ahead.
HIND_LEAD = HIND | {
    "flight": {
        5.5: (276, 34, 68, 22), 7.5: (302, 64, 84, 4), 10: (300, 84, 82, 0),
        13: (260, 76, 68, 0), 16: (202, 60, 54, 0), 19: (136, 50, 40, 0),
        22: (74, 46, 24, 0), 24: (36, 44, 8, 0), 26: (-8, 40, -6, 0),
        28: (-48, 24, -12, 0),
    },
}  # fmt: skip
# The front paws clear out of the way early, so the hind paws can come under her.
# Lifted any higher on the way forward, the elbow would sit pinned at its limit.
FRONT = {
    "y": -236,
    "stance": {0: (0, -5), 1: (0, 0), 2: (7, 7), 3: (24, 24), 4: (42, 42)},
    "flight": {
        5: (48, 24, 66, 26), 6.5: (24, 48, 78, 6), 8: (-28, 53, 62, 0),
        10: (-100, 54, 38, 0), 12: (-158, 59, 20, 0), 15: (-214, 72, 8, 0),
        18: (-252, 90, 2, 0), 21: (-272, 102, 0, 0), 24: (-278, 90, -2, 0),
        27: (-270, 48, -7, 0),
    },
    "x": {0: 0, 4: 0, 9: -7, 14: -6, 20: 0},
    "toes": {0: -6, 1: 0, 4: 0, 8: 18, 14: 14, 20: 0, 26: -10},
}  # fmt: skip
# The pads give a little as a paw rolls. These nudges, in millimeters along and
# up by degrees of roll, keep the loaded pad on one spot of the ground.
GRIP = {
    "Hind": ((-5, 0, -1.4), (0, 0, 0), (1.2, -0.35, 0.43), (2.4, -0.59, 0.72), (3.9, -0.74, 0.89),
             (6, -0.82, 0.98), (12.5, -0.95, 1.06), (22, -1.22, 1.09), (27.6, -1.44, 1.14),
             (33, -1.89, 1.20), (37.4, -2.31, 1.26), (40, -2.56, 1.41)),
    "Front": ((-5, 0, -1.2), (0, 0, 0), (1.4, -0.55, 0.62), (2.8, -0.92, 1.05), (4.6, -1.15, 1.31),
              (7, -1.28, 1.45), (13.9, -1.41, 1.50), (24, -1.63, 1.42), (30, -1.84, 1.37),
              (35.8, -2.09, 1.34), (40, -2.33, 1.33), (42, -2.50, 1.41)),
}  # fmt: skip
PAWS = {
    "Hind.R": (HIND, -8),
    "Hind.L": (HIND_LEAD, -14),
    "Front.L": (FRONT, 16),
    "Front.R": (FRONT, 0),
}


class Paw:
    """The path of one paw as control values at any time from its landing."""

    def __init__(self, rig, label):
        leg, side = label.split(".")
        table, self.ahead = PAWS[label]
        self.sign = 1 if side == "L" else -1
        self.start = table["y"] + self.ahead
        self.table = table
        end = self.start + STEP * STANCE
        y = {0: self.start, STANCE: end}
        z = {0: 0.0, STANCE: 0.0}
        pitch = {t: p for t, (p, _) in table["stance"].items()}
        roll = {t: r for t, (_, r) in table["stance"].items()}
        for t, (a, b, c, d) in table["flight"].items():
            y[t], z[t], pitch[t], roll[t] = a + self.ahead, b, c, d
        # The paw meets the ground already moving back, then travels with it.
        self.y = Loop(y, {0: (12.0, STEP), STANCE: STEP})
        self.z = Loop(z, {0: (-11.0, 0.0), STANCE: (0.0, 14.0)})
        self.pitch = Loop(pitch, {0: 0.0})
        self.roll = Loop(roll)
        still = {0: 0.0, STANCE: 0.0}
        self.x, self.toes = Loop(table["x"], still), Loop(table["toes"])
        bones = rig.data.bones
        self.ball = np.array(bones[f"MCH-{leg} ball.{side}"].head_local) * lr.UNIT
        palm = np.array(bones[f"{leg} paw.{side}"].head_local) * lr.UNIT
        self.arm = self.ball - palm
        self.grip = np.array(GRIP[leg]) * [1, lr.UNIT / 1000, lr.UNIT / 1000]

    def __call__(self, t):
        """Control move in units, paw turn and roll in degrees."""
        t = t % FRAMES
        roll = self.roll(t)
        down = t <= STANCE + 1e-6
        y = self.start + STEP * t if down else self.y(t)
        z = 0.0 if down else self.z(t)
        turn = 0.0 if down else self.pitch(t) - max(roll, 0)
        a = radians(turn)
        _, ay, az = self.arm
        hang = np.array([ay * cos(a) - az * sin(a), ay * sin(a) + az * cos(a)])
        move = np.array([y - self.ball[1], z]) + self.arm[1:] - hang
        # Full on the ground, gone a few frames before and after.
        near = 1 if down else max(0, 1 - min(t - STANCE, FRAMES - t) / 3)
        for k in (0, 1):
            move[k] += near**2 * np.interp(roll, self.grip[:, 0], self.grip[:, k + 1])
        return (self.sign * self.x(t), *move, turn, roll)


# Body. Each entry is a control, a channel and its keys.


def body_tracks():
    tracks = {
        # Two low, soft arcs per stride: down on each pair of paws, up between.
        ("Body", "z"): Loop({3: -22, 10: 6, 17: -20, 25: 8}),
        ("Body", "y"): Loop(wave(0, 5, 20)),
        ("Body", "x"): Loop(wave(0, 3, 9)),
        ("Body", "turn x"): Loop({4: -5, 10: -3, 17: 6, 25: -1}),
        ("Body", "turn y"): Loop(wave(0, 2.0, 4)),
        # The back rounds up in the air before the hind paws land and opens long
        # after they push off.
        ("Hips", "turn x"): Loop({0: -32, 4: -8, 10: 16, 16: 4, 22: -22, 27: -40}),
        ("Hips", "y"): Loop({0: -28, 4: 6, 9: 28, 15: 14, 21: -10, 26.5: -32}),
        ("Hips", "z"): Loop({0: 0, 3.5: -5, 9: 4, 20: 4}),
        ("Hips", "turn z"): Loop(wave(0, 5, 19)),
        ("Hips", "turn y"): Loop(wave(0, 4, 1)),
        ("Chest", "turn x"): Loop({1: 14, 6: 4, 11: 1, 16: 4, 21: 19, 26: 30}),
        ("Chest", "y"): Loop({1: 14, 6: -10, 12: -28, 16.5: -17, 21.5: 10, 26.5: 31}),
        ("Chest", "z"): Loop({4: 0, 10: 0, 16.5: -5, 25: 12}),
        ("Chest", "turn z"): Loop(wave(0, 4, 18)),
        ("Chest", "turn y"): Loop(wave(0, 3, 17)),
        ("Back", "z"): Loop({3: 6, 10: -10, 18: 6, 26: 42}),
        ("Neck", "turn x"): Loop(wave(6, 3, 24)),
        ("Head", "y"): Loop(wave(-49, 16, 27)),
        ("Head", "z"): Loop({4.5: -53, 11: -42, 19: -56, 26.5: -48}),
        ("Head", "turn x"): Loop(wave(2, 1.6, 22)),
    }
    for side in "LR":
        s = 1 if side == "L" else -1
        land = LANDS[f"Front.{side}"]
        tracks[f"Scapula.{side}", "y"] = Loop({(land + k) % FRAMES: v for k, v in
                                               {-2: -16, 2: -2, 5.5: 11, 13: 5, 21: -10}.items()})  # fmt: skip
        tracks[f"Scapula.{side}", "z"] = Loop({(land + k) % FRAMES: v for k, v in
                                               {-3: 0, 2: 7, 7: 1, 16: 0}.items()})  # fmt: skip
        tracks[f"Ear.{side}", "turn x"] = Loop(wave(-27, 10, 21.5 + s / 2))
        tracks[f"Ear tip.{side}", "turn x"] = Loop(wave(-8, 7, 24.5 + s / 2))
    # It swings to her left as it drops, so from behind it does not hang like a leg.
    tracks["Tail", "turn x"] = Loop(wave(-5, 6, 28))
    tracks["Tail", "turn z"] = Loop(wave(0, 7, 8))
    # The wave runs down the tail and grows. Together with the resting curve in
    # HOLD it never lets the tail go straight like a rod.
    for i in range(1, 10):
        tracks[f"Tail {i}", "turn x"] = Loop(wave(0, 3 + 0.9 * i, 29 + 2.6 * i))
        tracks[f"Tail {i}", "turn z"] = Loop(wave(0, 1.6 + 0.45 * i, 8 + 1.3 * i))
    return tracks


HOLD = {
    ("Head", "Steady"): 1.0,
    ("Head", "Float"): 1.0,
    ("Tail", "Straight"): 0.5,
    ("Tail", "Steady"): 0.6,
    ("Tail", "Curl"): -0.15,
    ("Face", "Smile"): 0.9,
    ("Face", "Squint"): 0.2,
    ("Look aim.L", "x"): lr.SPLAY,
    ("Look aim.R", "x"): -lr.SPLAY,
    # A lopsided smirk under one raised brow, so the hunt reads as a game.
    ("Mouth.R", "z"): 9.5,
    ("Mouth.R", "x"): -5.0,
    ("Mouth.L", "z"): -6.0,
    ("Brow inner.R", "z"): 7.0,
    ("Brow outer.R", "z"): 5.0,
    ("Brow inner.L", "z"): 1.5,
}
AXES = {"x": 0, "y": 1, "z": 2}


def key(bag, bone, path, index, rows):
    """One channel from (time, value, speed before, speed after) rows.

    The handles repeat the solved curve exactly, and the last key repeats the
    first in value and speed.
    """
    curve = bag.fcurves.new(
        bone.path_from_id() + path, index=index, group_name=bone.name
    )
    curve.auto_smoothing = "NONE"
    if len(rows) == 1:
        curve.keyframe_points.insert(1, rows[0][1])
        return curve
    first = rows[0]
    rows = [*rows, (first[0] + FRAMES, *first[1:])]
    points = curve.keyframe_points
    points.add(len(rows))
    for k, (point, (t, value, before, after)) in enumerate(zip(points, rows)):
        point.co = 1 + t, value
        point.interpolation = "BEZIER"
        point.handle_left_type = point.handle_right_type = "FREE"
        back = (rows[k][0] - rows[k - 1][0] if k else rows[-1][0] - rows[-2][0]) / 3
        on = (rows[k + 1][0] - t if k + 1 < len(rows) else rows[1][0] - rows[0][0]) / 3
        point.handle_left = 1 + t - back, value - before * back
        point.handle_right = 1 + t + on, value + after * on
    curve.modifiers.new("CYCLES")
    curve.update()
    return curve


def sampled(f, times, corners=()):
    """Rows for `key` from any function of time. Corners keep both speeds."""
    rows, e = [], 1e-4
    for t in times:
        before, after = (f(t) - f(t - e)) / e, (f(t + e) - f(t)) / e
        if t not in corners:
            before = after = (before + after) / 2
        rows.append((t, f(t), before, after))
    return rows


def constant(rows):
    values = [r[1] for r in rows]
    return max(values) - min(values) < 1e-7


def body(bag, rig):
    pose = rig.pose.bones
    for (name, channel), track in body_tracks().items():
        path = ".rotation_euler" if channel.startswith("turn") else ".location"
        scale = pi / 180 if channel.startswith("turn") else 1 / lr.UNIT
        times = sorted({0.0, *(t % FRAMES for t in track.t)})
        rows = [
            (t, v * scale, a * scale, b * scale) for t, v, a, b in sampled(track, times)
        ]
        key(
            bag,
            pose[name],
            path,
            AXES[channel[-1]],
            rows[:1] if constant(rows) else rows,
        )
    for (name, slider), value in HOLD.items():
        if slider in AXES:
            key(
                bag, pose[name], ".location", AXES[slider], [(0, value / lr.UNIT, 0, 0)]
            )
        else:
            key(bag, pose[name], f'["{slider}"]', 0, [(0, value, 0, 0)])


def legs(bag, rig):
    pose = rig.pose.bones
    for label, land in LANDS.items():
        leg, side = label.split(".")
        path = Paw(rig, label)
        # Every frame around the landing and the push, every second one in the air.
        local = [0, 1, 2, 3, 4, 5, 6, 7, *range(8, 28, 2), 28, 29]
        times = sorted((land + t) % FRAMES for t in local)
        if times[0]:
            times = [0, *times]
        corner = {(land + t) % FRAMES for t in (0, STANCE)}
        paw, roll, toes = (
            pose[f"{leg} {part}.{side}"] for part in ("paw", "roll", "toes")
        )
        for bone, channel, index, k, scale in (
            (paw, ".location", 0, 0, 1 / lr.UNIT),
            (paw, ".location", 1, 1, 1 / lr.UNIT),
            (paw, ".location", 2, 2, 1 / lr.UNIT),
            (paw, ".rotation_euler", 0, 3, pi / 180),
            (roll, ".rotation_euler", 0, 4, pi / 180),
        ):
            key(
                bag,
                bone,
                channel,
                index,
                sampled(
                    lambda t, k=k, scale=scale, path=path, land=land: (
                        path(t - land)[k] * scale
                    ),
                    times,
                    corner,
                ),
            )
        key(bag, toes, ".rotation_euler", 0,
            sampled(lambda t, path=path, land=land: path.toes((t - land) % FRAMES) * pi / 180, times))  # fmt: skip


def rest_of(bag, rig):
    """Hold every other channel at neutral, so no earlier pose shows through."""
    for bone in lr.controls(rig):
        if bone.name == "Root":
            continue
        groups = [(".location", bone.location, bone.lock_location),
                  (".rotation_euler", bone.rotation_euler, bone.lock_rotation)]  # fmt: skip
        for path, values, locks in groups:
            for i in range(3):
                if (
                    not locks[i]
                    and bag.fcurves.find(bone.path_from_id() + path, index=i) is None
                ):
                    key(bag, bone, path, i, [(0, 0.0, 0, 0)])
        for name in tuple(bone.keys()):
            path = f'["{name}"]'
            if (
                not name.startswith("_")
                and bag.fcurves.find(bone.path_from_id() + path) is None
            ):
                default = bone.id_properties_ui(name).as_dict()["default"]
                key(bag, bone, path, 0, [(0, float(default), 0, 0)])


def build(rig):
    """Make the looping action on a rig and return it."""
    old = bpy.data.actions.get(NAME)
    if old:
        bpy.data.actions.remove(old)
    lr.reset(rig)
    action = bpy.data.actions.new(NAME)
    action.use_fake_user = action.use_frame_range = action.use_cyclic = True
    action.frame_start, action.frame_end = 1, FRAMES + 1
    slot = action.slots.new(rig.id_type, rig.name)
    bag = action_ensure_channelbag_for_slot(action, slot)
    body(bag, rig)
    legs(bag, rig)
    rest_of(bag, rig)
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = slot
    return action


def main():
    given = [Path(p).resolve() for p in sys.argv[sys.argv.index("--") + 1 :]]
    source, dest = given[:2]
    if source == dest or "Characters" in dest.parts:
        raise SystemExit(
            "Save the run beside the drafts, not over the rig or a character"
        )
    bpy.ops.wm.open_mainfile(filepath=str(source))
    rig = bpy.data.objects[lr.RIG]
    build(rig)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    print(
        f"{NAME}: {FRAMES} frames at {FPS} fps, {SPEED * FRAMES / FPS:.2f} m a stride, saved {dest}"
    )
    if len(given) > 2:
        from luna_run_pictures import arcs, film, sheets

        ground = sheets(rig, given[2])
        arcs(rig, ground, given[2])
        film(ground, given[2])


if __name__ == "__main__":
    main()
