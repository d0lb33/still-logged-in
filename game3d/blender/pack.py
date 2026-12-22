"""Squeeze baked rooms into the pack the game opens. Blender -b --factory-startup -P blender/pack.py -- PACK ROOM [ROOM...]"""
import bpy, json, os, re, shutil, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "blender"))
a = sys.argv[sys.argv.index("--") + 1:]
PACK, ROOMS = HERE / "packs" / a[0], a[1:]
SURF = PACK / "materials"
TMP = HERE / "build" / "tmp"
for d in (SURF, TMP):
    d.mkdir(parents=True, exist_ok=True)
jobs = []


def load(p, size=None):
    i = bpy.data.images.load(str(p), check_existing=False)
    i.colorspace_settings.name = "Non-Color"
    if size and max(i.size) > size:
        k = size / max(i.size)
        i.scale(max(4, round(i.size[0] * k)), max(4, round(i.size[1] * k)))
    w, h = i.size
    b = np.empty(w * h * 4, np.float32)
    i.pixels.foreach_get(b)
    bpy.data.images.remove(i)
    return b.reshape(h, w, 4)


def save(b, p, exr):
    h, w = b.shape[:2]
    i = bpy.data.images.new("out", w, h, float_buffer=exr, alpha=True)
    i.colorspace_settings.name = "Non-Color"
    i.alpha_mode = "CHANNEL_PACKED"
    i.pixels.foreach_set(b.astype(np.float32).ravel())
    i.filepath_raw, i.file_format = str(p), "OPEN_EXR" if exr else "PNG"
    i.save()
    bpy.data.images.remove(i)


def squeeze(src, out, fmt, mips=12, wrap="Repeat", *extra):
    jobs.append(["xcrun", "TextureConverter", f"--compression_format={fmt}", "--compression_quality=Normal", f"--max_mipmaps={mips}", "--mipmap_filter=Box", f"--wrap_mode={wrap}", *extra, f"--output={out}", str(src)])


SRGB = ("--srgb_format", "--gamma_in=sRGB", "--gamma_out=sRGB")
LIN = ("--channel_weighting=Linear",)


def limit(tile):
    s = 512
    while s < 2048 and s < tile * 1100:
        s *= 2
    return s


def surface(key, color=None, normal=None, rough=None, size=2048, wrap="Repeat", cut=False, orm=None):
    """color -> key-c.ktx, normal+rough(+metal) -> key-s.ktx. Made once for the whole pack; the biggest size asked for wins."""
    key = re.sub(r"[^A-Za-z0-9_.-]", "_", key)
    out = {}
    for tag, need in (("c", color), ("s", normal or rough or orm)):
        if not need:
            continue
        f = SURF / f"{key}-{tag}.ktx"
        note = TMP / f"{PACK.name}-{key}-{tag}.size"
        out[tag] = f.name
        if f.exists() and note.exists() and int(note.read_text()) >= size:
            continue
        note.write_text(str(size))
        t = TMP / f"{key}-{tag}.png"
        if tag == "c":
            b = load(color, size)
            if not cut:
                b[..., 3] = 1
            save(b, t, False)
            squeeze(t, f, "ASTC6x6" if size > 512 else "ASTC5x5", 12, wrap, *SRGB)
        else:
            n = load(normal, size) if normal else None
            r = load(rough, size) if rough else load(orm, size) if orm else None
            h, w = (n if n is not None else r).shape[:2]
            b = np.ones((h, w, 4), np.float32)
            b[..., 0] = b[..., 1] = 0.5
            if n is not None:
                b[..., :2] = n[..., :2]
            if r is not None:
                r = r[:h, :w] if r.shape[:2] == (h, w) else r[(np.arange(h) * r.shape[0] // h)][:, (np.arange(w) * r.shape[1] // w)]
                b[..., 2] = r[..., 1] if orm else r[..., 0]
                b[..., 3] = r[..., 2] if orm else 1
            save(b, t, False)
            squeeze(t, f, "ASTC6x6", 12, wrap, *LIN)
    return out


def trace(m):
    """The pictures inside a scanned model's material."""
    p = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not p:
        return {}

    def back(socket, seen=0):
        for l in socket.links:
            n = l.from_node
            if n.type == "TEX_IMAGE" and n.image:
                return bpy.path.abspath(n.image.filepath)
            for i in n.inputs:
                r = back(i, seen + 1) if seen < 6 else None
                if r:
                    return r
    v = lambda k: p.inputs[k].default_value
    return dict(color=back(p.inputs["Base Color"]), normal=back(p.inputs["Normal"]), orm=back(p.inputs["Roughness"]) or back(p.inputs["Metallic"]),
                base=list(v("Base Color"))[:3], rough=v("Roughness"), metal=v("Metallic"), coat=v("Coat Weight"))


for room in ROOMS:
    IN, RAW, OUT = HERE / "build" / room, HERE / "build" / room / "raw", PACK / "rooms" / room
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(IN / "scene.blend"))
    j = json.loads((IN / "room.json").read_text())
    used = {p["mat"] for p in j["parts"]}
    mats = {}
    for name in used:
        q = j["mats"].get(name, {})
        k = q.get("kind", "solid")
        e = dict(kind=k)
        if k == "glow":
            e.update(color=q["color"], layer=q["layer"], dynamic=q.get("dynamic"))
            if q.get("additive"):
                e["kind"] = "film"
        elif k == "glass":
            e.update(color=q["color"], rough=q["rough"], dirt=q["dirt"], rain=q["rain"])
        elif q.get("unique"):
            safe = "".join(c if c.isalnum() else "_" for c in name)
            c, s = RAW / f"u-{safe}-color.exr", RAW / f"u-{safe}-shape.exr"
            b = load(c)
            b[..., :3] = np.where(b[..., :3] <= 0.0031308, b[..., :3] * 12.92, 1.055 * np.clip(b[..., :3], 0.0031308, 1) ** (1 / 2.4) - 0.055)
            b[..., 3] = 1
            save(b, TMP / f"{room}-{safe}-c.png", False)
            save(load(s), TMP / f"{room}-{safe}-s.png", False)
            squeeze(TMP / f"{room}-{safe}-c.png", OUT / f"u-{safe}-c.ktx", "ASTC4x4", 10, "Clamp", *SRGB)
            squeeze(TMP / f"{room}-{safe}-s.png", OUT / f"u-{safe}-s.ktx", "ASTC4x4", 10, "Clamp", *LIN)
            e.update(color=[1, 1, 1], rough=[0, 1], metal=1.0, metalmap=True, normal=1, c=f"rooms/{room}/u-{safe}-c.ktx", s=f"rooms/{room}/u-{safe}-s.ktx")
        elif q.get("scanned"):
            t = trace(bpy.data.materials[name]) if name in bpy.data.materials else {}
            if not t:
                e.update(color=[0.5, 0.5, 0.5], rough=[0.6, 0.6], metal=0, normal=1)
            else:
                f = surface("m-" + name, t["color"], t["normal"], None, 1024, "Repeat", False, t["orm"])
                e.update(color=[1, 1, 1] if t["color"] else t["base"], rough=[0, 1] if t["orm"] else [t["rough"]] * 2, metal=1.0 if t["orm"] else t["metal"], metalmap=bool(t["orm"]), normal=1.0, coat=t["coat"] * 0.5)
                e.update({k2: "materials/" + v for k2, v in f.items()})
        else:
            f = q.get("files", {})
            own = q.get("own")
            key = Path(next(iter(f.values()))).parent.name if f and not own else Path(f["color"]).stem if own else None
            if key:
                got = surface(key, f.get("color"), f.get("normal"), f.get("rough"), 2048 if own else limit(q["tile"]), "Clamp" if own else "Repeat", q["kind"] == "cut")
                e.update({k2: "materials/" + v for k2, v in got.items()})
            e.update({k2: q[k2] for k2 in ("color", "rough", "metal", "normal", "coat", "sheen", "mirror", "emit")})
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


def run(q):
    r = subprocess.run(q, capture_output=True, text=True)
    out = Path([x for x in q if x.startswith("--output=")][0][9:])
    return out, r.returncode if out.exists() else 1, (r.stdout + r.stderr)[-300:]


bad = 0
for out, code, note in ThreadPoolExecutor(6).map(run, jobs):
    if code:
        bad += 1
        print("FAILED", out, note, flush=True)
for room in ROOMS:
    print(room, round(sum(f.stat().st_size for f in (PACK / "rooms" / room).iterdir()) / 1e6, 1), "MB")
print("materials", round(sum(f.stat().st_size for f in SURF.iterdir()) / 1e6, 1), "MB;", len(jobs), "pictures squeezed,", bad, "failed", flush=True)
