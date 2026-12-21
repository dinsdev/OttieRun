"""Exercise the two saved side steps and their transitions in Blender background."""

import sys
from itertools import pairwise
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_dodge import (
    CAMERA,
    DURATION,
    END,
    GROUND,
    START,
    STEPS,
    TRACK,
    curves,
)
from build_ottie_run import CAMERAS
from check_ottie import check
from check_ottie_ready import state
from check_ottie_rig import (
    HEAD,
    check_self,
    coat_follows,
    contacts,
    geometry,
    positions,
    show_groom,
    structure,
)
from check_ottie_run import heel_visibility, sample
from ottie_poses import prepare_pose, test_pose
from ottie_preview import select_preview
from ottie_rig import COAT, RIG, SIDES
from render_ottie_dodge import wide
from render_ottie_rig import studio, vertices


def playback(rig, body):
    scene = bpy.context.scene
    anim = rig.animation_data
    check(scene.render.fps / scene.render.fps_base == 60, "Playback rate")
    check((scene.frame_start, scene.frame_end) == (1, 625), "Timeline")
    check(
        scene.use_preview_range
        and (scene.frame_preview_start, scene.frame_preview_end) == (506, 625),
        "Preview",
    )
    check(scene.frame_current == 506 and scene.camera.name == CAMERA, "Opening shot")
    check(
        anim.use_nla and not anim.action and not scene.is_nla_tweakmode, "NLA playback"
    )
    check(sum(bool(i.packed_file) for i in bpy.data.images) == 23, "Packed images")
    check(sum(bool(a.asset_data) for a in bpy.data.actions) == 11, "Pose shelf")
    track = anim.nla_tracks[TRACK]
    check(len(track.strips) == 5 and not track.mute, "Five preview strips")
    run = bpy.data.actions["Run"]

    def keys(act):
        return {(c.data_path, c.array_index) for c in curves(act)}

    for name, f, phase, _ in STEPS:
        strip = track.strips[name]
        a = strip.action
        check(
            a.name == name and not a.use_cyclic and tuple(a.frame_range) == (1, 37),
            name,
        )
        check(
            (strip.frame_start, strip.frame_end) == (f, f + DURATION)
            and strip.scale == 1
            and strip.repeat == 1,
            name + " timing",
        )
        check(keys(a) == keys(run), name + " controls")
        for c in curves(a):
            check(c.is_valid and not c.modifiers, c.data_path)
            original = curves(run).find(c.data_path, index=c.array_index)
            for t in (0, DURATION):
                check(
                    abs(c.evaluate(t + 1) - original.evaluate(t + phase)) < 1e-6,
                    name + " cut " + c.data_path,
                )
                # Compare slopes in the travel direction at both ends. At
                # 1/1024 frame this allows for single-precision evaluation.
                dt = (-1 if t else 1) / 1024
                change = c.evaluate(t + 1 + dt) - c.evaluate(t + 1)
                baseline = original.evaluate(t + phase + dt) - original.evaluate(
                    t + phase
                )
                check(abs(change - baseline) < 2e-6, name + " tangent " + c.data_path)
    saved = {}
    for f in range(START, END + 2):
        sample(f)
        saved[f] = state(rig)
        check(scene.camera.name == CAMERA, f"Shot {f}")
    check(np.allclose(saved[START], saved[END + 1], atol=1e-6), "Two-second loop")
    anim.use_nla = False
    test_pose(rig, "Rest")
    rest = positions(body)
    worst = 0
    for name, f, phase, pose in (
        ("Run", START, 13, "Reach"),
        ("Dodge Left", 524, 1, "Slide"),
        ("Dodge Right", 584, 1, "Wink"),
    ):
        prepare_pose(rig, pose)
        anim.action = bpy.data.actions[name]
        anim.action_slot = anim.action.slots[0]
        for t in range(121 if name == "Run" else DURATION + 1):
            if name == "Run" and any(
                start < f + t < start + DURATION for _, start, _, _ in STEPS
            ):
                continue
            sample(phase + t)
            delta = np.abs(state(rig) - saved[f + t]).max()
            check(
                delta < 1e-5, f"{name} frame {phase + t} differs at {f + t} by {delta}"
            )
            worst = max(worst, delta)
        anim.action = None
    anim.use_nla = True
    sample(START)
    edit_strips(
        rig,
        saved,
        TRACK,
        [(name, start, (9, 12, 18, 24)) for name, start, _, _ in STEPS],
    )
    print(
        f"120 frames and loop key, max control or matrix delta {worst:.8f}", flush=True
    )
    return rest


def edit_strips(rig, saved, track_name, events):
    """Check push, flight, landing and follow-through in the saved NLA editor."""
    scene = bpy.context.scene
    screen = bpy.data.screens["Animation"]
    editor = next(a for a in screen.areas if a.type == "NLA_EDITOR")
    region = next(r for r in editor.regions if r.type == "WINDOW")
    anim = rig.animation_data
    track = anim.nla_tracks[track_name]
    with bpy.context.temp_override(screen=screen, area=editor, region=region):
        for name, start, offsets in events:
            sample(start + offsets[0])
            anim.nla_tracks.active = track
            for strip in track.strips:
                strip.select = strip.name == name
            for editing in (True, False):
                if editing:
                    bpy.ops.nla.tweakmode_enter()
                else:
                    bpy.ops.nla.tweakmode_exit()
                check(scene.is_nla_tweakmode == editing, name + " edit mode")
                check(
                    anim.action == (bpy.data.actions[name] if editing else None), name
                )
                for t in offsets:
                    sample(start + t)
                    delta = np.abs(state(rig) - saved[start + t]).max()
                    check(
                        delta < 1e-5,
                        f"{name} shifted at {start + t}, editing={editing}",
                    )
    sample(min(saved))


def support(rig, body, rest, marks, zero, strikes):
    """Evaluate the same vertex over each interval of a rolling contact."""
    for start, side in strikes:
        sign = 1 if side == "L" else -1
        sole = (rest[:, 0] * sign > 0.04) & (rest[:, 2] < 0.055)
        foot = rig.pose.bones["Foot IK." + side]
        path = []
        for i in range(25):
            t = start + i / 8
            sample(t)
            belt = marks.matrix_world.translation.copy()
            check(abs(belt.y - 8 * (t - zero) / 60) < 2e-6, f"Speed at {t}")
            if i == 0:
                origin = foot.head - belt
            error = (foot.head - belt - origin).length
            check(error < 2e-6, f"Sliding target at {t}, {error * 1e3:.5f} mm")
            path.append(positions(body)[sole] - (belt.x, belt.y, 0))
        gap = np.abs(np.array(path)[:, :, 2].min(axis=1)).max()
        slip = 0
        for a, b in pairwise(path):
            k = np.argmin(a[:, 2] + b[:, 2])
            slip += np.linalg.norm(a[k, :2] - b[k, :2])
        print(
            f"{start} {side} | height error {gap * 1e3:.4f} mm, slip {slip * 1e3:.4f} mm"
        )
        check(gap < 0.00015 and slip < 0.0003, f"Planted sole {start}")


def motion(rig, body, rest, first, count, strikes, glides=()):
    pose = rig.pose.bones
    soles = {side: (s * rest[:, 0] > 0.04) & (rest[:, 2] < 0.115) for s, side in SIDES}
    arm = (np.abs(rest[:, 0]) > 0.207) & (rest[:, 2] > 0.26)
    for linear in (False, True):
        body.modifiers[0].use_deform_preserve_volume = not linear
        error = 0
        for q in range(count * 4):
            f = first + q / 4
            sample(f)
            g = geometry(body)
            label = f"Frame {f:g}, linear={linear}"
            check_self(label, g)
            check(g[0][:, 2].min() > -0.00015, label + " floor")
            root = rig.matrix_world @ pose["Root"].matrix
            check(np.allclose(root, np.eye(4), atol=1e-6), label + " root")
            neck = g[2].overlap(geometry(bpy.data.objects[HEAD])[2])
            check(neck, label + " detached head")
            joints = g[1][np.array(neck)[:, 0]]
            check(
                not arm[joints].any() and rest[joints, 2].min() > 0.51, label + " neck"
            )
            for side in "LR":
                a, b = pose["DEF-Foot." + side], pose["MCH-Ankle." + side]
                error = max(error, (a.head - b.head).length)
                check(error < 1e-5, label + " missed ankle " + side)
                z = min(
                    g[0][soles[side], 2].min(),
                    *(
                        positions(bpy.data.objects[f"Toe {i}.{side}"])[:, 2].min()
                        for i in (1, 2, 3)
                    ),
                )
                stance = any(foot == side and t <= f <= t + 3 for t, foot in strikes)
                sliding = any(foot == side and a <= f <= b for a, b, foot in glides)
                check(
                    abs(z) < 0.00015 if stance or sliding else z > 0.00015,
                    f"{label} {side} height {z}",
                )
            if q % 4 == 0:
                contacts(label, g, extreme=not linear)
        print(
            f"Linear={linear}, {count * 4} samples, max ankle error {error * 1e3:.6f} mm",
            flush=True,
        )
    body.modifiers[0].use_deform_preserve_volume = True


def travel(rig):
    ground = bpy.data.objects[GROUND]
    camera = bpy.data.objects[CAMERA]
    lane = curves(ground.animation_data.action).find("location", index=0)
    check(lane is not None, "Missing lane travel curve")
    pose = rig.pose.bones
    for f in (1, 25, 289, 505):
        sample(f)
        check(ground.hide_render and ground.hide_viewport, f"Ruler visible at {f}")
    for name, start, _, sign in STEPS:
        path = []
        for q in range(DURATION * 4):
            f = start + q / 4
            sample(f)
            check(not ground.hide_render and not ground.hide_viewport, "Missing ruler")
            x, y, _ = ground.matrix_world.translation
            target = lane.evaluate(f)
            check(abs(x - target) < 1e-6, f"Stale lane position at {f}")
            check(abs(y - (f - START) * 8 / 60) < 2e-6, f"Belt position at {f}")
            check(
                abs(camera.matrix_world.translation.x - 0.38 * (1 + target)) < 1e-6,
                f"Lane camera at {f}",
            )
            world = -x
            path.append(world if sign == 1 else 2 - world)
        path = np.asarray(path)
        check(
            np.abs(path[:31]).max() < 1e-6 and np.abs(path[78:] - 2).max() < 1e-6,
            name + " range",
        )
        check(
            (np.diff(path[30:79]) > 0).all() and abs(path[54] - 1) < 1e-6,
            name + " crossing",
        )
        sample(start + 4)
        check(sign * pose["Face"].location.x > 0.06, name + " gaze")
        sample(start + 12)
        lean = sign * (pose["DEF-Head"].tail.x - pose["DEF-Hips"].head.x)
        check(lean > 0.17, name + " lean")
        tail = pose["DEF-Tail 06"]
        lag = sign * tail.tail.x
        sample(start + 18)
        check(lag < -0.25 and sign * tail.tail.x < -0.1, name + " tail lag")
        sample(start + 24)
        check(sign * tail.tail.x > 0.20, name + " tail follow-through")
        print(
            f"{name} | 2 m in 12 intervals, head leads by {lean:.3f} m, tail {lag:.3f} to {sign * tail.tail.x:.3f} m",
            flush=True,
        )


def appearance(body, rest):
    show_groom()
    margin = {name: 1 for name in (CAMERA, *CAMERAS[1:])}
    chase = bpy.data.objects[CAMERAS[2]]
    direction = chase.matrix_world.to_3x3() @ Vector((0, 0, 1))
    visibility = []
    anchor = 0
    for f in range(START, END + 1):
        sample(f)
        anchor = max(anchor, coat_follows())
        xyz = vertices()
        for name, previous in margin.items():
            cam = bpy.data.objects[name]
            mx = np.asarray(cam.matrix_world.inverted())
            uv = (xyz @ mx[:2, :3].T + mx[:2, 3]) / cam.data.ortho_scale
            margin[name] = min(previous, 0.5 - np.abs(uv).max())
        if (f - START) % 12 < 4:
            sign = -1 if (f - START) % 24 < 4 else 1
            visibility.append(heel_visibility(body, rest, sign, direction))
    print("Mesh margins", {k: f"{v:.2%}" for k, v in margin.items()})
    print(f"Max hair anchor error {anchor * 1e3:.6f} mm")
    print("Heel visibility", [f"{v:.1%}" for v in visibility])
    check(min(visibility) > 0.4, "Hidden heel")
    check(min(margin.values()) > 0.05, "Camera crop")


def wide_framing():
    """Fit the evaluated character to both 2:1 shots at the rendered cadence."""
    scene = bpy.context.scene
    scene.timeline_markers.clear()
    marks = bpy.data.objects[GROUND]
    margins = {"lanes": 1, "front": 1}
    with studio(960, 32):
        cam = scene.camera
        for i in range(240):
            sample(START + i / 2)
            xyz = vertices()
            for shot, previous in margins.items():
                wide(shot, 1 + marks.location.x)
                basis = np.asarray(cam.rotation_euler.to_matrix())
                size = cam.data.ortho_scale * np.array([1, 0.5])
                uv = (xyz - np.array(cam.location)) @ basis[:, :2] / size
                margins[shot] = min(previous, 0.5 - np.abs(uv).max())
    print("Wide mesh margins", {k: f"{v:.2%}" for k, v in margins.items()})
    check(min(margins.values()) > 0.05, "Wide camera crop")


def main():
    select_preview(TRACK)
    check(bpy.app.background, "Use a fresh Blender session")
    rig, body = bpy.data.objects[RIG], bpy.data.objects[COAT]
    structure(rig)
    rest = playback(rig, body)
    travel(rig)
    strikes = [(START + j * 12, "RL"[j % 2]) for j in range(10)]
    support(rig, body, rest, bpy.data.objects[GROUND], START, strikes)
    motion(rig, body, rest, START, 120, strikes)
    appearance(body, rest)
    wide_framing()
    print("Dodge checks passed")


if __name__ == "__main__":
    main()
