"""Render a running action at 60 fps or with half and quarter frames."""

import sys
from itertools import pairwise
from math import ceil

import bpy
from build_ottie_run import FPS, SPEED
from build_ottie_run import STRIKE as HEEL_Y
from ottie_preview import select_preview
from render_ottie_ready import morning
from render_ottie_rig import detail, render, studio


def ruler(label, zero, catch, steps=()):
    """Mark planted heels, including any short steps before normal cadence."""
    ticks = [(t, t % 12 == 0) for t in range(-48, 1, 3)]
    for start, stop in pairwise((0, *steps, catch)):
        if start:
            ticks.append((start, True))
        divisions = max(2, ceil((stop - start) / 3))
        ticks += [
            (start + (stop - start) * j / divisions, False) for j in range(1, divisions)
        ]
    ticks += [(catch + t, t % 12 == 0) for t in range(0, 49, 3)]
    return marks(
        label,
        [(HEEL_Y - t * SPEED / FPS, stance) for t, stance in ticks],
        f"(frame - {zero}) * {SPEED} / {FPS}",
    )


def marks(label, positions, travel):
    """Build two rows of floor marks with one shared Y driver."""
    verts, faces, slots = [], [], []
    for y, stance in positions:
        width, length = (0.025, 0.32) if stance else (0.012, 0.16)
        for s in (-1, 1):
            k = len(verts)
            for u, v in ((0, -1), (length, -1), (length, 1), (0, 1)):
                verts.append((s * (0.28 + u), y + width * v, 0))
            faces.append(tuple(range(k, k + 4))[::s])
            slots.append(int(stance))
    mesh = bpy.data.meshes.new(label + " | Profile ticks")
    mesh.from_pydata(verts, [], faces)
    for name in ("Tick", "Step"):
        mesh.materials.append(bpy.data.materials["Run | " + name])
    for face, slot in zip(mesh.polygons, slots):
        face.material_index = slot
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.data.collections["Studio"].objects.link(obj)
    obj.location.z = 0.00015
    obj.driver_add("location", 1).driver.expression = travel
    return obj


def render_range(clip, hero):
    """Resolve the saved preview and map output indices to scene time."""
    select_preview(clip.TRACK)
    scene = bpy.context.scene
    if not bpy.app.background or (
        scene.frame_preview_start,
        scene.frame_preview_end,
        scene.render.fps / scene.render.fps_base,
        scene.camera.name,
    ) != (clip.START, clip.END, FPS, clip.CAMERA):
        raise ValueError(
            f"Open the saved {clip.TRACK} preview in a fresh background session."
        )
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    quick = args[-1:] == ["--quick"]
    if quick:
        args.pop()
    if len(args) not in (1, 3) or args[0] not in (hero, "front", "profile", "chase"):
        raise ValueError(
            f"Use -- {hero}, front, profile or chase, optionally with first and last output indices."
        )
    shot = args[0]
    contact = shot in ("profile", "chase")
    if quick:
        step = 1
        size, samples = (512, 12) if contact else (768, 16)
        work = clip.WORK / "quick"
    else:
        step = 4 if contact else 2
        size, samples = (896, 24) if contact else (1280, 36)
        work = clip.WORK
    count = (clip.END + 1 - clip.START) * step
    first, last = map(int, args[1:]) if len(args) == 3 else (1, count)
    if not 1 <= first <= last <= count:
        raise ValueError(f"Expected output indices in 1..{count}")
    scene.timeline_markers.clear()
    return shot, contact, step, size, samples, work, range(first, last + 1)


def render_preview(clip, hero, catch, *, profile_bar=False, steps=()):
    """Use the same fixed cameras and ground speed as the Blender checks."""
    shot, contact, step, size, samples, work, indices = render_range(clip, hero)
    scene = bpy.context.scene
    bar = bpy.data.objects[clip.GAUGE]
    bar.driver_remove("hide_render")
    bar.hide_render = shot != hero and not (profile_bar and shot == "profile")
    if shot == "profile":
        ruler(clip.TRACK, clip.STRIKE, catch, steps)
    with studio(size, samples):
        detail(*clip.view(shot))
        if not contact:
            morning(clip.view(shot)[0])
        for index in indices:
            t = (index - 1) / step
            scene.frame_set(clip.START + int(t), subframe=t % 1)
            render(work / shot / f"{index:04d}.png")
