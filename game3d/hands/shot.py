"""Lit pictures of the hands. POSE=file.npz (from hands/still.py; TURN=180 shows the back, TURN=0 the palm) LIGHT=soft,harsh,night VIEWS=back,knuck,nails,side Blender -b --factory-startup -P hands/shot.py -> build/hands/shots/OUT_light_view.png
Also the kit other pictures use: mesh, skin, cloth, lamp, camera, setup."""
import math, os, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).parent)); from persons import ROOT, OUT as P
MAPS = P / "maps"; env = os.environ.get


def fresh(): bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene


def mesh(name, V, F, m, UV=None, smooth=True):
    """UV: one place for each corner of each face [f, k, 2], or one a point [n, 2]."""
    V, F = np.asarray(V, np.float32), np.asarray(F, np.int32); used, inv = np.unique(F, return_inverse=True); me = bpy.data.meshes.new(name); n = F.shape[1]; me.vertices.add(len(used)); me.vertices.foreach_set("co", V[used].ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", inv.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * n); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.full(len(F), smooth))
    if UV is not None: UV = np.asarray(UV, np.float32); me.uv_layers.new(name="UV").data.foreach_set("uv", (UV if UV.ndim == 3 else UV[F]).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if m: me.materials.append(m)
    return o


class Nodes:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes["Principled BSDF"]
    def add(s, kind, **k):
        n = s.t.nodes.new("ShaderNode" + kind)
        for a, v in k.items(): setattr(n, a, v)
        return n
    def link(s, a, b): s.t.links.new(a, b)
    def img(s, path, data=False): i = bpy.data.images.load(str(path), check_existing=True); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return s.add("TexImage", image=i, interpolation="Cubic" if data else "Linear").outputs[0]
    def set(s, **k):
        for a, v in k.items(): s.b.inputs[a.replace("_", " ")].default_value = v
    def math(s, op, a, b=None, c=None):
        n = s.add("Math", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: s.link(v, n.inputs[i])
        return n.outputs[0]


def skin(who, wet=0.0, bend="bend"):
    """Colour, shine and relief from the maps; the point attribute bend (0 straight .. 1 closed) trades one relief for the other."""
    n = Nodes("skin " + who); I = lambda t, d=True: n.img(MAPS / f"{who}_{t}.png", d); c = I("color", False); at = n.add("Attribute", attribute_name=bend).outputs["Fac"]
    h = n.add("Mix", data_type="FLOAT"); n.link(at, h.inputs[0]); n.link(I("height"), h.inputs[2]); n.link(I("bent"), h.inputs[3]); b = n.add("Bump"); b.inputs["Distance"].default_value = 0.002; b.inputs["Strength"].default_value = 1.0; n.link(h.outputs[0], b.inputs["Height"]); n.link(b.outputs[0], n.b.inputs["Normal"])
    t = n.math("MULTIPLY", I("tight"), at); pale = n.add("Mix", data_type="RGBA", blend_type="MULTIPLY"); n.link(n.math("MULTIPLY", t, 0.8), pale.inputs[0]); n.link(c, pale.inputs[6]); pale.inputs[7].default_value = (1.07, 1.12, 1.12, 1); n.link(pale.outputs[2], n.b.inputs["Base Color"])
    nail = I("nail"); r = I("rough"); n.link(n.math("MULTIPLY", r, 1 - 0.25 * wet), n.b.inputs["Roughness"]); n.set(Subsurface_Scale=0.0022, Subsurface_Radius=(1.0, 0.36, 0.20), IOR=1.40, Coat_Roughness=0.24 - 0.16 * wet, Coat_IOR=1.36); n.b.subsurface_method = "RANDOM_WALK_SKIN"; n.set(Subsurface_IOR=1.4, Subsurface_Anisotropy=0.7); n.link(n.math("SUBTRACT", 1.0, n.math("MULTIPLY", nail, 0.55)), n.b.inputs["Subsurface Weight"]); n.link(n.math("ADD", 0.10 + 0.7 * wet, n.math("MULTIPLY", nail, 0.12)), n.b.inputs["Coat Weight"]); n.link(b.outputs[0], n.b.inputs["Coat Normal"]); return n.m


def plain(name, c, rough=0.5, **k): n = Nodes(name); n.set(Base_Color=(*c, 1), Roughness=rough, **k); return n.m


def hand(who, V, name="hand", left=False, bend=None, m=None, to=None):
    """V: every point of the finest skin, in mm. to: 4 x 4 from the hand's millimetres to metres in the world."""
    d = np.load(P / f"rig_{who}.npz"); u = np.load(MAPS / f"{who}_uv.npz"); g = d["G"][u["keep"]]; k = lambda a: np.stack([a[:, :-1, :-1], a[:, :-1, 1:], a[:, 1:, 1:], a[:, 1:, :-1]], -1); F = k(g).reshape(-1, 4); q = u["uv"]; UV = np.stack([q[:, :-1, :-1], q[:, :-1, 1:], q[:, 1:, 1:], q[:, 1:, :-1]], 3).reshape(-1, 4, 2); V = np.asarray(V, float) * ([-1, 1, 1] if left else 1)
    if left: F, UV = F[:, ::-1], UV[:, ::-1]
    V = V * 0.001 if to is None else V @ np.asarray(to)[:3, :3].T + np.asarray(to)[:3, 3]; o = mesh(name, V, F, m or skin(who), UV)
    used = np.unique(F); a = o.data.attributes.new("bend", "FLOAT", "POINT"); a.data.foreach_set("value", (np.zeros(len(used)) if bend is None else np.asarray(bend)[used]).astype(np.float32)); return o


def lamp(at, w, size, c=(1, 1, 1), aim=(0, 0, 0.08), kind="AREA"):
    l = bpy.data.lights.new("l", kind); l.energy = w; l.color = c
    if kind == "AREA": l.size = size
    else: l.shadow_soft_size = size
    o = bpy.data.objects.new("l", l); o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o); return o


def light(kind):
    S = bpy.context.scene
    for o in [o for o in S.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
    w = S.world or bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; v = S.view_settings; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; v.exposure = 0.3; v.use_white_balance = False
    if kind == "soft": bg.inputs[0].default_value = (0.10, 0.11, 0.12, 1); lamp((-0.55, -1.0, 0.75), 11, 0.7, (1, 0.96, 0.92)); lamp((1.1, -0.7, 0.2), 2.2, 1.2, (0.85, 0.92, 1)); lamp((0.5, 0.9, 0.6), 7, 0.4)
    if kind == "harsh": bg.inputs[0].default_value = (0.02, 0.022, 0.025, 1); lamp((-0.95, -0.7, 0.75), 17, 0.05, (1, 0.95, 0.88)); lamp((0.9, 0.5, 0.4), 3, 0.3, (0.8, 0.9, 1))
    if kind == "night": bg.inputs[0].default_value = (0.004, 0.006, 0.009, 1); lamp((-0.9, -0.7, 1.3), 14, 0.16, (1.0, 0.50, 0.16)); lamp((1.0, -0.5, -0.05), 3.0, 0.7, (0.18, 0.55, 0.62)); lamp((0.7, 1.0, 0.7), 9, 0.3, (1.0, 0.62, 0.30))


def camera(e, a, l, stop=16, focus=None, sensor=36.0, up="Y"):
    c = bpy.data.cameras.new("c"); c.lens = l; c.sensor_width = sensor; c.clip_start = 0.01; c.dof.use_dof = stop is not None; c.dof.aperture_fstop = stop or 16; c.dof.focus_distance = focus or (Vector(e) - Vector(a)).length; o = bpy.data.objects.new("c", c); o.location = e; o.rotation_euler = (Vector(a) - Vector(e)).to_track_quat("-Z", up).to_euler(); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; return o


def setup(w, h, samples):
    S = bpy.context.scene; S.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
    for x in p.devices: x.use = x.type == "METAL"
    S.cycles.device = "GPU"; S.cycles.samples = samples; S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; S.render.resolution_x, S.render.resolution_y = w, h


def shoot(path): bpy.context.scene.render.filepath = str(path); bpy.ops.render.render(write_still=True); print("SHOT", path)


VIEW = dict(back=((0.0, -0.62, 0.10), (0, 0, 0.09), 105), knuck=((0.10, -0.40, 0.20), (0.0, 0, 0.115), 150), nails=((0.0, -0.36, 0.22), (0.0, 0.0, 0.155), 190), side=((0.5, -0.35, 0.16), (0, 0, 0.09), 100))

if __name__ == "__main__":
    S = fresh(); r = int(env("RES", 1100)); setup(int(r * float(env("ASPECT", 1.0))), r, int(env("SAMPLES", 96))); d = np.load(P / env("POSE", "pose.npz"), allow_pickle=True); k = math.radians(float(env("TURN", 180))); round_ = np.diag([0.001, 0.001, 0.001, 1.0]); round_[:2, :2] = np.array([[math.cos(k), -math.sin(k)], [math.sin(k), math.cos(k)]]) * 0.001
    for n in d["names"]: hand(str(d["WHO_" + n]), d["V_" + n], n, bool(d["left_" + n]) if "left_" + n in d else False, d["bend_" + n] if "bend_" + n in d else None, to=d["to_" + n] if "to_" + n in d else round_)
    for l in env("LIGHT", "soft").split(","):
        light(l)
        for v in env("VIEWS", "back").split(","): camera(*VIEW[v]); shoot(P / f"shots/{env('OUT', 'a')}_{l}_{v}.png")
