"""Names, obstacle rows and lane changes for the Phase 2F assembly."""

import bpy
from grove import LANES, ROOT
from grove_obstacles import BRANCH, HAZARDS, LOG, TRUNK

SCENE = "Grove | Phase 2F"
# The approved 2E rows stay in the file, hidden, to repeat the light test.
TESTS = "11 | Light test rows"
WORK = ROOT / ".work/grove-2f"
DRAFT = WORK / "Grove.blend"
REVIEW = ROOT / "Art/Review/Grove/2F"

# Distance along the trail, then what stands in each lane from screen left.
# Gaps of 14, 16, 18 and 16 m, and no two rows share an order. A center trunk
# would need at least 16 m after it, or it hides the next row at 12 m.
ROUTE = {
    20: {"Left": TRUNK, "Center": LOG},
    34: {"Center": BRANCH, "Right": LOG},
    50: {"Left": TRUNK, "Right": BRANCH},
    68: {"Left": BRANCH, "Center": LOG, "Right": TRUNK},
    84: {"Center": BRANCH, "Right": TRUNK},
}
# Ottie's lane in the camera pass, as (distance where the move starts, new lane).
# Each move takes 0.2 s, or 1.6 m. He is back in the center for all five stops.
# He waits for the camera to pass the 34 m branch, which would otherwise hide him.
MOVES = [(16.4, "Right"), (21.4, "Center"), (30.4, "Left"), (38.0, "Center")]
CROSS = 1.6


def route_spots():
    """Each copy on the route with its source, X and distance along the trail."""
    for s, row in ROUTE.items():
        for lane, source in row.items():
            yield f"Run {s} m | {source.split(' | ')[1]}", source, LANES[lane], s


def lane_at(s):
    """Ottie's X at a distance along the trail, easing in and out of each move."""
    x = 0
    for start, lane in MOVES:
        t = min(max((s - start) / CROSS, 0), 1)
        x += (LANES[lane] - x) * t * t * (3 - 2 * t)
    return x


def show_tests(context):
    """Swap the varied run for the matching 2E rows, in this session only."""
    layers = context.view_layer.layer_collection.children
    layers[HAZARDS].hide_viewport = True
    layers[TESTS].hide_viewport = False
    bpy.data.collections[HAZARDS].hide_render = True
    bpy.data.collections[TESTS].hide_render = False
    context.view_layer.update()
