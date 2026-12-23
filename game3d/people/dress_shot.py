"""A dressed person on a wet street at night. NAME=jules K=0,16 VIEWS=back,... Blender -b --factory-startup -P people/dress_shot.py -> build/people/shots/OUT_VIEW_K.png"""
import math, os, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).parent)); import cast_shot as C, shot as X, boots_shot as BS; from shot import ART, P, S, COL, Nodes, env, mesh, plain, skin, strands, lamp
NAME = env("NAME", "jules")


def cloth(name, tex, tile=0.0016, bead=1.0, sheen=0.0):
    """Painted cloth: the sheets from coat_paint.py, the weave too fine for them, and drops standing on it where it is wet."""
    n = Nodes(name); n.link(n.img(ART / f"{tex}_color.png"), n.b.inputs["Base Color"]); r = n.img(ART / f"{tex}_rough.png", True); n.link(r, n.b.inputs["Roughness"]); h = n.img(ART / f"{tex}_height.png", True); b = n.add("Bump"); b.inputs["Distance"].default_value = 0.004; n.link(h, b.inputs["Height"]); side = dict(jules_parka=1.72, jules_jeans=1.32).get(tex, 1.7)
    uv = n.add("UVMap"); mp = n.add("Mapping"); n.link(uv.outputs[0], mp.inputs[0]); mp.inputs["Scale"].default_value = (side / tile,) * 3; mp.inputs["Rotation"].default_value = (0, 0, math.radians(27)); wv = n.add("TexWave"); wv.inputs["Scale"].default_value = 0.314; n.link(mp.outputs[0], wv.inputs["Vector"]); b2 = n.add("Bump"); b2.inputs["Distance"].default_value = 0.00012; b2.inputs["Strength"].default_value = 0.8; n.link(wv.outputs["Fac"], b2.inputs["Height"]); n.link(b.outputs[0], b2.inputs["Normal"]); top = b2
    if bead:
        m3 = n.add("Mapping"); n.link(uv.outputs[0], m3.inputs[0]); m3.inputs["Scale"].default_value = (side / 0.0048,) * 3; vo = n.add("TexVoronoi"); n.link(m3.outputs[0], vo.inputs["Vector"]); rg = n.add("MapRange"); rg.interpolation_type = "SMOOTHSTEP"; n.link(vo.outputs["Distance"], rg.inputs[0]); rg.inputs[1].default_value = 0.30; rg.inputs[2].default_value = 0.05; w = n.add("MapRange"); n.link(r, w.inputs[0]); w.inputs[1].default_value = 0.46; w.inputs[2].default_value = 0.36; q = n.add("Math", operation="MULTIPLY"); n.link(rg.outputs[0], q.inputs[0]); n.link(w.outputs[0], q.inputs[1]); sel = n.add("Math", operation="GREATER_THAN"); sep = n.add("SeparateColor"); n.link(vo.outputs["Color"], sep.inputs[0]); n.link(sep.outputs[0], sel.inputs[0]); sel.inputs[1].default_value = 0.55; q2 = n.add("Math", operation="MULTIPLY"); n.link(q.outputs[0], q2.inputs[0]); n.link(sel.outputs[0], q2.inputs[1]); b3 = n.add("Bump"); b3.inputs["Distance"].default_value = 0.0008 * bead; n.link(q2.outputs[0], b3.inputs["Height"]); n.link(b2.outputs[0], b3.inputs["Normal"]); n.link(q2.outputs[0], n.b.inputs["Coat Weight"]); n.link(b3.outputs[0], n.b.inputs["Coat Normal"]); n.set(Coat_Roughness=0.06, Coat_IOR=1.33); top = b3
    n.link(top.outputs[0], n.b.inputs["Normal"]); n.set(Sheen_Weight=sheen, Sheen_Roughness=0.5, Specular_IOR_Level=0.45); return n.m


def garment(name, d, g, mat, thick, uv=True, sub=1):
    o = mesh(name, d[g + "_V"], d[g + "_T"], mat, d[g + "_uv"].reshape(-1, 2) if uv else None, np.arange(d[g + "_T"].size).reshape(-1, 3) if uv else None); m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = sub; m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = thick; m.offset = 1.0; return o


def person(k):
    (P / f"{NAME}_rest.npz").exists() and os.environ.setdefault("FROM", "rest")
    d = np.load(P / f"coat/dressed_{env('MOVE', NAME)}_{k:02d}.npz"); before = set(bpy.data.objects); h = C.person(look=(0, 0)); new = [o for o in bpy.data.objects if o not in before]; M = Matrix(d["skull"].tolist()); face = np.unique(np.vstack([h["face_F"], h["neck_F"]]))
    for o in new:
        if o.name.startswith("face"): 
            o.data.vertices.foreach_set("co", d["face"][face].ravel()); hide = d["face_hide"][face]; import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if hide[v.index]], context="VERTS"); bm.to_mesh(o.data); o.data.update()
        elif o.name.startswith("hair"): o.data.position_data.foreach_set("vector", d["hair"].reshape(-1)); o.data.update_tag()
        elif o.name.startswith(("tee", "shirt", "cloth")): bpy.data.objects.remove(o)
        else: o.matrix_world = M @ o.matrix_world
    garment("parka", d, "jacket", cloth("parka", "parka"), 0.0014); garment("jeans", d, "trousers", cloth("jeans", "jeans", 0.0011, 0.0, 0.15), 0.0012); garment("shirt", d, "shirt", plain("shirt", (0.030, 0.030, 0.033), 0.70, Sheen_Weight=0.3), 0.0010, False)
    F = d["trim_F"]; metal = d["trim_R"][F[:, 0]] < 0.5; mesh("snap", d["trim_V"], F[metal], plain("snap", (0.20, 0.17, 0.12), 0.35, Metallic=1.0)); mesh("cord", d["trim_V"], F[~metal], plain("cord", (0.055, 0.052, 0.035), 0.75))
    hd = np.load(P / f"hand_{NAME}.npz"); m = skin(NAME + "_hand"); nl = skin(NAME + "_hand")
    for n in "LR": f = lambda q: q[:, ::-1] if n == "L" else q; see = ~d[f"hand{n}_hide"][hd["F"]].any(1); mesh("hand", d[f"hand{n}_V"], f(hd["F"])[see], m, hd["UV"], f(hd["FT"])[see]); mesh("nail", d[f"hand{n}_NV"], f(hd["NF"]), nl, hd["NT"])
    bt = np.load(P / "boots.npz"); bm = BS.paint("boot")
    for n in "LR":
        for q in ("upper", "sole", "lace", "loop"): F = bt[q + "|F"]; BS.put("boot", d[f"boot{n}_{q}"], F if n == "L" else F[:, ::-1], bt[q + "|C"], bt[q + "|R"], bm)
    return d


def street(kind="night"):
    w = S.world or bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.010, 0.013, 0.019, 1) if kind == "night" else (0.30, 0.33, 0.36, 1); v = S.view_settings; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; v.exposure = 0.3; v.use_white_balance = kind == "night"; v.white_balance_temperature, v.white_balance_tint = 4100, 10
    g = Nodes("road"); t = g.add("TexCoord"); a = g.add("TexNoise"); a.inputs["Scale"].default_value = 1.3; a.inputs["Detail"].default_value = 4; g.link(t.outputs["Object"], a.inputs["Vector"]); r = g.add("MapRange"); g.link(a.outputs["Fac"], r.inputs[0]); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = 0.44, 0.56, 0.05, 0.42; g.link(r.outputs[0], g.b.inputs["Roughness"]); f = g.add("TexNoise"); f.inputs["Scale"].default_value = 260; g.link(t.outputs["Object"], f.inputs["Vector"]); q = g.add("Math", operation="MULTIPLY"); g.link(f.outputs["Fac"], q.inputs[0]); g.link(r.outputs[0], q.inputs[1]); b = g.add("Bump"); b.inputs["Distance"].default_value = 0.004; g.link(q.outputs[0], b.inputs["Height"]); g.link(b.outputs[0], g.b.inputs["Normal"]); g.set(Base_Color=(0.012, 0.012, 0.013, 1)); mesh("road", np.array([(-30, -40, 0), (30, -40, 0), (30, 8, 0), (-30, 8, 0)], float), np.array([[0, 1, 2, 3]]), g.m)
    if kind != "night": lamp((-2.5, 3.0, 4.5), 260, 2.0, (1, 0.97, 0.93), (0, 0, 1)); lamp((3, -2, 3), 90, 2.5, (0.85, 0.92, 1), (0, 0, 1)); return
    lamp((2.6, 2.4, 5.2), 620, 0.30, (1.0, 0.50, 0.17), (0, 0, 1.0)); lamp((-2.8, 0.3, 2.6), 70, 1.0, (0.16, 0.58, 0.66), (0, 0, 1.1)); lamp((-1.2, -5.5, 3.6), 420, 0.5, (1.0, 0.58, 0.26), (0, 0, 1.2)); lamp((1.6, 4.5, 2.4), 60, 1.6, (0.55, 0.66, 0.85), (0, 0, 1.2))
    rng = np.random.default_rng(5)
    for i in range(46):
        c = [(1, 0.5, 0.16), (1, 0.62, 0.3), (0.2, 0.6, 0.65), (1, 0.10, 0.06)][rng.choice(4, p=[0.45, 0.25, 0.18, 0.12])]; e = Nodes("bokeh"); e.set(Emission_Color=(*c, 1), Emission_Strength=float(rng.uniform(6, 30)), Base_Color=(0, 0, 0, 1)); y = rng.uniform(12, 34); bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.07, location=(rng.uniform(-0.55, 0.55) * y, -y, rng.uniform(0.02, 0.22) * y)); bpy.context.object.data.materials.append(e.m)


VIEW = dict(hands=((-1.2, 0.9, 1.0), (-0.22, -0.05, 0.86), 85, 8), hood=((0.18, 0.95, 1.95), (0, 0.03, 1.45), 70, 5.6), back=((0.30, 2.75, 1.86), (0.02, -0.4, 1.02), 33, 5.6), three=((-1.75, 2.15, 1.65), (0, 0, 0.92), 36, 5.6), shoulder=((0.55, 1.35, 1.72), (0.0, -0.10, 1.40), 50, 4), side=((-3.0, 0.15, 1.2), (0, 0, 0.88), 40, 8), front=((0.5, -3.1, 1.45), (0, 0, 0.92), 40, 8), bust=((0.35, -1.5, 1.60), (0, -0.05, 1.42), 60, 5.6), feet=((-0.7, 1.7, 0.45), (0, 0, 0.18), 50, 8), hem=((-0.5, 1.6, 1.0), (0, 0.05, 0.92), 55, 8))
if __name__ == "__main__":
    r = int(env("RES", 1100)); l = env("LIGHT", "night"); X.setup(int(r * 0.72), r, int(env("SAMPLES", 64))); ks = [int(a) for a in env("K", "0").split(",")]; st = False
    for k in ks:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        [bpy.data.materials.remove(m) for m in list(bpy.data.materials)]; person(k); street(l)
        for v in env("VIEWS", "back").split(","):
            e, a, f, stop = VIEW[v]; X.camera(e, a, f, stop); S.camera.data.dof.focus_distance = (Vector(e) - Vector((0, 0, a[2]))).length; S.render.filepath = str(P / f"shots/{env('OUT', 'd')}_{v}_{k:02d}.png"); bpy.ops.render.render(write_still=True)
