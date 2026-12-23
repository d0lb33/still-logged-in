"""Puts a voice in its place, in stereo. No compressor: one gain for a whole run, a slow lift only for words too faint for a phone's speaker, and a soft ceiling."""
import numpy as np, ear as E, voices as V
from scipy import signal
SR = 48000; S = V.S
def ease(x): return np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
def lift(x, floor=-19):
    """Words more than 19 dB under the run's loud ones are raised to that, slowly; silence and breaths are left as they are. -> what was changed at most, dB"""
    e = E.level(x, 14400); top = np.percentile(e, 95); f = E.pitch(x) > 0; f = np.convolve(f, np.ones(25), "same")[:len(e)] > 0; f = np.pad(f, (0, len(e) - len(f))); g = np.where(f & (e < top + floor), np.minimum(top + floor - e, 8), 0); g = signal.filtfilt(*signal.butter(1, 1.2, fs=100), g); y = x * 10 ** (np.interp(np.arange(len(x)) / 480, np.arange(len(g)), g) / 20); return y, float(g.max())
def ceiling(x, at=0.86): a = np.abs(x); return np.where(a > at, np.sign(x) * (at + (1 - at) * np.tanh((a - at) / (1 - at))), x) * 0.98
def ear_pair(x, az):
    """One sound from one direction (radians, right is positive): a little later, softer and duller at the far ear. Half of what a real head does at the bottom, so that it also holds up on a phone's two speakers."""
    s = np.sin(az); far = signal.sosfilt(signal.butter(1, max(1800, 9000 - 6500 * abs(s)), fs=SR, output="sos"), x); d = int(round(0.00063 * abs(s) * SR)); far = np.r_[np.zeros(d), far][:len(x)] * 10 ** (-7.5 * abs(s) / 20); near = x * 10 ** (1.2 * abs(s) / 20); return np.stack([far, near] if s >= 0 else [near, far])
ROOMS = dict(                          # [(delay ms, gain, direction, top Hz)], and the tail: (seconds, gain, top Hz)
    car=([(1.9, .23, .9, 6000), (3.3, .20, -.4, 5200), (4.6, .15, -1.5, 5200), (6.1, .13, 1.55, 4200), (8.7, .10, -2.4, 3200), (11.8, .08, 2.5, 2600), (15.5, .05, -.9, 2200)], (.09, .055, 3200)),
    lobby=([(9, .13, -.7, 6000), (14, .12, .9, 5200), (23, .10, -1.5, 4500), (31, .09, 1.5, 4200), (47, .07, -2.4, 3400), (66, .05, 2.3, 3000)], (1.5, .075, 4200)),
    booth=([(4, .15, -1.1, 5200), (7, .14, 1.2, 4600), (12, .10, -2.2, 3600), (17, .08, 2.0, 3200)], (.32, .07, 3600)),
    stairs=([(5, .15, -1.3, 5600), (8, .14, 1.4, 5200), (16, .11, -.3, 4600), (27, .10, 2.4, 4200), (41, .08, -2.3, 3600), (63, .06, .8, 3200)], (1.9, .085, 4200)),
    room=([(11, .12, -.8, 5200), (19, .12, 1.0, 4600), (33, .10, -1.6, 4000), (52, .08, 1.7, 3400), (77, .07, -2.6, 2800)], (2.2, .10, 3600)),
    close=([(3, .08, -1.0, 5200), (6, .07, 1.2, 4600), (11, .05, -2.0, 3600)], (.35, .030, 3400)),
    street=([(29, .10, -1.3, 2800), (43, .08, 1.4, 2600), (74, .09, -1.6, 2100), (118, .06, 1.6, 1800), (171, .045, -1.4, 1500), (236, .03, 1.2, 1200)], (.7, .030, 2200)))
ROOMS["car_near"], ROOMS["line_near"], ROOMS["street_near"] = ROOMS["car"], ROOMS["close"], ROOMS["street"]
UNDER = dict(car=-11.5, car_near=-14, line_near=-17, close=-17, street=-15, street_near=-17, lobby=-11, booth=-12.5, stairs=-10.5, room=-9.5)          # dB
def bounces(kind): return ROOMS[kind]
def tail(kind, seed=5):
    s, g, top = bounces(kind)[1]; n = int(s * 1.3 * SR); r = np.random.default_rng(seed).standard_normal((2, n)); t = np.arange(n) / SR; o = np.zeros((2, n))
    for lo, hi, life in ((120, 600, 1), (600, 2000, .85), (2000, top, .6)): o += signal.sosfiltfilt(signal.butter(2, [lo, hi], "band", fs=SR, output="sos"), r) * np.exp(-6.9 * t / (s * life))
    o *= 1 - np.exp(-t / (.006 if s < .2 else .02)); return o / np.sqrt((o ** 2).sum(1, keepdims=True)) * g * 3.2
def place(x, kind, az=0.0):
    """-> (2, n)"""
    x = signal.sosfilt(signal.butter(2, 70, "high", fs=SR, output="sos"), np.asarray(x, float)); T = tail(kind); n = len(x) + T.shape[1] - 1; y = np.zeros((2, n)); y[:, :len(x)] += ear_pair(x, az)
    for ms, g, a, top in bounces(kind)[0]: d = int(ms * SR / 1000); z = ear_pair(signal.sosfilt(signal.butter(1, top, fs=SR, output="sos"), x) * g, a); k = min(len(x), n - d); y[:, d:d + k] += z[:, :k]
    for c in (0, 1): y[c] += signal.fftconvolve(x, T[c])[:n]
    return y
def air(x, kind):
    """The room alone, without the voice: (2, n)"""
    T = tail(kind); n = len(x) + max(T.shape[1], int(.25 * SR)); y = np.zeros((2, n))
    for ms, g, a, top in bounces(kind)[0]: d = int(ms * SR / 1000); z = ear_pair(signal.sosfilt(signal.butter(1, top, fs=SR, output="sos"), x) * g, a); k = min(len(x), n - d); y[:, d:d + k] += z[:, :k]
    for c in (0, 1): w = signal.fftconvolve(x, T[c]); y[c, :len(w)] += w[:n]
    r = lambda q: np.sqrt((q ** 2).mean()) + 1e-9; m = np.sqrt((r(y[0]) ** 2 + r(y[1]) ** 2) / 2); y[0] *= m / r(y[0]); y[1] *= m / r(y[1])          # as much on the left as on the right: only the voice says where somebody is
    y *= 10 ** (UNDER[kind] / 20) * np.sqrt((x ** 2).sum() / (y ** 2).sum() * 2)                                                            # how far the room is under the voice
    k = int(.05 * SR); y[:, -k:] *= np.linspace(1, 0, k); return y
def loud(y): return S.loudness(y)
def write(p, y):
    import subprocess; p.parent.mkdir(parents=True, exist_ok=True); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(p)], input=np.asarray(y, np.float32).T.copy().tobytes(), check=True)
