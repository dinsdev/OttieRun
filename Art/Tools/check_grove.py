"""Reopen the grove from any milestone, 2A to 2F, in background mode. Never save the test poses."""

import sys
from collections import Counter
from itertools import pairwise, product
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check, read_values
from grove import (
    ACTOR,
    DOLLY,
    FOLLOW,
    FPS,
    GUIDES,
    LANES,
    LENGTH,
    OTTIE,
    ROAD,
    SIGHT,
    SPEED,
    STOPS,
    frame,
    show_guides,
)
from grove_forest import SCENE
from grove_light import SCENE as LIT
from grove_obstacles import HAZARDS
from grove_obstacles import SCENE as PLAYED
from grove_run import SCENE as ASSEMBLED
from grove_run import TESTS


def close(actual, expected, what, tolerance=1e-5):
    check(
        np.allclose(actual, expected, atol=tolerance, rtol=0),
        f"{what}: {actual} vs {expected}",
    )


def source(scene, actor):
    check(scene.unit_settings.system == "METRIC", "Expected metric units")
    close(scene.unit_settings.scale_length, 1, "Metres per unit")
    paths = {
        Path(p).resolve() for p in bpy.utils.blend_paths(absolute=True, packed=False)
    }
    check(paths == {OTTIE} and OTTIE.is_file(), f"External dependencies: {paths}")
    (lib,) = bpy.data.libraries
    model = actor.instance_collection
    check(
        lib.filepath.startswith("//") and not lib.is_missing,
        "Use a working relative link",
    )
    check(
        model and model.name == "Ottie" and model.library == lib,
        "Link the neutral Ottie collection",
    )
    check(
        "Studio" not in bpy.data.collections and not bpy.data.armatures,
        "Unexpected studio or rig",
    )
    check(
        [o for o in scene.objects if o.is_instancer] == [actor],
        "Expected a single instance",
    )
    check(
        all(o.type in {"MESH", "EMPTY", "LIGHT", "CAMERA"} for o in scene.objects),
        "Clearance proof requires mesh scenery",
    )
    check(not actor.hide_render and actor.visible_get(), "Hidden scale reference")
    images = [im for im in bpy.data.images if im.source == "FILE" and im.library == lib]
    check(
        len(images) == 21 and all(im.packed_file and min(im.size) > 0 for im in images),
        "Expected all 21 packed maps",
    )
    print(f"Neutral collection from {lib.filepath}, 21 packed maps, no missing files")


def neutral_points(actor, graph):
    """Read the actual instance, including all strand control points, in world metres."""
    parts = Counter()
    all_points = []
    for instance in graph.object_instances:
        if not instance.is_instance:
            continue
        check(instance.parent.original == actor, "Unexpected instance owner")
        ob = instance.object
        check(
            not ob.hide_render and not ob.animation_data,
            f"Unexpected state on {ob.name}",
        )
        parts[ob.type] += 1
        if ob.type == "EMPTY":
            continue
        if ob.type == "MESH":
            local = read_values(ob.data.vertices, "co", 3)
        else:
            local = read_values(ob.data.attributes["position"].data, "vector", 3)
        mat = np.array(instance.matrix_world)
        all_points.append(local @ mat[:3, :3].T + mat[:3, 3])
    check(
        parts == {"EMPTY": 1, "MESH": 118, "CURVES": 77},
        f"Unexpected neutral parts: {parts}",
    )
    xyz = np.concatenate(all_points)
    # Rounded outward from check_ottie.py's cubic strand and thickness bounds.
    lo, hi = np.array([[-0.328, -0.342, 0], [0.602, 0.715, 1.195]])
    check(
        ((xyz >= lo - 1e-6) & (xyz <= hi)).all(), "Neutral model exceeds its envelope"
    )
    close(np.ptp(xyz, axis=0), [0.909, 1.045, 1.189], "Instance size", 0.001)
    for side in (1, -1):
        close(xyz[xyz[:, 0] * side > 0, 2].min(), 0, "Sole on Z = 0")
    print(f"Checked {len(xyz):,} vertex and hair positions, both soles on Z = 0")
    return xyz, np.array(list(product(*zip(lo, hi))))


def projection(camera, graph, render, xyz):
    matrix = np.array(
        camera.calc_matrix_camera(graph, x=render.resolution_x, y=render.resolution_y)
        @ camera.matrix_world.inverted()
    )
    clip = xyz @ matrix[:, :3].T + matrix[:, 3]
    check(
        np.all(clip[:, 3] > 0) and np.all(abs(clip[:, 2]) < clip[:, 3]),
        "Depth clipping",
    )
    # Fractions of display width and height from the top left.
    return 0.5 + clip[:, :2] / clip[:, 3:] * (0.5, -0.5)


def mesh_points(ob):
    p = read_values(ob.data.vertices, "co", 3)
    mat = np.array(ob.matrix_world)
    return p @ mat[:3, :3].T + mat[:3, 3]


def blockout(scene):
    """Preserve the original single-plane check for the approved 2A scene."""
    check(
        not any(im.source == "FILE" and not im.library for im in bpy.data.images),
        "Unexpected local image in the blockout",
    )
    road = scene.objects[ROAD]
    check(road.visible_get() and not road.hide_render, "Missing trail")
    check(
        not (
            road.animation_data
            or road.parent
            or road.constraints
            or road.modifiers
            or road.data.shape_keys
        ),
        "Moving trail",
    )
    v = mesh_points(road)
    close(v[:, 2], 0, "Flat trail")
    xs = np.unique(v[:, 0])
    close([xs[0], xs[-1]], [-3, 3], "Trail width")
    close(xs[1:-1].reshape(2, 2).mean(axis=1), [-1, 1], "Lane divisions")
    ys = np.unique(v[:, 1])
    check(len(ys) == 2 and ys[0] < -76.2 and ys[-1] > 5.3, "Trail ends inside the test")
    # Verify each face spans between consecutive X stops with no overlapping quads.
    quads = {
        frozenset(tuple(v[i, :2]) for i in face.vertices) for face in road.data.polygons
    }
    check(
        len(quads) == len(road.data.polygons) == len(xs) - 1
        and all(frozenset(product(pair, ys)) in quads for pair in pairwise(xs)),
        "Incomplete trail plane",
    )
    return {road}


def trail(scene):
    """Test the ground and every other triangle in the camera-to-marker corridor."""
    if scene.name != "Grove | Phase 2A":
        from check_grove_ground import ground

        # The trail check holds the grass to its own, tighter limits.
        surfaces = ground(scene)
    else:
        surfaces = blockout(scene)
    nearest = np.inf
    triangles = 0
    exempt = surfaces | set(bpy.data.collections[GUIDES].objects)
    if scene.name in (PLAYED, ASSEMBLED):
        # Obstacles block lanes on purpose and have their own checks.
        exempt |= set(bpy.data.collections[HAZARDS].objects)
    if scene.name == ASSEMBLED:
        exempt |= set(bpy.data.collections[TESTS].objects)
    for ob in scene.objects:
        if ob.type != "MESH" or ob in exempt:
            continue
        check(
            not (
                ob.animation_data
                or ob.parent
                or ob.constraints
                or ob.modifiers
                or ob.data.shape_keys
            ),
            f"Recheck changing scenery over time: {ob.name}",
        )
        tri = mesh_points(ob)[
            read_values(ob.data.loop_triangles, "vertices", 3, np.int32)
        ]
        check(len(tri) and np.isfinite(tri).all(), f"Invalid geometry on {ob.name}")
        triangles += len(tri)
        low, high = tri.min(axis=1), tri.max(axis=1)
        # Include camera lead-in, 64 m of travel and the full depth of the markers.
        inside = (
            (low[:, 0] < 3)
            & (high[:, 0] > -3)
            & (low[:, 1] <= 5.3)
            & (high[:, 1] >= -76.2)
        )
        above = inside & (high[:, 2] >= 0)
        if above.any():
            bottom = low[above, 2].min()
            check(
                bottom > 3,
                f"{ob.name} enters the 6 m by 3 m clearance at Z {bottom:.4f}",
            )
            nearest = min(nearest, bottom)
    check(np.isfinite(nearest), "Expected overhead roots")
    print(
        f"Clear 6 m by 3 m corridor, {triangles:,} scenery triangles, overhead Z at least {nearest:.3f} m"
    )


def landmarks(scene):
    """Caps, bells and ferns must clear the wood and one another."""
    vaults = (
        "Entrance",
        "West root",
        "Crossing",
        "East root",
        "Last bend",
        "Final arch",
    )
    plants = [
        o.name
        for o in scene.objects
        if o.type == "MESH"
        and (
            {"Bell", "Red"}.intersection(o.data.materials.keys())
            or "curl" in o.name.lower()
        )
    ]
    check(len(plants) == 19, "Expected seven red caps, six bell groups and six curls")
    shapes = {}
    for name in (*vaults, *plants):
        ob = scene.objects[name]
        check(ob.visible_get() and not ob.hide_render, f"Missing landmark {name}")
        tree = BVHTree.FromPolygons(
            mesh_points(ob).tolist(), [tuple(p.vertices) for p in ob.data.polygons]
        )
        if name in plants:
            for other, surface in shapes.items():
                check(not tree.overlap(surface), f"{name} cuts through {other}")
        shapes[name] = tree
    print("19 landmarks clear the six vaults and each other")


def setup(scene):
    check(scene.camera and len(bpy.data.cameras) == 1, "Expected one chase camera")
    check(
        scene.frame_current == scene.frame_start == 1 and scene.frame_end == 480,
        "Travel range",
    )
    check(scene.render.fps / scene.render.fps_base == FPS == 60, "Frame rate")
    close(list(LANES.values()), [2, 0, -2], "Lane centers in screen order")
    render = scene.render
    close(
        (
            render.resolution_x / render.resolution_y,
            render.pixel_aspect_x / render.pixel_aspect_y,
        ),
        (9 / 16, 1),
        "Portrait framing",
    )
    camera = scene.camera
    check(
        camera.data.type == "PERSP" and camera.data.sensor_fit == "VERTICAL",
        "Camera fit",
    )
    close(
        [
            camera.data.lens,
            camera.data.sensor_height,
            camera.data.shift_x,
            camera.data.shift_y,
        ],
        [30, 36, 0, 0],
        "Lens and sensor",
    )
    check(
        not (camera.data.animation_data or render.use_border),
        "Variable or cropped framing",
    )
    track = scene.objects[DOLLY]
    check(track == camera.parent == scene.objects[ACTOR].parent, "Shared travel parent")
    close(scene.objects[ACTOR].matrix_world.translation, (0, 0, 0), "Opening lane")
    (curve,) = track.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
    check(
        curve.data_path == "location"
        and curve.array_index == 1
        and not curve.modifiers
        and all(k.interpolation == "LINEAR" for k in curve.keyframe_points),
        "Use linear Y travel",
    )
    close(
        [tuple(k.co) for k in curve.keyframe_points],
        [(1, 0), (481, -64)],
        "Travel keys",
    )
    check(
        {m.name: m.frame for m in scene.timeline_markers}
        == {f"{d} m | {name.replace('-', ' ')}": frame(d) for name, d in STOPS.items()}
        and not any(m.camera for m in scene.timeline_markers),
        "Five marked stops without camera cuts",
    )
    for view in ("Layout", "Animation"):
        spaces = [
            a.spaces.active for a in bpy.data.screens[view].areas if a.type == "VIEW_3D"
        ]
        check(
            spaces and all(v.region_3d.view_perspective == "CAMERA" for v in spaces),
            view,
        )
    check(
        bpy.data.collections[GUIDES].hide_render
        and bpy.context.view_layer.layer_collection.children[GUIDES].hide_viewport,
        "Keep the opening portrait free of sight markers",
    )


def first_hits(scene, graph, markers):
    """Verify low, middle and high sightlines meet the intended marker first."""
    origin = scene.camera.matrix_world.translation
    rays = 0
    for ob in markers:
        for x in (-0.14, 0, 0.14):
            for z in (0.06, 0.48, 0.83):
                delta = ob.matrix_world @ Vector((x, 0, z)) - origin
                hit, _, _, _, target, _ = scene.ray_cast(
                    graph, origin, delta.normalized(), distance=delta.length
                )
                check(
                    hit and target == ob,
                    f"{ob.name} blocked at frame {scene.frame_current} by {target}",
                )
                rays += 1
    return rays


def views(scene, actor, graph, xyz, bounds):
    rays = 0
    camera = scene.camera
    orientation = np.array(camera.matrix_world.to_3x3())
    close(
        np.degrees(camera.rotation_euler[:]), [84.5, 0, 180], "Fixed viewing direction"
    )
    follow = camera.constraints[FOLLOW]
    check(
        follow.target == actor and follow.influence == 0.625 and not follow.mute,
        "Side follow",
    )
    markers = [scene.objects[f"12 m | {k}"] for k in LANES]
    check(set(markers) == set(bpy.data.collections[GUIDES].objects), "Three markers")
    boxes = []
    for marker, x in zip(markers, LANES.values()):
        check(marker.visible_get() and not marker.hide_render, "Hidden guide")
        v = mesh_points(marker)
        close(
            [v.min(axis=0), v.max(axis=0)],
            [[x - 0.2, -12.2, 0], [x + 0.2, -11.8, 0.9]],
            marker.name,
        )
        boxes.append(np.array(list(product(*zip(v.min(axis=0), v.max(axis=0))))))
    for lane, x in LANES.items():
        scene.frame_set(1)
        actor.location.x = x
        bpy.context.view_layer.update()
        silhouette = projection(camera, graph, scene.render, xyz + [x, 0, 0])
        envelope = projection(camera, graph, scene.render, bounds + [x, 0, 0])
        extent = np.ptp(silhouette, axis=0)[1]
        feet = silhouette[xyz[:, 2] < 0.002, 1]
        margin = min(envelope.min(), 1 - envelope.max())
        check(margin > 0.05 and 0.18 <= extent <= 0.22, f"{lane} framing")
        check(0.84 < feet.min() <= feet.max() < 0.88, "Foot placement")
        guides = [projection(camera, graph, scene.render, b) for b in boxes]
        check(np.min(guides) > 0.05 and np.max(guides) < 0.95, "Target clipping")
        check(
            all(a[:, 0].max() < b[:, 0].min() for a, b in pairwise(guides)),
            "Target overlap",
        )
        gap = envelope[:, 1].min() - np.max(guides, axis=(0, 1))[1]
        check(gap > 0.05, "Ottie could hide the targets")
        print(
            f"{lane}: {extent:.2%} tall, soles {feet.min():.2%} to {feet.max():.2%} down, "
            f"{margin:.2%} minimum border, {gap:.2%} vertical gap to guides"
        )
        if x:
            follow.influence = 0
            bpy.context.view_layer.update()
            fixed = projection(camera, graph, scene.render, xyz + [x, 0, 0])[:, 0]
            close(camera.matrix_world.translation.x, 0, "Fixed center")
            print(
                f"  Fixed comparison, horizontal extent {fixed.min():.2%} to {fixed.max():.2%}"
            )
            follow.influence = 0.625
            bpy.context.view_layer.update()
        # With constant intrinsics and relative transforms, the projected boxes
        # above apply to every sample. The empty corridor excludes intervening props.
        for f in range(1, frame(LENGTH) + 1):
            scene.frame_set(f)
            y = -(f - 1) * SPEED / FPS
            close(
                camera.matrix_world.translation,
                (x * 0.625, y + 5.3, 2.89),
                f"Camera at {f}",
            )
            close(camera.matrix_world.to_3x3(), orientation, f"Camera aim at {f}")
            for ob, xx, yy in [
                (actor, x, y),
                *zip(markers, LANES.values(), [y - SIGHT] * 3),
            ]:
                close(ob.matrix_world.translation, (xx, yy, 0), f"{ob.name} at {f}")
                close(
                    ob.matrix_world.to_3x3(),
                    np.eye(3),
                    f"{ob.name} scale or rotation at {f}",
                )
            rays += first_hits(scene, graph, markers)
    check(rays == len(LANES) * frame(LENGTH) * len(markers) * 9, "Incomplete ray test")
    print(
        f"Three lanes, frames 1 through 481 including the end key. {rays:,} sightline checks passed."
    )


if __name__ == "__main__":
    check(
        bpy.data.filepath and bpy.app.background,
        "Open the saved grove in background mode",
    )
    scene = bpy.context.scene
    actor = scene.objects[ACTOR]
    setup(scene)
    source(scene, actor)
    trail(scene)
    if scene.name in (SCENE, LIT, PLAYED, ASSEMBLED):
        from check_grove_forest import forest

        forest(scene)
        if scene.name in (LIT, PLAYED, ASSEMBLED):
            from check_grove_light import film

            film(scene)
        if scene.name == PLAYED:
            from check_grove_obstacles import obstacles

            obstacles(scene)
        if scene.name == ASSEMBLED:
            from check_grove_run import assembly

            assembly(scene)
        if scene.name in (PLAYED, ASSEMBLED):
            # The remaining tests measure the empty trail.
            layers = bpy.context.view_layer.layer_collection.children
            layers[HAZARDS].hide_viewport = True
    else:
        landmarks(scene)
    show_guides(bpy.context)
    graph = bpy.context.evaluated_depsgraph_get()
    views(scene, actor, graph, *neutral_points(actor, graph))
