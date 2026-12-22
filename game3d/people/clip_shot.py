"""Draws the frames clip.py made, in one go. NAME=sam LIGHT=soft VIEWS=mouth RES=640 SAMPLES=24 FRAMES=dir PICS=dir Blender -b -P people/clip_shot.py"""
import sys
from pathlib import Path
import bpy, numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import cast_shot as C, shot as X; from shot import S, env
D = Path(env("FRAMES")); O = Path(env("PICS")); O.mkdir(parents=True, exist_ok=True); K = C.K; r = int(env("RES", 640)); X.setup(int(r * 0.8), r, int(env("SAMPLES", 24))); d = C.person(look=tuple(float(a) for a in env("LOOK", "12,-1").split(","))); l = env("LIGHT", "soft"); C.seat() if l == "seat" else X.light(l); X.camera(*C.VIEW[env("VIEWS", "face")], 14)
ob = {o.name: o for o in S.objects if o.type == "MESH"}; U = {"face": ("face_V", np.unique(np.vstack([d["face_F"], d["neck_F"]])))}
for a, b in (("teeth", "teeth"), ("gum", "gum"), ("mouth", "mouth"), ("tongue", "tongue"), ("wet run", "w_run"), ("wet drop", "w_drop"), ("wet hang", "w_hang")): U[a] = (b + "_V", np.unique(d[b + "_F"]))
for i in range(0, 91, int(env("STEP", 1))):
    f = np.load(D / f"{i:03d}.npz")
    for n, (k, u) in U.items(): ob[n].data.vertices.foreach_set("co", (f[k][u] * K).astype(np.float32).ravel()); ob[n].data.update()
    for n in ("beard", "brow", "lash", "stub"): h = bpy.data.objects[n].data; h.position_data.foreach_set("vector", f["s_" + n].astype(np.float32).ravel()); h.update_tag()
    S.render.filepath = str(O / f"{i:03d}.png"); bpy.ops.render.render(write_still=True)
