# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy","scipy"]
# ///
"""uv run build_trail_sounds.py: make the boulder and big log sounds, the peg click and the drum loop for a faster run.

Codex made none of these. Each is cut and layered from its finished clips in Art/Sound/Effects, so they sound like
one family. The drums come from .work/sound/a/chase.wav, the raw take that mix_tune.py uses too."""
from pathlib import Path
import sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, resample_poly, sosfilt, sosfiltfilt

root = Path(__file__).resolve().parents[2]
clips, tune = root / "Art/Sound/Effects", root / "Art/Sound/Tune"
R = 48000
dice = np.random.default_rng(12)


def load(name):
    rate, x = wavfile.read(clips / f"{name}.wav")
    assert rate == R
    return x.astype(float) / 32768


def pitch(x, by):
    """Play it slower and lower, or faster and higher."""
    return resample_poly(x, 100, round(100 * by))


def band(x, low=None, high=None):
    if low:
        x = sosfiltfilt(butter(2, low, "high", fs=R, output="sos"), x)
    return sosfiltfilt(butter(2, high, fs=R, output="sos"), x) if high else x


def ends(x, start=.002, end=.05):
    x, a, b = x.copy(), int(start * R), min(int(end * R), len(x) // 2)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.cos(np.linspace(0, np.pi, b)) / 2 + .5
    return x


def lay(length, *parts):
    y = np.zeros(int(length * R))
    for at, gain, x in parts:
        a = int(at * R)
        n = min(len(x), len(y) - a)
        y[a:a + n] += gain * x[:n]
    return y


def even(x):
    return x / np.abs(x).max()


def cut(x, at, length, fade=.4):
    a = int(at * R)
    return ends(x[a:a + int(length * R)], .004, length * fade)


def ring(x, *tones):
    """What a hollow log does to a knock: a few low notes that die away at once."""
    y = np.zeros(len(x))
    for hertz, gain, last in tones:
        t = np.arange(int(last * 3 * R)) / R
        y += gain * np.convolve(x, np.sin(2 * np.pi * hertz * t) * np.exp(-t / last))[:len(x)]
    return y


def loud(x):
    """The loudest tenth of a second on a small speaker, in dB."""
    n = min(R // 10, len(x) // 2)
    small = sosfilt(butter(2, 350, "high", fs=R, output="sos"), x)
    return 10 * np.log10(np.convolve(small ** 2, np.ones(n) / n, "valid").max() + 1e-12)


def save(name, x, level):
    x = x * 10 ** ((level - loud(x)) / 20)
    over = np.abs(x).max()
    if over > .89:
        x *= .89 / over
    wavfile.write(clips / f"{name}.wav", R, (x * 32767).round().astype(np.int16))
    print(f"{name:14} {len(x) / R:5.2f} s, on the phone {loud(x):6.1f} dB, peak {np.abs(x).max():.2f}")


wood = [even(load(f"hit-wood-{i}")) for i in (1, 2, 3)]
land = [even(load(f"land-{i}")) for i in (1, 2, 3, 4)]
leafy = [even(load(f"slide-{i}")) for i in (1, 2, 3)]
whoosh = [even(load(f"jump-{i}")) for i in (1, 2, 3)]
leaves = [even(load(f"hit-leaves-{i}")) for i in (1, 2, 3)]
knock = even(load("tap"))


def rolling(seconds=5.0, turn=1.25):
    """A heavy stone that rolls over packed earth without a break. It leans on its bumps once each turn. It loops."""
    n = int(seconds * R)
    y, bed = np.zeros(n), np.zeros(n)

    def drop(into, at, gain, x):
        np.add.at(into, (int(at * R) + np.arange(len(x))) % n, gain * x)

    # The rumble: so many soft low thumps on top of each other that none stands out.
    for _ in range(int(seconds * 90)):
        stone = band(pitch(land[dice.integers(4)], dice.uniform(.3, .55)), None, 900)
        drop(bed, dice.uniform(0, seconds), dice.uniform(.3, 1), ends(stone, .06, .3))
    # Grit that is ground under it, also without gaps.
    for _ in range(int(seconds * 70)):
        grit = pitch(cut(leafy[dice.integers(3)], dice.uniform(.05, .6), dice.uniform(.06, .16), .9), dice.uniform(.3, .55))
        drop(y, dice.uniform(0, seconds), dice.uniform(.4, 1), ends(grit, .02, .05))
    lean = 1 + .35 * np.sin(2 * np.pi * np.arange(n) / R / turn) + .12 * np.sin(2 * np.pi * 3 * np.arange(n) / R / turn + 1)
    both = (bed / bed.std() + .5 * y / y.std()) * lean
    # Filtered around the join, so the end runs into the start.
    return .5 * np.tanh(.45 * band(np.tile(both, 3), 120, 2200)[n:2 * n])


def drums():
    sys.argv = sys.argv[:1]
    import mix_tune as mix
    # Struck sounds only, twice over, so hardly any note is left that could disagree with the calm tune.
    hits = mix.loop(mix.drums(mix.drums(mix.load("a/chase.wav"))), mix.tense, 16)
    top = 4 * mix.rms(hits)
    hits = top * np.tanh(hits / top)
    # Light hands: the deep hits stay with the chase, and the hiss goes.
    hits = mix.shape(np.vstack([hits] * 2), [(0, -40), (200, -30), (420, -8), (800, 0), (4000, 0), (7000, -8), (24000, -24)])
    hits *= 10 ** ((-32 - mix.phone(hits)) / 20)
    wavfile.write(tune / "pace.wav", R, (hits * 32767).round().astype(np.int16))
    print(f"pace {len(hits) / R:.4f} s, on the phone {mix.phone(hits):.1f} dB, peak {np.abs(hits).max():.2f}")


if __name__ == "__main__":
    save("boulder", rolling(), -21)
    for i, (a, b) in enumerate(((0, 1), (2, 3)), 1):
        save(f"hit-boulder-{i}", ends(np.tanh(2 * even(lay(.8, (0, 1, pitch(wood[a], .52)), (.012, .9, pitch(land[b], .5)),
             (.03, .5, pitch(leaves[i], .62)), (.17, .35, pitch(land[a], .6)), (.31, .2, pitch(land[b], .66))))), end=.3), -17)
    hollow = ((390, 1, .05), (610, .8, .04), (930, .5, .025))
    for i in (1, 2, 3):
        hit = pitch(wood[i - 1], .72)
        save(f"hit-log-{i}", ends(lay(.42, (0, .8, even(hit)), (0, .9, even(ring(lay(.4, (0, 1, hit)), *hollow)))), end=.14), -18)
    for i in (1, 2, 3):
        # Paws that grab at bark, uneven and a little lighter as he gets up.
        parts, at = [], .0
        for k in range(4):
            grab = band(pitch(cut(leafy[(i + k) % 3], .1 + .13 * k, .11, .8), .6), 350, 2600)
            parts += [(at, 1 - .15 * k, even(ends(grab, .012, .09))), (at + .01, .5 - .08 * k, even(pitch(land[(i + k) % 4], 1.2)[:int(.09 * R)]))]
            at += dice.uniform(.1, .15)
        save(f"scramble-{i}", ends(lay(.62, *parts), end=.12), -25)
    for i in range(1, 5):
        # No hard edge anywhere, or it would sound like a click.
        foot = ends(band(pitch(land[(0, 2, 0, 2)[i - 1]], (1.0, 1.05, 1.16, .92)[i - 1]), None, 900)[:int(.13 * R)], .012, .08)
        moss = ends(band(pitch(cut(leafy[i % 3], .1 * i, .09, .8), .7), 400, 2200), .02, .05)
        save(f"moss-step-{i}", ends(lay(.15, (0, 1, even(foot)), (.008, .4, even(moss))), .01, .08), -34)
    for i in (1, 2, 3):
        moss = band(cut(leafy[i - 1], .15, .26, .8), 400, 4200)
        save(f"moss-land-{i}", ends(lay(.34, (0, 1, band(land[i], None, 1500)), (.01, .5, even(moss))), end=.12), -26)
    for i in (1, 2):
        save(f"drop-{i}", ends(band(pitch(whoosh[i], .74), None, 2600)[:int(.42 * R)], .03, .2), -29)
    save("switch", ends(lay(.12, (0, 1, pitch(knock, 1.45)), (.045, .4, pitch(knock, 1.8))), end=.05), -23)
    drums()
