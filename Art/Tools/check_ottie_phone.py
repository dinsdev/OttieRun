"""Compare the phone's skinning with Blender on frames from every action.

Blender --factory-startup -b Art/Characters/Ottie-Film-Animation.blend \\
    --python-exit-code 1 -P Art/Tools/check_ottie_phone.py

Reads the game level from .work/phone/assets, repeats the shader's math in
NumPy and measures how far each vertex lands from the evaluated Blender surface.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

TOOLS = Path(__file__).parent
sys.path.insert(0, str(TOOLS))
from export_ottie_phone import MORPH, OUT, SKIN, deform, whiskers
from ottie_groom import array

FRAMES = (1, 9, 60, 337, 445, 550, 667, 770, 865, 893, 967, 1060)
# Four bones per vertex cannot follow the few hidden creases where more meet:
# between the legs and under the jaw. This share may miss by more than 6 mm.
LIMIT = 0.015


def load(level, meta):
    data = (OUT / f"{level}.bin").read_bytes()
    counts = np.frombuffer(data, "<u4", 12)
    offset, parts = 48, {}
    for i, name in enumerate(("fur", "bare", "eyes", "hairs")):
        rows, corners, morphs = counts[i * 2], counts[i * 2 + 1], counts[8 + i]
        width = 20 if name == "hairs" else 16
        v = np.frombuffer(data, "<f4", rows * width, offset).reshape(-1, width)
        offset += v.nbytes + corners * 4
        skin = np.frombuffer(data, SKIN, rows, offset)
        offset += skin.nbytes
        morph = np.frombuffer(data, MORPH, morphs, offset)
        offset += morph.nbytes
        parts[name] = v, skin, morph
    assert offset == len(data)
    return parts


def surface(objects, graph):
    points, tris, base = [], [], 0
    for obj in objects:
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        mesh.calc_loop_triangles()
        world = np.array(evaluated.matrix_world)
        co = array(mesh.vertices, "co", 3) @ world[:3, :3].T + world[:3, 3]
        points.append(co)
        tris.append(array(mesh.loop_triangles, "vertices", 3, np.int32) + base)
        base += len(co)
        evaluated.to_mesh_clear()
    points, tris = np.concatenate(points), np.concatenate(tris)
    return BVHTree.FromPolygons(points.tolist(), tris.tolist(), all_triangles=True)


def main():
    meta = json.loads((OUT / "ottie.json").read_text())
    bones = meta["bones"]
    poses = np.fromfile(OUT / "poses.bin", "<f4").reshape(meta["frames"], -1)
    parts = load("game", meta)
    skins = [
        o
        for o in bpy.data.collections["Ottie"].all_objects
        if o.type == "MESH" and not o.name.startswith(("Iris", "Sclera", "Catchlight"))
    ]
    for obj in skins:
        for mod in obj.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = 1

    def gaps(points, tree):
        return np.array([tree.find_nearest(p)[3] for p in points.tolist()])

    strands = sum(len(v) for v, _ in whiskers())
    scene, bad = bpy.context.scene, []
    for frame in FRAMES:
        scene.frame_set(frame)
        tree = surface(skins, bpy.context.evaluated_depsgraph_get())
        line = []
        for name, part in parts.items():
            gap = gaps(deform(*part, poses[frame - 1], bones)[0], tree)
            if name == "bare":
                # Whiskers come last. They are strands, with no Blender surface.
                gap = gap[: len(gap) - strands]
            far = (gap > 0.006).mean()
            line.append(f"{name} {np.median(gap) * 1000:.2f} mm, {far:.2%}")
            if np.median(gap) > 0.0005 or far > LIMIT:
                bad.append((frame, name))
        print(f"PHONE frame {frame}, median miss and share over 6 mm:", ", ".join(line))
    assert not bad, bad
    print("PASS phone skinning")


main()
