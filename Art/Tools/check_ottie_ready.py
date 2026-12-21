"""Reopen the saved clips, compare timeline and actions, then check the motion."""

import sys
from pathlib import Path

import bpy
import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_ready import CAMERAS, END, FPS, FRAMES, GRIP, IDLE, READY, START, TRACK
from build_ottie_run import CAMERAS as RUN_CAMERAS
from check_ottie import check
from check_ottie_rig import (
    HEAD,
    check_self,
    coat_follows,
    contacts,
    geometry,
    max_length,
    positions,
    show_groom,
    structure,
)
from check_ottie_run import controls as deform_matrices
from check_ottie_run import sample
from ottie_poses import POSES, channels, controls, prepare_pose, test_pose
from ottie_preview import select_preview
from ottie_rig import COAT, RIG
from render_ottie_rig import vertices


def endpoints(action, duration, paths):
    check(tuple(action.frame_range) == (1, duration + 1), action.name + " range")
    check(action.use_cyclic == (action.name != "Ready"), action.name + " repeat")
    curves = action.layers[0].strips[0].channelbags[0].fcurves
    check(
        {(c.data_path, c.array_index) for c in curves} == paths,
        action.name + " controls",
    )
    result = {}
    for c in curves:
        a, b = c.keyframe_points[0], c.keyframe_points[-1]
        check(c.is_valid and a.co.x == 1, c.data_path)
        check(a.co.y == b.co.y, "Unmatched values " + c.data_path)
        slope = 0
        if len(c.keyframe_points) > 1:
            check(b.co.x == duration + 1, c.data_path)
            check(
                any(m.type == "CYCLES" for m in c.modifiers) == action.use_cyclic,
                c.data_path,
            )
            u, v = a.handle_right - a.co, b.co - b.handle_left
            slope = u.y / u.x
            check(abs(slope - v.y / v.x) < 1e-5, "Unmatched tangents " + c.data_path)
        result[c.data_path, c.array_index] = (a.co.y, slope)
    return result


def state(rig):
    """Capture bone controls and scalar properties keyed on the rig itself."""
    return np.concatenate(
        [
            deform_matrices(rig).ravel(),
            [v for b in controls(rig) for _, _, v in channels(b)],
            [v for v in rig.values() if isinstance(v, (float, int))],
        ]
    )


def playback(rig, body):
    scene = bpy.context.scene
    anim = rig.animation_data
    check(scene.render.fps / scene.render.fps_base == FPS, "Playback rate")
    check((scene.frame_start, scene.frame_end) == (1, END), "Timeline")
    check(
        scene.use_preview_range
        and (scene.frame_preview_start, scene.frame_preview_end)
        == (START["Idle"], END),
        "Preview range",
    )
    check(
        scene.frame_current == START["Idle"] and scene.camera.name == CAMERAS[0],
        "Opening shot",
    )
    check(
        anim.use_nla and anim.action is None and not scene.is_nla_tweakmode,
        "Preview strips",
    )
    check(sum(bool(i.packed_file) for i in bpy.data.images) == 23, "Packed maps")
    check(
        all(
            bpy.data.actions[f"{i:02d} {name}"].asset_data
            for i, name in enumerate(POSES)
        ),
        "Pose shelf",
    )
    paths = {
        (b.path_from_id() + p, i)
        for b in controls(rig)
        if b.name != "Root"
        for p, i, _ in channels(b)
    }
    clips = {"Run": FRAMES, "Idle": IDLE, "Ready": READY}
    seams = {}
    saved = {}
    for name, duration in clips.items():
        strip = anim.nla_tracks["Run" if name == "Run" else TRACK].strips[name]
        check(
            strip.action == bpy.data.actions[name]
            and (strip.frame_start, strip.frame_end)
            == (START[name], START[name] + duration),
            name + " strip",
        )
        seams[name] = endpoints(strip.action, duration, paths)
        for f in range(START[name], START[name] + duration):
            sample(f)
            saved[f] = state(rig)
    for key, start in seams["Idle"].items():
        check(
            np.allclose(start, seams["Ready"][key], atol=1e-7), f"Idle to Ready {key}"
        )
    sample(END + 1)
    check(np.allclose(state(rig), saved[START["Idle"]], atol=1e-6), "Return to Idle")
    anim.use_nla = False
    test_pose(rig, "Rest")
    rest = positions(body)
    worst = 0
    for name, duration in clips.items():
        prepare_pose(rig, {"Run": "Reach", "Idle": "Slide", "Ready": "Wink"}[name])
        anim.action = bpy.data.actions[name]
        anim.action_slot = anim.action.slots[0]
        for t in range(duration):
            sample(t + 1)
            diff = np.max(np.abs(state(rig) - saved[START[name] + t]))
            check(diff < 1e-5, f"{name} differs at local frame {t + 1} by {diff}")
            worst = max(worst, diff)
            if t == 0:
                initial = positions(body)
        sample(duration + 1)
        check(max_length(positions(body) - initial) < 1e-6, name + " seam")
        if name == "Idle":
            sample(duration + 79)
            check(
                np.allclose(state(rig), saved[START[name] + 78], atol=1e-6),
                "Second breath cycle",
            )
        anim.action = None
    anim.use_nla = True
    sample(START["Idle"])
    print(
        f"Compared {END} timeline frames to isolated actions, max channel or matrix delta {worst:.8f}",
        flush=True,
    )
    return rest


def grip(t, g, rest):
    """Measure both temples in world space, also during release."""
    return paw_gaps(t, g, rest, "LR" if GRIP[0] <= t <= GRIP[1] else "")


def paw_gaps(t, g, rest, holding):
    """Check both paws for clipping and measure each intended grip."""
    gaps = []
    for sign, side in ((1, "L"), (-1, "R")):
        pts, _, temple = geometry(bpy.data.objects["Temple." + side])
        thumb = geometry(bpy.data.objects["Thumb." + side])[2]
        nearby = {"Temple": temple}
        for name in ("Orbit", "Hinge", "Ruff 1", "Ruff 2", "Ruff 3"):
            nearby[name] = geometry(bpy.data.objects[name + "." + side])[2]
        for name, surface in nearby.items():
            check(
                not g[2].overlap(surface) and not thumb.overlap(surface),
                f"{name} clips paw {side} at {t}",
            )
        if side in holding:
            _, _, i, distance = min(
                (g[2].find_nearest(p) for p in pts), key=lambda hit: hit[3]
            )
            x, _, z = rest[g[1][i]].mean(axis=0)
            check(sign * x > 0.2 and z < 0.41, f"Wrong hand on {side} at {t}")
            check(distance < 0.001, f"Missed temple {side} at {t}")
            gaps.append(distance)
    return gaps


def motion(rig, body, rest):
    sole = rest[:, 2] < 1e-7
    check(sole.any(), "Ground contacts")
    arm = (np.abs(rest[:, 0]) > 0.207) & (rest[:, 2] > 0.26)
    for linear in (False, True):
        body.modifiers[0].use_deform_preserve_volume = not linear
        drift = 0
        gaps = []
        steps = 0
        for f in range(START["Idle"], END + 1):
            # Extra samples on the approach, lift and release.
            count = 4 if 20 <= f - START["Ready"] < 80 else 1
            for q in range(count):
                frame = f + q / count
                sample(frame)
                label = f"Frame {frame:g}, linear={linear}"
                g = geometry(body)
                check_self(label, g)
                drift = max(drift, max_length(g[0][sole] - rest[sole]))
                check(
                    drift < 1e-6 and g[0][:, 2].min() > -0.000001,
                    label + " planted feet",
                )
                root = rig.matrix_world @ rig.pose.bones["Root"].matrix
                check(np.allclose(root, np.eye(4), atol=1e-6), label + " root")
                neck = g[2].overlap(geometry(bpy.data.objects[HEAD])[2])
                check(neck, label + " detached head")
                joints = g[1][np.asarray(neck)[:, 0]]
                check(
                    not arm[joints].any() and rest[joints, 2].min() > 0.51,
                    label + " arm or chest touches head",
                )
                for side in "LR":
                    foot = rig.pose.bones["DEF-Foot." + side]
                    goal = rig.pose.bones["MCH-Ankle." + side]
                    check(
                        (foot.head - goal.head).length < 1e-5, label + " foot " + side
                    )
                if q == 0:
                    contacts(label, g, extreme=not linear)
                if count > 1:
                    gaps.extend(grip(frame - START["Ready"], g, rest))
                steps += 1
            if f % 120 == 0:
                print(f"Linear={linear} through {f}", flush=True)
        print(
            f"Linear={linear} | {steps} samples, max sole drift {drift * 1000:.6f} mm, {len(gaps)} grip measurements {min(gaps) * 1000:.4f} to {max(gaps) * 1000:.4f} mm",
            flush=True,
        )
    body.modifiers[0].use_deform_preserve_volume = True


def appearance(rig):
    show_groom()
    anchor = 0
    margin = {name: 1 for name in (*CAMERAS, *RUN_CAMERAS[1:])}
    scene = bpy.context.scene
    for f in range(START["Idle"], END + 1):
        sample(f)
        anchor = max(anchor, coat_follows())
        xyz = vertices()
        shot = CAMERAS[int(f >= START["Ready"])]
        check(scene.camera.name == shot, f"Camera at {f}")
        for name in (shot, *RUN_CAMERAS[1:]):
            cam = bpy.data.objects[name]
            mx = np.asarray(cam.matrix_world.inverted())
            uv = (xyz @ mx[:2, :3].T + mx[:2, 3]) / cam.data.ortho_scale
            uv -= (cam.data.shift_x, cam.data.shift_y)
            borders = [uv.min(axis=0)[0] + 0.5, 0.5 - uv.max()]
            # The lens starts waist up. Check the lower edge after pulling back.
            if name != CAMERAS[1] or f >= START["Ready"] + 87:
                borders.append(uv[:, 1].min() + 0.5)
            margin[name] = min(margin[name], *borders)
            check(margin[name] > 0.05, f"Crop at {f} on {name}, {margin[name]:.2%}")
        face = rig.pose.bones["Face"]
        # Ottie faces -Y at rest. Measure the evaluated head, including the
        # turn contributed by the spine, chest and neck above planted feet.
        head = rig.pose.bones["DEF-Head"]
        turn = head.matrix.to_3x3() @ head.bone.matrix_local.to_3x3().inverted()
        forward = -turn.col[1]
        if START["Ready"] + 115 <= f <= START["Ready"] + 169:
            check(forward.y > 0.5 and forward.x < -0.5, f"Lost look back at {f}")
        if f < START["Ready"] or f == END:
            check(forward.y < -0.9, f"Lost forward gaze at {f}")
        if f == START["Ready"] + 47:
            check(
                face["Blink"] == 1 and rig.pose.bones["Glasses"].location.z > 0.008,
                "Lift",
            )
        if f == START["Ready"] + 155:
            check(
                face["Wink.R"] == 1
                and face["Wink.L"] == 0
                and face["Blink"] == 0
                and face["Smile"] > 0.9,
                "Wink",
            )
        if f % 120 == 0:
            print("Groom and framing through", f, flush=True)
    print(f"Max hair anchor error {anchor * 1000:.6f} mm")
    print("Mesh margins", {k: f"{v:.2%}" for k, v in margin.items()})


def main():
    select_preview(TRACK)
    check(bpy.app.background, "Run in a fresh background session")
    rig, body = bpy.data.objects[RIG], bpy.data.objects[COAT]
    structure(rig)
    rest = playback(rig, body)
    motion(rig, body, rest)
    appearance(rig)
    print("Idle and Ready checks passed")


if __name__ == "__main__":
    main()
