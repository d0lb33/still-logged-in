"""(Frozen copy of the "wardrobe" helper's work in things/, fitted to Jules. Improve it there, not here.) Lets Sam's clothes fall on him. /opt/miniconda3/bin/python3 things/_j_drape.py seat|stand|look [quick]
Sewn and hung on him as he stands with his arms out; then he moves into the pose and the cloth follows; then the same paper cut finer takes over and settles. -> build/people/coat/NAME.npz"""
import ctypes as C
import os
import subprocess
import sys
import time

import numpy as np

if __name__ == "__main__": os.environ.setdefault("PERSON", next(a for a in sys.argv[1:] if a != "quick").removeprefix("walk_").split("_")[0])
import _j_cut as K
import _j_rig as S
from _j_rig import V, ramp, unit

WORK = S.WORK; SRC = S.ROOT / "people/cloth/_j_cloth.c"; LIB = WORK / "cloth.dylib"
if not LIB.exists() or LIB.stat().st_mtime < SRC.stat().st_mtime: subprocess.run(["clang", "-O3", "-ffast-math", "-mcpu=native", "-shared", "-fblocks", "-o", str(LIB), str(SRC)], check=True)
L = C.CDLL(str(LIB)); L.hull_new.restype = C.c_void_p; L.hull_new.argtypes = [C.c_int, C.c_int, C.c_void_p, C.c_void_p]; L.hull_free.argtypes = [C.c_void_p]; L.hull_near.argtypes = [C.c_void_p, C.c_void_p, C.c_int, C.c_float, C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p]
F4, I4 = np.float32, np.int32
P_ = C.c_void_p
class Sim(C.Structure): _fields_ = [("nv", C.c_int), ("x", P_), ("v", P_), ("w", P_), ("h0", P_), ("h1", P_), ("hold", P_), ("ne", C.c_int), ("e", P_), ("l", P_), ("ea", P_), ("nec", C.c_int), ("ec", P_), ("nb", C.c_int), ("b", P_), ("bk", P_), ("ba", P_), ("br", P_), ("nbc", C.c_int), ("bc", P_), ("ns", C.c_int), ("s", P_), ("sl", P_), ("nh", C.c_int), ("hull", P_), ("thick", P_), ("mu", P_), ("stick", P_), ("edge", P_), ("meets", P_), ("cling", P_), ("self", C.c_int), ("fat", C.c_float), ("flat", P_), ("own", C.c_float), ("smu", C.c_float), ("fatk", P_), ("gravity", C.c_float), ("damp", C.c_float), ("vmax", C.c_float), ("push", C.c_float), ("air", C.c_float * 3), ("drag", C.c_float), ("tri", P_), ("nt", C.c_int)]
class HullHead(C.Structure): _fields_ = [("nv", C.c_int), ("nt", C.c_int), ("t", P_), ("p0", P_), ("p1", P_)]
f4 = lambda a: np.ascontiguousarray(a, F4); i4 = lambda a: np.ascontiguousarray(a, I4)


class Hull:
    """A surface cloth can touch. move(p0, p1): where it is at the start and end of the next frame."""
    def __init__(self, P, T, thick=0.0022, mu=0.35, stick=0.0, edge=0.03): self.edge = edge; self.T = i4(T); self.p = f4(P); self.h = L.hull_new(len(P), len(T), self.T.ctypes.data, self.p.ctypes.data); self.thick, self.mu, self.stick = thick, mu, stick; self.move(P, P)
    def move(self, a, b): self.a, self.b = f4(a), f4(b); q = HullHead.from_address(self.h); q.p0, q.p1 = self.a.ctypes.data, self.b.ctypes.data
    def near(self, X, far=0.05): X = f4(X); n = len(X); t, uv, d, N = np.empty(n, I4), np.empty((n, 2), F4), np.empty(n, F4), np.empty((n, 3), F4); L.hull_near(self.h, X.ctypes.data, n, far, t.ctypes.data, uv.ctypes.data, d.ctypes.data, N.ctypes.data); self.move(self.a, self.b); return t, uv, d, N
    def free(self): L.hull_free(self.h)


def colours(idx, nv):
    idx = i4(idx); g = np.empty(len(idx), I4); n = L.colour(len(idx), idx.shape[1], idx.ctypes.data_as(P_), nv, g.ctypes.data_as(P_)); o = np.argsort(g, kind="stable"); return o, i4(np.r_[0, np.cumsum(np.bincount(g, minlength=n))])


class Cloth:
    """A cut garment with weight, thread and stiffness. bend in newton metres, thread in newtons a metre along the weave and across the bias, wet weight in kilograms a square metre."""
    def __init__(self, cut, X, weight, thread, bias, bend, fat, soft=None, shrink=None, extra=None, damp=2.0):
        self.cut = c = cut; self.n = n = c.n; T, uv, t = c.T, c.uv, c.tri; self.T = T
        e = np.concatenate([np.c_[T[:, a], T[:, b], t[:, a], t[:, b], np.arange(len(T)), T[:, o]] for a, b, o in ((0, 1, 2), (1, 2, 0), (2, 0, 1))]); d = uv[e[:, 3]] - uv[e[:, 2]]; l = np.linalg.norm(d, axis=1); mid = (uv[e[:, 2]] + uv[e[:, 3]]) / 2; pc = c.piece[e[:, 2]]
        if shrink is not None: l = l * shrink(pc, mid, d / (l[:, None] + 1e-12))
        co = (d / (l[:, None] + 1e-12)); g = (2 * co[:, 0] * co[:, 1]) ** 2; k = 1 / ((1 - g) / thread + g / bias)
        key = np.minimum(e[:, 0], e[:, 1]) * n + np.maximum(e[:, 0], e[:, 1]); u, first, inv, cnt = np.unique(key, return_index=True, return_inverse=True, return_counts=True); L_ = np.bincount(inv, l) / cnt; k_ = np.bincount(inv, k) / cnt
        E = np.c_[u // n, u % n]; A = 0.5 * np.abs(K.cr(uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]])); self.area = A
        # bends: every thread with cloth on both sides, whichever pieces it joins
        o = np.argsort(inv, kind="stable"); st = np.r_[0, np.cumsum(cnt)]; two = np.where(cnt == 2)[0]; i, j = o[st[two]], o[st[two] + 1]
        def cots(q, a):                                      # corner angles at the thread's first and second end, first end = E[:, 0]
            tr = e[q, 4].astype(int); p, r, s = uv[e[q, 2]], uv[e[q, 3]], None; opp = t[tr][np.arange(len(q)), np.argmax((t[tr] != e[q, 2][:, None]) & (t[tr] != e[q, 3][:, None]), 1)]; s = uv[opp]; cp = np.einsum("ij,ij->i", r - p, s - p) / np.abs(K.cr(r - p, s - p)); cr_ = np.einsum("ij,ij->i", p - r, s - r) / np.abs(K.cr(p - r, s - r)); sw = e[q, 0] != a; return np.where(sw, cr_, cp), np.where(sw, cp, cr_), A[tr], e[q, 5].astype(int)
        a0 = E[two, 0]; c1, c3, A1, x2 = cots(i, a0); c2, c4, A2, x3 = cots(j, a0); f = np.sqrt(3 / (A1 + A2))[:, None]; bk = np.stack([c3 + c4, c1 + c2, -c1 - c3, -c2 - c4], 1) * f; bi = np.stack([E[two, 0], E[two, 1], x2, x3], 1); ok = (x2 != x3); bk, bi, i = bk[ok], bi[ok], i[ok]; kb = np.full(len(bi), bend) if soft is None else bend * soft(pc[i], mid[i])
        o, self.ec = colours(E, n); self.e, self.l, self.ea = i4(E[o]), f4(L_[o]), f4(1 / k_[o]); o, self.bc = colours(bi, n); self.b, self.bk, self.ba, self.br = i4(bi[o]), f4(bk[o]), f4(1 / kb[o]), np.zeros(len(o), F4)
        m = np.zeros(n); [np.add.at(m, T[:, a], A * weight / 3) for a in range(3)]; self.w = f4(1 / np.maximum(m, 1e-8)); self.x, self.v = f4(X).copy(), np.zeros((n, 3), F4); self.h0, self.h1, self.hold = self.x.copy(), self.x.copy(), np.zeros(n, F4); self.cling = np.ones(n, F4); self.meets = np.full(n, 0xffffffff, np.uint32); self.flat, self.fat, self.own = f4(c.flat()), fat, fat * 2.2; self.fatk = np.ones(n, F4); self.s, self.sl = np.zeros((0, 2), I4), np.zeros(0, F4); self.damp, self.vmax, self.push, self.gravity, self.selfhit, self.smu = damp, 3.0, 0.0006, 9.81, 1, 0.3

    def step(self, hulls, frames=1, sub=40, fresh=8, dt=1 / 60, each=None):
        s = Sim(); s.nv, s.x, s.v, s.w = self.n, self.x.ctypes.data, self.v.ctypes.data, self.w.ctypes.data; s.h0, s.h1, s.hold = self.h0.ctypes.data, self.h1.ctypes.data, self.hold.ctypes.data; s.ne, s.e, s.l, s.ea, s.nec, s.ec = len(self.e), self.e.ctypes.data, self.l.ctypes.data, self.ea.ctypes.data, len(self.ec) - 1, self.ec.ctypes.data
        s.nb, s.b, s.bk, s.ba, s.br, s.nbc, s.bc = len(self.b), self.b.ctypes.data, self.bk.ctypes.data, self.ba.ctypes.data, self.br.ctypes.data, len(self.bc) - 1, self.bc.ctypes.data; s.ns, s.s, s.sl = len(self.s), self.s.ctypes.data, self.sl.ctypes.data
        hp = (P_ * len(hulls))(*[h.h for h in hulls]); th, mu, st, ed = (f4([getattr(h, k) for h in hulls]) for k in ('thick', 'mu', 'stick', 'edge')); s.nh, s.hull, s.thick, s.mu, s.stick, s.edge = len(hulls), C.cast(hp, P_), th.ctypes.data, mu.ctypes.data, st.ctypes.data, ed.ctypes.data; s.meets, s.cling = self.meets.ctypes.data, self.cling.ctypes.data
        s.self, s.fat, s.flat, s.own, s.smu, s.fatk, s.gravity, s.damp, s.vmax, s.push, s.drag = self.selfhit, self.fat, self.flat.ctypes.data, self.own, self.smu, self.fatk.ctypes.data, self.gravity, self.damp, self.vmax, self.push, 0.0; L.frame.argtypes = [P_, C.c_int, C.c_int, C.c_float]
        for f in range(frames): L.frame(C.byref(s), sub, fresh, dt); each and each(f)

    def strain(self): d = np.linalg.norm(self.x[self.e[:, 0]] - self.x[self.e[:, 1]], axis=1) / self.l; return np.percentile(d, [1, 50, 99, 100]).round(3)


# ---------------------------------------------------------------- the man
def finer(P, F, W):
    """One round of Catmull-Clark on a closed skin of quads; weights go along."""
    X = np.hstack([P, W]); n = len(X); f = X[F].mean(1); e = np.concatenate([np.c_[F[:, i], F[:, (i + 1) % 4]] for i in range(4)]); fi = np.tile(np.arange(len(F)), 4); s = np.sort(e, 1); u, inv = np.unique(s, axis=0, return_inverse=True); m = len(u); fs = np.zeros((m, X.shape[1])); c = np.bincount(inv, minlength=m); np.add.at(fs, inv, f[fi]); mid = (X[u[:, 0]] + X[u[:, 1]]) / 2; ep = np.where((c == 2)[:, None], (mid * 2 + fs) / 4, mid)
    q, r, v = np.zeros_like(X), np.zeros_like(X), np.zeros(n); [np.add.at(q, F[:, i], f) for i in range(4)]; [np.add.at(v, F[:, i], 1) for i in range(4)]; np.add.at(r, u[:, 0], mid); np.add.at(r, u[:, 1], mid); d = np.bincount(u.ravel(), minlength=n); vp = (q / v[:, None] + 2 * r / d[:, None] + (d - 3)[:, None] * X) / d[:, None]; ei = inv.reshape(4, -1); k = np.arange(len(F))
    G = np.concatenate([np.stack([F[:, i], n + ei[i], n + m + k, n + ei[(i - 1) % 4]], 1) for i in range(4)]); Y = np.vstack([vp, ep, f]); return Y[:, :3], G, Y[:, 3:]


class Man:
    def __init__(self):
        P, F = S.base(); W = S.weights(); bad = F[:, 3] == F[:, 2]; self.P, self.F, W = finer(P, F, W); W = np.maximum(W, 0); self.W = W / W.sum(1, keepdims=True); T = np.concatenate([self.F[:, [0, 1, 2]], self.F[:, [0, 2, 3]]]); a = np.linalg.norm(np.cross(self.P[T[:, 1]] - self.P[T[:, 0]], self.P[T[:, 2]] - self.P[T[:, 0]]), axis=1); self.T = T[a > 1e-10]
        N = S.NAMES; g = lambda *b: sum(self.W[:, N.index(x)] for x in b); arm = {n: g("up" + n, "fore" + n, "turn" + n) for n in "LR"}; hnd = {n: g("hand" + n) for n in "LR"}; t = lambda w: w[self.T].mean(1)
        self.part = {}; al = {n: t(arm[n] + hnd[n]) for n in "LR"}; hh = {n: t(hnd[n]) for n in "LR"}
        for n in "LR": self.part["arm" + n] = self.T[(al[n] > 0.42) & (hh[n] < 0.7)]; self.part["hand" + n] = self.T[hh[n] > 0.45]
        self.part["trunk"] = self.T[(al["L"] < 0.55) & (al["R"] < 0.55)]; self.part["all"] = self.T; self.part["bare"] = self.T[(t(hnd["L"]) < 0.6) & (t(hnd["R"]) < 0.6)]
    def at(self, pose): return S.skin(self.P, self.W, *pose)


def seat_shape():
    """The passenger seat out of things/halden.py, finer, pressed in where he sits. -> as made, pressed, triangles."""
    c = np.load(WORK / "car.npz"); V_, T_, b = [], [], 0
    for n in c.files:
        if n.endswith("|V") and n.split(".")[0].split("|")[0] in ("Seat cushion", "Seat back", "Piping") and c[n][:, 0].mean() < -0.1 and c[n][:, 2].max() < 1.0 and c[n][:, 0].max() < -0.05 and c[n][:, 1].min() > -0.2: V_.append(c[n]); T_.append(c[n[:-2] + "|T"] + b); b += len(c[n])
    return np.vstack(V_).astype(float), np.vstack(T_)


def split(P, T, h):
    """Cut long triangles until every side is shorter than h."""
    P = [tuple(p) for p in P]; key = {}; T = [tuple(t) for t in T]; out = []
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in key: key[k] = len(P); P.append(tuple((np.array(P[a]) + np.array(P[b])) / 2))
        return key[k]
    while T:
        t = T.pop(); l = [np.linalg.norm(np.subtract(P[t[i]], P[t[(i + 1) % 3]])) for i in range(3)]; i = int(np.argmax(l))
        if l[i] < h: out.append(t); continue
        a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]; m = mid(a, b); T += [(a, m, c), (m, b, c)]
    return np.array(P), np.array(out)


def press(P, T, body, bt, gap):
    """Pushes the seat away from him where he would be inside it, with a soft slope round the hollow."""
    h = Hull(body, bt); back = (P[:, 2] > 0.50 - 0.35 * (P[:, 1] - 0.30)) & (P[:, 1] > 0.255); way = np.where(back[:, None], unit(V(0, 0.95, -0.30)), unit(V(0, 0.06, -1.0))); e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); d = np.zeros(len(P)); deg = np.bincount(e.ravel(), minlength=len(P)) + 1e-9
    top = np.ones(len(P), bool)
    for it in range(60):
        _, _, g, _ = h.near(P + way * d[:, None], 0.16); need = np.maximum(gap - g, 0) * (g > -0.12); need[g >= 0.159] = 0; d += np.minimum(need, 0.004) * 0.9
        if it % 2 == 0 and it < 54: s = np.zeros(len(P)); np.add.at(s, e[:, 0], d[e[:, 1]]); np.add.at(s, e[:, 1], d[e[:, 0]]); d = np.maximum(d, 0.985 * s / deg)
    h.free(); return P + way * d[:, None], d


# ---------------------------------------------------------------- the fall


def snaps(c):
    """Pairs of points held together where a snap is shut: his left front lies over his right."""
    fl, fr = c.of("frontL"), c.of("frontR"); s, l = [], []; w = min(0.020, 0.65 * -c.P["frontL"]["open"][0, 0])
    for v in np.arange(*K.SHUT[c.kind], -0.014):
        for du, dv in ((-w, 0), (w, 0)): a = np.where(fl)[0][np.argmin(((c.uv[fl] - (du, v + dv)) ** 2).sum(1))]; b = np.where(fr)[0][np.argmin(((c.uv[fr] - (du, v + dv)) ** 2).sum(1))]; s.append((c.weld[a], c.weld[b])); l.append(0.0024)
    if c.kind == "overshirt":                              # the poppers left open let the fronts fall apart over the T-shirt
        for v, gap in ((-0.105, 0.185), (-0.165, 0.160), (-0.225, 0.122), (-0.285, 0.076), (-0.335, 0.030)): a, b = (np.where(q)[0][np.argmin(((c.uv[q] - (0, v)) ** 2).sum(1))] for q in (fl, fr)); s.append((c.weld[a], c.weld[b])); l.append(-gap)
    if "hoodL" not in c.names: return i4(s), f4(l)
    hl, hr = c.of("hoodL"), c.of("hoodR")                  # the stiff rim of the hood stands open like the mouth of a sack
    for v, gap in ((0.07, 0.120), (0.12, 0.150), (0.17, 0.164), (0.22, 0.158), (0.27, 0.130)) if c.up else ((0.07, 0.150), (0.12, 0.176), (0.17, 0.186), (0.22, 0.176), (0.27, 0.146), (0.296, 0.118)):
        a, b = (np.where(m)[0][np.argmin(((np.abs(c.uv[m]) - (K.HOODL + 0.030, v)) ** 2).sum(1))] for m in (hl, hr)); s.append((c.weld[a], c.weld[b])); l.append(-gap)
    return i4(s), f4(l)


def centred(o, slack=1.02, least=0.90):
    """Threads nobody sees, as long on the left as on the right, from the shoulders to the hood's rim, its two corners and its tip: thrown back, it stays in the middle and flops over neither shoulder, in every movement alike."""
    c = o.cut; near = lambda p, uv: c.weld[np.where(c.of(p))[0][np.argmin(((c.paper[c.of(p)] - uv) ** 2).sum(1))]]; m = c.paper[c.of("hoodM")]; far = m[:, 1].max(); L, R = near("frontL", (0.088, 0)), near("frontR", (-0.088, 0)); s, l = [], []; d = lambda a, b: np.linalg.norm(o.x[a] - o.x[b])
    side = 1 if o.x[near("hoodM", (0.05, far))][0] > 0 else -1          # which way the strip's own left is
    for v in (far, far * 0.62, far * 0.40):
        a, b = near("hoodM", (0.05 * side, v)), near("hoodM", (-0.05 * side, v))
        for p, q, r, t in ((a, L, b, R), (a, R, b, L)): k = (d(p, q) + d(r, t)) / 2; s += [(p, q), (r, t), (p, q), (r, t)]; l += [k * slack] * 2 + [-k * least] * 2
    o.s, o.sl = i4(np.vstack([o.s, s])), f4(np.r_[o.sl, l])


def jacket_soft(pc, mid, names, hem=-0.800):
    k = np.ones(len(pc)); u, v = mid.T; has = "hoodL" in names
    if not has: k = np.where(pc == names.index("collar"), 6.0 if hem != K.HEM["overshirt"] else 1.5, k)
    if has: k = np.where(np.isin(pc, [names.index("hoodL"), names.index("hoodR"), names.index("hoodM")]), 0.9, k)
    if has: k = np.where((np.isin(pc, [names.index("hoodL"), names.index("hoodR")]) & (np.abs(u) > K.HOODL + 0.002)) | ((pc == names.index("hoodM")) & (v > 0.40)), 9.0, k)
    fr = np.isin(pc, [names.index("frontL"), names.index("frontR")]); k = np.where(fr & (np.abs(u) < 0.024), 4.0, k); body = np.isin(pc, [names.index(n) for n in ("frontL", "frontR", "back")]); k = np.where(body & (v < hem + 0.030), 2.5, k); return np.where(np.isin(pc, [names.index("cuffL"), names.index("cuffR")]), 2.0, k)


def make(name, h, X=None):
    c = K.Cut(name, h); X = c.sew(K.hang(c)) if X is None else c.take(*X)
    if name == "trousers": o = Cloth(c, X, 0.60, 900, 120, 2.4e-5, h * 0.80, soft=lambda pc, m: np.where(m[:, 1] > -0.045, 6.0, np.where(m[:, 1] < -0.980, 4.0, 1.0)), shrink=lambda pc, m, d: np.where((m[:, 1] > -0.04) & (np.abs(d[:, 0]) > 0.6), 0.985, 1.0))
    elif name == "shirt": o = Cloth(c, X, 0.36, 70, 34, 6.0e-6, h * 0.75, soft=lambda pc, m: np.where(pc == c.names.index("band"), 5.0, 1.0))
    else:
        n = c.names
        RIB = dict(blouson=(0.80, 0.80, 0.052), hoodie=(0.80, 0.78, 0.062)).get(c.kind)          # knitted ribs: how much they draw in at the wrist and at the hem, how deep
        def shrink(pc, m, d):
            cf = np.isin(pc, [n.index("cuffL"), n.index("cuffR")]) & (np.abs(d[:, 0]) > 0.6); bd = np.isin(pc, [n.index(q) for q in ("frontL", "frontR", "back")]) & (np.abs(d[:, 0]) > 0.6); k = np.ones(len(pc))
            if RIB: return np.where(cf, RIB[0], np.where(bd & (m[:, 1] < K.HEM[c.kind] + RIB[2]), RIB[1], k))
            return k
        if c.kind == "parka":
          def shrink(pc, m, d): cf = np.isin(pc, [n.index("cuffL"), n.index("cuffR")]); bd = np.isin(pc, [n.index(q) for q in ("frontL", "frontR", "back")]); return np.where(cf & (np.abs(d[:, 0]) > 0.6), 0.93, np.where(bd & (np.abs(m[:, 1] + 0.430) < 0.012) & (np.abs(d[:, 0]) > 0.6), 0.86, 1.0))
        w, t, b, s = dict(parka=(0.60, 800, 130, 2.6e-5), blouson=(0.42, 700, 120, 2.2e-5), wool=(0.95, 700, 150, 6.5e-5), hoodie=(0.62, 260, 90, 1.7e-5), overshirt=(0.46, 800, 140, 3.0e-5))[c.kind]          # wet weight, thread along and across, stiffness
        o = Cloth(c, X, w, t, b, s, h * 0.80, soft=lambda pc, m: jacket_soft(pc, m, n, K.HEM[c.kind]), shrink=shrink); o.s, o.sl = snaps(c)
    return o


class Track:
    """Remembers where a finished garment was in each frame, so that the next one can lie on it."""
    def __init__(self, T): self.T, self.f = T, []
    def add(self, x): self.f.append(x.copy())
    def hull(self, i, **k): return Hull(self.f[i], self.T, **k)


def lead_in(pose): return 60          # pictures from the arms out into the first moment
def ways(pose, man, n, settle):
    """The man, frame by frame, from standing with his arms out into the pose."""
    if pose.startswith("walk"):                            # into the first moment of the walk, then round and round
        d = np.load(S.ROOT / f"build/people/{pose}.npz"); W_ = [({k[2:]: d[k][i] for k in d.files if k[:2] == "J_"}, {k[2:]: d[k][i] for k in d.files if k[:2] == "R_"}) for i in range(64)]; a = S.place("rest"); return [S.glide(a, W_[0], float(k)) for k in S.ease(np.linspace(0, 1, lead_in(pose) + 1))[1:]] + [W_[i % 64] for i in range(1, 64 * (1 if "idle" in pose else 2) + 32 + 1)]
    a, b = S.place("rest"), S.place(pose); return [S.glide(a, b, float(k)) for k in S.ease(np.linspace(0, 1, n + 1))[1:]] + [b] * settle


sys.path.append(str(S.ROOT / "people")); import boots as BO
_b = np.load(S.ROOT / f"build/people/{S.body()['shoes']}.npz")["upper|V"].reshape(153, 220, 3)[:150:5, ::5]; _q = BO.grid(*_b.shape[:2]); _t = np.concatenate([_q[:, [0, 1, 2]], _q[:, [0, 2, 3]]]); _c = _b.reshape(-1, 3); _n = np.cross(_c[_t[:, 1]] - _c[_t[:, 0]], _c[_t[:, 2]] - _c[_t[:, 0]]); _t = _t if (_n[:, :2] * (_c[_t].mean(1) - _c.mean(0))[:, :2]).sum() > 0 else _t[:, ::-1]; BT = (_t, _t[:, ::-1])
def boots(pose, n): return BO.stand(_c, *pose, n)


def ground(): return np.array([[-3, -3, 0.0], [3, -3, 0.0], [3, 3, 0.0], [-3, 3, 0.0]]), np.array([[0, 1, 2], [0, 2, 3]])


def fall(pose, quick=False):
    t0 = time.time(); man = Man(); rest = man.at(S.place("rest")); seated = pose.startswith("seat"); say = lambda *a: print(*a, f"{time.time() - t0:.0f}s", flush=True); out = {}
    walk = pose.startswith("walk"); pace = float(np.load(S.ROOT / f"build/people/{pose}.npz")["seconds"]) / 64 if walk else 1 / 60
    L0 = lead_in(pose); pocket = "pocket" in pose or S.body()["walk_pockets"]; quick = quick or pocket or S.body()["cloth"] != "fine"; H = 0.0085 if quick else 0.0048; path = ways(pose, man, 80, 30); body = [man.at(p) for p in path]; say("man", len(rest))
    chair = None
    if seated: sp, st = seat_shape(); sp, st = split(sp, st, 0.016); sq, _ = press(sp, st, body[-1], man.T, 0.010); chair = (sp, sq, st); out.update(seat0=sp, seat1=sq, seatT=st); say("seat pressed by", np.abs(sq - sp).max().round(3))
    fp, ft = ground(); tracks = {}; hooded = S.body()["hood"] == "up"
    if hooded: from skull import Skull; skull = Skull(os.environ["PERSON"]); keep = man.W[:, S.NAMES.index("head")] < 0.5
    def surfaces(kind, start):
        """Hulls for one garment, and what moves them each frame."""
        part = man.part; hs = {}
        def h(n, P, T, **k): hs[n] = Hull(P, T, **k)
        if kind == "trousers":
            h("body", rest, part["bare"], thick=0.0026, mu=0.30)
            if walk: h("bootL", boots(S.place("rest"), "L"), BT[0], thick=0.003, mu=0.35); h("bootR", boots(S.place("rest"), "R"), BT[1], thick=0.003, mu=0.35)
        elif kind == "shirt": h("body", rest, np.vstack([part["trunk"]]), thick=0.0012, mu=0.40, stick=60.0)
        else:
            h("trunk", rest, np.array([t for t in part["trunk"] if keep[t].all()]) if hooded else part["trunk"], thick=0.0050, mu=0.25)
            if hooded: h("skull", skull.P, skull.F, thick=0.0030, mu=0.6, stick=10.0)
            if pocket:
                for n in "LR": h("deep" + n, rest, part["hand" + n], thick=0.0042, mu=0.3)          # a hand in its pocket, under the front of the coat
            for n in "LR": h("arm" + n, rest, part["arm" + n], thick=0.0030, mu=0.25, stick=6.0); h("hand" + n, rest, part["hand" + n], thick=0.0035, mu=0.3)
            for g in ("shirt", "trousers"): h(g, tracks[g].f[0], tracks[g].T, thick=0.0030, mu=0.30, stick=14.0 if g == "shirt" else 0.0)
        if seated: far = V(0, 0.30, -0.35); h("seat", chair[1] + far, chair[2], thick=0.0028, mu=0.55)
        else: h("floor", fp, ft, thick=0.002, mu=0.6)
        def go(i):                                           # i: frame of the path, -1 while he still stands
            a, b = (rest, rest) if i < 0 else (body[i - 1] if i else rest, body[i])
            for n, x in hs.items():
                if n in ("shirt", "trousers"): f = tracks[n].f; x.move(f[i if i >= 0 else 0], f[i + 1 if i >= 0 else 0])
                elif n == "seat":
                    q = lambda j: chair[1] + V(0, 0.30, -0.35) * (1 - float(ramp(j, 45, 80))); x.move(q(i - 1), q(i))
                elif n == "skull": q = lambda j: skull.P if j < 0 else skull.move(skull.P, *path[j]); x.move(q(i - 1), q(max(i, -1)))
                elif n[:4] == "deep":                       # it comes up from inside him once the sleeve is in place, so the coat is never caught on the wrong side
                    q = lambda j: body[max(j, 0)] + V(-0.045 if n[-1] == "L" else 0.045, 0.130, 0) * (1 - float(ramp(j, L0 - 25, L0 + 45))); x.move(q(i - 1), q(i))
                elif n[:4] == "boot": x.move(boots(path[max(i - 1, 0)] if i > 0 else S.place("rest"), n[4]), boots(path[i] if i >= 0 else S.place("rest"), n[4]))
                elif n != "floor": x.move(a, b)
        return hs, go
    for g in ("trousers", "shirt", "jacket"):
        o = make(g, H if g != "shirt" else H * 0.95); c = o.cut; hs, go = surfaces(g, rest); names = list(hs); bit = lambda *n: sum(1 << names.index(x) for x in n if x in names)
        if g == "jacket":
            m = np.zeros(o.n, np.uint32); al = bit("trunk", "shirt", "trousers", "seat", "floor", "skull"); by = 0          # the hands pass the coat without touching it: when they did, they hauled it up
            for p in c.names: q = np.unique(c.weld[c.of(p)]); m[q] |= al | (bit("arm" + p[-1]) if p[:-1] in ("sleeve", "cuff") else 0) | (bit("deep" + p[-1]) if p[:-1] == "front" else 0) | (by if p in ("frontL", "frontR", "back") else 0)
            o.meets = m
        if g == "trousers": w = np.unique(np.r_[c.on("frontL.waist"), c.on("frontR.waist"), c.on("backL.waist"), c.on("backR.waist")]); o.hold[w] = 0.02; o.h0 = o.x.copy(); o.h1 = o.x.copy()
        go(-1); o.gravity, o.selfhit, o.damp, o.push, o.vmax = 0, int(g == "jacket"), 30, 0.0015, 1.5; o.step(list(hs.values()), 25); g == "jacket" and "hoodM" in c.names and not hooded and centred(o)          # the hood must feel itself from the first moment: once its layers have crossed they stay crossed
        o.gravity, o.damp, o.push = 9.81, 8, 0.0008; o.step(list(hs.values()), 25); o.selfhit = 1; o.step(list(hs.values()), 30); say(g, "hung", o.strain())
        if g == "trousers":                                 # the waistband goes where his waist goes
            from scipy.spatial import cKDTree; _, i = cKDTree(rest).query(o.x[w]); lead = (w, o.x[w].astype(float), man.W[i])
        if g == "jacket" and hooded: w = np.unique(np.r_[c.on("hoodM.face"), [q for n in "LR" for q in c.on(f"hood{n}.face")[-3:]]]); lead = (w, o.x[w].astype(float)); o.hold[w] = 0.004; o.h0 = o.x.copy(); o.h1 = o.x.copy()          # the cord keeps its edge where it lies over the forehead
        runs = pose.endswith("_run") and g == "jacket" and not hooded
        if runs:                                            # running, the hips throw a coat up; its cord and the air hold it down: every point below the chest is drawn a little to where the body would carry it
            from scipy.spatial import cKDTree
            w = np.unique(np.concatenate([c.weld[c.of(q)] for q in ("frontL", "frontR", "back")])); w = w[o.x[w, 2] < 1.20]; _, i = cKDTree(rest).query(o.x[w]); W = man.W[i].copy()
            legs = [n for n in range(len(S.NAMES)) if S.NAMES[n][:5] in ("thigh", "shinL", "shinR")]; hang = 0.45; W[:, S.NAMES.index("pelvis")] += hang * W[:, legs].sum(1); W[:, legs] *= 1 - hang; o.hold[w] = 0.0035
            # a running forearm is quicker than cloth can follow and used to shoot out through its sleeve: the arm leads the sleeve, the cuff most of all
            for n in "LR":
                a = np.unique(np.concatenate([c.weld[c.of(q + n)] for q in ("sleeve", "cuff") if q + n in c.names])); a = np.setdiff1d(a, w); arm = [S.NAMES.index(q + n) for q in ("up", "fore", "turn", "hand")]
                own = np.where(man.W[:, arm].sum(1) > 0.6)[0]; _, i = cKDTree(rest[own]).query(o.x[a]); far = man.W[own[i]][:, arm[1:]].sum(1); o.hold[a] = 0.004 + 0.016 * far; w = np.r_[w, a]; W = np.vstack([W, man.W[own[i]]])
            at_rest = o.x[w].astype(float)
            was = WORK / f"coarse_{pose[:-4]}.npz"          # the hood hangs between the shoulders as it does when they walk; it may bounce, not climb the neck
            if "hoodM" in c.names and was.exists():
                b = np.load(was); m = np.load(S.ROOT / f"build/people/{pose[:-4]}.npz")
                if b["jacket_loop"].shape[1] == o.n:
                    a = np.setdiff1d(np.unique(np.concatenate([c.weld[c.of(q)] for q in ("hoodL", "hoodR", "hoodM")])), w); hung = np.mean([(b["jacket_loop"][k][a] - m["J_chest"][k]) @ m["R_chest"][k] for k in range(0, 64, 4)], 0) + S.REST["chest"]; one = np.zeros((len(a), len(S.NAMES))); one[:, S.NAMES.index("chest")] = 1
                    o.hold[a] = 0.006; w = np.r_[w, a]; W = np.vstack([W, one]); at_rest = np.vstack([at_rest, hung]); say("hood led")
            lead = (w, at_rest, W); o.h0 = o.x.copy(); o.h1 = o.x.copy()
        out[g + "_hung"] = o.x.copy(); tr = tracks[g] = Track(o.T); tr.add(o.x); o.damp, o.vmax = 4, 6
        for i in range(len(path)):
            go(i)
            if g == "trousers" or runs: o.h0 = o.h1.copy() if i else o.x.copy(); o.h1 = o.h0.copy(); o.h1[lead[0]] = S.skin(lead[1], lead[2], *path[i])
            if g == "jacket" and hooded: o.h0 = o.h1.copy() if i else o.x.copy(); o.h1 = o.h0.copy(); o.h1[lead[0]] = skull.move(lead[1], *path[i])
            if i == 80 and not walk: o.damp = 8
            if walk: o.damp = 2.5 if i > L0 else 4
            m = 6 if pace > 0.03 and i >= L0 else 1; ends = [(x, x.a.copy(), x.b.copy()) for x in hs.values()]; ha, hb = o.h0.copy(), o.h1.copy()          # standing about is slow: each picture is cut into six
            for j in range(m):
                if m > 1:
                    for x, p, q in ends: x.move(p + (q - p) * (j / m), p + (q - p) * ((j + 1) / m))
                    o.h0, o.h1 = f4(ha + (hb - ha) * (j / m)), f4(ha + (hb - ha) * ((j + 1) / m))
                o.step(list(hs.values()), 1, sub=24 if quick else 90, fresh=6 if quick else 15, dt=pace / m if i >= L0 else 1 / 60)
            o.h0, o.h1 = ha, hb; tr.add(o.x)
        if walk: k0 = (len(path) - L0 + 1) % 64; fd = S.ease(np.clip((np.arange(64) - 43) / 20, 0, 1)); one = [tr.f[-64 + i] * (1 - fd[i]) + tr.f[-128 + i] * fd[i] for i in range(64)]; out[g + "_loop"] = np.stack([one[(i - k0) % 64] for i in range(64)]); say(g, "loop closes to within, mm", np.percentile(np.linalg.norm(tr.f[-1] - tr.f[-65], axis=1), [50, 95, 100]).round(4) * 1000)
        say(g, "fell", o.strain()); out.update({g + "_x": o.x.copy(), g + "_h": np.array(c.h), g + "_T": o.T}); [h.free() for h in hs.values()]
    n_ = S.NAMES; bare = man.W[:, [n_.index(q) for q in ("neck", "head", "handL", "handR")]].sum(1); out["body"], out["bodyT"] = body[-1], man.T[bare[man.T].min(1) > 0.6]; walk and out.update(body_loop=np.stack([man.at(p) for p in [path[L0 + (i - 1) % 64] for i in range(64)]]).astype(np.float32)); np.savez(WORK / f"coarse_{pose.replace(' ', '_')}.npz", **out); say("coarse", pose)


if __name__ == "__main__":
    for p in [a for a in sys.argv[1:] if a != "quick"]: fall(p, "quick" in sys.argv)
