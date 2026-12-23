"""Ottie beside Luna, playing his own Tag, to set the paw on his shoulder.

He comes from the finished film file and is never changed or saved here. His
Tag starts on the frame of the tap. The ground rolls on under him for 25 frames
while he brakes, which `road` repeats from his own action.
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_ottie_tag import ground
from luna import UNIT
from luna_moves import FINE

SOURCE = Path(__file__).resolve().parents[1] / "Characters/Ottie-Film-Animation.blend"
RIG, SKIN = "Ottie | Rig", "Ottie | continuous coat"
STRIDE = 24  # Frames in one of his strides.
# His right shoulder joint, and the skin behind it, on the frame of the tap. Meters.
SHOULDER, TOUCH = (-0.127, -0.079, 0.538), (-0.127, -0.004, 0.538)


def road(t, tap):
    """How far forward he is, in units, at frames of Luna's clip. Zero at the tap."""
    return np.array([ground(v - tap)[0] for v in np.atleast_1d(t)]) * UNIT


def bring(tap, coat=False):
    """Append him to the open file and line up his Run and Tag with her clip.

    `tap` is the time of the contact in her clip. Without `coat` his hair stays
    behind, which loads faster and draws in Workbench.
    """
    with bpy.data.libraries.load(str(SOURCE)) as (_, wanted):
        wanted.collections = ["Ottie"]
        wanted.actions = ["Run", "Tag"]
    # Luna has a Run of her own, so take his by what was just loaded.
    run, tag = wanted.actions
    group = wanted.collections[0]
    bpy.context.scene.collection.children.link(group)
    rig = next(o for o in group.all_objects if o.name.split(".")[0] == RIG)
    run.name, tag.name = "Ottie | Run", "Ottie | Tag"
    data = rig.animation_data
    data.action = None
    for track in list(data.nla_tracks):
        data.nla_tracks.remove(track)
    track = data.nla_tracks.new()
    turns = 4
    first = track.strips.new("Run", 1000, run)
    first.action_frame_start, first.action_frame_end = 1, 1 + STRIDE
    first.repeat = turns
    first.frame_start = 1 + tap - turns * STRIDE
    first.frame_end = 1 + tap
    second = track.strips.new("Tag", 5000, tag)
    second.frame_start, second.frame_end = 1 + tap, 1 + tap + 162
    for strip, action in ((first, run), (second, tag)):
        strip.action_slot = action.slots[0]
        strip.extrapolation = "HOLD_FORWARD"
    if not coat:
        for obj in list(group.all_objects):
            if obj.type == "CURVES":
                bpy.data.objects.remove(obj)
    return rig, group


def beside(path, t, tap):
    """Luna's root as he sees it, as a matrix, at a time in her clip."""
    return stand(*path.at(min(round(t * FINE), len(path.go) - 1)), t, tap)


def stand(x, y, a, t, tap):
    """The same for any place and turn on the ground, before and after the clip too."""
    y += float(road(t, tap)[0])
    return Matrix.Translation((x / UNIT, y / UNIT, 0)) @ Matrix.Rotation(a, 4, "Z")
