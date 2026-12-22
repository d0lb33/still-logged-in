"""The street's walkable map, measured from its own mesh.  python3 tools/street_place.py"""
import json, struct, math
import numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[1] / "packs/marlow/rooms/street"
d = (R / "scene.mesh").read_bytes()
n = struct.unpack("<I", d[:4])[0]
parts = json.loads(d[4:4 + n]); at = 4 + n
rng = np.random.default_rng(1); pts = []
for p in parts:
    v = np.frombuffer(d, np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<u2", 2)]), p["vertices"], at)["p"]; at += p["vertices"] * 20
    i = np.frombuffer(d, "<u4", p["indices"], at).reshape(-1, 3); at += p["indices"] * 4
    if p["name"] == "lobby": continue
    q = v[i]; near = (q[..., 1].min(1) < 2) & (q[..., 2].min(1) < 2.2) & (np.abs(q[..., 0]).min(1) < 20)
    q = q[near]
    if not len(q): continue
    a = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2
    k = np.minimum(np.ceil(a / 0.0006).astype(int) + 1, 60000); j = np.repeat(np.arange(len(q)), k)
    r = rng.random((len(j), 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]
    pts.append(q[j, 0] + (q[j, 1] - q[j, 0]) * r[:, :1] + (q[j, 2] - q[j, 0]) * r[:, 1:])
pts = np.concatenate(pts)
CELL, REACH = 0.05, 0.64
from scipy.ndimage import distance_transform_edt
blob, head = b"", []
def sheet(name, x0, y0, x1, y1, z, surface, holes=()):
    global blob
    w, h = int(round((x1 - x0) / CELL)), int(round((y1 - y0) / CELL))
    k = (pts[:, 2] > z + 0.24) & (pts[:, 2] < z + 1.75)
    g = np.floor((pts[k, :2] - (x0, y0)) / CELL).astype(int)
    pad = 14; s = np.zeros((h + 2 * pad, w + 2 * pad), bool); g += pad
    g = g[(g[:, 0] >= 0) & (g[:, 1] >= 0) & (g[:, 0] < w + 2 * pad) & (g[:, 1] < h + 2 * pad)]
    s[g[:, 1], g[:, 0]] = True
    far = np.minimum(np.maximum(distance_transform_edt(~s) * CELL - CELL / 2, 0), REACH)[pad:-pad, pad:-pad]
    out = (1 + np.round(far / REACH * 254)).astype(np.uint8)
    X = x0 + (np.arange(w) + .5) * CELL; Y = y0 + (np.arange(h) + .5) * CELL
    for (a, b, c_, e) in holes: out[np.ix_((Y > b) & (Y < e), (X > a) & (X < c_))] = 0
    head.append(dict(name=name, surface=surface, wet=True, x=x0, y=y0, cell=CELL, w=w, h=h, plane=[0, 0, z], at=len(blob), reach=REACH)); blob += out.tobytes()
    print(name, w, h, "open", round(100 * float((far > .24).mean())), "%")
sheet("road", -13, -23.5, 13, -4.75, 0.0, "asphalt")
sheet("pavement", -13, -5.05, 8.6, 0.75, 0.16, "pavement", holes=[(-13, -2.65, -8.5, 1)])
def use(id, c, s, l, r): return dict(id=id, center=c, size=s, label=l, reach=r, record=None, node=None, lift=False)
meta = dict(name="street", layers=["night"], exposure=1, air=[0, 0, 0], haze=0, doors=[], slides=[], nodes={}, probes=[], mirrors=[0.0],
    uses=[use("poster", [-5.9, -0.3, 1.8], [1.2, 1.4, 1.9], "The last showing", 2.6), use("marquee", [0, -3.7, 4.6], [9, 0.6, 1.2], "The marquee", 9)],
    spots=dict(arrive=dict(at=[-6.4, -18.6, 0], look=[0, 0, 4.2]), doors=dict(at=[0, -1.2, 0.16], look=[0, 1, 1.5]), alleymouth=dict(at=[-10.4, -4.0, 0.16], look=[-10.8, 6, 1.7]), canopy=dict(at=[0, -3.2, 0.16], look=[0, 0.8, 1.6])), sounds=[])
(R / "nav.bin").write_bytes(blob); (R / "place.json").write_text(json.dumps(dict(meta=meta, nav=head)))
