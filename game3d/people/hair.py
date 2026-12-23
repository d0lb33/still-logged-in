"""Hair as strands: brows, lashes, stubble, a head of short damp hair. Millimetres, x left, f forward, z up. Saves build/people/NAME_hair.npz for pictures; cards.py makes the game's version from the same strands."""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent)); from head import A, C0, ease, normals, smooth_line, spline, unit; from describe import OUT, SHARED


class Skin:
    def __init__(s, path=SHARED / "head.npz"):
        d = np.load(path); s.V = d["V"] * 1000 * A([1, -1, 1]); s.F = d["F"]; s.N = -normals(s.V, s.F); s.C = s.V[s.F].mean(1); s.A = np.linalg.norm(np.cross(s.V[s.F[:, 1]] - s.V[s.F[:, 0]], s.V[s.F[:, 3]] - s.V[s.F[:, 0]]), axis=1)
        s.used = np.unique(s.F); s.tree = cKDTree(s.V[s.used]); s.T = d["T"]
    def near(s, P): i = s.used[s.tree.query(P)[1]]; return s.V[i], s.N[i]
    def scatter(s, n, density, rng):
        w = s.A * density(s.C); f = rng.choice(len(w), n, p=w / w.sum()); u, v = rng.random((2, n, 1)); q = s.V[s.F[f]]; return (q[:, 0] * (1 - u) + q[:, 1] * u) * (1 - v) + (q[:, 3] * (1 - u) + q[:, 2] * u) * v
    def out(s, P, h):
        """Keep points at least h outside the skin."""
        sh = P.shape; P = P.reshape(-1, 3); q, n = s.near(P); d = ((P - q) * n).sum(1); return (P + n * np.maximum(np.broadcast_to(h, sh[:-1]).ravel() - d, 0)[:, None]).reshape(sh)


def azimuth(P): return np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 1] - C0[1]))
LINE = ([0, 12, 24, 34, 44, 54, 62, 68, 73, 84, 87, 104, 109, 120, 140, 160, 180], [68, 69.5, 71, 65, 51, 36, 23, 12, -7, -10, 18, 22, -2, -38, -58, -66, -68])


def scalp(P, line=LINE, soft=6):
    """line: angles, heights, and if there is a third number how bare the crown is, 0 to 1: a wreath stays round the back."""
    s = ease((P[:, 2] - np.interp(azimuth(P), line[0], line[1])) / soft * 0.5 + 0.5) * (P[:, 2] > -80)
    if len(line) > 2: s = s * (1 - line[2] * ease((P[:, 2] - 40 - 3.5 * np.sin(P[:, 0] / 9 + P[:, 1] / 13)) / 24) * ease((P[:, 1] + 176) / 34))
    return s


def grow(sk, root, comb, length, lift, k=9, wander=0.25, rng=None, clump=0, tight=0.6, layer=None):
    """comb(P): which way hair is combed at a place. Returns (n, k, 3)."""
    n = len(root); P = np.zeros((n, k, 3)); P[:, 0] = root; _, N = sk.near(root); st = length / (k - 1); w = rng.normal(0, wander, (n, 3)); layer = np.zeros(n) if layer is None else layer
    for i in range(1, k):
        t = i / (k - 1); q, nn = sk.near(P[:, i - 1]); d = unit(comb(P[:, i - 1])); d = d - nn * (d * nn).sum(1, keepdims=True); d = unit(d) + nn * (lift * (1 - t) ** 2)[:, None] + w * (0.4 + t); P[:, i] = P[:, i - 1] + unit(d) * st[:, None]
        P[:, i] = sk.out(P[:, i], 0.15 + layer * min(1, 2.2 * t))
    if clump:
        c = rng.choice(n, max(n // clump, 1), replace=False); _, j = cKDTree(root[c]).query(root + rng.normal(0, 0.8, root.shape)); t = np.linspace(0, 1, k)[None, :, None]; P += (P[c][j] + (root - root[c][j])[:, None] * 0.18 - P) * (tight * t**1.3) * rng.uniform(0.5, 1, (n, 1, 1))
    return P


def brows(sk, rng, n=430):
    ax = smooth_line([(9.5, 0, 12.5), (16, 0, 15.6), (26, 0, 17.8), (37, 0, 18.2), (46, 0, 15.6), (53, 0, 10.0)], 60)[:, [0, 2]]; out = []
    for q in (1, -1):
        t = rng.beta(1.05, 1.35, n); s = np.clip(rng.normal(0, 0.50, n), -1.25, 1.25); c = A([np.interp(t, np.linspace(0, 1, 60), ax[:, k]) for k in (0, 1)]).T; half = np.interp(t, [0, 0.12, 0.5, 0.8, 1], [4.6, 5.0, 4.4, 3.0, 1.0]); x, z = c[:, 0], c[:, 1] + s * half
        f0 = sk.near(np.stack([x, 14 - (x / 15) ** 2, z], 1))[0]; f0 = sk.near(np.stack([x, f0[:, 1], z], 1))[0]
        ang = np.radians(np.interp(t, [0, 0.12, 0.35, 0.7, 1], [82, 58, 26, -6, -34]) - s * 20 + rng.normal(0, 17, n)); L = np.interp(t, [0, 0.2, 0.7, 1], [6.5, 9, 9, 5.5]) * rng.uniform(0.45, 1.1, n); turn = np.radians(np.interp(t, [0, 0.3, 1], [-26, -20, -12]))
        P = np.zeros((n, 6, 3)); P[:, 0] = f0
        for i in range(1, 6): a = ang + turn * i / 5; P[:, i] = P[:, i - 1] + np.stack([np.cos(a), np.zeros(n) - 0.12, np.sin(a)], 1) * (L / 5)[:, None]; P[:, i] = sk.out(P[:, i], 0.10 + 0.9 * np.sin(np.pi * min(i / 5, 0.62))); g, nn = sk.near(P[:, i]); d = ((P[:, i] - g) * nn).sum(1); P[:, i] -= nn * np.maximum(d - 1.25, 0)[:, None]
        out.append(P * A([q, 1, 1]))
    return np.concatenate(out)


def lashes(margin, eye, rng):
    """margin: (loop of the lid's front edge, True where it is the lower lid), left eye."""
    M, low, u = margin; out = []
    for lower, n, L0 in ((False, 150, 8.6), (True, 62, 3.9)):
        k = np.where(low == lower)[0]; k = k[np.argsort(u[k])]; pts = M[k]; uu = u[k]
        for q in (1, -1):
            t = np.sort(rng.uniform(0.10 if lower else 0.07, 0.97, n)); r = np.stack([np.interp(t, uu, pts[:, c]) for c in range(3)], 1) + rng.normal(0, 0.12, (n, 3)); o = unit((r - eye) * A([1.0, 1, 0.55])); side = -1 if lower else 1; fan = (t - 0.45) * 1.1; L = L0 * (0.55 + 0.5 * np.sin(np.pi * np.clip(t * 0.85 + 0.1, 0, 1))) * rng.uniform(0.75, 1.1, n); P = np.zeros((n, 8, 3)); P[:, 0] = r; g = rng.choice(np.arange(n), n // 4); j = np.abs(t[:, None] - t[g][None]).argmin(1)
            for i in range(1, 8):
                e = np.radians((-26 + 78 * (i / 7) ** 1.1) if not lower else (-16 + 26 * i / 7)); d = o * np.cos(e) + A([0, 0, 1]) * np.sin(e) + np.stack([fan * 0.55, 0 * fan, 0 * fan], 1); P[:, i] = P[:, i - 1] + unit(d) * (L / 7)[:, None]
            s = np.linspace(0, 1, 8)[None, :, None]; P += (P[g][j] - P) * 0.45 * s**1.5; out.append(P * A([q, 1, 1]))
    return np.concatenate(out)


def crop(sk, rng, n=78000):
    """Short back and sides, longer on top, wet and pushed over to one side."""
    P = sk.scatter(n, scalp, rng); az = azimuth(P); top = ease((P[:, 2] - 42) / 34); L = 13 + 42 * top; L = np.where((P[:, 2] < 0) & (az > 100), 7 + 5 * ease((P[:, 2] + 60) / 60), L); L *= rng.uniform(0.72, 1.08, n) * (0.55 + 0.45 * scalp(P, soft=16)); part = -1
    def comb(X):
        t = ease((X[:, 2] - 40) / 36)[:, None]; a = np.arctan2(X[:, 0], X[:, 1] - C0[1]); side = np.sign(X[:, 0]); s = np.stack([0 * a, -0.62 + 0 * a, -0.95 + 0 * a], 1); b = ease((-100 - X[:, 1]) / 40)[:, None]; s = s * (1 - b) + A([0, 0, -1.0]) * b + np.stack([-0.1 * side, 0 * a, 0 * a], 1); u = np.stack([0.55 + 0.004 * X[:, 0], -0.95 + 0 * a, 0.05 + 0 * a], 1); u[:, 0] *= 1; return s * (1 - t) + u * t
    return grow(sk, P, comb, L, 0.18 + 0.55 * top, 10, 0.10, rng, 40, 0.60, layer=rng.uniform(0, 1, n) * (0.8 + 5.0 * top))


def stubble(sk, rng, n=15000):
    def where(P):
        x, f, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; b = ease((-46 - z) / 7) * ease((z + 126) / 16) * ease((f + 82) / 22) + np.exp(-(((np.stack([x, f, z], 1) - (14, 10, -49)) / (13, 8, 6)) ** 2).sum(1)); b *= 1 - np.exp(-(((np.stack([x, f, z], 1) - (36, 0, -42)) / (13, 20, 13)) ** 2).sum(1)); b *= 1 - 0.8 * np.exp(-(((P - (0, 14, -47)) / (3.6, 6, 7)) ** 2).sum(1)); return np.clip(b, 0, 1) * lipfree
    lipfree = (sk.T[sk.F][:, :, 0].mean(1) < 0.05) * (sk.T[sk.F][:, :, 2].mean(1) < 0.05); P = sk.scatter(n, where, rng); _, N = sk.near(P); d = unit(N * 0.55 + A([0, 0.1, -0.8]) + rng.normal(0, 0.25, P.shape)); L = rng.uniform(0.35, 0.95, (n, 1)); return np.stack([P - N * 0.05, P + d * L * 0.5, P + d * L], 1)


def make(name="hero", cage=None, seed=8):
    import head as H
    rng = np.random.default_rng(seed); sk = Skin(); m, I, loops, fl = cage or H.build(); ant = loops["eyeL"][8]; n = len(ant); half = n // 2; k0 = (H.EYE_R[1] - H.EYE_R[0]) // 2; k = (np.arange(n) - k0) % n; low = k <= half; u = np.where(low, k / half, (n - k) / half)
    o = dict(brow=brows(sk, rng), lash=lashes((sk.V[ant], low, u), A(H.FACE["eye"]), rng), hair=crop(sk, rng), stub=stubble(sk, rng)); np.savez(OUT / f"{name}_hair.npz", **{k: (v * A([1, -1, 1]) * 0.001).astype(np.float32) for k, v in o.items()}); print({k: v.shape for k, v in o.items()})


if __name__ == "__main__": make()
