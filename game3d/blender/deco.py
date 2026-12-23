"""What the whole Marlow is made of: its materials and the parts every room repeats. After zone(...):

    import deco
    from deco import *      # functions
    deco.dress(globals())   # materials: walnut, burr, ebony, plaster, brass, velvet, leather, pane ...

F is the floor height the parts stand on, H the ceiling. Set deco.F and deco.H for a room at another height."""
from kit import *  # noqa: F401,F403
from kit import _under  # noqa: F401

F, H = 0.16, 3.76
D = 0.75
rng = random.Random(26)
FUT = "/System/Library/Fonts/Supplemental/Futura.ttc"


def dress(into=None):
    global terrazzo, black_t, red_t, carpet, walnut, burr, ebony, plaster, ceiling, gilt, brass, bronze, steel, velvet, marble, plastic, rubber, gaffer, paper, leather, wire, pane, case_glass, pic_glass, alabaster, dull, sconce, cove, exit_red
    terrazzo = mat("Terrazzo", "terrazzo_tiles", 2.2, (0.33, 0.265, 0.20), (0.02, 0.20), normal=0.25, coat=0.4, mirror=1.0, dirt=0.4, stain=0.18)
    black_t = mat("Black terrazzo", "terrazzo_tiles", 1.6, (0.022, 0.02, 0.02), (0.02, 0.20), normal=0.25, coat=0.4, mirror=1.0, dirt=0.3)
    red_t = mat("Oxblood terrazzo", "terrazzo_tiles", 1.6, (0.15, 0.016, 0.012), (0.02, 0.20), normal=0.25, coat=0.4, mirror=1.0, dirt=0.3)
    carpet = mat("Fan carpet", "own_carpet", 1.7, (0.17, 0.018, 0.020), 0.95, normal=1.0, sheen=0.3, stain=0.3, stain_scale=1.4)
    walnut = mat("Walnut", "walnut_veneer", 1.5, (0.17, 0.075, 0.034), (0.25, 0.6), normal=0.5, coat=0.4, grain=True, dirt=0.5, wear=0.5, low=0.4)
    burr = mat("Cherry", "lacquered_cherry_wood", 1.3, (0.25, 0.092, 0.036), (0.2, 0.5), normal=0.4, coat=0.55, grain=True, dirt=0.45, wear=0.4, low=0.35)
    ebony = mat("Ebonised", "walnut_veneer", 1.2, (0.022, 0.014, 0.011), (0.18, 0.5), normal=0.3, coat=0.6, dirt=0.3, wear=0.9, low=0.3)
    plaster = mat("Cream plaster", "painted_plaster_wall", 2.4, (0.56, 0.41, 0.25), (0.6, 0.95), normal=0.7, dirt=0.5, stain=0.24, stain_scale=0.6)
    ceiling = mat("Ceiling plaster", "painted_plaster_wall", 3.0, (0.58, 0.46, 0.31), (0.7, 1.0), normal=0.5, dirt=0.4, stain=0.26, stain_scale=0.5)
    gilt = mat("Gilt", None, 1, (0.62, 0.38, 0.13), 0.36, metal=1.0, dirt=0.6, wear=0.4, stain=0.3, stain_scale=3)
    brass = mat("Brass", None, 1, (0.80, 0.48, 0.17), 0.24, metal=1.0, dirt=0.5, wear=0.25, stain=0.35, stain_scale=6)
    bronze = mat("Dark bronze", None, 1, (0.26, 0.14, 0.06), 0.36, metal=1.0, dirt=0.5, wear=1.2, stain=0.25, stain_scale=4)
    steel = mat("Steel", None, 1, (0.55, 0.54, 0.52), 0.3, metal=1.0, dirt=0.4)
    velvet = mat("Curtain velvet", "own_velvet", 0.5, (0.20, 0.007, 0.009), 0.9, normal=0.6, sheen=0.35, dirt=0.75, stain=0.2)
    marble = mat("Counter marble", "marble_01", 1.4, (0.05, 0.045, 0.04), (0.06, 0.28), normal=0.2, coat=0.3, dirt=0.35)
    plastic = mat("Black plastic", None, 1, (0.018, 0.018, 0.019), 0.42, dirt=0.3, stain=0.2, stain_scale=8)
    rubber = mat("Cable", None, 1, (0.012, 0.012, 0.012), 0.6, dirt=0.2, stain=0)
    gaffer = mat("Gaffer tape", None, 1, (0.022, 0.021, 0.02), 0.8, dirt=0.3, stain=0.3, stain_scale=12)
    paper = mat("Paper", None, 1, (0.72, 0.68, 0.58), 0.9, dirt=0.3, stain=0.12, stain_scale=5)
    leather = mat("Red leather", "leather_red_02", 0.7, (0.17, 0.013, 0.011), (0.3, 0.7), normal=0.9, dirt=0.5, wear=0.6)
    wire = mat("Chain", None, 1, (0.35, 0.33, 0.3), 0.4, metal=1.0, stain=0.3, stain_scale=20)
    pane = glass("Door glass", dirt=0.35, rain=True)
    case_glass = glass("Case glass", dirt=0.25)
    pic_glass = glass("Picture glass", dirt=0.04)
    alabaster = glow("Alabaster", (1.0, 0.42, 0.12), 1.5, "lit")
    dull = mat("Dull alabaster", None, 1, (0.55, 0.47, 0.36), 0.35, coat=0.3, dirt=0.6, stain=0.2, stain_scale=5)
    sconce = glow("Sconce glass", (1.0, 0.40, 0.11), 2.0, "lit")
    cove = glow("Cove tube", (1.0, 0.50, 0.19), 9.0, "lit")
    exit_red = glow("Exit sign", (1.0, 0.05, 0.02), 5.0, "night")
    if into is not None:
        into.update({k: globals()[k] for k in "terrazzo black_t red_t carpet walnut burr ebony plaster ceiling gilt brass bronze steel velvet marble plastic rubber gaffer paper leather wire pane case_glass pic_glass alabaster dull sconce cove exit_red".split()})


def pic(n, name=None, **k):
    """A picture from art/ as a surface for panel()."""
    return mat(name or n, image=ART / (n + ".png"), rough=k.pop("rough", 0.6), dirt=0.0, stain=0.1, **k)


def quad(pts, m, name="Floor"):
    return mesh(pts, [tuple(range(len(pts)))], m, name)


def ring(x0, y0, x1, y1, z0, z1, wide, m, name):
    for (cx, cy, w, d) in (((x0 + x1) / 2, y0 + wide / 2, x1 - x0, wide), ((x0 + x1) / 2, y1 - wide / 2, x1 - x0, wide), (x0 + wide / 2, (y0 + y1) / 2, wide, y1 - y0 - 2 * wide), (x1 - wide / 2, (y0 + y1) / 2, wide, y1 - y0 - 2 * wide)):
        box(cx, cy, z0, w, d, z1 - z0, m, 0.006, name)


def wall(x0, y0, x1, y1, gaps=(), dado=2.35, name="Wall", top=None):
    """Panelled wall from one point to another, room on its left hand. gaps: (from, to, head height) along it."""
    top = top or H
    a, b = Vector((x0, y0, 0)), Vector((x1, y1, 0))
    L = (b - a).length
    d = (b - a) / L
    n = Vector((-d.y, d.x, 0))
    rot = math.atan2(d.y, d.x)

    def bit(s0, s1, z0, z1, out, thick, m, bevel=0.004, nm="Panel"):
        if s1 - s0 < 0.02 or z1 - z0 < 0.005:
            return
        c = a + d * ((s0 + s1) / 2) + n * (out + thick / 2)
        return box(c.x, c.y, z0, s1 - s0, thick, z1 - z0, m, bevel, nm, rot=(0, 0, rot))
    edges = [0.0]
    for g0, g1, _ in gaps:
        edges += [g0, g1]
    edges.append(L)
    for g0, g1, head in gaps:
        bit(g0, g1, F + head, top, -0.06, 0.06, plaster, 0, "Over door")
    for s0, s1 in zip(edges[::2], edges[1::2]):
        if s1 - s0 < 0.03:
            continue
        bit(s0, s1, F, top, -0.06, 0.06, plaster, 0, name)
        bit(s0, s1, F, F + 0.17, 0, 0.032, ebony, 0.008, "Skirting")
        bit(s0, s1, F + 0.17, F + 0.185, 0, 0.026, brass, 0.004, "Skirting bead")
        count = max(1, round((s1 - s0) / 0.92))
        w = (s1 - s0) / count
        for k in range(count):
            p0, p1 = s0 + k * w, s0 + (k + 1) * w
            bit(p0, p1, F + 0.185, F + dado, 0, 0.018, walnut, 0, "Panel ground")
            for lo, hi in ((0.26, 0.86), (0.95, dado - 0.10)):
                bit(p0 + 0.075, p1 - 0.075, F + lo, F + hi, 0.018, 0.011, burr, 0.0075, "Raised panel")
                for zz in (lo - 0.012, hi):
                    bit(p0 + 0.063, p1 - 0.063, F + zz, F + zz + 0.012, 0.018, 0.016, ebony, 0.004, "Bead")
                for pp in (p0 + 0.063, p1 - 0.075):
                    bit(pp, pp + 0.012, F + lo, F + hi, 0.018, 0.016, ebony, 0.004, "Bead")
        for i, (zz, hh, o) in enumerate(((dado, 0.028, 0.045), (dado + 0.034, 0.012, 0.036), (dado + 0.052, 0.012, 0.028))):
            bit(s0, s1, F + zz, F + zz + hh, 0, o, brass if i else ebony, 0.005, "Rail")
        for i, (zz, o) in enumerate(((3.18, 0.035), (3.225, 0.06), (3.27, 0.09))):   # stepped cornice, light hidden above
            bit(s0, s1, F + zz, F + zz + 0.04, 0, o, gilt if i == 1 else plaster, 0.006, "Cornice")
    return a, d, n


def pilaster(x, y, face, tall=3.2):
    """Fluted ebony and brass, with a stepped brass capital."""
    r = {"-y": 0, "+x": math.pi / 2, "+y": math.pi, "-x": -math.pi / 2}[face]
    e = put(None, "Pilaster", (x, y, 0), (0, 0, r))
    ps = [box(0, -0.035, F, 0.30, 0.07, tall, ebony, 0.012, "Shaft")]
    for i in range(5):
        ps.append(tube([(-0.1 + i * 0.05, -0.072, F + 0.34), (-0.1 + i * 0.05, -0.072, F + tall - 0.42)], 0.014, brass, "Flute", res=3))
    ps.append(box(0, -0.05, F, 0.34, 0.10, 0.26, ebony, 0.012, "Base"))
    for k in range(4):
        ps.append(box(0, -0.045 - k * 0.008, F + tall - 0.36 + k * 0.085, 0.26 + k * 0.045, 0.09 + k * 0.016, 0.07, gilt if k % 2 == 0 else ebony, 0.008, "Capital"))
    for p in ps:
        p.parent = e


def door_pair(x, y, z, w, h, make, name, open_, use_id, label, sound_, stiff=0.0, locked=None):
    for sx in (-1, 1):
        leaf = make(x + sx * w / 2, y, z, w - 0.006, h, sx)
        door(f"{name}.{'l' if sx < 0 else 'r'}", leaf, (x + sx * w, y, z), -sx * open_, (-sx * w, 0), use_id, label, locked, sound_, stiff, f"{name}.{'r' if sx < 0 else 'l'}")


def wall_light(x, y, face, z=2.02):
    r = {"-y": 0, "+x": math.pi / 2, "+y": math.pi, "-x": -math.pi / 2}[face]
    e = put(None, "Fan light", (x, y, F + z), (0, 0, r))
    ps = []
    for k in range(7):                          # folded glass fan, each leaf set back from the last
        a = math.radians(-54 + k * 18)
        w = 0.062
        c = lambda s, q, o: (math.sin(a) * s + math.cos(a) * q, o, math.cos(a) * s - math.sin(a) * q)
        long, o = 0.30 - 0.016 * abs(k - 3), -0.085 - 0.008 * abs(k - 3)
        v = [c(0.02, -0.014, o), c(0.02, 0.014, o), c(long * 0.86, w / 2, o - 0.02), c(long, 0, o - 0.03), c(long * 0.86, -w / 2, o - 0.02)]
        v += [(p[0], p[1] + 0.008, p[2]) for p in v]
        ps.append(mesh(v, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, 5 + i, 5 + (i + 1) % 5, (i + 1) % 5) for i in range(5)], sconce, "Fan leaf"))
        ps.append(tube([c(0.0, 0, o - 0.006), c(long * 1.03, 0, o - 0.036)], 0.0035, brass, "Fan rib", res=2))
    ps.append(lathe([(0.0001, -0.30), (0.012, -0.28), (0.02, -0.2), (0.034, -0.08), (0.055, -0.01), (0.06, 0.02), (0.045, 0.035), (0.0001, 0.036)], brass, "Fan stem", 24, loc=(0, -0.075, 0)))
    ps.append(box(0, -0.02, -0.16, 0.09, 0.04, 0.28, brass, 0.01, "Back plate"))
    for p in ps:
        p.parent = e
    n = Matrix.Rotation(r, 3, "Z") @ Vector((0, -0.2, 0.14))
    light("point", (x + n.x, y + n.y, F + z + n.z), 2350, 16, "lit", 0.09)


def chandelier(x, y, big=1.0, drop=0.42, on=1):
    """Tiers of alabaster in brass hoops, the way the old photographs show them."""
    z = H - drop
    tube([(x, y, z - 0.46), (x, y, H - 0.03)], 0.011, brass, "Rod", res=3)
    lathe([(0.0001, -0.05), (0.05, -0.045), (0.085, -0.02), (0.09, 0.0)], brass, "Rose", 32, loc=(x, y, H - 0.004))
    for r, z0, h in ((0.40, -0.10, 0.13), (0.29, -0.23, 0.12), (0.18, -0.35, 0.115), (0.085, -0.45, 0.095)):
        r *= big
        lathe([(r * 0.86, z0), (r * 0.97, z0 + 0.012), (r, z0 + 0.03), (r, z0 + h - 0.012), (r * 0.96, z0 + h - 0.012)], alabaster if on else dull, "Tier", 48, loc=(x, y, z))
        for q in (0.0, h - 0.004):
            lathe([(r * 0.99, z0 + q - 0.008), (r + 0.012, z0 + q - 0.007), (r + 0.014, z0 + q + 0.007), (r * 0.99, z0 + q + 0.008)], brass, "Hoop", 48, loc=(x, y, z))
        for a in range(0, 360, 45):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            tube([(x + c * (r + 0.008), y + s * (r + 0.008), z + z0), (x + c * (r + 0.008), y + s * (r + 0.008), z + z0 + h)], 0.0035, brass, "Strap", res=1)
        lathe([(0.0001, -0.014), (0.022, -0.012), (0.026, 0.0), (0.022, 0.012), (0.0001, 0.014)], brass, "Hub", 16, loc=(x, y, z + z0 + h - 0.004))
        for a in (22.5, 112.5, 202.5, 292.5):                    # four arms from the rod carry each hoop
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            tube([(x + c * 0.015, y + s * 0.015, z + z0 + h - 0.004), (x + c * (r + 0.004), y + s * (r + 0.004), z + z0 + h - 0.004)], 0.0048, brass, "Arm", res=2)
    lathe([(0.0001, -0.50), (0.012, -0.49), (0.022, -0.47), (0.03, -0.45)], brass, "Finial", 20, loc=(x, y, z))
    if on:
        light("point", (x, y, z - 0.62 * big), 2450, 95 * big, "lit", 0.16)


def street_leaf(x, y, z, w, h, sx):
    ps = []
    hinge_side = sx
    ps.append(box(x - w / 2 + 0.065, y, z + 0.012, 0.13, 0.05, h - 0.02, burr, 0.006, "Stile"))
    ps.append(box(x + w / 2 - 0.065, y, z + 0.012, 0.13, 0.05, h - 0.02, burr, 0.006, "Stile"))
    ps.append(box(x, y, z + 0.012, w - 0.258, 0.05, 0.40, burr, 0.006, "Bottom rail"))
    ps.append(box(x, y, z + h - 0.158, w - 0.258, 0.05, 0.15, burr, 0.006, "Top rail"))
    ps.append(box(x, y, z + 0.41, w - 0.25, 0.008, h - 0.565, pane, 0, "Pane"))
    for f in (-1, 1):
        for zz in (0.412, h - 0.172):
            ps.append(box(x, y + f * 0.018, z + zz, w - 0.258, 0.018, 0.014, brass, 0.004, "Bead"))
        for q in (-1, 1):
            ps.append(box(x + q * (w / 2 - 0.137), y + f * 0.018, z + 0.412, 0.014, 0.018, h - 0.57, brass, 0.004, "Bead"))
        ps.append(box(x, y + f * 0.0275, z + 0.03, w - 0.05, 0.004, 0.25, brass, 0.0015, "Kick plate"))
        for q in (-1, 1):
            for u in (0.05, 0.255):
                ps.append(lathe([(0.0001, 0.003), (0.004, 0.0025), (0.006, 0)], brass, "Screw", 10, loc=(x + q * (w / 2 - 0.045), y + f * 0.0295, z + u), rot=(-f * math.pi / 2, 0, 0)))
    # push bar inside, long pull outside
    for q in (-1, 1):
        ps.append(tube([(x + q * (w / 2 - 0.08), y + 0.02, z + 1.02), (x + q * (w / 2 - 0.08), y + 0.075, z + 1.02)], 0.013, brass, "Bar arm", res=4))
    ps.append(tube([(x - w / 2 + 0.05, y + 0.075, z + 1.02), (x + w / 2 - 0.05, y + 0.075, z + 1.02)], 0.0165, brass, "Push bar", res=6))
    hx = x - hinge_side * (w / 2 - 0.065)
    ps.append(tube([(hx, y - 0.02, z + 0.86), (hx, y - 0.085, z + 0.88), (hx, y - 0.10, z + 0.93), (hx, y - 0.10, z + 1.27), (hx, y - 0.085, z + 1.32), (hx, y - 0.02, z + 1.34)], 0.014, brass, "Pull", res=5))
    for zz in (0.18, h - 0.3):
        ps.append(tube([(x + hinge_side * w / 2, y + 0.028, z + zz), (x + hinge_side * w / 2, y + 0.028, z + zz + 0.11)], 0.009, brass, "Hinge", res=4))
    return ps


def drape(x0, x1, y, z0, z1, depth, folds, m, name, gather_=None, seed=1):
    """Hanging cloth. gather_=(height, x, pull): tied back toward x at that height."""
    r = random.Random(seed)
    N, M = folds * 14, 46
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    v = []
    for j in range(M + 1):
        t = j / M
        zz = z1 + (z0 - z1) * t
        for i in range(N + 1):
            u = i / N
            x = x0 + (x1 - x0) * u
            w = depth
            if gather_:
                gh, gx, pull = gather_
                k = math.exp(-((zz - gh) / 0.34) ** 2) if zz > gh else 0.42 + 0.58 * math.exp(-((zz - gh) / 0.5) ** 2)
                k *= pull
                x = x + (gx - x) * k
                w = depth * (1 - 0.45 * k)
            a = u * folds * 2 * math.pi + 0.5 * math.sin(t * 2.1 + ph[0]) + 0.6 * math.sin(u * 9 + ph[1])
            yy = w * (math.sin(a) + 0.22 * math.sin(2 * a + ph[2] + t)) * (0.55 + 0.45 * min(1, t * 3)) + 0.012 * math.sin(u * 23 + t * 5 + ph[3])
            v.append((x + 0.35 * w * math.cos(a), y + yy, zz + (0.012 * math.sin(a + 1) if j == M else 0)))
    W = N + 1
    f = [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(M) for i in range(N)]
    o = mesh(v, f, m, name, smooth=180)
    s = o.modifiers.new("Thick", "SOLIDIFY")
    s.thickness = 0.004
    return o


def tieback(x, y, z, side, wall=None):
    """A gilt cord round a curtain. wall: where the wall is behind it, for the hook the cord hangs from."""
    front = [(x + side * 0.16 * math.cos(a), y - 0.10 * math.sin(a) - 0.01, z - 0.05 * math.sin(a)) for a in np.linspace(0, math.pi, 22)]
    hook = (x - side * 0.185, (wall if wall is not None else y + 0.12) - 0.045, z + 0.022)
    pts = [hook, (x + side * 0.02, y + 0.118, z + 0.016), (x + side * 0.14, y + 0.075, z + 0.008)] + front + [(x - side * 0.170, y + 0.05, z + 0.010), hook]
    for d in (0, 0.017):
        tube([(p[0], p[1] - d * 0.3, p[2] - d) for p in pts], 0.0105, gilt, "Cord", res=3)
    if wall is not None:
        lathe([(0.0001, 0.010), (0.012, 0.009), (0.026, 0.005), (0.030, 0.0)], brass, "Cord rose", 28, loc=(hook[0], wall, hook[2] - 0.012), rot=(math.pi / 2, 0, 0))
        tube([(hook[0], wall, hook[2] - 0.012), (hook[0], wall - 0.052, hook[2] - 0.014), (hook[0], wall - 0.066, hook[2] - 0.004), (hook[0], wall - 0.068, hook[2] + 0.018)], 0.0055, brass, "Cord hook", res=4)
    # the tassel: a bound head, then a skirt of twisted threads
    tx, ty, tz = x - side * 0.05, y - 0.108, z - 0.062
    lathe([(0.0001, 0.006), (0.009, 0.004), (0.017, -0.006), (0.0205, -0.020), (0.0165, -0.033), (0.0135, -0.038), (0.0155, -0.042), (0.0135, -0.046)], gilt, "Tassel", 20, loc=(tx, ty, tz))
    n = 36; rows = [(0.0135, -0.044), (0.019, -0.060), (0.0225, -0.100), (0.0255, -0.165)]; v = []
    for j, (r_, h_) in enumerate(rows):
        for k in range(n):
            a = 2 * math.pi * (k + j * 0.6) / n; q = r_ * (1.0 if k % 2 else 0.86); v.append((tx + q * math.cos(a), ty + q * math.sin(a), tz + h_ - (0.006 * ((k * 7) % 5) / 5 if j == 3 else 0)))
    mesh(v, [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(3) for k in range(n)] + [tuple(3 * n + k for k in range(n))], gilt, "Tassel skirt", smooth=60)


def porthole_leaf(x, y, z, w, h, sx):
    R, cz = 0.17, z + 1.52
    N = 40
    ps = []
    outer = [(-w / 2, 0.008), (w / 2, 0.008), (w / 2, h - 0.01), (-w / 2, h - 0.01)]
    for f, off in ((-1, -0.024), (1, 0.024)):      # each face is a plate with a round hole
        ringv = [(x + R * math.cos(a), y + off, cz + R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, N, endpoint=False)]
        rim = []
        for a in np.linspace(0, 2 * math.pi, N, endpoint=False):
            c, s = math.cos(a), math.sin(a)
            k = min((w / 2) / max(abs(c), 1e-6), ((z + h - 0.01 - cz) if s > 0 else (cz - z - 0.008)) / max(abs(s), 1e-6))
            rim.append((x + c * k, y + off, cz + s * k))
        q = [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)]
        corners = []
        o = mesh(ringv + rim, q if f > 0 else [t[::-1] for t in q], leather, "Padding")
        ps.append(o)
        for u, zz in [(cx_, cz_) for cx_ in np.arange(-w / 2 + 0.11, w / 2 - 0.05, 0.145) for cz_ in np.arange(0.42, h - 0.1, 0.16)]:
            if math.hypot(u, z + zz - cz) < R + 0.05:
                continue
            ps.append(lathe([(0.0001, 0.006), (0.006, 0.005), (0.0095, 0.0)], brass, "Stud", 10, loc=(x + u, y + off * 1.02, z + zz), rot=(-f * math.pi / 2, 0, 0)))
        ps.append(lathe([(R - 0.012, 0.0), (R - 0.01, 0.012), (R + 0.012, 0.016), (R + 0.034, 0.006), (R + 0.036, 0.0)], brass, "Porthole", 48, loc=(x, y + off, cz), rot=(-f * math.pi / 2, 0, 0)))
        ps.append(box(x, y + off * 1.12, z + 0.015, w - 0.02, 0.004, 0.30, brass, 0.0015, "Kick plate"))
        ps.append(box(x - sx * (w / 2 - 0.085), y + off * 1.12, z + 0.95, 0.085, 0.004, 0.32, brass, 0.002, "Push plate"))
    ps.append(lathe([(R, -0.022), (R, 0.022)], ebony, "Porthole lining", 48, loc=(x, y, cz), rot=(math.pi / 2, 0, 0)))
    ps.append(lathe([(0.0001, 0.002), (R, 0.002)], pane, "Porthole glass", 40, loc=(x, y, cz), rot=(math.pi / 2, 0, 0)))
    for q in (-1, 1):
        ps.append(box(x + q * (w / 2 - 0.004), y, z + 0.008, 0.008, 0.048, h - 0.018, ebony, 0.002, "Edge"))
    ps.append(box(x, y, z + h - 0.014, w, 0.048, 0.006, ebony, 0.001, "Edge"))
    return ps


def flush_leaf(x, y, z, w, h, along, knob_side, m=None):
    """A solid door in a wall. along: unit (x, y) of the leaf from the hinge. Faces both ways."""
    ps, m = [], m or burr
    r = math.atan2(along[1], along[0])
    e = Matrix.Translation((x, y, z)) @ Matrix.Rotation(r, 4, "Z")
    def add(o):
        o.matrix_world = e @ o.matrix_world
        ps.append(o)
    C.view_layer.update()
    parts_ = [box(w / 2, 0, 0.008, w, 0.044, h - 0.012, m, 0.004, "Leaf")]
    for f in (-1, 1):
        for lo, hi in ((0.16, 0.78), (0.92, h - 0.16)):
            parts_.append(box(w / 2, f * 0.022, lo, w - 0.26, 0.012, hi - lo, m, 0.006, "Leaf panel"))
            for zz in (lo - 0.014, hi + 0.002):
                parts_.append(box(w / 2, f * 0.023, zz, w - 0.23, 0.016, 0.012, ebony, 0.004, "Bead"))
            for xx in (0.121, w - 0.121):
                parts_.append(box(xx, f * 0.023, lo - 0.014, 0.012, 0.016, hi - lo + 0.028, ebony, 0.004, "Bead"))
        parts_.append(box(w - 0.065, f * 0.024, 0.93, 0.05, 0.006, 0.22, brass, 0.002, "Lock plate"))
        parts_.append(lathe([(0.0001, 0.062), (0.018, 0.06), (0.026, 0.05), (0.027, 0.04), (0.018, 0.028), (0.0095, 0.02), (0.0095, 0.0), (0.021, 0.0)], brass, "Knob", 28, loc=(w - 0.065, f * 0.026, 1.07), rot=(-f * math.pi / 2, 0, 0)))
        parts_.append(box(w - 0.065, f * 0.0285, 0.965, 0.005, 0.002, 0.016, plastic, 0.0005, "Keyhole"))
    C.view_layer.update()
    for o in parts_:
        add(o)
    return ps


def frame(cx, cy, w, h, across):
    """Ebony architrave with a brass line round an opening."""
    for q in (-1, 1):
        px, py = (cx, cy + q * (w / 2 + 0.05)) if across == "y" else (cx + q * (w / 2 + 0.05), cy)
        box(px, py, F, 0.15 if across == "y" else 0.11, 0.11 if across == "y" else 0.15, h + 0.1, ebony, 0.01, "Architrave")
    box(cx, cy, F + h, 0.15 if across == "y" else w + 0.21, w + 0.21 if across == "y" else 0.15, 0.11, ebony, 0.01, "Architrave")


