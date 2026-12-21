"""Reopen the stumble and test the toe catch, balance steps and return to Run."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_jump import GAUGE as JUMP_BAR
from build_ottie_slide import GAUGE as SLIDE_BAR
from build_ottie_trip import CAMERA, END, GAUGE, START, STEPS, STRIKE, TRACK, view
from check_ottie import check
from check_ottie_dodge import motion, support
from check_ottie_motion import cameras, groom, playback
from check_ottie_rig import evaluated, geometry, positions, show_groom, structure
from check_ottie_run import sample
from ottie_preview import select_preview
from ottie_rig import COAT, RIG
from render_ottie_motion import ruler
from render_ottie_rig import vertices

BAR_SAMPLES = tuple(863 + i / 16 for i in range(11 * 16 + 1))
STRIKES = [
    (837, "R"),
    (849, "L"),
    (861, "R"),
    (875, "R"),
    (882, "L"),
    (890, "R"),
    (899, "L"),
    (909, "R"),
    (921, "L"),
]
SEGMENTS = (
    ("Run", 831, 849, 7, "Reach", ()),
    ("Trip", 849, 875, 1, "Slide", (1, 12, 15, 16, 20, 25)),
    ("Recovery", 875, 921, 1, "Tuck", (1, 2, 7, 15, 24, 34, 45)),
    ("Run", 921, 927, 1, "Wink", ()),
)


def ground(rig, body, rest):
    """Check the moving orange marks themselves as well as the soles."""
    marks = ruler(TRACK, STRIKE, STEPS[-1], STEPS[:-1])
    strokes = [
        p for p in marks.data.polygons if p.material_index == 1 and p.center.x > 0
    ]
    visible = [p for p in strokes if 831 <= 861 + (-0.195 - p.center.y) * 60 / 8 <= 926]
    check(len(visible) == len(STRIKES), "Footfall count")
    for stroke, (frame, side) in zip(visible, STRIKES):
        sample(frame)
        mark = (marks.matrix_world @ stroke.center).y
        foot = rig.pose.bones["Foot IK." + side]
        check(
            abs(mark + 0.195) < 2e-6 and abs(mark - foot.head.y) < 2e-6,
            f"Missed {side} footfall mark at {frame}",
        )
    support(rig, body, rest, marks, STRIKE, STRIKES)


def snag(rig, body, rest):
    """Locate the grazing contact on the left toes, not just on the IK goal."""
    bar = bpy.data.objects[GAUGE]
    for f in (1, 25, 289, 505, 506, 626, 627, 682, 733, 734, 796, 829, 830, 927):
        sample(f)
        check(bar.hide_render and bar.hide_viewport, f"Trip bar visible at {f}")
    sample(865)
    check(np.allclose(bar.dimensions, (1.08, 0.09, 0.09), atol=1e-6), "Trip bar size")
    left = (rest[:, 0] > 0.04) & (rest[:, 2] < 0.115) & (rest[:, 1] < -0.12)
    toes = [bpy.data.objects[f"Toe {i}.{side}"] for side in "LR" for i in (1, 2, 3)]
    # The caps have triangles. The character's quad-only mesh helper
    # cannot be used for the bar.
    polygons = [tuple(p.vertices) for p in bar.data.polygons]
    hits = []
    for f in BAR_SAMPLES:
        sample(f)
        center = bar.matrix_world.translation
        tree = BVHTree.FromPolygons(
            [bar.matrix_world @ v.co for v in bar.data.vertices], polygons
        )
        for part in (body, *toes):
            points, _, surface = geometry(part)
            check(not tree.overlap(surface), f"{part.name} through bar at {f}")
            if part == body:
                points = points[left]
            elif part.name.endswith(".R"):
                continue
            # The toes are inside the constant radius section of the bar.
            distances = (
                np.hypot(points[:, 1] - center.y, points[:, 2] - center.z) - 0.045
            )
            closest = distances.argmin()
            hits.append((distances[closest], f, part.name, points[closest, 1]))
    gap, frame, name, y = min(hits)
    print(
        f"Closest left toe sample on {name} at {frame}, {1000 * gap:.3f} mm to cylinder at Y {y:.4f}",
        flush=True,
    )
    check(abs(frame - 865) < 0.5 and 0 <= gap < 0.001, "Missed left toe contact")
    ankle = rig.pose.bones["DEF-Foot.L"]
    ys = []
    for f in (863, 865, 869, 871):
        sample(f)
        ys.append(ankle.head.y)
    check(
        ys[0] - ys[1] > 0.05 and ys[2] - ys[1] > 0.20 and ys[3] > ys[2],
        "No recoil after toe catch",
    )


def fur_clearance(bar):
    """Separate each curved strand from the cylinder in the side view."""
    show_groom()
    nearest = []
    for f in BAR_SAMPLES:
        sample(f)
        center = np.asarray(bar.matrix_world.translation)[1:]
        for ob in bpy.data.collections["Groom"].objects:
            hair = evaluated(ob)
            points = positions(ob)[:, 1:].reshape(-1, 4, 2) - center
            # Project onto a radial axis per strand. A box around the entire
            # coat includes empty space under the lifted foot.
            tip = points[:, -1]
            axis = tip / np.maximum(np.linalg.norm(tip, axis=1, keepdims=True), 1e-12)
            p = np.einsum("ijk,ik->ij", points, axis)
            # The inner Catmull-Rom knots have Bezier handles at +/- one
            # sixth of their neighbors' difference. End handles lie between
            # the first or last pair. Bound the radius as in groom_bounds.
            handles = p[:, 1:-1] - np.abs(p[:, 2:] - p[:, :-2]) / 6
            radii = hair.data.attributes["radius"].data
            radius = np.empty(len(radii), np.float32)
            radii.foreach_get("value", radius)
            scale = np.linalg.norm(np.asarray(hair.matrix_world)[1:3, :3], ord=2)
            edge = min(p.min(), handles.min()) - (4 / 3) * radius.max() * scale
            nearest.append((edge - 0.045, f, ob.name))
    gap, frame, name = min(nearest)
    check(gap > 0, f"{name} overlaps the toe bar at {frame}")
    print(f"Fur clearance at least {gap * 1000:.3f} mm at {frame}", flush=True)


def balance(rig, body):
    """Measure the brace in the body, face and tail independently of curve values."""
    pose = rig.pose.bones
    head = pose["DEF-Head"]
    hips = pose["DEF-Hips"]
    tail = pose["DEF-Tail 06"]
    face = pose["Face"]
    for i in range(4 * 21 + 1):
        f = 869 + i / 4
        sample(f)
        coat = geometry(body)[2]
        for side in "LR":
            thumb = geometry(bpy.data.objects["Thumb." + side])[2]
            for part in ("Temple", "Hinge", "Orbit", "Ruff 1", "Ruff 2", "Ruff 3"):
                surface = geometry(bpy.data.objects[part + "." + side])[2]
                check(
                    not coat.overlap(surface) and not thumb.overlap(surface),
                    f"Paw against {part}.{side} at {f}",
                )
    sample(865)
    high = head.tail.z
    trailing = tail.tail.z
    sample(875)
    catch = hips.head.z
    check(face["Smile"] < 0 and face["Open"] > 0.8, "Missing surprise")
    sample(877)
    lead = hips.head.y - head.tail.y
    drop = high - head.tail.z
    left, right = (pose["DEF-Paw." + side].tail for side in "LR")
    span = left.x - right.x
    print(
        f"Head dropped {drop:.3f} m and leads by {lead:.3f} m, paws {span:.3f} m apart",
        flush=True,
    )
    check(
        lead > 0.3 and drop > 0.2 and catch - hips.head.z > 0.035,
        "Missing forward pitch or compression",
    )
    check(span > 0.5 and max(left.y, right.y) < hips.head.y - 0.23, "Lost paw brace")
    sample(878)
    check(face["Blink"] > 0.95, "No flinch")
    sample(882)
    check(
        face["Blink"] < 0.1 and face.location.z > 0.03,
        "Eyes did not reopen toward the path",
    )
    check(tail.tail.z > trailing + 0.1, "Missing tail lift")
    sample(909)
    check(abs(head.tail.y - hips.head.y) < 0.15 and face["Smile"] > 0.8, "Lost stride")


def appearance(body, rest):
    views = cameras(CAMERA, view, "trip")
    margins = dict.fromkeys(views, 1.0)
    direction = Vector(views["chase"][1][:, 2])
    bar = bpy.data.objects[GAUGE]
    props = [bpy.data.objects[name] for name in (JUMP_BAR, SLIDE_BAR)]
    tail = bpy.data.objects[RIG].pose.bones["DEF-Tail 06"]
    trail = []
    for i in range(4 * (END + 1 - START)):
        f = START + i / 4
        sample(f)
        check(not bar.hide_render and not bar.hide_viewport, f"Trip bar absent at {f}")
        check(
            all(o.hide_render and o.hide_viewport for o in props), f"Earlier bar at {f}"
        )
        x, y, z = bar.matrix_world.translation
        check(
            abs(x) < 1e-6
            and abs(y + 0.244 - (f - 865) * 8 / 60) < 2e-6
            and abs(z - 0.045) < 1e-6,
            f"Bar path at {f}",
        )
        trail.append(tuple(tail.tail))
        xyz = vertices()
        for name, (loc, rot, size) in views.items():
            uv = (xyz - loc) @ rot[:, :2] / size
            margins[name] = min(margins[name], 0.5 - np.abs(uv).max())
    speed = np.linalg.norm(np.diff(trail, axis=0), axis=1).max() * 4
    print("Mesh margins", {k: f"{v:.2%}" for k, v in margins.items()})
    print(f"Peak tail tip speed {speed * 1000:.2f} mm per frame", flush=True)
    check(speed < 0.16, "Tail snaps")
    check(min(margins.values()) > 0.05, "Camera crop")
    groom(body, rest, direction, START, END, STRIKES)
    fur_clearance(bar)


def main():
    select_preview(TRACK)
    rig, body = bpy.data.objects[RIG], bpy.data.objects[COAT]
    structure(rig)
    rest = playback(rig, body, TRACK, CAMERA, SEGMENTS)
    ground(rig, body, rest)
    snag(rig, body, rest)
    balance(rig, body)
    motion(rig, body, rest, START, END + 1 - START, STRIKES)
    appearance(body, rest)
    print("Trip and recovery checks passed")


if __name__ == "__main__":
    main()
