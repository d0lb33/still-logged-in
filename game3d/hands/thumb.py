"""Where the thumb must bend to touch any place on the glass, while the rest of the hand holds the phone still. touch() finds one; the engine gets a table of them."""
import sys
from pathlib import Path
from scipy.optimize import least_squares
sys.path.insert(0, str(Path(__file__).parent)); from grip import *
XS = np.linspace(-26, 26, 5); YS = np.linspace(-52, 40, 6)          # mm from the middle of the glass


def touch(g, q, at, gap, start=None):
    """at: (x, y) on the glass in mm; gap: how far above it. Returns all the fingers, the thumb moved. The knuckle and end joints share the work the way a thumb does."""
    R, p = A(q["R"]), A(q["at"]); m = g.mark("thumb.tip"); idx = np.r_[m, np.where(g.own[:, 0] & (np.arange(len(g.V)) % 23 == 0))[0]]; aim = A([at[0], at[1], PHONE[2] + gap - (0.9 if gap <= 0 else 0)]); x0 = A(q["fingers"]["thumb"], float) if start is None else A(start, float); lo, hi = A(g.LO["thumb"], float) - 14, A(g.HI["thumb"], float) + 6
    def res(x):
        f = dict(q["fingers"]); f["thumb"] = x; T, _ = g.B(f, q["cup"]); M, t = world(g.J, T); L = (skin(g.V[idx], g.W[idx], M, t) - p) @ R; d = SDF["phone"](L); return np.r_[(L[0] - aim) * A([1.0, 1.0, 1.6]), np.minimum(d[1:] + 1.3, 0) * 0.5, (x - x0) / A([30, 30, 30, 34, 34.0]) * 0.8, (x[4] - 0.7 * x[3]) / 60]
    r = least_squares(res, np.clip(x0, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), x_scale=[12, 12, 12, 16, 16.0]); f = dict(q["fingers"]); f["thumb"] = r.x.tolist(); g.miss = float(np.linalg.norm(res(r.x)[:2])); return f


def table(g, q):
    o = np.zeros((2, len(YS), len(XS), 5)); miss = np.zeros((len(YS), len(XS)))
    for h, gap in enumerate((9.0, 0.0)):
        for j in np.argsort(np.abs(YS)):
            for i in range(len(XS))[::-1]: f = touch(g, q, (XS[i], YS[j]), gap); o[h, j, i] = f["thumb"]; miss[j, i] = max(miss[j, i], g.miss)
    print("thumb misses by, mm (rows from the bottom)\n", miss.round(1)); return o


if __name__ == "__main__": g = Grip("jules"); q = json.load(open(OUT / "grip_jules.json"))["phone"]; t = table(g, q); print(t[1].round().astype(int).tolist())
