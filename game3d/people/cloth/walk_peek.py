"""The bones walking, eight moments from the side and from behind, drawn as lines (never the bare body). /opt/miniconda3/bin/python3 people/cloth/walk_peek.py NAME"""
import sys; from pathlib import Path; import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent)); import _j_rig as S
d = np.load(S.ROOT / f"build/people/walk_{sys.argv[1]}.npz"); im = Image.new("RGB", (8 * 230, 900), (235, 235, 235)); dr = ImageDraw.Draw(im); L = [("pelvis", "waist"), ("waist", "chest"), ("chest", "neck"), ("neck", "skull")] + [(a + n, b + n) for n in "RL" for a, b in (("clav", "shoulder"), ("shoulder", "elbow"), ("elbow", "wrist"), ("hip", "knee"), ("knee", "ankle"))]
for c, k in enumerate(range(0, 64, 8)):
    J = {n[2:]: d[n][k] for n in d.files if n[:2] == "J_"}; R = {n[2:]: d[n][k] for n in d.files if n[:2] == "R_"}; top = J["skull"] + R["head"] @ (S.REST["top"] - S.REST["skull"]); eye = S.eyes(J, R); toe = {n: J["ankle" + n] + R["foot" + n] @ (S.REST["toe" + n] - S.REST["ankle" + n]) for n in "LR"}
    for row, u in enumerate(([0, 1, 0], [-1, 0, 0])):
        q = lambda p: (115 + c * 230 + float(p @ np.array(u, float)) * 215, 430 + row * 450 - p[2] * 215); [dr.line([q(J[a]), q(J[b])], fill=(200, 60, 40) if a[-1] == "L" and a != "skul" else (40, 80, 180) if a[-1] == "R" else (40, 40, 40), width=6) for a, b in L]; [dr.line([q(J["ankle" + n]), q(toe[n])], fill=(200, 60, 40) if n == "L" else (40, 80, 180), width=6) for n in "LR"]; dr.line([q(J["skull"]), q(top)], fill=(40, 40, 40), width=14); x, y = q(eye); dr.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(0, 0, 0)); dr.line([(c * 230, 430 + row * 450), (c * 230 + 230, 430 + row * 450)], fill=(150, 150, 150))
im.save(S.ROOT / "build/people/coat/walk_peek.png")
