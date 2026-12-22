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
DROP = [("railing", (6.5, 23.3, 0), (25.2, 25.4, 2.4)), ("covered car", (9.4, 1.2, -0.05), (14.0, 8.2, 1.9))]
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
    p["vertices"], p["indices"] = len(v), int(i.size); total += len(i)
    print(p["name"], len(i), v["p"].min(0).round(1) if len(v) else "", v["p"].max(0).round(1) if len(v) else "")
    blobs += [v.tobytes(), i.tobytes()]
head = json.dumps(parts, separators=(",", ":")).encode(); head += b" " * (-len(head) % 4)
(HERE / "packs/city/street.mesh").write_bytes(struct.pack("<I", len(head)) + head + b"".join(blobs))
print(total, "triangles")
