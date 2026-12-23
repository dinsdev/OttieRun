"""Luna's idle: a six second loop of a cat who knows she is faster than you.

    blender --factory-startup -b --python-exit-code 1 -P luna_idle.py -- RIG [OUTPUT] [SHOTS]

RIG is a file from `build_luna_rig.py` and is only read. OUTPUT gets the action
and the checks run on it. SHOTS draws the bare rig, for example
`Portrait:1:360:12` for every twelfth frame, or `Portrait` for all of them.

`build(rig)` keys the controls and returns the action, so the same motion can go
on any rebuilt rig. `tracks()` is the performance. It describes each channel as
a signal around the loop. `fit` turns a signal into few Bezier keys whose slopes
also match across the cut, so every curve stays editable by hand.

Units are those of the rig: 500 per meter, and degrees. Time is in frames from
the first frame of the loop, so time 0 is frame 1 and time 360 is frame 361.
"""

import json
import sys
from math import pi, radians, tau
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot

sys.path.insert(0, str(Path(__file__).resolve().parent))

import itertools

import luna_rig as lr
from luna import UNIT, WORK

FPS = 60
FRAMES = 360
NAME = "Idle"
FOLDER = WORK / "idle"
FINE = 4  # Samples per frame while the signals are shaped.
T = np.arange(FRAMES * FINE) / FINE
DRUM = (168, 208)  # When her free front paw drums its toes.


# Signals around the loop


def ease(x):
    """0 to 1 with no jolt at either end."""
    x = np.clip(x, 0, 1)
    return x**3 * (10 - 15 * x + 6 * x * x)


def route(*moves):
    """Hold a value, then ease to the next. Each move is (start, end, value).

    Times may run past the end of the loop. The last value is held into the first.
    """
    out = np.full(len(T), float(moves[-1][2]))
    now = moves[-1][2]
    for start, end, value in moves:
        for wrap in (0, FRAMES):
            out += (value - now) * (
                ease((T + wrap - start) / (end - start)) - (wrap > 0)
            )
        now = value
    return out


def bump(start, peak, end, size=1.0, hold=0):
    """Rise to a value, hold it and return."""
    t = (T - start) % FRAMES
    up = ease(t / (peak - start))
    return size * up * (1 - ease((t - (peak - start) - hold) / (end - peak - hold)))


def wave(cycles, phase=0.0):
    """A sine with a whole number of cycles. `phase` is a share of one cycle."""
    return np.sin(tau * (cycles * T / FRAMES - phase))


def spectrum(signal, response):
    f = np.fft.rfftfreq(len(T), 1 / FINE) * tau
    return np.fft.irfft(np.fft.rfft(signal) * response(f), len(T))


def later(signal, frames):
    return spectrum(signal, lambda w: np.exp(-1j * w * frames))


def follow(signal, frames, damping=1.0):
    """What a weight on a spring does when its anchor moves like `signal`.

    It reaches a new value after about `frames`. Damping under one overshoots.
    """
    own = pi / (frames * max(0.2, 1 - damping**2) ** 0.5)
    return spectrum(
        signal, lambda w: own**2 / (own**2 - w * w + 2j * damping * own * w)
    )


def rate(signal):
    """Change per frame."""
    return spectrum(signal, lambda w: 1j * w * (w < pi))


# The performance


def flick(at, back, twist):
    """One sharp ear flick: snap back, whip forward, settle. Ear, twist and tip."""
    times = np.array([0, 1.5, 4, 6, 9, 12, 15.5, 20, 26])
    beat = np.array([0, 0.12, 1, 0.94, -0.32, -0.12, 0.10, -0.03, 0])
    t = (T - at) % FRAMES

    def shape(delay, scale=1.0):
        x = np.interp(t - delay, times * scale, beat)
        width = np.hanning(2 * FINE + 1)
        return np.convolve(np.pad(x, FINE, mode="wrap"), width / width.sum(), "valid")

    ear = shape(0)
    # The tip is dragged: it bends the other way first, then whips through late.
    tip = 0.75 * shape(2.5, 1.1) - 0.45 * ear
    return back * ear, twist * ear, tip


def tracks():
    """Every moving channel as {(control, channel, axis): values around the loop}."""
    out = {}

    def add(name, kind, axis, signal):
        key = (name, kind, axis)
        out[key] = out.get(key, 0) + signal

    def move(name, x=0, y=0, z=0):
        for axis, signal in enumerate((x, y, z)):
            if np.ndim(signal) or signal:
                add(name, "move", axis, signal * np.ones(len(T)))

    def turn(name, x=0, y=0, z=0):
        for axis, signal in enumerate((x, y, z)):
            if np.ndim(signal) or signal:
                add(name, "turn", axis, signal * np.ones(len(T)))

    def slide(name, prop, signal):
        add(name, prop, 0, signal * np.ones(len(T)))

    # Three breaths of different depth and length. In is quicker than out.
    air = (
        bump(-22, 24, 90, 0.84, 5)
        + bump(92, 145, 216, 1.0, 7)
        + bump(218, 266, 338, 0.9, 4)
    )
    slide("Chest", "Breath", 1.85 * air - 0.9)
    move("Chest", y=-1.6 * later(air, 4), z=3.4 * later(air, 2))
    turn("Chest", x=-1.3 * later(air, 3))
    move("Back", z=-11.0 * later(air, 9))  # The belly fills after the ribs.
    move("Hips", z=-1.8 * later(air, 12))  # The rump gives a little, last of all.
    turn("Hips", x=0.5 * later(air, 14))
    for side, lag, lift in (("L", 4, 3.4), ("R", 6, 3.0)):
        move(f"Scapula.{side}", z=lift * later(air, lag))
    turn("Neck", x=-1.1 * later(air, 7))

    # Weight: -1 rests on her right paws, 1 on her left. A small sink the wrong
    # way comes first. The hips lead, the ribs and shoulders arrive later.
    weight = route(
        (116, 134, -1.14), (134, 190, 1.0), (246, 262, 1.12), (262, 322, -1.0)
    )
    weight = weight + 0.07 * wave(3, 0.2) + 0.09 * wave(2, 0.55)
    hips = follow(weight, 16, 0.75)
    ribs = later(follow(weight, 20, 0.7), 5)
    move("Body", x=8.0 * hips + 0.6, y=1.4 * wave(1, 0.35) + 2 + 0.5 * wave(2, 0.1))
    # While she rests on one side the rump still settles, a little and unevenly.
    settle = 3.0 * wave(2, 0.12) + 1.0 * wave(3, 0.6)
    move("Hips", x=6.0 * hips + settle, y=1.2 * wave(2, 0.4))
    move("Chest", x=2.6 * ribs)
    # She rises a little as the weight crosses over and settles into each side.
    over = follow(1 - np.clip(weight, -1, 1) ** 2, 14, 0.6)
    move("Body", z=-8.5 + 2.6 * over)
    turn(
        "Hips",
        x=0.5 * wave(1, 0.6),
        y=-5.4 * hips - 0.35 * settle,
        z=2.0 * later(hips, 3),
    )
    turn("Chest", x=-2.5, y=2.2 * ribs, z=-1.6 * ribs)  # Chest up, and proud of it.
    turn("Body", y=-0.8 * ribs)
    for side, sign in (("L", 1), ("R", -1)):
        # The shoulder that carries her stands up.
        move(f"Scapula.{side}", z=2.6 * sign * ribs)
        # The knee with nothing to carry goes soft and drops outward.
        move(f"Knee.{side}", x=9 * sign * (1 - sign * later(hips, 4)) / 2)

    # Gaze in the world, degrees. Yaw is to her left, pitch is down. The eyes
    # jump, then stay on the target while the head catches up.
    yaw = route((17, 21, 5), (44, 48, 1), (84, 89, 21), (106, 110, 26), (141, 145, 23), (196, 204, -15),
                (222, 226, -19), (244, 248, -16), (276, 281, -2), (318, 322, 1), (352, 356, -1))  # fmt: skip
    pitch = route((17, 21, 2.5), (44, 48, 0.5), (84, 89, -2), (106, 110, 1), (196, 204, 4), (222, 226, 3), (276, 281, 1),
                  (318, 322, 0), (352, 356, 1.5))  # fmt: skip
    aim = route(
        (17, 44, 2.5),
        (84, 99, 11),
        (128, 160, 9),
        (196, 213, -14),
        (240, 262, -13),
        (276, 294, 0),
    )
    head = follow(aim, 17, 0.62)
    speed = rate(head)
    neck = later(head, 4)
    turn("Neck", z=0.28 * neck)
    turn("Chest", z=0.07 * follow(neck, 26))
    # The chin dips through each turn, then comes up proud.
    nod = (
        -3.5
        + 2.2 * follow(np.abs(speed), 10)
        + 0.5 * follow(pitch, 20, 0.7)
        - 0.5 * later(air, 9)
    )
    nod += bump(98, 124, 196, -2.2, 30)
    tilt = (
        -0.17 * follow(head, 22, 0.7)
        + bump(212, 236, 290, 3.0, 16)
        + 0.5 * wave(2, 0.3)
    )
    tilt = tilt + bump(312, 346, 442, 2.4, 40)
    drift = 0.5 * wave(3, 0.15) + 0.35 * wave(5, 0.4)
    turn("Head", x=nod, y=tilt, z=0.78 * head + drift)
    move("Head", x=-1.2 * later(ribs, 4))
    world = head + drift
    limit = 11.0
    eye_yaw = limit * np.tanh((yaw - world) / limit)
    eye_pitch = 8 * np.tanh((pitch - nod) / 8)
    move(
        "Look",
        x=300 * np.tan(np.radians(eye_yaw)),
        z=-300 * np.tan(np.radians(eye_pitch)),
    )
    for side, sign in (("L", 1), ("R", -1)):
        move(f"Look aim.{side}", x=sign * lr.SPLAY)

    # Lids. One quick blink, one on the turn, and a slow smug one.
    lids = (
        0.13
        + 0.02 * wave(2, 0.7)
        - bump(86, 91, 112, 0.09, 4)
        + bump(118, 140, 206, 0.09, 40)
    )
    lids = lids + bump(38, 42, 52, 0.87, 1) + bump(93, 97, 108, 0.96, 1)
    lids = lids + bump(262, 273, 295, 0.84, 5)
    slide("Face", "Blink", np.clip(lids, 0, 1))
    slide("Face", "Blink.R", 0.03 + bump(120, 142, 200, 0.06, 36))
    slide(
        "Face",
        "Squint",
        0.18 + bump(112, 132, 214, 0.32, 50) + bump(256, 274, 306, 0.3, 8),
    )

    # The smirk grows on her left as she looks, and hangs on.
    sly = bump(103, 128, 234, 1.0, 58)
    slide("Face", "Smile", 0.22 + 0.2 * sly + bump(258, 280, 340, 0.22, 14))
    move("Mouth.L", x=2.4 * sly, y=1.4 * sly, z=7.8 * sly)
    move(
        "Mouth.R", z=-2.5 * later(sly, 3)
    )  # The far corner stays flat, so it is a smirk and not a smile.
    lift = follow(bump(100, 112, 188, 1.0, 34), 9, 0.65)
    shut = bump(38, 43, 56) + bump(93, 98, 112) + bump(261, 274, 300, 1, 5)
    move(
        "Brow.L", y=2.6 * lift, z=5.5 * lift - 1.2 * later(shut, 1)
    )  # Back along the forehead.
    move("Brow outer.L", y=1.4 * later(lift, 3), z=2.4 * later(lift, 3))
    move(
        "Brow inner.L", z=1.6 + 0.8 * later(lift, 2)
    )  # Raised inside, she teases. Level, she scowls.
    turn("Brow.L", y=-3 * lift)
    move(
        "Brow.R",
        z=-1.4 * later(lift, 2) - 1.0 * later(shut, 2) + bump(206, 220, 262, 2.6, 16),
    )
    move("Brow inner.R", z=1.6 - 0.9 * lift)

    # Ears. Each turns toward what she watches, and drags behind the head.
    heed = follow(yaw, 12, 0.7) / 25
    drag = 2.2 * (later(speed, 3))
    left, right = flick(66, -30, 7), flick(233, -42, -9)
    for side, sign, (back, twist, tip) in (("L", 1, left), ("R", -1, right)):
        turn(f"Ear.{side}", x=1.5 + 4 * sign * heed - 2 * later(shut, 3) + back - 0.6 * later(air, 10),
             y=5 * later(heed, 2 if side == "L" else 5) + twist, z=0.8 * drag)  # fmt: skip
        turn(
            f"Ear tip.{side}",
            x=-18 * tip - 1.2 * sign * later(drag, 2) - 1.5,
            z=0.5 * later(drag, 3),
        )

    # Tail. One curl starts at the root and runs out to the tip.
    sway = 0.62 * wave(1, 0.08) + 0.5 * wave(2, 0.31) + 0.16 * wave(3, 0.75)
    curl = 0.55 * wave(1, 0.42) + 0.6 * wave(2, 0.05) + 0.14 * wave(3, 0.2)
    turn("Tail", x=3.0 * curl - 2, z=6.5 * sway + 2.5 * later(hips, 6))
    for i in range(1, lr.TAIL_JOINTS + 1):
        out_here = (i / lr.TAIL_JOINTS) ** 0.8
        late = 8.5 * i
        turn(f"Tail {i}", x=(2.0 + 7.0 * out_here) * later(curl, late),
             z=(2.6 + 9.4 * out_here) * later(sway, late))  # fmt: skip
        if 5 <= i <= 8:
            turn(
                f"Tail {i}", x=6
            )  # Keeps the hook open, so fur cannot close it to a blob.
        if i >= 6:
            # A lazy twitch at the very end while she watches.
            turn(
                f"Tail {i}",
                z=(i - 5) * 2.6 * later(bump(150, 160, 186, 1.0, 2), 3 * (i - 6)),
            )

    # The free front paw drums its toes twice while she watches. The second tap
    # lands as the eyes leave.
    drum = bump(DRUM[0], 178, 186, 1.0) + bump(187, 197, DRUM[1], 0.75)
    turn(
        "Front toes.R", x=-10 * drum, y=-2.6 * drum
    )  # The roll keeps the outer toe out of the floor.
    return out


# Where the paws stand for the whole loop. Staggered, so all four legs show from
# the side and she looks ready to go.
STANCE = {
    "Front paw.L": {"move": (1, -24, 0), "turn": (0, 0, 3)},
    "Front paw.R": {"move": (-2, 14, 0), "turn": (0, 0, -4)},
    "Hind paw.L": {"move": (3, 28, 0), "turn": (0, 0, 4)},
    "Hind paw.R": {"move": (-3, -16, 0), "turn": (0, 0, -5)},
    "Head": {"Steady": 0.85},
}


# Keys


def hermite(keys, values, slopes, at):
    k = np.clip(np.searchsorted(keys, at, "right") - 1, 0, len(keys) - 2)
    h = keys[k + 1] - keys[k]
    x = (at - keys[k]) / h
    return (
        (1 + 2 * x) * (1 - x) ** 2 * values[k]
        + x * (1 - x) ** 2 * h * slopes[k]
        + x * x * (3 - 2 * x) * values[k + 1]
        + x * x * (x - 1) * h * slopes[k + 1]
    )


def fit(signal, tolerance):
    """A few whole frames whose Bezier curve stays within the tolerance."""
    slope = (np.roll(signal, -1) - np.roll(signal, 1)) * FINE / 2
    grid = np.arange(FRAMES * FINE + 1) / FINE
    full = np.append(signal, signal[0])
    keys = [0, FRAMES // 3, 2 * FRAMES // 3, FRAMES]
    while True:
        k = np.array(keys)
        row = k * FINE % len(signal)
        gap = np.abs(hermite(k.astype(float), signal[row], slope[row], grid) - full)
        # Split the worst span that is still longer than a frame, near its largest error.
        worst = [
            (gap[a * FINE : b * FINE + 1].max(), a, b)
            for a, b in itertools.pairwise(keys)
            if b - a > 1
        ]
        error, a, b = max(worst, default=(0, 0, 0))
        if error < tolerance:
            return k, signal[row], slope[row]
        at = a + gap[a * FINE : b * FINE + 1].argmax() / FINE
        keys = sorted({*keys, min(max(round(at), a + 1), b - 1)})


def address(bone, kind):
    """Data path and scale from rig units to stored values."""
    if kind == "move":
        return bone.path_from_id("location"), 1 / UNIT, 0.02
    if kind == "turn":
        return bone.path_from_id("rotation_euler"), radians(1), 0.02
    return f'{bone.path_from_id()}["{kind}"]', 1.0, 0.002


def write(bag, bone, kind, axis, signal):
    path, size, tolerance = address(bone, kind)
    curve = bag.fcurves.new(path, index=axis, group_name=bone.name)
    curve.auto_smoothing = "NONE"
    if np.ptp(signal) < 1e-9:
        curve.keyframe_points.insert(1, signal[0] * size)
        return
    times, values, slopes = fit(signal, tolerance)
    points = curve.keyframe_points
    points.add(len(times))
    for i, point in enumerate(points):
        t, v, s = float(times[i]), values[i] * size, slopes[i] * size
        before = times[i] - times[i - 1] if i else times[-1] - times[-2]
        after = times[i + 1] - times[i] if i + 1 < len(times) else times[1] - times[0]
        point.co = (1 + t, v)
        point.interpolation = "BEZIER"
        point.handle_left_type = point.handle_right_type = "FREE"
        point.handle_left = (1 + t - before / 3, v - s * before / 3)
        point.handle_right = (1 + t + after / 3, v + s * after / 3)
        point.handle_left_type = point.handle_right_type = "ALIGNED"
    curve.modifiers.new("CYCLES")
    curve.update()


def build(rig):
    """Key the idle on a neutral rig and return its action, ready to play."""
    old = bpy.data.actions.get(NAME)
    if old:
        bpy.data.actions.remove(old)
    lr.reset(rig)
    signals = tracks()
    for name, settings in STANCE.items():
        for kind, value in settings.items():
            for axis, v in enumerate(value if isinstance(value, tuple) else (value,)):
                signals[name, kind, axis] = signals.get(
                    (name, kind, axis), 0
                ) + np.full(len(T), float(v))
    action = bpy.data.actions.new(NAME)
    action.use_fake_user = action.use_frame_range = action.use_cyclic = True
    action.frame_start, action.frame_end = 1, FRAMES + 1
    slot = action.slots.new(rig.id_type, rig.name)
    bag = action_ensure_channelbag_for_slot(action, slot)
    # Everything else is keyed once at neutral, so no other pose can leak in.
    for bone in lr.controls(rig):
        rest = {(k, 0): bone[k] for k in tuple(bone.keys()) if not k.startswith("_")}
        for kind, locks in (("move", bone.lock_location), ("turn", bone.lock_rotation)):
            rest |= {(kind, axis): 0.0 for axis in range(3) if not locks[axis]}
        for (kind, axis), value in rest.items():
            signal = signals.pop((bone.name, kind, axis), None)
            write(
                bag,
                bone,
                kind,
                axis,
                np.full(len(T), float(value)) if signal is None else signal,
            )
    if signals:
        raise ValueError(f"No such free channel: {sorted(signals)}")
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = slot
    lr.refresh(rig)
    return action


# Checks

# Largest change of a control in one frame, and of that change to the next one.
# Lids, ears and gaze are allowed to snap. An eye that darts turns up to 8 degrees
# a frame, which is 42 units of the gaze target.
PACE = {"move": (0.6, 0.12), "turn": (2.6, 0.7), "slider": (0.06, 0.02)}
SNAP = {
    "Blink": (0.45, 0.35), "Look": (42, 32), "Ear": (24, 26), "Front toes": (2.6, 1.1),
    "Brow": (1.0, 0.5), "Breath": (0.12, 0.02),  # This slider spans two, not one.
}  # fmt: skip


def pace(name, kind):
    for word, limits in SNAP.items():
        if (
            word in (kind, name.rsplit(".", 1)[0])
            or name.startswith(word)
            or kind.startswith(word)
        ):
            return limits
    return PACE.get(kind, PACE["slider"])


def curves(action):
    return action.layers[0].strips[0].channelbags[0].fcurves


def check(rig, action):
    """The hard facts. Returns a list of failures and prints what was measured."""
    scene, failed = bpy.context.scene, []

    def expect(ok, text):
        print("ok  " if ok else "FAIL", text, flush=True)
        if not ok:
            failed.append(text)

    # Curves: the same value and slope at both ends, and nothing jumps.
    gap = bend = 0.0
    quick = []
    frames = np.arange(1, FRAMES + 2)
    for curve in curves(action):
        points = curve.keyframe_points
        name, path = curve.group.name, curve.data_path
        kind = {"location": "move", "rotation_euler": "turn"}.get(path.split(".")[-1])
        kind = kind or path.split('["')[-1][:-2]
        size = {"move": UNIT, "turn": 180 / pi}.get(kind, 1)
        if len(points) == 1:
            continue
        a, b = points[0], points[-1]
        gap = max(gap, abs(a.co.y - b.co.y) * size)
        slope = [
            (p.handle_right.y - p.handle_left.y) / (p.handle_right.x - p.handle_left.x)
            for p in (a, b)
        ]
        bend = max(bend, abs(slope[0] - slope[1]) * size)
        v = np.array([curve.evaluate(f) for f in frames]) * size
        step = np.diff(v)
        change = np.diff(np.append(step, step[0]))
        limits = pace(name, kind)
        for what, found, limit in (
            ("step", step, limits[0]),
            ("change of step", change, limits[1]),
        ):
            i = int(np.abs(found).argmax())
            if abs(found[i]) > limit:
                quick.append(
                    f"{name} {kind} {curve.array_index} {what} {found[i]:.2f} over {limit} at {i + 1}"
                )
    count = sum(len(c.keyframe_points) for c in curves(action))
    expect(
        gap < 1e-4 and bend < 1e-3,
        f"Loop: keys meet within {gap:.1e}, slopes within {bend:.1e}",
    )
    expect(not quick, f"No control jumps {quick}")
    print(f"     {len(curves(action))} curves, {count} keys")

    actor = [o for o in bpy.data.collections["Luna"].all_objects if o.type == "MESH"]
    pads = [o for o in actor if o.name.startswith("Pad")]
    skin = bpy.data.objects[lr.SKIN]
    rest = lr.points_of(skin)
    sole = np.flatnonzero(rest[:, 2] < 2.5)
    # All but the paw that drums its toes.
    held = (rest[sole, 0] > 0) | (rest[sole, 1] > 0)
    bones = [b for b in rig.pose.bones if b.name.startswith("DEF-")]
    head = rig.pose.bones["Head"]

    def pads_now():
        graph = bpy.context.evaluated_depsgraph_get()
        return {o.name: lr.points_of(o.evaluated_get(graph)) for o in pads}

    def skin_now():
        return lr.points_of(skin.evaluated_get(bpy.context.evaluated_depsgraph_get()))

    scene.frame_set(1)
    first, start = pads_now(), skin_now()
    start_bones = np.array([np.array(b.matrix) for b in bones])
    slip = drop = lift = skid = flex = palm = 0.0
    stretch, fold, eyes, still, rump = 1.0, 180.0, 0.0, [], []
    pelvis = [b.name for b in bones].index("DEF-Pelvis")
    before = start_bones
    for f in range(2, FRAMES + 2):
        scene.frame_set(f)
        now = np.array([np.array(b.matrix) for b in bones])
        # How far a point 10 cm from each joint travels, at most.
        far = np.linalg.norm(now[:, :3, 3] - before[:, :3, 3], axis=1)
        far = far + 0.1 * np.linalg.norm(
            now[:, :3, :3] - before[:, :3, :3], axis=(1, 2)
        )
        still.append(np.median(far) * 1000)
        rump.append(np.linalg.norm(now[pelvis, :3, 3] - before[pelvis, :3, 3]) * 1000)
        before = now
        for top, low, *_ in lr.LEGS.values():
            for side in "LR":
                m = {k: rig.pose.bones[f"MCH-{k}.{side}"].matrix for k in (top, low)}
                stretch = max(stretch, m[top].to_scale().y, m[low].to_scale().y)
                fold = min(
                    fold, 180 - np.degrees(m[top].col[1].xyz.angle(m[low].col[1].xyz))
                )
        for side in "LR":
            eye = rig.pose.bones["MCH-Eye." + side]
            level = (
                head.matrix @ head.bone.matrix_local.inverted() @ eye.bone.matrix_local
            )
            local = (level.inverted() @ eye.matrix).to_euler()
            _, inward, tall = lr.GAZE_LIMIT
            eyes = max(
                eyes, np.degrees(max(abs(local.x) / tall, abs(local.z) / inward))
            )
        if f % 3 == 1 or DRUM[0] < f <= DRUM[1] + 1:
            for name, p in pads_now().items():
                shift = np.linalg.norm(p - first[name], axis=1).max() / UNIT * 1000
                low = p[:, 2].min() / UNIT * 1000
                drop = max(drop, -low)
                if name.endswith("FR") and DRUM[0] < f <= DRUM[1] + 1:
                    if "main" in name:
                        palm = max(palm, shift)
                    else:
                        flex = max(flex, shift)
                else:
                    slip, lift = max(slip, shift), max(lift, low)
        if f % 12 == 1 or DRUM[0] < f < DRUM[1] and f % 4 == 0:
            p = skin_now()
            skid = max(
                skid,
                np.linalg.norm((p - start)[sole][held], axis=1).max() / UNIT * 1000,
            )
    seam = np.abs(now - start_bones).max()
    ends = np.linalg.norm(skin_now() - start, axis=1).max() / UNIT * 1000
    expect(
        seam < 1e-5 and ends < 0.01,
        f"Frame {FRAMES + 1} matches frame 1: skin within {ends:.5f} mm",
    )
    expect(slip < 0.05, f"Planted pads slip {slip:.4f} mm")
    expect(
        drop < 0.5 and lift < 0.5,
        f"Pads stay on the floor: {drop:.3f} mm under, {lift:.3f} mm over",
    )
    expect(skid < 0.05, f"Planted sole skin moves {skid:.3f} mm")
    expect(
        6 < flex < 13 and palm < 0.9,
        f"Drumming toes lift {flex:.1f} mm, their palm moves {palm:.2f} mm",
    )
    expect(stretch < 1.02, f"Longest leg stretch {stretch:.4f}")
    expect(fold > lr.FOLD, f"Tightest knee or elbow {fold:.0f} degrees")
    expect(eyes < 0.999, f"Eyes use {eyes:.0%} of their travel")
    still = np.array(still)
    expect(still.min() > 0.02, f"Alive: joints move {still.min():.3f} to {still.max():.2f} mm a frame, "
           f"slowest at {still.argmin() + 1}")  # fmt: skip
    # The median joint hides a frozen rear, so the rump is judged alone, by the second.
    slow = np.convolve(np.r_[rump, rump[: FPS - 1]], np.ones(FPS) / FPS, "valid")
    expect(slow.min() > 0.08, f"Alive: the rump moves {slow.min():.3f} mm a frame in its quietest second, "
           f"from {slow.argmin() + 1}")  # fmt: skip
    return failed


# Pictures


def draw(shots, folder, size=480, samples=8):
    """Bare rig, quick light. A shot is camera[:first:last[:step]]."""
    scene = bpy.context.scene
    for side in "LR":
        # EEVEE draws the clear dome as grey glass.
        bpy.data.objects["Cornea." + side].hide_render = True
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = samples
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    for shot in shots:
        name, *span = shot.split(":")
        first, last, step = ([int(v) for v in span] + [1, FRAMES, 1][len(span) :])[:3]
        scene.camera = bpy.data.objects[name]
        # A level view would show the edge of the studio floor.
        scene.camera.data.shift_y = 0.065 if name in ("Front", "Profile", "Rear") else 0
        for f in range(first, last + 1, step):
            scene.frame_set(f)
            scene.render.filepath = str(folder / name / f"{f:03d}.png")
            bpy.ops.render.render(write_still=True)
        scene.camera.data.shift_y = 0


def paths_of(rig):
    """Where the main parts travel, in units, for judging arcs and spacing."""
    marks = {
        "nose": ("DEF-Head", (0, -262, 366)), "crown": ("DEF-Head", (0, -125, 495)),
        "chest": ("DEF-Chest", (0, -150, 240)), "withers": ("DEF-Chest", (0, -62, 310)),
        "hips": ("DEF-Pelvis", (0, 110, 285)), "tail 5": ("DEF-Tail 5", None),
        "tail tip": ("DEF-Tail 9", None), "ear tip L": ("DEF-Ear tip.L", None),
        "ear tip R": ("DEF-Ear tip.R", None), "gaze": ("DEF-Eye.L", None),
    }  # fmt: skip
    out = {k: [] for k in marks}
    for f in range(1, FRAMES + 2):
        bpy.context.scene.frame_set(f)
        for key, (name, at) in marks.items():
            pb = rig.pose.bones[name]
            if key == "gaze":
                d = pb.matrix.col[1]
                out[key].append(
                    [np.degrees(np.arctan2(d.x, -d.y)), np.degrees(np.arcsin(d.z)), 0]
                )
            elif at is None:
                out[key].append([v * UNIT for v in pb.tail])
            else:
                rest = pb.bone.matrix_local.inverted()
                out[key].append(
                    [v * UNIT for v in pb.matrix @ rest @ (lr.Vector(at) / UNIT)]
                )
    return out


def main():
    given = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if not given:
        raise SystemExit(__doc__)
    source = Path(given[0]).resolve()
    dest = Path(given[1]).resolve() if len(given) > 1 else FOLDER / "Luna-Idle.blend"
    if source == dest or "Characters" in dest.parts:
        raise SystemExit(
            "Save the idle beside the drafts, not over a rig or a character"
        )
    bpy.ops.wm.open_mainfile(filepath=str(source))
    rig, scene = bpy.data.objects[lr.RIG], bpy.context.scene
    action = build(rig)
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene.frame_start, scene.frame_end = 1, FRAMES
    failed = check(rig, action)
    dest.parent.mkdir(parents=True, exist_ok=True)
    (dest.parent / "paths.json").write_text(json.dumps(paths_of(rig)))
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    draw(given[2:], dest.parent / "frames")
    if failed:
        raise SystemExit(f"{len(failed)} checks failed")
    print("PASS")


if __name__ == "__main__":
    main()
