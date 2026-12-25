# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy","scipy"]
# ///
"""uv run Art/Tools/build_pickup_sounds.py: make the sounds of the strawberries, the jar and the fireflies.

Codex made none of these. The berry is cut from the finished clips in Art/Sound/Effects. The jar and the
fireflies are drawn note by note in D major, the key of the tune."""
import numpy as np
from build_trail_sounds import R, band, ends, even, knock, land, lay, leafy, pitch, save

dice = np.random.default_rng(13)


def bell(hertz, last, seconds, start=.002):
    """A small glass bell: a note and the higher ones a cup rings with, which die away sooner."""
    t = np.arange(int(seconds * R)) / R
    y = sum(gain * np.sin(2 * np.pi * hertz * many * t) * np.exp(-t / (last * long))
            for many, gain, long in ((1, 1, 1), (2.76, .35, .45), (5.40, .12, .2)))
    return y * np.clip(t / start, 0, 1)


def berry(i):
    """A soft, round pop. It comes up to ten times a second, so there is hardly any of it."""
    t = np.arange(int(.075 * R)) / R
    high = (587, 554, 622, 587)[i]
    # A drop of juice: a note that jumps up as it goes.
    drop = np.sin(2 * np.pi * np.cumsum(high * (1 + .55 * (1 - np.exp(-t / .018)))) / R) * np.exp(-t / .017)
    skin = band(pitch(land[i], 1.7), 300, 2500)[: int(.05 * R)]
    leaf = band(cut_leaf(i), 1500, 6000)
    return ends(lay(.085, (0, .9, even(ends(drop, .003, .02))), (0, .35, even(ends(skin, .004, .03))), (.004, .12, even(leaf))), .002, .03)


def cut_leaf(i):
    a = int((.12 + .11 * i) * R)
    return ends(leafy[i % 3][a:a + int(.05 * R)], .01, .03)


def jar():
    """The lid pops off and the light streams out, five notes up through D major."""
    pop = pitch(knock, 1.2)
    notes = [(.05 + .055 * k, .8 - .07 * k, bell(hertz, .30, 1.0)) for k, hertz in enumerate((1174.7, 1480, 1760, 2349.3, 2960))]
    wings = band(even(pitch(leafy[0], 1.5)), 2500, 9000)[: int(.5 * R)]
    return ends(lay(1.15, (0, .5, even(pop)), (.05, .16, ends(wings, .12, .3)), *notes), .001, .35)


def fireflies(seconds=6.0):
    """Tiny glints, high and scattered, over a breath of air. It loops, and it goes on for eight seconds a time."""
    n = int(seconds * R)
    y = np.zeros(n)
    notes = (1174.7, 1318.5, 1480, 1760, 1975.5, 2349.3)
    for k in range(int(seconds * 7)):
        at, gain = (k + dice.uniform(0, .8)) / 7, dice.uniform(.25, 1)
        note = bell(dice.choice(notes), .16, .7, .02)
        np.add.at(y, (int(at * R) + np.arange(len(note))) % n, gain * note)
    t = np.arange(n) / R
    air = np.tile(band(dice.standard_normal(n), 2500, 7000), 3)
    air = band(air, 2500, 7000)[n:2 * n] * (1 + .5 * np.sin(2 * np.pi * 3 * t / seconds * 4)) / 2
    return even(y) + .10 * even(air)


if __name__ == "__main__":
    for i in range(4):
        save(f"berry-{i + 1}", berry(i), -30)
    save("jar", jar(), -22)
    save("fireflies", fireflies(), -36)
