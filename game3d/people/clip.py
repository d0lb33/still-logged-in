"""Sam moving. people/clip.py NAME -> works out every frame, checks it, and writes them where clip_shot.py can draw them. Weights are given at moments and eased between."""
import sys, os
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); from hair import OUT
DIR = Path(os.environ.get("FRAMES", str(OUT / "clip"))); B = lambda n, v: {n + "_L": v, n + "_R": v}
REST = {}
M = dict(jawOpen=.03, **B("mouthPress", .7), mouthRollLower=.35, mouthRollUpper=.35)
AH = dict(jawOpen=.32, **B("mouthLowerDown", .25), **B("mouthUpperUp", .15)); F_ = dict(jawOpen=.07, mouthRollLower=.50, **B("mouthUpperUp", .30)); OO = dict(jawOpen=.06, mouthPucker=.85, mouthFunnel=.15); TH = dict(jawOpen=.13, tongueOut=1, **B("mouthUpperUp", .15), **B("mouthLowerDown", .2)); SHUT = B("eyeBlink", 1.0); UP = dict(**B("browInnerUp", .75), **B("browOuterUp", .6), **B("eyeWide", .25))
KEYS = [(0, REST), (.20, REST), (.36, M), (.44, M), (.62, AH), (.78, AH), (.94, F_), (1.04, F_), (1.24, OO), (1.38, OO), (1.56, TH), (1.66, TH), (1.90, REST), (1.98, REST), (2.08, SHUT), (2.12, SHUT), (2.32, REST), (2.36, REST), (2.62, UP), (2.74, UP), (3.0, REST)]


def at(t, keys=KEYS):
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b: s = np.clip((t - a) / (b - a), 0, 1); s = s * s * (3 - 2 * s); return {n: float((1 - s) * p.get(n, 0) + s * q.get(n, 0)) for n in set(p) | set(q)}
    return dict(keys[-1][1])


def frame(a):
    import cast; name, i, t = a; o = cast.make(name, at(t), False); np.savez(DIR / f"{i:03d}.npz", **{k: v for k, v in o.items() if k not in ("s_hair", "uv", "uv2", "tee_V", "g_wire_V") and not k.startswith("g_") and "_F" not in k}); return i


def check(name, n):
    """How far the lips pass through each other, and how sharply anything moves."""
    k = np.load(OUT / f"{name}_kit.npz"); V, E, names, F = k["V"], k["E"], list(k["names"]), k["F"]; jaw = E[names.index("jawOpen")][:, 2]; face = np.unique(F[:9230]); q = V[face]; lip = face[(np.abs(q[:, 0]) < 24) & (q[:, 2] < -66) & (q[:, 2] > -80) & (q[:, 1] > 6)]; up, lo = lip[jaw[lip] > -4], lip[jaw[lip] < -14]; P, worst = [], []
    for i in range(n): w = at(i / 30); X = V + sum((v * E[names.index(m)] for m, v in w.items()), np.zeros_like(V)); P.append(X[face]); worst.append(min(X[up][np.abs(X[up][:, 0] - x) < 2][:, 2].min() - X[lo][np.abs(X[lo][:, 0] - x) < 2][:, 2].max() for x in (-12, -6, 0, 6, 12)))
    P = np.array(P); v = np.linalg.norm(np.diff(P, axis=0), axis=2).max(1); a = np.linalg.norm(np.diff(P, 2, axis=0), axis=2).max(1); print("fastest", v.max().round(2), "mm a frame at", int(v.argmax()), "; sharpest change", a.max().round(2), "at", int(a.argmax())); print("lips overlap by frame, mm", (-np.array(worst)).round(1).tolist())


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    name = (sys.argv[1:] or ["sam"])[0]; n = 91; DIR.mkdir(parents=True, exist_ok=True); check(name, n)
    if "CHECK" not in os.environ:
        with ProcessPoolExecutor(8) as e: print(len(list(e.map(frame, [(name, i, i / 30) for i in range(n)]))), "frames")
