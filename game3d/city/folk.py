"""The people on the pavements, from things/walkers.py to packs/city/folk.bin.   /opt/miniconda3/bin/python3 city/folk.py
u32 people, then for each: u32 points, u32 triangles, f32 stride, f32 height. Then for each, every part starting on 256 bytes:
48 frames of points (3 x i16 half millimetres, 2 x i8 normal folded on an octahedron), colours (rgb as square roots, open to the sky, roughness, sheen, 2 spare), u16 triangles."""
import json, struct
import numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[1]
q, j = np.load(R / "build/things/walkers/walkers.npz"), json.loads((R / "build/things/walkers/walkers.json").read_text())
out = struct.pack("<I", len(j["people"])) + b"".join(struct.pack("<IIff", p["points"], p["triangles"], p["stride"], p["height"]) for p in j["people"])
pad = lambda b: b + b"\0" * (-len(b) % 256)
out = pad(out)
for i, p in enumerate(j["people"]):
    n = q[f"n{i}"].astype(float); n /= np.abs(n).sum(-1, keepdims=True) + 1e-9
    o = n[..., :2].copy(); s = np.where(o >= 0, 1.0, -1.0); under = n[..., 2] < 0
    o[under] = ((1 - np.abs(n[..., 1::-1])) * s)[under]
    d = np.zeros(n.shape[:2], [("p", "<i2", 3), ("n", "i1", 2)]); d["p"] = q[f"v{i}"]; d["n"] = np.round(o * 127)
    c = np.concatenate([q[f"c{i}"], q[f"g{i}"], np.zeros((p["points"], 2), np.uint8)], 1)
    out += pad(d.tobytes()) + pad(c.tobytes()) + pad(q[f"f{i}"].astype("<u2").tobytes())
(R / "packs/city/folk.bin").write_bytes(out); print(round(len(out) / 1e6, 1), "MB")
