"""Puts Sam together, thins him and paints his one picture. Blender -b --factory-startup -P things/_sam_build.py -- seat|stand|look ...
Reads build/things/sam/NAME.npz and art/sam_standin_parts.npz; writes art/sam_standin_NAME.png (+ -n, -r) and build/things/sam/NAME_low.npz. SIZE=2048. HIGH=out.png only looks at the fine version."""
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _sam_body as B  # noqa: E402
from _sam_body import RJ, V, cone, ease, join, ramp, solid, unit  # noqa: E402

ROOT = B.ROOT; OUT = ROOT / "build/things/sam"; Z = B.PARTS; SIZE = int(os.environ.get("SIZE", 2048)); C = bpy.context
# part: triangles kept, how much of the picture (1 = as big as it is)
BUDGET = dict(head=(3700, 2.1), handR=(820, 1.5), handL=(820, 1.5), jacket=(3900, 1.0), collar=(560, 1.35), jeans=(1500, 0.72), shirt=(330, 1.0), neck=(70, 0.5), bootL=(330, 0.6), bootR=(330, 0.6), eyeL=(72, 2.2), eyeR=(72, 2.2))


def noise(p, size, seed, n=12):
    r = np.random.default_rng(seed); o = np.zeros(len(p))
    for _ in range(n): o += np.sin(p @ (unit(r.normal(size=3)) * 2 * np.pi / size * r.uniform(0.6, 1.8)) + r.uniform(0, 7))
    return o / math.sqrt(n / 2) / 1.6


def tri_normals(P, F):
    n = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, -1]] - P[F[:, 1]]) if F.shape[1] == 4 else np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); o = np.zeros_like(P)
    for k in range(F.shape[1]): np.add.at(o, F[:, k], n)
    return unit(o)


def mesh(name, P, F, col=None, rough=None):
    d = bpy.data.meshes.new(name); d.vertices.add(len(P)); d.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); F = np.asarray(F); k = F.shape[1]
    d.loops.add(F.size); d.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); d.polygons.add(len(F)); d.polygons.foreach_set("loop_start", np.arange(len(F), dtype=np.int32) * k); d.update(calc_edges=True); d.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    if col is not None:
        for n, v in (("col", np.c_[col, np.ones(len(P))]), ("rgh", np.repeat(np.asarray(rough)[:, None], 4, 1))): a = d.color_attributes.new(n, "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", v.astype(np.float32).ravel())
    o = bpy.data.objects.new(name, d); C.scene.collection.objects.link(o); return o


def get(o, mods=True):
    e = o.evaluated_get(C.evaluated_depsgraph_get()).data if mods else o.data; P = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", P); n = np.empty(len(e.polygons), np.int32); e.polygons.foreach_get("loop_total", n); L = np.empty(len(e.loops), np.int32); e.loops.foreach_get("vertex_index", L)
    return P.reshape(-1, 3).astype(float), L.reshape(-1, n[0]) if len(set(n.tolist())) == 1 else L


def finer(P, F, levels=2):
    o = mesh("tmp", P, F); m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = levels; m.boundary_smooth = "PRESERVE_CORNERS"; r = get(o); bpy.data.objects.remove(o); return r


def relax(P, F, n=2, k=0.5):
    e = np.concatenate([F[:, [i, (i + 1) % F.shape[1]]] for i in range(F.shape[1])]); e = np.unique(np.sort(e, 1), axis=0); deg = np.bincount(e.ravel(), minlength=len(P))[:, None]
    for _ in range(n): s = np.zeros_like(P); np.add.at(s, e[:, 0], P[e[:, 1]]); np.add.at(s, e[:, 1], P[e[:, 0]]); P = P + k * (s / np.maximum(deg, 1) - P)
    return P


line = lambda d, w: np.exp(-(d / w) ** 2)                # a stitched groove
step = lambda d, w=0.0012: ramp(d, -w, w)                 # a folded edge


# ---------------------------------------------------------------- what each piece is
def jacket_look(q, P):
    """q: where a point was when the coat was cut. Height, colour, roughness."""
    x, y, z = q.T; ax = np.abs(x); sl = np.stack([(q - RJ["shoulder" + n]) @ unit(RJ["elbow" + n] - RJ["shoulder" + n]) for n in "LR"], 1); s = np.where(x > 0, sl[:, 0], sl[:, 1]); end = B.UP + B.FORE - s; sleeve = (ax > 0.17) & (s > 0.02); fr = (y < -0.02) & ~sleeve
    h = np.zeros(len(q)); seam = np.zeros(len(q))
    def cut(d, w=0.0011, deep=0.0007, where=True): nonlocal h, seam; g = line(d, w) * where; h -= deep * g; seam = np.maximum(seam, g)
    pl = fr * ramp(z, 1.245, 1.225); h += 0.0024 * pl * step(0.021 - x) * step(x + 0.021); cut(x + 0.013, where=pl); cut(x - 0.013, where=pl)                     # the placket, left over right
    lap = fr * line(x - 0.0225, 0.0018) * ramp(z, 1.25, 1.22); h -= 0.0016 * lap
    op = np.interp(z, [1.20, 1.23, 1.42, 1.60], [0, 0.007, 0.056, 0.075]); cut(ax - op - 0.012, where=fr * (z > 1.235))
    for sgn in (1, -1):                                                                                      # breast pockets with flaps
        u = sgn * x - 0.104; f = fr * step(0.052 - np.abs(u)); fl = f * step(z - 1.318 + 0.012 * (1 - np.abs(u) / 0.052)) * step(1.362 - z); h += 0.0024 * fl; cut(np.maximum(np.abs(u) - 0.047, np.abs(z - 1.34) - 0.018), where=fl)
        pk = f * step(z - 1.205) * step(1.326 - z); h += 0.0010 * pk * (1 - fl); cut(np.abs(u) - 0.048, where=pk); cut(z - 1.209, where=pk)
        t = np.clip(((sgn * x - 0.125) * 0.045 + (z - 1.075) * -0.135) / (0.045**2 + 0.135**2), 0, 1); dd = np.hypot(sgn * x - 0.125 - 0.045 * t, z - 1.075 + 0.135 * t); h += 0.0018 * fr * step(0.0105 - dd); cut(dd - 0.0075, where=fr)   # hand pockets
    cut(z - 1.395 - 0.02 * ramp(ax, 0.05, 0.2), where=~sleeve * (y > 0.02)); cut(y - 0.006, 0.0014, where=~sleeve * (ax > 0.09)); cut(s + 0.018 - 0.02 * np.abs(y) / 0.08, 0.0016, 0.0011, where=(ax > 0.16) * (z > 1.27))
    cut(y - 0.02, where=sleeve * (z < RJ["elbowL"][2] + 0.25 - 0 * z) * 0.8)
    band = step(0.052 - end) * sleeve; h += 0.0018 * band; cut(end - 0.047, where=sleeve); cut(end - 0.006, where=sleeve); hem = z - 0.868 - 0.012 * np.cos(x * 9); cut(hem - 0.026, where=~sleeve); cut(hem - 0.004, where=~sleeve)
    pucker = np.sin(z * 900 + 3 * np.sin(x * 160)) * line(np.abs(x) - 0.017, 0.007) * fr * (z < 1.23) + np.sin((x + y) * 950) * (line(hem - 0.026, 0.008) * ~sleeve + line(end - 0.047, 0.007) * sleeve); h += 0.00025 * pucker
    h += 0.00016 * noise(q, 0.0042, 5) + 0.0006 * noise(q, 0.021, 6)
    soak = np.clip(0.62 + 0.5 * ramp(z, 1.28, 1.46) + 0.22 * noise(q, 0.11, 8) + 0.12 * noise(q, 0.03, 9) - 0.25 * (y > 0.03) * ramp(z, 1.3, 1.1), 0, 1); c = np.array([0.0250, 0.0350, 0.0720]) * (1.05 - 0.62 * soak)[:, None] * (1 + 0.10 * noise(q, 0.012, 10))[:, None]; c = c * (1 + 0.35 * line(np.abs(h - 0.0022), 0.0006) * 0 - 0.45 * seam)[:, None]
    return h, c, np.clip(0.80 - 0.32 * soak + 0.05 * noise(q, 0.007, 12) + 0.06 * seam, 0.36, 0.9)


def jeans_look(q, P):
    x, y, z = q.T; ax = np.abs(x); h = np.zeros(len(q)); cx = 0.09 + (0.943 - z) * 0.07
    g = line(np.where(ax > cx, y - 0.004, 9), 0.0016) * (z < 1.0); gi = line(np.where(ax < cx, y - 0.004, 9), 0.0016) * (z < 0.86); h -= 0.0009 * np.maximum(g, gi); st = line(np.where(ax > cx, y + 0.004, 9), 0.0010); hem = line(z - 0.080, 0.0011); fly = line(np.where(y < 0, x + 0.018, 9), 0.0012) * (z > 0.86); h -= 0.0005 * np.maximum(hem, fly)
    pock = line(np.hypot((ax - 0.175) / 1.0, (z - 1.045) / 1.15) - 0.085, 0.0015) * (y < 0) * (z > 0.94); h -= 0.0008 * pock; h += 0.00016 * noise(q, 0.0036, 15) + 0.0006 * noise(q, 0.02, 16)
    soak = np.clip(0.70 + 0.22 * noise(q, 0.12, 18) + 0.3 * ramp(z, 0.35, 0.10), 0, 1); worn = 0.35 * line(z - 0.52, 0.10) * (y < 0.0) + 0.25 * line(z - 0.80, 0.10) * (y < 0); c = np.array([0.026, 0.033, 0.055]) * (1.05 - 0.60 * soak + worn)[:, None] * (1 + 0.12 * noise(q, 0.008, 19))[:, None]
    t = np.maximum(st, hem)[:, None] * 0.35; c = c * (1 - t) + t * np.array([0.10, 0.055, 0.022]); return h, c, np.clip(0.84 - 0.30 * soak + 0.05 * noise(q, 0.006, 20), 0.40, 0.9)


def shirt_look(q, P):
    n = q - RJ["neck"]; ring = n[:, 2] - 0.006 - 0.42 * (n[:, 1] + 0.01); h = 0.0022 * step(ring + 0.017) - 0.0006 * line(ring + 0.0175, 0.0012); rib = np.sin(np.arctan2(n[:, 0], -n[:, 1]) * 150) * ramp(ring, -0.017, -0.014); h += 0.00022 * rib
    h += 0.0022 * noise(q * [1.5, 1, 0.45], 0.045, 24) * ramp(ring, -0.018, -0.07) + 0.00010 * noise(q, 0.004, 25); wet = np.clip(0.55 + 0.5 * noise(q, 0.07, 26), 0, 1) * ramp(ring, -0.01, -0.03)
    c = np.array([0.50, 0.50, 0.50]) * (1 - 0.30 * wet)[:, None]; c = c * (1 - 0.30 * wet[:, None]) + 0.30 * wet[:, None] * np.array([0.20, 0.11, 0.075]); return h, c, np.clip(0.72 - 0.34 * wet, 0.3, 0.8)


def boot():
    """One work boot at the ankle, toes toward -y."""
    def f(p):
        d = cone(p, V(0, 0.012, 0.06), V(0, 0.004, -0.045), 0.043, 0.042); d = join(d, cone(p, V(0, 0.022, -0.050), V(0.002, -0.075, -0.060), 0.038, 0.034), 0.03); d = join(d, B.egg(p, (0.004, -0.108, -0.060), (0.047, 0.062, 0.034)), 0.02)
        d = np.maximum(d, -(p[..., 2] + 0.080)); w = np.interp(p[..., 1], [-0.17, -0.14, -0.10, -0.03, 0.03, 0.068], [0.02, 0.040, 0.050, 0.041, 0.039, 0.030]); sole = np.maximum(np.maximum(np.abs(p[..., 0] - 0.003) - w, np.abs(p[..., 2] + 0.086) - 0.011), np.maximum(-0.174 - p[..., 1], p[..., 1] - 0.070)); return np.minimum(np.maximum(d, p[..., 2] - 0.05), sole)
    P, T, N = solid(f, V(-0.07, -0.19, -0.105), V(0.07, 0.085, 0.07), 0.0035); s = P[:, 2] < -0.0765; h = 0.0004 * noise(P, 0.012, 30); lace = np.zeros(len(P))
    for k in range(5): lace = np.maximum(lace, line(P[:, 2] + 0.035 - k * 0.017 - 0.5 * P[:, 0] ** 2 / 0.05 * (1 if k % 2 else -1), 0.0028) * (P[:, 1] < -0.02) * (np.abs(P[:, 0]) < 0.022))
    h += 0.0022 * lace; c = np.where(s[:, None], np.array([0.012, 0.011, 0.010]), np.array([0.040, 0.021, 0.011])) * (1 + 0.2 * noise(P, 0.03, 31))[:, None]; c = c * (1 - 0.6 * lace[:, None]); return P + N * h[:, None], T, c, np.where(s, 0.5, 0.30)


def collar(J, R, coat):
    """A shirt collar in stiff wet cotton: stand, roll and fall, two layers thick, resting on the coat."""
    K, M = J["neck"], R["chest"]; nu, nv = 121, 27; a = np.linspace(-1, 1, nu); s = np.linspace(0, 1, nv); G = np.zeros((nu, nv, 3))
    for i, u in enumerate(a):
        t = abs(u); th = u * math.radians(148); d = np.array([math.sin(th), math.cos(th)]); r = 0.077 - 0.004 * t; low = 0.006 - 0.050 * t**2.4 ; fall = 0.052 + 0.030 * ramp(t, 0.72, 1.0); stand = 0.040 - 0.016 * t**3
        for j, v in enumerate(s):
            if v < 0.36: k = v / 0.36; rr, zz = r + 0.003 * k, low + stand * k
            elif v < 0.50: k = (v - 0.36) / 0.14 * math.pi; rr, zz = r + 0.003 + 0.0055 * (1 - math.cos(k)), low + stand + 0.0065 * math.sin(k)
            else: k = (v - 0.50) / 0.50; rr, zz = r + 0.014 + fall * k * (0.62 + 0.15 * t), low + stand - fall * k * (0.80 - 0.10 * t)
            fwd = 0.022 * ramp(t, 0.6, 1) * max(0, (v - 0.5) * 2) ; p = np.array([d[0] * rr * 1.0 , d[1] * rr * 1.04 - 0.012 - fwd * 0.6, zz]); G[i, j] = p
    G[:, :, 2] += 0.0025 * np.sin(a * 9 + 1)[:, None] * s[None] ** 2 + 0.002 * np.sin(a * 23)[:, None] * s[None] ** 3
    P = K + G.reshape(-1, 3) @ M.T; F = np.array([[i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1] for i in range(nu - 1) for j in range(nv - 1)]); tree = BVHTree.FromPolygons(coat[0].tolist(), coat[1].tolist()); vv = np.tile(s, nu)
    for it in range(6):
        for i in np.where(vv > 0.42)[0]:
            q, n, _, dist = tree.find_nearest(Vector(P[i]), 0.06)
            if q is not None and (sd := (Vector(P[i]) - q).dot(n)) < 0.0055: P[i] += np.array(n) * (0.0055 - sd)
        if it < 5: P = relax(P, F, 1, 0.35)
    N = tri_normals(P, F); aa = np.repeat(a, nv); edge = np.minimum((1 - vv) * 0.085, (1 - np.abs(aa)) * 0.21); g = line(edge - 0.0055, 0.0011) * (vv > 0.5); q = np.stack([aa * 0.2, vv * 0.13, 0 * aa], 1)
    h = 0.0012 - 0.0006 * g + 0.00015 * noise(q, 0.0042, 40) + 0.0008 * noise(q, 0.03, 41); top, bot = P + N * h[:, None], P - N * 0.0012; n = len(P); rim = [i * nv + nv - 1 for i in range(nu)]; rim = [j for j in range(nv)][:0] + [k for k in range(nv)] + rim[1:] + [(nu - 1) * nv + j for j in range(nv - 2, -1, -1)]
    F2 = np.vstack([F, F[:, ::-1] + n, [[rim[i], rim[i] + n, rim[i + 1] + n, rim[i + 1]] for i in range(len(rim) - 1)]]); soak = np.clip(0.85 + 0.2 * noise(q, 0.05, 42), 0, 1); c = np.array([0.0250, 0.0350, 0.0720]) * ((1.05 - 0.62 * soak) * (1 - 0.45 * g))[:, None]
    return np.vstack([top, bot]), F2, np.vstack([c, c]), np.tile(np.clip(0.80 - 0.32 * soak, 0.36, 0.9), 2)


def ball(at, r, look, R, n=40):
    """An eye: white, iris, pupil, with a clear bulge over the iris."""
    th, ph = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, n * 2, endpoint=False), indexing="ij"); d = np.stack([np.sin(th) * np.cos(ph), -np.cos(th), np.sin(th) * np.sin(ph)], -1).reshape(-1, 3); a = np.degrees(th.ravel())
    F = np.array([[i * 2 * n + j, i * 2 * n + (j + 1) % (2 * n), (i + 1) * 2 * n + (j + 1) % (2 * n), (i + 1) * 2 * n + j] for i in range(n - 1) for j in range(2 * n)]); d = d @ look.T; P = at + (d * (r * (1 + 0.055 * line(a, 24)))[:, None]) @ R.T
    c = np.where((a < 11)[:, None], [0.002, 0.002, 0.002], np.where((a < 28)[:, None], [0.026, 0.012, 0.006], [0.22, 0.185, 0.165])) * (1 - 0.5 * line(a - 28, 3))[:, None]; return P, F, c, np.full(len(P), 0.12)


def under(P, coat, gap=0.006):
    """The shirt stays inside the coat wherever the coat covers it."""
    tr = BVHTree.FromPolygons(coat[0].tolist(), coat[1].tolist()); P = P.copy()
    for i in range(len(P)):
        q, n, _, d = tr.find_nearest(Vector(P[i]), 0.05)
        if q is not None and (v := Vector(P[i]) - q).length > 1e-6 and abs(v.normalized().dot(n)) > 0.75 and v.dot(n) > -gap: P[i] -= np.array(n) * (v.dot(n) + gap)
    return P


def figure(pose):
    """Everything fine, by name: points, faces, colour, roughness, and the coarse shape it is thinned from."""
    J, R, more = B.place(pose); D = np.load(OUT / f"{pose}.npz"); o = {}
    for n, look in (("jeans", jeans_look), ("jacket", jacket_look), ("shirt", shirt_look)):
        P, T, q = D[n + "_P"], D[n + "_T"], D[n + "_0"]; P = relax(P, T, 4, 0.5)
        if n == 'shirt': P = under(P, o['jacket'][4])
        Pf, Ff = finer(P, T); qf, _ = finer(q, T); h, c, r = look(qf, Pf); o[n] = (Pf + tri_normals(Pf, Ff) * h[:, None], Ff, c, r, (P, T), (q, T))
    P, F, c, r = collar(J, R, (D["jacket_P"], D["jacket_T"])); o["collar"] = (P, F, c, r, (P, F), None)
    # the head; its neck narrows as it goes down inside the collar, so that it can turn there
    def seat_head(v): v = v.astype(float).copy(); k = 1 - 0.26 * ramp(-v[:, 2], 0.118, 0.165); v[:, 0] *= k; v[:, 1] = 0.092 + (v[:, 1] - 0.092) * k; return v
    keep = Z["head_V"][:, 2] > -0.170; F = Z["head_F"]; F = F[keep[F].all(1)]; i, j = np.unique(F, return_inverse=True); F = j.reshape(-1, 4); hv, hs = seat_head(Z["head_V"][i]), seat_head(Z["head_S"][i]); o["head"] = (B.on_head(J, R, hv), F, Z["head_C"][i], Z["head_R"][i], (B.on_head(J, R, hs), F), (hs, F))
    down = B.rx(9 if pose == "seat" else 4)
    for n, s in (("L", 1), ("R", -1)): P, F, c, r = ball(B.on_head(J, R, V(s * 0.0318, 0.0128, 0)), 0.0119, down, R["head"]); o["eye" + n] = (P, F, c, r, (P, F), None)
    # hands
    for n in "RL":
        kind, H, w = more["hands"][n]; v, nl = Z[f"hand_{kind}_V"].astype(float), Z[f"hand_{kind}_N"].astype(float); F, Fn, c = Z["hand_F"], Z["nail_F"], Z["hand_C"].astype(float)
        keep = v[:, 2] > -0.055; F = F[keep[F].all(1)]; i, j = np.unique(F, return_inverse=True); v, c, F = v[i], c[i], j.reshape(-1, 4)
        if n == "L": v, nl, F, Fn = v * [1, 1, 1], nl * [1, 1, 1], F[:, ::-1], Fn[:, ::-1]
        P = np.vstack([v, nl]) @ H.T + w; Fa = np.vstack([F, Fn + len(v)]); ca = np.vstack([c, np.tile([0.26, 0.145, 0.105], (len(nl), 1))]); o["hand" + n] = (P, Fa, ca, np.r_[np.full(len(v), 0.40) + 0.05 * noise(v, 0.01, 50), np.full(len(nl), 0.22)], (P[:len(v)], F), None)
    # the neck that stays put, and the boots
    def nk(p): return cone(p, J["neck"] - R["chest"] @ V(0, 0, 0.07), J["neck"] + (J["skull"] - J["neck"]) * 0.25, 0.052, 0.040)
    P, T, N = solid(nk, J["neck"] - 0.16, J["neck"] + 0.14, 0.006); o["neck"] = (P, T, np.tile([0.10, 0.046, 0.026], (len(P), 1)), np.full(len(P), 0.42), (P, T), None)
    bp, bt, bc, br = boot()
    for n, s in (("L", 1), ("R", -1)): P = (bp * [s, 1, 1]) @ R["foot" + n].T + J["ankle" + n]; o["boot" + n] = (P, bt if s > 0 else bt[:, ::-1], bc, br, (P, bt if s > 0 else bt[:, ::-1]), None)
    return J, R, more, o


# ---------------------------------------------------------------- pictures of the fine version, to judge the shape
def shade(o, col="col", rgh="rgh"):
    m = bpy.data.materials.get("Fine") or bpy.data.materials.new("Fine"); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]
    if len(t.nodes) < 3:
        for a, k in (("col", "Base Color"), ("rgh", "Roughness")): v = t.nodes.new("ShaderNodeVertexColor"); v.layer_name = a; t.links.new(v.outputs[0], b.inputs[k])
    o.data.materials.append(m)


def cycles(samples):
    S = C.scene; S.render.engine = "CYCLES"; p = C.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
    for d in p.devices: d.use = d.type == "METAL"
    S.cycles.device, S.cycles.samples = "GPU", samples


def studio(J, out, seat):
    S = C.scene; cycles(40); S.cycles.use_denoising = True; w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.08, 1); mid = J["chest"] if seat else V(0, 0, 0.95)
    for p, e, s, c in (((-1.6, -1.8, 2.6), 60, 0.5, (1, 0.8, 0.6)), ((2.2, -0.8, 1.6), 35, 1.0, (0.7, 0.85, 1)), ((0.5, 2.2, 2.4), 60, 0.6, (1, 0.7, 0.4))): l = bpy.data.lights.new("l", "AREA"); l.energy, l.size, l.color = e, s, c; o = bpy.data.objects.new("l", l); o.location = Vector(p) + Vector((mid[0], mid[1], 0)); o.rotation_euler = (Vector(mid) - o.location).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
    c = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", c); S.collection.objects.link(cam); S.camera = cam; S.view_settings.exposure = 0.6; far = 2.6 if seat else 4.6; c.lens = 62; S.render.resolution_x, S.render.resolution_y = (760, 900) if seat else (560, 1000)
    for k, a in enumerate((-20, 35, 100, 200)):
        r = math.radians(a); aim = Vector((mid[0], mid[1] - (0.12 if seat else 0), 0.76 if seat else 0.92)); cam.location = aim + Vector((math.sin(r) * far, -math.cos(r) * far, 0.35)); cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = f"{out[:-4]}_{k}.png"; bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- thinned, unfolded, painted
def thin(name, P, F, n):
    o = mesh(name, P, F); t = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if t > n: m = o.modifiers.new("d", "DECIMATE"); m.ratio = n / t; m.use_collapse_triangulate = True
    d = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d; return o


def charts(name, q):
    """Which chart each triangle belongs to, from where its middle was before it was worn."""
    c = q.mean(1); n = unit(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])); x, y, z = c.T
    if name == "jacket": sl = np.abs(x) > 0.215 - 0.05 * ramp(z, 1.35, 1.2); return np.where(sl, 2 + 2 * (x > 0) + (n[:, 1] > 0.0), y > 0.004).astype(int)
    if name == "jeans": return (2 * (x > 0) + (y > 0.004)).astype(int)
    if name == "shirt": return (y > 0.0).astype(int)
    return np.zeros(len(q), int)


def build(pose):
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); globals()["C"] = bpy.context; J, R, more, O = figure(pose); print("fine", {k: len(v[1]) for k, v in O.items()}, round(time.time() - t0), "s", flush=True)
    if os.environ.get("HIGH"):
        for k, v in O.items(): shade(mesh(k, *v[:4]))
        studio(J, os.environ["HIGH"], pose == "seat"); return
    lows = {}
    for k, v in O.items():
        P, F = v[4]; F = np.asarray(F); lows[k] = thin("low " + k, P, F, BUDGET[k][0])
        if v[5] is not None and k != "head":                  # chart by where it was when cut
            tr = BVHTree.FromPolygons(P.tolist(), F.tolist()); d = lows[k].data; q0 = v[5][0]; mid = np.array([p.center for p in d.polygons]); vs = np.array([tr.find_nearest(Vector(x.co))[2] for x in d.vertices]); at = q0[F[vs]].mean(1); tri = np.array([p.vertices[:3] for p in d.polygons]); ch = charts(k, at[tri])
        elif k == "head": tri = np.array([p.vertices[:3] for p in lows[k].data.polygons]); inv = (np.array([x.co for x in lows[k].data.vertices]) - J["skull"]) @ R["head"] + B.HEAD0; ch = ("head", inv)
        else: ch = None
        e = lows[k].data; keys = {tuple(sorted(x.vertices)): x.index for x in e.edges}; seam = np.zeros(len(e.edges), bool)
        if isinstance(ch, tuple):                              # one skin, opened down the back; the ears apart
            c = ch[1][tri].mean(1); ear = (((c[:, 1] - 0.099) / 0.027) ** 2 + ((c[:, 2] + 0.002) / 0.040) ** 2 < 1) & (np.abs(c[:, 0]) > 0.072); ch = np.where(ear, 2 + (c[:, 0] > 0), 0); back = (c[:, 0] > 0) & ((c[:, 1] > 0.09) | (c[:, 2] > 0.085)); ch = np.where((ch == 0) & back, 1, ch); half = True
        else: half = False
        if ch is not None:
            by = {}
            for p in e.polygons:
                for x in p.edge_keys: by.setdefault(x, []).append(p.index)
            for x, f in by.items():
                if len(f) == 2 and ch[f[0]] != ch[f[1]]:
                    seam[keys[tuple(sorted(x))]] = True
            e.edges.foreach_set("use_seam", seam)
        lows[k]["chart"] = 1 if ch is not None else 0
    # unfold each, then lay them all out on one sheet
    bpy.ops.object.select_all(action="DESELECT")
    for k, o in lows.items():
        o.data.uv_layers.new(name="Tile"); o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool)); C.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        if o["chart"]: bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.002)
        else: bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=0.002)
        bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False)
    for o in lows.values(): o.select_set(True)
    C.view_layer.objects.active = lows["head"]; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    for k, o in lows.items(): u = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers["Tile"].data.foreach_get("uv", u); o.data.uv_layers["Tile"].data.foreach_set("uv", u * BUDGET[k][1])
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin=0.0035, margin_method="FRACTION"); bpy.ops.object.mode_set(mode="OBJECT")
    used = 0.0
    for k, o in lows.items():
        u = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers["Tile"].data.foreach_get("uv", u); w = u.reshape(-1, 3, 2); used += np.abs(np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0])).sum() / 2
    print("low", {k: len(o.data.polygons) for k, o in lows.items()}, sum(len(o.data.polygons) for o in lows.values()), "sheet used", round(float(used), 2), flush=True)
    cycles(4); S = C.scene; S.render.bake.margin = 5; S.render.bake.margin_type = "EXTEND"; S.render.bake.use_clear = False; bk = S.render.bake; bk.use_selected_to_active = True
    img = {k: bpy.data.images.new(k, SIZE, SIZE, float_buffer=True, alpha=False) for k in ("col", "nrm", "rgh")}
    for k, i in img.items(): i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(np.tile(np.array(dict(col=(0.02, 0.02, 0.02, 1), nrm=(0.5, 0.5, 1, 1), rgh=(0.5, 0.5, 0.5, 1))[k], np.float32), SIZE * SIZE))
    lm = bpy.data.materials.new("Low"); lm.use_nodes = True; tx = lm.node_tree.nodes.new("ShaderNodeTexImage"); lm.node_tree.nodes.active = tx
    hm = {}
    for a in ("col", "rgh"): m = bpy.data.materials.new("E" + a); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); v, e, u = t.nodes.new("ShaderNodeVertexColor"), t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial"); v.layer_name = a; t.links.new(v.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], u.inputs[0]); hm[a] = m
    for o in lows.values(): o.data.materials.clear(); o.data.materials.append(lm); o.hide_render = True
    oven = None
    while oven is None:                                        # one of the machine's four turns at the light oven, as in tools/turn.sh
        for i in range(1, 5):
            try: os.mkdir(ROOT / f"build/.bake-{i}"); oven = ROOT / f"build/.bake-{i}"; break
            except FileExistsError: pass
        else: time.sleep(0.5)
    try:
        for k, v in O.items():
            hi = mesh("hi " + k, *v[:4]); hi.data.materials.append(hm["col"]); lo = lows[k]; lo.hide_render = False; bpy.ops.object.select_all(action="DESELECT"); hi.select_set(True); lo.select_set(True); C.view_layer.objects.active = lo; bk.cage_extrusion, bk.max_ray_distance = (0.010, 0.022) if k in ("head", "jacket", "jeans") else (0.006, 0.014)
            for a, kind in (("col", "EMIT"), ("rgh", "EMIT"), ("nrm", "NORMAL")): tx.image = img[a]; hi.data.materials[0] = hm.get(a, hm["col"]); bpy.ops.object.bake(type=kind, use_clear=False, margin=5, use_selected_to_active=True, cage_extrusion=bk.cage_extrusion, max_ray_distance=bk.max_ray_distance)
            bpy.data.objects.remove(hi); lo.hide_render = True
    finally: os.rmdir(oven)
    A = {}
    for k, i in img.items(): b = np.empty(SIZE * SIZE * 4, np.float32); i.pixels.foreach_get(b); A[k] = b.reshape(SIZE, SIZE, 4)
    A["col"][..., :3] = np.where(A["col"][..., :3] <= 0.0031308, A["col"][..., :3] * 12.92, 1.055 * np.clip(A["col"][..., :3], 0.0031308, 1) ** (1 / 2.4) - 0.055)
    for k, tag in (("col", ""), ("nrm", "-n"), ("rgh", "-r")):
        A[k][..., 3] = 1; i = bpy.data.images.new("o" + k, SIZE, SIZE, alpha=False); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(A[k].ravel()); i.filepath_raw, i.file_format = str(ROOT / f"art/sam_standin_{pose}{tag}.png"), "PNG"; i.save()
    keep = {}
    for k, o in lows.items(): P, F = get(o, False); u = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers["Tile"].data.foreach_get("uv", u); keep[k + "_P"], keep[k + "_F"], keep[k + "_U"] = P, F, u.reshape(-1, 2)
    # where the snaps go: down the placket, and one on each cuff and pocket
    D = np.load(OUT / f"{pose}.npz"); q, P, T = D["jacket_0"], D["jacket_P"], D["jacket_T"]; N = tri_normals(P, T); sn = []
    for g in [(0, -0.2, z) for z in (1.205, 1.130, 1.055, 0.980, 0.905)] + [(s * 0.104, -0.2, 1.331) for s in (1, -1)]: i = np.argmin(((q - g) ** 2 * [1, 0.02, 1]).sum(1) + 9 * (q[:, 1] > 0)); sn.append(np.r_[P[i] + N[i] * 0.0042, N[i]])
    for n in "LR": d = unit(RJ["wrist" + n] - RJ["elbow" + n]); g = RJ["wrist" + n] - d * 0.026 + V(0, 0.04, 0); i = np.argmin(((q - g) ** 2).sum(1)); sn.append(np.r_[P[i] + N[i] * 0.0036, N[i]])
    keep["snaps"] = np.array(sn); np.savez(OUT / f"{pose}_low.npz", **keep); print("BUILT", pose, round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    for p in sys.argv[sys.argv.index("--") + 1:]: build(p)
