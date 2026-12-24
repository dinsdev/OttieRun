"""Names and starting sizes for the Phase 2E obstacles."""

from grove import LANES, ROOT, SIGHT, STOPS

SCENE = "Grove | Phase 2E"
LIBRARY = "Library | Obstacles"
HAZARDS = "10 | Obstacles"
WOOD = "Forest | Cut wood"
WORK = ROOT / ".work/grove-2e"
DRAFT = WORK / "Grove.blend"
REVIEW = ROOT / "Art/Review/Grove/2E"

TRUNK, LOG, BRANCH = OBSTACLES = (
    "Obstacle | Trunk",
    "Obstacle | Log",
    "Obstacle | Branch",
)
# The boulder rolls, so it is a source in the library and never stands in a row.
BOULDER = "Obstacle | Boulder"
GRANITE = "Stone grain"
# A big log is as long as the trail needs, so the library holds the pieces it is made of.
BIG_LOG = {
    kind: f"Obstacle | Big log {kind}" for kind in ("ramp", "blunt", "middle")
}
# Limits from the jump and slide studies, in meters.
JUMP, SLIDE = 0.42, 0.98
# Width, depth and height above the ground. The branch opening is measured apart.
SIZES = {
    TRUNK: (1.70, 1.60, 2.60),
    LOG: (1.80, 0.42, 0.42),
    BRANCH: (2.00, 1.05, 2.30),
}
# The lowest leaf leaves 2 cm over the slide limit. Stems stand outside this width.
OPENING = (1.56, 1.00)
# One test row, 12 m past three camera stops: open sun, tunnel shade and exit.
# It stays the same so only the light changes. Real runs vary the order.
ROW = {"Left": TRUNK, "Center": LOG, "Right": BRANCH}
SAMPLES = ("Glade", "Cathedral", "Daylight")
ROWS = {stop: STOPS[stop] + SIGHT for stop in SAMPLES}


def label(stop, lane):
    return f"{ROWS[stop]} m | {ROW[lane].split(' | ')[1]}"


def spots():
    """Each placed copy with its source, X and distance along the trail."""
    for stop, s in ROWS.items():
        for lane, source in ROW.items():
            yield label(stop, lane), source, LANES[lane], s


# One example of a varied run, with changing lanes, pairs and 14 to 18 m gaps.
MIXED = [
    (LOG, "Left", 12),
    (TRUNK, "Center", 12),
    (BRANCH, "Left", 26),
    (LOG, "Right", 26),
    (TRUNK, "Right", 44),
    (BRANCH, "Center", 44),
    (LOG, "Center", 60),
    (TRUNK, "Left", 76),
    (TRUNK, "Center", 76),
]
