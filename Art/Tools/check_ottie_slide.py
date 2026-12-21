"""Check Ottie's editable slide, heel contacts and clearance in Blender."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_dodge import curves
from build_ottie_jump import GAUGE as JUMP_BAR
from build_ottie_slide import (
    CAMERA,
    END,
    GAUGE,
    SLIDE,
    START,
    STRIKE,
    TRACK,
    view,
)
from check_ottie import check
from check_ottie_dodge import edit_strips, motion, support
from check_ottie_jump import seam
from check_ottie_ready import state
from check_ottie_rig import coat_follows, evaluated, positions, show_groom, structure
from check_ottie_run import heel_visibility, sample
from ottie_poses import prepare_pose, test_pose
from ottie_preview import select_preview
from ottie_rig import COAT, RIG
from render_ottie_motion import ruler
from render_ottie_rig import detail, studio, vertices

STRIKES = [(740, "R"), (752, "L"), (764, "R"), (812, "R"), (824, "L")]
GLIDES = [(775, 812, "L"), (780, 806, "R")]


def playback(rig, body):
    scene = bpy.context.scene
    anim = rig.animation_data
    check(scene.render.fps / scene.render.fps_base == 60, "Frame rate")
    check((scene.frame_start, scene.frame_end) == (1, 829), "Timeline")
    check(
        scene.use_preview_range
        and (scene.frame_preview_start, scene.frame_preview_end) == (734, 829),
        "Preview",
    )
    check(scene.frame_current == 734 and scene.camera.name == CAMERA, "Opening camera")
    check(
        anim.use_nla and not anim.action and not scene.is_nla_tweakmode, "NLA playback"
    )
    check(sum(bool(i.packed_file) for i in bpy.data.images) == 23, "Packed maps")
    check(sum(bool(a.asset_data) for a in bpy.data.actions) == 11, "Pose shelf")
    run, slide = bpy.data.actions["Run"], bpy.data.actions["Slide"]
    check(not slide.use_cyclic and tuple(slide.frame_range) == (1, 73), "Slide range")
    check(len(curves(slide)) == len(curves(run)), "Control count")
    for c in curves(slide):
        check(
            c.is_valid
            and not c.modifiers
            and c.keyframe_points[0].co.x == 1
            and (len(c.keyframe_points) == 1 or c.keyframe_points[-1].co.x == 73),
            c.data_path,
        )
    seam(run, slide)
    seam(slide, run)
    track = anim.nla_tracks[TRACK]
    segments = (
        (run, 734, 752, 7, "Reach"),
        (slide, 752, 824, 1, "Slide"),
        (run, 824, 830, 1, "Wink"),
    )
    check(len(track.strips) == 3 and not track.mute, "Preview strips")
    saved = {}
    for f in range(734, 831):
        sample(f)
        saved[f] = state(rig)
        check(scene.camera.name == CAMERA, f"Shot at {f}")
    check(np.max(np.abs(saved[734] - saved[830])) < 1e-5, "Loop key")
    anim.use_nla = False
    test_pose(rig, "Rest")
    rest = positions(body)
    worst = 0
    for strip, (a, start, end, phase, pose) in zip(track.strips, segments):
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
    sample(START)
    edit_strips(
        rig, saved, TRACK, [("Slide", SLIDE, (12, 15, 23, 28, 42, 54, 60, 63, 71))]
    )
    print(
        f"96 frames and closing key, peak channel or matrix difference {worst:.8f}",
        flush=True,
    )
    return rest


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
    scene = bpy.context.scene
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
    scene.timeline_markers.clear()
    margins = dict.fromkeys(("slide", "front", "profile", "chase"), 1.0)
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
    loc, rot, size = views["slide"]
    check(
        np.allclose(camera.location, loc, atol=1e-6)
        and np.allclose(camera.rotation_euler.to_matrix(), rot, atol=1e-6)
        and abs(camera.data.ortho_scale - size) < 1e-6,
        "Saved camera differs from review",
    )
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
    visible = []
    anchor = 0
    for f in range(START, END + 1):
        sample(f)
        anchor = max(anchor, coat_follows())
        for start, side in STRIKES:
            if start <= f <= start + 3:
                visible.append(
                    heel_visibility(body, rest, 1 if side == "L" else -1, direction)
                )
    print(f"Peak strand anchor error {anchor * 1e3:.6f} mm")
    print("Running heel visibility", [f"{v:.2%}" for v in visible])
    check(len(visible) == 20 and min(visible) > 0.4, "Hidden running heel")


def main():
    select_preview(TRACK)
    check(bpy.app.background, "Use a fresh Blender session")
    rig, body = bpy.data.objects[RIG], bpy.data.objects[COAT]
    structure(rig)
    rest = playback(rig, body)
    marks = ruler("Slide", STRIKE, 48)
    support(rig, body, rest, marks, STRIKE, STRIKES)
    glide(rig, body, rest, marks)
    motion(rig, body, rest, START, END + 1 - START, STRIKES, GLIDES)
    appearance(rig, body, rest)
    print("Feet-first slide checks passed")


if __name__ == "__main__":
    main()
