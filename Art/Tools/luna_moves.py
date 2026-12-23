"""Shared tools for Luna's Crouch, Bound and Tag. Each move has its own file.

A `Clip` collects channels for every control and turns them into editable Bezier
keys. A one-shot clip starts and ends on frames of other actions, and every
channel meets them in value and in speed, so the clips play on without a pop.

Moves are in units, 500 per meter, and turns in degrees. Time is in frames from
the start of the clip, so time 0 is frame 1. She faces -Y and her left is +X.

The clips play in place, like Run and Idle, and Root never moves. A `Path` says
how her root travels over the ground meanwhile. The game and the film move her
by it. Planted paws are placed on the ground, so they hold still in the world.
"""

import itertools
import sys
from math import pi, radians, tau
from pathlib import Path as File

import bpy
import numpy as np
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot

sys.path.insert(0, str(File(__file__).resolve().parent))

import luna_rig as lr
import luna_run
from luna import UNIT, WORK

FPS = 60
FINE = 8  # Samples per frame while the signals are shaped.
SPEED = luna_run.SPEED  # Meters per second in the run.
STEP = luna_run.STEP  # Units of ground per frame at that speed.
AXES = {"x": 0, "y": 1, "z": 2}
LIMBS = ("Front.L", "Front.R", "Hind.L", "Hind.R")


# Signals


def ease(x):
    """0 to 1 with no jolt at either end."""
    x = np.clip(x, 0, 1)
    return x**3 * (10 - 15 * x + 6 * x * x)


def hermite(keys, values, before, after, at):
    """Cubic pieces through keys with a slope on each side of every key."""
    k = np.clip(np.searchsorted(keys, at, "right") - 1, 0, len(keys) - 2)
    h = keys[k + 1] - keys[k]
    x = (at - keys[k]) / h
    w = 1 - x
    return (
        (1 + 2 * x) * w * w * values[k]
        + x * w * w * h * after[k]
        + x * x * (3 - 2 * x) * values[k + 1]
        - x * x * w * h * before[k + 1]
    )


class Curve:
    """A smooth curve through a few keys, with even changes of speed.

    `slopes` pins the speed at a key, as one number or as a pair for the two
    sides of a corner. Free ends come to rest. With `loop` the curve closes
    after that many frames, and the first key must not be repeated.
    """

    def __init__(self, keys, slopes=None, loop=None):
        t = np.array(sorted(keys), float)
        v = np.array([keys[k] for k in sorted(keys)], float)
        slopes = {float(k): s for k, s in (slopes or {}).items()}
        self.loop = loop
        if loop:
            # Three turns of the loop, so the middle one never feels the ends.
            slopes = {k + n * loop: s for k, s in slopes.items() for n in (-1, 0, 1)}
            t = np.concatenate([t - loop, t, t + loop, t[:1] + 2 * loop])
            v = np.concatenate([v, v, v, v[:1]])
        n = len(t)
        self.t, self.v = t, v
        self.before, self.after = np.zeros(n), np.zeros(n)
        if n == 1:
            return
        h = np.diff(t)
        rise = np.diff(v) / h
        a, b = np.eye(2 * n), np.zeros(2 * n)  # Speed before each key, then after.
        for k in range(n):
            pair = slopes.get(float(t[k]), 0.0 if k in (0, n - 1) else None)
            if pair is not None:
                b[k], b[n + k] = pair if isinstance(pair, tuple) else (pair, pair)
                continue
            p, q = h[k - 1], h[k]
            a[n + k] = 0
            a[n + k, [n + k - 1, k, n + k, k + 1]] = 1 / p, 2 / p, 2 / q, 1 / q
            b[n + k] = 3 * (rise[k - 1] / p + rise[k] / q)
            a[k, n + k] = -1
        solved = np.linalg.solve(a, b)
        self.before, self.after = solved[:n], solved[n:]

    def __call__(self, at):
        at = np.asarray(at, float)
        if len(self.t) == 1:
            return np.full(at.shape, self.v[0])
        if self.loop:
            at = at % self.loop
        at = np.clip(at, self.t[0], self.t[-1])
        return hermite(self.t, self.v, self.before, self.after, at)


class Signals:
    """Shapes on the time grid of one clip. `loop` ones wrap around its end."""

    def __init__(self, frames, loop):
        self.frames, self.loop = frames, loop
        self.t = np.arange(frames * FINE + 1) / FINE

    def _wrapped(self, signal, response):
        f = np.fft.rfftfreq(len(signal) - 1, 1 / FINE) * tau
        out = np.fft.irfft(np.fft.rfft(signal[:-1]) * response(f), len(signal) - 1)
        return np.append(out, out[0])

    def bump(self, start, peak, end, size=1.0, hold=0):
        """Rise to a value, hold it and return."""
        t = self.t - start
        if self.loop:
            t = t % self.frames
        up = ease(t / (peak - start))
        down = ease((t - (peak - start) - hold) / (end - peak - hold))
        return size * up * (1 - down)

    def route(self, *moves, first=None):
        """Hold a value, then ease to the next. Each move is (start, end, value).

        In a loop the last value is held into the first. Otherwise begin at `first`.
        """
        now = moves[-1][2] if self.loop else first
        out = np.full(len(self.t), float(now))
        for start, end, value in moves:
            for wrap in (0, self.frames) if self.loop else (0,):
                turn = ease((self.t + wrap - start) / (end - start)) - (wrap > 0)
                out += (value - now) * turn
            now = value
        return out

    def wave(self, cycles, phase=0.0):
        """A sine. Use a whole number of cycles in a loop. `phase` is a share of one."""
        return np.sin(tau * (cycles * self.t / self.frames - phase))

    def later(self, signal, frames):
        """The same signal, some frames later."""
        if self.loop:
            return self._wrapped(signal, lambda w: np.exp(-1j * w * frames))
        return np.interp(self.t - frames, self.t, signal)

    def follow(self, signal, frames, damping=1.0):
        """What a weight on a spring does when its anchor moves like `signal`.

        It reaches a new value after about `frames`. Damping under one overshoots.
        """
        own = pi / (frames * max(0.2, 1 - damping**2) ** 0.5)
        if self.loop:
            return self._wrapped(
                signal, lambda w: own**2 / (own**2 - w * w + 2j * damping * own * w)
            )
        sub = 4
        x, v, out = float(signal[0]), 0.0, []
        dt = 1 / FINE / sub
        for goal in signal:
            out.append(x)
            for _ in range(sub):
                v += dt * (own**2 * (goal - x) - 2 * damping * own * v)
                x += dt * v
        return np.array(out)

    def rate(self, signal):
        """Change per frame."""
        if self.loop:
            return self._wrapped(signal, lambda w: 1j * w * (w < pi))
        return np.gradient(signal, 1 / FINE)


# Travel


class Path:
    """Where her root is on the ground, on the grid of a clip.

    `go` is the distance forward in units, `side` the distance to her left and
    `yaw` the turn to her left in degrees.
    """

    def __init__(self, frames, go=0.0, side=0.0, yaw=0.0):
        n = frames * FINE + 1
        self.go, self.side, self.yaw = (
            np.broadcast_to(np.asarray(v, float), n).copy() for v in (go, side, yaw)
        )

    def at(self, i):
        """x, y in units and the turn in radians at a grid index."""
        return self.side[i], -self.go[i], np.radians(self.yaw[i])

    def to_root(self, point, i=slice(None)):
        """Ground points as seen from her root."""
        x, y, a = self.at(i)
        dx, dy = point[0] - x, point[1] - y
        return np.cos(a) * dx + np.sin(a) * dy, -np.sin(a) * dx + np.cos(a) * dy

    def to_ground(self, point, i=slice(None)):
        x, y, a = self.at(i)
        return (
            x + np.cos(a) * point[0] - np.sin(a) * point[1],
            y + np.sin(a) * point[0] + np.cos(a) * point[1],
        )


def cover(frames, speeds, slopes=None):
    """Distance in units over the grid, from speeds in meters a second at some times."""
    t = np.arange(frames * FINE + 1) / FINE
    v = Curve(speeds, slopes)(t) * UNIT / FPS
    return np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2) / FINE])


# Actions


def curves(action):
    return action.layers[0].strips[0].channelbags[0].fcurves


def address(bone, kind):
    """Data path, scale from rig units to stored values, and how closely keys fit."""
    if kind == "move":
        return bone.path_from_id("location"), 1 / UNIT, 0.02
    if kind == "turn":
        return bone.path_from_id("rotation_euler"), radians(1), 0.02
    return f'{bone.path_from_id()}["{kind}"]', 1.0, 0.002


def name_channel(channel):
    """'x' is a move, 'turn x' a turn and anything else a slider."""
    if channel in AXES:
        return "move", AXES[channel]
    if channel.startswith("turn "):
        return "turn", AXES[channel[-1]]
    return channel, 0


def free_channels(rig):
    """Every channel that may be keyed, with its neutral value."""
    out = {}
    for bone in lr.controls(rig):
        if bone.name == "Root":
            continue
        for kind, locks in (("move", bone.lock_location), ("turn", bone.lock_rotation)):
            out |= {(bone.name, kind, a): 0.0 for a in range(3) if not locks[a]}
        for key in tuple(bone.keys()):
            if not key.startswith("_"):
                default = bone.id_properties_ui(key).as_dict()["default"]
                out[bone.name, key, 0] = float(default)
    return out


def join(rig, action, frame, side):
    """Value and speed of every channel at a frame of an action, in rig units.

    `side` is 1 for the speed just after the frame and -1 for just before.
    """
    out, bag = {}, curves(action)
    for (name, kind, axis), rest in free_channels(rig).items():
        path, size, _ = address(rig.pose.bones[name], kind)
        curve = bag.find(path, index=axis)
        if curve is None:
            out[name, kind, axis] = rest, 0.0
            continue
        e = 1 / 64
        a, b, c = (curve.evaluate(frame + side * k * e) for k in (0, 1, 2))
        out[name, kind, axis] = a / size, side * (4 * b - 3 * a - c) / (2 * e) / size
    return out


def fit(signal, tolerance, corners, loop):
    """Whole frames whose Bezier curve stays within the tolerance.

    Returns rows of time, value and the slope on both sides.
    """
    frames = (len(signal) - 1) // FINE
    stops = sorted({0, *corners, frames})
    grid = np.arange(len(signal)) / FINE
    before, after = np.zeros(len(signal)), np.zeros(len(signal))
    for a, b in itertools.pairwise(stops):
        s = slice(a * FINE, b * FINE + 1)
        slope = np.gradient(signal[s], 1 / FINE, edge_order=2)
        after[a * FINE : b * FINE] = slope[:-1]
        before[a * FINE + 1 : b * FINE + 1] = slope[1:]
    if loop:
        both = (signal[1] - signal[-2]) * FINE / 2
        before[-1] = after[0] = both
    before[0], after[-1] = after[0], before[-1]
    keys = set(stops)
    if len(stops) == 2 and frames > 3:
        keys |= {frames // 3, 2 * frames // 3}
    while True:
        k = np.array(sorted(keys))
        i = k * FINE
        gap = np.abs(
            hermite(k.astype(float), signal[i], before[i], after[i], grid) - signal
        )
        spans = [
            (gap[a * FINE : b * FINE + 1].max(), a, b)
            for a, b in itertools.pairwise(k.tolist())
            if b - a > 1
        ]
        error, a, b = max(spans, default=(0, 0, 0))
        if error < tolerance:
            return list(zip(k.tolist(), signal[i], before[i], after[i], strict=True))
        at = a + gap[a * FINE : b * FINE + 1].argmax() / FINE
        keys.add(min(max(round(at), a + 1), b - 1))


def write(bag, bone, kind, axis, signal, corners=(), loop=False):
    path, size, tolerance = address(bone, kind)
    curve = bag.fcurves.new(path, index=axis, group_name=bone.name)
    curve.auto_smoothing = "NONE"
    if np.ptp(signal) < 1e-6:
        curve.keyframe_points.insert(1, signal[0] * size)
        return
    rows = fit(signal, tolerance, corners, loop)
    times = [r[0] for r in rows]
    points = curve.keyframe_points
    points.add(len(rows))
    for i, (point, (t, v, s, r)) in enumerate(zip(points, rows, strict=True)):
        back = (t - times[i - 1] if i else times[-1] - times[-2]) / 3
        on = (times[i + 1] - t if i + 1 < len(times) else times[1] - times[0]) / 3
        point.co = 1 + t, v * size
        point.interpolation = "BEZIER"
        point.handle_left_type = point.handle_right_type = "FREE"
        point.handle_left = 1 + t - back, (v - s * back) * size
        point.handle_right = 1 + t + on, (v + r * on) * size
    if loop:
        curve.modifiers.new("CYCLES")
    curve.update()


# Paws


class Plant:
    """A paw on the ground from `start` to `end`, both whole frames.

    `x` and `y` place the paw control on the ground, in units. The neutral stand
    of a paw is `HOME[label]` when her root is at the origin. Leave the place out
    to keep the one the clip starts or ends with. `yaw` is its heading on the
    ground in degrees. `roll` holds keys of time and degrees, up to 42, that rock
    the paw forward over the ball, or back onto the heel down to -5.
    `land` is the speed (forward, up) in units a frame just before it touches
    down, as seen from her, and `lift` the same just after it leaves. Without
    them the paw moves with the ground and sets down softly.
    """

    def __init__(self, start, end, x=None, y=None, yaw=None, roll=None, land=None, lift=None):  # fmt: skip
        self.start, self.end, self.x, self.y, self.yaw = start, end, x, y, yaw
        self.roll = roll or {start: 0.0}
        self.land, self.lift = land, lift


class Paw:
    """Moves one paw through its plants and the flights between them.

    `flight` has rows {time: (x, y, z, pitch, roll)}. x, y and z place the ball
    of the paw as seen from her root: x to her left from its neutral place, y as
    a rig position with -Y forward and z as height above standing. Pitch tips the
    toes down and roll is the part of the pitch the toes give back by staying
    flat, as in `luna_run`. Rows may end with a yaw in degrees.
    """

    def __init__(self, label, plants, flight=None):
        self.label, self.plants, self.flight = label, plants, flight or {}

    def solve(self, rig, clip):
        """Channel arrays for the paw, its roll and the times of its corners."""
        leg, side = self.label.split(".")
        bones = rig.data.bones
        palm = np.array(bones[f"{leg} paw.{side}"].head_local) * UNIT
        ball = np.array(bones[f"MCH-{leg} ball.{side}"].head_local) * UNIT
        arm, grip = ball - palm, np.array(luna_run.GRIP[leg])
        grip = grip * [1, UNIT / 1000, UNIT / 1000]
        t, path, frames = clip.t, clip.path, clip.frames
        paw, rock = f"{leg} paw.{side}", f"{leg} roll.{side}"

        def nudge(roll):
            return (np.interp(roll, grip[:, 0], grip[:, k]) for k in (1, 2))

        def edge(which):
            """Control values and speeds where the clip joins another action."""
            rows = [which[paw, "move", k] for k in range(3)]
            rows += [which[paw, "turn", 0], which[paw, "turn", 2], which[rock, "turn", 0]]  # fmt: skip
            return np.array(rows)

        def reach(turn, yaw):
            """From the control to the ball of the paw."""
            c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
            y, z = arm[1] * c - arm[2] * s, arm[1] * s + arm[2] * c
            cw, sw = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
            return np.array([cw * arm[0] - sw * y, sw * arm[0] + cw * y, z])

        # Control place, heading and roll over the whole clip.
        spot = np.full((3, len(t)), np.nan)
        turn, yaw, roll = (np.full(len(t), np.nan) for _ in range(3))
        for plant in self.plants:
            s = slice(plant.start * FINE, plant.end * FINE + 1)
            keys = {float(k): v for k, v in plant.roll.items()}
            slopes = {}
            x, y, heading = plant.x, plant.y, plant.yaw
            if x is None or heading is None:
                first = plant.start == 0 and clip.first
                if not first and not (plant.end == frames and clip.last):
                    raise ValueError(
                        f"{clip.name} {self.label}: give this plant a place"
                    )
                i = 0 if first else -1
                px, py, _, _, facing, r = edge(clip.first if first else clip.last)[:, 0]
                along, _ = nudge(r)
                a = radians(facing)
                px, py = px + np.sin(a) * along, py - np.cos(a) * along
                if x is None:
                    x, y = path.to_ground((palm[0] + px, palm[1] + py), i)
                    end = float(plant.start if first else plant.end)
                    keys[end], slopes[end] = (
                        r,
                        edge(clip.first if first else clip.last)[5, 1],
                    )
                if heading is None:
                    heading = facing + path.yaw[i]
            plant.place = x, y, heading
            # It touches down with a still paw and is still rolling when it leaves.
            times = sorted(keys)
            slopes.setdefault(times[0], 0.0)
            if len(times) > 1 and times[-1] == plant.end < frames:
                rise = keys[times[-1]] - keys[times[-2]]
                slopes.setdefault(times[-1], rise / (times[-1] - times[-2]))
            r = Curve(keys, slopes)(t[s])
            along, up = nudge(r)
            px, py = path.to_root((x, y), s)
            facing = heading - path.yaw[s]
            a = np.radians(facing)
            spot[:, s] = px - np.sin(a) * along, py + np.cos(a) * along, up
            turn[s], yaw[s], roll[s] = 0.0, facing, r

        # Flights, between plants or from and to the ends of the clip.
        for last, following in itertools.pairwise([None, *self.plants, None]):
            a = last.end if last else 0
            b = following.start if following else frames
            if b <= a:
                continue
            s = slice(a * FINE, b * FINE + 1)
            rows = {}
            speeds = {}
            for place, plant, joined, sign in ((a, last, clip.first, 1), (b, following, clip.last, -1)):  # fmt: skip
                i = place * FINE
                if plant:
                    along, up = nudge(roll[i])
                    w = radians(yaw[i])
                    flat = spot[:, i] - [-np.sin(w) * along, np.cos(w) * along, up]
                    at = flat + reach(0.0, yaw[i])
                    # The ground slips back under her while the paw comes and goes.
                    x, y, _ = plant.place
                    j = i + sign
                    j = min(max(j, 0), len(t) - 1)
                    now, then = path.to_root((x, y), i), path.to_root((x, y), j)
                    drift = (np.array(then) - now) * FINE * (j - i)
                    fast = plant.lift if sign > 0 else plant.land
                    speed = [drift[0], drift[1], 0.0]
                    if fast is not None:
                        speed = [drift[0], -fast[0], fast[1]]
                    pitch = max(roll[i], 0.0)
                    turning = (roll[i] - roll[i - sign]) * FINE * sign
                    rows[place] = (*at, pitch, roll[i], yaw[i])
                    speeds[place] = (*speed, turning if pitch else 0.0, turning, 0.0)
                else:
                    if not joined:
                        raise ValueError(
                            f"{clip.name} {self.label}: starts or ends in the air"
                        )
                    v, d = edge(joined).T

                    def ball_at(q):
                        x, y, z, tx, tz, r = q
                        at = np.array([palm[0] + x, palm[1] + y, z]) + reach(tx, tz)
                        return np.array([*at, tx + max(r, 0), r, tz])

                    e = 1e-3
                    rows[place] = ball_at(v)
                    # The pitch has a kink where the roll passes zero, so look inward only.
                    speeds[place] = sign * (ball_at(v + sign * e * d) - ball_at(v)) / e
            for k, row in self.flight.items():
                if a < k < b:
                    x, y, z, pitch, r, *facing = row
                    if not facing:
                        u = (k - a) / (b - a)
                        facing = [rows[a][5] * (1 - u) + rows[b][5] * u]
                    rows[k] = (ball[0] + x, y, ball[2] + z, pitch, r, *facing)
            channels = [
                Curve({k: r[c] for k, r in rows.items()},
                      {a: float(speeds[a][c]), b: float(speeds[b][c])})(t[s])
                for c in range(6)
            ]  # fmt: skip
            x, y, z, pitch, r, facing = channels
            tip = pitch - np.maximum(r, 0)
            control = np.array([x, y, z]) - reach(tip, facing)
            # The pads give a little on the ground. Let go of that over three frames.
            near = np.zeros(b * FINE - a * FINE + 1)
            window = min(3.0, (b - a) / 2)
            if last:
                near = np.maximum(near, 1 - (t[s] - a) / window)
            if following:
                near = np.maximum(near, 1 - (b - t[s]) / window)
            along, up = nudge(r)
            w = np.radians(facing)
            control += near**2 * np.array([-np.sin(w) * along, np.cos(w) * along, up])
            spot[:, s], turn[s], yaw[s], roll[s] = control, tip, facing, r
        out = {(paw, "move", k): spot[k] - (palm[k] if k < 2 else 0) for k in range(3)}
        out[paw, "turn", 0], out[paw, "turn", 2] = turn, yaw
        out[rock, "turn", 0] = roll
        corners = {e for p in self.plants for e in (p.start, p.end)} - {0, frames}
        return out, corners


# Clips


class Clip:
    """One action. Give it tracks and paws, then `build` it on a rig.

    `start` and `end` are (module, frame) of the actions it joins, for example
    (luna_run, 1). Leave both out for a loop. Any channel without a track holds
    its neutral value in a loop, and eases from the start to the end otherwise.
    """

    def __init__(self, name, frames, start=None, end=None, path=None):
        self.name, self.frames = name, frames
        self.start, self.end = start, end
        self.loop = start is None and end is None
        self.path = path or Path(frames)
        self.signals = Signals(frames, self.loop)
        self.t = self.signals.t
        self.tracks, self.extra, self.paws = {}, {}, []
        self.first = self.last = None

    def track(self, control, channel, keys, slopes=None):
        """Set a channel from {time: value} or from an array on the time grid.

        In a one-shot the values at both ends come from the joined actions.
        """
        self.tracks[(control, *name_channel(channel))] = keys, slopes
        return self

    def add(self, control, channel, signal):
        """Lay an array on top of a channel. It must be still and zero at open ends."""
        key = (control, *name_channel(channel))
        self.extra[key] = self.extra.get(key, 0) + np.asarray(signal, float)
        return self

    def paw(self, label, plants, flight=None):
        self.paws.append(Paw(label, plants, flight))
        return self

    def _meet(self, signal, key, window=14):
        """Bend both ends of an array to the joined actions."""
        window = min(window, self.frames / 2)
        out = signal.copy()
        for joined, i, sign in ((self.first, 0, 1), (self.last, -1, -1)):
            value, speed = joined[key]
            j = i + sign
            here = sign * (signal[j] - signal[i]) * FINE
            gap, rush = value - signal[i], sign * (speed - here)
            far = self.t if sign > 0 else self.frames - self.t
            x = np.clip(far / window, 0, 1)
            w = 1 - x
            out += gap * (1 + 2 * x) * w * w + rush * window * x * w * w
        return out

    def _signal(self, key, rest):
        keys, slopes = self.tracks.get(key, (None, None))
        t = self.t
        if self.loop:
            if keys is None:
                out = np.full(len(t), float(rest))
            elif isinstance(keys, dict):
                out = Curve(keys, slopes, self.frames)(t)
                out[-1] = out[0]
            else:
                out = np.asarray(keys, float) * np.ones(len(t))
        elif keys is None or isinstance(keys, dict):
            (a, sa), (b, sb) = self.first[key], self.last[key]
            keys = {float(k): v for k, v in (keys or {}).items()}
            if min(keys, default=1) <= 0 or max(keys, default=0) >= self.frames:
                raise ValueError(f"{key}: the ends come from the joined actions")
            pins = {0.0: sa, float(self.frames): sb} | (slopes or {})
            out = Curve({0.0: a, **keys, float(self.frames): b}, pins)(t)
        else:
            out = self._meet(np.asarray(keys, float) * np.ones(len(t)), key)
        return out + self.extra.get(key, 0)

    def build(self, rig):
        """Key the clip on a rig and return its action."""
        joined = []
        for place, side in ((self.start, 1), (self.end, -1)):
            if place is None:
                joined.append(None)
                continue
            module, frame = place
            action = bpy.data.actions.get(module.NAME) or module.build(rig)
            joined.append(join(rig, action, frame, side))
        self.first, self.last = joined
        old = bpy.data.actions.get(self.name)
        if old:
            bpy.data.actions.remove(old)
        lr.reset(rig)
        free = free_channels(rig)
        unknown = {k for k in (*self.tracks, *self.extra) if k not in free}
        if unknown:
            raise ValueError(f"No such free channel: {sorted(unknown)}")
        action = bpy.data.actions.new(self.name)
        action.use_fake_user = action.use_frame_range = True
        action.use_cyclic = self.loop
        action.frame_start, action.frame_end = 1, self.frames + 1
        slot = action.slots.new(rig.id_type, rig.name)
        bag = action_ensure_channelbag_for_slot(action, slot)
        feet, corners = {}, {}
        for paw in self.paws:
            channels, bends = paw.solve(rig, self)
            for key, signal in channels.items():
                if key in self.tracks:
                    raise ValueError(f"{key} belongs to the paw. Use add for extras")
                feet[key] = signal + self.extra.get(key, 0)
                corners[key] = bends
        for key, rest in free.items():
            signal = feet[key] if key in feet else self._signal(key, rest)
            write(bag, rig.pose.bones[key[0]], *key[1:], signal,
                  corners.get(key, ()), self.loop)  # fmt: skip
        rig.animation_data_create().action = action
        rig.animation_data.action_slot = slot
        lr.refresh(rig)
        return action


HOME = {"Front.L": (58.2, -100.5), "Front.R": (-58.2, -100.5),
        "Hind.L": (62.5, 133.5), "Hind.R": (-62.5, 133.5)}  # fmt: skip


def main(module):
    """Build one move beside the drafts: RIG OUTPUT [PICTURES] [VIEWS] [TIMES]."""
    given = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    folder = WORK / "moves"
    source = File(given[0]).resolve() if given else WORK / "rig/Luna-Rig.blend"
    dest = (
        File(given[1]).resolve() if len(given) > 1 else folder / f"{module.NAME}.blend"
    )
    if source == dest or "Characters" in dest.parts:
        raise SystemExit("Save the move beside the drafts, not over the rig")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    rig, scene = bpy.data.objects[lr.RIG], bpy.context.scene
    module.build(rig)
    clip = module.clip()
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene.frame_start, scene.frame_end = 1, clip.frames + (not clip.loop)
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    print(f"{module.NAME}: {clip.frames} frames, saved {dest}", flush=True)
    if len(given) > 2:
        import luna_moves_pictures

        luna_moves_pictures.draw(rig, module, File(given[2]).resolve(), *given[3:5])
