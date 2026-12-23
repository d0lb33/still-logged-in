"""The street cat: a grown short-haired tabby, 46 cm from nose to rump, 25 cm at the shoulder.
  Blender -b --factory-startup -P life/cat.py -- look OUT.png [view ...]     a picture of the shape in the studio
Maya's own cat is black: no cat of the street may be."""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from shape import *

S = Skeleton()
for n, p, a in [("hips", None, (0, 0.130, 0.218)), ("spine1", "hips", (0, 0.060, 0.228)), ("spine2", "spine1", (0, -0.015, 0.228)), ("chest", "spine2", (0, -0.085, 0.220)),
                ("neck", "chest", (0, -0.140, 0.232)), ("head", "neck", (0, -0.182, 0.268)), ("jaw", "head", (0, -0.196, 0.258)), ("ear.l", "head", (0.024, -0.186, 0.302)), ("ear.r", "head", (-0.024, -0.186, 0.302)),
                ("eye.l", "head", (0.0148, -0.2205, 0.2820)), ("eye.r", "head", (-0.0148, -0.2205, 0.2820))]: S.bone(n, p, a)
for t, s in (("l", 1), ("r", -1)):
    S.bone("scap." + t, "chest", (s * 0.028, -0.098, 0.236)).bone("arm." + t, "scap." + t, (s * 0.038, -0.142, 0.168)).bone("fore." + t, "arm." + t, (s * 0.036, -0.092, 0.122)).bone("hand." + t, "fore." + t, (s * 0.034, -0.112, 0.034)).bone("toes." + t, "hand." + t, (s * 0.034, -0.126, 0.012))
    S.bone("thigh." + t, "hips", (s * 0.034, 0.128, 0.196)).bone("shin." + t, "thigh." + t, (s * 0.046, 0.078, 0.124)).bone("foot." + t, "shin." + t, (s * 0.038, 0.176, 0.070)).bone("pad." + t, "foot." + t, (s * 0.037, 0.148, 0.013))
TAIL = [(0, 0.172, 0.222), (0, 0.204, 0.206), (0, 0.232, 0.180), (0, 0.254, 0.150), (0, 0.273, 0.121), (0, 0.294, 0.098), (0, 0.320, 0.084), (0, 0.349, 0.080), (0, 0.376, 0.086)]
for i, a in enumerate(TAIL[:-1]): S.bone(f"tail{i}", "hips" if i == 0 else f"tail{i-1}", a)
A = {n: a for n, a in zip(S.names, S.at)}
E = np.array([0.0148, -0.2205, 0.2820]); ER = 0.0104          # the eye


def body():
    f = Field(); M = np.array([-1, 1, 1])
    def two(kind, *a, **k):
        getattr(f, kind)(*a, **k); getattr(f, kind)(*[np.array(x) * M if np.ndim(x) == 1 and len(x) == 3 and i < (1 if kind == "ball" else 2) else x for i, x in enumerate(a)], **k)
    # the trunk, each lump on its own bone: a deep narrow chest, a tucked belly with its loose fold, the rump
    f.bone = "chest"; f.ball((0, -0.080, 0.180), (0.0395, 0.066, 0.059), 0.02).cone((0, -0.115, 0.219), (0, -0.040, 0.222), 0.015, 0.016, 0.03)
    f.bone = "spine2"; f.ball((0, -0.015, 0.182), (0.047, 0.066, 0.055), 0.045).cone((0, -0.040, 0.222), (0, 0.030, 0.222), 0.016, 0.017, 0.03)
    f.bone = "spine1"; f.ball((0, 0.055, 0.184), (0.0475, 0.066, 0.050), 0.045).cone((0, 0.030, 0.222), (0, 0.095, 0.222), 0.017, 0.018, 0.03).ball((0, 0.045, 0.146), (0.028, 0.052, 0.020), 0.045)
    f.bone = "hips"; f.ball((0, 0.125, 0.190), (0.0455, 0.058, 0.048), 0.045).cone((0, 0.095, 0.222), (0, 0.150, 0.216), 0.018, 0.016, 0.03)
    f.bone = "neck"; f.cone((0, -0.122, 0.206), (0, -0.172, 0.258), 0.0420, 0.0370, 0.045)
    f.ball((0, -0.184, 0.2385), (0.027, 0.029, 0.019), 0.032)
    f.bone = "chest"; f.ball((0, -0.132, 0.180), (0.029, 0.026, 0.040), 0.035)
    # the head
    f.bone = "head"; f.ball((0, -0.188, 0.2790), (0.0350, 0.0385, 0.0300), 0.012); two("ball", (0.0225, -0.199, 0.2655), (0.0212, 0.0255, 0.0190), 0.016)
    f.cone((0, -0.212, 0.2805), (0, -0.2385, 0.2690), 0.0170, 0.0100, 0.012); two("ball", (0.0150, -0.2130, 0.2945), (0.0135, 0.0130, 0.0075), 0.010); f.cone((0, -0.205, 0.2590), (0, -0.2270, 0.2585), 0.0165, 0.0095, 0.013)
    f.ball((0, -0.2290, 0.2515), (0.0064, 0.0078, 0.0050), 0.0045); two("ball", (0.0066, -0.2352, 0.2606), (0.0074, 0.0088, 0.0061), 0.0030); f.cone((0, -0.2468, 0.2640), (0, -0.2440, 0.2560), 0.0011, 0.0012, 0.0025, cut=True); f.ball((0, -0.2445, 0.2680), (0.0047, 0.0036, 0.0031), 0.0045)
    two("ball", (0.0025, -0.2478, 0.2672), (0.0011, 0.0016, 0.0009), 0.0008, cut=True)
    # the lids: a ball a little wider than the eye, cut open to an almond that rises to the outside
    for s in (1, -1):
        e = E * (s, 1, 1); f.ball(e, ER + 0.0020, 0.007)
        out = np.array([s * 0.11, -0.98, 0.10]); out /= np.linalg.norm(out); r = np.cross(out, (0, 0, 1)); r /= np.linalg.norm(r); r *= np.sign(r[0]) * s; u = np.cross(r, out); u *= np.sign(u[2]); a = 0.23; r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)
        def almond(p, e=e, out=out, r=r, u=u):
            q = p - e; x, y, z = q @ r, q @ u, q @ out; return np.maximum(np.maximum(np.hypot(x, y - 0.0066) - 0.0123, np.hypot(x, y + 0.0083) - 0.0126), 0.002 - z)
        f.add(almond, 0.0012, True, (e - 0.016, e + 0.016))
    # ears: a leaf of a cone, hollow in front
    for s in (1, -1):
        b, t = np.array([s * 0.0228, -0.1830, 0.2985]), np.array([s * 0.0368, -0.1845, 0.3335]); ax = (t - b) / np.linalg.norm(t - b); fw = np.array([s * 0.42, -0.90, 0.0]); fw -= ax * (fw @ ax); fw /= np.linalg.norm(fw); sd = np.cross(ax, fw)
        def ear(p, b=b, ax=ax, fw=fw, sd=sd, L=np.linalg.norm(t - b)):
            q = p - b; h, x, y = q @ ax, q @ sd, q @ fw; k = np.clip(h / L, -0.35, 1); w = 0.0180 * np.maximum(1 - np.maximum(k, 0), 0.0) ** 0.70 * (1 + 2.2 * np.minimum(k, 0)) + 0.0014
            o = (np.hypot(x / w, y / (w * 0.62)) - 1) * w * 0.62; i = (np.hypot(x / np.maximum(w - 0.0022, 1e-4), (y - 0.0040 - 0.003 * k) / np.maximum(w * 0.66 - 0.0012, 1e-4)) - 1) * np.maximum(w - 0.0022, 1e-4) * 0.62
            return np.maximum(np.maximum(o, -np.where(h > 0.001, i, 0.01)), np.maximum(h - L, -0.012 - h))
        f.add(ear, 0.009, False, (np.minimum(b, t) - 0.02, np.maximum(b, t) + 0.02))
    # legs, each paw with four toes
    for t, s in (("l", 1), ("r", -1)):
        g = lambda *p: np.array(p) * (s, 1, 1); j = lambda n: A[n + ".l"] * (s, 1, 1)
        f.bone = "scap." + t; f.ball(g(0.030, -0.106, 0.196), (0.0125, 0.034, 0.042), 0.030); f.bone = "arm." + t; f.cone(j("arm") + g(-0.004, 0.006, 0), j("fore"), 0.0225, 0.0190, 0.036)
        f.bone = "fore." + t; f.cone(j("fore") + g(0, 0.003, 0.004), g(0.034, -0.110, 0.050), 0.0180, 0.0122, 0.012).cone(g(0.034, -0.110, 0.050), j("hand"), 0.0122, 0.0125, 0.006)
        f.bone = "hand." + t; f.ball(g(0.034, -0.122, 0.0155), (0.0132, 0.0180, 0.0115), 0.009)
        f.bone = "thigh." + t; f.ball(g(0.040, 0.106, 0.166), (0.0235, 0.050, 0.050), 0.036).cone(j("thigh"), j("shin") + g(-0.002, 0.004, 0), 0.033, 0.0195, 0.034)
        f.bone = "shin." + t; f.cone(j("shin"), g(0.040, 0.156, 0.082), 0.0190, 0.0108, 0.014).cone(g(0.040, 0.156, 0.082), j("foot"), 0.0108, 0.0106, 0.006)
        f.bone = "foot." + t; f.cone(j("foot"), g(0.037, 0.150, 0.026), 0.0104, 0.0108, 0.006)
        f.bone = "pad." + t; f.ball(g(0.037, 0.135, 0.0155), (0.0140, 0.0225, 0.0120), 0.010)
        for y0, w in ((-0.1405, 0.0148), (0.1165, 0.0138)):
            f.bone = ("toes." if y0 < 0 else "pad.") + t
            for k, x in enumerate((-0.0080, -0.0028, 0.0028, 0.0080)): f.ball(g((0.034 if y0 < 0 else 0.037) + x, y0 + (0.0050 if k in (0, 3) else 0), 0.0088), (0.0042, 0.0098, 0.0070), 0.0020)
    r = [0.0128, 0.0092, 0.0084, 0.0088, 0.0098, 0.0092, 0.0098, 0.0084, 0.0046]
    for i in range(8): f.bone = f"tail{i}"; f.cone(TAIL[i], TAIL[i + 1], r[i], r[i + 1], 0.0025 if i else 0.012)
    return f


# ---- the flesh in other poses. HEAD: how much larger the head is than it was first drawn, about its own joint; Life.swift does the same
HEAD = 1.13; SKULL = ("head", "jaw", "ear.l", "ear.r", "eye.l", "eye.r")


def extra(pose):
    """Flesh and loose skin that gathers only there: the ruff over a drawn-in neck, the belly that sinks between the thighs."""
    o = []
    def lump(bone, c, r, k):
        for s in ((1, -1) if c[0] else (1,)): f = Field().ball((c[0] * s, c[1], c[2]), r, k).parts[0]; o.append((bone, f[0], k, f[3]))
    if pose == "sit": lump("neck", (0, -0.156, 0.208), (0.030, 0.028, 0.034), 0.045); lump("chest", (0, -0.128, 0.160), (0.036, 0.026, 0.040), 0.045); lump("chest", (0.034, -0.104, 0.182), (0.024, 0.040, 0.046), 0.040); lump("spine2", (0.030, -0.030, 0.176), (0.026, 0.050, 0.040), 0.045); lump("spine1", (0, 0.060, 0.140), (0.040, 0.050, 0.030), 0.05); lump("neck", (0.018, -0.134, 0.232), (0.022, 0.028, 0.026), 0.04)
    if pose == "crouch": lump("neck", (0, -0.150, 0.216), (0.034, 0.032, 0.034), 0.045); lump("spine1", (0, 0.030, 0.140), (0.044, 0.070, 0.026), 0.05)
    return o


def poses(tool):
    """Asks the game's own code how the cat holds its bones. tool: the small program made from city/LifeMoves.swift"""
    import json, subprocess, tempfile
    d = Path(tempfile.mkdtemp()); (d / "in.json").write_text(json.dumps(dict(names=S.names, parent=S.parent, at=[list(map(float, a)) for a in S.at]))); subprocess.run([tool, d / "in.json", d / "out.json"], check=True); o = json.loads((d / "out.json").read_text()); r = {}
    for n, l in o.items():
        l = np.array(l); Q, P = l[:, :4], l[:, 4:].copy(); h = P[S["head"]].copy()
        for b in SKULL: P[S[b]] = h + (P[S[b]] - h) * HEAD
        r[n] = (Q, P)
    return r


def skinned(V, N, b, w, Q, P):
    """What the graphics chip does with every point."""
    x, n = np.zeros_like(V), np.zeros_like(V)
    for k in range(4):
        for i in np.unique(b[:, k]):
            m = (b[:, k] == i) & (w[:, k] > 0)
            if not m.any(): continue
            s = HEAD if S.names[i] in SKULL else 1.0; a = w[m, k, None] / 255.0; x[m] += a * (rot(Q[i], (V[m] - S.at[i])) * s + P[i]); n[m] += a * rot(Q[i], N[m])
    return x, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def locks(f, V, N, T, uv, many=7600, seed=7):
    """Loose locks over the coat, where a cat's outline is broken: cheeks, ruff, belly, tail, the backs of the thighs. -> roots (which triangle, where in it), and each lock's five places in space at rest."""
    rng = np.random.default_rng(seed); A_, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; area = np.linalg.norm(np.cross(B - A_, C - A_), axis=1); m = (A_ + B + C) / 3; n = N[T].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True); _, hair = coat(m, n)
    x, y, z = np.abs(m[:, 0]), m[:, 1], m[:, 2]; head = step(-0.170, -0.186, y) * (z > 0.235)
    want = 0.55 + 1.6 * head * step(-0.219, -0.205, y) * step(0.290, 0.280, z) * step(0.020, 0.027, x) + 1.5 * step(-0.09, -0.12, y) * step(0.12, 0.15, z) * step(0.262, 0.245, z) + 1.2 * step(0.155, 0.142, z) * step(0.125, 0.135, z) * (y < 0.12) - 0.15 * step(0.17, 0.20, y) + 0.8 * step(0.12, 0.16, y) * (z > 0.12) + 0.5 * step(0.215, 0.23, z) * (y > -0.12)
    want *= (hair > 0.0040) * (1 - 0.6 * head * (y < -0.222)) * (z > 0.03); pick = rng.choice(len(T), many, p=area * want / (area * want).sum()); a, b = np.sqrt(rng.random(many)), rng.random(many); w = np.stack([1 - a, a * (1 - b), a * b], 1)
    root = np.einsum("nk,nkj->nj", w, V[T[pick]]); n = f.normal(root); _, h = coat(root, n); l = lie(root, n); side = np.cross(n, l); L = np.minimum(h * rng.uniform(1.0, 1.55, many), 0.023) * (1 - 0.35 * step(0.17, 0.20, root[:, 1])); up = rng.uniform(0.34, 0.62, many)[:, None]; off = rng.normal(0, 0.16, many)[:, None]
    t = np.linspace(0, 1, 5)[None, :, None]; path = (n[:, None] * up[:, None] * (t - 0.40 * t * t) + (l + side * off)[:, None] * (0.45 * t + 0.55 * t * t)) * L[:, None, None]
    return pick, w, root, n, path, L, np.einsum("nk,nkj->nj", w, uv[T[pick]])


def settle(f, V, N, T, b, w, R, pose):
    """The skin goes with the flesh from standing into this pose, a little at a time, laid on again at every step, so that it stretches over a fold and does not tear in it.
    -> how far each point has to go in its own space at rest, its normal there, what it sees of the sky."""
    size = {n: HEAD for n in SKULL}; ids = np.unique(np.round(V * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); n = ids.max() + 1; count = np.bincount(ids, minlength=n)[:, None]
    skull = (np.isin(b, [S[k] for k in SKULL]) * w).sum(1) / 255.0; free = step(0.985, 0.62, skull)[:, None]; more = extra(pose)
    e = np.unique(np.sort(np.concatenate([ids[T[:, [0, 1]]], ids[T[:, [1, 2]]], ids[T[:, [2, 0]]]]), 1), axis=0); e = e[e[:, 0] != e[:, 1]]; deg = np.bincount(e.ravel(), minlength=n)[:, None]
    def even(d, times, much=0.5):
        s = np.zeros((n, 3)); np.add.at(s, ids, d); s /= count
        for _ in range(times): q = np.zeros_like(s); np.add.at(q, e[:, 0], s[e[:, 1]]); np.add.at(q, e[:, 1], s[e[:, 0]]); s = (1 - much) * s + much * q / np.maximum(deg, 1)
        return s[ids]
    last, _ = skinned(V, N, b, w, *R[pose + "0"]); x = last.copy(); steps = 16
    for k in range(1, steps + 1):
        Q, P = R[f"{pose}{k}"]; now, n0 = skinned(V, N, b, w, Q, P); x += now - last; last = now; F = f.posed(S, Q, P, size, more if k > steps // 2 else ())
        x = now + even(x - now, 3) * free
        for _ in range(3 if k < steps else 8): x -= F.normal(x) * np.clip(F.at(x), -0.005, 0.005)[:, None] * free
        if k < steps: g = even(x, 1) - x; nn = F.normal(x); g -= nn * (g * nn).sum(1)[:, None]; x += g * 0.35 * free          # and slides along it a little where it bunches
    x = now + even(x - now, 4) * free
    for _ in range(3): x -= F.normal(x) * np.clip(F.at(x), -0.005, 0.005)[:, None] * free
    x = now + even(x - now, 1) * free
    for _ in range(2): x -= F.normal(x) * np.clip(F.at(x), -0.005, 0.005)[:, None] * free
    def real(X):                                                # the normals of the skin as it lies, not of the flesh it should lie on: at a fold they are not the same, and the hair would stand into the skin
        g = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); s = np.zeros((n, 3)); [np.add.at(s, ids[T[:, i]], g) for i in range(3)]; return s[ids] / np.maximum(np.linalg.norm(s[ids], axis=1, keepdims=True), 1e-12)
    sign = np.sign((real(V) * N).sum()); nn = sign * real(x); nn = nn * free + n0 * (1 - free); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); o = F.open(x, nn) * (0.45 + 0.55 * step(-0.02, 0.10, x[:, 2] + 0.10 * nn[:, 2])); x0 = now
    A_ = np.zeros((len(V), 3, 3))                               # back into the space at rest, through the same bones
    for i in range(len(S.names)): A_ += ((b == i) * w).sum(1)[:, None, None] / 255.0 * np.stack([rot(Q[i], c) for c in np.eye(3)], 1) * (HEAD if S.names[i] in SKULL else 1.0)
    u, sv, vt = np.linalg.svd(A_); si = sv / (sv * sv + 0.004); inv_ = np.einsum("nji,nj,nkj->nik", vt, si, u); d = np.einsum("nij,nj->ni", inv_, x - x0); m = np.einsum("nij,nj->ni", inv_, nn); m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9); l = np.linalg.norm(d, axis=1, keepdims=True); d *= np.minimum(1, 0.11 / np.maximum(l, 1e-9))
    return d, m, o, x, nn


def flesh(p):
    """How much of each bone is in each point."""
    b = [None] * len(S.names)
    def put(n, a, e, r, w=None): b[S[n]] = (a, e, r) + ((w,) if w else ())
    low = lambda p: 1 - 0.0 * p[:, 0]
    put("hips", (0, 0.085, 0.20), (0, 0.150, 0.205), 0.040); put("spine1", (0, 0.020, 0.195), (0, 0.060, 0.195), 0.044); put("spine2", (0, -0.055, 0.195), (0, -0.015, 0.195), 0.046); put("chest", (0, -0.120, 0.190), (0, -0.085, 0.190), 0.044)
    put("neck", (0, -0.145, 0.228), (0, -0.165, 0.250), 0.034); put("head", (0, -0.182, 0.283), (0, -0.238, 0.272), 0.030); put("jaw", (0, -0.212, 0.250), (0, -0.236, 0.2505), 0.0040, lambda p: step(0.2580, 0.2545, p[:, 2]) * step(-0.200, -0.214, p[:, 1]))
    for t, s in (("l", 1), ("r", -1)):
        m = lambda p, s=s: step(-0.004, 0.012, p[:, 0] * s); g = lambda *q: np.array(q) * (s, 1, 1); j = lambda n: A[n + "." + t]
        put("ear." + t, g(0.029, -0.1840, 0.314), g(0.0345, -0.185, 0.344), 0.012, lambda p, m=m: m(p) * step(0.302, 0.312, p[:, 2]))
        put("scap." + t, g(0.036, -0.100, 0.225), g(0.040, -0.128, 0.182), 0.014, m); put("arm." + t, j("arm"), j("fore"), 0.018, m); put("fore." + t, j("fore"), j("hand") + g(0, 0, 0.012), 0.013, m)
        put("hand." + t, j("hand"), j("toes"), 0.012, m); put("toes." + t, j("toes") + g(0, -0.006, 0), g(0.034, -0.145, 0.010), 0.010, m)
        put("thigh." + t, g(0.042, 0.118, 0.180), j("shin"), 0.026, m); put("shin." + t, j("shin"), g(0.040, 0.160, 0.080), 0.014, m); put("foot." + t, j("foot"), g(0.037, 0.156, 0.026), 0.010, m); put("pad." + t, j("pad"), g(0.037, 0.115, 0.010), 0.012, m)
    for i in range(8): put(f"tail{i}", TAIL[i], TAIL[i + 1], 0.011)
    W = weights(p, b, 0.007, 3.2)
    head = step(-0.180, -0.206, p[:, 1]) * step(0.226, 0.2545, p[:, 2]) + step(0.292, 0.300, p[:, 2]); head = np.clip(head, 0, 1)          # a skull does not bend
    keep = np.zeros(len(b)); keep[[S["head"], S["jaw"], S["ear.l"], S["ear.r"]]] = 1; W *= 1 - head[:, None] * (1 - keep)
    return W


def srgb(h): c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def coat(p, n, kind="tabby"):
    """Colour (linear), and how long the hair is, metres. Mackerel stripes, rings on legs and tail, an M on the brow, white from the chin down the chest and on the paws."""
    dark, mid, pale, white, pink = [srgb(h) for h in dict(tabby=("241c16", "6f5c48", "a48f74", "d9d2c4", "b06f66"), ginger=("6e3c1e", "9a6238", "c09468", "ddd5c6", "b8766c"))[kind]]
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; wob = noise(p, 24, 3) * 0.5 + noise(p, 60, 5) * 0.25; lay = np.where
    edge = noise(p, 160, 21) * 0.6 + noise(p, 380, 22) * 0.4; trunk = step(-0.16, -0.12, y) * step(0.185, 0.165, y) * step(0.125, 0.150, z)
    s = np.sin((y + 0.016 * wob + 0.16 * (0.22 - z)) * 2 * np.pi / 0.031 + 1.6 * noise(p, 14, 31)) + 0.35 * edge; stripe = step(0.15, 0.95, s) * trunk * step(0.262, 0.235, z) * np.clip(0.62 + 0.75 * noise(p, 30, 33), 0.12, 1)
    spine = (0.35 + 0.65 * step(-0.35, 0.25, noise(p, 38, 41) + 0.4 * edge)) * step(0.012, 0.003, x + 0.006 * wob + 0.003 * edge) * step(0.205, 0.225, z) * step(-0.15, -0.11, y)
    tail = step(0.178, 0.196, y) * (z > 0.03) * step(0.085, 0.10, z + (y > 0.29) * 0.05); s = np.sin(y * 2 * np.pi / 0.024 + 0.8 * wob); ring = step(0.1, 0.7, s) * step(0.186, 0.205, y); tip = step(0.345, 0.358, y)
    leg = step(0.150, 0.125, z) * (y < 0.186) * np.maximum(step(-0.055, -0.080, y), step(0.030, 0.055, y)); band = step(0.35, 0.85, np.sin(z * 2 * np.pi / 0.021 + 1.2 * wob)) * leg * step(0.040, 0.055, z)
    head = step(-0.170, -0.186, y) * step(0.228, 0.244, z); brow = head * step(0.286, 0.296, z) * step(0.3, 0.8, np.sin(x * 2 * np.pi / 0.0115 - 0.6)) * step(0.024, 0.018, x) * step(-0.165, -0.19, y)
    cheek = head * step(0.35, 0.8, np.sin((z - 0.42 * (x - 0.015)) * 2 * np.pi / 0.0135 + 0.4 * wob) + 0.3 * edge) * step(0.0205, 0.0265, x) * step(0.296, 0.288, z) * step(-0.228, -0.216, y)
    k = np.clip(np.maximum.reduce([stripe * 0.80, spine * 0.9, ring * 0.9, tip, band * 0.7, brow * 0.85, cheek * 0.85]), 0, 1)
    ground = mid + (pale - mid) * np.clip(step(0.205, 0.150, z + 0.012 * wob) * trunk + 0.45 * leg + head * step(0.275, 0.262, z) + 0.25 * noise(p, 45, 9) + 0.30 * edge, 0, 1)[:, None]
    c = ground + (dark - ground) * k[:, None]
    strand = noise(np.stack([p[:, 0], p[:, 1] * 0.30, p[:, 2] * 0.16], 1), 620, 57) * 0.007 + noise(np.stack([p[:, 0], p[:, 1] * 0.4, p[:, 2] * 0.22], 1), 300, 58) * 0.005; bib = step(-0.116, -0.144, y + 0.010 * wob + strand) * step(0.262, 0.250, z + 0.004 * wob) * step(0.035, 0.013, x + strand + 0.006 * wob + 0.004 * edge + 0.05 * (z - 0.17) * (z > 0.17) + 0.010 * noise(p, 55, 51) + 0.006 * edge) * step(0.10, 0.13, z); muzzle = np.maximum(head * step(-0.2260, -0.2320, y + 0.002 * edge + 0.004 * noise(p, 90, 71)) * step(0.2690, 0.2635, z + 0.002 * edge) * step(0.0160, 0.0125, x + 0.002 * edge), head * step(0.2540, 0.2470, z + 0.004 * edge) * step(-0.195, -0.212, y) * step(0.0200, 0.0120, x + 0.003 * edge))
    sock = step(0.044, 0.036, z + 0.006 * wob + 0.003 * edge) * (y < 0.19); belly = step(0.146, 0.136, z) * step(0.028, 0.018, x) * trunk
    k = np.clip(np.maximum.reduce([bib, muzzle, sock, belly * 0.8]), 0, 1); c = c + (white - c) * k[:, None]
    e = np.minimum(np.linalg.norm(p - E, axis=1), np.linalg.norm(p - E * (-1, 1, 1), axis=1)); face = head * (p[:, 1] < -0.205)
    rim = step(ER + 0.0030, ER + 0.0018, e) * face; ring = step(ER + 0.0095, ER + 0.0045, e) * face; c = c + (pale * 1.15 - c) * (ring * 0.7)[:, None]; c = c + (srgb("17110e") - c) * rim[:, None]
    zz = z - 0.2690; nose = step(1.12, 0.92, np.hypot(x / (0.0050 * np.clip(1 + zz / 0.0075, 0.25, 1.1)), zz / 0.0038)) * step(-0.2395, -0.2415, y); c = c + (pink * (0.42 + 0.16 * step(0, 0.003, zz))[:, None] - c) * nose[:, None]; hole = step(0.0021, 0.0010, np.hypot(x - 0.0026, (zz + 0.0017) * 1.3)) * nose; c = c + (srgb("1a0d0b") - c) * hole[:, None]
    ear = (z > 0.300) * step(-0.05, 0.35, -n[:, 1]) * step(0.018, 0.024, x); inner = ear * step(0.299, 0.310, z); c = c + (srgb("9c6a5e") * 0.8 - c) * (inner * 0.75)[:, None]; back = step(0.300, 0.316, z) * step(0.1, 0.5, n[:, 1]); c = c + (dark * 1.5 - c) * (back * 0.6)[:, None]
    q = np.stack([x, z], 1); up = step(0.0010, 0.0004, x) * (z > 0.2570) * (z < 0.2650); t = np.clip(x / 0.0100, 0, 1); lip = step(0.0011, 0.0004, np.abs(z - (0.2572 - 0.0040 * t ** 0.8))) * step(0.0092, 0.0055, x); mouth = np.maximum(up * 0.8, lip) * (y < -0.226) * head; c = c + (srgb("2c1a17") - c) * (mouth * 0.80)[:, None]
    # the whiskers' roots, and the dark that runs from the inner corner of the eye toward the nose
    dots = np.zeros(len(p))
    for r in range(3):
        for i in range(4): dots = np.maximum(dots, step(0.00085, 0.00035, np.hypot(x - 0.0060 - 0.0024 * i, z - 0.2632 + 0.0024 * r + 0.0004 * i)) * (y < -0.226))
    c = c + (srgb("54463a") - c) * (dots * 0.6)[:, None]
    a_, b_ = np.array([0.0068, 0.2775]), np.array([0.0046, 0.2715]); t = np.clip(((q - a_) @ (b_ - a_)) / ((b_ - a_) @ (b_ - a_)), 0, 1); tear = step(0.0024, 0.0006, np.linalg.norm(q - a_ - t[:, None] * (b_ - a_), axis=1)) * (1 - 0.75 * t) * (y < -0.215) * head; c = c + (srgb("17110e") - c) * (tear * 0.85)[:, None]
    gap = np.zeros(len(p))
    for cx, y0 in ((0.034, -0.133), (0.037, 0.124)):
        for g_ in (-0.0054, 0.0, 0.0054): gap = np.maximum(gap, step(0.0011, 0.0002, np.abs(x - cx - g_)) * step(y0, y0 - 0.005, y) * step(0.018, 0.012, z) * (y > y0 - 0.03))
    c = c * (1 - 0.62 * gap[:, None]); pads = (z < 0.004) * 1.0; c = c + (srgb("3a2a26") - c) * pads[:, None]
    hair = 0.0135 + 0.004 * step(0.17, 0.14, z) * trunk + 0.004 * bib + tail * (-0.0055 + 0.0075 * step(0.215, 0.275, y) + 0.0030 * noise(p, 42, 61) + 0.0022 * noise(p, 110, 62))
    face = 0.0030 + 0.0026 * step(-0.232, -0.215, y) + 0.0075 * step(-0.222, -0.196, y) * step(0.292, 0.272, z) * step(0.012, 0.026, x) + 0.0045 * step(0.2570, 0.2490, z) * step(-0.246, -0.226, y) + 0.0030 * step(-0.200, -0.180, y)          # short on the brow, a brush at the cheeks and under the jaw
    hair = hair - 0.0050 * step(-0.105, -0.135, y) * step(0.170, 0.205, z) * step(0.012, 0.030, x)
    throat = step(-0.150, -0.170, y) * step(0.180, 0.222, z); hair = hair + (0.0068 - hair) * throat          # else the roots of long hair lie bare below a short chin
    hair = hair * (1 - head) + head * face; hair = hair * (1 - leg) + leg * (0.0052 + 0.0045 * step(0.085, 0.140, z)); hair = np.minimum(hair, 0.0020 + 0.09 * np.maximum(z - 0.022, 0)) * lay(y > 0.19, 1.0, 1.0)
    paw = step(0.026, 0.016, z) * (y < 0.19); hair = np.maximum(hair, 0.0032 * paw); hair *= 1 - 0.7 * gap; hair *= (1 - 0.85 * mouth) * (1 - 0.6 * tear); hair *= (1 - rim) * (1 - nose) * (1 - 0.75 * inner) * (1 - pads); hair = hair + (np.minimum(hair, 0.0030) - hair) * step(0.300, 0.312, z)
    return np.clip(c, 0, 1), hair


def lie(p, n):
    """Which way the hair lies: from the nose back to the tail, down the sides and the legs."""
    d = np.zeros_like(p); d[:, 1] = 1; d[:, 2] = -0.35 - 0.5 * step(0.21, 0.16, p[:, 2]); low = step(0.135, 0.105, p[:, 2]) * (p[:, 1] < 0.186); d[:, 1] *= 1 - 0.8 * low; d[:, 2] -= low; d[p[:, 1] > 0.20, 2] = -0.6
    face = (p[:, 1] < -0.225) & (p[:, 2] < 0.27); d[face] = np.stack([np.sign(p[face, 0]) * 1.0, np.full(face.sum(), 0.5), np.full(face.sum(), -0.5)], 1); d[p[:, 2] > 0.300] = (0, 0.3, 1)
    d -= n * (d * n).sum(1)[:, None]; return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)


def axis(parts):
    """Grid lines, finer where they need to be: (from, to, step) ..."""
    o = [parts[0][0]]
    for a, b, s in parts: n = max(1, round((b - a) / s)); o += list(np.linspace(a, b, n + 1)[1:])
    return np.array(o)


def skin(fine=1.0):
    f = body(); h = 0.0011 * fine; g = 0.0028 * fine
    xs = axis([(-0.09, -0.052, g), (-0.052, 0.052, h * 1.15), (0.052, 0.09, g)]); ys = axis([(-0.262, -0.165, h), (-0.165, 0.39, g)]); zs = axis([(-0.004, 0.03, h * 1.3), (0.03, 0.236, g), (0.236, 0.355, h)])
    v, q = nets(f.grid(xs, ys, zs), xs, ys, zs)
    # the largest piece only
    root = np.arange(len(v))
    for _ in range(400):
        m = root[q].min(1); new = root.copy(); np.minimum.at(new, q.ravel(), np.repeat(m, 4))
        if (new == root).all(): break
        root = new[new]
    keep = root == np.bincount(root).argmax(); ids = np.cumsum(keep) - 1; q = ids[q[keep[q].all(1)]]; v = v[keep]
    return f, v, q


if __name__ == "__main__":
    import bpy, time
    a = sys.argv[sys.argv.index("--") + 1:]; t0 = time.time(); f, v, q = skin(); n = f.normal(v); c, hair = coat(v, n, "tabby"); o = f.open(v, n); print("CAT", len(v), "points", v.min(0).round(3), v.max(0).round(3), round(time.time() - t0, 1), "s")
    bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; sc = C.scene
    def show(name, v, q, c, rough=0.75):
        m = bpy.data.meshes.new(name); m.from_pydata(v.tolist(), [], q.tolist()); m.shade_smooth(); l = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); l.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
        ob = bpy.data.objects.new(name, m); sc.collection.objects.link(ob); k = bpy.data.materials.new(name); k.use_nodes = True; t = k.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; y = t.nodes.new("ShaderNodeVertexColor"); y.layer_name = "Col"; t.links.new(y.outputs[0], b.inputs["Base Color"]); m.materials.append(k); return ob
    show("cat", v, q, c * (0.35 + 0.65 * o[:, None]))
    for s in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=ER, location=E * (s, 1, 1)); e = C.object; p = np.array([x.co for x in e.data.vertices]); d = p / ER; g = np.array([s * 0.06, -1, 0.0]); g /= np.linalg.norm(g); r = np.degrees(np.arccos(np.clip(d @ g, -1, 1)))
        col = np.where(r[:, None] < 26, srgb("050505"), srgb("a9a13c")); P = p + E * (s, 1, 1); Q = np.array([list(x.vertices) + [x.vertices[0]] * 0 for x in e.data.polygons if len(x.vertices) == 4]); bpy.data.objects.remove(e); show("eye", P, Q, col, 0.05)
    bpy.ops.mesh.primitive_plane_add(size=6); fl = C.object; k = bpy.data.materials.new("floor"); k.use_nodes = True; k.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.08, 0.09, 1); fl.data.materials.append(k)
    for at, e, z, col in (((-0.9, -1.0, 1.1), 16, 0.5, (1, 0.86, 0.7)), ((1.1, -0.2, 0.7), 7, 0.6, (0.7, 0.82, 1)), ((0.2, 1.2, 0.9), 14, 0.4, (1, 1, 1))):
        l = bpy.data.lights.new("l", "AREA"); l.energy, l.size, l.color = e, z, col; ob = bpy.data.objects.new("l", l); sc.collection.objects.link(ob); ob.location = at; from mathutils import Vector; ob.rotation_euler = (Vector((0, 0, 0.18)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.055, 0.065, 1)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 900, 640
    P = C.preferences.addons["cycles"].preferences; P.compute_device_type = "METAL"; P.get_devices(); [setattr(d, "use", d.type == "METAL") for d in P.devices]; sc.cycles.device = "GPU"
    views = dict(side=((1.05, 0.05, 0.28), (0, 0.05, 0.165), 62), three=((0.55, -0.72, 0.36), (0, -0.02, 0.175), 62), face=((0.10, -0.62, 0.315), (0, -0.215, 0.283), 110), front=((0.0, -0.95, 0.24), (0, 0, 0.17), 75), back=((-0.6, 0.85, 0.42), (0, 0.05, 0.16), 62), profile=((0.45, -0.24, 0.29), (0, -0.205, 0.285), 110))
    for vname in a[2:] or views:
        at, to, lens = views[vname]; cam.location = at; cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; sc.render.filepath = a[1].replace(".png", f"_{vname}.png"); bpy.ops.render.render(write_still=True)
