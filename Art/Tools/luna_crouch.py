"""Luna's Crouch: low in front, rump up, ready to spring at Ottie.

    blender --factory-startup -b --python-exit-code 1 -P luna_crouch.py -- [RIG] [OUTPUT] [PICTURES] [VIEWS] [TIMES]

`READY` is the pose the loop returns to on frame 1. Bound springs from it.
Times are frames from the start.

    0 to 50     a locked stare, one deep breath, tail tip and ears flick
    50 to 88    an idea: ears and brows up, the chest sinks, the front paws knead
    82 to 155   the rump wiggles, slow at first and then in a rush, hind paws tread
    155 to 181  she stops dead, ears forward, breath held
    181 to 216  one eager bob
    186 to 240  a sly smirk, then a blink from 215, and back to `READY`
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_moves as moves
import luna_rig as lr

NAME = "Crouch"
FRAMES = 240

READY = {
    "Body": {"x": 0, "y": 6, "z": -52, "turn x": 18},
    "Hips": {"y": -2, "z": 18, "turn x": -4},
    "Chest": {"y": -13, "z": -54, "turn x": -12},
    "Back": {"z": -4},
    "Neck": {"y": -22, "z": -20, "turn x": 14},
    # The head holds its own place in the world, as in the Run.
    "Head": {"y": -50, "z": -229, "turn x": -1, "Steady": 1, "Float": 1},
    "Scapula.L": {"y": -8, "z": 8},
    "Scapula.R": {"y": -8, "z": 8},
    # Elbows out, so she can sink between them without pushing them into the ground.
    "Elbow.L": {"x": 45},
    "Elbow.R": {"x": -35},
    "Tail": {"turn x": 14, "turn z": -10, "Curl": 0.6, "Steady": 0.6},
    "Ear.L": {"turn x": 5},
    "Ear.R": {"turn x": 5},
    "Look aim.L": {"x": lr.SPLAY},
    "Look aim.R": {"x": -lr.SPLAY},
    "Face": {"Smile": 0.7, "Squint": 0.25, "Blink": 0.08},
    # Half of the smirk she wears in the Run, on the same side.
    "Mouth.L": {"z": -2},
    "Mouth.R": {"x": -2, "z": 4.5},
    "Brow inner.L": {"z": 0.5},
    "Brow inner.R": {"z": 3.5},
    "Brow outer.R": {"z": 2.5},
}
# The S of the tail, joint by joint: up from the root, then over to her right.
HOOK = [
    (4, -3),
    (4, -4),
    (2, -3),
    (-4, 3),
    (-8, 9),
    (-10, 12),
    (-10, 12),
    (-8, 10),
    (-6, 6),
]
for joint, (lift, swing) in enumerate(HOOK, 1):
    READY[f"Tail {joint}"] = {"turn x": lift, "turn z": swing}
# Where the paws stand, from their neutral place: x, y and yaw.
PAWS = {
    "Front.L": (17, -148, -7),
    "Front.R": (-14, -124, 10),
    "Hind.L": (12, 6, -6),
    "Hind.R": (-12, -14, 8),
}

# Units the eye target moves for one degree of gaze.
LOOK = 5.0

# From the paw control to the ball of the paw, on the ground.
BALL = {"Front": (3.2, -25.8), "Hind": (1.2, -27.2)}


def tread(label, steps):
    """Plants and flights for a paw that lifts and sets down a few times.

    Each step is (lift off, touch down, height, toes down, x, y, yaw). The place is
    counted from where the paw stands in READY.
    """
    leg, side = label.split(".")
    s = 1 if side == "L" else -1
    home, stand = moves.HOME[label], PAWS[label]

    def ball(place):
        x, y, yaw = place
        a = np.radians(yaw)
        ax, ay = s * BALL[leg][0], BALL[leg][1]
        x, y = x + np.cos(a) * ax - np.sin(a) * ay, y + np.sin(a) * ax + np.cos(a) * ay
        return x - home[0] - s * BALL[leg][0], y

    here = home[0] + stand[0], home[1] + stand[1], stand[2]
    plants, flight, since, land = [], {}, 0, None
    for off, down, height, tip, dx, dy, turn in steps:
        plants.append(moves.Plant(since, off, *here, land=land, lift=(0, 0.3 * height)))
        there = home[0] + stand[0] + dx, home[1] + stand[1] + dy, stand[2] + turn
        (x, y), (u, v) = ball(here), ball(there)
        mid = off + 0.45 * (down - off)
        flight[mid] = (x + u) / 2, (y + v) / 2, height, tip, 0, (here[2] + there[2]) / 2
        here, since, land = there, down, (0, -0.35 * height)
    plants.append(moves.Plant(since, FRAMES, *here, land=land))
    return plants, flight


def clip():
    out = moves.Clip(NAME, FRAMES)
    s = out.signals
    bump, wave, later, follow = s.bump, s.wave, s.later, s.follow
    # Everything rests at the seam, where the Bound may take over.
    calm = 1 - bump(-20, 0, 22)
    motion = {}

    def add(control, **channels):
        for name, signal in channels.items():
            key = control, name.replace("turn_", "turn ")
            motion[key] = motion.get(key, 0) + signal

    def beat(keys, still=None):
        """A curve through a few keys that stops at each of them, or at the `still` ones."""
        return moves.Curve(keys, dict.fromkeys(still or keys, 0.0), FRAMES)(s.t)

    # The beats.
    idea = bump(50, 62, 96, 1.0, 10)
    sink = bump(56, 88, 214, 1.0, 94)
    # Rump to her left. One slow shift, a hitch while she loads, then a rush.
    wig = beat({82: 0, 92: -6, 104: 15, 109.5: 16, 119: -24, 128: 30, 136.5: -32, 144: 18, 150: -6, 155: 0},
               (82, 92, 119, 128, 136.5, 144, 150, 155))  # fmt: skip
    zeal = bump(90, 130, 157)
    coil = bump(140, 153, 206, 1.0, 28)
    freeze = bump(147, 153, 196, 1.0, 28)
    held = bump(142, 156, 192, 1.0, 24)
    bob = beat({181: 0, 190: 1, 199: -0.5, 208: 0.12, 216: 0})
    sly = bump(186, 200, 240, 1.0, 24)

    # Breath: one slow and deep, held in through the wiggle, let go with the bob.
    air = bump(6, 38, 76, 1.0, 4) + bump(80, 100, 236, 0.85, 82)
    add("Chest", Breath=1.0 * air, z=3.0 * later(air, 2), y=-1.2 * later(air, 4))
    add("Back", z=-7.0 * later(air, 8))
    add("Hips", z=-1.6 * later(air, 12))
    for side, lag, lift in (("L", 4, 2.6), ("R", 6, 2.2)):
        add(f"Scapula.{side}", z=lift * later(air, lag))

    # The idea: the chest sinks between the shoulder blades and the rump comes up.
    add("Chest", z=-10.0 * sink - 2.0 * bob, y=2.0 * sink, turn_x=2.5 * sink)
    add("Hips", z=7.0 * later(sink, 5) + 4.0 * bob, turn_x=2.0 * later(sink, 5))
    for side, sign, lag, lift in (("L", 1, 2, 9.0), ("R", -1, 5, 8.0)):
        add(f"Scapula.{side}", z=lift * later(sink, lag))
        add(f"Elbow.{side}", x=65 * sign * later(sink, lag))

    # She kneads once, left then right, with her weight on the other arm.
    knead = beat({52: 0, 64: -1, 76: 1, 90: 0})
    add("Chest", x=4.0 * knead, turn_y=1.5 * knead)
    for side, start in (("L", 58), ("R", 70)):
        add(f"Scapula.{side}", z=5.0 * bump(start - 2, start + 5, start + 14))
        add(f"Front toes.{side}", turn_x=-15 * bump(start, start + 6, start + 10))

    # The wiggle: hips lead, spine and chest give way against them, late.
    add("Hips", x=wig, turn_y=-0.36 * wig, turn_z=-0.45 * later(wig, 1.5))
    add("Hips", z=6.0 * zeal - 0.007 * wig**2)
    add("Back", x=0.25 * later(wig, 2))
    add(
        "Chest",
        x=-0.14 * later(wig, 3),
        turn_z=0.14 * later(wig, 3),
        turn_y=0.1 * later(wig, 3),
    )
    for side, sign in (("L", 1), ("R", -1)):
        add(f"Scapula.{side}", z=-0.14 * sign * later(wig, 3))
        add(f"Knee.{side}", x=0.25 * later(wig, 1))
    # She stops dead, rocked back over her hind paws.
    add("Body", y=6.0 * coil - 5.0 * bob)
    add("Hips", z=-8.0 * coil)

    # The head stays put. Only the idea, the bob and a sly tilt move it.
    nod = later(bob, 1)
    add(
        "Head",
        x=-0.035 * later(wig, 5),
        y=-3.0 * sink - 6.0 * bob,
        z=-7.0 * sink - 11.0 * bob + 0.8 * later(air, 8),
        turn_x=2.0 * sink + 7.0 * nod,
        turn_y=0.025 * later(wig, 7) - 6.5 * sly,
        turn_z=4.0 * sly,
    )
    # Her eyes stay on him while the head dips, turns and tilts.
    add("Look", x=-LOOK * 4.2 * sly, z=LOOK * 7.0 * nod)

    # She creeps toward him while she stares, too slowly to notice, and leans in
    # through the freeze so it never goes dead.
    creep = bump(4, 72, 236, 1.0, 100)
    lean = bump(152, 184, 210)
    add("Head", y=-5.0 * creep - 3.0 * lean)
    add("Body", y=-2.0 * lean)
    add("Chest", y=-2.0 * creep)

    # Face.
    glee = bump(86, 104, 151, 1.0, 38)
    blink = bump(215, 221, 230, 1.0, 2)
    wide = np.maximum(idea, freeze)
    add(
        "Face",
        Blink=0.92 * blink + 0.17 * glee - 0.08 * wide,
        Squint=0.55 * glee - 0.22 * wide + 0.2 * sly,
        Smile=0.3 * glee + 0.2 * idea - 0.15 * freeze + 0.05 * sly,
    )
    add("Face", **{"Blink.R": 0.14 * sly})
    lift = follow(idea, 7, 0.7) + 1.4 * follow(freeze, 6, 0.6)
    for side, lag, size in (("L", 0, 0.85), ("R", 1.5, 1.0)):
        add(f"Brow.{side}", z=7.0 * size * later(lift, lag) - 3.0 * glee - 1.0 * blink)
        add(f"Brow inner.{side}", z=3.0 * size * later(lift, lag) - 1.5 * glee)
    add("Brow.R", z=7.0 * sly, y=2.5 * sly)
    add("Brow inner.R", z=2.5 * sly)
    add("Brow outer.R", z=4.0 * later(sly, 2))
    add("Brow.L", z=-3.0 * sly)
    add("Brow inner.L", z=-2.0 * sly)
    add("Mouth.R", z=6.0 * sly, x=-4.0 * sly, y=1.0 * sly)
    add("Mouth.L", z=-6.0 * later(sly, 2))

    # Ears: half back while she winds up, then both snap to the front.
    pricked = beat(
        {50: 0, 62: 0.9, 76: 0.8, 98: -1.2, 145: -1.2, 151: 1.3, 184: 1, 212: 0}
    )
    prick = follow(pricked, 5, 0.55)
    for side, sign, lag in (("L", 1, 0), ("R", -1, 2.5)):
        add(
            f"Ear.{side}",
            turn_x=14 * later(prick, lag) - 4 * later(bob, 3 + lag),
            turn_y=4 * sign * later(prick, lag),
            turn_z=0.12 * later(wig, 6 + lag),
        )
        add(f"Ear tip.{side}", turn_x=5 * later(prick, lag) - 5 * later(prick, lag + 3))
    snap = {0: 0, 2: 0.12, 4.5: 1, 6.5: 0.9, 10: -0.3, 13: -0.1, 17: 0.1, 22: -0.03, 28: 0}  # fmt: skip
    for side, at, back, twist in (("R", 22, -30, -8), ("L", 40, -20, 5)):
        ear = beat({at + k: v for k, v in snap.items()}, (at, at + 28))
        add(f"Ear.{side}", turn_x=back * ear, turn_y=twist * ear)
        add(f"Ear tip.{side}", turn_x=12 * ear - 14 * later(ear, 3))

    # Tail: one wave from root to tip. It lashes against the hips.
    sway = 0.7 * wave(2, 0.1) + 0.4 * wave(3, 0.4)
    curl = 0.6 * wave(2, 0.35) + 0.4 * wave(3, 0.7)
    twitch = (bump(10, 18, 34, 1.0, 1) - 0.8 * bump(34, 43, 58, 1.0, 1)
              + 0.9 * bump(184, 192, 206) - 0.8 * bump(204, 212, 228))  # fmt: skip
    # In the freeze only the very tip trembles.
    loose = calm * (1 - held)
    shiver = wave(24) * bump(156, 163, 180, 1.0, 8)
    add(
        "Tail",
        turn_z=0.5 * later(wig, 2) + 2.0 * sway * loose,
        turn_x=1.5 * curl * loose + 3 * zeal,
    )
    # The hook opens a little in the lash. Bent both ways at once, it would fold to a club.
    lash = (0.38, 0.40, 0.39, 0.34, 0.29, 0.25, 0.23, 0.22, 0.21)
    for i in range(1, lr.TAIL_JOINTS + 1):
        if 4 <= i <= 8:
            add(f"Tail {i}", turn_x=4.5 * later(zeal, i))
        outer = (i / lr.TAIL_JOINTS) ** 0.8
        add(f"Tail {i}",
            turn_z=(1.0 + 3.0 * outer) * later(sway, 5 * i) * loose
            + lash[i - 1] * later(wig, 1 + 1.5 * i),
            turn_x=(0.8 + 3.0 * outer) * later(curl, 5 * i) * loose)  # fmt: skip
        if i >= 5:
            add(f"Tail {i}", turn_z=(i - 4) * 5.0 * later(twitch, 2 * (i - 5)))
        if i >= 8:
            add(f"Tail {i}", turn_z=1.2 * shiver)

    # Each hind paw lifts while the rump is over the other one.
    steps = {
        "Hind.R": [(101, 109, 11, 14, -7, 8, -6), (124, 131, 12, 20, 5, -8, 6), (140, 147, 12, 16, 0, 0, 0)],
        "Hind.L": [(114, 122, 13, 18, 9, -9, 7), (132, 140, 15, 22, 0, 0, 0)],
        "Front.L": [(58, 68, 15, 10, 0, 0, 0)],
        "Front.R": [(70, 80, 18, 10, 0, 0, 0)],
    }  # fmt: skip
    for label, moved in steps.items():
        out.paw(label, *tread(label, moved))
    for side, sign in (("L", 1), ("R", -1)):
        for off, down, *_ in steps[f"Hind.{side}"]:
            add(f"Knee.{side}", x=18 * sign * bump(off - 4, (off + down) / 2, down + 4))

    for control, channels in READY.items():
        for channel, value in channels.items():
            signal = motion.pop((control, channel), 0) * np.ones(len(s.t))
            out.track(control, channel, value + signal - signal[0])
    for (control, channel), signal in motion.items():
        out.track(control, channel, signal - signal[0])
    return out


def build(rig):
    return clip().build(rig)


if __name__ == "__main__":
    moves.main(sys.modules[__name__])
