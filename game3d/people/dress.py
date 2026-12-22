"""Puts a whole person together at one moment of their walk: /opt/miniconda3/bin/python3 people/dress.py jules 0 [out] -> build/people/coat/dressed_jules_00.npz (metres, on the ground, faces -Y)."""
import ctypes, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H_ = Path(__file__).resolve().parent; sys.path[:0] = [str(H_), str(H_ / "cloth")]
import _j_cut as K, _j_rig as S, coat_paint as CP, hand as H
from _j_rig import REST, V, ramp, unit
B = H_.parent / "build/people"; KM = np.array([0.001, -0.001, 0.001])


def lay(cut, X, piece, uv, up=0.0):
    """Where a spot of the paper pattern is now, and which way the cloth faces there."""
    i = cut.names.index(piece); t = np.where(cut.piece[cut.tri[:, 0]] == i)[0]; A = cut.uv[cut.tri[t]]; uv = np.atleast_2d(np.asarray(uv, float)); near = cKDTree(A.mean(1)).query(uv, k=12)[1]; q = uv[:, None]; a, b, d = A[near][:, :, 0], A[near][:, :, 1], A[near][:, :, 2]; D = K.cr(b - a, d - a); u = K.cr(q - a, d - a) / D; v = K.cr(b - a, q - a) / D; k = (-np.minimum(np.minimum(u, v), 1 - u - v)).argmin(1); r = np.arange(len(uv)); w = np.stack([1 - u[r, k] - v[r, k], u[r, k], v[r, k]], 1).clip(0, 1); w /= w.sum(1, keepdims=True); T = cut.T[t[near[r, k]]]; N = normals(X, cut.T); return (X[T] * w[..., None]).sum(1) + unit((N[T] * w[..., None]).sum(1)) * up, unit((N[T] * w[..., None]).sum(1))
def normals(X, T): n = np.zeros_like(X); f = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); [np.add.at(n, T[:, i], f) for i in range(3)]; return unit(n)
def rope(p, r, k=10):
    T = unit(np.gradient(p, axis=0)); u = unit(np.cross(T, [0.3, 0.5, 0.8])); v = np.cross(T, u); a = np.linspace(0, 2 * np.pi, k, endpoint=False); r = np.broadcast_to(r, len(p))[:, None, None]; from boots import grid; return (p[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None])).reshape(-1, 3), grid(len(p), k)
def disc(c, n, prof, k=28):
    from boots import grid; u = unit(np.cross(n, [0.1, 0.9, 0.3])); v = np.cross(n, u); a = np.linspace(0, 2 * np.pi, k, endpoint=False); return np.concatenate([c + n * h + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) for r, h in prof]), grid(len(prof), k)
def gather(parts):
    Vs, Fs, b = [], [], 0
    for v, f in parts: Vs.append(v); Fs.append(f + b); b += len(v)
    return np.vstack(Vs), np.vstack(Fs)


def dress(name, k, clothes=None):
    w = np.load(B / f"walk_{name}.npz"); J = {n[2:]: w[n][k] for n in w.files if n[:2] == "J_"}; R = {n[2:]: w[n][k] for n in w.files if n[:2] == "R_"}; o = {}; c = dict(np.load(B / f"head_{name}.npz")) if (B / f"head_{name}.npz").exists() else np.load(B / f"{name}_cast.npz"); d = np.load(B / f"coat/coarse_walk_{clothes or name}.npz")
    # head and neck
    P = c["face_V"] * KM; z = P[:, 2]; a, b = ramp(z, -0.115, -0.075), ramp(z, -0.165, -0.118); W = np.zeros((len(P), len(S.NAMES))); W[:, S.NAMES.index("head")] = a; W[:, S.NAMES.index("neck")] = (1 - a) * b; W[:, S.NAMES.index("chest")] = (1 - a) * (1 - b); o["face"] = S.skin(P + S.EYES, W, J, R); M = np.eye(4); M[:3, :3] = R["head"]; M[:3, 3] = J["skull"] + R["head"] @ (S.EYES - REST["skull"]); o["skull"] = M
    # clothes
    for g, sheet in (("jacket", "parka"), ("trousers", "jeans"), ("shirt", None)):
        cut = K.Cut(g, float(d[g + "_h"])); X = d[g + "_loop"][k].astype(float); X = X + cut.sew(np.zeros((len(cut.uv), 3)))
        if g == "jacket":                                    # the left front lies over the right one: keep them apart by the cloth's thickness
            N = normals(X, cut.T); pc, u = np.zeros(cut.n, int), np.zeros(cut.n); pc[cut.weld] = cut.piece; u[cut.weld] = cut.uv[:, 0]; near = ramp(0.060 - np.abs(u), 0, 0.02); X = X + N * (near * np.where(pc == cut.names.index("frontL"), 0.0022, np.where(pc == cut.names.index("frontR"), -0.0016, 0)))[:, None]; J_, cutJ = X, cut
        o[g + "_V"], o[g + "_T"] = X, cut.T
        if sheet: o[g + "_uv"] = CP.uvs(cut)[cut.tri]
    # what is well under the T-shirt is not drawn; the edge of it stays inside the cloth
    import json; ring = np.array(json.load(open(B / f"{name}_body_contract.json"))["neck_ring"]); r = P; t_ = cKDTree(ring); dd, ii = t_.query(r); below = ring[ii, 2] - r[:, 2]; X, T = o["shirt_V"], o["shirt_T"]; N = normals(X, T); q = o["face"]; far, i = cKDTree(X).query(q); s = ((q - X[i]) * N[i]).sum(1); hit = (below > 0.001) & (far < 0.05); push = np.where(hit, np.maximum(s + 0.0025, 0), 0) * ramp(below, 0.0, 0.004); o["face"] = q - N[i] * push[:, None]; o["face_hide"] = below > 0.016; print("neck skin moved in by at most", (push.max() * 1000).round(1), "mm;", int(o["face_hide"].sum()), "points left out")
    # snaps, cords
    st = []; prof = [(0.0076, 0.0002), (0.0076, 0.0014), (0.0068, 0.0021), (0.0052, 0.0019), (0.0040, 0.0024), (0.0015, 0.0026), (0.0001, 0.0026)]
    for v in (-0.125, -0.245, -0.365, -0.485, -0.605): q, n = lay(cutJ, J_, "frontL", (0.004, v), 0.001); st.append(disc(q[0], n[0], prof))
    for s, p in ((1, "frontL"), (-1, "frontR")): q, n = lay(cutJ, J_, p, (s * 0.165, -0.541), 0.0012); st.append(disc(q[0], n[0], prof))
    for p in ("cuffL", "cuffR"): q, n = lay(cutJ, J_, p, (0.080, -0.020), 0.0010); st.append(disc(q[0], n[0], prof))
    o["snap_V"], o["snap_F"] = gather(st); cd, tip = [], []
    for s, p, l in ((1, "frontL", 0.205), (-1, "frontR", 0.235)):
        t = np.linspace(0, 1, 46); q, n = lay(cutJ, J_, p, np.c_[s * (0.062 + 0.010 * np.sin(t * 4 + s) - 0.012 * t), -0.080 - l * t], 0.0042); q = np.stack([np.convolve(np.pad(q[:, i], 4, mode="edge"), np.ones(9) / 9, "valid") for i in range(3)], 1); cd.append(rope(q[:43], 0.0021)); tip.append(rope(q[41:], np.array([0.0026, 0.0030, 0.0030, 0.0027, 0.0012])))
    o["cord_V"], o["cord_F"] = gather(cd); o["tip_V"], o["tip_F"] = gather(tip)
    # hair: goes with the head, then lies on whatever is under it
    h = c["s_hair"].astype(float) @ R["head"].T + M[:3, 3]; q = h.reshape(-1, 3); Z = np.concatenate([J_[cutJ.T].mean(1), J_]); lo = Z[Z[:, 2] > J["neck"][2] - 0.10]; cell = 0.004; org = lo[:, :2].min(0); ij = ((lo[:, :2] - org) / cell).astype(int); G = np.full(ij.max(0) + 3, -9.0); np.maximum.at(G, (ij[:, 0], ij[:, 1]), lo[:, 2])
    from scipy.ndimage import maximum_filter, uniform_filter
    G = maximum_filter(G, 3); g = np.where(G > 0, G, np.nan); m = np.nan_to_num(g, nan=0); ww = uniform_filter((G > 0).astype(float), 3); G = np.where(ww > 0, uniform_filter(m, 3) / np.maximum(ww, 1e-9), -9); e = ((q[:, :2] - org) / cell).astype(int); ok = (e >= 0).all(1) & (e < G.shape).all(1); top = np.full(len(q), -9.0); top[ok] = G[e[ok, 0], e[ok, 1]]; out = np.hypot(q[:, 0] - J["neck"][0], q[:, 1] - J["neck"][1]); lift = np.maximum(top + 0.004 - q[:, 2], 0) * (top - q[:, 2] < 0.09) * ramp(out, 0.050, 0.066); lift = lift.reshape(h.shape[:2]); lift = np.maximum.accumulate(lift, 1); kernel = np.array([0.25, 0.5, 0.25])
    for _ in range(3): lift = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 1, mode="edge"), kernel, "valid"), 1, lift)
    h[..., 2] += lift; o["hair"] = h; print("hair lifted off the coat by at most", (lift.max() * 1000).round(1), "mm")
    # hands
    hd = np.load(B / f"hand_{name if (B / f'hand_{name}.npz').exists() else 'jules'}.npz"); H.use(name if (B / f"hand_{name}.npz").exists() else "jules")
    for n, s in (("L", 1), ("R", -1)):
        bend = {f: tuple(x * r for x in H.REST[f]) for f, r in (("index", 1.5), ("middle", 1.45), ("ring", 1.4), ("little", 1.4), ("thumb", 1.3))}; A = R["hand" + n] @ S.HANDREST[n]
        for key, W_ in (("V", "W"), ("NV", "NW")): q_ = H.pose(hd[key].astype(float), hd[W_].astype(float), bend); q_[:, :2] *= 1 - 0.42 * ramp(-q_[:, 2:3], 22, 60); o[f"hand{n}_{key}"] = q_ * 0.001 @ A.T + J["wrist" + n]
    # boots: the sole bends at the ball of the foot when the heel is up
    from boots import stand
    bt = np.load(B / "boots.npz")
    for n, s in (("L", 1), ("R", -1)):
        for q in ("upper", "sole", "lace", "loop"): o[f"boot{n}_{q}"] = stand(bt[q + "|V"], J, R, n)
    np.savez(B / f"coat/dressed_{name}_{k:02d}.npz", J=np.array([J["neck"], J["pelvis"]]), **{a: (b if b.dtype.kind == "b" else b.astype(np.int32) if b.dtype.kind == "i" else b.astype(np.float32)) for a, b in o.items()}); print(name, k, "ready; lowest boot", min(o[f"boot{n}_sole"][:, 2].min() for n in "LR").round(4))


if __name__ == "__main__": [dress(sys.argv[1], int(k)) for k in sys.argv[2:]]
