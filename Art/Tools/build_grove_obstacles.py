"""Model the three obstacles and set matching review rows in a draft grove."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_grove_forest import Plant, triangles
from build_grove_light import compact
from check_ottie import read_values
from grove import OTTIE
from grove_forms import world
from grove_light import SCENE as LIT
from grove_obstacles import DRAFT, HAZARDS, LIBRARY, SCENE, WOOD, WORK, spots
from obstacle_assets import build_all


def cut_wood():
    """Fresh wood keeps some light of its own, so it still reads against the sun."""
    wood = Plant(WOOD, "f2d28c")
    wood.finish(
        wood.dye(),
        wood.math("Smooth", "MULTIPLY", 0.0, 0.0),
        glow=0.34,
        roughness=0.75,
        specular=0.14,
    )


def library():
    """One editable source per obstacle, apart from the forest."""
    scene = bpy.data.scenes.new(LIBRARY)
    scene.unit_settings.system = "METRIC"
    scene["Use"] = "Edit a source mesh here and every linked copy in the grove follows."
    for i, (name, clay) in enumerate(build_all().items()):
        ob = clay.make(name)
        compact(ob.data)
        scene.collection.objects.link(ob)
        ob.location.x = 3 * (1 - i)
        xyz = read_values(ob.data.vertices, "co", 3)
        low, high = xyz.min(axis=0), xyz.max(axis=0)
        size = (*(high - low)[:2], high[2])
        ob["Above ground (m)"] = [round(float(v), 3) for v in size]
        ob["Origin"] = "Lane center on the ground. +Y faces the player."
        ob["Triangles"] = triangles(ob.data)
        ob.asset_mark()
        ob.asset_data.description = "Gameplay obstacle for one 2 m lane."
        print(f"{name:20} {ob['Triangles']:>7,}  {ob['Above ground (m)'][:]}")


def rows(scene):
    group = bpy.data.collections.new(HAZARDS)
    scene.collection.children.link(group)
    for name, source, x, s in spots():
        ob = bpy.data.objects.new(name, bpy.data.objects[source].data)
        ob.location = world((x, s, 0))
        group.objects.link(ob)


def build():
    scene = bpy.context.scene
    if not bpy.app.background or not bpy.data.filepath or scene.name != LIT:
        raise ValueError("Open the approved 2D grove in a fresh background session.")
    (lib,) = bpy.data.libraries
    if lib.is_missing or Path(bpy.path.abspath(lib.filepath)).resolve() != OTTIE:
        raise ValueError("Expected the neutral Ottie collection from Art/Characters.")
    lib.filepath = bpy.path.relpath(str(OTTIE))
    WORK.mkdir(parents=True, exist_ok=True)
    cut_wood()
    library()
    rows(scene)
    scene.name = SCENE
    scene["Obstacles"] = (
        f"Hide {HAZARDS} for a clear trail. Alt+D on a copy adds another obstacle."
    )
    bpy.context.window.scene = scene
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DRAFT), compress=True, relative_remap=True)


if __name__ == "__main__":
    build()
