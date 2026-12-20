"""Render one exact period per viewpoint. Encode repeats separately with FFmpeg."""

import sys
from pathlib import Path

import bpy

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_run import BELT, CAMERAS, FPS, FRAMES, RIG, WORK, isolate_run
from render_ottie_rig import render, studio


def main():
    isolate_run()
    scene = bpy.context.scene
    if (
        not bpy.app.background
        or bpy.data.objects[RIG].animation_data.action.name != "Run"
    ):
        raise ValueError("Open the animated Ottie in background mode.")
    if (scene.frame_start, scene.frame_end, scene.render.fps) != (1, FRAMES, FPS):
        raise ValueError("Check the playback range and rate.")
    with studio(1024, 28):
        for camera, shot in zip(CAMERAS, ("run", "profile", "chase")):
            scene.camera = bpy.data.objects[camera]
            bpy.data.objects[BELT].hide_render = shot != "profile"
            for frame in range(1, FRAMES + 1):
                scene.frame_set(frame)
                render(WORK / shot / f"{frame:02d}.png")


if __name__ == "__main__":
    main()
