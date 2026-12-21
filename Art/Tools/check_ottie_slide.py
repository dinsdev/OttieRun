"""Check Ottie's editable slide, heel contacts and clearance in Blender."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_jump import GAUGE as JUMP_BAR
from build_ottie_slide import (
    CAMERA,
    END,
    GAUGE,
    START,
    STRIKE,
    TRACK,
    view,
)
from check_ottie import check
from check_ottie_dodge import motion, support
from check_ottie_motion import cameras, groom, playback
from check_ottie_rig import evaluated, positions, show_groom, structure
from check_ottie_run import sample
from ottie_preview import select_preview
from ottie_rig import COAT, RIG
from render_ottie_motion import ruler
from render_ottie_rig import vertices

STRIKES = [(740, "R"), (752, "L"), (764, "R"), (812, "R"), (824, "L")]
GLIDES = [(775, 812, "L"), (780, 806, "R")]


SEGMENTS = (
    ("Run", 734, 752, 7, "Reach", ()),
    ("Slide", 752, 824, 1, "Slide", (12, 15, 23, 28, 42, 54, 60, 63, 71)),
    ("Run", 824, 830, 1, "Wink", ()),
)


def glide(rig, body, rest, marks):
    """Follow heel vertices rather than the steeply tilted Foot IK controls."""
    pose = rig.pose.bones
    for start, stop, side in GLIDES:
        sign = 1 if side == "L" else -1
        foot = (rest[:, 0] * sign > 0.04) & (rest[:, 2] < 0.055)
        heel = foot & (rest[:, 1] > 0.075)
        toes = foot & (rest[:, 1] < -0.120)
        path = []
        for i in range((stop - start) * 8 + 1):
            f = start + i / 8
            sample(f)
            xyz = positions(body)
            hit = xyz[heel][np.argmin(xyz[heel, 2])]
            check(abs(hit[2]) < 0.00015, f"{side} heel at {f}, {hit[2]}")
            check(xyz[toes, 2].min() > 0.16, f"{side} toes not up at {f}")
            check(hit[1] < pose["Body"].head.y - 0.12, f"{side} lost lead at {f}")
            y = marks.matrix_world.translation.y
            check(abs(y - (f - 764) * 8 / 60) < 2e-6, f"Ruler at {f}")
            path.append((hit[1] - y, hit[2]))
        distance = path[0][0] - path[-1][0]
        speed = -np.diff(np.array(path)[:, 0]) * 480
        check(speed.min() > 5.0 and speed.max() < 10.0, side + " interrupted glide")
        peak = max(abs(z) for _, z in path) * 1000
        print(
            f"{side} heel {start} to {stop}, {len(path)} samples | {distance:.4f} m, {speed.min():.2f} to {speed.max():.2f} m/s, floor error {peak:.6f} mm",
            flush=True,
        )
    sample(811)
    check(pose["DEF-Foot.R"].head.z > 0.11, "No lift into first step")
    sample(812)
    check(abs(pose["Foot IK.R"].head.z) < 1e-6, "Right heel catch")
    sample(815)
    check(pose["Roll.R"].rotation_euler.x > 0.5, "Right toe push")


def fur_clearance(bar, bounds):
    """Include strand thickness and interpolated tips in the overhead test."""
    show_groom()
    clear, near = [], []
    for f, (front, back, top) in bounds.items():
        sample(f)
        for ob in bpy.data.collections["Groom"].objects:
            hair = evaluated(ob)
            radii = hair.data.attributes["radius"].data
            radius = np.empty(len(radii), np.float32)
            radii.foreach_get("value", radius)
            points = positions(ob)[:, 1:].reshape(-1, 4, 2)
            # Same cubic envelope as the neutral model's groom_bounds.
            pad = np.abs(np.diff(points, axis=1)).max(axis=(0, 1)) / 3
            scale = np.linalg.norm(np.asarray(hair.matrix_world)[1:3, :3], axis=1)
            pad += (4 / 3) * radius.max() * scale
            front = min(front, points[:, :, 0].min() - pad[0])
            back = max(back, points[:, :, 0].max() + pad[0])
            top = max(top, points[:, :, 1].max() + pad[1])
        y = bar.matrix_world.translation.y
        if top < 0.98:
            clear.append(f)
        if front <= y + 0.09 and back >= y - 0.09:
            near.append(0.98 - top)
    check(len(near) > 30 and min(near) > 0.05, "Fur clearance")
    check(len(clear) > 80 and np.all(np.diff(clear) == 0.25), "Interrupted low pose")
    print(
        f"With hair, below 98 cm from {clear[0]} to {clear[-1]}, "
        f"gap at least {min(near) * 100:.2f} cm over {len(near)} overlapping samples",
        flush=True,
    )


def appearance(rig, body, rest):
    bar = bpy.data.objects[GAUGE]
    jump_bar = bpy.data.objects[JUMP_BAR]
    for f in (1, 25, 289, 505, 506, 626, 627, 682, 732, 733, 830):
        sample(f)
        check(bar.hide_render and bar.hide_viewport, f"Overhead bar visible at {f}")
    sample(794)
    check(
        np.allclose(bar.dimensions, (1.44, 0.18, 0.18), atol=1e-6),
        "Overhead bar dimensions",
    )
    views = cameras(CAMERA, view, "slide")
    margins = dict.fromkeys(views, 1.0)
    direction = Vector(views["chase"][1][:, 2])
    low = []
    tail = []
    seat = (rest[:, 2] >= 0.115) & (rest[:, 2] < 0.25) & (rest[:, 1] < 0.20)
    pose = rig.pose.bones
    near = []
    bounds = {}
    for q in range(4 * (END + 1 - START)):
        f = START + q / 4
        sample(f)
        check(not bar.hide_render and not bar.hide_viewport, f"Missing bar at {f}")
        check(jump_bar.hide_render and jump_bar.hide_viewport, f"Jump bar at {f}")
        x, y, z = bar.matrix_world.translation
        check(
            abs(x) < 1e-6
            and abs(y - (f - 793) * 8 / 60) < 2e-6
            and abs(z - 1.07) < 1e-6,
            f"Bar path at {f}",
        )
        xyz = vertices()
        top = xyz[:, 2].max()
        if 775 <= f <= 812:
            bounds[f] = (xyz[:, 1].min(), xyz[:, 1].max(), top)
        if xyz[:, 1].min() <= y + 0.09 and xyz[:, 1].max() >= y - 0.09:
            near.append(0.98 - top)
        if 785 <= f <= 802:
            low.append((top, positions(body)[seat, 2].min()))
            head = pose["DEF-Head"]
            rot = head.matrix.to_3x3() @ head.bone.matrix_local.to_3x3().inverted()
            check(
                rot.col[1].y > 0.73 and pose["Face"].location.z < -0.02,
                f"Lost sight of the trail at {f}",
            )
        tail.append(tuple(pose["DEF-Tail 06"].tail))
        for name, (location, rot, size) in views.items():
            uv = (xyz - location) @ rot[:, :2] / size
            margins[name] = min(margins[name], 0.5 - np.abs(uv).max())
    print("Mesh margins", {k: f"{v:.2%}" for k, v in margins.items()})
    print(
        f"Overhead clearance {min(near) * 100:.2f} cm minimum across {len(near)} quarter frames"
    )
    heights, gaps = np.array(low).T
    print(
        f"Slide height {heights.min():.4f} to {heights.max():.4f} m, seat {gaps.min() * 1000:.3f} to {gaps.max() * 1000:.3f} mm"
    )
    speed = np.linalg.norm(np.diff(tail, axis=0), axis=1).max() * 4
    print(f"Tail tip peak speed {speed * 1000:.2f} mm per frame", flush=True)
    check(len(near) > 30 and min(near) > 0.05, "Bar clearance")
    check(heights.max() < 0.93 and gaps.max() < 0.012, "Low glide")
    check(speed < 0.16, "Tail snaps")
    check(min(margins.values()) > 0.05, "Camera crop")
    fur_clearance(bar, bounds)
    groom(body, rest, direction, START, END, STRIKES)


def main():
    select_preview(TRACK)
    check(bpy.app.background, "Use a fresh Blender session")
    rig, body = bpy.data.objects[RIG], bpy.data.objects[COAT]
    structure(rig)
    rest = playback(rig, body, TRACK, CAMERA, SEGMENTS)
    marks = ruler("Slide", STRIKE, 48)
    support(rig, body, rest, marks, STRIKE, STRIKES)
    glide(rig, body, rest, marks)
    motion(rig, body, rest, START, END + 1 - START, STRIKES, GLIDES)
    appearance(rig, body, rest)
    print("Feet-first slide checks passed")


if __name__ == "__main__":
    main()
