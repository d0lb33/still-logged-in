"""From the fallen clothes to what the game draws. /opt/miniconda3/bin/python3 things/_sam_finish.py seat|stand|look|"seat talk" [quick] [mesh]      (a seat with a word after it: another position of the arms, for the folds; with mesh)
Meshes at two finenesses and the 4096 sheets (colour, normal, roughness, wetness), painted on the flat pattern pieces so that no thread is stretched. -> build/wardrobe/out/POSE/"""
import ctypes as C
import subprocess
import sys
import time

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import ConvexHull, cKDTree

import _sam_boots as B
import _sam_cut as K
import _sam_drape as D
import _sam_rig as S
from _sam_rig import V, ramp, unit

Image.MAX_IMAGE_PIXELS = None
WORK = S.WORK; SRC = S.ROOT / "things/_sam_draw.c"; LIB = WORK / "draw.dylib"
if not LIB.exists() or LIB.stat().st_mtime < SRC.stat().st_mtime: subprocess.run(["clang", "-O3", "-ffast-math", "-mcpu=native", "-shared", "-fblocks", "-o", str(LIB), str(SRC)], check=True)
L = C.CDLL(str(LIB)); f4, i4 = D.f4, D.i4; ptr = lambda a: a.ctypes.data_as(C.c_void_p)


def draw(n, T, px, a): a, T, px = f4(a), i4(T), f4(px); o = np.zeros((n, n, a.shape[1]), np.float32); m = np.zeros((n, n), np.uint8); L.draw(n, n, len(T), ptr(T), ptr(px), a.shape[1], ptr(a), ptr(o), ptr(m)); return o, m > 0


def lumps(n, s, seed, ax=1.0):
    """Soft noise in about -1..1 whose lumps are s pixels across (ax: longer along x)."""
    a, b = max(4, int(n / s) + 3), max(4, int(n / (s * ax)) + 3); g = np.random.default_rng(seed).random((a, b)).astype(np.float32) * 2 - 1; im = Image.fromarray(g).resize((max(n, int(b * s * ax)), max(n, int(a * s))), Image.BICUBIC); return np.asarray(im)[:n, :n] * 1.35


def normals(X, T):
    q = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); n = np.zeros_like(X, float)
    for i in range(3): np.add.at(n, T[:, i], q)
    return unit(n)


class Sheet:
    """Where each pattern piece lies on the sheet: one scale for all, pieces may lie on their side."""
    def __init__(s, boxes, size, edge=14):
        s.size, s.boxes, s.pad = size, {n: (np.array(a, float), np.array(b, float)) for n, (a, b) in boxes.items()}, edge / 2; wh = {n: b - a for n, (a, b) in s.boxes.items()}; s.w = {n: q[0] for n, q in wh.items()}
        def fit(k):
            used, o = [], {}
            for n in sorted(wh, key=lambda n: -max(wh[n])):
                best = None
                for turn in (False, True):
                    a, b = (wh[n][::-1] if turn else wh[n]) * k + edge
                    for y in sorted({0.0} | {u[1] + u[3] for u in used}):
                        if y + b > size: break
                        x = next((x for x in sorted({0.0} | {u[0] + u[2] for u in used}) if x + a <= size and all(x + a <= u[0] or x >= u[0] + u[2] or y + b <= u[1] or y >= u[1] + u[3] for u in used)), None)
                        if x is not None:
                            if best is None or y + b < best[1] + best[4]: best = (x, y, turn, a, b)
                            break
                if best is None: return None
                used.append((best[0], best[1], best[3], best[4])); o[n] = best[:3]
            return o
        lo, hi = 200.0, 9000.0
        for _ in range(24):
            m = (lo + hi) / 2; r = fit(m)
            if r: lo, s.at, s.scale = m, r, m
            else: hi = m
    def px(s, n, uv):
        x, y, turn = s.at[n]; q = (np.asarray(uv) - s.boxes[n][0]) * s.scale
        if turn: q = np.stack([q[..., 1], s.w[n] * s.scale - q[..., 0]], -1)
        return q + [x + s.pad, y + s.pad]
    def window(s, n):
        x, y, turn = s.at[n]; wh = s.boxes[n][1] - s.boxes[n][0]; a, b = (wh[::-1] if turn else wh) * s.scale; e = 5; return int(max(x + s.pad - e, 0)), int(max(y + s.pad - e, 0)), int(min(x + s.pad + a + e, s.size)), int(min(y + s.pad + b + e, s.size))
    def uv(s, n, X, Y): x, y, turn = s.at[n]; a, b = (X - x - s.pad) / s.scale, (Y - y - s.pad) / s.scale; return np.stack([s.w[n] - b, a] if turn else [a, b], -1) + s.boxes[n][0]


def ring_of(E): return np.vstack([c[:-1] for c in E.values()])


class Garment:
    def __init__(g, name, d, size, crop=None):
        g.name, g.size, g.trees = name, size, {}; g.hi = K.Cut(name, float(d[name + "_h"])); g.X, g.hung = d[name + "_x"].astype(float), d[name + "_hung"].astype(float); g.NX = normals(g.X, g.hi.T); boxes = {}; T = g.hi.T; e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
        for _ in range({"jacket": 4, "trousers": 3}.get(name, 1)): a = g.NX.copy(); [np.add.at(a, e[:, 0], g.NX[e[:, 1]] * 0.5)]; g.NX = unit(a)      # the folds stay, the facets of the reckoning go
        for p, E in g.hi.P.items(): q = np.vstack(list(E.values())); boxes[p] = (q.min(0), q.max(0))
        boxes.update(crop or {}); g.sheet = Sheet(boxes, size)
    def px(g, uv, piece):
        o = np.zeros((len(uv), 2))
        for i, n in enumerate(g.hi.names): m = piece == i; o[m] = g.sheet.px(n, uv[m])
        return o
    def find(g, uv, i):
        """Triangle and weights on the fine cloth of points of piece i."""
        c = g.hi; t = np.where(c.piece[c.tri[:, 0]] == i)[0]; A = c.uv[c.tri[t]]
        if i not in g.trees: g.trees[i] = cKDTree(A.mean(1))
        near = g.trees[i].query(uv, k=min(20, len(t)))[1]; q = uv[:, None]; a, b, d = (A[near][:, :, k] for k in range(3)); den = K.cr(b - a, d - a); u, v = K.cr(q - a, d - a) / den, K.cr(b - a, q - a) / den; k = (-np.minimum(np.minimum(u, v), 1 - u - v)).argmin(1); r = np.arange(len(uv)); u, v = u[r, k], v[r, k]; w = np.clip(np.stack([1 - u - v, u, v], 1), -0.3, 1.3); return c.T[t[near[r, k]]], w / w.sum(1, keepdims=True)
    def surf(g, uv, i): T, w = g.find(uv, i); return (g.X[T] * w[..., None]).sum(1), unit((g.NX[T] * w[..., None]).sum(1))
    def low(g, h, keep=None, fine=None):
        """The game's mesh: the same paper cut coarser, laid on the fine cloth."""
        c = K.Cut(g.name, h, fine) if fine else K.Cut(g.name, h); P, N = np.zeros((len(c.uv), 3)), np.zeros((len(c.uv), 3))
        for i in range(len(c.names)): m = c.piece == i; P[m], N[m] = g.surf(c.uv[m], i)
        return c, P, N, c.tri if keep is None else c.tri[keep(c)[c.tri].all(1)]


class Mesh:
    """Points, normals, picture uv, shade uv, triangles; made up piece by piece."""
    def __init__(m): m.q, m.n = [[], [], [], [], []], 0
    def add(m, P, N, t, F, l=None):
        P = np.asarray(P, float); t = np.broadcast_to(np.asarray(t, float), (len(P), 2)); l = t if l is None else np.broadcast_to(np.asarray(l, float), (len(P), 2))
        for a, b in zip(m.q, (P, np.asarray(N, float), t, l, np.asarray(F, int).reshape(-1, 3) + m.n)): a.append(b)
        m.n += len(P)
    def done(m): P, N, t, l, F = (np.vstack(a) for a in m.q); a = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); return dict(P=P, N=unit(N), t=t, l=l, F=F[a > 1e-10])


def grid(a, b, out=None, P=None):
    """Triangles of a grid of a rows and b columns, facing out."""
    g = np.arange(a * b).reshape(a, b); F = np.concatenate([np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:]], -1).reshape(-1, 3), np.stack([g[:-1, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 3)])
    if out is not None and np.sum(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) * out[F].mean(1)) < 0: F = F[:, ::-1]
    return F


INSIDE = (1.012, 0.02)                                     # just beside each garment's part of the shade sheet, a spot of deep shade for the insides of hems


def hems(g, c, edges, mesh, thick=0.0017, deep=0.016):
    """Turned-in cloth along the free edges, so that they have thickness and an inside."""
    for e in edges:
        p, _ = e.split("."); i = c.names.index(p); uv = c.uv[c.edge[e]]; d = unit(np.gradient(uv, axis=0)); n = np.stack([-d[:, 1], d[:, 0]], 1); n = n * np.where(K.inside(uv + n * 0.004, ring_of(c.P[p])), 1, -1)[:, None]; at = (0, 0.0002, 0.0010, deep * 0.4, deep); rows = []
        for a, b in zip(at, (0, 0.55, 1.0, 1.0, 0.92)): P, N = g.surf(uv + n * a, i); rows.append((P - N * thick * b, N))
        o = unit(rows[0][0] - rows[3][0]); P = np.vstack([r[0] for r in rows]); N = np.vstack([unit(rows[0][1] * 0.7 + o), o, -rows[2][1], -rows[3][1], -rows[4][1]]); m = len(uv); t = np.vstack([g.sheet.px(p, uv + n * a) for a in at]) / g.full; F = grid(5, m, N, P); inner = F.min(1) >= 2 * m; mesh.add(P, N, t, F[~inner]); mesh.add(P[2 * m:], N[2 * m:], t[2 * m:], F[inner] - 2 * m, INSIDE)


def lathe(prof, k=20):
    a = np.arange(k + 1) / k * 2 * np.pi; r, z = np.array(prof, float).T; P = np.stack([r[:, None] * np.cos(a), r[:, None] * np.sin(a), np.broadcast_to(z[:, None], (len(r), k + 1))], -1).reshape(-1, 3); dr, dz = np.gradient(r), np.gradient(z); N = unit(np.stack([-dz[:, None] * np.cos(a), -dz[:, None] * np.sin(a), np.broadcast_to(dr[:, None], (len(r), k + 1))], -1).reshape(-1, 3)); N[:k + 1] = (0, 0, 1); return P, N, grid(len(r), k + 1, N, P)


CAP = [(0, 0.0031), (0.0026, 0.0030), (0.0042, 0.0025), (0.0050, 0.0019), (0.0054, 0.0021), (0.0062, 0.0023), (0.0069, 0.0019), (0.0072, 0.0010), (0.0071, -0.0004)]
SOCKET = [(0, 0.0006), (0.0021, 0.0006), (0.0023, 0.0020), (0.0030, 0.0025), (0.0036, 0.0021), (0.0038, 0.0009), (0.0058, 0.0011), (0.0066, 0.0008), (0.0067, -0.0004)]
STUD = [(0, 0.0036), (0.0012, 0.0034), (0.0019, 0.0027), (0.0018, 0.0012), (0.0030, 0.0009), (0.0058, 0.0011), (0.0066, 0.0008), (0.0067, -0.0004)]
WELT = D.WELT


def turn_to(n, along): z = unit(n); x = unit(along - z * (along @ z)); return np.stack([x, np.cross(z, x), z], 1)


def dash(s, pitch): return ramp(np.abs(np.mod(s / pitch, 1) - 0.5), 0.46, 0.38)


def stitches(d, s, at, pitch=0.0030, wide=0.00034): return np.exp(-((d - at) / wide) ** 2) * dash(s, pitch)


def seam(d, s, top=0.0060, step=0.0004, pitch=0.0030):
    """Height near a sewn edge: the ditch, the turned layers beneath, the stitches and how they draw the cloth up. d: metres from the edge, s: metres along."""
    h = -0.00045 * np.exp(-(d / 0.0007) ** 2) + 0.00030 / (1 + (d / 0.011) ** 2) * np.sin(s / 0.0052 + 2.2 * np.sin(s / 0.031) + 1.3 * np.sin(s / 0.0117 + 2)) * ramp(d, 0.0002, 0.002); st = 0 * h
    if top: st = stitches(d, s, top, pitch); h = h + step * ramp(d, top + 0.0012, top + 0.0004) + st * 0.00026 - 0.00028 * np.exp(-((d - top) / 0.0009) ** 2) * (1 - dash(s, pitch) * 0.4)
    return h, st


STREET = False
# what each cloth is like, light as the eye adds it up (0..1, not the numbers of a colour picker): dry, wet, the sewing thread; roughness dry and wet; roughness out in the street. people/cast/NAME.json: clothes.look.jacket.dry and so on
LOOK = dict(jacket=dict(dry=(0.072, 0.092, 0.140), damp=(0.0400, 0.0530, 0.0860), thread=(0.060, 0.075, 0.110), rough=(0.80, 0.53), street=0.86, dim=(0.92, 0.84, 0.74)),
            trousers=dict(dry=(0.060, 0.056, 0.053), damp=(0.0300, 0.0280, 0.0272), thread=(0.050, 0.045, 0.040), rough=(0.88, 0.58), street=0.93, dim=(1, 1, 1)),
            shirt=dict(dry=(0.62, 0.62, 0.60), damp=(0.235, 0.240, 0.243), thread=(0.55, 0.55, 0.53), rough=(0.85, 0.42), street=0.78, dim=(1, 1, 1)))


def paint(g, kind, body, low):
    """Every texel of a garment: what the fine cloth does there, what was sewn, what is wet. Bottom row first."""
    n, c, sc, mm = g.size, g.hi, g.sheet.scale, g.sheet.scale / 1000; px = g.px(c.uv, c.piece); W = c.weld; skin_ = D.Hull(*body); gap = np.asarray(skin_.near(g.X, 0.045)[2], float); skin_.free(); up = normals(g.hung, c.T)[:, 2]
    lc, LP, LN, lt = low; lp = g.px(lc.uv, lc.piece); q = lp[lt]; e1, e2, d1, d2 = LP[lt[:, 1]] - LP[lt[:, 0]], LP[lt[:, 2]] - LP[lt[:, 0]], q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; den = K.cr(d1, d2); den = np.where(np.abs(den) < 1e-9, 1e-9, den); tu = unit((e1 * d2[:, 1:] - e2 * d1[:, 1:]) / den[:, None]); Tn = np.zeros_like(LP)
    for i in range(3): np.add.at(Tn, lt[:, i], tu)
    hi, mask = draw(n, c.tri, px, np.c_[g.NX[W], gap[W], up[W]]); lo, lm = draw(n, lt, lp, np.c_[LN, unit(Tn)]); ij = distance_transform_edt(~mask, return_distances=False, return_indices=True); hi = hi[ij[0], ij[1]]; ij = distance_transform_edt(~lm, return_distances=False, return_indices=True); lo = lo[ij[0], ij[1]]; dot = lambda a, b: np.einsum("...i,...i", a, b)
    nh, nl, t = unit(hi[..., :3]), unit(lo[..., :3]), lo[..., 3:]; t = unit(t - nl * dot(t, nl)[..., None]); b = np.cross(nl, t); nx, ny, nz = dot(nh, t), dot(nh, b), np.maximum(dot(nh, nl), 0.15); gap, up = hi[..., 3], hi[..., 4]; del lo, t, b, nl, nh, hi
    z = lambda *a: np.zeros((n, n, *a), np.float32); H, ST, wear, U, PI = z(), z(), z(), z(2) - 9, np.full((n, n), -1, np.int8); sewn = {a for s in c.S for a in s}
    for i, p in enumerate(c.names):
        x0, y0, x1, y1 = g.sheet.window(p); X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5); uv = g.sheet.uv(p, X, Y); U[y0:y1, x0:x1] = uv; PI[y0:y1, x0:x1] = i; hh, ss, ww = (np.zeros(uv.shape[:2], np.float32) for _ in range(3)); u, v = uv[..., 0], uv[..., 1]
        for e, line in c.P[p].items():
            q = K.even(line, max(4, int(K.long(line) / 0.00035))); s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; ip = np.floor(g.sheet.px(p, q) - [x0, y0]).astype(int); ok = (ip >= 0).all(1) & (ip[:, 0] < hh.shape[1]) & (ip[:, 1] < hh.shape[0]); ip, s_ = ip[ok], s_[ok]
            if not len(ip): continue
            im = np.ones(hh.shape, bool); im[ip[:, 1], ip[:, 0]] = False; ar = np.zeros(hh.shape, np.float32); ar[ip[:, 1], ip[:, 0]] = s_; dd, ix = distance_transform_edt(im, return_indices=True); dd = dd / sc; s = ar[ix[0], ix[1]]; full = f"{p}.{e}"; row = 0
            if full in sewn:
                if kind == "jacket": top = 0.006 if (p[:5] == "front" and e in ("shoulder", "hole", "side")) or (p == "back" and e[:4] == "hole") or (p[:6] == "sleeve" and e == "underB") else 0; h, row = seam(dd, s, top)
                elif kind == "trousers": h, row = seam(dd, s, 0.0065 if e in ("seat", "fly") or (e == "inseam" and p[:4] == "back") else 0, pitch=0.0034)
                else: h, row = seam(dd, s, 0.0045 if "neck" in e else 0, 0.0003); h = h * 0.8
                hh += h
            elif kind == "jacket":
                if e == "hem": row = stitches(dd, s, 0.019); hh += 0.0006 * ramp(dd, 0.0205, 0.0195) + 0.00025 * row + 0.0007 * np.sin(s / 0.0036 + 2.4 * np.sin(s / 0.022)) * ramp(dd, 0.034, 0.012)      # a cord runs in the hem and gathers it
                elif e != "low":
                    for at in (0.0045,) if p == "collar" else (0.0045, 0.0245): r_ = stitches(dd, s, at); hh += 0.00026 * r_ - 0.0003 * np.exp(-((dd - at) / 0.0010) ** 2); row = np.maximum(row, r_)
                    if p != "collar": hh += 0.0004 * ramp(dd, 0.026, 0.0252)
                ww = np.maximum(ww, ramp(dd, 0.004, 0.0004))
            elif kind == "trousers":
                at, step = (0.024, 0.0008) if e == "hem" else (0.0365, 0.0010); row = stitches(dd, s, at, 0.0034, 0.0004); hh += step * ramp(dd, at + 0.0015, at + 0.0005) + 0.0003 * row; ww = np.maximum(ww, ramp(dd, 0.005, 0.0004) * (e == "hem"))
            ss = np.maximum(ss, row)
        if kind == "jacket" and p[:4] == "cuff": hh += 0.0011 * np.sin(u / 0.0021 + 1.6 * np.sin(u / 0.013) + 0.8 * np.sin(v / 0.012)) * ramp(np.abs(v + 0.023), 0.023, 0.015) - 0.0008 * sum(np.exp(-((v + k) / 0.0012) ** 2) for k in (0.0115, 0.023, 0.0345))      # elastic, sewn in three rows
        if kind == "jacket" and p[:6] == "sleeve": hh += 0.0010 * np.sin(u / 0.0027 + 1.7 * np.sin(u / 0.017)) * ramp(v, -0.605, -0.645)
        def patch(A, B_, wide, mirror):                    # distance outside a slanted strip from A to B_, and places along it
            ax = unit(B_ - A); q = np.stack([u * mirror, v], -1) - A; al, ac = q @ ax, q @ np.array([-ax[1], ax[0]]); return np.maximum(np.abs(ac) - wide, np.maximum(-al, al - np.linalg.norm(B_ - A))), al, ac
        if kind == "jacket" and p[:5] == "front": dd, al, ac = patch(*WELT, 0.011, 1 if p[-1] == "L" else -1); hh -= 0.0006 * np.exp(-((dd - 0.0008) / 0.0010) ** 2); row = stitches(dd, al + ac, -0.0022); hh += 0.00026 * row; ss = np.maximum(ss, row); ww = np.maximum(ww, 0.8 * ramp(np.abs(ac + 0.011), 0.003, 0.0005) * (dd < 0.001))
        if kind == "trousers":
            m_ = 1 if p in ("frontL", "backR") else -1
            if p[:5] == "front": _, al, ac = patch(V(0.150, -0.036), V(0.222, -0.185), 1, m_); on = ramp(al, 0, 0.004) * ramp(al, 0.166, 0.162); row = on * stitches(ac, al, -0.0065, 0.0034, 0.0004); hh += on * (0.0011 * ramp(ac, 0.0006, -0.0006) - 0.0006 * np.exp(-((ac - 0.001) / 0.001) ** 2)) + 0.0003 * row; ss = np.maximum(ss, row); ww = np.maximum(ww, on * ramp(np.abs(ac + 0.0005), 0.004, 0.0005))
            else: dd = np.maximum(np.abs(u * m_ - 0.135) - 0.066, np.maximum(v + 0.075, -0.225 - v)); row = stitches(dd, u + v, -0.0025, 0.0034, 0.0004); hh += 0.0009 * ramp(dd, 0.0005, -0.0005) + 0.0003 * row; ss = np.maximum(ss, row); ww = np.maximum(ww, 0.7 * ramp(np.abs(dd), 0.003, 0.0005))
        H[y0:y1, x0:x1], ST[y0:y1, x0:x1], wear[y0:y1, x0:x1] = hh, ss, ww
    # water: most where the sky saw him, least under the arms and in the lap
    n1, n2, n3, n4 = (lumps(n, k * mm, sd) for k, sd in ((60, 1), (18, 2), (5, 3), (1.6, 4))); u, v = U[..., 0], U[..., 1]; is_ = lambda *a: np.isin(PI, [c.names.index(k) for k in a if k in c.names])
    if kind == "jacket": bd, sl, col_ = is_("frontL", "frontR", "back"), is_("sleeveL", "sleeveR"), is_("collar"); pit = np.where(bd, ramp(np.abs(u), 0.185, 0.265) * ramp(v, -0.60, -0.36) * ramp(v, -0.16, -0.25), np.where(sl, ramp(np.abs(u), 0.120, 0.185) * ramp(v, -0.46, -0.24), 0)); soak = 0.86 + 0.30 * np.clip(up, -0.6, 1) + 0.20 * bd * ramp(v, -0.36, -0.06) + 0.10 * col_ - 0.98 * pit - 0.7 * is_("frontR") * ramp(np.abs(u), 0.030, 0.018) + 0.15 * ramp(v, -0.60, -0.68) * bd + 0.13 * n1 + 0.07 * n2 + 0.02 * n3
    elif kind == "trousers": pit = ramp(-v, 0.27, 0.20) * ramp(np.abs(u), 0.09, 0.02); soak = 0.84 + 0.42 * np.clip(up, -0.4, 1) + 0.12 * ramp(v, -0.70, -0.95) - 0.55 * pit - 0.35 * ramp(v, -0.13, -0.02) + 0.15 * n1 + 0.08 * n2 + 0.02 * n3
    else: pit = 0 * u; soak = 0.95 + 0.12 * n1 + 0.05 * n2
    drip = lumps(n, 7 * mm, 41, 9).T if kind == "jacket" else lumps(n, 7 * mm, 41, 9)      # it runs down the cloth in streaks
    lie = np.gradient(gaussian_filter(nx, 7 * mm), axis=1) + np.gradient(gaussian_filter(ny, 7 * mm), axis=0); deep = ramp(lie * sc, 6.0, 30.0)
    soaked = ramp(soak + S.me("look.soak", 0.0) + 0.07 * drip + 0.07 * n1 + 0.06 * n2 - 0.22 * deep, 0.30, 0.80)
    if kind == "jacket":                                    # the rain lies on the shoulders and the collar, and runs down from there
        flood = ramp(up + 0.10 * n2 + 0.05 * n3, 0.18, 0.62) * (bd | sl) * (1 - pit); flood = np.maximum(flood, col_ * ramp(np.abs(up) + 0.12 * n2 + 0.05 * n3, 0.05, 0.50)); flood = np.maximum(flood, bd * ramp(v + 0.02 * n1 + 0.015 * n2, -0.20, -0.09)); thin = lumps(n, 2.6 * mm, 51, 30).T if not sc is None else 0
        side = {p: g.sheet.at[p][2] for p in c.names}; lying = np.isin(PI, [c.names.index(p) for p in c.names if side[p]]); thin = np.where(lying, lumps(n, 2.6 * mm, 52, 34), thin); runs = ramp(thin + 0.25 * n1, 0.62, 0.86) * ramp(v, -0.52, -0.22) * (bd | sl) * (1 - pit) * (1 - 0.6 * flood)
    else: flood = ramp(up + 0.12 * n2, 0.45, 0.95) * (0.5 if kind == "trousers" else 0); runs = 0 * u
    soak = soak + S.me("look.soak", 0.0)                     # wetter or drier all over, -0.5 dry .. 0.3 dripping
    wet, tide, film = ramp(soak, 0.34, 0.62), np.exp(-((soak - 0.41) / 0.022) ** 2), ramp(soak + 0.10 * n3, 1.10, 1.36); cl = ramp(gap, 0.010, 0.002)
    H += 0.00005 * wet * n2 * cl                            # wet cotton stays cloth: hardly any creases of its own, the folds come from the fall
    gx, gy = np.meshgrid(np.arange(n), np.arange(n)); pitch = 0.0011 if kind == "trousers" else 0.00135; weave = np.sin((gx + gy) / sc / pitch * 2 * np.pi) if kind == "trousers" else np.sin(gx / sc / pitch * 2 * np.pi) * np.sin(gy / sc / pitch * 2 * np.pi); weave = weave * (0.8 + 0.3 * n4); H += {"trousers": 0.000030, "jacket": 0.000034}.get(kind, 0.000004) * weave + 0.000010 * n4; slub = lumps(n, 1.3 * mm, 31, 14) * 0.5 + lumps(n, 1.3 * mm, 32, 14).T * 0.5
    bead, dome = z(), z()
    if kind == "jacket":                                    # drops standing on what faces the sky
        want = np.clip(ramp(up, 0.12, 0.65) + 0.5 * is_("collar") + 0.12 * is_("sleeveL", "sleeveR"), 0, 1) * (1 - pit) * mask; k = 60000; r = np.random.default_rng(21); xs, ys = r.integers(12, n - 12, k), r.integers(12, n - 12, k); ok = r.random(k) < want[ys, xs] * 0.42; xs, ys = xs[ok], ys[ok]; rad = np.clip(0.00042 * np.exp(r.normal(0, 0.48, len(xs))), 0.0003, 0.0021) * sc
        for x, y, q, k in zip(xs, ys, rad, np.clip(1 + 0.25 * r.normal(size=len(xs)), 0.7, 1.5)):
            m = int(q * 1.5) + 2; a0, a1, b0, b1 = max(y - m, 0), min(y + m + 1, n), max(x - m, 0), min(x + m + 1, n); yy, xx = np.ogrid[a0 - y:a1 - y, b0 - x:b1 - x]; rr = ((xx / k) ** 2 + (yy * k) ** 2) / q ** 2; dome[a0:a1, b0:b1] = np.maximum(dome[a0:a1, b0:b1], np.sqrt(np.clip(1 - rr, 0, 1)) * q / sc * 0.42); bead[a0:a1, b0:b1] = np.maximum(bead[a0:a1, b0:b1], rr < 1)
    H2 = np.where(bead > 0, gaussian_filter(H, 2.0 * mm) + dome, H); X, Y = nx / nz - np.gradient(H2, axis=1) * sc, ny / nz - np.gradient(H2, axis=0) * sc; q = 1 / np.sqrt(1 + X * X + Y * Y); X, Y = X * q, Y * q
    lin = lambda *a: np.array(a, np.float32); mix = lambda a, b, k: a * (1 - k)[..., None] + b * k[..., None]
    q = LOOK[kind]; dry, damp, thread = (lin(*S.me(f"look.{kind}.{k}", q[k])) for k in ("dry", "damp", "thread")); rd, rw = S.me(f"look.{kind}.rough", q["rough"])
    col = mix(np.broadcast_to(dry, (n, n, 3)), damp, wet) * ((1 + 0.10 * n1 + 0.07 * n2 + 0.05 * n4 + (0.10 * weave + 0.085 * slub) * (kind != "shirt")) * (1 - 0.30 * tide))[..., None]
    if kind != "shirt": col = mix(col, col * (lin(0.42, 0.49, 0.62) if kind == "jacket" else lin(0.56, 0.57, 0.61)), soaked) * (1 - 0.25 * flood - 0.20 * runs)[..., None]      # water between the threads: deeper, and more of its own colour
    if kind != "shirt": col = mix(col, col * 1.9 + 0.012, np.clip(wear * (0.45 + 0.4 * n3), 0, 1) * 0.55); col = mix(col, thread * (1 - 0.35 * wet - 0.35 * soaked)[..., None], ST * 0.85)
    rough = rd * (1 - wet) + rw * wet - 0.08 * film * wet - 0.05 * soaked - (0.075 * flood + 0.13 * runs) * (0.80 + 0.35 * weave) - 0.02 * cl * wet + 0.04 * n3 + 0.03 * n4 + 0.06 * ST
    if STREET: rough = S.me(f"look.{kind}.street", q["street"]) + 0.35 * (rough - rough.mean()) - 0.10 * runs; col = col * lin(*S.me(f"look.{kind}.dim", q["dim"]))      # out in the street big lamps shine on him from all sides: with the car's values wet cotton turns to leather
    if kind == "trousers": mud = ramp(v + 0.05 * n1 + 0.03 * n2, -0.80, -1.00) * (0.45 + 0.55 * ramp(n3 + 0.6 * n4, -0.2, 0.9)); col = mix(col, lin(0.034, 0.024, 0.016), mud * 0.60); rough += 0.12 * mud
    if kind == "shirt": see = ramp(gap + 0.0007 * n2, 0.0042, 0.0012) * wet * (1 - 0.65 * is_("band")) * (1 - 0.6 * ST); col = mix(col, col * 0.18 + lin(*S.me("look.skin", (0.150, 0.070, 0.040))) * 0.95, see * 0.62); rough -= 0.08 * see      # soaked cotton on skin
    cav = np.clip(1 + (H - gaussian_filter(H, 1.6 * mm)) * 900, 0.55, 1.15); col = np.where(bead[..., None] > 0, col * 1.02 + 0.002, col) * cav[..., None]; return dict(c=np.clip(col, 0, 1), nx=X, ny=Y, r=np.clip(np.where(bead > 0, 0.10, rough), 0.04, 1), w=np.clip(wet * (0.7 + 0.3 * film) + 0.3 * bead, 0, 1), m=z())


def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def write(o, pic, name):
    """Top row first, as picture files are."""
    b = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)[::-1]; r = np.random.default_rng(1).random(pic["r"].shape, np.float32)[..., None] / 255 - 0.5 / 255; put = lambda a, k: Image.fromarray(a).save(o / f"{name}-{k}.png", compress_level=2); put(b(srgb(pic["c"]) + r), "c"); put(np.dstack([b(pic["nx"] * 0.5 + 0.5), b(pic["ny"] * 0.5 + 0.5), b(pic["r"]), b(pic["m"])]), "s"); put(b(pic["w"]), "w")


def bits(sp):
    """The sheet of small things: his T-shirt at the neck, the boots, laces, belt, metal."""
    n = 4096; z = lambda *a: np.zeros((n, n, *a), np.float32); o = dict(c=z(3), nx=z(), ny=z(), r=z() + 0.6, w=z(), m=z()); lin = lambda *a: np.array(a, np.float32); R = np.random.default_rng(8); mix = lambda a, b, k: a * (1 - k)[..., None] + b * k[..., None]
    def put(x, y, **a):
        for k, v in a.items(): h, w = np.asarray(v).shape[:2]; o[k][y:y + h, x:x + w] = v
    put(0, 0, **{k: sp[k] for k in ("c", "nx", "ny", "r", "w")})                                      # 2048 square: the shirt
    P, U, F, A, T = B.upper(2040, 1090); h, piece, st, *_ = B.leather(P, A, T); n0 = B.normals(P); n1 = B.normals(P + n0 * h[..., None]); dt = lambda a, q: np.einsum("...i,...i", a, q); t = np.gradient(P, axis=1); t[:, 0] = t[:, -1] = P[:, 1] - P[:, -2]; t = unit(t - n0 * dt(t, n0)[..., None]); b = np.cross(n0, t); b *= np.sign(dt(b, np.gradient(P, axis=0)))[..., None]; x, y, zz = np.moveaxis(P, -1, 0)
    f1, f2, f3 = B.noise(x + y, zz * 1.2 + y, 0.030, 21), B.noise(x + y, zz + y, 0.009, 22), B.noise(x * 1.7 + y, zz * 1.7, 0.0025, 23); wb = ramp(zz + 0.03 * f1, 0.150, 0.095); col = lin(0.060, 0.030, 0.0155) * (1 + 0.9 * f1 + 0.7 * f2 + 0.4 * f3)[..., None] * (1 - 0.52 * wb)[..., None]
    sc = np.clip(ramp(y, 0.175, 0.215) * ramp(zz, 0.075, 0.035) + 0.5 * ramp(-y, 0.045, 0.075) * ramp(zz, 0.08, 0.03), 0, 1) * ramp(f2 + f3 * 1.2, 0.0, 0.42); col = mix(col, lin(0.115, 0.075, 0.050), 0.6 * sc) * (1 + 0.35 * np.clip((h - gaussian_filter(h, 9)) * 1500, -0.6, 1))[..., None]; col = mix(col, lin(0.085, 0.060, 0.036), 0.8 * st); mud = ramp(zz + 0.020 * f1 + 0.012 * f2, 0.052, 0.026) * 0.75; col = mix(col, lin(0.040, 0.029, 0.020), mud); put(2052, 4, c=np.clip(np.where((piece == 5)[..., None], col * 0.65, col), 0, 1), nx=dt(n1, t), ny=dt(n1, b), r=np.clip(0.52 + 0.20 * STREET - (0.20 - 0.10 * STREET) * wb + 0.18 * f2 + 0.16 * f3 + 0.18 * mud + 0.12 * sc, 0.08, 1), w=wb * (1 - 0.6 * STREET))
    yy, xx = np.mgrid[0:300, 0:2040]; g, g2 = gaussian_filter(R.random((300, 2040)), 1.2) - 0.5, gaussian_filter(R.random((300, 2040)), 9) - 0.5; c = lin(0.020, 0.0165, 0.014) * (1 + 2 * g + 6 * g2)[..., None]; s = (np.mod(xx / 13.0, 1) < 0.7) * np.exp(-((yy - 274) / 5) ** 2); c = mix(c, lin(0.10, 0.075, 0.045), s); c = mix(c, lin(0.045, 0.033, 0.023), 0.6 * np.clip(g2 * 9 + 0.35, 0, 1) * (yy < 165)); put(2052, 1110, c=np.clip(c, 0, 1), nx=g * 0.5, r=0.62 + g * 0.5)      # the welt and sole
    yy, xx = np.mgrid[0:64, 0:1024]; a = np.sin((xx * 0.5 + yy) / 8 * np.pi) * np.sin((xx * 0.5 - yy) / 8 * np.pi); put(2052, 1424, c=lin(0.030, 0.021, 0.015) * (1 + 0.45 * a)[..., None], nx=np.gradient(a, axis=1) * 1.4, ny=np.gradient(a, axis=0) * 1.4, r=0.62 + 0 * a, w=0.8 + 0 * a)      # lace
    yy, xx = np.mgrid[0:380, 0:2040]; s, k = xx / 2040 * 0.25, (yy / 380 - 0.5) * 0.047; bar = np.mod(k / 0.0036, 1); rib = np.sqrt(np.clip(1 - (2 * bar - 1) ** 2, 0, 1)); tw = np.sin((s / 0.0016 + np.floor(k / 0.0036) * 0.5) * 2 * np.pi) * rib; e = ramp(np.abs(k), 0.0195, 0.0205); h = 0.00026 * rib * (1 - e) + 0.00006 * tw + 0.0003 * e; g = gaussian_filter(R.random(h.shape), 14) - 0.5; put(2052, 1500, c=np.clip(lin(0.030, 0.027, 0.024) * (0.62 + 0.5 * rib + 0.12 * tw + 4 * g)[..., None], 0, 1), nx=-np.gradient(h, axis=1) * 8160, ny=-np.gradient(h, axis=0) * 8160, r=0.50 - 0.10 * rib + 1.5 * g)      # webbing
    for i, (cc, ro, me) in enumerate((((0.36, 0.35, 0.33), 0.26, 1.0), ((0.42, 0.30, 0.14), 0.32, 1.0), ((0.014, 0.014, 0.015), 0.38, 0.0), ((0.30, 0.31, 0.32), 0.30, 1.0))): q, q2 = gaussian_filter(R.random((250, 250)), (0.5, 7)) - 0.5, gaussian_filter(R.random((250, 250)), 12) - 0.5; put(2052 + 256 * i, 1900, c=np.clip(lin(*cc) * (1 + q + 5 * q2)[..., None], 0, 1), r=np.clip(ro + q + 4 * q2, 0.08, 1), m=np.full((250, 250), me))      # nickel, brass, black plastic, steel
    plaster_cloth(o); return o


FLAT = lambda i: ((2052 + 256 * i + 125) / 4096, (1900 + 125) / 4096)


def boots(pose, mesh, n, m, fine, hem=None):
    """hem: the lower edge of each trouser leg, standing: laces and eyelets above it are inside the leg and left out (a bow sticks out further than the shaft, and came through the cloth)."""
    q = B.boot(n, m, False)
    for s in "LR":
        for k, p in q.items():
            if k == "eyelet" and not fine: continue
            v = B.on(p["V"], s, *pose, S.REST); f = np.concatenate([p["F"][:, [0, 1, 2]], p["F"][:, [0, 2, 3]]]); f = f if s == "R" else f[:, ::-1]
            if hem and k in ("lace", "eyelet"): h = hem[s]; mid = h[:, :2].mean(0); an = lambda a: np.arctan2(a[:, 1] - mid[1], a[:, 0] - mid[0]); o = np.argsort(an(h)); under = v[:, 2] < np.interp(an(v), an(h)[o], h[o, 2], period=2 * np.pi) - 0.0015; f = f[under[f].all(1)]
            f = f[np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) > 1e-10]; _, first, inv = np.unique(v.round(6), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); nn = normals(v[first], inv[f])[inv]; uv = p["UV"]
            if k == "upper": t = np.c_[2052 + np.clip(uv[:, 0], 0, 1) * 2039, 4 + np.minimum(uv[:, 1], 0.999) * 1089] / 4096
            elif k == "sole": t = np.c_[2052 + uv[:, 0] * 2039, 1110 + (1 - uv[:, 1]) * 299] / 4096
            elif k == "lace": t = np.c_[2052 + np.mod(uv[:, 0] / 0.12, 1) * 1000, 1424 + uv[:, 1] * 63] / 4096
            else: t = FLAT(1)
            mesh.add(v, nn, t, f)


def belt(d, mesh, fine):
    """The webbing with a back and edges, and the tongue it runs through."""
    x, uv, out, m = d["belt_x"].astype(float), d["belt_uv"], d["belt_out"], 9; use = np.arange(m) if fine else np.array([0, 2, 4, 6, 8]); st = 1 if fine else 2; k = len(use); cut = np.where(np.diff(uv[:, 0].reshape(-1, m)[:, 0]) < 0)[0][0] + 1
    for q in (slice(0, cut), slice(cut, None)):
        X, N, s = x.reshape(-1, m, 3)[q][::st][:, use], unit(out.reshape(-1, m, 3)[q][::st][:, use]), uv[:, 0].reshape(-1, m)[q][::st][:, 0]
        for i in range(len(X) - 1):                         # row by row, so that the picture can begin again every quarter of a metre
            u = np.clip((s[[i, i + 1]] - np.floor(s[i] / 0.25 + 1e-6) * 0.25) / 0.25, 0, 1); t = np.c_[np.repeat(2052 + u * 2039, k), np.tile(1500 + np.linspace(0, 1, k) * 379, 2)] / 4096; P, n = X[i:i + 2].reshape(-1, 3), N[i:i + 2].reshape(-1, 3); f = grid(2, k, n, P); mesh.add(P + n * 0.00065, n, t, f)
            if fine: mesh.add(P - n * 0.00065, -n, t, f[:, ::-1])
            for c in (0, k - 1): E, n_ = X[i:i + 2, c], N[i:i + 2, c]; w = unit(E - X[i:i + 2, k // 2]); Q = np.vstack([E + n_ * 0.00065, E - n_ * 0.00065]); w = np.vstack([w, w]); mesh.add(Q, w, np.vstack([t[[c, k + c]]] * 2), grid(2, 2, w, Q))
    at = D.BUCKLE; z = unit(V(0, -0.2, 0.98)); y = unit(np.cross(z, V(1, 0, 0))); R = np.stack([np.cross(y, z), y, z], 1)
    def box(c, s, flat, r=0.0016):                          # a block with its edges taken off
        q = np.array([(a, b, e) for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)], float) * np.array(s) / 2; r = min(r, min(s) * 0.4); p = np.vstack([q - np.sign(q) * r * V(1, 1, 0), q - np.sign(q) * r * V(1, 0, 1), q - np.sign(q) * r * V(0, 1, 1)]); f = ConvexHull(p).simplices; n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); f = np.where((np.sum(n * p[f].mean(1), 1) < 0)[:, None], f[:, ::-1], f); P = p[f].reshape(-1, 3); n = np.repeat(unit(np.cross(P[1::3] - P[0::3], P[2::3] - P[0::3])), 3, 0); mesh.add((P + c) @ R.T + at, n @ R.T, FLAT(flat), np.arange(len(P)).reshape(-1, 3))
    box((0, 0, 0.030), (0.0030, 0.054, 0.012), 3); box((0, 0, 0.012), (0.0046, 0.030, 0.030), 2); box((0, 0, 0.003), (0.0026, 0.024, 0.030), 3)      # the tongue: its slot bar, its grip, and the plate that goes in the mouth


def hands(mesh, step):
    """Both hands; skin that is well inside the cuff is left out."""
    d, h, q = np.load(S.HANDOUT / f"rig_{S.HANDS}.npz"), np.load(WORK / "hands.npz"), np.load(S.HANDOUT / f"maps/{S.HANDS}_uv.npz"); G, uv = d["G"][q["keep"]][:, ::step, ::step], q["uv"][:, ::step, ::step]; k = G.shape[1]; quad = np.concatenate([d["F"][:, [0, 1, 2]], d["F"][:, [0, 2, 3]]]); key = np.c_[G.reshape(-1), np.round(uv.reshape(-1, 2) * 16384)].astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); f = (grid(k, k)[None] + (np.arange(len(G)) * k * k)[:, None, None]).reshape(-1, 3); f = inv[f]; vi, t = G.reshape(-1)[first], uv.reshape(-1, 2)[first].astype(float); z = d["V"][vi, 2]; f = f[z[f].max(1) > -34]
    for n in "RL": X = h[n]; N = normals(X, quad if n == "R" else quad[:, ::-1]); P, nn = X[vi], N[vi]; ff = f if np.sum(np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]) * nn[f].mean(1)) > 0 else f[:, ::-1]; use, ff = np.unique(ff, return_inverse=True); mesh.add(P[use], nn[use], t[use], ff.reshape(-1, 3), t[use] * [0.5, 1] + [0 if n == "R" else 0.5, 0])


PLASTER = (100, 2190, 1356, 440)                           # where its cloth lies on the sheet of small things: x, y, wide, high


def plaster(mesh, step):
    """The cloth plaster round his right middle finger, made in hands/props.py, carried to where that finger is now."""
    sys.path.insert(0, str(S.ROOT / "hands"))
    import props
    d = np.load(S.HANDOUT / f"rig_{S.HANDS}.npz"); d = {k: d[k] for k in d.files}; R = np.load(WORK / "hands.npz")["R"].astype(float); q = props.plaster(d); P, uv, F = q[0]["p"].astype(float), q[0]["uv"].astype(float), np.asarray(q[1]).reshape(-1, 3).astype(int); k = np.where(d["own"][:, 2] & (np.linalg.norm(d["V"] - (d["J"][11] + d["J"][12]) / 2, axis=1) < 9))[0]
    a, b = d["V"][k] / 1000, R[k]; ca, cb = a.mean(0), b.mean(0); u, _, v = np.linalg.svd((a - ca).T @ (b - cb)); D_ = np.diag([1, 1, np.sign(np.linalg.det(v.T @ u.T))]); M = v.T @ D_ @ u.T; print("plaster sits to", round(float(np.abs((a - ca) @ M.T + cb - b).max() * 1000), 2), "mm"); P = ((P - ca) @ M.T + cb)
    x, y, w, h = PLASTER; round_ = uv[:, 0].max() - uv[:, 0].min(); wide = uv[F][:, :, 0]; far = np.where((np.ptp(wide, axis=1) > round_ / 2)[:, None] & (wide < round_ / 2)); new = len(P) + np.arange(len(far[0])); old = F[far]; F = F.copy(); F[far] = new; P = np.vstack([P, P[old]]); uv = np.vstack([uv, uv[old] + [9 * 2 * np.pi, 0]])      # where the picture meets itself round the finger
    if step > 2:                                            # the lighter one: every point goes to the nearest of a coarser grid
        key = np.round(uv / [1.6, 1.2]).astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); F = inv.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]; P, uv = P[first], uv[first]
    t = np.c_[x + 6 + uv[:, 0] / (9 * 2 * np.pi) * (w - 12), y + 6 + np.clip((uv[:, 1] + 9.5) / 19, 0, 1) * (h - 12)] / 4096; N = normals(P, F); u_, back = np.unique(P.round(6), axis=0, return_inverse=True); S_ = np.zeros((len(u_), 3)); np.add.at(S_, back.ravel(), N); N = unit(S_)[back.ravel()]; flip = np.sum(N * (P - P.mean(0))) < 0; mesh.add(P, -N if flip else N, t, F[:, ::-1] if flip else F)


def plaster_cloth(o):
    x, y, w, h = PLASTER; yy, xx = np.mgrid[0:h, 0:w]; px = w / 56.5; r = np.random.default_rng(5); n1, n2 = gaussian_filter(r.random((h, w)), 22) - 0.5, gaussian_filter(r.random((h, w)), 5) - 0.5; a, b = np.sin(xx / px / 0.42 * 2 * np.pi), np.sin(yy / px / 0.42 * 2 * np.pi); H = a * b; hole = np.exp(-(((np.mod(xx / px, 2.1) - 1.05) ** 2 + (np.mod(yy / px, 2.1) - 1.05) ** 2) / 0.05)); edge = np.minimum(yy, h - yy) / px; dirt = np.clip(np.exp(-edge / 0.9) * 0.8 + n1 * 9 * np.exp(-edge / 4) + 0.12, 0, 1); c = np.array([0.36, 0.215, 0.130]) * (0.86 + 0.10 * H + 2.4 * n2 + 3 * n1)[..., None]; c = c * (1 - dirt[..., None]) + np.array([0.075, 0.055, 0.040]) * dirt[..., None]; c = c * (1 - 0.72 * hole[..., None]); H = H * 0.02 - hole * 0.12
    for k, v in dict(c=np.clip(c, 0, 1), nx=np.clip(-np.gradient(H, axis=1) * px, -0.7, 0.7), ny=np.clip(-np.gradient(H, axis=0) * px, -0.7, 0.7), r=0.62 + 0 * H, w=0.6 + 0 * H).items(): o[k][y:y + h, x:x + w] = v


def hand_skin():
    """hands/ paints his skin; here its heights become one normal, and it is rained on."""
    M = S.HANDOUT / "maps"; im = lambda k: np.asarray(Image.open(M / f"{S.HANDS}_{k}.png")).astype(np.float32)[::-1]
    def one(k): a = im(k); a = a if a.ndim == 2 else a[..., 0]; return a / (65535 if a.max() > 255 else 255)
    tall = lambda k: (im(k) / 65535 - 0.75) * 2; h = tall("height") * 0.55 + tall("bent") * 0.45; px = float(np.load(M / f"{S.HANDS}_uv.npz")["px"]); c = im("color")[..., :3] / 255; c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); cav = one("cavity") * 0.55 + one("cavity2") * 0.45; w = np.clip(0.75 + 0.35 * lumps(h.shape[0], 260, 3), 0, 1); X, Y = -np.gradient(h, axis=1) * px, -np.gradient(h, axis=0) * px; q = 1 / np.sqrt(1 + X * X + Y * Y); return dict(c=c * np.clip(cav * 0.4 + 0.62, 0.5, 1)[..., None], nx=X * q, ny=Y * q, r=np.clip(one("rough") - 0.16 * w, 0.12, 1), w=w, m=0 * w), px


if __name__ == "__main__":
    pose = sys.argv[1]; way = pose; key = "seat a" if pose == "seat" else pose; pose = "seat" if pose.startswith("seat") else pose; STREET = pose != "seat"; quick = "quick" in sys.argv; t0 = time.time(); say = lambda *a: print(*a, f"{time.time() - t0:.0f}s", flush=True); d = np.load(WORK / f"coarse_{key.replace(' ', '_')}.npz"); O = WORK / "out" / way.replace(" ", "_"); O.mkdir(parents=True, exist_ok=True); size = 2048 if quick else 4096; body = (d["body"], d["bodyT"]); P0 = S.place(key)
    J, Tr = Garment("jacket", d, size), Garment("trousers", d, size); Sh = Garment("shirt", d, 2048, crop=dict(front=((-0.215, -0.275), (0.215, 0.002)), back=((-0.215, -0.120), (0.215, 0.002)))); J.full = Tr.full = size; Sh.full = 4096; keep = lambda c: np.where(c.piece == c.names.index("band"), True, (c.uv[:, 1] > np.where(c.piece == c.names.index("front"), -0.26, -0.10)) & (np.abs(c.uv[:, 0]) < 0.21)); say("a texel is", *(round(1000 / g.sheet.scale, 3) for g in (J, Tr, Sh)), "mm"); lows = {}
    for level, hj, ht, hs in (("full", 0.0080, 0.0115, 0.0075), ("light", 0.0145, 0.021, 0.013)):
        f = level == "full"; jl, tl, sl = J.low(hj, fine=dict(cuffL=0.6, cuffR=0.6, collar=0.7) if f else None), Tr.low(ht), Sh.low(hs, keep); lows[level] = (jl, tl, sl); mj, mt, mb, mh = (Mesh() for _ in range(4))
        c, P, N, tri = jl; t = J.px(c.uv, c.piece) / size; mj.add(P, N, t, tri); hems(J, c, [e for e in ("frontL.open", "frontR.open", "frontL.lap", "frontR.lap", "frontL.hem", "frontR.hem", "back.hem", "cuffL.low", "cuffR.low") if e in c.edge], mj)
        q = np.where(c.piece == c.names.index("collar"))[0]; ix = np.full(len(P), -1); ix[q] = np.arange(len(q)); tc = ix[tri]; tc = tc[(tc >= 0).all(1)]; a = t[q] - t[q].min(0); mj.add(P[q] - N[q] * 0.0019, -N[q], t[q], tc[:, ::-1], a / a.max() * 0.9 + [0.02, 1.70])      # the collar is two layers, and each has its own shade (in the empty part of the sheet above the small things)
        for e in ("endL", "top", "endR"): a = c.edge["collar." + e]; w = unit(np.cross(np.gradient(P[a], axis=0), N[a])); w *= np.sign(np.sum(w * (P[a] - P[q].mean(0)))); Q = np.vstack([P[a], P[a] - N[a] * 0.0019]); w = np.vstack([w, w]); mj.add(Q, w, np.vstack([t[a], t[a]]), grid(2, len(a), w, Q))
        for p, sg in (("frontL", 1), ("frontR", -1)):          # pocket welts
            A_, B_ = WELT; ax = unit(B_ - A_); wd = V(-ax[1], ax[0]); L_ = np.linalg.norm(B_ - A_); a = np.linspace(-0.001, L_ + 0.001, 22 if f else 9); b = np.array([-1.08, -1, -0.86, -0.3, 0.3, 0.86, 1, 1.08]) * 0.011; hh = np.array([-0.4, 1.0, 2.1, 2.3, 2.3, 2.1, 1.0, -0.4]) * 0.001; uv = (A_ + a[:, None, None] * ax + b[None, :, None] * wd).reshape(-1, 2) * [sg, 1]; Q, n = J.surf(uv, c.names.index(p)); Q = Q + n * (hh[None] * ramp(np.minimum(a, a[-1] - a), 0, 0.0016)[:, None]).reshape(-1, 1); F = grid(len(a), len(b), n, Q); mj.add(Q, normals(Q, F), J.sheet.px(p, uv) / size, F)
        c, P, N, tri = tl; mt.add(P, N, Tr.px(c.uv, c.piece) / size, tri); hems(Tr, c, [f"{a}{n}.hem" for a in ("front", "back") for n in "LR"], mt, 0.0020)
        c, P, N, tri = sl; mb.add(P, N, Sh.px(c.uv, c.piece) / 4096, tri); hems(Sh, c, [e for e in c.edge if e.startswith("band.top")], mb, 0.0022, 0.012)
        for v_, prof, p, sg in [(v, CAP, "frontL", 1) for v in D.SNAPS + D.OPEN] + [(v, STUD, "frontR", 1) for v in D.OPEN] + [(v, SOCKET, "frontL", -1) for v in D.OPEN]: Q, n, F = lathe(prof, 20 if f else 10); i = J.hi.names.index(p); a, na = J.surf(np.array([[0.0, v_]]), i); b, _ = J.surf(np.array([[0.004, v_]]), i); R = turn_to(na[0] * sg, b[0] - a[0]); mb.add(Q @ R.T + a[0] + na[0] * sg * 0.0003, n @ R.T, FLAT(0), F)
        boots(P0, mb, 96 if f else 44, 36 if f else 16, f, None if pose == "seat" else {n: np.vstack([tl[1][tl[0].edge[f"{a}{n}.hem"]] for a in ("front", "back")]) for n in "LR"})
        if pose == "seat": belt(d, mb, f); hands(mh, 2 if f else 4); S.me("plaster", S.WHO == "sam") and plaster(mb, 2 if f else 4)
        z = {}
        for n, m in (("jacket", mj), ("trousers", mt), ("bits", mb), ("hands", mh)):
            if m.n: q = m.done(); z.update({f"{n}|{a}": b for a, b in q.items()}); print(level, n, len(q["P"]), "points", len(q["F"]), "triangles")
        np.savez(O / f"{level}.npz", **z)
    say("meshes")
    if "mesh" in sys.argv: sys.exit()
    for g, kind, i in ((J, "jacket", 0), (Tr, "trousers", 1)): write(O, paint(g, kind, body, lows["full"][i]), kind); say(kind)
    write(O, bits(paint(Sh, "shirt", body, lows["full"][2])), "bits"); say("bits")
    if pose == "seat": q, px = hand_skin(); write(O, q, "hands"); say("hands", px, "texels a mm")
