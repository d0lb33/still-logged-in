"""A FaceKit person, lit. NAME=sam LIGHT=soft,harsh,seat VIEWS=face,q,seat ... Blender -b --factory-startup -P people/cast_shot.py"""
import math, os, sys
from pathlib import Path
import bpy, numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import eye as E, shot as X; from shot import ART, COL, P, S, Nodes, env, lamp, mesh, plain, skin, strands; from fp import drops, water, cloth
NAME = env("NAME", "sam"); CRY = float(env("CRY", "0")); K = np.array([1, -1, 1]) * 0.001; X.NAME = NAME


from describe import person as described; me = described(NAME); WHO = me("picture", {})          # head.picture: how Blender mixes the hair's colour


def eyes(d, kind, look):
    n = Nodes("ball"); red = n.add("ShaderNodeMix" if False else "Mix"); red.data_type = "RGBA"; red.blend_type = "MULTIPLY"; red.inputs[0].default_value = CRY; red.inputs[7].default_value = (1.0, 0.66, 0.60, 1); n.link(n.img(ART / f"eye_{kind}.png"), red.inputs[6]); n.link(red.outputs[2], n.b.inputs["Base Color"]); n.set(Roughness=0.45, Subsurface_Weight=0.25, Subsurface_Scale=0.002, Specular_IOR_Level=0.2); c = X.clear("cornea", 0.03, 1.376); 
    for q in "LR":
        x, f, z, r = d["eye" + q]; E.R = r - 0.15; (Vi, Fi), (Vo, Fo) = E.shapes(96); q_ = 1 if q == "L" else -1; a, b = math.radians(look[0] + d['look'][0 if q == 'L' else 1][0] + 2.0 * q_), math.radians(look[1] + d['look'][0 if q == 'L' else 1][1]); R = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]); put = lambda V: (V @ R.T + [x, f, z]) * K; uv = np.stack([Vi[:, 0], Vi[:, 2]], 1) / (2 * E.SPAN) + 0.5; mesh("ball", put(Vi), Fi, n.m, uv); mesh("cornea", put(Vo), Fo[:, ::-1], c)


def tongue():
    """Wet, pink, with a coarse nap on top."""
    n = Nodes("tongue"); a = n.add("TexVoronoi"); a.inputs["Scale"].default_value = 1100; c = n.add("Bump"); c.inputs["Distance"].default_value = 0.00025; c.inputs["Strength"].default_value = 0.8; n.link(a.outputs[0], c.inputs["Height"]); n.link(c.outputs[0], n.b.inputs["Normal"]); n.set(Base_Color=(0.42, 0.145, 0.125, 1), Roughness=0.32, Subsurface_Weight=0.6, Subsurface_Scale=0.003); return n.m


def person(wet=True, eye="dark", look=(0, 0), glasses=True):
    d = np.load(P / f"{NAME}_{env('FROM', 'cast')}.npz"); V = d["face_V"] * K; w = 0.22 if wet else 0.0; nf = len(d["face_F"]); whole = mesh("face", V, np.vstack([d["face_F"], d["neck_F"]]), skin(NAME, w, folds=dict(zip(("brow", "frown", "eye", "mouth"), d["crease"])) if "crease" in d.files else None), np.vstack([d["uv"], d["uv2"]]), np.vstack([d["face_FT"], d["neck_FT"] + len(d["uv"])])); whole.data.materials.append(skin(NAME + "_neck", w)); mi = np.zeros(len(whole.data.polygons), np.int32); mi[nf:] = 1; whole.data.polygons.foreach_set("material_index", mi); eyes(d, eye, look)
    mesh("mouth", d["mouth_V"] * K, d["mouth_F"], plain("mouth", (0.16, 0.035, 0.03), 0.25, Subsurface_Weight=0.4, Subsurface_Scale=0.003)); mesh("gum", d["gum_V"] * K, d["gum_F"], plain("gum", (0.24, 0.085, 0.07), 0.2, Subsurface_Weight=0.5, Subsurface_Scale=0.003)); mesh("tongue", d["tongue_V"] * K, d["tongue_F"], tongue()); ivory = Nodes("teeth"); vc = ivory.add("Attribute", attribute_name="tint"); ivory.link(vc.outputs[0], ivory.b.inputs["Base Color"]); ivory.set(Roughness=0.26, Subsurface_Weight=0.5, Subsurface_Scale=0.0015, Coat_Weight=0.9, Coat_Roughness=0.03, Coat_IOR=1.33); tm = mesh("teeth", d["teeth_V"] * K, d["teeth_F"], ivory.m); tu = np.unique(d["teeth_F"]); ta = tm.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT"); ta.data.foreach_set("color", np.c_[d["teeth_C"][tu], np.ones(len(tu))].astype(np.float32).ravel())
    for q in "LR": mesh("socket", d[f"socket{q}_V"] * K, d[f"socket{q}_F"], plain("socket", (0.20, 0.07, 0.055), 0.2))
    h = d; w_ = WHO; strands("hair", h["s_hair"], 4.5e-5, w_.get("tip", 3.2e-5), None, w_.get("rough", 0.38), w_.get("melanin", 1.0), w_.get("redness", 0.0), 0.1); "s_beard" in d.files and strands("beard", h["s_beard"], 5.2e-5, 3.0e-5, None, 0.40, 0.97, 0.1, 0.15); strands("brow", h["s_brow"], 4.8e-5, 1.0e-5, None, 0.3, w_.get("brow", 0.98)); strands("lash", h["s_lash"], 5.0e-5, 0.6e-5, None, 0.3, 1.0); "s_stub" in d.files and strands("stub", h["s_stub"], 3.8e-5, 2.4e-5, None, 0.35, 0.98)
    knit = Nodes("jersey"); wv = knit.add("TexNoise"); wv.inputs["Scale"].default_value = 2200; b = knit.add("Bump"); b.inputs["Distance"].default_value = 0.00012; knit.link(wv.outputs[0], b.inputs["Height"]); knit.link(b.outputs[0], knit.b.inputs["Normal"]); knit.set(Base_Color=(0.50, 0.50, 0.48, 1), Roughness=0.72, Subsurface_Weight=0.2, Subsurface_Scale=0.002); mesh("tee", d["tee_V"] * K, d["tee_F"], knit.m)
    if "tear_V" in d.files: tv, tf = d["tear_V"] * K, d["tear_F"][:, ::-1]; tn = np.zeros_like(tv); fn = np.cross(tv[tf[:, 2]] - tv[tf[:, 0]], tv[tf[:, 3]] - tv[tf[:, 1]]); [np.add.at(tn, tf[:, j], fn) for j in range(4)]; tn /= np.linalg.norm(tn, axis=1)[:, None] + 1e-15; tn *= np.sign(-tn[:, 1].mean()); low = tv[:, 2] < 0; mesh("tear", tv + tn * (0.00045 * CRY * low)[:, None], tf, X.clear("tear", 0.02, 1.34))
    if glasses and "g_wire_V" in d.files:
        metal = plain("wire", (0.62, 0.55, 0.42), 0.18, Metallic=1.0); mesh("wire", d["g_wire_V"] * K, d["g_wire_F"], metal); mesh("tips", d["g_tip_V"] * K, d["g_tip_F"], plain("tip", (0.02, 0.014, 0.010), 0.25)); mesh("pads", d["g_pad_V"] * K, d["g_pad_F"], plain("pad", (0.8, 0.75, 0.7), 0.15, Transmission_Weight=0.8, IOR=1.45)); lf = d["g_lens_F"].copy(); lm = d["g_lens_V"][lf].mean(1)[:, 0] < 0; lf[lm] = lf[lm][:, ::-1]; mesh("lens", d["g_lens_V"] * K, lf, X.clear("lens", 0.01, 1.5)); wet and mesh("lens beads", *drops(d["g_lens_V"] * K, d["g_lens_F"], 46, 0.0004, 0.0017, 7), water())
    if wet and "w_run_V" in d.files: wm = water(); [mesh("wet " + n, d[f"w_{n}_V"] * K, d[f"w_{n}_F"][:, ::-1], X.clear("run", 0.03, 1.33) if n == "run" else wm) for n in ("run", "drop", "hang")]
    return d


def seat():
    """The passenger's side at night: a lamp going by outside, the dashboard's glow from below, the wet window behind."""
    for o in [o for o in S.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
    w = S.world or bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.0035, 0.005, 0.0075, 1); v = S.view_settings; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; v.exposure = 0.3; v.use_white_balance = True; v.white_balance_temperature, v.white_balance_tint = 4100, 10
    lamp((0.75, -1.9, 1.15), 46, 0.16, (1.0, 0.52, 0.18)); lamp((-1.3, 0.25, 0.55), 16, 0.12, (1.0, 0.55, 0.22)); env('NODASH') or lamp((0.28, -0.70, -0.36), 0.55, 0.14, (0.55, 0.85, 0.75))
    if "bokeh" in S.keys(): return
    S["bokeh"] = 1; rng = np.random.default_rng(12)
    for i in range(40):
        c = [(1, 0.5, 0.16), (1, 0.62, 0.3), (0.2, 0.6, 0.65), (1, 0.12, 0.08)][rng.choice(4, p=[0.5, 0.25, 0.15, 0.10])]; e = Nodes("bokeh"); e.set(Emission_Color=(*c, 1), Emission_Strength=float(rng.uniform(1.5, 7)), Base_Color=(0, 0, 0, 1)); t = rng.uniform(2.0, 4.3); y = rng.uniform(7, 14); bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.03, location=(-y * math.sin(t - 1.2) , y * math.cos(t - 1.2 + 2.6) , rng.uniform(-0.12, 0.10) * y)); bpy.context.object.data.materials.append(e.m)


VIEW = dict(X.VIEW, behind=((0.0, 1.35, 0.02), (0, 0.09, -0.04), 95), over=((-0.75, 1.10, 0.10), (0, 0.08, -0.04), 95), brow=((0.32, -0.62, 0.06), (0.006, 0.0, 0.022), 230), smile=((0.36, -0.62, -0.01), (0.012, 0.0, -0.04), 200), seat=((0.52, -0.52, 0.03), (0.0, 0.035, -0.012), 85), seatclose=((0.52, -0.52, 0.03), (0.005, 0.01, -0.025), 120), face=((0.0, -1.35, -0.005), (0, 0, -0.03), 120), q=((0.80, -1.05, 0.03), (0.0, 0.03, -0.03), 115), side=((1.35, 0.03, 0.0), (0, 0.075, -0.03), 115), mouth=((0.42, -0.62, -0.03), (0.0, 0.0, -0.072), 260), mouthf=((0.0, -0.75, -0.05), (0.0, 0.0, -0.075), 260), eyes=((0.10, -0.8, 0.02), (0.012, 0, 0.0), 260), oneeye=((0.20, -0.55, 0.02), (0.032, 0.01, 0.0), 420), throat=((0.45, -1.1, -0.08), (0, 0.05, -0.12), 170))
if __name__ == "__main__":
    r = int(env("RES", 1100)); X.setup(int(r * float(env("ASPECT", 0.8))), r, int(env("SAMPLES", 96))); look = tuple(float(a) for a in env("LOOK", "0,0").split(",")); person(look=look, eye=env("EYE", me("eyes.colour", "dark")), wet="DRY" not in os.environ)
    for l in env("LIGHT", "soft").split(","):
        seat() if l == "seat" else X.light(l)
        for v in env("VIEWS", "face,q").split(","): X.camera(*VIEW[v], 11); S.render.filepath = str(P / f"shots/{env('OUT', 'a')}_{l}_{v}.png"); bpy.ops.render.render(write_still=True); print("SHOT")
