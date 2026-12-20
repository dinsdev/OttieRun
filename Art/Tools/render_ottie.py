"""Render review stills or a full orbit of the neutral model."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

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


def sunset():
    """Light the pale tips against a darker studio for the coat study."""

    def set_light(key, position, watts, extent, color):
        lamp = bpy.data.objects["Softbox | " + key]
        lamp.location = position
        lamp.rotation_euler = (
            (Vector((0, 0, 0.68)) - lamp.location).to_track_quat("-Z", "Y").to_euler()
        )
        lamp.data.energy = watts
        lamp.data.color = color
        lamp.data.size = extent

    set_light("window", (-1.2, -1.45, 2.6), 107, 1.63, (0.78, 0.85, 1))
    set_light("bounce", (2.26, -1.46, 1.72), 160, 1.62, (1, 0.73, 0.43))
    set_light("sun", (1.78, 1.32, 1.99), 374, 0.8, (1, 0.57, 0.25))
    set_light("edge", (-0.71, 1.88, 2.53), 310, 0.89, (1, 0.63, 0.31))
    light = scene.world.node_tree.nodes["Background"]
    light.inputs[1].default_value = 0.18
    floor = bpy.data.materials["Studio | chalk"].node_tree.nodes
    floor["Principled BSDF"].inputs["Base Color"].default_value = (
        0.215,
        0.123,
        0.07,
        1,
    )
    floor["Principled BSDF"].inputs["Emission Color"].default_value = (
        0.117,
        0.066,
        0.055,
        1,
    )
    falloff = floor.get("Map Range")
    falloff.inputs["To Min"].default_value = 0.27
    falloff.inputs["To Max"].default_value = 0.68
    falloff.inputs["From Max"].default_value = 2.4


for name in args:
    if name in ("cpu", "draft", "Sunset"):
        continue
    if name == "spin":
        scene.camera = bpy.data.objects["Orbit"]
        scene.render.use_persistent_data = True
        scene.cycles.samples = 24
        scene.render.resolution_x = scene.render.resolution_y = 1024
        frames = root / ".work" / "orbit"
        frames.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(frames / "####")
        bpy.ops.render.render(animation=True)
        continue
    scene.camera = bpy.data.objects[name]
    render(
        name,
        640 if "draft" in args else (192 if name == "Chase" else 1536),
        6 if "draft" in args else 56,
    )

# Run the lighting change last. The saved .blend keeps the neutral studio.
if "Sunset" in args:
    scene.camera = bpy.data.objects["Portrait"]
    scene.frame_set(1)
    sunset()
    render("Sunset", 640 if "draft" in args else 1800, 6 if "draft" in args else 64)
