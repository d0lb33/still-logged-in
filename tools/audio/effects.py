"""Opening soundtracks, places and touches.

    python3 tools/audio/effects.py [names]

openings  one mix per film, locked to films/cuts.py
beds      looping room tone for each story
fx        short interface sounds, uncompressed so they start at once
"""
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

import synth as S
from synth import SR, Mix, save

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "films"))
import cuts  # noqa: E402

at = cuts.start
span = cuts.length
rng = lambda: S.rng


def env(n, *points):
    return S.curve(n, list(points))


def bed(seconds, shape, points, channels=2):
    x = S.coloured(seconds, shape, channels)
    x = x / (np.abs(x).max() + 1e-9)
    return x * env(x.shape[-1], *points)


def knock(f, seconds=0.25, damp=22, noise=0.5, edge=2500):
    return S.strike([(f, 1, damp), (f * 2.32, 0.5, damp * 1.5), (f * 4.1, 0.25, damp * 2.2)], seconds, damp, noise, edge)


def flutter(seconds, rate, lo, hi, depth=0.75):
    """Film chattering through a gate."""
    x = S.band(S.white(seconds, 2), lo, hi)
    t = S.times(seconds)[: x.shape[-1]]
    beat = (0.5 + 0.5 * np.cos(2 * np.pi * rate * t)) ** 5
    return x * (1 - depth + depth * beat)


def rain(seconds, points, bright=1.0):
    wash = bed(seconds, S.hump(3400 * bright, 1.5), points) * 0.5
    low = bed(seconds, S.hump(420, 1.2), points) * 0.3
    out = wash + low
    for _ in range(int(seconds * 60)):
        i = int(rng().uniform(0, seconds - 0.05) * SR)
        d = S.tick(rng().uniform(1400, 6400), 0.03, rng().uniform(4, 14)) * rng().uniform(0.02, 0.16)
        level = np.interp(i / SR, [p[0] for p in points], [p[1] for p in points])
        pan = rng().uniform(0.1, 0.9)
        out[0, i : i + len(d)] += d[: out.shape[1] - i] * level * (1 - pan)
        out[1, i : i + len(d)] += d[: out.shape[1] - i] * level * pan
    return out


def buzz(seconds):
    """A phone rattling on a tin."""
    t = S.times(seconds)
    motor = np.sin(2 * np.pi * 158 * t + 2.1 * np.sin(2 * np.pi * 31 * t)) + 0.5 * np.sin(2 * np.pi * 316 * t)
    rattle = S.band(S.white(seconds), 1900, 6200) * (np.sin(2 * np.pi * 158 * t) > 0.72) * 0.7
    tin = S.ring(rattle, 2310, 14) * 2.4 + S.ring(rattle, 3870, 20) * 1.3
    e = np.minimum(1, np.minimum(t / 0.025, (seconds - t) / 0.05))
    return (motor * 0.34 + rattle * 0.3 + tin * 0.3) * e


def neon(seconds, points, f=119.6):
    t = S.times(seconds)
    x = sum(np.sin(2 * np.pi * f * k * t + k) / k**0.8 for k in range(1, 14)) * 0.12
    return S.high(x, 90) * env(len(t), *points)


def relay(big=1.0):
    return knock(150 * big, 0.4, 15, 0.8, 1500) * 0.7 + np.pad(S.tick(1900, 0.09, 5), (0, int(0.4 * SR) - int(round(0.09 * SR))))[: int(0.4 * SR)] * 0.6


def fit(y, points):
    return y * env(y.shape[-1], *points)


def opening_marlow():
    f = "marlow"
    n = span(f)
    m = Mix(n + 0.5)
    count, seats, title, front, home = (at(f, s) for s in ("countdown", "seats", "title", "marquee", "kitchen"))
    # Projection booth. The motor winds up, the film catches, the lamp strikes.
    t = S.times(7.2)
    speed = np.clip((t - 0.15) / 1.55, 0, 1) ** 0.6
    turn = np.cumsum(speed) / SR
    motor = (np.sin(2 * np.pi * 47 * turn) + 0.5 * np.sin(2 * np.pi * 141 * turn) + 0.3 * np.sin(2 * np.pi * 329 * turn)) * speed
    m.add(motor * env(len(t), (0, 0), (0.3, 1), (5.2, 1), (5.6, 0.12), (7.2, 0)), 0, 0.1, -0.1, 0.3, "booth")
    gate = S.band(S.white(7.2), 900, 7400) * (0.5 + 0.5 * np.cos(2 * np.pi * 24 * turn)) ** 6 * speed
    m.add(gate * env(len(t), (0, 0), (1.2, 1), (5.2, 1), (5.5, 0.16), (7.2, 0.1)), 0, 0.34, 0.12, 0.35, "booth")
    m.add(knock(330, 0.3, 24), 0.12, 0.4, -0.2, 0.4, "booth")
    m.add(knock(210, 0.35, 20), 0.2, 0.3, 0.15, 0.4, "booth")
    m.add(relay(1.2), 1.83, 0.6, 0, 0.5, "booth")
    m.add(S.band(S.white(0.4, 2), 1200, 9000) * env(int(0.4 * SR), (0, 0), (0.03, 1), (0.4, 0)), 1.87, 0.16, 0, 0.6, "booth")
    m.add(S.boom(3.2, 64, 34, 0.25), 1.9, 0.62, 0, 0.5, "cinema")
    m.add(S.shimmer(86, 4.0), 1.95, 0.05, 0, 0.9, "cinema")
    # Out into the house. A pip for each number.
    for k in range(3):
        pip = np.sin(2 * np.pi * 1000 * S.times(0.075)) * S.adsr(int(0.075 * SR), 0.004, 0.02)
        m.add(pip, count + 0.12 + 0.68 * k, 0.17, 0, 0.7, "cinema")
        m.add(S.boom(1.4, 70, 42, 0.1), count + 0.12 + 0.68 * k, 0.34, 0, 0.5, "cinema")
    m.add(bed(9, S.hump(160, 1.4), [(0, 0), (0.4, 1), (8, 1), (9, 0)]), count, 0.08)
    # Row on row of seats, back to front, ending on one that stays down.
    for i in range(46):
        k = i / 45
        when = seats + 0.25 + 2.1 * (k**0.9) + rng().normal(0, 0.03)
        near = 0.25 + 0.75 * k
        m.add(knock(rng().uniform(105, 175), 0.32, 17, 0.55, 1100 + 900 * k), when, 0.6 * near, rng().uniform(-0.8, 0.8), 0.9 - 0.4 * k, "cinema")
        m.add(S.tick(rng().uniform(900, 1700), 0.06, 6), when + 0.02, 0.24 * near, rng().uniform(-0.8, 0.8), 0.6, "cinema")
    m.add(S.riser(2.6, 120, 3000, 2.0), title - 2.6, 0.085, 0, 0.7, "cinema")
    # Title.
    m.add(S.boom(4.5, 60, 29, 0.35), title + 0.05, 0.9, 0, 0.5, "cinema")
    for k, note in enumerate((38, 45, 53, 57, 64)):
        m.add(S.strings(note, 4.6, 0.25, 2.2, 1700), title, 0.11, -0.5 + k / 4, 0.8, "cinema")
    m.add(S.brass(38, 3.6, 0.5, 0.8), title, 0.2, 0, 0.7, "cinema")
    m.add(flutter(3.3, 24, 1100, 6800), title, 0.045, 0, 0.3, "booth")
    for i, note in enumerate((69, 65, 64)):
        m.add(S.piano(note, 4.5, 0.55), title + (0.5, 1.15, 1.95)[i], 0.4, 0, 0.6, "cinema")
    # The film sticks. The motor sags, the frame burns.
    burn = title + 3.25
    t = S.times(0.85)
    sag = np.exp(-t * 2.6)
    m.add(np.sin(2 * np.pi * np.cumsum(240 * sag) / SR) * env(len(t), (0, 0), (0.02, 1), (0.85, 0)), burn, 0.13, 0, 0.5, "booth")
    crackle = S.band(S.white(0.9, 2), 700, 7600) * (rng().random((2, int(0.9 * SR))) > 0.985)
    m.add(crackle * env(int(0.9 * SR), (0, 0.4), (0.3, 1), (0.9, 0)), burn, 0.9, 0, 0.3, "booth")
    # Rain and the marquee. Five banks, five relays, each lower.
    m.add(rain(8.2, [(0, 0), (0.15, 1), (5.1, 0.95), (5.5, 0.16), (8.2, 0.1)]), front - 0.05, 0.3)
    m.add(neon(5.6, [(0, 0), (0.1, 1), (2.35, 1), (2.8, 0.55), (4.3, 0.4), (4.4, 0.6), (5.3, 0.5), (5.6, 0)]), front, 0.16, 0.05, 0.3, "valley")
    for k in range(5):
        m.add(relay(1.12 - 0.09 * k), front + 2.35 + 0.1 * k, 1.15 + 0.08 * k, -0.5 + 0.25 * k, 0.6, "valley")
    m.add(relay(0.72), front + 3.45, 1.5, 0, 0.7, "valley")
    m.add(relay(0.6), front + 3.8, 1.35, 0.2, 0.7, "valley")
    m.add(S.boom(3, 55, 30, 0.2), front + 3.8, 0.45, 0, 0.6, "valley")
    for note, g in ((50, 0.1), (57, 0.08), (61, 0.07), (65, 0.06)):
        m.add(S.strings(note, 5.8, 1.6, 2.4, 1100), front, g, (note - 57) / 14, 0.8, "cinema")
    m.add(S.piano(62, 5, 0.4), front + 0.9, 0.3, -0.1, 0.6, "cinema")
    m.add(S.piano(57, 5, 0.38), front + 2.0, 0.3, 0.1, 0.6, "cinema")
    m.add(S.piano(53, 5, 0.35), front + 4.35, 0.32, 0, 0.7, "cinema")
    thunder = bed(4.5, S.hump(62, 1.2), [(0, 0), (0.5, 1), (1.1, 0.5), (1.6, 0.8), (4.5, 0)])
    m.add(thunder, front + 5.0, 0.5, 0.2, 0.4, "valley")
    # Home. A fridge, the clock, the phone against the tin.
    m.add(bed(n - home, S.hump(98, 0.35), [(0, 0), (0.6, 1), (n - home - 0.8, 1), (n - home, 0)]), home, 0.05)
    for k in range(7):
        m.add(S.tick(2300 if k % 2 else 1900, 0.04, 8), home + 0.35 + k, 0.09, 0.55, 0.5, "kitchen")
    for a, b in ((1.25, 1.75), (2.15, 2.65), (3.05, 3.55), (4.6, 5.1), (5.5, 6.0)):
        m.add(buzz(b - a), home + a, 0.36, -0.12, 0.35, "kitchen")
        for _ in range(6):
            m.add(S.ring(S.tick(2300, 0.09, 4), 3140, 30) * 2, home + rng().uniform(a, b), rng().uniform(0.05, 0.13), 0.1, 0.4, "kitchen")
    chime = [(1.22, 81), (1.34, 88)]
    for when, note in chime:
        m.add(S.tine(note, 1.6, 0.4), home + when, 0.13, -0.12, 0.4, "kitchen")
    m.add(S.vibes(74, 4, 3.0), home + 2.4, 0.1, 0.35, 0.8, "cinema")
    m.add(S.vibes(77, 4, 3.0), home + 2.55, 0.08, 0.4, 0.8, "cinema")
    for note in (50, 57, 64):
        m.add(S.strings(note, 4.2, 2.2, 1.4, 900), home + 3.6, 0.07, (note - 57) / 14, 0.8, "cinema")
    m.add(S.riser(1.7, 200, 2600, 2.6), n - 1.75, 0.05, 0, 0.6, "cinema")
    return m


def gulls(m, times_, gain):
    for when, pan in times_:
        for k in range(int(rng().integers(2, 4))):
            t = S.times(0.34)
            p = 1150 + 520 * np.sin(np.pi * np.clip(t / 0.3, 0, 1)) + rng().uniform(-80, 80)
            y = S.saw(np.cumsum(p) / SR, p / SR) * S.adsr(len(t), 0.05, 0.16)
            m.add(S.band(y, 1000, 4200), when + k * 0.38, gain, pan, 1.0, "valley")


def surf(seconds, swells, level=1.0):
    x = S.coloured(seconds, S.hump(700, 1.9))
    x /= np.abs(x).max()
    t = S.times(seconds)[: x.shape[-1]]
    e = np.full(len(t), 0.14)
    for when, long in swells:
        u = np.clip((t - when) / long, 0, 1)
        e += np.sin(np.pi * u**0.6) ** 2
    return x * e * level


def splash(seconds=0.9, size=1.0):
    x = S.band(S.white(seconds, 2), 380 / size, 5200)
    y = x * env(x.shape[-1], (0, 0), (0.008, 1), (0.1, 0.35), (seconds, 0))
    for _ in range(16):
        f0 = rng().uniform(420, 1500) / size
        t = S.times(0.09)
        drop = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 5 * t)) / SR) * np.exp(-t * 46)
        i = int(rng().uniform(0.03, seconds - 0.12) * SR)
        y[int(rng().integers(0, 2)), i : i + len(drop)] += drop * rng().uniform(0.1, 0.35)
    return y


def cicadas(seconds, points):
    x = S.band(S.coloured(seconds, S.hump(5100, 0.32)), 3300, 8200)
    x /= np.abs(x).max()
    t = S.times(seconds)[: x.shape[-1]]
    return x * (0.6 + 0.4 * np.sin(2 * np.pi * 41 * t)) * (0.55 + 0.45 * np.sin(2 * np.pi * t / 3.1)) * env(len(t), *points)


def opening_tide():
    f = "tide"
    n = span(f)
    m = Mix(n + 0.5)
    line, motel, key, pool = (at(f, s) for s in ("string", "paloma", "key", "title"))
    paper = lambda long=0.35, lo=1300: S.band(S.white(long, 2), lo, 8200) * env(int(long * SR), (0, 0), (long * 0.3, 1), (long * 0.55, 0.35), (long, 0))
    # The desk.
    m.add(paper(0.5, 900), 0.05, 0.17, -0.3, 0.2, "booth")
    m.add(surf(6, [(0, 4)], 0.05), 0)
    m.add(knock(92, 0.5, 13, 0.8, 900), 1.35, 1.0, 0.05, 0.3, "booth")
    m.add(knock(240, 0.25, 26, 0.7, 2600), 1.352, 0.5, 0.05, 0.3, "booth")
    m.add(S.boom(1.8, 84, 46, 0.2), 1.35, 0.5, 0, 0.2, "booth")
    m.add(S.tick(1250, 0.12, 5), 1.72, 0.2, 0.1, 0.3, "booth")
    when, gap = 2.45, 0.36
    for k in range(26):
        m.add(paper(0.16, 1500), when - 0.03, 0.17 + 0.1 * rng().random(), rng().uniform(-0.6, 0.6), 0.2, "booth")
        m.add(knock(rng().uniform(300, 460), 0.1, 50, 0.9, 3400), when, 0.17, rng().uniform(-0.4, 0.4), 0.2, "booth")
        when += max(0.055, gap)
        gap *= 0.82
    m.add(S.riser(1.8, 300, 5200, 1.6), line - 1.75, 0.06, 0, 0.5, "hall")
    # A warm little tune over the water. Dmaj7, tremolo guitar.
    for k, note in enumerate((50, 57, 61, 66, 69)):
        m.add(S.guitar(note, 5.5), line + 0.05 + 0.06 * k, 0.27, -0.3 + 0.15 * k, 0.5, "hall")
    for when, note in ((1.3, 73), (2.0, 74), (2.7, 69), (3.7, 66)):
        m.add(S.guitar(note, 4), line + when, 0.3, 0.15, 0.6, "hall")
    for note in (50, 57, 61, 66):
        m.add(S.strings(note, 11, 2.5, 3.5, 1500), line, 0.055, (note - 58) / 12, 0.8, "hall")
    m.add(surf(6.4, [(0, 3.4), (2.8, 3.4)], 0.42), line - 0.3)
    gulls(m, [(line + 0.9, 0.7), (line + 3.1, -0.6)], 0.045)
    for _ in range(9):
        m.add(S.tick(rng().uniform(2600, 4400), 0.07, 22), line + rng().uniform(0.2, 4.6), 0.05, rng().uniform(-0.8, 0.8), 0.6, "hall")
    # Neon, letter by letter.
    m.add(cicadas(7.2, [(0, 0), (0.5, 1), (5.4, 0.9), (5.9, 0.12), (7.2, 0)]), motel, 0.075)
    for k in range(7):
        when = motel + (0.7 + 0.17 * k if k < 6 else 2.0)
        for j in range(3):
            m.add(S.tick(rng().uniform(2100, 3600), 0.05, 5), when + 0.035 * j, 0.24 - 0.05 * j, -0.3 + 0.1 * k, 0.4, "pool")
        m.add(neon(0.3, [(0, 1), (0.3, 0)], 119.6 + k * 1.3), when, 0.24, -0.3 + 0.1 * k, 0.3, "pool")
    m.add(neon(4.6, [(0, 0), (1.3, 0.8), (2, 1), (4.2, 0.8), (4.6, 0)]), motel + 1.2, 0.11, 0, 0.4, "pool")
    m.add(surf(6, [(0.4, 2.6), (3, 2.6)], 0.09), motel)
    for k, note in enumerate((43, 50, 55, 59, 66)):
        m.add(S.guitar(note, 5.5), motel + 0.1 + 0.06 * k, 0.26, -0.3 + 0.15 * k, 0.5, "hall")
    for when, note in ((1.95, 71), (2.6, 74), (3.3, 78), (4.5, 76)):
        m.add(S.guitar(note, 4), motel + when, 0.27, 0.15, 0.7, "hall")
    # The key falls, and the door shuts behind it. Music leaves with the light.
    for when, g in ((2.72, 1.0), (3.08, 0.55), (3.26, 0.3)):
        m.add(S.strike([(2950, 1, 9), (4710, 0.7, 12), (7330, 0.5, 16), (1720, 0.4, 14)], 1.1, 9, 0.5, 5200), key + when, 0.42 * g, 0.05, 0.6, "kitchen")
        m.add(knock(520, 0.18, 32, 0.6, 2400), key + when + 0.012, 0.4 * g, 0.05, 0.4, "kitchen")
    m.add(S.band(S.white(1.4, 2), 180, 900) * env(int(1.4 * SR), (0, 0), (0.7, 0.5), (1.3, 1), (1.4, 0)), key + 3.07, 0.05, -0.4, 0.4, "kitchen")
    m.add(knock(74, 0.8, 9, 0.7, 700), key + 4.45, 0.95, -0.3, 0.6, "hall")
    m.add(S.tick(1500, 0.1, 6), key + 4.52, 0.3, -0.3, 0.5, "hall")
    for note in (47, 54, 57, 62):
        m.add(S.strings(note, 5.2, 1.4, 1.2, 1100), key - 0.1, 0.07, (note - 55) / 12, 0.8, "hall")
    m.add(S.piano(66, 4, 0.35), key + 0.6, 0.27, 0, 0.6, "hall")
    m.add(S.piano(62, 4, 0.35), key + 1.5, 0.27, 0, 0.6, "hall")
    # Water.
    m.add(splash(1.1, 1.3), pool + 0.73, 0.4, 0, 0.5, "pool")
    lap = bed(n - pool, S.hump(520, 0.8), [(0, 0), (0.3, 1), (4.3, 1), (5, 0.3), (n - pool, 0)])
    t = S.times(n - pool)[: lap.shape[-1]]
    m.add(lap * (0.5 + 0.5 * np.sin(2 * np.pi * t / 1.7) ** 2), pool, 0.12, 0, 0.5, "pool")
    for k, note in enumerate((50, 57, 61, 66, 73)):
        m.add(S.guitar(note, 6, 4.6), pool + 0.8 + 0.09 * k, 0.29, -0.3 + 0.15 * k, 0.7, "pool")
    for note in (38, 50, 57, 66):
        m.add(S.strings(note, 5.6, 0.8, 2.6, 1500), pool + 0.6, 0.085, (note - 54) / 16, 0.8, "hall")
    for when, note in ((1.9, 78), (2.6, 76), (3.4, 73)):
        m.add(S.vibes(note, 4), pool + when, 0.13, 0.2, 0.9, "pool")
    for k in range(18):
        t = S.times(0.12)
        f0 = rng().uniform(260, 700)
        m.add(np.sin(2 * np.pi * np.cumsum(f0 * (1 + 4 * t)) / SR) * np.exp(-t * 30), pool + 4.35 + 1.5 * (k / 18) ** 1.4, 0.11, rng().uniform(-0.3, 0.3), 0.7, "pool")
    m.add(S.boom(2.4, 70, 34, 0.05), pool + 4.4, 0.14, 0, 0.5, "pool")
    return m


def static(seconds, points):
    x = S.band(S.white(seconds, 2), 500, 6000)
    pops = S.band(S.white(seconds, 2) * (rng().random((2, x.shape[-1])) > 0.9985), 400, 7000) * 3
    return (x * 0.5 + pops) * env(x.shape[-1], *points)


def radio(x, lo=420, hi=3000):
    return np.tanh(S.band(x, lo, hi) * 2.2) * 0.5


def opening_pineglass():
    f = "pineglass"
    n = span(f)
    m = Mix(n + 0.5)
    car, reel, booth, card = (at(f, s) for s in ("car_radio", "tape", "booth", "title"))
    # The valley. Wind in the wires, a beacon every two seconds.
    wind = S.coloured(7.4, S.hump(310, 0.9))
    wind /= np.abs(wind).max()
    t = S.times(7.4)[: wind.shape[-1]]
    m.add(wind * (0.6 + 0.4 * np.sin(2 * np.pi * t / 4.3 - 1)) * env(len(t), (0, 0), (0.8, 1), (5.4, 1), (5.9, 0.2), (7.4, 0)), 0, 0.3)
    wire = sum(np.sin(2 * np.pi * f0 * t + 3 * np.sin(2 * np.pi * 0.21 * t + f0)) for f0 in (277.2, 415.9, 554.7)) * 0.1
    m.add(wire * env(len(t), (0, 0), (2, 1), (5.4, 0.8), (6, 0), (7.4, 0)), 0, 0.14, 0.3, 1.0, "valley")
    for k in range(3):
        m.add(S.boom(2.4, 50, 35, 0.05), 0.3 + 2 * k, 0.55, 0, 0.7, "valley")
        m.add(S.tick(760, 0.12, 14), 0.3 + 2 * k, 0.2, 0, 1.0, "valley")
    for note in (35, 42, 47, 48):
        m.add(S.strings(note, 7.5, 2.8, 2.0, 800), 0.4, 0.09, (note - 43) / 9, 0.9, "valley")
    # Tuning across the dial, catching other people's nights.
    m.add(static(5.6, [(0, 0), (0.05, 1), (2.5, 0.9), (2.8, 0.22), (3.1, 0.22), (3.2, 1), (3.6, 0.9), (3.75, 0.14), (5.6, 0.1)]), car, 0.42, 0, 0.1, "booth")
    t = S.times(2.5)
    sweep = np.cumsum(900 + 700 * np.sin(2 * np.pi * 0.9 * t) + 1100 * t) / SR
    m.add(np.sin(2 * np.pi * sweep) * env(len(t), (0, 0), (0.2, 1), (2.3, 0.6), (2.5, 0)), car + 0.15, 0.08, 0.1, 0.1, "booth")
    for when, notes in ((0.45, (62, 65, 69)), (1.25, (57, 61, 64)), (1.95, (60, 64, 67))):
        x = sum(S.reed(v, 0.4, 0.05, 0.1) for v in notes)
        m.add(radio(x), car + when, 0.6, 0, 0.1, "booth")
    # The hold music: a small waltz on a bad line.
    waltz = Mix(9)
    for b, (low_, chord) in enumerate(((47, (63, 66, 71)), (42, (61, 66, 70)), (47, (63, 66, 71)), (44, (59, 63, 68)))):
        waltz.add(S.reed(low_, 0.5), b * 1.2, 0.35)
        for k in (1, 2):
            for v in chord:
                waltz.add(S.reed(v, 0.3), b * 1.2 + 0.4 * k, 0.16)
    for when, v in ((0, 75), (0.8, 78), (1.2, 73), (2.4, 75), (3.2, 71), (3.6, 68), (4.4, 71)):
        waltz.add(S.reed(v, 0.75), when, 0.3)
    y = waltz.render()
    m.add(radio(y) * env(y.shape[-1], (0, 1), (2.6, 1), (3.1, 0.35), (9, 0)), car + 2.62, 1.0, 0, 0.2, "booth")
    m.add(knock(620, 0.16, 34, 0.7, 3000), car + 3.02, 0.6, 0.3, 0.4, "booth")
    m.add(S.riser(0.5, 90, 1800, 1.4), car + 3.12, 0.16, 0, 0.3, "booth")
    m.add(neon(0.5, [(0, 0), (0.25, 1), (0.5, 0)], 60), car + 3.15, 0.3, 0, 0.2, "booth")
    # Tape. One voice, a gap, then two.
    m.add(relay(1.3), reel + 0.02, 0.5, -0.2, 0.3, "booth")
    hiss = bed(5.9, S.hump(5200, 1.0), [(0, 0), (0.05, 1), (5.4, 1), (5.9, 0)])
    m.add(hiss, reel, 0.05)
    t = S.times(5.6)
    m.add((np.sin(2 * np.pi * 59 * t + 0.4 * np.sin(2 * np.pi * 1.9 * t)) + 0.3 * np.sin(2 * np.pi * 177 * t)) * env(len(t), (0, 0), (0.4, 1), (5.2, 1), (5.6, 0)), reel, 0.06, 0, 0.2, "booth")
    first = S.hum([(0, 59), (0.7, 62), (1.4, 61), (2.0, 57)], 2.75)
    e = env(first.shape[-1], (0, 1), (2.6, 1), (2.7, 0), (2.75, 0))
    m.add(S.band(first * e, 160, 4800), reel + 0.05, 0.5, -0.1, 0.35, "spring")
    m.add(relay(0.9), reel + 2.86, 0.6, 0, 0.5, "booth")
    m.add(neon(2.4, [(0, 0), (0.05, 1), (2.1, 0.8), (2.4, 0)], 120), reel + 2.88, 0.1, 0.1, 0.3, "booth")
    m.add(S.band(S.hum([(0, 59), (0.7, 62), (1.5, 61)], 2.6), 160, 4800), reel + 2.95, 0.46, -0.25, 0.4, "spring")
    m.add(S.band(S.hum([(0, 58), (0.75, 61.4), (1.5, 60)], 2.6, tenor=0.84), 160, 4800), reel + 3.12, 0.44, 0.35, 0.7, "spring")
    m.add(S.strings(77, 3, 1.8, 0.8, 2600, 5, 22), reel + 2.7, 0.045, 0.4, 0.9, "valley")
    m.add(S.riser(1.6, 140, 3200, 2.4), booth - 1.6, 0.07, 0, 0.6, "valley")
    # The booth. A cord creaks. The line is open, and someone is there.
    m.add(S.boom(3.6, 52, 27, 0.3), booth + 0.28, 0.75, 0, 0.6, "valley")
    m.add(relay(0.8), booth + 0.26, 0.45, 0.1, 0.5, "booth")
    for k in range(5):
        t = S.times(0.5)
        p = 340 + 60 * np.sin(np.pi * t / 0.5) + rng().uniform(-20, 20)
        creak = S.ring(S.saw(np.cumsum(p * 0.12) / SR, p * 0.12 / SR), p.mean() * 2.1, 9) * S.adsr(len(t), 0.16, 0.22)
        m.add(creak, booth + 0.5 + 0.86 * k, 0.16 * 0.82**k, -0.35 if k % 2 else 0.35, 0.6, "booth")
    t = S.times(5.4)
    tone = (np.sin(2 * np.pi * 350 * t) + np.sin(2 * np.pi * 440 * t)) * env(len(t), (0, 0), (0.1, 1), (2.9, 0.8), (3.1, 0), (5.4, 0))
    m.add(radio(tone, 300, 3100), booth + 0.7, 0.05, 0, 0.6, "booth")
    air = S.band(S.white(1.5), 420, 2300) * env(int(1.5 * SR), (0, 0), (0.6, 1), (0.8, 0.5), (1.5, 0))
    m.add(radio(air), booth + 3.95, 0.24, 0, 0.5, "booth")
    for note in (35, 41, 47):
        m.add(S.strings(note, 6.2, 2.0, 1.2, 760), booth, 0.095, (note - 41) / 9, 0.9, "valley")
    m.add(relay(0.6), booth + 5.35, 0.5, 0, 0.6, "booth")
    # Title. The light blinks. The choir holds, then the line drops.
    for note in (47, 54, 59, 63, 66):
        m.add(S.choir(note, 4.7, 0.9, 1.0), card, 0.1, (note - 57) / 14, 1.0, "valley")
    m.add(S.boom(4, 58, 31, 0.2), card + 0.12, 0.6, 0, 0.6, "valley")
    m.add(S.piano(71, 4.5, 0.4), card + 0.35, 0.34, 0, 0.8, "valley")
    m.add(S.piano(66, 4.5, 0.4), card + 1.35, 0.3, 0, 0.8, "valley")
    m.add(S.piano(63, 4.5, 0.4), card + 2.35, 0.3, 0, 0.8, "valley")
    for k in range(4):
        m.add(S.tick(1050, 0.07, 10), card + 0.35 + k, 0.16, 0.45, 0.4, "booth")
    m.add(knock(260, 0.3, 20, 0.8, 1800), card + 4.05, 0.7, 0, 0.3, "booth")
    return m


def bed_marlow():
    m = Mix(33 - 3, True)
    m.add(rain(30, [(0, 1), (30, 1)], 0.62), 0, 0.3)
    m.add(bed(30, S.hump(98, 0.3), [(0, 1), (30, 1)]), 0, 0.05)
    for k in range(30):
        m.add(S.tick(2250 if k % 2 else 1850, 0.04, 8), k + 0.3, 0.018, 0.55, 0.7, "kitchen")
    m.add(bed(9, S.hump(140, 0.9), [(0, 0), (4, 1), (9, 0)]), 11, 0.09, 0.5)
    return m


def bed_tide():
    m = Mix(30, True)
    m.add(surf(30, [(1, 5), (7, 5), (13, 5), (18.5, 5.5), (24.6, 5)], 0.2), 0)
    m.add(cicadas(30, [(0, 1), (30, 1)]), 0, 0.028)
    lap = bed(30, S.hump(520, 0.7), [(0, 1), (30, 1)])
    t = S.times(30)[: lap.shape[-1]]
    m.add(lap * (0.4 + 0.6 * np.sin(np.pi * t / 2.5) ** 2), 0, 0.05, 0.2, 0.4, "pool")
    gulls(m, [(9, 0.7), (21, -0.6)], 0.014)
    return m


def bed_pineglass():
    m = Mix(30, True)
    x = S.coloured(30, S.hump(280, 0.8))
    x /= np.abs(x).max()
    t = S.times(30)[: x.shape[-1]]
    m.add(x * (0.6 + 0.4 * np.sin(2 * np.pi * t / 7.5)), 0, 0.17)
    m.add(bed(30, S.hump(5000, 0.9), [(0, 1), (30, 1)]), 0, 0.02)
    m.add(np.sin(2 * np.pi * 60 * t) * 0.6 + np.sin(2 * np.pi * 180 * t) * 0.2, 0, 0.022)
    for k in range(5):
        m.add(static(0.7, [(0, 0), (0.1, 1), (0.7, 0)]), 2 + 6 * k + rng().uniform(-1, 1), 0.03, rng().uniform(-0.6, 0.6), 0.5, "booth")
    return m


# Interface. Small, dry and wooden, with one bright family for good news.
def mono(x):
    return x if x.ndim == 1 else x.mean(axis=0)


def pad(x, seconds):
    out = np.zeros(int(seconds * SR))
    k = min(len(out), len(x))
    out[:k] = x[:k]
    return out


def lay(seconds, *parts):
    out = np.zeros(int(seconds * SR))
    for when, x, g in parts:
        x = mono(np.asarray(x))
        i = int(when * SR)
        k = min(len(x), len(out) - i)
        out[i : i + k] += x[:k] * g
    out[-240:] *= np.linspace(1, 0, 240)
    return out


swish = lambda long, lo, hi, peak=0.4: S.band(S.white(long), lo, hi) * env(int(long * SR), (0, 0), (long * peak, 1), (long, 0))
FX = {
    "tap-1": lambda: (lay(0.09, (0, knock(980, 0.08, 70, 0.4, 4200), 1)), -21),
    "tap-2": lambda: (lay(0.09, (0, knock(900, 0.08, 72, 0.4, 3900), 1)), -21),
    "tap-3": lambda: (lay(0.09, (0, knock(1070, 0.08, 74, 0.4, 4400), 1)), -21),
    "switch": lambda: (lay(0.24, (0, swish(0.2, 1100, 6400), 0.7), (0.05, knock(520, 0.12, 46, 0.4, 2600), 0.35)), -23),
    "open": lambda: (lay(0.34, (0, swish(0.24, 500, 4600, 0.7), 0.6), (0.13, knock(430, 0.2, 30, 0.3, 2200), 0.5), (0.13, S.tine(79, 0.2, 0.3), 0.22)), -22),
    "close": lambda: (lay(0.28, (0, swish(0.22, 400, 3400, 0.2), 0.6), (0.08, knock(300, 0.18, 32, 0.4, 1700), 0.55)), -23),
    "unlock": lambda: (lay(0.7, (0, knock(700, 0.1, 50, 0.6, 3600), 0.5), (0.05, knock(410, 0.16, 34, 0.5, 2100), 0.6), (0.06, S.tine(74, 0.6, 0.4), 0.3), (0.13, S.tine(81, 0.55, 0.4), 0.3)), -20),
    "page-1": lambda: (lay(0.34, (0, swish(0.3, 1400, 8200, 0.3), 0.8), (0.17, swish(0.12, 2200, 9000), 0.4)), -24),
    "page-2": lambda: (lay(0.32, (0, swish(0.26, 1200, 7600, 0.45), 0.8), (0.12, swish(0.14, 2600, 9400), 0.4)), -24),
    "pin-1": lambda: (lay(0.4, (0, S.tick(3300, 0.03, 8), 0.5), (0.012, knock(215, 0.34, 22, 0.8, 1900), 1)), -17),
    "pin-2": lambda: (lay(0.4, (0, S.tick(3000, 0.03, 8), 0.5), (0.014, knock(196, 0.34, 21, 0.8, 1800), 1)), -17),
    "unpin": lambda: (lay(0.22, (0, S.tick(1700, 0.05, 6), 0.7), (0.03, swish(0.15, 1500, 7000, 0.2), 0.4)), -23),
    # Two things joined: a string drawn tight, then plucked.
    "connect": lambda: (lay(1.1, (0, swish(0.16, 900, 5200, 0.8), 0.4), (0.13, S.pizz(62, 0.9, 0.8), 0.8), (0.135, S.pizz(69, 0.9, 0.7), 0.6), (0.13, knock(180, 0.3, 24, 0.5, 1500), 0.5)), -18),
    "message": lambda: (lay(0.9, (0, S.tine(83, 0.8, 0.45), 0.6), (0.085, S.tine(90, 0.8, 0.4), 0.5), (0, knock(640, 0.1, 50, 0.3, 3000), 0.25)), -20),
    "notify": lambda: (lay(1.2, (0, S.tine(76, 1.0, 0.45), 0.6), (0.11, S.tine(83, 1.0, 0.45), 0.6), (0.22, S.tine(88, 0.95, 0.4), 0.45)), -20),
    "miss": lambda: (lay(0.62, (0, S.pizz(50, 0.5, 0.7), 0.8), (0.11, S.pizz(49, 0.5, 0.7), 0.8), (0, knock(120, 0.3, 20, 0.5, 900), 0.5)), -19),
    "projector": lambda: (lay(1.6, (0, relay(1.2), 0.7), (0.06, mono(flutter(1.5, 24, 900, 7000)) * env(int(1.5 * SR), (0, 0), (0.25, 1), (1.1, 0.8), (1.5, 0)), 0.5)), -20),
}


def solve(chord, tune, voice, room):
    m = Mix(4.2)
    for k, v in enumerate(chord):
        m.add(S.strings(v, 3.9, 0.12, 2.4, 1700), 0, 0.12, -0.5 + k / max(1, len(chord) - 1), 0.7, room)
        m.add(voice(v + 12, 3), 0.02 + 0.05 * k, 0.2, 0, 0.5, room)
    for when, v in tune:
        m.add(voice(v, 3.4), when, 0.34, 0.1, 0.6, room)
    m.add(S.boom(2.6, 66, 36, 0.12), 0, 0.5, 0, 0.4, room)
    m.add(S.shimmer(tune[-1][1] + 12, 3), tune[-1][0], 0.035, 0, 0.9, room)
    return m


MIXES = {
    "marlow-opening": (opening_marlow, -17, 0),
    "tide-opening": (opening_tide, -17, 0),
    "pineglass-opening": (opening_pineglass, -17.5, 0),
    "marlow-bed": (bed_marlow, -34, 3),
    "tide-bed": (bed_tide, -34, 3),
    "pineglass-bed": (bed_pineglass, -36, 3),
    "marlow-solve": (lambda: solve((50, 57, 62, 65), [(0.12, 69), (0.42, 74), (0.8, 77)], S.piano, "cinema"), -18, 0),
    "tide-solve": (lambda: solve((50, 57, 61, 66), [(0.12, 73), (0.4, 78), (0.76, 81)], S.guitar, "hall"), -18, 0),
    "pineglass-solve": (lambda: solve((47, 54, 59, 63), [(0.12, 71), (0.46, 66), (0.9, 75)], S.piano, "valley"), -18, 0),
}


def make(name):
    S.rng = np.random.default_rng(sum(map(ord, name)) + 7)
    if name in MIXES:
        build, level, loop = MIXES[name]
        y = S.high(build().render(), 26)
        kw = dict(loop=loop) if loop else {}
        save(y, f"assets/audio/{name}.mp3", lufs=level, ceiling=-1.5, **kw)
        return
    y, level = FX[name]()
    y = S.high(y, 60)
    # Match by the loudest 50 ms. Loudness meters do not see anything this short.
    w = int(0.05 * SR)
    power = np.sqrt(np.convolve(y**2, np.ones(w) / w, "same").max())
    y = y * S.db(level) / max(power, 1e-9)
    y = y * min(1, 0.8 / np.abs(y).max())
    assert np.isfinite(y).all()
    wavfile.write(f"assets/audio/fx-{name}.wav", SR, (y * 32767).astype(np.int16))


if __name__ == "__main__":
    for name in sys.argv[1:] or [*MIXES, *FX]:
        make(name)
        print("made", name, flush=True)
