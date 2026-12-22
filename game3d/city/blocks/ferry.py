"""The ferry pier, x -202..-62: a small terminal of the 1930s with its waiting room lit and nobody in it, a gated pier out to a pontoon, the Kittiwake lying there with
all her lamps on, a harbour light on the corner of the canal mouth, and the promenade between them.

  AROUND=1 SAVE=0 SHOT=road,hall,... RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/ferry.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa: E402,F403
from _quay_kit import *  # noqa: E402,F403
import _quay_kit as W  # noqa: E402
import shops  # noqa: E402

RAIL, EDGE = -27.05, -27.75
CX, FY, BY = -140.0, -29.2, -36.2                         # the terminal: its middle, its front, its back
WALL_, NAVY = "Harbour render", "paint:blue"

b = block("ferry")
W.start("ferry")
seen_water()
glow("Opal lamp", kelvin(2800), 7, "night"); glow("Clock glass", kelvin(3300), 2.6, "night"); mat("Harbour render", "concrete_wall_007", 3.4, (0.36, 0.335, 0.285), (0.35, 0.95), normal=0.45, dirt=0.45, wear=0.0, stain=0.30, stain_scale=0.5, low=0.45)

# ================================================================ quay wall along the whole of it, and round the corner into the canal
with Q.turn(-202.0, EDGE - 0.02, 0):
    quay_wall(140.0, seed=12)
with Q.turn(-202.0, -26.3, 0, -90):
    quay_wall(1.47, seed=13)
with Q.turn(0, EDGE - 0.02, 0):
    for x in (-190.5, -164.5, -118.2, -104.0, -86.5, -66.0):
        W.ladder(x)
    for x in (-180, -172, -159, -114, -107, -101, -84, -78, -72):
        W.wall_ring(x)
    for x in (-188.6, -170.4, -116.4, -106.2, -88.6, -80.2, -70.2, -64.2):
        W.fender_pile(x, top=G - 0.05)
    for x in (-111.5, -109.5, -76.0, -74.0):
        W.tyre(x, -0.13, -0.75, 0.34)


# ================================================================ the terminal
def flank(east):
    """One wing's outline from the front door round to the back door, anticlockwise from above."""
    r, x0, x1 = 2.2, 1.3, 9.0; c = x1 - r
    a = [(-x0, FY), (-c, FY)] + [(-c - r * math.sin(q), FY - r + r * math.cos(q)) for q in np.linspace(0, math.pi / 2, 7)[1:]] + [(-x1, BY + r)] + [(-c - r * math.cos(q), BY + r - r * math.sin(q)) for q in np.linspace(0, math.pi / 2, 7)[1:]] + [(-x0, BY)]
    a = [(CX + x, y) for x, y in a]
    return [(2 * CX - x, y) for x, y in a][::-1] if east else a


def off(P, o, shut=False):
    q, out = [Vector(p) for p in P], []
    for i, p in enumerate(q):
        a = (p - q[i - 1]).normalized() if i or shut else None; c = (q[(i + 1) % len(q)] - p).normalized() if i < len(q) - 1 or shut else None
        d = ((a or c) + (c or a)); d.normalize(); k = 1 / max(0.6, d.dot(a or c)); out.append((p.x + d.y * o * k, p.y - d.x * o * k))
    return out


def band(m, P, z0, z1, o=0.0, inside=False):
    q = off(P, o)
    for p, r in zip(q, q[1:]):
        add(m, quad((*r, z0), (*p, z0), (*p, z1), (*r, z1)) if inside else quad((*p, z0), (*r, z0), (*r, z1), (*p, z1)))


def ledge(m, P, z, o0, o1, up=True):
    a, c = off(P, o0), off(P, o1)
    for i in range(len(P) - 1):
        add(m, quad((*a[i], z), (*c[i], z), (*c[i + 1], z), (*a[i + 1], z)) if up else quad((*a[i + 1], z), (*c[i + 1], z), (*c[i], z), (*a[i], z)))


ZS, ZH, ZR, ZP = G + 0.80, G + 2.62, 4.25, 4.62            # sill, head, roof, parapet
box(STONE, CX - 9.35, CX + 9.35, BY - 0.25, FY + 0.35, -0.75, G + 0.004, c=0)
for east in (0, 1):
    P = flank(east)
    band("paint:teal", P, G, ZS, 0.03); ledge("paint:teal", P, ZS, -0.16, 0.03)
    band(NAVY, P, ZS - 0.16, ZS - 0.02, 0.055); ledge(NAVY, P, ZS - 0.02, 0.0, 0.055); ledge(NAVY, P, ZS - 0.16, 0.0, 0.055, False)
    band(WALL_, P, ZH, ZP); ledge(WALL_, P, ZH, -0.16, 0.0, False)
    for z in (3.36, 3.58, 3.80):                          # three lines, because it was 1934 and everything was going somewhere
        band(NAVY, P, z, z + 0.075, 0.022); ledge(NAVY, P, z + 0.075, 0, 0.022); ledge(NAVY, P, z, 0, 0.022, False)
    band("Dressed stone", P, ZP, ZP + 0.09, 0.07); ledge("Dressed stone", P, ZP + 0.09, -0.25, 0.07); ledge("Dressed stone", P, ZP, 0, 0.07, False)
    band(WALL_, P, ZR, ZP + 0.09, -0.25, True)
    q = off(P, -0.2); add(LEAD, ([(*p, ZR) for p in q], [tuple(range(len(q)))]))
    band("Paint cream", P, G, ZS, -0.16, True); band("Paint cream", P, ZH, 3.42, -0.16, True)
    q = off(P, -0.1); add("Paint cream", ([(*p, 3.40) for p in q], [tuple(range(len(q)))[::-1]]))
    # steel windows: posts, two bars across each light, all the way round
    N, L_ = [], 0
    for p, r in zip(P, P[1:]):
        n = max(1, round(math.dist(p, r) / 1.28)); N += [tuple(Vector(p).lerp(Vector(r), i / n)) for i in range(n)]
    N += [P[-1]]; I = off(N, -0.09)
    for i, p in enumerate(I):
        add("Paint cream", bar((*p, ZS), (*p, ZH), 0.055, 0.075))
    for p, r in zip(I, I[1:]):
        add(PANE, quad((*p, ZS), (*r, ZS), (*r, ZH), (*p, ZH)))
        for z in (ZS + 0.02, ZH - 0.02):
            add("Paint cream", bar((*p, z), (*r, z), 0.05, 0.06))
        with Q.near(90):
            for z in (ZS + 0.61, ZS + 1.21):
                add("Paint cream", bar((*p, z), (*r, z), 0.028, 0.035))
    # behind the round ends: the office and the lavatories, blinds down
    s = 1 if east else -1; X_ = 5.8 if east else 5.4; D = off(N, -0.24)
    for p, r in zip(D, D[1:]):
        if s * (p[0] - CX) > X_ - 0.2 and s * (r[0] - CX) > X_ - 0.2:
            add("Curtain lit", quad((*p, ZS - 0.05), (*r, ZS - 0.05), (*r, ZH + 0.05), (*p, ZH + 0.05)))
    x = CX + s * X_
    add("Paint cream", cube(x, x + s * 0.12, BY + 0.17, FY - 0.17, 1.35, 3.42)); add("paint:teal", cube(x, x + s * 0.12, BY + 0.17, FY - 0.17, G, 1.35)); add(TIMBER, cube(x - s * 0.02, x, BY + 0.2, FY - 0.2, 1.33, 1.40), cube(x - s * 0.025, x, BY + 0.2, FY - 0.2, G, G + 0.16))

# ---- the middle: two pylons and a stepped tower with the clock
for y0, y1, s in ((FY - 0.2, FY + 0.38, 1), (BY - 0.38, BY + 0.2, -1)):
    for t in (-1, 1):
        box(WALL_, CX + t * 1.30, CX + t * 3.45, y0, y1, G, 7.0, c=0.02); box(STONE, CX + t * 1.28, CX + t * 3.47, y0 - 0.02, y1 + 0.02, G, G + 0.42, c=0.02)
        for k in range(3):
            box(WALL_, CX + t * (1.62 + k * 0.72), CX + t * (1.90 + k * 0.72), *((y1 - 0.02, y1 + 0.09) if s > 0 else (y0 - 0.09, y0 + 0.02)), 3.45, 7.25 + 0.0 * k, c=0.02)
    box(WALL_, CX - 1.31, CX + 1.31, y0, y1, 2.72, 7.0, c=0.02)
box(WALL_, CX - 3.40, CX - 3.16, BY - 0.1, FY + 0.1, ZR - 0.05, 7.0, c=0); box(WALL_, CX + 3.16, CX + 3.40, BY - 0.1, FY + 0.1, ZR - 0.05, 7.0, c=0)
box("Dressed stone", CX - 3.55, CX + 3.55, BY - 0.46, FY + 0.46, 7.0, 7.12, c=0.02); add(LEAD, quad((CX - 3.3, BY, 7.125), (CX + 3.3, BY, 7.125), (CX + 3.3, FY, 7.125), (CX - 3.3, FY, 7.125)))
for w, z0, z1 in ((2.55, 7.12, 7.55), (1.75, 7.55, 7.95)):
    box(WALL_, CX - w, CX + w, FY - 0.15, FY + 0.30, z0, z1, c=0.02); box("Dressed stone", CX - w - 0.05, CX + w + 0.05, FY - 0.2, FY + 0.35, z1 - 0.07, z1, c=0.015)
    box(WALL_, CX - w, CX + w, BY - 0.30, BY + 0.15, z0, z1, c=0.02)


def clockface(y, yaw, z=5.82, R=0.86, time=(11, 52)):
    with Q.turn(CX, y, z, yaw):
        Rr = lambda r, a: (r * math.sin(a), 0, r * math.cos(a))
        add("Clock glass", ([(Rr(R, -a)[0], -0.05, Rr(R, -a)[2]) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)], [tuple(range(32))[::-1]]))
        add(IRON, turned([(R - 0.02, 0.0), (R - 0.02, 0.09), (R + 0.03, 0.11), (R + 0.09, 0.08), (R + 0.11, 0.0)], (0, 0, 0), 32, RX(math.pi / 2)))
        for k in range(12):
            a = k * math.pi / 6; p, q = Rr(R * 0.90, a), Rr(R * (0.70 if k % 3 == 0 else 0.78), a); add(DARK, bar((p[0], -0.056, p[2]), (q[0], -0.056, q[2]), 0.045 if k % 3 == 0 else 0.028, 0.010, (0, 1, 0)))
        hh, mm = time
        for a, l, w, o in ((math.radians((hh % 12 + mm / 60) * 30), 0.50, 0.075, -0.075), (math.radians(mm * 6), 0.76, 0.045, -0.088)):
            p, q = Rr(-0.14, a), Rr(R * l / 0.86, a); add(DARK, bar((p[0], o, p[2]), (q[0], o, q[2]), w, 0.010, (0, 1, 0)))
        add("cell:c_brass", turned([(0.05, 0), (0.04, 0.02), (0.0001, 0.03)], (0, -0.085, 0), 10, RX(math.pi / 2))); lit(0, -0.9, 0.0, 26, 3300, 0.6)


clockface(FY + 0.38, 180); clockface(BY - 0.38, 0)
with at(CX, FY - 0.55, 7.13, 180):
    shops.roof_sign("FERRY", 1.75, "red", 1.55)

# ---- canopies: a thin slab with round corners over each door, lamps in its belly
for y0, y1, s, name in ((FY + 0.36, FY + 2.0, 1, "company"), (BY - 2.3, BY - 0.36, -1, "boats")):
    r, x1 = 0.7, 6.2; yo = y1 if s > 0 else y0; yi = y0 if s > 0 else y1
    o = [(CX - x1, yi)] + [(CX - x1 + r - r * math.cos(q), yo - s * (r - r * math.sin(q))) for q in np.linspace(0, math.pi / 2, 6)] + [(CX + x1 - r + r * math.sin(q), yo - s * (r - r * math.cos(q))) for q in np.linspace(0, math.pi / 2, 6)] + [(CX + x1, yi)]
    if s > 0:
        o = o[::-1]
    band("paint:white", o, 2.92, 3.16); band(NAVY, o, 2.99, 3.09, 0.02); ledge(NAVY, o, 3.09, 0, 0.02); ledge(NAVY, o, 2.99, 0, 0.02, False)
    add(LEAD, ([(*p, 3.16) for p in o], [tuple(range(len(o)))])); add("Paint cream", ([(*p, 2.92) for p in o], [tuple(range(len(o)))[::-1]]))
    for x in (-5.0, -2.5, 0, 2.5, 5.0):
        y = (y0 + y1) / 2; add("Opal lamp", turned([(0.0001, -0.075), (0.10, -0.06), (0.15, -0.02), (0.16, 0.0)], (CX + x, y, 2.915), 14)); add("cell:c_brass", turned([(0.18, -0.02), (0.18, 0.0)], (CX + x, y, 2.92), 14))
        light("point", (CX + x, y, 2.68), 2750, 46, "night", 0.15)
    W.sign(name, CX, yo - s * 0.10, 3.20, 5.4 if s > 0 else 4.2, 0.62, 180 if s > 0 else 0, 0.05, "paint:black", frame=NAVY)
    with Q.near(110):
        add(IRON, *[rod([(CX + x, yo - s * 0.35, 3.16), (CX + x, yi, 4.25)], 0.016, 5) for x in (-3.1, 3.1)], *[rod([(CX + x, yo - s * 0.07, 3.1), (CX + x, yo - s * 0.07, 3.3)], 0.02, 5) for x in (-2.3, 2.3)])

add("Paint cream", quad((CX - 1.32, FY + 0.1, 3.40), (CX + 1.32, FY + 0.1, 3.40), (CX + 1.32, BY - 0.1, 3.40), (CX - 1.32, BY - 0.1, 3.40)))
# ---- doors folded back into the hall, both ends
for y, s in ((FY - 0.22, -1), (BY + 0.22, 1)):
    for t in (-1, 1):
        x = CX + t * 1.37
        for z0, z1 in ((G + 0.02, G + 0.30), (G + 0.95, G + 1.10), (G + 2.28, G + 2.42)):
            box(NAVY, x - 0.025, x + 0.025, y, y + s * 1.24, z0, z1, c=0.005)
        for q in (0.0, 1.12):
            box(NAVY, x - 0.025, x + 0.025, y + s * q, y + s * (q + 0.12), G + 0.02, G + 2.42, c=0.005)
        box(NAVY, x - 0.012, x + 0.012, y, y + s * 1.24, G + 0.2, G + 1.0, c=0)
        add(PANE, quad((x, y, G + 1.1), (x, y + s * 1.24, G + 1.1), (x, y + s * 1.24, G + 2.3), (x, y, G + 2.3))); add("cell:c_brass", rod([(x - t * 0.03, y + s * 1.06, G + 0.95), (x - t * 0.09, y + s * 1.06, G + 1.0), (x - t * 0.09, y + s * 1.06, G + 1.3), (x - t * 0.03, y + s * 1.06, G + 1.35)], 0.012, 6))

# ---- the waiting room
HX0, HX1 = CX - 5.4, CX + 5.8
for i in range(7):
    for j in range(5):
        x0, x1, y0, y1 = HX0 + 1.6 * i, min(HX0 + 1.6 * (i + 1), HX1), BY - 0.35 + 1.6 * j, min(BY - 0.35 + 1.6 * (j + 1), FY + 0.35)
        clip = [(CX - 1.3, CX + 1.3)] if (j in (0, 4)) else [(x0, x1)]
        y_ = [(y0, y1)] if 0 < j < 4 else [(y0, BY + 0.16), (BY + 0.16, y1)] if j == 0 else [(y0, FY - 0.16), (FY - 0.16, y1)]
        for a, c in y_:
            door = c <= BY + 0.17 or a >= FY - 0.17
            l, r_ = (max(x0, CX - 1.3), min(x1, CX + 1.3)) if door else (x0, x1)
            if r_ - l > 0.01 and c - a > 0.01:
                pic("floor", ((l, a, G + 0.010), (r_, a, G + 0.010), (r_, c, G + 0.010), (l, c, G + 0.010)), ((l - x0) / 1.6, (a - y0) / 1.6, (r_ - x0) / 1.6, (c - y0) / 1.6))
for x, y in ((-3.4, -31.2), (-3.4, -34.2), (3.4, -31.2), (3.4, -34.2), (0, -32.7)):
    x += CX; add("cell:c_brass", rod([(x, y, 3.40), (x, y, 3.02)], 0.012, 5), turned([(0.09, 0), (0.05, 0.03)], (x, y, 3.37), 10), turned([(0.07, 0), (0.07, 0.05)], (x, y, 2.98), 12)); add("Opal lamp", *[W.turned([(max(0.0001, 0.17 * math.sin(q)), -0.17 * math.cos(q)) for q in np.linspace(0, 2.74, 11)], (x, y, 2.84), 22)])
    light("point", (x, y, 2.55), 2800, 165, "night", 0.17)


def seats(x, y, n=4):
    """A bench with a seat on both sides, oxblood, sat in by three generations."""
    L_ = n * 0.62
    for s in (-1, 1):
        add("cell:c_seat", cham(x + s * 0.06, x + s * 0.52, y - L_ / 2, y + L_ / 2, G + 0.40, G + 0.49, 0.03)); v = [(x + s * 0.05, G + 0.49), (x + s * 0.17, G + 0.49), (x + s * 0.06, G + 1.0), (x, G + 1.0)]
        add("cell:c_seat", ([(p, y + e * L_ / 2, z) for e in (-1, 1) for p, z in v], [q if s < 0 else q[::-1] for q in ((0, 1, 2, 3)[::-1], (4, 5, 6, 7), (1, 2, 6, 5)[::-1], (2, 3, 7, 6)[::-1])]))
        with Q.near(35):
            for i in range(1, n):
                add(DARK, bar((x + s * 0.14, y - L_ / 2 + i * 0.62, G + 0.5), (x + s * 0.068, y - L_ / 2 + i * 0.62, G + 0.98), 0.008, 0.014)); add("cell:c_brass", *[turned([(0.012, 0), (0.0001, 0.006)], (x + s * 0.105, y - L_ / 2 + (i - 0.5) * 0.62, G + 0.80), 6, RY(s * math.pi / 2))])
    box("Street timber", x - 0.045, x + 0.045, y - L_ / 2 - 0.02, y + L_ / 2 + 0.02, G + 0.98, G + 1.04, c=0.01)
    for e in (-1, 1):
        box("Street timber", x - 0.55, x + 0.55, y + e * L_ / 2 - 0.03, y + e * L_ / 2 + 0.03, G + 0.01, G + 0.62, c=0.012); box("Street timber", x - 0.07, x + 0.07, y + e * L_ / 2 - 0.03, y + e * L_ / 2 + 0.03, G + 0.6, G + 1.04, c=0.012)


seats(CX - 3.1, -32.7); seats(CX + 3.3, -32.7)
# the ticket window
x = HX0 + 0.0
box("Street timber", x, x + 0.10, -34.35, -31.05, G + 0.12, 2.62, c=0.01); box(DARK, x + 0.10, x + 0.104, -33.62, -31.78, 1.20, 2.20, c=0)
with Q.turn(x + 0.118, -32.7, 1.20, 90):
    Q.pane(0, 0, 0, 1.80, 0.98, "office", 0.9, None, 0.9, 2.6); add(PANE, quad((-0.9, -0.03, 0), (0.9, -0.03, 0), (0.9, -0.03, 0.98), (-0.9, -0.03, 0.98)))
    box("Street timber", -1.02, 1.02, -0.32, 0.0, -0.10, -0.04, c=0.012); add("cell:c_brass", *[rod([(q, -0.05, -0.04), (q, -0.05, 0.98)], 0.009, 5) for q in np.linspace(-0.88, 0.88, 13) if abs(q) > 0.2], rod([(-0.9, -0.05, 0.98), (0.9, -0.05, 0.98)], 0.016, 5), rod([(-0.9, -0.05, 0.42), (0.9, -0.05, 0.42)], 0.009, 5))
    box("Street timber", -1.02, -0.9, -0.05, 0.02, -0.04, 1.04, c=0.01); box("Street timber", 0.9, 1.02, -0.05, 0.02, -0.04, 1.04, c=0.01)
    W.sign("gone", 0.52, -0.075, 0.50, 0.44, 0.28, 0, 0.008)
W.sign("tickets", x + 0.135, -32.7, 2.36, 1.75, 0.402, 90, 0.03, "paint:red", frame="paint:cream")
W.sign("crew", x + 0.035, -30.35, 2.36, 0.72, 0.197, 90, 0.02, NAVY); box(NAVY, x + 0.005, x + 0.03, -30.75, -29.95, G + 0.02, G + 2.08, c=0.01)
W.sign("fares", x + 0.03, -35.1, 1.45, 0.72, 0.963, 90, 0.02, NAVY, frame="Street timber")
# the other wall: where it goes, and the two doors everybody needs
for y, n in ((-30.55, "ladies"), (-34.85, "gents")):
    box("paint:teal", HX1 - 0.03, HX1, y - 0.42, y + 0.42, G + 0.02, G + 2.08, c=0.01); box("Street timber", HX1 - 0.045, HX1, y - 0.50, y - 0.42, G, G + 2.16, c=0.008); box("Street timber", HX1 - 0.045, HX1, y + 0.42, y + 0.50, G, G + 2.16, c=0.008); box("Street timber", HX1 - 0.045, HX1, y - 0.5, y + 0.5, G + 2.08, G + 2.16, c=0.008)
    W.sign(n, HX1 - 0.03, y, 2.38, 0.72, 0.197, -90, 0.02, NAVY); add("cell:c_brass", turned([(0.02, 0), (0.02, 0.04), (0.035, 0.05), (0.0001, 0.07)], (HX1 - 0.03, y + 0.34, G + 1.0), 9, RY(-math.pi / 2)))
W.sign("route", HX1 - 0.04, -32.7, 1.45, 2.35, 1.312, -90, 0.03, "Street timber", frame="Street timber")
for k in range(9):                                        # a radiator, ticking
    box("paint:cream", HX1 - 0.17, HX1 - 0.05, -33.05 + 0.085 * k, -32.99 + 0.085 * k, G + 0.14, G + 0.88, c=0.02)
with at(CX - 1.9, -35.2, G, 200), near(40):
    S.board("chalk")
with near(35), at(CX + 4.9, -30.0, G, 0):
    S.bin_cast("green")

# ---- its roof: skylights, vents, a flagpole for the days there is a flag
for t in (-1, 1):
    x0, x1 = CX + t * 4.1, CX + t * 6.9
    box(WALL_, x0, x1, -34.2, -31.2, ZR - 0.02, ZR + 0.28, c=0.01); lo, hi = min(x0, x1), max(x0, x1)
    add("Curtain lit", quad((lo + 0.1, -34.1, ZR + 0.27), (hi - 0.1, -34.1, ZR + 0.27), (hi - 0.1, -31.3, ZR + 0.27), (lo + 0.1, -31.3, ZR + 0.27)))
    for e in (-1, 1):
        add(PANE, quad((lo + 0.05, -32.7 + e * 1.45, ZR + 0.29), (hi - 0.05, -32.7 + e * 1.45, ZR + 0.29), (hi - 0.05, -32.7, ZR + 0.95), (lo + 0.05, -32.7, ZR + 0.95)) if e < 0 else quad((hi - 0.05, -32.7 + e * 1.45, ZR + 0.29), (lo + 0.05, -32.7 + e * 1.45, ZR + 0.29), (lo + 0.05, -32.7, ZR + 0.95), (hi - 0.05, -32.7, ZR + 0.95)))
        for k in range(5):
            x = lo + 0.05 + (hi - lo - 0.1) * k / 4; add(IRON, bar((x, -32.7 + e * 1.45, ZR + 0.30), (x, -32.7, ZR + 0.96), 0.035))
    add(LEAD, turned([(0.16, 0), (0.16, 0.45), (0.26, 0.5), (0.26, 0.54), (0.03, 0.70)], (CX + t * 7.9, -33.4, ZR), 12))
add("paint:white", rod([(CX, BY + 0.6, 7.1), (CX, BY + 0.6, 13.2)], 0.055, 8, taper=(1.2, 0.6)), turned([(0.03, 0), (0.09, 0.07), (0.0001, 0.15)], (CX, BY + 0.6, 13.2), 9)); add(IRON, bar((CX, BY + 0.55, 7.1), (CX, BY + 0.55, 8.2), 0.12))

# ---- what hangs outside it on the road side
W.sign("timetable", CX + 2.38, FY + 0.40, G + 0.95, 1.05, 1.411, 180, 0.03, NAVY, frame=NAVY); W.sign("route", CX - 2.38, FY + 0.40, G + 1.15, 1.62, 0.904, 180, 0.03, NAVY, frame=NAVY)
W.sign("waiting", CX - 5.25, FY + 0.035, 4.0, 2.6, 0.471, 180, 0.03, NAVY, frame="paint:white")
W.sign("tickets", CX + 5.25, FY + 0.035, 4.0, 2.05, 0.471, 180, 0.03, "paint:red", frame="paint:white")

# ================================================================ terrace round it, over the water
W.planks(CX - 13.5, CX + 13.5, -27.84, FY + 0.35, "x", 0.19, seed=21, piles=False)
W.planks(CX - 13.5, CX + 13.5, BY - 0.25, -43.6, "x", 0.19, seed=22)
W.planks(CX - 13.5, CX - 9.35, FY + 0.35, BY - 0.25, "x", 0.19, seed=23); W.planks(CX + 9.35, CX + 13.5, FY + 0.35, BY - 0.25, "x", 0.19, seed=24)
deck([(CX - 13.5, -27.6), (CX + 13.5, -27.6), (CX + 13.5, -43.6), (CX - 13.5, -43.6)])
with near(120):
    for pts in ([(CX - 13.35, -28.1), (CX - 13.35, -43.4), (CX - 3.0, -43.4)], [(CX + 3.0, -43.4), (CX + 13.35, -43.4), (CX + 13.35, -28.1)]):
        S.railing(pts, "quay")


def booth(x, y):
    """The ticket kiosk: a drum with a hat, blind down, lamp on."""
    n = 20; R = 1.18
    A = np.linspace(0, 2 * math.pi, n + 1); C_ = lambda r, z: [(x + r * math.cos(a), y + r * math.sin(a), z) for a in A[:-1]]
    def drum(m, r0, z0, r1, z1):
        v = C_(r0, z0) + C_(r1, z1); add(m, (v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]))
    drum("paint:teal", R + 0.03, G, R + 0.03, G + 0.85); drum(NAVY, R + 0.06, G + 0.85, R + 0.06, G + 0.93); add(NAVY, (C_(R + 0.06, G + 0.93), [tuple(range(n))])); drum("Curtain lit", R - 0.10, G + 0.93, R - 0.10, G + 2.05); drum(PANE, R - 0.02, G + 0.93, R - 0.02, G + 2.05); drum(WALL_, R, G + 2.05, R, G + 2.45)
    add("Paint cream", *[bar((x + R * math.cos(a), y + R * math.sin(a), G + 0.9), (x + R * math.cos(a), y + R * math.sin(a), G + 2.08), 0.05) for a in A[:-1:2]])
    for r0, z0, r1, z1, m in ((R, 2.60, 1.75, 2.56, "Paint cream"), (1.75, 2.56, 1.80, 2.60, NAVY), (1.80, 2.60, 1.80, 2.72, NAVY), (1.80, 2.72, 1.0, 2.86, LEAD), (1.0, 2.86, 0.62, 2.86, LEAD), (0.62, 2.86, 0.62, 3.02, "paint:white"), (0.62, 3.02, 0.3, 3.10, LEAD), (0.3, 3.10, 0.02, 3.12, LEAD)):
        drum(m, r0, z0, r1, z1)
    add("Opal lamp", turned([(max(0.0001, 0.20 * math.sin(q)), 0.19 - 0.20 * math.cos(q)) for q in np.linspace(0.3, math.pi, 10)], (x, y, 3.10), 20)); light("point", (x, y, 3.75), 2800, 40, "night", 0.2)
    with Q.turn(x, y, 0, 180 - 22):
        W.sign("tickets", 0, -1.86, 2.50, 1.70, 0.39, 0, 0.03, "paint:red", frame="paint:cream"); W.sign("gone", 0, -1.235, 1.30, 0.56, 0.355, 0, 0.006); box("Street timber", -0.62, 0.62, -1.42, -1.1, 1.03, 1.08, c=0.015); lit(0, -1.45, 2.42, 30, 2750, 0.12); add("Deck lamp", turned([(0.0001, -0.03), (0.05, -0.02), (0.07, 0.0)], (0, -1.45, 2.56), 10))
        W.sign("fares", -1.0, -0.93, 1.13, 0.52, 0.695, -48, 0.01, NAVY)


booth(CX + 11.2, -30.6)
# the terrace: benches that look at the water, lamps, luggage trolley, what gulls think of it
for x in (-11.0, -7.6, 7.2, 10.6):
    with near(80), at(CX + x, -42.4, G, 0):
        S.bench(1.8, True, None, int(x))
for x in (-12.6, 5.0, 12.6):
    W.pile_lamp(CX + x, -43.1, h=3.5, power=170, arm=0.6, yaw=180)
W.lifebuoy(CX - 4.4, -43.05, 180)
with near(80), at(CX - 11.6, -31.2, G, 90):
    S.bike_rack(2, 3)
for x in (4.2, 6.0):                                      # rails to queue between
    W.rail_line([(CX + x, -38.7, G), (CX + x, -41.0, G)], 0.95, (0.5, 0.95), "paint:white", 0.022, 1.2)
W.sign("ticketrow", CX + 5.1, -38.72, G + 1.55, 1.1, 0.35, 0, 0.02, NAVY, both=True); add(IRON, *[rod([(CX + x, -38.70, G), (CX + x, -38.70, G + 1.9)], 0.02, 5) for x in (4.6, 5.6)])
with Q.near(70), Q.turn(CX - 9.0, -38.0, G, 24):         # a trolley for trunks
    box(TIMBER, -0.75, 0.75, -0.42, 0.42, 0.42, 0.48, c=0.01); add(IRON, *[rod([(x, y, 0.21), (x, y + 0.05, 0.21)], 0.20, 14) for x in (-0.5, 0.5) for y in (-0.40, 0.35)], rod([(-0.75, -0.35, 0.45), (-1.0, -0.35, 1.0), (-1.0, 0.35, 1.0), (-0.75, 0.35, 0.45)], 0.02, 6)); box("paint:brown", -0.35, 0.45, -0.25, 0.25, 0.48, 0.83, c=0.03); box("paint:burgundy", -0.2, 0.35, -0.17, 0.17, 0.835, 1.05, c=0.03)
    add("cell:c_brass", *[cube(q, q + 0.05, -0.258, -0.25, 0.63, 0.70) for q in (-0.15, 0.2)])

# ================================================================ the gate, the pier, the link span, the pontoon
gx = 1.75
for t in (-1, 1):
    x = CX + t * (gx + 0.12)
    box("paint:white", x - 0.12, x + 0.12, -43.72, -43.48, G - 0.3, 3.3, c=0.02); box(NAVY, x - 0.14, x + 0.14, -43.74, -43.46, G, G + 0.5, c=0.02); add("paint:white", turned([(0.17, 0), (0.17, 0.05), (0.05, 0.09)], (x, -43.6, 3.3), 12)); add("Opal lamp", turned([(max(0.0001, 0.165 * math.sin(q)), 0.25 - 0.165 * math.cos(q)) for q in np.linspace(0.35, math.pi, 10)], (x, -43.6, 3.3), 20))
    light("point", (x, -43.6, 4.0), 2800, 60, "night", 0.18)
    # leaves of the gate, folded back along the terrace railing and hooked open
    xa, xb = x + t * 0.16, x + t * 1.18
    add("paint:white", rod([(xa, -43.2, G + 0.08), (xb, -43.2, G + 0.08), (xb, -43.2, G + 1.25), (xa, -43.2, G + 1.55), (xa, -43.2, G + 0.08)], 0.022, 6), *[rod([(xa + (xb - xa) * k / 7, -43.2, G + 0.08), (xa + (xb - xa) * k / 7, -43.2, G + 1.55 - 0.3 * k / 7)], 0.010, 5) for k in range(1, 7)])
box("paint:white", CX - gx - 0.3, CX + gx + 0.3, -43.66, -43.54, 2.86, 2.98, c=0.015)
W.sign("boats", CX, -43.44, 3.02, 3.2, 0.485, 180, 0.05, NAVY, frame="paint:white", both=False)
W.sign("waiting", CX, -43.735, 3.02, 2.65, 0.480, 0, 0.05, NAVY, frame="paint:white")
W.sign("gate", CX + gx + 0.10, -43.44, 1.55, 0.36, 0.177, 180, 0.015, "paint:white")
W.sign("noentry", CX - gx - 0.55, -43.17, 1.05, 0.62, 0.26, 180, 0.012, "paint:white")
with near(60), at(CX - 2.6, -42.0, G, 165):
    S.board("chalk")

PX, PY = 2.5, -64.0
W.planks(CX - PX, CX + PX, -43.6, PY, "x", 0.20, seed=31)
deck([(CX - PX, -43.4), (CX + PX, -43.4), (CX + PX, -64.2), (CX - PX, -64.2)])
for t in (-1, 1):
    x = CX + t * (PX - 0.10)
    with near(110):
        S.railing([(x, -43.7), (x, -52.0)] if t < 0 else [(x, -52.0), (x, -43.7)], "quay")
    # the link span: a riveted truss each side
    y0, y1, n = -52.2, -63.6, 7; X_ = CX + t * (PX - 0.02); Y_ = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
    add("paint:teal", bar((X_, y0, G + 0.10), (X_, y1, G + 0.10), 0.12, 0.20), bar((X_, Y_[1], G + 1.42), (X_, Y_[-2], G + 1.42), 0.12, 0.13), bar((X_, y0, G + 0.15), (X_, Y_[1], G + 1.42), 0.12, 0.10), bar((X_, y1, G + 0.15), (X_, Y_[-2], G + 1.42), 0.12, 0.10))
    for i in range(1, n):
        add("paint:teal", bar((X_, Y_[i], G + 0.15), (X_, Y_[i], G + 1.42), 0.07, 0.07))
        if i < n - 1:
            a, c = (Y_[i], Y_[i + 1]) if i % 2 else (Y_[i + 1], Y_[i]); add("paint:teal", bar((X_, a, G + 1.38), (X_, c, G + 0.16), 0.05, 0.07))
        with Q.near(45):
            for z in (0.16, 1.36):
                add("paint:teal", cube(X_ - t * 0.068 - 0.006, X_ - t * 0.068 + 0.006, Y_[i] - 0.17, Y_[i] + 0.17, G + z - 0.12, G + z + 0.12)); add(IRON, *[turned([(0.016, 0), (0.0001, 0.010)], (X_ - t * 0.074, Y_[i] + a, G + z + c), 6, RY(-t * math.pi / 2)) for a in (-0.11, 0, 0.11) for c in (-0.07, 0.07)])
    with Q.near(80):
        add("paint:white", rod([(CX + t * (PX - 0.16), y0, G + 0.98), (CX + t * (PX - 0.16), y1, G + 0.98)], 0.022, 6))
    for y in (-50.6, -57.9) if t < 0 else (-47.2, -61.4):
        W.pile_lamp(CX + t * (PX + 0.12), y, h=3.4, power=130, arm=0.55, yaw=90 if t > 0 else -90)
        W.fender_pile(CX + t * (PX + 0.12), y, -0.05, 0.14, cap=False)
W.sign("pax", CX + PX - 0.30, -53.9, G + 0.55, 0.72, 0.253, -90, 0.012, "paint:white")
W.lifebuoy(CX - PX + 0.42, -51.4, 90)

QX0, QX1, QY1 = CX - 26.0, CX + 6.0, -70.6                # the pontoon
W.planks(QX0, QX1, PY - 0.03, QY1, "y", 0.21, seed=41, piles=False)
deck([(QX0, PY + 0.2), (QX1, PY + 0.2), (QX1, QY1), (QX0, QY1)])
box(RUST, QX0 + 0.05, QX1 - 0.05, QY1 + 0.05, PY - 0.10, SEA - 0.9, G - 0.33, c=0.05); box(IRON, QX0 - 0.04, QX1 + 0.04, QY1 - 0.04, PY - 0.0, G - 0.33, G - 0.12, c=0.04)
add("Harbour weed", *[quad(*q) for q in (((QX0 + 0.04, QY1 + 0.04, SEA - 0.5), (QX1 - 0.04, QY1 + 0.04, SEA - 0.5), (QX1 - 0.04, QY1 + 0.04, SEA + 0.28), (QX0 + 0.04, QY1 + 0.04, SEA + 0.28)), ((QX1 - 0.04, PY - 0.09, SEA - 0.5), (QX0 + 0.04, PY - 0.09, SEA - 0.5), (QX0 + 0.04, PY - 0.09, SEA + 0.28), (QX1 - 0.04, PY - 0.09, SEA + 0.28)))])
for x, y in ((QX0 + 1.2, PY + 0.42), (CX - 12.0, PY + 0.42), (QX1 - 0.8, PY + 0.42), (QX0 - 0.45, QY1 + 1.2), (QX1 + 0.45, QY1 + 1.2)):       # it goes up and down on these
    with Q.near(200):
        add(IRON, turned([(0.27, -3.0), (0.27, 2.55)], (x, y, G), 12)); add("paint:white", turned([(0.275, 2.55), (0.275, 2.95), (0.0001, 3.15)], (x, y, G), 12)); add(RUST, turned([(0.36, -0.22), (0.36, 0.05), (0.29, 0.05)], (x, y, G), 12))
for x in np.linspace(QX0 + 1.5, QX1 - 1.5, 9):
    W.tyre(x, QY1 - 0.18, -0.62, 0.36, "y", 0.5)
for x in (QX0 + 2.0, CX - 17.5, CX - 6.5, QX1 - 2.0):
    W.bitts(x, QY1 + 0.45, G, 0)
W.rail_line([(CX - 2.7, PY - 0.2, G), (QX0 + 0.2, PY - 0.2, G), (QX0 + 0.2, QY1 + 0.9, G)], 1.05, (0.35, 0.7, 1.05), "paint:white", 0.024, 1.6); W.rail_line([(QX1 - 0.2, QY1 + 0.9, G), (QX1 - 0.2, PY - 0.2, G), (CX + 2.7, PY - 0.2, G)], 1.05, (0.35, 0.7, 1.05), "paint:white", 0.024, 1.6)


def shelter(x, y, L_=5.4, d=1.7, yaw=0.0, name="port"):
    """Thin roof on steel posts, glass on three sides, a bench along the back. It faces -Y before it is turned."""
    with Q.turn(x, y, G, yaw):
        for t in np.linspace(-L_ / 2, L_ / 2, 5):
            box("paint:white", t - 0.035, t + 0.035, d - 0.07, d, 0, 2.42, c=0.008)
        for t in (-1, 1):
            box("paint:white", t * L_ / 2 - 0.035, t * L_ / 2 + 0.035, 0, 0.07, 0, 2.42, c=0.008); add(PANE, quad((t * L_ / 2, 0.07, 0.35), (t * L_ / 2, d - 0.07, 0.35), (t * L_ / 2, d - 0.07, 2.2), (t * L_ / 2, 0.07, 2.2)))
            for z in (0.33, 2.2):
                add("paint:white", bar((t * L_ / 2, 0.05, z), (t * L_ / 2, d - 0.05, z), 0.04, 0.05))
        add(PANE, quad((-L_ / 2, d - 0.035, 0.95), (L_ / 2, d - 0.035, 0.95), (L_ / 2, d - 0.035, 2.2), (-L_ / 2, d - 0.035, 2.2))); box("paint:teal", -L_ / 2, L_ / 2, d - 0.05, d - 0.02, 0.12, 0.93, c=0); add("paint:white", *[bar((-L_ / 2, d - 0.035, z), (L_ / 2, d - 0.035, z), 0.05, 0.05) for z in (0.12, 0.94, 2.2)])
        box("paint:white", -L_ / 2 - 0.35, L_ / 2 + 0.35, -0.45, d + 0.15, 2.42, 2.54, c=0.04); box(NAVY, -L_ / 2 - 0.36, L_ / 2 + 0.36, -0.465, d + 0.165, 2.455, 2.505, c=0.01); add(LEAD, quad((-L_ / 2 - 0.3, -0.4, 2.545), (L_ / 2 + 0.3, -0.4, 2.545), (L_ / 2 + 0.3, d + 0.1, 2.545), (-L_ / 2 - 0.3, d + 0.1, 2.545)))
        for q in (0.34, 0.46, 0.58, 0.70):
            box("Street timber", -L_ / 2 + 0.12, L_ / 2 - 0.12, d - 0.12 - q, d - 0.03 - q, 0.44, 0.47, c=0.006)
        for t in np.linspace(-L_ / 2 + 0.4, L_ / 2 - 0.4, 4):
            add(IRON, bar((t, d - 0.8, 0.41), (t, d - 0.08, 0.41), 0.04), bar((t, d - 0.62, 0.0), (t, d - 0.62, 0.41), 0.04))
        W.sign(name, 0, -0.47, 2.56, min(3.4, L_ - 0.6), 0.44, 0, 0.03, NAVY)
        for t in (-L_ / 4, L_ / 4):
            add("Deck lamp", rod([(t - 0.45, d * 0.45, 2.385), (t + 0.45, d * 0.45, 2.385)], 0.018, 6)); lit(t, d * 0.45, 2.2, 45, 2900, 0.3)


shelter(CX - 9.5, PY - 2.35, 6.0, 1.9)
with Q.turn(CX - 12.0, QY1 - 3.55, SEA, 180):             # and there she lies
    hk = W.ferry_boat()
KY = QY1 - 3.55
bx_ = CX - 12.0 + 4.2                                     # her gangway, chained for the night
box(TIMBER, bx_ - 0.6, bx_ + 0.6, QY1 - 0.62, QY1 + 0.95, G + 0.02, G + 0.08, c=0.01); W.rail_line([(bx_ - 0.6, QY1 + 0.9, G + 0.06), (bx_ - 0.6, QY1 - 0.6, G + 0.06)], 1.0, (0.5, 1.0), "paint:white", 0.02, 0.75); W.rail_line([(bx_ + 0.6, QY1 + 0.9, G + 0.06), (bx_ + 0.6, QY1 - 0.6, G + 0.06)], 1.0, (0.5, 1.0), "paint:white", 0.02, 0.75)
with Q.near(45):
    add(IRON, *W.chain((bx_ - 0.6, QY1 + 0.85, G + 0.95), (bx_ + 0.6, QY1 + 0.85, G + 0.95), 0.14))
W.sign("noentry", bx_, QY1 + 0.87, G + 0.52, 0.55, 0.23, 180, 0.01, "paint:white")
SH = lambda t: SEA + hk.sheer(t)
for t, x, y in ((0.90, QX0 + 2.0, 1), (0.05, QX1 - 2.0, 1), (0.62, CX - 17.5, 1), (0.30, CX - 6.5, 1)):
    p = hk.p(t, 1, -1); W.line((CX - 12.0 - p[0], KY - p[1] - 0.1, SEA + p[2] + 0.05), (x, QY1 + 0.45, G + 0.42), 0.05, 0.026, 0.15)
for x in (QX0 + 3.6, CX - 2.0):
    W.pile_lamp(x, PY - 0.55, h=3.6, power=170, arm=0.7, yaw=0)
W.lifebuoy(QX0 + 6.2, PY - 0.62, 0); W.lifebuoy(QX1 - 0.65, -66.8, -90)
W.sign("deep", QX1 - 0.28, -68.6, G + 0.62, 0.55, 0.36, -90, 0.012, "paint:yellow"); W.sign("gate", CX - 4.4, PY - 0.26, G + 1.18, 0.62, 0.305, 0, 0.015, "paint:white")
with near(70), at(QX0 + 1.5, -66.2, G, 90):
    S.bench(1.6, True)
with Q.near(45):
    W.coil(QX0 + 2.9, QY1 + 0.7, G, 0.28, 10, 0.016); W.coil(QX1 - 3.0, QY1 + 0.75, G, 0.25, 8, 0.016)

# ================================================================ the harbour light, on its own round of masonry at the corner
LX, LY = -196.4, -31.6
with Q.turn(LX - 3.6, EDGE - 7.2, 0):
    quay_wall(7.2, seed=5)
with Q.turn(LX - 3.6, EDGE, 0, -90):
    quay_wall(7.2, seed=6)
with Q.turn(LX + 3.6, EDGE - 7.2, 0, 90):
    quay_wall(7.2, seed=7)
box(STONE, LX - 3.4, LX + 3.4, EDGE - 7.0, EDGE + 0.45, -0.4, G + 0.006, c=0)
deck([(LX - 3.6, -27.6), (LX + 3.6, -27.6), (LX + 3.6, -34.9), (LX - 3.6, -34.9)])
o8 = lambda r, z: [(LX + r * math.cos(a), LY + r * math.sin(a), z) for a in np.linspace(math.pi / 8, 2 * math.pi + math.pi / 8, 8, endpoint=False)]
def oct_(m, r0, z0, r1, z1):
    v = o8(r0, z0) + o8(r1, z1); add(m, (v, [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)]))
for m, r0, z0, r1, z1 in ((STONE, 1.42, G, 1.36, G + 0.55), (STONE, 1.36, G + 0.55, 1.18, G + 0.62), ("paint:white", 1.16, G + 0.62, 0.99, 3.1), ("paint:red", 0.99, 3.1, 0.91, 4.3), ("paint:white", 0.91, 4.3, 0.84, 5.5), ("paint:white", 0.84, 5.5, 1.28, 5.75), ("paint:white", 1.28, 5.75, 1.28, 5.86), (LEAD, 1.28, 5.86, 0.2, 5.90), ("paint:white", 0.62, 5.88, 0.62, 6.35), ("paint:red", 0.86, 7.32, 0.86, 7.40), ("paint:red", 0.62, 7.30, 0.86, 7.32), ("paint:red", 0.86, 7.40, 0.16, 7.95)):
    oct_(m, r0, z0, r1, z1)
add("Green lamp", turned([(0.10, 6.42), (0.22, 6.5), (0.25, 6.8), (0.22, 7.08), (0.08, 7.18)], (LX, LY, 0), 12)); oct_(PANE, 0.58, 6.35, 0.58, 7.32); add("paint:white", *[bar(p, q, 0.05) for p, q in zip(o8(0.6, 6.33), o8(0.6, 7.33))]); add("paint:red", turned([(0.05, 7.9), (0.16, 8.0), (0.13, 8.14), (0.03, 8.2), (0.015, 8.9)], (LX, LY, 0), 10))
light("point", (LX + 1.0, LY - 1.0, 6.9), (0.04, 1.0, 0.35), 90, "night", 0.3); light("point", (LX - 1.0, LY + 1.0, 6.9), (0.04, 1.0, 0.35), 90, "night", 0.3)
W.rail_line(o8(1.2, 5.88) + o8(1.2, 5.88)[:1], 0.8, (0.4, 0.8), IRON, 0.014, 1.0)
with Q.turn(LX, LY, G, 180):                              # its door and one window; it faces the road with a flat
    box(STONE, -0.62, 0.62, -1.72, -1.2, -0.01, 0.16, c=0.02); box(NAVY, -0.40, 0.40, -1.20, -1.05, 0.6 - 0.44, 2.15, c=0.012); box("paint:white", -0.48, -0.40, -1.24, -1.0, 0.16, 2.24, c=0.01); box("paint:white", 0.40, 0.48, -1.24, -1.0, 0.16, 2.24, c=0.01); box("paint:white", -0.48, 0.48, -1.24, -0.95, 2.15, 2.26, c=0.01)
    add("cell:c_brass", turned([(0.02, 0), (0.02, 0.04), (0.035, 0.05), (0.0001, 0.07)], (0.29, -1.2, 1.12), 9, RX(math.pi / 2))); W.deck_lamp(0, -1.32, 2.50, 70); add(IRON, bar((0, -0.98, 2.60), (0, -1.36, 2.60), 0.03))
with near(120):
    S.railing([(LX - 3.25, -28.1), (LX - 3.25, -34.55), (LX + 3.25, -34.55), (LX + 3.25, -28.1)], "quay")
with near(80), at(LX - 1.9, -33.9, G, 0):
    S.bench(1.6, True)

# ================================================================ promenade: west of the terminal, boats for hire; east of it, a shelter and two launches
with near(120):
    S.railing([(LX + 3.7, RAIL), (-187.8, RAIL)], "quay"); S.railing([(-171.0, RAIL), (CX - 13.6, RAIL)], "quay"); S.railing([(CX + 13.6, RAIL), (-117.0, RAIL)], "quay"); S.railing([(-105.4, RAIL), (-99.2, RAIL)], "quay"); S.railing([(-90.8, RAIL), (-79.8, RAIL)], "quay"); S.railing([(-70.4, RAIL), (-62.2, RAIL)], "quay")
for k, (x, y, a, c) in enumerate(((-185.5, -29.3, 184, "red"), (-181.4, -29.2, 176, "green"), (-177.3, -29.4, 182, "yellow"), (-173.6, -29.3, 187, "blue"), (-183.3, -31.4, 171, "teal"))):
    with Q.turn(x, y, SEA, a):
        W.dinghy("paint:" + c, oars=k % 2 == 0)
    if k < 4:
        W.line((x + 1.4, y + 0.3, SEA + 0.5), (x + 0.6, -27.42, TOP + 0.36), 0.10, 0.009)
for x in (-184.9, -180.8, -176.7, -173.0, -115.0, -108.5, -78.0, -72.2):
    W.mooring(x, -27.42)
for x in (-187.6, -171.4):
    W.pile_lamp(x, -27.45, h=3.3, power=110, yaw=150 if x < -180 else 210)
with Q.turn(-179.0, -26.95, G, 180):                      # what they cost, and the oars, chained
    add(IRON, bar((-0.9, 0, 0), (-0.9, 0, 1.6), 0.05), bar((0.9, 0, 0), (0.9, 0, 1.6), 0.05), bar((-0.9, 0, 1.15), (0.9, 0, 1.15), 0.04)); add(TIMBER, *[rod([(q, -0.42, 0.01), (q * 0.96, -0.02, 1.95)], 0.024, 6) for q in (-0.6, -0.42, -0.25, 0.1, 0.32, 0.55)], *[bar((q * 0.957, 0.0, 1.95), (q * 0.93, 0.13, 2.55), 0.13, 0.02) for q in (-0.6, -0.42, -0.25, 0.1, 0.32, 0.55)])


def telescope(x, y, yaw):
    with Q.near(80), Q.turn(x, y, G, yaw):
        add("paint:teal", turned([(0.24, 0), (0.24, 0.04), (0.13, 0.10), (0.09, 0.2), (0.075, 1.05), (0.12, 1.10), (0.12, 1.16), (0.05, 1.2)], (0, 0, 0), 14)); add("paint:steel", rod([(0, 0.24, 1.33), (0, -0.10, 1.37), (0, -0.42, 1.42)], 0.095, 14, taper=(0.7, 1, 1.05)), rod([(0, 0.36, 1.32), (0, 0.24, 1.33)], 0.04, 10)); add(DARK, turned([(0.085, 0.002), (0.0001, 0.002)], (0, -0.42, 1.42), 12, RX(math.pi / 2)))
        W.sign("view", 0, 0.13, 0.72, 0.30, 0.20, 180, 0.012, "paint:teal"); box(IRON, -0.03, 0.03, -0.05, 0.05, 1.18, 1.30, c=0.005)


telescope(-166.6, -26.6, 8); telescope(-92.4 + 6.0, -26.6, -10)
for x in (-162.8, -122.6, -102.4, -88.4, -66.4):
    with near(80), at(x, -26.45, G, 0):
        S.bench(1.8, True, None, int(x) % 5)
for x, c in ((-164.9, "green"), (-124.8, "green"), (-90.2, "black"), (-68.5, "green")):
    with near(60), at(x, -26.5, G, 10):
        S.bin_cast(c)
W.lifebuoy(-169.6, -26.80); W.lifebuoy(-119.6, -26.80); W.lifebuoy(-81.6, -26.80)
W.planks(-99.0, -91.0, -27.84, -32.0, "x", 0.19, seed=51); deck([(-99.0, -27.6), (-91.0, -27.6), (-91.0, -32.0), (-99.0, -32.0)])
shelter(-95.0, -31.0 + 1.75, 6.2, 1.75, 0)
W.rail_line([(-98.9, -28.1, G), (-98.9, -31.9, G), (-91.1, -31.9, G), (-91.1, -28.1, G)], 1.05, (0.35, 0.7, 1.05), "paint:white", 0.024, 1.6)


def launch(paint, seed=0):
    """A small motor launch, 7.5 m: varnish, a cabin, a cover over the well."""
    h = W.Hull(7.6, 2.4, lambda t: 0.72 + 0.5 * max(0.0, (t - 0.25) / 0.75) ** 2, full=0.4, fine=2.2, stern=0.86, rake=0.5, flare=0.55, keel=-0.4); X = lambda t: h.x0 + h.L * t
    h.skin([(-1, 0, "paint:burgundy"), (0, 0.14, "paint:white"), (0.14, 1, paint)], 20, cap=TIMBER, inside="paint:white", deck_z=0.34, rail=0.10, inner=(0, 0.6)); h.foredeck(0.55, TIMBER, drop=0.02, foot=0.34)
    W.cabin(X(0.42), X(0.72), 0.78, 0.40, 1.72, "paint:white", win=((X(0.42) + 0.2, X(0.42) + 0.95), (X(0.42) + 1.1, X(0.42) + 1.8)), fz=1.05, front=2, lit=0.6 if seed else 0.0, roof="paint:cream", rake=0.35, wz=(1.12, 1.55))
    v = [(X(0.03), -0.93, 0.80), (X(0.03), 0.93, 0.80), (X(0.40), 1.05, 0.86), (X(0.40), -1.05, 0.86), (X(0.05), 0, 1.10), (X(0.40), 0, 1.38)]; add("paint:canvas", (v, [(0, 3, 5, 4), (1, 4, 5, 2), (0, 4, 1), (2, 5, 3)]))
    with Q.near(80):
        add("paint:white", rod([(X(0.74), 0, 0.98), (X(0.74), 0, 2.4)], 0.02, 5)); W.rail_line([(X(0.72), -0.72, h.sheer(0.72)), (X(0.97), -0.05, h.sheer(0.97)), (X(0.97), 0.05, h.sheer(0.97)), (X(0.72), 0.72, h.sheer(0.72))], 0.5, (0.5,), "paint:steel", 0.014, 0.8)
    add("Deck lamp", turned([(0.0001, -0.04), (0.035, 0), (0.0001, 0.04)], (X(0.74), 0, 2.44), 7)); lit(X(0.74), 0, 2.62, 14, 2800, 0.05)
    return h


for x, y, a, c, s in ((-111.8, -29.35, 181, NAVY, 1), (-75.0, -29.4, 2, "paint:burgundy", 0)):
    with Q.turn(x, y, SEA, a):
        launch(c, s)
    for d, m in ((-3.3, x - 3.2), (3.3, x + 3.2)):
        W.line((x + d, y + (0.95 if abs(d) else 0) * 0.85, SEA + 0.80), (m, -27.42, TOP + 0.36), 0.06, 0.012, 0.15)

# taxis: a sign, a lamp, a call box and nobody in it
W.sign("taxis", -151.0, -24.32, 2.35, 1.0, 0.351, 90, 0.05, "paint:black", both=True); add(IRON, rod([(-151.025, -24.32, G), (-151.025, -24.32, 2.36)], 0.035, 8), turned([(0.09, 0), (0.09, 0.03), (0.04, 0.06)], (-151.025, -24.32, G), 10)); add("Opal lamp", turned([(0.03, 0), (0.09, 0.05), (0.10, 0.14), (0.06, 0.22), (0.0001, 0.24)], (-151.025, -24.32, 2.72), 12)); light("point", (-151.025, -24.32, 3.12), 2800, 26, "night", 0.1)
with Q.turn(-150.4, -24.32, G, 90):
    box("paint:yellow", -0.16, 0.16, -0.02, 0.18, 1.05, 1.60, c=0.02); add(IRON, bar((0, 0.10, 0), (0, 0.10, 1.05), 0.06)); box("paint:black", -0.11, 0.11, -0.035, -0.02, 1.16, 1.50, c=0.01)
with near(80), at(CX - 8.6, -27.9, G, 180):
    S.bench(1.8, True)
with near(80), at(CX + 8.4, -27.9, G, 180):
    S.bench(1.8, True)

# ================================================================ what the gulls have done, and the gulls
MESS = [(-150.9, -41.2), (-146.0, -39.0), (-133.0, -40.6), (-129.4, -37.0), (-141.3, -47.2), (-138.9, -55.4), (-141.0, -60.8), (-162.0, -67.0), (-157.4, -69.0), (-150.0, -65.9), (-143.0, -68.4), (-136.0, -66.6), (-164.6, -69.2), (-94.0, -28.6), (-97.6, -31.2), (-194.2, -29.6), (-198.4, -33.0)]
for k, (x, y) in enumerate(MESS):
    s, a = 0.55 + 0.12 * (k % 4), k * 1.9; c = [(x + s * math.cos(a + q), y + s * math.sin(a + q), G + 0.013) for q in (0.785, 2.356, 3.927, 5.498)]
    with Q.near(40):
        pic("mess", c, cut=True)
for x, y, z, a in ((-153.2, -43.4, G + 1.09, 200), (-150.6, -43.4, G + 1.09, 150), (-129.5, -43.4, G + 1.09, 300), (CX + 3.0, BY + 0.2, 7.95, 40), (-160.4, PY - 1.2, G + 2.55, 260), (-157.9, PY - 0.9, G + 2.55, 80), (-164.8, PY + 0.42, G + 3.13, 10), (-134.8, PY + 0.42, G + 3.13, 190), (LX - 3.25, -31.4, G + 1.09, 100), (-93.4, -30.4, G + 2.55, 210), (-178.2, -27.42, TOP + 0.445, 30)):
    W.gull(x, y, z, a, sleeps=int(x) % 3 == 0)
for x, y, a in ((-147.2, -40.4, 40), (-146.6, -40.9, 160), (-138.0, -67.9, 250), (-101.0, -25.6, 20)):
    W.gull(x, y, G, a)


# ================================================================ out there
def beacon(x, y, m, col, h=4.4):
    with Q.near(400):
        for k in range(3):
            a = k * 2.094 + 0.4; add(TIMBER, rod([(x + 1.1 * math.cos(a), y + 1.1 * math.sin(a), -3), (x + 0.18 * math.cos(a), y + 0.18 * math.sin(a), h - 0.6)], 0.17, 7))
        add(RUST, turned([(0.42, 0), (0.42, 0.28)], (x, y, h - 1.1), 10)); add("paint:white", turned([(0.34, 0), (0.34, 0.08), (0.10, 0.10), (0.09, 0.7), (0.16, 0.72)], (x, y, h - 0.62), 10))
    add(m, turned([(0.14, 0.12), (0.19, 0.18), (0.19, 0.42), (0.0001, 0.50)], (x, y, h - 0.02), 10)); light("point", (x, y, h + 0.8), col, 60, "night", 0.15)


beacon(-178.0, -92.0, "Red lamp", (1.0, 0.045, 0.02)); beacon(-104.0, -78.0, "Green lamp", (0.04, 1.0, 0.35))
W.far_shore(-440, -85, seed=8, lights=52)
for pts in (((-190, -24.05), (-186, -24.05)), ((-166, -24.05), (-158, -24.05)), ((-126, -24.05), (-121, -24.05)), ((-100, -24.05), (-90, -24.05))):
    S.puddle_leaves(list(pts), int(pts[0][0]) % 7)
sound("ferry_sign", (CX, FY - 1.3, 9), "loop_neon", 0.45); sound("ferry_sea", (CX - 6, -58, -1), "loop_harbour", 0.9); sound("ferry_light", (LX, LY - 3, -1), "loop_harbour", 0.6)
# the engine takes six round pictures a block at most: three along the road, then the hall, the terrace and the pontoon
for px, half in ((-184.0, 26.0), (-134.0, 26.0), (-84.0, 26.0)):
    probe((px, -19.5, 1.5), (px - half, -43.5, 0.0), (px + half, 4.5, 14.0))
probe((CX, -32.7, 1.75), (HX0, BY, G), (HX1, FY, 3.4)); probe((CX, -40.2, 1.8), (CX - 20, -56, G), (CX + 20, BY, 14)); probe((CX - 8, -67.6, 1.8), (CX - 30, -80, G), (CX + 14, -56, 12))
done("Ferry")
W.report()
shot("road", (-122.0, -17.0, 1.6), (-141, -31, 4.0), 24)
shot("front", (-140.6, -15.0, 1.7), (-140, -30, 4.2), 20)
shot("hall", (-139.0, -29.9, 1.76), (-143.4, -34.6, 1.6), 18)
shot("hall2", (-142.6, -35.4, 1.76), (-136.6, -31, 1.7), 18)
shot("terrace", (-129.0, -39.0, 1.76), (-146, -47, 1.7), 20)
shot("gate", (-138.6, -38.2, 1.76), (-140.6, -60, 2.0), 24)
shot("pontoon", (-137.5, -65.2, 1.76), (-158, -71.0, 2.6), 20)
shot("across", (-150.6, -68.8, 1.76), (-138.5, -40, 4.0), 22)
shot("ship", (-160.0, -25.6, 1.76), (-151, -74, 2.5), 30)
shot("light", (-187.0, -22.0, 1.7), (-197, -32, 3.6), 24)
shot("hire", (-168.0, -25.2, 1.76), (-184, -29.5, 0.4), 24)
shot("prom", (-83.0, -24.9, 1.76), (-99, -29.5, 1.4), 24)
shot("booth", (-131.8, -26.0, 1.76), (-128.0, -31.0, 1.7), 24)
shot("span", (-139.2, -50.0, 1.76), (-141.6, -62.0, 1.2), 22)
shot("shore", (-138.0, -57.0, 1.76), (-128.0, -28.0, 0.4), 24)
shot("side", (-146.5, -66.0, 1.76), (-151.0, -71.5, 1.5), 20)
shot("lightnear", (-194.6, -26.4, 1.76), (-197.0, -32.0, 2.4), 18)
shot("corner", (-214, -21.5, 1.76), (-200, -29, 0.0), 26)
shot("stern", (-134.8, -69.6, 1.76), (-142.0, -73.5, 1.2), 20)
shot("boats", (-181.0, -26.2, 1.76), (-178.5, -30.0, -1.4), 20)
shot("launch", (-108.4, -25.6, 1.76), (-112.5, -29.6, -0.6), 22)
shot("scope", (-85.0, -25.2, 1.6), (-86.6, -26.8, 1.0), 26)
shot("back", (-134.0, -41.5, 1.76), (-143.0, -36.0, 2.0), 18)
shot("hill", (-112, 78, 42), (-146, -45, 0), 28)
shot("above", (-168, -108, 30), (-146, -48, 0), 24)
import _lamps; _lamps.night()
finish()
