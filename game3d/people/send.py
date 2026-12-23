"""Everything the engine needs to draw a dressed person: /opt/miniconda3/bin/python3 people/send.py NAME [maps | clothmaps] -> packs/people/walkers/{NAME.json, NAME.bin, *.ktx}   (Engine/Jules.swift reads them)
Cloth is stored picture by picture; stiff things (head, hands, boots) hang on bones, whose places are stored picture by picture. A figure is a list of parts, so another head or another coat is another list."""
import ctypes, json, os, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H / "cloth")]; Image.MAX_IMAGE_PIXELS = None
if __name__ == "__main__": os.environ["PERSON"] = sys.argv[1]
from describe import body, moves, person
import _j_cut as K, _j_rig as S, boots as BO, coat_paint as CP, dress as DR, hand as HA, worn as WO
from _j_rig import REST, V, ramp, unit
from dress import normals, lay
B, ART, OUT = H.parent / "build/people", H.parent / "art/people", Path(os.environ.get("PACKS", H.parent / "packs")) / "people/walkers";          # PACKS: another folder, to try something without touching the game's
Q = 16000.0; f32 = np.float32
# how much of everything somebody gets: pictures of the walk and of the standing, how fine the cloth is (metres), hairs, dots of the skin's and the neck's picture
FINE = dict(fine=dict(walk=48, stand=24, cloth=(0.0080, 0.0110, 0.0085), hair=20000, skin=2048, neck=1024), plain=dict(walk=32, stand=12, cloth=(0.0125, 0.0165, 0.0125), hair=9000, skin=1024, neck=512))
PAINTED = {**dict(parka=(0.083, 0.080, 0.043), jeans=(0.026, 0.034, 0.055)), **{k: v[0] for k, v in CP.CLOTH.items()}}          # the colours the shared pictures of the cloth were painted in (coat_paint.py)
BONES = ["head", "neck", "chest", "handL", "handR", "footL", "footR", "toeL", "toeR"]
quat = lambda R: np.array([S._quat(r) for r in R]); say = lambda *a: print(*a, flush=True)


def off_neck(X, at, ups, skins, free=0.0045, down=0, turn=0):
    """Moves a collar out where it lies in the neck, all its layers together. X: the coat in every picture; at: the neck's joint in each; ups: the skull's joint in each: a neck leans forward, and a line straight up from its joint soon runs behind it; skins: the neck round its joint, in every picture; down: rows below the last skin that are kept clear too. -> the most"""
    A, Z = 72, 0.006; box = lambda p: (np.floor((np.arctan2(p[..., 0], p[..., 1]) + np.pi) / (2 * np.pi) * A).astype(int) % A, np.floor((p[..., 2] + 0.12) / Z).astype(int)); n = 40; most = 0.0
    for x, j, up_, skin in zip(X, at, ups, skins):
        way = (up_ - j)[:2] / (up_ - j)[2]; mid = lambda p: np.c_[p[:, :2] - V(0, -0.020) - way * p[:, 2:].clip(-0.02, 0.12), p[:, 2]]; skin = mid(skin); r = np.hypot(skin[:, 0], skin[:, 1]); a, z = box(skin); ok = (z >= 0) & (z < n) & (r < 0.090); neck = np.zeros((A, n)); np.maximum.at(neck, (a[ok], z[ok]), r[ok]); neck = np.max([np.roll(neck, k_, 0) for k_ in range(-turn, turn + 1)], 0)          # he looks round in it
        for _ in range(down): neck[:, :-1] = np.where(neck[:, :-1] > 0, neck[:, :-1], np.where(neck[:, 1:] > 0, neck[:, 1:] + 0.0015, 0))
        q = mid(x - j); r = np.hypot(q[:, 0], q[:, 1]); a, z = box(q); m = np.where((z >= 0) & (z < n) & (r < 0.15) & (r > 0.02))[0]; a, z, r = a[m], z[m], r[m]; rn = neck[a, z]; lack = np.where((rn > 0) & (r > rn - 0.034), np.maximum(rn + free - r, 0), 0); L = np.zeros((A, n)); np.maximum.at(L, (a, z), lack)
        for _ in range(12 if turn else 3): L = np.maximum(L, 0.25 * (np.roll(L, 1, 0) + np.roll(L, -1, 0)) + 0.25 * (np.roll(L, 1, 1) + np.roll(L, -1, 1)))          # softly into what is beside it
        push = L[a, z] * ramp(rn + 0.055 - r, 0, 0.030) * (rn > 0); x[m, :2] += q[m, :2] / r[:, None] * push[:, None]; most = max(most, push.max(initial=0))
    return most


def necks(name, clips):
    """The skin of the neck round its joint in every picture: it turns inside a collar that stays with the shoulders."""
    d_ = np.load(B / f"coat/dressed_{name}_00.npz"); P = np.load(B / f"{name}_rest.npz")["face_V"] * DR.KM; z = P[:, 2]; a, b = DR.tied(P); W = np.zeros((len(P), len(S.NAMES))); W[:, S.NAMES.index("head")], W[:, S.NAMES.index("neck")], W[:, S.NAMES.index("chest")] = a, (1 - a) * b, (1 - a) * (1 - b); on = ~d_["face_hide"]
    J0, R0 = ({b_: c_[b_][0] for b_ in c_} for c_ in (clips[0].J, clips[0].R)); X = P + S.EYES + (d_["face"] - S.skin(P + S.EYES, W, J0, R0)) @ R0["neck"]; out = []          # bent the way the game bends it, or a few mm are missing
    for c in clips:
        rest, q, j = bones(c)
        for k in range(c.n): out.append((sum(w_[:, None] * ((X - rest[b_]) @ _mat(q[k, b_]).T + j[k, b_]) for b_, w_ in ((0, a), (1, (1 - a) * b), (2, (1 - a) * (1 - b)))) - c.J["neck"][k])[on])
    return out


def shaft(V):
    """The top of a boot, laced tight: slimmer from the ankle up, where only the trouser leg sees it."""
    V = np.asarray(V, float).copy(); k = ramp(V[:, 2], 0.0, 0.045)
    if k.max() > 0: m = V[V[:, 2] > V[:, 2].max() - 0.02, :2].mean(0) if V[:, 2].max() > 0.02 else V[k > 0, :2].mean(0); V[:, :2] += (m - V[:, :2]) * (0.24 * k)[:, None]
    return V


def off_boots(X, left, clips, shoes, free=0.0035):
    """A trouser leg lies round the shaft of the boot, never in it: moved out from the shin where it does. -> the most"""
    A, Z, n = 48, 0.008, 34; box = lambda q: (np.floor((np.arctan2(q[:, 0], q[:, 1]) + np.pi) / (2 * np.pi) * A).astype(int) % A, np.floor((q[:, 2] + 0.05) / Z).astype(int)); most, f = 0.0, 0; up = shaft(np.load(B / f"{shoes}.npz")["upper|V"])
    for c in clips:
        for k in range(c.n):
            J, R = {b: c.J[b][k] for b in c.J}, {b: c.R[b][k] for b in c.R}
            for s in "LR":
                M = R["shin" + s]; b = (BO.stand(up, J, R, s) - J["ankle" + s]) @ M; b = b[b[:, 2] > -0.045]; r = np.hypot(b[:, 0], b[:, 1]); a, z = box(b); ok = (z >= 0) & (z < n) & (r < 0.078); g = np.zeros((A, n)); np.maximum.at(g, (a[ok], z[ok]), r[ok]); g = np.maximum(g, 0.999 * np.maximum(np.roll(g, 1, 0), np.roll(g, -1, 0)))
                w = np.where(left if s == "L" else ~left)[0]; q = (X[f, w] - J["ankle" + s]) @ M; r = np.hypot(q[:, 0], q[:, 1]); a, z = box(q); m = (z >= 0) & (z < n) & (r < 0.16) & (r > 0.01); w, q, r, a, z = w[m], q[m], r[m], a[m], z[m]
                L = np.zeros((A, n)); np.maximum.at(L, (a, z), np.where(g[a, z] > 0, np.maximum(g[a, z] + free - r, 0), 0)); L = np.minimum(L, 0.03)
                for _ in range(3): L = np.maximum(L, 0.25 * (np.roll(L, 1, 0) + np.roll(L, -1, 0)) + 0.25 * np.c_[L[:, 1:], L[:, -1:]] + 0.25 * np.c_[L[:, :1], L[:, :-1]])
                p = L[a, z]; q[:, :2] += q[:, :2] / r[:, None] * p[:, None]; X[f, w] = q @ M.T + J["ankle" + s]; most = max(most, p.max(initial=0))
            f += 1
    return most


def off_wrists(X, sleeve, clips, name, free=0.003):
    """A cuff lies round the wrist, never in it: moved out from the bones of the forearm where the hand, as it is drawn, would come through. -> the most"""
    A, Z, lo, n, most, f = 40, 0.006, -0.018, 16, 0.0, 0; th = np.load(B / f"thin_{name}.npz"); c0 = np.load(B / f"walk_{name}.npz"); wide = lambda h: 1 - 0.32 * ramp(h, 0.012, 0.034) - 0.52 * ramp(h, 0.034, 0.062)
    ax = {s: unit(REST["elbow" + s] - REST["wrist" + s]) for s in "LR"}; own = {}
    for s in "LR": q = (th["hand" + s + "_V"].astype(float) - c0["J_wrist" + s][0]) @ c0["R_hand" + s][0]; h = q @ ax[s]; on = h[:, None] * ax[s]; q = on + (q - on) * wide(h)[:, None]; own[s] = q[(h > lo) & (h < 0.075)]
    for c in clips:
        for k in range(c.n):
            for s in "LR":
                W, R = c.J["wrist" + s][k], c.R["hand" + s][k]; a = unit(c.J["elbow" + s][k] - W); u = unit(np.cross(a, R @ np.array([1.0, 0, 0]) if abs(a @ (R @ np.array([1.0, 0, 0]))) < 0.9 else R @ np.array([0, 1.0, 0]))); M = np.stack([u, np.cross(a, u), a], 1)
                box = lambda q: (np.floor((np.arctan2(q[:, 0], q[:, 1]) + np.pi) / (2 * np.pi) * A).astype(int) % A, np.floor((q[:, 2] - lo) / Z).astype(int))
                b = own[s] @ R.T @ M; r = np.hypot(b[:, 0], b[:, 1]); i, z = box(b); ok = (z >= 0) & (z < n); g = np.zeros((A, n)); np.maximum.at(g, (i[ok], z[ok]), r[ok]); g = np.maximum(g, 0.999 * np.maximum(np.roll(g, 1, 0), np.roll(g, -1, 0)))
                w = np.where(sleeve[s])[0]; w = w[((X[f, w] - W) ** 2).sum(1) < 0.0225]; q = (X[f, w] - W) @ M; r = np.hypot(q[:, 0], q[:, 1]); i, z = box(q); m = (z >= 0) & (z < n) & (r < 0.10) & (r > 0.006); w, q, r, i, z = w[m], q[m], r[m], i[m], z[m]
                if not len(w): continue
                L = np.zeros((A, n)); np.maximum.at(L, (i, z), np.where(g[i, z] > 0, np.maximum(g[i, z] + free - r, 0), 0)); L = np.minimum(L, 0.018)
                for _ in range(3): L = np.maximum(L, 0.25 * (np.roll(L, 1, 0) + np.roll(L, -1, 0)) + 0.25 * np.c_[L[:, 1:], L[:, -1:]] + 0.25 * np.c_[L[:, :1], L[:, :-1]])
                v = L[i, z]; q[:, :2] += q[:, :2] / r[:, None] * v[:, None]; X[f, w] = q @ M.T + W; most = max(most, v.max(initial=0))
            f += 1
    return most


def off_legs(X, T, skirt, clips, free=0.004):
    """The skirt of a long coat hangs outside the trousers, never in them: moved out along the trousers' own surface where a leg would come through. -> the most"""
    from scipy.sparse import coo_matrix
    n = X.shape[1]; e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); G = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); G.data[:] = 1; deg = np.maximum(np.asarray(G.sum(1)).ravel(), 1); most, f = 0.0, 0
    for c in clips:
        L = K.Cut("trousers", float(c.d["trousers_h"])); Y = c.cloth("trousers")
        for k in range(c.n):
            w = np.where(skirt & (X[f, :, 2] < c.J["pelvis"][k][2] + 0.02))[0]; f += 1
            if not len(w): continue
            y = Y[k]; N = normals(y, L.T)
            for _ in range(2):
                q = X[f - 1, w]; dd, ii = cKDTree(y).query(q, k=4, workers=-1); a = 1 / (dd + 1e-3); a = (a / a.sum(1, keepdims=True))[..., None]; at, nn = (y[ii] * a).sum(1), unit((N[ii] * a).sum(1)); s = ((q - at) * nn).sum(1)
                D = np.zeros((n, 3)); D[w] = nn * (np.clip(free - s, 0, 0.03) * (dd[:, 0] < 0.035))[:, None]
                for _ in range(4): M = (G @ D) / deg[:, None]; D = np.where((np.linalg.norm(M, axis=1) > np.linalg.norm(D, axis=1))[:, None], M, D)
                D *= ramp(c.J["pelvis"][k][2] + 0.02 - X[f - 1, :, 2], 0, 0.08)[:, None]; X[f - 1] += D; most = max(most, np.linalg.norm(D, axis=1).max())
    return most


def lib():
    so = B / "vis.dylib"; c = H.parent / "hands/vis.c"
    if not so.exists() or so.stat().st_mtime < c.stat().st_mtime: subprocess.run(["clang", "-O3", "-ffast-math", "-fblocks", "-shared", "-o", str(so), str(c)], check=True)
    return ctypes.CDLL(str(so))
P_ = lambda a: a.ctypes.data_as(ctypes.c_void_p)
nd = 96; _i = np.arange(nd) + 0.5; _p, _t = np.arccos(1 - 2 * _i / nd), np.pi * (1 + 5**0.5) * _i; DIRS = np.ascontiguousarray(np.stack([np.cos(_t) * np.sin(_p), np.sin(_t) * np.sin(_p), np.cos(_p)], 1), f32)
def seen(HV, HT, P, N, lift):
    """Metres in. hands/vis.c looks at half a metre round nought in millimetres, half a millimetre to a dot: once with the whole body made small enough (a dot is 2 mm), and once more round the head as large as it is."""
    HV, P, N = (np.asarray(a, float) for a in (HV, P, N)); HT = np.ascontiguousarray(HT, np.int32); out = np.zeros((len(P), nd), np.uint8); mid = (HV.max(0) + HV.min(0)) / 2; body_ = 250 / np.linalg.norm(HV - mid, axis=1).max(); head = np.array([mid[0], mid[1], HV[:, 2].max() - 0.13]); top = HV[HV[:, 2] > head[2]]; head[:2] = top[:, :2].mean(0)
    def look(c, k, w):
        v, q, n = (np.ascontiguousarray(a, f32) for a in ((HV - c) * k, (P[w] - c) * k, N[w])); o = np.zeros((len(w), nd), np.uint8); lib().seen(P_(v), len(v), P_(HT), len(HT), P_(q), P_(n), len(q), P_(DIRS), nd, ctypes.c_float(max(lift * k, 0.5)), P_(o)); out[w] = o
    near = np.linalg.norm(P - head, axis=1) < 0.20; look(mid, body_, np.where(~near)[0])
    if near.any(): look(head, 1000.0, np.where(near)[0])
    return out.astype(f32)


def oct16(n): n = n / (np.abs(n).sum(-1, keepdims=True) + 1e-12); s = np.where(n[..., :2] >= 0, 1.0, -1.0); e = np.where(n[..., 2:] >= 0, n[..., :2], (1 - np.abs(n[..., [1, 0]])) * s); return np.round(e * 32767).astype(np.int16)
def pack(P, N): o = np.zeros(P.shape[:-1], np.dtype([("p", "<i2", 3), ("n", "<i2", 2)])); assert np.abs(P).max() < 2.04, np.abs(P).max(); o["p"] = np.round(P * Q); o["n"] = oct16(N); return o
def lighter(X, T, cell):
    """The same corners, fewer triangles: those that lie together become one. Not the outside with the lining, though, nor one end of the cloth's picture with the other: that tears a coat open."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    T = np.asarray(T); n = len(X); _, first, w = np.unique(np.round(X * 20000).astype(np.int64), axis=0, return_index=True, return_inverse=True); w = w.ravel(); P = X[first]; W = w[T]          # one place, however many corners lie there
    f = np.cross(P[W[:, 1]] - P[W[:, 0]], P[W[:, 2]] - P[W[:, 0]]); N = np.zeros_like(P)
    for c in range(3): np.add.at(N, W[:, c], f)
    used = np.zeros(len(P), bool); used[W] = True; big = np.linalg.norm(N, axis=1); N = N / np.maximum(big, 1e-12)[:, None]
    _, cube = np.unique(np.floor(P / cell).astype(np.int64), axis=0, return_inverse=True); cube = cube.ravel(); o = np.lexsort((-big * used, cube)); lead = np.zeros(cube.max() + 1, int); lead[cube[o][::-1]] = o[::-1]
    inv = cube * 2 + ((N * N[lead[cube]]).sum(1) < -0.2); _, inv = np.unique(inv, return_inverse=True); inv = inv.ravel(); m = np.zeros((inv.max() + 1, 3)); np.add.at(m, inv[used], P[used]); m /= np.maximum(np.bincount(inv[used], minlength=len(m)), 1)[:, None]
    many = np.bincount(w, minlength=len(P)) > 1; d = ((P - m[inv]) ** 2).sum(1) + np.where(used, 0, 1e3) + np.where(many, 0, cell**2); o = np.lexsort((d, inv)); best = o[np.r_[True, inv[o][1:] != inv[o][:-1]]]          # where the picture's edge runs, the edge stays
    t = inv[W]; ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); t, T = best[t[ok]], T[ok]
    isle = connected_components(coo_matrix((np.ones(3 * len(T)), (T.ravel(), T[:, [1, 2, 0]].ravel())), (n, n)), False)[1]; at = {(a, b): k for k, (a, b) in enumerate(zip(w.tolist(), isle.tolist()))}
    return np.array([at.get((a, b), c) for a, b, c in zip(t.ravel().tolist(), isle[T.ravel()].tolist(), first[t.ravel()].tolist())], int).reshape(-1, 3)


class Clip:
    def __init__(s, move, n, name=None):
        s.move, s.n, s.name = move, n, name; w = np.load(B / f"walk_{move}.npz"); d = np.load(B / f"coat/coarse_walk_{move}.npz"); s.d = d; s.seconds, s.speed = float(w["seconds"]), float(w["speed"]); at = np.arange(n) * 64 / n; a = np.floor(at).astype(int); s.a, s.b, s.f = a % 64, (a + 1) % 64, at - a
        s.J = {k[2:]: s.mix(w[k]) for k in w.files if k[:2] == "J_"}; R = {k[2:]: w[k] for k in w.files if k[:2] == "R_"}; s.R = {k: np.array([S.about(*S_axis(r[i], r[j], f)) @ r[i] if f > 1e-6 else r[i] for i, j, f in zip(s.a, s.b, s.f)]) for k, r in R.items()}
    def mix(s, X): f = s.f.reshape((-1,) + (1,) * (X.ndim - 1)); return X[s.a] * (1 - f) + X[s.b] * f
    def cloth(s, g): return s.mix(s.d[g + "_loop"].astype(np.float64))
def S_axis(A, B_, k): D = B_ @ A.T; w = V(D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]); an = np.arctan2(np.linalg.norm(w) / 2, (np.trace(D) - 1) / 2); return (w if np.linalg.norm(w) > 1e-9 else V(0, 0, 1)), an * k


def bones(c):
    """Per picture and bone: turning, where its joint is; and the joint at rest."""
    rest, q, j = [], [], []
    for b in BONES:
        if b[:3] == "toe":
            n = b[-1]; s = 1 if n == "L" else -1; F0 = S.rz(18.8 * s); F = c.R["foot" + n] @ F0; an = np.arcsin(np.clip(-(F @ np.array([0, -1.0, 0]))[:, 2], 0, 1)) * 0.92; pv = V(0, -0.112, -0.095); Bx = np.array([[[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]] for a in an]); rest.append(F0 @ pv + REST["ankle" + n]); q.append(quat(F @ Bx @ F0.T)); j.append(F @ pv + c.J["ankle" + n])
        else: k = S.BONES[b][0]; rest.append(REST[k]); q.append(quat(c.R[b])); j.append(c.J[k])
    q = np.stack(q, 1)
    for i in range(1, len(q)): q[i] *= np.sign((q[i] * q[i - 1]).sum(-1, keepdims=True))
    return np.array(rest), q, np.stack(j, 1)


def make(name, maps=()):
    if (B / f"{name}_rest.npz").stat().st_mtime > (B / f"coat/dressed_{name}_00.npz").stat().st_mtime: raise SystemExit(f"{name}'s head is newer than the clothes laid on it: run people/body.sh {name} from=dress")
    global NOW; NOW = name; me, about = person(name), body(name); fine = FINE[about["cloth"]]; walk, stand = fine["walk"], fine["stand"]; size_ = about["tall"] / 1.75; dye = about["dye"]; stands = moves(name)[1]
    OUT.mkdir(parents=True, exist_ok=True); clips = [Clip(name, walk), Clip(stands, stand)] + [Clip(f"{name}_{m}", n, m.split("_")[-1]) for m, n in about["more"].items()]; blob, size = [], 0; meta = dict(name=name, loop=round(clips[0].speed * clips[0].seconds, 4), walk=walk, stand=stand, standSeconds=clips[1].seconds, bones=BONES, scale=Q, parts=[], hair=[])
    def put(a):
        nonlocal size
        b = np.ascontiguousarray(a).tobytes(); at = size; b += b"\0" * (-len(b) % 256); blob.append(b); size += len(b); return at
    fr = [bones(c) for c in clips]; q = np.concatenate([a[1] for a in fr]); j = np.concatenate([a[2] for a in fr]); meta["size"] = round(size_, 4); meta["rest"] = np.round(fr[0][0] * size_, 6).tolist(); meta["track"] = put(np.concatenate([q[..., [1, 2, 3, 0]], j * size_, np.zeros(j.shape[:2] + (1,))], -1).astype(f32)); rest = fr[0][0]
    # how high heel and toe are when a boot stands, and how far a round of the walk really goes: as far as the ball of a boot on the ground is left behind
    q0, j0 = fr[0][1], fr[0][2]; at = lambda b, p: np.einsum("fij,j->fi", np.array([_mat(x) for x in q0[:, b]]), p - rest[b]) + j0[:, b]; meta["floor"] = [0.0] * len(BONES); per = []
    for b in (5, 6):
        t = rest[b + 2]; ball = at(b, np.array([t[0], t[1], 0])); low = np.minimum(at(b, np.array([rest[b][0], rest[b][1] + 0.03, 0]))[:, 2], at(b + 2, np.array([t[0] * 1.06, t[1] - 0.07, 0]))[:, 2]); f = float(np.percentile(low, 5)); meta["floor"][b] = round(f * size_, 4)
        d = np.roll(ball[:, 1], -1) - ball[:, 1]; both = (low < f + 0.006) & (np.roll(low, -1) < f + 0.006); per.append(np.median(d[both]))
    at0 = walk + stand; meta["more"] = []
    for c in clips[2:]: meta["more"].append(dict(name=c.name, first=at0, count=c.n, seconds=round(c.seconds, 4), loop=round(c.speed * c.seconds * size_, 4))); at0 += c.n
    was = meta["loop"]; meta["loop"] = round(float(np.mean(per)) * walk * size_, 4); meta["pace"] = round(meta["loop"] / clips[0].seconds, 3); say("a round goes", meta["loop"], "m by the boots,", round(was * size_, 4), "by the clip, at", meta["pace"], "m/s; left and right boot", np.round(np.array(per) * walk * size_, 3))
    full = []                                                # every part in two pictures, for the shade
    pics = [(0, 0), (0, walk // 4), (0, walk // 2), (1, 0)]; at_ = lambda c, k: k if c == 0 else walk + k
    parts = []
    def part(tag, mat, uv, T, lists, X=None, N=None, bone=None, tint=None, rough=None, side=0, leg=None, arm=None): parts.append(dict(arm=arm, leg=leg, tag=tag, mat=mat, uv=uv, T=T, lists=lists, X=X, N=N, bone=bone, tint=tint if tint is not None else np.ones((len(uv), 3)), rough=rough if rough is not None else np.full(len(uv), 0.5), side=side))
    # how far along an arm a point of the coat is: 0 is the coat itself, 1 to 127 from the left shoulder to the wrist, 128 to 255 the right one. At the seam nothing, or it would come apart when an arm is moved
    def along(P, arm):
        o = np.zeros(len(P)); body_ = P[~arm]
        for n, s in (("L", 1), ("R", -1)):
            S_, E_, W_ = (clips[1].J[k + n][0] for k in ("shoulder", "elbow", "wrist")); f = lambda a, b: (((P - a) @ (b - a)) / ((b - a) @ (b - a))).clip(0, 1); u, v_ = f(S_, E_), f(E_, W_); d = cKDTree(body_[np.linalg.norm(body_ - S_, axis=1) < 0.19]).query(P)[0]; du, dv = np.linalg.norm(P - S_ - u[:, None] * (E_ - S_), axis=1), np.linalg.norm(P - E_ - v_[:, None] * (W_ - E_), axis=1); a = np.where(dv < du, 1 + v_, u) * ramp(d, 0, 0.11); mine = arm & (P[:, 0] * s > 0); o[mine] = np.round(a[mine] / 2 * 126) + (1 if s > 0 else 129)
        return o
    # ---- cloth: the fine fall read at the corners of a coarser cutting, with a turned edge all round
    trims = {}
    coat_ = None
    for g, h2, mat in zip(("jacket", "trousers", "shirt"), fine["cloth"], (about["coat"], about["trousers"], "tint")):
        c2 = K.Cut(g, h2); T = c2.T; got = []
        for c in clips:                                      # each movement may have fallen at a fineness of its own
            c1 = K.Cut(g, float(c.d[g + "_h"])); X1 = c.cloth(g); m = len(X1); N1 = np.stack([normals(x, c1.T) for x in X1])
            if g == "jacket": pc, u = np.zeros(c1.n, int), np.zeros(c1.n); pc[c1.weld] = c1.piece; u[c1.weld] = c1.uv[:, 0]; near = ramp(0.060 - np.abs(u), 0, 0.02); X1 = X1 + N1 * (near * np.where(pc == c1.names.index("frontL"), 0.0022, np.where(pc == c1.names.index("frontR"), -0.0016, 0)))[None, :, None]; trims.setdefault("got", []).extend(DR.trim(c1, x, 14, 6) for x in X1)
            Y = c2.take(c1, np.concatenate([X1, N1], 2).transpose(1, 0, 2).reshape(c1.n, -1)); Y = Y if len(Y) == c2.n else c2.sew(Y); got.append(Y.reshape(c2.n, m, 6).transpose(1, 0, 2))
        Y = np.concatenate(got); m = len(Y); X, N = Y[..., :3], unit(Y[..., 3:])
        if g == "jacket" and "hoodL" in c2.names and not c2.up:                                    # the back stays behind the hood that lies on it
            pc = np.zeros((c2.n, 2), bool); hood = np.array(["hood" in q for q in c2.names])[c2.piece]; pc[c2.weld[hood], 0] = True; pc[c2.weld[~hood], 1] = True; ho, bo = np.where(pc[:, 0])[0], np.where(pc[:, 1] & ~pc[:, 0])[0]; both = np.where(pc.all(1))[0]; most = 0
            for i in range(m):
                bo_ = bo[X[i, bo, 2] > X[i, both, 2].min() - 0.10]; free = ramp(cKDTree(X[i, both]).query(X[i, bo_])[0], 0.0, 0.010); dd, ii = cKDTree(X[i, ho]).query(X[i, bo_], k=3); nn = unit(N[i, ho[ii]].mean(1)); s_ = ((X[i, bo_] - X[i, ho[ii]].mean(1)) * nn).sum(1); up = np.maximum(0.0022 - s_, 0) * (dd[:, 0] < 0.014) * (s_ > -0.014) * ((N[i, bo_] * nn).sum(1) < 0.2) * free; X[i, bo_] += nn * up[:, None]; most = max(most, up.max())
            say("back pushed behind the hood by at most, mm", round(most * 1000, 1))
        if g == "jacket":
            if about["carry"] in ("bag", "backpack"):
                on = np.zeros(c2.n, bool); on[c2.weld[c2.of("frontL", "frontR", "back")]] = True; JJ, RR = ([{a: x[a][k] for a in x} for c in clips for x in ((c.J if w_ else c.R),) for k in range(len(c.J["neck"]))] for w_ in (1, 0))
                bv, bt_, bc, br_, X = WO.carried(about["carry"], dye.get(about["carry"], [0.03, 0.03, 0.032]), X, N, T, on, JJ, RR, [c.n for c in clips]); bag_ = (bv, np.stack([normals(x, bt_) for x in bv]), bt_, bc, br_)
            if about["coat"] == "overshirt":                 # an open collar lies on the neck, never in it
                d_ = np.load(B / f"coat/dressed_{name}_00.npz"); say("collar lifted off the neck by at most, mm", round(1000 * off_neck(X, *(np.concatenate([c.J[b_] for c in clips]) for b_ in ("neck", "skull")), necks(name, clips), 0.007, turn=4), 1)); N = np.stack([normals(x, T) for x in X])
            on_ = lambda s: np.isin(np.arange(c2.n), c2.weld[np.isin(np.array(c2.names)[c2.piece], ["sleeve" + s, "cuff" + s])]); say("cuffs moved off the wrists by at most, mm", round(1000 * off_wrists(X, {s: on_(s) for s in "LR"}, clips, name), 1)); N = np.stack([normals(x, T) for x in X])
            if about["coat"] == "wool": sk_ = np.zeros(c2.n, bool); sk_[c2.weld[c2.of(*[q for q in c2.names if q[:5] == "front" or q[:4] == "back"])]] = True; say("coat moved off the trousers by at most, mm", round(1000 * off_legs(X, T, sk_, clips), 1)); N = np.stack([normals(x, T) for x in X])
            pc = np.array([q == "collar" and about["coat"] == "overshirt" for q in c2.names])[c2.piece]; own_ = np.ones(c2.n, bool); own_[c2.weld[pc]] = False; coat_ = (X, N, own_)
        if g == "trousers":
            of = np.zeros(c2.n, bool); of[c2.weld] = np.array([q[-1] == "L" for q in c2.names])[c2.piece]; say("trousers moved off the boots by at most, mm", round(1000 * off_boots(X, of, clips, about["shoes"]), 1)); N = np.stack([normals(x, T) for x in X])
        if g == "shirt" and about["coat"] == "overshirt":        # its neckband lies on the skin, never in it
            d_ = np.load(B / f"coat/dressed_{name}_00.npz"); say("T-shirt lifted off the neck by at most, mm", round(1000 * off_neck(X, *(np.concatenate([c.J[b_] for c in clips]) for b_ in ("neck", "skull")), necks(name, clips), 0.0075, 4), 1)); N = np.stack([normals(x, T) for x in X])
        if g == "shirt":                                     # nothing of it comes through the coat
            flap = coat_[2]          # not the collar: folded over, its inside looks outward
            for i in range(m): cx, cn = coat_[0][i][flap], coat_[1][i][flap]; dd, ii = cKDTree(cx).query(X[i]); s = ((X[i] - cx[ii]) * cn[ii]).sum(1); X[i] -= cn[ii] * (np.maximum(s + 0.004, 0) * (dd < 0.03))[:, None]
        keep = np.ones(len(T), bool)
        if g == "shirt": top = c2.on("band.b1") if "band.b1" in c2.edge else np.arange(c2.n); z = X[0, top, 2].min(); keep = X[0][T].max(1)[:, 2] > z - np.where(X[0][T].mean(1)[:, 1] > X[0, :, 1].mean() - 0.01, 0.012, 0.100)
        if g == "shirt" and about["coat"] == "overshirt":        # open coat: the whole front of the T-shirt stays, so that its cut edge lies under the fronts of the coat
            m_ = X[0][T].mean(1); nk = X[0, top].mean(0); low_ = nk[2] - m_[:, 2]; keep = (low_ < 0.330) & (np.abs(m_[:, 0] - nk[0]) < 0.150) & (m_[:, 1] < nk[1] + 0.030)
        # the free edges get a thickness and a turned-in hem
        e = np.concatenate([T[keep][:, [0, 1]], T[keep][:, [1, 2]], T[keep][:, [2, 0]]]); u_, inv, cnt = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True); rim = e[cnt[inv.ravel()] == 1]; rv = np.unique(rim); c_in = np.zeros((m, c2.n, 3)); deg = np.zeros(c2.n); a = np.r_[u_[:, 0], u_[:, 1]]; b = np.r_[u_[:, 1], u_[:, 0]]; far = ~np.isin(b, rv); np.add.at(deg, a[far], 1)
        for k in range(m): np.add.at(c_in[k], a[far], X[k, b[far]] - X[k, a[far]])
        inn = c_in[:, rv]; inn = unit(inn - N[:, rv] * (inn * N[:, rv]).sum(-1, keepdims=True)); t = 0.0017 if g != "shirt" else 0.0011; R1 = X[:, rv] - N[:, rv] * t; R2 = R1 + inn * 0.013 - N[:, rv] * 0.0004; E0 = X[:, rv]
        w = c2.weld; uv = CP.uvs(c2) if mat != "tint" else c2.uv * 0; first = np.zeros(c2.n, int); first[w] = np.arange(len(w)); n0 = len(w); r = len(rv); idx = np.full(c2.n, -1); idx[rv] = np.arange(r); PX = np.concatenate([X[:, w], E0, R1, R1, R2], 1); PN = np.concatenate([N[:, w], -inn, -inn, -N[:, rv], -N[:, rv]], 1); UV = np.concatenate([uv] + [uv[first[rv]]] * 4); a, b = idx[rim[:, 0]], idx[rim[:, 1]]; band = lambda p, q: np.concatenate([np.c_[n0 + p * r + a, n0 + q * r + a, n0 + p * r + b], np.c_[n0 + p * r + b, n0 + q * r + a, n0 + q * r + b]]); T2 = np.concatenate([c2.tri[keep], band(0, 1), band(2, 3)]); base = c2.tri[keep]
        used, inv = np.unique(T2, return_inverse=True); T2 = inv.reshape(-1, 3); PX, PN, UV = PX[:, used], PN[:, used], UV[used]; back_ = np.zeros(n0 + 4 * r, int); back_[used] = np.arange(len(used)); lists = [T2] + [lighter(PX[0], back_[base], cell) for cell in (0.026, 0.055, 0.110)]
        # how much each point goes with the left and the right boot, when that keeps its place on the ground: nothing at the hip, all of it at the ankle
        z, x = PX[walk, :, 2], PX[walk, :, 0]; low = ((0.80 - z) / 0.68).clip(0, 1); leg = None; pt = np.concatenate([w, rv, rv, rv, rv])[used]; piece = np.array(c2.names)[c2.piece[first[pt]]]
        if g == "trousers": left = np.array([q[-1] == "L" for q in piece]); say("left leg at x", round(float(x[left & (z < 0.5)].mean()), 3)); leg = np.stack([low * left, low * ~left], 1)
        if g == "jacket": k = ramp(x, -0.12, 0.12); arm = np.array([q[:4] in ("slee", "cuff") for q in piece]); leg = np.stack([low * k, low * (1 - k)], 1) * ~arm[:, None]
        if g == "jacket": sleeve = along(PX[walk], arm)
        part(g, mat, UV, T2, lists, X=PX, N=PN, leg=leg, arm=sleeve if g == "jacket" else None, tint=np.tile(dye.get("shirt", [0.030, 0.030, 0.033]), (len(used), 1)) if mat == "tint" else None, rough=np.full(len(used), 0.85)); say(g, len(used), "points", [len(l) for l in lists], "triangles")
    if about["carry"] in ("bag", "backpack"): BX, BN, BT_, BC, BR = bag_; part("carry", "tint", np.zeros((BX.shape[1], 2)), BT_, [BT_] + [lighter(BX[0], BT_, c_) for c_ in (0.012, 0.030, 0.060)], X=BX, N=BN, tint=BC, rough=BR); say(about["carry"], BX.shape[1], "points", len(BT_), "triangles")
    # ---- snaps, cords and their tips ride on the coat
    got = trims["got"]; n = len(got[0][0]); TX = np.stack([g[0] for g in got]); T = got[0][1]; T = np.concatenate([T[:, [0, 1, 2]], T[:, [0, 2, 3]]]); TN = np.stack([normals(x, T) for x in TX]); part("trim", "tint", np.zeros((n, 2)), T, [T] + [T[:0]] * 3, X=TX, N=TN, tint=got[0][2], rough=got[0][3])
    # ---- stiff things
    th = np.load(B / f"thin_{name}.npz"); c0 = np.load(B / f"walk_{name}.npz"); J0 = {k[2:]: c0[k][0] for k in c0.files if k[:2] == "J_"}; R0 = {k[2:]: c0[k][0] for k in c0.files if k[:2] == "R_"}; bi = BONES.index
    def stiff(tag, mat, P, uv, T, lists, W, tint=None, rough=None, N=None, grip=None): part(tag, mat, uv, T, lists, X=P[None], N=(normals(P, T) if N is None else N)[None], bone=W, tint=tint, rough=rough); parts[-1]["grip"] = grip
    def level(tag, P, T):                                    # the light copy uses corners of the full one
        a = [T]
        if tag + "2" + "_V" in th.files: i = cKDTree(P).query(th[tag + "2_V"])[1]; t = i[th[tag + "2_T"]]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; a += [t, t, lighter(P, T, 0.045 if tag != "face" else 0.026)]
        else: a += [T[:0]] * 3
        return a
    for g in ("face", "neck"):
        P, uv, T = th[g + "_V"].astype(float), th[g + "_UV"], th[g + "_T"]; z = P[:, 2]; a, b = DR.tied(P); W = np.zeros((len(P), 9)); W[:, 0], W[:, 1], W[:, 2] = a, (1 - a) * b, (1 - a) * (1 - b); X = P + S.EYES
        if g in ("neck", "face"): q0 = np.load(B / f"coat/dressed_{name}_00.npz")["face"]; k = np.load(B / f"{name}_rest.npz")["face_V"] * DR.KM; i = cKDTree(k).query(P)[1]; Wn = np.zeros((len(P), len(S.NAMES))); Wn[:, S.NAMES.index("head")], Wn[:, S.NAMES.index("neck")], Wn[:, S.NAMES.index("chest")] = W[:, 0], W[:, 1], W[:, 2]; push = q0[i] - S.skin(k[i] + S.EYES, Wn, J0, R0); far_ = np.linalg.norm(push, axis=1); say(g, "moved to where it was dressed, mm: whole", round(1000 * np.median(far_), 2), "most", round(1000 * far_.max(), 1), "above the jaw", round(1000 * far_[z > -0.07].max(initial=0), 2)); X = X + push @ R0["neck"]
        if about["hat"]: from skull import Skull; dhat = cKDTree(WO.Hat(about["hat"], Skull(name, 0.005), (0.1, 0.1, 0.1)).P).query(P + S.EYES)[0]
        roots = np.load(B / f"{name}_rest.npz")["s_hair"][:, 0].astype(float); near_ = cKDTree(roots).query(P, k=12)[0][:, -1]; dark_ = 1 - 0.88 * ramp(near_, 0.0045, 0.0022)          # skin with hair growing out of it is dark with it
        if g == "neck": d0_ = np.load(B / f"coat/dressed_{name}_00.npz"); sv_ = d0_["shirt_V"].astype(float); fp = d0_["face"][i]; mid = np.median(fp[:, :2], 0); turn_ = lambda p: np.round((np.arctan2(p[:, 0] - mid[0], p[:, 1] - mid[1]) + np.pi) * 12).astype(int); high = np.full(80, -9.0); sv_ = sv_[np.hypot(*(sv_[:, :2] - mid).T) < 0.13]; np.maximum.at(high, turn_(sv_), sv_[:, 2]); under = ramp(high[turn_(fp)] - fp[:, 2], 0.001, 0.005); dark_ = dark_ * (1 - 0.95 * under)          # what is under the T-shirt shows, if at all, as T-shirt
        if about["hat"]: dark_ = dark_ * (1 - 0.50 * ramp(dhat, 0.024, 0.003))          # and under the edge of a hat
        lists = level(g, P, T)
        if about["hood"] != "up":                            # skin that lies farther out than the cloth at its own height, below the collar's edge, could only be seen by coming through
            d0_ = np.load(B / f"coat/dressed_{name}_00.npz"); TJ = d0_["jacket_T"]; V_ = d0_["jacket_V"].astype(float); jv = np.concatenate([V_, V_[TJ].mean(1), *((V_[TJ[:, k]] + V_[TJ[:, (k + 1) % 3]]) / 2 for k in range(3))]); fp = d0_["face"][cKDTree(np.load(B / f"{name}_rest.npz")["face_V"] * DR.KM).query(th[g + "_V"].astype(float))[1]].astype(float); mid = d0_["J"][0][:2].astype(float)
            for _ in range(3): a_ = np.round((np.arctan2(jv[:, 0] - mid[0], jv[:, 1] - mid[1]) + np.pi) * 12).astype(int); ok_ = (np.hypot(*(jv[:, :2] - mid).T) < 0.13) & (jv[:, 2] > d0_["J"][0][2] - 0.05); rim_ = [jv[ok_ & (a_ == q_)] for q_ in range(76)]; mid = np.mean([r_[r_[:, 2].argmax(), :2] for r_ in rim_ if len(r_)], 0)          # the middle of the collar's edge
            jv = jv[(np.hypot(*(jv[:, :2] - mid).T) < 0.16) & (jv[:, 2] > d0_["J"][0][2] - 0.10)]; where = lambda p: np.stack([np.cos(a_ := np.arctan2(p[:, 0] - mid[0], p[:, 1] - mid[1])) * 0.07, np.sin(a_) * 0.07, p[:, 2]], 1); near = cKDTree(where(jv)).query_ball_point(where(fp), 0.006); rj = np.hypot(*(jv[:, :2] - mid).T); rs = np.hypot(*(fp[:, :2] - mid).T); inner = np.array([rj[n_].min() if n_ else 9.0 for n_ in near]); turn_ = lambda p: np.round((np.arctan2(p[:, 0] - mid[0], p[:, 1] - mid[1]) + np.pi) * 12).astype(int); high = np.full(80, -9.0); np.maximum.at(high, turn_(jv), jv[:, 2])
            gone = (rs > inner - 0.0015) & (high[turn_(fp)] - fp[:, 2] > 0.008) & (fp[:, 1] - mid[1] > -0.35 * rs); lists = [t[~gone[t].any(1)] for t in lists]
            near_ = cKDTree(jv).query(fp)[0]; dark_ = dark_ * (1 - 0.45 * ramp(near_, 0.020, 0.003))          # little light gets down to where the neck goes into the coat
            if g == "neck" and about["collar"]:              # the stand of a shirt's collar: it shows a few millimetres above the coat's
                fa_ = np.load(B / f"{name}_rest.npz")["face_V"] * DR.KM; fq = d0_["face"].astype(float); Wf = np.stack(DR.tied(fa_), 1); Wa = np.zeros((len(fa_), len(S.NAMES))); Wa[:, S.NAMES.index("head")], Wa[:, S.NAMES.index("neck")], Wa[:, S.NAMES.index("chest")] = Wf[:, 0], (1 - Wf[:, 0]) * Wf[:, 1], (1 - Wf[:, 0]) * (1 - Wf[:, 1]); Xf = fa_ + S.EYES + (fq - S.skin(fa_ + S.EYES, Wa, J0, R0)) @ R0["neck"]
                n_ = 72; an = np.arange(n_) / n_ * 2 * np.pi - np.pi; dirs = np.stack([np.sin(an), np.cos(an)], 1); tops = np.array([high[t_ - 1:t_ + 2].max() for t_ in np.round((an + np.pi) * 12).astype(int).clip(1, 78)]); tops = np.convolve(np.r_[tops[-3:], tops, tops[:3]], np.ones(7) / 7, "valid"); lv = np.array([-0.030, -0.018, -0.008, 0.0, 0.0035, 0.0050, 0.0046, 0.0, -0.012]); inn_ = np.array([0, 0, 0, 0, 0, 0.0004, 0.0012, 0.0014, 0.0014]); near3 = cKDTree(np.c_[(fq[:, :2] - mid) / np.maximum(np.hypot(*(fq[:, :2] - mid).T), 1e-6)[:, None] * 0.07, fq[:, 2]]); rf = np.hypot(*(fq[:, :2] - mid).T); jn = cKDTree(where(jv)[:, [1, 0, 2]]); pts, wts, idx_ = [], [], []
                for h_, in_ in zip(lv, inn_):
                    lvl_ = np.c_[dirs * 0.07, tops + h_]; ii = near3.query(lvl_, k=6)[1]; rr = np.median(rf[ii], 1) + 0.0030 - in_; cap_ = np.array([rj[q_].min() if q_ else 9.0 for q_ in jn.query_ball_point(lvl_, 0.006)]); rim_r = np.array([rj[q_].min() if q_ else 9.0 for q_ in jn.query_ball_point(np.c_[dirs * 0.07, tops - 0.004], 0.006)]); rr = np.minimum(rr, np.where(h_ < 0.001, cap_, rim_r + 0.0025) - 0.0015); rr = np.convolve(np.r_[rr[-2:], rr, rr[:2]], np.ones(5) / 5, "valid"); tgt = np.c_[mid + dirs * rr[:, None], tops + h_]; i0 = ii[:, 0]; pts.append(Xf[i0] + (tgt - fq[i0]) @ R0["neck"]); wts.append(np.c_[np.zeros(n_), Wf[i0, 1] * 0.6, 1 - Wf[i0, 1] * 0.6])
                PC = np.concatenate(pts); WC = np.zeros((len(PC), 9)); WC[:, :3] = np.concatenate(wts); g_ = np.arange(len(PC)).reshape(len(lv), n_); a_, b_ = g_[:-1], g_[1:]; TC = np.concatenate([np.stack([a_, np.roll(a_, -1, 1), np.roll(b_, -1, 1)], -1).reshape(-1, 3), np.stack([a_, np.roll(b_, -1, 1), b_], -1).reshape(-1, 3)]); nn_ = normals(PC, TC); TC = TC if (nn_[:3 * n_] * (PC[:3 * n_] - PC.mean(0)))[:, :2].sum() > 0 else TC[:, ::-1]; cc = np.array(dye.get("shirt", [0.2, 0.2, 0.2])) * np.repeat([0.5, 0.6, 0.75, 0.9, 1.0, 1.05, 0.9, 0.5, 0.35], n_)[:, None]; shirt_collar = (PC, TC, WC, cc); say("shirt collar", len(PC), "points; radius mm", (1000 * np.linalg.norm(tgt[:, :2] - mid, axis=1)).round(0)[::12].tolist())
            say(g, "left out, farther out than the cloth:", int(gone.sum()), "points of", len(gone), "; at most mm", round(1000 * float((rs - inner)[gone].max(initial=0)), 1))
        if about["coat"] == "overshirt":                     # behind, inside the collar, there is only coat: it lies closer than the skin, and when he bows or turns the skin would come through
            d0_ = np.load(B / f"coat/dressed_{name}_00.npz"); near_i = cKDTree(np.load(B / f"{name}_rest.npz")["face_V"] * DR.KM).query(th[g + "_V"].astype(float))[1]; nq = d0_["face"][near_i] - d0_["J"][0]; gone = (nq[:, 1] > -0.012) & (nq[:, 2] < 0.080 if g == "neck" else nq[:, 2] < 0.068); lists = [t[~gone[t].any(1)] for t in lists]; say(g, "hidden in the collar:", int(gone.sum()), "points")
        stiff(g, "skin" if g == "face" else "neck", X, uv, T, lists, W, tint=(1 - (1 - dark_[:, None]) * (1 - np.minimum(np.array(hairy(me)) / np.array(me("skin.skin")), 1) * 0.6)) * bearded(P))
    for n, s in (("L", 1), ("R", -1)):
        one = np.zeros(9); one[bi("hand" + n)] = 1; to = lambda X: (X - J0["wrist" + n]) @ R0["hand" + n] + REST["wrist" + n]
        ax = REST["elbow" + n] - REST["wrist" + n]; ax = ax / np.linalg.norm(ax)
        def slim(X): h_ = (X - REST["wrist" + n]) @ ax; on = REST["wrist" + n] + h_[:, None] * ax; return on + (X - on) * (1 - 0.32 * ramp(h_, 0.012, 0.034) - 0.52 * ramp(h_, 0.034, 0.062))[:, None]          # thinner where the cuff has it, so that nothing comes through
        for g, mat in (("hand", "hand"), ("nail", "hand")):
            P, uv, T = th[g + n + "_V"].astype(float), th[g + n + "_UV"], th[g + n + "_T"]; hd = np.load(B / f"hand_{about['hands']}.npz"); HA.use(about["hands"]); v_, w_ = ("V", "W") if g == "hand" else ("NV", "NW"); i = cKDTree(np.load(B / f"coat/dressed_{name}_00.npz")[f"hand{n}_{v_}"]).query(P)[1]          # the same hand closed round something as thick as a door's handle
            shut = HA.pose(hd[v_].astype(float), hd[w_].astype(float), HA.HOLD, {}, (0, 0, 0)); shut[:, :2] *= 1 - 0.42 * ramp(-shut[:, 2:3], 22, 60); shut = slim((shut * 0.001 @ S.HANDREST[n].T + REST["wrist" + n])[i]); lost = 1 - 0.95 * ramp((to(P) - REST["wrist" + n]) @ ax, 0.014, 0.024); stiff(g + n, mat, slim(to(P)), uv, T, level(g + n, P, T), np.tile(one, (len(P), 1)), tint=np.repeat(lost[:, None], 3, 1), rough=np.full(len(P), 0.5 if g == "hand" else 0.32), grip=(shut, normals(shut, T)))
        bt = np.load(B / f"{about['shoes']}.npz"); own = lambda p, c: c * (np.array(dye["shoes"]) / np.median(bt["upper|C"][:20000], 0)) if p in ("upper", "loop") and "shoes" in dye else c
        for p in ("upper", "sole", "lace"):                     # the loop at the heel is under the trousers, and came through them
            P, T = th[f"boot_{p}_V"].astype(float), th[f"boot_{p}_T"]; i = cKDTree(bt[p + "|V"]).query(P)[1]; Xb = ((shaft(P) if p != "sole" else P) * [s, 1, 1]) @ S.rz(18.8 * s).T + REST["ankle" + n]; k = ramp(-P[:, 1], 0.095, 0.145); T = T if (normals(P, T)[:, :2] * (P - bt[p + "|V"].mean(0))[:, :2]).sum() > 0 else T[:, ::-1]; W = np.zeros((len(P), 9)); W[:, bi("foot" + n)], W[:, bi("toe" + n)] = 1 - k, k; fl = (lambda t: t) if s == 1 else (lambda t: t[:, ::-1]); stiff(f"boot{n}_{p}", "tint", Xb, np.zeros((len(P), 2)), fl(T), [fl(t) for t in level("boot_" + p, P, T)], W, tint=own(p, bt[p + "|C"][i]), rough=bt[p + "|R"][i] if bt[p + "|R"].max() <= 1 else bt[p + "|R"][i] / 255)
    if about["collar"] and about["hood"] != "up": PC, TC, WC, cc = shirt_collar; stiff("shirtcollar", "tint", PC, np.zeros((len(PC), 2)), TC, [TC, TC, TC[:0], TC[:0]], WC, tint=cc, rough=np.full(len(PC), 0.85))
    # ---- a hat, an umbrella
    if about["hat"]: from skull import Skull; h_ = WO.Hat(about["hat"], Skull(name, 0.005), dye.get("hat", [0.03, 0.03, 0.035])); W = np.zeros((len(h_.P), 9)); W[:, 0] = 1; stiff("hat", "tint", h_.P, h_.uv, h_.T, [h_.T] + [lighter(h_.P, h_.T, c_) for c_ in (0.011, 0.024, 0.045)], W, tint=h_.C, rough=h_.R)
    if about["carry"] == "umbrella": P, T, C_, R_ = WO.umbrella(dye.get("umbrella", [0.012, 0.012, 0.014])); P = (P + WO.GRIP) @ S.HANDREST["R"].T + REST["wristR"]; W = np.zeros((len(P), 9)); W[:, bi("handR")] = 1; stiff("umbrella", "tint", P, np.zeros((len(P), 2)), T, [T, T, lighter(P, T, 0.02), lighter(P, T, 0.05)], W, tint=C_, rough=R_)
    # ---- eyes
    k = np.load(B / f"{name}_rest.npz")
    for n in "LR":
        x, y, z, r = k["eye" + n]; a = np.linspace(0, np.pi * 0.62, 15); b = np.linspace(0, 2 * np.pi, 25)[:-1]; A_, B_ = np.meshgrid(a, b, indexing="ij"); d = np.stack([np.sin(A_) * np.cos(B_), -np.cos(A_), np.sin(A_) * np.sin(B_)], -1).reshape(-1, 3); g = BO.grid(15, 24); T = np.concatenate([g[:, [0, 1, 2]], g[:, [0, 2, 3]]]); P = d * r * 0.001 + np.array([x, y, z]) * DR.KM + S.EYES
        if (normals(P, T) * d).sum() < 0: T = T[:, ::-1]
        def fewer(rings, step):                                             # the same ball with fewer faces: a head without eyes has two holes, seen from any distance
            q = np.array(rings)[:, None] * 24 + np.arange(0, 24, step)[None]; u, l = q[:-1], q[1:]; un, ln = np.roll(u, -1, 1), np.roll(l, -1, 1)
            t = np.concatenate([np.stack([u, l, ln], -1).reshape(-1, 3), np.stack([u, ln, un], -1).reshape(-1, 3)]); t = t[np.linalg.norm(np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]), axis=1) > 1e-12]
            return t if (np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]) * d[t[:, 0]]).sum() * (np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) * d[T[:, 0]]).sum() > 0 else t[:, ::-1]
        near_, far_ = fewer([0, 3, 6, 10, 14], 2), fewer([0, 5, 14], 4)
        W = np.zeros((len(P), 9)); W[:, 0] = 1; stiff("eye" + n, "eye", P, np.stack([d[:, 0], d[:, 2]], 1) * 0.5 + 0.5, T, [T, near_, near_, far_], W, N=d)
    # ---- how open each point is to the sky and the street round it
    def world(p, c, k):
        i = at_(c, k)
        if p["bone"] is None: return p["X"][i], p["N"][i]
        X, N = np.zeros_like(p["X"][0]), np.zeros_like(p["N"][0])
        for b in range(9):
            w_ = p["bone"][:, b:b + 1]
            if w_.max() > 0: R = _mat(q[i, b]); X += w_ * ((p["X"][0] - rest[b]) @ R.T + j[i, b]); N += w_ * (p["N"][0] @ R.T)
        return X, unit(N)
    for c, k in pics:
        XN = [world(p, c, k) for p in parts]; off = np.r_[0, np.cumsum([len(x) for x, _ in XN])]; HV = np.concatenate([x for x, _ in XN]); HT = np.concatenate([p["lists"][0] + o_ for p, o_ in zip(parts, off)])
        for p, (X, N) in zip(parts, XN): see = seen(HV, HT, X + N * 0.0006, N, 0.0008); cs = np.maximum(N @ DIRS.T, 0); p["open"] = p.get("open", 0) + (see * cs).sum(1) / np.maximum(cs.sum(1), 1e-6) / len(pics)
    say("shade done")
    # ---- hair: fewer strands and thicker, the way they lie when walking and when standing
    ks = [(0, (0, 16, 32, 48)), (1, (0, 32))]; G = []; rng = np.random.default_rng(5); kit = np.load(B / f"{name}_rest.npz")
    for c, l in ks: G.append(np.mean([(d_["hair"] - d_["skull"][:3, 3]) @ d_["skull"][:3, :3] + S.EYES for d_ in (np.load(B / f"coat/dressed_{clips[c].move}_{i:02d}.npz") for i in l)], 0))
    # the neck that is drawn is not quite the neck the hair was laid on: no hair goes under its skin
    for n_, (c, l) in enumerate(ks):
        H = G[n_].reshape(-1, 3); low = np.where(H[:, 2] < S.EYES[2] - 0.045)[0]; up_ = np.zeros((len(low), 3)); most = np.zeros(len(low)); lie = np.repeat(rng.random(len(G[n_])) ** 1.4, G[n_].shape[1])[low] * 0.0045 + 0.0007
        for i in l:
            d_ = np.load(B / f"coat/dressed_{clips[c].move}_{i:02d}.npz"); sk = [world(p, c, i * (walk, stand)[c] // 64) for p in parts if p["tag"] in ("face", "neck")]; SX = (np.concatenate([x for x, _ in sk]) - d_["skull"][:3, 3]) @ d_["skull"][:3, :3] + S.EYES; SN = np.concatenate([m_ for _, m_ in sk]) @ d_["skull"][:3, :3]
            dd, ii = cKDTree(SX).query(H[low], k=4); w_ = 1 / (dd + 1e-4); w_ = (w_ / w_.sum(1, keepdims=True))[..., None]; at0, nn = (SX[ii] * w_).sum(1), unit((SN[ii] * w_).sum(1)); need = (lie - ((H[low] - at0) * nn).sum(1)) * (dd[:, 0] < 0.035); b_ = need > most; most[b_] = need[b_]; up_[b_] = nn[b_] * need[b_, None]
        full = np.zeros_like(H); full[low] = up_; full = full.reshape(G[n_].shape)
        for _ in range(2): full[:, 1:-1] = full[:, 1:-1] * 0.6 + (full[:, :-2] + full[:, 2:]) * 0.2
        say("hair lifted out of the skin by at most, mm", (most.max() * 1000).round(1), "points", int((most > 0).sum())); G[n_] = G[n_] + full
    want = min(int(me("hair.many", fine["hair"])), len(G[0])); shown_ = 1.0
    if about["hat"] or about["hood"] == "up":              # hair that nobody can see is not sent
        XN = [world(p, 0, 0) for p in parts]; off = np.r_[0, np.cumsum([len(x) for x, _ in XN])]; HV = np.concatenate([x for x, _ in XN]); HT = np.concatenate([p["lists"][0] + o_ for p, o_ in zip(parts, off)]); some = rng.permutation(len(G[0]))[:36000]; pick_ = np.linspace(1, G[0].shape[1] - 1, 6).astype(int); PP = (G[0][some][:, pick_].reshape(-1, 3) - rest[0]) @ _mat(q[0, 0]).T + j[0, 0]; out_ = unit(PP - (S.EYES + [0, 0.09, 0.02] - rest[0]) @ _mat(q[0, 0]).T - j[0, 0]); sees = seen(HV, HT, PP + out_ * 0.001, out_, 0.0).mean(1).reshape(len(some), -1); ok_ = (sees > 0.03).any(1); say("hair that shows:", round(float(ok_.mean()), 2)); shown_ = max(float(ok_.mean()), 0.05); want = max(300, int(want * min(1, 1.6 * ok_.mean()))); G = [g[some[ok_]] for g in G]
    thick_ = (20000 / (want / shown_)) ** 0.5                                  # as thick as if the hidden ones were there too
    hs = [("hair", G[0], G[1], want, 15, 0.000105 * me("hair.fine", 1) * thick_, 0.000050 * me("hair.fine", 1) * thick_), ("brow", None, None, 1300, 6, 5.0e-5 * me("hair.fine", 1), 1.4e-5), ("lash", None, None, 380, 6, 5.5e-5, 1.0e-5)] + [(k[2:], None, None, 6000, min(8, kit[k].shape[1]), 6.5e-5, 3.0e-5) for k in kit.files if k[:2] == "s_" and k not in ("s_hair", "s_loose", "s_brow", "s_lash", "s_stub")]; sv = []; cell = 0.004; allp = G[0].reshape(-1, 3); lo = allp.min(0) - 0.012; n3 = np.ceil((allp.max(0) + 0.012 - lo) / cell).astype(int); D = np.zeros(n3, f32); g = ((allp - lo) / cell).astype(int); np.add.at(D, tuple(g.T), 1.0); D *= 0.16 / 30 * 7e-5 * 0.78 * 98000 / len(G[0]) / cell**3          # how much hair a ray meets in a metre
    from scipy.ndimage import map_coordinates
    def through(P):
        o = np.zeros((len(P), nd), f32)
        for i, d in enumerate(DIRS):
            t = 0
            for s_ in np.arange(1.2, 26, 1.5): t = t + map_coordinates(D, ((P + d * s_ * cell - lo) / cell - 0.5).T, order=1, mode="constant")
            o[:, i] = np.exp(-t * 1.5 * cell * 0.35)          # most of what a hair stops goes on past it
        return o
    count = 0
    for p in parts:
        if p["tag"] not in ("face", "neck", "jacket", "shirt", "eyeL", "eyeR"): continue
        X, N = world(p, 0, 0); R = _mat(q[0, 0]); X, N = (X - j[0, 0]) @ R + rest[0], N @ R; near = np.where((X > lo - 0.03).all(1) & (X < allp.max(0) + 0.04).all(1))[0]; cs = np.maximum(N[near] @ DIRS.T, 0); p["open"][near] *= (through(X[near] + N[near] * 0.002) * cs).sum(1) / np.maximum(cs.sum(1), 1e-6)
    for tag, A_, B_, take, kk, r0, r1 in hs:
        if A_ is None: A_ = B_ = kit["s_" + tag].astype(float) + S.EYES
        o = rng.permutation(len(A_))[:take]; w = np.linspace(0, A_.shape[1] - 1, kk); i = np.minimum(w.astype(int), A_.shape[1] - 2); u = (w - i)[None, :, None]; s1, s2 = (x[o][:, i] * (1 - u) + x[o][:, i + 1] * u for x in (A_, B_)); vis = through(s1.reshape(-1, 3)) if tag == "hair" else np.ones((len(o) * kk, nd), f32)
        if tag == "hair":                                    # the hairs that can be seen come first: from further off only the first of them are drawn
            see_ = vis.reshape(len(o), kk, nd).mean((1, 2)); key = np.argsort(-np.log(rng.random(len(o)) + 1e-12) / np.maximum(see_ / see_.max(), 0.02) ** 1.6); row = (key[:, None] * kk + np.arange(kk)).ravel(); s1, s2, vis = s1[key], s2[key], vis[row]
        sh = np.concatenate([vis.mean(1, keepdims=True), 3 * vis @ DIRS / nd], 1); a = np.zeros(len(o) * kk, np.dtype([("a", "<i2", 3), ("b", "<i2", 3), ("s", "i1", 4)])); c_ = REST["skull"]; a["a"] = np.round((s1.reshape(-1, 3) - c_) * 60000 * size_); a["b"] = np.round((s2.reshape(-1, 3) - c_) * 60000 * size_); a["s"] = np.clip(np.round(sh * 127), -127, 127); meta["hair"].append(dict(kind=tag, first=count, strands=len(o), points=kk, r=[r0, r1], **hue(me, tag))); count += len(a); sv.append(a); say(tag, a["a"].min(), a["a"].max(), "light through", np.percentile(sh[:, 0], [5, 50, 95]).round(2))
    meta["strands"] = put(np.concatenate(sv)); meta["skull"] = (REST["skull"] * size_).tolist(); meta["eyes"] = (np.asarray(S.EYES, float) * size_).tolist()
    # ---- where water leaves the coat: along the hem, a few at the cuffs and the tip of the hood
    p = parts[0]; X0 = p["X"][0]; low = np.where(p["uv"][:, 0] >= 0)[0]; o_ = np.argsort(X0[:, 2])[:4000]; pick = []
    for a in np.linspace(-np.pi, np.pi, 40, endpoint=False) + rng.uniform(0, 0.12, 40): d = (X0[:, 0] - X0[:, 0].mean()) * np.cos(a) + (X0[:, 1] - 0.0) * np.sin(a); s_ = np.where((np.abs(X0[:, 2]) < 0.85) & (np.abs(X0[:, 0]) < 0.24))[0]; k = s_[np.argmax(d[s_] - 6.0 * np.maximum(X0[s_, 2] - X0[:, 2].min() - 0.05, 0))]; pick.append(int(k))
    meta["drips"] = [put(np.array(sorted(set(pick)), np.uint32)), len(set(pick))]
    # ---- the joints of arms and legs in every picture, for an arm that reaches for something and a leg that bends: shoulder, elbow, wrist, hip, knee, ankle; left, then right
    meta["limbs"] = put(np.concatenate([np.stack([c.J[k + n] for n in "LR" for k in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")], 1) for c in clips]).astype(f32) @ np.eye(3, 4, dtype=f32) * size_)
    # each hand at rest: which way its fingers and its back point, and from the wrist to the middle of what it holds
    meta["palms"] = [np.round(np.concatenate([S.HANDREST[n] @ V(0, 0, 1), S.HANDREST[n] @ V(0, 1, 0), S.HANDREST[n] @ V(0, -0.032, 0.092)]), 5).tolist() for n in "LR"]
    coat = next(p for p in parts if p["tag"] == "jacket")
    for p in parts:                                          # what is sewn to the coat goes where the coat goes
        if p["bone"] is None and p["tag"] in ("trim", "carry"): d_, i = cKDTree(coat["X"][walk]).query(p["X"][walk]); p["arm"], p["leg"] = coat["arm"][i] * (d_ < 0.05), coat["leg"][i]
    # ---- write
    tot = [0] * 4; hands = about["hands"]; over = {m: np.round(np.array(dye[k]) / PAINTED[m], 3).tolist() for k, m in (("coat", about["coat"]), ("trousers", about["trousers"])) if k in dye}
    if hands != name: tone = lambda f, x: np.median((np.asarray(Image.open(ART / f"{f}_color.png").convert("RGB").resize((256, 256), Image.BOX), f32)[x] / 255).reshape(-1, 3), 0) ** 2.2; mid = np.s_[96:160, 96:160]; over["hand"] = np.round(np.array(me("skin.skin")) / np.array(person(hands)("skin.skin") if hands != "hero" else tone("hero_hand", mid)), 3).tolist()
    for p in parts:
        n = len(p["uv"]); L = np.zeros(n, np.dtype([("uv", "<u2", 2), ("c", "u1", 4), ("g", "u1", 4)])); L["uv"] = np.round(np.c_[p["uv"][:, 0], 1 - p["uv"][:, 1]].clip(0, 1) * 65535); L["c"] = np.round(np.c_[np.sqrt(p["tint"].clip(0, 1)), p["rough"]].clip(0, 1) * 255); L["g"][:, 0] = np.round(p["open"].clip(0, 1) * 255); L["g"][:, 1:3] = 0 if p["leg"] is None else np.round(p["leg"].clip(0, 1) * 255); L["g"][:, 3] = 0 if p["arm"] is None else p["arm"]; d = dict(name=p["tag"], material=p["mat"], points=n, look=put(L)); d.update(dict(dye=over[p["mat"]]) if p["mat"] in over else {}); d.update(dict(base=PAINTED[p["mat"]]) if p["tag"] == "jacket" else {})
        if p["bone"] is None: d["cloth"] = put(pack(p["X"] * size_, p["N"]))
        else:
            o = np.argsort(-p["bone"], 1)[:, :4]; w_ = np.take_along_axis(p["bone"], o, 1); w_ = np.round(w_ / w_.sum(1, keepdims=True) * 255); w_[:, 0] += 255 - w_.sum(1); st = np.zeros(n, np.dtype([("p", "<i2", 3), ("n", "<i2", 2), ("b", "u1", 4), ("w", "u1", 4), ("z", "<u2")])); a = pack(p["X"][0] * size_, p["N"][0]); st["p"], st["n"], st["b"], st["w"] = a["p"], a["n"], o, w_; d["stiff"] = put(st)
            if p.get("grip"): a = pack(p["grip"][0] * size_, p["grip"][1]); st["p"], st["n"] = a["p"], a["n"]; d["grip"] = put(st)
        d["index"] = []
        for i, l in enumerate(p["lists"]): d["index"].append([put(l.astype(np.uint32)), int(len(l) * 3)]); tot[i] += len(l)
        meta["parts"].append(d)
    meta["figures"] = {name: [d["name"] for d in meta["parts"]]}; file = pictures_of(name); meta["pictures"] = {m: [f"{f}-c.ktx", f"{f}-s.ktx"][:1 if m == "eye" else 2] for m, f in file.items()}; meta["kinds"] = {m: 0 if m in ("parka", "blouson") else 1 for m in (about["coat"], about["trousers"])}; meta["metres"] = dict({m: round(CP.sheet(K.Cut(g, 0.03))[0], 2) for g, m in (("jacket", about["coat"]), ("trousers", about["trousers"]))}, skin=0.35, neck=0.3, hand=0.25)
    meta["shoes"] = about["shoes"]          # boots, trainers or shoes: for the sound of their steps
    if about["hood"] == "up": meta["hood"] = True
    (OUT / f"{name}.bin").write_bytes(b"".join(blob)); (OUT / f"{name}.json").write_text(json.dumps(meta, separators=(",", ":"), allow_nan=False)); say("triangles, full and light:", tot, " file", round(size / 1e6, 1), "MB  loop", meta["loop"], "m")
    pictures(name, fine, maps)
def _mat(q): w, x, y, z = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def bearded(P):
    """From a few steps brows and a beard are not hairs but darker skin: as much of their colour as grows round each point P."""
    kit = np.load(B / f"{NOW}_rest.npz"); me = person(NOW); skin = np.array(me("skin.skin")); o = np.ones((len(P), 3))
    for n in kit.files:
        if n[:2] != "s_" or n in ("s_hair", "s_loose", "s_lash", "s_stub"): continue
        brow = n == "s_brow"; r = kit[n].astype(float); r = r.reshape(-1, 3) if brow else r[:, 0]; t = cKDTree(r); far = 0.0035 if brow else 0.006; own = np.median(t.query_ball_point(r[::20], far, return_length=True))
        a = (0.55 if brow else 0.62) * np.clip(t.query_ball_point(P, far, return_length=True) / own, 0, 1) ** 0.8; o *= 1 - a[:, None] * (1 - np.minimum(np.array(hairy(me, n[2:])) / skin, 1))
    return o
def hue(me, what):
    """For the engine: the colour, which share of the hairs has it (the others are dark), how alike they all are. The last two only if they are asked for."""
    if what == "lash": return dict(colour=[0.012, 0.009, 0.007])          # lashes stay dark when the rest goes grey
    c = np.array(me("hair.colour", [0.02, 0.012, 0.008]), float); g = me(dict(brow="brows", hair="hair").get(what, "beard") + ".grey", me("hair.grey")); e = me("hair.even")
    if g is not None and me("hair.grey") is None: c = np.array([0.42, 0.45, 0.50])
    if what == "brow" and g is not None: c = c * 0.62                      # brows go grey later than the hair, and lie in the shade of the bone
    if what == "brow" and g is None and e is not None: c = c * 0.34      # fair and red people: brows darker than the hair, not white
    if g is None and e is None: return dict(colour=np.round(c * min(0.31 + 2.5 * max(c.mean() - 0.12, 0), 1.1), 5).tolist())
    return dict(colour=np.round(np.minimum(c * 0.75, 1), 5).tolist(), **(dict(grey=g) if g is not None else dict(even=e)))
def hairy(me, what="hair"):
    """How hair of this kind (hair, brow, beard) looks from a few steps: light is lost between the hairs, less of it when they are pale; of grey hair only a share is light."""
    c = np.array(me("hair.colour", [0.02, 0.012, 0.008]), float); g = me("hair.grey"); own = me(dict(brow="brows", hair="hair").get(what, "beard") + ".grey", g); e = me("hair.even")
    if g is None and own is not None: c = np.array([0.42, 0.45, 0.50])          # dark hair, some grey in the beard
    if own is not None: return np.round(np.minimum(c * 0.6, 1) * own + np.array([0.02, 0.012, 0.008]) * 0.31 * (1 - own), 5).tolist()
    if e is not None: return np.round(np.minimum(c * 0.75 * e, 1), 5).tolist()
    return np.round(c * min(0.31 + 2.5 * max(c.mean() - 0.12, 0), 1.1), 5).tolist()
def pictures_of(name): b = body(name); return dict({b["coat"]: b["coat"], b["trousers"]: b["trousers"]}, hand="hand_" + body(name)["hands"], eye="eye_" + person(name)("eyes.colour", "dark"), skin=name + "_skin", neck=name + "_neck")          # cloth, hands and eyes are shared: made once, used by everybody


CLOTHPIC = dict(parka=(4096, 4.0, 2.38), jeans=(4096, 4.0, 3.10))          # points across, mm of height, points a mm; the others are painted at 4096 and sent at 2048
SRGB = ("--srgb_format", "--gamma_in=sRGB", "--gamma_out=sRGB")
def ladder(jobs, tag, levels, fmt, *args):
    fs = []
    for k, a in enumerate(levels): p = B / f"tmp/{tag}-{k}.png"; Image.fromarray((a.clip(0, 1) * 255 + 0.5).astype(np.uint8)).save(p, compress_level=1); fs.append(str(p))
    jobs.append(["xcrun", "TextureConverter", "--build_mips", f"--compression_format={fmt}", "--compression_quality=Production", "--wrap_mode=Clamp", *args, f"--output={OUT / tag}.ktx", *fs])


def pictures(name, fine, again=()):
    """The skin and neck are made every time their own pictures are newer; the shared ones when they are not there or are asked for."""
    file = pictures_of(name); hands = body(name)["hands"]; jobs = []; tmp = B / "tmp"; tmp.mkdir(exist_ok=True)
    for m, src, want, scale, px in (*[(m, m, *CLOTHPIC.get(m, (2048, 4.0, 2.5))) for m in (body(name)["coat"], body(name)["trousers"])], ("skin", name, person(name)("skin.dots", fine["skin"]), 1.0, 11.0), ("neck", f"{name}_neck", fine["neck"], 1.0, 11.0), ("hand", f"{hands}_hand", 2048, 1.0, 16.0)):
        to = OUT / f"{file[m]}-s.ktx"
        if to.exists() and to.stat().st_mtime > (ART / f"{src}_color.png").stat().st_mtime and "maps" not in again and not (m in PAINTED and "clothmaps" in again): continue
        c = Image.open(ART / f"{src}_color.png").convert("RGB"); r = Image.open(ART / f"{src}_rough.png").convert("L"); h = np.asarray(Image.open(ART / f"{src}_height.png")).astype(f32) / 65535 * scale; k = c.width // want; h = h.reshape(h.shape[0] // k, k, h.shape[1] // k, k).mean((1, 3)) if k > 1 else h; c, r = (i.resize((want, want), Image.BOX) if k > 1 else i for i in (c, r)); p = px / k; sx = np.gradient(h, axis=1) * p; sy = np.gradient(h, axis=0) * p; say(m, "slopes", np.percentile(np.hypot(sx, sy), [50, 95, 99.5]).round(2)); fmt = "ASTC6x6" if m in PAINTED else "ASTC5x5"
        half = lambda x: x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, -1).mean((1, 3)); lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
        co, sl = lin(np.asarray(c, f32) / 255), np.stack([-sx, sy], -1).clip(-2.5, 2.5); ss, a4 = (sl**2).sum(-1, keepdims=True), (np.asarray(r, f32)[..., None] / 255) ** 4; Lc, Ls = [], []
        while True:                                                         # what the bumps can no longer show in a smaller copy becomes a duller shine
            var = np.maximum(ss - (sl**2).sum(-1, keepdims=True), 0); nn = sl / np.sqrt(1 + (sl**2).sum(-1, keepdims=True)); Lc.append(srgb(co)); Ls.append(np.concatenate([nn * 0.5 + 0.5, np.minimum(a4 + np.minimum(var * 0.5, 0.2), 1) ** 0.25], -1))
            if len(co) <= 4: break
            co, sl, ss, a4 = half(co), half(sl), half(ss), half(a4)
        ladder(jobs, file[m] + "-c", Lc, fmt, *SRGB); ladder(jobs, file[m] + "-s", Ls, fmt, "--channel_weighting=Linear")
    if (OUT / f"{file['eye']}-c.ktx").exists() and "maps" not in again: e = None
    else: e = np.asarray(Image.open(ART / f"{file['eye']}.png").convert("RGB").resize((512, 512), Image.LANCZOS), f32) / 255; Le = [e]
    while e is not None and len(Le[-1]) > 4: Le.append(Le[-1].reshape(len(Le[-1]) // 2, 2, len(Le[-1]) // 2, 2, 3).mean((1, 3)))
    if e is not None: ladder(jobs, file["eye"] + "-c", Le, "ASTC5x5", *SRGB)
    for p in [subprocess.Popen(j, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for j in jobs]: e = p.communicate()[1]; p.returncode and say("converter:", e.decode()[-300:])
    say("pictures", round(sum(f.stat().st_size for f in (OUT / f"{f}-{k}.ktx" for f in file.values() for k in "cs") if f.exists()) / 1e6, 1), "MB with the shared ones;", len(jobs), "made now")


if __name__ == "__main__":
    make(sys.argv[1], sys.argv[2:])
