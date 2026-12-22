"""The Marlow on the night of the fire: the same building, dark, under a floodlight. SCENE_ONLY=1 Blender -b --factory-startup -P fire_photo.py"""
import os, runpy, sys
from pathlib import Path
import bpy
ROOT = Path(__file__).resolve().parents[1]
LOOK = ROOT.parent / "films" / "look"
os.environ["SCENE_ONLY"] = "1"
sys.path.insert(0, str(LOOK))
ns = runpy.run_path(str(LOOK / "marlow_front.py"))
S = bpy.context.scene
for o in list(bpy.data.objects):
    n = o.name.split(".")[0]
    if n in ("Letters", "Rain", "Splashes", "Post", "Filament", "Curtain") or o.type == "LIGHT":
        bpy.data.objects.remove(o)
for m in bpy.data.materials:
    for n in (m.node_tree.nodes if m.node_tree else []):
        k = "Emission Strength" if n.type == "BSDF_PRINCIPLED" else "Strength" if n.type == "EMISSION" else None
        if k and not m.name.startswith("Room"):
            for l in list(n.inputs[k].links):
                m.node_tree.links.remove(l)
            n.inputs[k].default_value = 0
def spot(at, aim, watts, deg):
    d = bpy.data.lights.new("Flood", "SPOT")
    d.energy, d.spot_size, d.spot_blend, d.shadow_soft_size = watts, deg, 0.5, 0.12
    o = ns["put"](d, "Flood", at)
    o.rotation_euler = (ns["Vector"](aim) - o.location).to_track_quat("-Z", "Y").to_euler()
spot((-11, -13, 3.2), (0.5, -1, 3.4), 9000, 0.95)
spot((9, -16, 1.0), (2, 0, 2.0), 1500, 0.7)
import lib
lib.setup(1500, 1125, 160, 100, 0.0)
S.view_settings.use_white_balance = False
lib.camera((5.4, -15.5, 1.65), (-0.6, 0, 3.6), 30, 8)
S.render.image_settings.file_format = "PNG"
S.render.filepath = str(ROOT / "build" / "fire_raw.png")
bpy.ops.render.render(write_still=True)
