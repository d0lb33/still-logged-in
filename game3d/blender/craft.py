"""How things are really put together: sheet metal with folded edges, mitred mouldings, slotted screws, louvres, velvet rope, veneered walls.
    from craft import *        after `from kit import *`
Places are given as a corner o and three directions u, v, n (n points at whoever is looking). Surfaces come from art_craft.py."""
from kit import *  # noqa: F401,F403

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def near(g, lines_):
    """How far this place is, on the plan, from the nearest of some walked lines."""
    x, y, _ = g.split(); best = None
    for l in lines_:
        for (ax, ay), (bx, by) in zip(l, l[1:]):
            dx, dy = bx - ax, by - ay; px, py = g.sub(x, ax), g.sub(y, ay)
            t = g.m("MULTIPLY", g.add(g.mul(px, dx), g.mul(py, dy)), 1 / (dx * dx + dy * dy), clamp=True)
            d = g.m("SQRT", g.add(g.m("POWER", g.sub(px, g.mul(t, dx)), 2), g.m("POWER", g.sub(py, g.mul(t, dy)), 2)))
            best = d if best is None else g.min(best, d)
    return best


def metals(floor=None):
    """The room's own names for its metals and stones, but with a surface: call it before deco.dress(), which then keeps these."""
    mat("Brass", "own_brass", 0.8, (0.74, 0.43, 0.15), (0.02, 0.95), metal=1.0, normal=1.0, dirt=0.55, wear=0.25, stain=0.2, stain_scale=4)
    mat("Dark bronze", "own_brass", 0.8, (0.24, 0.13, 0.055), (0.10, 1.0), metal=1.0, normal=1.0, dirt=0.5, wear=1.2, stain=0.25, stain_scale=4)
    mat("Gilt", "own_brass", 1.1, (0.58, 0.35, 0.12), (0.12, 1.0), metal=1.0, normal=1.0, dirt=0.6, wear=0.4, stain=0.3, stain_scale=3)
    mat("Steel", "own_enamel", 0.7, (0.56, 0.56, 0.56), (0.02, 0.9), metal=1.0, normal=0.7, dirt=0.2, stain=0.06, stain_scale=4)
    mat("Counter marble", "own_marble_black", 1.6, (0.034, 0.030, 0.027), (0.0, 1.0), normal=1.0, coat=0.35, dirt=0.3, stain=0.1)
    mat("Terrazzo", "own_terrazzo", 1.2, (0.33, 0.265, 0.20), (0.0, 0.55), normal=0.3, coat=0.4, mirror=1.0, dirt=0.45, stain=0.12, stain_scale=0.6, paint=floor)
    mat("Black terrazzo", "own_terrazzo_black", 1.2, (0.030, 0.028, 0.028), (0.0, 0.55), normal=0.3, coat=0.4, mirror=1.0, dirt=0.3, stain=0.1, paint=floor)
    mat("Oxblood terrazzo", "own_terrazzo_red", 1.2, (0.155, 0.030, 0.024), (0.0, 0.55), normal=0.3, coat=0.4, mirror=1.0, dirt=0.3, stain=0.1, paint=floor)


def join(objs, name="Joined"):
    """Several plain meshes as one, so that a hundred screws are one thing."""
    vs, fs, ms, mats = [], [], [], []
    for v, f, m in objs:
        if m not in mats:
            mats.append(m)
        n = len(vs); vs += v; fs += [tuple(i + n for i in q) for q in f]; ms += [mats.index(m)] * len(f)
    d = bpy.data.meshes.new(name); d.from_pydata([tuple(v) for v in vs], [], fs)
    for m in mats:
        d.materials.append(m)
    d.polygons.foreach_set("material_index", ms); d.update(); d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(38))
    return put(d, name)


def basis(n):
    n = Vector(n).normalized(); u = (Z if abs(n.z) < 0.9 else Y).cross(n).normalized()
    return u, n.cross(u), n


def screws(spots, r, m, dark, name="Screws", seed=1, dome=0.45):
    """Slotted round-head screws. spots: [(place, normal)]. No two slots stand alike."""
    g, parts = random.Random(seed), []
    for p, n in spots:
        u, v, n = basis(n); p = Vector(p); a0 = g.uniform(0, math.pi); K = 12
        vs = [p + (u * math.cos(a) + v * math.sin(a)) * r * q + n * r * h for q, h in ((1, 0), (0.93, dome * 0.55), (0.62, dome * 0.93)) for a in np.linspace(0, 2 * math.pi, K, endpoint=False)] + [p + n * r * dome]
        fs = [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for j in range(2) for i in range(K)] + [(2 * K + i, 2 * K + (i + 1) % K, 3 * K) for i in range(K)]
        parts.append((vs, fs, m))
        s, t = u * math.cos(a0) + v * math.sin(a0), v * math.cos(a0) - u * math.sin(a0)
        q = [p + s * a * r * 0.84 + t * b * r * 0.12 + n * r * (dome * h + 0.03) for a, h in ((-1, 0.62), (0, 1.0), (1, 0.62)) for b in (-1, 1)]
        parts.append((q, [(0, 2, 3, 1), (2, 4, 5, 3)] if (q[2] - q[0]).cross(q[1] - q[0]).dot(n) > 0 else [(0, 1, 3, 2), (2, 3, 5, 4)], dark))
    return join(parts, name)


def outline(w, h, r, k=6):
    """A rectangle with round corners, about its middle, anticlockwise."""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4); p = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        p += [(cx + r * math.cos(math.radians(a + 90 * i / k)), cy + r * math.sin(math.radians(a + 90 * i / k))) for i in range(k + 1)]
    return p


def pan(c, u, v, w, h, m, r=0.02, lift=0.006, fold=0.004, wave=0.0, seed=1, name="Pan", rings=6, dish=0.0, k=6):
    """A pressed sheet: round corners, folded edge, and across it the slight waves no sheet of metal is without. c: its middle, on the surface it is fixed to."""
    u, v = Vector(u), Vector(v); n = u.cross(v); c = Vector(c); g = random.Random(seed)
    # Extra points on the long sides, so that the waves have something to stand on.
    base = outline(w, h, r, k); long = []
    for a, b in zip(base, base[1:] + base[:1]):
        s = max(1, int(math.dist(a, b) / 0.09)); long += [(a[0] + (b[0] - a[0]) * i / s, a[1] + (b[1] - a[1]) * i / s) for i in range(s)]
    N = len(long); ph = [(g.uniform(2, 6), g.uniform(2, 6), g.uniform(0, 6.3), g.uniform(0.4, 1)) for _ in range(5)]

    def out(x, y):
        e = min(1.0, max(0.0, min(w / 2 - abs(x), h / 2 - abs(y)) / 0.06)); e = e * e * (3 - 2 * e)
        return e * (wave * sum(q * math.sin(a * x * 2 + b * y * 2 + f) for a, b, f, q in ph) / 2.5 + dish * (1 - (2 * x / w) ** 2) * (1 - (2 * y / h) ** 2))

    def ring_(inset, z):
        kx, ky = 1 - 2 * inset / w, 1 - 2 * inset / h
        return [c + u * x * kx + v * y * ky + n * z for x, y in long]
    vs = ring_(0, -0.001) + ring_(0, lift - fold) + ring_(fold * 0.3, lift - fold * 0.3) + ring_(fold, lift)
    for q in np.linspace(0.12, 0.88, rings):
        vs += [c + u * x * (1 - q) + v * y * (1 - q) + n * (lift + out(x * (1 - q), y * (1 - q))) for x, y in long]
    vs.append(c + n * (lift + out(0, 0))); R = (len(vs) - 1) // N
    fs = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(R - 1) for i in range(N)] + [((R - 1) * N + i, (R - 1) * N + (i + 1) % N, R * N) for i in range(N)]
    return mesh(vs, fs, m, name, smooth=60)


def mould(c, u, v, w, h, profile, m, name="Moulding", smooth=30, hold=None):
    """A moulding mitred round a w by h rectangle about c. profile: (inward, forward) from the outer edge."""
    u, v = Vector(u), Vector(v); n = u.cross(v); c = Vector(c); K = len(profile); vs = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        vs += [c + u * sx * (w / 2 - i) + v * sy * (h / 2 - i) + n * f for i, f in profile]
    fs = [(a * K + j, b * K + j, b * K + j + 1, a * K + j + 1) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)) for j in range(K - 1)]
    return mesh(vs, fs, m, name, smooth=smooth)


BOLECTION = [(0.0, 0.0), (0.0, 0.009), (0.003, 0.0125), (0.008, 0.0135), (0.012, 0.0115), (0.014, 0.0085), (0.018, 0.0080), (0.024, 0.0045), (0.026, 0.0045), (0.026, -0.002)]
BEAD = [(0.0, 0.0), (0.0, 0.003), (0.0018, 0.0055), (0.005, 0.0066), (0.0082, 0.0055), (0.010, 0.003), (0.010, 0.0)]


def louvres(c, u, v, w, count, pitch, m, dark, name="Louvres", lip=0.008, k=8):
    """Slots pressed out of a sheet, open below. c: the middle of the lowest."""
    u, v = Vector(u), Vector(v); n = u.cross(v); parts = []
    for j in range(count):
        o = Vector(c) + v * j * pitch; vs = []
        for i in range(k + 1):
            x = -w / 2 + w * i / k; b = math.sin(math.pi * min(1, max(0, min(i, k - i) / 1.6)) / 2)
            vs += [o + u * x + v * 0.013 + n * 0.0004, o + u * x + v * 0.006 + n * (0.0006 + lip * 0.75 * b), o + u * x + n * (0.0006 + lip * b), o + u * x - v * 0.0012 + n * (0.0004 + lip * 0.86 * b)]
        parts.append((vs, [(i * 4 + q, (i + 1) * 4 + q, (i + 1) * 4 + q + 1, i * 4 + q + 1)[::-1] for i in range(k) for q in range(3)], m))
        parts.append(([o + u * a * (w / 2 - 0.004) + v * b + n * 0.0006 for a, b in ((-1, -0.0015), (1, -0.0015), (1, 0.004), (-1, 0.004))], [(0, 1, 2, 3)], dark))
    return join(parts, name)


def limb(pts, rs, m, sides=12, name="Limb", smooth=60, caps=True, squash=1.0):
    """A round bar through points, as thick as rs says at each."""
    pts = [Vector(p) for p in pts]; rs = [rs] * len(pts) if isinstance(rs, (int, float)) else rs; v, f = [], []
    t = (pts[1] - pts[0]).normalized(); side = t.cross(Z if abs(t.z) < 0.9 else X).normalized()
    for i, p in enumerate(pts):
        a = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; a = a.normalized() if a.length > 1e-9 else t
        side = (side - a * side.dot(a)).normalized(); up = a.cross(side)
        v += [p + (side * math.cos(b) + up * math.sin(b) * squash) * rs[i] for b in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    f = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(len(pts) - 1) for k in range(sides)]
    if caps:
        f += [tuple(range(sides))[::-1], tuple((len(pts) - 1) * sides + k for k in range(sides))]
    return mesh(v, f, m, name, smooth=smooth)


def turned(p, n, profile, m, sides=24, name="Turned", smooth=40):
    """A lathe job standing at p along n."""
    q = Vector((0, 0, 1)).rotation_difference(Vector(n)).to_euler()
    return lathe(profile, m, name, sides, smooth, loc=tuple(p), rot=tuple(q))


# ---------------------------------------------------------------- a rope between two posts
def rope(a, b, sag, r, m, ends, seed=1, name="Rope"):
    """Velvet over cord, hanging as a heavy thing hangs, hooked into a ring at each end."""
    a, b, g = Vector(a), Vector(b), random.Random(seed); flat = Vector((b.x - a.x, b.y - a.y, 0)); L = flat.length; way = flat / L
    k = 1.0
    for _ in range(60):                                                          # a true chain curve with this much sag
        s = (math.cosh(L / 2 * k) - 1) / k; k *= (sag / s) ** 0.7
    c = lambda t: a + flat * t + Z * ((b.z - a.z) * t + (math.cosh((t - 0.5) * L * k) - math.cosh(L / 2 * k)) / k)
    ps = []
    for e, sg in ((0.0, 1), (1.0, -1)):
        p, q = c(e), c(e + sg * 0.09); d = (q - p).normalized()
        o = Vector(p) + d * 0.016                                                # the hook, its eye, and a brass cup that holds the velvet
        ps.append(limb([o + d * 0.012 * math.cos(w) * 1.5 + Z * 0.013 * math.sin(w) for w in np.linspace(-2.3, 2.6, 15)], 0.0034, ends, 8, "Snap hook"))
        ps.append(turned(o + d * 0.018, d, [(0.0001, 0), (0.006, 0.001), (0.0075, 0.006), (0.005, 0.010), (0.006, 0.013), (0.0125, 0.016), (r * 0.98, 0.021), (r * 1.10, 0.027), (r * 1.13, 0.032), (r * 1.07, 0.036), (r * 1.08, 0.058), (r * 1.14, 0.061), (r * 1.14, 0.066), (r * 1.02, 0.070)], ends, 24, "Rope cup"))
    t0 = 0.098 / (L * (1 + 2.7 * (sag / L) ** 2)); n = 64; pts, rs = [], []
    wob = [g.uniform(0, 6.3) for _ in range(4)]
    for i in range(n + 1):
        t = t0 + (1 - 2 * t0) * i / n; p = c(t); e = math.sin(math.pi * t)
        pts.append(p + Z * 0.0016 * e * math.sin(t * 41 + wob[0]) + Vector((-way.y, way.x, 0)) * (0.006 * e * math.sin(t * 5 + wob[1]) + 0.0012 * math.sin(t * 57 + wob[2])))
        rs.append(r * (1 + 0.035 * math.sin(t * 33 + wob[2]) + 0.03 * math.sin(t * 71 + wob[3]) + 0.10 * math.exp(-min(i, n - i) / 1.5) * -1))
    ps.append(limb(pts, rs, m, 16, name, 180, False))
    return ps


# ---------------------------------------------------------------- walls
def veneer(o, u, v, n, w, h, m, tile, seed, margin=0.030, rise=0.010, lift=0.004):
    """A raised and fielded panel in book-matched veneer: the figure opens left and right from a joint down its middle."""
    g = random.Random(seed); c = Vector(o); a0, b0 = g.uniform(0, 1), g.uniform(0, 1); up = g.choice((-1, 1))
    q = [(0, 0), (0, lift), (0.002, lift + 0.0012), (margin, lift + rise * 0.8), (margin + 0.0015, lift + rise)]; vs, uv = [], []
    for i, f in q:
        for x, y in ((-w / 2 + i, -h / 2 + i), (0, -h / 2 + i), (w / 2 - i, -h / 2 + i), (w / 2 - i, h / 2 - i), (0, h / 2 - i), (-w / 2 + i, h / 2 - i)):
            vs.append(c + u * x + v * y + n * f); uv.append((x, y))
    fs = [(j * 6 + i, j * 6 + (i + 1) % 6, (j + 1) * 6 + (i + 1) % 6, (j + 1) * 6 + i) for j in range(len(q) - 1) for i in range(6)]
    e = (len(q) - 1) * 6; fs += [(e, e + 1, e + 4, e + 5), (e + 1, e + 2, e + 3, e + 4)]
    p = mesh(vs, fs, m, "Raised panel", smooth=25); lay = p.data.uv_layers.new(name="Tile")
    for l in p.data.loops:
        x, y = uv[l.vertex_index]; lay.data[l.index].uv = (a0 + abs(x) / tile, b0 + up * y / tile)
    p["own"] = True
    return p


def screwed_plate(c, u, v, w, h, m, dark, r=0.004, name="Plate", thick=0.003, at=0.012, seed=1, screw=0.0042, wave=0.0):
    """A metal plate with a screw in every corner, and between them if it is long."""
    u, v = Vector(u), Vector(v); n = u.cross(v); c = Vector(c)
    ps = [pan(c, u, v, w, h, m, r, thick, min(0.0012, thick * 0.45), wave, seed, name, 3 if wave else 1, k=3)]
    xs = np.linspace(-w / 2 + at, w / 2 - at, max(2, round(w / 0.28) + 1)); ys = np.linspace(-h / 2 + at, h / 2 - at, max(2, round(h / 0.28) + 1))
    spots = [(x, y) for x in xs for y in ys if x in (xs[0], xs[-1]) or y in (ys[0], ys[-1])]
    ps.append(screws([(c + u * x + v * y + n * thick, n) for x, y in spots], screw, m, dark, name + " screws", seed))
    return ps


def panelled(D_, x0, y0, x1, y1, gaps=(), dado=2.35, top=None, figure=None, frame_=None, seed=0):
    """deco.wall, joined the way a joiner would: stiles and rails of straight timber, moulding mitred round each opening, a veneered panel in it. D_ is deco."""
    F, top = D_.F, top or D_.H; a, b = Vector((x0, y0, 0)), Vector((x1, y1, 0)); L = (b - a).length; d = (b - a) / L; n = Vector((-d.y, d.x, 0)); rot = math.atan2(d.y, d.x)
    figure, frame_ = figure or D_.burr, frame_ or D_.walnut; u = -d                                         # seen from the room, right is the other way along
    at = lambda s, z, o=0.0: a + d * s + n * o + Z * z

    def bit(s0, s1, z0, z1, out, thick, m, bevel=0.004, nm="Panel"):
        if s1 - s0 < 0.02 or z1 - z0 < 0.005:
            return
        c = a + d * ((s0 + s1) / 2) + n * (out + thick / 2)
        return box(c.x, c.y, z0, s1 - s0, thick, z1 - z0, m, bevel, nm, rot=(0, 0, rot))

    def run(s0, s1, profile, m, nm):
        """A moulding along the wall. profile: (forward, height), from below."""
        K = len(profile); vs = [at(s, z, o) for s in (s0, s1) for o, z in profile]
        fs = [(j, j + 1, K + j + 1, K + j) for j in range(K - 1)] + [tuple(range(K)), tuple(range(K, 2 * K))[::-1]]
        mesh(vs, fs, m, nm, smooth=32)
    edges = [0.0]
    for g0, g1, _ in gaps:
        edges += [g0, g1]
    edges.append(L)
    for g0, g1, head in gaps:
        bit(g0, g1, F + head, top, -0.06, 0.06, D_.plaster, 0, "Over door")
    for s0, s1 in zip(edges[::2], edges[1::2]):
        if s1 - s0 < 0.03:
            continue
        bit(s0, s1, F, top, -0.06, 0.06, D_.plaster, 0, "Wall")
        run(s0, s1, [(0, F), (0.030, F), (0.032, F + 0.003), (0.032, F + 0.128), (0.029, F + 0.134), (0.029, F + 0.140), (0.024, F + 0.150), (0.017, F + 0.158), (0.015, F + 0.168), (0, F + 0.169)], D_.ebony, "Skirting")
        run(s0, s1, [(0, F + 0.169), (0.024, F + 0.170), (0.0265, F + 0.1735), (0.0265, F + 0.1815), (0.024, F + 0.185), (0, F + 0.186)], D_.brass, "Skirting bead")
        count = max(1, round((s1 - s0) / 0.92)); w = (s1 - s0) / count; rows = ((0.26, 0.86), (0.95, dado - 0.10)); st = 0.063
        if w < 0.24:                                                     # too narrow for a panel: plain timber
            bit(s0, s1, F + 0.185, F + dado, 0, 0.018, frame_, 0, "Panel ground"); continue_ = True
        else:
            continue_ = False
            bit(s0, s1, F + 0.185, F + dado, 0, 0.010, frame_, 0, "Panel ground")
            for k in range(count + 1):                                   # stiles run right up; rails are let in between them
                x = s0 + k * w; l, r = (x if k == 0 else x - st + 0.0004), (x if k == count else x + st - 0.0004)
                bit(l, r, F + 0.185, F + dado, 0.010, 0.0082, frame_, 0.0008, "Stile")
            for k in range(count):
                p0, p1 = s0 + k * w + st, s0 + (k + 1) * w - st
                for lo, hi in ((0.185, rows[0][0] - 0.012), (rows[0][1] + 0.012, rows[1][0] - 0.012), (rows[1][1] + 0.012, dado)):
                    bit(p0, p1, F + lo, F + hi, 0.010, 0.0078, frame_, 0.0008, "Rail between")
                for j, (lo, hi) in enumerate(rows):
                    c = at((p0 + p1) / 2, F + (lo + hi) / 2, 0.018); mould(c, u, Z, p1 - p0 + 0.002, hi - lo + 0.024, BOLECTION, D_.ebony)
                    veneer(at((p0 + p1) / 2, F + (lo + hi) / 2, 0.0101), u, Z, n, p1 - p0 - 0.036, hi - lo - 0.014, figure, 1.5, f"{x0} {y0} {s0:.2f} {k} {seed}")
        run(s0, s1, [(0, F + dado - 0.012), (0.020, F + dado - 0.010), (0.026, F + dado - 0.002), (0.041, F + dado + 0.004), (0.045, F + dado + 0.010), (0.045, F + dado + 0.022), (0.041, F + dado + 0.028), (0, F + dado + 0.030)], D_.ebony, "Rail")
        for i, (zz, o) in enumerate(((dado + 0.034, 0.036), (dado + 0.052, 0.028))):
            run(s0, s1, [(0, F + zz), (o - 0.003, F + zz), (o, F + zz + 0.003), (o, F + zz + 0.009), (o - 0.003, F + zz + 0.012), (0, F + zz + 0.012)], D_.brass, "Rail")
        for i, (zz, o) in enumerate(((3.18, 0.035), (3.225, 0.06), (3.27, 0.09))):
            bit(s0, s1, F + zz, F + zz + 0.04, 0, o, D_.gilt if i == 1 else D_.plaster, 0.006, "Cornice")
    return a, d, n


def leaf(D_, x, y, z, w, h, along, m, dark, plate=True, figure=None):
    """deco.flush_leaf: the same door with the same knob in the same place, but framed, mitred, hinged and screwed."""
    ps, r = [], math.atan2(along[1], along[0]); e = Matrix.Translation((x, y, z)) @ Matrix.Rotation(r, 4, "Z")
    ps.append(box(w / 2, 0, 0.008, w, 0.030, h - 0.012, m, 0.002, "Leaf"))
    rows = ((0.33 if plate else 0.16, 0.86), (1.24, h - 0.16)); st = 0.125; spots = []
    for f in (-1, 1):
        u, n = X * -f, Y * f; fr = 0.0145; at = lambda q, zz, o=0.0: Vector((q, f * (fr + o), zz))
        for lo, hi, a, b in [(0.008, h - 0.004, 0.0, st), (0.008, h - 0.004, w - st, w)] + [(p, q, st + 0.0005, w - st - 0.0005) for p, q in ((0.008, rows[0][0]), (rows[0][1], rows[1][0]), (rows[1][1], h - 0.004))]:
            ps.append(pan(at((a + b) / 2, (lo + hi) / 2), u, Z, b - a, hi - lo, m, 0.0015, 0.0075, 0.0015, 0, 1, "Door frame", 1, k=2))
        for lo, hi in rows:
            ps.append(mould(at(w / 2, (lo + hi) / 2, 0.0035), u, Z, w - 2 * st + 0.012, hi - lo + 0.012, BOLECTION, m))
            if figure:
                ps.append(veneer(at(w / 2, (lo + hi) / 2), u, Z, n, w - 2 * st - 0.030, hi - lo - 0.030, figure, 1.5, f"{x} {y} {lo} {f}", 0.026, 0.006, 0.002))
            else:
                ps.append(pan(at(w / 2, (lo + hi) / 2), u, Z, w - 2 * st - 0.075, hi - lo - 0.075, m, 0.002, 0.0065, 0.004, 0, 1, "Door panel", 1, k=2))
        s = fr + 0.0075
        ps += screwed_plate(Vector((w - 0.065, f * s, 1.04)), u, Z, 0.055, 0.24, D_.brass, dark, 0.006, "Lock plate", 0.003, 0.011, f + 3)
        ps.append(turned(Vector((w - 0.065, f * (s + 0.002), 1.07)), n, [(0.0215, 0.0), (0.0215, 0.003), (0.0175, 0.006), (0.0105, 0.009), (0.0095, 0.020), (0.0115, 0.025), (0.0185, 0.029), (0.0255, 0.037), (0.0278, 0.045), (0.0262, 0.053), (0.0205, 0.0595), (0.013, 0.0625), (0.0001, 0.0632)], D_.brass, 36, "Knob"))
        k = Vector((w - 0.065, f * (s + 0.0034), 0.968))
        ps.append(join([([k + u * a + Z * b for a, b in ((-0.0022, -0.013), (0.0022, -0.013), (0.0016, 0.001), (0.0046, 0.006), (0, 0.0115), (-0.0046, 0.006), (-0.0016, 0.001))], [tuple(range(7))], dark)], "Keyhole"))
        if plate:
            ps += screwed_plate(Vector((w / 2, f * s, 0.155)), u, Z, w - 0.05, 0.255, D_.brass, dark, 0.004, "Kick plate", 0.0018, 0.014, f + 9, 0.0038, 0.0007)
    for zz in (0.22, h / 2, h - 0.25):                                         # knuckles of the hinges, in five parts
        for k in range(5):
            ps.append(turned(Vector((-0.004, -0.020, zz + k * 0.0202)), Z, [(0.0001, 0), (0.0062, 0.0004), (0.0068, 0.0012), (0.0068, 0.0186), (0.0062, 0.0196), (0.0001, 0.02)], D_.brass, 12, "Hinge"))
        ps.append(turned(Vector((-0.004, -0.020, zz + 0.101)), Z, [(0.0062, 0), (0.0072, 0.003), (0.004, 0.0075), (0.0001, 0.009)], D_.brass, 12, "Hinge"))
    C.view_layer.update()
    for o in ps:
        o.matrix_world = e @ o.matrix_world
    return ps


def tufted(x, y, z0, w, h, f, m, button, holes=(), A=0.23, B=0.22, high=0.030, z1=None, seed=1):
    """Buttoned padding on a door face at y looking along f (+1 or -1): hide drawn down at each button, pleats running between them.
    holes: (cx, cz, r) kept clear; rectangles (cx, cz, hw, hh) press it flat."""
    nu, nv = max(4, round(w / A)) * 8, max(4, round(h / B)) * 8; A, B = w / (nu / 8), h / (nv / 8); g = random.Random(seed)
    puff = {}
    def lift(u, v):
        a, b = u / A + v / B, u / A - v / B; ka, kb = math.floor(a), math.floor(b); fa, fb = a - ka, b - kb
        s = max(0.0, math.sin(math.pi * fa) * math.sin(math.pi * fb)); q = puff.setdefault((ka, kb), g.uniform(0.86, 1.08))
        d = min(math.hypot((i + j) / 2 * A - u, (i - j) / 2 * B - v) for i in (ka, ka + 1) for j in (kb, kb + 1))
        k = high * q * (0.50 * min(1.0, d / 0.055) ** 0.6 + 0.50 * s ** 0.42)
        e = min(u, w - u, v, h - v) / 0.035
        for t in holes:
            e = min(e, (math.hypot(x - w / 2 + u - t[0], z0 + v - t[1]) - t[2]) / 0.030 if len(t) == 3 else max(abs(x - w / 2 + u - t[0]) - t[2], abs(z0 + v - t[1]) - t[3]) / 0.022)
        e = min(1.0, max(0.0, e)); return k * math.sqrt(e * (2 - e))
    vs, at = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i * w / nu, j * h / nv; X_, Z_ = x - w / 2 + u, z0 + v; k = lift(u, v)
            for t in holes:
                if len(t) == 3 and math.hypot(X_ - t[0], Z_ - t[1]) < t[2]:
                    r = max(1e-6, math.hypot(X_ - t[0], Z_ - t[1]))
                    if r > t[2] - 0.034: X_, Z_ = t[0] + (X_ - t[0]) * max(r, t[2] - 0.022) / r, t[1] + (Z_ - t[1]) * max(r, t[2] - 0.022) / r
            vs.append((X_, y + f * (0.0006 + k), Z_)); at.append((x - w / 2 + u, Z_ if False else z0 + v))
    N = nu + 1; fs = []
    for j in range(nv):
        for i in range(nu):
            q = (j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i); mx, mz = sum(at[k][0] for k in q) / 4, sum(at[k][1] for k in q) / 4
            if any(len(t) == 3 and math.hypot(mx - t[0], mz - t[1]) < t[2] - 0.034 for t in holes):
                continue
            fs.append(q if f < 0 else q[::-1])
    used = sorted({i for q in fs for i in q}); new = {i: k for k, i in enumerate(used)}
    ps = [mesh([vs[i] for i in used], [tuple(new[i] for i in q) for q in fs], m, "Padding", smooth=180)]
    parts = []
    for a in range(-40, 41):
        for b in range(-40, 41):
            u, v = (a + b) / 2 * A, (a - b) / 2 * B; X_, Z_ = x - w / 2 + u, z0 + v
            if not (0.03 < u < w - 0.03 and 0.03 < v < h - 0.03) or any((math.hypot(X_ - t[0], Z_ - t[1]) < t[2] + 0.02) if len(t) == 3 else (abs(X_ - t[0]) < t[2] + 0.012 and abs(Z_ - t[1]) < t[3] + 0.012) for t in holes):
                continue
            K, pr = 7, ((0.0115, 0.0005), (0.0105, 0.0035), (0.006, 0.0058)); c = Vector((X_, y, Z_))
            q = [c + Vector((r * math.cos(t), f * d, r * math.sin(t))) for r, d in pr for t in np.linspace(0, 2 * math.pi, K, endpoint=False)] + [c + Vector((0, f * 0.0064, 0))]
            t = [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for j in range(2) for i in range(K)] + [(2 * K + i, 2 * K + (i + 1) % K, 3 * K) for i in range(K)]
            parts.append((q, t if f < 0 else [k[::-1] for k in t], button))
    ps.append(join(parts, "Buttons"))
    return ps


def swing_leaf(D_, dark, x, y, z, w, h, sx):
    """deco.porthole_leaf with buttoned padding, screwed brass and a real ring round the glass. Same size, same hole."""
    R, cz, ps = 0.17, z + 1.52, []; b = D_.brass; px = x - sx * (w / 2 - 0.085)
    for f in (-1, 1):
        o = f * 0.024; n = Vector((0, f, 0)); u = X * -f
        ps += tufted(x, y + o, z + 0.325, w - 0.012, h - 0.345, f, D_.leather, b, [(x, cz, R + 0.042), (px, z + 1.11, 0.074, 0.190)], seed=int(x * 50) + f)
        ps.append(box(x, y + o * 0.98, z + 0.008, w, 0.002, 0.32, D_.leather, 0, "Padding below"))
        ps.append(turned((x, y + o, cz), n, [(R - 0.012, -0.002), (R - 0.012, 0.010), (R - 0.008, 0.016), (R + 0.002, 0.0195), (R + 0.014, 0.0185), (R + 0.026, 0.0135), (R + 0.034, 0.012), (R + 0.038, 0.009), (R + 0.038, -0.001)], b, 64, "Porthole"))
        ps.append(screws([(Vector((x + (R + 0.020) * math.cos(a), y + o + f * 0.0155, cz + (R + 0.020) * math.sin(a))), n) for a in np.linspace(0.2, 0.2 + 2 * math.pi, 8, endpoint=False)], 0.0048, b, dark, "Porthole screws", 7 + f))
        ps += screwed_plate((x, y + o * 1.03, z + 0.165), u, Z, w - 0.02, 0.300, b, dark, 0.004, "Kick plate", 0.0025, 0.015, 3 + f, 0.0042, 0.0008)
        ps += screwed_plate((px, y + o * 1.03, z + 1.11), u, Z, 0.085, 0.32, b, dark, 0.012, "Push plate", 0.004, 0.014, 5 + f, 0.0040)
    ps.append(lathe([(R, -0.024), (R, 0.024)], D_.ebony, "Porthole lining", 48, loc=(x, y, cz), rot=(math.pi / 2, 0, 0)))
    ps.append(lathe([(0.0001, 0.002), (R, 0.002)], D_.pane, "Porthole glass", 40, loc=(x, y, cz), rot=(math.pi / 2, 0, 0)))
    for q in (-1, 1):
        ps.append(box(x + q * (w / 2 - 0.004), y, z + 0.008, 0.008, 0.048, h - 0.018, D_.ebony, 0.002, "Edge"))
    ps.append(box(x, y, z + h - 0.014, w, 0.048, 0.006, D_.ebony, 0.001, "Edge"))
    return ps
