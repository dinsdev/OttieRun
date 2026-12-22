"""Render portraits, marked lane tests or the continuous grove camera pass."""

import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import ACTOR, FOLLOW, LANES, LENGTH, STOPS, WORK, frame, show_guides


def render(scene, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def cycles(scene):
    """Share the same render setup across grove studies."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if any(dev.type == "METAL" for dev in prefs.get_devices_for_type("METAL")):
        prefs.compute_device_type = "METAL"
        for dev in prefs.devices:
            dev.use = dev.type == "METAL"
        scene.cycles.device = "GPU"
    scene.render.use_persistent_data = True


def camera_tests(scene, out, stops):
    show_guides(bpy.context)
    actor = scene.objects[ACTOR]
    follow = scene.camera.constraints[FOLLOW]
    saved = follow.influence
    for name in stops:
        scene.frame_set(frame(STOPS[name]))
        for lane, x in LANES.items():
            actor.location.x = x
            follow.influence = saved
            render(scene, out / f"{name}-{lane}.png")
            if x:
                follow.influence = 0
                render(scene, out / f"{name}-{lane}-fixed.png")


def main():
    scene = bpy.context.scene
    if not (bpy.app.background and bpy.data.filepath and ACTOR in scene.objects):
        raise ValueError("Open the saved grove in a fresh background session.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["portraits", "lanes", "travel"])
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--stops", nargs="+", choices=list(STOPS))
    parser.add_argument("--frames", nargs=2, type=int, metavar=("FIRST", "LAST"))
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    if args.mode == "travel":
        if args.stops:
            parser.error("Use --frames for travel.")
        first, last = args.frames or (1, frame(LENGTH) - 1)
        if not 1 <= first <= last < frame(LENGTH):
            parser.error("Frames must be in the playback range.")
    elif args.frames:
        parser.error("Use --stops for stills.")
    folder = WORK
    if scene.name == "Grove | Phase 2B":
        from grove_ground import WORK as ground_work

        folder = ground_work
    elif scene.name == "Grove | Phase 2C":
        from grove_forest import WORK as forest_work

        folder = forest_work
    out = folder / "quick" / args.mode if args.quick else folder / args.mode
    cycles(scene)
    size, samples = {"portraits": (120, 48), "lanes": (60, 24), "travel": (80, 24)}[
        args.mode
    ]
    if args.quick:
        size, samples = 36, 8
    scene.cycles.samples = samples
    scene.render.resolution_x, scene.render.resolution_y = 9 * size, 16 * size
    if args.mode == "lanes":
        camera_tests(scene, out, args.stops or STOPS)
    elif args.mode == "portraits":
        for name in args.stops or STOPS:
            scene.frame_set(frame(STOPS[name]))
            render(scene, out / f"{name}.png")
    else:
        for f in range(first, last + 1):
            scene.frame_set(f)
            render(scene, out / f"{f:04d}.png")


if __name__ == "__main__":
    main()
