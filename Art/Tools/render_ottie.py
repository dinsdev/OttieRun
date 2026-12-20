"""Render review stills or a full orbit of the neutral model."""

import sys
from pathlib import Path

import bpy

root = Path(__file__).resolve().parents[2]
scene = bpy.context.scene
args = sys.argv[sys.argv.index("--") + 1 :]
out = root / ".work" if "draft" in args else root / "Art" / "Review" / "Ottie"
out.mkdir(parents=True, exist_ok=True)
if "cpu" not in args:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if any(dev.type == "METAL" for dev in prefs.get_devices_for_type("METAL")):
        prefs.compute_device_type = "METAL"
        for dev in prefs.devices:
            dev.use = dev.type == "METAL"
        scene.cycles.device = "GPU"


def render(name, size, samples):
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.cycles.samples = samples
    scene.render.filepath = str(out / (name + ".png"))
    bpy.ops.render.render(write_still=True)


for name in args:
    if name in ("cpu", "draft"):
        continue
    if name == "spin":
        scene.camera = bpy.data.objects["Orbit"]
        scene.render.use_persistent_data = True
        scene.cycles.samples = 10
        scene.render.resolution_x = scene.render.resolution_y = 768
        frames = root / ".work" / "orbit"
        frames.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(frames / "####")
        bpy.ops.render.render(animation=True)
        continue
    scene.camera = bpy.data.objects[name]
    render(
        name,
        640 if "draft" in args else (192 if name == "Chase" else 1152),
        6 if "draft" in args else 40,
    )
