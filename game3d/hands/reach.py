"""The thumb over the whole glass. hands/reach.py WHO [side] -> build/hands/reach_WHO.npy, reach_WHO_side.npy. Only for the player's hands. The far places need more than the thumb: the phone slides a few millimetres in the hand and the fingers give way, as people do it.
table(who) -> [height 2 (9 mm over the glass, touching), y 6, x 5, 28]: the 22 joints, then how the phone has turned (a turn vector, radians) and moved (mm) in the hand against the plain grip."""
import sys, io, contextlib
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from grip import *
from scipy.ndimage import gaussian_filter
from scipy.spatial.transform import Rotation as Q
XS = np.linspace(-26, 26, 5); YS = np.linspace(-52, 40, 6); GAP = (9.0, 0.0)
SPAN = 28
WIDE = np.linspace(-62, -4, 6)         # held sideways each thumb has the half next to it


def one(a):
    who, h, j, i, from_, hold = a; g = Grip(who); q = json.load(open(OUT / f"grip_{who}.json"))[hold]; ys, palm = (YS, "palm:24,34") if hold == "phone" else (WIDE, "palm:28,60"); R0, p0 = A(q["R"]), A(q["at"]); x0 = A([*[v for d in DIG[1:] for v in q["fingers"][d]], *q["fingers"]["thumb"], q["cup"]], float)
    names = ["index.tip", "middle.tip", "ring.tip", "little.tip"]; m = [g.mark(n) for n in names]; L0 = (g.place(x0, A(m))[0] - p0) @ R0; aim = (XS[i], ys[j], PHONE[2] + GAP[h] - (0.9 if h else 0.0)); f, cup = g.fingers(x0 if from_ is None else from_[:22]); R1, p1 = (R0, p0) if from_ is None else (Q.from_rotvec(from_[22:25]).as_matrix() @ R0, p0 + from_[25:])
    with contextlib.redirect_stdout(io.StringIO()): r = g.solve("phone", dict(f, cup=cup), R1, p1, touch=[(n, -0.5 if hold == "phone" else max(-0.6, float(SDF["phone"](A([l]))[0])), 1.2) for n, l in zip(names, L0)] + [(palm, -0.8, 0.6)], near=[("thumb.tip", aim, 14.0)] + [(n, tuple(l), 0.35 if hold == "phone" else 0.9) for n, l in zip(names, L0)], free=((0.30, 0.55) if hold == "phone" else (0.13, 0.5)) if from_ is None else ((0.12, 0.25) if hold == "phone" else (0.05, 0.2)), stiff=0.7 if from_ is None else 1.3 if hold == "phone" else 2.0, seeds=1)
    x = A([*[v for d in DIG[1:] for v in r["fingers"][d]], *r["fingers"]["thumb"], r["cup"]]); R, p = A(r["R"]), A(r["at"]); tip = (g.place(x, A([g.mark("thumb.tip")]))[0][0] - p) @ R
    return np.r_[x, Q.from_matrix(R @ R0.T).as_rotvec(), p - p0], float(np.linalg.norm(tip - aim))


def table(who, hold="phone"):
    ny, nx = len(YS), len(XS); cells = [(j, i) for j in range(ny) for i in range(nx)]; o = np.zeros((2, ny, nx, SPAN)); miss = np.zeros((2, ny, nx)); soft = lambda t: gaussian_filter(t, (0.8, 0.8, 0), mode="nearest")
    with Pool(8) as P:
        def go(h, start):
            for (j, i), (v, e) in zip(cells, P.map(one, [(who, h, j, i, None if start is None else start[j, i], hold) for j, i in cells], chunksize=1)): o[h, j, i] = v; miss[h, j, i] = e
        go(1, None)
        for _ in range(2 if hold == "phone" else 4): go(1, soft(o[1]))                                       # neighbours agree, so that a drag does not jerk
        go(0, o[1])
    step = lambda a: max(np.abs(np.diff(a, axis=0)).max(), np.abs(np.diff(a, axis=1)).max()); print("misses by, mm, touching (rows from the bottom)\n", miss[1].round(1), "\nover it\n", miss[0].round(1), "\nphone moved, mm\n", np.linalg.norm(o[1][..., 25:], axis=-1).round(1), "\nturned, degrees\n", np.degrees(np.linalg.norm(o[1][..., 22:25], axis=-1)).round(1), "\nbiggest step between neighbours: joints", step(o[1][..., :22]).round(), "degrees, phone", step(o[1][..., 25:]).round(1), "mm"); return o


if __name__ == "__main__": w, hold = asked(), (sys.argv[2:] or ["phone"])[0]; np.save(OUT / (f"reach_{w}.npy" if hold == "phone" else f"reach_{w}_{hold}.npy"), table(w, hold).astype(np.float32))
