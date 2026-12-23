"""Plain clay look at a fallen set of clothes. POSE=stride Blender -b --factory-startup -P people/cloth/peek.py"""
import os, sys, math
from pathlib import Path
import bpy, numpy as np
AT = os.environ.get("AT"); R = Path(__file__).resolve().parents[2]; d = dict(np.load(R / f"build/people/coat/{os.environ.get('KIND', 'coarse')}_{os.environ['POSE']}.npz"))
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices(); [setattr(x, "use", True) for x in p.devices]; S.cycles.device = "GPU"; S.cycles.samples = 24; S.cycles.use_denoising = True; S.view_settings.view_transform = "Standard"
def mesh(n, P, T, c):
    m = bpy.data.meshes.new(n); m.from_pydata(P.tolist(), [], T.tolist()); m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), bool)); o = bpy.data.objects.new(n, m); S.collection.objects.link(o); q = bpy.data.materials.new(n); q.use_nodes = True; q.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1); q.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7; m.materials.append(q); return o
if AT:
    i = int(AT); [d.update({g + "_x": d[g + "_loop"][i]}) for g in ("trousers", "shirt", "jacket")]; d["body"] = d["body_loop"][i]
NAME = os.environ["POSE"].removeprefix("walk_").split("_idle")[0]; OUT = os.environ.get("OUT", "peek"); rest = R / f"build/people/{NAME}_rest.npz"
mesh("body", d["body"], d["bodyT"], (.45, .40, .38))
if AT and rest.exists():                                                  # their own head, where the walk has it
    os.environ["PERSON"] = NAME; sys.path[:0] = [str(R / "people"), str(R / "people/cloth")]; import _j_rig as J_; k = np.load(rest); w = np.load(R / f"build/people/{os.environ['POSE']}.npz"); V = k["face_V"] * [.001, -.001, .001] + J_.EYES; mesh("face", (V - J_.REST["skull"]) @ w["R_head"][i].T + w["J_skull"][i], k["face_F"], (.5, .4, .36))
for g, c in (("trousers", (.18, .25, .42)), ("shirt", (.6, .6, .6)), ("jacket", (.34, .37, .22))): o = mesh(g, d[g + "_x"], d[g + "_T"], c); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = .002; s.offset = 1
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .38, .42, 1); S.world = w; w.node_tree.nodes["Background"].inputs[1].default_value = .5
l = bpy.data.lights.new("l", "AREA"); l.energy = 90; l.size = .8; lo = bpy.data.objects.new("l", l); lo.location = (-1.6, 1.0, 2.6); from mathutils import Vector; lo.rotation_euler = (Vector((0, 0, 1)) - lo.location).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(lo); l2 = l.copy(); l2.energy = 60; o2 = bpy.data.objects.new("l2", l2); o2.location = (1.8, -1.6, 2.2); o2.rotation_euler = (Vector((0, 0, 1)) - o2.location).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o2)
S.render.resolution_x, S.render.resolution_y = 520, 1000; c = bpy.data.cameras.new("c"); c.lens = 85; co = bpy.data.objects.new("c", c); S.collection.objects.link(co); S.camera = co; I = []
for i, a in enumerate((90, 45, 0, -90)): a = math.radians(a); co.location = (5.0 * math.cos(a), 5.0 * math.sin(a), 1.25); co.rotation_euler = (Vector((0, 0, .85)) - co.location).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = str(R / f"build/people/coat/{OUT}{i}.png"); bpy.ops.render.render(write_still=True)
