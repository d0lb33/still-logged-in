"""The score: one felt piano in a small room, and a string section that has been on tape too long.

The tune is three falling notes, A F E. It never lands, except when Jules works something out, when it
reaches D, and at the end, when it goes the other way."""
import numpy as np

import lab as L
from lab import N, U, T, hump, bp, lp, norm, shape

BEAT = 1.25


# The piano
def felt(note, sec=6.0, touch=0.4):
    """Upright with the practice felt down: slow hammer, few high partials, a lot of wood."""
    f = L.S.hz(note)
    t = T(sec)
    y = np.zeros((2, len(t)))
    stiff = 0.0003 * (f / 261) ** 1.35
    edge = 520 + 1500 * touch + 0.7 * f
    for n in range(1, 26):
        fn = f * n * np.sqrt(1 + stiff * n * n)
        if fn > 7000:
            break
        amp = (abs(np.sin(np.pi * n * 0.118)) + 0.05) / n**0.9 * np.exp(-((fn / edge) ** 1.15))
        life = 6.2 * (220 / f) ** 0.6 / (1 + 0.22 * n)
        # Two strings, a hair apart. They cancel, then ring on together.
        for side, cents, slow in ((0, -0.6, 0.30), (1, 0.75, 0.24)):
            c = cents + U(-0.25, 0.25)
            decay = (1 - slow) * np.exp(-t * 4.4 / life) + slow * np.exp(-t * 1.05 / life)
            x = amp * decay * np.sin(L.TAU * fn * 2 ** (c / 1200) * t + U(0, 0.6))
            y[side] += x
            y[1 - side] += 0.62 * x
    y *= 1 - np.exp(-(t ** 1.3) * (420 + 900 * touch))
    top = np.abs(y).max()
    y /= top
    # Key bed, hammer felt, action.
    wood = L.unit(L.strike(0.3, L.plate(94, 0.4, 20, 0.09, 380, 0.7), 5, 0.3))
    brush = L.unit(L.band(L.noise(0.05), 500, 2600, 1) * np.exp(-T(0.05) * 90))
    k = min(len(t), len(wood))
    y[:, :k] += wood[:k] * (0.05 + 0.10 * touch)
    y[:, : len(brush)] += brush * 0.05
    end = N(min(0.5, sec / 3))
    y[:, -end:] *= np.cos(np.linspace(0, np.pi / 2, end)) ** 2
    pan = np.clip((note - 58) / 70, -0.35, 0.35)
    return y * np.array([[1 - pan], [1 + pan]]) * 0.5 * (0.35 + touch) * (220 / max(f, 80)) ** 0.12


def play(m, notes, gain=1.0, wet=0.32, unit=1.0, life=7.0, late=0.018):
    """[(when, note, touch, seconds?)]. A person, not a grid."""
    for row in notes:
        at, note, touch = row[:3]
        long = row[3] if len(row) > 3 else life
        m.add(felt(note, long, touch * U(0.93, 1.07)), max(0, at * unit + L.rng.normal(0, late)), gain, 0, wet, "cinema")
        m.sends.setdefault("booth", np.zeros((2, m.n)))
        m._put(m.sends["booth"], felt(note, 0.8, touch), max(0, at * unit), gain * 0.25)


def section(m, notes, start, long, gain, bright=950, attack=2.6, release=3.0, players=7, spread=0.5, vibrato=7):
    for i, n in enumerate(notes):
        pan = 0 if len(notes) == 1 else spread * (-1 + 2 * i / (len(notes) - 1))
        m.add(L.S.strings(n, long, min(attack, long * 0.45), min(release, long * 0.45), bright, players, vibrato), start, gain, pan, 0.75, "cinema")


def worn(x, wow=9, loop=True, top=4200, hiss=-58):
    """Tape that has been played every night since 1961."""
    sec = x.shape[1] / L.SR
    n = x.shape[1]
    d = (L.drift(sec, 0.6, -1, 1) * wow * 1.6 + L.drift(sec, 7.5, -1, 1) * wow * 0.10) * L.SR / 1000
    at = np.arange(n) + d
    y = np.stack([np.interp(at % n if loop else np.clip(at, 0, n - 1), np.arange(n + 1), np.append(c, c[0] if loop else 0)) for c in x])
    y = shape(y, lambda f: L.hp(110, 1)(f) * lp(top, 2)(f))
    y = np.tanh(y * 1.9) / 1.9
    y *= L.drift(sec, 1.4, 0.80, 1.03) * (1 - 0.35 * L.drift(sec, 2.2, -2.6, 1).clip(0))   # dropouts
    noise = L.ring_noise(sec, lambda f: bp(700, 9000, 1)(f) * f**0.2) * L.drift(sec, 1.5, 0.8, 1)
    return y + norm(noise) * L.db(hiss)


def together(piano, tape, under, **kw):
    """under: how far the strings sit below the piano, in dB of loudness."""
    a, b = piano.render(), worn(tape.render(), **kw)
    return a + b * L.db(L.loudness(a) - under - L.loudness(b))


# After midnight. Three to the bar, forty-eight to the minute.
CHORDS = [  # bass, answer, inner, strings
    (38, 57, 60, (65, 57)), (34, 53, 57, (65, 62)), (31, 50, 58, (65, 58)), (33, 52, 55, (64, 57)),
    (41, 57, 60, (69, 60)), (34, 53, 62, (69, 65)), (40, 55, 58, (67, 62)), (33, 52, 58, (64, 61)),
    (41, 60, 64, (72, 64)), (40, 55, 60, (67, 64)), (31, 55, 58, (70, 62)), (33, 52, 55, (69, 61))]
TUNE = [
    (0, 69, 0.52), (1.5, 65, 0.42), (3, 64, 0.47), (7, 62, 0.34), (8, 64, 0.36), (9, 65, 0.42), (10.5, 62, 0.33),
    (12, 69, 0.50), (13.5, 65, 0.4), (15, 62, 0.42), (17, 60, 0.3), (18, 62, 0.38), (20, 64, 0.33), (21, 61, 0.42),
    (24, 69, 0.52), (25.5, 65, 0.42), (27, 64, 0.46), (29, 72, 0.42), (30, 74, 0.55), (31.5, 69, 0.42), (33, 65, 0.4),
    (36, 67, 0.46), (37.5, 70, 0.42), (39, 62, 0.4), (42, 70, 0.48), (43.5, 69, 0.4), (45, 64, 0.38), (47, 61, 0.32),
    (48, 72, 0.52), (49.5, 69, 0.42), (51, 67, 0.44), (53, 64, 0.34), (54, 67, 0.44), (55.5, 64, 0.38), (57, 60, 0.38),
    (60, 70, 0.46), (61.5, 67, 0.38), (63, 62, 0.4), (66, 69, 0.42), (67.5, 65, 0.33), (69, 64, 0.36)]


def theme():
    p, s = L.S.Mix(72 * BEAT, True), L.S.Mix(72 * BEAT, True)
    left = []
    for i, (bass, answer, inner, _) in enumerate(CHORDS):
        b = i * 6
        left += [(b, bass, 0.36, 9), (b + 1, answer, 0.2), (b + 2, inner, 0.18), (b + 3, bass + (12 if i % 3 else 7), 0.22, 8), (b + 4, inner, 0.17)]
        if i % 4 != 3:
            left.append((b + 5, answer + 12 if answer < 54 else answer, 0.14))
    play(p, left, 0.62, 0.3, BEAT)
    play(p, TUNE, 1.0, 0.36, BEAT)
    for i, (*_, top) in enumerate(CHORDS):
        if i in (0, 1):
            continue
        section(s, top, (i * 6 - 0.7) * BEAT, 6 * BEAT + 4.2, 0.050 if i < 8 else 0.066, 900 if i < 8 else 1200)
    section(s, (50,), 40 * BEAT, 11, 0.05, 700, players=3)
    section(s, (57,), 64 * BEAT, 9, 0.045, 700, players=3)
    return together(p, s, 8)


def investigation():
    """Someone reading the same line again. It keeps its distance."""
    q = 60 / 64
    p, s = L.S.Mix(60, True), L.S.Mix(60, True)
    rows = [(38, 57, 60, 64), (34, 57, 62, 65), (31, 58, 62, 69), (33, 55, 61, 64)]
    for r, (root, a, b, c) in enumerate(rows):
        o = r * 16
        play(p, [(o, root, 0.34, 9), (o + 8, root + 12, 0.18, 6)], 0.7, 0.3, q)
        fig = [(1.5, a, 0.2), (3, b, 0.24), (4.5, a, 0.17), (6, c, 0.26), (9.5, b, 0.18), (11, a, 0.2), (13, c, 0.2)]
        play(p, [(o + t, n, g, 4.5) for t, n, g in fig if (r, t) not in ((1, 4.5), (2, 9.5), (3, 6), (3, 13))], 0.72, 0.4, q)
        section(s, (b, c) if r % 2 else (a, c), o * q - 1.5, 16 * q + 4.5, 0.030, 700, 4.5, 4.5, vibrato=4)
    # A string stopped with a finger, for the time.
    for k in range(64):
        if k % 16 in (6, 7, 14) or k % 4 == 3:
            continue
        n = (38, 38, 45)[k % 3] + 12
        x = L.S.pizz(n, 0.5, 0.5) * np.exp(-T(0.5) * 16)
        p.add(x, k * q + L.rng.normal(0, 0.006), 0.085 * (1.0 if k % 4 == 0 else 0.55), -0.25 + 0.4 * (k % 2), 0.22, "booth")
    play(p, [(29.5, 81, 0.18, 6), (31, 77, 0.14, 6), (57.5, 81, 0.16, 6), (59.2, 76, 0.13, 6)], 0.7, 0.8, q)
    return together(p, s, 11)


def deduction():
    """The tune comes down its three steps and, this once, reaches the floor."""
    p, s = L.S.Mix(7.5), L.S.Mix(7.5)
    play(p, [(0.02, 69, 0.42), (0.42, 65, 0.42), (0.82, 64, 0.46), (1.5, 62, 0.62, 5.8), (1.51, 50, 0.4, 5.8), (1.5, 38, 0.55, 5.8), (1.53, 57, 0.3, 5.8)], 1.0, 0.4, late=0.004)
    section(s, (50, 57, 65), 0.5, 6.5, 0.075, 1300, 1.0, 3.6)
    return together(p, s, 9, loop=False)


def confession():
    """Four minutes in which nearly nothing is played. The gaps are for her."""
    p, s = L.S.Mix(240, True), L.S.Mix(240, True)
    play(p, [(3, 57, 0.24, 11), (19.5, 64, 0.18, 10), (37, 57, 0.2, 11), (38.6, 53, 0.17, 11), (61, 38, 0.22, 14), (74, 62, 0.16, 10),
             (96, 69, 0.17, 10), (98.1, 65, 0.15, 10), (100.9, 64, 0.17, 12), (127, 33, 0.2, 14), (143.5, 61, 0.15, 10), (163, 57, 0.18, 12),
             (181, 69, 0.18, 10), (183.4, 65, 0.15, 10), (207, 64, 0.16, 12), (209, 38, 0.17, 14)], 1.0, 0.6)
    for at, notes, long, g in ((8, (50,), 26, 0.030), (52, (50, 57), 30, 0.030), (88, (46, 53), 24, 0.028), (118, (45, 52), 30, 0.034), (154, (50,), 24, 0.026), (176, (50, 53), 30, 0.032)):
        section(s, notes, at, long, g, 520, 9, 10, 4, vibrato=3)
    section(s, (76,), 128, 20, 0.007, 1500, 8, 8, 3, vibrato=3)
    return together(p, s, 8, wow=12, hiss=-60)


HOME = [  # bass, answer, inner, strings
    (41, 57, 60, (69, 60)), (40, 55, 60, (67, 60)), (38, 57, 60, (65, 57)), (34, 58, 62, (65, 58)),
    (45, 60, 65, (69, 60)), (43, 58, 62, (70, 62)), (36, 55, 60, (67, 58)), (41, 57, 60, (69, 60, 53)),
    (38, 57, 62, (74, 65, 57)), (34, 58, 62, (74, 65, 58)), (36, 57, 65, (72, 65, 57)), (36, 55, 64, (72, 64, 55)),
    (34, 60, 62, (70, 65, 58)), (33, 60, 65, (72, 65, 57)), (31, 58, 65, (70, 62, 58)), (41, 57, 60, (69, 60, 53))]
RISE = [
    (0, 64, 0.4), (1, 65, 0.42), (2.5, 69, 0.5), (6, 67, 0.42), (7.5, 64, 0.36), (9, 60, 0.36), (12, 64, 0.4), (13, 65, 0.42), (14.5, 69, 0.48), (17, 72, 0.44),
    (18, 70, 0.48), (19.5, 65, 0.4), (21, 62, 0.38), (24, 64, 0.42), (25, 65, 0.44), (26.5, 72, 0.52), (30, 70, 0.48), (31.5, 67, 0.4), (33, 62, 0.38),
    (36, 65, 0.42), (37.5, 64, 0.4), (39, 60, 0.38), (42, 65, 0.44), (47, 72, 0.4),
    (48, 74, 0.58), (49.5, 72, 0.48), (51, 69, 0.48), (54, 70, 0.5), (55, 72, 0.48), (56.5, 74, 0.55), (60, 77, 0.6), (61.5, 72, 0.48), (63, 69, 0.46),
    (66, 67, 0.46), (67.5, 72, 0.48), (69, 64, 0.42), (72, 74, 0.5), (73.5, 70, 0.42), (75, 65, 0.42), (78, 72, 0.48), (79.5, 69, 0.42), (81, 65, 0.4),
    (84, 69, 0.4), (85.5, 65, 0.36), (87, 67, 0.36), (90, 65, 0.4, 8)]


def ending():
    long = 120
    p, s = L.S.Mix(long), L.S.Mix(long)
    b_ = 1.18
    for i, (bass, answer, inner, top) in enumerate(HOME):
        b = i * 6
        last = i == 15
        rows = [(b, bass, 0.38, 9), (b + 1, answer, 0.24), (b + 2, inner, 0.22), (b + 3, bass + 12, 0.24, 8), (b + 4, inner, 0.2), (b + 5, answer, 0.18)]
        play(p, rows[:1] + [(b + 0.12, 53, 0.24, 8), (b + 0.2, 60, 0.22, 8), (b + 4, 69, 0.2, 7), (b + 5.2, 72, 0.16, 6)] if last else rows, 0.62, 0.3, b_)
        if i >= 3:
            section(s, top, (b - 0.7) * b_, min(6 * b_ + 4, long - 0.5 - (b - 0.7) * b_), 0.040 + 0.030 * min(1, max(0, i - 3) / 6), 1000 + 80 * i, 2.4, 3.2)
    play(p, RISE, 1.0, 0.36, b_)
    return together(p, s, 6, wow=6, loop=False, top=6500, hiss=-64)


C = lambda make, lufs, about, loop=True, tail=1.5: dict(make=make, lufs=lufs, about=about, loop=loop, group="music", kbps=160, tail=tail)
LONG = {
    "music_theme": C(theme, -20, "Main theme, felt piano and worn strings, 90 s loop"),
    "music_investigation": C(investigation, -26, "Investigation bed, 60 s loop"),
    "music_deduction": C(deduction, -20, "Two records connect: the tune lands, 7 s", False, 1.8),
    "music_confession": C(confession, -36, "Under the confession, nearly nothing, 4 min loop"),
    "music_ending": C(ending, -19, "The ending, F major, 2 min", False, 4.0),
}
