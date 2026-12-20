"""Exercise the saved Run in Blender background with automatic scripts disabled."""

import sys
from itertools import pairwise
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_run import BELT, CAMERAS, isolate_run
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
from ottie_poses import prepare_pose, test_pose
from ottie_rig import COAT, RIG, SIDES
from render_ottie_rig import vertices


def sample(t):
    bpy.context.scene.frame_set(int(t), subframe=t % 1)


def controls(rig):
    return np.array([b.matrix for b in rig.pose.bones if b.bone.use_deform])


def loop(rig, body):
    scene = bpy.context.scene
    check((scene.frame_start, scene.frame_end) == (1, 24), "Playback range")
    check(scene.render.fps / scene.render.fps_base == 60, "Frame rate")
    check(sum(bool(im.packed_file) for im in bpy.data.images) == 23, "Packed maps")
    action = rig.animation_data.action
    check(action.name == "Run" and action.use_cyclic, "Active cyclic action")
    check(tuple(action.frame_range) == (1, 25), "Action endpoints")
    curves = action.layers[0].strips[0].channelbags[0].fcurves
    for curve in curves:
        points = curve.keyframe_points
        check(curve.is_valid, curve.data_path)
        if len(points) == 1:
            continue
        start, end = points[0], points[-1]
        check(
            start.co.x == 1 and end.co.x == 25 and start.co.y == end.co.y,
            curve.data_path,
        )
        a, b = start.handle_right - start.co, end.co - end.handle_left
        check(abs(a.y / a.x - b.y / b.x) < 1e-5, f"Seam tangent {curve.data_path}")
        check(any(m.type == "CYCLES" for m in curve.modifiers), curve.data_path)
    sample(1)
    first = positions(body)
    start = controls(rig)
    sample(25)
    error = max_length(positions(body) - first)
    check(error < 1e-6 and np.allclose(controls(rig), start, atol=1e-6), "Loop seam")
    sample(9)
    flight = controls(rig)
    sample(33)
    check(np.allclose(controls(rig), flight, atol=1e-6), "Second period")
    # Some library poses key FK legs and change expression or move the glasses.
    # Start from those settings and verify that Run owns the required channels.
    for pose in ("Slide", "Reach", "Blink"):
        rig.animation_data.action = None
        prepare_pose(rig, pose)
        rig.animation_data.action = action
        sample(9)
        check(np.allclose(controls(rig), flight, atol=1e-6), f"Reset from {pose}")
        check(rig.pose.bones["Face"]["Blink"] == 0, "Blink reset")
    rig.animation_data.action = None
    test_pose(rig, "Rest")
    neutral = positions(body)
    rig.animation_data.action = action
    sample(1)
    print(
        f"{len(curves)} curves, endpoint mesh error {error * 1000:.6f} mm, three pose resets"
    )
    return neutral


def support(rig, body, rest):
    """Track the loaded point on the rolling sole in moving ground coordinates."""
    belt = bpy.data.objects[BELT]
    for sign, side in SIDES:
        sole = (sign * rest[:, 0] > 0.04) & (rest[:, 2] < 0.055)
        start = 1 if side == "L" else 13
        foot = rig.pose.bones["Foot IK." + side]
        path = []
        for i in range(25):
            t = start + i / 8
            sample(t)
            travel = belt.matrix_world.translation.y
            check(abs(travel - 8 * (t - 1) / 60) < 1e-6, f"Ground at {t}")
            path.append(positions(body)[sole] - (0, travel, 0))
            if i == 0:
                origin = foot.head.copy()
            offset = foot.head - origin - Vector((0, 8 * i / 480, 0))
            check(offset.length < 1e-6, f"Foot target slip {side} at {t}")
        path = np.asarray(path)
        gap = np.abs(path[:, :, 2].min(axis=1)).max()
        slip = 0
        for p, q in pairwise(path):
            # A rolling foot changes support vertices. Follow the same vertex
            # over each interval to avoid counting the roll as sliding.
            j = np.argmin(p[:, 2] + q[:, 2])
            slip += np.linalg.norm(q[j, :2] - p[j, :2])
        print(
            f"{side} | maximum floor error {gap * 1000:.4f} mm, accumulated slip {slip * 1000:.4f} mm"
        )
        check(gap < 0.00015 and slip < 0.0003, f"Planted sole {side}")


def motion(rig, body, rest):
    for linear in (False, True):
        body.modifiers[0].use_deform_preserve_volume = not linear
        for q in range(96):
            t = 1 + q / 4
            sample(t)
            label = f"Frame {t:g}, linear={linear}"
            g = geometry(body)
            check_self(label, g)
            check(g[0][:, 2].min() > -0.00015, f"{label} floor")
            root = rig.matrix_world @ rig.pose.bones["Root"].matrix
            check(np.allclose(np.asarray(root), np.eye(4), atol=1e-6), f"{label} root")
            neck = g[2].overlap(geometry(bpy.data.objects[HEAD])[2])
            check(
                neck and rest[g[1][np.array(neck)[:, 0]], 2].min() > 0.51,
                f"{label} head contact",
            )
            for sign, side in SIDES:
                foot = rig.pose.bones["DEF-Foot." + side]
                target = rig.pose.bones["MCH-Ankle." + side]
                check((foot.head - target.head).length < 1e-5, f"{label} ankle {side}")
                sole = (sign * rest[:, 0] > 0.04) & (rest[:, 2] < 0.115)
                z = min(
                    g[0][sole, 2].min(),
                    *(
                        positions(bpy.data.objects[f"Toe {j}.{side}"])[:, 2].min()
                        for j in (1, 2, 3)
                    ),
                )
                stance = 1 <= t <= 4 if sign == 1 else 13 <= t <= 16
                check(
                    abs(z) < 0.00015 if stance else z > 0.00015,
                    f"{label} {side} height {z}",
                )
            if q % 4 == 0:
                contacts(label, g, extreme=not linear)
        print(
            f"Linear={linear} | root, seams, contacts, IK and body clear at 96 samples",
            flush=True,
        )
    body.modifiers[0].use_deform_preserve_volume = True


def heel_visibility(body, rest, sign, direction):
    # Cast from the chase camera toward samples on the loaded heel.
    # Identify the first surface hit by its position on the neutral coat.
    heel = (sign * rest[:, 0] > 0.05) & (rest[:, 2] < 0.06) & (rest[:, 1] > 0)
    points, faces, tree = geometry(body)
    hits = [
        tree.ray_cast(Vector(p) + 2 * direction, -direction)[2] for p in points[heel]
    ]
    indices = [i for i in hits if i is not None]
    first = rest[faces[indices]].mean(axis=1)
    seen = (sign * first[:, 0] > 0.04) & (first[:, 2] < 0.071) & (first[:, 1] > -0.014)
    return seen.sum() / len(hits)


def appearance(rig, body, rest):
    """Check the render groom, framing and rear line of sight at playback frames."""
    show_groom()
    anchor = 0
    margin = {name: 1 for name in CAMERAS}
    chase = bpy.data.objects[CAMERAS[2]]
    direction = chase.matrix_world.to_3x3() @ Vector((0, 0, 1))
    tips = []
    visible = []
    for frame in range(1, 25):
        sample(frame)
        anchor = max(anchor, coat_follows())
        tips.append(rig.pose.bones["DEF-Tail 06"].tail.x)
        xyz = vertices()
        for name in CAMERAS:
            cam = bpy.data.objects[name]
            view = np.asarray(cam.matrix_world.inverted())
            uv = (xyz @ view[:2, :3].T + view[:2, 3]) / cam.data.ortho_scale
            margin[name] = min(margin[name], 0.5 - np.abs(uv).max())
        if frame not in (1, 2, 3, 4, 13, 14, 15, 16):
            continue
        sign = 1 if frame < 13 else -1
        visible.append(heel_visibility(body, rest, sign, direction))
    print(f"Groom max anchor error {anchor * 1000:.6f} mm")
    print("Minimum mesh margins", {k: f"{v:.2%}" for k, v in margin.items()})
    print(
        f"Tail X {min(tips):.3f} to {max(tips):.3f} m, heel rays",
        [f"{v:.1%}" for v in visible],
    )
    check(min(margin.values()) > 0.05, "Review camera crop")
    check(min(tips) < -0.25 and max(tips) > 0.25, "Tail swing")
    check(min(visible) > 0.4, "Obscured stance heel")


def main():
    check(bpy.app.background, "Check in a fresh background session")
    isolate_run()
    rig, body = bpy.data.objects[RIG], bpy.data.objects[COAT]
    rest = loop(rig, body)
    structure(rig)
    support(rig, body, rest)
    motion(rig, body, rest)
    appearance(rig, body, rest)
    print("Ottie Run checks passed")


if __name__ == "__main__":
    main()
