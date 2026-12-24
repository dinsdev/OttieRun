# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy","scipy"]
# ///
"""uv run sound_demo.py: a pretend run with take B and every finished sound, timed the way the game would."""
import numpy as np
from pathlib import Path
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
s = Path(__file__).resolve().parents[2] / "Art/Sound"; R = 48000; N = 44 * R; mix = np.zeros((N, 2)); used = {}
def load(p):
    r, x = wavfile.read(p); assert r == R, p; x = x.astype(float) / 32768
    return np.repeat(x.reshape(len(x), -1), 2, 1)[:, :2] if x.ndim == 1 or x.shape[1] == 1 else x
def play(t, name, gain=0):
    d = "Stings" if name in ("gives-up", "tag", "new-best") else "Effects"
    files = [s / d / f"{name}.wav"] if (s / d / f"{name}.wav").exists() else sorted((s / d).glob(f"{name}-[0-9].wav"))
    k = used.get(name, 0); used[name] = k + 1; x = load(files[k % len(files)]) * 10 ** (gain / 20)
    a = int(t * R); x = x[:N - a]; mix[a:a + len(x)] += x
t = np.arange(N) / R; START, HIT, SAFE, HIT2, TAG = 3.0, 15.0, 21.0, 32.2, 36.4
two = lambda x: np.vstack([x, x])[:N]
calm, chase = two(load(s / "Tune/calm.wav")), two(load(s / "Tune/chase.wav"))
near = np.interp(t, [0, HIT, HIT + .08, SAFE + .4, SAFE + .8, HIT2, HIT2 + .08, 44], [0, 0, 1, 1, 0, 0, 1, 1])[:, None]
tune = calm * np.cos(near * np.pi / 2) + chase * np.sin(near * np.pi / 2)
muffled = sosfilt(butter(2, 700, fs=R, output="sos"), tune, axis=0)
opening = np.interp(t, [0, START, START + .3, 44], [1, 1, 0, 0])[:, None]
vol = np.interp(t, [0, 1, START, START + .3, SAFE, SAFE + .1, SAFE + 1.2, SAFE + 1.8, TAG, TAG + .05, 44], [0, .25, .25, .6, .6, .3, .3, .6, .6, 0, 0])[:, None]
mix += (muffled * opening + tune * (1 - opening)) * vol
play(0, "forest"); play(START, "tap")
for at in (5.0, 9.4, 13.0, 18.2, 25.0, 29.4): play(at, "jump"); play(at + .72, "land")
for at in (7.2, 17.0, 27.4): play(at, "slide")
for at in (6.2, 8.4, 11.2, 12.0, 16.2, 19.6, 24.0, 26.3, 30.6, 34.0): play(at, "dodge")
play(HIT, "hit-wood"); play(HIT + .15, "luna"); play(SAFE, "gives-up", -4)
play(HIT2, "hit-leaves"); play(HIT2 + .15, "luna"); play(TAG, "hit-wood"); play(TAG + .35, "pat"); play(TAG + .35, "tag"); play(TAG + 3.2, "new-best")
print("peak before limiting", round(float(np.abs(mix).max()), 2)); mix *= min(1, .93 / np.abs(mix).max())
out = Path(__file__).resolve().parents[2] / ".work/sound"; out.mkdir(parents=True, exist_ok=True)
wavfile.write(out / "demo.wav", R, (mix * 32767).astype(np.int16))
