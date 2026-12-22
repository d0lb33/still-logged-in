"""The bus station. A long low terminal with round corners and a canopy that sweeps about it, a clock tower, a wet yard you can drive through
from Lantern Street to Mill Street, the company's own garage, and a short row of old houses on Park Street that were there first."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _civic_kit as K_  # noqa: E402
from _civic_kit import *  # noqa: E402,F401,F403

K_.SHEET = "station"
b = block("station")
X0, X1, Y0, Y1 = -103.8, -33.99, 70.7, 139.9
R = random.Random(9)

# ---------------------------------------------------------------- the plan of the terminal
WX, SY, EX, NY, RC = -66.0, 86.0, -38.0, 126.0, 7.0        # west, south, east and north walls; the round south-west corner
CO = 6.5                                                   # how far the canopy reaches
WALL = [(WX, NY), (WX, SY + RC)] + curve(WX + RC, SY + RC, RC, 180, 270, 15)[1:] + [(EX - 3, SY)] + curve(EX - 3, SY + 3, 3, 270, 360, 22.5)[1:]
CANOPY = [(WX, NY)] + [(WX - CO + 3, NY)] + curve(WX - CO + 3, NY - 3, 3, 90, 180, 15)[1:] + [(WX - CO, SY + RC)] + curve(WX + RC, SY + RC, RC + CO, 180, 270, 7.5)[1:] + [(EX - 3, SY - CO)] + curve(EX - 3, SY - CO + 3, 3, 270, 360, 15)[1:] + [(EX, SY + 1)]
TX, TY, TW = -55.8, 87.0, 4.8                              # the tower, standing a little out of the front
Z0, Z1, HALL = 4.0, 4.46, 5.5                              # under and over the canopy; the hall's ceiling
GATE_S, GATE_W = (-99.6, -89.6), (111.0, 121.0)            # where the yard opens to Lantern Street and to Mill Street
NOSE = [97.0, 102.6, 108.2, 113.8, 119.4]                  # the five bays, by where a bus puts its nose
BAY = 130.0                                                # how a bus stands in one (it faces north-east)
H_ = (math.sin(math.radians(BAY)), -math.cos(math.radians(BAY)))

# ---------------------------------------------------------------- the ground
F.M("Concrete"); mat("Terrazzo", "terrazzo_tiles", 1.8, (0.20, 0.185, 0.155), (0.05, 0.42), normal=0.5, coat=0.5, dirt=0.3, stain=0.35, stain_scale=0.7, low=0.0)
edge = divide(CANOPY, 3)[1:-1]
plat = [(WX, NY)] + shift(CANOPY, 0.25)[1:-1] + [(EX, SY - 3), (EX, SY + 0.0), (WX + 8, SY + 8)]
lines = []
for i, y in enumerate(NOSE + [NOSE[-1] + 5.6]):                                         # sawtooth lines between the bays
    p = (WX - CO - 0.9, y - 2.8)
    lines.append(line(p, (p[0] - H_[0] * 11.5, p[1] - H_[1] * 11.5), 0.13))
regions = [("Paving", [(X0, Y0), (GATE_S[0], Y0), (GATE_S[0], Y0 + 0.3), (X0, Y0 + 0.3)]),
           ("Paving", [(-73.0, Y0), (X1, Y0), (X1, Y1), (-72.0, Y1), (-72.0, NY), (-73.0, NY)]),
           ("Paving", plat)]
def strip(k0, k1):
    """A stripe along the edge of the platform, in pieces that stay convex."""
    a, b_ = shift(CANOPY, k0)[2:-2], shift(CANOPY, k1)[2:-2]
    cut = [i for i in range(len(a) - 1) if a[i][0] < -58.5]                                # only where buses come
    return [[a[i], a[i + 1], b_[i + 1], b_[i]] for i in cut]
regions += [("Granite kerb", q) for q in strip(0.0, 0.32)] + [("Road paint yellow", q) for q in strip(-0.62, -0.48)] + [("Road paint", q) for q in lines]
regions += [("Street setts", [(-60.5, Y0), (-43.5, Y0), (-45.5, Y0 + 3.0), (-58.5, Y0 + 3.0)])]                  # the taxi lay-by
regions += [("Terrazzo", [(WX + 0.1, 118.0)] + shift(WALL, -0.12)[1:] + [(EX - 0.3, 94.0), (-46.0, 94.0), (-46.0, 118.0)]),
            ("Concrete", [(X0, 128.0), (-72.0, 128.0), (-72.0, Y1), (X0, Y1)])]
floors([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], "Wet tar", regions)
# the pavement gives way to setts where buses cross it, and the kerb goes down
s = Civic(1)
for m, x0, x1, y0, y1 in (("Street setts", GATE_S[0], GATE_S[1], 67.5, Y0), ("Street setts", -107.0, X0, GATE_W[0], GATE_W[1]), ("Street setts", -60.5, -43.5, 67.5, Y0)):
    s.quad(m, (x0, y0, G + 0.005), (x1, y0, G + 0.005), (x1, y1, G + 0.005), (x0, y1, G + 0.005), off=(0, 0, 0))
s.flush("Crossing")
for q in (((GATE_S[1], 67.5), (GATE_S[0], 67.5)), ((-107.0, GATE_W[1]), (-107.0, GATE_W[0])), ((-43.5, 67.5), (-60.5, 67.5))):
    ramp(q[1], q[0]) if q[0][1] == q[1][1] else ramp(q[0], q[1])
words("BUSES", -94.6, 73.4, 1.5, 0, 2.0); words("OUT", -100.0, 116.0, 1.5, 90, 1.8)
for x, y, yaw in ((-94.0, 80.0, 0), (-94.0, 100.0, 0)):
    lib.mesh([(-0.09, 0, 0), (0.09, 0, 0), (0.09, 2.2, 0), (0.45, 2.2, 0), (0, 3.6, 0), (-0.45, 2.2, 0), (-0.09, 2.2, 0)], [(0, 1, 2, 6), (3, 4, 5), (6, 2, 4)][:2], bpy.data.materials["Road paint"], "Arrow", loc=(x, y, G + 0.006), rot=(0, 0, math.radians(yaw)))

# ---------------------------------------------------------------- the terminal
s = Civic(11)
GLASS, POST, FRAME, LEAF = "Window glass", "steel", "Paint cream", "chip:bottle"
walk = divide(WALL, 1.72)
glazed = [i for i in range(len(walk) - 1) if walk[i][1] <= 118.2 or walk[i][0] > WX + 0.5]


def bay_glass(s, L, kind, seed_x):
    """One panel of the hall's glass wall, 0..L, its face at y 0."""
    z0, zt, z1 = 0.52, 2.86, Z0
    s.box(FRAME, -0.035, 0.035, -0.05, 0.10, 0, HALL + 0.1, "ktb")
    if kind == "door":
        for a, c in ((0.05, L / 2 - 0.006), (L / 2 + 0.006, L - 0.05)):                # a pair of doors: rails, a kick plate, a long brass pull
            s.ring(LEAF, [(a, 0.02), (c, 0.02), (c, 2.36), (a, 2.36)], [(a + 0.07, 0.24), (c - 0.07, 0.24), (c - 0.07, 2.28), (a + 0.07, 2.28)], 0.02, 0.06, out=0.06)
            F._glass(s, a + 0.06, c - 0.06, 0.22, 2.30, 0.045, 0.003)
            q = c - 0.11 if a < L / 2 - 0.2 and c < L / 2 else a + 0.11
            s.tube("brass", [(q, 0.02, 0.92), (q, -0.045, 0.95), (q, -0.045, 1.42), (q, 0.02, 1.45)], 0.014, 5)
        s.box(FRAME, 0, L, -0.02, 0.09, 2.38, 2.48, "klr")
        F._glass(s, 0.03, L - 0.03, 2.48, z1, 0.04, 0.003)
    else:
        F._glass(s, 0.03, L - 0.03, z0, zt, 0.04, 0.004); F._glass(s, 0.03, L - 0.03, zt, z1, 0.04, 0.004)
        s.box(FRAME, 0, L, -0.012, 0.07, zt - 0.025, zt + 0.025, "klr")
    F._glass(s, 0.03, L - 0.03, Z1, HALL + 0.05, 0.04, 0.004)
    with s.near(FINE):                                                                 # beads that hold the glass
        for q in (0.045, L - 0.045):
            s.box(FRAME, q - 0.010, q + 0.010, 0.012, 0.03, z0, z1, "ktb")


doors = set()
for i in glazed:
    m_ = ((walk[i][0] + walk[i + 1][0]) / 2, (walk[i][1] + walk[i + 1][1]) / 2)
    if m_[1] < SY + 0.01 and -52.4 < m_[0] < -44.5 or m_[0] == WX and any(abs(m_[1] - q) < 0.9 for q in (101.0, 106.2, 111.4)):
        doors.add(i)
lit_run = 0
with s.turn(0, 0, G):
    for i in range(len(walk) - 1):
        x, y, yaw, L = local(walk[i], walk[i + 1])
        inside_tower = abs((walk[i][0] + walk[i + 1][0]) / 2 - TX) < TW / 2 + 0.2 and y < SY + 0.1
        with s.turn(x, y, 0, yaw):
            if i in glazed:
                bay_glass(s, L, "door" if i in doors else "", i)
                if i not in doors:
                    s.box("Granite", 0, L, -0.09, 0.14, 0, 0.46, "kbrl"); s.box(POST, 0, L, -0.115, 0.14, 0.46, 0.52, "krl")
            else:                                                                      # the parcels end: a wall, a wide door, a hatch
                s.box("Granite", 0, L, -0.09, 0.14, 0, 0.46, "kbrl")
            if lit_run <= 0:
                now, lit_run = R.random() < 0.22, R.choice((2, 3, 3, 4))
            lit_run -= 1
            F._ribbon(s, 0.0, L, 6.42, 8.12, "Zinc", 1.0 if now else 0.0, "office", 0.10)
    s.box(POST, EX - 0.05, EX + 0.05, SY + 2.9, SY + 3.1, 0, HALL, "tb")
    # solid bands above the glass, with three bright ribs that run right round
    face = shift(WALL, 0.0)
    s.sweep("Stucco cream", face, [(0.0, HALL + 0.02), (0.06, HALL + 0.10), (0.06, 6.30), (0.0, 6.42), (-0.12, 6.42)], caps=False)
    s.sweep("Stucco cream", face, [(-0.12, 8.12), (0.0, 8.12), (0.06, 8.22), (0.06, 9.55)], caps=False)
    for z in (5.74, 5.92, 6.10, 8.62, 8.84, 9.06):
        s.sweep(POST, face, [(0.06, z), (0.105, z + 0.02), (0.105, z + 0.06), (0.06, z + 0.08)], caps=False)
    s.sweep("Dressed stone", face, [(0.06, 9.55), (0.14, 9.58), (0.14, 9.68), (-0.1, 9.74), (-0.36, 9.68), (-0.36, 9.55)], caps=False)
    s.sweep("Stucco cream", face, [(-0.34, 9.6), (-0.34, 9.0)], caps=False)
    # the parcels end of the west wall
    with s.turn(*local((WX, NY), (WX, 118.0))[:2], 0, -90):
        L = NY - 118.0
        s.wall("Stucco cream", 0, L, 0, HALL + 0.1, [(1.0, 5.0, 0, 3.4), (5.9, 7.2, 1.0, 2.5)], off=(3, 0, 0))
        s.reveal("Stucco cream", F._outline(1.0, 5.0, 0, 3.4), 0, 0.2, bottom=False)
        F.door(s, 3.0, 4.0, 3.4, 0, "roller", depth=0.16)
        s.reveal(POST, F._outline(5.9, 7.2, 1.0, 2.5), -0.02, 0.2); s.pane(6.55, 0.9, 1.0, 1.7, 1.5, "office", 1.0, 4); F._glass(s, 5.9, 7.2, 1.35, 2.5, 0.1)
        s.box("timber", 5.8, 7.3, -0.22, 0.16, 0.96, 1.02, "k")
        s.sign("parcels", 3.7, 0.0, 3.52, 2.1, lit=True, deep=0.10)
    # the back of the building: common brick
    B, H = "Brick common", 9.55
    for p, q, seed in (((EX, SY + 3), (EX, NY), 1), ((EX, NY), (WX, NY), 2)):
        x, y, yaw, L = local(p, q)
        with s.turn(x, y, 0, yaw):
            holes = []
            for k in range(int(L // 3.6)):
                c = 2.2 + k * 3.6
                if c + 1 > L: break
                holes += [(c - 0.65, c + 0.65, 6.3, 8.0, 0.0)] + ([(c - 0.55, c + 0.55, 1.5, 2.9, 0.0)] if (k * 7 + seed) % 3 and seed == 1 and 1 < k else [])
            dr = [(8.6, 0.95), (24.6, 1.0)] if seed == 1 else []
            holes = [h for h in holes if not any(abs((h[0] + h[1]) / 2 - c) < 1.3 and h[2] < 3 for c, _ in dr)] + [(c - w / 2, c + w / 2, 0, 2.3, 0.0) for c, w in dr]
            s.wall(B, 0, L, 0, H, holes, off=(0, 0, 0))
            for h in holes:
                o = F._outline(*h[:4]); s.reveal(B, o, 0, 0.16, bottom=h[2] > 0)
                if h[2] > 0:
                    F.window(s, (h[0] + h[1]) / 2, h[2], h[1] - h[0], h[3] - h[2], "steel", 0, "Paint dark", R.random() < 0.16, "office", plain=h[2] > 4)
                    F._sill(s, (h[0] + h[1]) / 2, h[2], h[1] - h[0]); F._lintel(s, (h[0] + h[1]) / 2, h[3], h[1] - h[0], "Concrete", 0.18)
                else:
                    F.door(s, (h[0] + h[1]) / 2, h[1] - h[0], 2.3, 0, "steel", "Paint dark", "Paint dark", 0.12, 0, False, 0.1); F._lintel(s, (h[0] + h[1]) / 2, h[3], h[1] - h[0], "Concrete", 0.2)
            s.sweep("Dressed stone", [(0, 0), (L, 0)], [(0, H), (0.08, H + 0.02), (0.08, H + 0.10), (-0.36, H + 0.12), (-0.36, H)])
            s.quad(B, (L, 0.34, 9.0), (0, 0.34, 9.0), (0, 0.34, H), (L, 0.34, H))
            for q_ in (5.6, L * 0.55, L - 1.2):
                F.downpipe(s, q_, 0, 9.0)
            if seed == 1:
                F.aircon(s, 15.0, 3.2, 0, "wall"); F.aircon(s, 27.5, 3.4, 0, "wall")
                s.tube("Zinc", [(1.5, -0.08, 5.2), (L - 1, -0.08, 5.1)], 0.045, 6); s.tube("Zinc", [(1.5, -0.08, 5.36), (18.0, -0.08, 5.3), (18.0, -0.08, 0.4)], 0.03, 6)
    s.prism("Tar roof", [(x, y) for x, y in shift(WALL, -0.3)] + [(EX - 0.3, NY - 0.3), (WX + 0.3, NY - 0.3)], 8.9, 9.02, "z")
    # what stands on the roof
    F.penthouse(s, -44, 116, 9.02, 3.0, 3.6, 2.5, "Brick common", True, "box"); F.aircon(s, -52, 9.02, 119, "roof"); F.aircon(s, -49.6, 9.02, 119.4, "roof"); F.vents(s, -57, 112, 9.02, 5, 4.0)
    F.skylight(s, -53, 104, 9.02, 5.0, 2.2, True); F.skylight(s, -53, 98, 9.02, 5.0, 2.2, False); F.skylight(s, -45, 106, 9.02, 3.0, 2.0, False)
    s.box("Zinc", -58.5, -57.4, 104, 118, 9.25, 9.85, "b")
    for y in (105, 109, 113, 117):
        s.box("Ironwork", -58.6, -57.3, y, y + 0.1, 9.02, 9.25, "tb")

    # ------------------------------------------------------------ the canopy
    poly = CANOPY + WALL[::-1][:]
    s.prism("chip:ivory", CANOPY + [(EX - 0.02, SY + 3)] + WALL[::-1][1:], Z0 + 0.06, Z0 + 0.10, "z", ends=2, sides=False)
    s.prism("Tar roof", shift(CANOPY, -0.12)[1:-1] + [(EX - 0.02, SY + 2.9)] + shift(WALL, 0.02)[::-1][1:-1], Z1 - 0.10, Z1 - 0.06, "z", sides=False)
    out = divide(CANOPY, 6)
    s.sweep("chip:ivory", out, [(-0.45, Z0 + 0.06), (-0.40, Z0), (-0.10, Z0), (0.0, Z0 + 0.05)], caps=False)
    s.sweep(POST, out, [(0.0, Z0 + 0.05), (0.05, Z0 + 0.06), (0.05, Z0 + 0.13), (0.015, Z0 + 0.14), (0.015, Z0 + 0.32), (0.05, Z0 + 0.33), (0.05, Z0 + 0.42), (-0.12, Z1), (-0.12, Z1 - 0.10)], caps=False)
    s.sweep("neon.red", out, [(0.018, Z0 + 0.205), (0.05, Z0 + 0.215), (0.05, Z0 + 0.245), (0.018, Z0 + 0.255)], caps=False)
    # its columns: one row, thin at the foot, opening like a lily under the slab
    ring = divide([q for q in shift(CANOPY, -2.35)[2:-2]], 1.0)
    acc, last = 5.0, ring[0]
    COLS = []
    for q in ring[1:]:
        acc += math.hypot(q[0] - last[0], q[1] - last[1]); last = q
        if acc >= 6.0 and not (-54.0 < q[0] < -44.5 and q[1] < SY):
            COLS.append(q); acc = 0.0
    COLS += [(-53.6 + 1.0, SY - CO + 2.35), (-43.9, SY - CO + 2.35)]
    for x, y in COLS:
        s.lathe("chip:cream", x, y, [(0.15, 0.30), (0.17, 2.6), (0.21, 3.2), (0.32, 3.62), (0.52, 3.90), (0.86, Z0 + 0.055)], 14)
        s.lathe("steel", x, y, [(0.185, 0.0), (0.185, 0.30), (0.15, 0.32)], 14)
    # light under it: a row of opal dishes let into the soffit, and a cold strip along the wall
    n = 0
    for k, off in ((1.25, 0), (4.6, 1)):
        ln = divide(shift(CANOPY, -k)[2:-2], 0.5); acc = 1.0 + off * 1.4
        for a, c in zip(ln, ln[1:]):
            acc += math.hypot(c[0] - a[0], c[1] - a[1])
            if acc > 3.0:
                acc = 0.0
                if abs(c[0] - TX) < TW / 2 + 0.5 and c[1] > TY - TW / 2 - 0.5: continue
                s.lathe("glow:white", c[0], c[1], [(0.0, Z0 + 0.02), (0.20, Z0 + 0.03), (0.24, Z0 + 0.058)], 12); s.lathe(POST, c[0], c[1], [(0.24, Z0 + 0.03), (0.30, Z0 + 0.03), (0.30, Z0 + 0.06)], 12)
                n += 1
                if n % 2 == 0:
                    light("point", (c[0], c[1], G + Z0 - 0.42), kelvin(3900), 170, "night", 0.18, name="Canopy light")
s.flush("Terminal")

# ---------------------------------------------------------------- the tower
s = Civic(12)
with s.turn(TX, TY, G):
    h = TW / 2
    sq = lambda q: [(-q, -q), (q, -q), (q, q), (-q, q)]                                  # noqa: E731
    s.sweep("Granite", sq(h + 0.08), [(0, 0), (0, 0.9), (-0.08, 0.96)], closed=True)
    for yaw in (0, 90, 180, 270):
        with s.turn(0, 0, 0, yaw):
            zc = 22.6                                                                  # the middle of the dial
            s.wall("Stucco cream", -h, h, 0.9, 25.2, [(-0.75, 0.75, 5.2, 19.6)], y=-h, off=(yaw / 7, 0, 0))
            s.reveal("Stucco cream", F._outline(-0.75, 0.75, 5.2, 19.6), -h, -h + 0.28)
            for x in (-h + 0.32, h - 0.32):                                            # fluted piers at the corners
                for d in (-0.17, 0.0, 0.17):
                    s.box("Stucco cream", x + d - 0.055, x + d + 0.055, -h - 0.10, -h, 0.96, 26.2, "kb")
            if yaw == 0:                                                               # posters in brass-edged cases, where people wait
                for x, nme in ((-0.95, "poster2"), (0.0, "times1"), (0.95, "poster1")):
                    s.block("brass", x - 0.43, x + 0.43, -h - 0.05, -h, 1.18, 2.36, 0.01, ""); s.pic(nme, x, -h - 0.054, 1.22, 0.78, 1.10)
            if yaw in (0, 180):                                                        # a slot of opal glass the height of the tower
                n = 11; q = 14.4 / n
                for k in range(n):
                    dead = (k == 8 and yaw == 0)
                    if not dead:
                        s.pic("opal.tall", 0, -h + 0.16, 5.2 + k * q + 0.03, 1.36, q - 0.06, sheet="shop")
                    else:
                        s.quad("chip:grey", (-0.68, -h + 0.16, 5.2 + k * q), (0.68, -h + 0.16, 5.2 + k * q), (0.68, -h + 0.16, 5.2 + k * q + q), (-0.68, -h + 0.16, 5.2 + k * q + q))
                    s.box(POST, -0.75, 0.75, -h + 0.02, -h + 0.18, 5.2 + k * q - 0.035, 5.2 + k * q + 0.035, "klr")
                for x in (-0.72, 0.0, 0.72):
                    s.box(POST, x - 0.03, x + 0.03, -h - 0.03, -h + 0.18, 5.2, 19.6, "ktb")
            else:
                s.quad("Paint dark", (-0.75, -h + 0.27, 5.2), (0.75, -h + 0.27, 5.2), (0.75, -h + 0.27, 19.6), (-0.75, -h + 0.27, 19.6))
            s.prism("Paint dark", [(1.9 * math.cos(a), zc + 1.9 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)], -h - 0.06, -h, "y")
            s.clock(0, -h - 0.05, zc, 1.62, rim=POST)
    for z in (20.1, 20.35, 25.2, 25.45, 25.7):
        s.sweep(POST, sq(h), [(0.0, z), (0.16, z + 0.02), (0.16, z + 0.11), (0.0, z + 0.13)], closed=True)
    s.sweep("Dressed stone", sq(h), [(0.0, 26.0), (0.18, 26.05), (0.18, 26.2), (-0.55, 26.45)], closed=True)
    s.sweep("Stucco cream", sq(h - 0.55), [(0, 26.4), (0, 27.7)], closed=True); s.sweep("Dressed stone", sq(h - 0.55), [(0.0, 27.7), (0.12, 27.72), (0.12, 27.86), (-0.6, 28.05)], closed=True)
    for yaw in (0, 90, 180, 270):
        with s.turn(0, 0, 0, yaw):
            for x in (-1.2, -0.72, -0.24, 0.24, 0.72, 1.2):
                s.box("Stucco cream", x - 0.10, x + 0.10, -h + 0.42, -h + 0.55, 26.42, 27.7, "kb")
    s.sweep("Stucco cream", sq(h - 1.2), [(0, 28.0), (0, 28.9)], closed=True); s.sweep("Verdigris", sq(h - 1.2), [(0.0, 28.9), (0.10, 28.9), (0.10, 29.0), (-1.1, 29.6), (-1.18, 29.6)], closed=True)
    s.lathe("Zinc", 0, 0, [(0.10, 29.5), (0.07, 31.0), (0.045, 34.5), (0.0, 34.6)], 7); s.lathe("glow:red", 0, 0, [(0, 34.6), (0.10, 34.66), (0.10, 34.84), (0, 34.9)], 8)
s.flush("Tower")
for yaw, dx, dy in ((0, 0, -1), (90, 1, 0), (180, 0, 1), (270, -1, 0)):
    c = (TX + dx * (TW / 2 + 1.7), TY + dy * (TW / 2 + 1.7), G + 22.6)
    light("point", c, kelvin(3000), 130, "night", 0.8, name="Dial light")
    if dx:
        for k, ch in enumerate("BUS"):
            with at(TX + dx * (TW / 2 + 0.02), TY, G + 16.8 - k * 3.0, yaw):
                letters3d(ch, 2.45, "red", deep=0.26, tube=0.04, halo=False)
        light("area", (TX + dx * (TW / 2 + 1.3), TY, G + 14.5), shops.THROW["red"], 620, "night", 1.2, aim=(TX, TY, G + 14.5), size_y=8, name="Letters light")
light("area", (TX, TY - TW / 2 - 0.5, G + 11), kelvin(3000), 160, "night", 1.2, aim=(TX, TY - 20, G + 3), size_y=10, name="Slot light")

# ---------------------------------------------------------------- the name, over the front and over the yard
s = Civic(13)
def name_rail(s, L):
    s.box(POST, -L / 2, L / 2, -0.10, 0.02, 0.10, 0.20); s.box(POST, -L / 2, L / 2, -0.06, 0.0, 0.92, 0.98)
    for k in range(int(L // 1.6) + 1):
        x = -L / 2 + 0.2 + k * (L - 0.4) / int(L // 1.6)
        s.bar(POST, (x, 0.0, 0.0), (x, 0.0, 1.0), 0.05); s.bar(POST, (x, 0.02, 0.9), (x, 0.9, 0.0), 0.035)
with s.turn(-45.6, SY - CO + 0.5, G + Z1 - 0.06):
    name_rail(s, 12.6)
with s.turn(WX - CO + 0.55, 108.5, G + Z1 - 0.06, -90):
    name_rail(s, 12.6)
s.flush("Name rails")
with at(-45.6, SY - CO + 0.40, G + Z1 + 0.14):
    letters3d("BUS STATION", 1.35, "red", watts=70)
with at(WX - CO + 0.45, 108.5, G + Z1 + 0.14, -90):
    letters3d("BUS STATION", 1.35, "red", dead=(6,), watts=70)

# ---------------------------------------------------------------- the waiting hall
s = Civic(21)
HOLES = [(0.9, 5.1, 1.0, 2.7)] + [(6.6 + k * 2.0, 8.0 + k * 2.0, 1.12, 2.35) for k in range(5)] + [(18.6, 20.6, 1.12, 2.35)]
CREAMS = "chip:cream"
with s.turn(0, 0, G):
    hall = [(WX + 0.12, 118.0)] + shift(WALL, -0.14)[1:] + [(EX - 0.3, 94.0), (-46.0, 94.0), (-46.0, 118.0)]
    s.prism("chip:cream", hall, HALL, HALL + 0.02, "z", ends=2, sides=False)
    for y in (95.2, 101.0, 106.8, 112.6):                                                # beams under the ceiling
        s.box("chip:cream", WX + 0.2, -46, y - 0.18, y + 0.18, HALL - 0.32, HALL, "tlr")
    s.box("chip:cream", -46.0, EX - 0.3, 93.8, 94.0, HALL - 0.32, HALL, "tlr")

    def panelled(L, holes=(), tall=1.12):
        """An inside wall: green tiles as high as a hand, a timber rail, plaster above."""
        low = [h for h in holes if h[2] < tall]
        s.wall("tile", 0, L, 0, tall, low); s.wall(CREAMS, 0, L, tall, HALL, holes, off=(1, 0, 0))
        xs = [0] + [e for h in sorted(low) for e in h[:2]] + [L]
        for a, c in zip(xs[::2], xs[1::2]):
            s.box("timber", a, c, -0.035, 0, tall - 0.03, tall + 0.05, "k")
            s.box("Granite", a, c, -0.025, 0, 0, 0.14, "k")
        s.box("chip:oxblood", 0, L, -0.012, 0, 3.02, 3.10, "k"); s.box("chip:mustard", 0, L, -0.010, 0, 3.14, 3.18, "k")

    with s.turn(-46.0, 118.0, 0, -90):
        panelled(24.0, HOLES)
        for i, h in enumerate(HOLES):
            c, w = (h[0] + h[1]) / 2, h[1] - h[0]
            s.reveal("timber", F._outline(*h[:4]), 0, 0.22)
            if i == 0:                                                                 # left luggage: racks behind a counter
                s.box("timber", h[0] - 0.1, h[1] + 0.1, -0.30, 0.25, 0.98, 1.05)
                s.quad("Paint cream", (h[0] - 0.6, 2.3, 0.6), (h[1] + 0.6, 2.3, 0.6), (h[1] + 0.6, 2.3, 3.2), (h[0] - 0.6, 2.3, 3.2)); s.quad("Paint cream", (h[0] - 0.6, 0.2, 3.0), (h[0] - 0.6, 2.3, 3.0), (h[1] + 0.6, 2.3, 3.0), (h[1] + 0.6, 0.2, 3.0))
                s.quad("Paint cream", (h[0] - 0.6, 0.22, 0.6), (h[0] - 0.6, 2.3, 0.6), (h[0] - 0.6, 2.3, 3.2), (h[0] - 0.6, 0.22, 3.2)); s.quad("Paint cream", (h[1] + 0.6, 2.3, 0.6), (h[1] + 0.6, 0.22, 0.6), (h[1] + 0.6, 0.22, 3.2), (h[1] + 0.6, 2.3, 3.2))
                for z in (0.95, 1.62, 2.28):
                    s.box("timber", h[0] - 0.5, h[1] + 0.5, 1.75, 2.28, z, z + 0.04)
                for x in (h[0] - 0.4, c, h[1] + 0.4):
                    s.box("timber", x - 0.03, x + 0.03, 1.72, 1.76, 0.6, 3.0, "k")
                continue
            on = i in (2, 6)
            s.pane(c, 1.3, h[2] - 0.2, w + 0.8, 1.7, "office", 1.0 if on else 0.25, 5 + i, 0.9)
            s.box("timber", h[0] - 0.12, h[1] + 0.12, -0.32, 0.22, h[2] - 0.05, h[2] + 0.01)
            s.ring("brass", F._outline(h[0], h[1], h[2] + 0.01, h[3]), F._inset(F._outline(h[0], h[1], h[2] + 0.01, h[3]), 0.05), -0.02, 0.06, out=0.0)
            for q in range(1, 6):
                x = h[0] + w * q / 6
                if q != 3 or not on:
                    s.box("brass", x - 0.008, x + 0.008, 0.03, 0.05, h[2] + (0.32 if on else 0.02), h[3] - 0.04, "ktb")
            s.box("brass", h[0], h[1], 0.02, 0.06, h[2] + 0.30, h[2] + 0.34, "klr")
            if not on:
                s.quad("chip:bottle", (h[0], 0.10, h[2] + 0.34), (h[1], 0.10, h[2] + 0.34), (h[1], 0.10, h[3]), (h[0], 0.10, h[3]))
                with s.near(45):
                    s.pic("closed", c, 0.0, h[2] + 0.06, 0.42)
            for x in (h[0] - 0.30, h[1] + 0.30):
                if x < 17 or x > 18:
                    s.box("timber", x - 0.05, x + 0.05, -0.06, 0, h[2], 3.0, "k")
        s.sign("tickets", 11.3, 0, 2.52, 2.35, lit=True, deep=0.12); s.sign("luggage", 3.0, 0, 3.22, 2.6, lit=True, deep=0.12)
        s.sign("enquiries", 19.6, 0, 2.52, 1.7, lit=True, deep=0.12)
        s.block("Paint dark", 8.1, 14.5, -0.24, 0, 3.24, 5.12, 0.03, ""); s.pic("board", 11.3, -0.245, 3.30, 4.13, 1.77, True)
        s.pic("poster0", 8.66, -0.246, 3.62, 0.8, 1.2, False); s.pic("poster1", 13.94, -0.246, 3.62, 0.8, 1.2, False)
        s.pic("times0", 16.95, -0.03, 1.3, 0.75); s.pic("times1", 17.75, -0.03, 1.3, 0.75)
        s.sign("map", 22.3, 0, 1.35, 2.0, deep=0.05); s.clock(19.6, -0.02, 4.1, 0.48, rim="brass")
    with s.turn(WX + 0.1, 118.0, 0, 0):                                                  # north wall: lockers, machines, telephones
        panelled(19.9)
        for k, x in enumerate((2.0, 3.94, 5.88)):
            s.box("chip:teal", x - 0.97, x + 0.97, -0.50, 0, 0.06, 2.06, "kb"); s.pic("lockers", x, -0.505, 0.10, 1.92, 1.92)
            s.box("Granite", x - 0.97, x + 0.97, -0.46, 0, 0, 0.06, "kbt")
        for x, n, c in ((8.0, "drinks", "chip:oxblood"), (9.2, "sweets", "chip:navy")):
            s.box(c, x - 0.48, x + 0.48, -0.70, 0, 0.0, 1.95, "kb"); s.pic(n, x, -0.705, 0.06, 0.92, 1.84, True)
        for x in (11.4, 12.5, 13.6):                                                     # three telephone booths in walnut
            s.box("timber", x - 0.53, x - 0.48, -0.92, 0, 0, 2.3, "kb"); s.box("timber", x + 0.48, x + 0.53, -0.92, 0, 0, 2.3, "kb"); s.box("timber", x - 0.53, x + 0.53, -0.92, 0, 2.3, 2.36, "k")
            s.quad("chip:tan", (x - 0.48, -0.03, 0), (x + 0.48, -0.03, 0), (x + 0.48, -0.03, 2.3), (x - 0.48, -0.03, 2.3)); s.quad("glow:white", (x - 0.2, -0.3, 2.29), (x - 0.2, -0.6, 2.29), (x + 0.2, -0.6, 2.29), (x + 0.2, -0.3, 2.29))
            s.box("chip:black", x - 0.13, x + 0.13, -0.16, -0.03, 1.15, 1.62, "k"); s.tube("chip:black", [(x - 0.19, -0.13, 1.22), (x - 0.20, -0.17, 1.40), (x - 0.19, -0.13, 1.58)], 0.022, 5); s.box("timber", x - 0.4, x + 0.4, -0.35, -0.03, 0.95, 0.99, "k")
            if x != 12.5:                                                               # doors folded shut, one left open
                s.ring("timber", F._outline(x - 0.48, x + 0.48, 0.02, 2.28), F._inset(F._outline(x - 0.48, x + 0.48, 0.02, 2.28), 0.09), -0.90, -0.86); s.box("timber", x - 0.03, x + 0.03, -0.90, -0.86, 0.1, 2.2, "ktb"); s.quad(GLASS, (x - 0.4, -0.88, 0.7), (x + 0.4, -0.88, 0.7), (x + 0.4, -0.88, 2.2), (x - 0.4, -0.88, 2.2)); s.box("timber", x - 0.42, x + 0.42, -0.895, -0.865, 0.1, 0.72, "k")
        s.sign("phones", 12.5, -0.80, 2.42, 2.2, lit=True, deep=0.10)
        s.pic("poster2", 15.4, -0.01, 1.35, 1.0); s.pic("poster0", 16.7, -0.01, 1.35, 1.0); s.pic("travel1", 18.0, -0.01, 1.35, 1.0, sheet="shop"); s.pic("smoke", 16.7, -0.01, 3.4, 0.8)
        s.lathe("chip:white", 18.9, -0.5, [(0.26, 0), (0.26, 0.10), (0.08, 0.16), (0.07, 1.25), (0.22, 1.30), (0.22, 1.72), (0, 1.80)], 12); s.pic("scale", 18.9, -0.73, 1.33, 0.34)
    with s.turn(-46.0, 94.0, 0, 0):                                                      # the lobby's wall
        panelled(7.7); s.sign("map", 2.2, 0, 1.35, 1.9, deep=0.05); s.pic("poster1", 4.1, -0.01, 1.35, 1.0); s.pic("poster2", 5.4, -0.01, 1.35, 1.0); s.sign("lastbus", 3.9, 0, 3.4, 3.0, lit=True, deep=0.10)
    with s.turn(EX - 0.3, 94.0, 0, -90):
        panelled(5.0); s.pic("travel0", 1.4, -0.01, 1.35, 1.0, sheet="shop"); s.pic("poster0", 2.8, -0.01, 1.35, 1.0)
    # two columns, and a round paper stall between them, shut for the night
    for x, y in ((-56.2, 98.1), (-56.2, 109.7)):
        s.lathe("Granite", x, y, [(0.42, 0), (0.42, 0.5), (0.36, 0.54)], 16); s.lathe("chip:cream", x, y, [(0.34, 0.54), (0.33, 4.6), (0.42, 5.0), (0.75, HALL)], 16); s.lathe("brass", x, y, [(0.365, 0.54), (0.365, 0.62), (0.34, 0.63)], 16)
    kx, ky = -53.6, 90.6
    oct_ = [(kx + 1.35 * math.cos(math.radians(22.5 + 45 * k)), ky + 1.35 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    s.prism("timber", oct_, 0.0, 1.0, "z"); s.prism("timber", [(kx + (x - kx) * 1.12, ky + (y - ky) * 1.12) for x, y in oct_], 1.0, 1.05, "z", ends=2)
    s.prism("Zinc", [(kx + (x - kx) * 0.96, ky + (y - ky) * 0.96) for x, y in oct_], 1.05, 2.35, "z"); s.prism("chip:oxblood", [(kx + (x - kx) * 1.2, ky + (y - ky) * 1.2) for x, y in oct_], 2.35, 2.72, "z", ends=2)
    for k in range(8):
        a, c = oct_[k], oct_[(k + 1) % 8]; x, y, yaw, L = local((kx + (a[0] - kx) * 1.2, ky + (a[1] - ky) * 1.2), (kx + (c[0] - kx) * 1.2, ky + (c[1] - ky) * 1.2))
        with s.turn(x, y, 0, yaw):
            s.pic("kiosk", L / 2, -0.006, 2.43, L * 0.94, 0.21, True)
        with s.near(45):
            x, y, yaw, L = local((kx + (a[0] - kx) * 0.96, ky + (a[1] - ky) * 0.96), (kx + (c[0] - kx) * 0.96, ky + (c[1] - ky) * 0.96))
            with s.turn(x, y, 0, yaw):
                for q in range(9): s.box("Zinc", 0, L, -0.018, 0, 1.08 + q * 0.14, 1.14 + q * 0.14, "klr")
    # benches: two people back to back, slats bent to a curve, cast ends
    for x, y, yaw in ((-61.4, 97.0, 90), (-61.4, 103.6, 90), (-61.4, 110.2, 90), (-50.6, 99.0, 90), (-50.6, 105.6, 90), (-50.6, 112.2, 90)):
        with s.turn(x, y, 0, yaw):
            for sg in (0, 180):
                with s.turn(0, 0, 0, sg):
                    prof = [(-0.56, 0.42), (-0.52, 0.45), (-0.30, 0.42), (-0.12, 0.43), (-0.06, 0.55), (-0.02, 0.95), (-0.0, 1.02)]
                    s.add("timber", [(e, a, z) for e in (-1.9, 1.9) for a, z in prof], [(i, i + 7, i + 8, i + 1) for i in range(6)])
                    s.box("timber", -1.9, 1.9, -0.55, -0.50, 0.36, 0.43, "kt")
                    for e in (-1.9, -0.64, 0.64, 1.9):
                        s.prism("Ironwork", [(-0.50, 0), (-0.42, 0), (-0.38, 0.30), (0.0, 0.34), (0.0, 0.42), (-0.52, 0.42)], e - 0.025, e + 0.025, "x", ends=2); s.tube("Ironwork", [(e, -0.50, 0.42), (e, -0.50, 0.62), (e, -0.42, 0.66), (e, -0.05, 0.66)], 0.016, 5)
    # opal bowls under the ceiling
    for x in (-61.4, -56.2, -50.6):
        for y in (92.4, 98.1, 103.9, 109.7, 115.2):
            if x == -56.2 and y in (98.1, 109.7): continue
            s.lathe("glow:white", x, y, [(0.0, HALL - 0.52), (0.26, HALL - 0.48), (0.42, HALL - 0.36), (0.45, HALL - 0.26)], 14); s.lathe("brass", x, y, [(0.45, HALL - 0.26), (0.48, HALL - 0.25), (0.45, HALL - 0.22), (0.10, HALL - 0.16), (0.05, HALL)], 14)
    for x in (-42.8, -40.6): s.lathe("glow:white", x, 89.6, [(0.0, HALL - 0.52), (0.26, HALL - 0.48), (0.42, HALL - 0.36), (0.45, HALL - 0.26)], 14)
s.flush("Hall")
for x, y, w in ((-61, 95, 620), (-61, 106, 620), (-61, 114.5, 520), (-51, 97, 620), (-51, 107, 620), (-50, 90, 520), (-41.5, 90, 380)):
    light("area", (x, y, G + HALL - 0.6), kelvin(3700), w * 2.6, "night", 2.2, aim=(x, y, 0), name="Hall light")
light("area", (-44.9, 115.0, G + 2.9), kelvin(3000), 70, "night", 1.0, aim=(-44.9, 115, 0), name="Luggage light")
with near(50):                                                                          # what was handed in, and what was left behind
    g = shops.Bag(random.Random(4))
    with g.at(-46.0, 118.0, G, -90):
        for z in (0.99, 1.66, 2.32):
            x = 0.7
            while x < 5.0:
                w = R.uniform(0.42, 0.66)
                if R.random() < 0.72: shops.i_suitcase(g, x + w / 2, 2.0, z, R, w)
                x += w + 0.08
    with g.at(-60.55, 98.4, G, 80): shops.i_suitcase(g, 0, 0, 0, random.Random(8), 0.6)
    for x, y in ((-64.6, 116.4), (-39.2, 92.9), (-47.0, 95.2)):
        shops.i_plant(g, x, y, G, R, 0.95)
    g.done("Left things")

# ---------------------------------------------------------------- the yard
s = Civic(31)
def low_wall(L, seed):
    """Brick to the knee, iron bars above it."""
    F.wall_strip(s, L, 0.85, "Brick common", "Dressed stone", 0.3, piers=3.4)
    for z in (1.10, 1.95):
        s.box("Ironwork", 0, L, 0.13, 0.17, z, z + 0.035, "lr")
    n = round(L / 3.4)
    for k in range(n + 1):
        x = min(max(L * k / n, 0.05), L - 0.05); s.box("Ironwork", x - 0.035, x + 0.035, 0.115, 0.185, 1.0, 2.12, "b"); s.lathe("Ironwork", x, 0.15, [(0.05, 2.12), (0.055, 2.16), (0.0, 2.26)], 6)
    with s.near(70):
        for k in range(int(L / 0.14)):
            x = 0.09 + k * 0.14; s.box("Ironwork", x - 0.009, x + 0.009, 0.141, 0.159, 0.99, 2.08, "tb")
for p, q in (((X0, Y0), (GATE_S[0], Y0)), ((GATE_S[1], Y0), (-73.4, Y0)), ((X0, 127.9), (X0, GATE_W[1])), ((X0, GATE_W[0]), (X0, Y0 + 0.31))):
    x, y, yaw, L = local(p, q)
    with s.turn(x, y, G - 0.03, yaw):
        low_wall(L, int(x))
for x, y in ((GATE_S[0] - 0.02, Y0 + 0.3), (GATE_S[1] + 0.02, Y0 + 0.3), (X0 + 0.3, GATE_W[1] + 0.02), (X0 + 0.3, GATE_W[0] - 0.02)):     # gate piers with a globe on each
    with s.turn(x, y, G):
        e = 0.33
        s.box("Brick common", -e, e, -e, e, 0, 2.5, "tb"); s.box("Granite", -e - 0.03, e + 0.03, -e - 0.03, e + 0.03, 0, 0.5, "b"); s.box("Dressed stone", -e - 0.08, e + 0.08, -e - 0.08, e + 0.08, 2.5, 2.62, "")
        s.lathe("Ironwork", 0, 0, [(0.10, 2.62), (0.06, 2.68), (0.05, 2.80), (0.10, 2.83)], 8); s.lathe("glow:white", 0, 0, [(0.10, 2.83), (0.20, 2.95), (0.22, 3.06), (0.17, 3.18), (0.0, 3.27)], 10)
with s.turn(GATE_S[0] - 3.0, Y0 - 0.0, G): s.pic("busesonly", 0, -0.03, 1.12, 2.0)
with s.turn(X0, 124.4, G, -90): s.pic("noentry", 0, -0.03, 1.12, 1.5)
# the board by the gate
with s.turn(-85.6, 71.9, G):
    s.box("Granite", -1.5, 1.5, -0.35, 0.35, 0, 0.35, "b")
    for x in (-1.32, 1.32): s.box(POST, x - 0.07, x + 0.07, -0.07, 0.07, 0.35, 4.5, "b")
    for sg in (0, 180):
        with s.turn(0, 0, 0, sg):
            s.block("Paint dark", -1.25, 1.25, -0.13, 0, 1.1, 4.4, 0.02, ""); s.pic("transit", 0, -0.135, 3.92, 2.3, 0.383, True); s.pic("map", 0, -0.135, 2.12, 2.3, 1.7, True); s.pic("wayout", 0, -0.135, 1.22, 2.1, 0.66, True) if sg else s.pic("lastbus", 0, -0.135, 1.24, 2.3, 0.6, True)
# signs over the bays
for i, y in enumerate(NOSE):
    with s.turn(WX - CO + 0.55, y, G, -90):
        for x in (-0.28, 0.28): s.bar("Ironwork", (x, 0.06, 3.55), (x, 0.06, Z0 + 0.03), 0.02)
        s.box("Paint dark", -0.40, 0.40, 0.0, 0.12, 2.82, 3.56, "")
        for sg, yy in ((0, 0.0), (180, 0.12)):
            with s.turn(0, yy, 0, sg): s.pic(f"bay{i + 1}", 0, -0.005, 2.86, 0.66, 0.66, True)
    with s.turn(WX - CO + 1.7, y + 1.4, G, -90):                                          # a timetable on two legs at each
        for x in (-0.44, 0.44): s.box(POST, x - 0.025, x + 0.025, -0.025, 0.025, 0, 2.05, "b")
        s.box("Paint dark", -0.42, 0.42, -0.03, 0.03, 0.95, 2.0, "")
        for sg in (0, 180):
            with s.turn(0, 0, 0, sg): s.pic(f"times{(i + (sg > 0)) % 3}", 0, -0.034, 0.99, 0.70, 0.96)
s.flush("Yard")
light("area", (-85.6, 70.6, G + 3.0), kelvin(3300), 60, "night", 1.6, aim=(-85.6, 60, 0), name="Board light")
light("area", (-85.6, 73.2, G + 3.0), kelvin(3300), 60, "night", 1.6, aim=(-85.6, 90, 0), name="Board light")
for x, y in ((GATE_S[0], Y0 + 0.3), (GATE_S[1], Y0 + 0.3), (X0 + 0.3, GATE_W[1]), (X0 + 0.3, GATE_W[0])):
    light("point", (x, y, G + 3.55), kelvin(3000), 170, "night", 0.2, name="Gate globe")
with at((GATE_S[0] + GATE_S[1]) / 2, Y0 + 0.62, G): F.gate(w=9.0, h=2.0, y=0.0, kind="iron", open_=91, posts=False)
with at(X0 + 0.62, sum(GATE_W) / 2, G, -90): F.gate(w=9.0, h=2.0, y=0.0, kind="iron", open_=91, posts=False)
yard_lamp(-101.9, 101.0, 90, 9.5, 11000); yard_lamp(-80.0, 73.0, 170, 9.5, 11000); yard_lamp(-101.2, 126.4, 30, 9.0, 8000)
BLUE = (0.030, 0.075, 0.16)
for i, k, c in ((1, 0.0, None), (3, 0.5, BLUE)):
    q = (WX - CO - 1.0 - H_[0] * (5.45 + k), NOSE[i] - H_[1] * (5.45 + k))
    thing("bus", q[0], q[1], G, BAY + R.uniform(-1.2, 1.2), c)
thing("bus", -101.6, 86.0, G, 180.8)
thing("taxi", -52.2, 72.25, G, -90.8)

# ---------------------------------------------------------------- the garage
def roof_light(s, x, y, z, w, d, lit):
    with s.turn(x, y, 0, 90): F.skylight(s, 0, 0, z, w, d, lit)
s = Civic(41)
GX, GY, GH = -72.0, 127.9, 7.4
WALLG = [(GX, Y1), (X0 + 4, Y1)] + curve(X0 + 4, Y1 - 4, 4, 90, 180, 15)[1:] + [(X0, GY), (GX, GY)]
with s.turn(0, 0, G):
    x, y, yaw, L = local(WALLG[0], WALLG[1])
    with s.turn(x, y, 0, yaw):                                                          # Park Street: high shop windows between piers
        n = 6; p = L / n
        holes = [(k * p + 0.75, (k + 1) * p - 0.75, 2.5, 5.1, 0) for k in range(n)]
        s.wall("Stucco cream", 0, L, 0.9, 6.0, holes); s.box("Granite", 0, L, -0.07, 0, 0, 0.9, "kblr")
        for k, h in enumerate(holes):
            s.reveal("Stucco cream", F._outline(*h[:4]), 0, 0.2); F.window(s, (h[0] + h[1]) / 2, h[2], h[1] - h[0], h[3] - h[2], "steel", 0, "Paint dark", k in (1, 2, 4), "office", 0.2, dress="bare"); F._sill(s, (h[0] + h[1]) / 2, h[2], h[1] - h[0])
            s.box("Stucco cream", k * p - 0.32, k * p + 0.32, -0.12, 0, 0.9, 6.0, "ktb") if k else None
        for k, nme in ((0, "poster2"), (1, "poster1"), (3, "poster0"), (4, "poster2")):
            c = (k + 0.5) * p; s.sign(nme, c - 0.62, 0, 0.98, 0.92, deep=0.05); s.sign("times%d" % (k % 3), c + 0.62, 0, 1.0, 0.95, deep=0.05)
        s.pic("transit", L / 2, -0.10, 6.18, 6.6, 1.0)
    arc_ = curve(X0 + 4, Y1 - 4, 4, 90, 180, 15)
    s.sweep("Granite", arc_ + [(X0, GY)], [(0.07, 0), (0.07, 0.9), (0, 0.9)], caps=False); s.sweep("Stucco cream", arc_, [(0, 0.9), (0, 6.0)], caps=False)
    for z in (2.4, 2.62, 2.84, 4.6, 4.82, 5.04): s.sweep(POST, arc_, [(0.0, z), (0.05, z + 0.02), (0.05, z + 0.07), (0.0, z + 0.09)], caps=False)
    x, y, yaw, L = local((X0, Y1 - 4), (X0, GY))
    with s.turn(x, y, 0, yaw):
        s.wall("Stucco cream", 0, L, 0.9, 6.0, [(1.2, 2.2, 0.9, 2.5), (3.4, 7.0, 2.5, 5.1)]); s.reveal("Stucco cream", F._outline(3.4, 7.0, 2.5, 5.1), 0, 0.2); s.reveal("Stucco cream", F._outline(1.2, 2.2, 0.9, 2.5), 0, 0.2, bottom=False)
        F.window(s, 5.2, 2.5, 3.6, 2.6, "steel", 0, "Paint dark", False, "office", 0.2, dress="bare"); F._sill(s, 5.2, 2.5, 3.6); s.quad("Brick common", (1.2, 0.05, 0.9), (2.2, 0.05, 0.9), (2.2, 0.05, 2.5), (1.2, 0.05, 2.5))
    x, y, yaw, L = local((X0, GY), (GX, GY))
    with s.turn(x, y, 0, yaw):                                                          # the yard side: four doors for buses
        p = L / 4; DW, DH = 4.6, 4.3
        holes = [((k + 0.5) * p - DW / 2, (k + 0.5) * p + DW / 2, 0, DH, 0) for k in range(4)]
        s.wall("Brick common", 0, L, 0, 6.0, holes + [((k + 1) * p - 0.5, (k + 1) * p + 0.5, 0, 2.3, 0) for k in (0,)])
        s.reveal("Brick common", F._outline(p - 0.5, p + 0.5, 0, 2.3), 0, 0.2, bottom=False); F.door(s, p, 1.0, 2.3, 0, "steel", "Paint colour", "Paint dark", 0.12, 1, False, 0.1)
        for k, h in enumerate(holes):
            c = (h[0] + h[1]) / 2
            s.reveal("Concrete", F._outline(h[0], h[1], 0, DH), 0, 0.34, bottom=False); F._lintel(s, c, DH, DW, "Concrete", 0.45, 0.04, 0.3)
            for q in (h[0] - 0.02, h[1] + 0.02): s.box("chip:mustard", q - 0.09, q + 0.09, -0.10, 0.03, 0, 1.3, "b"); s.box("chip:black", q - 0.095, q + 0.095, -0.105, 0.03, 0.42, 0.62, "ktb"); s.box("chip:black", q - 0.095, q + 0.095, -0.105, 0.03, 0.95, 1.12, "ktb")
            if k != 2: F.door(s, c, DW, DH, 0, "roller", depth=0.24)
            else: s.box("Zinc", h[0], h[1], 0.10, 0.34, DH - 0.42, DH, "k")
            with s.turn(c, -0.0, 0): s.pic(f"bay{k + 5}", 0, -0.045, DH + 0.02, 0.4, 0.4)
            dl = -1.6 if k < 2 else 1.6                                   # the lamps keep clear of the sign
            s.tube("Ironwork", [(c + dl, 0, 5.35), (c + dl, -0.35, 5.45), (c + dl, -0.62, 5.30)], 0.022, 5); s.lathe("Zinc", c + dl, -0.62, [(0.21, 5.10), (0.17, 5.22), (0.05, 5.30)], 9); s.lathe("glow:cold", c + dl, -0.62, [(0.0, 5.10), (0.12, 5.12), (0.10, 5.16)], 8)
            light("spot", (x + c + dl, y - 0.66, G + 5.05), COLD, 420, "night", 0.12, aim=(x + c + dl, y - 1.4, 0), angle=130, blend=0.7, name="Door light")
        s.sign("garage", L / 2, 0, 4.88, 4.6, deep=0.05)
        for q in (0.4, L - 0.4): F.downpipe(s, q, 0, 6.6)
    s.quad("Brick common", (GX, GY, 0), (GX, GY + 1.0, 0), (GX, GY + 1.0, 6.0), (GX, GY, 6.0))
    s.sweep("Stucco cream", WALLG, [(0.0, 6.0), (0.09, 6.04), (0.09, GH), (0.0, GH)], caps=False); s.sweep("Dressed stone", WALLG, [(0.15, GH), (0.15, GH + 0.10), (-0.33, GH + 0.13), (-0.33, GH)], caps=False); s.sweep("Stucco cream", WALLG, [(-0.3, GH), (-0.3, 6.8)], caps=False)
    s.quad("Stucco cream", (GX, GY, 6.0), (GX, Y1, 6.0), (GX, Y1, GH), (GX, GY, GH))
    for z in (6.06, 7.24): s.sweep(POST, WALLG[:-1], [(0.09, z), (0.13, z + 0.02), (0.13, z + 0.07), (0.09, z + 0.09)], caps=False)
    s.prism("Tar roof", shift(WALLG, -0.28), 6.80, 6.86, "z", sides=False)
    for k in range(4): roof_light(s, X0 + (k + 0.5) * 7.95, 134.2, 6.86, 6.0, 3.0, k == 2)
    F.vents(s, -90, 130.5, 6.86, 4, 3.0); F.aircon(s, -78, 6.86, 130.6, "roof"); s.lathe("Zinc", -96, 131, [(0.3, 6.86), (0.3, 8.6), (0.42, 8.65), (0.0, 9.1)], 10)
    # what the open door shows
    a, c, y0, y1, hh = -88.0, -80.0, GY + 0.3, Y1 - 0.55, 5.6
    s.quad("Paint cream", (a, y1, 0), (c, y1, 0), (c, y1, hh), (a, y1, hh)); s.quad("Brick common", (a, y0, 0), (a, y1, 0), (a, y1, hh), (a, y0, hh)); s.quad("Brick common", (c, y1, 0), (c, y0, 0), (c, y0, hh), (c, y1, hh)); s.quad("Zinc", (a, y1, hh), (c, y1, hh), (c, y0, hh), (a, y0, hh))
    for x in (a + 1.0, c - 1.0):
        for y in (130.2, 134.0, 137.4): s.box("Zinc", x - 0.09, x + 0.09, y - 0.75, y + 0.75, 5.18, 5.24, "b"); s.box("tube", x - 0.022, x + 0.022, y - 0.68, y + 0.68, 5.13, 5.175, "t")
    s.box("timber", a + 0.05, a + 0.75, 131.0, 134.4, 0.82, 0.90); s.box("chip:navy", a + 0.05, a + 0.70, 131.1, 132.0, 0, 0.82, "tb"); s.box("chip:red", a + 0.1, a + 0.55, 133.0, 133.7, 0.90, 1.42, "b")
    for y in (135.4, 136.5):
        for k in range(3): s.lathe("Paint dark", c - 0.62, y, [(0.28, 0.01 + k * 0.27), (0.50, 0.01 + k * 0.27), (0.53, 0.08 + k * 0.27), (0.53, 0.20 + k * 0.27), (0.50, 0.265 + k * 0.27), (0.28, 0.265 + k * 0.27)], 14)
s.flush("Garage")
for y in (131, 136): light("area", (-84, y, G + 5.0), COLD, 420, "night", 3.0, aim=(-84, y, 0), size_y=1.5, name="Garage light")
thing("bus", -83.9, 133.75, G, 0.4, BLUE)

# ---------------------------------------------------------------- the old row on Park Street
f = fronts("park")[0]
F.COUNT.clear()
s0 = 4.02
for i, (w, n, st, kw, shp) in enumerate(((11.4, 4, "tenement", dict(left=True, right=14.0), (("laundrette", "open", 2, dict(sign="box")), ("locksmith", "closed", 1, {}), ("travel agent", "closed", 3, {}))),
                                         (8.6, 3, "italianate", dict(left=False, right=False, wall="Stucco cream", trim="Dressed stone"), (("liquor store", "open", 4, dict(sign="painted")), ("tailor", "closed", 5, {}))),
                                         (14.0, 4, "loft", dict(left=10.6, right=7.5, wall="Brick soot"), (("hardware", "shuttered", 6, {}), ("cafe", "open", 7, dict(awning="green")), ("empty shop", "empty", 8, {}), ("barber", "closed", 9, {}))))):
    with f.at(s0):
        q = F.building(w, 11.0, n, st, 31 + i, **kw)
    for k, (a, c) in enumerate(q["bays"]):
        kind, state, sd, more = shp[k % len(shp)]
        with f.at(s0 + (a + c) / 2): shops.shopfront(c - a, kind, state=state, seed=sd, depth=0, **more)
    s0 += w
print("ROW", F.COUNT, flush=True)
with f.at(2.0), at(0, 0.3, 0): F.gate(w=3.7, h=2.6, y=0, kind="iron", open_=48)

# ---------------------------------------------------------------- furniture: the front, the platform, the passage
for i, (x, y, yaw, fn) in enumerate((
        (-70.6, 72.2, 0, lambda: S.kiosk("red")), (-69.3, 72.2, 0, lambda: S.kiosk("red")), (-41.6, 72.0, 0, lambda: S.bench(1.9, True, None, 1)), (-39.0, 72.0, 0, lambda: S.newspaper_boxes(3, 2)),
        (-64.6, 72.0, 0, lambda: S.bin_cast("green")), (-66.6, 72.0, 0, lambda: S.bench(1.8, True, None, 2)), (-36.2, 72.1, 0, lambda: S.flagpole(8.0)),
        (WX - 0.55, 98.5, -90, lambda: S.bench(1.8, True, None, 3)), (WX - 0.55, 116.0, -90, lambda: S.bench(1.8, True, None, 4)), (WX - 0.45, 103.6, -90, lambda: S.bin_cast("green")), (WX - 0.55, 109.0, -90, lambda: S.bench(1.8, True, None, 5)),
        (-37.45, 97.0, 90, lambda: S.dumpster("green", 0.7)), (-37.4, 107.4, 90, lambda: S.sacks(4, 3)), (-34.6, 112.0, -90, lambda: S.pallets(4, 2)), (-37.3, 121.5, 90, lambda: S.crates(5, 3)),
        (-74.6, 124.6, 0, lambda: S.pallets(3, 5)))):
    with near(75), at(x, y, G, yaw): fn()
for y in NOSE: 
    with at(WX - CO + 0.53, y - 0.9, G): S.bollard("steel")
for k, x, y in (("cone", -73.6, 91.6), ("cone", -74.6, 90.8), ("bin", -47.2, 81.0), ("crate", -37.2, 103.6), ("paperbox", -57.4, 72.1), ("barrel", -73.4, 126.6), ("bag", -36.6, 124.0), ("cone", -89.6, 126.4)):
    loose(k, x, y)
# the passage beside the hall: two cold lamps, one of them failing
s = Civic(51)
for x, y, z in ((EX, 98.4, 3.1), (EX, 114.2, 3.1)):
    with s.turn(x, y, G, 90):
        s.box("Zinc", -0.32, 0.32, -0.16, 0, z, z + 0.10, "k"); s.box("tube", -0.27, 0.27, -0.12, -0.06, z - 0.03, z, "t")
    light("area", (x + 0.35, y, G + z - 0.05), COLD, 60, "night", 0.5, aim=(x + 1.0, y, 0), name="Passage light")
s.flush("Passage")
sound("station.board", (-48, 106.7, G + 4), "loop_clock", 0.5); sound("station.neon", (-45.6, 80, G + 4.6), "loop_neon", 0.6); sound("station.lamp", (EX + 0.3, 114.2, G + 3), "loop_dying_lamp", 0.5)
spot("station.front", (-50, 75, G), (-50, 90, G + 3)); spot("station.platform", (-69.5, 95, G), (-68, 118, G + 2))

# ---------------------------------------------------------------- looking
E = 1.6 + G
shot("lantern", (-62, 59.5, 1.3), (-62, 90, 8.5), 24)
shot("gate", (-93, 63, 1.3), (-68, 92, 6.5), 24)
shot("yard", (-100, 82, E), (-66, 104, 4.5), 24)
shot("mill", (-113.5, 128, 1.3), (-74, 104, 6), 24)
shot("platform", (-69.5, 95, E), (-68.5, 118, 2.6), 24)
shot("front", (-49, 74, E), (-50, 92, 3.4), 20)
shot("hall", (-60.5, 82.5, E), (-50, 106, 2.6), 20)
shot("lobby", (-47.5, 83.2, E), (-50, 106, 2.4), 20)
shot("hallwest", (-68.2, 108, E), (-50, 102, 2.4), 20)
shot("park", (-60, 156, E), (-86, 138, 5), 24)
shot("park2", (-100, 154, 1.3), (-60, 138, 7), 24)
shot("alley", (-36, 74, E), (-36, 120, 3), 24)
shot("corner", (-14, 58, 1.3), (-56, 86, 11), 28)
shot("above", (-118, 40, 62), (-66, 106, 0), 30)
shot("above2", (-20, 175, 60), (-66, 110, 0), 30)
shot("plan", (-69, 105, 130), (-69, 105.1, 0), 50, res=(1, 1))
shot("tower", (-80, 66, 1.4), (-56, 87, 17), 35)
shot("garage", (-86, 112, E), (-90, 130, 3), 22)
pictures()
merge({"Brick buff": "Brick soot", "Verdigris": "Paint colour", "Neon dead": "Paint cream", "Stucco red": "Brick red"})
day()
report("station")
exec(os.environ.get("EXTRA", ""))
import _lamps; _lamps.night()
finish()
