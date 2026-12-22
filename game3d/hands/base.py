"""One numbering for both hands, in millimetres, as RIGHT hands. x towards the thumb, y out of the back, z towards the fingertips, origin in the wrist.
hands/base.py -> build/hands/base.npz: G [face, 9, 9] points of each coarse face at the finest level (every 2nd and 4th give the coarser ones), jules / sam points, U picture places."""
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parents[1] / "build/hands"; A = np.array
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)


def grids(F0, F3, at, faces):
    """Walk the 64 small quads of each coarse face into a 9 x 9 sheet: [f, y, x], corner a at 0,0, b along x, d along y."""
    G = np.zeros((len(faces), 9, 9), int)
    for i, f in enumerate(faces):
        q = F3[at[f]:at[f] + 64]; edge = {}
        for t in q:
            for k in range(4): edge[t[k], t[(k + 1) % 4]] = np.roll(t, -k)
        first = next(np.roll(t, -int(np.where(t == F0[f, 0])[0][0])) for t in q if F0[f, 0] in t); row = first
        for y in range(8):
            c = row
            for x in range(8):
                G[i, y, x], G[i, y, x + 1], G[i, y + 1, x + 1], G[i, y + 1, x] = c
                if x < 7: c = np.roll(edge[c[2], c[1]], 1); c = A([c[1], c[2], c[3], c[0]]) if c[0] != c[0] else np.roll(edge[(G[i, y + 1, x + 1], G[i, y, x + 1])], -1)
            if y < 7: row = edge[(row[3], row[2])]
    return G


if __name__ == "__main__":
    d = np.load(OUT / "src.npz"); F0 = d["female0_F"]; V0 = d["female0_V"]; FM = d["male0_F"]; key = {tuple(sorted(f)): i for i, f in enumerate(FM.tolist())}
    c = V0[F0].mean(1); near = np.where((c[:, 0] > 0.26) & (c[:, 2] < 1.02))[0]; o = {}
    # frame from rough places on her hand: wrist, middle knuckle, first and little knuckles
    def frame(V):
        M = V * [-1, 1, 1]                                                       # her left hand turned into a right one
        return M
    G = grids(F0, d["female3_F"], d["female_at"], near); U0 = d["female0_U"][near]
    male = A([key[tuple(sorted(F0[f]))] for f in near]); rot = [int(np.where(FM[m] == F0[f, 0])[0][0]) for f, m in zip(near, male)]; F_ = np.stack([np.roll(FM[m], -r) for m, r in zip(male, rot)]); assert (F_ == F0[near]).all()
    GM = grids(np.vstack([F_]), d["male3_F"], d["male_at"][male], range(len(male)))
    used, inv = np.unique(G, return_inverse=True); inv = inv.reshape(G.shape); mv = np.zeros((len(used), 3)); mv[inv.ravel()] = d["male3_V"][GM.ravel()]; mu = np.zeros((len(used),), int); mu[inv.ravel()] = GM.ravel(); assert (mu[inv] == GM).all()
    np.savez(OUT / "raw.npz", G=inv[:, :, ::-1], female=d["female3_V"][used] * [-1000, 1000, 1000], male=mv * [-1000, 1000, 1000], U=U0[:, [1, 0, 3, 2]]); print(len(near), len(used))
    # ---- stand each hand in its own frame
    r = np.load(OUT / "raw.npz"); G, U = r["G"], r["U"]; cor = G[:, [0, 0, 8, 8], [0, 8, 8, 0]]; L = np.concatenate([np.stack([G[:, :-1, :-1], G[:, :-1, 1:], G[:, 1:, 1:], G[:, 1:, :-1]], -1).reshape(-1, 4)])
    s = {}; o = dict(G=G, U=U, F=L)
    for k, who, cut in (("female", "jules", 742), ("male", "sam", 762)):
        V = r[k].astype(float); t = V[V[:, 2] < cut]; t = t[np.argsort(t[:, 1])]; gap = np.sort(np.argsort(-np.diff(t[:, 1]))[:3]) + 1; tips = [q[np.argmin(q[:, 2])] for q in np.split(t, gap)]; print(who, "tips", np.round(tips))
        # her fingers fan in the plane of the palm: its normal is the least spread of the points of palm and fingers
        arm = V[V[:, 2] > V[:, 2].max() - 40].mean(0); mid = tips[1]; pal = V[(V[:, 2] > cut + 45) & (V[:, 2] < cut + 100)]; c = pal.mean(0); w = np.linalg.svd(pal - c, full_matrices=False)[2]; print(np.round(c), np.round(w, 2))
        wr = V[np.abs(V[:, 2] - (cut + 128)) < 8].mean(0); z = unit(c - wr); y = w[2]; y = y * np.sign(-y[0]); y = unit(y - z * (y @ z)); x = np.cross(y, z); R = np.stack([x, y, z]); Q = (V - wr) @ R.T; print(np.round(R, 2), Q.min(0).round(), Q.max(0).round()); s["V_" + who], s["F_" + who] = Q, L; o[who] = Q
    np.savez(OUT / "t.npz", **s); np.savez(OUT / "base.npz", **o)
