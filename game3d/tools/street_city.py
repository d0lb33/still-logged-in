"""The approved street as it stands in the city: without what only closed the story's stage (the railing across the passage and the covered car in it).
/opt/miniconda3/bin/python3 tools/street_city.py   writes packs/city/street.mesh"""
import json, struct
import numpy as np
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
HERE = Path(__file__).resolve().parents[1]
V = np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<u2", 2)])
d = (HERE / "packs/marlow/rooms/street/scene.mesh").read_bytes()
n = struct.unpack("<I", d[:4])[0]
parts, at, blobs, total = json.loads(d[4:4 + n]), 4 + n, [], 0
DROP = [("railing", (6.5, 23.3, 0), (26.2, 25.4, 2.4)), ("covered car", (9.4, 1.2, -0.05), (14.0, 8.2, 1.9))]
# East of the passage the terrace's near end was never seen by the film's lens: a sheet of brick runs behind its frames. The far end has the real doors and sashes.
XS = [(17.02, 17.83), (17.95, 18.78), (19.77, 20.53), (21.27, 22.03), (23.02, 23.83), (23.95, 24.5)]
HOLES = [(17.4, 18.4, 0.16, 2.68), (19.77, 20.53, 0.67, 2.25), (21.16, 22.21, 0.16, 2.41), (23.4, 24.4, 0.16, 2.68)] + [(a, b, z + 0.67, z + 2.25) for z in (3, 6, 9) for a, b in XS]


def openings(v, i):
    """A dark room behind every frame, and the far end's leaves and sashes brought six metres nearer."""
    uv = (34591, 54303)                                                      # a black spot on the far sheet
    t = v["p"][i]; lo, hi = t.min(1), t.max(1)
    out, idx = [v], [i]
    near = (lo[:, 1] > -2.99) & (hi[:, 1] < -2.80) & (hi[:, 2] < 12)
    leaf = near & (lo[:, 0] > 27.1) & (hi[:, 0] < 28.2) & (hi[:, 2] < 2.45)
    sash = near & (lo[:, 0] > 23.98) & (hi[:, 0] < 30.05) & ((lo[:, 2] > 3) | ((lo[:, 0] > 25.7) & (hi[:, 0] < 26.6)))
    at = len(v)

    def bring(k, move):
        nonlocal at
        used, j = np.unique(i[k], return_inverse=True)
        c = v[used].copy(); c["p"][:, 0] = move(c["p"][:, 0]); c["p"][:, 1] = -3.03 + (c["p"][:, 1] + 2.95) * 0.15
        out.append(c); idx.append(j.reshape(-1, 3) + at); at += len(c)
    bring(sash, lambda x: x - 6)
    for a, b, z0, z1 in HOLES:
        if z0 < 0.2:
            bring(leaf, lambda x: a + (x - 27.15) * (b - a))
    for a, b, z0, z1 in HOLES:
        q = np.zeros(4, V); q["p"] = [(a, -3.012, z0), (b, -3.012, z0), (b, -3.012, z1), (a, -3.012, z1)]; q["n"] = (0, -127, 0, 0); q["t"] = uv
        out.append(q); idx.append(np.array([[0, 1, 2], [0, 2, 3]]) + at); at += 4
    print("openings", len(HOLES), "with", int(leaf.sum()), "triangles a door,", int(sash.sum()), "of sashes")
    return np.concatenate(out), np.concatenate(idx).astype("<u4")


for p in parts:
    v = np.frombuffer(d, V, p["vertices"], at).copy(); at += p["vertices"] * 20
    i = np.frombuffer(d, "<u4", p["indices"], at).reshape(-1, 3).copy(); at += p["indices"] * 4
    if len(i):
        _, w = np.unique(np.round(v["p"] * 500).astype(int), axis=0, return_inverse=True)
        w = w.ravel(); m = w.max() + 1; t = w[i]
        _, lab = connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(m, m)), directed=False)
        lv = lab[w]; k = lab.max() + 1
        lo = np.full((k, 3), 1e9); hi = np.full((k, 3), -1e9)
        np.minimum.at(lo, lv, v["p"]); np.maximum.at(hi, lv, v["p"])
        gone = np.zeros(k, bool)
        for name, a, b in DROP:
            g = (lo >= a).all(1) & (hi <= b).all(1)
            if g.any(): print(p["name"], name, int(g.sum()), "pieces", int(g[lv[i[:, 0]]].sum()), "triangles", lo[g].min(0).round(2), hi[g].max(0).round(2))
            gone |= g
        i = i[~gone[lv[i[:, 0]]]]
        used, i = np.unique(i, return_inverse=True)
        v, i = v[used], i.reshape(-1, 3).astype("<u4")
    if p["name"] == "far":
        v, i = openings(v, i)
    p["vertices"], p["indices"] = len(v), int(i.size); total += len(i)
    print(p["name"], len(i), v["p"].min(0).round(1) if len(v) else "", v["p"].max(0).round(1) if len(v) else "")
    blobs += [v.tobytes(), i.tobytes()]
head = json.dumps(parts, separators=(",", ":")).encode(); head += b" " * (-len(head) % 4)
(HERE / "packs/city/street.mesh").write_bytes(struct.pack("<I", len(head)) + head + b"".join(blobs))
print(total, "triangles")
# window glass: none where the city has the alley's own mouth, some for the terrace's near end
panes = json.loads((HERE / "packs/marlow/rooms/street/live.json").read_text())["panes"]
keep = [q for q in panes if not all(p[0] > -13.3 and p[0] < -8.4 and abs(p[1] - 0.8) < 0.2 for p in q)]
glass = [[[a, -3.022, z0], [b, -3.022, z0], [b, -3.022, z1], [a, -3.022, z1]] for a, b, z0, z1 in HOLES if z0 > 0.2]
(HERE / "packs/city/panes.json").write_text(json.dumps(keep + glass, separators=(",", ":")))
print("panes", len(panes) - len(keep), "gone,", len(glass), "new")
