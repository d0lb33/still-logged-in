"""Compress the bake for the phone. Blender -b --factory-startup -P pack.py -- [name,name...]"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parents[1]
RAW, OUT, TMP = HERE / "build" / "raw", HERE / "Assets", HERE / "build" / "tmp"
SCANS = HERE.parent / "films" / "look" / "scans"
for d in (OUT, TMP):
    d.mkdir(exist_ok=True)
only = sys.argv[sys.argv.index("--") + 1].split(",") if "--" in sys.argv else None
jobs = []


def read(path, size=None):
    i = bpy.data.images.load(str(path), check_existing=False)
    i.colorspace_settings.name = "Non-Color"
    if size and i.size[0] != size:
        i.scale(size, size)
    w, h = i.size
    a = np.empty(w * h * 4, np.float32)
    i.pixels.foreach_get(a)
    bpy.data.images.remove(i)
    return a.reshape(h, w, 4)


def write(a, path, exr=True):
    h, w = a.shape[:2]
    i = bpy.data.images.new("out", w, h, float_buffer=exr)
    i.colorspace_settings.name = "Non-Color"
    i.pixels.foreach_set(a.ravel())
    i.filepath_raw, i.file_format = str(path), "OPEN_EXR" if exr else "PNG"
    i.save()
    bpy.data.images.remove(i)


def wanted(n):
    return not only or any(n.startswith(k) for k in only)


def squeeze(source, name, fmt, mips, *extra):
    jobs.append(["xcrun", "TextureConverter", f"--compression_format={fmt}", "--compression_quality=Normal", f"--max_mipmaps={mips}", "--mipmap_filter=Box", *extra, f"--output={OUT / (name + '.ktx')}", str(source)])


for part in ("front", "facade", "lobby", "street", "far", "ground"):
    for layer in ("night", "neon", "house"):
        n = f"{part}-{layer}"
        if wanted(n) and (RAW / f"{n}.exr").exists():
            a = read(RAW / f"{n}.exr")
            a[..., :3] = np.clip(np.nan_to_num(a[..., :3]), 0, 24)
            a[..., 3] = 1
            write(a, TMP / f"{n}.exr")
            squeeze(TMP / f"{n}.exr", n, "ASTC6x6_HDR", 5, "--wrap_mode=Clamp")
if wanted("water"):
    write(read(RAW / "water.exr"), TMP / "water.exr")
    squeeze(TMP / "water.exr", "water", "ASTC4x4_HDR", 6)
if wanted("sky"):
    a = read(RAW / "sky.exr")
    a = (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
    a[..., 3] = 1
    write(a, TMP / "sky.exr")
    squeeze(TMP / "sky.exr", "sky", "ASTC4x4_HDR", 1)
for short, scan in (("tar", "asphalt_02"), ("slab", "concrete_pavement")):
    if wanted(short):
        squeeze(SCANS / scan / "color.jpg", short + "-color", "ASTC5x5", 11, "--srgb_format", "--gamma_in=sRGB", "--gamma_out=sRGB", "--max_extent=2048", "--wrap_mode=Repeat")
        n, h = read(SCANS / scan / "normal.jpg", 2048), read(SCANS / scan / "height.jpg", 2048)
        n[..., 2] = h[..., 0]
        n[..., 3] = 1
        write(n, TMP / f"{short}-shape.png", False)
        squeeze(TMP / f"{short}-shape.png", short + "-shape", "ASTC4x4", 11, "--wrap_mode=Repeat", "--channel_weighting=Linear")
if wanted("film"):
    a = read(RAW / "lut.png")  # 48 rows of green, blue steps of red
    a = a.reshape(48, 48, 48, 4).transpose(1, 0, 2, 3)
    a[..., 3] = 1
    (OUT / "film.lut").write_bytes(np.round(np.clip(a, 0, 1) * 65535).astype("<u2").tobytes())
if wanted("scene"):
    (OUT / "scene.mesh").write_bytes((HERE / "build" / "scene.mesh").read_bytes())
    live = json.loads((HERE / "build" / "live.json").read_text())
    live["bulbs"] = [[round(v, 4) for v in b] for b in live["bulbs"] if abs(b[2]) > 1]
    live["panes"] = [[[round(v, 4) for v in p] for p in f] for f in live["panes"]]
    (OUT / "live.json").write_text(json.dumps(live, separators=(",", ":")))
    print("bulbs", len(live["bulbs"]))


def run(j):
    r = subprocess.run(j, capture_output=True, text=True)
    return Path(j[-1]).name, r.returncode, (r.stdout + r.stderr)[-300:] if r.returncode else ""


for name, code, note in ThreadPoolExecutor(3).map(run, jobs):
    print("packed", name, code, note, flush=True)
print("total", round(sum(f.stat().st_size for f in OUT.iterdir()) / 1e6), "MB")
