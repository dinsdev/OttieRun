"""Render a jump at two or four samples per playback frame for smooth replays."""

import sys
from pathlib import Path

import bpy

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

from build_ottie_jump import (
    CAMERA,
    END,
    FPS,
    GAUGE,
    SPEED,
    START,
    STRIKE,
    TOUCH,
    WORK,
    view,
)
from build_ottie_run import STRIKE as HEEL_Y
from render_ottie_ready import morning
from render_ottie_rig import detail, render, studio


def ruler():
    """Mark actual footfalls in ochre. The longer airborne gap has no strikes."""
    verts, faces, slots = [], [], []
    ticks = [(t, t % 12 == 0) for t in range(-48, 1, 3)]
    ticks += [(TOUCH * j / 16, False) for j in range(1, 16)]
    ticks += [(TOUCH + t, t % 12 == 0) for t in range(0, 49, 3)]
    for t, stance in ticks:
        y = HEEL_Y - t * SPEED / FPS
        width, length = (0.025, 0.32) if stance else (0.012, 0.16)
        for s in (-1, 1):
            k = len(verts)
            for u, v in ((0, -1), (length, -1), (length, 1), (0, 1)):
                verts.append((s * (0.28 + u), y + width * v, 0))
            faces.append(tuple(range(k, k + 4))[::s])
            slots.append(int(stance))
    mesh = bpy.data.meshes.new("Jump | Profile ticks")
    mesh.from_pydata(verts, [], faces)
    for name in ("Tick", "Step"):
        mesh.materials.append(bpy.data.materials["Run | " + name])
    for face, slot in zip(mesh.polygons, slots):
        face.material_index = slot
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.data.collections["Studio"].objects.link(obj)
    obj.location.z = 0.00015
    obj.driver_add(
        "location", 1
    ).driver.expression = f"(frame - {STRIKE}) * {SPEED} / {FPS}"
    return obj


def main():
    scene = bpy.context.scene
    if not bpy.app.background or (
        scene.frame_preview_start,
        scene.frame_preview_end,
        scene.render.fps / scene.render.fps_base,
        scene.camera.name,
    ) != (START, END, FPS, CAMERA):
        raise ValueError("Open the saved jump preview in a fresh background session.")
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(args) not in (1, 3) or args[0] not in ("leap", "front", "profile", "chase"):
        raise ValueError(
            "Use -- leap, front, profile or chase, optionally with first and last output indices."
        )
    shot = args[0]
    contact = shot in ("profile", "chase")
    step = 4 if contact else 2
    count = (END + 1 - START) * step
    first, last = map(int, args[1:]) if len(args) == 3 else (1, count)
    if not 1 <= first <= last <= count:
        raise ValueError(f"Expected output indices in 1..{count}")
    scene.timeline_markers.clear()
    bar = bpy.data.objects[GAUGE]
    bar.driver_remove("hide_render")
    bar.hide_render = shot != "leap"
    if shot == "profile":
        ruler()
    size, samples = (896, 24) if contact else (1280, 36)
    with studio(size, samples):
        detail(*view(shot))
        if not contact:
            morning(view(shot)[0])
        for index in range(first, last + 1):
            t = (index - 1) / step
            scene.frame_set(START + int(t), subframe=t % 1)
            render(WORK / shot / f"{index:04d}.png")


if __name__ == "__main__":
    main()
