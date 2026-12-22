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


# ================================================================ the first fifteen minutes
# Maya's figure is the tune the other way up: E F A, then nothing, for as long as she would have held up one finger.
# The town's tune falls (A F E). On the stairs the last step of it, F down to E, is played by her phone: E is the note
# it rings on. Written by `python3 score.py slice [names]` into audio/score; build.py does not touch these.

BODY = ((98, 0.16, 1.5), (176, 0.13, 1.9), (228, 0.12, 1.6), (305, 0.15, 1.2), (415, 0.16, 1.5), (620, 0.2, 1.0), (1150, 0.3, 0.75), (2300, 0.32, 0.8))


def body(f):
    """The wooden box: a dozen resonances and nothing much above four thousand."""
    return (0.32 + sum(g * hump(c, w)(f) for c, w, g in BODY)) * lp(4600, 1.5)(f) * L.hp(62, 1.5)(f)


def wander(n, rate, amount):
    k = max(4, int(n / L.SR * rate) + 3)
    return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, k), L.rng.normal(0, amount, k))


def line_(points, t, glide=0.10):
    """[(seconds, note)] as one continuous pitch, sliding between notes."""
    y = np.full(len(t), float(points[0][1]))
    for (_, a), (at, b) in zip(points, points[1:]):
        y += (b - a) * 0.5 * (1 + np.tanh((t - at) / glide))
    return y


def bow(points, sec, force, tone=0.4, air=0.5, vib=8, glide=0.10, players=1):
    """A bowed string with the hair in it. points: a note, or [(s, note)]. force: [(s, 0...1)]; low is all air, high is all string."""
    t = T(sec); n = len(t); points = [(0, points)] if np.isscalar(points) else points
    e = np.interp(t, [p[0] for p in force], [p[1] for p in force]); k = N(0.05); e = np.convolve(np.pad(e, k, "edge"), np.hanning(k) / np.hanning(k).sum(), "same")[k:-k]
    out = np.zeros((2, n))
    for q in range(players):
        rate = U(4.6, 5.5); depth = vib * np.clip((t - 0.5) / 1.6, 0, 1) * (0.55 + 0.45 * e) * (1 + wander(n, 0.6, 0.25))
        note = line_(points, t, glide) + (wander(n, 1.1, 5.0) + wander(n, 9, 1.8) + depth * np.sin(L.TAU * rate * t + U(0, 6))) / 100 + (U(-0.05, 0.05) if players > 1 else 0)
        f = L.S.hz(note); step = f / L.SR * (1 + 0.004 * min(1, 220 / L.S.hz(points[0][1])) * L.low(L.rng.standard_normal(n), 60)); ph = np.cumsum(step) + U(0, 1); p = ph % 1
        saw = L.S.saw(ph, step)
        # The hair lets go once a turn, and that is where most of the noise is.
        slip = L.high(L.rng.standard_normal(n), 900, 1) * (0.25 + 2.2 * np.exp(-((p - 0.5) % 1) * 9))
        hair = L.band(L.rng.standard_normal(n), 1100, 6200, 1)
        soft_, hard = L.low(saw, 420 + 900 * tone, 1), L.low(saw, 1500 + 3600 * tone, 2)
        press = np.clip(e * (1 + wander(n, 7, 0.12) + wander(n, 1.7, 0.10)), 0, 1.2)
        y = (soft_ * (1 - 0.6 * press) + hard * 0.75 * press) * press ** 0.8 + air * (0.055 * slip * press ** 0.6 + 0.045 * hair * np.sqrt(np.clip(e, 0, 1)) * (1.25 - 0.6 * press))
        x = 0.5 if players == 1 else q / (players - 1); out += y * np.array([[np.cos((0.2 + 0.6 * x) * np.pi / 2)], [np.sin((0.2 + 0.6 * x) * np.pi / 2)]])
    pad = np.zeros((2, 4096)); out = shape(np.concatenate([out, pad], 1), body)[:, :n] / np.sqrt(players)
    return out * np.minimum(1, np.minimum(t, sec - t) * 60) * 0.9


def swell(sec, top=0.6, up=0.35, down=0.4, low_=0.0):
    return [(0, low_), (sec * up, top), (sec * (1 - down), top * 0.85), (sec, low_)]


def reedy(points, sec, force, air=0.6, glide=0.05):
    """A low clarinet, close enough to hear the spit. The breath starts before the note does."""
    t = T(sec); n = len(t); points = [(0, points)] if np.isscalar(points) else points
    e = np.interp(t, [p[0] for p in force], [p[1] for p in force]); note = line_(points, t, glide) + (wander(n, 1.4, 3) + 3.5 * np.clip((t - 1.2) / 2, 0, 1) * np.sin(L.TAU * 4.7 * t)) / 100
    ph = L.TAU * np.cumsum(L.S.hz(note)) / L.SR; tone = np.clip(e - 0.12, 0, 1) / 0.88; f0 = L.S.hz(points[0][1]); y = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.05), (3, 0.42), (4, 0.04), (5, 0.20), (6, 0.03), (7, 0.11), (9, 0.05), (11, 0.02)):
        if k * f0 < 7000: y += a * np.sin(k * ph + 0.3 * k) * tone ** (0.8 + 0.22 * k)
    w = L.rng.standard_normal(n); tube = L.band(w, f0 * 1.6, f0 * 4.5, 1) + 0.6 * L.band(w, 1800, 5200, 1)
    y = y * (1 + 0.05 * wander(n, 11, 1)) + air * 0.10 * tube * np.sqrt(np.clip(e, 0, 1)) * (1 + 0.3 * np.sin(ph))
    return y * np.minimum(1, np.minimum(t, sec - t) * 40) * 0.6


def kettle(note, sec, sing=0.45):
    """The thing she held up one finger for. Steam first; it finds its note late, and overshoots."""
    t = T(sec); n = len(t); u = np.clip(t / sec, 0, 1); f = L.S.hz(note) * 2 ** ((-5 * np.exp(-u * 7) + 0.18 * np.sin(L.TAU * 6.1 * t) * u + wander(n, 5, 0.10)) / 12)
    e = np.clip((u - 0.12) / sing, 0, 1) ** 2; ph = L.TAU * np.cumsum(f) / L.SR
    y = e * (np.sin(ph) + 0.22 * np.sin(2.004 * ph) + 0.5 * np.sin(ph * 1.187 + 1) * (0.5 + 0.5 * np.sin(L.TAU * 0.9 * t)) * 0.4) * (1 + 0.25 * wander(n, 24, 1))
    steam = L.band(L.rng.standard_normal(n), 1400, 7000, 1) * np.clip(u / 0.25, 0, 1) * 0.35
    return (y + steam) * np.minimum(1, np.minimum(t * 3, (sec - t) * 2.2)) * 0.5


def rigging(note, sec=1.4):
    """A halyard on a mast, tuned by ear and by luck."""
    f = L.S.hz(note); return L.unit(L.strike(sec, [(f * q * U(0.997, 1.003), 1.1 / q ** 0.6, a) for q, a in ((1, 1), (2.76, 0.42), (5.4, 0.16), (8.9, 0.05))], 0.45, 0.35))


def breath_in(sec=0.7, g=1.0):
    t = T(sec); return L.band(L.noise(sec), 500, 3600, 1) * np.sin(np.pi * np.clip(t / sec, 0, 1)) ** 1.6 * (t / sec) ** 0.7 * g


def reel_off():
    """Her thumb on the button: the key goes down, the tape slows, the room is gone."""
    return L.lay(0.7, (0, L.click(0.05, 700, 4200, 9, 0.008, 0.5), 0.5), (0.055, L.unit(L.strike(0.2, L.loose_modes(240, 1500, 9, 0.03, 0.5), 1.0, 0.4)), 0.7), (0.16, L.click(0.04, 900, 5000, 7, 0.006), 0.18))


def mixed(sec, loop=True): return L.S.Mix(sec, loop)


def slice_car():
    """Almost nothing. Someone breathing on a string, and two notes that might be the building."""
    m = mixed(64); p = mixed(64)
    for at, note, long, g, pan in ((0, 57, 17, 0.5, -0.2), (13, 64, 15, 0.34, 0.3), (31, 57, 18, 0.5, -0.1), (44, 62, 14, 0.3, 0.25), (52, 45, 17, 0.4, 0)): m.add(bow(note, long, swell(long, 0.30, 0.5, 0.45), 0.15, 1.1, 3), at, g, pan, 0.8, "cinema")
    play(p, [(22, 76, 0.13, 8), (24.6, 77, 0.10, 8), (51, 69, 0.11, 9)], 0.8, 0.8)
    return together(p, m, -3, wow=10, hiss=-70)


def stairs_layer(n):
    """Three of these, one for each flight. They share a clock and an A; none of them says major or minor."""
    m = mixed(48); air = L.ring_noise(48, lambda f: bp(180, 1500, 1)(f) / (f / 300) ** 0.5) * L.drift(48, 0.3, 0.3, 1)
    if n == 0:
        for at, note, long in ((0, 45, 18), (12, 57, 16), (24, 45, 18), (36, 57, 17)): m.add(bow(note, long, swell(long, 0.42, 0.45, 0.45), 0.12, 0.9, 2), at, 0.7, U(-0.25, 0.25), 0.7, "hall")
        return m.render() + 0.012 * norm(air)
    if n == 1:
        for at, note, long in ((3, 57, 15), (9, 62, 15), (21, 57, 14), (27, 62, 16), (39, 50, 14)): m.add(bow(note, long, swell(long, 0.40, 0.5, 0.4), 0.2, 1.0, 3), at, 0.6, U(-0.5, 0.5), 0.8, "hall")
        return m.render()
    for at, note, long in ((0, 81, 13), (8.5, 81.12, 12), (18, 81, 14), (28, 80.9, 13), (37, 81, 14)): m.add(bow(note, long, swell(long, 0.32, 0.5, 0.45), 0.3, 1.3, 1), at, 0.34, U(-0.5, 0.5), 1.0, "hall")
    for at, long in ((6, 9), (30, 10)): m.add(bow(69, long, [(0, 0)] + [(long * k / 60, (0.30 if k % 2 else 0.12) * np.sin(np.pi * k / 60)) for k in range(1, 60)] + [(long, 0)], 0.35, 1.2, 0), at, 0.4, 0.2, 0.9, "hall")
    return m.render()


def ring_answer(k):
    """Played with each ring: F, leaning, then down to the E the phone is on. Nearer each floor, and the last has the whole tune in it."""
    note, tone, far, wet = ((53, 0.10, 520, 1.0), (53, 0.16, 900, 0.8), (65, 0.22, 1900, 0.6), (65, 0.30, 5200, 0.35))[k]; m = L.S.Mix(6.4)
    m.add(bow([(0, note), (0.85, note - 1)], 5.6, [(0, 0), (0.5, 0.42), (1.3, 0.5), (3, 0.3), (5.6, 0)], tone, 0.9, 4, 0.16), 0.0, 0.8, 0, wet, "hall")
    if k > 1: m.add(bow([(0, note + 7.0), (0.95, note + 6)], 5.0, [(0, 0), (0.9, 0.2), (2, 0.24), (5, 0)], 0.2, 1.1, 3, 0.2), 0.1, 0.4, 0.2, wet, "hall")
    if k == 3: play(m, [(1.15, 76, 0.16, 5)], 0.7, 0.5)
    x = m.render().mean(0); return L.low(x, far, 1)


def slice_booth():
    """One phrase, late. The tune, and then the note it has been avoiding."""
    p, s = mixed(21, False), mixed(21, False)
    play(p, [(0.4, 69, 0.30, 7), (1.75, 65, 0.24, 7), (3.3, 64, 0.27, 8), (9.2, 62, 0.34, 9), (9.22, 50, 0.24, 9), (9.2, 38, 0.30, 9)], 1.0, 0.4, late=0.008)
    s.add(breath_in(0.8), 5.6, 0.05, 0.2, 0.3, "booth"); s.add(reedy([(0, 64), (2.75, 62)], 6.6, [(0, 0.05), (0.5, 0.35), (2.4, 0.5), (3.4, 0.46), (6.6, 0)], 0.9), 6.4, 0.34, 0.25, 0.5, "cinema")
    s.add(bow(45, 9, swell(9, 0.34, 0.4, 0.5), 0.15, 0.9, 3), 9.0, 0.5, -0.2, 0.7, "cinema")
    return together(p, s, 5, wow=7, loop=False, top=6500, hiss=-68)


# The drive: ninety-six seconds, four chords, four stems on one clock. Any of them can be heard with any other.
BARS = [(38, 45, (57, 60, 64)), (34, 41, (57, 62, 65)), (43, 50, (58, 62, 65)), (45, 52, (57, 62, 64))]
LONG96 = 96


def drive_floor():
    m = mixed(LONG96)
    for i, (lo, mid, top) in enumerate(BARS):
        o = i * 24
        m.add(bow(lo + 12, 16, swell(16, 0.5, 0.3, 0.4), 0.2, 0.8, 4), o - 1.5, 0.72, -0.15, 0.55, "cinema"); m.add(bow(mid + 12, 15, swell(15, 0.42, 0.4, 0.4), 0.22, 0.9, 5), o + 4, 0.5, 0.25, 0.6, "cinema")
        m.add(bow(lo + 12, 13, swell(13, 0.44, 0.35, 0.45), 0.2, 0.8, 4), o + 12.5, 0.62, -0.1, 0.55, "cinema"); m.add(bow(top[i % 3], 12, swell(12, 0.34, 0.5, 0.4), 0.2, 1.1, 5), o + 11, 0.36, 0.4, 0.7, "cinema")
        m.add(L.S.bass(lo, 6), o + 0.05, 0.16, 0, 0.1, "booth")
    return worn(m.render(), 7, True, 5200, -66)


def drive_calm():
    p, s = mixed(LONG96), mixed(LONG96)
    play(p, [(2.0, 64, 0.30, 9), (3.3, 65, 0.28, 9), (5.2, 69, 0.36, 10), (13.5, 72, 0.26, 9), (15.6, 69, 0.22, 9), (0.0, 50, 0.24, 11),
             (24.0, 46, 0.24, 11), (27.0, 62, 0.24, 9), (28.4, 65, 0.27, 9), (31.0, 69, 0.30, 10), (33.1, 67, 0.22, 9), (40.0, 65, 0.20, 9),
             (48.0, 55, 0.22, 11), (51.4, 70, 0.28, 9), (53.0, 69, 0.24, 9), (55.4, 65, 0.24, 10), (63.0, 62, 0.20, 9),
             (72.0, 57, 0.24, 11), (75.2, 64, 0.28, 9), (76.6, 65, 0.26, 9), (79.0, 69, 0.32, 10), (86.4, 64, 0.20, 10)], 0.95, 0.4)
    for at, pts, long, g in ((17.2, [(0, 69), (1.6, 67), (3.0, 65)], 6.0, 0.24), (56.6, [(0, 62), (1.4, 65), (3.2, 64)], 6.6, 0.24), (81.6, [(0, 62), (2.2, 61)], 5.0, 0.20)):
        s.add(breath_in(0.7), at - 0.75, 0.028, 0.3, 0.3, "booth"); s.add(reedy(pts, long, [(0, 0.05), (0.45, 0.42), (long * 0.6, 0.45), (long, 0)], 0.8), at, g, 0.3, 0.6, "cinema")
    # Things she recorded, far back, that happen to be in tune.
    for at, note in ((9.1, 74), (10.0, 74), (10.6, 69), (36.4, 74), (37.3, 77), (66.2, 74), (67.4, 69), (68.0, 74), (90.0, 69)): s.add(rigging(note), at, 0.030 * U(0.7, 1.1), -0.45, 0.8, "valley")
    return together(p, s, 9, wow=8, hiss=-66)


def drive_pressed():
    """Held breath: a semitone that will not move over, and a string damped with the flat of the hand."""
    m = mixed(LONG96); beat = 0.75
    for i, (lo, mid, top) in enumerate(BARS):
        o = i * 24
        for at, a, b, long in ((0.5, 64, 65, 9.5), (13 + i % 2, 65, 64, 7.0 + i)):
            trem = [(0, 0)] + [(k * long / 180, (0.52 if k % 2 else 0.24) * np.sin(np.pi * k / 180) ** 0.7) for k in range(1, 180)] + [(long, 0)]
            m.add(bow(a, long, trem, 0.75, 1.3, 0), o + at, 0.20, -0.35, 0.45, "cinema"); m.add(bow(b, long, swell(long, 0.36, 0.55, 0.3), 0.6, 1.2, 0), o + at, 0.20, 0.35, 0.45, "cinema")
        for k in range(32):
            if k % 8 in (2, 5, 7) or (i, k) in ((1, 16), (3, 24)): continue
            note = lo + 12 + (12 if k % 8 == 3 else 0); x = L.S.pizz(note, 0.45, 0.8) * np.exp(-T(0.45) * 14); x += 0.6 * L.unit(L.strike(0.45, L.loose_modes(180, 900, 8, 0.03, 0.4), 1.6, 0.6)); m.add(x, o + k * beat + L.rng.normal(0, 0.008), 0.10 * (1.0 if k % 8 == 0 else U(0.5, 0.75)), 0.1, 0.18, "booth")
    return worn(m.render(), 5, True, 5600, -72)


def drive_broken():
    """What is left of the tune when he has said it. The bow stops in the middle of notes; the tape does not hold."""
    s, p = mixed(LONG96), mixed(LONG96)
    cut = lambda long, g=0.42: [(0, 0), (0.5, g * 0.7), (long * 0.55, g), (long - 0.25, g * 0.8), (long - 0.08, 0.05), (long, 0)]
    for at, pts, long, g in ((1.5, [(0, 81)], 4.2, 0.5), (6.6, [(0, 77)], 3.1, 0.46), (11.8, [(0, 76)], 7.5, 0.5), (25.0, [(0, 81), (2.8, 77)], 5.4, 0.46), (33.4, [(0, 74)], 6.2, 0.42),
                             (49.5, [(0, 82)], 3.0, 0.42), (54.2, [(0, 77), (3.4, 76)], 7.8, 0.46), (73.5, [(0, 81)], 3.4, 0.5), (78.0, [(0, 76)], 9.5, 0.44)):
        s.add(bow(pts, long, cut(long), 0.35, 1.5, 9, 0.22), at, g, U(-0.25, 0.25), 0.9, "hall")
    s.add(kettle(81, 11), 40.0, 0.050, 0.4, 0.9, "hall"); s.add(kettle(76, 9), 87.5, 0.040, -0.4, 0.9, "hall")
    play(p, [(16.5, 52, 0.16, 11), (31.8, 53, 0.15, 11), (62.0, 50, 0.16, 11), (66.5, 64, 0.13, 9), (88.0, 52, 0.17, 12)], 0.8, 0.7)
    x = worn(s.render(), 12, True, 4600, -62); y = p.render(); return x + y * L.db(L.loudness(x) - 4 - L.loudness(y))


def slice_title():
    """After the black. It comes up from nothing, so that nobody jumps twice."""
    p, s = mixed(13, False), mixed(13, False)
    s.add(bow(50, 12, [(0, 0), (3.2, 0.5), (7, 0.55), (12, 0)], 0.25, 0.8, 5), 0, 0.7, -0.2, 0.7, "cinema"); s.add(bow(57, 11.4, [(0, 0), (4, 0.4), (7, 0.5), (11.4, 0)], 0.25, 0.8, 6), 0.4, 0.5, 0.25, 0.7, "cinema"); s.add(bow([(0, 65), (4.4, 64)], 9.8, [(0, 0), (3.2, 0.34), (6, 0.42), (9.8, 0)], 0.3, 1.0, 7, 0.2), 2.2, 0.40, 0.1, 0.8, "cinema")
    play(p, [(1.3, 64, 0.36, 9), (2.35, 65, 0.36, 9), (3.75, 69, 0.46, 9), (3.78, 38, 0.36, 9), (6.8, 76, 0.24, 6)], 1.0, 0.45, late=0.006)
    return together(p, s, 3, wow=6, loop=False, top=6500, hiss=-70)


def slice_end():
    """A minute for the names. Her figure is allowed to go up, twice. Then she stops the tape."""
    p, s = mixed(62, False), mixed(62, False); b = 1.02
    rows = [(41, 57, 60), (40, 55, 60), (38, 57, 60), (34, 58, 62), (41, 60, 64), (43, 58, 65), (36, 55, 62), (41, 57, 64)]
    left = []
    for i, (lo, a, c) in enumerate(rows):
        o = i * 6 + 1; left += [(o, lo, 0.34, 9), (o + 1, a, 0.20), (o + 2, c, 0.19), (o + 3, lo + 12, 0.22, 8), (o + 4, c, 0.17)] + ([(o + 5, a, 0.15)] if i % 2 == 0 else [])
    play(p, left, 0.6, 0.32, b)
    play(p, [(1, 64, 0.38), (2, 65, 0.38), (3.5, 69, 0.48), (9, 67, 0.36), (10.5, 64, 0.34), (13, 64, 0.38), (14, 65, 0.4), (15.5, 72, 0.5), (20, 70, 0.4), (21.5, 65, 0.36), (25, 72, 0.46), (26.5, 69, 0.4), (28, 67, 0.4), (32, 70, 0.4), (33.5, 67, 0.36), (37, 65, 0.36), (39, 62, 0.32), (43, 64, 0.38), (44, 65, 0.38), (45.6, 69, 0.42, 9), (49.5, 76, 0.24, 7)], 1.0, 0.36, b)
    for at, pts, long, g in ((12.4, [(0, 57), (4.8, 55), (9.6, 53)], 14.5, 0.5), (25.4, [(0, 60), (6, 62), (9, 65), (12.2, 64)], 18, 0.62), (43, [(0, 57), (6, 53)], 13, 0.5)): s.add(bow([(q * b, v) for q, v in pts], long * b, swell(long * b, 0.62, 0.3, 0.35), 0.4, 0.7, 11), at * b, g, -0.2, 0.55, "cinema")
    for i, (lo, *_ ) in enumerate(rows[2:]): s.add(bow(lo + 12, 7.4 * b, swell(7.4 * b, 0.42, 0.3, 0.4), 0.2, 0.7, 4), ((i + 2) * 6 + 0.6) * b, 0.45, 0.2, 0.5, "cinema")
    s.add(breath_in(0.7), 30.2 * b, 0.07, 0.3, 0.3, "booth"); s.add(reedy([(q * b, v) for q, v in ((0, 72), (3, 70), (4.5, 69), (7.5, 67))], 11 * b, [(0, 0.05), (0.5, 0.45), (7, 0.5), (11 * b, 0)], 0.7), 31 * b, 0.30, 0.35, 0.5, "cinema")
    s.add(kettle(76, 7.5, 0.5), 51.5, 0.055, 0.25, 0.4, "kitchen")
    x = together(p, s, 4, wow=5, loop=False, top=7500, hiss=-60); at = N(59.15); x[:, at:] = 0; x[:, at - 300:at] *= np.linspace(1, 0, 300); k = reel_off(); x[:, at - 200:at - 200 + len(k)] += k * 0.10 * np.abs(x).max(); return x


Q = lambda make, lufs, about, loop=True, tail=1.5: dict(make=make, lufs=lufs, about=about, loop=loop, group="music", kbps=144, tail=tail)
SLICE = {
    "score_car": Q(slice_car, -39, "The car: breath on a string and two notes, 64 s loop"),
    "score_stairs_1": Q(lambda: stairs_layer(0), -37, "The stairs, always: a held A, 48 s, stem 1 of 3"),
    "score_stairs_2": Q(lambda: stairs_layer(1), -38, "The stairs from the second flight, 48 s, stem 2 of 3"),
    "score_stairs_3": Q(lambda: stairs_layer(2), -42, "The stairs near the top, 48 s, stem 3 of 3"),
    "score_booth": Q(slice_booth, -29, "The booth, after the third place in the recording: one phrase, 21 s", False, 4.0),
    "score_drive_floor": Q(drive_floor, -33, "The drive, always: 96 s, stem 1 of 4"),
    "score_drive_calm": Q(drive_calm, -31, "The drive when he forgets to be careful: 96 s, stem 2 of 4"),
    "score_drive_pressed": Q(drive_pressed, -34, "The drive when he is pressed, or driven hard: 96 s, stem 3 of 4"),
    "score_drive_broken": Q(drive_broken, -34, "The drive after “That’s take seven”: 96 s, stem 4 of 4"),
    "score_title": Q(slice_title, -25, "The title, 13 s. Starts at nothing", False, 4.0),
    "score_end": Q(slice_end, -21, "The end of the first fifteen minutes, 60 s. She stops the tape", False, 0.02),
}
ANSWERS = dict(make=ring_answer, takes=4, level=-24, group="music", gain=-12, near=1.5, about="Under each ring on the stairs: F down to E, one for each floor")


def slice_make(name):
    """Stems of one cue have one length and one start, to the sample."""
    import foley
    s = SLICE[name]; L.seed("slice/" + name); x = s["make"](); path = L.AUDIO / "score" / f"{name}.m4a"
    if s["loop"]:
        x = L.master_loop(x, s["lufs"]); n = x.shape[1]; pre = 22050; L.write(path, np.concatenate([x[:, -pre:], x, x[:, :pre]], 1), s["kbps"]); info = dict(start=pre, frames=n, seconds=round(n / L.SR, 3))
    else:
        x = L.master_piece(x, s["lufs"], tail=s["tail"]); L.write(path, x, s["kbps"]); info = dict(start=0, frames=x.shape[1], seconds=round(x.shape[1] / L.SR, 3))
    return name, dict(file=f"score/{name}.m4a", files=[f"score/{name}.m4a"], kind="music", gain=0, loop=s["loop"], stream=True, near=1.5, about=s["about"], **info)


def main():
    import fnmatch, multiprocessing as mp, sys
    import foley
    asked = sys.argv[2:] or ["*"]; want = [n for n in SLICE if any(fnmatch.fnmatch(n, a) for a in asked)]
    with mp.Pool(11) as pool: made = dict(pool.map(slice_make, want, 1))
    for k in range(4):
        if not any(fnmatch.fnmatch("score_ring", a) for a in asked): break
        L.seed(f"slice/ring/{k}"); x = L.master_shot(ring_answer(k), -24, fade=0.6, trim=-70); L.write(L.AUDIO / "score" / f"score_ring_{k + 1}.caf", x)
        made[f"score_ring_{k + 1}"] = dict(file=f"score/score_ring_{k + 1}.caf", files=[f"score/score_ring_{k + 1}.caf"], kind="music", gain=-12, loop=False, stream=False, near=1.5, about=ANSWERS["about"], seconds=round(len(x) / L.SR, 3))
    foley.book(made); print(len(made), "cues")


if __name__ == "__main__":
    main()
