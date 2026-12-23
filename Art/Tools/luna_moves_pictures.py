"""Contact sheets and movies of Luna's Crouch, Bound and Tag, in Workbench.

Views are named in VIEWS. Bars on the ground hold still in the world, so a paw
that slides shows at once. In the Tag she is drawn beside Ottie.
"""

import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_moves as moves
import luna_run_pictures as base
from luna import UNIT

# Direction to the camera, target and frame size in units.
VIEWS = {
    "side": ((-1, 0, 0.06), (0, 0, 215), (1100, 620)),
    "left": ((1, 0, 0.06), (0, 0, 215), (1100, 620)),
    "front": ((-0.75, -1, 0.16), (0, 0, 225), (900, 640)),
    "rear": ((0, 1, 0.34), (0, 60, 215), (760, 640)),
    "chase": ((-0.55, 1, 0.3), (0, 30, 215), (900, 640)),
    "top": ((0, 0.001, 1), (0, 0, 0), (1100, 700)),
    "face": ((-0.55, -1, 0.1), (0, -200, 330), (420, 360)),
    "low": ((-0.9, -0.6, 0.02), (0, -60, 90), (700, 300)),
}
# In the Tag the target sits between them, in the space around Ottie.
PAIR = {
    "side": ((-1, 0, 0.06), (0, 110, 260), (1300, 660)),
    "left": ((1, 0, 0.06), (0, 110, 260), (1300, 660)),
    "front": ((-0.8, -1, 0.18), (-90, 110, 260), (1050, 700)),
    "rear": ((0, 1, 0.34), (-90, 110, 250), (1000, 720)),
    "chase": ((-0.55, 1, 0.3), (-90, 110, 250), (1000, 720)),
    "top": ((0, 0.001, 1), (-90, 110, 0), (1000, 760)),
    "face": ((-0.5, -1, 0.12), (-200, 80, 400), (560, 420)),
    "touch": ((-0.75, 0.8, 0.25), (-80, 40, 280), (420, 320)),
}
OTTIE = {"Glass": (0.05, 0.04, 0.05), "Frame": (0.05, 0.04, 0.05), "Eye": (0.95, 0.93, 0.9),
         "Sclera": (0.95, 0.93, 0.9), "Iris": (0.3, 0.15, 0.05), "Nose": (0.1, 0.05, 0.05)}  # fmt: skip


class Stage:
    """The scene around one clip. `show(t)` puts everything in place."""

    def __init__(self, rig, module):
        self.rig, self.module, self.clip = rig, module, module.clip()
        self.belt = base.studio()
        self.pair = hasattr(module, "TAP")
        self.views = PAIR if self.pair else VIEWS
        if self.pair:
            import luna_tag_partner

            self.partner = luna_tag_partner
            _, group = luna_tag_partner.bring(module.TAP)
            for obj in group.all_objects:
                if obj.type != "MESH":
                    continue
                if "ens" in obj.name or "ornea" in obj.name:
                    obj.hide_render = True
                    continue
                color = next(
                    (c for k, c in OTTIE.items() if k in obj.name), (0.62, 0.27, 0.12)
                )
                layer = obj.data.color_attributes.new("Tint", "FLOAT_COLOR", "POINT")
                layer.data.foreach_set("color", np.tile(np.array([*color, 1], np.float32), len(obj.data.vertices)))  # fmt: skip
                obj.data.color_attributes.active_color = layer
                obj.data.color_attributes.render_color_index = (
                    len(obj.data.color_attributes) - 1
                )

    def show(self, t):
        scene = bpy.context.scene
        scene.frame_set(int(t) + 1, subframe=t % 1)
        path = self.clip.path
        i = min(round(t * moves.FINE), len(path.go) - 1)
        if self.pair:
            self.rig.matrix_world = self.partner.beside(path, t, self.module.TAP)
            x, y, a = 0.0, -float(self.partner.road(t, self.module.TAP)[0]), 0.0
        else:
            x, y, a = path.at(i)
        # The bars repeat every 1000 units.
        turn = Matrix.Rotation(-a, 4, "Z")
        away = Vector(((-x) / UNIT, ((-y) % 2000 - 1000) / UNIT, 0))
        self.belt.matrix_world = turn @ Matrix.Translation(away)

    def aim(self, view, size=None):
        direction, target, frame = self.views[view]
        cam = bpy.data.objects.get("Moves | camera")
        if cam is None:
            cam = bpy.data.objects.new("Moves | camera", bpy.data.cameras.new("Moves"))
            bpy.context.scene.collection.objects.link(cam)
        cam.data.type, cam.data.ortho_scale = "ORTHO", frame[0] / UNIT
        goal = Vector(target) / UNIT
        cam.location = goal + 6 * Vector(direction).normalized()
        cam.rotation_euler = (goal - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.camera = cam
        return frame

    def frames(self, view, times, folder, width):
        scene = bpy.context.scene
        wide, tall = self.aim(view)
        scene.render.resolution_x = width
        scene.render.resolution_y = round(width * tall / wide / 2) * 2
        scene.render.resolution_percentage = 100
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob(f"{view}-*.png"):
            old.unlink()
        for k, t in enumerate(times):
            self.show(float(t))
            scene.render.filepath = str(folder / f"{view}-{k:04d}.png")
            bpy.ops.render.render(write_still=True)


def sheet(stage, view, times, folder, columns=5, width=440):
    """Frames read left to right, then down."""
    scratch = folder / "frames"
    stage.frames(view, times, scratch, width)
    rows = -(-len(times) // columns)
    out = folder / f"{view}.png"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-y", "-start_number", "0", "-i", f"{scratch}/{view}-%04d.png",
         "-vf", f"tile={columns}x{rows}:padding=3", "-frames:v", "1", str(out)],
        check=True,
    )  # fmt: skip
    for old in scratch.glob(f"{view}-*.png"):
        old.unlink()
    print(f"{out} at times {' '.join(f'{t:g}' for t in times)}", flush=True)


def movie(stage, view, folder, width=640, slow=1):
    """Every frame at 60 a second, or `slow` times slower."""
    scratch = folder / "frames"
    end = stage.clip.frames
    stage.frames(view, np.arange(0, end, 1 / slow), scratch, width)
    out = folder / f"{view}.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-y", "-framerate", "60", "-i", f"{scratch}/{view}-%04d.png",
         "-c:v", "libx264", "-threads", "3", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", str(out)],
        check=True,
    )  # fmt: skip
    for old in scratch.glob(f"{view}-*.png"):
        old.unlink()


def draw(rig, module, folder, views="side,front", times=None):
    """`times` is first:last:step or a comma list. Each view makes one sheet."""
    stage = Stage(rig, module)
    if times is None:
        times = np.linspace(0, stage.clip.frames, 20).round()
    elif ":" in times:
        first, last, step = map(float, times.split(":"))
        times = np.arange(first, last + 1e-6, step)
    else:
        times = [float(v) for v in times.split(",")]
    for view in views.split(","):
        sheet(stage, view, times, Path(folder))


def main():
    """BLEND MODULE FOLDER [VIEWS] [TIMES], for a file that is already built."""
    given = sys.argv[sys.argv.index("--") + 1 :]
    import importlib

    import luna_rig as lr

    bpy.ops.wm.open_mainfile(filepath=str(Path(given[0]).resolve()))
    draw(bpy.data.objects[lr.RIG], importlib.import_module(given[1]), *given[2:5])


if __name__ == "__main__":
    main()
