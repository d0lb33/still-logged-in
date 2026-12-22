"""How light gets about inside the Halden. Run after tools/thing.sh halden (it reads the sheet that the bake laid out):
  Blender -b build/things/halden/scene.blend -P art/halden_light.py -- OUT_FOLDER [SIZE] [SAMPLES]
Writes OUT/cabin-a.ktx (red: through the windscreen, green: through the driver's windows, blue: through the passenger's)
   and OUT/cabin-b.ktx (red: through the back window, green: the roof lamp, blue: the instruments), each with its bounces, as if the source had brightness one.
Also OUT/cabin.json: the panes as flat shapes, for lamps that shine in."""
import json, math, struct, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "blender"))
import squeeze as Q
from squeeze import HERE, TMP, load, save, squeeze
a = sys.argv[sys.argv.index("--") + 1:]
OUT, SIZE, N = Path(a[0]).resolve(), int(a[1]) if len(a) > 1 else 2048, int(a[2]) if len(a) > 2 else 160
IN = Path(bpy.data.filepath).parent
S, C = bpy.context.scene, bpy.context
S.render.engine = "CYCLES"; c = S.cycles
p = C.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
for d in p.devices: d.use = True
c.device = "GPU"; c.max_bounces = 5; c.diffuse_bounces = 4; c.use_denoising = False; c.sample_clamp_indirect = 4
w = bpy.data.worlds.new("Black"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0; S.world = w

raw = (IN / "room.mesh").read_bytes(); nv, ni = struct.unpack("<II", raw[:8])
vb = np.frombuffer(raw, dtype=[("p", "<f4", 3), ("n", "i1", 4), ("t", "<f4", 2), ("l", "<u2", 2)], count=nv, offset=8); ib = np.frombuffer(raw, "<u4", ni, 8 + nv * 28)
room = json.loads((IN / "room.json").read_text()); mats = room["mats"]
take = np.zeros(ni // 3, bool)
for q in room["parts"]:
    m = mats.get(q["mat"], {})
    if m.get("mirror") or q["mat"] in ("Mirror",): take[q["first"] // 3:(q["first"] + q["count"]) // 3] = True
f = ib.reshape(-1, 3)[take]; print("inside", len(f), "of", ni // 3)
no = vb["n"][:, :3].astype(np.float32); no /= np.maximum(np.linalg.norm(no, axis=1, keepdims=True), 1e-6)
co = vb["p"].astype(np.float32); co = co + no * 0.0008
d = bpy.data.meshes.new("Take"); d.vertices.add(nv); d.vertices.foreach_set("co", co.ravel())
d.loops.add(f.size); d.loops.foreach_set("vertex_index", f.astype(np.int32).ravel()); d.polygons.add(len(f)); d.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * 3); d.update(calc_edges=True)
d.uv_layers.new(name="Light").data.foreach_set("uv", (vb["l"][f.ravel()].astype(np.float32) / 65535).ravel())
d.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); d.normals_split_custom_set(no[f.ravel()].tolist())
take_ = bpy.data.objects.new("Take", d); S.collection.objects.link(take_)
for k in ("camera", "diffuse", "glossy", "transmission", "volume_scatter", "shadow"): setattr(take_, "visible_" + k, False)
white = bpy.data.materials.new("White"); white.use_nodes = True; t = white.node_tree; t.nodes.clear()
b, e, im = t.nodes.new("ShaderNodeBsdfDiffuse"), t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeTexImage")
b.inputs[0].default_value = (1, 1, 1, 1); t.links.new(b.outputs[0], e.inputs[0]); t.nodes.active = im; d.materials.append(white)


def lum(q): return max(0.004, 0.3 * q[0] + 0.59 * q[1] + 0.11 * q[2])
def plain(name, value=None, emit=None, inward=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); end = t.nodes.new("ShaderNodeOutputMaterial")
    if emit is None:
        b = t.nodes.new("ShaderNodeBsdfDiffuse"); b.inputs[0].default_value = (value, value, value, 1); t.links.new(b.outputs[0], end.inputs[0]); return m
    s, g, k = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeVectorMath")
    k.operation = "DOT_PRODUCT"; k.inputs[1].default_value = inward; t.links.new(g.outputs["Normal"], k.inputs[0])
    # which way the ray looks at it: only the side toward the cabin shines
    v = t.nodes.new("ShaderNodeVectorMath"); v.operation = "DOT_PRODUCT"; v.inputs[1].default_value = inward; t.links.new(g.outputs["Incoming"], v.inputs[0])
    st = t.nodes.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0; t.links.new(v.outputs["Value"], st.inputs[0])
    s.inputs[0].default_value = (*emit, 1); t.links.new(st.outputs[0], s.inputs[1]); t.links.new(s.outputs[0], end.inputs[0]); return m


grey = {}
panes = {}
objs = [o for o in S.objects if o.type == "MESH" and o is not take_]
for o in objs:
    for i, s in enumerate(o.material_slots):
        q = mats.get(s.material.name, {}); n = s.material.name
        if n == "Car glass": panes.setdefault(o.name, o); continue
        if q.get("kind") in ("glass", "glow"): o.hide_render = o.hide_render or q["kind"] == "glass"
        if n not in grey:
            f_ = q.get("files") or {}; col = q.get("color") or [0.05] * 3
            if q.get("files", {}).get("color") and not q.get("own"): col = [min(0.8, v * 0.36 if v > 0 else v) for v in col] if "halden_" in str(q["files"]["color"]) else [0.05] * 3
            if q.get("own"): col = [0.35] * 3 if "ictures" in n or "papers" in n else [0.02] * 3
            grey[n] = plain("g " + n, min(0.6, lum(col)))
        s.link = "OBJECT"; s.material = grey[n]
MID = Vector((0, 0.2, 1.0)); shapes = {}
for n, o in panes.items():
    v = np.array([o.matrix_world @ q.co for q in o.data.vertices]); ce = v.mean(0); u_, s_, vt = np.linalg.svd(v - ce, full_matrices=False); nn = Vector(vt[2])
    if nn.dot(MID - Vector(ce)) < 0: nn = -nn
    k = "front" if n.startswith("Windscreen") else "back" if n.startswith("Back") else "left" if ce[0] > 0 else "right"
    o["key"] = k; o["in"] = list(nn); shapes[n] = dict(key=k, center=[round(float(x), 4) for x in ce], inward=[round(x, 4) for x in nn], lo=[round(float(x), 4) for x in v.min(0)], hi=[round(float(x), 4) for x in v.max(0)])


def dress(key):
    for n, o in panes.items():
        col = key.get(o["key"], (0, 0, 0)); m = plain("w", emit=col, inward=tuple(o["in"]))
        for s in o.material_slots: s.link = "OBJECT"; s.material = m


def bake():
    pic = bpy.data.images.new("sheet", SIZE, SIZE, float_buffer=True); pic.colorspace_settings.name = "Non-Color"; im.image = pic
    for x in C.selected_objects: x.select_set(False)
    take_.select_set(True); C.view_layer.objects.active = take_; c.samples = N; S.render.bake.use_selected_to_active = False
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=True, margin=4, margin_type="EXTEND")
    o = np.empty(SIZE * SIZE * 4, np.float32); pic.pixels.foreach_get(o); im.image = None; bpy.data.images.remove(pic); return o.reshape(SIZE, SIZE, 4)[..., :3]


def clean(x):
    i = bpy.data.images.new("n", SIZE, SIZE, float_buffer=True); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(np.dstack([x, np.ones((SIZE, SIZE), np.float32)]).astype(np.float32).ravel()); i.filepath_raw, i.file_format = str(IN / "raw/_cab.exr"), "OPEN_EXR"; i.save(); bpy.data.images.remove(i)
    tr = bpy.data.node_groups.new("Clean", "CompositorNodeTree"); tr.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    n, dn, en = tr.nodes.new("CompositorNodeImage"), tr.nodes.new("CompositorNodeDenoise"), tr.nodes.new("NodeGroupOutput")
    n.image = bpy.data.images.load(str(IN / "raw/_cab.exr"), check_existing=False); n.image.colorspace_settings.name = "Non-Color"
    tr.links.new(n.outputs[0], dn.inputs["Image"]); tr.links.new(dn.outputs[0], en.inputs[0])
    if not S.camera: cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam
    hid = [o for o in S.objects if not o.hide_render]
    for o in hid: o.hide_render = True
    S.compositing_node_group, S.render.use_compositing = tr, True; r = S.render; r.resolution_x = r.resolution_y = SIZE; r.resolution_percentage = 100
    r.image_settings.file_format, r.image_settings.color_depth = "OPEN_EXR", "32"; r.filepath = str(IN / "raw/_cab_clean.exr"); r.engine = "BLENDER_WORKBENCH"; bpy.ops.render.render(write_still=True); r.engine = "CYCLES"; S.compositing_node_group = None
    for o in hid: o.hide_render = False
    bpy.data.node_groups.remove(tr); return load(IN / "raw/_cab_clean.exr")[..., :3]


print("panes", json.dumps(shapes, indent=0))
dress(dict(front=(1, 0, 0), left=(0, 1, 0), right=(0, 0, 1)))
A = clean(bake())
# back window red, roof lamp green, instruments blue
dress(dict(back=(1, 0, 0)))
for o in objs:
    if o.name.startswith("Roof lamp lens"):
        for s in o.material_slots: s.material = plain("dome", emit=(0, 60.0, 0), inward=(0, 0, -1))
        o.visible_shadow = True
    if o.name.split(".")[0] in ("Dial speedo", "Dial rev", "Dial small", "Clock", "Picture") and o.data.materials and "dials" in o.data.materials[0].name:
        nn = (o.matrix_world.to_3x3() @ o.data.polygons[0].normal).normalized()
        for s in o.material_slots: s.material = plain("dial", emit=(0, 0, 1.0), inward=tuple(nn if nn.y > 0 else -nn))
B = clean(bake())
OUT.mkdir(parents=True, exist_ok=True)
for name, x in (("cabin-a", A), ("cabin-b", B)):
    print(name, "mean", x.reshape(-1, 3).mean(0), "99%", np.percentile(x.reshape(-1, 3), 99, axis=0))
    q = np.dstack([np.clip(x, 0, 8), np.ones((SIZE, SIZE), np.float32)]); save(q, TMP / f"{name}.exr", True); squeeze(TMP / f"{name}.exr", OUT / f"{name}.ktx", "ASTC6x6_HDR", 5, "Clamp")
print("failed", Q.finish()); (OUT / "cabin.json").write_text(json.dumps(dict(panes=shapes, glasses=room["meta"].get("glasses", {}), moves=room["meta"].get("moves", {})), indent=1)); print("CABIN LIGHT DONE")
