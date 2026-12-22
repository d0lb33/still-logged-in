"""Signal Hill: everything outside the loop of the hill road. The bay across from the lookout, the old signal station with its mast and copper dome,
the radio transmitter on the summit, the wood that closes the north of the map, and the slope down to the sea in the east.
  AROUND=1 SAVE=0 SHOT=first,station RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/beyond.py"""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "blender"), str(Path(__file__).resolve().parent)]
from city import *  # noqa
import city as CT, facade as F, street as S, lib
import _hill_kit as H
from _hill_kit import Soup, climb, line, beside, band, rail, pier, lantern, works

b = block("beyond"); lot = b["lot"][0]["poly"]; R = random.Random(23)
g = lambda x, y, up=0.0: height(x, y) + G + up

# ---------------------------------------------------------------- where things stand
DOME = (-133.0, 402.5)                                             # the old signal station
FLAG = (-121.5, 404.5)
MAST = (-40.0, 427.0)                                              # the transmitter's mast; the hall stands south of it
HALL = (-34.0, 409.0)
bay = [(-114.0, 391.9)] + [(-112, 396.2), (-104, 397.0), (-94, 396.9), (-84, 396.4), (-79.5, 394.0)]
edge = [tuple(q) for q in lot]


def rim(x0, y0, x1, y1):
    """The lot's own edge between two places."""
    i, j = (min(range(len(edge)), key=lambda k: math.dist(edge[k], q)) for q in ((x0, y0), (x1, y1)))
    return edge[i:j + 1] if i < j else edge[j:i + 1][::-1]


front = rim(-114, 391.5, -79.5, 388.0)
if front[0][0] > front[-1][0]: front = front[::-1]
bay_poly = front + [q for q in bay[::-1]]
P_dome = line([(-121.5, 383.2), (-122.5, 389), (-126, 394), (-130.6, 397.4)], 0.8, 2)
track = line([(-11.5, 357.6), (-11, 366), (-13.5, 378), (-19, 391), (-23.5, 401.0)], 0.9, 2)
yard = [(-52, 401.5), (-19, 401.0), (-18.0, 434), (-52, 434)]
apron = [(-29.5, 400.9), (-19.6, 400.9), (-19.4, 417), (-25.5, 417), (-25.5, 407.6), (-29.5, 407.6)]
wallw = line(beside(rim(-62, 384, -22, 360.5), 0), 2.0); 
if not H.within([beside(wallw, 1.7)[len(wallw) // 2]], lot)[0]: wallw = wallw[::-1]
walls = [beside(wallw, 1.5)]
wallp = line([(-1.5, 356.0), (12, 351.6), (30, 351.6), (50, 352.0), (72, 354.4), (92, 354.9), (112, 355.6), (124, 354.4)], 2.0)
paths = [(P_dome, 1.7), (track, 3.4)]


def free(x, y, gap=1.0, road_=3.0):
    if not H.within([(x, y)], lot)[0]:
        return False
    for o in (bay_poly, yard):
        if H.within([(x, y)], o)[0] or H.far_from([(x, y)], [o])[0] < gap:
            return False
    if math.dist((x, y), DOME) < 6.2 + gap or any(min(math.dist((x, y), q) for q in p) < w / 2 + gap for p, w in paths):
        return False
    return H.far_from([(x, y)], H.ROADS)[0] > road_ + gap


# ---------------------------------------------------------------- the wood
trees = []


def plant(x, y, h, kind="fir", apart=2.6):
    if all(abs(x - t[0]) > apart or math.dist((x, y), t[:2]) > apart for t in trees):
        trees.append((x, y, h, kind)); return True


land = PLAN["land"][0] if isinstance(PLAN["land"][0][0], (list, tuple)) else PLAN["land"]
for _ in range(5200):                                              # thick to the north, open by the road, and none before a view
    x, y = R.uniform(-250, 200), R.uniform(300, 438)
    d = H.far_from([(x, y)], H.ROADS)[0]; n = H.noise(x, y, 17, 3)
    deep = min(1, max(0, (d - 9) / 26))
    if d < 9.5 or len(trees) > 235 or R.random() > 0.25 + 0.75 * deep or n < 0.18 - 0.55 * deep or not free(x, y, 1.6): continue
    if -120 < x < -70 and y < 409 or math.dist((x, y), FLAG) < 7 or (y < 330 and x < -170 and n < 0.1) or x > 150 and n < 0.12: continue
    if abs(x - MAST[0]) < 17 and y > 420 or -66 < x < -20 and y < 404: continue
    plant(x, y, R.uniform(8, 13.5) * (0.8 if d < 16 else 1.0), "fir" if R.random() < 0.9 or x > 140 else "pine", 3.0 if d > 30 else 3.6)
for x, y, h in ((168, 345, 6.5), (176, 338, 6.0), (184, 352, 6.8), (196, 340, 6.0), (205, 352, 5.8), (188, 322, 5.6), (214, 330, 5.4), (160, 352, 6.5)):
    if free(x, y): plant(x, y, h, "bent")
T = np.array([t[:2] for t in trees])


def soft(cen, near_, names):
    d = np.min(np.linalg.norm(cen[:, None] - T[None], axis=2), 1); w = np.array([H.noise(x, y, 2.4, 4) for x, y in cen])
    names[d < 3.0 + 0.9 * w] = "Leaf litter"


def dig(P):
    """The banks behind the retaining walls stand higher than the pavement in front of them."""
    z = np.zeros(len(P))
    for w in walls:
        a = np.array(w); d = np.min(np.linalg.norm(P[:, None] - a[None], axis=2), 1); o = beside(w, 0.4); far = np.min(np.linalg.norm(P[:, None] - np.array(o)[None], axis=2), 1)
        z += np.where(far < d, 0.45 * np.clip((5.5 - d) / 4.5, 0, 1), 0)
    return z


wallband = [band(beside(w, 0.05), 0.36) for w in walls]
H.terrain(lot, [], [("Paving", bay_poly, 0.0), ("Path gravel", apron, 0.0)] + [("Rough grass", w, 0.0) for w in wallband] + [("Path gravel", band(p, w), -0.012) for p, w in paths], soft=soft, lift=lambda P: dig(P) + H.bench(P, lot, paths), step=5.2)
s = Soup(3)
i0 = min(range(len(edge)), key=lambda i: math.dist(edge[i], (-252, 300))); i1 = min(range(len(edge)), key=lambda i: math.dist(edge[i], (245, 300)))
back = edge[i0:i1 + 1] if i0 < i1 else edge[i1:i0 + 1]
if max(q[1] for q in back) < 430: back = (edge[max(i0, i1):] + edge[:min(i0, i1) + 1])
back = line(back, 9.0)
for a, c in zip(back, back[1:]):                                   # the land does not end in mid-air
    s.add("Rubble wall", [(*a, -3.2), (*c, -3.2), (*c, g(*c)), (*a, g(*a))], ((0, 1, 2, 3),)); s.add("Rubble wall", [(*c, -3.2), (*a, -3.2), (*a, g(*a)), (*c, g(*c))], ((0, 1, 2, 3),))
s.flush("Skirt")
s = Soup(4); print("steps", H.steps(s, P_dome, 1.9)); works(s.flush("Path steps"))

# ---------------------------------------------------------------- the bay
s = Soup(5)
bw = line(bay, 1.8)
climb(s, bw, 0.72, 0.44, "Dam stone", over=0.06, ch=0.13, deep=0.8)
for q in (bw[0], bw[len(bw) // 2], bw[-1]): pier(s, *q, g(*q), 0.62, 1.06)
x, y = -86.6, 395.0                                                 # the board
H.sign(s, "board", x, y, 6, 1.5, 1.5, 1.62, posts=2)
with s.turn(x, y, g(x, y), 6):
    for d in (-0.57, 0.57): s.box("Street timber", d - 0.06, d + 0.06, 0.0, 0.11, -0.3, 2.62, "b")
    s.box("Street timber", -0.86, 0.86, -0.13, 0.17, 2.55, 2.62, ""); s.prism("Slate", [(-0.32, 2.60), (0.34, 2.60), (0.02, 2.86)], -0.95, 0.95, axis="x", ends=2)
works(s.flush("Bay"))
with at(-109.5, 394.2, g(-109.5, 394.2), 8): works(S.kiosk("red"))
light("point", (-109.5, 394.1, g(-109.5, 394.2) + 2.05), (0.80, 0.92, 1.0), 14, "night", 0.08, name="Kiosk")
for x, y, a, k in ((-103.0, 395.4, 2, 1), (-92.5, 395.4, 0, 2)):
    with at(x, y, g(x, y), a): works(S.bench(1.8, True, None, k))
with at(-97.8, 395.6, g(-97.8, 395.6), 0): works(S.bin_cast())
lantern(-105.8, 395.3, 0); lantern(-83.6, 393.6, 0)

# ---------------------------------------------------------------- the signal station: a drum of rubble under a copper dome
X, Y = DOME; Z = max(height(X + 4 * math.cos(a), Y + 4 * math.sin(a)) for a in np.linspace(0, 6.2, 12)) + G + 0.06
s = Soup(7); FACE = -40                                             # the door looks at the path
with s.turn(X, Y, Z, 0):
    r, n = 3.7, 32; step = 360 / n; half = r * math.tan(math.radians(step / 2))
    for i in range(n):
        a = FACE + step * i
        with s.turn(0, 0, 0, a):
            with s.turn(0, -r, 0):
                k = i % n
                hole = [(-0.24, 0.24, 1.55, 2.75, 0.24)] if k in (5, 10, 16, 22, 27) else []
                if k in (0,): continue
                if k in (1, n - 1): s.wall("Rubble wall", *((-half + 0.22, half) if k == 1 else (-half, half - 0.22)), -1.6, 3.9, [])
                else: s.wall("Rubble wall", -half, half, -1.6, 3.9, hole)
                for q in hole:
                    o_ = F._outline(q[0], q[1], q[2], q[3] + q[4], q[4]); s.reveal("Dressed stone", o_, 0, 0.24); s.flat("Lit room" if k in (5, 27) else "Paint dark", o_, 0.23); s.arch("Dressed stone", F._over(q[0], q[1], q[3] + q[4], q[4]), 0.13, -0.05, 0.02)
                    s.block("Dressed stone", -0.34, 0.34, -0.09, 0.02, 1.43, 1.55, 0.02); s.box("Paint cream", -0.02, 0.02, 0.16, 0.20, 1.55, 2.95, "ktb"); s.box("Paint cream", -0.24, 0.24, 0.16, 0.20, 2.12, 2.16, "k")
    with s.turn(0, 0, 0, FACE):                                     # the porch
        yf = -r - 0.55; s.wall("Dressed stone", -0.95, 0.95, -1.4, 2.95, [(-0.52, 0.52, 0.0, 2.05, 0.5)], yf)
        for x0_ in (-0.95, 0.95): s.quad("Dressed stone", *((x0_, yf + 0.9, -1.4), (x0_, yf, -1.4), (x0_, yf, 2.95), (x0_, yf + 0.9, 2.95)) if x0_ < 0 else ((x0_, yf, -1.4), (x0_, yf + 0.9, -1.4), (x0_, yf + 0.9, 2.95), (x0_, yf, 2.95)))
        s.reveal("Dressed stone", F._outline(-0.52, 0.52, 0, 2.55, 0.5), yf, yf + 0.5); s.flat("Paint dark", F._outline(-0.52, 0.52, 0, 2.55, 0.5), yf + 0.42)
        for zz in (0.5, 1.7): s.box("Ironwork", -0.46, 0.3, yf + 0.385, yf + 0.42, zz, zz + 0.07, "k")
        s.lathe("Ironwork", 0.34, yf + 0.38, [(0, 1.05), (0.05, 1.07), (0.05, 1.13), (0, 1.15)], 7)
        s.prism("Dressed stone", [(-1.12, 2.95), (1.12, 2.95), (0, 3.62)], yf - 0.10, yf + 0.95); s.block("Dressed stone", -1.12, 1.12, yf - 0.12, yf + 0.02, 2.86, 2.97, 0.02)
        s.arch("Dressed stone", F._over(-0.52, 0.52, 2.55, 0.5), 0.16, yf - 0.06, yf + 0.02)
        s.block("Dressed stone", -1.0, 1.0, yf - 0.55, yf + 0.5, -1.2, 0.0, 0.03); s.block("Dressed stone", -1.2, 1.2, yf - 0.95, yf - 0.5, -1.2, -0.17, 0.03); s.block("Dressed stone", -1.35, 1.35, yf - 1.35, yf - 0.9, -1.4, -0.34, 0.03)
        F.porch(s, 0.72, 2.1, yf, 0.26, 60, True)
    ringed = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    s.sweep("Dressed stone", ringed, [(0, 3.72), (0.06, 3.74), (0.10, 3.86), (0.22, 3.92), (0.22, 4.04), (0.05, 4.10), (0.0, 4.10)], closed=True)
    s.sweep("Dressed stone", ringed, [(0.09, -1.6), (0.09, 0.28), (0.0, 0.36)], closed=True)
    s.sweep("Paint cream", ringed, [(-0.02, 4.08), (-0.02, 4.62), (0.05, 4.66), (0.05, 4.74), (-0.10, 4.78)], closed=True)
    rd = r - 0.10; slit = 200                                       # which way the dome is turned
    nn, mm = 36, 9
    for i in range(nn):
        a0, a1 = (math.radians(slit + 360 * (i + e) / nn) for e in (0.5, 1.5)); open_ = i == nn - 1
        for j in range(mm):
            if open_ and j < mm - 1: continue
            p0, p1 = (math.pi / 2 * j / mm, math.pi / 2 * (j + 1) / mm); P = lambda a, p: (rd * math.cos(p) * math.cos(a), rd * math.cos(p) * math.sin(a), 4.72 + rd * 0.96 * math.sin(p))
            q = [P(a0, p0), P(a1, p0), P(a1, p1), P(a0, p1)]; s.add("Verdigris", q[:3] if j == mm - 1 else q, ((0, 1, 2, -1),) if j == mm - 1 else ((0, 1, 2, 3),), uv=[(rd * a0 / 1.6 * 1.0, p0 * rd / 1.6), (rd * a1 / 1.6, p0 * rd / 1.6), (rd * a1 / 1.6, p1 * rd / 1.6), (rd * a0 / 1.6, p1 * rd / 1.6)])
        if i % 3 == 2 or open_ or i == 0:                           # standing seams
            t = a1 if not open_ else a0
            s.tube("Verdigris", [((rd + 0.015) * math.cos(p) * math.cos(t), (rd + 0.015) * math.cos(p) * math.sin(t), 4.72 + (rd * 0.96 + 0.015) * math.sin(p)) for p in np.linspace(0, math.pi / 2 * 0.93, 10)], 0.028 if not (open_ or i == 0) else 0.06, 4)
    a = math.radians(slit); q = [((rd - 0.18) * math.cos(p), 4.72 + (rd * 0.96 - 0.18) * math.sin(p)) for p in np.linspace(0, math.pi / 2 * 0.95, 9)]      # shutters half closed, dark behind
    for (e0, z0), (e1, z1) in zip(q, q[1:]):
        w = math.radians(5.4); s.add("Paint dark", [(e0 * math.cos(a - w), e0 * math.sin(a - w), z0), (e0 * math.cos(a + w), e0 * math.sin(a + w), z0), (e1 * math.cos(a + w * 1.2), e1 * math.sin(a + w * 1.2), z1), (e1 * math.cos(a - w * 1.2), e1 * math.sin(a - w * 1.2), z1)], ((0, 1, 2, 3),))
    s.lathe("Verdigris", 0, 0, [(0.34, 8.10), (0.30, 8.30), (0.12, 8.38), (0.09, 8.7), (0.17, 8.82), (0.0, 9.0)], 10); s.tube("Ironwork", [(0, 0, 8.9), (0, 0, 10.2)], 0.018, 5)
works(s.flush("Signal station"))

# the mast that gave the hill its name: topmast, yard, gaff, stays, storm cones and a lamp
s = Soup(8); X, Y = FLAG; Z = g(X, Y)
with s.turn(X, Y, Z, 20):
    s.lathe("Paint cream", 0, 0, [(0.17, -0.4), (0.16, 1.0), (0.13, 7.6), (0.11, 7.9)], 10); s.lathe("Paint cream", 0.0, -0.21, [(0.0, 6.5), (0.085, 6.5), (0.07, 10.0), (0.035, 13.6), (0.0, 13.6)], 8); s.lathe("Paint cream", 0, -0.21, [(0.0, 13.55), (0.10, 13.6), (0.12, 13.68), (0.0, 13.76)], 8)
    s.box("Ironwork", -0.20, 0.20, -0.32, 0.18, 6.75, 6.85, ""); s.box("Ironwork", -0.20, 0.20, -0.32, 0.18, 7.65, 7.75, "")
    s.tube("Paint cream", [(-2.9, -0.36, 8.9), (0, -0.36, 9.0), (2.9, -0.36, 8.9)], 0.055, 6); s.tube("Paint cream", [(0, 0.05, 6.9), (0.3, 2.6, 9.4)], 0.045, 5)
    for a in (45, 135, 225, 315):
        c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); s.tube("Ironwork", [(0.08 * c_, 0.08 * s_, 7.7), (3.4 * c_, 3.4 * s_, 0.12)], 0.012, 4); s.block("Dam stone", 3.4 * c_ - 0.2, 3.4 * c_ + 0.2, 3.4 * s_ - 0.2, 3.4 * s_ + 0.2, -0.5, 0.14, 0.03)
    for x_ in (-2.7, -1.5, 1.5, 2.7): s.tube("Ironwork", [(x_, -0.36, 8.88), (x_ * 0.25, -0.2, 1.2)], 0.006, 3)
    s.lathe("Paint dark", -1.98, -0.32, [(0.0, 7.6), (0.31, 7.62), (0.02, 8.3), (0.0, 8.32)], 10); s.lathe("Paint dark", 2.05, -0.32, [(0.0, 7.75)] + [(0.27 * math.sin(t), 8.02 - 0.27 * math.cos(t)) for t in np.linspace(0.3, 2.85, 6)] + [(0.0, 8.29)], 10)
    s.box("Street timber", -0.30, 0.30, -0.18, -0.10, 0.9, 1.5, ""); 
    for x_ in (-0.2, 0, 0.2): s.tube("Ironwork", [(x_, -0.18, 1.2), (x_ + 0.02, -0.27, 1.23)], 0.014, 4)
works(s.flush("Signal mast"))

# ---------------------------------------------------------------- the transmitter
X, Y = MAST; Z = g(X, Y) - 0.05; TOP = 42.0
s = Soup(9)
half_ = lambda z: 2.15 * (1 - z / 40.0) ** 1.12 + 0.34 if z < 38 else 0.34
with s.turn(X, Y, Z, 12):
    lv = [0.35]
    while lv[-1] < 36.2: lv.append(lv[-1] + max(1.25, 1.75 * half_(lv[-1]) ** 0.85))
    lv.append(38.0); cn = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    P = lambda i, z: Vector((cn[i % 4][0] * half_(z), cn[i % 4][1] * half_(z), z))
    for i in range(4):
        s.block("Concrete", cn[i][0] * half_(0) - 0.45, cn[i][0] * half_(0) + 0.45, cn[i][1] * half_(0) - 0.45, cn[i][1] * half_(0) + 0.45, -0.8, 0.35, 0.05)
        for z0, z1 in zip(lv, lv[1:]):
            r_ = 0.085 if z0 < 14 else 0.065 if z0 < 27 else 0.05; s.tube("Steel", [P(i, z0), P(i, z1)], r_, 4)
            a, c, d, e = P(i, z0), P(i + 1, z0), P(i, z1), P(i + 1, z1); q = r_ * 0.55
            s.tube("Steel", [d, e], q, 3)
            if z0 < 22:                                             # K bracing below, crosses above
                m_ = (d + e) / 2; s.tube("Steel", [a, m_], q, 3); s.tube("Steel", [c, m_], q, 3)
            else: s.tube("Steel", [a, e], q, 3); s.tube("Steel", [c, d], q, 3)
    with s.near(90):                                               # ladder, cable tray
        for x_ in (-0.2, 0.2): s.tube("Steel", [(x_, -half_(0.4) + 0.12, 2.4), (x_, -half_(20) + 0.12, 20), (x_, -half_(37) + 0.10, 37.5)], 0.02, 3)
        for z_ in np.arange(2.6, 37, 0.42):
            y_ = np.interp(z_, [2.4, 20, 37.5], [-half_(0.4) + 0.12, -half_(20) + 0.12, -half_(37) + 0.10]); s.box("Steel", -0.2, 0.2, y_ - 0.012, y_ + 0.012, z_, z_ + 0.024, "lr")
        s.tube("Paint dark", [(0.42, half_(0) - 0.2, 0.3), (0.2, half_(20) - 0.12, 20), (0.1, 0.16, 38)], 0.045, 4)
    for z_ in (15.2, 27.6): 
        w = half_(z_) + 0.45; s.box("Steel", -w, w, -w, w, z_, z_ + 0.05, "")
        with s.near(110): rail(s, [(-w, -w), (w, -w), (w, w), (-w, w)], 0.95, 1.4, "Steel", z=lambda x, y, z_=z_: z_ + 0.05, bars=False, closed=True)
    s.lathe("Paint cream", 0, 0, [(0.17, 38.0), (0.17, 40.9), (0.05, 41.0), (0.035, TOP), (0.0, TOP)], 8)              # the aerial itself
    for z_ in (38.6, 39.5, 40.4):
        for a in range(0, 360, 90):
            c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); s.tube("Steel", [(0.15 * c_, 0.15 * s_, z_), (0.7 * c_, 0.7 * s_, z_)], 0.022, 3); s.tube("Steel", [(0.7 * c_ - 0.42 * s_, 0.7 * s_ + 0.42 * c_, z_), (0.7 * c_ + 0.42 * s_, 0.7 * s_ - 0.42 * c_, z_)], 0.024, 4)
    for z_, a in ((31.6, 200), (24.2, 160)):                        # dishes that look over the city
        with s.turn(0, 0, 0, a - 180):
            h_ = half_(z_)
            s.add("Paint cream", [(0, -h_ - 0.18, z_)] + [(0.75 * math.cos(t), -h_ - 0.42, z_ + 0.75 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)], [(0, 1 + (i + 1) % 16, 1 + i, -1) for i in range(16)] + [(0, 1 + i, 1 + (i + 1) % 16, -1) for i in range(16)]); s.tube("Steel", [(0, -h_ + 0.05, z_), (0, -h_ - 0.75, z_)], 0.035, 4)
    lamps = []
    for z_, pts in ((14.2, cn), (26.6, cn), (38.1, [(-1, -1), (1, 1)])):
        for a, c in pts:
            q = (half_(z_) + 0.13) * a, (half_(z_) + 0.13) * c; s.lathe("Mast lamp", *q, [(0.0, z_), (0.10, z_ + 0.02), (0.11, z_ + 0.17), (0.0, z_ + 0.27)], 7); s.lathe("Ironwork", *q, [(0.0, z_ - 0.12), (0.12, z_ - 0.1), (0.12, z_ + 0.01), (0, z_ + 0.02)], 7)
    s.lathe("Mast lamp", 0.0, 0.0, [(0.0, TOP), (0.13, TOP + 0.03), (0.14, TOP + 0.24), (0.0, TOP + 0.36)], 8)
works(s.flush("Mast"))
for z_, w in ((14.3, 90), (26.7, 70), (TOP + 0.6, 60)): light("point", (X, Y, Z + z_), (1.0, 0.05, 0.02), w, "night", 0.3, name="Mast lamp")
light("spot", (X + 5.5, Y - 6.0, g(X + 5.5, Y - 6) + 0.5), (1.0, 0.80, 0.55), 1500, "night", 0.15, aim=(X, Y, Z + 13), angle=62, blend=0.9, name="Mast flood")

# the hall: rendered brick, steel windows, a stair tower over the door
X, Y = HALL; Z = max(height(X + a, Y + c) for a in (-7, 7) for c in (0, 7)) + G + 0.10
s = Soup(10)
with s.turn(X, Y, Z, 0):
    W, D, E = 13.0, 7.2, 4.3; x0, x1 = -W / 2, W / 2
    hole = [(-4.9, -3.1, 1.1, 3.5, 0), (-2.4, -0.6, 1.1, 3.5, 0), (0.1, 1.9, 1.1, 3.5, 0)]
    s.wall("Stucco cream", x0, 2.7, -1.2, E, hole)
    for i, q in enumerate(hole):
        F.window(s, (q[0] + q[1]) / 2, q[2], q[1] - q[0], q[3] - q[2], "steel", 0, "Paint dark", 1.0 if i < 2 else 0.0, "office", 0.18, plain=True); F._sill(s, (q[0] + q[1]) / 2, q[2], q[1] - q[0])
    for yaw_, L, cx_, cy_ in ((90, D, x1, 0), (180, W, x1, D), (270, D, x0, D)):
        with s.turn(cx_, cy_, 0, yaw_):
            hh = [(2.4, 4.8, 1.3, 3.4, 0)] if yaw_ != 180 else [(2, 3.8, 1.3, 3.4, 0), (8.6, 10.4, 1.3, 3.4, 0)]
            s.wall("Stucco cream", 0, L, -1.2, E, hh)
            for q in hh: F.window(s, (q[0] + q[1]) / 2, q[2], q[1] - q[0], q[3] - q[2], "steel", 0, "Paint dark", 0.6 if yaw_ == 270 else 0.0, "office", 0.18, plain=True); F._sill(s, (q[0] + q[1]) / 2, q[2], q[1] - q[0])
    path = [(x0, D), (x0, 0), (x1, 0), (x1, D)]
    s.sweep("Dressed stone", path, [(0, 3.72), (0.05, 3.74), (0.05, 3.90), (0.0, 3.92)], closed=True); s.sweep("Dressed stone", path, [(0, E - 0.12), (0.12, E - 0.06), (0.12, E + 0.10), (-0.30, E + 0.10)], closed=True); s.sweep("Dam stone", path, [(0.06, -1.2), (0.06, 0.45), (0, 0.52)], closed=True)
    s.box("Slate", x0 + 0.1, x1 - 0.1, 0.1, D - 0.1, E - 0.35, E - 0.25, "b"); s.sweep("Stucco cream", path[::-1], [(0.3, E - 0.3), (0.3, E + 0.09)], closed=True, caps=False)
    with s.turn(0, -0.55, 0):                                       # the tower
        s.wall("Stucco cream", 2.7, 5.5, -1.2, 6.6, [(3.5, 4.7, 0.0, 2.5, 0), (3.86, 4.34, 3.2, 5.7, 0)]); F.door(s, 4.1, 1.2, 2.5, 0, "plank", "Paint dark", "Paint cream", 0.24, step=0)
        s.reveal("Dressed stone", F._outline(3.86, 4.34, 3.2, 5.7), 0, 0.18); s.flat("Lit room", F._outline(3.86, 4.34, 3.2, 5.7), 0.17)
        for z_ in np.arange(3.6, 5.6, 0.42): s.box("Paint dark", 3.86, 4.34, 0.12, 0.15, z_, z_ + 0.035, "k")
        for x_ in (3.05, 3.38, 4.82, 5.15): s.box("Dressed stone", x_ - 0.05, x_ + 0.05, -0.07, 0.01, 2.95, 6.35, "kb")
        s.block("Dressed stone", 3.2, 5.0, -0.75, 0.02, 2.62, 2.80, 0.03); s.box("Dressed stone", 2.75, 5.45, -0.03, 0.01, 6.2, 6.35, "kb")
        for d, yy in ((2.7, 270), (5.5, 90)): s.quad("Stucco cream", *(((d, 3.4, -1.2), (d, 0, -1.2), (d, 0, 6.6), (d, 3.4, 6.6)) if d < 3 else ((d, 0, -1.2), (d, 3.4, -1.2), (d, 3.4, 6.6), (d, 0, 6.6))))
        s.quad("Stucco cream", (5.5, 3.4, E - 0.3), (2.7, 3.4, E - 0.3), (2.7, 3.4, 6.6), (5.5, 3.4, 6.6)); s.sweep("Dressed stone", [(2.7, 3.4), (2.7, 0), (5.5, 0), (5.5, 3.4)], [(0, 6.5), (0.10, 6.55), (0.10, 6.72), (-1.4, 6.74)], closed=True)
        s.block("Dressed stone", 3.1, 5.1, -0.9, 0.2, -1.0, 0.0, 0.03); s.block("Dressed stone", 2.85, 5.35, -1.35, -0.85, -1.0, -0.16, 0.03)
        F.porch(s, 4.1, 2.62, -0.35, 0.10, 90, True); s.picture("mast", (4.85, -0.02, 1.32), (5.38, -0.02, 1.32), (5.38, -0.02, 1.85), (4.85, -0.02, 1.85))
    F.downpipe(s, x0 + 0.35, 0, E - 0.4, 0)
    for x_ in (-5.2, -3.9, -2.6): s.lathe("Steel", x_, 4.8, [(0.22, E - 0.3), (0.22, E + 0.55), (0.34, E + 0.6), (0.30, E + 0.85), (0.0, E + 0.95)], 10)       # cowls
    for x_ in (-1.0, 0.2, 1.4):                                     # the feeders leave through porcelain
        s.lathe("Paint cream", x_, 6.4, [(0.05, E - 0.3), (0.13, E + 0.1), (0.07, E + 0.16), (0.12, E + 0.3), (0.06, E + 0.36), (0.10, E + 0.5), (0.03, E + 0.6), (0.0, E + 0.62)], 8)
        a = Vector((x_, 6.4, E + 0.6)); c = Vector((MAST[0] - X + 0.3 * x_, MAST[1] - Y - 1.5, 9.5)); q = [a.lerp(c, t) - Vector((0, 0, 0.7 * 4 * t * (1 - t))) for t in np.linspace(0, 1, 9)]; s.tube("Ironwork", q, 0.016, 3)
works(s.flush("Transmitter hall"))
s = Soup(11)                                                        # its fence
for p in ([(-29.0, 401.2), (-52, 401.5), (-52, 434), (-18.0, 434), (-19, 401.0), (-20.0, 401.0)],):
    q = line(p, 2.7); L = 0.0
    for a, c in zip(q, q[1:]):
        za, zc = g(*a), g(*c); s.box("Concrete", a[0] - 0.06, a[0] + 0.06, a[1] - 0.06, a[1] + 0.06, za - 0.4, za + 2.15, "b"); 
        for h_ in (0.1, 1.0, 1.9): s.tube("Ironwork", [(*a, za + h_), (*c, zc + h_)], 0.010, 3)
        with s.near(50):
            d = math.dist(a, c); n = 15
            for i in range(n):                                      # chain link drawn as its slanting wires, both ways
                for u0, u1 in ((i / n, min(1, (i + 7) / n)), ((i + 7) / n if i + 7 <= n else 1, i / n)):
                    pa, pc = (a[0] + (c[0] - a[0]) * u0, a[1] + (c[1] - a[1]) * u0, za + (zc - za) * u0 + 0.1), (a[0] + (c[0] - a[0]) * u1, a[1] + (c[1] - a[1]) * u1, za + (zc - za) * u1 + 1.9); s.tube("Ironwork", [pa, pc], 0.0045, 3)
with s.turn(-24.5, 401.05, g(-24.5, 401)): F.gate(s, 8.4, 2.1, 0, 0, "iron", None, 28, True)
H.sign(s, "volts", -31.0, 401.0, 0, 0.55, 0.55, 1.45); H.sign(s, "mast", -14.4, 359.6, -8, 0.8, 0.8, 1.55); H.sign(s, "volts", -45, 401.1, 0, 0.55, 0.55, 1.45)
works(s.flush("Yard fence"))
lantern(-28.6, 399.4, 0); lantern(-9.4, 373.0, 90)

# ---------------------------------------------------------------- retaining walls and barriers
s = Soup(12)
for w in walls:
    climb(s, w, lambda t, w=w: 0.72 + 0.10 * math.sin(t * 0.13), 0.44, "Rubble wall", over=0.04, ch=0.12, deep=0.6)
    for q in (w[0], w[-1]): pier(s, *q, g(*q), 0.56, 0.98, "Rubble wall")
for a in ((-170.5, 296, -141, 357), (183, 301, 167, 334)):
    p = rim(*a); q = beside(p, 0.55); inside_ = H.within([q[len(q) // 2]], lot)[0]; q = q if inside_ else beside(p, -0.55)
    H.barrier(s, line(q, 2.6)[1:-1], -1 if inside_ else 1)
H.sign(s, "bend", 170.6, 339.0, 200, 0.6, 0.6, 1.8); H.sign(s, "rocks", 58, 352.6, -80, 0.6, 0.6, 1.8); H.sign(s, "bend", -140.5, 362, 60, 0.6, 0.6, 1.8)
s.flush("Edges")

# ---------------------------------------------------------------- rock where the road is cut into the hill
n = 0
for i in range(74):
    t = i / 73; x = -4 + 132 * t + R.uniform(-1.5, 1.5); k = R.random(); y0 = np.interp(x, [-5, 12, 30, 50, 72, 92, 112, 130], [357.6, 352.4, 352, 352.4, 355, 355.5, 356.2, 353.6]); y = y0 + 2.8 + 8.5 * k
    big = R.uniform(2.0, 5.2) * (0.55 + 0.6 * k)
    if H.noise(x, 0, 17, 8) < -0.22 or not free(x, y, 0.6, 2.6) or H.far_from([(x, y)], H.ROADS)[0] < 1.9 + big * 0.55: continue
    H.rock(i, x, y, g(x, y) - 0.32 * big, big, R.uniform(-0.5, 0.5), (R.uniform(0.15, 1.05), R.uniform(-0.35, 0.35)), 280 if big > 2 else 170, reach=None if big > 2.6 else 120, flat=R.uniform(1.0, 1.6)); n += 1
for i in range(46):                                                 # and where the land meets the sea
    j = R.randrange(1, len(back) - 1); x, y = back[j]
    if x < 150: continue
    H.rock(i, x + R.uniform(-5, 3), y + R.uniform(-5, 3), g(min(x, 243), y) - R.uniform(1.0, 2.0), R.uniform(2.5, 6), math.pi / 2 + R.uniform(-0.7, 0.7), (R.uniform(0, 0.7), 0), 130); n += 1
print("rocks", n)

# ---------------------------------------------------------------- what grows
for i, (x, y, h, kind) in enumerate(trees):
    if kind == "fir": H.fir(x, y, h, i)
    elif kind == "bent": H.pine(x, y, h, i, 1.0, wind=math.pi * 0.95)
    else: H.pine(x, y, h, i)
s = Soup(14)
for k, (off, h) in enumerate(((0.8, 13.5), (9.0, 12.0))):            # the far rows
    p = [q for q in back if q[0] < 172 and q[1] > 306]; c = np.mean(lot, 0); q = beside(p, off); q = q if H.within([q[len(q) // 2]], lot)[0] else beside(p, -off)
    q = q if q[0][0] < q[-1][0] else q[::-1]
    H.wood(s, q, h)
    for a, d in zip(q, q[1:]): s.add("Pine heart", [(a[0], a[1] + 0.5, height(*a) - 0.8), (d[0], d[1] + 0.5, height(*d) - 0.8), (d[0], d[1] + 0.5, height(*d) + h * 0.34), (a[0], a[1] + 0.5, height(*a) + h * 0.34)], ((0, 1, 2, 3),))
s.flush("Far wood")
n = 0
for _ in range(3600):
    x, y = R.uniform(-240, 235), R.uniform(300, 432); d = H.far_from([(x, y)], H.ROADS)[0]
    if n > 560 or d > 40 or not free(x, y, 0.5, 1.3) or R.random() > (1.0 if d < 14 else 0.45): continue
    t = np.min(np.linalg.norm(T - (x, y), axis=1)); q = H.noise(x, y, 14, 6)
    if t < 1.3: continue
    kind = "gorse" if q > 0.30 and d > 4 else "bracken" if q > -0.05 or t < 4 else "long"
    H.clump(x, y, kind, reach=60 if kind == "long" else 95); n += 1
    for _ in range(R.randrange(1, 4) if kind != "gorse" else 1):
        x2, y2 = x + R.gauss(0, 1.1), y + R.gauss(0, 1.1)
        if free(x2, y2, 0.4, 1.3): H.clump(x2, y2, kind, 0.85, reach=60 if kind == "long" else 80); n += 1

CT._probes()
H.swap(Zinc="Steel", Stucco_red="Dressed stone", Street_bark="Street bark dark", Old_timber="Street timber", Paint_colour="Paint dark", Granite="Dressed stone", Concrete="Street concrete", Street_glass="Window glass", Street_cold_tube="Street sheet lit", Curtain_lit="Lit room", Slate="Paint dark")
H.report()
e = lambda x, y, up=1.6: (x, y, height(x, y) + G + up)
shot("first", (-87.8, 387.6, 21.0), (-112, 385.5, 20.4), 24); shot("bay", (-96, 377, height(-96, 377) + 1.75), (-101, 396, 20.4), 24); shot("station", e(-123, 387), (-131, 402, 23), 24); shot("stationroad", (-113, 379.6, 19), (-131, 402, 23.5), 24)
shot("hall", e(-20.5, 396), (-34, 411, 29.5), 24); shot("mast", (-47, 368, 20.7), (-40, 420, 34), 20); shot("track", (-18, 350.5, 19.4), (-20, 385, 25), 24)
shot("board", e(-86.2, 390.6), (-86.6, 395, 20.6), 28); shot("dome", e(-127.5, 396), (-133, 402.5, 23), 22); shot("yard", e(-24, 404), (-40, 427, 34), 22)
shot("cutting", (20, 343, 17.8), (70, 353, 16.5), 24); shot("east", (150, 338.5, 11.6), (200, 335, 6), 24); shot("west", (-133, 361, 15.8), (-165, 320, 9), 24); shot("northroad", (100, 348, 15.2), (40, 352, 18.5), 24); shot("retaining", (-28, 355, 19.8), (-60, 382, 21), 24)
shot("above", (-60, 330, 90), (-60, 405, 20), 24); shot("aboveeast", (120, 280, 80), (130, 380, 12), 22); shot("abovewest", (-190, 270, 70), (-160, 370, 12), 24); shot("top", (0, 370, 400), (0, 370.1, 0), 30)
import _lamps; _lamps.night()
finish()
