"""The voices of the gulls, made from nothing: calls, alarm, the long call with the head thrown back, wings.
  /opt/miniconda3/bin/python3 tools/audio/life.py [--book]     files to audio/life, with --book entries in Engine/sounds.json"""
import json, sys
import numpy as np
import lab as L
from lab import N, T, U, SR, TAU
OUT = L.GAME / "audio/life"; OUT.mkdir(parents=True, exist_ok=True)


def syllable(sec, f0, f1, f2, harsh=0.5, breath=0.10):
    """One cry: a throat that is pressed hard. It leaps up, holds with a rasp, and falls away; the bill opens on it and the sound turns from 'e' to 'a'."""
    n = N(sec); t = np.arange(n) / SR; u = t / sec; f = np.where(u < 0.22, f0 + (f1 - f0) * np.sin(np.pi / 2 * u / 0.22), f1 + (f2 - f1) * (np.maximum(u - 0.22, 0) / 0.78) ** 1.7); wob = np.interp(t, np.linspace(0, sec, 30), L.rng.normal(0, 1, 30)); f = f * (1 + 0.012 * wob)
    p = np.cumsum(f) / SR; sub = 0.35 * harsh * np.sin(TAU * p * 0.5 + 0.4) * np.clip((u - 0.3) * 2, 0, 1); x = np.zeros(n)
    for k in range(1, 15): x += np.sin(TAU * k * p + k * 0.7 + harsh * 0.5 * np.sin(TAU * 0.5 * p)) / k ** 0.55 * (f * k < 15000) * (1 + sub)
    x += breath * np.random.default_rng(int(f0)).normal(0, 1, n) * (0.4 + 0.6 * ((p % 1) < 0.4)) * 4; X = np.fft.rfft(x); q = np.fft.rfftfreq(n, 1 / SR); shape = sum(a * np.exp(-0.5 * ((q - c) / w) ** 2) for c, w, a in ((1250, 330, 0.9), (2350, 480, 1.0), (3700, 650, 0.32), (6200, 1500, 0.05))) + 0.02
    x = np.fft.irfft(X * shape, n); env = np.interp(u, [0, 0.05, 0.25, 0.7, 1], [0, 0.8, 1, 0.75, 0]) ** 1.2; x = np.tanh(1.6 * x / np.abs(x).max()) * env; return x / np.abs(x).max()


def row(total, parts):
    o = np.zeros(N(total))
    for at, g, x in parts: i = N(at); e = min(len(o), i + len(x)); o[i:e] += g * x[: e - i]
    return o


def wings():
    o = np.zeros(N(1.5)); r = np.random.default_rng(3)
    for k in range(6): n = N(0.16); t = np.arange(n) / n; x = r.normal(0, 1, n); X = np.fft.rfft(x); q = np.fft.rfftfreq(n, 1 / SR); x = np.fft.irfft(X * (np.exp(-0.5 * ((q - 320) / 260) ** 2) + 0.25 * np.exp(-0.5 * ((q - 1700) / 900) ** 2)), n); x = x / np.abs(x).max() * np.sin(np.pi * t) ** 1.6; i = N(0.05 + 0.215 * k); o[i:i + n] += x * 0.9 ** k
    return o


S = {}
L.rng = np.random.default_rng(13)
S["gull_call_1"] = row(1.0, [(0.02, 1, syllable(0.46, 720, 1120, 830, 0.4))]); S["gull_call_2"] = row(1.5, [(0.02, 0.9, syllable(0.38, 780, 1190, 900, 0.5)), (0.62, 1, syllable(0.44, 740, 1150, 820, 0.55))]); S["gull_call_3"] = row(1.1, [(0.02, 1, syllable(0.62, 640, 1010, 690, 0.6))])
S["gull_alarm_1"] = row(0.9, [(0.0, 1, syllable(0.13, 700, 960, 820, 0.9)), (0.17, 0.9, syllable(0.12, 690, 930, 800, 0.9)), (0.33, 0.95, syllable(0.15, 680, 940, 740, 0.9))]); S["gull_alarm_2"] = row(0.9, [(0.0, 1, syllable(0.34, 820, 1280, 940, 0.8)), (0.42, 0.7, syllable(0.12, 700, 950, 780, 0.9))])
S["gull_long"] = row(2.9, [(0.05, 0.55, syllable(0.42, 520, 640, 560, 0.7))] + [(0.72 + 0.265 * k, 1 - 0.07 * k, syllable(0.245 if k < 6 else 0.34, 760, 1240 - 26 * k, 920 - 18 * k, 0.5)) for k in range(7)]); S["gull_wings"] = wings()
for n, x in S.items():
    L.write(OUT / f"{n}.caf", x / np.abs(x).max() * 0.7); q = np.abs(np.fft.rfft(x)); print(n, round(len(x) / SR, 2), "s, middle of its sound", int((q * np.fft.rfftfreq(len(x), 1 / SR)).sum() / q.sum()), "Hz")
if "--book" in sys.argv:
    p = L.GAME / "Engine/sounds.json"; b = json.loads(p.read_text())
    ABOUT = dict(gull_call_1="A gull calls, once", gull_call_2="A gull calls, twice", gull_call_3="A gull calls, long", gull_alarm_1="A gull is startled: ha-ha-ha", gull_alarm_2="A gull is startled, shrill", gull_long="A gull throws its head back and laughs at the town", gull_wings="Wings, getting off the ground")
    for n, x in S.items(): b["sounds"][n] = {"file": f"life/{n}.caf", "files": [f"life/{n}.caf"], "kind": "knock", "gain": -3 if n != "gull_wings" else -9, "loop": False, "stream": False, "near": 4.0 if n != "gull_wings" else 1.5, "about": ABOUT[n], "seconds": round(len(x) / SR, 3)}
    # the cats of the street borrow a voice, never a name
    for new, old, cap, about in (("cat_street_mew", "cat_mew", "[A cat mews.]", "A street cat mews, once"), ("loop_cat_street_purr", "loop_purr", "[A cat purrs.]", "A street cat purrs under a hand")): b["sounds"][new] = {**b["sounds"][old], "caption": cap, "about": about}
    p.write_text(json.dumps(b, indent=1, ensure_ascii=False)); print("in the book:", len(b["sounds"]))
