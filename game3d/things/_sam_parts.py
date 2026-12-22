"""Sam's head and hands for the stand-in: our own head and hand from people/, re-shaped into an invented face, with beard and curls grown on it.
  /opt/miniconda3/bin/python3 things/_sam_parts.py        reads build/people, writes art/sam_standin_parts.npz (once; the stand-in then no longer needs people/)
Metres. Head: 0 between the pupils, faces -Y, x = his left. Hands: millimetres/1000 in the hand's own frame (thumb, back, fingers)."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "people"))
sys.dont_write_bytecode = True
rng = np.random.default_rng(29)


def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def ramp(x, a, b): return ease((x - a) / (b - a))
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def bell(x, c, w): return np.exp(-((x - c) / w) ** 2)


def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); o = np.zeros_like(V)
    for k in range(4): np.add.at(o, F[:, k], n)
    return unit(o)


def used(V, F, *more):
    i, j = np.unique(F, return_inverse=True)
    return (V[i], j.reshape(F.shape), *(m[i] for m in more))


def cells(P, size, jitter=1.0):
    """0 at the edge between grains, 1 in the middle of one."""
    lo, hi = P.min(0) - size * 2, P.max(0) + size * 2
    n = int(np.prod((hi - lo) / size) * 1.0)
    c = rng.uniform(lo, hi, (min(n, 900000), 3)); d, _ = cKDTree(c).query(P, k=2, workers=8)
    return np.clip((d[:, 1] - d[:, 0]) / size * 1.6, 0, 1), np.sqrt(np.clip(1 - (d[:, 0] / size) ** 2, 0, 1))


def smooth_noise(P, size, seed):
    r = np.random.default_rng(seed); o = np.zeros(len(P))
    for k in range(14): d = unit(r.normal(size=3)); o += np.sin(P @ d * (2 * np.pi / size) * r.uniform(0.6, 1.7) + r.uniform(0, 7))
    return o / 3.2


# ---------------------------------------------------------------- the head
d = np.load(ROOT / "build/people/clay.npz")
V, F = used(d["V"], d["F"].astype(int))
x, f, z = V[:, 0] * 1000, -V[:, 1] * 1000, V[:, 2] * 1000
ax = np.abs(x)
# broader, lower nose; fuller lips; a rounder, stronger jaw; flatter brow
w = bell(z, -39, 15) * ramp(f, 0, 14) * ramp(ax, 40, 24)
x = x * (1 + 0.26 * w)
f = f - 2.8 * bell(z, -4, 15) * bell(ax, 0, 13) * ramp(f, -8, 0) - 2.0 * bell(z, -34, 10) * bell(ax, 0, 11) * ramp(f, 12, 22)
lip = bell(z, -57.5, 5.5) * bell(ax, 0, 22) * ramp(f, -2, 5); low = bell(z, -69, 6.0) * bell(ax, 0, 20) * ramp(f, -2, 5)
f = f + 2.6 * lip + 2.8 * low; z = z + 1.8 * lip - 2.0 * low
jaw = bell(z, -78, 28) * ramp(-f, 5, 40) * ramp(-f, 118, 85)
x = x * (1 + 0.05 * jaw)
f = f + 1.5 * bell(z, 17, 7) * bell(ax, 26, 18) * ramp(f, -8, 0)
z = z - 2.1 * bell(z, 5.2, 3.4) * bell(ax, 31.8, 11) * ramp(f, -22, -14)          # heavier lids: it has been a long night
V = np.stack([x, -f, z], 1) / 1000
N = normals(V, F); ax = np.abs(x)
a = np.degrees(np.arctan2(ax, f + 80))                        # round the head: 0 the nose, 180 the nape
ragged = 2.2 * smooth_noise(V, 0.022, 3) + 1.2 * smooth_noise(V, 0.007, 5)
line = np.interp(a, [0, 18, 32, 42, 50, 56, 61, 84, 100, 112, 140, 180], [66, 65, 58, 46, 24, 2, -18, -18, 8, -18, -44, -52])
ear = (((f + 97) / 25) ** 2 + ((z + 2) / 37) ** 2 < 1) & (ax > 66) | (ax > 79)
hair = ramp(z + ragged, line - 1.5, line + 5) * ~ear
cheek = np.interp(a, [0, 14, 20, 28, 40, 52, 62, 70, 80, 90], [-43, -43, -45, -58, -56, -42, -22, -10, -10, -30])   # moustache, then down round the mouth, then up to the ears
under = np.interp(f, [-105, -85, -60, -30, 0], [-55, -72, -98, -117, -126])
beard = ramp(cheek - z + ragged, -2, 7) * ramp(z - under + ragged, -3, 9) * ramp(a, 96, 84) * ~ear
nostril = ramp(z, -48, -44) * (ax < 24); beard *= 1 - nostril
el = np.hypot(ax / 27.0, (z + 63.5) / np.where(z > -63.5, 9.0, 10.0)); lips = ramp(el, 1.08, 0.9) * (f > -12); beard *= ramp(el, 0.98, 1.22)
gap = ramp(z, -66, -74) * ramp(z, -90, -82) * bell(ax, 21, 6)          # thin patches either side of the tuft under the lip
beard *= 1 - 0.75 * gap
g1, c1 = cells(V, 0.0052); g2, c2 = cells(V, 0.0024); fine = 0.65 * c1 + 0.35 * c2
big = smooth_noise(V, 0.03, 11)
top = 3.4 + 3.6 * ramp(z, 20, 85)
h = hair * top * (0.42 + 0.62 * c1 + 0.22 * c2 + 0.10 * big) + beard**0.8 * (1.2 + 3.4 * ramp(z, -45, -88)) * (0.35 + 0.45 * c2 + 0.45 * c1)
# crow of the brows
bz = np.interp(ax, [10, 20, 34, 46, 55], [16, 20.5, 24.5, 22.5, 16]); brow = ramp(np.abs(z - bz), np.interp(ax, [10, 40, 56], [5.8, 4.6, 1.8]), 1.2) * ramp(ax, 9, 14) * ramp(ax, 57, 50) * (f > -22)
h += brow * (0.5 + 0.8 * c2)
h += (1 - np.clip(hair + beard, 0, 1)) * (0.10 * cells(V, 0.0016)[1] + 0.10 * smooth_noise(V, 0.006, 41)) * (1 - lips)
H = V + N * h[:, None] / 1000
# colour, linear; rough
sk = np.array([0.155, 0.072, 0.040]) * (1 + 0.10 * smooth_noise(V, 0.035, 21) + 0.06 * smooth_noise(V, 0.009, 22))[:, None]
sk *= (1 - 0.28 * bell(z, 2, 11) * bell(ax, 32, 20) * (f > -25))[:, None]                      # darker round the eyes
sk *= (1 + 0.16 * bell(z, 45, 24) * (a < 40) + 0.12 * bell(z, -22, 14) * bell(ax, 40, 16))[:, None]
sk = sk * (1 - lips[:, None]) + lips[:, None] * np.array([0.150, 0.058, 0.046])
mouth = ramp(np.abs(z + 63.2 - 0.0012 * ax**2), 1.4, 0.3) * (ax < 26) * (f > -10); sk *= (1 - 0.75 * mouth)[:, None]
dark = np.array([0.0105, 0.0088, 0.0080]); st = np.clip(hair * 1.35 - 0.25 * (1 - c1), 0, 1); bt = np.clip(beard * 1.5 - 0.55 * (1 - c2), 0, 1)
t = np.maximum.reduce([st, bt * 0.96, brow * (0.55 + 0.45 * c2) * 0.92])[:, None]
col = sk * (1 - t) + dark * (0.65 + 1.0 * fine[:, None]) * t
rough = np.clip((0.40 - 0.07 * bell(z, 45, 28) * (a < 45) - 0.07 * bell(ax, 0, 12) * bell(z, -30, 22) + 0.05 * smooth_noise(V, 0.012, 31)) * (1 - t[:, 0]) + (0.66 - 0.12 * c1) * t[:, 0] - 0.06 * lips, 0.22, 0.8)
print("head", len(H), H.min(0).round(3), H.max(0).round(3))
soft = V + N * (hair * top * 0.86 + beard * (1.2 + 3.4 * ramp(z, -45, -88)) * 0.62)[:, None] / 1000            # the same without its curls, to thin
out = dict(head_S=soft.astype(np.float32), head_V=H.astype(np.float32), head_F=F.astype(np.int32), head_C=col.astype(np.float32), head_R=rough.astype(np.float32))

# ---------------------------------------------------------------- the hands
import hand as HM  # noqa: E402
q = np.load(ROOT / "build/people/hand_hero.npz"); G = json.loads((ROOT / "build/people/grip_jules.json").read_text())
back = np.array([0.135, 0.062, 0.035]); palm_ = np.array([0.33, 0.185, 0.125])
P0, W0, NV, NW = q["V"], q["W"], q["NV"], q["NW"]
N0 = normals(P0, q["F"]); pal = ramp(-N0[:, 1], 0.05, 0.75)[:, None]
C0 = back * (1 + 0.12 * smooth_noise(P0 / 1000, 0.02, 7))[:, None] * (1 - pal) + palm_ * pal
rest = dict(index=(16, 22, 12), middle=(20, 28, 15), ring=(23, 32, 17), little=(24, 32, 17), thumb=(2, 10, 8))
poses = dict(lap=(rest, {}, (-4, -10, 14)), lap2=(dict(index=(24, 34, 18), middle=(27, 38, 20), ring=(30, 40, 22), little=(31, 38, 20), thumb=(4, 16, 10)), {}, (-8, -12, 18)),
             cup=(dict(index=(22, 34, 20), middle=(26, 38, 22), ring=(28, 40, 24), little=(30, 38, 22), thumb=(0, 12, 8)), {}, (0, 8, 0)),
             ear=(G["ear"]["bend"], G["ear"]["spread"], G["ear"]["thumb"]), hold=(G["phone"]["bend"], G["phone"]["spread"], G["phone"]["thumb"]))
for k, (b, s, th) in poses.items():
    for n, A_, W in (("V", P0, W0), ("N", NV, NW)):
        r = HM.pose(A_, W, {i: tuple(v) for i, v in b.items()}, s, tuple(th)); out[f"hand_{k}_{n}"] = (r / 1000).astype(np.float32)
out.update(hand_F=q["F"].astype(np.int32), hand_C=C0.astype(np.float32), nail_F=q["NF"].astype(np.int32))
for k, n in (("ear", "ear"), ("hold", "phone")): out[f"phone_{k}_R"], out[f"phone_{k}_at"] = np.array(G[n]["R"]), np.array(G[n]["at"]) / 1000
np.savez_compressed(ROOT / "art/sam_standin_parts.npz", **out)
print("saved", {k: v.shape for k, v in out.items()})
