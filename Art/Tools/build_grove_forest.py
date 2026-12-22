"""Swap the blockout scenery for a library of linked plants in a draft grove."""

import sys
from math import pi, radians, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import read_values
from forest_assets import build_all
from grove import GROVE, OTTIE
from grove_forest import (
    ASSETS,
    BARK,
    BEYOND,
    CHART,
    DRAFT,
    EDGE,
    ENTRY,
    EXIT,
    FAMILIES,
    FELT,
    GLADE,
    GRAIN,
    HALL,
    HEADROOM,
    LIBRARY,
    NAP,
    SCENE,
    WASH,
    WORK,
)
from grove_ground import PILE, TRAIL
from grove_paint import Shader, swatch
from ottie_coat import packed_image


class Plant(Shader):
    chart, tint = CHART, WASH

    def cover(self):
        """Moss cover travels in the alpha of the painted wash."""
        return next(n for n in self.tree.nodes if n.type == "VERTEX_COLOR").outputs[
            "Alpha"
        ]


def materials():
    bark = packed_image(BARK, swatch("Bark.png", 0.16, 0.8), data=True)
    felt = packed_image(FELT, swatch("Felt.png", 0.09, 1.1), data=True)
    pile = bpy.data.images[PILE]

    wood = Plant("Forest | Bark", "7d5f49")
    dye = wood.dye()
    grain = wood.picture(bark, (1, 1, 0))
    moss = wood.picture(pile, (GRAIN / NAP, GRAIN / NAP, 0))
    mixed = wood.blend("Moss over bark", "MIX", wood.cover(), grain, moss)
    height = wood.math("Grain height", "MULTIPLY", mixed, 0.05)
    wood.finish(
        wood.detail("Grain", dye, mixed),
        height,
        glow=0.09,
        roughness=0.86,
        specular=0.16,
    )

    cap = Plant("Forest | Cap", "d8302c")
    nap = cap.picture(felt, (1, 1, 0))
    cap.finish(
        cap.detail("Felt", cap.dye(), nap),
        cap.math("Nap height", "MULTIPLY", nap, 0.012),
        glow=0.12,
        roughness=0.92,
        specular=0.08,
        sheen=0.35,
    )
    cap.surface.inputs["Sheen Tint"].default_value = (1, 0.42, 0.30, 1)

    for name, view, glow, rough, specular in [
        ("Leaves", "8cc63a", 0.17, 0.55, 0.24),
        ("Moss pile", "8fbe3c", 0.10, 0.85, 0.10),
        ("Flesh", "f6ebc6", 0.12, 0.70, 0.18),
        ("Stem", "9ccf52", 0.10, 0.60, 0.22),
        ("Petal", "8f90f6", 0.16, 0.60, 0.20),
        ("Lining", "ffe39a", 0.55, 0.70, 0.12),
    ]:
        flat = Plant(f"Forest | {name}", view)
        thin = name in {"Leaves", "Moss pile", "Petal"}
        flat.finish(
            flat.dye(),
            None if thin else flat.math("Smooth", "MULTIPLY", 0.0, 0.0),
            glow=glow,
            roughness=rough,
            specular=specular,
        )


def triangles(mesh):
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def library():
    """One source per asset in its own scene. Every copy in the grove shares its mesh."""
    scene = bpy.data.scenes.new(LIBRARY)
    scene.unit_settings.system = "METRIC"
    scene["Use"] = "Edit a source mesh here and every linked copy in the grove follows."
    make = build_all()
    y = 0
    for family in FAMILIES:
        group = bpy.data.collections.new(f"Source | {family}")
        scene.collection.children.link(group)
        row = [make(name) for name in ASSETS if name.split(" | ")[0] == family]
        x, depth = 0, 0
        for ob in row:
            group.objects.link(ob)
            xyz = read_values(ob.data.vertices, "co", 3)
            low, high = xyz.min(axis=0), xyz.max(axis=0)
            x -= low[0]
            ob.location = (x, y, 0)
            x += high[0] + 1.5
            depth = max(depth, high[1] - low[1])
            ob["Above ground (m)"] = [
                round(float(v), 2) for v in (*(high - low)[:2], high[2])
            ]
            ob["Origin"] = "Ground contact. A half turn faces the other bank."
            ob["Triangles"] = triangles(ob.data)
            ob.asset_mark()
            ob.asset_data.description = f"{family} for the grove. Origin at the ground."
            print(f"{ob.name:24} {ob['Triangles']:>8,}  {ob['Above ground (m)'][:]}")
        y -= depth + 3
    return {ob.name: ob for ob in scene.objects}


class Bed:
    """Place linked copies on the real ground, clear of the trail and one another."""

    def __init__(self, sources):
        self.sources = sources
        self.rng = np.random.default_rng(2103)
        points, faces = [], []
        for ob in bpy.data.collections[TRAIL].objects:
            mat = np.array(ob.matrix_world)
            xyz = read_values(ob.data.vertices, "co", 3) @ mat[:3, :3].T + mat[:3, 3]
            start = sum(map(len, points))
            points.append(xyz)
            faces.append(
                read_values(ob.data.loop_triangles, "vertices", 3, np.int32) + start
            )
        self.ground = BVHTree.FromPolygons(
            np.concatenate(points).tolist(), np.concatenate(faces).tolist()
        )
        self.arches, self.stood = [], []
        self.taken = []
        self.shape, self.feet = {}, {}
        for name, ob in sources.items():
            xyz = read_values(ob.data.vertices, "co", 3)
            self.shape[name] = xyz
            self.feet[name] = np.array([len(v.groups) > 0 for v in ob.data.vertices])

    def height(self, x, y, tree=None, top=40):
        hit, *_ = (tree or self.ground).ray_cast(
            Vector((x, y, top)), Vector((0, 0, -1))
        )
        return hit.z if hit else None

    def put(self, group, asset, x, s, *, yaw=0.0, scale=1.0, name=None, on=None):
        source, y = self.sources[asset], -s
        turn = np.array(
            [[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]]
        )
        shape = self.shape[asset] @ turn.T * scale
        root = shape[self.feet[asset]]
        z = 0
        for _ in range(4):
            z = self.height(x, y, on)
            if z is None:
                return None
            if on is None:
                # Sink until every root vertex is under the bank.
                for p in root:
                    level = self.height(x + p[0], y + p[1])
                    if level is not None:
                        z = min(z, level - p[2] - 0.02)
            low = shape[shape[:, 2] + z < HEADROOM + 0.05]
            near = (low[:, 0] * np.sign(x)).min() + abs(x) if len(low) else EDGE
            if near >= EDGE or on:
                break
            x += np.sign(x) * (EDGE - near + 0.01)
        ob = source.copy()
        ob.asset_clear()
        for key in list(ob.keys()):
            del ob[key]
        ob.name = name or f"{asset} | {s:05.1f} m"
        ob.location = (x, y, z)
        ob.rotation_euler = (0, 0, yaw)
        ob.scale = (scale,) * 3
        group.objects.link(ob)
        if asset.startswith("Root arch"):
            tris = read_values(ob.data.loop_triangles, "vertices", 3, np.int32)
            self.arches.append(
                BVHTree.FromPolygons((shape + [x, y, z]).tolist(), tris.tolist())
            )
        return ob

    def settle(self, group, asset, x, s, *, name, **pose):
        """Stand a landmark as near as possible to its 2A spot, clear of the rest."""
        tries = sorted(
            (
                (ds, dx)
                for ds in np.arange(-3, 3.01, 0.2)
                for dx in np.arange(-0.6, 0.91, 0.15)
            ),
            key=lambda d: np.hypot(d[0], 1.5 * d[1]),
        )
        tris = read_values(
            self.sources[asset].data.loop_triangles, "vertices", 3, np.int32
        ).tolist()
        for ds, dx in tries:
            ob = self.put(group, asset, x + np.sign(x) * dx, s + ds, name=name, **pose)
            turn = np.array(ob.rotation_euler.to_matrix())
            shape = self.shape[asset] @ turn.T * ob.scale.x + np.array(ob.location)
            tree = BVHTree.FromPolygons(shape.tolist(), tris)
            if not any(tree.overlap(other) for other in self.arches + self.stood):
                self.stood.append(tree)
                print(f"{name}: {ds:+.1f} m along, {dx:+.2f} m across")
                return ob
            bpy.data.objects.remove(ob)
        raise ValueError(f"No clear spot for {name}")

    def claim(self, x, s, r):
        self.taken.append((x, s, r))

    def free(self, x, s, r):
        if any(
            (x - a) ** 2 + (s - b) ** 2 < (0.8 * (r + c)) ** 2 for a, b, c in self.taken
        ):
            return False
        ground = self.height(x, -s)
        for tree in self.arches:
            for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
                hit = self.height(x + dx, -s + dy, tree, ground + 3)
                if hit is not None and hit > ground:
                    return False
        return True

    def scatter(self, group, start, stop, near, far, choices, tries, scales=(0.8, 1.2)):
        """Fill one strip on both sides. Larger plants claim their space first."""
        names, weights, sizes = zip(*choices)
        weights = np.array(weights) / sum(weights)
        for side in (1, -1):
            for _ in range(int(tries * (stop - start))):
                i = self.rng.choice(len(names), p=weights)
                s, r = self.rng.uniform(start, stop), self.rng.uniform(near, far)
                scale = self.rng.uniform(*scales)
                if not self.free(side * r, s, sizes[i] * scale):
                    continue
                # Flowers and clover turn their faces to the camera and the trail.
                turn = self.rng.uniform(-0.4, 0.4) - radians(60) * (side < 0)
                if names[i].split(" | ")[0] in {"Fern", "Bush", "Moss", "Canopy"}:
                    turn = self.rng.uniform(0, tau)
                if "Curl" in names[i] or "Runner" in names[i]:
                    turn = pi * (side < 0) + self.rng.uniform(-0.25, 0.25)
                ob = self.put(group, names[i], side * r, s, yaw=turn, scale=scale)
                if ob:
                    self.claim(ob.location.x, s, sizes[i] * scale)


def landmarks(bed, groups):
    """Keep every 2A landmark beside its approved spot along the trail."""
    glade, entry, hall, exit_, _beyond = groups
    for s, asset, turn, scale, name in [
        (32.7, "Entrance", 0, 1.0, "Entrance"),
        (38.53, "Bow", pi, 1.02, "West root"),
        (45.0, "Crossing", 0, 1.0, "Crossing"),
        (51.1, "Crossing", pi, 0.98, "East root"),
        (56.9, "Bow", 0, 0.97, "Last bend"),
        (62.57, "Bow", pi, 0.95, "Final arch"),
    ]:
        bed.put(hall, f"Root arch | {asset}", 0, s, yaw=turn, scale=scale, name=name)
    for group, name, kind, x, s, scale, turn in [
        (glade, "Glade | Parasol", "Parasol", 4.35, 10.15, 1.02, 0),
        (glade, "Glade | Companion", "Dome", -5.26, 14.03, 1.12, 0),
        (glade, "Glade | Little one", "Button", -4.35, 15.9, 0.95, 0.4),
        (entry, "Last red | Parasol", "Dome", -4.72, 30.38, 1.15, 0.25),
        (entry, "Last red | Button", "Button", -3.97, 32.81, 1.0, 0),
        (exit_, "Daylight | Parasol", "Parasol", 4.35, 73.63, 0.80, 0.1),
        (exit_, "Daylight | Twins", "Dome", -4.96, 77.25, 0.97, 0.2),
        (exit_, "Daylight | Little twin", "Button", -4.05, 82.4, 0.98, 0),
    ]:
        ob = bed.settle(
            group, f"Red cap | {kind}", x, s, yaw=turn, scale=scale, name=name
        )
        x, s = ob.location.x, -ob.location.y
        bed.claim(x, s, {"Parasol": 1.3, "Dome": 0.9, "Button": 0.5}[kind])
    for group, side, s, scale, fern in [
        (entry, 1, 34.17, 1.08, 34.75),
        (hall, -1, 41.1, 0.95, 42.02),
        (hall, 1, 47.0, 1.02, 47.89),
        (hall, -1, 52.5, 1.06, 53.38),
        (hall, 1, 58.1, 0.85, 59.85),
        (exit_, -1, 64.97, 1.08, 65.17),
    ]:
        turn = 0 if side > 0 else pi
        label = {34.17: "First bells", 64.97: "Last bells"}.get(s, f"Bells | {s:g} m")
        ob = bed.settle(
            group,
            "Blue bells | Trio",
            side * 4.65,
            s,
            yaw=turn,
            scale=scale,
            name=label,
        )
        bed.claim(ob.location.x, -ob.location.y, 0.6)
        label = {34.17: "First curl", 64.97: "Last curl"}.get(s, f"Curl | {fern:g} m")
        kind = "Curl pair" if s in {34.17, 52.5} else "Curl"
        ob = bed.settle(group, f"Fern | {kind}", side * 4.1, fern, yaw=turn, name=label)
        bed.claim(ob.location.x, -ob.location.y, 0.5)
        if group is hall:
            bed.put(
                group, "Blue bells | Pair", side * 5.2, s - 1.7, yaw=turn, scale=1.1
            )
            bed.claim(side * 5.2, s - 1.7, 0.5)
    # Exposed roots need more room than the scatter leaves, so they go in first.
    for side, s in ((1, 42.4), (-1, 48.6), (1, 53.4), (-1, 56.2)):
        turn = 0 if side > 0 else pi
        bed.put(hall, "Root | Runner", side * 4.5, s, yaw=turn, scale=1.1)
        bed.claim(side * 4.5, s, 0.8)


def trees(bed, groups):
    glade, entry, hall, exit_, beyond = groups
    rng = bed.rng
    for x, s, kind, scale, turn in [
        (7.9, 12.9, "Broad", 1.12, 0.3),
        (-7.0, 8.6, "Leaning", 0.92, pi),
        (-7.6, 27.8, "Broad", 1.02, 2.2),
        (8.3, 30.4, "Leaning", 1.08, 0.2),
        (9.6, 18.0, "Tall", 1.0, 1.0),
        (-9.0, 15.2, "Tall", 1.02, 2.0),
        (9.4, 22.6, "Broad", 0.98, 2.6),
        (-9.0, 21.6, "Leaning", 1.1, pi + 0.4),
        (10.6, 27.2, "Tall", 1.1, 0.2),
        (-11.4, 26.0, "Tall", 1.15, 1.2),
        (10.75, 69.4, "Broad", 1.12, 1.0),
        (-7.9, 71.4, "Leaning", 0.98, pi),
        (-9.4, 75.6, "Broad", 1.05, 0.4),
        (8.6, 79.8, "Leaning", 1.0, 0),
        (9.4, 84.8, "Broad", 0.95, 2.1),
        (-9.9, 83.6, "Tall", 1.0, 0.8),
    ]:
        group = glade if s < 30 else entry if s < 35 else exit_
        ob = bed.put(group, f"Broadleaf | {kind}", x, s, yaw=turn, scale=scale)
        bed.claim(ob.location.x, s, 1.4)
    for side in (1, -1):
        for i, s in enumerate((37.2, 41.6, 46.4, 50.8, 55.4, 60.2)):
            kind = "Twist" if (i + (side > 0)) % 2 else "Buttress"
            x = side * rng.uniform(8.3, 9.3)
            turn = (0 if side > 0 else pi) + rng.uniform(-0.5, 0.5)
            scale = rng.uniform(0.92, 1.08)
            ob = bed.put(hall, f"Shade tree | {kind}", x, s, yaw=turn, scale=scale)
            bed.claim(ob.location.x, s, 1.7)
        # The far rows only have to close the horizon.
        for low, high, start, stop, step, sizes in [
            (12.5, 15.5, 4, 128, 7.5, (1.0, 1.45)),
            (18, 25, 0, 176, 9, (1.3, 1.9)),
            (6.8, 10.5, 90, 176, 6.5, (0.75, 1.15)),
        ]:
            for s in np.arange(start, stop, step):
                kind = rng.choice(["Rounded", "Layered"])
                x = side * rng.uniform(low, high)
                bed.put(
                    beyond,
                    f"Canopy | {kind}",
                    x,
                    s + rng.uniform(-2, 2),
                    yaw=rng.uniform(0, tau),
                    scale=rng.uniform(*sizes),
                )
        for s in np.arange(86, 184, 4.2):
            bed.put(
                beyond,
                "Canopy | Thicket",
                side * rng.uniform(5.8, 7.4),
                s,
                yaw=rng.uniform(-0.6, 0.6),
                scale=rng.uniform(0.5, 0.85),
            )


SUN_EDGE = [
    ("Clover | Tall", 0.24, 0.42),
    ("Clover | Patch", 0.20, 0.42),
    ("Daisy | Trio", 0.18, 0.34),
    ("Daisy | Pair", 0.08, 0.28),
    ("Moss | Cushion", 0.12, 0.55),
    ("Moss | Jade cushion", 0.13, 0.55),
    ("Fern | Low", 0.05, 0.5),
]
SUN_MID = [
    ("Bush | Sun", 0.32, 0.8),
    ("Clover | Tall", 0.26, 0.42),
    ("Fern | Low", 0.14, 0.5),
    ("Moss | Cushion", 0.12, 0.6),
    ("Moss | Jade cushion", 0.10, 0.6),
    ("Daisy | Trio", 0.06, 0.34),
]
SHADE_EDGE = [
    ("Fern | Crown", 0.30, 0.62),
    ("Fern | Low", 0.18, 0.45),
    ("Moss | Jade cushion", 0.17, 0.55),
    ("Moss | Knoll", 0.13, 0.8),
    ("Clover | Tall", 0.10, 0.42),
    ("Clover | Patch", 0.12, 0.42),
]
SHADE_MID = [
    ("Fern | Crown", 0.36, 0.7),
    ("Bush | Shade", 0.20, 0.8),
    ("Moss | Knoll", 0.16, 0.9),
    ("Root | Runner", 0.14, 1.0),
    ("Fern | Curl", 0.06, 0.6),
    ("Moss | Jade cushion", 0.08, 0.6),
]


def understory(bed, groups):
    glade, entry, hall, exit_, _beyond = groups
    # The two dressed samples run from 6 m behind the start to the last bells.
    for group, start, stop, edge, mid, bush, density in [
        (glade, -6, 28.5, SUN_EDGE, SUN_MID, "Bush | Sun", 1.0),
        (entry, 28.5, 35.5, SUN_EDGE[:2] + SHADE_EDGE, SHADE_MID, "Bush | Shade", 1.0),
        (hall, 35.5, 64, SHADE_EDGE, SHADE_MID, "Bush | Shade", 1.0),
        # Later stretches carry a light cover until they are dressed in 2F.
        (exit_, 64, 86, SUN_EDGE, SUN_MID, "Bush | Sun", 0.45),
    ]:
        bed.scatter(group, start, stop, 4.3, 6.4, mid, 7 * density, (0.85, 1.35))
        bed.scatter(group, start, stop, 3.45, 4.35, edge, 14 * density, (0.75, 1.15))
        bed.scatter(
            group, start, stop, 6.4, 10, [(bush, 1, 0.9)], 3 * density, (1.1, 1.8)
        )
    # A few clovers have taken root on the first arch.
    for x, s, scale in ((2.2, 32.6, 1.5), (0.9, 32.4, 1.1), (-2.2, 32.8, 1.6)):
        bed.put(
            entry,
            "Clover | Tall",
            x,
            s,
            yaw=-0.5,
            scale=scale,
            on=bed.arches[0],
            name=f"Clover on the arch | {x:g}",
        )


def build():
    scene = bpy.context.scene
    if (
        not bpy.app.background
        or not bpy.data.filepath
        or scene.name != "Grove | Phase 2B"
    ):
        raise ValueError("Open the approved 2B grove in a fresh background session.")
    (lib,) = bpy.data.libraries
    if lib.is_missing or Path(bpy.path.abspath(lib.filepath)).resolve() != OTTIE:
        raise ValueError("Expected the neutral Ottie collection from Art/Characters.")
    lib.filepath = bpy.path.relpath(str(OTTIE))
    WORK.mkdir(parents=True, exist_ok=True)
    groups = [bpy.data.collections[n] for n in (GLADE, ENTRY, HALL, EXIT, BEYOND)]
    for group in groups:
        for ob in list(group.objects):
            if ob.name.startswith("Cloud"):
                continue
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if not data.users:
                bpy.data.meshes.remove(data)
    for mat in list(bpy.data.materials):
        if not mat.users and not mat.library:
            bpy.data.materials.remove(mat)
    materials()
    sources = library()
    bed = Bed(sources)
    landmarks(bed, groups)
    trees(bed, groups)
    understory(bed, groups)
    for image in bpy.data.images:
        if not image.library and image.packed_file:
            target = GROVE.parent / "Paint" / Path(image.filepath).name
            image.filepath_raw = bpy.path.relpath(str(target))
            image.packed_files[0].filepath = "//Paint/" + target.name
    scene.name = SCENE
    scene["Forest"] = (
        f"Plants are linked copies of the sources in the {LIBRARY} scene. Alt+D adds one."
    )
    bpy.context.window.scene = scene
    copies = sum(len(g.objects) for g in groups)
    print(f"{copies} objects, {len(sources)} sources")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DRAFT), compress=True, relative_remap=True)


if __name__ == "__main__":
    build()
