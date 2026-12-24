"""Pack the rolling boulder for Unity, and measure the light that falls on a ball.

B=/Applications/Blender.app/Contents/MacOS/Blender
$B --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/export_boulder_game.py -- light
$B --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/export_boulder_game.py -- pack

The other obstacles store the film's light on their points. The boulder turns, so it stores its
paint, its normals and the shade in its own cracks and moss, and the game lights it. `light`
rests a white ball on the ground that `export_grove_game.py hazards` uses, bakes it by the sun
and by the sky, and fits both by the direction a point faces. It also bakes the shade under
the ball. `pack` writes three levels from the recipe in boulder_assets.py. Everything lands in
.work/grove-10. Nothing in the open file is saved.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_grove_phone as phone
from boulder_assets import LEVELS, R, boulder
from check_ottie import read_values
from export_grove_game import CELLS, SHEET, view
from forest_forms import unit
from grove import ROOT
from grove_light import SUNWARD
from grove_run import SCENE
from pack_grove_game import Pack, charted, unity

WORK = ROOT / ".work/grove-10"
# The pale stone as light sees it, for what the ball throws back on the ground.
PALE = (0.70, 0.73, 0.79, 1)
# Light still bounces about in a crack or between leaves, so shade there is never quite black.
BOUNCE, RAYS, REACH = 0.45, 384, 0.40


def turned(v):
    """Unity's axes for a direction."""
    return np.column_stack((-v[:, 0], v[:, 2], -v[:, 1]))


SUN = turned(SUNWARD[None])[0]


def linear(c):
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# Light on a ball


def matte(name, tone):
    stuff = bpy.data.materials.new(name)
    bsdf = stuff.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = tone
    bsdf.inputs["Specular IOR Level"].default_value = 0
    bsdf.inputs["Roughness"].default_value = 1
    return stuff


def sheet(scene, name, points, faces, stuff):
    """A mesh that can hold baked light."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(stuff)
    mesh.color_attributes.active_color = mesh.color_attributes.new(
        "Light", "FLOAT_COLOR", "POINT"
    )
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    return ob


def baked(ob):
    phone.only(ob)
    bpy.ops.object.bake(type="COMBINED")
    return read_values(ob.data.color_attributes["Light"].data, "color", 4)[
        :, :3
    ].astype(float)


def basis(n):
    x, y, z = n.T
    one = np.ones(len(n))
    return np.stack(
        (one, y, z, x, x * y, y * z, 3 * z * z - 1, x * z, x * x - y * y), -1
    )


def light(scene):
    """The same open ground, sun and sky as `hazards` in export_grove_game.py."""
    for ob in scene.objects:
        ob.hide_render = not (ob.type == "LIGHT" and ob.data.type == "SUN")
    earth = bpy.data.materials.new("Ground")
    bsdf = earth.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.62, 0.33, 0.12, 1)
    bsdf.inputs["Roughness"].default_value = 1
    around = [
        (-30, 30, -0.002),
        (-30, -30, -0.002),
        (30, -30, -0.002),
        (30, 30, -0.002),
    ]
    sheet(scene, "Ground", around, [(0, 1, 2, 3)], earth)
    white = matte("White", (1, 1, 1, 1))
    paper = [(8, 1, 0.003), (8, 0, 0.003), (9, 0, 0.003), (9, 1, 0.003)]
    paper = sheet(scene, "White", paper, [(0, 1, 2, 3)], white)
    at = np.linspace(-SHEET / 2, SHEET / 2, CELLS)
    cells = [
        (i * CELLS + j, i * CELLS + j + 1, (i + 1) * CELLS + j + 1, (i + 1) * CELLS + j)
        for i in range(CELLS - 1)
        for j in range(CELLS - 1)
    ]
    shade = sheet(scene, "Under", [(x, y, 0.003) for y in at for x in at], cells, white)
    for ray in ("camera", "diffuse", "glossy", "transmission", "shadow"):
        setattr(shade, f"visible_{ray}", False)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=R, location=(0, 0, 0))
    ball = bpy.context.object
    ball.data.transform(ball.matrix_world.Translation((0, 0, R)))
    ball.data.polygons.foreach_set("use_smooth", np.ones(len(ball.data.polygons), bool))
    ball.data.materials.append(white)
    ball.data.color_attributes.active_color = ball.data.color_attributes.new(
        "Light", "FLOAT_COLOR", "POINT"
    )
    phone.cycles(scene)
    scene.cycles.samples = 512
    view(scene)
    scene.render.bake.use_pass_emit = False
    sun = next(o for o in scene.objects if o.type == "LIGHT" and not o.hide_render)
    sky = scene.world.node_tree.nodes["Background"].inputs["Strength"]
    full = sky.default_value
    normal = turned(unit(read_values(ball.data.vertices, "co", 3) - [0, 0, R]))
    out = {"normal": normal}
    for lamp in ("sun", "sky"):
        sun.hide_render = lamp == "sky"
        sky.default_value = full if lamp == "sky" else 0
        out[f"{lamp}-open"] = baked(paper)
        out[lamp] = baked(ball)
    ball.data.materials[0] = matte("Pale stone", PALE)
    out["under"] = (
        (baked(shade) / out["sky-open"].mean(axis=0)).mean(axis=1).reshape(CELLS, CELLS)
    )
    np.savez(WORK / "ball-light.npz", **out)
    fit(out)


def watched(n):
    """How much of each part the player sees while the ball comes from 30 m to 4 m before the camera."""
    total = np.full(len(n), 0.02)
    for far in (4, 6, 8, 11, 15, 21, 30):
        way = unit(np.array([0, 2.89 - R, -far]))
        total += np.maximum(n @ way, 0) / 7
    return total


def fit(d):
    """Nine numbers a color for the sky, and nine for what the sun sends back up.

    `sky` and `bounce` weigh the whole ball evenly. The `_seen` pair weighs each part by how
    much the player sees of it, so the dark spot around the contact pulls less on the rest.
    """
    n = d["normal"]
    sky = d["sky"] / d["sky-open"].mean(axis=0)
    bounce = (
        d["sun"] / d["sun-open"].mean(axis=0) - np.maximum(n @ SUN, 0)[:, None] / SUN[1]
    )
    b = basis(n)
    said = {
        "axes": "Unity: X right, Y up, Z along the trail",
        "basis": ["1", "y", "z", "x", "x*y", "y*z", "3z*z-1", "x*z", "x*x-y*y"],
        "toward_sun": SUN.round(5).tolist(),
        "sun_open": d["sun-open"].mean(axis=0).round(4).tolist(),
        "sky_open": d["sky-open"].mean(axis=0).round(4).tolist(),
        "use": "light / open ground light = sky(n), and max(dot(n, sun), 0) / sun.y + bounce(n)",
    }
    view_ = watched(n)
    for name, value in (("sky", sky), ("bounce", bounce)):
        for kind, w in (("", np.ones(len(n))), ("_seen", view_)):
            root = np.sqrt(w)[:, None]
            c = np.linalg.lstsq(b * root, value * root, rcond=None)[0]
            off = b @ c - value
            said[name + kind] = c.round(5).tolist()
            bands = {}
            for low, high in (
                (-1, -0.9),
                (-0.9, -0.6),
                (-0.6, -0.2),
                (-0.2, 0.2),
                (0.2, 0.6),
                (0.6, 1.01),
            ):
                mine = (n[:, 1] >= low) & (n[:, 1] < high)
                bands[f"y {low} to {min(high, 1)}"] = {
                    "mean": value[mine].mean(axis=0).round(3).tolist(),
                    "rms": float(np.sqrt((off[mine] ** 2).mean()).round(4)),
                    "most": float(np.abs(off[mine]).max().round(4)),
                }
            error = said[f"{name}{kind}_error"] = {
                "rms": float(np.sqrt((off**2).mean()).round(4)),
                "rms_as_seen": float(
                    np.sqrt((off**2 * view_[:, None]).sum() / view_.sum() / 3).round(4)
                ),
                "most": float(np.abs(off).max().round(4)),
                "bands": bands,
            }
            print(
                f"GAME ball {name}{kind}: rms {error['rms']}, as seen {error['rms_as_seen']}, most {error['most']}"
            )
            for k, v in bands.items():
                print(f"  {k}: mean {v['mean']}, rms {v['rms']}, most {v['most']}")
    (WORK / "ball-light.json").write_text(json.dumps(said, indent=1))
    shader(said)


def shader(said):
    """The same numbers for GroveBoulder.hlsl. The `_seen` pair fits best what the player sees."""
    rows = [
        "// Written by Art/Tools/export_boulder_game.py from the white ball lit in Blender."
    ]
    rows += ["#ifndef OTTIE_GROVE_BALL_LIGHT", "#define OTTIE_GROVE_BALL_LIGHT"]
    for name, key in (("BALL_SKY", "sky_seen"), ("BALL_BOUNCE", "bounce_seen")):
        numbers = [
            "    float3(" + ", ".join(f"{v:.4f}" for v in c) + ")," for c in said[key]
        ]
        rows += [f"static const float3 {name}[9] =", "{", *numbers, "};"]
    rows += [
        "",
        "/// Light on a white ball where it faces this way, as a share of the light on open ground.",
        "float3 Ball(float3 c[9], float3 n)",
        "{",
        "    return max(0, c[0] + c[1] * n.y + c[2] * n.z + c[3] * n.x + c[4] * n.x * n.y + c[5] * n.y * n.z",
        "        + c[6] * (3 * n.z * n.z - 1) + c[7] * n.x * n.z + c[8] * (n.x * n.x - n.y * n.y));",
        "}",
        "#endif",
    ]
    (WORK / "GroveBallLight.hlsl").write_text("\n".join(rows) + "\n")


# The game file


def shade(points, normals, tree):
    """How open each point is to empty space, with the boulder alone."""
    k = (np.arange(RAYS) + 0.5) / RAYS
    a = np.arange(RAYS) * np.pi * (3 - 5**0.5)
    # Even over the hemisphere, counted by how squarely the light arrives.
    dome = np.stack(
        (np.sqrt(k) * np.cos(a), np.sqrt(k) * np.sin(a), np.sqrt(1 - k)), -1
    )
    side = unit(np.cross(normals, [0.31, 0.17, 0.94]))
    up = np.cross(normals, side)
    out = np.empty(len(points))
    for i, (p, n) in enumerate(zip(points, normals)):
        start = Vector(p + 0.004 * n)
        ways = dome[:, :1] * side[i] + dome[:, 1:2] * up[i] + dome[:, 2:] * n
        out[i] = (
            sum(tree.ray_cast(start, Vector(w), REACH)[0] is None for w in ways) / RAYS
        )
    return out / (1 - BOUNCE * (1 - out))


def lifted(open_, rock, floor):
    """Keep the shade under the moss from running out over the bare stone between two points."""
    return np.where(
        rock.crack, np.maximum(open_, 0.6), floor + (1 - floor) * open_**1.5
    )


def level(detail, floor):
    """One level as points, normals, paint, grain, moss, charts, open sky and faces."""
    rock, pile = boulder(detail)
    solid = np.concatenate((rock.points, pile.points))
    tris = np.concatenate((rock.faces, pile.faces + len(rock.points)))
    tree = BVHTree.FromPolygons(solid.tolist(), tris.tolist())
    # A point on the border of two charts is written once for each.
    corner = rock.faces.ravel()
    key = np.column_stack(
        (corner, np.round(rock.charts.reshape(-1, 2) * 4096).astype(int))
    )
    _, first, flat = np.unique(key, axis=0, return_index=True, return_inverse=True)
    pick, n = corner[first], len(pile.points)
    open_ = shade(solid, np.concatenate((rock.normals, pile.normals)), tree)
    open_[: len(rock.points)] = lifted(open_[: len(rock.points)], rock, floor)
    # Light comes through thin leaves, so none is ever black.
    open_[len(rock.points) :] = 0.3 + 0.7 * open_[len(rock.points) :]
    return {
        "xyz": np.concatenate((rock.points[pick], pile.points)),
        "normal": np.concatenate((rock.normals[pick], pile.normals)),
        "tone": linear(np.concatenate((rock.tones[pick], pile.tones))),
        "grain": np.r_[1 - rock.cover[pick], np.zeros(n)],
        "moss": np.r_[rock.cover[pick], np.ones(n)],
        "uv": np.concatenate((rock.charts.reshape(-1, 2)[first], np.zeros((n, 2)))),
        "open": np.r_[open_[: len(rock.points)][pick], open_[len(rock.points) :]],
        "tris": np.concatenate((flat.reshape(-1, 3), pile.faces + len(pick))),
    }


def byte(v):
    return np.round(np.clip(v, 0, 1) * 255).astype(np.uint8)


def pack(_):
    levels = [level(d, floor) for d, floor in zip(LEVELS, (0.55, 0.74, 0.85))]
    every = np.concatenate([unity(d["xyz"], 0) for d in levels])
    file = Pack("Boulder", every.min(axis=0) - 0.2, every.max(axis=0) + 0.2)
    said = []
    for i, d in enumerate(levels):
        u = unity(d["xyz"], 0)
        vertex = [
            ("place", ("<f4", 3), u),
            ("sun", ("u1", 4), byte(np.column_stack((np.sqrt(d["tone"]), d["grain"])))),
            (
                "sky",
                ("u1", 4),
                byte(np.column_stack((turned(d["normal"]) * 0.5 + 0.5, d["moss"]))),
            ),
            ("chart", ("<u2", 2), charted(d["uv"])),
            (
                "own",
                ("u1", 4),
                byte(np.column_stack((np.zeros((len(u), 3)), d["open"]))),
            ),
        ]
        said.append(file.add(f"Level {i}", vertex, u, [d["tris"]]))
    file.info["sheet"] = SHEET
    # The shade fades out before the edge of its picture, as for the other obstacles.
    under = np.load(WORK / "ball-light.npz")["under"]
    side = (np.arange(len(under)) + 0.5) / len(under) * SHEET
    side = np.clip(np.minimum(side, SHEET - side) / 0.5 - 0.1, 0, 1)
    under = 1 - (1 - under) * np.minimum.outer(side, side)
    if (
        under[[0, -1]].min() < 1
        or under[:, [0, -1]].min() < 1
        or not np.isfinite(under).all()
    ):
        raise ValueError("The boulder has no clean shade picture")
    file.info["under"] = np.round(np.clip(under, 0, 1), 3)[::-1, ::-1].ravel().tolist()
    size = file.save(WORK / "Boulder.grove")
    points = [m["points"] for m in file.info["meshes"]]
    print(
        f"GAME Boulder: triangles {said}, points {points}, {size / 1e6:.2f} MB, darkest ground {under.min():.2f}"
    )


def main():
    if not (bpy.app.background and bpy.context.scene.name == SCENE):
        raise ValueError("Open the 2F grove in a fresh background session.")
    WORK.mkdir(parents=True, exist_ok=True)
    steps = {
        "light": light,
        "fit": lambda _: fit(np.load(WORK / "ball-light.npz")),
        "pack": pack,
    }
    (name,) = sys.argv[sys.argv.index("--") + 1 :]
    steps[name](bpy.context.scene)


if __name__ == "__main__":
    main()
