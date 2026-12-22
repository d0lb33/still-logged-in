"""Harbor TV. A 1960s slab on a glass lobby, a blank studio behind it, a yard for the outside-broadcast trucks, and over all of it the mast,
sixty metres of red and white lattice that can be seen from everywhere in the city. An old office block with a late cafe holds the corner."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _civic_kit as K_  # noqa: E402
from _civic_kit import *  # noqa: E402,F401,F403

K_.SHEET = "tv"
b = block("tv")
R = random.Random(60)
O, U = (-18.853, 70.7), (61.865 / 92.8217, 69.2 / 92.8217)               # Station Road's front: where it starts, along it, into the block
N, YAW = (-U[1], U[0]), math.degrees(math.atan2(U[1], U[0]))


def W(s, d):
    """A point s metres along Station Road and d metres in from the building line."""
    return O[0] + U[0] * s + N[0] * d, O[1] + U[1] * s + N[1] * d


XL, XW, YN = -34.01, -33.7, 139.9
S0, S1, D, GF, ST, NF = 28.0, 66.0, 14.0, 4.5, 3.5, 4                       # the slab: from, to, depth, ground floor, storey, storeys above
ROOF = GF + ST * NF
SX, SY, SH = 2.0, 118.0, 13.2                                               # the studio's east and south walls, and its height
GATE = (17.4, 25.8)
MAST = (-24.0, 103.6)
L0, L1, LB = 37.0, 55.0, 2.2                                                # the lobby: from, to, and how far its glass stands back
TERR = "Terrazzo"
mat(TERR, "terrazzo_tiles", 1.8, (0.20, 0.185, 0.155), (0.05, 0.42), normal=0.5, coat=0.5, dirt=0.3, stain=0.35, stain_scale=0.7, low=0.0); F.M("Concrete")

# ---------------------------------------------------------------- the ground
lines = []
for i in range(6):                                                          # against the end of the slab
    lines.append(line(W(S1 + 0.5, 0.9 + i * 2.62), W(S1 + 5.3, 0.9 + i * 2.62), 0.11))
for x in (3.2, 5.8, 8.4, 11.0, 21.4, 24.0, 26.6, 29.2, 31.8):                # along the Park Street wall
    lines.append(line((x, 134.4), (x, 139.2), 0.11))
for y in (84.0, 87.2, 90.4, 93.6):                                          # the vans' places
    lines.append(line((-33.4, y), (-28.0, y), 0.11))
regions = [("Paving", [W(14, 0), W(GATE[0], 0), W(GATE[0], 1.0), W(14, 1.0)]), ("Paving", [W(S0 - 1.2, 0), W(S1, 0), W(S1, D), W(S0 - 1.2, D)]), (TERR, [W(L0, LB), W(L1, LB), W(L1, D - 2), W(L0, D - 2)]),
           ("Concrete", [(MAST[0] - 4, MAST[1] - 4), (MAST[0] + 4, MAST[1] - 4), (MAST[0] + 4, MAST[1] + 4), (MAST[0] - 4, MAST[1] + 4)]),
           ("Concrete", [(-14.5, 110.5), (-4.5, 110.5), (-4.5, SY), (-14.5, SY)])]
regions += [("Road paint", q) for q in lines]
for k in range(7):                                                          # keep clear, before the studio door
    a = (-14.2 + k * 1.4, 110.7); regions.append(("Road paint yellow", line(a, (a[0] + 1.1, a[1] + 1.5), 0.13)))
floors([(XL, 70.7), O, (43.012, YN), (XL, YN)], "Wet tar", regions)
s = Civic(1)
for a, c in ((W(GATE[0], 0), W(GATE[1], 0)), (W(72.0, 0), W(78.4, 0))):      # setts across the pavement, and the kerb down
    q = [a, c, (c[0] - N[0] * 3.2, c[1] - N[1] * 3.2), (a[0] - N[0] * 3.2, a[1] - N[1] * 3.2)]
    s.quad("Street setts", *[(x, y, G + 0.005) for x, y in (q[3], q[2], q[1], q[0])], off=(0, 0, 0)); ramp(q[3], q[2])
s.quad("Street setts", (13.6, YN, G + 0.005), (20.0, YN, G + 0.005), (20.0, 143.5, G + 0.005), (13.6, 143.5, G + 0.005), off=(0, 0, 0)); ramp((20.0, 143.5), (13.6, 143.5))
s.flush("Crossing")
words("SLOW", *W(21.6, 7.5), 1.3, YAW, 1.9)

# ---------------------------------------------------------------- the slab
s = Civic(11)
FIN, BAND, PANEL, WHITE = "Zinc", "Concrete", ("chip:teal", "chip:bottle", "chip:sky", "chip:teal", "chip:navy"), "chip:ivory"
LEN = S1 - S0
ALU = "chip:silver"
with s.turn(*W(S0, 0), G, YAW):
    n = 24; p = LEN / n
    for yaw, ox, oy, lit in ((0, 0, 0, 0.24), (180, LEN, D, 0.16)):          # the long fronts: glass between fins, a coloured panel under each window
        with s.turn(ox, oy, 0, yaw):
            for k in range(NF):
                z = GF + k * ST; run = 0
                for i in range(n):
                    if run <= 0: run, on, tint = R.choice((2, 3, 4)), R.random() < lit, R.choice(PANEL)
                    run -= 1
                    s.quad(tint if (i * 5 + k * 3) % 11 else WHITE, (i * p, 0.05, z + 0.18), ((i + 1) * p, 0.05, z + 0.18), ((i + 1) * p, 0.05, z + 1.12), (i * p, 0.05, z + 1.12))
                for i in range(0, n, 4):
                    F._ribbon(s, i * p, (i + 4) * p, z + 1.12, z + 3.10, "Zinc", 1.0 if R.random() < lit * 1.5 else 0.0, "office", 0.08)
                s.box(BAND, 0, LEN, -0.10, 0.2, z - 0.20 if k else z - 0.45, z + 0.18, "klr"); s.box(FIN, 0, LEN, -0.02, 0.1, z + 1.09, z + 1.15, "klr")
                s.box(BAND, 0, LEN, 0.0, 0.2, z + 3.08, z + ST - 0.2, "klr")
            for i in range(n + 1):
                x = min(max(i * p, 0.06), LEN - 0.06); s.box(FIN, x - 0.045, x + 0.045, -0.24, 0.06, GF - 0.45, ROOF + 0.05, "k")
            s.box(BAND, 0, LEN, -0.10, 0.25, ROOF - 0.02, ROOF + 0.95, "lr"); s.box(FIN, -0.02, LEN + 0.02, -0.16, 0.32, ROOF + 0.95, ROOF + 1.05, "")
    for yaw, ox, oy, sd in ((-90, 0, D, 0), (90, LEN, 0, 1)):                # the blank ends, in pale brick, with a stair window up one of them
        with s.turn(ox, oy, 0, yaw):
            hole = [(9.4, 11.0, 4.9, ROOF - 0.7, 0)]
            s.wall("Stucco cream", 0, D, 0.6, ROOF + 0.95, hole); s.box("Granite", 0, D, -0.06, 0, 0, 0.6, "klr"); s.box(FIN, 0, D, -0.06, 0.3, ROOF + 0.95, ROOF + 1.05, "")
            s.reveal("Stucco cream", F._outline(*hole[0][:4]), 0, 0.2)
            for k in range(9):
                z = 4.9 + k * (ROOF - 5.6) / 9; h = (ROOF - 5.6) / 9
                s.quad("glow:white" if (k + sd) % 4 != 1 else "chip:grey", (9.4, 0.18, z), (11.0, 0.18, z), (11.0, 0.18, z + h), (9.4, 0.18, z + h)); s.box(FIN, 9.4, 11.0, 0.04, 0.2, z - 0.03, z + 0.03, "klr")
            for x in (9.4, 10.2, 11.0): s.box(FIN, x - 0.03, x + 0.03, 0.0, 0.2, 4.9, ROOF - 0.7, "ktb")
            for z in range(1, NF + 1): s.box(FIN, 0, D, -0.012, 0, GF + (z - 1) * ST - 0.03, GF + (z - 1) * ST + 0.03, "klr")
    s.prism("Tar roof", [(0.2, 0.2), (LEN - 0.2, 0.2), (LEN - 0.2, D - 0.2), (0.2, D - 0.2)], ROOF + 0.30, ROOF + 0.36, "z")
    # ground floor: dark stone at both ends of the front, the lobby between them
    a0, a1 = L0 - S0, L1 - S0
    for x0, x1 in ((0, a0), (a1, LEN)):
        s.wall("Granite", x0, x1, -0.03, GF - 0.45, [(x0 + 1.2, x1 - 1.2, 2.75, 3.65, 0)]); s.reveal("Granite", F._outline(x0 + 1.2, x1 - 1.2, 2.75, 3.65), 0, 0.2)
        F._ribbon(s, x0 + 1.2, x1 - 1.2, 2.75, 3.65, "Zinc", 1.0 if x0 else 0.0, "office", 0.15)
    for x, sg in ((a0, 1), (a1, -1)):
        q = ((x, 0), (x, LB)) if sg < 0 else ((x, LB), (x, 0)); xx, yy, yw, l = local(*q)
        with s.turn(xx, yy, 0, yw): s.wall("Granite", 0, l, 0, GF - 0.45)
    s.prism(WHITE, [(a0, -0.1), (a1, -0.1), (a1, LB + 0.3), (a0, LB + 0.3)], GF - 0.45, GF - 0.40, "z", ends=2, sides=False)
    with s.turn(LEN, D, 0, 180):                                            # the back at the ground: brick, high windows, a door to the yard
        ho = [(k * 5.4 + 2.0, k * 5.4 + 5.0, 1.7, 3.2, 0) for k in range(6)] + [(34.0, 35.1, 0, 2.4, 0)]
        s.wall("Brick common", 0, LEN, 0, GF - 0.45, ho)
        for h in ho:
            s.reveal("Brick common", F._outline(*h[:4]), 0, 0.18, bottom=h[2] > 0)
            if h[2] > 0: F.window(s, (h[0] + h[1]) / 2, h[2], h[1] - h[0], h[3] - h[2], "steel", 0, "Paint dark", R.random() < 0.3, "office", 0.18, dress="bare"); F._sill(s, (h[0] + h[1]) / 2, h[2], h[1] - h[0])
        F.door(s, 34.55, 1.1, 2.4, 0, "steel", "Paint colour", "Paint dark", 0.12, 1, False, 0.1); s.sign("staff", 34.55, 0, 2.55, 1.2, lit=True, deep=0.10)
        for x in (1.2, 19.0, 36.6): F.downpipe(s, x, 0, GF - 0.5)

    # ------------------------------------------------------------ the entrance
    y = LB; gl = [a0 + k * (a1 - a0) / 10 for k in range(11)]
    for k in range(10):
        x0, x1 = gl[k], gl[k + 1]; s.box(ALU, x0 - 0.035, x0 + 0.035, y - 0.06, y + 0.10, 0, GF - 0.42, "ktb")
        if k in (4, 5):
            for u, v in ((x0 + 0.05, x1 - 0.04),):
                s.ring(ALU, F._outline(u, v, 0.02, 2.45), F._inset(F._outline(u, v, 0.02, 2.45), 0.07), y + 0.01, y + 0.06, out=y + 0.06); F._glass(s, u + 0.06, v - 0.06, 0.08, 2.40, y + 0.035, 0.003)
                q = v - 0.16 if k == 4 else u + 0.16; s.tube("brass", [(q, y, 0.85), (q, y - 0.07, 0.88), (q, y - 0.07, 1.55), (q, y, 1.58)], 0.018, 6)
            s.box(ALU, x0, x1, y - 0.03, y + 0.09, 2.47, 2.56, "klr"); F._glass(s, x0 + 0.03, x1 - 0.03, 2.56, GF - 0.42, y + 0.03, 0.003)
        else:
            s.box("Granite", x0, x1, y - 0.08, y + 0.12, 0, 0.16, "kbrl"); F._glass(s, x0 + 0.03, x1 - 0.03, 0.18, GF - 0.42, y + 0.03, 0.004)
    s.box(ALU, a1 - 0.035, a1 + 0.035, y - 0.06, y + 0.10, 0, GF - 0.42, "ktb")
    c = (a0 + a1) / 2                                                       # a thin canopy, folded like paper, on two steel stalks
    fold = [(c - 5.2 + k * 1.3, 3.36 + (0.34 if k % 2 else 0.0)) for k in range(9)]
    for u, v in zip(fold, fold[1:]):
        for dz, inv in ((0.0, 1), (0.10, 0)):
            q = [(u[0], -2.3, u[1] + dz), (v[0], -2.3, v[1] + dz), (v[0], LB - 0.3, v[1] + dz), (u[0], LB - 0.3, u[1] + dz)]
            s.quad(WHITE if inv else "Tar roof", *(q[::-1] if inv else q))
        s.quad(WHITE, (u[0], -2.3, u[1]), (v[0], -2.3, v[1]), (v[0], -2.3, v[1] + 0.10), (u[0], -2.3, u[1] + 0.10))
    for x in (c - 3.9, c + 3.9): s.lathe(ALU, x, -1.75, [(0.11, 0), (0.11, 0.03), (0.055, 0.05), (0.055, 3.60)], 10)
    for k in range(8):
        x = c - 4.55 + k * 1.3; s.lathe("glow:white", x, -0.6, [(0, 3.44), (0.10, 3.45), (0.11, 3.50)], 9); s.lathe("glow:white", x, 1.1, [(0, 3.44), (0.10, 3.45), (0.11, 3.50)], 9)
    for x in np.linspace(a0 + 1.2, a1 - 1.2, 8):
        if abs(x - c) > 5.4: s.lathe("glow:white", x, 1.1, [(0, GF - 0.48), (0.16, GF - 0.47), (0.18, GF - 0.44)], 10)
    for x0, x1, ks in ((0, a0, ("show0", "show1", "show2")), (a1, LEN, ("show2", "show0", "show1"))):      # what is on, in lit cases
        for k, nme in enumerate(ks):
            x = (x0 + x1) / 2 + (k - 1) * 2.05; s.block(ALU, x - 0.68, x + 0.68, -0.10, 0, 0.52, 2.50, 0.012, ""); s.pic(nme, x, -0.105, 0.58, 1.24, 1.86, True)

    # ------------------------------------------------------------ the lobby
    BK, HC = D - 2.0, GF - 0.62
    s.prism("chip:cream", [(a0, LB), (a1, LB), (a1, BK), (a0, BK)], HC, HC + 0.02, "z", ends=2, sides=False)
    for x, yw in ((a0, 90), (a1, -90)):
        xx, yy, _, l = local((x, LB), (x, BK)) if yw == 90 else local((x, BK), (x, LB))
        with s.turn(xx, yy, 0, 90 if yw == 90 else -90):
            if yw == 90:                                                    # left: two lifts and the way to the studios
                s.quad("chip:cream", (0, 0, 0), (l, 0, 0), (l, 0, HC), (0, 0, HC))
                for q in (2.4, 4.5):
                    s.ring("brass", F._outline(q - 0.62, q + 0.62, 0, 2.3), F._inset(F._outline(q - 0.62, q + 0.62, 0, 2.3), 0.06), -0.05, 0.0); s.quad("chip:silver", (q - 0.56, -0.01, 0), (q + 0.56, -0.01, 0), (q + 0.56, -0.01, 2.24), (q - 0.56, -0.01, 2.24)); s.box("chip:black", q - 0.006, q + 0.006, -0.014, 0, 0, 2.24, "k"); s.box("glow:amber", q - 0.12, q + 0.12, -0.05, 0, 2.42, 2.52, "k")
                s.quad("chip:black", (6.4, -0.01, 0), (8.2, -0.01, 0), (8.2, -0.01, 2.5), (6.4, -0.01, 2.5)); s.sign("onair", 7.3, 0, 2.66, 1.1, lit=True, deep=0.12); s.sign("studio1", 9.1, 0, 1.9, 0.7, deep=0.03)
            else:                                                           # right: a wall of pictures from old programmes
                s.quad("chip:tan", (0, 0, 0), (l, 0, 0), (l, 0, HC), (0, 0, HC))
                for q in range(6): s.sign(f"show{q % 3}", 1.6 + q * 1.35, 0, 1.15, 0.86, deep=0.03, m="chip:walnut")
    s.quad("timber", (a0, BK, 0), (a1, BK, 0), (a1, BK, HC), (a0, BK, HC))
    for x in np.arange(a0 + 0.3, a1, 0.62):                                  # battens of walnut
        s.box("timber", x - 0.03, x + 0.03, BK - 0.06, BK, 0, HC, "ktb")
    w0 = c - 0.9                                                            # the wall of screens
    s.block("chip:black", w0 - 2.75, w0 + 2.75, BK - 0.42, BK, 0.85, 3.62, 0.03, "")
    for r_ in range(3):
        for k in range(4):
            x, z = w0 - 2.0 + k * 1.333, 0.98 + r_ * 0.86; i = (r_ * 4 + k) % 10
            s.block("chip:charcoal", x - 0.62, x + 0.62, BK - 0.50, BK - 0.42, z - 0.02, z + 0.80, 0.02, "")
            if (r_, k) != (2, 0): s.pic(f"scr{i}", x, BK - 0.505, z + 0.02, 1.0, 0.75, True)
            else: s.quad("chip:charcoal", (x - 0.5, BK - 0.505, z), (x + 0.5, BK - 0.505, z), (x + 0.5, BK - 0.505, z + 0.75), (x - 0.5, BK - 0.505, z + 0.75))
    s.pic("wordmark", c + 5.2, BK - 0.075, 2.15, 4.6, None, True)
    desk = curve(c + 3.6, BK + 1.0, 5.4, 215, 270, 9)                         # the reception desk, a slow curve of walnut under a white top
    s.sweep("timber", desk, [(0, 0.10), (0, 1.02)], caps=False); s.sweep("chip:black", desk, [(-0.06, 0), (-0.06, 0.10)], caps=False); s.sweep(WHITE, desk, [(-0.70, 1.02), (0.06, 1.02), (0.06, 1.08), (-0.70, 1.08)]); s.sweep("timber", desk[::-1], [(0.68, 0), (0.68, 1.02)], caps=False)
    s.sweep("brass", desk, [(0.0, 0.50), (0.02, 0.50), (0.02, 0.54), (0.0, 0.54)], caps=False)
    m_ = desk[3]; s.box("chip:black", m_[0] - 0.2, m_[0] + 0.2, m_[1] + 0.25, m_[1] + 0.5, 1.08, 1.16, "b"); s.lathe("brass", m_[0] + 0.7, m_[1] + 0.3, [(0.09, 1.08), (0.02, 1.11), (0.015, 1.42), (0.12, 1.44), (0.06, 1.56), (0, 1.57)], 10); s.lathe("glow:white", m_[0] + 0.7, m_[1] + 0.3, [(0, 1.435), (0.10, 1.437)], 10)
    for x, yy, yw in ((a0 + 3.4, 5.2, 0), (a0 + 3.4, 7.6, 180), (a1 - 2.0, 5.6, -90)):          # low sofas
        with s.turn(x, yy, 0, yw):
            s.block("chip:mustard", -1.05, 1.05, -0.40, 0.42, 0.18, 0.44, 0.05, ""); s.block("chip:mustard", -1.05, 1.05, 0.26, 0.46, 0.40, 0.84, 0.05, "")
            for q in (-0.35, 0.35): s.box("chip:walnut", q - 0.006, q + 0.006, -0.41, 0.26, 0.42, 0.446, "b")
            for q in (-0.9, 0.9):
                for t in (-0.3, 0.34): s.bar(ALU, (q, t, 0), (q, t, 0.2), 0.035)
    s.box(WHITE, a0 + 2.8, a0 + 4.0, 6.15, 6.65, 0.36, 0.40); s.bar(ALU, (a0 + 3.4, 6.4, 0), (a0 + 3.4, 6.4, 0.36), 0.05)
    for x, yy in ((a0 + 3.4, 6.4), (c - 1.2, 6.2), (c + 2.2, 6.2), (a1 - 2.8, 5.6)):                 # clusters of glass balls on wires
        for k in range(3):
            q, z = (x + 0.36 * math.cos(k * 2.1), yy + 0.36 * math.sin(k * 2.1)), (2.75, 2.95, 2.62)[k]
            s.lathe("glow:white", *q, [(0, z - 0.14), (0.10, z - 0.10), (0.14, z), (0.10, z + 0.10), (0, z + 0.14)], 9); s.bar("chip:black", (*q, z + 0.13), (*q, HC), 0.012)
    # what stands on the roof
    z = ROOF + 0.36
    F.penthouse(s, 27.5, 9.0, z, 6.2, 4.4, 3.0, "Brick common", True, "box"); F.aircon(s, 6.0, z, 9.6, "roof"); F.aircon(s, 8.6, z, 9.8, "roof"); F.vents(s, 20, 10.2, z, 5, 3.4); s.box("Zinc", 9.5, 23.0, 11.6, 12.4, z + 0.2, z + 0.9, "b")
s.flush("Slab")
TO = lambda x, y, z: (*W(S0 + x, y), G + z)                                                      # noqa: E731
for x in (a0 + 3.0, c - 1.5, c + 4.4):
    light("area", TO(x, 6.6, HC - 0.1), kelvin(3300), 1500, "night", 2.2, aim=TO(x, 6.6, 0), name="Lobby light")
light("area", TO(w0, BK - 0.8, 2.2), (0.55, 0.72, 1.0), 260, "night", 4.0, aim=TO(w0, 3, 1.4), size_y=2.2, name="Screens light")
for x in (c - 3.4, c, c + 3.4): light("point", TO(x, -0.2, 3.15), kelvin(3600), 170, "night", 0.15, name="Canopy light")
for x in (a0 + 1.6, a1 - 1.6): light("point", TO(x, 0.9, GF - 0.8), kelvin(3600), 130, "night", 0.15, name="Canopy light")
for x in (a0 / 2, (a1 + LEN) / 2): light("area", TO(x, -0.3, 1.5), kelvin(3600), 130, "night", 5.0, aim=TO(x, -6, 0), size_y=1.6, name="Case light")
with near(60), at(*TO(0, 0, 0)[:2], G, YAW):
    g = shops.Bag(random.Random(5))
    for x, y in ((a0 + 0.9, LB + 0.9), (a1 - 0.9, LB + 0.9), (a1 - 0.9, BK - 0.9)): shops.i_plant(g, x, y, 0, R, 1.5)
    g.done("Lobby plants")
with at(*W(S0 + 14.5, 1.3), G + ROOF + 0.36, YAW): shops.roof_sign("HARBOR TV", h=3.0, color="red", legs=1.7)
for k in range(5): light("point", (*W(S0 + 5.5 + k * 4.5, -0.6), G + ROOF + 3.6), shops.THROW["red"], 260, "night", 0.6, name="Roof sign light")
s = Civic(12)
with s.turn(*W(S0, 0), G, YAW), s.turn(0, D, 0, -90):                            # the station's mark, lit, high on the end that faces down the road
    s.prism(FIN, [(4.6 + 2.32 * math.cos(q), 14.4 + 2.32 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 30, endpoint=False)], -0.35, 0, "y"); s.disc("logolit", 4.6, -0.355, 14.4, 2.22, True, 30)
s.flush("Mark")
light("point", (*W(S0 - 2.2, D - 4.6), G + 14.4), kelvin(4500), 260, "night", 1.6, name="Mark light")


# ---------------------------------------------------------------- dishes
def dish(s, x, y, z, r, yaw, tilt, m=WHITE, stand=1.0):
    """A big reflector on a yoke, with its horn on three struts. tilt: degrees above the horizon."""
    a, t = math.radians(yaw), math.radians(tilt); hub = Vector((x, y, z + stand + r * 0.45))
    ax = Vector((math.sin(a) * math.cos(t), -math.cos(a) * math.cos(t), math.sin(t))); e1 = Vector((math.cos(a), math.sin(a), 0)); e2 = ax.cross(e1)
    P = lambda q, k, d: tuple(hub + (e1 * math.cos(k) + e2 * math.sin(k)) * q + ax * d)              # noqa: E731
    n, rows = 24, [(0.02, 0.0), (0.35, 0.03), (0.7, 0.12), (1.0, 0.25)]
    for back, dd in ((0, 0.0), (1, -0.05)):
        v = [P(q * r, i * 2 * math.pi / n, d * r + dd) for q, d in rows for i in range(n)]
        f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)]
        s.add(m, v, [q[::-1] for q in f] if back else f)
    v = [P(r * q, i * 2 * math.pi / n, 0.25 * r + d) for q, d in ((1.0, 0), (1.03, -0.01), (1.0, -0.05)) for i in range(n)]
    s.add(m, v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)[::-1] for j in range(2) for i in range(n)])
    foc = P(0, 0, r * 0.78)
    for i in range(3): s.bar("Zinc", P(r * 0.97, i * 2.094 + 0.5, r * 0.24), foc, 0.05 * min(1, r))
    s.tube("chip:charcoal", [foc, tuple(Vector(foc) + ax * 0.22 * r)], 0.07 * r, 8)
    back = P(0, 0, -0.25 * r)
    for sg in (-1, 1):
        s.bar("Zinc", P(r * 0.45, 0 if sg > 0 else math.pi, 0.02), tuple(Vector((x, y, z + stand)) + e1 * sg * 0.28 * r), 0.09); s.bar("Zinc", tuple(Vector((x, y, z + stand)) + e1 * sg * 0.28 * r), (x + 0.0, y, z + stand * 0.6), 0.10)
    s.bar("Zinc", back, P(r * 0.2, 0, 0.0), 0.12); s.lathe("Zinc", x, y, [(0.34 * r, z), (0.34 * r, z + 0.05), (0.13 * r, z + 0.09), (0.11 * r, z + stand)], 10); s.bar("Zinc", (x, y, z + stand), back, 0.14)


s = Civic(13)
for q, dd, r, yw, tl in ((4.6, 5.2, 1.35, -150, 34), (33.4, 8.0, 1.7, 150, 28), (36.0, 4.0, 0.9, 60, 24)):
    x, y = W(S0 + q, dd); dish(s, x, y, G + ROOF + 0.36, r, yw, tl, stand=0.9)
s.flush("Roof dishes")
s = Civic(14); dish(s, -29.4, 112.6, G, 2.6, 215, 30, stand=1.5)
with s.turn(-29.4, 112.6, G): s.box("Concrete", -1.6, 1.6, -1.6, 1.6, 0, 0.14, "b")
s.flush("Yard dish")

# ---------------------------------------------------------------- the studio: a box without windows
s = Civic(15)
with s.turn(0, 0, G):
    box_ = [(XL + 0.02, SY), (SX, SY), (SX, YN), (XL + 0.02, YN)]
    for (a, c_), side in zip(zip(box_, box_[1:] + box_[:1]), ("yard", "east", "park", "west")):
        x, y, yaw, L = local(a, c_); m = "Brick common" if side in ("yard", "west") else "Concrete"
        with s.turn(x, y, 0, yaw):
            low = 3.2; holes = []
            if side == "yard": holes = [(24.2 - 2.4 + 0.0, 24.2 + 2.4, 0, 5.2, 0), (15.4, 16.5, 0, 2.4, 0)]
            if side == "park": holes = [(6.0, 7.9, 0.0, 2.6, 0)]
            if side == "east": holes = [(3.2, 4.3, 0, 2.4, 0)]
            s.wall("Brick common", 0, L, 0, low, [(h[0], h[1], h[2], min(h[3], low)) if h[3] > low else h[:4] for h in holes] if side != "yard" else [h[:4] for h in holes if h[3] <= low] + [(21.8, 26.6, 0, low)])
            s.wall(m, 0, L, low, SH, [(21.8, 26.6, low, 5.2)] if side == "yard" else [], off=(2, 0, 0))
            for h in holes: s.reveal("Brick common", F._outline(*h[:4]), 0, 0.25, bottom=False)
            s.box("Concrete", 0, L, -0.07, 0, low - 0.12, low + 0.12, "klr") if side != "yard" else [s.box("Concrete", q0, q1, -0.07, 0, low - 0.12, low + 0.12, "klr") for q0, q1 in ((0, 21.6), (26.8, L))]
            nb = round(L / 5.1); pb = L / nb
            if m == "Concrete":                                              # precast slabs: shallow ribs, dark joints, a pale band at the head
                for k in range(nb + 1):
                    x_ = min(max(k * pb, 0.2), L - 0.2); s.box("Concrete", x_ - 0.2, x_ + 0.2, -0.22, 0, low + 0.12, SH - 0.7, "kb")
                for k in range(nb):
                    for q in range(1, 9): s.box("Concrete", k * pb + 0.2 + q * (pb - 0.4) / 9 - 0.035, k * pb + 0.2 + q * (pb - 0.4) / 9 + 0.035, -0.055, 0, low + 0.12, SH - 0.7, "ktb")
            s.box("Concrete", 0, L, -0.26, 0.3, SH - 0.7, SH + 0.55, "lr"); s.box(FIN, -0.02, L + 0.02, -0.31, 0.35, SH + 0.55, SH + 0.64, "")
            if side == "yard":
                xx = 24.2; F._lintel(s, xx, 5.2, 4.8, "Concrete", 0.5, 0.05, 0.3)
                F.door(s, xx, 4.8, 5.2, 0, "roller", depth=0.22); s.sign("height", xx - 1.0, 0, 5.78, 3.2, deep=0.04); s.sign("studio1", 28.6, 0, 3.6, 1.6, lit=True, deep=0.12); s.sign("onair", 15.95, 0, 2.72, 1.05, lit=True, deep=0.12); s.sign("deliveries", 19.8, 0, 2.1, 1.1, deep=0.04)
                F.door(s, 15.95, 1.1, 2.4, 0, "steel", "Paint colour", "Paint dark", 0.14, 1, False, 0.1)
                for q in (21.55, 26.85): s.box("chip:mustard", q - 0.14, q + 0.14, -0.30, -0.02, 0, 1.2, "b"); s.box("chip:black", q - 0.145, q + 0.145, -0.305, -0.02, 0.35, 0.6, "ktb"); s.box("chip:black", q - 0.145, q + 0.145, -0.305, -0.02, 0.85, 1.05, "ktb")
                for q in (6.0, 12.0, 30.6): F.downpipe(s, q, 0, SH - 0.8)
                s.box("Zinc", 8.0, 9.4, -0.45, 0, 0.4, 2.2, "k"); s.tube("Zinc", [(8.7, -0.2, 2.2), (8.7, -0.2, 6.0), (20.0, -0.2, 6.0)], 0.07, 6); s.box("Zinc", 1.0, 1.7, -0.75, 0, 3.5, SH + 0.3, "k"); s.box("Zinc", 1.0, 6.0, -0.75, 0, 3.5, 4.2, "k")
                for q in (3.4, 12.0, 20.2, 30.0):                             # bulkhead lamps
                    s.box("Zinc", q - 0.2, q + 0.2, -0.20, 0, 4.60, 4.70, "k"); s.box("glow:cold", q - 0.16, q + 0.16, -0.17, -0.02, 4.55, 4.60, "t")
                s.box("chip:navy", 18.0, 18.9, -0.28, 0, 0.9, 1.9, "k")       # where the trucks plug in
                for q in range(4): s.lathe("chip:black", 18.15 + q * 0.2, -0.30, [(0.05, 1.1), (0.05, 1.2)], 6)
            elif side == "park":
                F.door(s, 6.95, 1.9, 2.6, 0, "double", "Paint colour", "Paint dark", 0.2, True, None, 0.0); s.sign("visitors", 6.95, 0, 2.72, 1.9, lit=True, deep=0.12); s.sign("quiet", 8.9, 0, 1.5, 1.0, deep=0.03)
                for k, q in enumerate((11.4, 13.0, 14.6, 22.0, 23.6, 25.2)): s.block(FIN, q - 0.68, q + 0.68, -0.10, 0, 0.72, 2.70, 0.012, ""); s.pic(f"show{(k * 2 + k // 3) % 3}", q, -0.105, 0.78, 1.24, 1.86, True)
                for k in (1, 3, 5): s.bar("Zinc", (k * pb, -0.2, 4.1), (k * pb, -1.6, 4.35), 0.07); s.box("Zinc", k * pb - 0.35, k * pb + 0.35, -1.85, -1.45, 4.32, 4.42, ""); s.box("glow:white", k * pb - 0.29, k * pb + 0.29, -1.81, -1.49, 4.42, 4.44, "b")
            elif side == "east":
                F.door(s, 3.75, 1.1, 2.4, 0, "steel", "Paint colour", "Paint dark", 0.14, 1, False, 0.1)
                for q in (1.0, L - 1.0): F.downpipe(s, q, 0, 3.0)
                for q in (6.2, 16.4): s.box("Zinc", q - 0.3, q + 0.3, -0.85, -0.42, 7.55, 7.66, ""); s.box("glow:cold", q - 0.25, q + 0.25, -0.80, -0.47, 7.53, 7.55, "t"); s.bar("Zinc", (q, -0.1, 7.9), (q, -0.6, 7.66), 0.06)
                s.sign("wordmark", 11.3, -0.24, 4.9, 6.4, lit=False, deep=0.08)
            else:
                for q in (2.0, 12.0, 20.5): F.downpipe(s, q, 0, SH - 0.8)
    s.prism("Tar roof", [(XL + 0.3, SY + 0.3), (SX - 0.3, SY + 0.3), (SX - 0.3, YN - 0.3), (XL + 0.3, YN - 0.3)], SH - 0.05, SH + 0.01, "z", sides=False)
    for x, y in ((-28, 124), (-20, 124), (-12, 124)): F.aircon(s, x, SH, y, "roof")
    s.box("Zinc", -30, -4, 128.6, 129.7, SH + 0.3, SH + 1.3, "b"); s.box("Zinc", -17.4, -16.2, 124, 128.6, SH + 0.3, SH + 1.3, "bfk"); F.penthouse(s, -2.5, 135.5, SH, 3.4, 4.2, 2.6, "Brick common", False, "box"); F.vents(s, -24, 135, SH, 5, 4.0)
    # the glazed bridge from the slab to the studio
    p0, p1 = W(S0 + 14.0, D), W(S0 + 18.0, D)
    q0, q1 = (p0[0] + N[0] * 9.0, p0[1] + N[1] * 9.0), (p1[0] + N[0] * 9.0, p1[1] + N[1] * 9.0)
    far = lambda p: (p[0] + N[0] * (SY - p[1]) / N[1], SY)                       # noqa: E731
    e0, e1 = far(p0), far(p1)
    for z in (5.0, 7.9): s.prism(BAND, [p0, p1, e1, e0], z, z + 0.35, "z")
    for a, c_ in ((e0, p0), (p1, e1)):
        x, y, yaw, L = local(a, c_)
        if L > 0.6:
            with s.turn(x, y, 0, yaw): F._ribbon(s, 0.05, L - 0.05, 5.35, 7.9, "Zinc", 1.0, "office", 0.06)
s.flush("Studio")
for q in (3.4, 12.0, 20.2, 30.0):
    light("spot", (XL + q, SY - 0.35, G + 4.5), COLD, 900, "night", 0.15, aim=(XL + q, SY - 1.2, 0), angle=140, blend=0.8, name="Bulkhead")
for y in (6.2, 16.4): light("spot", (SX + 0.7, SY + y, G + 7.45), COLD, 2600, "night", 0.25, aim=(SX + 2.6, SY + y, 0), angle=150, blend=0.8, name="Wall flood")
light("spot", (*W(S0 + LEN - 34.55, D + 0.5), G + 3.1), COLD, 500, "night", 0.15, aim=(*W(S0 + LEN - 34.55, D + 0.9), 0), angle=140, blend=0.8, name="Staff door")
light("point", (XL + 28.6, SY - 0.9, G + 3.8), shops.THROW["red"], 30, "night", 0.3, name="On air")
for k in (1, 3, 5):
    light("spot", (SX - k * 36.0 / 7, YN + 1.65, G + 4.55), kelvin(3800), 2600, "night", 0.3, aim=(SX - k * 36.0 / 7, YN - 0.1, 9.5), angle=120, blend=0.8, name="Wall washer")
for x in (-10.0, -21.0): light("area", (x, YN + 0.3, G + 1.7), kelvin(3600), 90, "night", 4.0, aim=(x, 148, 0), size_y=1.6, name="Case light")
with at(-12.6, YN + 0.27, G + 7.2, 180): letters3d("HARBOR TV", 2.2, "white", face="chip:navy", watts=26)

# ---------------------------------------------------------------- the mast
s = Civic(16)
BAYS, TOP = 13, 48.0
half = lambda z: 3.0 * (1 - z / TOP) ** 1.25 + 0.55                                       # noqa: E731
zs = [TOP * (1 - (1 - i / BAYS) ** 1.25) for i in range(BAYS + 1)]
zs = [0.35] + zs[1:]
with s.turn(MAST[0], MAST[1], G):
    for i, (z0, z1) in enumerate(zip(zs, zs[1:])):
        m = "chip:red" if i % 2 == 0 else "chip:white"
        h0, h1 = half(z0), half(z1); t = 0.20 - 0.10 * z0 / TOP
        for a in range(4):
            k0, k1 = [(-1, -1), (1, -1), (1, 1), (-1, 1)][a], [(1, -1), (1, 1), (-1, 1), (-1, -1)][a]
            A0, A1, B0, B1 = (k0[0] * h0, k0[1] * h0, z0), (k0[0] * h1, k0[1] * h1, z1), (k1[0] * h0, k1[1] * h0, z0), (k1[0] * h1, k1[1] * h1, z1)
            s.bar(m, A0, A1, t); s.bar(m, A1, B1, t * 0.6); s.bar(m, A0, B1, t * 0.5); s.bar(m, B0, A1, t * 0.5)
    for sx in (-1, 1):
        for sy in (-1, 1): s.box("Concrete", sx * half(0) - 0.5, sx * half(0) + 0.5, sy * half(0) - 0.5, sy * half(0) + 0.5, 0, 0.38, "b")
    for z in (21.4, 40.6):                                                              # platforms with a rail, where men stand to change the lamps
        h = half(z) + 0.7; s.box("Zinc", -h, h, -h, h, z, z + 0.08, "")
        for q in (0.55, 1.05): s.sweep("Zinc", [(-h, -h), (h, -h), (h, h), (-h, h)], [(0, z + q), (0.04, z + q), (0.04, z + q + 0.04), (0, z + q + 0.04)], closed=True)
        for x, y in ((-h, -h), (h, -h), (h, h), (-h, h), (0, -h), (0, h), (-h, 0), (h, 0)): s.bar("Zinc", (x, y, z), (x, y, z + 1.1), 0.05)
    for q in (-0.2, 0.2): s.bar("Zinc", (q, 0.4, 0.4), (q, 0.2, TOP), 0.05)              # the ladder up the middle, and the feeder cables beside it
    for q in (0.5, 0.6): s.bar("chip:black", (q, 0.3, 0.4), (q - 0.2, 0.2, TOP), 0.07)
    with s.near(90):
        for k in range(int(TOP / 0.4)): z = 0.7 + k * 0.4; s.bar("Zinc", (-0.2, 0.4 - 0.2 * z / TOP, z), (0.2, 0.4 - 0.2 * z / TOP, z), 0.025)
    s.lathe("chip:white", 0, 0, [(0.42, TOP), (0.42, TOP + 0.1), (0.24, TOP + 0.15), (0.24, 52.0)], 10); s.lathe("chip:red", 0, 0, [(0.24, 52.0), (0.20, 55.0), (0.16, 56.0)], 10); s.lathe("chip:white", 0, 0, [(0.16, 56.0), (0.10, 60.0), (0, 60.02)], 8)
    for z in (49.2, 50.6, 52.0, 53.4):                                                   # the aerials themselves: panels on four faces
        for yaw in (0, 90, 180, 270):
            with s.turn(0, 0, 0, yaw): s.box("chip:cream", -0.22, 0.22, -0.62, -0.50, z, z + 1.15, ""); s.bar("Zinc", (0, -0.5, z + 0.55), (0, -0.1, z + 0.55), 0.05)
    for z, yaw, r in ((27.5, 40, 0.85), (31.0, 200, 0.75), (35.2, 120, 0.6), (35.6, 300, 0.6)):      # drums that talk to other hills
        a = math.radians(yaw); d_ = Vector((math.sin(a), -math.cos(a), 0)); c0 = Vector((0, 0, z)) + d_ * (half(z) + 0.45); s.tube("chip:ivory", [tuple(c0), tuple(c0 + d_ * 0.55)], r, 14); s.bar("Zinc", tuple(c0), tuple(Vector((0, 0, z)) + d_ * half(z) * 0.7), 0.12)
    LAMPS = [(0, 0, 60.25)] + [(sx * (half(40.6) + 0.66), sy * (half(40.6) + 0.66), 41.95) for sx, sy in ((-1, -1), (1, 1))] + [(sx * (half(21.4) + 0.66), sy * (half(21.4) + 0.66), 22.75) for sx, sy in ((-1, -1), (1, 1))]
    for x, y, z in LAMPS: s.lathe("Zinc", x, y, [(0.13, z - 0.25), (0.13, z - 0.17)], 8); s.lathe("glow:red", x, y, [(0.11, z - 0.17), (0.13, z), (0.09, z + 0.15), (0, z + 0.2)], 10)
    # its fence
    for yaw in (0, 90, 180, 270):
        with s.turn(0, 0, 0, yaw):
            for x in np.linspace(-4.4, 4.4, 5): s.box("Zinc", x - 0.035, x + 0.035, -4.435, -4.365, 0, 2.3, "b")
            for z in (0.12, 1.15, 2.2): s.box("Zinc", -4.4, 4.4, -4.42, -4.38, z, z + 0.04, "lr")
            with s.near(55):
                for x in np.arange(-4.3, 4.35, 0.13): s.box("Zinc", x - 0.008, x + 0.008, -4.408, -4.392, 0.06, 2.28, "tb")
            s.pic("danger", 1.1, -4.445, 1.2, 0.55)
    s.box("Zinc", -2.0, -0.6, 1.6, 2.7, 0, 1.9, "b"); s.box("Zinc", -2.06, -0.54, 1.54, 2.76, 1.9, 1.98, "")
s.flush("Mast")
RED = [(round(MAST[0] + x, 2), round(MAST[1] + y, 2), round(G + z, 2)) for x, y, z in LAMPS]
print("RED LAMPS", RED, flush=True)
for k, (dx, dy) in enumerate(((-3.4, -3.4), (3.4, 3.4), (3.4, -3.4))):                       # floodlights at its feet
    light("spot", (MAST[0] + dx, MAST[1] + dy, G + 0.6), kelvin(4600), 9000, "night", 0.4, aim=(MAST[0], MAST[1], 34), angle=32, blend=0.6, name="Mast flood")
for z, up, w_ in ((21.8, 40, 7000), (41.0, 57, 4200)):                                          # and more on the platforms, each lighting the next length
    h = half(z) + 0.9
    for sx, sy in ((1, -1), (-1, 1), (1, 1), (-1, -1)):
        light("spot", (MAST[0] + sx * h, MAST[1] + sy * h, G + z), kelvin(4600), w_ / 2, "night", 0.3, aim=(MAST[0], MAST[1], G + up), angle=34, blend=0.7, name="Mast flood")

# ---------------------------------------------------------------- the yard
s = Civic(17)
with s.turn(XL, SY, G - 0.03, -90): F.wall_strip(s, SY - 81.75, 3.0, "Brick common", "Dressed stone", 0.3, piers=4.0)
with s.turn(*W(14.05, 0), G - 0.03, YAW):                                                    # wall, gatehouse, bar
    F.wall_strip(s, GATE[0] - 14.05, 2.4, "Brick common", "Dressed stone", 0.3, piers=3.4)
with s.turn(*W(GATE[1], 0), G - 0.03, YAW): F.wall_strip(s, S0 - GATE[1] - 0.05, 2.4, "Brick common", "Dressed stone", 0.3, piers=3.0)
with s.turn(*W(15.6, 1.4), G, YAW):
    w_, d_ = 2.3, 2.6
    s.box("Brick common", -w_ / 2, w_ / 2, 0, d_, 0, 1.0, "tb"); s.box("Concrete", -w_ / 2 - 0.35, w_ / 2 + 0.35, -0.35, d_ + 0.35, 2.55, 2.75, ""); s.box(FIN, -w_ / 2 - 0.38, w_ / 2 + 0.38, -0.38, d_ + 0.38, 2.68, 2.78, "tb")
    for q in ((-w_ / 2, 0), (w_ / 2, 0), (w_ / 2, d_), (-w_ / 2, d_), (w_ / 2, d_ / 2)): s.box(FIN, q[0] - 0.05, q[0] + 0.05, q[1] - 0.05, q[1] + 0.05, 1.0, 2.55, "tb")
    for a, c_ in (((-w_ / 2, 0), (w_ / 2, 0)), ((w_ / 2, 0), (w_ / 2, d_)), ((w_ / 2, d_), (-w_ / 2, d_)), ((-w_ / 2, d_), (-w_ / 2, 0))):
        q = local(a, c_)
        with s.turn(q[0], q[1], 0, q[2]): F._glass(s, 0.05, q[3] - 0.05, 1.0, 2.55, 0.02, 0.002)
    s.box("timber", -w_ / 2 + 0.1, w_ / 2 - 0.1, 0.1, 0.65, 0.92, 0.97, ""); s.box("chip:black", 0.2, 0.65, 0.3, 0.6, 0.97, 1.30, ""); s.pic("scr3", 0.42, 0.295, 1.0, 0.34, 0.25, True); s.box("glow:white", -0.6, 0.6, 1.1, 1.25, 2.50, 2.55, "t"); s.box("chip:walnut", -0.5, 0.0, 1.4, 1.9, 0.45, 0.52); s.box("chip:walnut", -0.5, 0.0, 1.85, 1.92, 0.5, 1.15)
    with s.turn(0, 0, 0, 0): s.sign("gatehouse", 0, -0.40, 2.80, 0.9, lit=True, deep=0.06)
with s.turn(*W(GATE[0] + 0.85, 1.4), G, YAW):                                          # the bar, up
    s.box("chip:red", -0.18, 0.18, -0.16, 0.16, 0, 1.05, "b"); a = math.radians(72)
    for k in range(9): s.bar("chip:red" if k % 2 else "chip:white", (k * 0.62 * math.cos(a), 0, 0.95 + k * 0.62 * math.sin(a)), ((k + 1) * 0.62 * math.cos(a), 0, 0.95 + (k + 1) * 0.62 * math.sin(a)), 0.10)
with s.turn(*W(GATE[1] - 0.05, 0.0), G, YAW): s.pic("slow", 0.6, -0.03, 1.3, 0.62); s.pic("visitors", 1.5, -0.03, 1.45, 0.9, 0.32)
s.flush("Yard")
light("area", (*W(15.6, 2.7), G + 2.4), kelvin(3600), 520, "night", 0.8, aim=(*W(15.6, 2.7), 0), name="Gatehouse light")
with at(*W(sum(GATE) / 2, 0.35), G, YAW): F.gate(w=8.0, h=2.3, y=0.0, kind="mesh", open_=88, posts=True)
yard_lamp(-32.9, 97.4, 90, 9.5, 13000); yard_lamp(-3.0, 115.6, 215, 9.5, 9000); yard_lamp(-12.3, 101.6, -135, 9.5, 11000)
NAVY = (0.018, 0.045, 0.12)
thing("lorry", -9.8, 112.9, G, 0.6, NAVY)
thing("van", -30.6, 85.6, G, 90.6, NAVY); thing("van", -30.5, 88.8, G, 89.0, NAVY); thing("estate", -30.7, 92.0, G, 90.5, None)
exec(os.environ.get("LIV", ""))
side_text("livery", 1.171, -9.8, 112.9, 0.6, "livery", 1.0, G + 1.35, 0.95)
s = Civic(18)                                                                          # cables from the truck to the wall
with s.turn(0, 0, G):
    for k, w_ in enumerate((0.0, 0.10, 0.22)):
        s.tube("chip:black", [(-15.3 + w_ * 1.5, SY - 0.34, 1.0), (-15.2 + w_, SY - 0.45, 0.10), (-14.4 + w_, SY - 1.7 - w_, 0.03), (-13.2, SY - 2.6 - w_ * 2, 0.03), (-12.2, SY - 3.4 - w_ * 3, 0.03), (-11.05, SY - 3.7 - w_ * 3, 0.03), (-10.98, SY - 3.75 - w_ * 3, 0.95)], 0.022, 5)
    for x, y, yaw, c_ in ((-17.9, 116.9, 8, "chip:navy"), (-17.1, 117.0, -5, "chip:charcoal"), (-17.6, 116.9, 0, "chip:charcoal")):      # flight cases
        with s.turn(x, y, 0.62 if c_ == "chip:charcoal" and x == -17.6 else 0, yaw):
            s.block(c_, -0.38, 0.38, -0.3, 0.3, 0.06, 0.62, 0.012, "")
            for q in (-0.38, 0.38): s.box("steel", q - 0.02, q + 0.02, -0.31, 0.31, 0.05, 0.63, "")
s.flush("Cables")

# ---------------------------------------------------------------- the car park
s = Civic(19)
def low(a, c_, h=0.75):
    x, y, yaw, L = local(a, c_)
    with s.turn(x, y, G - 0.03, yaw):
        F.wall_strip(s, L, h, "Brick common", "Dressed stone", 0.28, piers=4.2)
low(W(S1 + 0.05, 0), W(71.8, 0)); low(W(78.6, 0), W(91.6, 0)); low((41.2, YN), (20.4, YN)); low((13.2, YN), (SX + 0.05, YN))
for yy in range(5):                                                                    # kerbs that stop the wheels
    with s.turn(*W(S1 + 0.75, 2.2 + yy * 2.62), G, YAW + 90): s.box("Concrete", -0.8, 0.8, -0.09, 0.09, 0, 0.12, "b")
for x in (4.5, 7.1, 9.7, 22.7, 25.3, 27.9, 30.5):
    with s.turn(x, 139.0, G): s.box("Concrete", -0.8, 0.8, -0.09, 0.09, 0, 0.12, "b")
with s.turn(*W(84.3, 1.3), G, YAW):                                                    # the attendant's hut, dark but for a heater
    s.box("chip:bottle", -0.85, 0.85, 0, 1.6, 0, 1.0, "tb"); s.box("chip:bottle", -1.05, 1.05, -0.2, 1.8, 2.25, 2.4, "")
    for q in ((-0.82, 0.03), (0.82, 0.03), (0.82, 1.57), (-0.82, 1.57)): s.box("chip:bottle", q[0] - 0.05, q[0] + 0.05, q[1] - 0.05, q[1] + 0.05, 1.0, 2.25, "tb")
    s.quad("Window glass", (-0.8, 0.02, 1.0), (0.8, 0.02, 1.0), (0.8, 0.02, 2.25), (-0.8, 0.02, 2.25)); s.quad("Window glass", (-0.82, 1.6, 1.0), (-0.82, 0, 1.0), (-0.82, 0, 2.25), (-0.82, 1.6, 2.25)); s.quad("Window glass", (0.82, 0, 1.0), (0.82, 1.6, 1.0), (0.82, 1.6, 2.25), (0.82, 0, 2.25)); s.quad("chip:tan", (-0.8, 1.55, 1.0), (0.8, 1.55, 1.0), (0.8, 1.55, 2.25), (-0.8, 1.55, 2.25)); s.box("glow:amber", -0.4, 0.4, 1.45, 1.54, 1.15, 1.22, "k")
s.flush("Car park")
with at(*W(79.9, 0.75), G, YAW): shops.lot_sign()
with at(21.2, 139.2, G, 180): shops.lot_sign()
yard_lamp(*W(74.2, 13.2), YAW + 10, 9.0, 7500)
yard_lamp(33.4, 136.6, 20, 8.5, 6000)
CARS = [("sedan", *W(S1 + 3.2, 2.2), YAW - 90, 0), ("hatch", *W(S1 + 3.0, 4.82), YAW + 91, 1), ("estate", *W(S1 + 3.2, 10.06), YAW - 89, 2), ("coupe", *W(S1 + 3.1, 12.7), YAW - 90, 3),
        ("van", 4.5, 136.4, 180, 4), ("sedan", 9.7, 136.6, 181, 5), ("pickup", 25.3, 136.5, 179, 6), ("hatch", 30.5, 136.7, 1, 7)]
PAINT = [(0.10, 0.02, 0.018), (0.18, 0.17, 0.14), (0.02, 0.05, 0.035), (0.35, 0.33, 0.28), (0.18, 0.17, 0.14), (0.02, 0.022, 0.026), (0.02, 0.05, 0.035), (0.10, 0.02, 0.018)]
for k, x, y, yaw, i in CARS: thing(k, x, y, G, yaw, PAINT[i])

# ---------------------------------------------------------------- the corner: offices over a late cafe
with fronts("lantern")[0].at(0):
    q = F.corner_building(15.12, 14.0, 180 - YAW, 5, "commercial", 7, cut=2.6, depth=11.0, wall="Limestone", spandrel="Paint dark", side="Brick common", lit=0.14)
    n = 0
    for e in q["sides"]:
        role = e["role"]
        for k, (x0, x1) in enumerate(e["bays"]):
            late = abs(e["yaw"] - YAW) < 3 or role == "corner"
            with at(e["x"], e["y"], 0, e["yaw"]), at((x0 + x1) / 2, 0, 0):
                if late: shops.shopfront(x1 - x0, "cafe", name="THE LATE EDITION" if x1 - x0 > 2.5 else None, state="open", seed=2, awning="red" if k % 2 == 0 else None, depth=0 if k > 1 else None)
                else: shops.shopfront(x1 - x0, ("tailor", "travel agent", "locksmith")[n % 3], state=("closed", "closed", "shuttered")[n % 3], seed=11 + n, depth=0); n += 1
    print("CORNER", [(e["role"], round(e["x"], 1), round(e["y"], 1), round(e["yaw"], 1), e["bays"]) for e in q["sides"]], flush=True)

# ---------------------------------------------------------------- furniture
for x, y, yaw, fn in ((*W(33.0, -0.9), YAW, lambda: S.bench(1.8, True, None, 1)), (*W(35.2, -0.8), YAW, lambda: S.bin_cast("green")), (*W(58.0, -0.8), YAW, lambda: S.bench(1.8, True, None, 2)), (*W(56.0, -0.8), YAW, lambda: S.flagpole(9.0)),
                      (6.6, 122.6, 0, lambda: S.dumpster("green", 0.6)), (3.0, 125.0, 90, lambda: S.sacks(4, 5)), (-32.3, 105.6, 90, lambda: S.pallets(3, 7)), (-32.4, 101.4, 90, lambda: S.crates(4, 8)), (*W(27.0, 8.0), YAW - 90, lambda: S.dumpster("blue", 0.3))):
    with near(75), at(x, y, G, yaw): fn()
for k, x, y in (("cone", -12.9, 109.6), ("cone", -6.8, 109.8), ("cone", *W(26.6, 2.0)), ("bin", *W(27.3, 5.4)), ("crate", -18.6, 116.4), ("barrel", -32.6, 116.6), ("sign", *W(8.0, -1.0)), ("chair", *W(17.0, 4.6)), ("bag", 3.0, 127.0)):
    loose(k, x, y)
sound("tv.sign", (*W(S0 + 14.5, 1.0), G + ROOF + 3), "loop_neon", 0.6); sound("tv.screens", (*W(S0 + w0, BK - 0.6), G + 2), "loop_tv", 0.5); sound("tv.mast", (MAST[0], MAST[1], G + 12), "loop_halyard", 0.7)
spot("tv.front", (*W(46, -2), G), (*W(46, 8), G + 2.4)); spot("tv.mast", (-15, 98, G), (MAST[0], MAST[1], G + 30))

# ---------------------------------------------------------------- looking
E = 1.6 + G
shot("road", (*W(20, -12.5), 1.3), (*W(50, 6), 9), 22)
shot("front", (*W(46, -9), 1.3), (*W(46, 4), 3.6), 22)
shot("lobby", (*W(48.5, -2.6), E), (*W(44, 12), 2.0), 20)
shot("gate", (*W(24.0, -11.5), 1.3), (-22, 104, 8), 22)
shot("yard", (-13, 92.5, E), (-13, 118, 6), 20)
shot("yard2", (-20, 116, E), (-8, 92, 7), 20)
shot("corner", (-23, 58.5, 1.3), (-14, 82, 9), 22)
shot("cafe", (*W(9, -8.5), E), (*W(6, 4), 2.6), 22)
shot("park", (20, 153.5, 1.3), (-10, 138, 7), 24)
shot("cars", (*W(86, -7), E), (14, 130, 4), 22)
shot("carsin", (12, 131.5, E), (24, 126, 3), 20)
shot("mast", (-9, 96, E), (-24, 104, 26), 16)
shot("street", (30, 101, 1.3), (-8, 104, 16), 20)
shot("lantern", (-60, 58, 1.3), (-24, 104, 24), 22)
shot("far", (-150, -40, 30), (-24, 104, 32), 40)
shot("above", (40, 40, 60), (0, 108, 4), 32)
shot("above2", (-70, 160, 62), (0, 108, 4), 32)
shot("plan", (4, 105, 130), (4, 105.1, 0), 50, res=(1, 1))
pictures()
merge({"Brick buff": "Brick common", "Verdigris": "Paint colour", "Neon dead": "Paint cream"})
day()
report("tv")
exec(os.environ.get("EXTRA", ""))
import _lamps; _lamps.night()
finish()
