# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy","scipy"]
# ///
"""uv run mix_tune.py: make the calm and chase loops in Art/Sound/Tune from the raw takes.

Calm is take B. Chase is the tense second half of take B's chase, played twice, with only the drums
of take A's chase on top. All the clips share one beat grid, so the same cut point fits them all."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import median_filter
from scipy.signal import butter, istft, sosfiltfilt, stft

root = Path(__file__).resolve().parents[2]
takes, out = root / ".work/sound", root / "Art/Sound/Tune"
RATE, BAR = 48000, 1.6
FIRST = 1.155       # Just before a beat in every take
JOIN = 960          # Samples blended over a loop's join
DRUMS = 0.6         # Take A's drums beside take B's band
# Loudness on a small speaker. The chase has to stand out there too.
CALM, CHASE = -27.0, -24.5


def load(name):
    rate, x = wavfile.read(takes / name)
    assert rate == RATE
    return x.astype(float) / 32768


def loop(x, start, bars):
    a, n = round(start * RATE), round(bars * BAR * RATE)
    y, w = x[a:a + n].copy(), np.linspace(0, np.pi / 2, JOIN)[:, None]
    y[-JOIN:] = y[-JOIN:] * np.cos(w) + x[a - JOIN:a] * np.sin(w)
    return y


def seam(x, start, bars):
    a, n, h = round(start * RATE), round(bars * BAR * RATE), RATE // 2
    if a + n + h > len(x):
        return -1
    p, q = (np.abs(np.fft.rfft(x[k:k + h].mean(1))) for k in (a, a + n))
    return p @ q / (np.linalg.norm(p) * np.linalg.norm(q))


def drums(x):
    """Keep what is short and spread over many pitches. Held notes are the opposite."""
    y = []
    for side in x.T:
        _, _, z = stft(side, RATE, nperseg=2048, noverlap=1536)
        m = np.abs(z)
        held, struck = median_filter(m, (1, 31)), median_filter(m, (31, 1))
        _, s = istft(z * (struck ** 2 / (struck ** 2 + (1.6 * held) ** 2 + 1e-12)), RATE, nperseg=2048, noverlap=1536)
        y.append(s[:len(x)])
    return np.stack(y, 1)


def shape(x, points):
    """Gain by frequency. It wraps around, so a loop stays a loop."""
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    gain = np.interp(np.log(f + 1), np.log([p[0] + 1 for p in points]), [p[1] for p in points])
    return np.fft.irfft(np.fft.rfft(x, axis=0) * 10 ** (gain / 20)[:, None], len(x), axis=0)


def phone(x):
    y = sosfiltfilt(butter(2, 350, "high", fs=RATE, output="sos"), x.mean(1))
    return 20 * np.log10(np.sqrt((y ** 2).mean()))


rms = lambda x: np.sqrt((x ** 2).mean())
calm, chase, other = load("b/calm.wav"), load("b/chase.wav"), load("a/chase.wav")
starts = [FIRST + k * BAR for k in range(15, 17)]
print("seams", " ".join(f"{s:.1f}s:{seam(chase, s, 16):.2f}" for s in starts))
tense = max(starts, key=lambda s: seam(chase, s, 16))
band = loop(chase, tense, 16)
hits = loop(drums(other), tense, 16)
top = 5 * rms(hits)     # Even out the drums before mixing, so the band is not squashed with them
hits = top * np.tanh(hits / top)
hits *= rms(band) / rms(hits) * DRUMS
both = np.vstack([band + hits] * 2)
calm = shape(loop(calm, FIRST, 32), [(0, -6), (90, -4), (250, 0), (900, 2), (6000, 2), (24000, 0)])
both = shape(both, [(0, -9), (90, -6), (250, 0), (800, 4), (5000, 4), (24000, 1)])
print(f"tense half from {tense:.3f} s, seam {seam(chase, tense, 16):.2f}")
for name, x, level in (("calm", calm, CALM), ("chase", both, CHASE)):
    x = x * 10 ** ((level - phone(x)) / 20)
    over = np.abs(x).max()
    if over > .9:       # Round off the few highest peaks instead of turning everything down
        x = np.where(np.abs(x) > .6, np.sign(x) * (.6 + .3 * np.tanh((np.abs(x) - .6) / .3)), x)
    wavfile.write(out / f"{name}.wav", RATE, (x * 32767).round().astype(np.int16))
    print(f"{name}: {len(x) / RATE:.2f} s, on the phone {phone(x):.1f} dB, full {20 * np.log10(rms(x)):.1f} dB, highest peak {over:.2f}, now {np.abs(x).max():.2f}")
