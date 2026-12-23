"""Rig a Luna sculpt with one command.

    blender --factory-startup -b --python-exit-code 1 -P build_luna_rig.py -- [SCULPT] [RIG]

SCULPT defaults to .work/luna/Luna.blend and RIG to .work/luna/rig/Luna-Rig.blend.
The sculpt is only read. Its head and body must come from the `luna_head.py`
and `luna_body.py` beside this script, because the joints, lids and weights are
measured from those tables.
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_rig as lr
from luna import WORK

SCULPT = WORK / "Luna.blend"
RIGGED = WORK / "rig/Luna-Rig.blend"


def paths():
    """Input and output from the command line, with defaults."""
    given = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    given = [Path(p).resolve() for p in given]
    source, dest = (given + [SCULPT, RIGGED][len(given) :])[:2]
    if source == dest or "Characters" in dest.parts:
        raise SystemExit(
            "Save the rig beside the drafts, not over a sculpt or a character"
        )
    return source, dest


def tidy(rig):
    """Open ready to pose, with nothing keyed."""
    scene = bpy.context.scene
    scene["Version"] = "Rig | controls and skin, no fur"
    scene.frame_set(1)
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    rig.data.collections.active = rig.data.collections["Body"]
    rig.data.bones.active = rig.data.bones["Body"]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.orphans_purge(do_recursive=True)


def main():
    source, dest = paths()
    bpy.ops.wm.open_mainfile(filepath=str(source))
    if lr.RIG in bpy.data.objects:
        raise SystemExit(f"{source.name} already has a rig. Start from the sculpt")
    joints = lr.measure()
    rig = lr.skeleton(joints)
    share = lr.bind(rig, joints)
    lr.expressions(rig, share)
    lr.widgets(rig)
    bpy.context.scene["Sculpt"] = str(source)
    tidy(rig)
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    count = sum(b.name.startswith("DEF-") for b in rig.data.bones)
    print(f"{count} deform bones, {len(lr.controls(rig))} controls, saved {dest}")


if __name__ == "__main__":
    main()
