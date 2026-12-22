"""Looks at what the drive sounded like: clicks, level against speed, pitch against speed, peaks, loudness beside the beds.

    test.sh runs this. By hand: judge.py OUT_FOLDER"""
import sys
import warnings
from pathlib import Path

import motor  # noqa: F401
import lab as L
from scipy.io import wavfile

np = L.np
warnings.filterwarnings("ignore")
out = Path(sys.argv[1])
SR = L.SR
bad = []
dB = lambda v: 20 * np.log10(np.abs(v) + 1e-9)
got = lambda n: wavfile.read(out / f"{n}.wav")[1].T.astype(float)
asked = lambda n: np.atleast_2d(np.loadtxt(out / f"{n}.txt"))


def level(x, win):
    p = (x**2).mean(0)
    k = int(win * SR)
    c = np.cumsum(np.r_[0, p])
    at = np.arange(0, len(p) - k, SR // 100)
    return (at + k / 2) / SR, 10 * np.log10((c[at + k] - c[at]) / k + 1e-12)


def clicks(x):
    """Sharpest millisecond against the busiest of its neighbours. A click stands 10 dB clear of the noise it is in."""
    e = np.sqrt(np.convolve((np.diff(x, 3, axis=1) ** 2).sum(0), np.ones(44) / 44, "same"))
    m = e[: len(e) // 441 * 441].reshape(-1, 441).max(1)
    near = np.array([np.sort(np.r_[m[max(0, i - 25) : i], m[i + 1 : i + 26]])[-3] for i in range(len(m))])
    r = dB(m) - dB(np.maximum(near, 1e-7))
    k = r[30:-30].argmax() + 30
    return r[k], k / 100


def firing(x, rpm_at, times):
    """The pitch actually played: the strongest firing-rate harmonic comb near the one asked for, each quarter of a second."""
    res = []
    m = x.mean(0)
    for t in times:
        w = m[int((t - 0.2) * SR) : int((t + 0.2) * SR)]
        if len(w) < 0.39 * SR:
            continue
        n = 1 << 18
        f = np.fft.rfft(w * np.hanning(len(w)), n)
        p = np.log(np.abs(f) + 1e-6)
        want = rpm_at(t) / 30
        tries = want * 2 ** np.linspace(-0.12, 0.12, 241)
        score = [sum(p[int(round(q * h * n / SR))] for h in range(1, 7)) for q in tries]
        res.append((t, 12 * np.log2(tries[int(np.argmax(score))] / want)))
    return np.array(res)


print("LEVELS (LUFS, peak)")
for n in sorted(p.stem for p in out.glob("*.wav")):
    x = got(n)
    c, at = clicks(x)
    pk = dB(np.abs(x).max())
    print(f"  {n:13} {L.loudness(x):6.1f}  {pk:6.1f}   sharpest edge {c:+.1f} dB at {at:.2f} s")
    if pk > -1:
        bad.append((n, f"peak {pk:.2f}"))

print("CROSSFADES: level over a slow sweep, and the biggest step away from its own trend")
for n in ("sweep_on", "sweep_off", "sweep_cabin"):
    x, a = got(n)[:, SR // 2 :], asked(n)
    t, v = level(x, 0.4)
    t += 0.5
    rpm = np.interp(t, a[:, 0], a[:, 1])
    k = 201
    trend = np.convolve(np.pad(v, k // 2, mode="edge"), np.hanning(k) / np.hanning(k).sum(), "valid")
    inner = slice(100, -100)
    step = np.abs(v - trend)[inner].max()
    fast = np.abs(v[25:] - v[:-25])[100:-100].max()
    up = t < 22
    print(f"  {n:12} off trend by {step:.2f} dB at most, {fast:.2f} dB in any quarter second;", " ".join(f"{q}:{np.interp(q, rpm[up], v[up]):.1f}" for q in (850, 1100, 1500, 2000, 2500, 3000, 3500, 4100, 4800, 5400)))
    if step > 2:
        bad.append((n, f"level {step:.1f}"))
    c, at = clicks(x)
    if c > 8 and n != "sweep_off":        # off the throttle the pipe pops, and should
        bad.append((n, f"click {c:.1f} at {at + 0.5:.2f}"))
    f = firing(x, lambda q: np.interp(q + 0.5, a[:, 0], a[:, 1]), np.arange(0.5, 42.5, 0.25))
    print(f"      pitch: {np.median(np.abs(f[:, 1])):.2f} semitones from what was asked in the middle, {np.percentile(np.abs(f[:, 1]), 95):.2f} at the 95th")
    if np.percentile(np.abs(f[:, 1]), 95) > 0.4:
        bad.append((n, "pitch"))

x, a = got("steady"), asked("steady")
print("ROUND AND ROUND at 820, 1500, 2500, 3500, 4800:", " ".join(f"{clicks(x[:, int((8 * i + 0.6) * SR) : int((8 * i + 7.9) * SR)])[0]:+.1f}" for i in range(5)), "dB of edge")
t, v = level(got("pedal"), 0.1)
g = lambda s: np.interp(s, t, v)
print("PEDAL off, on:", " ".join(f"{np.median(v[(t > s + 0.5) & (t < s + 1.8)]):.1f}" for s in range(0, 24, 2)))
x = got("roads")
print("ROADS tar slow, tar fast, setts, boards, grass, sliding, slab, water:", " ".join(f"{L.loudness(x[:, int((6 * i + 1) * SR) : int((6 * i + 5.8) * SR)]):.1f}" for i in range(8)))
x = got("hits")
print("HITS, loudest 50 ms:", " ".join(f"{L.level50(x[:, int(2.5 * i * SR) : int(2.5 * (i + 1) * SR)]):.0f}" for i in range(x.shape[1] // int(2.5 * SR))))
for n in ("run_inside", "run_outside", "run_alone"):
    x = got(n)
    span = lambda a, b: L.loudness(x[:, int(a * SR) : int(b * SR)])
    print(f"DRIVE {n}: idling {span(4, 6):.1f}, pulling {span(8, 19):.1f}, cruising {span(21, 27):.1f}, foot off {span(28, 33):.1f}, sliding {span(36.2, 38):.1f}, stopped {span(44.8, 46):.1f} LUFS")
x = got("broken")
w = lambda a, b: dB(np.sqrt((x[:, int(a * SR) : int(b * SR)] ** 2).mean()))
print(f"BROKEN before {w(2, 3.9):.0f}, after the engine was lost {w(4.6, 5.9):.0f}, off {w(6.6, 7.9):.0f}, on {w(8.6, 10.5):.0f}, on the pavement {w(11.6, 13):.0f}")
if abs(w(2, 3.9) - w(4.6, 5.9)) > 1.5 or w(6.6, 7.9) > -80:
    bad.append(("broken", "does not come back"))
x = got("passing")
rms = lambda c, a, b: dB(np.sqrt((x[c, int(a * SR) : int(b * SR)] ** 2).mean()))
print("PASSING left minus right, each second:", " ".join(f"{rms(0, s, s + 1) - rms(1, s, s + 1):+.0f}" for s in range(1, 17)))
print("        level:", " ".join(f"{dB(np.sqrt((x[:, s * SR : (s + 1) * SR] ** 2).mean())):.0f}" for s in range(0, 30)))
x = got("districts")
print("DISTRICTS harbour front, old town, market, industrial, gardens, hill:", " ".join(f"{L.loudness(x[:, int((8 * i + 1.5) * SR) : int((8 * i + 7.9) * SR)]):.1f}" for i in range(6)), "LUFS")
x = got("things")
print("THINGS at 3 m, downpipe, gutter, generator, transmitter, lighthouse, diner, bar door, ferry, siren:", " ".join(f"{L.loudness(x[:, int((4 * i + 0.8) * SR) : int((4 * i + 3.9) * SR)]):.1f}" for i in range(9)))
x = got("knocks")
print("KNOCKS at 3 m, loudest 50 ms, cone, bin, crate, sign, bag, small horn, truck, our horn, crash:", " ".join(f"{L.level50(x[:, int(2.5 * i * SR) : int(2.5 * (i + 1) * SR)]):.0f}" for i in range(9)))
print("\nPROBLEMS:", bad or "none")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

for n, top in (("run_inside", 5000), ("run_outside", 5000), ("run_alone", 5000), ("sweep_on", 3000), ("sweep_off", 3000), ("passing", 6000)):
    x, a = got(n), asked(n)
    fig, ax = plt.subplots(3, 1, figsize=(20, 12), sharex=True, gridspec_kw=dict(height_ratios=[3, 1, 1]))
    ax[0].specgram(x.mean(0) + 1e-9, NFFT=4096, Fs=SR, noverlap=3072, vmin=-125, vmax=-40, cmap="magma")
    ax[0].set_ylim(0, top)
    ax[0].set_title(n)
    t, v = level(x, 0.1)
    ax[1].plot(t, v, lw=0.8)
    ax[1].set_ylim(-60, -5)
    ax[1].grid(alpha=0.3)
    ax[2].plot(a[:, 0], a[:, 1])
    ax[2].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / f"{n}.png", dpi=60)
    plt.close(fig)
