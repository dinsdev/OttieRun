"""Subdivision-aware grooming. Use parent and hair local spaces throughout."""

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def arr(data, field="vector", dtype=np.float32):
    result = np.empty((len(data), 3), dtype=dtype)
    data.foreach_get(field, result.ravel())
    return result


def bind(hair, mesh, nt):
    """Recover exact evaluated substrate triangles under the buried groom roots."""
    mesh.calc_loop_triangles()
    co = arr(mesh.vertices, "co").astype(np.float64)
    tri = arr(mesh.loop_triangles, "vertices", np.int32)
    tree = BVHTree.FromPolygons(co.tolist(), tri.tolist(), all_triangles=True)
    normal = arr(hair.data.attributes["Coat Normal"].data)
    root = arr(hair.data.position_data)[::4].astype(np.float64) + 0.0003 * normal
    indices = np.fromiter(
        (tree.find_nearest(p)[2] for p in root.tolist()), np.int32, len(root)
    )
    a, b, c = co[tri[indices]].transpose(1, 0, 2)
    e, f, off = b - a, c - a, root - a
    face = np.cross(e, f)
    weight = face / np.sum(face**2, axis=1, keepdims=True)
    u = np.sum(np.cross(off, f) * weight, axis=1)
    v = np.sum(np.cross(e, off) * weight, axis=1)
    weights = np.column_stack([1 - u - v, u, v]).clip(0, 1)
    weights /= weights.sum(axis=1, keepdims=True)
    # Use the original smooth normal attribute, so bind storage needs 4 float3s.
    for key, vals in (
        ("Anchor vertices", tri[indices]),
        ("Anchor weights", weights),
        ("Rest anchor", root),
        ("Rest tangent", e),
    ):
        layer = hair.data.attributes.new(key, "FLOAT_VECTOR", "CURVE")
        layer.data.foreach_set("vector", np.ascontiguousarray(vals, np.float32).ravel())
    point_count = len(mesh.vertices)
    mod = hair.modifiers.new("Comb follows skin", "NODES")
    mod.node_group = nt
    getattr(
        mod.properties.inputs, nt.interface.items_tree["Surface"].identifier
    ).value = hair.parent
    getattr(
        mod.properties.inputs, nt.interface.items_tree["Bind vertices"].identifier
    ).value = point_count


def nodes(rest_surface=False):
    """Read the bound frame from stored attributes, or from a neutral surface."""
    nt = bpy.data.node_groups.new("Groom | Follow skin", "GeometryNodeTree")
    nt.is_modifier = True
    for name, kind, direction in (
        ("Geometry", "Geometry", "INPUT"),
        ("Surface", "Object", "INPUT"),
        ("Bind vertices", "Int", "INPUT"),
        ("Geometry", "Geometry", "OUTPUT"),
        *([("Rest surface", "Object", "INPUT")] if rest_surface else []),
    ):
        nt.interface.new_socket(
            name=name, in_out=direction, socket_type="NodeSocket" + kind
        )

    def new(kind, x, y, *args, **values):
        node = nt.nodes.new(kind)
        node.location = (x, y)
        for key, val in values.items():
            setattr(node, key, val)
        for i, arg in enumerate(args):
            if arg is None:
                continue
            if isinstance(arg, bpy.types.NodeSocket):
                nt.links.new(arg, node.inputs[i])
            else:
                node.inputs[i].default_value = arg
        return node.outputs

    def named(attr, x, y):
        return new(
            "GeometryNodeInputNamedAttribute", x, y, attr, data_type="FLOAT_VECTOR"
        )[0]

    def vec(op, x, y, a, b):
        return new("ShaderNodeVectorMath", x, y, a, b, operation=op)[0]

    group = new("NodeGroupInput", -1680, 1100)
    skin = new("GeometryNodeObjectInfo", -1470, 960, group["Surface"])["Geometry"]
    vertices = new(
        "ShaderNodeSeparateXYZ", -1020, 310, named("Anchor vertices", -1260, 310)
    )
    weights = new(
        "ShaderNodeSeparateXYZ", -790, -850, named("Anchor weights", -1020, -850)
    )
    pos = new("GeometryNodeInputPosition", -1090, 650)[0]
    normal = new("GeometryNodeInputNormal", -1090, -370)[0]

    def sample(field, y, skin=skin):
        val, parts = [], []
        for j in range(3):
            level = y - 230 * j
            idx = new(
                "GeometryNodeSampleIndex",
                -580,
                level,
                skin,
                field,
                vertices[j],
                data_type="FLOAT_VECTOR",
            )[0]
            val.append(idx)
            parts.append(
                new(
                    "ShaderNodeVectorMath",
                    -330,
                    level,
                    idx,
                    None,
                    None,
                    weights[j],
                    operation="SCALE",
                )[0]
            )
        total = vec(
            "ADD", 90, y - 120, vec("ADD", -120, y, parts[0], parts[1]), parts[2]
        )
        return total, val

    pivot, (a, b, _c) = sample(pos, 800)
    n, _ = sample(normal, 10)
    basis = new(
        "FunctionNodeAxesToRotation", 510, -160, n, vec("SUBTRACT", 290, 250, b, a)
    )[0]
    if rest_surface:
        still = new("GeometryNodeObjectInfo", -1470, -1500, group["Rest surface"])
        still = still["Geometry"]
        anchor, (p, q, _r) = sample(pos, -1500, still)
        up, _ = sample(normal, -2300, still)
        along = vec("SUBTRACT", 40, -1500, q, p)
    else:
        anchor = named("Rest anchor", 960, 290)
        up = named("Coat Normal", 40, -630)
        along = named("Rest tangent", 40, -820)
    original = new("FunctionNodeAxesToRotation", 280, -700, up, along)[0]
    inv = new("FunctionNodeInvertRotation", 500, -610, original)[0]
    rot = new("FunctionNodeRotateRotation", 760, -260, inv, basis)[0]
    # Evaluate one rotation and one anchor per curve.
    cap = nt.nodes.new("GeometryNodeCaptureAttribute")
    cap.location = (990, 1040)
    cap.domain = "CURVE"
    for dtype, name, source in (
        ("VECTOR", "Anchor", pivot),
        ("ROTATION", "Frame", rot),
        *([("VECTOR", "Rest", anchor)] if rest_surface else []),
    ):
        cap.capture_items.new(dtype, name)
        nt.links.new(source, cap.inputs[name])
    nt.links.new(group["Geometry"], cap.inputs["Geometry"])
    data = cap.outputs
    offset = vec(
        "SUBTRACT",
        1190,
        370,
        new("GeometryNodeInputPosition", 960, 410)[0],
        data["Rest"] if rest_surface else anchor,
    )
    tip = new("FunctionNodeRotateVector", 1420, 490, offset, data["Frame"])[0]
    placed = new(
        "GeometryNodeSetPosition", 1650, 1040, data[0], None, data["Anchor"], tip
    )[0]
    updated = new(
        "FunctionNodeRotateVector",
        1650,
        690,
        named("Coat Normal", 1420, 720),
        data["Frame"],
    )[0]
    shade = new(
        "GeometryNodeStoreNamedAttribute",
        1880,
        1040,
        placed,
        None,
        "Coat Normal",
        updated,
        domain="CURVE",
        data_type="FLOAT_VECTOR",
    )[0]
    # Simplify or lower subdivision disables the unavailable strand layer cleanly.
    count = new("GeometryNodeAttributeDomainSize", 1500, 1540, skin)["Point Count"]
    mismatch = new(
        "FunctionNodeCompare",
        1760,
        1490,
        count,
        group["Bind vertices"],
        data_type="INT",
        operation="NOT_EQUAL",
    )[0]
    hide = new(
        "GeometryNodeWarning",
        2000,
        1430,
        mismatch,
        "Restore level 2 subdivision for the fine groom",
        warning_type="WARNING",
    )[0]
    visible = new("GeometryNodeSwitch", 2240, 1160, hide, shade, input_type="GEOMETRY")[
        0
    ]
    new("NodeGroupOutput", 2470, 1160, visible)
    return nt
