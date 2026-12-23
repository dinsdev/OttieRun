"""Draw the frames of Luna's crouch, bound and tag film. It can stop and resume.

    blender --factory-startup -b ANIMATION --python-exit-code 1 -P render_luna_moves.py -- [SHOTS]

The options are those of `render_luna_film.py`. Actions are joined end to end
as they would play in the game. In the tag shots Ottie comes in from his own
finished file and the camera stays with him. Nothing is saved to either file.
`review_luna_moves.py` cuts the frames into the film.
"""

import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna
import luna_bound
import luna_crouch
import luna_moves as moves
import luna_rig as lr
import luna_run
import luna_tag
import luna_tag_partner as partner
import render_luna_film as film

PATCH = film.PATCH * luna.UNIT
FOLDER = luna.WORK / "moves/film"
BOUND, TAG = luna_bound.FRAMES, luna_tag.FRAMES

# Chains of actions as (name, first frame, last frame, repeats). Time 0 is the
# start of the bound or the tag.
CHAINS = {
    "Crouch": [("Crouch", 1, 1 + luna_crouch.FRAMES, 1)],
    "Spring": [("Crouch", 1 - luna_crouch.FRAMES, 1, 1), ("Bound", 1, 1 + BOUND, 1),
               ("Run", 1 + BOUND, 1 + BOUND + 4 * luna_run.FRAMES, 4)],
    "Tag": [("Run", 1 - 3 * luna_run.FRAMES, 1, 3), ("Tag", 1, 1 + TAG, 1),
            ("Idle", 1 + TAG, 361 + TAG, 1)],
}  # fmt: skip

# chain, camera, aim (meters), lens, first time, last time, step.
SHOTS = {
    "Crouch": ("Crouch", (-2.75, -4.45, 0.95), (0.0, 0.02, 0.44), 85, 0, 239, 1),
    "Stare": ("Crouch", (-1.15, -4.10, 0.72), (0.0, -0.20, 0.405), 84, 0, 239, 1),
    "Spring": ("Spring", (-6.90, -1.60, 0.70), (0.0, 0.0, 0.46), 95, -50, BOUND + 59, 1),
    "Leap": ("Spring", (-4.70, -3.40, 0.40), (0.0, -0.05, 0.46), 85, 2, 48, 0.25),
    "Tag": ("Tag", (-4.30, -4.90, 1.05), (-0.22, 0.30, 0.52), 70, -30, TAG + 29, 1),
    "Touch": ("Tag", (2.60, 2.70, 1.20), (-0.20, 0.16, 0.58), 64, 13, 37, 0.25),
    "Smug": ("Tag", (-2.40, -3.60, 0.95), (-0.42, 0.12, 0.72), 85, 44, TAG - 1, 1),
    "Chase": ("Tag", (0.0, 3.85, 1.69), (0.0, 0.0, 0.62), 40, -30, TAG - 1, 1),
}  # fmt: skip


def chain(rig, name):
    """Lay the actions end to end, so the joins are played and not cut."""
    data = rig.animation_data
    data.action = None
    for track in list(data.nla_tracks):
        data.nla_tracks.remove(track)
    track = data.nla_tracks.new()
    for k, (action, first, last, turns) in enumerate(CHAINS[name]):
        action = bpy.data.actions[action]
        strip = track.strips.new(f"{name} {k}", 2000 * (k + 1), action)
        strip.action_slot = action.slots[0]
        strip.action_frame_start = 1
        strip.action_frame_end = 1 + (last - first) // turns
        strip.repeat = turns
        strip.frame_start, strip.frame_end = first, last
        strip.extrapolation = "NOTHING" if k else "HOLD"


def travel(name):
    """Her root on the ground as x, y in units and a turn, at any time of a chain."""
    module = {"Spring": luna_bound, "Tag": luna_tag}.get(name)
    if module is None:
        return lambda t: (0.0, 0.0, 0.0)
    path = module.clip().path

    def root(t):
        i = round(min(max(t, 0), module.FRAMES) * moves.FINE)
        x, y, a = path.at(i)
        if name == "Tag":
            y -= luna_run.STEP * min(t, 0)
        else:
            y -= luna_run.STEP * max(t - module.FRAMES, 0)
        return x, y, a

    return root


def main():
    args = film.options(SHOTS)
    scene, rig = bpy.context.scene, bpy.data.objects[lr.RIG]
    luna.gpu()
    render = scene.render
    render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.max_bounces = args.samples, 8
    render.resolution_x, render.resolution_y = args.height * 16 // 9, args.height
    render.resolution_percentage = 100
    render.image_settings.file_format = "PNG"
    render.use_persistent_data = False
    eye = bpy.data.objects.new("Film", bpy.data.cameras.new("Film"))
    bpy.data.collections["Studio"].objects.link(eye)
    eye.data.clip_end = 300
    film.backdrop()
    scene.camera, marks = eye, film.ground()
    power = {n: bpy.data.objects[n].data.energy for n in film.BACK_LIGHTS}
    ottie = False
    # Luna's own shots come first, before Ottie is in the scene and she stands by him.
    for shot in sorted(args.shots.split(","), key=lambda s: SHOTS[s][0] == "Tag"):
        name, place, aim, lens, first, last, step = SHOTS[shot]
        for light in film.BACK_LIGHTS:
            dim = film.BEHIND if place[1] > 0 else 1
            bpy.data.objects[light].data.energy = power[light] * dim
        pair = name == "Tag"
        if pair and not ottie:
            partner.bring(luna_tag.TAP, coat=True)
            ottie = True
        chain(rig, name)
        root = travel(name)
        marks.hide_render = name == "Crouch"
        eye.location, eye.data.lens = place, lens
        eye.rotation_euler = (
            (Vector(aim) - eye.location).to_track_quat("-Z", "Y").to_euler()
        )
        out = FOLDER / args.folder / shot
        out.mkdir(parents=True, exist_ok=True)
        times = np.arange(first, last + 1e-6, step)
        begin, drawn = time.time(), 0
        for k in range(0, len(times), args.every):
            path = out / f"{k + 1:04d}.png"
            if path.exists():
                continue
            t = float(times[k])
            whole = int(np.floor(t))
            scene.frame_set(whole + 1, subframe=t - whole)
            x, y, a = root(t)
            if pair:
                rig.matrix_world = partner.stand(x, y, a, t, luna_tag.TAP)
                y = -float(partner.road(t, luna_tag.TAP)[0])
            marks.location.y = (-y % PATCH) / luna.UNIT
            # A stopped render must not leave half a picture behind.
            render.filepath = str(path.with_suffix(".part.png"))
            bpy.ops.render.render(write_still=True)
            Path(render.filepath).rename(path)
            drawn += 1
        if drawn:
            print(f"{shot}: {drawn} frames, {(time.time() - begin) / drawn:.1f} s each")


if __name__ == "__main__":
    main()
