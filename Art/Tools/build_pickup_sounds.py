# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy","scipy"]
# ///
"""uv run Art/Tools/build_pickup_sounds.py: make the sounds of the strawberries and the three powerups.

Codex made none of these. The fireflies, the dewdrop and the running water use no clip at all, only notes and
noise made here. The others mix such notes and noise with pieces cut from the finished clips in Art/Sound/Effects.
The bells and plucks are in D major, the key of the tune.
Give names to make only those, for example `... build_pickup_sounds.py yarn flung-1`."""
import sys

import numpy as np
from build_trail_sounds import (
    R,
    band,
    cut,
    ends,
    even,
    knock,
    land,
    lay,
    leafy,
    leaves,
    pitch,
    save,
    whoosh,
    wood,
)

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


def pluck(hertz, seconds=.5, last=.12):
    """A string stretched over wool: a soft plucked note without a hard edge."""
    t = np.arange(int(seconds * R)) / R
    y = sum(np.sin(2 * np.pi * hertz * k * t) * np.exp(-t * k ** .7 / last) / k ** 1.7 for k in range(1, 7))
    return y * np.clip(t / .004, 0, 1)


def wool(i, seconds=.16):
    """Something soft lands: the thump of a paw without its slap, and a rub of leaves that sounds like yarn."""
    body = band(pitch(land[i % 4], 1.25), 90, 900)
    rub = band(pitch(cut(leafy[i % 3], .1 + .07 * i, .12, .8), .7), 500, 2600)
    return ends(lay(seconds, (0, 1, even(ends(body, .006, .08))), (.004, .3, even(ends(rub, .015, .07)))), .004, .07)


def yarn():
    """He gets the ball: a soft thump on his back, and three plucked notes up while the strand winds tight."""
    notes = [(.05 + .075 * k, .75, pluck(hertz)) for k, hertz in enumerate((587.3, 740, 880))]
    return ends(lay(.8, (0, .8, even(wool(0))), *notes), .002, .25)


def saved():
    """The ball takes the hit: a big soft thump, a springy note that falls, and the strand that runs off."""
    t = np.arange(int(.42 * R)) / R
    spring = np.sin(2 * np.pi * np.cumsum(330 + 260 * np.exp(-t / .07) + 26 * np.sin(2 * np.pi * 15 * t)) / R) * np.exp(-t / .12)
    off = band(pitch(whoosh[1], 1.15), 600, 4500)[:int(.3 * R)]
    return ends(lay(.6, (0, 1, even(wool(1, .2))), (.012, .55, even(ends(spring, .006, .1))), (.05, .3, even(ends(off, .05, .15)))), .002, .2)


def drop(low, high, seconds=.09):
    """One drop of water: a note that rises fast as the bubble closes."""
    t = np.arange(int(seconds * R)) / R
    return ends(np.sin(2 * np.pi * np.cumsum(low + (high - low) * (t / seconds) ** 1.6) / R) * np.exp(-t / (seconds * .35)), .003, .03)


def spray(seconds, low=700, high=6500):
    """Water without a pitch, from noise."""
    return band(dice.standard_normal(int(seconds * R)), low, high)


def splash():
    """He comes down flat in the water, and drops fall back."""
    t = np.arange(int(.55 * R)) / R
    burst = spray(.55) * np.clip(t / .012, 0, 1) * np.exp(-t / .11)
    deep = band(pitch(land[1], .7), 70, 600)
    fall = [(.13 + .07 * k + dice.uniform(0, .03), .32 - .05 * k, even(drop(700 + 130 * k, 1500 + 170 * k))) for k in range(5)]
    return ends(lay(.8, (0, .7, even(burst)), (0, .7, even(ends(deep, .004, .1))), *fall), .002, .2)


def dewdrop():
    """The big drop bursts: one round note that jumps up, and a glass ring that belongs with the jar."""
    return ends(lay(.6, (0, 1, even(drop(587, 1760, .13))), (.06, .35, bell(1760, .12, .5)), (.10, .22, bell(2349.3, .12, .45))), .002, .15)


def water(seconds=4.0):
    """The slide itself: water that rushes along under him, with a gurgle here and there. It loops."""
    n = int(seconds * R)
    three = np.tile(dice.standard_normal(n), 3)
    rush, hiss = band(three, 350, 1500)[n:2 * n], band(three, 1800, 5200)[n:2 * n]
    t = np.arange(n) / R / seconds
    waves = 1 + .22 * np.sin(2 * np.pi * 3 * t) + .16 * np.sin(2 * np.pi * 7 * t + 1.3) + .10 * np.sin(2 * np.pi * 17 * t + .4)
    y = (rush / rush.std() + .45 * hiss / hiss.std()) * waves
    for _ in range(int(seconds * 9)):
        low = dice.uniform(420, 900)
        one = even(drop(low, low * dice.uniform(1.4, 2.1), dice.uniform(.05, .11)))
        np.add.at(y, (int(dice.uniform(0, n)) + np.arange(len(one))) % n, dice.uniform(.5, 1.5) * one)
    return y / y.std()


def flung(i):
    """An obstacle bounces off him: a round wooden bonk with some splash. A hit is dry, lower and has a thud."""
    t = np.arange(int(.18 * R)) / R
    hertz = (392, 440, 494)[i]
    bonk = np.sin(2 * np.pi * np.cumsum(hertz * (1 + .35 * np.exp(-t / .02))) / R) * np.exp(-t / .045)
    bark = band(pitch(wood[i], 1.35), 350, 3000)[:int(.14 * R)]
    wet = spray(.22, 900, 6000) * np.exp(-np.arange(int(.22 * R)) / R / .06)
    return ends(lay(.36, (0, .9, even(ends(bonk, .003, .05))), (0, .4, even(ends(bark, .003, .05))), (.01, .3, even(ends(wet, .006, .08)))), .002, .1)


def shaken():
    """He is on his feet again and shakes the water off."""
    out = [(.055 * k, 1 - .15 * k, even(ends(spray(.05, 1200, 6500), .012, .03))) for k in range(5)]
    return ends(lay(.4, (0, .35, even(ends(band(pitch(leaves[0], 1.3), 900, 5000)[:int(.3 * R)], .02, .15))), *out), .004, .1)


CLIPS = {
    **{f"berry-{i + 1}": (lambda i=i: berry(i), -30) for i in range(4)},
    "jar": (jar, -22), "fireflies": (fireflies, -36),
    "yarn": (yarn, -22), "saved": (saved, -18),
    "dewdrop": (dewdrop, -22), "splash": (splash, -21), "water": (water, -33), "shaken": (shaken, -29),
    **{f"flung-{i + 1}": (lambda i=i: flung(i), -23) for i in range(3)},
}

if __name__ == "__main__":
    for name in sys.argv[1:] or CLIPS:
        make, level = CLIPS[name]
        save(name, make(), level)
