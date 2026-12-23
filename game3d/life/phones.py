"""Where the telephone kiosks stand in the finished blocks, which way their doors look, and which triangles are the old flat telephone and the old shut front, so that the living ones can take their places.
Changes nothing in the pack but its own file.
  /opt/miniconda3/bin/python3 life/phones.py      writes packs/city/life/phones.json"""
import collections, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parents[1]; PACK = HERE / "packs/city"; U = json.loads((PACK / "uproot.json").read_text()); LIST = np.fromfile(PACK / "uproot.bin", "<u4")


def mesh(name):
    d = PACK / "tiles" / name; j = json.loads((d / "room.json").read_text()); b = (d / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(b, "<u4", 2))
    return j, np.frombuffer(b, np.uint8, nv * 28, 8).reshape(nv, 28)[:, :12].copy().view("<f4").reshape(-1, 3), np.frombuffer(b, "<u4", ni, 8 + nv * 28).reshape(-1, 3)


out = []
for k, e in enumerate(U):
    if e["kind"] != "phone": continue
    j, v, t = mesh(e["block"]); at = np.array(e["at"]); whole = v[t] - at; m = whole.mean(1); own = np.nonzero((np.abs(m[:, :2]) < 0.56).all(1) & (m[:, 2] > 0.055) & (m[:, 2] < 2.5) & ((whole.max(1) - whole.min(1)).max(1) < 2.6))[0]; q = whole[own]        # the index leaves small parts out: look at everything that stands there
    listed = np.isin(own, LIST[e["first"]:e["first"] + e["count"]])
    size = q.max((0, 1)) - q.min((0, 1)); mats = collections.Counter(next(p["mat"] for p in j["parts"] if p["first"] // 3 <= i < (p["first"] + p["count"]) // 3) for i in own)
    # is it a kiosk one can stand in? the telephone is black, on one of the four walls
    best = None
    for deg in (0, 90, 180, 270):
        a = np.radians(deg); R = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]); l = q @ R.T; c = l.mean(1)
        n = ((np.abs(c[:, 0] - 0.05) < 0.13) & (c[:, 1] > 0.26) & (c[:, 1] < 0.345) & (c[:, 2] > 1.0) & (c[:, 2] < 1.5)).sum(); best = max(best, (n, deg, l), key=lambda b: b[0]) if best else (n, deg, l)
    n, deg, l = best; c = l.mean(1); print(k, e["block"], e["at"], "size", size.round(2), "door", deg, "telephone", n, dict(mats))
    if n < 40 or e["r"] < 0.4: print("   no kiosk with a telephone inside: left alone"); continue
    old = (np.abs(c[:, 0]) < 0.37) & (c[:, 1] > -0.33) & (c[:, 1] < 0.392) & (c[:, 2] > 0.86) & (c[:, 2] < 1.62)
    front = ((np.abs(l[..., 0]) < 0.43) & (l[..., 1] < -0.395) & (l[..., 1] > -0.56) & (l[..., 2] > 0.06) & (l[..., 2] < 1.985)).all(1)
    print("   old telephone", old.sum(), "front", front.sum(), "stays", (~old & ~front).sum(), "of which would not fall with it", (~old & ~front & ~listed).sum(), dict(collections.Counter(next(p["mat"] for p in j["parts"] if p["first"] // 3 <= i < (p["first"] + p["count"]) // 3) for i in own[~old & ~front & ~listed]))); out.append(dict(post=k, block=e["block"], at=e["at"], yaw=deg, tris=[int(i) for i in own[old | front]], panes=[int(i) for i in own[~old & ~front & ~listed] if next(p["mat"] for p in j["parts"] if p["first"] // 3 <= i < (p["first"] + p["count"]) // 3) not in ("Concrete", "Street leaves")]))
(PACK / "life/phones.json").write_text(json.dumps(out)); print(len(out), "kiosks")
