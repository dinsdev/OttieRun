"""Render the toe catch and the changing rhythm of the recovery steps."""

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_ottie_trip as trip
from render_ottie_motion import render_preview

if __name__ == "__main__":
    render_preview(
        trip, "trip", trip.STEPS[-1], profile_bar=True, steps=trip.STEPS[:-1]
    )
