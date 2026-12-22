"""What the player sees. IN=pose WHAT=phone OUT=... LIGHT=night,room Blender -b --factory-startup -P hands/fp.py -> build/hands/shots/OUT_light.png
The eye is at 0, looking along +y, z up. The phone is 0.35 m away; the hand goes where the phone needs it."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); from shot import *
import bmesh
ART = ROOT / "art/people"


def turn(ax, d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], float)


def cloth(name, base, wet=0.0, scale=1.0):
    """Waxed cotton: a fine twill, colour that wanders, shine only where it is wet."""
    n = Nodes(name); t = n.add("TexCoord"); w = n.add("TexWave"); w.inputs["Scale"].default_value = 0.95 * scale; w.inputs["Distortion"].default_value = 0.6; w.bands_direction = "DIAGONAL"; n.link(t.outputs["UV"], w.inputs[0]); no = n.add("TexNoise"); no.inputs["Scale"].default_value = 0.035; no.inputs["Detail"].default_value = 5; n.link(t.outputs["UV"], no.inputs[0]); r = n.add("ValToRGB"); r.color_ramp.elements[0].position = 0.42; r.color_ramp.elements[1].position = 0.60; n.link(no.outputs[0], r.inputs[0])
    mix = n.add("Mix", data_type="RGBA"); n.link(r.outputs[0], mix.inputs[0]); mix.inputs[6].default_value = (*(np.array(base) * 1.5), 1); mix.inputs[7].default_value = (*(np.array(base) * 0.7), 1); n.link(mix.outputs[2], n.b.inputs["Base Color"]); n.link(n.math("SUBTRACT", 0.62, n.math("MULTIPLY", r.outputs[0], 0.45 * wet)), n.b.inputs["Roughness"]); b = n.add("Bump"); b.inputs["Distance"].default_value = 0.00012; n.link(w.outputs[0], b.inputs["Height"]); n.link(b.outputs[0], n.b.inputs["Normal"]); n.set(Sheen_Weight=0.08); return n.m


def sleeve(d, put, wet=0.5):
    mats = dict(coat=cloth("coat", (0.030, 0.034, 0.026), wet), tab=cloth("tab", (0.030, 0.034, 0.026), wet), stitch=plain("thread", (0.05, 0.052, 0.046), 0.7), stud=plain("stud", (0.32, 0.29, 0.24), 0.32, Metallic=1.0), knit=plain("rib", (0.016, 0.017, 0.021), 0.92, Sheen_Weight=0.35))
    for k in mats: mesh(k, put(d["sV_" + k]), d["sF_" + k][:, ::-1], mats[k], d["sU_" + k])


def phone(R, at, bright=0.8, art="screen_call.png"):
    bm = bmesh.new(); hx, hy, hz = 0.03575, 0.0734, 0.00395; N = 16
    ring = lambda x, y, r, z: [(sx * (x - r) + r * math.cos(a), sy * (y - r) + r * math.sin(a), z) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in [math.radians(a0 + 90 * i / (N - 1)) for i in range(N)]]
    e = [(0.0026 * (1 - math.sin(t)), 0.0026 * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 7)]; prof = [(i, -hz + j) for i, j in [(a, b) for a, b in e]] + [(i, hz - j) for i, j in e[::-1]]; rows = [[bm.verts.new(p) for p in ring(hx - i, hy - i, 0.0098 - i * 0.8, z)] for i, z in prof]; n = 4 * N
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rows[0][::-1]); glass = bm.faces.new(rows[-1]); glass.material_index = 1; me = bpy.data.meshes.new("phone"); bm.to_mesh(me); o = bpy.data.objects.new("phone", me); bpy.context.scene.collection.objects.link(o); me.materials.append(plain("phone body", (0.02, 0.021, 0.024), 0.26, Metallic=0.9)); me.materials.append(plain("phone glass", (0.004, 0.004, 0.005), 0.04)); o.matrix_world = Matrix.Translation(at) @ Matrix(R).to_4x4()
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    sc = Nodes("screen"); im = sc.img(ART / art); sc.link(im, sc.b.inputs["Emission Color"]); sc.set(Emission_Strength=bright, Base_Color=(0, 0, 0, 1), Roughness=0.05); q = np.array(ring(hx - 0.0034, hy - 0.0034, 0.0070, hz + 0.00003)); uv = np.stack([q[:, 0] / (2 * hx - 0.0068) + 0.5, q[:, 1] / (2 * hy - 0.0068) + 0.5], 1); c = np.array([[0, 0, hz + 0.00003]]); V = np.vstack([q, c]); T = np.array([(i, (i + 1) % len(q), len(q)) for i in range(len(q))]); s = mesh("screen", V, T, sc.m, np.vstack([uv, [[0.5, 0.5]]])); s.matrix_world = o.matrix_world


def surroundings(kind):
    """night: a street with a sodium lamp behind the left shoulder. room: a dim lobby, warm lamps, grey light from a door."""
    S = bpy.context.scene; w = S.world or bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; v = S.view_settings; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; v.exposure = 0.35; v.use_white_balance = True; v.white_balance_temperature, v.white_balance_tint = 4300, 10; rng = np.random.default_rng(4); bg = w.node_tree.nodes["Background"]
    if kind == "night":
        bg.inputs[0].default_value = (0.004, 0.0065, 0.009, 1); lamp((-1.5, -0.55, 1.25), 42, 0.18, (1.0, 0.52, 0.18), (0, 0.4, -0.1)); lamp((1.6, 1.2, 0.3), 9, 0.8, (0.25, 0.6, 0.65), (0, 0.4, -0.1))
        for i in range(46):
            c = [(1, 0.5, 0.16), (1, 0.62, 0.3), (0.2, 0.6, 0.65), (1, 0.12, 0.08)][rng.choice(4, p=[0.5, 0.25, 0.15, 0.10])]; y = rng.uniform(9, 22); bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.035, location=(rng.uniform(-0.6, 0.6) * y, y, rng.uniform(-0.45, 0.10) * y)); bpy.context.object.data.materials.append(plain("bokeh", (0, 0, 0), Emission_Color=(*c, 1), Emission_Strength=float(rng.uniform(2, 9))))
        g = plain("ground", (0.012, 0.013, 0.015), 0.22)
    else:
        bg.inputs[0].default_value = (0.020, 0.018, 0.016, 1); lamp((-0.9, 0.3, 1.1), 16, 0.35, (1.0, 0.72, 0.42), (0, 0.35, -0.1)); lamp((1.4, -0.6, 0.6), 7, 1.0, (0.75, 0.88, 1.0), (0, 0.35, -0.1)); g = plain("carpet", (0.05, 0.012, 0.010), 0.9)
        for x, y, z, c, s in ((-1.6, 5, 0.6, (1, 0.6, 0.28), 14), (2.4, 6, 0.8, (1, 0.62, 0.3), 12), (0.3, 8, 0.5, (0.7, 0.85, 1), 4)): bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(x, y, z)); bpy.context.object.data.materials.append(plain("lamp", (0, 0, 0), Emission_Color=(*c, 1), Emission_Strength=s))
        bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 9, 0), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(plain("wall", (0.10, 0.07, 0.045), 0.8))
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 20, -1.6)); bpy.context.object.data.materials.append(g)


if __name__ == "__main__":
    r = int(env("RES", 886)); k = env("WHAT", "phone"); d = np.load(P / f"{env('IN', 'pose')}.npz", allow_pickle=True)
    for l in env("LIGHT", "night").split(","):
        S = fresh(); setup(int(r * float(env("ASPECT", 1920 / 886))), r, int(env("SAMPLES", 160))); surroundings(l)
        # the phone: its own axes are across, up, out of the screen; it faces the eye, its top a little away
        R = turn("x", -14) @ turn("z", -4) @ np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], 1); at = np.array([0.015, 0.338, -0.080]); phone(R, at, float(env("BRIGHT", 0.55)))
        to = np.eye(4); to[:3, :3] = R @ d["R_" + k].T * 0.001; to[:3, 3] = at - to[:3, :3] @ d["at_" + k]; put = lambda v: v @ to[:3, :3].T + to[:3, 3]; W = d["arm_" + k]; hand(str(d["WHO"]), d["V_" + k], bend=d["bend_" + k], to=to, m=skin(str(d["WHO"]), float(env("WET", 0)))); sleeve(d, lambda v: put((v - d["J"][1]) @ W.T + d["J"][1])); print("forearm runs", np.round(to[:3, :3] @ W @ d["R0"][:, 2] * 1000, 2), "wrist", np.round(put(d["J"][1]), 3))
        camera((0, 0, 0), (0, 1, -0.10), 24 / 2 / math.tan(math.radians(30)) if not env("LENS") else float(env("LENS")), float(env("STOP", 5.6)), 0.335, 24.0, up="Y"); S.camera.data.sensor_fit = "VERTICAL"; S.camera.data.sensor_height = 24
        if env("ZOOM"): x, z, w = map(float, env("ZOOM").split(",")); c = S.camera.data; c.shift_x, c.shift_y = x, z; c.lens *= w
        shoot(P / f"shots/{env('OUT', 'fp')}_{l}.png")
