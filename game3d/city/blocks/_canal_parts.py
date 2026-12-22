"""What the three canal blocks (cannery, westbank, cannery_quay) share: factory windows and walls, saw-tooth and monitor roofs, quay walls,
ladders, mooring gear, plate and lattice iron, hulls, work lamps. Everything takes a facade.Soup first and is modelled at the origin of its turn()."""
import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
import city as CT  # noqa: E402
import kit as K  # noqa: E402
import facade as F  # noqa: E402
import street as S  # noqa: E402
from kit import ART, MATS, mat, glow  # noqa: E402
from facade import _outline, _inset, _over, _under, _voussoirs, _sill_piece, _bar, _slope  # noqa: E402

G = CT.G
WATER = -1.7
FAR = 150                                                          # metres beyond which the smaller half of a building is not drawn
GAIN = 7.0                                                         # the watts below are what the lamp would really burn
F.BOOK.update({
    "Quay blocks": lambda n: mat(n, "large_sandstone_blocks_01", 2.6, (0.062, 0.056, 0.047), (0.12, 0.85), normal=1.7, coat=0.3, dirt=0.5, stain=0.6, stain_scale=0.4),
    "Quay weed": lambda n: mat(n, "concrete_moss", 1.4, (0.011, 0.016, 0.007), (0.05, 0.6), normal=1.5, coat=0.5, dirt=0.3, stain=0.6, stain_scale=1.5),
    "Hull plate": lambda n: mat(n, "rusty_painted_metal", 2.2, (0.088, 0.026, 0.016), (0.2, 0.8), metal=0.1, normal=1.0, coat=0.25, dirt=0.45, wear=0.1, stain=0.55, stain_scale=0.5),
    "Hull black": lambda n: mat(n, "rusty_metal_sheet", 3.4, (0.024, 0.030, 0.036), (0.15, 0.7), metal=0.15, normal=0.9, coat=0.35, dirt=0.4, wear=0.15, stain=0.55, stain_scale=0.6),
    "Crane paint": lambda n: mat(n, "green_metal_rust", 1.7, (0.205, 0.118, 0.026), (0.2, 0.75), metal=0.1, normal=0.9, coat=0.2, dirt=0.5, wear=0.2, stain=0.5, stain_scale=1.0),
    "Rust iron": lambda n: mat(n, "rusty_metal_04", 1.3, (0.060, 0.026, 0.015), (0.35, 0.95), metal=0.2, normal=1.2, dirt=0.45, stain=0.5, stain_scale=1.2),
    "Rope": lambda n: mat(n, "hessian_230", 0.22, (0.110, 0.084, 0.050), 0.9, normal=1.2, dirt=0.4, stain=0.4, stain_scale=3.0),
    "Works light": lambda n: mat(n, "concrete_wall_007", 1.9, (0.42, 0.66, 0.70), 0.45, normal=0.2, dirt=0.95, stain=0.95, stain_scale=0.45, emit=(0.42, "night")),
    "Street sheeting": lambda n: S.M("cloth"), "Street timber": lambda n: S.M("wood"), "Street rubber": lambda n: S.M("rubber"), "Street concrete": lambda n: S.M("stone"),
    "Street cold tube": lambda n: S.M("cold"), "Lantern mantle": lambda n: S.M("mantle"), "Street sodium": lambda n: S.M("sodium"), "Street amber": lambda n: S.M("amber"), "Lantern glass": lambda n: S.M("lantern"),
    "Signal red": lambda n: glow(n, (1.0, 0.05, 0.02), 14, "night"),
})


# ---------------------------------------------------------------- small helpers
def world(s, p):
    return tuple(float(v) for v in (s.m @ np.array((*p, 1.0)))[:3])


def lamp(s, p, color, watts, size=0.06, kind="point", aim=None, angle=120, name="Work light"):
    return K.light(kind, world(s, p), color, watts * GAIN, "night", size, aim=None if aim is None else world(s, aim), angle=angle, blend=0.7, name=name)


def tile(m):
    return MATS.get(m, {}).get("tile") or (F.M(m) and MATS[m].get("tile", 1.0)) or 1.0


def strut(s, m, a, b, w, h=None, caps=False, up=(0, 0, 1)):
    """A straight bar of w across by h high from a to b."""
    h = h or w
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    d /= max(np.linalg.norm(d), 1e-9)
    u = np.array(up, float)
    if abs(d @ u) > 0.97 * np.linalg.norm(u):
        u = np.array((0.0, 1, 0)) if abs(d[1]) < 0.9 else np.array((1.0, 0, 0))
    r = np.cross(d, u); r /= np.linalg.norm(r)
    t = np.cross(r, d)
    v = [q + r * x * w / 2 + t * z * h / 2 for q in (a, b) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [((i + 1) % 4, (i + 1) % 4 + 4, i + 4, i) for i in range(4)]
    if caps:
        f += [(0, 1, 2, 3), (7, 6, 5, 4)]
    s.add(m, v, f)


def ibeam(s, m, a, b, w, h, t=0.02):
    """A rolled joist standing up."""
    a, b = np.array(a, float), np.array(b, float)
    for z in (h / 2 - t / 2, -h / 2 + t / 2):
        strut(s, m, a + (0, 0, z), b + (0, 0, z), w, t)
    strut(s, m, a, b, t * 0.7, h - 2 * t)


def lattice(s, m, a, b, w, h, n, chord=0.09, web=0.05, w1=None, h1=None, up=(0, 0, 1), sides="lrtb"):
    """A lattice girder with four corner chords from a to b, tapering to w1 by h1."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    d /= np.linalg.norm(d)
    r = np.cross(d, np.array(up, float)); r /= np.linalg.norm(r)
    t = np.cross(r, d)
    w1, h1 = w1 or w, h1 or h
    P = lambda i, x, z: a + (b - a) * i / n + r * x * (w + (w1 - w) * i / n) / 2 + t * z * (h + (h1 - h) * i / n) / 2
    c = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for q in c:
        strut(s, m, P(0, *q), P(n, *q), chord, chord, True, t)
    faces = dict(b=(c[0], c[1]), r=(c[1], c[2]), t=(c[2], c[3]), l=(c[3], c[0]))
    for k in sides:
        p, q = faces[k]
        for i in range(n):
            e, g = (p, q) if i % 2 else (q, p)
            strut(s, m, P(i, *e), P(i + 1, *g), web, web * 0.6, up=t)
        for i in range(0, n + 1):
            strut(s, m, P(i, *p), P(i, *q), web, web * 0.6, up=t if k in "tb" else d)


def grid(s, m, P, flip=False):
    """A skin over rows of points; its scan runs along the rows."""
    P = np.array(P, float)
    nu, nv = P.shape[:2]
    f = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            q = (i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j)
            f.append(q[::-1] if flip else q)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    down = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0))])
    U = np.stack(np.meshgrid(along, down, indexing="ij"), -1).reshape(-1, 2) / tile(m)
    s.add(m, P.reshape(-1, 3), f, uv=U[np.array(f)])


def drum(s, m, x, y, profile, sides=20, a0=0.0):
    """A round thing of brick or plate whose courses go round it. profile (radius, z), bottom to top."""
    P = np.array([[(x + r * math.cos(a0 + 2 * math.pi * i / sides), y + r * math.sin(a0 + 2 * math.pi * i / sides), z) for i in range(sides + 1)] for r, z in profile])
    nu, nv = P.shape[:2]
    f = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]
    t = tile(m)
    round_ = max(1, round(2 * math.pi * max(r for r, z in profile) / t)) * t
    up = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(profile, profile[1:])])])
    U = np.array([(round_ * j / sides, u) for u in up for j in range(nv)]) / t
    s.add(m, P.reshape(-1, 3), f, uv=U[np.array(f)])


def rope(s, a, b, sag=0.2, r=0.018, n=6, m="Rope", sides=5):
    a, b = np.array(a, float), np.array(b, float)
    s.tube(m, [a + (b - a) * t - np.array((0, 0, sag * 4 * t * (1 - t))) for t in np.linspace(0, 1, n + 1)], r, sides)


def rivets(s, m, a, b, step=0.12, out=(0, -1, 0), r=0.016, reach=22):
    """A row of rivet heads, small pyramids proud of the plate."""
    a, b, o = np.array(a, float), np.array(b, float), np.array(out, float)
    d = b - a
    l = np.linalg.norm(d); d /= l
    u = np.cross(d, o)
    v, f = [], []
    n = max(1, int(l / step))
    for i in range(n + 1):
        c = a + d * l * i / n
        k = len(v)
        v += [c + d * r, c + u * r, c - d * r, c - u * r, c + o * r * 0.7]
        f += [(k + 1, k, k + 4, -1), (k + 2, k + 1, k + 4, -1), (k + 3, k + 2, k + 4, -1), (k, k + 3, k + 4, -1)]
    with s.near(reach):
        s.add(m, v, f)


def stamp(objs, x, y, z=0.0, yaw=0.0):
    """The same meshes again, somewhere else."""
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    out = []
    for o in objs:
        q = K.lib.put(o.data, o.name)
        q.matrix_world = m @ o.matrix_world
        for k in o.keys():
            q[k] = o[k]
        out.append(q)
    return out


def side(rect, k):
    """(x, y, z, yaw), length of one side of a rectangle x0, x1, y0, y1, for s.turn: x runs left to right as seen from outside."""
    x0, x1, y0, y1 = rect
    return dict(s=((x0, y0, 0, 0), x1 - x0), e=((x1, y0, 0, 90), y1 - y0), n=((x1, y1, 0, 180), x1 - x0), w=((x0, y1, 0, -90), y1 - y0))[k]


# ---------------------------------------------------------------- pictures: one sheet for each block, words cut out of it
_sheet = {}


def words(name):
    """Use art/city_NAME.png with its .json of named rectangles."""
    _sheet.clear()
    _sheet.update(json.loads((ART / f"city_{name}.json").read_text()), mat=f"Signs {name}")
    F.BOOK[f"Signs {name}"] = lambda n: mat(n, color=(0.62, 0.60, 0.54), rough=0.7, image=ART / f"city_{name}.png", cutout=True, dirt=0.3, stain=0.35, stain_scale=1.2)
    F.M(_sheet["mat"])


def _rect(key):
    W, H = _sheet["size"]
    a, b, c, d = _sheet["cells"][key]
    return a / W, 1 - d / H, c / W, 1 - b / H


def word(s, key, x, z, w=None, h=None, y=-0.012):
    """A painted word on a wall, centred on x, standing on z. Give its width or its height."""
    a, b, c, d = _sheet["cells"][key]
    q = (c - a) / (d - b)
    w = w or h * q
    h = h or w / q
    u0, v0, u1, v1 = _rect(key)
    s.add(_sheet["mat"], [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], ((0, 1, 2, 3),), uv=[[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])
    return w, h


def word_round(s, key, x, y, r0, r1, z0, z1, mid, wide, n=7):
    """The same on a chimney: mid is the bearing it faces in degrees, wide its width in metres."""
    u0, v0, u1, v1 = _rect(key)
    v, f, uv = [], [], []
    for i in range(n + 1):
        for r, z in ((r0, z0), (r1, z1)):
            a = math.radians(mid) + (i / n - 0.5) * wide / ((r0 + r1) / 2)
            v.append((x + (r + 0.03) * math.cos(a), y + (r + 0.03) * math.sin(a), z))
    for i in range(n):
        f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        uv.append([(a, v0), (b, v0), (b, v1), (a, v1)])
    s.add(_sheet["mat"], v, f, uv=uv)


# ---------------------------------------------------------------- factory walls
def works_window(s, x, z, w, h, rise=0.0, state="old", frame="Paint dark", y=0.22, pane=(0.46, 0.52), light="Works light", bars=True):
    """Small panes in steel. state: old (dark, a few gone), dead (many gone), lit (whitewashed, a cold lamp behind), dim (lit at one end)."""
    r = s.rng
    x0, x1, z1 = x - w / 2, x + w / 2, z + h
    o = _outline(x0, x1, z, z1, rise)
    with s.near(FAR):
        s.ring(frame, o, _inset(o, 0.04), y, y + 0.05)
    nx, nz = max(2, round(w / pane[0])), max(2, round((h - rise) / pane[1]))
    px, pz = w / nx, (h - rise) / nz
    top = lambda q: _under(o, min(max(q, x0 + 1e-4), x1 - 1e-4))
    gone = dict(old=0.07, dead=0.34, lit=0.035, dim=0.06)[state]
    s.flat("Paint dark", _outline(x0 - 0.05, x1 + 0.05, z - 0.05, z1 + 0.05), y + 0.42)
    j = lambda: r.uniform(-0.007, 0.007)
    ax, az = r.uniform(0.2, 0.8) * nx, r.uniform(0.3, 0.7) * nz              # a stone goes through where the others went
    for i in range(nx):
        a, b = x0 + i * px, x0 + (i + 1) * px
        for k in range(nz + (1 if rise else 0)):
            c, d, e = z + k * pz, z + (k + 1) * pz, z + (k + 1) * pz
            if k == nz:
                c, d, e = z1 - rise, top(b), top(a)
                if max(d, e) - c < 0.06:
                    continue
            hole = math.exp(-((i - ax) ** 2 + (k - az) ** 2) / 5)
            q = r.random()
            v = [(a, y + 0.03 + j(), c), (b, y + 0.03 + j(), c), (b, y + 0.03 + j(), d), (a, y + 0.03 + j(), e)]
            if q < gone * (0.35 + 2.0 * hole):
                if r.random() < 0.75:
                    with s.near(45):                             # what is left in the putty
                        for _ in range(r.choice((1, 2, 3))):
                            t, u = r.randrange(4), r.uniform(0.25, 0.8)
                            p0, p1, p2 = np.array(v[t]), np.array(v[(t + 1) % 4]), np.array(v[(t + 3) % 4])
                            s.add("Window glass", [p0, p0 + (p1 - p0) * u, p0 + (p2 - p0) * r.uniform(0.2, 0.7)], ((0, 1, 2, -1),))
            elif q > 0.965:
                with s.near(FAR):
                    s.quad(r.choice(("Paint cream", "Zinc", "Old timber")), *v)
            elif state == "lit" and r.random() < 0.96 or state == "dim" and i < nx * (0.35 + 0.12 * math.sin(k * 0.9 + x)):
                s.quad(light, *v)
            else:
                with s.near(FAR):
                    s.quad("Window glass", *v)
    big = [i for i in range(1, nx) if i % 3 == 0 and nx - i > 1] or [nx // 2]
    mid = z + max(1, nz // 2) * pz
    with s.near(FAR):
        for i in big:
            c = x0 + i * px
            s.box(frame, c - 0.024, c + 0.024, y - 0.012, y + 0.035, z, top(c) - 0.01, "ktb")
        s.box(frame, x0 + 0.02, x1 - 0.02, y - 0.008, y + 0.032, mid - 0.02, mid + 0.02, "klr")
    if bars:
        with s.near(80):
            for i in range(1, nx):
                if i not in big:
                    c = x0 + i * px
                    _bar(s, frame, (c, z + 0.03), (c, top(c) - 0.02), y + 0.004, 0.030, 0.022)
            for k in range(1, nz + (1 if rise else 0)):
                e = z + k * pz
                if abs(e - mid) > 0.05:
                    _bar(s, frame, (x0 + 0.03, e), (x1 - 0.03, e), y + 0.006, 0.030, 0.022)


def planks(s, x0, x1, z0, z1, y, m="Old timber"):
    """Boards nailed over a hole by somebody in a hurry."""
    r = s.rng
    s.quad("Paint dark", (x0, y + 0.06, z0), (x1, y + 0.06, z0), (x1, y + 0.06, z1), (x0, y + 0.06, z1))
    z = z0
    while z < z1 - 0.05:
        h = r.uniform(0.16, 0.24)
        if r.random() < 0.93:
            t = r.uniform(-0.012, 0.012) * (x1 - x0)
            s.prism(m, [(x0, z + t), (x1, z - t), (x1, min(z + h - 0.02 - t, z1)), (x0, min(z + h - 0.02 + t, z1))], y - 0.02 - r.uniform(0, 0.01), y + 0.012)
        z += h


def runs(a, b, gaps):
    out, x = [], a
    for g0, g1 in sorted(gaps):
        if g0 - x > 0.05:
            out.append((x, g0))
        x = max(x, g1)
    if b - x > 0.05:
        out.append((x, b))
    return out


def front(s, L, H, ops, m="Brick soot", z0=0.0, deep=0.24, arch="Brick red", piers=(), plinth=True, crown="corbel", pier_out=0.13, pier_w=0.58, back=0.0, anchors=()):
    """A works wall 0..L by z0..H. ops: dict(x, z, w, h, rise, kind, ...). kind: win, brick, boards, sheet, door, void. back: thickness of a wall seen from inside too."""
    r = s.rng
    off = (r.random() * 5, 0, 0)
    holes = [(o["x"] - o["w"] / 2, o["x"] + o["w"] / 2, o["z"], o["z"] + o["h"], o.get("rise", 0)) for o in ops]
    s.wall(m, 0, L, z0, H, holes, off=off)
    if back:                                                      # the inside of a shell with no roof
        with s.turn(L, back, 0, 180):
            s.wall("Brick common", 0, L, z0, H, [(L - h[1], L - h[0], h[2], h[3], h[4]) for h in holes])
    for o, h in zip(ops, holes):
        k, x, w, z, hh, rise = o.get("kind", "win"), o["x"], o["w"], o["z"], o["h"], o.get("rise", 0)
        line = _outline(*h)
        d = back or deep
        s.reveal(m, line, 0, d, bottom=z > z0 + 0.05, off=off)
        with s.near(120):
            _voussoirs(s, x, z + hh, w, rise, arch, 0.23, 0.012)
        if z > 0.5:
            with s.near(FAR):
                _sill_piece(s, x - w / 2 - 0.08, x + w / 2 + 0.08, z, "Dressed stone", 0.08, 0.13, d - 0.02)
        if k == "win":
            works_window(s, x, z, w, hh, rise, o.get("state", "old"), o.get("frame", "Paint dark"), deep - 0.03)
        elif k == "brick":
            s.flat(o.get("m", "Brick common"), line, 0.10)
        elif k == "sheet":
            s.flat("Corrugated", line, 0.12)
        elif k == "boards":
            planks(s, h[0] + 0.02, h[1] - 0.02, z, z + hh - rise * 0.6, 0.10)
            s.flat("Paint dark", line, deep + 0.05)
        elif k == "door":
            F.door(s, x, w, hh - rise, z, o.get("door", "loading"), o.get("color", "Verdigris"), o.get("frame", "Paint dark"), deep - 0.05, 0, False, o.get("step", 0.0))
            if rise:
                s.flat("Paint dark", _over(h[0], h[1], z + hh, rise), deep - 0.03)
    low = [(h[0] - 0.02, h[1] + 0.02) for h in holes if h[2] < 0.6]
    if plinth:
        for a, b in runs(0, L, low):
            s.sweep(m, [(a, 0), (b, 0)], [(0.075, z0), (0.075, 0.55), (0.0, 0.66)], off=(off[0], 0))
    for x in piers:
        a, b = max(0, x - pier_w / 2), min(L, x + pier_w / 2)
        s.box(m, a, b, -pier_out, 0, z0, H - 0.52, "kb", off=off)
        s.box(m, a - 0.05 * (a > 0), b + 0.05 * (b < L), -pier_out - 0.07, 0, z0, 0.6, "kb", off=off)
        with s.near(FAR):
            s.box("Dressed stone", a - 0.04, b + 0.04, -pier_out - 0.05, 0, H - 0.62, H - 0.50, "k")
    if crown == "corbel":
        s.sweep(m, [(0, 0), (L, 0)], [(0, H - 0.50), (0.06, H - 0.50), (0.06, H - 0.38), (0.12, H - 0.38), (0.12, H - 0.26), (0.18, H - 0.26), (0.18, H), (0.0, H)], off=(off[0], 0))
        with s.near(60):
            for i in range(int(L / 0.46)):
                s.box(m, 0.1 + i * 0.46, 0.33 + i * 0.46, -0.11, 0, H - 0.66, H - 0.50, "kt")
    for z in anchors:
        for x in piers:
            with s.near(90):
                s.tube("Rust iron", [(x - 0.16, -pier_out - 0.03, z - 0.2), (x + 0.16, -pier_out - 0.03, z + 0.2)], 0.022, 4)
                s.tube("Rust iron", [(x - 0.16, -pier_out - 0.03, z + 0.2), (x + 0.16, -pier_out - 0.03, z - 0.2)], 0.022, 4)
    return off


def coping(s, a, b, w=0.44, h=0.12, m="Dressed stone"):
    """Stones up a slope or along a wall, from a to b."""
    strut(s, m, a, b, w, h, True)


def sheets(s, m, a, b, c, d, rusty=0.18, every=2.4):
    """A sheeted roof plane, a, b along the eaves, c, d along the top: some sheets renewed, some gone to rust."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    _slope(s, m, a, b, c, d)
    n = np.cross(b - a, d - a); n /= np.linalg.norm(n)
    k = max(1, round(np.linalg.norm(b - a) / 0.9))
    rows = max(1, round(np.linalg.norm(d - a) / every))
    r = s.rng
    P = lambda u, v: (a + (b - a) * min(u, 1)) * (1 - min(v, 1)) + (d + (c - d) * min(u, 1)) * min(v, 1) + n * 0.02
    for i in range(k):
        for j in range(rows):
            if r.random() < rusty:
              with s.near(200):
                u0, u1, v0, v1 = i / k, (i + 1.06) / k, j / rows, (j + 1.05) / rows
                _slope(s, r.choice(("Rust iron", "Rust iron", "Zinc", m)), P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1))


def sawtooth(s, L, D, H, n, rise=3.3, m="Slate", wall="Brick soot", state=lambda i, k: "old", ends=(True, True), up=0.35, light="Works light"):
    """Teeth along x over 0..L by 0..D: each climbs to the right and drops as glass that looks toward +x. Gables stand at y 0 and y D."""
    p = L / n
    for i in range(n):
        a, b = i * p, (i + 1) * p
        sheets(s, m, (a, D - 0.2, H + 0.12), (a, 0.2, H + 0.12), (b - 0.12, 0.2, H + rise), (b - 0.12, D - 0.2, H + rise), 0.12 if m != "Slate" else 0.0)
        s.box("Zinc", b - 0.20, b + 0.08, 0.2, D - 0.2, H + rise - 0.03, H + rise + 0.05, "")          # the ridge
        s.box("Zinc", b - 0.10, b + 0.02, 0.2, D - 0.2, H - 0.1, H + 0.62, "bl")
        with s.turn(b - 0.02, 0.35, H + 0.62, 90):
            k = max(1, round((D - 0.7) / 3.4))
            w = (D - 0.7) / k
            for j in range(k):
                works_window(s, (j + 0.5) * w, 0, w - 0.14, rise - 0.68, 0, state(i, j), "Zinc", 0.0, (0.62, 0.86), light)
            for j in range(k + 1):
                s.box("Zinc", j * w - 0.07, j * w + 0.07, -0.05, 0.06, 0, rise - 0.68, "ktb")
        for q, y0, y1 in ((0, 0.0, 0.34), (1, D - 0.34, D)):
            if ends[q]:
                s.prism(wall, [(a, H - 0.01), (b, H - 0.01), (b, H + rise + up), (a, H + up)], y0, y1, ends=2, off=(1.3, 0, 0))
                y = (y0 + y1) / 2
                coping(s, (a + 0.02, y, H + up + 0.05), (b + 0.05, y, H + rise + up + 0.07))
                coping(s, (b - 0.2, y, H + rise + up + 0.10), (b + 0.16, y, H + rise + up + 0.10), 0.5, 0.18)


def monitor(s, W, L, H, rise=2.4, mw=3.4, mh=1.5, m="Corrugated", wall="Brick soot", state=lambda i, q: "old", gables=(True, True), over=0.25):
    """A low roof whose ridge runs along y, with a glazed lantern standing along it."""
    c, k = W / 2, rise / (W / 2)
    b = H + rise - k * mw / 2                                     # where the lantern stands
    for q in (-1, 1):
        x0, x1 = c + q * (c + over), c + q * mw / 2
        e = H - over * k + 0.08
        A, B, C_, D = (x0, L, e), (x0, 0, e), (x1, 0, b + 0.08), (x1, L, b + 0.08)
        sheets(s, m, *((A, B, C_, D) if q < 0 else (B, A, D, C_)))
        s.tube("Ironwork", [(x0 + q * 0.06, 0, e - 0.04), (x0 + q * 0.06, L, e - 0.04)], 0.075, 6, caps=True)
        ya = 0.9
        n = max(1, round((L - 2 * ya) / 3.2))
        w = (L - 2 * ya) / n
        with s.turn(x1, ya if q > 0 else L - ya, b + 0.08, 90 * q):
            s.box("Zinc", 0, L - 2 * ya, -0.02, 0.05, 0, 0.32, "kb")
            for i in range(n):
                works_window(s, (i + 0.5) * w, 0.32, w - 0.12, mh - 0.42, 0, state(i, q), "Zinc", 0.0, (0.62, 0.62))
            for i in range(n + 1):
                s.box("Zinc", i * w - 0.06, i * w + 0.06, -0.04, 0.06, 0.3, mh, "ktb")
    y0, y1, t = 0.9, L - 0.9, b + 0.08 + mh
    for q in (-1, 1):
        A, B, C_, D = (c + q * (mw / 2 + 0.3), y1 + 0.2, t - 0.06), (c + q * (mw / 2 + 0.3), y0 - 0.2, t - 0.06), (c, y0 - 0.2, t + 0.5), (c, y1 + 0.2, t + 0.5)
        sheets(s, m, *((A, B, C_, D) if q < 0 else (B, A, D, C_)))
    for y, f in ((y0, 1), (y1, -1)):
        s.prism(m, [(c - mw / 2, b), (c + mw / 2, b), (c + mw / 2, t), (c, t + 0.48), (c - mw / 2, t)], min(y, y + 0.06 * f), max(y, y + 0.06 * f), ends=2)
    s.tube("Zinc", [(c, y0 - 0.2, t + 0.52), (c, y1 + 0.2, t + 0.52)], 0.09, 6, caps=True)
    for i, (y, yy) in enumerate(((0.0, 0.34), (L - 0.34, L))):
        if gables[i]:
            g = [(0, H - 0.01), (W, H - 0.01), (W, H + 0.3), (c + mw / 2 + 0.2, b + 0.42), (c + mw / 2 + 0.2, b + 0.95), (c, b + 1.55), (c - mw / 2 - 0.2, b + 0.95), (c - mw / 2 - 0.2, b + 0.42), (0, H + 0.3)]
            s.prism(wall, g, y, yy, ends=2, off=(1.3, 0, 0))
            ym = (y + yy) / 2
            for p, q in zip(g[2:], g[3:]):
                if abs(p[0] - q[0]) > 0.1:
                    coping(s, (p[0], ym, p[1] + 0.05), (q[0], ym, q[1] + 0.05))


def tube_lamp(s, x, z, y=0.0, out=0.42, w=1.3, watts=150, dead=False):
    """A cold tube in a tin tray, on two brackets over a door."""
    for q in (-1, 1):
        s.tube("Ironwork", [(x + q * w * 0.36, y, z + 0.18), (x + q * w * 0.36, y - out, z + 0.10)], 0.016, 4)
    s.prism("Zinc", [(y - out - 0.12, z), (y - out + 0.12, z), (y - out + 0.05, z + 0.11), (y - out - 0.05, z + 0.11)], x - w / 2, x + w / 2, "x", ends=2)
    s.tube("Paint cream" if dead else "Street cold tube", [(x - w / 2 + 0.06, y - out, z - 0.035), (x + w / 2 - 0.06, y - out, z - 0.035)], 0.022, 6, caps=True)
    if not dead and watts:
        lamp(s, (x, y - out - 0.02, z - 0.12), CT.WHITE, watts, 0.25, "spot", (x, y - out - 0.5, z - 3), 165)


def shade_lamp(s, x, z, y=0.0, out=0.9, watts=220, color=None, bulb="Lantern mantle"):
    """An enamel shade on a swan neck."""
    s.box("Ironwork", x - 0.06, x + 0.06, y - 0.03, y, z - 0.12, z + 0.12, "k")
    c = y - out
    s.tube("Ironwork", [(x, y, z), (x, y - out * 0.35, z + 0.30), (x, y - out * 0.8, z + 0.36), (x, c, z + 0.24), (x, c, z + 0.10)], 0.018, 5)
    s.lathe("Paint dark", x, c, [(0.25, z - 0.14), (0.23, z - 0.09), (0.10, z + 0.02), (0.05, z + 0.12), (0.0, z + 0.13)], 12)
    s.lathe("Paint cream", x, c, [(0.0, z + 0.015), (0.09, z - 0.005), (0.235, z - 0.135)][::-1], 12)
    s.lathe(bulb, x, c, [(0.0, z - 0.13), (0.028, z - 0.11), (0.03, z - 0.06), (0.0, z - 0.03)], 6)
    lamp(s, (x, c, z - 0.18), color or CT.LANTERN, watts, 0.06, "spot", (x, c, z - 3), 150)


def flood(s, h=8.2, watts=900, color=None, heads=(-28, 24), lens="Street cold tube"):
    """A pole in a yard with enamel floods on a cross-arm, looking toward -Y."""
    s.lathe("Ironwork", 0, 0, [(0.17, 0), (0.17, 0.9), (0.12, 1.0), (0.10, h * 0.5), (0.085, h * 0.5 + 0.02), (0.07, h), (0.0, h + 0.03)], 9)
    strut(s, "Ironwork", (-0.75, -0.08, h - 0.35), (0.75, -0.08, h - 0.35), 0.07, 0.09, True)
    for x, yaw in zip((-0.6, 0.6), heads):
        with s.turn(x, -0.12, h - 0.28, yaw):
            P = [[(r * math.cos(a), -d * 0.80 + r * math.sin(a) * 0.6, -d * 0.6 - r * math.sin(a) * 0.80) for a in np.linspace(0, 2 * math.pi, 13)] for r, d in ((0.0, -0.10), (0.09, -0.08), (0.14, 0.06), (0.27, 0.28))]
            grid(s, "Zinc", P)
            c = np.array(P[3][:-1]).mean(0)
            v = [c + (np.array(p) - c) * 0.93 + np.array((0, 0.03, 0.02)) for p in P[3][:-1]] + [c + np.array((0, 0.03, 0.02))]
            s.add(lens, v, [((i + 1) % 12, i, 12, -1) for i in range(12)] + [(i, (i + 1) % 12, 12, -1) for i in range(12)])
            lamp(s, tuple(c + np.array((0, -0.16, -0.12))), color or CT.WHITE, watts, 0.16, "spot", (0, -7.0, -h), 128, "Yard flood")


def post_lamp(s, h=3.7, watts=560):
    """The old lamps of the towpath: a fluted iron post, a bracket, an enamel shade over the path. It leans toward -Y."""
    s.lathe("Ironwork", 0, 0, [(0.16, 0), (0.16, 0.10), (0.11, 0.18), (0.10, 0.62), (0.13, 0.68), (0.075, 0.78), (0.062, 1.5), (0.048, h - 0.5), (0.07, h - 0.47), (0.07, h - 0.40), (0.035, h - 0.36), (0.03, h - 0.08), (0.05, h - 0.04), (0.0, h + 0.10)], 9)
    s.tube("Ironwork", [(0, 0, h - 0.75), (0, -0.30, h - 0.60), (0, -0.52, h - 0.32), (0, -0.62, h + 0.10)], 0.012, 4)
    shade_lamp(s, 0, h - 0.18, 0.0, 0.72, watts)


def bulkhead(s, x, z, y=0.0, watts=120, color=None, up=False):
    """A caged round lamp bolted to a wall, for under bridges."""
    with s.turn(x, y, z):
        P = [[(r * math.cos(a), -d, r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)] for r, d in ((0.15, 0.0), (0.15, 0.05), (0.12, 0.07))]
        grid(s, "Ironwork", P)
        Q_ = [[(r * math.cos(a), -d, r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)] for r, d in ((0.12, 0.06), (0.09, 0.11), (0.0, 0.13))]
        grid(s, "Lantern mantle", Q_)
        for a in (0, 60, 120):
            c, q = 0.125 * math.cos(math.radians(a)), 0.125 * math.sin(math.radians(a))
            s.tube("Ironwork", [(-c, -0.06, -q), (-c * 0.7, -0.125, -q * 0.7), (0, -0.15, 0), (c * 0.7, -0.125, q * 0.7), (c, -0.06, q)], 0.007, 3)
        lamp(s, (0, -0.26, 0.0), color or CT.LANTERN, watts, 0.10, name="Bulkhead")


# ---------------------------------------------------------------- water's edge
def bollard(s, x, y, z=G, r=0.17, h=0.55, m="Ironwork"):
  with s.near(FAR):
    s.lathe(m, x, y, [(r * 1.5, z), (r * 1.5, z + 0.05), (r, z + 0.09), (r * 0.88, z + h * 0.6), (r * 1.25, z + h * 0.8), (r * 1.28, z + h * 0.92), (r * 0.8, z + h), (0.0, z + h + 0.03)], 12)


def mooring_ring(s, x, z, y=0.0):
    with s.near(40):
        s.box("Rust iron", x - 0.05, x + 0.05, y - 0.05, y, z - 0.03, z + 0.05, "k")
        s.tube("Rust iron", [(x + 0.10 * math.cos(a), y - 0.045 - 0.01 * math.sin(a), z - 0.09 + 0.10 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)[:-1]], 0.014, 4, closed=True)


def ladder(s, x, z0, z1, y=0.0, w=0.42, out=0.16, m="Rust iron", hoops=False, reach=80, over=0.0):
    """An iron ladder up a wall."""
    with s.near(FAR):
        for q in (-1, 1):
            s.box(m, x + q * w / 2 - 0.028, x + q * w / 2 + 0.028, y - out - 0.012, y - out + 0.012, z0, z1 + over, "tb")
    with s.near(reach):
        z = z0 + 0.2
        while z < z1 + over - 0.1:
            s.tube(m, [(x - w / 2, y - out, z), (x + w / 2, y - out, z)], 0.012, 4)
            z += 0.29
        z = z0 + 0.5
        while z < z1:
            for q in (-1, 1):
                s.box(m, x + q * w / 2 - 0.02, x + q * w / 2 + 0.02, y - out, y, z, z + 0.05, "k")
            z += 1.6
    if hoops:
        hoop = [(-w / 2, 0.0)] + [(0.34 * math.cos(math.pi - math.pi * i / 4), 0.36 + 0.34 * math.sin(math.pi * i / 4)) for i in range(5)] + [(w / 2, 0.0)]
        with s.near(110):
            z = z0 + 2.4
            while z < z1 + over:
                s.tube(m, [(x + a, y - out - b, z) for a, b in hoop], 0.012, 3)
                z += 0.95
            for a, b in hoop[2:5]:
                s.tube(m, [(x + a, y - out - b, z0 + 2.4), (x + a, y - out - b, z1 + over)], 0.010, 3)


def quay_wall(s, L, low=-3.2, fender=4.4, ladders=(), skip=(), m="Quay blocks"):
    """A dock wall 0..L whose face is y 0 and whose water is toward -Y: coping stone by stone, weed to the tide line, timber rubbing posts, rings. skip: [(x0, x1)] without posts."""
    r = s.rng
    top = G
    s.wall(m, 0, L, low, top - 0.30)
    s.box("Dressed stone", 0, L, 0.0, 0.50, top - 0.30, top + 0.004, "blr")
    x = 0.0
    while x < L - 0.02:
        n = min(r.uniform(0.95, 1.5), L - x)
        if L - x - n < 0.4:
            n = L - x
        q, o = r.uniform(-0.006, 0.006), r.uniform(-0.008, 0.012)
        with s.near(110):
          s.prism("Dressed stone", [(0.52, top - 0.32), (-0.06 + o, top - 0.32), (-0.06 + o, top - 0.05), (-0.035 + o, top + 0.012 + q), (0.0, top + 0.03 + q), (0.52, top + 0.028 + q)], x + 0.005, x + n - 0.005, "x", ends=2)
        x += n
    v = []                                                         # weed and slime up to where the tide leaves it
    n = max(2, round(L / 0.55))
    for i in range(n + 1):
        t = L * i / n
        v += [(t, -0.012, low), (t, -0.012, -1.42 + 0.16 * math.sin(t * 0.7) + r.uniform(-0.12, 0.16))]
    s.add("Quay weed", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)])
    if fender:
        k = max(1, round(L / fender))
        for i in range(k):
            x = (i + 0.5) * L / k + r.uniform(-0.2, 0.2)
            if any(a < x < b for a, b in skip) or any(abs(x - q) < 0.6 for q in ladders) or r.random() < 0.08:
                continue
            t = r.uniform(-0.02, 0.02)
            with s.near(130):
              s.prism("Old timber", [(x - 0.15, low), (x + 0.15, low), (x + 0.15 + t, top - 0.1), (x - 0.15 + t, top - 0.1)], -0.33, -0.02, ends=1)
              s.quad("Old timber", (x - 0.15, -0.33, top - 0.1), (x + 0.15, -0.33, top - 0.1), (x + 0.15, -0.02, top - 0.04), (x - 0.15, -0.02, top - 0.04))
            with s.near(60):
                for z in (top - 0.42, -1.1):
                    s.box("Rust iron", x - 0.19, x + 0.19, -0.345, 0, z, z + 0.09, "k")
    for x in ladders:
        ladder(s, x, low + 0.6, top + 0.02)
        with s.near(60):
            for q in (-0.21, 0.21):
                s.tube("Rust iron", [(x + q, -0.16, top - 0.1), (x + q, -0.12, top + 0.16), (x + q, 0.10, top + 0.20), (x + q, 0.34, top + 0.05), (x + q, 0.36, top - 0.02)], 0.016, 4)
    x = 2.0 + r.uniform(0, 2)
    while x < L - 1:
        mooring_ring(s, x, -0.35)
        x += r.uniform(5, 8)


def tyre(s, x, y, z, r=0.36):
    """An old tyre hung on a rope as a fender, flat to a wall at y (water toward -Y)."""
    P = []
    for a in np.linspace(0, 2 * math.pi, 15):
        c, q = math.cos(a), math.sin(a)
        P.append([(x + (r + 0.105 * math.cos(b)) * c, y - 0.13 + 0.10 * math.sin(b), z + (r + 0.105 * math.cos(b)) * q) for b in np.linspace(0, 2 * math.pi, 7)])
    grid(s, "Street rubber", P, True)
    with s.near(50):
        s.tube("Rope", [(x, y - 0.13, z + r * 0.8), (x, y - 0.10, G - 0.02), (x, y + 0.25, G + 0.05)], 0.014, 4)


# ---------------------------------------------------------------- cargo
def tins(nx=6, ny=5, layers=5, r=0.078, h=0.18, seed=0, gone=0.1, label="Hull plate"):
    """A pallet of bright tins, a paper between the layers. Returns its objects, standing at the origin."""
    s = F.Soup(f"tins{seed}")
    q = s.rng
    w, d = nx * r * 2.04, ny * r * 2.04
    for x in (-w / 2 + 0.05, 0, w / 2 - 0.05):
        s.box("Old timber", x - 0.05, x + 0.05, -d / 2, d / 2, 0, 0.09, "b")
    for i in range(5):
        y = -d / 2 + (i + 0.5) * d / 5
        s.box("Old timber", -w / 2, w / 2, y - d / 14, y + d / 14, 0.09, 0.115, "")
    z = 0.116
    e = r * 0.9
    s.box("Zinc", -w / 2 + e, w / 2 - e, -d / 2 + e, d / 2 - e, z, z + (layers - 1 if gone else layers) * (h + 0.006) - 0.02, "b")
    for k in range(layers):
        z0 = z + k * (h + 0.006)
        with s.near(110):
            if k:
                s.box("Old timber", -w / 2, w / 2, -d / 2, d / 2, z0 - 0.004, z0, "")
        for i in range(nx):
            for j in range(ny):
                last = k == layers - 1
                if not (i in (0, nx - 1) or j in (0, ny - 1) or last) or last and q.random() < gone * 3:
                    continue
                a, b = -w / 2 + (i + 0.5) * w / nx + q.uniform(-0.002, 0.002), -d / 2 + (j + 0.5) * d / ny + q.uniform(-0.002, 0.002)
                m = "Zinc" if q.random() < 0.93 else "Rust iron"
                with s.near(110):
                    s.lathe(label, a, b, [(r * 0.985, z0 + 0.025), (r * 0.985, z0 + h - 0.03)], 8) if m == "Zinc" and q.random() < 0.94 else None
                    s.lathe(m, a, b, [(r * 0.97, z0 + 0.001), (r * 0.97, z0 + h)] + ([(r * 0.9, z0 + h), (r * 0.88, z0 + h - 0.006), (0, z0 + h - 0.006)] if last else []), 8)
    return s.flush("Tins")


def barrel(s, x, y, z=G, r=0.29, h=0.88, m="Hull plate", lie=False, yaw=0.0):
    p = [(0, 0), (r, 0), (r, h * 0.32), (r + 0.014, h * 0.335), (r, h * 0.35), (r, h * 0.65), (r + 0.014, h * 0.665), (r, h * 0.68), (r, h), (r - 0.02, h), (r - 0.02, h - 0.02), (0, h - 0.02)]
    if not lie:
        with s.near(FAR):
            s.lathe(m, x, y, [(a, z + b) for a, b in p], 14)
    else:
        with s.turn(x, y, z, yaw):
            grid(s, m, [[(b - h / 2, a * math.cos(t), r + 0.014 + a * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 15)] for a, b in p])


def case(s, x, y, z, w, d, h, yaw=0.0, m="Old timber"):
    """A packing case with battens."""
    with s.turn(x, y, z, yaw):
        s.box(m, -w / 2, w / 2, -d / 2, d / 2, 0.06, h, "b")
        for a in (-w / 2 + 0.08, w / 2 - 0.08):
            s.box(m, a - 0.05, a + 0.05, -d / 2, d / 2, 0, 0.06, "t")
        with s.near(60):
            t = 0.022
            for y0, y1 in ((-d / 2 - t, -d / 2), (d / 2, d / 2 + t)):
                for a in (-w / 2, w / 2 - 0.09):
                    s.box(m, a, a + 0.09, y0, y1, 0.05, h, "b")
                for c in (h - 0.10, 0.05):
                    s.box(m, -w / 2 + 0.09, w / 2 - 0.09, y0, y1, c, c + 0.10, "lr")
            for x0, x1 in ((-w / 2 - t, -w / 2), (w / 2, w / 2 + t)):
                for a in (-d / 2, d / 2 - 0.09):
                    s.box(m, x0, x1, a, a + 0.09, 0.05, h, "b")


def sheeted(s, x, y, z, w, d, h, yaw=0.0, seed=1, m="Street sheeting"):
    """A stack under a sheet, roped down: the cloth sags between what it covers, rounds the edges and falls in folds to the ground."""
    r = np.random.default_rng(seed)
    c = 0.16                                                       # how round the corners of the stack are
    loop, corner = [], [(w / 2 - c, d / 2 - c, 0), (-w / 2 + c, d / 2 - c, 90), (-w / 2 + c, -d / 2 + c, 180), (w / 2 - c, -d / 2 + c, 270)]
    for (cx, cy, a0), (nx, ny, _) in zip(corner, corner[1:] + corner[:1]):
        for k in range(4):
            q = math.radians(a0 + 30 * k)
            loop.append((cx + c * math.cos(q), cy + c * math.sin(q), math.cos(q), math.sin(q)))
        q = math.radians(a0 + 90)
        l = math.hypot(nx - cx, ny - cy)
        n = max(2, round(l / 0.17))
        for k in range(1, n):
            loop.append((cx + (nx - cx) * k / n + c * math.cos(q), cy + (ny - cy) * k / n + c * math.sin(q), math.cos(q), math.sin(q)))
    n = len(loop)
    bump = r.uniform(-0.20, 0.03, (max(2, round(w / 0.75)) + 1, max(2, round(d / 0.75)) + 1))

    def top(px, py):
        u, v = (min(max(px / w + 0.5, 0), 1) * (bump.shape[0] - 1.001), min(max(py / d + 0.5, 0), 1) * (bump.shape[1] - 1.001))
        i, j = int(u), int(v)
        u, v = (k * k * (3 - 2 * k) for k in (u - i, v - j))
        return h + (bump[i, j] * (1 - u) + bump[i + 1, j] * u) * (1 - v) + (bump[i, j + 1] * (1 - u) + bump[i + 1, j + 1] * u) * v
    ph, k1, k2 = r.uniform(0, 6, 3), 2 * math.pi * max(4, round((w + d) * 2 / 0.62)) / n, 2 * math.pi * max(3, round((w + d) * 2 / 1.5)) / n
    fold = np.array([0.55 * (1 - abs(math.sin(i * k1 / 2 + ph[0] + 0.7 * math.sin(i * k2 + ph[1])))) ** 1.6 + 0.45 * (0.5 + 0.5 * math.sin(i * k2 + ph[2])) for i in range(n)])
    hem = r.uniform(0.0, 0.05, n) + 0.10 * (np.sin(np.arange(n) * k2 + ph[0]) > 0.55)
    rows = []
    for e in (0.0, 0.3, 0.58, 0.82, 0.94):
        rows.append([(p[0] * e, p[1] * e, top(p[0] * e, p[1] * e)) for p in loop])
    for e, drop in ((0.985, 0.025), (1.0, 0.085)):
        rows.append([(p[0] * e, p[1] * e, top(p[0], p[1]) - drop) for p in loop])
    for q in (0.22, 0.48, 0.74, 1.0):
        rows.append([(p[0] + p[2] * (0.02 + q * (0.03 + 0.17 * fold[i])), p[1] + p[3] * (0.02 + q * (0.03 + 0.17 * fold[i])), (top(p[0], p[1]) - 0.085) * (1 - q) + hem[i] * q) for i, p in enumerate(loop)])
    with s.turn(x, y, z, yaw):
        grid(s, m, [R + R[:1] for R in rows], False)
        with s.near(60):
            for a in np.linspace(-w / 2 + 0.45, w / 2 - 0.45, max(2, round(w / 1.2))):
                f = [min(rows[k], key=lambda p: abs(p[0] - a) + (0 if p[1] < 0 else 99)) for k in range(len(rows) - 1, 5, -1)]
                g = [min(rows[k], key=lambda p: abs(p[0] - a) + (0 if p[1] > 0 else 99)) for k in range(6, len(rows))]
                o = lambda p, q: (a, p[1] + 0.02 * q, p[2] + 0.012)
                s.tube("Rope", [o(p, -1) for p in f] + [(a, v, top(a, v) + 0.014) for v in np.linspace(-d / 2 + 0.15, d / 2 - 0.15, 5)] + [o(p, 1) for p in g], 0.011, 4)


def coil(s, x, y, z=G, r=0.40, turns=4.6, t=0.03):
    """A mooring line flaked down on itself."""
    n = int(turns * 13)
    s.tube("Rope", [(x + (r - 0.022 * (i // 13 % 3) + 0.012 * math.sin(i * 1.7)) * math.cos(i * 2 * math.pi / 13), y + (r - 0.022 * (i // 13 % 3) + 0.012 * math.cos(i * 2.3)) * math.sin(i * 2 * math.pi / 13), z + t + i / 13 * t * 1.5) for i in range(n)] + [(x + r + 0.35, y + 0.15, z + t), (x + r + 0.8, y - 0.1, z + t)], t, 6, caps=True)


# ---------------------------------------------------------------- for looking only
def look():
    """Water for the pictures, which the game draws itself, and DAY=1 for plain light to judge the modelling by. Neither is saved."""
    if not os.environ.get("SHOT"):
        return
    g = K.Graph("Backdrop water")
    n = g.node("Bump", {"Strength": 0.25, "Distance": 0.05, "Height": g.noise(2.2, 3, 0.5)}).outputs[0]
    g.surface(Base_Color=(0.004, 0.007, 0.008), Roughness=0.09, Normal=n)
    g.mat["layer"] = ""
    MATS["Backdrop water"] = dict(name="Backdrop water", kind="solid")
    o = K.lib.mesh([(-420, -260, WATER), (-100, -260, WATER), (-100, 176, WATER), (-420, 176, WATER)], [(0, 1, 2, 3)], g.mat, "Backdrop water")
    o["own"] = True
    o.data.uv_layers.new(name="Tile")
    if os.environ.get("DAY"):
        b = K.C.scene.world.node_tree.nodes["Background"]
        for l in list(b.inputs[0].links):
            K.C.scene.world.node_tree.links.remove(l)
        b.inputs[0].default_value, b.inputs[1].default_value = (0.75, 0.85, 1.0, 1), 1.6
        q = K.light("sun", (0, 0, 60), (1.0, 0.86, 0.7), 7, "night", size=0.02, name="Sun")
        q.rotation_euler = Vector((0.7, 0.8, -0.9) if os.environ["DAY"] == "1" else (-0.7, -0.6, -0.9)).to_track_quat("-Z", "Y").to_euler()


THRIFT = {"Tar roof": "Slate", "Stucco cream": "Dressed stone", "Paint colour": "Paint dark", "Concrete": "Dressed stone", "Street cast": "Ironwork", "Granite": "Granite kerb", "Brick buff": "Brick soot", "Street timber": "Old timber", "Street steel": "Zinc", "Steel": "Zinc", "Street concrete": "Dressed stone", "Chrome": "Zinc", "Black trim": "Paint dark", "Cabin": "Paint dark", "Car glass": "Window glass",
          "Headlamp": "Window glass", "Red lens": "Hull plate", "Brake lens": "Hull plate", "Amber lens": "Hull plate", "Traffic sheet": "Paint cream", "Tyre": "Street rubber", "Stucco red": "Brick soot", "Rope": "Street sheeting",
          "Crane paint": "Hull plate", "Street bark dark": "Street bark", "Street earth": "Street bark"}


def far(objs, m=FAR):
    """Kit pieces that come without a reach."""
    for o in objs or ():
        if not o.get("reach"):
            o["reach"] = m
    return objs


def thin(book):
    """Give a reach to kit meshes that have none: {start of the object's name: metres}."""
    for o in K.C.scene.objects:
        if o.type == "MESH" and not o.get("reach"):
            for k, m in book.items():
                if o.name.startswith(k):
                    o["reach"] = m


def thrift(more={}, keep=()):
    """Forty surfaces are all a block may have: the ones nobody could tell apart become one, and the unused are forgotten."""
    swap = {k: v for k, v in {**THRIFT, **more}.items() if k not in keep}
    used = set()
    for o in K.C.scene.objects:
        if o.type == "MESH":
            for i, m in enumerate(o.data.materials):
                if m and m.name in swap:
                    F.M(swap[m.name])
                    o.data.materials[i] = bpy.data.materials[swap[m.name]]
            used |= {m.name for m in o.data.materials if m}
    for k in [k for k in MATS if k not in used]:
        del MATS[k]


def split(most=3.0):
    """Cut big faces up. The bake asks of every triangle whether it can be seen, at two spots only, and throws a long wall away if a pier stands before both."""
    import bmesh
    for o in K.C.scene.objects:
        if o.type != "MESH" or o.get("ground") or o.name.startswith("Backdrop") or len(o.modifiers):
            continue
        road = {i for i, m in enumerate(o.data.materials) if m and MATS.get(m.name, {}).get("kind") in ("road", "glass", "glow", "cut", "rooms")}
        big = lambda q: q.material_index not in road and q.calc_area() > most
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for _ in range(9):
            q = [f for f in bm.faces if big(f)]
            if not q:
                break
            if any(len(f.verts) > 3 for f in q):
                q = [f for f in bmesh.ops.triangulate(bm, faces=[f for f in q if len(f.verts) > 3])["faces"]] + [f for f in q if f.is_valid and len(f.verts) == 3]
                q = [f for f in set(q) if big(f)]
            e = {max(f.edges, key=lambda e: e.calc_length()) for f in q}
            if not e:
                break
            bmesh.ops.subdivide_edges(bm, edges=list(e), cuts=1)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) == 4 and any(not l.is_convex or abs(l.calc_angle() - math.pi) < 1e-3 for l in f.loops)])
        bm.to_mesh(o.data)
        bm.free()


def tally():
    """Triangles by reach, and the names of the surfaces."""
    n, own, names = {}, 0, set()
    for o in K.C.scene.objects:
        if o.type != "MESH" or o.name.startswith("Backdrop"):
            continue
        k = int(o.get("reach", 0))
        c = np.empty(len(o.data.polygons), np.int32)
        o.data.polygons.foreach_get("loop_total", c)
        t = int((c - 2).sum())
        n[k] = n.get(k, 0) + t
        own += t if o.get("ground") else 0
        names |= {m.name for m in o.data.materials}
    fine = sum(v for k, v in n.items() if k)
    print("TALLY no reach", n.get(0, 0), "of it plan ground", own, "| with reach", fine, "| all", fine + n.get(0, 0), "| materials", len(names), "| lights", sum(o.type == "LIGHT" and not o.name.startswith("Backdrop") for o in K.C.scene.objects), flush=True)
    print("SURFACES", sorted(names), flush=True)
    by = {}
    for o in K.C.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop"):
            c = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("loop_total", c)
            k = (o.name.split(".")[0], int(o.get("reach", 0))); by[k] = by.get(k, 0) + int((c - 2).sum())
    print("HEAVY", sorted(((v, *k) for k, v in by.items()), reverse=True)[:26], flush=True)
