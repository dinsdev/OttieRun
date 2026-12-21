"""Reopen an earlier NLA preview in memory for verification or rendering."""

import bpy
import build_ottie_dodge as dodge
import build_ottie_jump as jump
import build_ottie_ready as ready
import build_ottie_slide as slide
import build_ottie_tag as tag
import build_ottie_trip as trip
from ottie_rig import RIG

PREVIEWS = {
    ready.TRACK: (ready.START["Idle"], ready.END, ready.CAMERAS[0]),
    dodge.TRACK: (dodge.START, dodge.END, dodge.CAMERA),
    jump.TRACK: (jump.START, jump.END, jump.CAMERA),
    slide.TRACK: (slide.START, slide.END, slide.CAMERA),
    trip.TRACK: (trip.START, trip.END, trip.CAMERA),
    tag.TRACK: (tag.START, tag.END, tag.CAMERA),
}


def select_preview(track):
    """Validate the saved range and each intervening camera before switching."""
    scene = bpy.context.scene
    tracks = bpy.data.objects[RIG].animation_data.nla_tracks
    if not bpy.app.background or not scene.use_preview_range or track not in tracks:
        raise ValueError(f"Open a saved {track} preview in a fresh background session.")
    saved = True
    for name, (start, end, camera) in reversed(PREVIEWS.items()):
        if name not in tracks:
            continue
        if not saved:
            scene.frame_preview_start = start
            scene.frame_preview_end = scene.frame_end = end
            scene.frame_set(start)
        if (
            (scene.frame_start, scene.frame_end) != (1, end)
            or (scene.frame_preview_start, scene.frame_preview_end) != (start, end)
            or scene.frame_current != start
            or scene.camera.name != camera
        ):
            raise ValueError(f"Unexpected {name} preview range or opening camera.")
        if name == track:
            return
        saved = False
    raise ValueError(f"Unknown preview {track}")
