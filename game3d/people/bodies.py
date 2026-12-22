"""List what is in the Human Base Meshes file, and pack the realistic body, hand and foot as arrays. Blender -b --factory-startup --disable-autoexec -P people/bodies.py"""
import sys
from pathlib import Path
import bpy, numpy as np
ROOT = Path(__file__).resolve().parents[1]; F = ROOT / "scans/people/bodies/files/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(F)) as (a, b): b.objects = [n for n in a.objects if "ealistic" in n]; print([n for n in a.objects])
o = {}
for x in bpy.data.objects:
    if x.type != "MESH": print(x.name, x.type); continue
    m = x.data; print(x.name, len(m.vertices), len(m.polygons), [round(v, 3) for v in x.dimensions], [y.type for y in x.modifiers], [l.name for l in m.uv_layers], len(m.shape_keys.key_blocks) if m.shape_keys else 0)
    if "Body" in x.name or "body" in x.name:
        V = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3); o[x.name + "|V"] = V; f = [list(p.vertices) for p in m.polygons]; o[x.name + "|F"] = np.array([q + q[-1:] * (4 - len(q)) for q in f if len(q) <= 4])
np.savez(ROOT / "build/people/bodies.npz", **o)
