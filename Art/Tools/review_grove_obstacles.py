"""Assemble the 2E sheets and measure how each obstacle reads 12 m ahead.

Open the 2E grove in background. `stills` builds the sheets from fresh renders and
`check` repeats the measurements on the saved review images.
"""

import argparse
import sys
from pathlib import Path

import blf
import bpy
import imbuf
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check
from grove import ACTOR, LANES, SIGHT, STOPS, frame
from grove_obstacles import (
    BRANCH,
    OBSTACLES,
    REVIEW,
    ROW,
    SAMPLES,
    SCENE,
    WORK,
    label,
)
from review_grove import TITLES, dimensions, rgb, sheet, write
from review_grove_ground import luma
from review_grove_light import gray

OUT = WORK / "review"
PHONE = (324, 576)
VIEWS = [(stop, lane) for stop in SAMPLES for lane in LANES]
SIDES = {"Player": "From the trail", "Side": "From the side", "Above": "From above"}


def studies():
    """Three views of each source with its measured size."""
    tile, gap, foot = 560, 16, 74
    image = imbuf.new((3 * tile + 4 * gap, 3 * (tile + foot) + gap))
    with image.with_buffer(write=True) as buffer:
        np.asarray(buffer)[:] = (12, 32, 42, 255)
    height = 3 * (tile + foot) + gap
    for row, name in enumerate(OBSTACLES):
        size = " x ".join(
            f"{v:.2f}" for v in bpy.data.objects[name]["Above ground (m)"]
        )
        for col, (view, title) in enumerate(SIDES.items()):
            x = gap + col * (tile + gap)
            y = height - gap - tile - row * (tile + foot)
            path = WORK / f"studies/{name.split(' | ')[1]}-{view}.png"
            with image.with_buffer(write=True) as buffer:
                np.asarray(buffer)[y : y + tile, x : x + tile, :3] = rgb(
                    path, (tile, tile)
                )[::-1]
            text = f"{name.split(' | ')[1]}   {size} m" if not col else title
            with blf.bind_imbuf(0, image):
                blf.size(0, 28)
                blf.position(0, x + 4, y - 44, 0)
                blf.color(0, *((0.98, 0.96, 0.92) if not col else (1, 0.76, 0.40)), 1)
                blf.draw_buffer(0, text)
    with image.with_buffer() as buffer:
        write("Shapes.png", np.asarray(buffer)[::-1, :, :3], OUT)


def sheets():
    for stop in SAMPLES:
        columns = [
            (OUT / f"{stop}-{lane}.png", f"{lane} lane", TITLES[stop]) for lane in LANES
        ]
        sheet(f"{stop}-lanes.png", columns, 540, OUT)
    for kind in ("", "-gray"):
        columns = [
            (OUT / f"{stop}-Center{kind}.png", TITLES[stop], f"{SIGHT} m ahead")
            for stop in SAMPLES
        ]
        sheet(f"Lights{kind}.png", columns, 540, OUT)


def stills():
    OUT.mkdir(parents=True, exist_ok=True)
    for stop, lane in VIEWS:
        raw = WORK / f"lanes/{stop}-{lane}.png"
        check(dimensions(raw) == (1080, 1920), raw)
        write(f"{stop}-{lane}.png", rgb(raw), OUT)
    for stop in SAMPLES:
        write(f"{stop}-Center-gray.png", gray(rgb(OUT / f"{stop}-Center.png")), OUT)
    if (WORK / "Mixed.png").is_file():
        write("Mixed.png", rgb(WORK / "Mixed.png"), OUT)
    studies()
    sheets()


def seen(scene, stop, lane):
    """Name the first surface behind every phone pixel around the 12 m row."""
    scene.frame_set(frame(STOPS[stop]))
    scene.objects[ACTOR].location.x = LANES[lane]
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    eye = scene.camera.evaluated_get(graph).matrix_world
    wide, high = PHONE
    half = 18 / 30
    # The row fills this band in every view.
    rows = range(250, 335)
    names = np.full((high, wide), "", object)
    turn = eye.to_3x3()
    for r in rows:
        for c in range(wide):
            way = Vector(
                (
                    (2 * (c + 0.5) / wide - 1) * half * wide / high,
                    (1 - 2 * (r + 0.5) / high) * half,
                    -1,
                )
            )
            hit, spot, _, face, ob, _ = scene.ray_cast(
                graph, eye.translation, (turn @ way).normalized()
            )
            if not hit:
                continue
            kind = ob.name
            if kind.split(" | ")[-1] in {n.split(" | ")[1] for n in ROW.values()}:
                mesh = ob.data
                kind += " | " + mesh.materials[mesh.polygons[face].material_index].name
            elif abs(spot.x) < 2.8 and spot.z < 0.1:
                kind = "Trail"
            names[r, c] = kind
    return names


def median(light, mask, what):
    check(mask.sum() >= 6, f"Only {mask.sum()} pixels of {what}")
    return np.median(light[mask])


def verify(folder):
    scene = bpy.context.scene
    weakest = {}
    for stop, lane in VIEWS:
        light = luma(rgb(folder / f"{stop}-{lane}.png", PHONE))
        names = seen(scene, stop, lane)
        part = names.astype(str)
        near = {}
        for where, source in ROW.items():
            name = label(stop, where)
            mask = np.char.startswith(part, name)
            r, c = np.nonzero(mask)
            check(len(r) > 60, f"{name} hidden from the {lane} lane")
            box = np.zeros_like(mask)
            box[r.min() - 2 : r.max() + 7, max(c.min() - 7, 0) : c.max() + 8] = True
            near[source] = mask, box & (part == "Trail"), name
        notes = []
        for source, (mask, soil, name) in near.items():
            trail = median(light, soil, f"trail beside {name}")
            wood = median(light, mask & (part == f"{name} | Forest | Bark"), name)
            notes.append((f"{source.split(' | ')[1]} bark", trail - wood))
            if source != BRANCH:
                pale = median(
                    light, mask & (part == f"{name} | Forest | Cut wood"), name
                )
                notes.append((f"{source.split(' | ')[1]} cut wood", pale - wood))
        # Trail must show through the slide opening below the leaves.
        mask, soil, name = near[BRANCH]
        r, c = np.nonzero(mask)
        inner = soil & (np.indices(soil.shape)[1] > c.min() + 3)
        inner &= np.indices(soil.shape)[1] < c.max() - 3
        inner &= np.indices(soil.shape)[0] < r.max()
        share = inner.sum() / mask.sum()
        check(share > 0.35, f"Opening under {name} is hidden: {share:.0%}")
        for what, value in notes:
            check(value > 25, f"{what} blends in at {stop}-{lane}: {value:.1f}")
            weakest[what] = min(weakest.get(what, (1e9,)), (value, f"{stop}-{lane}"))
        print(f"{stop}-{lane} | " + ", ".join(f"{a} {b:.0f}" for a, b in notes))
    for what, (value, view) in weakest.items():
        print(f"Weakest {what}: {value:.1f} of 255 in {view}")
    for stop in SAMPLES:
        check(
            np.array_equal(
                rgb(folder / f"{stop}-Center-gray.png"),
                gray(rgb(folder / f"{stop}-Center.png")),
            ),
            f"Grayscale {stop}",
        )


def main():
    scene = bpy.context.scene
    check(bpy.app.background and scene.name == SCENE, "Open the 2E grove")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["stills", "check"])
    mode = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]).mode
    if mode == "stills":
        stills()
    verify(OUT if mode == "stills" else REVIEW)


if __name__ == "__main__":
    main()
