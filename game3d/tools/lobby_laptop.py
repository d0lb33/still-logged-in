"""Puts the laptop's lock screen into the packed lobby without baking the room again: python3 tools/lobby_laptop.py
rooms/lobby.py says the same, so the next full pack makes it by itself and this is no longer needed. Safe to run twice."""
import json, struct, subprocess
from pathlib import Path
G = Path(__file__).resolve().parents[1]; P = G / "packs/marlow"; R = P / "rooms/lobby"; NAME = "Sound desk screen"
subprocess.run(["xcrun", "TextureConverter", "--compression_format=ASTC6x6", "--compression_quality=Normal", "--max_mipmaps=12", "--mipmap_filter=Box", "--wrap_mode=Clamp",
                "--srgb_format", "--gamma_in=sRGB", "--gamma_out=sRGB", f"--output={P / 'materials/lobby_laptop-c.ktx'}", str(G / "art/lobby_laptop.png")], check=True)
room = json.loads((R / "room.json").read_text())
room["mats"][NAME] = dict(kind="solid", c="materials/lobby_laptop-c.ktx", color=[1.0, 1.0, 1.0], rough=[0.22, 0.22], metal=0.0, normal=1.0, coat=0.0, sheen=0.0, mirror=0.0, emit=[0.8, "night"])
b = bytearray((R / "room.mesh").read_bytes()); nv, ni = struct.unpack_from("<II", b)
p = next(q for q in room["parts"] if q["mat"] == NAME)
ids = set(struct.unpack_from(f"<{p['count']}I", b, 8 + nv * 28 + 4 * p["first"]))
at = {i: struct.unpack_from("<3f", b, 8 + 28 * i) for i in ids}
front = {i for i in ids if struct.unpack_from("<b", b, 8 + 28 * i + 12)[0] < -100}          # the side that faces the room
ys, zs = [at[i][1] for i in front], [at[i][2] for i in front]
for i in ids:                                                                               # left is +y for somebody at the desk. The edges take the picture's corner, which is dark
    u, v = ((max(ys) - at[i][1]) / (max(ys) - min(ys)), (at[i][2] - min(zs)) / (max(zs) - min(zs))) if i in front else (0.0, 0.0)
    struct.pack_into("<2f", b, 8 + 28 * i + 16, u, v)
(R / "room.mesh").write_bytes(b); (R / "room.json").write_text(json.dumps(room, separators=(",", ":"), ensure_ascii=False))
print("front", len(front), "of", len(ids), "corners")
