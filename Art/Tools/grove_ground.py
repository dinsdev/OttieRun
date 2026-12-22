"""Ground modules along -Y, measured at the center of the near edge."""

from math import tau

import numpy as np
from grove import ROOT

WORK = ROOT / ".work/grove-2b"
DRAFT = WORK / "Grove.blend"
REVIEW = ROOT / "Art/Review/Grove/2B"
SWATCHES = ROOT / "Art/Textures/Grove"
TRAIL = "02 | Trail"
VERGE = "02 | Verge"
HILLS = "Far slopes"
RIDGE = "Beyond 192 m | Skyline"
EARTH = "Honey earth"
MOSS = "Moss banks"
FRINGE = "Verge grass"
RELIEF = "Trail relief"
GRAIN = "Soil grain"
PILE = "Moss pile"
TINT = "Ground wash"
STEP = 16
# The painted trail covers 6 by 16 m. The soil repeats every 2 m and the moss
# every 4/3 m, so both fit a whole number of times into each section.
PAINT = (1536, 4096)
SWATCH = 1024
DETAIL = 2
TUFTS = 4 / 3
# Meters of height between black and white in each map.
RISE = {RELIEF: 0.05, GRAIN: 0.006, PILE: 0.026}
# Grass may lean this far over the border. The outer lane center is at 2 m.
LEAN = 2.7
BLADE = 0.26
TILES = {
    -16: "Clearing",
    0: "Glade",
    16: "Approach",
    32: "Cathedral",
    48: "Daylight",
    **{s: "Glade" if s % 32 else "Clearing" for s in range(64, 192, STEP)},
}


def tile_name(s):
    return f"{s:03d} m | {TILES[s]}"


def verge_name(s):
    return f"{s:03d} m | {TILES[s]} verge"


def bank_chart(x, y, z):
    """Moss coordinates. Adding the height keeps tufts round on the steep faces."""
    return np.sign(x) * (abs(x) + z) / 4, -y / 4


def border(side, s):
    """Distance from the center where soil gives way to moss. Repeats every tile."""
    v = tau * np.asarray(s) / STEP
    return (
        2.84
        + 0.040 * np.sin(3 * v + 1.7 * side)
        + 0.030 * np.sin(8 * v + 2.6 * side)
        + 0.022 * np.sin(19 * v + 0.8 * side)
    )
