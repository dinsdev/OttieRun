"""Verify the separate jump and landing clips, their contacts and the review."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_jump import (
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
from check_ottie_rig import structure
from check_ottie_run import heel_visibility, sample
from ottie_preview import select_preview
from ottie_rig import COAT, RIG
from render_ottie_motion import ruler
from render_ottie_rig import vertices

STRIKES = [(633, "R"), (645, "L"), (657, "R"), (703, "L"), (715, "R"), (727, "L")]


SEGMENTS = (
    ("Run", 627, 645, 7, "Reach", ()),
    ("Jump", 645, 703, 1, "Slide", (12, 15, 36, 37, 57)),
    ("Landing", 703, 727, 1, "Tuck", (1, 2, 4, 12, 23)),
    ("Run", 727, 733, 1, "Wink", ()),
)


def flight(rig):
    """Check the ballistic arc, launch and landing independently of the builder."""
    bar = bpy.data.objects[GAUGE]
    for f in (1, 25, 289, 504, 505, 506, 625, 626, 733):
        sample(f)
        check(bar.hide_render and bar.hide_viewport, f"Practice bar at {f}")
    pose = rig.pose.bones
    path = []
    for i in range(173):
        f = 660 + i / 4
        sample(f)
        check(not bar.hide_render and not bar.hide_viewport, "Missing practice bar")
        y = bar.matrix_world.translation.y
        check(abs(y - (f - 681.5) * 8 / 60) < 2e-6, f"Bar at {f}")
        z = pose["Body"].location.z
        expected = 0.008 + 9.81 * (f - 660) * (703 - f) / 7200
        check(abs(z - expected) < 2e-6, f"Vertical arc at {f} by {z - expected:.8f}")
        path.append(z)
    check(
        np.argmax(path) == 86
        and (np.diff(path[:87]) > 0).all()
        and (np.diff(path[86:]) < 0).all(),
        "Single apex",
    )
    sample(681.5)
    for side in "LR":
        knee = pose["DEF-Shin." + side].head
        hip = pose["DEF-Thigh." + side].head
        check(knee.y < hip.y - 0.07 and knee.z > hip.z - 0.052, "Tucked knee " + side)
    check(pose["Face"].location.z < -0.04, "Looking at the landing")
    sample(703)
    catch = pose["Body"].location.z
    tail = pose["DEF-Tail 06"]
    height = tail.tail.z - catch
    sample(704.75)
    dip = pose["Body"].location.z
    check(catch - dip > 0.06, "Missing landing compression")
    sample(710)
    check(
        pose["Body"].location.z > 0.04
        and height - (tail.tail.z - pose["Body"].location.z) > 0.13,
        "No recoil or follow-through",
    )
    print(
        f"Flight 43 intervals | rise {max(path) - path[0]:.6f} m, landing compression {(catch - dip) * 1e3:.3f} mm",
        flush=True,
    )


def appearance(body, rest):
    """Measure mesh framing, loaded heels and clearance from the practice bar."""
    views = cameras(CAMERA, view, "leap")
    margins = dict.fromkeys(views, 1.0)
    direction = Vector(views["chase"][1][:, 2])
    sample(681.5)
    tucked = [heel_visibility(body, rest, sign, direction) for sign in (1, -1)]
    print("Tucked heel visibility", [f"{v:.2%}" for v in tucked])
    check(min(tucked) > 0.70, "Tail hides a tucked heel")
    bar = bpy.data.objects[GAUGE]
    check(np.allclose(bar.dimensions, (1.44, 0.42, 0.42), atol=1e-6), "Bar dimensions")
    near, clearance = 0, 1.0
    tail = bpy.data.objects[RIG].pose.bones["DEF-Tail 06"]
    recovery = []
    for i in range(4 * (END + 1 - START)):
        f = START + i / 4
        sample(f)
        xyz = vertices()
        if 703 <= f <= 727:
            recovery.append(tuple(tail.tail))
        for name, (location, rot, size) in views.items():
            uv = (xyz - location) @ rot[:, :2] / size
            margins[name] = min(margins[name], 0.5 - np.abs(uv).max())
        # Use the whole character against a box enclosing the cylinder,
        # including the tail after both toes have passed.
        y = bar.matrix_world.translation.y
        if xyz[:, 1].min() <= y + 0.21 and xyz[:, 1].max() >= y - 0.21:
            clearance = min(clearance, xyz[:, 2].min() - 0.42)
            near += 1
    print("Mesh margins", {k: f"{v:.2%}" for k, v in margins.items()})
    print(
        f"Whole mesh over 42 cm bar, {near} samples, conservative gap {100 * clearance:.3f} cm",
        flush=True,
    )
    # Limit a one-frame whip when the six tail controls return to Run.
    speed = np.linalg.norm(np.diff(recovery, axis=0), axis=1).max() * 4
    print(f"Peak tail tip travel during recovery {speed * 1000:.2f} mm per frame")
    check(speed < 0.16, "Tail snaps during recovery")
    check(near > 30 and clearance > 0.10, "Bar clearance")
    check(min(margins.values()) > 0.05, "Camera crop")
    groom(body, rest, direction, START, END, STRIKES)


def main():
    select_preview(TRACK)
    check(bpy.app.background, "Use a fresh Blender session")
    rig, body = bpy.data.objects[RIG], bpy.data.objects[COAT]
    structure(rig)
    rest = playback(rig, body, TRACK, CAMERA, SEGMENTS)
    flight(rig)
    support(rig, body, rest, ruler(TRACK, STRIKE, 46), STRIKE, STRIKES)
    motion(rig, body, rest, START, END + 1 - START, STRIKES)
    appearance(body, rest)
    print("Jump and landing checks passed")


if __name__ == "__main__":
    main()
