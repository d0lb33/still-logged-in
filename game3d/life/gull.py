"""A herring gull: 60 cm long, 1.4 m across the wings, 40 cm tall on its feet. Each flight feather is one, on a bone of its own, so the wing folds as a wing does.
  Blender -b --factory-startup -P life/gull.py -- look OUT.png      pictures: standing, gliding, both strokes, half folded"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from shape import *

S = Skeleton(); NP, NS = 10, 12
for n, p, a in [("body", None, (0, 0.02, 0.215)), ("neck1", "body", (0, -0.085, 0.245)), ("neck2", "neck1", (0, -0.112, 0.285)), ("head", "neck2", (0, -0.125, 0.330)), ("jaw", "head", (0, -0.150, 0.330)), ("tail", "body", (0, 0.135, 0.205))]: S.bone(n, p, a)
for i in range(-3, 4): S.bone(f"t{i+3}", "tail", (i * 0.0055, 0.150, 0.205 - 0.0006 * abs(i)))
SH, EL, WR, TIP = np.array([0.044, -0.055, 0.245]), np.array([0.160, -0.020, 0.250]), np.array([0.300, -0.085, 0.250]), np.array([0.405, -0.040, 0.247])
FEATHERS = []                                               # bone, root, way, length, width, black share
for t, s in (("l", 1), ("r", -1)):
    g = lambda a: np.array(a) * (s, 1, 1)
    S.bone("thigh." + t, "body", g((0.030, 0.015, 0.165))).bone("shank." + t, "thigh." + t, g((0.031, 0.030, 0.092))).bone("foot." + t, "shank." + t, g((0.031, 0.012, 0.012)))
    S.bone("hum." + t, "body", g(SH)).bone("ulna." + t, "hum." + t, g(EL)).bone("hand." + t, "ulna." + t, g(WR))
    for i in range(NP):
        k = i / (NP - 1); a = math.radians(84 - 66 * k ** 0.85); at = WR + (TIP - WR) * (0.06 + 0.94 * k) + (0, 0.006, -0.0012 - 0.0004 * i); L = 0.165 + 0.150 * k ** 0.8 - 0.012 * (i == NP - 1)
        S.bone(f"p{i}.{t}", "hand." + t, g(at)); FEATHERS.append((f"p{i}.{t}", g(at), g((math.cos(a), math.sin(a), 0)), L, 0.040 - 0.011 * k, max(0, (k - 0.35) * 0.75), "p", i))
    for i in range(NS):
        k = i / (NS - 1); u = 0.04 + 0.94 * k
        at = (EL + (SH - EL) * ((u - 0.62) / 0.38) if u > 0.62 else WR + (EL - WR) * (u / 0.62)) + (0, 0.004, -0.0010 - 0.0003 * i); a = math.radians(86 + 10 * k); L = 0.166 - 0.010 * k
        S.bone(f"s{i}.{t}", ("ulna." if u <= 0.62 else "hum.") + t, g(at)); FEATHERS.append((f"s{i}.{t}", g(at), g((math.cos(a), math.sin(a), 0)), L, 0.044, 0, "s", i))
A = {n: a for n, a in zip(S.names, S.at)}


def srgb(h): c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
WHITE, GREY, BLACK, BILL, LEG, RED = srgb("dcdad3"), srgb("82898f"), srgb("17171a"), srgb("d0a23a"), srgb("b98a80"), srgb("b03a22")


def body():
    f = Field(); T = euler(x=-0.10); m = np.array([rot(T, e) for e in np.eye(3)]).T
    f.ball((0, 0.000, 0.205), (0.056, 0.125, 0.058), 0.02, m).ball((0, -0.055, 0.205), (0.053, 0.070, 0.058), 0.03).cone((0, 0.06, 0.205), (0, 0.150, 0.204), 0.040, 0.014, 0.04)
    f.cone((0, -0.070, 0.236), (0, -0.108, 0.282), 0.049, 0.0365, 0.045).cone((0, -0.108, 0.282), (0, -0.123, 0.322), 0.0365, 0.0295, 0.025)
    f.ball((0, -0.132, 0.335), (0.0245, 0.0330, 0.0255), 0.012).ball((0, -0.150, 0.331), (0.0150, 0.0220, 0.0150), 0.012)
    f.ball((0.0135, -0.147, 0.3445), (0.010, 0.014, 0.005), 0.006).ball((-0.0135, -0.147, 0.3445), (0.010, 0.014, 0.005), 0.006)
    return f


def bill():
    """Upper and lower halves, the hook, the swelling below with its red spot."""
    v, q, up = [], [], []
    for part in (0, 1):
        for j, t in enumerate(np.linspace(0, 1, 11)):
            y = -0.158 - 0.054 * t; h = (0.0088 * (1 - 0.35 * t ** 2.2) if part == 0 else 0.0062 * (1 - 0.15 * t) + 0.0016 * math.exp(-((t - 0.72) / 0.13) ** 2)) * (1 if t < 0.93 else 0.55); w = 0.0068 * (1 - 0.55 * t); z = 0.3300 - 0.0016 * t; drop = 0.0052 * max(0, (t - 0.80) / 0.20) ** 1.6 if part == 0 else 0
            if part == 1 and t > 0.95: y += 0.004
            for a in np.linspace(0, math.pi, 7): v.append((w * math.cos(a), y, z - drop + (0.0003 if part == 0 else -0.0003) + (1 if part == 0 else -1) * h * math.sin(a) ** 0.8)); up.append(part)
        o = part * 77
        for j in range(10):
            for i in range(6): a = o + j * 7 + i; f = [a, a + 1, a + 8, a + 7]; q.append(f if part == 1 else f[::-1])
            a = o + j * 7; f = [a, a + 7, a + 13, a + 6]; q.append(f if part == 1 else f[::-1])
        a = o + 70; q.append([a, a + 2, a + 4, a + 6] if part else [a + 6, a + 4, a + 2, a])
    v, up = np.array(v), np.array(up); c = np.tile(BILL, (len(v), 1)); y = v[:, 1]; c[(up == 1) & (np.abs(y + 0.197) < 0.0055)] = RED; c[y < -0.2085] = BILL * 1.15
    return v, np.array(q), c, up


def tube(P, R, n=8):
    P = np.array(P, float); v, q = [], []
    for i, (p, r) in enumerate(zip(P, R)):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d); a = np.cross(d, (1, 0, 0) if abs(d[0]) < 0.8 else (0, 1, 0)); a /= np.linalg.norm(a); b = np.cross(d, a)
        for k in range(n): t = 2 * math.pi * k / n; v.append(p + r * (a * math.cos(t) + b * math.sin(t)))
    for i in range(len(P) - 1):
        for k in range(n): q.append([i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k])
    return np.array(v), np.array(q)


def feather(root, way, L, W, black, tip=0.72, narrow=0.35):
    """A blade with a rib: narrow in front of it, broad behind, a little hollow below."""
    way = np.array(way, float) / np.linalg.norm(way); up = np.array([0, 0, 1.0]); side = np.cross(up, way); v, q, c, uv = [], [], [], []; n = 12
    for j in range(n + 1):
        t = j / n; w = W * (0.35 + 0.65 * min(1, t / 0.18)) * (1 if t < tip else math.sqrt(max(0, 1 - ((t - tip) / (1.005 - tip)) ** 2)))
        for k, x in enumerate((-(1 - narrow), -(1 - narrow) * 0.5, 0, narrow * 0.5, narrow)):
            v.append(np.array(root) + way * L * t + side * x * w + up * (-0.0030 * (x / 0.65) ** 2 - 0.010 * t * t * L / 0.3 + (0.0012 if k == 2 else 0))); uv.append((x * w, t * L)); c.append((t, x))
        if j < n:
            for k in range(4): a = j * 5 + k; q.append([a, a + 1, a + 6, a + 5])
    v, q, c = np.array(v), np.array(q), np.array(c); return v, q, c, np.array(uv)


def cover(s):
    """The arm in its small feathers: thick in front, thin behind, from the shoulder to the end of the hand."""
    pts = [SH + (-0.030, 0.004, 0), SH, SH + (EL - SH) * 0.5, EL + (0, -0.010, 0), EL + (WR - EL) * 0.35, EL + (WR - EL) * 0.7, WR + (0, -0.004, 0), WR + (TIP - WR) * 0.4, WR + (TIP - WR) * 0.8, TIP + (0.030, 0.014, 0)]
    chord = [0.125, 0.125, 0.115, 0.098, 0.100, 0.100, 0.095, 0.082, 0.062, 0.018]; thick = [0.021, 0.021, 0.018, 0.015, 0.013, 0.012, 0.011, 0.008, 0.006, 0.002]; v, q, u, m = [], [], [], 14
    lead = [0.030, 0.030, 0.026, 0.026, 0.018, 0.014, 0.012, 0.010, 0.008, 0.004]
    for i, p in enumerate(pts):
        for k in range(m):
            a = 2 * math.pi * k / m; x = 0.5 - 0.5 * math.cos(a); y = math.sin(a) * (x ** 0.5) * (1 - x) ** 1.1 * 1.9; v.append((np.array(p) + (0, -lead[i] + chord[i] * x, thick[i] * y * (1 if y > 0 else 0.55) + 0.003 * math.sin(math.pi * x))) * (s, 1, 1)); u.append((i, x, y))
    for i in range(len(pts) - 1):
        for k in range(m): f = [i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k]; q.append(f[::-1] if s > 0 else f)
    return np.array(v), np.array(q), np.array(u)


def folded():
    """Both wings shut on the back, as one shape: the grey saddle, the pale edge, the black tips crossed over the tail."""
    f = Field()
    for s in (1, -1):
        g = lambda *a: np.array(a) * (s, 1, 1); T = euler(x=-0.13, y=s * 0.55); m = np.array([rot(T, e) for e in np.eye(3)]).T
        f.ball(g(0.035, 0.010, 0.226), (0.030, 0.118, 0.052), 0.012, m).ball(g(0.032, -0.055, 0.226), (0.028, 0.052, 0.046), 0.02)
        f.cone(g(0.024, 0.06, 0.226), g(0.012, 0.185, 0.213), 0.027, 0.010, 0.02).cone(g(0.016, 0.15, 0.215), g(-0.006, 0.285, 0.213), 0.0085, 0.0032, 0.008)
    return f


class Mesh:
    def __init__(self): self.v, self.q, self.c, self.b, self.w, self.n, self.o, self.kind, self.uv = [], [], [], [], [], [], [], [], []; self.k = 0
    def add(self, v, q, c, W, n=None, o=None, kind=0, uv=None):
        """W: weights for every bone, or the name of one. kind: 0 always, 1 only folded, 2 only spread, 3 an eye."""
        N = len(v); q = np.asarray(q)
        if isinstance(W, str): b, w = np.zeros((N, 4), np.uint8), np.zeros((N, 4), np.uint8); b[:, 0] = S[W]; w[:, 0] = 255
        else: b, w = four(W)
        if n is None:
            n = np.zeros_like(v); t = np.cross(v[q[:, 1]] - v[q[:, 0]], v[q[:, 2]] - v[q[:, 0]]) + np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, -1]] - v[q[:, 0]])
            for i in range(q.shape[1]): np.add.at(n, q[:, i], t)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        self.v.append(v); self.q.append(q + self.k); self.c.append(np.broadcast_to(c, (N, 3))); self.b.append(b); self.w.append(w); self.n.append(n); self.o.append(np.ones(N) if o is None else o); self.kind.append(np.full(len(q), kind)); self.uv.append(np.zeros((N, 2)) if uv is None else uv); self.k += N
    def done(self): return {k: np.concatenate(getattr(self, k)) for k in ("v", "q", "c", "b", "w", "n", "o", "kind", "uv")}


def build(fine=1.0):
    M = Mesh(); f = body(); h = 0.0042 * fine; xs = np.arange(-0.08, 0.081, h); ys = np.concatenate([np.arange(-0.185, -0.09, h * 0.55), np.arange(-0.09, 0.19, h)]); zs = np.concatenate([np.arange(0.13, 0.29, h), np.arange(0.29, 0.372, h * 0.55)])
    v, q = nets(f.grid(xs, ys, zs), xs, ys, zs); n = f.normal(v); c = np.tile(WHITE, (len(v), 1)); y, z = v[:, 1], v[:, 2]
    streak = np.clip(noise(v * (1, 0.35, 0.35), 330, 4) * 1.6 - 0.35, 0, 1) * step(0.262, 0.300, z); c = c + (srgb("8d7f6c") - c) * (streak * 0.55)[:, None]          # winter: a head full of brown streaks
    mantle = step(0.226, 0.240, z) * step(-0.075, -0.050, y) * step(0.12, 0.09, y); c = c + (GREY - c) * mantle[:, None]
    b = [None] * len(S.names)
    b[S["body"]] = ((0, -0.05, 0.205), (0, 0.10, 0.205), 0.050); b[S["neck1"]] = ((0, -0.085, 0.250), (0, -0.112, 0.283), 0.030); b[S["neck2"]] = ((0, -0.113, 0.292), (0, -0.122, 0.318), 0.027); b[S["head"]] = ((0, -0.128, 0.338), (0, -0.155, 0.332), 0.022); b[S["tail"]] = ((0, 0.140, 0.205), (0, 0.17, 0.205), 0.012)
    W = weights(v, b, 0.008); hd = step(0.322, 0.330, z)[:, None]; one = np.zeros_like(W); one[:, S["head"]] = 1; W = W / W.sum(1, keepdims=True) * (1 - hd) + one * hd
    M.add(v, q, c, W, n, f.open(v, n, 0.06))
    v, q, c, up = bill(); M.add(v[:77], q[(q < 77).all(1)], c[:77], "head"); M.add(v[77:], q[(q >= 77).all(1)] - 77, c[77:], "jaw")
    for s in (1, -1):
        at = np.array([s * 0.0205, -0.1475, 0.3385]); r = 0.0054; v, q = [], []
        for i, t in enumerate(np.linspace(0, math.pi / 2, 7)):
            for k in range(12): a = 2 * math.pi * k / 12; v.append(at + r * np.array([s * math.cos(t) * 0.8, math.sin(t) * math.cos(a), math.sin(t) * math.sin(a)]))
            if i: q += [[(i - 1) * 12 + k, (i - 1) * 12 + (k + 1) % 12, i * 12 + (k + 1) % 12, i * 12 + k][:: s] for k in range(12)]
        c = np.repeat(np.array([BLACK * 0.3, BLACK * 0.3, srgb("cfc58a"), srgb("d8cf96"), srgb("d8cf96"), srgb("c98a2c"), srgb("c98a2c")]), 12, 0); M.add(np.array(v), np.array(q), c, "head", kind=3)
    for t, s in (("l", 1), ("r", -1)):
        g = lambda *a: np.array(a) * (s, 1, 1)
        P = [g(0.030, 0.015, 0.170), g(0.0305, 0.024, 0.125), A["shank." + t], g(0.031, 0.024, 0.060), g(0.031, 0.013, 0.020), g(0.031, 0.010, 0.010)]
        v, q = tube(P, [0.016, 0.0095, 0.0058, 0.0040, 0.0042, 0.0050]); c = np.where(v[:, 2:3] > 0.118, WHITE, LEG); b = [None] * len(S.names); b[S["thigh." + t]] = (P[0], P[2], 0.008); b[S["shank." + t]] = (P[2], P[4], 0.005); b[S["foot." + t]] = (P[5], g(0.031, -0.02, 0.004), 0.004); W = weights(v, b, 0.004); M.add(v, q, c, W)
        toes = [g(0.031 + d, -0.052 + 0.007 * abs(d) / 0.024, 0.0040) for d in (-0.024, 0.001, 0.025)]; root = g(0.031, 0.010, 0.0075)
        for k, e in enumerate(toes): v, q = tube([root, (root + e) / 2 + (0, 0, 0.0012), e, e + (e - root) * 0.10 - (0, 0, 0.002)], [0.0040, 0.0034, 0.0028, 0.0008], 6); M.add(v, q, LEG, "foot." + t)
        for a, b_ in ((0, 1), (1, 2)):                          # the web
            v = np.array([root, (root + toes[a]) / 2, toes[a], (toes[a] + toes[b_]) / 2 + g(0, 0.010, 0), toes[b_], (root + toes[b_]) / 2]) - (0, 0, 0.0010); q = np.array([[0, 1, 5, 5], [1, 3, 5, 5], [1, 2, 3, 3], [3, 4, 5, 5]]); M.add(v, q, LEG * 0.8, "foot." + t); M.add(v - (0, 0, 0.0006), q[:, ::-1], LEG * 0.7, "foot." + t)
        v, q, u = cover(s); c = np.where((u[:, 2:3] > 0) | (u[:, 1:2] < 0.02), GREY, WHITE); edge = step(0.12, 0.03, u[:, 1]) * (u[:, 0] > 2); c = c + (WHITE - c) * (edge * 0.8)[:, None]; c = c * (1 + 0.07 * noise(v, 180, 3))[:, None]
        b = [None] * len(S.names); b[S["body"]] = (g(0.0, -0.05, 0.24), g(0.012, -0.05, 0.24), 0.01); b[S["hum." + t]] = (g(*SH), g(*EL), 0.02); b[S["ulna." + t]] = (g(*EL), g(*WR), 0.02); b[S["hand." + t]] = (g(*WR), g(*TIP), 0.02); M.add(v, q, c, weights(v * (1, 0.35, 1) + (0, -0.03, 0), b, 0.010, 4), kind=2)
    for bone, root, way, L, W, black, k, i in FEATHERS:
        v, q, c, uv = feather(root, way, L, W, black, tip=0.74 if k == "p" else 0.86, narrow=0.35 if k == "p" else 0.42); q = q if way[0] * 0 + 1 and (bone.endswith("l")) else q; t, x = c[:, 0:1], c[:, 1:2]
        if k == "p": col = np.where(t > 1 - black - 0.05, BLACK, GREY + (WHITE - GREY) * step(0.5, 0.9, t) * 0.3); col = np.where((t > 0.945), WHITE, col); col = np.where((i >= 8) & (t > 0.74) & (t < 0.86), WHITE, col)          # the mirrors near the tip
        else: col = np.where(t > 0.86, WHITE, GREY)
        M.add(v, q, col, bone, kind=2, uv=uv); below = np.where(np.all(np.isclose(col, BLACK), axis=1, keepdims=True), BLACK * 1.8, WHITE * 0.80); M.add(v - (0, 0, 0.0009), q[:, ::-1], below, bone, kind=2, uv=uv)
    for i in range(-3, 4):
        a = math.radians(90 - i * 5.5); r = A[f"t{i+3}"]; v, q, c, uv = feather(r, (math.cos(a), math.sin(a), 0), 0.140 - 0.004 * abs(i), 0.040, 0, tip=0.88, narrow=0.5); M.add(v, q, WHITE, f"t{i+3}", uv=uv); M.add(v - (0, 0, 0.0009), q[:, ::-1], WHITE * 0.85, f"t{i+3}", uv=uv)
    f = folded(); h = 0.0045 * fine; xs, ys, zs = np.arange(-0.095, 0.096, h * 0.8), np.arange(-0.125, 0.30, h * 1.3), np.arange(0.15, 0.31, h * 0.8); v, q = nets(f.grid(xs, ys, zs), xs, ys, zs); n = f.normal(v); x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; c = np.tile(GREY, (len(v), 1)) * (1 + 0.06 * noise(v, 150, 8))[:, None]
    tip = step(0.150, 0.158, y + 0.006 * noise(v, 120, 2)); c = c + (BLACK - c) * tip[:, None]; cres = step(0.128, 0.134, y) * step(0.152, 0.146, y); spots = step(0.35, 0.6, np.sin(y * 2 * math.pi / 0.030)) * tip * step(0.010, 0.004, x); c = c + (WHITE - c) * np.maximum(cres, spots * 0.9)[:, None]; low = step(0.200, 0.190, z) * step(0.02, -0.02, y); c = c + (WHITE - c) * low[:, None]
    # the flank and breast feathers lie over the edge of the wing, in ragged tufts
    d = body().at(v); fine_ = noise(v * (1, 0.45, 1), 260, 5); own = WHITE + (GREY - WHITE) * (step(0.226, 0.240, z) * step(-0.075, -0.050, y))[:, None]; over = step(0.0085, 0.0035, d + 0.0045 * fine_) * step(0.13, 0.10, y); c = c + (own - c) * over[:, None]
    M.add(v, q, c, "body", n, np.clip(f.open(v, n, 0.06) * 1.05, 0, 1), kind=1)
    return M.done()


# ---------------------------------------------------------------- how it holds itself
def wing(turn, t, lift, fold=0.0, twist=0.0, droop=0.0, sweep=0.0, wrist=0.0):
    """lift: the arm up (+) or down, radians; fold 0 spread .. 1 shut; twist: the leading edge down; droop: the hand below the arm; wrist: extra fold of the hand only."""
    s = 1 if t == "l" else -1; z = lambda a: quat((0, 0, 1), s * a); f = fold
    turn["hum." + t] = mul(mul(quat((0, 1, 0), -s * lift), quat((1, 0, 0), twist)), z(1.18 * f + sweep)); turn["ulna." + t] = mul(quat((0, 1, 0), s * droop * 0.35), z(-2.25 * f - 0.3 * wrist)); turn["hand." + t] = mul(quat((0, 1, 0), s * droop), z(2.02 * f + 0.9 * wrist))
    inn = 1.18 * f + sweep - 2.25 * f - 0.3 * wrist + 2.02 * f + 0.9 * wrist                  # how far the hand has turned already
    for i in range(NP): a = math.radians(84 - 66 * (i / (NP - 1)) ** 0.85); turn[f"p{i}.{t}"] = z(max(0, f) * (math.radians(97) - a - inn) + (0.10 * (1 - f)) * wrist * i / NP)
    for i in range(NS):
        k = i / (NS - 1); a = math.radians(86 + 10 * k); own = (1.18 * f + sweep) + (-2.25 * f - 0.3 * wrist if 0.04 + 0.94 * k <= 0.62 else 0); turn[f"s{i}.{t}"] = z(f * (math.radians(97) - a) - own * min(1, f * 1.0 + 0.55 * wrist))


if __name__ == "__main__":
    import bpy, time
    from mathutils import Vector
    a = sys.argv[sys.argv.index("--") + 1:]; G = build(); print("GULL", len(G["v"]), "points", len(G["q"]), "faces", len(S.names), "bones")
    def shaped(turn, hide, at):
        Q, P = S.pose(turn); v = np.zeros_like(G["v"])
        for i in range(4):
            for b in np.unique(G["b"][:, i]): m = (G["b"][:, i] == b) & (G["w"][:, i] > 0); v[m] += (rot(Q[b], G["v"][m] - S.at[b]) + P[b]) * (G["w"][m, i] / 255)[:, None]
        return v + at, G["q"][G["kind"] != hide]
    bpy.ops.wm.read_factory_settings(use_empty=True); C = bpy.context; sc = C.scene; k = bpy.data.materials.new("m"); k.use_nodes = True; t = k.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.65; y = t.nodes.new("ShaderNodeVertexColor"); y.layer_name = "Col"; t.links.new(y.outputs[0], b.inputs["Base Color"])
    def show(turn, hide, at):
        v, q = shaped(turn, hide, at); m = bpy.data.meshes.new("g"); m.from_pydata(v.tolist(), [], [[int(i) for i in dict.fromkeys(f)] for f in q]); m.shade_smooth(); l = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); l.data.foreach_set("color", np.concatenate([G["c"], np.ones((len(v), 1))], 1).astype(np.float32).ravel()); o = bpy.data.objects.new("g", m); sc.collection.objects.link(o); m.materials.append(k)
    show({}, 2, (0, 0, 0)); T = {}
    for e in "lr": wing(T, e, 0.12, 0, 0.03, 0.16); T["thigh." + e] = quat((1, 0, 0), -1.5); T["shank." + e] = quat((1, 0, 0), 0.4)
    show(T, 1, (0, 2.6, 0.2)); T = dict(T)
    for e in "lr": wing(T, e, 0.75, 0.12, 0.05, 0.25, wrist=0.35)
    show(T, 1, (0, 5.2, 0.2)); T = dict(T)
    for e in "lr": wing(T, e, 0.25, 0.55, 0, 0.1)
    show(T, 1, (0, 7.8, 0.2)); T = dict(T)
    for e in "lr": wing(T, e, 0.10, 1.0, 0, 0.0)
    show(T, 1, (0, 10.4, 0.2))
    bpy.ops.mesh.primitive_plane_add(size=60); fl = C.object; m = bpy.data.materials.new("floor"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.08, 0.09, 1); fl.data.materials.append(m)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.18, 0.21, 1); l = bpy.data.lights.new("s", "SUN"); l.energy, l.angle, l.color = 2.6, 0.2, (1, 0.9, 0.78); o = bpy.data.objects.new("s", l); sc.collection.objects.link(o); o.rotation_euler = (0.75, 0.35, -0.6)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 900, 640
    P = C.preferences.addons["cycles"].preferences; P.compute_device_type = "METAL"; P.get_devices(); [setattr(d, "use", d.type == "METAL") for d in P.devices]; sc.cycles.device = "GPU"
    V = dict(stand=((0.85, -0.55, 0.36), (0, 0.03, 0.20), 62), head=((0.30, -0.42, 0.37), (0, -0.135, 0.320), 90), glide=((0.5, 1.2, 1.9), (0, 2.6, 0.42), 42), below=((0.35, 3.4, 5.3), (0, 5.2, 0.62), 90), half=((0.9, 6.6, 1.2), (0, 7.8, 0.42), 45), shut=((0.8, 9.6, 0.85), (0, 10.45, 0.42), 55))
    for n in a[2:] or V:
        at, to, lens = V[n]; cam.location = at; cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; sc.render.filepath = a[1].replace(".png", f"_{n}.png"); bpy.ops.render.render(write_still=True)
