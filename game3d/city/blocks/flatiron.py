"""The Flatiron. A wedge of eight floors between Lantern Street, Station Road and Bell Street, its round prow looking down Marlow Passage to the harbour.
Stone below, buff brick and copper bays above, an arcade of two floors under the cornice; on the prow a clock turret with four lit dials (11:08) and a lantern
that can be seen from the sea and from the hill. A diner in the prow, the building's own hall in the middle of Lantern Street."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _row_help import *  # noqa: E402,F401,F403
from _row_help import F, S, shops  # noqa: E402

b = block("flatiron")
floor([(10.657, 70.7), (39.8, 70.7), (39.8, 103.298)], bpy.data.materials["Paving"], G, "Lot")

A, B, T = Vector((10.657, 70.7)), Vector((39.8, 70.7)), Vector((39.8, 103.298))
w_l = (B - A).normalized()                                 # along Lantern Street, east
w_s = (T - A).normalized()                                 # up Station Road
ANG = math.acos(w_l.dot(w_s))                              # the prow's inside angle, 48 degrees
R = 1.75                                                   # radius of the prow
CUT = R * math.tan((math.pi - ANG) / 2)
IN = (w_l + w_s).normalized()
HUB = A + IN * (R / math.sin(ANG / 2))                     # middle of the drum
FLOORS = 8
c = F._Plan("commercial", FLOORS, 11, 0.13, dict(wall="Brick buff", base="Granite", trim="Limestone", cornice="Limestone", spandrel="Verdigris", roof="flat", ground="shops"))
Z = c.z
H = c.H                                                    # 27.1
STONE = "Limestone"
SHAFT0, SHAFT1 = Z(2), Z(6)                                # brick from here to there; the arcade above
s = F.Soup("flatiron"); s.m = np.array(Matrix.Translation((0, 0, G)))
r = s.rng

# ---- the outline, walked with the street on the right: starting in the middle of a pier on Bell Street, so that no moulding needs a corner where it starts
b1 = B + Vector((0, 1)) * 2.2                              # Bell and Lantern corner, taken off
b0 = B - w_l * 2.2
t0, t1 = T - Vector((0, 1)) * 2.6, T - w_s * 2.6           # the blunt north end
p1, p0 = A + w_s * CUT, A + w_l * CUT
MID = B + Vector((0, 1)) * 13.3                            # the pier that carries a lantern string from across the road

bays_done = []


def runs(L, pier, n):
    """n equal bays between piers over L metres: [(x0, x1)]."""
    w = (L - pier * (n + 1)) / n
    return [(pier + i * (w + pier), pier + i * (w + pier) + w) for i in range(n)]


def arched(x, z, w, h, rise):
    return (x - w / 2, x + w / 2, z, z + h, rise)


def win(x, z, w, h, k, rise=0.0, kind="sash", bars="1/1", deep=0.2, wall="Brick buff", lit=None):
    o = F._outline(x - w / 2, x + w / 2, z, z + h, rise)
    s.reveal(wall, o, 0, deep, off=c.off)
    F.window(s, x, z, w, h, kind, rise, "Paint dark", c.on(k) if lit is None else lit, "office", deep, bars, dress=None if r.random() < 0.6 else r.choice(("blind", "slats", "bare")))


def front(L, bays, ends=(0.0, 0.0), copper=(), hall=None, shopbays=True, drum=False):
    """One side of the building in its own frame. bays: [(x0, x1)] between the piers. copper: bays that carry a hung copper bay window."""
    d = r.random
    out = dict(length=L, bays=[], doors=[], windows=[], bays0=bays)
    piers = []
    xs = [0.0] + [q for e in bays for q in e] + [L]
    piers = list(zip(xs[::2], xs[1::2]))
    # --- the ground storey, granite, open for the shops
    hs = []
    for i, (x0, x1) in enumerate(bays):
        if hall == i:
            continue
        if shopbays:
            hs.append((x0, x1, 0.0, 3.75, 0))
            out["bays"].append((round(x0, 3), round(x1, 3)))
            s.reveal("Granite", F._outline(x0, x1, 0.0, 3.75), 0, 0.30, bottom=False)
    if hall is not None:
        x0, x1 = bays[hall]
        x = (x0 + x1) / 2
        hs.append((x - 1.55, x + 1.55, 0.0, 6.35, 1.55))
    cut = 0.45 if drum else 0
    if not drum:
        s.wall("Granite", 0, L, 0, 4.0, [h if h[4] == 0 else (h[0], h[1], 0, 4.0, 0) for h in hs], off=c.off)
    # --- the storey over it: stone cut into deep courses
    ups = []
    for i, (x0, x1) in enumerate(bays):
        if hall == i:
            continue
        w = (x1 - x0)
        n = 1 if w < 2.6 else 2 if w < 4.6 else 3
        q = (w - 0.34 * (n - 1)) / n
        for j in range(n):
            ups.append((x0 + (q + 0.34) * j + q / 2, min(q, 1.62)))
    m1 = [arched(x, Z(1) + 0.62, w, 2.05, 0.0) for x, w in ups]
    big = [h for h in hs if h[4]]
    s.wall(STONE, 0, L, 4.0, SHAFT0, m1 + [(h[0], h[1], 4.0, h[3], h[4]) for h in big], off=c.off, cut=cut)
    for (x, w) in ups:
        win(x, Z(1) + 0.62, w, 2.05, 1, wall=STONE)
        F._sill(s, x, Z(1) + 0.62, w, "Dressed stone", 0.06, 0.12, ends=0.0)
        with s.near(60):                                   # a keystone and its neighbours
            for q, t in ((-0.30, 0.13), (0.0, 0.17), (0.30, 0.13)):
                s.block("Dressed stone", x + q - t, x + q + t, -0.045 if q == 0 else -0.02, 0, Z(1) + 2.67, Z(1) + 3.0 + (0.05 if q == 0 else 0), 0.012)
    # --- the shaft
    mids = []
    for i, (x0, x1) in enumerate(bays):
        w = x1 - x0
        n = 1 if w < 2.6 else 2 if w < 4.6 else 3
        q = (w - 0.30 * (n - 1)) / n
        mids.append([(x0 + (q + 0.30) * j + q / 2, min(q, 1.5)) for j in range(n)])
    holes = []
    for k in range(2, 6):
        for i, row in enumerate(mids):
            if i in copper:
                continue
            for x, w in row:
                holes.append((arched(x, Z(k) + 0.72, w, 2.02, 0.0), k))
    s.wall("Brick buff", 0, L, SHAFT0, SHAFT1, [h for h, _ in holes], off=c.off, cut=cut)
    for h, k in holes:
        x, w = (h[0] + h[1]) / 2, h[1] - h[0]
        win(x, h[2], w, 2.02, k)
        F._sill(s, x, h[2], w, STONE, 0.06, 0.10, ends=0.04)
        s.box(STONE, x - w / 2 - 0.06, x + w / 2 + 0.06, -0.025, 0.0, h[3], h[3] + 0.20, "k")
        if r.random() < 0.05 and not drum:
            F.aircon(s, x, h[2] + 0.06, 0.05, "window")
    for i in copper:
        x0, x1 = bays[i]
        hung((x0 + x1) / 2, x1 - x0 - 0.25)
    # --- the arcade: two storeys behind one arch
    ar = []
    for i, row in enumerate(mids):
        for x, w in row:
            ar.append((x, w))
    z0, z1 = Z(6) + 0.62, Z(7) + 2.35
    s.wall("Brick buff", 0, L, SHAFT1, H - 0.05, [(x - w / 2, x + w / 2, z0, z1, w / 2) for x, w in ar], off=c.off, cut=cut)
    for x, w in ar:
        o = F._outline(x - w / 2, x + w / 2, z0, z1, w / 2)
        s.reveal(STONE, o, 0, 0.28)
        F.window(s, x, z0, w, 2.0, "sash", 0, "Paint dark", c.on(6), "office", 0.24, "1/1")
        s.box("Verdigris", x - w / 2, x + w / 2, 0.19, 0.4, z0 + 2.0, Z(7) + 0.42, "klrb")
        with s.near(60):
            p = F._outline(x - w / 2 + 0.12, x + w / 2 - 0.12, z0 + 2.16, Z(7) + 0.28)
            s.ring("Verdigris", p, F._inset(p, 0.035), 0.165, 0.188, out=0.19)
        F.window(s, x, Z(7) + 0.42, w, z1 - Z(7) - 0.42, "fixed", w / 2, "Paint dark", c.on(7), "office", 0.24, dress="bare")
        F._sill(s, x, z0, w, STONE, 0.07, 0.12, ends=0.05)
        a = F._over(x - w / 2, x + w / 2, z1, w / 2)
        s.arch(STONE, a, 0.20, -0.07, 0.0)
        with s.near(60):
            s.block(STONE, x - 0.11, x + 0.11, -0.13, 0, z1 - 0.02, z1 + 0.34, 0.014)
    # --- piers: a flat strip of brick proud of the wall, stone at its foot and head
    if not drum:
        for a, e in piers:
            if e - a < 0.5:
                continue
            g = min(0.10, (e - a) * 0.12)
            s.box("Brick buff", a + g, e - g, -0.10, 0, SHAFT0 + 0.2, SHAFT1 - 0.10, "ktb", off=c.off)
            s.block(STONE, a + g - 0.05, e - g + 0.05, -0.17, 0, SHAFT0 + 0.16, SHAFT0 + 0.75, 0.02, "")
            m = (a + e) / 2
            u = min(0.42, (e - a) / 2 - 0.02)
            s.box("Granite", a + 0.03, e - 0.03, -0.09, 0, 0, 3.72, "kbt")
            s.block("Granite", a, e, -0.14, 0, 0, 0.62, 0.03, "b")
            s.block(STONE, a + 0.03, e - 0.03, -0.13, 0, 3.44, 3.72, 0.02, "")
            with s.near(60):                               # a cartouche hung on each pier under the arcade
                zz = SHAFT1 - 0.75
                s.block(STONE, m - u * 0.7, m + u * 0.7, -0.20, -0.10, zz - 0.5, zz + 0.45, 0.03, "")
                s.prism(STONE, [(m - u * 0.45, zz - 0.5), (m + u * 0.45, zz - 0.5), (m, zz - 1.05)], -0.17, -0.10)
                s.lathe(STONE, m, -0.20, [(0.0, zz - 0.18), (0.13, zz - 0.1), (0.16, zz), (0.13, zz + 0.1), (0.0, zz + 0.18)], 8)
    # --- the grooves of the stone storey
    if not drum:
        with s.near(70):
            for j in range(7):
                z = Z(1) + 0.38 + j * 0.42
                for a, e in piers:
                    s.box("Paint dark", a, e, -0.004, 0.0, z, z + 0.028, "k")
    return out


def hung(x, w, out=0.62):
    """A copper bay window, three floors tall, standing on brackets and roofed in lead."""
    k0, k1 = 2, 6
    z0, z1 = Z(k0) + 0.30, Z(k1) - 0.42
    f = 0.55
    plan = [(x - w / 2, 0.0), (x - w / 2 + f, -out), (x + w / 2 - f, -out), (x + w / 2, 0.0)]
    m = "Verdigris"
    for a, e in zip(plan, plan[1:]):
        l = math.dist(a, e)
        with s.turn(a[0], a[1], 0, math.degrees(math.atan2(e[1] - a[1], e[0] - a[0]))):
            n = max(1, round(l / 1.35))
            ww = (l - 0.16 * (n + 1)) / n
            hs = [(0.16 + i * (ww + 0.16), 0.16 + i * (ww + 0.16) + ww, Z(k) + 0.80, Z(k) + 2.75, 0) for k in range(k0, k1) for i in range(n)]
            s.wall(m, 0, l, z0, z1, hs)
            for h in hs:
                s.reveal(m, F._outline(*h[:4]), 0, 0.07)
                F.window(s, (h[0] + h[1]) / 2, h[2], ww, h[3] - h[2], "sash", 0, "Paint dark", c.on(3), "office", 0.07, "1/1")
            with s.near(60):
                for k in range(k0, k1):
                    for i in range(n):
                        q = F._outline(0.22 + i * (ww + 0.16), 0.10 + i * (ww + 0.16) + ww, max(z0 + 0.12, Z(k) + 0.06), Z(k) + 0.64)
                        s.ring(m, q, F._inset(q, 0.04), -0.025, -0.002, out=0.0)
    for k in range(k0, k1):
        s.sweep(m, plan, [(0, Z(k) + 0.68), (0.06, Z(k) + 0.71), (0.06, Z(k) + 0.78), (0, Z(k) + 0.80)], caps=False)
        s.sweep(m, plan, [(0, Z(k) + 2.80), (0.05, Z(k) + 2.83), (0.05, Z(k) + 2.92), (0, Z(k) + 2.95)], caps=False)
    s.sweep(m, plan, [(0, z1 - 0.10), (0.05, z1 - 0.06), (0.10, z1 + 0.10), (0.20, z1 + 0.18), (0.20, z1 + 0.27), (0, z1 + 0.32)], caps=False)
    s.sweep(m, plan, [(-0.52, z0 - 0.72), (-0.34, z0 - 0.50), (-0.12, z0 - 0.24), (0.05, z0 - 0.10), (0.05, z0), (0, z0 + 0.02)], caps=False)
    v = [(p[0], p[1], z1 + 0.32) for p in plan] + [(plan[0][0], 0.0, z1 + 0.34), (plan[1][0], 0.0, z1 + 0.52), (plan[2][0], 0.0, z1 + 0.52), (plan[3][0], 0.0, z1 + 0.34)]
    s.add("Zinc", v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)])
    for q in (x - w * 0.28, x + w * 0.28):
        s.prism(STONE, [(0, z0 - 1.0), (-0.10, z0 - 0.98), (-0.16, z0 - 0.72), (-0.40, z0 - 0.36), (-0.44, z0 - 0.12), (0, z0 - 0.12)], q - 0.13, q + 0.13, "x", ends=2)


sides = []


def side(p, q, rad=None, **k):
    d = q - p
    yaw, L = math.degrees(math.atan2(d.y, d.x)), d.length
    if rad:
        half = math.asin(min(1, L / 2 / rad)); yaw -= math.degrees(half); L = 2 * half * rad
    with s.turn(p.x, p.y, 0, yaw):
        s.bend = rad
        e = front(L, k.pop("bays")(L), drum=bool(rad), **k)
    e.update(x=p.x, y=p.y, yaw=yaw, radius=rad)
    sides.append(e)
    return e


P = 0.85
# Bell Street, in two runs so that the walk starts in a pier. The strings from across the road are tied to the piers at y 76 and y 84.
bell1 = side(b1, MID, bays=lambda L: [(0.34, 2.76), (3.46, 6.62), (7.42, L - 0.42)], copper=())
bell2 = side(MID, t0, bays=lambda L: [(0.42, 4.0), (4.85, 8.4), (9.25, 12.8), (13.65, L - 0.42)], copper=(1, 2))
north = side(t0, t1, bays=lambda L: [(0.32, L - 0.32)], shopbays=False)
stat = side(t1, p1, bays=lambda L: runs(L, P, 8), copper=(1, 3, 5))
DRUM_L = R * (math.pi - ANG)
drum = side(p1, p0, R, bays=lambda L: [(0.26, L / 2 - 0.13), (L / 2 + 0.13, L - 0.26)], shopbays=False)
lant = side(p0, b0, bays=lambda L: runs(L, P, 5), copper=(1, 3), hall=2)
south = side(b0, b1, bays=lambda L: [(0.34, L - 0.34)])

# ---- what runs round the whole building
path, tip = [], []
for e in (bell2, north, stat, drum, lant, south, bell1):
    path.append((e["x"], e["y"]))
    if e["radius"]:
        a0 = math.radians(e["yaw"])
        n = 9
        for i in range(1, n):
            q = i * e["length"] / n / R
            x, y = math.sin(q) * R, R - math.cos(q) * R
            path.append((e["x"] + x * math.cos(a0) - y * math.sin(a0), e["y"] + x * math.sin(a0) + y * math.cos(a0)))
path.append(tuple(MID))
s.sweep(STONE, path, [(0, 3.80), (0.05, 3.84), (0.05, 4.02), (0.12, 4.06), (0.14, 4.16), (0.14, 4.24), (0.0, 4.30)], caps=False)
s.sweep(STONE, path, [(0, SHAFT0 - 0.32), (0.05, SHAFT0 - 0.28), (0.07, SHAFT0 - 0.14), (0.24, SHAFT0 - 0.06), (0.28, SHAFT0), (0.28, SHAFT0 + 0.10), (0.0, SHAFT0 + 0.17)], caps=False)
s.sweep(STONE, path, [(0, SHAFT1 - 0.16), (0.06, SHAFT1 - 0.12), (0.12, SHAFT1), (0.26, SHAFT1 + 0.08), (0.28, SHAFT1 + 0.18), (0.0, SHAFT1 + 0.26)], caps=False)
CORN = [(0, H - 0.75), (0.06, H - 0.72), (0.06, H - 0.5), (0.02, H - 0.46), (0.02, H - 0.10), (0.10, H - 0.02), (0.16, H + 0.08), (0.16, H + 0.24), (0.86, H + 0.32), (0.90, H + 0.36), (0.90, H + 0.52), (0.98, H + 0.60), (1.06, H + 0.74), (1.06, H + 0.80), (0.0, H + 0.94)]
s.sweep(STONE, path, CORN, caps=False)
for x, y, yaw in F._walk(path, 1.02, 0.32):                  # blocks that carry it
    with s.near(170), s.turn(x, y, 0, yaw):
        s.prism(STONE, [(-0.10, H + 0.02), (-0.22, H - 0.02), (-0.42, H + 0.10), (-0.72, H + 0.18), (-0.76, H + 0.32), (-0.10, H + 0.32)], -0.11, 0.11, "x", ends=2)
with s.near(80):
    for x, y, yaw in F._walk(path, 0.30, 0.15):
        with s.turn(x, y, 0, yaw):
            s.box(STONE, -0.075, 0.075, -0.15, -0.02, H - 0.24, H - 0.08, "kt")
TOP = H + 0.94
ROOF = H + 0.30
# a balustrade: solid blocks over the piers, balusters between
s.sweep(STONE, path, [(-0.36, ROOF), (-0.36, TOP + 0.30)][::-1], caps=False)
s.sweep(STONE, path, [(-0.06, TOP - 0.05), (-0.06, TOP + 0.30)], caps=False)
s.sweep(STONE, path, [(-0.42, TOP + 0.30), (0.0, TOP + 0.30), (0.0, TOP + 0.36), (-0.42, TOP + 0.36)], caps=False)
s.sweep(STONE, path, [(-0.40, TOP + 0.98), (0.0, TOP + 0.98), (0.03, TOP + 1.03), (0.03, TOP + 1.12), (-0.43, TOP + 1.12), (-0.43, TOP + 1.03), (-0.40, TOP + 0.98)], caps=False)
for x, y, yaw in F._walk(path, 2.9, 0.4):
    with s.turn(x, y, 0, yaw):
        s.box(STONE, -0.30, 0.30, -0.02, 0.42, TOP + 0.34, TOP + 1.0, "tb")
for x, y, yaw in F._walk(path, 0.36, 0.18):
    with s.near(170), s.turn(x, y, 0, yaw):
        s.box(STONE, -0.075, 0.075, 0.12, 0.28, TOP + 0.34, TOP + 1.0, "tb")

# ---- the roof
foot = path[:-1]
for t_ in F._tess(foot):
    s.add("Tar roof", [(*foot[i], ROOF) for i in t_], [(0, 1, 2, -1)], off=c.off)
back = Vector((33.0, 80.0))
F.penthouse(s, 35.4, 82.0, ROOF, 4.4, 5.2, 3.0, "Brick common", kind="lift")
F.roof_tank(s, 35.6, 90.0, ROOF, 1.6, 2.9, 2.6)
F.skylight(s, 30.0, 83.0, ROOF, 2.6, 1.5, True)
F.aircon(s, 31.6, ROOF, 87.6, "roof"); F.aircon(s, 28.6, ROOF, 79.4, "roof")
F.vents(s, 24.0, 76.6, ROOF, 3, 1.4); F.vents(s, 37.0, 95.2, ROOF, 2, 0.8)
with s.turn(37.9, 86.0, 0, 90):
    F.chimney(s, 0, 0, ROOF, 2.6, 1.7, 0.7, 4, "Brick common")
F.aerial(s, 33.6, 78.6, ROOF, 3.4)
s.box("Zinc", 26.0, 27.0, 74.4, 80.2, ROOF, ROOF + 0.45, "b")

# ---- the turret: a stone base, four dials, an open lantern, a copper cap
O = HUB + IN * 0.62
q = 1.86                                                   # half its width
k = 0.62                                                   # its corners are taken off by this
OCT = [(-q + k, -q), (q - k, -q), (q, -q + k), (q, q - k), (q - k, q), (-q + k, q), (-q, q - k), (-q, -q + k)]


def ring_(scale, z):
    return [(O.x + x * scale, O.y + y * scale) for x, y in OCT]


def shell(m, prof, sides_=OCT, **kw):
    """A moulding round the turret: prof (out, z)."""
    s.sweep(m, [(O.x + x, O.y + y) for x, y in sides_], prof, closed=True, **kw)


Z0 = TOP + 0.2
Z1 = Z0 + 2.1                                              # where the clock stage starts
Z2 = Z1 + 3.9                                              # its cornice
shell(STONE, [(0.18, ROOF), (0.18, Z0 + 0.5), (0.10, Z0 + 0.6), (0.10, Z1 - 0.45), (0.16, Z1 - 0.38), (0.34, Z1 - 0.18), (0.36, Z1 - 0.02), (0.0, Z1 + 0.10)])
D = 1.36                                                   # radius of a dial
ZD = Z1 + 1.95
for yaw in (0, 90, 180, 270):
    a = math.radians(yaw)
    with s.turn(O.x + math.sin(a) * q, O.y - math.cos(a) * q, 0, yaw):
        w = q - k
        n = 28
        o = [(math.cos(t) * D, ZD + math.sin(t) * D) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        s.wall(STONE, -w, w, Z1, Z2, [], off=c.off)
        s.ring("Dressed stone", [(x * 1.16, ZD + (z - ZD) * 1.16) for x, z in o], [(x * 1.03, ZD + (z - ZD) * 1.03) for x, z in o], -0.20, -0.02, out=0.0)
        s.ring("Verdigris", [(x * 1.04, ZD + (z - ZD) * 1.04) for x, z in o], [(x * 0.95, ZD + (z - ZD) * 0.95) for x, z in o], -0.13, -0.05)
        s.prism(STONE, [(-w - 0.10, Z2 + 0.42), (w + 0.10, Z2 + 0.42), (0, Z2 + 1.12)], -0.30, 0.30, ends=2)
    with s.turn(O.x, O.y, 0, yaw + 45):
        d_ = (2 * q - k) / math.sqrt(2)
        l = k * math.sqrt(2) / 2
        s.add(STONE, [(-l, -d_, Z1), (l, -d_, Z1), (l, -d_, Z2), (-l, -d_, Z2)], ((0, 1, 2, 3),))
        s.block("Dressed stone", -l * 0.62, l * 0.62, -d_ - 0.16, -d_, Z1 + 0.08, Z2 - 0.1, 0.03, "")
        s.lathe("Dressed stone", 0, -d_ + 0.10, [(0.24, Z2 + 0.42), (0.24, Z2 + 0.60), (0.12, Z2 + 0.70), (0.20, Z2 + 1.0), (0.22, Z2 + 1.16), (0.08, Z2 + 1.40), (0.0, Z2 + 1.52)], 8)
shell(STONE, [(0, Z2 - 0.34), (0.06, Z2 - 0.30), (0.06, Z2 - 0.05), (0.30, Z2 + 0.08), (0.36, Z2 + 0.18), (0.36, Z2 + 0.32), (0.0, Z2 + 0.46)])
s.add("Zinc", [(O.x + x, O.y + y, Z2 + 0.45) for x, y in OCT], [(0, i, i + 1, -1) for i in range(1, 7)])
Z3 = Z2 + 0.45                                             # the lantern
s.lathe(STONE, O.x, O.y, [(1.50, Z3), (1.50, Z3 + 0.55), (1.40, Z3 + 0.62), (1.30, Z3 + 0.62), (0.0, Z3 + 0.62)], 16)
Z4 = Z3 + 3.2
for i in range(8):
    a = math.radians(22.5 + i * 45)
    x, y = O.x + math.cos(a) * 1.16, O.y + math.sin(a) * 1.16
    s.lathe(STONE, x, y, [(0.19, Z3 + 0.6), (0.19, Z3 + 0.72), (0.135, Z3 + 0.80), (0.125, Z4 - 0.35), (0.19, Z4 - 0.24), (0.20, Z4 - 0.05)], 8)
s.lathe(STONE, O.x, O.y, [(0.0, Z4 - 0.02), (1.00, Z4 - 0.02), (1.38, Z4 - 0.02), (1.40, Z4 + 0.22), (1.62, Z4 + 0.32), (1.64, Z4 + 0.44), (1.40, Z4 + 0.50)], 16)
s.lathe("Verdigris", O.x, O.y, [(1.46, Z4 + 0.46), (1.44, Z4 + 0.62), (1.36, Z4 + 1.05), (1.10, Z4 + 1.50), (0.70, Z4 + 1.86), (0.34, Z4 + 2.06), (0.30, Z4 + 2.40), (0.40, Z4 + 2.46), (0.38, Z4 + 2.56), (0.12, Z4 + 2.70), (0.07, Z4 + 3.4), (0.20, Z4 + 3.55), (0.18, Z4 + 3.72), (0.05, Z4 + 3.86), (0.022, Z4 + 4.4), (0.012, Z4 + 6.3), (0, Z4 + 6.32)], 16)
for i in range(16):
    a = math.radians(i * 22.5)
    s.tube("Verdigris", [(O.x + math.cos(a) * e, O.y + math.sin(a) * e, z) for e, z in ((1.46, Z4 + 0.62), (1.375, Z4 + 1.07), (1.115, Z4 + 1.52), (0.71, Z4 + 1.88))], 0.028, 4)
s.lathe("Ironwork", O.x, O.y, [(0.10, Z3 + 0.6), (0.08, Z4 - 1.0), (0.34, Z4 - 0.86), (0.34, Z4 - 0.80), (0.0, Z4 - 0.74)], 8)
s.flush("Flatiron")

dial = glow("Clock dial", (1.0, 0.50, 0.17), 1.15, "night")
flame = glow("Lantern mantle", kelvin(2350), 90, "night")
lathe([(0, 0.0), (0.20, 0.06), (0.28, 0.30), (0.26, 0.62), (0.12, 0.80), (0, 0.84)], flame, "Crown lamp", 14, loc=(O.x, O.y, Z3 + 1.05 + G))
m = F.Soup("hands"); m.m = np.array(Matrix.Translation((0, 0, G)))
for yaw in (0, 90, 180, 270):
    a = math.radians(yaw)
    with at(O.x + math.sin(a) * (q + 0.03), O.y - math.cos(a) * (q + 0.03), ZD + G, yaw):
        o = [(math.cos(t) * D, 0, math.sin(t) * D) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
        lib.mesh(o, [tuple(range(40))], dial, "Dial")
    with m.turn(O.x + math.sin(a) * (q + 0.03), O.y - math.cos(a) * (q + 0.03), 0, yaw):
        for i in range(60):                                # minutes, hours, and an inner ring
            t = math.radians(i * 6)
            big = i % 5 == 0
            w_, i0, i1 = (0.050, 0.76, 0.965) if big else (0.014, 0.90, 0.965)
            u, v = (math.sin(t), math.cos(t)), (math.cos(t), -math.sin(t))
            p_ = [(u[0] * D * e + v[0] * g, ZD + u[1] * D * e + v[1] * g) for e, g in ((i0, -w_), (i0, w_), (i1, w_), (i1, -w_))]
            if big:
                m.flat("Paint dark", p_, -0.012)
            else:
                with m.near(140):
                    m.flat("Paint dark", p_, -0.012)
        for e0, e1 in ((0.700, 0.716),):
            o1, o0 = ([(math.cos(t) * D * e, ZD + math.sin(t) * D * e) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)] for e in (e1, e0))
            m.ring("Paint dark", o1, o0, -0.012, -0.004)
        for ang, l, w0, w1, tail in ((360 * (11 + 8 / 60) / 12, 0.56, 0.085, 0.045, 0.16), (360 * 8 / 60, 0.86, 0.055, 0.022, 0.22)):
            t = math.radians(ang)
            u, v = (math.sin(t), math.cos(t)), (math.cos(t), -math.sin(t))
            p_ = [(u[0] * D * e + v[0] * g, ZD + u[1] * D * e + v[1] * g) for e, g in ((-tail, -w0 * 0.7), (0, -w0), (l * 0.8, -w0 * 1.1), (l, 0), (l * 0.8, w0 * 1.1), (0, w0), (-tail, w0 * 0.7))]
            m.prism("Paint dark", p_, -0.055, -0.03)
        m.tube("Paint dark", [(0, -0.02, ZD), (0, -0.075, ZD)], 0.10, 10, caps=True)
m.flush("Clock hands")
for yaw in (0, 90, 180, 270):
    a = math.radians(yaw)
    x, y = O.x + math.sin(a) * (q + 0.5), O.y - math.cos(a) * (q + 0.5)
    light("area", (x, y, ZD + G), (1.0, 0.70, 0.38), 130, "night", 2.0, aim=(x + math.sin(a) * 4, y - math.cos(a) * 4, ZD - 6), name="Dial light")
light("point", (O.x, O.y, Z3 + 2.35 + G), (1.0, 0.62, 0.30), 420, "night", 0.3, name="Crown light")


# ---- light thrown up the prow from the cornice of the stone storey, and under the arcade
def wash(x, y, z, yaw, watts, up=9.0):
    z += G
    a = math.radians(yaw)
    ox, oy = math.sin(a), -math.cos(a)
    light("spot", (x + ox * 0.30, y + oy * 0.30, z + 0.22), kelvin(2500), watts * 7, "night", 0.06, aim=(x + ox * 0.02, y + oy * 0.02, z + up), angle=96, blend=1.0, name="Wall washer")


u = F.Soup("washers"); u.m = np.array(Matrix.Translation((0, 0, G)))
spots = []
for e in (drum,):
    a0 = e["yaw"]
    for i in (0.16, 0.5, 0.84):
        t = i * e["length"] / R
        yaw = a0 + math.degrees(t)
        x = p1.x + (math.sin(t) * R) * math.cos(math.radians(a0)) - (R - math.cos(t) * R) * math.sin(math.radians(a0))
        y = p1.y + (math.sin(t) * R) * math.sin(math.radians(a0)) + (R - math.cos(t) * R) * math.cos(math.radians(a0))
        spots.append((x, y, SHAFT0 + 0.14, yaw, 260)); spots.append((x, y, SHAFT1 + 0.20, yaw, 170))
for e, xs in ((lant, [lant["length"] - 0.42] + [(e_[1] + n_[0]) / 2 for e_, n_ in zip(lant["bays0"], lant["bays0"][1:])] + [0.42]), (stat, [0.42] + [(e_[1] + n_[0]) / 2 for e_, n_ in zip(stat["bays0"], stat["bays0"][1:])] + [stat["length"] - 0.42]), (bell1, [bell1["length"] - 0.2]), (bell2, [4.42, 8.82])):
    a = math.radians(e["yaw"])
    for x in xs:
        spots.append((e["x"] + math.cos(a) * x, e["y"] + math.sin(a) * x, SHAFT1 + 0.20, e["yaw"], 150))
for x, y, z, yaw, w in spots:
    with u.turn(x, y, z, yaw):
        u.box("Ironwork", -0.13, 0.13, -0.29, -0.10, -0.08, 0.13, "b")
        u.quad("Curtain lit", (-0.10, -0.27, 0.135), (0.10, -0.27, 0.135), (0.10, -0.12, 0.135), (-0.10, -0.12, 0.135))
    wash(x, y, z, yaw, w)
u.flush("Washers")


# ---------------------------------------------------------------- the pavement: the diner in the prow
g = F.Soup("prow"); g.m = np.array(Matrix.Translation((0, 0, G)))
a0 = drum["yaw"]
with g.turn(p1.x, p1.y, 0, a0):
    g.bend = R
    L = drum["length"]
    ds = [(0.26, 1.28, 0.62, 3.02, 0), (1.46, L - 1.46, 0.0, 2.86, 0), (L - 1.28, L - 0.26, 0.62, 3.02, 0)]
    g.wall("Granite", 0, L, 0, 4.0, ds, cut=0.36)
    for x0, x1, z0, z1, _ in ds:
        g.reveal("Granite", F._outline(x0, x1, z0, z1), 0, 0.20, bottom=z0 > 0)
    for x0, x1, z0, z1, _ in (ds[0], ds[2]):
        n = 4
        for i in range(n):
            u0, u1 = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            g.quad("Shop glass" if "Shop glass" in MATS else "Window glass", (u0, 0.13, z0), (u1, 0.13, z0), (u1, 0.13, z1), (u0, 0.13, z1))
        for z in (z0, 2.45, z1 - 0.06):
            for i in range(n):
                u0, u1 = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
                g.box("Zinc", u0, u1, 0.08, 0.17, z, z + 0.06, "klr")
        for x in (x0, x1 - 0.05):
            g.box("Zinc", x, x + 0.05, 0.08, 0.17, z0, z1, "ktb")
        g.pane((x0 + x1) / 2, 0.62, z0 - 0.1, x1 - x0 + 0.5, z1 - z0 + 0.2, "shop", 1.6, pick=15, sill=0.3, room_w=4.2)
    F.door(g, L / 2, L - 2.92, 2.86, 0.0, "double", "Paint colour", "Zinc", 0.14, 1, True, 0.0)
    for x in (0.13, 1.37, L - 1.37, L - 0.13):
        g.block("Granite", x - 0.10, x + 0.10, -0.09, 0, 0, 3.55, 0.02, "b")
        g.block(STONE, x - 0.13, x + 0.13, -0.13, 0, 3.40, 3.68, 0.02, "")
    for i in range(12):                                    # a band of cream enamel for a fascia, following the curve
        u0, u1 = L * i / 12, L * (i + 1) / 12
        g.box("Paint colour", u0, u1, -0.05, 0, 3.10, 3.38, "klr")
        g.box("Zinc", u0, u1, -0.07, 0, 3.07, 3.10, "klr"); g.box("Zinc", u0, u1, -0.07, 0, 3.38, 3.41, "klr")
g.flush("Prow")
tip = p1.lerp(p0, 0.5)
out_yaw = math.degrees(math.atan2(-IN.x, IN.y))            # the way the prow looks
nose = HUB - IN * R
with at(nose.x, nose.y, G, math.degrees(math.atan2(-IN.y, -IN.x)) + 90):
    shops.hotel_sign("DINER", h=0.60, z=4.55, color="red", out=0.30)
    light("area", (0, -0.4, 2.9), kelvin(2700), 60, "night", 1.6, aim=(0, -2.6, 0), size_y=0.3, name="Diner light")
    light("area", (0, 0.9, 2.6), kelvin(2800), 45, "night", 0.8, aim=(0, -2.0, 0.6), name="Diner room")

# ---- the building's own hall on Lantern Street
h = F.Soup("hall"); h.m = np.array(Matrix.Translation((0, 0, G)))
bx0, bx1 = lant["bays0"][2]
with h.turn(p0.x, p0.y, 0, 0):
    x, w = (bx0 + bx1) / 2, 3.10
    o = F._outline(x - w / 2, x + w / 2, 0, 6.35, 1.55)
    h.reveal(STONE, o, 0, 0.62, bottom=False)
    a = F._over(x - w / 2, x + w / 2, 6.35, 1.55)
    h.arch(STONE, a, 0.36, -0.12, 0.0); h.arch(STONE, [(p_, z_ + 0.0) for p_, z_ in a], 0.10, -0.18, -0.10)
    for sg in (-1, 1):
        q0, q1 = sorted((x + sg * (w / 2), x + sg * (w / 2 + 0.36)))
        h.block(STONE, q0, q1, -0.12, 0, 0, 4.80, 0.02, "b"); h.block("Granite", q0 - 0.03, q1 + 0.03, -0.17, 0, 0, 0.8, 0.03, "b")
        h.block(STONE, q0 - 0.04, q1 + 0.04, -0.18, 0, 4.60, 4.82, 0.02, "")
    h.block(STONE, x - 0.22, x + 0.22, -0.30, 0, 6.28, 7.05, 0.04, "")
    y = 0.62
    F.door(h, x, w - 0.2, 2.75, 0.0, "double", "Verdigris", "Ironwork", y, 0, False, 0.0)
    h.pane(x, y + 0.15, 0.0, w - 0.1, 2.75, "stair", 1.5, pick=63, sill=0.0, room_w=4.6)   # one hall behind all the glass
    h.pane(x, y + 0.06, 3.35, w - 0.06, 3.0, "stair", 1.1, pick=60, sill=2.2, room_w=4.6)
    for sg in (-1, 1):
        h.box("Ironwork", x + sg * (w / 2 - 0.05) - 0.05, x + sg * (w / 2 - 0.05) + 0.05, y - 0.04, y + 0.1, 0, 4.8, "k")
    h.box("Verdigris", x - w / 2, x + w / 2, y - 0.10, y + 0.1, 2.75, 3.35, "k")
    F.window(h, x, 3.35, w, 3.0, "fixed", 1.5, "Ironwork", 0, "office", y, dark=True)
    for i in range(1, 6):
        t_ = math.pi * i / 6
        h.tube("Ironwork", [(x, y - 0.01, 4.80), (x + math.cos(t_) * 1.5, y - 0.01, 4.80 + math.sin(t_) * 1.5)], 0.022, 4)
    h.box("Ironwork", x - w / 2, x + w / 2, y - 0.03, y + 0.02, 4.76, 4.84, "k")
h.flush("Hall")
with at(p0.x + (bx0 + bx1) / 2, 70.7, G, 0):
    with shops.bags("Hall letters") as (bg, fine):
        shops.channel(bg, "THE FLATIRON", 0, 0.50, 2.93, 0.24, "chip:cream", "brass", 0.02)
    for sg in (-1, 1):
        F.porch(x=sg * 1.75, z=3.2, y=-0.18, out=0.30, watts=90)
    light("area", (0, 0.45, 2.7), kelvin(2700), 40, "night", 2.0, aim=(0, -1.2, 0), size_y=0.2, name="Hall light")

# ---- shops: on a wet night about one in four has somebody in it
FULL = [
    (bell1, [("barber", "closed", {}), ("camera shop", "closed", dict(sign="letters")), ("bookshop", "closed", dict(awning="green folded"))]),
    (south, [("locksmith", "open", dict(sign="neon", seed=0))]),
    (bell2, [("record shop", "open", dict(sign="neon", depth=0, seed=2)), ("tailor", "shuttered", {}), ("pawnbroker", "closed", {}), ("empty shop", "empty", dict(seed=1))]),
    (lant, [("diner", "open", dict(sign="letters", seed=2, name="DOT'S ALL NIGHT")), ("travel agent", "closed", dict(awning="navy")), ("chemist", "closed", dict(seed=2)), ("florist", "shuttered", dict(seed=4))]),
    (stat, [("hardware", "shuttered", {}), ("corner grocery", "open", dict(awning="green", seed=3)), ("liquor store", "closed", {}), ("empty shop", "empty", dict(seed=2)), ("noodle bar", "open", dict(sign="neon", depth=0, seed=1)), ("locksmith", "shuttered", dict(seed=5)), ("fishmonger", "closed", dict(seed=2)), ("diner", "open", dict(sign="painted", depth=0, seed=2, name="DOT'S ALL NIGHT"))]),
]
for e, deals in FULL:
    with at(0, 0, G):
        deal(dict(sides=[e]), deals)

# ---- the name on the roof, read from Bell Street and the harbour
with at(26.6, 73.6, G + ROOF, 0):
    shops.roof_sign("FLATIRON", h=2.3, color="teal", legs=1.9, dead=(5,))

# ---------------------------------------------------------------- the street
yaw_s = math.degrees(math.atan2(w_s.x, -w_s.y))            # nose up the hill
OUT = Vector((-w_s.y, w_s.x))
for t_, kind, paint, dy, dr in ((13.2, "sedan", (0.030, 0.045, 0.070), 0.03, 0.8), (31.2, "hatch", (0.030, 0.045, 0.070), 0.04, -1.1)):
    p_ = A + w_s * t_ + OUT * (4.0 + 1.05 + dy)
    thing(kind, p_.x, p_.y, 0.0, yaw_s + dr, paint)


def kerb(road_dir, foot_, t_, back, yaw=0.0):
    """A place on a pavement: along the front from its start, so far out from the building line."""
    o_ = Vector((road_dir.y, -road_dir.x))
    p_ = foot_ + road_dir * t_ + o_ * back
    return p_.x, p_.y


wall_yaw = lambda d: math.degrees(math.atan2(d.y, d.x))    # -Y looks out at the road
W = -w_s                                                   # Station Road's front is walked downhill
for t_, sd in ((9.0, 3), (24.0, 1)):                       # planes along Station Road
    x, y = kerb(W, T, t_, 3.25)
    with at(x, y, G, wall_yaw(W)):
        S.tree("plane" if sd == 3 else "bare", 8.0 if sd == 3 else 7.2, sd, wall=3.25)
        S.tree_grate()
x, y = kerb(W, T, 16.8, 3.2)
with at(x, y, G, wall_yaw(W) + 180):
    S.bench(1.8, True, None, 2)
for (d_, f_, t_, o_, fn) in (
        (W, T, 33.5, 3.45, lambda: S.hydrant("red")),
        (W, T, 28.3, 3.4, lambda: S.parking_meter(True)),
        (W, T, 20.4, 0.42, lambda: S.sacks(4, 2)),
        (w_l, A, 9.4, 2.62, lambda: S.bin_cast("green")),
        (w_l, A, 17.2, 2.55, lambda: S.newspaper_boxes(3, 2)),
        (w_l, A, 24.2, 2.6, lambda: S.mailbox("blue")),
        (Vector((0, 1)), B, 9.7, 2.65, lambda: S.hydrant("red")),
        (Vector((0, 1)), B, 16.9, 2.2, lambda: S.bike_rack(1, 4)),
        (Vector((0, 1)), B, 25.0, 2.6, lambda: S.bin_wire(0.9, 3))):
    x, y = kerb(d_, f_, t_, o_)
    with at(x, y, G, wall_yaw(d_) + (180 if o_ > 1 else 0)):
        fn()
x, y = A - IN * 0.4
with at(x, y, G, wall_yaw(w_l) - 60):
    S.planter("round", "shrub", 3)
for x, y in (kerb(W, T, 20.9, 0.9), kerb(w_l, A, 22.9, 0.5)):
    loose("crate", x, y)
loose("bin", *kerb(Vector((0, 1)), B, 29.3, 0.5))
S.puddle_leaves([(q_[0], q_[1], G) for q_ in (kerb(W, T, 9.6, 2.4), kerb(W, T, 24.8, 2.2), kerb(W, T, 25.6, 3.5), kerb(W, T, 8.0, 3.4))], 4)

# ---------------------------------------------------------------- where to look at it from
theatre()
shot("passage", (11.2, -6.0, 1.6), (14.2, 70.7, 19.0), 34)
shot("lantern", (-14.0, 57.5, 1.6), (18, 74, 14.0), 20)
shot("prow", (2.5, 64.5, 1.6), (14.5, 73.0, 9.5), 20)
shot("diner", (5.8, 66.2, 1.6), (13.2, 72.5, 2.9), 28)
shot("bell", (47.8, 56.0, 1.3), (37, 80, 11), 20)
shot("north", (46.0, 116.0, 1.6), (37, 94, 12), 20)
shot("station", (1.0, 78.0, 1.3), (27, 92, 8), 20)
shot("walk", (22.5, 69.2, 1.76), (12.5, 71.2, 3.0), 22)
shot("hall", (27.5, 65.0, 1.6), (25.2, 70.7, 3.6), 24)
shot("harbour", (48.0, -17.0, 1.5), (34, 71, 22), 34)
shot("above", (2, 40, 62), (27, 80, 12), 32)
shot("back", (58, 122, 52), (28, 82, 16), 34)
shot("dial", (13.5, 50, 30), (15.2, 72, 32.5), 50)
shot("top", (15.2, 60, 47), (20, 76, 28), 26)
shot("hill", (-20, 330, 60), (25, 82, 24), 60)
shot("shops1", (46, 82, 1.6), (39.8, 91, 2.4), 20)
shot("shops2", (18, 90, 1.6), (22, 80.5, 2.6), 18)
import _lamps; _lamps.night()
close({"Brick common": "Brick buff", "Neon pink": "Neon red"})
