"""Check the film character through his actions. Read-only, in background.

    ... -P Art/Tools/check_ottie_film_animation.py -- 1 505

The arguments are the first and last timeline frame and an optional step.
Ranges are independent, so run several Blender sessions side by side. `stance`
instead follows each planted foot in Run over the moving ground.
"""

import sys
from itertools import pairwise
from pathlib import Path

import bpy
import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from check_ottie import check
from check_ottie_film_rig import GROUND, crossings, hair_follows, named, shape
from check_ottie_rig import positions, show_groom
from ottie_rig import COAT, RIG

# Millimeters. Fur stands about 3 mm off the skin and hides contact this deep.
LIMITS = {
    "feet below floor": 0.8,
    "coat below floor": 0.8,
    "hand in glasses": 0.8,
    "hand in head": 1.5,
    "hand in body": 4.0,
}


def depth_inside(points, tree, reach=0.06):
    """Deepest point behind the nearest outward surface, in mm."""
    worst = 0.0
    for p in points.tolist():
        hit, normal, _, gap = tree.find_nearest(p, reach)
        if hit and sum((a - b) * c for a, b, c in zip(p, hit, normal)) < 0:
            worst = max(worst, gap)
    return worst * 1000


def clip_at(rig, frame):
    for track in rig.animation_data.nla_tracks:
        for s in track.strips:
            if s.frame_start <= frame < s.frame_end:
                return s.action.name
    return "Gap"


def frames(rig, first, last, step):
    worst = {}

    def note(clip, kind, value, frame):
        old = worst.get((clip, kind), (0.0, 0))
        if value > old[0]:
            worst[clip, kind] = (value, frame)

    for f in range(first, last + 1, step):
        bpy.context.scene.frame_set(f)
        clip = clip_at(rig, f)
        if clip == "Gap":
            continue
        for name in named(*GROUND):
            low = positions(bpy.data.objects[name])[:, 2].min()
            note(clip, "feet below floor", -low * 1000, f)
        coat = shape(COAT)
        note(clip, "coat below floor", -coat[0][:, 2].min() * 1000, f)
        note(clip, "coat folds", crossings(COAT, coat), f)
        head = shape("Head | face and nape")[2]
        frames_ = [shape(o.name)[2] for o in bpy.data.collections["Glasses"].objects]
        for side in "LR":
            hand = shape(f"Film hand.{side}")
            # Leave out the wrist, which belongs inside the forearm.
            low = bpy.data.objects[f"Film hand.{side}"].data.vertices
            digits = hand[0][np.array([v.co.z for v in low]) < 0.40][::3]
            note(
                clip,
                "hand in glasses",
                max(depth_inside(digits, t) for t in frames_),
                f,
            )
            note(clip, "hand in head", depth_inside(digits, head), f)
            note(clip, "hand in body", depth_inside(digits, coat[2]), f)
            note(clip, "hand folds", crossings(f"Film hand.{side}", hand), f)
            foot = shape(f"Film foot.{side}")
            note(clip, "foot folds", crossings(f"Film foot.{side}", foot), f)
    for (clip, kind), (value, f) in sorted(worst.items()):
        print(f"{clip:12} {kind:18} {value:7.2f} at {f}")
    # Folds are only counted. Creases under the fur need a look, not a limit.
    bad = [k for k, (v, _) in worst.items() if v > LIMITS.get(k[1], np.inf)]
    check(not bad, f"Contact limits: {bad}")
    print(f"PASS frames {first} to {last}, step {step}")


def stance(rig):
    """The loaded pad must travel with the ground, 8 m/s, while planted."""
    scene = bpy.context.scene
    for side, start in (("L", 1), ("R", 13)):
        path = []
        for i in range(25):
            t = start + i / 8
            scene.frame_set(int(t), subframe=t % 1)
            pad = np.concatenate(
                [
                    positions(bpy.data.objects[n])
                    for n in named("Ball pad", "Toe pad", "Film foot")
                    if n.endswith(side)
                ]
            )
            path.append(pad - (0, 8 * (t - start) / 60, 0))
        path = np.array(path)
        gap = np.abs(path[:, :, 2].min(axis=1)).max() * 1000
        slip = 0
        for a, b in pairwise(path):
            j = np.argmin(a[:, 2] + b[:, 2])
            slip += np.linalg.norm(b[j, :2] - a[j, :2]) * 1000
        print(f"Run {side} | floor error {gap:.3f} mm, slip {slip:.3f} mm")
        # The furred heel sits 6 mm above its pivot, so a 14 degree rock alone
        # shifts it 1.5 mm. The ground covers 400 mm in the same time.
        check(gap < 0.8 and slip < 2.5, f"Planted foot {side}")


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    rig = bpy.data.objects[RIG]
    if args[0] == "stance":
        stance(rig)
    elif args[0] == "hair":
        show_groom()
        for f in range(1, 1108, 41):
            bpy.context.scene.frame_set(f)
            hair_follows()
        print("Hair stays rooted in 27 sampled frames")
    else:
        first, last, *step = map(int, args)
        frames(rig, first, last, *(step or [1]))


if __name__ == "__main__":
    main()
