"""The score. Every story has a theme for its cover, a cue for investigating, one for the
accusation and one for the ending. Run with the names of cues to rebuild only those.

All cues loop. The last three seconds repeat the first three so two players can cross over."""
import sys

import numpy as np

import synth as S
from synth import Mix, save

LOOP = 3.0


def chords(m, rows, bar, voice, gain, wet=0.5, to="hall", lead=0.8, tail=1.6, **kw):
    for i, notes in enumerate(rows):
        for k, n in enumerate(notes):
            pan = 0 if len(notes) == 1 else -0.5 + k / (len(notes) - 1)
            m.add(voice(n, bar + lead + tail, **kw), i * bar - lead, gain, pan * 0.7, wet, to)


def line(m, notes, voice, gain, seconds=4.0, pan=0.0, wet=0.4, to="hall", **kw):
    for row in notes:
        at, n = row[:2]
        g = row[2] if len(row) > 2 else 1.0
        life = row[3] if len(row) > 3 else seconds
        m.add(voice(n, life, **kw), at + S.rng.normal(0, 0.008), gain * g * S.rng.uniform(0.9, 1.06), pan, wet, to)


def finish(m, name, lufs, colour=None):
    y = m.render()
    if colour:
        y = colour(y)
    save(S.high(y, 28), f"assets/audio/{name}.mp3", lufs=lufs, loop=LOOP)


# The Last Showing. D minor, after midnight. The tune falls three notes and never quite lands.
NOIR = [[53, 57, 60, 64], [50, 53, 57, 60], [50, 53, 58, 57], [49, 52, 55, 58], [53, 57, 61, 64], [52, 57, 60, 65], [50, 55, 58, 64], [49, 55, 57, 62]]
ROOTS = [38, 34, 31, 33, 38, 36, 40, 33]
FALL = [(0, 69), (1.25, 65), (3, 64), (7, 62), (14, 57), (17, 69), (18.25, 65), (20, 64), (24, 60), (29, 53), (31, 57), (34, 62), (35, 69), (40, 70), (41, 69), (45, 65), (47, 64), (49, 61), (55, 57), (58, 64)]


def marlow_theme():
    m = Mix(64, True)
    chords(m, NOIR, 8, S.strings, 0.052, 0.7, "cinema", bright=1150, attack=2.6, release=3.0)
    for i, r in enumerate(ROOTS):
        t = i * 8
        m.add(S.bass(r), t, 0.34, 0.05, 0.12, "cinema")
        m.add(S.bass(r + 7, 2.2), t + 4.5, 0.2, 0.05, 0.12, "cinema")
        m.add(S.bass(ROOTS[(i + 1) % 8] + (1 if i % 2 else -1), 0.9), t + 7.25, 0.17, 0.05, 0.12, "cinema")
        for k, n in enumerate(NOIR[i]):
            m.add(S.piano(n, 6, 0.24), t + 0.03 + 0.075 * k, 0.1, 0, 0.45, "cinema")
        m.add(S.piano(NOIR[i][-1] + 12, 4, 0.2), t + 5.3, 0.07, 0.2, 0.5, "cinema")
    line(m, FALL, S.piano, 0.36, 5.5, 0.08, 0.5, "cinema", touch=0.46)
    line(m, [(t + 2.3, n + 12, 0.5) for t, n in FALL if t in (0, 3, 17, 20, 35, 47)], S.vibes, 0.14, 4.5, -0.45, 0.9, "cinema")
    # A muted section answers the tune in the second half.
    line(m, [(33.8, 74, 1, 3.4), (36.6, 72, 0.8, 3.6), (40, 70, 1, 4.6), (52, 73, 0.8, 4), (55.6, 69, 1, 5.5)], S.strings, 0.1, pan=0.35, wet=0.8, to="cinema", bright=1900, players=5, attack=0.7, release=1.4)
    for b in range(32):
        m.add(S.brush(1.3, 1800, 7800, 2.0), b * 2 + 0.02, 0.024, 0.3 if b % 2 else -0.1, 0.25, "cinema")
        m.add(S.brush(0.2, 2600, 9500, 18), b * 2 + 1.0, 0.036, 0.25, 0.25, "cinema")
    finish(m, "marlow-theme", -19)


def marlow_search():
    m = Mix(96, True)
    beat = 0.75
    rows = [[50, 57, 60, 64], [50, 57, 58, 65], [48, 55, 58, 62], [49, 55, 57, 64]] * 2
    for i, row in enumerate(rows):
        t = i * 12
        for n in row[1:]:
            m.add(S.strings(n, 15.5, 4, 4, 820), t - 1.6, 0.036, (n - 59) / 14, 0.7, "cinema")
        # A small figure that keeps circling the same four notes, like re-reading a message.
        order = [0, 2, 1, 3, 2, 1, 2, 3]
        for b in range(16):
            if b % 8 == 7 or (i % 2 and b in (4, 12)):
                continue
            n = row[order[b % 8]] + (12 if b % 8 > 2 else 0)
            m.add(S.piano(n, 1.7, 0.2 + 0.1 * (b % 4 == 0)), t + b * beat, 0.15 * (0.75 + 0.25 * np.cos(b / 16 * S.TAU)), -0.2, 0.42, "cinema")
        root = [38, 34, 31, 33][i % 4]
        m.add(S.bass(root), t, 0.3, 0, 0.1, "cinema")
        m.add(S.bass(root + 12, 1.4), t + 6.75, 0.13, 0, 0.1, "cinema")
        for b in range(4):
            m.add(S.brush(1.0, 2400, 8200, 2.4), t + b * 3 + 1.5, 0.018, 0.4, 0.3, "cinema")
    line(m, [(9.8, 81, 1), (10.6, 77, 0.8), (11.9, 76, 0.8), (33.8, 74, 0.8), (34.7, 70, 0.8), (57.8, 81, 1), (58.6, 77, 0.8), (59.9, 76, 0.8), (62.2, 74, 0.7), (82, 73, 0.8), (83.2, 69, 0.9)], S.vibes, 0.13, 5, 0.42, 0.9, "cinema")
    finish(m, "marlow-search", -22.5)


def marlow_press():
    m = Mix(48, True)
    step = 0.375
    rows = [(38, 62, 65), (38, 61, 65), (36, 60, 64), (37, 58, 64)]
    for i, (root, a, b) in enumerate(rows):
        t = i * 12
        for k in range(32):
            n = root + (12 if k % 4 else 0) + (1 if k % 16 == 14 else 0)
            accent = 1.0 if k % 8 == 0 else 0.62 if k % 4 == 0 else 0.4
            m.add(S.pizz(n, 0.7), t + k * step, 0.34 * accent, -0.18 + 0.36 * (k % 2), 0.22, "cinema")
        for n in (a, b, a - 12):
            m.add(S.strings(n, 14, 5, 3, 1500, vibrato=14), t - 0.8, 0.055, (n - 60) / 16, 0.6, "cinema")
        m.add(S.boom(3.6, 62, 36, 0.15), t, 0.26, 0, 0.3, "cinema")
        m.add(S.boom(3.0, 58, 36, 0.1), t + 6, 0.15, 0, 0.3, "cinema")
    line(m, [(5, 69, 1), (5.75, 65, 0.8), (6.9, 64, 0.8), (29, 69, 1), (29.75, 65, 0.8), (30.9, 61, 1)], S.piano, 0.34, 5, 0.1, 0.8, "cinema", touch=0.62)
    m.add(S.riser(5.5, 300, 3000, 2.6), 42.5, 0.05, 0, 0.6, "cinema")
    finish(m, "marlow-press", -20)


def marlow_end():
    m = Mix(72, True)
    rows = [[53, 57, 60, 67], [52, 55, 60, 64], [50, 53, 57, 65], [50, 53, 58, 62], [53, 57, 60, 65], [52, 55, 58, 64], [50, 55, 58, 62], [52, 55, 60, 65], [53, 57, 60, 69]]
    roots = [41, 40, 38, 34, 33, 36, 31, 36, 29]
    chords(m, rows, 8, S.strings, 0.06, 0.7, "cinema", bright=1500, attack=2.2, release=3)
    for i, r in enumerate(roots):
        m.add(S.bass(r, 4.5), i * 8, 0.26, 0, 0.15, "cinema")
        for b, k in enumerate((0, 1, 2, 3, 2, 1)):
            m.add(S.piano(rows[i][k], 3.8, 0.22), i * 8 + b * 1.33, 0.13, 0, 0.45, "cinema")
    tune = [(0, 69), (1.33, 65), (2.67, 64, 1, 6), (8, 67), (9.33, 64), (10.67, 62, 1, 6), (16, 69), (17.33, 72), (20, 74, 1, 6), (26.7, 70), (29.3, 69, 1, 6), (32, 77), (33.33, 72), (34.67, 69, 1, 6), (41.3, 70), (44, 67, 1, 6), (50.7, 65), (53.3, 67), (56, 64), (58.7, 65, 1, 7), (66.7, 72, 0.6)]
    line(m, tune, S.piano, 0.38, 4.5, 0.05, 0.5, "cinema", touch=0.5)
    line(m, [(t, n + 12, 0.5, 5) for t, n in ((32, 77), (34.6, 69), (56, 64), (58.7, 65))], S.strings, 0.11, pan=0.3, wet=0.9, to="cinema", bright=2400, players=6, attack=1.0)
    finish(m, "marlow-end", -19.5)


# Wish You Were Here. F major with salt in it. Tremolo guitar and an electric piano by the pool.
TIDE = [[41, 48, 57, 60, 64], [40, 48, 55, 60, 62], [38, 45, 53, 60, 64], [36, 43, 52, 57, 60], [34, 41, 50, 57, 60], [33, 40, 52, 55, 61], [38, 45, 53, 57, 64], [36, 43, 50, 53, 58]]
POSTMARK = [(0.1, 72), (1.5, 69), (3, 67), (4.47, 64), (9, 65), (10.43, 69), (12, 67), (18, 65), (19.45, 69), (21, 73), (23, 72), (25, 69), (32, 72), (33.5, 69), (35, 67), (36.5, 76), (38, 74), (40, 72), (41.45, 69), (43, 65), (48, 65), (49, 69), (51, 72), (52.45, 73), (53, 76), (56, 74), (58, 69), (60, 67), (62.45, 64)]


def shaker(m, seconds, every, gain):
    k = 0
    while k * every < seconds - 0.01:
        soft = (1.0, 0.42, 0.7, 0.42)[k % 4]
        m.add(S.brush(0.11, 4200, 12500, 26), k * every + (0.016 if k % 2 else 0), gain * soft, 0.42, 0.12, "pool")
        k += 1


def tide_theme():
    m = Mix(64, True)
    for bar in range(16):
        t = bar * 4
        root, fifth, *top = TIDE[bar % 8]
        m.add(S.bass(root, 2.6), t, 0.32, 0, 0.08, "pool")
        m.add(S.bass(fifth if fifth < 46 else fifth - 12, 1.7), t + 2.5, 0.2, 0, 0.08, "pool")
        for k, n in enumerate(top):
            m.add(S.tine(n, 3.9, 0.34), t + 0.5 + 0.03 * k, 0.13, 0, 0.35, "pool")
            m.add(S.tine(n, 2.0, 0.2), t + 3.0 + 0.02 * k, 0.07, 0, 0.35, "pool")
        if bar >= 8:
            for k, n in enumerate(top):
                m.add(S.strings(n + (12 if k == 0 else 0), 6.2, 1.6, 2.2, 1700), t - 0.7, 0.034, -0.5 + k * 0.5, 0.7, "hall")
    line(m, POSTMARK, S.guitar, 0.5, 4.2, -0.22, 0.55, "spring")
    line(m, [(t + 0.02, n + 12, 0.7) for t, n in POSTMARK if t > 31], S.vibes, 0.1, 3.8, 0.45, 0.7, "hall")
    shaker(m, 64, 0.5, 0.03)
    finish(m, "tide-theme", -19)


def tide_search():
    m = Mix(96, True)
    for bar in range(16):
        t = bar * 6
        root, fifth, *top = TIDE[bar % 8]
        m.add(S.bass(root, 3.2), t, 0.24, 0, 0.08, "pool")
        run = [fifth, *top, top[1], top[0]]
        for k, n in enumerate(run):
            if (bar + k) % 5 == 4:
                continue
            m.add(S.guitar(n, 2.8, 4.6, 0.4, 0.35), t + 0.75 * k + 0.02, 0.3, -0.35 + 0.1 * k, 0.45, "spring")
        for k, n in enumerate(top):
            m.add(S.choir(n, 8.2, 2.4, 2.6) if bar % 2 == 0 else S.strings(n, 8.2, 2.6, 2.6, 900), t - 0.9, 0.03, -0.5 + 0.5 * k, 0.7, "hall")
    line(m, [(9, 76), (10.5, 72), (12.2, 69), (34.5, 74), (36, 69), (57, 76), (58.5, 72), (60.2, 69), (62, 67), (81, 73), (82.5, 76), (84.2, 72)], S.vibes, 0.13, 5, 0.4, 0.8, "hall")
    finish(m, "tide-search", -22.5)


def tide_press():
    m = Mix(48, True)
    rows = [[38, 53, 57, 64], [37, 53, 57, 61], [36, 53, 57, 60], [35, 50, 56, 62], [34, 50, 53, 60], [33, 49, 55, 58]]
    for bar, (root, *top) in enumerate(rows):
        t = bar * 8
        for k in range(16):
            m.add(S.pizz([root, top[0], top[1], top[0]][k % 4] + (12 if k % 8 == 6 else 0), 0.8), t + k * 0.5, 0.26 * (1 if k % 4 == 0 else 0.6), 0.25 * (-1) ** k, 0.25, "pool")
        for k, n in enumerate(top):
            m.add(S.strings(n, 10.4, 3.4, 2.4, 1400, vibrato=13), t - 0.8, 0.055, -0.5 + 0.5 * k, 0.6, "hall")
        m.add(S.bass(root, 4), t, 0.36, 0, 0.1, "pool")
        m.add(S.guitar(root + 24, 4.5, 6.2, 0.8, 0.6), t + 4, 0.3, -0.3, 0.7, "spring")
    finish(m, "tide-press", -20.5)


def tide_end():
    m = Mix(64, True)
    for bar in range(16):
        t = bar * 4
        root, fifth, *top = [TIDE[0], TIDE[4], TIDE[2], TIDE[7], TIDE[0], TIDE[1], TIDE[4], TIDE[3]][bar % 8]
        m.add(S.bass(root, 3), t, 0.32, 0, 0.1, "pool")
        for k, n in enumerate((fifth, *top, top[1], top[2], top[0], top[1])):
            m.add(S.guitar(n + (12 if n < 50 else 0), 2.6, 5, 0.3, 0.45), t + 0.5 * k, 0.24, -0.4 + 0.08 * k, 0.45, "spring")
        for k, n in enumerate(top):
            m.add(S.tine(n, 3.9, 0.3), t, 0.11, 0, 0.3, "pool")
            m.add(S.strings(n + 12 * (k == 0), 6.4, 1.8, 2.4, 1900), t - 0.8, 0.045, -0.5 + 0.5 * k, 0.7, "hall")
    tune = [(0, 76), (2, 72), (3, 69, 1, 5), (8, 72), (10, 69), (11, 67, 1, 5), (16, 77), (18, 76), (19, 72, 1, 5), (24, 74), (26, 72), (28, 69, 1, 5), (32, 76), (34, 72), (35, 69, 1, 5), (40, 72), (42, 74), (43, 76, 1, 5), (48, 77), (50, 76), (52, 72), (56, 69, 1, 7)]
    line(m, tune, S.piano, 0.36, 4, 0.12, 0.5, "hall", touch=0.5)
    shaker(m, 64, 0.5, 0.024)
    finish(m, "tide-end", -19.5)


# Please Hold. Long bowed drones, a detuned organ playing hold music from somewhere under the floor.
WALTZ = [(0, 71), (1, 66), (2, 63), (3, 64), (5, 66), (6, 68), (7, 64), (8, 61), (9, 63), (12, 71), (13, 66), (14, 63), (15, 61), (17, 63), (18, 59)]


def hold_music(m, at, beat, gain, detune=-0.2, sag=0.0):
    """The song on the line. It plays slightly flat and through a very small speaker."""
    tail = Mix(26 * beat)
    for t, n in WALTZ:
        tail.add(S.reed(n + detune - sag * t / 18, beat * 1.7), t * beat, 0.5)
    for bar in range(7):
        root = [47, 52, 49, 47, 47, 54, 47][bar]
        for k in (1, 2):
            for n in (root + 12, root + 16, root + 19):
                tail.add(S.reed(n + detune, beat * 0.55), (bar * 3 + k) * beat, 0.12)
    y = S.band(tail.render(), 420, 2500, 3)
    m.add(np.tanh(2.2 * y) * 0.6, at, gain, 0.1, 0.8, "valley")


def drones(m, rows, bar, gain=0.1):
    for i, (root, extra) in enumerate(rows):
        t = i * bar
        m.add(S.strings(root, bar + 9, 5, 5, 420, 6, 4), t - 3, gain, 0, 0.5, "valley")
        m.add(S.strings(root + 12, bar + 8, 6, 5, 620, 6, 5), t - 2.5, gain * 0.7, -0.4, 0.6, "valley")
        m.add(S.choir(extra, bar + 8, 6, 6, "oo"), t - 2, gain * 0.55, 0.45, 0.9, "valley")


def pineglass_theme():
    m = Mix(64, True)
    drones(m, [(35, 66), (36, 67), (30, 66), (35, 63)], 16)
    line(m, [(0, 71), (2.6, 66), (8, 60), (21, 71), (26, 72), (33, 66), (37.25, 59), (48, 71), (50.6, 66), (56, 60), (61, 59)], S.piano, 0.4, 7, -0.05, 1.1, "valley", touch=0.34)
    hold_music(m, 9, 0.62, 0.1)
    hold_music(m, 40, 0.66, 0.085, -0.45, 0.5)
    for t in (15, 47):
        m.add(S.shimmer(83, 14), t, 0.018, 0.3, 0.8, "valley")
    for t in (0, 16, 32, 48):
        m.add(S.boom(5, 52, 30, 0.08), t, 0.24, 0, 0.5, "valley")
    finish(m, "pineglass-theme", -20)


def pineglass_search():
    m = Mix(96, True)
    drones(m, [(35, 63), (31, 62), (36, 64), (34, 61), (35, 66), (30, 61)], 16, 0.08)
    line(m, [(4, 71, 0.8), (12, 66, 0.7), (27, 72, 0.7), (30, 67, 0.6), (41, 60), (55, 71, 0.8), (57.6, 66, 0.7), (72, 78, 0.6), (75, 71, 0.8), (88, 65, 0.8)], S.piano, 0.34, 8, 0.15, 1.2, "valley", touch=0.26)
    for t, f in ((18, 78), (49, 79), (80, 77)):
        m.add(S.shimmer(f, 12, 0.6), t, 0.016, -0.3, 0.9, "valley")
    hold_music(m, 60, 0.74, 0.05, -0.7, 1.2)
    finish(m, "pineglass-search", -23)


def pineglass_press():
    m = Mix(48, True)
    drones(m, [(35, 66), (36, 66), (34, 65)], 16, 0.1)
    for k in range(24):
        t = k * 2
        m.add(S.boom(1.6, 58, 38, 0.05), t, 0.4, 0, 0.2, "valley")
        m.add(S.boom(1.3, 54, 36, 0.03), t + 0.34, 0.24, 0, 0.2, "valley")
    for i, n in enumerate((78, 79, 77, 78, 79, 80)):
        m.add(S.strings(n, 10, 4, 3.4, 3200, 6, 20), i * 8 - 1, 0.03, 0.5 * (-1) ** i, 0.9, "valley")
    line(m, [(6, 71), (8.4, 66), (12, 60, 1, 8), (30, 72), (32.4, 66), (36, 58, 1, 8)], S.piano, 0.4, 6, 0, 1.1, "valley", touch=0.5)
    m.add(S.riser(7, 160, 2200, 2.4), 41, 0.045, 0, 0.8, "valley")
    finish(m, "pineglass-press", -20.5)


def pineglass_end():
    m = Mix(64, True)
    chords(m, [[47, 54, 59, 63], [44, 51, 59, 63], [40, 52, 59, 64], [42, 54, 58, 61]] * 2, 8, S.strings, 0.06, 0.7, "valley", bright=1300, attack=3, release=3)
    chords(m, [[66], [63], [64], [61], [66], [68], [71], [66]], 8, S.choir, 0.09, 1.0, "valley", attack=3, release=3)
    tune = [(0, 71), (2.6, 66), (5.2, 63, 1, 7), (10, 68), (12.6, 66, 1, 7), (17, 71), (19.6, 68), (22, 64, 1, 7), (27, 66), (29.5, 61, 1, 7), (32, 71), (34.6, 66), (37.2, 63, 1, 7), (42, 75), (44.6, 73), (47, 71, 1, 8), (53, 66), (56, 71, 1, 9)]
    line(m, tune, S.piano, 0.38, 5.5, 0, 0.8, "valley", touch=0.42)
    for i, r in enumerate((35, 32, 28, 30) * 2):
        m.add(S.bass(r + 12, 5), i * 8, 0.2, 0, 0.3, "valley")
    finish(m, "pineglass-end", -20)


CUES = {f.__name__.replace("_", "-"): f for f in (
    marlow_theme, marlow_search, marlow_press, marlow_end, tide_theme, tide_search, tide_press, tide_end,
    pineglass_theme, pineglass_search, pineglass_press, pineglass_end)}

if __name__ == "__main__":
    for name in sys.argv[1:] or CUES:
        S.rng = np.random.default_rng(sum(map(ord, name)))
        CUES[name]()
