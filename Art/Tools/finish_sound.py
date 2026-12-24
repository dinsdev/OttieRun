# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy","scipy"]
# ///
"""uv run finish_sound.py: trim each raw clip to its sound, set its level, loop the forest, and write Art/Sound."""
import sys, numpy as np
from pathlib import Path
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt
root = Path(__file__).resolve().parents[2]; raw = root / ".work/sound/raw"; out = root / "Art/Sound"
STINGS = {"gives-up", "tag", "new-best"}
# Loudest tenth of a second in dB on a small speaker, and the longest the sound may be in seconds.
PLAN = {"tap": (-18, .5), "jump": (-25, .5), "land": (-27, .5), "slide": (-28, 1.1), "dodge": (-35, .4), "hit-wood": (-19, .9),
        "hit-leaves": (-22, .9), "luna": (-23, 3), "pat": (-22, .7), "gives-up": (-19, 4), "tag": (-20, 4), "new-best": (-17, 5)}
# Deep sounds vanish on a phone. This much grit adds higher notes that it can play.
GRIT = {"luna": 5, "land": 3, "hit-wood": 3, "pat": 2}
FADE = {"slide": .35, "luna": .5, "hit-leaves": .15}
# Chosen by the blind listening check and the waveforms. The rest go to Spare.
SPARE = {"dodge-2", "luna-1", "tag-2", "new-best-2", "gives-up-1", "forest-2"} | set(sys.argv[1:])
def env(x, r, w=.005):
    n = int(r * w); m = (x ** 2).mean(1); return np.sqrt(np.convolve(m, np.ones(n) / n, "same"))
db = lambda v: 20 * np.log10(max(v, 1e-9))
for p in sorted(raw.glob("*.wav")):
    name, take = p.stem.rsplit("-", 1); r, x = wavfile.read(p); x = x.astype(float) / 32768
    if x.ndim == 1: x = x[:, None]
    if name == "forest":
        f = r; L = 30 * r; o = r + r // 2; f = r; y = x[o:o + L].copy(); w = np.linspace(0, 1, f)[:, None]
        y[-f:] = y[-f:] * np.cos(w * np.pi / 2) + x[o - f:o] * np.sin(w * np.pi / 2)
        y *= 10 ** (-34 / 20) / np.sqrt((y ** 2).mean()); note = "loop"
    else:
        level, longest = PLAN[name]; e = env(x, r); top = e.max()
        start = max(0, int(np.argmax(e > top * 10 ** (-26 / 20))) - int(.004 * r))
        y = x[start:start + int(longest * r)]; e = env(y, r)
        live = np.nonzero(e > top * 10 ** (-45 / 20))[0]; y = y[:min(len(y), live[-1] + int(.03 * r))].copy()
        a, b = int(.002 * r), min(len(y) // 3, int(FADE.get(name, .4 if name in STINGS else .06) * r))
        y[:a] *= np.linspace(0, 1, a)[:, None]; y[-b:] *= (np.cos(np.linspace(0, np.pi, b)) / 2 + .5)[:, None]
        if name not in STINGS: y = y.mean(1, keepdims=True)
        if name == "pat":   # It came out like two knocks. Fur has no hard edge.
            y = sosfiltfilt(butter(2, 700, fs=r, output="sos"), y, axis=0)
        if name in GRIT:
            g = np.tanh(GRIT[name] * y / np.abs(y).max()) * np.abs(y).max()
            y = sosfiltfilt(butter(2, 90, "high", fs=r, output="sos"), y, axis=0) * .5 + sosfiltfilt(butter(2, 250, "high", fs=r, output="sos"), g, axis=0)
        small = sosfiltfilt(butter(2, 350, "high", fs=r, output="sos"), y, axis=0)
        y *= min(10 ** (level / 20) / env(small, r, min(.1, len(y) / r / 2)).max(), .89 / np.abs(y).max())
        peak_at = np.argmax(env(y, r)) / r; bursts = 0; e2 = env(x, r, .02)
        above = e2 > top * 10 ** (-14 / 20); bursts = int((np.diff(above.astype(int)) == 1).sum())
        note = f"began {start/r:.2f}s in the raw clip, loudest {peak_at*1000:.0f} ms in, bursts {bursts}"
    spare = p.stem in SPARE; d = out / ("Spare" if spare else "Stings" if name in STINGS else "Effects"); d.mkdir(parents=True, exist_ok=True)
    kept = [q.stem for q in sorted(raw.glob(f"{name}-[0-9].wav")) if q.stem not in SPARE]
    new = p.stem if spare else name if len(kept) == 1 else f"{name}-{kept.index(p.stem) + 1}"
    wavfile.write(d / f"{new}.wav", r, (np.clip(y, -1, 1) * 32767).round().astype(np.int16))
    print(f"{p.stem:13} -> {d.name}/{new:12} {len(y)/r:5.2f}s peak {db(np.abs(y).max()):6.1f}, {note}")
