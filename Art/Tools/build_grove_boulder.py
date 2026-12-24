"""Add the rolling boulder to the grove's obstacle library, in a draft.

Blender --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/build_grove_boulder.py
Blender --factory-startup -b .work/grove-10/Grove.blend --python-exit-code 1 \
    -P Art/Tools/build_grove_boulder.py -- publish

The first command writes .work/grove-10/Grove.blend. Every other object stays as it is, and a
second run replaces only the boulder. The second command saves the checked draft over
Art/World/Grove.blend. A plain copy of the draft would lose the link to Ottie.
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ottie_coat
from boulder_assets import PILE, STONE, boulder, grain
from build_grove_forest import Plant, triangles
from check_ottie import read_values
from forest_forms import Clay
from grove import GROVE, OTTIE, ROOT
from grove_forest import ROOTS
from grove_obstacles import BOULDER, GRANITE, LIBRARY
from grove_run import SCENE

WORK = ROOT / ".work/grove-10"
DRAFT = WORK / "Grove.blend"
# One repeat of the granite picture, and how far its flecks stand out, both in meters.
REPEAT, RISE = 0.5, 0.004


def clear():
    """Take an earlier boulder out, with everything that only it used."""
    ob = bpy.data.objects.get(BOULDER)
    if ob:
        mesh = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(mesh)
    for group, name in (
        (bpy.data.materials, f"Forest | {STONE}"),
        (bpy.data.images, GRANITE),
    ):
        if name in group:
            group.remove(group[name])


def granite():
    """Fine gray flecks over the painted stone. Under the moss they fade away."""
    ottie_coat.WORK = WORK
    picture = ottie_coat.packed_image(
        GRANITE, np.repeat(grain()[..., None], 3, 2), data=True
    )
    rock = Plant(f"Forest | {STONE}", "dfe3ea")
    flecks = rock.picture(picture, (1 / REPEAT, 1 / REPEAT, 0))
    dye = rock.dye()
    bare = rock.blend("Bare stone", "MIX", rock.cover(), flecks, (0.5, 0.5, 0.5, 1))
    rock.finish(
        rock.detail("Granite", dye, bare),
        rock.math("Fleck height", "MULTIPLY", bare, RISE),
        glow=0.05,
        roughness=0.82,
        specular=0.18,
    )


def compact(data):
    """One rounded normal per vertex, finer than the plants' so broad facets stay smooth."""
    loops = read_values(data.loops, "vertex_index", 1, np.int32).ravel()
    normals = np.zeros((len(data.vertices), 3), np.float32)
    normals[loops] = read_values(data.corner_normals, "vector", 3)
    data.attributes.remove(data.attributes["custom_normal"])
    free = data.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
    free.data.foreach_set("vector", (np.round(normals * 512) / 512).ravel())
    xyz = read_values(data.vertices, "co", 3)
    data.vertices.foreach_set(
        "co", (np.round(xyz * 8192) / 8192).astype(np.float32).ravel()
    )
    data.update()


def model():
    rock, pile = boulder()
    clay = Clay()
    clay.add(
        rock.points,
        rock.faces,
        rock.tones,
        STONE,
        rock.normals,
        uv=rock.charts.reshape(-1, 2),
        cover=rock.cover,
    )
    clay.add(pile.points, pile.faces, pile.tones, PILE, pile.normals)
    ob = clay.make(BOULDER)
    # Nothing holds a rolling stone to the ground.
    ob.vertex_groups.remove(ob.vertex_groups[ROOTS])
    compact(ob.data)
    room = bpy.data.scenes[LIBRARY]
    taken = {round(o.location.x) for o in room.objects}
    ob.location.x = next(x for x in range(-6, -60, -3) if x not in taken)
    room.collection.objects.link(ob)
    xyz = read_values(ob.data.vertices, "co", 3)
    size = np.ptp(xyz, axis=0)
    ob["Above ground (m)"] = [round(float(v), 3) for v in (*size[:2], xyz[:, 2].max())]
    ob["Origin"] = (
        "Lane center on the ground. +Y faces the player. It rolls about 0.8 m up."
    )
    ob["Triangles"] = triangles(ob.data)
    ob.asset_mark()
    ob.asset_data.description = "Rolling boulder for one 2 m lane."
    print(f"{ob.name:20} {ob['Triangles']:>7,}  {ob['Above ground (m)'][:]}")


def linked():
    (lib,) = bpy.data.libraries
    if lib.is_missing or Path(bpy.path.abspath(lib.filepath)).resolve() != OTTIE:
        raise ValueError("Expected the neutral Ottie collection from Art/Characters.")
    lib.filepath = bpy.path.relpath(str(OTTIE))


def save(path):
    """Compressed, with every relative path rewritten for the new folder."""
    linked()
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=True)


def main():
    scene = bpy.context.scene
    if not bpy.app.background or scene.name != SCENE:
        raise ValueError("Open the 2F grove in a fresh background session.")
    words = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if words == ["publish"]:
        if Path(bpy.data.filepath).resolve() != DRAFT:
            raise ValueError("Open the checked draft to publish it.")
        save(GROVE)
        return
    if words:
        raise ValueError("The only other step is publish.")
    clear()
    granite()
    model()
    bpy.context.window.scene = scene
    save(DRAFT)


if __name__ == "__main__":
    main()
