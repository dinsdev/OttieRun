"""Verify the separate jump and landing clips, their contacts and the review."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_dodge import curves
from build_ottie_jump import (
    CAMERA,
    END,
    EXIT,
    GAUGE,
    JUMP,
    LAND,
    START,
    STRIKE,
    TRACK,
    view,
)
from check_ottie import check
from check_ottie_dodge import edit_strips, motion, support
from check_ottie_ready import state
from check_ottie_rig import coat_follows, positions, show_groom, structure
from check_ottie_run import heel_visibility, sample
from ottie_poses import prepare_pose, test_pose
from ottie_preview import select_preview
from ottie_rig import COAT, RIG
from render_ottie_motion import ruler
from render_ottie_rig import detail, studio, vertices

STRIKES = [(633, "R"), (645, "L"), (657, "R"), (703, "L"), (715, "R"), (727, "L")]


def seam(left, right):
    """Compare both positions and one-sided speeds at the shared key."""
    for prev in curves(left):
        dst = curves(right).find(prev.data_path, index=prev.array_index)
        check(dst is not None, prev.data_path)
        end = left.frame_end
        label = f"{left.name} to {right.name} {prev.data_path}[{prev.array_index}]"
        check(abs(prev.evaluate(end) - dst.evaluate(1)) < 1e-6, label + " position")
        a, b = prev.keyframe_points[-1], dst.keyframe_points[0]
        u, v = a.co - a.handle_left, b.handle_right - b.co
        before = u.y / u.x if len(prev.keyframe_points) > 1 else 0
        after = v.y / v.x if len(dst.keyframe_points) > 1 else 0
        check(abs(before - after) < 1e-5, f"{label} tangent {before} to {after}")


def playback(rig, body):
    scene = bpy.context.scene
    anim = rig.animation_data
    check(scene.render.fps / scene.render.fps_base == 60, "Playback rate")
    check((scene.frame_start, scene.frame_end) == (1, 732), "Timeline")
    check(
        scene.use_preview_range
        and (scene.frame_preview_start, scene.frame_preview_end) == (627, 732),
        "Preview",
    )
    check(scene.frame_current == 627 and scene.camera.name == CAMERA, "Opening shot")
    check(
        anim.use_nla and not anim.action and not scene.is_nla_tweakmode, "NLA playback"
    )
    check(sum(bool(i.packed_file) for i in bpy.data.images) == 23, "Packed images")
    check(sum(bool(a.asset_data) for a in bpy.data.actions) == 11, "Pose shelf")
    run, jump, landing = (bpy.data.actions[name] for name in ("Run", "Jump", "Landing"))
    for a, end in ((jump, 59), (landing, 25)):
        check(not a.use_cyclic and tuple(a.frame_range) == (1, end), a.name + " range")
        check(len(curves(a)) == len(curves(run)), a.name + " channels")
        for c in curves(a):
            check(
                c.is_valid
                and not c.modifiers
                and c.keyframe_points[0].co.x == 1
                and (len(c.keyframe_points) == 1 or c.keyframe_points[-1].co.x == end),
                c.data_path,
            )
    seam(run, jump)
    seam(jump, landing)
    seam(landing, run)
    track = anim.nla_tracks[TRACK]
    segments = [
        (run, START, JUMP, 7, "Reach"),
        (jump, JUMP, LAND, 1, "Slide"),
        (landing, LAND, EXIT, 1, "Tuck"),
        (run, EXIT, END + 1, 1, "Wink"),
    ]
    check(len(track.strips) == len(segments) and not track.mute, "Review strips")
    saved = {}
    for f in range(START, END + 2):
        sample(f)
        saved[f] = state(rig)
        check(scene.camera.name == CAMERA, f"Camera at {f}")
    check(np.max(np.abs(saved[START] - saved[END + 1])) < 1e-5, "Closing pose")
    anim.use_nla = False
    test_pose(rig, "Rest")
    rest = positions(body)
    worst = 0
    for strip, (a, start, end, phase, pose) in zip(track.strips, segments):
        check(
            strip.action == a
            and (strip.frame_start, strip.frame_end) == (start, end)
            and strip.scale == 1
            and strip.repeat == 1
            and strip.extrapolation == "NOTHING",
            a.name + " timing",
        )
        prepare_pose(rig, pose)
        anim.action = a
        anim.action_slot = a.slots[0]
        for f in range(start, end + 1):
            sample(phase + f - start)
            delta = np.max(np.abs(saved[f] - state(rig)))
            check(delta < 1e-5, f"{a.name} mismatch at {f} by {delta}")
            worst = max(worst, delta)
        anim.action = None
    anim.use_nla = True
    sample(START)
    edit_strips(
        rig,
        saved,
        TRACK,
        [("Jump", JUMP, (12, 15, 36, 37, 57)), ("Landing", LAND, (1, 2, 4, 12, 23))],
    )
    print(
        f"106 playback frames and closing pose, maximum channel or matrix delta {worst:.8f}",
        flush=True,
    )
    return rest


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
    scene = bpy.context.scene
    scene.timeline_markers.clear()
    margins = dict.fromkeys(("leap", "front", "profile", "chase"), 1.0)
    views = {}
    with studio(896, 24):
        for name in margins:
            detail(*view(name))
            cam = scene.camera
            views[name] = (
                np.array(cam.location),
                np.asarray(cam.rotation_euler.to_matrix()),
                cam.data.ortho_scale,
            )
    camera = bpy.data.objects[CAMERA]
    loc, rot, size = views["leap"]
    check(
        np.allclose(camera.location, loc, atol=1e-6)
        and np.allclose(camera.rotation_euler.to_matrix(), rot, atol=1e-6)
        and abs(camera.data.ortho_scale - size) < 1e-6,
        "Saved camera differs from leap shot",
    )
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
    show_groom()
    visible, anchor = [], 0
    for f in range(START, END + 1):
        sample(f)
        anchor = max(anchor, coat_follows())
        for start, side in STRIKES:
            if start <= f <= start + 3:
                visible.append(
                    heel_visibility(body, rest, 1 if side == "L" else -1, direction)
                )
    print(f"Max hair anchor error {anchor * 1e3:.6f} mm")
    print("Heel visibility", [f"{v:.2%}" for v in visible])
    check(len(visible) == 24 and min(visible) > 0.4, "Hidden stance heel")


def main():
    select_preview(TRACK)
    check(bpy.app.background, "Use a fresh Blender session")
    rig, body = bpy.data.objects[RIG], bpy.data.objects[COAT]
    structure(rig)
    rest = playback(rig, body)
    flight(rig)
    support(rig, body, rest, ruler(TRACK, STRIKE, 46), STRIKE, STRIKES)
    motion(rig, body, rest, START, END + 1 - START, STRIKES)
    appearance(body, rest)
    print("Jump and landing checks passed")


if __name__ == "__main__":
    main()
