"""Luna's Yarn: she bats a ball of yarn along while she runs.

    blender --factory-startup -b --python-exit-code 1 -P luna_yarn.py -- [RIG] [OUTPUT] [PICTURES] [VIEWS] [TIMES]

Two strides of her Run in 60 frames. Hind paws and the right front paw keep every
frame of the Run, so the game can mix the two at any moment without a slip. Once a
stride the left front paw goes up on its way forward, comes down on the ball and
lands on the ground when it always does. The first pat is a big one, the second a
quick dab. `ball` tells where the ball is meanwhile. The game repeats those numbers.
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_moves as moves
import luna_rig as lr
import luna_run

NAME = "Yarn"
STRIDE = luna_run.FRAMES
FRAMES = 2 * STRIDE
PATS = 10, 10 + STRIDE  # Frames at which the paw meets the ball.
SIZE = 135.0  # Radius of the ball in units.


def ball(t):
    """Middle of the ball in units as seen from her root. She faces -Y."""
    t = np.asarray(t, float)
    # Time since the last pat, as a share of the time to the next one.
    u = ((t - PATS[0]) % STRIDE) / STRIDE
    far = np.sin(np.pi * u ** 0.75)
    hop = np.abs(np.sin(2 * np.pi * u ** 0.8)) * (1 - 0.6 * u)
    return 150 + 26 * far, -415 - 130 * far, SIZE + 62 * hop


def clip():
    return moves.Clip(NAME, FRAMES)


def extras(s):
    """What the batting adds to the Run, by control and channel."""
    on = {}

    def add(control, channel, keys, slopes=None):
        curve = moves.Curve(keys, slopes, FRAMES) if isinstance(keys, dict) else None
        on[(control, *moves.name_channel(channel))] = curve(s.t) if curve else keys

    t = np.arange(STRIDE)
    # The left front paw is on the ground from 14 to 18 and from 44 to 48.
    held = {14: 0.0, 18: 0.0, 44: 0.0, 48: 0.0}
    still = dict.fromkeys(held, 0.0)
    paw = "Front paw.L"
    add(paw, "z", held | {24: 26, 29: 80, 34: 200, 37: 238, 40: 186, 54: 30, 59: 78, 4: 158, 7: 186, 10: 150}, still)
    add(paw, "y", held | {24: 0, 34: 2, 37: -8, 40: -46, 54: 0, 4: 0, 7: -10, 10: -42}, still)
    add(paw, "x", held | {29: 14, 36: 44, 40: 48, 59: 10, 6: 34, 10: 44}, still)
    add(paw, "turn x", held | {24: -6, 30: -30, 36: -62, 40: -34, 54: -6, 0: -24, 6: -50, 10: -28}, still)
    add(paw, "turn z", held | {30: 4, 36: 14, 40: 8, 0: 4, 6: 10, 10: 6}, still)
    add("Front toes.L", "turn x", held | {30: -8, 37: -18, 40: 14, 0: -6, 7: -14, 10: 12}, still)

    def both(shape, big=1.0, small=0.65):
        """A shape of one stride in both of them, larger for the big pat."""
        out = 0
        for first, size in ((STRIDE - 4, big), (2 * STRIDE - 4, small)):
            at = (s.t - first) % FRAMES
            out = out + size * np.where(at < STRIDE, np.interp(at, t, shape), 0)
        return out

    # From 0 to 1 while the paw is up. The clip counts it from 26 and 56.
    raised = moves.ease(t / 9) * (1 - moves.ease((t - 12) / 8))
    pounce = moves.ease((t - 9) / 5) * (1 - moves.ease((t - 15) / 12))
    up, down = both(raised), both(pounce)
    shoulders = s.follow(up, 3)
    add("Chest", "z", 24 * shoulders - 7 * down)
    add("Chest", "turn z", 7 * shoulders)
    add("Chest", "turn y", -7 * shoulders + 3 * down)
    add("Scapula.L", "y", -12 * up - 8 * down)
    add("Scapula.L", "z", 12 * up)
    # Her eyes and her head stay on the ball. She bobs with it.
    add("Head", "turn z", 15 + 5 * down)
    add("Neck", "turn z", 5 + 3 * down)
    add("Head", "turn x", 5 - 8 * up + 8 * s.later(down, 2))
    add("Head", "turn y", 8 * s.follow(up, 6) - 5 * down)
    add("Head", "z", 22 + 12 * shoulders - 8 * down)
    add("Look", "x", 34)
    add("Look", "z", -22)
    for side, late in (("L", 0), ("R", 2)):
        add(f"Ear.{side}", "turn x", 22 + 8 * s.later(up, late) - 10 * s.later(down, late + 2))
        add(f"Ear tip.{side}", "turn x", 6 - 6 * s.later(down, late + 4))
    # Up like a question mark, with a flick after every pat.
    sway = s.wave(1, 0.1)
    add("Tail", "turn x", 26 + 6 * s.follow(down, 6))
    add("Tail", "turn z", 6 * sway)
    for i in range(1, lr.TAIL_JOINTS + 1):
        out = i / lr.TAIL_JOINTS
        add(f"Tail {i}", "turn x", (1 - 0.7 * out) * 4 + 5 * out * s.later(down, 3 + 1.5 * i))
        add(f"Tail {i}", "turn z", 5 * out * s.later(sway, 1.5 * i))
    add("Tail", "Curl", 0.62 + 0.15 * s.later(down, 6))
    add("Tail", "Straight", -0.35)
    add("Face", "Squint", -0.2 + 0.3 * s.follow(down, 4))
    add("Face", "Smile", 0.1)
    return on


def build(rig):
    """Lay the batting on two strides of the Run and return the action."""
    run = bpy.data.actions.get(luna_run.NAME) or luna_run.build(rig)
    old = bpy.data.actions.get(NAME)
    if old:
        bpy.data.actions.remove(old)
    lr.reset(rig)
    s = moves.Signals(FRAMES, True)
    more, bag = extras(s), moves.curves(run)
    free = moves.free_channels(rig)
    unknown = [k for k in more if k not in free]
    if unknown:
        raise ValueError(f"No such free channel: {unknown}")
    action = bpy.data.actions.new(NAME)
    action.use_fake_user = action.use_frame_range = action.use_cyclic = True
    action.frame_start, action.frame_end = 1, FRAMES + 1
    slot = action.slots.new(rig.id_type, rig.name)
    into = action_ensure_channelbag_for_slot(action, slot)
    bones = rig.pose.bones
    for key in free:
        path, size, _ = moves.address(bones[key[0]], key[1])
        source = bag.find(path, index=key[2])
        if key not in more:
            # The very keys of the Run. Its cycle fills the second stride.
            copy(into, source, path, key)
            continue
        signal = np.array([source.evaluate(1 + t % STRIDE) for t in s.t]) / size + more[key]
        signal[-1] = signal[0]
        moves.write(into, bones[key[0]], *key[1:], signal, corners(key[0]), True)
    rig.animation_data_create().action = action
    rig.animation_data.action_slot = slot
    lr.refresh(rig)
    return action


def corners(name):
    """Frames at which a paw lands or leaves, where its speed jumps."""
    leg, _, side = name.partition(".")
    land = luna_run.LANDS.get(f"{leg.split()[0]}.{side}")
    if land is None:
        return ()
    return [land + k + n for k in (0, luna_run.STANCE) for n in (0, STRIDE)]


def copy(into, source, path, key):
    curve = into.fcurves.new(path, index=key[2], group_name=key[0])
    curve.auto_smoothing = "NONE"
    points = curve.keyframe_points
    points.add(len(source.keyframe_points))
    for a, b in zip(points, source.keyframe_points, strict=True):
        a.co, a.interpolation = b.co, b.interpolation
        a.handle_left_type = a.handle_right_type = "FREE"
        a.handle_left, a.handle_right = b.handle_left, b.handle_right
    if len(points) > 1:
        curve.modifiers.new("CYCLES")
    curve.update()


if __name__ == "__main__":
    moves.main(sys.modules[__name__])
