"""Plain clay pictures of build/people/clay.npz, for judging shape. OUT=name VIEWS=front,side,... Blender -b --factory-startup -P people/look.py"""
import math, os
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
P = Path(__file__).resolve().parents[1] / "build/people"
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
def mesh(name, V, F, m):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); me.materials.append(m); return o
def paint(name, c, r=0.45, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (1, .3, .15); b.inputs["Subsurface Scale"].default_value = 0.004
    return m
d = np.load(P / os.environ.get("IN", "clay.npz")); clay = paint("clay", (0.42, 0.36, 0.32), 0.5); eye = paint("eye", (0.7, 0.7, 0.7), 0.1)
for k in d.files:
    if k == "V" or k.startswith("V_"): mesh(k, d[k], d["F" + k[1:]], clay)
if "NOEYE" not in os.environ:
    for q in (-1, 1): bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.012, location=(q * 0.0318, 0.013, 0)); bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(eye)
def lamp(at, w, size, c=(1, 1, 1)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = w; l.size = size; l.color = c; o = bpy.data.objects.new("l", l); o.location = at; o.rotation_euler = (Vector((0, .05, 0)) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
lamp((-0.7, -0.9, 0.7), 14, 0.35); lamp((1.2, -0.6, 0.1), 3.2, 0.8, (0.8, 0.9, 1)); lamp((0.5, 1.0, 0.6), 9, 0.4)
S.world = bpy.data.worlds.new("w"); S.world.use_nodes = True; S.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.055, 0.06, 1)
S.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
for x in pr.devices: x.use = x.type == "METAL"
S.cycles.device = "GPU"; S.cycles.samples = int(os.environ.get("SAMPLES", 32)); S.cycles.use_denoising = True; S.view_settings.view_transform = "AgX"
r = int(os.environ.get("RES", 900)); S.render.resolution_x, S.render.resolution_y = r, int(r * float(os.environ.get("ASPECT", 1.2)))
VIEW = dict(front=((0, -1.6, -0.02), (0, 0, -0.02), 160), q=((0.95, -1.25, 0.05), (0, 0.04, -0.02), 160), side=((1.6, 0.075, 0), (0, 0.075, -0.02), 150), under=((0.35, -1.3, -0.75), (0, 0.02, -0.04), 170), back=((-0.9, 1.4, 0.2), (0, 0.07, -0.02), 150),
            eye=((0.03, -0.7, 0.0), (0.0315, 0, 0.002), 420), eyeq=((0.55, -0.5, 0.03), (0.0315, 0, 0.002), 420), mouth=((0.05, -0.7, -0.06), (0, 0, -0.06), 330), nose=((0.25, -0.6, -0.25), (0, 0, -0.03), 330), ear=((0.9, -0.1, 0.0), (0.07, 0.085, -0.008), 330),
            four=((0.33, -3.2, -0.02), (0.33, 0, -0.02), 95), fourq=((2.2, -2.4, 0.02), (0.33, 0.04, -0.02), 95), hback=((0.15, 1.5, 0.12), (0.01, 0, 0.075), 165), hpalm=((0.1, -1.5, 0.12), (0.01, 0, 0.075), 165), hside=((1.45, 0.35, 0.2), (0.01, 0, 0.075), 165), htips=((0.3, 0.6, 0.55), (0.01, 0, 0.15), 200), hweb=((0.35, 0.9, 0.7), (0.01, 0, 0.09), 200))
names = os.environ.get("VIEWS", "front,q,side").split(",")
for n in names:
    e, a, l = VIEW[n]; c = bpy.data.cameras.new(n); c.lens = l; c.clip_start = 0.01; o = bpy.data.objects.new(n, c); o.location = e; o.rotation_euler = (Vector(a) - Vector(e)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o); S.camera = o
    S.render.filepath = str(P / f"look/{os.environ.get('OUT', 'clay')}_{n}.png"); bpy.ops.render.render(write_still=True)
