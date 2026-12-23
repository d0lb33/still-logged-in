"""What his hands can do, and whether they go through anything. things/_sam_moves.py check [names]: every position of ACTS measured against his clothes, the belt, the seat and the car.
things/_sam_moves.py pack: the bones, the weights and the folds the game moves him with -> packs/city/things/sam_seat/moves.bin and moves.json (see pack())."""
import json, struct, sys
import numpy as np
import _sam_drape as D
import _sam_rig as S
from _sam_rig import V, unit, ramp
sys.path.insert(0, str(S.ROOT / "hands"))
import grip as G
import rig as RIG
FLIP = np.diag([-1.0, 1, 1])
# what the fingers do: knuckle, middle joint, end joint, sideways (toward the thumb); the thumb: across, away, rolled, knuckle, end; cup of the palm
SHAPES = dict(
    easy=dict(index=(16, 28, 14, 3), middle=(22, 34, 18, 0), ring=(27, 38, 20, -3), little=(30, 36, 18, -8), thumb=(4, 16, 4, 12, 14), cup=5),
    open=dict(index=(4, 16, 8, 6), middle=(8, 20, 10, 1), ring=(13, 25, 12, -5), little=(16, 26, 12, -13), thumb=(-4, 26, 0, 6, 8), cup=2),
    flat=dict(index=(8, 14, 6, 4), middle=(9, 16, 7, 0), ring=(10, 17, 7, -4), little=(11, 17, 8, -10), thumb=(0, 18, 0, 8, 8), cup=1),
    curl=dict(index=(34, 52, 28, 2), middle=(42, 58, 32, 0), ring=(48, 62, 34, -2), little=(52, 60, 32, -5), thumb=(10, 10, 8, 18, 22), cup=9),
    hook=dict(index=(48, 62, 34, 1), middle=(52, 66, 36, 0), ring=(55, 68, 38, -2), little=(58, 64, 34, -4), thumb=(8, 6, 6, 14, 20), cup=10),
    point=dict(index=(10, 18, 9, 3), middle=(40, 58, 30, 0), ring=(50, 64, 34, -2), little=(54, 62, 32, -5), thumb=(10, 8, 8, 20, 22), cup=8),
    pinch=dict(index=(42, 46, 20, 2), middle=(34, 44, 24, 0), ring=(30, 42, 24, -3), little=(28, 38, 20, -8), thumb=(20, 14, 12, 20, 16), cup=8),
)


def skin_of(g, shape, n, H, w, elbow):
    """The hand's skin, in metres, car space: shape is a name or the 22 numbers."""
    f = (g.fingers(shape) if not isinstance(shape, str) else ({k: v for k, v in SHAPES[shape].items() if k != "cup"}, SHAPES[shape]["cup"])); fl = np.eye(3) if n == "R" else FLIP; T, _ = g.B(*f); T[1] = np.eye(3); M, t = RIG.world(g.J, T, (fl @ H, fl @ w * 1000)); return RIG.skin(g.V, g.W, M, t) @ fl / 1000


def car():
    f = S.ROOT / "packs/city/things/halden"; j = json.loads((f / "room.json").read_text()); b = (f / "room.mesh").read_bytes(); nv, ni = np.frombuffer(b, "<u4", 2); P = np.frombuffer(b, np.uint8, nv * 28, 8).reshape(nv, 28)[:, :12].copy().view("<f4").reshape(-1, 3).astype(float); I = np.frombuffer(b, "<u4", ni, 8 + nv * 28); o = []
    for p in j["parts"]:
        if p["reach"] or p["node"] in ("map", "belt.fr"): continue
        t = I[p["first"]:p["first"] + p["count"]].reshape(-1, 3).astype(int); c = P[t]; t = t[(c.min((1)) < (0.15, 0.7, 1.45)).all(1) & (c.max((1)) > (-0.85, -0.75, 0.3)).all(1)]
        if len(t): o.append((p["mat"], p["node"], t))
    return P, o


def check(names):
    g = G.Grip(S.HANDS); d = np.load(S.WORK / "coarse_seat_a.npz"); K = D.K; P, parts = car(); use = np.where(g.V[:, 2] > -8)[0]; T = lambda k: K.Cut(k, float(d[k + "_h"])).T
    cloth = dict(trousers=D.Hull(d["trousers_x"], T("trousers")), belt=D.Hull(d["belt_x"], d["belt_T"][:, ::-1])); body = D.Man()
    from scipy.spatial import cKDTree
    q = np.vstack([P[t].mean(1) for _, _, t in parts]); who = np.concatenate([[f"{m}/{n}"] * len(t) for m, n, t in parts]); nn = np.vstack([unit(np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])) for _, _, t in parts]); tree = cKDTree(q); h = np.load(S.WORK / "hands.npz")
    for w in names:
        J, R = S.place("seat " + w if w != "a" else "seat a"); man = body.at((J, R)); trunk = D.Hull(man, body.part["trunk"]); print("==", w)
        for n in "RL":
            H = R["hand" + n] @ S.HANDREST[n]; ask = (S._act(*{**S.ACTS, **S.MORE}[w])[1 if n == "R" else 4]) if w != "a" else J["wrist" + n]; e = J["elbow" + n]; X = skin_of(g, {**S.ACTS, **S.MORE}[w][0 if n == "R" else 1][6] if w != "a" else h["x" if n == "R" else "y"], n, H, J["wrist" + n], e); p = X[use]; fore = unit(J["wrist" + n] - e); a, i = tree.query(p); gone = np.einsum("ij,ij->i", p - q[i], nn[i]); m = int(a.argmin())
            say = [f"{k} {np.where(np.asarray(z.near(p, 0.09)[0]) >= 0, z.near(p, 0.09)[2], 9).min() * 1000:.0f}" for k, z in cloth.items()] + [f"trunk {np.where(np.asarray(trunk.near(p, 0.09)[0]) >= 0, trunk.near(p, 0.09)[2], 9).min() * 1000:.0f}"]
            print(n, "short by", (np.linalg.norm(J["wrist" + n] - ask) * 1000).round(0), "mm; wrist bent", np.degrees(np.arccos(np.clip(fore @ H[:, 2], -1, 1))).round(0), "twist", round(J["twist" + n]), "| nearest mm:", *say, f"car {a[m] * 1000:.0f} ({who[i[m]]}, behind it {int(((gone < 0) & (a < 0.03)).sum())})", "palm", X[np.argmin(np.linalg.norm(g.V - V(0, -14, 60), axis=1))].round(3), "tip", X[np.argmin(np.linalg.norm(g.V - g.tip["middle"], axis=1))].round(3), "elbow", e.round(2))


BONE = ["still"] + [b + n for n in "RL" for b in ("clav", "up", "fore", "turn", "hand")]; ARM = {b: i for i, b in enumerate(BONE)}      # then 17 of the hand for each side: joints 2 .. 18 of hands/rig.py
def finger(n, j): return len(BONE) + (0 if n == "R" else 17) + j - 2
def feature(J, R, n):
    """What a sleeve feels of its arm: which way the upper arm and the forearm point, how far the forearm is turned, where the shoulder is."""
    return np.concatenate([unit(J["elbow" + n] - J["shoulder" + n]), unit(J["wrist" + n] - J["elbow" + n]), [J["twist" + n] / 90], (J["shoulder" + n] - S.place("seat a")[0]["shoulder" + n]) / 0.10])


def pack():
    """moves.bin: u32 moving points, u32 positions of the arms (folds), u32 bones; then for each moving point u32 its number in room.mesh, u8x4 bones, u8x4 weights (of 255), f32 side (0 his right arm's folds .. 1 his left arm's); then for each position and point half3 off, i8x3 off the normal, padding: 10 bytes.
    moves.json: joints, bones and hands in the lap, the positions, the finger shapes, what is needed to know how near an arm is to each position."""
    names = list(S.ACTS); O = S.WORK / "out"; Z = {k: np.load(O / ("seat" if k == "a" else "seat_" + k) / "full.npz") for k in ["a", *names]}; parts = ("jacket", "trousers", "bits", "hands"); n0 = np.cumsum([0] + [len(Z["a"][p + "|P"]) for p in parts]); pos = {k: np.vstack([z[p + "|P"] for p in parts]) for k, z in Z.items()}; nor = {k: np.vstack([z[p + "|N"] for p in parts]) for k, z in Z.items()}; N = n0[-1]
    raw = (S.ROOT / "packs/city/things/sam_seat/room.mesh").read_bytes(); nv = np.frombuffer(raw, "<u4", 1)[0]; there = np.frombuffer(raw, np.uint8, nv * 28, 8).reshape(nv, 28)[:, :12].copy().view("<f4").reshape(-1, 3); assert nv == N and np.abs(there - pos["a"]).max() < 1e-5, "the body in the pack is another one"
    g = G.Grip(S.HANDS); a = S.place("seat a"); W = np.zeros((N, len(BONE) + 34)); still = np.ones(N, bool)
    # the jacket, and the snaps on it: from the fine cloth, found by where a point is in all positions at once, so that a sleeve lying on the front is not taken for the front
    from scipy.spatial import cKDTree
    d = {k: np.load(S.WORK / f"coarse_seat_{k}.npz") for k in ["a", *names]}; h = float(d["a"]["jacket_h"]); c = D.K.Cut("jacket", h); o = D.make("jacket", h, (c, d["a"]["jacket_x"].astype(float))); man = D.Man(); w = D.goes_with(o, man, man.at(a)); q = np.zeros((o.n, len(BONE)))
    for i, b in enumerate(S.NAMES): q[:, ARM.get(b, 0)] += w[:, i]
    for n in "LR": k = np.unique(c.weld[c.of("cuff" + n)]); q[k] = 0; q[k, ARM["turn" + n]] = 1
    e = o.e; deg = np.bincount(e.ravel(), minlength=o.n)[:, None]; cuffs = np.unique(c.weld[c.of("cuffL", "cuffR")]); fix = q[cuffs].copy()
    for _ in range(4): s = np.zeros_like(q); np.add.at(s, e[:, 0], q[e[:, 1]]); np.add.at(s, e[:, 1], q[e[:, 0]]); q = 0.5 * q + 0.5 * s / deg; q[cuffs] = fix
    fine = np.hstack([d[k]["jacket_x"].astype(float) for k in d]); tree = cKDTree(fine); moved = max((np.linalg.norm(pos[k] - pos["a"], axis=1) for k in names), key=lambda v: v.sum()); far = np.max([np.linalg.norm(pos[k] - pos["a"], axis=1) for k in names], 0); jac = np.where((np.arange(N) < n0[1]) | ((np.arange(N) >= n0[2]) & (np.arange(N) < n0[3]) & (far > 1e-6)))[0]
    dist, i = tree.query(np.hstack([pos[k] for k in d])[jac], k=3); u = 1 / (dist + 1e-4); u /= u.sum(1, keepdims=True); W[jac, :len(BONE)] = (q[i] * u[..., None]).sum(1); print("jacket points", len(jac), "snaps among them", int((jac >= n0[1]).sum()), "off the fine cloth mm", (np.percentile(dist[:, 0], [50, 99]) * 1000).round(1))
    # the hands; and the plaster, that goes with the bone it sits on
    rig, m = g.W, np.load(S.HANDOUT / f"maps/{S.HANDS}_uv.npz"); hand_ = np.arange(n0[3], N); half = len(hand_) // 2; lap = np.load(S.WORK / "hands.npz")
    for n, k in (("R", hand_[:half]), ("L", hand_[half:])):
        dd, i = cKDTree(lap[n]).query(pos["a"][k]); assert dd.max() < 1e-6; W[k, ARM["turn" + n]] = rig[i, 0]; W[k, ARM["hand" + n]] = rig[i, 1]
        for j in range(2, 19): W[k, finger(n, j)] = rig[i, j]
        print("hand", n, len(k), "points")
    dd, i = cKDTree(lap["R"][g.own[:, 2]]).query(pos["a"][n0[2]:n0[3]]); k = np.where(dd < 0.0032)[0]; near = np.where(g.own[:, 2])[0][i[k]]; j = int(np.round(np.median(rig[near].argmax(1)))); W[n0[2] + k] = 0; W[n0[2] + k, finger("R", j)] = 1; print("plaster", len(k), "points on joint", j)
    move = np.where(W[:, 1:].sum(1) > 0.004)[0]; move = np.union1d(move, jac); w4 = np.argsort(-W[move], 1)[:, :4]; v4 = np.take_along_axis(W[move], w4, 1); v4 /= v4.sum(1, keepdims=True); b8 = np.floor(v4 * 255 + 0.5).astype(int); b8[:, 0] += 255 - b8.sum(1)
    side = np.where(np.isin(np.arange(N), jac), ramp(pos["a"][:, 0], -0.42, -0.30), 0)[move]; sl = W[move][:, 1:6].sum(1), W[move][:, 6:11].sum(1); side = np.where(sl[0] > 0.15 + sl[1], 0, np.where(sl[1] > 0.15 + sl[0], 1, side)); side = side.astype("<f4"); isj = np.isin(move, jac)
    # folds: what the bones alone do not do
    S0 = {b: i for i, b in enumerate(S.NAMES)}; WW = np.zeros((len(move), len(S.NAMES))); lay = np.zeros((len(names), len(move)), np.dtype([("p", "<f2", 3), ("n", "i1", 4)])); feat = {n: [feature(*a, n)] for n in "RL"}
    for col, b in enumerate(BONE): WW[:, S0["chest" if b == "still" else b]] = np.where(w4 == col, b8 / 255, 0).sum(1)
    def dq(pose):                                           # from the lap to this position, as the game does it
        A, B = S.bones(*a), S.bones(*pose); qs, ds = [], []
        for b in S.NAMES: M = B[b][0] @ A[b][0].T if b in ARM else np.eye(3); t = B[b][2] - M @ A[b][2] if b in ARM else V(0, 0, 0); x = S._quat(M); x = x if x[0] >= 0 else -x; qs.append(x); ds.append(0.5 * S.qmul(V(0, *t), x))
        return np.array(qs), np.array(ds)
    def bend(P, Nn, Q, Dd): r, e_ = WW @ Q, WW @ Dd; l = np.linalg.norm(r, axis=1, keepdims=True); r, e_ = r / l, e_ / l; t = 2 * S.qmul(e_, r * [1, -1, -1, -1])[:, 1:]; f = lambda x, r_: x + 2 * np.cross(r_[:, 1:], np.cross(r_[:, 1:], x) + r_[:, :1] * x); return f(P, r) + t, f(Nn, r), lambda x: f(x, r * [1, -1, -1, -1])
    for k, name in enumerate(names):
        pose = S.place("seat " + name); X, Nn, back = bend(pos["a"][move], nor["a"][move], *dq(pose)); off = np.where(isj[:, None], back(pos[name][move] - X), 0); dn = np.where(isj[:, None], back(nor[name][move]) - nor["a"][move], 0); lay[k]["p"] = off; lay[k]["n"][:, :3] = np.clip(np.round(dn * 63.5), -127, 127); [feat[n].append(feature(*pose, n)) for n in "RL"]; z = np.linalg.norm(off[isj], axis=1) * 1000; print(name, "folds beyond the bones, mm", np.percentile(z, [50, 95, 100]).round(1))
    out = S.ROOT / "packs/city/things/sam_seat"; pts = np.zeros(len(move), np.dtype([("i", "<u4"), ("b", "u1", 4), ("w", "u1", 4), ("s", "<f4")])); pts["i"], pts["b"], pts["w"], pts["s"] = move, w4, b8, side; (out / "moves.bin").write_bytes(struct.pack("<III", len(move), len(names), len(BONE) + 34) + pts.tobytes() + lay.tobytes())
    J, R = a; sh = {}
    for name in SHAPES: T, _ = g.B({k: v for k, v in SHAPES[name].items() if k != "cup"}, SHAPES[name]["cup"]); sh[name] = [S._quat(T[j]).round(6).tolist() for j in range(2, 19)]
    for n, x in (("lapR", lap["x"]), ("lapL", lap["y"])): T, _ = g.B(*g.fingers(x)); sh[n] = [S._quat(T[j]).round(6).tolist() for j in range(2, 19)]
    r = lambda v: np.asarray(v, float).round(6).tolist(); arms = {}
    for n in "RL":
        F = np.array(feat[n]); s2 = 2 * np.median([np.sort(((F - f) ** 2).sum(1))[2] for f in F]); K_ = np.exp(-((F[:, None] - F[None]) ** 2).sum(-1) / s2); arms[n] = dict(features=r(F), spread=float(s2), solve=r(np.linalg.inv(K_ + 1e-4 * np.eye(len(F))))); print("arm", n, "spread", round(float(s2), 3), "condition", round(float(np.linalg.cond(K_)), 1))
        arms[n].update(clav=r(J["clav" + n]), shoulder=r(J["shoulder" + n]), elbow=r(J["elbow" + n]), mid=r(J["mid" + n]), wrist=r(J["wrist" + n]), rest={k: r(S.REST[k + n]) for k in ("clav", "shoulder", "elbow", "wrist")}, handrest=r(S.HANDREST[n]), chest=r(J["chest"]), turns={b: r(R[b + n]) for b in ("clav", "up", "fore", "turn", "hand")})
    lp = S.LAP; acts = {"lap": dict(R=dict(hand=r(lp["R"][0]), wrist=r(lp["R"][1]), pole=[-0.75, 0.55, -0.50], lift=0.014, fwd=0.024, shape="lapR"), L=dict(hand=r(lp["L"][0]), wrist=r(lp["L"][1]), pole=[0.70, 0.60, -0.50], lift=0.016, fwd=0.028, shape="lapL"))}
    for name, q in {**S.ACTS, **S.MORE}.items(): acts[name] = {n: dict(hand=r(S.hand(n, q[i][0], q[i][1])), wrist=r(q[i][2]), pole=r(q[i][3]), lift=q[i][4], fwd=q[i][5], shape=q[i][6]) for i, n in enumerate("RL")}
    (out / "moves.json").write_text(json.dumps(dict(chest=r(R["chest"]), restchest=r(S.REST["chest"]), handjoints=r(g.J / 1000), parents=RIG.PARENT, arms=arms, acts=acts, shapes=sh, folds=names))); print("moves.bin", round((out / "moves.bin").stat().st_size / 1e6, 2), "MB,", len(move), "moving points")


if __name__ == "__main__":
    if sys.argv[1] == "check": check(sys.argv[2:] or ["a", *S.ACTS, *S.MORE])
    if sys.argv[1] == "pack": pack()
