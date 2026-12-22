"""People hurrying through the rain, seen from 3 to 50 m. Bodies, clothes and the walk are all made here.

  python3 things/walkers.py                 builds build/things/walkers/walkers.npz and walkers.json (needs only numpy and clang; ONLY=0,3 for some)
  SHOT=sheet Blender -b --factory-startup -P things/walkers.py      looks at what was saved: see look() at the end

A figure is a skeleton that walks by hand-set curves (feet planted by construction), cloth laid over it as a pattern of
points and let fall (things/walkers_cloth.c), and small hard things carried along. The clothes are then thinned to few triangles
with every frame weighed at once, so the folds that matter stay. Faces -Y, metres, origin on the ground."""
import ctypes
import hashlib
import heapq
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/things/walkers"
W, S = 24, 24                                      # frames of walk, frames of waiting
F = W + S
f32 = np.float32


# ---------------------------------------------------------------- small mathematics
def rx(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])     # + leans forward (toward -y)
def ry(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def V(*a): return np.array(a, float)
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def ramp(x, a, b): return ease((np.asarray(x, float) - a) / (b - a))
def mix(a, b, t): return a + (b - a) * t


def frame_of(z, y):
    """A frame whose z is z and whose y is as near y as can be."""
    z = unit(np.asarray(z, float)); x = unit(np.cross(y, z)); return np.stack([x, np.cross(z, x), z], 1)


def noise(p, scale, seed=0, octaves=3):
    """Smooth noise about 0, roughly -1..1."""
    p = np.asarray(p, float) * scale
    out, amp = np.zeros(p.shape[:-1]), 1.0
    for o in range(octaves):
        q = p * 2 ** o + 17.3 * (seed + 1) + 5.1 * o
        i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f)
        def h(a, b, c):
            n = (i[..., 0] + a) * 374761393 + (i[..., 1] + b) * 668265263 + (i[..., 2] + c) * 2147483647 + seed * 1274126177
            n = (n ^ (n >> 13)) * 1274126177; return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1
        r = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    r = r + h(a, b, c) * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
        out += r * amp; amp *= 0.5
    return out


def normals(P, T):
    """Per point, for one or many frames."""
    n = np.cross(P[..., T[:, 1], :] - P[..., T[:, 0], :], P[..., T[:, 2], :] - P[..., T[:, 0], :])
    out = np.zeros(P.shape)
    for k in range(3):
        if P.ndim == 2:
            np.add.at(out, T[:, k], n)
        else:
            np.add.at(out, (slice(None), T[:, k]), n)
    return unit(out)


def lib_():
    so = OUT / "cloth.dylib"; src = Path(__file__).with_name("walkers_cloth.c")
    if not so.exists() or so.stat().st_mtime < src.stat().st_mtime:
        OUT.mkdir(parents=True, exist_ok=True)
        tmp = OUT / f"cloth{os.getpid()}.dylib"
        subprocess.run(["clang", "-O3", "-ffast-math", "-shared", "-o", str(tmp), str(src)], check=True); tmp.replace(so)
    return ctypes.CDLL(str(so))


def ptr(a): return a.ctypes.data_as(ctypes.c_void_p)


# ---------------------------------------------------------------- the skeleton and how it walks
HA, HB, BALL, TOE = 0.098, 0.055, 0.125, 0.068       # ankle above the sole; heel, ball and toe tip along the shoe


def foot(p, stride, k):
    """One foot through a cycle: ankle forward and up from the point under the hip, foot pitch (+ toe up), toe bend. p = 0 is the heel landing."""
    p = p % 1.0
    a0 = 0.248 * stride; ha, hb, ball, toe = HA * k, HB * k, BALL * k, TOE * k

    def ground(p):
        x = a0 - stride * p
        if p < 0.075:
            d = 21 * (1 - ease(p / 0.075)); a = math.radians(d); c, s = math.cos(a), math.sin(a)
            return x - hb + hb * c - ha * s, hb * s + ha * c, d, 0.0
        if p < 0.32:
            return x, ha, 0.0, 0.0
        u = (p - 0.32) / 0.28; d = 70 * (u * u * (1.5 - 0.5 * u)); tau = 38 * ease((p - 0.51) / 0.11) if p > 0.51 else 0.0
        a, b = math.radians(d), math.radians(tau); tip = x + ball + toe
        bx, bz = tip - toe * math.cos(b), toe * math.sin(b); c, s = math.cos(a), math.sin(a)
        return bx - ball * c + ha * s, bz + ball * s + ha * c, -d, d - tau
    if p <= 0.60:
        return ground(p)
    e = 1e-3
    a, a_, b = np.array(ground(0.60)), np.array(ground(0.60 - e)), np.array(ground(0.0))
    da = (a - a_) / e; db = np.array([-0.12 * stride, -0.28 * k, 10, 0])
    u = (p - 0.60) / 0.40
    # through keys: position by one long curve, height and pitch by three
    h = lambda y0, y1, m0, m1, t, w: ((2 * t**3 - 3 * t**2 + 1) * y0 + (t**3 - 2 * t**2 + t) * m0 * w + (-2 * t**3 + 3 * t**2) * y1 + (t**3 - t**2) * m1 * w)
    x = h(a[0], b[0], da[0] * 0.85, db[0], u, 0.40)
    def keys(ks):
        for (p0, y0, m0), (p1, y1, m1) in zip(ks, ks[1:]):
            if p <= p1:
                return h(y0, y1, m0, m1, (p - p0) / (p1 - p0), p1 - p0)
    z = keys([(0.60, a[1], da[1] * 0.7), (0.69, 0.232 * k, 0.0), (0.84, 0.151 * k, -0.46 * k), (1.0, b[1], -0.05 * k)])
    d = keys([(0.60, a[2], da[2] * 0.5), (0.68, -64, 150), (0.83, -4, 330), (0.94, 20, 60), (1.0, b[2], 0)])
    return x, z, d, a[3] * (1 - ease(u / 0.35))


REST = dict(rest=True)


def ik(a, b, l1, l2, pole):
    d = b - a; L = np.linalg.norm(d); m = min(L, (l1 + l2) * 0.9985); u = d / (L + 1e-9)
    if L > m:
        b = a + u * m
    x = (l1 * l1 - l2 * l2 + m * m) / (2 * m); h = math.sqrt(max(l1 * l1 - x * x, 0))
    q = unit(pole - u * (pole @ u)); return a + u * x + q * h, b


def pose(fig, kind, t):
    """Joints (metres) and frames at phase t. kind: walk, stand, rest."""
    k = fig["H"] / 1.75; J, R = {}, {}
    st = fig["stride"]; lean, hunch, nod = fig.get("lean", 6), fig.get("hunch", 10), fig.get("nod", 14)
    c = lambda a: math.cos(2 * math.pi * a)
    sn = lambda a: math.sin(2 * math.pi * a)
    if kind == "walk":
        P = V(0.017 * k * c(t - 0.30), 0.0, fig["_z"] + 0.027 * k * c(2 * (t - 0.29)))
        yaw, tip = -5.5 * c(t), -3.2 * c(t - 0.16)
        twist = fig.get("twist", 6.0) * c(t); roll = 1.6 * c(t - 0.22)
        feet = [foot(t, st, k), foot(t + 0.5, st, k)]; wide = fig.get("wide", 0.062) * k; out = 6
        nz = 1.2 * c(2 * (t - 0.05))
    elif kind == "stand":
        P = V((0.016 + 0.011 * sn(t)) * k, 0.012 * k, (0.968 - 0.003 * abs(sn(t))) * k)
        yaw, tip = 3 + 1.2 * sn(t), 2.6 + 1.5 * sn(t)
        twist, roll = 2.0 * sn(t - 0.12), -1.0 * sn(t); lean, hunch, nod = lean * 0.45, hunch * 1.15, nod * 0.9
        feet = [(-0.03 * k, HA * k, 0, 0), (0.05 * k, HA * k, 0, 0)]; wide = 0.105 * k; out = 11
        nz = 1.5 * sn(t + 0.2)
    else:
        P = V(0, 0, 0.978 * k); yaw = tip = twist = roll = nz = 0; lean = hunch = nod = 0; feet = [(0, HA * k, 0, 0)] * 2; wide = 0.11 * k; out = 0
    R["pelvis"] = rz(yaw) @ ry(tip) @ rx(lean * 0.45)
    J["pelvis"] = P
    J["waist"] = P + R["pelvis"] @ V(0, 0, 0.10 * k)
    R["mid"] = rz(yaw * 0.3) @ rx(lean * 0.9)
    J["chest"] = J["waist"] + R["mid"] @ V(0, 0, 0.21 * k)
    R["chest"] = rz(twist) @ ry(roll) @ rx(lean + hunch * 0.55)
    J["neck"] = J["chest"] + R["chest"] @ V(0, 0.018 * k, 0.205 * k)
    R["neck"] = rz(twist * 0.4) @ rx(lean + hunch * 1.5)
    R["head"] = rz(fig.get("look", 0) + 0.15 * twist) @ rx(nod + nz * 0.5)
    J["head"] = J["neck"] + R["neck"] @ V(0, 0, 0.075 * k) + R["head"] @ V(0, -0.012 * k, 0.092 * k)
    sw = fig.get("sh", 0.185) * k; l1, l2, a1, a2 = 0.445 * k, 0.420 * k, 0.29 * k, 0.255 * k
    for i, (n, s) in enumerate((("L", 1), ("R", -1))):
        hip = P + R["pelvis"] @ V(s * 0.09 * k, 0, -0.035 * k)
        x, z, pitch, bend = feet[i]
        yawf = rz(s * out)
        A = V(s * wide, -x, z)
        J["hip" + n] = hip
        J["knee" + n], J["ankle" + n] = ik(hip, A, l1, l2, yawf @ V(s * 0.06, -1, 0))
        R["foot" + n] = yawf @ rx(-pitch)
        J["bend" + n] = bend
        J["_reach" + n] = np.linalg.norm(A - hip) / (l1 + l2)
        up = J["knee" + n] - J["ankle" + n]; R["shin" + n] = frame_of(up, R["foot" + n] @ V(0, 1, 0) + V(0, 1, 0) * 0.5)
        # arms
        raise_ = fig.get("raise" + n, 0.0) if kind != "rest" else 0
        Sh = J["chest"] + R["chest"] @ V(s * sw, (-0.012 if kind != "rest" else 0.0) * k, (0.142 + raise_) * k)
        J["shoulder" + n] = Sh
        spec = fig["arm" + n] if kind != "rest" else ("rest",)
        if spec[0] == "rest":
            d = V(s * math.sin(math.radians(48)), 0, -math.cos(math.radians(48))); E, H = Sh + d * a1, Sh + d * (a1 + a2)
        elif spec[0] == "swing":
            q = t + (0.5 if s > 0 else 0.0)                     # with the other leg
            if kind == "walk":
                fl, el = spec[2] + spec[1] * c(q - 0.02), spec[3] + 11 * c(q - 0.07)
            else:
                fl, el = 2 + 0.8 * sn(t), spec[3] * 0.7
            ab = spec[4] if len(spec) > 4 else 11
            f = lambda a, b: V(s * math.sin(math.radians(b)), -math.sin(math.radians(a)) * math.cos(math.radians(b)), -math.cos(math.radians(a)) * math.cos(math.radians(b)))
            E = Sh + rz(twist) @ f(fl, ab) * a1; H = E + rz(twist) @ f(fl + el, ab * 0.35 - 3) * a2
        else:                                                   # a hand kept somewhere on the body
            base = R["chest"] if spec[0] == "chest" else R["pelvis"]
            o = J["chest"] if spec[0] == "chest" else J["pelvis"]
            goal = np.array(spec[1], float) * k
            if spec[0] == "chest" and kind == "walk":           # what is carried lags the body a little
                goal = goal + V(0.004 * c(t), 0.006 * c(2 * (t - 0.12)), -0.009 * c(2 * (t - 0.36))) * k
            E, H = ik(Sh, o + base @ goal, a1, a2, rz(twist * 0.5) @ np.array(spec[2], float))
        J["elbow" + n], J["wrist" + n] = E, H
        d = unit(H - E); R["hand" + n] = frame_of(-d, V(s, 0.0, 0.0) @ np.eye(3) + 1e-3)
        J["fist" + n] = H + d * 0.065 * k
    return J, R


def settle(fig):
    """How high the hips ride: as high as the longer leg allows, a hair short of straight."""
    fig["_z"] = 0.97 * fig["H"] / 1.75
    for _ in range(12):
        r = max(max(j["_reachL"], j["_reachR"]) for j, _ in (pose(fig, "walk", i / 48) for i in range(48)))
        fig["_z"] -= (r - 0.994) * 0.8
    return fig


def between(A, B, s):
    (Ja, Ra), (Jb, Rb) = A, B
    J = {n: mix(Ja[n], Jb[n], s) for n in Jb}
    R = {}
    for n in Rb:
        m = mix(Ra[n], Rb[n], s); x = unit(m[:, 0]); z = unit(np.cross(x, m[:, 1])); R[n] = np.stack([x, np.cross(z, x), z], 1)
    for n in "LR":                                              # limbs keep their length on the way
        for a, b, c_ in (("shoulder", "elbow", "wrist"), ("hip", "knee", "ankle")):
            l1, l2 = np.linalg.norm(Jb[b + n] - Jb[a + n]), np.linalg.norm(Jb[c_ + n] - Jb[b + n])
            if a == "shoulder":
                J[b + n] = J[a + n] + unit(J[b + n] - J[a + n]) * l1; J[c_ + n] = J[b + n] + unit(J[c_ + n] - J[b + n]) * l2
    return J, R


CAPS = ["pelvis", "seatL", "seatR", "belly", "ribs", "yokeL", "yokeR", "back", "neck", "armL", "armR", "foreL", "foreR", "thighL", "thighR", "shinL", "shinR", "footL", "footR", "handL", "handR", "bag"]
BIT = {n: 1 << i for i, n in enumerate(CAPS)}
BODY = sum(BIT[n] for n in ("pelvis", "seatL", "seatR", "belly", "ribs", "yokeL", "yokeR", "back", "neck"))
LEGS = sum(BIT[n] for n in ("thighL", "thighR", "shinL", "shinR"))


def caps(fig, JR, legs=0.0, body=0.0, arms=0.0):
    J, R = JR; k = fig["H"] / 1.75; g = fig.get("girth", 1.0); C_, P_ = R["chest"], R["pelvis"]; o = []
    def add(a, b, ra, rb, more): o.append([*a, *b, ra * k + more, rb * k + more])
    p, w, c = J["pelvis"], J["waist"], J["chest"]
    add(p + P_ @ V(-0.07, 0, 0) * k, p + P_ @ V(0.07, 0, 0) * k, 0.112 * g, 0.112 * g, body)
    for s in (1, -1):
        add(p + P_ @ V(s * 0.068, 0.034, -0.075) * k, p + P_ @ V(s * 0.068, 0.030, -0.02) * k, 0.100 * g, 0.092 * g, body)
    add(w + R["mid"] @ V(-0.05, -0.005, 0.02) * k, w + R["mid"] @ V(0.05, -0.005, 0.02) * k, 0.110 * g, 0.110 * g, body)
    add(c + C_ @ V(-0.075, -0.008, 0.02) * k, c + C_ @ V(0.075, -0.008, 0.02) * k, 0.118 * g, 0.118 * g, body)
    yo = V(0, 0.012 * k, 0.012 * k)
    for n in "LR":
        add(J["neck"] + C_ @ V(0, -0.004, -0.030) * k, J["shoulder" + n] * 0.92 + J["chest"] * 0.08 + C_ @ yo * 0.6, 0.060, 0.046, body)
    add(c + C_ @ V(-0.07, 0.035, 0.09) * k, c + C_ @ V(0.07, 0.035, 0.09) * k, 0.088 * g, 0.088 * g, body)
    add(J["neck"] - C_ @ V(0, 0, 0.03) * k, J["head"], 0.062, 0.06, 0)
    for a, b, ra, rb in (("shoulder", "elbow", 0.055, 0.043), ("elbow", "wrist", 0.043, 0.032)):
        for n in "LR":
            add(J[a + n], J[b + n], ra * g, rb * g, arms)
    for a, b, ra, rb in (("hip", "knee", 0.088, 0.060), ("knee", "ankle", 0.060, 0.047)):
        for n in "LR":                                          # a coat falls over the trousers, not over the leg
            more = legs * (1.9 if legs > 0.02 else 1); add(J[a + n], J[b + n], ra * g + (legs if a == "hip" else more) / k, rb * g + more / k, 0)
    for n in "LR":
        f = R["foot" + n]; add(J["ankle" + n] + f @ V(0, 0.01, -0.03) * k, J["ankle" + n] + f @ V(0, -0.10, -0.055) * k, 0.052, 0.042, legs * 0.3)
    for n in "LR":
        add(J["wrist" + n], J["fist" + n], 0.030, 0.034, arms * 0.6)
    b = fig.get("bag_cap")
    if b:
        q0, q1, r0 = b(J, R, k); add(q0, q1, r0 / k, r0 / k, 0)
    else:
        add(V(0, 0, -9), V(0, 0, -9), 0.01, 0.01, 0)
    return np.array(o, f32)


# ---------------------------------------------------------------- cloth
class Cloth:
    """Points with charts: each face knows its place (u round, v along) on its own part of the pattern, so belts, flaps and seams can be laid on it later."""
    def __init__(s):
        s.p, s.uv, s.face, s.chart, s.links, s.wrap = [], [], [], [], [], {}
        s.n = 0; s.soft = {}; s.feature = []; s.fixed = set()

    def points(s, p):
        i = np.arange(s.n, s.n + len(p)); s.p.append(np.asarray(p, float)); s.n += len(p); return i

    def done(s):
        s.p = np.concatenate(s.p)


def link(g, wrap, out, scale_round=None):
    """Threads, crosses and stiffness for a grid of point numbers g[row, col] (-1 is a hole)."""
    n, m = g.shape
    def add(a, b, kind):
        ok = (a >= 0) & (b >= 0) & (a != b)
        out.append((np.stack([a[ok], b[ok]], 1), kind))
    def shift(a, d):
        return np.roll(a, -d, 1) if wrap else np.pad(a[:, d:], ((0, 0), (0, d)), constant_values=-1)
    add(g[:-1], g[1:], 0); add(g, shift(g, 1), 0)
    add(g[:-1], shift(g, 1)[1:], 1); add(shift(g, 1)[:-1], g[1:], 1)
    add(g[:-2], g[2:], 2); add(g, shift(g, 2), 2)
    add(g[:-4], g[4:], 3); add(g, shift(g, 4), 3)


def tube_grid(cl, chart, rings, wrap_to=None):
    """rings: [n][m][3], or first ring as point numbers already in the cloth."""
    first = []
    if wrap_to is not None:
        first = [wrap_to]; rings = rings[1:]
    n, m = len(rings), len(rings[0])
    g = cl.points(np.reshape(rings, (-1, 3))).reshape(n, m)
    return np.concatenate([np.array(first, int).reshape(-1, m), g]) if first else g


def quads(cl, chart, a, b, c, d, uv):
    """Faces from four point-number arrays, with their chart places."""
    ok = (a >= 0) & (b >= 0) & (c >= 0) & (d >= 0)
    q = np.stack([a[ok], b[ok], c[ok], d[ok]], 1); u = np.stack([x[ok] for x in uv], 1)
    alt = (np.arange(len(q)) % 2 == 0)
    t = np.where(alt[:, None, None], q[:, [[0, 1, 2], [0, 2, 3]]], q[:, [[0, 1, 3], [1, 2, 3]]])
    w = np.where(alt[:, None, None, None], u[:, [[0, 1, 2], [0, 2, 3]]], u[:, [[0, 1, 3], [1, 2, 3]]])
    cl.face.append(t.reshape(-1, 3)); cl.uv.append(w.reshape(-1, 3, 2)); cl.chart.append(np.full(len(q) * 2, chart))


def profile(rows, z):
    """Coat body by height: (z, half width, half depth, middle y)."""
    r = np.array(sorted(rows)); return np.stack([np.interp(z, r[:, 0], r[:, i]) for i in range(1, 4)], -1)


def coat(fig, c):
    """The pattern of a coat in the rest pose. c: hem, rows, step, sleeve (r at top, elbow, wrist), long, slits {front/back: top z}, square."""
    k = fig["H"] / 1.75; cl = Cloth(); J, R = pose(fig, "rest", 0)
    M = c.get("M", 88); sw = fig.get("sh", 0.185); pit, top = 1.300, 1.468
    hem = c["hem"]; step = c.get("step", 0.0165)
    z = list(np.arange(0, round((pit - hem) / step)) * ((pit - hem) / round((pit - hem) / step)) + hem)
    ja = len(z); z += list(np.linspace(pit, top, 15)); jb = len(z) - 1; z += list(np.linspace(top, 1.538, 8)[1:])
    n = len(z); z = np.array(z)
    e = c.get("ease", 0.0)
    rows = list(c["rows"]) + [(1.30, 0.222 + e, 0.150 + e, 0.0), (1.38, 0.216 + e, 0.142 + e, 0.006), (1.44, 0.212 + e * 0.7, 0.118 + e, 0.012), (1.468, 0.204, 0.092, 0.016), (1.512, 0.120, 0.084, 0.018), (1.538, 0.078 + c.get("neck", 0), 0.076 + c.get("neck", 0), 0.012)]
    a, b, y = profile(rows, z).T
    a = a * np.where(z > 1.2, sw / 0.185, 1)
    th = 2 * np.pi * np.arange(M) / M; q = 2 / c.get("square", 2.35)
    X = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** q; Y = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** q
    P = np.stack([a[:, None] * X, y[:, None] + b[:, None] * Y, np.repeat(z[:, None], M, 1)], -1) * k
    g = tube_grid(cl, 0, P)
    hw = 7; hole = {}
    for s, ic in ((1, M // 4), (-1, 3 * M // 4)):
        hole[s] = ic
        inside = g[ja + 1:jb, ic - hw + 1:ic + hw].copy(); g[ja + 1:jb, ic - hw + 1:ic + hw] = -1
    cut = {}
    gl = g.copy()                                               # numbers as seen from the cell on the left of a slit
    for side, ztop in c.get("slits", {}).items():
        col = 0 if side == "back" else M // 2; r = int(np.searchsorted(z, ztop)); cut[side] = (col, r)
        gl[:r, col] = cl.points(P[:r, col] + V(0.0, 0.0, 0.0))
    i = np.arange(M); j = np.arange(n - 1)
    jj, ii = np.meshgrid(j, i, indexing="ij"); i1 = (ii + 1) % M
    live = np.ones((n - 1, M), bool)
    for s, ic in hole.items():
        live[ja:jb, ic - hw:ic + hw] = False
    A, B, C_, D = g[jj, ii], g[jj + 1, ii], gl[jj + 1, i1], gl[jj, i1]
    uv = [np.stack([a_ + d, b_ + e_], -1).astype(float) for a_, b_, d, e_ in ((ii, jj, 0, 0), (ii, jj, 0, 1), (ii, jj, 1, 1), (ii, jj, 1, 0))]
    quads(cl, 0, *(np.where(live, x, -1) for x in (A, B, C_, D)), uv)
    cl.wrap[0] = M
    # threads: cells' own edges so slits and armholes stay open
    e0, e1, e2, e3 = [], [], [], []
    ok = live & (A >= 0)
    e0 += [np.stack([A[ok], B[ok]], 1), np.stack([D[ok], C_[ok]], 1), np.stack([A[ok], D[ok]], 1), np.stack([B[ok], C_[ok]], 1)]
    e1 += [np.stack([A[ok], C_[ok]], 1), np.stack([B[ok], D[ok]], 1)]
    for d, box in ((2, e2), (4, e3)):
        for q in (g, gl):
            v_ = np.stack([q[:-d].ravel(), q[d:].ravel()], 1); box.append(v_[(v_ >= 0).all(1)])
        h_ = np.stack([g.ravel(), np.roll(gl, -d, 1).ravel()], 1); keep = (h_ >= 0).all(1).reshape(n, M)
        for side, (col, r) in cut.items():
            for o in range(1, d):
                keep[:r, (col - o) % M] = False
        box.append(h_[keep.ravel()])
    # sleeves
    loops = {}; sg = {}
    for s, ic in hole.items():
        loop = [(jb, x) for x in range(ic, ic + hw + 1)] + [(x, ic + hw) for x in range(jb - 1, ja - 1, -1)] + [(ja, x) for x in range(ic + hw - 1, ic - hw - 1, -1)] + [(x, ic - hw) for x in range(ja + 1, jb + 1)] + [(jb, x) for x in range(ic - hw + 1, ic)]
        ids = np.array([g[a_, b_ % M] for a_, b_ in loop]); L = len(ids); loops[s] = ids
        n_ = "L" if s > 0 else "R"; o = J["shoulder" + n_]; d = unit(J["wrist" + n_] - o); U = unit(V(0, 0, 1) - d * d[2]); Fr = V(0, -1, 0) * s
        long = (0.545 + c.get("long", 0.015)) * k; rt, re, rw = (x * k for x in c["sleeve"])
        nr = int(long / (0.0155 * k)); base = P[[a_ for a_, _ in loop], [b_ % M for _, b_ in loop]]
        psi = np.cumsum(np.r_[0, np.linalg.norm(np.diff(np.concatenate([base, base[:1]]), axis=0), axis=1)]); psi = 2 * np.pi * psi[:-1] / psi[-1]
        psi = 0.6 * psi + 0.4 * 2 * np.pi * np.arange(L) / L
        rings = [base]
        for r in range(1, nr + 1):
            u = r / nr; x = u * long; rad = np.interp(u, [0, 0.12, 0.5, 1], [rt * 1.08, rt, re, rw]); cen = o + d * x + U * (-0.004 * k)
            circ = cen + rad * (np.cos(psi)[:, None] * U * 1.06 + np.sin(psi)[:, None] * Fr)
            w = ease(x / (0.085 * k)); rings.append(mix(base + d * x * 0.9, circ, w))
        G_ = tube_grid(cl, 1, np.array(rings), ids); sg[s] = G_; ch = 1 if s > 0 else 2; cl.wrap[ch] = L
        i = np.arange(L); jj, ii = np.meshgrid(np.arange(nr), i, indexing="ij"); i1 = (ii + 1) % L
        A, B, C_, D = G_[jj, ii], G_[jj, i1], G_[jj + 1, i1], G_[jj + 1, ii]
        uv = [np.stack([ii + a_, jj + b_], -1).astype(float) for a_, b_ in ((0, 0), (1, 0), (1, 1), (0, 1))]
        flip = s < 0
        # outward or not: ask one face
        al = np.concatenate(cl.p); t0 = al[[A[8, 0], B[8, 0], C_[8, 0]]]; nn_ = np.cross(t0[1] - t0[0], t0[2] - t0[0])
        out_ = nn_ @ (t0[0] - (o + d * ((t0[0] - o) @ d))) > 0
        if out_:
            quads(cl, ch, A, B, C_, D, uv)
        else:
            quads(cl, ch, B, A, D, C_, [uv[1], uv[0], uv[3], uv[2]])
        q0, q1, q2, q3 = [], [], [], []
        tmp = []; link(G_, True, tmp)
        for e_, kind in tmp:
            (q0, q1, q2, q3)[kind].append(e_)
        e0 += q0; e1 += q1; e2 += q2; e3 += q3
        # stiffness across the armhole seam
        inner = np.array([g[min(max(a_ + (3 if a_ == jb else -3 if a_ == ja else 0), 0), n - 1), (b_ + (0 if a_ in (jb, ja) else 3 if b_ > ic else -3)) % M] for a_, b_ in loop])
        ok_ = inner >= 0; e3.append(np.stack([inner[ok_], G_[3][ok_]], 1))
    cl.done()
    # holes have no points in any face: drop them
    f = np.concatenate(cl.face); used = np.unique(f); remap = np.full(cl.n, -1); remap[used] = np.arange(len(used))
    cl.face = remap[f]; cl.uvs = np.concatenate(cl.uv); cl.chart = np.concatenate(cl.chart); cl.p = cl.p[used]; cl.n = len(used)
    mp = lambda q: np.where(q >= 0, remap[np.maximum(q, 0)], -1)
    cl.g, cl.gl = mp(g), mp(gl); cl.sg = {s: mp(q) for s, q in sg.items()}; cl.loops = {s: mp(q) for s, q in loops.items()}
    cl.cut, cl.z, cl.ja, cl.jb, cl.M, cl.hole, cl.hw = cut, z, ja, jb, M, hole, hw
    es = []
    for kind, box in enumerate((e0, e1, e2, e3)):
        q = mp(np.concatenate(box)); q = q[(q >= 0).all(1) & (q[:, 0] != q[:, 1])]; q = np.unique(np.sort(q, 1), axis=0); es.append((q, np.full(len(q), kind)))
    cl.edges, cl.kind = np.concatenate([e for e, _ in es]), np.concatenate([x for _, x in es])
    cl.rest = np.linalg.norm(cl.p[cl.edges[:, 0]] - cl.p[cl.edges[:, 1]], axis=1)
    # which bones each point meets
    arm = np.zeros(cl.n, bool)
    for s, q in cl.sg.items():
        arm[q[1:].ravel()] = True
    cl.arm = arm
    zz = cl.p[:, 2] / k
    L_ = lambda n_: BIT["arm" + n_] | BIT["fore" + n_] | BIT["hand" + n_]
    mask = np.where(arm, 0, BODY | LEGS).astype(np.uint32); inner = np.zeros(cl.n, np.uint32)
    left = cl.p[:, 0] > 0
    mask[arm & left] = L_("L") | BODY | LEGS; mask[arm & ~left] = L_("R") | BODY | LEGS
    up = ~arm & (zz > 1.455)
    mask[up] |= BIT["armL"] | BIT["armR"]; low = ~arm & ~up
    inner[low] = L_("L") | L_("R")
    mask |= np.uint32(BIT["bag"]) if fig.get("bag_cap") else 0
    cl.mask, cl.inner = mask, inner
    pin = np.zeros(cl.n, bool); pin[cl.g[-2:].ravel()] = True
    cl.pin = pin; cl.rate = np.zeros(cl.n, f32); cl.cuff = {('L' if s > 0 else 'R'): q[-5:].ravel() for s, q in cl.sg.items()}
    for q in cl.cuff.values():
        cl.rate[q] = 0.05
    ring = cl.g[-9:-2].ravel(); cl.rate[ring[ring >= 0]] = 0.012
    return cl


def legs_(fig, c):
    """Trousers: one tube a leg, held under the coat at the top."""
    k = fig["H"] / 1.75; J, _ = pose(fig, "rest", 0); cl = Cloth(); M = 36
    e0 = [[], [], [], []]; cl.gg = {}
    for ch, (n, s) in enumerate((("L", 1), ("R", -1))):
        hip, kn, an = J["hip" + n], J["knee" + n], J["ankle" + n]; zt, zb = c.get("top", 0.80) * k, c.get("hem", 0.05) * k
        nr = int((zt - zb) / (0.0165 * k)); rings = []
        for r in range(nr + 1):
            z = mix(zb, zt, r / nr); rad = np.interp(z / k, [0, 0.10, 0.50, 0.8], c["r"]) * k; x = np.interp(z, [an[2], kn[2], hip[2]], [an[0], kn[0], hip[0]])
            y0 = np.interp(z / k, [0, 0.1, 0.3], [-0.012, 0.0, 0.0]) * k
            th = 2 * np.pi * np.arange(M) / M; rings.append(np.stack([x + rad * np.sin(th), y0 + rad * 1.05 * np.cos(th), np.full(M, z)], -1))
        g = tube_grid(cl, ch, np.array(rings)); cl.gg[s] = g; cl.wrap[ch] = M
        i = np.arange(M); jj, ii = np.meshgrid(np.arange(nr), i, indexing="ij"); i1 = (ii + 1) % M
        uv = [np.stack([ii + a_, jj + b_], -1).astype(float) for a_, b_ in ((0, 0), (0, 1), (1, 1), (1, 0))]
        quads(cl, ch, g[jj, ii], g[jj + 1, ii], g[jj + 1, i1], g[jj, i1], uv)
        tmp = []; link(g, True, tmp)
        for e_, kind in tmp:
            e0[kind].append(e_)
    cl.done(); cl.face = np.concatenate(cl.face); cl.uvs = np.concatenate(cl.uv); cl.chart = np.concatenate(cl.chart)
    cl.edges = np.concatenate([np.concatenate(b) for b in e0]); cl.kind = np.concatenate([np.full(sum(len(q) for q in b), i) for i, b in enumerate(e0)])
    cl.rest = np.linalg.norm(cl.p[cl.edges[:, 0]] - cl.p[cl.edges[:, 1]], axis=1)
    left = cl.p[:, 0] > 0
    f = lambda n: BIT["thigh" + n] | BIT["shin" + n] | BIT["foot" + n]
    cl.mask = np.where(left, f("L"), f("R")).astype(np.uint32); cl.inner = np.zeros(cl.n, np.uint32)
    cl.pin = np.zeros(cl.n, bool); cl.rate = np.zeros(cl.n, f32)
    for g in cl.gg.values():
        cl.pin[g[-2:].ravel()] = True
    return cl


def drape(fig, cl, cloth, hold, thick):
    """Let it fall and walk until it repeats. Returns [F, n, 3]. hold(J, R) gives the frame its pinned points follow, or one for each side."""
    L = lib_(); k = fig["H"] / 1.75
    alpha = np.array([cloth.get("stretch", 0.03), cloth.get("shear", 1.5), cloth.get("bend", 14.0), cloth.get("fold", 60.0)], f32)[cl.kind]
    if hasattr(cl, "arm"):
        alpha[(cl.kind > 1) & cl.arm[cl.edges].all(1)] *= 2.5      # sleeves crease more easily than skirts
    rng = np.random.default_rng(5); order = rng.permutation(len(cl.edges))
    e, rest, alpha = cl.edges[order].astype(np.int32).copy(), (cl.rest[order]).astype(f32), alpha[order].copy()
    w = np.where(cl.pin, 0, 1).astype(f32); out = []
    restJR = pose(fig, "rest", 0)
    capkw = dict(legs=cloth.get("legs", 0.024), body=cloth.get("body", 0.015), arms=cloth.get("arms", 0.012))
    H0 = hold(*restJR); held = {}
    side = cl.p[:, 0] > 0
    def targets(JR):
        H = hold(*JR); t = np.empty_like(cl.p)
        for (o, r), (o0, r0), m in zip(H, H0, (side, ~side) if len(H) == 2 else (np.ones(cl.n, bool),)):
            t[m] = ((cl.p[m] - o0) @ r0) @ r.T + o
        for n, q in getattr(cl, 'cuff', {}).items():
            t[q] = ((cl.p[q] - restJR[0]['wrist' + n]) @ restJR[1]['hand' + n]) @ JR[1]['hand' + n].T + JR[0]['wrist' + n]
        return t.astype(f32)
    air = np.array(cloth.get("wind", (0.25, 1.5, 0.0)), f32)
    for kind in ("walk", "stand"):
        x = (cl.p + noise(cl.p, 14, 3)[:, None] * V(0.004, 0.004, 0) * ~cl.pin[:, None]).astype(f32); v = np.zeros_like(x)
        warm, turns = 32, (3 if kind == "walk" else 3); total = warm + 24 * (turns + 1)
        seq = lambda i: between(restJR, pose(fig, kind, ((i - warm) / 24) % 1), float(ease(i / warm))) if i < warm else pose(fig, kind, ((i - warm) / 24) % 1)
        prev = seq(0); film = []
        for i in range(1, total + 1):
            if i > warm + 24 * (turns - 1):
                film.append(x.copy())
            now = seq(i)
            c0, c1 = caps(fig, prev, **capkw), caps(fig, now, **capkw); t0, t1 = targets(prev), targets(now)
            ax0, ax1 = (np.concatenate([J["pelvis"], J["neck"]]).astype(f32) for J, _ in (prev, now))
            nr = normals(x, cl.face).astype(f32)
            pairs = np.empty((400000, 2), np.int32)
            np_ = L.nearby(cl.n, ptr(x), ptr(cl.p.astype(f32)), ctypes.c_float(thick * 1.7), ctypes.c_float(thick * 1.6), len(pairs), ptr(pairs)) if thick else 0
            wind = air if kind == "walk" else air * np.array([1, 0.15, 1], f32)
            fl = ctypes.c_float
            L.frame(cl.n, ptr(x), ptr(v), ptr(w), len(e), ptr(e), ptr(rest), ptr(alpha), len(c0), ptr(c0), ptr(c1), ptr(cl.mask), ptr(cl.inner), ptr(ax0), ptr(ax1), ptr(t0), ptr(t1), ptr(cl.rate),
                    ptr(nr), ptr(wind), fl(cloth.get("drag", 1.6)), fl(cloth.get("damp", 1.6) if kind == "walk" else 4.0), fl(cloth.get("rub", 0.5)), fl(9.8), np_, ptr(pairs), fl(thick), fl(1 / 24), 30)
            prev = now
        film.append(x.copy())
        q = np.array(film[-49:]); s = (np.arange(24) / 24)[:, None, None]
        out.append((1 - s) * q[24:48] + s * q[:24])
        gap = np.linalg.norm(q[24] - q[0], axis=1); print(fig["name"], kind, cl.n, "points, repeats within mm:", round(float(np.percentile(gap, 95)) * 1000, 1), "nan" if np.isnan(q).any() else "", flush=True)
    return np.concatenate(out)


# ---------------------------------------------------------------- thinning, all frames at once
def thin(P, T, target, charts=None, uv=None, wrap=None, lines=(), fixed=(), bound=6.0, frames=None, facing=None):
    """Half-edge collapse by quadric error summed over frames. Kept points are some of the first ones. lines: chains of points that must stay lines.
    Returns kept point numbers, faces, face charts, face-corner places."""
    P = P[None] if P.ndim == 2 else P; Q_ = P[frames] if frames is not None else P
    Q_ = np.asarray(Q_, float); Fn, n = Q_.shape[:2]
    T = np.array(T); alive = np.ones(len(T), bool); face = [set() for _ in range(n)]
    for i, t in enumerate(T):
        for a in t:
            face[a].add(i)
    A = Q_[:, T[:, 0]]; N_ = np.cross(Q_[:, T[:, 1]] - A, Q_[:, T[:, 2]] - A); ar = np.linalg.norm(N_, axis=-1, keepdims=True); u = N_ / (ar + 1e-12)
    pl = np.concatenate([u, -(u * A).sum(-1, keepdims=True)], -1); q = pl[..., :, None] * pl[..., None, :] * ar[..., None]
    Q = np.zeros((n, Fn, 4, 4))
    for c in range(3):
        np.add.at(Q, T[:, c], np.swapaxes(q, 0, 1))
    # edges of the cloth and marked lines
    ed = {}
    for i, t in enumerate(T):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            ed.setdefault((min(a, b), max(a, b)), []).append(i)
    marks = {}
    for (a, b), fs in ed.items():
        if len(fs) == 1:
            marks[(a, b)] = bound
    for ln, wt in lines:
        for a, b in zip(ln, ln[1:]):
            if a >= 0 and b >= 0 and (min(a, b), max(a, b)) in ed:
                marks.setdefault((min(a, b), max(a, b)), wt)
    mk = [set() for _ in range(n)]
    for (a, b), wt in marks.items():
        mk[a].add(b); mk[b].add(a)
        d = Q_[:, b] - Q_[:, a]; nf = N_[:, ed[(a, b)][0]]; m = unit(np.cross(d, nf)); l2 = (d * d).sum(-1)
        p_ = np.concatenate([m, -(m * Q_[:, a]).sum(-1, keepdims=True)], -1); qq = p_[..., :, None] * p_[..., None, :] * (l2 * wt)[:, None, None]
        Q[a] += qq; Q[b] += qq
    lock = set(fixed) | {i for i in range(n) if len(mk[i]) not in (0, 2)}
    hom = np.concatenate([Q_, np.ones((Fn, n, 1))], -1).swapaxes(0, 1)
    ref = Q_[0]
    stamp = [0] * n; heap = []
    def cost(v, u):
        h = hom[u]; e = Q[v] + Q[u]; d = ref[v] - ref[u]
        return float(((e @ h[..., None])[..., 0] * h).sum()) + 1e-7 * Fn * float(d @ d)
    def push(v):
        nb = {a for f in face[v] for a in T[f]} - {v}
        for u_ in nb:
            for a, b in ((v, u_), (u_, v)):
                if a in lock or (mk[a] and b not in mk[a]):
                    continue
                heapq.heappush(heap, (cost(a, b), a, b, stamp[a], stamp[b]))
    for (a, b) in ed:
        for x, y in ((a, b), (b, a)):
            if x in lock or (mk[x] and y not in mk[x]):
                continue
            heap.append((cost(x, y), x, y, 0, 0))
    heapq.heapify(heap); left = len(T)
    UV = None if uv is None else np.array(uv, float)
    while left > target and heap:
        c, v, u_, sv, su = heapq.heappop(heap)
        if stamp[v] != sv or stamp[u_] != su or v in lock:
            continue
        fv, fu = face[v], face[u_]; both = fv & fu
        if not both:
            continue
        nv_, nu_ = {a for f in fv for a in T[f]}, {a for f in fu for a in T[f]}
        if len((nv_ & nu_) - {v, u_}) != len(both):
            continue
        go = list(fv - both)
        if go:
            t = T[go]; tn = np.where(t == v, u_, t)
            a = Q_[:, t]; b = Q_[:, tn]; na = np.cross(a[:, :, 1] - a[:, :, 0], a[:, :, 2] - a[:, :, 0]); nb = np.cross(b[:, :, 1] - b[:, :, 0], b[:, :, 2] - b[:, :, 0])
            cs = (na * nb).sum(-1) / (np.linalg.norm(na, axis=-1) * np.linalg.norm(nb, axis=-1) + 1e-14)
            if cs.mean(0).min() < 0.35 or (cs < -0.2).any():
                continue
            if facing is not None and (((nb * facing[:, tn].sum(2)).sum(-1) < 0) & ((na * facing[:, t].sum(2)).sum(-1) > 0)).any():
                continue                                        # never let a fold turn inside out, in any frame
            if UV is not None:
                bad = False; new = {}
                for f in go:
                    # the place of u_ on this face's chart
                    g = next((h for h in both if charts[h] == charts[f]), None)
                    if g is None:
                        g = next((h for h in fu if charts[h] == charts[f]), None)
                    if g is None:
                        bad = True; break
                    pu = UV[g][list(T[g]).index(u_)].copy(); i = list(T[f]).index(v); w = wrap[charts[f]]
                    pu[0] += w * round((UV[f][i][0] - pu[0]) / w); q3 = UV[f].copy(); old = q3.copy(); q3[i] = pu
                    ar0 = np.cross(old[1] - old[0], old[2] - old[0]); ar1 = np.cross(q3[1] - q3[0], q3[2] - q3[0])
                    if ar0 * ar1 <= 1e-3:
                        bad = True; break
                    new[f] = q3
                if bad:
                    continue
                for f, q3 in new.items():
                    UV[f] = q3
        for f in both:
            alive[f] = False; left -= 1
            for a in T[f]:
                face[a].discard(f)
        for f in go:
            T[f][T[f] == v] = u_; face[u_].add(f)
        face[v] = set(); Q[u_] += Q[v]; stamp[v] += 1; stamp[u_] += 1
        if mk[v]:
            o = mk[v] - {u_}; mk[u_].discard(v)
            for a in o:
                mk[a].discard(v); mk[a].add(u_); mk[u_].add(a)
            mk[v] = set()
        push(u_)
    T = T[alive]; keep, inv = np.unique(T, return_inverse=True)
    return keep, inv.reshape(-1, 3), (None if charts is None else np.asarray(charts)[alive]), (None if UV is None else UV[alive])


# ---------------------------------------------------------------- solid shapes: smooth unions of simple forms, meshed
def cone(p, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; t = np.clip(((p - a) @ d) / (d @ d + 1e-12), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def egg(p, c, r):
    r = np.asarray(r, float); q = (p - np.asarray(c, float)) / r; l = np.linalg.norm(q, axis=-1); g = np.linalg.norm(q / r, axis=-1); return l * (l - 1) / (g + 1e-9)
def join(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def carve(a, b, k): return -join(-a, b, k)


def solid(f, lo, hi, h):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1
    g = np.stack(np.meshgrid(*(lo[i] + h * np.arange(n[i]) for i in range(3)), indexing="ij"), -1); d = f(g)
    s = d < 0; cells = np.zeros(tuple(n - 1)); acc = np.zeros((*(n - 1), 3))
    for ax in range(3):
        a = [slice(None)] * 3; b = [slice(None)] * 3; a[ax] = slice(None, -1); b[ax] = slice(1, None)
        cr = s[tuple(a)] != s[tuple(b)]; t = np.where(cr, d[tuple(a)] / (d[tuple(a)] - d[tuple(b)] + 1e-15), 0)
        p = g[tuple(a)].copy(); p[..., ax] += t * h
        o = [i for i in range(3) if i != ax]
        for da in (0, 1):
            for db in (0, 1):
                src = [slice(None)] * 3; src[o[0]] = slice(da, None if da else -1); src[o[1]] = slice(db, None if db else -1)
                m = cr[tuple(src)]; cells += m; acc += p[tuple(src)] * m[..., None]
    live = cells > 0; idx = np.full(cells.shape, -1); idx[live] = np.arange(live.sum()); P = acc[live] / cells[live][:, None]; T = []
    for ax in range(3):
        a = [slice(None)] * 3; b = [slice(None)] * 3; a[ax] = slice(None, -1); b[ax] = slice(1, None)
        sa = s[tuple(a)]; cr = np.argwhere(sa != s[tuple(b)]); o = [(ax + 1) % 3, (ax + 2) % 3]
        cr = cr[(cr[:, o[0]] > 0) & (cr[:, o[1]] > 0) & (cr[:, o[0]] < n[o[0]] - 1) & (cr[:, o[1]] < n[o[1]] - 1)]
        def at(d0, d1):
            q = cr.copy(); q[:, o[0]] -= d0; q[:, o[1]] -= d1; return idx[tuple(q.T)]
        q = np.stack([at(1, 1), at(0, 1), at(0, 0), at(1, 0)], 1); inn = sa[tuple(cr.T)]; q[~inn] = q[~inn][:, ::-1]
        T += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    T = np.concatenate(T)
    def grad(P):
        e = h * 0.3; return np.stack([f(P + e * np.eye(3)[i]) - f(P - e * np.eye(3)[i]) for i in range(3)], -1) / (2 * e)
    for _ in range(2):
        G = grad(P); P = P - G * (f(P) / ((G * G).sum(-1) + 1e-9))[:, None].clip(-h, h)
    return P, T, unit(grad(P))


# ---------------------------------------------------------------- parts of a figure
class Part:
    """P [F, n, 3], T faces, N normals or None (from the faces), paint(p, n, i) -> colour, rough, sheen at a reference frame."""
    def __init__(s, P, T, paint, N=None, hard=None, name=""):
        P = np.asarray(P, f32); s.T = np.asarray(T); s.paint, s.name = paint, name
        if hard is not None:                                    # split where faces meet sharply
            a = P[0]; n = np.cross(a[s.T[:, 1]] - a[s.T[:, 0]], a[s.T[:, 2]] - a[s.T[:, 0]]); n = unit(n); by = {}
            for i, t in enumerate(s.T):
                for c in range(3):
                    by.setdefault(int(t[c]), []).append((i, c))
            src, T2, lim = [], s.T.copy(), math.cos(math.radians(hard))
            for v_, fs in by.items():
                groups = []
                for i, c in fs:
                    hit = [g for g in groups if any(n[i] @ n[j] > lim for j, _ in g)]
                    new = [(i, c)] + [x for g in hit for x in g]; groups = [g for g in groups if g not in hit] + [new]
                for g in groups:
                    for i, c in g:
                        T2[i, c] = len(src)
                    src.append(v_)
            P = P[:, src]; s.T = T2; N = N[:, src] if N is not None else None; s.src = np.array(src)
        s.P = P; s.N = normals(P, s.T) if N is None else N


def move(v, R, o):
    """Rigid: v [n, 3], R [F, 3, 3], o [F, 3]."""
    return np.einsum("fij,nj->fni", np.asarray(R), v) + np.asarray(o)[:, None]


def rigid(shape, target, R, o, paint, name=""):
    P, T, N = shape
    if target and len(T) > target:
        keep, T, _, _ = thin(P, T, target); P, N = P[keep], N[keep]
    q = Part(move(P, R, o), T, paint, np.einsum("fij,nj->fni", np.asarray(R), N), name=name); return q


def hard(P, T, R, o, paint, angle=35, name=""):
    return Part(move(np.asarray(P, float), R, o), T, paint, hard=angle, name=name)


def strip(rows, close=False):
    """Faces for a grid [n][m] of points."""
    n, m = rows; i, j = np.meshgrid(np.arange(n - 1), np.arange(m if close else m - 1), indexing="ij"); a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j
    return np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])


def rod(path, r, sides=6, closed=False):
    """A round bar along a path [n, 3] or [F, n, 3], with its ends capped."""
    P = np.asarray(path, float); one = P.ndim == 2; P = P[None] if one else P; n = P.shape[1]; r = np.broadcast_to(np.asarray(r, float), (n,))
    d = unit(np.gradient(P, axis=1)); ref = np.where(np.abs(d[:, :1, 2:]) > 0.8, V(0, 1, 0), V(0, 0, 1)); a = unit(np.cross(d, ref)); b = np.cross(d, a)
    th = 2 * np.pi * np.arange(sides) / sides
    q = P[:, :, None] + r[None, :, None, None] * (np.cos(th)[None, None, :, None] * a[:, :, None] + np.sin(th)[None, None, :, None] * b[:, :, None])
    q = q.reshape(len(P), -1, 3); T = strip((n, sides), True)
    cap = [[0, i + 1, i] for i in range(1, sides - 1)] + [[(n - 1) * sides, (n - 1) * sides + i, (n - 1) * sides + i + 1] for i in range(1, sides - 1)]
    T = np.concatenate([T, cap]); a_ = q[0]; c = a_.mean(0)
    k = np.cross(a_[T[0, 1]] - a_[T[0, 0]], a_[T[0, 2]] - a_[T[0, 0]]) @ (a_[T[0, 0]] - P[0, 0])
    if k < 0:
        T = T[:, ::-1]
    return (q[0] if one else q), T


def plank(outline, h, inset=0.0):
    """An outline [n, 2] given thickness h, both faces and the edge."""
    n = len(outline); c = outline.mean(0); top = c + (outline - c) * (1 - inset)
    P = np.concatenate([np.c_[outline, np.zeros(n)], np.c_[top, np.full(n, h)], [[*c, 0], [*c, h]]]); i = np.arange(n); j = (i + 1) % n
    T = np.concatenate([np.stack([i, j, n + j], 1), np.stack([i, n + j, n + i], 1), np.stack([j, i, np.full(n, 2 * n)], 1), np.stack([n + i, n + j, np.full(n, 2 * n + 1)], 1)])
    x = outline; area = (x[:, 0] * np.roll(x[:, 1], -1) - x[:, 1] * np.roll(x[:, 0], -1)).sum()
    return P, (T if area > 0 else T[:, ::-1])


class Low:
    """A thinned cloth and what can be laid on it."""
    def __init__(s, cl, film, target, lines=(), fixed=(), frames=(*range(0, 24, 2), 28, 36, 44), soften=1):
        s.cl = cl; e = cl.edges[cl.kind == 0]; deg = np.bincount(e.ravel(), minlength=cl.n)[None, :, None] + 1
        rim = np.zeros(cl.n, bool); q = np.sort(np.concatenate([cl.face[:, [0, 1]], cl.face[:, [1, 2]], cl.face[:, [2, 0]]]), 1); q, times = np.unique(q, axis=0, return_counts=True); rim[q[times == 1].ravel()] = True
        for _ in range(2):                                      # iron out creases finer than a thumb
            m = film.copy(); np.add.at(m, (slice(None), e[:, 0]), film[:, e[:, 1]]); np.add.at(m, (slice(None), e[:, 1]), film[:, e[:, 0]]); film = np.where(rim[None, :, None], film, 0.5 * film + 0.5 * m / deg)
        N = normals(film, cl.face)
        for _ in range(soften):
            m = N.copy(); np.add.at(m, (slice(None), e[:, 0]), N[:, e[:, 1]]); np.add.at(m, (slice(None), e[:, 1]), N[:, e[:, 0]]); N = unit(m / deg)
        B = N
        for _ in range(7):                                      # what thinning loses in the folds comes back in the way they catch the light
            m = B.copy(); np.add.at(m, (slice(None), e[:, 0]), B[:, e[:, 1]]); np.add.at(m, (slice(None), e[:, 1]), B[:, e[:, 0]]); B = m / deg
        N = unit(N + 1.1 * (N - unit(B)))
        s.keep, s.T, s.ch, s.uv = thin(film, cl.face, target, cl.chart, cl.uvs, cl.wrap, lines, fixed, frames=list(frames), facing=N[list(frames)])
        s.P, s.N = film[:, s.keep], N[:, s.keep]; s.film, s.hiN = film, N

    def at(s, chart, uv):
        """Where pattern places uv [n, 2] are: face, weights."""
        uv = np.asarray(uv, float); w = s.cl.wrap[chart]; ids = np.flatnonzero(s.ch == chart); t = s.uv[ids]
        best = np.full(len(uv), -1e9); face = np.zeros(len(uv), int); bary = np.zeros((len(uv), 3))
        a, b, c = t[:, 0], t[:, 1], t[:, 2]; D = np.cross(b - a, c - a)
        for sh in (-w, 0, w):
            p = uv[:, None] + V(sh, 0)
            l1 = np.cross(p - a, c - a) / D; l2 = np.cross(b - a, p - a) / D; l0 = 1 - l1 - l2; m = np.minimum(np.minimum(l0, l1), l2); i = m.argmax(1); r = np.arange(len(uv)); g = m[r, i] > best
            best = np.where(g, m[r, i], best); face = np.where(g, ids[i], face); q = np.stack([l0[r, i], l1[r, i], l2[r, i]], 1); bary = np.where(g[:, None], q, bary)
        bary = bary.clip(0, 1); return face, bary / bary.sum(1, keepdims=True)

    def on(s, chart, uv, off):
        f, b = s.at(chart, uv); t = s.T[f]; P = np.einsum("fnci,nc->fni", s.P[:, t], b); N = unit(np.einsum("fnci,nc->fni", s.N[:, t], b))
        return P + N * np.broadcast_to(np.asarray(off, float), (len(uv),))[None, :, None], N

    def seam(s, chart, a, b, paint, half=0.22, off=0.0028, name="seam"):
        """A stitched line from place a to place b, lying exactly on the thinned cloth."""
        a, b = V(*a), V(*b); d = unit(b - a); side = V(-d[1], d[0]) * half; L = np.linalg.norm(b - a); q = np.linspace(0, 1, max(3, int(L * 4))); pts = a + (b - a) * q[:, None]
        f, _ = s.at(chart, pts); k = [0] + [i for i in range(1, len(q) - 1) if f[i] != f[i - 1]] + [len(q) - 1]
        k = [i for j, i in enumerate(k) if j == 0 or i - k[j - 1] > 1 or i == len(q) - 1]; pts = pts[k]
        P0, N0 = s.on(chart, pts, off); pl, _ = s.on(chart, pts + side, off); pr, _ = s.on(chart, pts - side, off)
        P = np.stack([pl, pr], 2).reshape(F, -1, 3); T = strip((len(k), 2)); return s._face(P, np.repeat(N0, 2, 1), T, paint, name)

    def _face(s, P, N, T, paint, name):
        a = P[0]; n = np.cross(a[T[:, 1]] - a[T[:, 0]], a[T[:, 2]] - a[T[:, 0]]); flip = (n * N[0][T[:, 0]]).sum() < 0
        return Part(P, T[:, ::-1] if flip else T, paint, N, name=name)

    def patch(s, chart, u, v, nu, nv, paint, off=0.006, lift=(0, 0), close=False, name="patch", shape=None):
        """Another layer of cloth on the first, with edges that go down to it. lift: extra stand-off along the low and high v edge."""
        uu, vv = np.linspace(*u, nu + 1), np.linspace(*v, nv + 1)
        if close:
            uu = uu[:-1]
        q = np.array([[(x, y) for x in uu] for y in vv]); m = len(uu)
        if shape is not None:
            q = shape(q)
        o = off + np.interp(np.linspace(0, 1, nv + 1), [0, 0.6, 1], [lift[0], 0, lift[1]])
        P, N = s.on(chart, q.reshape(-1, 2), np.repeat(o, m)); T = strip((nv + 1, m), close); parts = [s._face(P, N, T, paint, name)]
        rim = [np.arange(m), np.arange(m) + nv * m] if close else [np.r_[np.arange(m), np.arange(1, nv + 1) * m + m - 1, np.arange(m - 2, -1, -1) + nv * m, np.arange(nv - 1, 0, -1) * m]]
        for r in rim:
            E, _ = s.on(chart, q.reshape(-1, 2)[r], -0.002); c = P[:, r].mean(1, keepdims=True); out = unit(P[:, r] - c)
            if close:
                sgn = 1 if r[0] else -1; out = np.repeat((P[:, [r[0]]] - P[:, [r[0] - m if r[0] else m]]) , len(r), 1); out = unit(out)
            Q = np.concatenate([P[:, r], E], 1); t = strip((2, len(r)), True); parts.append(s._face(Q, np.concatenate([out, out], 1), t, paint, name + " edge"))
        return parts



# ---------------------------------------------------------------- what things are made of (linear colour, rough, sheen)
def cloth_paint(base, dry=0.72, wet=0.34, sheen=0.5, soak=0.55, blot=0.20, grain=0.10, splash=0.9, dark=0.58, dye=None):
    """Cloth that has been out in the rain: shoulders and hem soaked, folds dirty. soak: how wet the open parts are."""
    base = V(*base)

    def f(p, n, cav):
        b = np.repeat(base[None], len(p), 0) if dye is None else dye(p, n)
        w = soak * (0.35 + 0.9 * np.clip(n[:, 2], 0, 1)) + splash * ramp(p[:, 2], 0.62, 0.12) * 0.55 + 0.34 * noise(p, 5, 7)
        w = np.clip(w, 0, 1)
        c = b * (1 + blot * noise(p, 3.1, 2) + grain * noise(p, 23, 4))[:, None] * (1 - dark * w)[:, None]
        mud = 0.55 * ramp(p[:, 2], 0.42, 0.06) * np.clip(0.75 + 0.6 * noise(p, 9, 9), 0, 1)
        c = c * (1 - mud[:, None] * 0.55) + mud[:, None] * V(0.020, 0.017, 0.013) * 0.55
        c = c * np.clip(1 - cav, 0.45, 1.35)[:, None]
        return c, dry + (wet - dry) * w, 0.4 * sheen * (1 - 0.7 * w)
    return f


def plain(base, rough=0.5, sheen=0.0, blot=0.10, wet=0.0):
    base = V(*base)

    def f(p, n, cav):
        c = base[None] * (1 + blot * noise(p, 11, 5))[:, None] * np.clip(1 - cav, 0.5, 1.3)[:, None]
        return c, np.clip(rough - wet * np.clip(n[:, 2], 0, 1) + 0.05 * noise(p, 13, 3), 0.05, 1), np.full(len(p), sheen)
    return f


SKIN = (0.115, 0.066, 0.045)
def skin(tone=1.0):
    def f(p, n, cav):
        return np.repeat(V(*SKIN)[None] * tone, len(p), 0) * (1 + 0.08 * noise(p, 30, 1))[:, None], np.full(len(p), 0.42), np.zeros(len(p))
    return f


# ---------------------------------------------------------------- the figure being made
class Make:
    def __init__(m, fig):
        m.fig = settle(fig); m.k = fig["H"] / 1.75; m.parts = []
        m.JR = [pose(fig, "walk", i / 24) for i in range(24)] + [pose(fig, "stand", i / 24) for i in range(24)]
        m.rest = pose(fig, "rest", 0)
    def J(m, n): return np.array([j[n] for j, _ in m.JR])
    def R(m, n): return np.array([r[n] for _, r in m.JR])
    def add(m, *a):
        for x in a:
            m.parts += x if isinstance(x, list) else [x]

    def two(m, v, a, b, w):
        """Points that follow frame a, and frame b by weight w. v is in the rest pose, measured from a. a, b: (joint, frame)."""
        J0, R0 = m.rest; world = v + J0[a[0]]; vb = world - J0[b[0]]
        Pa, Pb = move(v, m.R(a[1]), m.J(a[0])), move(vb, m.R(b[1]), m.J(b[0])); w = np.asarray(w)[None, :, None]; return Pa * (1 - w) + Pb * w

    # -- body
    def head(m, paint, target=260, hair=None):
        def f(p):
            d = join(egg(p, (0, 0.012, 0.018), (0.075, 0.094, 0.096)), egg(p, (0, -0.030, -0.052), (0.054, 0.062, 0.062)), 0.03)
            d = join(d, egg(p, (0, -0.094, -0.022), (0.013, 0.014, 0.024)), 0.028)
            d = join(d, np.minimum(egg(p, (0.077, 0.012, -0.012), (0.009, 0.018, 0.028)), egg(p, (-0.077, 0.012, -0.012), (0.009, 0.018, 0.028))), 0.008)
            return join(d, cone(p, (0, 0.022, -0.05), (0, 0.045, -0.20), 0.052, 0.060), 0.025)
        P, T, N = solid(f, (-0.11, -0.13, -0.19), (0.11, 0.13, 0.13), 0.009); keep, T, _, _ = thin(P, T, target); P, N = P[keep] * m.k, N[keep]
        w = ramp(P[:, 2], -0.08 * m.k, -0.17 * m.k)
        m.add(Part(m.two(P, ("head", "head"), ("chest", "chest"), w), T, paint, None, name="head"))

    def hand(m, n, paint, target=170, grip=None, back=0.0):
        """Hanging loosely, or closed round a stick. grip: directions of the stick [F, 3]."""
        s = 1 if n == "L" else -1; k = m.k
        if grip is None:
            def f(p):
                d = cone(p, (0, 0, 0.03), (0, 0, -0.03), 0.027, 0.030); d = join(d, egg(p, (0.004 * s, 0, -0.055), (0.043, 0.019, 0.050)), 0.02)
                for i in range(4):
                    x = s * (0.030 - 0.0195 * i); l = (0.036, 0.044, 0.040, 0.030)[i]
                    d = join(d, np.minimum(cone(p, (x, 0.002, -0.088), (x * 0.94, -0.010, -0.088 - l), 0.0105, 0.0095), cone(p, (x * 0.94, -0.010, -0.088 - l), (x * 0.9, -0.036, -0.100 - l), 0.0095, 0.008)), 0.004)
                return join(d, cone(p, (s * 0.036, -0.006, -0.035), (s * 0.048, -0.026, -0.090), 0.014, 0.0095), 0.012)
            sh = solid(f, (-0.075, -0.065, -0.16), (0.075, 0.035, 0.05), 0.0055)
            m.add(rigid((sh[0] * k, *sh[1:]), target, m.R("hand" + n), m.J("wrist" + n), paint, "hand"))
        else:
            def f(p):
                d = egg(p, (0.0, 0.026, 0.0), (0.024, 0.026, 0.044))
                for i in range(4):
                    z = 0.034 - 0.0215 * i; q = np.stack([p[..., 0], p[..., 1], p[..., 2] - z], -1); r = np.sqrt(q[..., 0] ** 2 + (q[..., 1] + 0.002) ** 2); d = join(d, np.sqrt((r - 0.021) ** 2 + q[..., 2] ** 2) - 0.0112, 0.005)
                d = join(d, cone(p, (0.012, 0.020, 0.030), (0.004, -0.018, 0.052), 0.013, 0.010), 0.01)
                return join(d, cone(p, (0, 0.035, -0.004), (0, 0.095, -0.012), 0.026, 0.028), 0.025)
            sh = solid(f, (-0.055, -0.055, -0.065), (0.055, 0.115, 0.075), 0.0055)
            R = np.array([frame_of(g, w - q) for g, w, q in zip(grip, m.J("wrist" + n), m.J("fist" + n))])
            m.add(rigid((sh[0] * k, *sh[1:]), target, R, m.J("fist" + n), paint, "fist"))

    def boots(m, paint, sole, target=230, shaft=0.10, heel=0.0, slim=1.0, cuff=None):
        k = m.k
        def f(p):
            q = p * V(1 / slim, 1, 1)
            d = join(cone(q, (0, 0.024, -0.050), (0, 0.002, 0.0), 0.037, 0.041), cone(q, (0, -0.005, -0.030), (0, -0.120, -0.060), 0.042, 0.037), 0.03)
            d = join(d, cone(q, (0, -0.115, -0.064), (0, -0.165, -0.071), 0.040, 0.030), 0.02)
            if shaft > 0.02:
                d = join(d, cone(q, (0, 0.004, 0.0), (0, 0.014, shaft), 0.043, 0.050 if shaft < 0.2 else 0.071), 0.02)
            d = d + 0.0016 * np.sin(p[..., 2] * 190 + 14 * p[..., 1]) * ramp(-np.abs(p[..., 2] - 0.0), -0.05, 0.0)
            return np.maximum(np.maximum(d, -HA + 0.016 - p[..., 2]), p[..., 2] - shaft)
        P, T, N = solid(f, (-0.075, -0.215, -HA - 0.01), (0.075, 0.085, shaft + 0.012), 0.0085); keep, T, _, _ = thin(P, T, target if shaft < 0.2 else int(target * 1.5)); P, N = P[keep], N[keep]
        y = np.array([0.066, 0.058, 0.035, 0.0, -0.05, -0.10, -0.135, -0.170, -0.190, -0.199]); w = np.array([0.012, 0.028, 0.038, 0.037, 0.035, 0.044, 0.046, 0.038, 0.022, 0.006]) * slim
        out = np.concatenate([np.c_[w, y], np.c_[-w[::-1], y[::-1]]]); Sp, St = plank(out, 0.022); Sp[:, 2] -= HA
        arch = ramp(Sp[:, 1], -0.075, -0.045) * ramp(-Sp[:, 1], -0.012, 0.004); Sp[:, 2] += np.where(Sp[:, 2] < -HA + 0.004, arch * 0.014, 0)
        for n in "LR":
            def put(v):
                piv = V(0, -BALL, -HA + 0.008); wt = ramp(-v[:, 1], BALL - 0.016, BALL + 0.012); ws = ramp(v[:, 2], -0.015, 0.06); o = []
                for (J, R) in m.JR:
                    b = rx(-J["bend" + n]); q = mix(v, (v - piv) @ b.T + piv, wt[:, None]) * k; o.append(J["ankle" + n] + mix(q @ R["foot" + n].T, q @ R["shin" + n].T, ws[:, None]))
                o = np.array(o); o[..., 2] = np.maximum(o[..., 2], 0.0); return o       # soles give
            m.add(Part(put(P), T, paint, None, name="boot"), Part(put(Sp), St, sole, hard=40, name="sole"))

    def trousers(m, paint, target=330, shape=(0.088, 0.084, 0.084, 0.098), hem=0.045, cloth={}, seam=None):
        cl = legs_(m.fig, dict(r=shape, hem=hem))
        hold = lambda J, R: [(J["hip" + n], frame_of(J["hip" + n] - J["knee" + n], V(0, 1, 0.3))) for n in "LR"]
        film = drape(m.fig, cl, {**dict(legs=0.018, bend=14.0, fold=80.0, drag=1.0, wind=(0.1, 1.2, 0)), **cloth}, hold, 0.0)
        lo = Low(cl, film, target * 2); m.low_legs = lo
        a = Part(lo.P, lo.T, paint, lo.N, name="trousers"); a.cav = cavity(cl, film, lo); m.add(a)
        for s, g in cl.gg.items():
            m.add(lining(lo, g, [0, 4], plain((0.006, 0.006, 0.006), 0.9), draw=0.55))
            if seam:
                m.add(lo.seam(0 if s > 0 else 1, (9 if s > 0 else 27, 0), (9 if s > 0 else 27, g.shape[0] - 8), seam, 0.22))
        return lo

    def coat(m, c, cloth, paint, target=1900, inside=None):
        cl = coat(m.fig, c); J0, R0 = m.rest
        for b in c.get("belts", []):                            # drawn in at the waist
            r = int(np.searchsorted(cl.z, b[0])); g = cl.g
            for q in range(r - 1, r + 2):
                ids = set(cl.g[q].tolist()) ; e = np.isin(cl.edges[:, 0], list(ids)) & np.isin(cl.edges[:, 1], list(ids)); cl.rest[e] *= b[1]
        film = drape(m.fig, cl, cloth, lambda J, R: [(J["chest"], R["chest"])], c.get("thick", 0.012))
        lines = [(np.r_[l, l[:1]], 3.0) for l in cl.loops.values()]
        fixed = {int(cl.g[r, col]) for col, r in cl.cut.values()} | {int(g_[0, col]) for col, r in cl.cut.values() for g_ in (cl.g, cl.gl)}
        lo = Low(cl, film, target, lines, fixed); m.low = lo; m.cl = cl
        a = Part(lo.P, lo.T, paint, lo.N, name="coat"); a.cav = cavity(cl, film, lo); m.add(a)
        ins = inside or plain((0.008, 0.008, 0.009), 0.9)
        top = max([r for _, r in cl.cut.values()] + [0]); lev = [0, 5] if not top else [0, 6, top // 2 + 3, top + 4]
        m.add(lining(lo, cl.g, lev, ins, draw=0.21, last=cl.gl[0, 0]))
        for s in (1, -1):
            m.add(lining(lo, cl.sg[s][::-1], [0, 4], ins))
        return lo

    # -- on the coat
    def row(m, z): return float(np.interp(z, m.cl.z, np.arange(len(m.cl.z))))
    def col(m, a): return (a / 360 * m.cl.M) % m.cl.M           # degrees: 0 back, 90 left side, 180 front, 270 right side

    def buttons(m, places, r, paint, chart=0, off=0.007):
        P, N = m.low.on(chart, places, off); n = len(places); th = np.arange(6) * np.pi / 3; o, T = [], []
        up = unit(np.cross(N, V(1, 0.2, 0.1))); sd = np.cross(N, up)
        ring = P[:, :, None] + r * (np.cos(th)[None, None, :, None] * up[:, :, None] + np.sin(th)[None, None, :, None] * sd[:, :, None]); low = ring - N[:, :, None] * 0.006
        Q = np.concatenate([ring, low * 1.0, (P + N * 0.0015)[:, :, None]], 2).reshape(F, -1, 3)
        for i in range(n):
            for a in range(6):
                b = (a + 1) % 6; q = i * 13; T += [[q + 12, q + a, q + b], [q + a, q + 6 + a, q + 6 + b], [q + a, q + 6 + b, q + b]]
        T = np.array(T); a = Q[0]; f = np.cross(a[T[0, 1]] - a[T[0, 0]], a[T[0, 2]] - a[T[0, 0]])
        m.add(Part(Q, T if f @ N[0, 0] > 0 else T[:, ::-1], paint, hard=50, name="buttons"))

    def collar(m, paint, up=True, high=0.088, r0=0.080, open_=152, cols=18, target=None, flare=0.022, neck=0.0):
        k = m.k; a = np.radians(np.linspace(-open_, open_, cols)); t = np.abs(np.linspace(-1, 1, cols)); r0 = r0 + neck
        if up:
            prof = [(0.0, -0.012, 0), (0.006, 0.35, 0), (0.014, 0.72, 0), (flare, 1.0, 0)]
        else:
            prof = [(0.002, -0.01, 0), (0.007, 0.36, 0), (0.018, 0.42, 0), (0.034, 0.18, 0), (0.050, -0.34, 0)]
        out, inn = [], []
        for d, z, _ in prof:
            hz = high * (1 + 0.16 * t ** 2 + 0.05 * np.sin(a * 5 + 1)) if up else high * (1 + 0.55 * t ** 3)
            rr = r0 + d * (1 + (0.8 * t ** 2 if up else 0.5 * t ** 3)) + 0.004 * np.sin(a * 7 + z * 3) * z
            zz = z * hz if z > 0 else z * (high if not up else 1) * (1 + (1.2 * t ** 3 if not up else 0)); y = 0.012 + rr * np.cos(a); y = y - 0.02 * t ** 3 * (z > 0.2 or not up)
            out.append(np.stack([rr * 1.0 * np.sin(a), y, 0.248 - 0.012 * t ** 2 * 1.4 + zz], -1))
        O = np.array(out); n_, c_ = O.shape[:2]; f = strip((n_, c_)); Np = normals(O.reshape(-1, 3), f)
        if (Np[c_ // 2] @ V(0, 1, 0)) < 0 and up or (not up and Np[c_ // 2] @ V(0, 1, 0) > 0):
            f = f[:, ::-1]; Np = -Np
        if up:
            I = O.reshape(-1, 3) - Np * 0.006; P = np.concatenate([O.reshape(-1, 3), I]); n = n_ * c_
            b = np.r_[np.arange(c_) + (n_ - 1) * c_]; e = [[b[i], b[i + 1], b[i + 1] + n] for i in range(c_ - 1)] + [[b[i], b[i + 1] + n, b[i] + n] for i in range(c_ - 1)]
            sd = [[r * c_ + q, (r + 1) * c_ + q, (r + 1) * c_ + q + n] for r in range(n_ - 1) for q in (0, c_ - 1)] + [[r * c_ + q, (r + 1) * c_ + q + n, r * c_ + q + n] for r in range(n_ - 1) for q in (0, c_ - 1)]
            e = np.array(e); x = P[e[0]]; g = np.cross(x[1] - x[0], x[2] - x[0]); e = e if g[2] > 0 else e[:, ::-1]
            sd = np.array(sd); mid = c_ // 2
            for i, t_ in enumerate(sd):
                x = P[t_]; g = np.cross(x[1] - x[0], x[2] - x[0]); q = t_[0] % n % c_; o = P[t_[0]] - P[(t_[0] % n) + (1 if q == 0 else -1)]
                if g @ o < 0:
                    sd[i] = t_[::-1]
            T = np.concatenate([f, f[:, ::-1] + n, e, sd])
        else:
            P, T = O.reshape(-1, 3), f; q = Np
            T = np.concatenate([T, T[:, ::-1] + len(P)]); P = np.concatenate([P, P - Np * 0.007])
        P = P * k; J0, _ = m.rest; w = ramp(P[:, 2], 0.27 * k, 0.36 * k) * 0.35
        m.add(Part(m.two(P, ("chest", "chest"), ("head", "head"), w), T, paint, hard=70, name="collar"))

    def umbrella(m, n, lean, colours, r=0.52, high=0.60, deep=0.19, wood=(0.035, 0.018, 0.010), shift=0.0, ribs=8):
        """In hand n. lean: which way the stick points, in the body's frame."""
        k = 1.0; g = m.J("fist" + n); tt = np.r_[np.arange(24) / 24, np.arange(24) / 24]; wk = np.r_[np.ones(24), np.full(24, 0.25)]
        A = np.array([rz(0.6 * w * math.cos(2 * math.pi * t)) @ rx(1.6 * w * math.cos(2 * math.pi * 2 * (t - 0.18))) @ ry(1.3 * w * math.sin(2 * math.pi * t)) @ unit(V(*lean)) for t, w in zip(tt, wk)])
        m.hand(n, m.glove, grip=A); R = np.array([frame_of(a, V(0, 1, 0)) for a in A]); C, D = 4, 5
        ang = 2 * np.pi / ribs; sweep = math.radians(64); s_ = np.linspace(0.02, 1, D + 1); P, T, col, n0 = [], [], [], 0
        film = []
        for fr in range(F):
            P = []
            for i in range(ribs):
                for s in s_:
                    for u in np.linspace(0, 1, C):
                        b = 4 * u * (1 - u); q = s * (1 - 0.075 * b * ramp(s, 0.5, 1)); rad = r * math.sin(sweep * q) / math.sin(sweep); z = high - deep * (1 - math.cos(sweep * q)) / (1 - math.cos(sweep))
                        th = (i + u) * ang; ch = math.cos(ang / 2) / math.cos((u - 0.5) * ang); rad *= 1 - (1 - ch) * (0.55 + 0.45 * b)
                        fl = 0.007 * b * s ** 2 * wk[fr] * math.sin(2 * math.pi * (2 * tt[fr] + i * 0.37)) - 0.010 * b * s
                        P.append((rad * math.cos(th), rad * math.sin(th), z + fl))
            film.append(P)
        film = np.array(film); T = np.concatenate([strip((D + 1, C)) + i * (D + 1) * C for i in range(ribs)]); a = film[0]; q = np.cross(a[T[0, 1]] - a[T[0, 0]], a[T[0, 2]] - a[T[0, 0]])
        T = T if q[2] > 0 else T[:, ::-1]; world = lambda v: np.einsum("fij,fnj->fni", R, v) + g[:, None]
        N = normals(film, T); no = len(a)
        def paint(inner):
            def f(p, nn_, cav):
                i = np.arange(len(p)) // ((D + 1) * C); s = np.tile(np.repeat(s_, C), ribs); c = np.array([colours[j % len(colours)] for j in i], float)
                c = c * (0.55 if inner else 1.0) * (1 + 0.12 * noise(p, 6, 3))[:, None]; e = ramp(s, 0.93, 1.0)[:, None] * 0.35; return c * (1 - e), np.full(len(p), 0.55 if inner else 0.24), np.full(len(p), 0.1)
            return f
        nw = np.einsum("fij,fnj->fni", R, N)
        m.add(Part(world(film), T, paint(False), nw, name="canopy"), Part(world(film - N * 0.004), T[:, ::-1], paint(True), -nw, name="canopy inside"))
        # sticks
        steel, dark = plain((0.10, 0.10, 0.10), 0.3), plain(wood, 0.22)
        for i in range(ribs):
            v = []
            for s in (0.05, 0.55, 1.012):
                rad = r * math.sin(sweep * s) / math.sin(sweep); z = high - deep * (1 - math.cos(sweep * s)) / (1 - math.cos(sweep)) - 0.007; v.append((rad * math.cos(i * ang), rad * math.sin(i * ang), z))
            p, t = rod(v, 0.0024, 3); m.add(Part(move(p, R, g), t, steel, name="rib"))
            p, t = rod([(0.008 * math.cos(i * ang), 0.008 * math.sin(i * ang), high - 0.20), tuple(np.array(v[1]) * 0.98)], 0.0018, 3); m.add(Part(move(p, R, g), t, steel, name="stretcher"))
        p, t = rod([(0, 0, -0.07), (0, 0, high + 0.002)], 0.0055, 5); m.add(Part(move(p, R, g), t, steel, name="stick"))
        p, t = rod([(0, 0, high - 0.006), (0, 0, high + 0.012), (0, 0, high + 0.055)], [0.018, 0.009, 0.004], 6); m.add(Part(move(p, R, g), t, dark, name="ferrule"))
        hk = [(0, 0, 0.055), (0, 0, -0.085)] + [(0, 0.028 * (1 - math.cos(a)), -0.085 - 0.030 * math.sin(a)) for a in np.linspace(0.5, math.pi * 1.05, 6)]
        p, t = rod(hk, 0.0115, 6); m.add(Part(move(p, R, g), t, dark, name="handle"))

    def shell(m, f, lo, hi, h, target, paint, follow=(-0.06, -0.16), name="hood"):
        """A solid worn on the head whose lower part follows the shoulders."""
        P, T, N = solid(f, lo, hi, h); keep, T, _, _ = thin(P, T, target); P = P[keep] * m.k
        w = ramp(P[:, 2], follow[0] * m.k, follow[1] * m.k); Q = m.two(P, ("head", "head"), ("chest", "chest"), w); m.add(Part(Q, T, paint, None, hard=62, name=name))


def cavity(cl, film, lo, gain=9.0):
    """Folds: how sunken each kept point is, averaged over the walk."""
    P = film[::6]; e = cl.edges[cl.kind == 0]; q = P.copy()
    for _ in range(10):
        a = np.zeros_like(q); d = np.bincount(e.ravel(), minlength=cl.n)[None, :, None]; np.add.at(a, (slice(None), e[:, 0]), q[:, e[:, 1]]); np.add.at(a, (slice(None), e[:, 1]), q[:, e[:, 0]]); q = 0.5 * q + 0.5 * a / d
    c = ((q - P) * lo.hiN[::6]).sum(-1).mean(0); return np.clip(c[lo.keep] * gain * 4, -0.25, 0.45)


def lining(lo, g, levels, paint, draw=0.32, last=None):
    """The turned-in inside of an open end: a hem has thickness and is dark within. g: point numbers, edge first; levels: which rows.
    It hangs from the very points the thinned hem kept, so the two never part. last: the far side of a slit."""
    film, N = lo.film, lo.hiN; kept = set(lo.keep.tolist()); cols = [i for i in range(g.shape[1]) if int(g[0][i]) in kept]; edge = [int(g[0][i]) for i in cols]
    if last is not None and int(last) in kept and int(last) != edge[0]:
        cols.append(0); edge.append(int(last))
    c = len(cols); rows = [mix(film[:, edge], film[:, edge].mean(1, keepdims=True), draw * 0.12)]
    for i, r in enumerate(levels[1:]):
        ids = g[r][cols]; ids = np.where(ids < 0, g[r - 1][cols], ids); q = film[:, ids]; rows.append(mix(q, q.mean(1, keepdims=True), draw))
    n = len(rows); a = (n - 1) * c; Q = np.concatenate(rows + [rows[-1].mean(1, keepdims=True)], 1)
    T = np.concatenate([strip((n, c), True), np.stack([a + np.arange(c), a + (np.arange(c) + 1) % c, np.full(c, n * c)], 1)]); x = Q[0]
    side = T[:-c]; q = np.cross(x[side[:, 1]] - x[side[:, 0]], x[side[:, 2]] - x[side[:, 0]]); d = (q * (x[side].mean(1) - x[:n * c].mean(0))).sum(); T[:-c] = side[:, ::-1] if d > 0 else side
    fan = T[-c:]; b = np.cross(x[fan[:, 1]] - x[fan[:, 0]], x[fan[:, 2]] - x[fan[:, 0]]).sum(0); way = rows[0][0].mean(0) - rows[-1][0].mean(0); T[-c:] = fan[:, ::-1] if b @ way < 0 else fan
    return [Part(Q, T, paint, hard=60, name="lining")]


# ---------------------------------------------------------------- the people
BLACK = plain((0.012, 0.012, 0.013), 0.32, blot=0.2, wet=0.12)
SOLE = plain((0.010, 0.009, 0.008), 0.6)
HORN = plain((0.030, 0.018, 0.010), 0.25)
DARK_TROUSER = dict(dry=0.75, wet=0.42, sheen=0.3, soak=0.4, splash=1.1)


def flaps(m, z, a, paint, wide=0.17, tall=0.055, tilt=0.0, sides=(1, -1)):
    """Pocket flaps either side of the front."""
    out = []
    for s in sides:
        mid = m.col(180 - s * a); r = m.row(z); w = wide / 2 / 0.0165 * 0.95; h = tall / 0.0165
        sh = (lambda q, s=s, mid=mid: np.stack([q[..., 0], q[..., 1] + tilt * s * (q[..., 0] - mid)], -1)) if tilt else None
        out += m.low.patch(0, (mid - w, mid + w), (r - h, r), 3, 1, paint, 0.008, (0.004, 0), shape=sh, name="flap")
    return out


def placket(m, z0, z1, paint, half=2.2, seam=None):
    out = m.low.patch(0, (m.cl.M / 2 - half, m.cl.M / 2 + half * 0.4), (m.row(z0), m.row(z1)), 1, 14, paint, 0.006, name="placket"); return out


def cuffs(m, paint, at=5, wide=2.2, off=0.007):
    out = []
    for s, ch in ((1, 1), (-1, 2)):
        nr = m.cl.sg[s].shape[0] - 1; out += m.low.patch(ch, (0, m.cl.wrap[ch]), (nr - at - wide, nr - at), 12, 1, paint, off, close=True, name="cuff strap")
    return out


def armholes(m, paint):
    """The seams where the sleeves are set in."""
    out = []
    for s, ch in ((1, 1), (-1, 2)):
        L_ = m.cl.wrap[ch]
        out.append(m.low.seam(ch, (0, 0.5), (L_ - 0.01, 0.5), paint, 0.14, 0.002, "armhole"))
    return out


def mackintosh():
    """A long raincoat, black umbrella up."""
    fig = dict(name="raincoat umbrella", H=1.78, stride=1.46, lean=6, hunch=13, nod=12, sh=0.186, armL=("swing", 20, 3, 24, 13), armR=("chest", (-0.125, -0.265, 0.005), (-0.8, 0.5, -0.9)), raiseR=0.012)
    m = Make(fig); m.glove = BLACK; k = m.k
    base = (0.27, 0.205, 0.105); cl_ = cloth_paint(base, dry=0.42, wet=0.16, sheen=0.05, soak=0.5, dark=0.42); seam = plain((0.10, 0.075, 0.04), 0.4)
    m.trousers(cloth_paint((0.030, 0.032, 0.040), **DARK_TROUSER))
    m.boots(BLACK, SOLE)
    lo = m.coat(dict(hem=0.46, rows=[(0.46, 0.325, 0.275, 0.0), (0.95, 0.248, 0.188, 0.005), (1.12, 0.222, 0.160, 0.0)], ease=0.010, sleeve=(0.094, 0.074, 0.054), slits=dict(back=0.80)), dict(bend=22, fold=130), cl_, 1500)
    m.add(placket(m, 0.55, 1.50, cl_), flaps(m, 0.93, 48, cl_, tilt=0.12), m.low.seam(0, (0, m.row(0.81)), (0, m.row(1.265)), seam), armholes(m, seam), cuffs(m, cl_))
    m.add(m.low.patch(0, (m.col(-62), m.col(-62) + m.cl.M * 124 / 360), (m.row(1.27), m.row(1.47)), 9, 3, cl_, 0.010, (0.010, 0), name="storm flap"))
    m.collar(cl_, high=0.080); m.head(skin(0.38)); m.hand("L", skin(0.8))
    hair(m, (0.010, 0.007, 0.005)); m.umbrella("R", (0.075, 0.27, 1.0), [(0.012, 0.012, 0.014)], r=0.53, high=0.66)
    return m


def hair(m, tone, long=0.0, bun=False, target=200):
    def f(p):
        d = egg(p, (0, 0.021, 0.024), (0.088, 0.106, 0.107)); d = join(d, egg(p, (0, 0.045, -0.04), (0.074, 0.068, 0.072)), 0.03)
        if long:
            d = join(d, egg(p, (0, 0.050, -0.09), (0.082, 0.056, 0.10 + long)), 0.03)
        if bun:
            d = join(d, egg(p, (0, 0.118, 0.045), (0.040, 0.036, 0.038)), 0.01)
        d = d + 0.0022 * np.sin(p[..., 0] * 210 + 9 * np.sin(p[..., 2] * 25))
        face = -p[..., 1] - 0.028 + 0.55 * np.maximum(p[..., 2] - 0.045, 0) * -1.6; return np.maximum(d, face)
    P, T, N = solid(f, (-0.11, -0.13, -0.25), (0.11, 0.18, 0.15), 0.0085); keep, T, _, _ = thin(P, T, target); P, N = P[keep] * m.k, N[keep]; w = ramp(P[:, 2], -0.08 * m.k, -0.18 * m.k)
    m.add(Part(m.two(P, ("head", "head"), ("chest", "chest"), w), T, plain(tone, 0.38, 0.1, 0.25), None, name="hair"))


def parka():
    """Hood up, hands deep in the pockets."""
    fig = dict(name="hooded parka", H=1.76, stride=1.44, lean=8, hunch=17, nod=20, sh=0.188, twist=7, armL=("pelvis", (0.205, -0.125, 0.050), (0.9, 1.0, 0.1)), armR=("pelvis", (-0.205, -0.125, 0.050), (-0.9, 1.0, 0.1)), raiseL=0.02, raiseR=0.02)
    m = Make(fig); base = (0.060, 0.066, 0.036); p_ = cloth_paint(base, dry=0.68, wet=0.30, sheen=0.25, soak=0.6); seam = plain((0.018, 0.020, 0.012), 0.6)
    m.trousers(cloth_paint((0.028, 0.045, 0.085), dry=0.85, wet=0.5, sheen=0.3, soak=0.45, splash=1.1), shape=(0.083, 0.082, 0.088, 0.104)); m.boots(plain((0.055, 0.032, 0.016), 0.5, blot=0.3, wet=0.2), SOLE, shaft=0.12)
    m.coat(dict(hem=0.74, rows=[(0.74, 0.262, 0.215, 0.005), (0.95, 0.262, 0.205, 0.005), (1.08, 0.240, 0.180, 0.0), (1.20, 0.245, 0.180, 0.0)], ease=0.028, sleeve=(0.104, 0.084, 0.060), long=0.03, belts=[(1.06, 0.88)], neck=0.012, slits=dict(back=0.82)), dict(bend=12, fold=60, body=0.03, arms=0.022, legs=0.03), p_)
    m.add(placket(m, 0.78, 1.50, p_, 2.6), flaps(m, 1.02, 58, p_, 0.17, 0.06), armholes(m, seam), m.low.seam(0, (m.col(-88), m.row(1.055)), (m.col(-88) + m.cl.M * 0.97, m.row(1.055)), seam, 0.3), m.low.seam(0, (m.col(-55), m.row(1.36)), (m.col(-55) + m.cl.M * 110 / 360, m.row(1.36)), seam, 0.3))
    m.head(skin(0.30), 150); hood(m, p_, fur=(0.12, 0.095, 0.065))
    return m


def hood(m, paint, fur=None, big=1.0, target=760):
    def outer(p):
        d = egg(p, (0, 0.012, 0.026), (0.121 * big, 0.152 * big, 0.136 * big)); d = join(d, egg(p, (0, 0.105, 0.055), (0.052, 0.085, 0.070)), 0.07)
        d = join(d, egg(p, (0, 0.026, -0.140), (0.142, 0.108, 0.100)), 0.07)
        lx = np.abs(p[..., 0]); back = ramp(p[..., 1], -0.05, 0.06)
        d = d + 0.0060 * np.sin(46 * p[..., 2] + 30 * p[..., 1] + 26 * lx) * back * ramp(-p[..., 2], -0.03, 0.05) + 0.004 * np.sin(24 * p[..., 2] - 34 * lx + 1) * back
        return d - 0.0050 * np.exp(-(lx / 0.007) ** 2) * back * ramp(p[..., 2], -0.10, -0.05)
    def f(p):
        o = outer(p); plane = p[..., 1] + 0.108 + 0.20 * (p[..., 2] - 0.02); d = np.maximum(o, -plane)
        if fur is not None:
            r = np.sqrt((o + 0.006) ** 2 + (plane - 0.004) ** 2); d = join(d, r - 0.017 - 0.0035 * np.sin(p[..., 2] * 160) * np.sin(p[..., 0] * 170 + 1), 0.006)
        d = carve(d, egg(p, (0, -0.080, -0.004), (0.080, 0.100, 0.104)), 0.008)
        return np.maximum(d, -0.19 - p[..., 2])
    def pt(p, n, cav):
        c, r, s = paint(p, n, cav)
        if fur is not None:
            J, R = m.JR[0]; q = (p - np.array([j["head"] for j, _ in m.JR[:24]]).mean(0)) @ R["head"] / m.k; e = ramp(-(q[:, 1] + 0.088 + 0.20 * (q[:, 2] - 0.02)), -0.004, 0.008)[:, None]; hole = ((q / V(0.074, 1, 0.096)) ** 2 @ V(1, 0, 1) < 1) & (q[:, 1] < -0.02)
            c = c * (1 - e) + V(*fur) * e * (0.8 + 0.5 * noise(p, 60, 2))[:, None]; r = r * (1 - e[:, 0]) + 0.85 * e[:, 0]; s = s * (1 - e[:, 0]) + 0.6 * e[:, 0]; c = np.where(hole[:, None], V(0.010, 0.008, 0.007), c)
        return c, r, s
    m.shell(f, (-0.18, -0.16, -0.23), (0.18, 0.23, 0.19), 0.0085, target, pt)


def trench():
    """Belted trench coat, collar up, hat down."""
    fig = dict(name="trench coat and hat", H=1.82, stride=1.50, lean=7, hunch=12, nod=15, sh=0.194, armL=("swing", 21, 3, 26, 13), armR=("pelvis", (-0.235, -0.095, 0.045), (-0.8, 1.0, 0.1)), raiseR=0.01)
    m = Make(fig); base = (0.185, 0.135, 0.080); p_ = cloth_paint(base, dry=0.70, wet=0.30, sheen=0.2, soak=0.55, dark=0.5); seam = plain((0.060, 0.043, 0.026), 0.6); m.glove = BLACK
    m.trousers(cloth_paint((0.020, 0.020, 0.023), **DARK_TROUSER)); m.boots(BLACK, SOLE, shaft=0.04)
    m.coat(dict(hem=0.48, rows=[(0.48, 0.330, 0.275, 0.0), (0.95, 0.245, 0.185, 0.005), (1.10, 0.215, 0.152, 0.0), (1.2, 0.222, 0.155, 0)], ease=0.012, sleeve=(0.096, 0.077, 0.057), belts=[(1.10, 0.86)], slits=dict(back=0.86)), dict(bend=22, fold=130), p_, 1840)
    r = m.row(1.10); M = m.cl.M
    m.add(m.low.patch(0, (0, M), (r - 1.5, r + 1.5), 26, 1, p_, 0.010, close=True, name="belt"), m.low.patch(0, (M / 2 - 2.2, M / 2 + 0.6), (r - 1.9, r + 1.9), 1, 1, HORN, 0.017, name="buckle"), m.low.patch(0, (M / 2 - 5.0, M / 2 - 2.4), (r - 13, r - 1.4), 1, 4, p_, 0.012, (0.010, 0), name="belt end"))
    m.add(m.low.patch(0, (m.col(-64), m.col(-64) + M * 128 / 360), (m.row(1.24), m.row(1.47)), 9, 3, p_, 0.010, (0.012, 0), name="storm flap"), flaps(m, 0.95, 50, p_, 0.05, 0.17, 0.0), cuffs(m, p_), armholes(m, seam), m.low.seam(0, (0, m.row(0.87)), (0, r - 1.8), seam), m.low.seam(0, (M / 2 + 4.5, 1), (M / 2 + 4.5, r - 1.8), seam))
    q = [(M / 2 + d, m.row(z)) for z in (1.00, 1.17, 1.29) for d in (-5.5, 3.2)]; m.buttons(q, 0.013, HORN)
    m.collar(p_, high=0.082, open_=152, flare=0.030, cols=16); m.head(skin(0.35), 200); hair(m, (0.012, 0.009, 0.007), target=130); m.hand("L", BLACK); hat(m, cloth_paint((0.032, 0.026, 0.021), dry=0.7, wet=0.4, soak=0.7, splash=0))
    return m


def hat(m, paint):
    c = 18; a = 2 * np.pi * np.arange(c) / c; s, co = np.sin(a), np.cos(a)       # 0 at the back
    front = ramp(-co, 0.2, 1.0)
    prof = [(0.05, 0.078, "t"), (0.45, 0.074, "t"), (0.86, 0.100, "t"), (1.0, 0.088, "s"), (1.06, 0.035, "s"), (1.09, 0.004, "s"), (1.10, -0.001, "b"), (1.38, -0.004, "b"), (1.66, 0.002, "b"), (1.67, -0.002, "u"), (1.38, -0.009, "u"), (1.02, -0.008, "u"), (0.9, 0.02, "u")]
    rows = []
    for r, z, kind in prof:
        x, y = 0.083 * r * s, 0.004 + 0.104 * r * co; zz = np.full(c, z)
        if kind in "ts":
            pinch = front * np.exp(-((np.abs(s) - 0.55) / 0.35) ** 2) * ramp(z, 0.03, 0.085); x = x * (1 - 0.22 * pinch); zz = zz + 0.010 * (-co) * (z > 0.05) - 0.010 * pinch
            y = y * (1 + 0.0 * z)
        else:
            w = max(0, (r - 1.1) / 0.56); zz = zz + 0.026 * w ** 1.6 * np.abs(s) ** 2 * 1.0 - 0.020 * w * np.maximum(-co, 0) ** 1.5 + 0.010 * w * np.maximum(co, 0); y = y * (1 - 0.0 * w)
        rows.append(np.stack([x, y, zz], -1))
    P = np.concatenate(rows); n = len(prof); T = strip((n, c), True); mid = np.array([[0, 0.004, 0.0775]]); P = np.concatenate([P, mid]); q = P[T[0]]
    T = np.concatenate([T, np.stack([np.arange(c), (np.arange(c) + 1) % c, np.full(c, n * c)], 1)[:, ::-1]])
    x = P[T]; g = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]); T = T if g[4 * c * 2 + 1] @ (x[4 * c * 2 + 1].mean(0) - V(0, 0, 0.03)) > 0 else T[:, ::-1]
    x = P[T[-c:]]; g = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
    if g[0][2] < 0:
        T[-c:] = T[-c:, ::-1]
    P = (P @ rx(7).T + V(0, 0.004, 0.052)) * m.k
    def pt(p, nn_, cav):
        cc, r, sh = paint(p, nn_, cav); i = np.minimum(np.arange(len(p)), 10 ** 9); return cc, r, sh
    m.add(hard(P, T, m.R("head"), m.J("head"), pt, 50, "hat"))
    band = np.concatenate([np.stack([0.083 * r * s, 0.004 + 0.104 * r * co, np.full(c, z)], -1) for r, z in ((1.075, 0.030), (1.105, 0.003))]); T = strip((2, c), True); band = (band @ rx(7).T + V(0, 0.004, 0.052)) * m.k * V(1.012, 1.012, 1)
    x = band[T[0]]; T = T if np.cross(x[1] - x[0], x[2] - x[0]) @ (x[0] - V(0, 0, x[0][2])) > 0 else T[:, ::-1]; m.add(hard(band, T, m.R("head"), m.J("head"), plain((0.008, 0.008, 0.008), 0.35), 60, "hat band"))


def headscarf():
    """Wool coat, scarf tied over the hair, one hand at the throat, a full shopping bag in the other."""
    fig = dict(name="headscarf and shopping bag", H=1.64, stride=1.33, lean=9, hunch=17, nod=17, sh=0.170, wide=0.055, twist=4.5, girth=1.06, armL=("swing", 9, 4, 8, 17), armR=("chest", (-0.045, -0.175, 0.135), (-0.9, -0.1, -0.8)))
    m = Make(fig); k = m.k; base = (0.120, 0.022, 0.022); p_ = cloth_paint(base, dry=0.85, wet=0.48, sheen=0.7, soak=0.55); seam = plain((0.040, 0.008, 0.008), 0.7); m.glove = BLACK
    stocking = cloth_paint((0.018, 0.015, 0.015), dry=0.6, wet=0.4, soak=0.3); m.trousers(stocking, 150, shape=(0.052, 0.052, 0.066, 0.085), hem=0.285, cloth=dict(bend=60, fold=200, stretch=0.01, legs=0.0)); m.boots(plain((0.022, 0.012, 0.008), 0.35, blot=0.25, wet=0.15), SOLE, 230, shaft=0.27, slim=0.88)
    m.coat(dict(hem=0.50, rows=[(0.50, 0.320, 0.275, 0.0), (0.95, 0.255, 0.200, 0.005), (1.12, 0.215, 0.165, 0.0)], ease=0.010, sleeve=(0.092, 0.072, 0.054), long=0.0, slits=dict(back=0.68)), dict(bend=26, fold=150, legs=0.012), p_)
    m.add(placket(m, 0.56, 1.48, p_), flaps(m, 0.95, 46, p_), armholes(m, seam), m.low.seam(0, (0, m.row(0.69)), (0, m.row(1.50)), seam)); M = m.cl.M; m.buttons([(M / 2 - 1, m.row(z)) for z in (0.86, 1.00, 1.14, 1.28)], 0.015, HORN)
    m.collar(p_, up=False, high=0.075); m.head(skin(0.40), 160); m.hand("R", BLACK); scarf_head(m); bag(m)
    return m


def scarf_head(m):
    base = V(0.34, 0.27, 0.18); band = V(0.030, 0.045, 0.110)
    def f(p):
        d = egg(p, (0, 0.022, 0.026), (0.092, 0.112, 0.110)); d = join(d, egg(p, (0, 0.085, 0.0), (0.062, 0.060, 0.062)), 0.05); d = join(d, egg(p, (0, -0.006, -0.085), (0.062, 0.078, 0.045)), 0.04)
        d = d + 0.0035 * np.sin(38 * p[..., 1] + 60 * p[..., 2] + 5) * ramp(-p[..., 2], -0.06, 0.05)
        plane = p[..., 1] + 0.052 + 0.10 * p[..., 2] - 0.55 * np.maximum(-0.055 - p[..., 2], 0) * -1.0; d = np.maximum(d, -(plane + 0.10 * ramp(-p[..., 2], 0.062, 0.095)))
        tail = np.maximum(np.maximum(np.abs(p[..., 1] - 0.112 - 0.30 * (-0.05 - p[..., 2])) - 0.006, np.abs(p[..., 0]) - 0.62 * (p[..., 2] + 0.225)), p[..., 2] - 0.0); d = join(d, tail, 0.02)
        knot = np.minimum(egg(p, (0, -0.082, -0.108), (0.020, 0.018, 0.017)), np.minimum(cone(p, (0.004, -0.086, -0.11), (0.030, -0.098, -0.175), 0.010, 0.014), cone(p, (-0.004, -0.086, -0.11), (-0.022, -0.100, -0.170), 0.010, 0.014))); return join(d, knot, 0.012)
    wet = cloth_paint((1, 1, 1), dry=0.6, wet=0.3, sheen=0.2, soak=0.6, splash=0)
    def pt(p, n, cav):
        w, r, s = wet(p, n, cav); J = np.array([j["head"] for j, _ in m.JR[:24]]).mean(0); q = (p - J) @ m.JR[0][1]["head"] / m.k; e = ramp(-q[:, 1] - 0.10 * q[:, 2], 0.012, 0.034) * (q[:, 2] > -0.07) + ramp(-q[:, 2], 0.115, 0.14) * (q[:, 1] > 0.05) + (q[:, 1] < -0.066) * (q[:, 2] < -0.088)
        dots = ramp(noise(q, 34, 5, 1), 0.10, 0.35) * 0.75; t = np.clip(e + dots, 0, 1)[:, None]; return w * (base * (1 - t) + band * t), r, s
    m.shell(f, (-0.14, -0.13, -0.24), (0.14, 0.20, 0.16), 0.0085, 560, pt, follow=(-0.10, -0.20), name="headscarf")


def bag(m, n="L"):
    g = m.J("fist" + n); s = 1 if n == "L" else -1; k = 1.0; tt = np.r_[np.arange(24) / 24, np.arange(24) / 24]; wk = np.r_[np.ones(24), np.full(24, 0.12)]
    R = np.array([rz(s * 6) @ rx(7.5 * w * math.cos(2 * math.pi * (t + 0.33))) @ ry(s * (2 + 1.8 * w * math.cos(2 * math.pi * 2 * (t - 0.1)))) for t, w in zip(tt, wk)])
    # a cloth bag with weight in it: sides belly out, corners pull
    ny, nz = 7, 6; W_, H_, D_ = 0.36, 0.36, 0.16; top = -0.20; P, uvn = [], []
    ring = [(-0.5, y) for y in np.linspace(-0.5, 0.5, 5)][:-1] + [(x, 0.5) for x in np.linspace(-0.5, 0.5, 4)][:-1] + [(0.5, y) for y in np.linspace(0.5, -0.5, 5)][:-1] + [(x, -0.5) for x in np.linspace(0.5, -0.5, 4)][:-1]; ring = np.array(ring)
    for j in range(nz + 1):
        v = j / nz; bulge = 1 + 0.16 * math.sin(math.pi * min(1, (1 - v) * 1.15)) ; th = D_ * mix(0.92, 0.55, v ** 2) * bulge; ln = W_ * mix(0.90, 1.0, v) * (1 + 0.03 * math.sin(math.pi * v)); z = top - H_ + H_ * v
        x = ring[:, 0] * th * (1 - 0.25 * (np.abs(ring[:, 1]) > 0.49)); y = ring[:, 1] * ln; zz = z + 0.018 * (np.abs(ring[:, 1]) * 2) ** 2 * (1 if v < 0.05 else 0) - 0.022 * (1 - (np.abs(ring[:, 1]) * 2) ** 2) * (v > 0.95); P.append(np.stack([x, y, zz + 0 * x], -1))
    P = np.concatenate(P); P = P + unit(P * V(1, 1, 0)) * (0.006 * noise(P, 16, 3))[:, None]; c = len(ring); T = strip((nz + 1, c), True); b = P[:c].mean(0) - V(0, 0, 0.004); t = P[nz * c:].mean(0) - V(0, 0, 0.05); P = np.concatenate([P, [b, t]]); i = np.arange(c); j = (i + 1) % c
    T = np.concatenate([T, np.stack([i, j, np.full(c, (nz + 1) * c)], 1), np.stack([nz * c + i, nz * c + j, np.full(c, (nz + 1) * c + 1)], 1)]); x = P[T]; q = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]); cen = V(0, 0, top - H_ / 2); f = (q * (x.mean(1) - cen)).sum(1) < 0; T[f] = T[f][:, ::-1]
    can = cloth_paint((0.30, 0.255, 0.18), dry=0.85, wet=0.5, sheen=0.3, soak=0.5, splash=0.3)
    def pt(p, nn_, cav):
        cc, r, sh = can(p, nn_, cav); z = np.array(p[:, 2]); w = ramp(z, z.min() + 0.10, z.min()) * 0.4; e = (np.abs(z - (z.min() + 0.215)) < 0.045)[:, None]; return cc * (1 - w)[:, None] * np.where(e, V(0.16, 0.24, 0.20), 1), r, sh
    m.add(hard(P, T, R, g, pt, 42, "bag"))
    for x in (-0.045, 0.045):
        path = [(x, -0.10, top - 0.03), (x * 0.9, -0.085, top + 0.05), (x * 0.4, -0.040, -0.025), (x * 0.12, 0, -0.004), (x * 0.4, 0.040, -0.025), (x * 0.9, 0.085, top + 0.05), (x, 0.10, top - 0.03)]; p, t = rod(path, 0.0065, 4); m.add(Part(move(p, R, g), t, can, name="handle"))
    # what sticks out of it
    p, t = rod([(0.01, 0.07, top - 0.10), (0.005, 0.085, top + 0.02), (0.0, 0.105, top + 0.13)], [0.026, 0.028, 0.017], 7); m.add(Part(move(p, R, g), t, plain((0.20, 0.10, 0.035), 0.7), name="loaf"))
    p, t = rod([(-0.01, -0.05, top - 0.09), (-0.01, -0.055, top + 0.03)], [0.045, 0.036], 7); m.add(Part(move(p, R, g), t, plain((0.035, 0.09, 0.025), 0.5, blot=0.6), name="greens"))


def docker():
    """Dock worker: donkey jacket with leather shoulders, watch cap, duffel on his back."""
    fig = dict(name="dock worker with duffel", H=1.84, stride=1.52, lean=10, hunch=13, nod=13, sh=0.205, girth=1.09, wide=0.072, armL=("swing", 23, 4, 24, 14), armR=("chest", (-0.150, -0.215, 0.050), (-0.8, -0.1, -1.0)), raiseR=0.012)
    axis = unit(V(-0.42, 0.10, 0.90)); cen = V(0.015, 0.285, -0.035)
    fig["bag_cap"] = lambda J, R, k: (J["chest"] + R["chest"] @ ((cen - axis * 0.19) * k), J["chest"] + R["chest"] @ ((cen + axis * 0.19) * k), 0.128 * k)
    m = Make(fig); k = m.k; p_ = cloth_paint((0.020, 0.024, 0.036), dry=0.88, wet=0.5, sheen=0.6, soak=0.55); lea = plain((0.016, 0.013, 0.011), 0.42, blot=0.25, wet=0.25); seam = plain((0.008, 0.009, 0.013), 0.8); m.glove = skin(0.8)
    m.trousers(cloth_paint((0.045, 0.047, 0.050), dry=0.85, wet=0.5, sheen=0.3, soak=0.5, splash=1.1), shape=(0.090, 0.088, 0.092, 0.112), hem=0.06); m.boots(plain((0.060, 0.034, 0.015), 0.5, blot=0.35, wet=0.2), SOLE, shaft=0.14, slim=1.05)
    m.coat(dict(hem=0.745, rows=[(0.745, 0.264, 0.208, 0.008), (0.95, 0.255, 0.195, 0.005), (1.10, 0.240, 0.172, 0.0)], ease=0.018, sleeve=(0.104, 0.083, 0.061), slits={}), dict(bend=26, fold=150, body=0.02, arms=0.016, legs=0.03), p_, 1430)
    M = m.cl.M
    m.add(placket(m, 0.76, 1.49, p_), flaps(m, 0.97, 50, p_, 0.18, 0.06), armholes(m, seam), m.low.patch(0, (m.col(-66), m.col(-66) + M * 132 / 360), (m.row(1.33), m.row(1.485)), 9, 2, lea, 0.005, name="yoke")); m.buttons([(M / 2 - 1, m.row(z)) for z in (0.93, 1.08, 1.23)], 0.014, HORN)
    m.collar(p_, up=True, high=0.082, open_=150, flare=0.036); m.head(skin(0.35), 170); muffler(m, (0.050, 0.050, 0.052), 300, 0.034); m.hand("L", skin(0.8), 190); m.hand("R", skin(0.8), 150); cap(m); duffel(m, axis, cen)
    return m


def cap(m):
    c = 22; a = 2 * np.pi * np.arange(c) / c; s, co = np.sin(a), np.cos(a); rib = 1 + 0.012 * (np.arange(c) % 2); prof = [(0.92, -0.012), (1.05, -0.016), (1.085, 0.008), (1.07, 0.036), (1.00, 0.040), (0.99, 0.060), (0.86, 0.095), (0.60, 0.122), (0.28, 0.134)]
    P = np.concatenate([np.stack([0.083 * r * s * rib, 0.010 + 0.102 * r * co * rib + 0.10 * max(z - 0.05, 0) , z + 0.010 * -co * (z < 0.05) + 0.0 * s], -1) for r, z in prof] + [[[0, 0.018, 0.136]]]); n = len(prof); T = np.concatenate([strip((n, c), True), np.stack([(n - 1) * c + np.arange(c), (n - 1) * c + (np.arange(c) + 1) % c, np.full(c, n * c)], 1)])
    x = P[T]; g = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]); T = T if g[5 * c * 2] @ x[5 * c * 2].mean(0) > 0 else T[:, ::-1]
    m.add(hard((P @ rx(-9).T + V(0, 0.006, 0.020)) * m.k, T, m.R("head"), m.J("head"), cloth_paint((0.060, 0.020, 0.014), dry=0.9, wet=0.6, sheen=0.7, soak=0.6, splash=0, grain=0.2), 75, "cap"))


def duffel(m, axis, cen):
    k = m.k; tt = np.r_[np.arange(24) / 24, np.arange(24) / 24]; wk = np.r_[np.ones(24), np.full(24, 0.15)]; Rb = frame_of(axis, V(0, 1, 0)); c = 20; a = 2 * np.pi * np.arange(c) / c; rows = []
    def ring(r, z, i=2.0, c=c, a=a):
        up = ramp(z, 0.04, 0.24); rr = 0.140 * r * (1 + 0.075 * np.sin(2 * a + 5 * z + 1) + 0.055 * np.sin(3 * a - 13 * z) + 0.10 * up * np.sin(6 * a + 1.5) + 0.05 * (i % 2 - 0.5) * np.sin(4 * a + i))
        return np.stack([rr * np.sin(a) + 0.030 * math.sin(3.4 * z + 0.6), rr * np.cos(a) * 0.86 + 0.028 * math.cos(5 * z), z + 0.016 * np.sin(2 * a + 1 + i) * min(r, 0.8) - 0.030 * up * np.cos(a)], -1)
    prof = [(0.02, -0.318), (0.62, -0.330), (0.90, -0.312), (1.05, -0.262), (1.10, -0.18), (1.02, -0.09), (1.06, 0.01), (0.94, 0.09), (0.88, 0.16), (0.66, 0.222), (0.36, 0.258), (0.20, 0.280), (0.30, 0.306), (0.42, 0.322), (0.02, 0.292)]
    for i, (r, z) in enumerate(prof):
        rows.append(ring(r, z, i))
    P = np.concatenate(rows); T = strip((len(prof), c), True); x = P[T]; g = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]); i = 5 * c * 2; T = T if g[i] @ (x[i].mean(0) * V(1, 1, 0)) > 0 else T[:, ::-1]
    R = np.array([r @ rx(1.8 * w * math.cos(2 * math.pi * 2 * (t - 0.1))) @ ry(1.6 * w * math.cos(2 * math.pi * (t - 0.1))) @ Rb for r, t, w in zip(m.R("chest"), tt, wk)]); o = m.J("chest") + np.einsum("fij,j->fi", m.R("chest"), cen * k)
    can = cloth_paint((0.060, 0.060, 0.038), dry=0.85, wet=0.45, sheen=0.3, soak=0.6, splash=0)
    m.add(hard(P * k, T, R, o, can, 65, "duffel"))
    web = plain((0.060, 0.055, 0.036), 0.6)
    for i, z in ((3, -0.262), (7, 0.09)):
        r = prof[i][0]; b = np.concatenate([ring(r * 1.045, z, i) + V(0, 0, d) for d in (-0.012, 0.012)]); t = strip((2, c), True); x = b[t[0]]; t = t if np.cross(x[1] - x[0], x[2] - x[0]) @ (x[0] * V(1, 1, 0)) > 0 else t[:, ::-1]; m.add(hard(b * k, t, R, o, web, 60, "webbing"))
    # the strap: off the top of the bag, over the shoulder, through the hand, back under the arm
    M = m.cl.M; q = [(m.col(338), m.row(1.38)), (m.col(318), m.row(1.462)), (m.col(272), m.row(1.500)), (m.col(228), m.row(1.485)), (m.col(222), m.row(1.38)), (m.col(226), m.row(1.27)), (m.col(238), m.row(1.18)), (m.col(262), m.row(1.10)), (m.col(300), m.row(1.07)), (m.col(345), m.row(1.05))]; q = np.array(q)
    s = np.linspace(0, len(q) - 1, 34); u = np.stack([np.interp(s, np.arange(len(q)), q[:, i]) for i in (0, 1)], -1)
    for _ in range(3):
        u[1:-1] = (u[:-2] + 2 * u[1:-1] + u[2:]) / 4
    A, N = m.low.on(0, u, 0.013)
    for _ in range(2):
        A[:, 1:-1] = (A[:, :-2] + 2 * A[:, 1:-1] + A[:, 2:]) / 4; N[:, 1:-1] = unit(N[:, :-2] + 2 * N[:, 1:-1] + N[:, 2:])
    A = A + N * 0.003; d = unit(np.gradient(A, axis=1)); side = unit(np.cross(N, d)) * 0.019; P = np.stack([A + side, A - side], 2).reshape(F, -1, 3); m.add(m.low._face(P, np.repeat(N, 2, 1), strip((len(u), 2)), web, "strap"))


def overcoat():
    """Dark overcoat and scarf, burgundy umbrella, other hand in the pocket."""
    fig = dict(name="overcoat, red umbrella", H=1.70, stride=1.40, lean=6, hunch=12, nod=12, sh=0.172, wide=0.052, twist=5, armR=("pelvis", (-0.225, -0.095, 0.060), (-0.8, 1.0, 0.1)), armL=("chest", (0.105, -0.265, 0.010), (0.8, 0.5, -0.9)), raiseL=0.012)
    m = Make(fig); p_ = cloth_paint((0.036, 0.038, 0.043), dry=0.85, wet=0.45, sheen=0.7, soak=0.45); seam = plain((0.012, 0.012, 0.014), 0.8); m.glove = plain((0.030, 0.014, 0.010), 0.35)
    m.trousers(cloth_paint((0.016, 0.016, 0.018), **DARK_TROUSER), shape=(0.066, 0.072, 0.078, 0.095), hem=0.08); m.boots(BLACK, SOLE, 230, shaft=0.16, slim=0.9)
    m.coat(dict(hem=0.56, rows=[(0.56, 0.305, 0.255, 0.0), (0.95, 0.240, 0.185, 0.005), (1.12, 0.198, 0.148, 0.0)], ease=0.004, sleeve=(0.090, 0.071, 0.053), slits=dict(back=0.80), long=0.01), dict(bend=26, fold=160), p_, 1400)
    M = m.cl.M; m.add(placket(m, 0.60, 1.48, p_), flaps(m, 0.97, 48, p_), armholes(m, seam), m.low.seam(0, (0, m.row(0.81)), (0, m.row(1.50)), seam), m.low.patch(0, (m.col(-34), m.col(-34) + M * 68 / 360), (m.row(1.095), m.row(1.14)), 5, 1, p_, 0.008, name="half belt")); m.buttons([(m.col(-27), m.row(1.117)), (m.col(27), m.row(1.117)), (M / 2 - 1, m.row(0.98)), (M / 2 - 1, m.row(1.12)), (M / 2 - 1, m.row(1.26))], 0.014, HORN)
    m.collar(p_, up=False, high=0.07); m.head(skin(0.38), 180); hair(m, (0.030, 0.013, 0.006), bun=True, target=260); muffler(m, (0.30, 0.24, 0.17)); m.umbrella("L", (-0.070, 0.26, 1.0), [(0.105, 0.010, 0.014)], r=0.50, high=0.60)
    return m


def muffler(m, tone, target=380, rise=0.0):
    """A knitted scarf wound twice."""
    def f(p):
        a = np.arctan2(p[..., 0], p[..., 1] - 0.028); r = np.sqrt((p[..., 0] / 0.94) ** 2 + (p[..., 1] - 0.028) ** 2); d = 9.0
        for h, rr, w, ph in ((-0.150, 0.078, 0.026, 0.3), (-0.115, 0.074, 0.024, 1.9)):
            z = p[..., 2] - h - rise - 0.012 * np.sin(a + ph) - 0.014 * np.cos(a) * -1; t = w + 0.004 * np.sin(5 * a + ph) ; q = np.sqrt((r - rr) ** 2 + (z * 0.85) ** 2) - t; d = join(d, q, 0.008) if not np.isscalar(d) else q
        d = d + 0.0022 * np.sin(a * 3 + p[..., 2] * 170); return d
    m.shell(f, (-0.14, -0.12, -0.22), (0.14, 0.17, -0.05 + rise), 0.0085, target, cloth_paint(tone, dry=0.9, wet=0.6, sheen=0.7, soak=0.5, splash=0), follow=(-0.09, -0.15), name="scarf")


def striped():
    """A swinging short raincoat and boots; both hands on a striped umbrella, pushed into the wind."""
    fig = dict(name="yellow raincoat, striped umbrella", H=1.67, stride=1.37, lean=11, hunch=14, nod=20, sh=0.168, wide=0.052, twist=4, armR=("chest", (-0.055, -0.235, 0.020), (-1, 0.1, -0.8)), armL=("chest", (0.02, -0.225, -0.05), (1, 0.1, -0.9)))
    m = Make(fig); p_ = cloth_paint((0.42, 0.245, 0.030), dry=0.30, wet=0.12, sheen=0.0, soak=0.5, dark=0.30); seam = plain((0.17, 0.10, 0.016), 0.3); m.glove = skin(0.9)
    m.trousers(cloth_paint((0.020, 0.024, 0.040), **DARK_TROUSER), 260, shape=(0.054, 0.054, 0.072, 0.090), hem=0.285, cloth=dict(bend=30, fold=100, legs=0.0)); m.boots(plain((0.018, 0.030, 0.024), 0.16, blot=0.1), SOLE, 230, shaft=0.27, slim=0.95)
    m.coat(dict(hem=0.62, rows=[(0.62, 0.335, 0.290, 0.0), (0.95, 0.262, 0.215, 0.0), (1.14, 0.212, 0.165, 0.0)], ease=0.010, sleeve=(0.095, 0.078, 0.060), slits={}), dict(bend=16, fold=80), p_, 1600)
    m.add(placket(m, 0.64, 1.49, p_), flaps(m, 0.93, 46, p_), armholes(m, seam), cuffs(m, p_), m.low.seam(0, (0, 1), (0, m.row(1.50)), seam), m.low.seam(0, (m.col(-60), m.row(1.33)), (m.col(-60) + m.cl.M / 3, m.row(1.33)), seam))
    m.collar(p_, up=True, high=0.075); m.head(skin(0.38), 180); hair(m, (0.016, 0.010, 0.006), target=240); m.umbrella("R", (0.030, 0.0, 1.0), [(0.36, 0.33, 0.27), (0.014, 0.024, 0.060)], r=0.50, high=0.60); m.hand("L", m.glove, grip=np.repeat(unit(V(0.03, 0.0, 1.0))[None], F, 0))
    return m


def newspaper():
    """Caught without one: a newspaper held over the head, coat flying."""
    fig = dict(name="newspaper overhead", H=1.77, stride=1.55, lean=12, hunch=15, nod=16, sh=0.186, twist=8, armL=("swing", 25, 1, 40, 13), armR=("chest", (-0.185, -0.215, 0.465), (-1.0, -0.5, -0.1)), raiseR=0.05)
    m = Make(fig); p_ = cloth_paint((0.085, 0.082, 0.078), dry=0.85, wet=0.45, sheen=0.5, soak=0.7); seam = plain((0.030, 0.029, 0.028), 0.8); m.glove = skin(0.8)
    m.trousers(cloth_paint((0.034, 0.030, 0.027), **DARK_TROUSER)); m.boots(plain((0.035, 0.016, 0.008), 0.35, wet=0.15), SOLE, shaft=0.04)
    m.coat(dict(hem=0.60, rows=[(0.60, 0.300, 0.255, 0.0), (0.95, 0.244, 0.182, 0.005), (1.10, 0.218, 0.155, 0.0)], ease=0.010, sleeve=(0.095, 0.074, 0.054), slits=dict(back=0.88, front=0.86)), dict(bend=26, fold=160, wind=(0.4, 2.4, 0)), p_)
    M = m.cl.M; m.add(placket(m, 0.88, 1.48, p_), flaps(m, 0.98, 50, p_), armholes(m, seam), m.low.seam(0, (0, m.row(0.89)), (0, m.row(1.50)), seam)); m.buttons([(M / 2 - 1, m.row(z)) for z in (0.95, 1.09, 1.23)], 0.014, HORN)
    m.collar(p_, up=True, high=0.075, flare=0.034); m.head(skin(0.40), 240); hair(m, (0.020, 0.012, 0.007), target=200); m.hand("L", skin(0.8), 190); paper(m)
    return m


def paper(m):
    k = m.k; nx, ny = 13, 9; tt = np.r_[np.arange(24) / 24, np.arange(24) / 24]; wk = np.r_[np.ones(24), np.full(24, 0.2)]; u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny)); film = []
    for t, w in zip(tt, wk):
        x = 0.265 * u; y = -0.060 + 0.185 * v; ridge = 0.152 - 0.050 * np.abs(u) ** 1.7 - 0.030 * np.maximum(v, 0) ** 2 - 0.016 * np.maximum(-v, 0) ** 2 + 0.012 * np.exp(-((u) / 0.10) ** 2)
        flap = 0.012 * np.maximum(v, 0) * np.sin(2 * np.pi * (2 * t) + u * 2) * w + 0.007 * u ** 2 * np.cos(2 * np.pi * (2 * t) + 1) * w + 0.004 * np.sin(9 * u + 4 * v); film.append(np.stack([x * (1 - 0.03 * np.abs(u)), y, ridge + flap], -1).reshape(-1, 3))
    P = np.array(film) * k; T = strip((ny, nx)); x = P[0][T[0]]; T = T if np.cross(x[1] - x[0], x[2] - x[0])[2] > 0 else T[:, ::-1]; N = normals(P, T); n = nx * ny
    b = np.r_[np.arange(nx), np.arange(1, ny) * nx + nx - 1, np.arange(nx - 2, -1, -1) + (ny - 1) * nx, np.arange(ny - 2, 0, -1) * nx]; e = np.stack([b, np.roll(b, -1), np.roll(b, -1) + n], 1); e = np.concatenate([e, np.stack([b, np.roll(b, -1) + n, b + n], 1)])
    Q = np.concatenate([P, P - N * 0.007], 1); x = Q[0][e[0]]; c = Q[0].mean(0); e = e if np.cross(x[1] - x[0], x[2] - x[0]) @ (x[0] - c) > 0 else e[:, ::-1]; T = np.concatenate([T, T[:, ::-1] + n, e]); Rh, o = m.R("head"), m.J("head"); world = np.einsum("fij,fnj->fni", Rh, Q) + o[:, None]
    row, col = np.divmod(np.arange(n), nx); ink = np.full(n, 0.36); ink[row == 1] = 0.07; ink[(row >= 3) & (row <= 5) & (col >= 1) & (col <= 5)] = 0.09; ink[(col == 6)] = 0.42; ink[(row >= 3) & (col > 6) & (row % 2 == 0) & (col < 12)] = 0.24; ink[(row == 7) & (col < 6)] = 0.22; ink = np.r_[ink, ink * 0.8]
    def pt(p, nn_, cav):
        # points are split at the edges: find each one's own place again
        s = q_.src; return (ink[s] * (1 + 0.12 * noise(p, 8, 2)))[:, None] * V(1.0, 0.95, 0.84), np.full(len(p), 0.42), np.zeros(len(p))
    q_ = Part(world, T, pt, hard=60, name="newspaper"); m.add(q_)
    m.hand("R", m.glove, grip=np.einsum("fij,j->fi", Rh, V(0.35, 0.92, -0.12)))


PEOPLE = [("raincoat umbrella", mackintosh), ("hooded parka", parka), ("trench coat and hat", trench), ("headscarf and shopping bag", headscarf), ("dock worker with duffel", docker), ("overcoat, red umbrella", overcoat), ("yellow raincoat, striped umbrella", striped), ("newspaper overhead", newspaper)]


def build(i):
    name, fn = PEOPLE[i]; m = fn(); parts = m.parts; P, N, C, G, T, n = [], [], [], [], [], 0; rows = {}
    for q in parts:
        ref = q.P[:24].mean(0); nm = unit(q.N[:24].mean(0)); cav = getattr(q, "cav", np.zeros(len(ref))); c, r, sh = q.paint(ref, nm, cav)
        P.append(q.P); N.append(q.N); C.append(np.clip(c, 0, 1)); G.append(np.stack([r, sh], 1)); T.append(q.T + n); n += len(ref); rows[q.name] = rows.get(q.name, 0) + len(q.T)
    P, N, C, G, T = np.concatenate(P, 1), np.concatenate(N, 1), np.concatenate(C), np.concatenate(G), np.concatenate(T)
    a = P[0]; ok = np.linalg.norm(np.cross(a[T[:, 1]] - a[T[:, 0]], a[T[:, 2]] - a[T[:, 0]]), axis=1) > 1e-10; T = T[ok]
    L = lib_(); rng = np.random.default_rng(3); u = (np.arange(160) + 0.5) / 160; ph = np.pi * (1 + 5 ** 0.5) * np.arange(160); rr = np.sqrt(u); D = np.stack([rr * np.cos(ph), rr * np.sin(ph), np.sqrt(1 - u)], 1).astype(f32).copy()
    sh = np.zeros(n)
    fr = (0, 5, 10, 15, 20, 36)
    for f in fr:
        o = np.zeros(n, f32); tv = P[f][T].astype(f32).copy(); p_, n_ = P[f].astype(f32).copy(), N[f].astype(f32).copy(); L.shade(n, ptr(p_), ptr(n_), len(T), ptr(tv), len(D), ptr(D), ctypes.c_float(0.7), ptr(o)); sh += o / len(fr)
    C = C * (0.62 + 0.38 * np.clip(sh * 1.25, 0, 1))[:, None]           # dirt keeps to the closed places
    v = np.round(P / 0.0005); assert np.abs(v).max() < 32767
    print(name, len(T), "triangles", n, "points", rows, "lowest mm", round(float(P[..., 2].min()) * 1000, 1), flush=True)
    return dict(name=name, v=v.astype(np.int16), n=np.round(unit(N) * 127).astype(np.int8), c=np.round(np.concatenate([np.sqrt(np.clip(C, 0, 1)), np.clip(sh, 0, 1)[:, None]], 1) * 255).astype(np.uint8),
                g=np.round(np.clip(G, 0, 1) * 255).astype(np.uint8), f=T.astype(np.uint32), stride=m.fig["stride"], height=float(P[..., 2].max()), stature=m.fig["H"])


def main():
    from concurrent.futures import ProcessPoolExecutor
    lib_(); pick = [int(x) for x in os.environ.get("ONLY", "").split(",") if x] or range(len(PEOPLE))
    (OUT / "one").mkdir(exist_ok=True)
    with ProcessPoolExecutor(8) as ex:
        for i, q in zip(pick, ex.map(build, pick)):
            np.savez(OUT / "one" / f"{PEOPLE[i][0]}.npz", **q)
    arrays, book = {}, []
    for i, (name, _) in enumerate(PEOPLE):
        f = OUT / "one" / f"{name}.npz"
        if not f.exists():
            continue
        q = np.load(f); j = len(book)
        for a in "vncgf":
            arrays[f"{a}{j}"] = q[a]
        book.append(dict(name=name, stride=round(float(q["stride"]), 4), height=round(float(q["height"]), 3), stature=float(q["stature"]), triangles=len(q["f"]), points=q["v"].shape[1]))
    np.savez_compressed(OUT / "walkers.npz", **arrays)
    (OUT / "walkers.json").write_text(json.dumps(dict(unit=0.0005, frames=dict(walk=[0, 24], stand=[24, 48]), walk_seconds=1.0, stand_seconds=4.0, faces="-Y", people=book), indent=1))
    print("WALKERS", len(book), [b["triangles"] for b in book], round((OUT / "walkers.npz").stat().st_size / 1e6, 1), "MB", flush=True)


# ---------------------------------------------------------------- looking at what was saved
def look():
    """SHOT: a comma list of view:people:frames, view one of behind side front low far, people like 0-7 or 2, frames like 0-21/3. Each is a set of tiles in build/things/walkers/tiles."""
    import bpy
    sys.path.insert(0, str(ROOT / "blender"))
    import city
    from kit import C, box, glow, kelvin, lib, mat, zone
    from mathutils import Vector
    z = np.load(OUT / "walkers.npz"); book = json.loads((OUT / "walkers.json").read_text())["people"]
    zone("walkers", layers=("night",), exposure=0.3, kelvin_=4100); city._sky()
    tar, slab = city._wet("Wet tar", "tar", (0.026, 0.027, 0.029)), city._wet("Paving", "slab", (0.085, 0.080, 0.075))
    box(0, 0, -0.1, 9, 60, 0.1, slab, 0, "Pavement"); box(-24.6, 0, -0.26, 40, 60, 0.1, tar, 0, "Road")
    box(6.0, 0, 0, 3, 60, 8, mat("Look brick", "worn_brick_wall", 2.1, (0.12, 0.06, 0.045), (0.25, 0.9), coat=0.2), 0, "Wall"); box(-40, 0, 0, 3, 60, 9, mat("Look brick", "worn_brick_wall", 2.1, (0.12, 0.06, 0.045), (0.25, 0.9), coat=0.2), 0, "Wall")
    for i in range(5):
        box(4.47, -16 + i * 7.5, 0.9, 0.04, 1.9, 1.7, glow("Look shop", kelvin(3000), 0.3, "night"), 0, "Shop")
    for y in (-14, 3.0, 17):
        city.lamp_light("old", -3.6, y, 0, 0); box(-3.6, y, 3.3, 0.2, 0.2, 0.3, glow("Look lantern", city.LANTERN, 40, "night"), 0.01, "Lamp"); box(-3.6, y, 0, 0.09, 0.09, 3.3, mat("Look iron", None, 1, (0.02, 0.02, 0.02), 0.4), 0.01, "Post")
    for y in (-9, 11):
        city.lamp_light("tall", -12, y, 0, 90); box(-10.4, y, 7.5, 0.7, 0.3, 0.05, glow("Look lamp", city.SODIUM, 60, "night"), 0.01, "Lamp")
    from kit import _tile
    C.view_layer.update()
    for o in C.scene.objects:
        if o.type == "MESH":
            _tile(o, o.data)
    g = lib.Graph("Walker"); a = g.node("Attribute", attribute_name="col").outputs[0]; q = g.node("Attribute", attribute_name="gloss").outputs[0]; r, s, _ = (lambda n: n.outputs)(g.node("SeparateXYZ", {0: q}))
    sq = g.node("VectorMath", {0: a, 1: a}, operation="MULTIPLY").outputs[0]
    g.surface(Base_Color=sq, Roughness=r, Sheen_Weight=s); t = g.mat.node_tree; out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs[0].links[0].from_socket       # one-sided, as in the game
    mx, tr = t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeBsdfTransparent"); t.links.new(g.geo.outputs["Backfacing"], mx.inputs[0]); t.links.new(src, mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs[0])

    def person(i, fr, at, yaw=0.0):
        v, n, f = z[f"v{i}"][fr] * 0.0005, z[f"n{i}"][fr] / 127.0, z[f"f{i}"]; R_ = rz(yaw); v = v @ R_.T + V(*at); n = n @ R_.T
        d = bpy.data.meshes.new("Walker"); d.from_pydata(v.tolist(), [], f.tolist()); d.materials.append(g.mat); d.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); d.normals_split_custom_set_from_vertices(n.tolist())
        c = d.attributes.new("col", "FLOAT_VECTOR", "POINT"); c.data.foreach_set("vector", (z[f"c{i}"][:, :3] / 255.0).astype(f32).ravel()); c = d.attributes.new("gloss", "FLOAT_VECTOR", "POINT"); c.data.foreach_set("vector", np.c_[z[f"g{i}"] / 255.0, np.zeros(len(v))].astype(f32).ravel())
        o = bpy.data.objects.new("Walker", d); C.scene.collection.objects.link(o); return o
    tiles = OUT / "tiles"; tiles.mkdir(exist_ok=True); sm = int(os.environ.get("SAMPLES", 40)); h = int(os.environ.get("RES", 640))
    lib.setup(400, h, sm, 100, 0.3 + float(os.environ.get("LIFT", 0))); sc = C.scene; sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature, sc.view_settings.white_balance_tint = 4100, 10
    views = dict(behind=((0.5, 6.0, 1.6), 62), side=((-6.0, 0.4, 1.5), 62), front=((-3.6, -4.8, 1.6), 62), back34=((-3.4, 4.6, 1.6), 62), close=((-1.6, 2.6, 1.6), 38), closefront=((-1.5, -2.7, 1.6), 38), low=((-2.4, 3.2, 0.35), 40), far=((0.6, 22, 1.6), 120), wall=((3.4, 3.6, 1.6), 50))
    span = lambda s: [x for q in s.split("+") for x in ((lambda a, b: range(int(a), int(b.split("/")[0]) + 1, int(b.split("/")[1]) if "/" in b else 1))(*q.split("-")) if "-" in q else [int(q)])]
    for job in os.environ["SHOT"].split(","):
        if job.startswith("street"):
            _, w, seed = (job.split(":") + ["1280", "4"])[:3]; rng = np.random.default_rng(int(seed)); objs = []
            spots = [(-1.6, -1.0, 0), (1.3, -3.2, 0), (-0.2, -7.5, 0), (2.6, 1.2, 180), (-2.9, -4.6, 180), (0.9, -12.5, 180), (2.4, -9.0, 0), (-2.2, -15.0, 0)]
            for (x, y, yaw), i in zip(spots, rng.permutation(len(book))):
                objs.append(person(int(i), int(rng.integers(0, 24)), (x, y, 0), yaw + float(rng.uniform(-8, 8))))
            sc.render.resolution_x, sc.render.resolution_y = int(w), int(int(w) * 9 / 16); lib.camera((0.6, 5.2, 1.62), (-0.2, -6, 1.05), 26, 8, level=False); lib.develop(str(OUT / f"street{seed}.png"), 0.06, 0.01, 0.2)
            for o in objs: bpy.data.objects.remove(o)
            continue
        view, who, frs = job.split(":"); eye, lens = views[view]
        for i in span(who):
            for fr in span(frs):
                o = person(i, fr, (0, 0, 0)); sc.render.resolution_x, sc.render.resolution_y = int(h * 0.62), h; lib.camera(eye, (0, 0, 1.02), lens, 11, level=False); sc.render.image_settings.file_format = "PNG"; sc.render.filepath = str(tiles / f"{view}_{i}_{fr:02d}.png"); bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o)


if __name__ == "__main__":
    look() if "bpy" in sys.modules and os.environ.get("SHOT") else main()
