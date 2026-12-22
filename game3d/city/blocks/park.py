"""The public gardens: railings and gates, wet paths under old lamps, the bandstand, the pond and its bridge, the keeper with his lantern, the glasshouse.

  AROUND=1 SAVE=0 SHOT=gate,band RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/park.py
Everything is placed in the city's metres. PATHS lists the ways through; whatever grows asks clear() first whether it would stand in one."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _uptown_kit import *  # noqa: E402,F401,F403

b = open_block("park")
rng = random.Random("gardens")
s = soup("park")

STONE, BRICK, IRON, GRASS = "Dressed stone", "Brick soot", "Paint dark", "Wet grass"
WATER = own("Pond water", None, 1.0, (0.0035, 0.0055, 0.0060), 0.035, coat=1.0, mirror=1.0)
GREEN = own("Park green", None, 1.0, (0.012, 0.050, 0.030), 0.34, coat=0.4, dirt=0.4, wear=0.15, stain=0.4, stain_scale=0.8)
LEAF = own("Hotel palm", None, 1.0, (0.030, 0.062, 0.020), 0.38, coat=0.25, dirt=0.4, stain=0.4, stain_scale=3)
WHITE = "Paint cream"
BULB = "Hotel bulb"; glow(BULB, kelvin(2500), 30, "night")
LIT = "Park lantern"; glow(LIT, kelvin(2500), 9, "night")
TUBE = "Hospital tube"; glow(TUBE, (0.72, 0.92, 1.0), 2.6, "night")
S.M("glass"); S.M("earth"); shops.M("steel")

LOT = [(-103.8, 160.1), (61.071, 160.1), (121.149, 227.3), (-103.8, 227.3)]
BX, BY = -12.0, 194.0                                          # the bandstand
PX, PY = -62.0, 186.5                                          # the pond's narrow place, where the bridge is
SX, SY = 36.0, 171.5                                           # the keeper


def curve(p, step=1.3):
    """A smooth line through points."""
    p = [V2(q) for q in p]
    q = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for i in range(1, len(q) - 2):
        n = max(1, int((q[i + 1] - q[i]).length / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t * t + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    return out + [p[-1]]


circle = lambda x, y, r, n: [V2((x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
G2 = V2(LOT[1]) + (V2(LOT[2]) - V2(LOT[1])) * 0.45             # the gate on Station Road
PATHS = [(curve([(-28, 160.1), (-27.4, 169), (-24, 179), (-18.8, 187.0)]), 5.4, False),
         (circle(BX, BY, 9.2, 48), 5.0, True),
         (curve([(-3.6, 190.2), (8, 185.8), (24, 184.6), (42, 187), (60, 190.4), (74, 190.8), (G2.x, G2.y)]), 5.0, False),
         (curve([(-12, 227.3), (-10.8, 215), (-11.6, 203)]), 3.0, False),
         (curve([(-103.8, 196), (-92, 199), (-78, 206), (-62, 207.5), (-44, 205), (-30, 199.5), (-20.6, 196)]), 2.8, False),
         (curve([(-95, 198.4), (-93.2, 186), (-85, 173.8), (-70, 168), (-54, 167.5), (-40, 171), (-30, 176.5), (-25, 178.5)]), 2.4, False),
         (curve([V2((-62, 207)), V2((-62, 199)), V2((-62, 191.1))], 0.5), 2.2, False),
         (curve([V2((-62, 181.9)), V2((-62, 175)), V2((-62, 168))], 0.5), 2.2, False),
         (curve([(-80, 227.3), (-79.5, 217), (-75, 207)]), 2.4, False),
         (curve([V2((36, 160.1)), V2((36, 163.5)), V2((36, 167))], 0.5), 3.0, False),
         (circle(SX, SY, 4.5, 28), 2.8, True),
         (curve([V2((36, 176)), V2((35.8, 181)), V2((35.6, 185.6))], 0.5), 3.0, False),
         (curve([(-5.5, 200.6), (4, 207.5), (18, 211), (36, 210.6), (54, 206), (66, 198.6), (71, 191)]), 2.8, False),
         (curve([(58.5, 203.4), (72, 203.6), (84, 203.6), (96.5, 203.6)]), 3.4, False)]


def off(p, skip=None):
    """How far p is from the edge of the nearest path (less than 0: on it)."""
    p = V2(p); best = 99.0
    for i, (line, w, ring) in enumerate(PATHS):
        if i == skip:
            continue
        pts = line + line[:1] if ring else line
        for a, c in zip(pts, pts[1:]):
            d = c - a
            t = max(0.0, min(1.0, (p - a).dot(d) / max(d.length_squared, 1e-9)))
            best = min(best, (p - a - d * t).length - w / 2)
    return best


def shore(t, more=0.0):
    r = 3.7 + 20.0 * abs(math.cos(t)) ** 1.55 * (1 + 0.05 * math.sin(3 * t + 0.6)) + more
    return PX + r * math.cos(t), PY + r * math.sin(t)


POND = [shore(t) for t in np.linspace(0, 2 * math.pi, 73)[:-1]]
HOUSE, HUT = (74.0, 206.0, 94.6, 215.2), (5.6, 213.6, 12.4, 219.0)


def clear(p, d=0.8):
    x, y = p
    if off(p) < d or not inside(p, LOT) or min(abs(y - 160.1), abs(y - 227.3), abs(x + 103.8)) < 0.9:
        return False
    e = (V2(LOT[2]) - V2(LOT[1])).normalized(); q = V2(p) - V2(LOT[1])
    if e.x * q.y - e.y * q.x < 1.0:
        return False
    if inside(p, [shore(t, 1.0 + d) for t in np.linspace(0, 6.283, 40)]) or (V2(p) - V2((BX, BY))).length < 12:
        return False
    return not any(r[0] - d < x < r[2] + d and r[1] - d < y < r[3] + d for r in (HOUSE, HUT))


# ---------------------------------------------------------------- the ground
CUTS = (-103.8, -36.0, 22.0, 64.0, 121.2)                      # one set of reflections for each of these; the lawn is cut where they meet, so no seam wanders across it


def strip(poly, x0, x1):
    """What of a convex outline lies between two lines going north."""
    for x, g in ((x0, 1), (x1, -1)):
        out = []
        for a, c in zip(poly, poly[1:] + poly[:1]):
            u, v = (a[0] - x) * g, (c[0] - x) * g
            if u >= 0: out.append(a)
            if u * v < 0: out.append((x, a[1] + (c[1] - a[1]) * u / (u - v)))
        poly = out
    return poly


for x0, x1, at_ in zip(CUTS, CUTS[1:], ((-50.0, 178.0), (-3.0, 182.0), (45.0, 191.0), (80.0, 197.0))):
    lay(s, GRASS, strip(LOT, x0, x1), 0.0, [POND] if x0 < -100 else [])
    probe((*at_, G + 1.7), (x0, 148.0, 0.0), (x1, 240.0, 34.0))
for i, (line, w, ring) in enumerate(PATHS):
    slabs = i not in (0, 1, 2, 10)
    z = 0.010 + 0.0012 * i if slabs else 0.027 + 0.0015 * min(i, 3)     # the drive lies over the ends of the slab paths
    pts = line + line[:1] if ring else line
    n = len(pts); left, right = [], []
    for k in range(n):
        a, c = (pts[k - 1] if k else (pts[-2] if ring else pts[0])), (pts[k + 1] if k < n - 1 else (pts[1] if ring else pts[-1]))
        d = (c - a).normalized(); m = Vector((-d.y, d.x))
        left.append(pts[k] + m * w / 2); right.append(pts[k] - m * w / 2)
    s.add("Paving" if slabs else "Wet tar", [(*p, z) for p in right] + [(*p, z) for p in left], [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], off=(0, 0, 0))
    for side, g in ((left, 1), (right, -1)):                   # a line of setts down each edge, not across another path's mouth
        for k in range(n - 1):
            mid = (side[k] + side[k + 1]) / 2
            if off(mid, i) > -0.17:
                p = [pts[k], pts[k + 1]]
                u = [(side[k + e] - p[e]).normalized() for e in (0, 1)]
                o = [side[k + e] + u[e] * 0.16 for e in (0, 1)]
                q = [(*side[k], z + 0.018), (*side[k + 1], z + 0.018), (*o[1], z + 0.018), (*o[0], z + 0.018)]
                s.add("Street setts" if g else "", q if g < 0 else q[::-1], [(3, 2, 1, 0)] if g < 0 else [(3, 2, 1, 0)], off=(0, 0, 0))
s.flush("Park ground")


# ---------------------------------------------------------------- round it: a low wall, a coping, iron
def fence(p, q, gaps=(), h=1.35, piece=18.0):
    """Railings from p to q (inside to the left). gaps: (middle, width) in metres along it."""
    p, q = V2(p), V2(q); d = q - p; L = d.length; yaw = math.degrees(math.atan2(d.y, d.x))
    cuts = [0.0] + [e for m, w in sorted(gaps) for e in (m - w / 2 - 0.62, m + w / 2 + 0.62)] + [L]
    for a0, a1 in zip(cuts[::2], cuts[1::2]):
        k = max(1, round((a1 - a0) / piece))
        for j in range(k):
            a, c = a0 + (a1 - a0) * j / k, a0 + (a1 - a0) * (j + 1) / k
            with s.turn(p.x, p.y, 0, yaw):
                s.box(BRICK, a, c, 0.06, 0.38, 0, 0.34, "tblr"); s.box(STONE, a, c, 0.01, 0.43, 0.34, 0.46, "blr")
                for z in (0.58, 1.52):
                    s.box(IRON, a, c, 0.20, 0.24, z, z + 0.04, "lr")
                m = max(1, round((c - a) / 3.0))
                for i in range(m + (j == k - 1)):
                    x = a + (c - a) * i / m
                    s.box(IRON, x - 0.035, x + 0.035, 0.185, 0.255, 0.46, 1.78, "b")
                    s.add(IRON, [(x - 0.05, 0.17, 1.78), (x + 0.05, 0.17, 1.78), (x + 0.05, 0.27, 1.78), (x - 0.05, 0.27, 1.78), (x, 0.22, 1.98)], [(0, 1, 4, -1), (1, 2, 4, -1), (2, 3, 4, -1), (3, 0, 4, -1)])
                n = round((c - a) / 0.185)
                for i in range(1, n):                          # from the road each bar is one thin strip; close by it is square iron with a spear
                    x = a + (c - a) * i / n; e = 0.0085 * (1 if i % 2 else -1)
                    s.quad(IRON, (x - 0.0085, 0.22 - e, 0.46), (x + 0.0085, 0.22 + e, 0.46), (x + 0.0085, 0.22 + e, 1.68), (x - 0.0085, 0.22 - e, 1.68))
                with s.near(24):
                    for i in range(1, n):
                        x = a + (c - a) * i / n
                        s.add(IRON, [(x + 0.011 * math.cos(q), 0.22 + 0.011 * math.sin(q), z) for z in (0.46, 1.70) for q in (-1.571, 0.524, 2.618)], [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
                        s.add(IRON, [(x, 0.198, 1.69), (x + 0.021, 0.233, 1.69), (x - 0.021, 0.233, 1.69), (x, 0.22, 1.83)], [(0, 1, 3, -1), (1, 2, 3, -1), (2, 0, 3, -1)])
            s.flush("Park railing")


def gateway(x, y, yaw, w, h=2.6, lantern=False, leaves=88, arch=None):
    """Two stone piers and a pair of iron leaves standing open."""
    with s.turn(x, y, 0, yaw):
        for g in (-1, 1):
            c = g * (w / 2 + 0.31)
            s.block(STONE, c - 0.31, c + 0.31, -0.09, 0.53, 0.0, h, 0.03, "tb"); s.box(STONE, c - 0.31, c + 0.31, 0.3, 0.53, 0, h, "fb")
            s.box(STONE, c - 0.36, c + 0.36, -0.14, 0.58, 0, 0.34, "b"); s.box(STONE, c - 0.40, c + 0.40, -0.18, 0.62, h, h + 0.17, ""); s.box(STONE, c - 0.33, c + 0.33, -0.11, 0.55, h + 0.17, h + 0.27, "b")
            if lantern:
                s.lathe(IRON, c, 0.22, [(0.10, h + 0.27), (0.04, h + 0.36), (0.04, h + 0.52), (0.13, h + 0.58)], 8)
                s.lathe(LIT, c, 0.22, [(0.12, h + 0.58), (0.17, h + 0.98)], 6); s.lathe(IRON, c, 0.22, [(0.20, h + 0.98), (0.17, h + 1.05), (0.05, h + 1.20), (0.03, h + 1.30), (0.0, h + 1.36)], 6)
            else:
                s.lathe(STONE, c, 0.22, [(0.14, h + 0.27), (0.10, h + 0.33), (0.22, h + 0.48), (0.24, h + 0.60), (0.17, h + 0.74), (0.0, h + 0.80)], 10)
            with s.turn(g * w / 2 - g * 0.02, 0.26, 0.04, 90 + g * (90 - leaves) if g > 0 else 180 - 90 - (90 - leaves)):
                lw = w / 2 - 0.05
                for z in (0.05, 0.95, 1.85):
                    s.box(IRON, 0.0, lw, -0.022, 0.022, z, z + 0.05, "l")
                for e in (0.0, lw - 0.05):
                    s.box(IRON, e, e + 0.05, -0.025, 0.025, 0.0, 2.05, "b")
                n = round(lw / 0.13)
                for i in range(1, n):
                    q = lw * i / n; top = 1.95 + 0.42 * (1 - i / n) ** 1.6
                    s.box(IRON, q - 0.009, q + 0.009, -0.009, 0.009, 0.05, top, "tb")
                    with s.near(26):
                        s.lathe(IRON, q, 0, [(0.008, top - 0.02), (0.024, top + 0.03), (0.0, top + 0.12)], 4)
                with s.near(30):
                    s.tube(IRON, [(0.05, 0, 1.92 + 0.42), (lw * 0.3, 0, 1.92 + 0.27), (lw * 0.65, 0, 1.92 + 0.08), (lw - 0.05, 0, 1.94)], 0.012, 4)
                    for i in range(4):
                        q = lw * (i + 0.5) / 4
                        s.tube(IRON, [(q + 0.10 * math.cos(t), 0, 1.40 + 0.10 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)[:-1]], 0.010, 4, closed=True)
        if arch:                                               # iron over the wide gate, with its name
            z = h + 0.35
            for r_ in (0.0, 0.46):
                s.tube(IRON, [(-w / 2 - 0.31 + (w + 0.62) * t, 0.22, z + r_ + 0.75 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 15)], 0.030, 4)
            for t in np.linspace(0.04, 0.96, 24):
                q = -w / 2 - 0.31 + (w + 0.62) * t; e = z + 0.75 * math.sin(math.pi * t)
                if abs(t - 0.5) > 0.36:
                    s.box(IRON, q - 0.010, q + 0.010, 0.21, 0.23, e, e + 0.46, "tb")
    s.flush("Park gate")
    if lantern:
        a = math.radians(yaw)
        for g in (-1, 1):
            c = g * (w / 2 + 0.31)
            light("point", (x + math.cos(a) * (c - g * 0.45) + math.sin(a) * 0.35, y + math.sin(a) * (c - g * 0.45) - math.cos(a) * 0.35, G + h + 0.8), kelvin(2500), 1100, "night", 0.12, name="Gate lantern")


hyp = (V2(LOT[2]) - V2(LOT[1])).length
fence(LOT[0], LOT[1], [(75.8, 6.0), (139.8, 2.8)])
fence(LOT[1], LOT[2], [(hyp * 0.45, 5.2)])
fence(LOT[2], LOT[3], [(121.149 + 12, 3.0), (121.149 + 80, 2.6)])
fence(LOT[3], LOT[0], [(227.3 - 196, 2.8)])
gateway(-28, 160.1, 0, 6.0, 2.9, True, 86, True)
gateway(36, 160.1, 0, 2.8, 2.4, True)
gateway(G2.x, G2.y, 48.203, 5.2, 2.9, True, 82)
gateway(-12, 227.3, 180, 3.0); gateway(-80, 227.3, 180, 2.6, 2.4); gateway(-103.8, 196, 270, 2.8, 2.4)
for x, y in ((LOT[1][0] - 0.05, LOT[1][1] + 0.26), (LOT[0][0] + 0.2, LOT[0][1] + 0.2), (LOT[3][0] + 0.2, LOT[3][1] - 0.2), (LOT[2][0] - 0.75, LOT[2][1] - 0.35)):   # corner stones
    s.box(STONE, x - 0.30, x + 0.30, y - 0.30, y + 0.30, 0, 2.05, "b"); s.box(STONE, x - 0.37, x + 0.37, y - 0.37, y + 0.37, 2.05, 2.2, "")
with shops.bags("Gate name", fine=60) as (bag, fine_):
    text = "PUBLIC GARDENS"; hh = 0.31; w = 6.62
    wide = [0.34 if c == " " else shops.STROKES[c][0] + 0.24 for c in text]; run = -sum(wide) * hh / 2
    for c, k in zip(text, wide):
        q = run + (k - 0.24) * hh / 2; run += k * hh; t = (q + w / 2) / w
        if c != " ":
            with bag.at(-28 + q, 160.1 + 0.20, G + 2.9 + 0.35 + 0.075 + 0.75 * math.sin(math.pi * t), 0):
                shops.channel(bag, c, 0, 0, 0, hh, "chip:gold", "steel", 0.02)

# ---------------------------------------------------------------- the pond
wz = 0.02 - G                                                  # its water: the live mirror only takes what lies within 5 cm of the road's height
n = len(POND)
s.add(WATER, [(x, y, wz) for x, y in POND], [(a, c, d, -1) for a, c, d in F._tess(POND)])
for k in range(n):
    a, c = POND[k], POND[(k + 1) % n]
    if abs(a[0] - PX) < 1.35 and abs(c[0] - PX) < 1.35 or abs((a[0] + c[0]) / 2 - PX) < 1.2:
        for u, v in ((a, c),):
            s.quad(STONE, (*c, wz - 0.1), (*a, wz - 0.1), (*a, 0.03), (*c, 0.03))
        continue
    t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
    o0, o1 = shore(t0, 0.44), shore(t1, 0.44)
    h = 0.32 + 0.006 * math.sin(k * 2.3)
    s.quad(STONE, (*c, wz - 0.1), (*a, wz - 0.1), (*a, h - 0.02), (*c, h - 0.02))
    s.quad(STONE, (*a, h), (*o0, h - 0.015), (*o1, h - 0.015), (*c, h)); s.quad(STONE, (*o0, 0.0), (*o1, 0.0), (*o1, h - 0.015), (*o0, h - 0.015))
    with s.near(30):                                           # a joint between the coping stones
        p, q = V2(a), V2(o0); m = (q - p).normalized(); e = Vector((-m.y, m.x)) * 0.006
        s.quad(IRON, (*(p - e), h + 0.0015), (*(p + e), h + 0.0015), (*(q + e), h - 0.0135), (*(q - e), h - 0.0135))
# the bridge: a flat deck on two stone cheeks, iron hoops for a rail
y0, y1 = PY - 4.7, PY + 4.7
s.box(STONE, PX - 1.30, PX + 1.30, y0, y1, -0.045, 0.035, "b")
s.box("Old timber", PX - 1.02, PX + 1.02, y0 + 0.02, y1 - 0.02, 0.035, 0.050, "b", turn=1)
with s.near(35):
    for k in range(47):
        y = y0 + 0.1 + k * 0.2
        s.quad(IRON, (PX - 1.02, y, 0.0515), (PX + 1.02, y, 0.0515), (PX + 1.02, y + 0.012, 0.0515), (PX - 1.02, y + 0.012, 0.0515))
for g in (-1, 1):
    x = PX + g * 1.17
    rise = lambda t: 0.98 + 0.34 * math.sin(math.pi * t)
    s.tube(GREEN, [(x, y0 + 0.35 + (y1 - y0 - 0.7) * t, rise(t)) for t in np.linspace(0, 1, 13)], 0.035, 6)
    s.tube(GREEN, [(x, y0 + 0.35 + (y1 - y0 - 0.7) * t, rise(t) * 0.52) for t in np.linspace(0, 1, 9)], 0.018, 4)
    for t in np.linspace(0, 1, 9):
        y = y0 + 0.35 + (y1 - y0 - 0.7) * t
        s.box(GREEN, x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.03, rise(t), "tb")
    with s.near(40):
        for t in np.linspace(0.0625, 0.9375, 8):
            y = y0 + 0.35 + (y1 - y0 - 0.7) * t; r = 0.36
            s.tube(GREEN, [(x, y + r * math.cos(q), rise(t) * 0.52 + 0.02 + r * math.sin(q) * 1.05) for q in np.linspace(0, math.pi, 9)], 0.012, 4)
            s.tube(GREEN, [(x, y + r * math.cos(q), 0.06 + 0.30 * math.sin(q)) for q in np.linspace(0, math.pi, 9)], 0.012, 4)
    for y in (y0 + 0.12, y1 - 0.12):
        s.block(STONE, x - 0.22, x + 0.22, y - 0.22, y + 0.22, 0, 1.12, 0.02, "b"); s.box(STONE, x - 0.22, x + 0.22, y, y + 0.22, 0, 1.12, "fb"); s.box(STONE, x - 0.27, x + 0.27, y - 0.27, y + 0.27, 1.12, 1.24, "")
        s.lathe(STONE, x, y, [(0.15, 1.24), (0.17, 1.36), (0.10, 1.48), (0.0, 1.52)], 8)
for k in range(26):                                            # reeds in the shallows
    t = rng.choice((0.35, 0.5, 2.7, 3.6, 5.8)) + rng.uniform(-0.16, 0.16); x, y = shore(t, -rng.uniform(0.3, 1.2))
    for j in range(7):
        a = rng.uniform(0, 6.28); r = rng.uniform(0.02, 0.18); l = rng.uniform(0.5, 1.15); e = Vector((math.cos(a), math.sin(a)))
        p = (x + e.x * r, y + e.y * r)
        s.add(LEAF, [(p[0] - e.y * 0.012, p[1] + e.x * 0.012, wz), (p[0] + e.y * 0.012, p[1] - e.x * 0.012, wz), (p[0] + e.x * l * 0.12, p[1] + e.y * l * 0.12, wz + l * 0.7), (p[0] + e.x * l * 0.36, p[1] + e.y * l * 0.36, wz + l)], [(0, 1, 2, -1), (2, 1, 3, -1)])
s.flush("Park pond")

# ---------------------------------------------------------------- the bandstand
OCT = lambda r: [(BX + r * math.cos(math.radians(22.5 + 45 * k)), BY + r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
s.sweep(STONE, OCT(4.75), [(0.10, 0.0), (0.10, 0.14), (0.0, 0.18), (0.0, 0.76), (0.10, 0.80), (0.10, 0.92), (-0.5, 0.93)], closed=True)
s.prism("Old timber", OCT(4.45), 0.90, 0.935, "z", sides=False)
with s.near(60):                                               # sunk panels in the stone, a drain grille on each
    for k in range(8):
        a, c = V2(OCT(4.75)[k]), V2(OCT(4.75)[(k + 1) % 8])
        if k == 5:
            continue
        with s.turn(a.x, a.y, 0, math.degrees(math.atan2(*(c - a).yx))):
            L = (c - a).length
            for g in (0.25, 0.75):
                o = F._outline(L * g - 0.72, L * g + 0.72, 0.26, 0.68)
                s.ring(STONE, o, F._inset(o, 0.06), -0.03, 0.0)
EZ = 4.25
cols = OCT(4.35)
for x, y in cols:
    s.lathe(GREEN, x, y, [(0.13, 0.93), (0.13, 1.10), (0.075, 1.16), (0.062, 1.9), (0.055, 3.55), (0.09, 3.62), (0.075, 3.70), (0.13, 3.92), (0.13, 3.98)], 8)
for k in range(8):
    a, c = V2(cols[k]), V2(cols[(k + 1) % 8]); d = c - a; L = d.length
    with s.turn(a.x, a.y, 0, math.degrees(math.atan2(d.y, d.x))):
        s.box(GREEN, 0, L, -0.07, 0.07, 3.98, 4.28, "lr")
        for g in (0, 1):                                       # curved brackets, a ring in each
            q = lambda u: u if g == 0 else L - u
            s.tube(GREEN, [(q(0.06), 0, 3.05), (q(0.16), 0, 3.48), (q(0.46), 0, 3.80), (q(0.92), 0, 3.96)], 0.022, 4)
            with s.near(70):
                s.tube(GREEN, [(q(0.24 + 0.13 * math.cos(t)), 0, 3.76 + 0.13 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)[:-1]], 0.013, 4, closed=True)
                s.tube(GREEN, [(q(0.50 + 0.07 * math.cos(t)), 0, 3.87 + 0.07 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]], 0.011, 4, closed=True)
        with s.near(60):                                       # the lace that hangs from the beam
            for j in range(17):
                u = L * (j + 0.5) / 17
                s.add(GREEN, [(u - 0.085, -0.075, 3.99), (u + 0.085, -0.075, 3.99), (u + 0.03, -0.075, 3.89), (u, -0.075, 3.83), (u - 0.03, -0.075, 3.89)], [(0, 4, 2, 1), (4, 3, 2, -1)])
        if k != 5:                                             # rails: not where the steps come up
            for z in (1.08, 1.86):
                s.tube(GREEN, [(0, 0, z), (L, 0, z)], 0.022 if z > 1.5 else 0.014, 4)
            for j in range(1, 24):
                u = L * j / 24
                s.quad(GREEN, (u - 0.008, 0.006, 1.08), (u + 0.008, -0.006, 1.08), (u + 0.008, -0.006, 1.86), (u - 0.008, 0.006, 1.86))
        for j in range(6):                                     # bulbs under the eaves: more have gone than are left
            u = L * (j + 0.5) / 6; on = rng.random() < 0.42
            if on:
                bulbs(s, BULB, [(u, -0.42, 4.06)], 0.05)
            else:
                ball_(s, "Window glass", u, -0.42, 4.06, 0.045, 4, 5)
            s.lathe(IRON, u, -0.42, [(0.03, 4.10), (0.03, 4.20)], 5)
prof = [(0.55, EZ - 0.02), (0.58, EZ + 0.08), (0.20, EZ + 0.26), (-0.8, EZ + 0.62), (-1.9, EZ + 1.10), (-2.8, EZ + 1.85), (-3.32, EZ + 2.75), (-3.5, EZ + 3.15), (-3.42, EZ + 3.25), (-3.42, EZ + 3.35)]
s.sweep("Verdigris", OCT(4.42), prof, closed=True)
s.sweep(WHITE, OCT(4.42), [(0.5, EZ - 0.03), (-1.4, EZ + 0.35), (-3.6, EZ + 0.62)][::-1], closed=True)
s.sweep(GREEN, OCT(4.42), [(0.56, EZ - 0.10), (0.60, EZ - 0.10), (0.60, EZ + 0.09), (0.56, EZ + 0.09)], closed=True)
ap = math.cos(math.radians(22.5))
for k in range(8):                                             # rolls down the hips
    a = math.radians(22.5 + 45 * k)
    s.tube("Verdigris", [(BX + (4.42 + o / ap) * math.cos(a), BY + (4.42 + o / ap) * math.sin(a), z + 0.02) for o, z in prof[1:8]], 0.035, 4)
T = EZ + 3.3
s.lathe(GREEN, BX, BY, [(0.62, T), (0.62, T + 0.12), (0.45, T + 0.16), (0.45, T + 0.75), (0.66, T + 0.82), (0.66, T + 0.90), (0.40, T + 1.15), (0.14, T + 1.55), (0.06, T + 1.75)], 8)
s.lathe("Hotel brass" if "Hotel brass" in MATS else "Verdigris", BX, BY, [(0.0, T + 1.70), (0.13, T + 1.82), (0.0, T + 1.96), (0.02, T + 1.96), (0.02, T + 2.9), (0.0, T + 2.95)], 8)
s.tube("Verdigris", [(BX - 0.45, BY, T + 2.55), (BX + 0.5, BY, T + 2.55)], 0.014, 4)
s.prism("Verdigris", [(BX + 0.25, T + 2.42), (BX + 0.62, T + 2.55), (BX + 0.25, T + 2.68)], BY - 0.01, BY + 0.01, "y", ends=2)
s.prism("Verdigris", [(BX - 0.62, T + 2.40), (BX - 0.40, T + 2.55), (BX - 0.62, T + 2.72)], BY - 0.01, BY + 0.01, "y", ends=2)
with s.turn(BX, BY - 4.75 * ap, 0, 0):                         # five steps
    for k in range(5):
        s.box(STONE, -1.25, 1.25, -0.30 * (5 - k), 0.1, 0.155 * k, 0.155 * (k + 1), "kb")
    for g in (-1, 1):
        s.box(STONE, g * 1.42 - 0.17, g * 1.42 + 0.17, -1.55, 0.05, 0, 0.42, "kb")
        s.tube(GREEN, [(g * 1.42, -1.42, 0.42), (g * 1.42, -1.42, 1.18), (g * 1.42, -0.1, 1.86), (g * 1.42, 0.3, 1.86)], 0.022, 5)
s.lathe(IRON, BX, BY, [(0.015, 3.55), (0.015, EZ + 0.6)], 4); s.lathe(IRON, BX, BY, [(0.255, 3.42), (0.26, 3.44), (0.20, 3.50), (0.10, 3.57), (0.05, 3.60), (0.05, 3.68), (0.0, 3.69)], 18); ball_(s, BULB, BX, BY, 3.42, 0.07, 5, 8)
light("point", (BX, BY, G + 3.3), kelvin(2600), 1300, "night", 0.12, name="Bandstand lamp")
for k in range(4):
    a = math.radians(45 * 2 * k + 45)
    light("point", (BX + 4.75 * math.cos(a), BY + 4.75 * math.sin(a), G + 3.95), kelvin(2500), 260, "night", 0.2, name="Bandstand bulbs")
with s.near(60):                                               # chairs left stacked, a music stand that nobody took in
    for k, (x, y, yaw, m) in enumerate(((BX + 2.2, BY + 2.4, 200, 4), (BX + 2.9, BY + 1.6, 215, 3), (BX - 2.6, BY + 2.0, 150, 5))):
        with s.turn(x, y, 0.935, yaw):
            for j in range(m):
                z = j * 0.09
                s.box("Old timber", -0.21, 0.21, -0.2, 0.2, 0.43 + z, 0.455 + z, ""); s.box("Old timber", -0.21, 0.21, 0.19 + j * 0.012, 0.21 + j * 0.012, 0.70 + z, 0.86 + z, "")
                for q in (-0.2, 0.2):
                    s.box(IRON, q - 0.011, q + 0.011, 0.19 + j * 0.012, 0.212 + j * 0.012, 0.0 + z, 0.86 + z, "b"); s.box(IRON, q - 0.011, q + 0.011, -0.2, -0.178, 0.0 + z, 0.43 + z, "tb")
    s.tube(IRON, [(BX - 0.6, BY - 0.9, 0.95), (BX - 0.6, BY - 0.9, 2.0)], 0.012, 5)
    for a in (0.4, 2.5, 4.6):
        s.tube(IRON, [(BX - 0.6, BY - 0.9, 1.15), (BX - 0.6 + 0.25 * math.cos(a), BY - 0.9 + 0.25 * math.sin(a), 0.95)], 0.009, 4)
    s.quad(IRON, (BX - 0.85, BY - 0.98, 1.95), (BX - 0.35, BY - 0.98, 1.95), (BX - 0.35, BY - 0.82, 2.28), (BX - 0.85, BY - 0.82, 2.28)); s.box(IRON, BX - 0.86, BX - 0.34, BY - 1.03, BY - 0.98, 1.94, 1.955, "")
    for q, e in ((-0.82, 0.0), (-0.59, 0.012)):
        s.quad(WHITE, (BX + q, BY - 0.986, 1.957), (BX + q + 0.21, BY - 0.986, 1.957 + e), (BX + q + 0.21, BY - 0.862, 2.21 + e), (BX + q, BY - 0.862, 2.21))
s.flush("Bandstand")

# ---------------------------------------------------------------- the lamps
LAMPS = [(-31.6, 164.5), (-23.4, 170.0), (-28.2, 181.3), (-12.0, 180.9), (-25.4, 193.0), (20.6, 204.9), (-8.6, 212.0), (30.6, 188.3), (52.0, 185.4), (70.0, 187.0), (39.6, 193.0), (-96.0, 195.0), (-63.9, 204.6), (-46.0, 207.7), (-90.3, 176.0), (-64.0, 171.4),
         (33.6, 164.2), (41.6, 176.4), (40.2, 207.5), (62.6, 205.9), (86.5, 201.2)]
for i, (x, y) in enumerate(LAMPS):
    dead = i == 4
    with s.turn(x, y, 0, 0):                                   # what is seen from across the gardens
        s.lathe(IRON, 0, 0, [(0.09, 0.0), (0.05, 0.9), (0.03, 3.1)], 4)
        if not dead:
            s.lathe(LIT, 0, 0, [(0.0, 3.53), (0.07, 3.55), (0.09, 3.66), (0.0, 3.67)], 4)
    with near(55):
        with at(x, y, G, rng.uniform(0, 90)): S.lamp("old")
    if not dead:
        light("point", (x, y, G + 3.45), kelvin(2480), 6000, "night", 0.06, name="Old lamp")
s.flush("Park lamp")

# ---------------------------------------------------------------- the keeper
s.lathe(STONE, SX, SY, [(3.1, 0.0), (3.1, 0.20), (2.95, 0.23), (2.7, 0.23), (2.7, 0.10)], 24); s.lathe("Street earth", SX, SY, [(2.7, 0.14), (0.0, 0.2)], 20)
s.box(STONE, SX - 0.45, SX + 0.45, SY - 0.45, SY + 0.45, 0.1, 1.6, "b"); s.lathe("Verdigris", SX, SY, [(0.28, 1.6), (0.22, 2.9), (0.13, 3.1), (0.0, 3.6)], 6)
with near(130):
    with at(SX, SY, G + 0.12): S.statue()
for a in (-60, -120):
    p = (SX + 2.0 * math.cos(math.radians(a)), SY + 2.0 * math.sin(math.radians(a)))
    s.box(IRON, p[0] - 0.11, p[0] + 0.11, p[1] - 0.09, p[1] + 0.09, 0.15, 0.33, "b")
    light("spot", (*p, G + 0.42), kelvin(3000), 1100, "night", 0.08, aim=(SX, SY, G + 2.9), angle=60, blend=0.9, name="Statue light")
with near(70):
    for k in range(16):
        a = k * math.pi / 8 + 0.1
        bush(SX + 2.25 * math.cos(a), SY + 2.25 * math.sin(a), G + 0.12, 0.5 + 0.1 * (k % 3), k % 4, k * 40)

# ---------------------------------------------------------------- the glasshouse
hx0, hy0, hx1, hy1 = HOUSE


def palm(x, y, z, h=2.3, seed=0, reach_=1.0, tub=True):
    r = random.Random(seed)
    if tub:
        s.lathe("Old timber", x, y, [(0.30, z), (0.36, z + 0.5), (0.32, z + 0.5), (0.0, z + 0.45)], 10)
    if h > 3:
        s.tube("Old timber", [(x, y, z), (x + 0.1, y, z + h * 0.3), (x + 0.05, y, z + h * 0.62)], 0.10, 6); z0 = z + h * 0.6
    else:
        z0 = z + 0.4
    for k in range(12):
        a = k * 2.4 + r.uniform(-0.3, 0.3); reach, top = reach_ * r.uniform(0.75, 1.25), (z + h - z0) * r.uniform(0.55, 1.0)
        u = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-u.y, u.x, 0)); o = Vector((x, y, z0))
        p = [o + u * reach * t ** 1.4 + Vector((0, 0, top * (1.9 * t - 1.35 * t ** 2.4))) for t in np.linspace(0, 1, 9)]
        s.tube(LEAF, p[::2], 0.012, 3)
        for j in range(2, 9):
            d = (p[j] - p[j - 1]).normalized(); l = (0.42 * math.sin(math.pi * (j - 0.6) / 8.4) + 0.08) * reach_
            for g in (-1, 1):
                e = p[j] + (w * g * 0.85 + d * 0.6 - Vector((0, 0, 0.32))) * l
                s.add(LEAF, [tuple(p[j] - d * 0.04), tuple(p[j].lerp(e, 0.45) + d * 0.045), tuple(e), tuple(p[j].lerp(e, 0.4) - d * 0.045)], [(0, 1, 2, 3)])


def shell_(x0, x1, half, top, base=0.75, ends=(True, True), bays=1.15):
    """A run of glass between two ends, across the house's middle line: iron ribs, purlins, one sheet of glass a bay high."""
    cy = (hy0 + hy1) / 2
    pr = [(half, base), (half, top * 0.50), (half * 0.93, top * 0.66), (half * 0.74, top * 0.83), (half * 0.42, top * 0.95), (0.0, top)]
    n = max(1, round((x1 - x0) / bays))
    full = pr + [(-y, z) for y, z in pr[-2::-1]]
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        s.tube(WHITE, [(x, cy - y, z) for y, z in full], 0.028 if i in (0, n) else 0.020, 4)
    for y, z in full:
        s.box(WHITE, x0, x1, cy - y - 0.022, cy - y + 0.022, z - 0.022, z + 0.022, "lr")
    for (ya, za), (yb, zb) in zip(full, full[1:]):
        s.quad("Window glass", (x0, cy - ya, za), (x1, cy - ya, za), (x1, cy - yb, zb), (x0, cy - yb, zb))
    for y, d in ((half, -1), (-half, 1)):
        s.box(BRICK, x0, x1, cy - y - 0.12, cy - y + 0.12, 0, base - 0.08, "tblr"); s.box(STONE, x0, x1, cy - y - 0.17, cy - y + 0.17, base - 0.08, base, "blr")
    for x, on, d in ((x0, ends[0], -1), (x1, ends[1], 1)):
        if not on:
            continue
        o = [(cy - y, z) for y, z in full]
        v = [(x, y, z) for y, z in o]
        s.add("Window glass", v, [(i, j, k, -1) for i, j, k in F._tess([(p[1], p[2]) for p in v])])
        s.box(BRICK, x - 0.12, x + 0.12, cy - half, cy + half, 0, base - 0.08, "tb"); s.box(STONE, x - 0.17, x + 0.17, cy - half - 0.17, cy + half + 0.17, base - 0.08, base, "b")
        for k in range(1, 8):
            y = -half + 2 * half * k / 8
            zt = np.interp(abs(y), [p[0] for p in pr[::-1]], [p[1] for p in pr[::-1]])
            s.box(WHITE, x - 0.018, x + 0.018, cy + y - 0.016, cy + y + 0.016, base, zt, "tb")
        s.box(WHITE, x - 0.02, x + 0.02, cy - half, cy + half, top * 0.5 - 0.03, top * 0.5 + 0.03, "")


mx0, mx1 = 81.6, 87.0
shell_(hx0 + 0.3, mx0, 3.9, 4.6, ends=(True, False)); shell_(mx1, hx1 - 0.3, 3.9, 4.6, ends=(False, True)); shell_(mx0, mx1, 4.6, 7.2)
cy = (hy0 + hy1) / 2
s.lathe(WHITE, (mx0 + mx1) / 2, cy, [(0.55, 7.1), (0.55, 7.6), (0.75, 7.65), (0.4, 8.1), (0.08, 8.4), (0.03, 9.3)], 8)
for k in range(11):                                            # iron crest along the ridges
    for x0, x1, z in ((hx0 + 0.4, mx0 - 0.1, 4.6), (mx1 + 0.1, hx1 - 0.4, 4.6)):
        x = x0 + (x1 - x0) * k / 10
        s.add(WHITE, [(x - 0.10, cy, z), (x + 0.10, cy, z), (x, cy, z + 0.26)], [(0, 1, 2, -1)])
with s.turn((mx0 + mx1) / 2, cy - 4.6, 0, 0):                  # its porch and doors
    for g in (-1, 1):
        s.box(WHITE, g * 0.95 - 0.06, g * 0.95 + 0.06, -0.16, 0.02, 0, 2.62, "b")
        a, c = sorted((g * 0.02, g * 0.88))
        o = F._outline(a, c, 0.03, 2.42)
        s.ring(WHITE, o, [(a + 0.09, 0.75), (c - 0.09, 0.75), (c - 0.09, 2.33), (a + 0.09, 2.33)], -0.15, -0.10)
        s.flat("Window glass", F._inset(o, 0.06), -0.125)
        s.box(IRON, g * 0.10 - 0.012, g * 0.10 + 0.012, -0.21, -0.15, 1.02, 1.22, "k")
    s.box(WHITE, -1.05, 1.05, -0.20, 0.02, 2.45, 2.62, ""); s.prism(WHITE, [(-1.15, 2.62), (1.15, 2.62), (0, 3.25)], -0.24, 0.0)
    s.box(STONE, -1.2, 1.2, -0.65, -0.05, 0, 0.05, "b")
s.prism("Paving", [(hx0 + 0.4, cy - 3.8), (hx1 - 0.4, cy - 3.8), (hx1 - 0.4, cy + 3.8), (hx0 + 0.4, cy + 3.8)], 0.0, 0.012, "z")
s.reach = 85
for i, (x, y, h, r) in enumerate(((84.3, cy + 0.3, 6.1, 1.9), (82.8, cy + 2.6, 4.2, 1.5), (86.0, cy + 2.7, 3.9, 1.4), (77.2, cy + 0.2, 3.7, 1.3), (91.4, cy - 0.1, 3.8, 1.4), (79.6, cy + 1.9, 2.4, 0.9), (89.0, cy + 1.6, 2.6, 0.9), (75.6, cy - 1.8, 2.2, 0.8), (93.0, cy + 1.9, 2.3, 0.8))):
    palm(x, y, 0.012, h, i, r, i != 0)
s.lathe(STONE, 84.3, cy + 0.3, [(1.1, 0.0), (1.1, 0.45), (0.95, 0.48), (0.95, 0.38), (0, 0.42)], 16)
for x0, x1 in ((hx0 + 0.9, mx0 - 0.4), (mx1 + 0.4, hx1 - 0.9)):   # staging down the front, pots on it
    y = cy - 3.2
    s.box("Old timber", x0, x1, y - 0.42, y + 0.42, 0.86, 0.90, "")
    for x in np.linspace(x0 + 0.1, x1 - 0.1, 5):
        s.box(IRON, x - 0.02, x + 0.02, y + 0.34, y + 0.38, 0, 0.86, "tb")
    for k in range(int((x1 - x0) / 0.42)):
        x = x0 + 0.25 + k * 0.42; q = rng.uniform(-0.2, 0.2); r = rng.uniform(0.08, 0.13)
        s.lathe("Stucco red", x, y + q, [(r * 0.7, 0.90), (r, 0.90 + r * 1.7), (r * 1.1, 0.90 + r * 1.7), (r * 1.1, 0.90 + r * 2.1), (0, 0.90 + r * 1.9)], 7)
        for j in range(6):
            a = rng.uniform(0, 6.28); l = rng.uniform(0.2, 0.5); u = Vector((math.cos(a), math.sin(a))); z = 0.9 + r * 1.9
            s.add(LEAF, [(x - u.y * 0.03, y + q + u.x * 0.03, z), (x + u.y * 0.03, y + q - u.x * 0.03, z), (x + u.x * l * 0.45 + u.y * 0.05, y + q + u.y * l * 0.45 - u.x * 0.05, z + l * 0.8), (x + u.x * l, y + q + u.y * l, z + l * 0.7)], [(0, 1, 2, -1), (0, 2, 3, -1)])
s.reach = 0
for x in (77.6, 84.3, 91.0):
    z = 3.75 if x != 84.3 else 5.0
    s.box(IRON, x - 0.65, x + 0.65, cy - 1.45, cy - 1.31, z, z + 0.05, ""); s.box(TUBE, x - 0.6, x + 0.6, cy - 1.42, cy - 1.34, z - 0.03, z, "t")
    s.tube(IRON, [(x, cy - 1.38, z), (x, cy - 1.38, z + 0.75)], 0.01, 3)
    light("point", (x, cy - 1.4, G + z - 0.2), (0.72, 1.0, 0.86), 750, "night", 0.3, name="Glasshouse light")
s.flush("Glasshouse")
with near(40), shops.bags("Palm house", fine=20) as (bag, fine_):
    with bag.at((mx0 + mx1) / 2, cy - 4.6, G, 0):
        shops.channel(bag, "PALM HOUSE", 0, -0.262, 2.72, 0.17, "chip:green", "steel", 0.012)

# ---------------------------------------------------------------- the refreshment hut, shut
with s.turn(9.0, 214.1, 0, 0):
    w, d, h = 5.4, 3.4, 2.65
    for x, y, yaw, L in ((-w / 2, 0, 0, w), (w / 2, 0, 90, d), (w / 2, d, 180, w), (-w / 2, d, 270, d)):
        with s.turn(x, y, 0, yaw):
            hole = [(0.45, 2.55, 1.05, 2.25, 0), (2.85, 4.95, 1.05, 2.25, 0)] if yaw == 0 else [(1.0, 1.95, 0.0, 2.1, 0)] if yaw == 90 else []
            s.wall(GREEN, 0, L, 0.12, h, hole)
            s.box(BRICK, -0.04, L + 0.04, -0.04, 0, 0, 0.16, "kb")
            for a, c, z, z1, _ in hole:
                s.box(GREEN, a, c, 0.02, 0.06, z, z1, "k")     # shutters down, battens across, a bar and a padlock
                n = round((c - a) / 0.15)
                with s.near(45):
                    for k in range(1, n):
                        q = a + (c - a) * k / n
                        s.quad(IRON, (q - 0.004, 0.018, z), (q + 0.004, 0.018, z), (q + 0.004, 0.018, z1), (q - 0.004, 0.018, z1))
                s.box(WHITE, a - 0.09, c + 0.09, -0.035, 0.01, z1, z1 + 0.10, "k")
                for q in (a - 0.09, c):
                    s.box(WHITE, q, q + 0.09, -0.035, 0.01, z if yaw == 0 else 0.0, z1, "k")
                if yaw == 0:
                    s.box("Old timber", a - 0.12, c + 0.12, -0.34, 0.02, z - 0.07, z - 0.02, "")
                    for q in (a + 0.2, c - 0.2):
                        s.prism(GREEN, [(-0.28, z - 0.07), (0, z - 0.07), (0, z - 0.38)], q - 0.025, q + 0.025, "x", ends=2)
                    s.box(IRON, a - 0.05, c + 0.05, -0.012, 0.018, z + 0.55, z + 0.61, "k"); s.box("Shop steel", (a + c) / 2 - 0.035, (a + c) / 2 + 0.035, -0.04, -0.012, z + 0.46, z + 0.56, "k")
            with s.near(45):
                for k in range(1, int((h - 0.12) / 0.17)):     # weatherboards
                    z = 0.12 + k * 0.17
                    x = 0.0
                    for a, c in [(q[0] - 0.09, q[1] + 0.09) for q in hole if q[2] - 0.1 < z < q[3] + 0.1] + [(L, L)]:
                        if a > x:
                            s.quad(IRON, (x, -0.004, z), (a, -0.004, z), (a, -0.004, z + 0.012), (x, -0.004, z + 0.012))
                        x = c
    e = 0.62
    s.add("Slate", [(-w / 2 - e, -e, h - 0.05), (w / 2 + e, -e, h - 0.05), (w / 2 + e, d + e, h - 0.05), (-w / 2 - e, d + e, h - 0.05), (-w / 2 + 1.5, d / 2, h + 1.35), (w / 2 - 1.5, d / 2, h + 1.35)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5, -1), (3, 0, 4, -1)])
    s.quad(WHITE, (-w / 2 - e, d + e, h - 0.07), (w / 2 + e, d + e, h - 0.07), (w / 2 + e, -e, h - 0.07), (-w / 2 - e, -e, h - 0.07))
    pth = [(-w / 2 - e, d + e), (-w / 2 - e, -e), (w / 2 + e, -e), (w / 2 + e, d + e)]
    s.sweep(WHITE, pth, [(0.0, h - 0.20), (0.03, h - 0.20), (0.03, h - 0.02), (0.0, h - 0.02)], closed=True)
    with s.near(45):                                           # a fretted edge
        for a, c in zip(pth, pth[1:] + pth[:1]):
            u = V2(c) - V2(a); n = round(u.length / 0.16); u = u / n
            for k in range(n):
                p, q = V2(a) + u * k, V2(a) + u * (k + 1); m = (p + q) / 2
                s.add(WHITE, [(*p, h - 0.20), (*q, h - 0.20), (*m, h - 0.31)], [(0, 2, 1, -1)])
    s.tube("Shop steel", [(-w / 2 + 1.5, d / 2, h + 1.37), (w / 2 - 1.5, d / 2, h + 1.37)], 0.06, 4)
    s.box("Shop steel", 1.2, 1.5, d / 2 + 0.3, d / 2 + 0.6, h + 0.7, h + 1.8, "b"); s.box(WHITE, -1.9, 1.9, -0.30, -0.24, h + 0.02, h + 0.56, "")
    for q in (-1.6, 1.6):
        s.box(IRON, q - 0.02, q + 0.02, -0.24, 0.3, h + 0.2, h + 0.24, "")
    with s.near(50):                                           # tables folded against the end, chairs in a chain
        for k in range(4):
            s.box("Old timber", -w / 2 - 0.12 - k * 0.06, -w / 2 - 0.09 - k * 0.06, 0.5, 1.4, 0.03, 0.95, "")
    F.porch(s, w / 2 - 0.25, 2.35, 0, 0.2, 60)
with shops.bags("Hut sign", fine=60) as (bag, fine_):
    with bag.at(9.0, 214.1, G, 0):
        shops.channel(bag, "REFRESHMENTS", 0, -0.315, 2.65 + 0.14, 0.30, "chip:green", "steel", 0.012, fit=3.4)
s.flush("Park hut")

# ---------------------------------------------------------------- the rose garden, and beds
for qx in (-1, 1):
    for qy in (-1, 1):
        x0, x1 = sorted((30 + qx * 1.4, 30 + qx * 7.4)); y0, y1 = sorted((198.5 + qy * 1.3, 198.5 + qy * 5.6))
        s.prism("Street earth", [(x0 + 0.3, y0 + 0.3), (x1 - 0.3, y0 + 0.3), (x1 - 0.3, y1 - 0.3), (x0 + 0.3, y1 - 0.3)], 0.0, 0.05, "z")
        with near(95), at(0, 0, G):
            S.hedge([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], 0.62, 0.42)
        with near(60):
            for i in range(4):
                for j in range(2):
                    bush(x0 + 1.05 + i * 1.3, y0 + 1.2 + j * 1.8, G + 0.04, rng.uniform(0.7, 1.0), rng.randrange(4), rng.uniform(0, 360))
s.lathe(STONE, 30, 198.5, [(0.52, 0.0), (0.52, 0.14), (0.36, 0.20), (0.22, 0.34), (0.20, 0.78), (0.34, 0.86), (0.22, 0.95), (0.42, 1.12), (0.62, 1.42), (0.66, 1.46), (0.60, 1.48), (0.5, 1.38), (0.0, 1.34)], 14)
bush(30, 198.5, G + 1.3, 0.75, 2)
s.flush("Park beds")

# ---------------------------------------------------------------- what grows
TREES = [("plane", -36.5, 165.8, 13.5), ("plane", -17.0, 171.0, 14.0), ("plane", 2.0, 176.0, 13.0), ("plane", 22.5, 178.0, 12.5), ("plane", -50.0, 214.0, 14.5), ("plane", 52.0, 196.0, 13.0), ("plane", -97.5, 178.0, 13.0),
         ("lime", 8.0, 192.8, 10.0), ("lime", 64.0, 183.0, 10.5), ("lime", -26.0, 209.5, 11.0), ("lime", -70.0, 214.0, 10.0),
         ("bare", -35.0, 194.0, 11.0), ("bare", 26.0, 164.8, 10.5), ("bare", 84.5, 219.5, 10.0), ("bare", -88.0, 213.0, 11.0),
         ("pine", -98.0, 222.0, 12.0), ("pine", -92.0, 165.0, 11.0), ("pine", 102.0, 217.5, 11.5)]
for i, (kind, x, y, h) in enumerate(TREES):
    if not clear((x, y), 0.5):
        print("TREE in the way", kind, x, y, round(off((x, y)), 2))
    with at(x, y, G, i * 77.0): S.tree(kind, h, i, dict(plane=0.35, lime=0.5).get(kind))
banks = 0
for k in range(900):                                           # evergreens in banks along the railings and behind the paths
    side = rng.random()
    if side < 0.45: p = (rng.uniform(-100, 112), 227.3 - abs(rng.gauss(0, 2.4)) - 1.6)
    elif side < 0.62: p = (-103.8 + abs(rng.gauss(0, 2.0)) + 1.6, rng.uniform(162, 225))
    elif side < 0.80: p = (rng.uniform(-100, 56), 160.1 + abs(rng.gauss(0, 1.0)) + 1.5)
    else:
        c = rng.choice(((-34, 187), (-100, 170), (4, 222), (55, 215), (68, 216), (72, 196), (-70, 213), (16, 171), (98, 222), (-20, 219)))
        p = (rng.gauss(c[0], 2.2), rng.gauss(c[1], 1.7))
    if banks < 150 and clear(p, 1.0):
        banks += 1
        bush(*p, G - 0.03, rng.uniform(1.3, 2.7), rng.randrange(4), rng.uniform(0, 360))
print("shrubs", banks)

# ---------------------------------------------------------------- benches, bins, boards
for k, deg in enumerate((200, 290, 335, 15, 110)):    # round the bandstand, looking in
    a = math.radians(deg); p = (BX + 12.6 * math.cos(a), BY + 12.6 * math.sin(a))
    if off(p) > 0.3:
        with near(60):
            with at(*p, G + 0.01, deg - 90): S.bench(1.8, True, None, k)
for k, (x, y, yaw) in enumerate(((-70.5, 204.3, 0), (-52.0, 204.6, 0), (-50.0, 169.6, 180), (18.5, 188.4, 0), (46.0, 184.0, 180), (29.4, 171.5, 90), (42.6, 171.5, 270), (79.0, 201.0, 180), (92.0, 201.0, 180))):
    if off((x, y)) < 0.25: print("BENCH in the way", x, y, round(off((x, y)), 2))
    with near(60):
        with at(x, y, G + 0.01, yaw): S.bench(1.8, True, None, k)
with near(70):
    for x, y in ((-23.5, 201.5), (33.2, 180.0), (14.2, 214.2), (77.0, 187.4)):
        if off((x, y)) < 0.2: print("BIN in the way", x, y)
        with at(x, y, G): S.bin_cast("green")
    with at(-1.0, 183.2, G, 20): S.drinking_fountain()
for x, y, yaw in ((-32.6, 162.2, 0), (32.6, 162.3, 0), (83.6, 191.6, 48)):    # glazed notice boards by the gates
    with s.turn(x, y, 0, yaw):
        for q in (-0.55, 0.55):
            s.box(GREEN, q - 0.04, q + 0.04, -0.04, 0.04, 0, 1.95, "b")
        s.box(GREEN, -0.55, 0.55, -0.05, 0.05, 1.0, 1.85, ""); s.box(WHITE, -0.47, 0.47, -0.055, -0.05, 1.07, 1.66, "k"); s.prism(GREEN, [(-0.72, 1.90), (0.72, 1.90), (0, 2.18)], -0.14, 0.14)
        with s.near(30):
            for k in range(7):
                s.box(IRON, -0.40, 0.40 - rng.uniform(0, 0.4), -0.057, -0.055, 1.50 - k * 0.055, 1.515 - k * 0.055, "k")
    a = math.radians(yaw)
    with near(45), shops.bags("Board words", fine=35) as (bag, fine_):
        with bag.at(x, y, G, yaw): shops.channel(bag, "GATES CLOSE AT DUSK", 0, -0.056, 1.72, 0.075, "chip:cream", "steel", 0.004, fit=0.98)
s.flush("Park boards")
cells = {}
for _ in range(1500):                                          # leaves: on the paths, and thicker under the trees
    if rng.random() < 0.55:
        k = rng.choice([t for t in TREES if t[0] in ("plane", "lime")]); p = (rng.gauss(k[1], 3.6), rng.gauss(k[2], 3.6))
    else:
        line, w, _r = rng.choice(PATHS); q = rng.choice(line); p = (q.x + rng.gauss(0, w * 0.4), q.y + rng.gauss(0, w * 0.4))
    if inside(p, LOT) and not inside(p, [shore(t, 0.5) for t in np.linspace(0, 6.283, 40)]) and (V2(p) - V2((BX, BY))).length > 6.6 and (V2(p) - V2((SX, SY))).length > 3.2 and not any(r[0] < p[0] < r[2] and r[1] < p[1] < r[3] for r in (HOUSE, HUT)):
        cells.setdefault((int(p[0] // 30), int(p[1] // 25)), []).append((*p, 0.038 if off(p) < 0 else 0.008))
for k, pts in cells.items():
    with near(60):
        with at(0, 0, G): S.puddle_leaves(pts, hash(k) % 97)
with near(45):
    with at(0, 0, G):
        for k, (a, c) in enumerate(((0.2, 1.12), (2.02, 2.95), (3.35, 4.26), (5.16, 6.1))):
            S.grass_tufts([shore(t, 0.74) for t in np.linspace(a, c, 11)], 0.7, k)
        S.grass_tufts([(-100, 160.65), (-34, 160.65)], 0.9, 3); S.grass_tufts([(-22, 160.65), (32, 160.65)], 0.9, 4)
sound("pond", (PX, PY + 6, 0.5), "loop_drip", 0.4)
sound("glasshouse tubes", (84, 208, 3), "loop_neon", 0.25)

# ---------------------------------------------------------------- looking
shot("gate", (-35.5, 151.0, 1.5), (-22, 176, 3.4), 22)
shot("band", (-22.8, 181.4, 1.6), (BX, BY, 3.3), 22)
shot("band2", (4.5, 187.4, 1.6), (BX, BY, 3.0), 24)
shot("inside", (BX + 0.6, BY - 2.5, 2.7), (BX - 8, BY + 9, 2.4), 20)
shot("pond", (-85.5, 174.0, 1.65), (-60, 188, 1.4), 22)
shot("bridge", (-62.0, 177.5, 1.65), (-62, 195, 1.5), 24)
shot("water", (-44, 172.0, 1.65), (-63, 188.5, 1.0), 26)
shot("statue", (38.5, 164.2, 1.65), (SX, SY + 1, 3.0), 24)
shot("glass", (74.0, 198.0, 1.65), (84, 209, 3.0), 22)
shot("glass2", (84.0, 203.2, 1.65), (84.6, 210, 2.7), 20)
shot("hut", (15.6, 208.4, 1.65), (9, 214.5, 1.9), 26)
shot("station", (71.0, 157.0, 1.5), (62, 180, 3.5), 22)
shot("main", (40, 187.0, 1.5), (0, 189, 2.6), 26)
shot("roses", (38.5, 208.8, 1.65), (28, 197, 1.0), 24)
shot("westgate", (-109, 192, 1.6), (-90, 199, 2.4), 24)
shot("north", (-9, 236, 1.6), (-11, 210, 2.8), 24)
shot("above", (-10, 118, 62), (-8, 196, 0), 26)
shot("above2", (150, 262, 58), (30, 192, 0), 26)
shot("hill", (-10, 330, 40), (-6, 195, 0), 34)
for o in list(C.scene.objects):                                # the finest twigs only where somebody can stand under them
    if o.name.startswith("Street tree") and o.get("reach", 0) == 50 and off(o.matrix_world.translation) > 3.4:
        bpy.data.objects.remove(o)
drains = [o for o in C.scene.objects if o.name.startswith("Street drain")]
C.view_layer.update()
spots = sorted({(round(o.matrix_world.translation.x, 1), round(o.matrix_world.translation.y, 1)) for o in drains})
for o in drains:                                               # every other gully
    if spots.index((round(o.matrix_world.translation.x, 1), round(o.matrix_world.translation.y, 1))) % 2:
        bpy.data.objects.remove(o)
thin_trees(); fade(drain=60, plate=45, grate=45, manhole=60)
import _lamps; _lamps.night()
done({"Paint colour": "Park green", "Stucco red": "Brick soot", "Park lantern": "Park lantern"})
