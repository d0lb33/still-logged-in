"""Instruments, rooms and mastering for the game's score and foley. Everything is synthesised here."""
import subprocess
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
ROOT = Path(__file__).resolve().parents[2]
TAU = 2 * np.pi
rng = np.random.default_rng(1954)


def hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def times(seconds):
    return np.arange(int(round(seconds * SR))) / SR


def db(x):
    return 10 ** (x / 20)


# Filters
def low(x, f, order=2):
    return signal.sosfilt(signal.butter(order, min(f, SR * 0.49), "low", fs=SR, output="sos"), x, axis=-1)


def high(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, "high", fs=SR, output="sos"), x, axis=-1)


def band(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, min(hi, SR * 0.49)], "band", fs=SR, output="sos"), x, axis=-1)


def ring(x, f, q):
    b, a = signal.iirpeak(f, q, fs=SR)
    return signal.lfilter(b, a, x, axis=-1)


def moving(x, mask, size=2048):
    """Time-varying filter. mask(freqs[:, None], seconds[None, :]) gives the gain."""
    f, t, z = signal.stft(x, SR, nperseg=size, axis=-1)
    _, y = signal.istft(z * mask(f[:, None], t[None, :]), SR, nperseg=size)
    y = y[..., : x.shape[-1]]
    return np.pad(y, [(0, 0)] * (x.ndim - 1) + [(0, x.shape[-1] - y.shape[-1])])


def white(seconds, channels=None):
    n = int(round(seconds * SR))
    return rng.standard_normal(n if channels is None else (channels, n))


def coloured(seconds, shape, channels=2):
    """Noise with a spectrum given by shape(freq). It repeats without a seam."""
    n = int(round(seconds * SR))
    f = np.fft.rfftfreq(n, 1 / SR)
    z = np.exp(1j * rng.uniform(0, TAU, (channels, len(f)))) * shape(np.maximum(f, 1.0))
    z[:, 0] = 0
    y = np.fft.irfft(z, n)
    return y / (y.std() + 1e-12)


def pink(f):
    return 1 / np.sqrt(f)


def brown(f):
    return 1 / f


def hump(centre, octaves, tilt=0.0):
    return lambda f: np.exp(-0.5 * (np.log2(f / centre) / octaves) ** 2) * f**tilt


def drift(seconds, rate, seed=0):
    """Slow random movement from -1 to 1 that also loops."""
    n = int(round(seconds * SR))
    points = max(4, int(seconds * rate))
    r = np.random.default_rng(seed)
    y = signal.resample(r.uniform(-1, 1, points), 4096)
    return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, 4097), np.append(y, y[0]))


# Shapes
def adsr(n, attack, release, hold=None):
    e = np.ones(n)
    a = min(n, max(1, int(attack * SR)))
    r = min(n, max(1, int(release * SR)))
    e[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return e


def curve(n, points):
    """Piecewise line through (seconds, level)."""
    t = np.arange(n) / SR
    return np.interp(t, [p[0] for p in points], [p[1] for p in points])


def saw(phase, step):
    p = phase % 1.0
    y = 2 * p - 1
    dt = np.broadcast_to(step, p.shape)
    head, tail = p < dt, p > 1 - dt
    q = p / dt
    y = y - np.where(head, 2 * q - q * q - 1, 0)
    q = (p - 1) / dt
    return y - np.where(tail, q * q + 2 * q + 1, 0)


# Instruments. Each returns one or two channels at roughly unit level.
def piano(note, seconds, touch=0.5, felt=True):
    f = hz(note)
    tail = 0.35
    t = times(seconds + tail)
    y = np.zeros((2, len(t)))
    stretch = 0.00035 * (f / 261) ** 1.3
    for n in range(1, 40):
        fn = f * n * np.sqrt(1 + stretch * n * n)
        if fn > (4200 + 5200 * touch if felt else 11000):
            break
        amp = abs(np.sin(np.pi * n * 0.127)) / n ** (1.75 - 0.75 * touch if felt else 1.05)
        body = 5.2 * (220 / f) ** 0.55 / (1 + 0.16 * n)
        decay = 0.72 * np.exp(-t * 3.6 / body) + 0.28 * np.exp(-t * 0.95 / body)
        for side, cents in enumerate((-0.55, 0.62)):
            y[side] += amp * decay * np.sin(TAU * fn * 2 ** (cents / 1200) * t + rng.uniform(0, 0.5))
    y *= 1 - np.exp(-t * (330 + 900 * touch))
    knock = band(white(0.09), 90, 700) * np.exp(-times(0.09) * 70) * (0.5 + touch)
    y[:, : len(knock)] += 0.5 * knock
    y[:, -int(tail * SR) :] *= np.exp(-np.linspace(0, 6, int(tail * SR)))
    y *= 0.62
    pan = np.clip((note - 60) / 60, -0.4, 0.4)
    return y * np.array([[1 - pan * 0.5], [1 + pan * 0.5]])


def strings(note, seconds, attack=1.4, release=1.8, bright=1500, players=8, vibrato=9, bite=0.0):
    f = hz(note)
    t = times(seconds)
    y = np.zeros((2, len(t)))
    for k in range(players):
        rate = rng.uniform(4.7, 5.7)
        depth = vibrato * np.clip((t - 0.35) / 1.1, 0, 1) * rng.uniform(0.6, 1.2)
        wander = 4 * np.interp(t, np.linspace(0, seconds, 9), rng.uniform(-1, 1, 9))
        cents = rng.normal(0, 5) + depth * np.sin(TAU * rate * t + rng.uniform(0, TAU)) + wander
        step = f * 2 ** (cents / 1200) / SR
        voice = saw(np.cumsum(step) + rng.random(), step)
        x = k / (players - 1) if players > 1 else 0.5
        y += voice * np.array([[np.cos(x * np.pi / 2)], [np.sin(x * np.pi / 2)]])
    y /= np.sqrt(players)
    env = adsr(len(t), attack, release)
    swell = low(y, bright, 2) * (0.55 + 0.45 * env) + 0.0
    breath = band(white(seconds, 2), 1400, 5200) * 0.02
    y = (swell + 0.24 * band(y, 380, 720) + breath) * env
    if bite:
        y += bite * low(high(white(seconds, 2), 900), 4500) * np.exp(-t * 38) * 0.5
    return high(y, 0.72 * f) * 0.55


def pizz(note, seconds=1.3, touch=0.6):
    f = hz(note)
    t = times(seconds)
    y = np.zeros(len(t))
    for n in range(1, 18):
        if f * n > 5200:
            break
        y += abs(np.sin(np.pi * n * 0.21)) / n**1.35 * np.sin(TAU * f * n * (1 + 0.0002 * n * n) * t) * np.exp(-t * (2.4 + 1.5 * n + f / 160) * 1.25)
    y += 0.4 * band(white(seconds), 180, 1500) * np.exp(-t * 110) * touch
    return y * (1 - np.exp(-t * 900)) * adsr(len(t), 0.001, 0.08)


def bass(note, seconds=3.4):
    """Upright bass, played with the side of the finger."""
    f = hz(note)
    t = times(seconds)
    y = np.zeros(len(t))
    bend = f * (1 + 0.006 * np.exp(-t * 22))
    phase = TAU * np.cumsum(bend) / SR
    for n in range(1, 13):
        y += (1.0 if n < 3 else 0.62) / n**1.15 * np.sin(n * phase + 0.2 * n) * np.exp(-t * (0.8 + 0.62 * n))
    y += 0.28 * band(white(seconds), 70, 420) * np.exp(-t * 60)
    y += 0.05 * band(white(seconds), 1200, 3600) * np.exp(-t * 140)
    return low(y * (1 - np.exp(-t * 190)) * adsr(len(t), 0.001, 0.4), 1500) * 0.75


def tine(note, seconds, touch=0.5):
    f = hz(note)
    t = times(seconds)
    index = (0.35 + 1.4 * touch) * np.exp(-t * 3.6)
    body = np.sin(TAU * f * t + index * np.sin(TAU * f * t)) + 0.24 * np.sin(TAU * f * 1.0015 * t)
    bell = 0.13 * touch * np.sin(TAU * f * 7.02 * t) * np.exp(-t * 17)
    y = (body * np.exp(-t * (0.55 + f / 700)) + bell) * (1 - np.exp(-t * 600)) * adsr(len(t), 0.001, 0.35)
    sway = 0.32 * np.sin(TAU * 4.1 * t + 0.6)
    return np.stack([y * (1 - sway), y * (1 + sway)]) * 0.6


def vibes(note, seconds=4.5, motor=4.6):
    f = hz(note)
    t = times(seconds)
    y = np.sin(TAU * f * t) * np.exp(-t * 0.95) + 0.2 * np.sin(TAU * f * 3.98 * t) * np.exp(-t * 4) + 0.05 * np.sin(TAU * f * 9.9 * t) * np.exp(-t * 16)
    y *= (1 - np.exp(-t * 420)) * (1 - 0.24 * (0.5 + 0.5 * np.sin(TAU * motor * t))) * adsr(len(t), 0.001, 0.8)
    return np.stack([y, np.roll(y, 23)]) * 0.62


def guitar(note, seconds=3.4, tremolo=5.4, depth=0.55, tone=0.5):
    """Plucked string through a small tremolo amp."""
    f = hz(note)
    period = max(8, int(round(SR / f)))
    turns = int(seconds * f) + 2
    b = low(rng.uniform(-1, 1, period * 3), 1800 + 3200 * tone)[-period:]
    b = b - np.roll(b, max(1, int(period * 0.17)))
    rows = np.empty((turns, period))
    keep = 0.9985 ** (110 / f) * 0.9992
    for k in range(turns):
        rows[k] = b
        b = keep * (0.52 * b + 0.48 * np.roll(b, 1))
    y = rows.ravel()
    # The averaging filter shortens the loop by half a sample. Correct the pitch here.
    actual = SR / (period + 0.48)
    n = int(seconds * SR)
    y = np.interp(np.arange(n) * f / actual, np.arange(len(y)), y)
    t = times(seconds)
    y = np.tanh(1.5 * low(high(y, 95), 3300))
    y *= adsr(n, 0.0015, 0.5)
    sway = 1 - depth * (0.5 + 0.5 * np.sin(TAU * tremolo * t))
    return np.stack([y * sway, np.roll(y, 190) * (1.35 - 0.7 * sway)]) * 0.75


def reed(note, seconds, attack=0.08, release=0.3):
    """Small drawbar organ, the sort that plays while you wait."""
    f = hz(note)
    t = times(seconds)
    v = 0.0021 * np.sin(TAU * 5.9 * t)
    phase = TAU * np.cumsum(f * (1 + v)) / SR
    y = sum(a * np.sin(n * phase) for n, a in ((1, 1), (2, 0.55), (3, 0.3), (4, 0.24), (6, 0.1), (8, 0.06)))
    return y * adsr(len(t), attack, release) * 0.45


def hum(melody, seconds, vowel="m", vibrato=22, breath=0.05, tenor=1.0):
    """One continuous voice. melody is [(start, note)], gliding between notes."""
    t = times(seconds)
    glide = 0.09
    pitch = np.full(len(t), float(melody[0][1]))
    for (_, a), (when, b) in zip(melody, melody[1:]):
        pitch += (b - a) * 0.5 * (1 + np.tanh((t - when) / glide))
    wander = np.interp(t, np.linspace(0, seconds, int(seconds * 7) + 2), rng.normal(0, 6, int(seconds * 7) + 2))
    cents = vibrato * np.sin(TAU * 5.3 * t + 1.1 * np.sin(1.7 * t)) * np.clip(t / 0.7, 0, 1) + wander
    f = hz(pitch) * 2 ** (cents / 1200)
    phase = np.cumsum(f) / SR
    p = phase % 1
    # Rounded glottal pulse. Its slope sets how pressed the voice sounds.
    source = np.where(p < 0.62, np.sin(np.pi * p / 0.62) ** 2, 0) - 0.31
    source = np.diff(source, prepend=0) * SR / f.mean() * 0.16 + 0.5 * source
    source += breath * white(seconds) * (0.4 + 0.6 * (p < 0.6))
    shapes = {
        "m": ((260, 5, 1.0), (1050, 9, 0.09), (2300, 11, 0.05)),
        "oo": ((330, 6, 1.0), (820, 9, 0.3), (2350, 12, 0.05)),
        "ah": ((680, 7, 1.0), (1130, 9, 0.62), (2600, 12, 0.2)),
    }
    y = sum(g * ring(source, c * tenor, q) for c, q, g in shapes[vowel])
    return high(y, 90) * 1.6


def choir(note, seconds, attack=1.8, release=2.2, vowel="oo", singers=6):
    y = np.zeros((2, int(round(seconds * SR))))
    for k in range(singers):
        v = hum([(0, note + rng.normal(0, 0.05))], seconds, vowel, 16, 0.08, rng.uniform(0.93, 1.08))[: y.shape[1]]
        x = (k + 0.5) / singers
        y += v * np.array([[np.cos(x * np.pi / 2)], [np.sin(x * np.pi / 2)]])
    return y * adsr(y.shape[1], attack, release) / np.sqrt(singers) * 1.4


def brass(note, seconds, swell=1.2, power=1.0):
    """Low section with a filter that opens as it gets louder."""
    f = hz(note)
    t = times(seconds)
    y = np.zeros((2, len(t)))
    for k in range(6):
        step = f * 2 ** ((rng.normal(0, 7) - 22 * np.exp(-t * 9)) / 1200) / SR
        v = saw(np.cumsum(step) + rng.random(), step)
        x = k / 5
        y += v * np.array([[np.cos(x * np.pi / 2)], [np.sin(x * np.pi / 2)]])
    env = np.clip(t / swell, 0, 1) ** 1.6 * np.exp(-np.maximum(0, t - swell) * 1.15)
    e = lambda s: np.interp(s, t, env)
    y = moving(y, lambda q, s: 1 / (1 + (q / (160 + 2300 * power * e(s))) ** 4))
    return np.tanh(y * 0.75) * env * adsr(len(t), 0.02, 0.4)


def boom(seconds=4.0, top=78, floor=31, dirt=0.4):
    t = times(seconds)
    f = floor + (top - floor) * np.exp(-t * 7)
    y = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t * 1.25)
    y += dirt * low(white(seconds), 240) * np.exp(-t * 7) * 2.4
    y += dirt * 0.4 * band(white(seconds), 500, 2800) * np.exp(-t * 26)
    return np.tanh(1.5 * y) * (1 - np.exp(-t * 700)) * adsr(len(t), 0.001, 0.6)


def riser(seconds, lo=180, hi=5200, power=2.2):
    x = white(seconds, 2)
    f = lambda s: lo * (hi / lo) ** (s / seconds)
    y = moving(x, lambda q, s: np.exp(-0.5 * (np.log2(np.maximum(q, 1) / f(s)) / 0.55) ** 2))
    t = times(seconds)
    return y * (t / seconds) ** power * adsr(len(t), 0.05, 0.02) * 2.0


def shimmer(note, seconds, spread=0.35):
    t = times(seconds)
    y = np.zeros((2, len(t)))
    for k in range(9):
        f = hz(note + rng.normal(0, spread) + rng.choice([0, 0, 7, 12]))
        a = 0.5 + 0.5 * np.sin(TAU * rng.uniform(0.08, 0.4) * t + rng.uniform(0, TAU))
        x = rng.random()
        y += np.sin(TAU * f * t + rng.uniform(0, TAU)) * a * np.array([[np.cos(x * np.pi / 2)], [np.sin(x * np.pi / 2)]])
    return y * adsr(len(t), seconds * 0.4, seconds * 0.4) / 3


def brush(seconds=0.42, lo=2200, hi=9500, shape=6.0):
    t = times(seconds)
    return band(white(seconds), lo, hi) * (np.sin(np.pi * np.clip(t / seconds, 0, 1) ** 0.42) ** 2) * np.exp(-t * shape) * 1.2


def tick(f=2400, seconds=0.05, q=9):
    t = times(seconds)
    return ring(white(seconds), f, q) * np.exp(-t * 120) * 3


def strike(freqs, seconds, decay, noise=0.3, edge=2500):
    """A struck object. freqs is [(hz, level, damping)]."""
    t = times(seconds)
    y = sum(a * np.sin(TAU * f * t + i) * np.exp(-t * decay * d) for i, (f, a, d) in enumerate(freqs))
    y = y + noise * low(white(seconds), edge) * np.exp(-t * decay * 9)
    return y * (1 - np.exp(-t * 2600)) * adsr(len(t), 0.0004, min(0.05, seconds / 4))


# Space
_rooms = {}


def room(kind):
    if kind in _rooms:
        return _rooms[kind]
    seconds, warmth, early, size = {
        "booth": (0.35, 3200, 0.9, 0.006),
        "kitchen": (0.7, 4600, 0.8, 0.011),
        "cinema": (2.6, 3400, 0.5, 0.03),
        "hall": (4.4, 3000, 0.3, 0.045),
        "pool": (1.8, 5200, 0.6, 0.022),
        "valley": (5.6, 1700, 0.15, 0.09),
        "spring": (2.2, 2600, 0.3, 0.02),
    }[kind]
    r = np.random.default_rng(sum(map(ord, kind)))
    n = int(seconds * 1.25 * SR)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    # High frequencies die first, as they do in a furnished room.
    for lo, hi, life in ((40, 250, 1.12), (250, 1000, 1.0), (1000, 3000, 0.8), (3000, 7500, 0.5), (7500, 15000, 0.28)):
        part = signal.sosfiltfilt(signal.butter(2, [lo, hi], "band", fs=SR, output="sos"), r.standard_normal((2, n)), axis=-1)
        tilt = 1 / (1 + (lo / warmth) ** 2)
        ir += part * np.exp(-6.91 * t / (seconds * life)) * tilt
    ir *= 1 - np.exp(-t / size)
    ir /= np.sqrt((ir**2).sum(axis=1, keepdims=True))
    for k in range(9):
        at = int((size * (0.4 + k * 0.8) + r.uniform(0, size)) * SR)
        for ch in range(2):
            j = at + r.integers(0, int(size * SR * 0.3) + 1)
            if j < n:
                ir[ch, j] += early * 0.32 * r.choice([-1, 1]) * 0.8**k
    if kind == "spring":
        sweep = np.sin(TAU * (300 * t + 900 * t**1.5)) * np.exp(-t * 3.2) * (np.sin(TAU * 13 * t) ** 6)
        ir += 0.02 * sweep
    _rooms[kind] = ir
    return ir


def stereo(x, pan=0.0):
    x = np.asarray(x)
    if x.ndim == 1:
        a = (pan + 1) * np.pi / 4
        return np.stack([x * np.cos(a), x * np.sin(a)]) * 1.19
    return x * np.array([[min(1, 1 - pan)], [min(1, 1 + pan)]])


class Mix:
    """A piece of audio. With loop=True, everything past the end wraps to the start."""

    def __init__(self, seconds, loop=False):
        self.n = int(round(seconds * SR))
        self.loop = loop
        self.dry = np.zeros((2, self.n))
        self.sends = {}

    def _put(self, bus, x, at, gain):
        i = int(round(at * SR))
        n = x.shape[1]
        if self.loop:
            i %= self.n
            while n > 0:
                take = min(n, self.n - i)
                bus[:, i : i + take] += gain * x[:, :take]
                x, n, i = x[:, take:], n - take, 0
        else:
            if i < 0:
                x, n, i = x[:, -i:], n + i, 0
            take = min(n, self.n - i)
            if take > 0:
                bus[:, i : i + take] += gain * x[:, :take]

    def add(self, x, at=0.0, gain=1.0, pan=0.0, wet=0.0, to="hall", dry=1.0):
        x = stereo(x, pan)
        if dry:
            self._put(self.dry, x, at, gain * dry)
        if wet:
            self._put(self.sends.setdefault(to, np.zeros((2, self.n))), x, at, gain * wet)
        return self

    def render(self):
        y = self.dry.copy()
        for kind, bus in self.sends.items():
            ir = room(kind)
            for ch in range(2):
                if self.loop:
                    k = np.zeros(self.n)
                    for i in range(0, ir.shape[1], self.n):
                        part = ir[ch, i : i + self.n]
                        k[: len(part)] += part
                    y[ch] += np.fft.irfft(np.fft.rfft(bus[ch]) * np.fft.rfft(k), self.n)
                else:
                    y[ch] += signal.fftconvolve(bus[ch], ir[ch])[: self.n]
        return y


# Master
def loudness(x):
    """Integrated loudness, BS.1770."""
    shelf = ([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585])
    rlb = ([1, -2, 1], [1, -1.99004745483398, 0.99007225036621])
    y = signal.lfilter(*rlb, signal.lfilter(*shelf, x, axis=-1), axis=-1)
    size, hop = int(0.4 * SR), int(0.1 * SR)
    if y.shape[1] < size:
        y = np.pad(y, ((0, 0), (0, size - y.shape[1])))
    c = np.cumsum(np.pad((y**2).sum(axis=0), (1, 0)))
    at = np.arange(0, y.shape[1] - size + 1, hop)
    p = (c[at + size] - c[at]) / size
    lufs = -0.691 + 10 * np.log10(p + 1e-12)
    p = p[lufs > -70]
    if not len(p):
        return -99.0
    gate = -0.691 + 10 * np.log10(p.mean()) - 10
    p = p[-0.691 + 10 * np.log10(p) > gate]
    return -0.691 + 10 * np.log10(p.mean())


def limit(x, ceiling=-1.2):
    top = db(ceiling)
    up = signal.resample_poly(x, 4, 1, axis=-1)
    peak = np.abs(up).max(axis=0)[: x.shape[1] * 4].reshape(-1, 4).max(axis=1)
    need = np.minimum(1, top / np.maximum(peak, 1e-9))
    from scipy.ndimage import minimum_filter1d, uniform_filter1d

    hold = minimum_filter1d(need, int(0.012 * SR))
    return x * uniform_filter1d(uniform_filter1d(hold, int(0.006 * SR)), int(0.004 * SR))


def tape(x, warmth=1.2):
    """Gentle saturation that keeps the level of quiet passages."""
    return np.tanh(x * warmth) / warmth


def save(x, path, lufs=None, peak=None, rate=160, loop=0.0, ceiling=-1.2, trim=False):
    """Level, limit and encode. loop repeats that many seconds from the start so two players can cross over it."""
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = np.stack([x, x])
    x = x - x.mean(axis=1, keepdims=True)
    if lufs is not None:
        for _ in range(3):
            x = tape(x * db(lufs - loudness(x)), 0.8)
            x = limit(x, ceiling)
    if peak is not None:
        x = x * db(peak) / np.abs(x).max()
    if loop:
        x = np.concatenate([x, x[:, : int(loop * SR)]], axis=1)
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    data = np.clip(x, -1, 1).T.astype(np.float32)
    if path.suffix == ".wav":
        wavfile.write(path, SR, data)
    else:
        codec = ["-c:a", "libmp3lame", "-b:a", f"{rate}k"]
        run = subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0", *codec, str(path)],
            input=data.tobytes(), capture_output=True)
        if run.returncode:
            raise RuntimeError(run.stderr.decode())
    print(f"{path.relative_to(ROOT)}  {x.shape[1] / SR:6.2f}s  {loudness(x):6.1f} LUFS  peak {20 * np.log10(np.abs(x).max() + 1e-9):5.1f} dB", flush=True)
    return x
