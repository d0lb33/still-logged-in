"""Bushes, bracken and gorse give way: one brushes through them. Only what is behind the leaves (a trunk, a wall, the dark core of a clipped hedge) stays solid.
/opt/miniconda3/bin/python3 city/plants.py      after city/join.py, which already leaves the leaves out; on a finished pack it opens them in ground.bin and changes nothing else there. Can be run again.
packs/city/plants.bin   0.25 m, one byte a cell: how thick the leaves are at bumper height"""
import json, sys
import numpy as np
from pathlib import Path
from scipy import ndimage as nd
HERE = Path(__file__).resolve().parents[1]
PACK = HERE / "packs/city"
LEAVES = ("Street leaves", "Hill cards")
F = 0.125


def look(names, X0, Y0, W, H, hill):
    """Fine cells where leaves are between 0.36 and 1.75 m above the ground, and those where anything else is; and how high the leaves reach."""
    leaf, hard, top = np.zeros((H, W), bool), np.zeros((H, W), bool), np.zeros((H, W), np.float32)
    rng = np.random.default_rng(4)
    under = lambda p: hill[np.clip(((p[:, 1] - Y0) / 0.5).astype(int), 0, hill.shape[0] - 1), np.clip(((p[:, 0] - X0) / 0.5).astype(int), 0, hill.shape[1] - 1)]
    for n in names:
        d = PACK / "tiles" / n; j = json.loads((d / "room.json").read_text()); b = (d / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(b, "<u4", 2))
        v = np.frombuffer(b, np.uint8, nv * 28, 8).reshape(nv, 28)[:, :12].copy().view("<f4").reshape(-1, 3); t = np.frombuffer(b, "<u4", ni, 8 + nv * 28)
        for soft in (True, False):
            q = [v[t[p["first"]:p["first"] + p["count"]]].reshape(-1, 3, 3) for p in j["parts"] if (p["mat"] in LEAVES) == soft]
            if not q:
                continue
            q = np.concatenate(q); lo, hi, g = q[..., 2].min(1), q[..., 2].max(1), under(q.mean(1)); tall = hi - lo > 4      # pictures of far woods
            q = q[(hi > g + (0.0 if soft else 0.3)) & (lo < g + 1.85)]; a = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2
            big = (q[..., 2].max(1) - q[..., 2].min(1) > 4) if soft else None
            m = np.minimum(np.ceil(a / 0.003).astype(int) + 2, 300000); i = np.repeat(np.arange(len(q)), m)
            r = rng.random((len(i), 2)); k = r.sum(1) > 1; r[k] = 1 - r[k]
            p = q[i, 0] + (q[i, 1] - q[i, 0]) * r[:, :1] + (q[i, 2] - q[i, 0]) * r[:, 1:]
            if soft:
                hard_too = big[i]; p, rest = p[~hard_too], p[hard_too]
            z = p[:, 2] - under(p); k = (z > (-0.15 if soft else 0.33)) & (z < 1.78); p, z = p[k], z[k]          # grass is soft from the ground up
            x, y = ((p[:, 0] - X0) / F).astype(int), ((p[:, 1] - Y0) / F).astype(int); k = (x >= 0) & (x < W) & (y >= 0) & (y < H)
            (leaf if soft else hard)[y[k], x[k]] = True
            if soft:
                np.maximum.at(top, (y[k], x[k]), z[k])
                x, y = ((rest[:, 0] - X0) / F).astype(int), ((rest[:, 1] - Y0) / F).astype(int); k = (x >= 0) & (x < W) & (y >= 0) & (y < H); hard[y[k], x[k]] = True
    return leaf, hard, top


def open_(solid, names, X0, Y0, hill):
    """The solid cells without those that are only leaves, and the leaves."""
    H, W = solid.shape
    leaf, hard, top = look(names, X0, Y0, W, H, hill)
    soft = solid & nd.binary_dilation(leaf, iterations=2) & ~hard
    k = nd.gaussian_filter((soft * np.maximum(nd.maximum_filter(top, 3), 0.5)).astype(np.float32), 1.6)
    k = k.reshape(H // 2, 2, W // 2, 2).mean((1, 3))
    (PACK / "plants.bin").write_bytes(np.array([W // 2, H // 2], "<u4").tobytes() + np.uint8(np.clip(k / 1.1, 0, 1) * 255).tobytes())
    return solid & ~soft


if __name__ == "__main__":
    text = (HERE / "city/join.py").read_text().split("\nedge = ")[0]
    was, now = ({"__file__": str(HERE / "city/join.py"), "LEAVES_STAY": s, "__name__": "join"} for s in (True, False))
    for g in (was, now):
        exec(compile(text, "join", "exec"), g)
    two = lambda a: np.round(np.clip(a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean((1, 3)) / 0.02, 0, 255)).astype(np.uint8)
    a, b = two(was["dist"]), two(now["dist"])
    raw = (PACK / "ground.bin").read_bytes(); w, h = map(int, np.frombuffer(raw, "<u4", 2)); g = np.frombuffer(raw, np.uint8, offset=8).reshape(h, w, 3).copy()
    k = (b > a) & (b > g[..., 0]) & (np.abs(g[..., 0].astype(int) - a) <= 6)          # where the pack differs from a fresh join for another reason, it is right
    g[..., 0][k] = b[k]
    (PACK / "ground.bin").write_bytes(raw[:8] + g.tobytes())
    print("opened", int(((a == 0) & (b > 0) & k).sum()), "cells of 0.25 m; distances changed in", int(k.sum()))
