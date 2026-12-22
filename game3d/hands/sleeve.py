"""The end of a coat sleeve with its knitted cuff, in the hand's millimetres: waxed cotton, a turned hem with two rows of stitching, a tab with a press stud. Copied from people/sleeve.py."""
import numpy as np
A = np.array
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))


def noise(u, v, seed, wrap):
    """Smooth noise that joins up round the arm: u in turns 0..1 times wrap cells, v in cells."""
    g = np.random.default_rng(seed).normal(0, 1, (wrap, 64)); u = np.asarray(u) * wrap; i = np.floor(u).astype(int); a = u - i; j = np.floor(v).astype(int); b = v - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); f = lambda p, q: g[p % wrap, q % 64]
    return (f(i, j) * (1 - a) + f(i + 1, j) * a) * (1 - b) + (f(i, j + 1) * (1 - a) + f(i + 1, j + 1) * a) * b


def tube(rows, n):
    I = np.arange(rows * n).reshape(rows, n); return np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4)


def make(seed=3, n=256, m=300, long=290.0, wide=1.0, start=-30.0):
    """Returns parts: name -> (V, F, UV in mm)."""
    t = np.linspace(0, 1, n, endpoint=False); th = t * 2 * np.pi; out = {}
    s = np.linspace(0, 1, m) ** 1.25 * long; T, S_ = np.meshgrid(t, s); hem = ease((S_ - 26) / 18); rx = (39.5 + 23 * ease(S_ / long)) * wide; ry = (33.0 + 27 * ease(S_ / long)) * wide
    # folds: long and slanting where the arm pulls the cloth, short and stacked just above the hem, deepest round the elbow
    stack = np.exp(-(S_ / 95) ** 2); bend = np.exp(-((S_ - 262) / 70) ** 2); f = (1 - stack) * (1.15 * noise(T + S_ * 0.0034, S_ / 74, seed, 4) + 0.62 * noise(T - S_ * 0.0052, S_ / 47, seed + 1, 5) + 0.26 * noise(T + S_ * 0.009, S_ / 26, seed + 7, 9)) + stack * (1.0 * noise(T + S_ * 0.0022, S_ / 30, seed, 4) + 0.6 * noise(T - S_ * 0.003, S_ / 16, seed + 1, 6)); fold = (np.abs(f) ** 0.8 - 0.72) * -(4.4 + 2.6 * bend); under = 0.5 + 0.5 * np.cos((T - 0.75) * 2 * np.pi); d = fold * hem * (0.55 + 0.75 * under) + 1.5 * noise(T, S_ / 60, seed + 2, 3) + 0.5 * noise(T, S_ / 5, seed + 3, 22) * hem
    d += -0.9 * np.exp(-((S_ - 27) / 1.6) ** 2) + 0.5 * np.exp(-((S_ - 22) / 7) ** 2) + (0.35 * noise(T, S_ / 9, seed + 4, 40)) * np.exp(-((S_ - 22) / 10) ** 2)          # the pull of the stitching
    R = lambda T, S_, d, rx, ry: np.stack([(rx + d) * np.cos(T * 2 * np.pi), (ry + d) * np.sin(T * 2 * np.pi), start - S_ + 1.6 * np.sin(T * 4 * np.pi + 1)], -1)
    shell = R(T, S_, d, rx, ry); lip = [(0.4, -0.7), (1.0, -1.6), (3, -2.1), (12, -2.4), (30, -2.8)]; inn = np.stack([R(t, np.full(n, a if k else -0.45), d[0] + b, rx[0], ry[0]) for k, (a, b) in enumerate(lip)]); V = np.concatenate([inn[::-1], shell]); uv = np.stack([np.tile(t, len(V)) * 250, np.repeat(np.concatenate([-A([l[0] for l in lip])[::-1] - 1, s]), n)], 1); out["coat"] = (V.reshape(-1, 3), tube(len(V), n), uv)
    lap = sum(np.roll(d, k, 1) for k in (-3, 3)) / 2 - d; lap[2:-2] += (d[:-4] + d[4:]) / 2 - d[2:-2]; make.ridge = np.concatenate([np.full((len(lip), n), 0.7), np.clip(-lap * 0.55, 0, 1) * hem + (1 - hem) * 0.5 * np.exp(-(S_ / 3.5) ** 2)]).ravel()      # where the wax has rubbed off: along the tops of the folds and the edge
    st = []                                                                       # stitches: short ropes sunk at both ends
    for row in (23.5, 27.5):
        k = 86
        for i in range(k):
            a = np.linspace(i / k + 0.0015, (i + 0.80) / k, 6); ss = np.full(6, row); jj = (a * n).astype(int) % n; rr = np.interp(row, s, np.arange(m)); q = R(a, ss, d[int(rr), jj] + 0.05 + 0.45 * np.sin(np.linspace(0, np.pi, 6)), rx[int(rr), 0], ry[int(rr), 0]); up = q * [1, 1, 0]; up /= np.linalg.norm(up, axis=1)[:, None]; st.append(np.stack([q + 0.30 * (np.cos(w) * up + np.sin(w) * A([0, 0, 1.0])) for w in np.linspace(0, 2 * np.pi, 6)[:-1]], 1))
    st = A(st); F0 = tube(6, 5); out["stitch"] = (st.reshape(-1, 3), np.concatenate([F0 + 30 * i for i in range(len(st))]), None)
    # tab: a strip of the same cloth, folded over a stud
    a = np.linspace(0.12, 0.34, 40); b = np.linspace(-9, 9, 14); Q, B = np.meshgrid(a, b); end = ease((Q - 0.315) / 0.03); B2 = B * (1 - 0.45 * end); edge = np.minimum((np.abs(B) - 9) * -1, 99); r = 2.0 - 1.2 * np.exp(-(edge / 0.8) ** 2) - 0.4 * np.exp(-((edge - 2.4) / 0.6) ** 2) + 0.8 * np.sin((Q - 0.12) * 20) ** 2 + 0.6 * np.exp(-((Q - 0.30) / 0.02) ** 2); ii = np.clip(np.searchsorted(s, 15 + B2), 0, m - 1); P = R(Q, 15 + B2, d[ii, (Q * n).astype(int) % n] + r, rx[ii, 0], ry[ii, 0]); I = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2]); F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); rim = np.concatenate([I[0], I[1:, -1], I[-1, ::-1][1:], I[1:-1, 0][::-1]]); low = P.reshape(-1, 3)[rim]; c = low * [1, 1, 0]; low = low - c / np.linalg.norm(c, axis=1)[:, None] * 2.6; k = len(rim); o = P.shape[0] * P.shape[1]; Fr = np.stack([rim, o + np.arange(k), o + (np.arange(k) + 1) % k, np.roll(rim, -1)], 1); out["tab"] = (np.vstack([P.reshape(-1, 3), low]), np.vstack([F, Fr]), np.vstack([np.stack([Q.ravel() * 250, B.ravel()], 1), np.zeros((k, 2))]))
    prof = [(0, 1.9), (2.2, 1.9), (3.4, 2.3), (4.6, 2.2), (5.4, 1.3), (5.0, 1.0), (4.2, 1.5), (3.0, 1.55), (0.01, 1.35)]; w = np.linspace(0, 2 * np.pi, 33)[:-1]; ax = R(A([0.303]), A([15.0]), d[np.searchsorted(s, 15), int(0.303 * n)] + 2.0, rx[0, 0], ry[0, 0])[0]; no = ax * [1, 1, 0]; no /= np.linalg.norm(no); tx = np.cross([0, 0, 1.0], no); out["stud"] = (np.concatenate([ax + no * h + r_ * (np.cos(w)[:, None] * tx + np.sin(w)[:, None] * A([0, 0, 1.0])) for r_, h in prof]), tube(len(prof), 32), None)
    # knitted cuff inside, holding the wrist
    n2, m2 = 480, 60; t2 = np.linspace(0, 1, n2, endpoint=False); z2 = np.linspace(0, 1, m2); T2, Z2 = np.meshgrid(t2, z2); rib = np.abs(np.sin(T2 * np.pi * 44)) ** 0.7; turn = np.sin(np.clip(Z2 / 0.10, 0, 1) * np.pi / 2); rr = 1.5 * rib + 3.2 * turn + 0.5 * noise(T2, Z2 * 5, seed + 9, 6) - 0.6; Vc = np.stack([(29.5 * wide * 0.99 + rr) * np.cos(T2 * 2 * np.pi), (20.5 + rr) * np.sin(T2 * 2 * np.pi), start + 15 - Z2 * 60], -1); out["knit"] = (Vc.reshape(-1, 3), tube(m2, n2), np.stack([T2.ravel() * 200, Z2.ravel() * 60], 1))
    return out


def lie(P, W0=None): return P
