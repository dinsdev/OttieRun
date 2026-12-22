"""Names and shared measurements for the Phase 2C asset library."""

from grove import ROOT

SCENE = "Grove | Phase 2C"
LIBRARY = "Library | Forest"
WORK = ROOT / ".work/grove-2c"
DRAFT = WORK / "Grove.blend"
REVIEW = ROOT / "Art/Review/Grove/2C"
WASH = "Forest wash"
ROOTS = "Roots"
CHART = "Forest UV"
BARK = "Bark grain"
FELT = "Felt nap"
# Meters covered by one repeat of the bark. Felt and moss repeat every half meter.
GRAIN = 2.0
NAP = 0.5
GLADE = "03 | Strawberry Glade"
ENTRY = "04 | Into the shade"
HALL = "05 | Root Cathedral"
EXIT = "06 | Back into daylight"
BEYOND = "07 | Beyond the run"
# Scenery stays this far from the center of the 6 m trail below 3 m.
EDGE = 3.05
HEADROOM = 3.0
FAMILIES = {
    "Broadleaf": ("Broad", "Leaning", "Tall"),
    "Shade tree": ("Buttress", "Twist"),
    "Root arch": ("Entrance", "Crossing", "Bow"),
    "Root": ("Runner",),
    "Red cap": ("Parasol", "Dome", "Button"),
    "Blue bells": ("Trio", "Pair"),
    "Fern": ("Curl", "Curl pair", "Crown", "Low"),
    "Clover": ("Tall", "Patch"),
    "Daisy": ("Trio", "Pair"),
    "Bush": ("Sun", "Shade"),
    "Moss": ("Cushion", "Jade cushion", "Knoll"),
    "Canopy": ("Rounded", "Layered", "Thicket"),
}
ASSETS = [f"{family} | {kind}" for family, kinds in FAMILIES.items() for kind in kinds]
# These six carry the approved composition. Their centers stay where 2A put them.
VAULTS = ("Entrance", "West root", "Crossing", "East root", "Last bend", "Final arch")
