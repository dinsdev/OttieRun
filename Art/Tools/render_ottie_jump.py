"""Render a jump at two or four samples per playback frame for smooth replays."""

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import build_ottie_jump as jump
from build_ottie_slide import isolate_jump
from render_ottie_motion import render_preview

if __name__ == "__main__":
    isolate_jump()
    render_preview(jump, "leap", jump.TOUCH)
