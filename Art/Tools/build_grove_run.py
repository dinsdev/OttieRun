"""Assemble the complete grove from the approved 2E scene in a separate draft."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_grove_forest import SHADE_MID, SUN_EDGE, SUN_MID, Bed
from grove import OTTIE
from grove_forest import BEYOND, ENTRY, EXIT, GLADE, HALL
from grove_forest import LIBRARY as FOREST
from grove_forms import world
from grove_ground import TILES
from grove_light import CARPET
from grove_obstacles import HAZARDS
from grove_obstacles import SCENE as PLAYED
from grove_run import DRAFT, SCENE, TESTS, WORK, route_spots

# Room each plant already takes, so the new ones grow between them.
ROOM = {name: r for name, _, r in SHADE_MID + SUN_EDGE + SUN_MID} | {
    "Red cap | Parasol": 1.3,
    "Red cap | Dome": 0.9,
    "Red cap | Button": 0.5,
    "Blue bells | Trio": 0.6,
    "Fern | Curl pair": 0.5,
}


def dress():
    """Bring the clearing after the tunnel up to the density of the first glade."""
    sources = {o.name: o for o in bpy.data.scenes[FOREST].objects}
    names = {o.data: name for name, o in sources.items()}
    bed = Bed(sources)
    bed.rng = np.random.default_rng(2606)
    groups = {n: bpy.data.collections[n] for n in (GLADE, ENTRY, HALL, EXIT, BEYOND)}
    for group in groups.values():
        for ob in group.objects:
            asset = names.get(ob.data, "")
            s = -ob.location.y
            if asset.startswith(("Broadleaf", "Canopy", "Shade tree")):
                bed.claim(ob.location.x, s, 1.4)
            elif asset in ROOM:
                bed.claim(ob.location.x, s, ROOM[asset] * ob.scale.x)
    before = sum(len(g.objects) for g in groups.values())
    for group, start, stop, density in [
        (groups[EXIT], 65.5, 86, 1.0),
        (groups[BEYOND], 86, 102, 0.8),
        (groups[BEYOND], 102, 122, 0.45),
    ]:
        bed.scatter(group, start, stop, 4.3, 6.4, SUN_MID, 7 * density, (0.85, 1.35))
        bed.scatter(
            group, start, stop, 3.45, 4.35, SUN_EDGE, 14 * density, (0.75, 1.15)
        )
    added = sum(len(g.objects) for g in groups.values()) - before
    print(f"{added} more plants beyond the tunnel")


def carpet():
    """Carry the bank moss on for two more sections with the same meshes."""
    group = bpy.data.collections[CARPET]
    shared = {ob.name.split(" | ")[1]: ob.data for ob in group.objects}
    for start in (80, 96):
        kind = f"{TILES[start]} tufts"
        ob = bpy.data.objects.new(f"{start:03d} m | {kind}", shared[kind])
        ob.location = (0, -start, 0)
        group.objects.link(ob)


def rows(scene):
    """Put the test rows aside and set one varied run along the trail."""
    tests = bpy.data.collections.new(TESTS)
    scene.collection.children.link(tests)
    run = bpy.data.collections[HAZARDS]
    for ob in list(run.objects):
        tests.objects.link(ob)
        run.objects.unlink(ob)
    for name, source, x, s in route_spots():
        ob = bpy.data.objects.new(name, bpy.data.objects[source].data)
        ob.location = world((x, s, 0))
        run.objects.link(ob)
    tests.hide_render = True
    bpy.context.view_layer.layer_collection.children[TESTS].hide_viewport = True


def build():
    scene = bpy.context.scene
    if not bpy.app.background or not bpy.data.filepath or scene.name != PLAYED:
        raise ValueError("Open the approved 2E grove in a fresh background session.")
    (lib,) = bpy.data.libraries
    if lib.is_missing or Path(bpy.path.abspath(lib.filepath)).resolve() != OTTIE:
        raise ValueError("Expected the neutral Ottie collection from Art/Characters.")
    lib.filepath = bpy.path.relpath(str(OTTIE))
    WORK.mkdir(parents=True, exist_ok=True)
    dress()
    carpet()
    rows(scene)
    scene.name = SCENE
    scene["Obstacles"] = (
        f"{HAZARDS} is one varied run. {TESTS} holds the matching rows, hidden. "
        "Alt+D on a copy adds another obstacle."
    )
    bpy.context.window.scene = scene
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DRAFT), compress=True, relative_remap=True)


if __name__ == "__main__":
    build()
