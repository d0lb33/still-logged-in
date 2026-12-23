"""Where Sam's head and hands join his body, for people/ and the hands. /opt/miniconda3/bin/python3 things/_sam_contract.py -> build/people/sam_body_contract.json"""
import json
import sys
sys.dont_write_bytecode = True
import numpy as np
import _sam_rig as S
from _sam_rig import V, unit
P, F = S.base(); W = S.weights(); J0 = S.REST


def cut(P, F, at, n, near, far):
    """The body cut by a plane: 64 points round the piece within `far` of `near`, evenly spaced by angle."""
    d = (P - at) @ n; Q = []
    for i in range(4):
        a, b = F[:, i], F[:, (i + 1) % 4]; k = (d[a] < 0) != (d[b] < 0); t = d[a[k]] / (d[a[k]] - d[b[k]]); Q.append(P[a[k]] + t[:, None] * (P[b[k]] - P[a[k]]))
    Q = np.concatenate(Q); Q = Q[np.linalg.norm(Q - near, axis=1) < far]; c = (Q.min(0) + Q.max(0)) / 2; u = unit(np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.9 else V(1, 0, 0)); v = np.cross(n, u); a = np.arctan2((Q - c) @ v, (Q - c) @ u); o = np.argsort(a); r = np.hypot((Q - c) @ u, (Q - c) @ v)[o]; g = np.arange(64) / 64 * 2 * np.pi - np.pi; r = np.interp(g, a[o], r, period=2 * np.pi); return c, c + r[:, None] * (np.cos(g)[:, None] * u + np.sin(g)[:, None] * v)


def m4(R, rest, now): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = now - R @ rest; return M
r = lambda a: np.asarray(a).round(5).tolist()
def neckline(a=0.088, front=-0.062, back=0.062, n=64, top=1.545):
    """Where a crew neck lies: an oval seen from above, dropped on to his shoulders."""
    t = np.arange(n) / n * 2 * np.pi; T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); T = P[T]; T = T[(T[:, :, 2].max(1) > 1.38) & (T[:, :, 2].min(1) < top) & (np.abs(T[:, :, 0]).max(1) < 0.16)]; o = []
    for q in t:
        x, y = a * np.sin(q), (front + back) / 2 - (back - front) / 2 * np.cos(q); A, B, C = T[:, 0, :2], T[:, 1, :2] - T[:, 0, :2], T[:, 2, :2] - T[:, 0, :2]; d = B[:, 0] * C[:, 1] - B[:, 1] * C[:, 0] + 1e-15; u = ((x - A[:, 0]) * C[:, 1] - (y - A[:, 1]) * C[:, 0]) / d; v = (B[:, 0] * (y - A[:, 1]) - B[:, 1] * (x - A[:, 0])) / d; k = (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6); z = T[k, 0, 2] + u[k] * (T[k, 1, 2] - T[k, 0, 2]) + v[k] * (T[k, 2, 2] - T[k, 0, 2]); z = z[z < top]; o.append((x, y, z.max() if len(z) else np.nan))
    o = np.array(o); k = np.isnan(o[:, 2]); o[k, 2] = np.interp(t[k], t[~k], o[~k, 2], period=2 * np.pi); return o


ring = neckline(); from scipy.ndimage import gaussian_filter1d; ring[:, 2] = gaussian_filter1d(ring[:, 2], 1.5, mode="wrap"); c = ring.mean(0); n = unit(np.linalg.svd(ring - c)[2][2]); n *= np.sign(n[2])
out = dict(READ_ME="Written by things/_sam_contract.py (helper wardrobe). Metres. Matrices are 4x4, row lists, column vectors: p_pose = M @ (p, 1). The figure faces -Y, his or her left is +x, Z is up. seat_* are in the Halden's own space (the car's nose is at -Y in things/halden.py), stand and look have their origin on the ground between his feet.",
    explain=dict(head_space="The space people/ makes the head in, in metres: 0 between the pupils, x his left, -Y forwards, Z up. (kit millimetres (x, f, z) are (x, -f, z) / 1000 here.) The rest pose of the body is this space moved by rest_eyes.",
        rest_eyes="Where the point between the pupils is when the body stands in its rest pose: body_rest = head_space + rest_eyes.",
        neck_ring="64 points of a closed ring round the base of the neck, in head_space at rest, lower in front than behind. The T-shirt's neckband lies on it. Skin must go on at least 15 mm below it; my cloth hides everything from there.",
        head_pivot="Head space. The head turns and nods about this point (top of the spine). Turn head_pose about it for small looks: up to 25 degrees either way and 15 up or down stays clear of the collar.",
        neck_pivot="Head space. The neck bends about this point, at its base.",
        skull="poses.*.skull: head_space -> pose for everything above the jaw line (z > -0.075 m).",
        neck="poses.*.neck: head_space -> pose for the middle of the neck (about z = -0.115).",
        chest="poses.*.chest: head_space -> pose for the skin at and below neck_ring. Blend skull -> neck between z -0.075 and -0.115 and neck -> chest from there to the ring, best with dual quaternions so the neck keeps its thickness.",
        eyes="poses.*.eyes: where the point between the pupils ends up. Handy for a camera.",
        hand_space="A hand's own axes, 0 at the wrist joint: x toward the thumb, y out of the back of the hand, z along the fingers (the same as people/hand.py in metres). The left hand is the mirror image: x still points at its thumb.",
        hands="poses.*.hand_R / hand_L: hand_space -> pose. For the left the matrix has a negative determinant, because it maps the thumb-back-fingers axes of a right-hand model: feed the right-hand mesh straight through and flip its faces.",
        wrist_ring="poses.*.ring_R / ring_L: centre, axis (toward the hand), and 64 points of the bare wrist in pose space. The cuff ends about 8 mm from it toward the hand. Bring the forearm skin at least 60 mm up inside the sleeve.",
        hidden="hand_L in stand and look is in the jacket pocket: no hand need be drawn.", phone="stand: the right hand holds the phone against the right ear. look: the phone is lowered to chest height, screen toward his face.", laps="seat_a hands together in the lap (the usual one, left thumb over right). seat_b left hand on his left thigh, right hand in the lap. seat_c cold: both hands drawn in to the belly, elbows tight, shoulders 1 cm higher."),
    rest_eyes=r(S.EYES), neck_ring=r(ring - S.EYES), neck_ring_centre=r(c - S.EYES), neck_ring_axis=r(n), head_pivot=r(J0["skull"] - S.EYES), neck_pivot=r(J0["neck"] - S.EYES), poses={})
print(ring[::8].round(3).tolist())
for k in (("seat_a", "seat_b", "seat_c") if S.LAP else ()) + ("stand", "look"):
    J, R = S.place(k.replace("_", " ")); Q = S.skin(P, W, J, R); q = {}
    for name, b, j in (("skull", "head", "skull"), ("neck", "neck", "neck"), ("chest", "chest", "chest")): q[name] = r(m4(R[b], J0[j] - S.EYES, J[j]))
    q["eyes"] = r(S.eyes(J, R))
    for h in "RL": H = R["hand" + h] @ S.HANDREST[h]; q["hand_" + h] = r(m4(H, 0 * J["wrist" + h], J["wrist" + h])); ax = unit(J["wrist" + h] - J["elbow" + h]); cc, rr = cut(Q, F, J["wrist" + h] - ax * 0.012, ax, J["wrist" + h], 0.055); q["ring_" + h] = dict(centre=r(cc), axis=r(ax), points=r(rr))
    out["poses"][k] = q; print(k, "eyes", q["eyes"], "ring across", [np.ptp(np.array(q["ring_" + h]["points"]), axis=0).round(3).tolist() for h in "RL"])
print("neck ring across", np.ptp(ring, axis=0).round(3), "lowest", (ring[:, 2] - S.EYES[2]).min().round(3)); (S.ROOT / f"build/people/{S.WHO}_body_contract.json").write_text(json.dumps(out, separators=(",", ":")).replace('"poses"', '\n"poses"').replace('"explain"', '\n"explain"'))
