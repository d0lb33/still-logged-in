"""Squeeze baked rooms into the pack the game opens. Blender -b --factory-startup -P blender/pack.py -- PACK ROOM [ROOM...]"""
import json, shutil, sys
import numpy as np
import bpy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
a = sys.argv[sys.argv.index("--") + 1:]
import squeeze as Q
Q.into(a[0])
from squeeze import *  # noqa: E402,F401,F403
from squeeze import HERE, PACK, SURF  # noqa: E402
ROOMS = a[1:]


for room in ROOMS:
    IN, RAW, OUT = HERE / "build" / room, HERE / "build" / room / "raw", PACK / "rooms" / room
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(IN / "scene.blend"))
    j = json.loads((IN / "room.json").read_text())
    used = {p["mat"] for p in j["parts"]}
    mats = {}
    for name in used:
        e = material(name, j["mats"].get(name, {}), RAW, OUT, f"rooms/{room}", room)
        mats[name] = e
    j["mats"] = mats
    # light
    for l in j["meta"]["layers"]:
        b = load(RAW / f"light-{l}.exr")
        if l != "lit":                      # only the main light needs every texel
            b = (b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2]) / 4
        b[..., :3] = np.clip(np.nan_to_num(b[..., :3]), 0, 30)
        b[..., 3] = 1
        save(b, TMP / f"{room}-light-{l}.exr", True)
        squeeze(TMP / f"{room}-light-{l}.exr", OUT / f"light-{l}.ktx", "ASTC6x6_HDR", 5, "Clamp")
        b = load(RAW / f"way-{l}.exr")
        if l != "lit":
            b = (b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2]) / 4
        b[..., 3] = 1
        save(b, TMP / f"{room}-way-{l}.png", False)
        squeeze(TMP / f"{room}-way-{l}.png", OUT / f"way-{l}.ktx", "ASTC6x6", 4, "Clamp", *LIN)
        for i in range(len(j["meta"]["probes"])):
            b = load(RAW / f"probe-{i}-{l}.exr")
            b[..., :3] = np.clip(np.nan_to_num(b[..., :3]), 0, 60)
            b[..., 3] = 1
            save(b, TMP / f"{room}-probe-{i}-{l}.exr", True)
            squeeze(TMP / f"{room}-probe-{i}-{l}.exr", OUT / f"probe-{i}-{l}.ktx", "ASTC4x4_HDR", 1, "Clamp")
    b = load(RAW / "vary.exr")
    b[..., 3] = 1
    save(b, TMP / f"{room}-vary.png", False)
    squeeze(TMP / f"{room}-vary.png", OUT / "vary.ktx", "ASTC6x6", 4, "Clamp", *LIN)
    b = load(RAW / "lut.png").reshape(48, 48, 48, 4).transpose(1, 0, 2, 3)
    b[..., 3] = 1
    (OUT / "film.lut").write_bytes(np.round(np.clip(b, 0, 1) * 65535).astype("<u2").tobytes())
    j["nav"] = json.loads((IN / "nav.json").read_text())
    j["meta"].pop("walks", None)
    (OUT / "room.json").write_text(json.dumps(j, separators=(",", ":")))
    shutil.copy(IN / "room.mesh", OUT / "room.mesh")
    shutil.copy(IN / "nav.bin", OUT / "nav.bin")
    print("room", room, len(mats), "materials", len(j["parts"]), "parts", flush=True)


bad = finish()
for room in ROOMS:
    print(room, round(sum(f.stat().st_size for f in (PACK / "rooms" / room).iterdir()) / 1e6, 1), "MB")
print("materials", round(sum(f.stat().st_size for f in SURF.iterdir()) / 1e6, 1), "MB;", len(jobs), "pictures squeezed,", bad, "failed", flush=True)
