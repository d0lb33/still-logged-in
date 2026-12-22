"""Matter, water, friction and mastering for the first-person game, on top of tools/audio/synth.py.

Everything runs at 44.1 kHz. Struck things are banks of damped modes driven by a short contact
force, creaks are stick-slip pulses through a body, rain is tens of thousands of separate drops."""
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
GAME = HERE.parents[1]
sys.path.insert(0, str(GAME.parent / "tools" / "audio"))

import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402
from scipy.io import wavfile  # noqa: E402
import synth as S  # noqa: E402

SR = S.SR = 44100
TAU = 2 * np.pi
AUDIO = GAME / "audio"
rng = np.random.default_rng(1)


def seed(name):
    """Same name, same sound."""
    global rng
    rng = S.rng = np.random.default_rng(zlib.crc32(name.encode()))


def U(a, b):
    return rng.uniform(a, b)


def N(sec):
    return int(round(sec * SR))


def T(sec):
    return np.arange(N(sec)) / SR


def noise(sec, ch=None):
    return rng.standard_normal(N(sec) if ch is None else (ch, N(sec)))


low, high, band, db = S.low, S.high, S.band, S.db


def env(sec, *points):
    t = T(sec)
    return np.interp(t, [p[0] for p in points], [p[1] for p in points])


def ease(sec, *points):
    """Like env, with rounded corners."""
    e = env(sec, *points)
    k = max(3, N(min(0.012, sec / 20)) | 1)
    w = np.hanning(k + 2)[1:-1]
    return np.convolve(np.pad(e, k // 2, mode="edge"), w / w.sum(), "valid")


def lay(sec, *parts):
    """Lay (seconds, sound, gain) on a mono strip."""
    out = np.zeros(N(sec))
    for at, x, g in parts:
        put(out, x, at, g)
    return out


def put(out, x, at, g=1.0):
    i = N(at)
    if i < 0:
        x, i = x[-i:], 0
    k = min(len(x), len(out) - i)
    if k > 0:
        out[i : i + k] += g * x[:k]


# Struck things
def tap(sec, width, rough=0.3, skid=2.5):
    """Contact force. width in ms sets how hard the two things are, rough how clean they are."""
    x = np.zeros(N(sec))
    n = max(3, int(width * SR / 1000))
    x[:n] = np.hanning(n + 2)[1:-1]
    x /= x.sum()
    k = min(len(x), int(n * skid * 3))
    x[:k] += rough * rng.standard_normal(k) * np.exp(-np.arange(k) / (n * skid)) / np.sqrt(n) * 0.35
    return x


def modal(force, modes):
    out = np.zeros(len(force))
    for f, t60, a in modes:
        if f > SR * 0.45 or f < 20:
            continue
        r = np.exp(-6.91 / (t60 * SR))
        w = TAU * f / SR
        out += a * signal.lfilter([np.sin(w)], [1, -2 * r * np.cos(w), r * r], force)
    return out


def plate(f1, aspect=0.62, count=40, life=0.3, dull=300.0, slope=0.5, loose=0.02):
    """Modes of a flat panel. life is the ring time of the lowest, dull where higher ones start to die."""
    rows = sorted((m * m + (n * aspect) ** 2) / (1 + aspect**2) for m in range(1, 16) for n in range(1, 16))[:count]
    return [(f1 * q * (1 + rng.normal(0, loose)), life / (1 + f1 * q / dull), U(0.35, 1) * rng.choice([-1, 1]) / q**slope) for q in rows]


def bar(f1, count=7, life=0.4, dull=4000.0, slope=0.35, loose=0.03, split=0.004):
    """A free bar or tube: spoons, keys, links, handles. Each mode splits in two, so it beats a little."""
    out = []
    for k in range(1, count + 1):
        q = ((2 * k + 1) / 3.0112) ** 2 * (1 + rng.normal(0, loose))
        for s in (-split, split):
            out.append((f1 * q * (1 + s * U(0.5, 1.5)), life / (1 + f1 * q / dull) * U(0.8, 1.2), U(0.4, 1) / q**slope))
    return out


def loose_modes(lo, hi, count, life, slope=0.0, dull=1e9):
    """Scattered resonances for housings and small mechanisms."""
    f = np.exp(rng.uniform(np.log(lo), np.log(hi), count))
    return [(q, life * U(0.6, 1.4) / (1 + q / dull), U(0.3, 1) * rng.choice([-1, 1]) * (lo / q) ** slope) for q in f]


def strike(sec, modes, width=0.6, rough=0.3, skid=2.5):
    return modal(tap(sec, width, rough, skid), modes)


def unit(x):
    return x / (np.abs(x).max() + 1e-12)


def click(sec=0.06, lo=1200, hi=7000, count=9, life=0.012, width=0.25, rough=0.6):
    return unit(strike(sec, loose_modes(lo, hi, count, life), width, rough))


def latch(size=1.0):
    """A spring bolt: scrape, snap, and the plate behind it."""
    a = strike(0.25, loose_modes(700 / size, 5200, 12, 0.03, 0.4), 0.4, 0.7)
    b = strike(0.25, bar(560 / size, 5, 0.09, 1500), 0.7, 0.4)
    return lay(0.3, (0, click(0.05, 1800, 8000, 8, 0.008), 0.25), (U(0.018, 0.03), unit(a), 0.8), (0.03, unit(b), 0.45))


# Friction
def stick(sec, rate, body, jitter=0.12, width=0.35, level=None, grain=0.35):
    """Stick-slip. rate(t) is slips per second; body the modes of the thing that is groaning."""
    f = np.zeros(N(sec))
    t = 0.0
    walk = 1.0
    pulse = tap(0.004, width, 0.5)
    while t < sec - 0.006:
        r = max(4.0, float(rate(t)))
        walk = np.clip(walk + rng.normal(0, grain), 0.25, 1.6)
        g = walk * (1.0 if level is None else float(level(t)))
        i = N(t)
        k = min(len(pulse), len(f) - i)
        f[i : i + k] += pulse[:k] * g
        t += max(0.0006, (1 + rng.normal(0, jitter)) / r)
    return modal(f, body)


def scrape(sec, lo, hi, points, grains=900, smooth=0.35):
    """Dry rubbing: noise broken up by the roughness of the surface."""
    x = band(noise(sec), lo, hi)
    g = np.zeros(N(sec))
    for i in rng.integers(0, len(g), int(grains * sec)):
        n = int(U(12, 160))
        g[i : i + n] += (np.hanning(n) * U(0.2, 1.4) ** 2)[: len(g) - i]
    return x * (smooth + g) * ease(sec, *points)


def cloth(sec, points, dark=1.0):
    """Fabric moving. Dull, with soft folds in it."""
    x = band(noise(sec), 160 * dark, 3400 * dark, 1) + 0.35 * band(noise(sec), 1800 * dark, 7000 * dark, 1)
    folds = np.interp(np.linspace(0, 1, N(sec)), np.linspace(0, 1, max(6, int(sec * 26))), rng.uniform(0.15, 1.2, max(6, int(sec * 26))))
    return x * folds * ease(sec, *points)


def whoosh(sec, lo, hi, points):
    """Air pushed by something big."""
    return low(high(noise(sec), lo, 1), hi, 2) * ease(sec, *points)


# Water
def bubble(f, life=0.03, rise=0.12):
    """A ringing air bubble, which is what a drip really is."""
    t = T(life * 5)
    p = TAU * np.cumsum(f * (1 + rise * np.minimum(t / life, 1.5))) / SR
    return np.sin(p) * np.exp(-t / life) * (1 - np.exp(-t * 2500))


def drop(hard=1.0):
    """One raindrop on a hard wet thing."""
    n = N(0.022)
    x = band(rng.standard_normal(n), U(900, 2600) * hard, U(4200, 11000) * hard, 1) * np.exp(-np.arange(n) / SR * U(260, 900))
    if rng.random() < 0.35:
        b = bubble(U(1400, 5200), U(0.002, 0.005))[:n]
        x[: len(b)] += b * U(0.4, 1.6)
    return x


def squelch(sec, points, size=1.0, count=60):
    """Water squeezed out of a shoe: small bubbles and a wet, broken hiss."""
    out = band(noise(sec), 500 / size, 4200 / size, 1)
    gate = np.clip(low(noise(sec), 90) * 9 + 0.35, 0, 1.4)
    out *= gate * 0.5
    e = ease(sec, *points)
    out *= e
    for _ in range(int(count * sec / 0.2)):
        at = U(0, sec - 0.03)
        put(out, bubble(U(420, 2600) / size, U(0.0015, 0.006), U(0.03, 0.2)), at, U(0.1, 0.8) ** 2 * e[N(at)] * 1.1)
    return out


# Loops. Everything here wraps.
def ring_noise(sec, shape, ch=2):
    return S.coloured(sec, shape, ch)


hump = S.hump


def drift(sec, rate, lo=0.0, hi=1.0):
    """Slow wandering between lo and hi. It joins up with itself."""
    n = N(sec)
    k = max(3, int(round(sec * rate)))
    f = np.zeros(2049, complex)
    f[1 : min(k + 1, 2049)] = rng.standard_normal(min(k, 2048)) + 1j * rng.standard_normal(min(k, 2048))
    y = np.fft.irfft(f, 4096)
    y = 0.5 + 0.5 * np.clip(y / (2.2 * y.std()), -1, 1)
    return lo + (hi - lo) * np.interp(np.arange(n) / n * 4096, np.arange(4097), np.append(y, y[0]))


def tone(sec, f, phase=None):
    """A steady hum that closes on itself."""
    return np.sin(TAU * round(f * sec) / sec * T(sec) + (U(0, TAU) if phase is None else phase))


def scatter(sec, rate, bank, gain=lambda: 1.0, pan=lambda: 0.0, density=None, ch=2):
    """Throw grains from a bank at random times around the loop."""
    n = N(sec)
    out = np.zeros((ch, n + max(len(b) for b in bank)))
    count = rng.poisson(rate * sec)
    at = rng.integers(0, n, count)
    if density is not None:
        at = at[rng.random(count) < density[at]]
    which = rng.integers(0, len(bank), len(at))
    for i, w in zip(at, which):
        b = bank[w]
        g = gain()
        if ch == 1:
            out[0, i : i + len(b)] += b * g
        else:
            a = (pan() + 1) * np.pi / 4
            out[0, i : i + len(b)] += b * (g * np.cos(a))
            out[1, i : i + len(b)] += b * (g * np.sin(a))
    tail = out[:, n:]
    out[:, : tail.shape[1]] += tail
    return out[:, :n]


def fold(x, sec):
    """Wrap whatever runs past the end back to the start."""
    n = N(sec)
    x = np.atleast_2d(x)
    out = np.zeros((x.shape[0], n))
    for i in range(0, x.shape[1], n):
        part = x[:, i : i + n]
        out[:, : part.shape[1]] += part
    return out


def shape(x, gain):
    """Filter a loop by a curve of frequency, without a seam."""
    f = np.fft.rfftfreq(x.shape[-1], 1 / SR)
    g = gain(np.maximum(f, 1.0))
    g[0] = 0
    return np.fft.irfft(np.fft.rfft(x) * g, x.shape[-1])


def lp(f0, order=2):
    return lambda f: 1 / np.sqrt(1 + (f / f0) ** (2 * order))


def hp(f0, order=2):
    return lambda f: 1 / np.sqrt(1 + (f0 / f) ** (2 * order))


def bp(a, b, order=2):
    return lambda f: hp(a, order)(f) * lp(b, order)(f)


def norm(x):
    return x / (x.std() + 1e-12)


# Mastering
def loudness(x):
    x = np.atleast_2d(x)
    keep, S.SR = S.SR, 48000
    try:
        return S.loudness(signal.resample_poly(x, 160, 147, axis=-1))
    finally:
        S.SR = keep


def level50(x):
    """Loudest 50 ms, in dB. Loudness meters miss things this short."""
    w = N(0.05)
    x = np.atleast_2d(x)[0] if np.ndim(x) == 1 else np.asarray(x).mean(0)
    if len(x) < w:
        x = np.pad(x, (0, w - len(x)))
    c = np.cumsum(np.concatenate([[0], x * x]))
    return 10 * np.log10(((c[w:] - c[:-w]) / w).max() + 1e-12)


def master_loop(x, lufs, ceiling=-2.0, floor=28):
    x = np.atleast_2d(x)
    x = shape(x, hp(floor, 2))
    pad = N(0.5)
    for _ in range(3):
        x = x * db(lufs - loudness(np.concatenate([x, x[:, :SR]], 1)))
        w = np.concatenate([x[:, -pad:], x, x[:, :pad]], 1)
        x = S.limit(w, ceiling)[:, pad:-pad]
    return x - x.mean(axis=1, keepdims=True)


def master_piece(x, lufs, ceiling=-2.0, tail=1.5):
    x = high(x, 28)
    for _ in range(3):
        x = S.limit(x * db(lufs - loudness(x)), ceiling)
    x[:, -N(tail) :] *= np.cos(np.linspace(0, np.pi / 2, N(tail))) ** 2
    x[:, :64] *= np.linspace(0, 1, 64)
    return x


def master_shot(x, level=-18.0, ceiling=-2.5, floor=32, trim=-62.0, fade=0.012):
    """Mono, no rumble or offset, matched by its loudest 50 ms, silent at both ends."""
    x = high(np.pad(np.asarray(x, float), (0, N(0.05))), floor)
    x = x * db(level - level50(x))
    top = db(ceiling)
    if np.abs(x).max() > top:
        x = S.limit(np.stack([x, x]), ceiling)[0]
    loud = np.nonzero(np.abs(x) > db(trim))[0]
    x = x[max(0, loud[0] - 22) : min(len(x), loud[-1] + N(0.01))]
    a, b = 22, min(N(fade), len(x) // 4)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return x


def pcm(x):
    d = np.random.default_rng(3)
    dither = (d.random(x.shape) - d.random(x.shape)) / 32768
    return (np.clip(x + dither, -1, 1) * 32767).astype(np.int16)


def write(path, x, kbps=None):
    """CAF for sounds that must start at once, AAC for long ones."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    x = np.atleast_2d(x)
    assert np.isfinite(x).all() and np.abs(x).max() < 1, path
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        if kbps:
            wavfile.write(f.name, SR, x.T.astype(np.float32))
            args = ["-f", "m4af", "-d", "aac", "-b", str(kbps * 1000), "-q", "127", "-s", "0"]
        else:
            wavfile.write(f.name, SR, pcm(x).T)
            args = ["-f", "caff", "-d", "alac"]
        subprocess.run(["afconvert", *args, f.name, str(path)], check=True, capture_output=True)
