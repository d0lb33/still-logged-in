"""Quick look at the raw parts. Blender -b --factory-startup -P things/_sam_look.py -- OUT.png name..."""
import sys, bpy, numpy as np, math
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parents[1]; a=sys.argv[sys.argv.index("--")+1:]; Z=np.load(R/"art/sam_standin_parts.npz")
bpy.ops.wm.read_factory_settings(use_empty=True); C=bpy.context; S=C.scene
def add(n,V,F,col,rough=None,loc=(0,0,0),rot=0):
    d=bpy.data.meshes.new(n); d.from_pydata(V.tolist(),[],F.tolist()); d.polygons.foreach_set("use_smooth",[True]*len(d.polygons))
    at=d.color_attributes.new("C","FLOAT_COLOR","POINT"); at.data.foreach_set("color",np.c_[col,np.ones(len(V))].astype(np.float32).ravel())
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; v=t.nodes.new("ShaderNodeVertexColor"); v.layer_name="C"; t.links.new(v.outputs[0],b.inputs[0]); b.inputs["Roughness"].default_value=.42
    d.materials.append(m); o=bpy.data.objects.new(n,d); o.location=loc; o.rotation_euler=(0,0,rot); S.collection.objects.link(o); return o
def lamp(p,e,s,c=(1,1,1)):
    l=bpy.data.lights.new("l","AREA"); l.energy=e; l.size=s; l.color=c; o=bpy.data.objects.new("l",l); o.location=p; o.rotation_euler=(Vector((0,0,0))-Vector(p)).to_track_quat("-Z","Y").to_euler(); S.collection.objects.link(o)
if "head" in a:
    for i,r in enumerate((0,-.75,-1.57)): add("h",Z["head_V"],Z["head_F"],Z["head_C"],loc=(i*.27-.27,0,0),rot=r)
    eye,aim,lens=(0,-1.6,.0),(0,0,-.02),62
else:
    for i,k in enumerate(("lap","lap2","cup","ear","hold")):
        for j,r in enumerate((0,math.pi)): add(k,Z[f"hand_{k}_V"],Z["hand_F"],Z["hand_C"],loc=(i*.17-.34,0,-j*.3+.05),rot=r)
    eye,aim,lens=(0,1.6,.0),(0,0,-.02),50
lamp((-1,-1.2 if eye[1]<0 else 1.2,.8),18,.4); lamp((1.4,-.6 if eye[1]<0 else .6,.3),10,.8,(1,.7,.4)); 
w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.05,.06,.08,1)
c=bpy.data.cameras.new("c"); c.lens=lens; o=bpy.data.objects.new("c",c); o.location=eye; o.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat("-Z","Y").to_euler(); S.collection.objects.link(o); S.camera=o
S.render.engine="CYCLES"; p=C.preferences.addons["cycles"].preferences; p.compute_device_type="METAL"; p.get_devices()
for d in p.devices: d.use=True
S.cycles.device="GPU"; S.cycles.samples=32; S.cycles.use_denoising=True; S.view_settings.exposure=1; S.render.resolution_x,S.render.resolution_y=1400,650; S.render.filepath=a[0]; bpy.ops.render.render(write_still=True)
