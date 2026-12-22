"""What the fish quay and the mole share: sea walls, boats, lamps by the water, tackle. Used by market.py and mole.py only.

Everything is gathered in a Kit, a facade Soup that also takes "chip:red" (a colour from the shop sheet) as a material."""
import itertools
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import city as CT
import facade as F
import shops
import street as S
from city import *  # noqa: F401,F403
from kit import MATS, C, glow, kelvin, light, mat, put

F.BOOK.update({
    "Sea wall": lambda n: mat(n, "sandstone_blocks_05", 3.1, (0.066, 0.063, 0.057), (0.12, 0.75), normal=1.7, coat=0.35, dirt=0.5, stain=0.55, stain_scale=0.35),
    "Sea weed": lambda n: mat(n, "concrete_moss", 1.4, (0.0105, 0.0150, 0.0070), (0.05, 0.6), normal=2.0, coat=0.6, dirt=0.3, stain=0.6, stain_scale=1.4),
    "Sea rock": lambda n: mat(n, "concrete_wall_007", 1.9, (0.050, 0.049, 0.047), (0.10, 0.8), normal=2.2, coat=0.45, dirt=0.6, wear=0.25, stain=0.6, stain_scale=0.7),
    "Tarred boards": lambda n: mat(n, "weathered_planks", 2.2, (0.020, 0.0175, 0.0155), (0.2, 0.75), normal=1.5, coat=0.35, dirt=0.4, wear=0.35, stain=0.5, stain_scale=0.8),
    "Hull steel": lambda n: mat(n, "green_metal_rust", 3.3, (0.030, 0.058, 0.092), (0.15, 0.6), metal=0.1, normal=0.9, coat=0.4, dirt=0.45, wear=0.2, stain=0.5, stain_scale=0.7),
    "Hull green": lambda n: mat(n, "green_metal_rust", 2.8, (0.026, 0.075, 0.042), (0.15, 0.6), metal=0.1, normal=0.9, coat=0.4, dirt=0.4, wear=0.2, stain=0.5, stain_scale=0.6),
    "Net": lambda n: mat(n, "hessian_230", 0.42, (0.020, 0.075, 0.058), 0.9, normal=1.6, dirt=0.75, stain=0.5, stain_scale=2.5),
    "Rope": lambda n: mat(n, "hessian_230", 0.16, (0.190, 0.140, 0.080), 0.9, normal=1.0, dirt=0.6, stain=0.4, stain_scale=3.0),
    "Lighthouse white": lambda n: mat(n, "painted_plaster_wall", 2.6, (0.470, 0.455, 0.420), (0.25, 0.8), normal=1.1, coat=0.2, dirt=0.5, wear=0.05, stain=0.45, stain_scale=0.45),
    "Lighthouse red": lambda n: mat(n, "painted_plaster_wall", 2.6, (0.230, 0.026, 0.018), (0.25, 0.75), normal=1.1, coat=0.25, dirt=0.5, wear=0.08, stain=0.45, stain_scale=0.45),
})
F._WASHED.update({"Lighthouse white", "Lighthouse red", "Hull steel", "Hull green"})


for k_, full_ in shops.NAMES.items():                       # the other kits' materials, made when first named
    if not k_.startswith("neon."):
        F.BOOK.setdefault(full_, lambda n, k=k_: shops.M(k))
F.BOOK.update({n: (lambda q, k=k: S.M(k)) for n, k in {"Street rubber": "rubber", "Street cold tube": "cold", "Street steel": "zinc", "Street sheeting": "cloth"}.items()})


def use_(*names):
    pass


class Kit(F.Soup):
    def add(s, m, v, f, off=None, turn=0, uv=None):
        if m.startswith(("chip:", "lit:")):
            lit = m[0] == "l"
            c = shops.BOOK["lit" if lit else "paint"]["chip." + m.split(":")[1]]
            m = "Shop art lit" if lit else "Shop art"
            shops.M("lit" if lit else "art")
            v = np.asarray(v, np.float64).reshape(-1, 3); f = np.asarray(f, np.int64).reshape(-1, 4)
            if not len(f):
                return
            tri = f[:, 3] < 0
            a, b, d, e = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]], v[np.where(tri, f[:, 0], f[:, 3])]
            pr = F._PAIR[np.abs(np.cross(d - a, e - b)).argmax(1)]
            lo, size = v.min(0), np.maximum(np.ptp(v, axis=0), 1e-6)
            p = (v[np.where(f < 0, 0, f)] - lo) / size
            q = np.take_along_axis(p, np.repeat(pr[:, None, :], 4, 1), 2) * 0.94 + 0.03
            uv = np.stack([c[0] + (c[2] - c[0]) * q[..., 0], c[1] + (c[3] - c[1]) * q[..., 1]], 2)
        super().add(m, v, f, off, turn, uv)

    def ico(s, m, x, y, z, r, tall=1.0, rings=5, sides=8, **k):
        s.lathe(m, x, y, [(max(1e-4, r * math.sin(a)), z - r * tall * math.cos(a)) for a in np.linspace(0, math.pi, rings)], sides, **k)

    def ring3(s, m, c, r, t, axis="y", n=14, k=6, **kw):
        """A tyre, a lifebuoy, a coil: a round tube bent round `axis`."""
        x, y, z = c
        p = dict(y=lambda q: (x + r * math.cos(q), y, z + r * math.sin(q)), x=lambda q: (x, y + r * math.cos(q), z + r * math.sin(q)), z=lambda q: (x + r * math.cos(q), y + r * math.sin(q), z))[axis]
        s.tube(m, [p(q) for q in np.arange(n) * 2 * math.pi / n], t, k, closed=True, **kw)

    def rope(s, a, b, sag=0.3, r=0.022, n=9, m="Rope", sides=5):
        a, b = np.array(a, float), np.array(b, float)
        s.tube(m, [a + (b - a) * t - np.array((0, 0, sag * 4 * t * (1 - t))) for t in np.linspace(0, 1, n)], r, sides)

    def heap(s, m, x, y, z, rx, ry, h, seed=0, n=12, k=5, lump=0.22):
        """Something soft in a pile: a net, sacking, sand, ice."""
        g = np.random.default_rng(seed)
        v, f = [(x, y, z + h * (0.9 + 0.2 * g.random()))], []
        for j in range(1, k + 1):
            t = j / k
            for i in range(n):
                a = 2 * math.pi * (i + 0.5 * (j % 2)) / n
                q = t ** 0.8 * (1 + lump * (g.random() - 0.5) * (1.6 if j < k else 1.0))
                v.append((x + rx * q * math.cos(a), y + ry * q * math.sin(a), z + (h * (1 - t ** 1.9) * (1 + lump * 1.4 * (g.random() - 0.5)) if j < k else -0.01)))
        for i in range(n):
            f.append((0, 1 + i, 1 + (i + 1) % n, -1))
        for j in range(k - 1):
            for i in range(n):
                a, b = 1 + j * n + i, 1 + j * n + (i + 1) % n
                f.append((a, a + n, b + n, b))
        s.add(m, v, f)


SEA = -1.7                                                # PLAN["waterz"] is the reservoir on the hill, not this
_stamps = {}


def number_(t):
    return sum((i + 1) * ord(c) for i, c in enumerate(t)) % 9973


def stamp(key, build, x, y, z=0.0, yaw=0.0, scale=1.0, roll=None):
    """A repeated piece: built once as a Kit at the origin, then the same meshes again."""
    if key not in _stamps:
        s = Kit(number_(key)); build(s)
        out = s.flush(key)
        _stamps[key] = [(o.data, o.get("reach")) for o in out]
        for o in out:
            bpy.data.objects.remove(o)
    m = Matrix.Translation((x, y, z)) @ (Matrix.Rotation(math.radians(yaw), 4, "Z") if roll is None else roll) @ Matrix.Scale(scale, 4)
    r = []
    for d, reach in _stamps[key]:
        o = put(d, "Stamp " + key); o.matrix_world = m; o["own"] = True
        if reach:
            o["reach"] = float(reach)
        r.append(o)
    return r


# ---------------------------------------------------------------- lines on the map
def fillet(p, cut=6.0, n=7):
    """Round the corners of an open line."""
    p = [Vector(q) for q in p]; out = [p[0]]
    for a, q, b in zip(p, p[1:], p[2:]):
        c = min(cut, (q - a).length * 0.45, (b - q).length * 0.45)
        u, w = q + (a - q).normalized() * c, q + (b - q).normalized() * c
        out += [u * (1 - t) ** 2 + q * 2 * t * (1 - t) + w * t * t for t in np.linspace(0, 1, n)]
    return [tuple(q) for q in out + [p[-1]]]


class Line:
    """A line on the ground walked by distance. The outside is to the right."""
    def __init__(l, p):
        l.p = [Vector(q[:2]) for q in p]; l.run = [0.0]
        for a, b in zip(l.p, l.p[1:]):
            l.run.append(l.run[-1] + (b - a).length)
        l.length = l.run[-1]

    def at(l, t, out=0.0):
        """x, y, yaw: the -Y of a piece turned by yaw looks out to the right of the walk."""
        t = min(max(t, 0), l.length)
        i = max(0, min(len(l.p) - 2, int(np.searchsorted(l.run, t, "right")) - 1))
        a, b = l.p[i], l.p[i + 1]; d = (b - a).normalized(); q = a + d * (t - l.run[i])
        return q.x + d.y * out, q.y - d.x * out, math.degrees(math.atan2(d.y, d.x))

    def cut(l, t0, t1, step=3.0, out=0.0):
        """Points from t0 to t1 with every bend kept, moved out along the mean of both sides of a bend."""
        ts = [t0] + [r for r in l.run if t0 + 0.05 < r < t1 - 0.05] + [t1]
        full = []
        for a, b in zip(ts, ts[1:]):
            n = max(1, math.ceil((b - a) / step)); full += [a + (b - a) * i / n for i in range(n)]
        full.append(t1)
        r = []
        for q in full:
            _, _, h0 = l.at(max(0, q - 0.02)); _, _, h1 = l.at(min(l.length, q + 0.02))
            a = math.radians(h0 + ((h1 - h0 + 180) % 360 - 180) / 2)
            x, y, _ = l.at(q)
            r.append((x + math.sin(a) * out, y - math.cos(a) * out))
        return r

    def near(l, x, y):
        """How far along the line passes nearest to a point."""
        best = (1e9, 0)
        for i, (a, b) in enumerate(zip(l.p, l.p[1:])):
            d = b - a; k = max(0, min(1, (Vector((x, y)) - a).dot(d) / d.length_squared)); q = a + d * k
            best = min(best, ((q - Vector((x, y))).length, l.run[i] + d.length * k))
        return best[1]


# ---------------------------------------------------------------- walls in the water
def sea_wall(s, path, top=G, foot=-3.2, batter=0.30, weed=-0.92, cope=0.42, high=0.26, stone=1.25):
    """A quay face in wet blocks along a plan (sea to the right), weed up to the tide mark, and coping stones laid one by one."""
    zc = top - high if cope else top
    b = lambda z: batter * (zc - z) / (zc - foot)
    s.sweep("Sea wall", path, [(b(foot), foot), (b(-1.2), -1.2), (0.0, zc)], caps=False)
    l = Line(path)
    n = max(2, int(l.length / 0.42)); r = s.rng
    ts = sorted({round(l.length * i / n, 3) for i in range(n + 1)} | {round(q, 3) for q in l.run})
    out = lambda t, e: l.cut(max(0, t - 1e-3), min(l.length, t + 1e-3), 9, e)[0]
    v, f = [], []
    for i, t in enumerate(ts):
        up = weed + 0.10 * math.sin(t * 0.9) + r.uniform(-0.10, 0.12)
        for z in (foot, up - 0.16, up):
            x, y = out(t, b(z) + (0.045 if z < up else 0.004))
            v.append((x, y, z))
        if i:
            k = 3 * i
            f += [(k - 3, k, k + 1, k - 2), (k - 2, k + 1, k + 2, k - 1)]
    s.add("Sea weed", v, f)
    if cope:
        coping(s, l, top, cope, high, stone)
    return l


def coping(s, l, top, wide, high, stone=1.25, out=0.05, m="Granite", t0=0.0, t1=None):
    """Stones along a line, each its own length, a hair up or down from the last, with worn front edges. They reach `wide` back from it."""
    r = s.rng; t = t0; t1 = l.length if t1 is None else t1
    while t < t1 - 0.05:
        n = min(stone * r.uniform(0.8, 1.2), t1 - t)
        if t1 - t - n < 0.4:
            n = t1 - t
        x0, y0, _ = l.at(t + 0.006); x1, y1, _ = l.at(t + n - 0.006)
        d = math.degrees(math.atan2(y1 - y0, x1 - x0)); L = math.hypot(x1 - x0, y1 - y0)
        dz, e, c = r.uniform(-0.006, 0.006), out + r.uniform(-0.008, 0.010), 0.03
        with s.turn(x0, y0, 0, d):
            p = [(-e, top - high), (-e, top - c * 1.4 + dz), (-e + c, top + dz), (wide - c * 0.5, top + dz), (wide, top - c * 0.5 + dz), (wide, top - high)]
            s.prism(m, p, 0, L, axis="x", ends=2)
        t += n


def ladder(s, h=3.1, w=0.42):
    """An iron ladder down a quay face standing at y 0, its top at z 0."""
    for x in (-w / 2, w / 2):
        s.tube("Ironwork", [(x, 0.10, 0.05), (x, -0.10, 0.05), (x, -0.16, -0.10), (x, -0.16 - 0.09 * h, -h)], 0.022, 6)
    for i in range(int(h / 0.29)):
        z = -0.22 - i * 0.29; y = -0.16 + 0.09 * z
        s.tube("Ironwork", [(-w / 2, y, z), (w / 2, y, z)], 0.014, 5)


def tyre(s, x, y, z, r=0.36, hang=0.9):
    """A fender against a wall at y + 0.1, on two chains."""
    with s.near(90):
        s.ring3("Street rubber", (x, y, z), r, 0.105, "y", 14, 6)
    with s.near(45):
        for q in (-0.10, 0.10):
            s.tube("Ironwork", [(x + q, y, z + r), (x + q * 1.4, y + 0.06, z + r + hang)], 0.011, 4)


def bollard(s, wound=True):
    """A cast mooring bollard for ships, waisted under a heavy head, polished by rope."""
    s.lathe("Ironwork", 0, 0, [(0.30, 0), (0.30, 0.035), (0.21, 0.06), (0.165, 0.14), (0.150, 0.26), (0.165, 0.37), (0.225, 0.43), (0.245, 0.49), (0.215, 0.545), (0.10, 0.575), (0.001, 0.58)], 14)
    with s.near(30):
        for i in range(6):
            a = i * math.pi / 3
            s.lathe("Ironwork", 0.255 * math.cos(a), 0.255 * math.sin(a), [(0.024, 0.034), (0.024, 0.052), (0.001, 0.056)], 6)
    if wound:
        with s.near(70):
            for i in range(3):
                s.ring3("Rope", (0, 0, 0.17 + i * 0.055), 0.178, 0.026, "z", 14, 5)


def flood(s, x, y, z, yaw=0, lit=True):
    """A floodlight in a cowl, looking along -Y and down."""
    with s.turn(x, y, z, yaw):
        s.box("Ironwork", -0.10, 0.10, -0.10, 0.10, -0.02, 0.14)
        s.prism("Ironwork", [(-0.10, 0.10), (-0.26, -0.08), (-0.20, -0.14), (0.06, -0.02)], -0.17, 0.17, axis="x", ends=2)
        s.quad("Street cold tube" if lit else "Paint dark", (-0.14, -0.262, -0.085), (-0.14, -0.205, -0.146), (0.14, -0.205, -0.146), (0.14, -0.262, -0.085))


# ---------------------------------------------------------------- things that lie about on a quay
def fish_box(s, x, y, z, yaw, c, ice=False, w=0.80, d=0.46, h=0.24, inside=True):
    """A plastic fish box: open, ribbed, stacking. Origin under its middle."""
    m = "chip:" + c
    with s.turn(x, y, z, yaw):
        a, b, t = w / 2, d / 2, 0.022
        v = [(-a + 0.03, -b + 0.03, 0), (a - 0.03, -b + 0.03, 0), (a - 0.03, b - 0.03, 0), (-a + 0.03, b - 0.03, 0), (-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)]
        f = [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
        if inside:
            q = 0.17 if ice else 0.03
            v += [(-a + t, -b + t, h), (a - t, -b + t, h), (a - t, b - t, h), (-a + t, b - t, h), (-a + 0.05, -b + 0.05, q), (a - 0.05, -b + 0.05, q), (a - 0.05, b - 0.05, q), (-a + 0.05, b - 0.05, q)]
            f += [(i + 4, (i + 1) % 4 + 4, (i + 1) % 4 + 8, i + 8) for i in range(4)] + [(i + 8, (i + 1) % 4 + 8, (i + 1) % 4 + 12, i + 12) for i in range(4)] + [(12, 13, 14, 15)]
        s.add(m, v, f)
        with s.near(35):                                       # rim, hand holes, ribs
            for e in (-1, 1):
                s.box(m, -a - 0.012, a + 0.012, *sorted((e * (b - 0.004), e * (b + 0.012))), h - 0.045, h + 0.004)
                s.box(m, *sorted((e * (a - 0.004), e * (a + 0.012))), -b, b, h - 0.045, h + 0.004)
                s.box("Paint dark", *sorted((e * (a - 0.02), e * (a + 0.001))), -0.07, 0.07, h - 0.10, h - 0.06)
                for q in (-0.24, 0, 0.24):
                    s.box(m, q - 0.012, q + 0.012, *sorted((e * (b - 0.022), e * (b - 0.002))), 0.02, h - 0.05, "tb")
        if ice:
            s.heap("chip:white", 0, 0, 0.14, a - 0.05, b - 0.04, 0.10, int(x * 91 + y * 7) % 999, 9, 3, 0.5)


def fish_stack(s, x, y, n, c, yaw=0.0, seed=0, ice=False, z=0.0):
    r = random.Random(seed * 7 + n)
    for i in range(n):
        fish_box(s, x + r.uniform(-0.015, 0.015), y + r.uniform(-0.015, 0.015), z + i * 0.225, yaw + r.uniform(-1.6, 1.6), c if r.random() < 0.88 else r.choice(("navy", "red", "grey", "yellow", "teal")), ice and i == n - 1, inside=i == n - 1)


NETTING = []                                               # [(material, uv box)]: a block with a net on its sheet puts it here


def pot(s, x, y, z, yaw=0.0, L=0.72):
    """A lobster pot: a flat base, three hoops, netting."""
    with s.turn(x, y, z, yaw):
        s.box("Old timber", -L / 2, L / 2, -0.23, 0.23, 0, 0.03)
        a_ = [(0.22 * math.cos(a), 0.03 + 0.34 * math.sin(a)) for a in np.linspace(0, math.pi, 7)]
        v = [(q, a, b) for q in (-L / 2 + 0.03, L / 2 - 0.03) for a, b in a_]
        f = [(i, i + 7, i + 8, i + 1)[::-1] for i in range(6)]
        if NETTING:                                            # real meshes: you see the hoops through them
            m, (u0, v0, u1, v1) = NETTING[0]; k = (u1 - u0) * 0.22; h_ = (v1 - v0) * 0.10
            s.add(m, v, f, uv=[[(u0 + 0.05 + k, v0 + 0.05 + (i + 1) * h_), (u0 + 0.05 + k, v0 + 0.05 + (i + 2) * h_), (u0 + 0.05, v0 + 0.05 + (i + 2) * h_), (u0 + 0.05, v0 + 0.05 + (i + 1) * h_)] for i in range(6)])
            for e in (0, 7):
                q = [(e, e + i, e + i + 1, -1) for i in range(1, 6)]; uvq = lambda j: (u0 + 0.3 + v[j][1] * 0.35, v0 + 0.06 + v[j][2] * 0.55)
                s.add(m, v, q, uv=[[uvq(a), uvq(b), uvq(c), uvq(a)] for a, b, c, _ in q])
        else:
            s.add("Net", v, f); s.prism("Net", a_, -L / 2 + 0.028, L / 2 - 0.028, axis="x", sides=False, ends=2)
        with s.near(40):
            for q in (-L / 2 + 0.02, 0, L / 2 - 0.02):
                s.tube("Rope", [(q, a * 1.03, b * 1.02) for a, b in a_], 0.014, 5)
            for a, b in (a_[1], a_[3], a_[5]):
                s.tube("Rope", [(-L / 2, a * 1.03, b * 1.02), (L / 2, a * 1.03, b * 1.02)], 0.009, 4)


def buoy(s, x, y, z, r=0.17, c="orange"):
    s.lathe("chip:" + c, x, y, [(0.001, z), (r * 0.55, z + r * 0.12), (r * 0.95, z + r * 0.6), (r, z + r), (r * 0.8, z + r * 1.6), (r * 0.25, z + r * 2.1), (r * 0.22, z + r * 2.35), (0.001, z + r * 2.4)], 10)


def coil(s, x, y, z, r=0.32, n=4, m="Rope", t=0.022):
    for i in range(n):
        s.ring3(m, (x + s.rng.uniform(-0.02, 0.02), y + s.rng.uniform(-0.02, 0.02), z + t + i * t * 1.7), r * (1 - 0.06 * i), t, "z", 14, 5)


def lifebuoy(s, z=1.25):
    """On its board, on a post, facing -Y."""
    s.box("Street steel", -0.035, 0.035, 0.025, 0.09, 0, z + 0.62)
    s.box("chip:yellow", -0.42, 0.42, -0.012, 0.022, z - 0.42, z + 0.46)
    for k in range(4):                                         # red and white by turns
        for m, a0, a1 in (("chip:red", 0.0, 0.055), ("chip:white", 0.055, 0.25)):
            a = np.linspace((k / 4 + a0) * 2 * math.pi, (k / 4 + a1) * 2 * math.pi, 3 if m == "chip:red" else 5)
            s.tube(m, [(0.285 * math.cos(q), -0.080, z + 0.285 * math.sin(q)) for q in a], 0.062, 7)
    with s.near(30):
        s.tube("Rope", [(0.355 * math.cos(q) * (1.03 if i % 4 else 0.94), -0.105, z + 0.355 * math.sin(q) * (1.03 if i % 4 else 0.94)) for i, q in enumerate(np.linspace(0, 2 * math.pi, 17))], 0.009, 4)


def rock(seed, r=1.0):
    """A quarried boulder: the hull of a few points, so every face is flat and every edge broken."""
    g = np.random.default_rng(seed)
    p = g.normal(size=(15, 3)); p /= np.linalg.norm(p, axis=1, keepdims=True); p *= g.uniform(0.82, 1.08, (15, 1)) * r; p *= (1.15, 0.9, 0.72)
    bm = bmesh.new()
    for q in p:
        bm.verts.new(q)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.30, verts=bm.verts, edges=bm.edges)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.045 * r, segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    v = [tuple(q.co) for q in bm.verts]; f = [(*[a.index for a in q.verts], -1) for q in bm.faces]
    bm.free()
    return v, f


def _far(s, k):
    with s.near(170):
        s.add("Sea rock", *rock(40 + k))


def boulder(k, x, y, z, r, rng):
    e = Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, "X") @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 4, "Y")
    return stamp(f"Boulder {k}", lambda s: _far(s, k), x, y, z, 0, r, e)


def _block_mesh(c=0.07, h=0.5):
    """A cube with chamfered edges and corners: 44 triangles."""
    v, f, idx = [], [], {}
    for ax in range(3):
        for sg in itertools.product((-1, 1), repeat=3):
            idx[(ax, sg)] = len(v); v.append([sg[i] * (h if i == ax else h - c) for i in range(3)])

    def face(k):
        p = [np.array(v[i]) for i in k]
        k = list(k) if np.cross(p[1] - p[0], p[2] - p[0]) @ sum(p) > 0 else list(k)[::-1]
        f.append(tuple(k) + ((-1,) if len(k) == 3 else ()))
    for ax in range(3):
        p, q = [i for i in range(3) if i != ax]

        def sg(a, b, c_):
            t = [0, 0, 0]; t[ax], t[p], t[q] = a, b, c_; return tuple(t)
        for e in (-1, 1):
            face([idx[(ax, sg(e, a, b))] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for a in (-1, 1):
            for b in (-1, 1):
                face([idx[(p, sg(-1, a, b))], idx[(p, sg(1, a, b))], idx[(q, sg(1, a, b))], idx[(q, sg(-1, a, b))]])
    for sg_ in itertools.product((-1, 1), repeat=3):
        face([idx[(i, sg_)] for i in range(3)])
    return v, f


def armour(x, y, z, a, rng, lean=0.5):
    """A cast concrete armour block, its corners knocked off, with the slots it was lifted by."""
    def build(s):
        s.add("Sea rock", *_block_mesh())
        for e in (-1, 1):
            s.box("Paint dark", -0.05, 0.05, -0.2, 0.2, *sorted((e * 0.502, e * 0.49)))
    e = Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.uniform(-lean, lean), 4, "X") @ Matrix.Rotation(rng.uniform(-lean, lean), 4, "Y")
    return stamp("Armour block", build, x, y, z, 0, a, e)


# ---------------------------------------------------------------- boats: bow toward +x, the waterline at z 0, port side +y
class Hull:
    def __init__(h, L, B, free, bow, stern=0.72, rake=1.1, bulwark=0.72, full=2.4):
        h.L, h.B, h.free, h.bow, h.stern, h.rake, h.bulwark, h.full = L, B, free, bow, stern, rake, bulwark, full

    def top(h, t):
        return h.free + (h.bow - h.free) * max(0, (t - 0.25) / 0.75) ** 2 + 0.16 * (1 - t) ** 3

    def half(h, t):
        if t < 0.5:
            return h.B / 2 * (h.stern + (1 - h.stern) * math.sin(math.pi * t))
        return max(0.03, h.B / 2 * max(0, 1 - ((t - 0.5) / 0.5) ** h.full) ** 0.8)

    def at(h, t, z, side=1, out=0.0):
        """A point of the skin: t along, z high."""
        top = h.top(t); q = max(0.0, 1 - z / top)
        flare = 0.07 + 0.52 * max(0, (t - 0.45) / 0.55) ** 2
        w = h.half(t) * (1 - flare * min(q, 1.5) ** 1.15) + out
        x = -h.L / 2 + t * h.L - h.rake * q * max(0, (t - 0.72) / 0.28) ** 1.5 + 0.22 * q * (1 - t) ** 4
        return x, side * max(w, 0.02), z

    def deck(h, t):
        return h.top(t) - h.bulwark


def build_hull(s, h, skin, n=15, planks=False, boot="Paint colour"):
    T = [i / (n - 1) for i in range(n)]
    way = lambda f, side: f if side < 0 else [q[::-1] for q in f]
    for side in (1, -1):
        for m, rows in ((skin, (lambda t: 0.26, lambda t: h.top(t) * 0.55, lambda t: h.top(t))), (boot, (lambda t: -0.55, lambda t: 0.0, lambda t: 0.26))):
            v = [h.at(t, z(t), side) for t in T for z in rows]
            k = len(rows)
            s.add(m, v, way([(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n - 1) for j in range(k - 1)], side), turn=1 if planks and m == skin else 0)
        v = [h.at(t, z(t), side, -0.09) for t in T for z in (h.deck, h.top)]                             # inside of the bulwark
        s.add("Paint cream", v, way([(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], side))
        v, f = [], []                                                                                    # cap rail
        for t in T:
            a, b = h.at(t, h.top(t), side, 0.05), h.at(t, h.top(t), side, -0.14)
            v += [(a[0], a[1], a[2] - 0.01), (a[0], a[1], a[2] + 0.055), (b[0], b[1], b[2] + 0.055), (b[0], b[1], b[2] - 0.01)]
        for i in range(n - 1):
            for j in range(3):
                f.append((4 * i + j, 4 * i + 4 + j, 4 * i + 5 + j, 4 * i + 1 + j))
        s.add("Old timber", v, way(f, side), turn=1)
        for z_ in (lambda t: h.top(t) - 0.20, lambda t: 0.30 + 0.36 * h.top(t)):
            s.tube("Ironwork", [h.at(t, z_(t), side, 0.02) for t in T], 0.048, 5)
        with s.near(60):                                                                                 # frames up the inside, scuppers
            for i in range(1, 2 * n - 4):
                t = i / (2 * n - 2); a, b = h.at(t, h.deck(t), side, -0.10), h.at(t, h.top(t), side, -0.10)
                s.box("Paint cream", a[0] - 0.03, a[0] + 0.03, *sorted((a[1], b[1] - side * 0.09)), a[2], b[2] - 0.01, "tb")
                if i % 3 == 1:
                    c = h.at(t, h.deck(t) + 0.05, side, 0.004)
                    s.box("Paint dark", c[0] - 0.12, c[0] + 0.12, *sorted((c[1], c[1] - side * 0.03)), c[2] - 0.03, c[2] + 0.04)
    for a, b, m in ((-0.55, 0.26, boot), (0.26, h.top(0), skin)):                              # transom
        s.quad(m, h.at(0, a, 1), h.at(0, a, -1), h.at(0, b, -1), h.at(0, b, 1), turn=1 if planks and m == skin else 0)
    p = [h.at(0, h.deck(0), -1, -0.09), h.at(0, h.deck(0), 1, -0.09), h.at(0, h.top(0), 1, -0.09), h.at(0, h.top(0), -1, -0.09)]
    s.quad("Paint cream", *[(x + 0.08, y, z) for x, y, z in p])
    a = h.at(0, h.top(0), 1)
    s.box("Old timber", a[0] - 0.05, a[0] + 0.14, -a[1] - 0.04, a[1] + 0.04, a[2] - 0.01, a[2] + 0.056)
    v = [h.at(t, h.deck(t), side, -0.085) for t in T for side in (-1, 1)]
    s.add("Old timber", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)], turn=1)
    a, b = h.at(1, h.top(1)), h.at(1, 0.0)                                                               # the stem
    s.tube("Ironwork", [(a[0] + 0.02, 0, a[2] + 0.22), (a[0] + 0.02, 0, a[2] - 0.1), (0.5 * (a[0] + b[0]), 0, 0.5 * a[2]), (b[0], 0, -0.3)], 0.07, 6, caps=True)


def house(s, x0, x1, w, z, h, wins=3, lit=False, m="Paint cream", roof="chip:grey", side_wins=2):
    """A wheelhouse standing on z, its front to +x."""
    cx, deep = (x0 + x1) / 2, x1 - x0
    for yaw, half, out, n in ((90, w / 2, deep / 2, wins), (-90, w / 2, deep / 2, 1), (0, deep / 2, w / 2, side_wins), (180, deep / 2, w / 2, side_wins)):
        a = math.radians(yaw)
        with s.turn(cx + math.sin(a) * out, -math.cos(a) * out, z, yaw):
            aft = yaw == -90
            q = (2 * half - 0.16) / n
            holes = [(-0.30, 0.30, 0.12, h * 0.86)] if aft else [(-half + 0.08 + i * q + 0.05, -half + 0.08 + (i + 1) * q - 0.05, h * 0.50, h * 0.88) for i in range(n)]
            s.wall(m, -half, half, 0, h, holes)
            for a0, a1, b0, b1 in holes:
                o = F._outline(a0, a1, b0, b1)
                s.reveal(m, o, 0, 0.06)
                if aft:
                    s.quad("Paint colour", (a0, 0.05, b0), (a1, 0.05, b0), (a1, 0.05, b1), (a0, 0.05, b1))
                    s.quad("Paint dark", (a0 + 0.14, 0.045, h * 0.52), (a1 - 0.14, 0.045, h * 0.52), (a1 - 0.14, 0.045, h * 0.76), (a0 + 0.14, 0.045, h * 0.76))
                    continue
                s.pane((a0 + a1) / 2, 0.075, b0, a1 - a0, b1 - b0, "stair", 0.9 if lit else 0.0, room_w=1.6, sill=0.5)
                s.quad("Window glass", (a0, 0.03, b0), (a1, 0.03, b0), (a1, 0.03, b1), (a0, 0.03, b1))
                with s.near(60):
                    s.ring("Paint dark", [(p - (0.035 if p == a0 else -0.035), r - (0.035 if r == b0 else -0.035)) for p, r in o], F._inset(o, 0.012), -0.016, 0.02, out=0.0)
            with s.near(50):
                s.block("Old timber", -half, half, -0.03, 0, h * 0.40, h * 0.45, 0.01)
    e = 0.16
    with s.near(60):                                                                                     # grab rails, a door knob, a cowl, an aerial box
        for q in (-1, 1):
            y = q * (w / 2 + 0.055)
            s.tube("Shop art" if False else "Street steel", [(x0 + 0.15, q * w / 2, z + h * 0.30), (x0 + 0.15, y, z + h * 0.32), (x1 - 0.15, y, z + h * 0.32), (x1 - 0.15, q * w / 2, z + h * 0.30)], 0.014, 5)
        s.tube("Street steel", [(x0 - 0.05, -0.22, z + h * 0.46), (x0 - 0.05, -0.22, z + h * 0.54)], 0.012, 4)
        s.lathe("Paint cream", x0 + 0.28, w * 0.30, [(0.07, z + h + 0.09), (0.07, z + h + 0.34), (0.10, z + h + 0.40), (0.11, z + h + 0.52), (0.06, z + h + 0.57), (0.001, z + h + 0.58)], 10)
        s.box("Paint dark", x0 + 0.36, x0 + 0.395, w * 0.30 - 0.07, w * 0.30 + 0.07, z + h + 0.38, z + h + 0.52)
    s.box(roof, x0 - e, x1 + 0.30, -w / 2 - e, w / 2 + e, z + h, z + h + 0.09)
    s.box("Paint cream", x0 - e - 0.012, x1 + 0.312, -w / 2 - e - 0.012, w / 2 + e + 0.012, z + h + 0.015, z + h + 0.055)
    return z + h + 0.09


def winch(s, x, y, z, w=1.3, yaw=0.0):
    """A trawl winch: two drums of wire between iron cheeks, a gypsy at each end."""
    with s.turn(x, y, z, yaw):
        s.box("Ironwork", -w / 2, w / 2, -0.34, 0.34, 0, 0.09)
        for q in (-w / 2 + 0.05, 0.0, w / 2 - 0.05):
            s.prism("Hull green", [(-0.30, 0.09), (0.30, 0.09), (0.20, 0.62), (-0.20, 0.62)], q - 0.025, q + 0.025, axis="x", ends=2)
        bar = lambda m, a, b, r, n=12: s.tube(m, [(a, 0, 0.46), (b, 0, 0.46)], r, n, caps=True)
        bar("Ironwork", -w / 2 - 0.28, w / 2 + 0.28, 0.035, 6)
        for a, b in ((-w / 2 + 0.08, -0.05), (0.05, w / 2 - 0.08)):
            bar("Street steel", a, b, 0.20); bar("Ironwork", a, a + 0.03, 0.31, 14); bar("Ironwork", b - 0.03, b, 0.31, 14)
        for q in (-1, 1):
            bar("Ironwork", q * (w / 2 + 0.05), q * (w / 2 + 0.26), 0.10, 10)
        s.block("chip:grey", -0.22, 0.22, 0.30, 0.62, 0.09, 0.55, 0.03)


def trawler(s, h, skin, kind, lit_house=False, lamp=False, planks=False, seed=0, boot="Paint colour"):
    """kind: "side" wheelhouse aft, long foredeck, derrick mast; "stern" wheelhouse forward, gantry and net drum aft; "small" an open boat with a cuddy."""
    r = random.Random(seed); L = h.L
    build_hull(s, h, skin, 15 if L > 12 else 13, planks, boot)
    X = lambda t: -L / 2 + t * L
    D = h.deck
    wires = []
    if kind == "side":
        x0, x1, w = X(0.13), X(0.36), h.B * 0.56
        z = D(0.2)
        s.box("Paint cream", x0 - 0.5, x1 + 0.35, -w / 2 - 0.25, w / 2 + 0.25, z - 0.12, z + 1.0)           # the casing under it
        s.box("Old timber", x0 - 0.55, x1 + 0.42, -w / 2 - 0.32, w / 2 + 0.32, z + 1.0, z + 1.06)
        with s.near(70):                                                                               # portholes, a locker, a rail round the casing
            for q in (-1, 1):
                for i in range(4):
                    c = (x0 + 0.2 + i * (x1 - x0) / 3.6, q * (w / 2 + 0.255), z + 0.52)
                    s.tube("Paint dark", [(c[0], c[1] - q * 0.02, c[2]), (c[0], c[1] + q * 0.004, c[2])], 0.13, 12, caps=True); s.ring3("Street steel", c, 0.145, 0.022, "y", 14, 4)
                for i in range(5):
                    x = x0 - 0.45 + i * (x1 - x0 + 0.75) / 4; s.tube("Street steel", [(x, q * (w / 2 + 0.26), z + 1.06), (x, q * (w / 2 + 0.26), z + 1.92)], 0.016, 5)
                s.tube("Street steel", [(x0 - 0.45, q * (w / 2 + 0.26), z + 1.92), (x1 + 0.30, q * (w / 2 + 0.26), z + 1.92)], 0.018, 5); s.tube("Street steel", [(x0 - 0.45, q * (w / 2 + 0.26), z + 1.50), (x1 + 0.30, q * (w / 2 + 0.26), z + 1.50)], 0.011, 4)
        s.tube("chip:white", [(x0 - 0.36, -0.55, z + 1.32), (x0 - 0.36, 0.55, z + 1.32)], 0.25, 12, caps=True)
        top = house(s, x0 + 0.5, x1, w * 0.92, z + 1.06, 2.05, 4, lit_house, side_wins=3)
        s.lathe("Paint colour", x0 + 0.02, 0, [(0.27, z + 1.06), (0.25, z + 2.95)], 14); s.lathe("Paint cream", x0 + 0.02, 0, [(0.262, z + 2.42), (0.258, z + 2.66)], 14); s.lathe("Paint dark", x0 + 0.02, 0, [(0.258, z + 2.93), (0.258, z + 3.22), (0.19, z + 3.24), (0.19, z + 2.8)], 14)
        fx, fz, mh = X(0.80), D(0.80), 6.4                                                              # foremast with its derrick
        s.tube("Old timber", [(fx, 0, fz), (fx - 0.12, 0, fz + mh)], 0.095, 8, caps=True)
        s.tube("Old timber", [(fx - 0.16, 0, fz + 1.1), (X(0.44), 0.35, fz + 4.2)], 0.06, 7, caps=True)
        mx, mz = x0 + 0.95, top
        s.tube("Paint cream", [(mx, 0, mz), (mx - 0.1, 0, mz + 3.0)], 0.055, 7, caps=True)
        head = (fx - 0.12, 0, fz + mh)
        wires += [(head, (X(1.0) - 0.1, 0, h.top(1) + 0.15)), ((fx - 0.12, 0, fz + mh - 0.1), (mx - 0.1, 0, mz + 2.9)), ((mx - 0.1, 0, mz + 2.8), (X(0.02), 0, h.top(0.02)))]
        for q in (-1, 1):
            for t in (0.72, 0.86):
                wires.append(((fx - 0.10, 0, fz + mh - 0.6), h.at(t, h.top(t), q, -0.05)))
        tip = (X(0.44), 0.35, fz + 4.2)
        wires += [(tip, (fx - 0.12, 0, fz + mh - 0.2)), (tip, (X(0.44), 0.35, fz + 1.4))]
        s.ico("Ironwork", X(0.44), 0.35, fz + 1.3, 0.09)
        winch(s, X(0.42), 0, D(0.42), 1.5, 90)
        s.box("Old timber", X(0.52), X(0.62), -0.75, 0.75, D(0.57) - 0.05, D(0.57) + 0.42); s.box("Street sheeting", X(0.52) - 0.04, X(0.62) + 0.04, -0.79, 0.79, D(0.57) + 0.34, D(0.57) + 0.47)
        for t in (0.46, 0.68):                                                                         # gallows for the trawl doors
            a, b = h.at(t, h.top(t), -1, -0.16), h.at(t + 0.06, h.top(t + 0.06), -1, -0.16); zz = max(a[2], b[2]); c = (a[0] + b[0]) / 2
            s.tube("Ironwork", [(a[0], a[1], D(t)), (a[0] + 0.05, a[1], zz + 1.1), (c, a[1], zz + 1.45), (b[0] - 0.05, b[1], zz + 1.1), (b[0], b[1], D(t + 0.06))], 0.06, 7)
            s.box("Old timber", a[0] + 0.08, b[0] - 0.08, a[1] + 0.08, a[1] + 0.15, h.top(t) - 0.4, h.top(t) + 0.75)
            s.tube("Ironwork", [(c, a[1], zz + 1.45), (c, a[1] + 0.11, h.top(t) + 0.75)], 0.012, 4)
        s.heap("Net", X(0.70), 0.35, D(0.70), 0.85, 0.6, 0.5, 3)
        lx, lz, ly = fx - 0.08, fz + 4.4, -90
    elif kind == "stern":
        x0, x1, w = X(0.52), X(0.74), h.B * 0.66
        z = D(0.6)
        s.box("Paint cream", x0 - 0.2, x1 + 0.7, -w / 2 - 0.1, w / 2 + 0.1, z - 0.3, z + 0.75)
        top = house(s, x0, x1, w * 0.94, z + 0.75, 2.1, 4, lit_house, roof="chip:navy", side_wins=2)
        gx, gz = X(0.07), D(0.05); yy = h.half(0.06) * 0.86                                             # the gantry over the stern
        for q in (-1, 1):
            y = q * yy
            s.tube("chip:mustard", [(gx, y, gz), (gx - 0.15, y * 0.94, gz + 3.5)], 0.095, 8); s.tube("chip:mustard", [(gx + 1.7, y, D(0.2)), (gx - 0.05, y * 0.96, gz + 2.7)], 0.06, 7)
            s.tube("Ironwork", [(gx - 0.12, y * 0.72, gz + 3.5), (gx - 0.12, y * 0.72, gz + 3.12)], 0.02, 5); s.ico("Ironwork", gx - 0.12, y * 0.72, gz + 3.02, 0.12)
            s.box("Ironwork", gx - 0.42, gx - 0.34, *sorted((y * 0.55, y * 0.95)), gz + 0.9, gz + 2.0)     # trawl doors, hung up
            s.tube("Ironwork", [(gx - 0.38, y * 0.75, gz + 2.0), (gx - 0.14, y * 0.75, gz + 3.05)], 0.014, 4)
        s.tube("chip:mustard", [(gx - 0.15, -yy * 0.98, gz + 3.5), (gx - 0.15, yy * 0.98, gz + 3.5)], 0.095, 8, caps=True)
        nx, nz = X(0.24), D(0.24)                                                                      # net drum
        for q in (-1, 1):
            s.tube("Ironwork", [(nx, q * 0.92, nz + 0.75), (nx, q * 0.97, nz + 0.75)], 0.62, 16, caps=True); s.prism("Ironwork", [(nx - 0.45, nz), (nx + 0.45, nz), (nx + 0.08, nz + 0.8), (nx - 0.08, nz + 0.8)], q * 1.02 - 0.03, q * 1.02 + 0.03, ends=2)
        s.tube("Net", [(nx, -0.9, nz + 0.75), (nx, -0.4, nz + 0.75), (nx, 0.1, nz + 0.75), (nx, 0.9, nz + 0.75)], 0.50, 12)
        s.heap("Net", X(0.14), 0.2, D(0.14), 0.7, 0.8, 0.35, 5)
        winch(s, X(0.40), 0, D(0.40), 1.2, 90)
        mx, mz = x0 + 0.5, top
        s.tube("Paint cream", [(mx, 0, mz), (mx, 0, mz + 3.4)], 0.06, 7, caps=True); s.tube("Paint cream", [(mx, -0.8, mz + 2.2), (mx, 0.8, mz + 2.2)], 0.03, 6)
        wires += [((mx, 0, mz + 3.3), (X(1) - 0.1, 0, h.top(1) + 0.15)), ((mx, 0, mz + 3.2), (gx - 0.15, 0, gz + 3.5))] + [((mx, q * 0.75, mz + 2.2), (gx - 0.15, q * yy * 0.8, gz + 3.5)) for q in (-1, 1)]
        s.tube("chip:orange", [(x0 - 0.55, w * 0.38, z + 1.02), (x0 - 0.55, -w * 0.02, z + 1.02)], 0.24, 12, caps=True)
        s.box("Ironwork", x0 - 0.75, x0 - 0.15, 0.0, w * 0.36, z + 0.72, z + 0.80)
        lx, lz, ly = mx - 0.08, mz + 1.6, -90
    else:
        x0, x1, w = X(0.56), X(0.74), h.B * 0.60
        z = D(0.6)
        top = house(s, x0, x1, w, z - 0.05, 2.05, 3, lit_house, roof="chip:oxblood", side_wins=2)
        s.prism("Paint cream", [(x1 - 0.02, z - 0.1), (X(0.90), z + 0.35), (X(0.90), z + 0.62), (x1 - 0.02, z + 0.88)], -w * 0.36, w * 0.36, ends=2)
        mx, mz = x0 + 0.25, top
        s.tube("Old timber", [(mx, 0, mz), (mx - 0.05, 0, mz + 2.3)], 0.05, 7, caps=True)
        px, pz, py = X(0.28), D(0.28), -h.half(0.28)
        s.tube("Ironwork", [(px, py + 0.18, pz), (px, py + 0.18, pz + 1.5), (px, py - 0.10, pz + 1.62)], 0.045, 7); s.tube("Ironwork", [(px - 0.06, py + 0.04, pz + 1.44), (px + 0.06, py + 0.04, pz + 1.44)], 0.15, 12, caps=True)
        wires += [((mx - 0.05, 0, mz + 2.2), (X(1) - 0.1, 0, h.top(1) + 0.15)), ((mx - 0.05, 0, mz + 2.2), (X(0.02), 0, h.top(0.02) + 0.05))]
        for i in range(5):
            pot(s, X(0.12) + (i % 2) * 0.6 * (i < 4), (-0.5, 0.05)[i // 2 % 2], D(0.14) + (0.38 if i == 4 else 0.0), 90 + r.uniform(-6, 6))
        for i in range(4):
            buoy(s, X(0.36) + r.uniform(-0.2, 0.2), 0.2 + i * 0.27, D(0.36), 0.13, r.choice(("orange", "pink", "yellow")))
        lx, lz, ly = mx - 0.08, mz + 1.0, -90
    s.box("Paint cream", x1 - 0.55, x1 - 0.25, -0.15, 0.15, top, top + 0.22); s.box("chip:white", x1 - 0.46, x1 - 0.34, -0.62, 0.62, top + 0.22, top + 0.33)      # radar
    with s.near(80):
        for q in (-1, 1):
            s.tube("chip:white", [(x0 + 0.62, q * w * 0.36, top), (x0 + 0.55, q * w * 0.37, top + 2.3)], 0.010, 4)
            s.block("chip:oxblood" if q > 0 else "chip:bottle", x1 - 0.2, x1 + 0.02, *sorted((q * (w * 0.47 + 0.02), q * (w * 0.47 + 0.12))), top - 0.32, top - 0.10, 0.02)
        for t in (0.92, 0.10):
            for q in (-1, 1):
                a = h.at(t, h.top(t), q, -0.05); s.box("Ironwork", a[0] - 0.16, a[0] + 0.16, a[1] - 0.03, a[1] + 0.03, a[2] + 0.05, a[2] + 0.14)
        coil(s, X(0.88), 0.0, D(0.88), 0.24, 5)
    T = [0.80, 0.87, 0.94, 0.985]                                                                       # a guard rail round the bow
    for q in (-1, 1):
        P = [Vector(h.at(t, h.top(t), q, -0.06)) for t in T]
        for hh in (0.35, 0.68):
            s.tube("Street steel", [tuple(p + Vector((0, 0, hh))) for p in P] + [(X(1) + 0.02, 0, h.top(1) + hh + 0.02)], 0.016, 5)
        for p in P:
            s.tube("Street steel", [tuple(p), tuple(p + Vector((0, 0, 0.68)))], 0.014, 5)
    with s.near(140):
        for a, b in wires:
            s.tube("Ironwork", [a, b], 0.012, 4)
    for q in (0.22, 0.42, 0.6):                                                                       # old tyres on both sides
        for e in (-1, 1):
            t = q + r.uniform(-0.04, 0.04); a = h.at(t, h.top(t) * 0.50, e, 0.11)
            with s.near(90):
                s.ring3("Street rubber", a, 0.30, 0.10, "y", 12, 6)
            with s.near(40):
                s.tube("Rope", [(a[0], a[1], a[2] + 0.30), h.at(t, h.top(t) + 0.05, e, 0.05)], 0.012, 4)
    flood(s, lx, 0, lz, ly, lamp)
    return dict(lamp=(lx - 0.3, 0, lz - 0.2), top=top)


def place_boat(x, y, yaw, h, name, number, ink="cream", watts=0, seed=0, z=SEA, **kw):
    """Build a trawler and lay it in the water, with its name and its number on both bows."""
    s = Kit(seed + 11)
    with at(x, y, z, yaw):
        i = trawler(s, h, lamp=watts > 0, seed=seed, **kw)
        s.flush("Boat")
        for side in (1, -1):
            for text, t, zz, hh in ((number, 0.80, 0.56, 0.36), (name, 0.90, 0.80, 0.16)):
                L = 0.52 * hh * len(text)
                P = lambda dx, up: Vector(h.at(t + dx / h.L, h.top(t) * zz + up, side, 0.02))
                a, b, u = P(-L / 2, 0), P(L / 2, 0), P(0, hh) - P(0, 0)
                run = (b - a if side < 0 else a - b).normalized(); up = u.normalized(); up = (up - run * up.dot(run)).normalized(); out = run.cross(up)          # out: toward whoever reads it
                m = Matrix((run, -out, up)).transposed().to_4x4(); m.translation = (a + b) / 2 + out * 0.012
                b_ = shops.Bag(random.Random(2)); b_.m = m
                shops.type_(b_, text, ink, 0, 0, 0, hh)
                with near(90):
                    b_.done("Boat name")
        if watts:
            p = i["lamp"]
            light("spot", p, (0.80, 0.92, 1.0), watts, "night", 0.09, (p[0] - 2.6, 0, 0.5), 125, 0.7, name="Deck lamp")
    return i


def dinghy(s, L=3.4, B=1.35, c="chip:navy"):
    """A clinker rowing boat, its bottom at z 0, bow to +x."""
    n = 9; T = np.linspace(0, 1, n)
    half = lambda t: B / 2 * (0.74 + 0.26 * math.sin(math.pi * t) if t < 0.5 else max(0.02, (1 - ((t - 0.5) / 0.5) ** 2.6) ** 0.85 if t < 1 else 0.02))
    rows = [(0.05, 0.0), (0.55, 0.07), (0.80, 0.22), (0.95, 0.40), (1.0, 0.55)]

    def sec(t, e=0.0):
        k = 0.30 * max(0, (t - 0.5) / 0.5) ** 2
        return [(-L / 2 + t * L - 0.25 * (1 - b / 0.55) * max(0, (t - 0.7) / 0.3), max(0.012, half(t) * a - e), b + k * (0.4 + b) + e * 0.6) for a, b in rows]
    for e, m in ((0.0, c), (0.022, "chip:cream")):
        for q in (1, -1):
            v = [(a, q * b, z) for t in T for a, b, z in sec(t, e)]
            f = [(i * 5 + j, (i + 1) * 5 + j, (i + 1) * 5 + j + 1, i * 5 + j + 1) for i in range(n - 1) for j in range(4)]
            s.add(m, v, f if (q < 0) == (e == 0) else [g[::-1] for g in f])
    a = sec(0); s.prism(c, [(b, z) for _, b, z in a] + [(-b, z) for _, b, z in a[::-1]], a[0][0], a[0][0] + 0.03, axis="x", ends=2)
    for q in (1, -1):
        s.tube("Old timber", [(x, q * (y + 0.01), z) for x, y, z in (sec(t)[-1] for t in T)], 0.026, 5)
    for t in (0.18, 0.48, 0.76):
        x = -L / 2 + t * L; w = half(t) * 0.93; s.box("Old timber", x - 0.11, x + 0.11, -w, w, 0.36, 0.39)
    s.tube("Old timber", [(-L * 0.36, 0.16, 0.41), (L * 0.18, 0.20, 0.42)], 0.022, 5); s.box("Old timber", L * 0.18 - 0.02, L * 0.18 + 0.45, 0.13, 0.27, 0.41, 0.43)


# ---------------------------------------------------------------- lamps by the sea
def globe_lamp(s, h=2.75, arms=2, lit=True):
    """A cast post with one or two opal globes; stands on a pier of the sea wall, its arms along x. Returns where the globes hang: (x, z) of their feet."""
    s.box("Ironwork", -0.17, 0.17, -0.17, 0.17, 0, 0.05); s.lathe("Ironwork", 0, 0, [(0.15, 0.05), (0.13, 0.10), (0.085, 0.16), (0.075, 0.34), (0.095, 0.38), (0.095, 0.42), (0.055, 0.47), (0.045, 0.9), (0.036, h - 0.5), (0.060, h - 0.47), (0.060, h - 0.43), (0.034, h - 0.40), (0.030, h - 0.12), (0.05, h - 0.09), (0.05, h - 0.05), (0.001, h - 0.02)], 12)
    g = "Promenade globe" if lit else "Lamp opal dead"
    P = [(-0.42, h - 0.10), (0.42, h - 0.10)] if arms == 2 else [(0, h)]
    for x, z in P:
        if arms == 2:
            q = 1 if x > 0 else -1
            s.tube("Ironwork", [(0, 0, h - 0.42)] + [(q * (0.21 - 0.21 * math.cos(a)), 0, h - 0.42 - 0.10 * math.sin(a)) for a in np.linspace(0.5, math.pi, 6)] + [(x, 0, z - 0.02)], 0.017, 5)
            with s.near(45):
                s.tube("Ironwork", [(q * (0.17 + 0.09 * math.cos(a) * (1 - a / 9)), 0, h - 0.33 + 0.09 * math.sin(a) * (1 - a / 9)) for a in np.linspace(0, 7.0, 12)], 0.009, 4)
        s.lathe("Ironwork", x, 0, [(0.03, z - 0.05), (0.085, z - 0.01), (0.09, z + 0.02), (0.06, z + 0.03)], 10)
        s.lathe(g, x, 0, [(0.065, z + 0.02), (0.125, z + 0.055), (0.162, z + 0.11), (0.172, z + 0.175), (0.158, z + 0.24), (0.118, z + 0.30), (0.06, z + 0.34), (0.03, z + 0.35)], 18)
        s.lathe("Ironwork", x, 0, [(0.075, z + 0.335), (0.06, z + 0.36), (0.02, z + 0.39), (0.012, z + 0.45), (0.001, z + 0.46)], 8)
    return P


def sea_materials():
    """Glows and paints these two blocks share."""
    glow("Promenade globe", kelvin(2700), 13, "night")
    glow("Festoon bulb", kelvin(2450), 26, "night")
    mat("Lamp opal dead", None, 1, (0.30, 0.29, 0.26), 0.25, coat=0.4, dirt=0.3, stain=0.3, stain_scale=4)
    use_("rubber", "cold", "zinc", "cloth")


def festoon(s, a, b, n=9, sag=0.42, dead=0.12):
    """A wire of small bulbs between two lamp posts, some of them gone."""
    a, b = np.array(a, float), np.array(b, float)
    p = lambda t: a + (b - a) * t - np.array((0, 0, sag * 4 * t * (1 - t)))
    with s.near(120):
        s.tube("Ironwork", [p(t) for t in np.linspace(0, 1, n + 1)], 0.008, 3)
    for i in range(n):
        x, y, z = p((i + 0.5) / n)
        ok = s.rng.random() > dead
        s.lathe("Festoon bulb" if ok else "Lamp opal dead", x, y, [(0.001, z - 0.118), (0.024, z - 0.108), (0.037, z - 0.078), (0.031, z - 0.05), (0.020, z - 0.028)], 7)
        with s.near(40):
            s.lathe("Ironwork", x, y, [(0.022, z - 0.03), (0.024, z + 0.004), (0.001, z + 0.006)], 5)


# ---------------------------------------------------------------- few materials
FEW = {"Brick buff": "Brick soot", "Brick common": "Brick soot", "Brick red": "Brick soot", "Stucco cream": "Brick soot", "Stucco red": "Brick soot", "Brownstone": "Brick soot", "Limestone": "Granite", "Concrete": "Granite", "Dressed stone": "Granite", "Tar roof": "Paint dark",
       "Shop paint black": "Paint dark", "Shop paint green": "chip:bottle", "Shop paint oxblood": "chip:oxblood", "Shop paint cream": "Paint cream", "Shop steel": "Street steel", "Shop brass": "Street steel", "Shop timber": "Old timber", "Shop tile": "Granite", "Shop glass": "Window glass", "Shop art unlit": "chip:cream",
       "Shop art lit": "chip:cream", "Neon white": "Lantern mantle", "Neon dead": "chip:cream", "Lamp opal dead": "chip:cream", "Shop cold tube": "Street cold tube", "Street glass": "Window glass", "Street concrete": "Granite", "Street timber": "Old timber", "Zinc": "Street steel", "Verdigris": "Hull green", "Drain iron": "Ironwork", "Clapboard": "Old timber"}


def remap(**more):
    """Rare materials of the other kits folded into near ones, so the block keeps to its forty. Call it last, before finish()."""
    way = {**FEW, **more.get("also", {})}
    for n in more.get("keep", ()):
        way.pop(n, None)
    for d in {o.data for o in C.scene.objects if o.type == "MESH" and not o.name.startswith("Backdrop")}:
        for i, m in enumerate(d.materials):
            n = m.name.split(".0")[0] if m else ""
            if n not in way and not (m and n != m.name):
                continue
            to = way.get(n, n)
            if to.startswith("chip:"):
                c = shops.BOOK["paint"]["chip." + to[5:]]
                lay = d.uv_layers.get("Tile") or d.uv_layers.new(name="Tile")
                for p in d.polygons:
                    if p.material_index == i:
                        for l in p.loop_indices:
                            lay.data[l].uv = ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)
                d.materials[i] = shops.M("art")
            else:
                d.materials[i] = bpy.data.materials.get(to) or F.M(to)


# ---------------------------------------------------------------- looking
def sea_for_looking(x0, y0, x1, y1):
    """Water in test pictures only. The game has its own; this is never saved."""
    if os.environ.get("SAVE", "1") == "1":
        return
    g = CT.K.Graph("Backdrop sea")
    n = g.bump(g.add(g.mul(g.noise(0.55, 6, 0.6, g.stretch((1, 1.6, 1))), 0.8), g.mul(g.noise(3.0, 5, 0.6), 0.25)), 0.5, 0.7)
    m = g.surface(Base_Color=(0.0012, 0.0024, 0.0030), Roughness=0.06, Normal=n)
    o = CT.K.lib.mesh([(x0, y0, -1.7), (x1, y0, -1.7), (x1, y1, -1.7), (x0, y1, -1.7)], [(0, 1, 2, 3)], m, "Backdrop sea")
    MATS["Backdrop sea"] = dict(name="Backdrop sea", kind="solid")
    o.data.uv_layers.new(name="Tile"); o["own"] = True


def count():
    """After finish(): triangles by reach, and what they are made of."""
    r, mats, big = {}, set(), {}
    for o in C.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop"):
            n = sum(len(p.vertices) - 2 for p in o.data.polygons)
            k = int(o.get("reach", 0)); r[k] = r.get(k, 0) + n
            key = (o.name.split(".")[0], k); big[key] = big.get(key, 0) + n
            mats |= {m.name for m in o.data.materials}
    print("TRIS none", r.get(0, 0), "all", sum(r.values()), "by reach", dict(sorted(r.items())), "materials in use", len(mats), "of", len(MATS), flush=True)
    who = {}
    for o in C.scene.objects:
        if o.type == "MESH":
            for m in o.data.materials:
                who.setdefault(m.name, set()).add(o.name.split(".")[0])
    if os.environ.get("BIG"):
        for m, w in sorted(who.items()):
            print("   >", m, "|", ", ".join(sorted(w)[:5]))
        for k, n in sorted(big.items(), key=lambda q: -q[1])[:40]:
            print("  ", n, k)
        print(sorted(mats))
