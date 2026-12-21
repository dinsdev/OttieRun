"""Checks shared by actions that start from the running stride."""

from itertools import pairwise

import bpy
import numpy as np
from build_ottie_dodge import curves
from check_ottie import check
from check_ottie_dodge import edit_strips
from check_ottie_ready import state
from check_ottie_rig import coat_follows, positions, show_groom
from check_ottie_run import heel_visibility, sample
from ottie_poses import prepare_pose, test_pose
from render_ottie_rig import detail, studio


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


def playback(rig, body, track_name, camera, segments, *, loop=True, properties=()):
    """Compare every preview frame to its action, including both sides of cuts.

    Each segment gives the action name, scene start and exclusive stop,
    local first key, shelf pose to reset from and offsets to test in edit mode.
    """
    first, stop = segments[0][1], segments[-1][2]
    scene = bpy.context.scene
    anim = rig.animation_data
    check(scene.render.fps / scene.render.fps_base == 60, "Frame rate")
    check((scene.frame_start, scene.frame_end) == (1, stop - 1), "Timeline")
    check(
        scene.use_preview_range
        and (scene.frame_preview_start, scene.frame_preview_end) == (first, stop - 1),
        "Preview",
    )
    check(
        scene.frame_current == first and scene.camera.name == camera, "Opening camera"
    )
    check(
        anim.use_nla and not anim.action and not scene.is_nla_tweakmode, "NLA playback"
    )
    check(sum(bool(i.packed_file) for i in bpy.data.images) == 23, "Packed maps")
    check(sum(bool(a.asset_data) for a in bpy.data.actions) == 11, "Pose shelf")
    track = anim.nla_tracks[track_name]
    check(len(track.strips) == len(segments) and not track.mute, "Review strips")
    for left, right in pairwise(segments):
        check(left[2] == right[1], "Gap between strips")
        seam(bpy.data.actions[left[0]], bpy.data.actions[right[0]])
    run = bpy.data.actions["Run"]
    expected = {(c.data_path, c.array_index) for c in curves(run)}
    expected.update((f'["{key}"]', 0) for key in properties)
    actions = segments[1:-1] if loop else segments[1:]
    for name, start, end, _, _, _ in actions:
        a = bpy.data.actions[name]
        last = end - start + 1
        check(not a.use_cyclic and tuple(a.frame_range) == (1, last), name + " range")
        check(
            len(curves(a)) == len(expected)
            and {(c.data_path, c.array_index) for c in curves(a)} == expected,
            name + " channels",
        )
        for c in curves(a):
            check(
                c.is_valid
                and not c.modifiers
                and c.keyframe_points[0].co.x == 1
                and (len(c.keyframe_points) == 1 or c.keyframe_points[-1].co.x == last),
                c.data_path,
            )
    saved = {}
    for f in range(first, stop + 1):
        sample(f)
        saved[f] = state(rig)
        check(scene.camera.name == camera, f"Camera at {f}")
    if loop:
        check(np.max(np.abs(saved[first] - saved[stop])) < 1e-5, "Closing pose")
    else:
        for c in curves(bpy.data.actions[segments[-1][0]]):
            p = c.keyframe_points[-1]
            check(
                abs(p.handle_left.y - p.co.y) < 1e-6, "Moving end pose " + c.data_path
            )
    anim.use_nla = False
    test_pose(rig, "Rest")
    rest = positions(body)
    worst = 0
    for strip, (name, start, end, phase, pose, _) in zip(track.strips, segments):
        a = bpy.data.actions[name]
        check(
            strip.action == a
            and (strip.frame_start, strip.frame_end) == (start, end)
            and (strip.action_frame_start, strip.action_frame_end)
            == (phase, phase + end - start)
            and strip.scale == strip.repeat == 1
            and strip.extrapolation == "NOTHING",
            a.name + " timing",
        )
        prepare_pose(rig, pose)
        anim.action = a
        anim.action_slot = a.slots[0]
        for f in range(start, end + 1):
            sample(phase + f - start)
            delta = np.abs(saved[f] - state(rig)).max()
            check(delta < 1e-5, f"{a.name} mismatch at {f} by {delta}")
            worst = max(worst, delta)
        anim.action = None
    anim.use_nla = True
    sample(first)
    edit_strips(
        rig,
        saved,
        track_name,
        [
            (name, start, offsets)
            for name, start, _, _, _, offsets in segments
            if offsets
        ],
    )
    print(
        f"{stop - first} frames and closing key, peak channel or matrix difference {worst:.8f}",
        flush=True,
    )
    return rest


def cameras(camera_name, view, hero):
    """Check the saved camera against the renderer and return projection data."""
    scene = bpy.context.scene
    scene.timeline_markers.clear()
    views = {}
    with studio(896, 24):
        for name in (hero, "front", "profile", "chase"):
            detail(*view(name))
            cam = scene.camera
            views[name] = (
                np.array(cam.location),
                np.asarray(cam.rotation_euler.to_matrix()),
                cam.data.ortho_scale,
            )
    camera = bpy.data.objects[camera_name]
    loc, rot, size = views[hero]
    check(
        np.allclose(camera.location, loc, atol=1e-6)
        and np.allclose(camera.rotation_euler.to_matrix(), rot, atol=1e-6)
        and abs(camera.data.ortho_scale - size) < 1e-6,
        "Saved camera differs from review",
    )
    return views


def groom(body, rest, direction, start, end, strikes):
    """Inspect every strand and cast rays to each loaded heel before hair."""
    show_groom()
    visible = []
    anchor = 0
    for f in range(start, end + 1):
        sample(f)
        anchor = max(anchor, coat_follows())
        for strike, side in strikes:
            if strike <= f <= strike + 3:
                visible.append(
                    heel_visibility(body, rest, 1 if side == "L" else -1, direction)
                )
    print(f"Max hair anchor error {anchor * 1e3:.6f} mm")
    print("Heel visibility", [f"{v:.2%}" for v in visible])
    check(len(visible) == 4 * len(strikes) and min(visible) > 0.4, "Hidden stance heel")
