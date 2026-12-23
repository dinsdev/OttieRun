"""Save where the Blender camera sees each obstacle, for the Unity framing test.

Open Grove.blend in background. Each view records the four ground corners and the
four top corners of every obstacle ahead, as fractions of the 9:16 picture.
"""

import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grove import ACTOR, LANES, ROOT, STOPS, frame
from grove_run import route_spots

OUT = ROOT / "Game/Assets/Tests/PlayMode/BlenderFraming.json"
NEAR, FAR = 2, 60


def main():
    scene = bpy.context.scene
    actor = scene.objects[ACTOR]
    size = scene.render
    size.resolution_x, size.resolution_y = 1080, 1920
    views = []
    for stop, s in STOPS.items():
        for lane, x in LANES.items():
            scene.frame_set(frame(s))
            actor.location.x = x
            bpy.context.view_layer.update()
            seen = []
            for _, source, ox, at in route_spots():
                if not NEAR < at - s < FAR:
                    continue
                corners = [Vector(c) for c in bpy.data.objects[source].bound_box]
                lo = [min(c[i] for c in corners) for i in range(3)]
                hi = [max(c[i] for c in corners) for i in range(3)]
                points = [
                    world_to_camera_view(scene, scene.camera, Vector((ox + a, b - at, c)))
                    for c in (0, hi[2])
                    for b in (lo[1], hi[1])
                    for a in (lo[0], hi[0])
                ]
                seen.append(
                    {
                        "kind": source.split(" | ")[1],
                        "lane": round(-ox / 2),
                        "ahead": at - s,
                        "left": min(p.x for p in points),
                        "right": max(p.x for p in points),
                        "bottom": min(p.y for p in points),
                        "top": max(p.y for p in points),
                    }
                )
            views.append({"stop": stop, "lane": round(-x / 2), "hazards": seen})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"views": views}, indent=1) + "\n")
    print(f"{len(views)} views in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
