"""Grass for the finished hill: sown into the mesh after baking, so nothing is baked again and it can be changed in seconds.
  /opt/miniconda3/bin/python3 city/sow.py TILE [OUT]     TILE and OUT: folders with room.mesh and room.json (OUT: TILE itself when left out). Run tools/see.sh for the block afterwards.
Every strip stands with both feet on the ground's own triangles and has the ground's normal, its place on the light sheet and its reflections: so it is always as light as the ground, takes no
room on the light sheet, and is part of nothing that stops anybody (the walking map comes from the bake). What was sown before is taken out first. Pictures: city/blocks/_turf_art.py."""
import json, sys
import numpy as np
from pathlib import Path
from scipy.ndimage import gaussian_filter
HERE = Path(__file__).resolve().parents[1]; TILE = Path(sys.argv[1]); OUT = Path(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1])
V = np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<f4", 2), ("l", "<u2", 2)])
NAME, CARDS, CELL, G = "Hill turf", "Hill cards", 16.0, 0.05
MAT = dict(kind="cut", c="materials/city_turf-c.ktx", color=[1.0, 1.04, 1.4], rough=[0.88, 0.88], metal=0.0, normal=1.0, coat=0.0, sheen=0.0, mirror=0.0, emit=None, thins=True)      # thins: on a warm phone it ends sooner
ROWS = dict(tall=(0.0, 0.5, 0.50), straw=(0.5, 0.75, 0.25), green=(0.75, 1.0, 0.25))                    # top and foot in the picture (v down), metres high
WAYS = [((-86.0, 371.0), (-88.0, 380.6), 2.8), ((-86.0, 371.0), (-86.0, 371.0), 3.6)]                    # the car comes in and stands here: only short grass
rng = np.random.default_rng(12)

j = json.loads((TILE / "room.json").read_text()); raw = (TILE / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(raw, "<u4", 2))
v = np.frombuffer(raw, V, nv, 8).copy(); t = np.frombuffer(raw, "<u4", ni, 8 + nv * 28).reshape(-1, 3); lists = [(p, t[p["first"] // 3:(p["first"] + p["count"]) // 3]) for p in j["parts"] if p["mat"] != NAME]


def ground(names):
    q = np.concatenate([l for p, l in lists if p["mat"] in names]); P = v["p"][q].astype(float); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); a = np.linalg.norm(n, axis=1); k = (a > 1e-6) & (np.abs(n[:, 2]) > 0.6 * a)
    return q[k], P[k], a[k] / 2


tri, P, area = ground(("Rough grass", "Leaf litter")); bare = np.concatenate([np.full(len(l), p["mat"] == "Leaf litter") for p, l in lists if p["mat"] in ("Rough grass", "Leaf litter")])
q0 = np.concatenate([l for p, l in lists if p["mat"] in ("Rough grass", "Leaf litter")]); keep = {tuple(x): b for x, b in zip(q0.tolist(), bare)}; bare = np.array([keep[tuple(x)] for x in tri.tolist()])
lo = P[..., :2].min((0, 1)); w, h = np.ceil((P[..., :2].max((0, 1)) - lo) / G).astype(int) + 1; grid = np.full((h, w), -1, np.int32)
for i, a in enumerate(P[..., :2]):                                                                        # which triangle lies where, every 5 cm
    x0, y0 = np.floor((a.min(0) - lo) / G).astype(int); x1, y1 = np.ceil((a.max(0) - lo) / G).astype(int); X, Y = np.meshgrid((np.arange(x0, x1 + 1) + 0.5) * G + lo[0], (np.arange(y0, y1 + 1) + 0.5) * G + lo[1])
    d = (a[1, 0] - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (a[1, 1] - a[0, 1])
    s = ((X - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (Y - a[0, 1])) / d; r = ((a[1, 0] - a[0, 0]) * (Y - a[0, 1]) - (X - a[0, 0]) * (a[1, 1] - a[0, 1])) / d
    k = (s >= 0) & (r >= 0) & (s + r <= 1); jj, ii = np.nonzero(k); jj += y0; ii += x0; m = (jj < h) & (ii < w); grid[jj[m], ii[m]] = i
_n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); _n *= np.sign(_n[:, 2:])


def at(p):
    """The triangle under each place, or -1, and how high it is there."""
    i = ((p - lo) / G).astype(int); ok = (i >= 0).all(1) & (i < (w, h)).all(1); f = np.full(len(p), -1); f[ok] = grid[i[ok, 1], i[ok, 0]]
    a, n = P[f, 0], _n[f]; return f, a[:, 2] - ((p - a[:, :2]) * n[:, :2]).sum(1) / n[:, 2]


def soft(size, seed):
    a = gaussian_filter(np.random.default_rng(seed).standard_normal((h // 10 + 1, w // 10 + 1)).astype(np.float32), size / (G * 10)); a = (a - a.mean()) / a.std()
    return lambda p: a[np.clip(((p[:, 1] - lo[1]) / G / 10).astype(int), 0, a.shape[0] - 1), np.clip(((p[:, 0] - lo[0]) / G / 10).astype(int), 0, a.shape[1] - 1)]


# where people come: the edges of paths and paving, the terrace, the road
walk = np.concatenate([v["p"][l].reshape(-1, 3, 3).mean(1)[:, :2] for p, l in lists if p["mat"] in ("Path gravel", "Paving", "Dressed stone", "Street slab")])
from scipy.spatial import cKDTree
near = cKDTree(np.unique(np.round(walk * 2) / 2, axis=0)); wide, small, patch = soft(5.0, 1), soft(0.8, 2), soft(2.2, 3)


def dist(p, a, b):
    a, b = np.array(a), np.array(b); u = np.clip(((p - a) @ (b - a)) / max(1e-9, (b - a) @ (b - a)), 0, 1); return np.linalg.norm(p - a - u[:, None] * (b - a), axis=1)


made = []


def sow(per_m2, row, long, high, chance, reach, more=0):
    """long, high: (least, most) in metres. chance(p, how far from where people walk) 0..1. more: 1 = left out on a small phone, and last in the file for that"""
    n = int(area.sum() * per_m2); i = rng.choice(len(P), n, p=area / area.sum()); s, r = rng.random((2, n)); k = s + r > 1; s[k], r[k] = 1 - s[k], 1 - r[k]
    c = P[i, 0] + (P[i, 1] - P[i, 0]) * s[:, None] + (P[i, 2] - P[i, 0]) * r[:, None]; c = c[:, :2]; d = near.query(c)[0]; f, _ = at(c)
    k = (f >= 0) & (rng.random(n) < chance(c, d) * np.where(bare[np.maximum(f, 0)], 0.25, 1)); c, f = c[k], f[k]; n = len(c)
    a = rng.uniform(0, 2 * np.pi, n); e = np.stack([np.cos(a), np.sin(a)], 1); L = rng.uniform(*long, n)[:, None] / 2; A, B = c - e * L, c + e * L; fa, za = at(A); fb, zb = at(B); k = (fa >= 0) & (fb >= 0)
    c, f, e, A, B, za, zb, L = (x[k] for x in (c, f, e, A, B, za, zb, L)); n = len(c); _, zc = at(c)
    H = rng.uniform(*high, n) * (1 + 0.28 * np.clip(small(c), -1.5, 1.8)); top, foot, metres = ROWS[row]; out = np.stack([-e[:, 1], e[:, 0]], 1); lean = rng.uniform(0.10, 1.05, n)
    up = np.concatenate([out * (np.sin(lean) * H)[:, None], (np.cos(lean) * H)[:, None]], 1); sink = 0.008 + 0.06 * H
    foot3 = lambda p, z: np.concatenate([p, (z - sink)[:, None]], 1); a3, b3 = foot3(A, np.minimum(za, zc + 0.12)), foot3(B, np.minimum(zb, zc + 0.12)); q = np.stack([a3, b3, b3 + up * rng.uniform(0.8, 1.15, n)[:, None], a3 + up * rng.uniform(0.8, 1.15, n)[:, None]], 1)
    z = np.zeros((n, 4), V); z["p"] = q; u0 = rng.integers(0, 4, n) / 4; u1 = u0 + 0.25; u0, u1 = u0 + 0.002, u1 - 0.002; flip = rng.random(n) < 0.5; u0, u1 = np.where(flip, u1, u0), np.where(flip, u0, u1)
    z["t"][..., 0], z["t"][..., 1] = np.stack([u0, u1, u1, u0], 1), np.array([1 - foot + 0.004, 1 - foot + 0.004, 1 - top - 0.004, 1 - top - 0.004])
    g = tri[f]; x = P[f]; m = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])[:, 2]; b0 = lambda p, q_: ((p[:, 0] - c[:, 0]) * (q_[:, 1] - c[:, 1]) - (q_[:, 0] - c[:, 0]) * (p[:, 1] - c[:, 1])) / m
    W = np.clip(np.stack([b0(x[:, 1], x[:, 2]), b0(x[:, 2], x[:, 0]), b0(x[:, 0], x[:, 1])], 1), 0, 1); W /= W.sum(1, keepdims=True)
    N = (v["n"][g][..., :3] * W[..., None]).sum(1) / 127.0; N += 0.16 * np.concatenate([rng.normal(size=(n, 2)), np.zeros((n, 1))], 1); N /= np.linalg.norm(N, axis=1, keepdims=True)
    z["n"][..., :3], z["n"][..., 3] = np.round(N * 126)[:, None], v["n"][g[:, 0], 3][:, None]; z["l"] = np.round((v["l"][g] * W[..., None]).sum(1))[:, None]
    made.append((z, np.full(n, reach), c, np.full(n, more))); print(f"{row:6s} {n:7d} strips, seen to {reach} m", "(not on a small phone)" if more else "")


drift = lambda c: np.clip(0.42 + 0.55 * wide(c) + 0.25 * patch(c), 0, 1); clear = lambda c: np.min([dist(c, a, b) / r for a, b, r in WAYS], 0) > 1
by = lambda d, r: np.clip(1.6 - d / r, 0, 1)
# in layers that end one after another: far off fewer strips stand for all of them, and past the last the ground's own picture is enough
for name, tint in (("green", lambda c: np.clip(0.62 - 0.30 * patch(c), 0.15, 0.95)), ("straw", lambda c: np.clip(0.38 + 0.30 * patch(c), 0.05, 0.85))):
    for much, reach, more in ((1.3, 48, 0), (1.1, 30, 1), (1.2, 18, 1)): sow(much, name, (0.50, 0.85), (0.14, 0.24), lambda c, d: tint(c) * (0.30 + 0.70 * by(d, 12)), reach, more)          # turf everywhere
    for much, reach, more in ((5.0, 18, 0), (13.0, 10, 1)): sow(much, name, (0.34, 0.62), (0.10, 0.19), lambda c, d: tint(c) * by(d, 4.0), reach, more)                                        # and close together where one looks down at it
for much, reach, more in ((2.2, 56, 0), (2.8, 30, 1)): sow(much, "tall", (0.45, 0.85), (0.28, 0.56), lambda c, d: np.clip(1.5 * drift(c) ** 3, 0, 1) * (0.28 + 0.72 * by(d, 14)) * clear(c), reach, more)  # what was left to stand, in drifts

# grass that was modelled and baked with the hill goes; bracken and gorse stay as they are
new, cards = [], 0
for p, l in lists:
    if p["mat"] == CARDS:
        c = v["t"][l].mean(1); l = l[~((c[:, 0] > 0.75) & (c[:, 1] > 0.625) & (c[:, 1] < 0.75))]                      # the cell "long" of the sheet
        if not len(l): continue
    new.append((p, l))
verts, base = [v], nv; Z = np.concatenate([m[0] for m in made]); R = np.concatenate([m[1] for m in made]); C = np.floor(np.concatenate([m[2] for m in made]) / CELL).astype(int); M = np.concatenate([m[3] for m in made]); o = np.lexsort((C[:, 1], C[:, 0], R, M)); Z, R, C, M = Z[o], R[o], C[o], M[o]
key = np.concatenate([M[:, None], R[:, None], C], 1); cut = np.concatenate([[0], np.flatnonzero((key[1:] != key[:-1]).any(1)) + 1, [len(R)]])
index, parts, first = [], [], 0
for p, l in new:
    p = dict(p, first=first, count=l.size); index.append(l.reshape(-1)); parts.append(p); first += l.size
for a, b in zip(cut[:-1], cut[1:]):
    f = (np.arange(a, b)[:, None] * 4 + np.array([0, 1, 2, 0, 2, 3]) + nv).reshape(-1); x = Z["p"][a:b].reshape(-1, 3)
    index.append(f); parts.append(dict(reach=int(R[a]), node="", mat=NAME, first=first, count=len(f), lo=[round(float(e), 3) for e in x.min(0)], hi=[round(float(e), 3) for e in x.max(0)])); first += len(f)
allv, idx = np.concatenate([v, Z.reshape(-1)]), np.concatenate(index).astype(np.int64); used = np.zeros(len(allv), bool); used[idx] = True; to = np.cumsum(used) - 1; allv, idx = allv[used], to[idx].astype("<u4")
j["parts"], j["mats"][NAME] = parts, MAT; k = next(i for i, a in enumerate(cut[:-1]) if M[a]); base = parts[len(new) + k]["first"]
j["less"] = dict(parts=len(new) + k, indices=int(base), vertices=int(idx[:base].max()) + 1)              # a small phone reads this much of the block and leaves the rest: nothing before it points past it
j["mats"]["Rough grass"].update(rough=[0.72, 1.0], coat=0.0)                                             # soil under standing grass has no shine of its own
OUT.mkdir(parents=True, exist_ok=True)
for name, b in (("room.mesh", np.array([len(allv), len(idx)], "<u4").tobytes() + allv.tobytes() + idx.tobytes()), ("room.json", json.dumps(j, separators=(",", ":")).encode())):
    (OUT / ("." + name)).write_bytes(b); (OUT / ("." + name)).replace(OUT / name)
print("sown", 2 * len(R), "triangles in", len(cut) - 1, "parts;", ni // 3, "->", len(idx) // 3, "in the block;", round(len(b"") + (OUT / "room.mesh").stat().st_size / 1e6, 1), "MB")
