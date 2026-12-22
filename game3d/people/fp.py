"""Jules's hands as the player sees them. WHAT=phone,ear,key,wheel LIGHT=screen,lamp Blender -b --factory-startup -P people/fp.py. The eye is at the middle of the world, looking along +y (forward), x to the right."""
import json, math, os, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).parent)); import shot as X; from shot import ART, COL, P, S, Nodes, env, lamp, mesh, plain, skin
NAME = env("NAME", "jules"); M = 0.001


def turn(ax, d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], float)


def cloth(name="coat", base=(0.030, 0.036, 0.034), wet=0.65):
    n = Nodes(name); t = n.add("TexCoord"); w = n.add("TexWave"); w.inputs["Scale"].default_value = 0.42; w.inputs["Distortion"].default_value = 0.6; w.bands_direction = "DIAGONAL"; n.link(t.outputs["UV"], w.inputs[0]); no = n.add("TexNoise"); no.inputs["Scale"].default_value = 0.035; no.inputs["Detail"].default_value = 5; n.link(t.outputs["UV"], no.inputs[0]); r = n.add("ValToRGB"); r.color_ramp.elements[0].position = 0.42; r.color_ramp.elements[1].position = 0.60; n.link(no.outputs[0], r.inputs[0])
    mix = n.add("MixRGB"); n.link(r.outputs[0], mix.inputs[0]); mix.inputs[1].default_value = (*(np.array(base) * 1.5), 1); mix.inputs[2].default_value = (*(np.array(base) * 0.7), 1); n.link(mix.outputs[0], n.b.inputs["Base Color"]); mr = n.add("MapRange"); n.link(r.outputs[0], mr.inputs[0]); mr.inputs[3].default_value = 0.62; mr.inputs[4].default_value = 0.62 - 0.45 * wet; n.link(mr.outputs[0], n.b.inputs["Roughness"]); b = n.add("Bump"); b.inputs["Distance"].default_value = 0.00012; n.link(w.outputs[0], b.inputs["Height"]); n.link(b.outputs[0], n.b.inputs["Normal"]); n.set(Sheen_Weight=0.08); return n.m


def water(): n = Nodes("water"); n.set(Base_Color=(1, 1, 1, 1), Roughness=0.0, IOR=1.33, Transmission_Weight=1.0); return n.m


def drops(V, F, n, r0, r1, seed, up=0.0, keep=None):
    """Beads of rain sitting on a surface: flattened, a little longer down the slope."""
    rng = np.random.default_rng(seed); q = V[F]; N = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); a = np.linalg.norm(N, axis=1); N = N / (a[:, None] + 1e-12); w = a * np.clip(N[:, 2] + 0.55, 0.02, 1); w = w if keep is None else w * keep(q.mean(1)); f = rng.choice(len(F), n, p=w / w.sum()); c = q[f].mean(1) + rng.normal(0, 0.0003, (n, 3)); r = r0 + (r1 - r0) * rng.random(n) ** 4.5; u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 13)[:-1], np.linspace(0, np.pi / 2, 5)); D = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v) * 0.55], -1).reshape(-1, 3); I = np.arange(60).reshape(5, 12); T = np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4); o = []
    for k in range(n): z = N[f[k]]; x = np.cross(z, [0.3, 0.2, 1.0]); x /= np.linalg.norm(x); o.append(c[k] + (D * r[k] * rng.uniform(0.8, 1.25, 3)) @ np.stack([x, np.cross(z, x), z]))
    return np.concatenate(o), np.concatenate([T + 60 * i for i in range(n)])


GRIPS = json.load(open(P / f"grip_{NAME}.json")) if (P / f"grip_{NAME}.json").exists() else {}
def hand(kind, side, place, wet=True, arm=None, seed=3):
    """side 1 the right hand, -1 the left. place: (turn 3x3, where) of the hand itself in the world, metres."""
    d = np.load(P / f"fp_{NAME}.npz"); size = float(d["size"]); R, at = place; flip = np.array([side, 1, 1.0]); put = lambda V: (V * flip * M) @ np.asarray(R).T + at; fl = lambda F: F if side < 0 else F[:, ::-1]
    B = np.eye(3) if arm is None else arm; piv = np.array([0, 0, -8.0])
    def lean(v): w = np.clip((-8 - v[:, 2]) / 40, 0, 1)[:, None]; w = w * w * (3 - 2 * w); return v * (1 - w) + ((v - piv) @ B.T + piv) * w
    V = put(lean(d["V_" + kind])); m = skin(NAME + "_hand", 0.10 if wet else 0.0, 0.0022); mesh("hand", V, fl(d["F"]), m, d["UV"], fl(d["FT"])); nm = skin(NAME + "_hand", 0.2); mesh("nail", put(d["N_" + kind]), fl(d["NF"]), nm, d["NT"], fl(d["NF"]))
    parts = {k[3:]: (d[k], d["sF" + k[2:]], d["sU" + k[2:]]) for k in d.files if k.startswith("sV_")}; mats = dict(coat=cloth(), tab=cloth(), stitch=plain("thread", (0.05, 0.052, 0.046), 0.7), stud=plain("stud", (0.32, 0.29, 0.24), 0.32, Metallic=1.0), knit=plain("rib", (0.018, 0.019, 0.021), 0.92, Sheen_Weight=0.35))
    for k, (v, f, uv) in parts.items(): vv = put(lean(v * size)); mesh(k, vv, fl(f), mats[k], uv); (k == "coat" and wet) and mesh("beads", *drops(vv, fl(f), 900, 0.0004, 0.0019, 5), water())
    if wet: a, f = drops(V, fl(d["F"]), 130, 0.00035, 0.0016, 9); mesh("beads", a, f, water())
    return V


def phone(R, at, bright=0.8):
    """A plain modern phone standing in for the game's own. R columns: across, up, out of the screen."""
    import bmesh
    bm = bmesh.new(); hx, hy, hz = 0.0358, 0.0734, 0.0039; ring = lambda x, y, r, z: [(sx * (x - r) + r * math.cos(a), sy * (y - r) + r * math.sin(a), z) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in [math.radians(a0 + 90 * i / 10) for i in range(11)]]
    prof = [(0.0010, -hz), (0.0003, -hz + 0.0004), (0, -hz + 0.0012), (0, hz - 0.0012), (0.0003, hz - 0.0004), (0.0009, hz)]; rows = [[bm.verts.new(p) for p in ring(hx - i, hy - i, 0.0098 - i, z)] for i, z in prof]; n = 44
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rows[0][::-1]); glass = bm.faces.new(rows[-1]); glass.material_index = 1; me = bpy.data.meshes.new("phone"); bm.to_mesh(me); o = bpy.data.objects.new("phone", me); COL.objects.link(o); me.materials.append(plain("phone body", (0.02, 0.021, 0.024), 0.28, Metallic=0.9)); me.materials.append(plain("phone glass", (0.004, 0.004, 0.005), 0.05)); o.matrix_world = Matrix.Translation(at) @ Matrix(R).to_4x4()
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    sc = Nodes("screen"); im = sc.img(ART / "screen_call.png"); sc.link(im, sc.b.inputs["Emission Color"]); sc.set(Emission_Strength=bright, Base_Color=(0, 0, 0, 1), Roughness=0.05); q = np.array(ring(hx - 0.0026, hy - 0.0026, 0.0075, hz + 0.00003)); c = np.array([[0, 0, hz + 0.00003]]); V = np.vstack([q, c]); F = [(i, (i + 1) % n, n, n) for i in range(n)]; me = bpy.data.meshes.new("screen"); me.from_pydata([tuple(v) for v in V], [], [(i, (i + 1) % n, n) for i in range(n)]); uv = me.uv_layers.new(name="UV"); w = np.array([V[l.vertex_index] for l in me.loops]); uv.data.foreach_set("uv", np.stack([w[:, 0] / (2 * hx - 0.0052) + 0.5, w[:, 1] / (2 * hy - 0.0052) + 0.5], 1).ravel()); s = bpy.data.objects.new("screen", me); COL.objects.link(s); me.materials.append(sc.m); s.matrix_world = o.matrix_world


def night(sodium=42.0):
    """Outside, late: one sodium lamp over the left shoulder, blurred lights far off."""
    w = S.world or bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.0065, 0.009, 1); v = S.view_settings; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; v.exposure = 0.3; v.use_white_balance = True; v.white_balance_temperature, v.white_balance_tint = 4100, 10
    lamp((-1.5, -0.55, 1.25), sodium, 0.18, (1.0, 0.52, 0.18), (0, 0.4, -0.1)); rng = np.random.default_rng(4)
    for i in range(46):
        c = [(1, 0.5, 0.16), (1, 0.62, 0.3), (0.2, 0.6, 0.65), (1, 0.12, 0.08)][rng.choice(4, p=[0.5, 0.25, 0.15, 0.10])]; e = Nodes("bokeh"); e.set(Emission_Color=(*c, 1), Emission_Strength=float(rng.uniform(2, 9)), Base_Color=(0, 0, 0, 1)); y = rng.uniform(9, 22); bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.035, location=(rng.uniform(-0.6, 0.6) * y, y, rng.uniform(-0.45, 0.10) * y)); bpy.context.object.data.materials.append(e.m)
    gr = plain("ground", (0.012, 0.013, 0.015), 0.22); bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 20, -1.6)); bpy.context.object.data.materials.append(gr)


def by_thing(kind, side, R, at):
    """The hand's place, given where the thing it holds is in the world (R columns: the thing's own axes)."""
    g = GRIPS[kind]; Rh = np.array(g["R"]); p = np.array(g["at"]) * M; f = np.diag([side, 1.0, 1.0]); R = np.asarray(R, float)
    Rw = R @ (np.diag([side, 1, 1]) @ Rh.T @ f) if side < 0 else R @ Rh.T; return Rw, np.asarray(at) - Rw @ (f @ p)


def eye(lens=35, aim=(0, 1, 0), stop=5.6, focus=0.35, at=(0, 0, 0)): X.camera(at, tuple(np.array(at) + np.array(aim)), lens, stop); S.camera.data.dof.focus_distance = focus; S.camera.data.clip_start = 0.02


if __name__ == "__main__":
    r = int(env("RES", 900)); X.setup(int(r * float(env("ASPECT", 1.6))), r, int(env("SAMPLES", 96))); kind = env("WHAT", "phone")
    if kind == "phone":
        a = turn("x", -28) @ turn("z", 6) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]).T.T; R = np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1).astype(float); R = turn("x", -24) @ turn("z", -5) @ R; at = np.array([0.012, 0.330, -0.115]); phone(R, at); Rh, ph = by_thing("phone", 1, R, at); hand("phone", 1, (Rh, ph), arm=turn("x", 12)); night(); eye(40, (0.0, 1, -0.30), 5.6, 0.34)
    if env("CHECK"):
        for o in [o for o in S.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
        S.world.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.25, 0.25, 1); lamp((-0.6, 0, 0.8), 8, 0.4, (1, 1, 1), (0, 0.33, -0.1))
        for i, (e, a) in enumerate(((( 0, 0, 0), (0, 0.33, -0.10)), ((0.6, 0.2, 0.0), (0, 0.33, -0.12)), ((0.05, 0.9, 0.0), (0, 0.33, -0.12)), ((-0.45, 0.05, 0.15), (0, 0.33, -0.12)))): X.camera(e, a, 55, 32); S.camera.data.dof.focus_distance = 0.4; S.render.filepath = str(P / f"shots/{env('OUT', 'fp')}_{i}.png"); bpy.ops.render.render(write_still=True)
        sys.exit()
    S.render.filepath = str(P / f"shots/{env('OUT', 'fp')}.png"); bpy.ops.render.render(write_still=True); print("SHOT")
