"""Moves loose things a little in finished blocks, without baking them again. Change the block's own file the same way, so that the next bake keeps it.
  /opt/miniconda3/bin/python3 city/nudge.py OUT BLOCK "mid x,y,z" "half x,y,z" "by x,y,z" MATERIAL[,MATERIAL...] [...the same four again]
Writes OUT/BLOCK/room.mesh and room.json; packs/city is not touched. Parts keep their number, order and length."""
import json, sys
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; out, name, rest = Path(sys.argv[1]) / sys.argv[2], sys.argv[2], sys.argv[3:]
src = out if (out / "room.mesh").exists() else HERE / "packs/city/tiles" / name; j = json.loads((src / "room.json").read_text()); raw = (src / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(raw, "<u4", 2))
v = np.frombuffer(raw, np.uint8, nv * 28, 8).reshape(nv, 28).copy(); p = v[:, :12].copy().view("<f4"); t = np.frombuffer(raw, "<u4", ni, 8 + nv * 28).reshape(-1, 3); n3 = lambda s: np.array([float(x) for x in s.split(",")], np.float32)
mats = np.empty(len(t), object)
for q in j["parts"]: mats[q["first"] // 3:(q["first"] + q["count"]) // 3] = q["mat"]
for mid, half, by, which in zip(rest[0::4], rest[1::4], rest[2::4], rest[3::4]):
    k = (np.abs(p[t] - n3(mid)) < n3(half)).all((1, 2)) & np.isin(mats, which.split(",")); mine = np.unique(t[k]); other = np.unique(t[~k]); both = np.intersect1d(mine, other)
    assert not len(both), f"{name}: {len(both)} corners are shared with something that stays"
    p[mine] += n3(by); print(name, mid, "moved", int(k.sum()), "triangles by", by)
v[:, :12] = p.view(np.uint8).reshape(nv, 12)
for q in j["parts"]:
    x = p[t.reshape(-1)[q["first"]:q["first"] + q["count"]]]
    if len(x): q["lo"] = [min(a, round(float(b), 3)) for a, b in zip(q["lo"], x.min(0))]; q["hi"] = [max(a, round(float(b), 3)) for a, b in zip(q["hi"], x.max(0))]
out.mkdir(parents=True, exist_ok=True); (out / "room.mesh").write_bytes(raw[:8] + v.tobytes() + raw[8 + nv * 28:]); (out / "room.json").write_text(json.dumps(j, separators=(",", ":")))
