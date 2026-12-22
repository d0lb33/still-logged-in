"""The Marlow's auditorium. x -9..9, y 12.8..38. Floor 0.16 at the back, falling to -1.3 before the stage. North (+y) is the screen.
312 seats: thirteen rows of twenty-four, A nearest the screen. One of them is kept empty."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from kit import *  # noqa: E402,F403
from kit import _under  # noqa: E402

zone("house", layers=("night", "lit", "screen"), exposure=0.45, kelvin_=3700, air=(0.012, 0.010, 0.009), haze=0.006)
rng = random.Random(14)

mat("Curtain velvet", "own_plush", 0.7, (0.20, 0.007, 0.009), 0.9, normal=0.6, sheen=0.16, dirt=0.75, stain=0.15, stain_scale=1.2)
import deco  # noqa: E402
from deco import *  # noqa: E402,F403

HI, LOW, BACK, Y0, Y1 = 0.16, -1.3, 12.8, 16.4, 31.4      # floor at the back, at the front, the back wall, where the slope starts and ends
SL = (HI - LOW) / (Y1 - Y0)
STAGE, EDGE, TOP = -0.2, 34.0, 9.0                         # stage height and front edge, ceiling
deco.F, deco.H = HI, TOP
deco.dress(globals())


def fz(y):
    return HI - SL * min(max(y - Y0, 0.0), Y1 - Y0)


# ---------------------------------------------------------------- surfaces
seat_v = mat("Seat velvet", "own_plush", 0.6, (0.009, 0.082, 0.092), 0.88, normal=0.35, sheen=0.14, dirt=0.6, wear=0.30, stain=0.30, stain_scale=2.2)
seat_w = mat("Worn seat velvet", "own_plush", 0.6, (0.020, 0.096, 0.100), 0.80, normal=0.3, sheen=0.10, dirt=0.6, wear=0.8, stain=0.42, stain_scale=6)
iron = mat("Cast iron", None, 1, (0.050, 0.055, 0.050), 0.36, metal=0.5, dirt=0.45, wear=1.6, low=0.3, stain=0.3, stain_scale=5)
oak = mat("Oak arm", "walnut_veneer", 0.8, (0.20, 0.080, 0.028), (0.18, 0.5), normal=0.4, coat=0.55, dirt=0.4, wear=0.9, stain=0.25, stain_scale=6)
gold = mat("Gold plaster", "painted_plaster_wall", 2.6, (0.40, 0.215, 0.080), (0.42, 0.75), normal=0.5, metal=0.25, dirt=0.6, wear=0.25, stain=0.30, stain_scale=0.7)
damask = mat("Oxblood damask", "floral_jacquard", 0.9, (0.120, 0.0095, 0.0075), (0.55, 0.95), normal=1.0, sheen=0.05, dirt=0.5, stain=0.3, stain_scale=0.9)
leaf = mat("Old gold leaf", None, 1, (0.66, 0.37, 0.11), 0.40, metal=1.0, dirt=0.7, wear=0.5, stain=0.45, stain_scale=2.2)
wool = mat("Black wool", "own_plush", 0.7, (0.015, 0.0135, 0.013), 0.97, normal=0.5, dirt=0.4)
boards = mat("Stage boards", "wood_floor_worn", 2.4, (0.026, 0.0145, 0.0085), (0.30, 0.75), normal=0.9, coat=0.15, dirt=0.5, wear=0.3, stain=0.4, stain_scale=1.4)
under = mat("Seat floor", "concrete_floor_worn_001", 2.5, (0.085, 0.055, 0.040), (0.40, 0.8), normal=0.6, coat=0.1, dirt=0.6, stain=0.45, stain_scale=1.1)
plate_m = mat("Seat plates", image=ART / "house_plates.png", rough=0.34, metal=0.45, gain=1.5, dirt=0.3, stain=0.2, stain_scale=9)
lit_glass = mat("Lit glass", image=ART / "house_glass.png", color=(1.0, 0.56, 0.24), rough=0.4, dirt=0, stain=0, emit=(2.6, "lit"))
white = glow("Screen", (1.0, 0.57, 0.30), 1.9, "screen", dynamic="screen")
aisle_g = glow("Aisle lamp", (1.0, 0.45, 0.12), 14.0, "night")
port_g = glow("Projector port", (1.0, 0.62, 0.36), 70.0, "screen")
booth_g = glow("Booth lamp", (1.0, 0.36, 0.08), 0.35, "night")
sky_g = glow("Smoke lantern", (0.30, 0.48, 0.80), 0.5, "night")
oval_g = glow("Oval cove", (1.0, 0.46, 0.15), 11.0, "lit")
roof = mat("House ceiling", "painted_plaster_wall", 3.0, (0.42, 0.265, 0.140), (0.6, 1.0), normal=0.5, dirt=0.45, stain=0.30, stain_scale=0.45)
hot = glow("Bulb", (1.0, 0.50, 0.16), 4.0, "lit")


# ---------------------------------------------------------------- tools this room needs
def join(parts, name):
    """Several parts made into one mesh with its modifiers applied, at the origin. Returns the mesh."""
    C.view_layer.update()
    deps = C.evaluated_depsgraph_get()
    base = put(bpy.data.meshes.new(name), name)
    base.data.materials.append(parts[0].data.materials[0])
    done = []
    for o in parts:
        d = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
        q = put(d, "j")
        q.matrix_world = o.matrix_world.copy()
        done.append(q)
    for o in parts:
        bpy.data.objects.remove(o)
    C.view_layer.update()
    for o in C.selected_objects:
        o.select_set(False)
    for o in done + [base]:
        o.select_set(True)
    C.view_layer.objects.active = base
    bpy.ops.object.join()
    d = base.data
    d.name = name
    bpy.data.objects.remove(base)
    return d


def bend(d, f):
    """Move every point of a mesh: f(x, y, z) -> (x, y, z)."""
    if isinstance(d, bpy.types.Curve):
        for p in d.splines[0].points:
            p.co = (*f(*p.co[:3]), 1)
        return d
    for v in d.vertices:
        v.co = f(*v.co)
    d.update()
    return d


def raked(o):
    """Something built on a level floor, let down onto the slope."""
    x, y, z = o.location
    bend(o.data, lambda a, b, c: (a, b, c + fz(y + b)))
    return o


def bx(x0, x1, y0, y1, z0, z1, m, bevel=0.006, name="box", segments=1, **kw):
    return box((x0 + x1) / 2, (y0 + y1) / 2, z0, abs(x1 - x0), abs(y1 - y0), z1 - z0, m, bevel, name, segments, **kw)


def fluted(a, b, low, high, m, pitch=0.16, depth=0.035, seg=4, name="Fluting", swell=False):
    """Upright flutes along a line from a to b, the room on the right of travel. low and high are heights, or functions of (x, y)."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    d = (b - a) / L
    n = Vector((d.y, -d.x))
    k = max(1, round(L / pitch))
    v = []
    for i in range(k * seg + 1):
        s = i / (k * seg) * L
        t = (i % seg) / seg
        o = depth * math.sin(math.pi * t) * (1 if swell else -1)
        p = a + d * s + n * o
        for h in (low, high):
            v.append((p.x, p.y, h(p.x, p.y) if callable(h) else h))
    return mesh(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(k * seg)], m, name, smooth=50)


def poly(pts, thick, m, name, bevel=0.004, segments=2):
    """A plate cut to an outline of (y, z), standing in the plane x = 0."""
    n = len(pts)
    v = [(-thick / 2, y, z) for y, z in pts] + [(thick / 2, y, z) for y, z in pts]
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    a, b = list(range(n)), list(range(n, 2 * n))
    f = [a[::-1], b] if area > 0 else [a, b[::-1]]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) if area > 0 else (i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    o = mesh(v, f, m, name)
    if bevel:
        q = o.modifiers.new("Bevel", "BEVEL")
        q.width, q.segments = bevel, segments
        o.data.shade_smooth()
        o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return o


def cloth_strip(x0, x1, y, z0, z1, depth, folds, m, name, seed=1, rows=12, hem=0.0, per=9, face=-1):
    """Hanging cloth with one skin, facing -y (or +y)."""
    r = random.Random(seed)
    N = folds * per
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    v = []
    for j in range(rows + 1):
        t = j / rows
        for i in range(N + 1):
            u = i / N
            a = u * folds * 2 * math.pi + 0.45 * math.sin(t * 1.7 + ph[0]) + 0.8 * math.sin(u * 8 + ph[1])
            w = depth * (0.6 + 0.4 * min(1, t * 2.5)) * (0.8 + 0.3 * math.sin(u * 13 + ph[4]))
            v.append((x0 + (x1 - x0) * u + 0.4 * w * math.cos(a), y + w * (math.sin(a) + 0.25 * math.sin(2 * a + ph[2])), z1 + (z0 + hem * abs(math.sin(u * math.pi * hem * 40)) - z1) * t + (0.01 * math.sin(a) if j == rows else 0)))
    W = N + 1
    f = [(j * W + i, (j + 1) * W + i, (j + 1) * W + i + 1, j * W + i + 1) for j in range(rows) for i in range(N)]
    if (x1 > x0) == (face > 0):
        f = [q[::-1] for q in f]
    return mesh(v, f, m, name, smooth=180)


def cell(k):
    """Corner of a picture in the sheet of plates, and its size, as UVs."""
    return (k % 8) / 8, 1 - (k // 8 + 1) / 5, 1 / 8, 1 / 5


def tags(items, name):
    """Many small engraved plates in one mesh. items: (matrix, width, height, cell)."""
    v, f, uv = [], [], []
    for M, w, h, k in items:
        n = len(v)
        v += [tuple(M @ Vector(p)) for p in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))]
        f.append((n, n + 1, n + 2, n + 3))
        u0, v0, du, dv = cell(k)
        uv += [(u0, v0), (u0 + du, v0), (u0 + du, v0 + dv), (u0, v0 + dv)]
    o = mesh(v, f, plate_m, name)
    t = o.data.uv_layers.new(name="Tile")
    t.data.foreach_set("uv", [c for p in uv for c in p])
    o["own"] = True
    return o


# ---------------------------------------------------------------- the seat
def shell(w, lo, hi, r, nu, nv, front, rear, band, corner=4):
    """An upholstered pad: a cushioned face with rounded far corners, a band round it, a flatter back. Returns points (x, depth, along) and faces."""
    rows = [lo + (hi - r - lo) * j / nv for j in range(nv)] + [hi - r + r * math.sin(a) for a in np.linspace(0, math.pi / 2, corner + 1)]
    J, I = len(rows) - 1, nu
    v, f = [], []
    for j, z in enumerate(rows):
        half = w / 2 - r + math.sqrt(max(0, r * r - max(0, z - (hi - r)) ** 2))
        for i in range(I + 1):
            k = 2 * i / I - 1
            u = math.sin(k * math.pi / 2) * 0.5 + k * 0.5
            edge = (1 - abs(u) ** 5) * (1 - abs(2 * (z - lo) / (hi - lo) - 1) ** 7)
            v.append((half * u, front(u, (z - lo) / (hi - lo)) * math.sqrt(max(0, edge)), z))
    W = I + 1
    f += [(j * W + i, (j + 1) * W + i, (j + 1) * W + i + 1, j * W + i + 1) for j in range(J) for i in range(I)]
    loop = [i for i in range(I)] + [j * W + I for j in range(J)] + [J * W + i for i in range(I, 0, -1)] + [j * W for j in range(J, 0, -1)]
    N = len(loop)
    last = loop
    cz = (lo + hi) / 2
    for s, y in ((1.0, -band), (0.93, -band - rear * 0.75), (0.62, -band - rear)):
        n = len(v)
        v += [(v[q][0] * s, y, cz + (v[q][2] - cz) * s) for q in loop]
        new = list(range(n, n + N))
        f += [(last[i], last[(i + 1) % N], new[(i + 1) % N], new[i]) for i in range(N)]
        last = new
    f.append(tuple(last))
    return v, f, [v[q] for q in loop]


def back_at(x, y, z):
    """Lean and hug: the back tips away from the screen and curls round the sitter."""
    y = y + 0.30 * x * x
    a = math.radians(12)
    dz = z - 0.40
    return x, -0.085 + y * math.cos(a) - dz * math.sin(a), 0.40 + dz * math.cos(a) + y * math.sin(a)


HINGE = (0.0, 0.015, 0.425)


def pan_at(angle):
    a = math.radians(angle)

    def f(x, y, z):          # built lying flat, hinge at y 0
        return x, HINGE[1] + y * math.cos(a) - z * math.sin(a), HINGE[2] + y * math.sin(a) + z * math.cos(a)
    return f


def seat_back(rich, cloth):
    flute = (lambda u, v: 0.050 + 0.012 * v * (1 - v) * 4 - 0.010 * (1 - abs(math.sin(math.pi * 2.5 * (u + 1)))) ** 2) if rich else (lambda u, v: 0.052)
    NU = 34 if rich == 2 else 20
    v, f, rim = shell(0.505, 0.40, 0.955, 0.085, NU if rich else 6, 8 if rich else 3, flute, 0.016, 0.030, 12 if rich == 2 else 6 if rich else 4)
    ps = [mesh([back_at(*p) for p in v], f, cloth, "Back", smooth=55)]
    if rich:
        for off in (0.001, -0.030):
            ps.append(tube([back_at(p[0] * 1.004, off, p[2]) for p in rim[NU::1 if rich == 2 else 2] + rim[-1:]], 0.0055, cloth, "Piping", res=1 if rich == 2 else 0))
        k = box(0, 0, 0, 0.44, 0.008, 0.20, iron, 0.003, "Kick plate", 1)          # pressed plate where the shoes behind go
        bend(k.data, lambda x, y, z: back_at(x, y - 0.050, z + 0.41))
        ps.append(k)
        for x in (-0.195, 0.195):
            for z in (0.43, 0.585):
                ps.append(lathe([(0.0001, 0.004), (0.006, 0.003), (0.0085, 0.0)], brass, "Screw", 8, loc=back_at(x, -0.0535, z), rot=(math.pi / 2 + 0.2, 0, 0)))
    return ps


def seat_pan(rich, cloth, angle):
    flute = (lambda u, v: 0.046 + 0.010 * v - 0.008 * (1 - abs(math.sin(math.pi * 2.5 * (u + 1)))) ** 2) if rich else (lambda u, v: 0.048)
    NU = 34 if rich == 2 else 20
    v, f, rim = shell(0.470, 0.0, 0.435, 0.07, NU if rich else 6, 6 if rich else 3, flute, 0.010, 0.040, 12 if rich == 2 else 6 if rich else 3)
    at = pan_at(angle)
    lay = lambda p: at(p[0], p[2], p[1])
    ps = [mesh([lay(p) for p in v], [q[::-1] for q in f], cloth, "Cushion", smooth=55)]
    if rich:
        ps.append(tube([at(p[0] * 1.003, p[2], 0.0) for p in rim[NU::1 if rich == 2 else 2] + rim[-1:]], 0.0052, cloth, "Piping", res=1 if rich == 2 else 0))
        tray = box(0, 0.215, -0.062, 0.405, 0.37, 0.016, iron, 0.012, "Pressed pan", 2)
        bend(tray.data, lambda x, y, z: at(x, y + 0.215, z - 0.062))
        tray.location = (0, 0, 0)
        ps.append(tray)
        fan = []                                        # stamped in the steel: the house fan, seen when the seat is up
        for k in range(7):
            a = math.radians(-66 + 22 * k)
            c, s = math.sin(a), math.cos(a)
            e = lambda q, o, h: at(c * q + s * o, 0.075 + s * q - c * o, -0.0615 - h)
            r1 = 0.27 - 0.022 * abs(k - 3)
            fan.append(([e(0.05, -0.004, 0), e(0.05, 0.004, 0), e(r1, 0.020, 0), e(r1, -0.020, 0), e(0.055, 0, 0.004), e(r1 - 0.012, 0, 0.007)], [(4, 5, 3, 0), (1, 2, 5, 4), (2, 3, 5), (0, 1, 4)]))
        ps.append(soup(fan, iron, "Stamped fan", 30))
        for x in (-0.212, 0.212):                       # the spring that throws it up
            arm = box(x, 0.06, -0.05, 0.022, 0.20, 0.034, iron, 0.004, "Hinge arm", 1)
            arm.data = bend(arm.data, lambda a, b, c, x=x: at(a + x, b + 0.06, c - 0.05))
            arm.location = (0, 0, 0)
            ps.append(arm)
            ps.append(tube([(x * 0.93 + t * 0.0011 * (1 if x < 0 else -1), HINGE[1] + 0.013 * math.cos(t), HINGE[2] + 0.013 * math.sin(t)) for t in np.linspace(0, 19, 19)], 0.0022, steel, "Spring", res=0))
        ps.append(tube([(-0.245, HINGE[1], HINGE[2]), (0.245, HINGE[1], HINGE[2])], 0.0075, steel, "Hinge rod", res=1))
    return ps


def oak_arm(rich):
    """Turned down at the nose, hollowed a little where elbows have been."""
    if not rich:
        return box(0, 0.055, 0.603, 0.052, 0.36, 0.034, oak, 0.010, "Arm", 1)
    v, f = [], []
    secs = [(-0.150, 0.036, 0.026, 0.0), (-0.135, 0.046, 0.032, 0.0), (-0.02, 0.050, 0.030, -0.0015), (0.10, 0.056, 0.029, -0.0025), (0.19, 0.058, 0.032, -0.001), (0.232, 0.054, 0.036, -0.004), (0.252, 0.042, 0.030, -0.009), (0.258, 0.024, 0.016, -0.014)]
    prof = [(math.copysign(abs(math.cos(a)) ** 0.55, math.cos(a)), math.copysign(abs(math.sin(a)) ** 0.55, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    for y, w, h, dz in secs:
        v += [(c * w / 2, y, 0.622 + dz + s * h / 2) for c, s in prof]
    N = len(prof)
    f += [(j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N) for j in range(len(secs) - 1) for i in range(N)]
    f += [tuple(range(N)), tuple(range((len(secs) - 1) * N, len(secs) * N))[::-1]]
    return mesh(v, f, oak, "Arm", smooth=60)


def shear(o):
    """Feet are cut to the slope."""
    bend(o.data, lambda x, y, z: (x, y, z - SL * y * max(0.0, 1 - z / 0.3)))
    return o


MID = [(-0.235, 0), (0.185, 0), (0.185, 0.018), (0.085, 0.045), (0.050, 0.12), (0.045, 0.30), (0.085, 0.41), (0.165, 0.52), (0.195, 0.603), (-0.115, 0.603), (-0.185, 0.80), (-0.222, 0.80), (-0.165, 0.50), (-0.125, 0.35), (-0.110, 0.12), (-0.140, 0.045), (-0.235, 0.018)]
END = [(-0.255, 0), (0.225, 0), (0.225, 0.40), (0.205, 0.415), (0.205, 0.49), (0.180, 0.505), (0.180, 0.603), (-0.130, 0.603), (-0.190, 0.80), (-0.232, 0.80), (-0.205, 0.62), (-0.255, 0.60)]


def standard(rich):
    ps = [shear(poly(MID if rich else MID[:3] + MID[4:6] + MID[8:12] + MID[13:15] + MID[16:], 0.030, iron, "Standard", 0.004 if rich else 0, 2)), oak_arm(rich)]
    if rich:
        for x in (-1, 1):                               # hinge boss and its bolts, a bead down the web
            ps.append(lathe([(0.0001, 0.010), (0.017, 0.009), (0.024, 0.004), (0.026, 0.0)], iron, "Boss", 16, loc=(x * 0.015, HINGE[1], HINGE[2]), rot=(0, x * math.pi / 2, 0)))
            ps.append(shear(tube([(x * 0.015, -0.03, 0.05), (x * 0.015, -0.032, 0.34)], 0.005, iron, "Web bead", res=1)))
        for y in (-0.19, 0.145):
            ps.append(lathe([(0.0001, 0.012), (0.007, 0.011), (0.009, 0.0)], steel, "Floor bolt", 6, loc=(0, y, 0.014 - SL * y)))
    return ps


def end_standard(s, lamp_m):
    """The end of a row, facing the aisle: iron cast with a sun coming up, the lamp in the middle of it."""
    ps = [shear(poly(END, 0.026, iron, "End standard", 0.005, 2)), oak_arm(True)]
    X = s * 0.013
    inner = [(-0.232, 0.03), (0.202, 0.03), (0.202, 0.385), (0.182, 0.40), (0.182, 0.475), (0.157, 0.49), (0.157, 0.583), (-0.140, 0.583), (-0.182, 0.583), (-0.232, 0.575)]
    p = shear(poly(inner, 0.010, iron, "End panel", 0.003, 1))
    p.location = (X, 0, 0)
    ps.append(p)
    cx, cz, rays = -0.018, 0.115, []
    xs = s * 0.0175
    for k in range(11):
        a = math.radians(-85 + 17 * k)
        sn, cs = math.sin(a), math.cos(a)
        r1 = min(0.165 / max(abs(sn), 1e-6), 0.352 / max(cs, 1e-6), 0.352 if k % 2 == 0 else 0.29)
        w0, w1 = 0.005, 0.005 + r1 * (0.052 if k % 2 == 0 else 0.034)
        e = lambda q, o, h: (xs + s * h, cx + sn * q + cs * o, cz + cs * q - sn * o)
        q = [e(0.062, -w0, 0), e(0.062, w0, 0), e(r1, w1, 0), e(r1, -w1, 0), e(0.066, 0, 0.003), e(r1 - 0.008, 0, 0.008)]
        fs = [(4, 5, 3, 0), (1, 2, 5, 4), (2, 3, 5), (0, 1, 4)]
        rays.append((q, fs if s < 0 else [t[::-1] for t in fs]))
    ps.append(soup(rays, leaf, "Rays", 20))
    for z, d in ((0.045, 0.005), (0.060, 0.005)):
        ps.append(shear(box(X + s * 0.005, -0.015, z, 0.006, 0.40, 0.007, leaf, 0.002, "Band", 1)))
    # the lamp: a brass eyelid over a crumb of light
    hood = [(0.046 * math.cos(a), 0.046 * math.sin(a)) for a in np.linspace(0, math.pi, 13)]
    v = [(xs, cx + a, cz + b) for a, b in hood] + [(xs + s * 0.040, cx + a, cz + b - 0.004) for a, b in hood] + [(xs + s * 0.040, cx + a * 0.88, cz + b * 0.88 - 0.004) for a, b in hood] + [(xs, cx + a * 0.88, cz + b * 0.88) for a, b in hood]
    n = 13
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(3) for i in range(n - 1)]
    ps.append(mesh(v, f if s < 0 else [q[::-1] for q in f], brass, "Lamp hood", smooth=40))
    v, f = ball((0, 0, 0), 0.026, 5, 10)
    ps.append(mesh([(xs + s * 0.010 + p[0] * 0.7, cx + p[1], cz + 0.002 + p[2] * 0.6) for p in v], f, lamp_m, "Lamp glass", smooth=180))
    ps.append(box(xs + s * 0.002, -0.018, 0.507, 0.007, 0.060, 0.060, brass, 0.002, "Letter plate", 1))
    for y in (-0.21, 0.185):
        ps.append(lathe([(0.0001, 0.006), (0.006, 0.005), (0.008, 0.0)], brass, "Panel screw", 8, loc=(xs, y, 0.34), rot=(0, s * math.pi / 2, 0)))
    return ps


RICH, LIGHT = {}, {}
for tag, cloth in (("", seat_v), ("w", seat_w)):
    for a in (72, 79, 84, 46, 2):
        RICH[tag, a] = join(seat_back(True, cloth) + seat_pan(True, cloth, a), f"Seat {tag}{a}")
        if a != 46:
            LIGHT[tag, a] = join(seat_back(False, cloth) + seat_pan(False, cloth, a), f"Far seat {tag}{a}")
B14_BACK, B14_PAN = join(seat_back(2, seat_v), "B14 back"), join(seat_pan(2, seat_v, 79), "B14 pan")
STD, STD_L = join(standard(True), "Standard"), join(standard(False), "Far standard")
ENDS = {(s, on): join(end_standard(s, aisle_g if on else dull), f"End {s} {on}") for s in (-1, 1) for on in (0, 1)}
for d in (STD, RICH["", 79], LIGHT["", 79], STD_L, ENDS[1, 1]):
    print("   ", d.name, len(d.polygons), "faces")

ROWS, CY, PITCH, GAP = "ABCDEFGHJKLMN", 58.0, 1.10, 0.55
R0 = CY - 30.5
FIRST = 0.93                                            # from the middle of the aisle to the first standard


def seat_place(row, arc_):
    """Where a point `arc_` metres along a row stands, and how it is turned."""
    R = R0 + PITCH * row
    t = arc_ / R
    x, y = R * math.sin(t), CY - R * math.cos(t)
    return Vector((x, y, fz(y))), t


def arc_of(n):
    """Seats 1 to 24, left to right as the audience sees it. 12 and 13 are on the aisle."""
    return FIRST + GAP * (n - 12.5) if n > 12 else -(FIRST + GAP * (12.5 - n))


def near(row, n):
    aisle = n in (12, 13)
    return aisle or (row <= 2 and 11 <= n <= 17) or (row >= 11 and 11 <= n <= 14)


DOWN = {(3, 10), (7, 19), (0, 6), (10, 14), (5, 4), (11, 21), (4, 15), (8, 3)}      # springs gone, or something heavy left on them
HALF = {(2, 11), (6, 12), (12, 15)}
items, B14 = [], None
for r in range(13):
    for n in range(1, 25):
        p, t = seat_place(r, arc_of(n))
        rich = near(r, n)
        q = random.Random(r * 100 + n)
        tag = "w" if q.random() < 0.34 else ""
        a = 2 if (r, n) in DOWN else 46 if (r, n) in HALF and rich else q.choice((72, 79, 79, 84))
        turn = (0, 0, t)
        if (r, n) == (1, 14):
            B14 = (p, t, put(B14_BACK, "B14 back", p, turn), put(B14_PAN, "B14 pan", p, turn))
        else:
            put((RICH if rich else LIGHT)[tag, a], "Seat", p, turn)
        M = Matrix.Translation(p) @ Matrix.Rotation(t, 4, "Z")
        z = back_at(0, -0.0475, 0.885)
        items.append((M @ Matrix.Translation(z) @ Matrix.Rotation(math.radians(12), 4, "X"), 0.040, 0.040, n - 1))
    for side in (-1, 1):
        for k in range(13):
            p, t = seat_place(r, side * (FIRST + GAP * k))
            turn = (0, 0, t)
            if k in (0, 12):
                s = -side if k == 0 else side           # which way the aisle is
                on = (r, side, k) not in ((4, 1, 0), (9, -1, 0), (6, -1, 12), (2, 1, 12))
                put(ENDS[s, int(on)], "End standard", p, turn)
                M = Matrix.Translation(p) @ Matrix.Rotation(t, 4, "Z")
                items.append((M @ Matrix.Translation((s * 0.0235, -0.018, 0.537)) @ Matrix.Rotation(s * math.pi / 2, 4, "Z"), 0.052, 0.052, 24 + r))
                if on:
                    w = M @ Vector((s * 0.085, -0.018, 0.085))
                    light("point", w, 2100, 1.5 if k == 0 else 1.0, "night", 0.02)
            else:
                put(STD if near(r, 12 + k if side > 0 else 13 - k) or near(r, 13 + k if side > 0 else 12 - k) else STD_L, "Standard", p, turn)
tags(items, "Seat plates")


# ---------------------------------------------------------------- floor
AISLE = 0.86                                            # half the centre aisle
WX = 9.0
for y0, y1 in ((BACK, Y0), (Y0, Y1), (Y1, EDGE + 0.1)):
    quad([(-WX, y0, fz(y0) - 0.004), (WX, y0, fz(y0) - 0.004), (WX, y1, fz(y1) - 0.004), (-WX, y1, fz(y1) - 0.004)], under, "Seat floor")


def runner(x0, x1, y0, y1, edges=(1, 1)):
    ys = [y0] + [y for y in (Y0, Y1) if y0 < y < y1] + [y1]
    for a, b in zip(ys, ys[1:]):
        quad([(x0, a, fz(a) + 0.006), (x1, a, fz(a) + 0.006), (x1, b, fz(b) + 0.006), (x0, b, fz(b) + 0.006)], carpet, "Aisle carpet")
        for x, on in ((x0, edges[0]), (x1, edges[1])):
            if on:
                raked(bx(x - 0.016, x + 0.016, a, b, 0.0, 0.010, brass, 0.003, "Carpet bar"))


SIDE = 7.62
runner(-AISLE, AISLE, 16.05, 32.55)
for sx in (-1, 1):
    x0, x1 = sorted((sx * SIDE, sx * (WX - 0.03)))
    runner(x0, x1, 16.05, 32.55, (sx > 0, sx < 0))
quad([(-WX, BACK, HI + 0.006), (WX, BACK, HI + 0.006), (WX, 16.05, HI + 0.006), (-WX, 16.05, HI + 0.006)], carpet, "Back carpet")
quad([(-WX, 32.55, LOW + 0.006), (WX, 32.55, LOW + 0.006), (WX, EDGE, LOW + 0.006), (-WX, EDGE, LOW + 0.006)], carpet, "Front carpet")

# ---------------------------------------------------------------- the rail behind the last row, for people who like to stand
RR = CY - 16.35
for sx in (-1, 1):
    a0, a1 = AISLE + 0.10, 7.50
    plan = [(sx * RR * math.sin(q / RR), CY - RR * math.cos(q / RR)) for q in np.linspace(a0, a1, 25)]
    plan = plan if sx < 0 else plan[::-1]               # room side to the south
    plan = plan[::-1]
    for off, m, prof, nm in ((0, walnut, [(0.045, 0.0), (0.045, 0.98)], "Rail wall"), (0, walnut, [(-0.045, 0.98), (-0.045, -0.12)], "Rail wall"),
                             (0, ebony, [(0.047, 0.0), (0.062, 0.0), (0.062, 0.13), (0.047, 0.15)], "Rail plinth"),
                             (0, velvet, [(-0.075, 0.965), (-0.085, 0.985), (-0.085, 1.03), (-0.05, 1.055), (0.05, 1.055), (0.085, 1.03), (0.085, 0.985), (0.075, 0.965), (-0.075, 0.965)], "Rail pad"),
                             (0, brass, [(0.046, 0.935), (0.066, 0.938), (0.066, 0.955), (0.046, 0.958)], "Rail bead")):
        o = sweep(plan, prof, m, nm, 40, cap=(nm == "Rail pad"))
        bend(o.data, lambda x, y, z: (x, y, z + fz(y)))
    ny = offsets(plan)
    L = np.linspace(0, len(plan) - 1, 12)
    for i in range(11):
        i0, i1 = L[i], L[i + 1]
        p0 = Vector(plan[int(i0)]).lerp(Vector(plan[min(24, int(i0) + 1)]), i0 % 1)
        p1 = Vector(plan[int(i1)]).lerp(Vector(plan[min(24, int(i1) + 1)]), i1 % 1)
        mid, d = (p0 + p1) / 2, p1 - p0
        n = Vector((d.y, -d.x)).normalized()
        c = mid + n * 0.045
        box(c.x, c.y, fz(mid.y) + 0.22, d.length - 0.10, 0.018, 0.64, burr, 0.008, "Rail panel", 1, rot=(0, 0, math.atan2(d.y, d.x)))
    for p in (plan[0], plan[-1]):
        lathe([(0.075, 0), (0.075, 0.14), (0.062, 0.15), (0.062, 0.96), (0.078, 0.965), (0.088, 0.985), (0.088, 1.03), (0.05, 1.062), (0.0001, 1.066)], ebony, "Rail post", 20, loc=(p[0], p[1], fz(p[1])))
        lathe([(0.0635, 0.90), (0.069, 0.905), (0.069, 0.935), (0.0635, 0.94)], brass, "Post ring", 20, loc=(p[0], p[1], fz(p[1])))

# ---------------------------------------------------------------- side walls: bays of ribbed gold plaster between dark pilasters
BAYS = [BACK, 16.4, 19.4, 22.4, 25.4, 28.4, 31.4]
CORN = 7.45


def torch(x, y, z, turn, big=1.0, lamp=34, on=True):
    """A tall sheaf of folded glass on a long brass stem, as in the picture of the house."""
    e = put(None, "Torch", (x, y, z), (0, 0, turn), big)
    v, f, uv, ribs_ = [], [], [], []
    for k in range(9):
        a = math.radians(-34 + 8.5 * k)
        out = 0.075 + 0.055 * math.cos(math.radians(-80 + 20 * k))
        tall = 0.62 - 0.022 * (k - 4) ** 2
        w0, w1 = 0.017, 0.046
        n = len(v)
        for t, w in ((0, w0), (0.55, (w0 + w1) / 2 * 1.05), (0.88, w1), (1, w1 * 0.35)):
            c = Vector((math.sin(a) * tall * t * 0.62 + (k - 4) * 0.010, -out - 0.05 * t, tall * t))
            for s in (-1, 0, 1):
                v.append((c.x + s * w * math.cos(a), c.y - (0.014 if s == 0 else 0), c.z - s * w * math.sin(a)))
                uv.append(((s + 1) / 2, 0.08 + t * 0.9))
        for j in range(3):
            for i in range(2):
                f.append((n + j * 3 + i, n + j * 3 + i + 1, n + (j + 1) * 3 + i + 1, n + (j + 1) * 3 + i))
        top = Vector(v[n + 10])
        ribs_.append(tube([v[n + 1], v[n + 4], v[n + 7], (top.x, top.y - 0.002, top.z + 0.012)], 0.0042, brass, "Glass rib", res=1))
    g = mesh(v, f, lit_glass if on else dull, "Torch glass", smooth=30)
    if on:
        t = g.data.uv_layers.new(name="Tile")
        t.data.foreach_set("uv", [c for q in f for i in q for c in uv[i]])
        g["own"] = True
    ps = [g] + ribs_
    ps.append(lathe([(0.0001, -0.62), (0.010, -0.60), (0.016, -0.50), (0.022, -0.36), (0.030, -0.34), (0.030, -0.31), (0.036, -0.20), (0.050, -0.18), (0.050, -0.145), (0.062, -0.06), (0.080, -0.045), (0.080, -0.015), (0.095, 0.0), (0.095, 0.02), (0.05, 0.03)], brass, "Torch stem", 16, loc=(0, -0.10, 0)))
    ps.append(box(0, -0.012, -0.42, 0.13, 0.024, 0.80, leaf, 0.006, "Torch plate", 1))
    ps.append(box(0, -0.02, -0.34, 0.075, 0.03, 0.64, bronze, 0.006, "Torch plate", 1))
    ps.append(box(0, -0.055, -0.10, 0.03, 0.09, 0.03, brass, 0.005, "Torch arm", 1))
    for p in ps:
        p.parent = e
    if on:
        n = Matrix.Rotation(turn, 3, "Z") @ Vector((0, -0.34, 0.30))
        light("point", (x + n.x * big, y + n.y * big, z + n.z * big), 2250, lamp, "lit", 0.12)


for sx in (-1, 1):
    X = sx * WX
    inw = -sx
    for i, (y0, y1) in enumerate(zip(BAYS, BAYS[1:])):
        # dado
        def dado(a, b, z0, z1, t0, t1, m, bevel, nm):
            return raked(bx(*sorted((X + inw * t0, X + inw * t1)), a, b, z0, z1, m, bevel, nm))
        dado(y0, y1, 0, 0.17, 0, 0.034, ebony, 0.008, "Skirting")
        dado(y0, y1, 0.17, 0.186, 0, 0.026, brass, 0.004, "Skirting bead")
        dado(y0, y1, 0.186, 1.18, 0, 0.018, walnut, 0, "Dado")
        for k in range(3):
            w = (y1 - y0 - 0.4) / 3
            a = y0 + 0.2 + k * w
            dado(a + 0.06, a + w - 0.06, 0.28, 1.08, 0.018, 0.031, burr, 0.009, "Dado panel")
        dado(y0, y1, 1.18, 1.215, 0, 0.055, ebony, 0.008, "Dado rail")
        dado(y0, y1, 1.215, 1.232, 0, 0.040, brass, 0.004, "Dado bead")
        # ribbed plaster, with a tall damask panel let into the middle
        low = lambda x, y: fz(y) + 1.23
        c, half = (y0 + y1) / 2, 0.62
        box_bay = i >= 4
        for a, b in ([(y0, c - half - 0.10), (c + half + 0.10, y1)] if not box_bay else [(y0, y1)]):
            p, q = ((X, b), (X, a)) if sx > 0 else ((X, a), (X, b))
            fluted(p, q, low, CORN, gold, 0.155, 0.034)
        if not box_bay:
            bx(*sorted((X, X + inw * 0.02)), c - half - 0.10, c + half + 0.10, fz(c) + 1.10, CORN, damask, 0, "Damask")
            for s_ in (0, 1, 2):                        # stepped gilt frame, three setbacks at the head
                h, w = CORN - 0.42 - 0.16 * (2 - s_), half + 0.02 - 0.0 * s_
                for e in (-1, 1):
                    yy = c + e * (half + 0.075 - 0.055 * s_)
                    bx(*sorted((X, X + inw * (0.075 - 0.018 * s_))), yy - 0.022, yy + 0.022, fz(c) + 1.22 + (0.03 if e < 0 else -0.03), CORN - 0.12 - 0.14 * s_, leaf if s_ != 1 else ebony, 0.007, "Panel frame")
                yy = half + 0.097 - 0.055 * s_
                bx(*sorted((X, X + inw * (0.075 - 0.018 * s_))), c - yy, c + yy, CORN - 0.12 - 0.14 * s_ - 0.044, CORN - 0.12 - 0.14 * s_, leaf if s_ != 1 else ebony, 0.007, "Panel frame")
            torch(X + inw * 0.03, c, fz(c) + 3.0, -sx * math.pi / 2 if sx > 0 else math.pi / 2, 1.05, 42, on=(sx, i) != (1, 1))
    for y in BAYS[1:]:                                 # pilasters: ebony with brass reeds, stepped caps
        z0 = fz(y)
        for t, w in ((0.05, 0.44), (0.085, 0.34), (0.115, 0.22)):
            bx(*sorted((X, X + inw * t)), y - w / 2, y + w / 2, z0 - 0.03, CORN - 0.10 - (0.44 - w) * 1.4, ebony, 0.008, "Pilaster")
        for k in (-1, 0, 1):
            tube([(X + inw * 0.118, y + k * 0.062, z0 + 0.5), (X + inw * 0.118, y + k * 0.062, CORN - 0.75)], 0.012, brass, "Reed", res=1)
        bx(*sorted((X, X + inw * 0.135)), y - 0.25, y + 0.25, z0 - 0.02, z0 + 0.34, ebony, 0.012, "Pilaster foot")
        for k in range(4):
            bx(*sorted((X, X + inw * (0.10 + 0.035 * k))), y - 0.17 - 0.035 * k, y + 0.17 + 0.035 * k, CORN - 0.46 + 0.115 * k, CORN - 0.37 + 0.115 * k, leaf if k % 2 == 0 else ebony, 0.008, "Pilaster cap")

# ---------------------------------------------------------------- splayed walls either side of the stage, all gold
PX, PY = 7.92, 34.25                                    # outer edge of the arch
for sx in (-1, 1):
    a, b = (sx * WX, Y1), (sx * PX, PY)
    p, q = (b, a) if sx > 0 else (a, b)
    fluted(p, q, LOW, CORN, leaf, 0.20, 0.060, 5, "Gold column", swell=True)
    d = (Vector(b) - Vector(a)).normalized()
    n = Vector((d.y, -d.x)) * (-1 if sx > 0 else 1)
    n = n if n.x * sx < 0 else -n
    turn = math.atan2(n.y, n.x) + math.pi / 2
    mid = Vector(a).lerp(Vector(b), 0.5)
    for w, t, m, z1 in ((1.10, 0.085, ebony, 6.55), (0.94, 0.105, damask, 6.42)):
        c = mid + n * t / 2
        box(c.x, c.y, LOW, w, t, z1 - LOW, m, 0.01 if m is ebony else 0, "Splay panel", 1, rot=(0, 0, turn))
    for k in range(3):
        for e in (-1, 1):
            c = mid + n * 0.115 + d * e * (0.50 + 0.06 * k)
            box(c.x, c.y, LOW, 0.036, 0.05, 7.75 + 0.18 * k, leaf if k != 1 else brass, 0.008, "Splay fin", 1, rot=(0, 0, turn))
    c = mid + n * 0.12
    for k in range(4):
        box(c.x, c.y, 6.30 + 0.10 * k, 1.0 - 0.18 * k, 0.09 + 0.02 * k, 0.08, leaf if k % 2 == 0 else ebony, 0.008, "Splay head", 1, rot=(0, 0, turn))
    torch(c.x - n.x * 0.01, c.y - n.y * 0.01, 3.35, turn, 1.55, 120)
    c2 = mid + n * 0.12
    torch(c2.x - n.x * 0.01, c2.y - n.y * 0.01, 0.62, turn, 0.95, 48)

# ---------------------------------------------------------------- cornice and cove along the sides
for sx in (-1, 1):
    path = [(sx * PX, PY), (sx * WX, Y1), (sx * WX, BACK)]
    path = path if sx > 0 else path[::-1]
    for m, prof, nm in ((leaf, [(0.0, CORN - 0.02), (0.10, CORN), (0.10, CORN + 0.05), (0.16, CORN + 0.07), (0.16, CORN + 0.12)], "Cornice"),
                        (gold, [(0.16, CORN + 0.12), (0.20, CORN + 0.14), (0.26, CORN + 0.24), (0.38, CORN + 0.32), (0.38, CORN + 0.36)], "Cornice"),
                        (leaf, [(0.38, CORN + 0.36), (0.41, CORN + 0.37), (0.41, CORN + 0.42), (0.36, CORN + 0.44)], "Cornice lip"),
                        (gold, [(0.36, CORN + 0.44), (0.05, CORN + 0.42)], "Cornice top"),
                        (roof, [(0.02, CORN + 0.40)] + [(0.02 + 0.75 * (1 - math.cos(a)), CORN + 0.62 + 0.915 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9)], "Cove")):
        sweep(path, prof, m, nm, 40)
    sweep(path, [(0.20, CORN + 0.45), (0.224, CORN + 0.45), (0.224, CORN + 0.474), (0.20, CORN + 0.474), (0.20, CORN + 0.45)], oval_g, "Cove tube", 60)

# ---------------------------------------------------------------- ceiling: flat plaster, and hung under it a great stepped oval
OX, OY, OA, OB = 0.0, 24.0, 6.7, 8.3
CX_ = WX - 0.76


def ellipse(off, z, seg=96):
    out = []
    for t in np.linspace(0, 2 * math.pi, seg, endpoint=False):
        c, s = math.cos(t), math.sin(t)
        n = Vector((c / OA, s / OB)).normalized()
        out.append((OX + OA * c + n.x * off, OY + OB * s + n.y * off, z))
    return out


def oval(prof, m, name, smooth=30, seg=96):
    v = [p for o, z in prof for p in ellipse(o, z, seg)]
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(prof) - 1) for i in range(seg)]
    return mesh(v, f, m, name, smooth=smooth)


quad([(-WX, BACK, TOP), (-WX, PY + 0.02, TOP), (WX, PY + 0.02, TOP), (WX, BACK, TOP)], roof, "Ceiling")
oval([(-0.30, 8.86), (0.0, 8.84), (0.03, 8.80), (0.03, 8.72)], gold, "Oval edge")
oval([(0.03, 8.72), (0.055, 8.715), (0.055, 8.66), (0.02, 8.64)], leaf, "Oval lip")
oval([(0.02, 8.64), (-0.95, 8.64)], roof, "Oval soffit")
for k in range(3):
    o, z = -0.95 - 0.62 * k, 8.64 + 0.075 * k
    oval([(o + 0.03, z), (o + 0.02, z - 0.022), (o - 0.02, z - 0.022), (o - 0.025, z)], leaf, "Oval lip")
    oval([(o - 0.025, z), (o - 0.025, z + 0.075), (o - 0.62 + 0.03, z + 0.075)], roof if k != 1 else gold, "Oval step")
o = -0.95 - 0.62 * 3
oval([(o + 0.04, 8.865), (o + 0.02, 8.835), (o - 0.03, 8.835), (o - 0.04, 8.875), (o + 0.10, 8.89)], leaf, "Oval lip")
for off, z in ((-0.16, 8.885), (o + 0.13, 8.925)):
    oval([(off, z), (off - 0.022, z), (off - 0.022, z + 0.022), (off, z + 0.022), (off, z)], oval_g, "Cove tube", 60)
for k in range(40):                                    # sunburst round the lamp, long and short, following the oval
    a = 2 * math.pi * k / 40
    c, s = math.cos(a), math.sin(a)
    r1 = 1 / math.hypot(c / 3.55, s / 5.15) * (0.93 if k % 2 == 0 else 0.70)
    w = 0.045 if k % 2 == 0 else 0.026
    e = lambda q, o_, z: (OX + c * q - s * o_, OY + s * q + c * o_, z)
    r0 = 0.62
    mesh([e(r0, -w * 0.4, TOP - 0.002), e(r0, w * 0.4, TOP - 0.002), e(r1, w, TOP - 0.002), e(r1, -w, TOP - 0.002), e(r0, 0, TOP - 0.022), e(r1 - 0.03, 0, TOP - 0.03)], [(0, 3, 5, 4), (4, 5, 2, 1), (3, 2, 5), (0, 4, 1)], leaf, "Ceiling ray", smooth=20)
# air grilles in the soffit, blackened by a century of cigarettes
for k in range(16):
    a = 2 * math.pi * (k + 0.5) / 16
    n = Vector((math.cos(a) / OA, math.sin(a) / OB)).normalized()
    x, y = OX + OA * math.cos(a) - n.x * 0.47, OY + OB * math.sin(a) - n.y * 0.47
    e = put(None, "Grille", (x, y, 8.64), (0, 0, math.atan2(n.y, n.x) + math.pi / 2))
    box(0, 0, -0.012, 0.72, 0.30, 0.012, leaf, 0.004, "Grille frame", 1).parent = e
    box(0, 0, -0.014, 0.64, 0.22, 0.004, rubber, 0, "Grille dark", 1).parent = e
    for j in range(7):
        box(-0.27 + j * 0.09, 0, -0.02, 0.022, 0.22, 0.01, leaf, 0, "Grille bar", 1).parent = e


def big_light(x, y):
    """Four tiers of glass staves in gilt hoops, wide and shallow so the beam passes under it."""
    lathe([(0.0001, 8.86), (0.30, 8.87), (0.42, 8.91), (0.46, 8.95), (0.58, 8.96), (0.60, 9.0)], leaf, "Lamp rose", 40, loc=(x, y, 0))
    v, f, uv = [], [], []
    for r, z0, h, n in ((1.42, 8.42, 0.30, 52), (1.06, 8.22, 0.27, 40), (0.70, 8.04, 0.25, 28), (0.34, 7.89, 0.21, 14)):
        for k in range(n):
            a0, am, a1 = (2 * math.pi * (k + q) / n for q in (0.06, 0.5, 0.94))
            b = len(v)
            for zz, rr, t in ((z0, r * 0.93, 0.05), (z0 + 0.035, r * 0.985, 0.2), (z0 + h, r, 0.75)):
                for a, q, u in ((a0, 1.0, 0), (am, 1.016, 0.5), (a1, 1.0, 1)):
                    v.append((x + rr * q * math.cos(a), y + rr * q * math.sin(a), zz))
                    uv.append((u, t))
            for j in range(2):
                for i in range(2):
                    f.append((b + j * 3 + i, b + j * 3 + i + 1, b + j * 3 + i + 4, b + j * 3 + i + 3))
        for q, w in ((-0.012, 0.95), (0.018, 1.0), (h - 0.006, 1.012)):
            lathe([(r * w - 0.012, z0 + q - 0.010), (r * w + 0.012, z0 + q - 0.010), (r * w + 0.018, z0 + q), (r * w + 0.012, z0 + q + 0.012), (r * w - 0.012, z0 + q + 0.012)], leaf, "Lamp hoop", 52, loc=(x, y, 0))
        lathe([(r * 0.93, z0 - 0.004), (r * 0.70, z0 - 0.004)], dull, "Lamp shelf", 40, loc=(x, y, 0))
        for k in range(8):
            a = 2 * math.pi * k / 8
            tube([(x + r * 1.02 * math.cos(a), y + r * 1.02 * math.sin(a), z0 - 0.01), (x + r * 1.025 * math.cos(a), y + r * 1.025 * math.sin(a), z0 + h + 0.03), (x + r * 0.5 * math.cos(a), y + r * 0.5 * math.sin(a), 8.93)], 0.008, leaf, "Lamp rod", res=1)
    g = mesh(v, f, lit_glass, "Lamp staves", smooth=30)
    t = g.data.uv_layers.new(name="Tile")
    t.data.foreach_set("uv", [c for q in f for i in q for c in uv[i]])
    g["own"] = True
    lathe([(0.0001, 7.76), (0.02, 7.77), (0.035, 7.80), (0.02, 7.83), (0.05, 7.86), (0.24, 7.885), (0.31, 7.89)], leaf, "Lamp finial", 28, loc=(x, y, 0))
    light("point", (x, y, 7.60), 2400, 520, "lit", 0.55)
    light("area", (0, 25, 8.55), 2500, 620, "lit", 11.0, aim=(0, 25, 0), size_y=16.0)
    light("point", (x, y, 8.80), 2400, 60, "lit", 0.3)


big_light(OX, OY)


# ---------------------------------------------------------------- two boxes each side, the far one lower
def tub(X, inw, yc, prof, m, name, smooth=35, seg=26, a=1.30, b=1.36):
    pts = [(inw * a * abs(math.cos(t)) ** 0.80, b * math.copysign(abs(math.sin(t)) ** 0.92, math.sin(t))) for t in np.linspace(-math.pi / 2, math.pi / 2, seg + 1)]
    n = seg + 1
    v = [(X + s * px, yc + s * py, z) for s, z in prof for px, py in pts]
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(seg)]
    if inw < 0:
        f = [q[::-1] for q in f]
    return mesh(v, f, m, name, smooth=smooth)


for sx in (-1, 1):
    X, inw = sx * WX, -sx
    for yc, z in ((29.9, 2.25), (26.9, 3.35)):
        T = lambda prof, m, nm, **k: tub(X, inw, yc, [(s, z + q) for s, q in prof], m, nm, **k)
        T([(0.0, -0.74), (0.20, -0.74), (0.22, -0.66), (0.40, -0.65)], leaf, "Box boss")
        T([(0.40, -0.65), (0.44, -0.55), (0.62, -0.53), (0.68, -0.42), (0.84, -0.39), (0.92, -0.25), (0.97, -0.16), (0.985, -0.05)], plaster, "Box bowl")
        T([(0.985, -0.05), (1.03, -0.04), (1.035, 0.0), (1.01, 0.02), (1.03, 0.04), (1.03, 0.07), (0.995, 0.08)], leaf, "Box band")
        T([(0.995, 0.08), (1.0, 0.28)], plaster, "Box front")
        T([(1.0, 0.28), (1.018, 0.285), (1.018, 0.31), (1.0, 0.315), (1.0, 0.335), (1.018, 0.34), (1.018, 0.365), (1.0, 0.37)], leaf, "Box band")
        T([(1.0, 0.37), (1.0, 0.60)], plaster, "Box front")
        T([(1.0, 0.60), (1.035, 0.61), (1.04, 0.64), (1.01, 0.66)], leaf, "Box band")
        T([(1.01, 0.66), (1.045, 0.67), (1.05, 0.71), (1.0, 0.745), (0.93, 0.74), (0.90, 0.70), (0.91, 0.60)], velvet, "Box pad")
        T([(0.91, 0.60), (0.91, 0.0), (0.0, 0.0)], damask, "Box inside")
        for k, q in enumerate((0.90, 0.98)):
            T([(0.985, q), (1.0, q - 0.013), (1.013, q), (1.0, q + 0.013), (0.985, q)], brass, "Box rail", smooth=70, seg=20)
        for t in np.linspace(-math.pi / 2, math.pi / 2, 9)[1:-1]:
            p = (X + inw * 1.30 * abs(math.cos(t)) ** 0.80, yc + 1.36 * math.copysign(abs(math.sin(t)) ** 0.92, math.sin(t)))
            tube([(*p, z + 0.72), (*p, z + 0.98)], 0.009, brass, "Box post", res=1)
        # the way in: a dark doorway between curtains
        bx(*sorted((X, X + inw * 0.045)), yc - 0.95, yc + 0.95, z, z + 2.62, wool, 0, "Box dark")
        for k in range(3):
            w = 0.98 + 0.07 * k
            for e in (-1, 1):
                bx(*sorted((X, X + inw * (0.13 - 0.03 * k))), yc + e * w - 0.035, yc + e * w + 0.035, z, z + 2.80 - 0.12 * k, leaf if k != 1 else ebony, 0.008, "Box frame")
            bx(*sorted((X, X + inw * (0.13 - 0.03 * k + 0.05))), yc - 0.98 + 0.22 * k, yc + 0.98 - 0.22 * k, z + 2.62 + 0.11 * k, z + 2.73 + 0.11 * k, leaf if k != 1 else ebony, 0.008, "Box head")
        for e in (-1, 1):
            c = cloth_strip(-0.30, 0.30, 0, z + 0.01, z + 2.60, 0.045, 6, velvet, "Box curtain", seed=int(yc * 7 + e + sx), rows=5, per=6)
            c.rotation_euler, c.location = (0, 0, -sx * math.pi / 2 if sx > 0 else math.pi / 2), (X + inw * 0.10, yc + e * 0.64, 0)
        for e, tw in ((-0.36, 0.22), (0.38, 0.05)):
            put(LIGHT["", 79 if e < 0 else 2], "Box seat", (X + inw * 0.62, yc + e, z + 0.02), (0, 0, inw * -(0.55 + tw)))
        lathe([(0.0001, -0.785), (0.07, -0.78), (0.13, -0.765), (0.16, -0.742)], hot, "Box lamp", 20, loc=(X + inw * 0.40, yc, z))
        light("spot", (X + inw * 0.42, yc, z - 0.80), 2350, 60, "lit", 0.10, aim=(X + inw * 0.55, yc, -1), angle=125, blend=0.9)
        light("point", (X + inw * 0.45, yc, z + 2.2), 2300, 9, "lit", 0.10)

# ---------------------------------------------------------------- back wall: two pairs of doors below, the projection ports up under the ceiling
DOORW, DOORH = 1.04, 2.52
PORTS = [(-0.18, 0.18, 8.46, 8.78), (-2.58, -2.22, 8.46, 8.78), (0.62, 1.92, 8.36, 8.98), (-4.95, -4.45, 8.36, 8.86)]     # agreed with upstairs
holes = [(sx * 2.6 - DOORW, sx * 2.6 + DOORW, HI, HI + DOORH) for sx in (-1, 1)] + PORTS
xs = sorted({-WX, WX, *[h[0] for h in holes], *[h[1] for h in holes]})
zs = sorted({HI, TOP, 7.6, *[h[2] for h in holes], *[h[3] for h in holes]})
v, f = [], []
for x0, x1 in zip(xs, xs[1:]):
    for z0, z1 in zip(zs, zs[1:]):
        if any(h[0] <= x0 and x1 <= h[1] and h[2] <= z0 and z1 <= h[3] for h in holes):
            continue
        f.append(tuple(range(len(v), len(v) + 4)))
        v += [(x1, BACK, z0), (x0, BACK, z0), (x0, BACK, z1), (x1, BACK, z1)]
mesh(v, f, gold, "Back wall")
for x0, x1, dado_ in ((-WX, -4.06, 1), (-1.14, 1.14, 1), (4.06, WX, 1), (-4.06, -1.14, 0), (1.14, 4.06, 0)):
    lo = HI + 1.23 if dado_ else HI + 3.62
    fluted((x1, BACK + 0.002), (x0, BACK + 0.002), lo, 7.32, gold, 0.155, 0.030, swell=True)
    if dado_:
        bx(x0, x1, BACK, BACK + 0.034, HI, HI + 0.17, ebony, 0.008, "Skirting")
        bx(x0, x1, BACK, BACK + 0.026, HI + 0.17, HI + 0.186, brass, 0.004, "Skirting bead")
        bx(x0, x1, BACK, BACK + 0.018, HI + 0.186, HI + 1.18, walnut, 0, "Dado")
        n = max(2, round((x1 - x0) / 1.0))
        for k in range(n):
            a = x0 + (x1 - x0) * k / n
            bx(a + 0.07, a + (x1 - x0) / n - 0.07, BACK + 0.018, BACK + 0.031, HI + 0.28, HI + 1.08, burr, 0.009, "Dado panel")
        bx(x0, x1, BACK, BACK + 0.055, HI + 1.18, HI + 1.215, ebony, 0.008, "Dado rail")
        bx(x0, x1, BACK, BACK + 0.040, HI + 1.215, HI + 1.232, brass, 0.004, "Dado bead")
for x in (-6.7, -4.32, -0.93, 0.93, 4.32, 6.7):
    for t, w in ((0.06, 0.40), (0.095, 0.30), (0.12, 0.19)):
        bx(x - w / 2, x + w / 2, BACK, BACK + t, HI, 7.22 - (0.40 - w) * 1.4, ebony, 0.008, "Pilaster")
    for k in (-1, 0, 1):
        tube([(x + k * 0.054, BACK + 0.123, HI + 0.5), (x + k * 0.054, BACK + 0.123, 6.7)], 0.011, brass, "Reed", res=1)
    bx(x - 0.23, x + 0.23, BACK, BACK + 0.14, HI, HI + 0.34, ebony, 0.012, "Pilaster foot")
    for k in range(4):
        bx(x - 0.15 - 0.03 * k, x + 0.15 + 0.03 * k, BACK, BACK + 0.10 + 0.03 * k, 6.86 + 0.115 * k, 6.95 + 0.115 * k, leaf if k % 2 == 0 else ebony, 0.008, "Pilaster cap")
for x, w in ((0.0, 0.52), (-5.51, 0.72), (5.51, 0.72), (-7.95, 0.70), (7.95, 0.70)):       # damask let in between them
    bx(x - w, x + w, BACK, BACK + 0.045, HI + 1.232, 6.62, damask, 0, "Damask")
    for s_ in range(3):
        q, o, m = w + 0.045 - 0.05 * s_, 0.075 - 0.012 * s_, leaf if s_ != 1 else ebony
        for e in (-1, 1):
            bx(x + e * q - 0.02, x + e * q + 0.02, BACK, BACK + o, HI + 1.232, 6.66 - 0.12 * s_, m, 0.007, "Panel frame")
        bx(x - q - 0.02, x + q + 0.02, BACK, BACK + o, 6.62 - 0.12 * s_, 6.66 - 0.12 * s_, m, 0.007, "Panel frame")
for k, (z0, z1, o, m) in enumerate(((7.30, 7.38, 0.10, leaf), (7.38, 7.46, 0.16, ebony), (7.46, 7.58, 0.24, leaf))):
    bx(-WX, WX, BACK, BACK + o, z0, z1, m, 0.010, "Back cornice")
for x0, x1, z0, z1 in PORTS:                            # bronze frames, a lip of soot over the two that burned carbon
    w = 0.055
    for a, b, c, d in ((x0 - w, x1 + w, z0 - w, z0), (x0 - w, x1 + w, z1, min(z1 + w, TOP - 0.001)), (x0 - w, x0, z0, z1), (x1, x1 + w, z0, z1)):
        bx(a, b, BACK - 0.02, BACK + 0.035, c, d, bronze, 0.006, "Port frame")
    bx(x0, x1, BACK - 0.012, BACK - 0.006, z0, z1, pane, 0, "Port glass")
bx(-6.2, 2.9, BACK, BACK + 0.012, 7.95, 8.02, leaf, 0.004, "Port line")
gl = [bx(-0.40, 0.40, BACK - 0.36, BACK - 0.35, 8.30, 8.95, booth_g, 0, "Booth glimpse"), bx(0.50, 2.05, BACK - 0.36, BACK - 0.35, 8.25, 8.99, booth_g, 0, "Booth glimpse"),
      lathe([(0.0001, 0.0), (0.062, 0.0)], port_g, "Projector lens", 24, loc=(0, BACK - 0.05, 8.62), rot=(-math.pi / 2, 0, 0)),
      lathe([(0.060, -0.10), (0.060, 0.012), (0.082, 0.014), (0.086, -0.10)], plastic, "Lens barrel", 24, loc=(0, BACK - 0.05, 8.62), rot=(-math.pi / 2, 0, 0)),
      bx(-2.60, -2.20, BACK - 0.05, BACK - 0.04, 8.44, 8.80, steel, 0, "Port shutter"), bx(-5.0, -4.4, BACK - 0.08, BACK - 0.07, 8.3, 8.9, plastic, 0, "Booth glimpse")]
node("glimpse.booth", gl)
light("point", (0, BACK + 0.16, 8.62), (1.0, 0.62, 0.36), 9, "screen", 0.03)
light("spot", (0, BACK + 0.10, 8.62), (1.0, 0.62, 0.36), 55, "screen", 0.05, aim=(0, 37, 3.9), angle=27, blend=0.5)
light("area", (1.27, BACK + 0.10, 8.66), 2300, 700, "night", 1.2, aim=(1.27, 20, 5.0), size_y=0.5)
FUTB = "/System/Library/Fonts/Supplemental/Futura.ttc"
for sx in (-1, 1):
    cx = sx * 2.6
    for k, (o, w, m) in enumerate(((0.10, 0.12, ebony), (0.135, 0.10, leaf), (0.10, 0.09, ebony), (0.07, 0.10, leaf))):
        x = DOORW + sum((0.12, 0.10, 0.09, 0.10)[:k])
        for e in (-1, 1):
            bx(*sorted((cx + e * x, cx + e * (x + w))), BACK, BACK + o, HI, HI + DOORH + 0.12 + 0.20 * (3 - k), m, 0.009, "Door surround")
    for k in range(5):                                  # a head in five setbacks with a gilt fan on it
        bx(cx - 1.14 + 0.18 * k, cx + 1.14 - 0.18 * k, BACK, BACK + 0.15 - 0.012 * k, HI + DOORH + 0.02 + 0.13 * k + (0.0 if k else 0.0), HI + DOORH + 0.15 + 0.13 * k, ebony if k % 2 == 0 else leaf, 0.009, "Door head")
    rays = []
    for k in range(11):
        a = math.radians(-75 + 15 * k)
        e = lambda q, o, h: (cx + math.sin(a) * q + math.cos(a) * o, BACK + 0.02 + h, HI + 3.20 + math.cos(a) * q - math.sin(a) * o)
        r1 = 0.62 if k % 2 else 0.80
        rays.append(([e(0.16, -0.012, 0), e(0.16, 0.012, 0), e(r1, 0.036, 0), e(r1, -0.036, 0), e(0.17, 0, 0.02), e(r1 - 0.02, 0, 0.055)], [(4, 5, 3, 0), (1, 2, 5, 4), (2, 3, 5), (0, 1, 4)]))
    soup(rays, leaf, "Door fan", 20)
    box(cx, BACK + 0.20, HI + 2.64, 0.44, 0.09, 0.20, plastic, 0.010, "Exit box", 2)
    letters("EXIT", 0.125, exit_red, FUTB, 0, 0.001, 0, loc=(cx, BACK + 0.2465, HI + 2.693), rot=(math.pi / 2, 0, math.pi))
    light("area", (cx, BACK + 0.30, HI + 2.74), (1.0, 0.055, 0.025), 45, "night", 0.40, aim=(cx * 0.7, 19, 0.0), size_y=0.14)
for x in (0.0, -5.51, 5.51, -7.95, 7.95):
    torch(x, BACK + 0.04, HI + 2.75, math.pi, 1.0, 70, on=x != 7.95)
light("area", (0, BACK + 0.5, 6.9), 2350, 170, "lit", 9.0, aim=(0, 22, 0), size_y=0.4)

# ---------------------------------------------------------------- the proscenium: gold in steps, fluted right round
AW, AZ, AR = 6.75, 7.28, 1.35                           # half width, height and corner of the opening


def arch_path(o, steps=11):
    r = AR + o
    p = [(AW + o, STAGE), (AW + o, 2.2), (AW + o, AZ - AR)]
    p += [(AW - AR + r * math.cos(a), AZ - AR + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, steps + 1)[1:]]
    p += [(3.0, AZ + o), (1.2, AZ + o)]
    return p + [(-x, z) for x, z in p[::-1]]


def arch(prof, m, name, smooth=40):
    rings_ = [[(x, y, z) for x, z in arch_path(o)] for o, y in prof]
    n = len(rings_[0])
    v = [p for q in rings_ for p in q]
    f = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(prof) - 1) for i in range(n - 1)]
    return mesh(v, f, m, name, smooth=smooth)


def swell(o0, o1, y, n, d, seg=5):
    return [(o0 + (o1 - o0) * (i + j / seg) / n, y - d * math.sin(math.pi * j / seg)) for i in range(n) for j in range(seg)] + [(o1, y)]


arch([(0, 35.5), (0, 34.98), (0.015, 34.955), (0.115, 34.955), (0.13, 34.94), (0.13, 34.82)], leaf, "Arch inner")
arch(swell(0.13, 0.66, 34.82, 5, 0.052), gold, "Arch flutes")
arch([(0.66, 34.82), (0.66, 34.64), (0.675, 34.62), (0.735, 34.62), (0.75, 34.605), (0.75, 34.50)], leaf, "Arch step")
arch([(0.75, 34.50), (0.81, 34.50)], ebony, "Arch line")
arch(swell(0.81, 1.02, 34.50, 1, 0.13, 8), leaf, "Arch roll")
arch([(1.02, 34.50), (1.05, 34.50), (1.05, 34.28), (1.06, 34.25), (1.17, 34.25)], gold, "Arch outer")
p = arch_path(1.17)
v = [(x, PY, z) for x, z in p] + [(x, PY, TOP) for x, z in p]
mesh(v, [(i, len(p) + i, len(p) + i + 1, i + 1) for i in range(2, len(p) - 3)], gold, "Over arch")
# the sun over the stage
SZ = 7.62
rays = []
for k in range(23):
    a = math.radians(-82.5 + 7.5 * k)
    e = lambda q, o, h: (2.05 * math.sin(a) * q + math.cos(a) * o, PY - 0.055 - h, SZ + 1.34 * math.cos(a) * q - math.sin(a) * o)
    r1 = (1.0, 0.80, 0.90, 0.80)[k % 4]
    w = 0.050 if k % 2 == 0 else 0.026
    rays.append(([e(0.25, -w * 0.3, 0), e(0.25, w * 0.3, 0), e(r1, w, 0), e(r1, -w, 0), e(0.25, 0, 0.03), e(r1 - 0.02, 0, 0.075)], [(0, 3, 5, 4), (4, 5, 2, 1), (3, 2, 5), (0, 4, 1)]))
soup(rays, leaf, "Sun rays", 20)
for q in (0.42, 0.66):
    tube([(2.05 * math.sin(a) * q, PY - 0.13, SZ + 1.34 * math.cos(a) * q) for a in np.linspace(math.radians(-84), math.radians(84), 40)], 0.013, leaf, "Sun arc", res=1)
for k, (w, z0, z1, d) in enumerate(((0.92, 7.10, 7.24, 0.40), (1.16, 7.24, 7.36, 0.46), (1.02, 7.36, 7.52, 0.36), (0.80, 7.52, 7.64, 0.30), (0.56, 7.64, 7.76, 0.24), (0.34, 7.76, 7.86, 0.18))):
    box(0, PY - d / 2 + 0.05, z0, w, d + 0.1, z1 - z0, leaf if k % 2 == 0 else ebony, 0.010, "Sun foot", 2)
tube([(2.05 * 0.25 * math.sin(a), PY - 0.05, SZ + 0.05 + 1.34 * 0.25 * math.cos(a)) for a in np.linspace(-1.4, 1.4, 14)], 0.014, oval_g, "Sun lamp", res=1)
light("area", (0, PY - 0.55, 7.80), 2300, 22, "lit", 1.4, aim=(0, PY, 8.5), size_y=0.12)

# ---------------------------------------------------------------- the stage
quad([(-WX, EDGE + 0.02, STAGE), (WX, EDGE + 0.02, STAGE), (WX, 38.0, STAGE), (-WX, 38.0, STAGE)], boards, "Stage boards")
fluted((8.05, EDGE + 0.03), (-8.05, EDGE + 0.03), LOW, STAGE - 0.10, ebony, 0.18, 0.030, 4, "Stage front", swell=True)
for z0, z1, o, m in ((LOW, LOW + 0.14, 0.035, ebony), (LOW + 0.14, LOW + 0.16, 0.028, brass), (STAGE - 0.20, STAGE - 0.17, 0.045, leaf), (STAGE - 0.14, STAGE - 0.11, 0.055, leaf), (STAGE - 0.08, STAGE + 0.004, 0.075, ebony)):
    bx(-8.05, 8.05, EDGE - o, EDGE + 0.05, z0, z1, m, 0.007, "Stage band")
bx(-8.05, 8.05, EDGE - 0.08, EDGE - 0.02, STAGE - 0.03, STAGE + 0.008, brass, 0.004, "Stage nosing")
STX, STW, RISE, GO = 5.0, 1.30, (STAGE - LOW) / 6, 0.27
for sx in (-1, 1):
    cx = sx * STX
    for k in range(1, 6):
        y0, z = EDGE - 0.05 - GO * (6 - k), LOW + RISE * k
        bx(cx - STW / 2, cx + STW / 2, y0, EDGE, z - RISE, z - 0.012, ebony, 0, "Step")
        bx(cx - STW / 2, cx + STW / 2, y0 - 0.02, y0 + GO + 0.01, z - 0.014, z, carpet, 0.005, "Step carpet")
        bx(cx - STW / 2, cx + STW / 2, y0 - 0.026, y0 + 0.02, z - 0.010, z + 0.003, brass, 0.002, "Step nosing")
        for e in (-1, 1):                              # cheeks in setbacks, like the towers outside
            bx(*sorted((cx + e * STW / 2, cx + e * (STW / 2 + 0.11))), y0 - 0.05, EDGE, LOW + (0 if k == 1 else RISE * (k - 1) + 0.09), z + 0.09, ebony, 0.010, "Step cheek", 2)
            bx(*sorted((cx + e * (STW / 2 + 0.01), cx + e * (STW / 2 + 0.10))), y0 - 0.04, y0 + GO - 0.06, z + 0.09, z + 0.098, brass, 0.003, "Cheek cap")
sv, NA = [], 28
for t in (0.10, 0.35, 0.65, 0.88, 1.0):               # a scallop, its hollow toward the stage
    for i in range(NA + 1):
        a = math.radians(-86 + 172 * i / NA)
        r = 0.125 * t * (1 + (0.035 * abs(math.cos(3.5 * a)) if t == 1 else 0))
        sv.append((r * math.sin(a), -0.055 * (1 - t * t) - 0.007 * t * abs(math.cos(3.5 * a)), r * math.cos(a)))
shell_ = mesh(sv, [(j * (NA + 1) + i, j * (NA + 1) + i + 1, (j + 1) * (NA + 1) + i + 1, (j + 1) * (NA + 1) + i) for j in range(4) for i in range(NA)], bronze, "Footlight", 60)
shell_d = shell_.data
bpy.data.objects.remove(shell_)
for k in range(9):                                     # footlights: brass shells with their backs to the house, cold for years
    x = -3.6 + 0.9 * k
    o = put(shell_d, "Footlight", (x, EDGE + 0.09, STAGE + 0.045), (-0.22, 0, 0))
    box(x, EDGE + 0.12, STAGE, 0.10, 0.09, 0.03, bronze, 0.006, "Footlight foot", 1)
    v, f = ball((x, EDGE + 0.155, STAGE + 0.075), 0.022, 5, 8)
    mesh(v, f, dull, "Footlight bulb", smooth=180)

# the picture sheet in its black frame, black cloth round it
SCB, SCT, SCW, SCY = 1.30, 6.50, 5.50, 37.0
panel(0, SCY, SCB, SCW * 2, SCT - SCB, white, name="Screen")
for a, b, c, d in ((-SCW - 0.42, SCW + 0.42, SCB - 0.40, SCB), (-SCW - 0.42, SCW + 0.42, SCT, SCT + 0.42), (-SCW - 0.42, -SCW, SCB, SCT), (SCW, SCW + 0.42, SCB, SCT)):
    bx(a, b, SCY - 0.05, SCY + 0.06, c, d, wool, 0.012, "Screen masking")
cloth_strip(-6.6, 6.6, SCY - 0.02, STAGE + 0.01, SCB - 0.38, 0.05, 38, wool, "Screen skirt", seed=8, rows=2, per=5)
quad([(-WX, SCY + 0.20, STAGE), (WX, SCY + 0.20, STAGE), (WX, SCY + 0.20, TOP), (-WX, SCY + 0.20, TOP)], wool, "Back cloth")
for sx in (-1, 1):
    a = [(sx * 8.4, 35.5, STAGE), (sx * 8.4, SCY + 0.2, STAGE), (sx * 8.4, SCY + 0.2, TOP), (sx * 8.4, 35.5, TOP)]
    quad(a if sx < 0 else a[::-1], wool, "Wing cloth")
quad([(-WX, 34.6, 8.3), (-WX, SCY + 0.2, 8.3), (WX, SCY + 0.2, 8.3), (WX, 34.6, 8.3)], wool, "Fly dark")
for sx in (-1, 1):                                     # the great curtains, drawn back: two thicknesses each side
    a, b = sorted((sx * 5.35, sx * 6.98))
    cloth_strip(a, b, 35.62, STAGE + 0.012, 7.75, 0.115, 9, velvet, "Great curtain", seed=5 + sx, rows=16, per=11)
    a, b = sorted((sx * 5.95, sx * 7.4))
    cloth_strip(a, b, 36.10, STAGE + 0.012, 7.9, 0.10, 8, velvet, "Inner curtain", seed=15 + sx, rows=8, per=8)
# pelmet: a deep swagged valance with a bullion fringe
r_ = random.Random(3)
N, M, sw = 198, 9, 11
v = []
for j in range(M + 1):
    t = j / M
    for i in range(N + 1):
        u = i / N
        s = abs(math.sin(math.pi * sw * u))
        drop = 0.50 + 0.20 * s ** 0.7
        a = u * 66 * 2 * math.pi
        w = 0.045 * (1 - 0.35 * s) * (1 - 0.3 * t)
        v.append((-6.95 + 13.9 * u, 35.18 + w * math.sin(a + 1.2 * math.sin(3 * u * 9)) - 0.07 * s * math.sin(t * math.pi), 7.50 - (7.50 - (7.32 - drop)) * t))
W = N + 1
mesh(v, [(j * W + i, (j + 1) * W + i, (j + 1) * W + i + 1, j * W + i + 1) for j in range(M) for i in range(N)], velvet, "Pelmet", smooth=180)
fr = v[M * W:]
mesh([p for p in fr] + [(p[0], p[1] - 0.006, p[2] - 0.085 - 0.006 * (i % 2)) for i, p in enumerate(fr)], [(i, W + i, W + i + 1, i + 1) for i in range(N)], leaf, "Fringe", smooth=40)
tube([(p[0], p[1] - 0.012, p[2] - 0.004) for p in fr[::2]], 0.012, leaf, "Fringe cord", res=1)


# ---------------------------------------------------------------- on the stage: the evening she never got to give
def local(x, y, z, turn=0.0, name="Group"):
    """A frame to build things in. Returns a function that puts a part into it."""
    e = put(None, name, (x, y, z), (0, 0, turn))

    def into(*parts):
        for p in parts:
            p.parent = e
        return parts[0]
    return into


def sheet(pts, uv_, m, name, thick=0.0):
    """A bent page: rows of points, with a picture laid across it."""
    J, I = len(pts) - 1, len(pts[0]) - 1
    v = [p for r in pts for p in r]
    f = [(j * (I + 1) + i, j * (I + 1) + i + 1, (j + 1) * (I + 1) + i + 1, (j + 1) * (I + 1) + i) for j in range(J) for i in range(I)]
    o = mesh(v, f, m, name, smooth=180)
    t = o.data.uv_layers.new(name="Tile")
    t.data.foreach_set("uv", [c for q in f for k in q for c in ((uv_[0] + (uv_[2] - uv_[0]) * (k % (I + 1)) / I), (uv_[1] + (uv_[3] - uv_[1]) * (k // (I + 1)) / J))])
    o["own"] = True
    return o


def quad_uv(pts, m, name, r=(0, 0, 1, 1)):
    o = mesh(pts, [(0, 1, 2, 3)], m, name)
    o.data.uv_layers.new(name="Tile").data.foreach_set("uv", [r[0], r[1], r[2], r[1], r[2], r[3], r[0], r[3]])
    o["own"] = True
    return o


def art_mat(name, file, rough=0.6, **k):
    return mat(name, image=ART / ("house_" + file + ".png"), rough=rough, dirt=k.pop("dirt", 0.15), stain=0.1, **k)


print_m, b14_m = art_mat("Printed", "papers", 0.55), art_mat("B14 plate", "b14", 0.28, metal=0.5, gain=1.5)
PAPERS = dict(programme=(0, 0, 700, 1010), inside=(712, 0, 1336, 964), speech=(0, 1022, 760, 1013), cards=(772, 976, 1276, 408), ribbon=(772, 1396, 1276, 239), tray=(772, 1647, 900, 144), label=(1684, 1647, 364, 142))
PIC = {k: ((x + 2) / 2048, 1 - (y + h - 2) / 2048, (x + w - 2) / 2048, 1 - (y + 2) / 2048) for k, (x, y, w, h) in PAPERS.items()}
black_b = mat("Black button", None, 1, (0.014, 0.014, 0.015), 0.28, coat=0.5, stain=0)
red_b = mat("Red button", None, 1, (0.52, 0.014, 0.010), 0.28, coat=0.5, stain=0)
clear = glass("Tumbler", (0.97, 0.98, 0.97), 0.05)
t_ = clear.node_tree                                    # a tumbler shows its far wall from inside: keep that side clear too
f_ = next(n for n in t_.nodes if n.type == "FRESNEL")
k_ = t_.nodes.new("ShaderNodeMapRange")
k_.inputs["To Min"].default_value, k_.inputs["To Max"].default_value = 1.5, 1 / 1.5
t_.links.new(next(n for n in t_.nodes if n.type == "NEW_GEOMETRY").outputs["Backfacing"], k_.inputs["Value"])
t_.links.new(k_.outputs[0], f_.inputs[0])
LX, LY = -2.95, 34.95


def two_buttons(into, x, y, z, tilt=0.0, w=0.17, legs=False):
    """The little grey box every station has. Black is upstairs, red is the spare."""
    e = put(None, "Button box", (x, y, z), (tilt, 0, 0))
    ps = [box(0, 0, 0, w, 0.085, 0.045, steel, 0.007, "Button case", 3), box(0, 0, 0.0445, w - 0.022, 0.063, 0.0022, plastic, 0.0015, "Button plate", 1)]
    for q, m in ((-w * 0.23, black_b), (w * 0.23, red_b)):
        ps.append(lathe([(0.0225, 0.0), (0.0235, 0.007), (0.0195, 0.0095), (0.0185, 0.005)], steel, "Button ring", 24, loc=(q, 0, 0.0465)))
        ps.append(lathe([(0.0180, 0.003), (0.0178, 0.017), (0.0155, 0.0205), (0.008, 0.0195), (0.0001, 0.019)], m, "Button", 24, loc=(q, 0, 0.0465)))
    for a in (-1, 1):
        for b in (-1, 1):
            ps.append(lathe([(0.0001, 0.0022), (0.003, 0.0018), (0.0042, 0)], steel, "Screw", 8, loc=(a * (w / 2 - 0.012), b * 0.031, 0.045)))
    for p in ps:
        p.parent = e
    into(e)


L = local(LX, LY, STAGE, 0.20, "Lectern")
L(box(0, 0, 0, 0.66, 0.48, 0.055, ebony, 0.010, "Lectern foot"), box(0, 0, 0.055, 0.60, 0.43, 0.050, walnut, 0.010, "Lectern foot"))
L(box(0, -0.178, 0.105, 0.54, 0.026, 0.86, burr, 0.006, "Lectern front"))
for e in (-1, 1):
    L(box(e * 0.257, 0, 0.105, 0.026, 0.33, 0.86, burr, 0.006, "Lectern side"))
    for k in range(3):                                  # the front corners go back in steps
        L(box(e * (0.262 - 0.052 * k), -0.196 - 0.012 * k, 0.105, 0.045, 0.024, 0.80 - 0.10 * k, ebony if k != 1 else walnut, 0.006, "Lectern step"))
L(box(0, 0.0, 0.70, 0.49, 0.32, 0.020, walnut, 0.004, "Lectern shelf"), box(0, -0.155, 0.12, 0.49, 0.012, 0.84, walnut, 0, "Lectern inside"))
L(box(0, -0.206, 0.115, 0.23, 0.040, 0.70, ebony, 0.010, "Lectern tower"))
for x in (-0.07, -0.035, 0, 0.035, 0.07):
    L(tube([(x, -0.228, 0.16), (x, -0.228, 0.52)], 0.009, brass, "Lectern reed", res=2))
rays = []
for k in range(9):
    a = math.radians(-80 + 20 * k)
    e = lambda q, o, h: (math.sin(a) * q + math.cos(a) * o, -0.226 - h, 0.60 + math.cos(a) * q - math.sin(a) * o)
    r1 = 0.20 if k % 2 == 0 else 0.155
    rays.append(([e(0.035, -0.003, 0), e(0.035, 0.003, 0), e(r1, 0.013, 0), e(r1, -0.013, 0), e(0.037, 0, 0.006), e(r1 - 0.005, 0, 0.014)], [(0, 3, 5, 4), (4, 5, 2, 1), (3, 2, 5), (0, 4, 1)]))
L(soup(rays, leaf, "Lectern sun", 20))
L(box(0, -0.225, 0.565, 0.13, 0.02, 0.035, leaf, 0.005, "Lectern sun foot"))
desk = put(None, "Lectern top", (0, 0, 1.005), (-0.24, 0, 0))
for p in (box(0, 0, 0, 0.64, 0.47, 0.026, burr, 0.009, "Reading desk", 3), box(0, 0, -0.012, 0.60, 0.43, 0.014, ebony, 0.004, "Reading desk"),
          box(0, 0.222, 0.024, 0.60, 0.016, 0.018, ebony, 0.005, "Page stop"), box(0, -0.236, 0.004, 0.62, 0.006, 0.014, brass, 0.002, "Desk line")):
    p.parent = desk
for k, (x, y, a) in enumerate(((-0.055, 0.052, 0.02), (-0.040, 0.050, -0.03), (0.115, 0.045, -0.11))):
    c, s = math.cos(a), math.sin(a)
    rows = [[(x + c * u - s * w, y + s * u + c * w, 0.0272 + 0.0012 * k + (0.012 * max(0, u / 0.10) ** 3 if k else 0) * (1 if w < 0 else 0.4)) for u in np.linspace(0.10, -0.10, 7)] for w in np.linspace(0.138, -0.138, 4)]
    q = sheet(rows, PIC["speech"], print_m, "Speech")
    q.parent = desk
L(desk)
L(lathe([(0.0001, 0.012), (0.022, 0.011), (0.027, 0.0)], plastic, "Neck foot", 20, loc=(-0.24, -0.12, 1.06)))
neck = [(-0.24, -0.12, 1.06), (-0.24, -0.125, 1.18), (-0.235, -0.115, 1.28), (-0.20, -0.075, 1.36), (-0.145, -0.02, 1.395), (-0.10, 0.025, 1.392)]
cv = bpy.data.curves.new("Neck", "CURVE")
cv.dimensions, cv.bevel_depth, cv.bevel_resolution, cv.resolution_u = "3D", 0.0048, 1, 6
sp = cv.splines.new("BEZIER")
sp.bezier_points.add(len(neck) - 1)
for b_, p in zip(sp.bezier_points, neck):
    b_.co, b_.handle_left_type, b_.handle_right_type = p, "AUTO", "AUTO"
cv.materials.append(plastic)
L(put(cv, "Neck"))
L(lathe([(0.0001, -0.02), (0.009, -0.018), (0.011, 0.02), (0.017, 0.028), (0.0205, 0.045), (0.0205, 0.068), (0.015, 0.082), (0.0001, 0.086)], gaffer, "Neck mic", 18, loc=(-0.10, 0.025, 1.392), rot=(-1.35, 0, -0.85)))
two_buttons(L, 0.06, 0.105, 0.72, -0.42)
L(tube([(-0.03, 0.09, 0.74), (-0.12, 0.05, 0.725), (-0.20, 0.0, 0.725), (-0.225, -0.05, 0.60), (-0.225, -0.05, 0.12)], 0.0035, rubber, "Button lead", res=1))
L(box(-0.14, 0.09, 0.72, 0.075, 0.11, 0.018, paper, 0.002, "Hankies", 1), box(0.19, 0.03, 0.72, 0.085, 0.17, 0.010, leather, 0.004, "Spectacle case", 2))
use("lectern", (LX + 0.0, LY + 0.02, STAGE + 0.90), (0.70, 0.62, 0.62), "Lectern", 1.7, record="speech")

# a little round table: her glass, and a frame somebody has laid on its face
TX, TY = -2.12, 35.10
lathe([(0.0001, 0.0), (0.17, 0.0), (0.185, 0.012), (0.17, 0.030), (0.06, 0.045), (0.030, 0.075), (0.026, 0.35), (0.036, 0.36), (0.036, 0.385), (0.026, 0.395), (0.026, 0.66), (0.05, 0.685), (0.20, 0.70), (0.235, 0.705), (0.245, 0.715), (0.245, 0.728), (0.235, 0.737), (0.0001, 0.738)], ebony, "Table", 40, loc=(TX, TY, STAGE))
lathe([(0.246, 0.712), (0.2495, 0.7215), (0.246, 0.731)], brass, "Table rim", 40, loc=(TX, TY, STAGE))
TT = STAGE + 0.738
lathe([(0.0001, 0.004), (0.024, 0.002), (0.0285, 0.0), (0.030, 0.004), (0.0345, 0.118), (0.0338, 0.120), (0.0325, 0.118), (0.0285, 0.012), (0.0001, 0.010)], clear, "Tumbler", 32, loc=(TX + 0.13, TY - 0.09, TT))
lathe([(0.0001, 0.0105), (0.0280, 0.0125), (0.0303, 0.060), (0.0001, 0.0605)], clear, "Water", 32, loc=(TX + 0.13, TY - 0.09, TT))
FR = local(TX - 0.045, TY + 0.02, TT, 0.42, "Frame on its face")
for e in (-1, 1):
    FR(box(e * 0.088, 0, 0.0, 0.026, 0.254, 0.018, leaf, 0.005, "Frame"), box(0, e * 0.114, 0.0, 0.150, 0.026, 0.018, leaf, 0.005, "Frame"))
FR(box(0, 0, 0.0145, 0.166, 0.218, 0.0045, wool, 0.001, "Frame back"))
st = box(0, 0.045, 0, 0.055, 0.155, 0.004, wool, 0.001, "Frame strut")
st.location, st.rotation_euler = (0, -0.022, 0.0195), (0.10, 0, 0)
FR(st, box(0, -0.030, 0.019, 0.040, 0.014, 0.004, brass, 0.001, "Strut hinge"))
for x, y, a in ((-0.066, 0.05, 0.5), (0.066, 0.05, -0.3), (-0.066, -0.06, 0.1), (0.066, -0.06, 0.6)):
    FR(box(x, y, 0.019, 0.022, 0.007, 0.0018, brass, 0.0006, "Turn button", 1, rot=(0, 0, a)))

# the old announcing microphone on its stand
MX, MY = -1.62, 34.72
lathe([(0.0001, 0.0), (0.135, 0.0), (0.145, 0.008), (0.140, 0.022), (0.09, 0.034), (0.030, 0.044), (0.020, 0.07), (0.0125, 0.08), (0.0125, 0.86), (0.018, 0.865), (0.018, 0.92), (0.0095, 0.925), (0.0095, 1.32)], steel, "Mic stand", 32, loc=(MX, MY, STAGE))
mc = put(None, "Microphone", (MX, MY, STAGE + 1.33), (0.12, 0, 0.30))
ps = [lathe([(0.0001, -0.005), (0.016, -0.004), (0.022, 0.01), (0.014, 0.02), (0.010, 0.032)], steel, "Mic joint", 20)]
caps = []
for j, (z, w) in enumerate(((0.030, 0.62), (0.045, 0.85), (0.070, 1), (0.120, 1), (0.150, 0.92), (0.170, 0.70), (0.180, 0.35))):
    caps.append([(0.036 * w * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)), 0.030 * w * math.copysign(abs(math.sin(a)) ** 0.75, math.sin(a)), z) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)])
ps.append(mesh([p for r in caps for p in r], [(j * 24 + i, j * 24 + (i + 1) % 24, (j + 1) * 24 + (i + 1) % 24, (j + 1) * 24 + i) for j in range(6) for i in range(24)] + [tuple(range(24))[::-1], tuple(range(144, 168))], plastic, "Mic body", smooth=50))
for k in range(7):                                      # steel ribs over the grille
    a = math.radians(-60 + 20 * k)
    ps.append(tube([(0.0375 * math.sin(a) * w, -0.0325 * math.cos(a) * w - 0.002, z) for z, w in ((0.040, 0.84), (0.070, 1.03), (0.120, 1.03), (0.152, 0.93), (0.174, 0.68))], 0.0022, steel, "Mic rib", res=1))
for z in (0.086, 0.104):
    ps.append(tube([(0.0385 * math.sin(a), -0.0335 * math.cos(a), z) for a in np.linspace(-1.75, 1.75, 16)], 0.0030, steel, "Mic band", res=1))
for p in ps:
    p.parent = mc

# flowers in the usher's mop bucket, because nobody owned a big enough vase
petal = [mat("Petal " + n, None, 1, c, 0.7, sheen=0.3, dirt=0.4, stain=0.25, stain_scale=30) for n, c in (("cream", (0.70, 0.60, 0.42)), ("red", (0.36, 0.018, 0.016)), ("gold", (0.62, 0.27, 0.030)))]
green = mat("Leaves", None, 1, (0.036, 0.055, 0.013), 0.42, dirt=0.4, stain=0.3, stain_scale=20)


def bloom(c, n, r, rings_=3, count=9, seed=0):
    """A dahlia: rings of cupped petals, smaller and steeper toward the heart."""
    q = random.Random(seed)
    M = Matrix.Translation(c) @ Vector(n).to_track_quat("Z", "Y").to_matrix().to_4x4()
    v, f = [], []
    for j in range(rings_):
        rise, long = 0.12 + (1.25 / rings_) * j, r * (1 - 0.62 * j / rings_)
        for k in range(count):
            a = 2 * math.pi * (k + 0.5 * (j % 2)) / count + q.uniform(-0.1, 0.1)
            w = long * 0.30
            up = rise + q.uniform(-0.1, 0.1)
            b = len(v)
            for t, ww, lift in ((0.08, 0.25, 0), (0.62, 1, 0.10), (1.0, 0.30, 0.30)):
                for s in ((-1, 1) if ww != 0 else (0,)):
                    x, y, z = long * t * math.cos(up), s * w * ww * 0.5, long * (t * math.sin(up) + lift * 0.4) + 0.006 * j
                    v.append(tuple(M @ Vector((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z))))
            f += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4)]
    return v, f


def leaf_(c, d, w, bendy=0.3):
    c, d = Vector(c), Vector(d)
    s = d.cross(Vector((0, 0, 1)))
    s = s.normalized() * w if s.length > 1e-4 else Vector((w, 0, 0))
    m1, m2 = c + d * 0.5 + Vector((0, 0, bendy * d.length * 0.3)), c + d
    return [tuple(p) for p in (c, m1 + s, m1 - Vector((0, 0, w * 0.4)), m1 - s, m2)], [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)]


zinc = mat("Bucket", None, 1, (0.40, 0.38, 0.34), 0.45, metal=0.8, dirt=0.55, wear=0.4, low=0.3, stain=0.5, stain_scale=7)
BKX, BKY = -3.88, 35.05
lathe([(0.0001, 0.055), (0.150, 0.055), (0.156, 0.062), (0.185, 0.36), (0.195, 0.365), (0.195, 0.378), (0.183, 0.380), (0.176, 0.30), (0.0001, 0.30)], zinc, "Mop bucket", 36, loc=(BKX, BKY, STAGE))
for z in (0.12, 0.33):
    r = 0.156 + 0.029 * (z - 0.062) / 0.30
    lathe([(r - 0.001, z - 0.006), (r + 0.004, z), (r - 0.001, z + 0.006)], zinc, "Bucket ring", 36, loc=(BKX, BKY, STAGE))
for a in (0.6, 2.2, 3.8, 5.3):
    x, y = BKX + 0.13 * math.cos(a), BKY + 0.13 * math.sin(a)
    tube([(x, y, STAGE + 0.06), (x, y, STAGE + 0.04)], 0.008, steel, "Castor pin", res=1)
    lathe([(0.0001, -0.010), (0.017, -0.010), (0.020, -0.006), (0.020, 0.006), (0.017, 0.010), (0.0001, 0.010)], rubber, "Castor", 14, loc=(x, y, STAGE + 0.0205), rot=(math.pi / 2, 0, a))
bail = [(0.194 * math.cos(a), 0.194 * math.sin(a) * 0.35 - 0.12 * math.sin(a), 0.35 - 0.10 * math.sin(a)) for a in np.linspace(0, math.pi, 18)]
tube([(BKX + p[0], BKY + p[1] - 0.05 * math.sin(math.pi * i / 17), STAGE + p[2]) for i, p in enumerate(bail)], 0.0035, steel, "Bucket handle", res=1)
q = random.Random(9)
heads, greens = {0: [], 1: [], 2: []}, []
for k in range(17):
    a, r = 2.4 * k, 0.23 * math.sqrt((k + 0.4) / 17)
    top_ = (BKX + r * 1.25 * math.cos(a), BKY + r * 1.1 * math.sin(a), STAGE + 0.66 - 1.6 * r * r + q.uniform(-0.05, 0.05))
    n = (math.cos(a) * r * 3.2, math.sin(a) * r * 3.2 - 0.25, 1)
    heads[(0, 0, 1, 0, 2)[k % 5]].append(bloom(top_, n, q.uniform(0.050, 0.074), 5, 11, k))
    tube([(BKX + r * 0.35 * math.cos(a), BKY + r * 0.35 * math.sin(a), STAGE + 0.30), (BKX + r * 0.8 * math.cos(a), BKY + r * 0.8 * math.sin(a), STAGE + 0.48), (top_[0], top_[1], top_[2] - 0.004)], 0.0035, green, "Stalk", res=0)
    for j in range(3):
        b = a + q.uniform(-1.2, 1.2)
        greens.append(leaf_((BKX + r * 0.7 * math.cos(b), BKY + r * 0.7 * math.sin(b), STAGE + 0.36 + 0.07 * j), (0.15 * math.cos(b), 0.15 * math.sin(b), 0.05 + 0.05 * j), 0.026))
for k, h in heads.items():
    soup(h, petal[k], "Dahlias", 40)
soup(greens, green, "Dahlia leaves", 50)
fallen = []
for k in range(9):
    a, r = q.uniform(0, 6.28), q.uniform(0.22, 0.42)
    c = Vector((BKX + r * math.cos(a), BKY + r * math.sin(a), STAGE + 0.004))
    d = Vector((math.cos(a * 3), math.sin(a * 3), 0)) * 0.022
    s = Vector((-d.y, d.x, 0)) * 0.45
    fallen.append(([tuple(c - d), tuple(c + s + Vector((0, 0, 0.004))), tuple(c + d + Vector((0, 0, 0.002))), tuple(c - s + Vector((0, 0, 0.004)))], [(0, 3, 2, 1)]))
soup(fallen, petal[0], "Fallen petals")

# the wreath. They spelled her name with an S again, and somebody has seen to it
WXX, WYY = -0.75, 35.25
W_ = put(None, "Wreath", (WXX, WYY, STAGE + 0.80), (-0.20, 0, 0.12))
gl_, fl = [], {0: [], 1: []}
q = random.Random(4)
for k in range(420):
    a, b = 2 * math.pi * k / 420 + q.uniform(-0.05, 0.05), q.uniform(-2.1, 2.1)
    R, r = 0.29, 0.060
    out = Vector((math.cos(a) * math.sin(b), -math.cos(b), math.sin(a) * math.sin(b)))
    c = Vector((R * math.cos(a), 0, R * math.sin(a))) + out * r
    along = Vector((-math.sin(a), 0, math.cos(a)))
    d = (along * q.uniform(0.3, 0.8) + out * q.uniform(0.15, 0.6) + along.cross(out) * q.uniform(-0.8, 0.8)) * q.uniform(0.06, 0.09)
    s = d.cross(out).normalized() * 0.015
    m1 = c + d * 0.5 + out * 0.008
    gl_.append(([tuple(p) for p in (c, m1 + s, m1 - out * 0.006, m1 - s, c + d)], [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)]))
for k in range(15):
    a = math.radians(205 + 8.5 * k) if k < 10 else math.radians(60 + 14 * (k - 10))
    c = (0.29 * math.cos(a) + q.uniform(-0.02, 0.02), -0.085, 0.29 * math.sin(a) + q.uniform(-0.02, 0.02))
    fl[k % 3 != 0].append(bloom(c, (q.uniform(-0.3, 0.3), -1, q.uniform(-0.2, 0.4)), q.uniform(0.040, 0.056), 4, 9, 100 + k))
soup(gl_, green, "Wreath leaves", 50).parent = W_
soup(fl[0], petal[0], "Wreath flowers", 40).parent = W_
soup(fl[1], petal[1], "Wreath flowers", 40).parent = W_
ring_ = tube([(0.29 * math.cos(a), 0, 0.29 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.045, wool, "Wreath core", closed=True, res=1)
ring_.parent = W_
rows = []
for w in (0.066, 0.03, -0.03, -0.066):
    rows.append([(u, -0.118 - 0.035 * (1 - (u / 0.36) ** 2) + 0.006 * math.sin(u * 30), -0.02 + 0.46 * u * 0.55 + w + 0.004 * math.sin(u * 22)) for u in np.linspace(-0.36, 0.36, 22)])
sheet(rows[::-1], PIC["ribbon"], print_m, "Ribbon").parent = W_
for e in (-1, 1):
    x0 = e * 0.36
    z0 = -0.02 + 0.253 * x0
    pl = [[(x0 - e * 0.004 + e * w * 0.2 + 0.012 * math.sin(j * 1.3), -0.118 + 0.05 * min(1, j / 2) + 0.012 * math.cos(j * 1.1), z0 + 0.066 - w - 0.055 * j) for w in (0, 0.066, 0.132)] for j in range(6)]
    o = mesh([p for r in pl for p in r], [(j * 3 + i, j * 3 + i + 1, j * 3 + i + 4, j * 3 + i + 3) for j in range(5) for i in range(2)], paper, "Ribbon tail", smooth=60)
    o.parent = W_
for x, y in ((-0.22, 0.03), (0.22, 0.03)):
    tube([(WXX + x * 1.25, WYY - 0.10, STAGE), (WXX + x * 0.25, WYY + 0.20, STAGE + 1.28)], 0.008, bronze, "Wreath stand", res=1)
tube([(WXX, WYY + 0.55, STAGE), (WXX, WYY + 0.20, STAGE + 1.26)], 0.008, bronze, "Wreath stand", res=1)
tube([(WXX - 0.24, WYY - 0.055, STAGE + 0.42), (WXX + 0.24, WYY - 0.055, STAGE + 0.42)], 0.008, bronze, "Wreath stand", res=1)


# ---------------------------------------------------------------- cables, taped down in a hurry
def lead(pts, r=0.0045, m=None, name="Lead"):
    cv = bpy.data.curves.new(name, "CURVE")
    cv.dimensions, cv.bevel_depth, cv.bevel_resolution, cv.resolution_u = "3D", r, 0, 4
    sp = cv.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for b_, p in zip(sp.bezier_points, pts):
        b_.co, b_.handle_left_type, b_.handle_right_type = p, "AUTO", "AUTO"
    cv.materials.append(m or rubber)
    return put(cv, name)


KX, KY = 7.05, 33.15                                    # Kit's board
z = STAGE + 0.006
lead([(LX - 0.20, LY + 0.02, STAGE + 0.10), (LX - 0.25, LY + 0.30, z), (LX + 0.4, LY + 0.62, z), (TX + 0.5, 35.62, z), (0.4, 35.40, z), (2.6, 35.55, z), (4.2, 35.0, z), (6.2, 34.75, z), (6.95, 34.3, z), (7.10, 33.95, z), (7.12, 33.90, STAGE - 0.3), (7.12, 33.88, LOW + 0.02), (7.10, 33.62, LOW + 0.012), (KX + 0.05, KY + 0.22, LOW + 0.012), (KX + 0.08, KY + 0.20, LOW + 0.55)])
lead([(MX, MY + 0.05, STAGE + 0.05), (MX + 0.12, MY + 0.32, z), (MX - 0.1, 35.55, z), (0.2, 35.52, z), (2.5, 35.66, z), (4.3, 35.12, z), (6.3, 34.85, z), (7.02, 34.35, z), (7.18, 33.95, z), (7.20, 33.90, STAGE - 0.3), (7.22, 33.88, LOW + 0.02), (7.30, 33.60, LOW + 0.012), (KX + 0.28, KY + 0.25, LOW + 0.012), (KX + 0.25, KY + 0.2, LOW + 0.5)])
coil = []
for k in range(90):
    a = k * 2 * math.pi / 22
    r = 0.15 + 0.018 * math.sin(k * 0.7)
    coil.append((3.55 + r * math.cos(a) + 0.01 * math.sin(k), 35.85 + r * math.sin(a), STAGE + 0.006 + 0.0022 * (k % 22) * 0.4 + 0.009 * (k // 22)))
tube(coil, 0.0045, rubber, "Coil", res=0)
for x, y, a in ((0.4, 35.46, 0.1), (2.6, 35.61, 0.0), (5.2, 34.93, -0.5)):
    box(x, y, STAGE + 0.004, 0.06, 0.30, 0.009, gaffer, 0.003, "Tape", 1, rot=(0, 0, a + rng.uniform(-0.1, 0.1)))
panel(-0.2, 34.62, STAGE + 0.0012, 0.05, 0.28, paper, "up", "Tape mark", yaw=0.78)
panel(-0.2, 34.62, STAGE + 0.0016, 0.05, 0.28, paper, "up", "Tape mark", yaw=-0.78)

# ---------------------------------------------------------------- Kit's light board
B = local(KX, KY, LOW, 0.0, "Light board")
for e in (-1, 1):
    B(tube([(e * 0.46, -0.24, 0.012), (e * 0.46, -0.20, 0.80)], 0.016, plastic, "Stand leg", res=2), tube([(e * 0.46, 0.27, 0.012), (e * 0.46, 0.20, 0.80)], 0.016, plastic, "Stand leg", res=2))
    B(tube([(e * 0.46, -0.215, 0.50), (e * 0.46, 0.235, 0.50)], 0.013, plastic, "Stand rail", res=2), tube([(e * 0.46, -0.235, 0.12), (e * 0.46, 0.262, 0.12)], 0.013, plastic, "Stand rail", res=2))
    for y in (-0.24, 0.27):
        B(lathe([(0.0001, 0.0), (0.020, 0.0), (0.021, 0.02), (0.017, 0.028)], rubber, "Stand foot", 12, loc=(e * 0.46, y, 0)))
B(tube([(-0.46, 0.235, 0.12), (0.46, 0.235, 0.12)], 0.013, plastic, "Stand rail", res=2))
BW, BD, BT = 1.10, 0.55, 0.30
fa = [(-BD / 2, 0.80), (BD / 2, 0.80), (BD / 2, 1.00), (BD / 2 - 0.03, 1.015), (-BD / 2, 0.87)]
case_ = poly([(y, zz) for y, zz in fa], BW + 0.03, plastic, "Board case", 0.006, 2)
B(case_)
sl = math.atan2(1.015 - 0.87, BD - 0.03)
F_ = put(None, "Board face", (0, -BD / 2, 0.8705), (sl, 0, 0))
FL = (BD - 0.03) / math.cos(sl)
panel(0, FL / 2, 0.0012, BW, FL, art_mat("Board face", "board", 0.5), "up", "Board face").parent = F_
px = lambda u, w: ((u / 2048 - 0.5) * BW, (1 - w / 1024) * FL)
LEV = [0.72, 0.70, 0.76, 0.76, 0.62, 0.60, 0.80, 0.80, 0.55, 0.0, 0.45, 1.0]
for bank, y0 in ((0, 70), (1, 545)):
    for i in range(12):
        lv = LEV[i] if bank == 0 else 0.0
        x, y = px(150 + i * 112, y0 + 40 + 280 * (1 - lv))
        c = box(x, y, 0.004, 0.022, 0.015, 0.014, (paper if bank == 0 else dull) if i != 11 else red_b, 0.003, "Fader", 1)
        s_ = box(x, y, 0.0, 0.005, 0.006, 0.006, steel, 0, "Fader stem", 1)
        ln = box(x, y, 0.0178, 0.022, 0.0016, 0.0006, black_b, 0, "Fader line", 1)
        for p in (c, s_, ln):
            p.parent = F_
for i, lv in enumerate((1.0, 0.0, 0.92)):
    x, y = px(1560 + i * 130, 120 + 340 * (1 - lv))
    box(x, y, 0.004, 0.034, 0.020, 0.018, red_b if i == 2 else black_b, 0.004, "Master", 2).parent = F_
for u, m in ((1630, black_b), (1860, red_b)):
    x, y = px(u, 755)
    lathe([(0.0225, 0.0), (0.0235, 0.007), (0.0195, 0.0095), (0.0185, 0.005)], steel, "Button ring", 24, loc=(x, y, 0.001)).parent = F_
    lathe([(0.0180, 0.003), (0.0178, 0.017), (0.0155, 0.0205), (0.008, 0.0195), (0.0001, 0.019)], m, "Button", 24, loc=(x, y, 0.001)).parent = F_
for e in (-1, 1):
    for y in (0.02, FL - 0.02):
        lathe([(0.0001, 0.003), (0.004, 0.0024), (0.0055, 0)], steel, "Screw", 8, loc=(e * (BW / 2 - 0.012), y, 0.001)).parent = F_
B(F_)
# a little hooded lamp on a bent neck, still on
nk = [(-0.40, 0.20, 1.01), (-0.40, 0.20, 1.14), (-0.36, 0.14, 1.26), (-0.26, 0.05, 1.30), (-0.19, 0.0, 1.27)]
B(lead(nk, 0.005, plastic, "Desk lamp neck"))
B(lathe([(0.012, 0.03), (0.016, 0.02), (0.034, -0.03), (0.036, -0.032), (0.031, -0.028), (0.012, 0.018)], black_b, "Desk lamp hood", 20, loc=(-0.185, -0.004, 1.262), rot=(0.35, -0.45, 0)))
work = glow("Desk lamp", (1.0, 0.50, 0.16), 7.0, "night")
v, f = ball((0, 0, -0.012), 0.013, 5, 8)
B(mesh(v, f, work, "Desk lamp bulb", smooth=180, loc=(-0.185, -0.004, 1.262), rot=(0.35, -0.45, 0)))
light("spot", (KX - 0.178, KY - 0.012, LOW + 1.235), 2300, 7, "night", 0.012, aim=(KX - 0.10, KY - 0.16, LOW + 0.88), angle=125, blend=0.9)
light("point", (KX + 0.02, KY - 0.20, LOW + 1.12), 2300, 0.8, "night", 0.06)
light("point", (KX + 0.05, KY - 0.62, LOW + 0.86), 2300, 1.1, "night", 0.10)
B(box(0.10, 0.255, 1.013, 0.10, 0.07, 0.008, paper, 0.001, "Cue notes", 1, rot=(0.1, 0, 0.2)))
B(tube([(-0.26, -0.235, 0.792), (0.26, -0.235, 0.792)], 0.005, work, "Tray light", res=1), box(0, -0.225, 0.793, 0.56, 0.030, 0.008, steel, 0.002, "Tray light clip", 1))
# the tray underneath, lined in green cloth, with everybody's keys in it
baize = mat("Baize", "own_plush", 0.4, (0.022, 0.085, 0.040), 0.95, normal=0.8, sheen=0.3, dirt=0.5, stain=0.25, stain_scale=9)
damp = mat("Water mark", "own_plush", 0.4, (0.016, 0.060, 0.029), 0.80, normal=0.8, dirt=0.4, stain=0.3, stain_scale=30)
TW, TD, TZ, TYC = 0.62, 0.34, 0.565, -0.20
B(box(0, TYC, TZ, TW, TD, 0.010, walnut, 0.002, "Key tray", 1), box(0, TYC, TZ + 0.010, TW - 0.03, TD - 0.03, 0.004, baize, 0.001, "Tray lining", 1))
for e in (-1, 1):
    B(box(e * (TW / 2 - 0.008), TYC, TZ + 0.002, 0.016, TD, 0.048, walnut, 0.005, "Tray side", 2), box(0, TYC + e * (TD / 2 - 0.008), TZ + 0.002, TW - 0.032, 0.016, 0.048, walnut, 0.005, "Tray side", 2))
    B(box(e * 0.40, TYC + 0.05, TZ - 0.012, 0.20, 0.03, 0.012, steel, 0.002, "Tray bracket", 1))
    B(tube([(e * 0.31, TYC + 0.05, TZ), (e * 0.46, TYC + 0.05, TZ - 0.055)], 0.007, steel, "Tray strut", res=1))
yt = TYC - TD / 2 - 0.0008
B(quad_uv([(-0.125, yt, TZ + 0.006), (0.125, yt, TZ + 0.006), (0.125, yt, TZ + 0.046), (-0.125, yt, TZ + 0.046)], print_m, "Tray label", PIC["tray"]))
ZK = TZ + 0.0145
B(box(0.175, TYC + 0.03, ZK - 0.0002, 0.094, 0.062, 0.0005, damp, 0.0, "Water mark", 1, rot=(0, 0, 0.16)))     # something flat and wet lay here, on the cloth


def key(x, y, zz, a, long=0.055, m=None, kind=0, tag=None):
    e = put(None, "Key", (x, y, zz), (0, 0, a))
    m = m or brass
    ps = []
    if kind == 0:                                       # an old one with a bow and a bit
        ps.append(tube([(0.0125 * math.cos(t), 0.0095 * math.sin(t), 0.0025) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False)], 0.0022, m, "Key bow", closed=True, res=1))
        ps += [tube([(0.012, 0, 0.0025), (0.012 + long, 0, 0.0025)], 0.0022, m, "Key shank", res=1), box(0.012 + long - 0.008, 0.0055, 0.0012, 0.009, 0.010, 0.0025, m, 0.0005, "Key bit", 1), box(0.012 + long - 0.0065, 0.0075, 0.0008, 0.0022, 0.0045, 0.0033, rubber, 0, "Key ward", 1), lathe([(0.0023, -0.002), (0.0036, 0), (0.0023, 0.002)], m, "Key collar", 10, loc=(0.0165, 0, 0.0025), rot=(0, math.pi / 2, 0))]
    else:                                               # a stamped door key
        pts = [(-0.012, -0.008), (-0.006, -0.0115), (0.006, -0.0115), (0.013, -0.006), (0.016, -0.0038), (long, -0.0038), (long + 0.004, 0), (long, 0.0026)] + [(long - 0.004 - 0.004 * k, 0.0012 + 0.0026 * (k % 2)) for k in range(8)] + [(0.016, 0.0040), (0.013, 0.006), (0.006, 0.0115), (-0.006, 0.0115), (-0.012, 0.008)]
        n = len(pts)
        ps.append(mesh([(p[0], p[1], 0.0) for p in pts] + [(p[0], p[1], 0.0022) for p in pts], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, "Door key"))
        ps.append(lathe([(0.0001, 0.0), (0.0034, 0.0)], rubber, "Key hole", 10, loc=(-0.0065, 0, 0.0024)))
    if tag:
        ps += [lathe([(0.0001, 0.0012), (0.0145, 0.0012), (0.0145, 0.0), (0.0001, 0.0)], tag, "Key tag", 18, loc=(-0.034, 0.010, 0.0004)), tube([(-0.012, 0.0, 0.003), (-0.018, 0.006, 0.0045), (-0.024, 0.007, 0.003)], 0.0006, steel, "Tag wire", res=0)]
    for p in ps:
        p.parent = e
    B(e)


fibre = mat("Fibre tag", None, 1, (0.30, 0.055, 0.025), 0.6, stain=0.3, stain_scale=30)
q = random.Random(6)
for x, y, a, l, m, kind, tag in ((-0.23, 0.07, 0.5, 0.055, brass, 0, fibre), (-0.18, -0.06, 2.2, 0.048, brass, 0, None), (-0.10, 0.05, -0.6, 0.032, steel, 1, fibre), (-0.05, -0.08, 1.1, 0.034, brass, 1, None), (0.02, 0.04, 2.9, 0.060, bronze, 0, fibre),
                                 (0.04, -0.09, 0.2, 0.030, steel, 1, None), (0.10, -0.05, -1.0, 0.033, brass, 1, paper), (0.02, 0.105, 0.3, 0.030, steel, 1, fibre), (0.255, -0.09, 1.9, 0.050, bronze, 0, None)):
    key(x, TYC + y, ZK, a, l, m, kind, tag)
ring_pts = [(-0.155 + 0.021 * math.cos(t), TYC + 0.055 + 0.021 * math.sin(t), ZK + 0.0045) for t in np.linspace(0, 2 * math.pi, 22, endpoint=False)]
B(tube(ring_pts, 0.0011, steel, "Key ring", closed=True, res=1))
for a in (0.3, -0.35, -0.95):
    key(-0.155 + 0.030 * math.cos(a), TYC + 0.055 + 0.030 * math.sin(a), ZK + 0.0018 + 0.0014 * a, a, 0.032, brass if a > 0 else steel, 1)
for k, (x, y, a) in enumerate(((0.215, -0.085, -0.22), (0.155, -0.10, 0.12))):
    c = B(box(x, TYC + y, ZK + 0.0032 * k + 0.0005, 0.086, 0.054, 0.0009, paper, 0, "Staff card", 1, rot=(0, 0, a)))
    r = PIC["cards"]
    u = (r[0] + r[2]) / 2
    o = quad_uv([(-0.043, -0.027, 0), (0.043, -0.027, 0), (0.043, 0.027, 0), (-0.043, 0.027, 0)], print_m, "Card face", (u, r[1], r[2], r[3]) if k else (r[0], r[1], u, r[3]))
    o.location, o.rotation_euler = (x, TYC + y, ZK + 0.0032 * k + 0.0017), (0, 0, a)
    B(o)
use("lightboard", (KX, KY - 0.02, LOW + 0.98), (1.15, 0.62, 0.36), "Kit's light board", 1.7)
use("keytray", (KX, KY + TYC - 0.03, LOW + TZ + 0.03), (0.66, 0.42, 0.14), "Key tray", 1.7, record="handover")
sound("projector", (0.0, BACK, 8.62), "loop_projector", 0.22)
sound("smokelantern", (-2.7, 35.6, 8.0), "loop_rain_glass", 0.18)

# ---------------------------------------------------------------- seat B14
p14, t14, back14, pan14 = B14
M14 = Matrix.Translation(p14) @ Matrix.Rotation(t14, 4, "Z")
at79 = pan_at(79)


pl = box(0, 0.363, -0.0685, 0.086, 0.040, 0.0055, brass, 0.002, "B14 plate", 2)
bend(pl.data, lambda x, y, zz: at79(x, y + 0.363, zz - 0.0685))
pl.location = (0, 0, 0)
fc = quad_uv([at79(*c) for c in ((0.041, 0.345, -0.0690), (-0.041, 0.345, -0.0690), (-0.041, 0.381, -0.0690), (0.041, 0.381, -0.0690))], b14_m, "B14 plate face")
seat_parts = [pan14, pl, fc]
for e in (-1, 1):
    s_ = lathe([(0.0001, 0.0018), (0.0022, 0.0014), (0.0032, 0)], brass, "Plate screw", 10, loc=at79(e * 0.0375, 0.363, -0.0690), rot=(-math.pi / 2 - 0.19, 0, 0))
    seat_parts.append(s_)
for o in seat_parts[1:]:
    o.matrix_world = M14 @ o.matrix_basis
hinge = M14 @ Vector(HINGE)
fwd = Matrix.Rotation(t14, 3, "Z") @ Vector((0, 1, 0))
axis = Matrix.Rotation(t14, 3, "Z") @ Vector((1, 0, 0))
door("b14.seat", seat_parts, tuple(hinge), -77, (fwd.x * 0.435, fwd.y * 0.435), use="b14", label="Seat B14", sound="seat.b14", swing=tuple(axis))
use("b14", tuple(p14 + fwd * 0.10 + Vector((0, 0, 0.62))), (0.56, 0.50, 0.75), "Seat B14", 1.6, record="bird", node="b14.seat")
# the same plate again on the back, where the row behind can read it
zb = back_at(0, -0.0495, 0.885)
bk = quad_uv([(-0.036, 0, -0.0165), (0.036, 0, -0.0165), (0.036, 0, 0.0165), (-0.036, 0, 0.0165)], b14_m, "B14 back plate")
bkb = box(0, 0.003, -0.018, 0.076, 0.005, 0.036, brass, 0.0015, "B14 back plate", 1)
for o in (bk, bkb):
    o.matrix_world = M14 @ Matrix.Translation((zb[0], zb[1] - 0.002, zb[2])) @ Matrix.Rotation(math.radians(12), 4, "X") @ o.matrix_basis
# under the arm on the left, a few rows of red knitting nobody could bring themselves to unpick, with its name tape
knit = mat("Red knitting", "knitted_fleece", 0.16, (0.22, 0.013, 0.012), 0.95, normal=1.6, dirt=0.5, stain=0.3, stain_scale=25)
xk = -GAP / 2
sec = [(-0.031, 0.600), (-0.033, 0.625), (-0.029, 0.643), (0.0, 0.6455), (0.029, 0.643), (0.033, 0.625), (0.031, 0.600), (0.0, 0.597)]
v = [(xk + a + rng.uniform(-0.0008, 0.0008), y, b) for y in (0.082, 0.094, 0.106, 0.118, 0.130) for a, b in sec]
f = [(j * 8 + i, (j + 1) * 8 + i, (j + 1) * 8 + (i + 1) % 8, j * 8 + (i + 1) % 8) for j in range(4) for i in range(8)]
kn = [mesh(v, f, knit, "Scarf end", smooth=180)]


def rib(line, r, name):
    """One rib of knitting: a cord that swells at every stitch."""
    v, f, N = [], [], 6
    P = [Vector(p) for p in line]
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        a = d.cross(Vector((0, 1, 0))).normalized()
        b = Vector((0, 1, 0))
        q = r * (1.15 if i % 2 else 0.72)
        v += [tuple(p + a * q * math.cos(t) + b * q * math.sin(t)) for t in np.linspace(0, 2 * math.pi, N, endpoint=False)]
    f = [(i * N + k, i * N + (k + 1) % N, (i + 1) * N + (k + 1) % N, (i + 1) * N + k) for i in range(len(P) - 1) for k in range(N)]
    return mesh(v, f, knit, name, smooth=180)


def walk_line(pts, step):
    out, P = [], [Vector(p) for p in pts]
    L = [0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    for s in np.linspace(0, L[-1], max(2, int(L[-1] / step))):
        i = min(np.searchsorted(L, s, "right") - 1, len(P) - 2)
        out.append(P[i].lerp(P[i + 1], (s - L[i]) / (L[i + 1] - L[i])))
    return out


for i in range(8):
    y = 0.0845 + 0.0060 * i
    kn.append(rib(walk_line([(xk + a * 1.03, y + 0.0006 * math.sin(k + i), 0.6205 + (b - 0.6205) * 1.05) for k, (a, b) in enumerate(sec + sec[:1])], 0.0032), 0.0031, "Scarf rib"))
    kn.append(rib(walk_line([(xk + 0.0375 + 0.0035 * math.sin(j * 1.1 + i * 0.5), 0.0825 + 0.0062 * i + 0.001 * math.sin(j), 0.617 - 0.0202 * j) for j in range(6)], 0.0032), 0.0031, "Scarf rib"))
rows = [[(xk + 0.036 + 0.004 * math.sin(j * 1.1 + i), 0.080 + 0.0132 * i, 0.615 - 0.020 * j + 0.002 * math.sin(i * 2)) for i in range(5)] for j in range(6)]
kn.append(mesh([p for r in rows for p in r], [(j * 5 + i, (j + 1) * 5 + i, (j + 1) * 5 + i + 1, j * 5 + i + 1) for j in range(5) for i in range(4)], knit, "Scarf tail", smooth=180))
for i in range(7):
    y = 0.081 + 0.0088 * i
    kn.append(tube([(xk + 0.036, y, 0.516), (xk + 0.038 + rng.uniform(-0.004, 0.004), y + rng.uniform(-0.004, 0.004), 0.500), (xk + 0.036 + rng.uniform(-0.008, 0.008), y + rng.uniform(-0.007, 0.007), 0.482 + rng.uniform(-0.006, 0.006))], 0.0012, knit, "Loose wool", res=0))
lb = quad_uv([(xk + 0.0465, 0.084, 0.548), (xk + 0.0465, 0.130, 0.548), (xk + 0.0455, 0.130, 0.566), (xk + 0.0455, 0.084, 0.566)], print_m, "Name tape", PIC["label"])
kn.append(lb)
for o in kn:
    o.matrix_world = M14 @ o.matrix_basis

tweed = mat("Tweed", "poly_wool_herringbone", 0.35, (0.105, 0.070, 0.042), 0.95, normal=1.2, sheen=0.3, dirt=0.5, stain=0.2)
navy = mat("Navy wool", "poly_wool_herringbone", 0.5, (0.020, 0.024, 0.036), 0.95, normal=0.8, sheen=0.35, dirt=0.5, stain=0.2)
# ---------------------------------------------------------------- 311 people got up in a hurry
def on_floor(x, y, lift=0.007):
    return Vector((x, y, fz(y) + lift))


def programme(x, y, a, z=None, open_=False, curl=0.012, tilt=0.0):
    w, h = 0.105, 0.150
    e = put(None, "Programme", (x, y, (fz(y) + 0.0075) if z is None else z), (tilt - (math.atan(SL) if z is None and Y0 < y < Y1 else 0), 0, a))
    if open_:
        rows = [[(u, s, 0.002 + 0.030 * math.exp(-abs(u) / 0.035) * abs(u) / 0.035 + 0.004 * abs(math.sin(s * 14))) for u in np.linspace(-w, w, 13)] for s in (-h / 2, 0, h / 2)]
        o = sheet(rows, PIC["inside"], print_m, "Open programme")
    else:
        rows = [[(u, s, 0.0025 + curl * max(0, (u + w / 2) / w) ** 2.5 * (0.6 + 0.5 * s / h)) for u in np.linspace(-w / 2, w / 2, 6)] for s in np.linspace(-h / 2, h / 2, 4)]
        o = sheet(rows, PIC["programme"], print_m, "Programme cover")
        rows2 = [[(p[0] * 0.985, p[1] * 0.985, p[2] * 0.45 - 0.0005) for p in r] for r in rows]
        mesh([p for r in rows2 for p in r], [(j * 6 + i, j * 6 + i + 1, (j + 1) * 6 + i + 1, (j + 1) * 6 + i) for j in range(3) for i in range(5)], paper, "Programme page", smooth=180).parent = e
    o.parent = e


for x, y, a, o in ((0.30, 18.2, 0.5, 0), (-0.42, 20.9, 2.1, 0), (0.15, 22.6, -0.4, 1), (-0.25, 26.1, 1.2, 0), (0.52, 28.4, 2.8, 0), (-0.1, 31.7, 0.2, 0), (1.9, 32.3, -0.9, 1), (-3.4, 15.2, 0.7, 0), (2.2, 14.6, 2.0, 0), (8.2, 21.7, 0.4, 0), (-8.3, 25.2, 1.9, 0), (6.4, 32.2, 0.1, 0)):
    programme(x, y, a, None, bool(o))
for (r, n), a in zip(sorted(DOWN), (0.3, -0.4, 0.1, 1.2, -0.2, 0.6, 2.9, 0.2)):     # left lying on seats that stayed down
    p, t = seat_place(r, arc_of(n))
    c = Matrix.Translation(p) @ Matrix.Rotation(t, 4, "Z") @ Vector((0.03, 0.22, 0.425 + 0.062))
    if (r, n) != (10, 14):
        programme(c.x, c.y, a + t, c.z, (r + n) % 3 == 0)
# a tub of popcorn went over, and rolled the way everything rolls in here
corn = mat("Popcorn", None, 1, (0.74, 0.57, 0.30), 0.85, dirt=0.5, stain=0.3, stain_scale=40)
tub_m = art_mat("Popcorn tub", "tub", 0.55)
n_ = 28
prof = [(0.043, 0.0), (0.062, 0.165)]
v = [(r * math.cos(a), r * math.sin(a), zz) for r, zz in prof for a in np.linspace(0, 2 * math.pi, n_ + 1)]
tb = mesh(v, [(i, i + 1, n_ + 2 + i, n_ + 1 + i) for i in range(n_)], tub_m, "Popcorn tub", smooth=180)
tb.data.uv_layers.new(name="Tile").data.foreach_set("uv", [c for i in range(n_) for c in (i / n_, 0, (i + 1) / n_, 0, (i + 1) / n_, 1, i / n_, 1)])
tb["own"] = True
ins = lathe([(0.0001, 0.004), (0.042, 0.004), (0.0612, 0.164), (0.0650, 0.166), (0.0640, 0.170), (0.0612, 0.168)], paper, "Tub inside", 28)
e = put(None, "Tub", on_floor(0.36, 24.35, 0.052), (-math.pi / 2 - 0.16 - math.atan(SL) * 0, 0, 0.35))
tb.parent = ins.parent = e
bits = []
q = random.Random(77)
for k in range(150):
    t = abs(q.gauss(0, 0.42))
    x, y = 0.30 - 0.36 * t + q.gauss(0, 0.05 + 0.16 * t), 24.52 + t * 1.15 + q.uniform(-0.04, 0.04)
    if abs(x) > 0.80:
        continue
    s = q.uniform(0.0065, 0.0115)
    v, f = ball(on_floor(x, y, 0.006 + s * 0.8 + (0.012 if t < 0.12 and q.random() < 0.5 else 0)), s, 3, 5, q.uniform(0.7, 1.1))
    bits.append(([tuple(c + q.uniform(-0.38, 0.38) * s for c in p) for p in v], f))
for k in range(60):                                     # trodden into the rows as well
    r, a_ = q.randrange(13), q.uniform(-6.5, 6.5)
    p, t = seat_place(r, a_)
    y = p.y + q.uniform(0.32, 0.75)
    if abs(p.x) < 1.0:
        continue
    s = q.uniform(0.006, 0.010)
    v, f = ball(on_floor(p.x, y, s * 0.6 - 0.003), s, 3, 5, 0.8)
    bits.append((v, f))
soup(bits, corn, "Popcorn")
# paper cups
for x, y, lie, a in ((-0.60, 23.2, 1, 1.3), (1.55, 14.2, 0, 0), (-5.1, 32.6, 1, 0.4), (0.66, 30.2, 1, 2.6)):
    e = put(None, "Cup", on_floor(x, y, 0.040 if lie else 0.001), (0, math.pi / 2 - 0.12 if lie else 0, a))
    lathe([(0.0001, 0.003), (0.027, 0.0), (0.028, 0.002), (0.039, 0.10), (0.041, 0.101), (0.041, 0.104), (0.038, 0.104), (0.027, 0.006)], fibre, "Cup", 20).parent = e
    tube([(0.010, 0.0, 0.02), (-0.012, 0.004, 0.135), (-0.032, 0.006, 0.160)], 0.0028, paper, "Straw", res=1).parent = e
# somebody's good umbrella, dropped across the aisle's edge
e = put(None, "Umbrella", on_floor(-0.62, 19.55, 0.030), (math.pi / 2 - math.atan(SL) - 0.012, 0, 0.13 + math.pi))
v, n_ = [], 32
for zz, r in ((0.0, 0.006), (0.05, 0.013), (0.18, 0.021), (0.36, 0.027), (0.50, 0.026), (0.56, 0.017), (0.585, 0.010)):
    v += [((r + 0.007 * (r / 0.027) * abs(math.sin(4 * a + zz * 5))) * math.cos(a), (r + 0.007 * (r / 0.027) * abs(math.sin(4 * a + zz * 5))) * math.sin(a), zz) for a in np.linspace(0, 2 * math.pi, n_, endpoint=False)]
mesh(v, [(j * n_ + i, j * n_ + (i + 1) % n_, (j + 1) * n_ + (i + 1) % n_, (j + 1) * n_ + i) for j in range(6) for i in range(n_)], navy, "Umbrella cloth", smooth=60).parent = e
tube([(0, 0, -0.05), (0, 0, 0.68)], 0.0045, steel, "Umbrella stick", res=1).parent = e
lathe([(0.0275, 0.40), (0.0345, 0.402), (0.0345, 0.418), (0.0275, 0.42)], navy, "Umbrella strap", 24).parent = e
tube([(0, 0, 0.62)] + [(0, 0, 0.70)] + [(0.038 - 0.038 * math.cos(a), 0, 0.74 + 0.040 * math.sin(a)) for a in np.linspace(0, math.pi * 1.12, 14)], 0.0095, oak, "Umbrella crook", res=2).parent = e
# spectacles in the middle of the carpet, unbroken so far
e = put(None, "Spectacles", on_floor(-0.18, 21.75, 0.004), (-math.atan(SL), 0, 0.75))
for s_ in (-1, 1):
    pts = [(s_ * 0.033 + 0.023 * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), 0.0, 0.019 + 0.018 * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)]
    tube(pts, 0.0019, bronze, "Rim", closed=True, res=1).parent = e
    mesh([(p[0], 0, p[2]) for p in pts], [tuple(range(22))], clear, "Lens").parent = e
    tube([(s_ * 0.056, 0, 0.026), (s_ * 0.060, 0.004, 0.026), (s_ * 0.063, 0.09, 0.022), (s_ * 0.062, 0.125, 0.006)], 0.0016, bronze, "Temple", res=1).parent = e
tube([(-0.010, 0, 0.024), (0, -0.003, 0.028), (0.010, 0, 0.024)], 0.0017, bronze, "Bridge", res=1).parent = e
# a handbag, tipped over on the front carpet with half its life out
bag = mat("Handbag", "brown_leather", 0.45, (0.060, 0.020, 0.012), (0.3, 0.6), normal=0.8, coat=0.25, dirt=0.45, wear=0.8)
H_ = local(0.98, 32.72, LOW + 0.008, -0.55, "Handbag")
v = []
for zz, w, d in ((0.0, 0.115, 0.046), (0.02, 0.128, 0.056), (0.09, 0.125, 0.050), (0.16, 0.108, 0.030), (0.175, 0.104, 0.024)):
    v += [(w * math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)), d * math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a)), zz) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
hb = put(None, "Bag", (0, 0, 0.055), (math.pi / 2 - 0.06, 0, 0))
mesh(v, [(j * 28 + i, j * 28 + (i + 1) % 28, (j + 1) * 28 + (i + 1) % 28, (j + 1) * 28 + i) for j in range(4) for i in range(28)] + [tuple(range(28))[::-1]], bag, "Bag", smooth=60).parent = hb
mesh([(p[0] * 0.97, p[1] * 0.95, p[2] - 0.004) for p in v[-28:]], [tuple(range(28))], rubber, "Bag mouth").parent = hb
for s_ in (-1, 1):
    tube([(p[0] * 1.01, p[1] * 1.12 + s_ * 0.002, p[2] + 0.002) for p in (v[-28:][0:15] if s_ > 0 else v[-28:][14:] + v[-28:][:1])], 0.0036, brass, "Bag frame", res=1).parent = hb
    lathe([(0.0001, 0.009), (0.006, 0.007), (0.007, 0.003), (0.003, 0.0)], brass, "Clasp", 12, loc=(s_ * 0.006, s_ * 0.004, 0.179)).parent = hb
tube([(-0.104 + 0.208 * t, 0.03 + 0.10 * math.sin(math.pi * t), 0.175 + 0.085 * math.sin(math.pi * t) ** 0.6) for t in np.linspace(0, 1, 20)], 0.0050, bag, "Bag strap", res=1).parent = hb
H_(hb)
H_(lathe([(0.0001, 0), (0.0085, 0), (0.0085, 0.030), (0.0092, 0.031), (0.0092, 0.052), (0.0001, 0.052)], brass, "Lipstick", 16, loc=(0.06, -0.235, 0.0095), rot=(0, math.pi / 2, 0.7)))
H_(lathe([(0.0001, 0), (0.028, 0), (0.030, 0.003), (0.030, 0.008), (0.028, 0.011), (0.0001, 0.012)], leaf, "Compact", 24, loc=(-0.05, -0.25, 0.0)))
for k in range(9):
    H_(lathe([(0.0001, 0.0), (0.0105, 0.0), (0.0110, 0.0008), (0.0105, 0.0017), (0.0001, 0.0017)], brass if k % 3 else steel, "Coin", 12, loc=(q.gauss(0.0, 0.10), -0.24 - abs(q.gauss(0, 0.09)), 0.0004 * k)))
H_(box(0.02, -0.33, 0.0, 0.055, 0.030, 0.0008, paper, 0, "Ticket", 1, rot=(0, 0, 0.5)), box(-0.11, -0.20, 0.0, 0.055, 0.030, 0.0008, paper, 0, "Ticket", 1, rot=(0, 0, -0.9)))
# ticket stubs everywhere
bits = []
for k in range(150):
    x, y = (q.uniform(-0.8, 0.8), q.uniform(16.4, 33.4)) if k % 3 else (q.uniform(-7, 7), q.choice((q.uniform(13.2, 15.9), q.uniform(32.6, 33.8))))
    if abs(x) > 4.2 and y > 32:
        continue
    a, s = q.uniform(0, 6.28), q.uniform(0.007, 0.018)
    sl_ = -SL if Y0 < y < Y1 else 0
    pts = [(-s, -s * 0.5), (s, -s * 0.5), (s, s * 0.5), (-s, s * 0.5)]
    pts = [(c * math.cos(a) - d * math.sin(a), c * math.sin(a) + d * math.cos(a)) for c, d in pts]
    bits.append(([(x + c, y + d, fz(y) + sl_ * d + 0.0085 + (0.003 if i == 2 else 0)) for i, (c, d) in enumerate(pts)], [(0, 1, 2, 3)]))
soup(bits[::2], paper, "Stubs")
soup(bits[1::2], fibre, "Stubs")


def coat(r, n, m, flip=1):
    """A coat thrown over the back of a seat, by somebody who meant to come straight back. Cut and dropped in blender/art_house_coat.py."""
    p, t = seat_place(r, arc_of(n))
    d = np.load(ART / "house_coat.npz")
    v, f, uv_ = d["v"] * (flip, 1, 1), d["f"], d["uv"]
    o = mesh([tuple(map(float, q)) for q in v], [tuple(map(int, q))[::flip] for q in f], m, "Coat", smooth=180, loc=p, rot=(0, 0, t))
    o.data.uv_layers.new(name="Tile").data.foreach_set("uv", [float(c) / 0.35 for q in f for k in q[::flip] for c in uv_[k]])
    o["own"] = True


coat(3, 12, tweed)
coat(9, 14, navy, -1)
# a hat left on one of the seats that stayed down
p, t = seat_place(10, arc_of(14))
c = Matrix.Translation(p) @ Matrix.Rotation(t, 4, "Z") @ Vector((0.0, 0.20, 0.425 + 0.058))
hat = lathe([(0.150, 0.016), (0.155, 0.012), (0.150, 0.008), (0.115, 0.002), (0.092, 0.004), (0.090, 0.05), (0.082, 0.095), (0.062, 0.112), (0.030, 0.104), (0.0001, 0.098)], tweed, "Hat", 32, 60, loc=c, rot=(0.05, 0.03, t + 0.4))
bend(hat.data, lambda x, y, zz: (x * 1.0, y * 1.14, zz - (0.028 * math.exp(-(x / 0.022) ** 2) if zz > 0.09 else 0) + 0.010 * (abs(x) / 0.15) ** 2))
band = lathe([(0.0935, 0.006), (0.0935, 0.030)], black_b, "Hat band", 32, loc=c, rot=(0.05, 0.03, t + 0.4))
bend(band.data, lambda x, y, zz: (x, y * 1.14, zz))


# ---------------------------------------------------------------- the last scene: somebody in B14
# Hidden by the game until the ending. Not in the light sheet's shadows: the figure is left out of every render of the room itself.
GUEST = bool(os.environ.get("GUEST"))
silk = art_mat("Headscarf", "silk", 0.36, sheen=0.1, coat=0.12)
WEAR = dict(coat=navy, silk=silk, dark=wool, leather=bag)
d = np.load(ART / "house_guest.npz")
sitter = []
for i, (nm, m) in enumerate(json.loads(str(d["names"]))):
    v, f = d[f"v{i}"], d[f"f{i}"]
    o = mesh([tuple(map(float, q)) for q in v], [tuple(map(int, q)) for q in f], WEAR[m], "Guest " + nm, smooth=180 if nm in ("coat", "scarf", "scarf tail", "gloves") else 60)
    if m == "silk":
        o.data.uv_layers.new(name="Tile").data.foreach_set("uv", [float(c) for q in f for k in q for c in (d["uv"][k] if nm == "scarf" else d["tail_uv"][k] if nm == "scarf tail" else (0.5 + v[k][0] * 0.5, 0.02))])
        o["own"] = True
    o.matrix_world = M14 @ o.matrix_basis
    sitter.append(o)
# her bag, stood on the floor by her feet
b = put(None, "Guest bag", (0, 0, 0))
v = []
for zz, w, dd in ((0.0, 0.112, 0.044), (0.02, 0.124, 0.054), (0.09, 0.121, 0.048), (0.16, 0.104, 0.024), (0.175, 0.100, 0.013)):
    v += [(w * math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)), dd * math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a)), zz) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
ps = [mesh(v, [(j * 28 + i, j * 28 + (i + 1) % 28, (j + 1) * 28 + (i + 1) % 28, (j + 1) * 28 + i) for j in range(4) for i in range(28)] + [tuple(range(28))[::-1], tuple(range(112, 140))], bag, "Guest bag", smooth=60)]
ps.append(tube([(p[0] * 1.01, p[1] * 1.1, p[2] + 0.002) for p in v[-28:]], 0.0036, brass, "Guest bag frame", closed=True, res=1))
for s_ in (-1, 1):
    ps.append(lathe([(0.0001, 0.009), (0.006, 0.007), (0.007, 0.003), (0.003, 0.0)], brass, "Guest clasp", 12, loc=(s_ * 0.006, s_ * 0.004, 0.179)))
    ps.append(tube([(-0.088 + 0.176 * t, s_ * (0.012 + 0.026 * math.sin(math.pi * t)), 0.175 + 0.105 * math.sin(math.pi * t) ** 0.55) for t in np.linspace(0, 1, 18)], 0.0046, bag, "Guest bag handle", res=1))
C.view_layer.update()
deps = C.evaluated_depsgraph_get()
for i, o in enumerate(ps):                                   # tubes made solid now, or finish() would bring them back unhidden
    if o.type != "MESH":
        ps[i] = put(bpy.data.meshes.new_from_object(o.evaluated_get(deps), depsgraph=deps), o.name)
        bpy.data.objects.remove(o)
for o in ps:
    o.parent = b
b.matrix_world = M14 @ Matrix.Translation((0.205, 0.60, 0.004)) @ Matrix.Rotation(1.25, 4, "Z")
sitter += ps
node("guest", [o for o in sitter if o not in ps] + [b], tuple(hinge))
node("b14.back", [back14], tuple(hinge))                     # its own piece, so nothing thinks the figure hides it for good
for o in sitter:
    o.hide_render = not GUEST
if GUEST:                                                     # for pictures only: the seat as it is when somebody is in it
    turn_ = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(-77), 4, axis) @ Matrix.Translation(-hinge)
    for o in seat_parts:
        o.matrix_world = turn_ @ o.matrix_world


# ---------------------------------------------------------------- light
light("area", (0, SCY - 0.06, (SCB + SCT) / 2), (1.0, 0.57, 0.30), 900, "screen", SCW * 2, aim=(0, 20, (SCB + SCT) / 2), size_y=SCT - SCB)
for sx in (-1, 1):                                     # warm light up the great curtains and the gold of the arch
    light("spot", (sx * 6.0, 34.75, STAGE + 0.12), 2300, 210, "lit", 0.10, aim=(sx * 6.25, 35.7, 4.2), angle=70, blend=0.9)
    light("spot", (sx * 7.3, 33.7, STAGE + 0.35), 2350, 260, "lit", 0.10, aim=(sx * 7.3, 34.6, 5.5), angle=60, blend=0.9)
# what is left when the power goes: rain light down the smoke lantern over the stage
sky((0.10, 0.17, 0.30), 0.0)
bx(-3.7, -1.7, 34.9, 36.3, 8.24, 8.26, sky_g, 0, "Smoke lantern")
light("spot", (-2.7, 35.55, 8.1), (0.50, 0.63, 0.92), 16000, "night", 0.5, aim=(-2.9, 34.9, STAGE), angle=44, blend=0.8)
light("area", (0, 36.0, 7.9), (0.46, 0.60, 0.92), 1500, "night", 6.0, aim=(0, 28, 0), size_y=1.2)

# ---------------------------------------------------------------- where the player can go
walk("back", [(-WX, BACK, HI), (WX, BACK, HI), (WX, Y0, HI), (-WX, Y0, HI)], "carpet")
walk("aisle", [(-AISLE, Y0, HI), (AISLE, Y0, HI), (AISLE, Y1, LOW), (-AISLE, Y1, LOW)], "carpet")
for sx, nm in ((-1, "west"), (1, "east")):
    a, b = sorted((sx * 7.6, sx * WX))
    walk("side." + nm, [(a, Y0, HI), (b, Y0, HI), (b, Y1, LOW), (a, Y1, LOW)], "carpet")
walk("front", [(-WX, Y1, LOW), (WX, Y1, LOW), (WX, EDGE, LOW), (-WX, EDGE, LOW)], "carpet")
# row B, from the aisle to seat 15: between its own seats and the backs of row A
yb = seat_place(1, 1.5)[0].y
walk("rowB", [(AISLE, yb + 0.28, fz(yb + 0.28)), (3.1, yb + 0.38, fz(yb + 0.38)), (3.1, yb + 0.90, fz(yb + 0.90)), (AISLE, yb + 0.80, fz(yb + 0.80))], "boards")
for sx, nm in ((-1, "west"), (1, "east")):
    walk("steps." + nm, [(sx * STX - STW / 2, EDGE - 0.05 - 6 * GO, LOW), (sx * STX + STW / 2, EDGE - 0.05 - 6 * GO, LOW), (sx * STX + STW / 2, EDGE, STAGE), (sx * STX - STW / 2, EDGE, STAGE)], "carpet")
walk("stage", [(-6.6, EDGE, STAGE), (6.6, EDGE, STAGE), (6.6, SCY - 0.3, STAGE), (-6.6, SCY - 0.3, STAGE)], "boards")

spot("enter", (0.0, 13.7, HI), (0, 37, 3.6))
p14_ = B14[0]
for nm, x in (("finale", 0.0), ("finale.west", -(7.6 + WX) / 2), ("finale.east", (7.6 + WX) / 2)):      # the ways down to row B
    y = p14_.y - 4.0 + (0 if x == 0 else 0)
    spot(nm, (x, y, fz(y)), tuple(p14_ + Vector((0, 0, 1.0))))
spot("b14", (B14[0].x - 0.05, B14[0].y + 0.62, fz(B14[0].y + 0.62)), tuple(B14[0] + Vector((0, 0.05, 0.6))))
spot("stage", (-1.2, 34.5, STAGE), (0, 14, 3.0))
spot("lectern", (LX + 0.05, LY + 0.85, STAGE), (LX, LY, STAGE + 0.95))
spot("board", (KX - 0.05, KY - 0.95, LOW), (KX, KY, LOW + 0.9))
probe((0, 18, 2.4), (-WX, BACK, -0.2), (WX, 24, TOP))
probe((0, 29, 1.2), (-WX, 24, LOW), (WX, 34.2, TOP))
probe((0, 35, 1.6), (-8.0, 33.0, LOW), (8.0, 37.0, 8.3))

E = 1.62
bp = B14[0]
shot("enter", (0.25, 14.3, HI + E), (0, 34, 2.9), 20)
shot("b14", (bp.x - 0.45, bp.y - 1.75, fz(bp.y - 1.75) + 1.45), (bp.x - 0.25, bp.y + 2.2, -0.35), 26)
shot("stage", (-1.2, 32.6, LOW + E), (-2.6, 35.6, 0.6), 24)
shot("back", (0.4, 35.6, STAGE + E), (0, 14, 4.0), 18)
shot("board", (6.2, 32.0, LOW + E), (7.2, 33.3, -0.5), 26)
shot("dark", (0.25, 14.3, HI + E), (0, 34, 2.55), 21, layers={"lit": 0, "screen": 0})
shot("finale", (0.30, seat_place(3, 1)[0].y - 0.35, fz(seat_place(3, 1)[0].y) + 1.58), (1.25, 34, -0.55), 24, layers={"lit": 0})
for nm, x in (("finale", 0.0), ("finale.west", -(7.6 + WX) / 2), ("finale.east", (7.6 + WX) / 2)):
    y = p14_.y - 4.0
    shot(("guest" + nm[6:]) if x else "guest", (x, y, fz(y) + E), (p14_.x, p14_.y, fz(p14_.y) + 1.35), 28, layers={"lit": 0})
shot("guest2", (0.55, bp.y - 1.55, fz(bp.y - 1.55) + 1.50), (bp.x, bp.y, fz(bp.y) + 0.98), 32, layers={"lit": 0})
shot("guest3", (bp.x + 0.25, bp.y - 1.0, fz(bp.y - 1.0) + 1.42), (bp.x, bp.y, fz(bp.y) + 1.05), 40, layers={"lit": 0})
shot("guest4", (bp.x - 0.75, bp.y - 0.35, fz(bp.y) + 1.35), (bp.x, bp.y + 0.15, fz(bp.y) + 0.85), 26, layers={"lit": 0})
shot("lectern", (-2.35, 36.35, STAGE + 1.55), (-2.95, 34.9, STAGE + 0.85), 26)
shot("tray", (KX + 0.02, KY - 0.62, LOW + 1.28), (KX, KY - 0.12, LOW + 0.72), 24)
shot("plate", (bp.x + 0.02, bp.y + 0.62, fz(bp.y) + 0.98), (bp.x - 0.05, bp.y + 0.05, fz(bp.y) + 0.70), 26)
shot("jacket2", (-0.55, 27.6, fz(27.6) + 1.35), (-1.25, 26.75, fz(26.7) + 0.72), 32)
shot("coat", (0.35, 19.6, fz(19.6) + 1.35), (1.3, 20.9, fz(20.6) + 0.6), 28)
shot("knit", (bp.x - 0.05, bp.y + 0.50, fz(bp.y) + 0.82), (bp.x - 0.27, bp.y + 0.09, fz(bp.y) + 0.58), 40)
shot("wreath", (-0.6, 34.0, STAGE + 1.25), (-0.75, 35.2, STAGE + 0.78), 30)
shot("spill", (-0.1, 23.6, fz(23.6) + 1.2), (0.12, 24.9, fz(24.9)), 26)
shot("jacket", (-0.2, 24.6, fz(24.6) + 1.45), (-1.1, 26.6, fz(26.6) + 0.7), 28)
shot("seat", (-0.55, 20.3, fz(20.3) + 1.15), (1.35, 21.6, fz(21.6) + 0.45), 32)
shot("face", (0.55, bp.y + 1.05, fz(bp.y) + 1.35), (bp.x + 0.15, bp.y, fz(bp.y) + 0.52), 26)
shot("side", (7.9, 17.5, fz(17.5) + E), (3.0, 34.0, 3.2), 18)

# ---------------------------------------------------------------- count, and leave out what is not used
used = {m.name for o in C.scene.objects if o.type in ("MESH", "CURVE", "FONT") for m in o.data.materials if m}
for k in [k for k in MATS if k not in used]:
    del MATS[k]
if os.environ.get("SEATOUT"):                             # the seat by itself, for blender/art_house_coat.py to drop a coat on
    P_, F_ = [], []
    for d, dx in ((RICH["", 79], 0), (STD, -GAP / 2), (STD, GAP / 2)):
        n0 = len(P_)
        P_ += [(p.co.x + dx, p.co.y, p.co.z) for p in d.vertices]
        d.calc_loop_triangles()
        F_ += [tuple(n0 + i for i in q.vertices) for q in d.loop_triangles]
    np.savez(os.environ["SEATOUT"], v=np.array(P_), f=np.array(F_))
    raise SystemExit
finish()
tri = 0
for o in C.scene.objects:
    if o.type == "MESH":
        tri += sum(len(p.vertices) - 2 for p in o.data.polygons)
print("TRIANGLES", tri)
print("SURFACES", len(MATS), sorted(MATS))
if os.environ.get("COUNT"):
    from collections import Counter
    k = Counter()
    for o in C.scene.objects:
        if o.type == "MESH":
            k[o.name.split(".")[0]] += sum(len(p.vertices) - 2 for p in o.data.polygons)
    print("\n".join(f"COUNT {n} {c}" for n, c in k.most_common(40)))
