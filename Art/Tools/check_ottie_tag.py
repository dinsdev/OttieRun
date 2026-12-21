"""Check the stop, the acting beats, the one-hand grip and all review shots."""

import sys
from itertools import pairwise
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_dodge import GROUND, curves
from build_ottie_jump import GAUGE as JUMP_BAR
from build_ottie_slide import GAUGE as SLIDE_BAR
from build_ottie_tag import CAMERA, END, START, TAP, TRACK, view
from build_ottie_trip import GAUGE as TRIP_BAR
from check_ottie import check
from check_ottie_dodge import motion
from check_ottie_motion import groom, playback
from check_ottie_ready import paw_gaps
from check_ottie_rig import check_self, geometry, max_length, positions, structure
from check_ottie_run import sample
from ottie_preview import select_preview
from ottie_rig import COAT, RIG
from render_ottie_rig import detail, studio, vertices
from render_ottie_tag import ruler

SEGMENTS = (
    ("Run", 928, 946, 7, "Reach", ()),
    ("Tag", 946, 1108, 1, "Slide", (2, 10, 21, 31, 46, 85, 110, 122, 146, 161)),
)
STRIKES = [(934, "R"), (946, "L"), (956, "R"), (967, "L"), (977, "R")]
PLANTS = [(956, 961, "R"), (967, 1108, "L"), (977, 1108, "R")]


def ground(rig, body, rest):
    """Follow the rolling soles in the frame of the rendered floor marks."""
    marks = ruler()
    orange = [
        p.center for p in marks.data.polygons if p.material_index and p.center.x < 0
    ]
    check(len(orange) == 7, "Orange mark count")
    for i in range((980 - START) * 8 + 1):
        f = START + i / 8
        sample(f)
        t = min(f, 971) - 946
        y = (t - max(0, t - 3) ** 2 / 44) * 8 / 60
        check(abs(marks.matrix_world.translation.y - y) < 2e-6, f"Floor at {f}")

    for (start, side), last in zip(STRIKES, (937, 949, 961, 971, 978), strict=True):
        sign = 1 if side == "L" else -1
        sole = (rest[:, 0] * sign > 0.04) & (rest[:, 2] < 0.055)
        foot = rig.pose.bones["Foot IK." + side]
        path = []
        for i in range((last - start) * 8 + 1):
            f = start + i / 8
            sample(f)
            floor = marks.matrix_world.translation
            local = foot.head - floor
            if not i:
                origin = local
                check(
                    min(abs(local.y - p.y) for p in orange) < 2e-6,
                    f"Missed mark at {start}",
                )
            check((local - origin).length < 2e-6, f"Foot target sliding at {f}")
            path.append(positions(body)[sole] - (0, floor.y, 0))
        height = np.abs(np.asarray(path)[:, :, 2].min(axis=1)).max()
        slip = 0
        for a, b in pairwise(path):
            k = np.argmin(a[:, 2] + b[:, 2])
            slip += np.linalg.norm(a[k, :2] - b[k, :2])
        print(
            f"{start} {side} | height {height * 1000:.4f} mm, slip {slip * 1000:.4f} mm",
            flush=True,
        )
        check(height < 0.00015 and slip < 0.0003, f"Foot contact at {start}")

    # After the belt stops, compare every flat sole point to its first plant.
    for sign, side, first in ((1, "L", 971), (-1, "R", 978)):
        sole = (rest[:, 0] * sign > 0.04) & (rest[:, 2] < 1e-7)
        check(sole.any(), "Missing sole points")
        sample(first)
        fixed = positions(body)[sole]
        drift = 0
        for i in range((1108 - first) * 4 + 1):
            f = first + i / 4
            sample(f)
            drift = max(drift, max_length(positions(body)[sole] - fixed))
            check(
                abs(marks.matrix_world.translation.y - 28 / 15) < 2e-6,
                f"Belt creep at {f}",
            )
        print(
            f"{side} plant through 1108 | peak drift {drift * 1000:.6f} mm", flush=True
        )
        check(drift < 1e-6, f"Planted foot {side} moved")


def acting(rig):
    """Measure posed bones as well as the face controls at each beat."""
    pose = rig.pose.bones
    right = pose["DEF-Shoulder.R"]
    left = pose["DEF-Shoulder.L"]
    face = pose["Face"]
    tail = pose["DEF-Tail 06"]
    skull = pose["DEF-Head"]

    def forward():
        turn = skull.matrix.to_3x3() @ skull.bone.matrix_local.to_3x3().inverted()
        return -turn.col[1]

    sample(946)
    shoulder = right.head.copy()
    level = left.head.z - shoulder.z
    sample(949)
    dip = left.head.z - right.head.z - level
    print(
        f"Right shoulder {tuple(round(x, 4) for x in shoulder)} m, dip relative to left {dip * 1000:.2f} mm"
    )
    check(dip > 0.08 and right.head.z < shoulder.z, "No dip on the tapped side")
    for f in (950, 951, 952):
        sample(f)
        check(face["Blink"] > 0.98, f"Missing blink at {f}")
    sample(960)
    paws = [pose["DEF-Paw." + side].tail.copy() for side in "LR"]
    span = paws[0].x - paws[1].x
    print(f"Paw span {span:.4f} m, heights {paws[0].z:.4f} and {paws[1].z:.4f} m")
    check(
        span > 0.7 and min(p.z for p in paws) > max(right.head.z, left.head.z) + 0.09,
        "Paws did not spring up",
    )
    check(
        face["Blink"] < 0.04 and face["Smile"] < 0 and face["Open"] > 0.8, "No surprise"
    )
    heights = []
    for f in range(946, 980):
        sample(f)
        heights.append(tail.tail.z)
    low = min(heights[:10])
    high = max(heights[10:20])
    rebound = min(heights[20:29])
    print(f"Tail tip heights {low:.3f}, {high:.3f}, {rebound:.3f} m")
    check(
        high > max(low, rebound) + 0.12 and max(heights[29:]) > rebound + 0.04,
        "Tail lost its bounce",
    )
    sample(970)
    check(face.location.x < -0.09 and forward().y < -0.8, "Pupils should lead the turn")
    for f in (*range(990, 1006), *range(1090, 1109)):
        sample(f)
        check(forward().x < -0.25 and forward().y > 0.6, f"Lost look back at {f}")
    sample(999)
    check(face["Smile"] < 0.05, "Grin before recognition")
    sample(1014)
    check(face.location.z < -0.03 and face["Smile"] > 0.2, "Missing shy glance down")
    sample(1108)
    check(
        face["Smile"] > 0.9 and face["Open"] > 0.4 and face["Blink"] < 0.08, "End smile"
    )
    check(
        abs(pose["Glasses"].location.z) < 1e-6
        and right.head.z > pose["DEF-Paw.R"].tail.z,
        "No release",
    )


def expression(rig):
    """The gasp belongs to Tag alone. Check the animated mouth, including the turn."""
    curve = curves(bpy.data.actions["Tag"]).find('["Gasp"]')
    pieces = [
        bpy.data.objects[name]
        for name in ("Smile.L", "Smile.R", "Inside smile", "Tongue")
    ]
    for f in (960, 1, 25, 336, 444, 506, 681, 792, 879, 927, 945, 1020, 1108):
        sample(f)
        check(rig["Gasp"] == float(f == 960), f"Unexpected gasp at {f}")
    for q in range(4 * 74 + 1):
        f = 946 + q / 4
        sample(f)
        amount = curve.evaluate(f - 945)
        for obj in pieces:
            key = obj.data.shape_keys.key_blocks["Gasp"]
            check(abs(key.value - amount) < 1e-6, f"{obj.name} shape at {f}")
            check_self(f"{obj.name} at {f}", geometry(obj))
        if f in (946, 960):
            # Measure the mouth in the head's local frame during the nod.
            head = rig.pose.bones["DEF-Head"]
            inverse = np.array(head.bone.matrix_local @ head.matrix.inverted())
            width = np.ptp(positions(pieces[2]) @ inverse[0, :3])
            check(width > 0.14 if f == 946 else width < 0.09, f"Mouth width at {f}")
            print(f"Inside smile at {f} | {width * 1000:.1f} mm wide", flush=True)


def touch(rig, body, rest):
    """Check the moving right temple and both cheeks in both skinning modes."""
    glasses = rig.pose.bones["Glasses"]
    shoulder = rig.pose.bones["Shoulder.R"]
    for linear in (False, True):
        body.modifiers[0].use_deform_preserve_volume = not linear
        gaps = []
        lift = []
        for q in range(4 * (1108 - 946) + 1):
            f = 946 + q / 4
            sample(f)
            hold = 1047 <= f <= 1066
            gaps.extend(paw_gaps(f, geometry(body), rest, "R" if hold else ""))
            if hold:
                z = glasses.location.z
                lift.append((z, f))
                check(abs(shoulder.location.z - 0.058 - z) < 1e-6, f"Lost grip at {f}")
            if f <= 1050 or f >= 1088:
                check(
                    abs(glasses.location.z) < 1e-6,
                    f"Premature lift or late release at {f}",
                )
        check(len(gaps) == 77 and min(gaps) > 0, "Right paw grip")
        peak, frame = max(lift)
        check(0.008 < peak < 0.009 and frame == 1056, "Missing glasses lift")
        print(
            f"Linear={linear} | {len(gaps)} right temple gaps {min(gaps) * 1000:.4f} to {max(gaps) * 1000:.4f} mm, lift {peak * 1000:.2f} mm",
            flush=True,
        )
    body.modifiers[0].use_deform_preserve_volume = True


def appearance(rig, body, rest):
    """Compare silhouettes at quarter frames. The close-ups crop below the chest."""
    scene = bpy.context.scene
    scene.timeline_markers.clear()
    props = [bpy.data.objects[name] for name in (JUMP_BAR, SLIDE_BAR, TRIP_BAR, GROUND)]
    count = 4 * (END + 1 - START)
    with studio(896, 24):

        def projection(shot, t=0):
            detail(*view(shot, t))
            cam = scene.camera
            return (
                np.array(cam.location),
                np.array(cam.rotation_euler.to_matrix()),
                cam.data.ortho_scale,
            )

        cameras = {shot: projection(shot) for shot in ("profile", "chase")}
        portraits = [projection("front", START + q / 4 - TAP) for q in range(count)]
    direction = Vector(cameras["chase"][1][:, 2])
    hero = bpy.data.objects[CAMERA]
    margins = dict.fromkeys(("tag", "front", "turn", *cameras), 1.0)
    road = []
    for q, portrait in enumerate(portraits):
        f = START + q / 4
        sample(f)
        check(
            all(o.hide_render and o.hide_viewport for o in props),
            f"Earlier studio prop at {f}",
        )
        road.append(tuple(rig.pose.bones["DEF-Tail 06"].tail))
        world = np.array(hero.matrix_world)
        cameras["tag"] = (world[:3, 3], world[:3, :3], hero.data.ortho_scale)
        shot = "front" if f < 978 else "turn"
        cameras[shot] = portrait
        xyz = vertices()
        for name in ("tag", "profile", "chase", shot):
            loc, rot, scale = cameras[name]
            points = xyz
            if name in ("front", "turn"):
                points = xyz[xyz[:, 2] > 0.65]
            uv = (points - loc) @ rot[:, :2] / scale
            margins[name] = min(margins[name], 0.5 - np.abs(uv).max())
    speed = np.linalg.norm(np.diff(road, axis=0), axis=1).max() * 4
    print("Full body and close-up margins", {k: f"{v:.2%}" for k, v in margins.items()})
    print(f"Peak tail speed {speed * 1000:.3f} mm per frame", flush=True)
    check(speed < 0.16, "Tail snaps")
    check(min(margins.values()) > 0.05, "Camera crop")
    groom(body, rest, direction, START, END, STRIKES)


def main():
    select_preview(TRACK)
    rig, body = bpy.data.objects[RIG], bpy.data.objects[COAT]
    structure(rig)
    rest = playback(
        rig, body, TRACK, CAMERA, SEGMENTS, loop=False, properties=("Gasp",)
    )
    acting(rig)
    expression(rig)
    ground(rig, body, rest)
    motion(rig, body, rest, START, END + 1 - START, STRIKES, PLANTS)
    touch(rig, body, rest)
    appearance(rig, body, rest)
    print("Tag checks passed")


if __name__ == "__main__":
    main()
