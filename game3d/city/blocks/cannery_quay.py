"""Cannery Quay: a hundred and sixteen metres of dock wall on the open sea, a luffing crane on a portal, the coaster Grudging Tern lying alongside, and
what she has or has not been loaded with. Bow to the east. The west end, x -352..-338, belongs to the block west of the city.
  AROUND=1 SAVE=0 SHOT=a,b RES=1600 SAMPLES=48 Blender -b --factory-startup -P city/blocks/cannery_quay.py      DAY=1: plain light"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa: E402,F401,F403
import facade as F  # noqa: E402
import street as S  # noqa: E402
import _canal_parts as Q  # noqa: E402
from _canal_parts import strut, word, rivets, lattice, grid  # noqa: E402

b = block("cannery_quay")
Q.words("cannery_quay")
s = F.Soup("cannery_quay")
rng = s.rng
X0, X1, FACE = -338.0, -222.0, -27.75
CRANE = (-274.5, -25.85)
SHIP = (-291.8, -32.55)

# ================================================================ the wall
with s.turn(X0, FACE):
    Q.quay_wall(s, X1 - X0, low=-3.4, fender=5.2, ladders=(9.0, 72.0, 98.0))
    for x in (30.0, 39.0, 48.0, 58.5):
        Q.tyre(s, x, -0.05, -0.62, 0.42)
with s.turn(X1, FACE, 0, 90):
    Q.quay_wall(s, 1.42, low=-3.4, fender=0)
for y in (-24.42, -27.28):                         # the crane's rails, let into the stone
    for q in (-0.045, 0.045):
        s.box("Rust iron", -300, -240, y + q - 0.022, y + q + 0.022, G - 0.02, G + 0.012, "b")
    for x in (-300.1, -239.9):
        s.box("Rust iron", x - 0.18, x + 0.18, y - 0.2, y + 0.2, G, G + 0.42, "b")
for x in (-331.0, -322.5, -314.0, -301.5, -287.0, -267.5, -259.5, -245.0, -227.5):
    Q.bollard(s, x, -27.28, G, 0.21, 0.62)


# ================================================================ the crane
def crane():
    m = "Crane paint"
    x, y = CRANE
    with s.turn(x, y):
        a, w = 2.35, 1.43
        for q in (-1, 1):                          # legs, bogies, sills
            for e in (-1, 1):
                strut(s, m, (e * a, q * w, G + 0.62), (e * 1.75, q * 1.25, 5.0), 0.40, 0.34, up=(0, 1, 0))
                strut(s, m, (e * (a - 0.10), q * w, 3.1), (e * 0.75, q * 1.25, 4.95), 0.16, 0.20)
                s.box("Hull black", e * a - 0.55, e * a + 0.55, q * w - 0.17, q * w + 0.17, G + 0.18, G + 0.66, "")
                for c in (-0.33, 0.33):
                    s.tube("Rust iron", [(e * a + c, q * w - 0.10, G + 0.21), (e * a + c, q * w + 0.10, G + 0.21)], 0.20, 12, caps=True)
                p0, p1 = np.array((e * a, q * w, G + 0.62)), np.array((e * 1.75, q * 1.25, 5.0))
                for d in (-0.15, 0.15):                                       # rivets down both edges of each face
                    for o in (-1, 1):
                        rivets(s, m, p0 + (d, o * 0.172, 0), p1 + (d, o * 0.172, 0), 0.17, (0, o, 0), 0.022, 25)
                for t in (0.03, 0.5):
                    c = p0 + (p1 - p0) * t
                    s.box(m, c[0] - 0.23, c[0] + 0.23, c[1] - 0.19, c[1] + 0.19, c[2], c[2] + 0.24, "")
            strut(s, m, (-a, q * w, 1.35), (a, q * w, 1.35), 0.18, 0.26) if q < 0 else None
            Q.ibeam(s, m, (-2.2, q * 1.25, 5.0), (2.2, q * 1.25, 5.0), 0.34, 0.56, 0.05)
        for e in (-1, 1):
            Q.ibeam(s, m, (e * 1.85, -1.3, 5.0), (e * 1.85, 1.3, 5.0), 0.34, 0.56, 0.05)
        s.box("Hull black", -2.35, 2.35, -1.65, 1.65, 5.28, 5.34, "")
        for p, q in (((-2.3, -1.6), (2.3, -1.6)), ((2.3, -1.6), (2.3, 1.6)), ((2.3, 1.6), (-2.3, 1.6)), ((-2.3, 1.6), (-2.3, -1.6))):
            for z in (5.86, 6.38):
                with s.near(200):
                    s.tube("Ironwork", [(*p, z), (*q, z)], 0.02, 5)
            with s.near(120):
                for t in (0, 0.33, 0.67):
                    c = np.array(p) + (np.array(q) - np.array(p)) * t
                    s.tube("Ironwork", [(*c, 5.34), (*c, 6.38)], 0.018, 4)
        with s.turn(-a - 0.05, -0.85, 0, -90):     # up beside the sea leg, clear of the walk
            Q.ladder(s, 0, G + 0.9, 5.3, 0.36, 0.42, 0.10, "Ironwork", False, 90, 1.0)
        with s.turn(a - 0.1, w + 0.22, 0, 180):  # for whoever walks this way
            word(s, "jib", 0, 1.75, w=0.92, y=-0.03)
            s.box("Paint dark", -0.48, 0.48, -0.024, 0.04, 1.73, 2.25, "")
        s.lathe(m, 0, 0, [(1.32, 5.34), (1.32, 5.46), (1.18, 5.50), (1.18, 5.72), (1.36, 5.76), (1.36, 5.88), (0, 5.88)], 24)
    dx, dy = SHIP[0] + 6.0 - x, SHIP[1] - y
    yaw = math.degrees(math.atan2(dy, dx))
    reach = math.hypot(dx, dy)
    with s.turn(x, y, 5.88, yaw):                  # everything that turns with it
        s.box("Hull black", -3.1, 2.1, -1.42, 1.42, 0, 0.16, "")
        with s.near(60):
            for q in (-1, 1):
                rivets(s, "Hull black", (-3.0, q * 1.42, 0.08), (2.0, q * 1.42, 0.08), 0.2, (0, q, 0), 0.02, 40)
        # the engine house: plated, with a round roof
        H = 2.35
        prof = [(-1.3, 0.16), (-1.3, H), (-0.85, H + 0.26), (0, H + 0.36), (0.85, H + 0.26), (1.3, H), (1.3, 0.16)]
        s.prism(m, [(p, z) for p, z in prof][::-1], -2.95, 0.55, "x", ends=2)
        s.prism("Slate", [(-1.38, H - 0.02), (-0.88, H + 0.27), (0, H + 0.38), (0.88, H + 0.27), (1.38, H - 0.02), (1.36, H + 0.04), (0.88, H + 0.33), (0, H + 0.44), (-0.88, H + 0.33), (-1.36, H + 0.04)][::-1], -3.03, 0.62, "x", ends=2)
        for q, k in ((-1, 0), (1, 180)):
            with s.turn(-1.2, q * 1.3, 0.16, k):
                for c in (-1.72, -0.58, 0.58, 1.72):
                    s.box(m, c - 0.05, c + 0.05, -0.035, 0, 0, H - 0.18, "k")
                    rivets(s, m, (c, -0.035, 0.1), (c, -0.035, H - 0.3), 0.14, (0, -1, 0), 0.014, 30)
                word(s, "crane", 1.14, 0.95, h=0.72, y=-0.012)
                word(s, "swl", -1.12, 1.15, w=0.98, y=-0.012)
                for z in np.arange(0.35, 0.9, 0.09):
                    s.box("Hull black", -0.34, 0.34, -0.02, 0.0, z, z + 0.05, "k")
        s.box("Rust iron", -3.75, -2.95, -1.05, 1.05, 0.16, 1.75, "")                                 # the weight that keeps it honest
        s.lathe("Ironwork", -2.2, 0.6, [(0.10, H + 0.3), (0.10, H + 1.15), (0.17, H + 1.18), (0.0, H + 1.34)], 8)
        # the cab, out in front of the house on the right hand, glass on three sides
        cx0, cx1, cy0, cy1, z0, z1 = 0.62, 2.05, -1.62, -0.28, 0.16, 2.30
        s.box(m, cx0, cx1, cy0, cy1, z0 - 0.06, z0 + 0.72, "")
        s.box(m, cx0 - 0.08, cx1 + 0.16, cy0 - 0.12, cy1 + 0.08, z1, z1 + 0.09, "")
        for px in (cx0, cx1):
            for py in (cy0, cy1):
                s.box(m, px - 0.045, px + 0.045, py - 0.045, py + 0.045, z0 + 0.7, z1, "tb")
        s.box(m, cx0, cx0 + 0.04, cy0, cy1, z0 + 0.7, z1, "tb")
        for (p, q) in (((cx0, cy0), (cx1, cy0)), ((cx1, cy0), (cx1, cy1)), ((cx1, cy1), (cx0, cy1))):
            s.quad("Curtain lit", (*p, z0 + 0.74), (*q, z0 + 0.74), (*q, z1 - 0.02), (*p, z1 - 0.02))
            for t in (0.0, 0.5, 1.0):
                c = np.array(p) + (np.array(q) - np.array(p)) * t
                s.box(m, c[0] - 0.03, c[0] + 0.03, c[1] - 0.03, c[1] + 0.03, z0 + 0.7, z1, "tb")
            strut(s, m, (*p, z0 + 0.72), (*q, z0 + 0.72), 0.09, 0.06); strut(s, m, (*p, z1 - 0.03), (*q, z1 - 0.03), 0.09, 0.06)
        n = np.array((cx1 + 0.025, 0, 0))
        s.quad("Paint dark", (n[0], -1.15, z0 + 0.75), (n[0], -0.75, z0 + 0.75), (n[0], -0.78, z0 + 1.22), (n[0], -1.12, z0 + 1.22))          # his chair and his levers against the lamp
        for q in (-1.35, -0.55):
            strut(s, "Paint dark", (cx1 + 0.02, q, z0 + 0.74), (cx1 + 0.02, q + 0.06, z0 + 1.12), 0.03, 0.03)
        Q.lamp(s, (cx1 + 0.35, -0.95, 1.4), kelvin(2600), 40, 0.2, "point", name="Crane cab")
        # A-frame
        top = np.array((-0.55, 0, 6.7))
        for q in (-1, 1):
            strut(s, m, (0.45, q * 1.05, 0.16), top + (0, q * 0.45, 0), 0.20, 0.20)
            strut(s, m, (-2.8, q * 1.05, 0.16), top + (0, q * 0.45, 0), 0.16, 0.16)
            s.tube("Rust iron", [top + (0, q * 0.45, 0.1), top + (0, q * 0.28, 0.1)], 0.30, 12, caps=True)
        s.tube(m, [top + (0, -0.55, 0), top + (0, 0.55, 0)], 0.10, 8, caps=True)
        for t in (0.35, 0.7):
            p, q = np.array((0.45, 1.05, 0.16)), top + (0, 0.45, 0)
            c = p + (q - p) * t
            strut(s, m, c, c * (1, -1, 1), 0.10, 0.10)
        # the jib
        foot, head = np.array((1.75, 0.45, 0.55)), np.array((reach, 0.0, 10.0))
        foot[1] = 0.35
        lattice(s, m, foot, head, 1.05, 0.95, 13, 0.11, 0.06, 0.42, 0.40)
        s.tube("Rust iron", [head + (0.12, -0.16, 0.12), head + (0.12, 0.16, 0.12)], 0.34, 14, caps=True)
        s.tube("Rust iron", [foot + (0, -0.75, -0.1), foot + (0, 0.75, -0.1)], 0.09, 8, caps=True)
        for q in (-1, 1):
            s.box(m, 1.55, 1.95, foot[1] + q * 0.68 - 0.05, foot[1] + q * 0.68 + 0.05, 0.16, 0.72, "b")
            s.tube("Ironwork", [top + (0, q * 0.36, 0.38), head + (0, q * 0.12, 0.44)], 0.016, 4)
            s.tube("Ironwork", [top + (0, q * 0.22, 0.38), head + (-1.4, q * 0.14, -0.9 + 0.5)], 0.014, 4)
            s.tube("Ironwork", [top + (0, q * 0.36, 0.30), (-1.8, q * 0.5, H + 0.36)], 0.016, 4)
        drop = -5.88 + 4.6
        for q in (-0.05, 0.05):
            s.tube("Ironwork", [head + (0.46, q, 0.1), (head[0] + 0.46, q, drop + 0.9)], 0.012, 4)
        hx = head[0] + 0.46
        s.box("Rust iron", hx - 0.17, hx + 0.17, -0.10, 0.10, drop + 0.45, drop + 0.95, ""); s.tube("Rust iron", [(hx, -0.14, drop + 0.72), (hx, 0.14, drop + 0.72)], 0.19, 10, caps=True)
        s.tube("Rust iron", [(hx, 0, drop + 0.45), (hx, 0, drop + 0.25), (hx + 0.13, 0, drop + 0.12), (hx + 0.10, 0, drop - 0.03), (hx - 0.05, 0, drop - 0.05), (hx - 0.11, 0, drop + 0.06)], 0.035, 6)
        for px, py in ((-0.62, -0.42), (0.62, -0.42), (0.62, 0.42), (-0.62, 0.42)):                    # a case left hanging when the whistle went
            s.tube("Rope", [(hx, 0, drop - 0.02), (hx + px, py, drop - 1.05), (hx + px, py, drop - 1.98)], 0.018, 4)
        Q.case(s, hx, 0, drop - 1.98, 1.25, 0.84, 0.92)
        # floods on the jib
        for t, q in ((0.52, -1), (0.52, 1)):
            c = foot + (head - foot) * t + np.array((0, q * 0.55, -0.55))
            s.lathe("Zinc", c[0], c[1], [(0.26, c[2] - 0.22), (0.16, c[2] - 0.05), (0.08, c[2] + 0.08), (0, c[2] + 0.1)], 10)
            s.lathe("Street sodium", c[0], c[1], [(0.0, c[2] - 0.20), (0.22, c[2] - 0.20)], 10)
            Q.lamp(s, (c[0], c[1], c[2] - 0.34), SODIUM, 900, 0.14, "spot", (c[0] + 2.5, c[1] + q * 1.0, -6), 118, name="Crane flood")
        s.lathe("Signal red", head[0], 0, [(0, head[2] + 0.42), (0.07, head[2] + 0.45), (0.07, head[2] + 0.58), (0, head[2] + 0.62)], 8)


crane()


# ================================================================ the Grudging Tern
def ship():
    HB = [(-20.0, 1.9), (-19.4, 2.75), (-18.0, 3.35), (-15.5, 3.70), (-11.0, 3.80), (0.0, 3.80), (9.5, 3.80), (12.0, 3.66), (14.0, 3.24), (16.0, 2.48), (17.6, 1.62), (18.9, 0.78), (19.7, 0.22), (20.0, 0.04)]
    X = [-20.0, -19.4, -18.0, -15.5, -13.0, -9.0, -6.6, -5.2, -1.0, 3.5, 8.0, 11.0, 12.5, 14.0, 15.4, 16.6, 17.6, 18.4, 19.1, 19.7, 20.0]
    hx, hb_ = zip(*HB)

    def half(x, z):
        k = 1 - 0.55 * max(0, (x - 11) / 9) ** 1.5 * max(0, (3.6 - z) / 4.0) - 0.42 * max(0, (-15 - x) / 5) ** 1.2 * max(0, (2.4 - z) / 2.9)
        return max(0.03, float(np.interp(x, hx, hb_)) * k)
    rake = lambda x, z: x + 1.15 * max(0, (x - 13) / 7) ** 2 * (z - 1.0) / 3.0                          # the stem leans out over the water
    sheer = lambda x: 0.55 * max(0, (x - 6) / 14) ** 2 + 0.30 * max(0, (-10 - x) / 10) ** 2
    pt = lambda x, z, q, o=0.0: (rake(x, z), q * (half(x, z) + o), z)
    for q in (-1, 1):
        def strake(m, xs, z0, z1, o=0.0, lift=1.0):
            grid(s, m, [[pt(x, z0 + sheer(x) * lift * (z0 > 0.6), q, o + 0.012), pt(x, (z0 + z1) / 2 + sheer(x) * lift * (z0 > 0.6 or z1 > 1.2) * (1 if z0 > 0.6 else 0.5), q, o + 0.006), pt(x, z1 + sheer(x) * lift * (z1 > 0.6), q, o)] for x in xs], q > 0)
        strake("Hull plate", X, -0.6, 0.42)
        strake("Hull black", X, 0.42, 1.25, 0.008)
        strake("Hull black", X, 1.25, 2.05)
        grid(s, "Hull black", [[pt(x, 2.0 + sheer(x) + z, q, o) for z, o in ((0, 0.0), (0.02, 0.09), (0.13, 0.09), (0.15, 0.0))] for x in X], q > 0)            # rubbing strake
        gap = (-6.6, -5.2) if q > 0 else (99, 99)
        for seg in ([x for x in X if x <= gap[0]], [x for x in X if x >= gap[1]]) if q > 0 else (X,):    # bulwark, open where the gangway lands
            strake("Hull black", seg, 2.12, 3.0)
            grid(s, "Hull black", [[pt(x, z + sheer(x), q, -0.06) for z in (2.05, 3.0)] for x in seg], q < 0)
            s.tube("Old timber", [pt(x, 3.03 + sheer(x), q, -0.02) for x in seg], 0.07, 5, caps=True)
        F_ = [x for x in X if x >= 12.5]                                                              # raised fore and aft
        A_ = [x for x in X if x <= -9.0]
        strake("Hull black", F_, 3.0, 4.25)
        strake("Paint cream", A_, 3.0, 3.75)
        for xs, z in ((F_, 4.25), (A_, 3.75)):
            grid(s, "Hull black", [[pt(x, z + sheer(x) + e, q, o) for e, o in ((-0.03, 0.0), (-0.02, 0.06), (0.06, 0.06), (0.07, -0.2))] for x in xs], q > 0)
        for i in range(12):                                                                            # stanchions inside the bulwark
            x = -8.4 + i * 1.85
            if not (q > 0 and -7 < x < -5):
                with s.near(90):
                    s.prism("Hull black", [(q * 3.72, 2.05), (q * 3.72, 2.95), (q * 3.62, 2.95), (q * 3.2, 2.05)][:: q], x - 0.02, x + 0.02, "x", ends=2)
        for z in (1.25, 0.46):
            pts = [x for x in np.arange(-15, 12.0, 6.7)]
            for a, c in zip(pts, pts[1:]):
                rivets(s, "Hull black", pt(a, z + 0.05, q, 0.012), pt(c, z + 0.05, q, 0.012), 0.16, (0, q, 0), 0.018, 24 if q > 0 else 5)
        # portholes along the crew's side, aft and forward
        for x, z, on in ((-17.0, 2.62, 1), (-15.2, 2.60, 0), (-13.4, 2.6, 1), (-11.6, 2.6, 0), (13.15, 3.5, 1)):
            z += sheer(x)
            c = np.array(pt(x, z, q, 0.02)); d = np.array(pt(x + 0.3, z, q, 0.02)) - np.array(pt(x - 0.3, z, q, 0.02)); d /= np.linalg.norm(d)
            n = np.cross(d, (0, 0, 1)) * (1 if q < 0 else -1)
            ring = lambda r, o: [c + n * o + d * r * math.cos(t) + np.array((0, 0, 1)) * r * math.sin(t) for t in np.linspace(0, 2 * math.pi, 13)]
            grid(s, "Zinc", [ring(0.21, 0.0), ring(0.20, 0.035), ring(0.15, 0.035), ring(0.145, 0.0)], q > 0)
            v = ring(0.15, 0.004)[:-1] + [c + n * 0.004]
            s.add("Curtain lit" if on else "Window glass", v, [((i, (i + 1) % 12, 12, -1) if q < 0 else ((i + 1) % 12, i, 12, -1)) for i in range(12)])
        # name and draught marks follow the plates
        def cloth(key, xm, w, z, y=0.022):
            u0, v0, u1, v1 = Q._rect(key)
            a_, b_, c_, d_ = Q._sheet["cells"][key]
            h = w * (d_ - b_) / (c_ - a_)
            k = 8
            v, f, uv = [], [], []
            for i in range(k + 1):
                x = xm + (i / k - 0.5) * w * (-1 if q > 0 else 1)
                for e in (0, h):
                    v.append(pt(x, z + e + sheer(x), q, y))
            for i in range(k):
                f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
                p0, p1 = u0 + (u1 - u0) * i / k, u0 + (u1 - u0) * (i + 1) / k
                uv.append([(p0, v0), (p1, v0), (p1, v1), (p0, v1)])
            s.add(Q._sheet["mat"], v, f, uv=uv)
        cloth("ship", 15.7, 2.9, 3.40)
        cloth("draught", 18.6, 0.22, 0.55)
    top = lambda x, z: z + sheer(x)
    fl = lambda xs, z, m, inn=0.05: s.add(m, [(rake(x, z), q * (half(x, z) - inn), top(x, z)) for x in xs for q in (-1, 1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(xs) - 1)])
    fl(X, 2.05, "Old timber"); fl([x for x in X if x >= 12.5], 4.29, "Old timber"); fl([x for x in X if x <= -9.0], 3.79, "Old timber")
    s.box("Hull black", -20.02, -19.95, -1.9, 1.9, -0.5, 4.0, "k")
    s.quad("Hull black", (12.5, 3.62, 2.0), (12.5, -3.62, 2.0), (12.5, -3.62, 4.42), (12.5, 3.62, 4.42)); s.quad("Paint cream", (-9.0, -3.78, 2.0), (-9.0, 3.78, 2.0), (-9.0, 3.78, 3.80), (-9.0, -3.78, 3.80))
    for y in (-1.6, 1.6):                                                                              # doors at the breaks of the decks
        with s.turn(-9.0, y, 2.05, 90):
            s.box("Old timber", -0.36, 0.36, -0.04, 0, 0.12, 1.62, "k")
        with s.turn(12.5, y, 2.05, -90):
            s.box("Old timber", -0.36, 0.36, -0.04, 0, 0.12, 1.8, "k")
    # hatches: the forward one sheeted down, the after one with its boards off
    for x0, x1, shut in ((3.4, 11.2, True), (-7.6, 0.2, False)):
        s.box("Hull black", x0, x1, -2.25, 2.25, 2.05, 2.95, "tb"); s.box("Hull black", x0 - 0.06, x1 + 0.06, -2.31, 2.31, 2.80, 2.95, "tb")
        with s.near(90):
            for x in np.arange(x0 + 0.6, x1 - 0.3, 1.1):
                for q in (-1, 1):
                    s.box("Hull black", x - 0.02, x + 0.02, min(q * 2.25, q * 2.42), max(q * 2.25, q * 2.42), 2.1, 2.8, "")
        if shut:
            P = [[(x, y, 2.98 + 0.10 * (1 - (y / 2.3) ** 2) + 0.03 * math.sin(x * 3.1 + y)) for y in np.linspace(-2.36, 2.36, 9)] for x in np.linspace(x0 - 0.10, x1 + 0.10, 14)]
            for r_ in P:
                r_.insert(0, (r_[0][0], -2.40, 2.50)); r_.append((r_[-1][0], 2.40, 2.50))
            grid(s, "Street sheeting", P, True)
            for x in (x0 + 1.9, (x0 + x1) / 2, x1 - 1.9):
                strut(s, "Old timber", (x, -2.42, 3.02), (x, 2.42, 3.02), 0.10, 0.05, True)
        else:
            s.quad("Paint dark", (x0, -2.25, 2.35), (x1, -2.25, 2.35), (x1, 2.25, 2.35), (x0, 2.25, 2.35))
            for i in range(4):
                s.box("Old timber", x0 + 0.05 + i * 0.62, x0 + 0.63 + i * 0.62, -2.2, 2.2, 2.93, 3.0, "")
            for i in range(5):
                s.box("Old timber", x0 + 0.3 + (i % 2) * 0.05, x0 + 4.6, -3.45 + 0.02 * i, -2.75, 2.06 + i * 0.07, 2.12 + i * 0.07, "")
            Q.case(s, x0 + 5.0, 0.6, 2.36, 1.3, 1.0, 0.9, 8); Q.case(s, x0 + 6.4, -0.7, 2.36, 1.1, 1.1, 0.75, -4)
    # mast, derricks, winches
    mx = 1.75
    s.tube("Paint cream", [(mx, 0, 2.0), (mx, 0, 7.5), (mx, 0, 13.2)], 0.17, 10, caps=True); s.tube("Paint cream", [(mx, 0, 13.0), (mx, 0, 15.6)], 0.07, 6, caps=True)
    strut(s, "Paint cream", (mx, -1.5, 10.6), (mx, 1.5, 10.6), 0.13, 0.16, True)
    for y, tip in ((-0.35, (-7.4, -1.7, 7.6)), (0.35, (10.6, 0.9, 5.3))):
        s.tube("Crane paint", [(mx + (0.2 if tip[0] > 0 else -0.2), y, 3.3), tip], 0.10, 8, caps=True)
        s.tube("Ironwork", [(mx, y, 12.4), tip], 0.014, 4); s.tube("Ironwork", [tip, (tip[0], tip[1], tip[2] - 1.6)], 0.013, 4)
        s.lathe("Rust iron", tip[0], tip[1], [(0, tip[2] - 1.95), (0.1, tip[2] - 1.85), (0.1, tip[2] - 1.65), (0, tip[2] - 1.55)], 7)
    for q in (-1, 1):
        for dx in (-1.5, 0.4, 2.0):
            s.tube("Ironwork", [(mx, q * 0.1, 12.6), (mx + dx, q * 3.68, 3.05)], 0.014, 4)
    for x in (mx - 0.75, mx + 0.8):
        s.box("Hull black", x - 0.45, x + 0.45, -0.85, 0.85, 2.05, 2.25, "b")
        s.tube("Rust iron", [(x, -0.75, 2.66), (x, 0.75, 2.66)], 0.24, 10, caps=True)
        for y in (-0.78, -0.3, 0.3, 0.78):
            s.tube("Rust iron", [(x, y - 0.04, 2.66), (x, y + 0.04, 2.66)], 0.38, 12, caps=True)
    # the house aft
    s.box("Paint cream", -17.2, -10.2, -2.65, 2.65, 3.75, 6.15, "b")
    s.box("Old timber", -17.5, -9.5, -3.0, 3.0, 6.15, 6.25, "")
    s.box("Paint cream", -13.6, -10.4, -2.0, 2.0, 6.25, 8.55, "b"); s.box("Hull black", -13.9, -9.95, -2.25, 2.25, 8.55, 8.66, "")
    for q, k in ((-1, 0), (1, 180)):
        for x, on in ((-16.2, 0), (-14.8, 1), (-13.3, 0), (-11.7, 1)):
            with s.turn(x, q * 2.65, 5.1, k):
                r = [(0.17 * math.cos(t), 0.17 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]]
                s.ring("Zinc", [(a * 1.3, c * 1.3) for a, c in r], r, -0.03, 0.01); s.flat("Curtain lit" if on else "Window glass", r, -0.008)
        with s.turn(-12.0, q * 2.0, 7.1, k):
            for x in (-0.95, 0.0, 0.95):
                s.quad("Window glass", (x - 0.40, -0.012, 0), (x + 0.40, -0.012, 0), (x + 0.40, -0.012, 0.85), (x - 0.40, -0.012, 0.85)); s.ring("Old timber", [(x - 0.46, -0.06), (x + 0.46, -0.06), (x + 0.46, 0.91), (x - 0.46, 0.91)], [(x - 0.40, 0), (x + 0.40, 0), (x + 0.40, 0.85), (x - 0.40, 0.85)], -0.03, 0.0)
    with s.turn(-10.4, 0, 7.1, 90):                                                                    # the wheelhouse looks forward; somebody left the chart lamp on
        for i, y in enumerate((-1.56, -0.78, 0.0, 0.78, 1.56)):
            m = "Curtain lit" if i in (3, 4) else "Window glass"
            s.quad(m, (y - 0.33, -0.012, 0), (y + 0.33, -0.012, 0), (y + 0.33, -0.012, 0.9), (y - 0.33, -0.012, 0.9)); s.ring("Old timber", [(y - 0.38, -0.06), (y + 0.38, -0.06), (y + 0.38, 0.96), (y - 0.38, 0.96)], [(y - 0.33, 0), (y + 0.33, 0), (y + 0.33, 0.9), (y - 0.33, 0.9)], -0.03, 0.0)
        Q.lamp(s, (1.1, -0.5, 0.5), kelvin(2500), 14, 0.2, "point", name="Chart lamp")
    Q.drum(s, "Hull black", -15.6, 0, [(0.78, 6.25), (0.78, 7.4)], 18); Q.drum(s, "Paint cream", -15.6, 0, [(0.785, 7.4), (0.785, 8.3)], 18); Q.drum(s, "Hull black", -15.6, 0, [(0.78, 8.3), (0.78, 9.6), (0.83, 9.62), (0.83, 9.72), (0.70, 9.72), (0.70, 9.2)], 18)
    s.lathe("Paint dark", -15.6, 0, [(0.0, 9.25), (0.72, 9.25)], 12)
    s.tube("Zinc", [(-14.7, 0, 6.2), (-14.7, 0, 9.5)], 0.06, 6, caps=True)
    for x, y in ((-16.8, 1.6), (-16.8, -1.6), (12.9, 1.4)):                                            # cowls
        z = 6.25 if x < 0 else 4.35
        s.tube("Paint cream", [(x, y, z), (x, y, z + 0.9), (x + 0.12, y, z + 1.15), (x + 0.34, y, z + 1.22)], 0.15, 8); s.lathe("Paint cream", x + 0.0, y, [(0.15, z + 0.8), (0.18, z + 0.85), (0.15, z + 0.9)], 8)
    for q in (-1, 1):                                                                                  # boats under covers
        with s.turn(-14.2, q * 2.55, 6.42):
            P = [[(x, y * w, z) for y, z in ((-1, 0.62), (-0.86, 0.22), (-0.4, 0.0), (0, -0.05), (0.4, 0.0), (0.86, 0.22), (1, 0.62), (0.5, 0.80), (0, 0.90), (-0.5, 0.80), (-1, 0.62))] for x, w in ((-2.2, 0.05), (-1.8, 0.38), (-1.0, 0.62), (0, 0.70), (1.0, 0.62), (1.8, 0.38), (2.2, 0.05))]
            grid(s, "Paint cream", [r[:7] for r in P], False); grid(s, "Street sheeting", [r[6:] for r in P], False)
            for x in (-1.5, 1.5):
                s.tube("Ironwork", [(x, q * 0.55, -0.15), (x, q * 0.62, 1.5), (x, q * 0.35, 1.95), (x, 0.0, 2.0)], 0.045, 6, caps=True); s.tube("Ironwork", [(x, 0, 2.0), (x, 0, 0.85)], 0.012, 4)
                s.box("Old timber", x - 0.07, x + 0.07, -0.4, 0.4, -0.17, 0.05, "b")

    def rail(P, z, h=0.95):
        with s.near(170):
            for e in (h, h * 0.62, h * 0.3):
                s.tube("Paint cream", [(x, y, z + sheer(x) + e) for x, y in P], 0.016 if e < h else 0.024, 4)
            for a, c in zip(P, P[1:]):
                n = max(1, round(math.dist(a, c) / 1.4))
                for i in range(n):
                    x, y = np.array(a) + (np.array(c) - np.array(a)) * i / n
                    s.tube("Paint cream", [(x, y, z + sheer(x)), (x, y, z + sheer(x) + h)], 0.018, 4)
            x, y = P[-1]
            s.tube("Paint cream", [(x, y, z + sheer(x)), (x, y, z + sheer(x) + h)], 0.022, 4)
    for q in (-1, 1):
        rail([(rake(x, 4.3) - 0.1 * (x > 19), q * max(0.0, half(x, 4.3) - 0.12)) for x in X if 12.5 <= x < 19.9], 4.29)
        rail([(x, q * (half(x, 3.8) - 0.12)) for x in X if x <= -9.0], 3.79)
        rail([(-17.4, q * 2.95), (-9.6, q * 2.95), (-9.6, 0)], 6.25 - 0.0)
    s.tube("Ironwork", [(19.2, 0, 4.7), (19.2, 0, 6.9)], 0.05, 6, caps=True); s.box("Rust iron", 15.6, 16.6, -0.75, 0.75, 4.5, 4.75, ""); s.tube("Rust iron", [(16.1, -0.85, 5.0), (16.1, 0.85, 5.0)], 0.30, 10, caps=True)
    for q in (-1, 1):                                                                                  # anchors, held up to the hawse
        c = np.array(pt(17.9, 2.9 + sheer(17.9), q, 0.05))
        s.tube("Rust iron", [c + (0.1, 0, 0.35), c + (-0.05, q * 0.05, -0.55)], 0.06, 6, caps=True)
        s.tube("Rust iron", [c + (-0.45, q * -0.10, -0.25), c + (-0.05, q * 0.08, -0.62), c + (0.36, q * -0.16, -0.25)], 0.07, 6, caps=True)
    with s.turn(-17.2, 0, 3.8, -90):                                                                   # the after end of the house: a door, two lights, a ladder, a locker
        s.box("Old timber", -0.38, 0.38, -0.04, 0, 0.1, 1.85, "k"); s.ring("Zinc", [(-0.46, 0.02), (0.46, 0.02), (0.46, 1.93), (-0.46, 1.93)], [(-0.38, 0.1), (0.38, 0.1), (0.38, 1.85), (-0.38, 1.85)], -0.05, 0.0)
        for x in (-1.5, 1.45):
            r = [(x + 0.17 * math.cos(t), 1.35 + 0.17 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]]
            s.ring("Zinc", [(x + (a - x) * 1.3, 1.35 + (c - 1.35) * 1.3) for a, c in r], r, -0.03, 0.01); s.flat("Curtain lit" if x > 0 else "Window glass", r, -0.008)
        Q.ladder(s, -2.2, 0.05, 2.4, 0, 0.36, 0.12, "Paint cream", False, 90, 0.9)
        s.box("Old timber", 0.8, 2.3, -0.75, -0.1, 0, 0.55, "b")
        s.tube("Paint cream", [(2.45, -0.06, 0), (2.45, -0.06, 2.4)], 0.05, 6)
        Q.shade_lamp(s, 0.75, 2.05, 0, 0.35, 40)
    s.tube("Old timber", [(-19.6, 0, 3.9), (-20.3, 0, 6.4)], 0.035, 6, caps=True)
    for y in (-1.3, 1.3):
        s.lathe("Hull black", -19.0, y, [(0.13, 3.95), (0.11, 4.3), (0.17, 4.34), (0.0, 4.42)], 10)
    # lamps aboard
    s.lathe("Lantern mantle", -9.7, 1.9, [(0, 5.72), (0.07, 5.78), (0.07, 5.90), (0, 5.96)], 8)
    Q.lamp(s, (-9.35, 1.9, 5.7), LANTERN, 150, 0.06, name="Deck lamp")
    s.lathe("Lantern mantle", mx + 0.24, 0, [(0, 9.0), (0.08, 9.06), (0.08, 9.2), (0, 9.26)], 8); s.lathe("Ironwork", mx + 0.24, 0, [(0.16, 9.24), (0.05, 9.34), (0, 9.36)], 8)
    Q.lamp(s, (mx + 0.55, 0.2, 8.9), LANTERN, 420, 0.08, name="Mast lamp")
    return pt


with s.turn(SHIP[0], SHIP[1], Q.WATER):
    ship()
# ropes and the way aboard
for a, c, sag in (((-273.6, -31.2, 3.15), (-259.5, -27.28, G + 0.40), 0.7), ((-275.9, -30.2, 2.75), (-267.5, -27.28, G + 0.40), 0.35), ((-310.5, -29.6, 2.35), (-322.5, -27.28, G + 0.40), 0.6), ((-309.1, -29.3, 2.3), (-301.5, -27.28, G + 0.42), 0.4), ((-282.3, -29.0, 1.7), (-287.0, -27.28, G + 0.42), 0.2)):
    Q.rope(s, a, c, sag, 0.032, 10)
gx = SHIP[0] - 5.9
s.box("Old timber", gx - 0.42, gx + 0.42, -29.35, -27.0, G + 0.24, G + 0.30, "")
for i in range(7):
    s.box("Old timber", gx - 0.42, gx + 0.42, -29.2 + i * 0.33, -29.15 + i * 0.33, G + 0.30, G + 0.33, "b")
for y in (-27.1, -29.1):
    s.box("Old timber", gx - 0.5, gx + 0.5, y - 0.08, y + 0.08, G if y > -28 else G + 0.16, G + 0.24, "")
for q in (-0.4, 0.4):
    for y in (-29.1, -28.1, -27.15):
        s.tube("Ironwork", [(gx + q, y, G + 0.30), (gx + q, y, G + 1.28)], 0.018, 5)
    Q.rope(s, (gx + q, -29.1, G + 1.24), (gx + q, -28.1, G + 1.24), 0.07, 0.014); Q.rope(s, (gx + q, -28.1, G + 1.24), (gx + q, -27.15, G + 1.24), 0.07, 0.014)

with s.turn(gx - 0.75, -27.05, G):                                    # a lamp by the gangway, on a pole in a drum of concrete
    Q.barrel(s, 0, 0, 0, 0.26, 0.55, "Rust iron")
    s.tube("Ironwork", [(0, 0, 0.4), (0, 0, 3.1)], 0.035, 7)
    Q.shade_lamp(s, 0, 2.95, 0.0, 0.7, 260)

# ================================================================ on the quay, along the sea side, with room to walk by
for x, w, d, h, a, k in ((-333.2, 3.6, 1.6, 1.7, 1, 4), (-317.9, 2.8, 1.5, 1.35, -2, 9), (-263.4, 3.8, 1.6, 1.75, 1, 12), (-248.4, 3.2, 1.5, 1.45, -1.5, 15)):
    Q.sheeted(s, x, -26.5, G, w, d, h, a, k)
for x, y, z, w, d, h, a in ((-306.8, -26.5, 0, 1.4, 1.1, 1.05, 3), (-305.2, -26.6, 0, 1.3, 1.0, 0.95, -5), (-306.5, -26.5, 1.05, 1.2, 0.9, 0.8, 9), (-291.4, -26.7, 0, 1.2, 1.0, 1.0, -3), (-256.6, -26.6, 0, 1.5, 1.1, 1.1, 4), (-254.8, -26.7, 0, 1.1, 1.0, 0.9, -8), (-256.4, -26.6, 1.1, 1.2, 0.9, 0.85, -4)):
    Q.case(s, x, y, G + z, w, d, h, a)
    with s.turn(x, y, G + z, a):
        word(s, "case", 0, h * 0.36, w=w * 0.56, y=-d / 2 - 0.004)
        with s.turn(0, 0, 0, 180):
            word(s, "case", 0, h * 0.36, w=w * 0.56, y=-d / 2 - 0.004)
for i, (x, y) in enumerate(((-328.6, -26.9), (-328.0, -26.5), (-328.7, -26.2), (-284.4, -26.8), (-283.7, -26.6), (-243.2, -26.9), (-242.6, -26.5), (-242.0, -26.9), (-242.5, -27.2))):
    Q.barrel(s, x, y, G, m=("Hull plate", "Rust iron", "Verdigris", "Rust iron")[i % 4])
Q.barrel(s, -252.7, -26.4, G, m="Rust iron", lie=True, yaw=24)
for x, y in ((-302.9, -26.8), (-268.9, -26.7), (-260.8, -26.8)):
    Q.coil(s, x, y)
for x, h in ((-327.6, 9.2), (-251.6, 9.2)):                                                            # sodium on tall poles; it looks both ways
    with s.turn(x, -24.15, G, 6 if x < -300 else -4):
        Q.flood(s, h, 1300, SODIUM, (-34, 30), "Street sodium")

for i, (x, y, n) in enumerate(((-294.9, -26.9, 5), (-294.2, -26.85, 3), (-248.2 + 3.4, -26.6, 0), (-309.0, -26.9, 4))):       # fish boxes, stacked and slipping
    for k in range(n):
        a, dx = rng.uniform(-5, 5), rng.uniform(-0.03, 0.03)
        with s.turn(x + dx, y + dx, G + k * 0.215, a):
            for y0 in (-0.24, 0.22):
                s.box("Old timber", -0.33, 0.33, y0, y0 + 0.02, 0.015, 0.105, ""); s.box("Old timber", -0.33, 0.33, y0, y0 + 0.02, 0.12, 0.21, "")
            for x0 in (-0.33, 0.31):
                s.box("Old timber", x0, x0 + 0.02, -0.22, 0.22, 0.015, 0.21, "")
            s.box("Old timber", -0.31, 0.31, -0.22, 0.22, 0.02, 0.035, "b")
with s.turn(-288.3, -26.2, G, 62):                                   # a sack truck, left leaning on nothing much
    for q in (-0.2, 0.2):
        s.tube("Hull plate", [(q, 0.0, 0.10), (q, -0.12, 0.62), (q, -0.30, 1.22), (q * 0.9, -0.42, 1.30)], 0.02, 5, caps=True)
        s.tube("Paint dark", [(q * 1.35 - 0.03, 0.06, 0.13), (q * 1.35 + 0.03, 0.06, 0.13)], 0.13, 12, caps=True)
        s.tube("Hull plate", [(q, 0.06, 0.13), (q, 0.30, 0.02)], 0.018, 5)
    for z, y in ((0.35, -0.05), (0.7, -0.14), (1.0, -0.23)):
        s.tube("Hull plate", [(-0.2, y, z), (0.2, y, z)], 0.014, 4)
    s.box("Rust iron", -0.24, 0.24, -0.26, 0.02, 0.02, 0.035, "")
with s.turn(-322.0 + 9.3, -26.5, G, 3):                              # a net in a heap with its corks
    P = [[(1.05 * r * math.cos(t) * (1 + 0.12 * math.sin(3 * t)), 0.72 * r * math.sin(t) * (1 + 0.10 * math.cos(4 * t)), 0.62 * (1 - r ** 2.2) + 0.05 * math.sin(5 * t + 4 * r) * r) for t in np.linspace(0, 2 * math.pi, 23)] for r in (0.0, 0.25, 0.5, 0.75, 0.92, 1.0)]
    Q.grid(s, "Verdigris", [[(x, y, max(0.0, z)) for x, y, z in R] for R in P], False)
    with s.near(50):
        for i in range(26):
            t, r = i * 0.61, 0.35 + 0.6 * ((i * 0.37) % 1)
            s.lathe("Hull plate", 1.05 * r * math.cos(t), 0.72 * r * math.sin(t), [(0, 0.60 * (1 - r ** 2.2)), (0.05, 0.60 * (1 - r ** 2.2) + 0.03), (0.05, 0.60 * (1 - r ** 2.2) + 0.07), (0, 0.60 * (1 - r ** 2.2) + 0.10)], 6)

# ---------------------------------------------------------------- the watchman's hut, warm as toast
with s.turn(-235.6, -27.45, G):
    w, d, h = 2.5, 1.75, 2.15
    with s.turn(w, d, 0, 180):                      # its face to the road
        s.wall("Old timber", 0, w, 0, h, [(0.25, 1.05, 0, 1.95, 0), (1.35, 2.2, 1.0, 1.7, 0)])
        F.door(s, 0.65, 0.8, 1.95, 0, "plank", "Verdigris", "Old timber", 0.05, 0, False, 0.05)
        s.flat("Curtain lit", [(1.33, 0.98), (2.22, 0.98), (2.22, 1.72), (1.33, 1.72)], 0.05); s.ring("Paint cream", [(1.28, 0.93), (2.27, 0.93), (2.27, 1.77), (1.28, 1.77)], [(1.35, 1.0), (2.2, 1.0), (2.2, 1.7), (1.35, 1.7)], -0.03, 0.05)
        s.box("Paint cream", 1.76, 1.79, 0.0, 0.05, 1.0, 1.7, ""); s.box("Paint cream", 1.35, 2.2, 0.0, 0.05, 1.34, 1.37, "")
        Q.lamp(s, (1.78, -0.35, 1.5), kelvin(2500), 16, 0.2, "point", name="Hut window")
        with s.turn(1.25, -0.10, 2.36):
            s.box("Paint dark", -0.95, 0.95, -0.02, 0.02, -0.02, 0.34, ""); word(s, "quay", 0, 0.0, w=1.72, y=-0.03)
    for t, L in (((w, 0, 0, 90), d), ((0, 0, 0, 0), w), ((0, d, 0, -90), d)):
        with s.turn(*t):
            s.wall("Old timber", 0, L, 0, h + 0.18)
            with s.near(50):
                for i in range(int(L / 0.2)):
                    s.box("Old timber", i * 0.2, i * 0.2 + 0.02, -0.012, 0, 0, h, "tbk")
    v = (-0.18, -0.22, h + 0.36), (w + 0.18, -0.22, h + 0.36), (w + 0.18, d + 0.25, h + 0.05), (-0.18, d + 0.25, h + 0.05)
    F._slope(s, "Slate", *v); s.quad("Old timber", *[(a, b_, c - 0.05) for a, b_, c in v][::-1])
    for p, q in zip(v, v[1:] + v[:1]):
        strut(s, "Old timber", np.array(p) - (0, 0, 0.03), np.array(q) - (0, 0, 0.03), 0.03, 0.08)
    s.tube("Ironwork", [(0.5, 0.45, h), (0.5, 0.45, h + 1.05)], 0.06, 7, caps=True); s.lathe("Ironwork", 0.5, 0.45, [(0.13, h + 1.05), (0, h + 1.18)], 8)
s.flush("Quay")

# a rail where no ship can lie: by the bridge, and round the far corner
with at(-240.6, -24.0, G, 0): S.bin_cast("green")
with at(-229.6, -26.95, G, 180): S.bench(1.8, True, None, 3)
with at(-321.4, -26.4, G, 4): S.pallets(4, 6)
with at(-246.0, -26.7, G, 0): S.pallets(3, 11)
for k, x, y in (("crate", -289.6, -26.8), ("barrel", -282.6, -26.7), ("cone", -278.0, -24.2), ("cone", -271.0, -24.2), ("chair", -232.5, -26.4), ("crate", -253.2, -25.7)):
    loose(k, x, y)

# ---------------------------------------------------------------- pictures
shot("road", (-252, -17.5, 1.3), (-292, -30, 4.5), 24)
shot("road2", (-330, -18.0, 1.3), (-296, -30, 4.0), 24)
shot("walk", (-259.5, -24.6, 1.76), (-292, -28.5, 3.4), 24)
shot("under", (-268.6, -24.8, 1.76), (-284, -28.6, 5.2), 20)
shot("walk2", (-322.5, -24.8, 1.76), (-300, -29.5, 3.0), 22)
shot("name", (-264.6, -25.0, 1.76), (-275, -30, 1.6), 30)
shot("hut", (-229.5, -22.0, 1.5), (-240, -27, 1.9), 24)
shot("wall", (-226.5, -26.6, 1.76), (-262, -29, 0.2), 24)
shot("gangway", (-303.6, -25.0, 1.76), (-296.0, -30, 0.9), 24)
shot("sea", (-262, -52, 1.4), (-298, -31, 4), 28)
shot("above", (-256, -62, 34), (-292, -27, 2), 28)
shot("above2", (-345, -4, 32), (-298, -29, 1), 26)
Q.thrift(keep=("Crane paint", "Rope"))
Q.look()
Q.tally()
import _lamps; _lamps.night()
finish()
