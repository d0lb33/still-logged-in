"""Lighter copies of the stiff parts (head, hands, boots), keeping their picture places. Blender -b --factory-startup -P people/thin.py -> build/people/thin_NAME.npz   PERSON=NAME says who"""
import os, sys
from pathlib import Path
import bpy, numpy as np
sys.path.insert(0, str(Path(__file__).parent)); P = Path(__file__).resolve().parents[1] / "build/people"; NAME = os.environ["PERSON"]; o = {}; from describe import body


def thin(tag, V, F, UV, FT, want, keep=None):
    m = bpy.data.meshes.new(tag); u, i = np.unique(F, return_inverse=True); i = i.reshape(F.shape); m.from_pydata((V[u] * 10.0).tolist(), [], i.tolist()); m.validate(); m.update(); l = m.uv_layers.new(name="UVMap")
    l.data.foreach_set("uv", UV[FT].reshape(-1, 2).astype(np.float32).ravel() if UV is not None else np.zeros(len(l.data) * 2, np.float32))
    ob = bpy.data.objects.new(tag, m); bpy.context.collection.objects.link(ob); n = sum(len(p.vertices) - 2 for p in m.polygons)
    if want < n:
        d = ob.modifiers.new("d", "DECIMATE"); d.ratio = want / n
        if keep is not None: k_ = np.where(np.isin(u, keep))[0]; g_ = ob.vertex_groups.new(name="seam"); g_.add([int(x) for x in k_], 1.0, "REPLACE"); d.vertex_group = "seam"; d.vertex_group_factor = 1000; d.invert_vertex_group = True; print(tag, "keeps", len(k_), "points of the seam")          # where two parts meet both keep every point, or there is a slit between them
    d = ob.modifiers.new("t", "TRIANGULATE"); g = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(g).to_mesh(); e.calc_loop_triangles(); n = len(e.loop_triangles); T, L = np.zeros(n * 3, np.int32), np.zeros(n * 3, np.int32); e.loop_triangles.foreach_get("vertices", T); e.loop_triangles.foreach_get("loops", L); v = np.zeros(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", v); uv = np.zeros(len(e.loops) * 2, np.float32); e.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)[L]
    k = np.concatenate([T[:, None], np.round(uv * 8192)], 1); k, a, b = np.unique(k, axis=0, return_index=True, return_inverse=True); o[tag + "_V"], o[tag + "_UV"], o[tag + "_T"] = v.reshape(-1, 3)[T[a]] / 10.0, uv[a], b.reshape(-1, 3); print(tag, len(F) * 2, "->", n, "triangles,", len(a), "points"); bpy.data.objects.remove(ob)


k = np.load(P / f"{NAME}_rest.npz" if (P / f"{NAME}_rest.npz").exists() else P / f"{NAME}_cast.npz"); V = k["face_V"] * [0.001, -0.001, 0.001]; hide = np.load(P / f"coat/dressed_{NAME}_00.npz")["face_hide"]; f = k["neck_F"][~hide[k["neck_F"]].all(1)]
nk = ~hide[k["neck_F"]].all(1); seam = np.intersect1d(k["face_F"], k["neck_F"][nk])
for q, m in (("", 14000), ("2", 2600)): thin("face" + q, V, k["face_F"], k["uv"], k["face_FT"], m, None if q else seam)
for q, m in (("", 2200), ("2", 500)): thin("neck" + q, V, k["neck_F"][nk], k["uv2"], k["neck_FT"][nk], m, None if q else seam)
h = np.load(P / f"hand_{body()['hands']}.npz")
for n in "LR":
    d = np.load(P / f"coat/dressed_{NAME}_00.npz"); see = ~d[f"hand{n}_hide"][h["F"]].any(1); r = lambda a: a[:, ::-1] if n == "L" else a
    for q, m in (("", 5200), ("2", 700)): thin(f"hand{n}{q}", d[f"hand{n}_V"], r(h["F"])[see], h["UV"], r(h["FT"])[see], m)
    thin(f"nail{n}", d[f"hand{n}_NV"], r(h["NF"]), h["NT"], h["NF"] if False else r(h["NF"]), 320)
b = np.load(P / f"{body()['shoes']}.npz")
for p, m, m2 in (("upper", 4600, 500), ("sole", 3000, 260), ("lace", 1100, 0), ("loop", 80, 0)):
    thin("boot_" + p, b[p + "|V"], b[p + "|F"], None, None, m); m2 and thin("boot_" + p + "2", b[p + "|V"], b[p + "|F"], None, None, m2)
np.savez(P / f"thin_{NAME}.npz", **o)
