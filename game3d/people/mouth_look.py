"""The inside of the mouth by itself, plainly lit. NAME=sam OUT=x"""
import sys
from pathlib import Path
import bpy, numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import shot as X; from shot import P, S, env, lamp, mesh, plain
d = np.load(P / f"{env('NAME', 'sam')}_{env('FROM', 'cast')}.npz"); K = np.array([1, -1, 1]) * 0.001; X.setup(700, 700, 32)
for n, c in (("teeth", (0.6, 0.55, 0.45)), ("gum", (0.35, 0.10, 0.09)), ("mouth", (0.2, 0.05, 0.05)), ("tongue", (0.4, 0.12, 0.1))):
    if n + "_V" in d.files and not (n == "mouth" and env("BARE")): mesh(n, d[n + "_V"] * K, d[n + "_F"], plain(n, c, 0.4))
X.light("soft")
for i, (a, b, f) in enumerate((((0, -0.5, -0.07), (0, 0.03, -0.075), 170), ((0.35, -0.38, -0.03), (0, 0.03, -0.075), 170), ((0, -0.3, 0.25), (0, 0.03, -0.08), 140))): X.camera(a, b, f, 32); S.camera.data.dof.use_dof = False; S.render.filepath = str(P / f"look/{env('OUT', 'mouth')}_{i}.png"); bpy.ops.render.render(write_still=True)
