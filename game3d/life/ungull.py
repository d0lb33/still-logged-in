"""Where the stiff gulls stand in the finished blocks, and which triangles they are, so that the living ones can take their places. Changes nothing in the pack but its own file.
  /opt/miniconda3/bin/python3 life/ungull.py      writes packs/city/life/perches.json"""
import json, sys, collections
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parents[1]; PACK = HERE / "packs/city"; G = 0.16; TOP = G + 0.04; CX, FY, BY, PX, PY, LX = -140.0, -29.2, -36.2, 2.5, -64.0, -196.4
QUAY = [(-4.4, -27.42, 200, TOP + 0.445), (12.9, -27.42, 80, TOP + 0.445), (19.6, -27.25, 95, 5.19), (24.9, -30.9, 40, G + 4.0), (45.1, -27.42, 250, TOP + 0.445), (-60.0, -26.95, 120, G), (-32.9, -26.2, 30, G), (47.7, -28.6, 200, G + 2.75), (48.6, -26.4, 100, G), (49.1, -26.7, 170, G)]
FERRY = [(x, y, a, z) for x, y, z, a in ((-153.2, -43.4, G + 1.09, 200), (-150.6, -43.4, G + 1.09, 150), (-129.5, -43.4, G + 1.09, 300), (CX + 3.0, BY + 0.2, 7.95, 40), (-160.4, PY - 1.2, G + 2.55, 260), (-157.9, PY - 0.9, G + 2.55, 80), (-164.8, PY + 0.42, G + 3.13, 10), (-134.8, PY + 0.42, G + 3.13, 190), (LX - 3.25, -31.4, G + 1.09, 100), (-93.4, -30.4, G + 2.55, 210), (-178.2, -27.42, TOP + 0.445, 30), (-147.2, -40.4, G, 40), (-146.6, -40.9, G, 160), (-138.0, -67.9, G, 250), (-101.0, -25.6, G, 20))]


def mesh(name):
    d = PACK / "tiles" / name; j = json.loads((d / "room.json").read_text()); b = (d / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(b, "<u4", 2))
    return j, np.frombuffer(b, np.uint8, nv * 28, 8).reshape(nv, 28)[:, :12].copy().view("<f4").reshape(-1, 3), np.frombuffer(b, "<u4", ni, 8 + nv * 28).reshape(-1, 3)


out, blocks = [], {}
for near in [("quay", QUAY), ("ferry", FERRY)]:
    for x, y, a, z in near[1]:
        found = []
        for name in ("quay", "ferry", "cannery_quay", "cannery", "marlow", "depot", "mole"):
            if name not in blocks: blocks[name] = mesh(name)
            j, v, t = blocks[name]; q = v[t] - (x, y, z); r = np.hypot(q[..., 0], q[..., 1]); ok = ((r < 0.40) & (q[..., 2] > -0.012) & (q[..., 2] < 0.40)).all(1) & (q[..., 2].max(1) > 0.003); ids = np.nonzero(ok)[0]
            if len(ids):
                m = collections.Counter(next(p["mat"] for p in j["parts"] if p["first"] // 3 <= i < (p["first"] + p["count"]) // 3) for i in ids); found.append((name, ids, m))
        print((x, y, round(z, 2)), [(n, len(i), dict(m)) for n, i, m in found])
        for n, i, m in found: out.append(dict(block=n, at=[x, y, round(z, 3)], yaw=a, tris=[int(k) for k in i]))
(PACK / "life/perches.json").write_text(json.dumps(out)); print(len(out), "gulls,", sum(len(o["tris"]) for o in out), "triangles")
