"""The service alley beside the Marlow, in rain. x -13..-8.5, y -3..34, ground about z 0.10. The street is south; the theatre's flank is east.
Maya's balcony hangs over the torn awning. There is nothing here to see of her: tape, two markers, a folded sheet."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403
import alley_van  # noqa: E402

zone("alley", layers=("night", "lit", "van"), exposure=0.6, kelvin_=3900, air=(0.010, 0.014, 0.022), haze=0.012)
rng = random.Random(912)
G = 0.10                         # ground
W, E1, E2 = -13.0, -8.5, -9.2    # neighbour's wall; the Marlow's flank; the auditorium, which stands out further
STEP, TALL, NORTH = 12.95, 19.0, 33.6
LOW = 6.0                        # the neighbour's parapet: from the balcony you look over it to the harbour
FUT = "/System/Library/Fonts/Supplemental/Futura.ttc"

# ---------------------------------------------------------------- surfaces
setts = mat("Wet setts", "own_alley_setts", 5.0, None, (0.0, 1.0), mirror=1.0, coat=0.35, dirt=0.3, stain=0.12, stain_scale=0.35)
stone = mat("Wet kerbstone", "concrete_wall_007", 2.3, (0.072, 0.066, 0.056), (0.12, 0.6), normal=1.5, coat=0.35, dirt=0.65, wear=0.12, stain=0.55, stain_scale=1.6)
plaster = mat("Sooted render", "worn_plaster_wall", 3.1, (0.170, 0.128, 0.088), (0.25, 0.85), normal=1.3, coat=0.28, dirt=0.55, low=0.55, stain=0.50, stain_scale=0.45)
BRICK = (0.105, 0.070, 0.052)
brick = mat("Marlow brick", "brick_wall_10", 1.6, BRICK, (0.25, 0.9), normal=1.2, coat=0.2, dirt=0.5, stain=0.45, stain_scale=0.4)
ghost = mat("Ghost sign", "own_alley_ghost", 1.0, None, (0.25, 0.9), normal=1.2, coat=0.2, dirt=0.5, stain=0.45, stain_scale=0.4)
brick2 = mat("Neighbour brick", "factory_brick", 1.7, (0.130, 0.074, 0.050), (0.2, 0.85), normal=1.4, coat=0.25, dirt=0.6, low=0.5, stain=0.7, stain_scale=0.55)
iron = mat("Black iron", "green_metal_rust", 0.9, (0.018, 0.017, 0.018), (0.25, 0.7), metal=0.4, normal=0.8, coat=0.3, dirt=0.5, wear=0.5, stain=0.4, stain_scale=3)
rust = mat("Rusted iron", "rusty_metal_04", 1.1, (0.10, 0.045, 0.024), (0.35, 0.95), metal=0.3, normal=0.8, dirt=0.5, wear=0.3)
galv = mat("Galvanised", "corrugated_iron", 1.2, (0.24, 0.25, 0.26), (0.25, 0.65), metal=0.9, normal=0.15, dirt=0.5, stain=0.45, stain_scale=2.5, wear=0.2)
steel = mat("Bright scar", None, 1, (0.44, 0.42, 0.39), 0.38, metal=0.65, dirt=0.3, stain=0.45, stain_scale=55)
oxide = mat("Exit door paint", "green_metal_rust", 1.6, (0.064, 0.022, 0.018), (0.2, 0.6), normal=0.7, coat=0.35, dirt=0.5, wear=0.9, low=0.55, stain=0.3, stain_scale=1.6)
greenp = mat("Bin paint", "green_metal_rust", 1.3, (0.035, 0.075, 0.050), (0.2, 0.65), normal=0.9, coat=0.4, dirt=0.55, wear=1.0, low=0.5, stain=0.35, stain_scale=1.6)
canvas = mat("Awning canvas", "own_alley_canvas", 1.0, None, (0.15, 0.9), normal=1.0, coat=0.22, dirt=0.4, stain=0.25, stain_scale=1.5)
timber = mat("Weathered paint", "wood_table_worn", 1.3, (0.055, 0.050, 0.042), (0.3, 0.8), normal=0.7, dirt=0.6, wear=0.5, stain=0.35, stain_scale=3, grain=True)
crate_w = mat("Crate wood", "wood_floor_worn", 1.4, (0.17, 0.105, 0.055), (0.35, 0.85), normal=1.0, dirt=0.6, wear=0.4, stain=0.4, stain_scale=2.5, grain=True)
card = mat("Sodden cardboard", "own_alley_card", 1.0, None, (0.1, 0.9), normal=1.0, coat=0.25, dirt=0.4, stain=0.3, stain_scale=3.0)
velvet = mat("Seat velvet", "own_velvet", 0.5, (0.105, 0.008, 0.010), (0.55, 0.95), normal=0.5, sheen=0.06, dirt=0.7, stain=0.45, stain_scale=3)
seat_iron = mat("Seat iron", "green_metal_rust", 0.7, (0.050, 0.030, 0.020), (0.25, 0.6), metal=0.4, normal=0.8, coat=0.4, dirt=0.5, wear=0.7)
arm_wood = mat("Seat arm", "walnut_veneer", 0.7, (0.062, 0.026, 0.012), (0.15, 0.45), normal=0.4, coat=0.6, dirt=0.4, wear=0.3, grain=True)
ticking = mat("Mattress ticking", "own_alley_ticking", 1.0, None, (0.2, 0.9), normal=1.0, coat=0.2, dirt=0.3, stain=0.12, stain_scale=2)
tape_m = mat("Police tape", "own_alley_tape", 1.0, None, (0.1, 0.5), normal=0.5, coat=0.6, dirt=0.15, stain=0.1)
sheet = mat("Folded sheet", None, 1, (0.026, 0.050, 0.072), 0.24, coat=0.8, dirt=0.7, stain=0.3, stain_scale=5)
moss = mat("Moss", "terry_cloth", 0.25, (0.017, 0.024, 0.006), (0.6, 1.0), normal=1.5, dirt=0.6, stain=0.5, stain_scale=6)
black = mat("Gap", None, 1, (0.004, 0.004, 0.005), 0.8, dirt=0, stain=0)
rubber = mat("Black rubber", None, 1, (0.014, 0.014, 0.015), 0.42, coat=0.3, dirt=0.4, stain=0.3, stain_scale=6)
plastic = rubber
cup_m = mat("Paper cup", None, 1, (0.36, 0.035, 0.028), 0.5, coat=0.3, dirt=0.35, stain=0.2, stain_scale=30)
cup_w = mat("Paper", None, 1, (0.62, 0.57, 0.48), 0.6, dirt=0.3, stain=0.25, stain_scale=12)
leaf_m = mat("Wet leaf", None, 1, (0.085, 0.040, 0.012), 0.25, coat=0.8, dirt=0.2, stain=0.6, stain_scale=11)
slate = tar = mat("Backdrop road", "asphalt_02", 3.0, (0.020, 0.020, 0.022), (0.04, 0.5), normal=1.0, coat=0.6, stain=0.5, stain_scale=0.4, dirt=0.2)
curtain = cup_w
water = mat("Falling water", None, 1, (0.16, 0.19, 0.22), 0.07, coat=1.0, dirt=0, stain=0)
pane = glass("Old window", (0.55, 0.60, 0.58), dirt=0.2, rough=0.04, rain=True)
ice = mat("Glass crumbs", None, 1, (0.12, 0.17, 0.16), 0.10, metal=0.25, coat=1.0, dirt=0, stain=0)

sodium = glow("Sodium lamp", (1.0, 0.36, 0.05), 24, "night")
caged = glow("Caged bulb", (1.0, 0.55, 0.20), 30, "lit")
leak = glow("Booth light", (1.0, 0.42, 0.12), 0.42, "lit")
stray = glow("Stray window", (1.0, 0.46, 0.14), 0.6, "van")
faint = glow("Far window", (0.55, 0.70, 1.0), 0.28, "night")
exit_red = glow("Exit glass", (1.0, 0.05, 0.02), 1.6, "night")


# ---------------------------------------------------------------- tools
def strut(p, q, w, d=None, up=(0, 0, 1)):
    """A square bar between two points, for soup()."""
    d = d or w
    p, q = Vector(p), Vector(q)
    a = (q - p).normalized()
    u = Vector(up)
    if abs(a.dot(u)) > 0.98:
        u = Vector((1, 0, 0))
    s = a.cross(u).normalized()
    t = s.cross(a)
    v = [tuple(c + s * (i * w / 2) + t * (j * d / 2)) for c in (p, q) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def rod(pts, r, n=6, taper=None):
    """A round bar through points, for soup()."""
    pts = [Vector(p) for p in pts]
    v, f, k = [], [], len(pts)
    ref = Vector((0.31, 0.17, 0.93))
    for i, p in enumerate(pts):
        a = (pts[min(k - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        s = a.cross(ref).normalized()
        t = s.cross(a)
        q = r * (taper[i] if taper else 1)
        v += [tuple(p + (s * math.cos(b) + t * math.sin(b)) * q) for b in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        if i:
            f += [((i - 1) * n + j, (i - 1) * n + (j + 1) % n, i * n + (j + 1) % n, i * n + j) for j in range(n)]
    return v, [tuple(q[::-1]) for q in f] + [tuple(range(n)), tuple(range(len(v) - 1, len(v) - n - 1, -1))]


def rivet(p, n, r=0.011, sides=8):
    n = Vector(n).normalized()
    s = n.cross(Vector((0.3, 0.2, 0.9))).normalized()
    t = n.cross(s)
    v = [tuple(Vector(p) + (s * math.cos(a) + t * math.sin(a)) * r * k + n * r * h) for k, h in ((1, 0), (0.75, 0.5)) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)]
    v.append(tuple(Vector(p) + n * r * 0.68))
    return v, [(j, (j + 1) % sides, sides + (j + 1) % sides, sides + j) for j in range(sides)] + [(sides + j, sides + (j + 1) % sides, 2 * sides) for j in range(sides)]


def cloth(G_, T_, name="Canvas", flip=False, m=None, thick=0.004):
    """A sheet through a grid of points, with its own weave coordinates, given a little thickness."""
    k, n = G_.shape[:2]
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(k - 1) for j in range(n - 1)]
    if flip:
        f = [q[::-1] for q in f]
    o = mesh(G_.reshape(-1, 3).tolist(), f, m or canvas, name, smooth=180)
    t = o.data.uv_layers.new(name="Tile")
    T = T_.reshape(-1, 2)
    for l in o.data.loops:
        t.data[l.index].uv = T[l.vertex_index]
    if thick:
        s = o.modifiers.new("Solid", "SOLIDIFY")
        s.thickness, s.offset = thick, 0
    o["own"] = True
    return o


def plain(axis, at, face, a0, a1, z0, z1, m, tile, holes=(), shift=(0, 0), name="Wall"):
    """A flat wall. axis 'x': stands at x=at and runs along y; axis 'y': the other way. face: which way it looks (+1/-1). holes: (from, to, foot, head)."""
    A = sorted({a0, a1, *[min(max(v, a0), a1) for h in holes for v in h[:2]]})
    Z = sorted({z0, z1, *[min(max(v, z0), z1) for h in holes for v in h[2:]]})
    v, f, idx = [], [], {}
    def p(a, z):
        if (a, z) not in idx:
            idx[a, z] = len(v)
            v.append((at, a, z) if axis == "x" else (a, at, z))
        return idx[a, z]
    out = (face > 0) if axis == "x" else (face < 0)
    for a, b in zip(A, A[1:]):
        for c, d in zip(Z, Z[1:]):
            if any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in holes):
                continue
            q = (p(a, c), p(b, c), p(b, d), p(a, d))
            f.append(q if out else q[::-1])
    o = mesh(v, f, m, name)
    t = o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        q = v[l.vertex_index]
        t.data[l.index].uv = ((q[1 if axis == "x" else 0] + shift[0]) / tile, (q[2] + shift[1]) / tile)
    o["own"] = True
    return o


def reveal(at, face, h, deep, m, name="Reveal"):
    """The thickness of a wall round an opening in a wall that runs along y."""
    y0, y1, z0, z1 = h
    b = at - face * deep
    v = [(x, y, z) for x in (at, b) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))]
    f = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    return mesh(v, f if face > 0 else [q[::-1] for q in f], m, name)


def downpipe(x, y, z0, z1, r=0.05, face=-1, m=None, shoe=True):
    m = m or iron
    c = x + face * (r + 0.035)
    pts = [(c, y, z1), (c, y, z0 + 0.22)] + ([(c, y, z0 + 0.14), (c + face * 0.04, y, z0 + 0.07), (c + face * 0.13, y, z0 + 0.04)] if shoe else [(c, y, z0)])
    tube(pts, r, m, "Downpipe", res=3)
    z = z0 + 0.5
    while z < z1:
        lathe([(r, -0.05), (r + 0.012, -0.045), (r + 0.014, 0.04), (r + 0.002, 0.055)], m, "Pipe socket", 16, loc=(c, y, z))
        box(x + face * 0.012, y, z - 0.045, 0.024, r * 3.4, 0.03, m, 0.004, "Pipe ear", 1)
        z += 1.83


def sash(x, face, y, z, w, h, inside=None, bars=False, seed=0):
    """An old sash window let into a wall. x is the wall's face. Returns the hole it wants."""
    hole = (y - w / 2, y + w / 2, z, z + h)
    deep = 0.13
    reveal(x, face, hole, deep + 0.02, brick2)
    g = x - face * deep
    r = random.Random(seed)
    for q in (-1, 1):
        box(g, y + q * (w / 2 - 0.025), z, 0.07, 0.05, h, timber, 0.004, "Sash box")
    box(g, y, z + h - 0.05, 0.07, w, 0.05, timber, 0.004, "Sash head")
    for s, (a, b) in enumerate(((0.0, h / 2 + 0.02), (h / 2 - 0.02, h - 0.05))):
        d = g + face * (0.012 if s == 0 else -0.018)
        for zz, t in ((z + a, 0.055), (z + b - 0.04, 0.04)):
            box(d, y, zz, 0.034, w - 0.09, t, timber, 0.004, "Sash rail")
        for q in (-1, 0, 1):
            box(d, y + q * (w / 2 - 0.068), z + a, 0.034 if q else 0.026, 0.042 if q else 0.022, b - a, timber, 0.004, "Sash stile")
        box(d, y, z + a + 0.02, 0.004, w - 0.12, b - a - 0.04, pane, 0, "Pane")
    if inside == "net":
        n = 40
        G_, T_ = np.zeros((2, n, 3)), np.zeros((2, n, 2))
        for i in range(2):
            for j in range(n):
                q = j / (n - 1)
                G_[i, j] = (g - face * (0.09 + 0.018 * math.sin(q * 34 + seed)), y - w / 2 + q * w, z + i * h)
                T_[i, j] = (q * w * 1.6, i * h)
        cloth(G_, T_, "Net", m=curtain, thick=0)
    elif inside:
        plain("x", g - face * 0.10, face, *hole, inside, 1, name="Lit room")
    plain("x", g - face * 0.22, face, y - w / 2 - 0.2, y + w / 2 + 0.2, z - 0.2, z + h + 0.2, black, 1, name="Dark room")
    box(x + face * 0.02, y, z - 0.085, 0.20, w + 0.18, 0.085, stone, 0.010, "Sill", 2, rot=(0, face * 0.05, 0))
    box(x + face * 0.008, y, z + h, 0.05, w + 0.24, 0.20, stone, 0.008, "Lintel")
    if bars:
        ps = [strut((x + face * 0.05, y - w / 2 - 0.06, zz), (x + face * 0.05, y + w / 2 + 0.06, zz), 0.012, 0.045) for zz in (z + 0.12, z + h / 2, z + h - 0.12)]
        n = round(w / 0.115)
        for k in range(n + 1):
            yy = y - w / 2 + 0.02 + k * (w - 0.04) / n
            bend = r.uniform(-0.012, 0.012)
            ps.append(rod([(x + face * 0.05, yy, z + 0.02), (x + face * (0.05 + abs(bend)), yy + bend, z + h / 2), (x + face * 0.05, yy, z + h - 0.02)], 0.009, 8))
        soup(ps, iron, "Window bars", 40)
    return hole


# ---------------------------------------------------------------- the ground: setts laid to a dished channel
CX = -10.85                      # the channel
YS = [-3.0, 1.6, 7.0, 11.0, 13.6, 18.4, 24.0, 29.5, 40.0]
for i, (y0, y1) in enumerate(zip(YS, YS[1:])):   # each bay laid by a different hand, so nothing repeats
    right = E1 + 0.1 if y0 < 13 else E2 + 0.1
    for j, (x0, x1) in enumerate(((W - 0.1, CX - 0.17), (CX + 0.17, right))):
        zl = lambda x: G + 0.006 - 0.012 * (1 - min(1, abs(x - CX) / 2.1))
        o = mesh([(x0, y0, zl(x0)), (x1, y0, zl(x1)), (x1, y1, zl(x1)), (x0, y1, zl(x0))], [(0, 1, 2, 3)], setts, "Ground")
        t = o.data.uv_layers.new(name="Tile")
        su, sv = (i * 0.377 + j * 0.51) % 1, (i * 0.61 + j * 0.23) % 1
        sg = -1 if (i + j) % 2 else 1
        for l in o.data.loops:
            q = o.data.vertices[l.vertex_index].co
            t.data[l.index].uv = (sg * q.x / 5 + su, sg * q.y / 5 + sv)
        o["own"] = True
ps, y = [], -3.0
r = random.Random(4)
while y < 40:                    # two rows of long channel stones, worn hollow
    n = r.uniform(0.42, 0.66)
    for q in (-1, 1):
        x0, x1 = (CX - 0.172, CX - 0.004) if q < 0 else (CX + 0.004, CX + 0.172)
        a, b = (G - 0.004, G - 0.016) if q < 0 else (G - 0.016, G - 0.004)
        d = r.uniform(-0.002, 0.002)
        v = [(x0, y + 0.005, a + d), (x1, y + 0.005, b + d), (x1, y + n - 0.005, b + d), (x0, y + n - 0.005, a + d), (x0, y, G - 0.05), (x1, y, G - 0.05), (x1, y + n, G - 0.05), (x0, y + n, G - 0.05)]
        ps.append((v, [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]))
    y += n
channel = mat("Channel stone", "concrete_wall_007", 2.9, (0.060, 0.057, 0.052), (0.03, 0.30), normal=0.5, coat=0.6, mirror=1.0, dirt=0.3, stain=0.3, stain_scale=2.0)
soup(ps, channel, "Channel", 30)
box(CX, 18.5, G - 0.055, 0.40, 43.0, 0.036, black, 0, "Channel bed")
for y in (2.9, 10.45, 22.0):     # cast gratings, choked with leaves
    box(CX, y, G - 0.030, 0.46, 0.46, 0.034, black, 0, "Gully")
    g_ = [strut((CX - 0.23, y + q * 0.215, G - 0.002), (CX + 0.23, y + q * 0.215, G - 0.002), 0.03, 0.022) for q in (-1, 1)]
    g_ += [strut((CX + q * 0.215, y - 0.2, G - 0.002), (CX + q * 0.215, y + 0.2, G - 0.002), 0.03, 0.022) for q in (-1, 1)]
    g_ += [strut((CX - 0.17 + k * 0.0425, y - 0.2, G - 0.003), (CX - 0.17 + k * 0.0425, y + 0.2, G - 0.003), 0.017, 0.018) for k in range(9)]
    g_.append(strut((CX - 0.2, y, G - 0.004), (CX + 0.2, y, G - 0.004), 0.026, 0.018))
    soup(g_, iron, "Grating", 20)
for x, y0, y1, face in ((W, 0.62, 40, 1), (E1, 0.9, 11.05, -1), (E1, 12.72, 12.95, -1), (E2, 12.95, 40, -1)):   # a kerb of dressed stone along each wall
    y = y0
    while y < y1 - 0.05:
        n = min(r.uniform(0.75, 1.15), y1 - y)
        box(x + face * 0.09, y + n / 2, G - 0.03, 0.18 + r.uniform(-0.006, 0.006), n - 0.008, 0.115 + r.uniform(-0.006, 0.006), stone, 0.014, "Wall kerb", 1)
        y += n

# ---------------------------------------------------------------- west: the neighbour
wins = [sash(W, 1, 8.75, 1.42, 1.05, 1.15, "net", True, 3), sash(W, 1, 3.4, 3.55, 0.95, 1.45, None, False, 4), sash(W, 1, 7.4, 3.55, 0.95, 1.45, "net", False, 5), sash(W, 1, 13.6, 3.55, 0.95, 1.45, None, False, 6), sash(W, 1, 17.0, 3.55, 0.95, 1.45, "net", False, 7)]
plain("x", W, 1, 0.62, TALL, G - 0.05, LOW, brick2, 1.7, wins, name="Neighbour")
plain("x", W, 1, TALL, 44, G - 0.05, 12.0, brick2, 1.7, [sash(W, 1, 23.0, 5.2, 0.95, 1.5, None, False, 8), sash(W, 1, 27.6, 5.2, 0.95, 1.5, "net", False, 9), sash(W, 1, 23.0, 8.6, 0.95, 1.5, None, False, 10), sash(W, 1, 30.5, 8.6, 0.95, 1.5, None, False, 11)], shift=(0.7, 0.3), name="Tall block")
SX, SZ = -14.15, 8.75            # the light that goes out when you look at it
plain("y", TALL, -1, -21, W, LOW - 0.4, 12.0, brick2, 1.7, [(SX - 0.45, SX + 0.45, SZ, SZ + 1.4)], shift=(0.2, 0.3), name="Gable")
panel(SX, TALL + 0.16, SZ, 0.9, 1.4, stray, "-y", "Stray room")
for x, z, w, d, h in ((SX, SZ - 0.09, 1.08, 0.20, 0.09), (SX, SZ + 1.4, 1.14, 0.07, 0.20)):
    box(x, TALL, z, w, d, h, stone, 0.01, "Gable sill")
for x in (-0.43, 0, 0.43):
    box(SX + x, TALL + 0.10, SZ, 0.045 if x else 0.028, 0.05, 1.4, timber, 0.004, "Gable sash")
for z in (0, 0.68, 1.36):
    box(SX, TALL + 0.10, SZ + z, 0.9, 0.05, 0.045, timber, 0.004, "Gable sash")
light("area", (SX, TALL - 0.1, SZ + 0.7), 2600, 5, "van", 0.8, aim=(SX + 0.6, 10, 3), size_y=1.2)
y = 0.62          # the front of this row is the approved street's own
while y < TALL - 0.1:
    n = min(0.92, TALL - y)
    box(W - 0.11, y + n / 2, LOW + r.uniform(-0.003, 0.003), 0.36, n - 0.008, 0.10, stone, 0.014, "Coping")
    y += n
for y in np.arange(TALL + 0.5, 44, 1.0):
    box(W - 0.11, y, 12.0, 0.36, 0.99, 0.10, stone, 0.014, "Coping", 1)
box(-17.0, TALL + 0.1, 12.0, 8.1, 0.36, 0.10, stone, 0.014, "Coping")
plain("x", W - 0.28, -1, 0.62, TALL, LOW - 0.45, LOW, brick2, 1.7, name="Parapet back")
mesh([(-21, 0.7, LOW - 0.42), (W - 0.28, 0.7, LOW - 0.42), (W - 0.28, TALL, LOW - 0.42), (-21, TALL, LOW - 0.42)], [(0, 1, 2, 3)], slate, "Low roof")
for y, h in ((4.6, 1.25), (15.2, 1.5)):                                       # chimneys, for a skyline
    box(-14.4, y, LOW - 0.42, 0.62, 1.15, h + 0.42, brick2, 0.01, "Chimney")
    box(-14.4, y, LOW + h, 0.74, 1.27, 0.12, stone, 0.015, "Chimney cap")
    for q in (-0.35, 0, 0.35):
        lathe([(0.12, 0), (0.10, 0.03), (0.092, 0.30), (0.112, 0.33), (0.112, 0.38), (0.085, 0.38)], rust, "Chimney pot", 16, loc=(-14.4, y + q, LOW + h + 0.12))
# string course, corner stones, two flues, a dead vent, a downpipe, meters
for y0, y1, z in ((0.62, TALL, 3.10), (TALL, 44, 3.10)):
    box(W + 0.02, (y0 + y1) / 2, z, 0.10, y1 - y0, 0.13, stone, 0.012, "String course")
def flue(y, r_, z0, top, elbow=True):
    x = W + r_ + 0.07
    pts = ([(W - 0.05, y, z0), (x - r_ * 0.4, y, z0), (x, y, z0 + r_ * 0.9)] if elbow else [(x, y, z0)]) + [(x, y, top)]
    tube(pts, r_, galv, "Flue", res=4)
    z = z0 + 0.9
    while z < top - 0.2:
        lathe([(r_ + 0.001, -0.03), (r_ + 0.008, -0.022), (r_ + 0.008, 0.022), (r_ + 0.001, 0.03)], galv, "Flue band", 24, loc=(x, y, z))
        box(W + 0.035, y, z - 0.012, 0.07, 0.035, 0.024, rust, 0.003, "Flue strap", 1)
        z += 1.15
    lathe([(r_ * 0.8, 0.0), (r_ * 0.8, 0.10), (r_ * 1.7, 0.06), (r_ * 1.75, 0.065), (0.02, 0.20), (0.0001, 0.205)], galv, "Cowl", 24, loc=(x, y, top))
flue(10.35, 0.085, 2.15, LOW + 1.25)
flue(10.80, 0.060, 2.55, LOW + 0.85)
downpipe(W, 6.1, G, LOW - 0.35, face=1)
box(W + 0.13, 6.1, LOW - 0.62, 0.22, 0.30, 0.24, iron, 0.02, "Hopper head", 2)
downpipe(W, TALL + 0.25, G, 11.7, 0.055, face=1)
box(W + 0.02, 12.05, 2.35, 0.05, 0.34, 0.24, galv, 0.006, "Vent")
soup([strut((W + 0.05, 11.90, 2.38 + k * 0.032), (W + 0.05, 12.20, 2.38 + k * 0.032), 0.03, 0.004, (1, 0, 0.8)) for k in range(6)], galv, "Vent slats", 20)
box(W + 0.10, 7.15, 1.05, 0.20, 0.42, 0.58, galv, 0.012, "Meter box", 3)
box(W + 0.205, 7.15, 1.08, 0.008, 0.38, 0.52, galv, 0.004, "Meter door")
tube([(W + 0.08, 7.15, 1.05), (W + 0.08, 7.15, 0.20)], 0.02, iron, "Gas pipe", res=2)
panel(W + 0.012, 5.62, 1.72, 0.48, 0.33, alley_van.pic_(ART / "alley_dumping.png", "Dumping sign"), "+x", "Dumping sign")
box(W + 0.006, 5.62, 1.715, 0.008, 0.49, 0.34, galv, 0.002, "Sign tin", 1)
# air conditioning, hung where it drips on people
def cooler(x, y, z, seed):
    """An outdoor unit: folded tin, a fan behind wire, fins at the end. Faces +x."""
    e = put(None, "Cooler", (x, y, z), (0, 0, math.pi / 2 + 0.01))
    ps_ = [box(0, 0, 0.02, 0.80, 0.30, 0.56, galv, 0.022, "Cooler case", 3), box(0, 0, 0.575, 0.82, 0.32, 0.022, galv, 0.008, "Cooler lid")]
    c = (-0.115, -0.151, 0.30)
    ps_.append(lathe([(0.0001, 0.0), (0.232, 0.0), (0.236, 0.004), (0.250, 0.008), (0.252, 0.0)], galv, "Fan mouth", 40, loc=c, rot=(math.pi / 2, 0, 0)))
    ps_.append(lathe([(0.0001, 0.0015), (0.228, 0.0015)], black, "Fan dark", 40, loc=c, rot=(math.pi / 2, 0, 0)))
    bl = []
    for k in range(3):
        a = 2.094 * k + seed
        v = []
        for i in range(7):
            r_ = 0.05 + 0.165 * i / 6
            for s_, h_ in ((-0.42, 0.003), (0.50, 0.011)):
                b = a + s_ * (1 - 0.25 * i / 6) + 0.25 * i / 6
                v.append((c[0] + r_ * math.cos(b), c[1] - h_, c[2] + r_ * math.sin(b)))
        bl.append((v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(6)]))
    ps_.append(soup(bl, seat_iron, "Fan"))
    ps_.append(lathe([(0.0001, 0.02), (0.035, 0.018), (0.052, 0.006), (0.052, 0)], seat_iron, "Fan hub", 18, loc=c, rot=(math.pi / 2, 0, 0)))
    gr = [rod([(c[0] + r_ * math.cos(a), c[1] - 0.020 - 0.010 * (1 - r_ / 0.24), c[2] + r_ * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 29)], 0.0016, 3) for r_ in np.linspace(0.045, 0.24, 9)]
    gr += [rod([(c[0] + 0.03 * math.cos(a), c[1] - 0.031, c[2] + 0.03 * math.sin(a)), (c[0] + 0.245 * math.cos(a), c[1] - 0.020, c[2] + 0.245 * math.sin(a)), (c[0] + 0.247 * math.cos(a), c[1] - 0.004, c[2] + 0.247 * math.sin(a))], 0.0022, 4) for a in np.linspace(0.2, 6.48, 8, endpoint=False)]
    ps_.append(soup(gr, iron, "Fan guard", 60))
    ps_.append(soup([strut((0.175, -0.153, 0.09 + k * 0.030), (0.375, -0.153, 0.09 + k * 0.030), 0.012, 0.005) for k in range(15)], galv, "Cooler louvres", 20))
    ps_ += [box(q, 0.0, 0.0, 0.05, 0.30, 0.022, rubber, 0.004, "Cooler foot") for q in (-0.3, 0.3)]
    for o in ps_:
        o.parent = e


for y, z in ((12.0, 2.85), (14.95, 2.82), (22.9, 3.6)):
    cooler(W + 0.31, y, z + 0.005, y)
    soup([strut((W, y + q, z - 0.02), (W + 0.60, y + q, z - 0.02), 0.035, 0.035) for q in (-0.28, 0.28)] + [strut((W + 0.01, y + q, z - 0.42), (W + 0.55, y + q, z - 0.03), 0.03, 0.03) for q in (-0.28, 0.28)], rust, "Unit bracket", 20)
    tube([(W + 0.12, y + 0.42, z + 0.1), (W + 0.05, y + 0.47, z - 0.1), (W + 0.04, y + 0.47, z - 1.3), (W + 0.05, y + 0.47, z - 1.36)], 0.011, plastic, "Condensate pipe", res=1)

# ---------------------------------------------------------------- east: the Marlow's flank
WM, WC = (3.40, 4.50, 1.10, 2.50), (7.25, 8.15, 2.05, 2.60)                   # manager's office, cash office
EX = (11.20, 12.60, 0.16, 2.98)                                               # the side exit
BD = (8.42, 9.38, 7.58, 9.72)                                                 # the balcony door
R0 = 3.2
plain("x", E1, -1, 0.9, 6.5, G - 0.05, R0, plaster, 3.1, [WM], shift=(1.25, 0), name="Flank render")
plain("x", E1, -1, 6.5, 11.10, G - 0.05, R0, plaster, 3.1, [WC], shift=(0.2, 0.9), name="Flank render")
plain("x", E1, -1, 11.10, STEP, G - 0.05, R0, plaster, 3.1, [EX], shift=(0.6, 0.3), name="Flank render")
plain("x", E1, -1, 0.9, 1.6, R0, 8.4, brick, 1.6, name="Flank brick")
plain("x", E1, -1, 1.6, 6.5, 8.0, 8.4, brick, 1.6, name="Flank brick")
plain("x", E1, -1, 6.4, 6.5, R0, 8.0, brick, 1.6, name="Flank brick")
o = panel(E1, 4.0, R0, 4.8, 4.8, ghost, "-x", "Ghost sign")
plain("x", E1, -1, 6.5, STEP, R0, 14.2, brick, 1.6, [BD, (10.4, 11.5, 10.6, 12.4)], name="Flank brick")
plain("y", 0.9, -1, E1, -5.6, 0.0, 8.4, brick, 1.6, name="Flank corner")
plain("y", 6.5, -1, E1, -2.0, 8.0, 14.2, brick, 1.6, name="Block front")
plain("y", STEP, -1, E2, E1, G - 0.05, R0, plaster, 3.1, name="Step render")
plain("y", STEP, -1, E2, E1, R0, 14.2, brick, 1.6, name="Step brick")
FD = [(21.05, 21.95, 3.92, 5.95), (21.05, 21.95, 7.72, 9.75)]                   # gallery doors onto the fire escape
plain("x", E2, -1, STEP, 23.5, G - 0.05, R0, plaster, 3.1, shift=(2.1, 0.4), name="House render")
plain("x", E2, -1, 23.5, 44, G - 0.05, R0, plaster, 3.1, shift=(0.3, 1.3), name="House render")
plain("x", E2, -1, STEP, 44, R0, 14.2, brick, 1.6, FD, name="House brick")
box(E1 + 0.4, 3.7, 8.4, 1.0, 5.7, 0.14, stone, 0.02, "Flank coping")
for a, b, x in ((6.45, STEP + 0.05, E1), (STEP - 0.05, 44, E2)):
    box(x + 0.3, (a + b) / 2, 14.2, 0.78, b - a, 0.16, stone, 0.02, "Flank coping")
    box(x - 0.03, (a + b) / 2, 13.55, 0.10, b - a, 0.14, brick, 0.01, "Corbel")
    box(x - 0.055, (a + b) / 2, 13.69, 0.15, b - a, 0.16, brick, 0.01, "Corbel")
box(E1 + 2.0, 6.62, 14.2, 5.0, 0.5, 0.16, stone, 0.02, "Flank coping")
for z, x0, y0, y1 in ((R0 - 0.02, E1, 0.9, 11.1), (R0 - 0.02, E1, 11.1, STEP), (R0 - 0.02, E2, STEP, 44)):   # drip moulding where render meets brick
    if (y0, y1) == (0.9, 11.1):
        box(x0 - 0.02, 3.70, z, 0.12, 5.6, 0.10, stone, 0.018, "Drip course")
        box(x0 - 0.02, 8.80, z, 0.12, 4.6, 0.10, stone, 0.018, "Drip course")
    else:
        box(x0 - 0.02, (y0 + y1) / 2, z, 0.12, y1 - y0, 0.10, stone, 0.018, "Drip course")
box(-8.86, STEP - 0.02, R0 - 0.02, 0.78, 0.12, 0.10, stone, 0.018, "Drip course")
for k, y in enumerate((16.4, 19.9, 23.9, 27.9, 31.9)):                         # brick piers up the auditorium, no two quite square
    box(E2 - 0.045 + 0.5, y, R0 + 0.08, 1.12, 0.62, 10.35, brick, 0.012, "Pier")
    box(E2 - 0.065 + 0.5, y, G, 1.16, 0.70, R0 - 0.10, plaster, 0.02, "Pier foot")
for y in (17.9, 25.9, 29.9):                                                  # windows bricked up when the talkies came
    box(E2 + 0.04, y, 6.5, 0.02, 1.0, 2.1, black, 0, "Blind window")
    plain("x", E2 - 0.004, -1, y - 0.5, y + 0.5, 6.5, 8.6, brick2, 1.7, shift=(y, 0.2), name="Bricked window")
    box(E2 - 0.05, y, 6.40, 0.22, 1.24, 0.10, stone, 0.012, "Blind sill")
    box(E2 - 0.03, y, 8.6, 0.12, 1.36, 0.22, stone, 0.012, "Blind lintel")
reveal(E1, -1, (10.4, 11.5, 10.6, 12.4), 0.2, brick)
plain("x", E1 + 0.12, -1, 10.4, 11.5, 10.6, 12.4, black, 1, name="Louvre dark")
soup([strut((E1 + 0.06, 10.42, 10.66 + k * 0.115), (E1 + 0.06, 11.48, 10.66 + k * 0.115), 0.14, 0.014, (0.7, 0, 1)) for k in range(15)], timber, "Louvre", 20)
box(E1 - 0.04, 10.95, 10.5, 0.2, 1.3, 0.1, stone, 0.012, "Louvre sill")
downpipe(E1, 1.15, G, 8.1, 0.055)
downpipe(E1, 6.72, G, 13.6, 0.055)
downpipe(E2, 24.6, G, 13.4, 0.055)
box(E1 - 0.13, 6.72, 13.2, 0.24, 0.34, 0.30, iron, 0.02, "Hopper head", 2)
downpipe(E1, 1.40, 4.0, 8.1, 0.03, m=rust, shoe=False)


def grille_window(h, seed, bars):
    """The offices' windows from outside: deep reveal, blind half down, nothing to see."""
    y0, y1, z0, z1 = h
    y, w_, hh = (y0 + y1) / 2, y1 - y0, z1 - z0
    reveal(E1, -1, h, 0.16, plaster)
    x = E1 + 0.12
    for q in (-1, 1):
        box(x, y + q * (w_ / 2 - 0.03), z0, 0.06, 0.06, hh, timber, 0.005, "Window stile")
    for z in (z0, z1 - 0.06):
        box(x, y, z, 0.06, w_, 0.06, timber, 0.005, "Window rail")
    box(x, y, z0, 0.045, 0.035, hh, timber, 0.004, "Window bar")
    box(x + 0.01, y, z0 + 0.03, 0.005, w_ - 0.08, hh - 0.06, pane, 0, "Pane")
    plain("x", x + 0.055, -1, y0, y1, z0, z1, black, 1, name="Dark room")
    if hh > 1:
        soup([strut((x + 0.035, y0 + 0.05, z1 - 0.08 - k * 0.036), (x + 0.035, y1 - 0.05, z1 - 0.08 - k * 0.036 - (0.012 if k > 14 else 0)), 0.024, 0.0015, (0.6, 0, 1)) for k in range(22)], curtain, "Blind", 20)
    box(E1 - 0.02, y, z0 - 0.08, 0.20, w_ + 0.16, 0.08, stone, 0.012, "Sill", 2)
    if bars:
        n = max(6, round(w_ / 0.12))
        soup([rod([(E1 - 0.035, y0 + 0.03 + k * (w_ - 0.06) / n, z0 - 0.02), (E1 - 0.035, y0 + 0.03 + k * (w_ - 0.06) / n, z1 + 0.03)], 0.008, 8) for k in range(n + 1)] + [strut((E1 - 0.035, y0 - 0.06, z), (E1 - 0.035, y1 + 0.06, z), 0.010, 0.04) for z in (z0 + 0.06, z1 - 0.06)], iron, "Window bars", 40)


grille_window(WM, 1, True)
grille_window(WC, 2, True)

# ---------------------------------------------------------------- the frame nobody has changed since the last manager but two
PY, PZ = 5.52, 1.02
for q in (-1, 1):
    box(E1 - 0.045, PY + q * 0.375, PZ, 0.09, 0.055, 1.17, timber, 0.008, "Poster frame", 3)
    box(E1 - 0.045, PY, PZ + (0 if q < 0 else 1.115), 0.09, 0.80, 0.055, timber, 0.008, "Poster frame", 3)
box(E1 - 0.05, PY, PZ + 1.17, 0.13, 0.88, 0.035, timber, 0.008, "Poster hood")
panel(E1 - 0.014, PY, PZ + 0.03, 0.72, 1.10, mat("Old poster", image=ART / "alley_poster.png", rough=0.6, dirt=0.3, stain=0.3, stain_scale=5), "-x", "Old poster")
rs = random.Random(8)            # what is left of its glass: shards in the rebate, pointing at the hole
shard = []
for k in range(15):
    side, a = k % 4, rs.uniform(0.03, 0.85)
    d, w_ = rs.uniform(0.10, 0.42), rs.uniform(0.08, 0.22)
    c = {0: (PY - 0.35 + a * 0.7, PZ + 0.05, 0, 1), 1: (PY + 0.35, PZ + 0.05 + a * 1.05, -1, 0), 2: (PY - 0.35 + a * 0.7, PZ + 1.12, 0, -1), 3: (PY - 0.35, PZ + 0.05 + a * 1.05, 1, 0)}[side]
    t = rs.uniform(-0.12, 0.12)
    p = [(c[0] - c[3] * w_ / 2, c[1] - c[2] * w_ / 2), (c[0] + c[3] * w_ / 2, c[1] + c[2] * w_ / 2), (c[0] + c[2] * d * 0.8 + c[3] * t, c[1] + c[3] * d * 0.8 + c[2] * t)]
    p = [(min(max(a_, PY - 0.35), PY + 0.35), min(max(b_, PZ + 0.05), PZ + 1.12)) for a_, b_ in p]
    x = E1 - 0.045 - 0.002 * (k % 3)
    shard.append(([(x, a_, b_) for a_, b_ in p] + [(x - 0.004, a_, b_) for a_, b_ in p], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]))
soup(shard, pane, "Frame glass", 10)
use("poster", (E1 - 0.05, PY, PZ + 0.58), (0.2, 0.8, 1.2), "Old poster")

# ---------------------------------------------------------------- the side exit
DX, DZ = -8.53, 0.17
fr = []
for y in (11.24, 12.56):
    fr.append(box(DX, y, 0.16, 0.16, 0.08, 2.82, seat_iron, 0.006, "Exit frame"))
for z, h_ in ((2.29, 0.11), (2.90, 0.08)):
    fr.append(box(DX, 11.9, z, 0.16, 1.40, h_, seat_iron, 0.006, "Exit frame"))
fr.append(box(DX, 11.9, 2.40, 0.012, 1.24, 0.50, pane, 0, "Transom glass"))
fr.append(soup([rod([(DX, 11.28 + k * 0.0413, 2.40), (DX, 11.28 + k * 0.0413, 2.90)], 0.0008, 3) for k in range(31)] + [rod([(DX, 11.28, 2.42 + k * 0.0413), (DX, 12.52, 2.42 + k * 0.0413)], 0.0008, 3) for k in range(12)], galv, "Transom wire", 40))
box(-8.60, 11.9, G - 0.03, 0.36, 1.62, 0.095, stone, 0.014, "Exit step", 2)
fr.append(box(DX, 11.9, 0.150, 0.18, 1.40, 0.018, galv, 0.004, "Exit threshold"))
for y in (11.19, 12.61):
    fr.append(box(E1 - 0.015, y, 0.165, 0.05, 0.07, 2.84, stone, 0.01, "Exit margin"))
fr.append(box(E1 - 0.03, 11.9, 2.985, 0.12, 1.66, 0.17, stone, 0.014, "Exit lintel", 2))
node("exit.frame", fr)


def rubbed(c, r_, z0, z1, seed, wide=2.3, axis="z", face=math.pi):
    """Paint chewed off a bar where a chain lay on it: a ragged patch, not a ring."""
    r2, n, k = random.Random(seed), 26, 12
    pts = []
    edge = [[r2.gauss(0, 1) for _ in range(n)] for _ in range(2)]
    v = []
    for i in range(n):
        q = i / (n - 1)
        half = wide / 2 * (math.sin(math.pi * min(0.98, max(0.02, q))) ** 0.35) * (0.86 + 0.14 * math.sin(q * 9 + seed))
        lo, hi = -half + 0.13 * edge[0][i], half + 0.13 * edge[1][i]
        for j in range(k):
            a = face + lo + (hi - lo) * j / (k - 1)
            h = z0 + (z1 - z0) * q + 0.0012 * math.sin(j * 1.7 + seed)
            u, w_ = (r_ + 0.00035) * math.cos(a), (r_ + 0.00035) * math.sin(a)
            v.append((c[0] + u, c[1] + w_, c[2] + h) if axis == "z" else (c[0] + u, c[1] + h, c[2] + w_))
    f = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(n - 1) for j in range(k - 1)]
    return mesh(v, f if axis == "z" else [q[::-1] for q in f], steel, "Chain scar", smooth=180)


def exit_leaf(y0, s):
    """One steel leaf. y0: hinge line. s: +1 when the leaf runs north from its hinge. The chain ran through the pulls outside and round the push bars inside."""
    ps_, w_, h_ = [], 0.617, 2.105
    cy = y0 + s * w_ / 2
    ps_.append(box(DX, cy, DZ, 0.046, w_, h_, oxide, 0.004, "Exit leaf"))
    ps_.append(box(DX - 0.026, cy, DZ + 0.10, 0.006, w_ - 0.05, 0.28, galv, 0.002, "Kick plate"))
    ps_.append(box(DX - 0.026, cy, DZ + 1.30, 0.005, w_ - 0.12, 0.68, oxide, 0.003, "Pressed panel"))
    ps_.append(box(DX - 0.026, cy, DZ + 0.46, 0.005, w_ - 0.12, 0.40, oxide, 0.003, "Pressed panel"))
    for z in (0.30, 1.06, 1.84):
        ps_.append(lathe([(0.0001, -0.062), (0.011, -0.060), (0.012, -0.055), (0.012, 0.055), (0.011, 0.060), (0.0001, 0.062)], seat_iron, "Butt hinge", 14, loc=(DX - 0.030, y0 + s * 0.004, DZ + z)))
        ps_.append(box(DX - 0.0245, y0 + s * 0.035, DZ + z - 0.055, 0.004, 0.055, 0.11, seat_iron, 0.001, "Hinge leaf", 1))
        ps_.append(soup([rivet((DX - 0.0265, y0 + s * (0.025 + 0.022 * (k % 2)), DZ + z - 0.035 + 0.035 * k), (-1, 0, 0), 0.0055) for k in range(3)], steel, "Hinge screws"))
    # the pull: a cast bow, chewed bright where the links bore on it
    py = y0 + s * (w_ - 0.085)
    zc = DZ + 0.98
    for z in (-0.13, 0.13):
        ps_.append(box(DX - 0.027, py, zc + z - 0.036, 0.009, 0.052, 0.072, iron, 0.003, "Pull plate"))
        ps_.append(soup([rivet((DX - 0.0315, py, zc + z + q), (-1, 0, 0), 0.005) for q in (-0.025, 0.025)], steel, "Pull screws"))
    ps_.append(tube([(DX - 0.028, py, zc - 0.13), (DX - 0.062, py, zc - 0.125), (DX - 0.078, py, zc - 0.095), (DX - 0.080, py, zc), (DX - 0.078, py, zc + 0.095), (DX - 0.062, py, zc + 0.125), (DX - 0.028, py, zc + 0.13)], 0.0105, iron, "Exit pull", res=3))
    rs_ = random.Random(31 + s)
    ps_.append(rubbed((DX - 0.0800, py, zc), 0.0106, -0.050, 0.016, 3 + s))
    ps_.append(rubbed((DX - 0.0792, py, zc), 0.0106, 0.040, 0.062, 7 + s, 1.6))
    cuts = []                    # bright arcs where the slack links swung against the paint
    for k in range(110):
        a, rr_ = rs_.gauss(-1.55, 0.36), rs_.gauss(0.112, 0.016)
        n = rs_.uniform(0.08, 0.55)
        w2 = rs_.uniform(0.0003, 0.0011)
        arc_ = [(a + n * q / 5, rr_ + 0.0015 * math.sin(q * 0.7 + k)) for q in range(6)]
        c0 = (py + s * 0.02, zc + 0.02 + rs_.gauss(0, 0.012))
        v = []
        for j, (b, rad) in enumerate(arc_):
            t = w2 * math.sin(math.pi * (j + 0.4) / 5.8)
            for e in (-t, t):
                yy = c0[0] + (rad + e) * math.cos(b)
                yy = min(yy, y0 + w_ - 0.004) if s > 0 else max(yy, y0 - w_ + 0.004)
                v.append((DX - 0.0236, yy, c0[1] + (rad + e) * math.sin(b)))
        cuts.append((v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(5)]))
    ps_.append(soup(cuts, steel, "Chain scratches"))
    # inside: a push bar right across, scarred the same way
    xi = DX + 0.023
    for q in (0.09, w_ - 0.09):
        ps_.append(box(xi + 0.022, y0 + s * q, DZ + 0.90, 0.046, 0.05, 0.13, seat_iron, 0.008, "Push bar case", 3))
    ps_.append(tube([(xi + 0.075, y0 + s * 0.05, DZ + 0.955), (xi + 0.075, y0 + s * (w_ - 0.05), DZ + 0.955)], 0.0125, seat_iron, "Push bar", res=3))
    for q in (0.09, w_ - 0.09):
        ps_.append(box(xi + 0.055, y0 + s * q, DZ + 0.940, 0.05, 0.022, 0.03, seat_iron, 0.005, "Push bar arm"))
    ps_.append(rubbed((xi + 0.075, y0 + s * (w_ - 0.15), DZ + 0.955), 0.0125, -0.055, 0.050, 11 + s, 2.6, "y", 0.0))
    for z in (0.02, 2.03):
        ps_.append(box(xi + 0.010, y0 + s * (w_ - 0.05), DZ + z, 0.018, 0.026, 0.05, seat_iron, 0.004, "Bolt keep"))
    ps_.append(tube([(xi + 0.010, y0 + s * (w_ - 0.05), DZ + 0.06), (xi + 0.010, y0 + s * (w_ - 0.05), DZ + 2.05)], 0.005, seat_iron, "Bolt rod", res=2))
    return ps_


door("exit.l", exit_leaf(11.28, 1), (DX - 0.030, 11.28, DZ), 100, (0, 0.617), "door.side", "Side exit", None, "door.fire", 0.4, "exit.r")
door("exit.r", exit_leaf(12.52, -1), (DX - 0.030, 12.52, DZ), -100, (0, -0.617), "door.side", "Side exit", None, "door.fire", 0.4, "exit.l")
use("exit.scars", (DX - 0.06, 11.90, DZ + 0.98), (0.14, 0.34, 0.40), "Bright scars", 1.4, "incident")
ES = alley_van.pic_(ART / "alley_exit.png", "Exit sign")
panel(E1 - 0.012, 10.62, 1.62, 0.66, 0.22, ES, "-x", "Exit sign")
box(E1 - 0.006, 10.62, 1.615, 0.008, 0.67, 0.23, galv, 0.002, "Sign tin", 1)
# over it, a bulb in a cage on a swan neck, humming
LX, LY, LZ = -8.98, 11.9, 3.42
lathe([(0.0001, 0.018), (0.05, 0.016), (0.062, 0.008), (0.064, 0)], iron, "Lamp plate", 24, loc=(E1, LY, 3.62), rot=(0, -math.pi / 2, 0))
tube([(E1, LY, 3.62), (-8.72, LY, 3.70), (-8.88, LY, 3.73), (-8.965, LY, 3.68), (LX, LY, 3.60), (LX, LY, LZ + 0.12)], 0.013, iron, "Swan neck", res=3)
lathe([(0.026, 0.13), (0.036, 0.11), (0.040, 0.06), (0.10, 0.035), (0.165, -0.010), (0.170, -0.020), (0.166, -0.022), (0.10, 0.018), (0.036, 0.045)], greenp, "Lamp shade", 40, loc=(LX, LY, LZ))
lathe([(0.0001, -0.125), (0.022, -0.118), (0.036, -0.09), (0.038, -0.06), (0.026, -0.02), (0.018, 0.02), (0.018, 0.045)], caged, "Caged bulb", 24, 180, loc=(LX, LY, LZ))
cg = [rod([(LX + q * math.cos(a), LY + q * math.sin(a), LZ + z) for q, z in ((0.060, 0.03), (0.066, -0.03), (0.064, -0.09), (0.048, -0.135), (0.0, -0.158))], 0.0028, 5) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)]
for q, z in ((0.0665, -0.03), (0.061, -0.10)):
    cg.append(rod([(LX + q * math.cos(a), LY + q * math.sin(a), LZ + z) for a in np.linspace(0, 2 * math.pi, 25)], 0.0028, 5))
soup(cg, galv, "Lamp cage", 60)
light("spot", (LX, LY, LZ - 0.175), 2550, 420, "lit", 0.03, aim=(LX - 0.12, LY, 0), angle=164, blend=0.9)
tube([(E1 - 0.012, 11.9, 3.70), (E1 - 0.012, 11.9, 4.6), (E1 - 0.012, 11.8, 4.7), (E1 - 0.012, 9.9, 4.72)], 0.010, galv, "Lamp conduit", res=1)
sound("lamp", (LX, LY, LZ), "loop_neon", 0.3)

# ---------------------------------------------------------------- the balcony: the deck you can see through
BX0, BX1, BY0, BY1, BZ, RZ = -10.3, -8.42, 7.6, 10.2, 7.58, 8.62
bal, riv = [], []
for y in np.arange(BY0 + 0.05, BY1 - 0.02, 0.0365):
    bal.append(strut((BX0 + 0.03, y, BZ - 0.02), (BX1, y, BZ - 0.02), 0.006, 0.038))
for x in np.arange(BX0 + 0.10, BX1, 0.15):
    bal.append(strut((x, BY0 + 0.03, BZ - 0.012), (x, BY1 - 0.03, BZ - 0.012), 0.008, 0.012))
for p, q in (((BX0, BY0, 0), (BX0, BY1, 0)), ((BX0, BY0, 0), (BX1, BY0, 0)), ((BX0, BY1, 0), (BX1, BY1, 0))):   # channel round the edge: web and two flanges
    a, b = Vector(p) + Vector((0, 0, BZ - 0.06)), Vector(q) + Vector((0, 0, BZ - 0.06))
    inw = Vector((0.025, 0, 0)) if p[0] == q[0] else Vector((0, 0.025 if p[1] == BY0 else -0.025, 0))
    bal.append(strut(a, b, 0.010, 0.13))
    for z in (0.060, -0.060):
        bal.append(strut(a + inw + Vector((0, 0, z)), b + inw + Vector((0, 0, z)), 0.05, 0.010))
    n = int((b - a).length / 0.16)
    for k in range(n + 1):
        riv.append(rivet(a.lerp(b, (k + 0.3) / (n + 0.6)) - inw * 0.21, -inw, 0.012))
for y in (8.25, 8.9, 9.55):
    bal.append(strut((BX0 + 0.02, y, BZ - 0.075), (BX1, y, BZ - 0.075), 0.045, 0.07))
for y in (7.78, 10.02):          # raking brackets with a plate gusset at each end
    for s in (-0.02, 0.02):
        bal.append(strut((E1 - 0.01, y + s, 6.50), (BX0 + 0.18, y + s, BZ - 0.13), 0.010, 0.075))
    bal.append(strut((E1 - 0.012, y, 6.30), (E1 - 0.012, y, BZ - 0.05), 0.11, 0.022, (1, 0, 0)))
    bal.append(strut((E1, y, BZ - 0.115), (BX0 + 0.05, y, BZ - 0.115), 0.06, 0.06))
    for c in ((E1 - 0.09, 6.62), (BX0 + 0.27, BZ - 0.20)):
        pts = [(c[0] + 0.12 * a, y - 0.028, c[1] + 0.12 * b) for a, b in ((-0.7, 0.2), (0.7, -0.75), (0.75, 0.85), (-0.2, 0.95))]
        bal.append((pts + [(a, y + 0.028, b) for a, _, b in pts], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]))
        riv += [rivet((c[0] + a, y - 0.028, c[1] + b), (0, -1, 0), 0.013) for a, b in ((-0.02, 0.03), (0.04, -0.02), (0.045, 0.06), (0.0, 0.07))]
    riv += [rivet((E1 - 0.024, y + q, z), (-1, 0, 0), 0.017) for q in (-0.03, 0.03) for z in (6.38, 6.56, 6.85, 7.10, 7.35)]
bow = lambda y: 0.085 * math.exp(-((y - 8.7) / 0.21) ** 2)                    # outward, where somebody went against it
rail = [(BX1, BY0, RZ), (BX0, BY0, RZ)] + [(BX0 - bow(y), y, RZ - 0.02 * math.exp(-((y - 8.7) / 0.18) ** 2)) for y in np.linspace(7.75, 10.05, 40)] + [(BX0, BY1, RZ), (BX1, BY1, RZ)]
bal.append(rod(rail, 0.021, 8))
bal.append(rod([(a, b, RZ - 0.86) for a, b, c in ((BX1, BY0, 0), (BX0, BY0, 0), (BX0, BY1, 0), (BX1, BY1, 0))], 0.010, 6))
for k in range(1, 24):           # upright bars; one of them is not
    y = BY0 + k * 0.1083
    b = 0.0
    if abs(y - 8.7) < 0.055:
        pts = [(BX0 - 0.0, y, BZ - 0.01), (BX0 - 0.035, y + 0.008, BZ + 0.25), (BX0 - 0.150, y + 0.030, BZ + 0.55), (BX0 - 0.165, y + 0.030, BZ + 0.72), (BX0 - 0.10, y + 0.010, RZ - 0.09), (BX0 - bow(y), y, RZ - 0.01)]
        bal.append(rod(pts, 0.0085, 8))
        continue
    bal.append(rod([(BX0, y, BZ - 0.01), (BX0 - bow(y) * 0.35, y, (BZ + RZ) / 2), (BX0 - bow(y), y, RZ - 0.008)], 0.0085, 6))
for k in range(1, 17):
    x = BX0 + k * 0.1105
    if x < BX1 - 0.03:
        bal += [rod([(x, y, BZ - 0.01), (x, y, RZ)], 0.0085, 6) for y in (BY0, BY1)]
for x, y in ((BX0, BY0), (BX0, BY1), (BX1 - 0.02, BY0), (BX1 - 0.02, BY1)):
    bal.append(strut((x, y, BZ - 0.05), (x, y, RZ), 0.034, 0.034))
B = [soup(bal, iron, "Balcony iron", 40), soup(riv, iron, "Rivets", 40)]
for y in (BY0, BY1):
    B.append(lathe([(0.018, 0), (0.022, 0.008), (0.014, 0.018), (0.030, 0.035), (0.036, 0.055), (0.030, 0.075), (0.0001, 0.090)], iron, "Rail ball", 18, loc=(BX0, y, RZ + 0.01)))
B.append(tube([(BX0 - 0.024 * math.cos(a), 9.35 + 0.006 * a, RZ + 0.025 * math.sin(a)) for a in np.linspace(0, 12.4, 26)] + [(BX0 - 0.03, 9.43, 8.3), (BX0 - 0.034, 9.42, 7.7), (BX0 - 0.03, 9.43, 7.2), (BX0 - 0.036, 9.425, 6.93)], 0.0085, card, "Rope end", res=2))
B.append(soup([rod([(BX0 - 0.036, 9.425, 6.94), (BX0 - 0.036 + 0.02 * math.cos(a), 9.425 + 0.02 * math.sin(a), 6.86)], 0.002, 3) for a in np.arange(0, 6.2, 0.9)], card, "Rope fray"))
# the door, not quite shut: it sticks
reveal(E1, -1, BD, 0.24, brick)
plain("x", E1 + 0.30, -1, BD[0] - 0.1, BD[1] + 0.1, BD[2], BD[3], leak, 1, name="Booth glow")
for q in (BD[0] + 0.03, BD[1] - 0.03):
    B.append(box(E1 + 0.17, q, BD[2], 0.10, 0.06, 2.14, timber, 0.006, "Balcony jamb"))
B.append(box(E1 + 0.17, 8.9, BD[3] - 0.07, 0.10, 0.96, 0.07, timber, 0.006, "Balcony head"))
dl = []
for z, h_ in ((0.0, 0.22), (0.80, 0.14), (1.90, 0.11)):
    dl.append(box(0.41, 0, z, 0.60, 0.045, h_, timber, 0.005, "Rail"))
for x in (0.055, 0.765):
    dl.append(box(x, 0, 0, 0.11, 0.045, 2.01, timber, 0.005, "Stile"))
dl.append(box(0.41, 0, 0.2, 0.62, 0.018, 0.62, timber, 0.003, "Door panel"))
frost = leak
dl.append(box(0.41, 0, 0.93, 0.62, 0.008, 0.98, frost, 0, "Frosted pane"))
for x in (0.31, 0.51):
    dl.append(box(x, 0, 0.93, 0.022, 0.03, 0.98, timber, 0.003, "Glazing bar"))
dl.append(lathe([(0.0001, 0.055), (0.024, 0.050), (0.028, 0.035), (0.012, 0.015), (0.022, 0.0)], seat_iron, "Knob", 20, loc=(0.755, -0.022, 0.88), rot=(math.pi / 2, 0, 0)))
M = Matrix.Translation((E1 + 0.14, BD[1] - 0.06, BD[2] + 0.015)) @ Matrix.Rotation(math.radians(-90 - 11), 4, "Z")
for o in dl:
    o.matrix_basis = M @ o.matrix_basis
B += dl
B.append(box(E1 - 0.05, 8.9, BD[2] - 0.03, 0.30, 1.1, 0.06, stone, 0.012, "Balcony sill"))
B.append(box(E1 - 0.02, 8.9, BD[3], 0.10, 1.3, 0.20, stone, 0.012, "Balcony lintel"))
node("balcony", B)
hb = [strut((E1 + 0.1, 8.9, 10.05 + z), (-10.6, 8.9, 10.05 + z), w_, t_) for z, w_, t_ in ((0, 0.10, 0.012), (0.08, 0.010, 0.16), (0.16, 0.10, 0.012))]
hb += [strut((E1 - 0.01, 8.9, 10.9), (-9.9, 8.9, 10.22), 0.05, 0.05), strut((E1 - 0.012, 8.9, 9.95), (E1 - 0.012, 8.9, 11.0), 0.16, 0.024, (1, 0, 0))]
hb += [rod([(-10.42, 8.9 + 0.04 * math.cos(a), 9.98 + 0.05 * math.sin(a)) for a in np.linspace(0, 6.2, 12)], 0.008, 6)]
soup(hb, rust, "Hoist beam", 30)
lathe([(0.0001, -0.018), (0.075, -0.018), (0.08, -0.010), (0.062, 0.0), (0.08, 0.010), (0.075, 0.018), (0.0001, 0.018)], rust, "Hoist wheel", 28, loc=(-10.42, 8.9, 9.86), rot=(math.pi / 2, 0, 0))
use("balcony", (-9.4, 8.9, 7.9), (2.0, 2.7, 1.4), "The balcony", 9.0)
light("area", (E1 - 0.10, 8.80, 8.70), 2500, 150, "lit", 0.55, aim=(-10.4, 8.4, 7.9), size_y=1.6)
light("spot", (E1 - 0.16, 8.72, 9.45), 2450, 2600, "lit", 0.05, aim=(-10.1, 8.7, 4.6), angle=80, blend=0.7)

# ---------------------------------------------------------------- the awning
AX, AY0, AY1, ZW, ZO, MID = -11.0, 6.5, 11.0, 3.95, 3.40, 8.75
def beam_z(y):                   # the outer pipe: true from the last two poles, folded down past the tear
    return ZO if y >= 9.5 else ZO - 0.80 * ((9.5 - y) / 3.0) ** 1.25 - 0.07 * math.exp(-((y - 8.72) / 0.12) ** 2)
def beam_x(y):
    return AX if y >= 9.5 else AX + 0.10 * ((9.5 - y) / 3.0) ** 2
def roof_z(f, y):                # f: 0 at the wall, 1 at the outer pipe
    return ZW + (beam_z(y) - ZW) * f
def roof_x(f, y):
    return E1 - 0.05 + (beam_x(y) - (E1 - 0.05)) * f


pipe_r = 0.021
tube([(E1 - 0.05, AY0 - 0.06, ZW), (E1 - 0.05, AY1 + 0.06, ZW)], pipe_r, galv, "Awning ledger", res=3)
for y in np.arange(AY0 + 0.3, AY1, 0.95):
    box(E1 - 0.03, y, ZW - 0.045, 0.06, 0.07, 0.09, rust, 0.006, "Ledger clamp")
tube([(beam_x(y), y, beam_z(y)) for y in np.linspace(AY0, AY1 + 0.06, 60)], pipe_r, galv, "Awning beam", res=3)
for y in (AY0, 8.0, 9.5, AY1):
    pts = [(roof_x(f, y), y + (0.16 * math.sin(f * math.pi) if y == 8.0 else 0), roof_z(f, y) - (0.10 * math.sin(f * math.pi) if y == 8.0 else 0)) for f in np.linspace(0, 1, 14)]
    tube(pts, 0.017, galv, "Awning rafter", res=3)
    lathe([(0.027, -0.03), (0.030, -0.02), (0.030, 0.02), (0.027, 0.03)], galv, "Awning tee", 16, loc=(beam_x(y), y, beam_z(y)), rot=(math.pi / 2, 0, 0))
for y in (9.5, AY1):
    tube([(AX, y, G + 0.01), (AX, y, ZO)], 0.024, galv, "Awning pole", res=4)
    lathe([(0.075, 0), (0.075, 0.008), (0.034, 0.014), (0.032, 0.07), (0.025, 0.075)], rust, "Pole foot", 24, loc=(AX, y, G))
    soup([rivet((AX + 0.055 * math.cos(a), y + 0.055 * math.sin(a), G + 0.008), (0, 0, 1), 0.009, 6) for a in (0.8, 2.37, 3.94, 5.5)], rust, "Foot bolts")
# where the third pole stood: its foot torn half out of the stones
lathe([(0.075, 0), (0.075, 0.008), (0.034, 0.014), (0.032, 0.055), (0.036, 0.062), (0.030, 0.064), (0.029, 0.01)], rust, "Pole foot", 24, loc=(AX + 0.02, AY0, G + 0.012), rot=(0.10, -0.16, 0))
soup([rivet((AX + 0.055, AY0 + 0.06, G + 0.02), (0.3, 0, 1), 0.009, 6), rod([(AX - 0.09, AY0 - 0.11, G + 0.012), (AX - 0.03, AY0 - 0.16, G + 0.012)], 0.006, 6)], rust, "Foot bolts")

rc = random.Random(5)
N = 58
jag = [rc.gauss(0, 1) for _ in range(N)]
jag2 = [rc.random() for _ in range(N)]
def gape(f):                     # half the width of the hole, along the fall of the canvas
    return 0.0 if f < 0.10 else 0.70 * min(1, (f - 0.10) / 0.30) ** 0.7 * (1.0 if f < 0.8 else 1.0 + 0.3 * (f - 0.8))
def sheet_at(side):
    rows_on, rows_down = 17, 20
    G_, T_ = np.zeros((N, rows_on + rows_down, 3)), np.zeros((N, rows_on + rows_down, 2))
    for i in range(N):
        f = i / (N - 1) * 1.0
        g_ = gape(f) * (1 + 0.05 * math.sin(f * 17 + side))
        edge = MID - g_ if side < 0 else MID + g_
        start = AY0 - 0.02 if side < 0 else AY1 + 0.02
        size = abs(edge - start)
        body = max(0.0, (f - 0.10) / 0.90)
        drop = (0.16 + 1.10 * math.sin(min(1, body * 1.15) * math.pi * 0.80) ** 1.2 * (0.72 + 0.28 * math.sin(f * 9 + side)) + 0.11 * jag2[i] + 0.20 * (jag2[i] > 0.86)) * (1 if f > 0.10 else 0) * (1.18 if side < 0 else 0.85)
        for j in range(rows_on):
            t = j / (rows_on - 1)
            y = start + (edge - start) * t
            sag = 0.085 * math.sin(math.pi * f) * abs(math.sin(math.pi * (y - 6.5) / 1.5)) + 0.05 * t ** 3 * math.sin(math.pi * min(1, f * 1.2))
            crease = 0.008 * math.sin(f * 40 + 3 * math.sin(y * 2.2)) * math.sin(math.pi * f) ** 0.5
            G_[i, j] = (roof_x(f, y), y, roof_z(f, y) + pipe_r + 0.004 - sag + crease)
            T_[i, j] = ((y - 6.0) / 2, f * 1.25)
        p, a, ds = G_[i, rows_on - 1].copy(), 0.15, drop / rows_down
        s_ = 0
        for j in range(rows_down):
            a = min(1.62, a + (ds / 0.16) * (1.75 - a) * 0.9)
            curl = 0.55 * max(0, (j / rows_down) - 0.55) * math.sin(f * 11 + side * 2)
            p = p + ds * np.array([0.10 * math.sin(f * 14 + j * 0.10), -side * math.cos(a + curl), -math.sin(a + curl * 0.4)])
            s_ += ds
            q = j / rows_down
            G_[i, rows_on + j] = p + np.array([0, side * -0.045 * math.sin(f * 24 + 1.6 * math.sin(q * 3)) * q, 0])
            T_[i, rows_on + j] = ((edge - side * s_ - 6.0) / 2, f * 1.25)
    cloth(G_, T_, "Awning", side < 0)
    return G_


south, north = sheet_at(-1), sheet_at(1)
fray = []                        # threads off the torn edge
for sh in (south, north):
    for i in range(10, N, 2):
        for _ in range(2):
            a = Vector(sh[i, -1]).lerp(Vector(sh[min(N - 1, i + 1), -1]), rc.random())
            l = rc.uniform(0.02, 0.10)
            fray.append(rod([a, a + Vector((rc.uniform(-0.012, 0.012), rc.uniform(-0.012, 0.012), -l * 0.6)), a + Vector((rc.uniform(-0.02, 0.02), rc.uniform(-0.02, 0.02), -l))], 0.0007, 3))
soup(fray, card, "Fray")
def valance(y0, y1, n, z_ragged=0.0):
    """Scalloped edge below the outer pipe."""
    k = 9
    G_, T_ = np.zeros((k, n, 3)), np.zeros((k, n, 2))
    for j in range(n):
        y = y0 + (y1 - y0) * j / (n - 1)
        deep = 0.17 + 0.055 * abs(math.sin(math.pi * (y - 6.5) / 0.25)) - z_ragged * rc.random() * 0.12
        for i in range(k):
            q = i / (k - 1)
            G_[i, j] = (beam_x(y) - 0.024 - 0.014 * q * math.sin(y * 13 + 0.6) - 0.012 * q, y, beam_z(y) + 0.02 - deep * q)
            T_[i, j] = ((y - 6.0) / 2, 1.25 + deep * q / 2)
    cloth(G_, T_, "Valance", True)
valance(9.42, AY1 + 0.02, 90)
valance(AY0 - 0.02, 8.02, 84, 1.0)
use("awning", (-10.2, 8.75, 2.7), (1.9, 2.3, 1.6), "Torn awning", 2.6)

# rain coming off it: ropes of water at the low points, beads between, a sheet down the torn flap
rw = random.Random(77)
st = []
def stream(x, y, z, r_, foot=G, wob=0.012):
    n = max(6, int((z - foot) / 0.11))
    ph = rw.uniform(0, 6)
    long = rw.random() < 0.45
    top = z
    while top > foot + 0.02:
        bot = foot if long else max(foot, top - rw.uniform(0.12, 0.55))
        m_ = max(3, int((top - bot) / 0.16))
        pts, tp = [], []
        for k in range(m_ + 1):
            q = k / m_
            zz = top + (bot - top) * q
            pts.append((x + wob * math.sin(zz * 5 + ph) * (z - zz) * 0.25, y + wob * math.cos(zz * 4.1 + ph) * (z - zz) * 0.25, zz))
            tp.append((0.25 if k in (0, m_) and not long else 1.0) * (0.75 + 0.45 * math.sin(k * 2.1 + ph) ** 2) * (1 - 0.35 * (z - zz) / 3.4))
        st.append(rod(pts, r_ * 0.62, 4, tp))
        top = bot - rw.uniform(0.03, 0.22)
        if long:
            break
for y in np.arange(9.45, 11.0, 0.125):
    stream(AX - 0.045, y + rw.uniform(-0.02, 0.02), ZO - 0.19, rw.uniform(0.0012, 0.0034))
for y in np.arange(6.5, 8.0, 0.13):
    stream(beam_x(y) - 0.045, y, beam_z(y) - 0.19, rw.uniform(0.0012, 0.0036))
for y in np.arange(6.55, 6.95, 0.05):          # the low corner takes most of it
    stream(beam_x(y) - 0.05 + rw.uniform(-0.01, 0.02), y, beam_z(y) - 0.18, rw.uniform(0.0014, 0.0032))
for sh, side in ((south, -1), (north, 1)):
    for i in range(12, N, 3):
        if rw.random() < 0.8:
            a = sh[i, -1]
            stream(a[0], a[1], a[2], rw.uniform(0.0010, 0.0030))
for y in np.arange(BY0 + 0.1, BY1, 0.34):      # drips through the balcony
    stream(BX0 + rw.uniform(0, 1.4), y, BZ - 0.13, rw.uniform(0.0008, 0.0016), foot=rw.uniform(4.2, 6.2))
for i0, i1 in ((30, 37), (41, 45)):            # where it comes off in a sheet: many fine ropes side by side
    for i in range(i0, i1):
        for q in np.linspace(0, 1, 5, endpoint=False):
            a = Vector(south[i, -1]).lerp(Vector(south[i + 1, -1]), q)
            stream(a.x, a.y, a.z, rw.uniform(0.0007, 0.0022), wob=0.006)
soup(st, water, "Water ropes", 180)
sound("awning", (-10.3, 8.6, 2.4), "loop_canvas", 0.8)
sound("drip", (-12.3, 13.9, 0.8), "loop_drip", 0.6)

# ---------------------------------------------------------------- Mick's van, nose to the awning
S = dict(rubber=rubber, black=black, rust=rust, plastic=plastic, ice=ice, paper=cup_w)
VAN = alley_van.build((-11.93, 3.50, G), 0.03, S, cloth, random.Random(3))
at = lambda x, y, z: tuple(VAN @ Vector((x, y, z)))
use("van", at(0, 0, 1.0), (1.75, 4.1, 1.9), "Cake van", 1.9, "van")
use("van.horn", at(-0.38, 1.33, 1.15), (0.46, 0.46, 0.34), "Steering wheel", 1.9, "van")
use("van.box", at(0.40, 0.66, 0.95), (0.3, 0.3, 0.2), "Bakery box", 1.5)
use("van.camera", at(-0.06, 1.72, 1.52), (0.18, 0.18, 0.16), "Dashboard camera", 1.9, "van")
# the pole: one end on the stones by its foot, the other through the passenger's window
p0, p1 = Vector((-10.42, 6.95, G + 0.024)), VAN @ Vector((0.735, 1.02, 1.30))
d = (p1 - p0).normalized()
p2 = p1 + d * 0.62
tube([tuple(p0), tuple(p0.lerp(p1, 0.55) + Vector((0, 0, -0.012))), tuple(p1), tuple(p2)], 0.024, galv, "Fallen pole", res=4)
lathe([(0.029, -0.045), (0.033, -0.035), (0.033, 0.03), (0.028, 0.04), (0.0245, 0.04)], galv, "Pole collar", 18, loc=tuple(p0.lerp(p1, 0.02)), rot=d.to_track_quat("Z", "Y").to_euler())
nr = 30                          # the strip of awning still laced to it
G_, T_ = np.zeros((nr, 16, 3)), np.zeros((nr, 16, 2))
side = d.cross(Vector((0, 0, 1))).normalized()
for i in range(nr):
    q = i / (nr - 1)
    c = p0.lerp(p1, 0.04 + 0.56 * q)
    long = 0.30 + 0.34 * math.sin(q * 3.0) + 0.05 * rc.random()
    for j in range(16):
        s_ = j / 15 * long
        wrap = min(s_ / 0.027, 2.5)
        x = c + side * 0.027 * math.sin(wrap) + Vector((0, 0, 0.027 * math.cos(wrap)))
        rest = max(0, s_ - 0.027 * 2.5)
        fall = min(rest, max(0, x.z - G - 0.014))
        x = x + Vector((0, 0, -fall)) + side * ((rest - fall) * 0.94 + 0.030 * math.sin(q * 17 + j * 0.35) * min(1, rest * 5)) + d * 0.02 * math.sin(j * 0.5)
        x.z = max(x.z, G + 0.012 + 0.010 * (0.5 + 0.5 * math.sin(q * 23 + j * 0.8)) * (rest > fall))
        G_[i, j] = x
        T_[i, j] = (0.13 + s_ / 2, 0.2 + q * 0.9)
cloth(G_, T_, "Pole canvas")
# its window, all over the stones
cb = []
def crumb(x, y, z, s):
    a, t = rw.uniform(0, 6), rw.uniform(-0.5, 0.5)
    c, k = math.cos(a), math.sin(a)
    v = [(x + (u * c - w_ * k) * s, y + (u * k + w_ * c) * s, z + (h_ + u * t * 0.4 * h_) * s * 0.75) for h_ in (0, 1) for u, w_ in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
    return v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
c0 = VAN @ Vector((0.98, 1.0, 0))
for k in range(620):
    a, r_ = rw.uniform(0, 6.28), abs(rw.gauss(0, 0.34))
    x, y = c0.x + r_ * math.cos(a) * 0.75, c0.y + r_ * math.sin(a) * 1.25
    if x < -11.20 and rw.random() < 0.6:
        continue
    cb.append(crumb(x, y, G + 0.003, rw.uniform(0.004, 0.0095)))
soup(cb, ice, "Window on the ground", 10)

# ---------------------------------------------------------------- what they left: tape, two numbers, a folded sheet, card gone to porridge, a cup
def ribbon(pts, w_=0.075, twist=0.0, seed=0, up=None):
    """Tape through points, on edge, turning over where it wants to."""
    P_ = [Vector(p) for p in pts]
    L = [0]
    for a, b in zip(P_, P_[1:]):
        L.append(L[-1] + (b - a).length)
    n = max(8, int(L[-1] / 0.035))
    G_, T_ = np.zeros((n, 3, 3)), np.zeros((n, 3, 2))
    for i in range(n):
        s_ = L[-1] * i / (n - 1)
        k = min(len(L) - 2, max(0, int(np.searchsorted(L, s_, side="right")) - 1))
        t = (s_ - L[k]) / max(1e-6, L[k + 1] - L[k])
        a, b = P_[max(0, k - 1)], P_[min(len(P_) - 1, k + 2)]
        c = P_[k].lerp(P_[k + 1], t) + (P_[k] - a.lerp(P_[k + 1], 0.5)) * 0.25 * math.sin(math.pi * t) * (1 - t) + (P_[k + 1] - P_[k].lerp(b, 0.5)) * 0.25 * math.sin(math.pi * t) * t
        fw = (P_[k + 1] - P_[k]).normalized()
        a_ = twist * math.sin(s_ * 1.7 + seed) + (up(s_ / L[-1]) if up else 0)
        sd = fw.cross(Vector((0, 0, 1))).normalized() if abs(fw.z) < 0.95 else Vector((1, 0, 0))
        u_ = sd.cross(fw)
        wv = u_ * math.cos(a_) + sd * math.sin(a_)
        for j in range(3):
            G_[i, j] = c + wv * (j / 2 - 0.5) * w_ + sd * 0.004 * math.sin(s_ * 21) * (j - 1)
            T_[i, j] = (s_ + seed * 0.3, j / 2)
    cloth(G_, T_, "Tape", m=tape_m, thick=0.0012)


def sagged(a, b, drop, n=14):
    return [Vector(a).lerp(Vector(b), k / (n - 1)) + Vector((0, 0, -4 * drop * (k / (n - 1)) * (1 - k / (n - 1)))) for k in range(n)]


tz = G + 1.02
hook = (E1 - 0.05, 10.92, tz + 0.05)
ribbon(sagged((AX + 0.026, 9.5, tz), (AX + 0.026, 11.0, tz + 0.03), 0.035), twist=0.25, seed=1)
ribbon(sagged((AX, 11.026, tz + 0.03), hook, 0.13), twist=0.55, seed=2)
for y, z in ((9.5, tz), (AY1, tz + 0.03)):
    ribbon([(AX + 0.027 * math.cos(a), y + 0.027 * math.sin(a), z + 0.012 * math.sin(a * 0.7)) for a in np.linspace(0, 9.4, 30)], seed=4)
ribbon([(AX + 0.03, 9.46, tz), (AX + 0.07, 9.36, tz - 0.32), (AX + 0.05, 9.27, tz - 0.72), (AX + 0.10, 9.15, G + 0.10), (AX + 0.22, 8.98, G + 0.020), (AX + 0.45, 8.62, G + 0.016), (AX + 0.52, 8.22, G + 0.016), (AX + 0.36, 7.86, G + 0.018), (AX + 0.50, 7.55, G + 0.016)], twist=0.15, seed=5, up=lambda t: 1.45 * min(1, max(0, (t - 0.25) * 4)))
tube([(E1, 10.92, tz + 0.06), (E1 - 0.05, 10.92, tz + 0.055), (E1 - 0.06, 10.92, tz + 0.09)], 0.004, rust, "Hook", res=2)
use("tape", (-9.8, 11.0, tz - 0.05), (2.4, 0.2, 0.4), "Police tape", 1.5)
for k, (x, y, a) in enumerate(((-9.62, 7.98, -0.5), (-10.02, 9.92, 0.75))):
    m_ = alley_van.pic_(ART / f"alley_marker{k + 1}.png", f"Marker {k + 1}")
    e = put(None, f"Marker {k + 1}", (x, y, G + 0.006), (0, 0, a))
    ps_ = [panel(0, -0.048, 0, 0.115, 0.158, m_, "-y", "Marker face", tilt=-0.30), panel(0, 0.048, 0, 0.115, 0.158, m_, "+y", "Marker face", tilt=-0.30)]
    for o in ps_:
        s_ = o.modifiers.new("Solid", "SOLIDIFY")
        s_.thickness = 0.003
        o.parent = e
    ps_.append(box(0, 0, 0.1475, 0.115, 0.007, 0.005, ps_[0].data.materials[0], 0.001, "Marker fold", 1))
    ps_[-1].parent = e
    use(f"marker.{k + 1}", (x, y, G + 0.08), 0.2, f"Marker {k + 1}", 1.5)
# the sheet, folded by people who have folded many
fx, fy, fr_ = -9.02, 7.02, 0.22
v, f, lay = [], [], 7
for q in range(lay):
    w_, dd = 0.62 - 0.012 * (q % 3), 0.44 - 0.010 * ((q + 1) % 3)
    n, m_ = 17, 12
    base = len(v)
    for i in range(m_):
        for j in range(n):
            a, b = j / (n - 1) * 2 - 1, i / (m_ - 1) * 2 - 1
            edge = max(abs(a), abs(b)) ** 10
            z = 0.010 + q * 0.0125 + 0.005 * math.sin(a * 5 + q * 1.3) * math.cos(b * 4 + q) - 0.0065 * edge + 0.006 * math.sin(a * 11 + b * 7) * (q == lay - 1)
            v.append((a * w_ / 2 + 0.004 * math.sin(b * 9 + q * 2), b * dd / 2 + 0.004 * math.sin(a * 8 + q), max(0.003, z)))
    f += [(base + i * n + j, base + i * n + j + 1, base + (i + 1) * n + j + 1, base + (i + 1) * n + j) for i in range(m_ - 1) for j in range(n - 1)]
o = mesh(v, f, sheet, "Folded sheet", smooth=180, loc=(fx, fy, G + 0.007), rot=(0, 0, fr_))
sd = o.modifiers.new("Solid", "SOLIDIFY")
sd.thickness = 0.009
use("sheet", (fx, fy, G + 0.09), (0.66, 0.5, 0.2), "Folded sheet", 1.5)
# flattened boxes, three deep, going soft
def flat_box(x, y, z, a, L_, W_, seed, m=card):
    r2 = random.Random(seed)
    n, k = 29, 19
    G_, T_ = np.zeros((k, n, 3)), np.zeros((k, n, 2))
    ph = [r2.uniform(0, 6) for _ in range(4)]
    c, s_ = math.cos(a), math.sin(a)
    for i in range(k):
        for j in range(n):
            u_, w_ = (j / (n - 1) - 0.5) * L_, (i / (k - 1) - 0.5) * W_
            nib = 0.006 * math.sin(i * 0.9 + ph[0]) * (j in (0, n - 1))
            fold = 0.013 * sum(math.exp(-((u_ - q * L_) / 0.012) ** 2) for q in (-0.25, 0.0, 0.25)) + 0.010 * sum(math.exp(-((w_ - q * W_) / 0.010) ** 2) for q in (-0.28, 0.28))
            lift = 0.004 + 0.006 * (0.5 + 0.5 * math.sin(u_ * 7 + ph[2]) * math.sin(w_ * 8 + ph[3])) + 0.055 * max(0, abs(u_) / L_ + abs(w_) / W_ - 0.80) ** 1.5 * (1 if u_ * w_ > 0 else 0.1)
            G_[i, j] = (x + (u_ + nib) * c - w_ * s_, y + (u_ + nib) * s_ + w_ * c, z + lift + fold)
            T_[i, j] = (u_ / 1.05 + seed * 0.31, w_ / 1.05 + 0.3 + seed * 0.27)
    cloth(G_, T_, "Cardboard", m=m, thick=0.004)
flat_box(-9.75, 8.85, G + 0.006, 0.35, 1.55, 0.95, 1)
flat_box(-9.35, 9.25, G + 0.018, -0.22, 1.20, 0.80, 2)
flat_box(-12.35, 11.35, G + 0.006, 1.35, 1.3, 0.7, 3)
# the cup from the lobby, on its side, still with a mouthful of rain in it
def cup(loc, rot, nm):
    a = lathe([(0.0001, 0.006), (0.026, 0.006), (0.027, 0.0), (0.0275, 0.002), (0.0375, 0.092), (0.0405, 0.094), (0.0415, 0.097), (0.040, 0.100), (0.0368, 0.098), (0.0265, 0.008), (0.0001, 0.008)], cup_m, nm, 36, 50, loc=loc, rot=rot)
    b = lathe([(0.0312, 0.030), (0.0345, 0.060), (0.0347, 0.060), (0.0314, 0.030)], cup_w, nm + " band", 36, 50, loc=loc, rot=rot)
    return [a, b]
node("cup", cup((-9.18, 9.98, G + 0.0315), (math.radians(82), 0, 1.1), "Lost cup"), (-9.18, 9.98, G + 0.0315))
use("cup", (-9.14, 9.98, G + 0.05), 0.16, "Paper cup", 1.5, None, "cup", True)

# ---------------------------------------------------------------- the rest of the alley
def dumpster(x, y, turn):
    e = put(None, "Dumpster", (x, y, G), (0, 0, turn))
    w_, d_, h_ = 1.85, 1.02, 1.16
    sec = [(-d_ / 2, 0.20), (-d_ / 2, h_), (d_ / 2, h_ - 0.20), (d_ / 2 + 0.05, 0.62), (d_ / 2 - 0.12, 0.20)]    # seen from the end
    v = [(sx * w_ / 2, a, b) for sx in (-1, 1) for a, b in sec]
    k = len(sec)
    f = [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k) if i != 1]
    ps_ = [mesh(v, [q[::-1] for q in f], greenp, "Bin body", smooth=20)]
    s_ = ps_[0].modifiers.new("Solid", "SOLIDIFY")
    s_.thickness, s_.offset = 0.012, 1
    ribs_ = []
    for q in np.linspace(-w_ / 2 + 0.03, w_ / 2 - 0.03, 6):
        ribs_ += [strut((q, d_ / 2 + 0.065, 0.62), (q, d_ / 2 + 0.012, h_ - 0.22), 0.05, 0.03), strut((q, d_ / 2 + 0.06, 0.62), (q, d_ / 2 - 0.10, 0.22), 0.05, 0.03)]
    for sx in (-1, 1):
        ribs_ += [strut((sx * (w_ / 2 + 0.02), -d_ / 2, h_ - 0.02), (sx * (w_ / 2 + 0.02), d_ / 2, h_ - 0.22), 0.05, 0.05), strut((sx * (w_ / 2 + 0.05), -0.36, 0.72), (sx * (w_ / 2 + 0.05), 0.36, 0.72), 0.075, 0.12)]
        ribs_ += [strut((sx * (w_ / 2 + 0.014), q, 0.22), (sx * (w_ / 2 + 0.014), q, h_ - 0.15), 0.05, 0.022) for q in (-0.44, 0.02, 0.44)]
    ribs_ += [strut((-w_ / 2, d_ / 2 + 0.015, h_ - 0.21), (w_ / 2, d_ / 2 + 0.015, h_ - 0.21), 0.05, 0.05), strut((-w_ / 2, d_ / 2 + 0.075, 0.62), (w_ / 2, d_ / 2 + 0.075, 0.62), 0.03, 0.06)]
    ps_.append(soup(ribs_, greenp, "Bin ribs", 20))
    for sx, open_ in ((-1, 0.0), (1, 0.62)):       # two lids, one propped by what is under it
        n, m_ = 16, 12
        G_, T_ = np.zeros((m_, n, 3)), np.zeros((m_, n, 2))
        sl = math.atan2(-0.20, d_)
        for i in range(m_):
            for j in range(n):
                a, b = j / (n - 1) - 0.5, i / (m_ - 1)
                bump = 0.022 * (abs(math.sin(a * math.pi * 3)) > 0.5) * (0.06 < b < 0.92)
                ang = sl + open_ - 0.10 * b * open_
                G_[i, j] = (sx * w_ / 4 + a * (w_ / 2 - 0.02), -d_ / 2 + 0.01 + b * (d_ + 0.07) * math.cos(ang) - bump * math.sin(ang), h_ + 0.025 + b * (d_ + 0.07) * math.sin(ang) + bump * math.cos(ang) - 0.02 * math.sin(math.pi * (a + 0.5)) * b)
        ps_.append(cloth(G_, T_, "Bin lid", m=plastic, thick=0.012))
    for sx in (-1, 1):
        for sy in (-0.36, 0.30):
            ps_.append(lathe([(0.0001, -0.024), (0.07, -0.024), (0.085, -0.018), (0.088, 0), (0.085, 0.018), (0.07, 0.024), (0.0001, 0.024)], rubber, "Castor", 24, loc=(sx * 0.74, sy, 0.090), rot=(0, math.pi / 2, 0.3 * sx)))
            ps_.append(box(sx * 0.74, sy, 0.09, 0.075, 0.05, 0.12, rust, 0.004, "Castor fork"))
    for o in ps_:
        o.parent = e
dumpster(-12.42, 14.35, -math.pi / 2)
for x, y, z, a, s_ in ((-12.40, 14.72, 0.90, 0.4, 1.0), (-12.45, 15.80, G, 1.1, 1.05)):
    place("trashbag", (x, y, z), a, s_, wet=0.7)


def ashcan(x, y, turn, lid=(0, 0, 0), seed=0):
    """A galvanised dustbin, fluted, kicked."""
    e = put(None, "Dustbin", (x, y, G), (0, 0, turn))
    n = 60
    prof = [(0.205, 0.0, 0), (0.212, 0.02, 0), (0.214, 0.075, 0), (0.222, 0.10, 1), (0.250, 0.58, 1), (0.256, 0.61, 0), (0.262, 0.655, 0), (0.270, 0.66, 0), (0.272, 0.672, 0), (0.262, 0.675, 0), (0.250, 0.60, 0), (0.205, 0.03, 0), (0.0001, 0.03, 0)]
    v = []
    for r_, z, fl in prof:
        for j in range(n):
            a = 2 * math.pi * j / n
            q = r_ + (0.007 if j % 2 else -0.004) * fl - 0.028 * math.exp(-((a - 2.2 - seed) / 0.30) ** 2 - ((z - 0.42) / 0.13) ** 2)
            v.append((q * math.cos(a), q * math.sin(a), z))
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    ps_ = [mesh(v, f, galv, "Dustbin", smooth=35)]
    for a in (0, math.pi):
        ps_.append(tube([((0.252 + d) * math.cos(a + q), (0.252 + d) * math.sin(a + q), 0.50 + h_) for d, q, h_ in ((0, -0.22, 0.02), (0.035, -0.20, 0.02), (0.045, -0.14, -0.035), (0.045, 0.14, -0.035), (0.035, 0.20, 0.02), (0, 0.22, 0.02))], 0.006, galv, "Dustbin handle", res=2))
    top = put(None, "Dustbin lid", (lid[0], lid[1], 0.676 + lid[2] * 0.25), (lid[2], 0.0, 0.3), parent=e)
    q = [lathe([(0.276, -0.03), (0.281, -0.028), (0.281, 0.0), (0.262, 0.008), (0.200, 0.022), (0.190, 0.034), (0.10, 0.052), (0.0001, 0.058)], galv, "Dustbin lid", 48), tube([(-0.07, 0, 0.052), (-0.065, 0, 0.085), (0.065, 0, 0.085), (0.07, 0, 0.052)], 0.007, galv, "Lid handle", res=2)]
    for o in q:
        o.parent = top
    for o in ps_:
        o.parent = e
ashcan(-12.60, 6.66, 0.4, (0.05, 0.03, 0.10))
ashcan(-9.60, 25.4, 2.2, (0, 0, 0), 1.5)


def crate(x, y, z, a, w_=0.46, d_=0.34, h_=0.30, seed=0, tip=(0, 0)):
    """A slatted fruit crate, nailed quickly."""
    r2 = random.Random(seed)
    e = put(None, "Crate", (x, y, z), (tip[0], tip[1], a))
    ps_ = []
    for sx in (-1, 1):
        ps_.append(strut((sx * (w_ / 2 - 0.012), -d_ / 2, h_ / 2), (sx * (w_ / 2 - 0.012), d_ / 2, h_ / 2), 0.016, h_))
    for k in range(3):
        for sy in (-1, 1):
            zz = 0.045 + k * (h_ - 0.09) / 2
            if seed % 3 == 1 and k == 2 and sy > 0:
                continue
            ps_.append(strut((-w_ / 2, sy * (d_ / 2 + 0.004), zz + r2.uniform(-0.004, 0.004)), (w_ / 2, sy * (d_ / 2 + 0.004), zz + r2.uniform(-0.004, 0.004)), 0.008, 0.075))
    for k in range(4):
        q = -d_ / 2 + 0.045 + k * (d_ - 0.09) / 3
        ps_.append(strut((-w_ / 2, q, 0.006), (w_ / 2, q, 0.006), 0.07, 0.008))
    o = soup(ps_, crate_w, "Crate", 10)
    o.parent = e
crate(-12.52, 7.42 + 0.0, G, 0.12, seed=1)
crate(-12.50, 7.40, G + 0.305, -0.2, seed=2)
crate(-9.72, 26.4, G, 0.3, seed=3)
crate(-9.69, 26.95, G, 1.3, seed=4)
crate(-9.72, 26.65, G + 0.305, 0.7, seed=5)
crate(-10.17, 27.2, G + 0.17, 0.5, seed=7, tip=(1.45, 0))
crate(-12.55, 17.02, G, 1.5, seed=8)

# seats from the stalls, unbolted this afternoon, stacked for a skip that never came
def seat_parts():
    ps_ = {}
    side_ = []
    prof = [(0.05, 0.02), (0.03, 0.10), (0.045, 0.30), (0.02, 0.46), (0.06, 0.60), (0.14, 0.86), (0.21, 0.86), (0.13, 0.62), (0.16, 0.56), (0.36, 0.585), (0.42, 0.57), (0.36, 0.50), (0.20, 0.44), (0.165, 0.30), (0.19, 0.10), (0.30, 0.03), (0.30, 0.0), (0.0, 0.0)]
    # a cast standard: foot, waist, arm; the back leans on its spine
    pts = [(0.42 - a, b) for a, b in prof]
    n = len(pts)
    v = [(sx * 0.014, a, b) for sx in (-1, 1) for a, b in pts]
    return v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)]
def cushion(w_, h_, t_, m, name, chan=3):
    """A stuffed panel, buttoned flat along its channels. Lies in x (width), z (height), faces -y."""
    n, k = 25, 11
    v = []
    for face in (0, 1):
        for i in range(k):
            for j in range(n):
                a, b = j / (n - 1) * 2 - 1, i / (k - 1) * 2 - 1
                rnd = 1 - (0.10 if b > 0 else 0.03) * abs(a) ** 8 * (abs(b) ** 2)
                fat = ((1 - abs(a) ** 9) * (1 - abs(b) ** 7)) ** 0.45
                puff = t_ * fat * (0.88 + 0.12 * abs(math.sin((a + 1) / 2 * math.pi * chan)) ** 0.5) if face == 0 else 0.0
                v.append((a * w_ / 2 * rnd, -puff if face == 0 else 0.012, (b + 1) / 2 * h_))
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(k - 1) for j in range(n - 1)]
    s_ = k * n
    f += [(s_ + i * n + j + 1, s_ + i * n + j, s_ + (i + 1) * n + j, s_ + (i + 1) * n + j + 1) for i in range(k - 1) for j in range(n - 1)]
    rim = [j for j in range(n)] + [i * n + n - 1 for i in range(1, k)] + [(k - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(k - 2, 0, -1)]
    f += [(rim[(i + 1) % len(rim)], rim[i], s_ + rim[i], s_ + rim[(i + 1) % len(rim)]) for i in range(len(rim))]
    return mesh(v, f, m, name, smooth=60).data
SW = 0.53
std = mesh(*seat_parts(), seat_iron, "Standard", smooth=30)
bv = std.modifiers.new("Bevel", "BEVEL")
bv.width, bv.segments, bv.limit_method, bv.angle_limit = 0.004, 1, "ANGLE", 0.7
C.view_layer.update()
std_d = bpy.data.meshes.new_from_object(std.evaluated_get(C.evaluated_depsgraph_get()))
std_d.shade_smooth(), std_d.set_sharp_from_angle(angle=0.6)
back_d, bot_d = cushion(SW - 0.045, 0.62, 0.065, velvet, "Seat back"), cushion(SW - 0.05, 0.43, 0.085, velvet, "Seat pad", 2)
shell_d = mesh([(sx * (SW - 0.045) / 2, y, z) for y in (0.014, 0.022) for sx, z in ((-1, 0), (1, 0), (1, 0.62), (-1, 0.62))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], arm_wood, "Seat shell").data
arm_d = box(0, 0, 0, 0.052, 0.27, 0.022, arm_wood, 0.008, "Seat arm", 3)
C.view_layer.update()
arm_m = bpy.data.meshes.new_from_object(arm_d.evaluated_get(C.evaluated_depsgraph_get()))
num = [std, arm_d] + [x for x in C.scene.objects if x.name.split(".")[0] in ("Seat back", "Seat pad", "Seat shell")]
for x in num:
    bpy.data.objects.remove(x)
def seats(loc, rot, n, seed):
    r2 = random.Random(seed)
    e = put(None, "Seat row", loc, rot)
    w_ = n * SW
    for i in range(n + 1):
        put(std_d, "Standard", (-w_ / 2 + i * SW, 0, 0), parent=e)
        put(arm_m, "Seat arm", (-w_ / 2 + i * SW, -0.03 + 0.05, 0.585), (0.03, 0, 0), parent=e)
    for i in range(n):
        x = -w_ / 2 + (i + 0.5) * SW
        put(back_d, "Seat back", (x, 0.235 + 0.0, 0.36), (-0.24, 0, 0), parent=e)
        put(shell_d, "Seat shell", (x, 0.235, 0.36), (-0.24, 0, 0), parent=e)
        up_ = r2.choice((0.18, 0.22, 1.35))      # sprung up, or gone in the spring
        put(bot_d, "Seat pad", (x, 0.12 if up_ < 1 else 0.17, 0.41), (up_, 0, 0) if up_ < 1 else (math.pi / 2 - 0.06, math.pi, math.pi), parent=e)
seats((-9.86, 14.35, G), (0, 0, -math.pi / 2), 3, 1)
seats((-9.92, 14.42, G + 1.62), (math.pi, 0, -math.pi / 2 + math.pi + 0.05), 3, 2)
seats((-10.02, 16.95 - 0.45, G), (0, 0, -math.pi / 2 + 0.10), 2, 3)
seats((-10.28, 17.83, G + 0.30), (math.pi / 2 + 0.02, 0, 0.5), 2, 4)
use("seats", (-9.6, 14.4, 0.9), (0.9, 1.8, 1.6), "Seats for the skip", 1.8)
def hand_truck(x, y, turn, lean):
    e = put(None, "Hand truck", (x, y, G + 0.115), (lean, 0, turn))
    ps_ = [tube([(-0.17, -0.02, -0.06), (-0.17, 0, 0.95), (-0.17, 0.05, 1.12), (-0.16, 0.14, 1.22), (-0.13, 0.17, 1.24), (0.13, 0.17, 1.24), (0.16, 0.14, 1.22), (0.17, 0.05, 1.12), (0.17, 0, 0.95), (0.17, -0.02, -0.06)], 0.0145, oxide, "Truck frame", res=3)]
    ps_.append(soup([strut((-0.17, 0, z), (0.17, 0, z), 0.034, 0.008, (0, 1, 0)) for z in (0.12, 0.40, 0.68, 0.95)] + [strut((q, -0.004, 0.0), (q, -0.004, 0.95), 0.030, 0.006, (0, 1, 0)) for q in (-0.06, 0.06)], oxide, "Truck slats", 20))
    ps_.append(soup([strut((q, 0.01, 0.35), (q, 0.13, 0.03), 0.025, 0.010) for q in (-0.15, 0.15)] + [strut((q, 0.0, 0.0), (q, 0.14, 0.0), 0.03, 0.02) for q in (-0.15, 0.15)], oxide, "Truck braces", 20))
    ps_.append(box(0, -0.13, -0.075, 0.38, 0.24, 0.009, iron, 0.003, "Toe plate"))
    ps_.append(tube([(-0.25, 0.13, 0), (0.25, 0.13, 0)], 0.009, steel, "Truck axle", res=2))
    for q in (-1, 1):
        ps_.append(lathe([(0.0001, 0.016), (0.022, 0.016), (0.024, 0.008), (0.070, 0.006), (0.076, 0.018), (0.098, 0.022), (0.112, 0.014), (0.115, 0.0), (0.112, -0.014), (0.098, -0.022), (0.076, -0.018), (0.070, -0.006), (0.024, -0.008), (0.022, -0.016), (0.0001, -0.016)], rubber, "Truck wheel", 32, loc=(q * 0.225, 0.13, 0), rot=(0, math.pi / 2, 0)))
        ps_.append(tube([(q * 0.13, 0.17, 1.24), (q * 0.06, 0.17, 1.24)], 0.018, rubber, "Truck grip", res=2))
    for o in ps_:
        o.parent = e
hand_truck(-9.72, 19.0, -math.pi / 2 + 0.2, 0.0)

# a mattress somebody carried this far
def mattress(x, y, lean, turn):
    w_, h_, t_ = 0.92, 1.86, 0.17
    n, k = 26, 44
    e = put(None, "Mattress", (x, y, G), (0, 0, turn))
    v = []
    slump = lambda b: 0.10 * math.sin(b * math.pi) + 0.05 * math.sin(b * 2 * math.pi)
    for face in (0, 1):
        for i in range(k):
            for j in range(n):
                a, b = j / (n - 1) * 2 - 1, i / (k - 1)
                e_ = ((1 - abs(a) ** 14) * (1 - abs(2 * b - 1) ** 26)) ** 0.5
                but = 0.016 * (0.5 - 0.5 * math.cos(a * math.pi * 3)) * (0.5 - 0.5 * math.cos(b * math.pi * 12)) + 0.012 * math.sin(a * 4 + b * 7)
                th = (t_ / 2 * (0.62 + 0.38 * e_) - 0.02 + but * e_) * (1 if face == 0 else -1)
                zz = b * h_ * math.cos(lean) * (0.985 + 0.012 * math.sin(a * 5))
                v.append((a * w_ / 2 * (1 + 0.02 * math.sin(b * 9)), -b * h_ * math.sin(lean) - slump(b) - th + 0.10, zz + 0.02 + (0.018 * math.cos(a * 3) * (1 - b) ** 8)))
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(k - 1) for j in range(n - 1)]
    s_ = n * k
    f += [(s_ + q[1], s_ + q[0], s_ + q[3], s_ + q[2]) for q in f]
    rim = [j for j in range(n)] + [i * n + n - 1 for i in range(1, k)] + [(k - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(k - 2, 0, -1)]
    f += [(rim[(i + 1) % len(rim)], rim[i], s_ + rim[i], s_ + rim[(i + 1) % len(rim)]) for i in range(len(rim))]
    o = mesh(v, f, ticking, "Mattress", smooth=180)
    o.parent = e
    for off in (0, s_):          # piping along both seams
        t = tube([v[off + q] for q in rim], 0.007, card, "Piping", closed=True, res=1)
        t.parent = e
mattress(-12.57, 18.15, -0.13, math.pi / 2)

# the auditorium's fire escape, its ladder up out of reach
fe, riv = [], []
FX0, FX1 = -10.32, E2 - 0.02
for L_, z in enumerate((3.90, 7.70)):
    y0, y1 = 20.3, 24.2
    for x in np.arange(FX0 + 0.05, FX1, 0.048):
        if L_ == 1 and x < -9.75:                # the stairwell in the upper landing
            fe.append(strut((x, 20.3, z), (x, 21.0, z), 0.007, 0.035))
            continue
        fe.append(strut((x, y0, z), (x, y1, z), 0.007, 0.035))
    for y in np.linspace(y0, y1, 7):
        fe.append(strut((FX0, y, z - 0.035), (FX1, y, z - 0.035), 0.05, 0.05))
    fe += [strut((FX0, y0, z - 0.02), (FX0, y1, z - 0.02), 0.012, 0.14), strut((FX0, y0, z - 0.02), (FX1, y0, z - 0.02), 0.012, 0.14), strut((FX0, y1, z - 0.02), (FX1, y1, z - 0.02), 0.012, 0.14)]
    for h_ in (0.50, 1.02):
        gap = (20.45, 21.05) if L_ == 0 else (99, 99)
        fe += [rod([(FX0, a, z + h_), (FX0, b, z + h_)], 0.017, 8) for a, b in ((y0, gap[0]), (gap[1], y1)) if gap[0] < 50] or [rod([(FX0, y0, z + h_), (FX0, y1, z + h_)], 0.017, 8)]
        fe += [rod([(FX0, y, z + h_), (FX1, y, z + h_)], 0.017, 8) for y in (y0, y1)]
    for y in (y0, 21.05 if L_ == 0 else 21.6, 22.6, y1):
        fe.append(rod([(FX0, y, z - 0.05), (FX0, y, z + 1.02)], 0.017, 8))
    for y in (y0 + 0.1, 22.25, y1 - 0.1):
        fe.append(strut((E2, y, z - 0.95), (FX0 + 0.1, y, z - 0.07), 0.05, 0.05))
        riv += [rivet((E2 - 0.03, y, z - 0.90), (-1, 0, 0), 0.02)]
a, b = (24.0, 3.92), (21.1, 7.70)                                               # the flight between them
for x in (-10.24, -9.72):
    fe.append(strut((x, a[0], a[1]), (x, b[0], b[1]), 0.012, 0.19))
    fe.append(rod([(x, a[0], a[1] + 0.9), (x, b[0], b[1] + 0.9)], 0.016, 8))
    fe += [rod([(x, a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q), (x, a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q + 0.9)], 0.011, 6) for q in (0.05, 0.35, 0.65, 0.95)]
for k in range(1, 18):
    q = k / 18
    y, z = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
    fe += [strut((-10.24, y + s_, z), (-9.72, y + s_, z), 0.022, 0.02) for s_ in (-0.09, -0.045, 0, 0.045, 0.09)]
lx = FX0 - 0.07                                                                # the drop ladder, slid up its guides and hooked
for y in (20.52, 20.98):
    fe.append(strut((lx, y, 3.15), (lx, y, 6.55), 0.04, 0.012, (0, 1, 0)))
    fe.append(strut((lx + 0.05, y, 3.55), (lx + 0.05, y, 4.95), 0.05, 0.05))
for z in np.arange(3.32, 6.5, 0.30):
    fe.append(rod([(lx, 20.52, z), (lx, 20.98, z)], 0.0105, 6))
fe.append(rod([(lx, 20.75, 6.55), (lx + 0.02, 20.75, 7.55), (lx + 0.3, 20.75, 7.60)], 0.006, 5))
soup(fe, rust, "Fire escape", 35)
soup(riv, rust, "Fire escape bolts", 40)
for y0, y1, z0, z1 in FD:
    reveal(E2, -1, (y0, y1, z0, z1), 0.18, brick)
    box(E2 + 0.14, (y0 + y1) / 2, z0, 0.045, y1 - y0, z1 - z0, oxide, 0.004, "Gallery door")
    box(E2 - 0.02, (y0 + y1) / 2, z1, 0.10, y1 - y0 + 0.3, 0.18, stone, 0.012, "Gallery lintel")
# one exit lamp on its battery over the gallery door, for the eye to walk to when everything else is off
box(E2 - 0.06, 21.5, 6.22, 0.09, 0.34, 0.15, plastic, 0.008, "Exit lamp", 3)
panel(E2 - 0.106, 21.5, 6.235, 0.30, 0.12, exit_red, "-x", "Exit lamp glass")
light("area", (E2 - 0.13, 21.5, 6.29), (1.0, 0.06, 0.03), 10, "night", 0.28, aim=(-11.8, 21.0, 3.0), size_y=0.12)

# cables slung across, and up, by men in a hurry
for a, b, drop in (((W, 10.05, 5.55), (E1, 9.98, 5.15), 0.26), ((W, 13.3, 5.7), (E2, 14.4, 6.6), 0.32), ((W, 1.9, 5.65), (E1, 6.9, 5.9), 0.36), ((W, 1.85, 5.72), (E1, 6.85, 6.05), 0.30), ((W, 27.0, 7.0), (E2, 26.0, 6.4), 0.3)):
    tube([tuple(p) for p in sagged(a, b, drop, 26)], 0.008, rubber, "Slung cable", res=1)
    for p, f_ in ((a, 1), (b, -1)):
        lathe([(0.0001, 0.05), (0.02, 0.048), (0.026, 0.03), (0.016, 0.02), (0.026, 0.01), (0.02, 0)], stone, "Insulator", 14, loc=p, rot=(0, f_ * math.pi / 2, 0))
for y, x, f_, z0, z1 in ((5.0, W, 1, 3.3, 5.7), (12.55, W, 1, 1.2, 5.75), (10.9, E1, -1, 3.35, 9.0), (18.5, E2, -1, 0.9, 7.5)):
    for k in range(3 if f_ > 0 else 2):
        o_ = k * 0.022
        tube([(x + f_ * 0.010, y + o_ + 0.012 * math.sin(z * 1.9 + k), z) for z in np.linspace(z0, z1, 14)], 0.0062, rubber if k % 2 else plastic, "Wall cable", res=1)
    for z in np.arange(z0 + 0.2, z1, 0.75):
        box(x + f_ * 0.010, y + 0.022, z, 0.022, 0.085, 0.014, galv, 0.002, "Cable clip", 1)
box(W + 0.055, 12.57, 0.98, 0.11, 0.22, 0.28, galv, 0.01, "Junction box", 3)

# the neighbour's back wall: a door nobody uses, tin duct, pallets, a drum, boards
box(W + 0.02, 21.6, G + 0.085, 0.07, 1.02, 2.08, oxide, 0.006, "Back door", 2)
for q in (-0.55, 0.55):
    box(W + 0.03, 21.6 + q, G, 0.12, 0.09, 2.24, stone, 0.01, "Back door jamb")
box(W + 0.03, 21.6, G + 2.17, 0.14, 1.36, 0.16, stone, 0.012, "Back door head")
box(W + 0.33, 21.6, G + 2.62, 0.66, 1.5, 0.07, stone, 0.014, "Back door hood")
box(W + 0.24, 21.6, G - 0.02, 0.46, 1.2, 0.10, stone, 0.014, "Back door step")
for z in (0.55, 1.35):
    box(W + 0.062, 21.6, z, 0.012, 0.96, 0.055, rust, 0.003, "Door strap", 1)
box(W + 0.075, 21.98, 1.08, 0.03, 0.05, 0.09, iron, 0.006, "Hasp")
tube([(W + 0.105, 21.96, 1.10), (W + 0.105, 21.96, 1.06), (W + 0.105, 22.0, 1.06), (W + 0.105, 22.0, 1.10)], 0.004, galv, "Hasp ring", closed=True, res=1)
y = 23.9
for n in (1.18, 1.18, 1.18, 1.18, 1.18, 1.18):  # duct in lengths, flanged and strapped
    box(W + 0.27, y + n / 2, 3.42, 0.36, n - 0.004, 0.42, galv, 0.006, "Duct", 1)
    box(W + 0.27, y, 3.395, 0.41, 0.035, 0.47, galv, 0.004, "Duct flange", 1)
    soup([strut((W, y + 0.5, 3.40), (W + 0.50, y + 0.5, 3.40), 0.035, 0.008), strut((W + 0.49, y + 0.5, 3.40), (W + 0.49, y + 0.5, 3.86), 0.035, 0.006, (1, 0, 0)), strut((W + 0.01, y + 0.5, 3.0), (W + 0.46, y + 0.5, 3.39), 0.025, 0.025)], rust, "Duct strap", 20)
    y += n
box(W + 0.27, y + 0.18, 3.42, 0.36, 0.36, 3.6, galv, 0.008, "Duct riser", 1)
for z in (4.4, 5.6, 6.8):
    box(W + 0.27, y + 0.18, z, 0.41, 0.41, 0.035, galv, 0.004, "Duct flange", 1)
downpipe(W, 27.2, G, 11.7, 0.05, face=1)
def pallet(x, y, z, rot):
    ps_ = [strut((q, -0.5, 0.055), (q, 0.5, 0.055), 0.09, 0.09) for q in (-0.55, 0, 0.55)]
    ps_ += [strut((-0.6, -0.45 + k * 0.15, 0.11), (0.6, -0.45 + k * 0.15, 0.11), 0.095 + 0.01 * math.sin(k * 3 + x), 0.018) for k in range(7) if (k + int(x * 10)) % 9 != 3]
    ps_ += [strut((-0.6, q, 0.0), (0.6, q, 0.0), 0.095, 0.018) for q in (-0.45, 0, 0.45)]
    o = soup(ps_, crate_w, "Pallet", 10)
    o.location, o.rotation_euler = (x, y, z), rot
pallet(-12.62, 24.35, G + 0.62, (math.pi / 2, 0.0, math.pi / 2 + 0.02))
pallet(-12.46, 24.55, G + 0.497, (math.pi / 2 - 0.16, 0.0, math.pi / 2 - 0.05))
for x, y, tip in ((-12.55, 26.05, 0.0), (-12.42, 26.75, 0.0)):
    lathe([(0.0001, 0.862), (0.27, 0.862), (0.278, 0.88), (0.288, 0.88), (0.290, 0.865), (0.284, 0.85), (0.284, 0.60), (0.292, 0.59), (0.292, 0.575), (0.284, 0.565), (0.284, 0.31), (0.292, 0.30), (0.292, 0.285), (0.284, 0.275), (0.284, 0.02), (0.290, 0.005), (0.284, 0.0)], oxide if y < 26.5 else greenp, "Drum", 36, loc=(x, y, G + 0.002))
soup([strut((W + 0.42 + k * 0.045, 28.6, G + 0.02), (W + 0.06 + k * 0.03, 28.6 + 0.05 * k, G + 2.05 + 0.12 * math.sin(k * 4)), 0.30 if k % 2 else 0.22, 0.020, (1, 0, 0.2)) for k in range(5)], crate_w, "Boards", 10)

# ---------------------------------------------------------------- the north end: a gate, a chain, and nothing you can make out
gx0, gx1, gz = W + 0.02, E2 - 0.02, 2.55
gp = [rod([(x, NORTH, G), (x, NORTH, gz + (0.10 if k in (0, 3) else 0))], 0.030 if k in (0, 3) else 0.021, 10) for k, x in enumerate((gx0 + 0.05, -11.10, -11.02, gx1 - 0.05))]
for x0, x1 in ((gx0 + 0.09, -11.10), (-11.02, gx1 - 0.09)):
    gp += [rod([(x0, NORTH, z), (x1, NORTH, z)], 0.019, 10) for z in (G + 0.10, gz)] + [rod([(x0, NORTH, G + 0.1), (x0, NORTH, gz)], 0.019, 10), rod([(x0, NORTH + 0.012, G + 0.12), (x1, NORTH + 0.012, gz - 0.02)], 0.010, 6)]
soup(gp, galv, "Gate frame", 50)
mesh_ = []
pitch = 0.074
for x0, x1 in ((gx0 + 0.10, -11.115), (-11.005, gx1 - 0.10)):
    n = int((x1 - x0) / pitch)
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        pts, z, s_ = [], G + 0.11, 1 if i % 2 else -1
        while z < gz:
            pts.append((x + s_ * pitch * 0.53, NORTH - 0.004 * s_, z))
            z += pitch * 0.55
            s_ = -s_
        mesh_.append(rod(pts, 0.0030, 3))
soup(mesh_, galv, "Chain link", 180)
ch = []                          # chain and padlock through the middle
for k in range(9):
    a = k / 9 * 2 * math.pi
    c = Vector((-11.06 + 0.075 * math.cos(a), NORTH - 0.02 - 0.045 * math.sin(a), 1.18 - 0.02 * abs(math.cos(a))))
    t = Vector((-math.sin(a), -0.6 * math.cos(a), 0)).normalized()
    n_ = Vector((0, 0, 1)) if k % 2 else t.cross(Vector((0, 0, 1)))
    ch.append(rod([c + t * 0.021 * math.cos(q) + n_ * 0.012 * math.sin(q) for q in np.linspace(0, 2 * math.pi, 11)], 0.0036, 5))
ch.append(rod([(-11.085, NORTH - 0.075, 1.08), (-11.085, NORTH - 0.075, 1.135), (-11.07, NORTH - 0.075, 1.155), (-11.05, NORTH - 0.075, 1.155), (-11.035, NORTH - 0.075, 1.135), (-11.035, NORTH - 0.075, 1.08)], 0.0045, 6))
soup(ch, galv, "Gate chain", 50)
box(-11.06, NORTH - 0.075, 1.035, 0.068, 0.026, 0.054, seat_iron, 0.007, "Padlock", 3)
for y in np.linspace(-0.05, 0.05, 1):
    tube([(gx0, NORTH, gz + 0.16), (gx1, NORTH, gz + 0.16)], 0.0025, galv, "Barbed wire", res=1)
soup([rod([(x - 0.018, NORTH - 0.014, gz + 0.146), (x + 0.018, NORTH + 0.014, gz + 0.174)], 0.0014, 3) for x in np.arange(gx0 + 0.08, gx1, 0.13)] + [rod([(x - 0.018, NORTH + 0.014, gz + 0.150), (x + 0.018, NORTH - 0.014, gz + 0.170)], 0.0014, 3) for x in np.arange(gx0 + 0.08, gx1, 0.13)], galv, "Barbs")
use("gate", (-11.06, NORTH - 0.06, 1.12), (0.3, 0.2, 0.34), "Chained gate", 1.7)
plain("y", 44.0, -1, W - 6, E2 + 8, 0, 5.4, brick2, 1.7, name="Yard end")     # the yard behind: a wall, a shed roof, one bulb a long way off
box(-12.1, 41.2, G, 1.9, 3.0, 2.3, slate, 0.02, "Shed")
panel(-9.9, 43.9, 3.0, 0.42, 0.7, faint, "-y", "Far window")
light("area", (-9.9, 40.5, 8.5), (0.40, 0.60, 1.0), 5200, "night", 3.0, aim=(-13.0, 24, 1.5), size_y=2.0)    # sky down the back yards
light("area", (-9.9, 43.7, 3.3), (0.5, 0.66, 1.0), 420, "night", 0.5, aim=(-11.2, 34, 0.2), size_y=0.7)

# ---------------------------------------------------------------- moss, leaves, what gathers at the foot of walls
rm = random.Random(21)
ms = []
def clump(x, y, z, r_, flat=0.45):
    v, f = ball((0, 0, 0), r_, 4, 6, flat)
    ms.append(([(x + p[0] * rm.uniform(0.75, 1.2), y + p[1] * rm.uniform(0.75, 1.2), z + max(-0.004, p[2])) for p in v], f))
def tuft(x, y, z, r_):
    """A low cushion: five or six mounds run together."""
    for _ in range(rm.randint(3, 6)):
        q = r_ * rm.uniform(0.5, 1.0)
        clump(x + rm.gauss(0, r_ * 0.35), y + rm.gauss(0, r_ * 1.1), z, q, 0.30)
for _ in range(85):
    side, y = rm.random() < 0.55, rm.uniform(0.5, 33)
    if math.sin(y * 1.3) + math.sin(y * 0.47 + 2) < 0.1 or (11.0 < y < 12.95 and not side):
        continue
    tuft(W + 0.185 if side else (E1 if y < STEP else E2) - 0.185, y, G + 0.004, rm.uniform(0.018, 0.045))
for _ in range(45):              # along the back of the kerb, where nobody treads
    side, y = rm.random() < 0.5, rm.uniform(1.0, 33)
    if 11.0 < y < 12.95:
        continue
    tuft(W + 0.012 if side else (E1 if y < STEP else E2) - 0.012, y, G + 0.084, rm.uniform(0.015, 0.032))
soup(ms, moss, "Moss", 180)
lf = []
for _ in range(330):
    y = rm.choice((rm.gauss(10.45, 0.35), rm.gauss(2.9, 0.4), rm.gauss(22, 0.4), rm.uniform(0, 33)))
    x = rm.gauss(CX, 0.14) if rm.random() < 0.5 else rm.uniform(W + 0.2, E2 - 0.25)
    a, s_ = rm.uniform(0, 6.28), rm.uniform(0.016, 0.040)
    c, k = math.cos(a), math.sin(a)
    out = [(1.25, 0), (0.55, 0.42), (-0.2, 0.55), (-0.85, 0.28), (-1.25, 0), (-0.85, -0.28), (-0.2, -0.55), (0.55, -0.42)]
    v = [(x + (u * c - w_ * k) * s_, y + (u * k + w_ * c) * s_, G + 0.0085 + 0.004 * rm.random() + 0.10 * s_ * abs(w_)) for u, w_ in out]
    lf.append((v + [(x, y, G + 0.0085)], [(i, (i + 1) % 8, 8) for i in range(8)]))
soup(lf, leaf_m, "Leaves")
bt = []
for _ in range(26):              # the ushers' smoking corner
    x, y, a = rm.gauss(-9.15, 0.25), rm.gauss(10.9, 0.45), rm.uniform(0, 6.28)
    if x > E1 - 0.2:
        continue
    bt.append(rod([(x, y, G + 0.0075), (x + 0.026 * math.cos(a), y + 0.026 * math.sin(a), G + 0.0075)], 0.0038, 6))
soup(bt, cup_w, "Cigarette ends", 40)

# ---------------------------------------------------------------- the street end. Objects called "Backdrop" stand in for the street zone and can be dropped when it is loaded.
box(W + 0.05, 0.55, 4.72, 0.05, 0.16, 0.34, iron, 0.01, "Street lamp plate")
tube([(W, 0.55, 4.80), (W + 0.35, 0.50, 5.00), (W + 0.80, 0.42, 5.10), (W + 1.10, 0.36, 5.08), (W + 1.22, 0.34, 4.99)], 0.026, iron, "Street lamp arm", res=3)
tube([(W, 0.55, 4.62), (W + 0.42, 0.49, 5.02)], 0.012, iron, "Street lamp stay", res=2)
LP = (W + 1.24, 0.335, 4.90)
lathe([(0.03, 0.12), (0.05, 0.10), (0.06, 0.05), (0.15, 0.02), (0.20, -0.03), (0.205, -0.045), (0.195, -0.045), (0.14, 0.0), (0.05, 0.02)], iron, "Street lamp hood", 40, loc=LP)
lathe([(0.145, -0.02), (0.140, -0.07), (0.105, -0.125), (0.05, -0.155), (0.0001, -0.162)], sodium, "Street lamp bowl", 32, 180, loc=LP)
SOD = (1.0, 0.43, 0.075)
light("spot", (LP[0], LP[1], LP[2] - 0.20), SOD, 1500, "night", 0.10, aim=(LP[0] + 0.35, LP[1] + 1.6, 0), angle=155, blend=0.9)
light("area", (-10.4, -6.5, 4.6), SOD, 620, "night", 2.2, aim=(-10.8, 9, 1.4), size_y=1.2)
light("area", (-7.6, -3.6, 4.4), (1.0, 0.10, 0.05), 160, "lit", 2.0, aim=(-10.6, 1.5, 0.4), size_y=0.6)    # the marquee, round the corner
pave = stone
def bd(o, n):
    o.name = "Backdrop " + n
    return o
bd(mesh([(-34, -4.9, 0.16), (14, -4.9, 0.16), (14, -3.0, 0.16), (-34, -3.0, 0.16)], [(0, 1, 2, 3)], pave, "x"), "pavement")
bd(mesh([(-34, -4.9, 0), (14, -4.9, 0), (14, -4.9, 0.16), (-34, -4.9, 0.16)], [(0, 1, 2, 3)], stone, "x"), "kerb")
bd(mesh([(-34, -3.0, 0.16), (W, -3.0, 0.16), (W, -0.4, 0.16), (-34, -0.4, 0.16)], [(0, 1, 2, 3)], pave, "x"), "pavement west")
bd(mesh([(E1, -3.0, 0.16), (14, -3.0, 0.16), (14, 0.9, 0.16), (E1, 0.9, 0.16)], [(0, 1, 2, 3)], pave, "x"), "pavement east")
bd(mesh([(-34, -19, 0), (14, -19, 0), (14, -4.9, 0), (-34, -4.9, 0)], [(0, 1, 2, 3)], tar, "x"), "road")
bd(box(-10, -21, 0, 48, 4, 0.16, pave, 0, "x"), "far pavement")
box(-10.75, -3.02, 0.02, 4.7, 0.16, 0.115, stone, 0.02, "Crossing kerb", 3)
lit_a, lit_b = glow("Across, a lamp", (1.0, 0.42, 0.12), 0.5, "night"), faint
FY, rb = -21.6, random.Random(16)
holes_ = [(x - 0.5, x + 0.5, z, z + 1.6) for x in np.arange(-32, 14, 2.6) for z in (4.4, 7.6, 10.6)] + [(x - 1.0, x + 1.0, 0.5, 3.0) for x in np.arange(-31, 14, 5.2)]
bd(plain("y", FY, 1, -34, 14, 0, 13.0, brick2, 1.7, holes_, name="x"), "terrace")
bd(mesh([(-34, FY - 0.3, 0), (14, FY - 0.3, 0), (14, FY - 0.3, 13), (-34, FY - 0.3, 13)], [(3, 2, 1, 0)], black, "x"), "terrace dark")
fs = []
for a, b, z0, z1 in holes_:
    c = (a + b) / 2
    fs += [strut((a - 0.12, FY + 0.05, z0 - 0.06), (b + 0.12, FY + 0.05, z0 - 0.06), 0.18, 0.12), strut((a - 0.12, FY + 0.03, z1 + 0.10), (b + 0.12, FY + 0.03, z1 + 0.10), 0.12, 0.20), strut((c, FY - 0.10, z0), (c, FY - 0.10, z1), 0.05, 0.05), strut((a, FY - 0.10, (z0 + z1) / 2), (b, FY - 0.10, (z0 + z1) / 2), 0.05, 0.05)]
    if rb.random() < 0.13 and z0 > 4:
        bd(panel(c, FY - 0.2, z0, b - a, z1 - z0, lit_a if rb.random() < 0.7 else lit_b, "+y", "x"), "lit window")
for z in (3.6, 13.0):
    fs.append(strut((-34, FY + 0.10, z), (14, FY + 0.10, z), 0.36, 0.26))
bd(soup(fs, stone, "x", 20), "terrace stone")
bd(mesh([(-34, FY - 4, 13), (14, FY - 4, 13), (14, FY - 4, 13.2), (-34, FY - 4, 13.2)], [(3, 2, 1, 0)], slate, "x"), "roof")
for x in (-21.5, 1.5):           # two more lamps over the road
    tube([(x, -19.6, 0.16), (x, -19.6, 5.2), (x, -18.9, 5.45)], 0.05, iron, "Backdrop lamp post", res=3)
    lathe([(0.11, 0.05), (0.13, 0), (0.09, -0.07), (0.0001, -0.09)], sodium, "Backdrop lamp", 20, 180, loc=(x, -18.8, 5.42))
    light("spot", (x, -18.8, 5.25), SOD, 700, "night", 0.12, aim=(x, -18.6, 0), angle=150, blend=0.9)

# ---------------------------------------------------------------- the sky: what is left of a wet October
sky((0.060, 0.108, 0.215), 0.22)
light("area", (-10.2, 16.0, 16.5), (0.42, 0.62, 1.0), 12000, "night", 34, aim=(-12.6, 16.0, 3.0), size_y=4.0)
light("area", (-10.9, -1.5, 15.0), (0.42, 0.62, 1.0), 900, "night", 5.0, aim=(-10.9, 3, 0), size_y=5)

# ---------------------------------------------------------------- where you can go
walk("alley", [(W, -3.0, G), (E1, -3.0, G), (E1, STEP, G), (E2, STEP, G), (E2, NORTH, G), (W, NORTH, G)], "pavement", True)
spot("mouth", (-9.9, -2.4, G), (-10.6, 9.0, 1.7))
spot("van", (-10.0, 4.4, G), at(0.4, 1.0, 1.2))
spot("fall", (-10.6, 7.3, G), (-9.6, 8.9, 4.2))
spot("exit", (-10.0, 11.75, G), (E1, 11.9, 1.3))
spot("back", (-10.8, 30.0, G), (-10.8, 10.0, 1.6))
probe((-9.9, 3.2, 1.7), (W, -3.0, G), (E1, 6.5, 8.4))
probe((-10.0, 8.6, 1.8), (W, 6.5, G), (E1, STEP, 7.5))
probe((-11.0, 17.5, 1.8), (W, STEP, G), (E2, 23.0, 14.0))
probe((-11.0, 28.0, 1.8), (W, 23.0, G), (E2, NORTH, 14.0))
mirror_floor(G)

shot("mouth", (-10.15, -4.2, 1.72), (-10.75, 10.0, 2.35), 23)
shot("van", (-8.95, 6.35, 1.62), (-11.6, 3.2, 1.05), 23)
shot("side", (-8.75, 1.7, 1.62), (-11.4, 3.9, 1.05), 22)
shot("fall", (-11.55, 6.55, 1.55), (-9.35, 9.0, 4.15), 17, res=(3, 4))
shot("up", (-9.95, 8.55, 1.62), (-9.75, 8.75, 7.5), 20)
shot("exit", (-10.9, 10.35, 1.62), (-8.6, 12.05, 1.55), 24)
shot("back", (-10.85, 30.5, 1.65), (-10.75, 8.0, 2.3), 26)
shot("ground", (-10.75, 7.15, 1.45), (-9.5, 9.0, 0.1), 24)
shot("cab", (-10.55, 4.75, 1.62), at(0.15, 0.95, 1.08), 26)
shot("scars", (-9.25, 11.75, 1.42), (-8.55, 11.93, 1.14), 40)
shot("skip", (-11.3, 11.6, 1.62), (-10.9, 16.5, 1.0), 23)
shot("wheel", (-10.35, 5.0, 0.95), (-11.15, 4.65, 0.45), 28)
shot("nose", (-11.2, 7.9, 1.5), (-11.75, 5.4, 1.0), 26)
shot("sheet", (-9.9, 6.3, 1.15), (-9.05, 7.05, 0.15), 35)
shot("cup", (-9.75, 9.55, 0.62), (-9.17, 10.0, 0.13), 45)
shot("bent", (-11.9, 8.2, 8.5), (-9.4, 9.0, 8.2), 20)
shot("mattress", (-10.6, 16.6, 1.62), (-12.75, 17.6, 0.9), 22)
shot("stack", (-11.3, 15.6, 1.62), (-9.4, 14.6, 0.9), 22)
shot("bins", (-10.9, 7.7, 1.62), (-13.0, 7.1, 1.0), 20)
shot("gate", (-10.75, 29.8, 1.62), (-11.2, 34.0, 1.45), 23)
shot("east", (-12.7, 1.2, 1.7), (-8.5, 4.6, 3.4), 18)
shot("dark", (-10.15, -4.2, 1.72), (-10.75, 10.0, 2.35), 23, layers={"lit": 0, "van": 0})
behind(DX, 11.9, 0.16, "+x", 1.32, 2.8, [(2350, 9, "lit"), ((0.48, 0.62, 1.0), 2.6, "night")])       # the passage, for the inside of the side exit
finish()
tris = sum(len(p.vertices) - 2 for o in C.scene.objects if o.type == "MESH" for p in o.data.polygons)
print("TRIANGLES", tris, flush=True)
if __import__("os").environ.get("COUNT"):
    by = {}
    for o in C.scene.objects:
        if o.type == "MESH":
            k = o.name.split(".")[0]
            by[k] = by.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    for k, n in sorted(by.items(), key=lambda q: -q[1])[:40]:
        print(f"{n:8d}  {k}")
