"""Squeeze baked city blocks and the things that move about in it into packs/city.
  Blender -b --factory-startup -P blender/pack_city.py -- BLOCK [BLOCK...] things/NAME ...
city/join.py then makes the maps the whole city shares."""
import json, shutil, sys, tempfile
import numpy as np
import bpy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import squeeze as Q
Q.into("city")
from squeeze import *  # noqa: E402,F401,F403
from squeeze import HERE, PACK, SURF, TMP  # noqa: E402


def light_picture(src, tag, out, top, fmt="ASTC6x6_HDR", mips=5, size=None):
    b = load(src, size)
    b[..., :3] = np.clip(np.nan_to_num(b[..., :3]), 0, top); b[..., 3] = 1
    save(b, TMP / f"{tag}.exr", True)
    squeeze(TMP / f"{tag}.exr", out, fmt, mips, "Clamp")


def plain(src, tag, out, half=False):
    b = load(src)
    if half:
        b = (b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2]) / 4
    b[..., 3] = 1
    save(b, TMP / f"{tag}.png", False)
    squeeze(TMP / f"{tag}.png", out, "ASTC6x6", 4, "Clamp", *LIN)


MAKING = Path(tempfile.mkdtemp(prefix="making-", dir=HERE / "build"))
done = []
for want in sys.argv[sys.argv.index("--") + 1:]:
    thing = want.startswith("things/")
    name = want.split("/")[-1]
    IN = HERE / "build" / want if thing else HERE / "build/city" / name
    RAW, here = IN / "raw", want if thing else f"tiles/{name}"
    tag = "city-" + want.replace("/", "-")
    OUT = MAKING / tag                                           # put in its place only when it is whole: others read the pack meanwhile
    OUT.mkdir()
    bpy.ops.wm.open_mainfile(filepath=str(IN / "scene.blend"))
    j = json.loads((IN / "room.json").read_text())
    mats = {}
    for k in {p["mat"] for p in j["parts"]}:
        q = j["mats"].get(k, {})
        if q.get("kind") == "road":                              # the game has its own shader for wet ground
            mats[k] = dict(kind="road", style=q["style"], color=q["color"])
            if q["style"] == "setts" and q.get("files"):         # tar and slabs are the city's own; stone setts bring their pictures
                p = q["files"]; got = surface(Path(next(iter(p.values()))).parent.name, p.get("color"), p.get("normal"), p.get("rough"), 2048)
                mats[k].update({a: "materials/" + v for a, v in got.items()})
        elif q.get("kind") == "rooms":
            got = surface("city_rooms", q["files"]["color"], size=4096, wrap="Clamp") if Path(q["files"]["color"]).exists() else {}
            mats[k] = dict(kind="rooms", **{a: "materials/" + v for a, v in got.items()})
        else:
            mats[k] = material(k, q, RAW, OUT, here, tag)
    j["mats"] = mats
    j["meta"].setdefault("nodes", {})
    light_picture(RAW / "light-night.exr" if not thing else RAW / "light-white.exr", tag + "-light", OUT / "light.ktx", 30 if not thing else 4)
    plain(RAW / ("way-night.exr" if not thing else "way-white.exr"), tag + "-way", OUT / "way.ktx")
    plain(RAW / "vary.exr", tag + "-vary", OUT / "vary.ktx")
    if not thing:
        for i in range(len(j["meta"]["probes"])):
            light_picture(RAW / f"probe-{i}-night.exr", f"{tag}-probe-{i}", OUT / f"probe-{i}.ktx", 60, "ASTC4x4_HDR", 1)
        light_picture(RAW / "far.exr", tag + "-far", OUT / "far.ktx", 30)
        shutil.copy(IN / "far.mesh", OUT / "far.mesh")
        b = load(RAW / "lut.png").reshape(48, 48, 48, 4).transpose(1, 0, 2, 3); b[..., 3] = 1
        (PACK / "film.lut").write_bytes(np.round(np.clip(b, 0, 1) * 65535).astype("<u2").tobytes())
    shutil.copy(IN / "room.mesh", OUT / "room.mesh")
    (OUT / "room.json").write_text(json.dumps(j, separators=(",", ":")))
    done.append((here, OUT))
    print("packed", here, len(mats), "materials", len(j["parts"]), "parts", flush=True)

bad = finish()
for here, made in done:
    d = PACK / here
    if bad:
        print("FAILED: some pictures would not squeeze, so", here, "stays as it was"); continue
    d.parent.mkdir(parents=True, exist_ok=True)
    if d.exists():
        d.rename(MAKING / ("old-" + made.name))
    made.rename(d)
    print(here, round(sum(f.stat().st_size for f in d.iterdir()) / 1e6, 1), "MB")
print("materials", round(sum(f.stat().st_size for f in SURF.iterdir()) / 1e6, 1), "MB;", len(jobs), "pictures,", bad, "failed", flush=True)
shutil.rmtree(MAKING)
