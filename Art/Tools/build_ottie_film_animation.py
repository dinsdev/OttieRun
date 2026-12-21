"""Move the approved actions onto the film rig. Run on Ottie-Film-Rig.blend.

The controls share their names, joints and channels with the Storybook rig, so
the actions, strips, markers and review cameras come across unchanged. `adapt`
then makes the few corrections that the new hands and body need. Pass
-- publish to write Art/Characters/Ottie-Film-Animation.blend, or -- draft to
read the rig from .work.
"""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
sys.path.insert(0, str(TOOLS))

from bpy_extras.anim_utils import action_get_channelbag_for_slot
from build_ottie_tag import gasp_shapes
from check_ottie_film_rig import GROUND, named, shape
from check_ottie_rig import positions
from ottie_poses import POSES
from ottie_rig import RIG, prop

WORK = ROOT / ".work/film-rig"
SOURCE = ROOT / "Art/Characters/Ottie-Film-Rig.blend"
OLD = SOURCE.with_name("Ottie-Animation.blend")
DEST = SOURCE.with_name("Ottie-Film-Animation.blend")
CLIPS = (
    "Run",
    "Idle",
    "Ready",
    "Dodge Left",
    "Dodge Right",
    "Jump",
    "Landing",
    "Slide",
    "Trip",
    "Recovery",
    "Tag",
)
PROPS = (
    "Run |",
    "Idle |",
    "Ready |",
    "Dodge |",
    "Jump |",
    "Slide |",
    "Trip |",
    "Tag |",
)


def bring():
    """Append the old scene, copy its timeline, then drop the old character."""
    scene = bpy.context.scene
    rig = bpy.data.objects[RIG]
    kept = set(bpy.data.objects)
    with bpy.data.libraries.load(str(OLD)) as (src, dst):
        dst.scenes = src.scenes
    old = dst.scenes[0]
    before = next(o for o in old.objects if o.type == "ARMATURE")
    anim = rig.animation_data
    for track in before.animation_data.nla_tracks:
        new = anim.nla_tracks.new()
        new.name = track.name
        for s in track.strips:
            clip = new.strips.new(s.action.name, round(s.frame_start), s.action)
            clip.name = s.name
            clip.action_slot = s.action_slot
            clip.action_frame_end = s.action_frame_end
            clip.action_frame_start = s.action_frame_start
            clip.frame_start, clip.frame_end = s.frame_start, s.frame_end
            clip.extrapolation = s.extrapolation
            clip.select = False
    anim.use_nla = True
    studio = bpy.data.collections["Studio"]
    moved = {}
    wanted = [m.camera for m in old.timeline_markers if m.camera]
    wanted += [o for o in old.objects if o.name.startswith((*PROPS, "Studio | "))]
    for obj in list(dict.fromkeys(wanted)):
        chain = [obj]
        while chain[-1].parent:
            chain.append(chain[-1].parent)
        for o in chain:
            if o not in moved and o not in kept:
                studio.objects.link(o)
                moved[o] = True
    for m in old.timeline_markers:
        scene.timeline_markers.new(m.name, frame=m.frame).camera = m.camera
    for key in ("fps", "fps_base"):
        setattr(scene.render, key, getattr(old.render, key))
    scene.sync_mode = old.sync_mode
    scene.frame_start, scene.frame_end = old.frame_start, old.frame_end
    missing = [n for n in CLIPS if n not in bpy.data.actions]
    if missing:
        raise ValueError(f"Actions did not arrive: {missing}")
    for name in CLIPS:
        bpy.data.actions[name].use_fake_user = True
    bpy.data.scenes.remove(old)
    for obj in list(bpy.data.objects):
        # Control shapes and rest surfaces live outside every collection.
        if obj not in kept and obj not in moved:
            bpy.data.objects.remove(obj, do_unlink=True)
    for action in list(bpy.data.actions):
        # The appended file carries its own pose library under the same names.
        if action.name[:-4] in {f"{i:02d} {n}" for i, n in enumerate(POSES)}:
            bpy.data.actions.remove(action)
    bpy.data.orphans_purge(do_recursive=True)
    return rig


def bag(name):
    action = bpy.data.actions[name]
    return action_get_channelbag_for_slot(action, action.slots[0])


def verify_channels(rig):
    """Every curve must still drive a control that exists on this rig."""
    for name in CLIPS:
        for curve in bag(name).fcurves:
            rig.path_resolve(curve.data_path)


def bake(channels, path, axis, values):
    """Replace one channel with a key per frame. Cycles stay in place."""
    curve = channels.fcurves.find(path, index=axis)
    points = curve.keyframe_points
    points.clear()
    points.add(len(values))
    for p, (i, v) in zip(points, enumerate(values)):
        p.co = (1 + i, v)
        p.interpolation = "LINEAR"
    curve.update()


def spread(rows, radius=5):
    """Hold each correction a little longer, then ease in and out of it."""
    size = np.linalg.norm(rows, axis=1)
    n = len(rows)
    held = np.array(
        [
            rows[lo + size[lo : i + radius + 1].argmax()]
            for i in range(n)
            for lo in (max(0, i - radius),)
        ]
    )
    padded = np.pad(held, ((radius, radius), (0, 0)), mode="edge")
    return np.array([padded[i : i + 2 * radius + 1].mean(axis=0) for i in range(n)])


def deepest(points, tree):
    """Vector that carries the most buried point back to the surface."""
    worst, move = 0.0, np.zeros(3)
    for p in points.tolist():
        hit, normal, _, gap = tree.find_nearest(p, 0.04)
        if not hit or gap <= worst:
            continue
        if sum((a - b) * c for a, b, c in zip(p, hit, normal)) < 0:
            worst, move = gap, np.array(hit) - p
    return move


def correct(rig, name):
    """Measure one clip, then clear the longer toes and fuller hands.

    A foot rises by exactly the depth its toes reach below the floor. A hand
    moves out, through its shoulder, until it rests on the glasses or cheek.
    """
    scene = bpy.context.scene
    anim = rig.animation_data
    anim.use_nla = False
    baked = {}
    pose = rig.pose.bones
    hands = {s: bpy.data.objects[f"Film hand.{s}"] for s in "LR"}
    digits = {
        s: np.array([v.co.z for v in o.data.vertices]) < 0.40 for s, o in hands.items()
    }
    solids = [o.name for o in bpy.data.collections["Glasses"].objects]
    action = bpy.data.actions[name]
    channels = bag(name)
    anim.action, anim.action_slot = action, action.slots[0]
    count = int(action.frame_range[1])
    for attempt in range(3):
        lift = {s: np.zeros(count) for s in "LR"}
        push = {s: np.zeros((count, 3)) for s in "LR"}
        for i in range(count):
            scene.frame_set(1 + i)
            for side in "LR":
                if attempt == 0:
                    low = min(
                        positions(bpy.data.objects[n])[:, 2].min()
                        for n in named(*GROUND)
                        if n.endswith(side)
                    )
                    lift[side][i] = max(0.0, -low - 0.0006)
                points = positions(hands[side])[digits[side]][::2]
                if points[:, 2].max() < 0.62:
                    continue
                shift = np.zeros(3)
                for part in (*solids, "Head | face and nape"):
                    slack = 0.0015 if part.startswith("Head") else 0.0004
                    way = deepest(points, shape(part)[2])
                    depth = np.linalg.norm(way)
                    if depth > slack and depth > np.linalg.norm(shift):
                        shift = way * (1 - 0.6 * slack / depth)
                pb = pose["Shoulder." + side]
                up = pb.parent
                frame = up.matrix @ up.bone.matrix_local.inverted()
                frame = (frame @ pb.bone.matrix_local).to_3x3()
                push[side][i] = frame.inverted() @ Vector(shift)
        busy = False
        for side in "LR":
            if lift[side].max() > 0:
                path = pose["Foot IK." + side].path_from_id("location")
                curve = channels.fcurves.find(path, index=2)
                old = np.array([curve.evaluate(1 + i) for i in range(count)])
                baked[f"{path}|2"] = (old + lift[side]).tolist()
                bake(channels, path, 2, old + lift[side])
                print(f"{name} foot.{side} up to {lift[side].max() * 1000:.1f} mm")
            if np.abs(push[side]).max() > 0:
                busy = True
                path = pose["Shoulder." + side].path_from_id("location")
                rows = spread(push[side])
                for axis in range(3):
                    curve = channels.fcurves.find(path, index=axis)
                    old = np.array([curve.evaluate(1 + i) for i in range(count)])
                    baked[f"{path}|{axis}"] = (old + rows[:, axis]).tolist()
                    bake(channels, path, axis, old + rows[:, axis])
                size = np.linalg.norm(rows, axis=1).max() * 1000
                print(f"{name} hand.{side} out by up to {size:.1f} mm")
        if not busy:
            break
    return baked


def adapt(rig):
    """Measure every clip in its own session, then key the results here."""
    raw = WORK / "raw.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(raw), compress=False, copy=True)

    def measure(name):
        out = WORK / f"{name}.json"
        out.unlink(missing_ok=True)
        command = [bpy.app.binary_path, "--factory-startup", "-b", str(raw)]
        command += ["--python-exit-code", "1", "-P", __file__, "--", "clip", name]
        done = subprocess.run(command, check=False, capture_output=True, text=True)
        if done.returncode:
            raise RuntimeError(done.stdout + done.stderr)
        return done.stdout, json.loads(out.read_text())

    longest_first = sorted(CLIPS, key=lambda n: -bpy.data.actions[n].frame_range[1])
    with ThreadPoolExecutor(6) as pool:
        results = dict(zip(longest_first, pool.map(measure, longest_first)))
    raw.unlink()
    for name, (log, baked) in results.items():
        print("\n".join(x for x in log.splitlines() if x.endswith(" mm")))
        channels = bag(name)
        for key, values in baked.items():
            path, axis = key.rsplit("|", 1)
            bake(channels, path, int(axis), values)
        # Reset the finger curl like every other control.
        for side in "LR":
            pb = rig.pose.bones["Fingers." + side]
            for axis in range(3):
                curve = channels.fcurves.new(
                    pb.path_from_id("rotation_euler"), index=axis
                )
                curve.keyframe_points.insert(1, 0)


def build():
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if args[:1] == ["clip"]:
        baked = correct(bpy.data.objects[RIG], args[1])
        (WORK / f"{args[1]}.json").write_text(json.dumps(baked))
        return
    if not set(args) <= {"draft", "publish"}:
        raise ValueError("Use -- draft, -- publish, or no arguments.")
    source = WORK / "draft.blend" if "draft" in args else SOURCE
    if not (bpy.app.background and Path(bpy.data.filepath).resolve() == source):
        raise ValueError(f"Open {source.name} in a fresh background session.")
    rig = bring()
    prop(rig, "Gasp", "Round the open mouth for the shoulder tag")
    gasp_shapes(rig)
    verify_channels(rig)
    adapt(rig)
    bpy.context.scene.name = "Ottie | Film actions"
    bpy.context.scene.frame_set(1)
    dest = DEST if "publish" in args else WORK / "animation.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    print(f"Saved {dest.name}, {dest.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    build()
