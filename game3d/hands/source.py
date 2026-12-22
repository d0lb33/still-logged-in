"""Cut the left hands out of the CC0 bodies (Blender Studio, Human Base Meshes), with every sculpted level. Blender -b --factory-startup --disable-autoexec -P hands/source.py -> build/hands/src.npz
Both bodies share one topology, so one skeleton, one picture sheet and one set of corrections serve everybody."""
import sys
from pathlib import Path
import bpy, numpy as np
sys.path.insert(0, str(Path(__file__).parent)); from persons import ROOT, OUT
F = ROOT / "scans/people/bodies/files/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"
bpy.ops.wm.read_factory_settings(use_empty=True); o = {}
with bpy.data.libraries.load(str(F)) as (a, b): b.objects = ["GEO-body_female_realistic", "GEO-body_male_realistic"]
for x in bpy.data.objects:
    k = x.name.split("_")[1]; bpy.context.scene.collection.objects.link(x); x.location = x.rotation_euler = (0, 0, 0)
    for L in range(4):
        m = x.modifiers[0]; m.levels = m.render_levels = L; m.show_viewport = True; bpy.context.view_layer.update(); me = x.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n = len(me.vertices)
        V = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", V); P = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", P); I = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", I); U = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", U)
        print("L", k, L, n, np.unique(P, return_counts=True)); V = V.reshape(-1, 3); U = U.reshape(-1, 2)
        if L == 0: o[k + "_at"] = np.r_[0, np.cumsum(np.where(P == 4, 64, 48))[:-1]][P == 4]          # where each coarse face starts among the finest ones
        if (P == 4).all(): o[f"{k}{L}_F"], o[f"{k}{L}_U"] = I.reshape(-1, 4), U.reshape(-1, 4, 2)
        else: at = np.r_[0, np.cumsum(P)[:-1]]; q = at[P == 4]; o[f"{k}{L}_F"], o[f"{k}{L}_U"] = I[q[:, None] + np.arange(4)], U[q[:, None] + np.arange(4)]
        o[f"{k}{L}_V"] = V
OUT.mkdir(parents=True, exist_ok=True); np.savez(OUT / "src.npz", **o)
