"""The bare shape of the cat in a pose of the game, in clay.   Blender -b --factory-startup -P life/posed.py -- TOOL OUT.png sit|crouch|stand"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, bpy, cat as K
from shape import *
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; R = K.poses(a[0]); bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; sc = C.scene; f0 = K.body()
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.show_cavity = True; sc.display.shading.show_shadows = True; sc.display.shading.color_type = "OBJECT"; sc.render.resolution_x, sc.render.resolution_y = 620, 720
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70; bpy.ops.mesh.primitive_plane_add(size=3); C.object.color = (.25, .25, .27, 1)
for pose in a[2:]:
    Q, P = R[pose]; F = f0.posed(K.S, Q, P, {n: K.HEAD for n in K.SKULL}, K.extra(pose)); xs, ys, zs = np.arange(-.13, .13, .0024), np.arange(-.33, .42, .0024), np.arange(-.01, .46, .0024); v, q = nets(F.grid(xs, ys, zs), xs, ys, zs)
    m = bpy.data.meshes.new(pose); m.from_pydata(v.tolist(), [], q.tolist()); m.shade_smooth(); o = bpy.data.objects.new(pose, m); sc.collection.objects.link(o); o.color = (.72, .60, .48, 1); print(pose, "top", v[:, 2].max().round(3), "length", np.ptp(v[:, 1]).round(3), "low", v[:, 2].min().round(3))
    for view, at in dict(front=(0, -1.35, .30), three=(.95, -1.0, .34), side=(1.4, .02, .22), back=(-.8, 1.1, .40)).items():
        cam.location = at; cam.rotation_euler = (Vector((0, 0.0, .17)) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = a[1].replace(".png", f"_{pose}_{view}.png"); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o)
