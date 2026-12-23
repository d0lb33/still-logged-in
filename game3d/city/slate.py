"""Chalk on the two blank faces of the pavement board by the theatre doors. The board belongs to the approved street, whose light is painted into its sheets: it stays as it is, and each face gets a thin leaf in front of it,
in the block "marlow", that brings its own light in the picture (city/blocks/_slate_art.py).   /opt/miniconda3/bin/python3 city/slate.py TILE [OUT]     afterwards tools/see.sh; can be run again"""
import json, sys
import numpy as np
from pathlib import Path
TILE = Path(sys.argv[1]); OUT = Path(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]); NAME = "Chalk slate"
V = np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<f4", 2), ("l", "<u2", 2)])
j = json.loads((TILE / "room.json").read_text()); raw = (TILE / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(raw, "<u4", 2)); v = np.frombuffer(raw, V, nv, 8); t = np.frombuffer(raw, "<u4", ni, 8 + nv * 28)
if any(p["mat"] == NAME for p in j["parts"]):                                                               # it was put there last, so it goes from the end
    q = next(p for p in j["parts"] if p["mat"] == NAME); t = t[:q["first"]]; v = v[:t.max() + 1]; j["parts"] = [p for p in j["parts"] if p["mat"] != NAME]
# corners, seen from outside: bottom left, bottom right, top right, top left. The street side, then the side of the doors
FACES = [(np.array([(3.541, -1.946, 0.437), (4.155, -1.722, 0.437), (4.086, -1.534, 1.380), (3.472, -1.758, 1.380)]), (43, -117, 26), 0.005),
         (np.array([(3.991, -1.272, 0.431), (3.376, -1.497, 0.431), (3.445, -1.685, 1.374), (4.059, -1.460, 1.374)]), (-43, 117, 26), 0.030)]
new = np.zeros(8, V)
for k, (q, n, out) in enumerate(FACES):
    n = np.array(n, float); n /= np.linalg.norm(n); s = slice(k * 4, k * 4 + 4); new["p"][s] = q + n * out; new["n"][s, :3] = np.round(n * 127); new["t"][s] = [(k / 2 + a * 0.5 + (0.002 if not a else -0.002), b) for a, b in ((0, 0.002), (1, 0.002), (1, 0.998), (0, 0.998))]
f = np.array([[0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7]], "<u4").reshape(-1) + len(v)
j["parts"].append(dict(reach=45, node="", mat=NAME, first=len(t), count=12, lo=[round(float(a), 3) for a in new["p"].min(0)], hi=[round(float(a), 3) for a in new["p"].max(0)]))
j["mats"][NAME] = dict(kind="solid", c="materials/city_slate-c.ktx", color=[1.0, 0.72, 0.48], rough=[0.55, 0.55], metal=0.0, normal=1.0, coat=0.15, sheen=0.0, mirror=0.0, emit=[0.5, "night"])
v, t = np.concatenate([v, new]), np.concatenate([t, f]).astype("<u4"); OUT.mkdir(parents=True, exist_ok=True)
for name, b in (("room.mesh", np.array([len(v), len(t)], "<u4").tobytes() + v.tobytes() + t.tobytes()), ("room.json", json.dumps(j, separators=(",", ":")).encode())):
    (OUT / ("." + name)).write_bytes(b); (OUT / ("." + name)).replace(OUT / name)
print("board: 4 triangles more in", TILE.name)
