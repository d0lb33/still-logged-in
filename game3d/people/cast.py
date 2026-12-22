"""What Blender needs for a FaceKit person, worked out beforehand: the bent face, eyes, teeth, glasses, a T-shirt neck and jacket collar. people/cast.py NAME [shape=weight ...] -> build/people/NAME_cast.npz"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); from head import A, ease, subdivide; from describe import OUT, person; import glasses


def smooth(V, F, n=2):
    for _ in range(n): V, F = subdivide(V, F)
    return V, F


def nor(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); o = np.zeros_like(V)
    for k in range(4): np.add.at(o, F[:, k], n)
    return o / (np.linalg.norm(o, axis=1)[:, None] + 1e-12)


def make(name, w, keep=True):
    k = np.load(OUT / f"{name}_kit.npz"); V, F, E, names = k["V"].astype(float), k["F"], k["E"], list(k["names"]); D = sum(v * E[names.index(n)] for n, v in w.items()) if w else np.zeros_like(V); h = np.load(OUT / f"{name}_head.npz"); nk = np.load(OUT / f"{name}_neck_head.npz"); o = {}; W = V + D
    Q, G = np.hstack([W, V]), F[:11144]
    for _ in range(2): Q, G = subdivide(Q, G)
    nf = 9230 * 16; o.update(face_V=Q[:, :3], face_F=G[:nf], neck_F=G[nf:], uv=h["UV"], face_FT=h["FT"], uv2=nk["UV"], neck_FT=nk["FT"], move=(Q[:, :3] - Q[:, 3:6]).astype(np.float32))
    for q, a in (("L", 21451), ("R", 23021)):
        X = V[a:a + 770]; c = np.linalg.lstsq(np.c_[2 * X, np.ones(len(X))], (X**2).sum(1), rcond=None)[0]; r = np.sqrt(c[3] + (c[:3] ** 2).sum()); o["eye" + q] = np.r_[c[:3], r]; keep and print("eye", q, o["eye" + q].round(2))
    for n, a, b in (("teeth", 17006, 21496), ("gum", 14034, 17006), ("mouth", 11144, 13226), ("socketL", 13226, 13630), ("socketR", 13630, 14034), ("tear", 24692, 25018)):
        f = F[a:b]; u, i = np.unique(f, return_inverse=True); v, f = W[u].copy(), i.reshape(-1, 4)
        if n == "gum":                                                                                                # the tongue is the part inside the arch of the lower teeth
            r = V[u]; arch = lambda p: 7.5 - 0.050 * np.abs(p[:, 0]) ** 2.0; c = r[f].mean(1); lo = c[:, 2] < -60; tongue = lo & (c[:, 1] < arch(c)) & (np.abs(c[:, 0]) < 19) & (c[:, 2] > -92); t = f[tongue]; uu, ii = np.unique(t, return_inverse=True); o["tongue_V"], o["tongue_F"] = smooth(v[uu], ii.reshape(-1, 4), 1); f = f[~tongue]
        if n == "teeth":                                                                                              # warm, no two alike, darker by the gum and towards the back
            from facekit import teeth
            c = np.ones((len(v), 3)); r = V[u]
            for j, ids in enumerate(teeth(F)):
                m = np.isin(u, ids); g = np.random.default_rng(70 + j); z = r[m][:, 2]; up = r[m][:, 2].mean() > -73.6; e = (z - z.min()) / np.ptp(z); e = e if up else 1 - e; e = ease((e - 0.25) / 0.5)[:, None]; back = ease((10 - r[m][:, 1].mean()) / 34); c[m] = A([0.74, 0.575, 0.445]) * (1 + g.normal(0, 0.05)) * (1 - A([0.18, 0.30, 0.42]) * e) * (1 - A([0.35, 0.42, 0.50]) * back) * (1 + g.normal(0, 0.02, 3))
            v, f = smooth(np.hstack([v, c]), f, 1); v, c = v[:, :3], v[:, 3:]; o["teeth_C"] = c
        else: v, f = smooth(v, f, 1)
        o[n + "_V"], o[n + "_F"] = v, f
    for n, (v, f) in (glasses.fit(V) if person(name)("wear.glasses") else {}).items(): o["g_" + n + "_V"], o["g_" + n + "_F"] = v, f
    # T-shirt neck: a ring lying on the skin where the neck meets the chest, tipped forward
    body = V[:11248]; t = np.linspace(0, 2 * np.pi, 193)[:-1]; ax = A([0.0, -88.0]); high = lambda t: -128 - 40 * (0.5 + 0.5 * np.cos(t)) ** 1.4           # t 0 in front
    B = np.vstack([body[(body[:, 2] < -70)]]); az = np.arctan2(B[:, 0] - ax[0], B[:, 1] - ax[1]); rad = np.hypot(B[:, 0] - ax[0], B[:, 1] - ax[1]); from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator; z3 = B[:, 2] / 40; pts = np.vstack([np.c_[az + s, z3] for s in (-2 * np.pi, 0, 2 * np.pi)]); rr = np.tile(rad, 3); li, ne = LinearNDInterpolator(pts, rr), NearestNDInterpolator(pts, rr)
    def R(t, z): v = li(np.c_[np.mod(t + np.pi, 2 * np.pi) - np.pi, z / 40]); return np.where(np.isnan(v), ne(np.c_[np.mod(t + np.pi, 2 * np.pi) - np.pi, z / 40]), v)
    from scipy.ndimage import gaussian_filter1d
    def loft(rows):
        P = []
        for dz, off in rows: z = high(t) + dz; r = gaussian_filter1d(R(t, z), 3, mode="wrap") + off; P.append(np.stack([ax[0] + r * np.sin(t), ax[1] + r * np.cos(t), z], 1))
        n = len(rows); I = np.arange(n * 192).reshape(n, 192); return np.concatenate(P), np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4)
    o["tee_V"], o["tee_F"] = loft([(-6, 0.2), (0.5, 0.6), (1.5, 1.6), (0.6, 2.7), (-3, 3.1), (-9, 3.2), (-16, 3.1), (-19.5, 2.9), (-20.5, 2.2), (-22, 2.4), (-34, 2.8), (-50, 3.0), (-70, 3.0)])
    # hair rides on the skin under it, turning with it
    from scipy.spatial import cKDTree
    use = np.unique(o["face_F"]); N0, N1 = nor(Q[:, 3:6], G), nor(Q[:, :3], G); tr = cKDTree(Q[use, 3:6]); hs = np.load(OUT / f"{name}_hair.npz")
    for n in hs.files:
        s = hs[n] * 1000 * A([1, -1, 1]); d_, i = tr.query(s[:, 0], k=6); i = use[i]; wt = 1 / (d_ + 0.15); wt /= wt.sum(1, keepdims=True); mv = (o["move"][i] * wt[..., None]).sum(1); a, b = (N0[i] * wt[..., None]).sum(1), (N1[i] * wt[..., None]).sum(1); a, b = a / np.linalg.norm(a, axis=1)[:, None], b / np.linalg.norm(b, axis=1)[:, None]; v = np.cross(a, b); c = (a * b).sum(1); r = s - s[:, :1]; r = r + np.cross(v[:, None], r) + np.cross(v[:, None], np.cross(v[:, None], r)) / (1 + c)[:, None, None]; o["s_" + n] = ((r + s[:, :1] + mv[:, None]) * A([1, -1, 1]) * 0.001).astype(np.float32)
    g = lambda n, q: w.get(f"eyeLook{n}_{q}", 0.0); o["look"] = A([[34 * (g("Out", "L") - g("In", "L")), 27 * g("Up", "L") - 30 * g("Down", "L")], [34 * (g("In", "R") - g("Out", "R")), 27 * g("Up", "R") - 30 * g("Down", "R")]])          # degrees, towards his left and up
    from crease import weights; o["crease"] = A(list(weights(w).values()))
    # the rain on him rides on the skin too
    if (OUT / f"{name}_wet.npz").exists():
        W_ = np.load(OUT / f"{name}_wet.npz")
        for n in ("run", "drop", "hang"): d_, i = tr.query(W_[n + "_at"], k=4); wt = 1 / (d_ + 0.1); wt /= wt.sum(1, keepdims=True); o[f"w_{n}_V"], o[f"w_{n}_F"] = W_[n + "_V"] + (o["move"][use[i]] * wt[..., None]).sum(1), W_[n + "_F"]
    if not keep: return o
    np.savez(OUT / (f"{name}_pose.npz" if w else f"{name}_cast.npz"), **o)          # the cast is the face at rest, for everyone; a bent one is only for my pictures


def rest(name):
    """The face at ease, for whoever is seen without being spoken to: head.rest in the description -> NAME_rest.npz"""
    w = {}
    for a, v in person(name)("rest", {}).items(): w.update({a: v} if a[-2:] in ("_L", "_R") else {a + s: v for s in ("_L", "_R")})
    np.savez(OUT / f"{name}_rest.npz", **make(name, w, keep=False))


if __name__ == "__main__": rest(sys.argv[1]) if sys.argv[2:] == ["rest"] else make(sys.argv[1], {a.split("=")[0]: float(a.split("=")[1]) for a in sys.argv[2:]})
