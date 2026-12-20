"""Export the selected character only, with embedded paint for macOS Quick Look."""

import sys
from pathlib import Path

import bpy

root = Path(__file__).resolve().parents[2]
target = root / (".work" if "draft" in sys.argv else "Art/Characters") / "Ottie.usdz"
for obj in bpy.context.scene.objects:
    obj.select_set(False)
for obj in bpy.data.collections["Ottie"].all_objects:
    obj.select_set(True)
    for mod in obj.modifiers:
        if mod.type == "SUBSURF":
            mod.render_levels = min(mod.render_levels, 1)
bpy.ops.wm.usd_export(
    filepath=str(target),
    selected_objects_only=True,
    export_subdivision="TESSELLATE",
    export_lights=False,
    export_cameras=False,
    convert_world_material=False,
    export_custom_properties=False,
    convert_orientation=True,
    export_global_forward_selection="NEGATIVE_Z",
    export_global_up_selection="Y",
    export_textures_mode="NEW",
    relative_paths=True,
    check_existing=False,
)
