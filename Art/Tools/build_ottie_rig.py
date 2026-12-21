"""Build the animation source from the original Storybook Ottie in background.

By default only .work/rig/draft.blend is written. Use -- publish to replace
the rig file after reviewing the draft. Never write to the neutral source.
"""

import sys
from pathlib import Path

import bpy

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
sys.path.insert(0, str(TOOLS))

from ottie_face import expressions
from ottie_poses import keying_sets, make_library, test_pose
from ottie_rig import skeleton
from ottie_skin import bind_character
from ottie_widgets import prepare_workspace, widgets
from render_ottie_rig import thumbnails

WORK = ROOT / ".work/rig"
SOURCE = ROOT / "Art/Characters/Ottie-Storybook.blend"
RIG_FILE = SOURCE.with_name("Ottie-Rig.blend")


def build():
    if not (bpy.app.background and Path(bpy.data.filepath).resolve() == SOURCE):
        raise ValueError("Open Ottie-Storybook.blend in a fresh background session.")
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if args not in ([], ["publish"]):
        raise ValueError(
            "Omit arguments for a draft, or pass -- publish for the animation source."
        )
    WORK.mkdir(exist_ok=True, parents=True)
    dest = RIG_FILE if args else WORK / "draft.blend"
    scene = bpy.context.scene
    scene.name = "Ottie | Animation"
    rig = skeleton()
    bind_character(rig)
    expressions(rig)
    widgets(rig)
    test_pose(rig, "Rest")
    # Leave the studio cameras and lights, with no legacy orbit on the timeline.
    orbit = bpy.data.objects["Studio orbit"]
    action = orbit.animation_data.action
    orbit.animation_data_clear()
    bpy.data.actions.remove(action)
    scene.frame_set(1)
    # Keep the raised heels, tail and crest inside F12 even in the stride.
    scene.camera.data.ortho_scale = 1.56
    scene.camera.location.z += 0.046
    scene.render.filepath = "//../../.work/rig/render/"
    thumbnails(rig, WORK / "thumbnails")
    make_library(rig, WORK / "thumbnails")
    keying_sets(rig)
    prepare_workspace(rig)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)


if __name__ == "__main__":
    build()
