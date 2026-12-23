"""The sounds of the telephones in the kiosks, made from nothing.   /opt/miniconda3/bin/python3 tools/audio/payphone.py [--book]"""
import json, sys
import numpy as np
from scipy import signal
import lab as L
from lab import N, SR, TAU
OUT = L.GAME / "audio/life"; OUT.mkdir(parents=True, exist_ok=True); R = np.random.default_rng(29)
t_ = lambda s: np.arange(N(s)) / SR
band = lambda x, a, b, o=4: signal.sosfiltfilt(signal.butter(o, [a, b], "band", fs=SR, output="sos"), x)
def line(x, hiss=0.004): return np.tanh(1.5 * band(x + hiss * R.normal(0, 1, len(x)), 300, 3300)) / 1.5             # a carbon microphone and a mile of copper
def tone(s, *f): return sum(np.sin(TAU * q * t_(s)) for q in f) / len(f)
def ramp(x, a=0.004, b=0.006): n, m = N(a), N(b); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x
def struck(s, modes, hit=0.0004):
    """Something hard that is hit: modes of (Hz, seconds to die, loudness), after a tick."""
    t = t_(s); x = sum(g * np.sin(TAU * f * t + R.uniform(0, 6)) * np.exp(-t * 6.9 / d) for f, d, g in modes); k = R.normal(0, 1, len(t)) * np.exp(-t / hit); return x + 0.6 * k
def at(total, *p):
    o = np.zeros(N(total))
    for when, g, x in p: i = max(0, N(when)); e = min(len(o), i + len(x)); o[i:e] += g * x[: e - i]
    return o
S, LOOP = {}, {}
LOOP["loop_dialtone"] = 0.5 * tone(2.0, 350, 440); b = tone(0.5, 480, 620); LOOP["loop_busy"] = np.concatenate([ramp(b) * 0.5, np.zeros(N(0.5))]); LOOP["loop_line"] = np.zeros(N(3.0))
for n in LOOP:                                                                          # filtered as a ring, so that the end meets the beginning
    x = LOOP[n]; LOOP[n] = line(np.tile(x, 3), 0.0)[len(x):2 * len(x)]; h = R.normal(0, 1, len(x)); X = np.fft.rfft(h); q = np.fft.rfftfreq(len(x), 1 / SR); LOOP[n] = LOOP[n] + 0.006 * np.fft.irfft(X * ((q > 300) & (q < 3300)), len(x)) * (4 if n == "loop_line" else 1)
S["payphone_ringback"] = ramp(line(ramp(tone(2.0, 440, 480)) * 0.5), 0.01, 0.03)
ROW, COL = (697, 770, 852, 941), (1209, 1336, 1477)
for i in range(12): S[f"payphone_key_{i}"] = at(0.24, (0, 0.35, struck(0.05, [(1900, 0.02, 0.5), (3100, 0.012, 0.4)])), (0.012, 0.5, line(ramp(tone(0.17, ROW[i // 3], COL[i % 3])))))
bell = lambda f: struck(0.9, [(f, 0.85, 1), (f * 2.03, 0.6, 0.55), (f * 2.98, 0.45, 0.5), (f * 4.21, 0.25, 0.35), (f * 5.4, 0.15, 0.25)], 0.0003)     # two brass gongs and a clapper, twenty times a second
S["payphone_bell"] = at(3.0, *[(k / 20 + R.uniform(-0.0015, 0.0015), 0.5 * R.uniform(0.85, 1), bell((1180, 1475)[k % 2])) for k in range(40)])
plastic = lambda g=1: struck(0.12, [(610, 0.05, 1), (1130, 0.035, 0.7), (2250, 0.02, 0.5)]) * g; steel = lambda f, d=0.12: struck(0.4, [(f, d, 0.8), (f * 1.61, d * 0.8, 0.6), (f * 2.7, d * 0.5, 0.4)])
S["payphone_lift"] = at(0.8, (0.0, 0.7, plastic()), (0.05, 0.5, steel(1750)), (0.13, 0.35, steel(930, 0.07)), *[(0.2 + 0.03 * k + R.uniform(0, 0.02), 0.10 * R.uniform(0.4, 1), steel(R.uniform(2600, 5200), 0.03)) for k in range(12)])
S["payphone_down"] = at(0.7, (0.0, 0.6, plastic()), (0.07, 1.0, plastic()), (0.075, 0.7, steel(1500)), (0.10, 0.5, steel(820, 0.08)), (0.16, 0.10, bell(1180)))
def creak(s, f0, f1):
    t = t_(s); f = np.interp(t, np.linspace(0, s, 12), np.linspace(f0, f1, 12) * R.uniform(0.85, 1.15, 12)); p = np.cumsum(f) / SR; x = np.maximum(0, 1 - (p % 1) * 7) * np.interp(t, np.linspace(0, s, 25), R.uniform(0.1, 1, 25)); return sum(g * band(x, c * 0.9, c * 1.1, 2) for c, g in ((640, 1.0), (1480, 0.8), (2650, 0.4))) * np.sin(np.pi * t / s) ** 0.5
rattle = lambda n, a, g: [(a + R.uniform(0, 0.12), g * R.uniform(0.3, 1), struck(0.12, [(R.uniform(1400, 3400), 0.05, 1), (R.uniform(3800, 6000), 0.03, 0.6)])) for _ in range(n)]
c = creak(0.75, 38, 85); S["payphone_door"] = at(1.1, (0.0, 0.8, steel(420, 0.09)), (0.06, 0.55 / np.abs(c).max(), c), *rattle(7, 0.0, 0.18), *rattle(5, 0.7, 0.12))
S["payphone_door_shut"] = at(0.8, (0.0, 1.0, struck(0.4, [(95, 0.18, 1.2), (210, 0.14, 0.9), (460, 0.09, 0.6)])), (0.01, 0.6, steel(640, 0.10)), *rattle(12, 0.0, 0.25))
ABOUT = dict(loop_dialtone="The dial tone, in the handset", loop_busy="Engaged, in the handset", loop_line="An open line with nobody on it", payphone_ringback="It rings at the other end", payphone_bell="A pay phone rings in its kiosk", payphone_lift="A handset comes off its hook, its steel cord drags", payphone_down="A handset is hung up", payphone_door="The kiosk's door is pulled open", payphone_door_shut="The kiosk's door falls shut")
GAIN = {"payphone_bell": -2, "payphone_door": -6, "payphone_door_shut": -5, "payphone_lift": -8, "payphone_down": -6, "payphone_ringback": -20, "loop_dialtone": -22, "loop_busy": -20, "loop_line": -26}; NEAR = {"payphone_bell": 3.0}
p = L.GAME / "Engine/sounds.json"; B = json.loads(p.read_text())
for n, x in {**LOOP, **S}.items():
    x = x / np.abs(x).max() * 0.7; L.write(OUT / f"{n}.caf", x); lp = n in LOOP
    B["sounds"][n] = {"file": f"life/{n}.caf", "files": [f"life/{n}.caf"], "kind": "emitter" if lp else "prop", "gain": GAIN.get(n, -14), "loop": lp, "stream": False, "near": NEAR.get(n, 0.6), "about": ABOUT.get(n, "A key of the pay phone is pressed"), "seconds": round(len(x) / SR, 3)}
    print(f"{n:18s} {len(x) / SR:5.2f} s   jump at the seam {abs(x[0] - x[-1]):.3f}" if lp else f"{n:18s} {len(x) / SR:5.2f} s   ends at {np.abs(x[-200:]).max():.3f}")
if "--book" in sys.argv: p.write_text(json.dumps(B, indent=1, ensure_ascii=False)); print("in the book:", len(B["sounds"]))
