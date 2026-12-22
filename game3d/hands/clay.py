"""Clay pictures. IN=file.npz (V_name, F_name in mm) VIEWS=back,palm,... NAMES=a,b Blender -b -P hands/clay.py -> build/hands/shots/OUT.png, one row a mesh"""
import os, sys, bpy, numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent)); from persons import OUT as P
env = os.environ.get; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; d = np.load(P / env("IN")); names = env("NAMES").split(","); R = int(env("RES", 700))
S.render.engine = "BLENDER_WORKBENCH"; s = S.display.shading; s.light = "MATCAP" if env("MAT") else "STUDIO"; s.studio_light = env("MAT") or "Default"; s.show_cavity = True; s.cavity_type = "BOTH"; s.show_shadows = bool(env("SHADOW")); S.display.render_aa = "16"; S.render.resolution_x = S.render.resolution_y = R; S.view_settings.view_transform = "Standard"
V_ = dict(back=(0, 1, 0), palm=(0, -1, 0), thumb=(1, 0, 0), little=(-1, 0, 0), q=(0.7, 0.7, 0.35), pq=(0.7, -0.7, 0.2), pl=(-0.6, -0.7, 0.3), top=(0.0, 0.35, 1), bl=(-0.7, 0.7, 0.2))
objs = {}
for n in names:
    V, F = d["V_" + n].astype(np.float32) * 0.001, d["F_" + n].astype(np.int32); me = bpy.data.meshes.new(n); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * F.shape[1]); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); o = bpy.data.objects.new(n, me); S.collection.objects.link(o); objs[n] = o
c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.clip_start = 0.001; co = bpy.data.objects.new("c", c); S.collection.objects.link(co); S.camera = co; rows = []
at = Vector([float(t) * 0.001 for t in env("AT", "0,0,80").split(",")]); c.ortho_scale = float(env("SIZE", 230)) * 0.001
for n in names:
    for m in objs: objs[m].hide_render = m != n
    row = []
    for v in env("VIEWS", "back,palm,thumb,q").split(","):
        w = Vector(V_[v]).normalized(); co.location = at + w * 0.5; co.rotation_euler = (-w).to_track_quat("-Z", "Y").to_euler()
        if v in ("back", "palm") and False: pass
        S.render.filepath = str(P / "shots/_t.png"); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(S.render.filepath); a = np.empty(R * R * 4, np.float32); im.pixels.foreach_get(a); row.append(a.reshape(R, R, 4)); bpy.data.images.remove(im)
    rows.append(np.concatenate(row, 1))
a = np.concatenate(rows[::-1], 0); im = bpy.data.images.new("o", a.shape[1], a.shape[0]); im.pixels.foreach_set(a.ravel()); im.filepath_raw = str(P / f"shots/{env('OUT')}.png"); im.file_format = "PNG"; im.save()
