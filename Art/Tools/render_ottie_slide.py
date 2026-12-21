"""Render the glide with real subframes for the half and quarter speed replays."""

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_ottie_slide as slide
from render_ottie_motion import render_preview

if __name__ == "__main__":
    render_preview(slide, "slide", slide.CATCH, profile_bar=True)
