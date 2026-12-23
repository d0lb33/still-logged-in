"""The body shop: what every car, van, bus and lorry in the traffic is made from.

A body is a Loft (the skin from the sill, up the side, over the shoulder, up the window, across the roof to the middle; from the nose to the tail) closed by two
Masks (the faces that carry the lamps). Both are smooth functions, so holes, door gaps, panes, rubbers and mouldings are cut from and laid on the same surface and
always meet. A car file gives the rails, says where things are, and calls build(name, model).

  SHOT=front34,rear34,side,night RES=1600 SAMPLES=64 Blender -b --factory-startup -P things/sedan.py

model() runs twice: once in full, once with LOW set for the parked copy, which is made from fewer pieces from the start, not worn down afterwards.
PARKED=no skips the copy, PARKED=only makes only the copy, LOWSHOT=front34 also renders it."""
import json
import math
import os
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
import thing as T  # noqa: E402
import kit as K  # noqa: E402
from kit import ART, C, MATS, box, glass, lathe, mat, mesh, meta, put, shot, sweep, tube  # noqa: E402,F401
from thing import part  # noqa: E402,F401

LOW = False
SHEET, CELL = ART / "traffic_sheet.png", json.loads((ART / "traffic_sheet.json").read_text())
A = np.array


def pick(full, low):
    return low if LOW else full


def box(x, y, z, w, d, h, m, r=0.004, name="Box", seg=2):
    """kit.box, but on the parked copy small things have plain edges."""
    return K.box(x, y, z, w, d, h, m, 0 if LOW and max(w, d, h) < 0.30 else r, name, seg)


# ---------------------------------------------------------------- the only surfaces a vehicle may use
LIT = {"Headlamp": (26, "lamps"), "Red lens": (2.2, "lamps"), "Brake lens": (7, "brake"), "Amber lens": (6, "blink"),
       "Beacon red": (30, "blink"), "Beacon blue": (30, "blink"), "Traffic sheet lit": (2.6, "lamps")}


def M(name, color=None):
    """Body paint, Car glass, Black trim, Tyre, Chrome, Steel, Cabin, Lamp glass; the lenses in LIT, which also shine, so they still look like red plastic when they
    are off; and the shared pictures, Traffic sheet and Traffic sheet lit."""
    if name in MATS:
        return bpy.data.materials[name]
    wet = dict(coat=0.9, stain_scale=1.6)
    pic = dict(image=SHEET, dirt=0.25, stain=0.0)
    if name == "Body paint":
        return mat(name, None, 1, color or (0.10, 0.13, 0.17), 0.24, dirt=0.52, low=0.46, stain=0.16, **wet)
    if name == "Car glass":
        return glass(name, (0.62, 0.69, 0.67), dirt=0.22, rough=0.02, rain=True)
    if name == "Black trim":
        return mat(name, None, 1, (0.013, 0.013, 0.014), 0.46, coat=0.25, dirt=0.4, stain=0.3, stain_scale=5)
    if name == "Tyre":
        return mat(name, None, 1, (0.017, 0.0165, 0.016), 0.62, coat=0.15, dirt=0.3, stain=0.35, stain_scale=7)
    if name == "Chrome":
        return mat(name, None, 1, (0.50, 0.49, 0.47), 0.17, metal=1.0, dirt=0.6, stain=0.32, stain_scale=9)
    if name == "Steel":
        return mat(name, None, 1, (0.27, 0.27, 0.27), 0.36, metal=0.55, coat=0.3, dirt=0.75, stain=0.4, stain_scale=8)
    if name == "Cabin":
        return mat(name, None, 1, (0.030, 0.026, 0.024), 0.75, dirt=0.5, stain=0.2)
    if name == "Lamp glass":
        return mat(name, rough=0.10, coat=1.0, metal=0.35, **pic)
    if name in LIT:
        return mat(name, rough=0.12, coat=1.0, emit=LIT[name], **pic)
    if name == "Traffic sheet":
        return mat(name, rough=0.30, coat=0.7, **pic)
    raise SystemExit("not a vehicle material: " + name)


def points(o):
    c = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", c)
    return c.reshape(-1, 3)


def picture(o, cell, ax=None, lo=None, hi=None, flip=False):
    """Lay one cell of the sheet over a whole object (its own space). ax=(across, up): which of x y z; None looks along the thinnest."""
    d = o.data
    co = points(o)
    if ax is None:
        size = np.ptp(co, axis=0)
        ax = (1 - int(size[:2].argmin()), 2)
    p = co[:, list(ax)]
    lo, hi = p.min(0) if lo is None else A(lo), p.max(0) if hi is None else A(hi)
    q = np.clip((p - lo) / np.maximum(hi - lo, 1e-6), 0, 1)
    if flip:
        q[:, 0] = 1 - q[:, 0]
    x0, y0, x1, y1 = CELL[cell]
    q = A([x0, y0]) + q * A([x1 - x0, y1 - y0])
    vi = np.empty(len(d.loops), np.int32)
    d.loops.foreach_get("vertex_index", vi)
    t = d.uv_layers.get("Tile") or d.uv_layers.new(name="Tile")
    t.data.foreach_set("uv", q[vi].astype(np.float32).ravel())
    o["own"] = True
    return o


# ---------------------------------------------------------------- smooth lines
def ramp(s, b):
    """0, then a straight climb: the corner between is a curve b long each way, with no jump in its bend."""
    b = np.maximum(b, 1e-5)
    x = np.clip(s / b, -1, 1)
    r = b * (0.9375 * (x * x / 2 - x**4 / 6 + x**6 / 30) + x / 2 + 0.15625)
    return np.where(s >= b, s, np.where(s <= -b, 0.0, r))


class Line:
    """One number as a smooth function of another. knots [(a, value)], b: how far each corner is eased."""

    def __init__(s, knots, b=0.05):
        k = A(knots, float)
        k = k[k[:, 0].argsort()]
        s.a, s.y = k[:, 0], k[:, 1]
        s.m = np.diff(s.y) / np.diff(s.a)
        s.b = np.broadcast_to(b, len(k)).astype(float)

    def __call__(s, q):
        q = np.asarray(q, float)
        r = s.y[0] + s.m[0] * (q - s.a[0])
        for i in range(1, len(s.a) - 1):
            r = r + (s.m[i] - s.m[i - 1]) * ramp(q - s.a[i], s.b[i])
        return r


class Loft:
    """rails: stations from nose to tail, each a list of points (x, y, z) from under the sill to the middle of the car, x >= 0.
    bt: easing at each station (a number, or one a rail). bv: easing at each rail (or a row a station). mid: the station whose widths set the scale across.
    belt: the number of the rail the side ends at. flares: (y, z, radius, how far out, how wide)."""

    def __init__(s, rails, bt, bv, mid, belt, flares=()):
        k = A(rails, float)
        s.n, s.J = k.shape[:2]
        k = np.concatenate([k, k[:, -2:-1] * [-1, 1, 1]], 1)
        d = np.linalg.norm(np.diff(k, axis=0), axis=2)
        s.tk = np.concatenate([[0], np.cumsum(d[:, :s.J].mean(1))])
        w = np.linalg.norm(np.diff(k[mid], axis=0), axis=1)
        s.vk = np.concatenate([[0], np.cumsum(w)])
        s.k, s.end, s.mid, s.belt, s.flares = k, s.tk[-1], s.vk[s.J - 1], belt, flares
        s.m = np.diff(k, axis=0) / np.diff(s.tk)[:, None, None]

        def ext(a):
            return np.concatenate([a, a[:, -2:-1]], 1)
        s.bt = ext(A([np.broadcast_to(r, s.J) for r in bt], float))
        s.bv = ext(np.broadcast_to(A(bv, float), (s.n, s.J)))
        s._net, s.reach = None, s.vk[s.J - 2]                 # reach: how far up inv may look

    def rails(s, t):
        t = np.asarray(t, float)[:, None]
        r = s.k[0][None] + s.m[0][None] * (t[..., None] - s.tk[0])
        for i in range(1, s.n - 1):
            r = r + (s.m[i] - s.m[i - 1])[None] * ramp(t - s.tk[i], s.bt[i][None])[..., None]
        return r

    def P(s, t, v):
        t, v = np.broadcast_arrays(np.atleast_1d(np.asarray(t, float)), np.atleast_1d(np.asarray(v, float)))
        q = s.rails(t)
        m = np.diff(q, axis=1) / np.diff(s.vk)[None, :, None]
        r = q[:, 0] + m[:, 0] * (v - s.vk[0])[:, None]
        for j in range(1, s.J):
            r = r + (m[:, j] - m[:, j - 1]) * ramp(v - s.vk[j], np.interp(t, s.tk, s.bv[:, j]))[:, None]
        f = np.clip((s.vk[s.belt] - 0.03 - v) / 0.10, 0, 1)
        f = f * f * (3 - 2 * f)
        for y, z, R, h, w in s.flares:
            e = np.clip((np.hypot(r[:, 1] - y, r[:, 2] - z) - R) / w, 0, 1)
            r[:, 0] += h * (1 - e) ** 2 * (1 + 2 * e) * f
        return r

    def N(s, t, v):
        e = 0.002
        t, v = np.atleast_1d(np.asarray(t, float)), np.atleast_1d(np.asarray(v, float))
        n = np.cross(s.P(t + e, v) - s.P(t - e, v), s.P(t, v + e) - s.P(t, v - e))
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    def inv(s, y, z):
        """Where on the side (y, z) is, seen square on."""
        if s._net is None:
            t, v = np.linspace(0, s.end, 420), np.linspace(0, s.reach, 160)
            g = np.stack(np.meshgrid(t, v, indexing="ij"), -1).reshape(-1, 2)
            s._net = g, s.P(g[:, 0], g[:, 1])
        g, p = s._net
        y, z = np.atleast_1d(np.asarray(y, float)), np.atleast_1d(np.asarray(z, float))
        q = A([g[np.argmin((p[:, 1] - a) ** 2 + (p[:, 2] - b) ** 2)] for a, b in zip(y, z)])
        for _ in range(4):
            e = 0.001
            r = s.P(q[:, 0], q[:, 1])[:, 1:]
            a, b = (s.P(q[:, 0] + e, q[:, 1])[:, 1:] - r) / e, (s.P(q[:, 0], q[:, 1] + e)[:, 1:] - r) / e
            f = np.stack([y, z], 1) - r
            k = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
            k = np.where(np.abs(k) < 1e-4, 1e-4, k)
            q += np.clip(np.stack([(f[:, 0] * b[:, 1] - f[:, 1] * b[:, 0]) / k, (a[:, 0] * f[:, 1] - a[:, 1] * f[:, 0]) / k], 1), -0.03, 0.03)
        return q

    def rail(s, j, t):
        """A rail as it really runs, easing across it included."""
        return s.P(t, np.full(len(t), s.vk[j]))

    def t_at(s, j, y):
        t = np.linspace(0, s.end, 900)
        return np.interp(y, np.maximum.accumulate(s.rail(j, t)[:, 1]), t)

    def level(s, z, y0, y1, n=40):
        """A line along the side at one height (or z(y)): (t, v)."""
        y = np.linspace(y0, y1, n)
        return s.inv(y, z(y) if callable(z) else np.full(n, z))

    def grid(s, step, turn):
        t, v = np.linspace(0, s.end, 700), np.linspace(0, s.mid, 260)
        a = s._even(t, [np.stack([t, np.full(700, q)], 1) for q in np.linspace(0.02, s.mid - 0.01, 22)], step, turn)
        b = s._even(v, [np.stack([np.full(260, q), v], 1) for q in np.linspace(0.01, s.end - 0.01, 26)], step * 0.75, min(turn, pick(21, 27)))
        return a, b

    def _even(s, k, lines, step, turn):
        """Places along k so that no step is long and no step turns far."""
        c = np.zeros(len(k) - 1)
        for l in lines:
            p, n = s.P(l[:, 0], l[:, 1]), s.N(l[:, 0], l[:, 1])
            d = np.linalg.norm(np.diff(p, axis=0), axis=1)
            w = np.arccos(np.clip((n[1:] * n[:-1]).sum(1), -1, 1))
            c = np.maximum(c, d / step + w / math.radians(turn))
        c = np.concatenate([[0], np.cumsum(c)])
        return np.interp(np.linspace(0, c[-1], max(3, int(c[-1] + 1))), c, k)


def ring(y, w, z, rail, mid, tuck=(0.16, 0.060, 0.014, 0.0, 0.030, 0.078), dy=(0, 0, 0, 0, 0, 0)):
    """One station: half width w at the waist, z=(under, sill, low, waist, shoulder, glass line), the roof rail and the middle. tuck: how far in each is; y a number, dy moves single rails."""
    return [(w - a, y + d, h) for a, h, d in zip(tuck, z, dy)] + [rail, mid]


class Mask:
    """The face of a car, seen square on: P(x, z). side -1 is the front. prof [(z, y)], plan [(x from the middle, how far it draws back)]."""

    def __init__(s, side, prof, plan, bp=0.05, bl=0.12):
        s.side, s.prof, s.plan = side, Line(prof, bp), Line([(-0.2, plan[0][1])] + list(plan), bl)

    def y(s, x, z):
        return s.prof(z) - s.side * s.plan(np.abs(x))

    def P(s, x, z):
        x, z = np.broadcast_arrays(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)))
        return np.stack([x, s.y(x, z), z], -1)

    def N(s, x, z):
        e = 0.003
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
        n = np.stack([-s.side * (s.y(x + e, z) - s.y(x - e, z)) / (2 * e), np.full(len(x), float(s.side)), -s.side * (s.y(x, z + e) - s.y(x, z - e)) / (2 * e)], -1)
        return n / np.linalg.norm(n, axis=1, keepdims=True)

    def grid(s, step, turn):
        return np.arange(-1.4, 1.4, step * 0.8), np.arange(0.0, 3.4, step * 0.55)

    def on(s, x, z):                       # so a car file can write rails that end on it
        return (x, float(s.y(x, z)), z)


# ---------------------------------------------------------------- outlines in the flat
def dense(p, d, closed=True):
    p = [tuple(q) for q in p]
    out = []
    for a, b in zip(p, p[1:] + (p[:1] if closed else [])):
        n = max(1, int(math.dist(a, b) / d + 0.6))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out if closed else out + [p[-1]]


def area(p):
    p = A(p)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float((x * np.roll(y, -1) - y * np.roll(x, -1)).sum())


def soften(p, r, n=5, angle=24):
    """Round the corners of an outline. r: a radius, or one for each corner it finds, in turn from the first point on."""
    p = [tuple(q) for q in p]
    p = [q for i, q in enumerate(p) if math.dist(q, p[i - 1]) > 1e-6]
    if area(p) < 0:
        p = p[::-1]
    v = A(p)
    m = len(v)
    d = np.linalg.norm(np.roll(v, -1, 0) - v, axis=1)
    s = np.concatenate([[0], np.cumsum(d)])
    whole = s[-1]
    a, b = v - np.roll(v, 1, 0), np.roll(v, -1, 0) - v
    turn = np.degrees(np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))))
    c = [i for i in range(m) if turn[i] > angle]
    ring = np.concatenate([v, v[:1]])

    def at(q):
        return A([np.interp(q % whole, s, ring[:, k]) for k in (0, 1)])
    n = pick(n, max(2, n // 2))
    cut, arcs = [], {}
    for j, i in enumerate(c):
        before, after = (s[i] - s[c[j - 1]]) % whole or whole, (s[c[(j + 1) % len(c)]] - s[i]) % whole or whole
        R = min(r[j % len(r)] if isinstance(r, (list, tuple)) else r, min(before, after) * 0.49)
        p0, p1, p2 = at(s[i] - R), v[i], at(s[i] + R)
        w, k = np.linspace(0, 1, n + 1)[:, None], 0.56
        c1, c2 = p0 + (p1 - p0) * k, p2 + (p1 - p2) * k
        arcs[i] = [tuple(q) for q in (1 - w) ** 3 * p0 + 3 * (1 - w) ** 2 * w * c1 + 3 * (1 - w) * w * w * c2 + w**3 * p2]
        cut.append((s[i] - R, s[i] + R))
    out = []
    for i in range(m):
        if i in arcs:
            out += arcs[i]
        elif not any(lo + 1e-9 < q < hi - 1e-9 for lo, hi in cut for q in (s[i], s[i] - whole, s[i] + whole)):
            out.append(tuple(v[i]))
    return [q for i, q in enumerate(out) if math.dist(q, out[i - 1]) > 1e-5]


def clip(p, a, b):
    """The part of an outline to the left of the line from a to b."""
    out = []

    def f(q):
        return (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
    for i, q in enumerate(p):
        o = p[i - 1]
        x, y = f(o), f(q)
        if (x >= 0) != (y >= 0):
            k = x / (x - y)
            out.append((o[0] + (q[0] - o[0]) * k, o[1] + (q[1] - o[1]) * k))
        if y >= 0:
            out.append(tuple(q))
    return out


def around(p, c, r):
    """Push an outline off a circle: a rear door round its wheel."""
    out = []
    for q in dense(p, 0.04):
        d = math.dist(q, c)
        out.append(q if d >= r else (c[0] + (q[0] - c[0]) * r / max(d, 1e-6), c[1] + (q[1] - c[1]) * r / max(d, 1e-6)))
    return out


def thin(p, d=0.08):
    """Drop points that stand closer than d on a straight run."""
    out = [p[0]]
    for i in range(1, len(p)):
        a, b, c = A(out[-1]), A(p[i]), A(p[(i + 1) % len(p)])
        u, w = b - a, c - b
        bend = abs(u[0] * w[1] - u[1] * w[0]) / max(np.linalg.norm(u) * np.linalg.norm(w), 1e-12)
        if np.linalg.norm(u) > d or bend > 0.05:
            out.append(p[i])
    return out


def rect(x0, x1, z0, z1, r=0.02, n=4):
    return soften([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], r, n)


def disc(x, z, r, n=24):
    return [(x + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, pick(n, n // 2), endpoint=False)]


def within(x, y, p):
    q = np.zeros(len(x), bool)
    p = A(p)
    for (x0, y0), (x1, y1) in zip(p, np.roll(p, -1, 0)):
        if y0 != y1:
            q ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return q


def slopes(f, p, e=0.002):
    return (f.P(p[:, 0] + e, p[:, 1]) - f.P(p[:, 0] - e, p[:, 1])) / (2 * e), (f.P(p[:, 0], p[:, 1] + e) - f.P(p[:, 0], p[:, 1] - e)) / (2 * e)


def half(f, loop):
    """A line that spans the middle of the car is drawn once a side: its outline without the edge along the middle, or None if it does not reach it."""
    if not isinstance(f, Loft):
        return None
    p = [tuple(q) for q in loop]
    on = [q[1] > f.mid - 1e-6 for q in p]
    if not any(on):
        return None
    if area(p) < 0:
        p, on = p[::-1], on[::-1]
    i = next(i for i in range(len(p)) if on[i] and not on[(i + 1) % len(p)])
    p, on = p[i:] + p[:i], on[i:] + on[:i]
    j = next(j for j in range(1, len(p)) if on[j])
    return p[:j + 1]


def shift(f, loop, d):
    """An outline moved inward by d true metres on the surface f."""
    if area(loop) < 0:
        d = -d
    p = A(loop)
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    a, b = slopes(f, p)
    s = t[:, :1] * a + t[:, 1:] * b                           # along the line, in space
    w = np.cross(np.cross(a, b), s)                           # across it, to the left in the flat
    w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-12)
    E, F, G, u, v = (a * a).sum(1), (a * b).sum(1), (b * b).sum(1), (w * a).sum(1), (w * b).sum(1)
    k = np.maximum(E * G - F * F, 1e-9)
    return [tuple(q) for q in p + np.stack([(u * G - v * F) / k, (v * E - u * F) / k], 1) * d]


# ---------------------------------------------------------------- pieces of a surface
def twin(o):
    """The same piece on the other side of the car."""
    C.view_layer.update()
    deps = C.evaluated_depsgraph_get()
    d = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps) if o.modifiers or o.type != "MESH" else o.data
    n, l = len(d.vertices), len(d.loops)
    W = A(o.matrix_basis)
    co = np.empty(n * 3); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
    nn = np.empty(l * 3); d.corner_normals.foreach_get("vector", nn); nn = nn.reshape(-1, 3) @ np.linalg.inv(W[:3, :3])
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    co[:, 0] *= -1; nn[:, 0] *= -1
    lay = d.uv_layers.get("Tile")
    faces, order = [], []
    for p in d.polygons:
        q = list(p.loop_indices)[::-1]
        order += q
        faces.append([d.loops[i].vertex_index for i in q])
    e = bpy.data.meshes.new(o.name)
    e.from_pydata(co.tolist(), [], faces)
    for m in d.materials:
        e.materials.append(m)
    e.update(); e.shade_smooth()
    e.normals_split_custom_set(nn[order].tolist())
    if lay:
        uv = np.empty(l * 2, np.float32); lay.data.foreach_get("uv", uv)
        e.uv_layers.new(name="Tile").data.foreach_set("uv", uv.reshape(-1, 2)[order].ravel())
    q = put(e, o.name)
    for k in o.keys():
        q[k] = o[k]
    return q


def skin(f, m, region, holes=(), rings=(), off=0.0, step=0.16, turn=9, flip=False, name="Skin", inside=False, edge=None, fine=None, net=False):
    """A piece of the surface f. holes are cut out; rings (outer, inner) are thin gaps. edge=(points in the flat, points in space): where it must meet another piece."""
    fine = fine or pick(0.15, 0.32)
    loops = [dense(l, fine) for l in [region, *holes, *(l for g in rings for l in g)]]
    pts = [p for l in loops for p in l]
    ed, k = [], 0
    for l in loops:
        ed += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
        k += len(l)
    ga, gb = f.grid(step, turn)
    B, spare = A(pts), []
    if net:               # a whole body: its own lines run through the net, so no triangle cuts across a crease
        t, v = f.tk, f.vk
        lo, hi = B[:, 0].min(), B[:, 0].max()
        for q in gb[1:-1]:
            ed.append((len(pts), len(pts) + 1)); pts += [(lo - 0.05, q), (hi + 0.05, q)]
        b0, b1 = t[1] + f.bt[1].min(), t[-2] - f.bt[-2].min()
        for q in ga[1:-1]:                                      # across the car: all the way round at the two ends, elsewhere only above the glass line
            ed.append((len(pts), len(pts) + 1)); pts += [(q, -0.05 if q < b0 or q > b1 else v[f.belt] + 0.01), (q, v[-2] + 0.05)]
        tt = np.linspace(lo, hi, 900)
        for y, z, R, h, w in f.flares:                          # and points on each of them where the wings swell round the wheels
            for q in gb[1:-1]:
                if q < v[f.belt]:
                    r = f.P(tt, q)
                    d = (np.hypot(r[:, 1] - y, r[:, 2] - z) - R) / w
                    for k in pick((0.3, 0.6, 1.0, 1.7), (0.5, 1.2)):
                        i = np.where((d[1:] > k) != (d[:-1] > k))[0]
                        spare += [(tt[j], q) for j in i]
                    i = int(d.argmin())
                    if 0.05 < d[i] < 1:
                        spare.append((tt[i], q))
        spare += [(a, b) for a in np.linspace(b0, b1, int((b1 - b0) / 0.45) + 2) for b in gb[1:-1] if b < v[f.belt] + 0.02]
    else:
        gu, gv = np.meshgrid(ga, gb, indexing="ij")
        spare = list(zip(gu.ravel(), gv.ravel()))
    if spare:
        g = A(spare)
        ok = within(g[:, 0], g[:, 1], loops[0])
        for h in loops[1:1 + len(holes)]:
            ok &= ~within(g[:, 0], g[:, 1], h)
        g = g[ok]
        if len(g):
            near = np.min(((B[:, None] - g[None]) ** 2).sum(2), 0)
            pts += [tuple(q) for q in g[near > min(0.025, step * 0.25) ** 2]]
    vs, _, fs, *_ = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-6)
    V, F = A([tuple(v) for v in vs]), A([tuple(q) for q in fs])
    c = V[F].mean(1)
    want = within(c[:, 0], c[:, 1], loops[0])
    n = 1 + len(holes)
    for h in loops[1:n]:
        want &= ~within(c[:, 0], c[:, 1], h)
    for a, b in zip(loops[n::2], loops[n + 1::2]):
        want &= ~(within(c[:, 0], c[:, 1], a) & ~within(c[:, 0], c[:, 1], b))
    F = F[want]
    a = V[F]
    s = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])
    F = F[np.abs(s) > 1e-10]
    used = np.unique(F)
    back = np.zeros(len(V), int); back[used] = np.arange(len(used))
    V, F = V[used], back[F]
    N, W = f.N(V[:, 0], V[:, 1]), f.P(V[:, 0], V[:, 1])
    if edge is not None:
        e2, e3 = A(edge[0]), A(edge[1])
        d = ((V[:, None] - e2[None]) ** 2).sum(2)
        i, hit = d.argmin(1), d.min(1) < 1e-8
        W[hit] = e3[i[hit]]
    g = np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]])
    bad = (g * N[F].sum(1)).sum(1) < 0
    F[bad] = F[bad][:, ::-1]
    W = W + N * off
    if flip:
        F, N = F[:, ::-1], -N
    o = mesh(W.tolist(), F.tolist(), m, name, smooth=180)
    o.data.normals_split_custom_set_from_vertices(N.tolist())
    if inside:
        o["inside"] = True
    return o


def strip(f, loop, prof, m, name="Strip", closed=True, fine=None, caps=False, smooth=50):
    """Run a little profile [(inward from the line, out of the surface)] along a line drawn on f. For an open line inward is to its left."""
    if closed and half(f, loop):
        loop, closed = half(f, loop), False
    q = dense(loop, fine or pick(0.15, 0.32), closed)
    if closed and area(q) < 0:
        q = q[::-1]
    p = A(q)
    P, N = f.P(p[:, 0], p[:, 1]), f.N(p[:, 0], p[:, 1])
    a, b = slopes(f, p)
    s = np.sign((np.cross(a, b) * N).sum(1))[:, None]          # does the flat face the same way as the surface
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    if not closed:
        t[0], t[-1] = P[1] - P[0], P[-1] - P[-2]
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    w = np.cross(N, t) * s
    n, k = len(P), len(prof)
    V = np.concatenate([P + w * d + N * o for d, o in prof])
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k - 1) for i in range(n if closed else n - 1)]
    if s.mean() < 0:                                           # so the faces look away from the surface
        F = [q[::-1] for q in F]
    if caps and not closed:
        F += [tuple(j * n for j in range(k)), tuple(j * n + n - 1 for j in range(k))[::-1]]
    return mesh(V.tolist(), F, m, name, smooth=smooth)


# ---------------------------------------------------------------- a car
class Car:
    """Collects what is cut out of the driver's half, then makes the panels. Everything on the loft is made once and mirrored."""

    def __init__(s, loft, front, rear):
        s.loft, s.front, s.rear = loft, front, rear
        s.holes, s.rings = [], []
        s.fh, s.fr, s.rh, s.rr = [], [], [], []               # holes and gaps in the two faces
        s.screen, s.leaves = (0, 1), []
        s.sided = {1: [], -1: []}                             # holes on one side only: 1 the driver's, -1 the kerb's

    # ---- on the side, drawn square on in (y, z)
    def side(s, p, fine=None, closed=True):
        q = A(dense(p, fine or pick(0.11, 0.28), closed))
        return [tuple(k) for k in s.loft.inv(q[:, 0], q[:, 1])]

    def house(s, y0, y1, lean0=0.0, lean1=0.0, top=0.05, foot=0.02, low=None):
        """Outline of a side window (or, with low, of a whole door): between the glass line and the roof rail, cut off by posts at y0 and y1.
        lean: how much further back each post is at the top. top, foot: distance kept from the rail and from the glass line."""
        L = s.loft
        a = L.rail(L.J - 2, np.linspace(0, L.end, 900))[:, 1:]
        d = np.gradient(a, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        a = a + np.stack([d[:, 1], -d[:, 0]], 1) * top
        a = a[np.concatenate([[True], np.diff(np.maximum.accumulate(a[:, 0])) > 1e-6])]
        b = L.rail(L.J - 3, np.linspace(0, L.end, 400))[:, 1:]
        y = np.linspace(y0 - 0.1, y1 + max(lean1, 0) + 0.1, 300)
        zt, zb = np.interp(y, a[:, 0], a[:, 1]), np.interp(y, b[:, 0], b[:, 1]) + foot if low is None else np.full(len(y), low)
        ok = zt > zb + 0.006
        m = int(np.argmin(np.abs(y - (y0 + y1) / 2)))
        i0, i1 = m, m
        while i0 > 0 and ok[i0 - 1]:
            i0 -= 1
        while i1 < len(y) - 1 and ok[i1 + 1]:
            i1 += 1
        g = range(i0, i1 + 1)
        p = [(y[i], zb[i]) for i in g] + [(y[i], zt[i]) for i in reversed(g)]
        if low is None:
            f0, f1, h = np.interp(y0, y, zb), np.interp(y1, y, zb), 0.45
        else:                                                  # a door's posts stand straight up to the glass line, then lean
            f0, f1, h = np.interp(y0, b[:, 0], b[:, 1]), np.interp(y1, b[:, 0], b[:, 1]), 0.45
            lo0, lo1 = (y0, -1.0), (y1, -1.0)
        up0, up1 = (y0 + lean0, f0 + h), (y1 + lean1, f1 + h)
        if low is None:
            return clip(clip(p, up0, (y0, f0)), (y1, f1), up1)
        post0, post1 = ((y0, f0), up0), ((y1, f1), up1)

        def side_of(q, post, sign):
            (ya, za), (yb, zb_) = post
            line = ya if q[1] <= za else ya + (yb - ya) * (q[1] - za) / (zb_ - za)
            return (max if sign > 0 else min)(q[0], line), q[1]
        q = [side_of(side_of(k, post0, 1), post1, -1) for k in dense(p, 0.03)]
        out = [q[0]]
        for k in q[1:]:
            if math.dist(k, out[-1]) > 1e-4:
                out.append(k)
        return out

    def window(s, yz, r=0.04, trim=None, rubber=0.016):
        return s.pane(s.loft, s.side(thin(soften(yz, r), pick(0.12, 0.28))), s.holes, trim, rubber, True)

    def pane(s, f, l, holes, trim=None, rubber=0.016, both=False, deep=0.009, step=0.24):
        """A pane set in rubber, in a hole cut for it. trim: a material for the bright strip round it."""
        holes.append(l)
        o = [skin(f, M("Car glass"), l, off=-deep, step=pick(step, 0.9), turn=pick(14, 45), name="Glass", fine=pick(0.13, 0.34)),
             strip(f, l, [(-0.004, 0.0), (0.0, 0.004), (rubber, -deep + 0.001)] if not LOW else [(-0.003, 0.002), (rubber, -deep * 0.8)], M("Black trim"), "Window rubber")]
        if trim:
            o.append(strip(f, l, [(-0.014, 0.0005), (-0.009, 0.0075), (-0.002, 0.003)] if not LOW else [(-0.014, 0.001), (-0.003, 0.006)], M(trim), "Bright strip"))
        return o + ([twin(q) for q in o] if both else [])

    def gap(s, f, l, rings, both=False, w=0.0055, closed=True):
        """A shut line: a true slot with turned edges and darkness at the bottom."""
        paint, dark = M("Body paint"), M("Black trim")
        if LOW or not closed:
            o = [strip(f, l, [(-w * 0.6, pick(0.0016, 0.0065)), (w * 0.6, pick(0.0016, 0.0065))], dark, "Shut line", closed, pick(None, 0.5))]
        else:
            q = dense(l, 0.16)
            i = shift(f, q, w)
            if half(f, q):
                h = shift(f, half(f, q), w)
                h[0], h[-1] = (h[0][0], f.mid), (h[-1][0], f.mid)
                i = dense(h + [h[0]], 0.16, False)[:-1]
            rings.append((q, i))
            o = [strip(f, q, [(0, 0), (0, -0.013)][::-1], paint, "Panel edge"), strip(f, q, [(-0.002, -0.011), (w + 0.002, -0.011)], dark, "Shut line")]
        return o + ([twin(q) for q in o] if both else [])

    def door(s, yz, r=0.05, cell=None, both=True):
        """A door's shut line; with cell, the door is painted that colour from the sheet."""
        l = s.side(thin(soften(yz, r), pick(0.12, 0.28)))
        o = s.gap(s.loft, l, s.rings, both)
        if cell:
            if s.rings and not LOW:
                q, i = s.rings.pop()
                s.holes.append(q); s.leaves.append((i, cell))
            else:
                s.holes.append(l); s.leaves.append((l, cell))
        return o

    def arch(s, y, z, r, lip="Body paint", deep=0.44, foot=0.6):
        """A wheel arch: the hole, its rolled edge and the dark well behind it."""
        L = s.loft
        a = np.linspace(-foot, math.pi + foot, pick(28, 15))
        p = np.stack([y - r * np.cos(a), z + r * np.sin(a)], 1)
        p = p[p[:, 1] > np.interp(p[:, 0], L.k[:, 1, 1], L.k[:, 1, 2]) + 0.004]
        q = L.inv(p[:, 0], p[:, 1])
        l = [tuple(k) for k in q]
        s.holes.append([(l[0][0], -0.06), *l, (l[-1][0], -0.06)])
        o = [strip(L, l, [(0.012, -0.004), (0.004, 0.0035), (-0.006, 0.003), (-0.012, 0.0)][::-1] if not LOW else [(-0.010, 0.0005), (0.002, 0.004)], M(lip), "Arch lip", False),
             ] + ([] if LOW else [strip(L, l, [(0.001, 0.003), (0.003, -0.030)], M(lip), "Arch fold", False)])
        P = L.P(q[:, 0], q[:, 1])
        P[:, 0] -= 0.02
        D = P.copy(); D[:, 0] = deep
        m = len(P)
        V = np.concatenate([P, D, [[deep, y, z]]])
        F = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)] + [(m + i, m + i + 1, 2 * m) for i in range(m - 1)]
        o.append(mesh(V.tolist(), F, M("Black trim"), "Wheel well", smooth=60))
        return o + [twin(k) for k in o]

    def top(s, t0, t1, v0, r=0.10, bow=0.0, corner=None):
        """A panel or window that spans the middle of the car, from station t0 to t1, inward from v0(at t0), v0(at t1): the driver's half of its outline, running past the middle."""
        L = s.loft
        a, b = v0 if isinstance(v0, tuple) else (v0, v0)
        far = L.mid + 1.0
        q = clip(soften([(t0, far), (t0, a), (t1, b), (t1, far)], [0.01, r, r, 0.01] if not isinstance(r, tuple) else [0.01, *r, 0.01], 7), (1.0, L.mid), (0.0, L.mid))
        return thin([(x, L.mid if y > L.mid - 1e-5 else y) for x, y in q], pick(0.10, 0.28))

    # ---- the panels, once everything has been cut
    def panels(s, step=0.38, turn=21, split=None):
        """split=(height across, cell): below that line the car wears a second colour from the sheet."""
        L = s.loft
        step, turn = pick(step, step * 2.0), pick(turn, 29)
        t, v = L.grid(step, turn)
        region = [(q, 0.0) for q in t] + [(L.end, q) for q in v[1:]] + [(q, L.mid) for q in t[::-1][1:]] + [(0.0, q) for q in v[::-1][1:-1]]

        def cut(r, k):
            return [(r, None)] if not split else [(clip(r, (0, k), (1, k)), None), (clip(r, (1, k), (0, k)), split[1])]

        def lay(o, cell, ax):
            return picture(o, cell, ax) if cell else o

        def half_(holes):
            o = [lay(skin(L, M("Traffic sheet" if c else "Body paint"), r, holes, s.rings, 0, step, turn, name="Body", fine=pick(0.15, 0.34), net=True), c, (1, 2)) for r, c in cut(region, split and split[0])]
            for l, c in s.leaves:                              # doors in another colour
                o.append(picture(skin(L, M("Traffic sheet"), l, [h for h in s.holes if h is not l and within(A([h[0][0]]), A([h[0][1]]), l)[0]], (), 0, step, turn, name="Door leaf", net=True), c, (1, 2)))
            return o
        for o in half_(s.holes + s.sided[1]):
            if not s.sided[1] and not s.sided[-1]:
                twin(o)
        if s.sided[1] or s.sided[-1]:
            s.other(half_(s.holes + s.sided[-1]))
        for f, t0, holes, rings in ((s.front, 0.0, s.fh, s.fr), (s.rear, L.end, s.rh, s.rr)):
            w = dense([(t0, q) for q in v], pick(0.11, 0.3), False)
            if split:
                w = sorted(w + [(t0, split[0])], key=lambda q: q[1])
            w = A(w)
            p = L.P(w[:, 0], w[:, 1])
            r = np.concatenate([p, (p[::-1] * [-1, 1, 1])[1:]])
            r2 = [(a, b) for a, b in r[:, (0, 2)]]
            for q, c in cut(r2, split and float(L.P(t0, split[0])[0, 2])):
                lay(skin(f, M("Traffic sheet" if c else "Body paint"), q, holes, rings, 0, step, turn, name="Face", edge=(r2, r), fine=0.4), c, (0, 2))

    def other(s, o):
        """Move pieces made on the driver's side to the kerb side."""
        out = []
        for k in o:
            out.append(twin(k))
            bpy.data.objects.remove(k)
        return out

    def lining(s, t0, t1, v0=None, m="Cabin", cell=None):
        """The inside of the roof and posts, so the paint is not seen from behind. m, cell: another surface for it, as in the lit bus."""
        if LOW and not cell:
            return []
        L = s.loft
        v0 = L.vk[L.J - 4] if v0 is None else v0
        r = dense([(t0, v0), (t1, v0), (t1, L.mid), (t0, L.mid)], 0.3)

        def one(holes):
            o = skin(L, M(m), r, [h for h in holes if max(q[1] for q in h) > v0 + 0.1], off=-0.028, step=pick(0.6, 0.9), turn=pick(30, 42), flip=True, name="Lining", fine=pick(0.3, 0.6))
            return picture(o, cell, (1, 2)) if cell else o
        if s.sided[1] or s.sided[-1]:
            return [one(s.holes + s.sided[1])] + s.other([one(s.holes + s.sided[-1])])
        o = one(s.holes)
        return [o, twin(o)]

    # ---- things that sit on the surface
    def spot(s, f, a, b, off=0.0, up=(0, 0, 1)):
        """A frame on f: local z points out, local y up."""
        p, n = Vector(f.P(a, b)[0]), Vector(f.N(a, b)[0])
        x = Vector(up).cross(n).normalized()
        R = Matrix((x, n.cross(x), n)).transposed().to_4x4()
        R.translation = p + n * off
        return R

    def on_side(s, y, z, off=0.0):
        t, v = s.loft.inv(y, z)[0]
        return s.spot(s.loft, t, v, off)

    def plan(s, f, z, back):
        """The car's own outline at height z, round one end: from y=back on one side to y=back on the other, the outside on the right."""
        L = s.loft
        y0 = s.loft.t_at(3, back)
        p = []
        v = np.linspace(0, L.vk[L.belt], 160)
        for q in np.linspace(y0, 0 if f.side < 0 else L.end, 160):
            r = L.P(np.full(160, q), v)
            i = np.argmin(np.abs(r[:, 2] - z))
            p.append((r[i, 0], r[i, 1]))
        x = np.linspace(p[-1][0], -p[-1][0], pick(15, 8))[1:-1]
        p += [(a, b) for a, b in f.P(x, z)[:, :2]] + [(-a, b) for a, b in p[::-1]]
        q = [p[0]]
        for i in range(1, len(p) - 1):
            a, b, c = A(q[-1]), A(p[i]), A(p[i + 1])
            u, w = b - a, c - b
            bend = abs(u[0] * w[1] - u[1] * w[0]) / max(np.linalg.norm(u) * np.linalg.norm(w), 1e-12)
            if np.linalg.norm(u) > pick(0.16, 0.3) or (bend > pick(0.10, 0.25) and np.linalg.norm(u) > 0.012):
                q.append(p[i])
        q.append(p[-1])
        return q[::-1] if f.side < 0 else q

    def bumper(s, f, z, back, prof, m, name="Bumper", foot=None):
        """A bumper round one end. prof [(out from the body, height above z)], from its top edge, out and round to its foot. foot: for a strip on a bumper, how far out that
        bumper's own foot is, or the strip stands clear of it along the wings and runs on past its ends."""
        p = [Vector(q) for q in s.plan(f, z, back)]
        for i, j in ((0, 1), (-1, -2)):                       # the ends turn in against the wing
            q = p[i].lerp(p[j], min(0.4, 0.035 / (p[j] - p[i]).length))
            p.insert(1 if i == 0 else len(p) - 1, q)
        n = K.lib.offsets(p)
        o0 = min(a for a, _ in prof) if foot is None else foot
        V = []
        for i, (q, d) in enumerate(zip(p, n)):
            k = min(1.0, 0.50 + 0.62 * abs(d.y)) * (0.35 if i in (0, len(p) - 1) else 1.0)      # it stands out less along the wings
            V += [(q.x + d.x * (o0 + (a - o0) * k), q.y + d.y * (o0 + (a - o0) * k), z + b * (0.6 + 0.4 * min(1, k * 2))) for a, b in prof]
        w = len(prof)
        F = [(i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1)[::-1] for i in range(len(p) - 1) for j in range(w - 1)]
        F += [tuple(range(w)), tuple((len(p) - 1) * w + j for j in range(w))[::-1]]
        return mesh(V, F, m, name, smooth=45)


def stick(o, R):
    o.matrix_basis = R @ o.matrix_basis
    return o


def at_both(make):
    """make(q) for the driver's side (+1) and the other (-1)."""
    return [make(1), make(-1)]


# ---------------------------------------------------------------- lamps, plates, badges
def lens(car, f, x0, x1, z0, z1, kind, cell, r=0.012, bulge=0.006, off=0.002, both=True, frame=None):
    """A lens on the front or back face, following its curve. kind is a material; cell a picture on the sheet."""
    o = []
    for q in ((1, -1) if both else (1,)):
        a, b = sorted((q * x0, q * x1))
        l = rect(a, b, z0, z1, r, 3)
        k = skin(f, M(kind), l, off=off, step=pick(0.055, 0.3), turn=9, name=kind, fine=pick(0.05, 0.2))
        co = points(k)
        u, w = (co[:, 0] - a) / (b - a) * 2 - 1, (co[:, 2] - z0) / (z1 - z0) * 2 - 1
        co += f.N((a + b) / 2, (z0 + z1) / 2)[0] * (bulge * np.clip(1 - u**4, 0, 1) * np.clip(1 - w**4, 0, 1))[:, None]
        k.data.vertices.foreach_set("co", co.ravel()); k.data.update()
        picture(k, cell, (0, 2), (a, z0), (b, z1))
        o.append(k)
        if frame:
            o.append(strip(f, l, [(-0.010, 0.0), (-0.009, 0.007), (-0.003, 0.009), (0.002, 0.004)] if not LOW else [(-0.009, 0.001), (0.001, 0.006)], M(frame), "Lamp frame", fine=pick(0.14, 0.3)))
        elif not LOW:
            o.append(strip(f, l, [(-0.004, 0.0012), (0.001, off + 0.001)], M("Black trim"), "Lamp gap", fine=0.14))
    return o


def round_lamp(R, r, kind="Headlamp", cell="lens_round", rim="Chrome", deep=0.03):
    """A round lamp in its bright ring, on a frame from Car.spot."""
    n = pick(22, 10)
    a = lathe([(r * 1.14, -0.004), (r * 1.16, deep * 0.5), (r * 1.08, deep), (r * 0.97, deep * 0.5)] if not LOW else [(r * 1.15, 0), (r * 1.10, deep), (r * 0.97, deep * 0.5)], M(rim), "Lamp ring", n)
    b = lathe([(r * 0.98, deep * 0.55), (r * 0.8, deep * 0.9), (r * 0.45, deep * 1.15), (0.0002, deep * 1.25)] if not LOW else [(r * 0.98, deep * 0.55), (0.0002, deep * 1.2)], M(kind), "Lamp lens", n, 180)
    picture(b, cell, (0, 1))
    return [stick(a, R), stick(b, R)]


def flat(cell, w, h, R, kind="Traffic sheet", name="Badge"):
    """A flat picture lying on a frame."""
    k = mesh([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)], M(kind), name)
    return stick(picture(k, cell, (0, 1)), R)


def upright(x, y, z, side, yaw=0.0):
    """A frame standing upright, facing the front (-1) or the back (+1)."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw + (0 if side < 0 else math.pi), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")


def plate(f, x, z, cell, y=None, w=0.305, h=0.152):
    y = float(f.y(x, z + h / 2)) + f.side * 0.004 if y is None else y
    b = [] if LOW else [box(x, y + f.side * 0.003, z - 0.004, w + 0.012, 0.007, h + 0.010, M("Black trim"), 0.002, "Plate back", 1)]
    return b + [flat(cell, w, h, upright(x, y + f.side * 0.0085, z + h / 2, f.side), name="Plate")]


def decal(f, cell, l, ax, off=None, kind="Traffic sheet", flip=False, both=False):
    """Lettering painted on: a piece of f inside the outline l, a hair proud of it. ax: (1, 2) for a side, (0, 2) for a face. On the driver's side text runs toward +y."""
    off = off or pick(0.004, 0.0065)
    k = skin(f, M(kind), l, off=off, step=pick(0.2, 0.6), turn=16, name="Decal", fine=pick(0.12, 0.4))
    o = [picture(k, cell, ax, flip=flip)]
    if both:                                                  # the other side reads the right way round too
        q = twin(k)
        o.append(picture(q, cell, ax, flip=not flip))
    return o


# ---------------------------------------------------------------- wheels
def wheel(node, x, y, r, width=0.185, rim=None, style="steel", face=None, twin_tyre=False):
    """One wheel at the hub (x, y, r), looking outward. x is the middle of the tyre. style: steel (slots and a cap), cap (full cover), alloy, disc, truck."""
    q = 1 if x > 0 else -1
    rim = rim or r * 0.62
    n = pick(28, 14)
    R = Matrix.Translation((x, y, r)) @ Matrix.Rotation(q * math.pi / 2, 4, "Y")      # local z is outward, 0 at the middle of the tyre
    w, s = width / 2, r - rim
    if LOW:
        t = [(rim * 0.98, w * 0.80), (rim + s * 0.5, w), (r * 0.985, w * 0.80), (r, w * 0.5), (r * 0.99, -w * 0.8), (rim, -w * 0.9)]
    else:
        t = [(rim * 0.97, w * 0.78), (rim + s * 0.14, w * 0.94), (rim + s * 0.55, w * 1.02), (r * 0.98, w * 0.84), (r, w * 0.62), (r, -w * 0.62), (r * 0.97, -w * 0.88), (rim, -w * 0.9)]
    o = [lathe(t, M("Tyre"), "Tyre", n, 42)]
    steel, chrome, dark = M(face or "Steel"), M("Chrome"), M("Black trim")
    f = w * 0.55                                                                       # how far out the wheel's face stands
    o.append(lathe([(rim * 1.01, w * 0.80), (rim * 0.99, w * 0.93), (rim * 0.93, w * 0.78), (rim * 0.90, f * 0.4)] if not LOW else [(rim * 1.01, w * 0.86), (rim * 0.90, f * 0.4)],
                   chrome if style == "cap" else steel, "Rim", n, 42))
    o.append(lathe([(rim * 0.92, -0.01), (0.001, -0.01)], dark, "Drum", pick(20, 10)))
    if style in ("steel", "alloy", "cap"):
        k, open_, lo, hi, lift = dict(steel=(pick(12, 8), 0.46, 0.58, 0.80, 0.0), alloy=(pick(10, 8), 0.56, 0.36, 0.86, 0.010), cap=(pick(16, 8), 0.40, 0.66, 0.84, 0.012))[style]
        a, h = np.linspace(0, 2 * math.pi, k, endpoint=False), math.pi / k

        def ring(rr, zz):
            return [(rr * math.cos(q_ + d), rr * math.sin(q_ + d), zz) for q_ in a for d in (-h * open_, h * open_)]
        g = f + 0.004 + lift
        rows = [ring(rim * 0.905, f * 0.55 + lift), ring(rim * hi, g), ring(rim * lo, g + 0.010), ring(rim * lo * 0.82, g + 0.006)]
        V = [p for r_ in rows for p in r_]
        m, F = 2 * k, []
        for j in range(3):
            F += [(j * m + i, (j + 1) * m + i, (j + 1) * m + (i + 1) % m, j * m + (i + 1) % m)[::-1] for i in range(m) if j != 1 or i % 2]
        if not LOW:                                                                    # the slots' turned-in edges
            b = len(V)
            V += [(p[0], p[1], p[2] - 0.022) for r_ in rows[1:3] for p in r_]
            for i in range(0, m, 2):
                c, d = [m + i, m + i + 1, 2 * m + i + 1, 2 * m + i], [b + i, b + i + 1, b + m + i + 1, b + m + i]
                F += [(c[j], c[(j + 1) % 4], d[(j + 1) % 4], d[j]) for j in range(4)]
        o.append(mesh(V, F, steel, "Wheel", smooth=40))
        z, c = g + 0.006, rim * lo * 0.83
        prof = [(c, z), (c * 0.86, z + 0.004), (c * 0.80, z + 0.018), (c * 0.55, z + 0.026), (0.001, z + 0.028)] if style == "steel" else [(c, z), (c * 0.6, z - 0.004), (c * 0.5, z + 0.010), (0.001, z + 0.013)]
        o.append(lathe(prof if not LOW else prof[::2], chrome if style == "steel" else steel, "Hub cap", pick(16, 10), 42))
    elif style == "disc":
        o.append(lathe([(rim * 0.92, f * 0.5), (rim * 0.80, f + 0.006), (rim * 0.55, f - 0.004), (rim * 0.40, f + 0.012), (rim * 0.36, f + 0.026), (0.001, f + 0.034)][::pick(1, 2)] + pick([], [(0.001, f + 0.034)]), steel, "Wheel", n, 42))
    elif style == "truck":
        o.append(lathe([(rim * 0.91, f * 0.3), (rim * 0.86, f * 0.1), (rim * 0.62, f * 0.55), (rim * 0.46, f * 0.62), (rim * 0.44, f * 0.95), (rim * 0.24, f * 1.05), (0.001, f * 1.08)], steel, "Wheel", pick(24, 12), 42))
        if not LOW:
            for i in range(8):
                a = 2 * math.pi * i / 8 + 0.2
                o.append(lathe([(0.013, 0), (0.012, 0.018), (0.001, 0.020)], chrome, "Wheel nut", 6, loc=(rim * 0.53 * math.cos(a), rim * 0.53 * math.sin(a), f * 0.58)))
                o.append(lathe([(rim * 0.075, 0.0), (0.001, 0.0005)], dark, "Wheel hole", 8, loc=(rim * 0.745 * math.cos(a + 0.39), rim * 0.745 * math.sin(a + 0.39), f * 0.36)))
    if twin_tyre:
        o.append(lathe(t, M("Tyre"), "Tyre in", n, 42, loc=(0, 0, -width * 1.12)))
    for k in o:
        stick(k, R)
    part("wheel." + node, o, (x, y, r))
    return o


def wheels(front, rear, track, r, **kw):
    for y, e in ((front, "f"), (rear, "r")):
        for q, d in ((1, "l"), (-1, "r")):
            wheel(e + d, q * track / 2, y, r, **kw)


# ---------------------------------------------------------------- inside, in the dark
def bench(x, y, z, w, high=0.60, m=None, head=True, deep=0.50, lean=0.16):
    """A seat facing -Y: (x, y) the front of the cushion, z its underside."""
    m, seg = m or M("Cabin"), pick(2, 1)
    o = [] if LOW else [box(x, y + deep / 2, z, w, deep, 0.16, m, 0.05, "Cushion", 1)]
    b = box(0, 0, 0, w, 0.13, high, m, 0.05, "Seat back", seg)
    b.location, b.rotation_euler = (x, y + deep, z + 0.10), (-lean, 0, 0)
    o.append(b)
    if head:
        h = box(0, 0, 0, min(w, 0.27), 0.09, 0.17, m, 0.035, "Head rest", seg)
        h.location, h.rotation_euler = (x, y + deep + math.sin(lean) * (high + 0.10), z + 0.10 + high + 0.02), (-lean, 0, 0)
        o.append(h)
    return o


def driver(x, y, z, wheel_at, s=1.0):
    """Somebody at the wheel: a dark shape and no more. (x, y, z) is where they sit; the part "driver" can be hidden."""
    if LOW:
        return []
    m, o = M("Cabin"), []
    t = lathe([(a * s, b * s) for a, b in ((0.02, 0.0), (0.17, 0.02), (0.165, 0.16), (0.185, 0.32), (0.205, 0.44), (0.17, 0.52), (0.075, 0.57), (0.058, 0.62), (0.058, 0.65))], m, "Driver", 14, 180)
    t.scale, t.location, t.rotation_euler = (1.0, 0.62, 1.0), (x, y, z), (-0.18, 0, 0)
    o.append(t)
    h = lathe([(0.001, -0.115), (0.045, -0.105), (0.066, -0.06), (0.078, 0.0), (0.080, 0.05), (0.066, 0.095), (0.035, 0.118), (0.001, 0.123)], m, "Driver", 14, 180)
    h.scale, h.location = (0.96 * s, 1.16 * s, 1.0 * s), (x, y + 0.08 * s, z + 0.74 * s)
    o.append(h)
    for q in (-1, 1):
        a, w = Vector((x + q * 0.19 * s, y + 0.075 * s, z + 0.47 * s)), Vector(wheel_at) + Vector((q * 0.16, 0.02, 0.05))
        e = (a + w) / 2 + Vector((q * 0.07, 0.02, -0.10))
        o.append(tube([a, a.lerp(e, 0.5) + Vector((q * 0.012, 0, 0)), e, e.lerp(w, 0.6), w], 0.043 * s, m, "Driver", res=1))
        o.append(tube([(x + q * 0.09, y, z + 0.09), (x + q * 0.12, y - 0.42, z + 0.13), (x + q * 0.11, y - 0.70, z - 0.22)], 0.070 * s, m, "Driver", res=1))
    part("driver", o, (x, y, z))
    return o


def steering(x, y, z, r=0.19, lean=0.42):
    """The wheel, its top leaning away from the driver, as a part that turns about its column. The parked copy has none."""
    if LOW:
        return
    m = M("Black trim")
    R = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2 + lean, 4, "X")
    o = [stick(tube([(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], 0.013, m, "Steering wheel", True, res=1), R),
         stick(box(0, 0, -0.02, 0.15, 0.09, 0.03, m, 0.012, "Wheel boss", 1), R),
         stick(box(0, 0, -0.01, r * 1.9, 0.03, 0.012, m, 0.004, "Wheel spoke", 1), R)]
    part("steering", o, (x, y, z), (0, math.cos(lean), math.sin(lean)))


def cabin(y0, y1, w, floor, dash_y, dash_z, seats, wheel_x=0.36, seat_z=None, person=True, tall=1.0, shelf=None):
    """Floor, dash, seats, wheel and driver of an ordinary car. dash_y is its face toward the driver. seats: [(y of the cushion's front, 'pair' or 'bench')], the driver's row first."""
    dark = M("Cabin")
    sz = seat_z or floor + 0.10
    box(0, (y0 + y1) / 2, floor - 0.04, w, y1 - y0, 0.04, M("Black trim"), 0, "Floor")
    box(0, dash_y - 0.17, dash_z - 0.30, w * 0.96, 0.34, 0.30, dark, 0.07, "Dash", pick(3, 1))
    if not LOW:
        box(wheel_x, dash_y - 0.05, dash_z - 0.04, 0.40, 0.24, 0.085, dark, 0.03, "Binnacle", 2)
        flat("light_dash", 0.24, 0.045, Matrix.Translation((wheel_x, dash_y + 0.074, dash_z + 0.002)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.radians(75), 4, "X"), "Traffic sheet lit", "Dials")
        steering(wheel_x, dash_y + 0.17, dash_z - 0.03)
    for i, (y, kind) in enumerate(seats):
        if kind == "pair":
            at_both(lambda q: bench(q * wheel_x, y, sz, 0.50))
        else:
            bench(0, y, sz, w * 0.88, head=False)
    if shelf:                                                  # the parcel shelf behind the back seat: from, to, height
        box(0, (shelf[0] + shelf[1]) / 2, shelf[2] - 0.03, w * 1.06, shelf[1] - shelf[0], 0.03, dark, 0, "Shelf")
    if person:
        driver(wheel_x, seats[0][0] + 0.36, sz + 0.13, (wheel_x, dash_y + 0.18, dash_z - 0.03), tall)


# ---------------------------------------------------------------- small outside things
def door_mirror(car, y, z, m="Black trim", w=0.17, h=0.11, out=0.10):
    """Both door mirrors, their stalks against the door at (y, z)."""
    p = Vector(car.loft.P(*car.loft.inv(y, z)[0])[0])

    def one(q):
        b = K.box(0, 0, 0, w, 0.075, h, M(m), 0.028, "Mirror", pick(2, 1))
        b.location, b.rotation_euler = (q * (p.x + out + 0.02), p.y - 0.02, p.z + 0.02), (0, 0, q * 0.14)
        g = mesh([(-w * 0.36, 0, h * 0.17), (w * 0.36, 0, h * 0.17), (w * 0.36, 0, h * 0.83), (-w * 0.36, 0, h * 0.83)], [(3, 2, 1, 0)], M("Chrome"), "Mirror glass")
        g.location, g.rotation_euler = (q * (p.x + out + 0.015), p.y + 0.0195, p.z + 0.02), (0, 0, q * 0.14)
        return [b, g, tube([(q * (p.x - 0.01), p.y - 0.01, p.z - 0.005), (q * (p.x + out * 0.5), p.y - 0.015, p.z + 0.02), (q * (p.x + out), p.y - 0.02, p.z + 0.05)], 0.014, M(m), "Mirror stalk", res=pick(1, 0))]
    return at_both(one)


def handle(car, y, z, w=0.135, h=0.026, m="Black trim"):
    R = car.on_side(y, z)
    o = [stick(box(0, 0, 0.004, w, h, 0.020, M(m), 0.008, "Door handle", 1), R)]
    if not LOW:
        o.append(stick(box(0, 0, -0.004, w * 1.16, h * 2.0, 0.0055, M("Black trim"), 0.002, "Handle cup", 1), R))
    return o + [twin(k) for k in o]


def wipers(car, pairs, m="Black trim"):
    """pairs: (pivot (x, s), tip (x, s)) on the windscreen: x in metres, s from 0 at its foot to 1 at its top."""
    L = car.loft
    v = np.linspace(L.vk[L.J - 2], L.mid, 160)

    def at(x, s, off):
        t = car.screen[0] + (car.screen[1] - car.screen[0]) * s
        i = np.argmin(np.abs(L.P(np.full(160, t), v)[:, 0] - abs(x)))
        p, n = Vector(L.P(t, v[i])[0]), Vector(L.N(t, v[i])[0])
        if x < 0:
            p.x, n.x = -p.x, -n.x
        return p + n * off
    for (x0, s0), (x1, s1) in pairs:
        def on(k, off):
            return tuple(at(x0 + (x1 - x0) * k, s0 + (s1 - s0) * k, off))
        tube([on(0, 0.014), on(0.3, 0.026), on(0.62, 0.016)], 0.006, M(m), "Wiper arm", res=0)
        tube([on(k, 0.004) for k in (0.16, 0.45, 0.75, 1.0)], 0.0055, M("Black trim"), "Wiper blade", res=0)


def under(y0, y1, w, z=0.17, h=0.16, exhaust=None):
    """What is seen under the sills: a dark floor, and a tail pipe ending at (x, y)."""
    box(0, (y0 + y1) / 2, z, w, y1 - y0, h, M("Black trim"), 0.03, "Underside", 1)
    if exhaust:
        x, y, r = exhaust
        tube([(x, y - 0.5, z + 0.05), (x, y - 0.1, z + 0.055), (x, y, z + 0.05)], r, M("Steel"), "Exhaust", res=pick(2, 0))
        if not LOW:
            tube([(x, y - 0.03, z + 0.0505), (x, y + 0.001, z + 0.05)], r * 0.8, M("Black trim"), "Exhaust bore", res=1)


# ---------------------------------------------------------------- the end of a car file
def census():
    """Where the triangles go, by the names pieces were made with."""
    C.view_layer.update()
    deps, n = C.evaluated_depsgraph_get(), {}
    for o in C.scene.objects:
        if o.type in ("MESH", "CURVE", "FONT"):
            d = o.evaluated_get(deps).to_mesh()
            k = o.name.split(".")[0]
            n[k] = n.get(k, 0) + sum(len(p.vertices) - 2 for p in d.polygons)
    print("CENSUS", ", ".join(f"{k} {v}" for k, v in sorted(n.items(), key=lambda q: -q[1])[:26]), flush=True)


def gathered():
    """One mesh for each surface of each moving part, so a street full of cars is few things to draw."""
    C.view_layer.update()
    deps = C.evaluated_depsgraph_get()
    pile, old = {}, [o for o in C.scene.objects if o.type in ("MESH", "CURVE", "FONT")]
    for o in old:
        d = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
        n, l, p = len(d.vertices), len(d.loops), len(d.polygons)
        if not p:
            continue
        W = A(o.matrix_world)
        co = np.empty(n * 3); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        nn = np.empty(l * 3); d.corner_normals.foreach_get("vector", nn); nn = nn.reshape(-1, 3) @ np.linalg.inv(W[:3, :3])
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        vi = np.empty(l, np.int32); d.loops.foreach_get("vertex_index", vi)
        tot = np.empty(p, np.int32); d.polygons.foreach_get("loop_total", tot)
        uv, own = np.zeros(l * 2, np.float32), bool(o.get("own"))
        if own:
            d.uv_layers["Tile"].data.foreach_get("uv", uv)
        pile.setdefault((d.materials[0].name, o.get("node", ""), bool(o.get("inside")), own), []).append((co, nn, vi, tot, uv.reshape(-1, 2)))
    for o in old:
        bpy.data.objects.remove(o)
    for (m, node, inside, own), g in sorted(pile.items()):
        base = np.cumsum([0] + [len(q[0]) for q in g])
        co, nn, uv = (np.concatenate([q[i] for q in g]) for i in (0, 1, 4))
        vi, tot = np.concatenate([q[2] + b for q, b in zip(g, base)]), np.concatenate([q[3] for q in g])
        at = np.concatenate([[0], np.cumsum(tot)])
        d = bpy.data.meshes.new(m)
        d.from_pydata(co.tolist(), [], [vi[a:b].tolist() for a, b in zip(at[:-1], at[1:])])
        d.materials.append(bpy.data.materials[m])
        d.update(); d.shade_smooth()
        d.normals_split_custom_set(nn.tolist())
        if own:
            d.uv_layers.new(name="Tile").data.foreach_set("uv", uv.ravel())
        o = put(d, (node or "Body") + " " + m)
        for k, x in (("node", node), ("inside", inside), ("own", own)):
            if x:
                o[k] = x


def views(length, height):
    """The pictures every vehicle is judged by."""
    a, z = length / 4.5, height * 0.45
    off, on = {"brake": 0, "blink": 0}, {"brake": 1, "blink": 1}
    shot("front34", (3.6 * a, -5.4 * a, 1.55), (0.1, -0.15 * a, z), 40, off)
    shot("rear34", (-3.5 * a, 5.6 * a, 1.6), (0, 0.2 * a, z), 40, off)
    shot("side", (9.5 * a, 0, 1.35), (0, 0, z), 62, off)
    shot("night", (-2.6, 9.0 * a, 1.45), (0.2, 0, z), 45, on)
    shot("close", (1.9, -length / 2 - 1.5, 1.35), (0.25, -length / 2 + 0.5, z), 32, {"brake": 0, "blink": 1, "lamps": 0.1})
    shot("tail", (-1.6, length / 2 + 1.9, 1.35), (-0.1, length / 2 - 0.4, z), 32, off)
    shot("wing", (2.9, -length / 2 + 0.2, 1.25), (0.8, -length * 0.17, 0.62), 35, off)
    shot("wing2", (-2.7, length / 2 - 0.1, 1.35), (-0.8, length * 0.14, 0.75), 35, off)
    shot("above", (4.4 * a, -5.6 * a, 4.2), (0, 0, z), 45, off)
    shot("far", (-3.0, 12.8, 1.5), (0, 0, z), 50, {"brake": 1, "blink": 0})


def count():
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in C.scene.objects if o.type == "MESH")


def build(name, model, parked=6000):
    """model() must call views(length, height)."""
    global LOW
    env = os.environ
    LOW = False
    if env.get("PARKED") != "only":
        T.thing(name)
        model()
        census()
        C.view_layer.update()
        for o in C.scene.objects:                              # where the game should put its beams and halos
            if o.type == "MESH" and not len(o.data.materials):
                print("BARE", o.name)
            elif o.type == "MESH" and o.data.materials[0].name in LIT:
                c = points(o) @ A(o.matrix_world)[:3, :3].T + A(o.matrix_world)[:3, 3]
                print("LAMP", o.data.materials[0].name, ((c.min(0) + c.max(0)) / 2).round(3).tolist())
        gathered()
        c = np.concatenate([points(o) for o in C.scene.objects if o.type == "MESH"])
        print("SIZE", name, "low", c.min(0).round(3), "high", c.max(0).round(3), "size", np.ptp(c, axis=0).round(3), flush=True)
        for o in sorted((o for o in C.scene.objects if o.type == "MESH"), key=lambda o: -len(o.data.polygons)):
            print("   %6d %s" % (sum(len(p.vertices) - 2 for p in o.data.polygons), o.name))
        T.finish(parked=None)
    if env.get("SAVE", "1") != "1" or env.get("PARKED") == "no":
        return
    LOW = True
    K.zone("things/" + name + "/low", layers=T.LAYERS, exposure=0.3, kelvin_=4100)
    meta["thing"] = name
    model()
    census()
    gathered()
    K.probe((0, 0, 1), (-3, -3, 0), (3, 3, 3))
    for k, q in MATS.items():                                  # lamps off
        if q.get("emit"):
            q["emit"] = None
            m = bpy.data.materials[k]
            m["layer"] = ""
            for b in m.node_tree.nodes:
                if b.type == "BSDF_PRINCIPLED":
                    b.inputs["Emission Strength"].default_value = 0
    env["SHOT"] = ""
    K.finish()
    print("BEFORE", count(), flush=True)
    T._park(parked)
    out = K.ROOT / "build/things" / name
    for f in ("parked.blend", "parked.json"):
        shutil.move(str(out / "low" / f), str(out / f))
    shutil.rmtree(out / "low")
    if env.get("LOWSHOT"):
        T.studio()
        C.view_layer.update()
        for o in C.scene.objects:
            if o.name.startswith("Backdrop") and o.type == "MESH":
                K._tile(o, o.data)
        s = C.scene
        for n in env["LOWSHOT"].split(","):
            q, w = K._shots[n], int(env.get("RES", 1280))
            s.render.resolution_x, s.render.resolution_y = w, round(w * 9 / 16)
            K.lib.camera(q["eye"], q["aim"], q["lens"], q["fstop"], level=False)
            K.lib.develop(str(out / ("parked_" + n + ".png")), 0.06, 0.01, 0.2)
