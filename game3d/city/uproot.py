"""What stands loose on the pavements and can be knocked down: lamp posts, signals, signs, meters, bins, hydrants, bollards, letter boxes, benches.
Reads the finished pack and changes nothing in it.   /opt/miniconda3/bin/python3 city/uproot.py [BLOCK...]   (with names: only prints what it finds there)
packs/city/uproot.json   of each: block, kind, foot, radius, height, and where its triangles are in uproot.bin
packs/city/uproot.bin    numbers of triangles in that block's room.mesh, 4 bytes each"""
import json, sys
import numpy as np
from pathlib import Path
from multiprocessing import Pool
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.cluster.hierarchy import fcluster, linkage
HERE = Path(__file__).resolve().parents[1]
PACK = HERE / "packs/city"
P = json.loads((PACK / "city.json").read_text())
X0, Y0 = P["bounds"][:2]
raw = (PACK / "hill.bin").read_bytes(); hw, hh = map(int, np.frombuffer(raw, "<u4", 2)); hill = np.frombuffer(raw, "<f2", hw * hh, 8).reshape(hh, hw).astype(np.float32)
raw = (PACK / "ground.bin").read_bytes(); gw, gh = map(int, np.frombuffer(raw, "<u4", 2)); ground = np.frombuffer(raw, np.uint8, gw * gh * 3, 8).reshape(gh, gw, 3)


def floor(p):
    f = np.clip((p - (X0, Y0)) / 0.5 - 0.5, 0, (hw - 1.001, hh - 1.001)); i, j = f[:, 0].astype(int), f[:, 1].astype(int); u, v = f[:, 0] - i, f[:, 1] - j
    z = (hill[j, i] * (1 - u) + hill[j, i + 1] * u) * (1 - v) + (hill[j + 1, i] * (1 - u) + hill[j + 1, i + 1] * u) * v
    a = np.clip(((p - (X0, Y0)) / 0.25).astype(int), 0, (gw - 1, gh - 1))
    return z + (ground[a[:, 1], a[:, 0], 1] > 128) * P["kerb"]


def solid(p):
    a = np.clip(((p - (X0, Y0)) / 0.25).astype(int), 0, (gw - 1, gh - 1))
    return ground[a[1] - 1:a[1] + 2, a[0] - 1:a[0] + 2, 0].min() * 0.02


NOT = ("Street setts", "Street leaves", "Street earth", "Street bark", "Street bark dark")


def street(m):
    return m.startswith("Street ") and m not in NOT or m in ("Ironwork", "Traffic sheet", "Lantern mantle", "Lantern glass")


def mesh(name):
    d = PACK / "tiles" / name
    j = json.loads((d / "room.json").read_text()); b = (d / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(b, "<u4", 2))
    v = np.frombuffer(b, np.uint8, nv * 28, 8).reshape(nv, 28)[:, :12].copy().view("<f4").reshape(-1, 3)
    return j, v, np.frombuffer(b, "<u4", ni, 8 + nv * 28).reshape(-1, 3)


def apart(q, g):
    """Two posts whose heads touch are still two posts: each part goes to the foot it stands nearest."""
    x = q[g].reshape(-1, 3); lo = x[:, 2].min()
    if not 60 < len(g) < 6000 or not 3.2 < x[:, 2].max() - lo < 5: return [g]        # lower ones are boards on two legs
    low = np.unique(x[x[:, 2] < lo + 0.2][:, :2].round(2), axis=0)
    f = fcluster(linkage(low, "single"), 0.3, "distance"); feet = np.array([low[f == k].mean(0) for k in range(1, f.max() + 1)])
    if len(feet) != 2 or not 0.5 < np.linalg.norm(feet[0] - feet[1]) < 1.6: return [g]
    ids = np.unique((x * 2000).round().astype(np.int64), axis=0, return_inverse=True)[1].ravel().reshape(-1, 3)
    lab = connected_components(coo_matrix((np.ones(len(g) * 2, np.int8), (ids[:, [0, 0]].ravel(), ids[:, [1, 2]].ravel())), (ids.max() + 1,) * 2).tocsr(), False)[1][ids[:, 0]]
    mid = np.array([(lambda y: (y.min(0) + y.max(0)) / 2)(q[g[lab == l]].reshape(-1, 3)[:, :2]) for l in range(lab.max() + 1)]) if lab.max() < 4000 else None
    side = np.linalg.norm(mid[lab][:, None] - feet, axis=2).argmin(1)
    return [g[side == k] for k in (0, 1) if (side == k).any()]


def pieces(name):
    """Every lump of street furniture: what touches, or nearly (a head on its bracket, a sign on its post)."""
    j, v, t = mesh(name)
    use = np.zeros(len(t), bool); mat = np.zeros(len(t), int); names = sorted({p["mat"] for p in j["parts"]})
    for p in j["parts"]:
        a, b = p["first"] // 3, (p["first"] + p["count"]) // 3
        mat[a:b] = names.index(p["mat"]); use[a:b] = street(p["mat"]) and p["node"] == ""
    ids = np.nonzero(use)[0]
    if not len(ids): return []
    q = v[t[ids]]; S = 0.05
    e, d = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    n = np.minimum(np.ceil(np.sqrt(np.maximum(np.maximum((e * e).sum(1), (d * d).sum(1)), ((e - d) ** 2).sum(1))) / (S * 0.8)).astype(int) + 1, 150)
    who, pts = [], []
    for k in np.unique(n):
        i = np.nonzero(n == k)[0]; g = np.array([(a / k, b / k) for a in range(k + 1) for b in range(k + 1 - a)], np.float32)
        pts.append((q[i, None, 0] + e[i, None] * g[None, :, :1] + d[i, None] * g[None, :, 1:]).reshape(-1, 3)); who.append(np.repeat(i, len(g)))
    pts, who = np.concatenate(pts), np.concatenate(who)
    c = np.floor((pts - (pts.min(0) - 1)) / S).astype(np.int64); D = c.max(0) + 3
    cells, inv = np.unique((c[:, 2] * D[1] + c[:, 1]) * D[0] + c[:, 0], return_inverse=True)
    N = len(ids) + len(cells); rows, cols = [who], [inv + len(ids)]
    for s in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
        to = cells + (s[2] * D[1] + s[1]) * D[0] + s[0]; at = np.minimum(np.searchsorted(cells, to), len(cells) - 1); ok = cells[at] == to
        rows.append(np.nonzero(ok)[0] + len(ids)); cols.append(at[ok] + len(ids))
    rows, cols = np.concatenate(rows), np.concatenate(cols)
    lab = connected_components(coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), (N, N)).tocsr(), False)[1][:len(ids)]
    order = np.argsort(lab, kind="stable"); out = []
    for g in [h for l in np.split(order, np.nonzero(np.diff(lab[order]))[0] + 1) for h in apart(q, l)]:
        x = q[g].reshape(-1, 3); lo, hi = x.min(0), x.max(0); low = x[x[:, 2] < lo[2] + 0.25]; foot = (low.min(0) + low.max(0)) / 2
        out.append(dict(block=name, tris=ids[g], lo=lo, hi=hi, foot=foot[:2], r=float((low.max(0) - low.min(0))[:2].max() / 2), z=float(floor(foot[None, :2])[0]), mats={names[m]: int((mat[ids[g]] == m).sum()) for m in np.unique(mat[ids[g]])}))
    return out


# kind: (height from, to, foot radius up to, share that is not wrought iron)
KINDS = dict(tall=(7.4, 7.75, 0.35), old=(3.95, 4.25, 0.95), signal=(3.35, 3.55, 0.7), mast=(6.3, 6.55, 0.4), sign=(1.85, 3.1, 0.14), meter=(1.33, 1.45, 0.11), box=(1.12, 1.24, 0.30), bin=(1.05, 1.13, 0.30),
             papers=(1.05, 1.14, 0.8), hydrant=(0.74, 0.80, 0.24), phone=(2.25, 2.45, 0.6), chair=(0.82, 0.92, 0.36), table=(0.66, 0.78, 0.36))


def kind(o):
    h, n = o["hi"][2] - o["z"], len(o["tris"])
    if not -0.12 < o["lo"][2] - o["z"] < 0.08 or n < 60 or 1 - o["mats"].get("Ironwork", 0) / n < 0.15: return None
    s = (o["hi"] - o["lo"])[:2]
    for k, (a, b, r) in KINDS.items():
        if not a <= h <= b or o["r"] > r: continue
        if k == "tall" and "Street sodium" not in o["mats"]: continue
        if k == "sign" and n > 400 or k == "hydrant" and n < 900: continue
        if k in ("chair", "table") and (s.min() < 0.3 or s.max() > 0.75 or "Street rubber" in o["mats"]): continue
        if k == "papers" and not (0.4 < s.min() < 0.75 and s.max() < 1.6 and "Street timber" not in o["mats"]): continue
        if k == "phone" and s.max() > 1.2: continue
        return k


def find(name):
    j, v, t = mesh(name)
    out = []
    lamps = [(i, np.array(p["at"][:2]), p["kind"]) for i, p in enumerate(P["posts"])]
    for o in pieces(name):
        k = kind(o)
        if not k: continue
        at, tris = o["foot"], o["tris"]; o["lamp"] = -1
        if k in ("tall", "old"):
            d = [(np.linalg.norm(p - (o["lo"][:2] + o["hi"][:2]) / 2), i, p) for i, p, q in lamps if q == k]
            d, i, p = min(d, key=lambda x: x[0])
            if d < 1.6 and np.linalg.norm(np.clip(p, o["lo"][:2], o["hi"][:2]) - p) < 0.05: at = p; o["lamp"] = i
        if k == "old":                                             # a railing or a bill of the wall that leans on it stays where it is
            tris = tris[(np.linalg.norm(v[t[tris]][:, :, :2] - at, axis=2) < 0.5).all(1)]
        if k == "tall":
            c = v[t[tris]]; tris = tris[~((np.linalg.norm(c[:, :, :2] - at, axis=2) > 0.4) & (c[:, :, 2] < o["z"] + 5)).any(1)]
        x = v[t[tris]].reshape(-1, 3); near = x[(x[:, 2] > o["z"] + 0.3) & (x[:, 2] < o["z"] + 0.75)]
        r = 0.05 if len(near) < 6 else float(np.percentile(np.linalg.norm(near[:, :2] - at, axis=1), 90))
        out.append(dict(block=name, kind=k, at=[round(float(q), 3) for q in (*at, o["z"])], r=round(dict(tall=0.11, old=0.11, signal=0.06, mast=0.08).get(k, min(max(r, 0.03), 0.75)), 3), high=round(float(x[:, 2].max() - o["z"]), 3), lamp=int(o["lamp"]), signals=[], tris=tris))
    return out


if __name__ == "__main__":
    show = sys.argv[1:]
    with Pool(8) as p: all_ = [o for l in p.map(find, show or P["tiles"], 1) for o in l]
    for i, s in enumerate(P["signals"]):                           # its heads hang on the nearest post, or out on the mast
        foot = np.array(s["at"][:2]) - 0.335 * np.array(s["face"]); best = None
        for o in all_:
            if o["kind"] in ("signal", "mast"):
                d = np.linalg.norm(np.array(o["at"][:2]) - (foot if o["kind"] == "signal" else s["at"][:2]))
                if d < (0.45 if o["kind"] == "signal" else 6.2) and (best is None or d < best[0]): best = (d, o)
        if best: best[1]["signals"].append(i)
    for name in {o["block"] for o in all_}:                        # which paint: hydrants are red or yellow, letter boxes blue or red (the first square of the paint card is red)
        b = (PACK / "tiles" / name / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(b, "<u4", 2)); u = np.frombuffer(b, np.uint8, nv * 28, 8).reshape(nv, 28)[:, 16:20].copy().view("<f4").ravel(); t = np.frombuffer(b, "<u4", ni, 8 + nv * 28).reshape(-1, 3)
        for o in all_:
            if o["block"] == name and o["kind"] in ("hydrant", "box"):
                red = np.median(u[t[o["tris"]]]) < 0.25
                if red != (o["kind"] == "hydrant"): o["look"] = "red" if red else "yellow"
    n, lists = 0, []
    for o in all_:
        t = np.sort(o.pop("tris")).astype("<u4"); o["first"], o["count"] = n, len(t); n += len(t); lists.append(t)
    from collections import Counter
    print(Counter(o["kind"] for o in all_), "triangles", n, "lamps", sum(o["lamp"] >= 0 for o in all_), "signals", sum(len(o["signals"]) for o in all_), "of", len(P["signals"]))
    if show:
        for o in all_: print(o)
    else:
        (PACK / "uproot.json").write_text(json.dumps(all_, separators=(",", ":"))); (PACK / "uproot.bin").write_bytes(np.concatenate(lists).tobytes())
        print((PACK / "uproot.json").stat().st_size, (PACK / "uproot.bin").stat().st_size)
