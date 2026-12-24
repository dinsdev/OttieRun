"""Light the big log and pack its three pieces for Unity.

B=/Applications/Blender.app/Contents/MacOS/Blender
$B --factory-startup -b --python-exit-code 1 -P Art/Tools/export_big_log_game.py -- [publish]

It needs .work/grove-10/ball-light.json, which `export_boulder_game.py -- light` measures from
a white ball in the grove. The log takes the same light by the way each point faces, less what
its own grooves, moss and shadow keep off. Each piece is lit with the pieces that stand around
it, so the light carries on from one to the next. The three files land in .work/grove-11, and
`publish` copies them into the game.
"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from big_log_assets import BARK, CUT, LEVELS, PIECE, PIECES, PILE, STRIP, big_log
from export_boulder_game import SUN, basis, linear, turned
from forest_forms import unit
from grove import ROOT
from ottie_coat import soft
from pack_grove_game import Pack, charted, code, unity

WORK = ROOT / ".work/grove-11"
GAME = ROOT / "Game/Assets/Grove/Hazards"
BALL = ROOT / ".work/grove-10/ball-light.json"
# Light of its own, and how much of the sun and of the sky each part takes. The moss is thicker
# in the film and holds more shade. The cut wood has to be read from far away, in sun and shade.
OWN = {BARK: 0.02, CUT: 0.16, PILE: 0.05, "Moss": 0.04}
SUNNY = {BARK: 0.95, CUT: 0.62, PILE: 0.74, "Moss": 0.70}
SKYLIT = {BARK: 1.0, CUT: 1.18, PILE: 1.10, "Moss": 1.0}
RAYS, REACH = 160, 0.40
# The patch of shade on the ground is this wide. BigLogView and RunSceneBuilder.Strip lay it out.
SHEET, CELLS = 4.8, 64


def together(parts):
    """Points and triangles of several parts in one list."""
    points, faces, at = [], [], 0
    for p in parts:
        quads = p.faces
        points.append(p.points)
        faces.append(np.concatenate((quads[:, [0, 1, 2]], quads[:, [0, 2, 3]])) + at)
        at += len(p.points)
    return np.concatenate(points), np.concatenate(faces)


def moved(points, pieces):
    return points - [0, pieces * PIECE, 0]


def row(kind, detail):
    """A long log as solids for the rays: this piece, and what comes before and after it."""
    before = [("ramp", -1)] if kind == "middle" else []
    points, faces, at = [], [], 0
    for name, spot in before + [(kind, 0), ("middle", 1), ("middle", 2)]:
        p, t = together([q for q in big_log(name, detail) if q.sort != "tuft"])
        points.append(moved(p, spot))
        faces.append(t + at)
        at += len(p)
    points, faces = np.concatenate(points), np.concatenate(faces)
    return BVHTree.FromPolygons(points.tolist(), faces.tolist())


def dome(count):
    k = (np.arange(count) + 0.5) / count
    a = np.arange(count) * np.pi * (3 - 5**0.5)
    return np.stack((np.sqrt(k) * np.cos(a), np.sqrt(k) * np.sin(a), np.sqrt(1 - k)), -1)


def open_sky(points, normals, tree, reach, count):
    """The share of the light from all sides that gets to each point."""
    ways = dome(count)
    side = unit(np.cross(normals, [0.31, 0.17, 0.94]))
    up = np.cross(normals, side)
    out = np.empty(len(points))
    for i, (p, n) in enumerate(zip(points, normals)):
        start = Vector(p + 0.012 * n)
        rays = ways[:, :1] * side[i] + ways[:, 1:2] * up[i] + ways[:, 2:] * n
        out[i] = sum(tree.ray_cast(start, Vector(w), reach)[0] is None for w in rays) / count
    return out


def sunlit(points, normals, tree):
    """Whether the sun gets to each point past the rest of the log."""
    toward = Vector((-SUN[0], -SUN[2], SUN[1]))
    return np.array(
        [tree.ray_cast(Vector(p + 0.02 * n), toward, 6)[0] is None for p, n in zip(points, normals)], float
    )


def lit(part, tree, ball):
    """Sun, sky and own light of a part, for light of 1 on open ground."""
    n = unit(part.normals)
    b = basis(turned(n))
    paint = linear(np.asarray(part.tones, float))
    look = "Moss" if part.sort == "moss" else part.material
    if part.sort == "tuft":
        # A leaf is lit like the moss it grows from.
        root = part.points.reshape(-1, 4, 3)[:, :1] + [0, 0, 0.05]
        at = np.repeat(root, 4, axis=1).reshape(-1, 3)
        open_ = np.tile([0.72, 0.94, 1.0, 0.94], len(part.points) // 4)
        sun_in = np.repeat(sunlit(root[:, 0], np.zeros((len(root), 3)), tree), 4)
        hang = np.where(abs(at[:, 0]) > STRIP - 0.05, 0.92, 1)
        open_ = open_ * hang
    else:
        open_ = open_sky(part.points, n, tree, REACH, RAYS)
        open_ = open_ / (1 - 0.45 * (1 - open_))
        sun_in = sunlit(part.points, n, tree)
    # The ground near the bark keeps some of the sky off it.
    open_ = open_ * (0.62 + 0.38 * soft(0, 0.35, part.points[:, 2]))
    if part.sort == "bark" or part.sort == "rim":
        open_ = open_ * np.where(part.normals[:, 2] > 0, 1, 0.9)
    direct = np.maximum(turned(n) @ SUN, 0) / SUN[1] * sun_in
    bounce = np.maximum(b @ np.array(ball["bounce_seen"]), 0)
    sky = np.maximum(b @ np.array(ball["sky_seen"]), 0)
    return (
        paint * (direct[:, None] + bounce * open_[:, None]) * SUNNY[look],
        paint * sky * open_[:, None] * SKYLIT[look],
        paint * OWN[look],
    )


def patch(kind):
    """The sky that reaches the ground around the near end, seen from above in Unity's axes."""
    tree = row(kind, LEVELS[0])
    at = (np.arange(CELLS) + 0.5) / CELLS * SHEET
    x, z = np.meshgrid(at - SHEET / 2, at - SHEET / 4)
    points = np.column_stack((-x.ravel(), -z.ravel(), np.full(x.size, 0.004)))
    up = np.tile([0.0, 0.0, 1.0], (len(points), 1))
    under = open_sky(points, up, tree, 5, 96).reshape(CELLS, CELLS)
    # Nothing shows under the log itself, but the picture blends there. It ends without a line.
    edge = np.clip(np.minimum(x + SHEET / 2, SHEET / 2 - x) / 0.6 - 0.1, 0, 1)
    edge = np.minimum(edge, np.clip((z + SHEET / 4) / 0.5 - 0.1, 0, 1))
    return np.clip(1 - (1 - under) * edge, 0, 1)


def piece(kind, ball):
    trees = [row(kind, d) for d in LEVELS]
    levels = []
    for d, tree in zip(LEVELS, trees):
        parts = big_log(kind, d)
        light = [lit(p, tree, ball) for p in parts]
        _, tris = together(parts)
        join = lambda get: np.concatenate([get(p) for p in parts])
        bark = join(lambda p: np.full(len(p.points), float(p.material == BARK and p.sort != "rim")))
        levels.append(
            (
                unity(join(lambda p: p.points), 0),
                [np.concatenate([l[i] for l in light]) for i in range(3)],
                bark,
                join(lambda p: p.cover) * bark,
                join(lambda p: p.uv),
                tris,
            )
        )
    every = np.concatenate([l[0] for l in levels])
    file = Pack(f"Big log {kind}", every.min(axis=0) - 0.2, every.max(axis=0) + 0.2)
    said = []
    for i, (u, (sun, sky, own), bark, cover, uv, tris) in enumerate(levels):
        vertex = [
            ("place", ("<f4", 3), u),
            ("sun", ("u1", 4), np.column_stack((code(sun), np.round(bark * 255)))),
            ("sky", ("u1", 4), np.column_stack((code(sky), np.round(cover * 255)))),
            ("chart", ("<u2", 2), charted(uv)),
            ("own", ("u1", 4), np.column_stack((code(own), np.zeros(len(u))))),
        ]
        said.append(file.add(f"Level {i}", vertex, u, [tris]))
    if kind != "middle":
        under = patch(kind)
        file.info["sheet"] = SHEET
        file.info["under"] = np.round(under, 3).ravel().tolist()
    size = file.save(WORK / f"Big log {kind}.grove")
    points = [m["points"] for m in file.info["meshes"]]
    print(f"GAME Big log {kind}: triangles {said}, points {points}, {size / 1e6:.2f} MB")


def main():
    words = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    WORK.mkdir(parents=True, exist_ok=True)
    ball = json.loads(BALL.read_text())
    for kind in PIECES:
        piece(kind, ball)
        if words == ["publish"]:
            shutil.copyfile(WORK / f"Big log {kind}.grove", GAME / f"Big log {kind}.grove")


if __name__ == "__main__":
    main()
