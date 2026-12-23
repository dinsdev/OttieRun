"""Luna's coat: velvet fur, skin, ear, eye, nose and paw materials.

`dress` grows the whole coat on a sculpt or on a rigged file. It reads the
skin's own attributes (Region, Field normal, Comb, Shade), so a new sculpt with
other shapes or another vertex order only needs a rebuild. Lengths, colors and
flow are first set on the vertices, eased between regions, and then read at
each root. That is why no zone border shows in the fur.

Every root stores its skin triangle. `ottie_fur_binding.nodes` moves each hair
with that triangle, as on Ottie's film rig, so the coat follows any armature,
lattice or shape key that keeps the vertex count. Distances are drawing units,
500 per meter.
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna_body
import luna_head
from build_ottie_film import linear
from luna import ACTOR, UNIT, WORK
from ottie_coat import mix, packed_image, rgb, soft
from ottie_fur_binding import nodes
from ottie_groom import array, normalize

SKIN = "Luna | continuous coat"
SIDES = ((-1, "R"), (1, "L"))
SEED = 20261223
SOFTEN = 30  # Passes over the surface that steers the hair in motion.

# Hairs per square unit for underfur, main coat and guard hairs.
UNDER, MAIN, GUARD = 0.23, 0.38, 0.025

# Strands of the main coat: hairs in each, length against width, and how many
# neighbors a hair may choose from.
STRAND, LONG, NEAR = 17, 4.5, 16

# Region number: length, lift off the skin, clumping, share of full density.
ZONES = {
    luna_body.NECK: (18.0, 0.10, 0.62, 1.0),
    luna_body.TORSO: (17.0, 0.09, 0.62, 1.0),
    luna_body.FRONT_LEG: (13.0, 0.09, 0.55, 1.0),
    luna_body.FRONT_PAW: (3.4, 0.17, 0.12, 2.6),
    luna_body.HIND_LEG: (14.5, 0.10, 0.55, 1.0),
    luna_body.HIND_PAW: (3.4, 0.17, 0.12, 2.6),
    luna_body.TAIL: (16.5, 0.12, 0.6, 1.0),
    10: (13.0, 0.09, 0.6, 1.2),  # Skull
    11: (4.8, 0.12, 0.3, 2.3),  # Face mask
    12: (2.5, 0.24, 0.05, 2.0),  # Muzzle and chin
    13: (12.5, 0.08, 0.6, 1.3),  # Cheeks
    14: (14.0, 0.05, 0.6, 1.5),  # Cheek, crown and nape locks, kept crisp
}

# Pigment, as seen in even light. The shader darkens roots and cools the tips.
COAT = linear("3a3b50")
LIT = linear("51537f")  # Up along the back, where the sky lands.
SHADOW = linear("31313f")
SHADE = linear("1f1f2a")  # Her back view, which the game shows most.
BELLY = linear("45465e")  # Undersides get little light, so their fur is paler.
MASK = linear("2b2b42")
BAND = linear("48496b")
RUFF = linear("585978")
PALE = linear("646481")
FROST = linear("6f74b2")
RIM = linear("8285dc")
CUP = linear("2b2c44")
BROW = linear("222233")
PAD = linear("7a5a66")


# Reading the skin


class Surface:
    """A part in its neutral shape, in units, with what the fur needs from it."""

    def __init__(self, obj):
        data = obj.data
        data.calc_loop_triangles()
        self.obj = obj
        self.offset = np.array(obj.location, np.float32) * UNIT
        self.p = array(data.vertices, "co", 3) * UNIT + self.offset
        self.n = array(data.vertices, "normal", 3)
        self.tri = array(data.loop_triangles, "vertices", 3, np.int32)
        self.edges = array(data.edges, "vertices", 2, np.int32)
        poly = np.empty(len(self.tri), np.int32)
        data.loop_triangles.foreach_get("polygon_index", poly)
        slot = np.empty(len(data.polygons), np.int32)
        data.polygons.foreach_get("material_index", slot)
        self.slot = slot[poly]
        a, b, c = self.p[self.tri].transpose(1, 0, 2)
        self.area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2

    def layer(self, name, field, width):
        data = self.obj.data.attributes[name].data
        kind = np.int32 if width == 0 else np.float32
        out = np.empty(len(data) * max(width, 1), kind)
        data.foreach_get(field, out)
        return out if width < 2 else out.reshape(-1, width)

    def ease(self, values, passes):
        """Average with the neighbors, which blurs a border over a few cells."""
        values = np.asarray(values, float)
        wide = values.reshape(len(values), -1)
        a, b = self.edges.T
        count = np.bincount(np.r_[a, b], minlength=len(wide))
        for _ in range(passes):
            total = np.column_stack(
                [np.bincount(np.r_[a, b], np.r_[q[b], q[a]], len(q)) for q in wide.T]
            )
            wide = (wide + total / count[:, None]) / 2
        return wide.reshape(values.shape)

    def curvature(self, flow):
        """How fast the skin falls away along the fur, per unit. Positive is convex."""
        a, b = self.edges.T
        step = self.p[b] - self.p[a]
        far = np.sum(step**2, 1)
        bend = np.sum((self.n[b] - self.n[a]) * step, 1) / np.maximum(far, 1e-6)
        top, low = np.zeros(len(self.p)), np.full(len(self.p), 1e-6)
        for i in (a, b):
            w = np.sum(step * flow[i], 1) ** 2 / np.maximum(far, 1e-6) + 0.02
            top += np.bincount(i, w * bend, len(top))
            low += np.bincount(i, w, len(top))
        return np.clip(self.ease(top / low, 2), -0.05, 0.12)

    def hollow(self):
        """Mean bend of the skin, per unit. Positive in a crease, negative on a crest."""
        a, b = self.edges.T
        step = self.p[b] - self.p[a]
        far = np.maximum(np.sum(step**2, 1), 1e-6)
        bend = -np.sum((self.n[b] - self.n[a]) * step, 1) / far
        count = np.bincount(np.r_[a, b], minlength=len(self.p))
        return np.bincount(np.r_[a, b], np.r_[bend, bend], len(self.p)) / count

    def parting(self, flow):
        """Where the fur runs apart, per unit, which would bare the skin."""
        a, b = self.edges.T
        step = self.p[b] - self.p[a]
        apart = np.sum((flow[b] - flow[a]) * step, 1) / np.maximum(
            np.sum(step**2, 1), 1e-6
        )
        count = np.bincount(np.r_[a, b], minlength=len(self.p))
        total = np.bincount(np.r_[a, b], np.r_[apart, apart], len(self.p))
        return self.ease(2 * total / count, 4)

    def covered(self, reach=30.0):
        """How much of the sky other skin hides from each place, 0 to 1."""
        tree = BVHTree.FromPolygons(
            self.p.tolist(), self.tri.tolist(), all_triangles=True
        )
        side = normalize(np.cross(self.n, [0.31, 0.17, 0.93]))
        other = np.cross(self.n, side)
        start = (self.p + 0.6 * self.n).tolist()
        total = np.zeros(len(self.p))
        for k in range(9):
            turn, rise = 2.4 * k, np.sqrt((k + 0.5) / 9)
            ray = (
                self.n * np.sqrt(1 - rise**2)
                + rise * np.cos(turn) * side
                + rise * np.sin(turn) * other
            )
            for i, (a, b) in enumerate(zip(start, ray.tolist())):
                far = tree.ray_cast(a, b, reach)[3]
                if far is not None:
                    total[i] += 1 - 0.5 * far / reach
        return self.ease(total / 9, 1)

    def scatter(self, density, rng):
        """Even roots: triangle and barycentric weights for each hair."""
        want = self.area * density
        edge = np.r_[0, np.cumsum(want)]
        count = int(edge[-1])
        at = (np.arange(count) + rng.random(count)) / count * edge[-1]
        tri = np.clip(np.searchsorted(edge, at, "right") - 1, 0, len(want) - 1)
        s, t = rng.random((2, count))
        s, t = np.where(s + t > 1, (1 - s, 1 - t), (s, t))
        # Coarse steps compress well. The hair is rooted at the rounded place.
        u, v = np.round(s * 255) / 256, np.round(t * 255) / 256
        return tri, np.column_stack((1 - u - v, u, v)).astype(np.float32)

    def read(self, values, tri, weight):
        """Interpolate vertex values at roots."""
        w = weight if np.ndim(values) == 1 else weight[..., None]
        return np.sum(np.asarray(values)[self.tri[tri]] * w, axis=1)


def tree_of(objects):
    """One search tree over the neutral shapes of several parts."""
    points, faces, start = [], [], 0
    for obj in objects:
        s = Surface(obj)
        points.append(s.p)
        faces.append(s.tri + start)
        start += len(s.p)
    points = np.concatenate(points)
    faces = np.concatenate(faces).tolist()
    tree = BVHTree.FromPolygons(points.tolist(), faces, all_triangles=True)
    return tree, points.min(0), points.max(0)


def named(*starts):
    return [
        o
        for o in bpy.data.collections[ACTOR].all_objects
        if o.type == "MESH" and o.name.startswith(starts)
    ]


class Keepout:
    """Closed parts the fur must stay clear of, one search tree for each."""

    def __init__(self, objects):
        self.groups = [tree_of([o]) for o in objects]

    def near(self, p, reach):
        """Distance, up to `reach`, and the direction that leads away."""
        gap, away = np.full(len(p), float(reach)), np.zeros((len(p), 3))
        for tree, low, high in self.groups:
            close = np.all((p > low - reach) & (p < high + reach), axis=1)
            for i in np.flatnonzero(close):
                q = Vector(p[i])
                hit, normal, _, d = tree.find_nearest(q)
                inside = (q - hit).dot(normal) < 0
                if d >= gap[i] and not inside:
                    continue
                gap[i] = 0 if inside else d
                away[i] = normal if inside or d < 1e-4 else (q - hit) / d
        return gap, away

    def clear(self, strands, margin):
        """True for hairs that never come within `margin` of a kept place."""
        ok = np.ones(len(strands), bool)
        steps = np.linspace(0, strands.shape[1] - 1, 9)[1:]
        i = np.minimum(steps.astype(int), strands.shape[1] - 2)
        t = (steps - i)[None, :, None]
        low, high = strands.min(1), strands.max(1)
        for tree, least, most in self.groups:
            close = np.all((high > least - 1) & (low < most + 1), axis=1) & ok
            index = np.flatnonzero(close)
            line = strands[index][:, i] * (1 - t) + strands[index][:, i + 1] * t
            for k, points in zip(index, line.tolist()):
                for p in points:
                    hit, normal, _, d = tree.find_nearest(p)
                    if d < margin or (Vector(p) - hit).dot(normal) < 0:
                        ok[k] = False
                        break
        return ok


# Growing


def waves(p, seed=0.0):
    """Slow variation across the coat, about -1 to 1."""
    x, y, z = p.T
    a = np.sin(0.071 * x + 0.053 * y + 0.066 * z + seed)
    b = np.sin(0.13 * y - 0.11 * x + 0.047 * z + 2.1 * seed + a)
    return 0.55 * a + 0.45 * b


def bunches(root, n, flow, size, rng):
    """Comb the hairs into long narrow strands that run on into each other.

    Returns the strand of each hair, the way to its middle, how far out in it
    the hair grows (0 to 1), the number of strands, and a tone for each. The
    tone is passed along the fur from strand to strand, so light and dark run
    side by side in streams instead of breaking into spots.
    """
    lead = rng.choice(len(root), max(1, round(len(root) / size)), False)
    tree = KDTree(len(lead))
    for i, p in enumerate(root[lead].tolist()):
        tree.insert(p, i)
    tree.balance()
    many = min(NEAR, len(lead))

    def around(points):
        found = [tree.find_n(p, many) for p in points.tolist()]
        return np.array([[q[1] for q in row] for row in found])

    def offsets(index, near):
        """Along the fur and across it, from each hair to the strands near it."""
        step = root[lead][near] - root[index][:, None]
        along = np.einsum("ijk,ik->ij", step, flow[index])
        across = np.sqrt(np.maximum(np.sum(step**2, 2) - along**2, 0))
        facing = np.einsum("ijk,ik->ij", n[lead][near], n[index])
        return along, across + 1e3 * (facing < 0.5)

    which = np.empty(len(root), int)
    out = np.empty(len(root), np.float32)
    for part in np.array_split(np.arange(len(root)), 1 + len(root) // 50000):
        near = around(root[part])
        along, across = offsets(part, near)
        best = np.argmin((along / LONG) ** 2 + across**2, 1)
        row = np.arange(len(part))
        which[part], out[part] = near[row, best], across[row, best]
    pull = root[lead][which] - root
    lost = out > 900
    pull[lost], out[lost] = 0, 0
    wide = np.bincount(which, out, len(lead)) / np.maximum(
        np.bincount(which, minlength=len(lead)), 1
    )
    out = np.clip(out / np.maximum(2 * wide[which], 0.2), 0, 1)

    near = around(root[lead])
    along, across = offsets(lead, near)
    gap = np.median(
        np.linalg.norm(root[lead][near[:, 1:3]] - root[lead][:, None], axis=2)
    )
    row = np.arange(len(lead))
    tone = rng.standard_normal(len(lead))
    ways = [
        near[
            row, np.argmin((sign * along / gap - 1.6) ** 2 + (3 * across / gap) ** 2, 1)
        ]
        for sign in (1, -1)
    ]
    for _ in range(7):
        tone = (tone + tone[ways[0]] + tone[ways[1]]) / 3
    tone = np.clip((tone - tone.mean()) / max(tone.std(), 1e-6), -2.2, 2.2)
    return which, pull, out, len(lead), tone


def grow(
    root,
    n,
    flow,
    length,
    lift,
    curl,
    rng,
    *,
    points=4,
    bunch=None,
    spread=0.05,
    ahead=0,
):
    """Tapering strands that hug the skin and gather toward their leaders."""
    count = len(root)
    curl = np.minimum(
        curl, 0.55 / np.maximum(length, 1)
    )  # Leave a lock's tip straight on.

    def vary():
        return rng.standard_normal(count, dtype=np.float32)

    across = np.cross(flow, n)
    turn = spread * vary() + 0.05 * waves(root * 0.6, 0.7)
    length = length * np.clip(1 + 0.13 * vary(), 0.6, 1.5)
    lift = lift * np.clip(1 + 0.22 * vary(), 0.4, 1.8)
    pull = amount = 0
    if bunch is not None:
        which, pull, total, amount = bunch
        # Gather sideways only, so tufts run on into streaks along the coat.
        pull = pull - 0.8 * np.sum(pull * flow, 1, keepdims=True) * flow
        turn = turn + 0.05 * rng.standard_normal(total)[which]
        length = (
            length * np.clip(1 + 0.08 * rng.standard_normal(total), 0.7, 1.4)[which]
        )
        lift = lift * np.clip(1 + 0.12 * rng.standard_normal(total), 0.5, 1.6)[which]
    bend = 0.06 * waves(root, 3.0) + 0.03 * vary()
    level = np.sqrt(1 - np.square(ahead))
    strands = []
    for t in np.linspace(0, 1, points):
        run = t * length
        # Rise from the root, then lie over. Follow the skin as it curves away.
        high = lift * length * t * (1.7 - 0.8 * t) - curl * run**2 / 2 * level
        side = run * (turn + bend * t)
        high = high + run * ahead
        q = (
            root
            + flow * (run * level)[:, None]
            + across * side[:, None]
            + n * high[:, None]
        )
        if bunch is not None:
            q = q + pull * (amount * t**1.3)[:, None]
        strands.append(q)
    return np.stack(strands, 1).astype(np.float32), length


TAPER = {3: (1, 0.86, 0.10), 4: (1, 0.96, 0.68, 0.08)}


def attach(surface, parts, mat, group, follow):
    """One hair object for a part of the body, bound to that part's triangles."""
    host = surface.obj
    name = "Fur | " + host.name.replace("Luna | continuous coat", "Luna")
    data = bpy.data.hair_curves.new(name)
    data.add_curves(np.concatenate([[p.shape[1]] * len(p) for p, *_ in parts]).tolist())
    data.set_types(type="CATMULL_ROM")

    def put(label, kind, field, values, step, domain="CURVE"):
        """Rounded to what can be seen, so the file compresses."""
        layer = data.attributes.new(label, kind, domain)
        values = np.round(np.asarray(values, float) * step) / step
        layer.data.foreach_set(field, np.ascontiguousarray(values, "f4").ravel())

    flat = np.concatenate([p.reshape(-1, 3) for p, *_ in parts]) - surface.offset
    flat = np.round(flat / UNIT * 2**19) / 2**19
    data.position_data.foreach_set("vector", flat.astype("f4").ravel())
    radius = [(r[:, None] * TAPER[p.shape[1]]).ravel() for p, r, *_ in parts]
    put("radius", "FLOAT", "value", np.concatenate(radius) / UNIT, 2**21, "POINT")
    tint, frost, tri, weight = [np.concatenate(q) for q in list(zip(*parts))[2:]]
    color = np.column_stack((np.clip(tint, 0, 0.98), np.clip(frost, 0, 1)))
    put("Tint", "FLOAT_COLOR", "color", color, 2**11)
    normal = normalize(surface.read(surface.n, tri, weight))
    put("Coat Normal", "FLOAT_VECTOR", "vector", normal, 2**8)
    put("Anchor vertices", "FLOAT_VECTOR", "vector", surface.tri[tri], 1)
    put("Anchor weights", "FLOAT_VECTOR", "vector", weight, 256)
    data.surface = host
    data.surface_uv_map = "UVMap"
    data.materials.append(mat)
    hair = bpy.data.objects.new(name, data)
    hair.parent = host
    group.objects.link(hair)
    thin = hair.modifiers.new("Coat density", "NODES")
    thin.node_group = density_nodes()
    mod = hair.modifiers.new("Comb follows skin", "NODES")
    mod.node_group = follow
    for label, value in (
        ("Surface", host),
        ("Rest surface", rest_copy(host)),
        ("Bind vertices", len(surface.p)),
    ):
        socket = follow.interface.items_tree[label].identifier
        getattr(mod.properties.inputs, socket).value = value
    return hair


def rest_copy(host):
    """A bare hidden copy of the neutral shape, which the hair measures from."""
    name = "Rest | " + host.name
    data = bpy.data.meshes.new(name)
    data.from_pydata(
        array(host.data.vertices, "co", 3).tolist(),
        [],
        [tuple(p.vertices) for p in host.data.polygons],
    )
    data.shade_smooth()
    rest = bpy.data.objects.new(name, data)
    rest.hide_render = rest.hide_select = rest.hide_viewport = True
    return rest


def follow_nodes(name, passes):
    """Ottie's skin binding, steadied for a skin that folds deeply at a run.

    Roots stay on the exact triangle. Only the way each hair turns is read from
    a softened copy of the surface, on the moving skin and the rest shape alike.
    Where the skin creases under a leg its own triangles can turn over between
    two frames, and the hair would flip with them.
    """
    tree = nodes(rest_surface=True)
    tree.name = name
    link = tree.links.new
    kinds = {}
    for node in tree.nodes:
        kinds.setdefault(node.bl_idname, []).append(node)
    kinds["GeometryNodeWarning"][0].inputs[
        1
    ].default_value = "The skin was rebuilt. Run build_luna_coat.py"
    normal = kinds["GeometryNodeInputNormal"][0]
    place = tree.nodes.new("GeometryNodeInputPosition")
    place.location = -1500, 1500
    blur = tree.nodes.new("GeometryNodeBlurAttribute")
    blur.data_type = "FLOAT_VECTOR"
    blur.location = -1300, 1500
    blur.inputs["Iterations"].default_value = passes
    link(place.outputs[0], blur.inputs["Value"])
    calm = {}

    def softened(surface):
        """The same surface after the blur, made once for each input."""
        if surface.node.name not in calm:
            move = tree.nodes.new("GeometryNodeSetPosition")
            move.location = surface.node.location.x + 200, surface.node.location.y + 260
            link(surface, move.inputs["Geometry"])
            link(blur.outputs[0], move.inputs["Position"])
            calm[surface.node.name] = move.outputs[0]
        return calm[surface.node.name]

    for look in kinds["GeometryNodeSampleIndex"]:
        if look.inputs[1].links[0].from_node == normal:
            link(softened(look.inputs[0].links[0].from_socket), look.inputs[0])
    for turn in kinds["FunctionNodeAxesToRotation"]:
        edge = turn.inputs[1].links[0].from_node
        for end in edge.inputs[:2]:
            old = end.links[0].from_node
            new = tree.nodes.new("GeometryNodeSampleIndex")
            new.data_type = "FLOAT_VECTOR"
            new.location = old.location.x, old.location.y + 120
            link(softened(old.inputs[0].links[0].from_socket), new.inputs[0])
            link(old.inputs[1].links[0].from_socket, new.inputs[1])
            link(old.inputs[2].links[0].from_socket, new.inputs[2])
            link(new.outputs[0], end)
    return tree


def density_nodes():
    """Thin the coat from one shared value, for quick previews of a saved file."""
    name = "Coat | density"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.is_modifier = True
    for way in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(
            name="Geometry", in_out=way, socket_type="NodeSocketGeometry"
        )

    def add(kind, x, y, **values):
        node = tree.nodes.new(kind)
        node.location = x, y
        for key, value in values.items():
            setattr(node, key, value)
        return node

    start, end = add("NodeGroupInput", -700, 0), add("NodeGroupOutput", 700, 0)
    share = add("ShaderNodeValue", -700, -250, name="Density", label="Density")
    share.outputs[0].default_value = 1.0
    chance = add("FunctionNodeRandomValue", -480, -120, data_type="FLOAT")
    drop = add("FunctionNodeCompare", -280, -120, operation="GREATER_THAN")
    remove = add("GeometryNodeDeleteGeometry", -80, 100, domain="CURVE")
    wide = add("ShaderNodeMath", -280, -330, operation="POWER")
    wide.inputs[1].default_value = -0.5
    old = add("GeometryNodeInputRadius", -280, -480)
    scale = add("ShaderNodeMath", -80, -330, operation="MULTIPLY")
    thick = add("GeometryNodeSetCurveRadius", 160, 100)
    full = add("FunctionNodeCompare", 160, -150, operation="GREATER_EQUAL")
    full.inputs[1].default_value = 1.0
    pick = add("GeometryNodeSwitch", 460, 0, input_type="GEOMETRY")
    link = tree.links.new
    link(chance.outputs[0], drop.inputs[0])
    link(share.outputs[0], drop.inputs[1])
    link(start.outputs[0], remove.inputs[0])
    link(drop.outputs[0], remove.inputs[1])
    link(share.outputs[0], wide.inputs[0])
    link(old.outputs[0], scale.inputs[0])
    link(wide.outputs[0], scale.inputs[1])
    link(remove.outputs[0], thick.inputs[0])
    link(scale.outputs[0], thick.inputs["Radius"])
    link(share.outputs[0], full.inputs[0])
    link(full.outputs[0], pick.inputs[0])
    link(thick.outputs[0], pick.inputs[1])
    link(start.outputs[0], pick.inputs[2])
    link(pick.outputs[0], end.inputs[0])
    return tree


def density(value):
    """Show this share of the hairs in a dressed file. 1 is the full coat."""
    node = density_nodes().nodes["Density"]
    node.outputs[0].default_value = float(value)


# The coat over the skin


def lock_tips(s):
    """Where each lock of the sculpt ends and which way it points there."""
    sides = [(k, [x, 1, 1]) for k in luna_head.paired_locks() for x in (1, -1)]
    sides += [(k, [1, 1, 1]) for k in luna_head.crown_locks()]
    ends = np.array([k.line[-1] * flip for k, flip in sides])
    ways = normalize(np.array([k.along[-1] * flip for k, flip in sides]))
    near = KDTree(len(s.p))
    for i, q in enumerate(s.p.tolist()):
        near.insert(q, i)
    near.balance()
    real = [near.find(q)[2] < 6 for q in ends.tolist()]
    return ends[real], ways[real]


def lock_relief(s, passes=1):
    """Shade for overlapping locks: dark where they part, light along the crest."""
    dark, light = np.zeros(len(s.p)), np.zeros(len(s.p))
    sides = [(k, [x, 1, 1]) for k in luna_head.paired_locks() for x in (1, -1)]
    sides += [(k, [1, 1, 1]) for k in luna_head.crown_locks()]
    first = np.full(len(s.p), 1e3)
    second = first.copy()
    for lock, flip in sides:
        q = s.p * flip
        near = np.flatnonzero(np.all((q > lock.low) & (q < lock.high), axis=1))
        if not len(near):
            continue
        d, t = lock(q[near])
        d = d + 6 * soft(0.2, 0, t)
        row = np.round(t * (len(lock.line) - 1)).astype(int)
        side = np.sum((q[near] - lock.line[row]) * lock.across[row], 1) / lock.wide[row]
        crest = soft(0.75, 0.1, np.abs(side)) * soft(0.05, 0.35, t)
        nearer = d < first[near]
        second[near] = np.where(nearer, first[near], np.minimum(second[near], d))
        here = near[nearer]
        first[here], light[here] = d[nearer], crest[nearer]
        dark[here] = soft(0.6, 1.05, np.abs(side[nearer]))
    own = soft(6, 1, first)
    # The line where two locks meet, or where one lies on the coat below.
    meet = soft(7, 1, second - np.maximum(first, 0)) * soft(9, 3, second)
    dark = np.maximum(dark * own, meet * own)
    return s.ease(dark, passes), s.ease(light * own * (1 - dark), passes)


def close_tips(s, flow, length):
    """Aim the hair around the end of each lock at one point ahead of it."""
    hold, aim = np.zeros(len(s.p)), np.zeros((len(s.p), 3))
    for end, way in zip(*lock_tips(s)):
        q = s.p - end
        behind = q @ way
        across = q - behind[:, None] * way
        gap = np.linalg.norm(across, axis=1)
        w = soft(-20, -6, behind) * soft(15, 9, gap + 0.45 * np.minimum(behind, 0))
        # Only the lock itself, whose skin faces away from its own middle.
        own = np.sum(across * s.n, 1) + np.maximum(behind, 0) > 0
        w = np.where(own & (behind < 6), w, 0)
        # Skin just under the tip keeps its hair short, or it bristles past the edge.
        length[(gap < 11) & (np.abs(behind) < 13) & ~own] *= 0.55
        take = w > hold
        hold[take] = w[take]
        far = end + 9 * way - s.p[take]
        aim[take] = normalize(far)
        reach = np.linalg.norm(far, axis=1)
        length[take] = np.minimum(length[take], 0.8 * reach + (1 - w[take]) * 30)
    along = np.sum(aim * s.n, 1)
    hold = hold * (along > -0.3)
    aim = normalize(aim - along[:, None] * s.n)
    flow = normalize(flow * (1 - hold[:, None]) + aim * hold[:, None])
    return flow, length, np.clip(along, 0, 0.985) * hold


def skin_guide(s, keepout, brows):
    """Length, flow, color and the rest on every vertex of the skin."""
    p, n = s.p, normalize(s.layer("Field normal", "vector", 3))
    region = s.layer("Region", "value", 0)
    flow = s.layer("Comb", "vector", 3).astype(float)
    x, y, z = p.T
    table = np.zeros((max(ZONES) + 1, 4))
    for k, row in ZONES.items():
        table[k] = row
    length, lift, clump, dense = s.ease(table[region], 80).T
    paw = np.isin(region, (luna_body.FRONT_PAW, luna_body.HIND_PAW)).astype(float)
    tail = s.ease((region == luna_body.TAIL).astype(float), 10)
    lock = s.ease((region == 14).astype(float), 4)
    hind = s.ease((region == luna_body.HIND_LEG).astype(float), 14)
    head = s.ease((region >= 10).astype(float), 8)

    fold = s.ease(s.hollow(), 1)
    cover = s.covered()

    # The forehead: short fur that runs up from the brows and lengthens evenly
    # toward the crown, whatever region the sculpt gives it.
    rise = soft(452, 496, z)
    fore = s.ease((region >= 10) * soft(424, 446, z) * soft(-108, -135, y), 8)
    length = length * (1 - fore) + np.minimum(length, 8 + 7 * rise) * fore
    clump = clump * (1 - fore) + np.minimum(clump, 0.35 + 0.25 * rise) * fore
    up = np.column_stack((0.45 * x / 60, np.full(len(p), 0.4), np.ones(len(p))))
    up = normalize(up - np.sum(up * n, 1, keepdims=True) * n)
    against = s.ease(fore * soft(0.2, -0.3, np.sum(flow * up, 1)), 3)[:, None]
    flow = normalize(flow * (1 - against) + up * against)

    # Close cut where locks shade each other, so nothing bristles out below them.
    length = length * (1 - 0.65 * lock * soft(0.2, 0.55, cover))

    # Longer fur: chest ruff, back of the thighs and the brush of the tail.
    wide = 14 + 36 * soft(165, 285, z)  # A bib that narrows to a point below.
    ruff = soft(0.05, 0.7, -n[:, 1]) * soft(1.0, 0.45, np.abs(x) / wide)
    ruff = ruff * soft(-105, -140, y) * soft(158, 200, z) * soft(322, 290, z)
    ruff = s.ease(ruff, 5)
    feather = hind * soft(0.0, 0.75, n[:, 1]) * soft(70, 110, z) * soft(250, 200, z)
    along = np.zeros(len(p))
    on_tail = tail > 0.01
    line = (*luna_body.BRUSH[:-1], *luna_body.CURL[1:])
    at = luna_body.closest(p[on_tail].astype(float), line)
    along[on_tail] = at / luna_body.spline(line)[0][-1]
    brush = tail * soft(0.35, 0.85, along)
    length = length + 9 * ruff + 4.5 * feather + 4.5 * brush
    lift = lift + 0.09 * ruff + 0.05 * feather + 0.05 * brush
    clump = clump + 0.28 * ruff + 0.08 * feather + 0.06 * brush
    # Shorter and flatter around the root of the tail, where the skin folds hard.
    root = s.ease((region == luna_body.TAIL).astype(float), 60)
    root = np.clip(4 * root * (1 - root), 0, 1)
    length = length * (1 - 0.4 * root)
    lift = lift * (1 - 0.35 * root)
    # The chest falls straight and closes to a soft point.
    flow[:, 0] = flow[:, 0] * (1 - ruff) - 0.012 * x * ruff

    # Soles stay close cut, so she still stands on her pads.
    sole = soft(-0.35, -0.8, n[:, 2]) * soft(14, 6, z)
    length = length * (1 - sole) + 2.0 * sole
    lift = lift * (1 - 0.5 * sole)

    # Turn and shorten the fur beside the eyes, nose, mouth, pads and claws.
    gap, away = keepout.near(p, 16)
    away -= np.sum(away * n, 1, keepdims=True) * n
    away = normalize(away) * (gap < 15.9)[:, None]
    toward = -np.sum(flow * away, 1)
    turn = soft(9, 1.5, gap) * np.clip(toward + 0.25, 0, 1.3)
    flow = flow + away * turn[:, None]
    flow -= np.sum(flow * n, 1, keepdims=True) * n
    below = soft(345, 300, z)[:, None]
    flow = normalize(s.ease(normalize(flow), 3))
    flow = normalize(flow * (1 - below) + normalize(s.ease(flow, 24)) * below)
    flow = normalize(flow - np.sum(flow * n, 1, keepdims=True) * n)
    # At the tip of the tail the skin turns across the fur. Let the hair there
    # carry straight on, so the tip closes to a soft point.
    drift = s.ease(s.layer("Comb", "vector", 3), 9)
    ahead = np.clip(np.sum(drift * n, 1), 0, 0.95) * soft(-0.02, -0.07, fold)
    ahead = s.ease(ahead * soft(0.2, 0.0, lock), 2)
    # Where the fur parts, keep it short and thick so no skin shows.
    part = soft(0.025, 0.09, s.parting(flow))
    length = length * (1 - 0.5 * part)
    dense = dense * (1 + 1.3 * part)
    toward = np.clip(-np.sum(flow * away, 1), 0, 1)
    length = np.minimum(length, 2.2 + 0.75 * gap)
    length = np.where(
        toward > 0.05,
        np.minimum(length, 0.6 + 0.8 * gap / np.maximum(toward, 0.05)),
        length,
    )
    # The muzzle outranks the ease from the longer fur around it.
    snout = s.ease((region == 12).astype(float), 6)
    length = np.minimum(length, 2.8 + 14 * (1 - snout))
    dense = dense * (1 + 1.1 * snout)
    flow, length, point = close_tips(s, flow, length)
    ahead = np.maximum(ahead, point)
    dense = dense * (1 - 0.5 * point)

    # Color. The sculpt's own Shade says where the muzzle turns pale.
    shade = s.layer("Shade", "color", 4)[:, :3] @ [0.2126, 0.7152, 0.0722]
    dark = np.median(shade[region >= 10])
    light = max(np.percentile(shade[region == 12], 80), dark * 1.5)
    dark = dark + 0.12 * (light - dark)
    pale = s.ease(np.clip((shade - dark) / (light - dark), 0, 1), 12)
    pale = pale * soft(-150, -185, y) * soft(300, 312, z)
    # A darker bridge between the eyes, and a line of shade beside them.
    between = soft(26, 6, np.abs(x)) * soft(364, 376, z) * soft(432, 400, z)
    around = soft(9, 1.5, gap) * soft(382, 392, z) * (region == 11)
    mask = s.ease(np.maximum(0.8 * between * (y < -150), 0.5 * around) * (z > 340), 4)
    # Pale ridges over and under each brow let it stand out.
    band = soft(1.5, 6, brows) * soft(18, 8, brows) * soft(20, 30, np.abs(x))
    band = s.ease(band * (region >= 10), 2)
    # Close cut paws look bluer than the longer fur above them.
    toes = s.ease(paw, 40)
    low = soft(90, 25, z)
    tint = mix(np.tile(COAT, (len(p), 1)), SHADOW, 0.3 * low)
    tint = mix(
        tint,
        LIT,
        0.45 * soft(0.1, 0.95, n[:, 2]) * (1 - 0.75 * head) * (1 - 0.6 * tail),
    )
    # Her back view carries the game, so it gets the sheet's deeper shade.
    behind = soft(0.0, 0.75, n[:, 1])
    # The locks on the back of her head already shade each other.
    back = behind * (1 - 0.7 * head)
    tint = mix(tint, SHADE, 0.85 * back * (1 - 0.3 * paw))
    calf = soft(170, 90, z) * soft(20, 60, z)
    tint = tint * (1 - 0.2 * calf * behind - 0.08 * head - 0.16 * toes)[:, None]
    tint = mix(tint, BELLY, 0.7 * soft(0.0, -0.8, n[:, 2]) * (1 - 0.6 * head))
    tint = mix(tint, BELLY, 0.7 * sole)
    tint = mix(tint, MASK, mask * (1 - band))
    tint = mix(tint, BAND, 0.8 * band)
    tint = mix(tint, PALE, pale)
    tint = mix(tint, RUFF, 0.5 * ruff)
    # Creases between locks and toes hold shadow. Their crests catch the light.
    shut = 0.9 * soft(0.06, 0.45, cover) * np.maximum(lock, 0.35)
    shut = np.maximum(shut, 0.4 * soft(0.02, 0.12, fold))
    crest = soft(-0.03, -0.12, fold) * (1 - fore)
    # The neck lies in the shade of her chin and cheeks.
    chin = soft(0.08, 0.5, cover) * soft(265, 300, z) * (1 - head)
    shut = np.maximum(shut, 0.55 * chin)
    part_line, ridge = lock_relief(s)
    shut = np.maximum(shut * (1 - 0.8 * fore), 0.62 * part_line * (1 - 0.8 * fore))
    shut = np.minimum(shut, 0.68) * (1 - 0.6 * root)
    # From behind, the hollow under the cheek locks is dark enough by itself.
    shut = shut * (1 - 0.7 * lock * behind * soft(0.1, 0.4, cover))
    proud = (0.4 - 0.15 * back) * (1 - 0.7 * fore) * ridge * soft(0.4, 0.1, cover)
    cheek = 0.2 * lock * (1 - behind) * (1 - fore)
    tint = tint * (1 - shut + 0.12 * crest + proud + cheek)[:, None]
    # Tips that catch the sky, least where the studio lights already reach.
    up = soft(-0.25, 0.85, n[:, 2])
    frost = (
        0.13
        - 0.06 * back
        + (0.06 + 0.06 * head) * up * (1 - 0.5 * fore)
        + (0.22 - 0.1 * back) * (1 - 0.7 * fore) * ridge
        + 0.05 * tail * (1 - behind)
        + 0.07 * ruff
    )
    # The very ends of the locks stay plain. Pale crossing tips look like burrs.
    ends = np.full(len(p), 99.0)
    for end in lock_tips(s)[0]:
        ends = np.minimum(ends, np.linalg.norm(p - end, axis=1))
    frost = frost * soft(5, 15, ends)
    # No cool edge beside the eyes, where it shows as a blue thread.
    frost = frost * (1 - 0.9 * soft(12, 4, gap) * (region >= 10) * (z > 360))
    frost = frost * (1 - 0.75 * mask) * (1 - 0.9 * pale) * (1 - 0.5 * toes)
    frost = frost * (1 - 0.9 * np.minimum(2 * shut, 1)) * (1 + 0.5 * crest)
    return {
        "n": n,
        "flow": flow,
        "length": length,
        "lift": lift,
        "ahead": ahead,
        "clump": clump,
        "dense": dense * soft(0.02, 0.9, gap),
        "curl": s.curvature(flow),
        "tint": tint,
        "frost": np.clip(frost, 0, 1),
        "streak": 0.06
        - 0.03 * behind
        + 0.02 * fore
        - 0.045 * snout
        - 0.04 * paw
        + 0.015 * head,
        "under": 0.45 + 0.4 * np.maximum(soft(7, 3, length), 0.8 * part),
    }


def layers(
    s, guide, rng, share, keepout, margin, kinds=(UNDER, MAIN, GUARD), floor=None
):
    """Underfur, main coat and guard hairs over one part."""
    made = []
    thick = share**-0.5
    for kind, amount in enumerate(kinds):
        if not amount:
            continue
        dense = guide["dense"][s.tri].mean(1) * amount * share
        if kind == 2:  # Guard hairs only stand in the longer fur.
            dense = dense * soft(5, 9, guide["length"][s.tri].mean(1))
        tri, weight = s.scatter(dense, rng)
        g = {k: s.read(v, tri, weight) for k, v in guide.items()}
        root = s.read(s.p, tri, weight)
        n = normalize(g["n"])
        flow = normalize(g["flow"] - np.sum(g["flow"] * n, 1, keepdims=True) * n)
        length, lift, frost, tint = g["length"], g["lift"], g["frost"], g["tint"]
        value = 1 + 0.05 * rng.standard_normal(len(root))
        bunch, points, radius = None, 4, 0.205
        if kind == 0:
            length, lift, points, radius = 0.6 * length, 0.7 * lift, 3, 0.24
            value = value * (0.94 - 0.14 * soft(3, 8, g["length"]))
            frost = 0.2 * frost
        elif kind == 1:
            which, pull, out, total, tone = bunches(
                root, n, flow, STRAND * share + 1, rng
            )
            bunch = (
                which,
                pull,
                total,
                g["clump"] * np.clip(rng.normal(1, 0.15, len(root)), 0, 1.4),
            )
            # Light and dark strands side by side, each darker at its edges.
            streak = g.get("streak", 0.08) * soft(2, 5, length)
            tone = tone[which]
            value = value + streak * (tone + 0.5 - 1.6 * out**2)
            frost = frost * np.clip(1 + 0.28 * tone - 0.35 * out**2, 0.1, 2.2)
        else:
            length, lift, radius = 1.2 * length, 1.5 * lift, 0.125
            value, frost = 1.05 * value, 1.5 * frost
        strands, length = grow(
            root, n, flow, length, lift, g["curl"], rng, points=points, bunch=bunch,
            spread=(0.08, 0.03, 0.07)[kind], ahead=g.get("ahead", 0),
        )  # fmt: skip
        radius = radius * (0.6 + 0.4 * soft(2, 9, length)) * thick
        radius = radius * np.clip(rng.normal(1, 0.14, len(root)), 0.6, 1.4)
        ok = length > 0.9
        if floor is not None:
            ok &= strands[..., 2].min(1) > floor
        ok[ok] = keepout.clear(strands[ok], margin)
        tint = tint * np.clip(value, 0.45, 1.7)[:, None]
        made.append([q[ok] for q in (strands, radius, tint, frost, tri, weight)])
    return made


def skin_fur(share, rng):
    s = Surface(bpy.data.objects[SKIN])
    keepout = Keepout(named(*KEPT))
    brows, _ = Keepout(named("Brow.")).near(s.p, 18)
    guide = skin_guide(s, keepout, brows)
    # No roots under the brows, which carry their own fur.
    guide["dense"] = guide["dense"] * soft(0.0, 1.2, brows)
    guide["tint"] = mix(guide["tint"], BROW, 0.6 * soft(4.5, 0.3, brows))
    paint(s, guide)
    return s, layers(s, guide, rng, share, keepout, 0.32, floor=0.25)


def paint(s, guide):
    """Skin color under the fur, a little darker than the hair above it."""
    data = s.obj.data
    layer = data.color_attributes.get("Under") or data.color_attributes.new(
        "Under", "FLOAT_COLOR", "POINT"
    )
    rgba = np.column_stack(
        (guide["tint"] * guide["under"][:, None], np.ones(len(s.p)))
    ).astype(np.float32)
    layer.data.foreach_set("color", rgba.ravel())


# Ears, brows and lids


def ear_fur(side, share, rng):
    """Short dark fur in the cup, short coat on the back, clean up to the rim."""
    s = Surface(bpy.data.objects["Ear." + side])
    keepout = Keepout(named("Ear rim." + side))
    gap, away = keepout.near(s.p, 12)
    cup = np.zeros(len(s.p))
    cup[s.tri[s.slot == 1].ravel()] = 1
    # Up and out from the foot of the ear.
    flow = normalize(s.p - s.offset + [0, 0, 26])
    flow = flow - np.sum(flow * s.n, 1, keepdims=True) * s.n
    away -= np.sum(away * s.n, 1, keepdims=True) * s.n
    away = normalize(away)
    toward = np.clip(-np.sum(normalize(flow) * away, 1), 0, 1)
    flow = normalize(flow)
    deep = soft(3, 26, np.linalg.norm(s.p - s.offset, axis=1))
    length = np.where(cup > 0, 5.5 - 1.5 * deep, 4.6)
    length = np.minimum(length, 1.4 + 0.8 * gap)
    length = np.minimum(length, 0.9 + 0.8 * gap / np.maximum(toward, 0.05))
    up = soft(-0.2, 0.8, s.n[:, 2])
    tint = mix(np.tile(SHADE * 1.3, (len(s.p), 1)), CUP, cup)
    guide = {
        "n": s.n,
        "flow": flow,
        "length": length,
        "lift": np.where(cup > 0, 0.26, 0.18),
        "clump": np.full(len(s.p), 0.3),
        "dense": np.full(len(s.p), 0.95),
        "curl": s.curvature(flow),
        "tint": tint,
        "frost": np.where(cup > 0, 0.10, 0.16 + 0.12 * up),
    }
    return s, layers(s, guide, rng, share, keepout, 0.2, (0.3, 0.6, 0))


def rim_fur(side, share, rng):
    """A bloom of very short periwinkle velvet, which softens the rim's edge."""
    s = Surface(bpy.data.objects["Ear rim." + side])
    flow = normalize(s.p - s.offset)
    flow = normalize(flow - np.sum(flow * s.n, 1, keepdims=True) * s.n)
    size = len(s.p)
    guide = {
        "n": s.n,
        "flow": flow,
        "length": np.full(size, 1.9),
        "lift": np.full(size, 0.42),
        "clump": np.zeros(size),
        "dense": np.full(size, 1.5),
        "curl": s.curvature(flow),
        "tint": np.tile(RIM, (size, 1)),
        "frost": np.full(size, 0.25),
    }
    return s, layers(s, guide, rng, share, Keepout([]), 0, (0, 1, 0))


def brow_fur(side, share, rng):
    """Dark fur swept along each brow, spilling over its edges."""
    s = Surface(bpy.data.objects["Brow." + side])
    uv = np.zeros((len(s.p), 2), np.float32)
    corner = array(s.obj.data.uv_layers.active.uv, "vector", 2)
    vert = np.empty(len(corner), np.int32)
    s.obj.data.loops.foreach_get("vertex_index", vert)
    uv[vert] = corner
    # V runs from the inner end outward. Fit the sweep to it.
    a, b = s.edges.T
    rise = (uv[b, 1] - uv[a, 1])[:, None] * (s.p[b] - s.p[a])
    flow = np.column_stack(
        [np.bincount(np.r_[a, b], np.r_[q, q], len(s.p)) for q in rise.T]
    )
    flow = normalize(flow + [0, 0, 0.0])
    flow = flow + [0, 0.15, 0.35]
    flow = normalize(flow - np.sum(flow * s.n, 1, keepdims=True) * s.n)
    skin = Surface(bpy.data.objects[SKIN])
    tree = BVHTree.FromPolygons(skin.p.tolist(), skin.tri.tolist(), all_triangles=True)
    out = np.empty(len(s.p))
    for i, q in enumerate(s.p.tolist()):
        hit, normal, _, _ = tree.find_nearest(q)
        out[i] = (Vector(q) - hit).dot(normal)
    end = soft(1.0, 0.72, uv[:, 1])
    size = len(s.p)
    # Its color runs out into the coat at the edges, and early at the outer end.
    blend = np.maximum(soft(1.1, -0.2, out), soft(0.7, 1.0, uv[:, 1]))
    blend = np.maximum(blend, 0.6 * soft(0.12, 0.0, uv[:, 1]))
    tint = mix(np.tile(BROW, (size, 1)), mix(COAT, BAND, 0.4), 0.7 * s.ease(blend, 2))
    guide = {
        "n": s.n,
        "flow": flow,
        "length": 5.0 + 2.0 * end,
        "lift": np.full(size, 0.1),
        "clump": np.full(size, 0.35),
        "dense": 2.4 * soft(-0.8, 0.1, out),
        "curl": s.curvature(flow),
        "tint": tint,
        "frost": np.full(size, 0.02),
        "streak": np.full(size, 0.1),
    }
    layer = s.obj.data.color_attributes.get("Under") or s.obj.data.color_attributes.new(
        "Under", "FLOAT_COLOR", "POINT"
    )
    shade = np.column_stack((tint * 0.8, np.ones(size))).astype(np.float32)
    layer.data.foreach_set("color", shade.ravel())
    keepout = Keepout(named("Lid rim." + side, "Cornea." + side))
    return s, layers(s, guide, rng, share, keepout, 0.3, (0, 1, 0))


def lid_fur(name, share, rng):
    """Short velvet over the whole outer side of a lid, up to its dark margin.

    A blink stretches the lid to almost twice its height, so the hair starts out
    close together. While she looks, the skin hides all of it.
    """
    s = Surface(bpy.data.objects[name])
    ray = normalize(s.p - s.offset)
    ink = s.layer("Shade", "color", 4)[:, :3].sum(1)
    outer = soft(0.3, 0.6, np.sum(ray * s.n, 1))
    way = 1 if name.startswith("Upper") else -1
    # Up and out, as on the skin of the brow ridge above.
    side = np.sign(s.offset[0])
    flow = np.tile([0.35 * side, 0.2, way * 1.0], (len(s.p), 1))
    flow = normalize(flow - np.sum(flow * s.n, 1, keepdims=True) * s.n)
    bare = soft(0.75, 0.25, ink / ink.max())
    size = len(s.p)
    guide = {
        "n": s.n,
        "flow": flow,
        "length": 3.2 - 1.4 * bare,
        "lift": np.full(size, 0.36),
        "clump": np.zeros(size),
        "dense": (13.0 if way > 0 else 5.0) * outer * (1 - bare),
        "curl": s.curvature(flow),
        "tint": np.tile(mix(COAT, MASK, 0.15) * 1.15, (size, 1)),
        "frost": np.full(size, 0.06),
    }
    return s, layers(s, guide, rng, share, Keepout([]), 0, (0, 1, 0))


# Materials


class Graph:
    """A small helper for building shader trees."""

    def __init__(self, mat):
        self.tree = mat.node_tree
        self.tree.nodes.clear()
        self.x = -1200

    def __call__(self, kind, *args, out=0, **values):
        node = self.tree.nodes.new("ShaderNode" + kind)
        node.location = self.x, (hash(kind) % 7) * 120 - 360
        self.x += 90
        inputs = {k: v for k, v in values.items() if k[0].isupper()}
        for key, value in values.items():
            if key not in inputs:
                setattr(node, key, value)
        pairs = [(node.inputs[i], v) for i, v in enumerate(args) if v is not None]
        pairs += [(node.inputs[k.replace("_", " ")], v) for k, v in inputs.items()]
        for socket, value in pairs:
            if isinstance(value, bpy.types.NodeSocket):
                self.tree.links.new(value, socket)
            else:
                socket.default_value = value
        return node.outputs[out]

    def math(self, op, a, b=None, clamp=False):
        return self("Math", a, b, operation=op, use_clamp=clamp)

    def blend(self, amount, a, b, kind="MIX"):
        node = self.tree.nodes.new("ShaderNodeMix")
        node.data_type, node.blend_type = "RGBA", kind
        node.location = self.x, 200
        self.x += 90
        for socket, value in (
            (node.inputs["Factor"], amount),
            (next(i for i in node.inputs if i.identifier == "A_Color"), a),
            (next(i for i in node.inputs if i.identifier == "B_Color"), b),
        ):
            if isinstance(value, bpy.types.NodeSocket):
                self.tree.links.new(value, socket)
            else:
                socket.default_value = value
        return next(o for o in node.outputs if o.identifier == "Result_Color")


def rgba(color):
    return (*[float(c) for c in color], 1.0)


def strand_material():
    """Dark roots, colored lengths and cool tips, lit with the form below them.

    Two parts share the light. A hair reflection gives each strand its glint. A
    diffuse part uses the skin's own normal, which keeps the big forms soft and
    readable in a dark coat, and settles quickly at low sample counts. The
    glint only reflects, with a tint. A full hair shader let the lights behind her
    glow through, which left a silver saddle on her back.
    """
    mat = bpy.data.materials.new("Velvet | fur")
    mat.diffuse_color = rgba(COAT)
    g = Graph(mat)
    tint = g("Attribute", attribute_name="Tint")
    frost = tint.node.outputs["Alpha"]
    along = g("HairInfo", out=1)
    under = g("Attribute", attribute_name="Coat Normal", out=1)
    normal = g(
        "VectorTransform",
        under,
        vector_type="NORMAL",
        convert_from="OBJECT",
        convert_to="WORLD",
    )
    edge = g("LayerWeight", 0.5, normal, out=1)
    ramp = g("MapRange", along, 0.0, 0.7, 0.92, 1.0, interpolation_type="SMOOTHSTEP")
    base = g.blend(1.0, tint, ramp, "MULTIPLY")
    # Velvet is deepest where it faces you and opens toward the turn of the form.
    form = g("MapRange", edge, 0.1, 0.9, 0.8, 1.14, interpolation_type="SMOOTHSTEP")
    base = g.blend(1.0, base, form, "MULTIPLY")
    tip = g("MapRange", along, 0.15, 1.0, 0.1, 1.0, interpolation_type="SMOOTHSTEP")
    # Only the very edge of the form lights up. A wide band turned her back pale.
    rim = g("MapRange", edge, 0.8, 1.0, 0.6, 1.0, interpolation_type="SMOOTHSTEP")
    halo = g("MapRange", edge, 0.76, 1.0, 0.0, 0.34, interpolation_type="SMOOTHSTEP")
    # None of it in the creases, where a light edge would look like a thread.
    halo = g.math("MULTIPLY", halo, g("MapRange", frost, 0.03, 0.13, 0.0, 1.0))
    # The sky makes this rim, so it leaves the undersides alone.
    high = g("VectorMath", normal, (0, 0, 1), out=1, operation="DOT_PRODUCT")
    halo = g.math("MULTIPLY", halo, g("MapRange", high, -0.5, 0.0, 0.0, 1.0))
    cool = g.math("MULTIPLY", frost, rim)
    color = g.blend(g.math("MULTIPLY", tip, cool, clamp=True), base, rgba(FROST))
    color = g.blend(g.math("MULTIPLY", tip, halo), color, rgba(RIM))
    strand = g(
        "BsdfHair",
        component="Reflection",
        Color=g.blend(1.0, color, rgba([1.7, 1.75, 2.2]), "MULTIPLY"),
        RoughnessU=0.35,
        RoughnessV=0.75,
    )
    # Plain diffuse. Any gloss here turns into a white sheen at a flat angle, which
    # laid a grey patch over her withers, back and tail.
    soft_part = g("BsdfDiffuse", Color=color, Roughness=0.5, Normal=normal)
    # Seen flat along the skin, every glint faces the lights behind her.
    calm = g("MapRange", edge, 0.45, 0.8, 0.9, 0.97, interpolation_type="SMOOTHSTEP")
    both = g("MixShader", calm, strand, soft_part)
    # Let most light through to the hairs below. Full shadows drew a black line
    # beside every hair, and the coat looked like carved wood.
    shadow = g.math("MULTIPLY", g("LightPath", out=1), 0.82)
    both = g("MixShader", shadow, both, g("BsdfTransparent"))
    end = g.tree.nodes.new("ShaderNodeOutputMaterial")
    end.target = "CYCLES"
    g.tree.links.new(both, end.inputs[0])
    other = g.tree.nodes.new("ShaderNodeOutputMaterial")
    other.target = "EEVEE"
    g.tree.links.new(soft_part, other.inputs[0])
    return mat


def matte(name, color=None, attribute=None, **values):
    mat = bpy.data.materials.new(name)
    g = Graph(mat)
    source = g("Attribute", attribute_name=attribute) if attribute else rgba(color)
    shader = g("BsdfPrincipled", Base_Color=source, **values)
    end = g.tree.nodes.new("ShaderNodeOutputMaterial")
    g.tree.links.new(shader, end.inputs[0])
    if color is not None:
        mat.diffuse_color = rgba(color)
    return mat


def swap(obj, slot, mat):
    obj.data.materials[slot] = mat


def materials():
    """Skin, ears, brows, pads and claws under and beside the fur."""
    skin = matte(
        "Skin | under velvet", attribute="Under", Roughness=0.9, Specular_IOR_Level=0.05
    )
    swap(bpy.data.objects[SKIN], 0, skin)
    back = matte("Skin | ear back", COAT * 0.5, Roughness=0.9, Specular_IOR_Level=0.05)
    cup = matte("Skin | inner ear", CUP * 0.6, Roughness=0.9, Specular_IOR_Level=0.05)
    rim = matte("Skin | ear rim", RIM * 0.92, Roughness=0.8, Specular_IOR_Level=0.1)
    brow = matte(
        "Skin | brow", attribute="Under", Roughness=0.9, Specular_IOR_Level=0.05
    )
    # The studio lights caught the tip of the lash line and left a white fleck.
    ink = bpy.data.materials["Ink | lid rim"].node_tree.nodes["Principled BSDF"]
    ink.inputs["Roughness"].default_value = 0.9
    ink.inputs["Specular IOR Level"].default_value = 0.05
    lid = matte("Skin | lids", COAT * 0.85, Roughness=0.9, Specular_IOR_Level=0.05)
    pad = named("Pad main.FL")[0].active_material
    shader = next(q for q in pad.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = rgba(PAD)
    shader.inputs["Roughness"].default_value = 0.62
    for _, side in SIDES:
        swap(bpy.data.objects["Ear." + side], 0, back)
        swap(bpy.data.objects["Ear." + side], 1, cup)
        swap(bpy.data.objects["Ear rim." + side], 0, rim)
        swap(bpy.data.objects["Brow." + side], 0, brow)
        for name in ("Upper lid.", "Lower lid."):
            swap(bpy.data.objects[name + side], 0, lid)
    whisker = matte("Whisker | pale slate", linear("80849f"), Roughness=0.45)
    for obj in bpy.data.objects:
        if obj.type == "CURVES" and obj.name.startswith("Whiskers"):
            swap(obj, 0, whisker)


# Eyes, nose and claws


def iris_paint():
    """Amber with depth: a gold pool below, brown shade above, radial fibers."""
    n = 1024
    x, y = np.meshgrid(*[np.linspace(-1.06, 1.06, n, dtype=np.float32)] * 2)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    rng = np.random.default_rng(29)

    def fibers(low, high, count, drift):
        total = np.zeros_like(r)
        for f in rng.integers(low, high, count):
            slide = rng.uniform(-drift, drift) * r + 0.4 * np.sin(
                4 * r + rng.uniform(0, 6)
            )
            total += np.cos(f * a + slide + rng.uniform(0, 6)) / np.sqrt(f)
        return total / total.std()

    pupil = np.hypot(x / 0.95, y / 1.1)
    broad, fine = fibers(9, 40, 14, 2.0), fibers(50, 190, 40, 4.0)
    ragged = 0.012 * np.sin(9 * a) + 0.008 * np.sin(23 * a + 1) + 0.010 * broad
    open_part = soft(0.58, 0.72, r)
    hue = mix(rgb("9a5004"), rgb("bf7a09"), soft(0.98, 0.70, r + ragged))
    # A paler frill of short fibers around the pupil.
    frill = np.exp(-(((pupil - 0.75 + 1.6 * ragged) / 0.05) ** 2))
    hue = mix(hue, rgb("d99a1e"), 0.45 * frill)
    streak = 0.06 * fine + 0.06 * broad
    hue = hue * (1 + streak * open_part)[..., None]
    hue = mix(hue, rgb("eaa018"), 0.6 * soft(-0.05, -0.75, y) * soft(1.0, 0.8, r))
    hue = hue * (1 - 0.72 * soft(-0.1, 0.75, y))[..., None]
    hue = mix(hue, rgb("2a1206"), soft(0.86, 1.0, r + 0.6 * ragged))
    # Light comes through the bottom of the pupil too, as a warm brown glow.
    glow = soft(0.12, -0.5, y) * soft(0.72, 0.2, np.hypot(x, y + 0.42))
    dark = mix(rgb("070406"), rgb("482812"), glow)
    hue = mix(dark, hue, soft(0.605, 0.66, pupil + 0.12 * ragged))
    WORK.mkdir(parents=True, exist_ok=True)  # The picture passes through here.
    return packed_image("Luna iris depth", np.clip(hue, 0, 1))


def recolor(obj, rgba):
    layer = obj.data.color_attributes["Shade"].data
    layer.foreach_set("color", rgba.astype(np.float32).ravel())


def lid_shadow(side, sign):
    """The upper lid's soft shadow on the white, and a hint of one below."""
    obj = bpy.data.objects["Sclera." + side]
    p = Surface(obj).p * [sign, 1, 1]
    _, s, e = luna_head.eye_angles(p)
    s = np.clip(s, -1, 1)
    top = (luna_head.lid_edge(s) - e) * luna_head.EYE_RADIUS
    low = (e - luna_head.lid_edge(s, False)) * luna_head.EYE_RADIUS
    shade = np.maximum(0.95 * soft(17, 0, top) ** 1.3, 0.3 * soft(6, 0, low))
    white = array(obj.data.color_attributes["Shade"].data, "color", 4)
    white[:, :3] = mix(white[:, :3], white[:, :3] * linear("9c8b86"), shade)
    recolor(obj, white)


def pieces(obj):
    """A mask of the vertices in each separate piece of a mesh."""
    ends = array(obj.data.edges, "vertices", 2, int)
    label = np.arange(len(obj.data.vertices))
    while True:
        low = label.copy()
        np.minimum.at(low, ends[:, 0], label[ends[:, 1]])
        np.minimum.at(low, ends[:, 1], label[ends[:, 0]])
        if (low == label).all():
            return [label == name for name in np.unique(label)]
        label = low


def catchlight(side):
    """A soft glint that lies across the edge of the pupil and the iris.

    The sculpt may add a fainter second one. The larger pupil would hold it like
    a speck, so it is turned off.
    """
    obj = bpy.data.objects["Catchlight." + side]
    iris = bpy.data.objects["Iris." + side].data
    p = array(obj.data.vertices, "co", 3)
    rgba = array(obj.data.color_attributes["Shade"].data, "color", 4)
    spots = sorted(pieces(obj), key=lambda spot: -rgba[spot, 3].max())
    for spot in spots:
        out = np.linalg.norm(p[spot] - p[spot].mean(0), axis=1)
        glow = 0.96 * soft(1.0, 0.0, out / out.max()) ** 1.8
        share = 1 if spot is spots[0] else 0  # The sheet has a single glint.
        rgba[spot, 3] = rgba[spot, 3].max() * glow * share
    recolor(obj, rgba)
    # Turn it about the center of the eye, in the neutral shape and every key.
    gaze = Vector(array(iris.vertices, "co", 3).mean(0)).normalized()
    now = Vector(p[spots[0]].mean(0)).normalized()
    turn = np.array(now.rotation_difference(now.slerp(gaze, -0.16)).to_matrix())
    keys = obj.data.shape_keys
    for points in [obj.data.vertices] + [
        k.points for k in (keys.key_blocks if keys else ())
    ]:
        q = array(points, "co", 3) @ turn.T
        far = np.linalg.norm(q, axis=1)[:, None]
        for spot in spots:
            middle = q[spot].mean(0)
            q[spot] = middle + 0.95 * (q[spot] - middle)
        points.foreach_set("co", (normalize(q) * far).astype(np.float32).ravel())


def eyes():
    """Deepen the iris, shade the white and soften the catchlight."""
    iris = bpy.data.objects["Iris.L"].active_material
    picture = next(q for q in iris.node_tree.nodes if q.type == "TEX_IMAGE")
    picture.image = iris_paint()
    scene = bpy.context.scene
    if "Eyes finished" not in scene:  # These two change the sculpt's own parts.
        for sign, side in SIDES:
            lid_shadow(side, sign)
            catchlight(side)
        scene["Eyes finished"] = True


def nose():
    """Matte leather with a fine even pebble."""
    tree = bpy.data.objects["Nose"].active_material.node_tree
    shader = next(q for q in tree.nodes if q.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.82
    bump = next(q for q in tree.nodes if q.type == "BUMP")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.0011
    cells = next(q for q in tree.nodes if q.type == "TEX_VORONOI")
    cells.inputs["Scale"].default_value = 520


def claws():
    """Drawn in, as on the approved sheet. Unhide them for a pose that needs them."""
    horn = matte(
        "Horn | dark claws", linear("17141f"), Roughness=0.48, Specular_IOR_Level=0.3
    )
    for obj in named("Claw "):
        swap(obj, 0, horn)
        obj.hide_render = obj.hide_viewport = True


# Assembly


def undress():
    """Remove an earlier coat, so a dressed file can be dressed again."""
    for obj in list(bpy.data.objects):
        if obj.name.startswith(("Fur | ", "Rest | ")):
            bpy.data.objects.remove(obj)
    for tree in list(bpy.data.node_groups):
        if tree.name.startswith(("Groom | Follow", "Coat | density")):
            bpy.data.node_groups.remove(tree)


def groom_group():
    if "Groom" not in bpy.data.collections:
        bpy.data.collections[ACTOR].children.link(bpy.data.collections.new("Groom"))
    return bpy.data.collections["Groom"]


def dress(share=1.0):
    """Give the open sculpt or rig its coat. Returns the hair objects."""
    undress()
    materials()
    eyes()
    nose()
    claws()
    group, mat = groom_group(), strand_material()
    follow = follow_nodes("Groom | Follow skin", SOFTEN)
    # A lid is a thin folded sheet, which many passes would crumple.
    slide = follow_nodes("Groom | Follow lids", 6)
    rng = np.random.default_rng(SEED)
    made = [attach(*skin_fur(share, rng), mat, group, follow)]
    for _, side in SIDES:
        for fur in (ear_fur, rim_fur, brow_fur):
            made.append(attach(*fur(side, share, rng), mat, group, follow))
        for name in ("Upper lid.", "Lower lid."):
            made.append(attach(*lid_fur(name + side, share, rng), mat, group, slide))
    for hair in made:
        print(f"{hair.name}: {len(hair.data.curves):,} hairs")
    print(f"Coat: {count():,} hairs")
    return made


def count():
    return sum(
        len(o.data.curves)
        for o in bpy.data.objects
        if o.type == "CURVES" and o.name.startswith("Fur | ")
    )


# Checks


KEPT = ("Cornea.", "Lid rim.", "Tear line.", "Nose", "Smile", "Pad ")


def coverage():
    """Hairs that cross a kept part, and bare patches on the neutral skin."""
    hair = bpy.data.objects["Fur | Luna"].data
    p = array(hair.position_data, "vector", 3) * UNIT
    first = np.empty(len(hair.curves), np.int32)
    hair.curves.foreach_get("first_point_index", first)
    size = np.diff(np.r_[first, len(p)])
    keepout = Keepout(named(*KEPT))
    crossed = 0
    for n in np.unique(size):
        rows = p[first[size == n][:, None] + np.arange(n)]
        crossed += int((~keepout.clear(rows, 0.0)).sum())
    s = Surface(bpy.data.objects[SKIN])
    tree = KDTree(len(first))
    for i, q in enumerate(p[first].tolist()):
        tree.insert(q, i)
    tree.balance()
    open_skin = keepout.near(s.p, 3)[0] > 2
    open_skin &= Keepout(named("Brow.")).near(s.p, 3)[0] > 2
    gap = np.array([tree.find(q)[2] for q in s.p[open_skin].tolist()])
    return {
        "hairs crossing eyes, nose, mouth or pads": crossed,
        "widest gap between roots, units": round(float(gap.max()), 2),
        "skin more than 3 units from a root": f"{(gap > 3).mean():.3%}",
    }


def test_bend():
    """A temporary two-bone armature through her middle. Returns its bender."""
    data = bpy.data.armatures.new("Bend test")
    rig = bpy.data.objects.new("Bend test", data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    joint = Vector((0, 0, 245)) / UNIT
    for name, a, b in (
        ("Back", Vector((0, 150, 245)) / UNIT, joint),
        ("Front", joint, Vector((0, -150, 245)) / UNIT),
    ):
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = a, b
    bpy.ops.object.mode_set(mode="OBJECT")
    for obj in bpy.data.collections[ACTOR].all_objects:
        if obj.type != "MESH":
            continue
        y = array(obj.data.vertices, "co", 3)[:, 1] * UNIT + obj.location.y * UNIT
        share = np.round(soft(70, -70, y), 4)
        front, back = [obj.vertex_groups.new(name=n) for n in ("Front", "Back")]
        for i, w in enumerate(share.tolist()):
            front.add([i], w, "REPLACE")
            back.add([i], 1 - w, "REPLACE")
        mod = obj.modifiers.new("Bend test", "ARMATURE")
        mod.object = rig
    pose = rig.pose.bones["Front"]
    pose.rotation_mode = "XYZ"

    def bend(amount):
        pose.rotation_euler = np.radians([34, 22, 30]) * amount
        rig.update_tag()
        bpy.context.view_layer.update()

    return bend


def shown(obj, graph):
    """Evaluated positions of a mesh or of hair, in the object's own space."""
    ev = obj.evaluated_get(graph)
    if obj.type == "CURVES":
        return array(ev.data.position_data, "vector", 3)
    mesh = ev.to_mesh()
    p = array(mesh.vertices, "co", 3)
    ev.to_mesh_clear()
    return p


def motion_error(move, steps=24):
    """Drive `move` from 0 to 1 and measure every hair, in millimeters.

    neutral: the most any point moves when the skin has not.
    root: the most a root leaves the place on the moving skin it grew from.
    stretch: the most a hair changes length.
    pop: the most a tip leaves smooth motion in one step, beyond its root.
    popped: share of hairs that do so by more than 4.
    """
    hairs = [
        o
        for o in bpy.data.objects
        if o.type == "CURVES" and o.name.startswith("Fur | ")
    ]
    report, bound, past = {}, {}, {}
    for obj in hairs:
        read = obj.data.attributes
        first = np.empty(len(obj.data.curves), np.int32)
        obj.data.curves.foreach_get("first_point_index", first)
        bound[obj.name] = (
            array(read["Anchor vertices"].data, "vector", 3).astype(int),
            array(read["Anchor weights"].data, "vector", 3)[..., None],
            first,
            np.r_[first[1:], len(obj.data.points)] - 1,
        )
    for step in range(steps + 1):
        move(step / steps)
        graph = bpy.context.evaluated_depsgraph_get()
        for obj in hairs:
            tri, weight, first, last = bound[obj.name]
            place = np.sum(shown(obj.parent, graph)[tri] * weight, 1)
            points = shown(obj, graph) * 1000
            lean = points[last] - points[first]
            size = np.linalg.norm(lean, axis=1)
            if step == 0:
                still = array(obj.data.position_data, "vector", 3) * 1000
                report[obj.name] = row = {"neutral": np.abs(points - still).max()}
                row |= {"root": 0, "stretch": 0, "pop": np.zeros(len(first))}
                past[obj.name] = size, [lean]
                continue
            row, (rest, line) = report[obj.name], past[obj.name]
            gap = np.linalg.norm(points[first] - place * 1000, axis=1).max()
            row["root"] = max(row["root"], gap)
            row["stretch"] = max(row["stretch"], np.abs(size - rest).max())
            line.append(lean)
            if len(line) == 3:
                jump = np.linalg.norm(line[0] - 2 * line[1] + line[2], axis=1)
                row["pop"] = np.maximum(row["pop"], jump)
                line.pop(0)
    pops = np.concatenate([row.pop("pop") for row in report.values()])
    out = {
        k: float(max(r[k] for r in report.values()))
        for k in ("neutral", "root", "stretch")
    }
    out["pop, 99.9% of hairs"] = float(np.percentile(pops, 99.9))
    out["pop"] = float(pops.max())
    out["popped"] = float((pops > 4).mean())
    return {k: round(v, 5) for k, v in out.items()}
