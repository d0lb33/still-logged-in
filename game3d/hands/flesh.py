"""Soft flesh on hard bones. The hand is filled with little blocks; bones and nails hold the blocks next to them, everything else keeps its shape and its volume as well as it
can, folds stop where flesh meets flesh, and nothing goes into what is being held. Flesh(who).solve(...) gives the skin; bind() turns it into offsets for the engine."""
import sys, time
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, diags
from scipy.spatial import cKDTree
from scipy.ndimage import label
sys.path.insert(0, str(Path(__file__).parent)); from rig import *


class Flesh:
    def __init__(s, who, h=2.4, cut=-34):
        d = np.load(OUT / f"rig_{who}.npz"); s.who = who; s.G, s.V, s.F, s.J, s.R, s.W, s.tip, s.own = d["G"], d["V"], d["F"], d["J"], d["R"], d["W"], dict(zip(DIG, d["tip"])), d["own"]; s.N = tangent(s.V, s.G)[0]; s.h = h; V = s.V
        lo = V.min(0) - 2 * h; lo[2] = cut - 2 * h; n = np.ceil((V.max(0) + 2 * h - lo) / h).astype(int); wall = np.zeros(n, bool)
        q = V[s.F]; pts = np.concatenate([(q * w[None, :, None]).sum(1) for w in [np.outer([1 - a, a], [1 - b, b]).ravel()[[0, 1, 3, 2]] for a in (0, 0.33, 0.66, 1) for b in (0, 0.33, 0.66, 1)]]); pts = pts[pts[:, 2] > cut - h]; k = ((pts - lo) / h).astype(int); wall[tuple(k.T)] = True; wall[:, :, : int((cut - lo[2]) / h)] = False
        base = int((cut - lo[2]) / h); shut = wall.copy(); shut[:, :, base - 1] = True; lab, m = label(~shut); out = lab == lab[0, 0, -1]; cell = ~out; cell[:, :, :base] = False; s.cells = np.argwhere(cell); c = s.cells
        cor = A([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)]); idx = np.ravel_multi_index((c[:, None] + cor).reshape(-1, 3).T, n + 1).reshape(-1, 8); used, inv = np.unique(idx, return_inverse=True); s.C = inv.reshape(-1, 8); s.X = np.stack(np.unravel_index(used, n + 1), 1) * h + lo; s.n = len(used); s.lo = lo; s.cellat = np.full(n, -1); s.cellat[tuple(c.T)] = np.arange(len(c))
        t0 = A([[0, 3, 5, 6], [1, 0, 3, 5], [2, 0, 3, 6], [4, 0, 5, 6], [7, 3, 5, 6]]); t1 = A([[1, 2, 4, 7], [0, 1, 2, 4], [3, 1, 2, 7], [5, 1, 4, 7], [6, 2, 4, 7]]); odd = c.sum(1) % 2 == 1; T = np.concatenate([s.C[~odd][:, t0].reshape(-1, 4), s.C[odd][:, t1].reshape(-1, 4)]); D = s.X[T[:, 1:]] - s.X[T[:, :1]]; s.T = T; Di = np.linalg.inv(D); s.vol = np.abs(np.linalg.det(D)) / 6 / h ** 3 * 6
        g = np.concatenate([-Di.sum(2, keepdims=True), Di], 2)                                         # [t, 3, 4]: F_ij = sum_k x_k,i g_j,k
        m_ = len(T); rows = np.repeat(np.arange(m_ * 3).reshape(m_, 3), 4, 1).reshape(m_, 3, 4); s.g = csr_matrix((g.ravel(), (rows.ravel(), np.repeat(T[:, None], 3, 1).ravel())), (3 * m_, s.n)); s.w = np.repeat(s.vol * h * h, 3); s.K = (s.g.T @ diags(s.w) @ s.g).tocsr()
        # nodes follow the bones the skin nearest them follows, to start with
        d_, i = cKDTree(V).query(s.X, k=6); w = 1 / (d_ + 1.0); w /= w.sum(1, keepdims=True); s.WX = (s.W[i] * w[..., None]).sum(1)
        s.B = s.embed(V[V[:, 2] > cut + h]); s.on = np.where(V[:, 2] > cut + h)[0]; s.bones(); print("flesh", who, len(c), "blocks", len(T), "tets", len(s.held), "nodes held by bone")

    def embed(s, P):
        q = (P - s.lo) / s.h; k = np.floor(q).astype(int); c = s.cellat[tuple(k.T)]
        if (c < 0).any(): _, i = cKDTree(s.cells + 0.5).query(q[c < 0]); c[c < 0] = i
        f = q - s.cells[c]; w = np.stack([(f[:, 0] if x else 1 - f[:, 0]) * (f[:, 1] if y else 1 - f[:, 1]) * (f[:, 2] if z else 1 - f[:, 2]) for x in (0, 1) for y in (0, 1) for z in (0, 1)], 1); r = np.repeat(np.arange(len(P)), 8); return csr_matrix((w.ravel(), (r, s.C[c].ravel())), (len(P), s.n))

    def bones(s):
        X, J, R = s.X, s.J, s.R; own = np.full(s.n, -1); w = np.zeros(s.n)
        def rod(b, a, e, r, k=1.0):
            t = np.clip(((X - a) @ (e - a)) / ((e - a) @ (e - a)), 0, 1); d = np.linalg.norm(X - a - t[:, None] * (e - a), axis=1); on = (d < r) & (own < 0); own[on] = b; w[on] = k
        for d in DIG:
            b = FIRST[d]; e = [J[b], J[b + 1], J[b + 2], s.tip[d]]; th = 1.25 if d == "thumb" else (0.85 if d == "little" else 1.0)
            for j in range(3):
                z = R[b + j][:, 2]; y = R[b + j][:, 1]; L = np.linalg.norm(e[j + 1] - e[j]); up = (0.8, 1.0, 1.4)[j]
                rod(b + j, e[j] + z * 4 + y * up, e[j] + z * (L - (4 if j < 2 else 8)) + y * (up if j < 2 else 1.0), (4.0, 3.5, 2.9)[j] * th)
            # the nail: the skin under it is fixed to the last bone
            z, y, x = R[b + 2][:, 2], R[b + 2][:, 1], R[b + 2][:, 0]; L = np.linalg.norm(s.tip[d] - J[b + 2]); q = (X - J[b + 2]); on = (q @ z > 0.42 * L) & (q @ z < L - 2.0) & (q @ y > 2.3 * th) & (np.abs(q @ x) < 5.2 * th) & (np.linalg.norm(q, axis=1) < L + 8) & (own < 0); own[on] = b + 2; w[on] = 1.0
        for b, k in ((2, 13), (3, 16)): rod(b, J[b] + s.R[b][:, 2] * 8, J[k] - s.R[b][:, 2] * 5, 3.6)
        for k in (7, 10): rod(1, J[1] + 0.35 * (J[k] - J[1]), J[k] - unit(J[k] - J[1]) * 5, 3.8)
        rod(1, A([-12.0, 0, 14]), A([12.0, 0, 14]), 7.0); rod(0, J[1] + A([-9.0, 0, 0]) - s.R[0][:, 2] * 10, J[1] + A([-9.0, 0, 0]) - s.R[0][:, 2] * 60, 6.0); rod(0, J[1] + A([9.0, 0, 0]) - s.R[0][:, 2] * 10, J[1] + A([9.0, 0, 0]) - s.R[0][:, 2] * 60, 6.0)
        low = (X[:, 2] < -28) & (own < 0); own[low] = 0; w[low] = 1; s.held = np.where(own >= 0)[0]; s.by = own[s.held]; s.kh = w[s.held] * 60

    def folds(s, M, t, ang):
        """At a bent joint the two sides meet on the plane that halves the bend: points of each side, and that plane."""
        o = []; V = s.V[s.on]
        for d in DIG:
            for j in range(3):
                b = FIRST[d] + j
                if d == "thumb" and j == 0: continue
                if ang[b] < 14: continue
                p = PARENT[b]; q = (V - s.J[b]) @ s.R[b]; mine = s.own[s.on][:, DIG.index(d)] if j else (s.own[s.on][:, DIG.index(d)] | ((np.abs(q[:, 0]) < 10) & (s.W[s.on][:, [b, p]].sum(1) > 0.6))); pad = mine & (q[:, 1] < -2.0) & (np.abs(q[:, 2]) < 17)
                C = M[b] @ s.J[b] + t[b]; X = M[b] @ s.R[b][:, 0]; zp = M[p] @ s.R[b][:, 2]; zd = M[b] @ s.R[b][:, 2]; zp = zp - X * (X @ zp); n = unit(zp + zd)                         # points beyond the joint stay on its + side
                for side in (1, -1): i = np.where(pad & (q[:, 2] * side > 0))[0]; o.append((i, C, n * side))
        return o

    def beside(s, M, t):
        """Neighbouring digits press flat against each other: each point stays on its own finger's side."""
        if not hasattr(s, "rad"): from grip import Grip; s.rad = Grip(s.who).rad; s.off = {d: np.where(s.own[s.on][:, k] & ((s.V[s.on] - s.J[FIRST[d]]) @ s.R[FIRST[d]][:, 2] > (20 if d != "thumb" else 45)))[0] for k, d in enumerate(DIG)}
        at = lambda j, p: M[j] @ p + t[j]; E = {d: A([at(FIRST[d] + j, s.J[FIRST[d] + j]) for j in range(3)] + [at(FIRST[d] + 2, s.tip[d] - s.R[FIRST[d] + 2][:, 2] * s.rad[d][2])]) for d in DIG}
        def near(P, d):
            best = np.full(len(P), 1e9); q = np.zeros_like(P); r = np.zeros(len(P))
            for j in range(3): a, b = E[d][j], E[d][j + 1]; u = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); c = a + u[:, None] * (b - a); l = np.linalg.norm(P - c, axis=1); k = l < best; best[k] = l[k]; q[k] = c[k]; r[k] = s.rad[d][j]
            return best, q, r
        o = []
        for a, b in (("index", "middle"), ("middle", "ring"), ("ring", "little"), ("thumb", "index"), ("thumb", "middle")):
            gap = min(np.linalg.norm(E[a][i] + u * (E[a][i + 1] - E[a][i]) - E[b][j] - v * (E[b][j + 1] - E[b][j])) for i in range(1, 3) for j in range(3) for u in (0, .33, .66, 1) for v in (0, .33, .66, 1))
            if gap < 26: o += [(a, b), (b, a)]
        def f(y):
            dep = np.zeros(len(y)); way = np.zeros_like(y)
            for a, b in o:
                i = s.off[a]; i = i[(np.abs(y[i] - E[b].mean(0)).max(1) < 60)]; dB, qB, rB = near(y[i], b); k = dB < rB * 1.3; i, dB, qB, rB = i[k], dB[k], qB[k], rB[k]
                if len(i): dA, _, rA = near(y[i], a); e = (dA / rA - dB / rB) / (1 / rA + 1 / rB) + 0.05; k = e > dep[i]; dep[i[k]] = e[k].clip(0, 4); way[i[k]] = unit(y[i[k]] - qB[k])
            return dep, way
        return f if o else None

    def solve(s, T, root=None, ang=None, things=(), its=36, tight=30.0, start=None, say=False, squash=1.0):
        """T: each joint's turn. things: functions p -> (depth inside, way out) in the hand's space. Returns the skin [all points]; points above the cut follow the forearm."""
        M, t = world(s.J, T, root); x = skin(s.X, s.WX, M, t) if start is None else start.copy(); goal = np.einsum("nij,nj->ni", M[s.by], s.X[s.held]) + t[s.by]; Hd = csr_matrix((np.sqrt(s.kh), (np.arange(len(s.held)), s.held)), (len(s.held), s.n)); K0 = s.K + Hd.T @ Hd; r0 = Hd.T @ (np.sqrt(s.kh)[:, None] * goal); folds = s.folds(M, t, ang if ang is not None else np.zeros(19)); m = len(s.T); act = None; nb = s.beside(M, t); things = list(things) + ([nb] if nb else [])
        for it in range(its):
            F = (s.g @ x).reshape(m, 3, 3).transpose(0, 2, 1); U, S, Vt = np.linalg.svd(F); flip = np.linalg.det(U) * np.linalg.det(Vt) < 0; S[flip, 2] *= -1; U[flip, :, 2] *= -1; S[flip, 2] *= 1
            S = np.abs(S) * np.where(np.arange(3) == 2, np.where(flip, -1, 1)[:, None], 1); g = S.clip(0.35, 2.2)
            for _ in range(3): c = g.prod(1) - 1; d = A([g[:, 1] * g[:, 2], g[:, 0] * g[:, 2], g[:, 0] * g[:, 1]]).T; g = (g - (c / (d * d).sum(1))[:, None] * d).clip(0.3, 2.5)
            g = 1 + 0.75 * (g - 1); P = np.einsum("nij,nj,njk->nik", U, g, Vt)                         # three parts keep the volume, one part keep the shape
            rhs = s.g.T @ (s.w[:, None] * P.transpose(0, 2, 1).reshape(-1, 3)) + r0; K = K0
            if it >= 3 and (folds or things):
                y = s.B @ x; aim = np.zeros_like(y); hit = np.zeros(len(y), bool)
                for i, C, n in folds: e = (y[i] - C) @ n - 0.12; k = i[e < 0]; aim[k] = y[k] - e[e < 0][:, None] * n; hit[k] = True
                for f in things: dep, way = f(y); k = dep > 0; aim[k] = y[k] + way[k] * dep[k][:, None]; hit |= k
                if act is not None: still = act & ~hit; aim[still] = y[still]; hit |= still * (it % 6 != 0)
                act = hit.copy(); i = np.where(hit)[0]
                if len(i): B = s.B[i]; K = K0 + tight * 0.05 * (B.T @ B); rhs = rhs + tight * 0.05 * (B.T @ aim[i])
            pre = 1 / K.diagonal()[:, None]; r = rhs - K @ x; z = pre * r; p = z; rz = (r * z).sum(0)
            for _ in range(45): Kp = K @ p; a = rz / ((p * Kp).sum(0) + 1e-20); x = x + a * p; r = r - a * Kp; z = pre * r; new = (r * z).sum(0); p = z + new / (rz + 1e-20) * p; rz = new
        s.x = x; O = skin(s.V, s.W, M, t); y = s.B @ x; O[s.on] = y; s.M, s.t = M, t; return O

    def hold(s, kind, q, its=40, wrist=(0, 0, 0), more=None):
        """The skin in a grip from grip.py. more: changes to its fingers."""
        from grip import SDF, Grip
        s.gr = getattr(s, "gr", None) or Grip(s.who); h = dict(q["fingers"]); h.update(more or {}); T, ang = s.gr.B(h, q["cup"]); W1 = wrist if np.ndim(wrist) == 2 else about((1, 0, 0), rad(wrist[0])) @ about((0, 1, 0), rad(wrist[1])) @ about((0, 0, 1), rad(wrist[2])); T[1] = W1; R, p = A(q["R"]), A(q["at"]); sdf = SDF[dict(ear="phone", pick="phone", handle="bar", gear="knob").get(kind, kind)]
        def f(y): L = (y - p) @ R; d = sdf(L); k = np.where(d < 0.05)[0]; g = np.zeros_like(y); [g.__setitem__((k, c), (sdf(L[k] + 0.05 * np.eye(3)[c]) - sdf(L[k] - 0.05 * np.eye(3)[c])) / 0.1) for c in range(3)]; g[k] /= np.linalg.norm(g[k], axis=1, keepdims=True) + 1e-9; return np.where(d < 0.05, 0.05 - d, 0), g @ R.T
        return s.solve(T, root=(W1.T, np.zeros(3)), ang=ang, things=[f], its=its), T, ang        # the hand stays, the arm turns

    def bind(s, O, M, t):
        """The solved skin as offsets from the rest shape, before the bones move it."""
        Q = np.einsum("nb,bij->nij", s.W, M, optimize=True); v = np.linalg.solve(Q, (O - s.W @ t)[..., None])[..., 0]; d = v - s.V; z = s.V[:, 2]; d *= ease((z + 30) / 14)[:, None]; return s.smooth(d, 5)

    def smooth(s, d, n):
        if not hasattr(s, "S"): e = edges(s.F); k = len(s.V); S = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (k, k)).tocsr(); s.S = diags(1 / np.asarray(S.sum(1)).ravel()) @ S
        for i in range(n): d = d + 0.6 * (s.S @ d - d)
        return d


if __name__ == "__main__":
    f = Flesh(sys.argv[1] if len(sys.argv) > 1 else "jules"); o = {}
    B = dict(pip=[(i, 95) for i in (8, 11, 14, 17)] + [(6, 70)], fist=[(b, a) for d in DIG[1:] for b, a in zip(range(FIRST[d], FIRST[d] + 3), (75, 88, 55))] + [(6, 40), (5, 30)])
    for k, L in B.items():
        t0 = time.time(); T = np.tile(np.eye(3), (19, 1, 1)); ang = np.zeros(19)
        for b, a in L: T[b] = turn(f.R[b], a); ang[b] = a
        S = f.solve(T, ang=ang); M, t = f.M, f.t; d = f.bind(S, M, t); o["V_" + k + "_lbs"] = skin(f.V, f.W, M, t); o["V_" + k] = skin(f.V + d, f.W, M, t); o["F_" + k] = o["F_" + k + "_lbs"] = f.F; print(k, round(time.time() - t0, 1), "s, moved", np.linalg.norm(d, axis=1).max())
    np.savez(OUT / "t.npz", **o)
