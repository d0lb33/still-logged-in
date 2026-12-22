"""Find how a hand holds a thing: bend the fingers until their pads touch it and nothing sinks in. python3 people/grip.py WHO -> build/people/grip_WHO.json
All in the hand's own millimetres (right hand, thumb at +x, back of the hand +y). Each result gives the bends, the thumb's turns and where the thing sits in the hand."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, str(Path(__file__).parent)); import hand as H
from hand import A, G, NAMES, about, ease, rad, unit


def box(P, half, r=3.0): q = np.abs(P) - (A(half) - r); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
def rod(P, a, b, r): t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(P - a - t[:, None] * (b - a), axis=1) - r
def ring(P, R, r): return np.hypot(np.hypot(P[:, 0], P[:, 1]) - R, P[:, 2]) - r             # a ring about its own z


class Try:
    """x: 5 x (first, second bend) with the last joint following, spread x 4, thumb's root x 3, thing's turn x 3 and place x 3."""
    def __init__(s, who):
        H.use(who); s.m = H.build(); tag = A([[t[0] == q for q in NAMES] for t in s.m.tag], float); s.W = H.weights(s.m.V, tag, s.m.F); s.S = H.ME["size"]; V = s.m.V; s.pad, s.side = {}, {}
        for i, n in enumerate(NAMES):
            for k, q, th in (("tip", G[n].L - 7.5, 270), ("mid", 0.5 * (G[n].J[1] + G[n].J[2]), 270), ("root", G[n].f["web"] + 8 if n != "thumb" else 45, 270), ("edge", G[n].J[1] + 12, 0), ("ulnar", G[n].L - 9, 200), ("radial", G[n].L - 9, 340)): s.pad[n, k] = G[n].on(q, rad(th)), np.eye(16)[1 + 3 * i + {"tip": 2, "mid": 1, "root": 0, "edge": 1, "ulnar": 2, "radial": 2}[k]]
        for k, x, z in (("heel", 26, 34), ("heel2", -26, 28), ("ball", 22, 78), ("ball2", -20, 74), ("hollow", 0, 50)): s.pad["palm", k] = H.palm(A([(x - H.MID(z)) / H.HALF(z)]), A([-1]), A([float(z)]))[0], np.eye(16)[0]
    def split(s, x): b = x[:10].reshape(5, 2); return {n: (b[i, 0], b[i, 1], b[i, 1] * (0.62 if n != "thumb" else 0.9)) for i, n in enumerate(NAMES)}, dict(zip(NAMES, x[10:14])), x[14:17], x[17:20], x[20:23]
    def solve(s, sdf, touch, rest, turn, at, near=(), stiff=1.0, free=1.0, seeds=1):
        """touch: [(digit, part, gap mm, weight)]; near: [(digit, part, place on the thing, weight)]. rest: bends to stay close to."""
        P0 = np.vstack([s.m.V] + [p for p, _ in s.pad.values()]); W0 = np.vstack([s.W] + [w for _, w in s.pad.values()]); n0 = len(s.m.V); key = {k: n0 + i for i, k in enumerate(s.pad)}; use = P0[:, 2] > -20; use[n0:] = False
        x0 = np.concatenate([A([rest[n][:2] for n in NAMES], float).ravel(), np.zeros(4), A(rest.get("root", (0, 0, 0)), float), A(turn, float), A(at, float)]); lo = np.concatenate([np.tile([-12, 0], 5), [-10, -6, -8, -14], [-45, -50, -30], x0[17:20] - 40 * free, x0[20:23] - 30 * free]); hi = np.concatenate([np.tile([88, 105], 5), [14, 6, 8, 12], [35, 40, 75], x0[17:20] + 40 * free, x0[20:23] + 30 * free]); lo[8:10], hi[8:10] = (-12, -8), (50, 75); sc = np.concatenate([np.full(10, 26.0), np.full(4, 6.0), np.full(3, 22.0), np.full(3, 18.0), np.full(3, 14.0)])
        def cost(x, full=False):
            b, sp, th, tu, pl = s.split(x); P = H.pose(P0, W0, b, sp, th) * s.S; R = about((1, 0, 0), rad(tu[0])) @ about((0, 1, 0), rad(tu[1])) @ about((0, 0, 1), rad(tu[2])); L = (P - pl) @ R; d = sdf(L); c = 40.0 * (np.minimum(d[use] - 0.0, 0) ** 2).sum() / 10
            for n, k, g, w in touch: c += w * (d[key[n, k]] - g) ** 2
            for n, k, p, w in near: c += w * ((L[key[n, k]] - p) ** 2).sum() * 0.05
            c += stiff * (((x - x0) / sc) ** 2).sum() * 2; return (c, P, R, pl, d) if full else c
        r = min((minimize(cost, np.clip(x0 + np.random.default_rng(k).normal(0, 0.15, 23) * sc * (k > 0), lo, hi), method="L-BFGS-B", bounds=list(zip(lo, hi)), options=dict(maxiter=260, maxfun=20000)) for k in range(seeds)), key=lambda q: q.fun); c, P, R, pl, d = cost(r.x, True); b, sp, th, tu, _ = s.split(r.x)
        print("  cost", round(r.fun, 1), "deepest", round(float(d[use].min()), 2), "touch", [(n, k, round(float(d[key[n, k]]), 1)) for n, k, *_ in touch]); return dict(bend={n: [float(q) for q in v] for n, v in b.items()}, spread={k: float(v) for k, v in sp.items()}, thumb=[float(q) for q in th], R=R.tolist(), at=[float(q) for q in pl])


PHONE = (35.8, 73.4, 3.9)                      # half sizes: across, along, thick. Its face looks along +z, its top is +y
KEY = (12.0, 11.0, 1.2)
def key(P): return np.minimum(np.maximum(np.hypot(P[:, 0], P[:, 1]) - 12.5, np.abs(P[:, 2]) - 1.2), box(P - A([0, 28, 0]), (3.5, 20, 1.1), 0.8))
def wheel(P): return ring(P, 187.0, 14.2)


def everything(who):
    t = Try(who); o = {}
    # the phone lies along the fingers' roots, its face up out of the palm (-y); its top leans towards the index finger
    ph = lambda P: box(P, PHONE, 3.6); print("phone, to use"); o["phone"] = t.solve(ph, [("index", "tip", 0, 1), ("middle", "tip", 0, 3), ("ring", "tip", 0, 3), ("little", "tip", 0, 2), ("palm", "heel", 1.0, 1), ("thumb", "tip", 0, 3), ("middle", "root", 0.5, 1), ("index", "root", 0.5, 1)],
        dict(index=(22, 32), middle=(30, 48), ring=(36, 52), little=(38, 50), thumb=(0, 8), root=(8, -6, 25)), (90, -28, 0), (2, -30, 74), near=[("thumb", "tip", A([15, 4, 4.2]), 5.0), ("palm", "heel", A([31, -52, -5]), 3.0), ("middle", "tip", A([-37.5, 8, 1.0]), 3.5), ("ring", "tip", A([-37.5, -13, 1.0]), 3.5), ("little", "tip", A([-37.5, -34, 1.0]), 3), ("index", "tip", A([-38.5, 33, 0.5]), 3.5)], seeds=3)
    print("phone, at the ear"); o["ear"] = t.solve(ph, [("index", "tip", 0, 2), ("middle", "tip", 0, 3), ("ring", "tip", 0, 3), ("little", "tip", 0, 2), ("thumb", "tip", 0, 3), ("palm", "heel", 6, 0.4)],
        dict(index=(28, 38), middle=(34, 48), ring=(38, 52), little=(40, 50), thumb=(8, 14), root=(0, -10, 30)), (90, -14, 0), (2, -34, 78), near=[("thumb", "tip", A([36.5, 14, 0]), 2), ("index", "tip", A([-34, 40, -2]), 1.5), ("middle", "tip", A([-37, 16, 0]), 2.0), ("ring", "tip", A([-37, -6, 0]), 2.0), ("little", "tip", A([-37, -28, 0]), 1.5)], seeds=3)
    print("key"); o["key"] = t.solve(key, [("thumb", "tip", 0, 4), ("index", "edge", 0, 4)], dict(index=(48, 62), middle=(58, 70), ring=(62, 72), little=(64, 70), thumb=(12, 24), root=(-12, -26, 34)), (0, 0, -90), (52, -40, 78), near=[("thumb", "tip", A([0, 0, 1.2]), 1.5), ("index", "edge", A([0, 0, -1.2]), 1.5)], seeds=4, free=1.6)
    print("wheel"); o["wheel"] = t.solve(wheel, [("index", "tip", 0, 1), ("middle", "tip", 0, 2), ("ring", "tip", 0, 2), ("little", "tip", 0, 2), ("index", "mid", 0, 2), ("middle", "mid", 0, 2), ("ring", "mid", 0, 2), ("little", "mid", 0, 1.5), ("palm", "ball", 0, 3), ("palm", "ball2", 0.5, 2), ("thumb", "tip", 0, 1.5)],
        dict(index=(52, 62), middle=(58, 66), ring=(60, 66), little=(58, 62), thumb=(6, 16), root=(-14, -34, 30)), (0, 0, 0), (0, -31 - 187, 80), seeds=3, free=1.2)
    return o


def save(who):
    """Everything Blender needs, already bent: it has no scipy."""
    import sleeve as Sl
    H.use(who); d = np.load(H.OUT / f"hand_{who}.npz"); g = json.load(open(H.OUT / f"grip_{who}.json")); sz = H.ME["size"]; o = dict(F=d["F"], UV=d["UV"], FT=d["FT"], NF=d["NF"], NT=d["NT"], size=sz)
    g["rest"] = dict(bend=H.REST, spread={}, thumb=(0, 0, 0))
    for k, q in g.items(): b = {n: tuple(v) for n, v in q["bend"].items()}; o["V_" + k] = H.pose(d["V"], d["W"], b, q["spread"], q["thumb"]) * sz; o["N_" + k] = H.pose(d["NV"], d["NW"], b, q["spread"], q["thumb"]) * sz
    for k, (v, f, uv) in Sl.make(3, wide=0.93).items(): o["sV_" + k] = v; o["sF_" + k] = f; o["sU_" + k] = np.zeros((len(v), 2)) if uv is None else uv
    np.savez(H.OUT / f"fp_{who}.npz", **o)


if __name__ == "__main__":
    who = (sys.argv[1:] or ["jules"])[0]
    if "save" not in sys.argv: json.dump(everything(who), open(H.OUT / f"grip_{who}.json", "w"), indent=1)
    save(who)
