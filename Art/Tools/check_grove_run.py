"""Assembly, planting and sight checks called by check_grove.py for 2F."""

from itertools import pairwise

import bpy
import numpy as np
from check_grove_obstacles import cut_wood, moves, placed, shapes
from check_ottie import check, read_values
from grove import ACTOR, FPS, LANES, LENGTH, SIGHT, SPEED, STOPS, frame
from grove_forest import BEYOND, EXIT, GLADE
from grove_light import CARPET
from grove_obstacles import HAZARDS, OBSTACLES, TRUNK, spots
from grove_run import CROSS, MOVES, ROUTE, TESTS, lane_at, route_spots
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Ottie's length ahead of and behind his origin, with hair, rounded up.
NOSE, TAIL = 0.35, 0.72


def dressed():
    """The clearing after the tunnel is planted as fully as the first glade."""

    def count(names, start, stop):
        return sum(
            start <= -o.location.y < stop and 3 < abs(o.location.x) < 6.6
            for n in names
            for o in bpy.data.collections[n].objects
        ) / (stop - start)

    first, last = count([GLADE], 0, 20), count([EXIT, BEYOND], 66, 86)
    check(last > 0.8 * first, f"Thin planting: {last:.1f} against {first:.1f} per m")
    moss = sorted(-o.location.y for o in bpy.data.collections[CARPET].objects)
    check(np.allclose(moss, range(-16, 97, 16)), f"Moss stretches {moss}")
    print(f"{last:.1f} low plants per meter after the tunnel, {first:.1f} in the glade")


def route():
    """Varied rows, sensible gaps and an open way through for the camera pass."""
    rows = list(ROUTE.items())
    orders = [tuple(row.get(lane) for lane in LANES) for _, row in rows]
    check(len(set(orders)) == len(orders), "Two rows share an order")
    check(orders[0] != orders[1], "Repeated opening")
    for (a, row), (b, _) in pairwise(rows):
        check(b - a in (14, 16, 18), f"Gap of {b - a} m")
        check(row.get("Center") != TRUNK or b - a >= 16, f"Hidden row at {b} m")
    for stop in STOPS.values():
        check(lane_at(stop) == 0, f"Ottie is off center at {stop} m")
    size = {
        n: read_values(bpy.data.objects[n].data.vertices, "co", 3) for n in OBSTACLES
    }
    for _, source, x, s in route_spots():
        if s > LENGTH:
            continue
        y = size[source][:, 1]
        for d in np.linspace(s - y.max() - NOSE, s - y.min() + TAIL, 41):
            # Half of Ottie's 0.93 m width and half of the lane.
            check(abs(lane_at(d) - x) > 1.46, f"The camera pass hits a row at {s} m")
    moving = [(a, a + CROSS) for a, _ in MOVES]
    check(all(b[0] > a[1] for a, b in pairwise(moving)), "Overlapping lane changes")
    print(f"{len(rows)} varied rows at {', '.join(map(str, ROUTE))} m, with a way past")


def in_view():
    """Share of Ottie that a passed obstacle hides, at each frame of the camera pass."""
    solids = []
    for _, source, x, s in route_spots():
        mesh = bpy.data.objects[source].data
        mesh.calc_loop_triangles()
        xyz = read_values(mesh.vertices, "co", 3) + [x, -s, 0]
        tris = read_values(mesh.loop_triangles, "vertices", 3, np.int32)
        solids.append((s, BVHTree.FromPolygons(xyz.tolist(), tris.tolist())))
    body = [(x, z) for x in np.linspace(-0.3, 0.3, 5) for z in np.linspace(0.1, 1.3, 7)]
    hidden = []
    for f in range(frame(LENGTH)):
        s = f * SPEED / FPS
        ox = lane_at(s)
        eye = Vector((ox * 0.625, 5.3 - s, 2.89))
        near = [t for at, t in solids if -1 < s - at < 6.5]
        count = 0
        for x, z in body:
            way = Vector((ox + x, -s, z)) - eye
            far = way.length
            way.normalize()
            count += any(t.ray_cast(eye, way, far)[0] for t in near)
        hidden.append(count / len(body))
    return np.array(hidden)


def followed():
    """No obstacle he has just passed comes between Ottie and the camera."""
    hidden = in_view()
    worst = hidden.argmax()
    print(
        f"Obstacles hide at most {hidden[worst]:.0%} of Ottie, at frame {worst + 1}, "
        f"and over a quarter of him for {(hidden > 0.25).sum()} frames"
    )
    check(hidden.max() < 0.5 and (hidden > 0.25).sum() < 4, "Ottie is hidden")


def sight(scene):
    """Share of each obstacle left in view by the whole scene, row by row."""
    rng = np.random.default_rng(8)
    actor = scene.objects[ACTOR]
    points = {}
    for name in OBSTACLES:
        xyz = read_values(bpy.data.objects[name].data.vertices, "co", 3)
        xyz = xyz[xyz[:, 2] > 0.03]
        points[name] = xyz[rng.choice(len(xyz), 400, replace=False)]

    def shares(s, ahead, lane):
        scene.frame_set(frame(s - ahead))
        # The travel keys end at 64 m, so carry the view on by hand after that.
        beyond = Vector((0, -max(s - ahead - LENGTH, 0), 0))
        actor.location = beyond + Vector((LANES[lane], 0, 0))
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        eye = scene.camera.matrix_world.translation + beyond
        check(abs(eye.y + s - ahead - 5.3) < 1e-4, "Wrong viewpoint")
        for name, source, x, at in route_spots():
            if at != s:
                continue
            mesh = bpy.data.objects[name]
            seen = own = 0
            for p in points[source]:
                way = Vector(p + [x, -s, 0]) - eye
                far = way.length
                way.normalize()
                # Skip points on the obstacle's own far side.
                near = mesh.ray_cast(eye - mesh.location, way)
                if not near[0] or (near[1] + mesh.location - eye).length < far - 0.06:
                    continue
                own += 1
                hit, *_, ob, _ = scene.ray_cast(graph, eye, way)
                seen += hit and ob.name == name
            check(own > 40, f"Too few points on {name}")
            yield name, seen / own

    worst = (2, "")
    for s in ROUTE:
        for lane in LANES:
            for name, share in shares(s, SIGHT, lane):
                worst = min(worst, (share, f"{name} from the {lane} lane"))
                check(share > 0.9, f"{name} only {share:.0%} clear from {lane}")
    print(
        f"Every obstacle clear at {SIGHT} m from all lanes, least {worst[0]:.0%} on {worst[1]}"
    )
    scene.frame_set(1)
    actor.location = (0, 0, 0)
    bpy.context.view_layer.update()


def assembly(scene):
    layers = bpy.context.view_layer.layer_collection.children
    check(
        bpy.data.collections[TESTS].hide_render and layers[TESTS].hide_viewport,
        "Keep the light test rows hidden",
    )
    cut_wood()
    shapes()
    check(not bpy.data.collections[HAZARDS].hide_render, "Hidden obstacles")
    placed(HAZARDS, route_spots())
    dressed()
    route()
    followed()
    sight(scene)
    # Show the hidden rows only to confirm that they still stand where 2E left them.
    layers[TESTS].hide_viewport = False
    bpy.context.view_layer.update()
    placed(TESTS, spots())
    layers[TESTS].hide_viewport = True
    moves(scene)
