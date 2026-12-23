"""What people have on their heads and carry: hats made to the shape of their own head, an umbrella in the right hand, a bag on a strap, a backpack. Used by dress.py and send.py. Every part: points, triangles, colour and roughness per point; metres."""
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import ConvexHull, cKDTree
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "cloth")]
import _j_rig as S
from _j_rig import REST, V, ramp, unit
from boots import grid, noise
tris = lambda q: np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
def bell(x, c, w): return np.exp(-((x - c) / w) ** 2)
def outward(P, T, C):
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); return T if (n * (P[T].mean(1) - C)).sum() > 0 else T[:, ::-1]
def join(parts):
    P, T, C, R, b = [], [], [], [], 0
    for p, t, c, r in parts: P.append(p); T.append(t + b); C.append(np.broadcast_to(c, p.shape)); R.append(np.broadcast_to(r, len(p))); b += len(p)
    return np.vstack(P), np.vstack(T), np.vstack(C).astype(float), np.concatenate(R).astype(float)
def tube(p, r, k=8, cap=True):
    p = np.asarray(p, float); t = unit(np.gradient(p, axis=0)); u = unit(np.cross(t[0], [0.31, 0.52, 0.79])); U = [u]
    for a in t[1:]: u = unit(u - a * (u @ a)); U.append(u)
    U = np.array(U); W = np.cross(t, U); a = np.arange(k) / k * 2 * np.pi; r = np.broadcast_to(r, len(p))[:, None, None]; P = (p[:, None] + r * (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * W[:, None])).reshape(-1, 3); T = tris(grid(len(p), k)); return P, outward(P, T, np.repeat(p, k, 0)[T].mean(1)) if True else T
def plate(top, thick, n, m, close=False):
    """A sheet given as a grid of points, made thick downward along its normal, with its edge."""
    G = top.reshape(n, m, 3); N = unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))); N = N if N[..., 2].mean() > 0 else -N; low = G - N * thick; ring = lambda X: np.concatenate([X[0], X[1:, -1], X[-1, :-1][::-1], X[1:-1, 0][::-1]]); a, b = ring(G), ring(low); k = len(a); q = grid(n, m, False); P = np.vstack([G.reshape(-1, 3), low.reshape(-1, 3), a, b]); c = P[:2 * n * m].mean(0)
    T1 = tris(q); nn = np.cross(P[T1[:, 1]] - P[T1[:, 0]], P[T1[:, 2]] - P[T1[:, 0]]).sum(0); T1 = T1 if nn[2] > 0 else T1[:, ::-1]; e = outward(P, tris(grid(2, k)) + 2 * n * m, c); return P, np.vstack([T1, T1[:, ::-1] + n * m, e])


# ---------------------------------------------------------------- hats
EDGE = dict(beanie=(0.012, -0.024, -0.056), cap=(0.034, 0.020, -0.020), flatcap=(0.032, 0.022, -0.014))          # how high its edge runs in front, over the ears and behind, from the middle of the head
class Hat:
    def __init__(s, kind, skull, colour):
        s.kind, s.k = kind, skull; m, n = (240, 46) if kind == "beanie" else (192, 40); s.phi = np.arange(m) / m * 2 * np.pi; s.end = s.edge(s.phi); t = np.linspace(0.002, 1, n)[:, None]; th = t * s.end[None]; D = np.stack([np.sin(th) * np.sin(s.phi), -np.sin(th) * np.cos(s.phi), np.cos(th)], -1); r = skull.at(D); front = np.cos(s.phi)[None]; c = np.array(colour, float); parts = []
        if kind == "beanie":
            fold = 0.70; cuff = ramp(t, fold - 0.012, fold + 0.004); r = r + 0.0040 + 0.0050 * cuff - 0.0030 * ramp(t, 0.975, 1.0) + 0.013 * bell(th, 0.12, 0.70) * (1 - 0.45 * front) - 0.0025 * bell(t, fold - 0.02, 0.02) + 0.0011 * np.cos(s.phi * 80)[None] * ramp(t, 0.05, 0.25) * (1 + 0.4 * cuff) + 0.0014 * np.sin(th * 21 + 3 * np.sin(s.phi * 2)) * (1 - cuff) * ramp(t, 0.1, 0.4)
        elif kind == "cap":
            seam = np.abs((s.phi / (np.pi / 3) + 0.5) % 1 - 0.5) * (np.pi / 3) * 0.09; r = r + 0.0045 + 0.012 * bell(th, 0.35, 0.55) * (0.65 + 0.35 * front) + 0.0008 * bell(seam, 0, 0.0016)[None] - 0.0006 * bell(seam, 0.0045, 0.0010)[None] + 0.0012 * ramp(t, 0.90, 0.93)
        else: r = r + 0.0040 + 0.014 * bell(t, 0.66, 0.24) * (1 + 0.9 * np.maximum(front, 0)) + 0.012 * bell(t, 0.96, 0.12) * np.maximum(front, 0) ** 2
        P = skull.C + D * r[..., None]
        if kind == "flatcap": top = P[..., 2].max(); lim = top - 0.018 - 0.045 * ramp(-(P[..., 1] - skull.C[1]), 0.0, 0.13); P[..., 2] = np.where(P[..., 2] > lim, lim + (P[..., 2] - lim) * 0.45, P[..., 2])          # flat, and sloping down to the front
        inn = P[-1] - D[-1] * 0.0035; up = inn + (P[-6] - P[-1]) * 1.0 - D[-1] * 0.001; G = np.concatenate([P, inn[None], up[None]]).reshape(-1, 3); T = outward(G, tris(grid(n + 2, m)), skull.C); q = noise(G, 0.02, 5) * 0.5 + noise(G, 0.004, 6) * 0.5; C = c * (0.70 + 0.6 * q)[:, None]
        if kind == "flatcap": sp = np.random.default_rng(4).random(len(G)); C = C * (0.94 + 0.12 * sp)[:, None]
        C[-2 * m:] *= 0.45; parts.append((G, T, C, 0.85))
        if kind != "beanie":                                 # the peak
            w, long, drop = (1.02, 0.072, 0.020) if kind == "cap" else (0.98, 0.054, 0.013); a = np.linspace(-w, w, 33); b = np.linspace(0, 1, 9)[:, None]; th = s.edge(a) + (0.012 if kind == "cap" else -0.05); d = np.stack([np.sin(th) * np.sin(a), -np.sin(th) * np.cos(a), np.cos(th)], -1); base = skull.C + d * (skull.at(d) + 0.0035)[:, None]; k = np.sqrt(np.clip(1 - (a / w) ** 2, 0, 1)); go = np.stack([0.10 * np.sin(a) * k, -k, 0 * a], 1) * long; X = base[None] + go[None] * b[..., None]; fade = 1 if kind == "cap" else np.minimum(k / 0.55, 1)[None]          # toward its ends the peak runs out into the edge
            X[..., 2] += (-drop * b * (0.35 + 0.65 * (a / w) ** 2)[None] - 0.010 * b**2) * fade + 0.003 * (b == 0); p, t_ = plate(X.reshape(-1, 3), 0.0028 if kind == "cap" else 0.0046, 9, 33); q = noise(p, 0.02, 8); e = np.tile(np.repeat(b[:, 0], 33), 2); e = np.r_[e, np.ones(len(p) - len(e))]; C = np.tile(c, (len(p), 1)) * (0.72 + 0.5 * q)[:, None]; C[33 * 9:2 * 33 * 9] *= 0.4; C = C * (1 - 0.45 * np.exp(-((e - 0.875) / 0.05) ** 2) - 0.35 * np.exp(-(e / 0.10) ** 2))[:, None] if kind == "flatcap" else C; parts.append((p, t_, C, 0.8))
            if kind == "cap": z = P[0].mean(0); a = np.arange(12) / 12 * 2 * np.pi; g = np.concatenate([np.c_[r_ * np.cos(a), r_ * np.sin(a), np.full(12, h)] for r_, h in ((0.0075, -0.001), (0.0070, 0.0025), (0.0040, 0.0042), (0.0002, 0.0046))]) + z; parts.append((g, outward(g, tris(grid(4, 12)), z), c * 0.8, 0.8))
        s.P, s.T, s.C, s.R = join(parts); d_ = unit(s.P - skull.C); th_ = np.arccos(d_[:, 2].clip(-1, 1)); ph_ = np.arctan2(d_[:, 0], -d_[:, 1]); s.uv = np.stack([th_ * np.sin(ph_), th_ * np.cos(ph_)], 1) * 0.1 / 0.4 + 0.5 if kind == "flatcap" else np.zeros((len(s.P), 2))          # where the weave lies
    def edge(s, phi):
        """The angle from straight up at which the hat ends, for each way round."""
        a, b, c = EDGE[s.kind]; f = np.cos(phi); z = np.where(f > 0, b + (a - b) * np.abs(f) ** 1.3, b + (c - b) * np.abs(f) ** 1.3); th = np.full_like(np.asarray(phi, float), 1.4)
        for _ in range(12): d = np.stack([np.sin(th) * np.sin(phi), -np.sin(th) * np.cos(phi), np.cos(th)], -1); th = np.arccos(np.clip(z / s.k.at(d), -0.99, 0.99))
        return th
    def press(s, h):
        """Hair (rest pose) under the hat lies flat on the head; below its edge it comes out again."""
        q = h.reshape(-1, 3) - s.k.C; r = np.linalg.norm(q, axis=1); d = q / r[:, None]; th = np.arccos(d[:, 2].clip(-1, 1)); phi = np.arctan2(d[:, 0], -d[:, 1]); i = (phi % (2 * np.pi)) / (2 * np.pi) * len(s.phi); e = s.end[i.astype(int) % len(s.phi)]; under = ramp(th - e, 0.24, 0.02); lie = np.repeat(np.random.default_rng(2).random(len(h)), h.shape[1]); flat = np.minimum(r, s.k.at(d, "skin") + 0.0006 + 0.0032 * lie); return (s.k.C + d * (r + (flat - r) * under)[:, None]).reshape(h.shape)


# ---------------------------------------------------------------- an umbrella: up along +x of the hand (toward the thumb), 0 where the fist closes on it
def umbrella(colour):
    c = np.array(colour, float); R_, H_, top = 0.545, 0.175, 0.735; parts = []; n, k = 15, 8 * 8; f = np.arange(k) / 8 % 1; a = np.arange(k) / k * 2 * np.pi; s = np.linspace(0.012, 1, n)[:, None]; mid = 4 * f * (1 - f); rr = R_ * s * (1 - 0.050 * mid * s**3); z = top - H_ * (0.55 * s**2 + 0.45 * s**3.2) - 0.030 * mid * s**1.6 + 0.018 * mid * s**5
    X = np.stack([rr * np.cos(a), rr * np.sin(a), z], -1).reshape(-1, 3); T = outward(X, tris(grid(n, k)), V(0, 0, 0)); q = noise(X, 0.12, 3); rib = ramp(np.abs(((np.arange(k) / 8 + 0.5) % 1) - 0.5), 0.0, 0.12); shade = np.tile(0.80 + 0.2 * rib, n) * (0.85 + 0.3 * q); C = c * shade[:, None]; parts += [(X, T, C, 0.42), (X - [0, 0, 0.0018], T[:, ::-1], C * 0.55, 0.75)]          # both sides of the cloth: it lets no lamp through
    ring = X[-k:]; parts.append((np.vstack([ring, ring - [0, 0, 0.0018]]), outward(np.vstack([ring, ring - [0, 0, 0.0018]]), tris(grid(2, k)), V(0, 0, top - 0.2)), c * 0.7, 0.6)); steel = np.array([0.20, 0.20, 0.21])
    for j in range(8):
        i = np.arange(n) * k + j * 8; parts.append((*tube(np.vstack([X[i] - [0, 0, 0.0045], X[i[-1]] + [0.010 * np.cos(a[j * 8]), 0.010 * np.sin(a[j * 8]), -0.006]]), 0.0017, 5), steel * 0.8, 0.35)); run = V(0, 0, top - 0.235); parts.append((*tube(np.stack([run + V(np.cos(a[j * 8]), np.sin(a[j * 8]), 0) * 0.010, X[i[7]] - [0, 0, 0.006]]), 0.0016, 5), steel * 0.8, 0.35))
    parts.append((*tube(np.stack([V(0, 0, z) for z in np.linspace(-0.055, top + 0.004, 8)]), 0.0052, 10), steel, 0.25)); parts.append((*tube([(0, 0, top - 0.262), (0, 0, top - 0.258), (0, 0, top - 0.215), (0, 0, top - 0.211)], [0.004, 0.011, 0.011, 0.004], 12), c * 0.2 + 0.01, 0.5)); parts.append((*tube([(0, 0, top - 0.002), (0, 0, top + 0.006), (0, 0, top + 0.050), (0, 0, top + 0.055)], [0.010, 0.009, 0.0045, 0.001], 12), steel * 0.6, 0.3))
    t = np.linspace(0, np.pi * 1.08, 18); hook = np.vstack([[(0, 0, z) for z in (0.062, 0.056, 0.030, 0.0, -0.030, -0.058)], np.c_[0.036 * (1 - np.cos(t)), 0 * t, -0.060 - 0.036 * np.sin(t)]]); w = np.array([0.0060] + [0.0105] * (len(hook) - 2) + [0.0060]); p, tt = tube(hook, w, 12); parts.append((p, tt, np.array([0.050, 0.024, 0.011]) * (0.7 + 0.6 * noise(p * [3, 3, 1], 0.012, 9))[:, None], 0.35)); P, T, C, R = join(parts); return P[:, [2, 1, 0]] * [1, -1, 1], T, C, R          # its axis along the first axis: x' = up, a turn, not a mirror
GRIP = V(0.004, -0.030, 0.078)                                            # where the fist's middle is, in the hand's own axes from the wrist


# ---------------------------------------------------------------- bags: they ride on the coat, picture by picture
def box(w, h, d, round_, colour, flap=None, seed=1):
    """A soft bag: x across, y outward (away from the body), z up from the bottom; its back lies in y = 0."""
    n, m = 26, 40; a = np.arange(m) / m * 2 * np.pi; e = 0.42; sq = lambda t: np.sign(t) * np.abs(t) ** e; rows = []
    for t in np.linspace(0, 1, n): k = np.sqrt(np.clip(1 - np.clip((np.abs(t - 0.5) - 0.5 + round_ / h) / (round_ / h), 0, 1) ** 2, 0.0, 1)) * 0.94 + 0.06; bulge = 1 + 0.10 * np.sin(np.pi * t) - 0.10 * t; rows.append(np.stack([w / 2 * sq(np.cos(a)) * (k * 0.25 + 0.75 if 0 < t < 1 else 0.6), d / 2 + d / 2 * sq(np.sin(a)) * k * bulge * 0.95, np.full(m, t * h)], 1))
    P = np.array(rows).reshape(-1, 3); P = np.vstack([P, P[:m].mean(0), P[-m:].mean(0)]); T = np.vstack([tris(grid(n, m)), np.c_[np.full(m, n * m), np.roll(np.arange(m), -1), np.arange(m)], np.c_[np.full(m, n * m + 1), (n - 1) * m + np.arange(m), (n - 1) * m + np.roll(np.arange(m), -1)]]); T = outward(P, T, P.mean(0)); P = P + (noise(P, 0.07, seed) - 0.5)[:, None] * [0.004, 0.014, 0.004]; P[:, 1] = np.maximum(P[:, 1], 0); q = noise(P, 0.03, seed + 1) * 0.6 + noise(P, 0.006, seed + 2) * 0.4; return P, T, np.array(colour, float) * (0.65 + 0.7 * q)[:, None], np.full(len(P), 0.7)


def section(X, T, o, e1, e2):
    """The tight thread round the cloth in the plane through o along e1, e2: its hull there, in order, as (a, b) along e1 and e2."""
    n = np.cross(e1, e2); s = (X - o) @ n; E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E = E[s[E[:, 0]] * s[E[:, 1]] < 0]; k = s[E[:, 0]] / (s[E[:, 0]] - s[E[:, 1]]); P = X[E[:, 0]] * (1 - k)[:, None] + X[E[:, 1]] * k[:, None] - o; q = np.stack([P @ e1, P @ e2], 1); h = q[ConvexHull(q).vertices]; h = np.vstack([h, h[:1]]); return along(h, max(40, int(np.linalg.norm(np.diff(h, axis=0), axis=1).sum() / 0.006)))[:-1]
def along(p, n): l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.linspace(0, l[-1], n); return np.stack([np.interp(t, l, p[:, i]) for i in range(p.shape[1])], 1)
def arc(q, start, end, up):
    """The part of a hull from nearest start to nearest end, the way that passes nearest up."""
    i, j, u = (((q - p) ** 2).sum(1).argmin() for p in (start, end, up)); k = len(q); a = [(i + t) % k for t in range((j - i) % k + 1)]; b = [(i - t) % k for t in range((i - j) % k + 1)]; return q[a if u in a else b]
def ribbon(p, N, wide, thick, lift):
    t = unit(np.gradient(p, axis=0)); N = unit(N - t * (N * t).sum(1, keepdims=True)); w = np.cross(t, N) * wide / 2; o = p + N * lift; return np.stack([o + w, o + w * 0.97 + N * thick, o - w * 0.97 + N * thick, o - w], 1).reshape(-1, 3)
def loops(x, parts, w):
    """Smooth in time, each movement a ring of its own; parts: how many pictures each has."""
    o, a = [], 0
    for n in parts: o.append(gaussian_filter1d(x[a:a + n], w, axis=0, mode="wrap")); a += n
    return np.concatenate(o)


def carried(kind, colour, X, N, T, body, J, R, parts):
    """X, N (pictures, points, 3): the coat; T its triangles; body: which of its points are on the trunk; J, R: joints and turnings per picture. -> points per picture, triangles, colour, roughness, and the coat pressed by it."""
    tb = T[body[T].all(1)]; m = len(X); X = X.copy(); Z = V(0, 0, 1)
    if kind == "bag":
        P, F, C, Ro = box(0.33, 0.26, 0.095, 0.035, colour, seed=11); lid, ft = plate(np.stack(np.meshgrid(np.linspace(-0.168, 0.168, 15), np.linspace(0, 1, 13), indexing="xy"), -1).reshape(-1, 2) @ np.array([[1, 0, 0], [0, 0, 0]]) + np.stack([0 * np.arange(195.0), np.interp(np.repeat(np.linspace(0, 1, 13), 15), [0, 0.30, 0.42, 1], [0.004, 0.084, 0.108, 0.118]), np.interp(np.repeat(np.linspace(0, 1, 13), 15), [0, 0.15, 0.30, 0.42, 1], [0.262, 0.270, 0.266, 0.245, 0.095])], 1), 0.003, 13, 15); lid[:, 0] *= 1 - 0.03 * ramp(0.12 - lid[:, 2], 0, 0.03)
        buckle = [(p + [x, 0, 0], t, np.array([0.20, 0.17, 0.11]), 0.35) for x in (-0.09, 0.09) for p, t, _, _ in [box(0.026, 0.034, 0.008, 0.006, (1, 1, 1))]]; buckle = [(p + [0, 0.114, 0.086], t, c, r) for p, t, c, r in buckle]; P, F, C, Ro = join([(P, F, C, Ro), (lid, ft, np.array(colour) * (0.75 + 0.5 * noise(lid, 0.02, 3))[:, None], 0.65)] + buckle); u = unit(V(-0.60, 0.80, 0)); side = np.cross(u, Z)          # side: toward the front of the right hip
        r, ax = [], np.array([j["pelvis"] for j in J])
        for i in range(m): p = X[i][body] - ax[i]; h = (p[:, 2] > -0.17) & (p[:, 2] < 0.10) & (np.abs(p @ side) < 0.10); r.append(np.percentile(p[h] @ u, 96))
        r = loops(np.array(r), parts, 2.0); ax = loops(ax, parts, 1.2); org = ax + u * (r + 0.001)[:, None] + V(0, 0, -0.175); M = np.stack([side, u, Z]); PX = org[:, None] + P @ M; ends = [np.array([s_ * 0.150, 0.030, 0.255]) @ M for s_ in (1, -1)]; S_ = []
        A = REST["shoulderL"] * [0.62, 1, 1]
        for i in range(m):
            a = J[i]["chest"] + R[i]["chest"] @ (A - REST["chest"]); b = org[i] + V(0, 0, 0.24); d = a - b; e1 = V(0, 1, 0); e2 = unit(V(d[0], 0, d[2])); q = section(X[i], tb, b, e1, e2); f, g = org[i] + ends[0], org[i] + ends[1]; w = arc(q, np.array([q[:, 0].min(), 0.13]), np.array([q[:, 0].max(), 0.13]), np.array([0, 9.0])); w = b + w[:, :1] * e1 + w[:, 1:] * e2; w = np.vstack([f + [0, 0, 0.012], w, g + [0, 0, 0.012]]); S_.append(along(w, 90))
        S_ = loops(np.array(S_), parts, 0.8); straps = [(S_, 0.036, None)]
    else:
        P, F, C, Ro = box(0.30, 0.43, 0.150, 0.060, colour, seed=21); p2, f2, c2, r2 = box(0.235, 0.20, 0.050, 0.030, np.array(colour) * 0.8, seed=31); t = np.linspace(0, np.pi, 14); hang = np.c_[0.030 * np.cos(t), 0.020 + 0 * t, 0.425 + 0.030 * np.sin(t)]; zip_ = np.c_[0.146 * np.sin(np.linspace(-1.45, 1.45, 24)), np.full(24, 0.118), 0.255 + 0.160 * np.cos(np.linspace(-1.45, 1.45, 24))]; P, F, C, Ro = join([(P, F, C, Ro), (p2 + [0, 0.138, 0.045], f2, c2, r2), (*tube(hang, 0.0045, 6), np.array(colour) * 0.5, 0.7), (*tube(zip_, 0.0028, 5), np.array([0.05, 0.05, 0.05]), 0.35)])
        B = np.array([r["chest"] for r in R]) @ S.rx(4.0); at = np.array([j["chest"] for j in J]); s = []
        for i in range(m): p = (X[i][body] - at[i]) @ B[i]; h = (np.abs(p[:, 0]) < 0.12) & (p[:, 2] > -0.20) & (p[:, 2] < 0.13) & (p[:, 1] > 0); s.append(np.percentile(p[h, 1], 62))
        s = loops(np.array(s), parts, 2.0); PX = np.array([at[i] + (P + [0, s[i], -0.255]) @ B[i].T for i in range(m)]); straps = []
        for i in range(m): p = (X[i] - at[i]) @ B[i]; ins = (np.abs(p[:, 0]) < 0.155) & (p[:, 2] > -0.27) & (p[:, 2] < 0.18) & (p[:, 1] > 0) & body; p[:, 1] = np.where(ins, np.minimum(p[:, 1], s[i] - 0.002 + 0.10 * ramp(np.abs(p[:, 0]), 0.125, 0.155) + 0.10 * np.maximum(ramp(p[:, 2], 0.13, 0.18), ramp(-p[:, 2], 0.24, 0.27))), p[:, 1]); X[i] = at[i] + p @ B[i].T
        for sg in (1, -1):
            S_ = []
            for i in range(m):
                p = (X[i] - at[i]) @ B[i]; o = V(sg * 0.105, 0, 0); q = section(p, tb, o, V(0, 1, 0), Z); w = arc(q, np.array([s[i], 0.12]), np.array([q[:, 0].min(), 0.02]), np.array([0, 9.0])); hi = np.c_[np.full(len(w), o[0]), w]; F_, G_ = hi[-1], V(sg * 0.125, s[i] + 0.02, -0.215); e2 = unit((G_ - F_) * [0, 1, 1]); q = section(p, tb, F_, V(sg, 0, 0), e2); d = (G_ - F_) @ e2; w = arc(q, np.array([0, 0]), np.array([0.02, d]), np.array([9.0, d / 2])); lo = F_ + w[:, :1] * V(sg, 0, 0) + w[:, 1:] * e2; S_.append(along(np.vstack([[V(sg * 0.075, s[i] + 0.02, 0.150)], hi, lo[1:], [G_]]), 80) @ B[i].T + at[i])
            straps.append((loops(np.array(S_), parts, 0.8), 0.048, 0.5))
    out = [(PX, F, C, Ro)]
    near_ = [cKDTree(x[body]) for x in X]
    for S_, wide, k in straps:
        n = S_.shape[1]; Q = []
        for i in range(m):
            d_, j = cKDTree(X[i][body]).query(S_[i], k=6); nn = unit(N[i][body][j].mean(1)); nn = gaussian_filter1d(nn, 2.0, axis=0, mode="nearest"); q = ribbon(S_[i], unit(nn), wide, 0.0035, 0.0030); out_ = gaussian_filter1d(nn, 4.0, axis=0, mode="nearest")
            for reach, most in ((0.04, 0.02), (0.06, 0.03)) if kind == "bag" else ((0.04, 0.02),):
                e = np.stack([q[0::4], q[3::4], (q[0::4] + q[3::4]) / 2]); d_, j = near_[i].query(e, k=5); low = np.maximum(0.0030 - ((e - X[i][body][j].mean(2)) * out_).sum(-1), 0).max(0) * (d_[..., 0].min(0) < reach); low = np.minimum(gaussian_filter1d(np.maximum.reduce([np.roll(low, r_) for r_ in (-1, 0, 1)]), 1.2), most); q = q + np.repeat(out_ * low[:, None], 4, 0)
            Q.append(q)          # nothing of the coat stands through it
        Q = np.array(Q); t = tris(grid(n, 4)); t = outward(Q[0], t, np.repeat(S_[0], 4, 0)[t].mean(1)); out.append((Q, t, np.tile(np.array(colour) * 0.62, (4 * n, 1)), np.full(4 * n, 0.75)))
    b = 0; Ps, Ts = [], []
    for p, t, c, r in out: Ps.append(p); Ts.append(t + b); b += p.shape[1]
    return np.concatenate(Ps, 1), np.vstack(Ts), np.vstack([o[2] for o in out]), np.concatenate([o[3] for o in out]), X
