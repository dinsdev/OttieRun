"""Luna's skeleton, controls, skin weights, lids and test poses.

Every position comes from the tables in `luna_body` and `luna_head` or from the
separate parts in the sculpt file, so a changed head only needs a rebuild.
Sculpt positions are in units, 500 per meter. Bones and controls are in meters.

`skeleton` builds the bones. The DEF- bones hang under Root in one chain and
carry the skin. Controls have plain names. MCH- bones sit between the two.
`bind` attaches all parts, `expressions` adds the lids and `widgets` the handles.

The legs use a direct two-joint solution written as plain driver expressions.
It has one answer for every reach, so a knee or elbow cannot flip, and a
planted paw holds exactly. The spine and the neck follow a smooth curve between
their end controls, so they arch when the ends close up and stretch when they
part. No scripts run in the saved file.

A paw lifted close under the hip or shoulder eases to a stop short of its control,
so the leg always has room to fold. Driven shapes on the coat then soften the
inside of the fold (`creases`) and clear the eye sockets when the eyes turn or
close (`sockets`). All of them are off in the neutral pose, which is the sculpt.
"""

import sys
from itertools import pairwise
from math import acos, atan2, pi, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_body as body
import luna_head as head
from luna import ACTOR, UNIT
from luna_body import fade
from ottie_groom import normalize
from ottie_rig import drive, prop
from ottie_widgets import arc, collar, handle, loop

RIG = "Luna | Rig"
SKIN = "Luna | continuous coat"
SIDES = ((1, "L"), (-1, "R"))
FLIP = np.array([-1.0, 1.0, 1.0])
SPINE_JOINTS, NECK_JOINTS, TAIL_JOINTS = 4, 3, 9
GROUPS = ("Body", "Legs", "Paws", "Tail", "Face", "Ears", "Deform", "Mechanism")
# Labels for each leg: solver and deform joints, then the controls.
LEGS = {
    "Front": ("Upper arm", "Forearm", "Wrist", "Front toes", "Elbow"),
    "Hind": ("Thigh", "Shank", "Hock", "Hind toes", "Knee"),
}
# Joints that round off each bend. Each bridges the parts above and below it, so
# a thick leg folds along a curve and keeps its volume.
BRIDGES = {
    "Front": (("Elbow", "Upper arm", "Forearm"), ("Carpus", "Forearm", "Wrist")),
    "Hind": (("Knee", "Thigh", "Shank"), ("Heel", "Shank", "Hock")),
}
BRIDGE = 22.0  # Units from a joint to each end of its bridge.
# How close the ankle may come to the hip or shoulder when a paw lifts, in units:
# where the lift starts to ease off, and where it stops.
CLEAR = {"Front": (84, 58), "Hind": (84, 58)}
FOLD = 64  # Smallest knee or elbow angle in degrees. Below it the leg shortens.
ROLL_LIMIT = 55  # Degrees of roll on the ball before the paw tips onto its toes.
EASE = 6.0  # Units of reach over which a leg eases from bent to stretching.
GAZE_LIMIT = (20, 18, 13)  # Degrees outward, inward, and up or down.
# Looking straight ahead, half closed lids hide the outer eye and she seems to
# squint at her nose. Both actions part the eyes by this much, 7 degrees each.
SPLAY = 37.0  # Units of each gaze target, 300 units ahead.
LID_STEPS = 6
LID_SLANT = 0.9
# Joints per point. Four left ripples in the armpit of a full stretch. Reduce it
# for a phone in the export, where nobody sees them.
JOINTS = 8
# Coat this near to the eye's center, in units, is inside the socket. The change
# is full below the first value and none above the second, just under the lids.
SOCKET = (38.2, 39.9)
SOCKET_ROOM = 24.0  # Units the socket opens behind the lids when an eye turns.
MARGIN = 9.0  # Units of lid beside the edge that keep their width in a blink.


# Measured joints


def points_of(obj):
    """Neutral vertex positions of a part, in units."""
    co = np.empty(len(obj.data.vertices) * 3, np.float32)
    obj.data.vertices.foreach_get("co", co)
    m = np.array(obj.matrix_world)
    return (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]).astype(float) * UNIT


def on(rows, z, back=0.0):
    """The middle of a loft at a height, moved back by a share of its depth."""
    rows = np.array(sorted(rows, key=lambda r: r[2]), float)
    x, y, deep = (np.interp(z, rows[:, 2], rows[:, k]) for k in (0, 1, 4))
    return np.array([x, y + back * deep, z])


def tail_line(n):
    """Evenly spaced points through the middle of the tail."""
    rows = (*body.BRUSH[:-1], *body.CURL[1:])
    t, poly = body.spline(rows)
    return body.follow(np.linspace(0, t[-1], n), t, poly)[:, :3] * [0, 1, 1]


def toe_joints(toes, drop):
    """Middle of the knuckles and of the toe tips."""
    rows = np.array([[*c, *r] for c, r, _ in toes])
    knuckle = (rows[:, :3] + rows[:, 3:] * [0, 0.45, 0])[1:3].mean(axis=0)
    tip = (rows[:, :3] - rows[:, 3:] * [0, 0.95, 0])[1:3].mean(axis=0)
    knuckle[2], tip[2] = drop, 0.6 * drop
    return knuckle, tip


def bezier(ends, t):
    return np.array([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3]) @ (
        np.array(ends)
    )


def measure():
    """All joint positions on the midline and her left side, in units."""
    trunk = np.array(sorted(body.TRUNK, key=lambda r: r[1]), float)

    def back(y):
        """A point of the spine, in the upper part of the trunk."""
        z, deep = (np.interp(y, trunk[:, 1], trunk[:, k]) for k in (2, 4))
        return np.array([0, y, z + 0.25 * deep])

    j = {"spine ends": [back(y) for y in (66, 24, -20, -62)]}
    j["spine"] = [
        bezier(j["spine ends"], t) for t in np.linspace(0, 1, SPINE_JOINTS + 1)
    ]
    j["hips"] = np.array([0, body.HAUNCH[0][1] + 4, body.HAUNCH[0][2] + 24])
    j["body"] = back(0.0)
    throat = [on(body.THROAT, z, 0.18) * [0, 1, 1] for z in (270, 297, 325, 352)]
    j["neck ends"] = throat
    j["neck"] = [bezier(throat, t) for t in np.linspace(0, 1, NECK_JOINTS + 1)]
    j["tail"] = tail_line(TAIL_JOINTS + 1)

    parts = bpy.data.objects
    for leg, tag, arch in (
        ("Front", "F", body.FRONT_TOES),
        ("Hind", "H", body.HIND_TOES),
    ):
        if leg == "Front":
            chain = on(body.ARM, 206, -0.26), on(body.ARM, 132, 0.40)
            chain += (on(body.ARM, 50),)
        else:
            hip = np.array([body.THIGH[0][0], body.HAUNCH[0][1] + 6, body.HAUNCH[0][2]])
            chain = hip, on(body.THIGH, 152, -1.05), on(body.SHANK, 80)
        ball, tip = toe_joints(arch, 16)
        main = points_of(parts[f"Pad main.{tag}L"])
        toes = np.concatenate([points_of(parts[f"Pad {i}.{tag}L"]) for i in (2, 3)])
        sole = main[main[:, 2] < 4]
        j[leg] = {
            "chain": (*chain, ball, tip),
            "palm": np.array([main[:, 0].mean(), main[:, 1].mean(), 0]),
            "heel": np.array([main[:, 0].mean(), sole[:, 1].max(), 0]),
            "toe": np.array([main[:, 0].mean(), toes[toes[:, 2] < 4][:, 1].min(), 0]),
        }
    shoulder = j["Front"]["chain"][0]
    j["scapula"] = np.array([0.52 * shoulder[0], shoulder[1] + 38, 290.0])

    j["eye"], j["gaze"] = np.array(head.EYE_CENTER, float), head.gaze_axis()
    edge = np.array(head.EAR_EDGE, float)
    top = head.ear_space(edge[edge[:, 1].argmax()])
    j["ear"] = [head.EAR_PIVOT, head.EAR_PIVOT * 0.5 + top * 0.5, top]
    # The rim is a closed tube. Its two end caps, the only large faces, mark how
    # far up the ear must stay fixed in the head.
    rim = parts["Ear rim.L"]
    caps = np.concatenate(
        [list(f.vertices) for f in rim.data.polygons if len(f.vertices) > 4]
    )
    along = normalize((top - head.EAR_PIVOT)[None])[0]
    j["ear foot"] = float(((points_of(rim)[caps] - head.EAR_PIVOT) @ along).max())
    brow = points_of(parts["Brow.L"])
    order = brow[np.argsort(brow[:, 0])]
    j["brow"] = [order[:60].mean(0), brow.mean(0), order[-60:].mean(0)]
    mouth = points_of(parts["Smile"])
    j["mouth"] = mouth[mouth[:, 0].argsort()[-12:]].mean(0)
    roots = [
        points_of(o)
        for o in parts
        if o.name.startswith("Follicle") and o.name[-1] == "L"
    ]
    # Some heads have no whiskers. The pad still moves with the smile.
    j["whiskers"] = (
        np.concatenate(roots).mean(0) if roots else np.array(head.WHISKER_PAD, float)
    )
    return j


# Skeleton


class Builder:
    """Adds bones from positions in units, on both sides when asked."""

    def __init__(self, rig):
        self.rig, self.bones = rig, rig.data.edit_bones
        self.channels = {}

    def add(self, name, start, end=None, parent=None, group="Mechanism", *, across=None,
            pair=False, move=False, turn=False, loose=False):  # fmt: skip
        """`across` is the local X axis. Without `end` the bone is level."""
        start = np.asarray(start, float)
        level = end is None
        end = start + [0, 30, 0] if level else np.asarray(end, float)
        along = normalize((end - start)[None])[0]
        across = np.array([1.0, 0, 0] if across is None else across)
        up = np.cross(across, along)
        for s, side in SIDES if pair else ((1, ""),):
            flip = np.array([s, 1, 1])
            suffix = "." + side if pair else ""
            b = self.bones.new(name + suffix)
            b.head, b.tail = start * flip / UNIT, end * flip / UNIT
            b.align_roll(up * flip)
            if parent:
                b.parent = self.bones.get(parent + suffix) or self.bones[parent]
            if loose:
                b.inherit_scale = "NONE"
            b.use_deform = name.startswith("DEF-")
            self.rig.data.collections[group].assign(b)
            self.channels[b.name] = (move, turn)
        return name


def triple(flags):
    return flags if isinstance(flags, tuple) else (flags,) * 3


def sideways(a, b, c):
    """The hinge axis of a bent chain, pointing to her left."""
    n = normalize(np.cross(c - a, b - a)[None])[0]
    return n * np.sign(n[0])


def level_axis(a, b):
    """A nearly level axis across a bone, pointing to her left."""
    d = normalize((np.asarray(b) - a)[None])[0]
    x = np.array([1.0, 0, 0])
    return normalize((x - d * (x @ d))[None])[0]


def bridges(leg, chain):
    """Name, neighbors and both ends of each bridge, on her left."""
    for (name, before, after), (p, q, r) in zip(
        BRIDGES[leg], zip(chain, chain[1:], chain[2:])
    ):
        yield (
            name,
            before,
            after,
            *(q + normalize((k - q)[None])[0] * BRIDGE for k in (p, r)),
        )


def leg_bones(add, leg, j):
    """The bones of one leg on both sides."""
    top, low, paw, toes, pole = LEGS[leg]
    a, b, c, d, e = j[leg]["chain"]
    n = sideways(a, b, c)
    flat = level_axis(c, d)
    toe_axis = level_axis(d, e)
    bend = np.cross(n, normalize((c - a)[None])[0])
    bend *= np.sign(bend @ (b - a))
    two = {"pair": True}
    add(f"{leg} paw", j[leg]["palm"], None, "Root", "Legs", move=True, turn=True, **two)
    # The foot hangs from a copy of the control that stops short of the hip.
    add(f"MCH-{leg} paw", j[leg]["palm"], None, "Root", **two)
    add(f"MCH-{leg} ask", c, None, f"{leg} paw", **two)
    add(f"MCH-{leg} ankle at", c, None, "Root", **two)
    add(f"MCH-{leg} socket", a, None, "Hips" if leg == "Hind" else "Chest", **two)
    add(f"MCH-{leg} socket at", a, None, "Root", **two)
    add(f"{leg} ankle", c, None, f"MCH-{leg} paw", "Paws", turn=True, **two)
    add(f"{leg} roll", j[leg]["heel"], None, f"MCH-{leg} paw", "Paws",
        turn=(True, False, False), **two)  # fmt: skip
    add(f"MCH-{leg} heel", j[leg]["heel"], None, f"{leg} ankle", **two)
    add(f"MCH-{leg} tip", j[leg]["toe"], None, f"MCH-{leg} heel", **two)
    add(toes, d, e, f"MCH-{leg} tip", "Paws", across=toe_axis, turn=True, **two)
    add(f"MCH-{leg} ball", d, None, f"MCH-{leg} tip", **two)
    add(f"MCH-{leg} goal", c, d, f"MCH-{leg} ball", across=flat, **two)
    base, holder = "Hips", "DEF-Pelvis"
    if leg == "Front":
        s = j["scapula"]
        across = level_axis(s, a)
        add("MCH-Swing", a, c, "Chest", across=n, **two)
        add("MCH-Scapula", s, a, "Chest", across=across, **two)
        add("Scapula", s, a, "MCH-Scapula", "Legs", across=across, move=True, turn=True,
            **two)  # fmt: skip
        add("DEF-Scapula", s, a, "DEF-Chest", "Deform", across=across, **two)
        base, holder = "Scapula", "DEF-Scapula"
    add(f"MCH-{leg} reach", a, c, base, across=n, **two)
    add(
        pole,
        b + bend * 120,
        None,
        f"MCH-{leg} reach",
        "Legs",
        move=True,
        loose=True,
        **two,
    )
    add(f"MCH-{leg} plane", a, c, f"MCH-{leg} reach", across=n, loose=True, **two)
    add(f"MCH-{top}", a, b, f"MCH-{leg} plane", across=n, **two)
    add(f"MCH-{low}", b, c, f"MCH-{top}", across=n, loose=True, **two)
    add(f"MCH-{paw}", c, d, f"MCH-{low}", across=flat, loose=True, **two)
    add(f"MCH-{toes}", d, e, f"MCH-{paw}", across=toe_axis, **two)
    bends = {}
    for name, before, after, p, q in bridges(leg, (a, b, c, d)):
        add(f"MCH-{name} start", p, None, "MCH-" + before, **two)
        add(f"MCH-{name} end", q, None, "MCH-" + after, **two)
        add("MCH-" + name, (p + q) / 2, q, "MCH-" + before, across=n, loose=True, **two)
        bends[after] = (name, (p + q) / 2, q, n)
    parts = (top, a, b, n), (low, b, c, n), (paw, c, d, flat), (toes, d, e, toe_axis)
    for name, p, q, x in (r for part in parts for r in (bends.get(part[0]), part) if r):
        add("DEF-" + name, p, q, holder, "Deform", across=x, **two)
        holder = "DEF-" + name


def curve_bones(add, label, ends, joints, first, last, holder):
    """Joints along a curve whose handles ride on two controls."""
    for k, owner in enumerate((first, first, last, last)):
        add(f"MCH-{label} {'ABCD'[k]}", ends[k], None, owner)
    for i, (p, q) in enumerate(pairwise(joints), 1):
        add(f"MCH-{label} {i}", p, q, "Root", across=(1, 0, 0))
        holder = add(f"DEF-{label} {i}", p, q, holder, "Deform", across=(1, 0, 0))
    return holder


def bones(rig, j):
    make = Builder(rig)
    add = make.add
    both = {"move": True, "turn": True}
    add("Root", (0, 0, 0), None, None, "Body", **both)
    add("Body", j["body"], None, "Root", "Body", **both)
    add("Hips", j["hips"], None, "Body", "Body", **both)
    add("Chest", j["spine"][-1], None, "Body", "Body", **both)
    add("Back", bezier(j["spine ends"], 0.5), None, "Body", "Body", move=True)
    add("DEF-Pelvis", j["hips"], None, "Root", "Deform")
    end = curve_bones(
        add, "Spine", j["spine ends"], j["spine"], "Hips", "Chest", "DEF-Pelvis"
    )
    add("DEF-Chest", j["spine"][-1], None, end, "Deform")

    add("Neck", j["neck"][0], None, "Chest", "Body", **both)
    add("MCH-Head rest", j["neck"][-1], None, "Neck")
    add("MCH-Head hold", j["neck"][-1], None, "Root")
    add("MCH-Head", j["neck"][-1], None, "Root")
    add("Head", j["neck"][-1], None, "MCH-Head", "Body", **both)
    end = curve_bones(
        add, "Neck", j["neck ends"], j["neck"], "Neck", "Head", "DEF-Chest"
    )
    add("DEF-Head", j["neck"][-1], None, end, "Deform")

    for leg in LEGS:
        leg_bones(add, leg, j)

    line = j["tail"]
    add("MCH-Tail rest", line[0], None, "Hips")
    add("MCH-Tail hold", line[0], None, "Root")
    add("MCH-Tail", line[0], None, "Hips")
    parent = add("Tail", line[0], line[1], "MCH-Tail", "Body", turn=True)
    holder = "DEF-Pelvis"
    for i, (p, q) in enumerate(pairwise(line), 1):
        add(f"MCH-Tail {i}", p, q, parent)
        parent = add(f"Tail {i}", p, q, f"MCH-Tail {i}", "Tail", turn=True)
        holder = add(f"DEF-Tail {i}", p, q, holder, "Deform")

    eye, gaze = j["eye"], j["gaze"]
    look = np.array([0, eye[1] - 300, eye[2]])
    add("Face", (0, j["neck"][-1][1] - 20, 560), None, "Head", "Face")
    add("MCH-Look rest", look, None, "Head")
    add("MCH-Look hold", look, None, "Root")
    add("MCH-Look", look, None, "Root")
    add("Look", look, None, "MCH-Look", "Face", move=True)
    add("Look aim", eye + gaze * 300, None, "Look", "Face", move=True, pair=True)
    aim = normalize(np.cross(gaze, [0, 0, 1.0])[None])[0]
    add("MCH-Eye", eye, eye + gaze * 40, "Head", across=aim, pair=True)
    add("DEF-Eye", eye, eye + gaze * 40, "DEF-Head", "Deform", across=aim, pair=True)
    inner, middle, outer = j["brow"]
    slide = {"move": True, "turn": (False, True, False), "pair": True}
    add("Brow", middle, None, "Head", "Face", **slide)
    for name, p in (("Brow inner", inner), ("Brow outer", outer)):
        add(name, p, None, "Brow", "Face", **slide)
        add("DEF-" + name, p, None, "DEF-Head", "Deform", pair=True)
    for name, p in (("Mouth", j["mouth"]), ("Whiskers", j["whiskers"])):
        add("MCH-" + name, p, None, "Head", pair=True)
        add(name, p, None, "MCH-" + name, "Face", pair=True, **both)
        add("DEF-" + name, p, None, "DEF-Head", "Deform", pair=True)
    a, b, c = j["ear"]
    ear = {"across": head.EAR_ACROSS, "pair": True}
    add("Ear", a, b, "Head", "Ears", turn=True, **ear)
    add("Ear tip", b, c, "Ear", "Ears", turn=True, **ear)
    add("DEF-Ear", a, b, "DEF-Head", "Deform", **ear)
    add("DEF-Ear tip", b, c, "DEF-Ear", "Deform", **ear)
    return make.channels


# Constraints and drivers


def constrain(rig, bone, kind, target, title, space="POSE", **values):
    con = rig.pose.bones[bone].constraints.new(kind)
    con.name = title
    if target:
        con.target, con.subtarget = rig, target
    if space and hasattr(con, "owner_space"):
        con.owner_space = space
        if hasattr(con, "target_space"):
            con.target_space = space
    for key, value in values.items():
        setattr(con, key, value)
    return con


def channel(driver, rig, name, bone, kind):
    """Read one local channel of a bone after its constraints."""
    var = driver.variables.new()
    var.name, var.type = name, "TRANSFORMS"
    target = var.targets[0]
    target.id, target.bone_target = rig, bone
    target.transform_type, target.transform_space = kind, "LOCAL_SPACE"
    return var


def follow_control(rig, name, source, title="Follow"):
    constrain(rig, name, "COPY_LOCATION", source, title + " place")
    constrain(rig, name, "COPY_ROTATION", source, title + " turn")


def switch(rig, name, rest, hold, owner, turn, place=None):
    """Ride on `rest`, or keep the direction or place of `hold`."""
    follow_control(rig, name, rest)
    for kind, key in (("COPY_ROTATION", turn), ("COPY_LOCATION", place)):
        if key:
            con = constrain(rig, name, kind, hold, key)
            drive(con, "influence", rig, "hold", {"hold": (owner, f'["{key}"]')})


def curve(rig, label, count, first, last, after):
    """Place joints on a cubic curve, share the twist and aim each at the next."""
    for i in range(1, count + 1):
        name, t = f"MCH-{label} {i}", (i - 1) / count
        blend = (i - 0.5) / count
        con = rig.pose.bones[name].constraints.new("ARMATURE")
        con.name, con.use_deform_preserve_volume = "Share twist", True
        for bone, weight in ((first, 1 - blend), (last, blend)):
            target = con.targets.new()
            target.target, target.subtarget, target.weight = rig, bone, weight
        share = [(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3]
        total = 0
        for k, part in enumerate(share):
            total += part
            if part > 0:
                constrain(rig, name, "COPY_LOCATION", f"MCH-{label} {'ABCD'[k]}",
                          "Curve " + "ABCD"[k], influence=part / total)  # fmt: skip
        ahead = f"MCH-{label} {i + 1}" if i < count else after
        constrain(
            rig, name, "DAMPED_TRACK", ahead, "Aim at next", None, track_axis="TRACK_Y"
        )
        follow_control(rig, f"DEF-{label} {i}", name)


def limit_lift(rig, leg, end, hip, ankle):
    """Ease a rising paw to a stop before its ankle reaches the hip or shoulder.

    An ankle that passed through the hip would turn the whole leg over at once.
    The ceiling is lowest under the hip and rises in front of it and behind it.
    A paw on the floor always stays on its control, however low the body is.
    """
    pose = rig.pose.bones
    near, stop = CLEAR[leg]
    ask, socket, foot = (
        f"MCH-{leg} {k}{end}" for k in ("ankle at", "socket at", "paw")
    )
    constrain(rig, ask, "COPY_LOCATION", f"MCH-{leg} ask{end}", "Measure ankle")
    constrain(rig, socket, "COPY_LOCATION", f"MCH-{leg} socket{end}", "Measure hip")
    control = f"{leg} paw{end}"
    bone = pose[foot]
    h, c = hip / UNIT, ankle / UNIT
    # The highest lift before the leg is crowded, then how much of the lift is too much.
    bone["Room"], bone["Over"] = 0.0, 0.0
    text = f"{h[2] - c[2] - near / UNIT:.6f}+hz-az+pz"
    text += f"+pow({c[1] - h[1]:.6f}+ay-hy,2)/{2 * near / UNIT:.6f}"
    driver = drive(bone, '["Room"]', rig, text, {})
    for name, of, axis in (("hz", socket, "Z"), ("hy", socket, "Y"), ("ay", ask, "Y"),
                           ("az", ask, "Z"), ("pz", control, "Z")):  # fmt: skip
        channel(driver, rig, name, of, "LOC_" + axis)
    read = {"room": (foot, '["Room"]')}
    driver = drive(bone, '["Over"]', rig, "max(0,pz-max(0,room))", read)
    channel(driver, rig, "pz", control, "LOC_Z")
    # A crowded paw may still rise a little, by less in a deep crouch.
    give = f"max({12 / UNIT},{(near - stop) / UNIT}+min(0,room))"
    text = f"-over+{give}*(1-exp(-over/{give}))"
    drive(bone, "location", rig, text, read | {"over": (foot, '["Over"]')}, 2)
    constrain(
        rig, foot, "COPY_LOCATION", control, "Follow place", "LOCAL", use_offset=True
    )
    constrain(rig, foot, "COPY_ROTATION", control, "Follow turn")


def solve_leg(rig, leg, j):
    """Two joints solved directly from the reach. See the note at the top."""
    top, low, paw, toes, pole = LEGS[leg]
    a, b, c, _, _ = j[leg]["chain"]
    upper, lower = np.linalg.norm(b - a), np.linalg.norm(c - b)
    rest, full = np.linalg.norm(c - a), upper + lower
    n = sideways(a, b, c)
    sign = float(np.sign(np.cross(c - a, b - a) @ n))
    hip = acos((upper**2 + rest**2 - lower**2) / (2 * upper * rest))
    knee = acos((upper**2 + lower**2 - rest**2) / (2 * upper * lower))
    fold = radians(FOLD)
    short = (upper**2 + lower**2 - 2 * upper * lower * np.cos(fold)) ** 0.5
    pose = rig.pose.bones
    for s, side in SIDES:
        end = "." + side
        goal, reach = f"MCH-{leg} goal{end}", f"MCH-{leg} reach{end}"
        control, roll = f"{leg} paw{end}", f"{leg} roll{end}"
        prop(pose[control], "Stretch", "Lengthen the leg to keep the paw in place", 1.0)
        limit_lift(rig, leg, end, a, c)
        # Heel, ball, then toe tips.
        roll_var = {"r": (roll, ".rotation_euler[0]")}
        limit = f"{radians(ROLL_LIMIT):.6f}"
        for part, text in (
            ("heel", "min(r,0)"),
            ("ball", f"clamp(r,0,{limit})"),
            ("tip", f"max(r-{limit},0)"),
        ):
            drive(
                pose[f"MCH-{leg} {part}{end}"], "rotation_euler", rig, text, roll_var, 0
            )
        if leg == "Front":
            scapula = pose["Scapula" + end]
            prop(
                scapula,
                "Follow",
                "Share of the arm swing that slides the shoulder",
                0.3,
            )
            constrain(rig, "MCH-Swing" + end, "DAMPED_TRACK", goal, "Watch the paw", None,
                      track_axis="TRACK_Y")  # fmt: skip
            driver = drive(
                pose["MCH-Scapula" + end], "rotation_euler", rig,
                "clamp(share*swing,-.7,.7)", {"share": (scapula.name, '["Follow"]')}, 0,
            )  # fmt: skip
            channel(driver, rig, "swing", "MCH-Swing" + end, "ROT_X")
            follow_control(rig, "DEF-Scapula" + end, scapula.name)
        gauge = constrain(rig, reach, "STRETCH_TO", goal, "Measure reach", None)
        gauge.rest_length, gauge.volume = rest / UNIT, "NO_VOLUME"
        gauge.keep_axis = "SWING_Y"
        # The distance the bent leg spans. Beyond either end the leg lengthens or
        # shortens instead.
        bone = pose[reach]
        bone["Span"] = rest
        text = f"{rest:.8f}*s if {(short + EASE) / rest:.8f}<s<{(full - EASE) / rest:.8f} else "
        text += f"{full:.8f}-{EASE}*exp(({full - EASE:.8f}-{rest:.8f}*s)/{EASE}) if s>1 else "
        text += f"{short:.8f}+{EASE}*exp(({rest:.8f}*s-{short + EASE:.8f})/{EASE})"
        driver = drive(bone, '["Span"]', rig, text, {})
        channel(driver, rig, "s", reach, "SCALE_Y")
        span = {"e": (reach, '["Span"]')}
        side_axis = (
            "TRACK_Z" if (np.cross(n, c - a) @ (b - a)) > 0 else "TRACK_NEGATIVE_Z"
        )
        constrain(rig, f"MCH-{leg} plane{end}", "LOCKED_TRACK", pole + end, "Bend toward",
                  None, track_axis=side_axis, lock_axis="LOCK_Y")  # fmt: skip
        first, second = pose[f"MCH-{top}{end}"], pose[f"MCH-{low}{end}"]
        drive(first, "rotation_euler", rig,
              f"{sign}*(acos(clamp(({upper**2 - lower**2:.6f}+e*e)/({2 * upper:.8f}*e),-1,1))"
              f"-{hip:.9f})", span, 0)  # fmt: skip
        drive(second, "rotation_euler", rig,
              f"{sign}*(acos(clamp(({upper**2 + lower**2:.6f}-e*e)/{2 * upper * lower:.8f},-1,1))"
              f"-{knee:.9f})", span, 0)  # fmt: skip
        longer = span | {"on": (control, '["Stretch"]')}
        for part in (first, second):
            driver = drive(part, "scale", rig, f"1+on*({rest:.8f}*s/e-1)", longer, 1)
            channel(driver, rig, "s", reach, "SCALE_Y")
        constrain(rig, f"MCH-{paw}{end}", "COPY_ROTATION", goal, "Hold the paw")
        constrain(rig, f"MCH-{toes}{end}", "COPY_ROTATION", toes + end, "Hold the toes")
        for name, *_ in BRIDGES[leg]:
            bridge = f"MCH-{name}{end}"
            for k, share in (("start", 1), ("end", 0.5)):
                constrain(rig, bridge, "COPY_LOCATION", f"MCH-{name} {k}{end}", "Middle, " + k,
                          influence=share)  # fmt: skip
            constrain(rig, bridge, "DAMPED_TRACK", f"MCH-{name} end{end}", "Span the bend", None,
                      track_axis="TRACK_Y")  # fmt: skip
        for part in (top, low, paw, toes, *(b[0] for b in BRIDGES[leg])):
            follow_control(rig, f"DEF-{part}{end}", f"MCH-{part}{end}")
        limit = pose[roll].constraints.new("LIMIT_ROTATION")
        limit.name, limit.owner_space, limit.use_limit_x = "Travel", "LOCAL", True
        limit.min_x, limit.max_x = radians(-35), radians(95)
        limit.use_transform_limit = True


def tail_controls(rig, j):
    pose = rig.pose.bones
    tail = pose["Tail"]
    prop(tail, "Straight", "0 keeps the sculpted curl, 1 streams straight back")
    prop(tail, "Curl", "Extra upward curl shared by all joints", 0, -2 * pi, 2 * pi)
    prop(tail, "Swing", "Sideways bend shared by all joints", 0, -2 * pi, 2 * pi)
    prop(tail, "Steady", "1 keeps its direction in the world when the body tips")
    switch(rig, "MCH-Tail", "MCH-Tail rest", "MCH-Tail hold", "Tail", "Steady")
    line = j["tail"]
    angles = [atan2(q[2] - p[2], q[1] - p[1]) for p, q in pairwise(line)]
    angles = np.unwrap([angles[0], *angles])
    for i, turn in enumerate(np.diff(angles), 1):
        bone = pose[f"MCH-Tail {i}"]
        # The base bends less than the middle, like a real tail.
        share = (
            0.5 / TAIL_JOINTS if i == 1 else (1 - 0.5 / TAIL_JOINTS) / (TAIL_JOINTS - 1)
        )
        read = {"line": ("Tail", '["Straight"]'), "curl": ("Tail", '["Curl"]')}
        drive(bone, "rotation_euler", rig, f"{share:.6f}*curl-line*{turn:.8f}", read, 0)
        drive(bone, "rotation_euler", rig, f"{share:.6f}*swing",
              {"swing": ("Tail", '["Swing"]')}, 2)  # fmt: skip
        follow_control(rig, f"DEF-Tail {i}", f"Tail {i}")


def face_controls(rig):
    pose = rig.pose.bones
    face, look = pose["Face"], pose["Look"]
    prop(face, "Blink", "Close both eyes. 0.45 is a sleepy half lid")
    for _, side in SIDES:
        prop(face, f"Blink.{side}", "Close just this eye")
    prop(face, "Squint", "Raise the lower lids")
    prop(face, "Smile", "Lift the corners of the mouth, or lower them", 0, -1, 1)
    prop(look, "Steady", "1 leaves the target in place when the head moves")
    switch(
        rig, "MCH-Look", "MCH-Look rest", "MCH-Look hold", "Look", "Steady", "Steady"
    )
    for s, side in SIDES:
        eye = "MCH-Eye." + side
        constrain(rig, eye, "DAMPED_TRACK", "Look aim." + side, "Look at", None,
                  track_axis="TRACK_Y")  # fmt: skip
        limit = rig.pose.bones[eye].constraints.new("LIMIT_ROTATION")
        limit.name, limit.owner_space = "Stay in the lids", "LOCAL"
        out, inward, tall = map(radians, GAZE_LIMIT)
        sides = (-inward, out) if s > 0 else (-out, inward)
        for axis, (least, most) in (("x", (-tall, tall)), ("y", (0, 0)), ("z", sides)):
            setattr(limit, "use_limit_" + axis, True)
            setattr(limit, "min_" + axis, least)
            setattr(limit, "max_" + axis, most)
        follow_control(rig, "DEF-Eye." + side, eye)
        for name in ("Brow inner", "Brow outer", "Mouth", "Whiskers", "Ear", "Ear tip"):
            follow_control(rig, f"DEF-{name}.{side}", f"{name}.{side}")
        # Folded further than this, the thin tip dents and its rim turns wavy.
        limit = pose["Ear tip." + side].constraints.new("LIMIT_ROTATION")
        limit.name, limit.owner_space, limit.use_limit_x = "Travel", "LOCAL", True
        limit.min_x, limit.max_x = radians(-20), radians(40)
        limit.use_transform_limit = True
        smile = {"smile": ("Face", '["Smile"]')}
        # Units the mouth corner and whisker pad travel: out, back and up.
        for name, travel in (("Mouth", (3.5, 4.0, 6.0)), ("Whiskers", (1.0, 0.8, 1.6))):
            for axis, far in enumerate(np.array(travel) * [s, 1, 1] / UNIT):
                drive(
                    pose[f"MCH-{name}.{side}"],
                    "location",
                    rig,
                    f"smile*{far:.7f}",
                    smile,
                    axis,
                )
        drive(
            pose[f"MCH-Whiskers.{side}"],
            "rotation_euler",
            rig,
            f"smile*{-0.10 * s}",
            smile,
            1,
        )


def skeleton(j):
    """Build the armature with its controls. Returns the rig object."""
    data = bpy.data.armatures.new(RIG)
    rig = bpy.data.objects.new(RIG, data)
    bpy.data.collections[ACTOR].objects.link(rig)
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    rig.show_in_front, data.display_type = True, "STICK"
    for label in GROUPS:
        data.collections.new(label)
    bpy.ops.object.mode_set(mode="EDIT")
    channels = bones(rig, j)
    bpy.ops.object.mode_set(mode="POSE")
    pose = rig.pose.bones
    for name, (move, turn) in channels.items():
        pb = pose[name]
        pb.rotation_mode = "XYZ"
        pb.lock_location = tuple(not x for x in triple(move))
        pb.lock_rotation = tuple(not x for x in triple(turn))
        pb.lock_scale = (True, True, True)
        pb.bone.hide_select = name.startswith(("DEF-", "MCH-"))
    follow_control(rig, "DEF-Pelvis", "Hips")
    follow_control(rig, "DEF-Chest", "Chest")
    follow_control(rig, "DEF-Head", "Head")
    prop(pose["Chest"], "Breath", "Fill the ribs", 0, -1, 1)
    prop(
        pose["Head"],
        "Steady",
        "0 turns with the neck, 1 keeps its direction in the world",
    )
    prop(pose["Head"], "Float", "1 also keeps its place while the body moves")
    switch(rig, "MCH-Head", "MCH-Head rest", "MCH-Head hold", "Head", "Steady", "Float")
    for name in ("MCH-Spine B", "MCH-Spine C"):
        constrain(rig, name, "COPY_LOCATION", "Back", "Arch", "LOCAL", use_offset=True)
    curve(rig, "Spine", SPINE_JOINTS, "Hips", "Chest", "Chest")
    curve(rig, "Neck", NECK_JOINTS, "Neck", "Head", "Head")
    for leg in LEGS:
        solve_leg(rig, leg, j)
    tail_controls(rig, j)
    face_controls(rig)
    for label in ("Deform", "Mechanism"):
        data.collections[label].is_visible = False
    bpy.ops.pose.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    return rig


# Skin weights


class Weights:
    """A share per joint for every point. `mix` hands a part over to a joint."""

    def __init__(self, count, names):
        self.names = list(names)
        self.w = np.zeros((count, len(self.names)))

    def mix(self, name, amount):
        amount = np.broadcast_to(np.asarray(amount, float), len(self.w))
        self.w *= (1 - amount)[:, None]
        self.w[:, self.names.index(name)] += amount


def deform_names(rig):
    return [b.name for b in rig.data.bones if b.use_deform]


def across_joint(p, before, at, after, reach):
    """0 to 1 through a joint, measured across the plane that halves its bend."""
    n = normalize((at - before)[None]) + normalize((after - at)[None])
    return fade(-reach, reach, (p - at) @ normalize(n)[0])


def torso_weights(out, p, j):
    y, z = p[:, 1], p[:, 2]
    out.mix("DEF-Pelvis", 1)
    line = np.array(j["spine"])
    names = [f"DEF-Spine {i}" for i in range(1, SPINE_JOINTS + 1)] + ["DEF-Chest"]
    for name, at in zip(names, line):
        # Wide, overlapping steps let the belly and back curve evenly.
        out.mix(name, fade(at[1] + 25, at[1] - 25, y))
    # From the neck root to the skull, measured along a tilted band.
    low = np.interp(y, (-180, -120, -60, -20), (242, 262, 292, 330))
    high = np.interp(y, (-200, -160, -110, -50), (328, 336, 342, 344))
    v = (z - low) / (high - low)
    front = fade(-6, -40, y)
    for name, a, b in (
        ("Neck 1", -0.4, 0.45),
        ("Neck 2", 0.0, 0.75),
        ("Neck 3", 0.3, 1.0),
    ):
        out.mix("DEF-" + name, fade(a, b, v) * front)
    out.mix("DEF-Head", fade(0.6, 1.2, v) * front)


def limb_mask(p, q, leg):
    """How much of each point belongs to the leg on her left, before smoothing."""
    x, y, z = p.T
    outer = fade(16, 62, x)
    trunk = body.part(q, "trunk")
    if leg == "Front":
        c, size = np.array(body.SHOULDER[0]), 52
        top, low = 186 + 56 * outer, 146 + 18 * outer
        half, tag = fade(0, -20, y), "front"
        inside = fade(1.35, 0.75, np.abs(y - c[1] + 6) / size)
    else:
        c, size = np.array(body.HAUNCH[0]), 62
        top, low = 196 + 68 * outer, 150 + 22 * outer
        half, tag = fade(4, 26, y), "hind"
        inside = fade(1.3, 0.75, np.abs(y - c[1]) / size)
    limb = fade(7, -7, body.part(q, tag) - trunk)
    share = fade(top, low, z) * np.maximum(inside, fade(178, 156, z))
    share = np.maximum(
        share * np.maximum(limb, outer), limb * fade(low + 6, low - 8, z)
    )
    # Between the paws there is a clear gap, so only the trunk needs an easy middle.
    own = np.maximum(fade(-3, 9, x), np.where(x > 0, fade(140, 110, z), 0))
    return share * half * own


def leg_weights(out, p, side, leg, j):
    """Hand the leg over joint by joint, from the shoulder or hip to the toes."""
    q = body.left(p)
    top, low, paw, toes, _ = LEGS[leg]
    a, b, c, d, _ = j[leg]["chain"]
    if leg == "Front":
        c0 = np.array(body.SHOULDER[0]) + [2, 8, 22]
        gap = np.linalg.norm((p - c0) / [44, 58, 66], axis=1)
        out.mix(
            "DEF-Scapula." + side, 0.85 * fade(1.1, 0.25, gap) * fade(6, 34, p[:, 0])
        )
    share = limb_mask(p, q, leg)
    (_, _, _, b1, b2), (_, _, _, c1, c2) = bridges(leg, (a, b, c, d))
    bend = across_joint(p, a, b1, b2, 25)
    past = np.minimum(bend, across_joint(p, b1, b2, c1, 25))
    heel = np.minimum(past, across_joint(p, b2, c1, c2, 28))
    ankle = np.minimum(heel, across_joint(p, c1, c2, d, 28))
    # The sole stays flat. Above it a wide band lets the heel squash in a roll.
    ankle = np.maximum(ankle, fade(52, 19, p[:, 2]))
    # The toes hinge along a curved line, further back for the outer toe.
    arch = np.array(
        [
            [*c, *r]
            for c, r, _ in (body.FRONT_TOES if leg == "Front" else body.HIND_TOES)
        ]
    )
    line = np.interp(p[:, 0], arch[:, 0], arch[:, 1] + 0.45 * arch[:, 4])
    knuckle = fade(line + 19, line - 15, p[:, 1] - 0.25 * (p[:, 2] - d[2]))
    knuckle = knuckle * fade(66, 48, p[:, 2])
    bend, past, heel = (np.maximum(q, ankle) for q in (bend, past, heel))
    (knee, *_), (hock, *_) = BRIDGES[leg]
    parts = {top: 1 - bend, knee: bend - past, low: past - heel, hock: heel - ankle}
    parts |= {paw: ankle * (1 - knuckle), toes: ankle * knuckle}
    out.w *= (1 - share)[:, None]
    for name, part in parts.items():
        out.w[:, out.names.index(f"DEF-{name}.{side}")] += share * part


def tail_weights(out, p, j):
    q = body.left(p)
    share = np.zeros(len(p))
    near = p[:, 1] > 60
    share[near] = body.zones(q[near])["tail"]
    rows = (*body.BRUSH[:-1], *body.CURL[1:])
    where = body.closest(q * [0, 1, 1], rows)
    total = body.spline(rows)[0][-1]
    step = total / TAIL_JOINTS
    fold = Weights(len(p), out.names)
    fold.mix("DEF-Tail 1", 1)
    for i in range(2, TAIL_JOINTS + 1):
        at = step * (i - 1)
        fold.mix(f"DEF-Tail {i}", fade(at - 1.15 * step, at + 1.15 * step, where))
    share = share * fade(-0.2 * step, 0.75 * step, where)
    out.w = out.w * (1 - share)[:, None] + fold.w * share[:, None]


def face_shares(p, j):
    """Shares of the brows, mouth corners and whisker pads on her left."""
    q = np.asarray(p, float)
    near = (q[:, 0] > -12) & (q[:, 1] < -140) & (q[:, 2] > 320) & (q[:, 2] < 480)
    out = {
        k: np.zeros(len(q)) for k in ("Brow inner", "Brow outer", "Mouth", "Whiskers")
    }
    if not near.any():
        return out
    r = q[near]
    line = np.linspace(0, 1, 24)[:, None]
    a, m, b = j["brow"]
    line = np.where(line < 0.5, a + (m - a) * 2 * line, m + (b - m) * (2 * line - 1))
    gap = np.min(np.linalg.norm(r[:, None] - line[None], axis=2), axis=1)
    # Keep the rim of the eye still.
    folded = r * np.where(r[:, :1] < 0, FLIP, 1.0)
    clear = fade(6, 20, head.past_lids(folded))
    brow = fade(22, 7, gap) * clear
    split = fade(a[0] + 8, b[0] - 8, r[:, 0])
    out["Brow inner"][near], out["Brow outer"][near] = brow * (1 - split), brow * split
    mouth = np.linalg.norm((r - j["mouth"]) / [1.15, 1.3, 1], axis=1)
    pad = np.linalg.norm((r - j["whiskers"]) / [1, 1.4, 1], axis=1)
    # The nose is one stiff piece, so the skin around it stays with the head.
    soft = fade(0, 7, head.nose_field(folded))
    clear, whisker = clear * soft, fade(19, 10, pad) * soft
    out["Mouth"][near] = (
        fade(36, 4, mouth) * clear * (1 - whisker) * fade(2, 16, r[:, 0])
    )
    out["Whiskers"][near] = whisker * fade(2, 12, r[:, 0])
    return out


def face_weights(out, p, j):
    for s, side in SIDES:
        for name, share in face_shares(p * [s, 1, 1], j).items():
            out.mix(f"DEF-{name}.{side}", share)


def neighbors(count, edges):
    """Every edge in both directions, sorted by where it starts."""
    both = np.concatenate([edges, edges[:, ::-1]])
    both = both[np.argsort(both[:, 0], kind="stable")]
    first = np.searchsorted(both[:, 0], np.arange(count))
    return both[:, 1], first, np.bincount(both[:, 0], minlength=count)


def smooth(w, edges, strength, steps):
    """Spread shares over the surface. `strength` 0 leaves a point alone."""
    live = np.flatnonzero(w.any(axis=0))
    other, first, count = neighbors(len(w), edges)
    q = w[:, live].astype(np.float32)
    strength = strength[:, None].astype(np.float32)
    for _ in range(steps):
        mean = np.add.reduceat(q[other], first, axis=0) / count[:, None]
        q += strength * (mean - q)
    w[:, live] = q


def trim(w):
    """Keep the strongest joints. Shrinking by the next one keeps this smooth."""
    after = -np.partition(-w, JOINTS, axis=1)[:, JOINTS : JOINTS + 1]
    w = np.maximum(w - np.maximum(after, 1e-4), 0)
    return w / w.sum(axis=1, keepdims=True)


def skin_weights(rig, obj, j):
    p = points_of(obj)
    out = Weights(len(p), deform_names(rig))
    torso_weights(out, p, j)
    for s, side in SIDES:
        for leg in LEGS:
            leg_weights(out, p * [s, 1, 1], side, leg, j)
    tail_weights(out, p, j)
    label = np.empty(len(p), np.int32)
    obj.data.attributes["Region"].data.foreach_get("value", label)
    # Locks, muzzle and cheeks hang over the neck and stay with the skull.
    skull = (label >= 11).astype(float)
    out.mix("DEF-Head", skull)
    edges = np.empty(len(obj.data.edges) * 2, np.int32)
    obj.data.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    z = p[:, 2]
    body_part = fade(56, 130, z) * fade(
        0.995, 0.9, out.w[:, out.names.index("DEF-Head")]
    )
    smooth(out.w, edges, 0.8 * body_part, 130)
    calm = np.maximum(fade(20, 40, z) * 0.6, 0.15)
    smooth(out.w, edges, calm * (1 - skull), 8)
    face_weights(out, p, j)
    out.w = trim(out.w)
    return out


def assign(rig, obj, names, w):
    """Write weights and add the armature modifier."""
    obj.parent = rig
    data = obj.data
    for k in np.flatnonzero((w > 0).any(axis=0)):
        group = obj.vertex_groups.new(name=names[k])
        rows = np.flatnonzero(w[:, k] > 0)
        values = np.round(w[rows, k], 6)
        # One call per distinct share keeps this quick for rigid parts.
        if np.ptp(values) < 1e-9:
            group.add(rows.tolist(), float(values[0]), "REPLACE")
        else:
            for i, v in zip(rows.tolist(), values.tolist()):
                group.add([i], v, "REPLACE")
    mod = obj.modifiers.new("Skin | Luna", "ARMATURE")
    mod.object = rig
    # Plain skinning kept the belly, tail and shoulders smoother than Preserve
    # Volume, and it is what Unity will use.
    mod.use_deform_preserve_volume = False
    data.update()


def nearest_weights(p, tree, tris, points, w):
    """Shares at the nearest place on the skin, for parts that lie on it."""
    out = np.empty((len(p), w.shape[1]))
    for i, q in enumerate(p.tolist()):
        hit, _, k, _ = tree.find_nearest(q)
        a, b, c = points[tris[k]]
        m = np.column_stack((b - a, c - a))
        uv = np.linalg.lstsq(m, np.array(hit) - a, rcond=None)[0]
        bary = np.clip([1 - uv.sum(), *uv], 0, 1)
        out[i] = bary / bary.sum() @ w[tris[k]]
    return out


def ear_weights(out, p, side, j):
    """The foot of the ear stays in the skull and the rest bends in two steps."""
    base, middle, tip = j["ear"]
    along = normalize((tip - base)[None])[0]
    t = (p * [1 if side == "L" else -1, 1, 1] - base) @ along
    half = (middle - base) @ along
    out.mix("DEF-Head", 1)
    out.mix("DEF-Ear." + side, fade(j["ear foot"], j["ear foot"] + 46, t))
    out.mix("DEF-Ear tip." + side, fade(0.45 * half, 1.55 * half, t))


def split_whiskers():
    """One hair object per side, so each can ride its own whisker pad."""
    hair = bpy.data.objects.get("Whiskers")
    if hair is None:
        return []
    host = hair.matrix_world.copy()
    made = []
    for s, side in SIDES:
        twin = hair if side == "R" else hair.copy()
        if side == "L":
            twin.data = hair.data.copy()
            for group in hair.users_collection:
                group.objects.link(twin)
        first = [c.points[0].position.x * s > 0 for c in twin.data.curves]
        twin.data.remove_curves(indices=[i for i, keep in enumerate(first) if not keep])
        twin.name = twin.data.name = "Whiskers." + side
        twin.parent, twin.matrix_world = None, host
        made.append((twin, side))
    return made


def ride(rig, obj, bone):
    """Parent to a bone without moving. Used where vertex weights cannot go."""
    b = rig.data.bones[bone]
    world = obj.matrix_world.copy()
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", bone
    tail = b.matrix_local @ Matrix.Translation((0, b.length, 0))
    obj.matrix_parent_inverse = tail.inverted()
    obj.matrix_basis = world


def bind(rig, j):
    """Attach every part of the sculpt to the deform bones. Returns the skin's shares."""
    actor = bpy.data.collections[ACTOR]
    skin = bpy.data.objects[SKIN]
    out = skin_weights(rig, skin, j)
    points, names = points_of(skin), out.names
    skin.data.calc_loop_triangles()
    tris = np.empty(len(skin.data.loop_triangles) * 3, np.int32)
    skin.data.loop_triangles.foreach_get("vertices", tris)
    tris = tris.reshape(-1, 3)
    tree = BVHTree.FromPolygons(points.tolist(), tris.tolist(), all_triangles=True)
    whiskers = split_whiskers()
    for obj in sorted(actor.all_objects, key=lambda o: o.name):
        if obj.type != "MESH":
            continue
        name, side = obj.name, obj.name[-1]
        p = points_of(obj)
        part = Weights(len(p), names)
        if obj is skin:
            part = out
        elif name.startswith(("Pad", "Claw", "Follicle")):
            # Rigid pieces with the average share of the skin around them.
            near = nearest_weights(
                p[:: max(1, len(p) // 200)], tree, tris, points, out.w
            )
            part.w[:] = trim(near.mean(axis=0)[None])
        elif name.startswith("Ear"):
            ear_weights(part, p, side, j)
        elif name.startswith(("Sclera", "Iris", "Cornea", "Catchlight")):
            part.mix("DEF-Eye." + side, 1)
        elif name.startswith(("Smile", "Brow")):
            part.w = trim(nearest_weights(p, tree, tris, points, out.w))
        else:
            part.mix("DEF-Head", 1)
        assign(rig, obj, names, part.w)
    for hair, side in whiskers:
        ride(rig, hair, "DEF-Whiskers." + side)
    bpy.context.view_layer.update()
    return out


# Lids and breath


def shape(rig, obj, name, points, text, variables):
    """A driven shape. `points` are in units. Returns its driver."""
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    key = obj.shape_key_add(name=name, from_mix=False)
    co = (points / UNIT - np.array(obj.location)).astype(np.float32)
    key.points.foreach_set("co", co.ravel())
    return drive(key, "value", rig, text, variables)


def cornea(points, sideways=0.0, heights=(0,)):
    """Radius of the clear dome over the iris under lid points on her left side.

    `sideways` is a turn of the eye toward her left in degrees. The highest dome
    over all `heights` of gaze counts.
    """
    ray = normalize(points - head.EYE_CENTER)
    out = np.zeros(len(points))
    for up in heights:
        turn = Matrix.Rotation(radians(sideways), 3, "Z") @ Matrix.Rotation(
            radians(-up), 3, "X"
        )
        axis = np.array(turn) @ head.gaze_axis()
        out = np.maximum(out, head.dome(np.arccos(np.clip(ray @ axis, -1, 1))))
    return out


def all_heights():
    return np.linspace(-1, 1, 7) * GAZE_LIMIT[2]


def ride_over(points, sideways):
    """Lift lid points clear of the cornea when the eye turns sideways."""
    lift = np.maximum(cornea(points, sideways, all_heights()) - cornea(points), 0)
    return points + normalize(points - head.EYE_CENTER) * lift[:, None]


def lid_travel(s, upper):
    """How far each edge moves to a full blink, and where the edge starts."""
    top, low = head.lid_edge(s), head.lid_edge(s, False)
    inside = np.clip(1 - np.asarray(s) ** 2, 0, 1)
    meet = low + 0.12 * (top - low)
    # The upper lid laps a little over the lower one, so no slit is left.
    lap = 2.0 / head.EYE_RADIUS * np.minimum(1, 3 * inside)
    edge = np.where(upper, top, low)
    return np.where(inside > 0, np.where(upper, meet - lap, meet) - edge, 0), edge


def lid_ride(points, kind):
    """Which lid each point on her left side belongs to, and how far it travels.

    `luna_head.close_lids` stretches the whole lid evenly, which turns the dark
    rim into a thick band. Here the rim moves with the nearest place on the edge
    and only the lid behind it stretches.
    """
    r, s, e = head.eye_angles(points)
    if kind == "Lid rim":
        at = np.sin(np.linspace(-1, 1, 241) * pi / 2)
        ray = normalize(points - head.EYE_CENTER)
        near = []
        for upper in (True, False):
            edge = head.eye_points(at, head.lid_edge(at, upper), np.ones(len(at)))
            near.append(ray @ (edge - head.EYE_CENTER).T)
        upper = near[0].max(axis=1) > near[1].max(axis=1)
        index = np.where(upper, near[0].argmax(axis=1), near[1].argmax(axis=1))
        travel = lid_travel(at[index], upper)[0]
        ride, across = np.ones(len(points)), at[index]
    else:
        upper = np.full(len(points), kind == "Upper lid")
        travel, edge = lid_travel(s, upper)
        way = np.where(upper, 1, -1)
        room = head.LID_END - way * edge
        ride = (room - way * (e - edge)) / (room - MARGIN / head.EYE_RADIUS)
        ride, across = np.clip(ride, 0, 1), s
    swell = np.clip(1 - across**2, 0, 1) * ride * (r > head.EYE_RADIUS + 1.5)
    return upper, travel * ride, swell


def shut_lids(points, amount, travel, swell, spread):
    """Slide lid points along the ball, lifted clear of the cornea.

    `spread` widens the lid past both corners, where the rim leaves a gap. The
    outer half closes first, because an even drop makes half lids look angry.
    """
    r, s, e = head.eye_angles(points)
    early = amount + LID_SLANT * amount * (1 - amount) * np.clip(s, -1, 1)
    s = s + spread * min(1, 3 * amount) * np.sign(s) * fade(0.7, 1.05, np.abs(s))
    moved = head.eye_points(s, e + early * travel, r)
    # Behind the open edge the lid lies flat, or it would push out through the coat.
    swell = swell * fade(2, -7, head.past_lids(moved))
    lift = np.maximum(cornea(moved, 0, all_heights()) - cornea(points), 0)
    lift = np.maximum(lift * min(1, 6 * amount), 2.1 * min(1, 1.6 * amount) * swell)
    return head.eye_points(s, e + early * travel, r + lift)


def lids(rig):
    """Slide the lids over the ball. Straight blends would cut through it."""
    for s, side in SIDES:
        flip = np.array([s, 1, 1])
        shut = {"both": ("Face", '["Blink"]'), "one": ("Face", f'["Blink.{side}"]')}
        for name in ("Upper lid", "Lower lid", "Lid rim", "Tear line"):
            obj = bpy.data.objects[f"{name}.{side}"]
            rest = points_of(obj) * flip
            upper, travel, swell = lid_ride(rest, name)
            spread = 0.2 if name in ("Upper lid", "Lower lid") else 0
            steps = np.linspace(0, 1, LID_STEPS + 1)
            for k, amount in enumerate(steps[1:], 1):
                text = f"max(0,1-abs({LID_STEPS}*min(1,both+one)-{k}))"
                shape(
                    rig,
                    obj,
                    f"Close {k}",
                    shut_lids(rest, amount, travel, swell, spread) * flip,
                    text,
                    shut,
                )
            for label, turn in (("out", GAZE_LIMIT[0]), ("in", -GAZE_LIMIT[1])):
                text = f"clamp({s}*turn/{radians(turn):.6f},0,1)"
                driver = shape(
                    rig, obj, "Look " + label, ride_over(rest, turn) * flip, text, {}
                )
                channel(driver, rig, "turn", "MCH-Eye." + side, "ROT_Z")
            if name != "Upper lid":
                # The lower edge rises a quarter of the opening, less in a blink.
                r, across, up = head.eye_angles(rest)
                raised = head.eye_points(across, up + 2.2 * travel * ~upper, r)
                shape(rig, obj, "Squint", raised * flip, "sly*max(0,1-both-one)",
                      shut | {"sly": ("Face", '["Squint"]')})  # fmt: skip
        spark = bpy.data.objects["Catchlight." + side]
        p = points_of(spark)
        sunk = p + normalize(head.EYE_CENTER * flip - p) * 6
        shape(rig, spark, "Hide", sunk, "smoothstep(.36,.5,both+one)", shut)


def sockets(rig, skin):
    """Clear the coat out of the eye sockets once an eye turns or closes.

    The sculpted socket narrows inside the ball, where a level gaze hides it.
    The iris is a shallow cup, so when it turns, the socket wall would show in
    front of it. This shape carries the wall back under the lids, still unseen.
    """
    p = points_of(skin)
    q = p * np.where(p[:, :1] < 0, FLIP, 1.0)
    ray = q - head.EYE_CENTER
    r = np.linalg.norm(ray, axis=1)
    at = np.flatnonzero(r < SOCKET[1])
    # Straight out from the lids, along the ball.
    ray = ray[at] / r[at, None]
    ball = head.EYE_CENTER + ray * head.EYE_RADIUS
    past = head.past_lids(ball)
    out = (
        np.stack([head.past_lids(ball + e) for e in np.eye(3) * 0.4], 1) - past[:, None]
    )
    out = normalize(out - ray * np.sum(out * ray, axis=1, keepdims=True))
    share = fade(SOCKET[1], SOCKET[0], r[at])
    wide = share * SOCKET_ROOM / head.EYE_RADIUS * fade(-10, -1, past)
    turned = ray * np.cos(wide)[:, None] + out * np.sin(wide)[:, None]
    deep = np.where(r[at] < SOCKET[0], r[at] - 5 * share, r[at])
    moved = p.copy()
    moved[at] = (head.EYE_CENTER + turned * deep[:, None]) * np.where(
        p[at, :1] < 0, FLIP, 1.0
    )
    shut = {name: ("Face", f'["{key}"]') for name, key in
            (("b", "Blink"), ("l", "Blink.L"), ("r", "Blink.R"))}  # fmt: skip
    closed = "4*(b+max(l,r))"
    text = f"min(1,{closed}+9*(max(abs(lx),abs(rx))+max(abs(lz),abs(rz))))"
    drivers = [shape(rig, skin, "Look", moved, text, shut)]
    for s, side in SIDES:
        # The white is flat behind its equator. Round it, or a turn bares the socket.
        white = bpy.data.objects[f"Sclera.{side}"]
        center = head.EYE_CENTER * [s, 1, 1]
        ray = points_of(white) - center
        r = np.linalg.norm(ray, axis=1)
        back = ray[:, 1] / r
        size = r + (head.EYE_RADIUS - r) * fade(-0.02, 0, back) * fade(0.75, 0.6, back)
        drivers.append(
            shape(
                rig,
                white,
                "Look",
                center + ray / r[:, None] * size[:, None],
                text,
                shut,
            )
        )
    for driver in drivers:
        for _, side in SIDES:
            for axis in "XZ":
                channel(
                    driver,
                    rig,
                    side.lower() + axis.lower(),
                    "MCH-Eye." + side,
                    "ROT_" + axis,
                )
    # Below the eye the coat ends almost level with the lower lid, which would show
    # as a ragged line. Slope it down under the lid instead, so the two melt together.
    at = np.flatnonzero((r > SOCKET[1]) & (r < 60))
    _, across, up = head.eye_angles(q[at])
    middle = (head.lid_edge(across) + head.lid_edge(across, False)) / 2
    sink = (
        (SOCKET[1] - r[at])
        * fade(9, 1, head.past_lids(q[at]))
        * fade(0.05, -0.15, up - middle)
    )
    # The bridge of the nose rises from the inner corner and must stay.
    sink *= fade(47, 44, r[at]) * fade(-0.8, -0.35, across)
    sunk = p.copy()
    sunk[at] += normalize(q[at] - head.EYE_CENTER) * (
        sink[:, None] * np.where(p[at, :1] < 0, FLIP, 1.0)
    )
    shape(rig, skin, "Blink", sunk, f"min(1,{closed})", shut)


def match_lids(skin):
    """Give the lids the surface and color of the coat around them.

    With their own sheen, closed lids read as pale patches on the face.
    """
    coat = skin.data.materials[0].node_tree.nodes["Principled BSDF"]
    p = points_of(skin)
    tone = np.empty(len(p) * 4, np.float32)
    skin.data.color_attributes["Shade"].data.foreach_get("color", tone)
    tone = tone.reshape(-1, 4)
    for s, side in SIDES:
        q = p * [s, 1, 1]
        r = np.linalg.norm(q - head.EYE_CENTER, axis=1)
        near = np.flatnonzero((r > head.EYE_RADIUS + 3) & (r < 62))
        past = head.past_lids(q[near])
        near = near[(past > 4) & (past < 14)]
        around = normalize(q[near] - head.EYE_CENTER)
        for name in ("Upper lid", "Lower lid"):
            obj = bpy.data.objects[f"{name}.{side}"]
            ray = normalize(points_of(obj) * [s, 1, 1] - head.EYE_CENTER)
            weight = np.exp(40 * (ray @ around.T - 1))
            color = weight @ tone[near] / weight.sum(axis=1, keepdims=True)
            layer = obj.data.color_attributes["Shade"].data
            old = np.empty(len(ray) * 4, np.float32)
            layer.foreach_get("color", old)
            old = old.reshape(-1, 4)
            # Keep the dark edge under the rim.
            dark, light = old[old.sum(1).argmin()], old[old.sum(1).argmax()]
            pale = ((old - dark)[:, :3].sum(1) / (light - dark)[:3].sum())[:, None]
            layer.foreach_set(
                "color", (dark + (color - dark) * pale).astype(np.float32).ravel()
            )
            for slot in obj.data.materials:
                shader = slot.node_tree.nodes["Principled BSDF"]
                for key in ("Roughness", "Specular IOR Level", "Subsurface Weight"):
                    shader.inputs[key].default_value = coat.inputs[key].default_value


def breath(rig, skin):
    """Ribs swell outward with the chest and settle toward the waist and neck."""
    p = points_of(skin)
    n = np.empty(len(p) * 3, np.float32)
    skin.data.attributes["Field normal"].data.foreach_get("vector", n)
    n = n.reshape(-1, 3)
    c = np.array([0, -52, 236])
    ribs = fade(1, 0.15, np.linalg.norm((p - c) / [110, 105, 92], axis=1))
    ribs *= fade(150, 185, p[:, 2])
    size = np.array([4.0, 3.0, 3.0])
    shape(
        rig,
        skin,
        "Breath",
        p + n * size * ribs[:, None],
        "air",
        {"air": ("Chest", '["Breath"]')},
    )


FOLDED = {
    # A well folded leg, to measure the crease in: move in units, turn in degrees.
    "Front": {"move": (0, 0, 90), "turn": (45, 0, 0)},
    "Hind": {"move": (0, 40, 90), "turn": (45, 0, 0)},
}


# Share of that fold at which the change begins. A half bent elbow keeps its shape.
CREASE_START = {"Front": 0.4, "Hind": 0.1}


def creases(rig, skin, share):
    """Fill the sharp slot behind a folded knee and inside a folded elbow.

    Plain skinning packs the skin there into almost nothing. This relaxes the
    crowded skin in a folded pose, carries the change back to the neutral pose
    and brings it in with the angle of the joint. `share` holds the skin weights.
    """
    rest = points_of(skin)
    edges = np.empty(len(skin.data.edges) * 2, np.int32)
    skin.data.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    long = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
    graph = bpy.context.evaluated_depsgraph_get()
    made = []
    for leg, settings in FOLDED.items():
        apply(rig, {f"{leg} paw.{side}": settings for _, side in SIDES})
        folded = points_of(skin.evaluated_get(graph))
        turn = np.zeros((len(rest), 3, 3))
        for k in np.flatnonzero((share.w > 0).any(axis=0)):
            pb = rig.pose.bones[share.names[k]]
            m = np.array(pb.matrix @ pb.bone.matrix_local.inverted())[:3, :3]
            turn += share.w[:, k, None, None] * m
        size = np.linalg.norm(folded[edges[:, 0]] - folded[edges[:, 1]], axis=1) / long
        crowd = np.ones(len(rest))
        for end in edges.T:
            np.minimum.at(crowd, end, size)
        limbs = fade(35, 60, rest[:, 2]) * fade(250, 225, rest[:, 2])
        # Only the inner side of the bend. The groin and armpit fold on their own.
        limbs *= (
            fade(62, 88, rest[:, 1]) if leg == "Hind" else fade(-72, -92, rest[:, 1])
        )
        crowd = fade(0.87, 0.42, crowd)[:, None] * limbs[:, None]
        smooth(crowd, edges, np.ones(len(rest)), 24)
        soft = folded.copy()
        smooth(soft, edges, np.clip(1.6 * crowd[:, 0], 0, 0.9), 140)
        move = np.linalg.solve(turn, (soft - folded)[:, :, None])[:, :, 0]
        for s, side in SIDES:
            own = fade(-4, 4, rest[:, 0] * s)[:, None]
            low = f"MCH-{LEGS[leg][1]}.{side}"
            bend = rig.pose.bones[low].rotation_euler.x
            made.append(
                (
                    f"{leg} crease.{side}",
                    rest + move * own,
                    low,
                    bend,
                    CREASE_START[leg],
                )
            )
    reset(rig)
    refresh(rig)
    for name, points, low, bend, start in made:
        text = f"clamp((bend/{bend:.6f}-{start})/{1 - start},0,1.2)"
        driver = shape(rig, skin, name, points, text, {})
        channel(driver, rig, "bend", low, "ROT_X")


# A front paw reaching forward, its wrist folded nearly straight.
REACHING = {"move": (0, -110, 95), "turn": (38, 0, 0)}
WRIST_START = 0.5  # Share of that fold before the heel gives way.
# Lying on her forearms she folds it further. The Run and Idle stay below 43 degrees.
LYING = {"move": (0, -110, 95), "turn": (46, 0, 0)}
LYING_FROM, LYING_FULL = 43.0, 49.0


def heels(rig, skin, share):
    """Tuck the heel of a front paw into the wrist as the paw folds down.

    The heel stands out behind the leg. Turned in line with the leg, plain
    skinning leaves it sticking out as a thorn. This evens the skin there in a
    reaching pose, the same way as `creases`. The sole keeps its shape until she
    lies on her forearms. Then the back of the sole tucks in as well and takes the
    main pad with it, or it would be the next thorn.
    """
    rest = points_of(skin)
    edges = np.empty(len(skin.data.edges) * 2, np.int32)
    skin.data.edges.foreach_get("vertices", edges)
    edges = edges.reshape(-1, 2)
    y, z = rest[:, 1], rest[:, 2]
    heel = fade(-118, -98, y) * fade(-20, -40, y) * fade(90, 66, z)
    reaching = f"clamp((bend/{{bend:.6f}}-{WRIST_START})/{1 - WRIST_START},0,1.1)"
    lying = (
        f"clamp((bend-{radians(LYING_FROM):.6f})"
        f"/{radians(LYING_FULL - LYING_FROM):.6f},0,1)"
    )
    for name, pose, soft, text in (
        ("Front heel", REACHING, heel * fade(4, 14, z), reaching),
        ("Front sole", LYING, heel, lying),
    ):
        tuck(rig, skin, share, rest, edges, name, pose, soft, text)


def follow(pad, rest, move):
    """The same move for a pad, taken from the skin right around each point."""
    here = points_of(pad)
    low = np.flatnonzero(rest[:, 2] < 40)
    tree = KDTree(len(low))
    for i, q in zip(low.tolist(), rest[low].tolist(), strict=True):
        tree.insert(q, i)
    tree.balance()
    for row, q in enumerate(here.tolist()):
        _, index, away = zip(*tree.find_n(q, 12), strict=True)
        near = 1 / (np.array(away) + 1)
        here[row] += near @ move[list(index)] / near.sum()
    return here


def tuck(rig, skin, share, rest, edges, name, pose, where, text):
    """One shape for each front paw that evens the skin `where` it folds in a pose."""
    graph = bpy.context.evaluated_depsgraph_get()
    apply(rig, {f"Front paw.{side}": pose for _, side in SIDES})
    folded = points_of(skin.evaluated_get(graph))
    turn = np.zeros((len(rest), 3, 3))
    for k in np.flatnonzero((share.w > 0).any(axis=0)):
        pb = rig.pose.bones[share.names[k]]
        m = np.array(pb.matrix @ pb.bone.matrix_local.inverted())[:3, :3]
        turn += share.w[:, k, None, None] * m
    soft = folded.copy()
    smooth(soft, edges, 0.9 * where, 330)
    move = np.linalg.solve(turn, (soft - folded)[:, :, None])[:, :, 0]
    bends = {}
    for _, side in SIDES:
        pb = rig.pose.bones[f"DEF-Carpus.{side}"]
        local = rig.convert_space(
            pose_bone=pb, matrix=pb.matrix, from_space="POSE", to_space="LOCAL"
        )
        bends[side] = local.to_euler("XYZ").x
    reset(rig)
    refresh(rig)
    for s, side in SIDES:
        own = fade(-4, 4, rest[:, 0] * s)[:, None]
        rule = text.format(bend=bends[side])
        driver = shape(rig, skin, f"{name}.{side}", rest + move * own, rule, {})
        channel(driver, rig, "bend", f"DEF-Carpus.{side}", "ROT_X")
        if pose is LYING:
            pad = bpy.data.objects[f"Pad main.F{side}"]
            driver = shape(rig, pad, name, follow(pad, rest, move * own), rule, {})
            channel(driver, rig, "bend", f"DEF-Carpus.{side}", "ROT_X")


def expressions(rig, share):
    skin = bpy.data.objects[SKIN]
    lids(rig)
    match_lids(skin)
    sockets(rig, skin)
    breath(rig, skin)
    creases(rig, skin, share)
    heels(rig, skin, share)
    rig.update_tag()
    bpy.context.view_layer.update()


# Handles

GOLD, GREEN, LILAC = (1.0, 0.74, 0.17), (0.38, 0.95, 0.52), (0.91, 0.66, 1.0)
CYAN, CORAL = (0.18, 0.86, 1.0), (1.0, 0.5, 0.47)


def widgets(rig):
    """Wire shapes. Gold is the body, cyan her left, coral her right."""
    pose = rig.pose.bones

    def ring(name, a, b, center=(0, 0, 0), plane="XZ", color=GOLD, **options):
        handle(pose[name], color, arc(a, b, center, plane), **options)

    handle(pose["Root"], GOLD, arc(0.34, 0.52, (0, 0, 0), "XY", -78, 258, 72),
           [(-0.07, -0.51, 0), (0, -0.62, 0), (0.07, -0.51, 0)], width=2.4)  # fmt: skip
    handle(pose["Body"], GOLD, loop((-0.24, -0.1, 0), (-0.2, -0.16, 0), (0.2, -0.16, 0),
           (0.24, -0.1, 0), (0.24, 0.1, 0), (0.2, 0.16, 0), (-0.2, 0.16, 0), (-0.24, 0.1, 0)),
           width=2.6)  # fmt: skip
    ring("Hips", 0.21, 0.19, (0, 0.03, -0.02))
    ring("Chest", 0.2, 0.2, (0, -0.02, -0.03))
    handle(
        pose["Back"],
        GOLD,
        loop((-0.04, 0, 0.13), (0, 0, 0.17), (0.04, 0, 0.13), (0, 0, 0.09)),
    )
    ring("Neck", 0.17, 0.16, (0, 0, 0.03), "XY")
    handle(
        pose["Head"],
        GOLD,
        arc(0.33, 0.3, (0, 0.05, 0.14), "XZ", -30, 210, 60),
        width=2.2,
    )
    handle(
        pose["Face"],
        LILAC,
        arc(0.05, 0.05),
        arc(0.025, 0.02, (0, 0, -0.01), "XZ", 200, 340),
    )
    ring("Look", 0.13, 0.05, color=LILAC, width=2.2)
    ring("Tail", 0.12, 0.12, (0, 0.05, 0), color=GREEN, aligned=True, width=2.4)
    for i in range(1, TAIL_JOINTS + 1):
        collar(pose[f"Tail {i}"], GREEN, 0.088, 0.5, 1.6)
    for s, side in SIDES:
        tint = CYAN if s > 0 else CORAL
        end = "." + side
        for leg, long in (("Front", 0.10), ("Hind", 0.11)):
            toes, pole = LEGS[leg][3], LEGS[leg][4]
            handle(pose[f"{leg} paw{end}"], tint,
                   loop((-0.09, 0.09, 0), (-0.11, 0.05, 0), (-0.11, -long, 0), (-0.05, -long - 0.05, 0),
                        (0.05, -long - 0.05, 0), (0.11, -long, 0), (0.11, 0.05, 0), (0.09, 0.09, 0)),
                   width=2.4)  # fmt: skip
            ring(f"{leg} ankle{end}", 0.085, 0.085, plane="XY", color=tint)
            handle(
                pose[f"{leg} roll{end}"],
                tint,
                arc(0.05, 0.05, (0, 0.04, 0.03), "YZ", -60, 120, 24),
            )
            handle(
                pose[toes + end],
                tint,
                arc(0.085, 0.05, (0, 0.06, 0), "XZ", 180, 360, 24),
                aligned=True,
            )
            r = 0.026
            handle(pose[pole + end], tint, loop((-r, 0, 0), (0, 0, r), (r, 0, 0), (0, 0, -r)),
                   loop((0, -r, 0), (0, 0, r), (0, r, 0), (0, 0, -r)))  # fmt: skip
        handle(pose["Scapula" + end], tint,
               loop((s * 0.06, -0.05, 0.02), (s * 0.13, -0.05, -0.05), (s * 0.13, 0.05, -0.05), (s * 0.06, 0.05, 0.02)))  # fmt: skip
        ring("Look aim" + end, 0.03, 0.03, color=LILAC)
        ring("Brow" + end, 0.075, 0.022, (0, -0.03, 0.012), color=LILAC)
        for name in ("Brow inner", "Brow outer"):
            ring(name + end, 0.014, 0.014, (0, -0.03, 0.012), color=LILAC)
        ring("Mouth" + end, 0.016, 0.016, (s * 0.02, -0.02, 0), color=LILAC)
        ring("Whiskers" + end, 0.03, 0.03, (s * 0.03, -0.03, 0), color=LILAC)
        collar(pose["Ear" + end], LILAC, 0.1, 0.6)
        collar(pose["Ear tip" + end], LILAC, 0.06, 0.6)
    missing = [b.name for b in controls(rig) if b.custom_shape is None]
    if missing:
        raise ValueError(f"No handle for {missing}")


# Posing


def controls(rig):
    return [b for b in rig.pose.bones if not b.name.startswith(("DEF-", "MCH-"))]


def reset(rig):
    """Return every control and slider to neutral."""
    for pb in controls(rig):
        pb.matrix_basis = Matrix.Identity(4)
        for key in tuple(pb.keys()):
            if not key.startswith("_"):
                pb[key] = pb.id_properties_ui(key).as_dict()["default"]


def refresh(rig):
    rig.update_tag()
    bpy.context.view_layer.update()


def mirrored(settings):
    """The same pose seen in a mirror."""
    out = {}
    for name, values in settings.items():
        other = (
            name[:-1] + {"L": "R", "R": "L"}[name[-1]] if name[-2:-1] == "." else name
        )
        new = {}
        for key, value in values.items():
            if key == "move":
                value = (-value[0], value[1], value[2])
            elif key == "turn":
                value = (value[0], -value[1], -value[2])
            elif key == "Swing":
                value = -value
            elif key[-2:-1] == ".":
                key = key[:-1] + {"L": "R", "R": "L"}[key[-1]]
            new[key] = value
        out[other] = new
    return out


def apply(rig, settings, amount=1.0):
    """Set controls from {name: {"move": units, "turn": degrees, slider: value}}."""
    reset(rig)
    for name, values in settings.items():
        pb = rig.pose.bones[name]
        for key, value in values.items():
            if key == "move":
                pb.location = Vector(value) * amount / UNIT
            elif key == "turn":
                pb.rotation_euler = [radians(v) * amount for v in value]
            else:
                base = pb.id_properties_ui(key).as_dict()["default"]
                pb[key] = float(base + (value - base) * amount)
    refresh(rig)


# Test poses. Moves are in units and turns in degrees, both along the axes of
# each control: x to her left, y toward her tail, z up. A positive x turn tips
# the front down, a positive z turn points the front to her left.

POSES = {
    "Neutral": {},
    "Crouch": {
        "Body": {"move": (0, 14, -72)},
        "Hips": {"turn": (-6, 0, 0)},
        "Chest": {"turn": (8, 0, 0), "move": (0, 0, -8)},
        "Back": {"move": (0, 0, 10)},
        "Neck": {"turn": (12, 0, 0)},
        "Head": {"turn": (-16, 0, 0)},
        "Scapula.L": {"move": (0, -20, 0)},
        "Scapula.R": {"move": (0, -20, 0)},
        "Front paw.L": {"move": (6, -34, 0)},
        "Front paw.R": {"move": (-6, -34, 0)},
        "Hind paw.L": {"move": (8, -6, 0)},
        "Hind paw.R": {"move": (-8, -6, 0)},
        "Tail": {"turn": (-30, 0, 0), "Straight": 0.5},
        "Ear.L": {"turn": (-8, 0, 0)},
        "Ear.R": {"turn": (-8, 0, 0)},
    },
    "Stretch": {
        "Body": {"move": (0, 0, 30)},
        "Hips": {"turn": (12, 0, 0), "move": (0, 26, 2)},
        "Chest": {"turn": (-7, 0, 0), "move": (0, -34, -4)},
        "Neck": {"turn": (20, 0, 0), "move": (0, -8, -4)},
        "Head": {"turn": (-14, 0, 0)},
        "Front paw.L": {"move": (0, -218, 128), "turn": (-2, 0, 0)},
        "Front paw.R": {"move": (0, -190, 98), "turn": (6, 0, 0)},
        "Front toes.L": {"turn": (10, 0, 0)},
        "Front toes.R": {"turn": (10, 0, 0)},
        "Hind paw.L": {"move": (0, 188, 112), "turn": (84, 0, 0)},
        "Hind paw.R": {"move": (0, 216, 136), "turn": (94, 0, 0)},
        "Tail": {"turn": (-36, 0, 0), "Straight": 0.85, "Curl": 0.3},
        "Ear.L": {"turn": (-22, 0, 0)},
        "Ear.R": {"turn": (-22, 0, 0)},
    },
    "Gather": {
        "Body": {"move": (0, 0, 26)},
        "Hips": {"turn": (-38, 0, 0), "move": (0, -30, -6)},
        "Chest": {"turn": (26, 0, 0), "move": (0, 26, -4)},
        "Back": {"move": (0, 0, 22)},
        "Neck": {"turn": (-6, 0, 0)},
        "Head": {"turn": (-18, 0, 0)},
        "Front paw.L": {"move": (0, 96, 34), "turn": (62, 0, 0)},
        "Front paw.R": {"move": (0, 72, 46), "turn": (54, 0, 0)},
        "Front toes.L": {"turn": (12, 0, 0)},
        "Front toes.R": {"turn": (12, 0, 0)},
        "Hind paw.L": {"move": (8, -128, 40), "turn": (-16, 0, 0)},
        "Hind paw.R": {"move": (-8, -104, 28), "turn": (-8, 0, 0)},
        "Tail": {"turn": (34, 0, 0), "Straight": 0.7},
        "Ear.L": {"turn": (-14, 0, 0)},
        "Ear.R": {"turn": (-14, 0, 0)},
    },
    "Bound": {
        "Body": {"move": (0, 0, 24)},
        "Hips": {"turn": (14, 0, 0), "move": (0, 20, 6)},
        "Chest": {"turn": (-8, 0, 0), "move": (0, -26, -4)},
        "Neck": {"turn": (22, 0, 0), "move": (0, -8, -2)},
        "Head": {"turn": (-14, 0, 0)},
        "Front paw.L": {"move": (0, -190, 66), "turn": (22, 0, 0)},
        "Front paw.R": {"move": (0, -212, 88), "turn": (14, 0, 0)},
        "Hind paw.L": {"move": (0, 158, 82), "turn": (70, 0, 0)},
        "Hind paw.R": {"move": (0, 186, 116), "turn": (86, 0, 0)},
        "Tail": {"turn": (-38, 0, 0), "Straight": 0.7, "Curl": 0.4},
        "Ear.L": {"turn": (-10, 0, 0)},
        "Ear.R": {"turn": (-10, 0, 0)},
        "Face": {"Smile": 0.6},
    },
    "Tap": {
        "Body": {"move": (-8, 20, -14), "turn": (-10, 0, 0)},
        "Hips": {"turn": (-8, 0, 0), "move": (0, 0, -14)},
        "Chest": {"turn": (-10, 0, 8), "move": (0, 0, 12)},
        "Neck": {"turn": (4, 0, 0)},
        "Head": {"turn": (10, 6, 10)},
        "Scapula.L": {"turn": (-8, 0, 0), "move": (0, -10, 0)},
        "Front paw.L": {"move": (52, -176, 196), "turn": (-84, 0, 0)},
        "Front toes.L": {"turn": (-10, 0, 0)},
        "Look": {"move": (90, 0, -10)},
        "Face": {"Smile": 0.8},
    },
    "Head left": {"Neck": {"turn": (0, 0, 9)}, "Head": {"turn": (0, 0, 36)}},
    "Head right": {"Neck": {"turn": (0, 0, -9)}, "Head": {"turn": (0, 0, -36)}},
    "Look up": {"Neck": {"turn": (-10, 0, 0)}, "Head": {"turn": (-24, 0, 0)},
                "Look": {"move": (0, 0, 60)}},
    "Look down": {"Neck": {"turn": (14, 0, 0)}, "Head": {"turn": (26, 0, 0)},
                  "Look": {"move": (0, 0, -60)}},
    "Blink": {"Face": {"Blink": 1}},
    "Half lids": {"Face": {"Blink": 0.45}},
    "Smile": {"Face": {"Smile": 1, "Squint": 0.6}, "Brow outer.L": {"move": (0, 0, 4)},
              "Brow outer.R": {"move": (0, 0, 4)}},
    "Tail sweep": {"Tail": {"turn": (0, 0, 16), "Swing": 1.7, "Straight": 0.35},
                   "Hips": {"turn": (0, -4, -6)}},
}  # fmt: skip


def pose(rig, name, amount=1.0, mirror=False):
    settings = POSES[name]
    apply(rig, mirrored(settings) if mirror else settings, amount)
