#!/usr/bin/env python3
"""Two surfaces in exactly the same place flicker. The smaller one is lifted off the other by just under a millimetre.
tools/lift.py ROOM...     run again until it says 0"""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent.parent
V = np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<f4", 2), ("l", "<u2", 2)])
NEAR, UP = 0.00025, 0.0008

def common(P, Q):
    """Area two flat triangles share."""
    for i in range(3):
        a, e = Q[i], Q[(i + 1) % 3] - Q[i]; o = []
        for k in range(len(P)):
            v, w = P[k], P[(k + 1) % len(P)]
            x, y = e[0] * (v[1] - a[1]) - e[1] * (v[0] - a[0]), e[0] * (w[1] - a[1]) - e[1] * (w[0] - a[0])
            if x >= 0: o.append(v)
            if x * y < 0: o.append(v + (w - v) * (x / (x - y)))
        P = o
        if len(P) < 3: return 0.0
    P = np.array(P); return abs(np.dot(P[:, 0], np.roll(P[:, 1], -1)) - np.dot(P[:, 1], np.roll(P[:, 0], -1))) / 2

for room in sys.argv[1:]:
    d = HERE / "packs/marlow/rooms" / room
    j, raw = json.load(open(d / "room.json")), (d / "room.mesh").read_bytes()
    nv, ni = map(int, np.frombuffer(raw, np.uint32, 2)); assert 8 + nv * 28 + ni * 4 == len(raw)
    verts, idx = np.frombuffer(raw, V, nv, 8), np.frombuffer(raw, "<u4", ni, 8 + nv * 28).reshape(-1, 3).copy()
    T = verts["p"][idx].astype(float); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(n, axis=1) / 2
    pid = np.concatenate([np.full(p["count"] // 3, i) for i, p in enumerate(j["parts"])]); node = np.array([p["node"] for p in j["parts"]])[pid]
    whole = np.array([area[p["first"] // 3:(p["first"] + p["count"]) // 3].sum() for p in j["parts"]])
    up = {}
    for ax in range(3):
        for sg in (1, -1):
            k = np.where((area > 2e-4) & (n[:, ax] * sg > 1.998 * area))[0]
            if len(k) < 2: continue
            h = T[k, :, ax].mean(1); o = np.argsort(h, kind="stable"); k, h = k[o], h[o]; q = np.delete(T[k], ax, 2); lo, hi = q.min(1), q.max(1)
            q = np.array([x if (x[1] - x[0])[0] * (x[2] - x[0])[1] - (x[1] - x[0])[1] * (x[2] - x[0])[0] > 0 else x[::-1] for x in q])
            for i in range(len(k)):
                c = np.arange(i + 1, np.searchsorted(h, h[i] + NEAR))
                if len(c): c = c[((np.minimum(hi[c], hi[i]) - np.maximum(lo[c], lo[i])) > 0.003).all(1)]
                for m in c:
                    a, b = int(k[i]), int(k[m])
                    if a in up or b in up: continue
                    far = [str(node[x]).startswith("glimpse") for x in (a, b)]      # a neighbour's stand-in goes behind the real thing
                    if node[a] != node[b] and sum(far) != 1 or common(list(q[i]), q[m]) < 1e-4: continue
                    if sum(far) == 1: up[a if far[0] else b] = (ax, -4 * sg); continue
                    small = min((a, b), key=lambda t: (whole[pid[t]], area[t], t)); up[small] = (ax, sg)
    print(f"{room}: {len(up)} triangles lifted")
    if not up: continue
    more = []
    for t, (ax, sg) in up.items():
        for c in range(3):
            v = verts[idx[t, c]].copy(); v["p"][ax] += UP * sg; idx[t, c] = nv + len(more); more.append(v)
        p = j["parts"][pid[t]]; p["lo"][ax] = round(p["lo"][ax] - abs(sg) * UP, 4); p["hi"][ax] = round(p["hi"][ax] + abs(sg) * UP, 4)
    allv = np.concatenate([verts, np.array(more, V)])
    keep = HERE / "build/clear" / time.strftime(f"{room}-%H%M%S-lift"); keep.mkdir(parents=True, exist_ok=True)
    for f in ("room.json", "room.mesh"): shutil.copy2(d / f, keep / f)
    for f, b in (("room.mesh", np.array([len(allv), ni], "<u4").tobytes() + allv.tobytes() + idx.astype("<u4").tobytes()), ("room.json", json.dumps(j, separators=(",", ":")).encode())):
        (d / (f + ".new")).write_bytes(b); os.replace(d / (f + ".new"), d / f)
