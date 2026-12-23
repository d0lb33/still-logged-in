"""How far a take is from the voice the user chose: pitch in semitones, colour of the sound, brightness."""
import ear as E, numpy as np, studio as S
from scipy import signal
import functools
REF = {"Sam": S.RUNS / "cast/Sam_a2.wav"}
def tone(x):
    """Average colour of the voiced part, in bands, without loudness."""
    f = E.pitch(x); v = np.repeat(f > 0, 480)[:len(x)]; y = x[:len(v)][v]
    if len(y) < 4800: return np.zeros(24)
    p = signal.welch(y, 48000, nperseg=2048)[1]; h = np.fft.rfftfreq(2048, 1 / 48000); e = np.geomspace(110, 9000, 25); t = np.array([10 * np.log10(p[(h >= a) & (h < max(b, a + 24))].mean() + 1e-14) for a, b in zip(e[:-1], e[1:])]); return t - t.mean()
@functools.lru_cache
def ref(who, path=None): x = E.V.load(path or REF[who]); return tone(x), E.measure(x)
def drift(x, who, path=None):
    t, m = ref(who, path); a = E.measure(x); return dict(st=12 * np.log2(a["hz"] / m["hz"]) if a["hz"] else 99, colour=float(np.abs(tone(x) - t).mean()), bright=a["bright"] / m["bright"])
