"""Hands for a picture. hands/still.py WHO OUT what,what : rest (two hands, back and palm) or grips from grip.py -> build/hands/OUT.npz"""
import json, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); from flesh import *; from grip import Grip; import sleeve
REST = dict(index=(16, 24, 12, 3), middle=(20, 28, 14, 0), ring=(24, 30, 16, -4), little=(27, 28, 14, -9), thumb=(2, 6, 4, 14, 14))


TX = lambda d: about((1, 0, 0), rad(d)); TZ = lambda d: about((0, 0, 1), rad(d))
PHONE_R = TX(-14) @ TZ(-4) @ np.stack([A([1, 0, 0]), A([0, 0, 1]), A([0, -1, 0])], 1).astype(float); PHONE_AT = A([0.015, 0.338, -0.080])
def by(R, at, elbow): return lambda Rg, pg: (R @ Rg.T, at - R @ Rg.T @ pg * 0.001, A(elbow))
EYE = dict(phone=by(PHONE_R, PHONE_AT, (0.27, 0.10, -0.40)))


def crease(f, ang):
    b = np.zeros(len(f.V))
    for j in range(19): b += f.W[:, j] * np.clip(ang[j] / 75, 0, 1)
    for j in range(19):                                                           # the skin over a joint shows that joint's bend, not the bone's
        if ang[j] > 0 or j >= 5: q = (f.V - f.J[j]) @ f.R[j]; k = np.exp(-(q[:, 2] / 9) ** 2) * (f.W[:, j] + f.W[:, PARENT[j]] > 0.6); b = b * (1 - k) + np.clip(ang[j] / 75, 0, 1) * k
    return b


def to_arm(f, S, part):
    """The sleeve's parts along the forearm, in rest space, made to measure: the knitted cuff holds the wrist, the coat hangs clear of it."""
    q = (f.V[f.V[:, 2] < 25] - f.J[1]) @ f.R[0]; q = q[(q[:, 2] < 8)]; a = np.arctan2(q[:, 1], q[:, 0]); n = 48; k = ((a / (2 * np.pi)) % 1 * n).astype(int); z = np.clip((-q[:, 2] / 5).astype(int), 0, 36); g = np.zeros((37, n)); np.maximum.at(g, (z, k), np.hypot(q[:, 0], q[:, 1])); from scipy.ndimage import gaussian_filter, map_coordinates
    for i in range(37):                                                           # the arm ends before the sleeve does
        r = g[i]; ok = r > 0; g[i] = np.interp(np.arange(n), np.where(ok)[0], r[ok], period=n) if ok.sum() > 8 else g[i - 1]
    g = gaussian_filter(g, (1.2, 1.2), mode=("nearest", "wrap")); r = np.hypot(S[:, 0], S[:, 1]); a = (np.arctan2(S[:, 1], S[:, 0]) / (2 * np.pi)) % 1 * n - 0.5; arm = map_coordinates(np.hstack([g, g[:, :1]]), [np.clip(-S[:, 2] / 5 - 0.5, 0, 36), a % n], order=1, mode="nearest")
    if part == "knit": nominal = 1 / np.hypot(np.cos(np.arctan2(S[:, 1], S[:, 0])) / 27.2, np.sin(np.arctan2(S[:, 1], S[:, 0])) / 20.5); new = arm + 0.9 + (r - nominal - 2.6).clip(-0.4, 3)
    else: lo = arm + 5.0; new = lo + np.logaddexp(0, (r - lo) / 2.0) * 2.0
    S = S.copy(); S[:, :2] *= (new / r)[:, None]; return S @ f.R[0].T + f.J[1]


if __name__ == "__main__":
    who, out, what = asked(), sys.argv[2], sys.argv[3].split(","); f = Flesh(who); o = dict(names=what, WHO=who, J=f.J, R0=f.R[0])
    for n in what:
        if n == "rest": T, ang = Bends(f.J, f.R, f.tip)(REST, 5); V = f.solve(T, ang=ang)
        else: q = json.load(open(OUT / f"grip_{who}.json"))[n]; w = reach(f.R[0], *EYE[n](A(q['R']), A(q['at']))) if n in EYE else (0, 0, 0); V, T, ang = f.hold(n, q, wrist=w); o['arm_' + n] = f.M[0]; o["R_" + n], o["at_" + n] = A(q["R"]), A(q["at"])
        o["WHO_" + n] = who; o["V_" + n], o["bend_" + n] = V, crease(f, ang)
    for k, (v, F, uv) in sleeve.make(3, wide=PEOPLE[who]["sleeve"]).items(): o["sV_" + k], o["sF_" + k], o["sU_" + k] = to_arm(f, v, k), F, np.zeros((len(v), 2)) if uv is None else uv
    np.savez(OUT / f"{out}.npz", **o)
