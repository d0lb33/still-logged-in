"""Pictures into what the chip reads. Shared by pack.py (rooms) and pack_city.py (the city and its vehicles). Runs inside Blender."""
import bpy, os, re, subprocess
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
TMP = HERE / "build" / "tmp"
TMP.mkdir(parents=True, exist_ok=True)
PACK = SURF = None
jobs = []


def into(pack):
    global PACK, SURF
    PACK, SURF = HERE / "packs" / pack, HERE / "packs" / pack / "materials"
    SURF.mkdir(parents=True, exist_ok=True)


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
KEEP = ("--alpha_mode=Preserve",)          # without it the converter writes alpha 1 everywhere: no holes in leaves, and every scan solid metal


def limit(tile):
    s = 512
    while s < 2048 and s < tile * 1100:
        s *= 2
    return s


queued = {}                                # picture -> (its place in jobs, size, cut): two materials may ask for one picture in the same run


def surface(key, color=None, normal=None, rough=None, size=2048, wrap="Repeat", cut=False, orm=None):
    """color -> key-c.ktx, normal+rough(+metal) -> key-s.ktx. Made once for the whole pack; the biggest size asked for wins."""
    key = re.sub(r"[^A-Za-z0-9_.-]", "_", key)
    cut = cut or wrap == "Clamp"                # one of our own sheets: solid things and cut-outs share it, and only the cut-outs look at its alpha
    out = {}
    for tag, need in (("c", color), ("s", normal or rough or orm)):
        if not need:
            continue
        f = SURF / f"{key}-{tag}.ktx"
        note = TMP / f"{PACK.name}-{key}-{tag}.size"
        out[tag] = f.name
        made = max(Path(p).stat().st_mtime for p in ((color,) if tag == "c" else (normal, rough, orm)) if p and Path(p).exists())
        if f.exists() and note.exists() and int(note.read_text()) >= size and f.stat().st_mtime >= made:
            continue
        if f in queued:
            i, was, holes = queued[f]
            if was >= size and (holes or not cut or tag == "s"):
                continue
            size, keep = max(size, was), cut or holes
            jobs[i] = None                                       # the better of the two takes its place
        else:
            keep = cut
        queued[f] = (len(jobs), size, keep)
        note.write_text(str(size))
        t = TMP / f"{key}-{tag}.png"
        if tag == "c":
            b = load(color, size)
            if not keep:
                b[..., 3] = 1
            save(b, t, False)
            squeeze(t, f, "ASTC6x6" if size > 512 else "ASTC5x5", 12, wrap, *SRGB, *(KEEP if keep else ()))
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
            squeeze(t, f, "ASTC6x6", 12, wrap, *LIN, *(KEEP if orm else ()))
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


def material(name, q, RAW, OUT, here, tag):
    """One material as the game reads it. here: the folder's path inside the pack, for pictures only this place has; tag keeps the working files apart."""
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
        save(b, TMP / f"{tag}-{safe}-c.png", False)
        save(load(s), TMP / f"{tag}-{safe}-s.png", False)
        squeeze(TMP / f"{tag}-{safe}-c.png", OUT / f"u-{safe}-c.ktx", "ASTC4x4", 10, "Clamp", *SRGB)
        squeeze(TMP / f"{tag}-{safe}-s.png", OUT / f"u-{safe}-s.ktx", "ASTC4x4", 10, "Clamp", *LIN, *KEEP)
        e.update(color=[1, 1, 1], rough=[0, 1], metal=1.0, metalmap=True, normal=1, c=f"{here}/u-{safe}-c.ktx", s=f"{here}/u-{safe}-s.ktx")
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
    return e


def run(q):
    """Each picture is made beside its place and moved in whole: the game may be reading the pack meanwhile."""
    out = Path([x for x in q if x.startswith("--output=")][0][9:])
    new = out.with_name(f".{os.getpid()}-{out.name}")
    r = subprocess.run([f"--output={new}" if x.startswith("--output=") else x for x in q], capture_output=True, text=True)
    code = r.returncode if new.exists() else 1
    if not code:
        os.replace(new, out)
    return out, code, (r.stdout + r.stderr)[-300:]


def finish():
    """Do all the squeezing that was asked for. Returns how many failed."""
    bad = 0
    for out, code, note in ThreadPoolExecutor(8).map(run, [j for j in jobs if j]):
        if code:
            bad += 1
            print("FAILED", out, note, flush=True)
    return bad
