"""Where a cat can hide: under the cars that stand parked in the blocks. From their tyres. Writes packs/city/life/dens.json: at x y z, heading (radians, the car's length), half width, half length.
  /opt/miniconda3/bin/python3 life/dens.py"""
import json
from pathlib import Path
import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
PACK = Path(__file__).resolve().parents[1] / "packs/city"; out = []
for d in sorted((PACK / "tiles").iterdir()):
    j = json.loads((d / "room.json").read_text()); parts = [p for p in j["parts"] if p["mat"] == "Tyre"]
    if not parts: continue
    b = (d / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(b, "<u4", 2)); v = np.frombuffer(b, np.uint8, nv * 28, 8).reshape(nv, 28)[:, :12].copy().view("<f4").reshape(-1, 3); t = np.frombuffer(b, "<u4", ni, 8 + nv * 28)
    p = v[np.unique(np.concatenate([t[q["first"]:q["first"] + q["count"]] for q in parts]))]; q = np.unique((p[:, :2] / 0.15).round(), axis=0) * 0.15
    w = fcluster(linkage(q, "single"), 0.40, "distance"); wheels = np.array([(q[w == k].min(0) + q[w == k].max(0)) / 2 for k in range(1, w.max() + 1)]); used = np.zeros(len(wheels), bool)
    # four wheels in a rectangle: 1.3-1.75 m across, 2.2-3.4 m apart
    for a in range(len(wheels)):
        for c in range(len(wheels)):
            across = wheels[c] - wheels[a]; W = np.linalg.norm(across)
            if used[a] or used[c] or not 1.25 < W < 1.80: continue
            n = np.array([-across[1], across[0]]) / W
            for L in range(len(wheels)):
                g = wheels[L] - wheels[a]; D = g @ n
                if used[L] or not 2.1 < D < 3.5 or abs(g @ across / W) > 0.25: continue
                r = np.nonzero((np.linalg.norm(wheels - (wheels[L] + across), axis=1) < 0.35) & ~used)[0]
                if len(r): m = (wheels[a] + wheels[c] + wheels[L] + wheels[r[0]]) / 4; near = np.linalg.norm(p[:, :2] - m, axis=1) < 2.2; out.append(dict(block=d.name, at=[*[round(float(x), 2) for x in m], round(float(p[near][:, 2].min()), 3)], along=round(float(np.arctan2(n[1], n[0])), 3), half=[round(float(W) / 2, 2), round(float(D) / 2, 2)])); used[[a, c, L, r[0]]] = True; break
            if used[a]: break
    print(d.name, len(wheels), "wheels", sum(o["block"] == d.name for o in out), "cars, left over", int((~used).sum()))
(PACK / "life/dens.json").write_text(json.dumps(out)); print(len(out), "dens"); print([o for o in out if o["block"] in ("quay", "marlow", "bellrow")][:12])
