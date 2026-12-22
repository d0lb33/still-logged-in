"""Long wet hair for a FaceKit head: roots, a parting, locks that fall by their own weight, lie on the skull, the ear and the neck, and stick together in points. people/waves.py NAME -> build/people/NAME_hair.npz (hair, brow, lash; same layout as coils.py)."""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent)); from head import A, ease, unit; from hair import OUT, azimuth, scalp; from coils import Head, brows, lashes
STYLE = dict(jules=dict(line=([0, 12, 24, 34, 44, 54, 62, 68, 73, 84, 87, 104, 109, 120, 140, 160, 180], [64, 65, 64, 60, 50, 36, 22, 8, -8, -8, 20, 22, -2, -34, -50, -56, -58]), part=14.0, top=205, side=150, back=150, volume=5.6, wave=3.0, length=62.0, seed=12, brow=0.9))


def stuck(h, st, rng, k):
    """Wet strands come loose and stuck to the skin. They leave from under the hairline, sweep outward and down, and thin to nothing. x, z: where along the hairline; long; lean: how far sideways for each step down; hairs; wide: mm at the root."""
    out = []; L = [(22, 90, 74, 1.25, 26, 2.6), (25, 90, 60, 1.05, 9, 0.9), (6, 90, 66, -1.30, 14, 1.4), (-34, 90, 72, -0.70, 34, 3.0), (-38, 90, 56, -0.45, 10, 1.0), (43, 90, 78, 0.42, 30, 2.8), (47, 90, 50, 0.30, 8, 0.8)]
    for sx in (1, -1): L += [(sx * 58, 50, 86 * rng.uniform(0.8, 1.1), sx * 0.02, 40, 3.4), (sx * 61, 40, 66, sx * 0.10, 12, 1.2), (sx * 64, 24, 80 * rng.uniform(0.8, 1.1), sx * 0.02, 30, 3.0)]
    P, _, C = h.scatter(60000, lambda C: scalp(C, st["line"], 4.0) * (C[:, 2] > 0), rng); front = P[P[:, 1] > -45]
    for x, z, long, lean, m, wide in L:
        q = front[np.abs(front[:, 0] - x) < 2.5]; q = q[q[:, 2] > (z if z < 60 else -99) - 6]; c = q[np.argmin(q[:, 2])] + [0, -3.0, 6.0]; c, nn = h.near(c[None]); S = np.zeros((k, 3)); S[0] = c[0]; step = long / (k - 1); ph, wl = rng.uniform(0, 6.28), rng.uniform(34, 60)
        for i in range(1, k):
            s = i * step; _, nn = h.near(S[i - 1][None]); nn = nn[0]; f = i / k; d = np.array([lean * (1.25 - 1.1 * f) + 0.30 * np.sin(2 * np.pi * s / wl + ph), 0, -1.0]); d = d - nn * (d @ nn); p, n2 = h.near((S[i - 1] + d / np.linalg.norm(d) * step)[None]); S[i] = p[0] + n2[0] * 0.10
        T = unit(np.gradient(S, axis=0)); _, NN = h.near(S); B = unit(np.cross(T, NN)); t = np.linspace(0, 1, k)[None, :, None]; w = rng.uniform(-1, 1, (m, 1, 1)); part = 1 + 0.35 * np.sin(2.2 * np.pi * t + 4 * w); R = S[None] + B[None] * w * wide * ((1 - t) ** 0.8 * part + 0.05) + NN[None] * (0.03 + 0.12 * rng.random((m, 1, 1)) * (1 - 0.6 * t)); idx = np.linspace(0, 1, k)[None] * rng.uniform(0.45, 1.0, (m, 1)) * (k - 1); lo = np.clip(idx.astype(int), 0, k - 2); fr = (idx - lo)[..., None]; r = np.arange(m)[:, None]; out.append(R[r, lo] * (1 - fr) + R[r, lo + 1] * fr)
    return np.concatenate(out)


def make(name="jules", n=98000, k=30):
    st = STYLE[name]; h = Head(name); rng = np.random.default_rng(st["seed"]); near = lambda P: h.near(P)
    P, N, C = h.scatter(n, lambda C: scalp(C, st["line"], 8.0), rng); az = azimuth(C); up = ease((C[:, 2] - 30) / 45); L = st["back"] * ease((az - 95) / 40) + st["side"] * (1 - ease((az - 95) / 40)); L = L * (1 - up) + st["top"] * up; L = L * (0.55 + 0.45 * scalp(C, st["line"], 20.0)); L *= rng.uniform(0.86, 1.05, n)
    # locks: big ones, and small ones inside them, each led by one hair
    lead = rng.choice(n, 760, replace=False); big = cKDTree(P[lead]).query(P + rng.normal(0, 1.6, P.shape))[1]; tip = rng.choice(n, 9000, replace=False); small = cKDTree(np.c_[P[tip], big[tip] * 40.0]).query(np.c_[P + rng.normal(0, 0.35, P.shape), big * 40.0])[1]
    m = len(tip); R, RN, RL = P[tip], N[tip], L[tip] * rng.uniform(0.9, 1.05, m) * rng.uniform(0.72, 1.10, 760)[big[tip]]; lk = big[tip]; g = np.clip(rng.normal(0, 1, (760, 3)), -1.9, 1.9); layer = rng.beta(0.8, 2.0, 760)[lk] * 1.5 * st["volume"] * (0.25 + 0.75 * up[tip]) + rng.uniform(0.2, 0.9, m); swing = g[lk]
    # where hair is combed: away from the parting on top, then back over the ears
    def comb(X):
        s = np.tanh((X[:, 0] - st["part"] - 5 * np.sin(X[:, 1] / 17) - 3.5 * np.sin(X[:, 1] / 6.1 + 1) + 9 * ease((-60 - X[:, 1]) / 50)) / 2.5); fr = ease((X[:, 1] + 62) / 45)[:, None]; hi = ease((X[:, 2] - 42) / 30)[:, None]; a = np.stack([s * 0.95, -0.55 + 0 * s, 0.05 + 0 * s], 1); b = np.stack([0.10 * np.sign(X[:, 0]), -0.62 + 0 * s, -0.80 + 0 * s], 1); c = np.stack([-0.05 * np.sign(X[:, 0]), 0 * s - 0.08, -1 + 0 * s], 1); low = b * fr + c * (1 - fr); back = ease((-115 - X[:, 1]) / 40)[:, None]; return unit((a * hi + low * (1 - hi)) * (1 - back) + (c + a * 0.35 * hi) * back)
    S = np.zeros((m, k, 3)); S[:, 0] = R; step = RL / (k - 1); v = unit(comb(R) + RN * 0.40 + swing * 0.22); G = A([0, 0, -1.0])
    for i in range(1, k):
        t = i / (k - 1); q, nn = near(S[:, i - 1]); far = ((S[:, i - 1] - q) * nn).sum(1); on = np.exp(-np.maximum(far - layer, 0) / 5.0)[:, None]; c = comb(S[:, i - 1]); c = unit(c - nn * (c * nn).sum(1)[:, None]); steep = ease((0.75 - nn[:, 2:]) / 0.6); sw = swing - nn * np.maximum((swing * nn).sum(1), 0)[:, None]; v = unit(v * 1.0 + c * 0.55 * on * (1 - 0.6 * steep * t) + G * (0.18 + 0.55 * steep) + sw * 0.075 - nn * 0.16 * (1 - on) * (1 - steep)); S[:, i] = S[:, i - 1] + v * step[:, None]; q, nn = near(S[:, i]); d = ((S[:, i] - q) * nn).sum(1); want = layer * ease(t / 0.18) + 0.25; S[:, i] += nn * np.maximum(want - d, 0)[:, None]; v = unit(S[:, i] - S[:, i - 1])
    # the wave in it, the same for all of a lock, dying out where it is plastered to the skull
    s = np.cumsum(np.r_[0, np.ones(k - 1)])[None] * step[:, None]; T = unit(np.gradient(S, axis=1)); _, nn = near(S.reshape(-1, 3)); B = unit(np.cross(T, nn.reshape(S.shape))); ph = rng.uniform(0, 6.28, 760)[lk][:, None]; ln = st["length"] * rng.uniform(0.75, 1.3, 760)[lk][:, None]; am = st["wave"] * rng.uniform(0.5, 1.4, 760)[lk][:, None] * ease((s - 18) / 60) * (1 + 0.5 * s / 150); S = S + B * (am * np.sin(2 * np.pi * s / ln + ph))[..., None] + nn.reshape(S.shape) * (0.35 * am * (1 + np.cos(2 * np.pi * s / ln + ph)))[..., None]
    fine = rng.uniform(0, 6.28, (m, 1)); S = S + B * (0.7 * ease((s - 12) / 40) * np.sin(2 * np.pi * s / (ln * 0.55) + fine))[..., None]
    q, nn2 = near(S.reshape(-1, 3)); d = ((S.reshape(-1, 3) - q) * nn2).sum(1); S = (S.reshape(-1, 3) + nn2 * np.maximum(0.3 - d, 0)[:, None]).reshape(S.shape)
    # big locks draw to a point when wet
    head_ = np.zeros(760, int); o = np.argsort(rng.random(m)); head_[lk[o]] = o; t = np.linspace(0, 1, k)[None, :, None]; Z = S[head_[lk]]; S = S + (Z + (S[:, :1] - Z[:, :1]) * (1 - 0.88 * ease((t - 0.1) / 0.8)) - S) * (0.62 * ease((t - 0.12) / 0.6)) * rng.uniform(0.55, 1.0, (m, 1, 1))
    # every hair follows its small lock, spread a little round it
    W = S[small]; off = P - R[small]; e = rng.normal(0, 1, (n, 3)); fan = (off[:, None] * (1 - 0.80 * ease(t / 0.35))) + e[:, None] * (0.20 + 0.25 * np.sin(np.pi * t)); H = W + fan; cut = np.clip(L / RL[small], 0.72, 1.0)[:, None] * rng.uniform(0.86, 1.0, (n, 1)); idx = np.linspace(0, 1, k)[None] * cut * (k - 1); lo = np.clip(idx.astype(int), 0, k - 2); fr = (idx - lo)[..., None]; row = np.arange(n)[:, None]; H = H[row, lo] * (1 - fr) + H[row, lo + 1] * fr; H[:, 0] = P
    fly = rng.random(n) < 0.02; H[fly] += (rng.normal(0, 1, (fly.sum(), 1, 3)) * 5.0 + A([0, 0, 1.5])) * t**1.5          # the few that never lie down
    q, nn = near(H[:, 1:].reshape(-1, 3)); d = ((H[:, 1:].reshape(-1, 3) - q) * nn).sum(1); H[:, 1:] = (H[:, 1:].reshape(-1, 3) + nn * np.maximum(0.12 - d, 0)[:, None]).reshape(n, k - 1, 3)
    F_ = stuck(h, st, rng, k); H = np.concatenate([H, F_])
    o = dict(hair=H, brow=brows(h, rng, int(900 * st["brow"])), lash=lashes(h, rng)); np.savez(OUT / f"{name}_hair.npz", **{a: (b * A([1, -1, 1]) * 0.001).astype(np.float32) for a, b in o.items()}); print({a: b.shape for a, b in o.items()}, "lowest", H[..., 2].min().round(1))


if __name__ == "__main__": make((sys.argv[1:] or ["jules"])[0])
