"""The printworks of the Harbor Courier: a big 1920s works in dark brick with rows of tall steel windows, the presses running on the ground
floor all night, the paper's name in standing letters on the roof, a dock yard with two vans waiting for the first edition, a chimney.
  tools/block.sh -m print"""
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

b = block("print")
B.neighbours()
lan, mill, park, fer = (fronts(r)[0] for r in ("lantern", "mill", "park", "ferry"))
rng = random.Random("print")
south, north, east, west = (lambda x, y, z=G, a=a: at(x, y, z, a) for a in (0, 180, 90, -90))      # which way the wall at x, y looks
X0, X1, Y0, Y1 = -166.8, -120.2, 70.7, 139.9
WX, WY, SY = -142.2, 86.7, 118.0                               # inner corner of the L, and where the works end and the dock yard begins
P1, P2, P3, TOP = 7.0, 11.2, 15.4, 19.6                        # floors
SOOT, TRIM = "Brick soot", "Dressed stone"

concrete = mat("Yard concrete", "concrete_floor_worn_001", 2.6, (0.066, 0.062, 0.056), (0.12, 0.7), coat=0.35, stain=0.55, stain_scale=0.3)
setts = bpy.data.materials["Street setts"]
B.floor([([(-154.0, 88.0), (WX - 0.05, 88.0), (WX - 0.05, SY), (-121.4, SY + 0.1), (-120.19, 128.6), (-120.19, 135.4), (-126.0, 137.4), (-143.4, 139.91), (-151.0, 139.91), (-154.0, 134.0)], setts)], concrete)


def storeys(lit1, lit2, lit3, ground, **k):
    return [dict(z0=0, z1=P1, w=4.5, h=4.75, sill=1.15, lit=ground, pane=0.52, **k),
            dict(z0=P1, z1=P2, w=4.5, h=2.75, sill=0.75, lit=lit1, pane=0.52), dict(z0=P2, z1=P3, w=4.5, h=2.75, sill=0.75, lit=lit2, pane=0.52),
            dict(z0=P3, z1=TOP, w=4.5, h=2.75, sill=0.75, lit=lit3, rise=0.45, pane=0.52)]


def crown(s, L):
    """What runs along the head of a front: a string over the press hall, a corbel table, the coping."""
    s.box(TRIM, 0, L, -0.20, 0, P1 - 0.12, P1 + 0.14, "k")
    s.box(SOOT, 0, L, -0.10, 0, TOP - 0.42, TOP, "kt")
    with s.near(75):
        n = int(L / 0.62)
        for i in range(n):
            x = (i + 0.5) * L / n
            s.box(SOOT, x - 0.12, x + 0.12, -0.19, -0.10, TOP - 0.36, TOP - 0.06, "k")


# ---------------------------------------------------------------- Mill Street: eight bays, the presses behind them
ML = SY - Y0
with mill.at(0.0), B.lean(30):
    s = F.Soup("mill front")
    B.works(s, ML, storeys([0, 0, 0, 0.9, 0, 0, 0, 0], [0, 1.4, 1.4, 1.0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 1.0, 0, 0], [None] * 7 + [1.1]), 8, SOOT, TRIM, pier=(1.0, 0.24), base=1.0)
    crown(s, ML); s.box("Granite", 0, ML, -0.10, 0, 0, 0.55, "kb")
    s.flush("Works")
# ---------------------------------------------------------------- Lantern Street: the same, with the public door in it
LL = X1 - X0
DOOR = 3
with lan.at(0.0), B.lean(30):
    s = F.Soup("lantern front")
    dx = (DOOR + 0.5) * LL / 8
    hole = (dx - 1.5, dx + 1.5, 0.0, 5.2)
    B.works(s, LL, storeys([0, 0, 0, 0, 0, 0, 1.0, 0], [0, 0, 0, 0, 1.3, 1.4, 1.4, 1.4], [0] * 8, [0, 0.6, 0, 0, 0, 0, None, None], skip=(DOOR,)), 8, SOOT, TRIM, pier=(1.0, 0.24), base=1.0, holes=[hole])
    crown(s, LL)
    for x0, x1 in ((0, hole[0]), (hole[1], LL)):
        s.box("Granite", x0, x1, -0.10, 0, 0, 0.55, "kb")
    o = F._outline(*hole)
    s.reveal(TRIM, o, -0.24, 0.55, bottom=False)
    s.ring(TRIM, F._outline(hole[0] - 0.5, hole[1] + 0.5, 0, 5.85), o, -0.24, 0.0, out=0.0)
    s.sweep(TRIM, [(hole[0] - 0.55, -0.24), (hole[1] + 0.55, -0.24)], [(0, 5.85), (0.10, 5.90), (0.10, 6.0), (0.26, 6.10), (0.26, 6.22), (0, 6.30)])
    s.ring("Old timber", o, F._inset(o, 0.10), 0.42, 0.55, out=0.55); s.box("Old timber", dx - 1.42, dx + 1.42, 0.40, 0.55, 2.62, 2.80, "lr")
    for k in (-1, 1):                                          # two glazed leaves with brass plates, and the big light over them
        a_, b_ = sorted((dx + k * 0.012, dx + k * 1.40)); leaf = F._outline(a_, b_, 0.02, 2.62)
        s.ring("Old timber", leaf, F._outline(a_ + 0.14, b_ - 0.14, 0.02 + 0.01, 2.46), 0.45, 0.50); s.box("Old timber", a_ + 0.14, b_ - 0.14, 0.455, 0.495, 0.03, 0.85, "lrb")
        s.quad("Window glass", (a_ + 0.13, 0.475, 0.85), (b_ - 0.13, 0.475, 0.85), (b_ - 0.13, 0.475, 2.47), (a_ + 0.13, 0.475, 2.47))
        s.tube("Paint cream", [(dx + k * 0.10, 0.45, 1.0), (dx + k * 0.10, 0.39, 1.04), (dx + k * 0.10, 0.39, 1.56), (dx + k * 0.10, 0.45, 1.6)], 0.014, 6)
        s.quad("Window glass", (a_, 0.48, 2.79), (b_, 0.48, 2.79), (b_, 0.48, 5.11), (a_, 0.48, 5.11))
    s.box("Old timber", dx - 0.035, dx + 0.035, 0.44, 0.52, 2.80, 5.11, "tb"); s.box("Old timber", dx - 1.40, dx + 1.40, 0.45, 0.51, 3.93, 3.98, "lr")
    s.flush("Works")
with lan.at(0.0):
    with shops.bags("Courier letters") as (q, _):
        shops.channel(q, "HARBOR COURIER", dx + 0.0, -0.30, P1 - 0.02 + 0.22, 0.62, "chip:gold", "brass", 0.08, fit=9.6)
    for x in (dx - 2.55, dx + 2.55):
        with at(x, -0.24, 0):
            F.porch(0.0, 3.3, 0.0, 0.30, 160)
    with at(dx + 3.35, -0.24, 0):
        shops.clock_sign(5.0, 0.95, 1.0)

with lan.at(0.0), at(dx, 0.75, 0):                             # the front hall: a counter, two old front pages, a stair going up
    s = F.Soup("front hall")
    w, d, h = 2.6, 4.4, 5.3
    s.quad("Stucco cream", (-w, d, 0), (w, d, 0), (w, d, h), (-w, d, h)); s.quad("Stucco cream", (-w, 0, 0), (-w, d, 0), (-w, d, h), (-w, 0, h)); s.quad("Stucco cream", (w, d, 0), (w, 0, 0), (w, 0, h), (w, d, h))
    s.quad("Stucco cream", (-w, d, h), (w, d, h), (w, 0, h), (-w, 0, h)); s.quad("Granite", (-w, -0.2, 0.004), (w, -0.2, 0.004), (w, d, 0.004), (-w, d, 0.004))
    for x in (-1, 1):                                          # the wall either side of the doors, as seen from inside
        a_, b_ = sorted((x * 1.5, x * w)); s.quad("Stucco cream", (b_, 0.0, 0), (a_, 0.0, 0), (a_, 0.0, h), (b_, 0.0, h))
    s.box("Old timber", -w, w, d - 0.03, d, 0, 1.25, "klrb"); s.box("Old timber", -w, w, d - 0.07, d, 1.25, 1.33, "klr")
    s.box("Old timber", -2.3, 0.2, 2.5, 3.0, 0, 1.08, "b"); s.box("Old timber", -2.36, 0.26, 2.44, 3.06, 1.08, 1.14, "")
    for k in range(9):                                         # the stair, along the right-hand wall
        s.box("Old timber", 1.35, w, 1.5 + 0.29 * k, 1.5 + 0.29 * (k + 1), 0, 0.18 * (k + 1), "krb")
    s.tube("Old timber", [(1.38, 1.45, 1.0), (1.38, 1.5 + 0.29 * 9, 1.0 + 0.18 * 9)], 0.035, 6)
    for k in range(0, 9, 2):
        s.tube("Ironwork", [(1.38, 1.6 + 0.29 * k, 0.18 * (k + 1)), (1.38, 1.6 + 0.29 * k, 1.05 + 0.18 * k)], 0.014, 4)
    s.flush("Front hall")
    with shops.bags("Front pages") as (q, _):
        for x in (-1.75, -0.95, -0.15):
            q.box(x, d - 0.055, 1.62, 0.62, 0.03, 0.80, "timber"); q.pic("newspaper", x, d - 0.072, 1.67, 0.52, 0.70)
        i = q.pic("note0", -1.6, 2.43, 0.55, 0.16, 0.2)
    B.bulb(-0.3, 1.9, 3.5, 1.8, 60, B.WARM, shade=True)
    light("area", (0, 2.0, 5.1), B.WARM, 420, "night", 1.6, aim=(0, 2.0, 0), name="Hall ceiling")
    light("area", (0, -0.4, 3.0), B.WARM, 160, "night", 2.0, aim=(0, -3.0, 0), size_y=1.6, name="Door spill")

# ---------------------------------------------------------------- the back of it, round the yards
with west(WX, SY), B.lean(30):
    s = F.Soup("west back")
    L = SY - WY
    B.works(s, L, storeys([0, 0, 0, 0, 0], [0, 0, 1.0, 1.0, 0], [0] * 5, [0.8, 0.8, 0, 0, 0], skip=(3,)), 5, "Brick common", TRIM, pier=(0.8, 0.12), base=0.5, basem="Concrete", holes=[(20.6, 23.6, 0, 3.6)])
    s.reveal("Brick common", F._outline(20.6, 23.6, 0, 3.6), 0, 0.3, bottom=False); B.roller(s, 22.1, 2.98, 3.2, 0, 0, 0.26)
    s.flush("Works")
with north(WX, WY), B.lean(30):
    s = F.Soup("north back")
    L = WX - X0
    B.works(s, L, storeys([0, 0, 0, 0], [0, 0, 0, 1.2], [0] * 4, [0, 0, 0, 0]), 4, "Brick common", TRIM, pier=(0.8, 0.12), base=0.5, basem="Concrete")
    s.flush("Works")
with fer.at(Y1 - WY), B.lean(30):                              # the end wall on Ferry Road
    s = F.Soup("ferry end")
    B.works(s, WY - Y0, storeys([0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]), 3, SOOT, TRIM, pier=(0.9, 0.24), base=1.0)
    crown(s, WY - Y0); s.flush("Works")
DX = [3.2, 9.0, 15.0]                                          # dock doors, from the corner by Mill Street
with north(X1, SY), B.lean(30):
    s = F.Soup("dock wall")
    L = X1 - WX
    holes = [(x - 1.6, x + 1.6, 1.05, 4.45) for x in DX] + [(18.9, 20.0, 1.05, 3.35)]
    st = storeys([0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 1.0, 0], [0] * 4, skip=(0, 1, 2, 3))
    B.works(s, L, st, 4, SOOT, TRIM, pier=(0.8, 0.0), holes=holes)
    for k, q in enumerate(holes):
        s.reveal(SOOT, F._outline(*q), 0, 0.32, bottom=False); s.block(TRIM, q[0] - 0.2, q[1] + 0.2, -0.04, 0.05, q[3], q[3] + 0.3, 0.014)
    B.roller(s, DX[0], 3.18, 3.0, 1.05, 0.0, 0.28); B.roller(s, DX[1], 3.18, 3.0, 1.05, 0.93, 0.28); B.roller(s, DX[2], 3.18, 3.0, 1.05, 0.0, 0.28)
    F.door(s, 19.45, 1.1, 2.3, 1.05, "steel", "Paint dark", "Paint dark", 0.2, 0, False, 0.0)
    s.flush("Works")

# ---------------------------------------------------------------- the roof
s = F.Soup("roof")
foot = [(X0, Y0), (X1, Y0), (X1, SY), (WX, SY), (WX, WY), (X0, WY)]
with s.turn(0, 0, G, 0):
    for m_, p in ((SOOT, [(X0, WY), (X0, Y0), (X1, Y0), (X1, SY)]), ("Brick common", [(X1, SY), (WX, SY), (WX, WY), (X0, WY)])):
        F.parapet(s, p, TOP, TOP + 1.05, m_, TRIM if m_ == SOOT else "Concrete", 0.34, roof=TOP - 0.1)
    s.quad("Tar roof", (X0, Y0, TOP - 0.1), (X1, Y0, TOP - 0.1), (X1, WY, TOP - 0.1), (X0, WY, TOP - 0.1)); s.quad("Tar roof", (WX, WY, TOP - 0.1), (X1, WY, TOP - 0.1), (X1, SY, TOP - 0.1), (WX, SY, TOP - 0.1))
    R = TOP - 0.1
    F.penthouse(s, -160.5, 74.5, R, 5.0, 5.0, 3.4, SOOT, kind="lift"); F.penthouse(s, -139.5, 111.5, R, 2.8, 3.6, 2.6, SOOT, lit=True)
    F.roof_tank(s, -152.5, 80.5, R, 1.6, 2.9, 2.6); F.roof_tank(s, -148.4, 80.7, R, 1.6, 2.9, 2.6)
    for y in (92.0, 98.0, 104.0):
        F.skylight(s, -129.8, y, R, 3.0, 2.0, lit=y == 98.0)
    F.vents(s, -136.0, 104.5, R, 4, 3.0); F.vents(s, -145.0, 74.5, R, 3, 2.4); F.aerial(s, -156.8, 77.0, R, 4.5)
s.flush("Works roof")
with at(-129.4, 78.9, G + TOP - 0.1, 58):                      # square on to the harbour and the theatre
    shops.roof_sign("COURIER", 2.9, "red", 4.8, dead=(4,))

# ---------------------------------------------------------------- the press hall, seen from Mill Street through eight tall windows
HD = 10.8                                                      # how deep it is
with mill.at(0.0):                                             # x along the street, y in from it
    s = F.Soup("hall")
    A, Z, H = 0.4, 41.05, 6.5
    s.quad("Stucco cream", (A, HD, 0), (Z, HD, 0), (Z, HD, H), (A, HD, H)); s.quad("Paint dark", (A, HD - 0.006, 0), (Z, HD - 0.006, 0), (Z, HD - 0.006, 1.4), (A, HD - 0.006, 1.4))
    s.quad("Stucco cream", (Z, HD, 0), (Z, 0.35, 0), (Z, 0.35, H), (Z, HD, H))
    s.quad("Stucco cream", (HD + 0.8, HD, H), (Z, HD, H), (Z, 0.35, H), (HD + 0.8, 0.35, H)); s.quad("Stucco cream", (A, HD, H), (HD + 0.8, HD, H), (HD + 0.8, 0.35, H), (A, 0.35, H))
    for k in range(7):                                         # columns and beams on the bays
        x = min(max(k * ML / 8, 0.75), ML - 0.75)
        for y in (0.62, 6.9):
            s.box("Paint cream", x - 0.24, x + 0.24, y - 0.24, y + 0.24, 0, H, "tb"); s.box("Paint dark", x - 0.25, x + 0.25, y - 0.25, y + 0.25, 0, 1.4, "tb")
        s.box("Paint cream", x - 0.22, x + 0.22, 0.4, HD, H - 0.55, H, "tk")
    s.box("Paint cream", A, Z, 6.7, 7.1, H - 0.45, H, "tlr")
    # the gallery over the back of the presses
    s.box("Ironwork", A, Z, 7.6, 9.0, 3.05, 3.17, "lr")
    for z in (3.65, 4.15):
        s.tube("Ironwork", [(A, 7.62, z), (Z, 7.62, z)], 0.022, 4)
    with s.near(70):
        x = A + 0.2
        while x < Z:
            s.tube("Ironwork", [(x, 7.62, 3.17), (x, 7.62, 4.15)], 0.018, 4); x += 1.45
    s.flush("Press hall")

    def press(x0, seed):
        """Two printing units with a folder between them: side frames, cylinders, the web of paper climbing over and down, the delivery."""
        r = random.Random(seed)
        s = F.Soup(f"press{seed}")
        GREEN, DARK, ZN = "Verdigris", "Ironwork", "Zinc"
        y0, y1 = 2.7, 6.2
        roll = lambda x, z, rad, m_=ZN, n=12: s.tube(m_, [(x, y0 + 0.16, z), (x, y1 - 0.16, z)], rad, n)
        for u in (0.0, 3.1, 7.4):
            for y in (y0, y1 - 0.16):
                s.prism(GREEN, [(x0 + u, 0.0), (x0 + u + 2.3, 0.0), (x0 + u + 2.3, 2.35), (x0 + u + 1.95, 2.8), (x0 + u + 0.35, 2.8), (x0 + u, 2.35)], y, y + 0.16, "y")
            s.box(DARK, x0 + u + 0.1, x0 + u + 2.2, y0 + 0.16, y1 - 0.16, 0.0, 0.35, "lrb"); s.box(GREEN, x0 + u + 0.35, x0 + u + 1.95, y0 + 0.1, y1 - 0.1, 2.74, 2.86, "b")
            for cx, cz, rad in ((0.55, 0.95, 0.27), (1.13, 0.95, 0.27), (1.72, 0.95, 0.27), (0.85, 1.62, 0.24), (1.45, 1.62, 0.24), (0.55, 2.2, 0.13), (1.15, 2.25, 0.16), (1.75, 2.2, 0.13)):
                roll(x0 + u + cx, cz, rad, ZN if rad > 0.2 else DARK, 12 if rad > 0.2 else 8)
            with s.near(60):
                for cx, cz, rad in ((0.55, 0.95, 0.31), (1.13, 0.95, 0.31), (1.72, 0.95, 0.31), (0.85, 1.62, 0.28), (1.45, 1.62, 0.28)):      # the gears on the street side
                    s.tube(DARK, [(x0 + u + cx, y0 - 0.07, cz), (x0 + u + cx, y0, cz)], rad, 16, caps=True); s.tube("Paint cream", [(x0 + u + cx, y0 - 0.12, cz), (x0 + u + cx, y0 - 0.06, cz)], 0.06, 8, caps=True)
                s.box("Paint cream", x0 + u + 0.12, x0 + u + 0.42, y0 - 0.10, y0, 1.95, 2.35, "k"); s.box("Stucco red", x0 + u + 0.18, x0 + u + 0.25, y0 - 0.13, y0 - 0.10, 2.05, 2.12, "k"); s.box(B.m("cold"), x0 + u + 0.30, x0 + u + 0.35, y0 - 0.115, y0 - 0.10, 2.22, 2.27, "k")
                s.tube(DARK, [(x0 + u + 0.05, y0 - 0.05, 0.4), (x0 + u + 0.05, y0 - 0.05, 2.5), (x0 + u + 0.5, y0 - 0.05, 2.95), (x0 + u + 0.5, y0 - 0.05, 4.6)], 0.035, 6)
                s.box("Old timber", x0 + u + 0.2, x0 + u + 2.1, y0 - 0.75, y0 - 0.12, 0.0, 0.14, "b")
        # the folder's tower
        fx = x0 + 6.0
        for y in (y0 + 0.5, y1 - 0.66):
            s.box(GREEN, fx - 0.1, fx + 0.10, y, y + 0.16, 0, 4.4, "b"); s.box(GREEN, fx + 0.9, fx + 1.1, y, y + 0.16, 0, 4.4, "b")
        s.box(GREEN, fx - 0.1, fx + 1.1, y0 + 0.5, y1 - 0.5, 4.28, 4.42, ""); s.box(GREEN, fx - 0.05, fx + 1.05, y0 + 0.66, y1 - 0.66, 0.0, 1.5, "b")
        s.prism(ZN, [(fx + 0.05, 3.5), (fx + 0.95, 3.5), (fx + 0.5, 2.0)], y0 + 0.75, y0 + 0.80, "y")
        for z in (3.9, 4.1):
            s.tube(ZN, [(fx + 0.1, y0 + 0.66, z), (fx + 0.1, y1 - 0.66, z)], 0.10, 8); s.tube(ZN, [(fx + 0.9, y0 + 0.66, z), (fx + 0.9, y1 - 0.66, z)], 0.10, 8)
        # paper: from the reels under each unit, up through, over the tower and down to the folder
        W0, W1 = y0 + 0.75, y1 - 0.75

        def web(p):
            for (xa, za), (xb, zb) in zip(p, p[1:]):
                q = [(xa, W0, za), (xb, W0, zb), (xb, W1, zb), (xa, W1, za)]
                s.add("Paint cream", q, ((0, 1, 2, 3),)); s.add("Paint cream", [(a, c_, z + 0.004) for a, c_, z in q], ((3, 2, 1, 0),))
        web([(x0 + 0.85, 1.86), (x0 + 1.15, 2.42), (x0 + 1.75, 3.1), (x0 + 4.2, 3.35), (fx + 0.1, 4.2), (fx + 0.5, 3.6)])
        web([(x0 + 3.95, 1.86), (x0 + 4.25, 2.42), (x0 + 4.85, 2.98), (fx + 0.1, 4.0)])
        web([(x0 + 8.85, 1.86), (x0 + 8.5, 2.42), (x0 + 7.9, 3.0), (fx + 0.9, 4.2), (fx + 0.5, 3.6)])
        for q in (1.75, 4.2, 4.85, 7.9):
            s.tube(ZN, [(x0 + q, W0 - 0.3, {1.75: 3.05, 4.2: 3.30, 4.85: 2.93, 7.9: 2.95}[q]), (x0 + q, W1 + 0.3, {1.75: 3.05, 4.2: 3.30, 4.85: 2.93, 7.9: 2.95}[q])], 0.05, 6)
        # folded papers coming out toward the windows
        s.box(DARK, fx + 0.15, fx + 0.85, y0 - 1.1, y0 + 0.66, 0.70, 0.78, "")
        for q in ((fx + 0.2, y0 - 1.05), (fx + 0.76, y0 - 1.05)):
            s.box(DARK, q[0], q[0] + 0.05, q[1], q[1] + 0.05, 0, 0.7, "tb")
        n = 12
        for i in range(n):                                     # shingled, each on the one before
            y = y0 - 1.05 + 0.13 * i
            s.box("Paint cream", fx + 0.29 + r.uniform(-0.01, 0.01), fx + 0.71, y, y + 0.34, 0.785 + 0.010 * (i % 2), 0.80 + 0.012 * (i % 2), "b")
        s.flush("Press")

    for k, x in enumerate((2.6, 15.6, 28.6)):
        press(x, k)
    s = F.Soup("reels")                                        # reels of paper on the floor, waiting
    def reel(x, y, z, yaw):
        with s.turn(x, y, z, yaw):
            s.tube("Paint cream", [(-0.75, 0, 0.55), (0.75, 0, 0.55)], 0.55, 18, caps=True)
            with s.near(60):
                for q in (-0.755, 0.755):
                    s.tube("Old timber", [(q - 0.012, 0, 0.55), (q + 0.012, 0, 0.55)], 0.09, 8, caps=True)
                for q in (-0.6, 0.6):
                    s.tube("Old timber", [(q - 0.03, 0, 0.55), (q + 0.03, 0, 0.55)], 0.556, 18)
    for x, y, yaw in ((13.9, 9.6, 90), (14.0, 8.3, 88), (26.9, 9.7, 90), (27.0, 1.7, 6), (39.6, 9.6, 92), (39.7, 8.3, 90), (27.2, 8.4, 85), (39.6, 5.2, 90), (39.7, 3.9, 94)):
        reel(x, y, 0, yaw)
    reel(13.95, 8.95, 0.88, 90)
    s.flush("Reels")
    for k in range(7):                                         # enamel shades down the middle, and a colder row over the gallery
        x = (k + 0.5) * ML / 8
        with at(x, 2.2, 0):
            B.bulb(0, 0, 4.7, 1.75, 34, B.WARM, shade=True)
        light("area", (x, 5.0, H - 0.6), (1.0, 0.70, 0.38), 900, "night", 2.4, aim=(x, 5.0, 0), size_y=1.2, name="Hall light")
        light("area", (x, 1.0, H - 0.75), (1.0, 0.66, 0.34), 760, "night", 2.6, aim=(x, 3.6, 1.2), size_y=0.3, name="Hall light")      # on the faces of the machines
        light("area", (x, -0.42, 5.2), (1.0, 0.66, 0.36), 420, "night", 3.6, aim=(x, -3.4, 0), size_y=1.6, name="Window spill")
        if k % 2 == 0:
            with at(x, 8.3, 0):
                q = F.Soup(f"gallery{k}"); q.box("Paint cream", -0.8, 0.8, -0.09, 0.09, 5.75, 5.82, ""); q.tube(B.m("cold"), [(-0.75, 0, 5.72), (0.75, 0, 5.72)], 0.018, 6)
                for u in (-0.6, 0.6):
                    q.tube("Ironwork", [(u, 0, 5.82), (u, 0, 6.5)], 0.006, 3)
                q.flush("Gallery tube"); light("area", (0, 0, 5.68), B.COLD, 260, "night", 1.5, aim=(0, 0, 0), size_y=0.1, name="Gallery light")

# ---------------------------------------------------------------- the dock: bundles of the first edition, two vans
def bundles(x, y, z, cols, rows, high_, seed, yaw=0.0):
    """Tied bundles of folded papers, stacked by somebody in a hurry."""
    r = random.Random(seed); s = F.Soup(f"bundles{seed}")
    with at(x, y, z, yaw):
        for i in range(cols):
            for j in range(rows):
                for k in range(high_ - (r.random() < 0.4) - (r.random() < 0.2)):
                    with s.turn(i * 0.47 + r.uniform(-0.015, 0.015), j * 0.36 + r.uniform(-0.015, 0.015), 0.235 * k, r.uniform(-4, 4)):
                        s.box("Paint cream", -0.21, 0.21, -0.155, 0.155, 0.002, 0.232, "b")
                        with s.near(35):
                            s.box("Old timber", -0.012, 0.012, -0.159, 0.159, 0.0, 0.236, "b"); s.box("Old timber", -0.214, 0.214, -0.010, 0.010, 0.0, 0.236, "b")
        s.flush("Bundles")


with north(X1, SY):
    B.dock(20.6, 1.05, 2.4, None, bumpers=DX)
    with at(0.6, 0, 0):
        B.canopy(17.6, 3.6, 4.95, rods=4)
    B.well_lamp(19.45, 4.15, "warm", 90, out=0.6)
    for x in DX:
        B.tube_lamp(x, 4.86, 1.5, 85)
    # the packing room behind the open door
    r = F.Soup("packing")
    xa, xb, d, z0, z1 = 5.6, 12.6, 6.0, 1.06, 4.75
    r.quad("Stucco cream", (xa, d, z0), (xb, d, z0), (xb, d, z1), (xa, d, z1)); r.quad("Stucco cream", (xa, 0.34, z0), (xa, d, z0), (xa, d, z1), (xa, 0.34, z1)); r.quad("Stucco cream", (xb, d, z0), (xb, 0.34, z0), (xb, 0.34, z1), (xb, d, z1))
    r.quad("Concrete", (xa, 0.0, z0), (xb, 0.0, z0), (xb, d, z0), (xa, d, z0)); r.quad("Stucco cream", (xa, d, z1), (xb, d, z1), (xb, 0.34, z1), (xa, 0.34, z1))
    r.quad("Stucco cream", (DX[1] - 1.6, 0.33, z0), (xa, 0.33, z0), (xa, 0.33, z1), (DX[1] - 1.6, 0.33, z1)); r.quad("Stucco cream", (xb, 0.33, z0), (DX[1] + 1.6, 0.33, z0), (DX[1] + 1.6, 0.33, z1), (xb, 0.33, z1))
    r.box("Ironwork", 6.4, 11.8, 4.4, 5.1, 1.80, 1.88, ""); 
    for x in (6.5, 9.1, 11.7):
        r.box("Ironwork", x - 0.04, x + 0.04, 4.45, 5.05, z0, 1.80, "tb")
    with r.near(60):
        for k in range(26):
            r.tube("Zinc", [(6.55 + 0.2 * k, 4.42, 1.90), (6.55 + 0.2 * k, 5.08, 1.90)], 0.03, 6)
    r.flush("Packing room")
    light("area", (9.1, 3.0, 4.5), (1.0, 0.80, 0.52), 900, "night", 2.2, aim=(9.1, 2.4, 0), size_y=0.5, name="Packing light")
    q = F.Soup("packing tube"); q.box("Paint cream", 8.2, 10.0, 2.9, 3.1, 4.62, 4.70, ""); q.tube(B.m("cold"), [(8.25, 3.0, 4.59), (9.95, 3.0, 4.59)], 0.018, 6); q.flush("Packing tube")
with near(80):
    dock = lambda x, y, z=1.06: (X1 - x, SY - y, G + z)        # dock metres to city metres: the wall looks north
    for x, y, c_, r_, h_, seed in ((6.4, 0.9, 3, 2, 5, 1), (11.3, -1.0, 3, 2, 4, 2), (13.0, -0.8, 2, 2, 5, 3), (1.6, -1.0, 2, 2, 3, 4), (7.0, 2.6, 4, 2, 4, 5)):
        bundles(*dock(x, y), c_, r_, h_, seed, 180)
    with at(*dock(17.0, -1.2), 184):
        S.pallets(4, 3)
for x, y, yaw in ((X1 - DX[0] + 0.1, SY + 5.3, 180), (X1 - DX[2] - 0.2, SY + 5.9, 183)):
    with near(90):
        thing("van", x, y, G, yaw)
    with at(x, y, G, yaw), near(60):
        for side in (90, -90):                                 # whose they are, on both flanks
            with at(0, 0, 0, side), shops.bags("Livery") as (q, _):
                shops.type_(q, "HARBOR COURIER", "slab", 1.05 if side == 90 else -1.05, -0.950, 1.16, 0.165, fit=1.9)

# ---------------------------------------------------------------- Ferry Road: paper stores, then the yard wall
for k, w_ in enumerate((15.6, 15.7)):
    with fer.at(Y1 - SY + 15.6 * k), B.lean():
        F.building(w_, 12.8, 2, "shed", 60 + k, left=k == 0, right=False, lit=0.0, wall="Corrugated")
with fer.at(0.0):
    F.wall_strip(Y1 - SY, 3.1, SOOT, glass_=True)
with park.at(0.0):
    F.wall_strip(X1 - X0, 3.1, SOOT, gaps=[(23.6, 29.6)], glass_=True)
    F.gate(5.6, 2.9, 26.6, 0.15, "iron", open_=76)
with mill.at(SY - Y0):
    F.wall_strip(Y1 - SY, 3.1, SOOT, gaps=[(11.2, 17.0)], glass_=True)
    F.gate(5.4, 2.9, 14.1, 0.15, "iron", open_=78)

# ---------------------------------------------------------------- boiler house and chimney, between the works and the stores
B.stack(-148.6, 96.0, 33.0, 1.75, "Brick red", TRIM, G)
with at(-145.4, 106.2, G, 180):
    s = F.Soup("boiler")
    s.wall("Brick red", 0, 6.4, 0, 4.4, [(0.7, 2.5, 0, 2.7, 0.5), (3.5, 5.6, 1.5, 3.1, 0.6)]); s.box("Brick red", 0, 6.4, 0.0, 6.0, 0, 4.4, "ftb")
    for q in ((0.7, 2.5, 0, 2.7, 0.5), (3.5, 5.6, 1.5, 3.1, 0.6)):
        s.reveal("Brick red", F._outline(*q), 0, 0.3, bottom=q[2] > 0)
        F._voussoirs(s, (q[0] + q[1]) / 2, q[3], q[1] - q[0], q[4], "Brick soot", 0.3)
    B.bigwindow(s, 4.55, 1.5, 2.1, 1.6, 0.24, 0.6, room=None, vent=False)
    s.quad("Tar roof", (-0.2, -0.3, 4.55), (6.6, -0.3, 4.55), (6.6, 6.2, 4.75), (-0.2, 6.2, 4.75)); s.box("Zinc", -0.2, 6.6, -0.34, -0.26, 4.38, 4.60, "")
    s.quad("Brick soot", (0.31, 3.2, 0), (6.1, 3.2, 0), (6.1, 3.2, 4.3), (0.31, 3.2, 4.3)); s.quad("Brick soot", (0.31, 0.3, 0), (0.31, 3.2, 0), (0.31, 3.2, 4.3), (0.31, 0.3, 4.3)); s.quad("Brick soot", (6.1, 3.2, 0), (6.1, 0.3, 0), (6.1, 0.3, 4.3), (6.1, 3.2, 4.3))
    s.box("Ironwork", 2.9, 5.9, 2.2, 3.2, 0, 2.6, "kb"); s.tube("Ironwork", [(4.4, 2.7, 2.6), (4.4, 2.7, 4.5)], 0.22, 10)      # the boiler's front, its fire door ajar
    s.box(B.m("amber"), 4.1, 4.7, 2.185, 2.2, 0.75, 1.0, "k"); s.box("Ironwork", 3.95, 4.85, 2.12, 2.2, 0.62, 0.72, "k")
    s.flush("Boiler house")
    light("point", (3.6, 1.6, 1.4), (1.0, 0.36, 0.08), 2600, "night", 0.3, name="Boiler glow")
s = F.Soup("flue")
s.tube("Zinc", [(-149.8, 103.5, G + 4.5), (-149.8, 103.5, G + 6.4), (-149.6, 102.4, G + 7.3), (-148.6, 97.2, G + 7.4)], 0.42, 10); s.flush("Flue")

with near(80):
    with at(-153.2, 91.0, G, 90):
        S.dumpster("blue", 0.6)
    with at(-143.6, 90.6, G, -84):
        S.pallets(6, 5)
    with at(-143.3, 94.6, G, -92):
        S.crates(5, 8)
    with at(-158.0, 137.4, G, 176):
        S.skip("orange")
    with at(-161.5, 122.0, G, 95):
        S.pallets(7, 9)
    with at(-162.4, 125.6, G, 80):
        S.pallets(5, 10)
    with park.at(14.0, back=-0.7):
        S.sacks(3, 6)
    with lan.at(6.0, back=-3.0):
        S.newspaper_boxes(4, 1)
    with lan.at(27.4, back=-2.9):
        S.bench()
    with lan.at(29.6, back=-2.8):
        S.bin_cast("green")
    with mill.at(21.0, back=-2.6):
        S.hydrant("red")
    with fer.at(30.0, back=-2.6):
        S.cabinet()
with at(-155.3, 131.5):
    S.utility_pole(True, 9.0)
ends = S.pole_ends(-155.3, 131.5)
for k, p in enumerate(ends[:3]):
    S.cables([p, (-141.0 + 1.5 * k, SY + 0.1, 9.6)], sag=0.05)
with east(-154.0, 104.0):
    B.well_lamp(6.5, 3.9, "warm", 150, out=0.7)
with west(WX, 103.0):
    B.well_lamp(4.0, 4.6, "cold", 170, out=0.7)
with at(-132.6, 136.6, G):
    S.steam_vent(stack=True)
meta["steam"] = [[-132.6, 136.6, 3.0], [-148.6, 96.0, 33.3], [-114.7, 100.0, 0.0]]
S.puddle_leaves([(rng.uniform(-152, -124), rng.uniform(124, 138), G) for _ in range(20)], 5)
S.grass_tufts([(-166.4, 119.0, G), (-166.4, 139.4, G)], 0.5, 6); S.grass_tufts([(-153.8, 118.5, G), (-153.8, 88.5, G)], 0.5, 7)
loose("bin", -142.9, 98.2); loose("crate", -141.0, 120.9); loose("cone", -126.6, 127.6); loose("cone", -127.4, 121.8); loose("barrel", -152.8, 106.6)
sound("presses", (-124.0, 92.0, 2.5), "loop_generator", 0.9); sound("presses 2", (-124.0, 104.0, 2.5), "loop_generator", 0.8); sound("sign", (-129.4, 78.9, 26.0), "loop_neon", 0.5); sound("boiler", (-148.6, 106.0, 1.5), "loop_pipe", 0.7)
sound("spout", (-142.4, 88.5, 1.0), "loop_downpipe", 0.5)
with west(WX, SY):
    F.downpipe(30.9, 0, 19.0); F.downpipe(12.4, 0, 19.0)
with north(X1, SY):
    F.downpipe(21.5, 0, 19.0)

shot("mill", (-109.0, 74, 1.7), (-121, 104, 7), 20)
shot("window", (-116.6, 92.5, 1.65), (-124, 96.5, 2.4), 22)
shot("lantern", (-160, 59, 1.7), (-135, 72, 9), 18)
shot("corner", (-106, 56, 1.7), (-128, 80, 13), 20)
shot("door", (-146.5, 63.5, 1.7), (-146.5, 72, 4.2), 22)
shot("dock", (-141, 135, 1.7), (-130, 117, 3.0), 20)
shot("bay", (-130.4, 126.4, 1.7), (-129.2, 117, 2.3), 24)
shot("across", (-106.6, 98.0, 1.7), (-122, 93, 4.2), 22)
shot("yard", (-147, 124, 1.7), (-149, 100, 8), 18)
shot("ferry", (-181, 142, 1.7), (-166, 105, 7), 20)
shot("far", (-108, 14, 1.7), (-126, 78, 16), 32)
shot("hill", (-70, 235, 40), (-140, 100, 8), 40)
shot("above", (-92, 40, 62), (-144, 104, 4), 26)
B.report("print")
if os.environ.get("BY"):
    exec(open(os.environ["BY"]).read())
import _lamps; _lamps.night()
finish()
