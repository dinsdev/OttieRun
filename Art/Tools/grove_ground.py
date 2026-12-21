"""Ground modules along -Y, measured at the center of the near edge."""

from grove import ROOT

WORK = ROOT / ".work/grove-2b"
DRAFT = WORK / "Grove.blend"
REVIEW = ROOT / "Art/Review/Grove/2B"
TRAIL = "02 | Trail"
HILLS = "Far slopes"
RIDGE = "Beyond 192 m | Skyline"
EARTH = "Honey earth"
MOSS = "Moss banks"
TINT = "Ground wash"
STEP = 16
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
