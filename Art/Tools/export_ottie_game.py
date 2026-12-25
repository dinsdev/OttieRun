"""Repack the approved iPhone Ottie for Unity, with his clips cut for the game.

    blender --factory-startup -b Art/Characters/Ottie-Film-Animation.blend \
        --python-exit-code 1 -P Art/Tools/export_ottie_game.py [-- motion]

After the dashes `motion` writes only the clips of `ottie_belly.py`, behind the ones that are there. Every
old frame stays as it is. The rest needs `export_ottie_phone.py` first, and the belly again afterwards. The meshes, hairs, poses and iris are the ones Din
approved on the phone. The coat is painted here from every film hair, because the
phone's color for each vertex was too coarse to show how it is combed. The open file is
only read, for those hairs and for the rest pose of each joint.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ottie_belly
from build_ottie_tag import TAP
from build_ottie_tag import ground as braking
from coat_paint import lit, paint, pieces, smoothed, worth
from export_ottie_phone import (
    MORPH,
    PAWS,
    SKIN,
    array,
    bake,
    deform,
    flat_material,
    paw_color,
    strands,
)
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.noise import noise
from ottie_groom import normalize
from ottie_poses import test_pose
from ottie_rig import RIG

ROOT = Path(__file__).resolve().parents[2]
PHONE = ROOT / ".work/phone/assets"
OUT = ROOT / "Game/Assets/Characters/Ottie"
MAGIC = 0x3152544F
# First and last frame on the reel, and the frame that closes the clip.
CLIPS = {
    "Idle": (25, 288, 25),
    "Ready": (289, 504, 25),
    "Run": (1, 24, 1),
    "Dodge left": (524, 559, 19),
    "Dodge right": (584, 619, 7),
    "Jump": (645, 702, 703),
    "Landing": (703, 726, 1),
    "Slide": (752, 823, 1),
    "Trip": (849, 920, 1),
    "Tag": (946, 1107, 1107),
}
LOOPS = "Idle", "Run"
# The share of the phone's hairs to draw, and their width beside the phone's.
DRAWN = {"hero": (0.5, 1.0), "game": (0.5, 1.0)}
PAINT = {"hero": 2048, "game": 1024}  # Pixels across the painted coat
# How his pigment looks as a deep coat, fitted to the film's stops and studio pictures.
# The gain keeps cream inside the picture's range, and CoatLight.cs undoes it.
LOOK = (
    ((1.323, 0.034, -0.571), (0.545, 0.747, -0.488), (0.211, 0.576, -0.121)),
    (1 / 3.52, 1 / 2.16, 1 / 1.53),
)
# The film's pale fur is less yellow at his nape and under the back of his head.
PALE = {"Head | face and nape": (0.70, 0.66, 0.70), "": (0.76, 0.96, 1.25)}
BODY = "Ottie | continuous coat"
HEAD = "Head | face and nape"
CREAM = 1.0, 1.12, 1.4  # The lowest edge under his head is cream again
FACE = 1.35, 1.6, 1.8  # And his cheeks and belly are paler than the deep coat makes them
VIEW = np.array((0, -0.92, -0.39))  # How the chase camera looks at the back of his neck
# Bare skin has no deep coat, so it takes off the coat's light and keeps the painted parts' own.
LEATHER = 0.68, 1.1, 2.0


def phone_rows(names, shapes):
    """The baked reel, one row a frame."""
    rows = np.fromfile(PHONE / "poses.bin", "<f4").reshape(1107, -1)
    assert rows.shape[1] == len(names) * 8 + len(shapes) + 1
    return rows


def cut(rows, bones):
    """Copy each clip out of the reel, with its closing key and its way over the ground."""
    made, clips = [], []
    for name, (first, last, close) in CLIPS.items():
        frames = [*range(first, last + 1), close]
        clip = np.zeros((len(frames), rows.shape[1] + 3), np.float32)
        clip[:, : rows.shape[1] - 1] = rows[np.array(frames) - 1, :-1]
        for i in range(1, len(clip)):
            # A quaternion and its negative are the same turn. Blending needs one sign.
            now = clip[i, : bones * 8].reshape(bones, 8)
            was = clip[i - 1, : bones * 8].reshape(bones, 8)
            flip = np.sum(now[:, :4] * was[:, :4], axis=1) < 0
            now[flip, :4] *= -1
        step = np.arange(len(clip))
        if name == "Tag":
            clip[:, -1] = [braking(f)[0] for f in step]
            assert first == TAP
        elif name not in ("Idle", "Ready"):
            clip[:, -1] = step * 8 / 60
        clips.append(
            {
                "name": name,
                "start": sum(len(m) for m in made),
                "frames": len(clip) - 1,
                "loop": name in LOOPS,
            }
        )
        made.append(clip)
    return np.concatenate(made), clips


def read(level):
    """One phone mesh as four parts of vertices, indices, skins and offsets."""
    data = (PHONE / f"{level}.bin").read_bytes()
    counts = np.frombuffer(data, "<u4", 12)
    at, parts = 48, []

    def take(kind, count):
        nonlocal at
        found = np.frombuffer(data, kind, count, at)
        at += found.nbytes
        return found

    for i in range(4):
        rows, wide = int(counts[i * 2]), 20 if i == 3 else 16
        vertices = take("<f4", rows * wide).reshape(rows, wide)
        indices = take("<u4", int(counts[i * 2 + 1]))
        parts.append(
            (vertices, indices, take(SKIN, rows), take(MORPH, int(counts[8 + i])))
        )
    assert at == len(data)
    return parts


def shown(name, root, tint):
    """The color of a hair as the camera sees it in the deep coat.

    Most of a hair's own color is lost among its neighbors.
    """
    color = lit(0.4 * tint + 0.6 * tint[nearest(root, root, 10)].mean(axis=1), *LOOK)
    pale, behind = np.clip((tint[:, 1] - 0.12) / 0.1, 0, 1), np.clip(root[:, 1] / 0.04, 0, 1)
    nape = np.array(PALE.get(name, PALE[""]))
    if name in PALE:
        edge = np.clip((tint[:, 1] - 0.20) / 0.10, 0, 1)[:, None]
        nape = nape + (np.array(CREAM) - nape) * edge
    look = np.array(FACE) + (nape - FACE) * behind[:, None]
    color = color * (1 + pale[:, None] * (look - 1))
    if name.startswith("Film foot"):
        # The fur at the top of a foot is as dark as the leg it comes out of.
        t = np.clip((root[:, 2] - 0.04) / 0.05, 0, 1)[:, None]
        color = color * (1 + (np.array((0.62, 0.55, 0.50)) - 1) * t)
    return color * relief(root, behind, pale) if name == BODY or name.startswith("Bib") else color


def relief(root, behind, pale):
    """The broad light and dark of the film's back, which its deep coat makes and the light
    mesh cannot: hollows beside the spine, a redder ridge down to the tail, soft tufts,
    and a bib that glows below his head and ends in brown strands."""
    x, y, z = root.T
    back = behind * np.clip((0.30 - y) / 0.08, 0, 1)
    ridge = np.exp(-((x / 0.06) ** 2)) * np.clip((0.56 - z) / 0.12, 0, 1)
    # The hollows start wide under the shoulders and close in on the tail.
    apart = 0.05 + 0.25 * np.clip(z - 0.32, 0, 0.3)
    hollow = np.exp(-(((np.abs(x) - apart) / 0.045) ** 2)) * np.clip((0.62 - z) / 0.06, 0, 1)
    # Longer along the comb, which runs down his back.
    tuft = np.array([noise((a * 26, b * 26, c * 11)) for a, b, c in root.tolist()])
    light = np.exp(back * (0.32 * ridge - 0.28 * hollow + 0.20 * tuft))[:, None]
    hue = np.array((1.0, 0.95, 0.88)) + ridge[:, None] * (0.05, -0.01, 0.06)
    hue = 1 + (hue - 1) * (back * (1 - pale))[:, None]
    strand = np.array([noise((a * 160, b * 160, c * 20)) for a, b, c in root.tolist()])
    bib = np.clip((z - 0.592) / 0.05 + 1.6 * strand, 0, 1)[:, None]
    brown = 1 + (np.array((0.60, 0.47, 0.36)) - 1) * (1 - bib) * (back * pale)[:, None]
    # It starts dim under his head and is brightest a little below, so the two melt together.
    glow = np.exp(-(((z - 0.612) / 0.022) ** 2))[:, None]
    glow = glow - 1.4 * np.clip((z - 0.628) / 0.03, 0, 1)[:, None]
    glow = 1 + ((1.04, 1.14, 1.06) * (1 + 0.22 * glow) - 1) * (back * pale)[:, None]
    return light * hue * brown * glow


def tuck(v, host):
    """Pull his neck in under the back of his head, once it is painted. The two lay along the
    same line of sight from the chase camera, which cut a jagged edge between them."""
    neck = (host == BODY) | np.char.startswith(host, "Bib")
    # His shoulders keep their shape, since Luna's paw lands on them.
    t = np.clip((v[:, 2] - 0.625) / 0.03, 0, 1) * np.clip((v[:, 1] - 0.04) / 0.05, 0, 1)
    v[:, :2] *= 1 - (0.10 * t * t * (3 - 2 * t) * neck)[:, None]


def hang(v, skins, spare, fur, host, hairs):
    """Hang the hairs no one sees under his head over the edge of it, onto his bib. Each lies
    on what the chase camera sees there, and takes its color from below its middle."""
    v, skins = v.copy(), skins.copy()
    co, tris = fur[0][:, :3], fur[1].reshape(-1, 3)
    trees = []
    for part in (host == HEAD, (host == BODY) | np.char.startswith(host, "Bib")):
        trees.append(BVHTree.FromPolygons(co.tolist(), tris[part[tris[:, 0]]].tolist(), all_triangles=True))
    up = np.array((0, VIEW[2], -VIEW[1]))

    def seen(x, high):
        """What the camera sees at a height across its view: a point, and whether it is his head."""
        start = up * high + (x, 0, 0) - VIEW * 3
        hits = [tree.ray_cast(start.tolist(), VIEW.tolist()) for tree in trees]
        far = [9 if h[0] is None else h[3] for h in hits]
        return start + VIEW * min(far), far[0] < far[1]

    edges = np.linspace(-0.15, 0.15, 61)
    steps = np.arange(0.45, 0.75, 0.001)
    edge = np.array([next(h for h in steps if seen(x, h)[1]) for x in edges])
    rng = np.random.default_rng(3)
    roots, tint = (np.concatenate([h[k] for h in hairs.values()]) for k in (0, 2))
    grown = np.flatnonzero(~spare)
    lines = []
    for i in np.flatnonzero(spare):
        x = rng.uniform(-0.145, 0.145)
        top = np.interp(x, edges, edge) + rng.uniform(0.001, 0.014)
        long, lean = rng.uniform(0.018, 0.040), rng.normal(0, 0.004) + 0.03 * x
        for k, at in enumerate((0, 4, 8)):
            spot, _ = seen(x + lean * k / 2, top - long * k / 2)
            v[i, at : at + 3] = spot - VIEW * (0.001 + 0.002 * k)
        lines.append(v[i, 4:7])
    mine = np.flatnonzero(spare)
    v[mine, 16:19] = tint[nearest(roots[:, 0], np.array(lines), 40)].mean(axis=1)
    near = nearest(v[grown, :3], v[mine, :3], 1)[:, 0]
    skins[mine] = skins[grown[near]]
    # They face the camera like the coat below them.
    out = v[mine, :3] * (1, 1, 0)
    v[mine, 12:15] = normalize(normalize(out) - (0, 0, 0.3))
    v[mine, 7] = 0.65
    v[mine, 11] = rng.uniform(0.92, 1.08, len(mine))
    v[mine, 3] = 0.0022
    return v, skins


def rim(skins, names):
    """How much of the rim light each point keeps. His tail points at the camera at times, and a
    bright edge would draw a ring around it."""
    tail = np.array([n.startswith("DEF-Tail") and n != "DEF-Tail 01" for n in names])
    return 1 - 0.65 * np.sum(tail[skins["bones"]] * (skins["weights"] / 65535), axis=1)


def film_hairs():
    """Every hair of the film coat by the part it grows on: line, way out and color."""
    found = {}
    for obj in bpy.data.collections["Groom"].all_objects:
        if obj.name == "Whiskers" or obj.data.materials[0].name == "Guard hair":
            continue
        host = obj.parent
        points, up, tint = strands(obj)
        if host.name in PAWS:
            shade = host.data.color_attributes.get("Shade")
            skin = array(shade.data, "color", 4)[:, :3] if shade else None
            skin = flat_material(host)[0] if skin is None else skin.mean(axis=0)
            tint = paw_color(host.name, points[:, 0], tint, skin)
        found.setdefault(host.name, []).append((points, up, tint))
    found = {k: [np.concatenate(x) for x in zip(*v)] for k, v in found.items()}
    return {
        k: (line, up, shown(k, line[:, 0], tint)) for k, (line, up, tint) in found.items()
    }


def nearest(points, spots, count):
    tree = KDTree(len(points))
    for i, p in enumerate(points.tolist()):
        tree.insert(p, i)
    tree.balance()
    return np.array([[h[1] for h in tree.find_n(p, count)] for p in spots.tolist()])


def under_leg(height, top):
    """Shade for the top of a foot. It lies under the leg, but its bake saw the foot alone."""
    return 1 - 0.8 * np.clip((height - top) / 0.05 + 1, 0, 1)


def nape(at, shade):
    """Shade where his head rests on his neck. The two were baked touching, but the film's
    fur flows from one into the other with no dark line between."""
    y, z = at[:, 1], at[:, 2]
    meet = np.clip((z - 0.58) / 0.05, 0, 1) * np.clip((0.76 - z) / 0.05, 0, 1)
    return np.maximum(shade, 0.65 * meet * np.clip(y / 0.04, 0, 1))


def owners(part, hairs):
    """The name of the part each point of the coat belongs to."""
    piece = pieces(len(part[0]), part[1].reshape(-1, 3).astype(int))
    # Each part is one piece, in the order the phone's meshes were joined.
    names = [o.name for o in bpy.data.collections["Ottie"].all_objects if o.name in hairs]
    assert len(names) == piece.max() + 1, "A part of the coat has come apart"
    return np.array(names)[piece]


def coat(part, full, host, hairs, size, path):
    """Give the fur its painting, even shade and the fuller mesh's roundness."""
    v, t, skin, morphs = part
    v, t = v.copy(), t.reshape(-1, 3).astype(int)
    # Light passes through fur, so no fold of it goes black.
    v[:, 7] = nape(v, 0.12 + 0.88 * smoothed(v[:, 7], t, 6))
    if len(full) > len(v):
        # Thinned out triangles tilt their normals, which lit the back in patches.
        near = nearest(full[:, :3], v[:, :3], 6)
        same = np.einsum("ijk,ik->ij", full[near, 4:7], v[:, 4:7]) > 0.5
        smooth = np.einsum("ij,ijk->ik", same, full[near, 4:7])
        v[:, 4:7] = np.where(same.any(axis=1)[:, None], normalize(smooth), v[:, 4:7])
    room = worth(v[:, 7], v[:, 4:7], len(full) > len(v))
    parts, order = [], []
    for name in dict.fromkeys(host.tolist()):
        mine = np.flatnonzero(host == name)
        local = np.full(len(v), -1)
        local[mine] = np.arange(len(mine))
        faces = local[t[host[t[:, 0]] == name]]
        if name == BODY:
            # The ends of his legs were baked inside his feet, and show when he runs.
            ends = 0.75 * np.clip((0.17 - v[mine, 2]) / 0.04, 0, 1)
            v[mine, 7] = np.maximum(v[mine, 7], ends)
            # They reach down to the sole, and poked through it as the foot bent.
            v[mine, 2] = np.maximum(v[mine, 2], 0.035)
        bare = v[mine, 8:11] * LEATHER
        parts.append((v[mine, :3], v[mine, 4:7], faces, room[mine], hairs[name], bare))
        order.append(mine)
        if name.startswith("Film foot"):
            v[mine, 7] *= under_leg(v[mine, 2], v[mine, 2].max())
            # The pads buried some points of the bare sole, and their shade bled around them.
            sole = v[mine, 6] < -0.5
            v[mine, 7] = np.where(sole, np.maximum(v[mine, 7], 0.7), v[mine, 7])
    src, tris, uv = paint(parts, size, path)
    src = np.concatenate(order)[src]
    v = v[src]
    v[:, 8:10] = uv
    return (v, tris.ravel(), skin[src], morphs), host[src]


def write(level, name, hairs, names):
    parts = read(level)
    full = parts[0][0] if level == "hero" else read("hero")[0][0]
    host = owners(parts[0], hairs)
    fur, host = coat(parts[0], full, host, hairs, PAINT[level], OUT / f"Ottie-{name}-coat.png")
    fur[0][:, 11] = rim(fur[2], names)
    if level == "game":
        tuck(fur[0], host)
    parts[0] = fur
    v, _, skins, morphs = parts[3]
    share, wide = DRAWN[level]
    keep = int(len(v) * share)
    v = v.copy()
    v[:, 3] *= wide
    if level == "game":
        v[:, 11] = 1 + (v[:, 11] - 1) * 0.4  # A pixel each, so strong tones would sparkle
    # The color of the film hairs around each one, so none stands out as wire.
    roots, tint = (np.concatenate([h[k] for h in hairs.values()]) for k in (0, 2))
    near = nearest(roots[:, 0], v[:keep, :3], 8)
    grown = np.repeat(list(hairs), [len(h[0]) for h in hairs.values()])[near[:, 0]]
    for foot in ("Film foot.L", "Film foot.R"):
        mine = np.flatnonzero(grown == foot)
        v[mine, 7] *= under_leg(v[mine, 2], hairs[foot][0][:, 0, 2].max())
    v[:, 7] = nape(v, 0.12 + 0.88 * v[:, 7])
    # Pale ones stand out most, so from afar they are finer and closer to the coat.
    pale = np.clip(tint[near].mean(axis=1)[:, 2] / 0.11, 0, 1) if level == "game" else 0
    v[:keep, 3] *= 1 - 0.4 * pale
    own = (0.35 * (1 - 0.7 * pale) * np.ones(keep))[:, None]
    v[:keep, 16:19] = own * tint[near[:, 0]] + (1 - own) * tint[near].mean(axis=1)
    v, skins = v[:keep], skins[:keep]
    v[:, 15] = 1 - rim(skins, names)
    if level == "game":
        under = (v[:, 14] < -0.4) & (v[:, 1] > 0) & (v[:, 2] > 0.6)
        v, skins = hang(v, skins, under, fur, host, hairs)
    used = skins["morphs"]
    last = int((used // 32 + used % 32).max())
    # The offsets are stored in the order of the hairs, so the unused ones are at the end.
    parts[3] = (v, np.zeros(0, "<u4"), skins, morphs[: max(1, last)])
    head = np.zeros(16, "<u4")
    head[:2] = MAGIC, 4
    head[2:10] = [n for p in parts for n in (len(p[0]), len(p[1]))]
    head[10:14] = [len(p[3]) for p in parts]
    with open(OUT / f"Ottie-{name}.bytes", "wb") as f:
        head.tofile(f)
        for part in parts:
            for block in part:
                block.tofile(f)
    print(
        f"GAME {name}: {(head[3] + head[5] + head[7]) // 3:,} triangles, {keep:,} hairs"
    )
    return parts


def reach(parts, motion, bones):
    """The lowest and highest point of his body in every row, in meters."""
    low, high = [], []
    solid = [(p[0], p[2], p[3]) for p in parts[:2]]
    for row in motion:
        # `deform` expects one closing column, as on the phone.
        z = [deform(v, s, m, row[:-3], bones)[0][:, 2] for v, s, m in solid]
        low.append(min(a.min() for a in z))
        high.append(max(a.max() for a in z))
    return low, high


def solid(level):
    """The coat and the bare parts of a finished game mesh, as `reach` wants them."""
    data = (OUT / f"Ottie-{level}.bytes").read_bytes()
    head = np.frombuffer(data, "<u4", 16)
    assert tuple(head[:2]) == (MAGIC, 4)
    at, parts = head.nbytes, []

    def take(kind, count):
        nonlocal at
        found = np.frombuffer(data, kind, int(count), at)
        at += found.nbytes
        return found

    for i in range(2):
        rows, corners = head[2 + 2 * i], head[3 + 2 * i]
        parts.append((take("<f4", rows * 16).reshape(-1, 16), take("<u4", corners), take(SKIN, rows), take(MORPH, head[10 + i])))
    return parts


def belly(rig, names, shapes):
    """Add the dive, the slide on his belly and the way up to the motion that is there."""
    data = json.loads((OUT / "Ottie.json").read_text())
    assert (data["bones"], data["shapes"]) == (names, shapes)
    clips = [c for c in data["clips"] if c["name"] not in ottie_belly.CLIPS]
    count = sum(c["frames"] + 1 for c in clips)
    wide = len(names) * 8 + len(shapes) + 4
    old = np.fromfile(OUT / "Ottie-motion.bytes", "<f4").reshape(-1, wide)[:count]
    assert len(old) == count
    ottie_belly.light()
    ottie_belly.build(rig)
    targets = [tuple(s.split("/")) for s in shapes]
    reel = bake(rig, names, targets, [*range(1, ottie_belly.END + 2)], lambda frame: 0)
    new = []
    for name, (first, last) in ottie_belly.CLIPS.items():
        clip = np.zeros((last - first + 1, wide), np.float32)
        clip[:, : wide - 4] = reel[first : last + 1, :-1]
        for i in range(1, len(clip)):
            now, was = (clip[k, : len(names) * 8].reshape(-1, 8) for k in (i, i - 1))
            now[np.sum(now[:, :4] * was[:, :4], axis=1) < 0, :4] *= -1
        clip[:, -1] = np.arange(len(clip)) * 8 / 60
        clips.append({"name": name, "start": count + sum(map(len, new)), "frames": last - first, "loop": name == "Belly"})
        new.append(clip)
    new = np.concatenate(new)
    low, high = reach(solid("far"), new, len(names))
    data["clips"] = clips
    data["low"], data["high"] = data["low"][:count] + low, data["high"][:count] + high
    np.concatenate((old, new)).tofile(OUT / "Ottie-motion.bytes")
    (OUT / "Ottie.json").write_text(json.dumps(data, indent=1) + "\n")
    for name, (first, last) in ottie_belly.CLIPS.items():
        rows = slice(first, last + 1)
        print(f"GAME {name}: lowest {min(low[rows]):.3f} to {max(low[rows]):.3f} m, top {max(high[rows]):.3f} m")


def partner(name):
    """The same joint or shape on his other side. Looking left becomes looking right."""
    thing, _, key = name.partition("/")
    swap = {"L": "R", "R": "L"}
    if thing[-2:] in (".L", ".R"):
        thing = thing[:-1] + swap[thing[-1]]
    key = {"Left": "Right", "Right": "Left"}.get(key, key)
    return f"{thing}/{key}" if key else thing


def main():
    assert bpy.app.background, "Export from a separate background session."
    OUT.mkdir(parents=True, exist_ok=True)
    rig = bpy.data.objects[RIG]
    names = [b.name for b in rig.data.bones if b.name.startswith("DEF-")]
    shapes = [
        f"{o.name}/{k.name}"
        for o in bpy.data.collections["Ottie"].all_objects
        if o.type == "MESH" and not o.name.startswith(("Iris", "Sclera", "Catchlight"))
        if o.data.shape_keys
        for k in o.data.shape_keys.key_blocks[1:]
    ]
    if "motion" in sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else False:
        belly(rig, names, shapes)
        return
    phone = json.loads((PHONE / "ottie.json").read_text())
    assert (phone["bones"], phone["targets"]) == (len(names), len(shapes))
    motion, clips = cut(phone_rows(names, shapes), len(names))
    motion.tofile(OUT / "Ottie-motion.bytes")
    rig.animation_data.use_nla = False
    bpy.context.scene.frame_set(1)
    test_pose(rig, "Rest")
    hairs = film_hairs()
    write("hero", "near", hairs, names)
    low, high = reach(write("game", "far", hairs, names), motion, len(names))
    rest = [rig.data.bones[n].matrix_local for n in names]
    data = {
        "name": "Ottie",
        "influences": 4,
        "linear": 0,
        "bones": names,
        "parents": [
            names.index(rig.data.bones[n].parent.name) if i else -1
            for i, n in enumerate(names)
        ],
        "heads": [c for m in rest for c in m.translation],
        "turns": [
            c for m in rest for q in [m.to_quaternion()] for c in (q.x, q.y, q.z, q.w)
        ],
        "shapes": shapes,
        "mirrorBones": [names.index(partner(n)) for n in names],
        "mirrorShapes": [shapes.index(partner(s)) for s in shapes],
        "clips": clips,
        "low": low,
        "high": high,
        "head": phone["head"],
        "hips": phone["hips"],
        "hipsAt": phone["hipsAt"],
        "feet": phone["feet"],
        "feetAt": [v for foot in phone["feetAt"] for v in foot],
        "ball": phone["ball"],
        "radii": phone["radii"],
        "iris": [phone["iris"][0], phone["irisDepth"], phone["iris"][1]],
        "irisRadius": phone["irisRadius"],
        "gaze": phone["gaze"],
        "blink": phone["blink"][0] + phone["blink"][1],
    }
    (OUT / "Ottie.json").write_text(json.dumps(data, indent=1) + "\n")
    (OUT / "Ottie-tone.bytes").write_bytes((PHONE / "cube.bin").read_bytes())
    (OUT / "Ottie-iris.png").write_bytes((PHONE / "iris.png").read_bytes())
    for clip in clips:
        rows = slice(clip["start"], clip["start"] + clip["frames"] + 1)
        print(
            f"GAME {clip['name']}: {clip['frames']} frames, lowest point "
            f"{min(low[rows]):.3f} to {max(low[rows]):.3f} m, top {min(high[rows]):.3f} to {max(high[rows]):.3f} m"
        )


if __name__ == "__main__":
    main()
