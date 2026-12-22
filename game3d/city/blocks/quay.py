"""The quay across the road from the Marlow, x -62..62: number 31 with the bakery under it, the harbour railing, the slip, and the boats of a working harbour
on both sides. The house and the furniture between x -13 and 22 stand exactly where the story's own scene (rooms/quay.py) has them.

  AROUND=1 SAVE=0 SHOT=doors,road,... RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/quay.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa: E402,F403
from _quay_kit import *  # noqa: E402,F403
import _quay_kit as W  # noqa: E402

RAIL, EDGE = -27.05, -27.75
FRONT, HX0, HX1, BACK = -27.0, -13.0, -7.0, -36.5       # the house
SLIP = (15.0, 22.2)

b = block("quay")
W.start("quay")
seen_water()
for o in bpy.data.objects:                               # setts, as in the story, not city paving
    if o.name.startswith("Ground Paving"):
        o.data.materials[0] = bpy.data.materials["Street setts"]


# ================================================================ quay wall, its iron, the coping
def edge(x0, x1, y=EDGE, yaw=0.0, **k):
    with Q.turn(x0, y - 0.02, 0, yaw):
        quay_wall(abs(x1 - x0), seed=int(x0 * 7), **k)


edge(-62, -19.6); edge(HX1, SLIP[0]); edge(SLIP[0], SLIP[1], coping=False, top=-0.02); edge(SLIP[1], 62)
with Q.turn(HX1 + 0.02, EDGE - 8.85, 0, 90):             # the house stands on a stone foot of its own, out into the water
    quay_wall(8.8, seed=3, coping=False)
with Q.turn(-19.6, EDGE, 0, -90):
    quay_wall(8.8, seed=4, coping=False)
box(STONE, SLIP[0] - 0.05, SLIP[1] + 0.05, -27.84, -27.30, -0.1, G + 0.012, c=0.02)
with Q.turn(0, EDGE - 0.02, 0):
    for x in (-59.6, -39.6, -4.9, 13.7, 32.4, 53.4):
        W.ladder(x)
    for x in (-56, -46, -34.6, -2.6, 0.8, 5.2, 10.4, 36, 42, 55.5, 60):
        W.wall_ring(x)
    for x in (-60.6, -35.8, -33.2, 31.4, 45.9, 57.2, 60.8):
        W.fender_pile(x, top=G - 0.05)
    for x in (55.8, 58.6):
        W.tyre(x, -0.13, -0.75, 0.34)
MOOR = ((-4.4, -27.42), (2.35, -27.42), (12.9, -27.42), (-57.6, -27.42), (-51.0, -27.42), (-42.2, -27.42), (33.6, -27.42), (39.2, -27.42), (45.1, -27.42), (54.6, -27.42), (60.2, -27.42))
for x, y in MOOR:
    W.mooring(x, y)

# ================================================================ harbour railing, with its rings, where the picture house looks at it
@W.upto(110)
def ring_railing(x0, x1, y, n):
    step = (x1 - x0) / n
    post = [(0.084, 0.0), (0.080, 0.035), (0.056, 0.05), (0.056, 0.13), (0.033, 0.20), (0.028, 0.590), (0.040, 0.605), (0.040, 0.645), (0.028, 0.66), (0.026, 1.030), (0.040, 1.060), (0.040, 1.108), (0.022, 1.130), (0.040, 1.150), (0.046, 1.178), (0.040, 1.205), (0.0001, 1.235)]
    bend = [0.006 * math.sin(k * 2.7) for k in range(n + 1)]
    for i in range(n + 1):
        x = x0 + i * step
        add(IRON, turned(post, (x, y, G), 12))
        with Q.near(25):
            add(IRON, *[turned([(0.0085, 0.036), (0.0085, 0.045), (0.0001, 0.047)], (x + 0.066 * math.cos(a * 1.571 + 0.785), y + 0.066 * math.sin(a * 1.571 + 0.785), G), 5) for a in range(4)])
    for z, r in ((1.085, 0.026), (0.625, 0.017), (0.17, 0.017)):
        add(IRON, rod([(x0 + i * step, y + (bend[i] if i % 3 == 1 else 0), G + z) for i in range(n + 1)], r, 7))
    with Q.near(70):                                     # rings like links of a cable; two have been knocked out
        c = 0
        for i in range(n):
            for k in range(4):
                c += 1
                if c not in (17, 31):
                    add(IRON, W.ring((x0 + i * step + step * (k + 0.5) / 4, y, G + 0.853), 0.207, 0.0095, "y", 18, 4))
            add(IRON, *[rod([(x0 + i * step + step * k / 4, y, G + 0.185), (x0 + i * step + step * k / 4, y, G + 0.612)], 0.008, 4) for k in range(1, 4)])


ring_railing(-6.90, 14.10, RAIL, 10)
with near(100):
    S.railing([(31.6, RAIL), (45.6, RAIL)], "quay")

# ================================================================ kerb bollards and chain, bench, bin, lifebuoy, noticeboard, traps: each where the story has it
@W.upto(110)
def bollard(x, y):
    p = [(0.118, 0.0), (0.115, 0.04), (0.095, 0.05), (0.095, 0.19), (0.088, 0.22), (0.068, 0.24), (0.056, 0.70), (0.058, 0.77), (0.066, 0.785), (0.062, 0.805), (0.048, 0.82), (0.060, 0.835), (0.070, 0.865), (0.062, 0.90), (0.035, 0.925), (0.0001, 0.93)]
    add(IRON, turned(p, (x, y, G), 14))
    with Q.near(30):
        add(IRON, *[bar((x + 0.060 * math.cos(a), y + 0.060 * math.sin(a), G + 0.68), (x + 0.071 * math.cos(a), y + 0.071 * math.sin(a), G + 0.26), 0.012, 0.012) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)])


B = [(-5.35, -23.99), (-1.55, -23.99), (1.75, -23.99), (8.7, -23.99), (12.0, -23.99)]
for p in B:
    bollard(*p)
for p, q in ((B[0], B[1]), (B[3], B[4])):
    with Q.near(30):
        add(IRON, *W.chain((p[0] + 0.065, p[1], G + 0.79), (q[0] - 0.065, q[1], G + 0.79), 0.30))


@W.upto(100)
def bench(x, y):
    P = lambda a, b_, c: (x + a, y + b_, G + c)
    for q in (-0.78, 0.0, 0.78):
        add(IRON, rod([P(q, 0.235, 0.0), P(q, 0.225, 0.10), P(q, 0.17, 0.22), P(q, 0.19, 0.33), P(q, 0.235, 0.415)], 0.017, 6),
            rod([P(q, -0.30, 0.0), P(q, -0.265, 0.12), P(q, -0.19, 0.25), P(q, -0.175, 0.40), P(q, -0.225, 0.62), P(q, -0.295, 0.86), P(q, -0.33, 0.905), P(q, -0.30, 0.93), P(q, -0.275, 0.905)], 0.017, 6),
            bar(P(q, -0.18, 0.40), P(q, 0.24, 0.41), 0.030, 0.022), rod([P(q, 0.17, 0.22), P(q, 0.05, 0.27), P(q, -0.06, 0.22), P(q, -0.19, 0.25)], 0.011, 5), turned([(0.036, 0.0), (0.036, 0.012), (0.018, 0.02)], P(q, 0.235, 0), 8), turned([(0.036, 0.0), (0.036, 0.012), (0.018, 0.02)], P(q, -0.30, 0), 8))
        if q:
            add(IRON, rod([P(q, -0.225, 0.62), P(q, -0.10, 0.655), P(q, 0.10, 0.64), P(q, 0.245, 0.615), P(q, 0.275, 0.575), P(q, 0.245, 0.545), P(q, 0.215, 0.565)], 0.0155, 6), rod([P(q, 0.235, 0.41), P(q, 0.21, 0.50), P(q, 0.225, 0.615)], 0.012, 5))
    for k in range(5):
        c = 0.215 - k * 0.092; box(SLAT, x - 0.89, x + 0.89, y + c - 0.039, y + c + 0.039, G + 0.426 - 0.004 * k, G + 0.456 - 0.004 * k, c=0.007)
    for k in range(4):
        z, c = 0.577 + k * 0.095, -0.193 - k * 0.028
        add(SLAT, bar(P(-0.89, c, z), P(0.89, c, z), 0.024, 0.074, (0, -0.28, 1)))


bench(-3.45, -26.42)
with near(80), at(6.05, -24.15, G, 20):
    S.bin_cast("black")
W.lifebuoy(3.35, -26.80)

Q.reach = 110
NX, NY = 0.35, -26.52                                     # the town noticeboard
for s in (-1, 1):
    box("paint:green", NX + s * 0.86 - 0.05, NX + s * 0.86 + 0.05, NY - 0.05, NY + 0.05, G, G + 2.28, c=0.012)
    box(IRON, NX + s * 0.86 - 0.08, NX + s * 0.86 + 0.08, NY - 0.08, NY + 0.08, G, G + 0.10, c=0.012)
    add("paint:green", turned([(0.05, 0.0), (0.05, 0.02), (0.022, 0.035), (0.038, 0.065), (0.03, 0.095), (0.0001, 0.105)], (NX + s * 0.86, NY, G + 2.28), 12))
    box("paint:green", NX + s * 0.775 - 0.0425, NX + s * 0.775 + 0.0425, NY + 0.012, NY + 0.082, G + 0.88, G + 2.10, c=0.010)
    z = G + (0.88 if s < 0 else 2.015); box("paint:green", NX - 0.733, NX + 0.733, NY + 0.012, NY + 0.080, z, z + 0.085, c=0.010)
    add(LEAD, bar((NX - 0.99, NY + s * 0.105, G + 2.226), (NX + 0.99, NY + s * 0.105, G + 2.226), 0.25, 0.022, (0, s * 0.42, 1)))
box("paint:green", NX - 0.81, NX + 0.81, NY - 0.035, NY + 0.015, G + 0.88, G + 2.10, c=0.006)
pic("board", ((NX + 0.732, NY + 0.0165, G + 0.963), (NX - 0.732, NY + 0.0165, G + 0.963), (NX - 0.732, NY + 0.0165, G + 2.017), (NX + 0.732, NY + 0.0165, G + 2.017)))
add(PANE, quad((NX + 0.733, NY + 0.064, G + 0.963), (NX - 0.733, NY + 0.064, G + 0.963), (NX - 0.733, NY + 0.064, G + 2.017), (NX + 0.733, NY + 0.064, G + 2.017)))
box(LEAD, NX - 1.0, NX + 1.0, NY - 0.0225, NY + 0.0225, G + 2.262, G + 2.29, c=0.008)
with Q.near(30):
    for z in (1.18, 1.76):
        box("cell:c_brass", NX - 0.815, NX - 0.785, NY + 0.080, NY + 0.090, G + z, G + z + 0.09, c=0.002)
add("Deck lamp", rod([(NX - 0.55, NY + 0.165, G + 2.115), (NX + 0.55, NY + 0.165, G + 2.115)], 0.010, 6)); add(IRON, *[rod([(NX + q, NY + 0.165, G + 2.115), (NX + q, NY + 0.165, G + 2.165)], 0.014, 5) for q in (-0.56, 0.56)])
light("area", (NX, NY + 0.62, G + 2.06), 2900, 34, "night", 1.2, aim=(NX, NY, G + 1.35), size_y=0.1).visible_camera = False

Q.reach = 0
W.traps(12.55, -26.30, G, 3, 4)
with Q.near(45):
    W.float_(12.0, -25.92, G + 0.08, 1.45); W.float_(12.25, -25.80, G + 0.08, -1.3, True); W.float_(12.62, -26.35, G + 1.13, 1.5); W.coil(11.55, -26.42, G, 0.24, 11)
with at(-9.40, -24.02, G, 7):                             # one lantern more than the plan has: the story's own, by the bakery
    S.lamp("old", 0)
lamp_light("old", -9.40, -24.02, G, 0)
meta["lamps"].append(dict(at=[-9.40, -24.02, G], yaw=0.0, kind="old"))

# ================================================================ number 31 and the bakery
TOP_ = 10.0
SHOP_, DOOR_ = "Shop gloss", "Yellow gloss"
for n_, c_ in ((SHOP_, (0.014, 0.036, 0.029)), (DOOR_, (0.47, 0.30, 0.022))):         # the story's own two paints
    mat(n_, "../art/quay_paint", 0.5, c_, (0.14, 0.42), normal=0.8, coat=0.5, dirt=0.55, wear=0.5, low=0.4, stain=0.25, stain_scale=2.0)
H_ = Wall(HX1, FRONT, "+y")                               # s runs west from the corner by the water
DOOR, SHOP = (0.47, 1.43), (1.98, 5.74)
UP = [(1.02, 2.08), (3.92, 4.98)]
HOLES = [(*DOOR, G, 3.02), (*SHOP, G, 3.02)] + [(p, q, 4.20, 5.98) for p, q in UP] + [(p, q, 7.22, 8.74) for p, q in UP]
H_.face(BRICK, 0, 6.0, G - 0.4, TOP_ + 0.35, HOLES, 0.20)
for p, q in UP:
    H_.sash(p, q, 4.20, 5.98, None, 0.20, 1)
H_.sash(*UP[1], 7.22, 8.74, None, 0.20, 1)
H_.block(DRESSED, 0, 6.0, -0.02, 0.06, 3.86, 4.00, 0.015); H_.block(DRESSED, 0, 6.0, -0.02, 0.045, 6.84, 6.95, 0.012)
H_.crown(DRESSED, 0, 6.0, 9.34, 0.34)
H_.block(DRESSED, -0.05, 6.05, -0.38, 0.07, TOP_ + 0.35, TOP_ + 0.44, 0.015)
for k, z in enumerate(np.arange(0.62, 9.0, 0.62)):        # quoins at the harbour corner
    e = 0.34 if k % 2 else 0.22
    H_.block(DRESSED, -0.022, e, -0.56 + e, 0.022, z - 0.30 + G, z + G - 0.012, 0.010)
S_ = Wall(HX1, BACK, "+x")                                # the side toward the water
SH = [(6.2, 7.0, 4.35, 5.85), (2.4, 3.3, 4.35, 5.85), (6.2, 7.0, 7.25, 8.65), (2.4, 3.3, 7.25, 8.65), (4.6, 5.2, 1.5, 2.35)]
S_.face(BRICK, 0, 9.5, -0.35, TOP_ + 0.35, SH, 0.18)
for k, (p, q, c, d) in enumerate(SH):
    S_.sash(p, q, c, d, 1.0 if k == 0 else None, 0.18, 1, plain=k == 4)
S_.block(DRESSED, 0, 9.5, -0.3, 0.07, TOP_ + 0.35, TOP_ + 0.44, 0.015); S_.block(DRESSED, 0, 9.06, -0.02, 0.045, 3.86, 4.00, 0.012)
W_ = Wall(HX0, FRONT, "-x"); W_.face(BRICK, 0, 9.5, -0.35, TOP_ + 0.35); W_.block(DRESSED, 0, 9.5, -0.3, 0.07, TOP_ + 0.35, TOP_ + 0.44, 0.015)
R_ = Wall(HX0, BACK, "-y"); RH = [(1.2, 2.1, 4.35, 5.85), (3.8, 4.7, 4.35, 5.85), (1.2, 2.1, 7.25, 8.65), (3.8, 4.7, 7.25, 8.65)]
R_.face(BRICK, 0, 6.0, -0.35, TOP_ + 0.35, RH, 0.18); R_.block(DRESSED, 0, 6.0, -0.3, 0.07, TOP_ + 0.35, TOP_ + 0.44, 0.015)
for k, (p, q, c, d) in enumerate(RH):
    R_.sash(p, q, c, d, None, 0.18, 1)
add(LEAD, quad((HX0, FRONT, TOP_ - 0.1), (HX0, BACK, TOP_ - 0.1), (HX1, BACK, TOP_ - 0.1), (HX1, FRONT, TOP_ - 0.1)))
box(STONE, HX0, HX1, BACK, FRONT, -0.5, -0.3, c=0)
add(IRON, rod([(HX1 + 0.09, FRONT - 0.62, TOP_ - 0.1), (HX1 + 0.09, FRONT - 0.62, 0.62), (HX1 + 0.12, FRONT - 0.62, 0.50), (HX1 + 0.24, FRONT - 0.62, 0.42)], 0.048, 8), *[turned([(0.062, 0), (0.062, 0.05)], (HX1 + 0.09, FRONT - 0.62, z), 10) for z in np.arange(1.0, 9.8, 1.75)])
with Q.near(60):
    add(RUST, rod([(HX1 + 0.035, FRONT - 1.4, 0.5), (HX1 + 0.035, FRONT - 1.4, 3.6), (HX1 + 0.035, FRONT - 2.3, 3.62), (HX1 + 0.035, FRONT - 2.3, 4.6)], 0.016, 5))
    add(DARK, rod([(HX1 + 0.02, FRONT - 0.95, 2.0), (HX1 + 0.02, FRONT - 0.95, 6.75), (HX1 + 0.06, FRONT - 0.05, 6.78), (HX1 + 0.05, FRONT + 0.06, 6.78), (-8.1, FRONT + 0.06, 6.79)], 0.008, 4))
for x, y in ((-12.6, -28.3), (-7.55, -31.0)):
    box(BRICK, x - 0.36, x + 0.36, y - 0.55, y + 0.55, TOP_ - 0.2, TOP_ + 1.75, c=0); box(DRESSED, x - 0.42, x + 0.42, y - 0.61, y + 0.61, TOP_ + 1.75, TOP_ + 1.87, c=0.02)
    add(RUST, *[turned([(0.11, 0.0), (0.10, 0.34), (0.12, 0.36), (0.09, 0.37), (0.0001, 0.30)], (x, y + q, TOP_ + 1.87), 10) for q in (-0.3, 0.0, 0.3)])

# ---- the yellow door
DX, DY = HX1 - 0.95, FRONT - 0.20
STEP = G + 0.17
box(STONE, DX - 0.66, DX + 0.66, FRONT - 0.22, FRONT + 0.44, G - 0.02, STEP, c=0.022); box(STONE, DX - 0.50, DX + 0.50, DY - 0.08, FRONT - 0.005, STEP - 0.05, STEP + 0.035, c=0.012)
LZ, LH, LW = STEP + 0.04, 2.02, 0.86
for x0, x1 in ((DX - LW / 2, DX - LW / 2 + 0.115), (DX + LW / 2 - 0.115, DX + LW / 2)):
    box(DOOR_, x0, x1, DY - 0.046, DY, LZ, LZ + LH, c=0.003)
box(DOOR_, DX - 0.05, DX + 0.05, DY - 0.046, DY - 0.0005, LZ + 0.2, LZ + LH - 0.1, c=0.003)
for z0, z1 in ((0.0, 0.23), (0.80, 1.00), (LH - 0.115, LH)):
    box(DOOR_, DX - LW / 2 + 0.11, DX + LW / 2 - 0.11, DY - 0.046, DY - 0.0003, LZ + z0, LZ + z1, c=0.003)
box(DOOR_, DX - LW / 2 + 0.1, DX + LW / 2 - 0.1, DY - 0.036, DY - 0.022, LZ + 0.1, LZ + LH - 0.05, c=0)
for s in (-1, 1):
    cx = DX + s * 0.1825
    for z0, z1 in ((0.23, 0.80), (1.00, LH - 0.115)):
        w = 0.265
        box(DOOR_, cx - w / 2 + 0.045, cx + w / 2 - 0.045, DY - 0.03, DY - 0.008, LZ + z0 + 0.045, LZ + z1 - 0.045, c=0.011)
        with Q.near(40):
            for p, q, c, d in ((-w / 2, -w / 2 + 0.020, z0, z1), (w / 2 - 0.020, w / 2, z0, z1), (-w / 2, w / 2, z0, z0 + 0.020), (-w / 2, w / 2, z1 - 0.020, z1)):
                box(DOOR_, cx + p, cx + q, DY - 0.03, DY - 0.004, LZ + c, LZ + d, c=0.007)
    box(WHITE_, DX + s * (LW / 2 + 0.004), DX + s * 0.482, DY - 0.06, FRONT - 0.01, STEP, 3.0, c=0.005)
    cx = DX + s * 0.585                                   # pilasters
    box(WHITE_, cx - 0.085, cx + 0.085, FRONT - 0.03, FRONT + 0.060, G + 0.02, 3.02, c=0.008); box(WHITE_, cx - 0.10, cx + 0.10, FRONT - 0.03, FRONT + 0.080, G + 0.01, G + 0.34, c=0.010); box(WHITE_, cx - 0.095, cx + 0.095, FRONT - 0.03, FRONT + 0.080, 2.80, 2.86, c=0.010)
    with Q.near(50):
        for q in (-0.042, 0.0, 0.042):
            box(WHITE_, cx + q - 0.012, cx + q + 0.012, FRONT + 0.05, FRONT + 0.069, G + 0.44, 2.70, c=0.006)
    for k in range(4):
        box(WHITE_, cx - 0.06, cx + 0.06, FRONT, FRONT + 0.10 + 0.045 * k, 3.02 + 0.045 * k, 3.02 + 0.045 * (k + 1), c=0.012)
HEAD = LZ + LH
box(WHITE_, DX - 0.48, DX + 0.48, DY - 0.06, DY + 0.035, HEAD + 0.004, HEAD + 0.085, c=0.008); box(WHITE_, DX - 0.48, DX + 0.48, DY - 0.06, FRONT - 0.01, 2.965, 3.02, c=0.005); box(WHITE_, DX - 0.68, DX + 0.68, FRONT - 0.02, FRONT + 0.045, 3.02, 3.21, c=0.006)
for k, (o, z0, z1) in enumerate(((0.22, 3.20, 3.235), (0.27, 3.235, 3.275), (0.31, 3.275, 3.32))):
    box(WHITE_, DX - 0.70 - 0.03 * k, DX + 0.70 + 0.03 * k, FRONT - 0.02, FRONT + o, z0, z1, c=0.009)
box(LEAD, DX - 0.775, DX + 0.775, FRONT - 0.02, FRONT + 0.325, 3.32, 3.332, c=0.004)
F0, F1 = HEAD + 0.085, 2.965                              # fanlight: a lit hall behind it
add(PANE, quad((DX + 0.44, DY - 0.016, F0), (DX - 0.44, DY - 0.016, F0), (DX - 0.44, DY - 0.016, F1), (DX + 0.44, DY - 0.016, F1)))
with Q.near(60):
    for a in (-0.92, -0.46, 0.0, 0.46, 0.92):
        k = min((F1 - F0) / max(math.cos(a), 1e-3), 0.44 / max(abs(math.sin(a)), 1e-3))
        add(WHITE_, bar((DX + 0.075 * math.sin(a), DY - 0.008, F0 + 0.075 * math.cos(a)), (DX + k * math.sin(a), DY - 0.008, F0 + k * math.cos(a)), 0.013, 0.020, (0, 1, 0)))
    add(WHITE_, rod([(DX + 0.085 * math.sin(a), DY - 0.008, F0 + 0.085 * math.cos(a)) for a in np.linspace(-1.571, 1.571, 9)], 0.009, 5), rod([(DX + 0.24 * math.sin(a), DY - 0.008, F0 + 0.24 * math.cos(a)) for a in np.linspace(-1.571, 1.571, 13)], 0.006, 5))
hx0, hx1, hy, PLAIN = DX - 0.62, DX + 0.62, FRONT - 3.4, "Paint cream"
add(PLAIN, quad((hx1, hy, 0.2), (hx0, hy, 0.2), (hx0, hy, 3.12), (hx1, hy, 3.12)), quad((hx0, hy, 0.2), (hx0, DY - 0.07, 0.2), (hx0, DY - 0.07, 3.12), (hx0, hy, 3.12)), quad((hx1, DY - 0.07, 0.2), (hx1, hy, 0.2), (hx1, hy, 3.12), (hx1, DY - 0.07, 3.12)), quad((hx0, hy, 3.12), (hx0, DY - 0.07, 3.12), (hx1, DY - 0.07, 3.12), (hx1, hy, 3.12)))
add(IRON, rod([(DX, FRONT - 1.5, 3.12), (DX, FRONT - 1.5, 2.86)], 0.006, 4)); add("Deck lamp", turned([(0.0001, -0.055), (0.03, -0.045), (0.042, -0.015), (0.034, 0.02), (0.014, 0.06)], (DX, FRONT - 1.5, 2.80), 10)); add(WHITE_, turned([(0.17, -0.02), (0.165, -0.015), (0.06, 0.075), (0.02, 0.085)], (DX, FRONT - 1.5, 2.83), 16))
light("point", (DX, FRONT - 1.35, 2.70), 2450, 16, "night", 0.05)
light("area", (DX, FRONT - 0.13, 2.76), 2450, 1.5, "night", 0.8, aim=(DX, FRONT + 1.6, G), size_y=0.3).visible_camera = False
BR = "cell:c_brass"
with Q.near(35):
    box(BR, DX - 0.135, DX + 0.135, DY - 0.002, DY + 0.006, LZ + 0.865, LZ + 0.935, c=0.002); box(BR, DX - 0.115, DX + 0.115, DY + 0.004, DY + 0.011, LZ + 0.878, LZ + 0.922, c=0.003)
    KX = DX + LW / 2 - 0.060
    add(BR, turned([(0.028, 0.0), (0.026, 0.004), (0.0105, 0.006), (0.0105, 0.018), (0.020, 0.027), (0.030, 0.040), (0.029, 0.050), (0.020, 0.060), (0.0001, 0.062)], (KX, DY, LZ + 0.90), 14, RX(-math.pi / 2)), turned([(0.018, 0.0), (0.0165, 0.006), (0.013, 0.0095), (0.0001, 0.010)], (KX, DY, LZ + 1.36), 12, RX(-math.pi / 2)), turned([(0.0125, 0.0), (0.010, 0.0035), (0.0001, 0.004)], (KX, DY, LZ + 0.76), 10, RX(-math.pi / 2)))
    BX_, BZ = DX + 0.585, 1.46                            # the bell and its card
    box(BR, BX_ - 0.030, BX_ + 0.030, FRONT + 0.060, FRONT + 0.066, BZ - 0.055, BZ + 0.055, c=0.003); add(BR, turned([(0.020, 0.0), (0.020, 0.005), (0.0150, 0.007), (0.0115, 0.008), (0.008, 0.0105), (0.0001, 0.011)], (BX_, FRONT + 0.066, BZ - 0.012), 12, RX(-math.pi / 2)))
    box(BR, BX_ - 0.047, BX_ + 0.047, FRONT + 0.060, FRONT + 0.065, BZ + 0.068, BZ + 0.108, c=0.002)
    pic("vale", ((BX_ + 0.043, FRONT + 0.0658, BZ + 0.072), (BX_ - 0.043, FRONT + 0.0658, BZ + 0.072), (BX_ - 0.043, FRONT + 0.0658, BZ + 0.104), (BX_ + 0.043, FRONT + 0.0658, BZ + 0.104)))
    for q in (-0.80, -1.02):
        add(IRON, rod([(DX + q, FRONT + 0.16, G), (DX + q, FRONT + 0.16, G + 0.17), (DX + q, FRONT + 0.20, G + 0.20)], 0.009, 5))
    add(IRON, bar((DX - 0.80, FRONT + 0.16, G + 0.12), (DX - 1.02, FRONT + 0.16, G + 0.12), 0.005, 0.035))
FUT = "/System/Library/Fonts/Supplemental/Futura.ttc"
_ = mat("Door brass", None, 1, (0.80, 0.50, 0.19), 0.24, metal=0.75, coat=0.3, dirt=0.5, wear=0.3, stain=0.35, stain_scale=9)
with near(40):
    letters("31", 0.115, _, FUT, 0, 0.004, 0.0, spacing=1.08, name="Number", loc=(DX, DY + 0.005, LZ + 1.60), rot=(math.pi / 2, 0, math.pi))


# ---- the lit window two floors up, and the cat
def upstairs():
    a, b_ = HX1 - UP[0][1], HX1 - UP[0][0]
    y0, z0, z1 = FRONT - 0.20, 7.22, 8.74
    w0 = len(Q.parts.get(("Rooms", 0), []))
    H_.sash(*UP[0], z0, z1, None, 0.20, 1)
    del Q.parts["Rooms", 0][w0:]                          # a real room here, not a picture of one
    x0, x1, yb, zf, zc = a - 0.75, b_ + 0.65, FRONT - 3.0, 6.95, 9.25
    paper = lambda *c: [pic("paper", [tuple(Vector(c[0]).lerp(Vector(c[1]), (k + i) / n) + (Vector(c[3]) - Vector(c[0])) * j) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]) for n in (2,) for k in range(n)]
    paper((x1, yb, zf), (x0, yb, zf), (x0, yb, zc), (x1, yb, zc)); paper((x0, yb, zf), (x0, y0 - 0.02, zf), (x0, y0 - 0.02, zc), (x0, yb, zc)); paper((x1, y0 - 0.02, zf), (x1, yb, zf), (x1, yb, zc), (x1, y0 - 0.02, zc))
    add(WHITE_, quad((x0, yb, zc), (x0, y0 - 0.02, zc), (x1, y0 - 0.02, zc), (x1, yb, zc))); add(SLAT, cube(x0, x1, yb, y0, zf - 0.05, zf))
    for p, q, c, d in ((x0, a, zf, zc), (b_, x1, zf, zc), (a, b_, z1, zc), (a, b_, zf, z0)):
        add(WHITE_, quad((p, y0 - 0.02, c), (q, y0 - 0.02, c), (q, y0 - 0.02, d), (p, y0 - 0.02, d)))
    with Q.near(60):
        add(SLAT, cube(a - 0.3, b_ + 0.3, yb, yb + 0.24, 8.30, 8.33), cube(x0, x0 + 0.42, yb, yb + 1.1, 7.7, 8.9))
        for k in range(8):
            add((WHITE_, "cell:c_bread", "paint:green", "paint:yellow")[k % 4], turned([(0.045, 0), (0.05, 0.02), (0.05, 0.12), (0.035, 0.14), (0.042, 0.15), (0.0001, 0.165)], (a - 0.2 + k * 0.19, yb + 0.12, 8.33), 9))
    lx, ly = (a + b_) / 2 + 0.12, FRONT - 1.35
    add(IRON, rod([(lx, ly, zc), (lx, ly, 8.72)], 0.006, 4)); add("paint:green", turned([(0.17, 0.0), (0.168, 0.006), (0.10, 0.10), (0.035, 0.14), (0.02, 0.17)], (lx, ly, 8.55), 16)); add("Deck lamp", turned([(0.0001, -0.05), (0.032, -0.035), (0.040, 0.0), (0.028, 0.035), (0.014, 0.05)], (lx, ly, 8.585), 10))
    for s in (-1, 1):                                     # half curtains
        c, n, v = (a if s < 0 else b_), 12, []
        for j in range(6):
            v += [(c - s * (0.30 - 0.12 * math.sin(math.pi * min(1, j / 5 * 1.25))) * i / n, y0 - 0.10 - 0.022 * math.sin(i / n * 19 + j * 0.3), z1 - 0.02 - j / 5 * (z1 - z0 - 0.06)) for i in range(n + 1)]
        add(PLAIN, (v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(5) for i in range(n)]))
    add(IRON, rod([(a, y0 - 0.10, z1 - 0.03), (b_, y0 - 0.10, z1 - 0.03)], 0.008, 5))
    cx, cy, cz = b_ - 0.36, y0 - 0.115, z0 + 0.085
    add(SLAT, cube(a, b_, y0 - 0.24, y0 - 0.03, z0 + 0.055, z0 + 0.085))
    cat = [turned([(0.0001, 0.0), (0.085, 0.01), (0.105, 0.06), (0.10, 0.13), (0.075, 0.21), (0.055, 0.265), (0.048, 0.29)], (cx, cy, cz), 14, Matrix.Diagonal((1, 0.75, 1, 1))), lib.ball((cx + 0.012, cy + 0.028, cz + 0.325), 0.058, 8, 12, 0.88),
           rod([(cx - 0.07, cy, cz + 0.02), (cx - 0.13, cy + 0.02, cz + 0.02), (cx - 0.16, cy + 0.05, cz + 0.015), (cx - 0.13, cy + 0.075, cz + 0.015), (cx - 0.05, cy + 0.08, cz + 0.015)], 0.014, 6)]
    for s in (-1, 1):
        e = (cx + 0.012 + s * 0.034, cy + 0.024, cz + 0.36)
        cat.append(([(e[0] - 0.02, e[1] - 0.012, e[2]), (e[0] + 0.02, e[1] - 0.012, e[2]), (e[0], e[1] + 0.014, e[2]), (e[0] + s * 0.010, e[1], e[2] + 0.052)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)])); cat.append(rod([(cx + s * 0.028, cy + 0.05, cz + 0.17), (cx + s * 0.028, cy + 0.075, cz + 0.012)], 0.016, 6))
    add(DARK, *cat)
    add(RUST, turned([(0.045, 0.0), (0.065, 0.10), (0.072, 0.10), (0.072, 0.12), (0.05, 0.115)], (a + 0.40, y0 - 0.12, z0 + 0.085), 12))
    add("paint:green", *[rod([(a + 0.40, y0 - 0.12, z0 + 0.18), (a + 0.40 + 0.07 * math.cos(q), y0 - 0.12 + 0.04 * math.sin(q), z0 + 0.30 + 0.03 * (k % 3)), (a + 0.40 + 0.15 * math.cos(q), y0 - 0.12 + 0.05 * math.sin(q), z0 + 0.28 + 0.05 * (k % 3))], 0.010, 4, taper=(0.6, 1.4, 0.3)) for k, q in enumerate(np.linspace(0, 6.0, 9))])
    light("point", (lx, ly, 8.50), 2450, 430, "night", 0.05)
    light("area", ((a + b_) / 2, FRONT - 0.24, 8.0), 2450, 26.0, "night", 0.95, aim=((a + b_) / 2, FRONT + 6, 3.0), size_y=1.3).visible_camera = False


upstairs()

# ---- the bakery, shut
SX0, SX1 = HX1 - SHOP[1], HX1 - SHOP[0]                   # -12.74 .. -8.98
W1, SD, W2 = (SX0 + 0.10, SX0 + 1.36), (SX0 + 1.48, SX0 + 2.34), (SX0 + 2.46, SX1 - 0.10)
Y = FRONT - 0.10
gl = lambda p, q, y, c, d: add(PANE, quad((q, y, c), (p, y, c), (p, y, d), (q, y, d)))
for p, q in (W1, W2):
    box(SHOP_, p - 0.06, q + 0.06, Y - 0.10, Y + 0.02, G, 0.74, c=0.004)
    for k in range(2):
        r0, r1 = p + (q - p) * k / 2, p + (q - p) * (k + 1) / 2; box(SHOP_, r0 + 0.05, r1 - 0.05, Y + 0.01, Y + 0.034, G + 0.16, 0.66, c=0.010)
    box(SHOP_, p - 0.08, q + 0.08, Y - 0.12, Y + 0.075, 0.74, 0.80, c=0.014)
    gl(p, q, Y - 0.025, 0.80, 2.42); gl(p, q, Y - 0.025, 2.50, 2.94)
    for k in range(1, 4):
        c = p + (q - p) * k / 4; box(SHOP_, c - 0.012, c + 0.012, Y - 0.045, Y - 0.002, 2.50, 2.94, c=0.004)
    for c in (p, q):
        add(SHOP_, turned([(0.026, 0.0), (0.022, 0.03), (0.018, 0.05), (0.018, 1.56), (0.026, 1.58), (0.03, 1.61)], (c + (0.012 if c == p else -0.012), Y + 0.004, 0.80), 9))
box(SHOP_, SX0 + 0.01, SX1 - 0.01, Y - 0.09, Y + 0.03, 2.42, 2.50, c=0.010); box(SHOP_, SX0 + 0.01, SX1 - 0.01, Y - 0.09, Y + 0.03, 2.94, 3.03, c=0.006)
for x in (SX0 + 0.045, SX1 - 0.045, SD[0] - 0.06, SD[1] + 0.06):
    box(SHOP_, x - 0.045, x + 0.045, Y - 0.09, Y + 0.031, G, 2.98, c=0.008)
gl(SD[0] + 0.02, SD[1] - 0.02, Y - 0.025, 2.50, 2.94)
dx, dy = sum(SD) / 2, Y - 0.05
box(STONE, SD[0] - 0.02, SD[1] + 0.02, Y - 0.12, FRONT + 0.05, G - 0.02, G + 0.035, c=0.012)
for s in (-1, 1):
    box(SHOP_, dx + s * 0.43, dx + s * 0.33, dy - 0.04, dy, G + 0.04, 2.41, c=0.004)
for z0, z1 in ((0.20, 0.42), (0.92, 1.03), (2.29, 2.41)):
    box(SHOP_, dx - 0.34, dx + 0.34, dy - 0.04, dy - 0.0005, z0, z1, c=0.004)
box(SHOP_, dx - 0.34, dx + 0.34, dy - 0.03, dy - 0.02, 0.40, 0.95, c=0); box(SHOP_, dx - 0.27, dx + 0.27, dy - 0.025, dy - 0.006, 0.48, 0.86, c=0.010)
gl(dx - 0.34, dx + 0.34, dy - 0.021, 1.02, 2.30)
pic("closed", ((dx + 0.15, dy - 0.012, 1.50), (dx - 0.15, dy - 0.012, 1.50), (dx - 0.15, dy - 0.012, 1.70), (dx + 0.15, dy - 0.012, 1.70)))
with Q.near(35):
    add("cell:c_rope", bar((dx - 0.12, dy - 0.014, 1.70), (dx, dy - 0.014, 1.80), 0.003), bar((dx + 0.12, dy - 0.014, 1.70), (dx, dy - 0.014, 1.80), 0.003))
    add(BR, rod([(dx - 0.38, dy, 1.10), (dx - 0.38, dy + 0.05, 1.12), (dx - 0.38, dy + 0.055, 1.18), (dx - 0.38, dy + 0.055, 1.32), (dx - 0.38, dy + 0.05, 1.38), (dx - 0.38, dy, 1.40)], 0.010, 6)); add(IRON, cube(dx - 0.30, dx + 0.30, dy, dy + 0.003, 0.22, 0.38))
box(SHOP_, SX0 - 0.10, SX1 + 0.10, FRONT - 0.04, FRONT + 0.05, 3.03, 3.50, c=0.006)
pic("bakery", ((SX1 + 0.03, FRONT + 0.0515, 3.06), (SX0 - 0.03, FRONT + 0.0515, 3.06), (SX0 - 0.03, FRONT + 0.0515, 3.475), (SX1 + 0.03, FRONT + 0.0515, 3.475)))
for k, (o, z0, z1) in enumerate(((0.10, 3.49, 3.54), (0.17, 3.54, 3.585), (0.23, 3.585, 3.64))):
    box(SHOP_, SX0 - 0.17 - 0.02 * k, SX1 + 0.17 + 0.02 * k, FRONT - 0.02, FRONT + o, z0, z1, c=0.010)
box(LEAD, SX0 - 0.22, SX1 + 0.22, FRONT - 0.02, FRONT + 0.245, 3.64, 3.652, c=0.004)
for x in (SX0 - 0.11, SX1 + 0.11):
    box(SHOP_, x - 0.075, x + 0.075, FRONT - 0.02, FRONT + 0.075, G, 2.96, c=0.008); box(SHOP_, x - 0.090, x + 0.090, FRONT - 0.02, FRONT + 0.100, G, 0.52, c=0.010)
    for o, z0, z1 in ((0.11, 2.96, 3.05), (0.14, 3.05, 3.17), (0.175, 3.17, 3.30), (0.20, 3.30, 3.49)):
        box(SHOP_, x - 0.082, x + 0.082, FRONT - 0.02, FRONT + o, z0, z1, c=0.018)
add(PLAIN, rod([(SX0 + 0.05, FRONT + 0.085, 2.985), (SX1 - 0.05, FRONT + 0.085, 2.985)], 0.045, 10)); add(IRON, rod([(SX0 + 0.02, FRONT + 0.085, 2.985), (SX1 - 0.02, FRONT + 0.085, 2.985)], 0.012, 5))
ix0, ix1, iy = SX0 - 0.05, SX1 + 0.05, FRONT - 3.3        # inside: racks, a counter, a few loaves nobody came for
add(WHITE_, quad((ix1, iy, G), (ix0, iy, G), (ix0, iy, 3.1), (ix1, iy, 3.1)), quad((ix0, iy, G), (ix0, Y - 0.12, G), (ix0, Y - 0.12, 3.1), (ix0, iy, 3.1)), quad((ix1, Y - 0.12, G), (ix1, iy, G), (ix1, iy, 3.1), (ix1, Y - 0.12, 3.1)), quad((ix0, iy, 3.1), (ix0, Y - 0.1, 3.1), (ix1, Y - 0.1, 3.1), (ix1, iy, 3.1)))
add(SLAT, quad((ix0, iy, G + 0.03), (ix1, iy, G + 0.03), (ix1, Y - 0.1, G + 0.03), (ix0, Y - 0.1, G + 0.03)), cube(ix0 + 0.3, ix1 - 1.1, iy + 1.15, iy + 1.62, G + 0.03, 1.10), cube(ix0 + 0.25, ix1 - 1.05, iy + 1.10, iy + 1.70, 1.10, 1.14))
with Q.near(60):
    add(SLAT, *[cube(ix0 + 0.15, ix1 - 0.15, iy + 0.03, iy + 0.42, z, z + 0.025) for z in (0.95, 1.30, 1.65, 2.0, 2.35)], *[cube(x - 0.02, x + 0.02, iy + 0.01, iy + 0.42, G, 2.45) for x in np.linspace(ix0 + 0.15, ix1 - 0.15, 5)])
    for z, xs in ((1.325, (-11.9, -11.6, -9.6)), (1.675, (-12.2, -10.4)), (0.975, (-10.9, -10.55)), (1.14, (-11.2,))):
        for x in xs:
            v, f = lib.ball((x, iy + (0.24 if z != 1.14 else 1.4), z + 0.06), 0.075, 6, 9, 0.85); add("cell:c_bread", ([(x + (p[0] - x) * 1.75, p[1], p[2]) for p in v], f))
for p, q in (W1, W2):
    add(WHITE_, cube(p, q, Y - 0.72, Y - 0.11, 0.76, 0.80))
    for k in range(3):
        x, y, h = p + (q - p) * (k + 0.5) / 3, Y - 0.36 + 0.1 * (k % 2), 0.12 + 0.07 * (k % 2)
        with Q.near(45):
            add("paint:white", turned([(0.07, 0.0), (0.02, 0.02), (0.014, h - 0.02), (0.05, h - 0.008), (0.15, h), (0.155, h + 0.012), (0.148, h + 0.006), (0.0001, h + 0.004)], (x, y, 0.80), 14))
pic("fresh", ((W1[1] - 0.12, Y - 0.10, 0.84), (W1[0] + 0.42, Y - 0.10, 0.84), (W1[0] + 0.42, Y - 0.17, 1.10), (W1[1] - 0.12, Y - 0.17, 1.10)))
light("point", (ix1 - 0.75, iy + 0.55, 2.2), 2300, 9, "night", 0.10); light("point", (ix0 + 1.2, iy + 1.9, 2.6), (0.45, 0.65, 1.0), 10, "night", 0.25)


# ================================================================ the net store, black boards on the bakery's other side
def netstore():
    w, d, h = 6.1, 8.2, 4.3
    box(STONE, -19.4, HX0, -35.9, -27.25, -0.35, G + 0.005, c=0.02)
    with Q.turn(-16.25, -27.35, G, 180):
        holes = [(-1.15, 1.15, 0, 2.55), (-0.62, 0.62, 3.05, 4.55)]
        F._boards(Q, "Tarred boards", -w / 2, w / 2, 0, h + 2.3, holes, 0.19, (0.0, h, 2.35))
        with Q.turn(-w / 2, d, 0, -90):
            F._boards(Q, "Tarred boards", 0, d, 0, h, [(3.2, 4.2, 1.2, 2.2)], 0.19); F.window(Q, 3.7, 1.2, 1.0, 1.0, "fixed", 0, frame="Paint cream", lit=False, depth=0.08)
        with Q.turn(w / 2, 0, 0, 90):
            F._boards(Q, "Tarred boards", 0, d, 0, h, (), 0.19)
        with Q.turn(w / 2, d, 0, 180):
            F._boards(Q, "Tarred boards", 0, w, 0, h + 2.3, (), 0.19, (w / 2, h, 2.35))
        with Q.turn(-w / 2, 0, 0):
            F.gable_roof(Q, w, d, h, 2.35, "y", "Slate", "Paint cream", 0.28)
        # double doors with long hinges, a loading door above, the beam and its block
        for s in (-1, 1):
            box("paint:teal", s * 0.01, s * 1.13, 0.03, 0.075, 0.03, 2.53, c=0.006)
            for k in range(1, 6):
                add(DARK, cube(s * (0.01 + k * 0.187) - 0.004, s * (0.01 + k * 0.187) + 0.004, 0.026, 0.031, 0.05, 2.5))
            for z in (0.35, 2.1):
                box(RUST, s * 0.45, s * 1.18, 0.012, 0.032, z, z + 0.07, c=0.004)
            for z in (0.18, 1.2, 2.32):
                box("paint:teal", s * 0.03, s * 1.12, 0.008, 0.032, z, z + 0.12, c=0.006)
        box(RUST, -0.10, 0.12, -0.02, 0.012, 1.12, 1.17, c=0.004); box(IRON, 0.02, 0.10, -0.05, -0.018, 1.02, 1.12, c=0.012)
        box("paint:teal", -0.60, 0.60, 0.03, 0.07, 3.07, 4.53, c=0.006)
        for z in (3.25, 4.2):
            box("paint:teal", -0.58, 0.58, 0.008, 0.034, z, z + 0.12, c=0.006)
        for p, q, c, e in ((-1.27, -1.15, 0, 2.67), (1.15, 1.27, 0, 2.67), (-1.27, 1.27, 2.55, 2.67), (-0.73, -0.62, 2.95, 4.66), (0.62, 0.73, 2.95, 4.66), (-0.73, 0.73, 4.55, 4.66), (-0.73, 0.73, 2.94, 3.05)):
            box(WHITE_, p, q, -0.035, 0.08, c, e, c=0.006)
        box(TIMBER, -0.09, 0.09, -1.25, 0.6, 5.05, 5.25, c=0.015); add(IRON, turned([(0.02, 0), (0.09, 0.03), (0.09, 0.14), (0.02, 0.17)], (0, -1.1, 4.74), 10), rod([(0, -1.1, 5.05), (0, -1.1, 4.9)], 0.012, 5), rod([(0, -1.1, 4.74), (0.02, -1.1, 4.62), (0.07, -1.1, 4.58), (0.10, -1.1, 4.65)], 0.014, 5))
        W.line((0.0, -1.02, 4.80), (0.72, -0.05, 1.5), 0.05, 0.011)
        W.sign("netstore", 0, -0.045, 2.70, 1.9, 0.386, 0, 0.02, "paint:black")
    # floats and nets hung on its street side, and a barrow of rope
    with Q.near(60):
        for k, x in enumerate((-18.9, -18.72, -18.55, -18.8, -18.62)):
            W.float_(x, -27.22, 1.5 + 0.23 * (k % 3), 0.15 * (k - 2) + 3.1, k % 2 == 0)
        for k in range(3):
            add("cell:c_rope", rod([(-13.75 + 0.02 * k + 0.17 * math.cos(a), -27.24 + 0.022 * k, 1.75 + 0.42 * math.sin(a)) for a in np.linspace(0, 6.283, 18, endpoint=False)], 0.013, 5, True))
        add(IRON, rod([(-13.75, -27.35, 2.19), (-13.75, -27.14, 2.20), (-13.75, -27.13, 2.25)], 0.012, 5))


mat("Tarred boards", "weathered_planks", 3.0, (0.030, 0.029, 0.028), (0.2, 0.8), normal=0.6, coat=0.3, dirt=0.4, wear=0.3, stain=0.5, stain_scale=0.8, low=0.3)
netstore()
W.pile_lamp(-19.75, -27.35, h=3.3, power=120, yaw=180)
W.fish_boxes(-18.4, -26.75, G, (4, 3), 7); W.traps(-14.3, -26.72, G, 2, 9, 4)


# ================================================================ staging for the nets, west of it: planks on piles, open to the sea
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
                W.fender_pile(x, y, z - 0.30, 0.13, cap=False)


planks(-31.0, -20.2, -27.84, -34.6, "x", 0.18, seed=2)
deck([(-31.0, -27.6), (-20.2, -27.6), (-20.2, -34.6), (-31.0, -34.6)])
W.rail_line([(-31.0, -28.2, G), (-31.0, -34.5, G), (-26.6, -34.5, G)], 1.0, (0.5, 1.0), TIMBER, 0.045, 2.1); W.rail_line([(-24.8, -34.5, G), (-20.3, -34.5, G), (-20.3, -28.2, G)], 1.0, (0.5, 1.0), TIMBER, 0.045, 2.1)
for x in (-26.6, -24.8):
    W.fender_pile(x, -34.75, G + 1.15, 0.14)
with Q.turn(-25.7, -34.6, 0):
    add(TIMBER, *[bar((s, -0.12, G + 0.9), (s, -0.45, SEA - 0.8), 0.09, 0.05, (0, 1, 0)) for s in (-0.34, 0.34)], *[cube(-0.32, 0.32, -0.20 - 0.12 * k, -0.12 - 0.12 * k, G - 0.32 * k - 0.05, G - 0.32 * k - 0.01) for k in range(6)])


@W.upto(110)
def drying(x0, x1, y, h=2.7, seed=0):
    """Net thrown over a rail to dry, that has been drying since Tuesday."""
    r = random.Random(seed)
    for x in (x0, (x0 + x1) / 2, x1):
        add(TIMBER, rod([(x, y, G - 0.02), (x, y, G + h)], 0.06, 7)); add(TIMBER, bar((x, y - 0.75, G), (x, y - 0.04, G + 1.5), 0.05, 0.08))
    add(TIMBER, rod([(x0 - 0.25, y, G + h + 0.03), (x1 + 0.25, y, G + h + 0.03)], 0.045, 7))
    n, m_ = 14, 6; L = x1 - x0 - 0.3; ph = [r.uniform(0, 6.28) for _ in range(4)]
    for s, low in ((-1, 0.35), (1, 0.75)):
        P = lambda i, j: (x0 + 0.15 + L * i / n, y + s * (0.055 + 0.12 * (j / m_) * (0.6 + 0.6 * math.sin(i * 1.3 + ph[0])) + 0.05 * math.sin(i * 0.9 + j * 0.7 + ph[1]) * (j / m_)), G + h + 0.07 - (h - low + 0.18 * math.sin(i * 0.8 + ph[2])) * (j / m_))
        for i in range(n):
            for j in range(m_):
                q = [P(i, j + 1), P(i + 1, j + 1), P(i + 1, j), P(i, j)]; g = 2.4
                pic("net", q, ((i % 7) / 7, (1 - (j + 1) / m_) * 0.98, (i % 7 + 1) / 7, (1 - j / m_) * 0.98), cut=True)
        with Q.near(45):
            for i in range(0, n + 1):
                p = P(i, m_); add("cell:c_float", rod([(p[0] - 0.06, p[1], p[2]), (p[0], p[1], p[2]), (p[0] + 0.06, p[1], p[2])], 0.04, 6, taper=(0.7, 1, 0.7)))
            add("cell:c_rope", rod([P(i, m_) for i in range(n + 1)], 0.009, 4))


drying(-30.2, -26.6, -30.4, 2.7, 1); drying(-24.6, -21.0, -31.6, 2.5, 5)
W.net_heap(-28.6, -32.6, G, 1.9, 1.3, 0.6, "net:c_netrust", 6); W.net_heap(-22.6, -29.4, G, 1.5, 1.2, 0.5, "net:c_netgreen", 8)
W.fish_boxes(-30.4, -28.7, G, (3, 5, 2), 3); W.buoy_big(-21.0, -33.6, G, 0.33); W.buoy_big(-21.6, -34.0, G, 0.27, "paint:yellow")
W.pile_lamp(-25.9, -30.0, h=3.4, power=170, yaw=30)
with Q.near(45):
    W.coil(-27.0, -28.8, G, 0.3, 12, 0.014); W.coil(-23.9, -33.7, G, 0.26, 9)


# ================================================================ the working quay further west: a hand crane, boxes, the trawler
@W.upto(130)
def crane(x, y, yaw):
    """An iron davit crane, two tons, 1911 and never oiled."""
    with Q.turn(x, y, G, yaw):
        add(IRON, turned([(0.46, 0), (0.46, 0.05), (0.34, 0.08), (0.24, 0.16), (0.20, 0.5), (0.20, 0.9), (0.24, 0.93), (0.24, 0.99), (0.16, 1.02), (0.15, 3.4), (0.19, 3.43), (0.19, 3.50), (0.0001, 3.56)], (0, 0, 0), 16))
        add(IRON, *[turned([(0.022, 0.05), (0.022, 0.075), (0.0001, 0.08)], (0.40 * math.cos(a), 0.40 * math.sin(a), 0), 6) for a in np.linspace(0, 6.283, 8, endpoint=False)])
        jib = [(0.12, 0, 2.55), (1.0, 0, 3.6), (1.9, 0, 4.35), (2.8, 0, 4.7), (3.35, 0, 4.72)]
        for s in (-0.09, 0.09):
            add(RUST, *[bar((p[0], s, p[2]), (q[0], s, q[2]), 0.02, 0.16) for p, q in zip(jib, jib[1:])], bar((0.1, s, 3.4), (2.0, s, 4.42), 0.02, 0.05), bar((0.1, s, 1.1), (1.0, s, 3.55), 0.02, 0.09))
        add(IRON, rod([(3.35, -0.12, 4.72), (3.35, 0.12, 4.72)], 0.03, 6), W.ring((3.35, 0, 4.72), 0.17, 0.03, "y", 16, 5), rod([(3.52, 0, 4.72), (3.52, 0, 2.1)], 0.009, 4), rod([(3.35, 0, 4.90), (1.6, 0, 4.4), (0.25, 0, 1.45)], 0.009, 4))
        add(RUST, turned([(0.02, 0), (0.085, 0.05), (0.095, 0.16), (0.03, 0.24)], (3.52, 0, 1.88), 9), rod([(3.52, 0, 1.88), (3.53, 0, 1.78), (3.59, 0, 1.70), (3.53, 0, 1.64), (3.46, 0, 1.69)], 0.018, 5))
        for s in (-1, 1):                                 # the crab: gears, drum, handles
            add(IRON, rod([(0.30, s * 0.20, 1.40), (0.30, s * 0.23, 1.40)], 0.26, 18), rod([(0.42, s * 0.24, 1.05), (0.42, s * 0.27, 1.05)], 0.09, 10), bar((0.42, s * 0.31, 1.05), (0.42 + 0.30 * s, s * 0.31, 1.05 + 0.22), 0.02, 0.035)); add(TIMBER, rod([(0.42 + 0.30 * s, s * 0.31, 1.27), (0.42 + 0.30 * s, s * 0.55, 1.27)], 0.02, 6))
        add("cell:c_rope", rod([(0.30, -0.19, 1.40), (0.30, 0.19, 1.40)], 0.13, 12)); add(IRON, bar((0.1, -0.2, 1.4), (0.3, -0.2, 1.4), 0.04), bar((0.1, 0.2, 1.4), (0.3, 0.2, 1.4), 0.04))


crane(-38.4, -27.05, -118)
with Q.turn(-49.2, -31.0, SEA, 0.9):
    W.trawler()
for a, b_, d in (((-41.6, -29.9, 1.05), (-42.2, -27.42, TOP + 0.36), 0.12), ((-57.0, -29.4, 0.0), (-57.6, -27.42, TOP + 0.36), 0.05), ((-52.0, -28.62, -0.1), (-51.0, -27.42, TOP + 0.36), 0.08)):
    W.line(a, b_, d, 0.02, 0.15)
W.fish_boxes(-46.6, -26.85, G, (5, 4, 5, 2), 11); W.fish_boxes(-46.2, -26.35, G, (2, 3), 12, 3); W.net_heap(-54.4, -26.9, G, 2.3, 1.2, 0.7, "net:c_netgreen", 12); W.net_heap(-34.4, -26.95, G, 1.7, 1.0, 0.5, "net:c_netrust", 13)
with near(80), at(-41.0, -26.55, G, 4):
    S.pallets(5, 3)
with near(80), at(-60.6, -26.4, G, 12):
    S.crates(5, 2)
with Q.near(45):
    W.coil(-44.0, -27.0, TOP, 0.30, 12, 0.016); W.coil(-36.2, -26.5, G, 0.24, 8)
for x, y in ((-55.9, -26.2), (-41.0, -26.5)):
    loose("bin" if x > -50 else "crate", x, y if x < -50 else -24.3)
with Q.turn(-38.4, -27.05, G):                            # a lamp clamped to its post
    W.deck_lamp(0.0, 0.45, 3.2, 130); add(IRON, bar((0, 0.1, 3.31), (0, 0.48, 3.31), 0.03))
W.sign("deep", -32.4, -27.15, G + 1.05, 0.62, 0.41, 180, 0.02, "paint:yellow", both=False); box("paint:white", -32.44, -32.36, -27.26, -27.18, G - 0.02, G + 1.55, c=0.01)


# ================================================================ the slip: planked ramp between fender piles, gantry, chain across for the night
n = 34
for k in range(n):
    t0, t1 = k / n, (k + 1) / n
    ya, yb, za, zb = -27.84 - 10.4 * t0, -27.84 - 10.4 * t1, 0.12 - 2.1 * t0, 0.12 - 2.1 * t1
    m = TIMBER if za > -0.95 else "Harbour weed"
    q = rng.uniform(-0.006, 0.006); add(m, bar((SLIP[0], (ya + yb) / 2, (za + zb) / 2 - 0.05 + q), (SLIP[1], (ya + yb) / 2, (za + zb) / 2 - 0.05 + q), 0.285, 0.09, (0, 0.196, 1)))
    if k % 2 and k < 26:
        add(TIMBER, bar((17.2, (ya + yb) / 2, (za + zb) / 2 + 0.01), (20.0, (ya + yb) / 2, (za + zb) / 2 + 0.01), 0.05, 0.04, (0, 0.196, 1)))
for x in (SLIP[0] - 0.35, SLIP[1] + 0.35):
    s = 1 if x < 18 else -1
    for k in range(6):
        y, h = EDGE - 0.5 - k * 2.3, 1.75 + rng.uniform(-0.25, 0.35) + (0.9 if k == 5 else 0)
        for q in ((0, 0),) if k < 5 else ((0, 0), (0.34, -0.12), (-0.12, -0.34)):
            W.fender_pile(x + q[0], y + q[1], G + h, 0.17, lean=rng.uniform(-0.03, 0.03))
    add(TIMBER, bar((x + 0.2 * s, EDGE - 0.4, G + 0.55), (x + 0.2 * s, EDGE - 12.2, G + 0.55), 0.10, 0.24))
for x in (SLIP[0] - 0.1, SLIP[1] + 0.1):
    s = 1 if x < 18 else -1
    box(IRON, x - 0.09, x + 0.09, -27.34, -27.16, G, 4.55, c=0.012); add(IRON, bar((x, -27.25, 3.7), (x + s * 0.8, -27.25, 4.45), 0.05)); box(IRON, x - 0.17, x + 0.17, -27.42, -27.08, G, G + 0.04, c=0.01)
box(IRON, SLIP[0] - 0.3, SLIP[1] + 0.3, -27.32, -27.18, 4.45, 4.70, c=0.012); box(IRON, SLIP[0], SLIP[1], -27.28, -27.22, 5.13, 5.19, c=0)
L = SLIP[1] - SLIP[0]
add(IRON, *[bar((SLIP[0] + L * (k + a) / 9, -27.25, 4.70), (SLIP[0] + L * (k + 0.5) / 9, -27.25, 5.15), 0.035) for k in range(9) for a in (0, 1)])
sx = sum(SLIP) / 2
with Q.near(45):
    add(IRON, *W.chain((SLIP[0], -27.25, G + 0.95), (sx, -27.25, G + 0.95), 0.16, 0.009, 0.09), *W.chain((sx, -27.25, G + 0.95), (SLIP[1], -27.25, G + 0.95), 0.16, 0.009, 0.09))
box(IRON, sx - 0.03, sx + 0.03, -27.28, -27.22, G, G + 1.0, c=0.005)
W.sign("ferry", sx, -27.165, 3.92, 2.1, 0.446, 180, 0.09, "paint:cream", frame=None)
for x in (sx - 0.7, sx + 0.7):
    add(IRON, rod([(x, -27.2, 4.62), (x, -26.85, 4.74), (x, -26.75, 4.64)], 0.012, 5), turned([(0.10, 0.0), (0.075, 0.05), (0.02, 0.09)], (x, -26.75, 4.55), 12)); add("Deck lamp", turned([(0.0001, -0.03), (0.04, -0.005), (0.03, 0.03)], (x, -26.75, 4.55), 8))
light("point", (sx, -26.72, 4.48), 2350, 30, "night", 0.3)
W.sign("slip", 14.55, -27.12, G + 1.35, 0.42, 0.25, 180, 0.015, "paint:yellow")
with Q.turn(17.2, -30.9, -0.36, -86):                     # a dinghy drawn up on it, tipped on her side
    Q.m = Q.m @ np.array(RY(math.radians(11.4)) @ RX(math.radians(9)))
    W.dinghy("paint:blue")
with Q.turn(-3.4, -29.0, SEA, 174):
    W.dinghy("paint:red", oars=False)
W.line((-1.8, -28.75, SEA + 0.55), (-2.6, -27.86, -0.44), 0.10, 0.009)


# ================================================================ harbour master: a hut on piles, one window lit
mat("Hut boards", "weathered_planks", 3.0, (0.235, 0.245, 0.225), (0.35, 1.0), normal=0.35, dirt=0.5, wear=0.2, stain=0.45, stain_scale=0.6, low=0.4)
planks(23.0, 31.1, -27.84, -34.4, "x", 0.18, seed=5)
deck([(23.0, -27.6), (31.1, -27.6), (31.1, -34.4), (23.0, -34.4)])
with Q.turn(26.3, -28.55, G, 180):                        # local x to the right of somebody in the road, y out over the water
    w, d, h = 5.0, 5.2, 2.75
    holes = [(-1.95, -0.55, 0.95, 2.15), (0.75, 1.65, 0, 2.10)]
    F._boards(Q, "Hut boards", -w / 2, w / 2, 0, h, holes, 0.155)
    F.window(Q, -1.25, 0.95, 1.40, 1.20, "sash", 0, "Paint cream", 1.5, "office", 0.10, "2/2", "bare")
    F.door(Q, 1.2, 0.90, 2.10, 0.0, "panel", SHOP_, "Paint cream", 0.10, None, 0, 0.0)
    for x, yaw in ((-w / 2, -90), (w / 2, 90)):
        with Q.turn(x, d if x < 0 else 0, 0, yaw):
            F._boards(Q, "Hut boards", 0, d, 0, h, [(1.6, 2.8, 0.95, 2.15)], 0.155); F.window(Q, 2.2, 0.95, 1.20, 1.20, "sash", 0, "Paint cream", 1.5 if x > 0 else False, "office", 0.10, "2/2", "bare")
    with Q.turn(w / 2, d, 0, 180):
        F._boards(Q, "Hut boards", 0, w, 0, h, [(1.0, 4.0, 0.95, 2.15)], 0.155); F.window(Q, 2.5, 0.95, 3.0, 1.20, "fixed", 0, "Paint cream", 1.5, "office", 0.10, "2/2", "bare")
    for x in (-w / 2, w / 2):
        for y in (0, d):
            box("Paint cream", x - 0.075, x + 0.075, y - 0.075, y + 0.075, 0, h, c=0.008)
    # hipped slate roof, gutter, stove pipe with its hat on
    o = 0.42; e, r_ = h - 0.02, 1.75
    A = [(-w / 2 - o, -o, e), (w / 2 + o, -o, e), (w / 2 + o, d + o, e), (-w / 2 - o, d + o, e), (0.0, 0.5 * d - 0.15, e + r_), (0.0, 0.5 * d + 0.15, e + r_)]
    Q.add("Slate", A, ((0, 1, 4, -1), (1, 2, 5, 4), (2, 3, 5, -1), (3, 0, 4, 5))); Q.quad("Paint cream", A[3], A[2], A[1], A[0])
    for p, q in ((A[0], A[1]), (A[1], A[2]), (A[2], A[3]), (A[3], A[0])):
        add("paint:cream", bar(Vector(p) + Vector((0, 0, -0.05)), Vector(q) + Vector((0, 0, -0.05)), 0.03, 0.14)); add(IRON, rod([Vector(p) * 1.0 + Vector((0, 0, 0.0)), Vector(q)], 0.045, 6))
    for p, q in ((A[0], A[4]), (A[1], A[4]), (A[2], A[5]), (A[3], A[5])):
        add(LEAD, rod([p, q], 0.045, 5))
    add(IRON, rod([(-1.5, 3.4, 3.2), (-1.5, 3.4, 5.0)], 0.07, 9), turned([(0.02, 0.18), (0.16, 0.06), (0.16, 0.05), (0.07, 0.05)][::-1], (-1.5, 3.4, 5.0), 10), rod([(-1.5, 3.4, 4.9), (-1.5, 3.4, 5.1)], 0.02, 4))
    W.sign("master", 0.0, -0.075, 2.27, 1.75, 0.39, 0, 0.03, "paint:cream", frame="paint:blue")
    W.sign("knock", 1.2, 0.045, 1.35, 0.27, 0.18, 0, 0.008, "paint:cream")
    W.sign("tides", 2.13, -0.05, 1.05, 0.56, 0.60, 0, 0.03, "paint:green", frame="paint:green")
    box(STONE, 0.65, 1.75, -0.42, -0.03, -0.01, 0.10, c=0.015)
    W.deck_lamp(-2.2, -0.24, 2.42, 60); add(IRON, bar((-2.2, -0.02, 2.53), (-2.2, -0.27, 2.53), 0.025))
    # a signal mast with a yard; the storm cone is up, as it is most nights
    mx, my = -3.1, 4.6
    add("paint:white", rod([(mx, my, -0.05), (mx, my, 8.6)], 0.09, 9, taper=(1.1, 0.55)), rod([(mx - 1.3, my, 6.4), (mx + 1.3, my, 6.4)], 0.04, 6)); add("cell:c_float", W.turned([(0.0001, 0), (0.07, 0.03), (0.0001, 0.1)], (mx, my, 8.6), 8))
    add(DARK, turned([(0.0001, 0.62), (0.30, 0.02), (0.0001, 0.0)], (mx + 0.95, my, 5.35), 12))
    with Q.near(90):
        add(IRON, *[rod([(mx + 1.2 * s, my, 6.4), (mx, my, 8.2)], 0.008, 3) for s in (-1, 1)], *[rod([(mx, my, 7.9), p], 0.009, 3) for p in ((mx + 2.8, my + 0.6, 2.8), (mx - 1.6, my + 1.1, 0.0), (mx - 1.6, my - 3.8, 0.0))], rod([(mx + 0.95, my, 6.4), (mx + 0.95, my, 5.95)], 0.007, 3), rod([(mx + 0.95, my, 5.35), (mx + 0.2, my, 1.1)], 0.007, 3))
    add(IRON, rod([(0.0, 0.5 * d, e + r_), (0.0, 0.5 * d, e + r_ + 0.75)], 0.018, 5), *[bar((-0.32 if a else 0, 0.5 * d + (0 if a else -0.32), e + r_ + 0.45), (0.32 if a else 0, 0.5 * d + (0 if a else 0.32), e + r_ + 0.45), 0.012, 0.03) for a in (0, 1)], bar((-0.35, 0.5 * d - 0.2, e + r_ + 0.75), (0.35, 0.5 * d + 0.2, e + r_ + 0.75), 0.012, 0.05))
W.rail_line([(31.0, -27.95, G), (31.0, -34.3, G), (23.1, -34.3, G), (23.1, -27.95, G)], 1.02, (0.52, 1.02), "paint:white", 0.024, 1.7)
with near(80), at(29.75, -33.75, G, 180):
    S.bench(1.5, True)
W.lifebuoy(30.55, -28.35, 180)
W.buoy_big(23.55, -28.4, G, 0.30); W.buoy_big(23.5, -29.05, G, 0.22, "paint:white")
with Q.near(45):
    W.coil(29.4, -29.2, G, 0.26, 9)

# ================================================================ the tug, and the kiosk that is shut
with Q.turn(39.0, -30.95, SEA, 180.6):
    W.tug()
for a, b_, d in (((45.3, -29.5, -0.42), (45.1, -27.42, TOP + 0.36), 0.05), ((33.2, -30.0, 0.45), (33.6, -27.42, TOP + 0.36), 0.10), ((40.5, -28.72, -0.55), (39.2, -27.42, TOP + 0.36), 0.04)):
    W.line(a, b_, d, 0.028, 0.16)

planks(46.8, 52.4, -27.84, -31.2, "x", 0.18, seed=8)
deck([(46.8, -27.6), (52.4, -27.6), (52.4, -31.2), (46.8, -31.2)])


def kiosk():
    w, d, h = 4.4, 2.5, 2.55
    T_, C_ = "paint:teal", "paint:cream"
    with Q.turn(49.6, -28.35, G, 180):
        c = 0.42                                         # its corners are rounded, as if somebody had seen a picture of a liner
        P = [(-w / 2 + c - c * math.cos(a), c - c * math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)] + [(w / 2 - c + c * math.sin(a), c - c * math.cos(a)) for a in np.linspace(0, math.pi / 2, 6)]
        P = [(-w / 2, d)] + P + [(w / 2, d)]
        Q.sweep(RUST, P, [(0.03, 0.0), (0.03, 0.14), (0.0, 0.15)], caps=False)
        for z0, z1, m in ((0.14, 0.98, T_), (2.12, h, C_)):
            for p, q in zip(P, P[1:]):
                add(m, quad((*p, z0), (*q, z0), (*q, z1), (*p, z1)))
        for z0, z1 in ((0.52, 0.56), (0.62, 0.66), (0.72, 0.76)):
            for p, q in zip(P, P[1:]):
                n_ = Vector((q[1] - p[1], p[0] - q[0], 0)).normalized() * 0.012; add(C_, quad(Vector((*p, z0)) + n_, Vector((*q, z0)) + n_, Vector((*q, z1)) + n_, Vector((*p, z1)) + n_), quad(Vector((*p, z1)) + n_, Vector((*q, z1)) + n_, (*q, z1), (*p, z1)))
        # roller shutters between posts, all the way round
        run = [(p, q) for p, q in zip(P, P[1:])]
        for p, q in run:
            n_ = Vector((q[1] - p[1], p[0] - q[0], 0)).normalized()
            L_ = (Vector(q) - Vector(p)).length; k = 14
            v = []
            for j in range(k + 1):
                z = 1.03 + (2.12 - 1.03) * j / k; v += [Vector((*p, z)) - n_ * 0.05, Vector((*q, z)) - n_ * 0.05, Vector((*p, z + 0.045)) - n_ * 0.025, Vector((*q, z + 0.045)) - n_ * 0.025]
            with Q.near(70):
                add("paint:steel", (v, [(4 * j, 4 * j + 1, 4 * j + 3, 4 * j + 2) for j in range(k)] + [(4 * j + 2, 4 * j + 3, 4 * j + 5, 4 * j + 4) for j in range(k)]))
        for p, q in run:
            n_ = Vector((q[1] - p[1], p[0] - q[0], 0)).normalized() * -0.055; add("paint:steel", quad(Vector((*p, 1.0)) + n_, Vector((*q, 1.0)) + n_, Vector((*q, 2.14)) + n_, Vector((*p, 2.14)) + n_))
        for x in (-0.75, 0.75):
            box(T_, x - 0.045, x + 0.045, -0.02, 0.06, 0.98, 2.13, c=0.006)
        for x, y in ((-w / 2 + c, 0), (w / 2 - c, 0), (-w / 2, c), (w / 2, c), (-w / 2, d), (w / 2, d)):
            box(T_, x - 0.045, x + 0.045, y - 0.045, y + 0.045, 0.14, h, c=0.008)
        Q.sweep("Zinc", P, [(-0.02, 0.965), (0.26, 0.975), (0.26, 1.01), (-0.02, 1.02)], caps=True)
        add(C_, quad((w / 2, d, 0.0), (-w / 2, d, 0.0), (-w / 2, d, h), (w / 2, d, h))); box(T_, -0.45, 0.45, d - 0.01, d + 0.04, 0.05, 2.05, c=0.008); add(BR, turned([(0.025, 0), (0.025, 0.04), (0.0001, 0.05)], (0.33, d + 0.04, 1.05), 8, RX(-math.pi / 2)))
        # flat roof with a deep rounded edge, a flue, the fish
        for e, z0, z1, m in ((0.32, h - 0.02, h + 0.05, C_), (0.36, h + 0.05, h + 0.15, T_), (0.32, h + 0.15, h + 0.20, C_)):
            R = [(-w / 2 - e, d + e)] + [(-w / 2 + c - (c + e) * math.cos(a), c - (c + e) * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)] + [(w / 2 - c + (c + e) * math.sin(a), c - (c + e) * math.cos(a)) for a in np.linspace(0, math.pi / 2, 7)] + [(w / 2 + e, d + e)]
            for p, q in zip(R, R[1:] + R[:1]):
                add(m, quad((*p, z0), (*q, z0), (*q, z1), (*p, z1)))
            add("Zinc" if z1 > h + 0.18 else m, ([(*p, z1) for p in R], [tuple(range(len(R)))]), ([(*p, z0) for p in R], [tuple(range(len(R)))[::-1]]))
        add("Zinc", rod([(1.5, 1.8, h + 0.1), (1.5, 1.8, h + 1.5)], 0.13, 12), turned([(0.13, 0.0), (0.24, 0.10), (0.24, 0.12), (0.02, 0.26)], (1.5, 1.8, h + 1.58), 12), *[rod([(1.5 + 0.13 * math.cos(a), 1.8 + 0.13 * math.sin(a), h + 1.45), (1.5 + 0.13 * math.cos(a), 1.8 + 0.13 * math.sin(a), h + 1.62)], 0.012, 4) for a in (0, 2.1, 4.2)])
        W.sign("plaice", 0, -0.045, 2.16, 2.62, 2.62 * 158 / 900, 0, 0.03, T_)
        for s in (-1, 1):
            W.sign("fry", s * (w / 2 + 0.03), 1.55, 2.16, 0.96, 0.36, 90 if s > 0 else -90, 0.02, "paint:red")
        W.sign("menu", -1.32, -0.03, 1.08, 0.62, 0.96, 0, 0.02, T_); W.sign("shut", 0.0, -0.012, 1.42, 0.45, 0.30, 0, 0.004, C_)
        # the fish: a plaice the size of a door, cut out of board and painted by a nephew
        FX_, FZ = 0.0, h + 0.98
        o = [(1.25 * math.cos(a) * (1 + 0.05 * math.cos(2 * a)), 0.60 * math.sin(a) * (1 - 0.10 * math.cos(a))) for a in np.linspace(0.16, 2 * math.pi - 0.16, 30)]
        tail = [(1.22, -0.10), (1.50, -0.14), (1.95, -0.48), (1.84, 0.0), (1.95, 0.48), (1.50, 0.14), (1.22, 0.10)]
        with Q.turn(FX_, 0.55, FZ, 0):
            fin = [(x * 1.10 + 0.02, z * (1.20 + 0.05 * (i % 2))) for i, (x, z) in enumerate(o)]
            for poly, y0, y1, m in ((fin, -0.020, 0.020, "paint:burgundy"), (o, -0.045, 0.045, "paint:brown"), (tail, -0.030, 0.030, "paint:burgundy")):
                k = len(poly)
                add(m, ([(x, y0, z) for x, z in poly], F._tess(poly) if m == "paint:burgundy" else [tuple(range(k))]), ([(x, y1, z) for x, z in poly], [q[::-1] for q in (F._tess(poly) if m == "paint:burgundy" else [tuple(range(k))])]), ([(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly], [((i + 1) % k, i, i + k, (i + 1) % k + k) for i in range(k)]))
            for y, s in ((-0.046, 1), (0.046, -1)):
                D = lambda x, z, r, m: add(m, ([(x + s * r * math.cos(a), y - s * 0.003, z + r * math.sin(a)) for a in np.linspace(0, 6.283, 14, endpoint=False)], [tuple(range(14))]))
                for x, z, r in ((-0.45, 0.24, 0.09), (0.1, -0.22, 0.11), (0.35, 0.2, 0.08), (0.7, -0.05, 0.09), (-0.2, -0.05, 0.06), (0.05, 0.36, 0.06), (-0.5, -0.27, 0.06)):
                    D(x, z, r, "cell:c_float")
                D(-0.88, 0.17, 0.10, "paint:white"); D(-0.86, 0.0, 0.085, "paint:white")
                y -= s * 0.003; D(-0.90, 0.17, 0.045, DARK); D(-0.88, 0.0, 0.04, DARK); y += s * 0.003
                add(DARK, rod([(-1.22, y, -0.10), (-1.10, y, -0.20), (-0.94, y, -0.24)], 0.012, 4))
            for x in (-0.6, 0.6):
                add(IRON, bar((x, 0.0, -0.78), (x, 0.0, -0.45), 0.05), bar((x, 0.65, -0.78), (x, 0.05, 0.1), 0.03))
        lit(0, -1.3, h + 0.45, 60, 2700, 0.2)
        for x in (-1.0, 1.0):                            # two swan necks over the name
            add(IRON, rod([(x, -0.36, h + 0.10), (x, -0.62, h + 0.30), (x, -0.80, h + 0.22), (x, -0.80, h + 0.12)], 0.013, 5), turned([(0.12, 0.0), (0.09, 0.05), (0.02, 0.10)], (x, -0.80, h + 0.03), 12)); add("Deck lamp", turned([(0.0001, -0.02), (0.04, 0.0), (0.03, 0.04)], (x, -0.80, h + 0.03), 8))
        p = Q.m @ np.array((0, -0.80, h, 1.0)); light("area", tuple(p[:3]), 2600, 55, "night", 2.2, aim=(p[0], p[1] - 0.95, 1.9), size_y=0.1).visible_camera = False
        with Q.near(45):                                 # gas bottles, a mop, a bucket, the bird's share
            for x in (-0.95, -1.35):
                add("paint:orange", turned([(0.0001, 0), (0.15, 0.0), (0.155, 0.05), (0.155, 0.75), (0.09, 0.9), (0.04, 0.92), (0.04, 1.0), (0.0001, 1.01)], (x, d + 0.25, 0.0), 12))


kiosk()
W.pile_lamp(53.0, -27.45, h=3.4, power=120, yaw=180 - 25)
with near(80), at(56.8, -26.5, G, -8):
    S.crates(6, 9)
W.fish_boxes(55.2, -26.9, G, (3, 4), 21); W.buoy_big(58.7, -26.9, G, 0.34, "paint:red"); W.buoy_big(59.3, -26.5, G, 0.28); W.traps(60.9, -26.55, G, 3, 14, 90)
with Q.near(45):
    W.coil(57.9, -26.2, G, 0.28, 10)
with Q.turn(57.0, -29.0, SEA, -2):
    W.dinghy("paint:green")
W.line((55.45, -28.8, SEA + 0.5), (54.6, -27.42, TOP + 0.36), 0.05, 0.010, 0.15)

# ================================================================ boats on their lines, and what winks out there
with Q.turn(8.4, -29.80, SEA, 181.2):
    ha = W.lobster("paint:green", "n_patience", sides=-1)
WB = lambda x, y, z: tuple((Matrix.Translation((8.4, -29.80, SEA)) @ Matrix.Rotation(math.radians(181.2), 4, "Z") @ Vector((x, y, z)))[:3])
for a, m, d in ((WB(4.48, 0, ha.sheer(0.93) + 0.3), MOOR[1], 0.20), (WB(-4.9, -1.35, 0.92), MOOR[2], 0.14), (WB(-0.6, -1.55, 0.95), (MOOR[1][0] + 0.02, MOOR[1][1]), 0.30)):
    W.line(a, (m[0], m[1], TOP + 0.36), d, 0.016, 0.15)
with Q.near(400):                                         # two more out on their moorings
    with Q.turn(-3.0, -47.0, SEA, 152):
        W.lobster("paint:blue", "n_second", gear=False, reg="r_8")
    with Q.turn(21.0, -56.0, SEA, 160):
        W.lobster("paint:burgundy", "n_patience", gear=False, reg="r_117")
for x, y in ((-3.0, -47.0), (21.0, -56.0)):
    a = math.radians(152 if x < 0 else 160); bx_, by_ = x + 5.5 * math.cos(a), y + 5.5 * math.sin(a)
    W.buoy_big(bx_ + 3.2 * math.cos(a), by_ + 3.2 * math.sin(a), SEA - 0.25, 0.36); W.line((bx_, by_, SEA + 1.8), (bx_ + 3.2 * math.cos(a), by_ + 3.2 * math.sin(a), SEA + 0.45), 0.3)
    mx_ = x - 0.12 * math.cos(a); my_ = y - 0.12 * math.sin(a); add("Deck lamp", turned([(0.0001, -0.07), (0.06, 0), (0.0001, 0.07)], (mx_, my_, SEA + 5.42), 8)); light("point", (mx_, my_, SEA + 5.7), 2700, 40, "night", 0.05)


def dolphin(x, y, m, h=4.2, col=(1.0, 0.045, 0.02)):
    """Three raked piles with a lamp on them: the edge of the channel."""
    with Q.near(400):
        for k in range(3):
            a = k * 2.094 + 0.4; add(TIMBER, rod([(x + 1.1 * math.cos(a), y + 1.1 * math.sin(a), -3), (x + 0.18 * math.cos(a), y + 0.18 * math.sin(a), h - 0.6)], 0.17, 7))
        add(RUST, turned([(0.42, 0), (0.42, 0.28)], (x, y, h - 1.1), 10)); add("paint:white", turned([(0.34, 0), (0.34, 0.08), (0.10, 0.10), (0.09, 0.7), (0.16, 0.72)], (x, y, h - 0.62), 10))
    add(m, turned([(0.14, 0.12), (0.19, 0.18), (0.19, 0.42), (0.0001, 0.50)], (x, y, h - 0.02), 10)); light("point", (x, y, h + 0.8), col, 60, "night", 0.15)


dolphin(-14.5, -66.0, "Red lamp"); dolphin(29.0, -72.0, "Green lamp", col=(0.04, 1.0, 0.35))
W.far_shore(-40, 260, seed=3, lights=46)
for x, y, a, z in ((-4.4, -27.42, 200, TOP + 0.445), (12.9, -27.42, 80, TOP + 0.445), (19.6, -27.25, 95, 5.19), (24.9, -30.9, 40, G + 4.0), (45.1, -27.42, 250, TOP + 0.445), (-60.0, -26.95, 120, G), (-32.9, -26.2, 30, G), (47.7, -28.6, 200, G + 2.75)):
    W.gull(x, y, z, a, sleeps=x in (12.9, 45.1))
W.gull(48.6, -26.4, G, 100); W.gull(49.1, -26.7, G, 170)
for pts in (((-60, -24.0), (-42, -24.0)), ((-20, -24.05), (-14, -24.05)), ((14, -24.05), (24, -24.05)), ((34, -24.05), (46, -24.05))):
    S.puddle_leaves(list(pts), int(pts[0][0]) % 7)
done("Quay")
W.report()

shot("doors", (1.0, -5.2, 1.76), (-1.5, -40, 1.4), 24)
shot("road", (13, -14, 1.6), (-9.5, -27, 3.4), 24)
shot("home", (-7.4, -23.9, 1.76), (-8.6, -27.2, 1.9), 20)
shot("slip", (12.6, -24.6, 1.76), (24, -32, 1.6), 22)
shot("hut", (34.5, -20.5, 1.7), (25, -30, 2.0), 24)
shot("kiosk", (45.0, -21.8, 1.7), (50.2, -29, 2.0), 26)
shot("west", (-34.0, -24.6, 1.76), (-52, -30, 1.8), 22)
shot("nets", (-18.0, -24.4, 1.76), (-29, -32, 1.6), 22)
shot("deck", (-27.6, -33.6, 1.76), (4, -29.5, 0.6), 24)
shot("sea", (2.0, -26.4, 1.76), (6, -60, 1.0), 24)
shot("board", (0.9, -23.6, 1.7), (0.35, -26.5, 1.7), 30)
shot("above", (14, 34, 30), (-2, -34, 0), 24)
shot("over", (-6, -92, 34), (-2, -24, 0), 20)
finish()
