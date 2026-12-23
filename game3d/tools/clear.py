#!/usr/bin/env python3
"""Cuts away what one room has inside a neighbour's space, where both would be drawn in the same plane and flicker.
tools/clear.py ROOM x0,y0,x1,y1[,z0,z1]     fixed parts only, and only what lies whole between two heights when those are given; doors and things that move are left alone. Doing it twice changes nothing."""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent.parent
room, box = sys.argv[1], [float(x) for x in sys.argv[2].split(",")]
d = HERE / "packs/marlow/rooms" / room
j, raw = json.load(open(d / "room.json")), (d / "room.mesh").read_bytes()
nv, ni = map(int, np.frombuffer(raw, np.uint32, 2))
assert 8 + nv * 28 + ni * 4 == len(raw), "the mesh is laid out in another way"
V = np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<f4", 2), ("l", "<u2", 2)])
verts, idx = np.frombuffer(raw, V, nv, 8), np.frombuffer(raw, "<u4", ni, 8 + nv * 28).reshape(-1, 3)
more = []

def mix(a, b, k):
    r = np.zeros((), V)
    for f in V.names: r[f] = a[f] + (b[f].astype(float) - a[f]) * k if f in ("p", "t") else np.rint(a[f] + (b[f].astype(float) - a[f]) * k)
    r["n"][3] = a["n"][3]
    return r

def split(poly, axis, at, below):
    """The part of a polygon on each side of a plane: kept, rest."""
    side = lambda v: (at - v["p"][axis]) * (1 if below else -1)
    a, b = [], []
    for i, v in enumerate(poly):
        w = poly[(i + 1) % len(poly)]; s, t = side(v), side(w)
        if s >= -1e-6: a.append(v)
        if s <= 1e-6: b.append(v)
        if s * t < 0 and min(abs(s), abs(t)) > 1e-6: m = mix(v, w, s / (s - t)); a.append(m); b.append(m)
    return a, b

def outside(tri):
    rest, kept = [verts[i] for i in tri], []
    for axis, at, below in ((0, box[0], True), (0, box[2], False), (1, box[1], True), (1, box[3], False)):
        a, rest = split(rest, axis, at, below)
        if len(a) > 2: kept.append(a)
        if len(rest) < 3: break
    return kept

out, first, gone, cut = [], 0, 0.0, 0
eps = 1e-4
for p in j["parts"]:
    t = idx[p["first"] // 3:(p["first"] + p["count"]) // 3]
    if p["node"] == "" and len(t):
        q = verts["p"][t][:, :, :2].astype(float)
        lo, hi = np.array(box[:2]), np.array(box[2:4])
        hit = ((q.max(1) > lo + eps) & (q.min(1) < hi - eps)).all(1)
        if len(box) > 4: z = verts["p"][t][:, :, 2]; hit &= (z.min(1) >= box[4]) & (z.max(1) <= box[5])
        whole = hit & ((q >= lo - eps) & (q <= hi + eps)).all((1, 2))
        new = []
        for tri in t[hit & ~whole]:
            for poly in outside(tri):
                at = nv + len(more); more.extend(poly)
                new += [[at, at + k, at + k + 1] for k in range(1, len(poly) - 1)]
            cut += 1
        gone += int(whole.sum())
        t = np.concatenate([t[~hit], np.array(new, "<u4").reshape(-1, 3)]).astype("<u4")
    p["first"], p["count"] = first, int(t.size)
    first += t.size; out.append(t)
allv = np.concatenate([verts, np.array(more, V)]) if more else verts
j["parts"] = [p for p in j["parts"] if p["count"]]
for p, t in zip(j["parts"], [t for t in out if len(t)]):
    if p["node"] == "": q = allv["p"][t.reshape(-1)]; p["lo"], p["hi"] = [[round(float(x), 4) for x in f] for f in (q.min(0) - 1e-4, q.max(0) + 1e-4)]
print(f"{room}: {int(gone)} triangles taken out, {cut} cut at the edge, {ni // 3} -> {first // 3}")
if gone or cut:
    keep = HERE / "build/clear" / time.strftime(f"{room}-%H%M%S"); keep.mkdir(parents=True)
    for n in ("room.json", "room.mesh"): shutil.copy2(d / n, keep / n)
    body = np.array([len(allv), first], "<u4").tobytes() + allv.tobytes() + np.concatenate([t for t in out if len(t)]).tobytes()
    for n, b in (("room.mesh", body), ("room.json", json.dumps(j, separators=(",", ":")).encode())):
        (d / (n + ".new")).write_bytes(b); os.replace(d / (n + ".new"), d / n)
