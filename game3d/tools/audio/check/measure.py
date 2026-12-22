"""Numbers for things a waveform can be asked: level, offset, seams, clicks, left and right."""
import json
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", message="Chunk")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.io import wavfile
import lab as L
from build import registry

out = Path(sys.argv[1])
book = json.loads((L.GAME / "Engine" / "sounds.json").read_text())
reg = registry()
dB = lambda v: 20 * np.log10(np.abs(v) + 1e-9)
rms = lambda x: dB(np.sqrt(np.mean(np.square(x))))
bad = []


def decode(p):
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEF32", str(p), f.name], check=True)
        sr, x = wavfile.read(f.name)
    assert sr == L.SR, p
    return np.atleast_2d(x.T).astype(float)


def got(name):
    return wavfile.read(out / f"{name}.wav")[1].T.astype(float)


def snap(x, i, reach=0.25):
    """How a point compares with its surroundings: high-passed 1.5 ms there, against the loudest 1.5 ms nearby, in dB."""
    lo, hi = max(0, i - L.N(reach)), min(x.shape[-1], i + L.N(reach))
    y = np.diff(x[..., lo:hi], 2, axis=-1)
    e = np.sqrt(np.convolve((np.atleast_2d(y) ** 2).sum(0), np.ones(66) / 66, "same"))
    k = i - lo
    here = e[max(0, k - 66) : k + 66].max()
    e[max(0, k - 200) : k + 200] = 0
    if here < 1e-5 or not e.any():
        return -99.0
    return dB(here) - dB(np.percentile(e[e > 0], 99.5))


print("FILES")
total = 0
for name, s in book["sounds"].items():
    for f in s["files"]:
        p = L.AUDIO / f
        total += p.stat().st_size
        x = decode(p)
        peak, off = dB(np.abs(x).max()), np.abs(x.mean(1)).max()
        note = []
        if peak > -0.5:
            note.append(f"peak {peak:.1f}")
        if off > 5e-4:
            note.append(f"offset {off:.5f}")
        if s["stream"] and s["loop"]:
            a, n = s["start"], s["frames"]
            tail, head = x[:, a + n : a + n + 20000], x[:, a : a + 20000]
            match = np.corrcoef(L.low(tail, 1500).ravel(), L.low(head, 1500).ravel())[0, 1]   # above that the encoder invents its own noise
            j = snap(np.concatenate([x[:, a : a + n]] * 2, 1), n)
            lufs = L.loudness(x[:, a : a + n])
            print(f"  {name:20} {n / L.SR:6.1f}s {lufs:6.1f} LUFS (asked {reg[name]['lufs']}) peak {peak:6.1f}  seam {j:+5.1f} dB  repeat {match:.4f}")
            if j > 3 or match < 0.98 or abs(lufs - reg[name]["lufs"]) > 1:
                note.append("loop")
        elif s["loop"]:
            n = x.shape[1]
            j = snap(np.concatenate([x, x], 1), n)
            print(f"  {name:20} {n / L.SR:6.1f}s 50ms {L.level50(x):6.1f}  peak {peak:6.1f}  seam {j:+5.1f} dB")
            if j > 3:
                note.append("seam")
        elif not s["stream"]:
            want = reg[name].get("level", -18)
            if not (want - 1.6 < L.level50(x) < want + 1.6 or (want - 6 < L.level50(x) and peak > -3)):   # very short ones reach the ceiling first
                note.append(f"level {L.level50(x):.1f} wanted {want}")
            if max(abs(x[0, 0]), abs(x[0, -1])) > 0.002:
                note.append("edge")
        if note:
            bad.append((f, note))
            print("  !!", f, note)
print(f"  {total / 1e6:.1f} MB")

print("ZONES through the engine")
for z, p in book["zones"].items():
    x = got("zone_" + z)[:, L.SR :]
    print(f"  {z:10} {L.loudness(x):6.1f} LUFS  peak {dB(np.abs(x).max()):6.1f}")

print("DIRECTION  left minus right, dB. A source 3 m away; listener facing north (+Y), then east (+X)")
for mode in ("hrtf", "speaker"):
    x = got("pan_" + mode)
    d = [rms(x[0, a : a + 88200]) - rms(x[1, a : a + 88200]) for a in (int((3 * k + 0.7) * L.SR) for k in range(8))]
    print(f"  {mode:8} north: E {d[0]:+5.1f}  W {d[1]:+5.1f}  N {d[2]:+5.1f}  S {d[3]:+5.1f}   east: E {d[4]:+5.1f}  W {d[5]:+5.1f}  N {d[6]:+5.1f}  S {d[7]:+5.1f}")
    right = d[0] < -3 and d[1] > 3 and abs(d[2]) < 2 and abs(d[3]) < 2 and abs(d[4]) < 2 and abs(d[5]) < 2 and d[6] > 3 and d[7] < -3
    print("   ", "left is left, right is right" if right else "WRONG")
    if not right:
        bad.append(("direction", mode))
    if mode == "hrtf":
        f = lambda k, lo, hi: rms(L.band(x[:, int((3 * k + 0.7) * L.SR) :][:, :88200], lo, hi))
        print(f"    front against back, 5-9 kHz: {f(2, 5000, 9000) - f(3, 5000, 9000):+.1f} dB")

x = got("far")
seg = lambda k, a=0.9, b=2.0: x[:, int((3 * k + a) * L.SR) : int((3 * k + a + b) * L.SR)]
print("DISTANCE 2, 4, 16 m:", *(f"{rms(seg(k)):6.1f}" for k in range(3)))
print("DOOR open, half, shut: ", "  ".join(f"below 500 Hz {rms(L.low(seg(k), 500)):5.1f}, above 2 kHz {rms(L.high(seg(k), 2000)):5.1f}" for k in (0, 3, 4)))
print("IN THE HEAD: L", round(rms(seg(5, 0.05, 0.5)[0]), 1), "R", round(rms(seg(5, 0.05, 0.5)[1]), 1), " slower:", round(rms(seg(6, 0.05, 0.6)[0]), 1), " 1 m ahead:", round(rms(seg(7, 0.05, 0.5)), 1))


def pitch(y):
    q = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 18))
    f = np.fft.rfftfreq(1 << 18, 1 / L.SR)
    k = (f > 100) & (f < 220)
    return f[k][q[k].argmax()]


print(f"RATE: motor at {pitch(seg(5, 0.1, 0.35)[0]):.0f} Hz, at 0.8 {pitch(seg(6, 0.1, 0.4)[0]):.0f} Hz")

print("SEAMS as the engine plays them, against their surroundings")
x = got("seam_music")
n = book["sounds"]["music_theme"]["frames"]
print(f"  music at {n / L.SR:.0f} s: {snap(x, n):+.1f} dB; second time round matches the first: {np.corrcoef(x[0, n + 8820 : n + 200000], x[0, 8820:200000])[0, 1]:.5f}")
x = got("seam_bed")
n = book["sounds"]["bed_house"]["frames"]
k = np.corrcoef(x[0, 8820 : n], x[0, n + 8820 : 2 * n])[0, 1]
print(f"  bed repeats after exactly {n / L.SR:.0f} s: {k:.5f}")
y = np.diff(x, 2, axis=1)
e = np.sqrt(np.convolve((y**2).sum(0), np.ones(66) / 66, "same"))[4410:]
print(f"  loudest 1.5 ms of edge in 100 s is {dB(e.max()) - dB(np.percentile(e, 99.9)):+.1f} dB over the 99.9th percentile")
if k < 0.999:
    bad.append(("seam", "bed"))

print("STEALING AND CHANGES")
for name in ("changes", "flood"):
    x = got(name)
    y = np.diff(x, 3, axis=1)
    e = np.sqrt(np.convolve((y**2).sum(0), np.ones(44) / 44, "same"))
    m = e[: len(e) // 441 * 441].reshape(-1, 441).max(1)
    base = np.array([np.median(m[max(0, i - 12) : i + 13]) for i in range(len(m))])
    r = dB(m) - dB(np.maximum(base, 1e-6))
    top = np.argsort(-r)[:6]
    print(f"  {name}: peak {dB(np.abs(x).max()):.1f} dB; sharpest edges", ", ".join(f"{t / 100:.2f}s {r[t]:+.0f}" for t in sorted(top)))
x = got("changes")
w = lambda a, b: rms(x[:, int(a * L.SR) : int(b * L.SR)])
print(f"  room {w(3.8, 4.8):.0f}, behind a door {w(5.8, 6.8):.0f}, hushed {w(9.6, 9.95):.0f}, off {w(12.1, 12.4):.0f}, on again {w(13.2, 13.9):.0f}, after the engine broke {w(14.6, 15.8):.0f}")
x = got("route")
print("ROUTE headphones, speaker, headphones again: ", *(f"L-R {rms(x[0, a : a + 40000]) - rms(x[1, a : a + 40000]):+.1f} at {rms(x[:, a : a + 40000]):.0f}" for a in (22050, 66150 + 22050, 2 * 88200 + 22050)))
x = got("dread")
print("DREAD", *(f"{L.loudness(x[:, int(t * L.SR) : int((t + 6) * L.SR)]):.1f}" for t in range(0, 60, 6)))
x = got("single")
print("PIECE THAT ENDS", *(f"{rms(x[:, int(t * L.SR) : int((t + 2) * L.SR)]):.0f}" for t in range(0, 16, 2)))
x = got("walk")
print("WALK peak", round(dB(np.abs(x).max()), 1), " steps over bed", *(round(L.level50(x[:, int(t * L.SR) : int((t + 0.5) * L.SR)]) , 1) for t in np.arange(0.6, 11, 1.2)))
x = got("attack")
a, b = (np.abs(x[:, int(t * L.SR) : int((t + 0.8) * L.SR)]).max() for t in (3, 5))
print(f"ATTACK the same tap at a tenth: {dB(a) - dB(b):+.1f} dB at the peak (asked -20)")
if abs(dB(a) - dB(b) + 20) > 3.5:
    bad.append(("attack", "loud start"))
x = got("loud")
print("EVERYTHING AT ONCE peak", round(dB(np.abs(x).max()), 2))
if np.abs(x).max() > 1:
    bad.append(("clips", "loud"))
print("\nPROBLEMS:", bad or "none")
