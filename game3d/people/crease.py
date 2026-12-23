"""The folds a face makes when it moves, kept apart from the skin so each can come up with its shape. people/crease.py NAME -> art/people/NAME_crease_{brow,frown,eye,mouth}.png, 16 bit, 2048, height in mm + 0.5 like the skin's own height map.
brow: browInnerUp, browOuterUp. frown: browDown. eye: cheekSquint, eyeSquint, a hard blink. mouth: smile, cheekSquint."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); from head import A, ease, smooth_line; from skin import ART, OUT, PEOPLE, Field, described, fill, raster
WHERE = dict(brow=("browInnerUp", "browOuterUp"), frown=("browDown",), eye=("cheekSquint", "eyeSquint", "eyeBlink"), mouth=("mouthSmile", "cheekSquint"))


def make(name, size=2048):
    from scipy.ndimage import gaussian_filter1d; from scipy.spatial import cKDTree
    d = np.load(OUT / f"{name}_head.npz"); at, i = raster(d["FT"], d["UV"], d["VU"], size, size); on = i >= 0; S = Field(at, on); x, f, z = np.abs(at[:, 0]), at[:, 1], at[:, 2]; VU = d["VU"][np.unique(d["FT"])]; tree = cKDTree(VU); rng = np.random.default_rng(PEOPLE[name]["seed"] + 70); deep = 0.7 + 0.8 * PEOPLE[name]["age"]; deep *= 1 + 0.35 * float(described(name)("shape.age", 0.0))
    def paint(lines):
        """A fold: a soft valley with a finer crack at the bottom, and the skin on both sides pushed up."""
        L, a, w = [], [], []
        for P, amp, wide, both, wob in lines:
            for q in ((1, -1) if both else (1,)):
                k = smooth_line(A(P, float) + rng.normal(0, wob, (len(P), 3)) * [0.4, 0.2, 1], 40) * A([q, 1, 1]); k = gaussian_filter1d(VU[tree.query(k)[1]], 1.6, axis=0, mode="nearest"); g = amp * rng.uniform(0.75, 1.2) * deep; L.append(k); a.append(g); w.append(wide)
        ridge = S.strokes(L, [-0.55 * q for q in a], [q * 2.9 for q in w]); valley = S.strokes(L, a, w); crack = S.strokes(L, [0.30 * q for q in a], [q * 0.40 for q in w]); return (ridge + valley + crack) * (0.85 + 0.3 * S.noise(0.12, 9, 2))
    top = lambda q, zz: (q, 11 - (q / 17.5) ** 2 * 1.45, zz + 2.6 * np.cos(q / 14.0) - 1.6)
    out = dict(brow=[([top(q, zz) for q in np.linspace(a + rng.uniform(-4, 4), b + rng.uniform(-4, 4), 9)], am, 1.0, False, 0.6) for zz, am, parts in ((27, -0.20, ((-40, -8), (6, 42))), (34, -0.34, ((-46, 12), (-2, 47))), (42, -0.36, ((-46, 45),)), (50, -0.28, ((-40, 8), (-4, 43))), (58, -0.14, ((-28, 30),))) for a, b in parts],
        frown=[([(5.8, 13, 9), (6.0, 13.4, 16), (7.0, 13, 23), (9.0, 12, 30)], -0.36, 1.5, True, 0.4), ([(10.5, 11, 14), (12.0, 11, 20), (14.5, 10.5, 26)], -0.16, 1.3, True, 0.4), ([(-7, 11, 4.5), (0, 13, 5.6), (7, 11, 4.5)], -0.26, 0.9, False, 0.3), ([(-5, 13, 0.6), (0, 14, 1.4), (5, 13, 0.6)], -0.14, 0.7, False, 0.2)],
        eye=[([(47.8 + 15 * t * np.cos(u), -9.5 - 13 * t, 0.4 + 15 * t * np.sin(u) - 2.2 * t * t) for t in np.linspace(0, 1, 7)], am, 0.75, True, 0.3) for u, am in ((np.radians(-38), -0.20), (np.radians(-20), -0.30), (np.radians(-2), -0.34), (np.radians(16), -0.28), (np.radians(34), -0.16))] + [([(17.5 + k, -2.2, -7.5 - k * 2.3), (25, 0.5, -11.2 - k * 2.2), (33, 0.6, -11.4 - k * 2.4), (43, -3.4, -7.8 - k * 2.6)], am, 0.7, True, 0.2) for k, am in ((0, -0.26), (1, -0.22), (2, -0.12))] + [([(8.5, 8, 1.5 - k * 3.4), (11, 4.5, -0.5 - k * 3.6), (13, 1.8, -3.5 - k * 3.6)], -0.16, 0.6, True, 0.2) for k in range(3)],
        mouth=[([(18.4, 7, -37), (24, 8, -46), (28.5, 4.5, -56), (32, 0, -66)], -0.42, 1.6, True, 0.3), ([(35.5, -3, -56), (37.5, -5, -64), (37, -6, -72)], -0.20, 1.2, True, 0.3), ([(26, 5, -26), (34, 3, -28.5), (43, -3, -26)], -0.16, 1.4, True, 0.4)])
    m = on.reshape(size, size)
    for k, L in out.items(): h = paint(L); print(k, h.min().round(2), h.max().round(2)); Image.fromarray((np.clip(fill(h.reshape(size, size), m) + 0.5, 0, 1) * 65535).astype(np.uint16)).save(ART / f"{name}_crease_{k}.png", compress_level=3)


def weights(w):
    """How far each set of folds comes up for a set of shapes."""
    g = lambda n: 0.5 * (w.get(n + "_L", 0.0) + w.get(n + "_R", 0.0)); c = lambda v: float(min(1.0, max(0.0, v))); return dict(brow=c(0.8 * g("browInnerUp") + 0.5 * g("browOuterUp")), frown=c(g("browDown") + 0.35 * g("browInnerUp")), eye=c(0.8 * g("cheekSquint") + 0.6 * g("eyeSquint") + 0.25 * g("eyeBlink") + 0.5 * g("mouthSmile")), mouth=c(g("mouthSmile") + 0.4 * g("cheekSquint") + 0.3 * g("mouthFrown") + 0.3 * g("mouthStretch")))


if __name__ == "__main__": make(sys.argv[1])
