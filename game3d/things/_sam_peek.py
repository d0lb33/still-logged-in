"""Quick clay pictures while working. Blender -b --factory-startup -P things/_sam_peek.py -- OUT.png SCENE.npz view,view...   SCENE.npz: name|V, name|F, name|C (colour)
CLOSE=1 lights it with Cycles."""
import math, os, sys
import bpy, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; Z = np.load(a[1]); bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; S = C.scene
VIEW = dict(front=((0, -5, 1.0), (0, 0, 0.92), 2.0), left=((5, 0, 1.0), (0, 0, 0.92), 2.0), right=((-5, 0, 1.0), (0, 0, 0.92), 2.0), back=((0, 5, 1.0), (0, 0, 0.92), 2.0), q=((3, -4, 1.5), (0, 0, 0.92), 2.0), top=((0, -0.5, 3.4), (0, 0, 1.35), 0.8), bust=((1.6, -2.6, 2.1), (0, -0.02, 1.33), 0.7), bustl=((-1.6, -2.6, 2.1), (0, -0.02, 1.33), 0.7),
            sside=((4, -0.1, 1.2), (-0.36, -0.1, 0.80), 1.15), sfront=((-0.1, -4, 1.7), (-0.36, 0, 0.80), 1.15), sq=((2.4, -2.6, 2.2), (-0.36, -0.1, 0.80), 1.15), sback=((-0.36, 4, 1.4), (-0.36, 0, 0.80), 1.15), eye=((0.36, 0.18, 1.18), (-0.36, 0.02, 0.92), None), lap=((0.36, 0.18, 1.18), (-0.36, -0.08, 0.72), 0.0))
for k in Z.files:
    if not k.endswith("|V"): continue
    n = k[:-2]; V, F = Z[k], Z[n + "|F"]; d = bpy.data.meshes.new(n); d.vertices.add(len(V)); d.vertices.foreach_set("co", V.astype(np.float32).ravel()); m = F.shape[1]; d.loops.add(F.size); d.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); d.polygons.add(len(F)); d.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * m); d.update(calc_edges=True); d.validate(); d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), bool))
    o = bpy.data.objects.new(n, d); S.collection.objects.link(o); c = tuple(Z[n + "|C"]); t = bpy.data.materials.new(n); t.use_nodes = True; b = t.node_tree.nodes["Principled BSDF"]; b.inputs[0].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.55; t.diffuse_color = (*c, 1); d.materials.append(t)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_start = 0.02
r = int(os.environ.get("RES", 760)); S.render.resolution_x = S.render.resolution_y = r
if os.environ.get("CLOSE"):
    S.render.engine = "CYCLES"; p = C.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
    for d in p.devices: d.use = d.type == "METAL"
    S.cycles.device, S.cycles.samples, S.cycles.use_denoising = "GPU", 48, True; w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.28, 0.33, 1); m = Vector(eval(os.environ.get("MID", "(0,0,1.2)")))
    for p, e, s in (((-1.6, -2.0, 1.4), 90, 0.4), ((2.4, 0.4, 0.9), 45, 0.6), ((0.3, 2.4, 1.6), 70, 0.5)): l = bpy.data.lights.new("l", "AREA"); l.energy, l.size = e, s; o = bpy.data.objects.new("l", l); o.location = m + Vector(p); o.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
else: S.render.engine = "BLENDER_WORKBENCH"; h = S.display.shading; h.show_cavity, h.cavity_type, h.color_type, h.show_shadows = True, "BOTH", "MATERIAL", False
px = []
for v in a[2].split(","):
    e, t, s = VIEW[v]; cam.location = e; cam.rotation_euler = (Vector(t) - Vector(e)).to_track_quat("-Z", "Y").to_euler()
    if s: cam.data.type, cam.data.ortho_scale = "ORTHO", s
    else: cam.data.type, cam.data.lens = "PERSP", 20 if s is None else 32
    S.render.filepath = f"{a[0][:-4]}_{v}.png"; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(S.render.filepath); b = np.empty(r * r * 4, np.float32); i.pixels.foreach_get(b); px.append(b.reshape(r, r, 4)); os.remove(S.render.filepath)
b = np.concatenate(px, 1); i = bpy.data.images.new("o", b.shape[1], r); i.pixels.foreach_set(b.ravel()); i.filepath_raw, i.file_format = a[0], "PNG"; i.save()
