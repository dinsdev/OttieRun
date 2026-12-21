"""Paint a tile of worn honey earth and a fine moss pattern in local UV space."""

import bpy
import numpy as np
from grove_ground import EARTH, MOSS, TINT
from ottie_coat import grid, mix, packed_image, rgb, soft


def wash(u, v, nx, ny, seed):
    """A smooth, repeating field. The tile edges pass through the same brushwork."""
    rng = np.random.default_rng(seed)
    field = rng.random((ny, nx), dtype=np.float32) * 2 - 1
    u, v = u * nx, v * ny
    x, y = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    a, b = soft(0, 1, u - np.floor(u)), soft(0, 1, v - np.floor(v))
    x, y = x % nx, y % ny
    xx, yy = (x + 1) % nx, (y + 1) % ny
    low = field[y, x] * (1 - a) + field[y, xx] * a
    high = field[yy, x] * (1 - a) + field[yy, xx] * a
    return low + b * (high - low)


def honey():
    # One 6 m by 16 m tile. Undulate the brush edges, never the lane centers.
    u, v = grid(1536, 4096)
    x = abs(6 * u - 3)
    drift = wash(u, v, 11, 19, 26)
    ground = wash(u, v, 5, 12, 5)
    a = u + 0.018 * drift + 0.003 * wash(u, v, 72, 112, 27)
    b = v + 0.005 * wash(u, v, 18, 37, 28)
    scuff = wash(a, b, 32, 59, 7)
    clay = wash(a, b, 72, 180, 8)
    sand = wash(a, b, 183, 420, 2)
    tooth = wash(u, v, 591, 1280, 23)
    grit = wash(u, v, 1131, 2221, 31)
    # Three broad sun-polished swaths, with umber left near the banks.
    center = soft(1, 0.05, abs(abs(x - 1) - 1))
    color = mix(
        rgb("d57a38"),
        rgb("ffb858"),
        0.51 + 0.21 * center + 0.14 * ground + 0.10 * drift + 0.13 * scuff,
    )
    uneven = 0.036 * scuff + 0.022 * clay + 0.013 * sand + 0.009 * tooth
    # Taper the margins separately. The last few millimeters return to the
    # color of exposed earth under the moss on both sides.
    edge_noise = wash(u * 0.72, v, 4, 11, 19)
    verge = 0.12 * edge_noise + 0.05 * drift + 1.3 * uneven
    margin = soft(2.36, 3.03, x + verge)
    lip = soft(2.79 - np.clip(verge, -0.13, 0.17), 3.0, x + uneven * 0.67)
    color = mix(color, rgb("84482c"), 0.31 * margin + 0.69 * lip)
    # Two diffuse, darker ridges of less compacted soil. Leave broken flecks
    # in the shoulders so the cores taper into the surrounding ochre.
    dist = abs(x - 1 + 0.006 * clay + 0.008 * sand + 0.005 * tooth)
    width = 0.040 + 0.005 * drift + 0.005 * scuff + 0.005 * sand
    core = soft(1.36, 0, dist / width)
    shoulder = np.exp(-((dist / (0.104 + 0.021 * scuff)) ** 2))
    wear = 0.23 * shoulder + (0.33 + 0.08 * clay + 0.07 * tooth) * core
    color = mix(color, rgb("93482d"), wear)
    speck = 0.038 * clay + 0.039 * sand + 0.048 * tooth + 0.030 * grit
    color *= 1 + (speck * (1 + 0.68 * shoulder + 0.54 * margin))[:, :, None]
    chips = soft(0.55, 0.95, tooth + 0.29 * sand + 0.18 * grit)
    return mix(color, rgb("ffcb75"), chips * (0.07 + 0.23 * shoulder + 0.19 * lip))


def moss():
    # Small clustered dabs, laid across the larger colors painted onto the banks.
    u, v = grid(1024, 1024)
    tufts = wash(u, v, 10, 13, 4)
    a = u + 0.028 * tufts + 0.005 * wash(u, v, 49, 57, 14)
    b = v + 0.021 * wash(u, v, 15, 11, 22)
    tips = wash(a, b, 97, 136, 5)
    broken = wash(a, b, 211, 302, 28)
    grain = wash(u, v, 519, 572, 44)
    bed = wash(a, b, 26, 31, 27)
    value = (
        0.54 + 0.17 * tufts + 0.18 * bed + 0.21 * tips + 0.18 * broken + 0.12 * grain
    )
    return mix(rgb("88a4ac"), rgb("ffffde"), value)


def material(name, image, swatch, strength, relief):
    """Use the same color for the diffuse surface and the soft fill."""
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb(swatch) ** 2.2, 1)
    tree = mat.node_tree
    link = tree.links.new

    def node(node_type, x, y):
        n = tree.nodes.new(node_type)
        n.location = (x, y)
        return n

    dye = node("ShaderNodeVertexColor", -880, 440)
    dye.layer_name = TINT
    paint = node("ShaderNodeTexImage", -900, 200)
    paint.image = image
    paint.extension = "REPEAT"
    paint.interpolation = "Linear"
    color = node("ShaderNodeMixRGB", -515, 355)
    color.blend_type = "MULTIPLY" if name == MOSS else "MIX"
    color.inputs[0].default_value = 1 if name == MOSS else 0.86
    link(dye.outputs["Color"], color.inputs[1])
    link(paint.outputs["Color"], color.inputs[2])
    bump = node("ShaderNodeBump", -515, -50)
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = relief
    link(paint.outputs["Color"], bump.inputs["Height"])
    surface = tree.nodes["Principled BSDF"]
    surface.location = (-200, 380)
    surface.inputs["Roughness"].default_value = 0.92
    surface.inputs["Specular IOR Level"].default_value = 0.11
    surface.inputs["Emission Strength"].default_value = strength
    link(color.outputs[0], surface.inputs["Base Color"])
    link(color.outputs[0], surface.inputs["Emission Color"])
    link(bump.outputs["Normal"], surface.inputs["Normal"])
    depth = node("ShaderNodeGroup", 180, 380)
    depth.node_tree = bpy.data.node_groups["Depth | Sunlit air"]
    output = tree.nodes["Material Output"]
    output.location = (415, 380)
    link(surface.outputs[0], depth.inputs[0])
    link(depth.outputs[0], output.inputs[0])
    tree.nodes.active = paint
    return mat


def palette():
    return (
        material(EARTH, packed_image(EARTH, honey()), "f7a540", 0.29, 0.008),
        material(MOSS, packed_image(MOSS, moss()), "75a73a", 0.19, 0.021),
    )
