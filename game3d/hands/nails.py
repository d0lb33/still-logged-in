"""Where each nail's edge is: walk out from its middle and find the bottom of the groove. -> build/hands/nails.npz: centre (a, s along the last bone), radius at 72 angles, per hand and digit"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); from rig import *
from scipy.sparse import coo_matrix, diags; from scipy.interpolate import LinearNDInterpolator; from scipy.ndimage import gaussian_filter1d
FOUR = dict(thumb=(333, 334, 91, 92), index=(87, 88, 89, 90), middle=(83, 84, 85, 86), ring=(79, 80, 81, 82), little=(75, 76, 77, 78))


def find(who):
    d = np.load(OUT / f"rig_{who}.npz"); G, V = d["G"], d["V"]; N, F = tangent(V, G); e = edges(F); n = len(V); w = 1 / np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1); S = coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); S = diags(1 / np.asarray(S.sum(1)).ravel()) @ S; H = ((S @ V - V) * N).sum(1); H = S @ (S @ H); o = {}                       # + in a groove
    for i, dg in enumerate(DIG):
        b = FIRST[dg] + 2; q = (V - d["J"][b]) @ d["R"][b]; L = np.linalg.norm(d["tip"][i] - d["J"][b]); up = (N @ d["R"][b][:, 1] > -0.15) & d["own"][:, i] & (q[:, 2] > 2) & (q[:, 1] > -2); I = LinearNDInterpolator(q[up][:, [0, 2]], H[up], fill_value=-1)
        c = A([0.0, 0.70 * L]); ro = (6.6 if dg != "thumb" else 9.0) * (0.85 if dg == "little" else 1) * (1.0 if who == "jules" else 1.12)
        for _ in range(3):
            ph = np.linspace(0, 2 * np.pi, 73)[:-1]; r = np.linspace(0.45, 1.75, 80); base = ro * (np.abs(np.cos(ph) / 0.78) ** 3 + np.abs(np.sin(ph) / 1.0) ** 3) ** (-1 / 3); R = base[:, None] * r[None]; h = I(c[0] + R * np.cos(ph)[:, None], c[1] + R * np.sin(ph)[:, None]); h = h - 0.10 * h[h > -1].std() * ((r - 1) / 0.25) ** 2
            # the smoothest strong groove round the loop
            m = len(r); cost = -h / (np.abs(h[h > -1]).max() + 1e-9); D = np.abs(np.arange(m)[:, None] - np.arange(m)[None]) ** 2 * 0.004; T = cost[0].copy(); back = []
            for k in list(range(1, 72)) + list(range(0, 72)): a = T[:, None] + D; j = a.argmin(0); back.append(j); T = a[j, np.arange(m)] + cost[k]
            p = [int(T.argmin())]
            for j in back[::-1][:71]: p.append(int(j[p[-1]]))
            p = A(p[::-1]); rr = gaussian_filter1d(base * r[p], 1.6, mode="wrap"); pt = c + np.stack([rr * np.cos(ph), rr * np.sin(ph)], 1); c = pt.mean(0)
        pt = c + np.stack([rr * np.cos(ph), rr * np.sin(ph)], 1); o[dg] = pt; print(who, dg, "nail wide", np.ptp(pt[:, 0]).round(1), "long", np.ptp(pt[:, 1]).round(1), "from", pt[:, 1].min().round(1), "to", pt[:, 1].max().round(1), "tip", L.round(1))
    return o, H


if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; f, ax = plt.subplots(2, 5, figsize=(26, 13)); s = {}
    for k, who in enumerate(("jules", "sam")):
        o, H = find(who); d = np.load(OUT / f"rig_{who}.npz"); N, F = tangent(d["V"], d["G"])
        for i, dg in enumerate(DIG): b = FIRST[dg] + 2; q = (d["V"] - d["J"][b]) @ d["R"][b]; on = (N @ d["R"][b][:, 1] > 0.0) & d["own"][:, i] & (q[:, 2] > 2) & (q[:, 1] > -2); ax[k, i].scatter(q[on, 0], q[on, 2], c=H[on], cmap="coolwarm", s=26, vmin=-0.02, vmax=0.02); ax[k, i].plot(*np.vstack([o[dg], o[dg][:1]]).T, "k"); ax[k, i].set_aspect("equal"); s[f"{who}_{dg}"] = o[dg]
    plt.tight_layout(); plt.savefig(OUT / "nails.png", dpi=60); np.savez(OUT / "nails.npz", **s)
