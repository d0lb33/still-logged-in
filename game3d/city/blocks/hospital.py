"""St Brannoc's: the old infirmary of soot-red brick and stone, a concrete wing of the sixties, and the lit way in for ambulances between them.

  AROUND=1 SAVE=0 SHOT=gate,canopy RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/hospital.py
Plan, from the corner of Park Row and Ferry Road, metres: forecourt x 11..33 y 0..38 with two gates; the old range right across at y 38..52 under
slates, with the clock; an old ward wing down the west side; the new wing down the east; the emergency room in the forecourt's north-east corner under
its canopy; behind, a garden court on Upper Road between the boiler house, with the stack, and the nurses' house."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _uptown_kit import *  # noqa: E402,F401,F403

b = open_block("hospital")
rng = random.Random("brannoc")
yard(bpy.data.materials["Paving"])
EH_ = 4.6                                                      # the emergency room's roof
X0, Y0, W, D = -166.8, 160.1, 46.6, 67.2

BRICK, STONE, SLATE, CONC, TAR = "Brick soot", "Dressed stone", "Slate", "Concrete", "Tar roof"
FRAME, IRON, GLASS = "Paint cream", "Paint dark", "Window glass"
WHITE = own("Hospital white", None, 1.0, (0.56, 0.58, 0.56), 0.26, coat=0.6, dirt=0.3, low=0.3, stain=0.12, stain_scale=1.2)
TILE = own("Hospital tile", "long_white_tiles", 1.5, (0.40, 0.45, 0.42), (0.08, 0.35), normal=0.7, coat=0.4, dirt=0.25, stain=0.1)
LINO = own("Hospital floor", "old_linoleum_flooring_01", 2.6, (0.17, 0.21, 0.20), (0.06, 0.25), normal=0.2, coat=0.5, dirt=0.3, stain=0.2)
own("Hospital orange", None, 1.0, (0.62, 0.17, 0.02), 0.35, coat=0.3, dirt=0.3, stain=0.2)
own("Hospital green", None, 1.0, (0.015, 0.16, 0.09), 0.3, coat=0.4, dirt=0.3, stain=0.2)
own("Hospital blue", None, 1.0, (0.01, 0.05, 0.42), 0.12, coat=1.0, dirt=0.2)
TUBE = "Hospital tube"; glow(TUBE, (0.72, 0.92, 1.0), 2.6, "night")
glow("Hospital dial", (1.0, 0.78, 0.46), 0.8, "night")
SIGNRED = "Hospital red"; glow(SIGNRED, (1.0, 0.012, 0.010), 0.62, "night")
COLD = (0.70, 0.90, 1.0)
S.M("glass"); S.M("earth"); shops.M("steel")
COLDROOMS = (0, 1, 2, 3, 5, 6, 10, 11)                         # of the offices in the atlas: the green and the white ones, and the waiting room

s = soup("hospital")
s.m = np.array(Matrix.Translation((X0, Y0, G)))
AT = lambda x, y, z=0.0, yaw=0.0: at(X0 + x, Y0 + y, G + z, yaw)


def lamp_(kind, p, colour, watts, *a, **k):
    if "aim" in k:
        k["aim"] = (X0 + k["aim"][0], Y0 + k["aim"][1], G + k["aim"][2])
    return light(kind, (X0 + p[0], Y0 + p[1], G + p[2]), colour, watts, "night", *a, **k)


def lit_():
    return rng.choice((0.5, 0.75, 0.75, 1.0)) if rng.random() < 0.34 else 0.0


def ward_window(x, z, w, h, lit=None, rows=2, y=0.2):
    lit = lit_() if lit is None else lit
    warm = rng.random() < 0.18
    small_window(s, x, z, w, h, FRAME, lit, y, "home" if warm else "office", rng, rng.choices(("bare", "blind", "curtains", "closed"), (4, 4, 1.5, 1))[0], rows, 3.6,
                 None if warm else rng.choice(COLDROOMS), None if warm else FRAME)


# ---------------------------------------------------------------- the old brick
HEIGHTS = (4.5, 4.0, 4.0, 3.7)                                 # its floors
BASE = 0.95


def old_face(x, y, yaw, L, floors, bays, skip=(), z0=0.0, ends=(True, True), doors=(), arched=True, deep=0.2):
    """A front of the old infirmary: stone to the sills, brick above, a stone band at every floor, sashes in pairs of rows."""
    with s.turn(x, y, 0, yaw):
        bw = L / bays
        holes, wins, z = [], [], z0
        for k in range(floors):
            h = HEIGHTS[k]
            for i in range(bays):
                if (i, k) in skip:
                    continue
                cx = (i + 0.5) * bw
                if (i, k) in doors:
                    holes.append((cx - 0.85, cx + 0.85, 0, 3.25, 0.45)); wins.append((cx, 0, 1.7, 3.25, 0.45, "door")); continue
                w, hh = min(1.35, bw - 1.1), h - 1.75
                rise = 0.22 if arched and k in (0, 2) else 0.0
                holes.append((cx - w / 2, cx + w / 2, z + 1.05, z + 1.05 + hh, rise)); wins.append((cx, z + 1.05, w, hh, rise, k))
            z += h
        top = z
        s.wall(BRICK, 0, L, z0, top, holes)
        for cx, wz, w, hh, rise, k in wins:
            s.reveal(BRICK if k != "door" else STONE, F._outline(cx - w / 2, cx + w / 2, wz, wz + hh, rise), 0, deep, bottom=k != "door")
            if k == "door":
                F.door(s, cx, w, 2.55, 0, "double", "Paint colour", FRAME, 0.22, 0.75, None, 0.0)
                s.quad(GLASS, (cx - w / 2, 0.2, 2.6), (cx + w / 2, 0.2, 2.6), (cx + w / 2, 0.2, 3.2), (cx - w / 2, 0.2, 3.2))
                s.box(STONE, cx - 1.25, cx + 1.25, -0.40, 0.0, 3.35, 3.62, "k"); s.box(STONE, cx - 1.05, cx + 1.05, -0.30, 0.0, 3.62, 3.80, "k")
                for g in (-1, 1):
                    s.box(STONE, *sorted((cx + g * 0.88, cx + g * 1.12)), -0.16, 0, 0, 3.35, "k")
                    s.box(STONE, *sorted((cx + g * 0.90, cx + g * 1.12)), -0.34, 0, 2.95, 3.35, "kt")
                continue
            ward_window(cx, wz, w, hh - (rise * 0.6), None, 2)
            if rise:
                s.flat(FRAME, F._inset(F._outline(cx - w / 2, cx + w / 2, wz + hh - rise - 0.02, wz + hh, rise), 0.0), deep - 0.02)
            s.box(STONE, cx - w / 2 - 0.10, cx + w / 2 + 0.10, -0.08, 0.02, wz - 0.13, wz, "k")
            if k in (1, 3):
                s.box(STONE, cx - w / 2 - 0.12, cx + w / 2 + 0.12, -0.025, 0, wz + hh, wz + hh + 0.26, "k")
            with s.near(60):
                if rise:
                    F._voussoirs(s, cx, wz + hh, w, rise, BRICK)
                    s.prism(STONE, [(cx - 0.10, wz + hh - 0.02), (cx + 0.10, wz + hh - 0.02), (cx + 0.15, wz + hh + 0.34), (cx - 0.15, wz + hh + 0.34)], -0.05, 0.0)
                s.box(FRAME, cx - 0.014, cx + 0.014, deep - 0.012, deep, wz + 0.06, wz + hh - 0.06, "ktb")
        gaps = [(c - 0.88, c + 0.88) for c, _, _, _, _, k in wins if k == "door"]
        q = 0.0
        if z0 == 0.0:
            for a, c in sorted(gaps) + [(L, L)]:
                if a - q > 0.1:
                    s.box(STONE, q - (0.07 if q == 0 else 0), a + (0.07 if a == L else 0), -0.07, 0, 0, BASE, "kb")
                    s.box(STONE, q, a, -0.04, 0, BASE, BASE + 0.12, "kb")
                q = c
        z = z0
        for k in range(floors - 1):
            z += HEIGHTS[k]
            s.box(STONE, -0.05, L + 0.05, -0.05, 0, z - 0.02, z + 0.24, "k")
            s.box(STONE, -0.09, L + 0.09, -0.09, 0, z + 0.24, z + 0.32, "k")
        with s.near(80):
            for g, e in ((0, ends[0]), (1, ends[1])):
                if e:
                    F._quoins(s, g * L, BASE + 0.15, top - 0.3, 1 if g == 0 else -1, STONE)
        return top


def eaves(path, z, closed=False):
    s.sweep(STONE, path, [(0, z - 0.35), (0.06, z - 0.33), (0.06, z - 0.18), (0.22, z - 0.08), (0.34, z - 0.02), (0.36, z + 0.10), (0.0, z + 0.14)], closed=closed)


# the long range, y 38..52
MZ = sum(HEIGHTS)
old_face(11, 38, 0, 22, 4, 7, skip=[(i, 0) for i in (3, 4, 5, 6)] + [(3, k) for k in range(4)], doors=((1, 0),), ends=(False, False))
old_face(46.6, 38, 90, 14, 4, 4)
old_face(46.6, 52, 180, 46.6, 4, 14, skip=[(i, k) for i in (0, 1, 2) for k in (0, 1)] + [(i, 0) for i in (11, 12, 13)], doors=((7, 0),))
old_face(0, 52, 270, 14, 4, 4)
with s.turn(33, 38, 0, 0):                                     # what shows over the new wing's roof is plain brick
    s.wall(BRICK, 0, 13.6, 0, MZ)
with s.turn(0, 38, 0, 0):
    s.wall(BRICK, 0, 11, 0, MZ)
eaves([(0, 52), (0, 38), (46.6, 38), (46.6, 52)], MZ, True)
RZ, RISE = MZ + 0.12, 4.3                                       # its hipped roof, with a flat of lead along the top
o = [(-0.3, 37.7), (46.9, 37.7), (46.9, 52.3), (-0.3, 52.3)]
i_ = [(5.6, 43.6), (41.0, 43.6), (41.0, 46.4), (5.6, 46.4)]
s.add(SLATE, [(x, y, RZ) for x, y in o] + [(x, y, RZ + RISE) for x, y in i_], [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)])
s.prism(TAR, i_, RZ + RISE - 0.02, RZ + RISE + 0.02, "z")
s.sweep("Zinc", i_, [(0.02, RZ + RISE - 0.10), (0.12, RZ + RISE - 0.02), (0.08, RZ + RISE + 0.10), (-0.10, RZ + RISE + 0.10)], closed=True)
with s.near(120):
    for a, c in zip(o, i_):
        s.tube("Zinc", [(*a, RZ + 0.02), (*c, RZ + RISE + 0.04)], 0.09, 4)
for x in (13.6, 17.2, 27.2, 30.6, 36.2, 41.0):                  # attic rooms under the slates
    with s.turn(x, 37.95, 0, 0):
        F.dormer(s, 0, RZ + 0.75, 1.0, 1.35, 1.9, FRAME, "gable", 0.75 if x in (17.2, 41.0) else False, FRAME, 1.0)
for x in (5.0, 10.5, 16.0, 24.5, 30.0, 36.0, 41.5):
    with s.turn(x, 52.05, 0, 180):
        F.dormer(s, 0, RZ + 0.75, 1.0, 1.35, 1.9, FRAME, "gable", 0.75 if x in (10.5, 30.0) else False, FRAME, 1.0)
for x, y, n in ((8.0, 42.0, 4), (20.0, 48.2, 5), (33.5, 48.2, 5), (39.0, 42.0, 4)):
    F.chimney(s, x, y, RZ + 1.4, 5.0, 1.9, 0.75, n, BRICK)

# the frontispiece: stone, a big clock, a cupola with a lantern
with s.turn(17.6, 37.35, 0, 0):
    w = 8.9
    s.wall(STONE, 0, w, 0, MZ + 0.5, [(3.1, 5.8, 5.4, 11.4, 1.35), (1.05, 2.05, 5.6, 8.2, 0), (6.85, 7.85, 5.6, 8.2, 0), (1.05, 2.05, 9.5, 12.0, 0), (6.85, 7.85, 9.5, 12.0, 0)])
    for x in (0, w):
        s.quad(STONE, (x, 0, 0), (x, 0.7, 0), (x, 0.7, MZ + 0.5), (x, 0, MZ + 0.5))
    for cx, z, ww, h, r in ((4.45, 5.4, 2.7, 6.0, 1.35), (1.55, 5.6, 1.0, 2.6, 0), (7.35, 5.6, 1.0, 2.6, 0), (1.55, 9.5, 1.0, 2.5, 0), (7.35, 9.5, 1.0, 2.5, 0)):
        s.reveal(STONE, F._outline(cx - ww / 2, cx + ww / 2, z, z + h, r), 0, 0.3)
        if r:                                                  # the stair window
            F.window(s, cx, z, ww, h, "steel", r, FRAME, None, "stair", 0.26, plain=False)
            s.pane(cx, 0.52, z - 0.05, ww + 0.2, h + 0.1, "stair", 0.75, 2, 0.1, 8.2)
        else:
            ward_window(cx, z, ww, h, None, 2, 0.24)
        s.box(STONE, cx - ww / 2 - 0.14, cx + ww / 2 + 0.14, -0.12, 0.02, z - 0.2, z, "k")
    s.arch(STONE, [(5.8, 5.4)] + F._over(3.1, 5.8, 11.4, 1.35, 10) + [(3.1, 5.4)], 0.26, -0.08, 0.0)
    for x in (0.45, 2.55, 6.35, 8.45):                         # tall pilasters
        s.box(STONE, x - 0.32, x + 0.32, -0.22, 0, 4.7, MZ - 1.0, "k")
        s.box(STONE, x - 0.42, x + 0.42, -0.30, 0, MZ - 1.0, MZ - 0.65, "k")
        s.box(STONE, x - 0.42, x + 0.42, -0.30, 0, 4.45, 4.9, "k")
    s.sweep(STONE, [(0, 0.7), (0, 0), (w, 0), (w, 0.7)], [(0, MZ - 0.65), (0.24, MZ - 0.62), (0.24, MZ - 0.1), (0.38, MZ), (0.62, MZ + 0.12), (0.66, MZ + 0.36), (0.0, MZ + 0.5)])
    s.prism(STONE, [(-0.55, MZ + 0.5), (w + 0.55, MZ + 0.5), (w / 2 + 1.7, MZ + 3.0), (w / 2 + 1.7, MZ + 4.9), (w / 2 - 1.7, MZ + 4.9), (w / 2 - 1.7, MZ + 3.0)], -0.10, 0.9)
    for g in (-1, 1):                                          # the raking stones over the pediment
        a, c = (w / 2 + g * (w / 2 + 0.6), MZ + 0.5), (w / 2 + g * 1.7, MZ + 3.05)
        F._bar(s, STONE, a, c, -0.36, 0.34)
    s.box(STONE, w / 2 - 1.95, w / 2 + 1.95, -0.45, 1.2, MZ + 4.9, MZ + 5.25, "")
    # the clock
    cz = MZ + 3.05
    disc = lambda r, n=24: [(w / 2 + r * math.cos(t), cz + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    s.ring(STONE, disc(1.45), disc(1.18), -0.26, -0.10, out=-0.10)
    s.flat("Hospital dial", disc(1.19), -0.14)
    for k in range(12):
        a = math.pi * k / 6
        F._bar(s, IRON, (w / 2 + math.cos(a) * (0.82 if k % 3 else 0.74), cz + math.sin(a) * (0.82 if k % 3 else 0.74)), (w / 2 + math.cos(a) * 1.02, cz + math.sin(a) * 1.02), -0.155, 0.06 if k % 3 else 0.10)
    for deg, l, t in ((90 - 11.13 * 30, 0.60, 0.10), (90 - 8 * 6, 0.92, 0.07)):   # eight minutes past eleven, as everywhere in this city tonight
        a = math.radians(deg)
        F._bar(s, IRON, (w / 2 - math.cos(a) * 0.18, cz - math.sin(a) * 0.18), (w / 2 + math.cos(a) * l, cz + math.sin(a) * l), -0.18, t)
    # the cupola
    q = MZ + 5.25
    cx, cy = w / 2, 1.9
    s.box(STONE, cx - 1.7, cx + 1.7, cy - 1.9, cy + 1.7, MZ + 2.5, q + 0.35, "b")
    s.lathe(STONE, cx, cy, [(1.55, q + 0.35), (1.55, q + 0.75), (1.35, q + 0.8)], 8)
    for k in range(8):
        a = math.pi * (k + 0.5) / 4
        s.lathe(FRAME, cx + 1.22 * math.cos(a), cy + 1.22 * math.sin(a), [(0.13, q + 0.75), (0.10, q + 2.7)], 5)
    s.lathe("Hospital dial", cx, cy, [(0.62, q + 0.8), (0.62, q + 2.6)], 8)
    s.lathe("Verdigris", cx, cy, [(1.45, q + 2.65), (1.5, q + 2.85), (1.4, q + 2.95), (1.28, q + 3.5), (0.85, q + 4.2), (0.35, q + 4.65), (0.16, q + 4.8), (0.16, q + 5.2), (0.05, q + 5.35), (0.02, q + 7.2)], 12)
    ball_(s, "Verdigris", cx, cy, q + 6.0, 0.17, 5, 8)
    s.tube("Verdigris", [(cx - 0.55, cy, q + 6.6), (cx + 0.6, cy, q + 6.6)], 0.025, 3)
lamp_("point", (22.05, 36.0, MZ + 3.2), (1.0, 0.8, 0.55), 60, 0.4, name="Clock light")
lamp_("point", (22.05, 39.25, MZ + 7.0), (1.0, 0.8, 0.55), 70, 0.4, name="Cupola light")
for x in (19.6, 24.5):                                         # two floods on the emergency room's roof, turned on the old stone
    s.box(IRON, x - 0.16, x + 0.16, 35.35, 35.55, EH_ + 0.16, EH_ + 0.46, ""); s.box(IRON, x - 0.03, x + 0.03, 35.4, 35.5, EH_, EH_ + 0.2, "tb")
    lamp_("spot", (x, 35.6, EH_ + 0.55), kelvin(3100), 2600, 0.15, aim=(22.05 + (x - 22.05) * 0.5, 37.6, 18.0), angle=80, blend=0.9, name="Flood")
for x, y, tx, ty in ((13.4, 36.9, 14.4, 38.0), (32.0, 36.9, 30.0, 38.0)):
    lamp_("spot", (x, y, 4.3), kelvin(3100), 1500, 0.15, aim=(tx, ty, 14.0), angle=90, blend=0.9, name="Flood")

# ---------------------------------------------------------------- the ward wing, west: x 0..11, y 6..38
WZ = sum(HEIGHTS[:3])
old_face(0, 38, 270, 32, 3, 10)
old_face(11, 6, 90, 32, 3, 10, doors=((7, 0),))
old_face(0, 6, 0, 11, 3, 3, skip=[(1, 0), (1, 1), (1, 2)])
eaves([(0, 38), (0, 6), (11, 6), (11, 38)], WZ)
s.add(SLATE, [(-0.3, 5.7, WZ + 0.12), (11.3, 5.7, WZ + 0.12), (11.3, 38, WZ + 0.12), (-0.3, 38, WZ + 0.12), (5.5, 11.2, WZ + 3.7), (5.5, 38, WZ + 3.7)], [(0, 1, 4, -1), (1, 2, 5, 4), (3, 0, 4, 5)])
with s.near(120):
    for p in ((-0.3, 5.7), (11.3, 5.7)):
        s.tube("Zinc", [(*p, WZ + 0.14), (5.5, 11.2, WZ + 3.75)], 0.09, 4)
s.tube("Zinc", [(5.5, 11.2, WZ + 3.75), (5.5, 38, WZ + 3.75)], 0.10, 4)
for y in (16.0, 23.0, 30.0):                                   # the ward ventilators along the ridge
    s.box("Zinc", 5.0, 6.0, y - 0.5, y + 0.5, WZ + 3.2, WZ + 4.4, "b")
    s.prism("Zinc", [(4.75, WZ + 4.4), (6.25, WZ + 4.4), (5.5, WZ + 4.95)], y - 0.75, y + 0.75, "y", ends=2)
F.chimney(s, 9.4, 20.0, WZ + 0.6, 3.6, 0.75, 1.5, 3, BRICK); F.chimney(s, 1.6, 27.0, WZ + 0.6, 3.6, 0.75, 1.5, 3, BRICK)
# open balconies on the end, where they used to wheel the beds out for the air
with s.turn(0, 6, 0, 0):
    s.box(STONE, 2.9, 8.1, -2.4, 0.05, 0, 0.35, "kb")
    for k, z in enumerate((0.35, 4.5, 8.5)):
        s.wall(BRICK, 3.67, 7.33, max(z, 0.35), z + (3.9 if k else 4.1), [(4.5, 6.5, z + 0.02, z + 2.9, 0)], y=-0.02)
        s.reveal(BRICK, F._outline(4.5, 6.5, z + 0.02, z + 2.9), -0.02, 0.2, bottom=False)
        lv = 0.75 if k == 1 else 0.0
        for a, c in ((4.5, 5.5), (5.5, 6.5)):
            o = F._outline(a, c, z + 0.02, z + 2.9)
            s.ring(FRAME, o, F._inset(o, 0.09), 0.10, 0.15)
            s.flat(GLASS, F._inset(o, 0.05), 0.125)
            s.box(FRAME, a + 0.05, c - 0.05, 0.105, 0.145, z + 0.75, z + 0.87, "klr")
        s.pane(5.5, 0.45, z, 2.2, 2.95, "office", lv, 5, 0.05, 4.6)
        if k:
            s.box(CONC, 2.9, 8.1, -2.4, 0.0, z - 0.22, z, "k")
            s.sweep(IRON, [(2.95, -0.05), (2.95, -2.35), (8.05, -2.35), (8.05, -0.05)], [(-0.02, z + 1.02), (0.03, z + 1.02), (0.03, z + 1.07), (-0.02, z + 1.07)])
            s.sweep(IRON, [(2.95, -0.05), (2.95, -2.35), (8.05, -2.35), (8.05, -0.05)], [(-0.012, z + 0.12), (0.012, z + 0.12), (0.012, z + 0.15), (-0.012, z + 0.15)])
            for j in range(26):                                # thin bars, each a strip turned to the road
                x = 3.05 + j * 0.198
                s.quad(IRON, (x - 0.009, -2.35, z + 0.13), (x + 0.009, -2.35, z + 0.13), (x + 0.009, -2.35, z + 1.03), (x - 0.009, -2.35, z + 1.03))
            for j in range(11):
                for x in (2.95, 8.05):
                    y = -2.2 + j * 0.2
                    s.quad(IRON, (x, y - 0.009, z + 0.13), (x, y + 0.009, z + 0.13), (x, y + 0.009, z + 1.03), (x, y - 0.009, z + 1.03))
    F.porch(s, 3.9, 3.1, -0.02, 0.3, 90); F.porch(s, 3.9, 7.2, -0.02, 0.3, 110)
    for x in (3.0, 5.5, 8.0):
        s.lathe(IRON, x, -2.3, [(0.13, 0.35), (0.075, 0.55), (0.07, 8.3), (0.07, 11.6)], 8)
        with s.near(70):
            for z in (4.0, 8.0, 11.4):
                for g in (-1, 1):
                    if 2.9 < x + g * 0.4 < 8.1:
                        s.tube(IRON, [(x, -2.3, z - 0.55), (x + g * 0.16, -2.3, z - 0.16), (x + g * 0.55, -2.3, z + 0.06)], 0.022, 4)
    s.prism("Zinc", [(-2.7, 11.55), (0.0, 12.35), (0.0, 12.42), (-2.7, 11.62)], 2.7, 8.3, "x", ends=2)
    s.box("Old timber", 3.4, 5.2, -1.6, -1.1, 0.78, 0.84, ""); s.box("Old timber", 3.4, 5.2, -1.08, -1.0, 0.95, 1.25, "")
    for x in (3.5, 5.1):
        s.box(IRON, x - 0.03, x + 0.03, -1.58, -1.02, 0.35, 0.78, "tb")

# ---------------------------------------------------------------- the new wing, east: x 33..46.6, y 0..38, five floors of concrete and strip windows
NF, FH = 5, 3.45
NZ = NF * FH + 0.5


def strip_face(x, y, yaw, L, door=None, stair=None):
    """A front of the new wing. Between concrete bands the windows run on without a break, one steel upright every 1.55 m."""
    with s.turn(x, y, 0, yaw):
        n = round(L / 1.55); m = L / n
        for k in range(NF):
            z = 0.5 + k * FH
            a, c = z + 0.98, z + 2.75
            s.wall(CONC if k else TILE, 0, L, 0 if k == 0 else z - 0.72, a) if not (k == 0 and door) else s.wall(TILE, 0, L, 0, a, [(door[0], door[1], 0, a, 0)])
            s.box(CONC, 0, L, -0.09, 0.02, a - 0.02, a + 0.06, "klr")
            s.quad(CONC, (0, 0, a), (L, 0, a), (L, 0.24, a), (0, 0.24, a)); s.quad(CONC, (0, 0.24, c), (L, 0.24, c), (L, 0, c), (0, 0, c))
            run = 0
            while run < n:                                     # rooms three or four lights wide
                w = min(rng.choice((2, 3, 3, 4)), n - run)
                lv, pk = lit_(), rng.choice(COLDROOMS)
                x0, x1 = run * m, (run + w) * m
                s.pane((x0 + x1) / 2, 0.50, a - 0.05, x1 - x0, c - a + 0.1, "office", lv, pk, 0.95, max(4.6, (x1 - x0) + 0.2))
                for j in range(w):
                    if rng.random() < (0.35 if lv else 0.5):   # a slatted blind, let down as far as somebody pleased
                        h = rng.choice((0.35, 0.6, 0.9, 1.4)); u = x0 + j * m
                        s.quad(FRAME, (u + 0.05, 0.36, c - h), (u + m - 0.05, 0.36, c - h - rng.choice((0, 0, 0.05))), (u + m - 0.05, 0.36, c), (u + 0.05, 0.36, c))
                s.box(FRAME, x1 - 0.05, x1 + 0.05, 0.27, 0.55, a, c, "ktb") if x1 < L - 0.1 else None
                run += w
            for i in range(n + 1):
                u = min(max(i * m, 0.04), L - 0.04)
                s.box("Shop steel", u - 0.035, u + 0.035, 0.14, 0.24, a, c, "ktb")
            s.quad(GLASS, (0, 0.20, a), (L, 0.205, a), (L, 0.20, c), (0, 0.195, c))
            with s.near(60):
                for i in range(n):
                    if i % 3 == 1:                             # hoppers at the foot of every third light
                        s.box("Shop steel", i * m + 0.04, (i + 1) * m - 0.04, 0.15, 0.22, a + 0.48, a + 0.53, "klr")
                s.box("Shop steel", 0, L, 0.15, 0.24, a, a + 0.05, "kblr"); s.box("Shop steel", 0, L, 0.15, 0.24, c - 0.05, c, "ktlr")
        s.wall(CONC, 0, L, 0.5 + (NF - 1) * FH + 2.75, NZ + 0.9)
        for i in range(0, n + 1, 4):                           # ribs that carry it
            u = min(max(i * m, 0.16), L - 0.16)
            if door and door[0] - 0.2 < u < door[1] + 0.2:
                continue
            s.box(CONC, u - 0.16, u + 0.16, -0.24, 0, 0, NZ + 0.5, "kb")
        with s.near(90):                                       # rust and lime run down from the joints
            for i in range(4, n, 4):
                F.downpipe(s, i * m + 0.32, 0.1, NZ, 0.0) if i == 8 else None


strip_face(33, 0, 0, 13.6)
strip_face(46.6, 0, 90, 38)
strip_face(33, 38, 270, 38)
with s.turn(46.6, 38, 0, 180):
    s.wall(CONC, 0, 13.6, MZ - 0.5, NZ + 0.9)
roof = [(33, 0), (46.6, 0), (46.6, 38), (33, 38)]
s.sweep(CONC, roof, [(0.0, NZ + 0.9), (0.05, NZ + 0.9), (0.05, NZ + 1.0), (-0.28, NZ + 1.0), (-0.28, NZ + 0.2)], closed=True)
flat_roof(s, roof, NZ + 0.2)
R = NZ + 0.2
with s.turn(39.8, 30.0, R, 0):
    F.penthouse(s, 0, 0, 0, 6.0, 5.0, 3.1, CONC, kind="lift")
F.roof_tank(s, 43.4, 23.0, R, 1.3, 2.3, 1.6)
for x, y in ((36.0, 20.0), (38.2, 20.0), (36.0, 22.2)):
    F.aircon(s, x, R, y, "roof", 1.5, 1.1)
F.vents(s, 42.0, 14.0, R, 5, 1.3); F.skylight(s, 37.0, 10.0, R, 3.0, 1.6, True); F.aerial(s, 44.8, 33.0, R, 7.0)
s.block("Zinc", 35.6, 41.0, 15.0, 15.9, R + 0.35, R + 1.05, 0.03, ""); s.block("Zinc", 35.6, 36.5, 15.9, 19.0, R + 0.35, R + 1.05, 0.03, "")
for x in (36.0, 38.4, 40.6):
    s.box(IRON, x - 0.05, x + 0.05, 15.2, 15.7, R, R + 0.36, "tb")
with s.near(80):
    for y in (15.95, 17.0, 18.0):
        s.box("Zinc", 35.55, 36.55, y, y + 0.06, R + 0.30, R + 1.10, "")

for x, y, yaw in ((36.6, 0, 0), (43.0, 0, 0), (46.6, 9.3, 90), (46.6, 21.7, 90), (46.6, 34.1, 90)):   # bulkhead lamps over the pavement
    with s.turn(x, y, 0, yaw):
        s.block("Shop steel", -0.19, 0.19, -0.10, 0.0, 3.36, 3.54, 0.015, ""); s.box(TUBE, -0.16, 0.16, -0.112, -0.10, 3.375, 3.52, "k")
    a = math.radians(yaw)
    lamp_("point", (x + math.sin(a) * 0.45, y - math.cos(a) * 0.45, 3.3), COLD, 170, 0.12, name="Bulkhead")

# ---------------------------------------------------------------- behind: the boiler house and its stack, the nurses' house, the garden court
BH = 7.2
for x, y, yaw, L, holes in ((0, 67.2, 270, 15.2, [(1.6 + i * 3.2, 3.4 + i * 3.2, 2.4, 5.6, 0.9) for i in range(4)]), (12, 52, 90, 15.2, [(5.6, 7.4, 2.6, 5.6, 0.9), (9.2, 11.0, 2.6, 5.6, 0.9)]),
                            (12, 67.2, 180, 12, [(1.2, 4.6, 0, 3.6, 0), (6.6, 8.4, 2.4, 5.6, 0.9), (9.4, 11.2, 2.4, 5.6, 0.9)])):
    with s.turn(x, y, 0, yaw):
        s.wall(BRICK, 0, L, 0, BH, holes)
        s.box(BRICK, -0.06, L + 0.06, -0.06, 0, 0, 0.8, "kb")
        for a, c, z, z1, r in holes:
            s.reveal(BRICK, F._outline(a, c, z, z1, r), 0, 0.3, bottom=z > 0)
            if z == 0:
                F.door(s, (a + c) / 2, c - a, z1, 0, "loading", "Paint colour", IRON, 0.25, None, None, 0.0)
                F.porch(s, c + 0.5, 3.2, 0, 0.3, 70)
                continue
            F.window(s, (a + c) / 2, z, c - a, z1 - z, "steel", r, IRON, None, "office", 0.26, plain=True)
            s.box(STONE, a - 0.1, c + 0.1, -0.07, 0.02, z - 0.13, z, "k")
        for i in range(5):
            x_ = min(max(i * L / 4, 0.3), L - 0.3)
            if not any(a - 0.3 < x_ < c + 0.3 for a, c, *_ in holes):
                s.box(BRICK, x_ - 0.3, x_ + 0.3, -0.14, 0, 0.8, BH - 0.5, "kb")
        s.box(STONE, -0.10, L + 0.10, -0.12, 0, BH - 0.5, BH - 0.25, "k")
F.parapet(s, [(0, 67.2), (0, 52), (12, 52), (12, 67.2), (0, 67.2)], BH, BH + 0.7, BRICK, STONE, 0.3, roof=BH + 0.05)
flat_roof(s, [(0, 52), (12, 52), (12, 67.2), (0, 67.2)], BH + 0.05)
CX, CY = 4.4, 60.0                                             # the stack
s.box(BRICK, CX - 1.75, CX + 1.75, CY - 1.75, CY + 1.75, BH, BH + 3.2, "b"); s.sweep(STONE, [(CX - 1.75, CY - 1.75), (CX + 1.75, CY - 1.75), (CX + 1.75, CY + 1.75), (CX - 1.75, CY + 1.75)], [(0, BH + 2.9), (0.14, BH + 3.0), (0.14, BH + 3.2), (-0.3, BH + 3.5)], closed=True)
s.lathe(BRICK, CX, CY, [(1.65, BH + 3.2), (1.12, 34.0)], 12)
s.lathe(STONE, CX, CY, [(1.13, 33.0), (1.28, 33.2), (1.28, 33.5), (1.13, 33.6)], 12)
s.lathe(BRICK, CX, CY, [(1.12, 34.0), (1.42, 34.7), (1.42, 35.5), (1.05, 35.6), (0.8, 35.6), (0.8, 33.0)], 12)
for z in np.linspace(BH + 6, 32, 9):
    r = 1.65 + (1.12 - 1.65) * (z - BH - 3.2) / (34 - BH - 3.2)
    s.lathe(IRON, CX, CY, [(r, z), (r + 0.035, z), (r + 0.035, z + 0.12), (r, z + 0.12)], 12)
with s.near(110):
    for k in range(60):                                        # iron rungs up the side
        z = BH + 3.6 + k * 0.42; r = 1.65 + (1.12 - 1.65) * (z - BH - 3.2) / (34 - BH - 3.2)
        s.tube(IRON, [(CX + r - 0.03, CY - 0.18, z), (CX + r + 0.14, CY - 0.18, z), (CX + r + 0.14, CY + 0.18, z), (CX + r - 0.03, CY + 0.18, z)], 0.012, 3)
s.lathe(SIGNRED, CX, CY - 1.45, [(0, 35.65), (0.12, 35.65), (0.12, 35.9), (0, 35.95)], 6)
lamp_("point", (CX, CY - 1.7, 36.1), (1.0, 0.1, 0.05), 60, 0.2, name="Stack light")
s.lathe("Zinc", 8.5, 56.0, [(0.35, BH), (0.35, BH + 3.4), (0.42, BH + 3.4), (0.42, BH + 3.6), (0.0, BH + 3.75)], 10)
F.vents(s, 8.0, 63.5, BH + 0.05, 4, 1.2)
s.tube("Zinc", [(9.8, 52.3, BH + 0.7), (9.8, 58.0, BH + 0.7), (7.6, 60.0, BH + 0.7), (CX + 1.7, 60.0, BH + 0.7)], 0.24, 8)

for x, y, yaw, L, n, dr in ((36, 67.2, 270, 15.2, 5, ((2, 0),)), (46.6, 52, 90, 15.2, 5, ()), (46.6, 67.2, 180, 10.6, 3, ())):
    old_face(x, y, yaw, L, 2, n, doors=dr)
NH = HEIGHTS[0] + HEIGHTS[1]
eaves([(36, 52.2), (36, 67.2), (46.6, 67.2), (46.6, 52.2)][::-1], NH)
s.add(SLATE, [(35.7, 52, NH + 0.12), (46.9, 52, NH + 0.12), (46.9, 67.5, NH + 0.12), (35.7, 67.5, NH + 0.12), (41.3, 52, NH + 3.6), (41.3, 62.5, NH + 3.6)], [(1, 2, 5, 4), (3, 0, 4, 5), (2, 3, 5, -1)])
s.tube("Zinc", [(41.3, 52, NH + 3.64), (41.3, 62.5, NH + 3.64)], 0.09, 4)
F.chimney(s, 38.4, 58.0, NH + 1.0, 3.2, 0.7, 1.4, 3, BRICK)

# ---------------------------------------------------------------- the emergency room: x 19..33, y 29..38
EX0, EX1, EY, EH = 19.0, 33.0, 29.0, 4.45
with s.turn(EX0, EY, 0, 0):
    w = EX1 - EX0
    s.wall(TILE, 0, w, 0, EH + 0.6, [(1.2, 9.6, 0.0, 3.0, 0), (10.6, 13.0, 1.1, 2.7, 0)])
    s.reveal("Shop steel", F._outline(1.2, 9.6, 0, 3.0), 0, 0.2, bottom=False); s.reveal(TILE, F._outline(10.6, 13.0, 1.1, 2.7), 0, 0.2)
    small_window(s, 11.8, 1.1, 2.4, 1.6, "Shop steel", 1.0, 0.18, "office", rng, "blind", 1, 4.6, 5, FRAME)
    xs = [1.2, 3.0, 4.15, 6.65, 7.8, 9.6]                       # fixed lights either side of the doors
    for u in xs:
        s.box("Shop steel", max(1.2, u - 0.04), min(9.6, u + 0.04), 0.08, 0.18, 0, 3.0, "ktb")
    for z in (0.0, 2.42, 2.92):
        s.box("Shop steel", 1.2, 9.6, 0.08, 0.18, z, z + 0.08, "klr") if z else [s.box("Shop steel", a, c, 0.08, 0.18, 0, 0.12, "klr") for a, c in ((1.2, 4.15), (6.65, 9.6))]
    for a, c in ((1.2, 3.0), (3.0, 4.15), (6.65, 7.8), (7.8, 9.6)):
        s.quad(GLASS, (a, 0.13, 0.1), (c, 0.13, 0.1), (c, 0.13, 2.42), (a, 0.13, 2.42))
    s.quad(GLASS, (1.2, 0.13, 2.5), (9.6, 0.13, 2.5), (9.6, 0.13, 2.92), (1.2, 0.13, 2.92))
    for a, y in ((3.42, 0.22), (6.18, 0.22)):                   # the two sliding leaves, stopped a little apart
        o = F._outline(a, a + 1.2, 0.02, 2.42)
        s.ring("Shop steel", o, F._inset(o, 0.055), y - 0.02, y + 0.02)
        s.flat(GLASS, F._inset(o, 0.04), y)
        s.box(WHITE, a + 0.06, a + 1.14, y - 0.024, y - 0.022, 1.32, 1.40, "k")
    s.box("Shop steel", 3.3, 7.5, 0.02, 0.30, 2.42, 2.60, "k")  # the rail they hang from, and the eye that sees you coming
    s.box(IRON, 5.28, 5.52, -0.06, 0.02, 2.47, 2.56, "k")
    s.box(IRON, 4.15, 6.65, -0.65, 0.05, 0.004, 0.014, "b")
    # inside
    I0, I1, IY, IH = 0.3, 13.7, 8.2, 3.15
    s.quad(LINO, (0.0, 0.0, 0.01), (I1, 0.0, 0.01), (I1, IY, 0.01), (0.0, IY, 0.01))
    s.reach = 90
    s.quad(FRAME, (0.0, 0.2, IH), (I1, 0.2, IH), (I1, IY, IH), (0.0, IY, IH))
    s.quad(TILE, (0.0, IY, 0), (I1, IY, 0), (I1, IY, IH), (0.0, IY, IH))
    s.quad(TILE, (I0, 0.2, 0), (I0, IY, 0), (I0, IY, IH), (I0, 0.2, IH)); s.quad(TILE, (10.2, IY, 0), (10.2, 0.2, 0), (10.2, 0.2, IH), (10.2, IY, IH))
    s.box("Paint colour", I0, 10.2, IY - 0.015, IY, 0.0, 1.15, "k"); s.box("Paint colour", I0, I0 + 0.015, 0.2, IY, 0, 1.15, "l")
    for x in (2.6, 5.4, 8.2):                                  # tubes in troughs
        for y in (2.0, 5.2):
            s.box(FRAME, x - 0.75, x + 0.75, y - 0.12, y + 0.12, IH - 0.09, IH, "t")
            s.box(TUBE, x - 0.70, x + 0.70, y - 0.07, y + 0.07, IH - 0.12, IH - 0.09, "t")
    for cx in (4.3, 5.45):                                     # the swing doors through to the wards, with round lights in them
        s.box("Paint cream", cx - 0.56, cx + 0.56, IY - 0.06, IY, 0.02, 2.2, "kb")
        s.prism("Shop steel", [(cx + 0.17 * math.cos(t), 1.55 + 0.17 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]], IY - 0.07, IY - 0.06)
        s.prism(TUBE, [(cx + 0.13 * math.cos(t), 1.55 + 0.13 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]], IY - 0.075, IY - 0.07)
        s.box("Shop steel", cx - 0.5, cx + 0.5, IY - 0.07, IY - 0.06, 0.05, 0.35, "k")
    s.box("Shop steel", 3.66, 6.09, IY - 0.08, IY, 2.2, 2.28, "k")
    s.box(WHITE, 7.0, 10.0, 4.9, 5.35, 0, 1.08, "b"); s.box("Shop steel", 6.9, 10.1, 4.82, 5.6, 1.08, 1.12, "")    # the desk
    s.box("Paint colour", 7.0, 10.0, 4.885, 4.9, 0.12, 0.9, "k")
    with s.near(50):
        s.box(IRON, 8.6, 9.0, 5.2, 5.45, 1.12, 1.42, "b"); s.box(FRAME, 7.5, 7.9, 5.0, 5.3, 1.12, 1.18, "b"); s.box(IRON, 7.2, 7.32, 5.0, 5.2, 1.12, 1.2, "b")
        for k in range(5):                                     # papers on a board
            s.quad(WHITE if k % 2 else FRAME, *[(6.45 + (k % 3) * 0.26 + a, IY - 0.022, 1.45 + (k // 3) * 0.36 + c) for a, c in ((0, 0), (0.2, 0.004), (0.2, 0.284), (0, 0.28))])
    s.box("Old timber", 6.38, 7.3, IY - 0.02, IY, 1.38, 2.2, "k")
    for k in range(4):                                         # moulded chairs in a row on one rail, down the left wall
        y = 1.3 + k * 0.62
        s.box("Hospital orange", 0.45, 0.88, y, y + 0.48, 0.42, 0.46, ""); s.prism("Hospital orange", [(0.40, 0.44), (0.45, 0.42), (0.40, 0.86), (0.36, 0.86)], y + 0.02, y + 0.46, "y", ends=2)
    s.box(IRON, 0.62, 0.68, 1.3, 3.65, 0.34, 0.42, "")
    for y in (1.5, 3.4):
        s.box(IRON, 0.62, 0.68, y, y + 0.05, 0, 0.36, "tb")
    s.box(SIGNRED, 1.7, 2.45, IY - 0.62, IY - 0.60, 0.95, 1.75, "k"); s.box("Shop steel", 1.65, 2.5, IY - 0.60, IY - 0.02, 0.0, 1.85, "b")     # a drinks machine
    s.box(TUBE, 1.75, 2.4, IY - 0.625, IY - 0.62, 0.55, 0.88, "k")
    with s.turn(2.9, 3.9, 0, 12):                               # a trolley, made up
        s.block(FRAME, -0.32, 0.32, -0.95, 0.95, 0.72, 0.84, 0.03, ""); s.block(WHITE, -0.26, 0.26, 0.50, 0.88, 0.84, 0.93, 0.03, "b")
        s.box("Paint colour", -0.33, 0.33, -0.95, 0.35, 0.80, 0.855, "b")
        for x in (-0.36, 0.36):
            s.tube("Shop steel", [(x, -0.7, 0.72), (x, -0.7, 1.05), (x, 0.6, 1.05), (x, 0.6, 0.72)], 0.014, 5)
        for y in (-0.75, 0.75):
            s.box("Shop steel", -0.28, 0.28, y - 0.02, y + 0.02, 0.16, 0.72, "tb")
            for x in (-0.28, 0.28):
                s.lathe(IRON, x, y, [(0.0, 0.0), (0.06, 0.0), (0.06, 0.13), (0, 0.13)], 6)
    s.reach = 0
with s.turn(EX0, 38, 0, 270):
    s.wall(TILE, 0, 9, 0, EH + 0.6, [(1.0, 3.2, 1.1, 2.7, 0)])
    s.reveal(TILE, F._outline(1.0, 3.2, 1.1, 2.7), 0, 0.2)
    small_window(s, 2.1, 1.1, 2.2, 1.6, "Shop steel", 0.75, 0.18, "office", rng, "blind", 1, 4.6, 3, FRAME)
er = [(EX0, 38), (EX0, EY), (EX1, EY)]
s.sweep(CONC, er, [(0.0, EH + 0.5), (0.05, EH + 0.5), (0.05, EH + 0.66), (-0.25, EH + 0.66), (-0.25, EH + 0.15)])
s.add(TAR, [(EX0, EY, EH + 0.15), (EX1, EY, EH + 0.15), (EX1, 38, EH + 0.15), (EX0, 38, EH + 0.15)], [(0, 1, 2, 3)])
for x in (22.0, 29.5):
    F.skylight(s, x, 33.5, EH + 0.15, 1.8, 1.2, True)
F.aircon(s, 25.6, EH + 0.15, 35.0, "roof", 1.3, 0.9)
lamp_("area", (24.5, 33.4, 3.0), COLD, 330, 6.0, aim=(24.5, 33.4, 0), size_y=5.0, name="Ward light")
lamp_("point", (24.0, 30.6, 2.5), COLD, 60, 0.6, name="Ward light")

# the canopy
KX0, KX1, KY0, KZ = 18.4, 32.95, 20.6, 3.75
s.box(FRAME, KX0 + 0.12, KX1, KY0 + 0.12, EY, KZ, KZ + 0.05, "tkblr")
s.quad(TAR, (KX0, KY0, KZ + 0.62), (KX1, KY0, KZ + 0.62), (KX1, EY, KZ + 0.62), (KX0, EY, KZ + 0.62))
s.sweep(WHITE, [(KX0, EY), (KX0, KY0), (KX1, KY0)], [(-0.12, KZ - 0.05), (0.0, KZ - 0.05), (0.0, KZ + 0.85), (-0.12, KZ + 0.85), (-0.12, KZ + 0.55)])
s.sweep(SIGNRED, [(KX0, EY), (KX0, KY0), (KX1, KY0)], [(0.02, KZ - 0.03), (0.03, KZ - 0.03), (0.03, KZ + 0.03), (0.02, KZ + 0.03)])
for x in (19.2, 25.6, 32.3):
    s.lathe(WHITE, x, KY0 + 0.75, [(0.24, 0), (0.24, 0.12), (0.13, 0.16), (0.13, KZ)], 10)
    s.lathe("Hospital orange", x, KY0 + 0.75, [(0.135, 0.35), (0.14, 0.35), (0.14, 1.25), (0.135, 1.25)], 10)
    s.lathe(IRON, x, KY0 + 0.75, [(0.142, 0.62), (0.144, 0.62), (0.144, 0.92), (0.142, 0.92)], 10)
for x in (20.4, 23.4, 26.4, 29.4, 32.0):
    for y in (22.4, 25.0, 27.6):
        s.box(FRAME, x - 0.68, x + 0.68, y - 0.11, y + 0.11, KZ - 0.07, KZ, "t")
        s.box(TUBE, x - 0.64, x + 0.64, y - 0.065, y + 0.065, KZ - 0.095, KZ - 0.07, "t")
lamp_("area", (25.7, 24.8, KZ - 0.12), COLD, 1250, 12.0, aim=(25.7, 24.8, 0), size_y=6.5, name="Canopy light")
for x in (21, 26, 31):
    lamp_("point", (x, 24.8, 3.0), COLD, 70, 0.5, name="Canopy light")

with shops.bags("Emergency sign", fine=90) as (bag, fine_):
    with bag.at(X0 + 25.6, Y0 + KY0 - 0.02, G, 0):
        shops.channel(bag, "EMERGENCY", 0, -0.20, KZ + 0.15, 0.62, "glow:white", "steel", 0.05)
    with bag.at(X0 + 39.8, Y0 - 0.26, G, 0):                   # the name, on the new wing's brow
        shops.channel(bag, "ST BRANNOC'S", 0, -0.05, NZ - 0.55, 1.15, "glow:white", "steel", 0.12, fit=12.4)
    with bag.at(X0 + 22.15, Y0 + 0.02, G, 0):                  # and in bronze by the gates
        shops.channel(bag, "ST BRANNOC'S HOSPITAL", 0, -0.075, 1.02, 0.30, "chip:gold", "steel", 0.03, fit=6.4)
s.box(SIGNRED, 20.3, 30.9, KY0 - 0.16, KY0, KZ + 0.02, KZ + 0.90, "k")
lamp_("area", (25.6, KY0 - 0.5, KZ + 0.4), (1.0, 0.10, 0.06), 420, 9.0, aim=(25.6, KY0 - 6, 0), size_y=0.7, name="Emergency sign light")
lamp_("area", (39.8, -1.2, NZ + 0.2), (0.85, 0.95, 1.0), 160, 9.0, aim=(39.8, 0.4, NZ - 1.5), size_y=0.6, name="Name light")


def totem(x, y, yaw, arrow):
    """The sign at the gate: a lit red box on two legs, white words, an arrow."""
    with s.turn(x, y, 0, yaw):
        for g in (-0.62, 0.62):
            s.box("Shop steel", g - 0.05, g + 0.05, -0.05, 0.05, 0, 2.3, "tb")
        s.box("Shop steel", -0.95, 0.95, -0.12, 0.12, 2.25, 3.55, "")
        for q in (-1, 1):
            f_ = q * 0.123
            s.quad(SIGNRED, *(((-0.9, f_, 2.30), (0.9, f_, 2.30), (0.9, f_, 3.50), (-0.9, f_, 3.50)) if q < 0 else ((0.9, f_, 2.30), (-0.9, f_, 2.30), (-0.9, f_, 3.50), (0.9, f_, 3.50))))
            d = arrow * (-q)
            for poly in ([(-0.45 * d, 2.52), (0.12 * d, 2.52), (0.12 * d, 2.72), (-0.45 * d, 2.72)], [(0.10 * d, 2.40), (0.48 * d, 2.62), (0.10 * d, 2.84)]):
                s.prism(TUBE, poly if d > 0 else poly[::-1], *sorted((f_, f_ + q * 0.012)))
    with shops.bags("Gate sign", fine=80) as (bag, fine_):
        for q in (0, 180):
            with bag.at(X0 + x, Y0 + y, G, yaw + q):
                shops.channel(bag, "EMERGENCY", 0, -0.14, 3.02, 0.27, "glow:white", "steel", 0.015, fit=1.62)
    a = math.radians(yaw)
    lamp_("point", (x + math.sin(a) * 0.9, y - math.cos(a) * 0.9, 2.8), (1.0, 0.14, 0.09), 90, 0.5, name="Gate sign light")
    lamp_("point", (x - math.sin(a) * 0.9, y + math.cos(a) * 0.9, 2.8), (1.0, 0.14, 0.09), 60, 0.5, name="Gate sign light")


# ---------------------------------------------------------------- the forecourt
GA, GB = (12.2, 17.4), (26.9, 32.1)                            # its two gates
ZT = 0.007
isle = arc(24.2, 17.0, 1.6, 0, 90, 5) + arc(20.6, 17.0, 1.6, 90, 180, 5) + arc(20.6, 6.0, 1.6, 180, 270, 5) + arc(24.2, 6.0, 1.6, 270, 360, 5)
drive = [(11.05, 2.6), (12.2, 0.0), (17.4, 0.0), (18.4, 2.4), (25.9, 2.4), (26.9, 0.0), (32.1, 0.0), (32.95, 2.6), (32.95, 28.0), (19.0, 28.0), (18.9, 36.5), (11.05, 36.5)]
lay(s, "Wet tar", drive, ZT, [isle])


def kerb_(path, closed=False, h=0.0, w=0.14):
    s.sweep("Granite kerb", path, [(0, 0.0), (0, h + 0.012), (-w, h + 0.012), (-w, 0.0)] if h else [(0, 0.010), (-w, 0.010)], closed=closed, caps=False)


kerb_([(x, y) for x, y in isle], True, 0.13, 0.16)
grass_ = [(22.4 + (x - 22.4) * 0.93, 11.5 + (y - 11.5) * 0.975) for x, y in isle]
s.prism("Wet grass", grass_, 0.0, 0.15, "z")
for a, c in zip(drive, drive[1:]):                             # an edge of setts where the tar meets the slabs
    if a[1] > 0 or c[1] > 0:
        s.sweep("Street setts", [a, c], [(-0.02, 0.009), (0.24, 0.009)], caps=False) if c[1] < 3 or a[1] < 3 else None
for (a, c) in (((25.4, 24.2), (32.4, 24.2)), ((25.4, 27.6), (32.4, 27.6)), ((25.4, 24.2), (25.4, 27.6)), ((32.4, 24.2), (32.4, 27.6))):
    d = (V2(c) - V2(a)).normalized(); n = Vector((-d.y, d.x)) * 0.05
    s.quad("Road paint yellow", (a[0] - n.x, a[1] - n.y, 0.0095), (c[0] - n.x, c[1] - n.y, 0.0095), (c[0] + n.x, c[1] + n.y, 0.0095), (a[0] + n.x, a[1] + n.y, 0.0095))
for q in np.arange(26.2, 32.0, 1.0):
    s.quad("Road paint yellow", (q - 0.05, 27.6, 0.0095), (q + 0.05, 27.6, 0.0095), (q + 0.35, 28.0, 0.0095), (q + 0.25, 28.0, 0.0095))


def front_wall(x0, x1, y=0.0, yaw=0.0, h=0.85, bars=True):
    """Low brick, a stone coping, spears on it: cheap strips from the road, square iron close by."""
    L = x1 - x0
    s.box(BRICK, x0, x1, y + 0.02, y + 0.36, 0, h, "tb"); s.box(STONE, x0 - 0.02, x1 + 0.02, y - 0.05, y + 0.43, h, h + 0.12, "b"); s.box(STONE, x0, x1, y - 0.01, y + 0.39, 0, 0.16, "tb")
    rails(x0, x1, y + 0.19, h + 0.12, 1.0)


def rails(x0, x1, y, z, h, step=0.145):
    for q in (0.10, h - 0.16):
        s.box(IRON, x0, x1, y - 0.02, y + 0.02, z + q, z + q + 0.035, "lr")
    n = int((x1 - x0) / step)
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n; d = 0.012
        s.add(IRON, [(x - d, y - d, z), (x + d, y + d, z), (x + d, y + d, z + h - 0.06), (x, y, z + h), (x - d, y - d, z + h - 0.06)], [(0, 1, 2, 4), (4, 2, 3, -1)])
    with s.near(26):
        for i in range(1, n):
            x = x0 + (x1 - x0) * i / n
            s.box(IRON, x - 0.011, x + 0.011, y - 0.011, y + 0.011, z, z + h - 0.09, "tb")
            s.lathe(IRON, x, y, [(0.008, z + h - 0.12), (0.024, z + h - 0.06), (0.0, z + h + 0.03)], 4)


def pillar(x, y, h=2.35, ball=True):
    s.box(BRICK, x - 0.30, x + 0.30, y - 0.10, y + 0.50, 0, h, "tb"); s.box(STONE, x - 0.33, x + 0.33, y - 0.13, y + 0.53, 0, 0.2, "b"); s.box(STONE, x - 0.38, x + 0.38, y - 0.18, y + 0.58, h, h + 0.16, "")
    if ball:
        s.lathe(STONE, x, y + 0.2, [(0.14, h + 0.16), (0.10, h + 0.22), (0.20, h + 0.36), (0.21, h + 0.44), (0.15, h + 0.58), (0.0, h + 0.64)], 10)


for x in (11.75, 17.75, 26.55, 32.5):
    pillar(x, 0.0)
s.box(BRICK, 18.05, 26.25, 0.02, 0.36, 0, 1.55, "tb"); s.box(STONE, 18.03, 26.27, -0.05, 0.43, 1.55, 1.68, ""); s.box(STONE, 18.05, 26.25, 0.0, 0.38, 0, 0.18, "tb"); s.box(STONE, 18.75, 25.55, -0.03, 0.03, 0.85, 1.42, "")
lamp_("spot", (22.15, -0.9, 0.25), kelvin(3300), 120, 0.1, aim=(22.15, 0.1, 1.3), angle=140, blend=1.0, name="Name light")
for (x, y, w, turn) in ((12.05, 0.2, 2.45, 100), (17.45, 0.2, 2.45, 82), (26.85, 0.2, 2.45, 98), (32.2, 0.2, 2.45, 80)):   # the gates, standing open since the war
    with s.turn(x, y, 0.03, turn):
        rails(0.05, w, 0, 0.05, 1.75, 0.15)
        s.box(IRON, 0.0, 0.06, -0.03, 0.03, 0, 2.0, "b"); s.box(IRON, w - 0.02, w + 0.04, -0.03, 0.03, 0.03, 1.9, "b")
front_wall(0.45, 11.45); pillar(0.2, 0.0, 1.5, False)
totem(25.2, 1.35, 0, 1)
# the strip before the ward wing: hedge, grass, a path to nothing much
s.prism("Wet grass", [(0.3, 0.45), (10.8, 0.45), (10.8, 5.9), (0.3, 5.9)], 0.0, 0.06, "z")
s.flush("Hospital")
with AT(0, 0):
    S.hedge([(0.8, 1.3), (10.5, 1.3)], 1.05, 0.6)
    S.grass_tufts([(0.6, 5.7), (2.7, 5.7)], 0.5, 2, 0.06); S.grass_tufts([(8.4, 5.7), (10.6, 5.7)], 0.5, 3, 0.06)
    S.grass_tufts([(11.3, 5.5), (11.3, 14)], 0.9, 5)
with AT(22.4, 12.6, 0.15):
    S.tree("plane", 11.5, 3, 0.35)
with AT(22.4, 7.2, 0.15):
    S.lamp("old")
lamp_("point", (22.4, 7.2, 0.15 + 3.45), kelvin(2500), 1900, 0.12, name="Forecourt lamp")
with AT(19.9, 9.2, 0.15, 90 + 180):
    S.bench(1.8, True, None, 1)
with near(70):
    for x, y in ((21.2, 16.4), (22.9, 16.9), (24.2, 16.2)):
        with AT(x, y, 0.14):
            S.shrub(0.9, int(x * 10) % 4)
    with AT(18.7, 29.6, 0, 0): S.bin_cast("black")
    for x in (24.0, 26.9):
        with AT(x, 28.55): S.bollard("steel")
with AT(0, 0):
    pts = [(rng.gauss(22.4, 5), rng.gauss(12, 5)) for _ in range(90)]
    S.puddle_leaves([(x, y, 0.155 if 19.4 < x < 25.4 and 4.8 < y < 18.2 else 0.011) for x, y in pts if 11.5 < x < 32.5 and 1.5 < y < 20.3 and not (18.7 < x < 26.1 and 4.2 < y < 18.8 and not (19.4 < x < 25.4 and 4.8 < y < 18.2))], 4)
for x, y, z, yaw in ((11, 28.4, 3.4, 90), (11, 15.6, 3.4, 90)):   # wall lamps on the ward wing
    with s.turn(x, y, 0, yaw):
        F.porch(s, 0, z, 0, 0.35, 150)
for x, y, yaw in ((46.6, 45, 90), (0, 45, 270), (0, 12.4, 270), (0, 25.2, 270), (33.28, 52, 180)):     # and on the old walls along the side roads
    with s.turn(x, y, 0, yaw):
        F.porch(s, 0, 3.7, 0, 0.35, 190)
with s.turn(11, 38, 0, 0):
    F.porch(s, 2.6, 3.9, 0, 0.35, 130); F.porch(s, 7.0, 3.3, 0, 0.35, 130)


# ---------------------------------------------------------------- the ambulance: a van's nose, and a coachbuilt body behind it
def ambulance(x, y, yaw):
    with near(110):
        with AT(0, 0):
            thing("van", x, y, 0, yaw, (0.56, 0.58, 0.56))
    with s.turn(x, y, 0, yaw):
        hw, y0, y1, z0, z1 = 1.07, -0.78, 2.66, 0.46, 2.62
        wy, wr = 1.30, 0.50
        for g in (-1, 1):                                      # sides, cut away over the wheel
            o = [(y0, z0), (wy - wr, z0)] + [(wy - wr * math.cos(t), 0.36 + wr * math.sin(t)) for t in np.linspace(0.2, math.pi - 0.2, 9)] + [(wy + wr, z0), (y1, z0), (y1, z1 - 0.09), (y1 - 0.0, z1 - 0.09), (y0, z1 - 0.09)]
            o = [p for i, p in enumerate(o) if p != o[i - 1]]
            v = [(g * hw, a, c) for a, c in o]
            s.add(WHITE, v, [(i, j, k, -1) for i, j, k in F._tess(o)])
            s.add(IRON, v + [(g * (hw - 0.30), a, c) for a, c in o], [(i, i + 1, i + 1 + len(o), i + len(o)) for i in range(1, 10)])
            s.add(WHITE, [(g * hw, y0, z1 - 0.09), (g * hw, y1, z1 - 0.09), (g * (hw - 0.09), y1 - 0.05, z1), (g * (hw - 0.09), y0 + 0.05, z1)], [(0, 1, 2, 3)])
            s.box(IRON, *sorted((g * hw, g * (hw - 0.06))), y0, wy - wr, z0 - 0.05, z0, "")
            for a, c, z, zz, m in ((y0 + 0.01, y1 - 0.01, 1.22, 1.50, "Hospital green"), (y0 + 0.01, y1 - 0.01, 1.53, 1.57, "Hospital orange")):     # the band
                s.quad(m, *[(g * (hw + 0.004), a_, z_) for a_, z_ in ((a, z), (c, z), (c, zz), (a, zz))])
            for k in range(2):                                 # high windows, frosted, lit from inside
                a = 0.05 + k * 1.25
                oo = F._outline(a, a + 1.0, 1.78, 2.22)
                s.add(IRON, [(g * (hw + 0.006), p, q) for p, q in F._inset(oo, -0.035)], [(0, 1, 2, 3)])
                s.add(TUBE if k == 0 else "Hospital dial", [(g * (hw + 0.010), p, q) for p, q in oo], [(0, 1, 2, 3)]) if g > 0 else s.add("Hospital dial", [(g * (hw + 0.010), p, q) for p, q in oo], [(0, 1, 2, 3)])
            with s.near(45):
                for a in (y0 + 0.28, y0 + 1.02):               # the locker door's joint, handles, corner lamps
                    s.quad(IRON, *[(g * (hw + 0.005), a_, z_) for a_, z_ in ((a, 0.52), (a + 0.012, 0.52), (a + 0.012, 1.20), (a, 1.20))])
                s.box("Shop steel", *sorted((g * hw, g * (hw + 0.03))), y0 + 0.88, y0 + 0.98, 0.92, 0.96, "")
                for a in (y0 + 0.12, y1 - 0.14):
                    s.box("Hospital blue", *sorted((g * hw, g * (hw + 0.035))), a - 0.07, a + 0.07, 2.36, 2.46, "")
        s.quad(WHITE, (-hw + 0.09, y0 + 0.05, z1), (hw - 0.09, y0 + 0.05, z1), (hw - 0.09, y1 - 0.05, z1), (-hw + 0.09, y1 - 0.05, z1))
        for yy, d in ((y0, -1), (y1, 1)):
            p = [(-hw, z0 if d > 0 else 1.0), (hw, z0 if d > 0 else 1.0), (hw, z1 - 0.09), (hw - 0.09, z1), (-hw + 0.09, z1), (-hw, z1 - 0.09)]
            s.add(WHITE, [(a, yy + (0.0 if c < z1 else -d * 0.05), c) for a, c in p], [(0, 1, 2, 5), (5, 2, 3, 4)])
        for g in (-1, 1):                                      # the back doors
            a, c = sorted((g * 0.02, g * 0.92))
            oo = F._outline(a, c, 0.62, 2.40)
            s.add(IRON, [(p, y1 + 0.004, q) for p, q in F._inset(oo, -0.012)], [(0, 1, 2, 3)]); s.add(WHITE, [(p, y1 + 0.012, q) for p, q in oo], [(0, 1, 2, 3)])
            oo = F._outline(a + 0.14, c - 0.14, 1.62, 2.18)
            s.add(IRON, [(p, y1 + 0.016, q) for p, q in F._inset(oo, -0.03)], [(0, 1, 2, 3)]); s.add(TUBE, [(p, y1 + 0.020, q) for p, q in oo], [(0, 1, 2, 3)])
            s.quad("Hospital green", (a, y1 + 0.016, 1.22), (c, y1 + 0.016, 1.22), (c, y1 + 0.016, 1.50), (a, y1 + 0.016, 1.50))
            s.box("Shop steel", g * 0.10 - 0.02, g * 0.10 + 0.02, y1 + 0.012, y1 + 0.05, 0.95, 1.15, "")
            s.box("Red lens", g * 0.99 - 0.06, g * 0.99 + 0.06, y1, y1 + 0.025, 0.72, 1.05, "")
            s.box("Hospital blue", g * 0.80 - 0.10, g * 0.80 + 0.10, y1, y1 + 0.035, 2.45, 2.54, "")
        s.box("Shop steel", -0.98, 0.98, y1 - 0.02, y1 + 0.20, 0.40, 0.48, "")
        s.prism(WHITE, [(y0 - 0.55, 2.04), (y0, 2.04), (y0 + 0.05, z1), (y0 - 0.12, z1 - 0.06)], -0.86, 0.86, "x", ends=2)    # the Luton over the cab
        for g in (-1, 1):
            s.block("Hospital blue", *sorted((g * 0.30, g * 0.78)), y0 - 0.52, y0 - 0.30, 2.14, 2.27, 0.02, "")
        s.box("Shop steel", -0.80, 0.80, y0 - 0.54, y0 - 0.28, 2.10, 2.14, "")
    a = math.radians(yaw)
    with shops.bags("Ambulance words", fine=60) as (bag, fine_):
        for g, turn in ((1, 90), (-1, 270)):
            px, py = x + math.cos(a) * g * 1.075 - math.sin(a) * 0.98, y + math.sin(a) * g * 1.075 + math.cos(a) * 0.98
            with bag.at(X0 + px, Y0 + py, G, yaw + turn):
                shops.channel(bag, "AMBULANCE", 0, -0.012, 1.25, 0.22, "chip:ivory", "steel", 0.008, fit=2.6)
        px, py = x - math.sin(a) * 2.69, y + math.cos(a) * 2.69
        with bag.at(X0 + px, Y0 + py, G, yaw + 180):
            shops.channel(bag, "AMBULANCE", 0, -0.004, 1.29, 0.15, "chip:ivory", "steel", 0.006, fit=1.6)


ambulance(28.9, 25.9, -90)
s.flush("Hospital")
with near(95):
    with AT(0, 0):
        thing("hatch", 12.35, 20.2, 0, 180.6); thing("sedan", 12.4, 25.8, 0, 179.2)
for y in (20.2, 25.8):
    with AT(12.4, y): box(0, 0, 0.45, 1.3, 3.2, 0.35, S.M("rubber"), 0, "Car core"); box(0, 0.2, 0.85, 1.05, 1.5, 0.35, S.M("rubber"), 0, "Car core")

# ---------------------------------------------------------------- the garden court, on Upper Road
gx0, gx1, gy0, gy1 = 12.3, 35.7, 53.4, 66.4
for x0, x1 in ((gx0, 20.6), (22.6, gx1)):
    for y0, y1 in ((gy0, 58.9), (60.9, gy1)):
        poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        q = 0 if x0 < 15 else 1                                 # a bite out of each lawn for the round bed
        c = Vector((21.6, 59.9)); r = 2.6
        near_ = [(20.6 if x0 < 15 else 22.6), (58.9 if y0 < 55 else 60.9)]
        a0 = {(0, 0): (247, 202), (1, 0): (338, 293), (1, 1): (67, 22), (0, 1): (158, 113)}[(q, int(y0 > 55))]
        bite = arc(c.x, c.y, r, *a0, 5)
        out = []
        for p in poly:
            if abs(p[0] - near_[0]) < 0.01 and abs(p[1] - near_[1]) < 0.01:
                out += bite
            else:
                out.append(p)
        lay(s, "Wet grass", out, 0.055)
        s.sweep("Granite kerb", out, [(0.06, 0.0), (0.06, 0.05), (-0.04, 0.06)], closed=True)
s.lathe("Granite kerb", 21.6, 59.9, [(1.35, 0.0), (1.35, 0.26), (1.15, 0.28), (1.15, 0.2)], 20)
s.lathe("Street earth", 21.6, 59.9, [(1.16, 0.22), (0.0, 0.30)], 16)
wall_y = 66.75
for x0, x1 in ((12.4, 20.3), (22.9, 35.6)):
    s.box(BRICK, x0, x1, wall_y, wall_y + 0.36, 0, 0.75, "tb"); s.box(STONE, x0, x1, wall_y - 0.06, wall_y + 0.42, 0.75, 0.87, "b")
    rails(x0, x1, wall_y + 0.18, 0.87, 1.05)
for x in (20.3, 22.9):
    pillar(x, wall_y - 0.02, 2.2)
with s.turn(20.6, wall_y + 0.2, 0.03, -96):
    rails(0.05, 1.05, 0, 0.05, 1.6, 0.15)
s.flush("Hospital")
with AT(21.6, 59.9, 0.24):
    S.shrub(1.5, 1)
with near(80):
    for k in range(7):
        a = k * 0.9
        with AT(21.6 + 0.8 * math.cos(a), 59.9 + 0.8 * math.sin(a), 0.22): S.shrub(0.55, k % 4)
for x, y, yaw in ((17.6, 58.35, 0), (26.4, 61.4, 180), (26.4, 58.35, 0)):
    with AT(x, y, 0.06, yaw + 180): S.bench(1.8, True, None, int(x))
with AT(15.2, 63.4, 0.05): S.tree("lime", 8.5, 2, 0.4)
with AT(31.6, 56.6, 0.05): S.tree("bare", 9.0, 5)
with AT(24.4, 57.4, 0.05): S.lamp("old")
lamp_("point", (24.4, 57.4, 3.5), kelvin(2500), 1900, 0.12, name="Garden lamp")
with AT(17.4, 64.6, 0.05): S.lamp("old")
lamp_("point", (17.4, 64.6, 3.5), kelvin(2500), 1700, 0.12, name="Garden lamp")
with AT(0, 0):
    S.hedge([(12.9, 66.1), (19.8, 66.1)], 1.0, 0.55); S.hedge([(23.4, 66.1), (35.2, 66.1)], 1.0, 0.55)
    S.puddle_leaves([(x, y, 0.062 if abs(x - 21.6) > 1.1 and abs(y - 59.9) > 1.1 and (x - 21.6) ** 2 + (y - 59.9) ** 2 > 7.5 else 0.008) for x, y in ((rng.uniform(12.8, 35), rng.uniform(53.8, 65.6)) for _ in range(80)) if (x - 21.6) ** 2 + (y - 59.9) ** 2 > 2.2], 9)
with s.turn(21.6 + 1.7, 52, 0, 180):
    F.porch(s, 0, 3.0, 0, 0.35, 120)

# ---------------------------------------------------------------- the pavements round it
P0 = lambda x, y, yaw: at(X0 + x, Y0 + y, G, yaw)
for y in (9.0, 24.0, 47.0):
    with P0(-2.6, y, 270): S.tree_grate(1.2); S.tree("lime" if y != 24.0 else "plane", 8.0, int(y), 0.45, wall=2.4)
with near(70):
    with P0(6.0, -2.9, 0): S.bin_cast("black")
    with P0(37.6, -2.9, 0): S.hydrant("red")
    with P0(41.5, -2.8, 0): S.bike_rack(2, 3)
    with P0(-2.9, 34.0, 270): S.cabinet(1.25, "green")
    with P0(5.0, 68.4, 180): S.dumpster("green")
    with P0(8.0, 68.0, 180): S.sacks(4, 7)
    with P0(47.4, 60.0, 90): S.crates(3, 2)
    with P0(47.3, 30.5, 90): S.sacks(3, 5)
sound("hospital tubes", (X0 + 25.5, Y0 + 24, 3.5), "loop_neon", 0.35)
sound("boiler house", (X0 + 6, Y0 + 66, 1.5), "loop_generator", 0.6)
sound("ward wing gutter", (X0 - 0.4, Y0 + 20, 1), "loop_downpipe", 0.5)

# ---------------------------------------------------------------- looking
E_ = lambda x, y, z: (X0 + x, Y0 + y, G + z)
shot("gate", E_(13.5, -8.5, 1.45), E_(23, 20, 6.0), 20)
shot("canopy", E_(17.6, 12.5, 1.6), E_(27, 28, 2.8), 22)
shot("doors", E_(24.6, 23.0, 1.6), E_(24.8, 33, 1.5), 24)
shot("ambulance", E_(22.6, 21.6, 1.5), E_(28.9, 25.9, 1.4), 28)
shot("court", E_(30.5, 5.0, 1.6), E_(16, 34, 8.5), 20)
shot("park", E_(66, -13.5, 1.5), E_(30, 10, 11), 26)
shot("ferry", E_(-9, -8, 1.5), E_(4, 24, 8), 20)
shot("mill", E_(53.5, 66, 1.5), E_(42, 30, 8), 20)
shot("upper", E_(24, 76.5, 1.6), E_(20, 50, 9), 20)
shot("garden", E_(21.6, 65.4, 1.6), E_(18.5, 52, 5.5), 20)
shot("boiler", E_(-7, 74, 1.5), E_(6, 58, 13), 20, res=(4, 5))
shot("hill", (-60, 345, 42), E_(23, 45, 12), 50)
shot("above", E_(10, -42, 52), E_(23, 32, 4), 32)
shot("above2", E_(66, 100, 50), E_(22, 45, 5), 32)
shot("clock", E_(22, -30, 12), E_(22, 38, 20), 70, res=(4, 5))
thin_trees(); fade(drain=60, plate=45, grate=45)
import _lamps; _lamps.night()
done({"Body paint (0.56, 0.58, 0.56)": "Hospital white", "Hospital floor": "Hospital floor", "Street cold tube": "Hospital tube", "Lantern mantle": "Hospital dial", "Curtain lit": "Hospital dial", "Stucco red": "Brick soot", "Brick red": "Brick soot", "Paint colour": "Hospital green"})
