"""Mick's van, for alley.py. A small round-nosed delivery van, forty years old, repainted at home.

The body is one skin: u runs round the van from the middle of the back (right side first), v climbs the side and rolls onto the roof.
Windows, door gaps and wheel arches are cut in that flat map, so every hole has a true edge and the surface stays smooth across it.
Own space: x to its right, y forward, z up from the road, origin between the wheels."""
import bmesh  # noqa: E402
from kit import *  # noqa: F403
from mathutils.geometry import delaunay_2d_cdt

HW, HL, RF, RR = 0.80, 1.95, 0.45, 0.28
#        z     sides  front  back   how far the skin has drawn in
SHAPE = [(0.30, 0.070, 0.100, 0.060), (0.36, 0.036, 0.050, 0.030), (0.50, 0.012, 0.016, 0.010), (0.75, 0.000, 0.000, 0.000), (0.98, 0.004, 0.012, 0.003),
         (1.10, 0.016, 0.036, 0.010), (1.30, 0.042, 0.100, 0.024), (1.50, 0.072, 0.170, 0.042), (1.66, 0.102, 0.240, 0.062), (1.78, 0.142, 0.325, 0.094),
         (1.87, 0.210, 0.445, 0.155), (1.93, 0.320, 0.610, 0.255), (1.955, 0.450, 0.790, 0.385)]
SHAPE = np.array(SHAPE)
VK = np.concatenate([[0], np.cumsum(np.hypot(np.diff(SHAPE[:, 0]), np.diff(SHAPE[:, 1])))])
VT = VK[-1]
SEG = np.array([HW - RR, RR * math.pi / 2, 2 * HL - RF - RR, RF * math.pi / 2, 2 * (HW - RF), RF * math.pi / 2, 2 * HL - RF - RR, RR * math.pi / 2, HW - RR])
UK = np.concatenate([[0], np.cumsum(SEG)])
UT, UF = UK[-1], UK[-1] / 2


def curve(v, col):
    """Smooth through the table: cubic with slopes taken from the neighbours."""
    y, k = SHAPE[:, col], VK
    s = np.gradient(y, k)
    i = np.clip(np.searchsorted(k, v, side="right") - 1, 0, len(k) - 2)
    h = k[i + 1] - k[i]
    t = (v - k[i]) / h
    return (2 * t**3 - 3 * t**2 + 1) * y[i] + (t**3 - 2 * t**2 + t) * h * s[i] + (3 * t**2 - 2 * t**3) * y[i + 1] + (t**3 - t**2) * h * s[i + 1]


VZ = np.linspace(0, VT, 800)
ZV = np.maximum.accumulate(curve(VZ, 0))


def vz(z):
    return float(np.interp(z, ZV, VZ))


def P(u, v):
    u, v = np.atleast_1d(np.asarray(u, float)) % UT, np.atleast_1d(np.asarray(v, float))
    v = np.clip(v, 0, VT)
    z, ox, of, ob = (curve(v, c) for c in range(4))
    w, f, b = HW - ox, HL - of, HL - ob
    rf, rb = np.maximum(0.12, RF - 0.4 * ox), np.maximum(0.08, RR - 0.3 * ox)
    flip = u > UF
    q = np.where(flip, UT - u, u)
    i = np.clip(np.searchsorted(UK, q, side="right") - 1, 0, 4)
    t = (q - UK[i]) / SEG[i]
    a = t * math.pi / 2
    x = np.select([i == 0, i == 1, i == 2, i == 3], [t * (w - rb), w - rb + rb * np.sin(a), w, w - rf + rf * np.cos(a)], (1 - 2 * t) * (w - rf))
    y = np.select([i == 0, i == 1, i == 2, i == 3], [-b, -b + rb - rb * np.cos(a), -b + rb + t * (f + b - rf - rb), f - rf + rf * np.sin(a)], f)
    y = y + np.where(y > 0, 0.055, -0.02) * (1 - (x / w) ** 2) * (np.abs(y) > 1.0)
    x = x + 0.012 * np.clip(1 - (y / 1.6) ** 2, 0, 1)
    return np.stack([np.where(flip, -x, x), y, z], -1)


def Nrm(u, v):
    e = 0.004
    a = P(np.asarray(u) + e, v) - P(np.asarray(u) - e, v)
    b = P(u, np.asarray(v) + e) - P(u, np.asarray(v) - e)
    n = np.cross(a, b)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


_U = np.linspace(0, UF, 3000)
_Y = P(_U, np.full(3000, vz(0.75)))[:, 1]


def ur(y):
    """u of a height-of-belt point on the right-hand side."""
    return float(np.interp(y, np.maximum.accumulate(_Y), _U))


def rr(u0, u1, z0, z1, r=0.07, n=7):
    """Rounded window in the flat map."""
    v0, v1 = vz(z0), vz(z1)
    p = []
    for cx, cy, a in ((u1 - r, v0 + r, -90), (u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180)):
        p += [(cx + r * math.cos(math.radians(a + 90 * k / n)), cy + r * math.sin(math.radians(a + 90 * k / n))) for k in range(n + 1)]
    return p


def dense(p, d=0.035, closed=True):
    out = []
    for a, b in zip(p, p[1:] + (p[:1] if closed else [])):
        n = max(1, int(math.dist(a, b) / d + 0.5))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out if closed else out + [p[-1]]


def within(x, y, p):
    q = np.zeros(len(x), bool)
    p = np.array(p)
    a, b = p, np.roll(p, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 != y1:
            q ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return q


def skin(name, m, region, holes=(), rings=(), off=0.0, step=0.05, flip=False, uv=None):
    """A piece of the body. holes: loops cut out. rings: (outer, inner) thin gaps between two loops."""
    loops = [dense(l, 0.035) for l in [region, *holes, *(l for g in rings for l in g)]]
    pts = [p for l in loops for p in l]
    ed, k = [], 0
    for l in loops:
        ed += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
        k += len(l)
    R = np.array(region)
    lo, hi = R.min(0), R.max(0)
    us = [lo[0]]
    while us[-1] < hi[0]:
        s = np.searchsorted(UK, us[-1] % UT, side="right") - 1
        us.append(us[-1] + (step * 0.72 if s in (1, 3, 5, 7) else step))
    gu, gv = np.meshgrid(us, np.arange(lo[1] + step * 0.4, hi[1], step * 0.85))
    gu, gv = gu.ravel(), gv.ravel()
    ok = within(gu, gv, loops[0])
    for h in loops[1:1 + len(holes)]:
        ok &= ~within(gu, gv, h)
    gu, gv = gu[ok], gv[ok]
    A = np.array(pts)
    near = np.array([np.min((A[:, 0] - a) ** 2 + (A[:, 1] - b) ** 2) for a, b in zip(gu, gv)]) if len(gu) else np.zeros(0)
    ok = near > (step * 0.45) ** 2
    pts += list(zip(gu[ok], gv[ok]))
    vs, _, fs, *_ = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-6)
    V = np.array([tuple(v) for v in vs])
    T = np.array([tuple(f) for f in fs])
    c = V[T].mean(1)
    keep = within(c[:, 0], c[:, 1], loops[0])
    n = 1 + len(holes)
    for h in loops[1:n]:
        keep &= ~within(c[:, 0], c[:, 1], h)
    for a, b in zip(loops[n::2], loops[n + 1::2]):
        keep &= ~(within(c[:, 0], c[:, 1], a) & ~within(c[:, 0], c[:, 1], b))
    T = T[keep]
    used = np.unique(T)
    back = np.zeros(len(V), int)
    back[used] = np.arange(len(used))
    V, T = V[used], back[T]
    a = V[T]
    area = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])
    T = np.where((area < 0)[:, None], T[:, ::-1], T)[np.abs(area) > 1e-10]
    N = Nrm(V[:, 0], V[:, 1])
    W = P(V[:, 0], V[:, 1]) + N * off
    if flip:
        T, N = T[:, ::-1], -N
    o = mesh(W.tolist(), T.tolist(), m, name, smooth=180)
    o.data.normals_split_custom_set_from_vertices(N.tolist())
    if uv:   # a picture of its own: (u left, u right, v foot, v head)
        t = o.data.uv_layers.new(name="Tile")
        for l in o.data.loops:
            q = V[l.vertex_index]
            t.data[l.index].uv = ((q[0] - uv[0]) / (uv[1] - uv[0]), (q[1] - uv[2]) / (uv[3] - uv[2]))
        o["own"] = True
    return o


def on(loop, off=0.0):
    A = np.array(loop)
    return P(A[:, 0], A[:, 1]) + Nrm(A[:, 0], A[:, 1]) * off


def lip(loop, o0, o1, m, name):
    """The folded edge of a hole."""
    a, b, n = on(loop, o0), on(loop, o1), len(loop)
    return mesh(np.concatenate([a, b]).tolist(), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, name, smooth=50)


def mirror(loop):
    return [(UT - a, b) for a, b in loop][::-1]


def build(at, turn, S, cloth, rng):
    """S: shared surfaces from alley.py. Returns the empty that carries it all."""
    before = set(bpy.data.objects)
    cream_c, pink_c = (0.60, 0.47, 0.30), (0.42, 0.105, 0.115)
    look = dict(rough=0.26, coat=0.7, dirt=0.75, low=0.85, stain=0.30, stain_scale=1.7)
    cream, pink = mat("Van cream", None, 1, cream_c, wear=0.0, **look), mat("Van pink", None, 1, pink_c, wear=0.0, **look)
    side = mat("Van lettering", image=ART / "alley_van.png", **look)
    chrome = mat("Van chrome", None, 1, (0.62, 0.60, 0.57), 0.14, metal=1.0, dirt=0.6, stain=0.3, stain_scale=9)
    lining = cream
    vinyl = mat("Van seat", "brown_leather", 0.5, (0.115, 0.045, 0.035), (0.3, 0.6), normal=0.7, dirt=0.6, wear=0.25)
    rub, dark, tyre = S["rubber"], S["black"], S["rubber"]
    pane = glass("Van glass", (0.82, 0.88, 0.86), dirt=0.35, rough=0.02, rain=True)
    amber = glow("Hazard lamp", (1.0, 0.16, 0.003), 4, "van")
    red_l = mat("Tail lens", None, 1, (0.22, 0.006, 0.006), 0.12, coat=1.0, dirt=0.3)
    clear_l = mat("Lamp glass", None, 1, (0.42, 0.44, 0.44), 0.10, coat=1.0, dirt=0.3, metal=0.4, stain=0.2, stain_scale=30)

    # ---- the map
    def belt(u):
        d = abs(u - UF)
        return vz(0.98 - (0.40 * (1 - d / 1.02) ** 1.25 if d < 1.02 else 0))
    e = 0.004
    line = [(float(u), belt(u)) for u in np.linspace(e, UT - e, 260)]
    win = rr(ur(0.60), ur(1.40), 1.09, 1.60)
    screen = rr(UF - 0.75, UF + 0.75, 1.11, 1.61, 0.13, 9)
    back = rr(0.13, 0.54, 1.12, 1.55)
    holes = [win, mirror(win), screen, back, mirror(back)]
    arches = []
    for y in (1.18, -1.08):
        a = [(ur(y + 0.335 * math.cos(t)), vz(0.29 + 0.335 * math.sin(t))) for t in np.linspace(-0.02, math.pi + 0.02, 30)]
        a = [(a[0][0], -0.05)] + a + [(a[-1][0], -0.05)]
        arches += [a, mirror(a)]
    d0, d1 = rr(ur(0.50), ur(1.475), 0.40, 1.69, 0.06), rr(ur(0.507), ur(1.468), 0.407, 1.683, 0.053)
    b0, b1 = rr(e - 0.05, 0.665, 0.46, 1.66, 0.05), rr(e - 0.06, 0.658, 0.467, 1.653, 0.045)
    gaps = [(d0, d1), (mirror(d0), mirror(d1)), (b0, b1), (mirror(b0), mirror(b1))]
    s0, s1, z0, z1 = ur(-1.60), ur(0.44), 1.012, 1.665
    sign = [(s0, vz(z0)), (s1, vz(z0)), (s1, vz(z1)), (s0, vz(z1))]
    upper = [*line, (UT - e, VT), *[(float(u), VT) for u in np.linspace(UT - e, e, 200)][1:]]
    lower = [(e, 0.0), *[(float(u), 0.0) for u in np.linspace(e, UT - e, 150)][1:], *line[::-1]]
    skin("Van upper", cream, upper, holes + [sign, mirror(sign)], gaps)
    skin("Van lower", pink, lower, arches, gaps)
    skin("Van side", side, sign, uv=(s0, s1, vz(z0), vz(z1)))
    skin("Van side", side, mirror(sign), uv=(UT - s1, UT - s0, vz(z0), vz(z1)))
    def clear(o):                # the wheel arch cuts the corner off the door
        C.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get())) if o.type != "MESH" else o.data
        if me is not o.data:
            n = bpy.data.objects.new(o.name, me)
            C.collection.objects.link(n)
            bpy.data.objects.remove(o)
            o = n
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.delete(b, geom=[v for v in b.verts if min((v.co.y - y) ** 2 for y in (1.18, -1.08)) + (v.co.z - 0.29) ** 2 < 0.334 ** 2 and abs(v.co.x) > 0.5], context="VERTS")
        b.to_mesh(me)
        b.free()
        return o
    for g, _ in gaps:            # what you see down a door gap
        clear(lip(dense(g), 0.001, -0.02, dark, "Door gap"))
        gi = [(a + 0.0, b) for a, b in g]
        A = on(dense(gi), -0.012)
        clear(tube([tuple(q) for q in A], 0.009, dark, "Door seal", closed=True, res=0))
    tube([tuple(P(0, v)[0] + (0, 0.004, 0)) for v in np.linspace(vz(0.46), vz(1.66), 20)], 0.006, dark, "Door seal", res=1)
    # roof
    us = np.linspace(e, UT - e, 200)
    rim, rn = P(us, np.full(200, VT)), Nrm(us, np.full(200, VT))
    V, N, F_ = [rim], [rn], []
    for s in (0.12, 0.3, 0.52, 0.76, 0.95):
        q = rim.copy()
        q[:, 0] *= 1 - s
        q[:, 1] *= 1 - 0.55 * s
        q[:, 2] = 1.955 + 0.030 * (1 - (1 - s) ** 2)
        V.append(q)
        w = rn * (1 - s) ** 2 + np.array([0, 0, 1.0]) * (1 - (1 - s) ** 2)
        N.append(w / np.linalg.norm(w, axis=1, keepdims=True))
    for r in range(5):
        F_ += [(r * 200 + i, r * 200 + (i + 1) % 200, (r + 1) * 200 + (i + 1) % 200, (r + 1) * 200 + i) for i in range(200)]
    F_.append(tuple(range(1000, 1200)))
    roof = mesh(np.concatenate(V).tolist(), F_, cream, "Van roof", smooth=180)
    roof.data.normals_split_custom_set_from_vertices(np.concatenate(N).tolist())

    # ---- glass, rubbers, edges
    for k, h in enumerate(holes):
        hd = dense(h, 0.03)
        lip(hd, 0.0, -0.03, rub, "Window lip")
        tube([tuple(q) for q in on(hd, 0.003)], 0.012, rub, "Window rubber", closed=True, res=2)
        if k == 2:
            tube([tuple(q) for q in on(hd, 0.0125)], 0.0035, chrome, "Screen bright strip", closed=True, res=1)
        if k:
            skin("Van glass", pane, h, off=-0.008, step=0.09)
    for a in arches:
        hd = a[1:-1]
        A, B = on(hd, 0.002), on(hd, -0.02)
        B[:, 0] = np.sign(A[:, 0]) * 0.52
        n = len(hd)
        mesh(np.concatenate([A, B]).tolist(), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], dark, "Wheel arch", smooth=60)
        mesh(B.tolist(), [tuple(range(n))], dark, "Wheel arch back")
        tube([tuple(q) for q in A], 0.007, pink, "Arch bead", res=2)
    # a few teeth of the broken window left in the rubber, crumbled edges and all
    ice = S["ice"]
    hd = dense(win, 0.022)
    mid = np.array(hd).mean(0)
    teeth, i = [], 0
    while i < len(hd) - 3:
        n = rng.randint(2, 5)
        if rng.random() < 0.72 and i + n < len(hd):
            part = hd[i:i + n + 1]
            deep = [0] + [rng.uniform(0.02, 0.09) if rng.random() < 0.8 else rng.uniform(0.09, 0.17) for _ in range(n - 1)] + [0]
            inner = [(a + (mid[0] - a) * d * 1.6, b + (mid[1] - b) * d * 1.6) for (a, b), d in zip(part, deep)]
            loop = part + inner[-2:0:-1]
            A, B = on(loop, -0.006), on(loop, -0.010)
            m_ = len(loop)
            teeth.append((np.concatenate([A, B]).tolist(), [tuple(range(m_)), tuple(range(2 * m_ - 1, m_ - 1, -1))] + [(q, (q + 1) % m_, m_ + (q + 1) % m_, m_ + q) for q in range(m_)]))
        i += n
    soup(teeth, pane, "Window teeth", 20)

    # ---- brightwork
    tube([tuple(q) for q in on(line, 0.006)], 0.0085, chrome, "Belt strip", res=2)
    tube([tuple(q) for q in on([(float(u), vz(1.735)) for u in np.linspace(e, UT - e, 220)], 0.010)], 0.010, cream, "Drip rail", res=2)
    for s, mid_ in ((1, UF), (0, 0.0)):
        us_ = np.linspace(mid_ - 1.02, mid_ + 1.02, 60) if s else np.linspace(-0.98, 0.98, 60)
        A = P(us_, np.full(60, vz(0.45)))
        path = [(q[0], q[1]) for q in A]
        o = [(0.045, 0.375), (0.074, 0.385), (0.088, 0.41), (0.084, 0.44), (0.088, 0.47), (0.074, 0.495), (0.045, 0.505), (0.035, 0.44), (0.045, 0.375)]
        sweep(path, o, chrome, "Bumper", 60)
        for q in (-0.5, 0.5):
            x_ = P(mid_ + q, vz(0.45))[0]
            box(x_[0], x_[1] + (0.02 if s else -0.02), 0.40, 0.05, 0.10, 0.07, dark, 0.006, "Bumper iron")
            box(x_[0], x_[1] + (0.098 if s else -0.098), 0.355, 0.045, 0.028, 0.17, chrome, 0.012, "Overrider", 3)

    def facing(u, z, off=0.0):
        """A frame on the skin: local z points out, local y up."""
        p, n = P(u, vz(z))[0], Nrm(u, vz(z))[0]
        n = Vector(n)
        x = Vector((0, 0, 1)).cross(n).normalized()
        y = n.cross(x)
        M = Matrix((x, y, n)).transposed().to_4x4()
        M.translation = Vector(p) + n * off
        return M

    def stick(o, M):
        o.matrix_basis = M @ o.matrix_basis
        return o
    for q in (-1, 1):
        M = facing(UF + q * 0.52, 0.735, -0.012)
        stick(lathe([(0.112, 0.0), (0.114, 0.02), (0.108, 0.032), (0.094, 0.036), (0.090, 0.030)], chrome, "Headlamp rim", 40), M)
        stick(lathe([(0.0001, 0.052), (0.03, 0.050), (0.06, 0.044), (0.092, 0.030)], clear_l, "Headlamp", 40, 180), M)
        for k in range(-4, 5):
            w = math.sqrt(max(0, 0.085 ** 2 - (k * 0.019) ** 2))
            stick(tube([(k * 0.019, -w, 0.034 + 0.012 * (1 - (k * 0.019 / 0.09) ** 2)), (k * 0.019, 0, 0.0445 + 0.008 * (1 - (k * 0.019 / 0.09) ** 2)), (k * 0.019, w, 0.034 + 0.012 * (1 - (k * 0.019 / 0.09) ** 2))], 0.0014, clear_l, "Lens flute", res=1), M)
        # hazards: a bullet at each front corner, a stacked lamp at each back one
        M = facing(UF + q * 0.80, 0.905)
        stick(lathe([(0.048, 0.0), (0.05, 0.010), (0.042, 0.016)], chrome, "Winker rim", 28), M)
        stick(lathe([(0.042, 0.012), (0.036, 0.034), (0.020, 0.050), (0.0001, 0.055)], amber, "Winker", 28, 180), M)
        p = M @ Vector((0, 0, 0.11))
        light("point", p, (1.0, 0.33, 0.03), 5.5, "van", 0.04)
        M = facing(UT + q * 0.80 if q < 0 else q * 0.80, 0.80)
        stick(box(0, 0, 0, 0.092, 0.24, 0.014, chrome, 0.006, "Tail lamp plate"), M)
        stick(lathe([(0.037, 0.012), (0.034, 0.028), (0.018, 0.038), (0.0001, 0.040)], amber, "Winker", 24, 180, loc=(0, 0.062, 0)), M)
        stick(lathe([(0.044, 0.012), (0.040, 0.030), (0.022, 0.042), (0.0001, 0.045)], red_l, "Tail lens", 24, 180, loc=(0, -0.045, 0)), M)
        p = M @ Vector((0, 0.05, 0.12))
        light("point", p, (1.0, 0.33, 0.03), 5.5, "van", 0.04)
        # mirror on its arm
        M = facing(ur(1.44) if q > 0 else UT - ur(1.44), 1.03)
        a, b = M @ Vector((0, 0, 0)), M @ Vector((0, 0.10, 0.17))
        c = M @ Vector((0, 0.20, 0.19))
        tube([tuple(a), tuple(a.lerp(b, 0.6) + Vector((0, 0.01, 0))), tuple(b), tuple(c)], 0.0065, chrome, "Mirror arm", res=2)
        stick(lathe([(0.018, 0), (0.018, 0.006), (0.0001, 0.009)], chrome, "Mirror foot", 16), M)
        mm = lathe([(0.0001, -0.028), (0.03, -0.024), (0.055, -0.010), (0.064, 0.004), (0.062, 0.010), (0.057, 0.010), (0.056, 0.005), (0.0001, 0.005)], chrome, "Mirror", 28)
        mm.matrix_basis = Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, "X")
        # door handles and hinges
        M = facing(ur(0.62) if q > 0 else UT - ur(0.62), 0.93)
        stick(lathe([(0.0001, 0.026), (0.013, 0.025), (0.015, 0.0)], chrome, "Handle boss", 18), M)
        stick(box(q * 0.04, 0, 0.022, 0.115, 0.017, 0.014, chrome, 0.006, "Door handle", 3), M)
        for z in (0.80, 1.42):
            stick(lathe([(0.0001, -0.026), (0.0055, -0.025), (0.0055, 0.025), (0.0001, 0.026)], cream if z > 1 else pink, "Hinge", 10, rot=(math.pi / 2, 0, 0)), facing(ur(1.474) if q > 0 else UT - ur(1.474), z, 0.002))
        if q > 0:
            M = facing(0.10, 0.92)
            stick(lathe([(0.0001, 0.024), (0.012, 0.024), (0.014, 0)], chrome, "Back handle boss", 16), M)
            stick(box(0.0, -0.045, 0.018, 0.016, 0.12, 0.012, chrome, 0.005, "Back handle", 3), M)
        for z in (0.62, 1.06, 1.60):
            stick(lathe([(0.009, -0.035), (0.009, 0.035)], pink if z < 1 else cream, "Back hinge", 12, rot=(math.pi / 2, 0, 0)), facing(q * 0.672 if q > 0 else UT - 0.672, z, 0.006))
        # wipers, parked where they stopped
        b0_, b1_ = P(UF + q * 0.10 + 0.12, vz(1.075))[0], P(UF + q * 0.10 - 0.28, vz(1.19))[0]
        n0, n1 = Nrm(UF, vz(1.08))[0], Nrm(UF - 0.2, vz(1.19))[0]
        tube([tuple(b0_ + n0 * 0.004), tuple(b0_ + n0 * 0.03), tuple((b0_ + b1_) / 2 + n1 * 0.028), tuple(b1_ + n1 * 0.016)], 0.0035, chrome, "Wiper arm", res=1)
        w0, w1 = P(UF + q * 0.10 - 0.02, vz(1.14))[0], P(UF + q * 0.10 - 0.42, vz(1.22))[0]
        tube([tuple(w0 + n1 * 0.010), tuple((w0 + w1) / 2 + n1 * 0.013), tuple(w1 + n1 * 0.010)], 0.004, rub, "Wiper", res=1)
    # vents pressed in the nose, a round badge, the plates
    for k in range(5):
        us_ = np.linspace(UF - 0.20 + k * 0.012, UF + 0.20 - k * 0.012, 14)
        tube([tuple(q) for q in on([(u, vz(0.565 - k * 0.022)) for u in us_], 0.002)], 0.0055, dark if k % 2 else chrome, "Nose bar", res=2)
    M = facing(UF, 0.80)
    stick(lathe([(0.062, 0.0), (0.064, 0.007), (0.056, 0.010), (0.054, 0.005), (0.0001, 0.005)], chrome, "Badge", 36), M)
    stick(letters("M", 0.085, pink, "/System/Library/Fonts/Supplemental/Futura.ttc", 0.002, 0.003, 0.0, loc=(0, -0.030, 0.007), rot=(0, 0, 0), name="Badge letter"), M)
    plate = pic_(ART / "alley_plate.png", "Van plate")
    for y, f in ((2.115, "+y"), (-2.075, "-y")):
        panel(0, y, 0.385, 0.305, 0.152, plate, f, "Plate")
        box(0, y - (0.006 if y > 0 else -0.006), 0.38, 0.315, 0.008, 0.162, dark, 0.002, "Plate back")
    stick(lathe([(0.0001, 0.018), (0.03, 0.016), (0.042, 0.008), (0.044, 0)], chrome, "Filler cap", 28), facing(UT - ur(-0.35), 0.80))

    # ---- wheels: one hub cap lost
    for x in (-1, 1):
        for y in (1.18, -1.08):
            M = Matrix.Translation((x * 0.752, y, 0.288)) @ Matrix.Rotation(x * math.pi / 2, 4, "Y")
            t = [(0.185, -0.005), (0.20, 0.004), (0.235, 0.010), (0.262, 0.006), (0.279, -0.010), (0.288, -0.024), (0.289, -0.05), (0.285, -0.052), (0.285, -0.058), (0.289, -0.060), (0.289, -0.085), (0.285, -0.087), (0.285, -0.093), (0.289, -0.095), (0.288, -0.122), (0.279, -0.136), (0.25, -0.15), (0.185, -0.145)]
            stick(lathe(t, tyre, "Tyre", 48, 40), M)
            tr = []
            for k in range(48):                      # blocks cut across the shoulders
                a = 2 * math.pi * k / 48
                for zz in (-0.020, -0.128):
                    v, f = [], []
                    for r_, dz, da in ((0.281, -0.012, 0), (0.281, 0.012, 0), (0.2915, 0.009, 0), (0.2915, -0.009, 0)):
                        for s in (-0.030, 0.030):
                            v.append((r_ * math.cos(a + s), r_ * math.sin(a + s), zz + dz))
                    tr.append((v, [(0, 2, 3, 1), (2, 4, 5, 3), (4, 6, 7, 5), (6, 0, 1, 7), (0, 6, 4, 2), (1, 3, 5, 7)]))
            stick(soup(tr, tyre, "Tread", 20), M)
            rim_ = [(0.188, -0.004), (0.184, 0.006), (0.176, 0.004), (0.170, -0.018), (0.150, -0.030), (0.120, -0.024), (0.095, -0.012), (0.060, -0.010), (0.0001, -0.010)]
            stick(lathe(rim_, cream, "Wheel", 40, 40), M)
            if not (x > 0 and y < 0):
                stick(lathe([(0.098, -0.010), (0.100, 0.002), (0.085, 0.016), (0.050, 0.026), (0.020, 0.028), (0.0001, 0.030)], chrome, "Hub cap", 40, 40), M)
            else:
                for k in range(4):
                    a = k * math.pi / 2 + 0.4
                    stick(lathe([(0.0001, 0.008), (0.009, 0.007), (0.010, -0.012)], S["rust"], "Wheel nut", 6, loc=(0.052 * math.cos(a), 0.052 * math.sin(a), 0)), M)
                stick(lathe([(0.0001, 0.014), (0.022, 0.012), (0.026, -0.010)], S["rust"], "Hub", 20), M)
    box(0, 0.0, 0.20, 1.02, 3.5, 0.24, dark, 0.03, "Underside")
    tube([(0.34, -1.2, 0.22), (0.36, -1.8, 0.23), (0.37, -2.01, 0.235)], 0.021, S["rust"], "Exhaust", res=2)
    for y in (1.18, -1.08):
        tube([(-0.6, y, 0.288), (0.6, y, 0.288)], 0.035, dark, "Axle", res=2)

    # ---- the cab
    u0 = ur(0.30)
    room = [(u0, vz(0.42)), *[(float(u), vz(0.42)) for u in np.linspace(u0, UT - u0, 60)][1:], *[(float(u), VT) for u in np.linspace(UT - u0, u0, 60)]]
    skin("Cab lining", lining, room, holes[:3] + arches[:2], off=-0.03, step=0.10, flip=True)
    vs_ = np.linspace(vz(0.42), VT, 16)
    A = P(np.full(16, u0), vs_) * [0.97, 0, 1] + [0, 0.32, 0]
    A = np.concatenate([A, (A * [-1, 1, 1])[::-1]])
    mesh(A.tolist(), [tuple(range(32))], lining, "Bulkhead")
    mesh([(-0.6, 0.3, 1.925), (0.6, 0.3, 1.925), (0.6, 1.5, 1.905), (-0.6, 1.5, 1.905)], [(3, 2, 1, 0)], lining, "Headliner")
    box(0, 1.05, 0.44, 1.46, 1.55, 0.04, rub, 0, "Cab mat")
    for x in (-1, 1):
        tub = [(1.18 + 0.350 * math.cos(t), 0.29 + 0.350 * math.sin(t)) for t in np.linspace(0, math.pi, 25)]
        v = [(x * q, a, b) for q in (0.50, 0.765) for a, b in tub]
        f = [(i, i + 1, 26 + i, 25 + i) for i in range(24)] + [tuple(range(25))[::-1]]
        mesh(v, f if x > 0 else [q[::-1] for q in f], lining, "Wheel tub", smooth=50)
        box(x * 0.38, 0.62, 0.46, 0.60, 0.44, 0.28, dark, 0.02, "Seat box", 2)
        n, k_ = 15, 11            # cushion and back: pleated vinyl, sagged by one man
        for what in ("Seat", "Seat back"):
            v, f = [], []
            for i in range(k_):
                for j in range(n):
                    a, b = i / (k_ - 1), j / (n - 1) * 2 - 1
                    fat = (1 - abs(b) ** 6) * (1 - abs(2 * a - 1) ** 6)
                    pleat = 0.007 * abs(math.sin(j / (n - 1) * math.pi * 7)) + (-0.022 * math.exp(-((b) ** 2 + (2 * a - 1) ** 2) * 2.5) if x < 0 else 0)
                    h = 0.02 + 0.10 * fat ** 0.5 + pleat * fat
                    v.append((x * 0.38 + b * 0.27, 0.40 + a * 0.50, 0.77 + h) if what == "Seat" else (x * 0.38 + b * 0.26, 0.345 + h + 0.10 * (1 - a) * 0.6, 0.90 + a * 0.52))
            f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(k_ - 1) for j in range(n - 1)]
            if what != "Seat":
                f = [q[::-1] for q in f]
            o = mesh(v, f, vinyl, what, smooth=70)
            sd = o.modifiers.new("Solid", "SOLIDIFY")
            sd.thickness, sd.offset = 0.05, -1
    # dash: a painted steel shelf with one big dial
    us_ = np.linspace(UF - 0.86, UF + 0.86, 40)
    A = P(us_, np.full(40, vz(1.075))) - Nrm(us_, np.full(40, vz(1.075))) * 0.035
    prof = [(0.0, 1.075), (0.12, 1.085), (0.20, 1.075), (0.225, 1.05), (0.225, 0.97), (0.20, 0.94), (0.10, 0.92)]
    V, F_ = [], []
    for q in A:
        for d, z in prof:
            V.append((q[0] * (1 - d * 0.35), q[1] - d - 0.02, z))
    k_ = len(prof)
    F_ = [(i * k_ + j, i * k_ + j + 1, (i + 1) * k_ + j + 1, (i + 1) * k_ + j) for i in range(39) for j in range(k_ - 1)]
    mesh(V, F_, pink, "Dash", smooth=40)
    dy = 1.612
    for x, r_ in ((-0.38, 0.055), (-0.25, 0.022), (-0.51, 0.022)):
        o = lathe([(r_ * 1.12, 0), (r_ * 1.12, 0.010), (r_, 0.012), (r_ * 0.97, 0.004)], chrome, "Dial rim", 32, loc=(x, dy, 1.012), rot=(math.pi / 2, 0, 0))
        lathe([(r_, 0.003), (0.0001, 0.003)], cream if r_ > 0.03 else dark, "Dial", 32, loc=(x, dy, 1.012), rot=(math.pi / 2, 0, 0))
    box(0.0, dy - 0.004, 0.975, 0.17, 0.03, 0.055, dark, 0.004, "Radio")
    for x in (-0.065, 0.065):
        lathe([(0.0001, 0.02), (0.011, 0.019), (0.012, 0)], chrome, "Radio knob", 16, loc=(x, dy - 0.018, 1.002), rot=(math.pi / 2, 0, 0))
    box(0.40, dy - 0.001, 0.965, 0.30, 0.012, 0.075, pink, 0.005, "Glovebox")
    lathe([(0.0001, 0.012), (0.010, 0.011), (0.011, 0)], chrome, "Glovebox knob", 14, loc=(0.40, dy - 0.006, 1.01), rot=(math.pi / 2, 0, 0))
    # steering wheel, nearly flat, the way they sit in a van with its engine underneath you
    W = Matrix.Translation((-0.38, 1.33, 1.115)) @ Matrix.Rotation(math.radians(38), 4, "X")
    ivory = cream
    stick(tube([(0.205 * math.cos(a), 0.205 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 56, endpoint=False)], 0.0125, ivory, "Steering wheel", closed=True, res=3), W)
    for a in (0.35, math.pi - 0.35):
        for d in (-0.012, 0.012):
            stick(tube([(0.04 * math.cos(a) - d * math.sin(a), 0.04 * math.sin(a) + d * math.cos(a), -0.02), (0.2 * math.cos(a) - d * math.sin(a), 0.2 * math.sin(a) + d * math.cos(a), 0)], 0.004, chrome, "Spoke", res=2), W)
    stick(tube([(0.12 * math.cos(a), 0.12 * math.sin(a) , -0.004) for a in np.linspace(math.pi + 0.36, 2 * math.pi - 0.36, 24)], 0.0045, chrome, "Horn ring", res=2), W)
    stick(lathe([(0.0001, 0.012), (0.022, 0.010), (0.034, 0.002), (0.040, -0.012), (0.044, -0.03), (0.03, -0.06)], pink, "Horn boss", 28), W)
    stick(tube([(0, 0, -0.03), (0, 0.0, -0.42)], 0.02, dark, "Column", res=2), W)
    for s, l in ((-1, 0.15), (1, 0.12)):
        stick(tube([(0, 0, -0.07), (s * l, 0.02, -0.055)], 0.004, chrome, "Stalk", res=1), W)
    tube([(-0.02, 1.15, 0.48), (-0.02, 1.13, 0.80), (0.0, 1.08, 0.86)], 0.008, chrome, "Gear lever", res=2)
    lathe([(0.0001, 0.022), (0.016, 0.016), (0.021, 0), (0.014, -0.016), (0.0001, -0.02)], ivory, "Gear knob", 18, loc=(0.0, 1.075, 0.875))
    # the dashboard camera on its sucker, still running
    cu = UF - 0.06
    M = facing(cu, 1.545, -0.012) @ Matrix.Rotation(math.pi, 4, "Y")
    led = glow("Camera light", (1.0, 0.03, 0.015), 60, "van")
    stick(lathe([(0.026, 0), (0.024, 0.008), (0.009, 0.014), (0.009, 0.03)], rub, "Sucker", 20), M)
    c_ = M @ Vector((0, 0, 0.05))
    box(c_.x, c_.y, c_.z - 0.038, 0.088, 0.034, 0.052, S["plastic"], 0.008, "Camera", 4)
    lathe([(0.0001, 0.020), (0.010, 0.019), (0.013, 0.016), (0.016, 0.016), (0.017, 0.0)], S["plastic"], "Camera lens", 24, loc=(c_.x - 0.014, c_.y + 0.016, c_.z - 0.012), rot=(-math.pi / 2, 0, 0))
    lathe([(0.0001, 0.004), (0.004, 0.003), (0.005, 0)], led, "Camera light", 12, loc=(c_.x + 0.028, c_.y + 0.0165, c_.z - 0.004), rot=(-math.pi / 2, 0, 0))
    lathe([(0.0001, 0.004), (0.004, 0.003), (0.005, 0)], led, "Camera light", 12, loc=(c_.x + 0.03, c_.y - 0.0165, c_.z - 0.002), rot=(math.pi / 2, 0, 0))
    light("point", (c_.x + 0.03, c_.y - 0.05, c_.z), (1.0, 0.05, 0.02), 0.10, "van", 0.01)
    tube([(c_.x - 0.04, c_.y, c_.z - 0.02), (c_.x - 0.16, c_.y - 0.05, c_.z - 0.10), (-0.30, 1.60, 1.12), (-0.18, 1.585, 1.0)], 0.0022, S["plastic"], "Camera wire", res=1)
    # one small cake, one candle, not for anybody here
    bx, by, bz = 0.40, 0.66, 0.892
    paper = S["paper"]
    r_ = math.pi / 2 + 0.16
    b_ = [box(0, 0, 0, 0.255, 0.255, 0.115, paper, 0.003, "Bakery box"), box(0, 0, 0.098, 0.262, 0.262, 0.018, paper, 0.003, "Bakery lid"),
          panel(0, 0, 0.1168, 0.250, 0.250, pic_(ART / "alley_box.png", "Bakery lid print"), "up", "Bakery lid print")]
    b_.append(tube([(-0.075, 0.055, 0.1225), (0.02, 0.092, 0.1225)], 0.0038, pink, "Candle", res=2))
    b_.append(tube([(0.02, 0.092, 0.1225), (0.029, 0.0955, 0.1235)], 0.0007, dark, "Wick", res=1))
    for o in b_:
        o.matrix_basis = Matrix.Translation((bx, by, bz)) @ Matrix.Rotation(r_, 4, "Z") @ o.matrix_basis
    # a courtesy light that has been on since a quarter past nine
    dome = glow("Cab light", (1.0, 0.66, 0.34), 5.0, "van")
    lathe([(0.05, 0.0), (0.048, -0.014), (0.03, -0.022), (0.0001, -0.024)], dome, "Cab light", 24, 180, loc=(0.12, 0.72, 1.912))
    light("point", (0.12, 0.74, 1.85), 2600, 16, "van", 0.05)

    # ---- glass cubes on the seat and sill, and canvas slapped across the screen
    def cube(x, y, z, s):
        c, k = math.cos(rng.uniform(0, 3)), math.sin(rng.uniform(0, 3))
        v = [(x + (a * c - b * k) * s, y + (a * k + b * c) * s, z + h * s * 0.7) for h in (0, 1) for a, b in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
        return v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    bits = [cube(rng.uniform(0.16, 0.64), rng.uniform(0.46, 0.86), 0.893, rng.uniform(0.004, 0.008)) for _ in range(70)]
    bits += [cube(bx + rng.uniform(-0.11, 0.11), by + rng.uniform(-0.11, 0.11), bz + 0.1172, rng.uniform(0.004, 0.007)) for _ in range(16)]
    soup(bits, ice, "Glass crumbs", 10)
    nu, nv = 46, 40
    G_, T_ = np.zeros((nv, nu, 3)), np.zeros((nv, nu, 2))
    rag = [0.10 * math.sin(k * 0.9) + rng.uniform(-0.05, 0.05) for k in range(nu)]
    for i in range(nv):
        for j in range(nu):
            a, b = j / (nu - 1), i / (nv - 1)
            du = -0.30 + 0.80 * a + 0.09 * math.sin(b * 5) * (1 - a)
            foot = vz(1.10) + rag[j] + 0.22 * a
            over = max(0.0, 0.26 - b) / 0.26              # over the edge of the roof
            v_ = VT - (VT - foot) * max(0.0, b - 0.26) / 0.74
            lift = 0.012 + 0.016 * (0.5 + 0.5 * math.sin(a * 21 + 2.5 * math.sin(b * 4))) * (0.25 + b) + 0.012 * (0.5 + 0.5 * math.sin(b * 17 + a * 6)) + 0.05 * max(0, b - 0.82) * 2 * (0.5 + 0.5 * math.sin(a * 13))
            q = P(UF - du, v_)[0] + Nrm(UF - du, v_)[0] * lift * (0.5 + 0.5 * min(1, b * 3))
            s = over * (0.26 + 0.07 * math.sin(a * 7))
            q[0] *= 1 - s * 0.6
            q[1] *= 1 - 0.55 * s
            q[2] += 0.030 * (1 - (1 - s) ** 2)
            G_[i, j] = q
            T_[i, j] = (0.1 + a * 0.5, 0.3 + b * 0.45)
    cloth(G_, T_, "Van canvas", True)

    e_ = put(None, "Van", at, (0, 0, turn))
    C.view_layer.update()
    for o in set(bpy.data.objects) - before:
        if o.parent is None and o is not e_:
            o.parent = e_
    return Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")


def pic_(path, name):
    return mat(name, image=path, rough=0.5, dirt=0.0, stain=0.1)
