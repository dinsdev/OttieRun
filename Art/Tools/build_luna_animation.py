"""Dress Luna's rig in her coat and give it her five actions.

    blender --factory-startup -b --python-exit-code 1 -P build_luna_animation.py -- [RIG] [OUTPUT]

RIG comes from `build_luna_rig.py` and is only read. The coat goes on in the
neutral pose, before any keys, because each hair remembers where it grew.
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_bound
import luna_coat
import luna_crouch
import luna_idle
import luna_rig as lr
import luna_run
import luna_tag
from luna import WORK

# Bound starts from Crouch and ends in Run. Tag starts from Run and ends in Idle.
MOTIONS = luna_run, luna_idle, luna_crouch, luna_bound, luna_tag

RIG = WORK / "rig/Luna-Rig.blend"
OUTPUT = WORK / "film/Luna-Animation.blend"


def main():
    given = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    source = Path(given[0]).resolve() if given else RIG
    dest = Path(given[1]).resolve() if len(given) > 1 else OUTPUT
    if source == dest or "Characters" in dest.parts:
        raise SystemExit("Save the animation beside the drafts, not over them")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    luna_coat.dress()
    rig = bpy.data.objects[lr.RIG]
    for motion in MOTIONS:
        motion.build(rig).use_fake_user = True
    scene = bpy.context.scene
    scene["Version"] = (
        "Animation | idle, run, crouch, bound and tag with the finished coat"
    )
    scene.render.fps, scene.render.fps_base = luna_idle.FPS, 1
    scene.frame_start, scene.frame_end = 1, luna_idle.FRAMES
    scene.frame_set(1)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    print(f"Saved {dest.name}, {dest.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
