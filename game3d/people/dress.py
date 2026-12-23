"""Puts a whole person together at one moment of their walk: /opt/miniconda3/bin/python3 people/dress.py jules 0 [out] -> build/people/coat/dressed_jules_00.npz (metres, on the ground, faces -Y)."""
import ctypes, os, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H_ = Path(__file__).resolve().parent; sys.path[:0] = [str(H_), str(H_ / "cloth")]
if __name__ == "__main__": os.environ["PERSON"] = sys.argv[1].split("_")[0]
import _j_cut as K, _j_rig as S, coat_paint as CP, hand as H
from _j_rig import REST, V, ramp, unit
B = H_.parent / "build/people"; KM = np.array([0.001, -0.001, 0.001])


def tied(P):
    """How much of each point of a head (metres from the eyes, forward is -y) turns with the skull, and how much of the rest with the neck. The chin is bone and goes with the skull; what stretches is the skin behind it, under the jaw."""
    return ramp(P[:, 2] + 0.062 * ramp(-P[:, 1], -0.046, -0.016), -0.115, -0.075), ramp(P[:, 2], -0.165, -0.118)


def spot(cut, piece, uv):
    """Which three sewn points a spot of the paper pattern lies between, and how near each."""
    i = cut.names.index(piece); t = np.where(cut.piece[cut.tri[:, 0]] == i)[0]; A = cut.paper[cut.tri[t]]; uv = np.atleast_2d(np.asarray(uv, float)); near = cKDTree(A.mean(1)).query(uv, k=12)[1]; q = uv[:, None]; a, b, d = A[near][:, :, 0], A[near][:, :, 1], A[near][:, :, 2]; D = K.cr(b - a, d - a); u = K.cr(q - a, d - a) / D; v = K.cr(b - a, q - a) / D; k = (-np.minimum(np.minimum(u, v), 1 - u - v)).argmin(1); r = np.arange(len(uv)); w = np.stack([1 - u[r, k] - v[r, k], u[r, k], v[r, k]], 1).clip(0, 1); w /= w.sum(1, keepdims=True); return cut.T[t[near[r, k]]], w
def lay(cut, X, piece, uv, up=0.0, N=None):
    """Where a spot of the paper pattern is now, and which way the cloth faces there."""
    T, w = spot(cut, piece, uv); N = normals(X, cut.T) if N is None else N; n = unit((N[T] * w[..., None]).sum(1)); return (X[T] * w[..., None]).sum(1) + n * up, n
SPOTS = {}
def trim(cut, X, kd, kr):
    """Snaps, the hood's cords and their brass tips, lying on the coat. -> points, quads, colour, roughness"""
    if SPOTS.get("of") != (cut.kind, cut.n):
        t = np.linspace(0, 1, 46)
        SPOTS["of"] = (cut.kind, cut.n); cuffs = {"cuffL": 1, "cuffR": 1}
        if cut.kind == "parka": SPOTS["snap"] = [(spot(cut, p, uv), up) for p, uv, up in [("frontL", (0.004, v), 0.001) for v in (-0.125, -0.245, -0.365, -0.485, -0.605)] + [("frontL", (0.165, -0.541), 0.0012), ("frontR", (-0.165, -0.541), 0.0012), ("cuffL", (0.080, -0.020), 0.001), ("cuffR", (0.080, -0.020), 0.001)]]
        else: SPOTS["snap"] = [(spot(cut, "frontL", (0.004, v)), 0.0012) for v in CP.WOOLB] + [(spot(cut, c, (0.104, -0.012)), 0.001) for c in cuffs] if cut.kind == "wool" else [(spot(cut, "frontL", (0.001, v)), 0.0010) for v in CP.POPPERS] + [(spot(cut, c, (0.098, -0.028)), 0.001) for c in cuffs] if cut.kind == "overshirt" else []
        SPOTS["cord"] = [(spot(cut, p, np.c_[s * (0.062 + 0.010 * np.sin(t * 4 + s) - 0.012 * t), -0.080 - l * t]), 0.0042) for s, p, l in ((1, "frontL", 0.205), (-1, "frontR", 0.235))] if "hoodL" in cut.names else []
        SPOTS["tab"] = [(spot(cut, "frontL", (0.009, v)), spot(cut, "frontR", (-0.009, v))) for v in (-0.084, -0.090, -0.096, -0.101, -0.105)] if cut.kind in ("blouson", "hoodie") else []
        SPOTS["pull"] = [(spot(cut, "frontL", np.c_[np.full(12, -0.001), np.linspace(-0.100, -0.134, 12)]), 0.0034)] if cut.kind in ("blouson", "hoodie") else []
    N = normals(X, cut.T); at = lambda T, w, up: (lambda n: ((X[T] * w[..., None]).sum(1) + n * up, n))(unit((N[T] * w[..., None]).sum(1))); prof = [(0.0076, 0.0002), (0.0076, 0.0014), (0.0068, 0.0021), (0.0052, 0.0019), (0.0040, 0.0024), (0.0015, 0.0026), (0.0001, 0.0026)]; parts, C, R = [], [], []
    def add(v, c, r): parts.append(v); C.append(np.tile(c, (len(v[0]), 1))); R.append(np.full(len(v[0]), r))
    for (T, w), up in SPOTS["snap"]: q, n = at(T, w, up); add(disc(q[0], n[0], prof if cut.kind in ("parka", "overshirt") else BUTTON if q is not None else 0, kd), (0.20, 0.17, 0.12) if cut.kind == "parka" else (0.30, 0.30, 0.30) if cut.kind == "overshirt" else (0.030, 0.022, 0.016), 0.35)
    for (T, w), up in SPOTS["pull"]: q, n = at(T, w, up); add(rope(q, np.interp(np.arange(12), [0, 1, 3, 4, 11], [0.0017, 0.0029, 0.0026, 0.0012, 0.0018]), kr), (0.070, 0.067, 0.062), 0.30)
    if SPOTS["tab"]:                                        # a flap of the lining behind the top of the zip, or one looks in between the collar and the zip
        from boots import grid; rows = [(at(*a, -0.0062)[0].reshape(-1, 3)[0], at(*b, -0.0062)[0].reshape(-1, 3)[0]) for a, b in SPOTS["tab"]]; up_ = [tuple(p + (p - q) * 5.0 for p, q in zip(rows[0], rows[1]))]; q = np.array([[a + (b - a) * f for f in np.linspace(0, 1, 5)] for a, b in up_ + rows]); g = np.arange(30).reshape(6, 5); f_ = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4); n_ = np.cross(q[1, 0] - q[2, 0], q[1, -1] - q[1, 0]); out_ = at(*SPOTS["tab"][2][0], 0)[1].reshape(-1, 3)[0]; add((q.reshape(-1, 3), f_ if n_ @ out_ < 0 else f_[:, ::-1]), (0.010, 0.012, 0.009), 0.85)
    for (T, w), up in SPOTS["cord"]: q, n = at(T, w, up); q = np.stack([np.convolve(np.pad(q[:, i], 4, mode="edge"), np.ones(9) / 9, "valid") for i in range(3)], 1); add(rope(q[:43], 0.0021, kr), (0.055, 0.052, 0.035) if cut.kind == "parka" else (0.30, 0.29, 0.27), 0.75); add(rope(q[41:], np.array([0.0026, 0.0030, 0.0030, 0.0027, 0.0012]), kr), (0.20, 0.17, 0.12), 0.35)
    return *gather(parts), np.concatenate(C), np.concatenate(R)
BUTTON = [(0.0128, 0.0000), (0.0132, 0.0014), (0.0126, 0.0030), (0.0108, 0.0034), (0.0098, 0.0024), (0.0040, 0.0020), (0.0001, 0.0020)]
def normals(X, T): n = np.zeros_like(X); f = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); [np.add.at(n, T[:, i], f) for i in range(3)]; return unit(n)
def rope(p, r, k=10):
    T = unit(np.gradient(p, axis=0)); u = unit(np.cross(T, [0.3, 0.5, 0.8])); v = np.cross(T, u); a = np.linspace(0, 2 * np.pi, k, endpoint=False); r = np.broadcast_to(r, len(p))[:, None, None]; from boots import grid; return (p[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None])).reshape(-1, 3), grid(len(p), k)
def disc(c, n, prof, k=28):
    from boots import grid; u = unit(np.cross(n, [0.1, 0.9, 0.3])); v = np.cross(n, u); a = np.linspace(0, 2 * np.pi, k, endpoint=False); return np.concatenate([c + n * h + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) for r, h in prof]), grid(len(prof), k)
def gather(parts):
    Vs, Fs, b = [], [], 0
    for v, f in parts: Vs.append(v); Fs.append(f + b); b += len(v)
    return np.vstack(Vs), np.vstack(Fs)


def dress(move, k, clothes=None):
    name = move.split("_")[0]; w = np.load(B / f"walk_{move}.npz"); J = {n[2:]: w[n][k] for n in w.files if n[:2] == "J_"}; R = {n[2:]: w[n][k] for n in w.files if n[:2] == "R_"}; o = {}; c = np.load(B / f"{name}_{'rest' if (B / f'{name}_rest.npz').exists() else 'cast'}.npz"); d = np.load(B / f"coat/coarse_walk_{clothes or move}.npz")
    # head and neck
    P = c["face_V"] * KM; z = P[:, 2]; a, b = tied(P); W = np.zeros((len(P), len(S.NAMES))); W[:, S.NAMES.index("head")] = a; W[:, S.NAMES.index("neck")] = (1 - a) * b; W[:, S.NAMES.index("chest")] = (1 - a) * (1 - b); o["face"] = S.skin(P + S.EYES, W, J, R); M = np.eye(4); M[:3, :3] = R["head"]; M[:3, 3] = J["skull"] + R["head"] @ (S.EYES - REST["skull"]); o["skull"] = M
    # clothes
    for g, sheet in (("jacket", True), ("trousers", True), ("shirt", None)):
        cut = K.Cut(g, float(d[g + "_h"])); X = d[g + "_loop"][k].astype(float); X = X + cut.sew(np.zeros((len(cut.uv), 3)))
        if g == "jacket":                                    # the left front lies over the right one: keep them apart by the cloth's thickness
            N = normals(X, cut.T); pc, u = np.zeros(cut.n, int), np.zeros(cut.n); pc[cut.weld] = cut.piece; u[cut.weld] = cut.uv[:, 0]; near = ramp(0.060 - np.abs(u), 0, 0.02); X = X + N * (near * np.where(pc == cut.names.index("frontL"), 0.0022, np.where(pc == cut.names.index("frontR"), -0.0016, 0)))[:, None]; J_, cutJ = X, cut
        o[g + "_V"], o[g + "_T"] = X, cut.T
        if sheet: o[g + "_uv"] = CP.uvs(cut)[cut.tri]
    # what is well under the T-shirt is not drawn; the edge of it stays inside the cloth
    import json; ring = np.array(json.load(open(B / f"{name}_body_contract.json"))["neck_ring"]); r = P; t_ = cKDTree(ring); dd, ii = t_.query(r); below = ring[ii, 2] - r[:, 2]; X, T = o["shirt_V"], o["shirt_T"]; N = normals(X, T); q = o["face"]; far, i = cKDTree(X).query(q); s = ((q - X[i]) * N[i]).sum(1); hit = (below > 0.001) & (far < 0.05); push = np.where(hit, np.maximum(s + 0.0025, 0), 0) * ramp(below, 0.0, 0.004); o["face"] = q - N[i] * push[:, None]; o["face_hide"] = below > 0.016; print("neck skin moved in by at most", (push.max() * 1000).round(1), "mm;", int(o["face_hide"].sum()), "points left out")
    # snaps, cords
    o["trim_V"], o["trim_F"], o["trim_C"], o["trim_R"] = trim(cutJ, J_, 28, 10)
    # hair: goes with the head, then lies on whatever is under it
    wear = S.body(name); h = c["s_hair"].astype(float)
    if wear["hat"]: from worn import Hat; from skull import Skull; h = Hat(wear["hat"], Skull(name, 0.005), (0.1, 0.1, 0.1)).press(h + S.EYES) - S.EYES
    h = h @ R["head"].T + M[:3, 3]; q = h.reshape(-1, 3); shape_ = h.shape
    # behind, the ends go down between the neck and the hood
    bk = J_[(J_[:, 1] > J["neck"][1] + 0.045) & (np.abs(J_[:, 0] - J["neck"][0]) < 0.055) & (J_[:, 2] > J["neck"][2] - 0.10)]; rim = np.percentile(bk[:, 2], 97); sk = o["face"][~o["face_hide"]]; sk = sk[np.abs(sk[:, 2] - rim - 0.02) < 0.012]; mid = np.array([np.median(sk[:, 0]), np.median(sk[:, 1])]); d2 = q[:, :2] - mid; behind = ramp(d2[:, 1] / (np.linalg.norm(d2, axis=1) + 1e-9), 0.25, 0.60) * ramp(q[:, 2], rim + 0.075, rim + 0.012); see = ~o["face_hide"]; NF = np.vstack([c["neck_F"], c["face_F"]]); fn = normals(o["face"], np.concatenate([NF[:, [0, 1, 2]], NF[:, [0, 2, 3]]])); tr = cKDTree(o["face"]); m_ = np.where(behind > 0)[0]; dd, ii = tr.query(q[m_]); rnd = np.repeat(np.random.default_rng(3).random(len(h)) ** 1.6, h.shape[1])[m_]; to = o["face"][ii] + fn[ii] * (0.0008 + 0.0085 * rnd[:, None]); to[:, 2] = q[m_, 2]; b_ = behind[m_]; q[m_] += (to - q[m_]) * (b_ * b_ * (3 - 2 * b_))[:, None]; h = q.reshape(h.shape)
    Z = np.concatenate([J_[cutJ.T].mean(1), J_]); lo = Z[Z[:, 2] > J["neck"][2] - 0.10]; cell = 0.004; org = lo[:, :2].min(0); ij = ((lo[:, :2] - org) / cell).astype(int); G = np.full(ij.max(0) + 3, -9.0); np.maximum.at(G, (ij[:, 0], ij[:, 1]), lo[:, 2])
    from scipy.ndimage import maximum_filter, uniform_filter
    G = maximum_filter(G, 3); g = np.where(G > 0, G, np.nan); m = np.nan_to_num(g, nan=0); ww = uniform_filter((G > 0).astype(float), 3); G = np.where(ww > 0, uniform_filter(m, 3) / np.maximum(ww, 1e-9), -9); e = ((q[:, :2] - org) / cell).astype(int); ok = (e >= 0).all(1) & (e < G.shape).all(1); top = np.full(len(q), -9.0); top[ok] = G[e[ok, 0], e[ok, 1]]; out = np.hypot(q[:, 0] - J["neck"][0], q[:, 1] - J["neck"][1]); lift = np.maximum(top + 0.004 - q[:, 2], 0) * (top - q[:, 2] < 0.09) * ramp(out, 0.050, 0.066) * (1 - behind); lift = lift.reshape(h.shape[:2]); lift = np.maximum.accumulate(lift, 1); kernel = np.array([0.25, 0.5, 0.25])
    for _ in range(3): lift = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 1, mode="edge"), kernel, "valid"), 1, lift)
    h[..., 2] += lift
    if cutJ.up:                                              # under the hood: nothing of it comes through the cloth
        h = (c["s_hair"].astype(float) @ R["head"].T + M[:3, 3]); q = h.reshape(-1, 3); NJ = normals(J_, cutJ.T); near = cKDTree(J_)
        for _ in range(2): d_, i_ = near.query(q, k=4, workers=-1); w_ = 1 / (d_ + 1e-4); w_ = (w_ / w_.sum(1, keepdims=True))[..., None]; at_, n_ = (J_[i_] * w_).sum(1), unit((NJ[i_] * w_).sum(1)); need = np.maximum(((q - at_) * n_).sum(1) + 0.0035, 0) * (d_[:, 0] < 0.12); q = q - n_ * need[:, None]
        h = q.reshape(shape_); lift = need
    o["hair"] = h; print("hair lifted off the coat by at most", (lift.max() * 1000).round(1), "mm")
    # hands
    whose = S.body(name)["hands"]; hd = np.load(B / f"hand_{whose}.npz"); H.use(whose)
    for n, s in (("L", 1), ("R", -1)):
        bend, apart, root = H.LOOSE[n]; A = R["hand" + n] @ S.HANDREST[n]; fr0 = H.frames0(); fist = n == "R" and wear["carry"] == "umbrella"; sp = {f: -(0.85 if fist else apart) * np.degrees(np.arctan2(fr0[1 + 3 * i][1][0, 2], fr0[1 + 3 * i][1][2, 2])) for i, f in enumerate(H.NAMES) if f != "thumb"}          # loose fingers lie nearly side by side
        if fist: bend = dict(index=(62, 88, 44), middle=(66, 90, 46), ring=(70, 92, 48), little=(74, 92, 48), thumb=(24, 34, 42)); root = (0, 0, 0)          # closed round the handle
        sl_ = np.isin(np.r_[cutJ.piece][np.unique(cutJ.weld, return_index=True)[1]], [cutJ.names.index("sleeve" + n), cutJ.names.index("cuff" + n)]); SX, SN = J_[sl_], normals(J_, cutJ.T)[sl_]; ST = cKDTree(SX); ax = -unit(J["elbow" + n] - J["wrist" + n])
        def tuck(p):                                         # what is up the sleeve stays up the sleeve
            up = -((p - J["wrist" + n]) @ ax); dd, ii = ST.query(p); out_ = ((p - SX[ii]) * SN[ii]).sum(1); need = np.maximum(out_ + 0.0035, 0) * (dd < 0.035) * ramp(up, 0.004, 0.022); return p - SN[ii] * need[:, None], up
        for key, W_ in (("V", "W"), ("NV", "NW")):
            q_ = H.pose(hd[key].astype(float), hd[W_].astype(float), bend, sp, root); q_[:, :2] *= 1 - 0.42 * ramp(-q_[:, 2:3], 22, 60); q_, up = tuck(q_ * 0.001 @ A.T + J["wrist" + n]); o[f"hand{n}_{key}"] = q_
            if key == "V": o[f"hand{n}_hide"] = up > 0.052
    # boots: the sole bends at the ball of the foot when the heel is up
    from boots import stand
    bt = np.load(B / f"{wear['shoes']}.npz")
    for n, s in (("L", 1), ("R", -1)):
        for q in ("upper", "sole", "lace", "loop"): o[f"boot{n}_{q}"] = stand(bt[q + "|V"], J, R, n)
    np.savez(B / f"coat/dressed_{move}_{k:02d}.npz", J=np.array([J["neck"], J["pelvis"]]), **{a: (b if b.dtype.kind == "b" else b.astype(np.int32) if b.dtype.kind == "i" else b.astype(np.float32)) for a, b in o.items()}); print(move, k, "ready; lowest boot", min(o[f"boot{n}_sole"][:, 2].min() for n in "LR").round(4))


if __name__ == "__main__": [dress(sys.argv[1], int(k)) for k in sys.argv[2:]]
