"""What the graphics chip will make of cat.beast, worked out here: skin on bones, the correction of the pose, the locks.   Blender -b --factory-startup -P life/packed.py -- TOOL OUT.png coat pose ..."""
import sys, json, struct; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, bpy, cat as K, pack as W
from shape import *
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; R = K.poses(a[0]); raw = (W.OUT / "cat.beast").read_bytes(); n = struct.unpack("<I", raw[4:8])[0]; J = json.loads(raw[8:8 + n]); o = 8 + n; N = J["points"]
dt = np.dtype([("p", "<i2", 3), ("n", "<i2", 2), ("l", "i1", 2), ("c", "u1", 4), ("uv", "<u2", 2), ("b", "u1", 4), ("w", "u1", 4), ("o", "u1"), ("m", "u1"), ("x", "<u2")]); D = np.frombuffer(raw, dt, N, o); I = np.frombuffer(raw, "<u4", J["indices"], o + N * 32); fx = np.dtype([("d", "<i2", 3), ("n", "<i2", 2), ("o", "u1"), ("x", "u1")]); Z = [np.frombuffer(raw, fx, N, o + N * 32 + len(I) * 4 + k * N * 12) for k in range(2)]
bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; sc = C.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.render.resolution_x, sc.render.resolution_y = 760, 860
Q_ = C.preferences.addons["cycles"].preferences; Q_.compute_device_type = "METAL"; Q_.get_devices(); [setattr(d, "use", d.type == "METAL") for d in Q_.devices]; sc.cycles.device = "GPU"
img = bpy.data.images.load(str(W.OUT / f"coat-{a[2]}.png")); im = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85; bpy.ops.mesh.primitive_plane_add(size=4); k = bpy.data.materials.new("f"); k.use_nodes = True; k.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.06, .06, .07, 1); C.object.data.materials.append(k)
for at, e, z, col in (((-0.9, -1.2, 1.2), 20, 0.5, (1, .88, .74)), ((1.2, -0.5, .8), 9, .7, (.75, .85, 1)), ((.2, 1.2, 1.0), 18, .4, (1, 1, 1))): l = bpy.data.lights.new("l", "AREA"); l.energy, l.size, l.color = e, z, col; ob = bpy.data.objects.new("l", l); sc.collection.objects.link(ob); ob.location = at; ob.rotation_euler = (Vector((0, 0, .18)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.06, .065, .08, 1)
mat = bpy.data.materials.new("coat"); mat.use_nodes = True; t = mat.node_tree; y = t.nodes.new("ShaderNodeVertexColor"); y.layer_name = "Col"; t.links.new(y.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"]); t.nodes["Principled BSDF"].inputs["Roughness"].default_value = .6
views = dict(front=((0, -1.6, .30), (0, 0, .18)), three=((1.05, -1.15, .36), (0, 0.02, .17)), side=((1.7, .03, .24), (0, .03, .17)), face=((.18, -.95, .42), (0, -.05, .30)))
for pose in a[3:]:
    Q, P = R[pose]; V = D["p"] * W.STEP; Nn = W.unocta(D["n"] / 32767)
    if pose != "stand": z = Z[J["poses"].index(pose)]; V = V + z["d"] * W.STEP; Nn = W.unocta(z["n"] / 32767)
    x, nn = K.skinned(V, Nn, D["b"], D["w"].astype(int), Q, P); objs = []
    for part, (first, count) in J["levels"][0].items():
        T = I[first:first + count].reshape(-1, 3); used, i = np.unique(T, return_inverse=True); v = x[used].copy(); u = D["uv"][used] / 65535; col = im[np.clip((u[:, 1] * img.size[1]).astype(int), 0, img.size[1] - 1), np.clip((u[:, 0] * img.size[0]).astype(int), 0, img.size[0] - 1), :3] ** 2
        if part == "eyes": col = np.tile(K.srgb("a9a13c"), (len(v), 1)); g = u * 2 - 1; col[np.hypot(g[:, 0] / .55, g[:, 1] / .66) < 1] = .003
        if part in ("locks", "whiskers"):
            e = v - Vector(views["three"][0]); s = np.cross(W.unocta(D["l"][used] / 127), e); s /= np.linalg.norm(s, axis=1, keepdims=True)
            if part == "locks": side = (D["x"][used] & 1) * 2. - 1; t_ = ((D["x"][used] >> 1) & 127) / 124.; v += s * (side * D["c"][used, 3] / 255 * .001 * 1.2 * (1 - t_) ** .8)[:, None]; col *= (0.75 + .45 * t_)[:, None]
            else: v += s * ((u[:, 0] * 2 - 1) * D["c"][used, 3] / 255 * .02)[:, None]; col = D["c"][used, :3] / 255.; col = col * col
        m = bpy.data.meshes.new(part); m.from_pydata(v.tolist(), [], i.reshape(-1, 3).tolist()); m.shade_smooth(); ob = bpy.data.objects.new(part, m); sc.collection.objects.link(ob); objs.append(ob); l = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); l.data.foreach_set("color", np.concatenate([col, np.ones((len(col), 1))], 1).astype(np.float32).ravel()); m.materials.append(mat)
    for name, (at, to) in views.items(): cam.location = at; cam.data.lens = 130 if name == "face" else 85; cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = a[1].replace(".png", f"_{pose}_{name}.png"); bpy.ops.render.render(write_still=True)
    for ob in objs: bpy.data.objects.remove(ob)
