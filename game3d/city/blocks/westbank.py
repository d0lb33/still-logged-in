"""The strip between the canal and Ferry Street: a chandler's, a row of small houses, a boatyard with a hull on props, more houses, a toll cottage,
and the towpath with its lamps and two narrowboats. Both canal bridges are here too: riveted plate girders at Harbour Street, three flat stone
arches at Park Street. Each keeps its footways outside the girders, so the carriageway the plan draws stays bare.
  AROUND=1 SAVE=0 SHOT=a,b RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/westbank.py      DAY=1: plain light"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa: E402,F401,F403
import facade as F  # noqa: E402
import shops  # noqa: E402
import street as S  # noqa: E402
import _canal_parts as Q  # noqa: E402
from _canal_parts import strut, word, coping, rivets  # noqa: E402

b = block("westbank")
yard(bpy.data.materials["Street setts"])
Q.words("westbank")
s = F.Soup("westbank")
rng = s.rng
W, E, N = -199.5, -185.2, 139.9                    # the lot
WX, EX = -222.0, -202.0                            # the water


# ================================================================ Harbour Street bridge: two plate girders, footways hung outside them
def girder(y, out, x0=WX - 0.15, x1=EX + 0.15, top=1.42, low=-0.98):
    """A riveted plate girder at y; out is +1 when the footway is on its +y side."""
    n = 14
    with s.turn(0, y, 0, 0):
        s.box("Verdigris", x0, x1, -0.02, 0.02, low, top, "")
        rise = lambda t: 0.0
        for z, k in ((top, 0.21), (low, 0.21)):
            s.box("Verdigris", x0, x1, -k, k, z - 0.035, z + 0.035, "")
            s.box("Verdigris", x0 + 3.2, x1 - 3.2, -k + 0.02, k - 0.02, z + 0.035, z + 0.06, "b")
            for q in (-1, 1):
                a = z - 0.035 if z > 0 else z + 0.035
                s.box("Verdigris", x0, x1, min(q * 0.02, q * 0.13), max(q * 0.02, q * 0.13), min(a, a - 0.02 * (1 if z > 0 else -1)), max(a, a - 0.02 * (1 if z > 0 else -1)), "")
                s.box("Verdigris", x0, x1, min(q * 0.02, q * 0.036), max(q * 0.02, q * 0.036), *((z - 0.16, z - 0.035) if z > 0 else (z + 0.035, z + 0.16)), "")
                rivets(s, "Verdigris", (x0 + 0.1, q * 0.036, z - 0.10 if z > 0 else z + 0.10), (x1 - 0.1, q * 0.036, z - 0.10 if z > 0 else z + 0.10), 0.13, (0, q, 0), 0.017, 26)
            for q in (-1, 1):
                rivets(s, "Verdigris", (x0 + 0.1, q * 0.15, z + 0.035), (x1 - 0.1, q * 0.15, z + 0.035), 0.13, (0, 0, 1), 0.017, 20)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            for q in (-1, 1):
                s.box("Verdigris", x - 0.05, x + 0.05, min(q * 0.02, q * 0.034), max(q * 0.02, q * 0.034), low + 0.035, top - 0.035, "tb")
                s.box("Verdigris", x - 0.008, x + 0.008, min(q * 0.03, q * 0.15), max(q * 0.03, q * 0.15), low + 0.035, top - 0.035, "tb")
                for e in (-0.033, 0.033):
                    rivets(s, "Verdigris", (x + e, q * 0.034, low + 0.2), (x + e, q * 0.034, top - 0.2), 0.13, (0, q, 0), 0.015, 22)
                if i in (4, 7, 10):                                          # plates join under a cover strip
                    s.box("Verdigris", x - 0.17, x + 0.17, min(q * 0.02, q * 0.029), max(q * 0.02, q * 0.029), low + 0.16, top - 0.16, "")


def rail(a, b, z=G, h=1.12, m="Ironwork"):
    """Iron palings along a footway."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a); d = (b - a) / L
    for e, w, t in ((h, 0.07, 0.035), (0.14, 0.05, 0.02)):
        strut(s, m, (*a, z + e), (*b, z + e), w, t, True)
    n = max(1, round(L / 1.9))
    for i in range(n + 1):
        p = a + d * L * i / n
        s.lathe(m, *p, [(0.05, z), (0.05, z + 0.06), (0.028, z + 0.12), (0.028, z + h), (0.05, z + h + 0.05), (0.0, z + h + 0.12)], 6)
    with s.near(70):
        k = int(L / 0.125)
        for i in range(1, k):
            p = a + d * L * i / k
            s.box(m, p[0] - 0.008, p[0] + 0.008, p[1] - 0.008, p[1] + 0.008, z + 0.15, z + h - 0.02, "tb")


def pier(x, y, z0=-3.2, w=0.92, h=1.75, lamp_=True, seat=G):
    """An end pillar of the bridge, with a lantern on it."""
    a = w / 2
    s.box("Quay blocks", x - a, x + a, y - a, y + a, z0, h - 0.34, "tb")
    s.box("Dressed stone", x - a - 0.05, x + a + 0.05, y - a - 0.05, y + a + 0.05, seat - 0.02, seat + 0.26, "b")
    s.sweep("Dressed stone", [(x - a, y + a), (x - a, y - a), (x + a, y - a), (x + a, y + a)], [(0, h - 0.36), (0.05, h - 0.32), (0.10, h - 0.20), (0.10, h - 0.08), (0.0, h), (-a, h + 0.12)], closed=True, caps=False)
    if lamp_:
        s.lathe("Ironwork", x, y, [(0.17, h + 0.08), (0.17, h + 0.16), (0.10, h + 0.24), (0.055, h + 0.40), (0.05, h + 1.25), (0.09, h + 1.30), (0.09, h + 1.36), (0.04, h + 1.42), (0.04, h + 1.52), (0.16, h + 1.58)], 9)
        z = h + 1.58
        s.lathe("Lantern glass", x, y, [(0.13, z), (0.21, z + 0.42)], 6)
        s.lathe("Lantern mantle", x, y, [(0.0, z + 0.06), (0.035, z + 0.09), (0.045, z + 0.18), (0.0, z + 0.26)], 6)
        s.lathe("Ironwork", x, y, [(0.255, z + 0.40), (0.255, z + 0.44), (0.13, z + 0.60), (0.06, z + 0.66), (0.07, z + 0.72), (0.0, z + 0.84)], 6)
        with s.near(90):
            for i in range(6):
                t = 2 * math.pi * i / 6
                strut(s, "Ironwork", (x + 0.135 * math.cos(t), y + 0.135 * math.sin(t), z), (x + 0.215 * math.cos(t), y + 0.215 * math.sin(t), z + 0.42), 0.016, 0.016)
        Q.lamp(s, (x, y, z + 0.30), LANTERN, 250, 0.06, name="Bridge lantern")


YN, YS = -4.60, -23.86                             # the girders; the kerbs are at -4.9 and -23.5
girder(YN, 1), girder(YS, -1)
for y0, y1 in ((-4.36, -2.30), (-26.10, -24.10)):  # the footways: planks of stone on brackets
    s.box("Paving", WX, EX, y0, y1, G - 0.11, G, "lr")
    o = 1 if y0 > -10 else -1
    edge = y1 if o > 0 else y0
    s.box("Hull black", WX, EX, min(edge, edge + o * 0.05), max(edge, edge + o * 0.05), G - 0.28, G + 0.03, "")
    rivets(s, "Hull black", (WX + 0.2, edge + o * 0.05, G - 0.14), (EX - 0.2, edge + o * 0.05, G - 0.14), 0.16, (0, o, 0), 0.017, 24)
    for i in range(15):
        x = WX - 0.15 + 20.3 * i / 14
        g = YN if o > 0 else YS
        s.prism("Hull black", [(g + o * 0.15, -0.82), (edge, G - 0.24), (edge, G - 0.11), (g + o * 0.15, G - 0.11)], x - 0.012, x + 0.012, "x", ends=2)
        strut(s, "Hull black", (x, g + o * 0.15, -0.82), (x, edge, G - 0.24), 0.11, 0.02)
    rail((WX, edge - o * 0.05), (EX, edge - o * 0.05))
    deck([(WX - 0.1, y0 + 0.02), (EX + 0.1, y0 + 0.02), (EX + 0.1, y1 - 0.02), (WX - 0.1, y1 - 0.02)])
for i in range(15):                                # below: cross girders and the trough the road lies in
    x = WX - 0.15 + 20.3 * i / 14
    Q.ibeam(s, "Hull plate", (x, YS + 0.03, -0.62), (x, YN - 0.03, -0.62), 0.22, 0.52)
    with s.near(60):
        for y in (YS + 0.05, YN - 0.05):
            o = 1 if y < -14 else -1
            s.prism("Hull black", [(y, -0.92), (y + o * 0.5, -0.88), (y, 0.0 - 0.38 + 0.3)][::o], x - 0.01, x + 0.01, "x", ends=2)
s.quad("Hull plate", (WX, YN - 0.02, -0.355), (EX, YN - 0.02, -0.355), (EX, YS + 0.02, -0.355), (WX, YS + 0.02, -0.355))
for y in np.linspace(YS + 2.4, YN - 2.4, 6):
    Q.ibeam(s, "Hull plate", (WX, y, -0.50), (EX, y, -0.50), 0.14, 0.26)
for y, r in ((-7.4, 0.17), (-8.0, 0.09)):          # the mains cross with the road
    s.tube("Rust iron", [(WX, y, -1.06), (EX, y, -1.06)], r, 8)
for x, yaw in ((WX, 90), (EX, -90)):               # abutments: cut stone to the dock floor, a bearing shelf, pads
    y0, y1 = -26.35, -2.2
    with s.turn(x, y0 if yaw > 0 else y1, 0, yaw):
        L = y1 - y0
        s.wall("Quay blocks", 0, L, -3.2, -0.98 - 0.12)
        s.box("Dressed stone", 0, L, -0.10, 0.6, -1.12, -1.02, "k")
        s.add("Quay blocks", [(0, 0.35, -1.02), (L, 0.35, -1.02), (L, 0.35, -0.02), (0, 0.35, -0.02)], ((0, 1, 2, 3),))
        n = 44
        v = []
        for i in range(n + 1):
            t = L * i / n
            v += [(t, -0.012, -3.2), (t, -0.012, -1.42 + 0.16 * math.sin(t * 0.7) + rng.uniform(-0.12, 0.14))]
        s.add("Quay weed", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)])
for x in (WX - 0.62, EX + 0.62):
    for y in (YN + 0.02, YS - 0.02):
        pier(x, y, w=0.94)
with s.turn(EX + 0.62, YN + 0.02 + 0.47, 0, 180):  # its plate, read from the towpath
    word(s, "bridge", 0, 0.62, w=0.62, y=-0.014)

for x, y, yaw in ((EX, -9.0, -90), (EX, -19.0, -90), (WX, -14.0, 90)):          # lamps under it, for the lightermen
    with s.turn(x, y, 0, yaw):
        Q.bulkhead(s, 0, -1.32, 0.0, 420)

# ================================================================ Park Street bridge: three flat arches of the same stone as the quay
Y0, Y1 = 140.75, 159.25                            # outer faces
P0, P1, P2 = 141.20, 158.80, 0.45
LOW = -3.2
spans = [(WX + 0.0, WX + 5.9), (WX + 7.1, WX + 12.9), (WX + 14.1, EX)]
SPR, CROWN = -1.35, -0.42


def arc(a, c, n=12):
    r = CROWN - SPR
    w = (c - a) / 2
    R = (w * w + r * r) / (2 * r)
    m = (a + c) / 2
    t = math.asin(w / R)
    return [(m + R * math.sin(q), CROWN - R + R * math.cos(q)) for q in np.linspace(-t, t, n + 1)]


for face, yaw in ((Y0, 0), (Y1, 180)):
    x_ = (lambda q: q) if yaw == 0 else (lambda q: -q)
    with s.turn(0, face, 0, yaw):
        sp = spans if yaw == 0 else [(-b_, -a_) for a_, b_ in spans][::-1]
        x0, x1 = (WX, EX) if yaw == 0 else (-EX, -WX)
        # spandrels: a strip over every arch, whole wall over the piers
        for a, c in sp:
            A = arc(a, c)
            v = []
            for x, z in A:
                v += [(x, 0, z), (x, 0, G + 0.05)]
            s.add("Quay blocks", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(A) - 1)], off=(0.3, 0, 0))
            B = arc(a, c, 15)                                                 # voussoirs, stone by stone
            m = (a + c) / 2
            for i in range(15):
                p, q = B[i], B[i + 1]
                up = 0.44 if i != 7 else 0.52
                nrm = lambda e: np.array((e[0] - m, e[1] - (CROWN - ((c - a) ** 2 / 4 + (CROWN - SPR) ** 2) / (2 * (CROWN - SPR)))))
                e0, e1 = (nrm(p), nrm(q))
                e0, e1 = e0 / np.linalg.norm(e0), e1 / np.linalg.norm(e1)
                g = 0.006
                d = np.array(q) - np.array(p); d /= np.linalg.norm(d)
                s.prism("Dressed stone", [tuple(np.array(p) + d * g), tuple(np.array(q) - d * g), tuple(np.array(q) + e1 * up - d * g), tuple(np.array(p) + e0 * up + d * g)], -0.05 - (0.04 if i == 7 else 0) - rng.uniform(0, 0.012), 0.3, ends=1)
        for (a, c), (d, e) in zip(sp, sp[1:]):
            s.add("Quay blocks", [(c, 0, SPR - 0.0), (d, 0, SPR - 0.0), (d, 0, G + 0.05), (c, 0, G + 0.05)], ((0, 1, 2, 3),), off=(0.3, 0, 0))
        s.sweep("Dressed stone", [(x0 - 0.2, 0), (x1 + 0.2, 0)], [(0, G + 0.0), (0.10, G + 0.05), (0.12, G + 0.18), (0.0, G + 0.24)])
        # the parapet: courses, then a coping with its stones cramped together
        s.box("Quay blocks", x0 - 0.2, x1 + 0.2, 0.0, 0.45, G - 0.02, 1.16, "tb", off=(0.3, 0, 0))
        x = x0 - 0.2
        while x < x1 + 0.19:
            n = min(rng.uniform(0.9, 1.3), x1 + 0.2 - x)
            if x1 + 0.2 - x - n < 0.4:
                n = x1 + 0.2 - x
            z = 1.16 + rng.uniform(-0.004, 0.006)
            s.prism("Dressed stone", [(-0.06, z), (0.51, z), (0.51, z + 0.10), (0.36, z + 0.17), (0.09, z + 0.17), (-0.06, z + 0.10)][::1], x + 0.004, x + n - 0.004, "x", ends=2)
            x += n
for a, c in spans:                                 # the vaults
    A = arc(a, c)
    v, f = [], []
    for x, z in A:
        v += [(x, Y0 + 0.02, z), (x, Y1 - 0.02, z)]
    s.add("Quay blocks", v, [(2 * i + 1, 2 * i + 3, 2 * i + 2, 2 * i) for i in range(len(A) - 1)], uv=None)
for x0, x1 in ((spans[0][1], spans[1][0]), (spans[1][1], spans[2][0])):      # river piers with pointed ends
    xm = (x0 + x1) / 2
    ring = [(x0, Y0), (xm, Y0 - 0.95), (x1, Y0), (x1, Y1), (xm, Y1 + 0.95), (x0, Y1)]
    v = [(x, y, z) for z in (LOW, SPR) for x, y in ring]
    s.add("Quay blocks", v, [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)])
    s.add("Quay weed", [((x - xm) * 1.03 + xm, y + (0.02 if y > 150 else -0.02), z) for x, y, z in [(p[0], p[1], h) for h in (LOW, Q.WATER + 0.24) for p in ring]], [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)])
    for y, o in ((Y0, -1), (Y1, 1)):
        s.add("Dressed stone", [(x0 - 0.05, y, SPR), (xm, y + o * 1.02, SPR), (x1 + 0.05, y, SPR), (xm, y, SPR + 0.62)], ((0, 1, 3, -1), (1, 2, 3, -1)) if o < 0 else ((1, 0, 3, -1), (2, 1, 3, -1)))
for x, yaw in ((WX, 90), (EX, -90)):
    with s.turn(x, Y0 if yaw > 0 else Y1, 0, yaw):
        s.wall("Quay blocks", 0, Y1 - Y0, LOW, SPR)
        s.box("Quay weed", 0, Y1 - Y0, -0.012, 0.1, LOW, Q.WATER + 0.26, "tbk")
for y0, y1 in ((P0, 143.5), (156.5, P1)):          # the footways, level with the pavement each side
    s.box("Paving", WX, EX, y0, y1, -0.03, G, "b")
    e = 143.5 if y0 < 150 else 156.5
    s.box("Granite kerb", WX, EX, min(e, e + (0.0 if y0 < 150 else 0.16)) - (0.16 if y0 < 150 else 0), max(e, e + (0 if y0 < 150 else 0.16)), -0.04, G + 0.004, "b")
    deck([(WX - 0.1, y0 + 0.02), (EX + 0.1, y0 + 0.02), (EX + 0.1, y1), (WX - 0.1, y1)])
for x in (WX - 0.62, EX + 0.62):
    for y, o in ((Y0 + 0.22, 1), (Y1 - 0.22, -1)):
        pier(x, y, w=0.94)

for x, y, yaw in ((EX, 146.0, -90), (EX, 154.0, -90), (spans[0][1], 146.0, -90), (spans[2][0], 143.6, 90), (spans[1][1], 151.0, -90)):
    with s.turn(x, y, 0, yaw):
        Q.bulkhead(s, 0, -1.28 if x == EX else -1.45, -0.02, 260)

# ================================================================ the towpath
with s.turn(EX, 140.3, 0, -90):
    Q.quay_wall(s, 142.4, ladders=(18.0, 57.0, 95.0, 128.0), skip=[(24, 45), (78, 97)])
with s.turn(EX, 140.3, 0, -90):
    for x in (24.6, 34.4, 43.9, 79.0, 88.6, 96.4, 112.0):
        Q.bollard(s, x, 0.40, G, 0.13, 0.46)
for i, y in enumerate((6.5, 22.0, 38.5, 54.5, 71.0, 87.5, 104.0, 120.5, 135.0)):
    with s.turn(W - 0.27, y, G, -90):
        Q.post_lamp(s, 3.7 + rng.uniform(-0.05, 0.05))


# ================================================================ boats
def narrowboat(L=15.5, hull="Hull black", cabin="Hull plate", name="patience", lit=(1, 2), seed=1):
    """A canal boat along x, bow toward +x, floating: z 0 is the water. Two metres ten in the beam."""
    w, a, c = 1.05, -L / 2, L / 2
    r = random.Random(seed)
    st = [(a, 0.35), (a + 0.35, 0.72), (a + 0.9, 0.94), (a + 1.6, w), (c - 2.9, w), (c - 1.8, 0.92), (c - 0.9, 0.62), (c - 0.35, 0.28), (c, 0.02)]
    sheer = lambda x: 0.62 + 0.30 * max(0, (x - c + 3.2) / 3.2) ** 2 + 0.05 * max(0, (a + 1.5 - x) / 1.5)
    for q in (-1, 1):
        P = [[(x, q * b_ * k, z) for k, z in ((0.96, -0.35), (0.99, 0.06), (1.0, 0.30), (1.04, 0.32), (1.04, 0.38), (1.0, 0.40), (1.0, sheer(x) - 0.06), (1.05, sheer(x) - 0.05), (1.05, sheer(x)), (0.93, sheer(x) + 0.01))] for x, b_ in st]
        Q.grid(s, hull, P, q > 0)
    s.add(hull, [(x, q * b_ * 0.94, sheer(x) - 0.04) for x, b_ in st for q in (-1, 1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(st) - 1)])
    k0, k1 = a + 2.2, c - 3.6
    H = 1.55                                                                   # cabin sides lean in
    wins = [k0 + 1.7 + i * (k1 - k0 - 3.0) / 3 for i in range(4)]
    for q in (-1, 1):
        ox = 0.90
        with s.turn((k0 if q < 0 else k1), q * ox, 0.60, 0 if q < 0 else 180):
            l = k1 - k0
            xs = [x - k0 if q < 0 else k1 - x for x in wins]
            s.wall(cabin, 0, l, 0, H - 0.60, [(x - 0.42, x + 0.42, 0.36, 0.78, 0) for x in xs])
            for i, x in enumerate(xs):
                o = [(x - 0.42, 0.36), (x + 0.42, 0.36), (x + 0.42, 0.78), (x - 0.42, 0.78)]
                s.ring("Zinc", [(x - 0.47, 0.31), (x + 0.47, 0.31), (x + 0.47, 0.83), (x - 0.47, 0.83)], o, -0.02, 0.05)
                on = i in lit
                s.flat("Curtain lit" if on else "Window glass", [(x - 0.45, 0.34), (x + 0.45, 0.34), (x + 0.45, 0.80), (x - 0.45, 0.80)], 0.045)
                s.box("Zinc", x - 0.012, x + 0.012, 0.0, 0.045, 0.36, 0.78, "ktb")
                if on:
                    s.quad("Paint dark", (x + 0.10, 0.040, 0.36), (x + 0.26, 0.040, 0.36), (x + 0.24, 0.040, 0.52), (x + 0.12, 0.040, 0.52))       # a jug on the sill
                    Q.lamp(s, (x, -0.22, 0.58), kelvin(2500), 2.2, 0.2, "spot", (x, -2.0, 0.1), 140)
            word(s, name, l * 0.5 - 0.1, 0.42, w=1.35, y=-0.012)
            for z in (0.06, H - 0.60 - 0.09):
                s.box("Paint cream", 0.08, l - 0.08, -0.008, 0, z, z + 0.022, "k")
    roof = [(-0.96, H), (-0.5, H + 0.07), (0, H + 0.09), (0.5, H + 0.07), (0.96, H)]
    s.prism(hull, [(y, z) for y, z in roof] + [(0.96, H - 0.05), (-0.96, H - 0.05)], k0 - 0.12, k1 + 0.10, "x", ends=2)
    for x, m_ in ((k0, 0), (k1, 1)):
        with s.turn(x, 0.90 if not m_ else -0.90, 0.60, -90 if not m_ else 90):
            s.wall(cabin, 0, 1.8, 0, H - 0.6)
            s.box("Old timber", 0.55, 1.25, -0.03, 0, 0.02, H - 0.68, "k")
            s.box("Ironwork", 0.89, 0.91, -0.04, -0.03, 0.02, H - 0.68, "k")
    s.lathe("Ironwork", k0 + 0.9, 0.42, [(0.07, H + 0.04), (0.055, H + 0.10), (0.055, H + 0.62), (0.085, H + 0.63), (0.085, H + 0.68), (0.0, H + 0.70)], 8)        # the stove pipe
    s.box("Old timber", k0 + 3, k0 + 6.6, -0.5, -0.24, H + 0.10, H + 0.14, "")                                                                              # plank, pole, a box of herbs, a can
    s.tube("Old timber", [(k0 + 2.2, 0.35, H + 0.12), (k0 + 7.0, 0.45, H + 0.13)], 0.022, 5, caps=True)
    s.lathe("Verdigris", k1 - 1.0, -0.2, [(0.11, H + 0.08), (0.12, H + 0.28), (0.07, H + 0.33), (0.07, H + 0.40), (0.0, H + 0.40)], 9)
    s.box("Old timber", k1 - 2.6, k1 - 1.9, -0.25, 0.10, H + 0.08, H + 0.26, "")
    s.tube("Ironwork", [(a + 0.7, 0, 0.66), (a + 0.7, 0, 1.25), (a + 0.95, 0, 1.36), (a + 1.75, 0, 1.40)], 0.022, 5, caps=True)                                 # the tiller
    s.box("Hull black", a - 0.42, a - 0.06, -0.02, 0.02, -0.3, 0.42, "")
    Q.grid(s, "Rope", [[(c - 0.02 + 0.10 * math.cos(t), y, 0.42 + 0.16 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)] for y in np.linspace(-0.22, 0.22, 5)])
    # the well deck: a sheet over a frame
    P = [[(x, y, z) for y, z in ((-0.93, sheer(x) - 0.02), (-0.86, 1.05), (-0.45, 1.32), (0, 1.38), (0.45, 1.32), (0.86, 1.05), (0.93, sheer(x) - 0.02))] for x in (k1 + 0.02, k1 + 0.7, k1 + 1.4)]
    Q.grid(s, "Street sheeting", P, True)
    s.add("Street sheeting", P[-1], ((0, 1, 2, -1), (0, 2, 4, -1), (2, 3, 4, -1), (0, 4, 6, -1), (4, 5, 6, -1)))


with s.turn(-203.35, 106.5, Q.WATER, 90):
    narrowboat(16.2, name="patience", lit=(1, 2, 3), seed=1)
with s.turn(-203.30, 52.6, Q.WATER, -90):
    narrowboat(13.8, "Rust iron", "Verdigris", "slow", (0,), 2)
for y, z, by in ((98.7, -0.98, 96.4 - 0.0), (114.3, -0.75, 115.7)):                                  # mooring lines
    Q.rope(s, (-202.7, y, z), (-201.62, 140.3 - (43.9 if y < 100 else 24.6), 0.42), 0.18, 0.02)
for y, z, k in ((46.1, -0.95, 96.4), (59.2, -1.0, 79.0)):
    Q.rope(s, (-202.7, y, z), (-201.62, 140.3 - k, 0.42), 0.18, 0.02)
strut(s, "Old timber", (-202.45, 103.4, -0.10), (-201.3, 103.4, 0.24), 0.32, 0.05, True)              # a plank ashore

# ================================================================ houses
s.flush("Westbank")
ferry = lambda y: at(E, y, G, 90)
with at(-193.6, 0, G, 0):                          # the chandler's, on the corner
    c = F.building(8.4, 11.0, 3, "harbour", 21, "shops", corner="right", left=9.0, back=True, wall="Clapboard", lit=0.34, hoist=True, roof="gable", awkward=False)
    x0, x1 = c["bays"][0]
    with at((x0 + x1) / 2, 0, 0, 0):
        shops.shopfront(x1 - x0, "hardware", "TAR & TWINE", state="open", seed=6, depth=0, sign="painted")
with at(W, 0, G, 0):
    F.building(5.9, 9.2, 2, "stucco", 4, "doors", left=True, right=False, back=True, wall="Stucco cream", roof="ridge", lit=0.4, fire=0, oriel=0, porch=0, balcony=0)
rows = [
    # y, width, depth, floors, style, more
    (11.0, 6.3, 8.6, 2, "stucco", dict(wall="Brick common", roof="ridge", lit=0.5, left=False, right=True)),
    (17.3, 5.7, 9.0, 3, "italianate", dict(wall="Brick soot", lit=0.3, left=6.5, right=7.0)),
    (23.0, 6.8, 8.4, 2, "harbour", dict(roof="gable", lit=0.4, left=False, right=6.0)),
    (29.8, 5.9, 9.0, 2, "stucco", dict(wall="Stucco cream", roof="ridge", lit=0.35, left=False, right=True)),
    (35.7, 6.6, 8.8, 3, "tenement", dict(wall="Brick common", lit=0.35, left=6.5, right=True)),
    (93.0, 6.4, 8.8, 3, "harbour", dict(roof="gable", lit=0.4, left=True, right=6.5)),
    (99.4, 5.6, 8.6, 2, "stucco", dict(wall="Brick common", roof="ridge", lit=0.5, left=False, right=False)),
    (105.0, 6.8, 9.0, 2, "stucco", dict(wall="Stucco cream", roof="ridge", lit=0.35, left=False, right=False)),
    (111.8, 6.0, 9.2, 3, "italianate", dict(wall="Brick soot", lit=0.3, left=6.5, right=6.5)),
    (117.8, 5.7, 8.6, 2, "stucco", dict(wall="Brick common", roof="ridge", lit=0.4, left=False, right=6.0)),
    (123.5, 6.4, 9.0, 2, "harbour", dict(roof="gable", lit=0.4, left=6.0, right=False)),
]
for i, (y, w, d, n, style, more) in enumerate(rows):
    with ferry(y):
        F.building(w, d, n, style, 31 + i * 3, "doors", back=True, fire=0, oriel=0, balcony=0, porch=1 if i in (0, 1, 3, 4, 5, 6, 8, 9) else 0, stoop=0.3 if style != "harbour" else 0.0, **more)
with at(E, N, G, 180):                             # the corner of Park Street
    F.building(8.2, 10.0, 3, "stucco", 12, "doors", corner="left", right=6.5, back=True, wall="Brick soot", lit=0.35, fire=0, oriel=0, balcony=0, porch=1)
with at(E - 8.2, N, G, 180):                       # the toll cottage
    F.building(6.1, 8.0, 2, "stucco", 15, "doors", left=False, right=True, back=True, wall="Stucco cream", roof="ridge", lit=0.6, fire=0, oriel=0, balcony=0, porch=1)
s.rng = rng

# ================================================================ backs: yard walls to the towpath, a door in each, a tree over one
Y0B, Y1B = 46.6, 90.0                              # the boatyard
with s.turn(W, 42.3, G, -90):
    F.wall_strip(s, 33.0, 1.9, "Brick common", gaps=[(4.0, 5.0), (12.4, 13.4), (22.0, 23.0)])
    for x in (4.5, 12.9, 22.5):
        F.door(s, x, 1.0, 1.85, 0, "plank", rng.choice(("Verdigris", "Hull plate", "Old timber")), "Old timber", 0.12, 0, False, 0.0)
with s.turn(W, 131.8, G, -90):
    F.wall_strip(s, 38.6, 1.9, "Brick soot", gaps=[(5.0, 6.0), (17.5, 18.5), (27.6, 28.6)])
    for x in (5.5, 18.0, 28.1):
        F.door(s, x, 1.0, 1.85, 0, "plank", rng.choice(("Verdigris", "Hull plate", "Old timber")), "Old timber", 0.12, 0, False, 0.0)
for y in (17.3, 23.4, 29.8, 35.9, 99.4, 105.2, 111.8, 117.8, 123.6):                                 # between one yard and the next
    with s.turn(W + 0.3, y, G):
        F.wall_strip(s, 4.9, 1.7, "Brick common", piers=9)

# ================================================================ the boatyard
with s.turn(E, Y0B, G, 90):
    L = Y1B - Y0B
    F.wall_strip(s, 29.5, 2.3, "Brick soot", gaps=[(17.0, 22.4)])
    Q.gate(s, 5.2, 2.5, 19.7, 0.15, "timber", None, 84, True)
    s.box("Old timber", 6.2, 11.0, -0.16, -0.12, 0.96, 1.74, ""); s.box("Old timber", 6.95, 10.25, -0.16, -0.12, 0.40, 0.86, "")
    for x in (6.5, 8.6, 10.7):
        s.box("Old timber", x - 0.05, x + 0.05, -0.12, 0.0, 0.42 if x == 8.6 else 1.0, 1.70, "")
    word(s, "boatyard", 8.6, 1.0, w=4.6, y=-0.172)
    word(s, "mended", 8.6, 0.42, w=3.2, y=-0.172)
    Q.shade_lamp(s, 8.6, 2.25, -0.02, 0.75, 170)
with s.turn(W, Y1B, G, -90):                                                                         # open to the towpath, but for posts and a chain
    for x in np.arange(13.6, 43.3, 2.3):
        s.box("Old timber", x - 0.08, x + 0.08, 0.02, 0.18, 0, 0.95, "b")
    with s.near(60):
        for x in np.arange(13.6, 41.0, 2.3):
            if not 24 < x < 29:
                Q.rope(s, (x, 0.10, 0.85), (x + 2.3, 0.10, 0.85), 0.14, 0.014, 5, "Ironwork", 4)
SHED = (-198.9, -185.2, 76.4, 89.6)
with s.turn(SHED[0], SHED[2], G):                                                                    # the building shed: tarred boards on posts, its doors open to the yard
    w, d, h, r = SHED[1] - SHED[0], SHED[3] - SHED[2], 5.2, 3.0
    s.prism("Old timber", [(0, h - 0.4), (w, h - 0.4), (w, h), (w / 2, h + r), (0, h)], 0.0, 0.12, ends=2)
    s.wall("Old timber", 0, 3.4, 0, h - 0.4), s.wall("Old timber", w - 3.4, w, 0, h - 0.4)
    for x0, sg in ((3.4, -1), (w - 3.4, 1)):                                                         # leaves folded back against the wall
        s.box("Verdigris", min(x0, x0 + sg * 3.2), max(x0, x0 + sg * 3.2), -0.10, -0.03, 0.08, h - 0.5, "")
        strut(s, "Old timber", (x0 + sg * 0.1, -0.13, 0.4), (x0 + sg * 3.1, -0.13, h - 0.9), 0.05, 0.16)
        for z in (0.35, h - 0.85):
            s.box("Old timber", min(x0, x0 + sg * 3.2), max(x0, x0 + sg * 3.2), -0.15, -0.10, z, z + 0.16, "")
    s.box("Ironwork", 0.1, w - 0.1, -0.16, -0.04, h - 0.45, h - 0.36, "")
    for k, (t, L) in enumerate((((w, 0, 0, 90), d), ((w, d, 0, 180), w), ((0, d, 0, -90), d))):
        with s.turn(*t):
            ops = [((i + 0.5) * L / 3 - 0.8, (i + 0.5) * L / 3 + 0.8, 2.2, 3.7, 0) for i in range(3)] if k != 1 else []
            s.wall("Old timber", 0, L, 0, h if k != 1 else h, ops)
            for i, o in enumerate(ops):
                Q.works_window(s, (o[0] + o[1]) / 2, o[2], 1.6, 1.5, 0, "lit" if (k, i) in ((0, 1), (2, 0), (2, 1)) else "old", "Old timber", 0.03, (0.4, 0.5))
            if k == 1:
                s.prism("Old timber", [(0, h), (w, h), (w / 2, h + r)], 0, 0.1, ends=2)
            for i in range(int(L / 0.6) + 1):
                s.box("Old timber", i * 0.6 - 0.02, i * 0.6 + 0.02, -0.02, 0, 0, h, "tbk")
    for q in (-1, 1):
        x0, x1 = w / 2 + q * (w / 2 + 0.4), w / 2
        e = h - 0.4 * r / (w / 2) + 0.10
        v = (x0, d + 0.3, e), (x0, -0.45, e), (x1, -0.45, h + r + 0.10), (x1, d + 0.3, h + r + 0.10)
        Q.sheets(s, "Corrugated", *(v if q < 0 else (v[1], v[0], v[3], v[2])), 0.25)
        u = [(a, b_, c_ - 0.05) for a, b_, c_ in v]
        s.quad("Corrugated", *(u[::-1] if q < 0 else (u[0], u[1], u[2], u[3])))
    for y in (0.6, 4.4, 8.2, 12.2):                                                                  # inside: a frame and a hull half planked
        for x in (0.5, w - 0.5):
            s.box("Old timber", x - 0.1, x + 0.1, y - 0.1, y + 0.1, 0, h, "tb")
        strut(s, "Old timber", (0.5, y, h - 0.1), (w - 0.5, y, h - 0.1), 0.16, 0.22)
        for q in (-1, 1):
            strut(s, "Old timber", (w / 2 + q * (w / 2 - 0.5), y, h), (w / 2, y, h + r - 0.1), 0.12, 0.18)
    for x in (4.2, 9.4):
        s.box("Zinc", x - 0.7, x + 0.7, 3.9, 4.1, h - 0.42, h - 0.30, ""); s.tube("Street cold tube", [(x - 0.62, 4.0, h - 0.45), (x + 0.62, 4.0, h - 0.45)], 0.022, 6, caps=True)
        Q.lamp(s, (x, 4.0, h - 0.55), kelvin(3200), 300, 0.3, "spot", (x, 3.4, 0), 165)
    s.box("Old timber", 0.35, 1.15, 5.2, 11.6, 0.86, 0.93, ""); s.box("Old timber", 0.4, 1.1, 5.4, 11.4, 0.2, 0.26, "")
    for y in (5.4, 8.4, 11.4):
        for x in (0.42, 1.08):
            s.box("Old timber", x - 0.05, x + 0.05, y - 0.05, y + 0.05, 0, 0.86, "tb")


def hull(L=11.6, beam=3.4, deep=2.3, m="Hull black", planked=1.0, ribs=False):
    """A wooden boat's hull along x, bow at +x, z 0 the bottom of its keel."""
    n, k = 22, 9
    P = []
    for i in range(n + 1):
        t = i / n
        x = -L / 2 + L * t
        full = max(0.0, 1 - abs(t - 0.42) ** 2.4 / (0.58 if t > 0.42 else 0.60) ** 2.4)
        hb = beam / 2 * (full ** 0.62 if t > 0.42 else 0.50 + 0.50 * full ** 0.8)
        shr = deep + 0.62 * max(0, (t - 0.4) / 0.6) ** 2 + 0.24 * max(0, (0.4 - t) / 0.4) ** 2
        z0 = 0.30 + (0.95 * max(0, (t - 0.86) / 0.14) ** 2) + (0.50 * max(0, (0.16 - t) / 0.16) ** 1.4)
        row = []
        for j in range(k + 1):
            u = j / k
            f = math.sin(min(1, u * 1.18) * math.pi / 2) ** (0.62 + 0.75 * max(0, (t - 0.5) / 0.5) + 0.35 * max(0, (0.25 - t) / 0.25))
            row.append((x + 0.55 * u * max(0, (t - 0.8) / 0.2) ** 2, max(0.03, hb * f), z0 + (shr - z0) * u ** 1.12))
        P.append(row)
    for q in (-1, 1):
        for j in range(k):
            if j / k >= planked and j < k - 1:
                continue
            o = 0.012
            R = [[(p[j][0], q * p[j][1] + q * o, p[j][2]), (p[j + 1][0], q * p[j + 1][1], p[j + 1][2] + 0.012)] for p in P]                    # strake by strake, each a finger proud
            Q.grid(s, m if j < 6 or ribs else ("Paint cream" if j == 6 else "Verdigris"), R, q > 0)
        s.tube("Old timber", [(p[-1][0], q * (p[-1][1] + 0.03), p[-1][2]) for p in P], 0.05, 5, caps=True)
    if ribs:
        for i in range(2, n, 1):
            for q in (-1, 1):
                s.tube("Old timber", [(p[0], q * max(0.02, p[1] - 0.05), p[2]) for p in P[i][::2] + [P[i][-1]]], 0.035, 4, caps=True)
    a, c = P[0], P[-1]
    s.add(m, [(p[0], -p[1], p[2]) for p in a] + [(p[0], p[1], p[2]) for p in a], [(i + k + 1, i, i + 1, i + k + 2) for i in range(k)])               # the transom
    s.box("Old timber", -L / 2 + 0.35, L / 2 - 1.3, -0.09, 0.09, 0.0, 0.42, "")
    strut(s, "Old timber", (L / 2 - 1.5, 0, 0.12), (c[0][0] - 0.05, 0, c[0][2] + 0.05), 0.17, 0.30, True)
    strut(s, "Old timber", (c[0][0] - 0.02, 0, c[0][2]), (c[-1][0] + 0.10, 0, c[-1][2] + 0.22), 0.17, 0.22, True)
    if not ribs:
        s.add("Old timber", [(p[-1][0], q * p[-1][1], p[-1][2] - 0.10) for p in P for q in (-1, 1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)])  # deck
    return P


HX, HY = -192.6, 62.3
with s.turn(HX, HY, G + 0.62, 97):                                                                   # the hull on props, bow to the north, a little out of true
    P = hull()
    s.box("Hull plate", -2.9, 0.6, -0.95, 0.95, 2.3, 3.62, "b")                                      # a wheelhouse stripped for paint
    s.box("Slate", -3.05, 0.8, -1.08, 1.08, 3.62, 3.70, "")
    for x in (-2.3, -1.2, -0.1):
        for q, yaw in ((-1, 0), (1, 180)):
            with s.turn(x, q * 0.95, 2.85, yaw):
                s.ring("Zinc", [(-0.34, -0.02), (0.34, -0.02), (0.34, 0.52), (-0.34, 0.52)], [(-0.29, 0.03), (0.29, 0.03), (0.29, 0.47), (-0.29, 0.47)], -0.02, 0.02)
                s.flat("Window glass", [(-0.29, 0.03), (0.29, 0.03), (0.29, 0.47), (-0.29, 0.47)], -0.004)
    s.tube("Old timber", [(1.9, 0, 2.2), (1.9, 0, 6.2)], 0.075, 7, caps=True)
    for q in (-1, 1):
        s.tube("Ironwork", [(1.9, 0, 6.0), (0.4, q * 1.5, 2.55)], 0.010, 3)
    s.tube("Ironwork", [(1.9, 0, 6.0), (6.42, 0, 3.10)], 0.010, 3)
    for i in (3, 8, 13, 18):                                                                         # keel blocks and shores
        x = -5.8 + 11.6 * i / 22
        for z in (0, 1, 2):
            s.box("Old timber", x - 0.16 + z * 0.02, x + 0.16 - z * 0.02, -0.42 + z * 0.06, 0.42 - z * 0.06, -0.62 + z * 0.205, -0.62 + z * 0.205 + 0.2, "")
        for q in (-1, 1):
            p = P[i][6]
            strut(s, "Old timber", (p[0], q * (p[1] + 0.95), -0.62), (p[0], q * (p[1] + 0.02), p[2]), 0.13, 0.13, True)
            s.box("Old timber", p[0] - 0.2, p[0] + 0.2, q * (p[1] + 0.95) - 0.16, q * (p[1] + 0.95) + 0.16, -0.62, -0.56, "b")
            strut(s, "Old timber", (p[0] - 0.02, q * (p[1] + 0.06) , p[2] - 0.05), (p[0] + 0.02, q * (p[1] + 0.06), p[2] + 0.10), 0.3, 0.1, True)
    with s.turn(0.9, -2.25, -0.62, 0):                                                               # a ladder to its deck
        for x in (-0.2, 0.2):
            strut(s, "Old timber", (x, 0, 0), (x, 0.78, 3.6), 0.07, 0.035)
        for i in range(11):
            t = (i + 0.6) / 12
            s.tube("Old timber", [(-0.2, 0.78 * t, 3.6 * t), (0.2, 0.78 * t, 3.6 * t)], 0.016, 4)
with s.turn(-191.5, 84.0, G + 0.30, 180):
    hull(8.6, 2.7, 1.7, "Old timber", 0.55, True)
with s.turn(-196.6, 57.0, G):                                                                        # a sheerlegs over the water's edge
    for x, y in ((-1.3, -0.9), (-1.3, 0.9), (1.7, 0.0)):
        s.tube("Old timber", [(x, y, 0), (-0.9, 0.0, 6.4)], 0.09, 7, caps=True)
    s.tube("Ironwork", [(-0.9, 0, 6.35), (-0.9, 0, 3.0)], 0.012, 4)
    s.lathe("Rust iron", -0.9, 0, [(0, 5.7), (0.11, 5.78), (0.12, 5.95), (0, 6.05)], 8)
    s.tube("Rust iron", [(-0.9, 0, 3.0), (-0.79, 0, 2.88), (-0.83, 0, 2.74), (-0.96, 0, 2.78)], 0.022, 5)
with s.turn(-186.4, 55.5, G, 90):                                                                    # timber in stick, sheeted boats, drums
    for i in range(6):
        for j in range(5):
            s.box("Old timber", -2.6 + rng.uniform(-0.2, 0.1), 2.6 + rng.uniform(-0.1, 0.2), j * 0.24, j * 0.24 + 0.21, 0.12 + i * 0.10, 0.12 + i * 0.10 + 0.07, "")
        for x in (-1.9, 0, 1.9):
            s.box("Old timber", x - 0.03, x + 0.03, 0, 1.2, 0.09 + i * 0.10, 0.12 + i * 0.10, "tb")
for x, y, m in ((-187.0, 72.0, "Hull plate"), (-187.6, 72.4, "Rust iron"), (-198.4, 74.6, "Verdigris"), (-198.6, 50.2, "Rust iron")):
    Q.barrel(s, x, y, G, m=m)
Q.sheeted(s, -188.2, 49.2, G, 3.4, 1.5, 0.95, 5, 5)
with s.turn(-187.4, 75.6, G, -28):
    Q.flood(s, 7.6, 760, kelvin(2900))
with s.turn(-198.6, 47.4, G, 135):
    Q.flood(s, 7.0, 420, kelvin(2900), (-10, 24))
s.flush("Westbank")

# ---------------------------------------------------------------- what people leave out
with at(-196.4, 72.6, G, 0): S.pallets(3, 8)
with at(-198.0, 14.0, G, 0): S.shrub(1.5, 3)
with at(-197.6, 27.0, G, 0): S.tree("bare", 6.2, 8)
with at(-197.8, 109.0, G, 0): S.tree("lime", 7.0, 5)
with at(-198.2, 121.0, G, 0): S.shrub(1.3, 6)
S.grass_tufts([(W - 0.12, 9.6, G), (W - 0.12, 42.0, G)], 0.7, 4)
S.grass_tufts([(W - 0.12, 93.4, G), (W - 0.12, 131.0, G)], 0.7, 5)
with at(-199.0, 40.0, G, -90): S.sacks(2, 4)
with at(-199.95, 63.5, G, -90): S.bench(1.7, True, None, 5)
with at(-199.95, 113.0, G, -90): S.bench(1.7, True, None, 9)
with at(-182.45, 13.6, G, -90): S.hydrant("red")
with at(-182.5, 62.0, G, -90): S.bin_cast("green")
with at(-184.7, 44.6, G, 90): S.sacks(4, 3)
with at(-182.5, 104.0, G, -90): S.mailbox("red")
with at(-184.55, 73.2, G, 90): S.pallets(4, 2)
Q.far(thing("coupe", -180.95, 27.0, 0, 1.5, (0.055, 0.060, 0.030)))
Q.far(thing("estate", -180.92, 108.5, 0, -1.0, (0.055, 0.060, 0.030)))
for k, x, y in (("crate", -190.2, -0.9), ("barrel", -186.3, -0.75), ("barrel", -192.6, -0.7), ("crate", -199.6, 46.0), ("chair", -199.8, 103.0), ("bag", -184.8, 96.0), ("crate", -189.0, 71.8), ("cone", -184.6, 62.4)):
    loose(k, x, y)

# ---------------------------------------------------------------- pictures
shot("bridge", (-196.5, -11.0, 1.3), (-222, -14.5, 1.2), 22)
shot("bridge2", (-226, -25.6, 1.76), (-200, -23.6, 1.0), 24)
shot("under", (-200.9, 4.0, 1.76), (-214, -5, -0.6), 22)
shot("corner", (-196, -20.5, 1.3), (-189, 2, 4.5), 22)
shot("path", (-200.7, 8.0, 1.76), (-201.2, 60, 2.2), 24)
shot("path2", (-200.7, 88.0, 1.76), (-201.6, 125, 1.6), 24)
shot("path3", (-200.8, 118.0, 1.76), (-201.4, 80, 1.6), 24)
shot("yard", (-200.4, 74.5, 1.76), (-191, 60, 2.4), 20)
shot("gate", (-176.5, 70.5, 1.5), (-192, 63.5, 2.6), 24)
shot("ferry", (-176.5, 48, 1.3), (-185, 14, 5), 24)
shot("ferry2", (-176.5, 90, 1.3), (-185.5, 122, 5), 24)
shot("across", (-223.0, 88.0, 1.76), (-199, 64, 2.6), 22)
shot("across2", (-223.0, 132.0, 1.76), (-200, 104, 2.0), 24)
shot("park", (-200.9, 131.0, 1.76), (-213, 142, -0.6), 22)
shot("park2", (-196, 147, 1.3), (-222, 153, 1.4), 22)
shot("boat", (-201.2, 101.0, 1.7), (-203.6, 110, -0.8), 28)
shot("belly", (-203.2, 6.0, 0.9), (-212, -14, -0.9), 24)
shot("shed", (-193.5, 70.2, 1.76), (-191.5, 84, 2.0), 22)
shot("toll", (-196, 152, 1.3), (-193, 138, 4.0), 22)
shot("above", (-246, 10, 44), (-196, 66, 0), 28)
shot("above2", (-160, 158, 46), (-200, 92, 0), 28)
Q.thin({"Facade Paint cream": 170, "Facade Ironwork": 150, "Facade Stucco red": 200, "Westbank Ironwork": 170, "Street tree": 200, "Street shrub": 120, "Street bench": 120, "Street hydrant": 90, "Street mailbox": 120, "Street bin": 100, "Street pallets": 120})
Q.thrift({"Neon dead": "Paint dark", "Neon white": "Lantern mantle", "Neon amber": "Lantern mantle", "Shop brass": "Zinc", "Shop steel": "Zinc", "Shop tile": "Dressed stone", "Shop paint black": "Paint dark", "Shop paint green": "Verdigris",
          "Brick red": "Brick soot", "Street rubber": "Paint dark", "Tyre": "Paint dark", "Drain iron": "Ironwork", "Works light": "Curtain lit", "Street cold tube": "Lantern mantle", "Street bark": "Old timber", "Street bark dark": "Old timber", "Street earth": "Old timber"})
Q.look()
Q.tally()
import _lamps; _lamps.night()
finish()
