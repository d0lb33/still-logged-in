"""Bends the base of a FaceKit neck to the ring the clothes were cut to (NAME_body_contract.json, helper wardrobe): the skin passes just inside the ring and goes on under the cloth. Nothing above the middle of the neck moves."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); from describe import SHARED as OUT


def fit(V, F, name, inside=1.5, under=24.0, top=-122.0):
    """V in mm (x, forward, up). Returns V with only the neck's base changed."""
    p = OUT / f"{name}_body_contract.json"
    if not p.exists(): return V
    from scipy.interpolate import RBFInterpolator
    R = np.array(json.load(open(p))["neck_ring"]) * [1000, -1000, 1000]; u = np.unique(F[9230:11144]); u = u[V[u][:, 2] < top + 25]; c = R.mean(0); az = lambda P: np.arctan2(P[:, 0] - c[0], P[:, 1] - c[1]); o = np.argsort(az(R)); ra, rp = az(R)[o], R[o]; ring = lambda a: np.stack([np.interp(a, np.r_[ra - 2 * np.pi, ra, ra + 2 * np.pi], np.tile(rp[:, i], 3)) for i in range(3)], 1)
    e = np.sort(np.stack([F[:11144], np.roll(F[:11144], -1, 1)], 2).reshape(-1, 2), 1); q, n = np.unique(e, axis=0, return_counts=True); rim = np.unique(q[n == 1]); rim = rim[V[rim][:, 2] < -130]
    # which skin goes to the ring: down each direction, the point the same share of the way from the middle of the neck to the ring as it lies from there to the skin's edge is found by height along the neck
    a = az(V[rim]); g = ring(a); out = np.stack([np.sin(a), np.cos(a), 0 * a], 1); back = (0.5 - 0.5 * np.cos(a))[:, None]; d = out * (0.80 - 0.45 * back) + np.array([0, 0, -1.0]) * (0.60 + 0.35 * back); d /= np.linalg.norm(d, axis=1)[:, None]
    P, T = [V[rim]], [g - out * inside + d * under]
    A_ = np.linspace(-np.pi, np.pi, 49)[:-1]; G = ring(A_); S = V[u]; sa = az(S)
    for i, t in enumerate(A_):
        k = np.where(np.abs(np.angle(np.exp(1j * (sa - t)))) < 0.10)[0]
        if not len(k): continue
        far = np.linalg.norm(V[rim][np.argsort(np.abs(np.angle(np.exp(1j * (a - t)))))[:2]].mean(0) - S[k], axis=1); j = k[np.argmin(np.abs(far - under * 1.15))]; P.append(S[j][None]); T.append((G[i] - np.array([np.sin(t), np.cos(t), 0]) * inside)[None])
    still = np.unique(F[:11144]); still = still[(V[still][:, 2] > top) & (V[still][:, 2] < top + 45) & (V[still][:, 1] < 12)]; still = still[::3]; P.append(V[still]); T.append(V[still]); P, T = np.vstack(P), np.vstack(T); P, i = np.unique(P.round(4), axis=0, return_index=True); T = T[i]
    f = RBFInterpolator(P, T - P, kernel="thin_plate_spline", smoothing=2.0); m = np.unique(F[:11144]); m = m[V[m][:, 2] < top + 8]; w = np.clip((top + 8 - V[m][:, 2]) / 16, 0, 1); w = (w * w * (3 - 2 * w))[:, None]; V = V.copy(); V[m] += f(V[m]) * w; return V


def check(V, F, name):
    from scipy.spatial import cKDTree; from head import subdivide
    R = np.array(json.load(open(OUT / f"{name}_body_contract.json"))["neck_ring"]) * [1000, -1000, 1000]; X, G = subdivide(*subdivide(V.astype(float), F[:11144])); n = np.zeros_like(X); f = np.cross(X[G[:, 2]] - X[G[:, 0]], X[G[:, 3]] - X[G[:, 1]]); [np.add.at(n, G[:, i], f) for i in range(4)]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; u = np.unique(G); d, j = cKDTree(X[u]).query(R); s = np.sign(n[u][np.argmax(X[u][:, 0])][0]); g = ((R - X[u][j]) * n[u][j]).sum(1) * s; e = np.sort(np.stack([G, np.roll(G, -1, 1)], 2).reshape(-1, 2), 1); q, c = np.unique(e, axis=0, return_counts=True); r = np.unique(q[c == 1]); r = r[X[r][:, 2] < -130]; print("ring outside the skin by", g.min().round(1), "to", g.max().round(1), "mm; skin goes on past it at least", cKDTree(X[r]).query(R)[0].min().round(1), "mm")
