"""Dress a Luna sculpt or rig in her finished coat with one command.

    blender --factory-startup -b --python-exit-code 1 -P build_luna_coat.py -- INPUT OUTPUT

INPUT is only read. Options after the two paths:
    --density 0.2     grow a share of the hairs, thicker, for a quick look
    --views A,B       then draw these cameras, or `all`, to .work/luna/coat
    --check           bend her with two temporary bones, or pose her rig, and
                      report how well the hair stays on the moving skin
    --size, --samples picture size and samples for the views
    --label TEXT      prefix for the pictures
"""

import argparse
import resource
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna
import luna_coat

POSES = ("Bound", "Gather", "Crouch", "Stretch", "Tap", "Tail sweep", "Blink")
VIEWS = "Portrait,Three quarter,Face detail,Front,Profile,Rear,Chase"


def options():
    parser = argparse.ArgumentParser(prog="build_luna_coat.py")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--density", type=float, default=1.0)
    parser.add_argument("--views", default="")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--size", type=int, default=960)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--label", default="")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.input.resolve() == args.output.resolve():
        raise SystemExit("Save the coat beside the input, not over it")
    if "Characters" in args.output.resolve().parts:
        raise SystemExit("This command only writes drafts")
    return args


def draw(names, args):
    """Pictures from the saved cameras.

    The level views look down a little more here. As saved, they see past the
    front edge of the studio floor.
    """
    level = {
        "Front": ((0, -1, 0.13), (0, 0, 262), 690),
        "Profile": ((-1, 0, 0.13), (0, 14, 262), 690),
        "Rear": ((0, 1, 0.13), (0, 0, 262), 690),
    }
    for name in names:
        begin = time.time()
        if name in level:
            luna.camera(name, *level[name])
        luna.render([name], "coat", args.size, args.samples, args.label)
        print(f"{name}: {time.time() - begin:.1f} s")


def check():
    """Test the binding on the saved file, which stays as it was."""
    import luna_rig

    if luna_rig.RIG in bpy.data.objects:
        rig = bpy.data.objects[luna_rig.RIG]
        moves = {
            name: lambda amount, name=name: luna_rig.pose(rig, name, amount)
            for name in POSES
        }
    else:
        moves = {"Two bones": luna_coat.test_bend()}
    print("Coverage:", luna_coat.coverage())
    for name, move in moves.items():
        print(name, "in mm:", luna_coat.motion_error(move))
        move(0)


def main():
    args = options()
    begin = time.time()
    bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()))
    luna_coat.dress(args.density)
    scene = bpy.context.scene
    scene["Version"] = "Coat | velvet fur and finished materials"
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()), compress=True)
    size = args.output.stat().st_size / 1e6
    print(f"Saved {args.output.name}, {size:.1f} MB, {time.time() - begin:.0f} s")
    if args.views:
        names = (VIEWS if args.views == "all" else args.views).split(",")
        draw(names, args)
    if args.check:
        check()
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9
    print(f"Peak memory {peak:.1f} GB")


if __name__ == "__main__":
    main()
