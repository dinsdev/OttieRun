"""Shared distances and shot names for the Phase 2A Blender review."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OTTIE = ROOT / "Art/Characters/Ottie.blend"
GROVE = ROOT / "Art/World/Grove.blend"
WORK = ROOT / ".work/grove-2a"
DRAFT = WORK / "Grove.blend"

FPS = 60
SPEED = 8
LENGTH = 64
SIGHT = 12
STOPS = {
    "Glade": 0,
    "Approach": 16,
    "First-arch": 28,
    "Cathedral": 40,
    "Daylight": 58,
}
# Looking down -Y with +Z up, screen left has positive world X.
LANES = {"Left": 2, "Center": 0, "Right": -2}
DOLLY = "Travel | 8 m per second"
ACTOR = "Ottie | Lane"
FOLLOW = "Side follow"
GUIDES = "12 m | Sight markers"
ROAD = "Honey trail | 6 m"


def frame(metres):
    return 1 + round(metres * FPS / SPEED)


def show_guides(context):
    """Enable the normally hidden sight test without touching the ground."""
    layer = context.view_layer.layer_collection.children[GUIDES]
    layer.hide_viewport = False
    layer.collection.hide_render = False
    context.view_layer.update()
