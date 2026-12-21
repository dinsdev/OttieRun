"""Rig the film character. Run on Ottie.blend in a background session.

By default only .work/film-rig/draft.blend is written. Use -- publish to
replace Art/Characters/Ottie-Film-Rig.blend after reviewing the draft.
"""

import sys
from pathlib import Path

import bpy

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
sys.path.insert(0, str(TOOLS))

import ottie_film_rig as film
from ottie_poses import keying_sets, make_library, test_pose
from ottie_rig import skeleton
from ottie_widgets import prepare_workspace, widgets
from render_ottie_rig import thumbnails

WORK = ROOT / ".work/film-rig"
SOURCE = ROOT / "Art/Characters/Ottie.blend"
RIG_FILE = SOURCE.with_name("Ottie-Film-Rig.blend")


def build():
    if not (bpy.app.background and Path(bpy.data.filepath).resolve() == SOURCE):
        raise ValueError("Open Ottie.blend in a fresh background session.")
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if not set(args) <= {"publish", "quick"}:
        raise ValueError("Pass -- publish for the rig, or -- quick for a bare draft.")
    WORK.mkdir(exist_ok=True, parents=True)
    dest = RIG_FILE if "publish" in args else WORK / "draft.blend"
    scene = bpy.context.scene
    scene.name = "Ottie | Film animation"
    rig = skeleton()
    film.fingers(rig)
    film.rolling_heel(rig)
    film.bind_film(rig)
    film.expressions(rig)
    film.finger_widgets(rig)
    widgets(rig)
    test_pose(rig, "Rest")
    orbit = bpy.data.objects["Studio orbit"]
    action = orbit.animation_data.action
    orbit.animation_data_clear()
    bpy.data.actions.remove(action)
    scene.frame_set(1)
    scene.camera.data.ortho_scale = 1.56
    scene.camera.location.z += 0.046
    scene.render.filepath = "//../../.work/film-rig/render/"
    if "quick" not in args:
        thumbnails(rig, WORK / "thumbnails")
        make_library(rig, WORK / "thumbnails")
        keying_sets(rig)
    prepare_workspace(rig)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    print(f"Saved {dest.name}, {dest.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    build()
