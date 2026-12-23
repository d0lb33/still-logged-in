"""How his jacket folds when his arms move: from the clothes as they lie in "seat a" (coarse_seat_a.npz) the arms go slowly into another position of ACTS (_sam_rig.py), and the cloth goes with them.
  /opt/miniconda3/bin/python3 things/_sam_follow.py talk high ...   -> build/wardrobe/coarse_seat_NAME.npz: as coarse_seat_a, and jacket_0 (where the same cloth lay before the arms moved)"""
import sys, time
import numpy as np
from scipy.spatial import cKDTree
import _sam_drape as D
import _sam_rig as S
from _sam_rig import ramp
f4 = D.f4


def follow(way, move=90, settle=50):
    t0 = time.time(); d = dict(np.load(S.WORK / "coarse_seat_a.npz")); man = D.Man(); part = man.part; a, b = S.place("seat a"), S.place("seat " + way); say = lambda *q: print(way, *q, f"{time.time() - t0:.0f}s", flush=True)
    path = [a] * 25 + [S.glide(a, b, float(S.ease(k))) for k in np.linspace(0, 1, move + 1)[1:]]; path += [path[-1]] * settle; first = man.at(path[0])
    say("glide begins", round(float(np.abs(first - d["body"]).max() * 1000), 2), "mm from the body it lay on")
    h = float(d["jacket_h"]); c = D.K.Cut("jacket", h); X = d["jacket_x"].astype(float); o = D.make("jacket", h, (c, X)); c = o.cut; assert o.n == len(X); o.x[:] = f4(X)
    hs = dict(trunk=D.Hull(first, part["bare"], thick=0.0036, mu=0.25, stick=26.0)); hs.update({"hand" + n: D.Hull(first, part["hand" + n], thick=0.0035, mu=0.3) for n in "LR"}); hs.update({"arm" + n: D.Hull(first, part["arm" + n], thick=0.0036, mu=0.15, stick=26.0) for n in "LR"})
    hs["shirt"] = D.Hull(d["shirt_x"], D.K.Cut("shirt", float(d["shirt_h"])).T, thick=0.0030, mu=0.30, stick=26.0); hs["trousers"] = D.Hull(d["trousers_x"], D.K.Cut("trousers", float(d["trousers_h"])).T, thick=0.0030, mu=0.30); hs["seat"] = D.Hull(d["seat1"], d["seatT"], thick=0.0028, mu=0.55); hs["neck"] = D.Hull(*D.neck_skin("seat a"), thick=0.0030, mu=0.1, edge=0.004); hs["belt"] = D.Hull(d["belt_x"], d["belt_T"][:, ::-1], thick=0.0016, mu=0.05, edge=0.003)
    names = list(hs); bit = lambda *n: sum(1 << names.index(x) for x in n); m = np.zeros(o.n, np.uint32); at = lambda *p: np.unique(c.weld[c.of(*p)])
    for p in c.names: m[at(p)] |= bit("trunk", "neck", "shirt", "trousers", "seat") | (bit("belt") if p in ("frontL", "frontR", "back") else 0)
    for n in "LR": m[at("sleeve" + n, "cuff" + n)] = bit("arm" + n, "shirt", "trousers", "seat")
    k = c.of("frontL", "frontR", "back") & (np.abs(c.uv[:, 0]) > 0.17) & (c.uv[:, 1] < -0.52); m[np.unique(c.weld[k])] &= ~np.uint32(bit("belt")); o.meets = m; o.cling = f4(c.sew(np.c_[np.where(c.of("collar"), 0.1, np.where(c.of("cuffL", "cuffR"), 0.4, 0.5))])[:, 0])
    cuff = {n: at("cuff" + n) for n in "LR"}
    for n in "LR": o.hold[cuff[n]] = 1.0; o.meets[cuff[n]] = 0; o.fatk[cuff[n]] = -1
    def rides(n, p):                                        # the cuff goes with the end of the forearm
        i = "turn" + n; R0, r, j0 = S.bones(*path[0])[i]; R1, _, j1 = S.bones(*p)[i]; return f4((o0[cuff[n]] - j0) @ (R1 @ R0.T).T + j1)
    o0 = X.copy(); o.damp, o.vmax, o.push, o.selfhit = 10, 1.6, 0.0006, 1; last = first; o.h0, o.h1 = o.x.copy(), o.x.copy(); lie = None
    # what the bones would do with it carries it along, so that it is not dragged by rubbing alone
    W = D.goes_with(o, man, first)
    # the body of the jacket stays as it lay, under the belt and on the lap; only the cloth round the armholes gives
    sl = np.zeros(o.n, bool); sl[at("sleeveL", "sleeveR", "cuffL", "cuffR")] = True; bd = np.zeros(o.n, bool); bd[at("frontL", "frontR", "back", "collar")] = True; hole = np.where(sl & bd)[0]; far = cKDTree(X[hole]).query(X)[0]; stay = np.where(bd & ~sl, ramp(far, 0.05, 0.19), 0); k = stay > 0.01; o.hold[k] = 0.35 * stay[k] / 90; say("armhole points", len(hole), "held points", int(k.sum()))
    for i, p in enumerate(path):
        now = man.at(p) if i == 0 or p is not path[i - 1] else last
        for n in ("trunk", "handL", "handR", "armL", "armR"): hs[n].move(last, now)
        o.h0 = o.h1.copy()
        for n in "LR": o.h1[cuff[n]] = rides(n, p)
        o.h1[k] = f4(X[k] + D.carry(X[k], W[k], path[0], p))
        o.drift[:] = f4(D.carry(o.x.astype(float), W, path[i - 1], p)) if i and p is not path[i - 1] else 0
        o.step(list(hs.values()), 1, sub=90, fresh=15); last = now
        if i == 24: lie = o.x.copy()
    x = o.x.astype(float); d.update(jacket_x=o.x.copy(), jacket_0=lie, body=last); np.savez(S.WORK / f"coarse_seat_{way}.npz", **d)
    say("body of the jacket off its place, mm", np.round(np.percentile(np.linalg.norm(x[k] - o.h1[k], axis=1) * 1000, [50, 99]), 1))
    say("threads", o.strain(), "before", np.round(np.percentile(np.linalg.norm(lie - X, axis=1) * 1000, [50, 99]), 1), "mm of settling")
    for n in "LR":                                          # is the sleeve still on the arm?
        s = at("sleeve" + n); v = np.unique(part["arm" + n]); r0, r1 = (cKDTree(q[v]).query(y[s])[0] * 1000 for q, y in ((first, lie), (last, x))); q = hs["arm" + n].near(x[s], 0.05); inside = float(((q[0] >= 0) & (q[2] < 0)).mean() * 100)
        say("sleeve", n, "mm off the arm, middle and most: lap", r0.round(1)[r0.argsort()[[len(s) // 2, -1]]], "now", r1.round(1)[r1.argsort()[[len(s) // 2, -1]]], "in the skin %.2f %%" % inside)
    [q.free() for q in hs.values()]


if __name__ == "__main__":
    for w in sys.argv[1:]: follow(w)
