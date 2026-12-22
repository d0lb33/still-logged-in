"""Clay pictures of the grips. hands/see.py WHO grip,grip OUT -> build/hands/shots/OUT.png (one row a grip: palm side, thumb side, back, from the thumb and the front). Runs itself again in Blender."""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); from persons import OUT as P, asked
A = np.array


def turned_mesh(prof, n=40): a = np.linspace(0, 2 * np.pi, n, endpoint=False); q = [(0.01, prof[0][1])] + list(prof) + [(0.01, prof[-1][1])]; V = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], 1) for r, z in q]); I = np.arange(len(V)).reshape(-1, n); return V, np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4)
def plate(half, r):
    a = np.concatenate([np.radians(k * 90 + np.linspace(0, 90, 8)) for k in range(4)]); s = np.repeat([[1, 1], [-1, 1], [-1, -1], [1, -1]], 8, 0); o = np.stack([s[:, 0] * (half[0] - r) + r * np.cos(a), s[:, 1] * (half[1] - r) + r * np.sin(a)], 1); n = len(o); V = np.vstack([np.c_[o * k, np.full(n, z)] for k, z in ((0.001, -half[2]), (0.96, -half[2]), (1, -half[2] + 1.4), (1, half[2] - 1.4), (0.97, half[2]), (0.001, half[2]))]); I = np.arange(len(V)).reshape(-1, n); return V, np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4)
def thing(k):
    import grip as g
    if k in ("phone", "ear", "pick") or k.startswith("side"): return plate(g.PHONE, 9.8)
    if k == "key": V, F = plate((3.5, 20, 1.1), 0.8); W, E = turned_mesh([(12.5, -1.2), (12.5, 1.2)]); return np.vstack([V + [0, 28, 0], W]), np.vstack([F, E + len(V)])
    if k == "wheel": a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 121)[:-1], np.linspace(0, 2 * np.pi, 17)[:-1], indexing="ij"); V = np.stack([(187 + 14.2 * np.cos(b)) * np.cos(a), (187 + 14.2 * np.cos(b)) * np.sin(a), 14.2 * np.sin(b)], -1); I = np.arange(120 * 16).reshape(120, 16); return V.reshape(-1, 3), np.stack([I, np.roll(I, -1, 0), np.roll(np.roll(I, -1, 0), -1, 1), np.roll(I, -1, 1)], -1).reshape(-1, 4)
    if k == "wall": return A([[-150, -150, 0], [150, -150, 0], [150, 150, 0], [-150, 150, 0.0]]), A([[0, 1, 2, 3]])
    return turned_mesh(dict(gear=g.KNOB, crank=g.CRANK, brake=[(14.4, -66), (14.4, 66)], handle=[(9.5, -90), (9.5, 90)])[k])


if os.environ.get("SEE"):
    import bpy
    d = np.load(P / f"see_{os.environ.get('SEE') or who}.npz", allow_pickle=True); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "BLENDER_WORKBENCH"; h = S.display.shading; h.light = "STUDIO"; h.color_type = "OBJECT"; h.show_cavity = True; h.show_shadows = True; S.display.render_aa = "8"; S.render.resolution_x = S.render.resolution_y = 420; from mathutils import Vector; w = bpy.data.worlds.new("w"); S.world = w; w.color = (0.1, 0.1, 0.11)
    def mesh(V, F, c): me = bpy.data.meshes.new("m"); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); o = bpy.data.objects.new("m", me); S.collection.objects.link(o); o.color = c; return o
    C = bpy.data.cameras.new("c"); C.type = "ORTHO"; C.ortho_scale = 260; C.clip_end = 5000; cam = bpy.data.objects.new("c", C); S.collection.objects.link(cam); S.camera = cam
    for k in d["names"]:
        a, b = mesh(d["V_" + k], d["F"], (0.75, 0.55, 0.42, 1)), mesh(d["TV_" + k], d["TF_" + k], (0.12, 0.2, 0.3, 1))
        if k.startswith("side"):                                                # as the player sees it, from above, from behind, from its end
            from mathutils import Matrix
            x, y, z = [Vector(c) for c in d["R_" + k].T]; at = Vector(d["A_" + k]) - y * 40
            for i, (v, up) in enumerate(((z, x), (x * 0.8 + z * 0.6, x), (-z, x), (-y + z * 0.3, x))): v = v.normalized(); r = up.cross(v).normalized(); cam.location = at + v * 900; cam.rotation_euler = Matrix((r, v.cross(r), v)).transposed().to_euler(); S.render.filepath = str(P / f"tmp_{os.environ.get('SEE') or who}_{k}_{i}.png"); bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(a); bpy.data.objects.remove(b); continue
        for i, (v, up) in enumerate((((0, -1, 0.0), "Y"), ((1, -0.15, 0.1), "Y"), ((0, 1, 0), "Y"), ((0.55, -0.55, 0.75), "Y"))): cam.location = Vector((0, -15, 75)) + Vector(v) * 900; cam.rotation_euler = (-Vector(v)).to_track_quat("-Z", up).to_euler(); S.render.filepath = str(P / f"tmp_{os.environ.get('SEE') or who}_{k}_{i}.png"); bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(a); bpy.data.objects.remove(b)
elif __name__ == "__main__":
    from grip import *; from PIL import Image
    who, names, out = asked(), sys.argv[2].split(","), sys.argv[3]; g = Grip(who); J = json.load(open(P / (sys.argv[4] if len(sys.argv) > 4 else f"grip_{who}.json"))); o = dict(names=names); G = g.G[:, ::2, ::2]; F = np.stack([G[:, :-1, :-1], G[:, :-1, 1:], G[:, 1:, 1:], G[:, 1:, :-1]], -1).reshape(-1, 4); o["F"] = F
    for k in names: q = J[k]; T, _ = g.B(q["fingers"], q["cup"]); M, t = world(g.J, T); o["V_" + k] = skin(g.V, g.W, M, t); V, E = thing(k); o["TV_" + k] = V @ A(q["R"]).T + A(q["at"]); o["TF_" + k] = E; o["R_" + k] = A(q["R"]); o["A_" + k] = A(q["at"])
    np.savez(P / f"see_{os.environ.get('SEE') or who}.npz", **o); subprocess.run(["/Applications/Blender.app/Contents/MacOS/Blender", "-b", "--factory-startup", "-P", __file__], env=dict(os.environ, SEE=who), stdout=subprocess.DEVNULL); r = [np.hstack([np.array(Image.open(P / f"tmp_{os.environ.get('SEE') or who}_{k}_{i}.png").convert("RGB")) for i in range(4)]) for k in names]; Image.fromarray(np.vstack(r)).save(P / f"shots/{out}.png"); [(P / f"tmp_{os.environ.get('SEE') or who}_{k}_{i}.png").unlink() for k in names for i in range(4)]; print("SHOT")
