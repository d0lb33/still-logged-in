"""The Halden 240: the player's car. A boxy four-door saloon of 1984, bottle green, slightly shabby, much loved. Our own invention.

  SHOT=front34 RES=1600 SAMPLES=64 Blender -b --factory-startup -P things/halden.py
  LOOK=front34,side ...                     quick pictures under strip lights, to judge the panels (nothing saved)

How it is made. The body is two shells, each a smooth surface with its own map: Low (sides, nose, tail, shoulder) and Up (screens, pillars, side windows, roof edge).
Panels are outlines cut from those maps, so every shut line, arch and window has a true folded edge and the reflections run on from one panel to the next.
+x is the driver's side. Everything is worked out for +x and turned over for the other side."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from thing import *  # noqa: E402,F401,F403
from thing import ART, C, K, MATS, bpy, meta, np  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import random  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402

PI = math.pi
rng = random.Random(1984)
thing(os.environ.get("AS", "halden"))

# ---------------------------------------------------------------- measures
YF, YR = -1.43, 1.22                   # axles
WR, TRACK = 0.31, 0.71                 # wheel radius, hub from the middle
ARCH = 0.362
YA, YB, YC = -0.600, 0.275, 1.105      # shut lines: front of the front door, between the doors, back of the back door
SILL = 0.232
EYE = (0.36, 0.18, 1.18)


# ---------------------------------------------------------------- curves
def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


class Line:
    """Smooth through a table."""
    def __init__(self, *pts):
        self.x, self.y = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
        d = np.diff(self.y) / np.diff(self.x)
        m = np.concatenate([[d[0]], (d[1:] + d[:-1]) / 2, [d[-1]]])
        m[1:-1] = np.where(d[1:] * d[:-1] <= 0, 0, m[1:-1])
        self.m = m

    def __call__(self, v):
        v = np.clip(np.asarray(v, float), self.x[0], self.x[-1])
        i = np.clip(np.searchsorted(self.x, v, side="right") - 1, 0, len(self.x) - 2)
        h = self.x[i + 1] - self.x[i]
        t = (v - self.x[i]) / h
        return (2 * t**3 - 3 * t**2 + 1) * self.y[i] + (t**3 - 2 * t**2 + t) * h * self.m[i] + (3 * t**2 - 2 * t**3) * self.y[i + 1] + (t**3 - t**2) * h * self.m[i + 1]


def bez(a, b, c, t):
    t = np.asarray(t)[..., None]
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c


HW = Line((-2.30, 0.782), (-2.10, 0.806), (-1.75, 0.829), (-1.43, 0.842), (-0.70, 0.857), (0.10, 0.860), (0.80, 0.858), (1.22, 0.852), (1.80, 0.834), (2.30, 0.803))
ZS = Line((-2.30, 0.782), (-2.00, 0.812), (-1.43, 0.856), (-0.70, 0.898), (0.20, 0.914), (1.10, 0.926), (1.60, 0.934), (2.30, 0.926))
CROWN = Line((-2.30, 0.012), (-1.90, 0.026), (-1.30, 0.040), (-0.72, 0.042), (-0.45, 0.0), (1.30, 0.0), (1.50, 0.016), (2.00, 0.018), (2.30, 0.014))


def T(x, y):
    """Height of the bonnet, the shoulder and the boot."""
    x, y = np.abs(np.asarray(x, float)), np.asarray(y, float)
    z = ZS(y) + CROWN(y) * (1 - np.clip(x / HW(y), 0, 1) ** 2.2)
    xb = 0.325 + (y + 2.2) * 0.085                                      # the raised middle of the bonnet, as wide as the grille at the nose
    z = z + 0.011 * (1 - ease((x - xb) / 0.040)) * (1 - ease((y + 0.80) / 0.2))
    z = z - 0.007 * (1 - ease((x - 0.40) / 0.03)) * ease((y - 1.66) / 0.05) * (1 - ease((y - 2.02) / 0.05))     # and the shallow pressing in the boot lid
    return z


class Shell:
    """A surface with a map (u, s) in about metres. P gives points, N outward normals."""
    hand = 1

    def N(self, u, s):
        e = 0.0015
        u, s = np.asarray(u, float), np.asarray(s, float)
        n = np.cross(self.P(u + e, s) - self.P(u - e, s), self.P(u, s + e) - self.P(u, s - e)) * self.hand
        return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)

    def find(self, target, start, use=(0, 1, 2)):
        """The place on the map of a point in space, going by the named coordinates."""
        q = np.array(start, float)
        for _ in range(40):
            p = self.P(q[:1], q[1:])[0]
            r = np.array([target[k] - p[k] for k in use])
            e = 1e-4
            J = np.stack([(self.P(q[:1] + e, q[1:])[0] - p)[list(use)] / e, (self.P(q[:1], q[1:] + e)[0] - p)[list(use)] / e], 1)
            d = np.linalg.lstsq(J, r, rcond=None)[0]
            q += np.clip(d, -0.2, 0.2)
            if np.abs(d).max() < 1e-7:
                break
        return float(q[0]), float(q[1])


class Low(Shell):
    """u runs round the car from the middle of the nose, along the side, to the middle of the tail. s is height above the shoulder below it, distance inward beyond it."""
    def __init__(self):
        front = lambda x: -2.225 + 0.055 * (np.abs(x) / 0.8) ** 2.2
        rear = lambda x: 2.215 - 0.050 * (np.abs(x) / 0.8) ** 2.2
        ya = yb = 0.0
        ya, yb = -2.17, 2.16
        for _ in range(30):
            ya, yb = float(front(HW(ya))), float(rear(HW(yb)))
        xa, xb = float(HW(ya)), float(HW(yb))
        self.corner = (ya, yb)
        LA, LB = 0.130, 0.118
        q = [(x, float(front(x))) for x in np.linspace(0, xa - LA, 400)]
        a = np.array(q[-1]); c = np.array([float(HW(ya + LA)), ya + LA])
        q += [tuple(p) for p in bez(a, np.array([xa, ya]), c, np.linspace(0, 1, 90)[1:-1])]
        i1 = len(q)
        q += [(float(HW(y)), y) for y in np.linspace(ya + LA, yb - LB, 2200)]
        i2 = len(q) - 1
        a = np.array(q[-1]); c = np.array([xb - LB, float(rear(xb - LB))])
        q += [tuple(p) for p in bez(a, np.array([xb, yb]), c, np.linspace(0, 1, 90)[1:])]
        i3 = len(q) - 1
        q += [(x, float(rear(x))) for x in np.linspace(xb - LB, 0, 400)[1:]]
        q = np.array(q)
        k = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        self.k, self.q, self.U = k, q, k[-1]
        self.ends = (k[399], k[i1], k[i2], k[i3])
        self.r = Line((0, 0.036), (0.65, 0.036), (1.0, 0.030), (4.0, 0.026), (self.U, 0.030))

    def plan(self, u):
        return np.stack([np.interp(u, self.k, self.q[:, 0]), np.interp(u, self.k, self.q[:, 1])], -1)

    def turn(self, u):
        """How far the wall has turned from the end faces (0) to the side (1), and which end."""
        a, b, c, d = self.ends
        return ease((u - a) / (b - a)) * (1 - ease((u - c) / (d - c)))

    def wall(self, u, s):
        p, w = self.plan(u), self.turn(u)
        za = T(p[:, 0], p[:, 1])
        z = za + s
        y = p[:, 1]
        side = 0.020 * np.clip((s + 0.32) / 0.32, 0, 1) ** 2 + 0.055 * np.clip((0.47 - z) / 0.27, 0, 1) ** 1.9 + 0.0055 * ease((s + 0.098) / 0.016)
        for ya in (YF, YR):              # the arch lips stand proud
            d = arch_far(y - ya, z)
            side = side - 0.010 * (1 - ease((d - ARCH - 0.004) / 0.045)) * (d > ARCH - 0.03)
        nose, tail = 0.075 * (z - 0.55) + 0.06 * np.clip((0.44 - z) / 0.2, 0, 1) ** 2, 0.085 * (z - 0.55) + 0.07 * np.clip((0.46 - z) / 0.2, 0, 1) ** 2
        end = np.where(y < 0, nose, tail)
        d = w * side + (1 - w) * end
        a = w * PI / 2
        n = np.stack([-np.sin(a), np.where(y < 0, 1, -1) * np.cos(a)], -1)
        return p, n, d, za

    def P(self, u, s):
        u, s = np.broadcast_arrays(np.atleast_1d(np.asarray(u, float)), np.atleast_1d(np.asarray(s, float)))
        sign = np.where(u < 0, -1.0, 1.0)
        u = np.abs(u)
        sign = np.where(u > self.U, -1.0, sign)
        u = np.where(u > self.U, 2 * self.U - u, u)
        r = self.r(u)

        def side(s):
            p, n, d, za = self.wall(u, s)
            return np.stack([p[:, 0] + n[:, 0] * d, p[:, 1] + n[:, 1] * d, za + s], -1)

        def top(s):
            p, n, _, _ = self.wall(u, s * 0)
            d0 = self.wall(u, 0 * s)[2]
            x, y = p[:, 0] + n[:, 0] * (s + d0), p[:, 1] + n[:, 1] * (s + d0)
            return np.stack([x, y, T(x, y)], -1)
        A, V, B = side(-r), side(0 * r), top(r)
        t = np.clip((s + r) / (2 * r), 0, 1)
        f = bez(A, V, B, t)
        out = np.where((s <= -r)[:, None], side(np.minimum(s, -r)), np.where((s >= r)[:, None], top(np.maximum(s, r)), f))
        out[:, 0] *= sign
        return out

    def u(self, y):
        return float(np.interp(y, self._y, self._k))

    def ux(self, x, rear=False):
        """u on the nose (or the tail) at x."""
        a, b, c, d = self.ends
        if rear:
            i = self.k >= c
            return float(np.interp(x, self.q[i, 0][::-1], self.k[i][::-1])) if x >= 0 else 2 * self.U - self.ux(-x, True)
        i = self.k <= b
        return float(np.interp(abs(x), self.q[i, 0], self.k[i])) * (1 if x >= 0 else -1)

    def at(self, y, z):
        """A point on the side, by y and height."""
        u = self.u(y)
        p = self.plan(np.array([u]))[0]
        return (u, z - float(T(p[0], p[1])))

    def end(self, x, z, rear=False):
        u = self.ux(x, rear)
        p = self.plan(np.array([abs(u) if u <= self.U else 2 * self.U - u]))[0]
        return (u, z - float(T(p[0], p[1])))


def arch_far(dy, z):
    """Distance from the hub, for an arch slightly squarer than a circle."""
    dz = z - WR
    p = 2.35
    return (np.abs(dy) ** p + np.abs(dz) ** p) ** (1 / p)


low = Low()
_i = (low.k >= low.ends[0]) & (low.k <= low.ends[3])
low._y, low._k = np.maximum.accumulate(low.q[_i, 1]), low.k[_i]


class Flat(Shell):
    """Seen from above: u is x, s is y."""
    def __init__(self, f):
        self.f = f

    def P(self, u, s):
        u, s = np.broadcast_arrays(np.atleast_1d(np.asarray(u, float)), np.atleast_1d(np.asarray(s, float)))
        return np.stack([u, s, self.f(u, s)], -1)


top = Flat(T)


class Up(Shell):
    """The glasshouse: u from the middle of the windscreen round to the middle of the back window, s up the wall, and beyond HGT in over the roof."""
    HGT = 0.445
    LEN = (0.76, 1.76, 0.76)
    r = 0.042

    def __init__(self):
        self.U = sum(self.LEN)
        self.c1, self.c2 = self.LEN[0], self.LEN[0] + self.LEN[1]

    def base(self, u):
        a, b = self.c1, self.c2
        ay, cy = -0.605, 1.475
        ax, cx = float(HW(ay)) - 0.050, float(HW(cy)) - 0.052
        t = u / a
        f = np.stack([ax * t, -0.735 + (ay + 0.735) * np.abs(t) ** 2.3], -1)
        y = ay + (cy - ay) * (u - a) / (b - a)
        m = np.stack([HW(y) - 0.050, y], -1)
        t = (self.U - u) / self.LEN[2]
        r = np.stack([cx * t, 1.560 + (cy - 1.560) * np.abs(t) ** 2.3], -1)
        return np.where((u < a)[:, None], f, np.where((u > b)[:, None], r, m))

    def head(self, u):
        a, b = self.c1, self.c2
        ay, cy = -0.185, 1.140
        X = lambda y: 0.638 - 0.020 * ((y - 0.45) / 0.65) ** 2
        t = u / a
        f = np.stack([X(ay) * t, -0.262 + (ay + 0.262) * np.abs(t) ** 2.3], -1)
        y = ay + (cy - ay) * (u - a) / (b - a)
        m = np.stack([X(y), y], -1)
        t = (self.U - u) / self.LEN[2]
        r = np.stack([X(cy) * t, 1.190 + (cy - 1.190) * np.abs(t) ** 2.3], -1)
        return np.where((u < a)[:, None], f, np.where((u > b)[:, None], r, m))

    def round_(self, fn, u):
        q = fn(u)
        for c, e, g in ((self.c1, 0.062, 0.062), (self.c2, 0.070, 0.070)):
            k = (u > c - e) & (u < c + g)
            if k.any():
                o = np.ones(k.sum())
                q[k] = bez(fn(o * (c - e)), fn(o * c), fn(o * (c + g)), (u[k] - c + e) / (e + g))
        return q

    def wall(self, u, s):
        b, h = self.round_(self.base, u), self.round_(self.head, u)
        zb = T(b[:, 0], b[:, 1]) - 0.004
        zt = roof(h[:, 0], h[:, 1])
        k = s / self.HGT
        e = 0.003
        d = self.round_(self.base, u + e) - self.round_(self.base, u - e)
        n = np.stack([d[:, 1], -d[:, 0]], -1)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        bulge = (0.014 * 4 * k * (1 - k))[:, None]
        q = b + (h - b) * k[:, None] + n * bulge
        return np.stack([q[:, 0], q[:, 1], zb + (zt - zb) * k], -1), n

    def P(self, u, s):
        u, s = np.broadcast_arrays(np.atleast_1d(np.asarray(u, float)), np.atleast_1d(np.asarray(s, float)))
        sign = np.where((u < 0) | (u > self.U), -1.0, 1.0)
        u = np.abs(u)
        u = np.where(u > self.U, 2 * self.U - u, u)
        H, r = self.HGT, self.r
        A, _ = self.wall(u, np.full(len(u), H - r))
        V, n = self.wall(u, np.full(len(u), H))
        xy = V[:, :2] - n * r
        B = np.stack([xy[:, 0], xy[:, 1], roof(xy[:, 0], xy[:, 1])], -1)
        f = bez(A, V, B, np.clip((s - H + r) / (2 * r), 0, 1))
        out = np.where((s <= H - r)[:, None], self.wall(u, np.minimum(s, H - r))[0], f)
        far = s > H + r
        if far.any():
            xy = V[:, :2] - n * (s - H)[:, None]
            out = np.where(far[:, None], np.stack([xy[:, 0], xy[:, 1], roof(xy[:, 0], xy[:, 1])], -1), out)
        out[:, 0] *= sign
        return out

    def at(self, y, z):
        """A point on the side windows' wall by y and height."""
        h = (z - 0.92) / 0.46
        u = self.c1 + self.LEN[1] * (y - (-0.605 + 0.42 * h)) / (2.08 - 0.755 * h)
        return self.find((0, y, z), (np.clip(u, self.c1 - 0.05, self.c2 + 0.05), h * self.HGT), (1, 2))


ROOFC = Line((-0.27, 0.014), (-0.05, 0.036), (0.40, 0.052), (0.85, 0.046), (1.20, 0.018))


def roof(x, y):
    x, y = np.abs(np.asarray(x, float)), np.asarray(y, float)
    w = 0.638 - 0.020 * ((y - 0.45) / 0.65) ** 2
    return 1.380 - 0.014 * ((y - 0.45) / 0.65) ** 2 + ROOFC(y) * (1 - np.clip(x / w, 0, 1.1) ** 2.4)


up = Up()
lid = Flat(roof)


# ---------------------------------------------------------------- cutting panels from the shells
DENTS = [(-0.86, 0.66, 0.565, 0.085, 0.011), (-0.86, 0.72, 0.60, 0.040, 0.005), (-0.80, -1.93, 0.66, 0.060, 0.007), (0.45, 2.2, 0.47, 0.05, 0.004), (0.25, -1.62, 0.90, 0.035, 0.0022), (-0.33, -1.15, 0.93, 0.030, 0.0018)]


def bend(W, N, move=None):
    """Knocks: the skin goes in, and the shine with it."""
    D, G = np.zeros(len(W)), np.zeros_like(W)
    for x, y, z, r, d in DENTS:
        q = W - np.array([x, y, z])
        g = d * np.exp(-(q**2).sum(1) / r**2)
        D += g
        G += (-2 * q / r**2) * g[:, None]
    n = N + (G - N * (G * N).sum(1, keepdims=True))
    return W - N * D[:, None], n / np.linalg.norm(n, axis=1, keepdims=True)


def dense(p, d=0.035, closed=True):
    out = []
    p = [tuple(q) for q in p]
    for a, b in zip(p, p[1:] + (p[:1] if closed else [])):
        n = max(1, int(math.dist(a, b) / d + 0.5))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    out = out if closed else out + [p[-1]]
    return [q for i, q in enumerate(out) if math.dist(q, out[i - 1]) > 1e-5 or (not closed and i == 0)]


def over(l, closed=True):
    """More points where a line on the lower shell goes over the shoulder."""
    out = []
    for i, a in enumerate(l):
        out.append(a)
        if i == len(l) - 1 and not closed:
            break
        b = l[(i + 1) % len(l)]
        if abs(b[1] - a[1]) > 0.012 and min(a[1], b[1]) < 0.034 and max(a[1], b[1]) > -0.034:
            n = max(2, int(abs(b[1] - a[1]) / 0.009))
            out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n)]
    return out


def corners(p, n=5):
    """A polygon of (a, b) or (a, b, radius) with its corners rounded."""
    out = []
    for i, q in enumerate(p):
        if len(q) < 3 or not q[2]:
            out.append(tuple(q[:2])); continue
        a, b, c = np.array(p[i - 1][:2]), np.array(q[:2]), np.array(p[(i + 1) % len(p)][:2])
        r = min(q[2], 0.49 * np.linalg.norm(a - b), 0.49 * np.linalg.norm(c - b))
        A, B = b + (a - b) / np.linalg.norm(a - b) * r, b + (c - b) / np.linalg.norm(c - b) * r
        out += [tuple(v) for v in bez(A, b, B, np.linspace(0, 1, n + 1))]
    return out


def within(x, y, p):
    q = np.zeros(len(x), bool)
    p = np.array(p)
    for (x0, y0), (x1, y1) in zip(p, np.roll(p, -1, 0)):
        if y0 != y1:
            q ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return q


def area(p):
    p = np.array(p); q = np.roll(p, -1, 0)
    return float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum()) / 2


def frame(sh, loop, off=0.0, closed=True, skip=None):
    """Points, normals and the direction to the left of travel along a line on a shell."""
    A = np.array(loop)
    W, N = sh.P(A[:, 0], A[:, 1]), sh.N(A[:, 0], A[:, 1])
    n = len(W)
    seg = np.roll(W, -1, 0) - W
    seg /= np.maximum(np.linalg.norm(seg, axis=1, keepdims=True), 1e-9)
    ok = np.ones(n, bool) if skip is None else ~skip
    if not closed:
        ok[-1] = False
    a, b = np.roll(seg, 1, 0), seg
    ka, kb = np.roll(ok, 1), ok
    t = a * ka[:, None] + b * kb[:, None]
    t = np.where(np.linalg.norm(t, axis=1, keepdims=True) < 1e-6, b, t)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    L = np.cross(N, t) * sh.hand
    L /= np.linalg.norm(L, axis=1, keepdims=True)
    cos = np.where(ka & kb, np.maximum((t * b).sum(1), 0.62), 1.0)
    return W + N * off, N, L / cos[:, None], ok


GAP = 0.002
ROWS = {}


def skin(sh, outline, m, name, holes=(), open_=None, hem=0.014, off=0.0, step=0.055, side=1, rows=(), inside=False, dent=True, gap=GAP, uv=None, back=False, more=None):
    """One panel. open_(u, s): true where the panel runs on into another, so has no folded edge there. rows: extra lines of points, where the surface bends."""
    loops = []
    for i, l in enumerate([outline, *holes]):
        l = dense(l, step * 0.8)
        if sh is low:
            l = over(l)
        if (area(l) > 0) != (i == 0):
            l = l[::-1]
        loops.append(l)
    pts, ed, k = [], [], 0
    for l in loops:
        pts += l
        ed += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
        k += len(l)
    A = np.array(pts)
    lo, hi = A.min(0), A.max(0)
    us = np.linspace(lo[0], hi[0], max(2, int((hi[0] - lo[0]) / step) + 1))
    ss = list(np.linspace(lo[1], hi[1], max(2, int((hi[1] - lo[1]) / step) + 1)))
    ss = [v for v in ss if all(abs(v - r) > step * 0.35 for r in rows)] + [r for r in rows if lo[1] < r < hi[1]]
    gu, gs = [g.ravel() for g in np.meshgrid(us, ss)]
    if more is not None:
        gu, gs = np.concatenate([gu, [q[0] for q in more]]), np.concatenate([gs, [q[1] for q in more]])
    if sh is low:
        y, z = low.plan(np.clip(np.abs(gu), 0, low.U)).T[1], None
        x = low.plan(np.clip(np.abs(gu), 0, low.U)).T[0]
        z = T(x, y) + gs
        ok = np.ones(len(gu), bool)
        for yc in (YF, YR):
            ok &= ~((arch_far(y - yc, z) < ARCH + 0.058) & (gu > 0.75) & (gu < low.U - 0.7))
        gu, gs = gu[ok], gs[ok]
        for yc in (YF, YR):
            for lift in (0.009, 0.020, 0.032, 0.044, 0.056):
                q = np.array([low.at(*v) for v in arch(yc, 40, lift)])
                gu, gs = np.concatenate([gu, q[:, 0]]), np.concatenate([gs, q[:, 1]])
    ok = within(gu, gs, loops[0])
    for h in loops[1:]:
        ok &= ~within(gu, gs, h)
    gu, gs = gu[ok], gs[ok]
    if len(gu):
        a, b = A, np.concatenate([np.roll(np.array(l), -1, 0) for l in loops])
        ab = b - a
        q = np.stack([gu, gs], 1)[:, None] - a[None]
        t = np.clip((q * ab[None]).sum(2) / np.maximum((ab**2).sum(1), 1e-12), 0, 1)
        d = np.linalg.norm(q - ab[None] * t[..., None], axis=2).min(1)
        ok = d > min(0.007, step * 0.3)
        pts = pts + list(zip(gu[ok], gs[ok]))
    vs, _, fs, orig, *_ = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-7)
    V, F = np.array([tuple(v) for v in vs]), np.array([tuple(f) for f in fs])
    c = V[F].mean(1)
    keep = within(c[:, 0], c[:, 1], loops[0])
    for h in loops[1:]:
        keep &= ~within(c[:, 0], c[:, 1], h)
    F = F[keep]
    a = V[F]
    ar = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])
    F = np.where((ar < 0)[:, None], F[:, ::-1], F)[np.abs(ar) > 1e-11]
    P_, N_ = sh.P(V[:, 0], V[:, 1]), sh.N(V[:, 0], V[:, 1])
    P_ = P_ + N_ * off
    where = {}
    for i, o in enumerate(orig):
        for j in o:
            where[j] = i
    P2, N2, F2 = [P_], [N_], [F]
    base, k = len(P_), 0
    if hem:
        for l in loops:
            n = len(l)
            L_ = np.array(l)
            mid = (L_ + np.roll(L_, -1, 0)) / 2
            skip = np.array([bool(open_(*q)) for q in mid]) if open_ else np.zeros(n, bool)
            W, N, L, ok = frame(sh, l, off, True, skip)
            free = ok | np.roll(ok, 1)
            idx = np.array([where[k + i] for i in range(n)])
            P_[idx[free]] = (W + L * (gap + 0.0014))[free]
            for a, o, nn in ((gap + 0.0004, -0.0009, N * 0.72 - L * 0.7), (gap, -0.0024, -L), (gap, -hem, -L)):
                P2.append(W + L * a + N * o); N2.append(nn / np.linalg.norm(nn, axis=1, keepdims=True))
            r = [idx, base + np.arange(n), base + n + np.arange(n), base + 2 * n + np.arange(n)]
            for a, b in zip(r, r[1:]):
                for i in range(n):
                    if ok[i]:
                        j = (i + 1) % n
                        F2.append(np.array([(a[j], a[i], b[i]), (a[j], b[i], b[j])]))
            base += 3 * n
            k += n
    W, N, F = np.concatenate(P2), np.concatenate(N2), np.concatenate(F2)
    if sh.hand < 0:
        F = F[:, ::-1]
    if side < 0:
        W, N, F = W * (-1, 1, 1), N * (-1, 1, 1), F[:, ::-1]
    if dent:
        W, N = bend(W, N)
    if back:
        F, N = F[:, ::-1], -N
    used = np.unique(F)
    re = np.zeros(len(W), int); re[used] = np.arange(len(used))
    o = mesh(W[used].tolist(), re[F].tolist(), m, name, smooth=180)
    o.data.normals_split_custom_set_from_vertices(N[used].tolist())
    if uv:
        t = o.data.uv_layers.new(name="Tile")
        VV = np.concatenate([V, np.zeros((len(W) - len(V), 2))])[used]
        for l in o.data.loops:
            q = VV[l.vertex_index]
            t.data[l.index].uv = uv(*q)
        o["own"] = True
    if inside:
        o["inside"] = True
    return o


def bead(sh, path, profile, m, name, closed=True, side=1, step=0.04, off=0.0, smooth=40, inside=False, caps=True, dent=False, raw=False, tip=False):
    """A trim run along a line on a shell. profile: [(to the left of travel, outward)]."""
    l = path if raw else dense(path, step, closed)
    if sh is low and not raw:
        l = over(l, closed)
    if tip:                                                      # the ends are drawn in, not sawn off
        a, b = np.array(l[0]), np.array(l[1]); c, d = np.array(l[-1]), np.array(l[-2])
        l = [l[0], tuple(a + (b - a) / np.linalg.norm(b - a) * 0.004)] + l[1:-1] + [tuple(c + (d - c) / np.linalg.norm(d - c) * 0.004), l[-1]]
    W, N, L, _ = frame(sh, l, off, closed)
    k, n = len(profile), len(l)
    q_ = np.ones(n)
    if tip:
        q_[0] = q_[-1] = 0.55
    V = np.concatenate([W + L * (a * (0.5 + 0.5 * q_))[:, None] + N * (o * q_ if o > 0 else o * np.ones(n))[:, None] for a, o in profile])
    F = []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        F += [(q * n + i, q * n + j, (q + 1) * n + j, (q + 1) * n + i) for q in range(k - 1)]
    if caps and not closed:
        F += [[q * n for q in range(k)], [q * n + n - 1 for q in range(k)][::-1]]
    if side < 0:
        V, F = V * (-1, 1, 1), [q[::-1] for q in F]
    if dent:
        V, _ = bend(V, np.repeat(N[None], k, 0).reshape(-1, 3) * ((-1 if side < 0 else 1), 1, 1))
    o = mesh(V.tolist(), [q[::-1] for q in F], m, name, smooth=smooth)
    if inside:
        o["inside"] = True
    return o


def seam(sh, path, m, closed=True, side=1, depth=0.013, w=0.010, name="Shut line"):
    """What you see down a gap between panels."""
    return bead(sh, path, [(w, -depth + 0.001), (0.0, -depth), (-w, -depth + 0.001)], m, name, closed, side, 0.10, caps=False)


# ---------------------------------------------------------------- surfaces
paint = mat("Body paint", None, 1, (0.0065, 0.034, 0.021), 0.28, coat=1.0, dirt=0.30, low=0.35, stain=0.16, stain_scale=1.4)
black = mat("Black trim", None, 1, (0.012, 0.012, 0.012), 0.42, dirt=0.35, stain=0.3, stain_scale=3)
rubber = mat("Rubber", None, 1, (0.017, 0.017, 0.0175), 0.55, coat=0.15, dirt=0.4, stain=0.35, stain_scale=5)
dark = mat("Underbody", None, 1, (0.010, 0.0095, 0.009), 0.85, dirt=0.5, stain=0.4, stain_scale=4)
chrome = mat("Dull chrome", None, 1, (0.50, 0.49, 0.47), 0.17, metal=1.0, dirt=0.35, stain=0.3, stain_scale=9)
satin = mat("Badge metal", None, 1, (0.56, 0.55, 0.52), 0.26, metal=0.55, dirt=0.0, stain=0.2, stain_scale=30)
pane = glass("Car glass", (0.80, 0.87, 0.84), dirt=0.12, rough=0.02, rain=True)

SHOULDER = [-0.036, -0.018, 0.0, 0.018, 0.036]
SWAGE = [-0.104, -0.098, -0.092, -0.086, -0.080]
BENDS = SWAGE + SHOULDER
L = low.at
U = up.at
arch = lambda yc, n=40, lift=0.0: [(yc + (ARCH + lift) * math.copysign(abs(math.cos(a)) ** (2 / 2.35), math.cos(a)), WR + (ARCH + lift) * max(0, math.sin(a)) ** (2 / 2.35)) for a in np.linspace(0, PI, n)]


def body():
    zc = lambda u: low.plan(np.array([u]))[0]
    US = low.u(-2.02)                                            # where the lamp unit ends on the side
    zl0, zl1 = 0.588, 0.768                                      # foot and head of the lamps and grille
    F0 = lambda x, z: low.end(x, z)
    bs = 0.050                                                   # the bonnet's shut line, in from the shoulder
    # ---- front wings with the nose panel
    a, b, c, d = low.ends
    line = [(u, bs) for u in np.linspace(0, low.u(-0.735), 70)]
    lower = [L(y, z) for y, z in arch(YF)]
    zs = lambda u, z: (u, z - float(T(*zc(u))))
    foot = [zs(u, SILL + 0.012 * (1 - low.turn(np.array([u]))[0])) for u in np.linspace(low.u(YF - ARCH), 0, 24)]
    notch = [zs(u, zl0) for u in np.linspace(0, US, 20)] + [zs(u, zl1) for u in np.linspace(US, 0, 20)]
    A = [low.at(YA, z) for z in np.linspace(0.90, SILL, 9)]
    wing = line + [(low.u(-0.70), 0.052), (low.u(YA), 0.052)] + A + [L(YF + ARCH + 0.004, SILL)] + lower + foot + notch
    for q in (1, -1):
        skin(low, wing, paint, "Front wing", open_=lambda u, s: abs(u) < 1e-6, side=q, rows=BENDS, step=0.060)
    # ---- bonnet
    edge = [tuple(low.P(u, bs)[0][:2]) for u, _ in line]
    back = [(x, float(up.base(np.array([up.c1 * x / 0.807]))[0][1]) - 0.052) for x in np.linspace(edge[-1][0] - 0.012, 0, 16)]
    half = edge + back
    bonnet = half + [(-x, y) for x, y in half[::-1]][1:-1]
    skin(top, bonnet, paint, "Bonnet", step=0.052, rows=[-2.12, -2.09])
    # ---- doors, below the glass
    out = {}
    ds = 0.034
    out["front"] = [L(YA, SILL + 0.0)[0:2]] and corners([(*L(YA, SILL), 0.010), (*L(YB, SILL), 0.010), (low.u(YB), ds), (low.u(YA), ds)])
    pa = [q for q in arch(YR, 40, 0.005) if q[0] < YC - 0.006 and q[1] > SILL]
    pa = sorted(pa, key=lambda q: q[1])
    pa = [(y, z) for y, z in pa if y < YR]
    out["rear"] = corners([(*L(YB, SILL), 0.010), (*L(pa[0][0], SILL), 0.004)] + [L(*q) for q in pa] + [(*L(YC, pa[-1][1] + 0.0035), 0.003), (low.u(YC), ds), (low.u(YB), ds)])
    for q in (1, -1):
        dm = [(low.u(0.66 + 0.02 * i), low.at(0.66, 0.565)[1] + 0.02 * j) for i in range(-8, 9) for j in range(-8, 9)] if q < 0 else None
        skin(low, out["front"], paint, "Front door", side=q, rows=BENDS)["door"] = "f"
        skin(low, out["rear"], paint, "Rear door", side=q, rows=BENDS, more=dm)
    # ---- rear wings: the side and round the corner, then the flat beside the boot
    bx = 0.625
    ub = low.ux(bx, True)
    r = 0.030
    aft = [L(y, z) for y, z in arch(YR)][::-1]
    k = next(i for i, q in enumerate(aft) if q[0] > low.u(YC))
    zlt, zlb = 0.862, 0.640                                      # the tail lamps
    ut = low.u(2.045)
    side = [(low.u(YC), r)] + [(u, r) for u in np.linspace(low.u(YC), ub, 50)][1:] + [zs(ub, z) for z in (0.90, zlt)]
    side += [zs(u, zlt) for u in np.linspace(ub, ut, 16)][1:] + [zs(u, zlb) for u in np.linspace(ut, ub, 16)] + [zs(ub, 0.60), zs(ub, 0.585)]
    side += [zs(u, 0.585) for u in np.linspace(ub, low.U, 14)][1:] + [zs(u, 0.27) for u in np.linspace(low.U, low.u(YR + ARCH), 30)] + [L(YR + ARCH, WR)] 
    side += aft[::-1][:len(aft) - k] + [L(YC, WR + (ARCH ** 2.35 - (YR - YC) ** 2.35) ** (1 / 2.35))]
    pts = [q for i, q in enumerate(side) if i == 0 or math.dist(q, side[i - 1]) > 1e-5]
    tp = [tuple(low.P(u, r)[0][:2]) for u in np.linspace(low.u(YC), ub, 50)]
    flat = tp + [(bx, 1.74), (bx, 1.66), (bx, 1.53), (0.70, 1.49), (0.775, 1.42), (0.785, YC)]
    flap = corners([(*L(1.775, 0.715), 0.018), (*L(1.915, 0.715), 0.018), (*L(1.915, 0.838), 0.018), (*L(1.775, 0.838), 0.018)])
    skin(low, flap, paint, "Fuel flap", side=-1, step=0.028); seam(low, flap, dark, side=-1)
    for q in (1, -1):
        skin(low, pts, paint, "Rear wing", [flap] if q < 0 else (), side=q, rows=BENDS, open_=lambda u, s: abs(s - r) < 1e-6 or abs(u - low.U) < 1e-6)
        skin(top, flat, paint, "Rear wing top", side=q, step=0.05, open_=lambda x, y: x > 0.63 or y < 1.54)
    # ---- boot lid: over the edge and down the back in one piece
    bt = [(u, 1.600 + 0.0) for u in np.linspace(ub, 2 * low.U - ub, 2)]
    deck = lambda x: float(up.base(np.array([up.U - up.LEN[2] * abs(x) / 0.785]))[0][1]) + 0.045
    head = [(low.ux(x, True), float(low.plan(np.array([low.ux(abs(x), True)]))[0][1]) - deck(x)) for x in np.linspace(bx, -bx, 21)]
    foot = [(u, zs(ub, 0.590)[1]) for u in np.linspace(2 * low.U - ub, ub, 12)]
    boot = corners([(*head[0], 0.03)] + head[1:-1] + [(*head[-1], 0.03)] + [(*foot[0], 0.015)] + foot[1:-1] + [(*foot[-1], 0.015)])
    skin(low, boot, paint, "Boot lid", rows=SHOULDER, step=0.052)
    # ---- the glasshouse: pillars and roof edge in one, with the screens and the doors cut out
    H = up.HGT
    zt = 1.352
    dft = [(-0.612, 0.90), (-0.205, zt - 0.004), (YB, zt + 0.006), (YB, 0.90)]
    df = [(*U(-0.592, 0.900), 0), (*U(-0.187, zt - 0.006), 0.03)] + [(*U(y, zt - 0.006 + 0.010 * (1 - ((y - 0.45) / 0.65) ** 2)), 0) for y in np.linspace(-0.10, 0.20, 5)] + [(*U(YB, zt + 0.003), 0.008), (*U(YB, 0.905), 0)]
    dr = [(*U(YB, 0.905), 0), (*U(YB, zt + 0.003), 0.008)] + [(*U(y, zt - 0.006 + 0.010 * (1 - ((y - 0.45) / 0.65) ** 2)), 0) for y in np.linspace(0.35, 0.86, 6)] + [(*U(0.972, zt - 0.010), 0.035), (*U(YC, 0.915), 0)]
    df, dr = corners(df), corners(dr)
    ws = [(0, 0.020), (0.700, 0.020, 0.05), (0.694, H - 0.030, 0.055), (0, H - 0.030)]
    rs = [(up.U, 0.020), (up.U - 0.690, 0.020, 0.06), (up.U - 0.682, H - 0.034, 0.06), (up.U, H - 0.034)]
    ws, rs = corners(ws), corners(rs)
    whole = [(0, 0.0)] + ws[1 - 1:] + [(0, H + up.r)] + [(u, H + up.r) for u in np.linspace(0, up.U, 70)][1:] + rs[::-1] + [(up.U, 0.0)] + [(u, 0.0) for u in np.linspace(up.U, 0, 40)][1:-1]
    rows = [H + up.r * k for k in (-1, -0.6, -0.2, 0.2, 0.6)]
    for q in (1, -1):
        skin(up, whole, paint, "Pillars", [df, dr], side=q, rows=rows, step=0.066, open_=lambda u, s: u < 1e-6 or u > up.U - 1e-6 or s > H + up.r - 1e-6 or s < 1e-6)
    rim = [tuple(up.P(u, H + up.r)[0][:2]) for u in np.linspace(0, up.U, 70)]
    skin(lid, rim + [(-x, y) for x, y in rim[::-1]][1:-1], paint, "Roof", hem=0, step=0.075)
    # ---- door frames round the side glass
    wf = corners([(*U(-0.505, 0.936), 0.03), (*U(-0.158, zt - 0.040), 0.035), (*U(0.240, zt - 0.030), 0.025), (*U(0.240, 0.946), 0.012)])
    wr = corners([(*U(0.312, 0.947), 0.012), (*U(0.312, zt - 0.030), 0.025), (*U(0.925, zt - 0.043), 0.045), (*U(1.036, 0.955), 0.03)])
    for q in (1, -1):
        skin(up, df, paint, "Front door frame", [wf], side=q, step=0.05)["door"] = "f"
        skin(up, dr, paint, "Rear door frame", [wr], side=q, step=0.05)
    for q in (1, -1):
        for sh, l in ((low, out["front"]), (low, out["rear"]), (up, df), (up, dr)):
            if l is out["front"] or l is df:                      # nothing may be left hanging across the open doorway
                e_ = [s_ > ds - 1e-4 for _, s_ in l] if sh is low else [s_ < min(v[1] for v in l) + 0.02 for _, s_ in l]
                k_ = max(range(len(l)), key=lambda i: (e_[i] and not e_[(i + 1) % len(l)]))
                run = [l[(k_ + i) % len(l)] for i in range(len(l) + 1)]
                f_ = [e_[(k_ + i) % len(l)] for i in range(len(l) + 1)]
                stop = next(i for i in range(1, len(run)) if f_[i])
                seam(sh, run[:stop + 1], dark, False, q)
                continue
            seam(sh, l, dark, side=q)
        seam(top, [(bx, 1.74), (bx, 1.55)], dark, False, q)
    seam(top, bonnet, dark); seam(low, boot, dark)
    return dict(ws=ws, rs=rs, wf=wf, wr=wr, df=df, dr=dr, door=out, bonnet=bonnet, boot=boot, zl=(zl0, zl1), US=US, tail=(zlb, zlt, ub, ut), H=H, zs=zs, edge=edge, back=back, bx=bx)


B = body()


# ---------------------------------------------------------------- pictures from the one sheet
SHEET, _book = ART / "halden_sheet.png", K.json.loads((ART / "halden_sheet.json").read_text())
pics = mat("Halden pictures", image=SHEET, rough=0.48, dirt=0.3, stain=0, coat=0.2)
cut = mat("Halden badges", image=SHEET, rough=0.30, dirt=0, stain=0, cutout=True)


SHEET2, _book2 = ART / "halden_more.png", K.json.loads((ART / "halden_more.json").read_text())
SECOND = {"headlamp", "mud", "tyre"}                           # names that are on the second sheet; the inside adds the rest


def rect(name, u, v, crop=(0, 0, 1, 1)):
    x, y, w, h = (_book2 if name in SECOND else _book)["at"][name]
    u, v = crop[0] + (crop[2] - crop[0]) * u, crop[1] + (crop[3] - crop[1]) * v
    n = _book["size"]
    return ((x + 0.75 + u * (w - 1.5)) / n, 1 - (y + h - 0.75 - v * (h - 1.5)) / n)


def picture(name, fn, m, nu=1, nv=1, crop=(0, 0, 1, 1), label="Picture", inside=False, smooth=180):
    """A picture laid on fn(a, b) -> point, a and b from 0 to 1, left to right and foot to head as you look at it."""
    V = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    o = mesh(V, F, m, label, smooth=smooth)
    t = o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        j, i = divmod(l.vertex_index, nu + 1)
        t.data[l.index].uv = rect(name, i / nu, j / nv, crop)
    o["own"] = True
    if inside:
        o["inside"] = True
    return o


def stamp(sh, name, u0, u1, s0, s1, m, side=1, off=0.0008, nu=8, nv=3, crop=(0, 0, 1, 1), label="Badge"):
    """A picture stuck to the body."""
    def fn(a, b):
        a = 1 - a if side < 0 else a
        u, s = np.array([u0 + (u1 - u0) * a]), np.array([s0 + (s1 - s0) * b])
        p, n = sh.P(u, s) * (side, 1, 1), sh.N(u, s) * (side, 1, 1)
        p, n = bend(p, n)
        return p[0] + n[0] * off
    return picture(name, fn, m, nu, nv, crop, label)


def rings(R, m, name, close=True, ends=True, smooth=50, inside=False, wrap=False):
    """A skin over a list of equal rings of points."""
    n, V = len(R[0]), [tuple(p) for r in R for p in r]
    F = []
    for k in range(len(R) if wrap else len(R) - 1):
        a, b = k * n, ((k + 1) % len(R)) * n
        F += [(a + i, a + (i + 1) % n, b + (i + 1) % n, b + i) for i in range(n if close else n - 1)]
    if ends and not wrap:
        F += [list(range(n))[::-1], [len(V) - n + i for i in range(n)]]
    o = mesh(V, F, m, name, smooth=smooth)
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
    if smooth < 180:
        o.data.set_sharp_from_angle(angle=math.radians(smooth))
    if inside:
        o["inside"] = True
    return o


def stand(sh, u, s, side=1, off=0.0):
    """A frame on the body: x to the right as you look at it, y up it, z out."""
    p, n = sh.P(u, s)[0], sh.N(u, s)[0]
    t = sh.P(u + 0.002, s)[0] - sh.P(u - 0.002, s)[0]
    if side < 0:
        p, n, t = p * (-1, 1, 1), n * (-1, 1, 1), -t * (-1, 1, 1)
    t /= np.linalg.norm(t); y = np.cross(n, t)
    M = Matrix.Identity(4)
    for i, v in enumerate((t, y, n, p + n * off)):
        for k in range(3):
            M[k][i] = v[k]
    return M


def stick(o, M):
    o.matrix_world = M @ o.matrix_basis
    return o


def mesh_of(o):
    return o


# ---------------------------------------------------------------- glass and the trim round it
lens_red = mat("Lens red", None, 1, (0.20, 0.007, 0.005), 0.10, coat=1.0, dirt=0.2, stain=0.2, stain_scale=20)
lens_amber = mat("Lens amber", None, 1, (0.42, 0.105, 0.008), 0.12, coat=1.0, dirt=0.2, stain=0.2, stain_scale=20)
lens_clear = mat("Lens clear", None, 1, (0.40, 0.41, 0.40), 0.10, coat=1.0, dirt=0.2, stain=0.2, stain_scale=20)
GLOWS = {"Tail lamp": ((1.0, 0.022, 0.006), 11, "lamps"), "Brake lamp": ((1.0, 0.026, 0.006), 34, "brake"), "Indicator": ((1.0, 0.26, 0.010), 22, "blink")}
g_head = glow("Headlamp", kelvin(3100), 42, "lamps")
g_tail = glow("Tail lamp", *GLOWS["Tail lamp"])
g_brake = glow("Brake lamp", *GLOWS["Brake lamp"])
g_blink = glow("Indicator", *GLOWS["Indicator"])
g_plate = glow("Plate lamp", kelvin(2800), 9, "lamps")
for m_ in (pane,):                                                # Blender turns the pane into a prism when seen from inside; the game does not
    t_ = m_.node_tree
    fr_ = next(n for n in t_.nodes if n.type == "FRESNEL"); geo_ = next(n for n in t_.nodes if n.type == "NEW_GEOMETRY")
    mr_ = t_.nodes.new("ShaderNodeMapRange"); mr_.inputs["To Min"].default_value, mr_.inputs["To Max"].default_value = 1.5, 1 / 1.5
    t_.links.new(geo_.outputs["Backfacing"], mr_.inputs["Value"]); t_.links.new(mr_.outputs[0], fr_.inputs[0])
lens_head = mat("Headlamp lens", image=SHEET2, rough=0.12, dirt=0.1, stain=0, coat=1.0, emit=(30, "lamps"))
lampglass = glass("Lamp glass", (0.93, 0.95, 0.94), dirt=0.25, rough=0.02)
mirror = mat("Mirror", None, 1, (0.80, 0.82, 0.82), 0.02, metal=1.0, dirt=0, stain=0)
RB = [(-0.013, 0.0), (-0.0125, 0.0045), (-0.007, 0.0075), (0.004, 0.0070), (0.012, 0.003), (0.013, -0.004)]
doors, PANES = {1: [], -1: []}, {}
GLASSES = {}                                                  # for the game: where each mirror is and which part of the mirror picture it shows


def looking(key, outline, M, z, name, aim=None):
    """The silvered face of a mirror. Its picture is what an eye behind the glass would see, so u runs along the car's +x."""
    lo, hi = np.min(outline, axis=0), np.max(outline, axis=0)
    at = dict(near=(0.0, 0.0, 1.0, 0.5), left=(0.0, 0.5, 0.5, 0.5), right=(0.5, 0.5, 0.5, 0.5))["near" if key == "in" else key]
    o = mesh([(a, b, z) for a, b in outline], [tuple(range(len(outline)))], mirror, name)
    X, Y, N_ = (M.to_3x3() @ Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    f = -1 if X.x < 0 else 1
    t = o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        a, b = outline[l.vertex_index]; u, v = (a - lo[0]) / (hi[0] - lo[0]), (b - lo[1]) / (hi[1] - lo[1])
        t.data[l.index].uv = (at[0] + at[2] * (u if f > 0 else 1 - u), at[1] + at[3] * (1 - v))
    o["own"] = True
    stick(o, M)
    if aim:                                                   # the glass turns a little on its pin inside the shell; what it shows is worked out from this
        N_ = Vector(aim).normalized(); Y = (Vector((0, 0, 1)) - N_ * N_.z).normalized(); X = Y.cross(N_); f = -1 if X.x < 0 else 1
    c = M @ Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, z)); r5 = lambda v: [round(float(q), 5) for q in v]
    GLASSES[key] = dict(center=r5(c), right=r5(X * f * (hi[0] - lo[0]) / 2), up=r5(Y * (hi[1] - lo[1]) / 2), out=r5(N_), picture=at)
    return o




def glazing():
    H, U_ = up.HGT, up.U
    for half, c, name in ((B["ws"], 0, "Windscreen"), (B["rs"], U_, "Back window")):
        l = half + [(2 * c - u, s) for u, s in half[::-1]]
        l = [q for i, q in enumerate(l) if math.dist(q, l[i - 1]) > 1e-4]
        l = l if area(l) > 0 else l[::-1]
        skin(up, l, pane, name, hem=0, off=-0.003, step=0.075)
        bead(up, l, RB, rubber, "Screen rubber", step=0.05)
        bead(up, l, [(-0.0065, 0.0068), (-0.0050, 0.0092), (0.0, 0.0092), (0.0015, 0.0066)], chrome, "Screen bright strip", step=0.05)
    for q in (1, -1):
        for l, name, k in ((B["wf"], "Front door glass", "f"), (B["wr"], "Rear door glass", "r")):
            l = l if area(l) > 0 else l[::-1]
            a = [skin(up, l, pane, name, hem=0, off=-0.016, step=0.08, side=q),
                 bead(up, l, [(-0.011, 0.0), (-0.0105, 0.0045), (-0.006, 0.0062), (0.0005, 0.0050), (0.002, 0.0)], chrome, "Window surround", side=q, step=0.05),
                 bead(up, l, [(0.001, 0.0035), (0.0055, 0.0020), (0.0100, -0.0060), (0.0105, -0.0160)], rubber, "Window channel", side=q, step=0.05)]
            if k == "f":
                doors[q] += a[1:]; PANES[q] = a[0]
        l = [U(0.800 + 0.0 * k, z) for k, z in enumerate(np.linspace(0.948, 1.325, 7))]
        bead(up, l, [(-0.011, -0.016), (-0.010, 0.001), (0.0, 0.003), (0.010, 0.001), (0.011, -0.016)], black, "Quarter light bar", False, q)
        # the bright moulding along the waist, broken at the doors; it runs on round the foot of the back window
        W = [(-0.012, -0.004), (-0.0115, 0.0085), (-0.006, 0.0130), (0.004, 0.0130), (0.0105, 0.0075), (0.011, -0.002)]
        for y0, y1, k in ((YA + 0.004, YB - 0.003, "f"), (YB + 0.003, YC - 0.004, "r")):
            o = bead(up, [(U(y, 0.924)[0], 0.007) for y in np.linspace(y0, y1, 14)], W, chrome, "Waist moulding", False, q, tip=True)
            if k == "f":
                doors[q].append(o)
        bead(up, [(u, 0.007) for u in np.linspace(U(YC + 0.002, 0.93)[0], U_, 40)], W, chrome, "Waist moulding", False, q, caps=False)
        # gutter
        lo, hi = U(-0.578, 0.935), U(-0.193, 1.342)
        g = [(lo[0] + (hi[0] - lo[0]) * k - 0.0125, lo[1] + (hi[1] - lo[1]) * k) for k in np.linspace(0, 1, 7)]
        g += [(U(-0.166, 1.3565)[0], U(-0.166, 1.3565)[1])] + [U(y, 1.3565 + 0.010 * (1 - ((y - 0.45) / 0.65) ** 2)) for y in np.linspace(-0.12, 0.955, 15)]
        bead(up, g, [(-0.004, -0.002), (-0.005, 0.0105), (-0.0030, 0.0125), (-0.0005, 0.0115), (0.0010, 0.0050), (0.0075, 0.0035), (0.0110, -0.001)], paint, "Roof gutter", False, q, step=0.045, tip=True)


glazing()


# ---------------------------------------------------------------- what is bolted on
def trim():
    zs = B["zs"]
    # scuttle: black louvred strip under the wipers
    back = B["back"]
    base = lambda x: float(up.base(np.array([up.c1 * abs(x) / 0.807]))[0][1])
    p = [(x, y - 0.012) for x, y in [(0.815, back[0][1])] + back] + [(-x, y - 0.012) for x, y in ([(0.815, back[0][1])] + back)[::-1]][1:]
    e = [(x, base(x) + 0.014) for x in np.linspace(-0.815, 0.815, 24)]
    skin(top, p + e, black, "Scuttle", hem=0, off=-0.0065, step=0.05)
    for i in range(-15, 16):
        if abs(i) == 0:
            continue
        x = i * 0.042
        y = base(x)
        bead(top, [(x - 0.016, y - 0.030), (x + 0.016, y - 0.030)], [(-0.007, -0.006), (-0.005, -0.0005), (0.001, 0.0005), (0.007, -0.006)], black, "Scuttle louvre", False)
    seam(top, [(x, y) for x, y in back] + [(-x, y) for x, y in back[::-1]][1:], dark, False)
    deck = [(low.P(u, s)[0][0], low.P(u, s)[0][1]) for u, s in ((low.ux(x, True), float(low.plan(np.array([low.ux(abs(x), True)]))[0][1]) - (float(up.base(np.array([up.U - up.LEN[2] * abs(x) / 0.785]))[0][1]) + 0.045)) for x in np.linspace(0.625, -0.625, 21))]
    base2 = lambda x: float(up.base(np.array([up.U - up.LEN[2] * abs(x) / 0.785]))[0][1])
    e = [(x, base2(x) - 0.015) for x in np.linspace(-0.77, 0.77, 24)]
    skin(top, [(0.70, 1.555)] + deck + [(-0.70, 1.555)] + e, paint, "Rear deck", off=-0.0004, hem=0.010, step=0.05)
    # sills
    ys = np.linspace(YF + ARCH + 0.002, YR - ARCH + 0.010, 22)
    for q in (1, -1):
        P0 = low.P(np.array([low.u(y) for y in ys]), np.array([low.at(y, SILL)[1] for y in ys]))
        prof = [(-0.010, 0.012), (-0.006, 0.0), (-0.0035, -0.004), (-0.004, -0.020), (-0.010, -0.045), (-0.022, -0.062), (-0.060, -0.066), (-0.13, -0.062)]
        rings([[(q * (p[0] + a), p[1], p[2] + b) for a, b in prof] for p in P0], black, "Sill", close=False, ends=False, smooth=40)
    # rubbing strip with a bright line let into it
    zr = 0.548
    prof = [(-0.019, -0.001), (-0.0185, 0.006), (-0.013, 0.0100), (0.013, 0.0100), (0.0185, 0.006), (0.019, -0.001)]
    line = [(-0.0050, 0.0098), (-0.0040, 0.0118), (0.0040, 0.0118), (0.0050, 0.0098)]
    dy = lambda yc, s: yc + s * (ARCH + 0.034) * (1 - ((zr - WR) / (ARCH + 0.03)) ** 2.35) ** (1 / 2.35)
    runs = ((dy(YF, 1), YA - 0.004, ""), (YA + 0.004, YB - 0.003, "f"), (YB + 0.003, dy(YR, -1), ""))
    for q in (1, -1):
        for y0, y1, k in runs:
            for pr, m, n in ((prof, rubber, "Rubbing strip"), (line, chrome, "Bright line")):
                o = bead(low, [low.at(y, zr) for y in np.linspace(y0, y1, max(3, int((y1 - y0) / 0.05)))], pr, m, n, False, q, dent=True, tip=True)
                if k:
                    doors[q].append(o)
    # door handles: a bright pull over a black cup
    for q in (1, -1):
        for y, k in ((YB - 0.125, "f"), (YC - 0.150, "r")):
            u, s = low.at(y, 0.792)
            M = stand(low, u, s, q)
            f = -1 if q < 0 else 1                               # the lock is toward the back of the car
            a = [rings([[(x * r, y_ * r, z) for x, y_ in corners([(-0.078, -0.022, 0.018), (0.078, -0.022, 0.018), (0.078, 0.022, 0.018), (-0.078, 0.022, 0.018)], 4)] for r, z in ((1.0, -0.002), (0.99, 0.0022), (0.95, 0.0032), (0.90, 0.0010), (0.80, -0.0004))], black, "Handle cup", smooth=60)]
            a.append(rings([[(x, 0.004 + b, z + c) for b, c in ((-0.010, -0.0035), (-0.010, 0.0015), (-0.006, 0.0040), (0.006, 0.0040), (0.010, 0.0010), (0.010, -0.0035))] for x, z in ((-0.072, 0.004), (-0.066, 0.0105), (-0.050, 0.0150), (0.0, 0.0165), (0.044, 0.0150), (0.050, 0.0110), (0.052, 0.0040))], chrome, "Door pull", smooth=50))
            a.append(lathe([(0.0001, 0.0068), (0.0068, 0.0068), (0.0086, 0.0050), (0.0088, 0.0)], chrome, "Door lock", 14, loc=(0.064, 0.002, 0.001)))
            for o in a:
                if f < 0:
                    o.data.transform(Matrix.Diagonal((-1, 1, 1, 1))); o.data.flip_normals(); o.location.x *= -1
                stick(o, M)
            if k == "f":
                doors[q] += a
    # mirrors on the front corners of the door glass
    for q in (1, -1):
        c = [(*U(-0.560, 0.934), 0.004), (*U(-0.445, 0.934), 0.004), (*U(-0.445, 0.995), 0.01), (*U(-0.505, 0.990), 0.01)]
        a = [skin(up, corners(c), black, "Mirror foot", hem=0.006, off=0.006, side=q)]
        cx, cy, cz = 0.905, -0.505, 0.985
        R = []
        for t, k in ((0.0, 0.62), (0.008, 0.80), (0.024, 0.95), (0.046, 1.0), (0.060, 0.985), (0.0615, 0.955)):
            R.append([(q * (cx + x * k), cy - 0.030 + t, cz + z * k) for x, z in corners([(-0.088, -0.048, 0.022), (0.082, -0.044, 0.026), (0.078, 0.046, 0.030), (-0.088, 0.050, 0.022)], 5)])
        a.append(rings(R, black, "Mirror shell", smooth=45))
        c_ = Vector((q * cx, cy + 0.0345, cz)); to = (Vector(EYE) - c_).normalized(); aim = (to + Vector((q * 0.10, 1, -0.035)).normalized()).normalized()
        n_ = Vector((aim.x * 0.42, 1, aim.z * 0.42)).normalized(); up_ = (Vector((0, 0, 1)) - n_ * n_.z).normalized(); x_ = up_.cross(n_); M = Matrix.Identity(4)
        for i, v in enumerate((x_, up_, n_, c_)):
            for k in range(3):
                M[k][i] = v[k]
        o = looking("left" if q > 0 else "right", [(-q * x * 0.92, z * 0.90) for x, z in corners([(-0.088, -0.048, 0.022), (0.082, -0.044, 0.026), (0.078, 0.046, 0.030), (-0.088, 0.050, 0.022)], 5)], M, 0.0, "Mirror glass", aim)
        if (M.to_3x3() @ o.data.polygons[0].normal).y < 0:
            o.data.flip_normals()
        a += [o, rings([[(q * x, y + 0.018 * math.cos(t), z + 0.014 * math.sin(t)) for t in np.linspace(0, 2 * PI, 10, endpoint=False)] for x, y, z in ((0.790, -0.500, 0.962), (0.815, -0.503, 0.966), (0.840, -0.506, 0.974))], black, "Mirror arm", smooth=60)]
        doors[q] += a
    # vent in the pillar behind the back door: five slots, our own idea
    for q in (1, -1):
        y0, y1, z0, z1 = 1.185, 1.262, 1.035, 1.215
        sl = lambda z: 0.40 * (1.10 - z)
        c = corners([(*U(y0 + sl(z0), z0), 0.012), (*U(y1 + sl(z0) , z0), 0.012), (*U(y1 + sl(z1), z1), 0.012), (*U(y0 + sl(z1), z1), 0.012)])
        skin(up, c, black, "Pillar vent", hem=0.004, off=0.0016, side=q)
        bead(up, c if area(c) > 0 else c[::-1], [(-0.004, 0.0), (-0.004, 0.004), (0.0, 0.0055), (0.004, 0.003)], chrome, "Vent rim", side=q)
        for i in range(6):
            z = z0 + 0.020 + i * 0.028
            bead(up, [U(y0 + sl(z) + 0.009, z), U(y1 + sl(z) - 0.009, z)], [(-0.009, 0.001), (-0.006, 0.0075), (-0.003, 0.0085), (0.006, 0.0015)], black, "Vent slat", False, q)
    # aerial on the wing by the passenger, not quite straight
    p, n = low.P(low.u(-0.93), 0.030)[0] * (-1, 1, 1), np.array([-0.10, 0.06, 1.0])
    lathe([(0.016, -0.002), (0.0155, 0.004), (0.010, 0.010), (0.007, 0.022), (0.0045, 0.026), (0.0001, 0.026)], black, "Aerial foot", 14, loc=tuple(p))
    q = lambda t: tuple(p + n * t + np.array([0.0, 0.035, 0]) * max(0, t - 0.35) ** 1.5)
    for t0, t1, r in ((0.02, 0.30, 0.0032), (0.30, 0.56, 0.0024), (0.56, 0.80, 0.0016)):
        tube([q(t) for t in np.linspace(t0, t1, 4)], r, chrome, "Aerial", res=1)
    lib_ball = lathe([(0.0001, -0.005), (0.0035, -0.0035), (0.005, 0.0), (0.0035, 0.0035), (0.0001, 0.005)], chrome, "Aerial tip", 8, loc=q(0.804))
    # name and number, in bright metal
    for word, x, z, size, sp in (("HALDEN", 0.285, 0.842, 0.036, 1.45), ("240", -0.320, 0.842, 0.036, 1.15)):
        o = letters(word, size, satin, "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf", extrude=0.0018, bevel=0.0004, spacing=sp, rot=(0, 0, 0), name="Boot letters")
        o.data.resolution_u, o.data.bevel_resolution = 2, 0
        stick(o, stand(low, low.ux(x, True), zs(low.ux(abs(x), True), z)[1], 1, 0.0012))


trim()


# ---------------------------------------------------------------- bumpers and plates
def bumpers():
    def path(rear):
        if rear:
            u1 = low.u(1.625)
            us = np.concatenate([np.linspace(u1, low.ends[2] - 0.03, 7), np.linspace(low.ends[2], low.ends[3], 10), np.linspace(low.ends[3] + 0.06, low.U, 9)])
        else:
            u1 = low.u(-1.835)
            us = np.concatenate([np.linspace(0, low.ends[0] - 0.06, 9), np.linspace(low.ends[0], low.ends[1], 10), np.linspace(low.ends[1] + 0.03, u1, 7)])
        p, n, _, _ = low.wall(us, us * 0 - 0.4)
        w = low.turn(us)
        w = ease(w)
        o = (1 - w) * (0.150 if not rear else 0.160) + w * 0.026
        tip = np.abs(us - u1)
        o = o - 0.014 * np.clip(1 - tip / 0.05, 0, 1) ** 2
        return p, -n, o
    for rear in (False, True):
        p, n, o = path(rear)
        P2, N2, O2 = np.concatenate([p, p[-2::-1] * (-1, 1)]) if not rear else np.concatenate([p, p[-2::-1] * (-1, 1)]), None, None
        if not rear:
            P2 = np.concatenate([p[::-1] * (-1, 1), p[1:]]); N2 = np.concatenate([n[::-1] * (-1, 1), n[1:]]); O2 = np.concatenate([o[::-1], o[1:]])
        else:
            N2 = np.concatenate([n, n[-2::-1] * (-1, 1)]); O2 = np.concatenate([o, o[-2::-1]])
        z0, z1 = (0.396, 0.548) if not rear else (0.404, 0.560)
        def run(prof, m, name, ends=True, smooth=45):
            R = [[(P2[i][0] + N2[i][0] * (O2[i] + a), P2[i][1] + N2[i][1] * (O2[i] + a), z) for a, z in prof(O2[i])] for i in range(len(P2))]
            return rings(R, m, name, smooth=smooth, ends=ends)
        run(lambda o_: [(-o_ + 0.004, z1 - 0.004), (-0.022, z1), (-0.007, z1 - 0.004), (-0.001, z1 - 0.014), (0.0, z1 - 0.028), (0.003, z1 - 0.060), (0.002, z0 + 0.050), (-0.003, z0 + 0.018), (-0.012, z0 + 0.005), (-0.026, z0), (-o_ + 0.004, z0 + 0.004)], rubber, "Bumper")
        run(lambda o_: [(-0.004, z1 - 0.032), (0.0040, z1 - 0.034), (0.0062, z1 - 0.040), (0.0062, z1 - 0.048), (0.0045, z1 - 0.054), (-0.004, z1 - 0.056)], chrome, "Bumper bright strip")
        y0 = P2[len(P2) // 2][1] + N2[len(P2) // 2][1] * O2[len(P2) // 2]
        f = 1 if rear else -1
        for x in (-0.36, 0.36):                                 # rubber blocks
            R = []
            yb = y0 - f * 0.010
            for t, k in ((0.0, 1.0), (0.016, 1.0), (0.023, 0.93), (0.027, 0.80)):
                R.append([(x + a * k, yb + f * t, (z0 + z1) / 2 + b * (0.6 + 0.4 * k)) for a, b in corners([(-0.034, -0.086, 0.014), (0.034, -0.086, 0.014), (0.034, 0.084, 0.014), (-0.034, 0.084, 0.014)], 3)])
            rings(R, rubber, "Bumper block", smooth=40)
    # plates. The front one sits on the bumper, a little bent at one corner
    yf = -2.225 - 0.150
    kink = lambda a, b: 0.010 * max(0, a + b * 0.8 - 1.45)
    picture("plate", lambda a, b: (-0.152 + 0.304 * a, yf - 0.0085 + kink(a, b), 0.372 + 0.152 * b), pics, 6, 4, label="Front plate")
    box(0, yf - 0.002, 0.374, 0.300, 0.007, 0.148, black, 0.002, "Plate backing")
    # the back one lies in a black frame on the boot lid, with its lamp over it
    pr = lambda a, b, o=0.0: low.P(low.ux(0.0, True), B["zs"](low.U, 0.652 + 0.152 * b)[1])[0] + np.array([0.152 - 0.304 * a, 0.009 + o, 0])
    picture("plate", pr, pics, 1, 1, label="Rear plate")
    q0, q1 = pr(0.5, 0), pr(0.5, 1)
    th = math.atan2(q0[1] - q1[1], q1[2] - q0[2])
    o = box(0, 0, 0, 0.322, 0.010, 0.168, black, 0.003, "Plate frame"); o.location = (0, q0[1] - 0.0066 + 0.0008, q0[2] - 0.008); o.rotation_euler = (th, 0, 0)
    for x in (-0.128, 0.128):
        for yy, z, t in ((yf - 0.0095, 0.508, 1), (q1[1] + 0.002, q1[2] - 0.016, -1)):
            lathe([(0.0001, 0.0022), (0.0038, 0.0018), (0.0052, 0.0)], chrome, "Plate screw", 8, loc=(x, yy, z), rot=(PI / 2 * t, 0, 0))
    h = q1 + np.array([0, 0.0, 0.016])
    R = [[(x, h[1] - 0.012 + a * k, h[2] + b) for a, b in ((0, -0.006), (0.030, -0.004), (0.034, 0.002), (0.030, 0.012), (0.018, 0.019), (0, 0.022))] for x, k in ((-0.176, 0.5), (-0.168, 0.9), (-0.15, 1), (0.15, 1), (0.168, 0.9), (0.176, 0.5))]
    rings(R, chrome, "Boot handle", smooth=40)
    for x in (-0.07, 0.07):
        box(x, h[1] + 0.006, h[2] - 0.0085, 0.040, 0.014, 0.004, g_plate, 0, "Plate lamp")
    lathe([(0.0001, 0.004), (0.009, 0.004), (0.012, 0.002), (0.012, -0.004)], chrome, "Boot lock", 16, loc=(0.0, float(low.P(low.U, B["zs"](low.U, 0.622)[1])[0][1]), 0.622), rot=(-PI / 2, 0, 0))
    yb = 2.215 + 0.160
    picture("sticker", lambda a, b: (0.325 - 0.205 * a, yb + 0.0040 - 0.050 * ((0.325 - 0.205 * a) / 0.8) ** 2.2 + 0.0010 * (b > 0.9) * (a > 0.9), 0.4270 + 0.004 * a + 0.0564 * b), pics, 6, 1, label="Bumper sticker")


bumpers()


# ---------------------------------------------------------------- lamps and grille
def ribbed(sh, u0, u1, z0, z1, n, side, mats, name, zs, off=0.0, rise=0.0045, share=0.55, rows=3, turned=False, hot=None):
    """A lens of upright ribs with narrow grooves between them. The grooves hold the light: dark lines when it is off, a glowing lens when it is on. mats: rib, then the grooves in turn."""
    w = (u1 - u0) / n
    pr = [(0.0, 0.0), (0.12 * share, rise * 0.72), (0.5 * share, rise), (0.88 * share, rise * 0.72), (share, 0.0)]
    U1 = [u0 + w * (i + a) for i in range(n) for a, _ in pr]
    O1 = [o for i in range(n) for _, o in pr]
    U1.append(u1); O1.append(0.0)
    U1, O1 = np.array(U1), np.array(O1)
    V, F, M = [], [], []
    k = len(U1)
    for j in range(rows + 1):
        z = z0 + (z1 - z0) * j / rows
        s = np.array([zs(abs(u) if u <= low.U else 2 * low.U - u, z)[1] for u in U1])
        P_, N_ = sh.P(U1, s), sh.N(U1, s)
        V += [tuple(v) for v in (P_ + N_ * (off + O1)[:, None]) * (side, 1, 1)]
    for j in range(rows):
        for i in range(k - 1):
            q = (j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i)
            F.append(q if side > 0 else q[::-1])
            groove = i % 5 == 4
            M.append(0 if not groove else 1 + (i // 5) % (len(mats) - 1))
    o = mesh(V, F, mats[0], name, smooth=50)
    for m in mats[1:]:
        o.data.materials.append(m)
    if hot:                                                    # hot: where the bulbs are, (u, z). Farther off, the grooves burn lower
        far, step_ = {}, len(mats)
        for k_ in (1, 2):
            for m in mats[1:]:
                d_ = dimmer(m, (0.42, 0.16)[k_ - 1]); o.data.materials.append(d_)
        for i_, f_ in enumerate(F):
            if M[i_] == 0: continue
            q_ = i_ % (k - 1); j_ = i_ // (k - 1)
            d_ = min(math.hypot((U1[q_] + U1[q_ + 1]) / 2 - a, (z0 + (z1 - z0) * (j_ + 0.5) / rows - b) * 1.1) for a, b in hot)
            M[i_] += (len(mats) - 1) * (0 if d_ < 0.036 else 1 if d_ < 0.072 else 2)
    o.data.polygons.foreach_set("material_index", M)
    return o


_dim = {}
def dimmer(m, k):
    """The same lamp, farther from its bulb."""
    if (m.name, k) not in _dim:
        e = MATS[m.name]; _dim[m.name, k] = glow(f"{m.name} {k}", *GLOWS[m.name][:1], GLOWS[m.name][1] * k, GLOWS[m.name][2])
    return _dim[m.name, k]


def lamps():
    zs = B["zs"]
    z0, z1 = B["zl"]
    z0, z1 = z0 + 0.003, z1 - 0.003
    X0, X1 = 0.352, 0.606                                        # headlamp
    ux = low.ux
    RIM = [(-0.007, -0.020), (-0.0068, 0.0025), (-0.004, 0.0055), (0.001, 0.0055), (0.005, 0.0020), (0.007, -0.014)]
    loopz = lambda u0, u1, a, b, r=0.012: corners([(*zs(u0, a), r), (*zs(u1, a), r), (*zs(u1, b), r), (*zs(u0, b), r)])
    for q in (1, -1):
        l = loopz(ux(X0), ux(X1), z0, z1, 0.016)
        l = [v for v in dense(l, 0.03)]
        skin(low, l, lampglass, "Headlamp glass", hem=0, off=-0.004, side=q, step=0.06)
        bead(low, l, RIM, chrome, "Headlamp rim", side=q)
        # reflector: a pressed bowl behind the glass
        nu, nv = 14, 9
        V = []
        for j in range(nv):
            for i in range(nu):
                a, b = i / (nu - 1) * 2 - 1, j / (nv - 1) * 2 - 1
                u, z = ux(X0) + (ux(X1) - ux(X0)) * (a + 1) / 2, z0 + (z1 - z0) * (b + 1) / 2
                e = max(abs(a), abs(b))
                d = 0.016 + (0.085 * (1 - 0.62 * a * a - 0.30 * b * b) - 0.012) * float(ease((1 - e) / 0.16))
                p = low.P(u, zs(u, z)[1])[0]
                V.append((q * p[0], p[1] + d, p[2]))
        F = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
        mesh(V, F if q > 0 else [f[::-1] for f in F], chrome, "Headlamp bowl", smooth=60)
        c = low.P(ux((X0 + X1) / 2), zs(ux(0.47), (z0 + z1) / 2)[1])[0]
        lathe([(0.0001, 0.034), (0.008, 0.031), (0.0105, 0.022), (0.0105, 0.0), (0.016, -0.004), (0.016, -0.02)], g_head, "Headlamp bulb", 14, loc=(q * c[0], c[1] + 0.066, c[2]), rot=(PI / 2, 0, 0))
        lathe([(0.0001, 0.006), (0.0150, 0.004), (0.0175, -0.003), (0.0165, -0.010)], chrome, "Bulb shield", 16, loc=(q * c[0], c[1] + 0.026, c[2]), rot=(PI / 2, 0, 0))
        # the lens itself, cut into flutes, with the filament in every one of them: art/halden_more.py draws it as it shows from in front
        picture("headlamp", lambda a, b: (lambda u, z: tuple((low.P(u, zs(u, z)[1])[0] + low.N(u, zs(u, z)[1])[0] * -0.0065) * (q, 1, 1)))(ux(X0 + 0.004) + (ux(X1 - 0.004) - ux(X0 + 0.004)) * (a if q > 0 else 1 - a), z0 + 0.004 + (z1 - z0 - 0.008) * b), lens_head, 14, 3, label="Headlamp lens")
        # indicator, wrapped round the corner
        ribbed(low, ux(0.622), B["US"] - 0.008, z0 + 0.004, z1 - 0.004, 22, q, (lens_amber, g_blink), "Front indicator", zs, off=-0.004, rise=0.0040, share=0.72, rows=7, hot=[(ux(0.622) + 0.06, (z0 + z1) / 2)])
        l = loopz(ux(0.616), B["US"] - 0.003, z0, z1, 0.010)
        bead(low, dense(l, 0.03), RIM, black, "Indicator rim", side=q)
        # nose behind the lamps
        l = [zs(u, z0 - 0.012) for u in np.linspace(0, B["US"] + 0.008, 16)] + [zs(u, z1 + 0.012) for u in np.linspace(B["US"] + 0.008, 0, 16)]
        skin(low, l, black, "Lamp backing", holes=[loopz(ux(X0) - 0.004, ux(X1) + 0.004, z0 - 0.004, z1 + 0.004, 0.012)], hem=0, off=-0.010, side=q, step=0.07)
    # ---- the grille: an eight-sided bright frame, upright blades, a lamp-post badge
    ga, gb = z0 - 0.010, z1 + 0.004
    X = 0.332
    ch = 0.040
    G = [(-X + ch, ga), (X - ch, ga), (X, ga + ch), (X, gb - ch * 0.8), (X - ch * 0.8, gb), (-X + ch * 0.8, gb), (-X, gb - ch * 0.8), (-X, ga + ch)]
    l = [zs(u, z) if u >= 0 else (u, zs(-u, z)[1]) for u, z in dense([(ux(x), z) for x, z in G], 0.05)]
    bead(low, l, [(-0.011, -0.016), (-0.0105, 0.010), (-0.007, 0.0155), (0.001, 0.0165), (0.0065, 0.0125), (0.009, 0.004), (0.010, -0.020)], chrome, "Grille frame", smooth=35)
    back = lambda x, z, d: low.P(np.array([ux(x)]), np.array([zs(abs(ux(x)), z)[1]]))[0] + np.array([0, d, 0])
    top_at = lambda x: gb - max(0, abs(x) - (X - ch * 0.8)) - 0.008
    foot_at = lambda x: ga + max(0, abs(x) - (X - ch)) + 0.008
    n = 31
    for i in range(n):
        x = (i - (n - 1) / 2) * (2 * X - 0.030) / (n - 1)
        if abs(x) < 0.030:
            continue
        a, b = foot_at(x), top_at(x)
        R = []
        for z in (a, (a + b) / 2, b):
            p = back(x, z, 0)
            R.append([(p[0] - 0.0012, p[1] + 0.028, z), (p[0] - 0.0024, p[1] + 0.004, z), (p[0] - 0.0012, p[1] - 0.0010, z), (p[0] + 0.0012, p[1] - 0.0010, z), (p[0] + 0.0024, p[1] + 0.004, z), (p[0] + 0.0012, p[1] + 0.028, z)])
        rings(R, black, "Grille blade", smooth=30)
        R = [[(r[2][0] + 0.0001, r[2][1] - 0.0012, r[2][2]), (r[3][0] - 0.0001, r[3][1] - 0.0012, r[3][2]), (r[3][0], r[3][1] + 0.001, r[3][2]), (r[2][0], r[2][1] + 0.001, r[2][2])] for r in R]
        rings(R, chrome, "Blade edge", smooth=30)
    for z in (ga + (gb - ga) * 0.36, ga + (gb - ga) * 0.68):     # two bars that hold the blades
        rings([[tuple(back(x, z + b, a)) for a, b in ((0.012, -0.003), (0.012, 0.003), (0.030, 0.003), (0.030, -0.003))] for x in np.linspace(-X + 0.008, X - 0.008, 13)], black, "Grille bar", smooth=30)
    # radiator, dim behind
    mesh([(-0.40, -2.13, 0.40), (0.40, -2.13, 0.40), (0.40, -2.13, 0.785), (-0.40, -2.13, 0.785)], [(0, 1, 2, 3)], dark, "Radiator")
    c = back(0, (ga + gb) / 2, -0.004)
    R = []
    for d, k in ((0.020, 1.0), (0.0, 1.0), (-0.004, 0.94)):
        R.append([(0.034 * k * math.cos(math.radians(a)), c[1] + d, c[2] + 0.034 * k * math.sin(math.radians(a))) for a in np.arange(22.5, 382, 45)])
    rings(R, chrome, "Badge plinth", smooth=30)
    for a, b in ((ga + 0.008, c[2] - 0.030), (c[2] + 0.030, gb - 0.006)):
        box(0, c[1] + 0.012, a, 0.018, 0.020, b - a, chrome, 0.003, "Grille keel")
    picture("emblem", lambda a, b: (-0.0315 + 0.063 * a, c[1] - 0.0046, c[2] - 0.0315 + 0.063 * b), cut, label="Nose badge")
    # ---- tail lamps. Amber over red over clear on the body; the red runs on across the lid
    zb, zt, ub, ut = B["tail"]
    zb, zt = zb + 0.004, zt - 0.004
    za, zc = zt - 0.056, zb + 0.050
    for q in (1, -1):
        u0, u1 = ut + 0.007, ub - 0.010
        n = 26
        ribbed(low, u0, u1, za + 0.002, zt - 0.004, n, q, (lens_amber, g_blink), "Rear indicator", zs, off=-0.001, rise=0.005, share=0.72, rows=1)
        ribbed(low, u0, u1, zc + 0.002, za - 0.002, n, q, (lens_red, g_tail, g_brake), "Tail lamp", zs, off=-0.001, rise=0.005, share=0.62, rows=5, hot=[(u0 + (u1 - u0) * 0.30, (zc + za) / 2), (u0 + (u1 - u0) * 0.74, (zc + za) / 2)])
        um = u0 + (u1 - u0) * 0.5
        ribbed(low, um, u1, zb + 0.004, zc - 0.002, n // 2, q, (lens_clear, lens_clear), "Reversing lamp", zs, off=-0.001, rise=0.005, share=0.72, rows=1)
        ribbed(low, u0, um, zb + 0.004, zc - 0.002, n // 2, q, (lens_red, lens_red), "Reflector", zs, off=-0.001, rise=0.005, share=0.72, rows=1)
        l = loopz(u0 - 0.003, u1 + 0.003, zb, zt, 0.016)
        l = l if area(l) > 0 else l[::-1]
        bead(low, dense(l, 0.03), [(-0.006, -0.016), (-0.0058, 0.0045), (-0.003, 0.0070), (0.002, 0.0070), (0.005, 0.0040), (0.006, -0.008)], black, "Tail lamp rim", side=q)
        for z in (za, zc):
            bead(low, [zs(u, z) for u in np.linspace(u0 - 0.002, u1 + 0.002, 14)], [(-0.0028, -0.004), (-0.0024, 0.0048), (0.0, 0.0056), (0.0024, 0.0048), (0.0028, -0.004)], black, "Tail lamp bar", False, q)
        l = [zs(u, zb - 0.010) for u in np.linspace(u0 - 0.010, u1 + 0.016, 12)] + [zs(u, zt + 0.010) for u in np.linspace(u1 + 0.016, u0 - 0.010, 12)]
        skin(low, l, dark, "Tail lamp box", hem=0, off=-0.012, side=q, step=0.08)
        # on the lid: a chamfered red panel
        v0, v1 = ub + 0.010, low.ux(0.415, True)
        z4, z5 = zc - 0.0, za - 0.0
        ribbed(low, v0 + 0.002, v1 - 0.004, z4 + 0.003, z5 - 0.003, 15, q, (lens_red, g_tail), "Lid lamp", zs, off=0.0065, rise=0.0045, share=0.72, rows=5, hot=[((v0 + v1) / 2, (z4 + z5) / 2)])
        l = corners([(*zs(v0, z4), 0.006), (*zs(v1, z4), 0.012), (*zs(v1, z5), 0.012), (*zs(v0, z5), 0.006)])
        bead(low, dense(l, 0.03), [(-0.004, -0.001), (-0.004, 0.0100), (0.0, 0.0125), (0.004, 0.0100), (0.004, 0.006)], black, "Lid lamp rim", side=q)
        skin(low, l, dark, "Lid lamp box", hem=0, off=0.004, side=q, step=0.08)


lamps()


# ---------------------------------------------------------------- wheels
tyre = mat("Tyre", None, 1, (0.0125, 0.0125, 0.013), 0.72, coat=0.12, dirt=0.4, stain=0.4, stain_scale=9)
steel = mat("Wheel paint", None, 1, (0.20, 0.205, 0.205), 0.38, metal=0.4, coat=0.3, dirt=0.7, stain=0.45, stain_scale=11)
rusty = mat("Exhaust", "rusty_metal_04", 0.6, (0.060, 0.040, 0.030), (0.45, 0.95), metal=0.3, dirt=0.5)


def polar(h, radii, n, mats, pick, name, loc=(0, 0, 0)):
    """A round pressing: height h(r, angle)."""
    V, F, M = [(0, 0, h(0.0, 0.0))], [], []
    for r in radii:
        V += [(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), h(r, i / n)) for i in range(n)]
    for i in range(n):
        F.append((0, 1 + i, 1 + (i + 1) % n)); M.append(0)
    for k in range(len(radii) - 1):
        for i in range(n):
            a, b = 1 + k * n, 1 + (k + 1) * n
            F.append((a + i, b + i, b + (i + 1) % n, a + (i + 1) % n)); M.append(pick((radii[k] + radii[k + 1]) / 2, (i + 0.5) / n))
    o = mesh(V, F, mats[0], name, smooth=32, loc=loc)
    for m in mats[1:]:
        o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", M)
    return o


letters = mat("Tyre letters", image=SHEET2, rough=0.60, dirt=0.3, stain=0, cutout=True)


def wheels():
    n = 176; step_ = [0.0, 0.70, 0.745, 0.955]; turn_ = [2 * PI * (i // 4 + step_[i % 4]) / (n // 4) for i in range(n)]      # a block and a slot, forty-four times round
    #            r       z     tooth
    prof = [(0.176, -0.066, 0), (0.190, -0.077, 0), (0.206, -0.0846, 0), (0.2075, -0.0866, 0), (0.2100, -0.0868, 0), (0.2115, -0.0866, 0), (0.248, -0.0925, 0), (0.2495, -0.0940, 0), (0.2530, -0.0940, 0), (0.2545, -0.0922, 0), (0.276, -0.087, 0), (0.2850, -0.0815, 0), (0.299, -0.071, 1), (0.3065, -0.058, 1), (0.3085, -0.046, 0), (0.3015, -0.0445, 0), (0.3015, -0.0385, 0), (0.3092, -0.037, 0), (0.3100, -0.007, 0), (0.3025, -0.0055, 0)]
    prof = prof + [(r, -z, t) for r, z, t in prof[::-1]]
    dip = lambda t, i: 0.0052 if t and i % 4 > 1 else 0
    V = [((r - dip(t, i)) * math.cos(turn_[i]), (r - dip(t, i)) * math.sin(turn_[i]), z) for r, z, t in prof for i in range(n)]
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]
    T_ = mesh(V, F, tyre, "Tyre", smooth=34).data
    rim_ = lathe([(0.150, -0.070), (0.176, -0.072), (0.1795, -0.066), (0.170, -0.050), (0.164, -0.020), (0.164, 0.030), (0.168, 0.052), (0.1765, 0.063), (0.1825, 0.0665), (0.1840, 0.0735), (0.1800, 0.0745), (0.1745, 0.0690)], steel, "Rim", 72, 50).data
    # full trim: sixteen vanes round an eight-sided boss
    def h(r, a):
        d = 0.066 - 0.020 * ease((0.166 - r) / 0.05) + 0.014 * ease((0.080 - r) / 0.030)
        if 0.088 < r < 0.150:
            d -= 0.0105 * (1 if (a * 16) % 1.0 < 0.5 else 0)
        if r < 0.052:
            d += 0.004
        return float(d)
    rr = [0.020, 0.040, 0.0505, 0.0525, 0.070, 0.0868, 0.0885, 0.110, 0.130, 0.1495, 0.1512, 0.162, 0.170, 0.1755]
    cap = polar(h, rr, 64, (chrome, black), lambda r, a: 1 if 0.0885 < r < 0.1495 and (a * 16) % 1.0 < 0.5 else 0, "Wheel trim").data
    # what is under it, seen where the trim was lost: pressed steel, ten holes, and a small plain cap off some other car
    def hh(r, a):
        d = 0.030 + 0.020 * ease((0.145 - r) / 0.045) - 0.012 * ease((0.085 - r) / 0.03)
        return float(d)
    hole = lambda r, a: 1 if 0.110 < r < 0.142 and 0.25 < (a * 10) % 1.0 < 0.75 else 0
    dish = polar(hh, [0.05, 0.085, 0.100, 0.110, 0.126, 0.142, 0.152, 0.166], 80, (steel, dark), hole, "Steel wheel").data
    small = lathe([(0.0001, 0.078), (0.030, 0.0765), (0.055, 0.070), (0.068, 0.060), (0.0745, 0.049), (0.077, 0.040)], chrome, "Small hub cap", 40, 50).data
    drum = lathe([(0.0001, 0.018), (0.120, 0.018), (0.128, 0.008), (0.128, -0.05), (0.0001, -0.05)], dark, "Brake drum", 28, 40).data
    for o in [o for o in bpy.data.objects if o.data in (T_, rim_, cap, dish, small, drum)]:
        bpy.data.objects.remove(o)
    for name, x, y, odd in (("fl", 1, YF, 0), ("fr", -1, YF, 0), ("rl", 1, YR, 0), ("rr", -1, YR, 1)):
        e = [(T_, "Tyre"), (rim_, "Rim"), (drum, "Drum")] + ([(dish, "Steel wheel"), (small, "Hub cap")] if odd else [(cap, "Wheel trim")])
        parts = []
        for d, nm in e:
            parts.append(put(d, nm + " " + name, (x * TRACK, y, WR), (0, x * PI / 2, 0)))
            M = Matrix.Translation((x * TRACK, y, WR)) @ Matrix.Rotation(x * PI / 2, 4, "Y") @ Matrix.Rotation(dict(fl=0.3, fr=1.1, rl=2.2, rr=0.7)[name], 4, "Z")
            parts[-1].matrix_world = M
        for h_ in (0, 1):
            w_ = picture("tyre", lambda a, b: (lambda t, r_: (r_ * math.cos(t), r_ * math.sin(t), 0.0872 + (r_ - 0.2125) * 0.150 + 0.0009))(PI * (h_ + 0.99 * (1 - a)), 0.2145 + 0.031 * b), letters, 40, 1, label="Tyre letters")
            w_.matrix_world = M @ w_.matrix_basis; parts.append(w_)
        v = tube([(0.176, 0, 0.068), (0.171, 0, 0.082), (0.166, 0, 0.092)], 0.0034, rubber, "Valve", res=1)
        v.matrix_world = M @ v.matrix_basis
        parts.append(v)
        part("wheel." + name, parts, (x * TRACK, y, WR), (1, 0, 0))


from lib import put  # noqa: E402
wheels()


# ---------------------------------------------------------------- underneath
def under():
    for q in (1, -1):
        for yc in (YF, YR):
            a = arch(yc, 22, 0.010)
            a = [(yc - ARCH - 0.012, 0.20)] + sorted(a, key=lambda v: v[0]) + [(yc + ARCH + 0.012, 0.20)]
            X0, X1 = 0.812, 0.52 if yc < 0 else 0.592
            V = [(q * X0, y, z) for y, z in a] + [(q * X1, y, z) for y, z in a]
            n = len(a)
            F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
            mesh(V, F if q < 0 else [f[::-1] for f in F], dark, "Wheel arch liner", smooth=60)
            mesh(V[n:], [tuple(range(n)) if q < 0 else tuple(range(n))[::-1]], dark, "Wheel arch wall")
            y = yc + ARCH + 0.004                                 # mudflap
            R = [[(q * (0.725 + s * 0.092), y + 0.030 * t * t + d, 0.330 - 0.215 * t) for s, d in ((-1, 0), (1, 0), (1, 0.005), (-1, 0.005))] for t in np.linspace(0, 1, 5)]
            rings(R, dark, "Mudflap", smooth=30)
    slab = lambda x0, x1, y0, y1, z0, z1, n: box((x0 + x1) / 2, (y0 + y1) / 2, z0, x1 - x0, y1 - y0, z1 - z0, dark, 0, n)
    slab(-0.525, 0.525, -2.02, 1.70, 0.215, 0.235, "Floor"); slab(-0.70, 0.70, 1.68, 2.10, 0.262, 0.280, "Boot floor")
    for q in (1, -1):
        slab(min(q * 0.52, q * 0.775), max(q * 0.52, q * 0.775), YF + ARCH + 0.02, YR - ARCH - 0.02, 0.190, 0.235, "Floor side")
        slab(min(q * 0.52, q * 0.74), max(q * 0.52, q * 0.74), YR + ARCH + 0.02, 1.72, 0.262, 0.277, "Floor side")
        slab(min(q * 0.52, q * 0.74), max(q * 0.52, q * 0.74), -2.02, YF - ARCH - 0.02, 0.245, 0.260, "Floor side")
        tube([(q * 0.30, YF + 0.16, 0.235), (q * 0.64, YF, 0.235)], 0.018, dark, "Front arm", res=1)
    box(0, -1.35, 0.150, 0.30, 0.42, 0.08, dark, 0.02, "Sump")
    tube([(0, -0.9, 0.205), (0, YR, 0.29)], 0.032, dark, "Prop shaft", res=2)
    tube([(-0.62, YR, WR), (0.62, YR, WR)], 0.036, dark, "Axle", res=2)
    lathe([(0.0001, -0.11), (0.07, -0.08), (0.105, 0), (0.07, 0.08), (0.0001, 0.11)], dark, "Differential", 14, loc=(0, YR, WR), rot=(PI / 2, 0, 0))
    # exhaust: pipe, two boxes, and a tail pipe with some life left in it
    x = -0.30
    tube([(-0.20, -1.0, 0.20), (x, -0.70, 0.185), (x, 0.10, 0.180)], 0.022, rusty, "Exhaust pipe", res=2)
    tube([(x, 0.62, 0.180), (x, 0.98, 0.195), (x - 0.02, YR, 0.215), (x - 0.06, 1.60, 0.205)], 0.022, rusty, "Exhaust pipe", res=2)
    for y0, y1, w, xx in ((0.10, 0.62, 0.085, x), (1.60, 2.00, 0.095, x - 0.08)):
        rings([[(xx + w * k * math.cos(a), y, 0.182 + 0.052 * k * math.sin(a)) for a in np.linspace(0, 2 * PI, 14, endpoint=False)] for y, k in ((y0, 0.5), (y0 + 0.02, 1), (y1 - 0.02, 1), (y1, 0.5))], rusty, "Silencer", smooth=50)
    tip = [(x - 0.10, 1.99, 0.190), (x - 0.12, 2.10, 0.215), (x - 0.13, 2.20, 0.250), (x - 0.13, 2.345, 0.246)]
    R = []
    for (a, b, c), r in zip(tip + [tip[-1], (tip[-1][0], 2.24, tip[-1][2])], (0.024, 0.024, 0.024, 0.0245, 0.0205, 0.020)):
        R.append([(a + r * math.cos(t), b, c + r * math.sin(t)) for t in np.linspace(0, 2 * PI, 16, endpoint=False)])
    rings(R, rusty, "Tail pipe", smooth=50, ends=False)
    lathe([(0.0001, 0), (0.0205, 0)], dark, "Tail pipe soot", 12, loc=(tip[-1][0], 2.25, tip[-1][2]), rot=(-PI / 2, 0, 0))
    for yy, f, x in ((-2.215, -1, 0.44), (2.20, 1, 0.42)):        # towing eyes
        tube([(x + 0.026 * math.cos(a), yy + f * 0.040 + 0.030 * f * math.sin(a) * 0.9, 0.285) for a in np.linspace(0, 2 * PI, 14, endpoint=False)], 0.0062, rusty, "Towing eye", closed=True, res=2)
        box(x, yy, 0.268, 0.03, 0.05, 0.034, dark, 0.004, "Towing eye root")


under()


# ---------------------------------------------------------------- wipers, parked, pointing at the passenger
WIPE = {}


SWEEP, REACH = dict(l=-90, r=-90), {}


def wipers():
    a = up.c1
    for name, x0, x1, bl in (("l", 0.520, 0.045, 0.46), ("r", -0.060, -0.535, 0.44)):
        px = x0
        uu = lambda x: a * x / 0.807
        base = float(up.base(np.array([abs(uu(px))]))[0][1])
        piv = np.array([px, base - 0.016, float(T(px, base - 0.016)) + 0.006])
        S0 = 0.038
        blade = [(uu(x), S0) for x in np.linspace(x0 - 0.005, x1, 12)]
        blade = blade[::-1]
        ob = [bead(up, blade, [(-0.0015, 0.0085), (-0.0035, 0.0135), (-0.0025, 0.0175), (0.0025, 0.0175), (0.0035, 0.0135), (0.0015, 0.0085)], black, "Wiper blade", False),
              bead(up, blade, [(-0.0010, 0.0088), (0.0, 0.0028), (0.0010, 0.0088)], rubber, "Wiper rubber", False)]
        n = up.N(np.array([uu((x0 + x1) / 2)]), np.array([S0 + 0.1]))[0]
        mid = up.P(uu((x0 + x1) / 2 - 0.0), S0)[0] + up.N(uu((x0 + x1) / 2), S0)[0] * 0.021
        p0 = piv + n * 0.018
        el = p0 + (mid - p0) * 0.30 + n * 0.012
        ob.append(rings([[tuple(c + np.array([0, 0, 1.0]) * dz * w + n * dn) for dz, dn in ((-0.0055, -0.0025), (-0.0055, 0.0025), (0.0055, 0.0025), (0.0055, -0.0025))] for c, w in ((p0, 1.25), (el, 1.1), (el + (mid - el) * 0.5, 0.75), (mid, 0.6))], black, "Wiper arm", smooth=40))
        # the shaft leans so that the rubber keeps to the curved glass all the way over
        gu, gs = np.meshgrid(np.linspace(-0.76, 0.76, 160), np.linspace(0.0, up.HGT, 90))
        gp, gn = up.P(gu.ravel(), gs.ravel()), up.N(gu.ravel(), gs.ravel())
        edge_ = np.concatenate([up.P(np.array([u for u, _ in blade]), np.array([S0] * len(blade)))])

        def gaps(ax_):
            out = []
            for d_ in np.linspace(0, SWEEP[name], 9):
                R_ = np.array(Matrix.Rotation(math.radians(d_), 3, Vector(ax_)))
                q_ = (edge_ - piv) @ R_.T + piv
                k_ = ((q_[:, None] - gp[None]) ** 2).sum(-1).argmin(1)
                REACH[name] = max(REACH.get(name, 0) if d_ else 0, float(gs.ravel()[k_].max()))
                out.append(((q_ - gp[k_]) * gn[k_]).sum(-1))
            return np.array(out)
        t1 = np.cross(n, (0, 0, 1.0)); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1)
        best = min(((float(np.ptp(g_)), a_, b_) for a_ in np.linspace(-0.18, 0.18, 13) for b_ in np.linspace(-0.18, 0.18, 13) for g_ in [gaps((lambda w: w / np.linalg.norm(w))(n + t1 * a_ + t2 * b_))]))
        shaft = n + t1 * best[1] + t2 * best[2]; shaft /= np.linalg.norm(shaft)
        g0, g_ = gaps(n), gaps(shaft)
        print("LINE wiper", name, "plain", g0.min().round(4), g0.max().round(4), "leant", best, g_.min().round(4), g_.max().round(4), "reach", round(REACH[name], 3), "of", round(up.HGT - 0.03, 3), flush=True)
        z = Vector(shaft).to_track_quat("Z", "Y").to_matrix().to_4x4()
        o = lathe([(0.011, -0.016), (0.0115, 0.008), (0.009, 0.0165), (0.0001, 0.019)], black, "Wiper boss", 14); o.matrix_world = Matrix.Translation(piv + n * 0.004) @ z; ob.append(o)
        part("wiper." + name, ob, tuple(float(v) for v in piv), tuple(float(v) for v in shaft))
        WIPE[name] = dict(pivot=[round(float(v), 4) for v in piv], axis=[round(float(v), 4) for v in shaft], degrees=SWEEP[name])


wipers()
# ---------------------------------------------------------------- twelve winters by the sea
def wear():
    rust = rusty
    bare = mat("Bare metal", None, 1, (0.20, 0.195, 0.175), 0.55, metal=0.2, dirt=0.0, stain=0.4, stain_scale=60)
    rr = random.Random(77)

    def lip(y, z, lift=0.004):
        """Keep off the hole in the arch: push the point out to the lip."""
        for yc in (YF, YR):
            d = (abs(y - yc) ** 2.35 + max(z - WR, 0) ** 2.35) ** (1 / 2.35)
            if z > WR - 0.05 and d < ARCH + lift:
                g = (ARCH + lift) / max(d, 1e-6)
                y, z = yc + (y - yc) * g, WR + (z - WR) * g
        return y, z

    def patch(y, z, w, h, side, tilt=0.0):
        """Rust that has got through: a ragged hole in the paint with a pale edge of filler."""
        n = 22
        k = [rr.uniform(0.25, 1.35) for _ in range(n)]
        k = [(k[i - 1] + 2 * k[i] + k[(i + 1) % n]) / 4 for i in range(n)]
        for g, m, off in ((1.10, bare, 0.0005), (1.0, rust, 0.0010)):
            l = []
            for i in range(n):
                a = 2 * PI * i / n
                x, zz = w * k[i] * g * math.cos(a), h * k[i] * g * math.sin(a)
                l.append(L(*lip(y + x * math.cos(tilt) - zz * math.sin(tilt), z + x * math.sin(tilt) + zz * math.cos(tilt), 0.0125 + 0.002 * (g == 1.0))))
            o = skin(low, l, m, "Rust patch", hem=0, off=off, step=0.05, side=side)
            if YA < y < YB:
                o["door"] = "f"
        for _ in range(4):                                       # blisters round it
            a = rr.uniform(0, 2 * PI); d = rr.uniform(1.4, 2.4)
            u, s_ = L(*lip(y + w * d * math.cos(a), z + h * d * math.sin(a), 0.020))
            t = rr.uniform(0.0015, 0.004)
            skin(low, [(u + t * math.cos(b), s_ + t * math.sin(b)) for b in np.linspace(0, 2 * PI, 6, endpoint=False)], rust, "Rust spot", hem=0, off=0.0008, step=0.05, side=side)["door"] = "f" if YA < y < YB else ""
    # above the arches, where the mud sits, and along the foot of the doors
    for yc, a, w, h, q in ((YR, 118, 0.030, 0.010, -1), (YR, 58, 0.022, 0.008, -1), (YF, 62, 0.020, 0.008, 1), (YR, 128, 0.018, 0.007, 1), (YF, 128, 0.026, 0.009, -1)):
        a = math.radians(a)
        d = ARCH + 0.016
        patch(yc + d * math.copysign(abs(math.cos(a)) ** 0.85, math.cos(a)), WR + d * math.sin(a) ** 0.85, w, h, q, a - PI / 2)
    patch(-0.30, SILL + 0.014, 0.030, 0.006, 1); patch(0.50, SILL + 0.013, 0.045, 0.007, -1); patch(-0.88, SILL + 0.020, 0.024, 0.010, -1); patch(1.72, 0.300, 0.020, 0.010, 1)

    def scrape(pts, w, side=1, sh=low, gap=0.10, m=bare):
        """A long scratch, deeper here and there."""
        v, f, hole = [], [], 0
        l = dense(pts, 0.012, False)
        W, N, D, _ = frame(sh, l, 0.0006, False)
        if side < 0:
            W, N, D = W * (-1, 1, 1), N * (-1, 1, 1), D * (-1, 1, 1)
        W, _ = bend(W, N)
        ww = [w * rr.uniform(0.35, 1.25) for _ in l]; ww[0] = ww[-1] = w * 0.1
        jog = np.cumsum([rr.gauss(0, 0.0005) for _ in l])
        for i in range(len(l) - 1):
            hole = hole - 1 if hole > 0 else (rr.randint(1, 4) if rr.random() < gap * 0.45 else 0)
            if hole or (sh is low and min(math.dist(lip(W[j][1], W[j][2], 0.014), (W[j][1], W[j][2])) for j in (i, i + 1)) > 1e-6) or (sh is low and abs((W[i][1] + W[i + 1][1]) / 2 - YC) < 0.012):
                continue
            k = len(v)
            v += [W[i] + D[i] * (jog[i] - ww[i]), W[i + 1] + D[i + 1] * (jog[i + 1] - ww[i + 1]), W[i + 1] + D[i + 1] * (jog[i + 1] + ww[i + 1]), W[i] + D[i] * (jog[i] + ww[i])]
            f.append((k, k + 1, k + 2, k + 3))
        if not f:
            return
        o = mesh(v, f, m, "Scratch")
        if sh is low and all(YA < p_[1] < YB for p_ in W):
            o["door"] = "f"
        n = np.array(N[len(l) // 2])
        if sum(p.normal.dot(Vector(n)) for p in o.data.polygons) < 0:
            o.data.flip_normals()
    # the gatepost: along the back door and into the wing, on the passenger's side
    scrape([L(0.36, 0.655), L(0.70, 0.640), L(1.09, 0.668)], 0.0016, -1)
    scrape([L(1.12, 0.720), L(1.42, 0.705), L(1.66, 0.700)], 0.0013, -1, gap=0.2)
    scrape([L(0.42, 0.632), L(0.84, 0.622)], 0.0008, -1, gap=0.3)
    for y, z, dy, q in ((YB - 0.16, 0.768, 0.05, 1), (YB - 0.10, 0.774, 0.035, 1), (YB - 0.19, 0.762, 0.03, 1), (-0.25, 0.60, 0.12, 1), (YC - 0.17, 0.77, 0.03, -1)):      # keys, by the handles
        scrape([L(y, z), L(y + dy, z - 0.012)], 0.0006, q, gap=0.15)
    scrape([(0.30, -1.62), (0.42, -1.36), (0.47, -1.28)], 0.0008, 1, top, 0.2); scrape([(-0.1, 1.86), (0.28, 1.97)], 0.0010, 1, top, 0.25)      # a cat, and a crate of rolls
    # what the road throws up, thickest behind each wheel and along the foot of the doors
    film = mat("Road film", image=SHEET2, rough=0.95, dirt=0, stain=0, cutout=True)
    for q in (1, -1):
        for k_, (ya, yb, top_, crop) in enumerate(((YF + ARCH + 0.030, YA - 0.006, 0.50, (0.0, 0, 0.36, 1)), (YA + 0.006, YB - 0.006, 0.40, (0.36, 0, 1, 0.8)), (YB + 0.006, YR - ARCH - 0.030, 0.36, (0.50, 0, 0.98, 0.7)), (YR + ARCH + 0.030, 1.86, 0.52, (0.0, 0, 0.40, 1)))):
            c_ = crop if q > 0 else (crop[2], crop[1], crop[0], crop[3])
            def at_(a, b):
                y = ya + (yb - ya) * (a if q > 0 else 1 - a); u, s_ = L(y, (SILL if k_ < 3 else 0.285) + 0.012 + (top_ - SILL) * b)
                return tuple((low.P(u, s_)[0] + low.N(u, s_)[0] * 0.0009) * (q, 1, 1))
            o = picture("mud", at_, film, 10, 5, crop=c_, label="Road film")
            if YA < (ya + yb) / 2 < YB: o["door"] = "f"
    v, f = [], []                                                # stone chips on the nose
    for _ in range(70):
        u = rr.uniform(-0.80, 0.80); s_ = rr.triangular(-0.028, 0.16, 0.01)
        if s_ < 0.05:
            p, n = low.P(low.ux(u), s_)[0], low.N(low.ux(u), s_)[0]
        else:
            x, y = u * 0.85, -2.225 + s_ + 0.03
            p, n = top.P(x, y)[0], top.N(x, y)[0]
        t = Vector(n).orthogonal().normalized(); b = Vector(n).cross(t); r_ = rr.uniform(0.0008, 0.0028); a0 = rr.uniform(0, 6)
        k = len(v); c = Vector(p) + Vector(n) * 0.0005
        v += [c + t * r_ * math.cos(a0 + a) * rr.uniform(0.7, 1.2) + b * r_ * math.sin(a0 + a) * rr.uniform(0.7, 1.2) for a in (0, 1.4, 2.9, 4.4)]
        f.append((k, k + 1, k + 2, k + 3))
    o = mesh(v, f, bare, "Stone chips")
    for p in o.data.polygons:
        if p.normal.z < -0.05 or (p.normal.z < 0.3 and p.normal.y > 0):
            p.flip()


wear()


# ================================================================ inside
_average = K.average
K.average = lambda path: (0.36,) * 3 if "/halden_" in str(path) else _average(path)      # art/halden_surfaces.py makes them all that bright


def indoors(m, k=1):
    """Marks a surface as belonging to the inside of the car: the game lights those with Engine/Cabin.metal. 1 inside, 2 a looking-glass, 3 the roof lamp."""
    MATS[m.name]["mirror"] = k
    return m


def made(name, art, size, color, rough, **kw):
    return indoors(mat(name, "../art/halden_" + art, size, color, rough, **{**dict(dirt=0.4, stain=0.25, stain_scale=3), **kw}))


dash = made("Dash vinyl", "vinyl", 0.24, (0.0165, 0.0130, 0.0110), (0.30, 0.80), normal=1.5, wear=0.35, stain=0.30, stain_scale=4)
vinyl = made("Trim vinyl", "skin", 0.22, (0.105, 0.062, 0.034), (0.28, 0.85), normal=1.5, wear=0.30, stain=0.30, stain_scale=5)
hide = made("Seat vinyl", "skin", 0.18, (0.088, 0.050, 0.027), (0.20, 0.75), normal=1.4, wear=0.45, stain=0.40, stain_scale=7)
cloth = made("Seat cloth", "cloth", 0.11, (0.150, 0.088, 0.044), (0.55, 1.0), sheen=0.3, stain=0.45, stain_scale=6)
liner = made("Headlining", "liner", 0.13, (0.30, 0.265, 0.205), (0.8, 1.0), dirt=0.35, stain=0.35, stain_scale=2.5)
carpet = made("Car carpet", "carpet", 0.17, (0.040, 0.026, 0.017), (0.7, 1.0), dirt=0.5, stain=0.45, stain_scale=5)
hard = made("Cabin plastic", "plastic", 0.14, (0.0125, 0.0120, 0.0115), (0.18, 0.75), wear=0.30, stain=0.3, stain_scale=8)
gum = made("Cabin rubber", "rubber", 0.14, (0.0165, 0.0160, 0.0155), (0.45, 1.0), stain=0.35, stain_scale=6)
web = made("Belt webbing", "webbing", 0.092, (0.030, 0.027, 0.024), (0.45, 1.0), stain=0.3, stain_scale=9)
foam = made("Seat foam", "foam", 0.05, (0.42, 0.29, 0.11), (0.9, 1.0))
gloom = indoors(mat("Cabin dark", None, 1, (0.010, 0.0095, 0.009), 0.85, dirt=0.5, stain=0.4, stain_scale=4))
bright = indoors(mat("Cabin chrome", None, 1, (0.50, 0.49, 0.47), 0.20, metal=1.0, dirt=0.35, stain=0.35, stain_scale=30))
satin_in = indoors(mat("Cabin metal", None, 1, (0.56, 0.55, 0.52), 0.28, metal=0.55, dirt=0.1, stain=0.3, stain_scale=30))
clear = indoors(mat("Cup lid plastic", None, 1, (0.52, 0.50, 0.46), 0.28, coat=0.3, dirt=0.2, stain=0.2, stain_scale=20))
red_in = indoors(mat("Cabin red", None, 1, (0.20, 0.007, 0.005), 0.20, coat=0.6, dirt=0.2, stain=0.2, stain_scale=20))
paper_in = indoors(mat("Cabin pictures", image=SHEET, rough=0.55, dirt=0.3, stain=0, coat=0.1))
badge_in = indoors(mat("Cabin badge", image=SHEET, rough=0.30, dirt=0, stain=0, cutout=True))
SECOND |= set(_book2["at"])
sheet2 = indoors(mat("Cabin papers", image=SHEET2, rough=0.62, dirt=0.25, stain=0))
pine = indoors(mat("Pine tree", image=SHEET2, color=(0.50, 0.42, 0.45), rough=0.7, dirt=0, stain=0, cutout=True))
dials = indoors(mat("Halden dials", image=SHEET2, rough=0.5, dirt=0, stain=0, coat=1.0, emit=(1.25, "lamps")))
dome_m = indoors(mat("Roof lamp lens", None, 1, (0.62, 0.58, 0.50), 0.25, coat=0.6, dirt=0.35, stain=0.3, stain_scale=40), 3)
indoors(mirror, 2)
thread = indoors(mat("Thread", None, 1, (0.25, 0.165, 0.085), 0.8, dirt=0.2, stain=0.3, stain_scale=60))
signal = indoors(mat("Turn lamp", image=SHEET, rough=0.4, dirt=0, stain=0, emit=(5.0, "blink")))
red_p = indoors(mat("Pointer", None, 1, (0.75, 0.10, 0.03), 0.4, dirt=0, stain=0, emit=(1.2, "lamps")))
wood = indoors(mat("Dash veneer", "walnut_veneer", 0.5, (0.105, 0.048, 0.020), (0.15, 0.4), coat=0.7, dirt=0.3, stain=0.35, stain_scale=9, grain=True))
wool = indoors(mat("Blanket", "knitted_fleece", 0.35, (0.23, 0.055, 0.035), (0.8, 1.0), sheen=0.4, dirt=0.4, stain=0.15))
MOVES = {}                                                    # what else moves: objects, pivot, axis, how far (degrees or metres), what it rides on


def move(name, objects, pivot, axis, turn=None, slide=None, on=None, rest=0.0, note=""):
    m = MOVES.setdefault(name, dict(objects=[], pivot=[round(float(v), 4) for v in pivot], axis=[round(float(v), 4) for v in Vector(axis).normalized()], rest=rest, note=note))
    m["objects"] += objects
    if turn is not None: m["turn"] = turn
    if slide is not None: m["slide"] = [round(float(v), 4) for v in slide]
    if on: m["on"] = on


needle_m = indoors(mat("Needle", None, 1, (0.85, 0.17, 0.03), 0.4, dirt=0, stain=0, emit=(0.8, "lamps")))
STEER, NEEDLES = {}, {}


def grid(fn, nu, nv, m, name, close_u=False, smooth=40, flip=False):
    """A sheet through fn(i, j)."""
    V = [tuple(fn(i, j)) for j in range(nv) for i in range(nu)]
    F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu if close_u else nu - 1)]
    return mesh(V, [f[::-1] for f in F] if flip else F, m, name, smooth=smooth)


def seen(o, eye):
    """Turn a sheet so that it faces the eye."""
    d = o.data
    t = sum((Vector(eye) - (o.matrix_basis @ p.center)).dot(o.matrix_basis.to_3x3() @ p.normal) * p.area for p in d.polygons)
    if t < 0:
        d.flip_normals()
    return o


def slab(w, h, z0, z1, r, m, name="Plate", bev=0.003, n=4, x=0, y=0, top=1.0, smooth=40):
    """A rounded tile lying in x, y, from z0 out to z1."""
    c = lambda k: [(x + a * k, y + b - (h / 2) * (1 - k) * (1 if b > 0 else -1) * 0, 0) for a, b in corners([(-w / 2, -h / 2, r), (w / 2, -h / 2, r), (w / 2, h / 2, r), (-w / 2, h / 2, r)], n)]
    def ring(e, z):
        ww, hh = w / 2 - e, h / 2 - e
        rr = max(0.0005, r - e)
        return [(x + a, y + b, z) for a, b in corners([(-ww, -hh, rr), (ww, -hh, rr), (ww, hh, rr), (-ww, hh, rr)], n)]
    return rings([ring(0, z0), ring(0, z1 - bev), ring(bev * 0.3, z1 - bev * 0.3), ring(bev, z1)], m, name, smooth=smooth)


def facing(o_, tilt):
    """A frame for things on the dash: x to the driver's right, y up it, z toward the driver. tilt: degrees it leans back."""
    t = math.radians(tilt)
    M = Matrix.Identity(4)
    for i, v in enumerate(((-1, 0, 0), (0, -math.sin(t), math.cos(t)), (0, math.cos(t), math.sin(t)), o_)):
        for k in range(3):
            M[k][i] = v[k]
    return M


def tile(name, x, y, w, h, z, m, M, crop=(0, 0, 1, 1)):
    return stick(picture(name, lambda a, b: (x - w / 2 + w * a, y - h / 2 + h * b, z), m, crop=crop), M)


def ribbon(pts, across, w, m, name, thick=0.0012):
    P_, a = [np.array(p, float) for p in pts], np.array(across, float)
    a /= np.linalg.norm(a)
    R = []
    for i, p in enumerate(P_):
        t = P_[min(i + 1, len(P_) - 1)] - P_[max(i - 1, 0)]
        n = np.cross(t, a); n /= np.linalg.norm(n)
        R.append([tuple(p + a * w / 2 * i_ + n * thick * j) for i_, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return rings(R, m, name, smooth=60)


def stitch(pts, up_, m=None, long=0.0046, gap=0.0021, w=0.0010, h=0.0008, name="Stitches", slant=0.0, skip=0.012):
    """A row of thread along a line. Now and then one has worn through."""
    P_ = np.array(pts, float); d = np.linalg.norm(np.diff(P_, axis=0), axis=1); L_ = np.concatenate([[0], np.cumsum(d)])
    U_ = np.broadcast_to(np.array(up_, float), P_.shape); at_ = lambda t: np.array([np.interp(t, L_, P_[:, k]) for k in range(3)]); un = lambda t: np.array([np.interp(t, L_, U_[:, k]) for k in range(3)])
    V, F, t = [], [], gap
    while t < L_[-1] - long:
        if rng.random() > skip:
            a_, b_ = at_(t), at_(t + long * rng.uniform(0.86, 1.06)); n_ = un(t); n_ /= np.linalg.norm(n_); f_ = b_ - a_; x_ = np.cross(f_, n_); x_ /= np.linalg.norm(x_)
            j = slant * x_ + rng.uniform(-0.00025, 0.00025) * x_; k = len(V)
            V += [a_ - x_ * w * 0.7 - j, a_ + x_ * w * 0.7 - j, a_ + f_ * 0.5 - x_ * w, a_ + f_ * 0.5 + x_ * w, b_ - x_ * w * 0.7 + j, b_ + x_ * w * 0.7 + j, a_ + f_ * 0.22 + n_ * h - j * 0.5, a_ + f_ * 0.78 + n_ * h + j * 0.5]
            F += [(k, k + 1, k + 6), (k + 6, k + 1, k + 3, k + 7), (k, k + 6, k + 7, k + 2), (k + 7, k + 3, k + 5), (k + 7, k + 5, k + 4), (k + 2, k + 7, k + 4)]
        t += long + gap
    return mesh(V, F, m or thread, name, smooth=80)


def belt(path, w=0.046, thick=0.0013, name="Seat belt"):
    """Webbing. path: [(point, the way its width lies)]; it may twist on the way."""
    P_, A = np.array([q[0] for q in path], float), np.array([q[1] for q in path], float)
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    n = (len(P_) - 1) * 7 + 1; t = np.linspace(0, len(P_) - 1, n); i = np.minimum(t.astype(int), len(P_) - 2); f = (t - i)[:, None]
    e = lambda k: P_[np.clip(i + k, 0, len(P_) - 1)]
    C_ = 0.5 * (2 * e(0) + (e(1) - e(-1)) * f + (2 * e(-1) - 5 * e(0) + 4 * e(1) - e(2)) * f**2 + (3 * e(0) - e(-1) - 3 * e(1) + e(2)) * f**3)
    g = f * f * (3 - 2 * f); W_ = A[i] * (1 - g) + A[i + 1] * g
    T = np.gradient(C_, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); W_ -= T * (W_ * T).sum(1, keepdims=True); W_ /= np.maximum(np.linalg.norm(W_, axis=1, keepdims=True), 1e-6); N_ = np.cross(T, W_)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C_, axis=0), axis=1))])
    X = [(-0.5, 0), (-0.44, 0.5), (-0.15, 0.35), (0.15, 0.35), (0.44, 0.5), (0.5, 0), (0.44, -0.5), (0.15, -0.65), (-0.15, -0.65), (-0.44, -0.5)]
    o = rings([[tuple(C_[k] + W_[k] * a_ * w + N_[k] * b_ * thick) for a_, b_ in X] for k in range(n)], web, name, smooth=60)
    t_ = o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        k, j = divmod(l.vertex_index, len(X)); t_.data[l.index].uv = (0.25 + X[j][0] * 0.5, run[k] / 0.092)
    o["own"] = True
    return o


def pad(Ln, width, thick, M, name, bolster=0.03, pleats=5, panel=0.60, rows=11, across=17, ends=(0.05, 0.05), sag=0.0, piping=True, plain=False, sat=0.0, seed=1, fine=True):
    """A seat pad: x across, y along it, z toward whoever sits there. The middle is cloth in pleats, the sides hide, with piping and thread between.
    sat: how much it has been sat in. Pleats go flat there, the foam gives, and the skin of the sides creases where it is asked to bend."""
    q = np.random.default_rng(seed)
    if pleats:
        edge_ = np.linspace(-panel, panel, pleats + 1); edge_[1:-1] += q.uniform(-1, 1, pleats - 1) * 0.10 * panel / pleats
        inner = np.unique(np.concatenate([edge_[k] + (edge_[k + 1] - edge_[k]) * np.array([0, 0.05, 0.14, 0.32, 0.5, 0.68, 0.86, 0.95] if fine else [0, 0.10, 0.5, 0.90]) for k in range(pleats)] + [[panel]]))
        puff = q.uniform(0.75, 1.2, pleats)
    else:
        inner = np.linspace(-panel, panel, across)
    side = np.array([0.68, 0.74, 0.79, 0.84, 0.88, 0.92, 0.955, 0.98, 1.0] if fine else [0.70, 0.80, 0.90, 0.965, 1.0])
    A = np.concatenate([-side[::-1], inner, side])
    ts = np.concatenate([[0, 0.05 * ends[0], 0.16 * ends[0], 0.34 * ends[0], 0.6 * ends[0]], np.linspace(ends[0], Ln - ends[1], rows * 3 if fine else rows), Ln - ends[1] * np.array([0.6, 0.34, 0.16, 0.05, 0])])
    folds = [(q.uniform(0.66, 0.95) * q.choice([-1, 1]), Ln * q.uniform(0.15, 0.9), q.uniform(-0.5, 0.5), q.uniform(0.10, 0.22), q.uniform(0.0012, 0.0032), q.uniform(0.0035, 0.007)) for _ in range(26)] if fine and not plain and sat else []
    wide = [(q.uniform(-0.4, 0.4), Ln * q.uniform(0.2, 0.85), q.uniform(-0.25, 0.25), q.uniform(0.25, 0.5), q.uniform(0.0010, 0.0022), q.uniform(0.007, 0.012)) for _ in range(9)] if folds else []
    ph = q.uniform(0, 7, 8)
    def front(a, t):
        e = math.sqrt(max(0, 1 - (1 - t / ends[0]) ** 2)) if t < ends[0] else 1.0
        if t > Ln - ends[1]:
            e = min(e, math.sqrt(max(0, 1 - (1 - (Ln - t) / ends[1]) ** 2)))
        w, th = width(t / Ln), thick(t / Ln)
        z = th * (0.25 + 0.75 * e)
        edge = max(0.0, (abs(a) - 0.80) / 0.20)
        z = z * (1 - 0.60 * (1 - math.sqrt(max(0, 1 - edge**2))))
        z += bolster * float(ease((abs(a) - panel * 0.80) / 0.30)) * e * (1 - 0.6 * edge**2)
        seat = math.exp(-((t / Ln - 0.50) / 0.27) ** 2) * math.exp(-(a / 0.50) ** 4)
        if pleats and abs(a) < panel - 1e-6:
            k = int(np.searchsorted(edge_, a, "right") - 1); f_ = (a - edge_[k]) / (edge_[k + 1] - edge_[k])
            z += 0.0095 * puff[k] * (1 - abs(2 * f_ - 1) ** 3.2) * e * (1 - 0.55 * sat * seat) * (1 + 0.25 * math.sin(t * 21 + ph[k % 8]) * sat)
        z -= sag * math.exp(-((t / Ln - 0.55) / 0.3) ** 2) * (1 - min(1, abs(a) / 0.7) ** 2)
        if folds:
            for l_, big in ((folds, 1), (wide, 0)):
                for a0, t0, an, lo_, dp, wd in l_:
                    x_, y_ = (a - a0) * w, t - t0; al, ac = x_ * math.cos(an) + y_ * math.sin(an), -x_ * math.sin(an) + y_ * math.cos(an)
                    if abs(ac) < wd * 4 and abs(al) < lo_:
                        z -= dp * sat * (math.exp(-(ac / wd) ** 2) - 0.45 * math.exp(-((ac - wd * 1.6) / wd) ** 2)) * (1 - (al / lo_) ** 2) * e
            z += 0.0011 * sat * (math.sin(a * 9 + t * 31 + ph[0]) + math.sin(a * 17 - t * 19 + ph[1])) * e
        return (a * w * (0.94 + 0.06 * e), t, z)
    R = []
    for t in ts:
        f = [front(a, t) for a in A]
        w = f[-1][0]
        e = max(0.0, min(1.0, t / max(ends[0], 1e-6), (Ln - t) / max(ends[1], 1e-6)))
        lo_ = min(0.30 * thick(t / Ln), 0.7 * f[-1][2])
        R.append(f + [(w * 1.004, t, (lo_ + f[-1][2]) / 2), (w * 1.0, t, lo_), (w * 0.95, t, min(0.004, lo_ * 0.5)), (0, t, 0.0 - 0.012 * e), (-w * 0.95, t, min(0.004, lo_ * 0.5)), (-w * 1.0, t, lo_), (-w * 1.004, t, (lo_ + f[0][2]) / 2)])
    n, V = len(R[0]), [p for r in R for p in r]
    F, I, c0, c1 = [], [], len(side), len(side) + len(inner) - 1
    for k in range(len(R) - 1):
        for i in range(n):
            F.append((k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i))
            I.append(0 if c0 <= i < c1 and not plain else 1)
    F += [tuple(range(n))[::-1], tuple((len(R) - 1) * n + i for i in range(n))]; I += [1, 1]
    o = mesh(V, F, cloth, name, smooth=70)
    o.data.materials.append(hide)
    o.data.polygons.foreach_set("material_index", I)
    stick(o, M)
    out = [o]
    if piping and not plain:
        for s_ in (-1, 1):
            l = [front(s_ * (panel + 0.012), t) for t in ts[2:-2]]
            out.append(stick(tube([(x, y, z + 0.0020) for x, y, z in l], 0.0038, hide, "Piping", res=1), M))
            if fine:
                l = [front(s_ * (panel + 0.055), t) for t in ts[4:-4]]
                out.append(stick(stitch([(x, y, z + 0.0002) for x, y, z in l], (0, 0, 1)), M))
        if fine and pleats:
            for a in edge_[1:-1]:
                l = [front(a - 1e-4, t) for t in ts[4:-4]]
                out.append(stick(stitch([(x, y, z - 0.0002) for x, y, z in l], (0, 0, 1), hide, 0.0036, 0.0026, 0.0007, 0.0006), M))
    return out


def lean(o_, up_, out):
    M = Matrix.Identity(4)
    y, z = Vector(up_).normalized(), Vector(out).normalized()
    x = y.cross(z)
    for i, v in enumerate((x, y, z, o_)):
        for k in range(3):
            M[k][i] = v[k]
    return M


def lining():
    H = up.HGT
    ws, rs = B["ws"], B["rs"]
    whole = [(0, 0.0)] + ws + [(0, H + up.r)] + [(u, H + up.r) for u in np.linspace(0, up.U, 40)][1:] + rs[::-1] + [(up.U, 0.0)] + [(u, 0.0) for u in np.linspace(up.U, 0, 26)][1:-1]
    for q in (1, -1):
        skin(up, whole, liner, "Pillar trim", [B["df"], B["dr"]], side=q, off=-0.034, step=0.09, hem=0, back=True, dent=False)
        a = skin(up, B["df"], vinyl, "Door frame trim", [B["wf"]], side=q, off=-0.030, step=0.10, hem=0, back=True, dent=False)
        skin(up, B["dr"], vinyl, "Door frame trim", [B["wr"]], side=q, off=-0.030, step=0.10, hem=0, back=True, dent=False)
        doors[q].append(a)
        for l, k in ((B["wf"], "f"), (B["wr"], "r")):
            l = l if area(l) > 0 else l[::-1]
            o = bead(up, l, [(0.0095, -0.017), (0.008, -0.030), (0.003, -0.0345), (-0.005, -0.031)], gum, "Window channel", side=q, step=0.09)
            if k == "f":
                doors[q].append(o)
    for c, l in ((0, ws), (up.U, rs)):
        l = l + [(2 * c - u, s) for u, s in l[::-1]]
        l = [v for i, v in enumerate(l) if math.dist(v, l[i - 1]) > 1e-4]
        l = l if area(l) > 0 else l[::-1]
        bead(up, l, [(0.013, -0.004), (0.012, -0.030), (0.004, -0.037), (-0.006, -0.0345)], gum, "Screen gum inside", step=0.08)
    # roof: cloth on a few wires, with a little sag between them
    sag = Flat(lambda x, y: roof(x, y) - 0.030 - 0.006 * np.sin(PI * np.clip((y + 0.2) / 1.35, 0, 1) * 4) ** 2 * (1 - np.clip(np.abs(x) / 0.6, 0, 1) ** 2))
    rim = [tuple(up.P(u, H + up.r)[0][:2]) for u in np.linspace(0, up.U, 40)]
    skin(sag, rim + [(-x, y) for x, y in rim[::-1]][1:-1], liner, "Headlining", hem=0, step=0.085, back=True, dent=False)
    for y in (0.137, 0.475, 0.812):
        tube([(x, y, float(roof(x, y)) - 0.0325) for x in np.linspace(-0.58, 0.58, 13)], 0.0028, liner, "Headlining seam", res=0)
    # the edge of the roof: a padded roll where the cloth is tucked in, so no daylight comes round it
    for q in (1, -1):
        tube([(q * (up.P(u, H + up.r)[0][0] - 0.020), up.P(u, H + up.r)[0][1], float(roof(up.P(u, H + up.r)[0][0] - 0.03, up.P(u, H + up.r)[0][1])) - 0.036) for u in np.linspace(U(-0.16, 1.35)[0], U(1.10, 1.35)[0], 22)], 0.017, liner, "Cant roll", res=2)
    # sun visors and what is tucked under the driver's. Each hangs on a rod along its front edge
    for x, w, k in ((0.328, 0.41, "visor.fl"), (-0.328, 0.41, "visor.fr")):
        M = lean((x, -0.228, 1.349), (0, 1, 0.085), (0, 0.085, -1)); ob = []
        W_, H_ = w - 0.05, 0.135; R = []
        for e, z in ((0.012, 0.0005), (0.003, 0.0030), (0.0, 0.0075), (0.003, 0.0125), (0.012, 0.0155)):              # soft, dented by thumbs, thicker along the rod
            c = dense(corners([(-W_ / 2 + e, -H_ / 2 + e, 0.03), (W_ / 2 - e, -H_ / 2 + e, 0.03), (W_ / 2 - e, H_ / 2 - e, 0.03), (-W_ / 2 + e, H_ / 2 - e, 0.03)], 5), 0.02)
            R.append([(p, 0.086 + v, z + (0.0035 * (0.5 - v / H_) if z > 0.007 else 0) + 0.0012 * math.sin(p * 31 + x * 9) * math.cos(v * 47)) for p, v in c])
        ob.append(stick(rings(R, vinyl, "Sun visor", smooth=60), M))
        c = corners([(-W_ / 2 + 0.008, 0.086 - H_ / 2 + 0.008, 0.024), (W_ / 2 - 0.008, 0.086 - H_ / 2 + 0.008, 0.024), (W_ / 2 - 0.008, 0.086 + H_ / 2 - 0.008, 0.024), (-W_ / 2 + 0.008, 0.086 + H_ / 2 - 0.008, 0.024)], 5)
        ob.append(stick(stitch([(p, v, 0.0162 + 0.0035 * (0.5 - (v - 0.086) / H_) * 0.9) for p, v in c + c[:1]], (0, 0, 1)), M))
        ob.append(tube([(x - W_ / 2 + 0.03, -0.2235, 1.3425), (x + W_ / 2 - 0.02, -0.2235, 1.3425)], 0.0036, bright, "Visor rod", res=2))
        o_ = 1 if x > 0 else -1
        tube([(x + o_ * (W_ / 2 - 0.02), -0.2235, 1.3425), (x + o_ * (W_ / 2 + 0.012), -0.2230, 1.3440), (x + o_ * (W_ / 2 + 0.020), -0.2210, 1.3560)], 0.0040, bright, "Visor pin", res=2)
        stick(slab(0.030, 0.026, 0, 0.006, 0.008, hard, "Visor foot", 0.002, 3), lean((x + o_ * (W_ / 2 + 0.018), -0.219, 1.3575), (0, 1, 0), (0, 0, -1)))
        stick(slab(0.012, 0.020, 0, 0.016, 0.003, hard, "Visor clip", 0.002, 2), lean((x - o_ * (W_ / 2 - 0.012), -0.2235, 1.3565), (0, 1, 0), (0, 0, -1)))
        if x > 0:
            ob.append(stick(ribbon([(-0.05, 0.016, 0.0185), (-0.05, 0.157, 0.0165)], (1, 0, 0), 0.008, gum, "Elastic band", 0.0006), M))
            o = picture("permit", lambda a, b: (-0.105 + 0.10 * a, 0.045 + 0.065 * b, 0.0190 + 0.0008 * a), paper_in, label="Spare permit"); ob.append(stick(seen(o, (0, 0, 1)), M))
            o = picture("receipt", lambda a, b: (0.030 + 0.052 * b, 0.064 + 0.036 * a + 0.012 * b, 0.0178 + 0.005 * a * a), sheet2, 4, 1, crop=(0, 0.35, 1, 0.98), label="Bill"); ob.append(stick(seen(o, (0, 0, 1)), M))
        else:
            o = picture("notice", lambda a, b: (-0.075 + 0.15 * a, 0.055 + 0.051 * b, 0.0180), sheet2, label="Visor notice"); ob.append(stick(seen(o, (0, 0, 1)), M))
        move(k, ob, (x, -0.2235, 1.3425), (1, 0, 0), turn=-88, note="0 = up against the roof, -88 = hanging down in front of the windscreen")
    # the roof lamp: a cast foot, a ribbed lens with dead flies in it, a rocker at the driver's end
    zr = float(roof(0, 0.22)) - 0.029; M = lean((0, 0.22, zr), (0, 1, 0), (0, 0, -1))              # x here is toward the passenger
    stick(rings([[(p * k, v * k, z) for p, v in corners([(-0.074, -0.030, 0.014), (0.074, -0.030, 0.014), (0.074, 0.030, 0.014), (-0.074, 0.030, 0.014)], 5)] for k, z in ((1.0, -0.004), (1.0, 0.004), (0.975, 0.0070), (0.90, 0.0078))], hard, "Lamp foot", smooth=50), M)
    n_ = 24; V, F = [], []
    for j, v in enumerate(np.linspace(-1, 1, 9)):
        for i, p in enumerate(np.linspace(-1, 1, n_ * 2 + 1)):
            r_ = max(0.0, 1 - abs(p) ** 6) ** 0.5 * max(0.0, 1 - abs(v) ** 4) ** 0.5
            V.append((0.012 + p * 0.046, v * 0.021, 0.0072 + 0.0105 * r_ + (0.0007 if i % 2 else -0.0007) * r_))
    F = [(j * (2 * n_ + 1) + i, j * (2 * n_ + 1) + i + 1, (j + 1) * (2 * n_ + 1) + i + 1, (j + 1) * (2 * n_ + 1) + i) for j in range(8) for i in range(2 * n_)]
    stick(seen(mesh(V, F, dome_m, "Roof lamp lens", smooth=30), (0, 0, 1)), M)
    for p in (-0.063, 0.066):
        stick(lathe([(0.0001, 0.0092), (0.0030, 0.0090), (0.0036, 0.0078)], bright, "Lamp screw", 10, loc=(p, 0.021 if p < 0 else -0.018, 0)), M)
    sw = stick(rings([[(-0.052 + p, v, z + (0.0016 if p < 0 else 0)) for p, v in corners([(-0.0095, -0.0065, 0.002), (0.0095, -0.0065, 0.002), (0.0095, 0.0065, 0.002), (-0.0095, 0.0065, 0.002)], 2)] for z in (0.006, 0.0112)], hard, "Roof lamp switch", smooth=30), M)
    move("lamp.switch", [sw], M @ Vector((-0.052, 0, 0.0075)), (0, 1, 0), turn=14, note="the rocker: 0 = off, 14 = on")
    # mirror, turned to the driver
    c = Vector((0.0, -0.165, 1.292)); to = (Vector(EYE) - c).normalized(); back_ = (Vector((0, 1.6, 1.12)) - c).normalized()
    n = (to + back_).normalized()
    M = lean(c, Vector((0, 0, 1)) - n * n.z, n)
    cm = lambda: corners([(-0.122, -0.030, 0.022), (0.122, -0.030, 0.022), (0.118, 0.031, 0.022), (-0.118, 0.031, 0.022)], 6)
    stick(rings([[(a * k, b * k, z) for a, b in cm()] for k, z in ((0.70, -0.022), (0.86, -0.019), (0.95, -0.011), (1.0, -0.002), (1.0, 0.0040), (0.992, 0.0052), (0.972, 0.0050), (0.966, 0.0040))], hard, "Mirror back", smooth=45), M)
    looking("in", [(a * 0.966, b * 0.95) for a, b in cm()], M, 0.0042, "Rear-view mirror")
    stick(slab(0.030, 0.014, 0, 0.012, 0.004, hard, "Mirror tab", 0.003, 3, y=0.0), M @ Matrix.Translation((0, -0.034, -0.010)) @ Matrix.Rotation(PI / 2, 4, "X"))
    tube([(0, -0.178, 1.300), (0, -0.205, 1.325), (0, -0.226, 1.348)], 0.0065, hard, "Mirror stem", res=2)
    stick(lathe([(0.0001, 0.010), (0.007, 0.0085), (0.010, 0.003), (0.010, -0.002)], hard, "Mirror ball", 14), lean((0, -0.176, 1.298), (0, 0, 1), (0, -1, 0.3)))
    # the pine tree somebody hung there two owners ago; its elastic goes twice round the stem
    hp = Vector((0.0, -0.200, 1.3195)); ob = [tube([hp + Vector((0.0098 * math.cos(t), 0.0098 * math.sin(t) * 0.80, 0.0098 * math.sin(t) * 0.6 + 0.0006 * t)) for t in np.linspace(0, 4 * PI, 26)], 0.0006, bright, "Tree loop", res=0)]
    kn = hp + Vector((0.001, -0.001, -0.066))
    ob += [tube([hp + Vector((0.004, 0, -0.005)), hp + Vector((0.003, 0, -0.03)), kn], 0.0006, wool, "Tree string", res=0), tube([hp + Vector((-0.004, 0.001, -0.005)), hp + Vector((-0.002, 0.0005, -0.03)), kn], 0.0006, wool, "Tree string", res=0)]
    MT = Matrix.Translation(kn + Vector((0, 0, 0.006))) @ Matrix.Rotation(-0.50, 4, "Z")
    for y_, f_ in ((0.0008, False), (-0.0008, True)):
        o = picture("pine", lambda a, b: ((-0.029 + 0.058 * a) * (1 if f_ else -1), y_ + 0.004 * (a - 0.5) ** 2 * (1 - b) * 4 + 0.003 * (1 - b) ** 2, -0.085 + 0.085 * b), pine, 5, 4, label="Pine tree"); ob.append(stick(o, MT))
    move("freshener", ob, hp, (0, 1, 0), turn=25, note="swings both ways: about (0,1,0) when the car turns, about (1,0,0) when it brakes")
    # the permit in the windscreen, low on the passenger's side; readable from the pavement
    P0 = lambda a, b: up.P(np.array([-0.60 + 0.085 * a]), np.array([0.050 + 0.056 * b]))[0] - up.N(np.array([-0.60 + 0.085 * a]), np.array([0.050 + 0.056 * b]))[0] * 0.0050
    picture("permit", P0, paper_in, 2, 1, label="Permit")
    # shelf behind the back seat
    base2 = lambda x: float(up.base(np.array([up.U - up.LEN[2] * abs(x) / 0.785]))[0][1])
    X = np.linspace(-0.70, 0.70, 9)
    grid(lambda i, j: (X[i], (1.255, base2(X[i]) + 0.015)[j], (0.905, 0.925)[j]), 9, 2, carpet, "Parcel shelf")


def door_cards():
    for q in (1, -1):
        for y0, y1, k in ((YA + 0.012, YB - 0.012, "f"), (YB + 0.012, YC - 0.012, "r")):
            zt = lambda y: 0.905
            if k == "f":
                c = corners([(*L(y0, 0.300), 0.03), (*L(y1, 0.300), 0.03), (*L(y1, 0.895), 0.01), (*L(y0, 0.895), 0.01)])
            else:
                a = [v for v in sorted(arch(YR, 40, 0.05), key=lambda v: v[1]) if v[0] < y1 - 0.004 and v[1] > 0.31]
                c = corners([(*L(y0, 0.300), 0.03), (*L(a[0][0], 0.300), 0.01)] + [L(*v) for v in a] + [(*L(y1, a[-1][1] + 0.02), 0.01), (*L(y1, 0.895), 0.01), (*L(y0, 0.895), 0.01)])
            ob = [skin(low, c, vinyl, "Door card", side=q, off=-0.062, step=0.10, hem=0, back=True, dent=False)]
            # the door's own thickness, seen when it opens
            out = B["door"]["front" if k == "f" else "rear"]
            out = out if area(out) > 0 else out[::-1]
            if k == "f":
                ob.append(bead(low, out, [(GAP + 0.0002, -0.012), (0.004, -0.030), (0.012, -0.058), (0.030, -0.0585)], paint, "Door edge", side=q, step=0.08))
            y2 = y1 - 0.05 if k == "f" else 0.80
            c2 = corners([(*L(y0 + 0.07, 0.655), 0.03), (*L(y2, 0.655), 0.03), (*L(y2, 0.850), 0.02), (*L(y0 + 0.07, 0.850), 0.02)])
            ob.append(skin(low, c2, cloth, "Door card cloth", side=q, off=-0.066, step=0.10, hem=0, back=True, dent=False))
            ob.append(bead(low, c2 if area(c2) > 0 else c2[::-1], [(-0.004, -0.061), (0.0, -0.0685), (0.004, -0.061)], vinyl, "Card piping", side=q, step=0.08))
            # padded roll along the top
            ob.append(bead(up, [(U(y, 0.93)[0], 0.0) for y in np.linspace(y0, y1, 9)], [(0.022, -0.018), (0.027, -0.030), (0.024, -0.052), (0.010, -0.074), (-0.012, -0.080), (-0.034, -0.072), (-0.045, -0.050)], vinyl, "Door top roll", False, q, step=0.2))
            X_ = lambda y, z, d: low.P(np.array([low.u(y)]), np.array([low.at(y, z)[1]]))[0] * (q, 1, 1) - np.array([q * d, 0, 0])
            # arm rest with a hand hole
            a0, a1 = (y0 + 0.415, y1 - 0.045) if k == "f" else (y0 + 0.10, 0.80)
            R = []
            for t in np.linspace(0, 1, 9):
                y = a0 + (a1 - a0) * t
                e = math.sin(PI * min(1, 0.12 + t * 4) / 2) * math.sin(PI * min(1, 0.12 + (1 - t) * 6) / 2)
                d = 0.060 + 0.066 * e
                R.append([tuple(X_(y, z, dd)) for z, dd in ((0.690, 0.058), (0.692, d - 0.010), (0.684, d), (0.665, d + 0.002), (0.640, d - 0.012), (0.610, 0.060))])
            ob.append(rings(R, vinyl, "Arm rest", smooth=60))
            # winder
            yw, zw = (y0 + 0.30, 0.565) if k == "f" else (0.62, 0.565)
            M = lean(X_(yw, zw, 0.062), (0, 0, 1), (-q, 0, 0))
            ang = 0.6 if k == "f" else 2.2
            ca, sa = math.cos(ang), math.sin(ang)
            wd = len(ob)
            ob.append(stick(lathe([(0.030, -0.002), (0.030, 0.002), (0.027, 0.0035), (0.024, 0.0035)], gum, "Winder washer", 24), M)); wd = len(ob)
            ob.append(stick(lathe([(0.024, 0.002), (0.024, 0.006), (0.019, 0.010), (0.012, 0.016), (0.0001, 0.018)], hard, "Winder boss", 24), M))
            ob.append(stick(rings([[(x * ca - y * sa, x * sa + y * ca, z + zz) for y, zz in ((-w, -0.003), (w, -0.003), (w * 0.8, 0.003), (-w * 0.8, 0.003))] for x, z, w in ((0.0, 0.013, 0.009), (0.05, 0.018, 0.0075), (0.095, 0.020, 0.008))], bright, "Winder", smooth=40), M))
            ob.append(stick(lathe([(0.0001, 0.018), (0.008, 0.019), (0.0105, 0.026), (0.0115, 0.040), (0.009, 0.046), (0.0001, 0.047)], hard, "Winder knob", 16, loc=(0.093 * ca, 0.093 * sa, 0)), M))
            if k == "f":
                side_ = "fl" if q > 0 else "fr"
                move("winder." + side_, ob[wd:], M.translation, (-q, 0, 0), turn=1150 * q, on="door." + side_, note="a little over three turns from shut to right down")
            # inside handle
            M = lean(X_(y0 + 0.19 if k == "f" else y0 + 0.14, 0.760, 0.066), (0, 0, 1), (-q, 0, 0))
            ob.append(stick(slab(0.115, 0.044, 0, 0.005, 0.012, hard, "Handle plate", 0.002, 3), M))
            lv = [stick(rings([[(x * -q, y + dy, z + dz) for dy, dz in ((-w, 0), (-w * 0.6, 0.0028), (w * 0.6, 0.0028), (w, 0), (w * 0.7, -0.0022), (-w * 0.7, -0.0022))] for x, y, z, w in ((-0.043, 0, 0.006, 0.006), (-0.034, 0, 0.0105, 0.008), (0.010, 0, 0.0125, 0.0078), (0.040, 0.001, 0.0150, 0.0088), (0.049, 0.001, 0.0165, 0.006))], bright, "Door lever", smooth=50), M)]
            ob += lv
            if k == "f":
                move("lever." + side_, lv, M @ Vector((0.040 * q, 0, 0.006)), M.to_3x3() @ Vector((0, 1, 0)), turn=-28 * -q, on="door." + side_, note="pulled toward you it opens the door")
            stick_ = stick(slab(0.0052, 0.0052, 0.004, 0.0062, 0.0026, bright, "Handle screw", 0.0006, 3, x=0.050 * q, y=-0.014), M); ob.append(stick_)
            p = up.P(U(y1 - 0.05, 0.93)[0], 0.0)[0] * (q, 1, 1) - np.array([q * 0.045, 0, 0])
            ob.append(lathe([(0.0035, 0), (0.0035, 0.018), (0.0052, 0.020), (0.0052, 0.030), (0.0001, 0.032)], bright, "Lock pin", 8, loc=(p[0], p[1], p[2] + 0.012)))
            if k == "f":                                          # speaker and a pocket
                M = lean(X_(y0 + 0.13, 0.42, 0.063), (0, 0, 1), (-q, 0, 0))
                ob.append(stick(slab(0.13, 0.13, 0, 0.007, 0.02, hard, "Speaker", 0.003, 3), M))
                for i in range(7):
                    ob.append(stick(slab(0.104, 0.005, 0.006, 0.0085, 0.001, dash, "Speaker bar", 0.0006, 1, y=-0.045 + i * 0.015), M))
                R = [[tuple(X_(y, z, d)) for z, d in ((0.335, 0.060), (0.340, 0.092), (0.44, 0.104), (0.446, 0.100), (0.440, 0.096), (0.350, 0.084))] for y in np.linspace(y0 + 0.27, y1 - 0.05, 4)]
                R = [[tuple(np.array(v) + np.array([0, 0, 0.004 * math.sin(i * 1.1) if j in (2, 3, 4) else 0]) - np.array([q * (0.010 * math.sin(PI * i / 10) if j in (1, 2, 3) else 0), 0, 0])) for j, v in enumerate(r_)] for i, r_ in enumerate([[tuple(X_(y, z, d)) for z, d in ((0.335, 0.060), (0.340, 0.092), (0.44, 0.104), (0.446, 0.100), (0.440, 0.096), (0.350, 0.084))] for y in np.linspace(y0 + 0.27, y1 - 0.05, 11)])]
                ob.append(rings(R, vinyl, "Door pocket", smooth=50))
                ob.append(stitch([np.array(r_[2]) + (r_[1][0] * 0, 0, -0.006) for r_ in R], (-q, 0, 0.1)))
                # what lives in it
                if q > 0:
                    for nm, y_, w_, h_, d_, a_ in (("receipt", y0 + 0.455, 0.050, 0.124, 0.088, 0.16), ("ticket2", y0 + 0.56, 0.072, 0.135, 0.083, -0.12)):
                        ob.append(seen(picture(nm, lambda a, b: tuple(X_(y_ + (a - 0.5) * w_ + a_ * (b - 0.5) * h_, 0.362 + h_ * b - a_ * (a - 0.5) * w_, d_ + 0.010 * b * b - 0.006 * math.sin(3 * a))), sheet2, 4, 6, label="Paper in the pocket"), (0.1, 0.0, 0.7)))
                else:
                    ob.append(seen(picture("map", lambda a, b: tuple(X_(y0 + 0.44 + 0.16 * a, 0.36 + 0.125 * b, 0.086 + 0.005 * a)), paper_in, 2, 2, crop=(0.05, 0.62, 0.5, 0.98), label="Old map"), (-0.1, 0.0, 0.7)))
                ob.append(ribbon([X_(y0 + 0.008 + 0.0, 0.62, 0.055), X_(y0 - 0.03, 0.62, 0.085)], (0, 0, 1), 0.028, hard, "Check strap"))
                if True:
                    doors[q] += ob
        # post between the doors, and its belt
        zc = np.linspace(0.30, 1.33, 9)
        def post(z):
            if z > 0.93:
                p = up.P(*[np.array([v]) for v in U(YB, z)])[0]
            else:
                p = low.P(*[np.array([v]) for v in L(YB, min(z, 0.86))])[0]
            return p
        R = []
        for z in zc:
            p = post(z)
            d = 0.040 if z > 0.93 else 0.052 + 0.0
            w = 0.036 if z > 0.93 else 0.050
            R.append([(q * (p[0] - d + a), YB + b, z) for a, b in ((0.020, -w), (0.0, -w * 0.92), (-0.012, -w * 0.6), (-0.012, w * 0.6), (0.0, w * 0.92), (0.020, w))])
        rings(R, vinyl, "Door post", smooth=50)
        t, m_, b = post(1.21), post(0.94), post(0.42)
        x = lambda p, d: q * (p[0] - d)
        Q_ = lambda z, d, y, a_: ((x(post(z), d), YB + y, z), (math.sin(a_) * q, math.cos(a_), 0.0))
        belt([Q_(1.205, 0.068, -0.004, 0.25), Q_(1.13, 0.066, 0.001, 0.25), Q_(1.05, 0.064, 0.006, 0.20), Q_(0.92, 0.070, 0.012, 0.22), Q_(0.70, 0.078, 0.014, 0.25), Q_(0.40, 0.078, 0.016, 0.25)])
        # the other run has turned over on itself on its way down, as they all do
        tw = PI if q > 0 else -PI * 0.55
        hang = [belt([Q_(1.200, 0.066, -0.010, 0.35), Q_(1.10, 0.080, 0.016, 0.35), Q_(1.02, 0.092, 0.030, 0.35 + tw * 0.10), Q_(0.95, 0.098, 0.036, 0.35 + tw * 0.45), Q_(0.88, 0.098, 0.042, 0.35 + tw * 0.85), Q_(0.78, 0.095, 0.048, 0.35 + tw), Q_(0.62, 0.094, 0.050, 0.35 + tw), Q_(0.36, 0.085, 0.045, 0.35 + tw)])]
        for k_ in range(3):                                           # the sewn anchor at its foot: a box of thread
            ob_ = [(x(post(0.42), 0.0885), YB + 0.030 + 0.012 * k_, 0.40), (x(post(0.42), 0.0885), YB + 0.030 + 0.012 * k_, 0.47)]; hang.append(stitch(ob_, (-q, 0, 0), slant=0.002))
        M = lean((x(t, 0.060), YB - 0.006, 1.215), (0, 0, 1), (-q, 0, 0))
        stick(slab(0.062, 0.050, 0, 0.012, 0.012, hard, "Belt guide", 0.004, 3), M)
        stick(lathe([(0.0001, 0.020), (0.010, 0.019), (0.013, 0.014), (0.013, 0.010)], bright, "Belt bolt", 10, loc=(0, 0.012, 0)), M)
        M = lean((x(post(0.72), 0.088), YB + 0.030, 0.745), (0, 0, 1), (-q, 0, 0))
        hang.append(stick(slab(0.050, 0.030, 0, 0.004, 0.006, bright, "Belt tongue", 0.0015, 3), M))
        if q < 0:                                                     # the run from the reel up to the guide stays: it is there whether the belt is worn or not
            move("belt.fr", hang, (x(t, 0.060), YB - 0.006, 1.215), (0, 0, 1), note="the passenger's belt, hanging unworn: hide it when somebody sits there")
        box(q * 0.700, YB + 0.03, 0.255, 0.09, 0.13, 0.16, hard, 0.012, "Belt reel")


def floor():
    ys = [-1.02, -0.92, -0.72, -0.60, -0.2, 0.30, 0.80, 0.86, 0.90]
    zf = [0.62, 0.40, 0.262, 0.245, 0.243, 0.243, 0.243, 0.243, 0.246]
    X = [-0.745, -0.725, -0.71, -0.40, -0.165, -0.135, -0.10, 0.0, 0.10, 0.135, 0.165, 0.40, 0.71, 0.725, 0.745]
    tun = lambda y: 0.170 if y < 0.2 else 0.120 if y < 0.85 else 0.06
    def fn(i, j):
        x, y, z = X[i], ys[j], zf[j]
        a = abs(x)
        z += tun(y) * (1 if a <= 0.10 else 0.72 if a < 0.14 else 0.0) if y > -0.95 else 0
        z += 0.0 if a < 0.72 else 0.030 if a < 0.73 else 0.080
        return (x, y, z)
    seen(grid(fn, len(X), len(ys), carpet, "Carpet", smooth=50), (0, 0.2, 1.1))
    for x in (0.42, -0.42):                                      # rubber mats: a raised lip, ribs worn down where heels go, a corner that will not lie flat
        w_, h_ = 0.40, 0.46; nx, ny = 61, 15
        def zz(i, j):
            u, v = i / (nx - 1), j / (ny - 1); e = min(u * w_, (1 - u) * w_, v * h_, (1 - v) * h_)
            z = 0.0035 if e < 0.0005 else 0.0095 if e < 0.012 else 0.0055
            if e >= 0.012:
                heel = math.exp(-(((u - (0.42 if x > 0 else 0.5)) / 0.20) ** 2 + ((v - 0.72) / 0.18) ** 2)) * (1.0 if x > 0 else 0.4)
                z += (0.0032 * (1 - 0.8 * heel) if (i // 2) % 3 == 0 else 0) - 0.0015 * heel
            z += 0.030 * max(0.0, u - 0.72) ** 1.5 * max(0.0, 0.30 - v) * 10 * (1 if x > 0 else 0.35) + 0.0015 * math.sin(u * 7 + v * 5 + x)
            return (x - w_ / 2 + w_ * u, -0.42 - h_ / 2 + h_ * v, 0.2445 + z)
        seen(grid(zz, nx, ny, gum, "Floor mat", smooth=35), (0, 0, 2))
    o = picture("tram", lambda a, b: (-0.20 - 0.055 * a - 0.02 * b, -0.245 + 0.028 * b - 0.02 * a, 0.2560 + 0.004 * abs(a - 0.45) * 2 + 0.001 * b), sheet2, 6, 1, label="Tram ticket"); seen(o, (0, 0, 2))
    o = picture("receipt", lambda a, b: (-0.52 + 0.052 * a + 0.03 * b, -0.36 + 0.115 * b, 0.2580 + 0.018 * (b - 0.4) ** 2 * 4 + 0.002 * a), sheet2, 2, 9, label="Dropped receipt"); seen(o, (0, 0, 2))
    mesh([(-0.76, -0.66, 0.66), (0.76, -0.66, 0.66), (0.76, -1.02, 0.60), (-0.76, -1.02, 0.60)], [(0, 1, 2, 3)], gloom, "Under the dash")
    seen(mesh([(-0.60, 0.905, 0.23), (0.60, 0.905, 0.23), (0.60, 0.888, 0.40), (-0.60, 0.888, 0.40)], [(0, 1, 2, 3)], carpet, "Heel board"), (0, 0, 0.6))
    for q in (1, -1):
        seen(mesh([(q * 0.745, -1.02, 0.24), (q * 0.745, -0.620, 0.24), (q * 0.745, -0.620, 0.905), (q * 0.745, -1.02, 0.62)], [(0, 1, 2, 3)], carpet, "Kick panel"), (0, -0.5, 0.6))
        # its outer edge stays 14 mm inside the skin: standing out of it, it filled the shut line in front of the door with black
        edge = lambda i, j: (0.815, 0.843, 0.844, 0.8395, 0.806)[j] if i == 4 else 0.788 if i == 3 and j == 4 else (0.745, 0.7475, 0.760, 0.800)[i]
        seen(grid(lambda i, j: (q * edge(i, j), (-0.6205, -0.608, -0.598, -0.594, -0.594)[i], min(0.24 + 0.70 * j / 4, (1, 1, 1, 0.925, 0.915)[i])), 5, 5, vinyl, "Front post trim", smooth=60), (0, 0.4, 0.7))
        seen(mesh([(q * 0.56, 0.838, 0.235), (q * 0.82, 0.838, 0.235), (q * 0.82, 0.838, 0.60), (q * 0.56, 0.838, 0.60)], [(0, 1, 2, 3)], carpet, "Heel board"), (0, 0, 0.6))
        for y0, y1 in ((YA, YB - 0.05), (YB + 0.05, 0.86)):       # chrome tread plates on the sills
            box(q * 0.768, (y0 + y1) / 2, 0.306, 0.050, y1 - y0 - 0.02, 0.004, bright, 0.001, "Tread plate")
        mesh([(q * 0.80, YA - 0.02, 0.236), (q * 0.80, 0.90, 0.236), (q * 0.795, 0.90, 0.306), (q * 0.795, YA - 0.02, 0.306), (q * 0.735, 0.90, 0.306), (q * 0.735, YA - 0.02, 0.306)], [(0, 1, 2, 3) if q > 0 else (3, 2, 1, 0), (3, 2, 4, 5) if q > 0 else (5, 4, 2, 3)], hard, "Inner sill")
    for x, w, z in ((0.475, 0.052, 0.415), (0.385, 0.052, 0.415), (0.275, 0.045, 0.39)):
        M = lean((x, -0.735, z), (0, -0.55, 1), (0, 1, 0.55))
        stick(slab(w, 0.062 if w > 0.05 else 0.12, 0, 0.012, 0.006, gum, "Pedal", 0.003, 3), M)
        for i in range(5):
            stick(slab(w * 0.82, 0.0045, 0.011, 0.0138, 0.001, gum, "Pedal rib", 0.0008, 1, y=(i - 2) * (0.011 if w > 0.05 else 0.021)), M)
        tube([(x, -0.745, z + 0.01), (x, -0.84, z + 0.14), (x, -0.86, z + 0.30)], 0.007, hard, "Pedal arm", res=1)


def seats():
    r8, r = math.radians(9), math.radians(17)
    for x in (0.370, -0.370):
        M = lean((x, -0.090, 0.330), (0, math.cos(r8), -math.sin(r8)), (0, math.sin(r8), math.cos(r8)))
        pad(0.53, lambda t: 0.255 - 0.012 * t, lambda t: 0.150 - 0.015 * t, M, "Seat cushion", 0.026, 5, sag=0.012 if x > 0 else 0.004, sat=1.0 if x > 0 else 0.55, seed=5 if x > 0 else 8)
        o_ = (x, 0.395, 0.405)
        Y, Z = (0, math.sin(r), math.cos(r)), (0, -math.cos(r), math.sin(r))
        M = lean(o_, Y, Z)
        pad(0.600, lambda t: 0.250 - 0.045 * t**2.2, lambda t: 0.120 - 0.045 * t, M, "Seat back", 0.034, 5, rows=12, ends=(0.05, 0.07), sag=0.008 if x > 0 else 0.0, sat=1.0 if x > 0 else 0.5, seed=15 if x > 0 else 23)
        pad(0.175, lambda t: 0.135 - 0.012 * abs(t - 0.4), lambda t: 0.085, lean(Vector(o_) + Vector(Y) * 0.625 + Vector(Z) * 0.004, Y, Z), "Head rest", 0.004, 0, 0.72, rows=5, across=17, ends=(0.05, 0.05), sat=0.5, seed=31 if x > 0 else 37)
        for dx in (-0.05, 0.05):
            a, b = Vector(o_) + Vector(Y) * 0.585 + Vector(Z) * 0.040, Vector(o_) + Vector(Y) * 0.650 + Vector(Z) * 0.040
            tube([(a.x + dx, a.y, a.z), (b.x + dx, b.y, b.z)], 0.0055, bright, "Head rest post", res=1)
        for dx in (-0.20, 0.20):
            box(x + dx, 0.14, 0.246, 0.035, 0.50, 0.045, gloom, 0.004, "Seat runner")
        box(x, 0.14, 0.285, 0.44, 0.46, 0.055, gloom, 0.01, "Seat pan")
        f = 1 if x > 0 else -1
        tube([(x + f * 0.262, 0.42, 0.40), (x + f * 0.272, 0.36, 0.40)], 0.014, hard, "Recliner", res=2)
        tube([(x - f * 0.262, 0.36, 0.33), (x - f * 0.252, 0.33, 0.47)], 0.007, hard, "Buckle stalk", res=1)
        M = lean((x - f * 0.252, 0.325, 0.470), (0, -0.2, 1), (-f, 0, 0)); stick(slab(0.028, 0.055, -0.009, 0.009, 0.005, hard, "Belt buckle", 0.003, 2, y=0.02), M); stick(slab(0.018, 0.012, -0.004, 0.0098, 0.001, red_in, "Buckle button", 0.001, 1, y=0.040), M)
        if x > 0:                                                 # the outer side has split where someone slides out forty times a day
            M = lean((x, -0.090, 0.330), (0, math.cos(r8), -math.sin(r8)), (0, math.sin(r8), math.cos(r8)))
            dg = C.evaluated_depsgraph_get(); C.view_layer.update(); hit = lambda u, v: next((h[1] for h in [C.scene.ray_cast(C.evaluated_depsgraph_get(), M @ Vector((u, v, 0.4)), (M.to_3x3() @ Vector((0, 0, -1))))] if h[0]), None)
            V, F, lip = [], [], [[], []]
            for i, t in enumerate(np.linspace(0, 1, 13)):
                w_ = 0.0062 * math.sin(PI * t) ** 0.7 * (1 + 0.35 * math.sin(t * 23)); u, v = 0.196 + 0.010 * math.sin(t * 5), 0.185 + 0.125 * t
                for j in (-1, 0, 1):
                    p_ = hit(u + j * w_, v); V.append(p_ + Vector((0, 0, 0.0009 if j else 0.0004)))
                    if j: lip[(j + 1) // 2].append(p_ + Vector((0, 0, 0.0012 + 0.0012 * math.sin(PI * t))))
            F = [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(12) for j in range(2)]
            seen(mesh(V, F, foam, "Split"), (0.4, 0, 2))
            for l in lip: tube(l, 0.0014, hide, "Split lip", res=0)
    # back bench
    M = lean((0, 0.870, 0.300), (0, 0.995, -0.10), (0, 0.10, 0.995))
    pad(0.50, lambda t: 0.572, lambda t: 0.150, M, "Back seat", 0.014, 11, 0.80, rows=8, sat=0.4, seed=41, fine=False)
    t = math.radians(22)
    M = lean((0, 1.245, 0.390), (0, math.sin(t), math.cos(t)), (0, -math.cos(t), math.sin(t)))
    pad(0.535, lambda t: 0.572 + 0.075 * float(ease((t - 0.52) / 0.14)), lambda t: 0.115, M, "Back seat back", 0.014, 11, 0.80, rows=8, sat=0.4, seed=43, fine=False)
    for q in (1, -1):
        seen(mesh([(q * 0.738, 0.90, 0.22), (q * 0.738, 1.60, 0.22), (q * 0.738, 1.60, 0.96), (q * 0.738, 0.90, 0.96)], [(0, 1, 2, 3)], gloom, "Side blind"), (0, 1, 0.6))
        W = [(0.85, 0.24), (0.85, 0.62), (0.90, 0.700), (1.54, 0.700)]                                                 # the wheel's hump, trimmed
        mesh([(q * 0.582, y, z) for y, z in W] + [(q * 0.582, 1.54, 0.24)], [(0, 1, 2, 3, 4) if q < 0 else (4, 3, 2, 1, 0)], vinyl, "Wheel hump")
        seen(mesh([(q * x, y, z) for y, z in W for x in (0.582, 0.735)], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)], vinyl, "Wheel hump top", smooth=40), (0, 0.4, 1.2))
        mesh([(q * 0.690, 1.04, 0.695), (q * 0.690, 1.54, 0.695), (q * 0.690, 1.54, 0.93), (q * 0.690, 1.04, 0.93)], [(0, 1, 2, 3) if q < 0 else (3, 2, 1, 0)], vinyl, "Back quarter trim")
        mesh([(q * 0.705, 0.84, 0.60), (q * 0.705, 1.12, 0.60), (q * 0.705, 1.12, 0.915), (q * 0.705, 0.99, 0.915)], [(0, 1, 2, 3) if q < 0 else (3, 2, 1, 0)], vinyl, "Back quarter trim")


def SECOND_OFF(o, name, crop):
    """The bright version of something on the first sheet."""
    SECOND.discard(name); t = o.data.uv_layers["Tile"]
    for l in o.data.loops:
        j, i = divmod(l.vertex_index, 2); t.data[l.index].uv = rect(name, i, j, crop)
    SECOND.add(name)


def dashboard():
    base = lambda x: float(up.base(np.array([up.c1 * min(abs(x), 0.79) / 0.807]))[0][1])
    X = np.linspace(-0.752, 0.752, 31)
    prof = lambda yb: [(yb + 0.010, 0.915), (yb + 0.050, 0.934), (max(yb + 0.09, -0.590), 0.943), (-0.520, 0.948), (-0.470, 0.948), (-0.442, 0.943), (-0.428, 0.932), (-0.424, 0.918), (-0.430, 0.906), (-0.446, 0.899), (-0.470, 0.897), (-0.474, 0.893)]
    X = np.unique(np.concatenate([X[(X < 0.150) | (X > 0.5395)], [0.150, 0.1735, 0.1785, 0.25, 0.34, 0.43, 0.5345, 0.5395]]))
    P_ = [prof(base(x)) for x in X]
    for i, x in enumerate(X):                                    # the pad is cut away where the instruments stand
        if 0.176 < x < 0.535:
            P_[i] = [(min(y, -0.535 - 0.004 * k), z if k < 3 else 0.945 - 0.006 * (k - 3) * 1.8) for k, (y, z) in enumerate(P_[i])]
    n = len(P_[0])
    seen(grid(lambda i, j: (max(-w_, min(w_, X[i])) if (w_ := 0.752 - 0.115 * max(0.0, -0.50 - P_[i][j][0]) / 0.12) else 0, *P_[i][j]), len(X), n, dash, "Dash top", smooth=55), EYE)
    ft = 8.0                                                     # the fascia leans a little
    fas = facing((0, -0.462, 0.835), ft)
    gx0, gx1, gy0, gy1 = 0.445 - 0.2185, 0.445 + 0.2185, -0.0612, 0.0452
    q4 = lambda x0, y0, x1, y1: [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
    V = [v for r_ in ((-0.752, -0.075, gx0, 0.062), (gx1, -0.075, 0.752, 0.062), (gx0, -0.075, gx1, gy0), (gx0, gy1, gx1, 0.062)) for v in q4(*r_)]
    seen(stick(mesh(V, [tuple(range(k, k + 4)) for k in range(0, 16, 4)], wood, "Fascia"), fas), EYE)
    low_ = [(-0.448, 0.766), (-0.424, 0.766), (-0.410, 0.758), (-0.403, 0.742), (-0.404, 0.715), (-0.418, 0.690), (-0.450, 0.668), (-0.52, 0.655), (-0.66, 0.652)]
    seen(grid(lambda i, j: (X[::3][i], *low_[j]), len(X[::3]), len(low_), dash, "Knee roll", smooth=55), (0.3, 0.2, 0.75))
    # a stitched seam along the brow
    y, z = -0.4262, 0.9285
    tube([(x, y, z) for x in (-0.75, 0.172)], 0.0016, dash, "Brow seam", res=0)
    for x0, x1 in ((-0.745, 0.165), (0.555, 0.745)):
        for dy, dz in ((0.0024, 0.0050), (0.0010, -0.0055)):
            stitch([(x, y + dy, z + dz) for x in np.linspace(x0, x1, 30)], (0, 1, 0.35), long=0.0062, gap=0.0032, w=0.0011)
    # twelve summers have opened the skin along the foot of the windscreen
    P_c = [(-0.33 + 0.30 * t, -0.612 + 0.012 * math.sin(t * 9) + 0.007 * math.sin(t * 23 + 1), 0) for t in np.linspace(0, 1, 34)]
    V, F, lp = [], [], [[], []]
    for i, (x, yy, _) in enumerate(P_c):
        t = i / 33; w_ = 0.0026 * math.sin(PI * t) ** 0.6 * (1 + 0.5 * math.sin(t * 31)); zz = 0.9395
        dgz = C.scene.ray_cast(C.evaluated_depsgraph_get(), Vector((x, yy, 1.2)), Vector((0, 0, -1))) if i == 0 else None
        for j in (-1, 0, 1):
            h_ = C.scene.ray_cast(C.evaluated_depsgraph_get(), Vector((x, yy + j * w_, 1.0)), Vector((0, 0, -1)))
            zz = h_[1].z if h_[0] and h_[1].z > 0.9 else zz
            V.append((x, yy + j * w_, zz + (0.0006 if j else 0.0003)))
            if j: lp[(j + 1) // 2].append((x, yy + j * w_, zz + 0.0010 + 0.0008 * math.sin(PI * t)))
    F = [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(33) for j in range(2)]
    seen(mesh(V, F, foam, "Crack"), (0, 0, 3))
    for l in lp: tube(l, 0.0009, dash, "Crack lip", res=0)
    # the ticket nobody has paid, sunning itself
    o = picture("ticket", lambda a, b: (-0.115 - 0.074 * a - 0.028 * b, -0.485 - 0.128 * b + 0.018 * a, 0.9495 - 0.010 * max(0, b - 0.55) + 0.006 * abs(b - 0.48) * 2 + 0.010 * max(0, a - 0.7) ** 1.5), sheet2, 6, 8, label="Parking ticket"); seen(o, (0, 0, 3))
    # ---- instrument pod
    O = Vector((0.345, -0.452, 0.892)); tilt = 21
    M = facing(O, tilt)
    def ring(e, z, lift=0.0, zt=0.0):
        w0, w1, h0, h1 = -0.150 - e, 0.180 + e, -0.080 - e, 0.074 + e
        c = corners([(w0, h0, 0.016 + e), (w1, h0, 0.016 + e), (w1 - 0.006, h1, 0.034 + e), (w0 + 0.006, h1, 0.034 + e)], 6)
        return [(a, b, z + zt * (b - h0) / (h1 - h0)) for a, b in c]
    stick(rings([ring(0.010, -0.10), ring(0.016, -0.02), ring(0.016, 0.020, zt=0.030), ring(0.012, 0.030, zt=0.034), ring(0.005, 0.0335, zt=0.036), ring(0.0, 0.030, zt=0.034), ring(-0.001, 0.0, zt=0.020), ring(-0.003, -0.018)], dash, "Instrument pod", ends=False, smooth=50), M)
    b_ = ring(0.001, -0.0175); stick(mesh(b_, [tuple(range(len(b_)))], hard, "Instrument board"), M)
    def disc(name, x, y, r, n=48):
        """A dial at the foot of its own well: a black throat, a step, a bright lip."""
        z = -0.0155
        c = [(0.0, 0.0)] + [(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n)) for i in range(n)]
        o = mesh([(x + a, y + b, z) for a, b in c], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], dials, "Dial " + name)
        t = o.data.uv_layers.new(name="Tile")
        for l in o.data.loops:
            a, b = c[l.vertex_index]
            t.data[l.index].uv = rect(name, 0.5 + a / r / 2 * 0.985, 0.5 + b / r / 2 * 0.985)
        o["own"] = True
        stick(o, M)
        stick(lathe([(r - 0.0008, z - 0.0005), (r - 0.0006, z + 0.0050), (r + 0.0004, z + 0.0056), (r + 0.0010, z + 0.0122), (r + 0.0022, z + 0.0136)], hard, "Dial well", n, loc=(x, y, 0)), M)
        stick(lathe([(r + 0.0016, z + 0.0130), (r + 0.0024, z + 0.0142), (r + 0.0034, z + 0.0142), (r + 0.0041, z + 0.0130), (r + 0.0046, z - 0.002)], bright, "Dial lip", n, loc=(x, y, 0)), M)
    ax = M.to_3x3() @ Vector((0, 0, 1))
    for name, x, y, r, k in (("speedo", -0.088, 0.008, 0.0570, "speed"), ("rev", 0.036, 0.008, 0.0570, "rev")):
        disc(name, x, y, r)
        a = math.radians(225)
        d, nn = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        c = Vector((x, y, -0.0055))
        R = [[c + d * t + nn * w * i + Vector((0, 0, h * j)) for i, j in ((-1, 0), (1, 0), (0.4, 1), (-0.4, 1))] for t, w, h in ((-0.012, 0.0016, 0.0012), (0.0, 0.0018, 0.0014), (0.0475, 0.0006, 0.0006))]
        o = [stick(rings(R, needle_m, "Needle", smooth=30), M), stick(lathe([(0.0068, -0.0140), (0.0070, -0.0040), (0.0058, -0.0022), (0.0015, -0.0016), (0.0001, -0.0020)], hard, "Needle hub", 20, loc=(x, y, 0)), M)]
        pv = M @ Vector((x, y, -0.004))
        part("needle." + k, o, tuple(pv), tuple(ax))
        NEEDLES[k] = dict(pivot=[round(v, 4) for v in pv], axis=[round(v, 4) for v in ax], degrees=-270)
    disc("small", 0.137, 0.018, 0.0340, 24)
    for a, yy in ((math.radians(66), 0.018), (math.radians(258), 0.018)):
        c = Vector((0.137, yy, -0.0068)); d, nn = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        stick(rings([[c + d * t + nn * w * i + Vector((0, 0, 0.0008 * j)) for i, j in ((-1, 0), (1, 0), (0, 1))] for t, w in ((0.002, 0.0011), (0.0255, 0.0004))], needle_m, "Small needle", smooth=30), M)
    stick(lathe([(0.0052, -0.0150), (0.0052, -0.0050), (0.0042, -0.0042), (0.0001, -0.0040)], hard, "Small needle hub", 16, loc=(0.137, 0.018, 0)), M)
    stick(rings([[(0.130 + a * k, -0.0370 + b * k2, z) for a, b in ((-0.041, -0.0078), (0.041, -0.0078), (0.041, 0.0078), (-0.041, 0.0078))] for k, k2, z in ((1.035, 1.20, -0.0180), (1.035, 1.20, -0.0090), (1.01, 1.04, -0.0085), (1.0, 1.0, -0.0140))], hard, "Lamp row frame", ends=False, smooth=30), M)
    tile("lamps", 0.130, -0.0370, 0.080, 0.01385, -0.0135, dials, M)
    tile_ = picture("lamps", lambda a, b: (0.130 - 0.040 + 0.080 * (0.4 + 0.2 * a), -0.0370 - 0.0069 + 0.01385 * b, -0.0132), signal, crop=(0.4, 0, 0.6, 1), label="Turn lamp"); SECOND_OFF(tile_, "lamps", (0.4, 0, 0.6, 1)); stick(tile_, M)
    # ---- the middle: vents, clock, wireless, heater
    C_ = facing((-0.020, -0.4545, 0.832), ft)
    stick(slab(0.300, 0.142, -0.01, 0.010, 0.010, hard, "Centre panel", 0.004, 4), C_)
    def vent(M, x, y, w, h):
        stick(rings([[(x + a * k, y + b * k2, z) for a, b in corners([(-w / 2, -h / 2, 0.006), (w / 2, -h / 2, 0.006), (w / 2, h / 2, 0.006), (-w / 2, h / 2, 0.006)], 3)] for k, k2, z in ((1.0, 1.0, 0.008), (1.0, 1.0, 0.0135), (0.95, 0.90, 0.0145), (0.92, 0.84, 0.0125), (0.92, 0.84, 0.0085))], hard, "Vent", smooth=40), M)
        for i in range(4):
            yy = y - h * 0.30 + i * h * 0.20
            stick(mesh([(x - w * 0.46, yy - 0.0012, 0.0128), (x + w * 0.46, yy - 0.0012, 0.0128), (x + w * 0.46, yy + 0.0040, 0.0092), (x - w * 0.46, yy + 0.0040, 0.0092), (x - w * 0.46, yy - 0.0030, 0.0122), (x + w * 0.46, yy - 0.0030, 0.0122)], [(0, 1, 2, 3), (4, 5, 1, 0)], hard, "Vent slat"), M)
        stick(slab(0.007, 0.010, 0.012, 0.0165, 0.001, bright, "Vent tab", 0.001, 1, x=x, y=y), M)
    vent(C_, -0.092, 0.044, 0.100, 0.040); vent(C_, 0.092, 0.044, 0.100, 0.040)
    M = C_
    o = picture("clock", lambda a, b: (-0.020 + 0.040 * a, 0.024 + 0.040 * b, 0.0106), dials, label="Clock"); stick(o, M)
    stick(rings([[(a * k, 0.044 + b * k, z) for a, b in corners([(-0.021, -0.021, 0.004), (0.021, -0.021, 0.004), (0.021, 0.021, 0.004), (-0.021, 0.021, 0.004)], 3)] for k, z in ((1.10, 0.010), (1.08, 0.0145), (1.0, 0.0145), (0.95, 0.0108))], bright, "Clock rim", ends=False, smooth=40), M)
    # wireless
    stick(slab(0.190, 0.052, 0.009, 0.0165, 0.004, hard, "Wireless", 0.002, 3, y=-0.010), M)
    tile("radio", 0.0, -0.001, 0.112, 0.0192, 0.0169, dials, M)
    stick(rings([[(a * k, -0.001 + b * k2, z) for a, b in ((-0.0575, -0.0110), (0.0575, -0.0110), (0.0575, 0.0110), (-0.0575, 0.0110))] for k, k2, z in ((1.03, 1.14, 0.0160), (1.02, 1.10, 0.0185), (0.995, 0.98, 0.0185), (0.985, 0.93, 0.0168))], bright, "Dial frame", ends=False, smooth=30), M)
    zc = M.to_3x3() @ Vector((0, 0, 1))
    stick(slab(0.0016, 0.0200, 0.0174, 0.0181, 0.0005, red_p, "Tuner", 0.0002, 1, x=0.0, y=-0.001), M)
    move("tuner", [C.scene.objects[-1] if False else bpy.data.objects["Tuner"]], M @ Vector((0, -0.001, 0.0177)), M.to_3x3() @ Vector((1, 0, 0)), slide=M.to_3x3() @ Vector((0.045, 0, 0)), note="slides from -1 (88) to +1 (108) times this")
    for x, k in ((-0.077, "knob.l"), (0.077, "knob.r")):
        n_ = 36; R = []
        for r_, z in ((0.0128, 0.0165), (0.0130, 0.0180), (0.0127, 0.0275), (0.0116, 0.0300), (0.0100, 0.0304), (0.0092, 0.0296), (0.0030, 0.0292)):
            R.append([(r_ * (1 - (0.035 if i % 2 and 0.017 < z < 0.029 else 0)) * math.cos(2 * PI * i / n_), r_ * (1 - (0.035 if i % 2 and 0.017 < z < 0.029 else 0)) * math.sin(2 * PI * i / n_), z) for i in range(n_)])
        kb = stick(rings(R, bright, "Wireless knob", smooth=28), M @ Matrix.Translation((x, -0.010, 0)))
        mk = stick(slab(0.0012, 0.0052, 0.0292, 0.0302, 0.0003, red_p if x < 0 else hard, "Knob mark", 0.0002, 1, y=0.0062), M @ Matrix.Translation((x, -0.010, 0)) @ Matrix.Rotation(0.7 if x < 0 else -0.4, 4, "Z"))
        move(k, [kb, mk], M @ Vector((x, -0.010, 0.02)), zc, turn=-280, note="volume" if x < 0 else "tuning")
        stick(lathe([(0.0165, 0.016), (0.0165, 0.020), (0.0145, 0.0215), (0.0125, 0.0215)], hard, "Knob collar", 28, loc=(x, -0.010, 0)), M)
    for i in range(5):
        stick(slab(0.0185, 0.0085, 0.015, 0.0235 - (0.004 if i == 2 else 0), 0.0015, satin_in, "Station button", 0.0012, 2, x=-0.043 + i * 0.0215, y=-0.0215), M)
    # cassette in its slot, half out
    stick(slab(0.118, 0.016, 0.009, 0.0125, 0.003, dash, "Cassette slot", 0.001, 2, y=-0.0475), M)
    stick(slab(0.0995, 0.0115, 0.010, 0.049, 0.0015, hard, "Cassette in the slot", 0.0008, 2, y=-0.0475), M)
    stick(picture("cassette", lambda a, b: (-0.0455 + 0.091 * a, -0.0475 + 0.0061, 0.0475 - 0.034 * b), paper_in, crop=(0.03, 0.05, 0.97, 0.62), label="Cassette label"), M)
    # heater and switches along the foot
    K_ = facing((-0.020, -0.4035, 0.7290), 4)
    stick(slab(0.300, 0.056, -0.02, 0.006, 0.006, hard, "Heater panel", 0.002, 3), K_)
    tile("heater", -0.055, 0.0, 0.140, 0.0533, 0.0062, dials, K_)
    for x, y in ((-0.055 - 0.070 + 0.140 * 0.70, 0.0113), (-0.055 - 0.070 + 0.140 * 0.33, -0.0095)):
        stick(slab(0.0085, 0.013, 0.006, 0.0165, 0.002, satin_in, "Heater slide", 0.0015, 2, x=x, y=y), K_)
    tile("switches", 0.080, -0.013, 0.130, 0.0265, 0.0062, dials, K_)
    for i in range(5):
        x = 0.080 - 0.065 + 0.130 * (0.1 + 0.2 * i)
        if i == 4:
            stick(lathe([(0.0085, 0.005), (0.0085, 0.013), (0.007, 0.0145), (0.0001, 0.0140)], bright, "Lighter", 14, loc=(x, 0.009, 0)), K_)
        else:
            stick(rings([[(x + a, 0.009 + b, z) for a, b in ((-0.009, -0.013), (0.009, -0.013), (0.009, 0.013), (-0.009, 0.013))] if z < 0.008 else [(x + a, 0.009 + b, z + (0.004 if (b > 0) == (i > 0) else 0)) for a, b in ((-0.0083, -0.012), (0.0083, -0.012), (0.0083, 0.012), (-0.0083, 0.012))] for z in (0.004, 0.009)], hard if i != 3 else red_in, "Rocker switch", smooth=20), K_)
    # ---- the passenger's side: glove box, vents at the ends, a grab handle worn by nobody
    G_ = facing((-0.445, -0.4535, 0.836), ft)
    lid = [stick(slab(0.434, 0.103, -0.004, 0.0075, 0.010, dash, "Glove box", 0.004, 5, y=-0.008), G_)]
    c = corners([(-0.2085, -0.0525, 0.007), (0.2085, -0.0525, 0.007), (0.2085, 0.0365, 0.007), (-0.2085, 0.0365, 0.007)], 4)
    lid.append(stick(stitch([(p, v, 0.0074) for p, v in c + c[:1]], (0, 0, 1)), G_))
    lid.append(stick(slab(0.420, 0.092, -0.0065, -0.0035, 0.008, liner, "Glove box back", 0.001, 3, y=-0.008), G_))
    lid.append(stick(slab(0.060, 0.018, 0.005, 0.0150, 0.004, bright, "Glove box catch", 0.003, 4, y=0.026), G_))
    lid.append(stick(slab(0.046, 0.0065, 0.0125, 0.0154, 0.002, hard, "Glove box thumb", 0.001, 3, y=0.0225), G_))
    lid.append(stick(lathe([(0.0001, 0.0162), (0.0042, 0.0165), (0.0052, 0.0150)], hard, "Glove box lock", 16, loc=(0.018, 0.0285, 0)), G_))
    move("glovebox", lid, G_ @ Vector((0, -0.0605, 0.0)), G_.to_3x3() @ Vector((1, 0, 0)), turn=74, note="0 = shut, 74 = the lid lying open")
    stick(rings([[(a * k, -0.008 + b * k2, z) for a, b in corners([(-0.2185, -0.0532, 0.012), (0.2185, -0.0532, 0.012), (0.2185, 0.0532, 0.012), (-0.2185, 0.0532, 0.012)], 4)] for k, k2, z in ((1.004, 1.02, -0.0078), (1.004, 1.02, -0.0040), (0.990, 0.965, -0.0040), (0.985, 0.955, -0.030), (0.96, 0.90, -0.19))], gloom, "Glove box well", ends=False), G_)
    stick(mesh([(-0.215, -0.058, -0.188), (0.215, -0.058, -0.188), (0.215, 0.044, -0.188), (-0.215, 0.044, -0.188)], [(0, 1, 2, 3)], gloom, "Glove box end"), G_)
    stick(slab(0.150, 0.107, 0, 0.014, 0.004, hard, "Handbook", 0.002, 2), G_ @ Matrix.Translation((0.055, -0.052, -0.080)) @ Matrix.Rotation(-PI / 2, 4, "X") @ Matrix.Rotation(PI + 0.16, 4, "Z"))
    stick(picture("book", lambda a, b: (-0.074 + 0.148 * a, -0.0525 + 0.105 * b, 0.0143), sheet2, label="Handbook cover"), G_ @ Matrix.Translation((0.055, -0.052, -0.080)) @ Matrix.Rotation(-PI / 2, 4, "X") @ Matrix.Rotation(PI + 0.16, 4, "Z"))
    for i, (x, w_, a_) in enumerate(((-0.090, 0.10, 0.2), (-0.075, 0.085, -0.3), (-0.120, 0.09, 0.05))):
        stick(picture("receipt" if i % 2 else "ticket", lambda a, b: (-w_ / 2 + w_ * a, -0.055 + 0.11 * b, 0.002 + 0.004 * math.sin(a * 5 + i)), sheet2, 4, 1, label="Old papers"), G_ @ Matrix.Translation((x, -0.051 + 0.004 * i, -0.075)) @ Matrix.Rotation(-PI / 2, 4, "X") @ Matrix.Rotation(PI + a_, 4, "Z"))
    for x in (0.690, -0.715):
        vent(facing((x, -0.4545, 0.842), ft), 0, 0, 0.070, 0.062)
    # ---- the wheel
    a = math.radians(24)
    W0 = Vector((0.360, -0.262, 0.878)); axis = Vector((0, math.cos(a), math.sin(a)))
    M = lean(W0, Vector((0, -math.sin(a), math.cos(a))), axis)     # x here is toward the driver's right
    leather = made("Wheel leather", "hide", 0.11, (0.0150, 0.0110, 0.0090), (0.08, 0.75), dirt=0.3, wear=0.4, stain=0.5, stain_scale=11)
    rad, r = 0.187, 0.0142
    ob = [stick(tube([(rad * math.cos(t), rad * math.sin(t), 0) for t in np.linspace(0, 2 * PI, 56, endpoint=False)], r, leather, "Wheel rim", closed=True, res=3), M)]
    v, f = [], []
    n = 110
    for i in range(n):                                            # stitches round the inside of the rim
        t = 2 * PI * i / n
        for dt, zz in ((0.0, 0.0),):
            rr_ = rad - r - 0.0006
            c = lambda tt, z_: (rr_ * math.cos(tt) + 0.0, rr_ * math.sin(tt), z_)
            k = len(v)
            v += [c(t, 0.0065), c(t + 0.010, 0.0060), c(t + 0.034, 0.0005), c(t + 0.024, 0.0)]
            v[k:k + 2] = [((rad - r * 0.86) * math.cos(tt), (rad - r * 0.86) * math.sin(tt), 0.0078) for tt in (t, t + 0.010)]
            f.append((k, k + 1, k + 2, k + 3))
    ob.append(stick(mesh(v, f, vinyl, "Wheel stitches"), M))
    for t0, w0, w1 in ((math.radians(188), 0.019, 0.016), (math.radians(-8), 0.019, 0.016), (math.radians(270), 0.026, 0.019)):
        c, s_ = math.cos(t0), math.sin(t0)
        R = [[(q_ * c - b * s_, q_ * s_ + b * c, z + d) for b, d in ((-w, -0.004), (-w * 0.8, 0.003), (w * 0.8, 0.003), (w, -0.004))] for q_, w, z in ((0.040, w0 * 1.3, -0.016), (0.090, w0, -0.017), (0.140, w1, -0.010), (rad - 0.004, w1 * 1.1, -0.001))]
        ob.append(stick(rings(R, hard, "Wheel spoke", smooth=45), M))
        ob.append(stick(slab(0.052, 0.009, 0, 0.0022, 0.003, dash, "Spoke slot", 0.0008, 2), M @ Matrix.Translation((0.112 * c, 0.112 * s_, -0.0128)) @ Matrix.Rotation(t0, 4, "Z") @ Matrix.Rotation(-0.13, 4, "Y")))
    hub = lambda e, z: [(x, y, z) for x, y in corners([(-0.068 + e, -0.062 + e, 0.026), (0.068 - e, -0.062 + e, 0.026), (0.076 - e, 0.036 - e, 0.022), (-0.076 + e, 0.036 - e, 0.022)], 5)]
    ob.append(stick(rings([hub(0.012, -0.040), hub(0.0, -0.026), hub(0.0, -0.006), hub(0.003, 0.002), hub(0.012, 0.0070), hub(0.030, 0.0092)], dash, "Horn pad", smooth=60), M))
    ob.append(stick(picture("emblem", lambda a_, b_: (-0.013 + 0.026 * a_, -0.024 + 0.026 * b_, 0.0098), badge_in, label="Wheel badge"), M))
    part("steering", ob, tuple(W0), tuple(axis))
    STEER.update(pivot=[round(v, 4) for v in W0], axis=[round(v, 4) for v in axis])
    # column, stalks, key
    sh = lambda k, z: [(x * k, y * k - 0.012, z) for x, y in corners([(-0.052, -0.050, 0.02), (0.052, -0.050, 0.02), (0.046, 0.046, 0.02), (-0.046, 0.046, 0.02)], 4)]
    stick(rings([sh(1.0, -0.040), sh(1.05, -0.055), sh(1.05, -0.15), sh(1.0, -0.23)], hard, "Column shroud", smooth=50), M)
    for q, l_, dz in ((-1, 0.128, 0.02), (1, 0.122, 0.012)):       # left: lamps and turning. right: wipers
        st = stick(rings([[(q * x + 0, 0.008 + x * dz * 2 + w * math.cos(t), -0.082 + 0.16 * (x - 0.05) + w * 0.75 * math.sin(t)) for t in np.linspace(0, 2 * PI, 8, endpoint=False)] for x, w in ((0.045, 0.006), (0.090, 0.0048), (l_ - 0.030, 0.0050), (l_ - 0.026, 0.0078), (l_ + 0.002, 0.0074), (l_ + 0.006, 0.004))], hard, "Stalk", smooth=60), M)
        rg = [stick(rings([[(q * x, 0.008 + x * dz * 2 + w * math.cos(t), -0.082 + 0.16 * (x - 0.05) + w * 0.78 * math.sin(t)) for t in np.linspace(0, 2 * PI, 12, endpoint=False)] for x, w in ((x0, 0.0068), (x0 + 0.0006, 0.0082), (x0 + 0.0022, 0.0082), (x0 + 0.0028, 0.0068))], bright if j else gum, "Stalk ring", smooth=40), M) for j, x0 in enumerate((l_ - 0.022, l_ - 0.0035))]
        move("stalk.l" if q < 0 else "stalk.r", [st] + rg, M @ Vector((q * 0.040, 0.008, -0.083)), axis, turn=11, note="indicator: +11 left, -11 right" if q < 0 else "wipers: +11 on")
    k = M @ Matrix.Translation((0.055, -0.030, -0.095)) @ Matrix.Rotation(PI / 2, 4, "Y")
    stick(lathe([(0.0001, 0.006), (0.010, 0.006), (0.013, 0.003), (0.013, -0.004)], bright, "Ignition", 14), k)
    stick(slab(0.0022, 0.021, 0.004, 0.030, 0.0005, satin_in, "Key", 0.0004, 1), k)
    hang = (k @ Vector((0, -0.008, 0.026)))
    tube([hang, hang + Vector((-0.002, 0.004, -0.018)), hang + Vector((-0.002, 0.005, -0.034))], 0.0010, bright, "Key ring", res=0)
    o = slab(0.026, 0.040, -0.002, 0.002, 0.008, vinyl, "Key fob", 0.001, 3); o.matrix_world = Matrix.Translation(hang + Vector((-0.002, 0.005, -0.053))) @ Matrix.Rotation(1.3, 4, "Z") @ Matrix.Rotation(PI / 2, 4, "X")


def console():
    # between the seats: tray, lever, hand brake
    R = [[(x, y, z) for x, z in ((-0.125, zb), (-0.118, zt - 0.010), (-0.108, zt), (0.108, zt), (0.118, zt - 0.010), (0.125, zb))] for y, zb, zt in ((-0.62, 0.36, 0.655), (-0.52, 0.36, 0.640), (-0.42, 0.36, 0.560), (-0.34, 0.36, 0.490), (-0.10, 0.36, 0.462), (0.34, 0.36, 0.455))]
    rings(R, dash, "Console", smooth=40)
    c = Vector((0.0, -0.215, 0.476))
    R = []
    for z, w, d in ((0.0, 0.062, 0.070), (0.004, 0.058, 0.066), (0.014, 0.050, 0.056), (0.018, 0.053, 0.059), (0.030, 0.038, 0.042), (0.034, 0.041, 0.045), (0.050, 0.022, 0.024), (0.066, 0.0125, 0.013), (0.072, 0.011, 0.011)):
        R.append([(c.x + a + z * 0.10, c.y + b + z * 0.18, c.z + z) for a, b in corners([(-w, -d, w * 0.4), (w, -d, w * 0.4), (w, d, w * 0.4), (-w, d, w * 0.4)], 4)])
    rings(R, vinyl, "Gear gaiter", smooth=60)
    top_ = c + Vector((0.020, 0.036, 0.200)); gl = []
    gl.append(tube([c + Vector((0.006, 0.010, 0.06)), c + Vector((0.012, 0.022, 0.13)), top_ - Vector((0.002, 0.004, 0.02))], 0.0062, bright, "Gear lever", res=2))
    gl.append(lathe([(0.009, -0.026), (0.0135, -0.018), (0.0195, -0.002), (0.0215, 0.012), (0.0195, 0.0225), (0.0140, 0.0262)], hard, "Gear knob", 28, 50, loc=tuple(top_)))
    n = 20
    o = mesh([(0, 0, 0)] + [(0.0143 * math.cos(2 * PI * i / n), 0.0143 * math.sin(2 * PI * i / n), 0) for i in range(n)], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], paper_in, "Gear pattern", loc=tuple(top_ + Vector((0, 0, 0.0266))), rot=(0, 0, PI))
    t = o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        q = o.data.vertices[l.vertex_index].co
        t.data[l.index].uv = rect("knob", 0.5 + q.x / 0.0143 / 2, 0.5 + q.y / 0.0143 / 2)
    o["own"] = True; gl.append(o)
    move("gear", gl, c + Vector((0.002, 0.005, 0.040)), (1, 0, 0), turn=9, note="about (1,0,0): +9 pushed forward (1 3 5), -9 pulled back (2 4 R). About (0,1,0): +-7 across the gate. Turn both, fore-and-aft first")
    # hand brake, on
    h0, h1 = Vector((0.045, 0.262, 0.470)), Vector((0.045, 0.026, 0.578))
    hb = [tube([h0, h1], 0.0085, bright, "Hand brake", res=3)]
    d = (h1 - h0).normalized(); sd = Vector((1, 0, 0)); uu = sd.cross(d)
    R = []
    for t, r_ in ((0.128, 0.0115), (0.132, 0.0142), (0.150, 0.0148), (0.166, 0.0136), (0.180, 0.0146), (0.196, 0.0136), (0.212, 0.0146), (0.228, 0.0137), (0.246, 0.0148), (0.256, 0.0140), (0.260, 0.0110)):      # moulded for four fingers
        R.append([tuple(h0 + d * t + (sd * math.cos(a_) * r_ + uu * math.sin(a_) * r_ * (0.94 if math.sin(a_) > 0 else 1.10))) for a_ in np.linspace(0, 2 * PI, 16, endpoint=False)])
    hb.append(rings(R, hard, "Hand brake grip", smooth=60))
    hb.append(tube([h1 - d * 0.004, h1 + d * 0.012], 0.0062, bright, "Hand brake button", res=3))
    move("handbrake", hb, h0, (1, 0, 0), turn=17, note="0 = pulled up, as it stands now; 17 = let down")
    slab_ = slab(0.060, 0.17, 0, 0.010, 0.02, vinyl, "Hand brake boot", 0.006, 3); slab_.location = (0.045, 0.217, 0.458)
    # paper cup from downstairs
    cx, cy, cz = -0.045, -0.060, 0.463
    n = 24
    prof = [(0.0285, 0.0), (0.0300, 0.004), (0.0385, 0.098)]
    V = [((r) * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), z) for r, z in prof[1:] for i in range(n + 1)]
    o = mesh(V, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], paper_in, "Paper cup", smooth=180, loc=(cx, cy, cz), rot=(0, 0, 2.0))
    t = o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        j, i = divmod(l.vertex_index, n + 1); t.data[l.index].uv = rect("cup", i / n, j)
    o["own"] = True
    lathe([(0.0395, 0.0955), (0.0412, 0.0985), (0.0408, 0.103), (0.0375, 0.1035), (0.0365, 0.109), (0.0340, 0.110), (0.0320, 0.1075), (0.0001, 0.1075)], clear, "Cup lid", 24, loc=(cx, cy, cz))
    lathe([(0.0290, 0.0), (0.0400, 0.0), (0.0425, 0.004), (0.0425, 0.030), (0.0395, 0.031), (0.0385, 0.028)], hard, "Cup holder", 24, loc=(cx, cy, cz - 0.004))
    move("cup", [o for o in bpy.data.objects if o.name.split(".")[0] in ("Paper cup", "Cup lid")], (cx, cy, cz), (0, 0, 1), note="can be lifted out")
    stick(seen(mesh([(0.0085 * math.cos(t) , 0.0045 * math.sin(t), 0) for t in np.linspace(0, 2 * PI, 12, endpoint=False)], [tuple(range(12))], gloom, "Cup hole"), (0, 0, 1)), Matrix.Translation((cx + 0.018, cy + 0.014, cz + 0.1079)))
    # small change, and a pen that leaks
    for i, (x, y_, k, tilt_) in enumerate(((0.004, 0.030, "coin1", 0.0), (0.021, 0.043, "coin2", 0.10), (-0.012, 0.052, "coin2", 0.0), (0.066, 0.004, "coin1", 0.05), (0.028, 0.024, "coin2", 0.22))):
        r_ = 0.0122 if k == "coin1" else 0.0095; M = Matrix.Translation((x, y_, 0.4632 + (0.0016 if tilt_ else 0))) @ Matrix.Rotation(tilt_, 4, "X") @ Matrix.Rotation(i * 1.9 + 0.4, 4, "Z")
        stick(lathe([(r_, 0), (r_, 0.0014), (r_ * 0.93, 0.0017)], satin_in if k == "coin1" else foam, "Coin edge", 24), M)
        n = 24; o = mesh([(0, 0, 0.00165)] + [(r_ * 0.985 * math.cos(2 * PI * j / n), r_ * 0.985 * math.sin(2 * PI * j / n), 0.00165) for j in range(n)], [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)], sheet2, "Coin")
        t = o.data.uv_layers.new(name="Tile")
        for l in o.data.loops:
            q = o.data.vertices[l.vertex_index].co; t.data[l.index].uv = rect(k, 0.5 + q.x / r_ / 2, 0.5 + q.y / r_ / 2)
        o["own"] = True; stick(o, M)
    M = Matrix.Translation((-0.088, 0.045, 0.4645)) @ Matrix.Rotation(1.42, 4, "Z") @ Matrix.Rotation(PI / 2, 4, "Y")
    stick(lathe([(0.0001, -0.070), (0.0012, -0.068), (0.0036, -0.058), (0.0040, -0.050), (0.0040, 0.030), (0.0043, 0.031), (0.0043, 0.066), (0.0030, 0.070), (0.0001, 0.070)], hard, "Pen", 12), M)
    # the cassette box in the tray
    box(0.055, -0.085, 0.462, 0.066, 0.105, 0.015, hard, 0.001, "Cassette case")
    picture("cassette", lambda a, b: (0.055 + 0.031 - 0.062 * (1 - b), -0.135 + 0.100 * a, 0.4774), paper_in, label="Cassette")


def things_left():
    # the map, on the passenger seat, never folded back the way it came
    M = Matrix.Translation((-0.335, 0.125, 0.476)) @ Matrix.Rotation(PI + 0.35, 4, "Z") @ Matrix.Rotation(-0.10, 4, "X")
    f = lambda a: 0.016 * abs(((a * 4 + 0.5) % 1.0) * 2 - 1) if True else 0
    W_, H_ = 0.36, 0.27
    o = picture("map", lambda a, b: (-W_ / 2 + W_ * a, -H_ / 2 + H_ * b + 0.01 * a, 0.006 + 0.020 * abs(((a * 4) % 2.0) - 1.0) + 0.05 * max(0, b - 0.72) ** 1.3 + 0.012 * (a - 0.5) ** 2), paper_in, 16, 6, label="Paper map", smooth=20)
    stick(o, M)
    d = o.data.copy(); u = put(d, "Paper map under"); d.flip_normals(); u.matrix_world = o.matrix_world @ Matrix.Translation((0, 0, -0.0012)); u["own"] = True
    move("map", [o, u], (-0.335, 0.125, 0.476), (0, 0, 1), note="hide it when somebody sits there")
    # torch, rolled against the back of the same seat
    to = [lathe([(0.0001, -0.100), (0.0135, -0.100), (0.0155, -0.096), (0.0155, -0.060), (0.0140, -0.058), (0.0140, 0.020), (0.0160, 0.030), (0.0225, 0.050), (0.0235, 0.056), (0.0235, 0.074), (0.0215, 0.076), (0.0205, 0.071)], gum, "Torch", 20, 35, loc=(-0.240, 0.290, 0.492), rot=(PI / 2, 0, 1.15))]
    m = Matrix.Translation((-0.240, 0.290, 0.492)) @ (Matrix.Rotation(1.15, 4, "Z") @ Matrix.Rotation(PI / 2, 4, "X"))
    to.append(stick(lathe([(0.0208, 0.0715), (0.0120, 0.062), (0.0035, 0.055), (0.0001, 0.055)], bright, "Torch bowl", 20), m))
    to.append(stick(lathe([(0.0236, 0.060), (0.0242, 0.062), (0.0242, 0.066), (0.0236, 0.068)], bright, "Torch ring", 20), m))
    move("map", to, (-0.335, 0.125, 0.476), (0, 0, 1))       # it goes when somebody sits there, too
    # a folded blanket on the back seat
    for k, (z, w, d_, a) in enumerate(((0.462, 0.235, 0.165, 0.05), (0.492, 0.232, 0.160, 0.07), (0.522, 0.226, 0.158, 0.03))):
        R = []
        for e, zz in ((0.012, 0.0), (0.001, 0.006), (0.0, 0.016), (0.002, 0.026), (0.014, 0.0325)):
            c = corners([(-w + e, -d_ + e, 0.02), (w - e, -d_ + e, 0.02), (w - e, d_ - e, 0.02), (-w + e, d_ - e, 0.02)], 3)
            c = dense(c, 0.05)
            R.append([(-0.36 + p * math.cos(a) - q * math.sin(a) + 0.003 * math.sin(q * 40 + k), 1.055 + p * math.sin(a) + q * math.cos(a) + 0.003 * math.sin(p * 33 + k * 2), z + zz + 0.004 * math.sin(p * 11 + k) * math.cos(q * 13) - 0.02 * q) for p, q in c])
        rings(R, wool, "Blanket", smooth=80)
    v, f_ = [], []
    for i in range(46):                                           # its fringe
        x = -0.36 - 0.225 + i * 0.010
        k = len(v); a = rng.uniform(-0.006, 0.006)
        v += [(x, 0.898, 0.507), (x + 0.004, 0.898, 0.507), (x + 0.0035 + a, 0.888, 0.485 + rng.uniform(-0.004, 0.004)), (x + a, 0.888, 0.485)]
        f_.append((k, k + 1, k + 2, k + 3))
    seen(mesh(v, f_, wool, "Blanket fringe"), (-0.36, 0.2, 0.9))


def cabin():
    had = {o.name for o in bpy.data.objects}
    lining(); door_cards(); floor(); seats(); dashboard(); console(); things_left()
    for o in bpy.data.objects:
        if o.name not in had:
            o["inside"] = True


cabin()
for o in C.scene.objects:
    if o.get("door") == "f":
        doors[1 if (np.array([v.co.x for v in o.data.vertices[:20]]).mean()) > 0 else -1].append(o)
WINDOW_WAY = lambda q, d: (d[0] * 0.405, d[1] * 0.405, d[2] * 0.405)
HINGE = tuple(float(v) for v in low.P(low.u(YA + 0.012), low.at(YA + 0.012, 0.6)[1])[0] - np.array([0.022, 0, 0]))
loose = {o.name for v in MOVES.values() for o in v["objects"]}
part("door.fl", [o for o in doors[1] if o.name not in loose], HINGE, (0, 0, 1))
part("door.fr", [o for o in doors[-1] if o.name not in loose], (-HINGE[0], HINGE[1], HINGE[2]), (0, 0, 1))
for q, k in ((1, "fl"), (-1, "fr")):                          # the pane goes down along its own lean, into the door
    a, b = (up.P(*[np.array([v]) for v in U(-0.10, z)])[0] * (q, 1, 1) for z in (0.94, 1.32))
    d = (a - b) / (b[2] - a[2])
    move("window." + k, [PANES[q]], a, (0, 1, 0), slide=np.array(WINDOW_WAY(q, d)), on="door." + k, note="0 = shut, 1 = right down. Not a straight slide: the glass leans and the door is thin, so its foot follows an upright guide. Cabin.window(open, right) in Cabin.swift gives the pose")
for k, v in MOVES.items():
    part(k, v.pop("objects"), tuple(v["pivot"]), tuple(v["axis"]))
taken = {o.name for o in bpy.data.objects if o.get("node")}      # the rest of the inside never moves, but it is a part of its own: what a shut door or lid hides must still be there when it opens
part("inside", [o for o in C.scene.objects if o.get("inside") and o.type in ("MESH", "CURVE", "FONT") and not o.get("node") and o.name not in taken], (0, 0, 0), (0, 0, 1))


def right_way_out(shots=700_000):
    """Turns what shows its back to everyone. The baker does that only for what never moves. Rays from round the car and from the seats: what is hit from behind, and never from in front, is inside out."""
    import random
    from collections import Counter
    from mathutils.bvhtree import BVHTree
    C.view_layer.update(); deps = C.evaluated_depsgraph_get(); P_, F_, W_, r = [], [], [], random.Random(1)
    for o in C.scene.objects:
        if o.type != "MESH" or any(m and MATS.get(m.name, {}).get("kind") == "glass" for m in o.data.materials): continue
        e = o.evaluated_get(deps); d = e.to_mesh(); k = len(P_); P_ += [o.matrix_world @ v.co for v in d.vertices]
        for f in d.polygons: F_.append([k + i for i in f.vertices]); W_.append(o.name)
        e.to_mesh_clear()
    tree, front, back = BVHTree.FromPolygons(P_, F_), Counter(), Counter()
    seats = [Vector(v) for v in ((0.36, 0.18, 1.18), (0.30, 0.0, 1.22), (0.0, 0.1, 1.2), (-0.36, 0.19, 1.18), (0.42, 0.35, 1.25))]
    for k in range(shots):
        if k % 2:
            a = r.uniform(0, 2 * PI); q = r.choice((3.2, 4.5)); e = Vector((q * math.cos(a), q * math.sin(a) * 1.25, r.choice((0.25, 0.5, 1.2, 1.7))))
            d = Vector((r.uniform(-0.9, 0.9), r.uniform(-2.4, 2.4), r.uniform(0.05, 1.45))) - e
        else:
            e, d = r.choice(seats), Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))
        d.normalize(); h = tree.ray_cast(e, d, 20)
        if h[0] is None: continue
        q = [P_[i] for i in F_[h[2]]]; n = Vector()
        for i in range(len(q)): n += q[i].cross(q[(i + 1) % len(q)])
        (front if n.dot(d) < 0 else back)[W_[h[2]]] += 1
    turned = [n for n in back if back[n] >= 5 and back[n] > 8 * front[n] and bpy.data.objects[n].data.users == 1]
    for n in turned:
        bpy.data.objects[n].data.flip_normals()
    print("TURNED", len(turned), sorted({n.split(".")[0] for n in turned}), flush=True)


right_way_out()
# what is seen from outside is a part of its own too: the baker judges by a few eyes, and takes faces from under a strip or a bumper that others do see. Only what is under the floor is left to it.
part("outside", [o for o in C.scene.objects if o.type == "MESH" and not o.get("node") and o.name not in taken and not o.get("inside") and not any(m and MATS.get(m.name, {}).get("kind") == "glass" for m in o.data.materials)
                 and o.name.split(".")[0] not in ("Floor", "Floor side", "Boot floor", "Axle", "Differential", "Prop shaft", "Sump", "Front arm", "Wheel arch wall", "Silencer", "Exhaust pipe")], (0, 0, 0), (0, 0, 1))
meta["moves"], meta["glasses"] = MOVES, GLASSES
for k, v in MOVES.items():
    print("MOVE", k, json.dumps(v), flush=True)

shot("front34", (3.5, -5.0, 1.45), (0.0, -0.2, 0.62), 42)
shot("rear34", (1.6, 6.3, 2.1), (0.0, 0.2, 0.70), 40)
shot("chase", (0, 6.5, 2.1), (0, 0, 0.85), 35)
shot("side", (8.2, -0.1, 1.15), (0, -0.05, 0.68), 58)
shot("cabin", EYE, (0.30, -2.0, 0.80), 28.2)
shot("dash", (0.10, 0.10, 1.12), (0.10, -0.5, 0.83), 26)
shot("seats", (0.0, -0.20, 1.24), (0, 1.0, 0.50), 14)
shot("wheel", (1.9, -2.2, 0.55), (0.75, YF + 0.1, 0.36), 45)
shot("night", (2.3, -5.6, 1.1), (0.0, -0.4, 0.60), 40)
shot("off", (2.6, -4.6, 1.2), (0.0, -1.2, 0.60), 45, layers={"lamps": 0, "brake": 0, "blink": 0})
shot("tail", (-1.5, 3.9, 1.15), (-0.3, 2.1, 0.62), 45)


# ---------------------------------------------------------------- looking at it under strip lights
VIEWS = dict(leaf=((2.5, 1.0, 1.25), (0.95, -0.3, 0.75), 50), open=((3.6, 0.9, 1.5), (0.7, -0.2, 0.75), 45), glassy=((0.9, -3.2, 1.7), (0.05, -0.5, 1.08), 60), deck=((-1.5, 2.6, 1.7), (-0.66, 1.6, 0.93), 60), front34=((3.6, -5.2, 1.5), (0, -0.15, 0.62), 50), rear34=((-3.2, 5.4, 1.75), (0, 0.2, 0.65), 50), side=((9.5, 0, 0.9), (0, 0, 0.70), 66), top=((0.01, 0, 11), (0, 0, 0), 70),
             front=((0, -8, 1.0), (0, 0, 0.7), 80), rear=((0, 8, 1.0), (0, 0, 0.7), 80), arch=((2.6, -2.2, 1.0), (0.84, -1.3, 0.62), 50), archr=((-2.4, 0.4, 1.0), (-0.84, 1.1, 0.62), 50), pane=((1.5, -1.5, 1.25), (0.72, -0.6, 0.95), 60), nose=((1.5, -3.4, 1.1), (0.35, -2.1, 0.68), 50), shoulder=((2.2, -1.6, 1.35), (0.7, -0.3, 0.9), 40), tail=((-1.6, 3.7, 1.2), (-0.35, 2.1, 0.7), 50),
             chase=((0, 6.5, 2.1), (0, 0, 0.85), 35), cabin=(EYE, (0.30, -2.0, 0.80), 28.2), wide=(EYE, (0.10, -2.0, 0.60), 16), dash=((0.10, 0.10, 1.10), (0.10, -0.5, 0.82), 26), seats=((0.0, -0.20, 1.24), (0, 1.0, 0.50), 14), door=((-0.1, 0.0, 1.0), (0.8, -0.05, 0.68), 20), feet=((0.0, 0.25, 1.15), (0.02, -0.25, 0.45), 20), gauges=((0.36, 0.05, 1.10), (0.345, -0.46, 0.90), 50))


def look(names):
    global K
    """A grey hall with long lamps, to read the panels by."""
    b = C.scene.world.node_tree.nodes["Background"]
    b.inputs[0].default_value, b.inputs[1].default_value = (0.5, 0.55, 0.6, 1), 0.10
    if any(n in ("cabin", "wide", "dash", "seats", "gauges", "door", "feet") for n in names):
        b.inputs[1].default_value = 0.8
        light("area", (0, 0.35, 1.33), (1, 0.95, 0.9), 5, "white", 0.8, aim=(0, 0.2, 0), size_y=0.6)
    floor = mat("Backdrop floor", None, 1, (0.10, 0.10, 0.10), 0.5, dirt=0, stain=0)
    box(0, 0, -0.1, 60, 60, 0.1, floor, 0, "Backdrop floor")
    for i, x in enumerate((-4.2, -1.4, 1.4, 4.2)):
        o = light("area", (x, 0, 4.2), (1, 0.97, 0.93), 260, "white", 0.35, aim=(x * 0.6, 0, 0), size_y=9); o.visible_glossy = True
    for x, y in ((8, 0), (-8, 0), (0, -9), (0, 9)):
        o = light("area", (x, y, 1.9), (0.85, 0.92, 1), 160, "white", 7 if x else 5, aim=(0, 0, 0.6), size_y=0.35); o.visible_glossy = True
    C.view_layer.update()
    lib = K.lib
    w = int(os.environ.get("RES", 1280))
    lib.setup(w, w * 9 // 16, int(os.environ.get("SAMPLES", 32)), 100, 0.4)
    out = K.ROOT / "build/things/halden/look"
    out.mkdir(parents=True, exist_ok=True)
    if os.environ.get("POSE"):                                   # door open, wipers across, needles and wheel turned
        turn = {"door.fl": (HINGE, (0, 0, 1), -62), "steering": (STEER["pivot"], STEER["axis"], 40), **{"wiper." + k: (v["pivot"], v["axis"], v["degrees"] * float(os.environ["POSE"])) for k, v in WIPE.items()},
                **{"needle." + k: (v["pivot"], v["axis"], v["degrees"] * 0.5) for k, v in NEEDLES.items()}}
        for o in C.scene.objects:
            if o.get("node") in turn:
                c, ax, deg = turn[o["node"]]
                o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, Vector(ax)) @ Matrix.Translation(-Vector(c)) @ o.matrix_world
    for n in names:
        eye, aim, lens = VIEWS[n]
        lib.camera(eye, aim, lens, 22, level=False)
        C.scene.camera.data.clip_start = 0.02
        lib.develop(str(out / (n + ".png")), 0.02, 0.004, 0.1)


tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in C.scene.objects if o.type == "MESH")
print("BODY", tris, flush=True)
for o in C.scene.objects:
    if o.type == "MESH" and max((l.vertex_index for l in o.data.loops), default=0) >= len(o.data.vertices):
        print("LINE broken mesh", o.name, len(o.data.vertices), max((l.vertex_index for l in o.data.loops), default=-1), flush=True)
if os.environ.get("COUNT"):
    from collections import Counter
    c_ = Counter()
    deps_ = C.evaluated_depsgraph_get()
    for o in C.scene.objects:
        if o.type in ("MESH", "CURVE", "FONT"):
            m_ = o.evaluated_get(deps_).to_mesh()
            c_[("in " if o.get("inside") else "") + o.name.split(".")[0]] += sum(len(p.vertices) - 2 for p in m_.polygons)
    print("LINE total", sum(c_.values()), "inside", sum(v for k, v in c_.items() if k.startswith("in ")))
    print("LINE", c_.most_common(46), flush=True)
if os.environ.get("BUG"):
    C.view_layer.update()
    dg = C.evaluated_depsgraph_get()
    # BUG="view x,y x,y": what is under these spots of a 1400 wide look picture
    w_ = os.environ["BUG"].split()
    e_, t_, n_ = VIEWS[w_[0]]
    f_ = (Vector(t_) - Vector(e_)).normalized(); r_ = f_.cross(Vector((0, 0, 1))).normalized(); u_ = r_.cross(f_)
    for a_, d_ in [(e_, tuple(f_ + r_ * ((x - 700) / 1400 * 36 / n_) + u_ * ((393.5 - y) / 1400 * 36 / n_))) for x, y in (map(float, q.split(",")) for q in w_[1:])]:
        p_ = Vector(a_)
        for k in range(4):
            h_ = C.scene.ray_cast(dg, p_, Vector(d_).normalized())
            if not h_[0]:
                break
            print("LINE", a_, h_[4].name, [round(v, 3) for v in h_[1]]); p_ = h_[1] + Vector(d_).normalized() * 0.0005
if os.environ.get("LEAK"):                                       # what of the outside can be seen from the seats, other than through glass
    from collections import defaultdict
    C.view_layer.update(); dg = C.evaluated_depsgraph_get(); got = defaultdict(list); hits = 0
    for e_ in (EYE, (0.30, 0.10, 1.10), (-0.36, 0.15, 1.2), (0.42, 0.05, 1.25), (0.2, 0.05, 1.0)):
        for i in range(60000):
            z_ = 1 - 2 * (i + 0.5) / 60000; t_ = i * 2.399963; s_ = math.sqrt(1 - z_ * z_); d_ = Vector((s_ * math.cos(t_), s_ * math.sin(t_), z_))
            h_ = C.scene.ray_cast(dg, Vector(e_), d_)
            if h_[0] and not h_[4].get("inside"):
                m_ = h_[4].material_slots[0].name
                if m_ != "Car glass": got[h_[4].name.split(".")[0]].append(tuple(round(v, 2) for v in h_[1]))
            elif not h_[0]: got["NOTHING"].append(tuple(round(v, 2) for v in d_))
    for k, v in sorted(got.items(), key=lambda q: -len(q[1])): print("LEAK", len(v), k, v[:: max(1, len(v) // 6)][:6], flush=True)
if os.environ.get("LOOK"):
    look(os.environ["LOOK"].split(","))
    sys.stdout.flush()
    os._exit(0)
finish()
