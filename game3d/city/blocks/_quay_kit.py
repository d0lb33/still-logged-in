"""What the two waterfront blocks (quay, ferry) share: small-part tools with street paint and the blocks' own sheet of signs, wet quay walls with weed, ladders, rings and
fenders, boats and their gear, and the far side of the bay. Everything goes into one Soup, Q, and comes out with done().

add(m, piece, ...)   m is a material of the facade kit or of the block, "paint:green" for old street paint, or "cell:c_rope" for a plain patch of the sheet.
pic(name, corners)   a picture of the sheet on four corners, from bottom left, anticlockwise as you look at it.      sign(name, x, y, z, w, h, yaw) a painted board."""
import math
import os
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _quay_art as SIGNS
import city as CT
import facade as F
import kit as K
import street as S
from city import G, block, glass, glow, kelvin, light, mat, meta
from lib import mesh

Q = F.Soup(41)
rng = random.Random(1926)
SEA, TOP = -1.7, G + 0.04               # water, and the top of the coping along it
sheet_ = [""]
IRON, RUST, WHITE_, TIMBER, SLAT, STONE, DRESSED, BRICK, PANE, LEAD, DARK = "paint:black", "Ironwork", "Paint cream", "Sea timber", "Street timber", "Harbour stone", "Dressed stone", "Brick red", "Window glass", "Zinc", "cell:c_dark"
RX, RY = (lambda a: Matrix.Rotation(a, 4, "X")), (lambda a: Matrix.Rotation(a, 4, "Y"))


def start(sheet):
    sheet_[0] = sheet
    if "Rooms" in bpy.data.materials and "Rooms" not in K.MATS:               # a neighbour's, loaded for the picture: ours must not get mixed up with it
        bpy.data.materials["Rooms"].name = "Rooms next door"
    mat("Harbour sheet " + sheet, color=(0.9, 0.9, 0.9), rough=0.4, image=K.ART / f"city_{sheet}.png", coat=0.35, dirt=0.35, stain=0.2)
    mat("Harbour cut-outs " + sheet, color=(0.9, 0.9, 0.9), rough=0.7, image=K.ART / f"city_{sheet}.png", cutout=True, dirt=0.0, stain=0.2)
    mat("Harbour stone", "concrete_wall_007", 2.1, (0.082, 0.078, 0.071), (0.08, 0.6), normal=2.2, coat=0.35, dirt=0.6, wear=0.2, stain=0.6, stain_scale=0.9, low=0.3)
    mat("Harbour weed", "concrete_moss", 1.3, (0.020, 0.029, 0.011), (0.10, 0.6), normal=2.4, coat=0.5, dirt=0.4, stain=0.6, stain_scale=1.3)
    mat("Sea timber", "weathered_planks", 1.7, (0.062, 0.051, 0.040), (0.15, 0.85), normal=1.5, coat=0.3, dirt=0.5, wear=0.25, stain=0.45, stain_scale=1.1, low=0.2)
    glow("Red lamp", (1.0, 0.045, 0.02), 55, "night"); glow("Green lamp", (0.04, 1.0, 0.35), 40, "night"); glow("Deck lamp", kelvin(2900), 60, "night"); glow("Far lamp", kelvin(2300), 11, "night")
    mat("Far shore", None, 1, (0.0035, 0.0045, 0.0055), 0.9, dirt=0, stain=0.3, stain_scale=0.05)
    for n in ("paint", "wood"):
        S.M(n)


def upto(metres):
    """Everything the function makes is only drawn that near."""
    def wrap(f):
        def g(*a, **k):
            with Q.near(metres):
                return f(*a, **k)
        return g
    return wrap


# ---------------------------------------------------------------- shapes: each gives (vertices, faces)
def cube(x0, x1, y0, y1, z0, z1):
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    return [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]


def cham(x0, x1, y0, y1, z0, z1, c=0.01):
    """A box with every edge taken off."""
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    c = min(c, (x1 - x0) * 0.45, (y1 - y0) * 0.45, (z1 - z0) * 0.45)
    lo, hi = np.array((x0, y0, z0)), np.array((x1, y1, z1))
    v, at = [], {}
    for i in range(8):
        s = np.array([(i >> a) & 1 for a in range(3)])
        p = np.where(s, hi, lo)
        for a in range(3):                                   # the vertex that lies in the face looking along a
            q = p + np.where(s, -c, c); q[a] = p[a]
            at[i, a] = len(v); v.append(tuple(q))
    f = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        for s in (0, 1):
            w = [s << a | i << b | j << d for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
            q = tuple(at[i, a] for i in w); f.append(q if s else q[::-1])
        for i in (0, 1):                                     # the four bevels that run along a
            for j in (0, 1):
                p, r = i << b | j << d, i << b | j << d | 1 << a
                q = (at[p, b], at[p, d], at[r, d], at[r, b]); f.append(q if i == j else q[::-1])
    for i in range(8):
        n = sum((i >> a) & 1 for a in range(3)); q = (at[i, 0], at[i, 1], at[i, 2]); f.append(q if n % 2 else q[::-1])
    return v, f


class Round(list):
    """Corners of something turned or drawn, so that wood grain goes round it."""


def rod(pts, r, n=6, loop=False, taper=None):
    pts = [Vector(p) for p in pts]
    k, v, f = len(pts), [], []
    a = pts[1] - pts[0]
    s = a.cross(Vector((0.31, 0.17, 0.93)))
    s = (s if s.length > 1e-4 else a.cross(Vector((1, 0, 0)))).normalized()
    for i, p in enumerate(pts):
        a = ((pts[(i + 1) % k] - pts[i - 1]) if loop else (pts[min(k - 1, i + 1)] - pts[max(0, i - 1)])).normalized()
        s = (s - a * s.dot(a)).normalized()
        t = a.cross(s)
        q = r * (taper[i] if taper else 1)
        v += [tuple(p + (s * math.cos(b) + t * math.sin(b)) * q) for b in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    for i in range(1, k + (1 if loop else 0)):
        a_, b_ = (i - 1) * n, (i % k) * n
        f += [(a_ + j, a_ + (j + 1) % n, b_ + (j + 1) % n, b_ + j) for j in range(n)]
    if not loop:
        f += [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))]
    return Round(v), f


def bar(p, q, w, d=None, up=(0, 0, 1)):
    d = d or w
    p, q, u = Vector(p), Vector(q), Vector(up)
    a = (q - p).normalized()
    if abs(a.dot(u)) > 0.98:
        u = Vector((1, 0, 0))
    s = a.cross(u).normalized()
    t = s.cross(a)
    return [tuple(c + s * (i * w / 2) + t * (j * d / 2)) for c in (p, q) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def turned(profile, loc, n=16, tilt=None):
    m = Matrix.Translation(loc) @ (tilt or Matrix.Identity(4))
    v = [tuple(m @ Vector((r * math.cos(a), r * math.sin(a), z))) for r, z in profile for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    return Round(v), [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]


def sag(a, b, drop, n=14):
    a, b = Vector(a), Vector(b)
    return [tuple(a.lerp(b, t) - Vector((0, 0, drop * (1 - (2 * t - 1) ** 2)))) for t in np.linspace(0, 1, n)]


def ring(c, R, r, axis="y", n=20, m=7):
    """A hoop lying across an axis: a tyre, a lifebuoy, an eye."""
    a, b = {"y": ((1, 0, 0), (0, 0, 1)), "x": ((0, 1, 0), (0, 0, 1)), "z": ((1, 0, 0), (0, 1, 0))}[axis]
    a, b, c = Vector(a), Vector(b), Vector(c)
    return rod([c + a * R * math.cos(t) + b * R * math.sin(t) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)], r, m, True)


def quad(a, b, c, d):
    return [a, b, c, d], [(0, 1, 2, 3)]


def chain(a, b, drop, r=0.0055, link=0.052):
    pts = [Vector(p) for p in sag(a, b, drop, 60)]
    run, k, out = 0.0, 0, []
    for p, q in zip(pts, pts[1:]):
        run += (q - p).length
        if run >= link * 0.74:
            run, d = 0.0, (q - p).normalized()
            side = d.cross(Vector((0, 0, 1))).normalized() if k % 2 else d.cross(d.cross(Vector((0, 0, 1)))).normalized()
            out.append(rod([p + d * (link / 2 - 0.012) * math.cos(t) + side * 0.014 * math.sin(t) for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)], r, 3, True)); k += 1
    return out


# ---------------------------------------------------------------- into the soup
def _faces(f):
    out = []
    for q in f:
        if len(q) == 3:
            out.append((*q, -1))
        elif len(q) == 4:
            out.append(tuple(q))
        else:
            out += [(q[0], q[i], q[i + 1], -1) for i in range(1, len(q) - 1)]
    return np.array(out, np.int64)


def _corner(v, f):
    """Corners of each face, and which way it looks."""
    p = v[np.where(f < 0, f[:, :1], f)]
    tri = f[:, 3] < 0
    n = np.where(tri[:, None], np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]))
    return p, n


def _patch(p, n, r, span):
    """Lay a part on a patch of the sheet, each face from the side it looks to."""
    ax = np.abs(n).argmax(1)
    uv = np.zeros((*p.shape[:2], 2), np.float32)
    for a, pr in ((0, (1, 2)), (1, (0, 2)), (2, (0, 1))):
        k = ax == a
        if k.any():
            q = p[k][..., pr]; lo, hi = q.reshape(-1, 2).min(0), q.reshape(-1, 2).max(0)
            s = np.maximum((hi - lo) / span, 1e-6); f = min(1.0, 0.94 / s.max())
            off = [0.03 + rng.random() * max(0.0, 0.94 - t * f) for t in s]
            uv[k] = (q - lo) / span * f + off
    return uv * (r[2] - r[0], r[3] - r[1]) + (r[0], r[1])


def _grain(v, p, n, turned_=False):
    """Lay a piece of timber on one plank of the scan, its grain along the piece, as sawn."""
    c = v.mean(0); a = np.linalg.svd(v - c, full_matrices=False)[2][0]
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    q = p - c; y = q @ a; start = rng.random()
    if turned_:
        s = np.cross(a, (0.3, 0.5, 0.81)); s /= np.linalg.norm(s); t = np.cross(a, s)
        th = np.arctan2(q @ t, q @ s); th = np.where(th - th[:, :1] > math.pi, th - 2 * math.pi, np.where(th - th[:, :1] < -math.pi, th + 2 * math.pi, th))
        r = np.linalg.norm(q - y[..., None] * a, axis=2).max()
        return np.stack([th * max(r, 0.04) / 1.7 + start, y / 1.7 + start], 2)
    al = a - n * (n @ a)[:, None]; end = np.linalg.norm(al, axis=1) < 0.4
    al = np.where(end[:, None], np.roll(n, 1, 1) + 1e-3, al); al /= np.linalg.norm(al, axis=1, keepdims=True); s = np.cross(n, al)
    x = np.einsum("nkj,nj->nk", q, s); w = x.max(1, keepdims=True) - x.min(1, keepdims=True); x = x - x.min(1, keepdims=True)
    k = rng.randrange(8)
    return np.stack([np.where(w < 0.45, 0.061 + 0.1113 * (k + 0.06 + 0.88 * x / np.maximum(w, 0.10)), x / 1.7 + start), np.where(end[:, None], 0.1, y / 1.7) + start], 2)


def add(m, *pieces, span=0.8):
    for v, f in pieces:
        turned_ = isinstance(v, Round)
        v, f = np.asarray([tuple(p) for p in v], float), _faces(f)
        if m == TIMBER:
            Q.add(m, v, f, uv=_grain(v, *_corner(v, f), turned_))
        elif m.startswith("net:"):                           # nets are dull; the rest of the sheet is paint
            Q.add("Harbour cut-outs " + sheet_[0], v, f, uv=_patch(*_corner(v, f), SIGNS.place(sheet_[0], m[4:], 4), span))
        elif m.startswith("paint:"):
            p, n = _corner(v, f)
            Q.add("Street paint", v, f, uv=S._uv(p.reshape(-1, 3), np.repeat(n, 4, 0), "~" + m, rng.random()))
        elif m == "cell:c_rope":                             # the lay of the rope runs along it
            p, _ = _corner(v, f); r = SIGNS.place(sheet_[0], "c_rope")
            a, b = np.linalg.norm(p[:, 1] - p[:, 0], axis=1), np.linalg.norm(p[:, 2] - p[:, 1], axis=1)
            u, w = np.clip(a / 0.09, 0, 1), np.clip(b / 0.09, 0, 1); z = np.zeros_like(u)
            Q.add("Harbour sheet " + sheet_[0], v, f, uv=np.stack([np.stack(q, 1) for q in ((z, z), (u, z), (u, w), (z, w))], 1) * (r[2] - r[0], r[3] - r[1]) + (r[0], r[1]))
        elif m.startswith("cell:"):
            Q.add("Harbour sheet " + sheet_[0], v, f, uv=_patch(*_corner(v, f), SIGNS.place(sheet_[0], m[5:], 4), span))
        else:
            Q.add(m, v, f)


def box(m, *a, c=0.01):
    add(m, cham(*a, c=c) if c else cube(*a))


def pic(name, corners, part=(0, 0, 1, 1), cut=False):
    r = SIGNS.place(sheet_[0], name)
    w, h = r[2] - r[0], r[3] - r[1]
    l, b, r_, t = r[0] + part[0] * w, r[1] + part[1] * h, r[0] + part[2] * w, r[1] + part[3] * h
    Q.add("Harbour cut-outs " + sheet_[0] if cut else "Harbour sheet " + sheet_[0], corners, ((0, 1, 2, 3),), uv=(((l, b), (r_, b), (r_, t), (l, t)),))


def sign(name, x, y, z, w, h, yaw=0.0, thick=0.024, back="paint:cream", frame=None, both=False):
    """A painted board, bottom middle of its face at x, y, z, looking to -Y before it is turned. frame: a moulding round it."""
    with Q.turn(x, y, z, yaw):
        box(back, -w / 2 - 0.008, w / 2 + 0.008, 0.001, thick, -0.008, h + 0.008, c=0.004)
        pic(name, ((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)))
        if both:
            pic(name, ((w / 2, thick + 0.001, 0), (-w / 2, thick + 0.001, 0), (-w / 2, thick + 0.001, h), (w / 2, thick + 0.001, h)))
        if frame:
            t = 0.035
            for a in ((-w / 2 - t, w / 2 + t, -0.022, thick, -t, 0.004), (-w / 2 - t, w / 2 + t, -0.022, thick, h - 0.004, h + t), (-w / 2 - t, -w / 2 + 0.004, -0.022, thick, 0, h), (w / 2 - 0.004, w / 2 + t, -0.022, thick, 0, h)):
                box(frame, *a, c=0.008)


def done(name="Harbour"):
    return Q.flush(name)


def seen_water():
    """The game draws the sea. This is only for looking at pictures here, and is never saved with a block."""
    if os.environ.get("SAVE", "1") == "0":
        m = mat("Look-only water", "../art/quay_water", 14.0, (0.0025, 0.0055, 0.0065), (0.03, 0.13), normal=0.7, dirt=0, stain=0)
        mesh([(-700, -900, SEA), (700, -900, SEA), (700, -27.7, SEA), (-700, -27.7, SEA)], [(0, 1, 2, 3)], m, "Backdrop sea")


# ---------------------------------------------------------------- walls to build on, as in the story's quay
class Wall:
    """An upright face to build on. s runs along it, left to right as you look at it; o is out toward you."""
    def __init__(w, x, y, face):
        w.o = Vector((x, y, 0))
        w.n = Vector({"+y": (0, 1, 0), "-y": (0, -1, 0), "+x": (1, 0, 0), "-x": (-1, 0, 0)}[face])
        w.u = Vector((-w.n.y, w.n.x, 0))

    def p(w, s, o, z):
        return tuple(w.o + w.u * s + w.n * o + Vector((0, 0, z)))

    def block(w, m, s0, s1, o0, o1, z0, z1, c=0.0):
        v, f = cham(s0, s1, -o1, -o0, z0, z1, c) if c else cube(s0, s1, -o1, -o0, z0, z1)
        add(m, ([w.p(a, -b, c_) for a, b, c_ in v], f))

    def sheet(w, m, s0, s1, o, z0, z1):
        add(m, quad(w.p(s0, o, z0), w.p(s1, o, z0), w.p(s1, o, z1), w.p(s0, o, z1)))

    def room(w, kind, s0, s1, o, z0, z1, level=1.0, pick=None, room_w=3.6, sill=0.85):
        with Q.turn(*w.p((s0 + s1) / 2, o, z0), math.degrees(math.atan2(w.u.y, w.u.x))):
            Q.pane(0, 0, 0, s1 - s0, z1 - z0, kind, level, pick, sill, room_w)

    def face(w, m, s0, s1, z0, z1, holes=(), deep=0.16, side=None):
        S_ = sorted({s0, s1, *[min(max(v, s0), s1) for h in holes for v in h[:2]]})
        Z = sorted({z0, z1, *[min(max(v, z0), z1) for h in holes for v in h[2:4]]})
        for a, b in zip(S_, S_[1:]):
            for c, d in zip(Z, Z[1:]):
                if not any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in holes):
                    Q.add(m, [w.p(a, 0, c), w.p(b, 0, c), w.p(b, 0, d), w.p(a, 0, d)], ((0, 1, 2, 3),), off=(0, 0, 0))
        for a, b, c, d in [h[:4] for h in holes]:
            q = [(a, c), (b, c), (b, d), (a, d)]
            add(side or m, ([w.p(s, o, z) for s, z in q for o in (0, -deep)], [(2 * i, 2 * i + 1, 2 * ((i + 1) % 4) + 1, 2 * ((i + 1) % 4)) for i in range(4)]))

    def sash(w, s0, s1, z0, z1, lit=None, deep=0.16, bars=1, frame=WHITE_, plain=False, head=DRESSED, sill=DRESSED, blind=True):
        """A sash window in a hole. lit: None, or how bright the room behind it is."""
        h, mid = z1 - z0, (z0 + z1) / 2
        o = -deep + 0.03
        for a, b in ((s0, s0 + 0.055), (s1 - 0.055, s1)):
            w.block(frame, a, b, o - 0.05, o + 0.02, z0, z1)
        for a, b, k in ((z0, z0 + 0.085, 0.0), (mid - 0.022, mid + 0.022, 0.012), (z1 - 0.06, z1, 0.02)):
            w.block(frame, s0 + 0.05, s1 - 0.05, o - 0.05 + k, o + k, a, b)
        with Q.near(70):
            for k in range(bars):
                c = s0 + (s1 - s0) * (k + 1) / (bars + 1)
                w.block(frame, c - 0.011, c + 0.011, o - 0.04, o - 0.008, z0 + 0.08, z1 - 0.05)
            if not plain:
                for c in (z0 + 0.085 + (mid - z0) * 0.46, mid + (z1 - mid) * 0.48):
                    w.block(frame, s0 + 0.05, s1 - 0.05, o - 0.04, o - 0.010, c - 0.010, c + 0.010)
        w.sheet(PANE, s0 + 0.05, s1 - 0.05, o - 0.028, z0 + 0.06, z1 - 0.04)
        if sill:
            w.block(sill, s0 - 0.09, s1 + 0.09, -deep + 0.02, 0.075, z0 - 0.095, z0, 0.012)
        if head:
            w.block(head, s0 - 0.12, s1 + 0.12, -0.02, 0.025, z1, z1 + 0.20)
        w.room("home", s0, s1, -deep - 0.10, z0, z1, lit or 0.0)
        if lit and blind:                                    # curtains that were never quite drawn
            for q, e in ((s0 - 0.02, s0 + (s1 - s0) * 0.26), (s1 + 0.02, s1 - (s1 - s0) * 0.3)):
                n = 8; v = [w.p(q + (e - q) * i / n * (1 - 0.1 * math.sin(math.pi * j / 3)), -deep - 0.05 - 0.018 * math.sin(i * 1.9 + j * 0.2), z1 - h * j / 3) for j in range(4) for i in range(n + 1)]
                add("Curtain lit", (v, [(j * 9 + i, j * 9 + i + 1, j * 9 + i + 10, j * 9 + i + 9) for j in range(3) for i in range(n)]))

    def crown(w, m, s0, s1, z, out=0.32):
        for a, b, o in ((0, 0.07, 0.10), (0.07, 0.13, 0.17), (0.13, 0.24, 0.72), (0.24, 0.31, 1.0)):
            w.block(m, s0, s1, -0.02, out * o, z + a, z + b, 0.012)
        n = int((s1 - s0) / 0.42)
        for i in range(n):
            c = s0 + (i + 0.5) * (s1 - s0) / n
            w.block(m, c - 0.05, c + 0.05, 0.0, out * 0.62, z, z + 0.13)


# ---------------------------------------------------------------- quay walls: modelled along +x with the water on the -Y side; the face is y = 0
def quay_wall(length, top=G - 0.20, coping=True, seed=0, gaps=()):
    """Big wet blocks down to z -3, weed from the high-water line. gaps: stretches (a, b) of the coping left out."""
    r = random.Random(seed)
    z = top
    while z > -2.95:
        h = min(r.choice((0.46, 0.50, 0.54)), z + 3.0)
        if z - h < -2.8:
            h = z + 3.0
        x = -r.uniform(0, 0.9)
        while x < length:
            w = r.uniform(1.15, 1.85); a, b = max(0, x + 0.005), min(length, x + w - 0.005)
            if b - a > 0.05:
                Q.block("Harbour weed" if z - h * 0.5 < -1.0 else STONE, a, b, -r.uniform(0.0, 0.018), 0.10, z - h + 0.006, z - 0.004, c=0.028, skip="blrt")
            x += w
        z -= h
    Q.quad(STONE, (0, 0.045, -3), (length, 0.045, -3), (length, 0.045, top), (0, 0.045, top))
    x = 0.0                                                  # the weed hangs over the stones above it in tongues
    while x < length:
        n = 7; e = min(length, x + r.uniform(0.5, 1.1))
        v = [(x + (e - x) * i / n, -0.034 + 0.008 * math.sin(i * 2.1), -1.12) for i in range(n + 1)] + [(x + (e - x) * i / n, -0.030, -0.98 + (r.uniform(0.02, 0.34) if i % 2 else r.uniform(-0.04, 0.10))) for i in range(n + 1)]
        Q.add("Harbour weed", v, [(i, i + 1, i + n + 2, i + n + 1) for i in range(n)])
        x = e if e < length else length + 1
    if coping:
        x = 0.0
        while x < length - 0.05:
            w = min(r.uniform(1.0, 1.6), length - x)
            if length - x - w < 0.4:
                w = length - x
            if not any(a < x + w / 2 < b for a, b in gaps):
                add(STONE, cham(x + 0.004, x + w - 0.004, -0.07, 0.52 + r.uniform(-0.02, 0.02), top - 0.02, TOP + r.uniform(-0.004, 0.004), 0.022))
            x += w


@upto(90)
def ladder(x, top=0.85):
    """Iron, let into the wall; its hoops come up over the edge."""
    for s in (-0.21, 0.21):
        add(IRON, rod([(x + s, -0.17, -2.9), (x + s, -0.17, TOP + 0.02), (x + s, -0.13, TOP + top * 0.75), (x + s, 0.05, TOP + top), (x + s, 0.26, TOP + top * 0.72), (x + s, 0.30, TOP - 0.01)], 0.021, 7))
        for z in (-1.9, -0.9, -0.05):
            add(RUST, bar((x + s, -0.17, z), (x + s, 0.02, z), 0.045, 0.014))
    add(RUST, *[rod([(x - 0.21, -0.17, z), (x + 0.21, -0.17, z)], 0.0125, 6) for z in np.arange(-2.7, TOP, 0.29)])


def wall_ring(x, z=-0.42):
    with Q.near(60):
        box(RUST, x - 0.08, x + 0.08, -0.035, 0.0, z, z + 0.16, c=0.01)
        add(RUST, rod([(x - 0.03, -0.02, z + 0.12), (x, -0.075, z + 0.12), (x + 0.03, -0.02, z + 0.12)], 0.014, 5), ring((x, -0.075, z - 0.02), 0.13, 0.014, "y", 18, 6))


@upto(85)
def tyre(x, y, z, R=0.31, axis="y", rope=0.7):
    add("cell:c_rubber", ring((x, y, z), R, 0.105 * R / 0.31, axis, 20, 8))
    if rope:
        add("cell:c_rope", *[rod([(x + (s if axis == "y" else 0), y + (s if axis == "x" else 0), z + R * 0.8), (x + (s * 1.3 if axis == "y" else 0), y + (s * 1.3 if axis == "x" else 0), z + R + rope)], 0.013, 5) for s in (-0.07, 0.07)])


@upto(150)
def fender_pile(x, y=-0.17, top=G + 0.35, r=0.15, low=-3.0, cap=True, lean=0.0):
    add(TIMBER, rod([(x, y, low), (x + lean, y, top)], r, 10))
    if cap:
        add(RUST, turned([(r + 0.015, -0.06), (r + 0.012, 0.015), (0.0001, 0.05)], (x + lean, y, top), 10))
    Q.lathe("Harbour weed", x, y, [(r + 0.012, low), (r + 0.016, -1.0), (r + 0.006, -0.82 + rng.uniform(-0.05, 0.1))], 10)


@upto(110)
def mooring(x, y, z=TOP):
    add(IRON, turned([(0.23, 0.0), (0.23, 0.03), (0.165, 0.05), (0.135, 0.12), (0.125, 0.26), (0.15, 0.33), (0.205, 0.365), (0.215, 0.395), (0.19, 0.425), (0.0001, 0.445)], (x, y, z), 20))


@upto(110)
def bitts(x, y, z=TOP, yaw=0.0):
    """A pair of iron posts on one plate."""
    with Q.turn(x, y, z, yaw):
        box(IRON, -0.46, 0.46, -0.17, 0.17, 0, 0.04, c=0.012)
        for s in (-0.25, 0.25):
            add(IRON, turned([(0.115, 0.03), (0.10, 0.07), (0.10, 0.40), (0.135, 0.42), (0.135, 0.46), (0.09, 0.485), (0.0001, 0.49)], (s, 0, 0), 16))


@upto(100)
def line(a, b, drop, r=0.016, turns=None):
    """A mooring line, with a few turns round the bollard at b."""
    add("cell:c_rope", rod(sag(a, b, drop, 16), r, 5))
    if turns:
        add("cell:c_rope", *[rod([(b[0] + turns * math.cos(t), b[1] + turns * math.sin(t), b[2] - 0.03 + 0.028 * k) for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)], r, 5, True) for k in range(3)])


# ---------------------------------------------------------------- what lies about on a fishing quay
def pot(M_):
    """A wire trap: 0.92 x 0.54 x 0.34."""
    L, D, H = 0.46, 0.27, 0.34
    T = lambda x, y, z: tuple(M_ @ Vector((x, y, z)))
    big, small = [], []
    for z in (0, H):
        big += [bar(T(-L, s * D, z), T(L, s * D, z), 0.013) for s in (-1, 1)] + [bar(T(s * L, -D, z), T(s * L, D, z), 0.013) for s in (-1, 1)]
    big += [bar(T(s * L, q * D, 0), T(s * L, q * D, H), 0.013) for s in (-1, 1) for q in (-1, 1)]
    for k in range(1, 9):
        x = -L + 2 * L * k / 9
        small += [bar(T(x, s * D, 0), T(x, s * D, H), 0.005) for s in (-1, 1)] + [bar(T(x, -D, H), T(x, D, H), 0.005)]
    for k in range(1, 4):
        z = H * k / 4
        small += [bar(T(-L, s * D, z), T(L, s * D, z), 0.005) for s in (-1, 1)] + [bar(T(s * L, -D, z), T(s * L, D, z), 0.005) for s in (-1, 1)]
    for k in range(1, 5):
        y = -D + 2 * D * k / 5
        small += [bar(T(-L, y, H), T(L, y, H), 0.005)] + [bar(T(s * L, y, 0), T(s * L, y, H), 0.005) for s in (-1, 1)]
    add("cell:c_trap", *big)
    with Q.near(26):
        add("cell:c_trap", *small)
    # the netting inside keeps it from looking empty from far off
    add("net:c_netgreen", quad(T(-L * 0.5, -D * 0.96, 0.02), T(-L * 0.2, D * 0.96, 0.02), T(-L * 0.2, D * 0.96, H * 0.95), T(-L * 0.5, -D * 0.96, H * 0.95)), quad(T(L * 0.6, -D * 0.96, 0.02), T(L * 0.2, D * 0.96, 0.02), T(L * 0.2, D * 0.96, H * 0.95), T(L * 0.6, -D * 0.96, H * 0.95)))


@upto(80)
def traps(x, y, z, rows, seed, yaw=0.0):
    r = random.Random(seed)
    for k in range(rows):
        for j in range(2 if k < rows - 1 else 1):
            pot(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Translation((r.uniform(-0.03, 0.03) + (0.18 if k == rows - 1 else 0), (j - 0.5) * 0.60 * (1 if k < rows - 1 else 0.2), k * 0.352)) @ Matrix.Rotation(r.uniform(-0.05, 0.05), 4, "Z"))


@upto(60)
def float_(x, y, z, tilt, stripe=False):
    m = RY(tilt)
    p = [(0.0001, 0.0), (0.05, 0.012), (0.075, 0.05), (0.078, 0.13), (0.06, 0.20), (0.032, 0.25), (0.0001, 0.27)]
    add("paint:white" if stripe else "cell:c_float", turned(p, (x, y, z), 10, m))
    add("cell:c_float" if stripe else "paint:white", turned([(0.0785, 0.07), (0.0805, 0.09), (0.0795, 0.12), (0.077, 0.13)], (x, y, z), 10, m), rod([m @ Vector((0, 0, a)) + Vector((x, y, z)) for a in (0.26, 0.42)], 0.011, 4))


@upto(45)
def coil(x, y, z, r0, turns, thick=0.012):
    pts = []
    for i in range(int(turns * 14)):
        a, k = i / 14 * 2 * math.pi, i / 14
        q = r0 - 0.012 * (k % 4)
        pts.append((x + q * math.cos(a), y + q * math.sin(a), z + thick + (k // 4) * thick * 1.8 + 0.004 * math.sin(a * 2.3)))
    add("cell:c_rope", rod(pts, thick, 5))


@upto(80)
def net_heap(x, y, z, w=1.6, d=1.1, h=0.55, m="net:c_netgreen", seed=0, corks=9):
    """A trawl thrown down in a heap: folds over folds, its cork line wandering over the top."""
    g = np.random.default_rng(seed); N, M_ = 30, 9
    ph = g.uniform(0, 6.28, 9); lump = g.uniform(-0.25, 0.25, (4, 2))
    def P(a, t):
        r = (1 + 0.13 * math.sin(2 * a + ph[0]) + 0.10 * math.sin(3 * a + ph[1]) + 0.05 * math.sin(7 * a + ph[2])) * (1 - t) ** 0.62
        fold = 0.055 * math.sin(13 * a + 9 * t + ph[3]) + 0.045 * math.sin(8 * a - 14 * t + ph[4])
        u, q = r * math.cos(a), r * math.sin(a)
        top = sum(math.exp(-((u - c[0] * 1.6) ** 2 + (q - c[1] * 1.6) ** 2) / 0.16) for c in lump) / 2.6
        e = 1 - (1 - t) ** 2.4
        return x + w / 2 * u * (1 + fold), y + d / 2 * q * (1 + fold), z + h * (0.62 * e + 0.55 * top * e + 0.10 * e * math.sin(6 * u + ph[5]) * math.sin(7 * q + ph[6]) + 0.6 * abs(fold) * min(1, 4 * t))
    v = [P(a, t) for t in np.linspace(0, 0.97, M_) for a in np.linspace(0, 2 * math.pi, N, endpoint=False)]
    f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(M_ - 1) for i in range(N)] + [tuple((M_ - 1) * N + i for i in range(N))]
    add(m, (v, f), span=0.55)
    pts = [(p[0], p[1], p[2] + 0.035) for p in (P(ph[7] + 0.55 * k, 0.12 + 0.45 * math.sin(k * 0.5) ** 2) for k in range(corks + 1))]
    with Q.near(45):
        add("cell:c_rope", rod(pts, 0.010, 4))
        for a, b in zip(pts, pts[1:]):
            c, e = Vector(a).lerp(Vector(b), 0.4), Vector(a).lerp(Vector(b), 0.6); add("cell:c_float", rod([c, c.lerp(e, 0.5), e], 0.040, 7, taper=(0.7, 1, 0.7)))


def fish_box(x, y, z, yaw=0.0, full=False, m="paint:blue"):
    """0.80 x 0.45 x 0.24, stackable, with hand holes in the ends."""
    with Q.turn(x, y, z, yaw):
        L, D, H, t = 0.40, 0.225, 0.24, 0.018
        for a in ((-L, L, -D, -D + t, 0, H), (-L, L, D - t, D, 0, H), (-L, -L + t, -D + t, D - t, 0, 0.13), (L - t, L, -D + t, D - t, 0, 0.13), (-L, -L + t, -D + t, D - t, 0.18, H), (L - t, L, -D + t, D - t, 0.18, H), (-L + t, L - t, -D + t, D - t, 0.01, 0.03)):
            add(m, cube(*a))
        for a in ((-L - 0.012, L + 0.012, -D - 0.012, -D, H - 0.035, H - 0.002), (-L - 0.012, L + 0.012, D, D + 0.012, H - 0.035, H - 0.002)):
            add(m, cube(*a))
        if full:
            pic("c_fish", ((-L + t, -D + t, H - 0.05), (L - t, -D + t, H - 0.05), (L - t, D - t, H - 0.035), (-L + t, D - t, H - 0.035)))


@upto(80)
def fish_boxes(x, y, z, rows, seed=0, yaw=0.0):
    r = random.Random(seed); a = math.radians(yaw)
    for i, n in enumerate(rows):
        for k in range(n):
            fish_box(x + i * 0.88 * math.cos(a), y + i * 0.88 * math.sin(a), z + k * 0.245, yaw + r.uniform(-4, 4), m=r.choice(("paint:blue", "paint:blue", "paint:grey", "paint:orange")))


@upto(110)
def buoy_big(x, y, z, r=0.30, m="cell:c_float"):
    add(m, turned([(0.0001, 0)] + [(r * math.sin(t), r - r * math.cos(t)) for t in np.linspace(0.3, 2.75, 9)] + [(0.05, 2 * r), (0.05, 2 * r + 0.05), (0.0001, 2 * r + 0.06)], (x, y, z), 14))


@upto(110)
def lifebuoy(x, y, yaw=180.0):
    """On its post, words and all. It looks to -Y before it is turned."""
    with Q.turn(x, y, 0, yaw):
        box("paint:white", -0.055, 0.055, -0.055, 0.055, G - 0.02, G + 1.95, c=0.012)
        box("paint:white", -0.35, 0.35, -0.086, -0.064, G + 0.98, G + 1.78, c=0.006)
        add(LEAD, bar((-0.41, -0.03, G + 1.86), (0.41, -0.03, G + 1.86), 0.27, 0.026, (0, 0.2, 1)))
        c, R, r = (0, -0.155, G + 1.40), 0.27, 0.062
        N, M_ = 32, 10
        v = [((R + r * math.cos(b)) * math.cos(a), c[1] - r * 0.78 * math.sin(b), c[2] + (R + r * math.cos(b)) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, N, endpoint=False) for b in np.linspace(0, 2 * math.pi, M_, endpoint=False)]
        q = SIGNS.place(sheet_[0], "ring"); U = lambda i, j: (q[0] + (q[2] - q[0]) * i / N, q[1] + (q[3] - q[1]) * j / M_)
        Q.add("Harbour sheet " + sheet_[0], v, [(i * M_ + j, i * M_ + (j + 1) % M_, ((i + 1) % N) * M_ + (j + 1) % M_, ((i + 1) % N) * M_ + j) for i in range(N) for j in range(M_)], uv=[(U(i, j), U(i, j + 1), U(i + 1, j + 1), U(i + 1, j)) for i in range(N) for j in range(M_)])
        with Q.near(45):
            B = lambda a: R + r + 0.004 + 0.030 * (1 - abs(math.cos(2 * a + 0.785)) ** 0.5)
            add("cell:c_rope", rod([(B(a) * math.cos(a), c[1], c[2] + B(a) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.0065, 5, True))
            for k in range(7):
                rr = 0.12 + 0.006 * math.sin(k * 2.1)
                add("cell:c_rope", rod([(0.012 * math.sin(k) + rr * 0.75 * math.cos(a), -0.10 - 0.007 * k, G + 0.80 + rr * 1.35 * math.sin(a) - 0.01 * (k % 3)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], 0.006, 4, True))
            add(IRON, rod([(0, -0.05, G + 0.955), (0, -0.19, G + 0.965), (0, -0.20, G + 0.99)], 0.008, 6), rod([(0, -0.08, G + 1.655), (0, -0.235, G + 1.66), (0, -0.245, G + 1.70)], 0.009, 6))
        pic("save", ((-0.17, -0.0885, G + 1.345), (0.17, -0.0885, G + 1.345), (0.17, -0.0885, G + 1.438), (-0.17, -0.0885, G + 1.438)))


@upto(110)
def deck_lamp(x, y, z, power=60, col=2900, size=0.05, m="Deck lamp", guard=True):
    """A bulkhead lamp in a cage, hanging."""
    add(m, turned([(0.0001, -0.075), (0.045, -0.06), (0.058, -0.02), (0.05, 0.02)], (x, y, z), 10))
    add(IRON, turned([(0.062, 0.015), (0.066, 0.05), (0.02, 0.075), (0.02, 0.10)], (x, y, z), 10))
    if guard:
        with Q.near(35):
            add(IRON, *[rod([(x + 0.066 * math.cos(a), y + 0.066 * math.sin(a), z + 0.02), (x + 0.07 * math.cos(a), y + 0.07 * math.sin(a), z - 0.04), (x, y, z - 0.09)], 0.004, 3) for a in np.linspace(0, 6.283, 6, endpoint=False)])
    if power:                                                # the soup may be turned; the light has to follow it
        p = Q.m @ np.array((x, y, z - 0.14, 1.0)); light("point", tuple(p[:3]), col, power, "night", size, name="Deck lamp light")


def lit(x, y, z, power, col=2700, size=0.2):
    p = Q.m @ np.array((x, y, z, 1.0)); light("point", tuple(p[:3]), col, power, "night", size, name="Harbour light")


def disc(m, x, y, z, r, s, n=14):
    """A round pane or lid on the side of a boat; s: which side."""
    add(m, ([(x + r * math.cos(a) * (1 if s < 0 else -1), y, z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], [tuple(range(n))]))


# ---------------------------------------------------------------- boats: local x forward, the water at z 0
class Hull:
    """Lines of a boat. t runs 0 at the stern to 1 at the stem."""
    def __init__(h, L, B, sheer, full=0.42, fine=2.3, stern=0.9, rake=0.5, flare=0.6, keel=-0.45):
        h.L, h.B, h.sheer, h.full, h.fine, h.stern, h.rake, h.flare, h.keel, h.x0 = L, B, sheer, full, fine, stern, rake, flare, keel, -L / 2

    def beam(h, t):
        return h.B / 2 * (1 - max(0.0, (t - h.full) / (1 - h.full)) ** h.fine) * (h.stern + (1 - h.stern) * math.sin(min(1, t / 0.3) * math.pi / 2)) + 0.015

    def rk(h, t):
        return h.rake * max(0.0, (t - h.full) / (1 - h.full)) ** 3

    def p(h, t, k, s=1):
        """k: 0 the water, 1 the sheer, under 0 toward the keel."""
        b, z1 = h.beam(t), h.sheer(t); f = max(0.0, (t - h.full) / (1 - h.full))
        w = b * (1 - (h.flare * f + 0.07) * (1 - max(0, k)) ** 1.25) * (1 if k >= 0 else 1 - 0.35 * -k)
        return h.x0 + h.L * t + h.rk(t) * max(0, k), s * w, z1 * k if k >= 0 else h.keel * -k

    def skin(h, bands, n=24, cap="paint:cream", inside="paint:cream", deck=TIMBER, deck_z=0.4, rail=0.11, sections=3, inner=(0.0, 0.8)):
        """bands: (from k, to k, material) up the side. inner: the part of the length with a bulwark you can see the inside of."""
        T = [i / n for i in range(n + 1)]
        for s in (-1, 1):
            for lo, hi, m in bands:
                rows = max(1, round((hi - lo) / 0.3)) if hi > 0 else 1; w = rows + 1
                for q in range(sections):
                    a, b = q * n // sections, (q + 1) * n // sections
                    v = [h.p(T[i], lo + (hi - lo) * j / rows, s) for i in range(a, b + 1) for j in range(rows + 1)]
                    f = [((i * w + j), (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1) for i in range(b - a) for j in range(rows)]
                    add(m, (v, f if s < 0 else [g[::-1] for g in f]))
            r = [h.p(t, 1, s) for t in T]
            for a, b in zip(r[::2], r[2::2]):
                add(cap, bar((a[0], a[1] - s * 0.02, a[2] + 0.02), (b[0], b[1] - s * 0.02, b[2] + 0.02), rail, 0.05))
            k = [t for t in T if inner[0] <= t <= inner[1]]
            if inside and len(k) > 1:
                P = [h.p(t, 1, s) for t in k]; c = len(k)
                D = [h.p(t, deck_z / h.sheer(t), s) for t in k]
                v = [(x, y - s * min(0.09, abs(y) * 0.5), z) for x, y, z in P] + [(x, y - s * min(0.06, abs(y) * 0.5), deck_z) for x, y, z in D]
                add(inside, (v, [(i + 1, i, c + i, c + i + 1) if s < 0 else (i, i + 1, c + i + 1, c + i) for i in range(c - 1)]))
        for a, b, m in bands:                                # the stern
            add(m, quad(h.p(0, a, 1), h.p(0, a, -1), h.p(0, b, -1), h.p(0, b, 1)))
        a, b = h.p(0, 1, -1), h.p(0, 1, 1)
        add(cap, bar((a[0], a[1], a[2] + 0.02), (b[0], b[1], b[2] + 0.02), rail + 0.02, 0.05))
        if inside:
            add(inside, quad((a[0] + 0.09, a[1], deck_z), (b[0] + 0.09, b[1], deck_z), (b[0] + 0.09, b[1], b[2]), (a[0] + 0.09, a[1], a[2])))
        if deck:
            k = [t for t in T if t <= 0.97]; c = len(k)
            D = [h.p(t, deck_z / h.sheer(t), 1) for t in k]; v = [(x, -max(0.01, y - 0.05), deck_z) for x, y, _ in D] + [(x, max(0.01, y - 0.05), deck_z) for x, y, _ in D]
            for i in range(0, c - 1, 2):
                j = min(i + 2, c - 1); add(deck, quad(v[i], v[j], v[c + j], v[c + i]))
        return h

    def foredeck(h, t0, m, drop=0.03, camber=0.05, n=8, foot=0.2):
        d = [(h.p(t, 1, 1)[0], max(0.01, h.beam(t) - 0.03), h.sheer(t) - drop) for t in np.linspace(t0, 0.995, n + 1)]
        add(m, ([(x, -w, z) for x, w, z in d] + [(x, 0, z + camber) for x, w, z in d] + [(x, w, z) for x, w, z in d], [((n + 1) * r + i, (n + 1) * r + i + 1, (n + 1) * r + n + 2 + i, (n + 1) * r + n + 1 + i) for r in range(2) for i in range(n)]))
        x, w, z = d[0]; q = min(w, h.p(t0, foot / h.sheer(t0), 1)[1] - 0.03); add(m, quad((x, q, foot), (x, -q, foot), (x, -w, z), (x, w, z)))

    @upto(110)
    def guard(h, k, r=0.03, m="cell:c_rope", n=18, end=0.98):
        for s in (-1, 1):
            add(m, rod([(a, b + s * r * 0.5, c) for a, b, c in (h.p(t, k, s) for t in np.linspace(0, end, n))], r, 5))

    def letters(h, name, a, b, lo, hi, out=0.015):
        """A name or a number on both bows (a, b: from and to along her)."""
        for s in (-1, 1):
            p = [h.p(t, k, s) for t, k in ((a, lo), (b, lo), (b, hi), (a, hi))]; p = [(x, y + s * out, z) for x, y, z in p]
            pic(name, p if s < 0 else (p[1], p[0], p[3], p[2]))

    def port(h, name, w, lo, hi):
        """Her name across the stern."""
        a, b = h.p(0, lo, 1), h.p(0, hi, 1); pic(name, ((a[0] - 0.012, w / 2, a[2]), (a[0] - 0.012, -w / 2, a[2]), (b[0] - 0.012, -w / 2, b[2]), (b[0] - 0.012, w / 2, b[2])))


def cabin(x0, x1, w, z0, z1, m, rake=0.24, fz=None, win=(), front=3, frame=WHITE_, lit=0.0, over=0.12, roof=None, wz=None, kind="office"):
    """A wheelhouse: sides, a front that leans back above fz, panes all round, a roof with an edge. win: side windows (from, to). lit: how bright inside."""
    fz = fz or z0 + (z1 - z0) * 0.55
    v = [(x0, -w, z0), (x1, -w, z0), (x1, w, z0), (x0, w, z0), (x0, -w, z1), (x1 - rake, -w, z1), (x1 - rake, w, z1), (x0, w, z1), (x1, -w, fz), (x1, w, fz)]
    a, b = wz or (fz + 0.14, z1 - 0.18)
    g = lambda y, z, o: (x1 - rake * (z - fz) / (z1 - fz) + o, y, z)
    add(m, (v, [(0, 1, 8, 5, 4), (2, 3, 7, 6, 9), (1, 2, 9, 8), (3, 0, 4, 7), (8, 9, 6, 5)]))
    for s in (-1, 1):
        for p, q in win:
            with Q.turn((p + q) / 2, s * (w + 0.004), a, 0 if s < 0 else 180):
                W, H = (q - p) / 2, b - a
                Q.pane(0, 0, 0, 2 * W, H, kind, lit, None, 0.9, 3.4)
                add(PANE, quad((-W, -0.012, 0), (W, -0.012, 0), (W, -0.012, H), (-W, -0.012, H)))
                for e in ((-W - 0.03, W + 0.03, -0.028, 0, -0.045, 0.0), (-W - 0.03, W + 0.03, -0.028, 0, H, H + 0.035), (-W - 0.03, -W, -0.028, 0, 0, H), (W, W + 0.03, -0.028, 0, 0, H)):
                    add(frame, cube(*e))
    step = (2 * w - 0.16) / front
    for k in range(front):
        c0 = -w + 0.08 + k * step + 0.045; c1 = c0 + step - 0.09
        if lit:
            u = CT.room_pane(0, 0, 0, c1 - c0, b - a, kind, None, lit, 3.4, 0.9, rng=rng); uv = [tuple(l.uv) for l in u.data.uv_layers["Tile"].data]; bpy.data.objects.remove(u)
            Q.add("Rooms", (g(c0, a, 0.006), g(c1, a, 0.006), g(c1, b, 0.006), g(c0, b, 0.006)), ((0, 1, 2, 3),), uv=(uv,))
        else:
            add(DARK, quad(g(c0, a, 0.006), g(c1, a, 0.006), g(c1, b, 0.006), g(c0, b, 0.006)))
        add(PANE, quad(g(c0, a, 0.03), g(c1, a, 0.03), g(c1, b, 0.03), g(c0, b, 0.03)))
        for p, q in (((c0, a - 0.02), (c1, a - 0.02)), ((c0, b + 0.02), (c1, b + 0.02)), ((c0 - 0.02, a - 0.03), (c0 - 0.02, b + 0.03)), ((c1 + 0.02, a - 0.03), (c1 + 0.02, b + 0.03))):
            add(frame, bar(g(*p, 0.02), g(*q, 0.02), 0.045, 0.05))
    o = over
    add(roof or m, cham(x0 - o, x1 - rake + o + 0.14, -w - o, w + o, z1, z1 + 0.075, 0.02))


@upto(110)
def rail_line(pts, h=0.95, rails=(0.35, 0.65, 0.95), m="paint:white", r=0.018, step=1.3):
    """Tube railing for boats and landings, along points at the foot."""
    P = [Vector(p) for p in pts]
    for k, (a, b) in enumerate(zip(P, P[1:])):
        n = max(1, round((b - a).length / step))
        for q in rails:
            add(m, rod([a + Vector((0, 0, q)), b + Vector((0, 0, q))], r if q == max(rails) else r * 0.7, 5))
        for i in range(n + (k == len(P) - 2)):
            p = a.lerp(b, i / n); add(m, rod([p, p + Vector((0, 0, h))], r, 5))


@upto(120)
def dinghy(paint="paint:blue", inner="paint:cream", oars=True):
    """Clinker, 3.4 m, three thwarts."""
    h = Hull(3.4, 1.4, lambda t: 0.40 + 0.05 * (1 - t) ** 2 + 0.24 * max(0, t - 0.3) ** 1.6, full=0.4, fine=2.1, stern=0.72, rake=0.22, flare=0.55, keel=-0.12)
    h.skin([(-1, 0, paint), (0, 0.36, paint), (0.36, 0.72, paint), (0.72, 1, paint)], 14, cap=TIMBER, inside=inner, deck=inner, deck_z=0.03, rail=0.05, sections=1, inner=(0, 0.95))
    for k in (0.34, 0.68):
        h.guard(k, 0.012, paint, 12, 0.96)
    for t in (0.06, 0.42, 0.72):
        x, w, _ = h.p(t, 0.8, 1); add(TIMBER, cham(x - 0.13, x + 0.13, -w + 0.09, w - 0.09, 0.26, 0.29, 0.008))
    if oars:
        for s in (-1, 1):
            add(TIMBER, rod([(-1.35, s * 0.18, 0.31), (1.05, s * 0.26, 0.36)], 0.020, 6), cham(-1.55, -1.1, s * 0.17 - 0.065, s * 0.17 + 0.065, 0.30, 0.315, 0.005))
    return h


def lobster(paint, name, gear=True, sides=1, reg=None):
    """The story's lobster boat, 10.4 m: high flared bow, low sheer aft, wheelhouse forward, open working deck."""
    h = Hull(10.4, 3.24, lambda t: 0.82 + 0.10 * (1 - t) ** 2 + 1.02 * max(0.0, (t - 0.28) / 0.72) ** 1.8, full=0.42, rake=0.42)
    X = lambda t: h.x0 + h.L * t
    h.skin([(-1, 0, RUST), (0, 0.10, "paint:cream"), (0.10, 1, paint)], 22, sections=3, deck_z=0.32, inner=(0, 0.6))
    h.guard(0.86, 0.028); h.port(name, 1.44, 0.48, 0.76)
    h.foredeck(0.58, "paint:cream", foot=0.32)
    x0, x1, w, z1 = X(0.44), X(0.66), 1.12, 2.62
    cabin(x0, x1, w, 0.32, z1, "paint:cream", win=((x0 + 0.22, x0 + 1.05), (x0 + 1.18, x1 - 0.34)), fz=1.55, wz=(1.70, 2.36))
    add("paint:cream", cham(x0 - 0.95, x0 - 0.13, -1.24, 1.24, z1, z1 + 0.075, 0.02))
    add(IRON, *[rod([(x0 - 0.85, s * 1.16, 0.75), (x0 - 0.85, s * 1.16, z1)], 0.025, 6) for s in (-1, 1)])
    c0, c1 = X(0.66), X(0.84)
    add("paint:cream", ([(c0, -0.95, 1.0), (c1, -0.62, 1.3), (c1, 0.62, 1.3), (c0, 0.95, 1.0), (c0, -0.85, 1.72), (c1 - 0.12, -0.52, 1.88), (c1 - 0.12, 0.52, 1.88), (c0, 0.85, 1.72)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7)]))
    add(IRON, turned([(0.20, 0), (0.20, 0.06), (0.0001, 0.08)], ((c0 + c1) / 2, 0, 1.80), 12))
    mx = x0 + 0.5
    add(WHITE_, rod([(mx, 0, z1), (mx, 0, z1 + 2.7)], 0.045, 7, taper=(1.2, 0.8)), bar((mx, -0.55, z1 + 1.75), (mx, 0.55, z1 + 1.75), 0.05), turned([(0.0001, 0.0), (0.24, 0.02), (0.29, 0.07), (0.29, 0.14), (0.22, 0.20), (0.0001, 0.23)], (mx + 0.55, 0, z1 + 0.52), 14))
    add(IRON, rod([(mx + 0.55, 0, z1 + 0.05), (mx + 0.55, 0, z1 + 0.55)], 0.05, 7), rod([(mx - 0.1, 0, z1 + 0.6), (X(0.12), 0, z1 + 1.25)], 0.035, 6))
    with Q.near(60):
        add(IRON, rod([(mx, 0, z1 + 2.4), (X(0.01), 0, 0.95)], 0.007, 3), rod([(mx, 0, z1 + 2.5), (X(0.99) + 0.4, 0, 1.87)], 0.007, 3), *[rod([(mx, s * 0.5, z1 + 1.75), (mx - 0.2, s * 1.2, z1 + 0.07)], 0.006, 3) for s in (-1, 1)], rod([(X(0.12), 0, z1 + 1.25), (mx, 0, z1 + 2.5)], 0.006, 3))
        add(WHITE_, *[rod([(mx + 0.3, s * 1.05, z1 + 0.07), (mx + 0.2, s * 1.1, z1 + 3.0)], 0.011, 4, taper=(1, 0.35)) for s in (-1, 1)])
    z = h.sheer(0.93)
    add(IRON, rod([(X(0.93), 0, z), (X(0.93), 0, z + 0.42)], 0.06, 7), bar((X(0.93), -0.2, z + 0.3), (X(0.93), 0.2, z + 0.3), 0.05), turned([(0.0001, -0.05), (0.20, -0.05), (0.13, 0.0), (0.20, 0.05), (0.0001, 0.05)], (x0 + 0.35, -1.22, 1.35), 12, RX(math.pi / 2)))
    if gear:
        with Q.near(60):
            for x, y, z, a in ((-4.3, -0.62, 0.33, 0.02), (-4.3, 0.10, 0.33, -0.04), (-4.28, 0.78, 0.33, 0.03), (-4.3, -0.3, 0.68, 0.05), (-4.32, 0.45, 0.68, -0.03), (-3.25, 0.62, 0.33, 0.4)):
                pot(Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z"))
            coil(-2.6, -0.5, 0.33, 0.28, 9, 0.014)
            add("cell:c_float", turned([(0.20, 0), (0.22, 0.3), (0.23, 0.34), (0.20, 0.33), (0.18, 0.02)], (-2.0, 0.7, 0.33), 14))
    for x in (-3.6, -0.9, 1.4):
        t = 0.5 + x / h.L; tyre(x, sides * (h.beam(t) + 0.08), 0.52, 0.23, "y", 0.3)
    if reg:
        h.letters(reg, 0.78, 0.88, 0.55, 0.76)
    return h


def trawler(paint="paint:blue", name="n_margin", reg="r_41", lamps=True):
    """A wooden side trawler, 16.5 m: wheelhouse aft, long foredeck with winch and pounds, gallows on each side, a tall mast with its derrick."""
    was = Q.reach
    h = Hull(16.5, 5.0, lambda t: 1.35 + 0.30 * (1 - t) ** 2 + 1.35 * max(0.0, (t - 0.35) / 0.65) ** 2.0, full=0.5, fine=2.4, stern=0.74, rake=0.75, flare=0.55, keel=-0.6)
    X = lambda t: h.x0 + h.L * t
    h.skin([(-1, 0, RUST), (0, 0.08, "paint:cream"), (0.08, 0.72, paint), (0.72, 1, paint)], 26, cap=TIMBER, sections=4, deck_z=0.75, inner=(0, 0.80))
    h.guard(0.72, 0.05, TIMBER, 22); h.guard(0.90, 0.02, "paint:cream", 22)
    h.port(name, 2.3, 0.44, 0.66); h.letters(reg, 0.80, 0.90, 0.76, 0.88, 0.03)
    h.foredeck(0.80, DARK, foot=0.75)
    x0, x1 = X(0.10), X(0.32)
    add("paint:cream", cham(x0 - 0.5, x1 + 0.25, -1.55, 1.55, 0.75, 2.05, 0.03)); add(TIMBER, cham(x0 - 0.62, x1 + 0.37, -1.67, 1.67, 2.05, 2.12, 0.02))
    for s in (-1, 1):
        for x in (x0 + 0.1, x0 + 1.3, x0 + 2.5):             # portholes
            with Q.near(80):
                add("cell:c_brass", ring((x, s * 1.56, 1.45), 0.14, 0.022, "y", 14, 5)); disc(DARK, x, s * 1.557, 1.45, 0.14, s)
    cabin(x0 + 0.5, x1, 1.22, 2.12, 4.30, "paint:cream", win=((x0 + 0.72, x0 + 1.55), (x0 + 1.72, x0 + 2.6)), fz=3.0, wz=(3.15, 4.0), front=4, frame=TIMBER, lit=1.0 if lamps else 0.0)
    # funnel behind it, side lights in their screens, radar
    add("paint:black", turned([(0.24, 0), (0.24, 1.5), (0.27, 1.52), (0.27, 1.60), (0.21, 1.60), (0.21, 1.35)], (x0 + 0.05, 0.45, 2.12), 14)); add("paint:yellow", turned([(0.245, 0.75), (0.248, 0.76), (0.248, 1.18), (0.245, 1.19)], (x0 + 0.05, 0.45, 2.12), 14))
    for s, m, c in ((1, "Red lamp", "paint:red"), (-1, "Green lamp", "paint:green")):
        add(c, cham(x1 - 1.3, x1 - 0.7, s * 1.36, s * 1.40, 4.40, 4.72, 0.01), cham(x1 - 1.32, x1 - 1.28, s * 1.16, s * 1.36, 4.40, 4.72, 0.01))
        add(m if lamps else DARK, turned([(0.045, 0), (0.045, 0.10)], (x1 - 1.1, s * 1.28, 4.44), 8)); add(IRON, turned([(0.055, 0.1), (0.03, 0.14), (0.0001, 0.15)], (x1 - 1.1, s * 1.28, 4.44), 8), turned([(0.055, -0.06), (0.05, 0)], (x1 - 1.1, s * 1.28, 4.44), 8))
    add("paint:white", turned([(0.0001, 0.0), (0.30, 0.02), (0.36, 0.09), (0.36, 0.17), (0.28, 0.25), (0.0001, 0.28)], (x0 + 1.6, 0, 4.75), 14)); add(IRON, rod([(x0 + 1.6, 0, 4.3), (x0 + 1.6, 0, 4.8)], 0.05, 6))
    # mast and derrick forward, stays, a working lamp
    mx = X(0.66)
    add(TIMBER, rod([(mx, 0, 0.75), (mx, 0, 8.6)], 0.13, 9, taper=(1.15, 0.7)), rod([(mx - 0.2, 0, 1.9), (X(0.40), 0.35, 6.0)], 0.075, 7, taper=(1, 0.7)))
    add(IRON, turned([(0.15, -0.05), (0.17, 0.0), (0.15, 0.05)], (mx, 0, 6.8), 9), turned([(0.05, 0), (0.05, 0.12), (0.0001, 0.16)], (mx, 0, 8.6), 7), bar((mx, -0.5, 7.2), (mx, 0.5, 7.2), 0.05))
    with Q.near(90):
        add(IRON, *[rod([(mx, 0, 7.9), p], 0.011, 3) for p in ((X(0.985) + 0.5, 0, h.sheer(0.98)), (x0 + 1.6, 0, 4.4), (mx - 1.6, h.beam(0.56), 1.7), (mx - 1.6, -h.beam(0.56), 1.7), (mx + 0.6, h.beam(0.7), 1.95), (mx + 0.6, -h.beam(0.7), 1.95))], rod([(X(0.40), 0.35, 6.0), (mx, 0, 7.5)], 0.010, 3), rod([(X(0.40), 0.35, 6.0), (X(0.40), 0.35, 1.9)], 0.010, 3))
        add(RUST, turned([(0.02, 0), (0.09, 0.05), (0.07, 0.18), (0.02, 0.2)], (X(0.40), 0.35, 1.72), 8), rod([(X(0.40), 0.35, 1.72), (X(0.40), 0.42, 1.60), (X(0.40), 0.35, 1.54), (X(0.40), 0.27, 1.58)], 0.015, 5))
    Q.reach = 110                                            # from here on, gear that is lost in the dark from across town
    for s in (-1, 1):                                        # gallows for the trawl doors
        for t in (0.36, 0.60):
            x, w, z = h.p(t, 1, s); y = w - s * 0.18
            add(RUST, rod([(x - 0.42, y, 0.75), (x - 0.40, y, 2.5), (x - 0.22, y + s * 0.02, 2.95), (x, y + s * 0.05, 3.08), (x + 0.22, y + s * 0.02, 2.95), (x + 0.40, y, 2.5), (x + 0.42, y, 0.75)], 0.07, 8), turned([(0.05, -0.04), (0.15, -0.03), (0.12, 0.0), (0.15, 0.03), (0.05, 0.04)], (x, y + s * 0.05, 2.85), 12, RX(math.pi / 2)))
        x, w, z = h.p(0.36, 1, s)
        box(TIMBER, x - 0.65, x + 0.65, w - s * 0.38, w - s * 0.30, 0.78, 1.75, c=0.012); add(RUST, *[cube(x - 0.66, x + 0.66, w - s * 0.395, w - s * 0.285, q, q + 0.07) for q in (0.85, 1.6)])
    # winch, hatch, pounds full of net, boxes
    wx = X(0.45)
    add(RUST, *[rod([(wx, a, 1.25), (wx, b, 1.25)], r, 12) for a, b, r in ((-0.95, -0.25, 0.20), (0.25, 0.95, 0.20), (-1.25, 1.25, 0.05))], *[rod([(wx, y - 0.02, 1.25), (wx, y + 0.02, 1.25)], 0.32, 14) for y in (-0.97, -0.23, 0.23, 0.97)])
    for y in (-1.15, 0, 1.15):
        box(IRON, wx - 0.25, wx + 0.25, y - 0.06, y + 0.06, 0.75, 1.32, c=0.02)
    box("paint:cream", X(0.54), X(0.62), -0.7, 0.7, 0.75, 1.12, c=0.02); box("paint:green", X(0.54) - 0.05, X(0.62) + 0.05, -0.75, 0.75, 1.12, 1.18, c=0.015)
    net_heap(X(0.72), 0.80, 0.75, 1.6, 1.2, 0.75, "net:c_netrust", 3); net_heap(X(0.73), -0.85, 0.75, 1.4, 1.1, 0.55, "net:c_netgreen", 4)
    with Q.near(60):
        fish_boxes(X(0.50), -1.35, 0.75, (3, 2, 3), 5)
    z = h.sheer(0.93)
    add(IRON, rod([(X(0.93), 0, z), (X(0.93), 0, z + 0.5)], 0.08, 8), bar((X(0.93), -0.28, z + 0.36), (X(0.93), 0.28, z + 0.36), 0.06))
    for t in (0.2, 0.4, 0.6):
        for s in (-1, 1):
            x, w, z = h.p(t, 0.62, s); tyre(x, w + s * 0.12, z, 0.32, "y", 0.4)
    if lamps:
        deck_lamp(x1 + 0.02, 0.0, 4.17, 160)
        deck_lamp(mx - 0.36, 0, 5.4, 70); add(IRON, bar((mx, 0, 5.50), (mx - 0.38, 0, 5.50), 0.03))
        lit(X(0.36), 0, 3.4, 20)
    Q.reach = was
    return h


def tug(paint="paint:black", name="n_stubborn"):
    """A harbour tug, 13.5 m: all shoulders. Tyres round her, a rope beard on the stem, a tall funnel and a wheelhouse to see over things from."""
    h = Hull(13.5, 4.7, lambda t: 1.0 + 0.25 * (1 - t) ** 2 + 1.05 * max(0.0, (t - 0.35) / 0.65) ** 1.9, full=0.52, fine=2.9, stern=0.66, rake=0.25, flare=0.42, keel=-0.7)
    X = lambda t: h.x0 + h.L * t
    h.skin([(-1, 0, RUST), (0, 0.10, "paint:red"), (0.10, 1, paint)], 24, cap="paint:black", inside="paint:red", sections=4, deck=DARK, deck_z=0.62, inner=(0, 0.86), rail=0.16)
    h.guard(0.80, 0.075, "cell:c_rubber", 22); h.port(name, 1.6, 0.42, 0.66)
    a, b = X(0.36), X(0.78)                                  # deckhouse, wheelhouse on it, funnel
    add("paint:burgundy", cham(a, b, -1.35, 1.35, 0.62, 2.45, 0.06)); add("paint:cream", cham(a - 0.12, b + 0.12, -1.47, 1.47, 2.45, 2.53, 0.02))
    for s in (-1, 1):
        for x in (a + 0.6, a + 1.7, a + 4.4):
            add("cell:c_brass", ring((x, s * 1.36, 1.7), 0.15, 0.024, "y", 14, 5)); disc("Curtain lit" if x > a + 4 else DARK, x, s * 1.357, 1.7, 0.15, s)
        box(TIMBER, a + 2.55, a + 3.3, s * 1.34, s * 1.385, 0.72, 2.3, c=0.01); add("cell:c_brass", turned([(0.03, 0), (0.03, 0.05), (0.0001, 0.06)], (a + 3.2, s * 1.385, 1.45), 8, RX(-s * math.pi / 2)))
    w0, w1 = X(0.56), X(0.76)
    cabin(w0, w1, 1.12, 2.53, 4.62, TIMBER, win=((w0 + 0.18, w0 + 0.95), (w0 + 1.15, w0 + 2.05)), fz=3.35, wz=(3.5, 4.3), front=4, lit=1.0, roof="paint:cream", rake=0.10)
    fx = X(0.45)
    add("paint:red", turned([(0.52, 0), (0.50, 2.0), (0.50, 2.02)], (fx, 0, 2.53), 18)); add("paint:cream", turned([(0.508, 1.05), (0.514, 1.06), (0.508, 1.40), (0.50, 1.41)], (fx, 0, 2.53), 18)); add("paint:black", turned([(0.50, 2.0), (0.545, 2.02), (0.545, 2.10), (0.50, 2.12), (0.49, 2.45), (0.53, 2.47), (0.53, 2.53), (0.42, 2.53), (0.42, 2.1)], (fx, 0, 2.53), 18))
    add("cell:c_brass", rod([(fx + 0.56, 0, 2.9), (fx + 0.56, 0, 4.9)], 0.025, 6), turned([(0.025, 0), (0.06, 0.05), (0.06, 0.16), (0.02, 0.2), (0.0001, 0.24)], (fx + 0.56, 0, 4.9), 8))
    for s in (-1, 1):                                        # cowls that look the way she is going
        add("paint:cream", rod([(a + 0.5, s * 0.95, 2.53), (a + 0.5, s * 0.95, 3.15), (a + 0.56, s * 0.95, 3.32), (a + 0.72, s * 0.95, 3.40)], 0.11, 9, taper=(1, 1, 1.15, 1.9))); add("paint:red", turned([(0.17, 0), (0.0001, 0.004)], (a + 0.722, s * 0.95, 3.40), 9, RY(math.pi / 2)))
    mx = w0 - 0.25
    add("paint:cream", rod([(mx, 0, 2.53), (mx, 0, 7.4)], 0.07, 7, taper=(1.2, 0.7)), bar((mx, -0.6, 6.0), (mx, 0.6, 6.0), 0.05))
    for z in (5.6, 6.6):
        deck_lamp(mx + 0.13, 0, z, 0, guard=False)
    with Q.near(90):
        add(IRON, rod([(mx, 0, 7.1), (X(0.97), 0, h.sheer(0.97) + 0.03)], 0.010, 3), rod([(mx, 0, 7.1), (X(0.01), 0, 1.24)], 0.010, 3), *[rod([(mx, 0, 6.9), (mx - 0.3, s * 1.42, 2.53)], 0.009, 3) for s in (-1, 1)])
    was = Q.reach; Q.reach = 110
    for t in (0.12, 0.24):                                   # beams for the hawser to ride on, the hook, the hawser, thick as an arm
        w = h.beam(t); add(IRON, rod([(X(t), -w + 0.05, 1.12), (X(t), -w * 0.6, 1.75), (X(t), 0, 1.9), (X(t), w * 0.6, 1.75), (X(t), w - 0.05, 1.12)], 0.055, 7))
    add(IRON, cham(a - 0.45, a + 0.05, -0.12, 0.12, 1.45, 1.7, 0.03), rod([(a - 0.4, 0, 1.58), (a - 0.7, 0, 1.58), (a - 0.82, 0, 1.68), (a - 0.75, 0, 1.82), (a - 0.62, 0, 1.80)], 0.055, 7))
    for k in range(4):
        add("cell:c_rope", rod([(X(0.15) + (0.62 - 0.02 * k) * math.cos(q), (0.62 - 0.02 * k) * math.sin(q), 0.665 + 0.085 * k) for q in np.linspace(0, 6.283, 22, endpoint=False)], 0.045, 6, True))
    h.foredeck(0.86, DARK, drop=0.35, foot=0.62)
    add(IRON, *[turned([(0.11, 0), (0.10, 0.5), (0.13, 0.52), (0.13, 0.57), (0.0001, 0.6)], (X(0.90), s * 0.42, h.sheer(0.90) - 0.34), 12) for s in (-1, 1)])
    for k in range(7):                                       # the beard: a pudding of old rope over the stem
        z = h.sheer(1.0) - 0.05 - k * 0.14; pts = []
        for t in np.linspace(-1, 1, 9):
            q = 1 - 0.085 * abs(t) ** 1.3; p = h.p(q, min(1.0, max(0.1, z / h.sheer(q))), 1 if t > 0 else -1); pts.append((p[0] + 0.10, p[1] + 0.10 * t, z))
        add("cell:c_rope", rod(pts, 0.10 - 0.004 * k, 7))
    for t in np.linspace(0.06, 0.78, 8):
        for s in (-1, 1):
            x, w, z = h.p(t, 0.50, s); tyre(x, w + s * 0.13, z + 0.05, 0.36, "y", 0.2)
    deck_lamp(a - 0.06, 0, 2.36, 60); lit(X(0.80), 0, 3.7, 14)
    Q.reach = was
    return h


# ---------------------------------------------------------------- across the bay
def far_shore(x0, x1, y=-265.0, seed=0, lights=26, top=11.0):
    """A low dark headland and its few lit windows. Only the lamps are drawn from the other end of town."""
    g = np.random.default_rng(seed); n = max(6, int((x1 - x0) / 9)); X = np.linspace(x0, x1, n + 1)
    H = lambda x: top * max(0.30 + 0.05 * math.sin(x / 11.0), 0.42 + 0.30 * math.sin(x / 61.0 + 1.0) + 0.20 * math.sin(x / 23.0) + 0.08 * math.sin(x / 8.3 + 2)) * min(1.0, (x - x0) / 45, (x1 - x) / 45) + 1.0 - 2.6 * max(0, 1 - min(x - x0, x1 - x) / 12)
    Y = lambda x: y - 26 * math.sin(x / 120.0)
    with Q.near(1000):
        Q.add("Far shore", [(x, Y(x), z) for x in X for z in (SEA - 0.4, H(x))], [(2 * i + 2, 2 * i, 2 * i + 1, 2 * i + 3) for i in range(n)])
        for k in range(int((x1 - x0) / 13)):                 # roofs along the water
            x, w, h = g.uniform(x0 + 25, x1 - 25), g.uniform(5, 10), g.uniform(3.5, 7); q = Y(x) + 3
            Q.add("Far shore", [(x + w / 2, q, SEA), (x - w / 2, q, SEA), (x - w / 2, q, h), (x, q, h + w * 0.28), (x + w / 2, q, h)], ((0, 1, 2, -1), (0, 2, 4, -1), (2, 3, 4, -1)))
    for k in range(lights):
        x = g.uniform(x0 + 15, x1 - 15) if k % 3 else x0 + (x1 - x0) * (0.55 + 0.1 * g.normal()); z = min(H(x) * 0.85, 0.6 + abs(g.normal(0, 3.2))); s = g.uniform(0.19, 0.34); q = Y(x) + 4.0
        Q.quad("Far lamp", (x + s, q, z), (x - s, q, z), (x - s, q, z + 2 * s), (x + s, q, z + 2 * s))


@upto(60)
def gull(x, y, z, yaw=0.0, sleeps=False):
    """A herring gull standing about, facing +x before it is turned. sleeps: bill under its wing."""
    with Q.near(60), Q.turn(x, y, z, yaw):
        body = [(-0.20, 0.165, 0.012), (-0.13, 0.170, 0.042), (-0.04, 0.178, 0.070), (0.05, 0.195, 0.074), (0.11, 0.225, 0.060), (0.145, 0.265, 0.040)]
        T = np.linspace(0, len(body) - 1, 13); B_ = np.array(body); k = np.arange(len(body)); body = [tuple(np.interp(T, k, B_[:, a]) if a < 2 else np.interp(T, k, B_[:, a] ** 2) ** 0.5) for a in range(3)]; body = list(zip(*body))
        add("Paint cream", rod([(a, 0, b) for a, b, _ in body], 1.0, 14, taper=[r for *_, r in body]))
        hx, hz = (0.10, 0.30) if sleeps else (0.165, 0.325)
        add("Paint cream", rod([(0.10, 0, 0.225), (0.125, 0, 0.25), (0.15, 0, 0.28), (hx, 0, hz)], 1.0, 12, taper=(0.062, 0.050, 0.040, 0.037)), turned([(max(0.0001, 0.042 * math.sin(q)), -0.042 * math.cos(q)) for q in np.linspace(0, math.pi, 8)], (hx + 0.006, 0, hz), 12))
        for s in (-1, 1):
            v = [(0.10, s * 0.052, 0.245), (0.0, s * 0.078, 0.235), (-0.13, s * 0.052, 0.200), (-0.30, s * 0.018, 0.165), (0.09, s * 0.070, 0.19), (0.0, s * 0.086, 0.165), (-0.13, s * 0.056, 0.155)]
            add("paint:grey", (v, [q if s < 0 else q[::-1] for q in ((4, 0, 1, 5), (5, 1, 2, 6), (6, 2, 3))])); add(DARK, ([v[3], v[2], v[6], (-0.31, s * 0.012, 0.158)], [(0, 1, 2), (0, 2, 3)]))
            add("paint:yellow", rod([(0.01, s * 0.028, 0.0), (0.0, s * 0.028, 0.13)], 0.006, 4), ([(-0.02, s * 0.028, 0.004), (0.065, s * 0.028 - 0.03, 0.004), (0.065, s * 0.028 + 0.03, 0.004)], [(0, 1, 2)]))
            if not sleeps:
                add(DARK, turned([(0.007, 0), (0.0001, 0.003)], (hx + 0.022, s * 0.034, hz + 0.012), 5, RX(-s * math.pi / 2)))
        if not sleeps:
            add("paint:yellow", rod([(hx + 0.036, 0, hz - 0.004), (hx + 0.075, 0, hz - 0.008), (hx + 0.098, 0, hz - 0.020)], 0.011, 5, taper=(1, 0.8, 0.25)))


@upto(150)
def pile_lamp(x, y, z=G, h=3.0, power=110, arm=0.55, yaw=0.0):
    """A timber post with an iron arm and a shaded lamp. The arm reaches to -Y before it is turned."""
    with Q.turn(x, y, z, yaw):
        box(TIMBER, -0.075, 0.075, -0.075, 0.075, -0.3, h, c=0.015); add(RUST, turned([(0.10, -0.03), (0.10, 0.01), (0.0001, 0.04)], (0, 0, h), 8))
        add(IRON, rod([(0, -0.07, h - 0.30), (0, -arm * 0.5, h - 0.05), (0, -arm, h - 0.08), (0, -arm, h - 0.16)], 0.014, 6), rod([(0, -0.07, h - 0.7), (0, -arm * 0.62, h - 0.07)], 0.009, 5))
        add("paint:green", turned([(0.17, -0.02), (0.165, 0.0), (0.06, 0.09), (0.03, 0.12), (0.0001, 0.125)], (0, -arm, h - 0.27), 16)); add("paint:white", turned([(0.0001, 0.083), (0.055, 0.08), (0.16, -0.008)], (0, -arm, h - 0.275), 16))
        add("Deck lamp", turned([(0.0001, -0.045), (0.032, -0.03), (0.04, 0.0), (0.025, 0.035), (0.0001, 0.05)], (0, -arm, h - 0.24), 9))
        lit(0, -arm, h - 0.34, power, 2600, 0.05)


def planks(x0, x1, y0, y1, along="x", w=0.17, z=G, seed=0, piles=True):
    """A timber deck; boards run along x or y. y0 is the landward side (greater y). Slightly uneven, gaps between, beams and piles under it."""
    r = random.Random(seed); a, e = (y1, y0) if along == "x" else (x0, x1); n = round((e - a) / w); w = (e - a) / n
    for k in range(n):
        p, q, t = a + k * w + 0.004, a + (k + 1) * w - 0.004, z + r.uniform(-0.004, 0.003)
        v = cube(x0 + r.uniform(-0.015, 0.015), x1 + r.uniform(-0.015, 0.015), p, q, t - 0.05, t) if along == "x" else cube(p, q, y1 + r.uniform(-0.015, 0.015), y0, t - 0.05, t)
        add(TIMBER, (v[0], [v[1][i] for i in (1, 2, 3, 4, 5)]))
    for x in np.arange(x0 + 0.3, x1, 1.5) if along == "x" else (x0 + 0.15, x1 - 0.15):
        add(TIMBER, cube(x - 0.09, x + 0.09, y1 + 0.05, y0, z - 0.31, z - 0.052))
    if piles:
        for x in np.linspace(x0 + 0.2, x1 - 0.2, max(2, round((x1 - x0) / 3) + 1)):
            for y in np.linspace(y1 + 0.2, y0 - 0.6, max(2, round((y0 - y1) / 3) + 1)):
                fender_pile(x, y, z - 0.30, 0.13, cap=False)


def ferry_boat(name="name"):
    """The passenger ferry, 27 m: a lit saloon the length of her, an open deck with benches above it, the wheelhouse forward, one red funnel. Bow to +x."""
    h = Hull(27.0, 6.6, lambda t: 2.20 + 0.12 * (1 - t) ** 2 + 1.0 * max(0.0, (t - 0.5) / 0.5) ** 2.0, full=0.60, fine=2.4, stern=0.90, rake=1.1, flare=0.5, keel=-1.0)
    X = lambda t: h.x0 + h.L * t
    navy, white, D0, D1 = "paint:blue", "paint:white", 1.70, 4.15
    Z0, Z1 = D0 + 0.90, D0 + 1.78                           # the windows of the saloon
    h.skin([(-1, 0, "paint:burgundy"), (0, 0.12, "paint:red"), (0.12, 0.66, navy), (0.66, 0.74, "paint:yellow"), (0.74, 1, white)], 30, cap=TIMBER, inside=white, sections=5, deck="paint:green", deck_z=D0, inner=(0, 0.93), rail=0.13)
    h.guard(0.60, 0.085, "cell:c_rubber", 26); h.foredeck(0.84, "paint:green", drop=0.32, foot=D0)
    h.letters(name, 0.80, 0.93, 0.755, 0.97, 0.03); h.port("port", 3.2, 0.32, 0.55)
    with Q.near(130):                                        # portholes low in the hull
        for t in np.linspace(0.12, 0.74, 9):
            for s in (-1, 1):
                x, w, z = h.p(t, 0.42, s); add("cell:c_brass", ring((x, w + s * 0.012, z), 0.14, 0.025, "y", 12, 5)); disc("Curtain lit" if t < 0.6 else DARK, x, w + s * 0.012, z, 0.14, s, 12)
    # the saloon: windows its whole length, rounded at the front
    a, b, w = X(0.13), X(0.76), 2.62
    f = [(b + 1.35 * math.cos(q), w * math.sin(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 11)]
    P = [(a, -w)] + f + [(a, w)]
    def band(m, z0, z1, o=0.0, pts=P, shut=True):
        n = len(pts); q = [Vector(p) for p in pts]; c = []
        for i in range(n):
            d = (q[(i + 1) % n] - q[i]).normalized() + (q[i] - q[i - 1]).normalized(); d.normalize(); c.append((q[i].x + d.y * o, q[i].y - d.x * o))
        for i in range(n if shut else n - 1):
            p, r = c[i], c[(i + 1) % n]; add(m, quad((*p, z0), (*r, z0), (*r, z1), (*p, z1)))
        return c
    band(white, D0, Z0); band(white, Z1, D1); band("paint:brown", Z0 - 0.03, Z0 + 0.03, 0.02); band("paint:brown", Z1 - 0.03, Z1 + 0.03, 0.02)
    n = 11; step = (b - a - 0.5) / n
    for s in (-1, 1):
        for i in range(n):
            x0 = a + 0.35 + i * step; x1 = x0 + step - 0.22; door = i == 3
            add(white, quad((x1, s * w, Z0), (x1 + 0.22, s * w, Z0), (x1 + 0.22, s * w, Z1), (x1, s * w, Z1)) if s < 0 else quad((x1 + 0.22, s * w, Z0), (x1, s * w, Z0), (x1, s * w, Z1), (x1 + 0.22, s * w, Z1)))
            with Q.turn((x0 + x1) / 2, s * w, Z0, 0 if s < 0 else 180):
                add(PANE, quad((-(x1 - x0) / 2, 0.02, 0), ((x1 - x0) / 2, 0.02, 0), ((x1 - x0) / 2, 0.02, Z1 - Z0), (-(x1 - x0) / 2, 0.02, Z1 - Z0)))
                with Q.near(60):
                    add("cell:c_brass", *[bar((q0, -0.004, z0), (q1, -0.004, z1), 0.03, 0.02, (0, 1, 0)) for q0, z0, q1, z1 in ((-(x1 - x0) / 2, 0.02, (x1 - x0) / 2, 0.02), (-(x1 - x0) / 2, 0.90, (x1 - x0) / 2, 0.90), (-(x1 - x0) / 2, 0.02, -(x1 - x0) / 2, 0.90), ((x1 - x0) / 2, 0.02, (x1 - x0) / 2, 0.90))])
        add(white, *[quad((x0, s * w, Z0), (x1, s * w, Z0), (x1, s * w, Z1), (x0, s * w, Z1)) if s < 0 else quad((x1, s * w, Z0), (x0, s * w, Z0), (x0, s * w, Z1), (x1, s * w, Z1)) for x0, x1 in ((a, a + 0.35), (b - 0.15, b))])
        dx = a + 0.35 + 3 * step + step - 0.11; box(TIMBER, dx - 0.42, dx + 0.42, s * w - 0.02, s * w + 0.035, D0 + 0.05, Z1 + 0.1, c=0.01)
    for p, r in zip(f, f[1:]):                               # the curved front, all glass
        add(PANE, quad((*p, Z0), (*r, Z0), (*r, Z1), (*p, Z1))); add(white, bar((*p, Z0 - 0.02), (*p, Z1 + 0.02), 0.07, 0.07))
    # inside: a floor, a ceiling with its lamps, seats in rows with nobody in them, a bar that sells tea
    V = [(x - 0.04, y * 0.982) for x, y in P]
    add("cell:c_deckgreen", ([(*p, D0 + 0.03) for p in V], [tuple(range(len(V)))])); add("Paint cream", ([(*p, D1 - 0.10) for p in V], [tuple(range(len(V)))[::-1]]))
    for z0, z1 in ((D0, Z0), (Z1, D1)):
        for p, r in zip(V, V[1:] + V[:1]):
            add("Paint cream", quad((*r, z0), (*p, z0), (*p, z1), (*r, z1)))
    with Q.near(90):
        for i, x in enumerate(np.arange(a + 1.3, b - 0.4, 0.98)):
            if i in (4, 5):
                continue
            for s in (-1, 1):
                add("cell:c_seat", cube(x - 0.42, x, s * 0.62, s * 2.35, D0 + 0.40, D0 + 0.50)); add(TIMBER, bar((x + 0.02, s * 1.485, D0 + 0.05), (x + 0.12, s * 1.485, D0 + 1.12), 1.76, 0.04, (1, 0, 0)))
        box(TIMBER, a + 5.1, a + 5.9, -0.55, 0.55, D0 + 0.03, D0 + 1.05, c=0.02); add("cell:c_brass", *[rod([(x, s * 0.56, D0), (x, s * 0.56, D1 - 0.1)], 0.02, 6) for x in (a + 3.2, a + 8.2, a + 12.4) for s in (-1, 1)])
    for x in np.linspace(a + 1.4, b - 0.3, 6):
        add("Deck lamp", rod([(x - 0.5, 0, D1 - 0.13), (x + 0.5, 0, D1 - 0.13)], 0.03, 6)); lit(x, 0, D1 - 0.42, 230, 2900, 0.35)
    add(white, quad((a, w, Z0), (a, -w, Z0), (a, -w, Z1), (a, w, Z1)))
    for s in (-1, 1):                                        # her name on a board along the side
        with Q.turn(a + 10.6, s * (w + 0.02), Z1 + 0.17, 0 if s < 0 else 180):
            box(TIMBER, -1.42, 1.42, -0.035, 0.0, -0.03, 0.42, c=0.012); pic(name, ((-1.37, -0.037, 0.0), (1.37, -0.037, 0.0), (1.37, -0.037, 0.385), (-1.37, -0.037, 0.385)))
    for y in (-1.2, 1.2):                                    # doors onto the after deck
        box(TIMBER, a - 0.04, a + 0.02, y - 0.42, y + 0.42, D0 + 0.06, D0 + 1.95, c=0.01); add("Curtain lit", quad((a - 0.045, y + 0.25, D0 + 1.0), (a - 0.045, y - 0.25, D0 + 1.0), (a - 0.045, y - 0.25, D0 + 1.7), (a - 0.045, y + 0.25, D0 + 1.7)))
    pic("company", ((a - 0.03, 2.2, D1 - 0.55), (a - 0.03, -2.2, D1 - 0.55), (a - 0.03, -2.2, D1 - 0.04), (a - 0.03, 2.2, D1 - 0.04)))
    # deck over it, out over the side decks and the stern
    U = [(X(0.03), -2.9), (b + 0.3, -2.95)] + [(b + 0.3 + 1.5 * math.cos(q), 2.95 * math.sin(q)) for q in np.linspace(-1.25, 1.25, 8)] + [(b + 0.3, 2.95), (X(0.03), 2.9)]
    band(white, D1, D1 + 0.14, 0, U); add("paint:green", ([(*p, D1 + 0.14) for p in U], [tuple(range(len(U)))])); add(white, ([(*p, D1) for p in U], [tuple(range(len(U)))[::-1]])); D2 = D1 + 0.14
    with Q.near(130):
        for x in (X(0.035), X(0.08)):
            add(white, *[rod([(x, s * 2.75, D0), (x, s * 2.75, D1)], 0.045, 7) for s in (-1, 1)])
        rail_line([(p[0] * 1.0 - 0.0, p[1] * 0.975, D2) for p in U] + [(U[0][0], U[0][1] * 0.975, D2)], 1.05, (0.35, 0.7, 1.05), white, 0.020, 1.5)
        for i, x in enumerate(np.arange(X(0.06), X(0.40), 1.05)):      # benches, back to back
            for s in (-1, 1):
                add(TIMBER, *[bar((x + q, s * 0.45, D2 + z), (x + q, s * 2.35, D2 + z), *e) for q, z, e in ((-0.17, 0.44, (0.11, 0.03)), (-0.04, 0.44, (0.11, 0.03)), (0.09, 0.44, (0.11, 0.03)), (0.20, 0.62, (0.03, 0.10)), (0.22, 0.76, (0.03, 0.10)))]); add(IRON, *[bar((x, s * y, D2), (x + 0.02, s * y, D2 + 0.43), 0.05) for y in (0.65, 2.15)], *[bar((x + 0.18, s * y, D2 + 0.4), (x + 0.24, s * y, D2 + 0.82), 0.04) for y in (0.65, 2.15)])
    # wheelhouse and bridge wings, funnel, vents, rafts
    w0, w1 = X(0.60), X(0.735)
    cabin(w0, w1, 1.75, D2, D2 + 2.35, white, win=((w0 + 0.25, w0 + 1.25), (w0 + 1.5, w0 + 2.6)), fz=D2 + 1.05, wz=(D2 + 1.12, D2 + 2.05), front=5, lit=0.9, roof="paint:cream", rake=-0.18, over=0.3)
    box("paint:brown", w0 + 0.02, w1 + 0.012, -1.765, 1.765, D2 + 0.92, D2 + 1.0, c=0.01)
    with Q.turn(w1 + 0.03, 0, D2 + 0.12, 90):
        pic(name, ((-1.25, -0.02, 0.35), (1.25, -0.02, 0.35), (1.25, -0.02, 0.702), (-1.25, -0.02, 0.702)))
    fx = X(0.47)
    O = lambda R, z, k=1.0: [(fx + R * 1.35 * math.cos(q) - 0.10 * z, R * math.sin(q), D2 + z) for q in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
    for z0, z1, r, m in ((0, 1.75, 0.70, "paint:red"), (1.75, 1.95, 0.72, white), (1.95, 2.15, 0.70, "paint:red"), (2.15, 2.75, 0.72, IRON)):
        A, B_ = O(r, z0), O(r, z1); add(m, (Round(A + B_), [(i, (i + 1) % 20, 20 + (i + 1) % 20, 20 + i) for i in range(20)]))
    add(DARK, (O(0.68, 2.70), [tuple(range(20))])); add(IRON, rod(O(0.72, 2.74), 0.03, 5, True))
    with Q.near(110):
        for s in (-1, 1):
            add(white, rod([(fx + 1.7, s * 1.5, D2), (fx + 1.7, s * 1.5, D2 + 0.9), (fx + 1.76, s * 1.5, D2 + 1.12), (fx + 1.95, s * 1.5, D2 + 1.22)], 0.13, 10, taper=(1, 1, 1.2, 2.0))); add("paint:red", turned([(0.24, 0), (0.0001, 0.004)], (fx + 1.955, s * 1.5, D2 + 1.22), 10, RY(math.pi / 2)))
            for k in range(2):                               # rafts in their drums
                x = fx - 1.6 - k * 1.45; add(white, turned([(0.0001, -0.55), (0.24, -0.53), (0.29, -0.46), (0.29, 0.46), (0.24, 0.53), (0.0001, 0.55)], (x, s * 2.45, D2 + 0.42), 12, RY(math.pi / 2))); add(IRON, *[rod([(x + q, s * 2.45 + 0.3 * math.cos(e), D2 + 0.42 + 0.3 * math.sin(e)) for e in np.linspace(0, 2 * math.pi, 12, endpoint=False)], 0.012, 4, True) for q in (-0.25, 0.25)], *[bar((x + q, s * 2.2, D2 + 0.08), (x + q, s * 2.7, D2 + 0.08), 0.06, 0.12) for q in (-0.3, 0.3)])
        for x in (a + 2.0, a + 7.0, a + 12.0):               # lifebuoys on the rail
            for s in (-1, 1):
                add("paint:red", ring((x, s * 2.93, D2 + 0.72), 0.26, 0.055, "y", 18, 7))
        pic("vests", ((fx - 0.9, 1.25, D2 + 0.12), (fx - 2.5, 1.25, D2 + 0.12), (fx - 2.5, 1.25, D2 + 0.53), (fx - 0.9, 1.25, D2 + 0.53))); box(TIMBER, fx - 2.55, fx - 0.85, 0.30, 1.24, D2, D2 + 0.6, c=0.02)
    # mast on the wheelhouse, a string of lamps from stem to stern, deck lamps
    mx, mz = w0 + 0.5, D2 + 2.42
    add(TIMBER, rod([(mx, 0, mz), (mx - 0.25, 0, mz + 4.3)], 0.075, 8, taper=(1.2, 0.6))); add(white, bar((mx - 0.13, -0.9, mz + 2.2), (mx - 0.13, 0.9, mz + 2.2), 0.05), cham(mx - 0.1, mx + 0.35, -0.65, 0.65, mz + 1.45, mz + 1.58, 0.03))
    top, stem, tail = Vector((mx - 0.24, 0, mz + 4.1)), Vector((X(0.985), 0, h.sheer(0.985) + 0.9)), Vector((X(0.03), 0, D2 + 2.6))
    add(white, rod([(X(0.985), 0, h.sheer(0.985) - 0.3), stem], 0.03, 6), rod([(X(0.03), 0, D2), tail], 0.035, 6))
    for p, q, k in ((stem, top, 9), (top, tail, 13)):
        pts = sag(p, q, 0.35, k + 1); add(IRON, rod(pts, 0.012, 3))
        for c in pts[1:-1]:
            add("Deck lamp", turned([(0.0001, -0.115), (0.042, -0.08), (0.03, -0.03), (0.0001, -0.02)], c, 6))
        m_ = pts[len(pts) // 2]; lit(m_[0], m_[1], m_[2] - 0.3, 90, 2600, 1.2)
    for s, m, c in ((1, "Red lamp", (1.0, 0.045, 0.02)), (-1, "Green lamp", (0.04, 1.0, 0.35))):
        add(m, turned([(0.05, 0), (0.06, 0.03), (0.06, 0.13), (0.0001, 0.16)], (w1 - 0.3, s * 2.12, D2 + 2.0), 8)); add(IRON, cube(w1 - 0.6, w1 - 0.2, s * 1.76, s * 2.05, D2 + 1.95, D2 + 1.99))
    for x in (a + 1.6, a + 5.2, a + 8.8, a + 12.4, a + 16.0):
        for s in (-1, 1):
            deck_lamp(x, s * 2.80, D1 - 0.09, 42 if s > 0 else 26, guard=False)
    deck_lamp(X(0.07), 0, D1 - 0.09, 70, guard=False); lit(fx - 3.0, 0, D2 + 2.6, 60, 2700, 0.6)
    # foredeck: windlass, anchor, bitts
    with Q.near(110):
        z = h.sheer(0.9) - 0.30; add(IRON, rod([(X(0.90), -0.55, z + 0.35), (X(0.90), 0.55, z + 0.35)], 0.16, 12), *[cham(X(0.90) - 0.22, X(0.90) + 0.22, y - 0.04, y + 0.04, z, z + 0.5, 0.02) for y in (-0.35, 0.35)])
        for t, y in ((0.90, 1.0), (0.90, -1.0), (0.05, 2.0), (0.05, -2.0)):
            zz = D0 if t < 0.5 else h.sheer(t) - 0.31; add(IRON, *[turned([(0.10, 0), (0.09, 0.4), (0.13, 0.42), (0.13, 0.48), (0.0001, 0.5)], (X(t) + e, y, zz), 10) for e in (-0.2, 0.2)])
    return h


def casing(a, b, c, d, deep=0.13, m="Paint cream", t=0.09, sill=True):
    """Boards round an opening in a boarded wall (the wall's face is y 0) and the lining of the hole behind them."""
    for p, q, r, s in ((a - t, a, c if sill else c, d + t), (b, b + t, c, d + t), (a - 0.001, b + 0.001, d, d + t)):
        box(m, p, q, -0.045, 0.02, r, s, c=0.006)
    if sill:
        box(m, a - t - 0.03, b + t + 0.03, -0.085, deep, c - 0.055, c, c=0.01)
    add(m, quad((a, 0, c), (a, deep, c), (a, deep, d), (a, 0, d)), quad((b, deep, c), (b, 0, c), (b, 0, d), (b, deep, d)), quad((a, 0, d), (a, deep, d), (b, deep, d), (b, 0, d)))


def report():
    """What the block costs, for the log."""
    n, far, used = 0, 0, {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop"):
            t = sum(p.loop_total - 2 for p in o.data.polygons); n += t; far += 0 if o.get("reach") else t
            for m in o.data.materials:
                used[m.name] = used.get(m.name, 0) + t
    print("COST", n, "triangles,", far, "without reach,", len(used), "materials:", ", ".join(f"{k} {v}" for k, v in sorted(used.items(), key=lambda q: -q[1])), flush=True)
