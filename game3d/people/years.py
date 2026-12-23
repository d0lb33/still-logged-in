"""What years and weight do to the shape of a face. people/facekit.py calls this only for somebody whose description has shape.age, shape.full, shape.ears or shape.apple.
Every place is given on the painter's face (C: x to the side, f forward, z up, in mm; the eyes are at z 0, the mouth at -63), so it lands right on any skull. Volumes are moved here; the fine lines are the skin's (people/skin.py, "old").
The lids' own edge, the lips' inner edge and the ring of the neck stay where they are: they have to meet eyes, teeth and collar."""
import numpy as np
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))


def along(P, line):
    """How far each place (x, z) lies from a line, + on its outer side, and how far along it (0 to 1)."""
    L = np.asarray(line, float); a, b = L[:-1], L[1:]; d = b - a; n = (d * d).sum(1); t = np.clip(((P[:, None] - a) * d).sum(-1) / n, 0, 1); q = P[:, None] - a - t[..., None] * d; r = np.linalg.norm(q, axis=2); i = r.argmin(1); k = np.arange(len(P)); s = np.sqrt(n); run = (np.r_[0, np.cumsum(s)[:-1]][i] + t[k, i] * s[i]) / s.sum(); side = np.sign(q[k, i, 0] * -d[i, 1] + q[k, i, 1] * d[i, 0]); return r[k, i] * side, run


def years(V, C, N, age=0.0, full=0.0, ears=0.0):
    """V: the face's points; C: their places; N: outward. age 0 to 1. full -1 gaunt to 1 heavy. ears: mm longer. Returns the points moved."""
    x, f, z = np.abs(C[:, 0]), C[:, 1], C[:, 2]; sx = np.sign(C[:, 0]); O = np.stack([sx, 0 * x, 0 * x], 1); Y, Z = np.array([0, 1.0, 0]), np.array([0, 0, 1.0]); D = np.zeros_like(V); front = ease((f + 95) / 25)
    g = lambda c, r: np.exp(-(((np.stack([x, f, z], 1) - np.array(c, float)) / np.array(r, float)) ** 2).sum(1)); mid = lambda w: w[:, None]; P = np.stack([x, z], 1)
    lid = np.clip(np.hypot((x - 31) / 17.5, (z - 0.5) / 6.3), 0, 9); free = ease((lid - 0.95) / 0.45)                                                                       # 0 on the edges of the lids and in the eye
    gauntly, heavy = max(0.0, -full), max(0.0, full); a = float(age); lean = a * (1 - 0.75 * heavy)                                            # weight hides years: it fills what they hollow
    # ---- brow and upper lid: everything above the eye comes down, most at the outer end, and lies over the lid's fold
    D -= mid(a * free * (3.4 * g((52, -5, 15), (15, 26, 13)) + 1.3 * g((22, 8, 17), (15, 20, 11)) + 1.6 * g((38, 0, 9.5), (13, 16, 4.6)))) * Z
    D += mid(a * free * (1.5 * g((37, 0, 9.0), (13, 14, 3.6)) + 0.7 * g((24, 3, 9.5), (9, 14, 3.4)))) * N
    D -= mid(lean * free * 1.7 * g((19, 3, 10.5), (7, 12, 4.5))) * N                                                                         # the hollow above the inner corner
    # ---- under the eye: a bag, the groove below it, and the cheek that has slid away from it
    s, t = along(P, [(15, -9.5), (21, -15.5), (29, -18.6), (38, -18.0), (46, -13.5)]); w = front * ease((f + 40) / 20) * ease((z + 34) / 8) * ease((x - 11) / 5) * ease((54 - x) / 8)
    D += mid(a * w * free * (1.9 * np.exp(-(((z + 11.8) / 3.7) ** 2)) * np.exp(-(((x - 29) / 11) ** 2)) - 1.5 * np.exp(-((s / 2.8) ** 2)) * (1 - 0.45 * t))) * N
    D -= mid(lean * 1.4 * g((33, 2, -27), (15, 20, 8))) * N
    # ---- temples and cheeks fall in, the cheekbone stays
    D -= mid((lean * 3.0 + 2.6 * gauntly) * g((62, -33, 27), (13, 24, 19))) * O; D -= mid((lean * 1.9 + 3.0 * gauntly) * g((52, -18, -52), (17, 28, 21))) * (0.8 * N + 0.2 * O)
    D += mid(0.9 * lean * g((52, -12, -21), (13, 18, 8))) * N
    # ---- from the wing of the nose past the mouth: a fold, with the cheek hanging over it; and on down to the jaw
    s, t = along(P, [(15.8, -35), (19.5, -41), (25.0, -50), (30.0, -59), (33.2, -67)]); s = -s if (s[(x > 45) & (np.abs(z + 50) < 8)] < 0).mean() > 0.5 else s; w = front * ease((f + 45) / 25) * ease((z + 72) / 14) * ease((-31 - z) / 8)
    D += mid((0.45 * heavy + a) * w * (2.2 * np.exp(-(((s - 7.5) / 6.5) ** 2)) * ease(s / 6 + 0.5) - 0.9 * np.exp(-(((s + 0.8) / 3.6) ** 2)))) * N; D -= mid(a * w * 1.6 * np.exp(-(((s - 7) / 7.5) ** 2))) * Z
    s, t = along(P, [(31.5, -68), (33.2, -76), (33.0, -86), (30.5, -95)]); s = -s if (s[(x > 45) & (np.abs(z + 82) < 8)] < 0).mean() > 0.5 else s; w = front * ease((-67 - z) / 11) * ease((z + 101) / 12)
    D += mid(a * w * (0.7 * np.exp(-(((s - 9) / 7.0) ** 2)) - 0.45 * np.exp(-((s / 4.5) ** 2)))) * N
    # ---- the jaw loses its line: a soft bag beside the chin, and the skin under it hangs
    j = g((43, -18, -92), (13, 22, 13)); D += mid(a * (0.75 + 0.5 * heavy) * j) * (-4.6 * Z + 1.5 * O + 0.8 * Y); D -= mid(a * 1.0 * g((28, -2, -100), (7, 14, 9))) * N
    under = g((0, -26, -114), (30, 27, 13)); D -= mid((2.6 * a + 8.5 * heavy) * under) * Z; D += mid(3.0 * heavy * under) * Y
    hang = ease((-108 - z) / 12) * ease((z + 158) / 22) * ease((f + 78) / 22); D += mid(hang * a * (1 - 0.6 * heavy) * (3.0 * np.exp(-(((x - 11.5 - 0.10 * (-120 - z)) / 3.8) ** 2)) - 1.0 * np.exp(-((x / 6.0) ** 2)))) * (0.9 * Y + 0.1 * N)
    # ---- weight: cheeks, jaw, chin, neck and lids, everywhere the same soft layer
    D += mid(heavy * (5.5 * g((50, -14, -56), (21, 30, 25)) + 6.5 * g((55, -36, -82), (22, 34, 22)) + 1.8 * g((36, 2, -30), (18, 22, 15)) + 2.2 * g((0, 8, -101), (24, 16, 12)))) * N; D += mid(heavy * 4.4 * ease((-92 - z) / 34) * ease((z + 160) / 30) * ease((f + 150) / 60)) * N
    D += mid(heavy * free * 0.7 * g((32, 0, 9), (14, 14, 4))) * N; D -= mid(gauntly * 1.6 * g((57, -34, -76), (16, 26, 14))) * N
    # ---- nose: the tip sinks and the whole of it grows on; the mouth sinks back and its corners down
    n = g((0, 26, -34), (11, 14, 11)); D += mid(a * n) * (-2.6 * Z + 0.8 * Y); D += mid(a * 0.8 * g((14, 13, -37), (5, 9, 7))) * N
    D -= mid(a * 1.3 * ease((-46 - z) / 8) * ease((z + 88) / 14) * ease((30 - x) / 14) * ease((f + 6) / 8)) * Y; D -= mid(a * 1.5 * g((28, 4, -66), (7, 12, 7))) * Z
    # ---- ears never stop growing
    e = ease((x - 70) / 7) * ease((-62 - f) / 10) * ease((z + 70) / 10) * ease((55 - z) / 10); L = 5.5 * a + ears; D += mid(e * L * np.clip((z + 4) / 32, -1.25, 0.9)) * Z; D += mid(e * 0.10 * L) * O
    D *= mid(ease((z + 160) / 22)); return V + D
