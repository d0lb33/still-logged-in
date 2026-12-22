"""Mill Row: tall soot-dark lofts and mills shut round a cobbled court with loading docks, a footbridge over the way in, and on Harbour Street
a low garage with its roller door up and the lights on.
  tools/block.sh -m millrow"""
import math
import os
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa
import bpy
import kit as K
import facade as F
import shops
import street as S
import _brick_kit as B

b = block("millrow")
B.neighbours()
har, mill, lan, fer = (fronts(r)[0] for r in ("harbour", "mill", "lantern", "ferry"))
high = lambda n: 4 + 3.3 * (n - 1)
rng = random.Random("millrow")
south, north, east, west = (lambda x, y, z=G, a=a: at(x, y, z, a) for a in (0, 180, 90, -90))      # which way the wall at x, y looks

concrete = mat("Yard concrete", "concrete_floor_worn_001", 2.6, (0.066, 0.062, 0.056), (0.12, 0.7), coat=0.35, stain=0.55, stain_scale=0.3)
setts = bpy.data.materials["Street setts"]
CX0, CX1, CY0, CY1 = -154.8, -132.2, 16.0, 41.3                # the court, wall to wall
B.floor([([(-151.0, 16.9), (CX1 - 1.2, 16.9), (-133.9, 16.0), (-120.19, 16.0), (-120.19, 21.5), (CX1 - 1.2, 21.5), (CX1 - 1.2, 38.5), (-151.0, 38.5)], setts),
         ([(-166.81, 15.0), (CX0, 15.0), (CX0, 21.0), (-166.81, 21.0)], setts)], concrete)

# ---------------------------------------------------------------- the lofts and mills on the four streets
with har.at(32.6), B.lean():
    a = F.corner_building(14.0, 16.0, 90, 6, "loft", 4, cut=2.4, depth=14, ground="arches", side_ground="arches", ends=(5.0, True), side="Brick soot", lit=0.07, roofs=("tank", "vents", "penthouse"))
with fer.at(38.3), B.lean():
    c = F.corner_building(15.0, 17.0, 90, 5, "mill", 8, bay=3.4, cut=2.4, depth=15, ground="arches", side_ground="arches", ends=(True, 5.0), wall="Brick soot", side="Brick common", lit=0.06, hoist=True)
with mill.at(21.5), B.lean():
    e = F.building(16, 12, 5, "loft", 15, ground="arches", left=True, right=high(4), back=False, wall="Brick red", side="Brick soot", lit=0.10, fire=1, roofs=("tank", "vents"))
with mill.at(37.5), B.lean():
    f = F.corner_building(15.8, 15.0, 90, 5, "mill", 21, bay=3.4, cut=2.4, depth=12, ground="arches", side_ground="shops", ends=(high(5), high(4)), side="Brick common", lit=0.08)
with mill.at(37.5):
    B.bays(f, {(2, 0): dict(kind="empty shop", state="empty", seed=4), (2, 1): dict(kind="hardware", state="shuttered", seed=3, name="")}, dict(kind="empty shop", state="empty", seed=5, name="UMBRELLAS"))
with lan.at(15.0), B.lean():
    g = F.building(17.6, 12, 4, "loft", 27, ground="garage", left=high(4), right=high(4), back=False, side="Brick soot", lit=0.12)
with lan.at(32.6), B.lean():
    h = F.corner_building(14.0, 15.0, 90, 5, "loft", 33, cut=2.4, depth=12, ground="shops", side_ground="arches", ends=(high(4), True), wall="Brick red", side="Brick common", lit=0.05, fire=1)
with lan.at(32.6):
    B.bays(h, {}, dict(kind="hardware", state="shuttered", seed=2))
with fer.at(15.0), B.lean():
    i_ = F.building(17.3, 12, 4, "mill", 40, bay=3.4, ground="arches", left=high(4), right=True, back=False, wall="Brick soot", side="Brick soot", lit=0.05, hoist=True)
B.report("shells")


# ---------------------------------------------------------------- the court's own walls, with the big lights and the doors where things went in and out
def yard_wall(L, floors, bays, doors, lit=0.1, wall="Brick soot", up=0.0, seed=1, w=2.5, h=2.1):
    """doors: {bay: (kind, width, height, sill)}; kinds roller, open, plank, steel."""
    s = F.Soup(f"court{seed}"); s.rng = random.Random(seed)
    r = s.rng; bw = L / bays
    top = high(floors) + 0.05
    holes = []
    for k, (kind, dw, dh, sill) in doors.items():
        x = (k + 0.5) * bw
        holes.append((x - dw / 2, x + dw / 2, sill, sill + dh))
    deal = lambda: r.choice((0.9, 1.4, 1.0)) if r.random() < lit else 0.0
    st = [dict(z0=0, z1=4.0, w=w, h=1.5, sill=1.95, rise=0.0, lit=[deal() for _ in range(bays)], skip=tuple(doors))]
    for q in range(1, floors):
        z = high(q)
        st.append(dict(z0=z, z1=min(top, z + 3.3) if q < floors - 1 else top, w=w, h=h, sill=0.72, rise=0.20, lit=[deal() for _ in range(bays)]))
    mids = B.works(s, L, st, bays, wall=wall, pier=(0.55, 0.12), base=0.6, holes=holes)
    for (k, (kind, dw, dh, sill)), o in zip(doors.items(), holes):
        x = mids[k]
        s.reveal(wall, F._outline(*o), 0, 0.30, bottom=False)
        s.block("Dressed stone", o[0] - 0.2, o[1] + 0.2, -0.04, 0.05, o[3], o[3] + 0.30, 0.014)
        if kind == "roller":
            B.roller(s, x, dw - 0.02, dh - 0.42, sill, 0.0, 0.26)
        elif kind == "plank":
            F.door(s, x, dw, dh, sill, "loading", "Paint colour", "Paint dark", 0.22, 0, False, 0.0)
        else:
            F.door(s, x, dw, dh, sill, "steel", "Paint dark", "Paint dark", 0.2, 0, False, 0.0 if sill else 0.12)
    s.flush("Court")
    return mids


H1 = 1.05
with south(-152.8, CY1), B.lean():
    gm = yard_wall(17.6, 4, 5, {0: ("steel", 1.1, 2.3, H1), 1: ("roller", 2.7, 2.95, H1), 3: ("roller", 2.7, 2.95, H1)}, 0.22, seed=5)
with south(-152.8, CY1):
    B.dock(17.0, H1, 2.2, "right", bumpers=(gm[1], gm[3]))
    B.canopy(15.8, 3.0, 4.35, rods=4)
    for x in (gm[1], gm[3]):
        B.tube_lamp(x, 4.0, 1.3, 150)
    F.downpipe(17.35, 0, 13.6)
with west(CX1, 37.5), B.lean():
    em = yard_wall(16.0, 5, 4, {0: ("roller", 2.8, 3.1, 0.0), 2: ("steel", 1.1, 2.3, 0.0)}, 0.08, "Brick common", seed=6)
with west(CX1, 37.5):
    B.well_lamp(em[2], 3.35, "warm", 260, out=0.6)
    B.well_lamp(em[0], 4.3, "warm", 200, out=0.7)
    F.downpipe(15.7, 0, 16.8)
    B.meters(5.4, 1.0, 1)
with west(CX1, 37.5), B.lean():
    F.fire_escape(em[1] + 2.0, 7.3, 4, 4.0)
with east(CX0, 21.0), B.lean():
    im = yard_wall(17.3, 4, 5, {1: ("plank", 2.0, 2.7, 0.0), 3: ("roller", 2.7, 3.0, 0.0)}, 0.05, seed=7)
with east(CX0, 21.0):
    B.well_lamp(im[1], 3.4, "cold", 150, out=0.7)
    F.downpipe(0.3, 0, 13.6)
    s = F.Soup("beam")                                         # the hoist over the loading doors
    s.box("Ironwork", im[1] - 0.07, im[1] + 0.07, -1.5, 0.0, 12.4, 12.62, "k")
    s.tube("Ironwork", [(im[1], -1.3, 12.4), (im[1], -1.3, 6.4)], 0.012, 4)
    s.lathe("Ironwork", im[1], -1.3, [(0.0, 6.05), (0.09, 6.12), (0.10, 6.3), (0.03, 6.45)], 8)
    s.flush("Hoist")

# ---------------------------------------------------------------- the way in from Mill Street: a gate, its name, a bridge from loft to loft
with mill.at(16.0):
    s = F.Soup("way")
    for x in (0.0, 5.02):
        s.box("Granite", x, x + 0.48, 0.1, 0.62, 0, 1.1, "b"); s.box("Brick soot", x, x + 0.48, 0.12, 0.60, 1.1, 4.35, "tb"); s.box("Dressed stone", x - 0.05, x + 0.53, 0.06, 0.66, 4.35, 4.52, "")
    s.box("Ironwork", 0.0, 5.5, 0.30, 0.42, 4.52, 4.80, ""); s.box("Ironwork", 0.0, 5.5, 0.30, 0.42, 5.52, 5.58, "")
    s.flush("Way in")
    with shops.bags("Way letters") as (q, _):
        shops.channel(q, "MILL ROW", 2.75, 0.30, 4.84, 0.60, "chip:cream", "steel", 0.05, fit=4.6)
    shops.gooseneck(1.5, 5.62); shops.gooseneck(4.0, 5.62)
    F.gate(4.5, 3.2, 2.75, 0.34, "iron", open_=78)
    s = F.Soup("bridge")
    for y, yaw, x in ((2.6, 0, 0.0), (5.4, 180, 5.5)):
        with s.turn(x, y, 0, yaw):
            s.wall("Corrugated", 0, 5.5, 8.0, 10.9, [(0.5, 5.0, 8.95, 10.35, 0)])
            s.reveal("Paint dark", F._outline(0.5, 5.0, 8.95, 10.35), 0, 0.12)
            B.bigwindow(s, 2.75, 8.95, 4.5, 1.4, 0.08, room=0.0, vent=False)
            s.box("Ironwork", 0, 5.5, -0.06, 0.1, 7.72, 8.0, ""); s.box("Ironwork", 0, 5.5, -0.08, 0.02, 10.88, 11.02, "")
    s.box("Old timber", 0, 5.5, 2.6, 5.4, 7.80, 7.99, "tlrfk")
    s.prism("Zinc", [(2.45, 11.0), (4.0, 11.55), (5.55, 11.0)], 0, 5.5, "x", ends=False)
    s.flush("Bridge")
    B.bulb(2.75, 4.0, 6.7, 1.05, 110, shade=True)
with north(-120.9, 16.0):                                      # the loft's blank side along the way in
    with at(4.2, -0.012, 0):
        shops.flyposter_patch(2.6, 1.9, 0.5, seed=6)
    F.downpipe(8.8, 0, 20.2)

# ---------------------------------------------------------------- the other way in, from Ferry Road
with fer.at(32.3):
    F.wall_strip(6.0, 3.0, "Brick soot", gaps=[(1.0, 5.0)])
    F.gate(3.8, 2.8, 3.0, 0.15, "sheet", open_=80)
with north(-153.5, 15.0):
    B.tube_lamp(5.5, 3.5, 1.2, 60)
with north(-134.2, 16.0):                                      # over the garage's back door, for whoever puts the bins out
    B.well_lamp(1.85, 3.0, "warm", 200, out=0.6)
with fer.at(24.0):
    B.well_lamp(0, 4.05, "warm", 110, out=0.7)

# ---------------------------------------------------------------- old adverts high on the two walls over the garage
with east(-149.8, 0.0):
    with at(7.2, 0, 0):
        shops.painted_wall_ad("tires", 7.4, 8.6)
with west(-134.2, 13.7):
    with at(6.6, 0, 0):
        shops.painted_wall_ad("soap", 7.4, 9.6)

for x, y, ax in ((-145.6, 7.2, -149.7), (-138.6, 7.1, -134.3)):      # each with a lamp the paint firm still pays for
    B.flood((x, y, G + 5.6), (ax, y, G + 11.0), watts=230 if ax < -145 else 260)

def smooth(pts, n=5):
    """A lead lies in curves: the points, joined by a Catmull-Rom line that never dips under the floor."""
    q = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n):
            t = k / n; out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(3)))
    return [(x, y, max(z, 0.010)) for x, y, z in out + [pts[-1]]]


# ---------------------------------------------------------------- the garage
W, D, TOP = 15.6, 16.0, 6.1
with har.at(17.0):
    s = F.Soup("garage")
    doors = [(4.0, 9.4, 0.0, 4.15), (10.6, 14.4, 0.0, 3.6), (0.75, 2.05, 0.0, 2.6), (2.35, 3.45, 1.05, 2.6)]
    s.wall("Brick red", 0, W, 0, TOP, [q + (0,) for q in doors])
    for q in doors:
        s.reveal("Brick red", F._outline(*q), 0, 0.34, bottom=q[2] > 0)
    for x in (0.0, 3.62, 9.62, W - 0.5):
        s.box("Brick red", x, x + 0.5 if x != 9.62 else x + 0.76, -0.12, 0, 0, TOP, "kb"); s.box("Dressed stone", x - 0.05, (x + 0.5 if x != 9.62 else x + 0.76) + 0.05, -0.18, 0.02, TOP, TOP + 0.18, "k")
    s.box("Dressed stone", 0, W, -0.09, 0.0, 4.55, 4.72, "k")
    F.parapet(s, [(0, 0), (W, 0)], TOP, TOP + 0.55, "Brick red", "Dressed stone", 0.34, roof=5.6)
    for q in ((3.85, 9.55, 4.15), (10.45, 14.55, 3.6)):
        s.box("Ironwork", q[0], q[1], -0.03, 0.12, q[2], q[2] + 0.28, "k")
    B.roller(s, 6.7, 5.36, 4.15 - 0.42, 0, 0.94, 0.33)
    B.roller(s, 12.5, 3.76, 3.6 - 0.42, 0, 0.0, 0.33)
    F.door(s, 1.4, 1.3, 2.6, 0, "glazed", "Paint colour", "Paint dark", 0.2, None, True, 0.10)
    F.window(s, 2.9, 1.05, 1.1, 1.55, "fixed", frame="Paint dark", depth=0.18)
    s.flush("Garage")
    # the back, to the court
    s = F.Soup("garage back")
    with s.turn(W, D, 0, 180):
        mids = B.works(s, W, [dict(z0=0, z1=5.65, w=2.6, h=2.1, sill=2.5, rise=0.2, lit=None, skip=(0,), lintel=False)], 4, wall="Brick common", pier=(0.5, 0.12), holes=[(1.3, 2.4, 0, 2.3)], base=0.5)
        s.reveal("Brick common", F._outline(1.3, 2.4, 0, 2.3), 0, 0.25, bottom=False)
        F.door(s, 1.85, 1.1, 2.3, 0, "steel", "Paint dark", "Paint dark", 0.2, 0, False, 0.1)
        F.parapet(s, [(0, 0), (W, 0)], 5.65, 6.1, "Brick common", "Concrete", 0.3, roof=5.6)
    s.quad("Tar roof", (0, 0.3, 5.6), (W, 0.3, 5.6), (W, D - 0.3, 5.6), (0, D - 0.3, 5.6))
    F.skylight(s, 4.6, 8.5, 5.6, 2.2, 1.4, lit=True); F.skylight(s, 10.6, 8.5, 5.6, 2.2, 1.4, lit=True); F.vents(s, 13.2, 12.0, 5.6)
    # inside: whitewashed brick over a dark dado, iron trusses, a tin ceiling
    z1 = 5.25
    s.flush("Garage top")
    with near(70):
        r = F.Soup("garage room")
        dado = 1.35
        in_ = lambda m, a_, b_, z0, z_: r.quad(m, (*a_, z0), (*b_, z0), (*b_, z_), (*a_, z_))
        for p, q in (((0.28, 0.35), (0.28, D - 0.31)), ((W - 0.28, D - 0.31), (W - 0.28, 0.35))):
            in_("Paint dark", p, q, 0, dado); in_("Stucco cream", p, q, dado, z1)
        with r.turn(0.28, D - 0.31, 0, 0):                      # the back wall, with holes for its windows and its door
            L = W - 0.56
            xs = [W - x - 0.28 for x in mids]
            hs = [(x - 1.3, x + 1.3, 2.5, 4.6, 0) for k, x in enumerate(xs) if k > 0] + [(W - 2.4 - 0.28, W - 1.3 - 0.28, 0, 2.3, 0)]
            r.wall("Stucco cream", 0, L, 0, z1, hs)
            r.box("Paint dark", 0, L - 2.4, -0.004, 0, 0, dado, "klrtb")
        with r.turn(W, 0.35, 0, 180):
            r.wall("Stucco cream", 0.28, W - 0.28, 0, z1, [(W - q[1], W - q[0], q[2], q[3], 0) for q in doors])
        r.quad("Zinc", (0.28, D - 0.31, z1), (W - 0.28, D - 0.31, z1), (W - 0.28, 0.35, z1), (0.28, 0.35, z1))
        for y in (3.2, 6.6, 10.0, 13.4):                        # trusses
            r.box("Ironwork", 0.3, W - 0.3, y - 0.06, y + 0.06, 5.02, 5.2, "lr"); r.box("Ironwork", 0.3, W - 0.3, y - 0.05, y + 0.05, 4.42, 4.50, "lr")
            n = 14; xs = [0.4 + (W - 0.8) * k / n for k in range(n + 1)]
            for k in range(n):
                r.tube("Ironwork", [(xs[k], y, 4.46 if k % 2 else 5.05), (xs[k + 1], y, 5.05 if k % 2 else 4.46)], 0.025, 4)
        # the office in the corner: half glazed, dark but for its desk lamp
        r.box("Paint dark", 0.28, 3.55, 3.55, 3.63, 0, 1.0, ""); r.box("Paint dark", 0.28, 3.55, 3.55, 3.63, 2.5, 2.62, "")
        r.box("Paint dark", 3.47, 3.55, 0.35, 3.55, 0, 1.0, ""); r.box("Paint dark", 3.47, 3.55, 0.35, 3.55, 2.5, 2.62, "")
        for x in (0.30, 1.35, 2.4, 3.47):
            r.box("Paint dark", x, x + 0.07, 3.555, 3.625, 1.0, 2.5, "tb")
        for y in (1.4, 2.5):
            r.box("Paint dark", 3.475, 3.545, y, y + 0.07, 1.0, 2.5, "tb")
        r.quad("Window glass", (3.51, 0.35, 1.0), (3.51, 3.55, 1.0), (3.51, 3.55, 2.5), (3.51, 0.35, 2.5))
        r.quad("Tar roof", (0.28, 0.35, 2.62), (3.55, 0.35, 2.62), (3.55, 3.63, 2.62), (0.28, 3.63, 2.62))
        r.box("Old timber", 0.35, 1.9, 2.7, 3.45, 0.70, 0.75, ""); r.box("Old timber", 0.38, 0.8, 2.75, 3.4, 0, 0.70, "t"); r.box("Old timber", 1.5, 1.86, 2.75, 3.4, 0, 0.70, "t")
        r.box("Paint cream", 0.7, 1.0, 2.9, 3.1, 0.75, 0.80, "b"); r.box("Paint cream", 1.2, 1.42, 2.85, 3.15, 0.75, 0.78, "b")
        # two-post lift, with a car on it
        LX, LY = 6.7, 7.0
        for q in (-1, 1):
            x = LX + q * 1.62
            r.box("Paint colour", x - 0.16, x + 0.16, LY - 0.18, LY + 0.18, 0.03, 3.55, "b"); r.box("Ironwork", x - 0.32, x + 0.32, LY - 0.42, LY + 0.42, 0, 0.035, "b")
            r.box("Ironwork", x - q * 0.20 - 0.09, x - q * 0.20 + 0.09, LY - 0.2, LY + 0.2, 1.42, 1.98, "")
            for e_ in (-1, 1):                                   # the arms, swung in under the sills
                p0, p1 = (x - q * 0.22, LY + e_ * 0.12), (LX + q * 0.72, LY + e_ * 1.05)
                r.tube("Paint colour", [(*p0, 1.50), (*p1, 1.50)], 0.055, 4); r.lathe("Ironwork", p1[0], p1[1], [(0.0, 1.50), (0.075, 1.50), (0.075, 1.60), (0.0, 1.61)], 8)
            r.tube(B.m("rubber"), [(x, LY - 0.19, 1.2), (x, LY - 0.26, 0.9), (x + q * 0.3, LY - 0.3, 0.05), (x + q * 0.9, LY - 0.5, 0.02)], 0.014, 4)
        r.box("Paint colour", LX - 1.62, LX + 1.62, LY - 0.12, LY + 0.12, 3.55, 3.72, "")
        # bench along the back, vice, drawers, the board of tools over it
        by = D - 0.31
        r.box("Old timber", 1.0, 7.6, by - 0.72, by, 0.86, 0.94, "k")
        for x in (1.05, 2.7, 4.3, 5.9, 7.45):
            r.box("Old timber", x, x + 0.10, by - 0.68, by - 0.58, 0, 0.86, "tb")
        r.box("Old timber", 1.05, 7.55, by - 0.66, by - 0.06, 0.22, 0.26, "")
        r.box("Ironwork", 2.0, 2.16, by - 0.86, by - 0.40, 0.98, 1.06, ""); r.box("Ironwork", 1.95, 2.21, by - 0.72, by - 0.64, 1.0, 1.14, ""); r.box("Ironwork", 1.95, 2.21, by - 0.90, by - 0.84, 1.0, 1.14, ""); r.box("Ironwork", 2.0, 2.16, by - 0.62, by - 0.42, 0.94, 1.0, "")
        r.tube("Zinc", [(2.08, by - 0.96, 0.90), (2.08, by - 0.96, 1.14)], 0.010, 5)
        for k, x in enumerate((2.9, 3.5, 4.9, 5.3, 6.4, 6.9)):
            c_ = ("Stucco red", "Paint cream", "Zinc", "Verdigris", "Paint colour", "Stucco red")[k]
            if k % 2:
                r.lathe(c_, x, by - 0.4, [(0.0, 0.94), (0.075, 0.94), (0.075, 1.14), (0.06, 1.16), (0.0, 1.16)], 10)
            else:
                r.box(c_, x - 0.22, x + 0.22, by - 0.5, by - 0.28, 0.94, 1.14, "b"); r.tube("Zinc", [(x - 0.12, by - 0.39, 1.14), (x - 0.12, by - 0.39, 1.21), (x + 0.12, by - 0.39, 1.21), (x + 0.12, by - 0.39, 1.14)], 0.008, 4)
        # the red chest on castors
        cx, cy = 9.1, 9.2
        r.box("Stucco red", cx - 0.36, cx + 0.36, cy - 0.24, cy + 0.24, 0.12, 0.98, ""); r.box("Stucco red", cx - 0.33, cx + 0.33, cy - 0.21, cy + 0.21, 0.98, 1.34, "b")
        for k in range(6):
            r.box("Zinc", cx - 0.30, cx + 0.30, cy - 0.262, cy - 0.24, 0.24 + 0.125 * k, 0.262 + 0.125 * k, "k")
        for p in ((-0.3, -0.18), (0.3, -0.18), (-0.3, 0.18), (0.3, 0.18)):
            r.lathe(B.m("rubber"), cx + p[0], cy + p[1], [(0.0, 0.0), (0.05, 0.02), (0.05, 0.10), (0.0, 0.12)], 7)
        # tyres: a rack on the right wall and a stack on the floor
        def tyre(x, y, z):
            r.lathe(B.m("rubber"), x, y, [(0.19, z + 0.15), (0.19, z + 0.03), (0.22, z), (0.29, z), (0.31, z + 0.03), (0.31, z + 0.15), (0.29, z + 0.18), (0.22, z + 0.18), (0.19, z + 0.15)], 14)
        for k in range(5):
            tyre(13.9 + rng.uniform(-0.03, 0.03), 4.4 + rng.uniform(-0.03, 0.03), 0.185 * k)
        for k in range(3):
            tyre(14.55, 5.3 + rng.uniform(-0.02, 0.02), 0.185 * k)
        for z in (1.5, 2.6):
            for y in (6.5, 9.3):
                r.box("Ironwork", 14.55, 15.3, y, y + 0.05, z - 0.06, z, "")
            for y in (14.75, 15.12):
                r.tube("Ironwork", [(y, 6.4, z), (y, 9.45, z)], 0.02, 5)
        # standing on edge along the racks, each a ring about the y axis
        def ring(x, y, z, R=0.31, w=0.18, n=14):
            v, f_ = [], []
            prof = [(R - 0.11, -w / 2 + 0.02), (R - 0.02, -w / 2), (R, -w / 2 + 0.03), (R, w / 2 - 0.03), (R - 0.02, w / 2), (R - 0.11, w / 2 - 0.02)]
            for k in range(n):
                t = 2 * math.pi * k / n
                v += [(x + q * math.cos(t), y + e_, z + q * math.sin(t)) for q, e_ in prof]
            m_ = len(prof)
            f_ = [(k * m_ + j, k * m_ + (j + 1) % m_, (k + 1) % n * m_ + (j + 1) % m_, (k + 1) % n * m_ + j) for k in range(n) for j in range(m_)]
            r.add(B.m("rubber"), v, f_)
        for z in (1.5, 2.6):
            for k in range(11 if z < 2 else 8):
                ring(14.94, 6.75 + 0.235 * k + rng.uniform(0, 0.02), z + 0.27)
        # drums, an air compressor, jack, hose
        for x, y, c_ in ((13.6, 14.6, "Verdigris"), (14.3, 14.75, "Stucco red"), (14.0, 14.0, "Zinc")):
            r.lathe(c_, x, y, [(0.27, 0.0), (0.29, 0.02), (0.285, 0.28), (0.297, 0.30), (0.285, 0.32), (0.285, 0.57), (0.297, 0.59), (0.285, 0.61), (0.29, 0.86), (0.27, 0.88), (0.27, 0.86), (0.0, 0.85)], 14)
        r.lathe("Paint colour", 11.4, 14.9, [(0.0, 0.18), (0.18, 0.20), (0.24, 0.30), (0.24, 1.35), (0.18, 1.46), (0.0, 1.48)], 14)
        r.box("Ironwork", 11.15, 11.65, 14.65, 15.15, 0.05, 0.10, "b"); r.box("Zinc", 11.2, 11.6, 14.72, 15.05, 1.48, 1.78, "b"); r.tube(B.m("rubber"), smooth([(11.4, 14.66, 1.3), (11.1, 14.3, 0.6), (10.6, 13.6, 0.03), (9.9, 13.2, 0.016), (9.4, 13.6, 0.016), (9.8, 14.1, 0.016), (10.5, 13.8, 0.016)], 4), 0.014, 5)
        with r.turn(4.9, 4.4, 0, 14):                           # trolley jack: side plates, four wheels, the arm and its saddle, a bar standing up in its socket
            for q in (-0.13, 0.09):
                r.prism("Stucco red", [(-0.34, 0.05), (0.34, 0.05), (0.34, 0.12), (0.10, 0.17), (-0.34, 0.15)], q, q + 0.04, "x", ends=True)
            r.box("Ironwork", -0.09, 0.09, -0.02, 0.30, 0.06, 0.13, ""); r.prism("Stucco red", [(-0.05, 0.10), (-0.02, 0.16), (-0.32, 0.22), (-0.34, 0.17)], -0.05, 0.05, "x", ends=True)
            r.lathe("Zinc", 0, -0.33, [(0.0, 0.20), (0.055, 0.20), (0.06, 0.235), (0.0, 0.23)], 10)
            for x in (-0.17, 0.13):
                for y in (-0.28, 0.28):
                    r.tube("Ironwork", [(x, y, 0.045), (x + 0.04, y, 0.045)], 0.045, 8)
            r.tube("Zinc", [(0, 0.27, 0.12), (0, 0.42, 0.62), (0, 0.45, 0.98)], 0.014, 6); r.tube(B.m("rubber"), [(0, 0.438, 0.84), (0, 0.45, 0.99)], 0.019, 6)
        # an engine on a stand, waiting
        ex, ey = 11.0, 10.6
        r.box("Ironwork", ex - 0.32, ex + 0.32, ey - 0.42, ey + 0.36, 0.72, 1.16, ""); r.box("Zinc", ex - 0.22, ex + 0.22, ey - 0.38, ey + 0.3, 1.16, 1.32, "b"); r.box("Ironwork", ex - 0.18, ex + 0.18, ey - 0.3, ey + 0.2, 0.48, 0.72, "t")
        for k in range(4):
            r.tube("Zinc", [(ex + 0.22, ey - 0.3 + 0.18 * k, 1.22), (ex + 0.42, ey - 0.3 + 0.18 * k, 1.18), (ex + 0.46, ey - 0.3 + 0.18 * k, 0.95)], 0.03, 6)
        r.lathe("Zinc", ex, ey, [(0.0, 1.32), (0.17, 1.32), (0.17, 1.42), (0.0, 1.44)], 12)
        for q in (-0.35, 0.35):
            r.box("Ironwork", ex + q - 0.03, ex + q + 0.03, ey - 0.7, ey + 0.6, 0.05, 0.11, "")
        r.box("Ironwork", ex - 0.05, ex + 0.05, ey + 0.45, ey + 0.55, 0.11, 1.0, ""); r.box("Ironwork", ex - 0.06, ex + 0.06, ey + 0.36, ey + 0.5, 0.9, 1.0, "")
        r.box("Old timber", 7.9, 8.5, 5.2, 6.2, 0.05, 0.08, ""); r.box("Paint cream", 5.6, 6.4, 6.6, 7.2, 0.002, 0.10, "b"); r.box("Tar roof", 5.65, 6.35, 6.65, 7.15, 0.101, 0.102, "b")       # creeper, drip tray
        with r.near(45):                                       # what thirty years of sumps have left on the floor
            for x, y, a_, b_, seed in ((6.7, 7.4, 1.15, 1.7, 1), (6.2, 3.0, 0.5, 0.8, 2), (11.1, 10.2, 0.8, 0.9, 3), (12.4, 4.6, 0.9, 0.6, 4), (8.4, 12.6, 0.7, 0.4, 5), (12.6, 13.2, 0.6, 1.0, 6)):
                q = random.Random(seed); n = 22; k_ = [q.uniform(0.72, 1.12) for _ in range(n)]; k_ = [(k_[i - 1] + 2 * k_[i] + k_[(i + 1) % n]) / 4 for i in range(n)]
                r.prism("Tar roof", [(x + a_ * k_[i] * math.cos(2 * math.pi * i / n), y + b_ * k_[i] * math.sin(2 * math.pi * i / n)) for i in range(n)], 0.0, 0.004, "z", ends=2)
        for x, y, z in ((9.35, 3.4, 0.0), (9.35, 3.4, 0.185), (9.35, 3.4, 0.37), (3.95, 5.2, 0.0), (3.95, 5.2, 0.185)):
            tyre(x + rng.uniform(-0.04, 0.04), y + rng.uniform(-0.04, 0.04), z)
        # an engine crane by the racks: box legs on castors, a braced mast, a ram, a boom with its chain; a broom
        with r.turn(12.0, 7.0, 0, 62):
            for q in (-1, 1):
                r.box("Stucco red", q * 0.36 - 0.035, q * 0.36 + 0.035, -1.35, 0.12, 0.13, 0.21, "")
                for y in (-1.27, 0.04):
                    r.box("Ironwork", q * 0.36 - 0.045, q * 0.36 + 0.045, y - 0.04, y + 0.04, 0.10, 0.13, ""); r.tube("Ironwork", [(q * 0.36 - 0.02, y, 0.05), (q * 0.36 + 0.02, y, 0.05)], 0.05, 9)
            r.box("Stucco red", -0.40, 0.40, 0.0, 0.10, 0.21, 0.30, ""); r.box("Stucco red", -0.05, 0.05, 0.0, 0.10, 0.30, 1.52, "b")
            for q in (-1, 1):                                   # stays from the mast to the legs
                r.tube("Stucco red", [(q * 0.05, 0.05, 1.0), (q * 0.36, 0.05, 0.25)], 0.022, 5)
                r.prism("Stucco red", [(-0.03, 1.44), (0.13, 1.44), (0.13, 1.66), (-0.03, 1.66)], q * 0.058 - 0.006, q * 0.058 + 0.006, "x", ends=True)
            r.prism("Stucco red", [(0.12, 1.53), (0.12, 1.63), (-1.10, 1.90), (-1.10, 1.82)], -0.045, 0.045, "x", ends=True)
            r.tube("Ironwork", [(0, -0.05, 0.62), (0, -0.30, 1.15)], 0.038, 8); r.tube("Zinc", [(0, -0.30, 1.15), (0, -0.50, 1.62)], 0.020, 6)
            r.tube("Ironwork", [(0, -1.05, 1.83), (0, -1.05, 1.32)], 0.010, 4); r.tube("Ironwork", [(0, -1.05, 1.32), (0.045, -1.05, 1.27), (0.03, -1.05, 1.20), (-0.03, -1.05, 1.21)], 0.011, 5)
        r.tube("Old timber", [(0.62, 6.4, 0.10), (0.36, 6.4, 1.45)], 0.013, 5); r.box("Old timber", 0.55, 0.69, 6.17, 6.63, 0.0, 0.10, "")
        r.flush("Garage room")
        with shops.bags("Garage pictures") as (q, fine):
            for x in (3.4, 5.15):
                q.box(x, by - 0.012, 1.45, 1.55, 0.02, 0.95, "timber"); q.pic("tools", x, by - 0.026, 1.48, 1.48, 0.88)
            q.pic("tins", 6.95, by - 0.30, 1.55, 1.0, 0.36); q.box(6.95, by - 0.15, 1.51, 1.05, 0.30, 0.03, "timber")
            # the calendar: a boat, a block of days, a nail
            q.pic("poster.pier", 8.15, by - 0.010, 1.62, 0.42, 0.40); q.box(8.15, by - 0.006, 1.22, 0.42, 0.008, 0.40, "chip:white")
            for i in range(5):
                for j in range(7):
                    q.box(8.15 - 0.165 + 0.055 * j, by - 0.0115, 1.50 - 0.058 * i, 0.030, 0.002, 0.030, "chip:red" if j == 6 else "chip:charcoal")
            q.rod((8.15, by - 0.02, 2.03), (8.15, by, 2.03), 0.004, "steel", 4)
            q.pic("sign.deliveries", 13.2, by - 0.012, 1.7, 0.4, 0.5)
    with near(90):
        thing("sedan", LX, LY, 1.61, 180)
    for x, y in ((6.7, 3.6), (6.7, 10.4), (11.6, 4.8), (12.3, 10.6), (3.2, 13.4)):      # tubes on chains
        with at(x, y, 0):
            q = F.Soup(f"strip{x}{y}")
            q.box("Paint cream", -0.75, 0.75, -0.09, 0.09, 4.10, 4.17, ""); q.tube(B.m("cold"), [(-0.70, 0, 4.07), (0.70, 0, 4.07)], 0.018, 6)
            for k in (-0.6, 0.6):
                q.tube("Ironwork", [(k, 0, 4.17), (k, 0, 4.45)], 0.006, 3)
            q.flush("Strip")
            light("area", (0, 0, 4.03), (1.0, 0.95, 0.84) if x != 3.2 else B.WARM, 620, "night", 1.4, aim=(0, 0, 0), size_y=0.1, name="Garage tube")
    with near(60):                                             # the lead lamp hooked under the sill of the car
        q = F.Soup("lead lamp"); q.tube(B.m("rubber"), smooth([(5.9, 6.0, 1.50), (5.88, 5.9, 0.7), (5.7, 5.7, 0.02), (4.9, 5.5, 0.012), (4.5, 6.6, 0.012), (4.55, 8.6, 0.012), (4.2, 11.5, 0.012), (4.4, 15.2, 0.012)]), 0.008, 4)
        q.tube("Ironwork", [(5.9, 6.0, 1.56), (5.9, 6.0, 1.38)], 0.020, 6); q.lathe(B.m("mantle"), 5.9, 6.0, [(0.0, 1.24), (0.03, 1.26), (0.035, 1.32), (0.018, 1.38)], 8); q.flush("Lead lamp")
    light("point", (5.9, 6.0, 1.18), B.WARM, 260, "night", 0.05, name="Lead lamp")
    light("point", (1.0, 3.0, 1.35), B.WARM, 120, "night", 0.08, name="Office lamp")
    with at(6.7, 0, 0):
        shops.box_sign("TULLY MOTOR REPAIRS", 5.4, 0.60, 4.92, "warm", "black")
    with at(12.5, 0, 0):
        shops.neon_sign("TIRES", 0.42, 4.98, "red", dead=(2,))
    with at(1.4, 0, 0):
        shops.gooseneck(0.0, 3.6)

# ---------------------------------------------------------------- what stands in the court
def goods(x, y, z, seed):
    r_ = random.Random(seed); s = F.Soup(f"goods{seed}")
    for k in range(3):
        w, d, h_ = r_.uniform(0.6, 1.0), r_.uniform(0.5, 0.8), r_.uniform(0.5, 0.9)
        with s.turn(k * 0.95, r_.uniform(-0.1, 0.1), 0, r_.uniform(-9, 9)):
            s.box("Old timber", -w / 2, w / 2, -d / 2, d / 2, 0, h_, "b")
            for q in (-1, 1):
                s.box("Old timber", q * (w / 2 - 0.05) - 0.05, q * (w / 2 - 0.05) + 0.05, -d / 2 - 0.02, d / 2 + 0.02, 0, h_ + 0.02, "b")
    with at(x, y, z):
        s.flush("Goods")


with near(80):
    goods(-141.6, 40.2, G + H1, 1); goods(-148.0, 40.4, G + H1, 2)
    with at(-144.6, 40.4, G + H1, 8):
        S.pallets(3, 1)
    with at(-135.0, 24.0, G, 92):
        S.skip("orange")
    with at(-133.4, 20.6 + 8.2, G, 88):
        S.sacks(4, 5)
    with at(-153.6, 36.6, G, 90):
        S.dumpster("green", 0.7)
    with at(-153.7, 33.0, G, 84):
        S.pallets(6, 7)
    with at(-140.2, 17.2, G, 176):
        S.crates(6, 9)
    with at(-146.2, 17.3, G, 180):
        S.dumpster("blue", 0.6)
    with at(-151.2, 17.0, G, 172):
        S.pallets(4, 4)
    B.kegs([(-137.6, 17.0, G), (-137.0, 17.1, G), (-137.3, 17.5, G)], "Verdigris")
with near(90):
    thing("lorry", -146.0, 33.2, G, 2)
with at(-152.4, 27.0):
    S.utility_pole(True, 8.6)
ends = S.pole_ends(-152.4, 27.0)
for k, p in enumerate(ends[:3]):
    S.cables([p, (CX1 - 0.1, 25.0 + 2 * k, 11.5)], sag=0.05); S.cables([p, (-147.0 + 2 * k, 41.2, 10.6)], sag=0.05)
with at(-147.5, 25.0, G):
    S.steam_vent(stack=True)
meta["steam"] = [[-147.5, 25.0, 3.0], [-114.8, 30.0, 0.0], [-139.6, 12.0, 6.6]]
S.puddle_leaves([(rng.uniform(-151, -134), rng.uniform(18, 38), G) for _ in range(26)], 4)
S.grass_tufts([(-154.6, 22.0, G), (-154.6, 37.5, G)], 0.5, 3); S.grass_tufts([(-149.0, 16.15, G), (-135.0, 16.15, G)], 0.6, 4)

# ---------------------------------------------------------------- the pavements
with near(80):
    with har.at(26.2, back=-0.6):
        S.sacks(2, 3)
    with har.at(16.2, back=-3.0):
        S.hydrant("red")
    with mill.at(23.6, back=-0.7):
        S.pallets(4, 3)
    with lan.at(20.0, back=-0.6):
        S.crates(4, 2)
    with fer.at(20.0, back=-2.6):
        S.cabinet()
    with mill.at(41.0, back=-2.6):
        S.bin_cast("green")
with fer.at(24.0, back=-0.02):
    S.light_well(1.8, 0.85, lit=False)
with har.at(2.5, back=-0.02):
    S.light_well(1.8, 0.85, lit=True)
loose("barrel", -134.0, 33.0); loose("crate", -141.0, 38.0); loose("crate", -150.6, 38.0); loose("cone", -146.6, -1.6); loose("cone", -140.9, -1.4); loose("bin", -132.9, 33.9)
sound("garage", (-143.1, 3.0, 2.0), "loop_generator", 0.35); sound("tires", (-137.3, 0.0, 5.2), "loop_neon", 0.5); sound("gutter", (-135.6, 41.0, 2.0), "loop_gutter", 0.6); sound("steam", (-147.5, 25.0, 1.2), "loop_pipe", 0.6)
sound("lamp", (-120.4, 18.7, 5.6), "loop_dying_lamp", 0.4)

shot("harbour", (-134, -21, 1.7), (-146, 4, 6.5), 20)
shot("garage", (-142.4, -4.4, 1.65), (-143.2, 8, 2.1), 20)
shot("inside", (-145.6, 2.2, 1.65), (-140.0, 13, 1.9), 18)
shot("gate", (-115.5, 17, 1.7), (-128, 19.2, 5.0), 20)
shot("court", (-134.6, 18.6, 1.7), (-148, 36, 5.0), 18)
shot("court2", (-152.0, 37.0, 1.7), (-137, 22, 5.5), 18)
shot("ferry", (-178, -4, 1.7), (-165, 24, 8), 20)
shot("lantern", (-114, 65, 1.7), (-145, 53, 7), 22)
shot("mill", (-109, 0, 1.7), (-121, 34, 8), 22)
shot("above", (-144, -45, 62), (-144, 26, 2), 28)
B.report("millrow")
if os.environ.get("BY"):
    exec(open(os.environ["BY"]).read())
import _lamps; _lamps.night()
finish()
