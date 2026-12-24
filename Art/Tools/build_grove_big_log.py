"""Add the three pieces of the big log to the grove's obstacle library, in a draft.

Blender --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/build_grove_big_log.py
Blender --factory-startup -b .work/grove-11/Grove.blend --python-exit-code 1 \
    -P Art/Tools/build_grove_big_log.py -- publish

The first command writes .work/grove-11/Grove.blend. Every other object stays as it is, and a
second run replaces only these pieces. The second command saves the checked draft over
Art/World/Grove.blend. A plain copy of the draft would lose the link to Ottie.
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from big_log_assets import PIECES, big_log
from build_grove_boulder import compact, save
from build_grove_forest import triangles
from check_ottie import read_values
from forest_forms import Clay
from grove import GROVE, ROOT
from grove_forest import ROOTS
from grove_obstacles import BIG_LOG, LIBRARY
from grove_run import SCENE

DRAFT = ROOT / ".work/grove-11/Grove.blend"


def model(kind, at):
    name = BIG_LOG[kind]
    old = bpy.data.objects.get(name)
    if old:
        mesh = old.data
        bpy.data.objects.remove(old)
        bpy.data.meshes.remove(mesh)
    clay = Clay()
    for p in big_log(kind):
        clay.add(p.points, p.faces, p.tones, p.material, p.normals, uv=p.uv[p.faces.ravel()], cover=p.cover)
    ob = clay.make(name)
    ob.vertex_groups.remove(ob.vertex_groups[ROOTS])
    compact(ob.data)
    bpy.data.scenes[LIBRARY].collection.objects.link(ob)
    ob.location = (at, 0, 0)
    xyz = read_values(ob.data.vertices, "co", 3)
    size = np.ptp(xyz, axis=0)
    ob["Above ground (m)"] = [round(float(v), 3) for v in (*size[:2], xyz[:, 2].max())]
    ob["Origin"] = "Lane center on the ground at the near end. The log runs along -Y."
    ob["Triangles"] = triangles(ob.data)
    ob.asset_mark()
    ob.asset_data.description = "One 4 m piece of the big log. A ramp or a blunt end, then as many middles as it needs."
    print(f"{ob.name:28} {ob['Triangles']:>7,}  {ob['Above ground (m)'][:]}")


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
    room = bpy.data.scenes[LIBRARY]
    left = min(o.location.x for o in room.objects if o.name not in BIG_LOG.values())
    for i, kind in enumerate(PIECES):
        model(kind, left - 3 * (i + 1))
    bpy.context.window.scene = scene
    save(DRAFT)


if __name__ == "__main__":
    main()
