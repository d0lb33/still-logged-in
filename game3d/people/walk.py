"""Real walking (The 100STYLE Dataset - Ian Mason, CC BY 4.0) carried over to our skeleton as a loop of 64 pictures of one double step.
  /opt/miniconda3/bin/python3 -I people/walk.py NAME STYLE[:share] ...   -> build/people/walk_NAME.npz   e.g. jules Neutral:0.7 Depressed:0.3
J_<joint> (64, 3) and R_<bone> (64, 3, 3) in the body's metres, faces -Y, moving on the spot; seconds, and speed in metres a second, belong to the loop."""
import csv, math, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H / "cloth")]
import _j_rig as S
from _j_rig import REST, V, between, unit
SRC = H.parent / "scans/people/style/files/100STYLE"; M = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); N = 64


def read(style, kind="FW"):
    L = (SRC / style / f"{style}_{kind}.bvh").read_text().split("\n"); names, par, off, st, end = [], [], [], [], False
    for i, l in enumerate(L):
        w = l.split()
        if not w: continue
        if w[0] in ("ROOT", "JOINT"): names.append(w[1]); par.append(st[-1] if st else -1); cur = len(names) - 1; end = False
        elif w[0] == "End": cur = None
        elif w[0] == "{": st.append(cur if cur is not None else -9)
        elif w[0] == "}": st.pop()
        elif w[0] == "OFFSET" and cur is not None: off.append([float(a) for a in w[1:4]])
        elif w[0] == "Frame": break
    D = np.array([l.split() for l in L[i + 1:] if l.strip()], float); row = next(r for r in csv.DictReader(open(SRC / "Frame_Cuts.csv")) if r["STYLE_NAME"] == style); D = D[int(row[kind + "_START"]):int(row[kind + "_STOP"])]
    pos = D[:, :3] * 0.01; a = np.radians(D[:, 3:].reshape(len(D), -1, 3)); c, s = np.cos(a), np.sin(a); o, z = np.ones(a.shape[:2]), np.zeros(a.shape[:2]); mk = lambda *r: np.stack(r, -1).reshape(a.shape[:2] + (3, 3))
    Ry = mk(c[..., 0], z, s[..., 0], z, o, z, -s[..., 0], z, c[..., 0]); Rx = mk(o, z, z, z, c[..., 1], -s[..., 1], z, s[..., 1], c[..., 1]); Rz = mk(c[..., 2], -s[..., 2], z, s[..., 2], c[..., 2], z, z, z, o); Q = Ry @ Rx @ Rz; G, P = np.zeros_like(Q), np.zeros(Q.shape[:2] + (3,)); off = np.array(off) * 0.01
    for j, p in enumerate(par): G[:, j] = Q[:, j] if p < 0 else G[:, p] @ Q[:, j]; P[:, j] = pos if p < 0 else P[:, p] + np.einsum("nij,j->ni", G[:, p], off[j])
    return {n: M @ G[:, i] @ M.T for i, n in enumerate(names)}, {n: P[:, i] @ M.T for i, n in enumerate(names)}


def smooth(x, k): w = np.hanning(k + 2)[1:-1]; w /= w.sum(); return np.stack([np.convolve(np.pad(c, k // 2, mode="edge"), w, "valid")[:len(c)] for c in x.reshape(len(x), -1).T], 1).reshape(x.shape)
def turnz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def quat(R): return S._quat(R)
def slerp(A, B, k): D = B @ A.T; w = V(D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]); an = math.atan2(np.linalg.norm(w) / 2, (np.trace(D) - 1) / 2); return (S.about(w, an * k) if np.linalg.norm(w) > 1e-8 else np.eye(3)) @ A
def ang(A, B): return np.degrees(np.arccos(np.clip((np.einsum("...ij,...ij->...", A, B) - 1) / 2, -1, 1)))
FROM = dict(pelvis="Hips", mid="Chest2", chest="Chest4", neck="Neck", head="Head")
for n, m in (("L", "Left"), ("R", "Right")): FROM.update({"clav" + n: m + "Collar", "up" + n: m + "Shoulder", "fore" + n: m + "Elbow", "hand" + n: m + "Wrist", "thigh" + n: m + "Hip", "shin" + n: m + "Knee", "foot" + n: m + "Ankle"})
def lay():
    """How each of our bones has to turn to lie as theirs do in their T."""
    A = {b: np.eye(3) for b in FROM}
    for n, s in (("L", 1), ("R", -1)):
        for b in ("up", "fore", "hand"): p, q = S.BONES[b + n]; A[b + n] = between(REST[q] - REST[p], V(s, 0, 0))
        for b in ("thigh", "shin"): p, q = S.BONES[b + n]; A[b + n] = between(REST[q] - REST[p], V(0, 0, -1))
        A["clav" + n] = np.eye(3); A["foot" + n] = turnz(-s * 0.13)
        A["hand" + n] = S.about(V(s, 0, 0), math.radians(-14)) @ A["hand" + n]
    return A


def loop(style):
    """The double step in this take that repeats itself best, walking straight."""
    G, P = read(style); hip = P["Hips"]; v = np.gradient(smooth(hip[:, :2], 41), axis=0) * 60; head = np.unwrap(np.arctan2(v[:, 0], -v[:, 1])); f = np.stack([np.sin(-head), np.cos(-head)], 1); rel = P["LeftAnkle"][:, :2] - hip[:, :2]; dirn = unit(v); a = smooth((rel * dirn).sum(1), 7); peaks = [i for i in range(2, len(a) - 2) if a[i] > a[i - 1] and a[i] >= a[i + 1] and a[i] > 0.12]
    best = []
    for i, j in zip(peaks, peaks[1:]):
        if not 45 < j - i < 110 or np.ptp(head[max(0, i - 10):j + 10]) > 0.50: continue
        e = np.mean([ang(turnz(-(head[j] - head[i])) @ G[b][j], G[b][i]) for b in FROM.values()]); sp = np.linalg.norm(v[i:j], axis=1).mean(); best.append((e + abs(j - i - np.median(np.diff(peaks))) * 0.15 + 4 * np.ptp(head[i:j]), i, j, sp))
    best.sort(); e, i, j, sp = best[0]; print(style, len(best), "straight double steps; taking", i, j, f"{(j - i) / 60:.2f} s, {sp:.2f} m/s, ends differ {e:.1f} degrees")
    A = lay(); t = np.linspace(i, j, N + 1); h = np.interp(t, np.arange(len(head)), smooth(head[:, None], 61)[:, 0]); out = {}
    for b, n in FROM.items():
        X = []
        for tt, hh in zip(t, h): k = int(tt); X.append(turnz(-hh) @ slerp(G[n][k], G[n][min(k + 1, len(head) - 1)], tt - k) @ A[b])
        X = np.array(X); out[b] = np.array([slerp(X[k], slerp(np.eye(3), X[0] @ X[N].T, k / N) @ X[k], 1.0) for k in range(N)])
    def tr(p): q = np.stack([np.interp(t, np.arange(len(p)), p[:, c]) for c in range(3)], 1); return q
    leg = (S.THIGH + S.SHIN) / 0.8696; base = tr(hip); mean = base[0] + (base[N] - base[0]) * (np.arange(N + 1) / N)[:, None]; pos = {}
    for n, q in (("pelvis", "Hips"), ("ankleL", "LeftAnkle"), ("ankleR", "RightAnkle"), ("toeL", "LeftToe"), ("toeR", "RightToe")):
        x = tr(P[q]); x[:, :2] -= mean[:, :2]; x = np.array([turnz(-hh) @ y for hh, y in zip(h, x)]) * leg; pos[n] = (x + (x[0] - x[N]) * (np.arange(N + 1) / N)[:, None])[:N]
    return out, pos, (j - i) / 60, sp * leg


def body(R, pos, k):
    Rk = {b: R[b][k] for b in R}; J, Q = S.skeleton_pose(pos["pelvis"][k], Rk["pelvis"], Rk["mid"], Rk["chest"], Rk["neck"], Rk["head"])
    for n in "LR":
        J["clav" + n] = J["chest"] + Q["chest"] @ (REST["clav" + n] - REST["chest"]); Q["clav" + n] = Rk["clav" + n]; J["shoulder" + n] = J["clav" + n] + Q["clav" + n] @ (REST["shoulder" + n] - REST["clav" + n]); Q["up" + n], Q["fore" + n] = Rk["up" + n], Rk["fore" + n]; J["elbow" + n] = J["shoulder" + n] + Q["up" + n] @ (REST["elbow" + n] - REST["shoulder" + n]); J["wrist" + n] = J["elbow" + n] + Q["fore" + n] @ (REST["wrist" + n] - REST["elbow" + n]); J["mid" + n] = (J["elbow" + n] + J["wrist" + n]) / 2
        Q["hand" + n] = Rk["hand" + n]; e = unit(J["wrist" + n] - J["elbow" + n]); q = quat(Q["hand" + n] @ Q["fore" + n].T); tw = 2 * math.atan2(q[1:] @ e, q[0]); tw = (tw + math.pi) % (2 * math.pi) - math.pi; Q["turn" + n] = S.about(e, 0.6 * tw) @ Q["fore" + n]
        hip = J["pelvis"] + Q["pelvis"] @ (REST["hip" + n] - REST["pelvis"]); knee = Rk["thigh" + n] @ (REST["knee" + n] - REST["hip" + n]); S.limb(J, Q, n, "leg", pos["ankle" + n][k], knee + V(0, -0.12, 0), Rk["foot" + n])
    return J, Q


def ground(R, pos):
    """Whole-body height so the lower foot stands on the floor, and no foot goes through it."""
    from boots import stand
    low = np.zeros((N, 2)); X = np.load(H.parent / "build/people/boots.npz")["sole|V"].astype(float)
    for k in range(N): J, Q = body(R, pos, k); low[k] = [stand(X, J, Q, n)[:, 2].min() for n in "LR"]
    return low


if __name__ == "__main__":
    name, args = sys.argv[1], [a.split(":") for a in sys.argv[2:]]; w0 = 0; R = None
    for a in args:
        w = float(a[1]) if len(a) > 1 else 1.0; r, p, sec, sp = loop(a[0]); w0 += w
        if R is None: R, pos, T, U = r, p, sec, sp
        else: k = w / w0; R = {b: np.array([slerp(R[b][i], r[b][i], k) for i in range(N)]) for b in R}; pos = {b: pos[b] * (1 - k) + p[b] * k for b in pos}; T, U = T * (1 - k) + sec * k, U * (1 - k) + sp * k
    for b, k in (("pelvis", 0.60), ("mid", 0.65), ("chest", 0.62), ("neck", 0.55), ("head", 0.75), ("clavL", 0.6), ("clavR", 0.6), ("upL", 0.35), ("upR", 0.35)):          # stand them up straighter: take out part of the lean they keep the whole time
        u, _, v = np.linalg.svd(R[b].mean(0)); m = u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v; lean = m if b[:2] != "up" else None
        if lean is None: q = R["chest_was"]; lean = q
        if b == "chest": R["chest_was"] = m
        R[b] = np.array([slerp(np.eye(3), lean.T, k) @ x for x in R[b]])
    R.pop("chest_was")
    for n, s in (("L", 1), ("R", -1)):                     # a thick coat holds the arms away from the sides
        for b, a in (("up", 7), ("fore", 6), ("hand", 3)): R[b + n] = np.array([S.ry(-s * a) @ x for x in R[b + n]])
    for it in range(3):
        low = ground(R, pos); sole = 0.0; print("lowest point of each boot, mm: least", (low.min(0) * 1000).round(1), " floor needs", sole * 1000)
        for i, n in enumerate("LR"): pos["ankle" + n][:, 2] += np.maximum(sole - low[:, i], 0) + min(0, sole - low[:, i].min())
        if it == 0: pos["pelvis"][:, 2] += sole - 0.5 * low.min(0).sum()
    from scipy.ndimage import gaussian_filter1d
    up = ground(R, pos).min(1); drop = gaussian_filter1d(up, 1.2, mode="wrap"); drop = np.minimum(drop, up); print("both feet off the ground by at most, mm", round(up.max() * 1000, 1))
    for b in pos: pos[b][:, 2] -= drop
    J, Q = zip(*[body(R, pos, k) for k in range(N)]); st = [max(np.linalg.norm(pos["ankle" + n][k] - J[k]["ankle" + n]) for n in "LR") for k in range(N)]; print("legs too short by at most", round(max(st) * 1000, 1), "mm; loop jump", round(max(np.linalg.norm(J[0][j] - 2 * J[-1][j] + J[-2][j]) for j in J[0]) * 1000, 1), "mm against", round(max(np.linalg.norm(J[k + 1][j] - 2 * J[k][j] + J[k - 1][j]) for j in J[0] for k in range(1, N - 1)) * 1000, 1), "inside the loop")
    o = {"J_" + j: np.array([x[j] for x in J]) for j in J[0]}; o.update({"R_" + b: np.array([x[b] for x in Q]) for b in S.NAMES}); np.savez(H.parent / f"build/people/walk_{name}.npz", seconds=T, speed=U, **o); print(name, f"{T:.2f} s, {U:.2f} m/s, eyes at", np.round(np.mean([S.eyes(a, b) for a, b in zip(J, Q)], 0), 3))
