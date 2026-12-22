"""The skeleton. hands/rig.py WHO -> build/hands/rig_WHO.npz (rest shape at the finest level, joints, frames, weights).
19 bones: 0 forearm, 1 hand, 2 and 3 the ring and little metacarpals (the palm cups with them), 4-6 thumb, 7-9 index, 10-12 middle, 13-15 ring, 16-18 little.
Every joint's own axes: x the hinge (towards the thumb), y out of the back, z along the bone. Bending is a turn about -x... see turn()."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from persons import PEOPLE, BASES, OUT, PACK, asked
A = np.array; rad = np.radians; RINGS = Path(__file__).with_name('rings.json')
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))
DIG = ("thumb", "index", "middle", "ring", "little"); FIRST = dict(thumb=4, index=7, middle=10, ring=13, little=16); PARENT = [-1, 0, 1, 1, 1, 4, 5, 1, 7, 8, 1, 10, 11, 2, 13, 14, 3, 16, 17]
NAMES = ["forearm", "hand", "cup_ring", "cup_little"] + [f"{d}{i}" for d in DIG for i in (1, 2, 3)]


def about(ax, a):
    """Rotation about ax by a radians; both may be arrays."""
    ax = unit(A(ax, float)); x, y, z = np.moveaxis(ax, -1, 0); o = 0 * x; K = np.stack([np.stack([o, -z, y], -1), np.stack([z, o, -x], -1), np.stack([-y, x, o], -1)], -2); a = np.asarray(a, float)[..., None, None]; return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def tangent(V, G):
    """Outward normals of the finest sheet, and its quads."""
    F = np.stack([G[:, :-1, :-1], G[:, :-1, 1:], G[:, 1:, 1:], G[:, 1:, :-1]], -1).reshape(-1, 4); n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); N = np.zeros_like(V)
    for k in range(4): np.add.at(N, F[:, k], n)
    return unit(N), F


def out_of(V, p, d):
    """How far from p, going along d, the skin is."""
    q = V - p; t = q @ d; r = np.linalg.norm(q - t[:, None] * d, axis=1); on = (r < 2.5) & (t > 0); return np.median(t[on])


def joints(V, N, who, rings):
    """Places and axes of the 19 joints, read off the shape."""
    base = BASES[PEOPLE[who]["base"]]; sit = base["sit"]; J = np.zeros((19, 3)); R = np.tile(np.eye(3), (19, 1, 1)); ax = {}; tip = {}
    for d in DIG:
        L = [A(l) for l in rings[d]]; P = A([V[l].mean(0) for l in L]); s = sit[d]; P_ = np.vstack([P, P[-1] + unit(P[-1] - P[-2]) * 10]); at = lambda r: A([np.interp(r, range(len(P_)), P_[:, c]) for c in range(3)]); b = FIRST[d]; k = P[0] + unit(P[0] - P[2]) * s[-2]
        e = P[-1]; z = unit(P[-1] - P[-3]); far = V[(np.linalg.norm(V - e, axis=1) < 32) & ((V - e) @ z > 0)]; q = far - e; q = q[np.linalg.norm(q - (q @ z)[:, None] * z, axis=1) < 14]; tip[d] = e + z * (q @ z).max()
        # the hinge: the nail end is wider than it is deep, and a finger bends in one plane
        m = q[(q @ z > 2) & (q @ z < 12)]; m = m - np.outer(m @ z, z); w = np.linalg.svd(m - m.mean(0), full_matrices=False)[2][0]; w = w * np.sign(w[0] if d != "thumb" else -w[1] + w[0]); ax[d] = unit(w - z * (w @ z))
        if d == "thumb": J[b + 1], J[b + 2] = k, at(s[0])
        else:
            J[b], J[b + 1], J[b + 2] = k, at(s[0]), at(s[1]); f = np.cross(J[b + 1] - J[b], tip[d] - J[b + 1]); f = -f if f @ ax[d] < 0 else f; print(who, d, "bent", np.degrees(np.arcsin(np.linalg.norm(f) / np.linalg.norm(J[b + 1] - J[b]) / np.linalg.norm(tip[d] - J[b + 1]))).round(1), "nail against plane", np.degrees(np.arccos(np.clip(unit(f) @ ax[d], -1, 1))).round(1)); ax[d] = unit(ax[d] + unit(f) * 0.8 * (d not in ("little",)))
    # the bones' own axes: z on to the next joint, x the hinge
    for d in DIG:
        b = FIRST[d]; ends = [J[b], J[b + 1], J[b + 2], tip[d]]
        for j in range(3):
            z = unit(ends[j + 1] - ends[j]); x = unit(ax[d] - z * (ax[d] @ z)); R[b + j] = np.stack([x, np.cross(z, x), z], 1)
        if d != "thumb": k = J[b]; y = R[b][:, 1]; J[b] = k + y * (out_of(V, k, y) - sit[d][-1])
    k = J[5]; y = R[5][:, 1]; J[5] = k + y * (out_of(V, k, y) - sit["thumb"][-1])
    J[1] = J[10] * (1 - base["palm"] / np.linalg.norm(J[10])); w = J[1]
    J[2] = J[13] + unit(w - J[13]) * 54; J[3] = J[16] + unit(w - J[16]) * 48
    z = unit(J[10] - w); x = J[7] - J[16]; x = unit(x - z * (x @ z)); H = np.stack([x, np.cross(z, x), z], 1); R[1] = H
    q = (V - w) @ H; sec = q[np.abs(q[:, 2] - 13) < 2]; c = sec[:, 0].max(); root = w + H @ A([c - 13, np.median(sec[sec[:, 0] > c - 16][:, 1]), 13]); m = J[5]; J[4] = m + unit(root - m) * base["root"]
    for j, k in ((4, 5), (2, 13), (3, 16)): z = unit(J[k] - J[j]); h = ax["thumb"] if j == 4 else H[:, 0]; x = unit(h - z * (h @ z)); R[j] = np.stack([x, np.cross(z, x), z], 1)
    arm = V[V[:, 2] < V[:, 2].min() + 25].mean(0); z = unit(w - arm); x = unit(H[:, 0] - z * (H[:, 0] @ z)); R[0] = np.stack([x, np.cross(z, x), z], 1); J[0] = w - z * 110
    return J, R, tip


def load(who): d = np.load(OUT / "base.npz"); return d["G"], d["U"], d[PEOPLE[who]["base"]]


def edges(F): e = np.sort(np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2), 1); return np.unique(e, axis=0)


def weights(V, F, J, R, tip, G, rings):
    """How much each point follows each bone. Which digit: spread like heat from the points that surely belong to one; along a digit: a soft step at each joint."""
    from scipy.sparse import coo_matrix, diags; from scipy.sparse.linalg import splu
    n = len(V); e = edges(F); w = 1 / (np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) + 0.05); L = coo_matrix((np.r_[w, w], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); L = diags(np.asarray(L.sum(1)).ravel()) - L
    # digits by topology: everything beyond ring 0 is reached from the tip without crossing it
    adj = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); own = np.zeros((n, 5), bool)
    C = G[:, ::8, ::8]
    for i, d in enumerate(DIG):
        r = set(rings[d][0]); wall = np.zeros(n, bool)
        for a, b_, line in [(g[0, 0], g[0, 8], g[0]) for g in G] + [(g[8, 0], g[8, 8], g[8]) for g in G] + [(g[0, 0], g[8, 0], g[:, 0]) for g in G] + [(g[0, 8], g[8, 8], g[:, 8]) for g in G]:
            if a in r and b_ in r: wall[line] = True
        s = int(np.argmin(np.linalg.norm(V - tip[d], axis=1))); on = np.zeros(n, bool); on[s] = True; f = on.copy()
        while f.any(): f = (adj @ f.astype(float) > 0) & ~on & ~wall; on |= f
        own[:, i] = on; print(d, on.sum(), end=" ")
    s = lambda b, c: (V - J[b]) @ R[b][:, c]                                                      # how far along / across bone b
    seed = np.zeros((n, 8)); h = np.zeros(n)                                                       # forearm, hand, cup ring, cup little, thumb1, thumb2+, ... : solved as groups: arm, hand, cup4, cup5, thumb root, thumb, [4 fingers] -> 10
    grp = np.zeros((n, 10)); hold = np.zeros(n); H = (V - J[1]) @ R[1]; fz = H[:, 2]
    def put(on, g, k): grp[on, :] = 0; grp[on, g] = 1; hold[on] = k
    put(fz < -14, 0, 3.0); body = (fz > 12) & ~own.any(1)
    seg = lambda a, b: (lambda t: np.linalg.norm(V - (a + np.clip(t, 0, 1)[:, None] * (b - a)), axis=1))(((V - a) @ (b - a)) / ((b - a) @ (b - a)))
    D = np.stack([np.minimum(seg(J[1], J[10]), seg(J[1], J[7])), seg(J[2], J[13]), seg(J[3], J[16]), seg(J[4], J[5])], 1); near = D.argmin(1)
    for g in range(4): put(body & (near == g) & (np.partition(D, 1, 1)[:, 1] - D[:, g] > (5 if g != 3 else 4)), (1, 2, 3, 4)[g], 0.12)
    for i, d in enumerate(DIG):
        b = FIRST[d] + (d == "thumb"); t = (V - J[b]) @ R[b][:, 2]; put(own[:, i] & (t > (17 if d != "thumb" else 9)), 5 + i, 3.0)
    P = diags(hold); g = splu((0.55 * L / w.mean() + P + 1e-9 * diags(np.ones(n))).tocsc()).solve(P @ grp); g = np.clip(g, 0, 1); g /= g.sum(1, keepdims=True)
    W = np.zeros((n, 19)); W[:, 0], W[:, 1], W[:, 2], W[:, 3], W[:, 4] = g[:, 0], g[:, 1], g[:, 2], g[:, 3], g[:, 4]
    for i, d in enumerate(DIG):
        b = FIRST[d]; k = [ease((s(j, 2) + 7.5) / 15) for j in (b + 1, b + 2)]
        if d == "thumb": W[:, 5] += g[:, 5] * (1 - k[1]); W[:, 6] += g[:, 5] * k[1]
        else: W[:, b] = g[:, 5 + i] * (1 - k[0]); W[:, b + 1] = g[:, 5 + i] * k[0] * (1 - k[1]); W[:, b + 2] = g[:, 5 + i] * k[0] * k[1]
    return W / W.sum(1, keepdims=True), own


def turn(R, bend=0.0, swing=0.0, roll=0.0):
    """A joint's turn, in the hand's rest space: bend closes the finger, swing goes towards the thumb, roll turns it about itself. Degrees."""
    return about(R[:, 0], rad(-np.asarray(bend, float)) * -1) @ about(R[:, 1], rad(swing)) @ about(R[:, 2], rad(roll))


class Bends:
    """Poses in the words of anatomy. For a finger: (knuckle, middle joint, end joint, sideways) in degrees, where 0 is straight on from the palm and sideways is towards the thumb.
    For the thumb: (its root turned across the palm, swung away from the palm, rolled, knuckle, end joint) from where it rests. cup: how much the little-finger side folds in."""
    def __init__(s, J, R, tip):
        s.J, s.R = J, R; s.rest = {}
        for i, d in enumerate(DIG):
            b = FIRST[d]; z = R[b][:, 2]; a = lambda p, q: np.degrees(np.arctan2(-(R[p][:, 1] @ R[q][:, 2]), R[p][:, 2] @ R[q][:, 2])); s.rest[d] = (np.degrees(np.arctan2(-z[1], z[2])), a(b, b + 1), a(b + 1, b + 2), np.degrees(np.arctan2(z[0], np.hypot(z[1], z[2])))) if d != "thumb" else (0, 0, 0, a(b, b + 1), a(b + 1, b + 2))
    def __call__(s, fingers, cup=0.0, wrist=(0, 0, 0)):
        T = np.tile(np.eye(3), (19, 1, 1)); ang = np.zeros(19); R = s.R; X, Y, Z = np.eye(3)
        for d, q in fingers.items():
            b = FIRST[d]; r = s.rest[d]
            if d == "thumb": T[4] = about(R[4][:, 0], rad(q[0])) @ about(R[4][:, 1], rad(q[1])) @ about(R[4][:, 2], rad(q[2])); T[5] = about(R[5][:, 0], rad(q[3] - r[3])); T[6] = about(R[6][:, 0], rad(q[4] - r[4])); ang[5], ang[6] = q[3], q[4]
            else:
                f = lambda a, c: about(X, rad(a)) @ about(Y, rad(c)); T[b] = f(q[0], q[3]) @ f(r[0], r[3]).T; T[b + 1] = about(R[b + 1][:, 0], rad(q[1] - r[1])); T[b + 2] = about(R[b + 2][:, 0], rad(q[2] - r[2])); ang[b:b + 3] = q[0], q[1], q[2]
        T[3] = about(X, rad(cup)); T[2] = about(X, rad(cup * 0.45)); T[1] = about(X, rad(wrist[0])) @ about(Y, rad(wrist[1])) @ about(Z, rad(wrist[2])); return T, ang


def world(J, T, root=None):
    """T [19, 3, 3]: each joint's own turn. Returns turns M and moves t such that a rest point goes to M v + t."""
    M = np.zeros((19, 3, 3)); t = np.zeros((19, 3)); M0, t0 = root if root is not None else (np.eye(3), np.zeros(3))
    for j, p in enumerate(PARENT):
        m, s = (M[p], t[p]) if p >= 0 else (M0, t0); M[j] = m @ T[j]; t[j] = m @ J[j] + s - M[j] @ J[j]
    return M, t


def reach(R0, Rh, wrist, elbow, most=58):
    """The forearm runs from the elbow to the wrist; the hand keeps its place Rh. Returns the hand's own turn against the forearm (for joint 1), at most so many degrees."""
    a, b = R0[:, 2], unit(Rh.T @ unit(A(wrist, float) - A(elbow, float))); c = np.cross(a, b); n = np.linalg.norm(c); g = min(np.degrees(np.arctan2(n, a @ b)), most); return about(c / (n + 1e-12), rad(g)).T if n > 1e-6 else np.eye(3)


def skin(V, W, M, t): return np.einsum("nb,bij,nj->ni", W, M, V, optimize=True) + W @ t


def person(V, W, J, R, tip, who):
    """Longer or shorter fingers, thinner or thicker, without moving the palm."""
    w = PEOPLE[who]["form"]; O = np.zeros_like(V); J2 = J.copy(); tip2 = dict(tip); shift = np.zeros((19, 3)); S = np.tile(np.eye(3), (19, 1, 1))
    for d in DIG:
        b = FIRST[d]; slim = w["little"] if d == "little" else w["slim"]; lng = w["long"] if d != "thumb" else w["thumb"]; ends = [J[b], J[b + 1], J[b + 2], tip[d]]; at = J[b] if d != "thumb" else J[b + 1]
        for j in range(0 if d != "thumb" else 1, 3):
            th = 1 + (slim - 1) * (0.55 if j == 0 or (d == "thumb" and j == 1) else 1.0); S[b + j] = R[b + j] @ np.diag([th, th, lng]) @ R[b + j].T; J2[b + j] = at; shift[b + j] = at - S[b + j] @ J[b + j]; at = at + S[b + j] @ (ends[j + 1] - ends[j])
        tip2[d] = at
    O = np.einsum("nb,bij,nj->ni", W, S, V, optimize=True) + W @ shift; k = w["size"]; return O * k, J2 * k, {d: v * k for d, v in tip2.items()}


def bony(V, W, J, R, own, F, k):
    """k 0 .. 1: little flesh. The finger joints stand out against thinner bones, the back sinks in between the cords that run to the knuckles, the web of the thumb is hollow. Millimetres along the skin."""
    if not k: return V
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); N = np.zeros_like(V); [np.add.at(N, F[:, i], n) for i in range(4)]; N = unit(N); d = np.zeros(len(V)); gone = np.zeros(len(V)); back = ease((N[:, 1] + 0.1) / 0.6)
    for i, g in enumerate(DIG):
        b = FIRST[g]
        for j, up in ((b + 1, 0.75), (b + 2, 0.45)): z = (V - J[j]) @ R[j][:, 2]; d += own[:, i] * (up * np.exp(-(z / 5.5) ** 2) - 0.45 * up * np.exp(-((np.abs(z) - 13) / 6) ** 2))          # wider at the joint, thinner beside it
        if g == "thumb": continue
        a, e = J[b], J[1] * 0.75 + J[b] * 0.25; u = unit(e - a); q = V - a; t = q @ u; off = np.linalg.norm((q - t[:, None] * u) * [1, 0, 1], axis=1); along = ease((t + 2) / 8) * ease((np.linalg.norm(e - a) - t) / 25); gone = np.maximum(gone, np.exp(-(off / 3.0) ** 2) * along); d += 0.9 * np.exp(-((V[:, 0] - a[0]) ** 2 + (V[:, 2] - a[2]) ** 2) / 45) * back * ~own.any(1)      # the cord, and the knuckle's head
    palm = back * ~own.any(1) * ease((V[:, 2] - 12) / 20) * ease((J[10, 2] + 4 - V[:, 2]) / 16); d += palm * (1.1 * gone - 1.5 * (1 - gone)); from scipy.sparse import coo_matrix, diags; e = edges(F); S = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(V), len(V))).tocsr(); S = diags(1 / np.asarray(S.sum(1)).ravel()) @ S
    for _ in range(12): d = 0.4 * d + 0.6 * (S @ d)
    return V + N * (k * d)[:, None]


if __name__ == "__main__":
    who = asked(); G, U, V = load(who); N, F = tangent(V, G); rings = json.load(open(RINGS)); J, R, tip = joints(V, N, who, rings)
    # stand it in the hand's own frame
    H, w = R[1].copy(), J[1].copy(); V = (V - w) @ H; J = (J - w) @ H; tip = {d: (t - w) @ H for d, t in tip.items()}; R = np.einsum("ji,bjk->bik", H, R)
    W, own = weights(V, F, J, R, tip, G, rings); V, J, tip = person(V, W, J, R, tip, who); V = bony(V, W, J, R, own, F, PEOPLE[who]["form"].get("bony", 0)); N, F = tangent(V, G)
    L = lambda a, b: np.linalg.norm(J[a] - J[b]).round(1); B = Bends(J, R, tip); print("rests", {d: np.round(v).tolist() for d, v in B.rest.items()}); print("\n", who, {d: (L(FIRST[d], FIRST[d] + 1), L(FIRST[d] + 1, FIRST[d] + 2), np.linalg.norm(tip[d] - J[FIRST[d] + 2]).round(1)) for d in DIG}, "size", V.min(0).round(), V.max(0).round(), "hand length", tip["middle"][2].round(1)); np.savez(OUT / f"rig_{who}.npz", G=G, U=U, V=V, F=F, J=J, R=R, W=W, own=own, tip=A([tip[d] for d in DIG]))
