"""Sam's hands in his lap: the right one rests on his thighs, half closed; the left one lies round it, thumb on thumb. /opt/miniconda3/bin/python3 things/_sam_hands.py
The skin and its bones are made in hands/ (rig_sam.npz, only read here). -> art/sam_lap.json (wrists, for the sleeves), build/wardrobe/hands.npz (skin, metres, car space)"""
import json
import sys
sys.dont_write_bytecode = True
import numpy as np
import _sam_drape as D
import _sam_rig as S
sys.path.insert(0, str(S.ROOT / "hands"))
import grip as G
import rig as RIG
from _sam_rig import V, unit

SOFT = dict(index=(30, 34, 20, 2), middle=(36, 40, 24, 0), ring=(40, 42, 25, -3), little=(42, 38, 22, -8), thumb=(4, 10, 6, 14, 18), cup=7)
OVER = dict(index=(26, 40, 24, 3), middle=(30, 44, 26, 0), ring=(33, 44, 26, -3), little=(34, 40, 24, -7), thumb=(2, 6, 4, 12, 16), cup=6)
RIGHT = ((-0.396, 0.026, 0.697), (-0.36, -0.30, 0.88), (0.74, -0.66, -0.10))      # the middle of the palm, where the back faces, where the fingers point
LEFT = ((0.006, 0.004, 0.014), (0.36, -0.38, 0.85), (-0.80, -0.58, -0.20))          # the same, counted from the back of the right hand
FLIP = np.diag([-1.0, 1, 1])


def feel(hulls):
    """Distance in millimetres to the nearest of some shapes: (hull, thickness of the cloth on it in mm)."""
    return lambda P: np.min([np.asarray(h.near(P * 0.001, 0.09)[2], float) * 1000 - t for h, t in hulls], 0)


def elbow_bend(J, n, H, w):
    """Degrees the hand is bent against the forearm."""
    e = J["elbow" + n]; return np.degrees(np.arccos(np.clip(unit(w - e) @ H[:, 2], -1, 1)))


if __name__ == "__main__":
    g = G.Grip(S.HANDS); man = D.Man(); J, R = S.place("seat start"); body = man.at((J, R)); T = np.concatenate([g.F[:, [0, 1, 2]], g.F[:, [0, 2, 3]]]); use = np.unique(np.load(S.ROOT / f"build/hands/maps/{S.HANDS}_uv.npz")["keep"]); keep = g.G[use]; Fk = np.stack([keep[:, :-1, :-1], keep[:, :-1, 1:], keep[:, 1:, 1:], keep[:, 1:, :-1]], -1).reshape(-1, 4); out, lap = {}, {}
    trunk = D.Hull(body, man.part["trunk"]); mirror = D.Hull(body * [-1, 1, 1], man.part["trunk"][:, ::-1])
    def lay(n, palm, back, fingers): H = S.hand(n, back, fingers); return H, (V(*palm) - H @ V(0, 0, 0.060)) * 1000      # palm: the middle of the hand
    num = lambda f: np.concatenate([np.concatenate([f["fingers"][d] for d in G.DIG[1:]]), f["fingers"]["thumb"], [f["cup"]]])
    H, w = lay("R", RIGHT[0], *RIGHT[1:]); q = g.solve(feel([(trunk, 5.5)]), SOFT, H.T, -H.T @ w, touch=[("palm:-28,45", 1.0, 0.8), ("little.mid", 1.0, 0.8), ("ring.tip", 1.0, 0.6), ("middle.tip", 1.0, 0.6), ("little.tip", 1.0, 0.6)], free=(0.30, 0.8), stiff=2.6)
    HR = np.array(q["R"]).T; wR = -HR @ np.array(q["at"]); x = num(q); P, *_ = g.place(x, np.arange(len(g.V))); right = P @ HR.T + wR; J["elbowR"] = S.place("seat start")[0]["elbowR"]; print("right wrist", (wR / 1000).round(3), "moved", (wR - w).round(1), "bend", elbow_bend(J, "R", HR, wR / 1000).round(1))
    # the left one is solved as a right hand in a mirrored car
    rm = right * [-1, 1, 1]; lump = D.Hull(rm * 0.001, T[:, ::-1]); near = lambda p: rm[int(np.argmin(np.linalg.norm(g.V - p, axis=1)))]; on = near(g.J[10] * 0.72 + V(4, 14, 0)); thumb = near(g.J[6] + g.R[6][:, 1] * 9 + g.R[6][:, 2] * 4)
    c = right[int(np.argmin(np.linalg.norm(g.V - (g.J[10] * 0.72 + V(4, 14, 0)), axis=1)))] / 1000; H, w = lay("L", c + V(*LEFT[0]), *LEFT[1:]); H, w = FLIP @ H, FLIP @ w
    q = g.solve(feel([(mirror, 5.5), (lump, 0.0)]), OVER, H.T, -H.T @ w, touch=[("palm:0,62", 1.0, 1.0), ("palm:10,80", 1.0, 0.8), ("index.mid", 0.5, 0.7), ("middle.mid", 0.5, 0.7), ("ring.mid", 0.5, 0.6), ("index.tip", 0.2, 1.0), ("middle.tip", 0.2, 1.0), ("ring.tip", 0.2, 1.0), ("little.tip", 0.4, 0.8), ("thumb.tip", 0.0, 1.0)], near=[("thumb.tip", thumb, 0.35)], free=(0.45, 1.0), seeds=3, stiff=1.6)
    HL = np.array(q["R"]).T; wL = -HL @ np.array(q["at"]); y = num(q); P, *_ = g.place(y, np.arange(len(g.V))); left = (P @ HL.T + wL) @ FLIP; print("left moved", (wL - w).round(1)); HL, wL = FLIP @ HL, FLIP @ wL; print("left wrist", (wL / 1000).round(3), "bend", elbow_bend(J, "L", HL, wL / 1000).round(1))
    for n, H, w in (("R", HR, wR), ("L", HL, wL)): lap[n] = dict(turn=H.round(6).tolist(), at=(w / 1000).round(6).tolist())
    (S.ROOT / f"art/{S.WHO}_lap.json").write_text(json.dumps(lap)); S.LAP = {n: (np.array(q["turn"]), np.array(q["at"])) for n, q in lap.items()}; J, R = S.place("seat a")
    def whole(num_, H, w, n):
        """The hand again, with its forearm turned to where the elbow is."""
        fl = np.eye(3) if n == "R" else FLIP; h, v, e = fl @ H, fl @ w, fl @ J["elbow" + n] * 1000; T_, _ = g.B(*g.fingers(num_)); T_[1] = RIG.reach(g.R[0], h, v, e); M0 = h @ T_[1].T; z = g.V[:, 2]; k = (z < -45) & (z > -80)
        for _ in range(3): M, t = RIG.world(g.J, T_, (M0, v)); c = RIG.skin(g.V[k], g.W[k], M, t).mean(0); M0 = S.between(v - c, v - e) @ M0; T_[1] = M0.T @ h      # the middle of its skin runs up the middle of the sleeve
        M, t = RIG.world(g.J, T_, (M0, v)); return RIG.skin(g.V, g.W, M, t) @ fl / 1000
    np.savez(S.WORK / "hands.npz", R=whole(x, HR, wR, "R"), L=whole(y, HL, wL, "L"), F=Fk, x=x, y=y, HR=HR, HL=HL, wR=wR, wL=wL)
