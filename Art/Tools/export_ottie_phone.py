"""Reduce the animated film Ottie to light skinned meshes for the iPhone test.

Blender --factory-startup -b Art/Characters/Ottie-Film-Animation.blend \
    --python-exit-code 1 -P Art/Tools/export_ottie_phone.py

Writes .work/phone/assets. The open file is never saved. Each vertex keeps the
average color, lift and direction of the hairs around it, so a phone shader can
regrow the coat from one mesh. Vertices and hairs also carry four bones and a
short list of facial shapes. `poses.bin` holds the baked skeleton per frame.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_ottie_film import BALL, IRIS, IRIS_R, RADII, UNIT
from build_ottie_tag import TAP
from build_ottie_tag import ground as braking
from ottie_film_rig import HEAD
from ottie_groom import SCATTER_TINT, array, normalize
from ottie_poses import test_pose
from ottie_rig import RIG

OUT = Path(__file__).resolve().parents[2] / ".work/phone/assets"
# Collapse ratios after one subdivision level. Sampled sculpts start far denser.
LEVELS = {"hero": 1.0, "game": 0.36}
SCULPTED = {"Nose": 0.05, "Film": 0.1, "Ball": 0.08, "Toe": 0.15, "Palm": 0.12}
SCULPTED |= {"Finger": 0.3, "Thumb": 0.3, "Cornea": 0.5, "Incisor": 0.5}
SHADE_FRAMES = (9, 21, 60, 337, 667, 967, 1060)
LAST = 1107
# Where the short paw fur gives way to the longer coat, in drawing units.
PAWS = {f"Film hand.{s}": (188, 214) for s in "LR"}
PAWS |= {f"Film foot.{s}": (30, 52) for s in "LR"}
MORPH = np.dtype(
    [("move", "<f4", 3), ("target", "<u4"), ("turn", "<f4", 3), ("pad", "<f4")]
)
# Groomed parts on the head that are not locks of hair.
PLAIN = ("Brow", "Upper lid", "Lower lid", "Ear", "Film", "Coat", "Bib")
SKIN = np.dtype([("bones", "u1", 4), ("weights", "<u2", 4), ("morphs", "<u4")])
CLIPS = {
    "Idle": (25, 288),
    "Ready": (289, 504),
    "Run": (1, 24),
    "Dodge": (506, 625),
    "Jump": (627, 732),
    "Slide": (734, 829),
    "Trip": (831, 926),
    "Tag": (928, 1107),
}


# Motion


def shape_value(rig, curve):
    """Evaluate one of the rig's simple shape drivers from its properties."""
    driver = curve.driver
    known = {v.name: rig.path_resolve(v.targets[0].data_path) for v in driver.variables}
    if driver.type == "AVERAGE":
        return sum(known.values()) / len(known)
    return eval(driver.expression, {"min": min, "max": max, "abs": abs}, known)


def travel(frame):
    """Ground covered since the start of the clip. He runs on the spot."""
    if 25 <= frame <= 504:
        return 0.0
    first = next(a for a, b in CLIPS.values() if a <= frame <= b or a == frame)
    if frame >= TAP:
        return (TAP - first) * 8 / 60 + braking(frame - TAP)[0]
    return (frame - first) * 8 / 60


def bake(rig, bones, targets, frames=None, way=travel):
    """Every frame of the reel: a rotation and offset per bone, shapes, travel.

    `frames` takes other ones, from an action that is not on the reel."""
    scene = bpy.context.scene
    # The skeleton alone evaluates quickly. The skins are not needed here.
    hidden = [o for o in bpy.data.collections["Ottie"].all_objects if o != rig]
    for obj in hidden:
        obj.hide_viewport = True
    rest = [rig.data.bones[b].matrix_local.inverted() for b in bones]
    drivers = {
        (obj, key): next(
            c
            for c in bpy.data.objects[obj].data.shape_keys.animation_data.drivers
            if f'"{key}"' in c.data_path
        )
        for obj, key in targets
    }
    covered = frames or [f for a, b in CLIPS.values() for f in range(a, b + 1)]
    size = max(covered) if frames else LAST
    rows = np.zeros((size, len(bones) * 8 + len(targets) + 1), np.float32)
    for frame in covered:
        scene.frame_set(frame)
        row = rows[frame - 1]
        for i, (bone, inverse) in enumerate(zip(bones, rest)):
            move = rig.pose.bones[bone].matrix @ inverse
            q = move.to_quaternion()
            row[i * 8 : i * 8 + 4] = (q.x, q.y, q.z, q.w)
            row[i * 8 + 4 : i * 8 + 7] = move.translation
        start = len(bones) * 8
        for i, curve in enumerate(drivers.values()):
            row[start + i] = np.clip(shape_value(rig, curve), 0, 1)
        row[-1] = way(frame)
    for obj in hidden:
        obj.hide_viewport = False
    return rows


class Carrier:
    """The full surface of one part, to look up bones and facial shapes."""

    def __init__(self, obj, bones, targets):
        self.obj, self.bones = obj, bones
        shown = [(m, m.show_viewport) for m in obj.modifiers]
        co, normal, mesh = self.surface()
        mesh.calc_loop_triangles()
        self.tris = array(mesh.loop_triangles, "vertices", 3, np.int32)
        self.co = co
        self.tree = BVHTree.FromPolygons(
            co.tolist(), self.tris.tolist(), all_triangles=True
        )
        self.weights = np.zeros((len(co), len(bones)))
        if obj.parent_type == "BONE":
            self.weights[:, bones.index(obj.parent_bone)] = 1
        else:
            names = [g.name for g in obj.vertex_groups]
            for v in mesh.vertices:
                for g in v.groups:
                    self.weights[v.index, bones.index(names[g.group])] = g.weight
        self.done()
        assert (self.weights.sum(axis=1) > 0.99).all(), f"{obj.name} has loose skin"
        self.shapes = []
        keys = obj.data.shape_keys
        if keys:
            keys.animation_data_clear()
            for block in keys.key_blocks:
                block.value = 0
            for block in keys.key_blocks[1:]:
                block.value = 1
                moved, turned, _ = self.surface()
                self.done()
                block.value = 0
                index = targets.index((obj.name, block.name))
                self.shapes.append((index, moved - co, turned - normal))
        for mod, state in shown:
            mod.show_viewport = state

    def surface(self):
        for mod in self.obj.modifiers:
            if mod.type == "ARMATURE":
                mod.show_viewport = False
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        self.eval = self.obj.evaluated_get(graph)
        mesh = self.eval.to_mesh(preserve_all_data_layers=True, depsgraph=graph)
        world = np.array(self.obj.matrix_world)
        co = array(mesh.vertices, "co", 3) @ world[:3, :3].T + world[:3, 3]
        normal = array(mesh.vertices, "normal", 3) @ np.linalg.inv(world[:3, :3])
        return co, normalize(normal), mesh

    def done(self):
        self.eval.to_mesh_clear()

    def look(self, points):
        """Triangles and weights of the nearest surface under each point."""
        index = np.array([self.tree.find_nearest(p)[2] for p in points.tolist()])
        corner = self.tris[index]
        a, b, c = self.co[corner].transpose(1, 0, 2)
        e, f, off = b - a, c - a, points - a
        face = np.cross(e, f)
        face /= np.maximum(np.sum(face**2, axis=1, keepdims=True), 1e-20)
        u = np.sum(np.cross(off, f) * face, axis=1).clip(0, 1)
        v = np.sum(np.cross(e, off) * face, axis=1).clip(0, 1)
        total = np.maximum(u + v, 1)
        u, v = u / total, v / total
        return corner, np.column_stack([1 - u - v, u, v])

    def carry(self, points):
        """Skin rows, and for each point its list of facial offsets."""
        corner, bary = self.look(points)
        weights = np.einsum("ij,ijk->ik", bary, self.weights[corner])
        best = np.argsort(-weights, axis=1)[:, :4]
        top = np.take_along_axis(weights, best, axis=1)
        top /= top.sum(axis=1, keepdims=True)
        whole = np.round(top * 65535).astype(int)
        whole[:, 0] += 65535 - whole.sum(axis=1)
        skin = np.zeros(len(points), SKIN)
        skin["bones"], skin["weights"] = best, whole
        lists = []
        for target, move, turn in self.shapes:
            shift = np.einsum("ij,ijk->ik", bary, move[corner])
            swing = np.einsum("ij,ijk->ik", bary, turn[corner])
            far = np.flatnonzero(np.linalg.norm(shift, axis=1) > 2e-5)
            lists.append((target, far, shift[far], swing[far]))
        return skin, lists


def gather(blocks):
    """Pack each vertex's facial offsets as a run in one shared list."""
    skins, rows, owner, base = [], [], [], 0
    for skin, lists in blocks:
        for target, index, move, turn in lists:
            row = np.zeros(len(index), MORPH)
            row["move"], row["target"], row["turn"] = move, target, turn
            rows.append(row)
            owner.append(index + base)
        skins.append(skin)
        base += len(skin)
    skins = np.concatenate(skins)
    if not rows:
        return skins, np.zeros(1, MORPH)
    rows, owner = np.concatenate(rows), np.concatenate(owner)
    order = np.argsort(owner, kind="stable")
    count = np.bincount(owner, minlength=len(skins))
    assert count.max() < 32
    first = np.concatenate([[0], np.cumsum(count)[:-1]])
    skins["morphs"] = np.where(count, first * 32 + count, 0)
    return skins, rows[order]


def strands(obj):
    """World roots, offsets to the tips and natural color for one hair object."""
    data = obj.data
    points = array(data.position_data, "vector", 3).reshape(-1, 4, 3)
    points = points + np.array(obj.matrix_world.translation)
    tint = array(data.attributes["Tint"].data, "color", 4)[:, :3]
    normal = array(data.attributes["Coat Normal"].data, "vector", 3)
    return points, normal, np.clip(tint / SCATTER_TINT, 0, 1)


def reduced(obj, level):
    """Evaluate one subdivision level and a collapse, in world space."""
    word = obj.name.split(".")[0].split(" ")[0]
    ratio = SCULPTED.get(word, 1.0) * (level if len(obj.data.polygons) > 60 else 1)
    for mod in obj.modifiers:
        if mod.type == "SUBSURF":
            mod.levels = mod.render_levels = 1
    thin = obj.modifiers.new("Phone", "DECIMATE") if ratio < 1 else None
    if thin:
        thin.ratio = ratio
    graph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    world = np.array(obj.matrix_world)
    co = array(mesh.vertices, "co", 3) @ world[:3, :3].T + world[:3, 3]
    normal = normalize(array(mesh.vertices, "normal", 3) @ np.linalg.inv(world[:3, :3]))
    tris = array(mesh.loop_triangles, "vertices", 3, np.int32)
    if np.linalg.det(world[:3, :3]) < 0:
        tris = tris[:, ::-1]
    shade = mesh.color_attributes.get("Shade")
    color = array(shade.data, "color", 4)[:, :3] if shade else None
    evaluated.to_mesh_clear()
    if thin:
        obj.modifiers.remove(thin)
    return co, normal, tris, color


def coat_values(co, normal, hairs):
    """Average the 14 nearest hairs around each vertex."""
    points, up, tint = (np.concatenate(x) for x in zip(*hairs))
    tree = KDTree(len(points))
    for i, p in enumerate(points[:, 0].tolist()):
        tree.insert(p, i)
    tree.balance()
    near = np.array([[h[1] for h in tree.find_n(p, 14)] for p in co.tolist()])
    offset = points[:, 3] - points[:, 0]
    lift = np.einsum("ij,ij->i", offset, up)
    along = offset[near].mean(axis=1)
    along -= np.einsum("ij,ij->i", along, normal)[:, None] * normal
    height = np.clip(np.quantile(lift[near], 0.7, axis=1), 0.0012, 0.022)
    return tint[near].mean(axis=1), height, along


def under_locks(co, height, color, raw, grooms):
    """Thin the scalp where a lock lies on it, and take on the lock's color."""
    names = [n for n in grooms if n != HEAD and not n.startswith(PLAIN)]
    names = [n for n in names if raw[n][0][:, 2].min() > 0.6]
    points = np.concatenate([raw[n][0] for n in names])
    colors = np.concatenate(
        [
            np.tile(
                np.concatenate([h[2] for h in grooms[n]]).mean(axis=0),
                (len(raw[n][0]), 1),
            )
            for n in names
        ]
    )
    tree = KDTree(len(points))
    for i, p in enumerate(points.tolist()):
        tree.insert(p, i)
    tree.balance()
    near = [tree.find(p) for p in co.tolist()]
    close = np.clip(1 - np.array([n[2] for n in near]) / 0.014, 0, 1)
    height = height * (1 - 0.8 * np.minimum(1, close * 1.6))
    lock = colors[[n[1] for n in near]]
    return height, color + (lock - color) * 0.6 * close[:, None]


def paw_color(name, co, fur, skin):
    """Dark skin shows through the short paw fur, up to the cuff."""
    low, high = PAWS[name]
    t = np.clip((co[:, 2] * UNIT - low) / (high - low), 0, 1)[:, None]
    return fur + (np.asarray(skin) - fur) * 0.55 * (1 - t * t * (3 - 2 * t))


def flat_material(obj):
    shader = obj.active_material.node_tree.nodes["Principled BSDF"]
    color = np.array(shader.inputs["Base Color"].default_value[:3])
    return color, 1 - shader.inputs["Roughness"].default_value


def multiply(a, b):
    """Quaternion product, xyzw."""
    v = a[:, 3:] * b[:, :3] + b[:, 3:] * a[:, :3] + np.cross(a[:, :3], b[:, :3])
    w = a[:, 3] * b[:, 3] - np.sum(a[:, :3] * b[:, :3], axis=1)
    return np.column_stack([v, w])


def deform(v, skin, morph, row, bones, normals=slice(4, 7)):
    """The phone shader's skinning. Returns positions and normals."""
    co = v[:, :3].astype(float).copy()
    shapes = row[bones * 8 : -1]
    first, count = (part.astype(int) for part in np.divmod(skin["morphs"], 32))
    owner = np.repeat(np.arange(len(v)), count)
    index = np.concatenate([np.arange(f, f + c) for f, c in zip(first, count)])
    if len(owner):
        used = morph[index.astype(int)]
        np.add.at(co, owner, used["move"] * shapes[used["target"]][:, None])
    pose = row[: bones * 8].reshape(-1, 8).astype(float)
    turn = pose[:, :4]
    shift = np.column_stack([pose[:, 4:7], np.zeros(bones)])
    dual = multiply(shift, turn) * 0.5
    weight = skin["weights"] / 65535
    pivot = turn[skin["bones"][:, 0]]
    real, imaginary = np.zeros((len(v), 4)), np.zeros((len(v), 4))
    for i in range(4):
        b = skin["bones"][:, i]
        sign = np.where(np.sum(turn[b] * pivot, axis=1) < 0, -1, 1) * weight[:, i]
        real += turn[b] * sign[:, None]
        imaginary += dual[b] * sign[:, None]
    size = np.linalg.norm(real, axis=1, keepdims=True)
    real, imaginary = real / size, imaginary / size
    q, w = real[:, :3], real[:, 3:]
    moved = co + 2 * np.cross(q, np.cross(q, co) + w * co)
    slide = w * imaginary[:, :3] - imaginary[:, 3:] * q
    n = v[:, normals].astype(float)
    n = n + 2 * np.cross(q, np.cross(q, n) + w * n)
    return moved + 2 * (slide + np.cross(q, imaginary[:, :3])), n


def occlusion(co, normal, tree, count, seed):
    """Share of the sky each vertex sees. Pale ground returns half its light."""
    rng = np.random.default_rng(seed)
    rays = normalize(rng.normal(size=(count, 3)))
    result = np.empty(len(co))
    for i, (p, n) in enumerate(zip(co, normal)):
        aim = normalize(rays + n * 1.02)
        origin = Vector(p + n * 0.004)
        hits = 0
        for d in aim.tolist():
            if tree.ray_cast(origin, d, 0.35)[0] is not None:
                hits += 1
            elif d[2] < 0 and -origin.z / d[2] < 0.35:
                hits += 0.5
        result[i] = 1 - hits / count
    return result


def ambient(sets, packed, fixed, lids, bones):
    """Measure soft shade over several poses, so none of it is stuck to one.

    Skin that is folded away in a pose is hidden there, so its open poses count
    most. The live shadow in the app supplies what the current pose adds.
    """
    poses = np.fromfile(OUT / "poses.bin", "<f4").reshape(LAST, -1)
    found = []
    for turn, frame in enumerate(SHADE_FRAMES):
        row = poses[frame - 1]
        points, tris, base, skins = [], [], 0, []
        for (v, t), (skin, morph) in list(zip(sets, packed))[:3]:
            co, normal = deform(v, skin, morph, row, bones)
            points.append(co)
            tris.append(t + base)
            base += len(co)
            skins.append((co, normal))
        points, tris = np.concatenate(points), np.concatenate(tris)
        tree = BVHTree.FromPolygons(points.tolist(), tris.tolist())
        v = sets[3][0].copy()
        # Light each hair at its middle. Many roots hide under a lock.
        v[:, :3] = (v[:, 4:7] + v[:, 8:11]) / 2
        skins.append(deform(v, *packed[3], row, bones, slice(12, 15)))
        found.append([occlusion(*skins[i], tree, 12, turn) for i in (0, 1, 3)])
    for slot, index in enumerate((0, 1, 3)):
        every = np.sort([f[slot] for f in found], axis=0)
        value = 0.5 * every[-3:].mean(axis=0) + 0.5 * every.mean(axis=0)
        v = sets[index][0]
        free = np.ones(len(v), bool) if index != 1 else ~fixed
        if index == 0:
            # The lids are a few long rows, too coarse to hold baked shade.
            v[lids, 7] = 0.8
            free = ~lids
        v[free, 7] = value[free]
    # A hair whose middle dips under the coat is still lit like its skin.
    skin = sets[0][0]
    tree = KDTree(len(skin))
    for i, p in enumerate(skin[:, :3].tolist()):
        tree.insert(p, i)
    tree.balance()
    hairs = sets[3][0]
    under = [tree.find(p)[1] for p in hairs[:, :3].tolist()]
    hairs[:, 7] = np.maximum(hairs[:, 7], 0.92 * skin[under, 7])
    if len(hairs) < 50000:
        # From the chase camera, single dark hairs read as wire.
        hairs[:, 16:19] += (skin[under, 8:11] - hairs[:, 16:19]) * 0.75


def pack(co, extra, normal, ao, color, gloss, comb, part):
    """Sixteen floats per vertex, in the order the shader reads them."""
    n = len(co)
    columns = [co, extra, normal, ao, color, gloss, comb, part]
    return np.hstack(
        [
            np.broadcast_to(np.asarray(c), (n,)).reshape(n, 1) if np.ndim(c) < 2 else c
            for c in columns
        ]
    ).astype(np.float32)


def join(parts):
    vertices, triangles, base = [], [], 0
    for v, t in parts:
        vertices.append(v)
        triangles.append(t + base)
        base += len(v)
    return np.concatenate(vertices), np.concatenate(triangles).astype(np.uint32)


def whiskers():
    data = bpy.data.objects["Whiskers"].data
    points = array(data.position_data, "vector", 3).reshape(-1, 11, 3)
    points = points + np.array(bpy.data.objects["Whiskers"].matrix_world.translation)
    parts = []
    for line in points:
        along = normalize(np.gradient(line, axis=0))
        side = normalize(np.cross(along, [0.03, 0.05, 1.0]))
        up = np.cross(side, along)
        ring = np.arange(4) * np.pi / 2
        spokes = np.cos(ring)[None, :, None] * side[:, None]
        spokes = spokes + np.sin(ring)[None, :, None] * up[:, None]
        width = np.linspace(0.0009, 0.0002, 11)[:, None, None]
        co = (line[:, None] + spokes * width).reshape(-1, 3)
        tris = []
        for i in range(10):
            for k in range(4):
                a, b = i * 4 + k, i * 4 + (k + 1) % 4
                tris += [(b, a, a + 4), (b, a + 4, b + 4)]
        color = np.array([0.82, 0.70, 0.52])
        v = pack(
            co,
            0,
            spokes.reshape(-1, 3),
            1,
            np.tile(color, (44, 1)),
            0.5,
            np.zeros((44, 3)),
            0,
        )
        parts.append((v, np.array(tris)))
    return parts


def combed(hairs, count, spread, rng):
    """Full length film hairs, thinned out and widened to cover the same coat.

    Also returns which source hairs were kept, to find the skin under them.
    """
    points, up, tint = (np.concatenate(x) for x in zip(*hairs))
    length = np.linalg.norm(points[:, 3] - points[:, 0], axis=1)
    # Random order lets the app draw any share of them.
    # The short face fur gets more than its share, since close views settle there.
    share = np.sqrt(length) * np.where(points[:, 0, 2] > 0.62, 1.6, 1.0)
    share *= np.where(points[:, 0, 1] < -0.10, 1.5, 1.0)
    keep = rng.choice(len(points), count, replace=False, p=share / share.sum())
    line = points[keep][:, [0, 2, 3]]
    # Float the tips just clear of the shells.
    line += up[keep][:, None] * np.array([0.0, 0.0006, 0.0009])[None, :, None]
    ao = np.ones(count)
    width = spread * np.clip(length[keep] / 0.027, 0.6, 1.1)
    tone = rng.uniform(0.86, 1.14, count)
    blank = np.zeros(count)
    # Five rows of four floats, matching Hair in the shader.
    columns = [line[:, 0], width, line[:, 1], ao, line[:, 2], tone]
    columns += [up[keep], blank, tint[keep], blank]
    v = np.hstack([c.reshape(count, -1) for c in columns]).astype(np.float32)
    tris = np.array([(0, 1, 3), (0, 3, 2), (2, 3, 4)])
    tris = tris[None] + np.arange(count)[:, None, None] * 5
    return v, tris.reshape(-1, 3).astype(np.uint32), keep, points[keep][:, 0]


def film_colors():
    """Save the film scene's color transform as a 33 step cube."""
    n = 33
    step = 2.0 ** (np.arange(n) / (n - 1) * 14 - 10)
    b, g, r = np.meshgrid(step, step, step, indexing="ij")
    pixels = np.stack([r, g, b, np.ones_like(r)], axis=-1).astype(np.float32)
    image = bpy.data.images.new("Cube", n * n, n, float_buffer=True)
    image.colorspace_settings.name = "Linear Rec.709"
    image.pixels.foreach_set(pixels.transpose(1, 0, 2, 3).ravel())
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    path = OUT / "cube.png"
    image.save_render(str(path), scene=scene)
    saved = bpy.data.images.load(str(path))
    saved.colorspace_settings.name = "Non-Color"
    flat = np.empty(n**3 * 4, np.float32)
    saved.pixels.foreach_get(flat)
    cube = flat.reshape(n, n, n, 4).transpose(1, 0, 2, 3)
    (np.clip(cube, 0, 1) * 255 + 0.5).astype(np.uint8).tofile(OUT / "cube.bin")
    path.unlink()
    print("PHONE cube, middle gray becomes", cube[18, 18, 18, :3].round(3))


def export(level, carriers):
    actor = bpy.data.collections["Ottie"]
    grooms = {}
    for obj in bpy.data.collections["Groom"].all_objects:
        if obj.name != "Whiskers" and obj.data.materials[0].name != "Guard hair":
            grooms.setdefault(obj.parent.name, []).append(strands(obj))
    raw, fixed, lids, paws = {}, [], [], {}
    for obj in actor.all_objects:
        if obj.type != "MESH" or obj.name.startswith(("Iris", "Sclera", "Catchlight")):
            continue
        raw[obj.name] = reduced(obj, LEVELS[level])
    fur, bare, eyes = [], [], []
    skins = {"fur": [], "bare": [], "eyes": [], "hairs": []}
    for name, (co, normal, tris, shade) in raw.items():
        obj = bpy.data.objects[name]
        zero = np.zeros((len(co), 3))
        if name.startswith("Cornea"):
            # The back of each ball is never seen.
            tris = tris[co[tris].mean(axis=1)[:, 1] < (BALL[1] + 6) / UNIT]
            used, tris = np.unique(tris, return_inverse=True)
            tris = tris.reshape(-1, 3)
            co, normal, zero = co[used], normal[used], zero[used]
            v = pack(co, 0, normal, 1, zero + 0.9, 1, zero, 0)
            eyes.append((v, tris))
            skins["eyes"].append(carriers[name].carry(co))
            continue
        ao = 1
        if name in grooms:
            color, height, along = coat_values(co, normal, grooms[name])
            if name in PAWS:
                skin = shade if shade is not None else flat_material(obj)[0]
                color = paw_color(name, co, color, skin)
                paws[name] = np.mean(np.atleast_2d(skin), axis=0)
            if name == HEAD:
                height, color = under_locks(co, height, color, raw, grooms)
            lids.append(np.full(len(co), "lid" in name))
            fur.append((pack(co, height, normal, ao, color, 0.2, along, 0), tris))
            skins["fur"].append(carriers[name].carry(co))
        else:
            color, gloss = flat_material(obj)
            color = shade if shade is not None else np.tile(color, (len(co), 1))
            if name in ("Inside smile", "Tongue"):
                # Both are folded away at rest, so measured light would be black.
                ao = np.full(len(co), 0.55 if name == "Tongue" else 0.3)
            fixed.append(np.full(len(co), name in ("Inside smile", "Tongue")))
            bare.append((pack(co, 0, normal, ao, color, gloss, zero, 0), tris))
            skins["bare"].append(carriers[name].carry(co))
    for part in whiskers():
        bare.append(part)
        fixed.append(np.ones(len(part[0]), bool))
        skins["bare"].append(carriers["Nose"].carry(part[0][:, :3].astype(float)))

    rng = np.random.default_rng(41)
    every = [h for group in grooms.values() for h in group]
    hosts = [name for name, group in grooms.items() for h in group for _ in h[0]]
    hosts = np.array(hosts)
    # Distant hairs are fewer and wider, about one pixel across in the chase view.
    count, spread = (160000, 0.00072) if level == "hero" else (24000, 0.0023)
    v, t, keep, root = combed(every, count, spread, rng)
    order = np.empty(count, int)
    done = 0
    for name in grooms:
        mine = np.flatnonzero(hosts[keep] == name)
        if len(mine):
            skins["hairs"].append(carriers[name].carry(root[mine]))
            if name in PAWS:
                v[mine, 16:19] = paw_color(name, root[mine], v[mine, 16:19], paws[name])
            order[done : done + len(mine)] = mine
            done += len(mine)
    sets = [join(fur), join(bare), join(eyes), (v, t)]
    with open(OUT / f"{level}.bin", "wb") as f:
        packed = [gather(skins[k]) for k in ("fur", "bare", "eyes", "hairs")]
        back = np.empty(count, int)
        back[order] = np.arange(count)
        packed[3] = (packed[3][0][back], packed[3][1])
        ambient(
            sets,
            packed,
            np.concatenate(fixed),
            np.concatenate(lids),
            carriers["Nose"].weights.shape[1],
        )
        head = [n for v, t in sets for n in (len(v), t.size)]
        head += [len(m) for _, m in packed]
        np.array(head, np.uint32).tofile(f)
        for (v, t), (skin, morphs) in zip(sets, packed):
            assert len(skin) == len(v)
            v.tofile(f)
            t.astype(np.uint32).tofile(f)
            skin.tofile(f)
            morphs.tofile(f)
    for label, (v, t) in zip(("fur", "bare", "eyes", "hairs"), sets):
        corners = len(v) * (5 if label == "hairs" else 1)
        assert np.isfinite(v).all() and t.max() < corners, label
        print(f"PHONE {level} {label}: {len(v):,} rows, {len(t):,} triangles")


def main():
    assert bpy.app.background, "Export from a separate background session."
    OUT.mkdir(parents=True, exist_ok=True)
    levels = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [*LEVELS]
    rig = bpy.data.objects[RIG]
    skins = [
        o
        for o in bpy.data.collections["Ottie"].all_objects
        if o.type == "MESH" and not o.name.startswith(("Iris", "Sclera", "Catchlight"))
    ]
    bones = [b.name for b in rig.data.bones if b.name.startswith("DEF-")]
    targets = [
        (o.name, k.name)
        for o in skins
        if o.data.shape_keys
        for k in o.data.shape_keys.key_blocks[1:]
    ]
    assert len(bones) < 64 and len(targets) < 256, (len(bones), len(targets))
    if "hero" in levels:
        poses = bake(rig, bones, targets)
        poses.tofile(OUT / "poses.bin")
        film_colors()
        image = bpy.data.images["Film iris"]
        (OUT / "iris.png").write_bytes(image.packed_file.data)
        iris = bpy.data.objects["Iris.L"]
        y = array(iris.data.vertices, "co", 3)[:, 1]
        looks = ("Right", "Left", "Down", "Up")
        meta = {
            "ball": (BALL / UNIT).tolist(),
            "radii": (RADII / UNIT).tolist(),
            "iris": (IRIS / UNIT).tolist(),
            "irisRadius": IRIS_R / UNIT,
            "irisDepth": float(y.min()) + 4.0 / UNIT,
            "bones": len(bones),
            "targets": len(targets),
            "frames": LAST,
            "head": bones.index("DEF-Head"),
            "feet": [bones.index("DEF-Toes.L"), bones.index("DEF-Toes.R")],
            "feetAt": [list(rig.data.bones["DEF-Toes." + s].head_local) for s in "LR"],
            "hips": bones.index("DEF-Hips"),
            "hipsAt": list(rig.data.bones["DEF-Hips"].head_local),
            "gaze": [targets.index(("Cornea.L", k)) for k in looks],
            "blink": [
                [targets.index((f"Upper lid.{s}", f"Close {k}")) for k in range(1, 7)]
                for s in "LR"
            ],
            "clips": [
                {"name": k, "first": a, "last": b} for k, (a, b) in CLIPS.items()
            ],
        }
        (OUT / "ottie.json").write_text(json.dumps(meta, indent=1))
        print("PHONE", len(bones), "bones", len(targets), "shapes", LAST, "frames")
    rig.animation_data.use_nla = False
    bpy.context.scene.frame_set(1)
    test_pose(rig, "Rest")
    # Match the single subdivision that the reduced meshes start from.
    for obj in skins:
        for mod in obj.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = 1
    carriers = {o.name: Carrier(o, bones, targets) for o in skins}
    for level in levels:
        export(level, carriers)


if __name__ == "__main__":
    main()
