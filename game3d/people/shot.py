"""Lit pictures of a head. NAME=hero LIGHT=soft,harsh,night VIEWS=face,q RES=1200 SAMPLES=128 Blender -b --factory-startup -P people/shot.py -> build/people/shots/OUT_light_view.png"""
import math, os, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent)); import eye as E
ROOT = Path(__file__).resolve().parents[1]; P, ART = ROOT / "build/people", ROOT / "art/people"; env = os.environ.get; NAME = env("NAME", "hero")
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; COL = S.collection


def mesh(name, V, F, m, UV=None, FT=None, smooth=True):
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); used, inv = np.unique(F, return_inverse=True); me = bpy.data.meshes.new(name); n = F.shape[1]; me.vertices.add(len(used)); me.vertices.foreach_set("co", V[used].ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", inv.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * n); me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", [smooth] * len(F))
    if UV is not None: me.uv_layers.new(name="UV").data.foreach_set("uv", np.asarray(UV, np.float32)[np.asarray(FT if FT is not None else F).ravel()].ravel())
    o = bpy.data.objects.new(name, me); COL.objects.link(o); me.materials.append(m); return o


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


def skin(name=NAME, wet=0.0, scale=0.0026, folds=None):
    n = Nodes("skin"); c = n.img(ART / f"{name}_color.png"); r = n.img(ART / f"{name}_rough.png", True); h = n.img(ART / f"{name}_height.png", True); b = n.add("Bump"); b.inputs["Distance"].default_value = 0.001; b.inputs["Strength"].default_value = 1.0; 
    for k, v in (folds or {}).items():                                                                                      # folds that come up with an expression, and the shade in them
        if v < 0.01: continue
        i = n.img(ART / f"{name}_crease_{k}.png", True); q = n.add("Math", operation="SUBTRACT"); n.link(i, q.inputs[0]); q.inputs[1].default_value = 0.5; a = n.add("Math", operation="MULTIPLY_ADD"); n.link(q.outputs[0], a.inputs[0]); a.inputs[1].default_value = v; n.link(h, a.inputs[2]); h = a.outputs[0]; s = n.add("Math", operation="MULTIPLY_ADD", use_clamp=True); n.link(q.outputs[0], s.inputs[0]); s.inputs[1].default_value = 0.9 * v; s.inputs[2].default_value = 1.0; m = n.add("VectorMath", operation="SCALE"); n.link(c, m.inputs[0]); n.link(s.outputs[0], m.inputs["Scale"]); c = m.outputs[0]
    n.link(h, b.inputs["Height"]); n.link(b.outputs[0], n.b.inputs["Normal"]); n.link(c, n.b.inputs["Base Color"]); n.link(r, n.b.inputs["Roughness"])
    n.set(Subsurface_Weight=1.0, Subsurface_Scale=scale, Subsurface_Radius=(1.0, 0.32, 0.16), IOR=1.40, Coat_Weight=0.12 + wet, Coat_Roughness=0.22, Coat_IOR=1.36); n.b.subsurface_method = "RANDOM_WALK_SKIN"; n.set(Subsurface_IOR=1.4, Subsurface_Anisotropy=0.7); n.link(b.outputs[0], n.b.inputs["Coat Normal"]); return n.m


def plain(name, c, rough=0.5, **k): n = Nodes(name); n.set(Base_Color=(*c, 1), Roughness=rough, **k); return n.m


def clear(name, rough, ior):
    """A clean skin of glass or water that mirrors on its outside and never darkens what is behind."""
    c = Nodes(name); g = c.add("BsdfGlossy"); g.inputs["Roughness"].default_value = rough; t = c.add("BsdfTransparent"); f = c.add("Fresnel"); f.inputs[0].default_value = ior; x = c.add("MixShader"); e = c.add("NewGeometry"); mu = c.add("Math", operation="MULTIPLY_ADD"); c.link(e.outputs["Backfacing"], mu.inputs[0]); mu.inputs[1].default_value = -1.0; mu.inputs[2].default_value = 1.0; m2 = c.add("Math", operation="MULTIPLY"); c.link(mu.outputs[0], m2.inputs[0]); c.link(f.outputs[0], m2.inputs[1]); c.link(m2.outputs[0], x.inputs[0]); c.link(t.outputs[0], x.inputs[1]); c.link(g.outputs[0], x.inputs[2]); c.link(x.outputs[0], c.t.nodes["Material Output"].inputs[0]); return c.m


def eyes(kind="hazel", look=(0.0, 0.0)):
    n = Nodes("ball"); n.link(n.img(ART / f"eye_{kind}.png"), n.b.inputs["Base Color"]); n.set(Roughness=0.45, Subsurface_Weight=0.25, Subsurface_Scale=0.002, Specular_IOR_Level=0.2)
    c = Nodes("cornea"); g = c.add("BsdfGlossy"); g.inputs["Roughness"].default_value = 0.03; t = c.add("BsdfTransparent"); f = c.add("Fresnel"); f.inputs[0].default_value = 1.376; x = c.add("MixShader"); g_ = c.add('NewGeometry'); mu = c.add('Math', operation='MULTIPLY_ADD'); c.link(g_.outputs['Backfacing'], mu.inputs[0]); mu.inputs[1].default_value = -1.0; mu.inputs[2].default_value = 1.0; m2 = c.add('Math', operation='MULTIPLY'); c.link(mu.outputs[0], m2.inputs[0]); c.link(f.outputs[0], m2.inputs[1]); c.link(m2.outputs[0], x.inputs[0]); c.link(t.outputs[0], x.inputs[1]); c.link(g.outputs[0], x.inputs[2]); c.link(x.outputs[0], c.t.nodes["Material Output"].inputs[0])
    wet = plain("tear", (0.8, 0.5, 0.45), 0.05, Transmission_Weight=0.6, IOR=1.33); flesh = plain("caruncle", (0.42, 0.17, 0.14), 0.30, Subsurface_Weight=0.8, Subsurface_Scale=0.002)
    (Vi, Fi), (Vo, Fo) = E.shapes(96)
    for q in (1, -1):
        a, b = math.radians(look[0] - 1.5 * q), math.radians(look[1]); R = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]); at = np.array([q * 31.8, -13.0, 0]); put = lambda V: ((V @ R.T) + at) * [1e-3, -1e-3, 1e-3]
        uv = np.stack([Vi[:, 0], Vi[:, 2]], 1) / (2 * E.SPAN) + 0.5; mesh("ball", put(Vi), Fi, n.m, uv); mesh("cornea", put(Vo), Fo, c.m)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(q * 0.0184, 0.0084, -0.0014)); o = bpy.context.object; o.scale = (0.0024, 0.0013, 0.0013); bpy.ops.object.shade_smooth(); o.data.materials.append(flesh)


def strands(name, P, r0, r1, col, rough=0.3, melanin=None, red=0.0, vary=0.15, taper=1.0):
    n, k = P.shape[:2]; h = bpy.data.hair_curves.new(name); h.add_curves([k] * n); h.position_data.foreach_set("vector", P.reshape(-1).astype(np.float32)); t = np.linspace(0, 1, k); rad = np.tile(r0 + (r1 - r0) * t**taper, n); a = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", rad.astype(np.float32)); o = bpy.data.objects.new(name, h); COL.objects.link(o)
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; T.nodes.remove(T.nodes["Principled BSDF"]); b = T.nodes.new("ShaderNodeBsdfHairPrincipled"); b.parametrization = "MELANIN" if melanin is not None else "COLOR"
    if melanin is not None: b.inputs["Melanin"].default_value = melanin; b.inputs["Melanin Redness"].default_value = red; b.inputs["Random Color"].default_value = vary
    else: b.inputs["Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough; b.inputs["Radial Roughness"].default_value = 0.35; b.inputs["Random Roughness"].default_value = 0.2; i = T.nodes.new("ShaderNodeHairInfo"); T.links.new(i.outputs["Random"], b.inputs["Random"]); T.links.new(b.outputs[0], T.nodes["Material Output"].inputs[0]); h.materials.append(m); return o


def person(name=NAME, hair=True):
    d = np.load(P / env("HEAD", "head.npz")); mesh("head", d["V"], d["F"], skin(name), d["UV"], d["FT"]); eyes(env("EYE", "hazel"))
    if hair: h = np.load(P / env("HAIR", "hero_hair.npz")); strands("hair", h["hair"], 4.2e-5, 2.0e-5, None, 0.24, float(env("MEL", 0.86)), 0.35, 0.25); strands("brow", h["brow"], 3.6e-5, 0.6e-5, None, 0.4, 0.72, 0.4); strands("lash", h["lash"], 4.2e-5, 0.4e-5, None, 0.3, 0.95); collar(); strands("stub", h["stub"], 3.4e-5, 2.2e-5, None, 0.35, 0.80, 0.3, 0.4)


def collar():
    """A wool coat's collar and a jumper's neck, so that no picture ends at a cut."""
    t = np.linspace(0, 2 * np.pi, 145)[:-1]; I = lambda n: np.stack([np.arange(n * 144).reshape(n, 144)[:-1], np.roll(np.arange(n * 144).reshape(n, 144), -1, 1)[:-1], np.roll(np.arange(n * 144).reshape(n, 144), -1, 1)[1:], np.arange(n * 144).reshape(n, 144)[1:]], -1).reshape(-1, 4); f = (1 + np.cos(t)) / 2          # 1 in front
    wool = Nodes("wool"); no = wool.add("TexNoise"); no.inputs["Scale"].default_value = 900; no.inputs["Detail"].default_value = 6; bu = wool.add("Bump"); bu.inputs["Distance"].default_value = 0.0006; wool.link(no.outputs[0], bu.inputs["Height"]); wool.link(bu.outputs[0], wool.b.inputs["Normal"]); wool.set(Base_Color=(0.020, 0.022, 0.028, 1), Roughness=0.9, Sheen_Weight=0.25, Sheen_Roughness=0.5)
    knit = Nodes("knit"); wv = knit.add("TexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"; uvn = knit.add("TexCoord"); wv.inputs["Scale"].default_value = 28; knit.link(uvn.outputs["UV"], wv.inputs[0]); b2 = knit.add("Bump"); b2.inputs["Distance"].default_value = 0.0012; knit.link(wv.outputs[0], b2.inputs["Height"]); knit.link(b2.outputs[0], knit.b.inputs["Normal"]); knit.set(Base_Color=(0.10, 0.085, 0.065, 1), Roughness=0.95, Sheen_Weight=0.3)
    def loft(rows, m, name):
        V = np.array([[(rx * np.sin(t) * (1 + 0.012 * np.sin(5 * t + k)), 0.070 + 0.012 * k * 0 - ry * np.cos(t) + dy, z + zf * f + 0.0016 * np.sin(4 * t + 1.7 * k)) for k in [0]][0] for rx, ry, dy, z, zf in rows]); V = np.stack([np.stack([rx * np.sin(t) * (1 + 0.010 * np.sin(5 * t + z * 60)), 0.074 + dy - ry * np.cos(t), z + zf * f + 0.0016 * np.sin(4 * t + 90 * z)], 1) for rx, ry, dy, z, zf in rows]); n = len(rows); u = np.stack(np.meshgrid(np.arange(144) / 144 * 4, np.linspace(0, 1, n)), -1).reshape(-1, 2); mesh(name, V.reshape(-1, 3), I(n), m, u)
    loft([(0.052, 0.050, -0.004, -0.150, -0.022), (0.060, 0.058, -0.004, -0.123, -0.024), (0.063, 0.061, -0.004, -0.118, -0.024), (0.067, 0.066, -0.004, -0.122, -0.024), (0.070, 0.070, -0.002, -0.150, -0.022), (0.090, 0.080, 0.0, -0.185, -0.02)], knit.m, "neckband")
    loft([(0.068, 0.070, 0.004, -0.170, -0.030), (0.074, 0.076, 0.005, -0.112, -0.055), (0.079, 0.081, 0.006, -0.104, -0.060), (0.086, 0.088, 0.007, -0.106, -0.062), (0.093, 0.094, 0.008, -0.125, -0.060), (0.104, 0.101, 0.008, -0.152, -0.056), (0.106, 0.102, 0.008, -0.156, -0.055), (0.100, 0.096, 0.006, -0.160, -0.050), (0.130, 0.098, 0.004, -0.180, -0.040), (0.185, 0.110, 0.004, -0.205, -0.030), (0.215, 0.120, 0.004, -0.250, -0.020)], wool.m, "collar")


def hands(name=NAME):
    d = np.load(P / f"hand_{name}_pair.npz"); m = skin(name + "_hand"); n = skin(name + "_hand"); n.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.15; n.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.5; g = plain("dark wool", (0.012, 0.013, 0.016), 0.9)
    for k in d["names"]: mesh("hand", d["V_" + k], d["F"], m, d["UV"], d["FT"]); mesh("nail", d["N_" + k], d["NF"], n, d["NT"]); mesh("cuff", d["C_" + k], d["CF"], g)


def lamp(at, w, size, c=(1, 1, 1), aim=(0, 0.03, -0.01), kind="AREA"):
    l = bpy.data.lights.new("l", kind); l.energy = w; l.color = c
    if kind == "AREA": l.size = size
    else: l.shadow_soft_size = size
    o = bpy.data.objects.new("l", l); o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); COL.objects.link(o); return o


def light(kind):
    for o in [o for o in S.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
    w = S.world or bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
    v = S.view_settings; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; v.exposure = 0.3; v.use_white_balance = kind == "night"; v.white_balance_temperature, v.white_balance_tint = 4100, 10
    if kind == "soft": bg.inputs[0].default_value = (0.10, 0.11, 0.12, 1); lamp((-0.55, -1.0, 0.55), 11, 0.9, (1, 0.96, 0.92)); lamp((1.1, -0.7, 0.0), 2.2, 1.2, (0.85, 0.92, 1)); lamp((0.5, 0.9, 0.5), 7, 0.4)
    if kind == "harsh": bg.inputs[0].default_value = (0.012, 0.013, 0.015, 1); lamp((-0.95, -0.9, 0.65), 20, 0.05, (1, 0.95, 0.88))
    if kind == "night":
        bg.inputs[0].default_value = (0.004, 0.006, 0.009, 1); lamp((-0.9, -0.7, 1.3), 14, 0.16, (1.0, 0.50, 0.16)); lamp((1.0, -0.5, -0.05), 3.0, 0.7, (0.18, 0.55, 0.62)); lamp((0.7, 1.0, 0.7), 9, 0.3, (1.0, 0.62, 0.30)); lamp((0.1, -1.5, -0.6), 1.0, 1.0, (1.0, 0.45, 0.30))


VIEW = dict(hands=((0.0, -0.9, 0.06), (0, 0, 0.044), 105), hand=((-0.12, -0.55, 0.12), (-0.058, 0, 0.05), 140), fist=((0.16, -0.55, 0.10), (0.06, 0, 0.045), 140), nails=((-0.10, -0.40, 0.20), (-0.068, 0.01, 0.105), 190), face=((0.0, -1.35, -0.005), (0, 0, -0.012), 135), q=((0.80, -1.05, 0.03), (0.0, 0.03, -0.012), 130), side=((1.35, 0.03, 0.0), (0, 0.075, -0.01), 125), eyes=((0.10, -0.8, 0.02), (0.012, 0, 0.004), 300), mouth=((0.14, -0.8, -0.05), (0, 0, -0.055), 300), ear=((0.9, -0.25, 0.02), (0.07, 0.08, -0.01), 260), back=((-0.75, 1.1, 0.1), (0, 0.08, -0.0), 130), close=((0.42, -0.95, 0.02), (0.004, 0, -0.018), 190))


def camera(e, a, l, stop=16): c = bpy.data.cameras.new("c"); c.lens = l; c.clip_start = 0.01; c.dof.use_dof = True; c.dof.aperture_fstop = stop; c.dof.focus_distance = (Vector(e) - Vector(a)).length - 0.012; o = bpy.data.objects.new("c", c); o.location = e; o.rotation_euler = (Vector(a) - Vector(e)).to_track_quat("-Z", "Y").to_euler(); COL.objects.link(o); S.camera = o


def setup(w, h, samples):
    S.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
    for x in p.devices: x.use = x.type == "METAL"
    S.cycles.device = "GPU"; S.cycles.samples = samples; S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; S.cycles.transparent_max_bounces = 16; S.render.resolution_x, S.render.resolution_y = w, h; S.render.hair_type = "STRIP"


def go(out, lights, views, w, h):
    for l in lights:
        light(l)
        for v in views: camera(*VIEW[v]); S.render.filepath = str(P / f"shots/{out}_{l}_{v}.png"); bpy.ops.render.render(write_still=True); print("SHOT", S.render.filepath)


if __name__ == "__main__":
    r = int(env("RES", 1100)); setup(int(r * float(env("ASPECT", 0.8))), r, int(env("SAMPLES", 96))); person() if env("WHAT", "head") == "head" else hands(); go(env("OUT", "a"), env("LIGHT", "soft").split(","), env("VIEWS", "face,q").split(","), 0, 0)
