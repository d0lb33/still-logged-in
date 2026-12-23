"""What the whole city shares, joined from every baked block.  /opt/miniconda3/bin/python3 city/join.py
packs/city/city.json   the plan, plus lamps' and signals' places and loose things of every block
packs/city/hill.bin    heights, 0.5 m, half floats
packs/city/ground.bin  0.25 m, three bytes a cell: distance to the nearest solid thing (2 cm steps, 0 = inside), distance to the edge of the road (2 cm steps round 128, more = off the road), what it is made of
packs/city/roof.bin    the highest thing overhead, 0.5 m, half floats, -100 where the sky is open: no rain below it
packs/city/air.bin     light in the air every 6 m at 0.7 and 2.6 m, six ways, half floats"""
import json, math, sys
import numpy as np
from pathlib import Path
from scipy import ndimage as nd
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parents[1]
P = json.loads((HERE / "city/plan.json").read_text())
OUT = HERE / "packs/city"; OUT.mkdir(parents=True, exist_ok=True)
X0, Y0, X1, Y1 = P["bounds"]
F, C = 0.125, 0.25
W, H = round((X1 - X0) / F), round((Y1 - Y0) / F)


def fill(img, shapes, v):
    d = ImageDraw.Draw(img)
    for s in shapes:
        q = s["poly"] if isinstance(s, dict) else s
        d.polygon([((x - X0) / F - 0.5, (y - Y0) / F - 0.5) for x, y in q], fill=v)
        for h in (s["holes"] if isinstance(s, dict) else []):
            d.polygon([((x - X0) / F - 0.5, (y - Y0) / F - 0.5) for x, y in h], fill=0)


def mask(shapes):
    i = Image.new("L", (W, H), 0)
    r = np.zeros((H, W), bool)
    for s in shapes:                                                     # one at a time, so one shape's hole does not cut another
        j = Image.new("L", (W, H), 0); fill(j, [s], 1); r |= np.asarray(j) > 0
    return r


road = mask(P["road"])
land = mask([P["land"]]) | road
water = mask([P["canal"], P["water"]]) & ~road
solid = np.zeros((H, W), bool)
solid[:3], solid[-3:], solid[:, :3], solid[:, -3:] = True, True, True, True
meta = dict(lamps=[], signals=[], loose=[])
decks = []
air = {}
tiles = []
for b in P["blocks"]:
    d = HERE / "build/city" / b["name"]
    if not (d / "solid.npz").exists():
        continue
    q = np.load(d / "solid.npz")["cells"]
    i, j = q[:, 0] - round(X0 / F), q[:, 1] - round(Y0 / F)
    k = (i >= 0) & (i < W) & (j >= 0) & (j < H)
    solid[j[k], i[k]] = True
    m = json.loads((d / "room.json").read_text())["meta"]
    for a in meta:
        meta[a] += m.get(a, [])
    decks += m.get("decks", [])
    q = np.load(d / "cubes.npz")
    for at, l in zip(q["at"], q["light"]):
        air[tuple(at)] = l
    if (OUT / "tiles" / b["name"] / "room.json").exists():
        tiles.append(b["name"])
deck = mask(decks); land |= deck; water &= ~deck
hill = np.load(HERE / "city/height.npy")
for q in sorted((HERE / "build/city").glob("*/raise.npz")):              # ground a block has piled up on the city's own; too steep to climb but on its stairs
    q = np.load(q); i, j = q["i"], q["j"]; hill = hill.copy(); hill[j, i] += q["z"]
    a, b = np.gradient(hill, 0.5); steep = np.hypot(a, b)[j, i] > 1.1; steep &= ~q["way"]; n = round(0.5 / F)
    for y, x in zip(j[steep], i[steep]):
        solid[y * n:(y + 1) * n, x * n:(x + 1) * n] = True
if not globals().get("LEAVES_STAY"):                                      # one brushes through bushes; what stands in them stays solid
    sys.path.insert(0, str(HERE / "city")); import plants
    solid = plants.open_(solid, tiles, X0, Y0, hill)
open_ = ~solid & land & ~water
lab, n = nd.label(open_)                                                 # rooms nobody can get into, and the sea, count as solid
keep = np.unique(lab[road & open_]); keep = keep[keep > 0]
size = np.bincount(lab.ravel()); keep = keep[size[keep] > 4000]
free = np.isin(lab, keep)
dist = nd.distance_transform_edt(free) * F
dist = np.maximum(dist - F / 2, 0)
edge = np.where(road, -nd.distance_transform_edt(road), nd.distance_transform_edt(~road)) * F
grass = mask([s for b in P["blocks"] if b["name"] in ("hill", "beyond", "cliffs", "park") for s in b["lot"]])
kind = np.where(road, 0, np.where(grass, 4, 3)).astype(np.uint8)                       # tar, paint, setts, slab, grass, boards, metal, water: as in Ground.swift
for b in P["blocks"]:
    f = HERE / "city/ground" / f"{b['name']}.npz"
    q = np.load(f); v, c = q["v"].reshape(-1, 3, 3), q["c"]
    for cls, k in ((1, 1), (2, 1), (3, 2)):
        im = Image.fromarray(kind); dr = ImageDraw.Draw(im)
        for t in v[c == cls]:
            dr.polygon([((x - X0) / F - 0.5, (y - Y0) / F - 0.5) for x, y, _ in t], fill=k)
        kind = np.asarray(im).copy()
kind[deck] = 5
kind[water] = 7
two = lambda a: a.reshape(H // 2, 2, W // 2, 2).mean((1, 3))
g = np.stack([np.clip(two(dist) / 0.02, 0, 255), np.clip(two(edge) / 0.02 + 128, 0, 255), kind[::2, ::2]], 2)
(OUT / "ground.bin").write_bytes(np.array([W // 2, H // 2], "<u4").tobytes() + np.round(g).astype(np.uint8).tobytes())
hill = hill.astype("<f2")
(OUT / "hill.bin").write_bytes(np.array(hill.shape[::-1], "<u4").tobytes() + hill.tobytes())
# what keeps the rain off: ceilings, glass roofs, awnings, canopies
RW, RH = W // 4, H // 4
roof, over, rng = np.full(RW * RH, -100, np.float32), np.zeros(RW * RH, np.float32), np.random.default_rng(1)
for n in tiles:
    raw = (OUT / "tiles" / n / "room.mesh").read_bytes(); nv, ni = np.frombuffer(raw, "<u4", 2)
    v = np.frombuffer(raw, np.uint8, nv * 28, 8).reshape(nv, 28)[:, :12].copy().view("<f4").reshape(-1, 3)
    t = v[np.frombuffer(raw, "<u4", ni, 8 + nv * 28).reshape(-1, 3)]
    e, d = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    flat = np.abs(e[:, 0] * d[:, 1] - e[:, 1] * d[:, 0]) / 2
    c = t.mean(1); hy, hx = np.clip(((c[:, 1] - Y0) / 0.5).astype(int), 0, hill.shape[0] - 1), np.clip(((c[:, 0] - X0) / 0.5).astype(int), 0, hill.shape[1] - 1)
    k = (flat > 0.002) & (c[:, 2] > hill[hy, hx] + 2.2)
    e, d, flat, o = e[k], d[k], flat[k], t[k, 0]
    m = np.ceil(flat / 0.02).astype(int); i = np.repeat(np.arange(len(m)), m)
    a, b_ = rng.random(len(i)), rng.random(len(i)); s = a + b_ > 1; a[s], b_[s] = 1 - a[s], 1 - b_[s]
    p = o[i] + e[i] * a[:, None] + d[i] * b_[:, None]
    x, y = ((p[:, 0] - X0) / 0.5).astype(int), ((p[:, 1] - Y0) / 0.5).astype(int)
    k = (x >= 0) & (x < RW) & (y >= 0) & (y < RH); j = y[k] * RW + x[k]
    np.maximum.at(roof, j, p[k, 2]); over += np.bincount(j, (flat / m)[i][k], RW * RH).astype(np.float32)
roof[over < 0.11] = -100                                                 # wires, twigs and lanterns do not count
roof = nd.grey_closing(roof.reshape(RH, RW), 3)                         # pinholes between the samples
for x0, y0, x1, y1, z in ((-5.15, -3.85, 5.15, -0.9, 5.7), (-8.2, -0.9, 8.2, 12, 9)):      # the Marlow is not one of the blocks
    q = roof[round((y0 - Y0) * 2):round((y1 - Y0) * 2), round((x0 - X0) * 2):round((x1 - X0) * 2)]; q[:] = np.maximum(q, z)
(OUT / "roof.bin").write_bytes(np.array([RW, RH], "<u4").tobytes() + roof.astype("<f2").tobytes())
Image.fromarray(np.uint8(np.clip(roof[::-1] * 8 + 20, 0, 255))).save(HERE / "build/roof.png")
# the air: places inside walls take what their neighbours have
S = 6.0
ix, iy = math.floor(X0 / S), math.floor(Y0 / S)
nx, ny = math.ceil(X1 / S) - ix + 1, math.ceil(Y1 / S) - iy + 1
A, ok = np.zeros((ny, nx, 2, 6, 3), np.float32), np.zeros((ny, nx), bool)
for (i, j), l in air.items():
    y, x = round((j * S - Y0) / F), round((i * S - X0) / F)
    if 0 <= y < H and 0 <= x < W and 0 <= j - iy < ny and 0 <= i - ix < nx and free[max(0, y - 2):y + 3, max(0, x - 2):x + 3].all():
        A[j - iy, i - ix], ok[j - iy, i - ix] = l, True
if ok.any():
    _, (jj, ii) = nd.distance_transform_edt(~ok, return_indices=True)
    A = A[jj, ii]
(OUT / "air.bin").write_bytes(np.array([nx, ny, ix, iy], "<i4").tobytes() + A.clip(0, 60).astype("<f2").tobytes())
plan = {k: v for k, v in P.items() if k != "lamps"}
plan["lamps"] = P["lamps"]
plan["posts"], plan["signals"], plan["loose"], plan["tiles"] = meta["lamps"], meta["signals"], meta["loose"], tiles
b = HERE / "city/beacons.json"
plan["beacons"] = json.loads(b.read_text()) if b.exists() else []
(OUT / "city.json").write_text(json.dumps(plan, separators=(",", ":")))
im = np.zeros((H // 4, W // 4, 3), np.uint8)
f4 = lambda a: a.reshape(H // 4, 4, W // 4, 4).mean((1, 3))
im[..., 0], im[..., 1], im[..., 2] = np.clip(f4(dist) * 60, 0, 255), 160 * f4(road), 255 * f4(water)
Image.fromarray(im[::-1]).save(HERE / "city/solid.png")
print(len(tiles), "tiles;", len(air), "air points,", int(ok.sum()), "good;", round(100 * free.mean()), "% of the map can be walked; loose", len(meta["loose"]), "signals", len(meta["signals"]))
