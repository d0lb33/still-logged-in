"""Skin maps for the hands, 4096 x 4096, from the shape: no photographs. hands/paint.py WHO -> build/hands/maps/WHO_{color,rough,height,bent,thin,cavity,...}.png
height is the skin with the fingers straight, bent the same skin with the fingers closed: knuckles smooth out and go pale, the folds of the palm close up. All in millimetres on the hand."""
import ctypes, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.interpolate import splprep, splev
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent)); from rig import *
f32 = np.float32; MAPS = OUT / "maps"; MAPS.mkdir(parents=True, exist_ok=True)


def lib():
    so, src = OUT / "skin.dylib", Path(__file__).with_name("skin.c")
    if not so.exists() or so.stat().st_mtime < src.stat().st_mtime: subprocess.run(["clang", "-O3", "-ffast-math", "-fblocks", "-shared", "-o", str(so), str(src)], check=True)
    return ctypes.CDLL(str(so))


LIB = lib()
def ptr(a): assert a.flags.c_contiguous; return a.ctypes.data_as(ctypes.c_void_p)


def raster(F, uv, attr, w):
    T = np.ascontiguousarray(np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]), np.int32); o = np.zeros((w * w, attr.shape[1]), f32); i = np.full(w * w, -1, np.int32); q, a = np.ascontiguousarray(uv * [w, -w] + [0, w], f32), np.ascontiguousarray(attr, f32); LIB.raster(ptr(T), len(T), ptr(q), ptr(a), attr.shape[1], w, w, ptr(o), ptr(i)); return o, i


class Field:
    def __init__(s, P, on=None): s.P = np.ascontiguousarray(P, f32); s.n = len(P); s.on = np.ones(s.n, np.uint8) if on is None else np.ascontiguousarray(on, np.uint8)
    def noise(s, k, seed=0, oct=3): o = np.zeros(s.n, f32); LIB.noise(ptr(s.P), ctypes.c_float(k), ptr(s.on), ctypes.c_long(s.n), seed, oct, ptr(o)); return o
    def cells(s, size, seed=0, jit=0.95): k = np.broadcast_to(np.asarray(1 / size, f32), (s.n,)).copy(); o = np.zeros((s.n, 3), f32); LIB.cells(ptr(s.P), ptr(k), ptr(s.on), ctypes.c_long(s.n), seed, ctypes.c_float(jit), ptr(o)); return o
    def strokes(s, L, a, w): X = np.ascontiguousarray(np.vstack(L), f32); S = np.concatenate([[0], np.cumsum([len(l) for l in L])]).astype(np.int32); a, w = A(a, f32), A(w, f32); o = np.zeros(s.n, f32); LIB.strokes(ptr(s.P), ptr(s.on), ctypes.c_long(s.n), ptr(X), ptr(S), len(L), ptr(a), ptr(w), ptr(o)); return o
    def spot(s, c, r): return np.exp(-((((s.P - A(c, f32)) / np.broadcast_to(A(r, f32), (3,))) ** 2).sum(1)))


def curve(P, n=40): P = A(P, float); t, _ = splprep(P.T, s=0, k=min(3, len(P) - 1)); return A(splev(np.linspace(0, 1, n), t)).T
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def sheet(G, U, V):
    """Where every point of the finest skin lies on the picture. The faces far up the arm are left out: a sleeve covers them."""
    c = V[G[:, 4, 4]]; keep = np.where(c[:, 2] > -72)[0]; keep = keep[U[keep][:, :, 0].max(1) < 3.2]; u = U[keep].copy()
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    q, i = np.unique(np.round(u.reshape(-1, 2) * 1e5).astype(int), axis=0, return_inverse=True); i = i.reshape(-1, 4); _, l = connected_components(coo_matrix((np.ones(4 * len(i)), (i.ravel(), np.roll(i, -1, 1).ravel())), (len(q), len(q)))); l = l[i[:, 0]]; a = np.isin(l, np.unique(l[u[:, :, 0].mean(1) > 2.6])); arm = (u[:, :, 1].mean(1) < 2.33) & (~a)
    k = 1 / 0.968; o = np.zeros_like(u); o[~a & ~arm] = (u[~a & ~arm] - [2.0725, 2.3940]) * k + [0.0, 1 - 0.549 * k]; o[a] = (u[a] - [2.4715, 2.0400]) * k + [0.4715 * k, 1 - 0.533 * k]; o[arm] = (u[arm] - [2.0790, 2.0640]) * k + [0.02, 0.04]
    w = np.linspace(0, 1, 9); y, x = np.meshgrid(w, w, indexing="ij"); B = np.stack([(1 - y) * (1 - x), (1 - y) * x, y * x, y * (1 - x)], -1); return keep, np.einsum("yxk,fkc->fyxc", B, o)


def coords(d):
    """For each point of the skin: which digit, how far along it, how far across, how high, and how much it is the back of the hand."""
    V, J, R, W, own = d["V"], d["J"], d["R"], d["W"], d["own"]; N, _ = tangent(V, d["G"]); n = len(V); dig = np.where(own.any(1), own.argmax(1), -1); s, a, h = np.zeros(n), np.zeros(n), np.zeros(n); up = np.einsum("nb,bi->ni", W, R[:, :, 1]); back = (N * unit(up)).sum(1)
    for i, dg in enumerate(DIG):
        b = FIRST[dg]; m = own[:, i]; L = np.r_[0, np.linalg.norm(J[b + 1] - J[b]), np.linalg.norm(J[b + 2] - J[b + 1])].cumsum(); q = np.stack([(V[m] - J[b + j]) @ R[b + j] for j in range(3)]); k1, k2 = ease((q[1, :, 2] + 7) / 14), ease((q[2, :, 2] + 7) / 14); w = np.stack([1 - k1, k1 * (1 - k2), k1 * k2]); s[m] = ((q[:, :, 2] + L[:, None]) * w).sum(0); a[m] = (q[:, :, 0] * w).sum(0); h[m] = (q[:, :, 1] * w).sum(0)
    return N, dig, s, a, h, back


def make(who, size=4096):
    t0 = time.time(); me = PEOPLE[who]["skin"]; old = me.get("age", 0); d = np.load(OUT / f"rig_{who}.npz"); G, V, J, R, tip = d["G"], d["V"], d["J"], d["R"], d["tip"]; N, dig, s_, a_, h_, back_ = coords(d); keep, uv = sheet(G, d["U"], V); g = G[keep]; m = len(keep)
    I = np.arange(m * 81).reshape(m, 9, 9); Q = np.stack([I[:, :-1, :-1], I[:, :-1, 1:], I[:, 1:, 1:], I[:, 1:, :-1]], -1).reshape(-1, 4); fd = np.array([np.bincount(dig[f.ravel()] + 1, minlength=6).argmax() - 1 for f in g]); vi = g.ravel(); at, idx = raster(Q, uv.reshape(-1, 2), np.column_stack([V, N, s_, a_, h_, back_])[vi], size); on = idx >= 0; face = np.where(on, (idx % len(Q)) // 64, 0); D = np.where(on, fd[face], -2)
    P = at[:, :3]; S = Field(P, on); s, a, h, bk = at[:, 6], at[:, 7], at[:, 8], at[:, 9]; sd = me["seed"]; rng = np.random.default_rng(sd); th = np.arctan2(a, h)                      # 0 on the back
    warp = np.stack([S.noise(0.35, sd + 90 + i, 2) for i in range(3)], 1); back = ease((bk + 0.18 + 0.10 * S.noise(0.5, sd + 1, 3)) / 0.42); pad = 1 - back; px = 1 / (0.968 * 395 / size); print(who, "texels a mm", round(px, 1), round(time.time() - t0, 1))
    L = [np.r_[0, np.linalg.norm(J[FIRST[k] + 1] - J[FIRST[k]]), np.linalg.norm(J[FIRST[k] + 2] - J[FIRST[k] + 1]), np.linalg.norm(tip[i] - J[FIRST[k] + 2])].cumsum() for i, k in enumerate(DIG)]
    # ---- nails: distance inside the edge, and places along and across
    nl = np.full(S.n, -9.0, f32); nu, nv = np.zeros(S.n, f32), np.zeros(S.n, f32); nz = np.load(OUT / f"nails_{who}.npz")
    for i, k in enumerate(DIG):
        q = nz[k]; c = q.mean(0); m_ = (D == i) & (bk > -0.25); x, y = a[m_] - c[0], (s[m_] - L[i][2]) - c[1]; r = np.hypot(x, y); ph = np.arctan2(y, x); qa = np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]); o = np.argsort(qa); qr = np.hypot(*(q - c).T)[o]; qa = qa[o]; rr = np.interp(ph, np.r_[qa[-1] - 2 * np.pi, qa, qa[0] + 2 * np.pi], np.r_[qr[-1], qr, qr[0]]); nl[m_] = (rr - r) * 0.96; lo, hi = q[:, 1].min(), q[:, 1].max(); nv[m_] = (y + c[1] - lo) / (hi - lo); nu[m_] = x / np.ptp(q[:, 0]) * 2
    nail = ease((nl + 0.06) / 0.16); skin = 1 - nail
    # ================================================================ height, mm
    net = lambda c, w: 1 - ease((c[:, 1] - c[:, 0]) / w)
    # the back: a net of fine furrows, stretched across the finger or the hand
    along = np.where(D >= 0, s, P[:, 2]); across = np.where(D >= 0, th * np.hypot(a, h), P[:, 0]); q = np.stack([across * 0.62 + 40.0 * (D + 2), along + 0.18 * across, 0.35 * P[:, 1] * (D < 0)], 1) + 0.22 * warp; B = Field(q, on); c1, c2, c3 = B.cells(0.92, sd + 3), B.cells(0.46, sd + 4), B.cells(2.1, sd + 5); fine = S.cells(0.24, sd + 6)
    relief = -0.030 * net(c1, 0.20) - 0.016 * net(c2, 0.22) - 0.020 * net(c3, 0.10) - 0.006 * net(fine, 0.25) + 0.012 * S.noise(1.6, sd + 7, 3) + 0.035 * S.noise(0.28, sd + 8, 2)
    # knuckles: folds across the joint that bow away from its middle
    knot = np.zeros(S.n, f32); stretch = np.zeros(S.n, f32)
    for i, k in enumerate(DIG):
        for j, (rs, ra, amp, pitch) in ((1, (7.6, 7.4, 0.21, 1.35)), (2, (4.2, 6.2, 0.115, 0.95))):
            m_ = (D == i); x, y = across[m_], s[m_] - L[i][j] + (1.2 if j == 1 else -0.6); y = y + 0.55 * warp[m_, 0]; bow = 1 + 0.55 * np.exp(-(y / 2.5) ** 2); yy = y / (1 - 0.010 * np.clip(np.abs(x), 0, 9) ** 1.75 * 0.42 * bow); f = Field(np.stack([x * 0.075 + 9 * i, yy / pitch, np.full(len(x), 3.0 * j)], 1)); n1 = f.noise(1.0, sd + 20 + i + 7 * j, 1); n2 = f.noise(2.3, sd + 30 + i + 7 * j, 2); ridge = np.exp(-(n1 / 0.16) ** 2) + 0.45 * np.exp(-(n2 / 0.18) ** 2)
            oval = np.exp(-((y / rs) ** 2 + (x / ra) ** 2) ** 1.6) * back[m_]; knot[m_] -= amp * (0.75 + 0.5 * me["wear"]) * ridge * oval; stretch[m_] = np.maximum(stretch[m_], np.exp(-((y / rs / 1.1) ** 2 + (x / ra / 1.1) ** 2)))
    for k in DIG[1:]:
        c = J[FIRST[k]] + R[1][:, 1] * 9; sp = S.spot(c, (10, 11, 11)) * back; f = Field(np.stack([P[:, 0] * 0.22, P[:, 2] * 0.62 + 0.03 * (P[:, 0] - c[0]) ** 2, 0 * a], 1) + 0.2 * warp, on); n1 = f.noise(1.0, sd + 44 + FIRST[k], 3); knot -= 0.075 * np.exp(-(n1 / 0.14) ** 2) * sp; stretch = np.maximum(stretch, 0.75 * sp)
    # folds of the palm and of the finger joints
    T = cKDTree(V); ln, am, wd = [], [], []
    def down(P_, y=-60.0):                                                       # drop a line drawn over the palm onto its skin
        P_ = curve([(p[0], y, p[1]) for p in P_], 36); q = V[(N[:, 1] < -0.1)]; dd, i_ = cKDTree(q[:, [0, 2]]).query(P_[:, [0, 2]], k=8); wt = 1 / (dd + 0.3); return (q[i_] * wt[..., None]).sum(1) / wt.sum(1)[:, None]
    def ringed(i, at_, a0, a1, bow, amp, w):                                     # an arc across the pad side of finger i
        m_ = (dig == i); u = np.linspace(rad(a0), rad(a1), 11); y = at_ + bow * np.cos((u - np.pi) * 1.3) + rng.normal(0, 0.12, 11); th_ = np.arctan2(a_[m_], h_[m_]) % (2 * np.pi); _, k_ = cKDTree(np.stack([th_ * 8, s_[m_]], 1)).query(np.stack([u * 8, y], 1), k=4); ln.append(curve(V[m_][k_].mean(1), 30)); am.append(-amp); wd.append(w)
    for i, k in enumerate(DIG):
        l = L[i]
        if k != "thumb": ringed(i, l[1] - 0.9, 100, 262, 0.7, 0.34, 0.42); ringed(i, l[1] + 1.5, 112, 250, -0.6, 0.26, 0.36); ringed(i, l[2] - 0.2, 108, 254, 0.5, 0.30, 0.40); ringed(i, l[2] + 2.0, 135, 225, 0.2, 0.09, 0.28); w_ = s_[(dig == i) & (h_ < -3)].min(); ringed(i, w_ + 1.6, 105, 255, 0.4, 0.30, 0.42); ringed(i, w_ + 3.4, 130, 235, -0.3, 0.12, 0.30)
        else: ringed(i, l[2] - 0.4, 105, 258, 0.5, 0.32, 0.42); ringed(i, l[2] + 1.8, 125, 235, 0.0, 0.16, 0.32); ringed(i, l[1] + 3.0, 115, 245, 0.4, 0.22, 0.40)
    X = lambda k: J[FIRST[k]]; ix, mx, rx, lx = X("index"), X("middle"), X("ring"), X("little"); tx = J[5]
    main = [([(lx[0] - 9, lx[2] - 13), (lx[0] + 4, lx[2] - 9), (rx[0] + 3, rx[2] - 9), (mx[0] - 2, mx[2] - 7), (0.5 * (mx[0] + ix[0]) - 1, mx[2] + 6)], 0.62, 0.62), ([(ix[0] + 12, ix[2] - 19), (ix[0] + 1, ix[2] - 23), (mx[0], mx[2] - 31), (rx[0] - 2, rx[2] - 40), (lx[0] - 2, lx[2] - 42)], 0.56, 0.58), ([(ix[0] + 11, ix[2] - 21), (ix[0] + 0, ix[2] - 29), (mx[0] + 2, mx[2] - 45), (mx[0] - 1, mx[2] - 62), (mx[0] + 1, mx[2] - 78)], 0.70, 0.70),
            ([(mx[0] - 5, mx[2] - 74), (mx[0] - 6, mx[2] - 52), (mx[0] - 4, mx[2] - 30)], 0.16, 0.40), ([(lx[0] + 2, 26), (rx[0] - 1, 42), (rx[0] + 2, 58)], 0.14, 0.36)]
    soft_l, soft_a = [], []
    def broken(K, am_, w_, n_=7, wob=0.35):                                       # a real fold wanders, thickens, thins and splits
        K = K + np.cumsum(rng.normal(0, wob * 0.5, K.shape), 0) * np.sin(np.linspace(0, np.pi, len(K)))[:, None] * 0.35; K = V[T.query(K, k=3)[1]].mean(1) * 0.5 + K * 0.5; K = curve(K[::3] if len(K) > 24 else K, 60)
        for t in range(n_):
            c = K[max(0, t * 59 // (n_ + 0.6).__int__() - 4):(t + 1) * 59 // n_ + 5]; ln.append(c + rng.normal(0, 0.10, 3)); am.append(-am_ * rng.uniform(0.35, 0.85)); wd.append(w_ * rng.uniform(0.45, 0.85))
            if rng.random() < 0.75:                                               # a finer line leaving it
                q = c[len(c) // 2]; dr = unit(c[-1] - c[0]); n = N[T.query(q)[1]]; ang = rng.choice([-1, 1]) * rng.uniform(0.25, 0.8); dr = dr * np.cos(ang) + np.cross(n, dr) * np.sin(ang); l_ = rng.uniform(4, 11); e_ = q + dr * np.linspace(0, l_, 7)[:, None]; e_ = V[T.query(e_, k=4)[1]].mean(1); ln.append(curve(e_ + 1e-3 * rng.normal(size=e_.shape), 16)); am.append(-am_ * rng.uniform(0.12, 0.35)); wd.append(w_ * rng.uniform(0.35, 0.55))
        soft_l.append(K); soft_a.append(-am_ * 0.45)
    for p, am_, w_ in main: broken(down(p), am_ * 0.72, w_)
    for z_, am_ in ((2, 0.22), (-6, 0.13)): broken(down([(-23, z_ - 1), (-10, z_ + 1.5), (6, z_ + 0.4), (22, z_ - 2)]), am_, 0.75, 6)
    for k_ in range(9): u_ = k_ / 8; broken(down([(tx[0] - 20 + 15 * u_, tx[2] - 47 + 12 * u_), (tx[0] - 13 + 15 * u_, tx[2] - 30 + 9 * u_), (tx[0] - 9 + 15 * u_, tx[2] - 12 + 5 * u_)]), 0.075, 0.30, 4)      # the ball of the thumb creases lengthways
    for k_ in range(7): u_ = k_ / 6; broken(down([(lx[0] - 6, 18 + 32 * u_), (lx[0] + 6, 22 + 33 * u_), (lx[0] + 16, 30 + 30 * u_)]), 0.075, 0.30, 4)
    crease = S.strokes(ln, am, wd) + S.strokes(soft_l, soft_a, [1.9] * len(soft_l))
    # finer: short crossing lines all over the palm and the pads
    ln2, am2, wd2 = [], [], []; pv = np.where((back_ < -0.45) & (V[:, 2] > 0))[0]
    for _ in range(420):
        p = rng.choice(pv); n = N[p]; ang = rng.normal(0.25, 0.7) if rng.random() < 0.7 else rng.uniform(0, np.pi); x = unit(np.cross(n, [0, 0, 1.0])); z = np.cross(x, n); dr = x * np.cos(ang) + z * np.sin(ang); l_ = rng.uniform(1.8, 7.5) * (0.6 if dig[p] >= 0 else 1); c = V[p] + dr * np.linspace(-l_, l_, 7)[:, None] + np.cross(n, dr) * rng.normal(0, 0.25, 7)[:, None]; _, i_ = T.query(c, k=3); ln2.append(curve(V[i_].mean(1) + 1e-3 * rng.normal(size=(7, 3)), 16)); am2.append(-rng.uniform(0.025, 0.09)); wd2.append(rng.uniform(0.13, 0.26))
    thin_ = S.strokes(ln2, am2, wd2)
    pn = Field(P + 0.5 * warp, on); g1, g2 = pn.cells(3.1, sd + 50), pn.cells(1.35, sd + 51); thin_ -= (0.030 * net(g1, 0.09) + 0.014 * net(g2, 0.13)) * pad * (0.5 + 0.5 * S.noise(0.25, sd + 52, 2)).clip(0, 1) * (P[:, 2] > -4)
    # prints: evenly spaced ridges, loops on the tips, lines across the fingers, curves round the ball of the thumb
    psi = np.zeros(S.n, f32); lam = PEOPLE[who]["prints"]
    for i, k in enumerate(DIG):
        m_ = D == i; e = L[i][3] - L[i][2]; ang = th[m_] % (2 * np.pi) - np.pi; x = ang * np.hypot(a[m_], h[m_]); y = s[m_] - L[i][2]; cx, cy = 0.4 * (-1) ** i, e * 0.60; lean = (0.5, -0.4, 0.15, -0.55, -0.6)[i]; dx, dy = np.sin(lean), -np.cos(lean); u = np.clip((x - cx) * dx + (y - cy) * dy, 0, 14); r = np.hypot(x - cx - u * dx, y - cy - u * dy); flat = y + 0.045 * x * x * np.exp(-((y - 4) / 9) ** 2); base = cy - 6.2; psi[m_] = np.where(flat < base - 1.2 + 0.05 * np.abs(x), -(flat - base) + 6.2, r)
    m_ = D < 0; x, z = P[m_, 0], P[m_, 2]; r1 = np.hypot(x - (tx[0] - 2), 0.8 * (z - (tx[2] + 12))); line = (x - lx[0]) * 0.45 + z * 0.89; psi[m_] = np.where((x - mx[0] - 1) * 0.9 + (45 - z) * 0.35 > 0, r1, line + 0.004 * (x - lx[0]) ** 2)
    ph0 = (psi + 0.16 * S.noise(0.45, sd + 60, 2) + 0.05 * S.noise(1.7, sd + 61, 2)) * 2 * np.pi / lam; q_ = ph0.reshape(size, size); gx, gy = np.abs(np.diff(q_, axis=1, append=0)), np.abs(np.diff(q_, axis=0, append=0)); dense = np.hypot(gx, gy).ravel(); clear = ease((1.9 - dense) / 0.5); ridge = np.cos(ph0); ridge = np.sign(ridge) * np.abs(ridge) ** 0.7; c5 = S.cells(0.62, sd + 62); pores = np.exp(-(c5[:, 0] * 0.62 / 0.075) ** 2) * (ridge > 0.2); fade = ease((0.10 - bk) / 0.30) * (1 - 0.6 * np.clip(S.noise(0.10, sd + 63, 2) + 0.05, 0, 1)); cut = np.clip(-(crease + thin_) * 9, 0, 1)
    fade = fade * ease((P[:, 2] - 4) / 14) * np.where(D >= 0, 0.85, 0.50); prints = 0.024 * (ridge * 0.5 - 0.5) * clear * fade * (1 - 0.8 * cut) - 0.018 * pores * fade
    # veins: soft cords under the back
    VB = V[N[:, 1] > 0.1]; TB = cKDTree(VB[:, [0, 2]]); Y = lambda p: VB[TB.query(curve([(u, 0, v) for u, v in p], 30)[:, [0, 2]])[1]]
    vl = [Y(p) for p in ([(0.5 * (lx[0] + rx[0]), rx[2] - 6), (0.5 * (lx[0] + rx[0]) + 1, 55), (rx[0] + 1, 34), (-14, 12), (-18, -12), (-15, -34)], [(0.5 * (mx[0] + rx[0]), mx[2] - 10), (0.5 * (mx[0] + rx[0]) - 1, 62), (rx[0] + 4, 46), (rx[0] + 1, 34)], [(0.5 * (mx[0] + ix[0]), mx[2] - 10), (0.5 * (mx[0] + ix[0]) - 2, 60), (mx[0] - 1, 46), (rx[0] + 5, 38)], [(ix[0] + 8, 62), (ix[0] + 4, 46), (ix[0] + 3, 28), (18, 8), (16, -14), (12, -34)], [(mx[0] + 2, 48), (ix[0] - 6, 36), (ix[0] + 1, 26)])]
    vein = S.strokes(vl, [1.0] * 5, [1.7, 1.4, 1.4, 1.7, 1.2]) * back; vsoft = (S.strokes(vl, [1.0] * 5, [3.6, 3.0, 3.0, 3.6, 2.7]) * back).clip(0, 1) * (0.72 + 0.4 * S.noise(0.12, sd + 64, 2)).clip(0, 1); vein = vein.clip(0, 1) * (0.55 + 0.5 * S.noise(0.12, sd + 64, 2)).clip(0, 1)
    # the nail: fine ridges along it, a groove round it, a rolled cuticle
    fl = Field(np.stack([nu * 9 + 20 * D, nv * 0.9, 0 * a], 1), on); rid = fl.noise(1.6, sd + 70, 3); lip = np.exp(-((nl + 0.28) / 0.22) ** 2) * (bk > -0.1) * (nl > -2); low = np.exp(-(nl / 0.10) ** 2) * (nl > -2)
    plate = 0.010 * rid + 0.010 * S.noise(0.9, sd + 71, 2); hide = ease((nl + 1.6) / 1.4) * (nl > -8)
    dorsal = relief * back * (1 - 0.7 * hide) * (1 if me["dark"] else 0.68); H = (dorsal + knot + crease * (1 + 0.25 * S.noise(0.6, sd + 72, 2)) + thin_ + prints + 0.03 * S.noise(0.30, sd + 73, 2) * pad + 0.22 * vein * me["vein"]) * skin + plate * nail + 0.055 * lip * ease((0.8 - nv) / 0.3) - 0.085 * low; H += 0.02 * np.exp(-((nl + 0.75) / 0.2) ** 2) * S.noise(1.2, sd + 74, 2) * (bk > -0.1)
    # closed: the back pulled tight, the pad side folded
    bunch = Field(np.stack([across * 0.12, along * 1.1, 0 * a], 1) + 0.2 * warp, on).noise(1.0, sd + 75, 2); near = np.zeros(S.n, f32)
    for i in range(5):
        for j in (1, 2): m_ = D == i; near[m_] = np.maximum(near[m_], np.exp(-((s[m_] - L[i][j]) / 5.5) ** 2))
    H2 = H + (-knot * 0.86 - dorsal * 0.45 * stretch - 0.20 * vein * me["vein"]) * skin + (crease * 0.55 - 0.09 * np.exp(-(bunch / 0.16) ** 2) * near * pad) * skin
    if old:                                                                       # loose thin skin: fine folds lengthways between the cords and on the fingers, a crepe of small ones across them, ridged nails; closing the hand pulls most of it flat
        e1 = Field(np.stack([P[:, 0] * 0.95 + 0.10 * P[:, 2], P[:, 2] * 0.16, 0.3 * P[:, 1]], 1) + 0.35 * warp, on); e2 = Field(np.stack([across * 0.34, along * 1.05, 0 * a], 1) + 0.30 * warp, on); f1, f2, f3 = e1.noise(1.0, sd + 100, 2), e2.noise(1.0, sd + 101, 2), e2.noise(2.2, sd + 102, 2); furrow = lambda n, w: np.exp(-(n / w) ** 2); loose = back * (1 - hide) * (0.55 + 0.6 * S.noise(0.10, sd + 103, 2)).clip(0.1, 1); crepe = -(0.050 * furrow(f1, 0.13) * (D < 0) + 0.030 * furrow(f2, 0.12) + 0.016 * furrow(f3, 0.15)) * loose * old; H += crepe * skin + 0.016 * old * rid * nail; H2 += crepe * skin * (1 - 0.65 * stretch) + 0.016 * old * rid * nail
    print("height", round(float(H.min()), 3), round(float(H.max()), 3), round(time.time() - t0, 1))
    # ================================================================ colour: light left in the skin
    C = np.tile(A(me["skin"], f32), (S.n, 1)); tint = lambda m, k: C.__imul__((1 + np.asarray(m, f32)[:, None] * (A(k, f32) - 1)).astype(f32)); R_, dk = me["red"], me["dark"]
    side = ease((0.30 - bk + 0.16 * S.noise(0.35, sd + 80, 4) + 0.05 * S.noise(1.8, sd + 81, 2)) / (0.62 if dk else 0.75))
    if dk: side = side * np.where(D >= 0, 1, ease((P[:, 2] + 4) / 9))                 # the palm of dark skin is pale, the wrist is not
    C[:] = C * (1 - side[:, None]) + A(me["palm"], f32) * side[:, None]
    patch, blot, mott, fleck = S.noise(0.05, sd + 82, 3), S.noise(0.19, sd + 83, 4), S.noise(0.42, sd + 84, 3), S.noise(1.1, sd + 85, 3)
    tint(np.clip(0.5 + 0.8 * patch, 0, 1), (1.04, 0.95, 0.93)); tint(np.clip(0.4 + 0.9 * blot, 0, 1), (1.02, 0.91, 0.89)); tint(np.clip(fleck, 0, 1), (0.965, 0.93, 0.92)); tint(np.clip(-fleck, 0, 1), (1.02, 1.035, 1.035)); mo2 = S.noise(0.75, sd + 89, 3); tint(side * np.clip(0.6 * mott + 0.5 * mo2 + 0.10, 0, 1) * R_, (1.02, 0.86, 0.85)); tint(side * np.clip(-0.6 * mott - 0.5 * mo2, 0, 1), (1.03, 1.05, 1.05))
    tips = np.zeros(S.n, f32); kn = np.zeros(S.n, f32)
    for i, k in enumerate(DIG):
        m_ = D == i; tips[m_] = ease((s[m_] - L[i][2] - 4) / 12)
        for j, am_ in ((1, 1.0), (2, 0.65)): kn[m_] = np.maximum(kn[m_], am_ * np.exp(-((s[m_] - L[i][j] + 0.5) / 7.0) ** 2 - (across[m_] / 9) ** 2))
    for k in DIG[1:]: kn = np.maximum(kn, 0.75 * S.spot(J[FIRST[k]] + R[1][:, 1] * 9, (9, 10, 10)))
    kn = kn * back; heel = np.clip(S.spot((tx[0] - 6, tx[1] - 18, tx[2] - 26), (15, 16, 24)) + S.spot((lx[0] + 6, -16, 34), (13, 16, 26)) + 0.8 * sum(S.spot(J[FIRST[k]] - R[1][:, 1] * 12, (8, 9, 8)) for k in DIG[1:]), 0, 1) * side
    tint(np.clip(kn * (0.75 + 0.7 * blot) * R_, 0, 1.1), (1.0, 0.75, 0.71)); tint(np.clip((0.85 * tips * (0.4 + 0.6 * side) + 0.55 * heel) * (0.8 + 0.7 * mott) * R_, 0, 1), (1.03, 0.77, 0.73)); tint(kn * dk * (0.75 + 0.5 * blot), (0.66, 0.62, 0.60)); web = S.spot((0.5 * (tx[0] + ix[0]), -8, 0.5 * (tx[2] + ix[2]) - 4), (13, 14, 14)); tint(web * 0.5 * R_, (1.0, 0.88, 0.84))
    tint(np.clip(vein, 0, 1) * me["vein"] * 0.75, (0.80, 0.93, 0.93) if not dk else (0.88, 0.90, 0.92)); tint(np.clip(-crease * 2.6, 0, 1) * (1 + 0.5 * dk), (0.90, 0.75, 0.72) if not dk else (0.66, 0.54, 0.48)); tint(np.clip(-thin_ * 7, 0, 1) * side, (0.93, 0.85, 0.83)); tint(np.clip(-knot * 5, 0, 1), (0.90, 0.78, 0.75) if not dk else (0.80, 0.74, 0.70)); tint(back * net(c1, 0.25) * 0.55, (0.95, 0.91, 0.90)); tint(fade * (0.5 - 0.5 * ridge) * 0.35, (0.95, 0.90, 0.89))
    if not dk:                                                                    # what one warm lamp leaves of the colours: the knuckles and tips are darker, not only redder; the cords under the skin are cool; the shins of the fingers are paler and yellower
        tint(np.clip(kn * (0.55 + 0.8 * blot + 0.35 * mott), 0, 1), (0.86, 0.74, 0.70)); tint(vsoft * 0.85, (0.80, 0.93, 0.98)); tint(back * tips * (0.65 + 0.6 * mott).clip(0, 1), (0.95, 0.80, 0.77)); tint(np.where(D >= 0, 1, 0.35) * back * (1 - np.clip(kn * 1.6, 0, 1)) * (1 - tips) * 0.8, (1.05, 1.03, 0.97))
        tint(back * np.clip(0.35 + 1.1 * S.noise(0.11, sd + 95, 3), 0, 1), (0.90, 0.83, 0.80)); tint(web * 0.5, (0.94, 0.86, 0.84)); tint(np.exp(-((nl + 1.3) / 1.3) ** 2) * (nl < 0) * (nl > -7) * back * 0.8, (0.93, 0.76, 0.73))
    fr = S.cells(5.6, sd + 86); tint(ease(np.clip(1 - fr[:, 0] / (0.07 + 0.11 * fr[:, 2]), 0, 1) * 1.6) * back * me["freckle"] * (fr[:, 2] > 0.5), (0.70, 0.54, 0.43))
    vi_ = np.where((back_ > 0.5) & (V[:, 2] > -5))[0]
    for _ in range(3): p = V[rng.choice(vi_)]; r = rng.uniform(0.35, 0.75); q = np.exp(-(((P - p) ** 2).sum(1) / r**2) ** 1.8); tint(q * 0.8, (0.42, 0.27, 0.21)); H += q * 0.05; H2 += q * 0.05
    if old:                                                                       # spots of many years in the sun, and shade in the fine folds
        own_ = np.random.default_rng(sd + 200); vb = np.where((back_ > 0.35) & (V[:, 2] > -25) & (dig < 0))[0]; vf = np.where((back_ > 0.5) & (dig >= 0))[0]
        for n_, (vs, count, r0, r1) in enumerate(((vb, int(34 * old), 0.7, 2.6), (vf, int(16 * old), 0.5, 1.3))):
            for _ in range(count): p = V[own_.choice(vs)]; r = own_.uniform(r0, r1); q = np.sqrt(((P - p) ** 2).sum(1)) / r + 0.45 * mott + 0.25 * mo2; tint(ease((1.35 - q) / 0.85) * own_.uniform(0.30, 0.80) * back, (0.74, 0.60, 0.50) if not dk else (0.70, 0.64, 0.60))
        tint(np.clip(-crepe * 14, 0, 1), (0.93, 0.86, 0.84)); tint(back * np.clip(-patch, 0, 1) * 0.5 * old, (1.03, 1.0, 0.94))
    # nails: pink bed, pale moon, white edge
    bed = np.tile(A(me["bed"], f32), (S.n, 1)) * (1 + 0.05 * S.noise(0.8, sd + 87, 3) + 0.03 * rid)[:, None]; moon = ease((0.205 - 0.10 * nu**2 - nv + 0.012 * mott) / 0.035) * np.where(D == 0, 0.8, np.where(D == 1, 0.45, np.where(D == 2, 0.4, 0.15))); w_ = moon[:, None] * 0.5; bed = bed * (1 - w_) + A([0.70, 0.52, 0.45], f32) * (1 if not dk else 0.75) * w_; end = 0.50 * ease((0.75 - nl) / 0.35) * ease((nv - 0.55) * 5) * ease((0.80 - np.abs(nu)) / 0.12); blush = np.exp(-((nl - 1.7) / 0.7) ** 2) * ease((nv - 0.6) * 5); bed *= 1 + blush[:, None] * (A([0.94, 0.78, 0.76], f32) - 1); bed = bed * (1 - end[:, None]) + A(me["edge"], f32) * (1 + 0.05 * mott)[:, None] * end[:, None]
    C = C * skin[:, None] + bed * nail[:, None]; tint = lambda m, k: C.__imul__((1 + np.asarray(m, f32)[:, None] * (A(k, f32) - 1)).astype(f32)); tint(low * 0.75, (0.66, 0.46, 0.42)); tint(np.clip(lip, 0, 1) * ease((0.7 - nv) / 0.3), (1.05, 0.96, 0.94) if not dk else (1.15, 1.10, 1.08)); C = np.clip(C, 0.004, 0.95)
    # ================================================================ shine, light through, hollows
    rough = 0.50 + 0.045 * fleck + 0.05 * S.noise(0.2, sd + 88, 3) + 0.05 * net(c1, 0.2) * back - 0.03 * side - 0.05 * kn + 0.06 * np.clip(-crease * 2, 0, 1); rough = rough + (0 if dk else 0.10 * S.noise(0.13, sd + 96, 3) + 0.05 * back * net(c2, 0.25) - 0.06 * knot.clip(-1, 0) * -4 + 0.03); rough = rough * skin + (0.30 + 0.04 * mott + 0.03 * rid) * nail; thin = np.clip(0.30 * (D >= 0) + 0.30 * tips + 0.45 * web + 0.1 * back, 0, 1) * (1 - 0.5 * nail)
    on2 = on.reshape(size, size); ij = distance_transform_edt(~on2, return_distances=False, return_indices=True); fill = lambda im: im.reshape(size, size, *im.shape[1:])[tuple(ij)]
    Hf, H2f = fill(H).astype(f32), fill(H2).astype(f32); cav = lambda z: np.clip(1 - (np.maximum(gaussian_filter(z, 0.30 * px) - z, 0) * 5.0 + np.maximum(gaussian_filter(z, 0.9 * px) - z, 0) * 2.2), 0.25, 1)
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8); u16 = lambda x: (np.clip(x * 0.5 + 0.75, 0, 1) * 65535).astype(np.uint16)
    for tag, im in (("color", u8(srgb(fill(C)))), ("rough", u8(fill(rough.astype(f32)))), ("thin", u8(fill(thin.astype(f32)))), ("cavity", u8(cav(Hf))), ("cavity2", u8(cav(H2f))), ("tight", u8(fill(np.clip(stretch * back, 0, 1).astype(f32)))), ("height", u16(Hf)), ("bent", u16(H2f)), ("nail", u8(fill(nail.astype(f32))))): Image.fromarray(im).save(MAPS / f"{who}_{tag}.png", compress_level=2)
    np.savez(MAPS / f"{who}_uv.npz", keep=keep, uv=uv.astype(f32), px=px); np.save(MAPS / f"{who}_h.npy", Hf.astype(np.float16)); np.save(MAPS / f"{who}_h2.npy", H2f.astype(np.float16)); print("done", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    make(asked())
