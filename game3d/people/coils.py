"""Hair for a FaceKit head: tight wet curls, a short beard, brows, lashes. people/strands.py puts them together and writes the file. Places are chosen on the average face, so any blend can wear them."""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent)); from head import A, ease, normals, unit; from hair import OUT, azimuth, scalp; from facekit import LM


class Head:
    def __init__(s, name):
        a, b, k = np.load(OUT / f"{name}_head.npz"), np.load(OUT / f"{name}_neck_head.npz"), np.load(OUT / f"{name}_kit.npz"); s.V = a["V"] * 1000 * A([1, -1, 1]); s.F = np.vstack([a["F"], b["F"]]); s.C = a["C"]; s.T = a["T"]; s.N = -normals(s.V, s.F); s.k = k; s.K = k["V"]
        if (s.N * (s.V - A([0, -90, 0]))).sum(1)[s.V[:, 2] > 60].mean() < 0: s.N = -s.N
        s.area = np.linalg.norm(np.cross(s.V[s.F[:, 1]] - s.V[s.F[:, 0]], s.V[s.F[:, 3]] - s.V[s.F[:, 0]]), axis=1); s.used = np.unique(s.F); s.tree = cKDTree(s.V[s.used])
    def scatter(s, n, dens, rng):
        """dens(places on the average face) -> how thick. Returns points, normals, places."""
        w = s.area * dens(s.C[s.F].mean(1)) * (s.T[s.F][:, :, 1:].max(2).mean(1) < 0.3); f = rng.choice(len(w), n, p=w / w.sum()); u, v = rng.random((2, n, 1)); g = lambda X: (X[s.F[f, 0]] * (1 - u) + X[s.F[f, 1]] * u) * (1 - v) + (X[s.F[f, 3]] * (1 - u) + X[s.F[f, 2]] * u) * v; return g(s.V), unit(g(s.N)), g(s.C)
    def near(s, P): i = s.used[s.tree.query(P)[1]]; return s.V[i], s.N[i]


def coil(P, N, rng, high, r, turns, lay, cell, k=22, tight=0.75, stray=0.12, more=None):
    """Springs of hair. Those that start close together (cell, mm) wind together."""
    n = len(P); pick = rng.choice(n, max(8, int(n / (12 * cell))), replace=False, p=None if more is None else more / more.sum()); C = P[pick]; turns, r = np.broadcast_to(turns, (n,))[pick], np.broadcast_to(r, (n,))[pick]; j = cKDTree(C).query(P + rng.normal(0, cell * 0.12, P.shape))[1]; m = len(C); ph, tr, rr, hh = rng.uniform(0, 2 * np.pi, m), turns * rng.uniform(0.75, 1.3, m), r * rng.uniform(0.7, 1.35, m), rng.uniform(0.72, 1.25, m); hand = rng.choice([-1, 1], m); wob = rng.normal(0, 0.38, (m, 3)); D = unit(N + lay + wob[j]); e1 = unit(np.cross(D, wob[j] + A([0.3, 0.9, 0.2]))); e2 = np.cross(D, e1); t = np.linspace(0, 1, k)[None, :]
    h = (high * hh[j] * rng.uniform(0.75, 1.1, n))[:, None] * t; a = ph[j][:, None] + rng.normal(0, stray, n)[:, None] + hand[j][:, None] * 2 * np.pi * tr[j][:, None] * t; rad = (rr[j] * rng.uniform(0.85, 1.15, n))[:, None] * np.minimum(1, t * 5) * (1 - 0.25 * t); base = P[:, None] + (C[j] - P)[:, None] * (np.broadcast_to(tight, (n,))[:, None] * ease(t * 2.2))[..., None]; droop = -A([0, 0, 1.0]) * (h * t * 0.10)[..., None]
    return base + D[:, None] * (h - 0.05)[..., None] + (e1[:, None] * np.cos(a)[..., None] + e2[:, None] * np.sin(a)[..., None]) * rad[..., None] - (e1 * np.cos(a[:, :1]) + e2 * np.sin(a[:, :1]))[:, None] * (rad * 0)[..., None] + droop


def beard_place(C, tache=True):
    x, f, z = np.abs(C[:, 0]), C[:, 1], C[:, 2]; edge = np.interp(x, [0, 8, 18, 26, 32, 42, 52, 58, 64, 70, 80], [-77, -77, -75, -70, -66, -60, -52, -40, -12, 16, 22]) + 1.8 * np.sin(x * 0.55 + 1) + 1.3 * np.sin(z * 0.9 + x * 1.7); b = 0.92 * ease((edge - z + 3) / 17) ** 1.25 + 0.05 * ease((edge - z + 10) / 8); b = b * (1 - ease((z + 46) / 22) * (1 - ease((x - 60) / 8))); b *= ease((z + 116) / 12) * ease((f + 82 + 2.5 * np.sin(z * 0.35) + 1.5 * np.sin(z * 0.83 + 1)) / 17)
    lip = np.exp(-(((np.stack([x, z], 1) - (0, -64.5)) / (27, 9.0)) ** 2).sum(1) ** 2); b *= 1 - np.clip(1.5 * lip, 0, 1); mo = ease((z + 59.3 + 0.012 * x**1.75) / 1.6) * ease((-46.0 - 0.05 * x - 0.0085 * x**2 + 0.7 * np.sin(x * 0.9 + 1) + 0.5 * np.sin(x * 2.1) - z) / 5.5) ** 0.9 * ease((37 - x) / 10) * (f > -14); mo = np.clip(mo * 1.25, 0, 1); mo *= 1 - 0.55 * np.exp(-((x / 2.6) ** 2)); down = np.exp(-(((np.stack([x, z], 1) - (30.5, -65)) / (3.8, 9)) ** 2).sum(1)); soul = 0.9 * np.exp(-(((np.stack([x, z], 1) - (0, -77)) / (6, 5)) ** 2).sum(1)); gap = 1 - 0.75 * np.exp(-(((np.stack([x, z], 1) - (13, -77)) / (6, 4)) ** 2).sum(1)); return np.clip(np.maximum(np.maximum(b * gap, 0.95 * mo * tache), np.maximum(down * 0.9, soul)), 0, 1)


def brows(h, rng, n=900, st={}):
    """st: head.brows of the person. mess: how much neighbours differ in the way they lie. rise: how steeply the inner hairs stand up. wide, long: against the first face's. sparse: how much thinner the inner end is."""
    mess, rise, wide, long, sparse = (st.get(k, v) for k, v in dict(mess=0.42, rise=1.0, wide=1.0, long=1.0, sparse=0.0).items())
    out = []
    for ids in (range(17, 22), range(26, 21, -1)):
        q = h.K[[LM[i] for i in ids]][::-1]; t = rng.beta(1.0 + sparse, 1.25 + 0.3 * sparse, n); s = np.clip(rng.normal(0, 0.45, n), -1.1, 1.1); from scipy.interpolate import CubicSpline
        c = CubicSpline(np.linspace(0, 1, 5), q)(t); d = unit(CubicSpline(np.linspace(0, 1, 5), q)(np.minimum(t + 0.03, 1.03)) - c); half = np.interp(t, [0, 0.15, 0.55, 0.85, 1], [4.0, 4.9, 4.5, 3.0, 0.9]) * wide; P0, N = h.near(c + A([0, 0, 1.0]) * (s * half - 2.0)[:, None]); up = unit(A([0, 0, 1.0]) - N * N[:, 2:]); mix = np.interp(t, [0, 0.15, 0.4, 1], A([1.5, 0.9, 0.35, -0.15]) * [rise, rise, rise, 1]) - 0.35 * s + rng.normal(0, mess, n); L = np.interp(t, [0, 0.2, 0.7, 1], [5.0, 6.8, 6.5, 4.2]) * long * rng.uniform(0.5, 1.1, n); D = unit(d + up * mix[:, None]); k = 7; P = np.zeros((n, k, 3)); P[:, 0] = P0; bend = -up * (0.5 * np.sign(mix) * np.abs(mix))[:, None]
        for i in range(1, k): P[:, i] = P[:, i - 1] + unit(D + bend * i / k * 0.8 + rng.normal(0, 0.10, (n, 3))) * (L / (k - 1))[:, None]; g, nn = h.near(P[:, i]); dd = ((P[:, i] - g) * nn).sum(1); P[:, i] += nn * (np.clip(dd, 0.12, 0.35 + 0.9 * np.sin(np.pi * 0.6 * i / k)) - dd)[:, None]
        out.append(P)
    return np.concatenate(out)


def lashes(h, rng, st={}):
    F = h.k["F"][:11144]; M = h.k["C"]; e = np.sort(np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2), 1); u, n = np.unique(e, axis=0, return_counts=True); rim = np.unique(u[n == 1]); rim = rim[(rim < 9409)]; rim = rim[(M[rim, 2] > -20) & (M[rim, 1] > -40)]; out = []
    near = {}
    for a, b in u: near.setdefault(int(a), []).append(int(b)); near.setdefault(int(b), []).append(int(a))
    def edge(r, up):
        """The open edge of the mesh is tucked away behind the lid. Walk out from it, and take the lid's own lip: the lowest of the upper lid, the highest of the lower."""
        who = {int(i): bool(k) for i, k in zip(r, up)}; ring = list(who)
        for _ in range(5):
            nx = []
            for i in ring:
                for j in near[i]:
                    if j not in who: who[j] = who[i]; nx.append(j)
            ring = nx
        return A(list(who)), np.array(list(who.values()))
    for q in (1, -1):
        r = rim[np.sign(h.K[rim, 0]) == q]; X = h.K[r]; c = X.mean(0); ball = h.K[21451:22221].mean(0) if q > 0 else h.K[23021:23791].mean(0); xs = X[:, 0] * q; lo, hi = xs.min(), xs.max(); t = (xs - lo) / (hi - lo); mid = np.interp(t, *(lambda o: (t[o], X[o, 2]))(np.argsort(t))); order = np.argsort(t); base = np.polyval(np.polyfit(t, X[:, 2], 2), t); up = X[:, 2] > base
        for upper, n, L0 in ((True, st.get("upper", 130), st.get("upper_long", 7.2)), (False, st.get("lower", 60), st.get("lower_long", 3.6))):
            ids, uu = edge(r, up); ids = ids[uu == upper].astype(int); Y = h.K[ids]; ty = (Y[:, 0] * q - lo) / (hi - lo); tg = np.linspace(0.05, 0.98, 24); lip = np.full((24, 3), np.nan); s_ = 1 if upper else -1
            for g_ in range(24):
                w_ = np.where((np.abs(ty - tg[g_]) < 0.05) & (np.linalg.norm(Y - ball, axis=1) > np.percentile(np.linalg.norm(X - ball, axis=1), 20)))[0]
                if len(w_): b_ = w_[np.argsort(s_ * Y[w_, 2])[:2]]; lip[g_] = Y[b_].mean(0)
            ok = ~np.isnan(lip[:, 0]); from scipy.ndimage import gaussian_filter1d; lip = np.stack([gaussian_filter1d(np.interp(tg, tg[ok], lip[ok, i]), 1.2) for i in range(3)], 1); tt = np.sort(rng.uniform(st.get("inner", 0.14), 0.95, n)); P0 = np.stack([np.interp(tt, tg, lip[:, i]) for i in range(3)], 1); o = unit((P0 - ball) * A([1, 1, 0.5])); P0 = P0 + o * 0.35 + A([0, 0, 0.25 * s_]) + rng.normal(0, 0.10, (n, 3)); print('lid', q, upper, lip[::6].round(1).tolist()); L = L0 * (0.6 + 0.45 * np.sin(np.pi * np.clip(0.9 * tt + 0.05, 0, 1))) * rng.uniform(0.7, 1.1, n); P = np.zeros((n, 8, 3)); P[:, 0] = P0; j = rng.integers(0, n, n // 4); w = np.abs(tt[:, None] - tt[j][None]).argmin(1)
            for i in range(1, 8): a = np.radians((-20 + 88 * (i / 7) ** 1.1) if upper else (-14 + 34 * i / 7)); d = o * np.cos(a) + A([0, 0, 1.0]) * np.sin(a) + A([q, 0, 0]) * ((tt - 0.45) * 0.55)[:, None]; P[:, i] = P[:, i - 1] + unit(d) * (L / 7)[:, None]
            s = np.linspace(0, 1, 8)[None, :, None]; P += (P[j][w] - P) * 0.5 * s**1.5; out.append(P)
    return np.concatenate(out)


def tache(h, rng, n=2300):
    """The moustache: short single hairs lying down and outward against the lip, no two the same way, thinning at the top and in the middle."""
    P, N, C = h.scatter(n, lambda C: beard_place(C) ** 1.4 * ease((beard_place(C) - beard_place(C, 0)) / 0.25) * (1 - 0.75 * ease((np.abs(C[:, 0]) - 21) / 9)), rng); q = np.sign(C[:, 0] + rng.normal(0, 1.2, n)); x = np.abs(C[:, 0]); L = rng.uniform(1.6, 4.2, n) * (0.75 + 0.25 * beard_place(C)); out = np.clip(0.30 + x / 26, 0.3, 1.25) + rng.normal(0, 0.45, n); D = A([0, 0, -1.0]) + (q * out)[:, None] * A([1.0, 0, 0]); k = 18; S = np.zeros((n, k, 3)); S[:, 0] = P; turn = rng.normal(0, 0.95, n) + q * 0.35; roll = rng.normal(0, 0.10, (n, 3))
    for i in range(1, k):
        g, nn = h.near(S[:, i - 1]); d = D - nn * (D * nn).sum(1)[:, None]; d = unit(d); a = turn * (i / k) ** 1.2 * 1.6; d = d * np.cos(a)[:, None] + np.cross(nn, d) * np.sin(a)[:, None]; t = i / k; d = unit(d + nn * (0.62 * (1 - t) ** 1.5 - 0.10)[:, None] if False else d + nn * (0.62 * (1 - t) ** 1.5 - 0.06) + roll); S[:, i] = S[:, i - 1] + d * (L / (k - 1))[:, None]; dd = ((S[:, i] - g) * nn).sum(1); S[:, i] += nn * np.maximum(0.10 - dd, 0)[:, None]
    return S


def coat(h, st, rng):
    """st: head.hair of the person. line: the hairline, how high it stands at each angle round the head. high: how long on the sides and what the top adds, mm."""
    line, (side, top_) = st["line"], st.get("high", (2.4, 6.0)); P, N, C = h.scatter(st.get("count", 165000), lambda C: scalp(C, line, 12.0) ** 1.1, rng); in_ = ease((scalp(C, line, 16.0) - 0.15) / 0.75); top = ease((C[:, 2] - 30) / 45); high = (side + top_ * top) * (0.5 + 0.5 * scalp(C, line, 14.0)) * rng.choice([1, 1, 1, 1.35], len(P)); return dict(hair=coil(P, N, rng, high, (0.75 + 0.55 * top) * st.get("wide", 1.0), (1.5 + 1.2 * top) * st.get("turns", 1.0), 0, 1.7, st.get("points_grown", 22), tight=0.30 + (0.22 + 0.27 * top) * in_, stray=0.25, more=1 + 7 * (1 - in_) + 1.5 * (1 - top)))


def beard(h, rng, st={}):
    """A short full beard with its moustache, and the stubble below it. long: against the first beard's."""
    m = st.get("long", 1.0); P, N, C = h.scatter(24000, lambda C: beard_place(C, 0), rng); long = m * (3.5 + 3.2 * ease((-70 - C[:, 2]) / 24)) * (0.40 + 0.60 * beard_place(C)) * rng.uniform(0.55, 1.1, len(P)); lay = A([0, 0, -0.75]) + 0 * P; b = coil(P, N, rng, long, 0.70, 1.35, lay, 0.55, 18, 0.12 + 0.18 * beard_place(C), 1.3); return np.concatenate([b, tache(h, rng)])


def stubble(h, rng):
    P, N, C = h.scatter(4500, lambda C: np.clip(beard_place(C) * 0.4 + 0.5 * ease((C[:, 2] + 122) / 10) * ease((-96 - C[:, 2]) / 10) * (C[:, 1] > -70), 0, 1), rng); L = rng.uniform(0.4, 1.4, (len(P), 1)); d = unit(N * 0.6 + A([0, 0, -0.7]) + rng.normal(0, 0.3, P.shape)); return np.stack([P - N * 0.05, P + d * L * 0.5, P + d * L], 1)


if __name__ == "__main__": from strands import make; make(sys.argv[1])
