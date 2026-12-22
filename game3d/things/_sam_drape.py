"""Lets Sam's clothes fall on him. /opt/miniconda3/bin/python3 things/_sam_drape.py seat|stand|look [quick]
Sewn and hung on him as he stands with his arms out; then he moves into the pose and the cloth follows; then the same paper cut finer takes over and settles. -> build/wardrobe/NAME.npz"""
import ctypes as C
import subprocess
import sys
import time

import numpy as np

import _sam_boots as B
import _sam_cut as K
import _sam_rig as S
from _sam_rig import V, ramp, unit

WORK = S.WORK; SRC = S.ROOT / "things/_sam_cloth.c"; LIB = WORK / "cloth.dylib"
if not LIB.exists() or LIB.stat().st_mtime < SRC.stat().st_mtime: subprocess.run(["clang", "-O3", "-ffast-math", "-mcpu=native", "-shared", "-fblocks", "-o", str(LIB), str(SRC)], check=True)
L = C.CDLL(str(LIB)); L.hull_new.restype = C.c_void_p; L.hull_new.argtypes = [C.c_int, C.c_int, C.c_void_p, C.c_void_p]; L.hull_free.argtypes = [C.c_void_p]; L.hull_near.argtypes = [C.c_void_p, C.c_void_p, C.c_int, C.c_float, C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p]
F4, I4 = np.float32, np.int32
P_ = C.c_void_p
class Sim(C.Structure): _fields_ = [("nv", C.c_int), ("x", P_), ("v", P_), ("w", P_), ("h0", P_), ("h1", P_), ("hold", P_), ("ne", C.c_int), ("e", P_), ("l", P_), ("ea", P_), ("nec", C.c_int), ("ec", P_), ("nb", C.c_int), ("b", P_), ("bk", P_), ("ba", P_), ("br", P_), ("nbc", C.c_int), ("bc", P_), ("ns", C.c_int), ("s", P_), ("sl", P_), ("nh", C.c_int), ("hull", P_), ("thick", P_), ("mu", P_), ("stick", P_), ("edge", P_), ("meets", P_), ("cling", P_), ("self", C.c_int), ("fat", C.c_float), ("flat", P_), ("flat2", P_), ("lift", P_), ("own", C.c_float), ("smu", C.c_float), ("fatk", P_), ("gravity", C.c_float), ("damp", C.c_float), ("vmax", C.c_float), ("push", C.c_float), ("air", C.c_float * 3), ("drag", C.c_float), ("tri", P_), ("nt", C.c_int), ("drift", P_), ("nl", C.c_int), ("lay", P_), ("over", C.c_float)]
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
        m = np.zeros(n); [np.add.at(m, T[:, a], A * weight / 3) for a in range(3)]; self.w = f4(1 / np.maximum(m, 1e-8)); self.x, self.v = f4(X).copy(), np.zeros((n, 3), F4); self.h0, self.h1, self.hold = self.x.copy(), self.x.copy(), np.zeros(n, F4); self.lay = np.zeros((0, 4), I4); self.cling, self.drift = np.ones(n, F4), np.zeros((n, 3), F4); self.meets = np.full(n, 0xffffffff, np.uint32); (a_, b_) = c.flat(); self.flat, self.flat2, self.lift, self.fat, self.own = f4(a_), f4(b_), np.zeros(n, F4), fat, fat * 2.2; self.fatk = np.ones(n, F4); self.s, self.sl = np.zeros((0, 2), I4), np.zeros(0, F4); self.damp, self.vmax, self.push, self.gravity, self.selfhit, self.smu = damp, 3.0, 0.0006, 9.81, 1, 0.3

    def step(self, hulls, frames=1, sub=40, fresh=8, dt=1 / 60, each=None):
        s = Sim(); s.nv, s.x, s.v, s.w = self.n, self.x.ctypes.data, self.v.ctypes.data, self.w.ctypes.data; s.h0, s.h1, s.hold = self.h0.ctypes.data, self.h1.ctypes.data, self.hold.ctypes.data; s.ne, s.e, s.l, s.ea, s.nec, s.ec = len(self.e), self.e.ctypes.data, self.l.ctypes.data, self.ea.ctypes.data, len(self.ec) - 1, self.ec.ctypes.data
        s.nb, s.b, s.bk, s.ba, s.br, s.nbc, s.bc = len(self.b), self.b.ctypes.data, self.bk.ctypes.data, self.ba.ctypes.data, self.br.ctypes.data, len(self.bc) - 1, self.bc.ctypes.data; s.ns, s.s, s.sl = len(self.s), self.s.ctypes.data, self.sl.ctypes.data
        hp = (P_ * len(hulls))(*[h.h for h in hulls]); th, mu, st, ed = (f4([getattr(h, k) for h in hulls]) for k in ('thick', 'mu', 'stick', 'edge')); s.nh, s.hull, s.thick, s.mu, s.stick, s.edge = len(hulls), C.cast(hp, P_), th.ctypes.data, mu.ctypes.data, st.ctypes.data, ed.ctypes.data; s.meets, s.cling = self.meets.ctypes.data, self.cling.ctypes.data
        s.self, s.fat, s.flat, s.flat2, s.lift, s.own, s.smu, s.fatk, s.gravity, s.damp, s.vmax, s.push, s.drag = self.selfhit, self.fat, self.flat.ctypes.data, self.flat2.ctypes.data, self.lift.ctypes.data, self.own, self.smu, self.fatk.ctypes.data, self.gravity, self.damp, self.vmax, self.push, 0.0; s.drift = self.drift.ctypes.data; s.nl, s.lay, s.over = len(self.lay), self.lay.ctypes.data, self.fat * 1.02; L.frame.argtypes = [P_, C.c_int, C.c_int, C.c_float]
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
        for n in "LR": self.part["core" + n] = self.T[(al[n] < 0.55)]
        ft = t(g("footL", "footR")); lo = self.P[self.T][:, :, 2].max(1); self.part["legs"] = self.T[(t(hnd["L"]) < 0.6) & (t(hnd["R"]) < 0.6) & (lo > 0.115)]
        self.part["trunk"] = self.T[(al["L"] < 0.55) & (al["R"] < 0.55)]; self.part["all"] = self.T; self.part["bare"] = self.T[(t(hnd["L"]) < 0.6) & (t(hnd["R"]) < 0.6)]
        q = B.boot(72, 26, False); q = [q["upper"], q["sole"]]; n = len(q[0]["V"]); self.boot = np.vstack([p["V"] for p in q]); F = np.vstack([q[0]["F"], q[1]["F"] + n]); T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); a = np.linalg.norm(np.cross(self.boot[T[:, 1]] - self.boot[T[:, 0]], self.boot[T[:, 2]] - self.boot[T[:, 0]]), axis=1); self.bootT = T[a > 1e-9]
    def at(self, pose): return S.skin(self.P, self.W, *pose)
    def boots(self, pose): return [B.on(self.boot, n, *pose, S.REST) for n in "LR"]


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
SNAPS = (-0.375, -0.505, -0.635)                           # the ones he has done up; the two above hang open
OPEN = (-0.110, -0.243)


def snaps(c):
    """Pairs of points held together where a snap is shut: his left front lies over his right."""
    fl, fr = c.of("frontL"), c.of("frontR"); s, l = [], []
    for v in SNAPS:
        for du, dv in ((0, 0), (0.005, 0), (-0.005, 0), (0, 0.005), (0, -0.005)): a = np.where(fl)[0][np.argmin(((c.uv[fl] - (du, v + dv)) ** 2).sum(1))]; b = np.where(fr)[0][np.argmin(((c.uv[fr] - (du, v + dv)) ** 2).sum(1))]; s.append((c.weld[a], c.weld[b])); l.append(0.0024)
    return i4(s), f4(l)


def lapped(c):
    """Every point of the overlap on his left front, the point of the right front under it, and two neighbours of that one, turned so that they say which way is out."""
    from scipy.spatial import cKDTree
    a = np.where(c.of("frontL") & (np.abs(c.uv[:, 0]) < 0.0235) & (c.uv[:, 1] < -0.32))[0]; b = np.where(c.of("frontR"))[0]; t = cKDTree(c.uv[b]); at = lambda q: c.weld[b[t.query(q)[1]]]; q = c.uv[a]; h = c.h * 1.6; m = np.where(q[:, 0] > 0, -h, h); r = np.stack([c.weld[a], at(q), at(q + np.c_[m, 0 * m]), at(q + [0, h])], 1); f = m < 0; r[f] = r[f][:, [0, 1, 3, 2]]; return i4(r[(r[:, 1] != r[:, 2]) & (r[:, 1] != r[:, 3]) & (r[:, 2] != r[:, 3])])


def jacket_soft(pc, mid, names):
    k = np.ones(len(pc)); u, v = mid.T; col = pc == names.index("collar"); k = np.where(col, np.where(np.abs(v - 0.034) < 0.007, 0.3, 22.0), k); fr = np.isin(pc, [names.index("frontL"), names.index("frontR")]); k = np.where(fr & (np.abs(u) < 0.024), 7.0, k); body = np.isin(pc, [names.index(n) for n in ("frontL", "frontR", "back")]); k = np.where(body & (v < -0.665), 8.0, k); return np.where(np.isin(pc, [names.index("cuffL"), names.index("cuffR")]), 4.0, k)


def make(name, h, X=None):
    c = K.Cut(name, h); X = c.sew(K.hang(c)) if X is None else c.take(*X)
    if name == "trousers": o = Cloth(c, X, 0.55, 900, 160, 2.2e-5, h * 0.80, soft=lambda pc, m: np.where(m[:, 1] > -0.045, 6.0, np.where(m[:, 1] < -0.985, 4.0, 1.0)), shrink=lambda pc, m, d: np.where((m[:, 1] > -0.04) & (np.abs(d[:, 0]) > 0.6), 0.985, 1.0))
    elif name == "shirt": o = Cloth(c, X, 0.36, 70, 34, 6.0e-6, h * 0.75, soft=lambda pc, m: np.where(pc == c.names.index("band"), 5.0, 1.0))
    else:
        n = c.names
        def shrink(pc, m, d): cf = np.isin(pc, [n.index("cuffL"), n.index("cuffR")]); bd = np.isin(pc, [n.index(q) for q in ("frontL", "frontR", "back")]); return np.where(cf & (np.abs(d[:, 0]) > 0.6), 0.93, np.where(bd & (m[:, 1] < -0.668) & (np.abs(d[:, 0]) > 0.6), 0.955, 1.0))
        o = Cloth(c, X, 0.40, 700, 120, 1.2e-5, h * 0.80, soft=lambda pc, m: jacket_soft(pc, m, n), shrink=shrink); o.s, o.sl = snaps(c); o.sl[:] = o.fat * 1.1; o.lay = lapped(c); fl = c.of('frontL'); y = np.zeros(len(c.uv)); y[fl] = 0.0055 * ramp(c.uv[fl, 0], 0.075, 0.030); o.lift = f4(c.sew(y[:, None])[:, 0])
    return o


class Track:
    """Remembers where a finished garment was in each frame, so that the next one can lie on it."""
    def __init__(self, T): self.T, self.f = T, []
    def add(self, x): self.f.append(x.copy())
    def hull(self, i, **k): return Hull(self.f[i], self.T, **k)


def carry(x, W, a, b):
    """How far the bones would carry points x, that go with bones W, from pose a to pose b."""
    A, B = S.bones(*a), S.bones(*b); o = np.zeros_like(x)
    for i, n in enumerate(S.NAMES):
        w = W[:, i]; k = w > 1e-4
        if k.any(): (Ra, r, ja), (Rb, _, jb) = A[n], B[n]; o[k] += w[k, None] * ((x[k] - ja) @ (Rb @ Ra.T).T + jb - x[k])
    return o


def goes_with(o, man, rest):
    """Which bones each point of a garment lies on: sleeves ask the arm, the rest asks the trunk and legs."""
    from scipy.spatial import cKDTree
    c = o.cut; N = S.NAMES; arm = sum(man.W[:, N.index(b + n)] for b in ("up", "fore", "turn", "hand") for n in "LR"); W = np.zeros((o.n, len(N))); sl = np.zeros(o.n, bool)
    if c.name == "jacket": sl[np.unique(c.weld[c.of("sleeveL", "sleeveR", "cuffL", "cuffR")])] = True
    for m, v in ((sl, arm > 0.25), (~sl, arm < 0.5)):
        if m.any(): v = np.where(v)[0]; _, i = cKDTree(rest[v]).query(o.x[m], k=6); W[m] = man.W[v[i]].mean(1)
    e = o.e; d = np.bincount(e.ravel(), minlength=o.n)[:, None]
    for _ in range(25): s = np.zeros_like(W); np.add.at(s, e[:, 0], W[e[:, 1]]); np.add.at(s, e[:, 1], W[e[:, 0]]); W = 0.5 * W + 0.5 * s / d
    return W / W.sum(1, keepdims=True)


def ways(pose, man, n, settle):
    """The man, frame by frame, from standing with his arms out into the pose."""
    a, b = S.place("rest"), S.place(pose)
    if not pose.startswith("seat"): m = S.place("lift"); return [S.glide(a, m, float(k)) for k in S.ease(np.linspace(0, 1, n // 2 + 1))[1:]] + [S.glide(m, b, float(k)) for k in S.ease(np.linspace(0, 1, n - n // 2 + 1))[1:]] + [b] * settle
    return [S.glide(a, b, float(k)) for k in S.ease(np.linspace(0, 1, n + 1))[1:]] + [b] * settle


class Strip:
    """A length of webbing as if it were a cut piece."""
    def __init__(self, line, wide, step):
        n = max(4, round(K.long(np.c_[np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))], 0 * line[:, 0]]) / step)); m = 9; self.names, self.h = ["belt"], step; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; t = np.linspace(0, s[-1], n + 1); self.mid = np.stack([np.interp(t, s, line[:, i]) for i in range(3)], 1); a = np.linspace(-0.5, 0.5, m) * wide; self.uv = np.stack(np.meshgrid(t, a, indexing="ij"), -1).reshape(-1, 2); g = np.arange((n + 1) * m).reshape(n + 1, m); self.tri = np.concatenate([np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:]], -1).reshape(-1, 3), np.stack([g[:-1, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 3)]); self.T = self.tri; self.n = len(self.uv); self.weld = np.arange(self.n); self.piece = np.zeros(self.n, int); self.rows, self.m, self.a = n + 1, m, a
    def flat(self): return np.c_[self.uv, 0 * self.uv[:, 0]], np.c_[self.uv, 0 * self.uv[:, 0]]


GUIDE, BUCKLE, ANCHOR = V(-0.644, 0.268, 1.206), V(-0.124, 0.318, 0.512), V(-0.655, 0.345, 0.375)
def strap(body, man, trouser):
    """The seat belt, pulled tight over him: from the pillar over his right shoulder to the buckle by his left hip, and back across the lap."""
    parts = []; trunk = Hull(body, man.part["trunk"], thick=0.0085, mu=0.02); leg = Hull(trouser.f[-1], trouser.T, thick=0.0060, mu=0.02)
    for way, ends, tight in (((GUIDE, V(-0.52, 0.20, 1.135), V(-0.44, 0.02, 1.04), V(-0.34, -0.10, 0.86), V(-0.20, -0.02, 0.66), V(-0.115, 0.17, 0.56), BUCKLE), None, 0.86), ((BUCKLE + V(0.0, -0.008, -0.004), V(-0.10, 0.12, 0.60), V(-0.24, -0.03, 0.70), V(-0.36, -0.05, 0.70), V(-0.49, -0.02, 0.69), V(-0.61, 0.13, 0.60), ANCHOR), None, 0.86)):
        w = np.array(way); from scipy.interpolate import CubicSpline; t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(w, axis=0), axis=1))]; line = CubicSpline(t, w)(np.linspace(0, t[-1], 200)); c = Strip(line, 0.046, 0.0062); d = np.gradient(c.mid, axis=0); d = unit(d); out = unit(c.mid - V(-0.36, 0.22, 0) * [1, 1, 0] - c.mid * [0, 0, 1] + V(0, 0, 0.12) * (c.mid[:, 2:] > 0.98)); e = unit(np.cross(out, d)); X = (c.mid[:, None] + c.a[None, :, None] * e[:, None]).reshape(-1, 3)
        o = Cloth(c, X, 0.5, 6000, 1500, 3.0e-4, 0.004); o.l = o.l.copy(); dv = np.abs(c.uv[o.e[:, 0], 0] - c.uv[o.e[:, 1], 0]); o.l *= np.where(dv > 1e-6, tight, 1.0).astype(F4); o.selfhit, o.gravity, o.damp, o.push = 0, 0, 14, 0.0008; g = np.arange(c.n).reshape(c.rows, c.m); o.w[g[0]] = 0; o.w[g[-1]] = 0
        side = {0: unit(V(0.25, 1.0, 0.0)), 1: unit(V(0.1, 1.0, 0.25))}[len(parts)]; end = unit(V(0, 1, 0.12))
        if len(parts) == 0: o.x[g[0]] = f4(GUIDE + c.a[:, None] * -unit(V(0.1, 1, 0))); o.x[g[-1]] = f4(BUCKLE + c.a[:, None] * 0.55 * -unit(V(0, 0.95, -0.25)))
        else: o.x[g[0]] = f4(BUCKLE + V(0.004, 0, -0.004) + c.a[:, None] * 0.55 * unit(V(0, 0.8, 0.6))); o.x[g[-1]] = f4(ANCHOR + c.a[:, None] * unit(V(0, 0.9, -0.44)))
        o.h0, o.h1 = o.x.copy(), o.x.copy(); hs = [trunk, leg]
        along = dv > 1e-6
        for k in range(420):                                 # drawn in until it pulls, as the reel would
            o.step(hs, 1, sub=60, fresh=10); d_ = np.linalg.norm(o.x[o.e[:, 0]] - o.x[o.e[:, 1]], axis=1) / o.l
            if k > 60 and k % 3 == 0 and np.median(d_[along]) < 1.006 and k < 360: o.l[along] *= 0.994
        x = o.x.astype(float); n = np.zeros_like(x); T = c.T; q = np.cross(x[T[:, 1]] - x[T[:, 0]], x[T[:, 2]] - x[T[:, 0]]); [np.add.at(n, T[:, i], q) for i in range(3)]; n = unit(n); mid = x.mean(0); n *= np.sign(np.sum(n * unit(x - V(-0.36, 0.22, 0) - x * [0, 0, 1]), 1).mean()); fl = np.sum(q.mean(0) * n.mean(0)) < 0; T = T[:, ::-1] if fl else T; print("belt", o.strain()); parts.append((x, T, c.uv, n))
    trunk.free(); leg.free(); b = len(parts[0][0]); return dict(x=np.vstack([p[0] for p in parts]), T=np.vstack([parts[0][1], parts[1][1] + b]), uv=np.vstack([parts[0][2], parts[1][2] + [0, 0.1]]), out=np.vstack([p[3] for p in parts]))


def pocket_hand(man, now):
    """The loosely closed hand in his pocket, as the cloth feels it: one smooth lump."""
    from scipy.spatial import ConvexHull
    v = now[np.unique(man.part["handL"])]; c = np.median(v, 0); w = S.place("stand")[0]["wristL"]; a = unit(c - w); t = (v - w) @ a; v = v[t < 0.135]; h = ConvexHull(v); P, T = v, h.simplices.copy(); m = P[h.vertices].mean(0); n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); f = np.sum(n * (P[T].mean(1) - m), 1) < 0; T[f] = T[f][:, ::-1]; P, T = split(P, T, 0.007); u, T = np.unique(T, return_inverse=True); P = P[u]; T = T.reshape(-1, 3); e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); d = np.bincount(e.ravel(), minlength=len(P))[:, None]
    for _ in range(12): s = np.zeros_like(P); np.add.at(s, e[:, 0], P[e[:, 1]]); np.add.at(s, e[:, 1], P[e[:, 0]]); P = 0.5 * P + 0.5 * s / d
    return P, T


def ground(): return np.array([[-3, -3, 0.0], [3, -3, 0.0], [3, 3, 0.0], [-3, 3, 0.0]]), np.array([[0, 1, 2], [0, 2, 3]])


def fall(pose, quick=False):
    t0 = time.time(); man = Man(); rest = man.at(S.place("rest")); seated = pose.startswith("seat"); say = lambda *a: print(*a, f"{time.time() - t0:.0f}s", flush=True); out = {}
    H = 0.0085 if quick else 0.0048; path = ways(pose, man, 80, 75); body = [man.at(p) for p in path]; say("man", len(rest))
    shoes = [man.boots(p) for p in path]; chair = belt = None
    if seated: sp, st = seat_shape(); sp, st = split(sp, st, 0.016); sq, _ = press(sp, st, body[-1], man.T, 0.0135); chair = (sp, sq, st); out.update(seat0=sp, seat1=sq, seatT=st); say("seat pressed by", np.abs(sq - sp).max().round(3))
    if "hang" in sys.argv: seated = False
    fp, ft = ground(); tracks = {}
    def surfaces(kind, start):
        """Hulls for one garment, and what moves them each frame."""
        part = man.part; hs = {}
        def h(n, P, T, **k): hs[n] = Hull(P, T, **k)
        if kind == "trousers": h("body", rest, part["legs"], thick=0.0026, mu=0.30); [h("boot" + n, bt, man.bootT if n == "R" else man.bootT[:, ::-1], thick=0.0030, mu=0.35) for n, bt in zip("LR", man.boots(S.place("rest")))]
        elif kind == "shirt": h("body", rest, np.vstack([part["trunk"]]), thick=0.0012, mu=0.40, stick=60.0)
        else:
            h("trunk", rest, part["bare"], thick=0.0036, mu=0.25, stick=26.0)
            for n in "LR": h("hand" + n, rest, part["hand" + n], thick=0.0035, mu=0.3)
            if not seated: h("core", rest, part["trunk"], thick=0.0036, mu=0.25, stick=26.0); pk = pocket_hand(man, body[-1]); h("pocket", pk[0], pk[1], thick=0.0045, mu=0.2)
            for n in "LR": h("arm" + n, rest, part["arm" + n], thick=0.0036, mu=0.30, stick=26.0)
            for g in ("shirt", "trousers"): h(g, tracks[g].f[0], tracks[g].T, thick=0.0030, mu=0.30, stick=26.0 if g == "shirt" else 0.0)
        if seated and kind == "jacket": h("belt", belt["x"] + belt["out"] * 0.13, belt["T"][:, ::-1], thick=0.0022, mu=0.30, edge=0.003)
        if seated and kind == "shirt": h("belt", belt["x"] + belt["out"] * 0.13, belt["T"][:, ::-1], thick=0.0068, mu=0.05, edge=0.006)
        if seated: far = V(0, 0.30, -0.35); h("seat", chair[1] + far, chair[2], thick=0.0028, mu=0.55)
        else: h("floor", fp, ft, thick=0.002, mu=0.6)
        def go(i):                                           # i: frame of the path, -1 while he still stands
            a, b = (rest, rest) if i < 0 else (body[i - 1] if i else rest, body[i])
            for n, x in hs.items():
                if n in ("shirt", "trousers"): f = tracks[n].f; x.move(f[i if i >= 0 else 0], f[i + 1 if i >= 0 else 0])
                elif n == "seat":
                    q = lambda j: chair[1] + V(0, 0.30, -0.35) * (1 - float(ramp(j, 45, 80))); x.move(q(i - 1), q(i))
                elif n == "belt": q = lambda j: belt["x"] + belt["out"] * 0.13 * (1 - float(ramp(j, 82, 118))); x.move(q(i - 1), q(i))
                elif n[:4] == "boot": z = "LR".index(n[4]); x.move(shoes[max(i, 0) - 1][z] if i > 0 else shoes[-1 if i < 0 else 0][z] if i == 0 else man.boots(S.place("rest"))[z], shoes[i][z] if i >= 0 else man.boots(S.place("rest"))[z])
                elif n == "pocket": q = lambda j: V(-0.085, 0.02, 0) * (1 - float(ramp(j, 84, 125))); x.move(pk[0] + q(i - 1), pk[0] + q(i)); x.thick = 0.0045 if i >= 84 else -0.5
                elif n != "floor": x.move(a, b)
            if "belt" in hs: hs["belt"].thick = (0.0022 if kind == "jacket" else 0.0068) if i >= 82 else -0.5   # it is not there until he has sat down
            if "seat" in hs: hs["seat"].mu = 0.08 if i < 84 else 0.55
        return hs, go
    for g in ("trousers", "shirt", "jacket"):
        if g == "shirt" and seated: belt = strap(body[-1], man, tracks["trousers"]); out.update(belt_x=belt["x"], belt_T=belt["T"], belt_uv=belt["uv"], belt_out=belt["out"]); say("belt")
        o = make(g, H if g != "shirt" else H * 0.95); c = o.cut; hs, go = surfaces(g, rest); names = list(hs); bit = lambda *n: sum(1 << names.index(x) for x in n if x in names)
        if g == "jacket":
            m = np.zeros(o.n, np.uint32); al = bit("trunk", "shirt", "trousers", "seat", "floor")
            for p in c.names: q = np.unique(c.weld[c.of(p)]); m[q] |= al | (bit("handL", "handR", "belt") if p in ("frontL", "frontR") else bit("belt") if p == "back" else 0)
            if seated: k = c.of("frontL", "frontR", "back") & (np.abs(c.uv[:, 0]) > 0.17) & (c.uv[:, 1] < -0.52); q = np.unique(c.weld[k]); m[q] &= ~np.uint32(bit("belt"))   # beside the buckle the hem hangs free
            if not seated:
                for p in c.names: q = np.unique(c.weld[c.of(p)]); m[q] = bit("arm" + p[-1]) if p[:-1] in ("sleeve", "cuff") else bit("core", "shirt", "trousers", "handR" if p != "collar" else "core")
                for n in "LR": q = np.unique(c.weld[c.of("sleeve" + n) & (c.uv[:, 1] > -0.16)]); m[q] |= bit("core")
            if not seated:                                   # the left hand goes into the jacket pocket: the front hangs over the hand, and the arm does not press on it
                q = np.unique(c.weld[c.of("frontL")]); m[q] = bit("core", "shirt", "trousers", "pocket"); y = np.ones(len(c.uv)); y[c.of("cuffL")] = -1; y[c.of("sleeveL") & (c.uv[:, 1] < -0.50)] = -1; o.fatk = f4(c.sew(y[:, None])[:, 0])
            o.meets = m
            y = c.sew(np.c_[np.where(c.of("collar"), 0.1, np.where(c.of("cuffL", "cuffR"), 0.4, np.where(c.of("sleeveL", "sleeveR"), np.interp(c.uv[:, 1], [-0.64, -0.40, -0.15, 0], [0.5, 0.35, 0.8, 1.0]), np.interp(c.uv[:, 1], [-0.69, -0.45, -0.22, 0], [0.05, 0.2, 0.7, 1.0]))))]); o.cling = f4(y[:, 0])
        if g == "trousers": w = np.unique(np.r_[c.on("frontL.waist"), c.on("frontR.waist"), c.on("backL.waist"), c.on("backR.waist")]); o.hold[w] = 0.02; o.h0 = o.x.copy(); o.h1 = o.x.copy()
        go(-1); o.gravity, o.selfhit, o.damp, o.push, o.vmax = 0, 0, 30, 0.0015, 1.5; o.step(list(hs.values()), 25)
        o.gravity, o.damp, o.push = 9.81, 8, 0.0008; o.step(list(hs.values()), 25); o.selfhit = 1; o.step(list(hs.values()), 30); say(g, "hung", o.strain())
        if g == "trousers":                                 # the waistband goes where his waist goes
            from scipy.spatial import cKDTree; _, i = cKDTree(rest).query(o.x[w]); lead = (w, o.x[w].astype(float), man.W[i])
        gw = goes_with(o, man, rest)
        if g == "jacket": q = np.unique(c.weld[c.of("cuffL", "cuffR")]); w = np.where(np.isin(S.NAMES, ["handL", "handR"]))[0]; W_ = gw[q].copy(); W_[:, w] *= 0.0; lead = (q, o.x[q].astype(float), W_ / W_.sum(1, keepdims=True)); o.hold[q] = 0.09 / (24 if quick else 90)
        out[g + "_hung"] = o.x.copy(); tr = tracks[g] = Track(o.T); tr.add(o.x); o.damp, o.vmax = 4, 6
        for i in range(len(path)):
            go(i)
            if g != "shirt": o.h0 = o.h1.copy() if i else o.x.copy(); o.h1 = o.h0.copy(); o.h1[lead[0]] = S.skin(lead[1], lead[2], *path[i])
            o.drift[:] = carry(o.x.astype(float), gw, path[i - 1] if i else S.place("rest"), path[i]) if i < 80 else 0
            if g == "jacket" and 80 <= i < 100:             # the two snaps he left open: the fronts fall apart
                if i == 80: y = np.zeros(len(c.uv)); k = [ramp(c.uv[:, 1], -0.35, -0.12) * ramp(sg * c.uv[:, 0], 0.13, 0.03) * c.of(p) * sg for p, sg in (("frontL", 1), ("frontR", -1))]; y = c.sew((k[0] + k[1])[:, None]); R = path[-1][1]["chest"]
                o.drift[:] = y * 0.0030 * (R @ V(1, -0.05, 0))
            if i == 80: o.damp = 8
            o.step(list(hs.values()), 1, sub=24 if quick else 90, fresh=6 if quick else 15); tr.add(o.x)
        say(g, "fell", o.strain()); out.update({g + "_x": o.x.copy(), g + "_h": np.array(c.h)}); [h.free() for h in hs.values()]
    if "film" in sys.argv: np.savez(WORK / "film.npz", **{f"f{i}": tracks["jacket"].f[i + 1] for i in range(0, len(path), 8)}, **{f"b{i}": body[i] for i in range(0, len(path), 8)}, T=o.T, bT=man.T, s=o.s)
    [out.update({"boot" + n: x, "bootT" + n: man.bootT if n == "R" else man.bootT[:, ::-1]}) for n, x in zip("LR", shoes[-1])]; out["body"], out["bodyT"] = body[-1], man.T; np.savez(WORK / f"coarse_{pose.replace(' ', '_')}.npz", **out); say("coarse", pose)


if __name__ == "__main__":
    for p in [a for a in sys.argv[1:] if a not in ("quick", "film", "hang")]: fall(p, "quick" in sys.argv)
