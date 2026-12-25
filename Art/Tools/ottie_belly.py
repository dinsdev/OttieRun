"""Ottie's Belly: he dives forward, slides on his belly and pops up into his run.

    blender --factory-startup -b Art/Characters/Ottie-Film-Animation.blend \
        --python-exit-code 1 -P Art/Tools/ottie_belly.py -- [OUTPUT]

The open file is only read. One action holds three clips that share the frames between
them. The dive leaves his Run in the flight after a step, the slide is a loop and the way
up ends in the flight before the next step. So his feet never have to hold the ground, and
the game can cut in at any stride. Angles are in degrees about the axes of the standing
character, as in `ottie_poses.py`: forward is a turn above zero for his body and below zero
for a hanging arm. Heights are in meters.

Every channel gets a key a frame, because his lowest point is measured on the real skin and
put where the water is.
"""

import sys
from math import radians, sin, tau
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot
from mathutils import Euler, Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))

from luna_moves import Curve
from ottie_poses import controls
from ottie_rig import RIG, SIDES

NAME = "Belly"
DIVE, LOOP, UP = 18, 60, 24  # Frames
LIES, RISES, END = DIVE, DIVE + LOOP, DIVE + LOOP + UP
CLIPS = {"Belly dive": (0, LIES), "Belly": (LIES, RISES), "Belly up": (RISES, END)}
# Frames of the Run, counted from 0, that the dive leaves and the way up meets.
LEAVES, MEETS = 5, 9
STRIDE = 24
# His belly is this far under the surface of the water.
DEEP = 0.006


def held(before, lies, after):
    """Keys for the whole action. The slide holds one value between the other two."""
    return {**before, LIES: lies, RISES: lies, **{RISES + t: v for t, v in after.items()}}


def curve(keys):
    # He is as good as still at both ends of the slide, and the paddling is added on top.
    return Curve(keys, {LIES: 0.0, RISES: 0.0})


def turns():
    """Angles of each control: forward, to the side and about the vertical."""
    out = {
        "Body": (held({0: 4, 5: 34, 10: 84, 14: 98}, 91, {4: 72, 9: 34, 15: 8, 24: 0}), {}, {}),
        "Hips": (held({0: 16, 6: 2, 12: -8}, 2, {5: 14, 10: 26, 16: 20, 24: 16}), {}, {}),
        "Spine": (held({0: 10, 6: -4, 12: -4, 16: -7}, -2, {4: -14, 10: 6, 17: 13, 24: 10}), {}, {}),
        "Chest": (held({0: 5, 6: -8, 12: -4, 16: -9}, -5, {4: -16, 10: 4, 17: 8, 24: 5}), {}, {}),
        "Neck": (held({0: -4, 7: -18, 13: -20}, -28, {5: -24, 11: -14, 24: -4}), {}, {}),
        "Head": (held({0: -7, 7: -24, 13: -34, 16: -52}, -50, {4: -34, 10: -18, 24: -7}), {}, {}),
        "Crest": (held({0: 4, 7: 14, 14: -10}, 8, {6: -6, 13: 12, 24: 4}), {}, {}),
        "Tail": (held({0: 8, 6: -34, 12: -64, 15: -54}, -70, {5: -62, 11: -28, 18: 2, 24: 8}), {}, {}),
    }
    for i, bend in enumerate((3, 0, -12, -11, -5, -2), 1):
        out[f"Tail {i:02d}"] = (held({0: bend, 9 + i // 2: (-8, -9, -8, -5, -2, 0)[i - 1]}, (-9, -9, -7, -2, 3, 5)[i - 1], {8 + i // 2: 4, 24: bend}), {}, {})
    for sign, side in SIDES:
        out["Arm." + side] = (
            held({0: -10, 5: -78, 10: -150, 14: -172}, -170, {5: -112, 10: -52, 16: -10, 24: 6}),
            {0: -14 * sign, 5: 2 * sign, 10: 6 * sign, LIES: 14 * sign, RISES: 14 * sign, RISES + 6: 10 * sign, RISES + 13: -14 * sign, END: -14 * sign},
            {0: -10 * sign, 8: 0, LIES: 0, RISES: 0, END: -10 * sign},
        )
        out["Forearm." + side] = (held({0: -56, 6: -40, 11: -6}, -8, {4: -46, 10: -52, 24: -59}), {}, {})
        out["Paw." + side] = (held({0: -22, 8: 6, 13: 16}, 22, {4: 40, 10: 0, 24: -23}), {}, {})
        # Feet together behind him in the air, a little apart in the water, and one after the other under him.
        late = 0 if sign > 0 else 2
        out["Thigh." + side] = (
            held({0: 20, 6: 22, 12: 14}, 12, {4: -18, 9 + late: -62, 15 + late: -44, 24: -20 - 6 * late}),
            {0: 0, LIES: -11 * sign, RISES: -11 * sign, RISES + 10: -4 * sign, END: 0},
            {},
        )
        out["Shin." + side] = (held({0: 50, 6: 38, 12: 8}, 4, {4: 44, 10 + late: 92, 16 + late: 74, 24: 50}), {}, {})
        out["Foot." + side] = (held({0: 30, 6: 48, 12: 52}, 46, {5: 34, 12: 0, 24: 0}), {}, {})
        out["Ear." + side] = (held({0: 7, 6: 26, 13: 8, 16: -8}, 16, {5: 4, 12: 20, 24: 7}), {0: 3 * sign, 9: 8 * sign, LIES: 7 * sign, RISES: 7 * sign, END: 3 * sign}, {})
    return out


def beat(t, cycles, phase=0.0):
    """A sine that closes over the slide and is not there outside it."""
    u = (t - LIES) / LOOP
    return np.sin(tau * (cycles * u - phase)) * swell(t)


def swell(t):
    """1 in the slide. It grows out of the dive and dies away as he gets up."""
    return np.clip((t - LIES + 6) / 6, 0, 1) * np.clip((RISES + 6 - t) / 6, 0, 1)


def paddling():
    """What moves in the slide, by control, on top of the held pose."""
    t = np.arange(END + 1.0)
    out = {}

    def add(name, x=0.0, y=0.0, z=0.0):
        out[name] = [np.broadcast_to(v, t.shape) for v in (x, y, z)]

    rock = beat(t, 1)
    add("Body", 1.6 * beat(t, 2, 0.1), 5 * rock, 3 * beat(t, 1, 0.2))
    add("Chest", 2 * beat(t, 2, 0.2), -2 * rock, 3 * beat(t, 1, 0.3))
    add("Neck", 0, -2 * rock, -3 * beat(t, 1, 0.25))
    add("Head", 3 * beat(t, 2, 0.35), -4 * beat(t, 1, 0.1), -4 * beat(t, 1, 0.3))
    add("Crest", 6 * beat(t, 4, 0.2), 4 * beat(t, 3))
    add("Tail", 4 * beat(t, 2, 0.4), 0, 9 * beat(t, 1, 0.3))
    for i in range(1, 7):
        add(f"Tail {i:02d}", 2 * beat(t, 2, 0.4 + 0.06 * i), 0, (3 + i) * beat(t, 1, 0.3 + 0.07 * i))
    for sign, side in SIDES:
        half = 0 if sign > 0 else 0.5
        add("Arm." + side, 4 * beat(t, 2, half), 5 * beat(t, 1, 0.15 + half), 0)
        add("Forearm." + side, 5 * beat(t, 2, 0.2 + half))
        add("Paw." + side, 9 * beat(t, 2, 0.35 + half))
        # Small quick kicks, three a second.
        add("Thigh." + side, 9 * beat(t, 3, half), 2 * beat(t, 1, half))
        add("Shin." + side, 9 * beat(t, 3, 0.15 + half))
        add("Foot." + side, 13 * beat(t, 3, 0.3 + half))
        add("Ear." + side, 6 * beat(t, 4, 0.3 + half))
    return out


def heights():
    """How far his lowest point is over the ground, in meters. Both ends are what the Run has there."""
    return Curve(held({0: 0.010, 4: 0.10, 8: 0.15, 12: 0.07, 15: -0.028}, -DEEP, {4: 0.0, 9: 0.075, 14: 0.095, 24: 0.051}),
                 {LIES: 0.0, RISES: 0.0})  # fmt: skip


def plain():
    """The controls with one number: name, path, axis and its keys."""
    rows = [
        ("Face", '["Smile"]', 0, held({0: 1.0, 8: 0.6}, 1.0, {24: 1.0})),
        ("Face", '["Open"]', 0, held({0: 0.8, 6: 1.0, 13: 0.9, 15: 0.35}, 0.95, {5: 0.5, 12: 0.9, 24: 0.8})),
        ("Face", '["Blink"]', 0, held({0: 0.0, 10: 0.0, 14: 0.85}, 0.12, {3: 0.4, 8: 0.0, 24: 0.0})),
        ("Face", ".location", 2, held({0: 0.009}, 0.03, {24: 0.009})),
        ("Tail", '["Sweep"]', 0, held({0: 0.5}, 0.5, {24: 0.5})),
        ("Body", '["Extension.L"]', 0, held({0: 0.0, 10: 0.10}, 0.06, {10: 0.0, 24: 0.0})),
        ("Body", '["Extension.R"]', 0, held({0: 0.0, 10: 0.10}, 0.06, {10: 0.0, 24: 0.0})),
        ("Brow.L", ".location", 2, held({0: 0.0, 7: 0.010, 14: -0.004}, 0.009, {24: 0.0})),
        ("Brow.R", ".location", 2, held({0: 0.0, 7: 0.010, 14: -0.004}, 0.007, {24: 0.0})),
    ]
    for sign, side in SIDES:
        rows.append(("Shoulder." + side, ".location", 0, held({0: 0.012 * sign}, 0.022 * sign, {24: 0.012 * sign})))
        rows.append(("Shoulder." + side, ".location", 2, held({0: 0.0, 9: 0.03}, 0.03, {5: 0.02, 12: 0.0, 24: 0.0})))
    return rows


# How much of each frame is his own and how much still the Run.
def share(t):
    def ease(x):
        x = np.clip(x, 0, 1)
        return x * x * (3 - 2 * x)

    return ease(t / 7) * (1 - ease((t - (END - 11)) / 11))


def run_values(rig):
    """Every channel of his Run for each frame of the action, at the stride it joins."""
    action = bpy.data.actions["Run"]
    curves = action.layers[0].strips[0].channelbags[0].fcurves
    out = {}
    for c in curves:
        row = []
        for t in range(END + 1):
            phase = LEAVES + t if t <= (LIES + RISES) / 2 else MEETS - (END - t)
            row.append(c.evaluate(1 + phase % STRIDE))
        out[c.data_path, c.array_index] = np.array(row)
    return out


def build(rig):
    pose = rig.pose.bones
    base = run_values(rig)
    t = np.arange(END + 1.0)
    w = share(t)
    more = paddling()
    # What the slide does not use, such as the paths of his planted feet, rests once his legs hang free.
    rests = np.clip((w - 0.9) / 0.1, 0, 1)
    values = {k: row * (1 - rests) if np.ptp(row) > 1e-9 else row for k, row in base.items()}
    where = pose["Body"].path_from_id("location")
    for k in range(3):
        values[where, k] = base[where, k] * (1 - w)

    # Turns, mixed with the Run on the shorter way around.
    for name, tracks in turns().items():
        pb = pose[name]
        rest = pb.bone.matrix_local.to_3x3()
        angles = [curve(k)(t) if k else np.zeros(END + 1) for k in tracks]
        if name in more:
            angles = [a + b for a, b in zip(angles, more[name])]
        quat = pb.rotation_mode == "QUATERNION"
        path = pb.path_from_id("rotation_quaternion" if quat else "rotation_euler")
        rows, last = [], None
        for i in range(END + 1):
            own = Euler([radians(a[i]) for a in angles]).to_matrix()
            own = (rest.inverted() @ own @ rest).to_quaternion()
            was = [base[path, k][i] for k in range(4 if quat else 3)]
            was = Quaternion(was).normalized() if quat else Euler(was).to_quaternion()
            q = was.slerp(own if was.dot(own) >= 0 else -own, w[i])
            if quat:
                q = -q if last and q.dot(last) < 0 else q
                last = q
            else:
                q = last = q.to_euler("XYZ", last) if last else q.to_euler("XYZ")
            rows.append(tuple(q))
        for k, row in enumerate(np.array(rows).T):
            values[path, k] = row
    for name, path, axis, keys in plain():
        full = pose[name].path_from_id() + path
        values[full, axis] = base[full, axis] * (1 - w) + curve(keys)(t) * w
    # The legs change from standing on their soles to hanging from his hips while he is in the air.
    for side in "LR":
        values[pose["Body"].path_from_id() + f'["Foot IK.{side}"]', 0] = 1 - np.clip(w * 1.3 - 0.15, 0, 1)

    old = bpy.data.actions.get(NAME)
    if old:
        bpy.data.actions.remove(old)
    action = bpy.data.actions.new(NAME)
    action.use_fake_user = action.use_frame_range = True
    action.frame_start, action.frame_end = 1, END + 1
    slot = action.slots.new(rig.id_type, rig.name)
    bag = action_ensure_channelbag_for_slot(action, slot)
    for (path, axis), row in values.items():
        write(bag, path, axis, row)
    anim = rig.animation_data
    anim.use_nla = False
    anim.action, anim.action_slot = action, slot
    # His height comes from his lowest point.
    local = pose["Body"].bone.matrix_local.to_3x3().inverted().col[2]
    goal = heights()(t)
    for _ in range(2):
        off = goal - lowest(rig)
        off[[0, END]] = 0
        for k in range(3):
            if abs(local[k]) > 1e-6:
                values[where, k] = values[where, k] + off * local[k]
                write(bag, where, k, values[where, k])
    close(bag, values)
    return action


def close(bag, values):
    """The slide starts and ends on the very same pose."""
    for (path, axis), row in values.items():
        if row[LIES] != row[RISES]:
            if abs(row[LIES] - row[RISES]) > 2e-3:
                raise ValueError(f"The slide does not close on {path}: {row[LIES]} and {row[RISES]}")
            row[RISES] = row[LIES]
            write(bag, path, axis, row)


def write(bag, path, axis, row):
    c = bag.fcurves.find(path, index=axis) or bag.fcurves.new(path, index=axis)
    c.keyframe_points.clear()
    if np.ptp(row) < 1e-9:
        c.keyframe_points.insert(1, float(row[0]))
        return
    c.keyframe_points.add(len(row))
    for p, (i, v) in zip(c.keyframe_points, enumerate(row)):
        p.co, p.interpolation = (1 + i, v), "LINEAR"
    c.update()


SOLID = ("Ottie | continuous coat", "Head | face and nape", "Film foot.L", "Film foot.R", "Film hand.L", "Film hand.R")


def lowest(rig):
    """His lowest point in every frame, in meters over the ground."""
    parts = [bpy.data.objects[n] for n in SOLID]
    scene, out = bpy.context.scene, []
    for t in range(END + 1):
        scene.frame_set(1 + t)
        graph = bpy.context.evaluated_depsgraph_get()
        low = 9.0
        for obj in parts:
            mesh = obj.evaluated_get(graph).data
            co = np.empty(len(mesh.vertices) * 3, np.float32)
            mesh.vertices.foreach_get("co", co)
            m = np.array(obj.evaluated_get(graph).matrix_world)
            low = min(low, float((co.reshape(-1, 3) @ m[2, :3] + m[2, 3]).min()))
        out.append(low)
    return np.array(out)


def light():
    """Only what the poses need. Hair and finer skin cost most of the time."""
    for obj in bpy.data.collections["Groom"].all_objects:
        obj.hide_viewport = True
    for obj in bpy.data.collections["Ottie"].all_objects:
        for mod in obj.modifiers:
            if mod.type == "SUBSURF":
                mod.show_viewport = mod.show_render = False


def main():
    given = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    light()
    action = build(bpy.data.objects[RIG])
    if given:
        # The action alone. Append it to his film file to change it by hand.
        bpy.data.libraries.write(str(Path(given[0]).resolve()), {action}, compress=True)
        print("Saved", given[0])


if __name__ == "__main__":
    main()
