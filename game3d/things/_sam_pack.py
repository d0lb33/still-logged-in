"""Sam's body into the game's own format. First his head for the shade: python3 things/_sam_pack.py seat head; then the shade: Blender -b --factory-startup -P things/_sam_pack.py -- seat|stand|look
then the pack:                              /opt/miniconda3/bin/python3 things/_sam_pack.py seat|stand|look          -> packs/city/things/sam_POSE and sam_POSE_light"""
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]; WHO = next((a[4:] for a in sys.argv if a.startswith("who=")), os.environ.get("WHO", "sam")); WORK = ROOT / "build/wardrobe" / ("" if WHO == "sam" else WHO); PACKS = Path(os.environ.get("PACKS", ROOT / "packs/city/things"));      # PACKS=elsewhere while somebody builds the app from packs/
PARTS = ("jacket", "trousers", "bits", "hands"); SHEET = 2048
TILE = dict(jacket=(0, 0), trousers=(0.5, 0), bits=(0, 0.5), hands=(0.5, 0.5)); PLAIN = (2052 + 256 * np.arange(4) + 125) / 4096, (1900 + 125) / 4096
on_sheet = lambda n, l: np.asarray(l) * 0.488 + 0.002 + TILE[n]


def shade(pose):
    """How much of a white sky reaches each place on him, with the seat under him and his head on."""
    import bpy
    sys.path.insert(0, str(ROOT / "things")); O = WORK / "out" / pose; bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; S = C.scene
    def mesh(n, V, F, l=None):
        d = bpy.data.meshes.new(n); F = np.asarray(F, np.int32); d.vertices.add(len(V)); d.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); d.loops.add(F.size); d.loops.foreach_set("vertex_index", F.ravel()); d.polygons.add(len(F)); d.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * 3); d.update(calc_edges=True)
        if l is not None: d.uv_layers.new(name="Light").data.foreach_set("uv", np.asarray(l, np.float32)[F.ravel()].ravel()); d.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        o = bpy.data.objects.new(n, d); S.collection.objects.link(o); return o
    def matte(n, c): m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); b, u = t.nodes.new("ShaderNodeBsdfDiffuse"), t.nodes.new("ShaderNodeOutputMaterial"); b.inputs[0].default_value = (c, c, c, 1); t.links.new(b.outputs[0], u.inputs[0]); return m
    dull = matte("dull", 0.25)
    if pose == "seat": d = np.load(WORK / "coarse_seat_a.npz"); mesh("seat", d["seat1"], d["seatT"]).data.materials.append(dull)      # the seat only: what each window of the car sends a sitting man the game works out itself (cabinSees in Engine/Cabin.h)
    else: mesh("ground", [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [(0, 1, 2), (0, 2, 3)]).data.materials.append(dull)
    h = np.load(O / "head.npz"); mesh("head", h["V"], h["F"]).data.materials.append(dull)
    S.render.engine = "CYCLES"; p = C.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
    for q in p.devices: q.use = q.type == "METAL"
    S.cycles.device, S.cycles.samples, S.cycles.use_denoising = "GPU", 512, False; S.cycles.max_bounces = S.cycles.diffuse_bounces = 3; w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); bk = S.render.bake; bk.margin, bk.margin_type, bk.use_pass_color = 6, "EXTEND", False
    for level in ("full", "light"):
        Z = np.load(O / f"{level}.npz"); im = bpy.data.images.new("shade", SHEET, SHEET, float_buffer=True, alpha=False); im.colorspace_settings.name = "Non-Color"; white = matte("white" + level, 0.6); x = white.node_tree.nodes.new("ShaderNodeTexImage"); x.image = im; white.node_tree.nodes.active = x; obs = []
        for n in PARTS:
            if n + "|P" in Z.files: o = mesh(level + n, Z[n + "|P"], Z[n + "|F"], on_sheet(n, Z[n + "|l"])); o.data.materials.append(white); o.data.normals_split_custom_set_from_vertices(Z[n + "|N"].tolist()); obs.append(o)
        place = None
        while place is None:                                   # one of the machine's turns at the light oven, as in tools/turn.sh
            for i in range(1, 5):
                try: os.mkdir(ROOT / f"build/.bake-{i}"); place = ROOT / f"build/.bake-{i}"; break
                except FileExistsError: pass
            else: time.sleep(0.5)
        try:
            for i, o in enumerate(obs): bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); C.view_layer.objects.active = o; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=i == 0, margin=6)
        finally: os.rmdir(place)
        a = np.empty(SHEET * SHEET * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(SHEET, SHEET, 4)[..., 0]; a = np.nan_to_num(a)
        for n in PARTS: x, y = (on_sheet(n, (1.012, 0.02)) * SHEET).astype(int); a[y - 6:y + 7, x - 6:x + 7] = 0.20      # the insides of hems
        q = a[:SHEET // 2, :SHEET // 2]; mid = np.median(q[q > 0.02])
        for u in PLAIN[0]: x, y = (on_sheet("bits", (u, PLAIN[1])) * SHEET).astype(int); a[y - 40:y + 41, x - 40:x + 41] = mid      # metal has no room of its own on the sheet: it gets what the jacket gets
        np.save(O / f"shade_{level}.npy", a); ou = bpy.data.images.new("out", SHEET, SHEET, float_buffer=True, alpha=False); ou.colorspace_settings.name = "Non-Color"; r = np.ones((SHEET, SHEET, 4), np.float32); r[..., :3] = np.clip(a, 0, 4)[..., None]; ou.pixels.foreach_set(r.ravel()); ou.filepath_raw, ou.file_format = str(O / f"shade_{level}.exr"), "OPEN_EXR"; ou.save(); print("shade", level, "middle", np.median(a[a > 0]).round(3), "most", a.max().round(3), flush=True)
        for o in obs: bpy.data.objects.remove(o)


def head(pose):
    """His plain head and neck in this pose, so they throw their shade on the collar (Blender's own python cannot run the body code)."""
    sys.path.insert(0, str(ROOT / "things"))
    import _sam_drape as D
    P, T = D.neck_skin("seat a" if pose == "seat" else pose, top=9)            # his real head and neck, from people/
    if pose != "seat":                                      # and the hand that holds the phone
        H, F, z = np.load(WORK / f"hands_{pose}.npz")["R"], D.hand_faces(), np.load(D.S.HANDOUT / f"rig_{D.S.HANDS}.npz")["V"][:, 2]; F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); F = F[z[F].min(1) > -30]; T = np.vstack([T, F + len(P)]); P = np.vstack([P, H])
    np.savez(WORK / "out" / pose / "head.npz", V=P, F=T)



def squeeze(src, out, block, mips=10, colour=False, half=False):
    from PIL import Image
    if half: im = Image.open(src); t = Path(src).with_name(Path(src).stem + "-half.png"); im.resize((im.width // 2, im.height // 2), Image.BOX).save(t); src = t
    subprocess.run(["xcrun", "TextureConverter", f"--compression_format={block}", "--compression_quality=Normal", f"--max_mipmaps={mips}", "--mipmap_filter=Box", "--wrap_mode=Clamp", *(("--srgb_format", "--gamma_in=sRGB", "--gamma_out=sRGB") if colour else ("--channel_weighting=Linear",)), "--alpha_mode=Preserve", f"--output={out}", str(src)], check=True, stdout=subprocess.DEVNULL)


def pack(pose):
    from PIL import Image
    O = WORK / "out" / pose; made = Path(tempfile.mkdtemp(prefix="making-", dir=WORK)); mix = dict(jacket=("ASTC4x4", "ASTC4x4"), trousers=("ASTC6x6", "ASTC6x6"), bits=("ASTC6x6", "ASTC6x6"), hands=("ASTC6x6", "ASTC4x4"))
    for level in ("full", "light"):
        name = f"{WHO}_{pose}" + ("_light" if level == "light" else ""); out = made / name; out.mkdir(); Z = np.load(O / f"{level}.npz"); vb, ib, parts, mats, nv, ni = [], [], [], {}, 0, 0
        for n in PARTS:
            if n + "|P" not in Z.files: continue
            P, N, t, l, F = (Z[f"{n}|{k}"] for k in "PNtlF"); r = np.zeros(len(P), np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<f4", 2), ("l", "<u2", 2)])); r["p"], r["t"] = P, t; r["n"][:, :3] = np.clip(np.round(N * 127), -127, 127); r["l"] = np.clip(np.round(on_sheet(n, l) * 65535), 0, 65535); vb.append(r); ib.append(F.astype("<u4") + nv); parts.append(dict(reach=0, node="", mat=WHO.capitalize() + " " + n, first=ni, count=F.size, lo=P.min(0).round(3).tolist(), hi=P.max(0).round(3).tolist())); nv += len(P); ni += F.size
            for k, block in zip("cs", mix[n]): squeeze(O / f"{n}-{k}.png", out / f"{n}-{k}.ktx", block, colour=k == "c", half=level == "light")
            mats[WHO.capitalize() + " " + n] = dict(kind="solid", c=f"things/{name}/{n}-c.ktx", s=f"things/{name}/{n}-s.ktx", color=[1, 1, 1], rough=[0, 1], metal=1 if n == "bits" else 0, metalmap=n == "bits", normal=1, coat=0, sheen=0, mirror=0, emit=None)
        (out / "room.mesh").write_bytes(struct.pack("<II", nv, ni) + np.concatenate(vb).tobytes() + np.concatenate(ib).tobytes())
        subprocess.run(["xcrun", "TextureConverter", "--compression_format=ASTC6x6_HDR", "--compression_quality=Normal", "--max_mipmaps=5", "--mipmap_filter=Box", "--wrap_mode=Clamp", f"--output={out / 'light.ktx'}", str(O / f"shade_{level}.exr")], check=True, stdout=subprocess.DEVNULL)
        grey = made / "grey.png"; Image.new("RGB", (64, 64), (128, 128, 128)).save(grey); [squeeze(grey, out / k, "ASTC6x6", 4) for k in ("way.ktx", "vary.ktx")]
        meta = dict(name=f"things/{name}", layers=["white", "lamps", "brake", "blink"], exposure=0.3, kelvin=4100, air=[0.01, 0.012, 0.016], haze=0, doors=[], uses=[], spots={}, sounds=[], probes=[dict(at=[0, 0, 1], lo=[-3, -3, 0], hi=[3, 3, 3])], walks=[], mirrors=[], blocks=[], thing=name, nodes={})
        (out / "room.json").write_text(json.dumps(dict(meta=meta, mats=mats, parts=parts))); to = PACKS / name; old = WORK / "old" / f"{name}-{time.strftime('%m%d-%H%M%S')}"; old.parent.mkdir(exist_ok=True)      # the one before is kept there: clear it out by hand now and then
        if to.exists(): to.rename(old)
        out.rename(to); size = sum(f.stat().st_size for f in to.iterdir()); print(name, nv, "points", ni // 3, "triangles", round((to / "room.mesh").stat().st_size / 1e6, 1), "MB mesh", round((size - (to / "room.mesh").stat().st_size) / 1e6, 1), "MB pictures")
    (made / "grey.png").unlink(); made.rmdir()


if __name__ == "__main__":
    os.environ["WHO"] = WHO; sys.argv = [a for a in sys.argv if not a.startswith("who=")]
    shade(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else head(sys.argv[1]) if "head" in sys.argv else pack(sys.argv[1])
