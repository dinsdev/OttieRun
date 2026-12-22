"""Render the 2D phone views from the saved camera."""

import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import ACTOR, LANES, STOPS, frame
from grove_light import SCENE, WORK
from render_grove import cycles, render


def main():
    scene = bpy.context.scene
    if not (bpy.app.background and bpy.data.filepath and scene.name == SCENE):
        raise ValueError("Open the 2D grove in a fresh background session.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--metres", nargs="+", type=int, help="Small transition views")
    parser.add_argument("--stops", nargs="+", choices=list(STOPS), default=[*STOPS])
    parser.add_argument("--lanes", nargs="+", choices=list(LANES), default=["Center"])
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    cycles(scene)
    if args.metres:
        scene.cycles.samples = 32
        scene.render.resolution_x, scene.render.resolution_y = 405, 720
        for d in args.metres:
            scene.frame_set(frame(d))
            render(scene, WORK / f"transitions/{d}.png")
        return
    scene.cycles.samples = 16 if args.quick else 64
    scene.render.resolution_percentage = 40 if args.quick else 100
    out = (WORK / "quick" if args.quick else WORK) / "portraits"
    for name in args.stops:
        scene.frame_set(frame(STOPS[name]))
        for lane in args.lanes:
            scene.objects[ACTOR].location.x = LANES[lane]
            label = name if lane == "Center" else f"{name}-{lane}"
            render(scene, out / f"{label}.png")


if __name__ == "__main__":
    main()
