"""The outside of somebody's head with their hair on it, as one closed surface: hoods lie on it and hats are made from it.
    from skull import Skull;  s = Skull(NAME, hair=0.022);  s.P, s.F (metres, in the body's rest pose);  s.at(d): how far from s.C it is in the directions d"""
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "cloth")]
import _j_rig as S
B = Path(__file__).resolve().parents[1] / "build/people"; KM = np.array([0.001, -0.001, 0.001]); NT, NP = 60, 96


class Skull:
    def __init__(s, name, hair=0.022):
        """hair: hair stands off the skin by at most this much (a hood leaves it, a hat presses it flat)."""
        k = np.load(B / f"{name}_rest.npz"); s.C = S.EYES + [0, 0.098, 0.034]; f = k["face_V"] * KM + S.EYES; f = f[np.linalg.norm(f - s.C, axis=1) < 0.165]; h = k["s_hair"].reshape(-1, 3).astype(float) + S.EYES
        t, p = np.meshgrid((np.arange(NT) + 0.5) / NT * np.pi * 0.80, np.arange(NP) / NP * 2 * np.pi, indexing="ij"); D = np.stack([np.sin(t) * np.sin(p), -np.sin(t) * np.cos(p), np.cos(t)], -1); s.D = D.reshape(-1, 3)
        def out(P, far, q): v = P - s.C; r = np.linalg.norm(v, axis=1); tr = cKDTree(v / r[:, None]); return np.array([np.percentile(r[i], q) if len(i) > 5 else np.nan for i in tr.query_ball_point(s.D, far)])
        skin = out(f, 0.055, 80); bad = np.isnan(skin); skin[bad] = np.nanmedian(skin); up = h[np.linalg.norm(h - s.C, axis=1) < 0.19]; tuft = out(up, 0.07, 88); tuft = np.where(np.isnan(tuft), 0, tuft - skin).clip(0, hair)
        g = lambda x, w: gaussian_filter(x.reshape(NT, NP), (w, w), mode=("nearest", "wrap")).ravel(); s.skin = g(skin, 1.2); s.tuft = g(tuft, 2.0); s.r = s.skin + s.tuft + 0.002; s.name = name
        s.P = np.vstack([s.C + s.D * s.r[:, None], s.C + [0, 0, s.r[:NP].mean()]]); I = np.arange(NT * NP).reshape(NT, NP); J = np.roll(I, -1, 1); q = np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4); s.F = np.vstack([np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), np.c_[np.full(NP, NT * NP), I[0], J[0]]]); s.tree = cKDTree(s.D)
        n = np.cross(s.P[s.F[:, 1]] - s.P[s.F[:, 0]], s.P[s.F[:, 2]] - s.P[s.F[:, 0]])
        if (n * (s.P[s.F].mean(1) - s.C)).sum() < 0: s.F = s.F[:, ::-1]
    def at(s, d, what="r"): w, i = s.tree.query(d / np.linalg.norm(d, axis=-1, keepdims=True), k=4); w = 1 / (w + 0.01); return (getattr(s, what)[i] * w).sum(-1) / w.sum(-1)
    def move(s, P, J, R): return (P - S.REST["skull"]) @ R["head"].T + J["skull"]
