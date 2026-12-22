"""Play Ottie's jump or slide against the modeled log or branch at 8 m/s.

Open Ottie-Film-Animation.blend in background and pass `jump` or `slide`. The
obstacle is shifted earlier and later to find how much timing error clears it.
This tests the Blender poses only. Collision shapes and input belong to Phase 3.
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ottie import check, read_values
from check_ottie_rig import positions, show_groom
from grove import FPS, GROVE, SPEED
from grove_obstacles import BRANCH, DRAFT, LOG, OPENING

# Frames, and the frame where the practice bar passes the origin.
CLIPS = {"jump": (LOG, 640, 722, 681.5), "slide": (BRANCH, 764, 824, 793)}
BIN, SPAN = 0.02, 2.0


def profile(xyz, pick, empty):
    """Lowest or highest point in each 2 cm slice along the trail."""
    out = np.full(round(2 * SPAN / BIN), empty)
    i = ((xyz[:, 1] + SPAN) / BIN).astype(int)
    keep = (i >= 0) & (i < len(out))
    pick.at(out, i[keep], xyz[keep, 2])
    return out


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    name, first, last, middle = CLIPS[args[0]]
    source = DRAFT if "draft" in args else GROVE
    with bpy.data.libraries.load(str(source)) as (_, data):
        data.meshes = [name]
    mesh = data.meshes[0]
    xyz = read_values(mesh.vertices, "co", 3)
    jump = args[0] == "jump"
    if jump:
        edge = profile(xyz, np.maximum, -np.inf)
    else:
        edge = profile(xyz[abs(xyz[:, 0]) < OPENING[0] / 2], np.minimum, np.inf)
    show_groom()
    parts = [
        o
        for o in bpy.data.collections["Ottie"].all_objects
        if o.type in {"MESH", "CURVES"} and o.visible_get()
    ]
    frames = np.arange(first, last + 1)
    body, wide = [], 0
    for f in frames:
        bpy.context.scene.frame_set(int(f))
        p = np.concatenate([positions(o) for o in parts])
        wide = max(wide, np.ptp(p[:, 0]))
        body.append(
            profile(p, np.minimum, np.inf) if jump else profile(p, np.maximum, -np.inf)
        )
    # Shift the obstacle in 2 cm steps, 2.5 ms of travel each.
    gaps = {}
    for shift in range(-120, 121):
        worst = np.inf
        for f, line in zip(frames, body):
            at = round(((f - middle) * SPEED / FPS) / BIN) + shift
            moved = np.full_like(edge, -np.inf if jump else np.inf)
            a, b = max(at, 0), min(len(edge) + at, len(edge))
            if a < b:
                moved[a:b] = edge[a - at : b - at]
            both = np.isfinite(moved) & np.isfinite(line)
            if both.any():
                gap = line - moved if jump else moved - line
                worst = min(worst, gap[both].min())
        gaps[shift * BIN / SPEED * 1000] = worst
    clear = [t for t, gap in gaps.items() if 0 < gap < np.inf]
    print(f"{len(parts)} parts with hair, up to {wide:.2f} m wide")
    print(f"{args[0]}: {100 * gaps[0.0]:.1f} cm clear at the planned timing")
    check(gaps[0.0] > 0 and clear, f"Ottie touches the {name}")
    run = [
        t
        for t in clear
        if all(gaps[u] > 0 for u in gaps if min(t, 0) <= u <= max(t, 0))
    ]
    print(
        f"Clear from {run[0]:.0f} to {run[-1]:+.0f} ms around that timing, "
        f"a window of {run[-1] - run[0]:.0f} ms"
    )


if __name__ == "__main__":
    main()
