"""Opens the alley beside the theatre: the approved row of houses ran straight across its mouth.
python3 tools/street_cut.py   reads the approved mesh from the benchmark, writes the pack's copy."""
import json, struct
import numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
SRC = next(p for p in (HERE.parent / "benchmark").rglob("scene.mesh") if "derived" not in str(p) and "build" not in p.parts)
OUT = HERE / "packs/marlow/rooms/street/scene.mesh"
EDGE = -13.03          # just inside the alley's west wall, between two columns of windows
V = np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<u2", 2)])
d = SRC.read_bytes()
n = struct.unpack("<I", d[:4])[0]
parts, at, blobs = json.loads(d[4:4 + n]), 4 + n, []
for p in parts:
    v = np.frombuffer(d, V, p["vertices"], at).copy(); at += p["vertices"] * 20
    i = np.frombuffer(d, "<u4", p["indices"], at).reshape(-1, 3).copy(); at += p["indices"] * 4
    if p["name"] == "far":
        x = v["p"][:, 0]
        row = (x[i].max(1) < -5) & (v["p"][:, 1][i].min(1) > -3.0)
        end = row & (np.ptp(x[i], axis=1) < 0.02) & (np.ptp(v["p"][:, 1][i], axis=1) > 2) & (x[i].min(1) > -9.75)
        print("end wall", int(end.sum()), "triangles")
        side = np.unique(i[end])
        assert not np.isin(i[~end], side).any(), "the end wall shares corners with the front"
        over = row & ~end & (x[i].max(1) > EDGE)
        keep, new, out = i[~over], [], []
        base = len(v)
        for t in i[over]:
            c = v[t]; k = c["p"][:, 0] <= EDGE
            if not k.any():
                continue
            poly = []
            for a in range(3):
                b = (a + 1) % 3
                if k[a]:
                    poly.append(c[a])
                if k[a] != k[b]:
                    f = (EDGE - c["p"][a, 0]) / (c["p"][b, 0] - c["p"][a, 0])
                    q = c[a].copy()
                    q["p"] = c["p"][a] + (c["p"][b] - c["p"][a]) * f
                    q["t"] = np.round(c["t"][a] + (c["t"][b].astype(float) - c["t"][a]) * f)
                    poly.append(q)
            for a in range(1, len(poly) - 1):
                out.append([base + len(new), base + len(new) + a, base + len(new) + a + 1])
            new += poly
        v["p"][side, 0] = EDGE
        v = np.concatenate([v, np.array(new, V)])
        print("row: cut", int(over.sum()), "->", len(out))
        i = np.concatenate([keep, np.array(out, "<u4")]).astype("<u4")
        used, i = np.unique(i, return_inverse=True)
        v, i = v[used], i.reshape(-1, 3).astype("<u4")
    p["vertices"], p["indices"] = len(v), int(i.size)
    blobs += [v.tobytes(), i.tobytes()]
head = json.dumps(parts, separators=(",", ":")).encode()
head += b" " * (-len(head) % 4)
OUT.write_bytes(struct.pack("<I", len(head)) + head + b"".join(blobs))
