"""Assemble Luna: one continuous skin, her separate parts and saved views.

`build` writes a draft to .work/luna/Luna.blend and `publish` replaces
Art/Characters/Luna.blend. `render` draws the draft in clay and color, and
`check` tests it. The skin joins `luna_body.body_field` to
`luna_head.head_field`, so there is no seam at the neck. There is no fur yet.
"""

import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import luna
import luna_body
import luna_head
from build_ottie_film import crossings, linear, smin, surface
from luna import ACTOR, MODEL, UNIT, WORK
from ottie_coat import soft
from ottie_groom import normalize

DRAFT = WORK / "Luna.blend"
SKIN = "Luna | continuous coat"
JOIN = 10.0  # Softness of the neck join in front.
NAPE = 26.0  # And where it runs into the back.


# The joined sculpt


def skin_field(p):
    """Signed distance to all of Luna's skin, in units."""
    p = np.asarray(p, float)
    shape = p.shape[:-1]
    p = p.reshape(-1, 3)
    y, z = p[:, 1], p[:, 2]
    d = np.full(len(p), 1e3)
    low = (z < 385) | (y > 60)
    d[low] = luna_body.body_field(p[low])
    high = (z > 255) & (y < 30)
    head = np.full(len(p), 1e3)
    head[high] = luna_head.head_field(p[high])
    d = smin(d, head, JOIN + (NAPE - JOIN) * soft(-120, -80, y) * soft(345, 315, z))
    d[high] = luna_head.crown(p[high], d[high])
    return d.reshape(shape)


def slope(p, h=0.4):
    """Unit normals of the field, and its steepness."""
    g = [skin_field(p + e) - skin_field(p - e) for e in np.eye(3) * h]
    g = np.stack(g, -1) / (2 * h)
    size = np.linalg.norm(g, axis=1, keepdims=True)
    return g / np.maximum(size, 1e-6), np.clip(size, 0.4, 4)


def spaced(knots):
    """Grid positions whose spacing follows (position, step) knots."""
    at, step = np.array(knots, float).T
    dense = np.linspace(at[0], at[-1], 4000)
    count = np.r_[
        0, np.cumsum(np.diff(dense) / np.interp((dense[1:] + dense[:-1]) / 2, at, step))
    ]
    n = int(np.ceil(count[-1] / STRIDE)) * STRIDE
    return np.interp(np.linspace(0, count[-1], n + 1), count, dense)


STRIDE = 4  # Fine cells per block of the first, coarse pass.


def grid(detail=1.0, shift=0.0):
    """Sampling planes: close together at the face and toes, wide elsewhere."""

    def axis(*knots):
        return spaced([(a, step * detail) for a, step in knots])

    half = axis((0, 2.7), (75, 2.7), (140, 3.0), (152, 4.0))
    y = axis((-282, 2.6), (-90, 2.7), (-10, 4.0), (30, 5.3), (75, 3.7), (330, 4.8))
    z = axis((-7, 2.6), (50, 2.6), (105, 5.5), (280, 5.0), (325, 2.6), (525, 2.6))
    return np.concatenate([-half[:0:-1], half]), y + shift, z + 0.7 * shift


def untangle(value):
    """Fill the weakest open corner of any checkered cell wall, which would fold."""
    ring = ((0, 0), (0, 1), (1, 1), (1, 0))
    for _ in range(20):
        turned = 0
        for u, v in ((0, 1), (1, 2), (0, 2)):
            solid = np.moveaxis(value, (u, v), (0, 1)) < 0
            n, m = solid.shape[:2]
            a, b, c, d = [solid[i : n - 1 + i, j : m - 1 + j] for i, j in ring]
            turn = np.zeros((2, 3), int)
            turn[0, u] = turn[1, v] = 1
            for i, j, k in np.argwhere((a == c) & (b == d) & (a != b)):
                spot = np.zeros(3, int)
                spot[u], spot[v], spot[3 - u - v] = i, j, k
                four = [tuple(spot + np.array(q) @ turn) for q in ring]
                value[min((q for q in four if value[q] >= 0), key=value.item)] = -0.1
                turned += 1
        if not turned:
            return


def nets(axes):
    """Surface nets over a stretched grid, sampled only near the surface."""
    shape = np.array([len(a) for a in axes])
    blocks = (shape - 1) // STRIDE
    coarse = [a[::STRIDE] for a in axes]
    f = skin_field(np.stack(np.meshgrid(*coarse, indexing="ij"), axis=-1))
    size = [np.diff(a) for a in coarse]
    span = np.sqrt(
        size[0][:, None, None] ** 2
        + size[1][None, :, None] ** 2
        + size[2][None, None, :] ** 2
    )
    corner = [
        f[i : i + blocks[0], j : j + blocks[1], k : k + blocks[2]]
        for i in (0, 1)
        for j in (0, 1)
        for k in (0, 1)
    ]
    live = np.min(np.abs(corner), axis=0) < 0.8 * span
    want = np.zeros(shape, bool)
    value = np.empty(shape)
    index = [np.minimum(np.arange(n) // STRIDE, b - 1) for n, b in zip(shape, blocks)]
    value[:] = np.sign(corner[0])[np.ix_(*index)] * 1e3
    for block in np.argwhere(live):
        a = block * STRIDE
        want[tuple(slice(i, i + STRIDE + 1) for i in a)] = True
    nodes = np.argwhere(want)
    at = np.column_stack([a[i] for a, i in zip(axes, nodes.T)])
    value[want] = np.concatenate(
        [skin_field(q) for q in np.array_split(at, len(at) // 200000 + 1)]
    )
    untangle(value)
    inside = value < 0

    # One vertex per cell that the surface crosses, at the mean of its crossings.
    cells = shape - 1
    total = np.zeros((*cells, 3))
    count = np.zeros(cells)
    step = [np.diff(a) for a in axes]
    for ax in range(3):
        lo = tuple(slice(None, -1) if i == ax else slice(None) for i in range(3))
        hi = tuple(slice(1, None) if i == ax else slice(None) for i in range(3))
        cut = np.argwhere(inside[lo] != inside[hi])
        a, b = value[lo][tuple(cut.T)], value[hi][tuple(cut.T)]
        point = np.column_stack([axes[i][cut[:, i]] for i in range(3)])
        point[:, ax] += a / (a - b) * step[ax][cut[:, ax]]
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for du in (0, 1):
            for dv in (0, 1):
                q = cut.copy()
                q[:, u] -= du
                q[:, v] -= dv
                np.add.at(total, tuple(q.T), point)
                np.add.at(count, tuple(q.T), 1)
    active = count > 0
    number = np.full(cells, -1)
    number[active] = np.arange(active.sum())
    points = total[active] / count[active][:, None]
    faces = []
    for ax in range(3):
        lo = tuple(slice(None, -1) if i == ax else slice(None) for i in range(3))
        hi = tuple(slice(1, None) if i == ax else slice(None) for i in range(3))
        cut = np.argwhere(inside[lo] != inside[hi])
        u, v = (ax + 1) % 3, (ax + 2) % 3
        quad = []
        for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
            q = cut.copy()
            q[:, u] += du
            q[:, v] += dv
            quad.append(number[tuple(q.T)])
        quad = np.column_stack(quad)
        out = ~inside[lo][tuple(cut.T)]
        quad[out] = quad[out][:, ::-1]
        faces.append(quad)
    return points, np.concatenate(faces)


def edge_use(faces):
    """How many faces share each edge."""
    a = np.sort(np.stack([faces, np.roll(faces, -1, 1)], -1).reshape(-1, 2), axis=1)
    return np.unique(a, axis=0, return_counts=True)[1]


def pieces(count, faces):
    """Label the separate parts of a mesh, one number per vertex."""
    root = np.arange(count)
    a = np.stack([faces, np.roll(faces, -1, 1)], -1).reshape(-1, 2)
    while True:
        low = root.copy()
        np.minimum.at(low, a[:, 0], root[a[:, 1]])
        np.minimum.at(low, a[:, 1], root[a[:, 0]])
        low = low[low]
        if np.array_equal(low, root):
            return root
        root = low


def largest(points, faces):
    """Drop the specks that thin wedges beside the eyes can leave."""
    root = pieces(len(points), faces)
    keep = root == np.bincount(root).argmax()
    number = np.cumsum(keep) - 1
    return points[keep], number[faces[keep[faces[:, 0]]]]


def settle(points, faces):
    """Slide vertices to even quads while holding them on the exact field."""
    start = np.concatenate([faces.T.ravel()] * 2)
    end = np.concatenate([np.roll(faces, k, 1).T.ravel() for k in (-1, 1)])
    count = np.bincount(start, minlength=len(points))[:, None]
    for step in range(14):
        n, steep = slope(points)
        if step > 1:
            total = np.column_stack(
                [np.bincount(start, q[end], len(points)) for q in points.T]
            )
            move = total / count - points
            points = points + 0.55 * (move - np.sum(move * n, 1, keepdims=True) * n)
        for _ in range(2):
            fall = skin_field(points)[:, None] / steep
            points = points - np.clip(fall, -1.5, 1.5) * n
    for _ in range(4):
        n, steep = slope(points)
        points = points - skin_field(points)[:, None] / steep * n
    return points


def sculpt(detail=1.0):
    """The joined skin as points and quads. Nudges the grid until it is clean."""
    for shift in np.linspace(0, 1.5, 11):
        points, faces = nets(grid(detail, shift))
        if set(edge_use(faces)) == {2}:
            points, faces = largest(points, faces)
            return settle(points, faces), faces
    raise RuntimeError("No watertight sampling for the skin")


# Mesh, attributes and color


def tone(p):
    """Interim linear skin color, close to the approved blue-black."""
    body = np.tile(linear("2a2a44"), (len(p), 1))
    head = luna_head.tone(p)
    blend = soft(285, 330, p[:, 2]) * soft(20, -20, p[:, 1])
    return body + (head - body) * blend[:, None]


def region(p):
    """Body zones 0 to 6 below the jaw and head zones 10 to 14 above it."""
    body, head = luna_body.region(p), luna_head.region(p)
    above = np.abs(luna_head.head_field(p)) < np.abs(luna_body.body_field(p))
    return np.where(above & (p[:, 2] > 300) & (p[:, 1] < 20), head, body)


def flow(p, n):
    """Fur direction over the whole skin, eased through the neck."""
    body, head = luna_body.comb(p, n), luna_head.comb(p, n)
    blend = soft(312, 338, p[:, 2]) * soft(30, 0, p[:, 1])
    v = body + (head - body) * blend[:, None]
    return normalize(v - np.sum(v * n, axis=1, keepdims=True) * n)


def attribute(data, name, kind, values, field):
    layer = data.attributes.new(name, kind, "POINT")
    layer.data.foreach_set(field, np.ravel(values))


def skin(detail=1.0):
    points, faces = sculpt(detail)
    normal = slope(points)[0]
    data = bpy.data.meshes.new(SKIN)
    data.from_pydata((points / UNIT).tolist(), [], faces.tolist())
    data.materials.append(
        surface("Velvet | interim coat", Roughness=0.85, Specular_IOR_Level=0.2)
    )
    data.shade_smooth()
    labels = region(points)
    attribute(data, "Region", "INT", labels.astype(np.int32), "value")
    attribute(data, "Field normal", "FLOAT_VECTOR", normal.astype(np.float32), "vector")
    attribute(
        data, "Comb", "FLOAT_VECTOR", flow(points, normal).astype(np.float32), "vector"
    )
    shade = np.column_stack((tone(points), np.ones(len(points)))).astype(np.float32)
    layer = data.color_attributes.new("Shade", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", shade.ravel())
    obj = bpy.data.objects.new(SKIN, data)
    bpy.data.collections["Coat and paws"].objects.link(obj)
    unwrap(obj, points, faces, labels)
    return obj


# Texture map

CHART_AXES = normalize(
    np.array(
        [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float
    )
)


def charts(points, faces, labels):
    """Split the skin into broad patches that each face roughly one way."""
    quad = points[faces]
    normal = np.cross(quad[:, 2] - quad[:, 0], quad[:, 3] - quad[:, 1])
    normal = normalize(normal)
    a = np.sort(np.stack([faces, np.roll(faces, -1, 1)], -1).reshape(-1, 2), axis=1)
    order = np.lexsort(a.T)
    pairs = np.repeat(np.arange(len(faces)), 4)[order].reshape(-1, 2)
    first, last = np.concatenate([pairs, pairs[:, ::-1]]).T

    def spread(v):
        return np.column_stack([np.bincount(last, q[first], len(faces)) for q in v.T])

    # Ignore folds and grooves by smoothing the directions first.
    for _ in range(40):
        normal = normalize(normal + spread(normal))
    face_zone = labels[faces[:, 0]]
    zone = np.searchsorted([1, 2, 4, 6, 7], face_zone, side="right")
    kind = zone * 6 + np.argmax(normal @ CHART_AXES.T, axis=1)
    total = kind.max() + 1
    for _ in range(12):  # Straighten the borders.
        vote = np.zeros((len(faces), total))
        np.add.at(vote, (last, kind[first]), 1)
        vote[np.arange(len(faces)), kind] += 1.5
        kind = vote.argmax(1)
    for _ in range(60):  # Fold small scraps into a neighbor.
        island = np.arange(len(faces))
        same = kind[first] == kind[last]
        while True:
            low = island.copy()
            np.minimum.at(low, last[same], island[first[same]])
            low = low[low]
            if np.array_equal(low, island):
                break
            island = low
        ids, count = np.unique(island, return_counts=True)
        small = ids[count < 160]
        if not len(small):
            break
        scrap = island == small[np.argmin(count[count < 160])]
        edge = scrap[last] & ~scrap[first]
        kind[scrap] = np.bincount(kind[first[edge]]).argmax()
    cut = island[pairs[:, 0]] != island[pairs[:, 1]]
    return a[order][::2][cut], len(ids)


def unwrap(obj, points, faces, labels):
    """Lay the skin out flat with no overlaps, for paint and for hair roots."""
    seams, count = charts(points, faces, labels)
    data = obj.data
    data.uv_layers.new(name="UVMap")
    ends = np.empty(len(data.edges) * 2, np.int32)
    data.edges.foreach_get("vertices", ends)
    ends = np.sort(ends.reshape(-1, 2), axis=1) @ [len(points), 1]
    data.edges.foreach_set("use_seam", np.isin(ends, seams @ [len(points), 1]))
    view = bpy.context.view_layer
    view.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", fill_holes=False, margin=0.001)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)
    print("Texture map in", count, "patches")


def build(dest, detail=1.0):
    luna.start()
    obj = skin(detail)
    luna_body.parts("Coat and paws")
    luna_head.parts("Face", "Eyes")
    scene = bpy.context.scene
    scene["Version"] = "Sculpt | joined skin and parts, no fur"
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    print(SKIN, len(obj.data.vertices), "vertices")
    return obj


# Views and checks

VIEWS = {
    "Portrait": "Portrait",
    "Front": "Front",
    "Profile": "Profile",
    "Rear": "Rear",
    "Chase": "Chase",
    "Three quarter": "Three quarter",
    "Face detail": "Face detail",
    "Paw": "Study paw",
    "Sole": "Study sole",
    "Neck": "Study neck",
    "Back": "Study back",
}


def clay():
    """A plain mid-grey over everything, which shows form a dark coat hides."""
    mat = bpy.data.materials.new("Clay")
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0.30, 0.29, 0.28, 1)
    shader.inputs["Roughness"].default_value = 0.6
    return mat


def render(names, size=1200, samples=48):
    """Clay and color versions of the named views, in .work/luna/sculpt."""
    layer = bpy.context.view_layer
    glass = [o for o in bpy.data.objects if o.name.startswith(("Cornea", "Catchl"))]
    cameras = [VIEWS.get(n, n) for n in names or VIEWS]
    for label, mat in (("Color ", None), ("Clay ", clay())):
        layer.material_override = mat
        for obj in glass:
            obj.hide_render = mat is not None
        luna.render(cameras, "sculpt", size, samples, label)


def points_of(obj):
    graph = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(graph)
    data = ev.to_mesh()
    co = np.empty(len(data.vertices) * 3, np.float32)
    data.vertices.foreach_get("co", co)
    faces = [tuple(p.vertices) for p in data.polygons]
    ev.to_mesh_clear()
    m = np.array(obj.matrix_world)
    return (co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) * UNIT, faces


def tree_of(obj):
    points, faces = points_of(obj)
    return BVHTree.FromPolygons((points / UNIT).tolist(), faces)


def overlap(uv, size=4096):
    """Share of the filled texture that more than one triangle claims."""
    cover = np.zeros((size, size), np.uint8)
    for a, b, c in uv * size:
        low = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), 0)
        high = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
        x, y = np.meshgrid(
            np.arange(low[0], high[0]) + 0.5, np.arange(low[1], high[1]) + 0.5
        )

        def side(p, q, x=x, y=y):
            return (q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0])

        s = np.stack([side(a, b), side(b, c), side(c, a)])
        inside = np.all(s > 1e-3, axis=0) | np.all(s < -1e-3, axis=0)
        cover[low[1] : high[1], low[0] : high[0]][
            inside[: size - low[1], : size - low[0]]
        ] += 1
    return (cover > 1).sum() / (cover > 0).sum(), (cover > 0).mean()


def grown(amount=4.0):
    """Likeness with the skin swollen by the depth of the coat to come."""
    data = bpy.data.objects[SKIN].data
    co = np.empty(len(data.vertices) * 3, np.float32)
    data.vertices.foreach_get("co", co)
    n = np.empty(len(co), np.float32)
    data.attributes["Field normal"].data.foreach_get("vector", n)
    depth = amount * (0.6 + 0.4 * soft(45, 75, co[2::3] * UNIT)) / UNIT
    data.vertices.foreach_set("co", co + n * np.repeat(depth, 3))
    data.update()
    scores = luna.likeness("sculpt/likeness-fur")
    data.vertices.foreach_set("co", co)
    data.update()
    return scores


def centered(folder, view):
    """Likeness after sliding the sheet's drawing sideways to match, up to 8 px.

    The sheet's front view stands about 5 px off the center set in luna.py.
    """
    image = bpy.data.images.load(str(WORK / folder / f"{view}.png"))
    rgb = luna.pixels(image)[..., :3]
    bpy.data.images.remove(image)
    red, blue = rgb[..., 0] > rgb[..., 2] + 0.3, rgb[..., 2] > rgb[..., 0] + 0.3
    both = ~red & ~blue & (rgb[..., 0] < 0.9)
    want, mine = both | red, both | blue
    slid = [np.roll(want, k, 1) for k in range(-8, 9)]
    return max((mine & q).sum() / (mine | q).sum() for q in slid)


def blink(side):
    """Shut one eye on paper. Counts rays from its center that miss both lids.

    Also returns the least and greatest height of the lids over the cornea,
    measured where the eye would otherwise show.
    """
    flip = np.array([1 if side == "L" else -1, 1, 1])
    lids = []
    for name, upper in (("Upper lid", True), ("Lower lid", False)):
        points, faces = points_of(bpy.data.objects[f"{name}.{side}"])
        shut = luna_head.close_lids(points * flip, 1.0, upper)
        lids.append(BVHTree.FromPolygons((shut / UNIT).tolist(), faces))
    shell = points_of(bpy.data.objects[f"Cornea.{side}"])[0] * flip
    q = shell[luna_head.past_lids(shell) < 0.5]
    # A finer fan over the same opening finds slits between the shell's points.
    fan = np.stack(np.meshgrid(np.linspace(-1, 1, 161), np.linspace(-1, 1, 321)), -1)
    fan = luna_head.eye_points(*fan.reshape(-1, 2).T, 1.0)
    fan = fan[luna_head.past_lids(fan) < 0.5]
    axis, center = luna_head.gaze_axis(), luna_head.EYE_CENTER
    bare, gaps = 0, []
    for ray in normalize(np.concatenate([q, fan]) - center):
        start = Vector(center / UNIT)
        hits = [t.ray_cast(start, Vector(ray))[3] for t in lids]
        hits = [h * UNIT for h in hits if h is not None]
        bare += not hits
        if hits:
            gaps.append(min(hits) - luna_head.dome(np.arccos(ray @ axis)))
    return bare, min(gaps), max(gaps)


def check():
    """Test the draft and print what was measured."""
    failed = []

    def expect(ok, text):
        print("ok  " if ok else "FAIL", text)
        if not ok:
            failed.append(text)

    objects = bpy.data.objects
    skin = objects[SKIN]
    points, faces = points_of(skin)
    quads = np.array(faces)
    use = edge_use(quads)
    expect(
        set(use) == {2},
        f"Skin is closed: {len(points):,} vertices, {len(quads):,} quads",
    )
    expect(np.ptp(pieces(len(points), quads)) == 0, "Skin is one piece")
    a, b, c, d = np.moveaxis(points[quads], 1, 0)
    volume = np.einsum("ij,ij->", a, np.cross(b, c) + np.cross(c, d)) / 6
    expect(volume > 0, f"Skin faces outward, volume {volume / 1e6:.2f} million units")
    expect(not crossings(points, faces), "Skin does not cross itself")
    off = np.abs(skin_field(points))
    far = np.count_nonzero(off > 0.05)
    expect(
        np.percentile(off, 99.9) < 0.05 and off.max() < 1,
        f"Skin lies on the field: worst {off.max():.3f} units, {far} vertices past 0.05",
    )

    # A quad that leans away from the field would send its hairs the wrong way.
    middle = points[quads].mean(axis=1)
    lean = np.sum(normalize(np.cross(c - a, d - b)) * slope(middle)[0], axis=1)
    lean = np.degrees(np.arccos(np.clip(lean, -1, 1)))
    left = middle * np.where(middle[:, :1] < 0, -1, 1) ** [1, 0, 0]
    # The cut edge of the lids is sharp, but the dark rim covers it.
    _, across, up = luna_head.eye_angles(left)
    bald = luna_head.past_lids(left) < luna_head.rim_width(across, up)
    bald &= np.linalg.norm(left - luna_head.EYE_CENTER, axis=1) < 60
    head = (middle[:, 2] > 300) & (middle[:, 1] < 20) & ~bald
    expect(
        lean[head].max() < 25,
        f"Head quads follow the field: worst {lean[head].max():.1f} degrees, "
        f"{np.count_nonzero(lean[head] > 25)} of {head.sum():,} past 25",
    )

    lowest = {}
    for obj in objects:
        if obj.type == "MESH" and ACTOR in [c.name for c in parents(obj)]:
            lowest[obj.name] = points_of(obj)[0][:, 2].min() / UNIT * 1000
    pads = [v for k, v in lowest.items() if k.startswith("Pad")]
    expect(
        max(map(abs, pads)) < 0.1, f"Pads rest at {min(pads):.3f} to {max(pads):.3f} mm"
    )
    floor = min(lowest, key=lowest.get)
    expect(lowest[floor] > -0.1, f"Lowest point {lowest[floor]:.3f} mm, {floor}")
    print("     Skin clears the floor by", round(lowest[SKIN], 2), "mm on her pads")

    flip = np.array([-1, 1, 1])
    plain = np.ones(len(points), bool)
    for q in (points, points * flip):
        base = np.full(len(q), 50.0)
        near = q[:, 2] > 255
        base[near] = luna_head.head_field(q[near])
        plain &= np.abs(luna_head.crown(q, base) - base) < 1e-9
    gap = np.abs(skin_field(points[plain]) - skin_field(points[plain] * flip)).max()
    expect(
        gap < 1e-6,
        f"Skin field mirrors exactly at {plain.mean():.0%} of vertices, "
        f"all outside the crown locks: {gap:.1e} units",
    )
    worst = 0
    for obj in objects:
        twin = objects.get(obj.name[:-1] + "R") if obj.name.endswith("L") else None
        if obj.type == "MESH" and twin:
            worst = max(
                worst, np.abs(points_of(obj)[0] * flip - points_of(twin)[0]).max()
            )
    expect(worst < 0.01, f"Paired parts mirror within {worst:.4f} units")

    for side in ("L", "R"):
        cornea = objects[f"Cornea.{side}"]
        shell, tree = points_of(cornea)[0], tree_of(cornea)
        gaps = {}
        for name in ("Upper lid", "Lower lid", "Lid rim"):
            other = tree_of(objects[f"{name}.{side}"])
            expect(not tree.overlap(other), f"Cornea.{side} clears {name}")
            gaps[name] = min(other.find_nearest(Vector(p / UNIT))[3] for p in shell)
        for name in ("Iris", "Sclera"):
            hit = tree.overlap(tree_of(objects[f"{name}.{side}"]))
            expect(not hit, f"{name}.{side} stays inside the cornea")
        q = shell * [np.sign(shell[:, 0].mean()), 1, 1]
        past = luna_head.past_lids(q)
        open_eye = past < -0.3
        clear = skin_field(q[open_eye]).min()
        expect(
            clear > 0, f"Eye.{side} is bare inside the lids, skin {clear:.1f} units off"
        )
        _, across, up = luna_head.eye_angles(q)
        covered = past > luna_head.rim_width(across, up) - 0.3
        deep = skin_field(q[covered]).max()
        expect(
            deep < 0,
            f"Eye.{side} shows no gap past the rim, skin {-deep:.1f} units over it",
        )
        print(
            "     Cornea to lids in mm:",
            {k: round(v * 1000, 2) for k, v in gaps.items()},
        )

    for side in ("L", "R"):
        bare, near, far = blink(side)
        expect(
            bare == 0 and near > 0,
            f"Eye.{side} shuts fully: {bare} of its rays escape, "
            f"lids {near:.2f} to {far:.2f} units over the cornea",
        )

    data = skin.data
    uv = np.empty(len(data.loops) * 2, np.float32)
    data.uv_layers["UVMap"].uv.foreach_get("vector", uv)
    uv = uv.reshape(-1, 4, 2)
    expect(uv.min() >= 0 and uv.max() <= 1, f"UVs run {uv.min():.3f} to {uv.max():.3f}")
    double, filled = overlap(np.concatenate([uv[:, [0, 1, 2]], uv[:, [0, 2, 3]]]))
    expect(double < 1e-4, f"UV overlap {double:.5%} of the map, {filled:.0%} filled")

    scores = luna.likeness("sculpt/likeness")
    even = {k: centered("sculpt/likeness", k) for k in scores}
    coat = grown()
    for view in scores:
        print(
            f"     {view}: skin {scores[view]:.3f}, centered {even[view]:.3f}, "
            f"with coat depth {coat[view]:.3f}, "
            f"centered {centered('sculpt/likeness-fur', view):.3f}"
        )
    digest = hashlib.sha256(np.round(points, 3).tobytes()).hexdigest()[:16]
    print("Skin geometry", digest)
    if failed:
        raise SystemExit("FAILED\n" + "\n".join(failed))
    print("PASS")


def parents(obj):
    """Every collection above an object."""
    above = list(obj.users_collection)
    for group in bpy.data.collections:
        if any(group.children.get(c.name) for c in above) and group not in above:
            above.append(group)
    return above


if __name__ == "__main__":
    command, *names = sys.argv[sys.argv.index("--") + 1 :]
    if command in ("build", "publish"):
        build(MODEL if command == "publish" else DRAFT)
    elif command in ("render", "check"):
        bpy.ops.wm.open_mainfile(filepath=str(DRAFT))
        render(names) if command == "render" else check()
    else:
        raise SystemExit("Use build, publish, check, or render NAMES...")
