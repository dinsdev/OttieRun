"""Names and shared settings for the Phase 2D materials and lighting."""

from math import radians

import numpy as np
from grove import ROOT

SCENE = "Grove | Phase 2D"
WORK = ROOT / ".work/grove-2d"
DRAFT = WORK / "Grove.blend"
REVIEW = ROOT / "Art/Review/Grove/2D"
CARPET = "02 | Moss tufts"
BEAMS = "09 | Sunbeams"
GRADE = "Film grade"
AIR = "Depth | Sunlit air"
# One sun for the whole trail, ahead of Ottie and to screen left.
HEIGHT, TURN = radians(54), radians(37)
SUNWARD = np.array(
    [
        np.cos(HEIGHT) * np.sin(TURN),
        -np.cos(HEIGHT) * np.cos(TURN),
        np.sin(HEIGHT),
    ]
)
# Tufts and litter keep to the banks. The verge grass covers the border itself.
INNER, OUTER = 3.03, 6.6
