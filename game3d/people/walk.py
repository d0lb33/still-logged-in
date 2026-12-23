"""Real walking (The 100STYLE Dataset - Ian Mason, CC BY 4.0) carried over to our skeleton as a loop of 64 pictures of one double step.
  /opt/miniconda3/bin/python3 -I people/walk.py NAME[_idle[_pocket]] [STYLE[:share] ...]   -> build/people/walk_NAME.npz   the styles come from "body" in people/cast/NAME.json when none are given
J_<joint> (64, 3) and R_<bone> (64, 3, 3) in the body's metres, faces -Y, moving on the spot; seconds, and speed in metres a second, belong to the loop."""
import csv, math, os, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H / "cloth")]
if __name__ == "__main__": os.environ["PERSON"] = sys.argv[1].split("_")[0]
import _j_rig as S
from _j_rig import REST, V, between, hand, unit
from describe import body as about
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


def loop(style, run=False):
    """The double step in this take that repeats itself best, going straight."""
    G, P = read(style, "FR" if run else "FW"); hip = P["Hips"]; v = np.gradient(smooth(hip[:, :2], 41), axis=0) * 60; head = np.unwrap(np.arctan2(v[:, 0], -v[:, 1])); f = np.stack([np.sin(-head), np.cos(-head)], 1); rel = P["LeftAnkle"][:, :2] - hip[:, :2]; dirn = unit(v); a = smooth((rel * dirn).sum(1), 7); peaks = [i for i in range(2, len(a) - 2) if a[i] > a[i - 1] and a[i] >= a[i + 1] and a[i] > 0.12]
    best = []
    for i, j in zip(peaks, peaks[1:]):
        if not (32 < j - i < 64 if run else 45 < j - i < 110) or np.ptp(head[max(0, i - 10):j + 10]) > 0.50: continue
        e = np.mean([ang(turnz(-(head[j] - head[i])) @ G[b][j], G[b][i]) for b in FROM.values()]); sp = np.linalg.norm(v[i:j], axis=1).mean(); best.append((e + abs(j - i - np.median(np.diff(peaks))) * 0.15 + 4 * np.ptp(head[i:j]) - (8 * sp if run else 0), i, j, sp))          # of those who run, the quick ones
    if not best: raise SystemExit(f"{style}: no straight double step in it; they go {np.median(np.linalg.norm(v, axis=1)):.2f} m/s, too slow for a street. Mix Depressed and Neutral, and stoop them.")
    best.sort(); e, i, j, sp = best[0]; print(style, len(best), "straight double steps; taking", i, j, f"{(j - i) / 60:.2f} s, {sp:.2f} m/s, ends differ {e:.1f} degrees")
    return cut(G, P, i, j, head, sp, True)


def idle(style):
    """Some seconds of standing about that end nearly as they began."""
    G, P = read(style, "ID"); hip = P["Hips"]; n = len(hip); y = np.unwrap(np.arctan2(G["Hips"][:, 0, 1], G["Hips"][:, 1, 1])) * -1; X = np.concatenate([P[b][:, :3] - hip.mean(0) for b in ("Head", "LeftWrist", "RightWrist", "Hips", "LeftAnkle", "RightAnkle")], 1); best = min(((np.linalg.norm(X[j] - X[i]) + 3 * np.linalg.norm((X[j] - X[j - 3]) - (X[i + 3] - X[i])) + 1.5 * np.ptp(X[i:j, 12:], axis=0).max(), i, j) for i in range(5, n - 300, 6) for j in range(i + 290, min(i + 430, n - 4), 6))); e, i, j = best; print(style, f"standing: frames {i} to {j}, {(j - i) / 60:.2f} s, ends differ {e:.3f}"); return cut(G, P, i, j, np.full(n, -y[i:j].mean()) * -1, 0.0, False)


KNEE = []
def knee(P, i, j, head):
    """How far the standing knee is bent when the body is right over the foot, degrees, as recorded."""
    out = []
    for a, b in (("Left", "Right"), ("Right", "Left")):
        h, k, f, o = (P[n][i:j + 1] for n in (a + "Hip", a + "Knee", a + "Ankle", b + "Ankle")); w = np.stack([np.sin(head[i:j + 1]), -np.cos(head[i:j + 1])], 1); d = ((f - P["Hips"][i:j + 1])[:, :2] * w).sum(1)
        out += [math.degrees(math.acos(np.clip(unit(k[q] - h[q]) @ unit(f[q] - k[q]), -1, 1))) for q in range(1, len(d)) if d[q - 1] > 0 >= d[q] and o[q, 2] > f[q, 2]]
    return float(np.mean(out)) if out else 14.0


def cut(G, P, i, j, head, sp, moving):
    hip = P["Hips"]; moving and KNEE.append(knee(P, i, j, head))
    A = lay(); t = np.linspace(i, j, N + 1); h = np.interp(t, np.arange(len(head)), smooth(head[:, None], 61)[:, 0])
    out = {}
    if moving: was = h; e = np.polyfit(np.arange(i - (j - i) // 2, j + (j - i) // 2 + 1).clip(0, len(head) - 1), head[np.arange(i - (j - i) // 2, j + (j - i) // 2 + 1).clip(0, len(head) - 1)], 1); h = np.polyval(e, t); print("taken for the way they went, but only the hips swaying: degrees", np.degrees(np.ptp(was - h)).round(1))          # the way somebody goes does not swing with their steps: taken from the hips' own path it did, and turned hips, shoulders and head by that much together
    for b, n in FROM.items():
        X = []
        for tt, hh in zip(t, h): k = int(tt); X.append(turnz(-hh) @ slerp(G[n][k], G[n][min(k + 1, len(head) - 1)], tt - k) @ A[b])
        X = np.array(X); out[b] = np.array([slerp(X[k], slerp(np.eye(3), X[0] @ X[N].T, k / N) @ X[k], 1.0) for k in range(N)])
    def tr(p): q = np.stack([np.interp(t, np.arange(len(p)), p[:, c]) for c in range(3)], 1); return q
    leg = (S.THIGH + S.SHIN) / 0.8696; base = tr(hip); mean = base[0] + (base[N] - base[0]) * (np.arange(N + 1) / N)[:, None] if moving else np.tile(base[:N].mean(0), (N + 1, 1)); pos = {}
    for n, q in (("pelvis", "Hips"), ("ankleL", "LeftAnkle"), ("ankleR", "RightAnkle"), ("toeL", "LeftToe"), ("toeR", "RightToe")):
        x = tr(P[q]); x[:, :2] -= mean[:, :2]; x = np.array([turnz(-hh) @ y for hh, y in zip(h, x)]) * leg; pos[n] = (x + (x[0] - x[N]) * (np.arange(N + 1) / N)[:, None])[:N]
    return out, pos, (j - i) / 60, sp * leg


def body(R, pos, k):
    Rk = {b: R[b][k] for b in R}; J, Q = S.skeleton_pose(pos["pelvis"][k], Rk["pelvis"], Rk["mid"], Rk["chest"], Rk["neck"], Rk["head"])
    for n in "LR":
        J["clav" + n] = J["chest"] + Q["chest"] @ (REST["clav" + n] - REST["chest"]); Q["clav" + n] = Rk["clav" + n]; J["shoulder" + n] = J["clav" + n] + Q["clav" + n] @ (REST["shoulder" + n] - REST["clav" + n]); Q["up" + n], Q["fore" + n] = Rk["up" + n], Rk["fore" + n]; J["elbow" + n] = J["shoulder" + n] + Q["up" + n] @ (REST["elbow" + n] - REST["shoulder" + n]); J["wrist" + n] = J["elbow" + n] + Q["fore" + n] @ (REST["wrist" + n] - REST["elbow" + n]); J["mid" + n] = (J["elbow" + n] + J["wrist" + n]) / 2
        Q["hand" + n] = Rk["hand" + n]; e = unit(J["wrist" + n] - J["elbow" + n]); q = quat(Q["hand" + n] @ Q["fore" + n].T); tw = 2 * math.atan2(q[1:] @ e, q[0]); tw = (tw + math.pi) % (2 * math.pi) - math.pi; Q["turn" + n] = S.about(e, 0.6 * tw) @ Q["fore" + n]
        hip = J["pelvis"] + Q["pelvis"] @ (REST["hip" + n] - REST["pelvis"]); knee = Rk["thigh" + n] @ (REST["knee" + n] - REST["hip" + n]); S.limb(J, Q, n, "leg", pos["ankle" + n][k], knee + V(0, -0.12, 0), Rk["foot" + n])
    if POCKET:                                             # hands in the coat's pockets: the wrist rests at the pocket's mouth, the elbow goes out and back

        for n, s in (("L", 1), ("R", -1)):
            if n == "R" and BODY["carry"] == "umbrella": continue
            g = BODY["pockets"][n]; w = V(s * g["wrist"][0], g["wrist"][1], g["wrist"][2]) - REST["pelvis"]; to = Q["pelvis"] @ w * 0.5 + w * 0.5 + J["pelvis"] + V(0, 0, REST["pelvis"][2] - POCKET[1]); S.limb(J, Q, n, "arm", to, V(s * g["elbow"][0], g["elbow"][1], g["elbow"][2]), hand(n, (0.62 * s, -0.78, 0.05), (-0.30 * s, -0.10, -1.0)))
    if BODY["carry"] == "umbrella":                         # the right hand holds it up before the shoulder: it rocks a little with the chest, no more
        up = unit(0.30 * (Q["chest"] @ V(0, 0, 1)) + 0.70 * V(0.10, 0.16, 1.0)); f = unit(V(0.80, -0.55, 0.0)); f = unit(f - up * (f @ up)); mid = J["chest"] + 0.35 * (Q["chest"] @ V(-0.150, -0.265, 0.055)) + 0.65 * V(-0.150, -0.265, 0.055)
        hand_ = np.stack([up, np.cross(f, up), f], 1); S.limb(J, Q, "R", "arm", mid, V(-0.55, 0.55, -1.0), hand_, 0.004, 0.012)          # columns: toward the thumb, out of the back of the hand, along the fingers
    return J, Q


def rise(R, pos, bent, long):
    """The hips come up until the leg that carries is as straight as it was in the recording. The leg behind reaches that far by going up on the ball of its foot; the one in front by the hips coming down to it."""
    from scipy.ndimage import gaussian_filter1d
    root = lambda n: np.array([pos["pelvis"][k] + R["pelvis"][k] @ (REST["hip" + n] - REST["pelvis"]) for k in range(N)]); q = math.radians(bent); want = math.sqrt(S.THIGH ** 2 + S.SHIN ** 2 + 2 * S.THIGH * S.SHIN * math.cos(q)); most = 0.996 * long; up = []
    for n, o in (("L", "R"), ("R", "L")):
        d = pos["ankle" + n][:, 1] - pos["pelvis"][:, 1]
        for k in range(N):
            if d[k - 1] < 0 <= d[k] and pos["ankle" + o][k, 2] > pos["ankle" + n][k, 2]: h = root(n)[k] - pos["ankle" + n][k]; up.append(math.sqrt(want ** 2 - h[0] ** 2 - h[1] ** 2) - h[2])
    pos["pelvis"][:, 2] += np.mean(up); print("standing knee", round(bent, 1), "degrees as recorded: hips up by", [round(u * 1000) for u in up], "mm")
    roll = {}          # the heel goes on rising into the air, where the knee bends
    for _ in range(3):
        for n in "LR":
            h = root(n) - pos["ankle" + n]; back = pos["ankle" + n][:, 1] > pos["pelvis"][:, 1]; a = np.zeros(N)
            for k in np.where(back & (np.linalg.norm(h, axis=1) > most))[0]:
                b = R["foot" + n][k] @ BALL; side = R["foot" + n][k] @ V(1, 0, 0)
                for g in np.radians(np.arange(0.5, 32, 0.5)):
                    m = S.about(side, g)
                    if np.linalg.norm(root(n)[k] - (pos["ankle" + n][k] + b - m @ b)) <= most: break
                a[k] = g
            a = np.maximum(gaussian_filter1d(np.maximum.reduce([np.roll(a, x) for x in range(-1, 6)]), 2.4, mode="wrap"), 0); roll[n] = roll.get(n, 0) + a
            for k in np.where(a > 1e-4)[0]: b = R["foot" + n][k] @ BALL; side = R["foot" + n][k] @ V(1, 0, 0); m = S.about(side, a[k]); pos["ankle" + n][k] = pos["ankle" + n][k] + b - m @ b; R["foot" + n][k] = m @ R["foot" + n][k]
        dip = np.zeros(N)
        for n in "LR": h = root(n) - pos["ankle" + n]; lack = h[:, 2] - np.sqrt(np.maximum(most ** 2 - h[:, 0] ** 2 - h[:, 1] ** 2, 0)); dip = np.maximum(dip, lack)
        dip = np.maximum(gaussian_filter1d(np.maximum.reduce([np.roll(dip, x) for x in (-1, 0, 1)]), 1.8, mode="wrap"), 0); pos["pelvis"][:, 2] -= dip
    z = pos["pelvis"][:, 2]; pos["pelvis"][:, 2] = z - 0.07 * (z - z.min())          # and rides a little less high in the middle than on a stiff leg
    print("heels up by at most", {n: round(float(np.degrees(x.max())), 1) for n, x in roll.items()}, "degrees more")


POCKET = None
def ground(R, pos):
    """Whole-body height so the lower foot stands on the floor, and no foot goes through it."""
    from boots import stand
    low = np.zeros((N, 2)); X = np.load(H.parent / f"build/people/{BODY['shoes']}.npz")["sole|V"].astype(float)
    for k in range(N): J, Q = body(R, pos, k); low[k] = [stand(X, J, Q, n)[:, 2].min() for n in "LR"]
    return low


HEEL, BALL = V(0, 0.040, -0.083), V(0, -0.125, -0.083)          # under the ankle, in the boot
def stay(R, pos, T, U):
    """Feet that stand do not slide: first the heel keeps its place on the road, then the whole boot, then the ball of the foot; in the air the correction goes over into the next step's. -> how fast they really go"""
    from scipy.ndimage import gaussian_filter1d
    dt = T / N; at = {}; fast = []
    for n in "LR":
        pt = [pos["ankle" + n] + R["foot" + n] @ q for q in (HEEL, BALL)]; on = [x[:, 2] < x[:, 2].min() + 0.012 for x in pt]; at[n] = on
        for x, o in zip(pt, on): v = (np.roll(x[:, 1], -1) - x[:, 1]) / dt; m = o & np.roll(o, -1); fast += list(v[m & (v > 0)])
    v = float(np.median(fast)); print(f"the feet that stand go back at {v:.2f} m/s, the body on at {U:.2f}"); U = 0.5 * U + 0.5 * v if abs(v - U) < 0.25 * U else U
    for n in "LR":
        on = at[n]; st = on[0] | on[1]; k0 = next(k for k in range(N) if st[k] and not st[k - 1] and st[(k + 3) % N]); ks = []; k = k0
        while (st[k % N] or st[(k + 1) % N]) and len(ks) < N - 8: ks.append(k); k += 1
        go = lambda k: V(0, U * dt * (k - k0), 0); both = [k for k in ks if on[0][k % N] and on[1][k % N]] or [ks[len(ks) // 2]]
        # the boot turns no more while it stands
        a = np.unwrap(np.arctan2(R["foot" + n][:, 1, 0], R["foot" + n][:, 0, 0])); keep = np.zeros(N); keep[[k % N for k in ks]] = 1; keep = gaussian_filter1d(keep, 2.0, mode="wrap"); a0 = a[[k % N for k in both]].mean()
        R["foot" + n] = np.array([turnz((a0 - a[k]) * keep[k]) @ R["foot" + n][k] for k in range(N)]); pt = [pos["ankle" + n] + R["foot" + n] @ q for q in (HEEL, BALL)]
        home = [np.mean([pt[i][k % N] - go(k) for k in both], 0) for i in (0, 1)]; off = {}
        for k in ks: w = 0.5 if on[0][k % N] == on[1][k % N] else float(on[1][k % N]); off[k] = sum(g * (home[i] + go(k) - pt[i][k % N]) for i, g in ((0, 1 - w), (1, w)))
        first, last = ks[0], ks[-1]; D = np.zeros((N, 3)); air = N - (last - first)
        for k, o in off.items(): D[k % N] = o
        for q in range(1, air): e = q / air; e = e * e * (3 - 2 * e); D[(last + q) % N] = off[last] * (1 - e) + off[first] * e
        clear = 0.045 if RUN else 0.012; low = np.minimum(*[(pos["ankle" + n] + R["foot" + n] @ q)[:, 2] - min((pos["ankle" + n] + R["foot" + n] @ p_)[:, 2].min() for p_ in (HEEL, BALL)) for q in (HEEL, BALL)]); up = np.zeros(N)
        for q in range(1, air): e = q / air; up[(last + q) % N] = max(0, clear * min(1, 5 * e * (1 - e)) - low[(last + q) % N])
        D[:, 2] = gaussian_filter1d(up, 1.5, mode="wrap") * (up > 0); D = gaussian_filter1d(D, 0.8, axis=0, mode="wrap"); pos["ankle" + n] = pos["ankle" + n] + D; pos["toe" + n] = pos["toe" + n] + D; print("boot", n, "on the ground", round(len(ks) / N, 2), "of the time, whole", round(len(both) / N, 2), "; moved by at most, cm", (np.abs(D).max(0) * 100).round(1))
    return U


if __name__ == "__main__":
    name = sys.argv[1]; w0 = 0; R = None; STAND, RUN = "_idle" in name, name.endswith("_run"); BODY = about()
    args = [a.split(":") for a in sys.argv[2:]] or [(k, v) for k, v in BODY["stand" if STAND else "run" if RUN else "walk"].items()]
    for a in args:
        w = float(a[1]) if len(a) > 1 else 1.0; r, p, sec, sp = idle(a[0]) if STAND else loop(a[0], RUN); w0 += w; bent = 0 if STAND else KNEE[-1] * (w / w0) + (bent if R is not None else 0) * (1 - w / w0)
        if R is None: R, pos, T, U = r, p, sec, sp
        else: k = w / w0; R = {b: np.array([slerp(R[b][i], r[b][i], k) for i in range(N)]) for b in R}; pos = {b: pos[b] * (1 - k) + p[b] * k for b in pos}; T, U = T * (1 - k) + sec * k, U * (1 - k) + sp * k
    for b, k in (("pelvis", 0.60), ("mid", 0.65), ("chest", 0.62), ("neck", 0.55), ("head", 0.75), ("clavL", 0.6), ("clavR", 0.6), ("upL", 0.35), ("upR", 0.35)):          # stand them up straighter: take out part of the lean they keep the whole time
        u, _, v = np.linalg.svd(R[b].mean(0)); m = u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v; lean = m if b[:2] != "up" else None
        if lean is None: q = R["chest_was"]; lean = q
        if b == "chest": R["chest_was"] = m
        R[b] = np.array([slerp(np.eye(3), lean.T, k) @ x for x in R[b]])
    R.pop("chest_was")
    if not STAND:                                          # longer steps than were recorded in a small hall: feet farther out before and behind, and that much faster over the ground; heel and toe come up with them
        far = BODY["stretch"] if RUN else BODY["stride"]; U *= far
        for n in "LR":
            pos["ankle" + n][:, 1] *= far; pos["toe" + n][:, 1] *= far
            if RUN: pos["ankle" + n][:, 1] -= 0.075; pos["toe" + n][:, 1] -= 0.075          # they came down under themselves; a step at this speed reaches out
            if not RUN: u, _, v = np.linalg.svd(R["foot" + n].mean(0)); m = u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v; R["foot" + n] = np.array([slerp(x, m, -0.5 * (far - 1)) for x in R["foot" + n]])
    for n, s in (("L", 1), ("R", -1)):                     # a thick coat holds the arms away from the sides; they swing as they were recorded
        for b, k in (("up", 0.15 if RUN else 0.30 if STAND else 1 - BODY["swing"]), ("fore", 0.15 if RUN else 0.30 if STAND else 1 - BODY["swing"])): u, _, v = np.linalg.svd(R[b + n].mean(0)); m = u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v; R[b + n] = np.array([slerp(x, m, k) for x in R[b + n]])
        d = np.mean([R["up" + n][k] @ unit(REST["elbow" + n] - REST["shoulder" + n]) for k in range(N)], 0); have = math.degrees(math.atan2(d[0] * s, -d[2]))
        at = (8.5, 1.5) if STAND else (9.5, 3.5); on = (0, 7) if STAND else (0, 0) if RUN else (-7, -3)          # standing, they rest against the coat, hands a little before the thighs
        for b, a, f in zip(("up", "fore"), at, on): R[b + n] = np.array([S.rx(-f) @ S.ry(-s * (a - have)) @ x for x in R[b + n]])
        if RUN:                                            # the fists go forward past the hips, not across the coat
            for k in range(N): e = R["fore" + n][k] @ unit(REST["wrist" + n] - REST["elbow" + n]); a, b_ = math.atan2(e[0] * s, -e[1] + 1e-6), math.hypot(e[0], e[1]); R["fore" + n][k] = S.rz(s * math.degrees((0.25 * a - 0.02) - a) * min(1, max(0, -e[1] / 0.35)) if abs(a) < 2.4 else 0) @ R["fore" + n][k]
        if not STAND and not RUN and not (BODY["carry"] == "umbrella" and n == "R"):          # swinging, they pass close by the coat: what goes out to the side in one picture and not in the next is what made the elbow stick out
            for b, l, a, keep in (("up", ("shoulder", "elbow"), 7.5, 0.45), ("fore", ("elbow", "wrist"), 1.5, 0.70)):
                e = np.array([x @ unit(REST[l[1] + n] - REST[l[0] + n]) for x in R[b + n]]); side = np.degrees(np.arcsin(np.clip(e[:, 0] * s, -1, 1))); want = a + keep * (side - side.mean())
                for k in range(N): t = V(math.sin(math.radians(want[k])) * s, *(e[k, 1:] / np.linalg.norm(e[k, 1:]) * math.cos(math.radians(want[k])))); R[b + n][k] = S.between(e[k], t) @ R[b + n][k]
        # the hand hangs from the end of the forearm: it goes on where that points, its weight pulls it down and it comes a little late; the back of it looks forward and out, as it does on anybody who does not think of it
        e = np.array([x @ unit(REST["wrist" + n] - REST["elbow" + n]) for x in R["fore" + n]]); late = np.roll(e, 5, 0); f = unit((0.62 if STAND or RUN else 0.44) * e + (0.20 if STAND or RUN else 0.38) * late + V(0, 0, -(0.04 if RUN else 0.18)) + V(-s * (0.10 if RUN else 0.02), 0, 0)); out = math.radians({"L": 58, "R": 66}[n] + (22 if RUN else 0)); twist = 0.10 * (e[:, 1] - e[:, 1].mean())          # as the arm goes back the thumb turns in a little
        b = np.stack([s * np.sin(out + s * 0 + twist), -np.cos(out + twist), np.full(N, 0.10)], 1); R["hand" + n] = np.array([hand(n, b[k], f[k]) @ S.HANDREST[n].T for k in range(N)])
        x = np.array([R["fore" + n][k] @ (S.HANDREST[n][:, 2]) for k in range(N)]); print("hand", n, "bent at the wrist by", round(float(np.degrees(np.arccos(np.clip((e * f).sum(1), -1, 1))).mean()), 1), "degrees; elbow", np.degrees(np.arccos(np.clip([R["up" + n][k] @ unit(REST["elbow" + n] - REST["shoulder" + n]) @ e[k] for k in (0, 16, 32, 48)], -1, 1))).round())
        R["clav" + n] = np.array([S.ry(-s * 3) @ S.rz(-s * 3) @ x for x in R["clav" + n]])          # shoulders a little up against the rain
    BODY["carry"] == "umbrella" and print("holds an umbrella")
    if "pocket" in name or BODY["walk_pockets"] and not STAND: POCKET = (1, REST["pelvis"][2])
    for b, a in BODY["stoop"].items(): R[b] = np.array([S.rx(a) @ x for x in R[b]])
    if STAND and BODY.get("weight"):                       # on one leg: that hip out and up, the other knee loose, the shoulders the other way
        g = BODY["weight"]; s = 1 if g["on"] == "L" else -1; free = "R" if s == 1 else "L"; pos["pelvis"][:, 0] += s * g["shift"]; pos["pelvis"][:, 2] -= 0.006
        for b, a in (("pelvis", g["hip"]), ("mid", 0.3 * g["hip"]), ("chest", -0.55 * g["hip"]), ("neck", -0.2 * g["hip"]), ("clavL", -0.6 * g["hip"]), ("clavR", -0.6 * g["hip"])): R[b] = np.array([S.ry(-s * a) @ x for x in R[b]])
        R["clav" + g["on"]] = np.array([S.ry(s * g["shoulder"]) @ x for x in R["clav" + g["on"]]]); pos["ankle" + free] = pos["ankle" + free] + V(0, -g["foot"], 0); R["foot" + free] = np.array([S.rz(-s * g["toes"]) @ x for x in R["foot" + free]])
    for it in range(3):
        low = ground(R, pos); sole = 0.0; print("lowest point of each boot, mm: least", (low.min(0) * 1000).round(1), " floor needs", sole * 1000)
        for i, n in enumerate("LR"): pos["ankle" + n][:, 2] += np.maximum(sole - low[:, i], 0) + min(0, sole - low[:, i].min())
        if it == 0: pos["pelvis"][:, 2] += sole - 0.5 * low.min(0).sum()
    if not STAND: U = stay(R, pos, T, U)
    if not STAND and not RUN:                              # recorded in a small hall they went slowly; as fast as this the hip over the lifted foot sinks more, and the chest keeps level above it. Whoever sways a good deal already is left as they are
        tilt = np.arcsin(np.clip(R["pelvis"][:, 2, 0], -1, 1)); more = (tilt - tilt.mean()) * min(1.6, max(0, 1.4 * far - 0.4), max(0, math.radians(5) / np.ptp(tilt) - 1)); print("hips tilt by", np.degrees(np.ptp(tilt)).round(1), "->", np.degrees(np.ptp(tilt + more)).round(1), "degrees")
        for bone, share in (("pelvis", 1), ("mid", 0.5)): R[bone] = np.array([S.about(V(0, 1, 0), -share * a) @ x for a, x in zip(more, R[bone])])
    from scipy.ndimage import gaussian_filter1d
    if not STAND:                                          # our hips and ankles sit otherwise than theirs: the pelvis comes up until the legs are as straight as they were in the recording, and dips where a leg could not reach
        long = S.THIGH + S.SHIN
        def hips(): return np.array([[pos["pelvis"][k] + R["pelvis"][k] @ (REST["hip" + n] - REST["pelvis"]) - pos["ankle" + n][k] for n in "LR"] for k in range(N)])
        def low_(): g = ground(R, pos); return g < 0.022
        if RUN:
            for _ in range(8): h = hips(); r = np.linalg.norm(h, axis=2) / long; st = low_(); pos["pelvis"][:, 2] += (0.955 - np.percentile(r[st], 80)) * long * 0.9
        h = hips(); room = np.sqrt(np.maximum((0.9955 * long) ** 2 - (h[..., :2] ** 2).sum(-1), 0)) - h[..., 2]; room = np.where(low_(), room, 1).min(1)          # how far it could still come up over the feet that stand
        if RUN: dip = np.minimum(room, 0); dip = np.minimum(gaussian_filter1d(np.minimum.reduce([np.roll(dip, a) for a in (-2, -1, 0, 1, 2)]), 1.6, mode="wrap"), 0); pos["pelvis"][:, 2] += dip
        else: z = pos["pelvis"][:, 2] + room; z = np.where(room > 0.5, z.min() + 0.06, z); lo = z.min(); z = lo + 0.052 * np.tanh((z - lo) / 0.052); z = np.minimum(gaussian_filter1d(np.minimum.reduce([np.roll(z, a) for a in (-1, 0, 1)]), 2.2, mode="wrap"), z + 0.004); pos["pelvis"][:, 2] = gaussian_filter1d(z, 1.0, mode="wrap")          # over a straight leg it rides highest, with both feet down lowest
        if not RUN: rise(R, pos, bent, long)
        print("pelvis from", pos["pelvis"][:, 2].min().round(3), "to", pos["pelvis"][:, 2].max().round(3))
    up = ground(R, pos).min(1); drop = gaussian_filter1d(up, 1.2, mode="wrap"); drop = np.minimum(drop, up)
    if RUN: print("off the ground", (up > 0.012).mean().round(2), "of the time"); drop = np.zeros(N)
    print("both feet off the ground by at most, mm", round(up.max() * 1000, 1))
    for b in pos: pos[b][:, 2] -= drop
    J, Q = zip(*[body(R, pos, k) for k in range(N)]); st = [max(np.linalg.norm(pos["ankle" + n][k] - J[k]["ankle" + n]) for n in "LR") for k in range(N)]; print("legs too short by at most", round(max(st) * 1000, 1), "mm; loop jump", round(max(np.linalg.norm(J[0][j] - 2 * J[-1][j] + J[-2][j]) for j in J[0]) * 1000, 1), "mm against", round(max(np.linalg.norm(J[k + 1][j] - 2 * J[k][j] + J[k - 1][j]) for j in J[0] for k in range(1, N - 1)) * 1000, 1), "inside the loop")
    o = {"J_" + j: np.array([x[j] for x in J]) for j in J[0]}; o.update({"R_" + b: np.array([x[b] for x in Q]) for b in S.NAMES}); np.savez(H.parent / f"build/people/walk_{name}.npz", seconds=T, speed=U, **o); print(name, f"{T:.2f} s, {U:.2f} m/s, eyes at", np.round(np.mean([S.eyes(a, b) for a, b in zip(J, Q)], 0), 3))
