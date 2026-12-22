"""Hours of rain on a face: thin runs from the hairline and down beside the nose, small drops that have begun to slide, drops hanging in the beard, the brows and off the nose. People/wet.py NAME -> build/people/NAME_wet.npz (mm; each point with the place on the skin it rides on)."""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent)); from head import A, ease, unit; from hair import OUT; from coils import Head, beard_place; from hair import scalp; from describe import person


def bead(c, z, down, r, long, tall, seed):
    """A drop lying on skin: heavier and rounder at its lower end, thinner above."""
    rng = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 17)[:-1], np.linspace(0, np.pi / 2, 7)); s = np.sin(v); y, x = np.cos(u) * s, np.sin(u) * s; belly = 1 - 0.28 * np.clip(y, -1, 0) * -1 * (long - 1); wob = 1 + 0.10 * np.cos(2 * u + rng.uniform(0, 6)) + 0.07 * np.cos(3 * u + rng.uniform(0, 6)); y = np.where(y < 0, y * long, y); D = np.stack([x * wob * np.where(y < 0, np.clip(1 + 0.42 * y / long, 0.3, 1), 1), y * wob, np.cos(v) * tall * (1 + 0.25 * np.clip(y, -1, 1)) - 0.08], -1).reshape(-1, 3) * r
    side = np.cross(down, z); I = np.arange(112).reshape(7, 16); T = np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4); return c + D @ np.stack([side, down, z]), T


def ball(c, r, rng):
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 15)[:-1], np.linspace(0.02, np.pi - 0.02, 11)); D = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v)], -1).reshape(-1, 3); D[:, 2] *= np.where(D[:, 2] > 0, rng.uniform(1.15, 1.5), 1.0); D[:, :2] *= np.where(D[:, 2] > 0, 1 - 0.32 * D[:, 2] ** 2, 1)[:, None]; I = np.arange(154).reshape(11, 14); T = np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4); return c + D * r, T


def make(name, seed=5):
    h = Head(name); rng = np.random.default_rng(seed); hs = np.load(OUT / f"{name}_hair.npz"); me = person(name); line = me("hair.line"); bearded = bool(me("beard.full")); G = A([0, 0, -1.0]); o = {k: ([], [], []) for k in ("run", "drop", "hang")}
    def put(k, V, F, at): n = sum(len(v) for v in o[k][0]); o[k][0].append(V); o[k][1].append(F + n); o[k][2].append(np.broadcast_to(at, V.shape))
    bald = lambda C: (1 - scalp(C, line, 6.0)) * (1 - beard_place(C) if bearded else 1)
    # runs: from under the hairline, one down each side of the nose, a few on the neck; they wander, thin out and end in a fat drop
    starts = [(-41, 0, 57, 46), (33, 4, 62, 30), (50, -10, 45, 70), (-55, -28, 22, 60), (17, 4, -16, 26), (-18, 4, -20, 20), (66, -70, -92, 70), (-60, -60, -96, 60), (30, -40, -120, 50)]
    for x, f, z, long in starts:
        i = np.argmin(((h.C[h.used] - A([x, f, z])) ** 2).sum(1)); p, n = h.V[h.used][i], h.N[h.used][i]; L, S, N_ = 0, [p], [n]; side = 0.0
        while L < long:
            t = unit(G - n * (G @ n)); side = 0.86 * side + rng.normal(0, 0.16); q, n2 = h.near((p + (t + np.cross(n, t) * side) * 0.6)[None]); d = h.tree.query(q[0], k=8); w = 1 / (d[0] + 0.2); p2 = p + (t + np.cross(n, t) * side) * 0.6; m = unit((h.N[h.used[d[1]]] * w[:, None]).sum(0)); b = (h.V[h.used[d[1]]] * w[:, None]).sum(0) / w.sum(); p2 = p2 - m * ((p2 - b) @ m); L += np.linalg.norm(p2 - p); 
            if np.linalg.norm(p2 - p) < 0.05: break
            p, n = p2, m; S.append(p); N_.append(n)
            if n[2] < -0.75: break
        S, N_ = A(S), A(N_); m = len(S)
        if m < 8: continue
        t = np.linspace(0, 1, m); T = unit(np.gradient(S, axis=0)); B = np.cross(T, N_); wide = 0.40 * rng.uniform(0.8, 1.3) * (0.35 + 0.65 * ease(t / 0.35)) * (0.8 + 0.35 * np.sin(np.arange(m) * 0.31 + rng.uniform(0, 6)) + 0.2 * np.sin(np.arange(m) * 0.83)); wide = np.clip(wide, 0.16, None); wide[:2] = 0.05; head = np.exp(-((t - 0.975) * m * 0.6 / 1.5) ** 2); wide += 0.75 * head; tall = 0.13 * wide + 0.30 * head; a = np.linspace(-np.pi / 2, np.pi / 2, 9); R = S[:, None] + B[:, None] * (np.sin(a)[None, :, None] * wide[:, None, None]) + N_[:, None] * (np.cos(a)[None, :, None] * tall[:, None, None] - 0.03); I = np.arange(m * 9).reshape(m, 9); F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); put("run", R.reshape(-1, 3), F, np.repeat(S, 9, 0))
    # drops: very many tiny, few large, none round
    P, N, C = h.scatter(900, lambda C: bald(C) * (C[:, 2] > -150) * (np.abs(C[:, 0]) < 72) + 1e-6, rng); r = 0.13 + 0.80 * rng.random(900) ** 7
    for j in range(900):
        d = unit(G - N[j] * (G @ N[j]) + 1e-6); put("drop", *bead(P[j], N[j], d, r[j], 1 + rng.uniform(0.1, 0.5) + 1.3 * ease((r[j] - 0.35) / 0.4), rng.uniform(0.28, 0.45), j), P[j])
    # hanging: strung on beard hairs, brow hairs and the front of the hair, and one gathering under the nose
    for k, n, lo, hi in (("beard", 170, 0.16, 0.62), ("brow", 26, 0.14, 0.42), ("hair", 260, 0.14, 0.55)):
        if k not in hs.files: continue
        s = hs[k] * 1000 * A([1, -1, 1]); w = np.ones(len(s)) if k != "beard" else 0.25 + ease((-70 - s[:, 0, 2]) / 25); pick = rng.choice(len(s), n, replace=False, p=w / w.sum())
        for j in pick: R_ = lo + (hi - lo) * rng.random() ** 2.6; e = s[j, -1 if k != "hair" else rng.integers(s.shape[1] // 2, s.shape[1])]; put("hang", *ball(e - A([0, 0, 0.6 * R_]), R_, rng), s[j, 0])
    i = np.argmin(((h.C[h.used] - A([3, 26, -43])) ** 2).sum(1)); p = h.V[h.used][i]; put("hang", *ball(p - A([0, -0.4, 0.55]), 1.15, rng), p)
    np.savez(OUT / f"{name}_wet.npz", **{f"{k}_{t}": np.concatenate(v[j]).astype(np.float32 if j != 1 else np.int32) for k, v in o.items() for j, t in enumerate(("V", "F", "at"))}); print({k: len(np.concatenate(v[1])) for k, v in o.items()})


if __name__ == "__main__": make(sys.argv[1])
