"""The reservoir: everything inside the loop of the hill road. A stepped masonry dam with water coming down it, a promenade round the water,
a gothic valve tower at the end of its footbridge, the keeper's lodge, steps and paths from Upper Street, and the terrace of the public lookout.
  AROUND=1 SAVE=0 SHOT=lookout,dam RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/hill.py"""
import math, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "blender"), str(Path(__file__).resolve().parent)]
from city import *  # noqa
import city as CT, facade as F, street as S, lib
import _hill_kit as H
from _hill_kit import M, Soup, climb, line, beside, band, on_ground, rail, pier, lantern, works

b = block("hill"); lot = b["lot"][0]["poly"]; water = PLAN["water"]; R = random.Random(11)
CX, CY = -8.0, 291.0
oval = lambda a, c, n=96, t0=0, t1=360: [(CX + a * math.cos(math.radians(t)), CY + c * math.sin(math.radians(t))) for t in (np.linspace(t0, t1, n, endpoint=t1 - t0 < 359.9))]
ell = lambda p, t: (CX + 62 * p * math.cos(math.radians(t)), CY + 24 * p * math.sin(math.radians(t)))
TOP = 9.16                                                         # the promenade and the crest of the dam
rim_in, rim_out = oval(56.0, 19.0), oval(56.55, 19.55)
EYE = Vector((-94, 387.3, 20.1))                                    # the driver, on the first evening


def open_view(x, y, top, slack=0.0):
    """Would something this high stand in the first picture of the game?"""
    d = math.dist((x, y), EYE[:2]); a = math.degrees(math.atan2(y - EYE.y, x - EYE.x))
    if a > -27 or a < -176:
        return True
    return top < EYE.z - 0.052 * d + slack


# ---------------------------------------------------------------- where people walk
ring = oval(57.95, 21.1)                                           # middle of the promenade
P_west = line([(-118, 244.2), (-117.5, 254), (-110, 268), (-100, 282), (-86, 292), (-72, 292.5), (-65.2, 291)], 0.8, 2)
P_up = line([(-66.5, 296), (-73, 303), (-86, 316), (-97, 330), (-104, 344), (-107, 357), (-103, 367.5)], 0.8, 2)
P_north = line([(4, 338.2), (4.5, 331), (-2, 325), (-7, 319), (-8, 312)], 0.8, 2)
P_east = line([(49.5, 291), (62, 292), (82, 298), (102, 310), (120, 321), (134, 331), (140.5, 337.5)], 0.8, 2)
P_lodge = line([(-12, 249.5), (-22, 248.6), (-34, 248.4), (-39.4, 248.8), (-41.5, 250.95)], 0.8, 2)
T_WALL = line([(-103.4, 369.4), (-104, 365.5), (-101, 361.6), (-95, 359.4), (-86, 358.6), (-77, 359.2), (-70, 361.8), (-66.6, 366.0), (-66.8, 369.6)], 1.5, 2)
terrace = [tuple(q) for q in line([(-100, 378.5), (-103.5, 372), (-104, 366), (-101, 361.6), (-95, 359.4), (-86, 358.6), (-77, 359.2), (-70, 361.8), (-66.5, 366.5), (-67.5, 372), (-73, 376.6), (-86, 379.5), (-100, 378.5)], 1.6, 1)][:-1]
flags = beside(T_WALL, 0.1) + beside(T_WALL, -4.6)[::-1]
way = band(line([(-86.0, 362.4), (-86.0, 371.5), (-87.7, 378.6)], 1.6, 2), 4.4)          # wide enough to drive up: the car stops at (-86, 371) and looks south over the city
def parking(x, y):
    """Where the car comes in and stands, and room to walk round it: nothing may grow or stand here."""
    a, b = np.array((-86.0, 371.0)), np.array((-88.0, 380.6)); q = np.array((x, y)); t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(q - a) < 3.5 or np.linalg.norm(q - a - t * (b - a)) < 2.6
_clump = H.clump
def _only_bushes(x, y, kind="bracken", *a, **k):
    """Grass is not modelled here: city/sow.py puts it into the finished mesh, in the light of the ground it stands on."""
    return None if kind in ("long", "turf") or parking(x, y) else _clump(x, y, kind, *a, **k)
H.clump = _only_bushes
court = [(-12.6, 244.0), (-3.4, 244.0), (-3.4, 249.4), (2.6, 251.2), (2.6, 258.2), (-18.6, 258.2), (-18.6, 251.2), (-12.6, 249.4)]
paths = [(P_west, 2.0), (P_up, 1.8), (P_north, 1.9), (P_east, 1.9), (P_lodge, 1.4)]
promenade = oval(60.0, 22.35)
bank = [ell(p, t) for p, ts in ((0.90, range(196, 345, 4)), (1.42, range(344, 195, -4))) for t in ts]
LODGE = (-41.5, 252.0)


def free(x, y, gap=1.0):
    if not H.within([(x, y)], lot)[0]:
        return False
    for o in (terrace, court, bank, promenade):
        if H.within([(x, y)], o)[0] or H.far_from([(x, y)], [o])[0] < gap:
            return False
    if any(min(math.dist((x, y), q) for q in p) < w / 2 + gap for p, w in paths) or max(abs(x - LODGE[0]) / 1.4, abs(y - LODGE[1])) < 5.5 + gap:
        return False
    return H.far_from([(x, y)], H.ROADS)[0] > 1.7 + gap and y > 246.2 + gap


# ---------------------------------------------------------------- trees first: the ground under them is needles
trees = []
for cx, cy, r, n, lo, hi, kind in ((-138, 300, 9, 7, 6, 9, "fir"), (-128, 276, 11, 9, 8, 12, "fir"), (-146, 262, 9, 7, 8, 12, "fir"), (-96, 262, 9, 7, 8, 11, "fir"), (-74, 272, 6, 5, 7, 10, "fir"), (-82, 252, 7, 4, 7, 9, "pine"),
                                   (-117, 318, 9, 6, 4, 7, "fir"), (-88, 303, 6, 4, 4, 7, "fir"), (-128, 340, 6, 5, 3, 5, "pine"),
                                   (72, 262, 9, 7, 8, 12, "fir"), (100, 268, 11, 9, 7, 12, "fir"), (128, 262, 9, 7, 7, 11, "fir"), (148, 284, 9, 8, 8, 12, "fir"), (120, 296, 9, 7, 7, 11, "fir"),
                                   (92, 326, 10, 9, 7, 11, "fir"), (60, 324, 8, 6, 6, 9, "fir"), (148, 318, 8, 7, 7, 11, "fir"), (30, 328, 6, 4, 6, 8, "pine"), (-26, 333, 6, 4, 5, 7, "pine"), (46, 254, 6, 4, 6, 8, "pine"), (70, 280, 5, 3, 6, 8, "pine"), (-54, 330, 8, 5, 3.5, 5.5, "fir")):
    for _ in range(n * 6):
        if n <= 0:
            break
        a, d = R.uniform(0, 6.28), r * math.sqrt(R.random()); x, y, h = cx + d * math.cos(a), cy + d * math.sin(a) * 0.8, R.uniform(lo, hi)
        while h > 2.6 and not open_view(x, y, height(x, y) + h):
            h -= 0.5
        if h > 2.6 and free(x, y, 1.6) and all(math.dist((x, y), t[:2]) > 2.5 for t in trees):
            trees.append((x, y, h, kind)); n -= 1
T = np.array([t[:2] for t in trees])


def soft(cen, near_, names):
    d = np.min(np.linalg.norm(cen[:, None] - T[None], axis=2), 1); w = np.array([H.noise(x, y, 2.4, 4) + 0.9 * H.noise(x, y, 0.8, 5) for x, y in cen])
    names[d < 2.1 + 0.9 * w] = "Leaf litter"


def sunk(P):
    """Under the dam the ground lies lower, so that no grass comes through the stone."""
    p = np.hypot((P[:, 0] - CX) / 62, (P[:, 1] - CY) / 24); t = np.degrees(np.arctan2((P[:, 1] - CY) / 24, (P[:, 0] - CX) / 62)) % 360
    k = np.clip((p - 0.965) / 0.03, 0, 1) * np.clip((1.40 - p) / 0.04, 0, 1) * np.clip((t - 200) / 8, 0, 1) * np.clip((340 - t) / 8, 0, 1)
    return -0.75 * k - 0.5 * k * (np.abs(P[:, 0] - CX) < 7.2)


promenade_ = [("Path gravel", promenade, -0.01)]
H.terrain(lot, [rim_out], [("Paving", flags, 0.0), ("Paving", way, -0.005), ("Paving", court, 0.0)] + promenade_ + [("Path gravel", band(p, w), -0.015) for p, w in paths], soft=soft, lift=lambda P: sunk(P) + H.bench(P, lot, paths[:4]), step=4.4, near=(T, 1.2, 4.0))

s = Soup(4)
n = sum(H.steps(s, p, w + 0.25) for p, w in paths[:4]); print("steps on the paths", n)
works(s.flush("Path steps"))

# ---------------------------------------------------------------- the water and its rim
g = []
for q in np.linspace(0, 1, 13):
    g.append([(CX + 56.02 * q * math.cos(a), CY + 19.02 * q * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 56, endpoint=False)])
v = [(x, y, 8.2 + (0.010 * H.noise(x, y, 1.9) if 0 < j < 12 else 0)) for j, r in enumerate(g) for x, y in r]
f = [(j * 56 + i, (j + 1) * 56 + i, (j + 1) * 56 + (i + 1) % 56, j * 56 + (i + 1) % 56) for j in range(12) for i in range(56)]
f = [q for q in f if len({tuple(np.round(v[k][:2], 4)) for k in q}) > 2]
o = mesh(v, f, M("Reservoir water"), "Reservoir", smooth=180); o["own"] = False
s = Soup(5)
r3 = [(x, y, TOP) for x, y in rim_out[::-1]]                        # walked clockwise, so that out is toward the water
s.run("Dam stone", r3, [(0.56, -2.4), (0.55, 0.0)], closed=True, caps=False, keep=True)
s.run("Dressed stone", r3, [(0.60, -0.02), (0.60, 0.10), (0.56, 0.14), (0.02, 0.14), (-0.02, 0.10), (-0.02, -0.12)], closed=True, caps=False)
gap = [q for q in oval(56.42, 19.42, 160, 273.0, 627.0)]
rail(s, gap, 1.0, 2.6, z=lambda x, y: TOP + 0.13)

# ---------------------------------------------------------------- the dam: courses like giant's steps, following the bank down
ts = np.arange(194, 347, 2.8)


def front(T_, t):
    p = 0.955
    while p < 1.5:
        x, y = ell(p, t)
        if height(x, y) + G < T_ - 0.72:
            return p
        p += 0.006
    return None


def courses(keep):
    for k in range(9):
        T_ = TOP - 0.95 * k; run = []; last = None
        for t in list(ts) + [None]:
            p = front(T_, t) if t is not None else None; q = ell(p, t) if p else None
            if q and keep(q[0]) and T_ > 0.9:
                if last and not run:
                    run.append((CX + 6.5 * math.copysign(1, q[0] - CX), last[1] + (q[1] - last[1]) * 0.5, T_))
                run.append((*q, T_)); last = q
                continue
            if run and q and T_ > 0.9:
                run.append((CX + 6.5 * math.copysign(1, run[-1][0] - CX), (q[1] + run[-1][1]) / 2, T_))
            last = q
            if len(run) > 3:
                yield k, run
            run = []


for side in (-1, 1):
    for k, run in courses(lambda x: (x - CX) * side > 6.6):
        s.run("Dam stone", run, [(0, -1.4), (0, -0.09), (-0.03, -0.03), (-0.10, 0), (-2.6, 0), (-2.6, -1.0)], keep=True)
        if k:
            s.run("Dressed stone", run, [(0.0, -0.10), (0.045, -0.09), (0.045, -0.02), (0.02, 0.012), (-0.34, 0.012)], caps=False)
# the spillway: smaller steps between two climbing walls, water sliding over them
def slope_y(z):
    y = 269.0
    while height(CX, y) + G > z and y > 252:
        y -= 0.05
    return y


ys = [(slope_y(z - 0.42), z) for z in np.arange(7.7, 0.95, -0.62)]
for i, (y, z) in enumerate(ys):
    y1 = ys[i + 1][0] if i + 1 < len(ys) else y - 0.8
    s.box("Dam stone", CX - 3.45, CX + 3.45, y, y + 2.4, z - 1.2, z, "bk")
q = [(ys[0][0] + 0.9, ys[0][1] + 0.05)]
for y, z in ys:
    q += [(y + 0.10, z + 0.045), (y - 0.06, z - 0.03), (y - 0.13, z - 0.30), (y - 0.17, z - 0.60)]
q.append((ys[-1][0] - 0.30, 0.74))
run_ = np.concatenate([[0], np.cumsum([math.dist(a, c) for a, c in zip(q, q[1:])])]); u0, v0, u1, v1 = H.CELL["foam"]
for i in range(len(q) - 1):
    for j in range(3):
        xa, xb = CX - 3.3 + 2.2 * j, CX - 3.3 + 2.2 * (j + 1); a0, a1 = (run_[i] % 3.6) / 3.6, 0; a1 = min(1, a0 + (run_[i + 1] - run_[i]) / 3.6); w = 0.02 * math.sin(i * 1.7 + j)
        vv = lambda e: v1 - (v1 - v0) * e; uu = (u0, u1) if j % 2 else (u1, u0)
        s.add("Hill signs", [(xa, q[i + 1][0], q[i + 1][1]), (xb, q[i + 1][0], q[i + 1][1]), (xb, q[i][0], q[i][1]), (xa, q[i][0], q[i][1])], ((0, 1, 2, 3),), uv=((uu[0], vv(a1)), (uu[1], vv(a1)), (uu[1], vv(a0)), (uu[0], vv(a0))))
# where the water comes out: a wall under the promenade with three arches
y0 = slope_y(TOP - 0.55) - 0.25; holes = [(CX + d - 0.85, CX + d + 0.85, 7.35, 8.15, 0.45) for d in (-2.2, 0, 2.2)]
s.wall("Dam stone", CX - 4.05, CX + 4.05, 6.6, TOP, holes, y0)              # only between the stairs: they climb past it to the promenade
for a, c, z0, z1, e in holes:
    s.reveal("Dam stone", F._outline(a, c, z0, z1 + e, e), y0, y0 + 1.1); s.box("Paint dark", a, c, y0 + 1.1, y0 + 1.15, z0, z1 + e, "klrtb")
    s.arch("Dressed stone", F._over(a, c, z1 + e, e), 0.22, y0 - 0.05, y0 + 0.02)
s.box("Dressed stone", CX - 4.05, CX + 4.05, y0 - 0.07, 269.3, TOP - 0.13, TOP + 0.005, "bk")
for d in (-1, 1):                                                   # stairs beside the water
    for off, w in ((3.8, 0.62), (6.55, 0.62)):
        x = CX + d * off; p = line([(x, y0 + 0.25), (x, 257.4)], 1.0); climb(s, p, 1.0, w, "Dam stone", over=0.07, ch=0.14, deep=1.6)
        pier(s, x, 257.0, height(x, 257.0) + G, 0.86, 1.45, ball=True)
    p = line([(CX + d * 5.17, 256.6), (CX + d * 5.17, 269.2)], 0.25); print("stairs", H.steps(s, p, 2.15, rise=0.165))
    for y in np.arange(266.6, 269.7, 0.62):                          # the last few paces are flags laid to the slope
        x = CX + d * 5.17; za, zb = (height(x, e) + G + 0.03 for e in (y, y + 0.605)); xa, xb = x - 1.07, x + 1.07
        s.quad("Dressed stone", (xa, y, za), (xb, y, za), (xb, y + 0.605, zb), (xa, y + 0.605, zb)); s.quad("Dressed stone", (xa, y, za - 0.3), (xb, y, za - 0.3), (xb, y, za), (xa, y, za))
works(s.flush("Dam"))
s = Soup(6)
para = [ell(0.945, t) for t in np.arange(192, 349, 1.6)]
pieces = [[q for q in para if q[0] < CX - 6.3], [q for q in para if abs(q[0] - CX) < 4.0], [q for q in para if q[0] > CX + 6.3]]
for i, p in enumerate(pieces):
    if i == 1:
        p = [(CX - 4.0, para[len(para) // 2][1])] + p + [(CX + 4.0, para[len(para) // 2][1])]
    climb(s, p, 0.92, 0.40, "Dam stone", z=lambda x, y: TOP, deep=0.5, over=0.06, ch=0.13)
    for q in (p[0], p[-1]):
        pier(s, *q, TOP, 0.62, 1.2, ball=i == 1)
    if i != 1:
        for q in p[6:-6:7]:
            pier(s, *q, TOP, 0.52, 1.02)
# the basin: no wider than the water, for the stairs come down on either side of it
pool = [(CX + 3.55 * math.cos(a), 257.0 + 4.6 * math.sin(a)) for a in np.linspace(math.pi * 1.02, math.pi * 1.98, 15)]
climb(s, pool, 0.55, 0.46, "Dam stone", over=0.08, ch=0.13)
z = 0.78; s.add("Reservoir water", [(x, y, z) for x, y in pool] + [(CX, 257.6, z)], [(i, i + 1, len(pool), -1) for i in range(len(pool) - 1)])
s.add("Reservoir water", [(CX - 3.5, 256.9, z), (CX + 3.5, 256.9, z), (CX + 3.5, 258.6, z), (CX - 3.5, 258.6, z)], ((0, 1, 2, 3),))
for d in (-1, 1):                                                   # floods let into the basin's edge
    x, y = CX + d * 2.0, 253.2
    s.box("Iron", x - 0.16, x + 0.16, y - 0.12, y + 0.12, 0.8, 1.06, "b")
    light("spot", (x, y + 0.3, 1.15), (0.80, 0.93, 1.0), 900, "night", 0.12, aim=(CX + d * 1.0, 264.5, 5.6), angle=74, blend=0.9, name="Flood")
glow("Cold flood", (0.80, 0.93, 1.0), 12, "night")
for d in (-1, 1):
    x, y = CX + d * 2.0, 253.32; s.add("Cold flood", [(x - 0.12, y + 0.004, 0.84), (x + 0.12, y + 0.004, 0.84), (x + 0.12, y + 0.004, 1.02), (x - 0.12, y + 0.004, 1.02)], ((1, 0, 3, 2),))

# ---------------------------------------------------------------- the valve tower
TX, TY = CX, 283.0
s8 = lambda r, a0=22.5: [(r * math.cos(math.radians(a0 + 45 * i)), r * math.sin(math.radians(a0 + 45 * i))) for i in range(8)]
with s.turn(TX, TY, 0):
    def ring8(m, prof):
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for i in range(8):
                (c0, s0), (c1, s1) = ((math.cos(q), math.sin(q)) for q in (math.radians(22.5 + 45 * i), math.radians(67.5 + 45 * i)))
                s.quad(m, (r0 * c0, r0 * s0, z0), (r0 * c1, r0 * s1, z0), (r1 * c1, r1 * s1, z1), (r1 * c0, r1 * s0, z1))
    ring8("Dam stone", [(3.15, 4.0), (2.85, 8.95)]); ring8("Dressed stone", [(2.95, 8.95), (3.35, 9.0), (3.35, 9.14), (3.30, 9.17), (2.0, 9.17)])
    W = 2.35; face = 2 * W * math.sin(math.radians(22.5)); flat_ = W * math.cos(math.radians(22.5))
    for i in range(8):
        a = 45 * i                                                 # face i looks along a - 90
        with s.turn(0, 0, 0, a):
            with s.turn(0, -flat_, 0):
                h2 = face / 2
                if i == 0:                                          # the door, on the footbridge's side
                    s.wall("Dam stone", -h2, h2, 9.17, 16.6, [(-0.55, 0.55, 9.17, 10.9, 0.62), (-0.24, 0.24, 13.2, 14.9, 0.42)])
                    s.reveal("Dressed stone", F._outline(-0.55, 0.55, 9.17, 11.52, 0.62), 0, 0.3); s.flat("Old timber", F._outline(-0.55, 0.55, 9.17, 11.52, 0.62), 0.22, turn=1)
                    s.arch("Dressed stone", F._over(-0.55, 0.55, 11.52, 0.62), 0.2, -0.09, 0.02)
                    for zz in (9.75, 10.7): s.box("Ironwork", -0.5, 0.28, 0.19, 0.225, zz, zz + 0.07, "k")
                    s.lathe("Ironwork", 0.36, 0.18, [(0.0, 10.25), (0.05, 10.27), (0.05, 10.33), (0.0, 10.35)], 7)
                    wins = [(13.2, 14.9, 0)]
                else:
                    s.wall("Dam stone", -h2, h2, 9.17, 16.6, [(-0.24, 0.24, 10.3, 11.6, 0.42), (-0.24, 0.24, 13.2, 14.9, 0.42)]); wins = [(10.3, 11.6, 1), (13.2, 14.9, 0)]
                for z0, z1, low in wins:
                    o_ = F._outline(-0.24, 0.24, z0, z1 + 0.42, 0.42); s.reveal("Dressed stone", o_, 0, 0.28); lit = i in (1, 2, 4, 6, 7) and not low
                    s.flat("Lit room" if lit else "Paint dark", o_, 0.27); s.arch("Dressed stone", F._over(-0.24, 0.24, z1 + 0.42, 0.42), 0.13, -0.07, 0.02)
                    s.block("Dressed stone", -0.36, 0.36, -0.09, 0.02, z0 - 0.12, z0, 0.02)
                    s.box("Ironwork", -0.016, 0.016, 0.20, 0.225, z0, z1 + 0.36, "ktb")
                    for zz in np.arange(z0 + 0.35, z1 + 0.1, 0.38): s.box("Ironwork", -0.24, 0.24, 0.20, 0.225, zz, zz + 0.025, "k")
                for x in (-h2, h2):                                 # half of each corner buttress
                    s.block("Dressed stone", *sorted((x, x * 0.76)), -0.16, 0.02, 9.17, 12.2, 0.03); s.block("Dressed stone", *sorted((x, x * 0.80)), -0.08, 0.02, 12.2, 15.7, 0.03)
                    s.add("Dressed stone", [(min(x, x * .76), -0.16, 12.17), (max(x, x * .76), -0.16, 12.17), (max(x, x * .76), -0.05, 12.62), (min(x, x * .76), -0.05, 12.62)], ((0, 1, 2, 3),))
                for zz in (12.55, 15.6): s.block("Dressed stone", -h2 - 0.03, h2 + 0.03, -0.1, 0.02, zz, zz + 0.14, 0.03)
                for x in np.linspace(-h2 + 0.15, h2 - 0.15, 5): s.block("Dressed stone", x - 0.09, x + 0.09, -0.30, 0.02, 16.1, 16.5, 0.05)          # corbels
                j = h2 + 0.17; s.block("Dressed stone", -j, j, -0.40, 0.1, 16.5, 16.72, 0.03); s.box("Dam stone", -j, j, -0.36, -0.10, 16.72, 17.15, "b"); 
                for x in (-j + 0.24, 0, j - 0.24): s.box("Dam stone", x - 0.24, x + 0.24, -0.36, -0.10, 17.15, 17.62, "b"); s.block("Dressed stone", x - 0.28, x + 0.28, -0.40, -0.06, 17.60, 17.70, 0.02)
                e = 1.80 / flat_; u = flat_ - 1.62                   # the spire, behind the battlements
                s.quad("Slate", (-h2 * 0.76, u, 16.9), (h2 * 0.76, u, 16.9), (0.035, flat_ - 0.03, 22.6), (-0.035, flat_ - 0.03, 22.6))
                s.box("Dam stone", -h2 * 0.74, h2 * 0.74, u + 0.02, u + 0.05, 16.5, 17.0, "ktblr"); s.box("Slate", -h2, h2, 0, 1.0, 16.68, 16.74, "b")
                if i in (0, 2, 4, 6):
                    s.prism("Slate", [(-0.30, 18.0), (0.30, 18.0), (0, 18.9)], u + 0.30, u + 0.95); s.flat("Lit room" if i in (2, 4) else "Paint dark", [(-0.14, 18.05), (0.14, 18.05), (0, 18.5)], u + 0.28)
    s.lathe("Verdigris", 0, 0, [(0.10, 22.4), (0.12, 22.6), (0.05, 22.75), (0.13, 22.95), (0.05, 23.12), (0.02, 23.2), (0.012, 24.3)], 8)
    for a, l in ((0.4, 0.34), (0.4 + math.pi / 2, 0.26)): s.tube("Verdigris", [(-l * math.cos(a), -l * math.sin(a), 23.55), (l * math.cos(a), l * math.sin(a), 23.55)], 0.012, 4)
    s.prism("Verdigris", [(-0.42, 23.95), (0.05, 23.99), (0.42, 23.86), (0.42, 24.12), (0.05, 24.05), (-0.42, 24.08)], -0.008, 0.008, ends=2)
    F.porch(s, 0.0, 12.0, -flat_ - 0.02, 0.45, 0, False)
light("point", (TX, TY - 2.75, 11.95), kelvin(2300), 160, "night", 0.09, name="Tower door")
# the footbridge: iron arches, a plank deck
yb, ye = 271.35, 280.45
s.box("Old timber", CX - 0.95, CX + 0.95, yb, ye, TOP - 0.02, TOP + 0.05, "", turn=0)
for d in (-1, 1):
    x = CX + d * 0.98; q = np.linspace(0, 1, 13); arch_ = [(x, yb + (ye - yb) * t, 7.75 + 1.05 * 4 * t * (1 - t)) for t in q]
    s.tube("Ironwork", arch_, 0.06, 5); s.box("Ironwork", x - 0.05, x + 0.05, yb, ye, TOP - 0.24, TOP - 0.02, "")
    for t in q[1:-1]: s.tube("Ironwork", [(x, yb + (ye - yb) * t, 7.75 + 4.2 * t * (1 - t)), (x, yb + (ye - yb) * t, TOP - 0.2)], 0.022, 4)
    rail(s, [(CX + d * 0.90, yb + 0.1), (CX + d * 0.90, ye - 0.05)], 1.02, 1.5, z=lambda x, y: TOP + 0.05)
gal = [(TX + 3.1 * math.cos(math.radians(a)), TY + 3.1 * math.sin(math.radians(a))) for a in np.linspace(-90 + 22.5, 270 - 22.5, 8)]
rail(s, gal, 1.02, 1.3, z=lambda x, y: TOP)
deck([(CX - 0.95, yb - 0.5), (CX + 0.95, yb - 0.5), (CX + 0.95, TY - 2.8)] + [(TX + 3.3 * math.cos(a), TY + 3.3 * math.sin(a)) for a in np.linspace(-1.1, math.pi + 1.1, 14)] + [(CX - 0.95, TY - 2.8)])
s.picture("fir", (TX + 2.96, TY - 1.1, 7.4), (TX + 2.96, TY - 0.7, 7.4), (TX + 2.92, TY - 0.7, 9.0), (TX + 2.92, TY - 1.1, 9.0))
works(s.flush("Valve tower"))

# ---------------------------------------------------------------- the keeper's lodge
s = Soup(9); LX, LY = LODGE; LZ = 0.42
with s.turn(LX, LY, LZ):
    w, d, e, rise = 9.0, 5.6, 3.0, 3.9; x0, x1 = -w / 2, w / 2; y0_, y1_ = 0.0, d
    fr = [(-3.0, -1.6, 0.85, 2.35, 0.35), (1.7, 3.1, 0.85, 2.35, 0.35), (-0.55, 0.55, 0.0, 2.3, 0.45)]
    s.wall("Rubble wall", x0, x1, -0.9, e, fr)
    for yaw_, L, cx_, cy_ in ((90, d, x1, y0_), (180, w, x1, y1_), (270, d, x0, y1_)):
        with s.turn(cx_, cy_, 0, yaw_):
            hh = [(1.9, 3.5, 0.85, 2.35, 0.35)] if yaw_ != 180 else [(1.4, 2.6, 0.9, 2.3, 0.3), (6.2, 7.4, 0.9, 2.3, 0.3)]
            s.wall("Rubble wall", 0, L, -0.9, e, hh)
            if yaw_ != 180:
                s.flat("Rubble wall", [(0, e), (L, e), (L / 2, e + rise)], 0.0)
                for zz in (3.7,): s.flat("Paint dark", F._outline(L / 2 - 0.3, L / 2 + 0.3, zz, zz + 1.25, 0.4), -0.012); s.arch("Dressed stone", F._over(L / 2 - 0.3, L / 2 + 0.3, zz + 1.25, 0.4), 0.16, -0.08, 0.02)
                for a, c in (((-0.35, e - 0.55), (L / 2, e + rise + 0.05)), ((L + 0.35, e - 0.55), (L / 2, e + rise + 0.05))):      # barge boards
                    s.prism("Paint cream", [a, c, (c[0], c[1] + 0.26), (a[0], a[1] + 0.26)], -0.34, -0.27, ends=2)
            for q in hh:
                F.window(s, (q[0] + q[1]) / 2, q[2], q[1] - q[0], q[3] - q[2] + q[4], "casement", q[4], "Paint cream", 0, "home", 0.2)
                F._hood(s, (q[0] + q[1]) / 2, q[3] + q[4], q[1] - q[0], q[4]); F._sill(s, (q[0] + q[1]) / 2, q[2], q[1] - q[0])
    for i, q in enumerate(fr[:2]):
        F.window(s, (q[0] + q[1]) / 2, q[2], q[1] - q[0], q[3] - q[2] + q[4], "casement", q[4], "Paint cream", 1.0 if i == 0 else 0, "home", 0.2, dress="curtains" if i == 0 else "closed"); F._hood(s, (q[0] + q[1]) / 2, q[3] + q[4], q[1] - q[0], q[4]); F._sill(s, (q[0] + q[1]) / 2, q[2], q[1] - q[0])
    F.door(s, 0, 1.1, 2.75, 0, "plank", "Paint dark", "Paint cream", 0.24, step=0.0)
    s.block("Dressed stone", -0.9, 0.9, -0.75, 0.2, -0.6, 0.0, 0.03); s.block("Dressed stone", -1.1, 1.1, -1.15, -0.7, -0.6, -0.17, 0.03)
    k = rise / (d / 2)
    for a, c, up in ((-0.42, d / 2, 1), (d + 0.42, d / 2, -1)):
        zl = e - 0.42 * k; v = [(x0 - 0.36, a, zl), (x1 + 0.36, a, zl), (x1 + 0.36, c, e + rise), (x0 - 0.36, c, e + rise)]; v = [(p[0], p[1], p[2] + 0.12) for p in v]
        F._slope(s, "Slate", *(v if up > 0 else [v[1], v[0], v[3], v[2]])); s.box("Ironwork", x0 - 0.3, x1 + 0.3, a - 0.10, a + 0.02, zl + 0.0, zl + 0.10, "")
        s.quad("Old timber", *([v[3], v[2], v[1], v[0]] if up > 0 else [v[0], v[1], v[2], v[3]]))
    s.box("Dressed stone", x0 - 0.36, x1 + 0.36, d / 2 - 0.12, d / 2 + 0.12, e + rise + 0.08, e + rise + 0.2, "")
    F.chimney(s, 2.6, d / 2 + 0.2, e + rise - 0.6, 2.0, 1.0, 0.62, 2, "Rubble wall")
    F.porch(s, 0.95, 2.25, 0.0, 0.3, 90, True); F.downpipe(s, x1 - 0.2, 0, e - 0.6, 0)
    s.picture("lodge", (-1.42, -0.03, 1.62), (-0.76, -0.03, 1.62), (-0.76, -0.03, 1.785), (-1.42, -0.03, 1.785))
works(s.flush("Lodge"))

# ---------------------------------------------------------------- along Upper Street: the Water Board's wall and gates
s = Soup(12); y = 245.35
for a, c in ((-166.0, -119.7), (-116.3, -12.9), (-3.1, 140.0)):
    climb(s, line([(a, y), (c, y)], 3.0), 0.82, 0.36, "Rubble wall", over=0.05, ch=0.12)
    for x in np.arange(a + 0.3, c, 14.0)[1:-1]: pier(s, float(x), y, height(x, y) + G, 0.5, 0.98)
for x, h, ball in ((-119.7, 1.7, False), (-116.3, 1.7, False), (-12.9, 2.5, True), (-10.0, 2.5, True), (-6.0, 2.5, True), (-3.1, 2.5, True)):
    pier(s, x, y, G, 0.72 if ball else 0.56, h, ball=ball)
with s.turn(CX, y, G): F.gate(s, 3.3, 2.3, 0.0, 0.0, "iron", None, 62, False)
for c, o_ in ((-11.45, 0), (-4.55, 8)):
    with s.turn(c, y, G): F.gate(s, 2.1, 2.1, 0.0, 0.0, "iron", None, o_, False)
with s.turn(-118, y, G): F.gate(s, 2.7, 1.5, 0.0, 0.0, "iron", None, 74, False)
H.sign(s, "deep", -66.5, 285.6, 200, 0.6, 0.6, 1.6); H.sign(s, "deep", 3.0, 314.8, 10, 0.6, 0.6, 1.6)
with s.turn(-10.0, y - 0.375, G): s.picture("lodge", (-0.31, 0, 1.35), (0.31, 0, 1.35), (0.31, 0, 1.51), (-0.31, 0, 1.51))
works(s.flush("Street wall"))

# ---------------------------------------------------------------- the terrace of the lookout
s = Soup(14)
low = T_WALL
climb(s, low, 0.62, 0.46, "Dam stone", over=0.07, ch=0.13, deep=1.3)
for q in (low[0], low[-1]): pier(s, *q, height(*q) + G, 0.66, 1.0)
for q in low[5:-5:6]: pier(s, *q, height(*q) + G, 0.60, 0.74)


def telescope(x, y, yaw, tilt=-6):
    """A coin telescope: cast column, yoke, a pressed-steel head with two eyes in front and a slot in its side. It looks along -Y."""
    with s.turn(x, y, height(x, y) + G, yaw):
        s.lathe("Iron", 0, 0, [(0.21, 0), (0.21, 0.04), (0.15, 0.07), (0.075, 0.13), (0.06, 0.3), (0.055, 0.92), (0.085, 0.96), (0.085, 1.0), (0.05, 1.03), (0.05, 1.08)], 12)
        for d in (-1, 1): s.box("Iron", d * 0.15 - 0.012, d * 0.15 + 0.012, -0.035, 0.035, 1.06, 1.36, "")
        s.box("Iron", -0.16, 0.16, -0.04, 0.04, 1.05, 1.08, "")
        a = math.radians(tilt); c_, s_ = math.cos(a), math.sin(a); P = lambda x, y, z: (x, y * c_ - z * s_, 1.36 + y * s_ + z * c_)
        o_ = [(-0.125, -0.06), (-0.10, -0.12), (0.10, -0.12), (0.125, -0.06), (0.125, 0.06), (0.085, 0.13), (-0.085, 0.13), (-0.125, 0.06)]
        for (ya, ka), (yb_, kb) in zip(((0.24, 0.86), (0.20, 1.0), (-0.24, 1.0), (-0.30, 0.9)), ((0.20, 1.0), (-0.24, 1.0), (-0.30, 0.9), (-0.31, 0.86))):
            s.add("Steel", [P(x * ka, ya, z * ka) for x, z in o_] + [P(x * kb, yb_, z * kb) for x, z in o_], [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)])
        for yy, r_ in ((0.24, 0.86), (-0.31, 0.86)): s.add("Steel", [P(x * r_, yy, z * r_) for x, z in o_], [(0, 1, 2, 3), (0, 3, 4, 7), (7, 4, 5, 6)])
        for d in (-0.052, 0.052):
            s.tube("Paint dark", [P(d, -0.29, 0.01), P(d, -0.36, 0.01)], 0.045, 10, caps=True); s.tube("Paint dark", [P(d * 0.62, 0.23, 0.01), P(d * 0.62, 0.30, 0.01)], 0.026, 8, caps=True)
        s.picture("hours", P(0.128, -0.06, -0.055), P(0.128, 0.06, -0.055), P(0.128, 0.06, 0.055), P(0.128, -0.06, 0.055))


for x, y, a in ((-98.6, 362.6, -26), (-90.6, 360.4, -6), (-73.2, 362.0, 24)): telescope(x, y, a)
x, y = -82.0, 360.5; z = height(x, y) + G                          # the brass table that names what can be seen
with s.turn(x, y, z, 2):
    for d in (-0.62, 0.62): s.block("Dam stone", d - 0.13, d + 0.13, -0.16, 0.18, -0.2, 0.90, 0.02)
    s.prism("Dressed stone", [(-0.30, 0.86), (0.34, 1.05), (0.34, 1.13), (-0.30, 0.94)], -0.95, 0.95, axis="x", ends=2)
    s.picture("view", (0.88, 0.32, 1.137), (-0.88, 0.32, 1.137), (-0.88, -0.27, 0.962), (0.88, -0.27, 0.962))
works(s.flush("Terrace"))
for x, y, a in ((-100.2, 366.2, -50), (-70.6, 365.4, 48), (-94.5, 364.5, -4), (-78.0, 364.5, 5)):
    with at(x, y, height(x, y) + G, a): works(S.bench(1.8, True, None, int(-x) % 5))
with at(-68.4, 368.9, height(-68.4, 368.9) + G, 70): works(S.bin_cast())
lantern(-103.6, 370.6, 90); lantern(-67.0, 371.0, 270)
lantern(-14.6, 246.6, 0); lantern(-1.4, 246.6, 0); lantern(CX - 9.5, 269.3, 0, TOP); lantern(CX + 9.5, 269.3, 180, TOP); lantern(-65.4, 294.4, 90, height(-65.4, 294.4) + G); lantern(-11.2, 315.2, 0); lantern(6.4, 336.0, 180); lantern(-104.6, 279.8, 90); lantern(-101.4, 341.0, 90); lantern(92, 302.0, 0)

# ---------------------------------------------------------------- barriers where the road would throw you down the hill
s = Soup(16); edge = [tuple(q) for q in lot]
def along(x0, y0, x1, y1, pad=0.55):
    """The lot's own rim between two places, moved in from the pavement."""
    i, j = (min(range(len(edge)), key=lambda k: math.dist(edge[k], q)) for q in ((x0, y0), (x1, y1))); p = edge[i:j + 1] if i < j else edge[j:i + 1]
    c = np.mean(lot, 0); q = beside(p, pad); return q if H.within([q[len(q) // 2]], lot)[0] else beside(p, -pad)


for a in ((-161.9, 277.7, -127.5, 360.5), (170.2, 302.5, 118.0, 342.1), (102.8, 342.7, 20.3, 336.2), (-12.6, 342.0, -42.5, 356.2)):
    p = along(*a); inw = 1 if H.within([beside(p, 2)[len(p) // 2]], lot)[0] else -1
    parts, cur = [], []
    for q in line(p, 2.0):
        ok = all(min(math.dist(q, z) for z in pp) > 1.9 for pp, _ in paths)
        if ok: cur.append(q)
        elif cur: parts.append(cur); cur = []
    parts.append(cur)
    for q in parts:
        if len(q) > 5: H.barrier(s, q, -inw)
s.flush("Barrier")

# ---------------------------------------------------------------- what grows
for i, (x, y, h, kind) in enumerate(trees):
    H.fir(x, y, h, i) if kind == "fir" else H.pine(x, y, h, i, 0.0)
for x, y, h, k in ((-31, 250, 8.5, 1), (17, 252, 9.0, 2), (-60, 262, 8.0, 3)):
    with at(x, y, height(x, y) + G, R.uniform(0, 360)):
        for o in S.tree("bare", h, k): o["reach"] = min(o.get("reach", 1e9), 110.0)
n = 0
for _ in range(2600):
    x, y = R.uniform(-168, 172), R.uniform(247, 378); d = H.far_from([(x, y)], H.ROADS)[0]
    if n > 520 or not free(x, y, 0.5) or R.random() > (1.0 if d < 16 else 0.40):
        continue
    t = np.min(np.linalg.norm(T - (x, y), axis=1)); q = H.noise(x, y, 14, 6)
    if t < 1.3: continue
    kind = "gorse" if q > 0.34 and d > 5 and open_view(x, y, height(x, y) + 1.6, 0.4) else "bracken" if q > -0.02 or t < 4 else "long"
    H.clump(x, y, kind, reach=60 if kind == "long" else 95); n += 1
    for _ in range(R.randrange(1, 4) if kind != "gorse" else 1):
        x2, y2 = x + R.gauss(0, 1.1), y + R.gauss(0, 1.1)
        if free(x2, y2, 0.4): H.clump(x2, y2, kind, 0.85, reach=60 if kind == "long" else 80); n += 1
for i in range(230):                                                 # tufts at the edge of what is walked on
    if i < 90:
        x, y = R.uniform(-108, -64), R.uniform(362, 381)
        if H.within([(x, y)], flags)[0] or H.within([(x, y)], way)[0] or not H.within([(x, y)], lot)[0] or H.far_from([(x, y)], H.ROADS)[0] < 1.9: continue
        H.clump(x, y, "long", R.uniform(0.35, 0.55), reach=45)
    else:
        q, w = R.choice(paths); a = R.choice(q[2:-2]); x, y = a[0] + R.choice((-1, 1)) * R.uniform(w / 2 + 0.25, w / 2 + 0.9), a[1] + R.uniform(-0.3, 0.3)
        if min(math.dist((x, y), z) for z in q) > w / 2 + 0.2 and H.far_from([(x, y)], H.ROADS)[0] > 1.8 and y > 246 and not H.within([(x, y)], promenade)[0]: H.clump(x, y, "long", R.uniform(0.5, 0.85), reach=45)
G2 = __import__("random").Random(77); n = 0                          # its own dice, so that everything after it stays where it was
def bare(x, y, gap):
    return H.within([(x, y)], lot)[0] and (free(x, y, gap) or H.within([(x, y)], terrace)[0] and H.far_from([(x, y)], [low])[0] > 0.6 and math.dist((x, y), (-86, 362.5)) > 2) and not H.within([(x, y)], flags)[0] and not H.within([(x, y)], way)[0] and H.far_from([(x, y)], H.ROADS)[0] > 1.9
def tussock(x, y, k, reach, kind="long", gap=0.35):
    if not bare(x, y, gap): return 0
    H.clump(x, y, kind, k, reach=reach); return 1
for x, y in T:                                                       # grass grows into the needles from all sides
    for _ in range(13):
        a, d = G2.uniform(0, 6.28), G2.uniform(1.7, 3.3); n += tussock(x + d * math.cos(a), y + d * math.sin(a), G2.uniform(0.4, 0.75), 45)
for _ in range(2300):                                                # wet grass left to stand, in drifts: thick by the terrace and the paths, thin on the open slope
    x, y = (G2.uniform(-124, -44), G2.uniform(322, 381)) if G2.random() < 0.55 else (G2.uniform(-168, 172), G2.uniform(247, 378))
    if G2.random() < 0.25 + 1.5 * H.noise(x, y, 6, 9) and H.far_from([(x, y)], H.ROADS)[0] > 1.9:
        for _k in range(G2.randrange(1, 5)): n += tussock(x + G2.gauss(0, 0.8), y + G2.gauss(0, 0.8), G2.uniform(0.3, 0.85), 40)
for _ in range(9000):                                                # low turf between them, wherever the player is likely to stand
    if G2.random() < 0.6: x, y = G2.uniform(-124, -44), G2.uniform(340, 381)
    else: q, w = G2.choice(paths); a = G2.choice(q); x, y = a[0] + G2.gauss(0, 4), a[1] + G2.gauss(0, 4)
    n += tussock(x, y, G2.uniform(0.7, 1.25), 26, "turf", 0.15)
for _ in range(1500): n += tussock(G2.uniform(-108, -64), G2.uniform(360, 381), G2.uniform(0.6, 1.1), 26, "turf", 0.15)
for o in (flags, way):                                               # and over the edge of the paving
    for a, b in zip(o, list(o[1:]) + [o[0]]):
        for i in range(max(1, int(math.dist(a, b) / 0.45))):
            t = G2.random(); n += tussock(a[0] + (b[0] - a[0]) * t + G2.gauss(0, 0.22), a[1] + (b[1] - a[1]) * t + G2.gauss(0, 0.22), G2.uniform(0.5, 0.9), 26, "turf", 0.1)
print("tussocks", n)
for i in range(22):
    x, y = R.uniform(-160, 165), R.uniform(262, 372)
    if free(x, y, 1.0) and open_view(x, y, height(x, y) + 0.7, 0.5): H.rock(i, x, y, height(x, y) - 0.25, R.uniform(0.7, 2.2), R.uniform(0, 6), (R.uniform(-0.2, 0.2), 0), 160)

CT._probes()                                                        # the engine takes six at most: the one that landed on the water gives way to the lake's own
_pr = CT.K.meta["probes"]; _pr.remove(min(_pr, key=lambda q: math.dist(q["at"][:2], (CX, 290))))
probe((CX, 279.0, 10.6), (CX - 57, 270, 8.2), (CX + 57, 312, 26))
H.swap(Zinc="Steel", Stucco_red="Dressed stone", Street_bark="Street bark dark", Old_timber="Street timber", Brick_red="Dressed stone")
H.report()
z = lambda x, y, e=1.6: (x, y, height(x, y) + G + e)
shot("lookout", (-94, 387.3, 20.1), (-105, 340, 16.6), 24); shot("chase", (-87.8, 387.6, 21.0), (-110, 378, 19.2), 22); shot("chaseleft", (-88.5, 389.2, 21.0), (-96, 340, 17.4), 20)
shot("terrace", z(-88, 371), (-86, 330, 16.5), 22); shot("terraceside", z(-106.5, 374), (-84, 362, 18.9), 26); shot("scope", z(-93.6, 363.4), (-90.6, 360.4, 19.2), 40)
shot("table", z(-82.4, 363.0), (-82.0, 360.4, height(-82, 360.5) + 1.0), 30); shot("scopeclose", z(-92.0, 361.9, 1.5), (-90.6, 360.4, height(-90.6, 360.4) + 1.35), 40); shot("bridge", (-8, 270.2, TOP + 1.6), (-8, 283, 11), 22); shot("stairs", z(-13.2, 255.4), (-13.1, 268, 8), 24)
shot("dam", (-20, 239.5, 1.5), (-6, 262, 4.6), 24); shot("damfront", z(CX, 246.8), (CX, 268, 5.2), 24); shot("street", (-60, 235, 1.35), (-20, 254, 4.0), 24); shot("lodge", z(-33, 246.4), (-41.5, 252, 2.4), 26)
shot("promenade", (-30, 270.6, TOP + 1.6), (0, 284, 11), 24); shot("tower", (4.5, 270.4, TOP + 1.6), (-8, 283, 13.4), 24); shot("north", (30, 339.5, 17.3), (-8, 290, 10), 26); shot("eastroad", (174, 291, 5.7), (164, 318, 8), 24)
shot("firs", z(-120, 300), (-134, 300, height(-134, 300) + 1), 24); shot("lawn", z(-100, 352), (-112, 330, height(-112, 330) + 1), 24); shot("above", (-8, 205, 95), (-8, 296, 6), 26); shot("abovewest", (-190, 250, 70), (-90, 330, 12), 26); shot("aboveeast", (190, 240, 70), (100, 305, 8), 26); shot("path", z(-117.6, 249), (-104, 278, 4), 24); shot("top", (0, 310, 330), (0, 310.1, 0), 34)
import _lamps; _lamps.night()
finish()
