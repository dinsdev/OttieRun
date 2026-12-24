"""Light the grove as a strip of 16 m tiles that Unity can string together forever.

for step in meshes bake hazards far; do
    Blender --factory-startup -b Art/World/Grove.blend --python-exit-code 1 \
        -P Art/Tools/export_grove_game.py -- $step
done

The game shuffles its trail, but the film light is fixed. A tree throws its shade
onto the tile before it, so a tile only looks right in front of the neighbor it was
lit with. The strip below puts every pair the game may join side by side, and each
copy keeps the light of its own place. Nothing in the open file is saved.
Each step changes the open scene, so each needs a fresh Blender.

`meshes` makes light copies of the approved plants. `bake` stores the film light.
`hazards` lights the three obstacles once by the sun and once by the sky, so the game
can mix them for any spot, and keeps the faint light of their own apart. `far` paints
what lies beyond the last tile. The results land in .work/grove-game, where
pack_grove_game.py picks them up.
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_grove_phone as phone
from check_ottie import read_values
from grove import ROOT
from grove_ground import HILLS, STEP
from grove_light import AIR, BEAMS
from grove_obstacles import HAZARDS, LIBRARY, OBSTACLES, WOOD
from grove_run import SCENE

WORK = ROOT / ".work/grove-game"
# Where each kind of tile starts in the film.
SOURCE = {"Glade": 0, "Approach": 16, "Cathedral": 32, "Daylight": 48}
SOURCE |= {"Exit": 64, "Clearing": 80}
# The strip, in order. Tiles without a name only cast light and shade on the others.
STRIP = [
    ("Daylight", None),
    ("Exit", "Exit 1"),
    ("Clearing", "Clearing"),
    ("Glade", "Glade 1"),
    ("Approach", "Approach"),
    ("Cathedral", "Cathedral 1"),
    ("Daylight", "Daylight 1"),
    ("Cathedral", "Cathedral 2"),
    ("Daylight", "Daylight 2"),
    ("Exit", "Exit 2"),
    ("Glade", "Glade 2"),
    ("Approach", None),
    ("Cathedral", None),
]
FIRST = 1
NAMED = [name for _, name in STRIP if name]
ROUGH = "rough" in sys.argv
# `bake "Cathedral 1"` lights one tile alone, for a quick look. It leaves the trail's light as it was.
ONLY = None
# Outer edge of the slopes, and how far a slope eases to the height all tiles share.
WIDE, EASE = 48, 5
# The sheet under each obstacle, in meters and points across.
SHEET, CELLS = 3.2, 65


def slopes(start):
    """The hills beside one tile, eased to one shared height where tiles meet."""
    rows, cols = 9, 14
    s = np.linspace(0, STEP, rows)
    x = 10 + (WIDE - 10) * np.linspace(0, 1, cols) ** 1.5
    parts, base = [], 0
    for side, name in ((1, "Left"), (-1, "Right")):
        ob = bpy.data.objects[f"{HILLS} | {name}"]
        mesh = ob.data
        xyz = read_values(mesh.vertices, "co", 3) @ np.array(ob.matrix_world)[:3, :3].T
        xyz = xyz + np.array(ob.matrix_world)[:3, 3]
        mesh.calc_loop_triangles()
        tris = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
        tree = BVHTree.FromPolygons(xyz.tolist(), tris.tolist())
        dye = phone.dyes(mesh)

        def height(px, ps):
            hit = tree.ray_cast(Vector((px, -ps, 60)), Vector((0, 0, -1)))
            return hit[0].z, dye[tris[hit[2]]].mean(axis=0)

        inner = [min(max(v, 10.02), WIDE - 0.05) for v in x]
        shared = np.array(
            [np.mean([height(side * v, j * STEP)[0] for j in range(11)]) for v in inner]
        )
        points, tones = [], []
        for v in s:
            near = min(v, STEP - v) / EASE
            blend = np.clip(near, 0, 1) ** 2 * (3 - 2 * np.clip(near, 0, 1))
            for k, u in enumerate(inner):
                z, tone = height(side * u, min(max(start + v, 0.05), 191.9))
                points.append((side * x[k], -(start + v), shared[k] * (1 - blend) + z * blend))
                tones.append(tone)
        points = np.array(points)
        faces = []
        for i in range(rows - 1):
            for j in range(cols - 1):
                a = i * cols + j
                quad = [(a, a + cols, a + cols + 1), (a, a + cols + 1, a + 1)]
                faces += [t[::-1] if side < 0 else t for t in quad]
        faces = np.array(faces)
        a, b, c = (points[faces[:, i]] for i in range(3))
        if np.cross(b - a, c - a)[:, 2].mean() < 0:
            faces = faces[:, ::-1]
        a, b, c = (points[faces[:, i]] for i in range(3))
        normal = np.zeros_like(points)
        for i in range(3):
            np.add.at(normal, faces[:, i], np.cross(b - a, c - a))
        parts.append((points, phone.unit(normal), np.array(tones), faces + base))
        base += len(points)
    return [np.concatenate(v) for v in zip(*parts, strict=True)]


def plants(scene):
    """The film scenery without obstacles or clouds. Every tile may come close."""
    hazards = set(bpy.data.collections[HAZARDS].objects)
    for ob, budget, far, spot in GATHER(scene):
        long = ob.name.startswith((HILLS, "Beyond", "Cloud"))
        if ob in hazards or long or not 1 <= spot <= 6:
            continue
        family = ob.data.name.split(" | ")[0].split(".")[0]
        far = int(abs(ob.location.x) > 11)
        if family == "Canopy" and far:
            far = 2
        yield ob, budget, far, spot


def rounded(row, tip):
    """A leaf three points wide, as a fan that keeps its fold and its whole outline.

    The first nine points also make a plainer leaf, which `pack_grove_game.py` uses for small ones.
    """
    keep = [1, 3, 5, *(row * 3 + c for c in range(3)), tip * 3 - 3, tip * 3 - 1, tip * 3 + 1]
    right = [r * 3 + 2 for r in range(1, tip + 1)]
    around = [1, *right, tip * 3 + 1, *(p - 2 for p in right[::-1])]
    keep += [p for p in around if p not in keep]
    at = [keep.index(p) for p in around]
    return keep, [(4, a, b) for a, b in zip(at, at[1:] + at[:1], strict=True)]


GATHER, LIGHT, LEAN = phone.gather, phone.light, phone.lean
FEW = phone.LEAVES
# Bushes and trees beside the trail come within a few meters of the opening camera.
CLOSE = FEW | {
    (18, 10): (rounded(3, 5), *FEW[(18, 10)][1:]),
    (15, 8): (rounded(2, 4), *FEW[(15, 8)][1:]),
}


# The low twigs hang right beside him, so near ones keep the whole film leaf.
TWIG = phone.grid((0, 1, 2), (0, 1, 2), 3)


# A moss sprig folded down its middle, and a blade of grass that bends once.
SPRIG = phone.kite(0, 2, 3, 4)
GRASS = [0, 2, 3, 6], [(0, 2, 1), (1, 2, 3)]
# A cream spot keeps its round edge. Three of its rings and one point close it, so the film's
# lid is not needed.
RINGS = [r * 18 + i for r in (0, 2, 3) for i in range(18)] + [4 * 18]
AROUND = [(r * 18 + i, r * 18 + (i + 1) % 18) for r in range(3) for i in range(18)]
SPOT = RINGS, [t for a, b in AROUND[:36] for t in ((a, b, b + 18), (a, b + 18, a + 18))]
SPOT[1].extend((a, b, 54) for a, b in AROUND[36:])
# A clover leaf keeps its whole outline too, so its neighbors meet it without a gap.
HALVES = (2, 4, 9), (2, 9, 12), (12, 9, 14), (12, 14, 17), (17, 14, 19), (17, 19, 24), (17, 24, 29), (17, 29, 28), (17, 28, 27)
HALVES += tuple(tuple(p // 5 * 5 + 4 - p % 5 for p in t[::-1]) for t in HALVES)
CLOVER = sorted({p for t in HALVES for p in t})
CLOVER = CLOVER, [tuple(CLOVER.index(p) for p in t) for t in HALVES]
SMALL = {(6, 2): (SPRIG,) * 3, (7, 3): (GRASS,) * 3, (90, 72): (SPOT,) * 3, (19, 18): (([], []),) * 3}
SMALL[(30, 20)] = CLOVER, *FEW[(30, 20)][1:]
# Share of the film's small blades to keep, beside the trail and behind.
WOOL, VERGE = {"Forest | Wool": (0.9, 0)}, {phone.FRINGE: (0.95, 0.4)}
DENSE = {"Root arch": (1, 0.5), "Moss": (0.62, 0.3)}


def light(source, budget, far, seed):
    name = source.data.name
    phone.LEAVES = (CLOSE if name.startswith(("Bush", "Broadleaf", "Canopy")) else FEW) | SMALL
    if name.startswith("Broadleaf"):
        phone.LEAVES = phone.LEAVES | {(9, 4): (TWIG, *FEW[(9, 4)][1:])}
    pile = next((v for k, v in DENSE.items() if name.startswith(k)), (0.85, 0.35))
    phone.SHARE = {"Forest | Moss pile": pile} | WOOL | VERGE
    arrays, names = LIGHT(source, budget, far, seed, whole=True)
    if name.startswith("Root arch"):
        seat(source.data, arrays)
    return arrays, names


def seat(mesh, arrays):
    """Set each sprig on the lighter root exactly as deep as it sits in the film's.

    In the film many sprigs sink into the moss, and the ones that stand clear make clusters.
    """
    xyz, normal, _, _, tris, _, _, leaf = arrays
    points = read_values(mesh.vertices, "co", 3)
    faces = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
    slot = read_values(mesh.loop_triangles, "material_index", 1, np.int32).ravel()
    bark = faces[slot == [m.name for m in mesh.materials].index("Forest | Bark")]
    film = BVHTree.FromPolygons(points.tolist(), bark.tolist())
    light = BVHTree.FromPolygons(xyz.tolist(), tris[leaf[tris[:, 0]] < 0].tolist())
    on = np.flatnonzero(leaf >= 0)
    _, first, mine = np.unique(leaf[on], return_index=True, return_inverse=True)
    root = xyz[on[first]]
    move = np.zeros_like(root)
    for i, p in enumerate(root):
        spot, _, _, off = film.find_nearest(Vector(p))
        if off < 0.2:
            move[i] = np.array(light.find_nearest(spot)[0]) - spot + 0.004 * normal[on[first[i]]]
    xyz[on] += move[mine]
    print(f"  moved {len(root):,} sprigs by {np.linalg.norm(move, axis=1).mean() * 100:.1f} cm")


def meshes(scene):
    phone.WORK, phone.gather, phone.light = WORK, plants, light
    phone.meshes(scene)
    looks = phone.json.loads((WORK / "looks.json").read_text())
    bank = looks.index("Moss banks")
    for name, start in SOURCE.items():
        path = WORK / f"section-{start // STEP + 1:02d}.npz"
        d = dict(np.load(path))
        xyz, normal, dye, tris = slopes(start)
        n, m = len(d["xyz"]), len(xyz)
        extra = {
            "xyz": xyz,
            "normal": normal,
            "dye": dye,
            "uv": np.zeros((m, 2)),
            "tris": tris + n,
            "slots": np.full(len(tris), bank),
            "small": np.zeros(len(tris), bool),
            "height": np.zeros(m),
            "leaf": np.full(m, -1),
        }
        d = {k: np.concatenate((d[k], extra[k])) for k in d}
        np.savez(WORK / f"tile-{name}.npz", **d)
        path.unlink()
        print(f"GAME tile {name}: {len(d['tris']):,} faces")


def lamps(scene):
    """Move the tunnel's lamps along with their tiles. The sun stays."""
    for ob in [o for o in scene.objects if o.type == "LIGHT" and o.data.type != "SUN"]:
        ob.hide_render = True
        if ob.name.startswith("Bounce"):
            continue  # These two light only the film's Ottie.
        place = ob.matrix_world.copy()
        at = -place.translation.y
        kind = next(k for k, s in SOURCE.items() if s <= at < s + STEP)
        for i, (tile, _) in enumerate(STRIP):
            # The last two light the way out of the tunnel, so they follow Daylight.
            if tile != kind or (tile == "Exit" and STRIP[i - 1][0] != "Daylight"):
                continue
            copy = bpy.data.objects.new(f"{ob.name} at {i}", ob.data)
            scene.collection.objects.link(copy)
            matrix = place.copy()
            matrix.translation.y -= i * STEP - SOURCE[tile]
            copy.matrix_world = matrix


def bake(scene):
    looks = phone.json.loads((WORK / "looks.json").read_text())
    stuff = [phone.plain(n) for n in looks]
    lamps(scene)
    for ob in scene.objects:
        if ob.type != "LIGHT":
            ob.hide_render = True
    group = bpy.data.collections.new("Strip")
    scene.collection.children.link(group)
    made = []
    for i, (tile, name) in enumerate(STRIP):
        d = dict(np.load(WORK / f"tile-{tile}.npz"))
        d["xyz"] = d["xyz"] - np.array([0, i * STEP - SOURCE[tile], 0])
        pick = phone.probe(d)
        xyz, normal, dye, tris, slots = phone.split(d, pick)
        chart = np.zeros((tris.size, 2))
        data = phone.faces_mesh(f"Tile {i}", xyz, tris, slots, stuff, normal, dye, chart)
        ob = bpy.data.objects.new(f"Tile {i}", data)
        group.objects.link(ob)
        if name and ONLY in (None, name):
            np.savez(WORK / f"strip-{name}.npz", **d)
            layer = data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
            data.color_attributes.active_color = layer
            made.append((i, name, ob, len(d["xyz"])))
    phone.ROUGH = ROUGH
    phone.cycles(scene)
    view(scene)
    for i, name, ob, start in made:
        phone.only(ob)
        scene.camera.location = (0, 9 - i * STEP, 2.89)
        bpy.ops.object.bake(type="COMBINED")
        value = read_values(ob.data.color_attributes["Light"].data, "color", 4)
        np.save(WORK / f"raw-{name}.npy", value[start:, :3])
        print(f"GAME baked {name}, mean {value[start:, :3].mean(axis=0).round(3)}", flush=True)
    if ONLY:
        return
    phone.WORK = WORK
    phone.MAP, phone.FROM = (192, 512 * len(NAMED)), FIRST * STEP
    phone.ALONG = STEP * len(NAMED)
    phone.trail(scene, group)


def view(scene):
    settings = scene.render.bake
    settings.target = "VERTEX_COLORS"
    settings.use_pass_direct = settings.use_pass_indirect = True
    settings.use_pass_emit = settings.use_pass_diffuse = True
    settings.use_pass_transmission = settings.use_pass_glossy = True
    settings.use_clear = True
    settings.view_from = "ACTIVE_CAMERA"
    eye = bpy.data.objects.new("Bake view", bpy.data.cameras.new("Bake view"))
    scene.collection.objects.link(eye)
    scene.camera = eye
    eye.location = (0, 12, 2.89)


# The branch passes right in front of the camera, so its leaves keep the film's whole outline.
# Each canopy leaf also keeps its fold. The hem's round leaves are flat enough to do without.
FULL = (
    [1, *range(3, 12), 12, 14],
    [(0, 2, 1), (0, 3, 2)]
    + [t for a in (1, 2, 4, 5) for t in ((a, a + 1, a + 4), (a, a + 4, a + 3))]
    + [(7, 8, 10), (8, 11, 10), (8, 9, 11)],
)
HEM = [1, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17], [(0, 2, 1), *((a, a + i, a + j) for a in (1, 3, 5, 7) for i, j in ((1, 3), (3, 2)))]
# Sawn faces by their points, as rings out from the middle and points around each.
SAWN = {960: (15, 64), 480: (12, 40), 420: (15, 28), 360: (15, 24)}


def way(xyz, tris):
    """Where a set of faces points as a whole."""
    a, b, c = (xyz[tris[:, i]] for i in range(3))
    return np.cross(b - a, c - a).sum(axis=0)


def sawn(xyz, tris):
    """Thin the big sawn faces around their middle only. Collapsing them would smear the painted rings."""
    label = np.arange(len(xyz))
    while True:
        low, before = label[tris].min(axis=1), label.copy()
        for i in range(3):
            np.minimum.at(label, tris[:, i], low)
        if (label == before).all():
            break
    faces, rest = [], np.ones(len(tris), bool)
    for part in np.unique(label[tris]):
        mine = label[tris[:, 0]] == part
        spots = np.unique(tris[mine])
        if len(spots) not in SAWN:
            continue
        rings, around = SAWN[len(spots)]
        a = spots.reshape(rings, around)[:, :: 2 if around > 28 else 1]
        b = np.roll(a, -1, axis=1)
        fresh = [np.stack(t, -1).reshape(-1, 3) for t in ((a[:-1], b[:-1], b[1:]), (a[:-1], b[1:], a[1:]))]
        fresh = np.concatenate(fresh)
        # Keep the side that the player sees.
        faces.append(fresh if way(xyz, fresh) @ way(xyz, tris[mine]) > 0 else fresh[:, ::-1])
        rest &= ~mine
    return np.concatenate(faces), rest


def reducer(names):
    """The usual reducer, with the sawn faces kept apart from it."""

    def lean(xyz, dye, chart, tris, slot, share):
        if names[slot] != WOOD:
            return LEAN(xyz, dye, chart, tris, slot, share)
        faces, rest = sawn(xyz, tris)
        # Cut wood has no picture, so its chart can stay empty.
        out = [LEAN(xyz, dye, np.zeros((faces.size, 2)), faces, slot, 1)]
        if rest.any():
            out.append(LEAN(xyz, dye, chart[np.repeat(rest, 3)], tris[rest], slot, share))
            out[1][4][:] += len(out[0][0])
        return [np.concatenate(p) for p in zip(*out)]

    return lean


def hazards(scene):
    """Each obstacle alone on open ground, lit by the sun and then by the sky."""
    library = bpy.data.scenes[LIBRARY]
    sources = {n: next(o for o in library.objects if o.data and o.data.name == n) for n in OBSTACLES}
    copies = {}
    # Every moss sprig of the film, folded in two triangles like those on the arches.
    phone.LEAVES = FEW | {(15, 8): (FULL, *FEW[(15, 8)][1:]), (18, 10): (HEM, *FEW[(18, 10)][1:]), (6, 2): SMALL[(6, 2)]}
    phone.SHARE = {"Forest | Moss pile": (1, 0.5)}
    for n, ob in sources.items():
        ob.data.calc_loop_triangles()
        phone.lean = reducer([m.name for m in ob.data.materials])
        copies[n] = phone.light(ob, 6000, 0, 1, whole=True)
        if "Forest | Moss pile" in copies[n][1]:
            seat(ob.data, copies[n][0])
    for ob in scene.objects:
        ob.hide_render = not (ob.type == "LIGHT" and ob.data.type == "SUN")
    ground = bpy.data.meshes.new("Ground")
    ground.from_pydata([(-30, 30, -0.002), (-30, -30, -0.002), (30, -30, -0.002), (30, 30, -0.002)], [], [(0, 1, 2, 3)])
    earth = bpy.data.materials.new("Ground")
    bsdf = earth.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.62, 0.33, 0.12, 1)
    bsdf.inputs["Roughness"].default_value = 1
    ground.materials.append(earth)
    scene.collection.objects.link(bpy.data.objects.new("Ground", ground))
    # A scrap of white paper far from the obstacle reads the light on open ground.
    paper = bpy.data.meshes.new("White")
    paper.from_pydata([(8, 1, 0.003), (8, 0, 0.003), (9, 0, 0.003), (9, 1, 0.003)], [], [(0, 1, 2, 3)])
    white = bpy.data.materials.new("White")
    white.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1)
    white.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    white.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    paper.materials.append(white)
    sheet = bpy.data.objects.new("White", paper)
    scene.collection.objects.link(sheet)
    paper.color_attributes.active_color = paper.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
    # And a finer sheet under the obstacle reads the sky it keeps off the ground.
    at = np.linspace(-SHEET / 2, SHEET / 2, CELLS)
    under = bpy.data.meshes.new("Under")
    cells = [(i * CELLS + j, i * CELLS + j + 1, (i + 1) * CELLS + j + 1, (i + 1) * CELLS + j) for i in range(CELLS - 1) for j in range(CELLS - 1)]
    under.from_pydata([(x, y, 0.003) for y in at for x in at], [], cells)
    under.materials.append(white)
    shade = bpy.data.objects.new("Under", under)
    for ray in ("camera", "diffuse", "glossy", "transmission", "shadow"):
        setattr(shade, f"visible_{ray}", False)
    scene.collection.objects.link(shade)
    under.color_attributes.active_color = under.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
    phone.ROUGH = ROUGH
    phone.cycles(scene)
    scene.cycles.samples = 16 if ROUGH else 512
    view(scene)
    # The film gives every plant a faint light of its own, the same in sun and shade.
    scene.render.bake.use_pass_emit = False
    sun = next(o for o in scene.objects if o.type == "LIGHT" and not o.hide_render)
    sky = scene.world.node_tree.nodes["Background"].inputs["Strength"]
    full = sky.default_value
    for n, (arrays, names) in copies.items():
        keys = ("xyz", "normal", "dye", "uv", "tris", "slots", "small", "leaf")
        d = dict(zip(keys, arrays, strict=True))
        stuff = [phone.plain(k) for k in names]
        pick = phone.probe(d)
        xyz, normal, dye, tris, slots = phone.split(d, pick)
        data = phone.faces_mesh(n, xyz, tris, slots, stuff, normal, dye, np.zeros((tris.size, 2)))
        ob = bpy.data.objects.new(f"Lit {n}", data)
        scene.collection.objects.link(ob)
        data.color_attributes.active_color = data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
        glow = np.empty(len(d["xyz"]))
        for k, name in enumerate(names):
            surface = bpy.data.materials[name].node_tree.nodes["Principled BSDF"]
            glow[d["tris"][d["slots"] == k]] = surface.inputs["Emission Strength"].default_value
        out = {"glow": glow}
        for lamp in ("sun", "sky"):
            sun.hide_render = lamp == "sky"
            sky.default_value = full if lamp == "sky" else 0
            for target, start in ((sheet, 0), (ob, len(d["xyz"]))):
                phone.only(target)
                bpy.ops.object.bake(type="COMBINED")
                value = read_values(target.data.color_attributes["Light"].data, "color", 4)
                out[lamp if target is ob else f"{lamp}-open"] = value[start:, :3]
            print(f"GAME {n} {lamp}, open ground {out[f'{lamp}-open'].mean(axis=0).round(3)}")
        phone.only(shade)
        bpy.ops.object.bake(type="COMBINED")
        value = read_values(under.color_attributes["Light"].data, "color", 4)[:, :3]
        out["under"] = (value / out["sky-open"].mean(axis=0)).mean(axis=1).reshape(CELLS, CELLS)
        print(f"GAME {n} keeps {1 - out['under'].min():.0%} of the sky off the ground")
        short = n.split(" | ")[1]
        np.savez(WORK / f"hazard-{short}.npz", looks=np.array(names), **d, **out)
        bpy.data.objects.remove(ob)


def beams(scene):
    """Each sheet of light with its tile, on a coarse grid of x, y, z and strength."""
    rows = {}
    for ob in bpy.data.collections[BEAMS].objects:
        xyz = read_values(ob.data.vertices, "co", 3)
        xyz = xyz @ np.array(ob.matrix_world)[:3, :3].T + np.array(ob.matrix_world)[:3, 3]
        fade = read_values(ob.data.color_attributes["Fade"].data, "color", 4)[:, 0]
        both = np.dstack((xyz.reshape(25, 49, 3), fade.reshape(25, 49)))[::3, ::4]
        # Kept with the tile where it touches the ground.
        s = -both[..., 1].min() if both[0, 0, 2] < 0 else -both[..., 1].mean()
        tile = next(k for k, v in SOURCE.items() if v <= np.clip(s, 0, 95) < v + STEP)
        both[..., 1] += SOURCE[tile]
        rows.setdefault(tile, []).append(np.round(both, 4).tolist())
    (WORK / "beams.json").write_text(phone.json.dumps(rows))
    print("GAME beams", {k: len(v) for k, v in rows.items()})


def far(scene):
    """What stands beyond the last tile, seen from the trail, as a picture of the horizon."""
    beams(scene)
    eye = bpy.data.objects.new("Horizon", bpy.data.cameras.new("Horizon"))
    scene.collection.objects.link(eye)
    eye.location, eye.rotation_euler = (0, -8, 2.89), (np.pi / 2, 0, np.pi)
    scene.camera = eye
    lens = eye.data
    lens.clip_start, lens.clip_end = 100, 2000
    for ob in scene.objects:
        if ob.name.startswith("Cloud"):
            # Push clouds out along the line of sight. They look the same size.
            reach = 1.6 * 130 / (ob.location - eye.location).length
            if reach > 1:
                ob.location = eye.location + (ob.location - eye.location) * reach
                ob.scale = ob.scale * reach
    for name in ("01 | Chase", HAZARDS):
        bpy.data.collections[name].hide_render = True
    # The film haze reads the depth of a flat lens. A round one has none, so measure
    # along the trail instead.
    air = bpy.data.node_groups[AIR]
    falloff = next(n for n in air.nodes if n.type == "MAP_RANGE" and n.name != "Sun glow")
    spot = air.nodes.new("ShaderNodeSeparateXYZ")
    air.links.new(air.nodes.new("ShaderNodeNewGeometry").outputs["Position"], spot.inputs[0])
    back = air.nodes.new("ShaderNodeMath")
    back.operation = "SUBTRACT"
    back.inputs[0].default_value = eye.location.y
    air.links.new(spot.outputs["Y"], back.inputs[1])
    air.links.new(back.outputs[0], falloff.inputs[0])
    lens.type = "PANO"
    lens.panorama_type = "EQUIRECTANGULAR"
    # The game draws the sky itself, so this picture keeps only what stands before it.
    scene.render.film_transparent = True
    scene.render.use_compositing = False
    phone.ROUGH = ROUGH
    phone.cycles(scene)
    scene.cycles.samples = 16 if ROUGH else 256
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "32"
    for name, half, low, high, wide in (("front", 32, -8, 40, 2048), ("wide", 90, -8, 40, 2048)):
        lens.longitude_min, lens.longitude_max = np.radians([-half, half])
        lens.latitude_min, lens.latitude_max = np.radians([low, high])
        scene.render.resolution_x = wide
        scene.render.resolution_y = round(wide * (high - low) / (2 * half) / 4) * 4
        scene.render.resolution_percentage = 100
        scene.render.filepath = str(WORK / f"far-{name}.exr")
        bpy.ops.render.render(write_still=True)
        print(f"GAME horizon {name}, {scene.render.resolution_x}x{scene.render.resolution_y}")


def main():
    global ONLY
    scene = bpy.context.scene
    if not (bpy.app.background and scene.name == SCENE):
        raise ValueError("Open the 2F grove in a fresh background session.")
    WORK.mkdir(parents=True, exist_ok=True)
    steps = {"meshes": meshes, "bake": bake, "hazards": hazards, "far": far}
    names = [n for n in sys.argv[sys.argv.index("--") + 1 :] if n != "rough"]
    if names[:1] == ["bake"] and len(names) > 1:
        ONLY = names.pop()
    if len(names) != 1:
        raise ValueError("Give one step. Each needs a fresh Blender.")
    steps[names[0]](scene)


if __name__ == "__main__":
    main()
