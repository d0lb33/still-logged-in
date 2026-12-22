"""Each digit seen from its side and from its back, with the joints drawn over it. -> build/hands/joints_WHO.png"""
import json, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); from rig import *
for who in ("jules", "sam"):
    if (OUT / f"rig_{who}.npz").exists() and len(sys.argv) > 1: d = np.load(OUT / f"rig_{who}.npz"); G, V, J, R = d["G"], d["V"], d["J"], d["R"]; N, F = tangent(V, G)
    else: G, U, V = load(who); N, F = tangent(V, G); J = joints(V, N, who, json.load(open(OUT / "rings.json"))); R = None
    f, ax = plt.subplots(2, 5, figsize=(30, 14)); C = V[F].mean(1); Cn = N[F].mean(1)
    for c, n in enumerate(DIG):
        b = FIRST[n]; b0 = b + (n == "thumb"); z = unit(J[b + 2] - J[b0]); p = J[b + 1]; q = np.cross(J[b + 2] - J[b + 1], J[b + 1] - J[b0]) if n != "thumb" else A([0.3, 1, 0.1]); x = unit(q) if n != "thumb" else unit(np.cross(A([0.7, 0.7, 0.0]), z)); y = np.cross(z, x) 
        if R is not None: x, y = R[b + 1][:, 0], R[b + 1][:, 1]; z = np.cross(x, y)
        if (y @ [0, 1, 0]) < 0: x, y = -x, -y
        for r, (h, w) in enumerate(((y, x), (x, y))):
            on = (np.abs((C - p) @ x) < 13) & (np.abs((C - p) @ z) < 85) & (Cn @ w > 0); o = np.argsort(C[on] @ w); q = C[on][o]; s = (Cn[on][o] @ unit(w + 0.8 * h + 0.5 * z)).clip(0, 1); ax[r, c].scatter((q - p) @ z, (q - p) @ h, c=s, cmap="gray", s=5, vmin=0, vmax=1); 
            for j in range(b, b + 3): ax[r, c].plot((J[j] - p) @ z, (J[j] - p) @ h, "r+", ms=22, mew=2)
            if R is not None:
                for j in range(b, b + 3): e = J[j] + R[j][:, 1] * 9; ax[r, c].plot([(J[j] - p) @ z, (e - p) @ z], [(J[j] - p) @ h, (e - p) @ h], "c"); e = J[j] + R[j][:, 0] * 9; ax[r, c].plot([(J[j] - p) @ z, (e - p) @ z], [(J[j] - p) @ h, (e - p) @ h], "y")
            ax[r, c].set_aspect("equal"); ax[r, c].set_title(f"{who} {n}"); ax[r, c].set_xlim(-65, 60); ax[r, c].set_ylim(-28, 28); ax[r, c].grid(alpha=0.4); ax[r, c].set_xticks(range(-60, 61, 10))
    plt.tight_layout(); plt.savefig(OUT / f"joints_{who}.png", dpi=62)
