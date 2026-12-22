"""The boots alone. Blender -b --factory-startup -P people/boots_shot.py"""
import sys; from pathlib import Path; import bpy, numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import shot as X; from shot import P, S, Nodes, mesh
def paint(name, rough=None, **k):
    n = Nodes(name); a = n.add("Attribute"); a.attribute_name = "C"; n.link(a.outputs["Color"], n.b.inputs["Base Color"]); r = n.add("Attribute"); r.attribute_name = "R"; n.link(r.outputs["Fac"], n.b.inputs["Roughness"]); n.set(**k); return n.m if hasattr(n, "m") else bpy.data.materials[name]
def put(name, V, F, C, R, mat): o = mesh(name, V, F, mat); a = o.data.attributes.new("C", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel()); a = o.data.attributes.new("R", "FLOAT", "POINT"); a.data.foreach_set("value", R.astype(np.float32)); return o
def boots(place=lambda V, s: V, tag=""):
    d = np.load(P / "boots.npz"); m = paint("boot" + tag)
    for s in (1, -1):
        for n in ("upper", "sole", "lace", "loop"):
            u = np.unique(d[n + "|F"]); F = d[n + "|F"] if s > 0 else d[n + "|F"][:, ::-1]; put(f"{n}{s}", place(d[n + "|V"] * [s, 1, 1], s), F, d[n + "|C"], d[n + "|R"], m)
if __name__ == "__main__":
    X.setup(900, 700, 48); boots(lambda V, s: V + [s * .075, 0, 0] if s > 0 else V @ np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1.0]]) * [1, 1, 1] + [-.09, -.07, 0]); X.light("soft"); X.camera((0.55, 1.0, 0.45), (0, 0, -0.02), 120, 11); S.render.filepath = str(P / "shots/boots.png"); bpy.ops.render.render(write_still=True)
