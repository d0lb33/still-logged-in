"""Heads built on ICT-FaceKit (MIT, USC ICT): blended identities and its 53 expression shapes, brought into the same millimetre space as head.py.
Run with python3 -I people/facekit.py: it only reads .obj text. First run packs what we need into build/people/facekit.npz."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; SRC = ROOT / "scans/people/facekit/files/ICT-FaceKit-master/FaceXModel"; from describe import OUT, SHARED, person as described


def obj(p):
    V, T, F, FT = [], [], [], []
    for l in open(p, encoding="ascii", errors="replace"):
        w = l.split()
        if not w: continue
        if w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w[0] == "vt": T.append([float(x) for x in w[1:3]])
        elif w[0] == "f": q = [c.split("/") for c in w[1:]]; q = q + q[-1:] * (4 - len(q)); F.append([int(c[0]) - 1 for c in q[:4]]); FT.append([int(c[1]) - 1 for c in q[:4]])
    return np.array(V, np.float32), np.array(T, np.float32), np.array(F, np.int32), np.array(FT, np.int32)


def pack():
    from concurrent.futures import ProcessPoolExecutor
    V, T, F, FT = obj(SRC / "generic_neutral_mesh.obj"); ids = [SRC / f"identity{i:03d}.obj" for i in range(100)]; ex = sorted(p for p in SRC.glob("*.obj") if not p.name.startswith(("identity", "generic")))
    with ProcessPoolExecutor(24) as e: R = list(e.map(only, ids + ex))
    R = np.array(R); np.savez(SHARED / "facekit.npz", V=V, T=T, F=F, FT=FT, I=R[:100] - V, E=R[100:] - V, names=[p.stem for p in ex]); print(V.shape, F.shape, len(ex), V.min(0), V.max(0))
def only(p): return obj(p)[0]


def mm(V): return np.stack([V[..., 0] * 10, (V[..., 2] - 9.64) * 10, (V[..., 1] - 3.617) * 10], -1)
def kit(): d = np.load(SHARED / "facekit.npz"); return d
LM = [1225, 1888, 1052, 367, 1719, 1722, 2199, 1447, 966, 3661, 4390, 3927, 3924, 2608, 3272, 4088, 3443, 268, 493, 1914, 2044, 1401, 3615, 4240, 4114, 2734, 2509, 978, 4527, 4942, 4857, 1140, 2075, 1147, 4269, 3360, 1507, 1542, 1537, 1528, 1518, 1511, 3742, 3751, 3756, 3721, 3725, 3732, 5708, 5695, 2081, 0, 4275, 6200, 6213, 6346, 6461, 5518, 5957, 5841, 5702, 5711, 5533, 6216, 6207, 6470, 5517, 5966]
# what can be asked for, in mm: (landmark a, landmark b, axis) -> b - a
ASK = dict(nose_wide=(31, 35, 0), nose_long=(27, 33, 2), nose_out=(33, 30, 1), bridge=(39, 27, 1), mouth_wide=(48, 54, 0), upper_lip=(62, 51, 2), lower_lip=(57, 66, 2), lip_out=(8, 57, 1), jaw_wide=(4, 12, 0), cheek_wide=(1, 15, 0), chin_wide=(7, 9, 0), chin_long=(8, 57, 2), brow_up=(38, 20, 2), eye_wide=(36, 39, 0), eye_open=(41, 37, 2), brow_out=(27, 21, 1), philtrum=(51, 33, 2))


def person(ask, seed, spread=0.45, soft=0.05, n=60):
    """An invented face: a random blend of all the measured ways faces differ, pulled to the asked measures (mm added to the average). Returns weights."""
    d = kit(); I = mm(d["I"]) - mm(np.zeros(3)); rng = np.random.default_rng(seed); c0 = rng.normal(0, spread, 100) * np.r_[np.full(1, 0.3), np.ones(n - 1), np.zeros(100 - n)]; A_, b = [], []
    for k, v in ask.items(): i, j, ax = ASK[k]; r = I[:, LM[j], ax] - I[:, LM[i], ax]; A_.append(r); b.append(v)
    A_, b = np.array(A_), np.array(b); A_[:, n:] = 0; g = np.linalg.solve(A_ @ A_.T + soft * np.eye(len(b)) * np.trace(A_ @ A_.T) / len(b), b - A_ @ c0); c = c0 + A_.T @ g; print("weights", round(float(np.abs(c).max()), 2), {k: round(float(x), 1) for k, x in zip(ask, A_ @ c)}); return c


def shape(c): d = kit(); return mm(d["V"] + np.tensordot(c, d["I"], 1))


# the same places on head.py's face (x, z), so that skin.py's painting, which knows that face, lands right on this one: index in LM -> place
SAME = {17: (-53, 10), 18: (-46, 15.6), 19: (-37, 18.2), 20: (-26, 17.8), 21: (-12, 14), 36: (-47, 0), 37: (-37, 5), 38: (-27, 5), 39: (-17.5, -2), 40: (-26, -6), 41: (-37, -6), 27: (0, 1.5), 28: (0, -9), 29: (0, -20), 30: (0, -33), 31: (-14.5, -40), 32: (-6, -42), 33: (0, -43), 48: (-26, -63.3), 49: (-15, -58.5), 50: (-6, -56.6), 51: (0, -57.6), 57: (0, -72), 58: (-9, -71.2), 59: (-18, -68), 62: (0, -62.6), 66: (0, -63.4), 61: (-10, -62.8), 67: (-10, -63.4), 60: (-23, -63.2), 8: (0, -103)}


def canon(V0):
    """Where each point of the average FaceKit face lies on head.py's face."""
    from scipy.interpolate import RBFInterpolator
    h = np.load(SHARED / "head.npz"); H = (h["V"] * 1000 * [1, -1, 1])[np.unique(h["F"])]; A_, B = [], []
    for i, (x, z) in SAME.items():
        k = np.hypot(H[:, 0] - x, H[:, 2] - z) < 1.6; f = H[k][:, 1].max() if k.any() else -10
        for q in ((1, -1) if x else (1,)): A_.append(V0[LM[i]] * [q, 1, 1]); B.append([x * q, f, z])
    for x, f, z in ((0, -20, 75), (0, -110, 102), (0, -185, 40), (0, -160, -50), (0, -48, -150), (55, -60, -90), (62, -62, -60), (74, -85, -11), (68, -45, 0), (45, -20, 60), (60, -90, 60), (52, -95, -140), (40, 0, -30)):
        for q in ((1, -1) if x else (1,)): p = np.array([x * q, f, z], float); s_ = np.array([q, 1, 1]); A_.append(V0[np.argmin(np.linalg.norm(V0[:11248] - (p + [0, 6, -4 if z < -40 else 3]), axis=1))]); B.append(p)
    A_, B = np.array(A_, float), np.array(B, float); _, u = np.unique(A_.round(3), axis=0, return_index=True); return lambda X: X + RBFInterpolator(A_[u], (B - A_)[u], kernel="thin_plate_spline", smoothing=0.5)(X)


def inside(P, poly):
    """Signed distance to a closed line, + inside. Two dimensions."""
    a, b = poly, np.roll(poly, -1, 0); d = b - a; t = np.clip(((P[:, None] - a) * d).sum(-1) / (d * d).sum(-1), 0, 1); q = np.linalg.norm(P[:, None] - a - t[..., None] * d, axis=2).min(1); y = P[:, 1:2]; c = ((a[:, 1] > y) != (b[:, 1] > y)) & (P[:, :1] < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-12) + a[:, 0]); return np.where(c.sum(1) % 2 == 1, q, -q)


def loop(ids, V, n=8):
    from scipy.interpolate import CubicSpline
    p = V[[LM[i] for i in ids]]; p = np.vstack([p, p[:1]]); return CubicSpline(np.arange(len(p)), p, bc_type="periodic")(np.linspace(0, len(p) - 1, n * len(ids), endpoint=False))


def teeth(F):
    """The points of each tooth."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    f = F[17006:21496]; u, i = np.unique(f, return_inverse=True); i = i.reshape(-1, 4); l = connected_components(coo_matrix((np.ones(i.size), (i.ravel(), np.roll(i, -1, 1).ravel())), (len(u), len(u))), False)[1]; return [u[l == k] for k in range(l.max() + 1)]


def fit(V, E, names, F):
    """This face is slighter than the average one its teeth were made for: they go back behind the lip. A whole blink closes the eye."""
    V, E = V.copy(), E.copy()
    for a, b, tooth in ((17006, 21496, True), (14034, 17006, False)):
        u = np.unique(F[a:b]); r = V[u].copy(); V[u, 0] -= 0.05 * r[:, 0]; V[u, 1] -= 2.1 if tooth else 2.6
        if tooth: V[u, 2] += np.where(r[:, 2] > -73.6, -0.5, 0.3)
    for k, ids in enumerate(teeth(F)):                                                                               # nobody's teeth are a ruler: each turns and stands a little its own way
        g = np.random.default_rng(900 + k); c = V[ids].mean(0); a = np.radians(g.normal(0, (2.2, 2.0, 3.6))); R = np.eye(3)
        for i, t in enumerate(a): q = np.eye(3); u, v = [(1, 2), (2, 0), (0, 1)][i]; q[u, u] = q[v, v] = np.cos(t); q[u, v], q[v, u] = -np.sin(t), np.sin(t); R = q @ R
        V[ids] = (V[ids] - c) @ R.T * (1 + g.normal(0, 0.02, 3)) + c + g.normal(0, (0.10, 0.22, 0.20))
    for n in ("eyeBlink_L", "eyeBlink_R"): E[names.index(n)] *= 1.12
    # shapes FaceKit has not got, added after its own so that nothing moves: the tongue against the ridge behind the upper teeth (l n t d), the tongue between the teeth (th), and a swallow
    from head import ease
    t = np.unique(F[14034:17006]); p = V[t]; x, f, z = p.T; f = f + 2.6; w = ease((f + 34) / 33) ** 1.4 * (f < 1.2) * ease((z + 89) / 7) * (z < -62) * np.clip(1 - (np.abs(x) / 18) ** 4, 0, 1); more = []
    for d in ((0, 6.5, 12.5), (0, 14.5, 7.5)): e = np.zeros_like(V, dtype=np.float32); e[t] = w[:, None] * np.array(d); more.append(e)
    n = np.arange(11248); p = V[n]; g = lambda c, s: np.exp(-(((p - np.array(c)) / np.array(s)) ** 2).sum(1)); at = lambda z: (0.5, np.interp(z, [-164, -149, -133], [-61.6, -55.9, -48.8]), z); apple = g(at(-149), (9, 14, 9)); up = g(at(-135), (10, 14, 9)); V[n] += apple[:, None] * np.array([0, 2.4, 0.5]); e = np.zeros_like(V, dtype=np.float32); e[n] = (up * 3.2 - apple * 2.0)[:, None] * np.array([0, 1, 0.2]) - (1.6 * g((0, -22, -122), (18, 14, 9)))[:, None] * np.array([0, 0, 1.0]); more.append(e)
    return V, np.concatenate([E, np.stack(more).astype(E.dtype)]), names + ["tongueUp", "tongueOut", "swallow"]


from neckfit import fit as neck


def save(name, c, tweak=None, levels=2):
    """Subdivided face and neck, eyes, teeth, gums, in millimetres; the skin places skin.py needs; and the shapes for talking."""
    from head import ease, subdivide
    d = kit(); F, FT, T = d["F"], d["FT"], d["T"]; mean = mm(d["V"]).astype(float); V = shape(c).astype(float); V = tweak(V, mean) if tweak else V; V = neck(V, F, name); C = canon(mean)(mean[:11248])
    lip = np.zeros(len(V)); fr = mean[:11248]; k = (fr[:, 1] > -22) & (np.abs(fr[:, 0]) < 34) & (fr[:, 2] < -52) & (fr[:, 2] > -92); s = inside(fr[k][:, [0, 2]], loop(range(48, 60), mean)[:, [0, 2]]); lip[:11248][k] = 0.28 + ease((s + 0.9) / 1.8) * 0.6 * (s > -0.9) - 0.28 * (s <= -0.9)
    e = np.sort(np.stack([F[:11144], np.roll(F[:11144], -1, 1)], 2).reshape(-1, 2), 1); u, n = np.unique(e, axis=0, return_counts=True); rim = np.unique(u[n == 1]); rim = rim[(mean[rim, 1] > -40)]; from scipy.spatial import cKDTree
    eye = rim[mean[rim, 2] > -20]; dist = cKDTree(mean[eye]).query(mean[:11248])[0]; wet = np.zeros(len(V)); wet[:11248] = ease((1.7 - dist) / 1.0); mouth = rim[(mean[rim, 2] < -55)]; hid = np.zeros(len(V)); dm = cKDTree(mean[mouth]).query(mean[:11248])[0] if len(mouth) else np.full(11248, 9); wet[:11248] = np.maximum(wet[:11248], 0.6 * ease((1.2 - dm) / 1.2)); print("eye rim", len(eye), "mouth rim", len(mouth))
    nos = ease(1 - np.linalg.norm((np.abs(mean[:11248]) * [1, 1, 1] - np.array([6.5, 0, 0]) - np.array([0, 21, 45.5])) / np.array([3.6, 7, 3.4]), axis=1)); hid[:11248] = np.clip(nos * 1.4, 0, 1)
    X = np.zeros((len(V), 6)); X[:11248, :3] = C; X[:, 3], X[:, 4], X[:, 5] = lip, wet, hid; o = {}; E = mm(d["E"]) - mm(np.zeros(3)); names = [str(n) for n in d["names"]]; V, E, names = fit(V, E, names, F)
    use = F[:11144]; Q, G_ = np.hstack([V, X]), use; UV, GT = T, FT[:11144]
    for _ in range(levels): Q, G_ = subdivide(Q, G_); UV, GT = subdivide(UV, GT)
    m4 = 4**levels; nf = 9230 * m4
    for tag, a, b, off in (("", 0, nf, 0), ("_neck", nf, len(G_), 1)):
        f, ft = G_[a:b], GT[a:b]; uv = UV - [off, 0]; VU, TU = np.zeros((len(uv), 3)), np.zeros((len(uv), 3)); VU[ft.ravel()] = Q[f.ravel(), 3:6]; TU[ft.ravel()] = Q[f.ravel(), 6:9]; np.savez(OUT / f"{name}{tag}_head.npz", V=Q[:, :3] * [0.001, -0.001, 0.001], F=f, UV=uv, FT=ft, VU=VU, TU=TU, T=Q[:, 6:9], C=Q[:, 3:6])
    np.savez(OUT / f"{name}_kit.npz", V=V, F=F, FT=FT, T=T, E=E, names=names, C=C, X=X, coeff=c); print(name, "saved", len(Q), "points")


def asym(V, seed, size=1.0):
    """No face is the same on both sides: slow bends of a millimetre or so."""
    rng = np.random.default_rng(seed); o = np.zeros_like(V)
    for _ in range(7): c = rng.uniform((-60, -40, -100), (60, 20, 60)); o += np.exp(-(((V - c) / rng.uniform(24, 42)) ** 2).sum(1))[:, None] * rng.normal(0, 0.8, 3) * size
    return V + o


def asked(name): me = described(name); return me("shape.measures", {}), me("shape.blend", 1), me("shape.uneven", 31)          # asked measures, which blend, which unevenness
if __name__ == "__main__":
    if not (SHARED / "facekit.npz").exists(): pack()
    a = sys.argv[1:]
    if a and a[0] == "look":                                                   # look NAME blend blend ...: the asked measures on other blends, in clay, front and side: build/faces/look/NAME.png
        from PIL import Image, ImageDraw; from head import subdivide; ask, own, un = asked(a[1]); F = np.vstack([kit()["F"][:11144], kit()["F"][21496:22296], kit()["F"][23094:23894]]); W, H, s = 420, 560, 2.1; seeds = [int(q) for q in a[2:]] or [own + k for k in range(6)]; sheet = Image.new("RGB", (W * len(seeds), 2 * H), (26, 28, 32)); d = ImageDraw.Draw(sheet)
        for k, sd in enumerate(seeds):
            V, Fk = subdivide(asym(shape(person(ask, sd)).astype(float), un), F)
            for row, (sx, deep) in enumerate(((V[:, 0], V[:, 1]), (V[:, 1] + 75, -V[:, 0]))):
                n = -np.cross(V[Fk[:, 2]] - V[Fk[:, 0]], V[Fk[:, 3]] - V[Fk[:, 1]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; see = n[:, 1] if row == 0 else -n[:, 0]; keep = np.where((see > 0) & (V[Fk, 2].min(1) > -165))[0]; keep = keep[np.argsort(deep[Fk[keep]].mean(1))]; light = np.clip(n @ (np.array([-0.45, 0.70, 0.55]) if row == 0 else np.array([-0.60, 0.55, 0.58])), 0, 1)
                for f in keep: g = int(40 + 185 * light[f] ** 0.8); d.polygon([(W * k + W / 2 + s * sx[i], H * row + H * 0.42 - s * V[i, 2]) for i in Fk[f]], fill=(g, int(g * 0.93), int(g * 0.87)))
            d.text((W * k + 10, 10), f"blend {sd}" + (" (now)" if sd == own else ""), fill="white")
        o = Path(__file__).resolve().parents[1] / "build/faces/look"; o.mkdir(parents=True, exist_ok=True); sheet.save(o / f"{a[1]}.png"); print(o / f"{a[1]}.png")
    elif a and a[0] == "try":                                                    # try NAME seed seed seed: in clay, side by side
        d = kit(); F = d["F"]; o = {}
        for k, s in enumerate(int(q) for q in a[2:]): V = shape(person(asked(a[1])[0], s)); Q = V * [0.001, -0.001, 0.001] + [0.22 * k, 0, 0]; o[f"V_{k}"] = Q; o[f"F_{k}"] = np.vstack([F[:11144], F[21496:22296], F[23094:23894]])
        np.savez(OUT / "kit_clay.npz", **o)
    else:
        for n in a: ask, s, u = asked(n); save(n, person(ask, s), lambda V, M: asym(V, u))
