"""The shop kit: shopfronts, signs, neon, awnings, posters. The light that paints the wet street.

  from city import *; import shops
  block("bellrow")
  for f in fronts("bell"):
      with f.at(6.0): shops.shopfront(5.2, "diner", state="open", seed=3)      # fills an opening 5.2 wide, 3.75 high
      with f.at(12.0): shops.blade_sign("KEYS", z=3.2)

Everything is modelled at the origin facing -Y: y = 0 is the building line, x to the right, z = 0 the pavement. Fine work
is already inside near(), so do not wrap a call in another near(). Same seed, same shop. Give neighbours different seeds.

SHOPFRONT
  shopfront(w, kind, name=None, state="open", seed=0, awning=None, sign="painted", depth=None, back=True)
    w       2.4 to 9 m. Glass at y 0.25, everything within y 0..0.30 but cornice, awning, lamps and signs.
    kind    see KINDS (list(shops.KINDS)). diner, bar, laundrette, noodle bar, record shop and bookshop have a modelled
            room when open; the rest show a room_pane at y 1.10. Returns dict(depth=, name=, state=): keep the building
            behind the bay empty that deep. depth= caps a modelled room (2.5 to 4.0), depth=0 forces the pane.
            Keep modelled rooms to 6 m wide or less: a bar or noodle bar at 8 m is over 15,000 triangles.
    name    any text; None takes one of the kind's own names by seed. Letters: A-Z 0-9 & ' . , - / $ !
    state   "open", "closed", "shuttered", "empty". On a rainy night about 1 in 4 is lit: shops.night(n, rng) deals states.
            Half of the closed ones have one lamp left on at the back, by seed.
    awning  None: none. "green" "red" "navy" "black" "plum" "teal" "orange" cloth; add " folded" or " torn".
    sign    "painted" fascia, "neon" tubes on it, "box" lit opal box, "letters" standing metal letters.
SIGNS (all bolt to a wall at y = 0 unless said; z is the height of the bottom, or of the bracket for hanging ones)
  blade_sign(text, z=2.9, w=0.9, h=0.6, out=1.0, shape="board", lit=False, paint="green", style="gilt")   hangs out over the pavement
  box_sign(text, w=2.4, h=0.5, z=2.8, light="warm", style="black", lit=True, hang=False)                 opal lightbox, flat or hung out
  neon_sign(what, h=0.4, z=2.6, color="red", board=True, dead=(), lit=True, y=-0.02)                      text, or a shape in SHAPES
  roof_sign(text, h=1.6, color="red", legs=1.2, dead=(), lit=True)       stands on a roof at z = 0, scaffold behind it
  hotel_sign(text="HOTEL", h=0.62, z=4.2, color="red", out=0.25, dead=(), lit=True)     tall blade, letters down it
  pharmacy_cross(z=3.0, size=0.8, out=0.9, lit=True), clock_sign(z=3.4, d=0.8, out=0.9, time=(11, 8), lit=True), barber_pole(z=1.5, lit=True)
  painted_wall_ad(which="soap", w=4.6, z=5)       ghost advert on brick: soap, tires, coal
  menu_board(which="chalk0", w=0.6, z=1.1, stand=False), for_lease(w=1.2, z=1.6), parking_sign("parking", post=True), lot_sign(w=2.4, z=3)
  poster_board(names=None, w=2.2, h=1.5, z=0.9, seed=0), flyposter_patch(w=2.4, h=1.8, z=0.4, seed=0), theatre_poster(name, w=0.8, z=0.9, lit=True)
  awning(w, depth=1.25, drop=0.75, z=2.92, cloth="green", state="open")      state: open, torn, folded
  gooseneck(x, z, lit=True), lanterns(n, w, z, lit=True)
LIGHT: every lit thing brings its own lamps on layer "night". GAIN (below) scales them all; the sign itself does not change.
Names for posters, chips and pictures are in art/shops_sheet.json. pic(), type_() and neon() below work for your own parts."""
import json
import math
import random
from contextlib import contextmanager

import bpy
import numpy as np
from mathutils import Matrix, Vector

import kit as K
from city import near, room_pane
from kit import ART, MATS, C, glass, glow, kelvin, light, mat, put

BOOK = json.loads((ART / "shops_sheet.json").read_text())
TYPE = BOOK["type"]
WHERE = {n: (s, r) for s in ("paint", "lit", "cut") for n, r in BOOK[s].items()}
NIGHT = "night"

# ---------------------------------------------------------------- materials: 23, each made once
PAINT = dict(green=(0.022, 0.075, 0.042), oxblood=(0.115, 0.014, 0.012), navy=(0.016, 0.030, 0.075), black=(0.017, 0.016, 0.016), cream=(0.42, 0.35, 0.22))
NEON = dict(red=((1.0, 0.012, 0.006), 6.5), amber=((1.0, 0.20, 0.012), 5), white=((1.0, 0.58, 0.27), 4.5), green=((0.03, 1.0, 0.16), 3.2), teal=((0.02, 0.80, 0.60), 3.2), pink=((1.0, 0.04, 0.20), 5.5), blue=((0.05, 0.16, 1.0), 8))
THROW = dict(red=(1.0, 0.05, 0.025), amber=(1.0, 0.36, 0.06), white=(1.0, 0.66, 0.36), green=(0.12, 1.0, 0.32), teal=(0.08, 0.85, 0.70), pink=(1.0, 0.13, 0.32), blue=(0.12, 0.26, 1.0), cold=(0.72, 0.88, 1.0), warm=(1.0, 0.62, 0.30))


def M(n):
    """The kit's materials by short name."""
    full = NAMES[n]
    if full in MATS:
        return bpy.data.materials[full]
    if n in PAINT:
        return mat(full, None, 1.0, PAINT[n], 0.34, coat=0.35, dirt=0.55, wear=0.25, stain=0.30, stain_scale=1.6, low=0.35)
    if n == "timber":
        return mat(full, "walnut_veneer", 1.1, (0.085, 0.040, 0.018), (0.2, 0.55), coat=0.4, dirt=0.5, wear=0.2, stain=0.3, stain_scale=2.0, low=0.3)
    if n == "brass":
        return mat(full, None, 1, (0.58, 0.36, 0.13), 0.30, metal=1.0, dirt=0.5, stain=0.45, stain_scale=7)
    if n == "steel":
        return mat(full, None, 1, (0.46, 0.47, 0.48), 0.27, metal=1.0, dirt=0.5, stain=0.4, stain_scale=5)
    if n == "tile":
        return mat(full, "square_tiled_wall", 1.5, (0.060, 0.075, 0.068), (0.05, 0.4), coat=0.5, dirt=0.5, stain=0.3, stain_scale=1.5, low=0.3)
    if n == "glass":
        return glass(full, (0.90, 0.94, 0.92), dirt=0.16, rough=0.02, rain=True)
    if n == "art":
        return mat(full, image=ART / "shops_paint.png", rough=0.52, coat=0.12, dirt=0.35, stain=0.18, stain_scale=2.0)
    if n == "lit":
        return mat(full, image=ART / "shops_lit.png", rough=0.30, coat=0.3, dirt=0.0, stain=0.0, emit=(1.9, NIGHT))
    if n == "off":
        return mat(full, image=ART / "shops_lit.png", rough=0.30, coat=0.3, dirt=0.35, stain=0.15, gain=0.45)
    if n == "cut":
        return mat(full, image=ART / "shops_cut.png", rough=0.80, coat=0.0, dirt=0.15, stain=0.15, cutout=True)
    if n == "dead":
        return mat(full, None, 1, (0.20, 0.20, 0.19), 0.10, coat=0.8, dirt=0.2, stain=0.3, stain_scale=9)
    if n == "tube":
        return glow(full, (0.80, 0.92, 1.0), 7, NIGHT)
    c, p = NEON[n[5:]]
    return glow(full, c, p, NIGHT)


NAMES = {**{k: "Shop paint " + k for k in PAINT}, **dict(timber="Shop timber", brass="Shop brass", steel="Shop steel", tile="Shop tile", glass="Shop glass", art="Shop art", lit="Shop art lit", off="Shop art unlit", cut="Shop art cut", dead="Neon dead", tube="Shop cold tube"), **{"neon." + k: "Neon " + k for k in NEON}}
GRAIN = {"timber"}


# ---------------------------------------------------------------- a bag of parts: everything goes in here, and comes out as one mesh a material
class Bag:
    """Collects shapes, then done() makes one object for each material. A finish is a material's short name, "chip:red" (a colour
    from the sheet), "glow:white" (a colour that shines) or "pic:NAME" (a picture stretched over the part)."""
    def __init__(b, rng=None):
        b.q, b.m, b.rng = {}, Matrix.Identity(4), rng or random.Random(1)

    @contextmanager
    def at(b, x=0, y=0, z=0, yaw=0.0, tilt=0.0, roll=0.0, scale=1.0):
        """yaw about z, tilt about x (positive leans the top away from the street), roll about y; in degrees."""
        had = b.m
        r = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(-tilt), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
        b.m = had @ Matrix.Translation((x, y, z)) @ r @ Matrix.Scale(scale, 4)
        yield b
        b.m = had

    def add(b, finish, v, f, uv=None, nor=None, smooth=None):
        """v: points. f: faces, seen from outside anticlockwise. uv: one pair for each corner. smooth: angle under which edges are rounded off."""
        v = np.asarray(v, float)
        fn = []
        for q in f:                                           # a face's own normal (Newell)
            p = v[list(q)]
            r = np.roll(p, -1, 0)
            n = np.array([((p[:, 1] - r[:, 1]) * (p[:, 2] + r[:, 2])).sum(), ((p[:, 2] - r[:, 2]) * (p[:, 0] + r[:, 0])).sum(), ((p[:, 0] - r[:, 0]) * (p[:, 1] + r[:, 1])).sum()])
            fn.append(n / (np.linalg.norm(n) or 1))
        if nor is None:
            if smooth:
                by = {}
                for i, q in enumerate(f):
                    for k in q:
                        by.setdefault(k, []).append(i)
                lim, nor = math.cos(math.radians(smooth)), []
                for i, q in enumerate(f):
                    for k in q:
                        s = sum((fn[j] for j in by[k] if fn[j] @ fn[i] > lim), np.zeros(3))
                        nor.append(s / (np.linalg.norm(s) or 1))
            else:
                nor = [fn[i] for i, q in enumerate(f) for _ in q]
        kind, _, pic_ = finish.partition(":")
        if kind == "chip":
            m, box_ = "art", BOOK["paint"]["chip." + pic_]
        elif kind == "glow":
            m, box_ = "lit", BOOK["lit"]["chip." + pic_]
        elif kind == "pic":
            s, box_ = WHERE[pic_]
            m = dict(paint="art", lit="lit", cut="cut")[s]
        elif kind == "dim":
            m, box_ = "off", BOOK["lit"][pic_]
        else:
            m, box_ = kind, None
        if uv is None:
            lo, size = v.min(0), np.maximum(np.ptp(v, axis=0), 1e-6)
            tile = 1.0
            if box_ is None:
                M(m)
                tile = MATS[NAMES[m]].get("tile", 1.0) or 1.0
            off = (b.rng.uniform(0, 7), b.rng.uniform(0, 7))
            uv = []
            for i, q in enumerate(f):
                a = int(np.abs(fn[i]).argmax())
                p, r = ((1, 2), (0, 2), (0, 1))[a]
                for k in q:
                    if box_ is None:
                        s, t = v[k][p] / tile, v[k][r] / tile
                        if m in GRAIN and size[p] > size[r]:
                            s, t = t, s
                        uv.append((s + off[0], t + off[1]))
                    else:
                        s, t = (v[k][p] - lo[p]) / size[p], (v[k][r] - lo[r]) / size[r]
                        if (a == 0 and fn[i][0] < 0) or (a == 1 and fn[i][1] > 0):
                            s = 1 - s
                        uv.append((box_[0] + (box_[2] - box_[0]) * (0.02 + 0.96 * s), box_[1] + (box_[3] - box_[1]) * (0.02 + 0.96 * t)))
        q = b.q.setdefault(m, ([], [], [], []))
        base = len(q[0])
        m3 = b.m.to_3x3().normalized()
        q[0].extend(tuple(b.m @ Vector(p)) for p in v)
        q[1].extend(tuple(k + base for k in g) for g in f)
        q[2].extend(uv)
        q[3].extend(tuple(m3 @ Vector(n)) for n in nor)

    # ---- shapes
    def box(b, x, y, z, w, d, h, finish, bevel=0.0, skip=""):
        """Centred in x and y, standing on z. skip leaves out hidden sides: b(ack) f(ront) u(p) d(own) l(eft) r(ight)."""
        X, Y = w / 2, d / 2
        if not bevel:
            v = [(x + sx * X, y + sy * Y, z + sz * h) for sz in (0, 1) for sy in (-1, 1) for sx in (-1, 1)]
            s = dict(d=(0, 2, 3, 1), u=(4, 5, 7, 6), f=(0, 1, 5, 4), b=(2, 6, 7, 3), l=(0, 4, 6, 2), r=(1, 3, 7, 5))
            return b.add(finish, v, [q for k, q in s.items() if k not in skip])
        c = min(bevel, X * 0.9, Y * 0.9, h * 0.45)
        cen, half = np.array((x, y, z + h / 2)), np.array((X, Y, h / 2))
        v, n, idx, f = [], [], {}, []
        for a in range(3):
            for s in (-1, 1):
                p, r = (a + 1) % 3, (a + 2) % 3
                for sp in (-1, 1):
                    for sr in (-1, 1):
                        q = np.zeros(3); q[a], q[p], q[r] = s * half[a], sp * (half[p] - c), sr * (half[r] - c)
                        m = np.zeros(3); m[a] = s
                        sg = [0, 0, 0]; sg[a], sg[p], sg[r] = s, sp, sr
                        idx[(a, tuple(sg))] = len(v); v.append(cen + q); n.append(m)
        def face(k):
            p = [v[i] for i in k]; w_ = np.cross(p[1] - p[0], p[2] - p[0])
            f.append(tuple(k) if w_ @ (sum(p) / len(p) - cen) > 0 else tuple(k[::-1]))
        for a in range(3):
            p, r = (a + 1) % 3, (a + 2) % 3
            for s in (-1, 1):
                g = []
                for sp, sr in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    sg = [0, 0, 0]; sg[a], sg[p], sg[r] = s, sp, sr; g.append(idx[(a, tuple(sg))])
                face(g)
            for sp in (-1, 1):                                # the edges that run along axis a
                for sr in (-1, 1):
                    k = []
                    for q, s in ((p, -1), (p, 1), (r, 1), (r, -1)):
                        sg = [0, 0, 0]; sg[a], sg[p], sg[r] = s, sp, sr; k.append(idx[(q, tuple(sg))])
                    face(k)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    face([idx[(a, (sx, sy, sz))] for a in range(3)])
        b.add(finish, v, f, nor=[n[i] for q in f for i in q])

    def quad(b, p, finish, uv=None):
        b.add(finish, p, [(0, 1, 2, 3)], uv)

    def pane(b, x, y, z, w, h, finish="glass", thick=0.0):
        b.quad([(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], finish)

    def pic(b, name, x, y, z, w, h=None, lit=None, crop=None, face=None):
        """A picture from the sheets, bottom centre at x, y, z. crop = (u0, v0, u1, v1) within it. lit=False: a sign box with its tubes off."""
        s, r = WHERE[name]
        h = h or w / r[4]
        u0, v0, u1, v1 = r[:4]
        if crop:
            u0, v0, u1, v1 = u0 + (u1 - u0) * crop[0], v0 + (v1 - v0) * crop[1], u0 + (u1 - u0) * crop[2], v0 + (v1 - v0) * crop[3]
        m = dict(paint="art", lit="lit" if lit is not False else "off", cut="cut")[s]
        b.add(m, [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], [(0, 1, 2, 3)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        return h

    def extrude(b, prof, x0, x1, finish, caps=True, smooth=0, closed=False):
        """A moulding along x. prof: (y, z) up the front and back over the top."""
        n = len(prof)
        v = [(x0, *p) for p in prof] + [(x1, *p) for p in prof]
        f = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n if closed else n - 1)]
        b.add(finish, v, f, smooth=smooth)
        if caps:
            b.add(finish, v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))])

    def plate(b, outline, y0, y1, finish, back=False, side=None):
        """A flat shape in x, z with thickness: face at y0 (nearer the street), sides to y1. outline anticlockwise from the street."""
        n = len(outline)
        v = [(x, y0, z) for x, z in outline] + [(x, y1, z) for x, z in outline]
        b.add(finish, v, [tuple(range(n))] + ([tuple(range(2 * n - 1, n - 1, -1))] if back else []))
        b.add(side or finish, v, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], smooth=40)

    def tube(b, pts, r, finish, sides=5, closed=False, caps=False):
        p = [Vector(q) for q in pts]
        n = len(p)
        t = [((p[(i + 1) % n] if closed or i < n - 1 else p[i]) - (p[i - 1] if closed or i else p[i])).normalized() for i in range(n)]
        u = t[0].orthogonal().normalized()
        v, nor = [], []
        for i in range(n):
            u = (u - t[i] * u.dot(t[i])).normalized()
            w = t[i].cross(u)
            for k in range(sides):
                a = 2 * math.pi * k / sides
                d = u * math.cos(a) + w * math.sin(a)
                v.append(p[i] + d * r); nor.append(d)
        f = [(i * sides + k, i * sides + (k + 1) % sides, ((i + 1) % n) * sides + (k + 1) % sides, ((i + 1) % n) * sides + k) for i in range(n if closed else n - 1) for k in range(sides)]
        b.add(finish, v, f, nor=[nor[i] for q in f for i in q])
        if caps:
            b.add(finish, v[:sides], [tuple(range(sides))[::-1]]); b.add(finish, v[-sides:], [tuple(range(sides))])

    def rod(b, p, q, r, finish, sides=5):
        b.tube([p, q], r, finish, sides, caps=True)

    def lathe(b, prof, x, y, z, finish, sides=10, smooth=40, squash=1.0):
        """prof: (radius, height) from the bottom up. squash flattens it front to back."""
        n = len(prof)
        v = [(x + r * math.cos(a), y + r * math.sin(a) * squash, z + h) for r, h in prof for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
        f = []
        for j in range(n - 1):                                  # where the turning closes to a point, one triangle, not two
            for i in range(sides):
                k = (i + 1) % sides; q = [j * sides + i, j * sides + k, (j + 1) * sides + k, (j + 1) * sides + i]
                f.append(tuple(q[:3] if prof[j + 1][0] < 1e-6 else (q[0], q[2], q[3]) if prof[j][0] < 1e-6 else q))
        b.add(finish, v, f, smooth=smooth)

    def done(b, name="Shop"):
        out = []
        for m, (v, f, uv, nor) in b.q.items():
            d = bpy.data.meshes.new(f"{name} {m}")
            d.from_pydata(v, [], f)
            d.materials.append(M(m))
            d.uv_layers.new(name="Tile").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
            d.shade_smooth()
            d.normals_split_custom_set(nor)
            o = put(d, f"{name} {m}")
            o["own"] = True
            if m == "cut":
                o.visible_shadow = False                      # letters must not dirty the board they are painted on
            out.append(o)
        b.q = {}
        return out

    def tris(b):
        return sum(len(g) - 2 for q in b.q.values() for g in q[1])


@contextmanager
def bags(name, rng=None, fine=45, close=None):
    """Two bags: the shell, always drawn, and the fine work, only from near by."""
    a, b = Bag(rng), Bag(rng)
    yield a, b
    a.done(name)
    with near(fine):
        b.done(name + " fine")


# ---------------------------------------------------------------- lettering
def type_(b, text, style, x, y, z, h, fit=None, gap=0.03, align="c", missing=(), arch=0.0):
    """Sign painter's letters from the sheet, facing -Y, baseline at z, capitals h high. fit: greatest width. Returns the width used."""
    t = TYPE[style]
    G, kern = t["glyphs"], t["kern"]
    if not any(c.islower() for c in G):
        text = text.upper()
    pen, spots = 0.0, []
    for i, c in enumerate(text):
        if i:
            pen += kern.get(text[i - 1] + c, 0) + (gap if style != "script" else 0)
        if c in G:
            spots.append((i, c, pen)); pen += G[c][8]
        else:
            pen += 0.34
    if fit and pen * h > fit:
        h *= fit / (pen * h)
    left = x - pen * h * dict(l=0, c=0.5, r=1)[align]
    v, f, uv = [], [], []
    for i, c, p in spots:
        if i in missing:
            continue
        u0, v0, u1, v1, ox, oz, gw, gh, _ = G[c]
        a, z0 = left + (p + ox) * h, z + oz * h
        if arch:
            z0 += arch * (1 - ((a + gw * h / 2 - x) / (pen * h / 2)) ** 2)
        n = len(v)
        v += [(a, y, z0), (a + gw * h, y, z0), (a + gw * h, y, z0 + gh * h), (a, y, z0 + gh * h)]
        f.append((n, n + 1, n + 2, n + 3)); uv += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if f:
        b.add("cut", v, f, uv)
    return pen * h


_solid = {}


def solid(text, font="/System/Library/Fonts/Supplemental/Futura.ttc", res=2):
    """Letters as flat outlines with holes: (points, faces, edge loops, width), capitals 1 high."""
    if text not in _solid:
        d = bpy.data.curves.new("t", "FONT")
        d.body, d.font, d.resolution_u, d.fill_mode = text, bpy.data.fonts.load(font, check_existing=True), res, "FRONT"
        d.align_x = "CENTER"
        o = bpy.data.objects.new("t", d); C.scene.collection.objects.link(o)
        C.view_layer.update()
        e = o.evaluated_get(C.evaluated_depsgraph_get()); m = e.to_mesh()
        co = [(round(p.co.x, 5), round(p.co.y, 5)) for p in m.vertices]
        uniq = {}; idx = [uniq.setdefault(c, len(uniq)) for c in co]
        f = [tuple(idx[i] for i in q.vertices) for q in m.polygons]
        e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(d)
        p = np.array(list(uniq)); p = p / p[:, 1].max()
        good = []
        for q in f:
            a = p[list(q)]; r = np.roll(a, -1, 0)
            good.append(q if (a[:, 0] * r[:, 1] - r[:, 0] * a[:, 1]).sum() > 0 else q[::-1])
        ed = {}
        for q in good:
            for i, j in zip(q, q[1:] + q[:1]):
                ed[(i, j)] = 1
        rim = [k for k in ed if (k[1], k[0]) not in ed]
        _solid[text] = (p, good, rim, float(np.ptp(p[:, 0])))
    return _solid[text]


def channel(b, text, x, y, z, h, face, side="steel", deep=0.06, fit=None):
    """Standing letters with real sides. y is the face; they reach back by deep. Returns their width."""
    p, f, rim, w = solid(text)
    if fit and w * h > fit:
        h *= fit / (w * h)
    n = len(p)
    v = [(x + a * h, y, z + c * h) for a, c in p] + [(x + a * h, y + deep, z + c * h) for a, c in p]
    b.add(face, v[:n], f)
    b.add(side, v, [(n + j, n + i, i, j)[::-1] for i, j in rim], smooth=40)
    return w * h


# ---------------------------------------------------------------- neon: one line of glass, bent
def arc(cx, cz, rx, rz, a0, a1, step=18):
    n = max(2, int(abs(a1 - a0) / step) + 1)
    return [(cx + rx * math.cos(a), cz + rz * math.sin(a)) for a in np.radians(np.linspace(a0, a1, n))]


def bend(p, r=0.07):
    """Round every corner of a line: glass will not take a sharp one."""
    out = [p[0]]
    for a, q, c in zip(p, p[1:], p[2:]):
        a, q, c = Vector(a), Vector(q), Vector(c)
        u, w = a - q, c - q
        if u.length < 1e-6 or w.length < 1e-6 or u.angle(w) > 2.75:
            out.append(tuple(q)); continue
        k = min(r, u.length * 0.45, w.length * 0.45)
        s, e = q + u.normalized() * k, q + w.normalized() * k
        out += [tuple(s.lerp(q, t).lerp(q.lerp(e, t), t)) for t in (0, 0.5, 1)]
    return out + [p[-1]]


_o = lambda w=0.82: [arc(w / 2, 0.5, w / 2, 0.5, 80, 432)]
STROKES = {                                                     # width, lines
    "A": (0.74, [bend([(0, 0), (0.37, 1), (0.74, 0)]), [(0.13, 0.33), (0.61, 0.33)]]),
    "B": (0.60, [bend([(0.02, 0.53), (0.02, 1), (0.3, 1)]) + arc(0.30, 0.765, 0.24, 0.235, 90, -90) + [(0.05, 0.53), ] + [(0.32, 0.53)] + arc(0.32, 0.265, 0.28, 0.265, 90, -90) + bend([(0.3, 0), (0.0, 0), (0.0, 0.46)])]),
    "C": (0.74, [arc(0.43, 0.5, 0.43, 0.5, 48, 312)]),
    "D": (0.72, [bend([(0, 0.06), (0, 1), (0.24, 1)]) + arc(0.24, 0.5, 0.48, 0.5, 90, -90) + [(0.05, 0)]]),
    "E": (0.54, [bend([(0.54, 1), (0, 1), (0, 0), (0.54, 0)]), [(0.04, 0.52), (0.46, 0.52)]]),
    "F": (0.52, [bend([(0.52, 1), (0, 1), (0, 0)]), [(0.04, 0.52), (0.44, 0.52)]]),
    "G": (0.80, [arc(0.43, 0.5, 0.43, 0.5, 48, 330) + bend([(0.80, 0.27), (0.80, 0.46), (0.48, 0.46)])]),
    "H": (0.64, [[(0, 0), (0, 1)], [(0.64, 0), (0.64, 1)], [(0.04, 0.52), (0.60, 0.52)]]),
    "I": (0.06, [[(0.03, 0), (0.03, 1)]]),
    "J": (0.46, [[(0.46, 1), (0.46, 0.25)] + arc(0.23, 0.24, 0.23, 0.24, 0, -170)]),
    "K": (0.62, [[(0, 0), (0, 1)], bend([(0.58, 1), (0.05, 0.46), (0.62, 0)], 0.03)]),
    "L": (0.50, [bend([(0, 1), (0, 0), (0.50, 0)])]),
    "M": (0.86, [bend([(0, 0), (0.08, 1), (0.43, 0.22), (0.78, 1), (0.86, 0)])]),
    "N": (0.66, [bend([(0, 0), (0, 1), (0.66, 0), (0.66, 1)])]),
    "O": (0.86, _o(0.86)),
    "P": (0.56, [bend([(0, 0), (0, 1), (0.28, 1)]) + arc(0.28, 0.75, 0.28, 0.25, 90, -90) + [(0.05, 0.5)]]),
    "Q": (0.86, _o(0.86) + [[(0.52, 0.26), (0.88, -0.06)]]),
    "R": (0.60, [bend([(0, 0), (0, 1), (0.28, 1)]) + arc(0.28, 0.75, 0.28, 0.25, 90, -90) + [(0.05, 0.5)], [(0.26, 0.47), (0.60, 0)]]),
    "S": (0.58, [arc(0.30, 0.755, 0.26, 0.245, 28, 262) + arc(0.29, 0.255, 0.29, 0.255, 80, -152)]),
    "T": (0.60, [[(0, 1), (0.60, 1)], [(0.30, 0.95), (0.30, 0)]]),
    "U": (0.66, [[(0, 1), (0, 0.33)] + arc(0.33, 0.33, 0.33, 0.33, 180, 360) + [(0.66, 1)]]),
    "V": (0.70, [bend([(0, 1), (0.35, 0), (0.70, 1)])]),
    "W": (1.02, [bend([(0, 1), (0.25, 0), (0.51, 0.82), (0.77, 0), (1.02, 1)])]),
    "X": (0.66, [[(0, 1), (0.66, 0)], [(0.66, 1), (0.37, 0.56)], [(0.29, 0.44), (0, 0)]]),
    "Y": (0.68, [bend([(0, 1), (0.34, 0.46), (0.68, 1)]), [(0.34, 0.42), (0.34, 0)]]),
    "Z": (0.60, [bend([(0, 1), (0.60, 1), (0, 0), (0.60, 0)])]),
    "0": (0.62, _o(0.62)), "1": (0.22, [bend([(0, 0.80), (0.2, 1), (0.2, 0)])]),
    "2": (0.58, [arc(0.29, 0.73, 0.28, 0.27, 165, -30) + bend([(0.5, 0.52), (0.02, 0), (0.58, 0)])]),
    "3": (0.56, [arc(0.27, 0.75, 0.25, 0.25, 150, -80) + arc(0.27, 0.26, 0.29, 0.26, 80, -150)]),
    "4": (0.62, [bend([(0.48, 0), (0.48, 1), (0, 0.28), (0.62, 0.28)])]),
    "5": (0.56, [bend([(0.52, 1), (0.10, 1), (0.05, 0.58)]) + arc(0.26, 0.31, 0.30, 0.31, 125, -145)]),
    "6": (0.60, [[(0.48, 1)] + arc(0.30, 0.31, 0.30, 0.31, 160, 510)]),
    "7": (0.56, [bend([(0, 1), (0.56, 1), (0.16, 0)])]),
    "8": (0.58, [arc(0.29, 0.76, 0.24, 0.24, -90, 270) + arc(0.29, 0.26, 0.29, 0.26, 90, -270)]),
    "9": (0.60, [arc(0.30, 0.69, 0.30, 0.31, -20, 330) + [(0.12, 0)]]),
    "&": (0.76, [bend([(0.74, 0.02), (0.18, 0.66)]) + arc(0.34, 0.80, 0.19, 0.20, 190, -20) + [(0.12, 0.42)] + arc(0.30, 0.24, 0.29, 0.24, 150, 330) + [(0.72, 0.46)]]),
    "'": (0.06, [[(0.03, 1), (0.03, 0.76)]]), ".": (0.08, [[(0.0, 0.0), (0.07, 0.0)]]), "-": (0.34, [[(0, 0.48), (0.34, 0.48)]]), "!": (0.06, [[(0.03, 1), (0.03, 0.26)], [(0.0, 0.02), (0.06, 0.02)]]),
    "$": (0.58, [arc(0.30, 0.72, 0.26, 0.22, 28, 262) + arc(0.29, 0.28, 0.29, 0.22, 80, -152), [(0.29, 1.06), (0.29, -0.06)]]),
    "/": (0.4, [[(0, 0), (0.4, 1)]])}
_steam = lambda x, z, h=0.3: [(x + 0.035 * math.sin(t * 6.28), z + h * t) for t in np.linspace(0, 1, 7)]
SHAPES = {                                                      # width and height about 1; (colour, line)
    "glass": [("green", bend([(0.02, 0.98), (0.98, 0.98), (0.5, 0.46), (0.02, 0.98)], 0.03)), ("white", [(0.5, 0.44), (0.5, 0.05)]), ("white", [(0.22, 0.02), (0.78, 0.02)]), ("red", arc(0.66, 0.86, 0.07, 0.07, 0, 330)), ("amber", [(0.74, 0.92), (0.94, 1.16)])],
    "cup": [("white", bend([(0.05, 0.58), (0.05, 0.1), (0.2, 0), (0.6, 0), (0.74, 0.1), (0.74, 0.58), (0.08, 0.58)], 0.12)), ("white", arc(0.76, 0.34, 0.2, 0.16, 80, -80)), ("teal", _steam(0.26, 0.66)), ("teal", _steam(0.42, 0.70)), ("teal", _steam(0.58, 0.66))],
    "bowl": [("red", [(0.0, 0.5), (1.0, 0.5)] + arc(0.5, 0.5, 0.48, 0.44, 0, -180)), ("red", [(0.3, 0.02), (0.7, 0.02)]), ("amber", [(0.45, 0.56), (1.08, 1.02)]), ("amber", [(0.55, 0.55), (1.14, 0.90)]), ("white", _steam(0.22, 0.58)), ("white", _steam(0.36, 0.62, 0.34))],
    "record": [("red", arc(0.5, 0.5, 0.5, 0.5, 0, 350, 20)), ("amber", arc(0.5, 0.5, 0.17, 0.17, 0, 340, 30)), ("white", arc(0.5, 0.5, 0.38, 0.38, 20, 70)), ("white", arc(0.5, 0.5, 0.38, 0.38, 200, 250))],
    "fish": [("teal", arc(0.42, 0.42, 0.42, 0.26, 20, 340)), ("teal", bend([(0.80, 0.50), (1.04, 0.70), (0.98, 0.42), (1.04, 0.14), (0.80, 0.34)], 0.05)), ("white", arc(0.2, 0.48, 0.03, 0.03, 0, 320, 40))],
    "key": [("amber", arc(0.22, 0.5, 0.2, 0.2, 10, 350)), ("amber", bend([(0.43, 0.5), (1.0, 0.5), (1.0, 0.32)], 0.03)), ("amber", [(0.84, 0.47), (0.84, 0.34)])],
    "moon": [("white", arc(0.45, 0.5, 0.45, 0.5, 50, 310) + arc(0.66, 0.5, 0.34, 0.40, 290, 72)[0:], ), ("amber", bend([(0.80, 0.66), (0.86, 0.5), (1.02, 0.5), (0.89, 0.40), (0.94, 0.24), (0.80, 0.34), (0.67, 0.24), (0.72, 0.40), (0.59, 0.5), (0.75, 0.5), (0.80, 0.66)], 0.01))],
    "scissors": [("red", arc(0.17, 0.2, 0.15, 0.15, 60, 400)), ("red", arc(0.17, 0.8, 0.15, 0.15, -60, 280)), ("white", [(0.27, 0.32), (1.0, 0.78)]), ("white", [(0.27, 0.68), (1.0, 0.22)])],
    "arrow": [("amber", bend([(0.0, 0.62), (0.56, 0.62), (0.56, 0.88), (1.0, 0.5), (0.56, 0.12), (0.56, 0.38), (0.0, 0.38), (0.0, 0.60)], 0.03))],
    "anchor": [("teal", [(0.5, 0.78), (0.5, 0.05)]), ("teal", [(0.3, 0.66), (0.7, 0.66)]), ("teal", arc(0.5, 0.88, 0.1, 0.1, -80, 260)), ("teal", [(0.08, 0.40)] + arc(0.5, 0.42, 0.42, 0.40, 190, 350) + [(0.92, 0.40)])],
    "flower": [("pink", [(0.5 + (0.30 + 0.14 * math.cos(5 * a)) * math.cos(a), 0.62 + (0.30 + 0.14 * math.cos(5 * a)) * math.sin(a)) for a in np.linspace(0, 6.1, 41)]), ("amber", arc(0.5, 0.62, 0.1, 0.1, 0, 330, 40)), ("green", [(0.5, 0.2), (0.48, -0.1), (0.54, -0.35)]), ("green", [(0.52, -0.2), (0.72, -0.02), (0.82, 0.02), (0.74, -0.14), (0.54, -0.24)])],
}


def _run(b, fine, pts, x, y, z, h, finish, r, back):
    """One tube: it comes out of the board, runs, and goes back in."""
    p = [(x + a * h, y, z + c * h) for a, c in pts]
    n0, n1 = p[0], p[-1]
    b.tube([(n0[0], y + back * 0.8, n0[2])] + p + [(n1[0], y + back * 0.8, n1[2])], r, finish, 5)
    if fine is None:
        return
    for q in (n0, n1):                                          # rubber boots over the electrodes
        fine.tube([(q[0], y + back, q[2]), (q[0], y + back * 0.30, q[2])], r * 1.9, "black", 6, caps=True)
    if len(p) > 4 or (Vector(p[0]) - Vector(p[-1])).length > 0.3:   # glass stand-offs
        for i in ((len(p) // 3, 2 * len(p) // 3) if len(p) > 6 else (len(p) // 2,)):
            q = p[i] if len(p) > 2 else tuple((Vector(p[0]) + Vector(p[-1])) / 2)
            fine.tube([(q[0], y + back, q[2]), (q[0], y + r * 0.5, q[2])], r * 0.55, "dead", 4)


def neon(b, fine, what, x, y, z, h, color="red", dead=(), lit=True, fit=None, r=None, back=0.045, gap=0.24, twice=False):
    """Bent tubes facing -Y, bottom at z, h high, centred on x. dead: numbers of letters (or lines of a shape) that have gone out. Returns the width."""
    r = r or max(0.0058, min(0.013, h * 0.023))
    if what in SHAPES:
        for i, (c, p) in enumerate(SHAPES[what]):
            _run(b, fine, [(a - 0.5, q) for a, q in p], x, y, z, h, "neon." + c if lit and i not in dead else "dead", r, back)
        return h
    what = what.upper()
    wide = sum(STROKES[c][0] if c in STROKES else 0.32 for c in what) + gap * (len(what) - 1)
    if fit and wide * h > fit:
        h *= fit / (wide * h)
    pen = x - wide * h / 2
    for i, c in enumerate(what):
        w, lines = STROKES.get(c, (0.32, []))
        for p in lines:
            f = "neon." + color if lit and i not in dead else "dead"
            _run(b, fine, p, pen, y, z, h, f, r, back)
        pen += (w + gap) * h
    return wide * h


GAIN = 3.0                                                      # one knob for how hard every sign and window paints the street


def throw(x, y, z, color, watts, size=0.6, size_y=None, aim=None, name="Sign light"):
    """What a sign throws on the street. The sign itself is what shows; this only lights."""
    c = THROW[color] if isinstance(color, str) else color
    return light("area", (x, y, z), c, watts * GAIN, NIGHT, size, aim=aim or (x, y - 1.6, 0), size_y=size_y or size, name=name)


# ---------------------------------------------------------------- the kinds of shop
# names; look: timber, steel or plain; paints; lettering; words on the glass; colour of its neon; what lights it
KINDS = {
    "diner": dict(names=("THE LATE PLATE", "SECOND HELPING DINER", "DOT'S ALL NIGHT"), look="steel", paint=("cream", "oxblood"), type=("block", "red"), words=("EGGS  CHOWDER  PIE", "OPEN ALL NIGHT"), neon=("red", "cup"), floor="floor.black", light="warm"),
    "bar": dict(names=("THE LOW TIDE", "THE BENT ANCHOR", "THE LEAKY BOAT"), look="timber", paint=("black", "oxblood", "green"), type=("inline", "gilt"), words=("ALES  SPIRITS  SHELTER", "MIND THE STEP"), neon=("red", "glass"), floor="floor.boards", light="amber"),
    "laundrette": dict(names=("THE LOST SOCK", "TUMBLE & FOLD", "HARBOUR WASH"), look="steel", paint=("cream", "navy"), type=("block", "red"), words=("COIN LAUNDRY", "LAST WASH 1 AM"), neon=("blue", None), floor="floor.green", light="cold"),
    "noodle bar": dict(names=("LUCKY EEL NOODLES", "THE LONG BOWL", "SLOW BROTH"), look="steel", paint=("oxblood", "black"), type=("script", "inline"), words=("NOODLES TILL LATE", "SOUP IS HOT"), neon=("red", "bowl"), floor="floor.red", light="warm"),
    "record shop": dict(names=("B SIDE RECORDS", "DEAD WAX", "LOW FIDELITY"), look="plain", paint=("navy", "black", "oxblood"), type=("block", "inline"), words=("BOUGHT  SOLD  ARGUED OVER", "LISTEN FIRST"), neon=("pink", "record"), floor="floor.boards", light="warm"),
    "bookshop": dict(names=("FOXED & FADED", "DAMP PAGES", "THE UNREAD SHELF"), look="timber", paint=("green", "navy", "oxblood"), type=("gilt", "script"), words=("BOOKS OLD AND OLDER", "SECOND HAND"), neon=("amber", None), floor="floor.boards", light="warm"),
    "bakery": dict(names=("EARLY LOAF", "CRUMB & DAUGHTERS", "HALF A DOZEN"), look="timber", paint=("cream", "navy", "oxblood"), type=("script", "gilt"), words=("BREAD  ROLLS  CAKES", "FROM 5 AM"), neon=("white", None), floor="floor.black", light="warm"),
    "pawnbroker": dict(names=("SECOND THOUGHTS", "OTTER'S LOANS", "UNTIL FRIDAY PAWN"), look="timber", paint=("black", "green"), type=("gilt", "block"), words=("GOLD  WATCHES  REGRETS", "CASH LOANS"), neon=("green", None), floor="floor.boards", light="warm"),
    "liquor store": dict(names=("FOGHORN LIQUOR", "NIGHTCAP LIQUOR", "PIER SIX LIQUOR"), look="plain", paint=("oxblood", "green"), type=("block", "red"), words=("COLD BEER", "WARM ADVICE"), neon=("red", "arrow"), floor="floor.green", light="cold"),
    "barber": dict(names=("STEADY HANDS", "A LITTLE OFF", "HOLD STILL BARBER"), look="timber", paint=("cream", "navy", "oxblood"), type=("slab", "gilt"), words=("HAIRCUTS $9", "SHAVES  OPINIONS"), neon=("red", "scissors"), floor="floor.black", light="warm"),
    "florist": dict(names=("SORRY FLOWERS", "THISTLE & FERN", "STEMS"), look="timber", paint=("green", "cream"), type=("script", "gilt"), words=("WEDDINGS  FUNERALS  TUESDAYS", "WE DELIVER"), neon=("pink", "flower"), floor="floor.green", light="warm"),
    "chemist": dict(names=("PELLOW'S DRUGS", "THE CORNER DISPENSARY", "HARBOUR DRUGS"), look="timber", paint=("cream", "green", "navy"), type=("gilt", "slab"), words=("PRESCRIPTIONS", "ASK ABOUT YOUR COUGH"), neon=("green", None), floor="floor.black", light="cold"),
    "corner grocery": dict(names=("CORNER PROVISIONS", "OKORO & DAUGHTER", "MOSTLY ONIONS"), look="plain", paint=("green", "oxblood"), type=("block", "slab"), words=("MILK  EGGS  MATCHES", "YES, WE HAVE BATTERIES"), neon=("red", None), floor="floor.green", light="cold"),
    "tailor": dict(names=("MEASURE TWICE", "TUCK & SONS", "HEMLINE"), look="timber", paint=("black", "navy", "green"), type=("gilt", "script"), words=("SUITS  ALTERATIONS", "INVISIBLE MENDING"), neon=("white", None), floor="floor.boards", light="warm"),
    "cafe": dict(names=("SLOW DRIP", "THE WARM CUP", "SIT DOWN CAFE"), look="timber", paint=("oxblood", "green", "cream"), type=("script", "gilt"), words=("COFFEE  TOAST  QUIET", "SIT AS LONG AS IT RAINS"), neon=("amber", "cup"), floor="floor.black", light="warm"),
    "hardware": dict(names=("GRIBBLE HARDWARE", "HAMMER & TONGS", "SPARE PARTS"), look="plain", paint=("green", "oxblood", "navy"), type=("block", "slab"), words=("NAILS BY THE POUND", "KEYS CUT"), neon=("amber", None), floor="floor.boards", light="warm"),
    "travel agent": dict(names=("ELSEWHERE TRAVEL", "ANYWHERE DRY", "FAR ENOUGH TOURS"), look="plain", paint=("navy", "cream"), type=("cream", "script"), words=("ONE WAY  RETURN", "BOATS  TRAINS  EXCUSES"), neon=("blue", None), floor="floor.green", light="warm"),
    "locksmith": dict(names=("BOLT & HASP", "TUMBLER LOCKS", "WE CAN GET IN"), look="plain", paint=("black", "navy"), type=("block", "gilt"), words=("KEYS CUT WHILE YOU WORRY", "24 HOURS"), neon=("amber", "key"), floor="floor.boards", light="warm"),
    "fishmonger": dict(names=("COLD FISH", "GILL & SONS", "THE HONEST HADDOCK"), look="steel", paint=("navy", "cream"), type=("block", "script"), words=("FRESH THIS MORNING", "NO, REALLY"), neon=("teal", "fish"), floor="floor.black", light="cold"),
    "camera shop": dict(names=("HALF LIGHT CAMERAS", "SHUTTER & DAUGHTER", "THE DARK ROOM"), look="steel", paint=("black", "navy"), type=("cream", "inline"), words=("FILM  REPAIRS", "PRINTS IN A WEEK"), neon=("teal", None), floor="floor.black", light="warm"),
    "bank branch": dict(names=("HARBOUR SAVINGS", "TIDEWATER TRUST", "MUTUAL OF THE MOLE"), look="stone", paint=("black", "navy"), type=("gilt", "cream"), words=("LOANS  SAVINGS", "PEN ON A CHAIN"), neon=("white", None), floor="floor.black", light="cold"),
    "empty shop": dict(names=("", "BUTTONS", "UMBRELLAS"), look="plain", paint=("cream", "green", "black"), type=("block", "slab"), words=(), neon=("white", None), floor="floor.boards", light="warm"),
}
ALIAS = {"noodle": "noodle bar", "records": "record shop", "record": "record shop", "books": "bookshop", "bookstore": "bookshop", "pawn": "pawnbroker", "liquor": "liquor store", "laundromat": "laundrette", "grocery": "corner grocery", "travel": "travel agent",
         "camera": "camera shop", "cameras": "camera shop", "bank": "bank branch", "empty": "empty shop", "pharmacy": "chemist", "drugstore": "chemist", "fish": "fishmonger", "café": "cafe", "locks": "locksmith", "pawnshop": "pawnbroker"}
PICK = {"corner grocery": ("shop", 0), "tailor": ("shop", 1), "liquor store": ("shop", 2), "bookshop": ("shop", 3), "fishmonger": ("shop", 4), "laundrette": ("shop", 5), "barber": ("shop", 6), "chemist": ("shop", 7), "bakery": ("shop", 8), "hardware": ("shop", 9), "locksmith": ("shop", 9),
        "camera shop": ("shop", 10), "florist": ("shop", 12), "pawnbroker": ("shop", 13), "record shop": ("shop", 13), "cafe": ("shop", 15), "diner": ("shop", 15), "noodle bar": ("shop", 15), "bar": ("shop", 2), "travel agent": ("office", 11), "bank branch": ("office", 11), "empty shop": ("shop", 14)}
ROOMS = {}                                                      # kinds with a modelled room, filled in below


def night(n, rng=random):
    """States for n shops in a row on a rainy night: about one in four lit, never two lit side by side by accident."""
    out = []
    for _ in range(n):
        r = rng.random()
        s = "open" if r < 0.27 else "closed" if r < 0.70 else "shuttered" if r < 0.92 else "empty"
        out.append("closed" if s == "open" and out and out[-1] == "open" else s)
    return out


# ---------------------------------------------------------------- pieces of a shopfront
def _bar(b, x, y, z, w, d, h, finish, bevel=0.0):
    b.box(x, y, z, w, d, h, finish, bevel)


def _frame(b, x, z, w, h, y, t, d, finish, bevel=0.004):
    """A picture-frame moulding: panel beads, sign frames."""
    b.box(x, y, z, w, d, t, finish, bevel); b.box(x, y, z + h - t, w, d, t, finish, bevel)
    b.box(x - w / 2 + t / 2, y, z + t, t, d, h - 2 * t, finish, bevel); b.box(x + w / 2 - t / 2, y, z + t, t, d, h - 2 * t, finish, bevel)


def _screen(b, fine, L, S, mull=None, glassy=True):
    """A length of shop window, x 0..L, glass at y = 0: riser, sill, posts, transom lights."""
    F_, r, T0, T1 = S["frame"], S["riser"], S["transom"], S["top"]
    b.box(L / 2, -0.030, 0, L, 0.10, r, S["base"], skip="bud")
    b.box(L / 2, -0.045, r, L, 0.19, 0.045, S["sill"], skip="b")
    b.box(L / 2, 0, T0, L, 0.075, 0.06, F_, skip="lr"); b.box(L / 2, 0, r + 0.045, L, 0.06, 0.05, F_, skip="lrd"); b.box(L / 2, 0, T1 - 0.05, L, 0.06, 0.05, F_, skip="lru")
    n = mull if mull is not None else max(0, round(L / S["pane"]) - 1)
    xs = [0.03] + [L * (i + 1) / (n + 1) for i in range(n)] + [L - 0.03]
    for x in xs:
        b.box(x, -0.004, r + 0.045, S["post"], 0.085, T1 - r - 0.045, F_, skip="ud")
    if glassy:
        b.pane(L / 2, 0.004, r + 0.05, L - 0.04, T0 - r - 0.05); b.pane(L / 2, 0.004, T0 + 0.06, L - 0.04, T1 - T0 - 0.09)
    if S["look"] == "timber":
        for x0, x1 in zip(xs, xs[1:]):
            w = x1 - x0 - 0.10
            if w > 0.2:
                _frame(fine, (x0 + x1) / 2, 0.13, w, r - 0.20, -0.084, 0.028, 0.02, F_, 0.007)
                k = max(1, round(w / 0.32))
                for i in range(1, k):                         # glazing bars in the top lights
                    fine.box(x0 + 0.05 + w * i / k, 0, T0 + 0.06, 0.022, 0.035, T1 - T0 - 0.1, F_, skip="ud")
        fine.extrude([(-0.095, r - 0.03), (-0.115, r - 0.012), (-0.115, r)], 0, L, F_, caps=False)
        for x in xs[1:-1]:                                    # a turned bead down each mullion
            fine.tube([(x, -0.05, r + 0.06), (x, -0.05, T0)], 0.011, F_, 6)
    else:
        fine.box(L / 2, -0.05, r + 0.047, L, 0.02, 0.012, "steel"); fine.box(L / 2, -0.045, T0 + 0.022, L, 0.02, 0.014, "steel", skip="lr")
        if S["look"] != "stone":
            for i in range(int(L // 1.6)):                    # vents for the cellar
                x = 0.8 + i * 1.6
                fine.box(x, -0.086, 0.12, 0.30, 0.012, 0.12, "steel", 0.004)
                for k in range(5):
                    fine.box(x, -0.094, 0.135 + k * 0.02, 0.26, 0.006, 0.008, "black", skip="lr")
    fine.box(L / 2, -0.086, 0, L, 0.014, 0.10, "black" if S["look"] != "stone" else S["base"], 0.005)      # skirting, kicked


def _door(b, fine, S, state, words=True, dw=0.95, h=2.16, rng=random):
    """A door leaf in its frame, front face at y = 0, middle at x = 0, with a top light to the head of the window."""
    F_, D_, H_ = S["frame"], S["door"], S["metal"]
    T1 = S["top"]
    for s in (-1, 1):
        b.box(s * (dw / 2 + 0.03), 0.03, 0, 0.06, 0.10, T1, F_, skip="ud")
    b.box(0, 0.03, h, dw, 0.10, 0.06, F_, skip="lr"); b.box(0, 0.03, T1 - 0.05, dw, 0.10, 0.05, F_, skip="lr")
    b.pane(0, 0.035, h + 0.06, dw, T1 - h - 0.11)
    st = 0.105 if S["look"] != "steel" else 0.07
    lock, low = (0.86, 0.13), 0.26 if S["look"] in ("timber", "stone") else 0.20
    for s in (-1, 1):
        b.box(s * (dw / 2 - 0.004 - st / 2), 0.045, 0.012, st, 0.045, h - 0.016, D_, skip="ud")
    b.box(0, 0.045, h - 0.004 - 0.11, dw - 2 * st, 0.045, 0.11, D_, skip="lr"); b.box(0, 0.045, 0.012, dw - 2 * st, 0.045, low, D_, skip="lr"); b.box(0, 0.045, lock[0], dw - 2 * st, 0.045, lock[1], D_, skip="lr")
    gw = dw - 2 * st
    if S["look"] in ("timber", "stone"):                    # panel below, glass above
        b.box(0, 0.053, low, gw, 0.02, lock[0] - low, D_, skip="lrud"); _frame(fine, 0, low + 0.02, gw - 0.06, lock[0] - low - 0.04, 0.036, 0.024, 0.02, D_, 0.007)
    else:
        b.pane(0, 0.045, low, gw, lock[0] - low)
    b.pane(0, 0.045, lock[0] + lock[1], gw, h - 0.11 - lock[0] - lock[1])
    side = rng.choice((-1, 1)); x = side * (dw / 2 - st / 2 - 0.004)
    fine.box(0, 0.018, 0.02, dw - 0.05, 0.004, 0.17, H_, skip="b")                    # kick plate
    fine.box(x, 0.018, 0.98, 0.065, 0.005, 0.30, H_, 0.002)                           # push plate and pull
    fine.tube([(x, 0.02, 1.02), (x, -0.045, 1.035), (x, -0.052, 1.06), (x, -0.052, 1.20), (x, -0.045, 1.225), (x, 0.02, 1.24)], 0.0105, H_, 6)
    for z in (1.02, 1.24):
        fine.box(x, 0.013, z - 0.018, 0.036, 0.006, 0.036, H_, 0.002)
    fine.box(x, 0.017, 0.90, 0.026, 0.008, 0.042, H_, 0.003); fine.box(x, 0.012, 0.915, 0.005, 0.002, 0.014, "black")
    fine.box(-side * 0.06, 0.018, lock[0] + 0.035, 0.27, 0.006, 0.062, H_, 0.003); fine.box(-side * 0.06, 0.012, lock[0] + 0.048, 0.21, 0.008, 0.036, H_, 0.003)   # letterbox and its flap
    for z in (0.25, 1.1, 1.92):
        fine.rod((-side * dw / 2, 0.015, z), (-side * dw / 2, 0.015, z + 0.09), 0.008, H_, 6)
    fine.box(0, 0.035, -0.002, dw + 0.10, 0.13, 0.016, H_, 0.005)                    # worn threshold
    if words:
        z0 = lock[0] + lock[1]
        if state in ("open", "closed"):
            fine.pic("card." + state, 0.03, 0.028, 1.52, 0.27); fine.tube([(-0.085, 0.030, 1.655), (0.03, 0.034, 1.74), (0.145, 0.030, 1.655)], 0.0015, "brass", 3)
        fine.pic(f"hours{rng.randrange(3)}", -side * (gw / 2 - 0.10), 0.036, z0 + 0.10, 0.15)
        fine.pic(rng.choice(("sticker.cash", "sticker.guard", "sticker.goose")), side * (gw / 2 - 0.09), 0.040, z0 + 0.05, 0.11)
        fine.pic("sticker.pull" if side > 0 else "sticker.push", side * (gw / 2 - 0.08), 0.040, z0 + 0.22, 0.10)
        if rng.random() < 0.5:
            fine.pic(f"note{rng.randrange(3)}", 0.0, 0.037, z0 + 0.32 if state != "open" else 2.0 - 0.18, 0.13)


def _console(b, fine, x, w, z0, z1, finish):
    """The scrolled bracket that ends a fascia, over each pilaster."""
    h = z1 - z0
    p = [(0.02, 0.0), (-0.035, 0.03), (-0.045, 0.10), (-0.02, 0.17), (-0.035, 0.30), (-0.085, 0.50), (-0.13, 0.68), (-0.15, 0.82), (-0.13, 0.93), (-0.16, 0.95), (-0.16, 1.0), (0.10, 1.0), (0.10, 0.0)]
    b.extrude([(y, z0 + t * h) for y, t in p], x - w / 2, x + w / 2, finish, smooth=50, closed=False)
    for s in (-1, 1):
        fine.tube([(x + s * (w / 2 + 0.002), y, z) for y, z in [(-0.10 + 0.032 * math.cos(a), z0 + 0.80 * h + 0.032 * math.sin(a)) for a in np.linspace(0, 5.6, 9)]], 0.006, finish, 4)
    for k in (-0.25, 0.25):
        fine.tube([(x + k * w, y - 0.004, z0 + t * h) for y, t in p[2:8]], 0.007, finish, 4)


CORNICE = {"timber": [(0.06, 0.0), (0.03, 0.01), (0.03, 0.03), (0.0, 0.045), (-0.04, 0.06), (-0.075, 0.09), (-0.09, 0.125), (-0.17, 0.13), (-0.17, 0.165), (-0.19, 0.175), (-0.19, 0.19), (0.02, 0.20)],
           "steel": [(0.06, 0.0), (0.0, 0.0), (0.0, 0.05), (-0.03, 0.055), (-0.03, 0.095), (-0.06, 0.10), (-0.06, 0.15), (0.0, 0.17), (0.02, 0.20)],
           "plain": [(0.06, 0.0), (-0.05, 0.02), (-0.05, 0.10), (-0.10, 0.12), (-0.10, 0.18), (0.02, 0.20)],
           "stone": [(0.06, 0.0), (0.02, 0.02), (0.02, 0.05), (-0.05, 0.08), (-0.10, 0.12), (-0.22, 0.13), (-0.22, 0.18), (0.02, 0.20)]}


def shutter(b, fine, x0, x1, z0, z1, y=0.14, finish="chip:grey", rng=random, tags=True, gap=0.0):
    """A roller shutter pulled down, from x0 to x1: slats, guides, bottom bar, its box, two padlocks, and what the night has written on it."""
    p, n = 0.088, int((z1 - z0 - gap) / 0.088)
    prof = []
    for i in range(n):
        z = z0 + gap + i * p
        prof += [(y, z), (y - 0.017, z + 0.022), (y - 0.017, z + 0.066)]
    prof.append((y, z1))
    b.extrude(prof, x0 + 0.03, x1 - 0.03, finish, caps=False)
    for x in (x0 + 0.03, x1 - 0.03):
        b.box(x, y - 0.012, z0, 0.06, 0.07, z1 - z0, "steel", skip="ud")
    fine.box((x0 + x1) / 2, y - 0.018, z0 + gap, x1 - x0 - 0.12, 0.045, 0.07, "steel", 0.008)
    for x in (x0 + 0.25, x1 - 0.25):
        fine.box(x, y - 0.050, z0 + gap + 0.02, 0.055, 0.022, 0.045, "brass", 0.006); fine.tube([(x - 0.016, y - 0.05, z0 + gap + 0.06), (x - 0.016, y - 0.05, z0 + gap + 0.09), (x + 0.016, y - 0.05, z0 + gap + 0.09), (x + 0.016, y - 0.05, z0 + gap + 0.06)], 0.004, "steel", 4)
    if tags:
        done = []
        for _ in range(rng.choice((0, 1, 1, 2, 3))):
            w = rng.uniform(0.7, 1.5)
            if x1 - x0 > w + 0.2:
                x, z = rng.uniform(x0 + w / 2 + 0.05, x1 - w / 2 - 0.05), rng.uniform(0.5, 1.5)
                if any(abs(x - q) < (w + ww) / 2 + 0.05 and abs(z - zz) < (w + ww) * 0.25 + 0.05 for q, zz, ww in done):
                    continue
                done.append((x, z, w))
                with b.at(x, y - 0.0215, z):
                    b.pic(f"tag{rng.randrange(4)}", 0, 0, 0, w)


def gooseneck_(b, fine, x, z, lit=True, reach=0.42):
    """A swan-neck lamp leaning out over a fascia."""
    b.tube([(x, 0.02, z), (x, -0.10, z + 0.10), (x, -0.22, z + 0.14), (x, -reach + 0.03, z + 0.10), (x, -reach, z + 0.02)], 0.009, "black", 5)
    b.lathe([(0.115, -0.095), (0.10, -0.06), (0.055, -0.02), (0.022, 0.0), (0.020, 0.035), (0.0, 0.04)], x, -reach, z, "chip:bottle", 12)
    b.lathe([(0.0, -0.072), (0.060, -0.072)], x, -reach, z, "glow:white" if lit else "dead", 10)
    fine.lathe([(0.0, -0.115), (0.022, -0.108), (0.032, -0.09), (0.028, -0.06)], x, -reach, z, "neon.white" if lit else "dead", 8)
    fine.box(x, 0.03, z - 0.04, 0.07, 0.02, 0.08, "black", 0.006)


# ---------------------------------------------------------------- things in a window. Each stands on z at x, y
WINE = ("chip:bottle", "chip:walnut", "chip:oxblood", "chip:black", "chip:mustard")
BRIGHT = ("chip:red", "chip:yellow", "chip:cream", "chip:teal", "chip:navy", "chip:orange", "chip:green", "chip:white")
CLOTH = ("chip:charcoal", "chip:navy", "chip:brown", "chip:bottle", "chip:grey")


def i_bottle(b, x, y, z, r=random, c=None, h=None):
    h, c = h or r.uniform(0.24, 0.33), c or r.choice(WINE)
    b.lathe([(0.038, 0), (0.038, h * 0.58), (0.0145, h * 0.74), (0.0155, h), (0, h)], x, y, z, c, 7)
    b.lathe([(0.0388, h * 0.16), (0.0388, h * 0.44)], x, y, z, r.choice(("chip:cream", "chip:white", "chip:gold", "chip:red")), 7)


def i_tin(b, x, y, z, r=random, c=None, s=1.0):
    q = 0.042 * s
    b.lathe([(q, 0), (q, 0.11 * s), (0, 0.108 * s)], x, y, z, c or r.choice(BRIGHT), 8); b.lathe([(q * 1.015, 0.035 * s), (q * 1.015, 0.08 * s)], x, y, z, r.choice(BRIGHT), 8)


def i_jar(b, x, y, z, r=random, h=0.24):
    b.lathe([(0.06, 0), (0.065, 0.02), (0.065, h * 0.7), (0.045, h * 0.8)], x, y, z, r.choice(("chip:mustard", "chip:rust", "chip:bottle", "chip:pink", "chip:tan", "chip:red")), 9); b.lathe([(0.05, h * 0.8), (0.052, h * 0.95), (0.0, h)], x, y, z, "chip:silver", 9)
    b.box(x, y - 0.066, z + 0.07, 0.07, 0.002, 0.05, "chip:cream", skip="b")


def i_box(b, x, y, z, r=random, w=None, d=None, h=None, c=None):
    w, d, h = w or r.uniform(0.10, 0.24), d or r.uniform(0.08, 0.18), h or r.uniform(0.10, 0.28)
    c = c or r.choice(BRIGHT)
    with b.at(x, y, z, r.uniform(-14, 14)):
        b.box(0, 0, 0, w, d, h, c, 0.003); b.box(0, -d / 2 - 0.001, h * 0.3, w * 0.8, 0.002, h * 0.36, r.choice([k for k in BRIGHT if k != c]), skip="b")


def i_book(b, x, y, z, r=random, n=4):
    for i in range(n):
        w, d, h = r.uniform(0.13, 0.17), r.uniform(0.20, 0.24), r.uniform(0.02, 0.05)
        with b.at(x, y, z, r.uniform(-20, 20)):
            c = r.choice(CLOTH + ("chip:oxblood", "chip:mustard", "chip:teal", "chip:red"))
            b.box(0.004, 0, 0.003, w - 0.008, d - 0.008, h - 0.006, "chip:ivory", skip="ud"); b.box(0, 0, 0, w, d, 0.004, c); b.box(0, 0, h - 0.004, w, d, 0.004, c); b.box(-w / 2, 0, 0, 0.005, d, h, c)
        z += h
    return z


def i_open(b, x, y, z, r=random, pic="poster.draught", w=0.17, h=0.24):
    """A book or a card stood up to be looked at."""
    with b.at(x, y, z, r.uniform(-16, 16), 14):
        b.box(0, 0.012, 0, w + 0.01, 0.022, h + 0.008, r.choice(CLOTH)); b.pic(pic, 0, 0, 0.004, w, h)


def i_loaf(b, x, y, z, r=random, l=0.26):
    n = 7
    with b.at(x, y, z, r.uniform(-30, 30) + 90):
        b.extrude([(-0.055, 0.0), (-0.068, 0.03), (-0.055, 0.075), (-0.02, 0.10), (0.02, 0.10), (0.055, 0.075), (0.068, 0.03), (0.055, 0.0)], -l / 2, l / 2, "chip:bread", smooth=70)
        for k in (-0.25, 0, 0.25):
            b.box(k * l, 0, 0.096, 0.014, 0.07, 0.008, "chip:cream", skip="d")


def i_cake(b, x, y, z, r=random, tall=0.16):
    b.lathe([(0.07, 0), (0.02, 0.015), (0.016, tall - 0.02), (0.05, tall - 0.01), (0.145, tall), (0.145, tall + 0.008), (0, tall + 0.008)], x, y, z, "chip:silver", 12)
    c, d = r.choice((("chip:cream", "chip:red"), ("chip:walnut", "chip:cream"), ("chip:pink", "chip:white"), ("chip:yellow", "chip:white")))
    q = z + tall + 0.008
    b.lathe([(0.115, 0), (0.118, 0.035)], x, y, q, c, 14); b.lathe([(0.121, 0.035), (0.121, 0.045), (0.117, 0.05), (0.116, 0.085), (0.10, 0.095), (0, 0.095)], x, y, q, d, 14)
    for a in np.arange(0, 6.2, 0.9):
        b.lathe([(0.016, 0), (0.012, 0.014), (0, 0.022)], x + 0.085 * math.cos(a), y + 0.085 * math.sin(a), q + 0.092, c, 5)


def i_torso(b, x, y, z, r=random, coat=None):
    """A tailor's dummy in somebody's jacket."""
    c = coat or r.choice(CLOTH)
    b.lathe([(0.16, 0), (0.15, 0.02), (0.02, 0.05), (0.018, 0.42)], x, y, z, "chip:walnut", 10)
    b.lathe([(0.17, 0.40), (0.185, 0.46), (0.165, 0.62), (0.175, 0.74), (0.205, 0.90), (0.20, 0.99), (0.11, 1.045), (0.06, 1.06)], x, y, z, c, 14, 60, squash=0.62)
    b.lathe([(0.055, 1.05), (0.05, 1.13), (0.03, 1.15), (0, 1.155)], x, y, z, "chip:tan", 9)
    for s in (-1, 1):                                          # sleeves, lapels
        b.tube([(x + s * 0.17, y, z + 0.98), (x + s * 0.235, y - 0.01, z + 0.86), (x + s * 0.25, y - 0.03, z + 0.66), (x + s * 0.22, y - 0.07, z + 0.48)], 0.052, c, 7, caps=True)
        b.add("chip:black", [(x + s * 0.005, y - 0.128, z + 0.72), (x + s * 0.085, y - 0.118, z + 0.93), (x + s * 0.05, y - 0.075, z + 1.04), (x + s * 0.03, y - 0.10, z + 0.98)], [(0, 1, 2, 3)] if s > 0 else [(3, 2, 1, 0)])
    b.add("chip:white", [(x - 0.035, y - 0.108, z + 0.98), (x, y - 0.121, z + 0.76), (x + 0.035, y - 0.108, z + 0.98)], [(0, 1, 2)]); b.box(x, y - 0.124, z + 0.78, 0.022, 0.004, 0.19, r.choice(("chip:red", "chip:mustard", "chip:teal")), skip="b")
    for k in (0.52, 0.60, 0.68):
        b.box(x + 0.01, y - 0.118, z + k, 0.014, 0.006, 0.014, "chip:gold", skip="b")


def i_camera(b, x, y, z, r=random):
    with b.at(x, y, z, r.uniform(-24, 24)):
        b.box(0, 0, 0, 0.14, 0.05, 0.08, "chip:black", 0.008); b.box(0, 0, 0.08, 0.135, 0.046, 0.014, "chip:silver", 0.004); b.box(0, 0, 0.094, 0.05, 0.04, 0.022, "chip:silver", 0.005)
        b.tube([(0, -0.02, 0.042), (0, -0.075, 0.042)], 0.032, "chip:black", 10); b.tube([(0, -0.055, 0.042), (0, -0.078, 0.042)], 0.034, "chip:silver", 10); b.rod((0, -0.06, 0.042), (0, -0.070, 0.042), 0.028, "chip:navy", 10)
        for k in (-0.045, 0.048):
            b.lathe([(0.012, 0), (0.012, 0.01), (0, 0.011)], k, 0, 0.094, "chip:silver", 8)


def i_clock(b, x, y, z, r=random, s=1.0):
    b.lathe([(0.10 * s, 0), (0.10 * s, 0.02), (0.085 * s, 0.03)], x, y, z, "chip:walnut", 4, 1); b.box(x, y, z, 0.16 * s, 0.09 * s, 0.17 * s, "chip:walnut", 0.012 * s); b.pic("clock", x, y - 0.046 * s, z + 0.03 * s, 0.12 * s)


def i_radio(b, x, y, z, r=random):
    with b.at(x, y, z, r.uniform(-15, 15)):
        b.box(0, 0, 0, 0.34, 0.16, 0.20, r.choice(("chip:walnut", "chip:cream", "chip:teal", "chip:oxblood")), 0.02); b.box(-0.055, -0.081, 0.03, 0.18, 0.004, 0.14, "chip:tan", skip="b"); b.box(0.10, -0.081, 0.12, 0.09, 0.004, 0.04, "chip:cream", skip="b")
        for k in (0.075, 0.125):
            b.rod((k, -0.08, 0.06), (k, -0.10, 0.06), 0.016, "chip:gold", 8)
        for k in range(6):
            b.box(-0.055, -0.084, 0.04 + k * 0.021, 0.17, 0.004, 0.006, "chip:brown", skip="b")


def i_tv(b, x, y, z, r=random, on=False):
    b.box(x, y, z + 0.05, 0.52, 0.36, 0.42, "chip:walnut", 0.02); b.pic("tv", x - 0.05, y - 0.183, z + 0.11, 0.36, 0.28, lit=on); b.box(x + 0.19, y - 0.181, z + 0.12, 0.08, 0.004, 0.27, "chip:silver", skip="b")
    for k in (-0.2, 0.2):
        b.box(x + k, y, z, 0.03, 0.26, 0.05, "chip:black")


def i_suitcase(b, x, y, z, r=random, w=0.52):
    c = r.choice(("chip:leather", "chip:brown", "chip:bottle", "chip:navy", "chip:tan"))
    with b.at(x, y, z, r.uniform(-10, 10)):
        b.box(0, 0, 0, w, 0.17, w * 0.66, c, 0.018); b.tube([(-0.06, 0, w * 0.66), (-0.05, 0, w * 0.66 + 0.035), (0.05, 0, w * 0.66 + 0.035), (0.06, 0, w * 0.66)], 0.009, "chip:walnut", 5)
        for k in (-0.3, 0.3):
            b.box(k * w, 0, -0.001, 0.035, 0.175, w * 0.66 + 0.003, "chip:walnut")
        for k in (-0.16, 0.16):
            b.box(k * w, -0.087, w * 0.5, 0.04, 0.008, 0.035, "chip:gold")


def i_vase(b, x, y, z, r=random, h=0.26, n=7, pail=False):
    b.lathe([(0.05, 0), (0.075, h * 0.35), (0.06, h * 0.8), (0.07, h), (0.06, h - 0.01)] if not pail else [(0.085, 0), (0.115, h), (0.105, h - 0.01), (0.10, h - 0.04), (0, h - 0.04)], x, y, z, "chip:silver" if pail else r.choice(("chip:teal", "chip:cream", "chip:oxblood", "chip:navy")), 10)
    f = r.choice(("bloom", "bloom2", "bloom3"))
    for i in range(n):
        a, k, t = r.uniform(0, 6.28), r.uniform(0.02, 0.17), h + r.uniform(0.14, 0.36)
        p = (x + k * math.cos(a), y + k * math.sin(a) * 0.8, z + t)
        b.tube([(x + 0.02 * math.cos(a), y, z + h * 0.9), p], 0.003, "chip:green", 3)
        with b.at(*p, r.uniform(-50, 50), r.uniform(-10, 50)):
            q = r.uniform(0.09, 0.14); b.pic(f if r.random() < 0.8 else "bloom3", 0, 0, -q / 2, q); b.pic(f, 0, 0.02, -q * 0.36, q * 0.72)
        if i % 2:
            with b.at((x + p[0]) / 2, y - 0.02, z + h + 0.05, r.uniform(-60, 60), r.uniform(0, 50)):
                b.pic("leaf", 0, 0, 0, 0.17)


def i_plant(b, x, y, z, r=random, h=0.5):
    b.lathe([(0.09, 0), (0.12, 0.17), (0.125, 0.18), (0.11, 0.18), (0.10, 0.15), (0, 0.15)], x, y, z, "chip:rust", 10)
    for i in range(8):
        a, k = i * 0.9 + r.random(), r.uniform(0.10, 0.22); t = r.uniform(0.3, 1.0) * h
        p = [(x, y, z + 0.15), (x + 0.4 * k * math.cos(a), y + 0.4 * k * math.sin(a), z + 0.15 + t * 0.7), (x + k * math.cos(a), y + k * math.sin(a), z + 0.15 + t)]
        b.tube(p, 0.004, "chip:green", 3)
        with b.at(*p[2], r.uniform(0, 360), r.uniform(10, 70)):
            b.pic("leaf", 0, 0, -0.12, 0.24)


def i_paint(b, x, y, z, r=random):
    b.lathe([(0.085, 0), (0.085, 0.19), (0.09, 0.195), (0.078, 0.20), (0, 0.196)], x, y, z, "chip:silver", 12); b.lathe([(0.0862, 0.03), (0.0862, 0.16)], x, y, z, r.choice(BRIGHT), 12)
    b.tube([(x - 0.088, y - 0.01, z + 0.15), (x - 0.05, y - 0.085, z + 0.11), (x + 0.05, y - 0.085, z + 0.11), (x + 0.088, y - 0.01, z + 0.15)], 0.003, "chip:steel", 3)


def i_guitar(b, x, y, z, r=random):
    o = [(0.13 * math.cos(a) * (1 + 0.22 * math.cos(2 * (a - math.pi / 2)) - 0.18 * math.sin(a)), 0.20 + 0.20 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)]
    with b.at(x, y, z, r.uniform(-12, 12), 12, r.uniform(-4, 4)):
        b.plate(o, -0.045, 0.045, r.choice(("chip:mustard", "chip:tan", "chip:rust")), side="chip:walnut"); b.plate([(0.045 * math.cos(a), 0.25 + 0.045 * math.sin(a)) for a in np.linspace(0, 6.28, 10, endpoint=False)], -0.0465, -0.045, "chip:black")
        b.box(0, -0.052, 0.27, 0.05, 0.02, 0.50, "chip:walnut"); b.box(0, -0.046, 0.77, 0.07, 0.016, 0.15, "chip:walnut"); b.box(0, -0.052, 0.10, 0.10, 0.014, 0.02, "chip:black")
        for k in (-0.012, 0, 0.012):
            b.rod((k, -0.066, 0.11), (k, -0.064, 0.80), 0.0009, "chip:silver", 3)


def i_fish(b, x, y, z, r=random, l=0.42):
    with b.at(x, y, z, r.uniform(60, 100), 0):
        p, c = [], r.choice(("chip:silver", "chip:steel", "chip:sky", "chip:pink"))
        n = 7
        v, f = [], []
        for i in range(n):
            t = i / (n - 1); q = 0.055 * math.sin(math.pi * min(1, 0.12 + t * 0.95)) ** 0.8 + 0.004
            v += [((t - 0.5) * l, q * math.cos(a), 0.03 + q * 0.55 * math.sin(a)) for a in np.linspace(0, 6.283, 7, endpoint=False)]
        f = [(i * 7 + (k + 1) % 7, i * 7 + k, (i + 1) * 7 + k, (i + 1) * 7 + (k + 1) % 7)[::-1] for i in range(n - 1) for k in range(7)]
        b.add(c, v, f, smooth=80); b.add("chip:charcoal", [(l * 0.47, 0, 0.03), (l * 0.60, -0.06, 0.03), (l * 0.56, 0, 0.032), (l * 0.60, 0.06, 0.03)], [(0, 1, 2, 3)])
        b.lathe([(0.008, 0), (0, 0.005)], -l * 0.40, -0.012, 0.052, "chip:black", 5)


def i_crate(b, x, y, z, r=random, w=0.42, fruit=None):
    c = fruit or r.choice(("chip:red", "chip:orange", "chip:yellow", "chip:green", "chip:tan"))
    with b.at(x, y, z, 0, -16):
        for k in (0.0, 0.055, 0.11):
            b.box(0, -0.15, k, w, 0.012, 0.045, "chip:tan"); b.box(0, 0.15, k, w, 0.012, 0.045, "chip:tan")
        for s in (-1, 1):
            b.box(s * w / 2, 0, 0, 0.016, 0.31, 0.16, "chip:tan")
        b.box(0, 0, 0.09, w - 0.02, 0.29, 0.01, "chip:walnut", skip="dlrfb")
        for i in range(5):
            for j in range(3):
                q = r.uniform(0.034, 0.042); b.lathe([(0.35 * q, -q * 0.9), (q, -0.1 * q), (0.75 * q, 0.62 * q), (0, 0.95 * q)], -w / 2 + 0.05 + i * (w - 0.10) / 4 + r.uniform(-0.01, 0.01), -0.09 + j * 0.09, 0.135 + r.uniform(0, 0.02), c, 6, 70)


def i_globe(b, x, y, z, r=random):
    b.lathe([(0.09, 0), (0.085, 0.015), (0.015, 0.03), (0.012, 0.10)], x, y, z, "chip:walnut", 10); b.lathe([(0.13 * math.cos(a), 0.24 + 0.13 * math.sin(a)) for a in np.linspace(-1.57, 1.57, 8)], x, y, z, "chip:teal", 12, 180); b.tube([(x, y - 0.14 * math.cos(a), z + 0.24 + 0.14 * math.sin(a)) for a in np.linspace(-1.9, 1.5, 10)], 0.005, "chip:gold", 4)


def i_boat(b, x, y, z, r=random):
    """A model steamer, for the travel agent."""
    v = [(-0.30, 0, 0.09), (-0.22, -0.045, 0.08), (0.20, -0.045, 0.08), (0.27, 0, 0.09), (0.20, 0.045, 0.08), (-0.22, 0.045, 0.08), (-0.26, 0, 0.02), (-0.2, -0.03, 0.02), (0.2, -0.03, 0.02), (0.24, 0, 0.02), (0.2, 0.03, 0.02), (-0.2, 0.03, 0.02)]
    with b.at(x, y, z):
        b.add("chip:black", v, [(i, i + 6, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6)]); b.add("chip:tan", v[:6], [tuple(range(6))])
        b.box(-0.02, 0, 0.085, 0.32, 0.06, 0.035, "chip:white"); b.box(-0.04, 0, 0.12, 0.22, 0.05, 0.03, "chip:white")
        for k in (-0.10, -0.02, 0.06):
            b.rod((k, 0, 0.15), (k + 0.012, 0, 0.22), 0.016, "chip:red", 8)
        b.box(0, 0, 0, 0.3, 0.06, 0.02, "chip:walnut")


def i_lock(b, x, y, z, r=random, s=1.0):
    b.box(x, y, z, 0.20 * s, 0.07 * s, 0.17 * s, "chip:gold", 0.015 * s); b.tube([(x - 0.06 * s, y, z + 0.16 * s)] + [(x + 0.06 * s * math.cos(a), y, z + 0.23 * s + 0.06 * s * math.sin(a)) for a in np.linspace(3.14, 0, 7)] + [(x + 0.06 * s, y, z + 0.16 * s)], 0.013 * s, "chip:silver", 6); b.box(x, y - 0.036 * s, z + 0.05 * s, 0.02 * s, 0.004, 0.05 * s, "chip:black", skip="b")


def i_bowl(b, x, y, z, r=random):
    b.lathe([(0.04, 0), (0.045, 0.012), (0.095, 0.075), (0.09, 0.072), (0, 0.06)], x, y, z, r.choice(("chip:red", "chip:black", "chip:navy")), 12); b.lathe([(0.082, 0.066), (0.05, 0.085), (0, 0.092)], x, y, z, "chip:yellow", 10)
    for k in (0.0, 0.012):
        b.rod((x - 0.10, y - 0.02 + k, z + 0.085), (x + 0.13, y + 0.02 + k, z + 0.11), 0.003, "chip:walnut", 4)


def i_card(b, x, y, z, r=random, name="tickets", i=None, w=0.07):
    i = r.randrange(6) if i is None else i
    with b.at(x, y, z, r.uniform(-8, 8), 15):
        b.pic(name, 0, 0, 0, w, w * 1.05, crop=((i % 3) / 3 + 0.01, 0.51 - (i // 3) * 0.5, (i % 3 + 1) / 3 - 0.01, 0.99 - (i // 3) * 0.5))


def i_sleeve(b, x, y, z, r=random, i=None, w=0.31, tilt=14, yaw=0.0):
    i = r.randrange(12) if i is None else i % 12
    with b.at(x, y, z, yaw, tilt):
        b.box(0, 0.004, 0, w, 0.006, w, "chip:charcoal", skip="f"); c, q = i % 4, 2 - i // 4
        b.pic("sleeves", 0, 0, 0, w, w, crop=(c / 4 + 0.004, q / 3 + 0.005, (c + 1) / 4 - 0.004, (q + 1) / 3 - 0.005))


def i_stand(b, x, y, z, w, d, h, finish="chip:cream"):
    b.box(x, y, z, w, d, h, finish, 0.004)


def _shelf(b, x, y, z, w, d=0.22, finish="chip:walnut"):
    b.box(x, y, z - 0.02, w, d, 0.02, finish)


def dress(b, kind, x0, x1, z, r, y0=0.36, y1=0.92, lit=False):
    """Fill one window with what the shop sells. b is the fine bag."""
    w, cx = x1 - x0, (x0 + x1) / 2
    def row(step, y, fn, jitter=0.02, skip=0.08, **kw):
        n = max(1, min(14, int(w / step * (1.0 if lit else 0.62))))              # a dark window needs fewer things in it
        for i in range(n):
            if r.random() > skip:
                fn(b, x0 + (i + 0.5) * w / n + r.uniform(-jitter, jitter), y, z + kw.get("up", 0), r, **{k: v for k, v in kw.items() if k != "up"})
    def steps(finish, a=0.12, c=0.24):
        b.box(cx, y1 - 0.12, z, w - 0.1, 0.24, c, finish); b.box(cx, y1 - 0.34, z, w - 0.1, 0.20, a, finish)
        return a, c
    if kind == "bookshop":
        a, c = steps("chip:bottle"); row(0.36, y1 - 0.12, i_open, up=c); row(0.40, y1 - 0.34, i_book, up=a, n=3); row(0.45, y0 + 0.10, i_book, n=2)
    elif kind == "bakery":
        a, c = steps("chip:white"); row(0.34, y1 - 0.12, i_cake, up=c, skip=0.5); row(0.30, y1 - 0.34, i_loaf, up=a, skip=0.45); row(0.36, y0 + 0.08, i_card, skip=0.3)
    elif kind == "pawnbroker":
        a, c = steps("chip:navy"); b.pic("jewels", cx - w * 0.2, y0 + 0.06, z + 0.02, min(0.6, w * 0.5)); row(0.55, y1 - 0.12, lambda *q, **k: r.choice((i_clock, i_radio, i_guitar, i_camera, i_tv))(*q), up=c, skip=0.1); row(0.34, y1 - 0.34, lambda *q: r.choice((i_camera, i_clock))(*q), up=a, skip=0.3); row(0.25, y0 + 0.02, i_card, skip=0.5)
    elif kind in ("liquor store", "bar"):
        a, c = steps("chip:charcoal"); row(0.13, y1 - 0.12, i_bottle, up=c, skip=0.12); row(0.15, y1 - 0.34, i_bottle, up=a, skip=0.25); row(0.5, y0 + 0.06, lambda *q: [i_tin(b, q[1] + k * 0.09, q[2], q[3] + h, r, "chip:red") for k, h in ((-1, 0), (0, 0), (1, 0), (-0.5, 0.112), (0.5, 0.112), (0, 0.224))], skip=0.4)
    elif kind == "barber":
        a, c = steps("chip:white", 0.10, 0.10); row(0.16, y1 - 0.12, lambda bb, x, y, zz, rr: i_bottle(bb, x, y, zz, rr, rr.choice(("chip:green", "chip:sky", "chip:red", "chip:mustard")), 0.20), up=c, skip=0.4); row(1.0, y1 - 0.3, i_plant); b.pic("poster.wrestling", cx, y1 - 0.02, z + 0.30, 0.36)
    elif kind == "florist":
        a, c = steps("chip:bottle"); row(0.42, y1 - 0.12, i_vase, up=c, skip=0.1); row(0.44, y1 - 0.34, lambda *q: i_vase(*q, pail=True, n=9), up=a, skip=0.15); row(0.8, y0 + 0.08, i_plant, h=0.3)
    elif kind == "chemist":
        a, c = steps("chip:cream"); row(0.17, y1 - 0.12, i_jar, up=c); row(0.24, y1 - 0.34, lambda *q: i_box(*q, h=r.uniform(0.08, 0.14), w=0.12, d=0.07), up=a, skip=0.2); row(0.5, y0 + 0.05, i_card)
        for s, k in ((-0.3, "chip:red"), (0.3, "chip:green")):     # the two carboys every chemist keeps
            b.lathe([(0.05, 0), (0.13, 0.05), (0.15, 0.17), (0.09, 0.30), (0.035, 0.36), (0.035, 0.44), (0.05, 0.45), (0.02, 0.50), (0, 0.55)], cx + s * w, y0 + 0.24, z, k, 12, 70)
    elif kind == "corner grocery":
        row(0.48, y0 + 0.20, i_crate, up=0.05); a, c = 0, 0.30; b.box(cx, y1 - 0.1, z, w - 0.1, 0.2, c, "chip:tan"); row(0.11, y1 - 0.13, i_tin, up=c, s=1.1); row(0.13, y1 - 0.13, i_tin, up=c + 0.125, s=1.0, skip=0.4); row(0.48, y0 + 0.01, i_card)
    elif kind == "tailor":
        row(0.85, y1 - 0.28, i_torso, skip=0); b.pic("bolts", cx, y1 - 0.02, z + 0.02, min(w * 0.6, 0.9)); row(0.6, y0 + 0.08, i_card, skip=0.4)
    elif kind == "cafe":
        b.pic("chalk1", cx + w * 0.25, y1 - 0.05, z + 0.25, 0.42); row(0.7, y0 + 0.2, i_plant, h=0.3, skip=0.2); row(0.5, y1 - 0.2, i_cake, skip=0.4)
    elif kind == "hardware":
        b.pic("tools", cx, y1 - 0.02, z + 0.30, min(1.3, w * 0.8)); a, c = steps("chip:brown", 0.10, 0.20); row(0.22, y1 - 0.13, i_paint, up=c, skip=0.2); row(0.26, y1 - 0.34, lambda *q: i_box(*q, h=0.10), up=a); row(0.3, y0 + 0.06, i_paint, skip=0.5)
    elif kind == "travel agent":
        n = max(1, int(w / 0.55))
        for i in range(n):
            b.pic(f"travel{r.randrange(3)}", x0 + (i + 0.5) * w / n, y1 - 0.02, z + 0.55, 0.42)
        row(0.75, y1 - 0.25, lambda *q: r.choice((i_suitcase, i_globe, i_boat))(*q), skip=0.05); i_boat(b, cx, y0 + 0.14, z, r)
    elif kind == "locksmith":
        b.pic("keys", cx, y1 - 0.02, z + 0.30, min(1.2, w * 0.7)); row(0.36, y1 - 0.2, i_lock, skip=0.2); row(0.4, y0 + 0.12, lambda *q: i_box(*q, h=0.09), skip=0.3)
    elif kind == "fishmonger":
        with b.at(cx, (y0 + y1) / 2 + 0.03, z + 0.12, 0, -9):
            b.box(0, 0, 0, w - 0.1, y1 - y0 - 0.06, 0.05, "chip:white"); b.box(0, -(y1 - y0) / 2 + 0.02, -0.06, w - 0.1, 0.03, 0.13, "steel")
            for i in range(int(w / 0.15)):
                if lit or r.random() < 0.0:
                    i_fish(b, -w / 2 + 0.14 + i * 0.15, r.uniform(-0.03, 0.03), 0.05, r)
        row(0.4, y0 + 0.02, i_card, skip=0.3)
    elif kind == "camera shop":
        a, c = steps("chip:charcoal"); row(0.26, y1 - 0.12, i_camera, up=c); row(0.28, y1 - 0.34, i_camera, up=a, skip=0.25); row(0.5, y0 + 0.06, lambda *q: i_box(*q, c="chip:yellow", h=0.07, w=0.1), skip=0.2)
    elif kind == "bank branch":
        row(1.4, y1 - 0.25, i_plant, h=0.8, skip=0); b.pic("poster.vote" if r.random() < 0.3 else "poster.lost", cx, y1 - 0.02, z + 0.4, 0.4)
    elif kind == "record shop":
        n = max(1, int(w / 0.36))
        for i in range(n):
            i_sleeve(b, x0 + (i + 0.5) * w / n, y1 - 0.18, z + 0.02, r)
            if r.random() < 0.8:
                i_sleeve(b, x0 + (i + 0.5) * w / n, y1 - 0.05, z + 0.42, r, tilt=4)
    elif kind == "noodle bar":
        row(0.34, y0 + 0.16, i_bowl, up=0.0); row(0.34, y0 + 0.02, i_card)
    elif kind == "laundrette":
        row(0.7, y1 - 0.2, i_box, h=0.22)
    elif kind == "diner":
        row(0.5, y0 + 0.2, i_cake, skip=0.4)


# ---------------------------------------------------------------- the shopfront
def shopfront(w, kind, name=None, state="open", seed=0, awning=None, sign="painted", depth=None, back=True):
    kind = ALIAS.get(kind.lower(), kind.lower())
    if state == "empty" or kind == "empty shop":
        state = "empty" if state in ("empty", "open", "closed") else state
    K_ = KINDS[kind]
    rng = random.Random(f"{kind} {seed} {w:.2f}")
    name = K_["names"][rng.randrange(len(K_["names"])) if seed is None else seed % len(K_["names"])] if name is None else name
    look, H = K_["look"], 3.75
    paint = K_["paint"][(seed // 2) % len(K_["paint"])]
    on = state == "open"
    room = on and kind in ROOMS and depth != 0
    deep = max(2.5, min(4.0, depth or (3.6 if w > 4 else 3.0))) if room else 1.12
    S = dict(look=look, top=2.92, riser=dict(timber=0.55, steel=0.46, plain=0.60, stone=0.75)[look] - (0.0 if not room else 0.04), transom=2.36 if look != "stone" else 2.45, post=0.062 if look == "timber" else 0.045, pane=dict(timber=1.05, steel=1.7, plain=1.4, stone=1.6)[look],
             frame=dict(timber=paint, steel="steel", plain=paint, stone="brass")[look], base=dict(timber=paint, steel="tile", plain="tile", stone="stone")[look], sill=dict(timber=paint, steel="steel", plain=paint, stone="stone")[look], metal="brass" if look in ("timber", "stone") else "steel",
             door=dict(timber=paint if rng.random() < 0.6 else "timber", steel="steel", plain=paint, stone="timber")[look])
    if look == "stone":
        S["base"] = S["sill"] = "chip:grey"
    body = dict(timber=paint, steel=paint, plain=paint, stone="chip:ivory")[look]
    trim = ("cream" if body in ("black",) and rng.random() < 0.5 else body)
    pil = dict(timber=0.25, steel=0.14, plain=0.18, stone=0.42)[look]
    pil = min(pil, w * 0.08)
    b, fine, far = Bag(rng), Bag(rng), Bag(rng)
    X = w / 2
    # --- piers, fascia, cornice
    F0, F1 = 3.02, 3.55
    for s in (-1, 1):
        x = s * (X - pil / 2)
        b.box(x, 0.16, 0, pil, 0.28, F0, body, skip="bud")
        if look in ("timber", "stone"):
            b.box(x, 0.150, 0, pil + 0.03, 0.30, 0.30 if look == "timber" else 0.5, body, skip="bd"); _frame(fine, x, 0.38, pil - 0.07, 2.30, 0.014, 0.022, 0.018, trim, 0.005)
            fine.extrude([(0.02, 2.80), (-0.015, 2.82), (-0.015, 2.85), (-0.03, 2.87), (-0.03, 2.91), (0.02, 2.93)], x - pil / 2 - 0.01, x + pil / 2 + 0.01, trim)
            _console(b, fine, x, pil, 2.93, F1 + 0.01, trim)
        else:
            fine.box(x, 0.012, 0, pil + 0.004, 0.02, 0.32, "steel", 0.004)
            for k in (0.35, 0.65):
                fine.box(x - pil / 2 + pil * k, 0.014, 0.34, 0.012, 0.014, F0 - 0.4, "steel", skip="ud")
    inner = w - 2 * pil if look in ("timber", "stone") else w
    b.box(0, 0.18, 2.90, w - 2 * pil, 0.24, F0 - 2.90, body, skip="blr")                       # blind box, and the slot the blind comes out of
    fine.box(0, 0.056, 2.925, w - 2 * pil - 0.06, 0.012, 0.045, "black", skip="blr")
    board = body if body.startswith("chip") else "pic:board." + ("black" if sign in ("neon", "letters") and body == "cream" else body)
    b.box(0, 0.18, F0, inner, 0.24, F1 - F0, board, skip="blr")
    b.extrude([(y, F1 + z) for y, z in CORNICE[look]], -X, X, trim, smooth=30)
    fine.extrude([(0.06, F0 - 0.012), (0.035, F0 - 0.012), (0.03, F0 + 0.0), (0.035, F0 + 0.02), (0.06, F0 + 0.026)], -inner / 2, inner / 2, trim, caps=False)
    b.box(0, 0.33, 2.90, w, 0.06, H - 2.90, "black", skip="fblr")                              # soffit behind
    # --- the sign over the door
    neon_on = on or (state == "closed" and rng.random() < 0.25)
    ty = K_["type"][seed % len(K_["type"])]
    if body == "cream" or look == "stone":
        ty = {"block": "slab", "gilt": "slab" if look != "stone" else "black", "cream": "black", "inline": "slab", "script": "red"}.get(ty, ty)
    elif ty in ("red", "black", "slab"):
        ty = "block"
    gone = ()
    if state == "empty" and name:
        gone = tuple(i for i in range(len(name)) if rng.random() < 0.35)
    span = inner - (0.35 if look in ("timber", "stone") else 0.7)
    lights = []
    if sign == "painted" and name:
        cap = 0.30 if ty != "script" else 0.33
        used = type_(b, name, ty, 0, 0.054, F0 + 0.125 if ty != "script" else F0 + 0.14, cap, fit=span, missing=gone)
        for z in (F0 + 0.045, F1 - 0.055):                                                     # a coach line round the board
            fine.box(0, 0.058, z, inner - 0.12, 0.004, 0.008, "chip:gold" if body != "cream" else "chip:oxblood", skip="b")
        for s in (-1, 1):
            fine.box(s * (inner / 2 - 0.06), 0.058, F0 + 0.045, 0.008, 0.004, F1 - F0 - 0.10, "chip:gold" if body != "cream" else "chip:oxblood", skip="b")
        if state in ("open", "closed", "shuttered") and look != "steel":
            n = max(2, round(w / 1.6))
            for i in range(n):
                gooseneck_(b, fine, -w / 2 + (i + 0.5) * w / n, F1 + 0.02, lit=on, reach=0.44)
            if on:
                lights.append(("warm", 0, -0.42, F1 - 0.06, (9 if body == "cream" or look == "stone" else 18) * n, w * 0.8, 0.12, (0, 0.10, F0 - 0.2)))
        elif state in ("open", "closed") and look == "steel":                                  # a strip lamp in a hood instead
            b.box(0, -0.13, F1 + 0.055, w - 0.5, 0.10, 0.05, "steel"); b.box(0, -0.13, F1 + 0.045, w - 0.6, 0.035, 0.012, "glow:white" if on else "dead", skip="u")
            for s in (-1, 1):
                b.box(s * (w / 2 - 0.6), -0.05, F1 + 0.075, 0.03, 0.12, 0.02, "steel")
            if on:
                lights.append(("warm", 0, -0.30, F1 + 0.02, (5 if body == "cream" else 12) * w, w * 0.8, 0.06, (0, 0.10, F0 + 0.1)))
    elif sign == "neon" and name:
        c = K_["neon"][0]
        neon(b, fine, name, 0, 0.010, F0 + 0.12, 0.32, c, dead=[i for i in range(len(name)) if rng.random() < 0.06] if neon_on else (), lit=neon_on, fit=span)
        for z in (F0 + 0.045, F1 - 0.045):
            b.tube([(-inner / 2 + 0.12, 0.05, z), (-inner / 2 + 0.12, 0.02, z), (inner / 2 - 0.12, 0.02, z), (inner / 2 - 0.12, 0.05, z)], 0.007, "neon." + ("amber" if c != "amber" else "red") if neon_on else "dead", 5)
        if neon_on:
            lights.append((c, 0, -0.10, F0 + 0.2, 34 * min(w, 5), w * 0.7, 0.25, None))
    elif sign == "box" and name:
        W = inner - 0.10
        _lightbox(b, fine, 0, -0.03, F0 + 0.03, W, 0.47, name, "black" if K_["light"] == "cold" else "red", K_["light"], neon_on)
        if neon_on:
            lights.append((K_["light"], 0, -0.16, F0 + 0.2, 45 * min(w, 5), W, 0.4, None))
    elif sign == "letters" and name:
        c = K_["neon"][0]
        channel(b, name, 0, -0.035, F0 + 0.12, 0.31, "glow:" + {"pink": "red", "teal": "green"}.get(c, c) if neon_on else "chip:cream", "steel" if look != "timber" else "brass", 0.07, fit=span)
        if neon_on:
            lights.append((c, 0, -0.12, F0 + 0.2, 28 * min(w, 5), w * 0.7, 0.25, None))
    # --- the shut ones need no more
    fl = K_["floor"]
    b.box(0, 0.10, 0, w - 2 * pil, 0.40, 0.022, "chip:grey", skip="bdlr")
    if state == "shuttered":
        n = 1 if w < 4.2 else 2
        if w >= 2.9:                                                                           # the door keeps its own narrow one
            dx = rng.choice((-1, 1)); parts = [(-X + pil, X - pil - 1.25), (X - pil - 1.25, X - pil)] if dx > 0 else [(-X + pil, -X + pil + 1.25), (-X + pil + 1.25, X - pil)]
        else:
            parts = [(-X + pil, X - pil)]
        c = rng.choice(("chip:grey", "chip:silver", "chip:mint", "chip:grey", "chip:tan", "chip:steel"))
        for i, (p, q) in enumerate(parts):
            shutter(b, fine, p, q, 0.02, 2.92, 0.14, c, rng, gap=0.0)
        b.box(0, 0.20, 2.70, w - 2 * pil, 0.18, 0.22, "steel", skip="blr")
        b.done("Shopfront")
        with near(45):
            fine.done("Shopfront fine")
        if awning:
            _awning(w - 0.1, state="folded", cloth=awning.split()[0], rng=rng)
        return dict(depth=0.35, name=name, state=state)
    # --- where the door is
    ow = 1.07
    xl, xr = -X + pil, X - pil
    place = "side" if w < 4.0 or (w < 6.4 and rng.random() < 0.55) else "middle"
    if look == "stone":
        place = "middle"
    dx = 0.0 if place == "middle" else (xl + ow / 2 if rng.random() < 0.5 else xr - ow / 2)
    recess = look in ("timber", "stone") and not room and state != "empty" and (xr - xl) > 2.6 and rng.random() < 0.65
    Yd, Y0 = (0.98 if recess else 0.25), 0.25
    BACK = 1.12
    spl = 0.28 if recess else 0.0
    left = (xl, dx - ow / 2) if dx - ow / 2 - xl > 0.35 else None
    right = (dx + ow / 2, xr) if xr - dx - ow / 2 > 0.35 else None
    bays = []
    for q, s in ((left, -1), (right, 1)):
        if not q:
            continue
        x0, x1 = q
        if s < 0:
            f1 = x1 - spl; front_, base = (x0, f1), [(x0, Y0), (f1, Y0), (x1, Yd), (x1, BACK), (x0, BACK)]
        else:
            f0 = x0 + spl; front_, base = (f0, x1), [(x0, BACK), (x0, Yd), (f0, Y0), (x1, Y0), (x1, BACK)]
        with b.at(front_[0], Y0), fine.at(front_[0], Y0):
            _screen(b, fine, front_[1] - front_[0], S)
        if recess:
            P, Q = ((f1, Y0), (x1, Yd)) if s < 0 else ((x0, Yd), (f0, Y0))
            L, yaw = math.hypot(Q[0] - P[0], Q[1] - P[1]), math.degrees(math.atan2(Q[1] - P[1], Q[0] - P[0]))
            with b.at(P[0], P[1], 0, yaw), fine.at(P[0], P[1], 0, yaw):
                _screen(b, fine, L, S, 0)
        bays.append((front_, base))
        if not room:                                                                           # the window's own bed, cheeks and ceiling
            z = S["riser"]
            b.add("chip:" + ("walnut" if look == "timber" else "ivory"), [(x, y, z) for x, y in base], [tuple(range(len(base)))])
            b.add("chip:charcoal", [(x, y, 2.90) for x, y in base], [tuple(range(len(base)))[::-1]])
            e = x0 if s < 0 else x1
            b.add("chip:walnut" if look == "timber" else "chip:tan", [(e, Y0, z), (e, BACK, z), (e, BACK, 2.9), (e, Y0, 2.9)], [(0, 1, 2, 3)] if s > 0 else [(3, 2, 1, 0)])
            if not recess:
                e = x1 if s < 0 else x0
                b.add("chip:walnut", [(e, Y0 + 0.05, 0), (e, BACK, 0), (e, BACK, z + 0.02), (e, Y0 + 0.05, z + 0.02)], [(0, 1, 2, 3)] if s < 0 else [(3, 2, 1, 0)])
            if look in ("timber", "stone") and kind not in ("cafe", "bank branch"):            # a low back to the window
                fine.box((x0 + x1) / 2, BACK - 0.04, z, x1 - x0 - 0.02, 0.02, 0.34, "timber")
    with b.at(dx, Yd), fine.at(dx, Yd):
        _door(b, fine, S, state, rng=rng)
    if recess:                                                                                 # lobby
        m0, m1 = dx - ow / 2 - (spl if left else 0), dx + ow / 2 + (spl if right else 0)
        p = [(m0, 0.12), (m1, 0.12), (dx + ow / 2, Yd + 0.05), (dx - ow / 2, Yd + 0.05)]
        b.add("pic:floor.black", [(x, y, 0.026) for x, y in p], [(0, 1, 2, 3)]); b.add("chip:cream", [(x, y, 2.90) for x, y in p], [(3, 2, 1, 0)])
        for e, q in ((dx - ow / 2, left), (dx + ow / 2, right)):
            if not q:
                b.add(body, [(e, 0.2, 0), (e, Yd, 0), (e, Yd, 2.9), (e, 0.2, 2.9)], [(0, 1, 2, 3)] if e > dx else [(3, 2, 1, 0)])
        fine.box(dx, 0.62, 0.028, 0.72, 0.42, 0.014, "chip:walnut", 0.004)
        b.lathe([(0.0, -0.05), (0.07, -0.045), (0.10, 0.0)], dx, 0.6, 2.90, "glow:white" if on else "dead", 10)
        if on:
            lights.append(("warm", dx, 0.6, 2.80, 14, 0.2, 0.2, (dx, 0.4, 0)))
    else:
        fine.box(dx, -0.16, 0.0, 0.80, 0.42, 0.012, "chip:charcoal", 0.004) if state != "empty" else None
        if not room:
            b.add("pic:" + fl, [(dx - ow / 2, Y0, 0.02), (dx + ow / 2, Y0, 0.02), (dx + ow / 2, BACK, 0.02), (dx - ow / 2, BACK, 0.02)], [(0, 1, 2, 3)])
            for e, q, sgn in ((dx - ow / 2, left, 1), (dx + ow / 2, right, -1)):
                if not q:
                    b.add("chip:tan", [(e, Y0, 0), (e, BACK, 0), (e, BACK, 2.9), (e, Y0, 2.9)], [(0, 1, 2, 3)] if sgn < 0 else [(3, 2, 1, 0)])
            b.add("chip:charcoal", [(dx - ow / 2, Y0, 2.9), (dx + ow / 2, Y0, 2.9), (dx + ow / 2, BACK, 2.9), (dx - ow / 2, BACK, 2.9)], [(3, 2, 1, 0)])
    # --- words and light on the glass
    words = list(K_["words"])
    rng.shuffle(words)
    for i, ((x0, x1), base) in enumerate(bays):
        L = x1 - x0
        if state == "empty":
            for k in range(max(1, int(L / 1.1))):
                x = x0 + (k + 0.5) * L / max(1, int(L / 1.1))
                if rng.random() < 0.6:
                    b.pic("whitewash", x, Y0 + 0.02, S["riser"] + 0.06, min(1.1, L), S["transom"] - S["riser"] - 0.05)
                else:
                    for a in range(2):
                        for c in range(3):
                            with b.at(x + (a - 0.5) * 0.5, Y0 + 0.022 + 0.002 * (a + c), S["riser"] + 0.06 + c * 0.6, 0, 0, rng.uniform(-3, 3)):
                                b.pic("newspaper", 0, 0, 0, 0.50, 0.64)
            if i == 0:
                b.box((x0 + x1) / 2, Y0 - 0.060, 1.30, 1.02, 0.02, 0.70, "chip:white"); b.pic("lease", (x0 + x1) / 2, Y0 - 0.0715, 1.31, 1.0, 0.68)
        elif L > 0.7 and i < len(words) and look != "stone":
            t, n = words[i], max(0, round(L / S["pane"]) - 1) + 1
            bright = on and kind not in ("bar", "bookshop")
            ink = ("red" if look != "timber" else "slab") if bright else "leaf" if look == "timber" else "small"
            bits = t.split("  ")
            if len(bits) > n:
                bits = [t] if n == 1 else [" ".join(bits[: len(bits) - n + 1])] + bits[len(bits) - n + 1:]
            elif len(bits) < n:
                bits = bits + [""] * (n - len(bits))
            if kind != "noodle bar" or not on:
                for j, bit in enumerate(bits):
                    if bit:
                        type_(fine, bit, ink, x0 + (j + 0.5) * L / n, Y0 - 0.004, S["transom"] - 0.24, 0.105, fit=L / n - 0.26, gap=0.08, arch=0.045 if look == "timber" else 0.0)
            if L > 1.2 and not on and rng.random() < 0.5:
                fine.pic(rng.choice([k for k in WHERE if k.startswith("poster.")]), x1 - 0.32, Y0 + 0.016, S["riser"] + 0.12, 0.36)
    if state != "empty":
        for (x0, x1), base in bays:
            if not room:
                dress(fine, kind, min(p[0] for p in base) + 0.08, max(p[0] for p in base) - 0.08 if not recess else x1, S["riser"], rng, lit=on)
    # tubes hung inside the glass
    if on and bays:
        (x0, x1), _ = max(bays, key=lambda q: q[0][1] - q[0][0])
        c, shape = K_["neon"]
        n = max(0, round((x1 - x0) / S["pane"]) - 1) + 1                                       # keep each clear of the mullions
        lx = lambda i: x0 + (i + 0.5) * (x1 - x0) / n
        y, z = Y0 + 0.10, S["transom"] - 0.66
        gone_ = (rng.randrange(4),) if rng.random() < 0.2 else ()
        def board_(x, room_):
            q = min(room_, 0.90)
            b.box(x, y + 0.055, z + 0.005, q, 0.016, 0.31, "black", 0.004)
            for k in (-0.4, 0.4):
                fine.rod((x + k * q, y + 0.055, z + 0.31), (x + k * q, y + 0.055, S["transom"] + 0.03), 0.003, "steel", 3)
        if shape and n > 1:
            neon(b, fine, shape, lx(0), y, z - 0.10, 0.44); board_(lx(n - 1), (x1 - x0) / n * 0.86); neon(b, fine, "OPEN", lx(n - 1), y, z + 0.065, 0.19, c, dead=gone_, fit=min(0.74, (x1 - x0) / n * 0.72))
        elif shape:
            neon(b, fine, shape, lx(0), y, z - 0.16, 0.40)
        else:
            board_(lx(0), (x1 - x0) / n * 0.86); neon(b, fine, "OPEN", lx(0), y, z + 0.065, 0.19, c, dead=gone_, fit=min(0.74, (x1 - x0) / n * 0.72))
        lights.append((c, (x0 + x1) / 2, Y0 - 0.10, z, 16, 0.8, 0.3, (0, -1.5, 0)))
    # --- behind the glass
    if room:
        ROOMS[kind](b, w, deep, S, rng, dx, lights, K_)
    else:
        lv = {"open": 1.0 if K_["light"] == "cold" else 1.25, "closed": 0.25 if rng.random() < 0.5 else 0.0, "empty": 0.0}[state]      # some leave one lamp on at the back
        rk, pick = PICK[kind]
        room_pane(0, BACK, 0.0, w - 0.02, 2.92, kind=rk, level=lv, room_w=w, sill=0.0, rng=rng, pick=pick)
        if on:
            lights.append((K_["light"], 0, 0.62, 2.82, 22 * min(w, 6), w * 0.7, 0.25, (0, -0.9, 0)))
            for x in np.linspace(-X + pil + 0.5, X - pil - 0.5, max(2, round(w / 1.3))):       # the lamps in the window heads
                fine.lathe([(0.0, -0.055), (0.045, -0.05), (0.05, 0.0)], x, 0.55, 2.90, "glow:white" if K_["light"] != "cold" else "glow:cold", 8)
    b.done("Shopfront")
    with near(45):
        fine.done("Shopfront fine")
    for c, x, y, z, watt, sx, sy, aim in lights:
        throw(x, y, z, c, watt, sx, sy, aim, "Shop light")
    if awning:
        q = awning.split()
        _awning(w - 0.1, cloth=q[0], state=q[1] if len(q) > 1 else "open", rng=rng)
    if kind == "barber":
        with_ = X - pil / 2
        _pole(-with_ if dx > 0 else with_, 1.45, on)
    return dict(depth=deep, name=name, state=state)


# ---------------------------------------------------------------- signs
def _lightbox(b, fine, x, y, z, w, h, text, style, tone="warm", lit=True, d=0.16, both=False, words=True):
    """An opal box with tubes in it. Front face at y - d."""
    b.box(x, y - d / 2 + 0.005, z, w, d - 0.01, h, "steel", skip="fb" if both else "f")
    for s in ((-1, 1) if both else (-1,)):
        with b.at(x, y - d if s < 0 else y, z, 0 if s < 0 else 180):
            b.pic("opal." + (tone if "opal." + tone in WHERE else "warm"), 0, 0.004, 0.012, w - 0.02, h - 0.024, lit=lit)
            if words and text:
                type_(b, text, style, 0, 0.0005, h * 0.27, h * 0.48, fit=w * 0.90, gap=0.05)
        with fine.at(x, y - d if s < 0 else y, z, 0 if s < 0 else 180):
            _frame(fine, 0, 0, w, h, 0.0, 0.022, 0.02, "steel", 0.004)


def box_sign(text, w=2.4, h=0.5, z=2.8, light="warm", style="black", lit=True, hang=False):
    with bags("Box sign") as (b, fine):
        if not hang:
            _lightbox(b, fine, 0, 0, z, w, h, text, style, light, lit)
        else:                                                                                  # out over the pavement, faces left and right
            with b.at(0, -0.12 - w / 2, 0, 90), fine.at(0, -0.12 - w / 2, 0, 90):
                _lightbox(b, fine, 0, 0.09, z, w, h, text, style, light, lit, 0.18, both=True)
            for q in (z + 0.08, z + h - 0.08):
                b.rod((0, 0, q), (0, -0.14, q), 0.02, "steel", 6); fine.box(0, -0.008, q - 0.06, 0.12, 0.016, 0.12, "steel", 0.004)
    if lit:
        if hang:
            for s in (-1, 1):
                ball(s * 0.42, -0.12 - w / 2, z + h / 2, light, 26 * w * h * 2, 0.35)
        else:
            throw(0, -0.22, z + h / 2, light, 60 * w * h * 2, w * 0.9, h * 0.9)


def blade_sign(text, z=2.9, w=0.9, h=0.6, out=1.0, shape="board", lit=False, paint="green", style="gilt"):
    """A painted board (or an oval, a shield) hung from an iron bracket, reading from both sides. lit adds two small lamps."""
    cy = -0.12 - w / 2 if out is None else -max(out - w / 2, 0.12 + w / 2)
    ink = {"cream": {"gilt": "slab", "block": "slab", "cream": "black", "script": "red"}.get(style, style)}.get(paint, style)
    with bags("Blade sign") as (b, fine):
        n = 20
        if shape == "oval":
            o = [(w / 2 * math.cos(a), h / 2 + h / 2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        elif shape == "shield":
            o = [(-w / 2, h), (-w / 2, h * 0.4), (-w * 0.3, h * 0.12), (0, 0), (w * 0.3, h * 0.12), (w / 2, h * 0.4), (w / 2, h)]
        else:
            o = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (0.12 * w, h), (0, h * 1.10), (-0.12 * w, h), (-w / 2, h)]
        with b.at(0, cy, z, 90), fine.at(0, cy, z, 90):
            b.plate(o, -0.022, 0.022, "pic:board." + paint, back=True, side=paint)
            for s in (0, 180):
                with b.at(0, 0, 0, s), fine.at(0, 0, 0, s):
                    words = text.split("/") if "/" in text else [text]
                    for i, t in enumerate(words):
                        c = h * (0.42 if len(words) == 1 else 0.30)
                        type_(b, t, ink, 0, -0.0235, h * 0.5 + (len(words) / 2 - i - 1) * c * 1.25 + c * 0.14, c, fit=w * 0.80)
                    m = [(x * 0.93, h / 2 + (q - h / 2) * 0.90) for x, q in o]
                    fine.tube([(x, -0.024, q) for x, q in m], 0.005, "chip:gold" if paint != "cream" else "chip:oxblood", 4, closed=True)
        top = z + h * 1.10 + 0.13
        end = cy - w / 2 - 0.05
        b.rod((0, 0.0, top), (0, end, top), 0.014, "black", 6); b.lathe([(0, -0.03), (0.028, 0.0), (0, 0.03)], 0, end, top, "chip:gold", 8, 90)
        b.tube([(0, 0.0, top - 0.42)] + [(0, -0.36 * math.sin(a), top - 0.42 * math.cos(a)) for a in np.linspace(0.3, 1.35, 6)] + [(0, -0.52, top)], 0.010, "black", 5)
        fine.tube([(0, -0.14 - 0.075 * math.cos(a) * (1 - a / 14), top - 0.11 + 0.075 * math.sin(a) * (1 - a / 14)) for a in np.linspace(0, 8.6, 18)], 0.007, "black", 4)
        for q in (-0.36, 0.36):
            for s in (0,):
                b.rod((0, cy + q * w, top), (0, cy + q * w, z + h * 0.98), 0.0055, "black", 4)
        fine.box(0, -0.008, top - 0.48, 0.09, 0.016, 0.56, "black", 0.005)
        if lit:
            for s in (-1, 1):
                b.tube([(0, cy, top + 0.0), (s * 0.12, cy, top + 0.10), (s * 0.30, cy, top + 0.10), (s * 0.34, cy, top + 0.04)], 0.008, "black", 5); b.lathe([(0.07, -0.06), (0.05, -0.02), (0.018, 0.01), (0, 0.03)], s * 0.34, cy, top + 0.03, "chip:bottle", 10); b.lathe([(0, -0.045), (0.05, -0.045)], s * 0.34, cy, top + 0.03, "glow:white", 8)
    if lit:
        for s in (-1, 1):
            light("spot", (s * 0.34, cy, top - 0.02), THROW["warm"], 50, NIGHT, 0.05, aim=(s * 0.05, cy, z), angle=120, blend=0.8, name="Sign lamp")


def neon_sign(what, h=0.4, z=2.6, color="red", board=True, dead=(), lit=True, y=-0.02):
    """Tubes on a dark backing board (or straight on the wall). Text or a shape. "OPEN/LATE" makes two lines."""
    words = what.upper().split("/") if what not in SHAPES else [what]
    with bags("Neon sign") as (b, fine):
        wide = max(h if t in SHAPES else sum(STROKES[c][0] if c in STROKES else 0.32 for c in t) * h + 0.24 * h * (len(t) - 1) for t in words)
        tall = len(words) * h * 1.45 - h * 0.45
        if board:
            b.box(0, y - 0.02, z - h * 0.32, wide + h * 0.75, 0.04, tall + h * 0.64, "black", skip="b")
            fine.box(wide * 0.36, y - 0.065, z - h * 0.32 + 0.02, 0.16, 0.05, 0.07, "steel", 0.006); _frame(fine, 0, z - h * 0.32, wide + h * 0.75, tall + h * 0.64, y - 0.045, 0.016, 0.014, "steel", 0.003)
            y -= 0.04
        for i, t in enumerate(words):
            neon(b, fine, t, 0, y - 0.05, z + (len(words) - 1 - i) * h * 1.45, h, color, dead if i == 0 else (), lit)
        fine.tube([(wide * 0.4, y, z + tall), (wide * 0.45, y - 0.01, z + tall + 0.12), (wide * 0.44, 0.0, z + tall + 0.30)], 0.007, "black", 4)
    if lit:
        c = color if what not in SHAPES else SHAPES[what][0][0]
        n = max(1, math.ceil(wide / 1.1))
        for i in range(n):
            ball(-wide / 2 + (i + 0.5) * wide / n, y - 0.42, z + tall / 2, c, 55 * max(0.3, wide) * max(h, 0.25) / n, 0.3)
    return wide


def hotel_sign(text="HOTEL", h=0.62, z=4.2, color="red", out=0.25, dead=(), lit=True, tag=None):
    """A tall blade standing out from the wall, letters down both faces, a run of tube round the edge. Bottom at z."""
    n, w = len(text), h * 1.35
    tall = n * h * 1.22 + h * 0.6
    cy = -(out + w / 2)
    with bags("Hotel sign", fine=70) as (b, fine):
        b.box(0, cy, z, 0.24, w, tall, "oxblood" if color != "red" else "navy", skip="")
        for q in (z, z + tall):
            b.box(0, cy, q - 0.02, 0.30, w + 0.06, 0.05, "steel")
        b.box(0, cy, z + tall + 0.03, 0.16, w * 0.6, 0.10, "steel"); b.box(0, cy, z + tall + 0.13, 0.10, w * 0.3, 0.10, "steel")
        for s in (90, -90):
            with b.at(0, cy, 0, s), fine.at(0, cy, 0, s):
                for i, c in enumerate(text.upper()):
                    q = z + tall - h * 0.35 - (i + 1) * h * 1.22 + h * 0.22
                    channel(b, c, 0, -0.155, q, h, "chip:cream", "steel", 0.035)
                    neon(b, fine, c, 0, -0.195, q + h * 0.08, h * 0.84, color, dead=(0,) if i in dead else (), lit=lit, back=0.04, r=0.012)
                e = "neon." + ("amber" if color != "amber" else "red") if lit else "dead"
                for x in (-w / 2 + 0.05, w / 2 - 0.05):
                    b.tube([(x, -0.13, z + 0.08), (x, -0.155, z + 0.08), (x, -0.155, z + tall - 0.08), (x, -0.13, z + tall - 0.08)], 0.010, e, 5)
        for q in np.linspace(z + 0.25, z + tall - 0.25, 3):
            b.box(0, -out / 2, q, 0.07, out, 0.07, "steel"); fine.box(0, -0.01, q - 0.09, 0.20, 0.02, 0.25, "steel", 0.005)
        b.rod((0, -0.02, z + tall + 0.9), (0, cy, z + tall + 0.1), 0.008, "steel", 4)
        if tag:
            _lightbox_side(b, fine, cy, z - 0.62, w * 1.05, 0.56, tag, lit)
    if lit:
        for s in (-1, 1):
            for q in (0.22, 0.75):
                ball(s * 0.55, cy - 0.1, z + tall * q, color, 26 * n * h, 0.4, "Hotel light")


def _lightbox_side(b, fine, cy, z, w, h, pic, lit):
    b.box(0, cy, z, 0.18, w, h, "steel", skip="lr")
    for s in (90, -90):
        with b.at(0, cy, z, s):
            b.pic(pic, 0, -0.09, 0, w, h, lit=lit)


def roof_sign(text, h=1.6, color="red", legs=1.2, dead=(), lit=True):
    """Big letters on a steel scaffold, standing on the roof at z = 0 and read from the street. Tubes in open trays."""
    words = text.upper()
    with bags("Roof sign", fine=90) as (b, fine):
        wide = sum(STROKES[c][0] if c in STROKES else 0.32 for c in words) * h + 0.24 * h * (len(words) - 1)
        for q in (legs, legs + h * 0.5, legs + h * 1.04):
            b.box(0, 0.10, q - 0.03, wide + 0.5, 0.06, 0.07, "black")
        n = max(2, round(wide / 1.8))
        for i in range(n + 1):
            x = -wide / 2 - 0.1 + i * (wide + 0.2) / n
            b.box(x, 0.13, 0, 0.07, 0.07, legs + h * 1.1, "black"); b.rod((x, 0.13, legs + h * 0.9), (x, 0.13 + h * 0.9 + 0.3, 0.02), 0.028, "black", 5); b.box(x, 0.13 + h * 0.9 + 0.3, 0, 0.25, 0.25, 0.03, "black")
            if i < n:
                fine.rod((x, 0.15, 0.1), (x + (wide + 0.2) / n, 0.15, legs), 0.014, "black", 4); fine.rod((x, 0.15, legs), (x + (wide + 0.2) / n, 0.15, 0.1), 0.014, "black", 4)
        pen = -wide / 2
        for i, c in enumerate(words):
            q = STROKES.get(c, (0.32, []))[0]
            if c in STROKES:
                channel(b, c, pen + q * h / 2, 0.03, legs, h, "chip:oxblood" if color == "red" else "chip:charcoal", "steel", 0.05)
                on = lit and i not in dead
                neon(b, None, c, pen + q * h / 2, -0.04, legs + h * 0.04, h * 0.92, color, lit=on, r=0.017, back=0.06)
            pen += (q + 0.24) * h
    if lit:
        n = max(1, math.ceil(wide / 3))
        for i in range(n):
            ball(-wide / 2 + (i + 0.5) * wide / n, -1.0, legs + h / 2, color, 90 * wide * h / n, 0.6, "Roof sign light")


def pharmacy_cross(z=3.0, size=0.8, out=0.9, lit=True):
    a = size / 2; t = size / 6
    o = [(-t, 0), (t, 0), (t, a - t), (a, a - t), (a, a + t), (t, a + t), (t, size), (-t, size), (-t, a + t), (-a, a + t), (-a, a - t), (-t, a - t)]
    cy = -out + size / 2
    with bags("Cross") as (b, fine):
        with b.at(0, cy, z, 90), fine.at(0, cy, z, 90):
            b.plate(o, -0.08, 0.08, "chip:cream", back=True, side="steel")
            for s in (0, 180):
                with b.at(0, 0, 0, s), fine.at(0, 0, 0, s):
                    for k, c in ((0.80, "green"), (0.58, "green"), (0.36, "white")):
                        g = 1 - k
                        p = [(x - math.copysign(min(abs(x), t * g * 1.3), x), a + (q - a) - math.copysign(min(abs(q - a), t * g * 1.3), q - a)) for x, q in o]
                        b.tube([(x, -0.11, q) for x, q in p], 0.0085, "neon." + c if lit else "dead", 5, closed=True)
                    for q in (0.2, 0.8):
                        fine.rod((0, -0.08, size * q), (0, -0.105, size * q), 0.006, "dead", 4)
        for q in (z + a,):
            b.rod((0, 0, q), (0, cy + a, q), 0.02, "steel", 6); fine.box(0, -0.008, q - 0.09, 0.14, 0.016, 0.18, "steel", 0.004)
    if lit:
        for s in (-1, 1):
            ball(s * 0.42, cy, z + a, "green", 34 * size, 0.3)


def ball(x, y, z, color, watts, size=0.25, name="Sign light"):
    """Light from something hanging free: the wall behind gets some too, with no edge."""
    return light("point", (x, y, z), THROW[color], watts * GAIN, NIGHT, size, name=name)


def _pole(x, z, lit=True):
    """The barber's pole, on its bracket by the door."""
    with bags("Barber pole") as (b, fine):
        n, L, r = 14, 0.62, 0.062
        for k in range(12):
            t0, t1 = k / 12, (k + 1) / 12
            for i in range(n):                                                                 # stripes wind round as they climb
                c = ("chip:red", "chip:white", "chip:navy", "chip:white")[int((i / n * 4 + k / 12 * 5) % 4)]
                a, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                p = [(x + r * math.cos(q), -0.16 + r * math.sin(q), z + 0.12 + L * t) for q, t in ((a, t0), (a1, t0), (a1, t1), (a, t1))]
                q = [Vector((math.cos(u), math.sin(u), 0)) for u in (a, a1, a1, a)]
                c = c.replace("chip:navy", "chip:blue").replace("chip", "glow") if lit else c
                b.add(c, p, [(0, 1, 2, 3)], nor=q)
        for q, m in ((z, 1), (z + 0.12 + L, -1)):
            pr = [(0.0, 0.0), (0.03, 0.01), (0.07, 0.05), (0.076, 0.10), (0.076, 0.12), (0.06, 0.125)]
            b.lathe(pr if m > 0 else [(rr, 0.12 - zz) for rr, zz in pr[::-1]], x, -0.16, q, "steel", 14)
        b.lathe([(0.03, 0), (0.05, 0.03), (0.03, 0.065), (0, 0.075)], x, -0.16, z + 0.24 + L, "brass", 10)
        for q in (z + 0.06, z + 0.18 + L):
            b.box(x, -0.07, q - 0.015, 0.03, 0.16, 0.03, "steel"); fine.box(x, 0.004, q - 0.05, 0.09, 0.014, 0.10, "steel", 0.004)
    if lit:
        throw(x, -0.30, z + 0.4, "warm", 9, 0.12, 0.6)


def barber_pole(z=1.5, lit=True):
    _pole(0, z, lit)


def clock_sign(z=3.4, d=0.8, out=0.9, time=(11, 8), lit=True):
    """A double-faced street clock on a bracket."""
    cy, r = -out + d / 2, d / 2
    with bags("Clock") as (b, fine):
        with b.at(0, cy, z + r, 90), fine.at(0, cy, z + r, 90):
            n = 28
            o = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
            b.plate(o, -0.10, 0.10, "black", back=True, side="black")
            for s in (0, 180):
                with b.at(0, 0, 0, s), fine.at(0, 0, 0, s):
                    q = BOOK["lit"]["clock.lit"]; k = 0.90
                    b.add("lit" if lit else "off", [(x * k, -0.104, y * k) for x, y in o], [tuple(range(n))], [(q[0] + (q[2] - q[0]) * (0.5 + 0.49 * x / r), q[1] + (q[3] - q[1]) * (0.5 + 0.49 * y / r)) for x, y in o])
                    b.tube([(x * 0.95, -0.105, y * 0.95) for x, y in o], 0.022 * d / 0.8, "brass", 5, closed=True)
                    for a, l, t in ((math.pi / 6 * (time[0] % 12 + time[1] / 60), 0.50, 0.035), (math.pi / 30 * time[1], 0.74, 0.022)):
                        with b.at(0, 0, 0, 0, 0, math.degrees(a)):
                            b.box(0, -0.112, -0.12 * r, t * d, 0.006, (l + 0.12) * r, "black")
                    b.lathe([(0.03, 0), (0.03, 0.01), (0, 0.012)], 0, -0.12, -0.005, "brass", 8)
        b.box(0, (cy + r) / 2, z + r - 0.03, 0.05, abs(cy + r) + 0.02, 0.06, "black"); b.tube([(0, 0, z + r - 0.4), (0, -0.18, z + r - 0.34), (0, cy + r + 0.05, z + r - 0.05)], 0.016, "black", 5)
        fine.box(0, -0.008, z + r - 0.46, 0.12, 0.016, 0.56, "black", 0.005); b.lathe([(0.10, 0), (0.09, 0.05), (0.03, 0.07), (0.02, 0.14), (0, 0.16)], 0, cy, z + d - 0.01, "black", 10)
    if lit:
        for s in (-1, 1):
            ball(s * 0.4, cy, z + r, "warm", 16 * d, 0.3)


def painted_wall_ad(which="soap", w=4.6, z=5.0):
    b = Bag(); b.pic("ghost." + which, 0, -0.006, z, w); b.done("Wall advert")


def menu_board(which="chalk0", w=0.6, z=1.1, stand=False):
    h = w / WHERE[which][1][4]
    with bags("Menu board") as (b, fine):
        for s in ((0, 180) if stand else (0,)):
            with b.at(0, -0.02 if not stand else (-0.02 if s == 0 else 0.02), 0.16 if stand else z, s, 13 if stand else 0), fine.at(0, -0.02 if not stand else (-0.02 if s == 0 else 0.02), 0.16 if stand else z, s, 13 if stand else 0):
                if stand:
                    with b.at(0, -h * 0.225 - 0.03, 0):
                        b.box(0, 0.012, 0, w, 0.02, h, "timber"); b.pic(which, 0, 0, 0.0, w, h); _frame(b, 0, -0.02, w + 0.05, h + 0.04, 0.0, 0.035, 0.03, "timber")
                        for x in (-1, 1):
                            b.box(x * (w / 2 + 0.005), 0.01, -0.17, 0.035, 0.03, 0.18, "timber")
                else:
                    b.box(0, 0.008, 0, w, 0.02, h, "timber"); b.pic(which, 0, -0.004, 0, w, h); _frame(b, 0, -0.02, w + 0.06, h + 0.04, -0.006, 0.04, 0.03, "timber")


def for_lease(w=1.2, z=1.6):
    with bags("For lease") as (b, fine):
        h = w / WHERE["lease"][1][4]
        b.box(0, -0.012, z, w, 0.018, h, "chip:white", skip="b"); b.pic("lease", 0, -0.022, z, w, h)
        for x in (-0.45, 0.45):
            for q in (0.06, 0.94):
                fine.lathe([(0.010, 0), (0, 0.006)], x * w, -0.026, z + h * q, "steel", 6)


def parking_sign(which="parking", post=True):
    with bags("Kerb sign") as (b, fine):
        z, w = (2.05, 0.32) if post else (1.8, 0.32)
        h = w / WHERE["sign." + which][1][4]
        if post:
            b.rod((0, 0, 0), (0, 0, z + h + 0.06), 0.024, "steel", 7); fine.lathe([(0.06, 0), (0.05, 0.02), (0.026, 0.03)], 0, 0, 0, "steel", 9)
        y = -0.03 if post else -0.006
        b.box(0, y, z, w, 0.004, h, "steel", skip="f"); b.pic("sign." + which, 0, y - 0.0025, z, w, h)
        for q in (0.08, 0.92):
            fine.lathe([(0.011, 0), (0, 0.007)], 0, y - 0.004, z + h * q, "steel", 6)


def lot_sign(w=2.4, z=3.0, lit=True):
    with bags("Lot sign") as (b, fine):
        h = w / WHERE["sign.lot"][1][4]
        b.box(0, -0.03, z, w, 0.06, h, "steel", skip="f"); b.pic("sign.lot", 0, -0.061, z, w, h); _frame(b, 0, z, w, h, -0.066, 0.03, 0.02, "steel")
        for x in (-w * 0.28, w * 0.28):
            gooseneck_(b, fine, x, z + h + 0.05, lit, 0.6)
    if lit:
        throw(0, -0.6, z + h - 0.02, "warm", 60, w * 0.8, 0.1, (0, 0, z))


def theatre_poster(name="poster.pier", w=0.8, z=0.9, lit=True):
    """A glazed case with one sheet in it and a strip lamp in its hood."""
    name = name if name.startswith("poster.") else "poster." + name
    h = w * 1.5
    with bags("Poster case") as (b, fine):
        b.box(0, -0.03, z - 0.07, w + 0.14, 0.06, h + 0.16, "black", skip="b"); b.pic(name, 0, -0.062, z, w, h)
        _frame(b, 0, z - 0.07, w + 0.14, h + 0.16, -0.075, 0.055, 0.05, "brass", 0.008)
        b.pane(0, -0.085, z - 0.01, w + 0.04, h + 0.02)
        if lit:
            b.box(0, -0.10, z + h + 0.07, w + 0.14, 0.14, 0.05, "brass"); b.box(0, -0.125, z + h + 0.056, w * 0.8, 0.03, 0.016, "glow:white", skip="u")
        for s in (-1, 1):
            fine.lathe([(0.008, 0), (0, 0.006)], s * (w / 2 + 0.04), -0.102, z + h / 2, "brass", 6)
    if lit:
        throw(0, -0.85, z + h * 0.8, "warm", 9, w * 0.8, 0.15, (0, 0, z + h * 0.35))


def flyposter_patch(w=2.4, h=1.8, z=0.4, seed=0):
    """Years of posters pasted over one another, some torn away. Flat on the wall."""
    r = random.Random(f"fly {seed}")
    all_ = [k for k in WHERE if k.startswith("poster.")]
    b = Bag(r)
    k = 0
    cols, last = max(1, int(w / 0.52)), None
    for layer in range(2):
        for i in range(cols):
            for j in range(max(1, int(h / 0.78))):
                if layer and r.random() < 0.45:
                    continue
                q = 0.54 * r.uniform(0.92, 1.06)
                n = r.choice([p for p in all_ if p != last]) if r.random() < 0.66 or not layer else f"torn{r.randrange(3)}"
                last = n
                x, zz = -w / 2 + (i + 0.5) * w / cols + r.uniform(-0.07, 0.07), z + j * h / max(1, int(h / 0.78)) + r.uniform(-0.05, 0.07)
                with b.at(x, -0.003 - 0.0016 * k, zz, 0, 0, r.gauss(0, 2.2)):
                    if n.startswith("torn"):
                        b.pic(n, 0, 0, 0, q)
                    else:                                                                      # a corner has let go
                        hh = q * 1.5; u0, v0, u1, v1 = WHERE[n][1][:4]; c = r.uniform(0.05, 0.14); s = r.choice((-1, 1))
                        p = [(-q / 2, 0, 0), (q / 2, 0, 0), (q / 2, 0, hh - c), (q / 2 - c, 0, hh), (-q / 2, 0, hh)]
                        uv = [(0, 0), (1, 0), (1, 1 - c / hh), (1 - c / q, 1), (0, 1)]
                        p.append((q / 2 - c * 0.35, -0.035, hh - c * 0.55)); uv.append((1, 1))
                        b.add("art", p, [(0, 1, 2, 3, 4), (2, 5, 3)], [(u0 + (u1 - u0) * a, v0 + (v1 - v0) * t) for a, t in (uv[:5] + [uv[2], uv[5], uv[3]])])
                k += 1
    b.done("Flyposters")


def poster_board(names=None, w=2.2, h=1.5, z=0.9, seed=0):
    r = random.Random(f"board {seed}")
    names = names or r.sample([k for k in WHERE if k.startswith("poster.")], max(1, int(w / 0.72)))
    with bags("Poster board") as (b, fine):
        b.box(0, -0.02, z, w, 0.04, h, "timber", skip="b"); _frame(b, 0, z - 0.04, w + 0.10, h + 0.08, -0.03, 0.06, 0.06, "green", 0.008)
        b.extrude([(-0.09, z + h + 0.035), (-0.10, z + h + 0.05), (0.0, z + h + 0.12)], -w / 2 - 0.08, w / 2 + 0.08, "green")
        q = min(w / len(names) - 0.07, (h - 0.12) / 1.5)
        for i, n in enumerate(names):
            n = n if n.startswith("poster.") else "poster." + n
            with b.at(-w / 2 + (i + 0.5) * w / len(names), -0.043, z + (h - q * 1.5) / 2, 0, 0, r.gauss(0, 0.8)):
                b.pic(n, 0, 0, 0, q)
                for x in (-1, 1):
                    fine.lathe([(0.006, 0), (0, 0.004)], -w / 2 + (i + 0.5) * w / len(names) + x * (q / 2 - 0.02), -0.045, z + (h + q * 1.5) / 2 - 0.03, "chip:red", 5)


def _awning(w, depth=1.25, drop=0.75, z=2.92, cloth="green", state="open", rng=random, y=0.02):
    cloth = cloth if "cloth." + cloth in WHERE else "green"
    r = WHERE["cloth." + cloth][1]
    U = lambda s, t: (r[0] + (r[2] - r[0]) * (0.004 + 0.992 * s), r[1] + (r[3] - r[1]) * (0.01 + 0.98 * t))
    with bags("Awning") as (b, fine):
        if state == "folded":                                                                  # wound on its roller, the valance hanging
            b.rod((-w / 2, y - 0.09, z), (w / 2, y - 0.09, z), 0.055, f"pic:cloth.{cloth}", 9)
            n = round(w / 0.24)
            for i in range(n):
                x0, x1 = -w / 2 + i * w / n, -w / 2 + (i + 1) * w / n
                b.add("art", [(x0, y - 0.146, z - 0.13), (x1, y - 0.146, z - 0.13), (x1, y - 0.143, z + 0.0), (x0, y - 0.143, z + 0.0), ((x0 + x1) / 2, y - 0.147, z - 0.17)], [(0, 4, 1, 2, 3)], [U(i / n, 0.0), U((i + 0.5) / n, 0), U((i + 1) / n, 0), U((i + 1) / n, 0.16), U(i / n, 0.16)])
            for x in (-w / 2 + 0.04, w / 2 - 0.04):
                b.box(x, y - 0.08, z - 0.08, 0.04, 0.18, 0.16, "black"); b.rod((x, y - 0.13, z - 0.05), (x, y - 0.03, z - 0.75), 0.011, "black", 5)
            return
        ribs = max(2, round(w / 1.15)); nx, ny = ribs * 5, 5
        torn = state == "torn"
        hole = {(rng.randrange(1, nx - 1), rng.randrange(0, ny - 1)) for _ in range(3)} if torn else set()
        flap = rng.randrange(0, ribs) if torn else -1
        v, uv = [], []
        for i in range(nx + 1):
            s = i / nx
            belly = math.sin(math.pi * (s * ribs % 1.0)) ** 0.8 if 0 < i < nx else 0
            for j in range(ny + 1):
                t = j / ny
                sag = belly * 0.045 * math.sin(math.pi * min(1, t * 1.05)) + 0.05 * math.sin(math.pi * t)
                p = [-w / 2 + s * w, y - depth * t, z - drop * t - sag]
                if torn and int(s * ribs * 0.999) == flap and t > 0.55:
                    p[1] += (t - 0.55) * 0.55 * belly; p[2] -= (t - 0.55) * 0.42 * belly
                v.append(tuple(p)); uv.append(U(s, 1 - t * 0.84))
        f = [(i * (ny + 1) + j, i * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j) for i in range(nx) for j in range(ny) if (i, j) not in hole]
        b.add("art", v, f, [uv[k] for q in f for k in q], smooth=60)
        for i, j in hole:
            c4 = [i * (ny + 1) + j, i * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j]
            P4, U4 = [Vector(v[k]) for k in c4], [Vector(uv[k]) for k in c4]
            mix = lambda Q, s, t: Q[0] * (1 - s) * (1 - t) + Q[1] * (1 - s) * t + Q[2] * s * t + Q[3] * s * (1 - t)
            rim = [(0, 0), (0, 0.5), (0, 1), (0.5, 1), (1, 1), (1, 0.5), (1, 0), (0.5, 0)]
            inner = [(0.5 + (s - 0.5) * q, 0.5 + (t - 0.5) * q) for (s, t), q in ((e, rng.uniform(0.15, 0.85)) for e in rim)]
            P8 = [tuple(mix(P4, *e)) for e in rim + inner]; U8 = [tuple(mix(U4, *e)) for e in rim + inner]
            g = [(k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k) for k in range(8)]
            b.add("art", P8, g, [U8[k] for q in g for k in q], smooth=60)
        for i in range(nx):                                                                    # valance: scallops, each hanging a little differently
            if torn and int((i + 0.5) / 5) == flap and rng.random() < 0.6:
                continue
            a, c = v[i * (ny + 1) + ny], v[(i + 1) * (ny + 1) + ny]
            k, q = rng.uniform(-0.02, 0.02), rng.uniform(0.14, 0.17)
            m = [(a[0], a[1] - 0.003, a[2]), (a[0], a[1] + k - 0.003, a[2] - q * 0.75), ((a[0] + c[0]) / 2, a[1] + k, (a[2] + c[2]) / 2 - q), (c[0], c[1] + k - 0.003, c[2] - q * 0.75), (c[0], c[1] - 0.003, c[2])]
            s0, s1 = i / nx, (i + 1) / nx
            b.add("art", m, [(0, 1, 2, 3, 4)], [U(s0, 0.15), U(s0, 0.03), U((s0 + s1) / 2, 0.0), U(s1, 0.03), U(s1, 0.15)])
            if rng.random() < 0.8:                                                             # water gathering at the lowest point
                fine.lathe([(0, -0.016), (0.0045, -0.009), (0.0, 0.004)], m[2][0], m[2][1], m[2][2] - 0.004, "dead", 5, 90)
        for s in (-1, 1):                                                                      # side curtains, arms
            x = s * (w / 2 - 0.01)
            p = [(x, y, z), (x, y - depth, z - drop - 0.0), (x, y - depth, z - drop - 0.12), (x, y, z - 0.42)]
            b.add("art", p, [(0, 1, 2, 3)] if s < 0 else [(3, 2, 1, 0)], [U(a, t) for a, t in ((0.02, 0.95), (0.1, 0.2), (0.1, 0.1), (0.02, 0.6))][:: 1 if s < 0 else -1])
        for i in range(ribs + 1):
            x = -w / 2 + 0.02 + i * (w - 0.04) / ribs
            fine.tube([(x, y - depth * t + (0.02 if t else 0), z - drop * t - 0.05 * math.sin(math.pi * t) - 0.022) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)], 0.010, "steel", 5)
            if i in (0, ribs):
                b.rod((x, y + 0.02, z - drop - 0.05), (x, y - depth + 0.02, z - drop - 0.035), 0.011, "steel", 5)
        b.rod((-w / 2, y - depth + 0.012, z - drop - 0.03), (w / 2, y - depth + 0.012, z - drop - 0.03), 0.013, "steel", 6)


def awning(w, depth=1.25, drop=0.75, z=2.92, cloth="green", state="open", seed=0):
    _awning(w, depth, drop, z, cloth, state, random.Random(f"awning {seed} {w:.2f}"))


def gooseneck(x=0.0, z=3.6, lit=True):
    with bags("Gooseneck") as (b, fine):
        gooseneck_(b, fine, x, z, lit)
    if lit:
        light("spot", (x, -0.42, z - 0.10), THROW["warm"], 60, NIGHT, 0.05, aim=(x, -0.2, 0), angle=130, blend=0.8, name="Gooseneck")


def lanterns(n=4, w=3.0, z=2.6, lit=True, y=-0.25):
    """Red paper lanterns on a sagging flex."""
    with bags("Lanterns") as (b, fine):
        p = [(-w / 2 + w * t, y, z + 0.25 - 0.16 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 9)]
        fine.tube([(-w / 2, 0, z + 0.30)] + p + [(w / 2, 0, z + 0.30)], 0.005, "black", 4)
        for i in range(n):
            t = (i + 0.5) / n; x, q = -w / 2 + w * t, z + 0.25 - 0.16 * math.sin(math.pi * t) - 0.34
            k = WHERE["lantern"][1]; prof = [(0.05, 0), (0.105, 0.05), (0.13, 0.13), (0.105, 0.21), (0.05, 0.26)]
            m = 12; v = [(x + a * math.cos(c), y + a * math.sin(c), q + h) for a, h in prof for c in np.linspace(0, 6.2832, m, endpoint=False)]
            f = [(j * m + c, j * m + (c + 1) % m, (j + 1) * m + (c + 1) % m, (j + 1) * m + c) for j in range(4) for c in range(m)]
            b.add("lit" if lit else "off", v, f, [(k[0] + (k[2] - k[0]) * (0.1 + 0.8 * ((c % m) / m)), k[1] + (k[3] - k[1]) * (0.02 + 0.96 * (c // m) / 4)) for g in f for c in g], smooth=80)
            for h in (-0.012, 0.255):
                b.lathe([(0.052, 0), (0.052, 0.018), (0, 0.018)] if h > 0 else [(0, 0), (0.052, 0.0), (0.052, 0.016)], x, y, q + h, "black", 9)
            fine.tube([(x, y, q + 0.27), (x, y, q + 0.34)], 0.004, "black", 3); fine.rod((x, y, q - 0.01), (x, y, q - 0.13), 0.009, "chip:red", 5)
    if lit:
        throw(0, y - 0.15, z, "red", 11 * n, w * 0.8, 0.2)


# ---------------------------------------------------------------- the six rooms you can see into
def _shell(b, w, deep, wall, floor, low=None, lowh=1.0, top="chip:cream", floor_tile=2.0):
    """Floor, walls and ceiling behind the glass: always drawn, so the room still glows from the end of the street."""
    X, y0, H = w / 2 - 0.03, 0.31, 2.90
    nx, ny = max(1, round(w / floor_tile)), max(1, round((deep - y0) / floor_tile))
    for i in range(nx):
        for j in range(ny):
            x0, x1, a, c = -X + 2 * X * i / nx, -X + 2 * X * (i + 1) / nx, y0 + (deep - y0) * j / ny, y0 + (deep - y0) * (j + 1) / ny
            b.quad([(x0, a, 0.02), (x1, a, 0.02), (x1, c, 0.02), (x0, c, 0.02)], "pic:" + floor)
    b.quad([(-X, deep, H), (X, deep, H), (X, y0, H), (-X, y0, H)], top)
    for z0, z1, f in (((0, lowh, low), (lowh, H, wall)) if low else ((0, H, wall),)):
        b.quad([(-X, deep, z0), (X, deep, z0), (X, deep, z1), (-X, deep, z1)], f)
        b.quad([(-X, y0, z0), (-X, deep, z0), (-X, deep, z1), (-X, y0, z1)], f); b.quad([(X, deep, z0), (X, y0, z0), (X, y0, z1), (X, deep, z1)], f)
    if low:
        for q in ((0, deep - 0.012, 2 * X, 0.024), (-X + 0.012, (y0 + deep) / 2, 0.024, deep - y0), (X - 0.012, (y0 + deep) / 2, 0.024, deep - y0)):
            b.box(q[0], q[1], lowh - 0.03, q[2], q[3], 0.05, "chip:walnut", skip="d")
    return X


def r_stool(b, x, y, h=0.74, seat="chip:red", r=random):
    b.lathe([(0.17, 0.02), (0.16, 0.035), (0.03, 0.06), (0.026, h - 0.08), (0.06, h - 0.07)], x, y, 0, "steel", 9)
    b.lathe([(0.165, h - 0.07), (0.172, h - 0.055), (0.172, h - 0.02)], x, y, 0, "steel", 12); b.lathe([(0.168, h - 0.02), (0.165, h + 0.012), (0.13, h + 0.03), (0, h + 0.034)], x, y, 0, seat, 12, 60)
    b.tube([(x + 0.115 * math.cos(a), y + 0.115 * math.sin(a), h * 0.35) for a in np.linspace(0, 6.2832, 10, endpoint=False)], 0.008, "steel", 4, closed=True)


def r_pendant(b, fine, x, y, z=1.95, shade="chip:oxblood", tone="glow:white", top=2.9, r=0.15):
    fine.rod((x, y, z + 0.16), (x, y, top), 0.004, "black", 3)
    b.lathe([(r, 0), (r * 0.93, 0.05), (r * 0.45, 0.12), (0.03, 0.15), (0.02, 0.19), (0, 0.19)], x, y, z, shade, 12); b.lathe([(0, 0.02), (r * 0.88, 0.02)], x, y, z, tone, 12)


def r_table(b, x, y, w=0.7, d=0.7, h=0.74, top="chip:cream"):
    b.box(x, y, h - 0.035, w, d, 0.035, top, 0.006); b.box(x, y, h - 0.03, w + 0.012, d + 0.012, 0.022, "steel", skip="ud"); b.rod((x, y, 0.03), (x, y, h - 0.03), 0.032, "steel", 7); b.lathe([(0.22, 0.02), (0.20, 0.04), (0.04, 0.06)], x, y, 0, "black", 10)


def r_bench(b, x, y, w=1.0, face=1, seat="chip:oxblood"):
    """A diner bench, sitter looking along +x (face 1) or -x."""
    b.box(x, y, 0.02, 0.44, w, 0.32, "chip:walnut"); b.box(x + face * 0.01, y, 0.34, 0.48, w - 0.02, 0.11, seat, 0.035); b.box(x - face * 0.20, y, 0.40, 0.12, w - 0.02, 0.62, seat, 0.04); b.box(x - face * 0.20, y, 1.02, 0.13, w, 0.025, "steel", 0.006)
    for k in (-0.25, 0, 0.25):
        b.box(x - face * 0.137, y + k * w, 0.50, 0.012, 0.012, 0.46, "chip:walnut")


def r_cups(b, x, y, z, n, step=0.10, r=random, c="chip:white"):
    for i in range(n):
        if r.random() < 0.88:
            b.lathe([(0.022, 0), (0.036, 0.03), (0.038, 0.075), (0.034, 0.075), (0.03, 0.02)], x + (i - (n - 1) / 2) * step, y, z, c, 8)


def r_cloth(b, x, y, z, r=random, w=0.20, h=0.09, up=None, c=None):
    """A crumpled bit of washing: a heap with folds in it. up: "y" when it is pressed against a round door."""
    n, a0, k = 6, r.uniform(0, 6.28), r.uniform(9, 15)
    v = []
    for i in range(n + 1):
        for j in range(n + 1):
            u, t = i / n * 2 - 1, j / n * 2 - 1; q = max(0.0, 1 - (u * u + t * t) * 0.62)
            m = h * q ** 0.6 * (0.62 + 0.38 * math.sin(k * (u * math.cos(a0) + t * math.sin(a0)) + 2.2 * u * t)) + r.uniform(0, 0.008)
            e = 1 + 0.12 * math.sin(5 * math.atan2(t, u) + a0) if u or t else 1
            v.append((x + u * w / 2 * e, y - m, z + t * w / 2 * e) if up == "y" else (x + u * w / 2 * e, y + t * w / 2 * e, z + m))
    b.add(c or r.choice(CLOTH + ("chip:white", "chip:pink", "chip:yellow", "chip:sky", "chip:red")), v, [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(n) for j in range(n)], smooth=75)


def r_chair(b, x, y, yaw, c="chip:orange"):
    """A moulded plastic chair on steel legs, sitter looking along -Y before turning."""
    with b.at(x, y, 0, yaw):
        pr = [(-0.21, 0.435), (-0.19, 0.455), (0.0, 0.44), (0.13, 0.44), (0.19, 0.50), (0.23, 0.66), (0.25, 0.82)]
        v = [(sx * 0.21 * (1.0 if i < 5 else 0.92), yy + (0.02 * (sx * sx) * -1 if i > 3 else 0), zz + 0.018 * sx * sx) for i, (yy, zz) in enumerate(pr) for sx in (-1, -0.5, 0, 0.5, 1)]
        f = [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(6) for j in range(4)]
        b.add(c, v, f, smooth=70); b.add(c, v, [q[::-1] for q in f], smooth=70)
        for s in (-1, 1):
            b.tube([(s * 0.19, -0.19, 0.01), (s * 0.17, -0.15, 0.43), (s * 0.17, 0.12, 0.43), (s * 0.19, 0.20, 0.01)], 0.010, "steel", 5)


def r_case(b, x, y, w, h, rows, pics, r, d=0.26, z=0.0, finish="timber", span=1.15):
    """Shelves full of something from the sheet. The picture stands a hand behind the shelf edge."""
    b.box(x, y - 0.01, z, w, 0.02, h, "chip:walnut", skip="b")
    for s in (-1, 1):
        b.box(x + s * (w / 2 - 0.015), y - d / 2, z, 0.03, d, h, finish)
    p = (h - 0.12) / rows
    for i in range(rows + 1):
        b.box(x, y - d / 2, z + 0.08 + i * p, w - 0.06, d, 0.025, finish)
    b.box(x, y - d + 0.02, z, w - 0.06, 0.02, 0.08, finish, skip="b")
    n = max(1, round((w - 0.06) / span)); q = (w - 0.06) / n
    for i in range(rows):
        for j in range(n):
            t, hh = r.choice(pics), min(p - 0.03, 0.30)
            u = r.uniform(0, 0.4) if t.startswith("books") else 0
            b.pic(t, x - w / 2 + 0.03 + (j + 0.5) * q, y - d + 0.045 + r.uniform(0, 0.03), z + 0.105 + i * p, q, hh, crop=(u, 0, u + 0.6, 1) if t.startswith("books") else (0, 0, 1, 1))


def _light(lights, w, deep, tone, k, front=1.0):
    lights.append((tone, 0, (0.4 + deep) / 2, 2.84, 26 * k * w, w * 0.7, deep * 0.4, (0, (0.4 + deep) / 2, 0)))
    lights.append((tone, 0, 0.50, 2.80, 34 * k * w * front, w * 0.7, 0.2, (0, -1.0, 0)))


def room_diner(b, w, deep, S, r, dx, lights, K_):
    X = _shell(b, w, deep, "chip:cream", "floor.black", "chip:teal", 1.0)
    side = -1 if dx > 0 else 1
    f = Bag(r)
    # counter across the back, with the cook's side behind it
    cy, cw, cx = deep - 1.25, w - 1.1, side * 0.45
    b.box(cx, cy, 0.02, cw, 0.46, 0.98, "chip:oxblood", skip="d"); b.box(cx, cy - 0.03, 1.0, cw + 0.08, 0.62, 0.045, "chip:cream"); b.box(cx, cy - 0.03, 1.005, cw + 0.10, 0.64, 0.03, "steel", skip="ud")
    n = int(cw / 0.11)
    for i in range(n):
        f.box(cx - cw / 2 + (i + 0.5) * cw / n, cy - 0.236, 0.14, 0.05, 0.014, 0.80, "steel", skip="bud")
    f.box(cx, cy - 0.25, 0.02, cw, 0.03, 0.12, "black"); f.rod((cx - cw / 2, cy - 0.36, 0.20), (cx + cw / 2, cy - 0.36, 0.20), 0.02, "steel", 7)
    k = max(3, int(cw / 0.62))
    for i in range(k):
        r_stool(f, cx - cw / 2 + (i + 0.5) * cw / k, cy - 0.66, 0.74, "chip:red", r)
        x = cx - cw / 2 + (i + 0.5) * cw / k
        if r.random() < 0.7:
            f.lathe([(0.05, 0), (0.075, 0.008), (0.078, 0.014), (0, 0.010)], x, cy - 0.16, 1.045, "chip:white", 10); r_cups(f, x, cy - 0.16, 1.055, 1, r=r)
        if i % 2:
            f.box(x + 0.28, cy - 0.05, 1.045, 0.10, 0.08, 0.12, "steel", 0.008); f.lathe([(0.026, 0), (0.028, 0.10), (0.010, 0.15), (0.008, 0.18), (0, 0.18)], x + 0.38, cy - 0.04, 1.045, "chip:red", 8); f.lathe([(0.022, 0), (0.02, 0.07), (0.012, 0.09), (0, 0.095)], x + 0.44, cy - 0.06, 1.045, "chip:white", 8)
    f.lathe([(0.16, 0), (0.05, 0.02), (0.02, 0.05), (0.02, 0.10), (0.17, 0.12), (0.17, 0.13), (0, 0.13)], cx - cw * 0.3, cy, 1.045, "chip:silver", 14); i_cake(f, cx - cw * 0.3 + 0.42, cy, 1.045, r)
    # back wall: menu, pass, shelves of cups, urns
    b.pic("menu.diner", side * 0.2, deep - 0.05, 2.16, min(3.2, w * 0.62)); b.box(side * 0.2, deep - 0.02, 2.13, min(3.2, w * 0.62) + 0.06, 0.05, min(3.2, w * 0.62) * 0.1786 + 0.06, "steel")
    b.box(cx, deep - 0.28, 0.02, cw, 0.52, 0.90, "steel", skip="db"); b.box(-side * w * 0.12, deep - 0.012, 1.18, 1.3, 0.02, 0.70, "glow:white", skip="b")
    _frame(f, -side * w * 0.12, 1.15, 1.36, 0.76, deep - 0.04, 0.05, 0.06, "steel"); f.box(-side * w * 0.12, deep - 0.16, 1.15, 1.36, 0.28, 0.03, "steel")
    for i in range(5):                                          # checks waiting on the rail, plates waiting under it
        f.pic("tickets", -side * w * 0.12 - 0.5 + i * 0.22, deep - 0.075, 1.70, 0.06, 0.12, crop=(0.02, 0.55, 0.30, 0.95))
    for i in range(3):
        f.lathe([(0.10, 0), (0.12, 0.02), (0, 0.012)], -side * w * 0.12 - 0.35 + i * 0.35, deep - 0.18, 1.18, "chip:white", 12)
    for x in (cx + cw * 0.36, cx + cw * 0.36 - 0.42):
        f.lathe([(0.15, 0), (0.15, 0.40), (0.13, 0.46), (0.03, 0.50), (0.02, 0.54), (0, 0.55)], x, deep - 0.28, 0.92, "steel", 14); f.box(x, deep - 0.45, 1.0, 0.03, 0.06, 0.05, "black"); f.box(x, deep - 0.434, 1.08, 0.02, 0.006, 0.20, "glow:amber", skip="b")
    f.box(cx + cw * 0.30, deep - 0.12, 1.62, 1.0, 0.2, 0.025, "steel"); r_cups(f, cx + cw * 0.30, deep - 0.12, 1.645, 9, r=r)
    b.pic("clock", -side * (w * 0.40), deep - 0.03, 2.16, 0.40)
    # booth by the window on the side away from the door
    if w > 4.2:
        x = side * (X - 0.95)
        for s in (-1, 1):
            r_bench(f, x + s * 0.60, 0.98, 1.05, -s)
        r_table(f, x, 0.98, 0.60, 0.95); f.box(x, 1.36, 0.74, 0.10, 0.08, 0.12, "steel", 0.008); r_cups(f, x + 0.1, 0.9, 0.74, 2, 0.24, r); f.pic("menu.card", x - 0.12, 1.30, 0.745, 0.14)
    for s in (-1, 1):
        with b.at(s * (X - 0.012), deep * 0.5, 1.42, -90 * s), f.at(s * (X - 0.012), deep * 0.5, 1.42, -90 * s):
            for q, n in ((-0.36, "poster.pier"), (0.30, "poster.brass")) if s > 0 else ((0.0, "poster.freight"),):
                b.pic(n, q, -0.010, 0, 0.46); _frame(f, q, -0.02, 0.50, 0.73, -0.012, 0.028, 0.022, "steel")
    for i in range(k // 2 + 1):
        r_pendant(b, f, cx - cw / 2 + (i + 0.5) * cw / (k // 2 + 1), cy - 0.05, 1.98, "chip:red")
    for x in (-w * 0.22, w * 0.22):
        b.box(x, 1.4, 2.84, 1.2, 0.16, 0.05, "glow:white", skip="u"); f.box(x, 1.4, 2.88, 1.26, 0.22, 0.02, "steel")
    jx = side * (X - 0.10)
    with near(35):
        f.done("Diner")
    _light(lights, w, deep, "warm", 1.0)


def room_bar(b, w, deep, S, r, dx, lights, K_):
    X = _shell(b, w, deep, "chip:oxblood", "floor.boards", "chip:walnut", 1.25, "chip:brown")
    side = -1 if dx > 0 else 1
    f = Bag(r)
    cy, cw, cx = deep - 1.15, w - 1.2, side * 0.5
    b.box(cx, cy, 0.02, cw, 0.48, 1.04, "timber", skip="d"); b.box(cx, cy - 0.05, 1.06, cw + 0.10, 0.66, 0.05, "timber")
    k = max(3, round(cw / 0.6))
    for i in range(k):
        _frame(f, cx - cw / 2 + (i + 0.5) * cw / k, 0.22, cw / k - 0.10, 0.74, cy - 0.248, 0.03, 0.02, "timber", 0.007)
        r_stool(f, cx - cw / 2 + (i + 0.5) * cw / k, cy - 0.70, 0.76, "chip:leather", r)
    f.rod((cx - cw / 2, cy - 0.40, 0.22), (cx + cw / 2, cy - 0.40, 0.22), 0.022, "brass", 8); f.rod((cx - cw / 2, cy - 0.36, 1.02), (cx + cw / 2, cy - 0.36, 1.02), 0.016, "brass", 6)
    for i in range(k + 1):
        x = cx - cw / 2 + i * cw / k; f.rod((x, cy - 0.24, 0.22), (x, cy - 0.40, 0.22), 0.012, "brass", 5)
    for i in range(3):                                          # taps
        x = cx + (i - 1) * 0.16; f.rod((x, cy + 0.02, 1.11), (x, cy + 0.02, 1.36), 0.018, "brass", 7); f.rod((x, cy + 0.02, 1.33), (x, cy - 0.08, 1.30), 0.010, "brass", 5); f.lathe([(0.012, 0), (0.026, 0.05), (0.022, 0.16), (0, 0.18)], x, cy + 0.02, 1.36, ("chip:red", "chip:cream", "chip:green")[i], 8)
    for i in range(9):
        x = cx + r.uniform(-0.48, 0.48) * cw; g = r.random()
        if g < 0.5:
            f.lathe([(0.028, 0), (0.035, 0.12), (0.032, 0.12), (0.026, 0.01)], x, cy - 0.2, 1.11, "dead", 8); f.lathe([(0.026, 0.008), (0.031, 0.085), (0, 0.085)], x, cy - 0.2, 1.11, "chip:mustard", 8)
        else:
            i_bottle(f, x, cy + 0.08, 1.11, r, h=0.26)
    # back bar
    bw = cw * 0.86; bh = bw * 0.278
    b.pic("backbar", cx, deep - 0.10, 1.12, bw, min(bh, 1.05)); bh = min(bh, 1.05)
    b.box(cx, deep - 0.22, 0.02, cw, 0.42, 1.0, "timber", skip="db"); b.box(cx, deep - 0.10, 1.12 + bh, bw + 0.24, 0.20, 0.12, "timber")
    for s in (-1, 1):
        b.box(cx + s * (bw / 2 + 0.06), deep - 0.10, 1.02, 0.12, 0.20, bh + 0.12, "timber"); f.lathe([(0.03, 0), (0.05, 0.05), (0.03, 0.10), (0.028, bh - 0.1), (0.05, bh - 0.04), (0.05, bh)], cx + s * (bw / 2 + 0.06), deep - 0.22, 1.10, "timber", 9)
    f.extrude([(deep - 0.20, 1.24 + bh), (deep - 0.26, 1.27 + bh), (deep - 0.28, 1.33 + bh), (deep, 1.36 + bh)], cx - bw / 2 - 0.16, cx + bw / 2 + 0.16, "timber")
    for i in range(int(bw / 0.12)):
        i_bottle(f, cx - bw / 2 + 0.08 + i * 0.12, deep - 0.20, 1.045, r, h=r.uniform(0.22, 0.30)) if r.random() < 0.75 else None
    neon(b, f, "anchor", cx + cw * 0.42, deep - 0.06, 2.10, 0.50)
    b.pic("jukebox", -side * (X - 0.45), deep - 0.42, 0.10, 0.82, 1.22); b.box(-side * (X - 0.45), deep - 0.20, 0.02, 0.86, 0.40, 1.30, "chip:walnut", skip="b")
    for i, p in enumerate(("poster.brass", "poster.jazz")):
        with b.at(side * (X - 0.012), 1.2 + i * 0.75, 1.45, -90 * side), f.at(side * (X - 0.012), 1.2 + i * 0.75, 1.45, -90 * side):
            b.pic(p, 0, -0.012, 0, 0.42); _frame(f, 0, -0.02, 0.46, 0.67, -0.012, 0.03, 0.02, "chip:gold")
    if w > 4.4:
        x = side * (X - 0.75); r_table(f, x, 0.95, 0.62, 0.62, 0.72, "timber"); r_stool(f, x - 0.55, 0.92, 0.46, "chip:bottle", r); r_stool(f, x + 0.45, 1.25, 0.46, "chip:bottle", r)
        f.lathe([(0.03, 0), (0.04, 0.02), (0.035, 0.07)], x, 0.95, 0.72, "chip:red", 8); f.lathe([(0.0, 0.02), (0.012, 0.05), (0.0, 0.075)], x, 0.95, 0.72, "neon.amber", 6)
    n = max(2, round(cw / 1.0))
    for i in range(n):
        r_pendant(b, f, cx - cw / 2 + (i + 0.5) * cw / n, cy - 0.1, 1.86, "chip:bottle", "glow:amber")
    with near(35):
        f.done("Bar")
    _light(lights, w, deep, "amber", 0.8)


def room_laundrette(b, w, deep, S, r, dx, lights, K_):
    X = _shell(b, w, deep, "chip:mint", "floor.green", "chip:white", 1.2)
    f = Bag(r)
    n = int((w - 0.3) / 0.70); y = deep - 0.36
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.70
        b.box(x, y, 0.06, 0.67, 0.70, 0.94, "chip:white", skip="bd"); b.box(x, y + 0.05, 1.06, 0.67, 0.60, 0.98, "chip:silver", skip="b")
        f.box(x, y - 0.352, 0.80, 0.62, 0.012, 0.17, "chip:steel", 0.004); f.box(x + 0.20, y - 0.364, 0.84, 0.12, 0.02, 0.07, "steel", 0.004)
        for k in range(3):
            f.lathe([(0.018, 0), (0.014, 0.012), (0, 0.012)], x - 0.24 + k * 0.10, y - 0.36, 0.88, "chip:navy", 8)
        for z, q, yy in ((0.44, 0.215, y - 0.352), (1.52, 0.235, y - 0.252)):            # round doors, a ring and dark glass, washing behind
            f.tube([(x + q * math.cos(a), yy - 0.012, z + q * math.sin(a)) for a in np.linspace(0, 6.2832, 18, endpoint=False)], 0.026, "steel", 6, closed=True)
            o = [(x + q * 0.96 * math.cos(a), z + q * 0.96 * math.sin(a)) for a in np.linspace(0, 6.2832, 18, endpoint=False)]
            going = r.random() < 0.25
            b.add("chip:charcoal" if not going else "chip:sky", [(p, yy - 0.004, t) for p, t in o], [tuple(range(18))])
            if going or r.random() < 0.4:
                for k in range(3):
                    r_cloth(f, x + (k - 1) * 0.075, yy - 0.002, z - r.uniform(0.05, 0.11), r, 0.16, 0.012, "y")
            f.box(x + q + 0.01, yy - 0.04, z - 0.03, 0.03, 0.03, 0.06, "steel", 0.006)
        f.box(x, y - 0.255, 1.86, 0.60, 0.012, 0.10, "chip:navy", 0.004); f.box(x + 0.2, y - 0.266, 1.885, 0.10, 0.012, 0.05, "glow:red" if r.random() < 0.3 else "chip:black", skip="b")
    b.pic("panel.wash", 0, deep - 0.12, 2.14, min(w - 0.6, 3.6), 0.42); b.box(0, deep - 0.06, 2.10, min(w - 0.6, 3.6) + 0.06, 0.11, 0.50, "steel", skip="b")
    # bench down the middle, baskets, soap machine
    by = 1.45
    for k in range(4):
        f.box(0, by - 0.15 + k * 0.10, 0.44, w * 0.5, 0.08, 0.03, "timber", 0.005)
    for s in (-1, 1):
        f.box(s * w * 0.2, by, 0.02, 0.05, 0.36, 0.42, "steel")
    for i in range(2):
        x, yy = (-1) ** i * w * 0.30 + r.uniform(-0.1, 0.1), 0.95 + 0.3 * i
        for z, q in ((0.03, 0.21), (0.10, 0.225), (0.17, 0.235), (0.24, 0.25), (0.30, 0.26)):
            f.tube([(x + 1.25 * q * math.cos(a), yy + 0.85 * q * math.sin(a), z) for a in np.linspace(0, 6.2832, 14, endpoint=False)], 0.010, "chip:sky" if i else "chip:red", 4, closed=True)
        for k in range(16):
            a = k * 6.2832 / 16; f.rod((x + 0.262 * math.cos(a), yy + 0.18 * math.sin(a), 0.02), (x + 0.325 * math.cos(a), yy + 0.22 * math.sin(a), 0.30), 0.006, "chip:sky" if i else "chip:red", 3)
        for k in range(4):
            r_cloth(f, x + (k % 2 - 0.5) * 0.17, yy + (k // 2 - 0.5) * 0.12, 0.20 + 0.03 * k, r, 0.25, 0.11)
    sx = X * (1 if dx < 0 else -1)
    for i in range(3 if deep > 2.8 else 2):                     # chairs down the other wall, one pulled out by somebody
        r_chair(f, -sx * (1 - 0.34 / X) - (0.10 if i == 1 else 0) * (1 if sx < 0 else -1), 1.32 + i * 0.56, 90 if sx < 0 else -90, "chip:orange" if i != 1 else "chip:cream")
    with b.at(-sx + math.copysign(0.012, sx), 1.75, 1.35, 90 * (1 if sx > 0 else -1)):
        b.pic("poster.draught", -0.32, 0, 0, 0.42); b.pic("hours1", 0.28, 0, 0.22, 0.24)
    with b.at(sx - math.copysign(0.20, sx), 1.7, 0.0, -90 if sx > 0 else 90), f.at(sx - math.copysign(0.20, sx), 1.7, 0.0, -90 if sx > 0 else 90):
        b.box(0, 0, 0.02, 0.75, 0.38, 1.75, "chip:red", skip="bd"); b.pic("fridge", -0.06, -0.196, 0.55, 0.50, 1.10); f.box(0.29, -0.20, 0.95, 0.09, 0.02, 0.40, "chip:black"); f.box(0, -0.20, 0.25, 0.55, 0.02, 0.16, "chip:black")
        b.pic("poster.lost", 0.95, 0.17, 1.35, 0.36); b.pic("note1", -0.75, 0.17, 1.55, 0.36)
    for x in (-w * 0.24, w * 0.24):
        for yy in (1.0, 2.1):
            b.tube([(x - 0.58, yy, 2.80), (x + 0.58, yy, 2.80)], 0.018, "tube", 6); f.box(x, yy, 2.83, 1.26, 0.12, 0.07, "chip:white")
    with near(35):
        f.done("Laundrette")
    _light(lights, w, deep, "cold", 1.0)


def room_noodle(b, w, deep, S, r, dx, lights, K_):
    X = _shell(b, w, deep, "chip:ivory", "floor.red", "tile", 1.15, "chip:brown")
    f = Bag(r)
    side = -1 if dx > 0 else 1
    cy, cw, cx = min(deep - 1.35, 1.95), w - 1.0, side * 0.40
    b.box(cx, cy, 0.02, cw, 0.36, 1.0, "timber", skip="d"); b.box(cx, cy - 0.08, 1.02, cw + 0.06, 0.56, 0.04, "timber"); b.box(cx, cy + 0.20, 1.06, cw, 0.16, 0.20, "chip:oxblood", skip="d")
    k = max(3, round(cw / 0.55))
    for i in range(k):
        x = cx - cw / 2 + (i + 0.5) * cw / k
        r_stool(f, x, cy - 0.58, 0.72, "chip:red", r)
        f.box(x, cy - 0.185, 0.06, cw / k - 0.03, 0.012, 0.90, "chip:tan", 0.003)
        if r.random() < 0.6:
            i_bowl(f, x, cy - 0.18, 1.06, r)
        f.lathe([(0.026, 0), (0.03, 0.10), (0.026, 0.10), (0, 0.02)], x + 0.2, cy + 0.03, 1.06, "chip:walnut", 7)
        for q in range(4):
            f.rod((x + 0.2, cy + 0.03, 1.08), (x + 0.2 + r.uniform(-0.03, 0.03), cy + 0.03 + r.uniform(-0.02, 0.02), 1.27), 0.003, "chip:tan", 3)
        f.lathe([(0.02, 0), (0.024, 0.06), (0.008, 0.10), (0, 0.11)], x + 0.27, cy + 0.04, 1.06, "chip:black", 7)
    mw = min(w - 0.7, 3.4)
    b.pic("menu.noodle", 0, deep - 0.52, 2.06, mw, mw * 0.2143); b.box(0, deep - 0.47, 2.03, mw + 0.06, 0.09, mw * 0.2143 + 0.06, "steel", skip="b")
    b.box(0, deep - 0.34, 0.02, w - 0.5, 0.60, 0.88, "steel", skip="db")
    for i in range(3):                                          # stock pots over a blue flame, a hood above them
        x = (i - 1) * 0.62 - side * 0.3; q = (0.22, 0.19, 0.22)[i]
        f.lathe([(q, 0.04), (q, 0.40), (q + 0.012, 0.41), (q + 0.012, 0.425), (q - 0.01, 0.42), (q - 0.02, 0.36), (0, 0.36)], x, deep - 0.34, 0.90, "steel", 16); f.lathe([(0.09, 0.0), (0.12, 0.035)], x, deep - 0.34, 0.905, "neon.blue", 12)
        for s in (-1, 1):
            f.tube([(x + s * q, deep - 0.38, 1.22), (x + s * (q + 0.05), deep - 0.38, 1.23), (x + s * (q + 0.05), deep - 0.30, 1.23), (x + s * q, deep - 0.30, 1.22)], 0.008, "steel", 4)
        f.rod((x + 0.05, deep - 0.36, 1.25), (x + 0.16, deep - 0.46, 1.52), 0.007, "steel", 4)
    f.box(0, deep - 0.14, 1.62, w - 0.9, 0.24, 0.025, "steel")
    for i in range(int((w - 1.0) / 0.21)):
        for j in range(r.randrange(1, 6)):
            f.lathe([(0.05, 0), (0.088, 0.045), (0.09, 0.05), (0.08, 0.045)], -w / 2 + 0.6 + i * 0.21, deep - 0.14, 1.645 + j * 0.022, ("chip:red", "chip:white", "chip:navy")[i % 3], 9)
    word = {3: "EEL", 4: "SOUP", 5: "BROTH", 6: "NOODLE", 7: "NOODLES"}[max(3, min(7, int(w / 0.75)))]
    for i in range(len(word)):                      # half curtains over the counter
        x = cx - cw / 2 + (i + 0.5) * cw / len(word); q = cw / len(word) - 0.03
        v = [(x - q / 2 + q * a / 4, cy - 0.35 + 0.016 * math.sin(a * 2.2 + i), 2.42 - t * 0.38) for t in (0, 1) for a in range(5)]
        f.add("chip:navy", v, [(a + 5, a + 6, a + 1, a) for a in range(4)], smooth=60)
        type_(f, word[i], "cream", x, cy - 0.375, 2.13, 0.17)
    f.rod((cx - cw / 2, cy - 0.35, 2.43), (cx + cw / 2, cy - 0.35, 2.43), 0.014, "timber", 6)
    lanterns(max(3, round(w / 0.9)), w - 0.5, 2.60, True, 0.62) if w > 2.6 else None
    for i in range(2):
        r_pendant(b, f, cx + (i - 0.5) * cw * 0.5, cy + 0.1, 1.98, "chip:black")
    b.pic("chalk2", -side * (X - 0.45), deep - 0.03, 1.25, 0.46)
    with near(35):
        f.done("Noodle bar")
    _light(lights, w, deep, "warm", 0.9)


def room_records(b, w, deep, S, r, dx, lights, K_):
    X = _shell(b, w, deep, "chip:ivory", "floor.boards", None)
    f = Bag(r)
    side = -1 if dx > 0 else 1
    # a wall of sleeves at the back
    n = int((w - 0.5) / 0.40)
    for i in range(n):
        for j in range(3):
            if r.random() < 0.93:
                k = (i * 5 + j * 7 + r.randrange(2)) % 12; c, q = k % 4, 2 - k // 4; x = (i - (n - 1) / 2) * 0.40
                b.pic("sleeves", x, deep - 0.05, 1.30 + j * 0.42, 0.33, 0.33, crop=(c / 4 + 0.004, q / 3 + 0.005, (c + 1) / 4 - 0.004, (q + 1) / 3 - 0.005))
    for j in range(3):
        f.box(0, deep - 0.05, 1.28 + j * 0.42, w - 0.4, 0.09, 0.02, "timber")
    b.box(0, deep - 0.30, 0.02, w - 0.4, 0.56, 0.90, "timber", skip="db")
    # bins in the middle and under the wall
    def bins(x, y, m, yaw=0.0, legs=True):
        with b.at(x, y, 0, yaw), f.at(x, y, 0, yaw):
            W = m * 0.37
            b.box(0, 0, 0.62, W, 0.62, 0.05, "timber")
            for s in (-1, 1):
                b.box(0, s * 0.31, 0.62, W, 0.018, 0.24, "timber")
            for i in range(m + 1):
                b.box(-W / 2 + i * W / m, 0, 0.64, 0.016, 0.60, 0.22, "timber")
            for s in (-1, 1):
                for t in (-1, 1):
                    f.box(s * (W / 2 - 0.05), t * 0.26, 0.02, 0.05, 0.05, 0.62, "timber")
            f.box(0, 0, 0.22, W - 0.1, 0.5, 0.025, "timber")
            for i in range(m):
                xx = -W / 2 + (i + 0.5) * W / m
                for j in range(6):
                    i_sleeve(f, xx + r.uniform(-0.01, 0.01), -0.22 + j * 0.085, 0.67, r, w=0.315, tilt=9 + j * 2.0)
                f.box(xx, 0.265, 0.67, 0.31, 0.012, 0.30, r.choice(("chip:white", "chip:yellow", "chip:cream")))
    m = max(2, int((w - 1.7) / 0.37 / 1.0))
    bins(side * 0.35, 1.25, min(m, 8)); bins(side * 0.35, deep - 1.28 if deep > 3.2 else deep - 1.15, min(m, 8)) if deep > 2.9 else None
    # counter with the till and two decks
    x = -side * (X - 0.50)
    b.box(x, deep - 1.1, 0.02, 0.70, 1.0, 0.98, "chip:teal", skip="d"); b.box(x, deep - 1.1, 1.0, 0.78, 1.08, 0.04, "timber")
    f.box(x, deep - 1.35, 1.04, 0.44, 0.34, 0.09, "chip:walnut", 0.008); f.lathe([(0.145, 0), (0.145, 0.014), (0, 0.014)], x - 0.05, deep - 1.35, 1.135, "chip:black", 18); f.lathe([(0.05, 0), (0, 0.001)], x - 0.05, deep - 1.35, 1.150, "chip:red", 10)
    f.tube([(x + 0.16, deep - 1.24, 1.13), (x + 0.16, deep - 1.24, 1.19), (x + 0.12, deep - 1.42, 1.17), (x + 0.03, deep - 1.44, 1.155)], 0.006, "steel", 5)
    f.box(x, deep - 0.88, 1.04, 0.36, 0.36, 0.18, "chip:cream", 0.02); f.box(x, deep - 0.84, 1.22, 0.32, 0.18, 0.14, "chip:cream", 0.02)
    for s in (-1, 1):                                           # speakers in the corners
        b.box(s * (X - 0.24), deep - 0.22, 2.28, 0.34, 0.28, 0.50, "chip:walnut")
        for q, z in ((0.11, 2.45), (0.05, 2.65)):
            f.tube([(s * (X - 0.24), deep - 0.36, z), (s * (X - 0.24), deep - 0.372, z)], q, "chip:black", 14, caps=True)
    for i, (p, s) in enumerate((("poster.jazz", 1), ("poster.brass", 1), ("poster.freight", -1))):
        with b.at(s * (X - 0.01), 1.05 + (i % 2) * 0.75, 1.4 + 0.1 * i, -90 * s):
            b.pic(p, 0, -0.006, 0, 0.52)
    for i in range(max(2, round(w / 1.6))):
        r_pendant(b, f, -w / 2 + (i + 0.5) * w / max(2, round(w / 1.6)), 1.3, 2.10, "chip:yellow"); r_pendant(b, f, -w / 2 + (i + 0.5) * w / max(2, round(w / 1.6)), deep - 0.9, 2.10, "chip:yellow")
    with near(35):
        f.done("Records")
    _light(lights, w, deep, "warm", 0.9)


def room_books(b, w, deep, S, r, dx, lights, K_):
    X = _shell(b, w, deep, "chip:bottle", "floor.boards", None, top="chip:ivory")
    f = Bag(r)
    side = -1 if dx > 0 else 1
    P = ["books1", "books2"]
    n = max(1, round((w - 0.1) / 1.2)); q = (w - 0.1) / n
    for i in range(n):
        r_case(b, -w / 2 + 0.05 + (i + 0.5) * q, deep - 0.01, q - 0.02, 2.55, 7, P, r)
    for s in (-1, 1):
        d0 = 1.0 if s == side else 1.25
        L = deep - 0.30 - d0
        with b.at(s * (X - 0.005), d0 + L / 2, 0, -90 * s):
            r_case(b, 0, 0, L, 2.40, 6, P, r)
    f.extrude([(deep - 0.28, 2.55), (deep - 0.33, 2.60), (deep - 0.33, 2.66), (deep, 2.70)], -X, X, "timber")
    # two tables heaped with books
    for x, y, tw, td in ((side * 0.30, deep * 0.52, min(1.7, w * 0.42), 0.72),):
        f.box(x, y, 0.70, tw, td, 0.04, "timber", 0.008)
        for a in (-1, 1):
            for c in (-1, 1):
                f.lathe([(0.03, 0.02), (0.022, 0.2), (0.035, 0.45), (0.03, 0.70)], x + a * (tw / 2 - 0.07), y + c * (td / 2 - 0.07), 0, "timber", 7)
        for i in range(int(tw / 0.24)):
            for j in range(3):
                if r.random() < 0.85:
                    i_book(f, x - tw / 2 + 0.14 + i * 0.24, y - td / 2 + 0.13 + j * 0.23, 0.74, r, r.randrange(1, 6))
    for i in range(3):
        i_book(f, -side * (X - 0.55) + i * 0.24, 0.80 + 0.05 * i, 0.02, r, r.randrange(5, 12))
    # ladder, steps, chair, globe, lamps
    lx = side * w * 0.16
    for s in (-1, 1):
        f.rod((lx + s * 0.19, deep - 0.85, 0.02), (lx + s * 0.16, deep - 0.30, 2.45), 0.018, "timber", 5)
    for i in range(7):
        t = (i + 0.7) / 7.6; f.box(lx, deep - 0.85 + 0.55 * t, 0.02 + 2.43 * t, 0.36, 0.07, 0.02, "timber")
    ax, ay = side * (X - 0.75), 0.92
    with f.at(ax, ay, 0, 20 * side):
        f.box(0, 0, 0.14, 0.62, 0.60, 0.26, "chip:leather", 0.05); f.box(0, -0.02, 0.38, 0.46, 0.50, 0.12, "chip:leather", 0.05); f.box(0, 0.26, 0.36, 0.60, 0.16, 0.56, "chip:leather", 0.06)
        for s in (-1, 1):
            f.box(s * 0.29, -0.02, 0.36, 0.13, 0.56, 0.24, "chip:leather", 0.05); f.box(s * 0.26, -0.24, 0.02, 0.05, 0.05, 0.13, "chip:walnut")
    i_globe(f, side * 0.30 + 0.62, deep * 0.52, 0.74, r)
    sx = side * (X - 0.30)
    f.lathe([(0.14, 0.02), (0.13, 0.04), (0.015, 0.06), (0.012, 1.45)], sx, 1.30, 0, "brass", 9); b.lathe([(0.19, 1.38), (0.11, 1.64)], sx, 1.30, 0, "glow:amber", 12); f.lathe([(0.192, 1.375), (0.192, 1.39)], sx, 1.30, 0, "chip:gold", 12)
    for i in range(max(2, round(w / 1.5))):
        r_pendant(b, f, -w / 2 + (i + 0.5) * w / max(2, round(w / 1.5)), deep * 0.55, 2.05, "chip:green")
    with near(35):
        f.done("Books")
    _light(lights, w, deep, "warm", 0.9)


ROOMS.update({"diner": room_diner, "bar": room_bar, "laundrette": room_laundrette, "noodle bar": room_noodle, "record shop": room_records, "bookshop": room_books})
