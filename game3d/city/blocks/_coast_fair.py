"""The rides and the hall for the closed funfair on the front (block seaview). Every one is built where it stands: call them inside at().
Painted steel and boards, as such things are made: they come apart in the winter and go on a lorry."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _coast_kit import *  # noqa

BAG = shops.Bag
C_, S_ = math.cos, math.sin


def ringpts(r, z, n, a0=0.0):
    return [(r * C_(a0 + math.tau * i / n), r * S_(a0 + math.tau * i / n), z) for i in range(n)]


# ---------------------------------------------------------------- the big wheel
def wheel(R=9.4, hub=12.0, n=14, lit=(), seed=3):
    """A wheel in the x, z plane, 2 m deep, on two A-frames: twenty metres to the top car. It has been chained for the winter."""
    r = random.Random(seed)
    b, fine = BAG(r), BAG(r)
    T = 0.62                                                    # half its thickness
    off = 0.11                                                  # it stopped where it stopped
    ang = [off + math.tau * i / n for i in range(n)]
    P = lambda a, q, y: (q * C_(a), y, hub + q * S_(a))
    for y in (-T, T):
        for q, w in ((R, 0.065), (R - 1.15, 0.045)):
            b.tube([P(math.tau * i / 42, q, y) for i in range(42)], w, "chip:cream" if q == R else "chip:red", 5, closed=True)
        for i, a in enumerate(ang):
            b.rod(P(a, 0.4, y), P(a, R, y), 0.05, "chip:cream", 4)
            m = a + math.pi / n
            fine.rod(P(a, R - 1.15, y), P(m, R, y), 0.026, "chip:red", 3); fine.rod(P(m, R, y), P(a + math.tau / n, R - 1.15, y), 0.026, "chip:red", 3)
            fine.rod(P(a, 3.6, y), P(a + math.tau / n, 3.6, y), 0.022, "chip:cream", 3)
        for i in range(0, n, 2):                                # tie rods, crossed, that keep it round
            fine.rod(P(ang[i], 0.5, y), P(ang[(i + 3) % n], R - 1.2, y), 0.012, "chip:steel", 3)
        s_ = 1 if y > 0 else -1
        with b.at(0, y + s_ * 0.05, hub, 0, 0, 0):              # a painted star over each side of the hub
            for k in range(16):
                a0, a1, a2 = (math.tau * (k + q) / 16 for q in (-0.5, 0, 0.5))
                tri = [(0, s_ * 0.12, 0), (0.55 * C_(a0), 0, 0.55 * S_(a0)), ((1.75 if k % 2 == 0 else 1.15) * C_(a1), 0, (1.75 if k % 2 == 0 else 1.15) * S_(a1)), (0.55 * C_(a2), 0, 0.55 * S_(a2))]
                f = [(0, 1, 2), (0, 2, 3)] if s_ < 0 else [(0, 2, 1), (0, 3, 2)]
                b.add("chip:mustard" if k % 2 == 0 else "chip:red", tri, f)
    for a in ang:                                               # the bars the cars hang from
        b.rod(P(a, R, -T - 0.05), P(a, R, T + 0.05), 0.045, "chip:charcoal", 5)
        fine.rod(P(a, R - 1.15, -T), P(a, R - 1.15, T), 0.03, "chip:charcoal", 4)
    b.rod((0, -1.6, hub), (0, 1.6, hub), 0.16, "chip:charcoal", 10)
    for y in (-1.42, 1.42):                                     # legs
        for sx in (-1, 1):
            b.rod((sx * 4.3, y * 1.25, 0.25), (sx * 0.12, y, hub), 0.13, "chip:teal", 6)
            b.box(sx * 4.3, y * 1.25, 0.0, 0.9, 0.7, 0.26, "chip:charcoal", 0.03)
        for z in (3.2, 6.4):
            q = 4.3 - (4.18 * (z - 0.25) / (hub - 0.25)); yy = y * (1.25 - 0.25 * z / hub)
            b.rod((-q, yy, z), (q, yy, z), 0.06, "chip:teal", 5)
        q0, q1 = 4.3 - 4.18 * 2.95 / (hub - .25), 4.3 - 4.18 * 6.15 / (hub - .25)
        fine.rod((-q0, y * 1.2, 3.2), (q1, y * 1.12, 6.4), 0.03, "chip:teal", 4); fine.rod((q0, y * 1.2, 3.2), (-q1, y * 1.12, 6.4), 0.03, "chip:teal", 4)
    # the loading deck, its steps, the brake man's box
    b.box(0, 0, 0.0, 7.0, 3.0, 0.62, "chip:charcoal", 0.0, skip="d"); b.box(0, 0, 0.62, 7.1, 3.1, 0.05, "chip:walnut")
    for k in range(3):
        b.box(-4.5 + 0.3 * k + 0.35, 0, 0.0, 0.32, 1.5, 0.2 * (k + 1), "chip:charcoal", skip="d")
    for sx in (-1, 1):
        for x in (-3.4, -1.2, 1.2, 3.4):
            fine.rod((x, sx * 1.5, 0.66), (x, sx * 1.5, 1.66), 0.022, "chip:red", 5)
        for z in (1.16, 1.64):
            fine.rod((-3.4, sx * 1.5, z), (3.4, sx * 1.5, z), 0.02, "chip:red", 5)
    b.done("Wheel")
    with near(75):
        fine.done("Wheel fine")
    # the cars: one mesh, hung n times, each at its own small angle
    c = BAG(r)
    seat = [(-0.62, 0.0), (0.62, 0.0), (0.74, 0.52), (0.70, 0.54), (0.58, 0.05), (-0.58, 0.05), (-0.70, 0.54), (-0.74, 0.52)]
    for y in (-0.52, 0.52):
        c.plate([(-0.62, 0.0), (0.62, 0.0), (0.74, 0.56), (0.30, 0.50), (0.0, 0.42), (-0.30, 0.50), (-0.74, 0.56)], y - 0.02, y + 0.02, "chip:mustard", back=True)
        c.rod((-0.55, y, 0.5), (0, y, 1.62), 0.02, "chip:charcoal", 4); c.rod((0.55, y, 0.5), (0, y, 1.62), 0.02, "chip:charcoal", 4)
    c.box(0, 0, 0.0, 1.24, 1.0, 0.04, "chip:oxblood")
    for sx in (-1, 1):
        with c.at(sx * 0.66, 0, 0.02, 0, 0, sx * 12):
            c.box(0, 0, 0, 0.04, 1.02, 0.56, "chip:oxblood")
        c.box(sx * 0.42, 0, 0.3, 0.34, 0.98, 0.05, "chip:charcoal")
    m = 12                                                      # an umbrella over each: gores in two colours
    rim, top = ringpts(0.92, 1.50, m), (0, 0, 1.94)
    for i in range(m):
        c.add("chip:red" if i % 2 else "chip:cream", [rim[i], rim[(i + 1) % m], top, (rim[i][0], rim[i][1], 1.36), (rim[(i + 1) % m][0], rim[(i + 1) % m][1], 1.36)], [(0, 1, 2), (3, 4, 1, 0), (0, 2, 1)])
    had = {o.name for o in bpy.data.objects}
    made = c.done("Wheel car")
    made = [o for o in bpy.data.objects if o.name not in had]
    for i, a in enumerate(ang):
        p = P(a, R, 0)
        for o in made:
            t = o.copy(); C.scene.collection.objects.link(t)
            t.matrix_world = o.matrix_world @ Matrix.Translation((p[0], 0, p[2] - 1.62)) @ Matrix.Translation((0, 0, 1.62)) @ Matrix.Rotation(math.radians(r.uniform(-3.5, 3.5)), 4, "Y") @ Matrix.Translation((0, 0, -1.62))
    for o in made:
        bpy.data.objects.remove(o)
    pts = [P(math.tau * (i + 0.5) / 42, R + 0.05, -T - 0.10) for i in range(42)]
    pts2 = [P(math.tau * (i + 0.5) / 42, R + 0.05, T + 0.10) for i in range(42)]
    bulbs(pts, lit=lit, r=0.085); bulbs(pts2, lit=[(q + 5) % 42 for q in lit], r=0.085)
    light("point", (0, -2.6, hub), (1.0, 0.6, 0.3), 260, "night", 0.4, name="Wheel lamp")


# ---------------------------------------------------------------- the carousel
def horse(b, coat, mane, cloth):
    """A galloper, one and a half metres long, nose toward -x, on its brass pole. Carved, so: planes, not hair."""
    def body(path, coat_, n=8, squash=0.8):                      # a skin over rings (x, z, radius across, radius up, tilt)
        v, f = [], []
        for x, z, rw, rh, t in path:
            for i in range(n):
                a = math.tau * i / n
                u = rh * S_(a)
                v.append((x - u * S_(t), rw * C_(a), z + u * C_(t)))
        for k in range(len(path) - 1):
            for i in range(n):
                f.append((k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i))
        f.append(tuple(range(n))[::-1]); f.append(tuple(range((len(path) - 1) * n, len(path) * n)))
        b.add(coat_, v, f, smooth=60)
    body([(0.62, 0.98, 0.05, 0.06, 0), (0.56, 1.00, 0.16, 0.19, 0), (0.36, 1.02, 0.21, 0.25, 0), (0.02, 0.97, 0.19, 0.24, 0), (-0.30, 0.99, 0.20, 0.27, 0.1), (-0.46, 1.06, 0.15, 0.24, 0.5), (-0.52, 1.10, 0.09, 0.15, 0.6)], coat)
    body([(-0.36, 1.10, 0.13, 0.22, 0.75), (-0.54, 1.30, 0.10, 0.17, 0.9), (-0.68, 1.50, 0.075, 0.13, 1.0), (-0.74, 1.62, 0.06, 0.09, 1.0)], coat)     # neck
    body([(-0.66, 1.66, 0.06, 0.09, -0.5), (-0.78, 1.63, 0.085, 0.115, -0.5), (-0.93, 1.53, 0.06, 0.08, -0.5), (-1.06, 1.44, 0.045, 0.055, -0.5), (-1.10, 1.41, 0.02, 0.03, -0.5)], coat)   # head
    for y in (-0.045, 0.045):
        b.add(coat, [(-0.70, y - 0.025, 1.72), (-0.70, y + 0.025, 1.72), (-0.75, y, 1.74), (-0.69, y, 1.85)], [(0, 2, 3), (2, 1, 3), (1, 0, 3)])
    legs = (((0.46, 0.92), (0.66, 0.62), (0.88, 0.42), (1.00, 0.33)), ((0.50, 0.92), (0.54, 0.58), (0.78, 0.36), (0.90, 0.24)), ((-0.32, 0.88), (-0.60, 0.74), (-0.56, 0.46), (-0.44, 0.40)), ((-0.30, 0.88), (-0.70, 0.86), (-0.86, 0.58), (-0.80, 0.48)))
    for k, l in enumerate(legs):
        y = 0.12 if k % 2 else -0.12
        for (x0, z0), (x1, z1), r0, r1 in zip(l, l[1:], (0.085, 0.045, 0.034), (0.05, 0.034, 0.03)):
            v0, v1 = Vector((x0, y, z0)), Vector((x1, y, z1)); d = (v1 - v0).normalized(); p = d.cross(Vector((0, 1, 0)))
            v = [v0 + (Vector((0, 1, 0)) * C_(a) + p * S_(a)) * r0 for a in np.arange(5) * math.tau / 5] + [v1 + (Vector((0, 1, 0)) * C_(a) + p * S_(a)) * r1 for a in np.arange(5) * math.tau / 5]
            b.add(coat, v, [(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)] + [tuple(range(5)), tuple(range(9, 4, -1))], smooth=70)
        x, z = l[-1]; b.box(x, y, z - 0.05, 0.10, 0.075, 0.07, "chip:black")
    m_ = [(-0.66, 1.80), (-0.52, 1.66), (-0.42, 1.48), (-0.28, 1.36), (-0.20, 1.22), (-0.34, 1.24), (-0.50, 1.42), (-0.62, 1.60)]     # mane, tail
    b.plate(m_[::-1], -0.035, 0.035, mane, back=True)
    b.plate([(0.60, 1.10), (0.74, 1.12), (0.90, 0.96), (0.98, 0.70), (0.88, 0.76), (0.80, 0.90), (0.66, 0.98)][::-1], -0.03, 0.03, mane, back=True)
    # saddle, cloth, girth, bridle
    sad = lambda w0, z0, x0, x1, r_: [(x0, r_ * C_(a), z0 + r_ * 1.16 * S_(a)) for a in np.linspace(math.radians(w0), math.radians(180 - w0), 7)] + [(x1, r_ * C_(a), z0 + r_ * 1.16 * S_(a)) for a in np.linspace(math.radians(w0), math.radians(180 - w0), 7)]
    b.add(cloth, sad(-10, 0.99, -0.14, 0.26, 0.218), [(i, i + 7, i + 8, i + 1) for i in range(6)], smooth=60)
    b.add("chip:leather", sad(25, 1.00, -0.06, 0.18, 0.235), [(i, i + 7, i + 8, i + 1) for i in range(6)], smooth=60)
    b.box(0.17, 0, 1.24, 0.05, 0.22, 0.10, "chip:leather", 0.0); b.box(-0.05, 0, 1.25, 0.04, 0.12, 0.08, "chip:leather")
    b.rod((-0.93, -0.066, 1.60), (-0.89, -0.066, 1.44), 0.010, "chip:gold", 3); b.rod((-0.93, 0.066, 1.60), (-0.89, 0.066, 1.44), 0.010, "chip:gold", 3)
    b.rod((0.06, 0, 0.18), (0.06, 0, 3.02), 0.022, "chip:gold", 6)


def carousel(R=4.7, seed=5):
    """Gallopers under a canvas hat, roped up for the winter: the sheets are laced round the rim, and two of them have been thrown back."""
    r = random.Random(seed)
    b, fine = BAG(r), BAG(r)
    N = 16
    b.lathe([(R + 0.45, 0.0), (R + 0.45, 0.24), (R + 0.02, 0.24), (R + 0.02, 0.46), (0.0, 0.46)], 0, 0, 0, "chip:oxblood", 32, 20)
    b.lathe([(R + 0.03, 0.40), (R + 0.06, 0.42), (R + 0.06, 0.49), (0.0, 0.492)], 0, 0, 0, "chip:walnut", 32, 20)
    # the drum in the middle: painted panels and mirrors, gilt between them
    m = 10
    for i in range(m):
        a = math.tau * i / m + 0.1
        with b.at(1.18 * C_(a), 1.18 * S_(a), 0.49, math.degrees(a) + 90):
            b.box(0, 0.02, 0, 0.77, 0.06, 2.75, "chip:cream", 0.0)
            b.box(0, -0.015, 0.25, 0.58, 0.03, 1.0, ("chip:teal", "chip:red")[i % 2]); b.box(0, -0.015, 1.4, 0.58, 0.03, 1.15, "chip:silver")
            fine.m = b.m
            for x in (-0.31, 0.31):
                fine.box(x, -0.03, 0.2, 0.05, 0.05, 2.42, "chip:gold", 0.0)
            fine.box(0, -0.03, 1.29, 0.66, 0.05, 0.07, "chip:gold"); fine.box(0, -0.03, 2.58, 0.66, 0.05, 0.07, "chip:gold")
            fine.m = Matrix.Identity(4)
    b.lathe([(1.3, 3.18), (1.42, 3.30), (1.42, 3.42), (0.2, 3.44)], 0, 0, 0, "chip:gold", 20, 30)
    # the rim: rounding boards with a wave cut in them, sixteen of them, a round glass in each
    zr = 3.30
    for i in range(N):
        a0, a1 = math.tau * i / N, math.tau * (i + 1) / N
        a = (a0 + a1) / 2
        w = 2 * (R + 0.35) * S_(math.pi / N)
        with b.at((R + 0.35) * C_(math.pi / N) * C_(a), (R + 0.35) * C_(math.pi / N) * S_(a), zr, math.degrees(a) + 90):
            q = [(-w / 2, 0.0), (-w / 4, -0.10), (0, -0.16), (w / 4, -0.10), (w / 2, 0.0), (w / 2, 0.52), (w * 0.3, 0.60), (w * 0.12, 0.84), (0, 0.90), (-w * 0.12, 0.84), (-w * 0.3, 0.60), (-w / 2, 0.52)]
            b.plate(q, 0.0, 0.05, ("chip:cream", "chip:red")[i % 2], back=True)
            fine.m = b.m
            fine.plate([(0.30 * C_(t), 0.36 + 0.24 * S_(t)) for t in np.linspace(0, math.tau, 13)[:-1]], -0.03, 0.0, "chip:gold"); fine.plate([(0.23 * C_(t), 0.36 + 0.175 * S_(t)) for t in np.linspace(0, math.tau, 13)[:-1]], -0.036, -0.03, ("chip:teal", "chip:silver")[i % 2])
            fine.box(-w / 2, -0.03, -0.02, 0.09, 0.08, 0.60, "chip:gold", 0.0)
            fine.m = Matrix.Identity(4)
    # the hat: canvas gores, a little slack between the ribs
    top = 5.75
    for i in range(N):
        a0, a1 = math.tau * i / N, math.tau * (i + 1) / N; am = (a0 + a1) / 2
        rows = []
        for k, (q, z) in enumerate(((R + 0.33, zr + 0.52), (R * 0.66, zr + 1.12), (R * 0.32, zr + 1.78), (0.22, top))):
            sag = (0.03, 0.10, 0.07, 0.0)[k]
            rows += [(q * C_(a0), q * S_(a0), z), (q * C_(am) * 0.985, q * S_(am) * 0.985, z - sag), (q * C_(a1), q * S_(a1), z)]
        f = [q for k in range(3) for j in range(2) for q in ((k * 3 + j, k * 3 + j + 1, k * 3 + j + 4, k * 3 + j + 3),)]
        b.add(("chip:cream", "chip:red")[i % 2], rows, f + [q[::-1] for q in f], smooth=40)
        fine.rod(((R + 0.33) * C_(a0), (R + 0.33) * S_(a0), zr + 0.54), (0.22 * C_(a0), 0.22 * S_(a0), top + 0.02), 0.02, "chip:charcoal", 3)
    b.lathe([(0.26, top - 0.1), (0.30, top + 0.02), (0.12, top + 0.12), (0.10, top + 0.35), (0.22, top + 0.50), (0.22, top + 0.62), (0.08, top + 0.75), (0.025, top + 0.85), (0.02, top + 1.7), (0, top + 1.7)], 0, 0, 0, "chip:gold", 10, 40)
    b.add("chip:red", [(0.02, 0, top + 1.65), (0.62, 0.05, top + 1.50), (0.02, 0, top + 1.32)], [(0, 1, 2), (0, 2, 1)])
    b.done("Carousel")
    with near(60):
        fine.done("Carousel fine")
    # tarpaulins laced under the rounding boards: hung cloth, folds and a wet hem. Two bays thrown back to the drum side
    S.M("cloth")
    s = F.Soup("carousel sheets")
    T = R + 0.24
    open_ = (11, 12, 13)
    for i in range(N):
        a0, a1 = math.tau * i / N, math.tau * (i + 1) / N
        if i in open_:
            continue
        nx, rowz = 7, (zr - 0.02, 2.3, 1.3, 0.55, 0.36)
        v = []
        ph = r.uniform(0, 6)
        for j, z in enumerate(rowz):
            for k in range(nx):
                t = k / (nx - 1); a = a0 + (a1 - a0) * t
                q = T + 0.05 * j * 0.6 * S_(t * 12 + ph) + (0.05 * r.random() if j else 0)
                pull = 0.0
                if i + 1 in open_ and j:
                    pull = 0.45 * t * S_(math.pi * min(1, j / 3.0) * 0.5)
                if i - 1 in open_ and j:
                    pull = -0.45 * (1 - t) * S_(math.pi * min(1, j / 3.0) * 0.5)
                a -= pull * (a1 - a0)
                v.append((q * C_(a), q * S_(a), z + 0.04 * S_(k + ph) * (j == 4)))
        f = [(j * nx + k + 1, j * nx + k, (j + 1) * nx + k, (j + 1) * nx + k + 1) for j in range(len(rowz) - 1) for k in range(nx - 1)]
        s.add("Street sheeting", v, f + [q[::-1] for q in f])
        with s.near(40):
            for t in np.linspace(0.05, 0.95, 6):
                a = a0 + (a1 - a0) * t
                s.tube("Paint cream", [(T * C_(a), T * S_(a), zr - 0.06), ((T + 0.06) * C_(a), (T + 0.06) * S_(a), zr + 0.05)], 0.006, 3)
    s.flush("Sheets")
    s = F.Soup("carousel rope")
    for z in (1.55, 0.95):
        s.tube("Paint cream", [((T + 0.10) * C_(a), (T + 0.10) * S_(a), z - 0.05 * abs(S_(a * 4))) for a in np.linspace(math.tau * 14.0 / N, math.tau * 27.0 / N, 30)], 0.012, 3)
    with near(45):
        s.flush("Rope")
    # the horses: three carvings, shared; only where somebody can see one
    herd = []
    for coat, mane, cloth in (("chip:cream", "chip:mustard", "chip:red"), ("chip:grey", "chip:black", "chip:teal"), ("chip:brown", "chip:cream", "chip:navy")):
        h = BAG(r); horse(h, coat, mane, cloth)
        had = {o.name for o in bpy.data.objects}
        with near(60):
            h.done("Galloper")
        herd.append([o for o in bpy.data.objects if o.name not in had])
    k = 0
    for q, m in ((3.95, 14), (2.75, 10)):
        for i in range(m):
            a = math.tau * (i + (0.5 if q < 3 else 0)) / m
            sector = a / math.tau * N
            if not 9.6 < sector < 15.4:
                continue
            for o in herd[k % 3]:
                t = o.copy(); C.scene.collection.objects.link(t)
                t["reach"] = 60.0
                t.matrix_world = o.matrix_world @ Matrix.Translation((q * C_(a), q * S_(a), 0.38 + (0.0, 0.22, 0.10)[k % 3])) @ Matrix.Rotation(a - math.pi / 2, 4, "Z")
            k += 1
    for h in herd:
        for o in h:
            bpy.data.objects.remove(o)
    bulbs([((R + 0.42) * C_(a), (R + 0.42) * S_(a), zr + 0.02) for a in np.arange(N) * math.tau / N], lit=(11, 12, 14, 5), r=0.06)
    bulbs([(1.5 * C_(a), 1.5 * S_(a), 3.16) for a in np.arange(12) * math.tau / 12], lit=(8, 9, 10, 2), r=0.05)
    a = math.tau * 12.5 / N
    light("point", (2.2 * C_(a), 2.2 * S_(a), 3.0), (1.0, 0.55, 0.24), 420, "night", 0.12, name="Carousel lamp")


# ---------------------------------------------------------------- the helter-skelter
def helter(H=11.0, seed=2):
    """A boarded lighthouse with a slide wound round it, two and a half turns, and mats in a box at the bottom."""
    r = random.Random(seed)
    b, fine = BAG(r), BAG(r)
    n, r0, r1 = 20, 2.05, 1.15
    q = lambda z: r0 + (r1 - r0) * z / H
    for i in range(n):                                          # boards painted in rising stripes
        for k in range(8):
            z0, z1 = H * k / 8, H * (k + 1) / 8
            a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
            b.add(("chip:cream", "chip:red")[((i + k * 2) // 2) % 2], [(q(z0) * C_(a0), q(z0) * S_(a0), z0), (q(z0) * C_(a1), q(z0) * S_(a1), z0), (q(z1) * C_(a1), q(z1) * S_(a1), z1), (q(z1) * C_(a0), q(z1) * S_(a0), z1)], [(0, 1, 2, 3)])
    turns, m = 2.5, 60
    lo, hi = 0.7, H - 1.15
    P = lambda t, out, up=0.0: ((q(lo + (hi - lo) * t) + out) * C_(-math.tau * turns * t - 1.2), (q(lo + (hi - lo) * t) + out) * S_(-math.tau * turns * t - 1.2), lo + (hi - lo) * t + up)
    prof = [(0.02, 0.10), (0.18, 0.0), (0.62, 0.0), (0.78, 0.10), (0.80, 0.46), (0.85, 0.46), (0.83, 0.04), (0.60, -0.08), (0.10, -0.08)]
    v = [P(i / m, o, u) for i in range(m + 1) for o, u in prof]; k = len(prof)
    f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(m) for j in range(k)]
    c = lambda j: "chip:steel" if j < 3 else "chip:mustard"
    for w in (True, False):
        g = [x for idx, x in enumerate(f) if ((idx % k) < 3) == w]
        b.add("chip:steel" if w else "chip:mustard", v, [x[::-1] for x in g], smooth=40)
    for i in range(2, m, 5):                                    # brackets under it
        fine.rod(P(i / m, 0.0, -0.75), P(i / m, 0.62, -0.08), 0.028, "chip:charcoal", 4)
    end = P(0, 0.4)                                             # the run-out
    t = Vector((S_(-1.2), -C_(-1.2), 0)); y = math.degrees(math.atan2(t.y, t.x))
    with b.at(end[0], end[1], 0, y):
        b.box(1.0, 0, 0.42, 2.0, 0.74, 0.05, "chip:steel"); b.box(1.0, -0.40, 0.42, 2.0, 0.05, 0.42, "chip:mustard"); b.box(1.0, 0.40, 0.42, 2.0, 0.05, 0.42, "chip:mustard")
        for x in (0.3, 1.8):
            b.box(x, 0, 0, 0.09, 0.7, 0.42, "chip:charcoal")
        b.box(2.9, 0, 0, 1.5, 1.3, 0.16, "chip:leather", 0.05)
    # the lookout: a gallery, posts, a pointed hat
    b.lathe([(r1, H - 0.02), (r1 + 0.62, H + 0.05), (r1 + 0.62, H + 0.18), (0, H + 0.2)], 0, 0, 0, "chip:navy", 20, 20)
    for i in range(10):
        a = math.tau * i / 10
        b.rod(((r1 + 0.5) * C_(a), (r1 + 0.5) * S_(a), H + 0.18), ((r1 + 0.42) * C_(a), (r1 + 0.42) * S_(a), H + 2.0), 0.04, "chip:cream", 5)
    for z in (0.55, 0.95):
        fine.tube(ringpts(r1 + 0.48, H + z, 20), 0.022, "chip:cream", 4, closed=True)
    m2 = 10
    for i in range(m2 * 2):
        a0, a1 = math.pi * i / m2, math.pi * (i + 1) / m2
        L = [(r1 + 0.75, H + 1.85), (r1 + 0.62, H + 2.15), (0.62, H + 3.0), (0.0, H + 4.3)]
        for (ra, za), (rb, zb) in zip(L, L[1:]):
            b.add(("chip:red", "chip:cream")[i % 2], [(ra * C_(a0), ra * S_(a0), za), (ra * C_(a1), ra * S_(a1), za), (rb * C_(a1), rb * S_(a1), zb), (rb * C_(a0), rb * S_(a0), zb)], [(0, 1, 2, 3)] if rb > 0 else [(0, 1, 2)])
    b.lathe([(0.0, H + 1.84), (r1 + 0.75, H + 1.85)], 0, 0, 0, "chip:charcoal", 20)
    b.lathe([(0.05, H + 4.1), (0.16, H + 4.35), (0.05, H + 4.55), (0.02, H + 5.4), (0, H + 5.4)], 0, 0, 0, "chip:gold", 8, 40)
    b.add("chip:mustard", [(0.02, 0, H + 5.35), (0.75, -0.08, H + 5.18), (0.02, 0, H + 4.98)], [(0, 1, 2), (0, 2, 1)])
    # a door, chained, facing -Y
    b.box(0, -r0 + 0.02, 0, 1.0, 0.12, 2.1, "chip:navy", 0.0); b.box(0, -r0 - 0.03, 2.1, 1.3, 0.2, 0.14, "chip:cream")
    fine.tube([(-0.3, -r0 - 0.06, 1.15), (0.0, -r0 - 0.07, 0.98), (0.3, -r0 - 0.06, 1.18)], 0.014, "chip:steel", 4)
    b.done("Helter")
    with near(60):
        fine.done("Helter fine")
    bulbs([P(i / 44, 0.84, 0.54) for i in range(45)], lit=(3, 9, 10, 17, 26, 33, 41), r=0.07)
    bulbs(ringpts(r1 + 0.72, H + 1.78, 14), lit=(2, 5, 6, 11), r=0.07)
    light("point", (0, 0, H + 1.3), (1.0, 0.56, 0.25), 260, "night", 0.2, name="Lookout lamp")
    with at(0, -r0 - 0.5, 0):
        light("point", (0.9, -0.5, 2.7), (1.0, 0.56, 0.25), 60, "night", 0.1, name="Helter lamp")


# ---------------------------------------------------------------- the way in
def arch(w=8.6, h=6.2, seed=1):
    """Two towers and a bridge of painted boards, a sunburst over the middle twelve feet across. Faces -Y. Most of its bulbs have gone.
    Under it a pair of gates that somebody has not shut properly."""
    r = random.Random(seed)
    b, fine = BAG(r), BAG(r)
    pts, lit = [], []
    for sx in (-1, 1):
        x = sx * w / 2
        with b.at(x, 0, 0):
            fine.m = b.m
            b.box(0, 0, 0, 1.75, 1.5, 0.5, "chip:charcoal", 0.03, skip="d")
            b.box(0, 0, 0.5, 1.5, 1.25, h - 0.5, "chip:cream", 0.02, skip="d")
            for z0, z1, c in ((0.8, 2.6, "chip:red"), (2.8, 4.4, "chip:teal"), (4.6, h - 0.25, "chip:red")):
                for s_ in (-1, 1):
                    b.box(0, s_ * 0.63, z0, 1.1, 0.03, z1 - z0, c)
                    for xx in (-0.58, 0.58):
                        fine.box(xx, s_ * 0.64, z0 - 0.04, 0.07, 0.07, z1 - z0 + 0.08, "chip:gold", 0.0)
                    for zz in (z0 - 0.04, z1 - 0.02):
                        fine.box(0, s_ * 0.64, zz, 1.2, 0.07, 0.07, "chip:gold", 0.0)
                b.box(0.76 * (1 if sx < 0 else -1) , 0, z0, 0.03, 0.85, z1 - z0, c)
            for z, o in ((2.68, 0.06), (4.5, 0.06), (h - 0.1, 0.16)):
                b.box(0, 0, z, 1.5 + o * 2, 1.25 + o * 2, 0.10, "chip:gold")
            # onion on top
            b.lathe([(0.80, h), (0.92, h + 0.08), (0.92, h + 0.18), (0.66, h + 0.26), (0.62, h + 0.42), (0.92, h + 0.80), (0.98, h + 1.12), (0.80, h + 1.48), (0.40, h + 1.86), (0.14, h + 2.2), (0.06, h + 2.5), (0.05, h + 3.3), (0, h + 3.3)], 0, 0, 0, "chip:teal", 16, 40)
            b.add("chip:mustard", [(0.03, 0, h + 3.28), (0.70, 0.06, h + 3.10), (0.03, 0, h + 2.92)], [(0, 1, 2), (0, 2, 1)])
            for i in range(8):
                a = math.tau * i / 8 + 0.2
                fine.tube([(q * C_(a), q * S_(a), z) for q, z in ((0.63, h + 0.42), (0.935, h + 0.80), (0.995, h + 1.12), (0.815, h + 1.48), (0.415, h + 1.86), (0.15, h + 2.2))], 0.022, "chip:gold", 3)
            fine.m = Matrix.Identity(4)
        for z in np.arange(0.9, h - 0.2, 0.42):
            pts += [(x + q * 0.68, -0.72, z) for q in (-1, 1)]
    # the bridge, both faces, a shallow bow
    n = 14
    top = lambda t: h - 1.05 + 0.75 * S_(math.pi * t); bot = lambda t: h - 2.25 + 0.55 * S_(math.pi * t)
    X = [-(w / 2 - 0.7) + (w - 1.4) * i / n for i in range(n + 1)]
    out = [(x, bot(i / n)) for i, x in enumerate(X)] + [(x, top(i / n)) for i, x in reversed(list(enumerate(X)))]
    b.plate(out, -0.42, 0.42, "chip:navy", back=True)
    for y in (-0.45, 0.45):
        for fn in (top, bot):
            b.tube([(x, y, fn(i / n)) for i, x in enumerate(X)], 0.06, "chip:gold", 5)
    pts += [(x, -0.52, top(i / n) - 0.02) for i, x in enumerate(X)] + [(x, -0.52, bot(i / n) + 0.02) for i, x in enumerate(X)]
    word = "OCEAN PARK"
    cw = 5.4 / len(word)
    for i, c in enumerate(word):                                # letters follow the bow
        if c == " ":
            continue
        x = (i - (len(word) - 1) / 2) * cw * 1.12; t = (x + w / 2 - 0.7) / (w - 1.4)
        with b.at(x, 0, (top(t) + bot(t)) / 2 - 0.34, 0, 0, -math.degrees(math.atan(0.65 * math.pi * C_(math.pi * t) / (w - 1.4)))):
            shops.type_(b, c, "cream", 0, -0.435, 0, 0.66)
    # the sun: rays in three colours round a plain gilt disc. No face on it
    zc, m = h + 0.55, 32
    for k in range(m):
        a = math.pi * (-0.12 + 1.24 * k / (m - 1)); q = (2.35, 1.75, 2.05, 1.75)[k % 4]; d = math.pi * 1.24 / m * 0.46
        c = ("chip:mustard", "chip:red", "chip:orange", "chip:red")[k % 4]
        for sgn, y in ((-1, -0.10), (1, 0.10)):
            tri = [(0.85 * C_(a - d), y, zc + 0.85 * S_(a - d)), (q * C_(a), y + sgn * 0.02, zc + q * S_(a)), (0.85 * C_(a + d), y, zc + 0.85 * S_(a + d))]
            b.add(c, tri, [(0, 1, 2) if sgn < 0 else (0, 2, 1)])
        fine.rod((0.9 * C_(a), 0.0, zc + 0.9 * S_(a)), ((q - 0.1) * C_(a), 0, zc + (q - 0.1) * S_(a)), 0.03, "chip:charcoal", 4)
        pts.append(((q + 0.02) * C_(a), -0.16, zc + (q + 0.02) * S_(a)))
    b.plate([(0.95 * C_(t), zc + 0.95 * S_(t)) for t in np.linspace(0, math.tau, 25)[:-1]], -0.20, 0.20, "chip:gold", back=True)
    b.plate([(0.78 * C_(t), zc + 0.78 * S_(t)) for t in np.linspace(0, math.tau, 25)[:-1]], -0.26, 0.26, "chip:mustard", back=True)
    for q in (0.42, 0.62):
        fine.tube([(q * C_(t), -0.27, zc + q * S_(t)) for t in np.linspace(0, math.tau, 25)[:-1]], 0.022, "chip:gold", 4, closed=True)
    pts += [(0.87 * C_(t), -0.25, zc + 0.87 * S_(t)) for t in np.linspace(0, math.tau, 17)[:-1]]
    b.box(0, 0.0, h - 0.6, 1.4, 0.2, 0.6, "chip:navy")
    # the gates: steel tube and mesh board, one leaf standing open
    for sx, op in ((-1, 4), (1, 58)):
        with b.at(sx * (w / 2 - 0.80), 0.1, 0, -sx * -op if sx > 0 else op):
            L = w / 2 - 0.86; e = -sx
            fine.m = b.m
            for z in (0.18, 1.1, 2.1):
                b.rod((0, 0, z), (e * L, 0, z), 0.035, "chip:charcoal", 5)
            for t in (0, 0.5, 1):
                b.rod((e * L * t, 0, 0.12), (e * L * t, 0, 2.16), 0.035, "chip:charcoal", 5)
            for i in range(1, 26):
                fine.rod((e * L * i / 26, 0, 0.18), (e * L * i / 26, 0, 2.1), 0.011, "chip:charcoal", 3)
            b.box(e * L * 0.5, -0.05, 1.25, 1.5, 0.03, 0.55, "chip:cream"); shops.type_(b, "CLOSED", "red", e * L * 0.5, -0.07, 1.54, 0.17); shops.type_(b, "TILL EASTER", "black", e * L * 0.5, -0.07, 1.33, 0.12)
            fine.m = Matrix.Identity(4)
    b.done("Arch")
    with near(60):
        fine.done("Arch fine")
    lit = sorted(r.sample(range(len(pts)), len(pts) // 6))
    bulbs(pts, lit=lit, r=0.065)
    for i, k in enumerate(lit[:: max(1, len(lit) // 5)]):
        x, y, z = pts[k]
        light("point", (x, y - 0.25, z), (1.0, 0.55, 0.22), 45, "night", 0.1, name="Arch lamp")
    light("spot", (0, -3.6, 0.4), (1.0, 0.66, 0.36), 900, "night", 0.1, aim=(0, 0, h + 0.4), angle=62, blend=0.7, name="Arch flood")


# ---------------------------------------------------------------- stalls, kiosk, ghost train
GAMES = ("RIFLE RANGE", "HOOPLA", "COCONUTS", "HOT DOUGHNUTS", "CANDY FLOSS", "LUCKY DIP", "DARTS", "BINGO")


def booth(name, c="red", w=3.4, d=2.4, seed=0, flap=False):
    """A stall on wheels with its front let down: a painted box, a fascia, a striped tilt rolled up on its arm. Middle at x 0, front at y 0."""
    r = random.Random(seed)
    b, fine = BAG(r), BAG(r)
    col, two = "chip:" + c, "chip:cream"
    b.box(0, d / 2, 0.32, w, d, 2.35, col, 0.02)
    for x in (-w / 2 + 0.55, w / 2 - 0.55):
        for y in (0.4, d - 0.4):
            b.box(x, y, 0, 0.34, 0.16, 0.34, "chip:black", 0.06)
    n = 5
    for i in range(n):                                          # shutters: boards in a frame
        x = -w / 2 + 0.12 + (w - 0.24) * (i + 0.5) / n
        b.box(x, -0.012, 1.12, (w - 0.24) / n - 0.03, 0.035, 1.28, two if i % 2 else col, 0.0)
    b.box(0, -0.12, 1.02, w - 0.1, 0.26, 0.05, "chip:walnut"); b.box(0, -0.03, 0.40, w - 0.12, 0.05, 0.58, two)
    fine.box(0, -0.055, 1.70, w - 0.3, 0.03, 0.05, "chip:steel"); fine.box(r.uniform(-0.6, 0.6), -0.075, 1.62, 0.09, 0.04, 0.12, "chip:gold", 0.008)
    b.plate([(-w / 2 - 0.08, 2.52), (w / 2 + 0.08, 2.52), (w / 2 + 0.08, 3.05), (w * 0.3, 3.10), (w * 0.12, 3.38), (-w * 0.12, 3.38), (-w * 0.3, 3.10), (-w / 2 - 0.08, 3.05)], -0.16, -0.09, "chip:navy" if c != "navy" else "chip:oxblood", back=True)
    shops.type_(b, name, "gilt" if seed % 2 else "cream", 0, -0.172, 2.66, 0.34, fit=w - 0.4)
    b.tube([(-w / 2, -0.22, 2.48), (w / 2, -0.22, 2.48)], 0.075, two, 7, caps=True)      # the tilt, rolled
    b.extrude([(-0.14, 2.70), (d + 0.05, 2.66), (d + 0.05, 2.74), (-0.14, 2.80)], -w / 2 - 0.05, w / 2 + 0.05, "chip:charcoal")
    b.box(-w / 2 + 0.6, d - 0.02, 0.4, 0.8, 0.08, 1.9, "chip:charcoal")
    b.done("Booth")
    with near(45):
        fine.done("Booth fine")
    bulbs([(-w / 2 + 0.2 + (w - 0.4) * i / 8, -0.2, 2.56) for i in range(9)], lit=(seed * 3 % 9,) if seed % 3 == 0 else (), r=0.05)


def ticket(seed=0):
    """The pay box: eight sides, a pointed lid, a little arched window with the blind down."""
    b, fine = BAG(random.Random(seed)), BAG(random.Random(seed))
    for i in range(8):
        a = math.tau * i / 8 + math.pi / 8 - math.pi / 2 - math.pi / 8
        with b.at(0.95 * C_(a), 0.95 * S_(a), 0, math.degrees(a) + 90):
            fine.m = b.m
            b.box(0, 0.03, 0.12, 0.79, 0.06, 2.3, ("chip:red", "chip:cream")[i % 2])
            b.box(0, -0.01, 0.25, 0.55, 0.03, 0.75, "chip:teal")
            if i in (0, 1, 7, 2, 6):
                b.box(0, -0.008, 1.18, 0.52, 0.03, 0.9, "chip:charcoal"); fine.box(0, -0.025, 1.45, 0.5, 0.01, 0.62, "chip:tan")
            fine.box(0.39, 0.0, 0.12, 0.06, 0.09, 2.3, "chip:gold", 0.0)
            fine.m = Matrix.Identity(4)
    b.box(0, -1.03, 1.1, 0.66, 0.28, 0.04, "chip:walnut")
    b.lathe([(1.0, 0), (1.12, 0), (1.12, 0.12), (0.9, 0.13)], 0, 0, 0, "chip:charcoal", 8); b.lathe([(1.02, 2.42), (1.28, 2.46), (1.28, 2.62), (1.10, 2.68), (0.55, 3.05), (0.14, 3.7), (0.05, 3.85), (0.12, 4.0), (0.0, 4.1)], 0, 0, 0, "chip:red", 8, 20)
    with b.at(0, -1.2, 0):
        shops.type_(b, "TICKETS", "cream", 0, -0.02, 2.475, 0.12, fit=0.8)
    b.done("Pay box")
    with near(45):
        fine.done("Pay box fine")


def ghost(w=15.0, d=6.6, h=5.4, seed=4):
    """The ghost train's front: black boards cut like a bad skyline, a moon, a bare tree, bats, two pairs of swing doors and the rail between them. 0..w, 0..d."""
    r = random.Random(seed)
    b, fine = BAG(r), BAG(r)
    b.box(w / 2, d / 2 + 0.1, 0, w - 0.3, d - 0.2, h - 1.2, "chip:charcoal", skip="d")
    line = [(0, h - 1.2), (0.7, h - 1.2), (0.7, h + 0.4), (1.3, h + 1.6), (1.9, h + 0.4), (1.9, h - 0.6), (2.7, h - 0.6), (2.7, h - 0.1), (3.2, h - 0.1), (3.2, h - 0.6), (3.9, h - 0.6), (3.9, h - 0.1), (4.4, h - 0.1), (4.4, h + 0.9), (w / 2, h + 2.3), (w - 4.4, h + 0.9), (w - 4.4, h - 0.1), (w - 3.9, h - 0.1), (w - 3.9, h - 0.6), (w - 3.2, h - 0.6), (w - 3.2, h + 1.2), (w - 2.4, h + 2.9), (w - 1.6, h + 1.2), (w - 1.6, h - 0.6), (w - 0.8, h - 0.6), (w - 0.8, h - 1.2), (w, h - 1.2)]
    b.plate([(0, 0.0), (w, 0.0)] + line[::-1], -0.02, 0.10, "chip:navy", back=True)
    b.plate([(w / 2 + 1.35 * C_(t), h + 0.55 + 1.35 * S_(t)) for t in np.linspace(0, math.tau, 29)[:-1]], -0.08, -0.02, "chip:cream")
    word = "GHOST TRAIN"
    for i, c in enumerate(word):
        if c != " ":
            t = (i + 0.5) / len(word)
            with b.at(w / 2 + (t - 0.5) * 8.6, -0.05, h - 1.55 + 0.35 * S_(math.pi * t) + r.uniform(-0.05, 0.05), 0, 0, r.uniform(-5, 5)):
                shops.type_(b, c, "red", 0, -0.03, 0, 0.92)
    bat = [(0, -0.10), (0.16, -0.22), (0.30, -0.08), (0.52, -0.16), (0.66, 0.02), (0.98, 0.0), (0.72, 0.26), (0.40, 0.22), (0.16, 0.10), (0.09, 0.24), (0.0, 0.14)]
    bat = bat + [(-x, z) for x, z in bat[::-1][1:-1]]
    for x, z, k, t in ((w / 2 - 0.7, h + 0.9, 0.62, 12), (w / 2 + 0.55, h + 0.35, 0.5, -10), (2.6, h - 1.0, 0.8, 8), (w - 2.7, h - 1.1, 0.9, -6)):
        with b.at(x, -0.10, z, 0, 0, t, k):
            b.plate(bat, -0.02, 0.02, "chip:black")
    for sx in (0.27, 0.73):                                      # swing doors, scuffed by every car
        x = w * sx
        b.box(x, -0.10, 0, 2.5, 0.16, 2.75, "chip:oxblood")
        for q in (-1, 1):
            b.box(x + q * 0.55, -0.19, 0.12, 1.06, 0.05, 2.36, "chip:black"); b.box(x + q * 0.55, -0.22, 0.12, 1.0, 0.02, 0.6, "chip:steel")
        with b.at(x, -0.22, 2.80):
            b.plate([(-1.4, 0), (1.4, 0), (1.1, 0.28), (0.5, 0.42), (0, 0.62), (-0.5, 0.42), (-1.1, 0.28)], 0, 0.1, "chip:green")
    b.box(w / 2, -1.0, 0, w - 1.0, 2.0, 0.14, "chip:charcoal", skip="d")
    X = np.linspace(0, 1, 15)
    for o in (-0.28, 0.28):
        b.tube([(w * 0.27 + (w * 0.46) * t, -0.35 - 1.05 * S_(math.pi * t) ** 0.7 + o, 0.17) for t in X], 0.025, "chip:steel", 4)
    for t in (0.36, 0.60):                                       # two cars, left on the rail under a sheet
        x, y = w * 0.27 + w * 0.46 * t, -0.35 - 1.05 * S_(math.pi * t) ** 0.7
        with b.at(x, y, 0.18, (0.5 - t) * 40):
            b.box(0, 0, 0.05, 1.35, 0.78, 0.32, "chip:red", 0.05); b.box(0.45, 0, 0.35, 0.3, 0.78, 0.55, "chip:red", 0.06); b.box(-0.55, 0, 0.35, 0.12, 0.7, 0.25, "chip:mustard", 0.03)
            b.box(0.15, 0, 0.34, 0.45, 0.66, 0.12, "chip:black", 0.03)
    b.box(w / 2, -0.35, 0.14, 1.1, 0.6, 1.9, "chip:green", 0.02); b.box(w / 2, -0.67, 1.1, 0.7, 0.03, 0.6, "chip:black")
    b.done("Ghost train")
    bulbs([(x + (0.0), -0.12, z + 0.05) for x, z in line[1:-1]], lit=(6, 13), r=0.06)
    light("spot", (w / 2, -3.4, 0.4), (0.45, 1.0, 0.62), 1700, "night", 0.1, aim=(w / 2, 0, h - 0.6), angle=80, blend=0.8, name="Ghost lamp")


# ---------------------------------------------------------------- the open hall
def machine(b, kind, r):
    """One cabinet, its front at y 0 facing -Y, about 0.7 wide. The screens shine: that is the point of them."""
    c = "chip:" + r.choice(("navy", "black", "oxblood", "teal", "plum", "charcoal"))
    if kind == "video":
        b.extrude([(0.06, 0.0), (0.72, 0.0), (0.72, 1.78), (0.10, 1.82), (0.02, 1.60), (0.12, 1.52), (0.24, 1.06), (-0.10, 0.94), (-0.08, 0.86), (0.06, 0.80)], -0.33, 0.33, c)
        g = r.choice(("blue", "green", "cold", "red"))
        with b.at(0, 0.175, 1.09, 0, -14.5):                     # a dark tube with a game going on in it, playing itself
            b.quad([(-0.26, 0, 0), (0.26, 0, 0), (0.26, 0, 0.40), (-0.26, 0, 0.40)], "chip:black")
            sq = lambda x, z, w, h, c_: b.quad([(x, -0.004, z), (x + w, -0.004, z), (x + w, -0.004, z + h), (x, -0.004, z + h)], "glow:" + c_)
            what = r.randrange(3)
            if what == 0:                                        # ranks of things coming down
                for i in range(6):
                    for j in range(3):
                        if r.random() < 0.85:
                            sq(-0.21 + i * 0.066, 0.20 + j * 0.055, 0.042, 0.032, ("green", "blue", "red")[j])
                sq(r.uniform(-0.15, 0.1), 0.03, 0.055, 0.024, "white"); sq(-0.23, 0.365, 0.12, 0.014, "white"); sq(0.10, 0.365, 0.12, 0.014, "amber")
            elif what == 1:                                      # a maze
                for i in range(5):
                    sq(-0.22 + 0.02 * (i % 2), 0.04 + i * 0.075, 0.18, 0.012, "blue"); sq(0.03 + 0.02 * (i % 2), 0.04 + i * 0.075, 0.18, 0.012, "blue")
                for i in range(4):
                    sq(r.uniform(-0.2, 0.18), 0.066 + i * 0.075, 0.03, 0.03, r.choice(("red", "amber", "white", "green")))
            else:                                                # a road at night, or a horizon anyway
                sq(-0.25, 0.20, 0.50, 0.19, g); sq(-0.25, 0.01, 0.50, 0.03, "green")
                for i in range(4):
                    sq(-0.02 - 0.004 * i, 0.05 + 0.04 * (3 - i), 0.02 + 0.008 * i, 0.022, "white")
                sq(0.05, 0.05, 0.09, 0.045, "red"); sq(-0.21, 0.345, 0.14, 0.02, "white")
        for q in (-0.345, 0.337):                                # a stripe down each side, a coin door, a kick plate
            b.box(q + 0.004, 0.42, 0.3, 0.012, 0.42, 0.10, "chip:" + r.choice(("mustard", "orange", "mint", "cream"))); b.box(q + 0.004, 0.42, 0.44, 0.012, 0.42, 0.05, "chip:red")
        b.rod((-0.14, 0.0, 0.97), (-0.14, -0.01, 1.07), 0.008, "chip:silver", 4)
        b.box(0, 0.045, 0.04, 0.6, 0.03, 0.14, "chip:steel")
        b.quad([(-0.31, 0.012, 1.63), (0.31, 0.012, 1.63), (0.31, 0.085, 1.79), (-0.31, 0.085, 1.79)], "glow:" + r.choice(("amber", "red", "white")))
        b.box(-0.14, -0.01, 1.065, 0.032, 0.032, 0.032, "chip:red")
        for q in (0.04, 0.12, 0.20):
            b.box(q, 0.02, 0.975, 0.032, 0.032, 0.02, "chip:mustard")
        b.box(0.12, 0.05, 0.42, 0.16, 0.03, 0.2, "chip:steel")
    elif kind == "claw":
        b.box(0, 0.42, 0, 0.84, 0.84, 0.86, "chip:red", 0.01); b.box(0, 0.42, 1.74, 0.86, 0.86, 0.26, "glow:amber")
        for x in (-0.40, 0.40):
            for y in (0.02, 0.82):
                b.box(x, y, 0.86, 0.04, 0.04, 0.88, "chip:gold")
        b.box(0, 0.80, 0.86, 0.80, 0.03, 0.88, "chip:sky")
        for _ in range(9):
            b.box(r.uniform(-0.3, 0.3), r.uniform(0.15, 0.68), 0.86, 0.17, 0.15, r.uniform(0.12, 0.26), "chip:" + r.choice(("pink", "mustard", "mint", "sky", "orange", "cream")), 0.03)
        b.rod((0.1, 0.4, 1.74), (0.1, 0.4, 1.38), 0.012, "chip:silver", 4); b.box(0.1, 0.4, 1.32, 0.12, 0.12, 0.07, "chip:silver")
    elif kind == "falls":
        b.box(0, 0.35, 0, 1.1, 0.7, 0.92, "chip:navy", 0.01); b.box(0, 0.66, 0.92, 1.1, 0.06, 0.85, "glow:amber"); b.box(0, 0.35, 1.77, 1.12, 0.72, 0.2, "glow:red")
        b.box(0, 0.38, 0.92, 1.02, 0.5, 0.10, "chip:gold"); b.box(0, 0.52, 1.02, 1.02, 0.24, 0.08, "chip:gold")
        for x in (-0.54, 0.54):
            b.box(x, 0.35, 0.92, 0.03, 0.68, 0.85, "chip:gold")
    elif kind == "bandit":
        b.box(0, 0.25, 0, 0.5, 0.45, 0.8, "chip:walnut"); b.box(0, 0.25, 0.8, 0.46, 0.4, 0.62, "chip:silver", 0.03)
        b.box(0, 0.05, 1.05, 0.38, 0.03, 0.22, "chip:gold")
        for q in (-0.115, 0.0, 0.115):                           # three reels
            b.quad([(q - 0.05, 0.03, 1.08), (q + 0.05, 0.03, 1.08), (q + 0.05, 0.03, 1.245), (q - 0.05, 0.03, 1.245)], "glow:white")
            b.quad([(q - 0.028, 0.026, 1.135), (q + 0.028, 0.026, 1.135), (q + 0.028, 0.026, 1.19), (q - 0.028, 0.026, 1.19)], "chip:" + r.choice(("red", "navy", "mustard", "green")))
        b.box(0, 0.03, 0.86, 0.30, 0.06, 0.09, "chip:charcoal", 0.01); b.box(0, 0.02, 0.35, 0.34, 0.02, 0.30, "chip:oxblood")
        b.box(0, 0.25, 1.42, 0.46, 0.36, 0.16, "glow:" + r.choice(("red", "amber", "green")))
        b.rod((0.27, 0.2, 1.0), (0.30, 0.12, 1.36), 0.014, "chip:silver", 4); b.box(0.30, 0.12, 1.35, 0.05, 0.05, 0.05, "chip:red")
