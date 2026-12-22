"""The Lantern Arcade: a covered walk of small shops from Bell Street to Exchange Street, under a roof of iron and glass.
front() is one of its two stone entrances, in a street front's own metres (x right, -Y to the street, the arch in the middle).
inside() is everything between them, in world metres. Not a block."""
import math
import random

import numpy as np
from mathutils import Vector

import facade as F
import shops as SH
from city import G, at, near
from kit import ART, light, mat

Y = 91.0                                   # the middle of the walk
HALF = 2.25                                # half its clear width
DEEP = 4.2                                 # how deep the two entrance buildings are
X0, X1 = 56.2, 130.8
SPRING, RISE = 6.2, 1.75                   # where the glass roof starts, and how much higher its ridge is
AMBER = (1.0, 0.50, 0.17)
BAYS = 16
P = (X1 - X0 - 2 * DEEP) / BAYS


def roof_line(n=10, a=HALF + 0.12, rise=RISE, z=SPRING):
    """The roof's bow (y, z), from the south wall over to the north."""
    return [(-a * math.cos(t), z + rise * math.sin(t) ** 0.88) for t in np.linspace(0, math.pi, n + 1)]


def tiles():
    return mat("Arcade tiles", color=(0.42, 0.36, 0.29), rough=0.34, image=ART / "city_arcade.png", coat=0.45, dirt=0.35, stain=0.35, stain_scale=0.7)


def floor(x0, x1, medal=()):
    """Encaustic tiles over the whole walk: a field three pictures wide, a border each side, and a star where the clock hangs."""
    import bpy
    v, f, uv = [], [], []

    def put(a, b, c, d, u0, v0, u1, v1):
        n = len(v)
        v.extend([(a, c, 0.012), (b, c, 0.012), (b, d, 0.012), (a, d, 0.012)]); f.append((n, n + 1, n + 2, n + 3))
        uv.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    w = 1.3
    stars = [(m - 1.95, m + 1.95) for m in medal]
    x = x0
    while x < x1 - 1e-6:
        star = next((s for s in stars if abs(s[0] - x) < 0.02), None)
        if star:
            put(x, x + 3.9, -1.95, 1.95, 0.5, 0.2207, 0.8896, 0.9995)
            end = x + 3.9
        else:
            end = min([x + w, x1] + [s[0] for s in stars if s[0] > x + 0.02])
            k = (end - x) / w
            for j in range(3):
                put(x, end, -1.95 + j * w, -1.95 + (j + 1) * w, 0.0, 0.0, 0.5 * k, 1.0)
        for s in (-1, 1):                                       # the border, the same way out on both sides
            k = (end - x) / w
            y0, y1 = (1.95, 2.25) if s > 0 else (-2.25, -1.95)
            q = 0.0
            while q < k - 1e-6:
                m = min(1.0, k - q)
                a, b = x + q * w, x + (q + m) * w
                put(a, b, y0, y1, 0.5, 0.001 if s < 0 else 0.218, 0.5 + 0.5 * m, 0.218 if s < 0 else 0.001)
                q += m
        x = end
    d = bpy.data.meshes.new("Arcade floor")
    d.from_pydata(v, [], f); d.materials.append(tiles())
    d.uv_layers.new(name="Tile").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    o = bpy.data.objects.new("Arcade floor", d)
    bpy.context.scene.collection.objects.link(o)
    o["own"] = True
    return o


# ---------------------------------------------------------------- the two fronts on the street
SIDES = ((("travel agent", dict(name="ARCADE TICKETS", state="open", seed=2)), ("florist", dict(state="shuttered", seed=2))),
         (("fishmonger", dict(name="ICES", state="closed", seed=1)), ("noodle bar", dict(name="ARCADE TEAS", state="closed", seed=2))))


def front(seed=0, w=13.0, stone="Limestone", back="Brick buff"):
    s = F.Soup(40 + seed)
    H, D = 12.0, DEEP
    A = (-HALF, HALF, 0.0, 6.35, HALF)                          # the great arch: a half round on straight sides
    shop = [(-6.05, -2.95, 0, 3.75, 0), (2.95, 6.05, 0, 3.75, 0)]
    first = [(q - 0.55, q + 0.55, 4.55, 6.65, 0.55) for q in (-5.35, -3.65, 3.65, 5.35)]
    top = [(q - 0.55, q + 0.55, 9.35, 11.35, 0.55) for q in (-5.35, -3.65, 3.65, 5.35)] + [(q - 0.62, q + 0.62, 9.35, 11.45, 0.62) for q in (-1.5, 0.0, 1.5)]
    s.wall(stone, -w / 2, w / 2, 0, H, [A] + shop + first + top)
    s.reveal(stone, F._outline(*A), 0, D, bottom=False)          # the vault through the building
    for h in shop:
        s.reveal(stone, F._outline(*h), 0, 0.10, bottom=False)
    r = random.Random(seed)
    for i, h in enumerate(first + top):
        s.reveal(stone, F._outline(*h), 0, 0.20)
        lit = i in ((2, 5, 9) if seed else (1, 6, 8))
        F.window(s, (h[0] + h[1]) / 2, h[2], h[1] - h[0], h[3] - h[2], "sash", h[4], "Paint dark", lit, "office", 0.20, "1/1")
        s.block(stone, h[0] - 0.10, h[1] + 0.10, -0.12, 0.02, h[2] - 0.14, h[2], 0.02)
        s.arch(stone, F._over(h[0], h[1], h[3], h[4]), 0.13, -0.06, 0.0)
        with s.near(60):
            c = (h[0] + h[1]) / 2
            s.block(stone, c - 0.09, c + 0.09, -0.12, 0.0, h[3] - 0.04, h[3] + 0.26, 0.015)
    # the arch: two mouldings, stones cut like a fan, a keystone with a lantern's outline on it
    over = F._over(*A[:2], A[3], A[4], 20)
    s.arch(stone, over, 0.30, -0.10, 0.0)
    s.arch(stone, F._over(A[0] - 0.30, A[1] + 0.30, A[3] + 0.30, A[4] + 0.30, 20), 0.11, -0.17, 0.0)
    for q in (-1, 1):
        a, b = sorted((q * HALF, q * (HALF + 0.30)))
        s.block(stone, a, b, -0.10, 0.0, 0.0, 3.95, 0.02); s.block(stone, a - 0.05, b + 0.05, -0.17, 0.02, 3.95, 4.12, 0.03); s.block("Granite", a - 0.03, b + 0.03, -0.14, 0.02, 0.0, 0.55, 0.02)
    s.prism(stone, [(-0.20, 6.30), (0.20, 6.30), (0.30, 7.02), (-0.30, 7.02)], -0.26, 0.0)
    # four giant pilasters over both storeys, their feet in granite
    for q in (-6.28, -2.83, 2.83, 6.28):
        s.block(stone, q - 0.21, q + 0.21, -0.13, 0.0, 4.35, 7.10, 0.02)
        s.block(stone, q - 0.21, q + 0.21, -0.13, 0.0, 9.0, 11.55, 0.02); s.block(stone, q - 0.25, q + 0.25, -0.18, 0.0, 11.40, 11.60, 0.03)
        if abs(q) > 5:
            s.block(stone, q - 0.21, q + 0.21, -0.13, 0.0, 0.5, 4.0, 0.02); s.block("Granite", q - 0.23, q + 0.21 if q > 0 else q + 0.23, -0.16, 0.0, 0.0, 0.55, 0.02)
    walk = [(-w / 2, 0.0), (w / 2, 0.0)]
    for part in ([(-w / 2, 0.0), (-HALF - 0.42, 0.0)], [(HALF + 0.42, 0.0), (w / 2, 0.0)]):
        s.sweep(stone, part, [(0.0, 4.05), (0.10, 4.08), (0.14, 4.16), (0.20, 4.20), (0.20, 4.28), (0.0, 4.34)])
    s.sweep(stone, walk, [(0.0, 7.08), (0.08, 7.12), (0.12, 7.22), (0.26, 7.30), (0.28, 7.42), (0.0, 7.48)])
    s.sweep(stone, walk, [(0.0, 8.86), (0.06, 8.90), (0.16, 8.96), (0.16, 9.04), (0.0, 9.10)])
    s.sweep(stone, walk, [(0.0, 11.55), (0.10, 11.62), (0.16, 11.78), (0.42, 11.90), (0.46, 12.04), (0.0, 12.12)])
    with s.near(75):                                            # teeth under the cornice
        for x in np.arange(-w / 2 + 0.2, w / 2, 0.42):
            s.box(stone, x, x + 0.20, -0.30, -0.02, 11.66, 11.80, "bk")
    # parapet, a swelling gable in the middle with the clock in it
    g = [(-2.6, 12.0), (2.6, 12.0), (2.6, 12.75), (1.75, 12.95)] + [(1.55 * math.cos(t), 13.05 + 1.25 * math.sin(t)) for t in np.linspace(0.1, math.pi - 0.1, 11)] + [(-1.75, 12.95), (-2.6, 12.75)]
    s.prism(stone, g, -0.12, 0.35)
    s.box(stone, -w / 2, w / 2, 0.0, 0.30, 12.0, 12.62, "b"); s.box(stone, -w / 2 - 0.03, w / 2 + 0.03, -0.05, 0.35, 12.62, 12.72, "")
    for q in (-6.2, -2.95, 2.95, 6.2):                           # stone lanterns stand on it
        s.box(stone, q - 0.24, q + 0.24, -0.08, 0.40, 12.0, 12.95, "b")
        s.lathe(stone, q, 0.16, [(0.24, 12.95), (0.10, 13.05), (0.09, 13.15), (0.24, 13.30), (0.27, 13.55), (0.20, 13.80), (0.08, 13.92), (0.05, 14.05), (0.0, 14.12)], 8)
    s.lathe("Verdigris", 0, 0.10, [(0.09, 14.28), (0.05, 14.40), (0.03, 14.95), (0.0, 15.0)], 6)
    # sides, back and roof
    for x, yaw in ((-w / 2, 270), (w / 2, 90)):
        with s.turn(x, D if x < 0 else 0.0, 0, yaw):
            s.wall(back, 0, D, 0, 12.62)
    with s.turn(w / 2, D, 0, 180):
        s.wall(back, 0, w, 0, 12.62, [(w / 2 - HALF, w / 2 + HALF, 0, 6.35, HALF)])
        for q in (1.4, 3.2, w - 3.2, w - 1.4):
            s.block("Dressed stone", q - 0.6, q + 0.6, -0.05, 0.02, 9.2, 9.32); s.quad("Window glass", (q - 0.5, -0.012, 9.32), (q + 0.5, -0.012, 9.32), (q + 0.5, -0.012, 11.0), (q - 0.5, -0.012, 11.0))
            s.box("Paint cream", q - 0.5, q + 0.5, -0.03, 0.0, 10.13, 10.19, "k"); s.box("Paint cream", q - 0.02, q + 0.02, -0.03, 0.0, 9.32, 11.0, "k")
    s.quad("Tar roof", (-w / 2, 0.3, 12.1), (w / 2, 0.3, 12.1), (w / 2, D, 12.1), (-w / 2, D, 12.1))
    s.box(back, -w / 2, w / 2, D - 0.25, D, 12.0, 12.62, "bk"); s.box("Dressed stone", -w / 2, w / 2, D - 0.3, D + 0.04, 12.62, 12.70, "b")
    # coffer ribs under the vault, and the wall you see from inside: a cream half moon under the glass
    for y in (0.55, 2.1, 3.65):
        inner = F._over(*A[:2], A[3], A[4], 14)
        for a, b in zip(inner, inner[1:]):
            m = [(0.0 + p[0] * 0.965, 4.1 + (p[1] - 4.1) * 0.965) for p in (a, b)]
            s.quad(stone, (a[0], y - 0.14, a[1]), (b[0], y - 0.14, b[1]), (m[1][0], y - 0.14, m[1][1]), (m[0][0], y - 0.14, m[0][1]))
            s.quad(stone, (m[0][0], y - 0.14, m[0][1]), (m[1][0], y - 0.14, m[1][1]), (m[1][0], y + 0.14, m[1][1]), (m[0][0], y + 0.14, m[0][1]))
            s.quad(stone, (b[0], y + 0.14, b[1]), (a[0], y + 0.14, a[1]), (m[0][0], y + 0.14, m[0][1]), (m[1][0], y + 0.14, m[1][1]))
        for q in (-1, 1):
            a, b = sorted((q * HALF, q * (HALF - 0.08)))
            s.box(stone, a, b, y - 0.14, y + 0.14, 0.0, 4.1, "b" + ("l" if q < 0 else "r"))
    s.flush("Arcade front")
    b, f = SH.Bag(r), SH.Bag(r)
    out = roof_line(16, HALF + 0.12)
    inn = [(q, z) for q, z in F._over(-HALF, HALF, 6.35, HALF, 16)][::-1]
    with b.at(0, D + 0.03, 0, 180):
        for (a, c), (p, q) in zip(zip(out, out[1:]), zip(inn, inn[1:])):
            pts = [(p[0], 0, p[1]), (q[0], 0, q[1]), (c[0], 0, c[1]), (a[0], 0, a[1])]
            if a[1] > p[1] or c[1] > q[1]:
                b.quad(pts[::-1] if _turn(pts) < 0 else pts, "chip:cream")
    # the name: tall ivory letters on a dark band, an amber tube in each
    b.box(0, -0.03, 7.62, 11.9, 0.06, 1.12, "chip:bottle"); SH._frame(b, 0, 7.62, 11.9, 1.12, -0.09, 0.05, 0.07, "chip:gold")
    text, h, gap = "LANTERN ARCADE", 0.78, 0.17
    wide = [SH.solid(c)[3] * h if c != " " else 0.42 for c in text]
    x = -(sum(wide) + gap * (len(text) - 1)) / 2
    for c, q in zip(text, wide):                                 # letter by letter, so that each tube sits in the middle of its letter
        if c != " ":
            SH.channel(b, c, x + q / 2, -0.17, 7.80, h, "chip:ivory", "chip:gold", 0.10)
            SH.neon(b, f, c, x + q / 2, -0.205, 7.83, h - 0.06, "amber", fit=max(0.03, q - 0.10), back=0.03, r=0.017)
        x += q + gap
    # the clock in the gable
    with b.at(0, -0.17, 12.55):
        ring = [(0.62 * math.cos(t), 0.62 + 0.62 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]]
        b.plate(ring, 0.0, 0.06, "chip:gold")
        with b.at(0, 0, 0.62):
            dial(b, 0.56, -0.012)
    b.done("Arcade name")
    with near(60):
        f.done("Arcade name fine")
    for x, q in ((-4.5, 0), (4.5, 1)):
        kind, kw = SIDES[seed][q]
        with at(x, 0.10, 0):
            SH.shopfront(3.1, kind, **kw)
    # the iron gates, thrown back against the sides
    with at(0, 0.34, 0):
        F.gate(2 * HALF - 0.24, 3.0, kind="iron", open_=87)
    # posters in brass frames along the passage
    q = SH.Bag(r)
    names = ["poster.jazz", "poster.brass", "poster.pier", "poster.draught"]
    for i, (x, y, yaw) in enumerate(((-HALF + 0.02, 1.32, 90), (-HALF + 0.02, 2.88, 90), (HALF - 0.02, 1.32, 270), (HALF - 0.02, 2.88, 270))):
        with q.at(x, y, 1.05, yaw):
            q.pic(names[(i + seed) % 4], 0, -0.018, 0, 0.62); SH._frame(q, 0, -0.02, 0.68, 0.98, -0.02, 0.04, 0.05, "chip:gold")
    with near(60):
        q.done("Arcade posters")
    lantern(0, 1.35, 3.95, 6.35, big=True)
    light("area", (0, -0.75, 9.1), (1.0, 0.58, 0.22), 420, "night", 9.0, aim=(0, -0.3, 6.5), size_y=0.3, name="Arcade name")
    light("area", (0, -0.6, 7.6), (1.0, 0.58, 0.22), 420, "night", 8.0, aim=(0, -3.6, 0), size_y=0.4, name="Arcade name")
    for x in (-4.5, 4.5):                                       # up-lights on the first cornice wash the stone
        light("area", (x, -0.42, 4.5), (1.0, 0.66, 0.36), 70, "night", 1.6, aim=(x, 0.1, 9.0), size_y=0.12, name="Arcade wash")


def dial(b, r, y, time=(11, 8), n=22):
    """A round lit clock face with hands, its centre at x 0, z 0, facing -Y. The whole city's clocks say the same."""
    q = SH.BOOK["lit"]["clock.lit"]
    o = [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    b.add("lit", [(r * x, y, r * z) for x, z in o], [tuple(range(n))], [(q[0] + (q[2] - q[0]) * (0.5 + 0.49 * x), q[1] + (q[3] - q[1]) * (0.5 + 0.49 * z)) for x, z in o])
    b.tube([(r * 1.03 * x, y - 0.005, r * 1.03 * z) for x, z in o], 0.045 * r, "chip:gold", 5, closed=True)
    for a, l, t in ((math.pi / 6 * (time[0] % 12 + time[1] / 60), 0.50, 0.06), (math.pi / 30 * time[1], 0.76, 0.038)):
        with b.at(0, 0, 0, 0, 0, math.degrees(a)):
            b.box(0, y - 0.012, -0.12 * r, t * r, 0.006, (l + 0.12) * r, "chip:black", skip="bd")


def _turn(p):
    """Which way a flat shape in x, z winds, seen from the front."""
    return sum(a[0] * b[2] - b[0] * a[2] for a, b in zip(p, p[1:] + p[:1]))


def lantern(x, y, z, top, big=False, watts=None):
    """A six-sided lantern of iron and yellow glass on a chain. z is its lowest point, top is where the chain is hung."""
    b, f = SH.Bag(random.Random(3)), SH.Bag(random.Random(3))
    k = 1.25 if big else 1.0
    with b.at(x, y, z, 0, scale=k), f.at(x, y, z, 0, scale=k):
        for i in range(6):
            a0, a1 = math.radians(60 * i), math.radians(60 * i + 60)
            p = [(0.15 * math.cos(a0), 0.15 * math.sin(a0), 0.12), (0.15 * math.cos(a1), 0.15 * math.sin(a1), 0.12), (0.235 * math.cos(a1), 0.235 * math.sin(a1), 0.62), (0.235 * math.cos(a0), 0.235 * math.sin(a0), 0.62)]
            b.quad(p, "pic:opal.amber")
            f.rod((0.158 * math.cos(a0), 0.158 * math.sin(a0), 0.11), (0.245 * math.cos(a0), 0.245 * math.sin(a0), 0.63), 0.012, "black", 4)
            f.tube([(0.25 * math.cos(a0), 0.25 * math.sin(a0), 0.64), (0.31 * math.cos(a0), 0.31 * math.sin(a0), 0.70), (0.30 * math.cos(a0), 0.30 * math.sin(a0), 0.76)], 0.008, "black", 3)
        b.lathe([(0.0, 0.0), (0.03, 0.03), (0.05, 0.08), (0.165, 0.10), (0.165, 0.125)], 0, 0, 0, "black", 6, 20)
        b.lathe([(0.25, 0.615), (0.27, 0.64), (0.20, 0.74), (0.10, 0.82), (0.06, 0.86), (0.08, 0.90), (0.03, 0.95), (0.0, 0.97)], 0, 0, 0, "black", 6, 20)
    b.rod((x, y, z + 0.95 * k), (x, y, top), 0.011, "black", 4)
    b.done("Arcade lantern")
    with near(50):
        f.done("Arcade lantern iron")
    light("point", (x, y, z - 0.12), AMBER, watts or (520 if big else 430), "night", 0.16, name="Arcade lantern")


# ---------------------------------------------------------------- a shop in the arcade
TRADES = [("PIANO ROLLS", "books1", 1), ("H. QUILL PENS", "boxes", 0), ("BUTTONS & BRAID", "jars", 1), ("THE UMBRELLA HOSPITAL", "travel1", 1), ("CLOCKS MENDED", "clock", 0), ("SWEETS", "jars", 1), ("STAMPS & COINS", "jewels", 0),
          ("MAGIC & JOKES", "poster.draught", 1), ("GLOVES", "cloth.plum", 0), ("OLD MAPS", "travel0", 1), ("TOBACCO", "tins", 0), ("DOLLS' HOUSES", "sleeves", 1), ("FINE TEAS", "tins", 1), ("SPECTACLES", "jewels", 0), ("HATS", "cloth.navy", 0), ("SHEET MUSIC", "books2", 1),
          ("VIOLINS", "tools", 0), ("LAMPS & WICKS", "bottles", 1), ("RIBBON", "cloth.red", 0), ("SEA SHELLS", "jars", 1), ("BOOTS RESOLED", "boxes", 0), ("TOYS", "sleeves", 1), ("KEYS CUT", "keys", 0), ("PAPER FLOWERS", "cloth.teal", 1),
          ("SCENT", "bottles", 1), ("WATCHES", "jewels", 0), ("TRUNKS", "boxes", 0), ("CHESS", "books1", 1), ("CORSETS", "cloth.black", 0), ("MARBLES", "jars", 1), ("OLD COINS", "jewels", 0), ("LINENS", "cloth.green", 0)]
PAINTS = ["bottle", "navy", "oxblood", "walnut", "plum"]


def shop(b, f, i, name, goods, lit, paint, rng):
    """One bay, P wide, centred, its front at y 0 facing -Y. b is drawn always, f only from near by."""
    c, cr = "chip:" + paint, "chip:cream"
    w = P / 2 - 0.17                                            # half the opening between two piers
    # the pier on the left; the next bay brings the other one
    b.box(-P / 2, -0.03, 0.0, 0.34, 0.10, 0.36, "chip:charcoal", skip="bd"); b.box(-P / 2, -0.01, 0.36, 0.28, 0.08, 2.62, cr, skip="bud"); f.box(-P / 2, -0.055, 0.52, 0.16, 0.02, 2.2, "chip:ivory", 0.008, skip="b")
    b.extrude([(0.0, 2.92), (-0.06, 2.95), (-0.10, 3.02), (-0.10, 3.08), (0.0, 3.10)], -P / 2 - 0.19, -P / 2 + 0.19, "chip:gold")
    # stall riser, window, door
    side = 1 if i % 2 else -1
    dx, dw = side * (w - 0.52), 0.92
    x0, x1 = (-w, dx - dw / 2 - 0.06) if side > 0 else (dx + dw / 2 + 0.06, w)
    m, L = (x0 + x1) / 2, x1 - x0
    b.box(m, 0.05, 0.0, L, 0.10, 0.62, c, skip="bd"); b.box(m, 0.03, 0.62, L + 0.02, 0.18, 0.05, c, skip="b")
    n = 3
    for k in range(n):
        q = x0 + L * (k + 0.5) / n
        f.box(q, -0.004, 0.14, L / n - 0.14, 0.02, 0.36, c, 0.008, skip="b")
    b.pane(m, 0.06, 0.67, L, 1.95)
    for k in range(n + 1):
        q = x0 + L * k / n
        b.box(q, 0.05, 0.67, 0.05, 0.07, 2.05, c, skip="bud")
        if k < n:                                               # little arches at the head of every light
            r = L / n / 2 - 0.025
            arc = [(q + L / n / 2 + r * math.cos(t), 2.30 + 0.30 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]
            f.add(c, [(a, 0.035, z) for a, z in arc] + [(q + L / n - 0.025, 0.035, 2.64), (q + 0.025, 0.035, 2.64)], [(0, 7, 8, 6, 5, 4, 3, 2, 1)])
    b.box(0, 0.05, 2.62, 2 * w, 0.10, 0.16, c, skip="b")
    # the door stands back in a lobby
    b.quad([(dx - dw / 2 - 0.06, 0.06, 0), (dx - dw / 2 - 0.06, 0.52, 0), (dx - dw / 2 - 0.06, 0.52, 2.62), (dx - dw / 2 - 0.06, 0.06, 2.62)][::-1], c); b.quad([(dx + dw / 2 + 0.06, 0.06, 0), (dx + dw / 2 + 0.06, 0.52, 0), (dx + dw / 2 + 0.06, 0.52, 2.62), (dx + dw / 2 + 0.06, 0.06, 2.62)], c)
    b.box(dx, 0.55, 0.05, dw + 0.12, 0.06, 0.80, c, skip="bd"); b.pane(dx, 0.55, 0.85, dw - 0.14, 1.20)
    for q in (-1, 1):
        b.box(dx + q * (dw / 2 - 0.02), 0.55, 0.85, 0.16, 0.06, 1.20, c, skip="bud")
    b.box(dx, 0.55, 2.05, dw + 0.12, 0.06, 0.12, c, skip="b"); b.pane(dx, 0.55, 2.17, dw + 0.1, 0.45)
    f.box(dx, 0.51, 0.18, dw * 0.62, 0.02, 0.46, c, skip="b"); f.box(dx, 0.51, 0.06, dw * 0.86, 0.012, 0.10, "chip:gold", skip="b"); f.lathe([(0.0, 0.0), (0.02, 0.0), (0.03, 0.03), (0.0, 0.05)], dx - side * (dw / 2 - 0.03), 0.46, 1.0, "chip:gold", 6)
    f.box(dx, 0.28, 0.0, dw, 0.40, 0.012, "pic:floor.black" if i % 3 else "pic:floor.red", skip="bd")
    f.pic("card.open" if lit else "card.closed", dx + 0.02, 0.545, 1.42, 0.22)
    # goods in the window: a stepped bed in cloth, a back of shelves
    y1 = 0.95
    b.quad([(x0, y1, 0.67), (x1, y1, 0.67), (x1, y1, 2.62), (x0, y1, 2.62)], "chip:tan" if lit else "chip:charcoal"); b.quad([(x0, 0.10, 0.70), (x1, 0.10, 0.70), (x1, y1, 0.78), (x0, y1, 0.78)], "chip:plum" if i % 2 else "chip:bottle")
    for q, s in ((x0, 1), (x1, -1)):
        p = [(q, 0.10, 0.67), (q, y1, 0.67), (q, y1, 2.62), (q, 0.10, 2.62)]
        b.quad(p if s < 0 else p[::-1], c)
    pictures = goods.startswith(("travel", "poster", "clock", "sleeves", "keys"))
    if pictures:
        for k in range(3):
            q = x0 + L * (k + 0.5) / 3
            f.pic(goods if goods != "travel0" else f"travel{k}", q, y1 - 0.03, 1.10 + 0.08 * (k % 2), min(0.62, L / 3 - 0.1), None)
    else:
        for z in (0.98, 1.52, 2.06):
            f.box(m, y1 - 0.12, z, L - 0.06, 0.22, 0.03, "chip:walnut", skip="b"); f.pic(goods, m, y1 - 0.06, z + 0.03, L - 0.12, 0.44)
    for k in range(4):                                          # and things standing in front of them
        q = x0 + 0.18 + (L - 0.36) * k / 3
        y, z = 0.36 + 0.16 * (k % 2), 0.735
        t = (i * 3 + k) % 4
        col = "chip:" + rng.choice(("red", "gold", "mustard", "teal", "white", "sky", "mint", "pink"))
        if t == 0:
            f.lathe([(0.05, 0), (0.07, 0.05), (0.065, 0.14), (0.03, 0.18), (0.035, 0.21), (0, 0.22)], q, y, z, col, 7)
        elif t == 1:
            f.box(q, y, z, 0.18, 0.13, 0.12, col, skip="d"); f.box(q + 0.01, y, z + 0.12, 0.13, 0.10, 0.07, "chip:ivory", skip="d")
        elif t == 2:
            f.lathe([(0.06, 0), (0.012, 0.02), (0.012, 0.24), (0.075, 0.27), (0.08, 0.30), (0, 0.36)], q, y, z, col, 7)
        else:
            with f.at(q, y, z, 0, 14):
                f.box(0, 0, 0, 0.20, 0.015, 0.26, "chip:gold", skip="d"); f.quad([(-0.08, -0.009, 0.03), (0.08, -0.009, 0.03), (0.08, -0.009, 0.23), (-0.08, -0.009, 0.23)], col)
    if lit:
        b.box(m, 0.22, 2.55, L - 0.2, 0.05, 0.04, "glow:amber" if i % 3 == 0 else "glow:white", skip="ub")
    # ceiling of the window and of the lobby
    b.quad([(-w, 0.10, 2.62), (w, 0.10, 2.62), (w, 1.0, 2.62), (-w, 1.0, 2.62)][::-1], cr)
    # behind the door: a dark shop
    b.quad([(dx - dw / 2 - 0.06, 1.0, 0.0), (dx + dw / 2 + 0.06, 1.0, 0.0), (dx + dw / 2 + 0.06, 1.0, 2.62), (dx - dw / 2 - 0.06, 1.0, 2.62)], "chip:tan" if lit else "chip:black")
    # fascia and its name
    b.box(0, 0.02, 2.78, 2 * w, 0.10, 0.44, "chip:black" if paint in ("walnut", "bottle") else c, skip="bud"); SH._frame(f, 0, 2.80, 2 * w - 0.04, 0.40, -0.05, 0.02, 0.02, "chip:gold")
    SH.type_(f, name, ("gilt", "cream", "gilt", "slab")[i % 4], 0, -0.034, 2.90, 0.23, fit=2 * w - 0.5, gap=0.07)
    b.extrude([(0.0, 3.20), (-0.07, 3.23), (-0.12, 3.31), (-0.12, 3.37), (0.12, 3.42)], -P / 2, P / 2, cr, caps=False)
    # the storey over it: a wide arched window between slim iron columns
    r, zs, za = 1.25, 4.70, 0.75
    o = [(r * math.cos(t), zs + za * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
    b.quad([(-P / 2, 0.12, 3.38), (P / 2, 0.12, 3.38), (P / 2, 0.12, 3.70), (-P / 2, 0.12, 3.70)], cr)
    for s in (-1, 1):
        a, d = sorted((s * r, s * P / 2))
        b.quad([(a, 0.12, 3.70), (d, 0.12, 3.70), (d, 0.12, zs), (a, 0.12, zs)], cr)
    for (a, za0), (d, zd) in zip(o, o[1:]):
        b.quad([(d, 0.12, zd), (a, 0.12, za0), (a, 0.12, 5.88), (d, 0.12, 5.88)], cr)
        f.quad([(d, 0.12, zd), (d, 0.26, zd), (a, 0.26, za0), (a, 0.12, za0)], "chip:ivory")
        f.quad([(d, 0.075, zd), (a, 0.075, za0), (a * 1.07, 0.075, zs + (za0 - zs) * 1.11), (d * 1.07, 0.075, zs + (zd - zs) * 1.11)], "chip:ivory")
    for s in (-1, 1):
        a, d = sorted((s * r, s * P / 2))
        if P / 2 - r > 0.5:
            b.quad([(a, 0.12, zs), (d, 0.12, zs), (d, 0.12, 5.88), (a, 0.12, 5.88)], cr)
    up = rng.random()
    b.quad([(-r, 0.24, 3.70), (r, 0.24, 3.70), (r, 0.24, 5.5), (-r, 0.24, 5.5)], "dim:opal.warm" if up < 0.7 else "pic:opal.amber")
    for q in (-0.62, 0.0, 0.62):
        b.box(q, 0.20, 3.70, 0.045, 0.05, 1.75, "chip:ivory", skip="bud")
    b.box(0, 0.20, 4.66, 2 * r, 0.05, 0.05, "chip:ivory", skip="b"); b.box(0, 0.08, 3.64, 2 * r + 0.2, 0.12, 0.07, cr, skip="b")
    for z, g in ((5.86, "chip:gold"), (5.96, cr)):
        b.extrude([(0.12, z), (0.02, z + 0.03), (0.0, z + 0.07), (0.0, z + (0.09 if g != cr else 0.18)), (0.12, z + (0.10 if g != cr else 0.24))], -P / 2, P / 2, g, caps=False)
    f.lathe([(0.055, 3.42), (0.055, 3.50), (0.035, 3.54), (0.03, 5.55), (0.06, 5.66), (0.06, 5.72)], -P / 2, 0.06, 0, "chip:bottle", 6)
    b.box(-P / 2, 0.05, 5.70, 0.16, 0.16, 0.18, "chip:gold", skip="b")


def inside():
    """The walk between the two entrances."""
    rng = random.Random(12)
    a0, a1 = X0 + DEEP, X1 - DEEP
    mid = (X0 + X1) / 2
    with at(0, Y, G):
        n = round((mid - 1.95 - X0 - 0.02) / 1.3)
        floor(X0 + 0.02, X1 - 0.02, (mid,))
    # shops, both sides
    for side in (0, 1):
        for i in range(BAYS):
            name, goods, lit = TRADES[(i * 2 + side) % len(TRADES)]
            lit = lit and (i + side) % 4 != 3
            b, f = SH.Bag(rng), SH.Bag(rng)
            x = a0 + P * (i + 0.5) if side == 0 else a1 - P * (i + 0.5)
            with at(x, Y + HALF if side == 0 else Y - HALF, G, 0 if side == 0 else 180):
                shop(b, f, i + side * 3, name, goods, lit, PAINTS[(i * 2 + side * 3) % 5], rng)
                if i == BAYS - 1:                               # the last pier
                    b.box(P / 2, -0.02, 0.0, 0.34, 0.10, 3.0, "chip:cream", skip="bd")
                b.done("Arcade shop")
                with near(48):
                    f.done("Arcade shop fine")
                if lit:
                    light("area", (0.0, 0.42, 2.50), (1.0, 0.72, 0.42), 120, "night", 1.8, aim=(0, -0.6, 0.2), size_y=0.3, name="Arcade shop")
                if i % 5 == 2:
                    with at(-P / 2, -0.07, 0):
                        SH.blade_sign(("TEAS", "TOYS", "MAPS", "PENS")[(i // 5 + side) % 4], z=2.72, shape=("round", "oval")[side], paint=("oxblood", "navy")[side], lit=False)
    # the roof: iron ribs, purlins, glass
    s = F.Soup(77)
    line = roof_line(10)
    for i in range(BAYS + 1):
        x = a0 + P * i
        for (y0, z0), (y1, z1) in zip(line, line[1:]):
            u = Vector((y1 - y0, z1 - z0)).normalized(); d = Vector((-u.y, u.x)) * -0.13                    # inward
            for k, w in ((0.0, 0.035),):
                p = [(y0, z0), (y1, z1), (y1 + d.x, z1 + d.y), (y0 + d.x, z0 + d.y)]
                q = [(x - w, Y + a, G + c) for a, c in p]; r = [(x + w, Y + a, G + c) for a, c in p]
                s.quad("Ironwork", q[1], q[0], q[3], q[2]); s.quad("Ironwork", r[0], r[1], r[2], r[3]); s.quad("Ironwork", q[3], r[3], r[2], q[2])
        with s.near(70):                                        # a ring in each haunch, a drop at the crown
            for sg in (-1, 1):
                c = (sg * (HALF - 0.33), SPRING + 0.32)
                s.tube("Ironwork", [(x, Y + c[0] + 0.20 * math.cos(t), G + c[1] + 0.20 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]], 0.018, 4, closed=True)
                s.tube("Ironwork", [(x, Y + sg * (HALF - 0.02), G + SPRING - 0.55), (x, Y + sg * (HALF - 0.14), G + SPRING - 0.1), (x, Y + sg * (HALF - 0.50), G + SPRING + 0.40), (x, Y + sg * (HALF - 0.95), G + SPRING + 0.98)], 0.02, 4)
            s.lathe("Verdigris", x, Y, [(0.0, G + SPRING + RISE - 0.42), (0.05, G + SPRING + RISE - 0.34), (0.03, G + SPRING + RISE - 0.26), (0.07, G + SPRING + RISE - 0.14)], 6)
    for j, (y, z) in enumerate(line[1:-1]):
        s.box("Ironwork", a0, a1, Y + y - 0.022, Y + y + 0.022, G + z - 0.06, G + z + 0.03, "lr")
    for (y0, z0), (y1, z1) in zip(line, line[1:]):
        s.quad("Window glass", (a0, Y + y0, G + z0 + 0.035), (a1, Y + y0, G + z0 + 0.035), (a1, Y + y1, G + z1 + 0.035), (a0, Y + y1, G + z1 + 0.035))
        s.quad("Window glass", (a0, Y + y1, G + z1 + 0.02), (a1, Y + y1, G + z1 + 0.02), (a1, Y + y0, G + z0 + 0.02), (a0, Y + y0, G + z0 + 0.02))
    with s.near(75):                                            # glazing bars between the ribs
        for i in range(BAYS):
            for k in (1, 2, 3):
                x = a0 + P * (i + k / 4)
                for (y0, z0), (y1, z1) in zip(line, line[1:]):
                    s.quad("Ironwork", (x - 0.012, Y + y1, G + z1 + 0.012), (x + 0.012, Y + y1, G + z1 + 0.012), (x + 0.012, Y + y0, G + z0 + 0.012), (x - 0.012, Y + y0, G + z0 + 0.012))
    # the shops' own roofs, and the walls behind them
    e = 6.5
    for sg in (-1, 1):
        lo, hi = sorted((Y + sg * (HALF + 0.12), Y + sg * e))
        s.quad("Tar roof", (a0, lo, G + 6.28), (a1, lo, G + 6.28), (a1, hi, G + 6.28), (a0, hi, G + 6.28))
        with s.turn(a0 if sg < 0 else a1, Y + sg * e, G, 0 if sg < 0 else 180):
            s.wall("Brick buff", 0, a1 - a0, 0, 6.7); s.box("Dressed stone", 0, a1 - a0, -0.04, 0.30, 6.7, 6.8, "b")
        with s.turn(a1 if sg < 0 else a0, Y + sg * (e - 0.26), G, 180 if sg < 0 else 0):
            s.quad("Brick buff", (0, 0, 6.28), (a1 - a0, 0, 6.28), (a1 - a0, 0, 6.7), (0, 0, 6.7))
        s.box("Zinc", a0, a1, Y + sg * (HALF + 0.30) - 0.12, Y + sg * (HALF + 0.30) + 0.12, G + 6.2, G + 6.42, "blr")            # the gutter at the foot of the glass
    s.flush("Arcade roof")
    # lanterns down the middle, one at every second rib, and a clock in the very centre
    for i in range(1, BAYS, 2):
        x = a0 + P * i
        lantern(x, Y, G + 4.25, G + SPRING + RISE - 0.38)
        light("area", (x, Y, G + 5.35), AMBER, 70, "night", 0.8, aim=(x, Y, G + 9), size_y=0.8, name="Arcade roof glow")       # its open top lights the ribs
    b, f = SH.Bag(rng), SH.Bag(rng)
    x, z = mid, G + 4.05
    for yaw in (90, 270):
        with b.at(x, Y, z, yaw):
            ring = [(0.50 * math.cos(t), 0.50 + 0.50 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)[:-1]]
            b.plate(ring, -0.14, 0.0, "chip:bottle"); 
            with b.at(0, 0, 0.50):
                dial(b, 0.45, -0.150)
    b.rod((x, Y, z + 1.0), (x, Y, G + SPRING + RISE - 0.1), 0.028, "black", 6)
    f.lathe([(0.05, 0), (0.10, 0.05), (0.05, 0.12), (0.03, 0.20)], x, Y, z + 0.98, "chip:gold", 8); f.lathe([(0.0, -0.20), (0.04, -0.14), (0.02, -0.08), (0.08, 0.0)], x, Y, z + 0.0, "chip:gold", 8)
    for sg in (-1, 1):
        f.tube([(x, Y + sg * 0.50, z + 0.62), (x, Y + sg * 0.62, z + 0.92), (x, Y + sg * 0.42, z + 1.18), (x, Y + sg * 0.22, z + 1.08), (x, Y + sg * 0.30, z + 0.98)], 0.016, "black", 5)
    b.done("Arcade clock")
    with near(60):
        f.done("Arcade clock fine")
    light("point", (x, Y, z - 0.35), (1.0, 0.80, 0.55), 220, "night", 0.3, name="Arcade clock")
