"""The Marlow's two offices, side by side behind the lobby's west wall.
Cash office x -7.8..-4.6, y 6.5..10.8. House manager's office x -7.8..-4.6, y 1.6..6.3. Floor 0.16, ceiling 3.0. The alley is west."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from kit import *  # noqa: E402,F403

zone("offices", layers=("night", "lit"), exposure=0.85, kelvin_=3700, air=(0.010, 0.010, 0.010), haze=0.003)
import deco  # noqa: E402
from deco import *  # noqa: E402,F403

F, H = 0.16, 3.0
deco.F, deco.H = F, H
deco.dress(globals())
pic_glass, rubber = case_glass, plastic      # one clean glass and one black plastic do for the whole room
rng = random.Random(1961)
PI = math.pi
W0, E0 = -7.8, -4.6                      # west and east walls of both rooms
CS, CN = 6.5, 10.8                       # cash office, south and north
MS, MN = 1.6, 6.3                        # manager's office

# ---------------------------------------------------------------- surfaces
lino = mat("Office linoleum", "old_linoleum_flooring_01", 1.3, (0.115, 0.066, 0.034), (0.25, 0.6), normal=0.5, coat=0.15, dirt=0.6, stain=0.42, stain_scale=1.1)
gloss = mat("Brown gloss paint", "painted_plaster_wall", 1.6, (0.115, 0.092, 0.052), (0.18, 0.42), normal=0.7, coat=0.35, dirt=0.55, wear=0.35, low=0.45, stain=0.3, stain_scale=1.6)
smoke = mat("Tobacco plaster", "painted_plaster_wall", 2.2, (0.47, 0.36, 0.215), (0.6, 0.95), normal=0.8, dirt=0.6, stain=0.34, stain_scale=0.9)
boards = mat("Office boards", "old_wooden_floor_02", 1.7, (0.095, 0.050, 0.026), (0.2, 0.6), normal=0.6, coat=0.25, dirt=0.6, stain=0.35, stain_scale=1.3)
papered = mat("Fan wallpaper", "own_office_paper", 0.62, (0.225, 0.262, 0.215), (0.55, 0.95), normal=0.35, dirt=0.55, stain=0.34, stain_scale=0.8)
oak = mat("Office oak", "wood_table_worn", 1.1, (0.150, 0.078, 0.036), (0.25, 0.62), normal=0.6, coat=0.25, grain=True, dirt=0.55, wear=0.6, low=0.4)
green_iron = mat("Safe paint", "green_metal_rust", 1.2, (0.030, 0.046, 0.034), (0.25, 0.6), normal=0.8, coat=0.35, dirt=0.5, wear=0.7, low=0.4)
cabinet = mat("Cabinet paint", "green_metal_rust", 1.6, (0.115, 0.125, 0.085), (0.3, 0.62), normal=0.7, coat=0.2, dirt=0.5, wear=0.7, low=0.4)
crackle = mat("Machine enamel", None, 1, (0.060, 0.056, 0.044), 0.40, coat=0.35, dirt=0.55, wear=0.8, stain=0.25, stain_scale=9)
till_m = mat("Till enamel", None, 1, (0.150, 0.038, 0.022), 0.30, coat=0.5, dirt=0.55, wear=0.8, stain=0.25, stain_scale=8)
iron = mat("Black iron", None, 1, (0.032, 0.030, 0.028), 0.5, metal=0.6, dirt=0.5, wear=1.0, stain=0.3, stain_scale=10)
radiator_m = mat("Radiator paint", None, 1, (0.40, 0.36, 0.27), 0.42, coat=0.2, dirt=0.8, wear=0.3, low=0.3, stain=0.3, stain_scale=5)
canvas_m = mat("Coin canvas", "own_office_canvas", 1.0, None, 0.95, normal=1.0, dirt=0.5, stain=0.1)
ticket_m = mat("Roll tickets", "own_office_tickets", 1.0, None, 0.85, normal=0.2, dirt=0.4, stain=0.1)
stock = mat("Ticket stock", None, 1, (0.50, 0.17, 0.09), 0.9, dirt=0.4, stain=0.3, stain_scale=60)
manila = mat("Manila", None, 1, (0.48, 0.33, 0.16), 0.85, dirt=0.5, stain=0.22, stain_scale=9)
bookcloth = [mat("Book " + n, None, 1, c, 0.7, dirt=0.5, wear=0.5, stain=0.3, stain_scale=14) for n, c in (("maroon", (0.10, 0.018, 0.018)), ("green", (0.030, 0.060, 0.040)), ("black", (0.022, 0.020, 0.022)))]
hide = mat("Brown leather", "brown_leather", 0.5, (0.105, 0.045, 0.022), (0.3, 0.7), normal=0.9, dirt=0.5, wear=0.7)
rug = mat("Office rug", "own_carpet", 1.7, (0.050, 0.062, 0.055), 0.95, normal=1.0, sheen=0.2, stain=0.4, stain_scale=1.4)
webbing = mat("Blue lanyard", "own_office_webbing", 1.0, (0.020, 0.060, 0.200), (0.7, 0.95), normal=1.0, sheen=0.3, dirt=0.3, stain=0.1)
webgrey = mat("Grey lanyard", "own_office_webbing", 1.0, (0.11, 0.11, 0.115), (0.7, 0.95), normal=1.0, sheen=0.3, dirt=0.3, stain=0.1)
water = glass("Standing water", (0.97, 0.98, 1.0), 0.0, 0.02)
tumbler = glass("Tumbler", (0.93, 0.96, 0.94), 0.35)
dry = mat("Dried flower", None, 1, (0.150, 0.045, 0.030), 0.95, dirt=0.4, wear=0.3, stain=0.5, stain_scale=60)
stalk = mat("Dried stem", None, 1, (0.095, 0.078, 0.035), 0.9, dirt=0.3, stain=0.4, stain_scale=50)
slat = mat("Blind slat", None, 1, (0.42, 0.38, 0.29), 0.42, coat=0.15, dirt=0.4, stain=0.3, stain_scale=4)
outside = mat("Alley beyond", image=ART / "office_alley.png", rough=0.6, dirt=0, stain=0, emit=(0.55, "night"))
bulb = glow("Office bulb", (1.0, 0.56, 0.24), 26, "lit")
white_in = mat("Shade white", None, 1, (0.70, 0.62, 0.48), 0.45, coat=0.3, dirt=0.3, stain=0.15)
greenglass = mat("Green lamp glass", image=ART / "office_shade.png", rough=0.12, coat=0.8, dirt=0.0, stain=0, emit=(1.5, "lit"))
led = glow("Charger light", (0.10, 1.0, 0.45), 6, "night")
prints = {}


def art(n, **k):
    if n not in prints:
        prints[n] = pic("office_" + n, "Print " + n, **k)
    return prints[n]


# ---------------------------------------------------------------- tools
def lathe(profile, m, *a, inner=False, **k):
    """Turned shapes with their outsides facing out whichever way the profile was written. inner=True: the lining of a bowl."""
    s = sum(((p[0] + q[0]) / 2) ** 2 * (q[1] - p[1]) for p, q in zip(profile, profile[1:]))
    return lib.lathe(profile[::-1] if (s < 0) != inner else profile, m, *a, **k)


def own(o, uvs):
    lay = o.data.uv_layers.get("Tile") or o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        lay.data[l.index].uv = uvs[l.vertex_index]
    o["own"] = True
    return o


def disown(o):
    """Back to a scan laid in metres, for a shape made with grid()."""
    del o["own"]
    o.data.uv_layers.remove(o.data.uv_layers["Tile"])
    return o


def grid(P, m, name="Sheet", box_=(0, 0, 1, 1), thick=0.0, smooth=180, **kw):
    """Rows of points as one cloth, its picture laid from the first row up. box_: the part of the picture used."""
    R, N = len(P), len(P[0])
    o = mesh([p for r in P for p in r], [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(R - 1) for i in range(N - 1)], m, name, smooth=smooth, **kw)
    own(o, [(box_[0] + (box_[2] - box_[0]) * i / (N - 1), box_[1] + (box_[3] - box_[1]) * j / (R - 1)) for j in range(R) for i in range(N)])
    if thick:
        s = o.modifiers.new("Thick", "SOLIDIFY")
        s.thickness = thick
        s.offset = -1
    return o


def ribbon(path, side, wide, m, name="Ribbon", box_=None, thick=0.0012, **kw):
    """A strip along a path of points; side: the direction of its width (one, or one per point)."""
    sides = side if isinstance(side, list) else [side] * len(path)
    P = [[tuple(Vector(p) + Vector(s) * (q * wide / 2)) for q in (-1, 0, 1)] for p, s in zip(path, sides)]
    if m in (webbing, webgrey):                              # the weave keeps its size however long the strap
        box_ = (0, 0, 1, sum((Vector(q) - Vector(p)).length for p, q in zip(path, path[1:])) / wide)
    return grid(P, m, name, box_ or (0, 0, 1, 1), thick, **kw)


def bez(pts, r, m, name="Wire", res=2, steps=8, **kw):
    cv = bpy.data.curves.new(name, "CURVE")
    cv.dimensions, cv.bevel_depth, cv.bevel_resolution, cv.resolution_u, cv.use_fill_caps = "3D", r, res, steps, True
    sp = cv.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for b, p in zip(sp.bezier_points, pts):
        b.co, b.handle_left_type, b.handle_right_type = p, "AUTO", "AUTO"
    cv.materials.append(m)
    return put(cv, name, **kw)


def smoothpath(pts, n=24):
    """Points along a soft curve through pts."""
    p = [Vector(q) for q in pts]
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)))
    return out + [tuple(p[-1])]


def extr(profile, x0, x1, m, bevel=0.004, name="Body", segments=3, **kw):
    """A side view of (y, z) points given width along x."""
    n = len(profile)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(profile, profile[1:] + profile[:1]))
    if area < 0:
        profile = profile[::-1]
    v = [(x0, y, z) for y, z in profile] + [(x1, y, z) for y, z in profile]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh(v, f, m, name, smooth=30, **kw)
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, segments, "ANGLE", math.radians(35)
        o.data.shade_smooth()
        o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return o


def disc(r, m, cell=(0, 0, 1, 1), n=20, name="Face", **kw):
    """A round picture facing -y, or up when turned."""
    a = [k * 2 * PI / n for k in range(n)]
    o = mesh([(r * math.cos(t), 0, r * math.sin(t)) for t in a], [tuple(range(n))], m, name, **kw)
    u0, v0, u1, v1 = cell
    return own(o, [((u0 + u1) / 2 + (u1 - u0) / 2 * math.cos(t), (v0 + v1) / 2 + (v1 - v0) / 2 * math.sin(t)) for t in a])


def crop(o, u0, v0, u1, v1):
    """Show only part of a picture on a panel."""
    for d in o.data.uv_layers["Tile"].data:
        d.uv = (u0 + (u1 - u0) * d.uv[0], v0 + (v1 - v0) * d.uv[1])
    return o


def group(name, loc, turn, parts):
    e = put(None, name, loc, (0, 0, turn) if isinstance(turn, (int, float)) else turn)
    for p in parts:
        if p.parent is None:
            p.parent = e
    return e


TURN = {"-y": 0, "+x": PI / 2, "+y": PI, "-x": -PI / 2}


def screw(x, y, z, face="-y", m=None, r=0.0045):
    rot = {"-y": (PI / 2, 0, 0), "+y": (-PI / 2, 0, 0), "+x": (0, PI / 2, 0), "-x": (0, -PI / 2, 0), "up": (0, 0, 0)}[face]
    return lathe([(0.0001, 0.0022), (r * 0.7, 0.0018), (r, 0)], m or brass, "Screw", 10, loc=(x, y, z), rot=rot)


def card_shape(w, h, r, t, front, back, edge, name="Pass"):
    """A plastic card, bottom centre at the origin, front to -y, corners rounded, both sides printed."""
    pts = []
    for cx, cz, a0 in ((w / 2 - r, r, -90), (w / 2 - r, h - r, 0), (-w / 2 + r, h - r, 90), (-w / 2 + r, r, 180)):
        pts += [(cx + r * math.cos(math.radians(a0 + q)), cz + r * math.sin(math.radians(a0 + q))) for q in (0, 30, 60, 90)]
    n = len(pts)
    a = own(mesh([(x, -t / 2, z) for x, z in pts], [tuple(range(n))], front, name + " front"), [(x / w + 0.5, z / h) for x, z in pts])
    b = own(mesh([(x, t / 2, z) for x, z in pts], [tuple(range(n))[::-1]], back, name + " back"), [(0.5 - x / w, z / h) for x, z in pts])
    c = mesh([(x, -t / 2, z) for x, z in pts] + [(x, t / 2, z) for x, z in pts], [(i, n + i, n + (i + 1) % n, (i + 1) % n)[::-1] for i in range(n)], edge, name + " edge", smooth=180)
    return [a, b, c]


def runwall(x0, y0, x1, y1, gaps=()):
    """Arithmetic for a wall with openings. gaps: (from, to, bottom, top). Returns bit(...) which lays one piece, solid(z0, z1): the stretches with no opening at that height, and the length."""
    a, b = Vector((x0, y0, 0)), Vector((x1, y1, 0))
    L = (b - a).length
    d = (b - a) / L
    n = Vector((-d.y, d.x, 0))
    rot = math.atan2(d.y, d.x)

    def bit(s0, s1, z0, z1, out, thick, m, bevel=0.003, nm="Wall"):
        if s1 - s0 < 0.01 or z1 - z0 < 0.002:
            return None
        c = a + d * ((s0 + s1) / 2) + n * (out + thick / 2)
        return box(c.x, c.y, z0, s1 - s0, thick, z1 - z0, m, bevel, nm, rot=(0, 0, rot))

    def solid(z0, z1):
        cuts = sorted(g[:2] for g in gaps if g[2] < z1 - 1e-4 and g[3] > z0 + 1e-4)
        e = [0.0] + [q for g in cuts for q in g] + [L]
        return [(p, q) for p, q in zip(e[::2], e[1::2]) if q - p > 0.01]
    return bit, solid, L


def walls(x0, y0, x1, y1, style, gaps=()):
    bit, solid, L = runwall(x0, y0, x1, y1, gaps)
    zs = sorted({F, H} | {z for g in gaps for z in g[2:4] if F < z < H})
    split = F + 1.22 if style == "cash" else F + 1.02
    up = smoke if style == "cash" else papered
    for z0, z1 in zip(zs, zs[1:]):
        for s0, s1 in solid(z0, z1):
            bit(s0, s1, z0, z1, -0.06, 0.06, up, 0)
    if style == "cash":
        for s0, s1 in solid(F, split):
            bit(s0, s1, F, split, 0, 0.003, gloss, 0, "Dado paint")
    else:
        for s0, s1 in solid(F, split):
            k = max(1, round((s1 - s0) / 0.62))
            w = (s1 - s0) / k
            bit(s0, s1, F, split, 0, 0.012, walnut, 0, "Dado ground")
            for i in range(k):
                p0, p1 = s0 + i * w, s0 + (i + 1) * w
                bit(p0 + 0.055, p1 - 0.055, F + 0.24, split - 0.09, 0.012, 0.010, burr, 0.0065, "Dado panel")
    for s0, s1 in solid(F, split + 0.02):
        if style == "cash":
            bit(s0, s1, split - 0.012, split + 0.018, 0, 0.0038, iron, 0, "Painted line")
        else:
            bit(s0, s1, split - 0.01, split + 0.022, 0, 0.036, ebony, 0.007, "Dado rail")
            bit(s0, s1, split - 0.034, split - 0.014, 0, 0.024, walnut, 0.005, "Dado rail")
    for s0, s1 in solid(F, F + 0.14):
        bit(s0, s1, F, F + (0.13 if style == "cash" else 0.17), 0, 0.022 if style == "cash" else 0.026, iron if style == "cash" else ebony, 0.006, "Skirting")
    if style == "cash":
        bit(0, L, H - 0.07, H, 0, 0.05, smoke, 0.02, "Cornice")
    else:
        bit(0, L, H - 0.42, H - 0.385, 0, 0.022, ebony, 0.006, "Picture rail")
        bit(0, L, H - 0.10, H, 0, 0.09, ceiling, 0.03, "Cornice")
        bit(0, L, H - 0.135, H - 0.10, 0, 0.04, ceiling, 0.012, "Cornice")


def inside_door(y, m, floor, h=2.1):
    """The room side of the lobby's door: lining from the lobby frame to our wall, architrave, worn threshold."""
    w = 0.94
    for q in (-1, 1):
        box(-4.555, y + q * (w / 2 + 0.012), F, 0.10, 0.03, h + 0.012, m, 0.004, "Door lining")
        box(E0 - 0.012, y + q * (w / 2 + 0.058), F, 0.026, 0.10, h + 0.10, m, 0.007, "Architrave")
        box(E0 - 0.028, y + q * (w / 2 + 0.092), F, 0.018, 0.026, h + 0.12, m, 0.006, "Architrave edge")
    box(-4.555, y, F + h - 0.004, 0.10, w + 0.05, 0.028, m, 0.004, "Door head")
    box(E0 - 0.012, y, F + h, 0.026, w + 0.216, 0.10, m, 0.007, "Architrave")
    box(E0 - 0.028, y, F + h + 0.088, 0.022, w + 0.24, 0.03, m, 0.006, "Architrave edge")
    box(-4.53, y, F - 0.004, 0.16, w + 0.02, 0.011, brass, 0.004, "Threshold")
    quad([(-4.62, y - w / 2, F - 0.0005), (-4.40, y - w / 2, F - 0.0005), (-4.40, y + w / 2, F - 0.0005), (-4.62, y + w / 2, F - 0.0005)], floor, "Sill floor")


def switch(x, y, z, face, up=True):
    group("Switch", (x, y, z), TURN[face], [lathe([(0.0001, 0.012), (0.030, 0.011), (0.036, 0.004), (0.036, 0)], brass, "Switch plate", 28, rot=(PI / 2, 0, 0)),
          lathe([(0.0001, 0.020), (0.0045, 0.018), (0.0035, 0.0)], ebony, "Dolly", 10, loc=(0, -0.010, 0), rot=(PI / 2 + (0.5 if up else -0.5), 0, 0))])


def window(y0, y1, z0, z1, view, frame_m, bars=False):
    """An opening through the thick alley wall: sill, sash, wet glass, and what is beyond."""
    cy, w, h = (y0 + y1) / 2, y1 - y0, z1 - z0
    lining = smoke if bars else ceiling
    for s, q in ((1, y0), (-1, y1)):
        box(W0 - 0.16, q - s * 0.02, z0 - 0.02, 0.32, 0.04, h + 0.04, lining, 0, "Reveal")
    box(W0 - 0.16, cy, z1, 0.32, w + 0.08, 0.04, lining, 0, "Reveal")
    box(W0 - 0.13, cy, z0 - 0.035, 0.40, w + (0.06 if bars else 0.14), 0.035, frame_m, 0.008, "Sill")
    X = W0 - 0.22
    for q in (-1, 1):
        box(X, cy + q * (w / 2 - 0.025), z0, 0.045, 0.05, h, frame_m, 0.006, "Sash")
    for zz in (z0, z1 - 0.05) + (() if bars else (z0 + h * 0.52,)):
        box(X, cy, zz, 0.045, w - 0.09, 0.05, frame_m, 0.006, "Sash rail")
    if not bars:
        box(X, cy, z0, 0.03, 0.026, h, frame_m, 0.005, "Glazing bar")
    box(X, cy, z0 + 0.03, 0.005, w - 0.07, h - 0.06, pane, 0, "Window glass")
    crop(panel(X - 0.07, cy, z0 - 0.02, w + 0.04, h + 0.04, outside, "+x", "Alley beyond"), *view)
    if bars:
        for k in range(6):
            y = y0 + (k + 0.5) * w / 6
            tube([(X + 0.10, y, z0 - 0.01), (X + 0.10, y, z1 + 0.01)], 0.009, iron, "Window bar", res=3)
        box(X + 0.10, cy, z0 + h / 2 - 0.013, 0.007, w, 0.026, iron, 0.002, "Bar strap")


# ================================================================ THE CASH OFFICE
quad([(W0, CS, F), (E0, CS, F), (E0, CN, F), (W0, CN, F)], lino)
quad([(W0, CS, H), (W0, CN, H), (E0, CN, H), (E0, CS, H)], smoke, "Ceiling")
CY = 8.2
WY0, WY1, WZ0, WZ1 = 7.25, 8.15, 2.05, 2.60          # the barred window
walls(W0, CN, W0, CS, "cash", [(CN - WY1, CN - WY0, WZ0, WZ1)])
walls(W0, CS, E0, CS, "cash")
walls(E0, CS, E0, CN, "cash", [(CY - 0.52 - CS, CY + 0.52 - CS, F, F + 2.13)])
walls(E0, CN, W0, CN, "cash")
inside_door(CY, oak, lino)
switch(E0 - 0.003, CY + 0.72, F + 1.32, "-x")
window(WY0, WY1, WZ0, WZ1, (0.1, 0.55, 0.95, 0.92), oak, True)

# ---------------------------------------------------------------- the cash desk, its back to the alley wall
DX0, DX1, DY0, DY1, DT = W0 + 0.012, -7.08, 7.30, 9.05, F + 0.765
dcx, dcy = (DX0 + DX1) / 2, (DY0 + DY1) / 2
box(dcx, dcy, DT - 0.034, DX1 - DX0, DY1 - DY0, 0.034, oak, 0.007, "Cash desk top", 3)
box(dcx + 0.01, dcy, DT + 0.0002, DX1 - DX0 - 0.10, DY1 - DY0 - 0.12, 0.0022, bookcloth[1], 0.001, "Desk oilcloth")
for y in (DY0 + 0.22, DY1 - 0.22):
    box(dcx - 0.01, y, F + 0.06, DX1 - DX0 - 0.08, 0.40, DT - 0.034 - F - 0.06, oak, 0.005, "Pedestal")
    box(dcx - 0.02, y, F, DX1 - DX0 - 0.14, 0.36, 0.062, iron, 0.004, "Pedestal foot")
    for z, h in ((0.10, 0.27), (0.385, 0.155), (0.555, 0.155)):
        box(DX1 - 0.045, y, F + z, 0.022, 0.365, h, oak, 0.005, "Desk drawer")
        tube([(DX1 - 0.034, y - 0.045, F + z + h / 2), (DX1 - 0.010, y - 0.040, F + z + h / 2 - 0.004), (DX1 - 0.010, y + 0.040, F + z + h / 2 - 0.004), (DX1 - 0.034, y + 0.045, F + z + h / 2)], 0.0045, brass, "Drawer pull", res=3)
        lathe([(0.0001, 0.0025), (0.006, 0.002), (0.0075, 0)], brass, "Lock", 14, loc=(DX1 - 0.034, y, F + z + h - 0.025), rot=(0, PI / 2, 0))
box(dcx - 0.24, dcy, F + 0.42, 0.02, DY1 - DY0 - 0.80, 0.30, oak, 0.003, "Modesty board")
Z = DT + 0.0024


def stem_key(x, y, z, tilt, r, tall, cell, m=ebony):
    """A machine key: stem, cup and a printed top."""
    u, v = cell % 4 * 0.25, 1 - (cell // 4 + 1) * 0.25
    e = put(None, "Key", (x, y, z), (tilt, 0, 0))
    a = lathe([(r * 0.35, 0), (r * 0.35, tall - 0.004), (r * 0.92, tall - 0.003), (r, tall - 0.001), (r * 0.94, tall)], m, "Key stem", 12)
    b = disc(r * 0.94, art("keys", rough=0.3), (u + 0.035, v + 0.035, u + 0.215, v + 0.215), 12, "Key top", loc=(0, 0, tall + 0.0001), rot=(-PI / 2, 0, 0))
    a.parent = b.parent = e
    return e


def register(x, y, z, turn):
    """The till: pressed steel, stove enamelled oxblood, chrome-edged. Its drawer has been left out and there is almost nothing in it."""
    ps = [extr([(-0.185, 0.118), (-0.200, 0.150), (-0.062, 0.268), (-0.046, 0.285), (-0.036, 0.392), (-0.018, 0.440), (0.020, 0.470), (0.070, 0.482), (0.140, 0.476), (0.182, 0.445), (0.198, 0.395), (0.198, 0.118)], -0.205, 0.205, till_m, 0.010, "Till body", 4)]
    ps.append(box(0, 0.004, 0.0, 0.47, 0.42, 0.016, ebony, 0.005, "Till foot"))
    for q in (-1, 1):                                        # the hollow case the drawer runs in
        ps.append(box(q * 0.222, 0.004, 0.016, 0.014, 0.40, 0.102, till_m, 0.004, "Drawer case"))
        ps.append(extr([(-0.180, 0.126), (-0.192, 0.150), (-0.056, 0.266), (-0.040, 0.285), (-0.030, 0.40), (0.0, 0.452), (0.07, 0.474), (0.14, 0.468), (0.176, 0.438), (0.190, 0.39), (0.190, 0.126)], q * 0.207 - 0.002, q * 0.207 + 0.002, steel, 0.001, "Till trim", 1))
    ps.append(box(0, 0.202, 0.016, 0.45, 0.012, 0.102, till_m, 0.003, "Drawer case"))
    ps.append(box(0, 0.004, 0.112, 0.458, 0.40, 0.010, till_m, 0.003, "Drawer case"))
    ps.append(box(0, -0.196, 0.106, 0.458, 0.012, 0.012, steel, 0.003, "Trim"))
    slope = math.atan2(0.118, 0.138)
    layout = ((9, 8, 0, 3, 6), (14, 0, 1, 2, 3), (13, 4, 5, 6, 7), (15, 8, 0, 1, 2))
    for r in range(4):
        for c in range(5):
            t = 0.12 + r * 0.235
            ps.append(stem_key(-0.146 + c * 0.073, -0.200 + 0.138 * t, 0.150 + 0.118 * t, slope * 0.55, 0.0155, 0.020, layout[r][c]))
    ps.append(box(0, -0.043, 0.306, 0.372, 0.026, 0.108, steel, 0.008, "Window frame", 3))
    ps.append(panel(0, -0.0566, 0.314, 0.350, 0.092, art("flags", rough=0.5), name="Flags"))
    ps.append(box(0, -0.0595, 0.312, 0.352, 0.0016, 0.096, case_glass, 0, "Till glass"))
    ps.append(lathe([(0.0001, 0.006), (0.010, 0.005), (0.012, 0)], steel, "Till lock", 18, loc=(0.15, -0.058, 0.292), rot=(PI / 2, 0, 0)))
    ps.append(box(0, 0.09, 0.478, 0.17, 0.055, 0.012, steel, 0.004, "Receipt slot"))
    ps.append(grid([[(q * 0.0285 + 0.01, 0.07 - 0.020 * math.sin(t * 2.4), 0.486 + 0.105 * t - 0.030 * t * t) for q in (-1, 1)] for t in np.linspace(0, 1.15, 14)], art("tillslip", rough=0.7), "Till slip", (0, 0.45, 1, 1.0), 0.0002))
    e = group("Till", (x, y, z), turn, ps)
    dr = []
    out = -0.135
    dr.append(box(0, out - 0.204, 0.019, 0.452, 0.014, 0.090, till_m, 0.004, "Till drawer front"))
    dr.append(box(0, out - 0.214, 0.052, 0.10, 0.008, 0.016, steel, 0.003, "Drawer grip"))
    dr.append(box(0, out - 0.004, 0.020, 0.420, 0.386, 0.006, oak, 0, "Drawer floor"))
    for q in (-1, 1):
        dr.append(box(q * 0.209, out - 0.004, 0.020, 0.008, 0.386, 0.070, oak, 0.002, "Drawer side"))
    dr.append(box(0, out + 0.186, 0.020, 0.420, 0.008, 0.070, oak, 0.002, "Drawer back"))
    dr.append(box(0, out - 0.082, 0.026, 0.410, 0.006, 0.050, oak, 0.002, "Drawer rail"))
    for q in (-0.105, 0, 0.105):
        dr.append(box(q, out + 0.052, 0.026, 0.006, 0.262, 0.050, oak, 0.002, "Note divider"))
    for q in (-0.126, -0.042, 0.042, 0.126):
        dr.append(box(q, out - 0.140, 0.026, 0.006, 0.110, 0.050, oak, 0.002, "Coin divider"))
    for q in (-0.157, -0.052, 0.052, 0.157):                 # the sprung arms that hold down notes, all of them up
        dr.append(tube([(q, out + 0.15, 0.070), (q, out + 0.10, 0.100), (q, out + 0.02, 0.105)], 0.003, steel, "Note arm", res=2))
        dr.append(box(q, out + 0.006, 0.101, 0.050, 0.030, 0.003, steel, 0.001, "Note arm"))
    for k, q in enumerate((-0.168, -0.162, 0.078, 0.171)):   # what the last count missed
        dr.append(lathe([(0.0001, 0.0017), (0.0098, 0.0017), (0.0105, 0.001), (0.0105, 0)], brass if k % 2 else steel, "Coin", 20, loc=(q, out - 0.12 - 0.02 * (k % 3), 0.0262 + 0.0017 * (k == 1))))
    g = group("Till drawer", (x, y, z), turn, dr)
    f = Matrix.Rotation(turn, 3, "Z") @ Vector((0, -1, 0))
    slide("till", [g], tuple(f * 0.17), "till", "Till drawer")
    use("register", (x, y, z + 0.28), (0.45, 0.45, 0.5), "Cash register")


register(-7.42, 8.70, Z, PI / 2 + 0.05)


def adding_machine(x, y, z, turn):
    """Ninety keys, a crank and a paper tape: somebody has been checking the sums."""
    ps = [extr([(-0.200, 0.008), (-0.212, 0.046), (-0.034, 0.146), (-0.022, 0.170), (0.036, 0.206), (0.060, 0.212), (0.130, 0.208), (0.180, 0.172), (0.192, 0.12), (0.192, 0.008)], -0.142, 0.142, crackle, 0.009, "Adder body", 4)]
    ps.append(box(0, -0.008, 0.0, 0.27, 0.37, 0.012, rubber, 0.004, "Adder foot"))
    slope = math.atan2(0.100, 0.178)
    for q in (-1, 1):
        ps.append(extr([(-0.196, 0.050), (-0.036, 0.140), (-0.036, 0.150), (-0.196, 0.060)], q * 0.120 - 0.002, q * 0.120 + 0.002, steel, 0, "Key plate edge"))
    for c in range(8):
        for r in range(9):
            t = 0.085 + r * 0.103
            ps.append(stem_key(-0.0945 + c * 0.027, -0.212 + 0.178 * t, 0.046 + 0.100 * t, slope * 0.8, 0.0088, 0.013, r, ebony if c in (2, 5) else white_in))
    ps.append(stem_key(0.127, -0.10, 0.108, slope * 0.8, 0.010, 0.013, 13))
    ps.append(tube([(-0.105, 0.040, 0.226), (0.105, 0.040, 0.226)], 0.0165, rubber, "Platen", res=6))
    for q in (-1, 1):
        ps.append(lathe([(0.0001, 0.012), (0.017, 0.012), (0.020, 0.009), (0.020, 0.002), (0.017, 0)], ebony, "Platen knob", 24, loc=(q * 0.108, 0.040, 0.226), rot=(0, q * PI / 2, 0)))
        ps.append(box(q * 0.088, 0.075, 0.205, 0.006, 0.090, 0.050, steel, 0.002, "Paper arm"))
    ps.append(lathe([(0.006, -0.029), (0.034, -0.029), (0.0345, -0.028), (0.0345, 0.028), (0.034, 0.029), (0.006, 0.029)], paper, "Adder roll", 40, loc=(0, 0.110, 0.258), rot=(0, PI / 2, 0)))
    ps.append(tube([(-0.09, 0.110, 0.258), (0.09, 0.110, 0.258)], 0.0045, steel, "Roll pin", res=3))
    path = smoothpath([(0, 0.052, 0.244), (0, 0.030, 0.252), (0.0, 0.010, 0.300), (0.002, -0.028, 0.330), (0.006, -0.078, 0.310), (0.012, -0.092, 0.262), (0.014, -0.062, 0.232)], 6)
    ps.append(ribbon(path, (1, 0, 0), 0.057, art("tape", rough=0.7), "Adder tape", (0, 1, 1, 0), 0.0002))
    ps.append(lathe([(0.0001, 0.010), (0.020, 0.010), (0.022, 0.006), (0.022, 0)], steel, "Crank hub", 24, loc=(0.142, 0.03, 0.110), rot=(0, PI / 2, 0)))
    ps.append(tube([(0.151, 0.03, 0.110), (0.160, 0.018, 0.17), (0.166, 0.000, 0.235)], 0.0055, steel, "Crank", res=4))
    ps.append(lathe([(0.0001, 0.052), (0.009, 0.050), (0.0125, 0.040), (0.011, 0.016), (0.0075, 0.0)], ebony, "Crank handle", 20, loc=(0.166, 0.0, 0.234), rot=(0.05, PI / 2, 0)))
    group("Adding machine", (x, y, z), turn, ps)


adding_machine(-7.40, 7.96, Z, PI / 2 - 0.10)
use("adder", (-7.40, 7.96, Z + 0.15), (0.42, 0.40, 0.36), "Adding machine")


def coinbag(x, y, z, r, h, seed, lean=(0, 0), turn=0.0):
    """Canvas, corded at the neck, sagging the way loose change makes it."""
    g = random.Random(seed)
    ph = [g.uniform(0, 6.28) for _ in range(6)]
    prof = [(0.02, 0.0), (0.62, 0.004), (0.90, 0.035), (1.0, 0.11), (1.0, 0.24), (0.94, 0.38), (0.80, 0.52), (0.56, 0.64), (0.33, 0.71), (0.22, 0.745), (0.20, 0.765), (0.23, 0.79), (0.36, 0.85), (0.44, 0.92), (0.46, 1.0)]
    N, P = 40, []
    for j, (q, t) in enumerate(prof):
        row = []
        for i in range(N + 1):
            a = 2 * PI * i / N
            fold = 0.10 * math.sin(a * 9 + ph[0]) * max(0, (t - 0.45) * 1.9) * (1 if t < 0.73 else 0.9)
            sag = 0.05 * math.sin(a * 2 + ph[1]) + 0.035 * math.sin(a * 3 + ph[2] + t * 4) + 0.02 * math.sin(a * 7 + ph[3] + t * 9)
            rr = r * q * (1 + sag * (1 if t < 0.7 else 0.3)) + r * fold * (0.4 if 0.7 < t < 0.8 else 1)
            row.append((rr * math.cos(a) + lean[0] * t * t * h, rr * math.sin(a) + lean[1] * t * t * h, t * h + (0.012 * math.sin(a * 4 + ph[4]) if j == len(prof) - 1 else 0)))
        P.append(row)
    o = grid(P, canvas_m, "Coin bag", (0.0, 0.10, 1.0, 1.05), 0.0015)
    neck = [(r * 0.225 * math.cos(a) + lean[0] * 0.57 * h, r * 0.225 * math.sin(a) + lean[1] * 0.57 * h, 0.757 * h + 0.002 * math.sin(a * 3)) for a in np.linspace(0, 2 * PI, 22)]
    c = [tube([(p[0], p[1], p[2] + d) for p in neck], 0.0024, stalk, "Bag cord", res=2) for d in (0, 0.005)]
    c.append(bez([neck[0], (neck[0][0] + 0.02, neck[0][1] - 0.02, neck[0][2] - 0.03), (neck[0][0] + 0.03, neck[0][1] - 0.02, neck[0][2] - 0.07)], 0.0022, stalk, "Bag cord", 1, 5))
    return group("Coin bag", (x, y, z), turn, [o] + c)


coinbag(-7.60, 8.30, Z, 0.072, 0.185, 1, (0.10, 0.10), -PI - 0.1)
coinbag(-7.52, 8.42, Z, 0.066, 0.165, 2, (0.16, -0.18), -PI + 0.35)


def ticket_roll(x, y, z, r, tail=0.0, turn=0.0):
    """A roll of two thousand, printed on its rim, wound a little crooked."""
    w, k = 0.050, 64
    n = max(1, round(2 * PI * r / 0.107))
    ps = [grid([[(r * math.cos(a), r * math.sin(a), q * w) for a in np.linspace(0, 2 * PI, k + 1)] for q in (0, 1)], ticket_m, "Ticket rim", (0, 0, n, 1))]
    for zz, s in ((0, -1), (w, 1)):
        prof = [(0.014, zz - s * 0.0016)] + [(0.014 + (r - 0.014) * t, zz + s * 0.0009 * math.sin(t * 37)) for t in np.linspace(0.05, 0.97, 9)] + [(r, zz)]
        ps.append(lathe(prof if s < 0 else prof[::-1], stock, "Ticket side", 48))
    ps.append(lathe([(0.0135, w), (0.0135, 0)], manila, "Ticket core", 20))
    if tail:
        path = smoothpath([(0, -r, w / 2), (r + 0.02, -r - 0.004, w / 2), (r + 0.05, -r + 0.004, w / 2 - 0.002), (r + tail * 0.7, -r - 0.02, w / 2 - 0.005), (r + tail, -r + 0.01, w / 2 - 0.003)], 8)
        t = ribbon(path, (0, 0, 1), w, ticket_m, "Ticket tail", None, 0.0003)
        own(t, [((i // 3) / (len(path) - 1) * tail / 0.107, (i % 3) / 2) for i in range(len(path) * 3)])
        ps.append(t)
    return group("Ticket roll", (x, y, z), turn, ps)


ticket_roll(-7.62, 7.52, Z, 0.078, 0, 0.3)
ticket_roll(-7.615, 7.525, Z + 0.0505, 0.070, 0, 1.3)
ticket_roll(-7.30, 7.47, Z, 0.056, 0.16, 0.9)


def spike(x, y, z):
    lathe([(0.0001, 0.006), (0.034, 0.006), (0.038, 0.003), (0.038, 0)], iron, "Spike foot", 30, loc=(x, y, z))
    tube([(x, y, z), (x, y, z + 0.135)], 0.0013, steel, "Spike", res=2)
    for k in range(26):
        a, w, h = rng.uniform(0, 6.28), rng.uniform(0.05, 0.075), rng.uniform(0.035, 0.055)
        P = [[(u * w / 2 + 0.008, v * h / 2, 0.006 * u * u * math.sin(k * 1.7) + 0.004 * v * math.cos(k)) for u in (-1, 0, 1)] for v in (-1, 0, 1)]
        grid(P, (paper, paper, manila, stock)[k % 4], "Spiked slip", loc=(x, y, z + 0.012 + k * 0.0021), rot=(0, 0, a))


spike(-7.22, 8.36, Z)
for k in range(5):                                           # till rolls: three upright, two asleep
    lay = k > 2
    lathe([(0.0065, 0), (0.0275, 0.0), (0.028, 0.0008), (0.028, 0.0562), (0.0275, 0.057), (0.0065, 0.057), (0.0065, 0)], paper, "Till roll", 36,
          loc=((-7.68, 7.76 + k * 0.064, Z) if not lay else (-7.655 + 0.002 * k, 7.80 + (k - 3) * 0.063, Z + 0.057 + 0.028)), rot=(0, 0, 0) if not lay else (0, PI / 2, 0.1 * k))
for k, (n, m_) in enumerate(((9, brass), (6, steel), (12, brass), (4, steel))):   # coins in columns, one column knocked
    for j in range(n):
        lathe([(0.0001, 0.0017), (0.0105, 0.0017), (0.0112, 0.001), (0.0112, 0)], m_, "Coin", 18, loc=(-7.20 + 0.001 * math.sin(j * 2.1 + k), 8.17 + k * 0.028 + 0.001 * math.cos(j * 1.7), Z + j * 0.0018))
lathe([(0.0001, 0.0017), (0.0105, 0.0017), (0.0112, 0.001), (0.0112, 0)], steel, "Coin", 18, loc=(-7.13, 8.20, Z))
SCREEN = mat("Terminal screen", image=ART / "office_charging.png", rough=0.25, dirt=0, stain=0, emit=(1.6, "night"))


def terminal(x, y, z, turn):
    """The card machine, asleep in its cradle."""
    ps = [extr([(-0.05, 0), (0.055, 0), (0.05, 0.045), (0.02, 0.052), (-0.045, 0.018)], -0.046, 0.046, plastic, 0.006, "Cradle", 3)]
    up = put(None, "Terminal", (0, -0.012, 0.026), (0.62, 0, 0))
    q = [box(0, 0, 0, 0.078, 0.165, 0.030, plastic, 0.010, "Terminal body", 4), box(0, 0.045, 0.030, 0.066, 0.052, 0.0012, rubber, 0.001, "Terminal bezel"),
         panel(0, 0.045, 0.0314, 0.056, 0.040, SCREEN, "up", "Terminal screen"), box(0, 0.083, 0.008, 0.066, 0.012, 0.016, rubber, 0.002, "Paper slot")]
    for r in range(4):
        for c in range(3):
            q.append(box(-0.020 + c * 0.020, -0.008 - r * 0.0165, 0.029, 0.015, 0.0105, 0.0032, crackle if r < 3 or c == 1 else webgrey, 0.002, "Terminal key"))
    for o in q:
        o.parent = up
    ps += [up, box(0.030, -0.038, 0.0205, 0.006, 0.004, 0.003, led, 0, "Charge light")]
    group("Card machine", (x, y, z), turn, ps)
    bez([(x - 0.05, y, z + 0.012), (x - 0.12, y - 0.04, z + 0.004), (x - 0.24, y - 0.05, z + 0.004), (W0 + 0.022, y - 0.03, z + 0.004), (W0 + 0.010, y - 0.02, z - 0.06), (W0 + 0.02, y - 0.02, F + 0.34)], 0.0028, rubber, "Charger lead")


terminal(-7.33, 7.70, Z, PI / 2 + 0.25)
use("cardmachine", (-7.33, 7.70, Z + 0.06), (0.2, 0.16, 0.18), "Card reader, charging")
lathe([(0.0001, 0.004), (0.036, 0.0), (0.040, 0.005), (0.041, 0.092), (0.039, 0.095), (0.037, 0.091), (0.036, 0.012), (0.0001, 0.01)], white_in, "Pen mug", 36, loc=(-7.24, 8.50, Z))
for k in range(2):
    a = 0.9 + k * 2.2
    tube([(-7.24 - 0.02 * math.cos(a), 8.50 - 0.02 * math.sin(a), Z + 0.014), (-7.24 + 0.032 * math.cos(a), 8.50 + 0.032 * math.sin(a), Z + 0.142)], 0.0036, (webbing, till_m)[k], "Pen", res=2)

# the lamp over it: a green enamel shade on a cloth flex, hooked across so the light falls on the money
LX, LY, LZ = -7.02, 8.36, F + 1.88
bez([(LX + 0.35, LY + 0.1, H - 0.03), (LX + 0.18, LY + 0.05, H - 0.14), (LX, LY, H - 0.10), (LX, LY, H - 0.35), (LX, LY, LZ + 0.17)], 0.0035, stalk, "Flex")
lathe([(0.0001, -0.022), (0.022, -0.020), (0.040, -0.006), (0.042, 0.0)], brass, "Ceiling rose", 28, loc=(LX + 0.35, LY + 0.1, H))
tube([(LX, LY, H), (LX, LY, H - 0.10)], 0.0022, steel, "Hook", res=2)
lathe([(0.021, 0.175), (0.024, 0.10), (0.034, 0.090), (0.045, 0.082), (0.095, 0.062), (0.150, 0.020), (0.182, -0.022), (0.186, -0.028)][::-1], green_iron, "Lamp shade", 56, 180, loc=(LX, LY, LZ))
lathe([(0.186, -0.028), (0.180, -0.022), (0.148, 0.018), (0.093, 0.059), (0.040, 0.078), (0.0001, 0.082)][::-1], white_in, "Lamp shade inside", 56, 180, inner=True, loc=(LX, LY, LZ))
lathe([(0.186, -0.030), (0.1885, -0.028), (0.186, -0.026)], brass, "Shade lip", 56, loc=(LX, LY, LZ))
lathe([(0.0001, 0.180), (0.013, 0.178), (0.021, 0.172), (0.021, 0.10)][::-1], brass, "Lamp holder", 24, loc=(LX, LY, LZ))
lathe([(0.012, 0.075), (0.014, 0.050), (0.027, 0.022), (0.030, 0.004), (0.024, -0.014), (0.012, -0.024), (0.0001, -0.027)][::-1], bulb, "Lamp bulb", 24, loc=(LX, LY, LZ))
light("point", (LX, LY, LZ - 0.045), 2550, 34, "lit", 0.035)
light("point", (LX, LY, H - 0.55), 2550, 3.0, "lit", 0.25)
light("point", (-5.9, 7.5, F + 1.7), 2600, 3.5, "lit", 0.35)

# the stool
SX_, SY_ = -6.55, 8.12
lathe([(0.0001, 0.0), (0.150, 0.0), (0.168, 0.012), (0.172, 0.036), (0.155, 0.058), (0.10, 0.070), (0.0001, 0.072)], hide, "Stool seat", 44, loc=(SX_, SY_, F + 0.52))
for k in range(12):
    a = k * PI / 6
    lathe([(0.0001, 0.003), (0.004, 0.0024), (0.0055, 0)], brass, "Stud", 8, loc=(SX_ + 0.169 * math.cos(a), SY_ + 0.169 * math.sin(a), F + 0.538), rot=(0, PI / 2, a))
tube([(SX_, SY_, F + 0.22), (SX_, SY_, F + 0.525)], 0.013, steel, "Stool screw", res=4)
for k in range(4):
    c, s = math.cos(0.5 + k * PI / 2), math.sin(0.5 + k * PI / 2)
    tube([(SX_ + r * c, SY_ + r * s, F + z) for r, z in ((0.008, 0.42), (0.03, 0.42), (0.10, 0.33), (0.19, 0.012))], 0.0105, iron, "Stool leg", res=4)
    lathe([(0.0001, 0), (0.016, 0), (0.016, 0.014), (0.011, 0.018)], rubber, "Stool foot", 14, loc=(SX_ + 0.19 * c, SY_ + 0.19 * s, F))
tube([(SX_ + 0.150 * math.cos(a), SY_ + 0.150 * math.sin(a), F + 0.155) for a in np.linspace(0, 2 * PI, 40)], 0.007, iron, "Stool ring", res=3)


# ---------------------------------------------------------------- the safe, its door left ajar on the last night
def safe(x, y, z, turn):
    w, d, h, t = 0.62, 0.56, 0.92, 0.075
    ps = [box(0, 0, 0.05, w, d, t, green_iron, 0.012, "Safe floor", 4), box(0, 0, 0.05 + h - t, w, d, t, green_iron, 0.012, "Safe roof", 4), box(0, d / 2 - t / 2, 0.06, w - 0.01, t, h - 0.02, green_iron, 0.010, "Safe back")]
    for q in (-1, 1):
        ps.append(box(q * (w / 2 - t / 2), 0, 0.06, t, d - 0.004, h - 0.02, green_iron, 0.010, "Safe side", 4))
        ps.append(box(q * (w / 2 - t - 0.008), -d / 2 + 0.055, 0.05 + t, 0.016, 0.05, h - 2 * t, steel, 0.003, "Safe step"))
    for zz in (0.05 + t, 0.05 + h - t - 0.016):
        ps.append(box(0, -d / 2 + 0.055, zz, w - 2 * t, 0.05, 0.016, steel, 0.003, "Safe step"))
    for sx in (-1, 1):
        for sy in (-1, 1):
            ps.append(lathe([(0.030, 0.0), (0.040, 0.006), (0.040, 0.030), (0.034, 0.052)], iron, "Safe foot", 24, loc=(sx * (w / 2 - 0.07), sy * (d / 2 - 0.07), 0)))
    ps.append(box(0, 0.04, 0.56, w - 2 * t, d - 0.2, 0.010, iron, 0.002, "Safe shelf"))
    ps.append(box(0, d / 2 - t - 0.002, 0.13, w - 2 * t, 0.004, h - 2 * t, manila, 0, "Safe lining"))
    group("Safe", (x, y, z), turn, ps)
    f = lambda px, py: Matrix.Rotation(turn, 3, "Z") @ Vector((px, py, 0)) + Vector((x, y, z))
    for px, py, r, hh, s in ((-0.10, 0.02, 0.080, 0.21, 5), (0.09, 0.06, 0.074, 0.19, 6), (0.03, -0.08, 0.068, 0.17, 7)):
        p = f(px, py)
        coinbag(p.x, p.y, z + 0.125, r, hh, s, (0.1 * (s - 6), -0.12), turn + PI / 2 + 0.4 * (s - 6))
    qs = [box(-0.06, 0.03, 0.570, 0.24, 0.17, 0.085, crackle, 0.006, "Cash box", 3), box(-0.06, 0.03, 0.622, 0.244, 0.174, 0.003, steel, 0.001, "Cash box seam"), tube([(-0.09, 0.03, 0.655), (-0.09, 0.03, 0.672), (-0.03, 0.03, 0.672), (-0.03, 0.03, 0.655)], 0.004, steel, "Cash box handle", res=3)]
    qs += [box(0.14, 0.04, 0.570 + k * 0.013, 0.12, 0.17 - 0.01 * (k % 2), 0.012, manila if k % 3 else paper, 0.002, "Papers", rot=(0, 0, 0.05 * math.sin(k * 3))) for k in range(5)]
    group("Safe things", (x, y, z), turn, qs)
    # the door, modelled shut in its own frame, then hung open
    dw, dh = w - 0.03, h - 0.03
    ds = [box(dw / 2, -0.036, 0.0, dw, 0.072, dh, green_iron, 0.012, "Safe door", 4), box(dw / 2, 0.012, 0.075, dw - 0.15, 0.030, dh - 0.15, steel, 0.004, "Safe plug"), box(dw / 2, 0.036, 0.095, dw - 0.19, 0.022, dh - 0.19, green_iron, 0.004, "Safe plug"),
          box(dw / 2, 0.0485, 0.16, dw - 0.28, 0.003, dh - 0.32, steel, 0.001, "Bolt cover")]
    for sx in (-1, 1):
        for zz in (0.17, dh - 0.17):
            ds.append(screw(dw / 2 + sx * (dw / 2 - 0.155), 0.050, zz, "+y", steel, 0.007))
    for zz in (0.18, 0.36, dh - 0.36, dh - 0.18):            # bolts, thrown, so it cannot quite close
        ds.append(lathe([(0.013, 0), (0.013, 0.030), (0.011, 0.033), (0.0001, 0.034)], steel, "Bolt", 20, loc=(dw - 0.095, 0.022, zz), rot=(0, PI / 2, 0)))
    for inset, th in ((0.040, 0.0035), (0.052, 0.0012)):     # gold lines, by hand
        for sx in (-1, 1):
            ds.append(box(dw / 2 + sx * (dw / 2 - inset), -0.0725, inset, th, 0.0008, dh - 2 * inset, gilt, 0, "Gold line"))
        for zz in (inset, dh - inset):
            ds.append(box(dw / 2, -0.0725, zz, dw - 2 * inset, 0.0008, th, gilt, 0, "Gold line"))
    ds.append(box(dw / 2, -0.0735, dh - 0.20, 0.215, 0.004, 0.092, brass, 0.0015, "Maker's plate"))
    ds.append(panel(dw / 2, -0.0762, dh - 0.198, 0.209, 0.088, art("safe", rough=0.35, metal=0.6), name="Maker's name"))
    dx, dz, n = dw / 2 - 0.02, dh / 2 + 0.045, 40
    ds.append(lathe([(0.050, 0), (0.050, 0.004), (0.046, 0.010), (0.021, 0.012), (0.020, 0.024), (0.017, 0.029), (0.0001, 0.030)], steel, "Combination", 48, loc=(dx, -0.072, dz), rot=(PI / 2, 0, 0)))
    rr = (0.0235, 0.0455)
    o = mesh([(r * math.cos(2 * PI * k / n), 0, r * math.sin(2 * PI * k / n)) for r in rr for k in range(n)], [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)], art("dial", rough=0.3), "Dial", loc=(dx, -0.0838, dz), rot=(0, 0.7, 0))
    ds.append(own(o, [(0.5 + 0.5 * r / 0.0455 * math.cos(2 * PI * k / n), 0.5 + 0.5 * r / 0.0455 * math.sin(2 * PI * k / n)) for r in rr for k in range(n)]))
    ds.append(lathe([(0.030, 0), (0.026, 0.008), (0.015, 0.016), (0.018, 0.040), (0.014, 0.050), (0.0001, 0.052)], brass, "Handle hub", 30, loc=(dx, -0.072, dz - 0.17), rot=(PI / 2, 0, 0)))
    for k in range(3):
        c, s = math.cos(0.35 + k * 2 * PI / 3), math.sin(0.35 + k * 2 * PI / 3)
        ds.append(tube([(dx + 0.012 * c, -0.105, dz - 0.17 + 0.012 * s), (dx + 0.075 * c, -0.108, dz - 0.17 + 0.075 * s)], 0.0065, brass, "Handle spoke", res=4))
        ds.append(lathe([(0.0001, -0.011), (0.007, -0.009), (0.0105, 0.0), (0.007, 0.009), (0.0001, 0.011)], brass, "Handle ball", 16, loc=(dx + 0.080 * c, -0.108, dz - 0.17 + 0.080 * s)))
    for zz in (0.11, dh - 0.21):
        ds.append(lathe([(0.0001, 0), (0.010, 0.002), (0.017, 0.012), (0.017, 0.098), (0.010, 0.108), (0.0001, 0.112)], iron, "Safe hinge", 20, loc=(-0.004, -0.076, zz)))
    ajar = -0.62
    p = f(-w / 2 + 0.015, -d / 2 - 0.002)
    g = put(None, "Safe door", (p.x, p.y, z + 0.065), (0, 0, turn + ajar))
    for o in ds:
        o.parent = g
    along = Matrix.Rotation(turn + ajar, 3, "Z") @ Vector((dw, 0, 0))
    door("safe", [g], (p.x, p.y, z + 0.065), -72, (along.x, along.y), "safe", "Safe", None, "door.office", 0.5)


safe(-7.47, 6.84, F, PI / 2)
box(-7.52, 6.74, F + 0.971, 0.30, 0.20, 0.055, manila, 0.004, "Shoe box", rot=(0, 0, 0.08))   # on top: what never got put away
box(-7.52, 6.74, F + 1.015, 0.306, 0.206, 0.018, manila, 0.003, "Shoe box lid", rot=(0, 0, 0.10))
ticket_roll(-7.27, 6.99, F + 0.971, 0.074, 0, 2.0)
ticket_roll(-7.265, 6.985, F + 1.0215, 0.062, 0, 0.6)

# ---------------------------------------------------------------- the ticket cupboard and the board of nails above it
KY, KW, KD, KH = 9.72, 0.98, 0.49, 0.86
KX_ = W0 + KD / 2 + 0.004
box(KX_ - 0.01, KY, F + 0.07, KD - 0.03, KW - 0.05, KH - 0.095, oak, 0.004, "Ticket cupboard")
box(KX_ - 0.02, KY, F, KD - 0.07, KW - 0.09, 0.075, iron, 0.004, "Cupboard foot")
top_m = mat("Cupboard top", "own_office_cashtop", 1.0, (0.095, 0.054, 0.030), (0.0, 1.0), normal=0.8, coat=0.12, dirt=0.25, stain=0.0)
box(KX_, KY, F + KH - 0.030, KD, KW, 0.0296, oak, 0.004, "Cupboard edge", 3)
panel(KX_, KY, F + KH + 0.0002, KW - 0.004, KD - 0.004, top_m, "up", "Cupboard top", yaw=PI / 2)
fx_ = KX_ + KD / 2 - 0.025
for r in range(3):
    for c in range(4):
        y, z, w_, h_ = KY - 0.3375 + c * 0.225, F + 0.105 + r * 0.232, 0.213, 0.220
        box(fx_ + 0.006, y, z, 0.018, w_, h_, oak, 0.005, "Ticket drawer")
        box(fx_ + 0.0165, y, z + 0.125, 0.003, 0.085, 0.045, brass, 0.001, "Label holder")
        box(fx_ + 0.0186, y, z + 0.131, 0.0006, 0.074, 0.033, paper if (r * 4 + c) % 5 else manila, 0, "Drawer label")
        lathe([(0.0001, 0.020), (0.008, 0.019), (0.0105, 0.014), (0.0065, 0.007), (0.009, 0)], brass, "Drawer knob", 16, loc=(fx_ + 0.015, y, z + 0.075), rot=(0, PI / 2, 0))

BZ, BW, BH = F + 1.145, 0.92, 0.41
board_m = mat("Nail board", "own_office_nailboard", 1.0, None, (0.0, 1.0), normal=0.8, coat=0.08, dirt=0.35, stain=0.0)
box(W0 + 0.012, KY, BZ, 0.020, BW, BH, green_iron, 0.003, "Nail board edge")
panel(W0 + 0.0224, KY, BZ, BW - 0.002, BH - 0.002, board_m, "+x", "Nail board")
for q in (-1, 1):
    for zz in (0.035, BH - 0.035):
        screw(W0 + 0.0224, KY + q * (BW / 2 - 0.022), BZ + zz, "+x", steel, 0.006)


def nail_at(i):
    """Where nail i (1..24) leaves the board: along, up."""
    k = i - 1
    return KY - BW / 2 + BW * (0.06 + (k % 12) * 0.08), BZ + BH * (1 - (0.27 if k < 12 else 0.70))


for i in range(1, 25):
    y, z = nail_at(i)
    dz, dy = rng.uniform(0.003, 0.009), rng.uniform(-0.002, 0.002)
    tube([(W0 + 0.018, y, z), (W0 + 0.060, y + dy, z + dz)], 0.0014, steel, "Nail", res=2)
    lathe([(0.0001, 0.0009), (0.0036, 0.0006), (0.0036, -0.0004)], steel, "Nail head", 10, loc=(W0 + 0.0602, y + dy, z + dz), rot=(0, PI / 2, 0))


def hung_pass(i, front, strap, drop=0.185, swing=0.0, wet=False):
    """A pass on its lanyard, wound twice round the nail. Local x runs along the wall, -y into the room."""
    ps = []
    for k in range(2):                                       # two loops, four straps
        s = 0.010 + 0.007 * k
        lift, y0 = 0.0024 + 0.0014 * k, -0.004 - 0.0085 * k
        for q in (-1, 1):
            path = smoothpath([(0, y0, lift + 0.0002), (q * 0.004, y0, lift - 0.001), (q * s * 0.8, y0 - 0.001, -0.022), (q * s * 1.3, y0 - 0.0015 * q, -drop * 0.45), (q * s * 0.75, y0, -drop * 0.80), (q * 0.0035, -0.0085, -drop + 0.004)], 7)
            sides = []
            for t in np.linspace(0, 1, len(path)):           # over the nail the strap lies along it; below, it turns to face the room
                e = min(1, t * 5)
                sides.append(tuple(Vector((0.05 + 0.95 * e * abs(math.cos(t * 1.4 * q + k * 0.7)), -(1 - e) - 0.40 * e * math.sin(t * 2.4 * q + k), 0)).normalized()))
            ps.append(ribbon(path, sides, 0.0095, strap, "Lanyard", None, 0.0011))
    ps.append(box(0, -0.0085, -drop - 0.010, 0.013, 0.007, 0.016, steel, 0.002, "Crimp"))
    ps.append(lathe([(0.003, -0.003), (0.0045, 0), (0.0045, 0.004), (0.0035, 0.009), (0.0001, 0.010)], steel, "Swivel", 14, loc=(0, -0.0085, -drop - 0.019)))
    ps.append(tube([(0.006 * math.sin(a), -0.0085, -drop - 0.030 - 0.0102 * math.cos(a)) for a in np.linspace(PI, 2.9 * PI, 20)], 0.0014, steel, "Clip", res=2))
    top = -drop - 0.040
    ps.append(ribbon([(0, -0.0110, top + 0.002), (0, -0.0095, top + 0.0035), (0, -0.0080, top + 0.002), (0, -0.0080, top - 0.012)], (1, 0, 0), 0.010, case_glass, "Clip strap", None, 0.0006))
    low = top - 0.0835 + 0.001
    for o in card_shape(0.054, 0.0835, 0.0035, 0.0012, art(front, rough=0.28, coat=0.3), art("pass_back", rough=0.35), strap):
        o.location = (0, -0.0095, low)
        ps.append(o)
    if wet:                                                  # not quite dry, two hours on
        for dx, dz, r in ((0.0195, 0.0002, 0.0021), (-0.012, 0.0162, 0.0011), (0.006, 0.0085, 0.0014), (0.0140, 0.0290, 0.0009), (-0.019, 0.0062, 0.0010), (0.0215, 0.0145, 0.0012)):
            v, f = ball((0, 0, 0), r, 6, 10, 1.25)
            ps.append(mesh([(a, b * 0.5, c_) for a, b, c_ in v], f, water, "Drop", 180, loc=(dx, -0.0104, low + dz)))
    y, z = nail_at(i)
    at = (W0 + 0.036, y, z + 0.004)
    e = put(None, "Pass", at, (0, swing, PI / 2))
    for o in ps:
        o.parent = e
    return [e], at


for i, n, d, s in ((6, "pass6", 0.150, 0.03), (11, "pass11", 0.165, -0.02), (17, "pass17", 0.150, 0.015)):
    hung_pass(i, n, webgrey, d, s)
objs, pin = hung_pass(24, "pass24", webbing, 0.150, -0.012, True)
node("pass24", objs, pin)
use("pass24", (pin[0] + 0.01, pin[1], pin[2] - 0.15), (0.09, 0.09, 0.30), "Blue pass, 24", 1.6, "handover", "pass24", True)
# a brass strip lamp over the board, so a number can be read at midnight
LB = BZ + BH + 0.075
for q in (-1, 1):
    tube(smoothpath([(W0 + 0.004, KY + 0.09 + q * 0.06, LB - 0.030), (W0 + 0.060, KY + 0.09 + q * 0.06, LB + 0.010), (W0 + 0.135, KY + 0.09 + q * 0.06, LB + 0.016)], 5), 0.0042, brass, "Board lamp arm", res=3)
box(W0 + 0.004, KY + 0.09, LB - 0.055, 0.008, 0.19, 0.045, brass, 0.003, "Board lamp plate", 3)
arc = np.linspace(-0.25, PI + 0.25, 13)
grid([[(W0 + 0.150 + 0.021 * math.cos(a), y, LB + 0.002 + 0.021 * math.sin(a)) for a in arc] for y in (KY + 0.09 + 0.17, KY + 0.09 - 0.17)], brass, "Board lamp shade", thick=0.0010)
for q in (-1, 1):
    lathe([(0.0001, 0), (0.0215, 0), (0.0215, 0.002), (0.0001, 0.002)], brass, "Board lamp end", 20, loc=(W0 + 0.150, KY + 0.09 + q * 0.170, LB + 0.002), rot=(PI / 2, 0, 0))
tube([(W0 + 0.150, KY + 0.09 - 0.155, LB + 0.002), (W0 + 0.150, KY + 0.09 + 0.155, LB + 0.002)], 0.0105, bulb, "Board lamp tube", res=4)
light("area", (W0 + 0.152, KY + 0.09, LB - 0.016), 2450, 8.0, "lit", 0.30, aim=(W0 + 0.05, KY + 0.12, F + KH), size_y=0.03)
use("nails", (W0 + 0.04, KY - 0.08, BZ + 0.22), (0.1, 0.70, 0.36), "Numbered nails")
RX, RY = W0 + 0.004 + 0.133 * KD, KY - KW / 2 + 0.913 * KW   # the wet ring is in the wood (art_offices.cashtop); these are the beads still standing on it
for a, r, s in ((0.3, 0.0265, 0.0030), (1.1, 0.0268, 0.0024), (2.5, 0.0262, 0.0019), (3.9, 0.027, 0.0026), (5.2, 0.026, 0.0021), (0, 0.004, 0.0034), (2.0, 0.043, 0.0016), (0.9, 0.055, 0.0020)):
    v, f = ball((0, 0, 0), s, 6, 12, 1)
    mesh([(p[0], p[1] * 1.15, max(0, p[2]) * 0.42) for p in v], f, water, "Bead", 180, loc=(RX + r * math.cos(a), RY + r * math.sin(a), F + KH + 0.0004))
use("wetring", (RX + 0.03, RY, F + KH + 0.02), (0.14, 0.14, 0.07), "Cupboard top")


def pinned(img, x, y, z, w, h, face, tilt=0.0, curl=0.012, pins=1):
    """Paper held by drawing pins at the top, its foot lifting."""
    P = [[(w * (i / 5 - 0.5), -0.0015 - curl * (1 - j / 7) ** 2 * (0.4 + 0.6 * i / 5), -h + h * j / 7) for i in range(6)] for j in range(8)]
    ps = [grid(P, art(img, rough=0.85), "Pinned " + img, (0, 0, 1, 1), 0.0002)]
    ps += [lathe([(0.005, 0.0), (0.003, 0.004), (0.0045, 0.009), (0.0001, 0.010)], (till_m, webbing, brass)[k % 3], "Pin", 14, loc=((k - (pins - 1) / 2) * w * 0.8, -0.001, -0.012), rot=(PI / 2, 0, 0)) for k in range(pins)]
    group("Pinned", (x, y, z), (0, tilt, TURN[face]), ps)


pinned("note_keys", W0 + 0.004, KY - 0.60, BZ + 0.36, 0.15, 0.107, "+x", -0.03, 0.010)
for k in range(3):                                           # on the cupboard: empty coin trays and a dish of rubber bands
    e = group("Coin tray", (-7.50, KY - 0.24, F + KH + 0.001 + k * 0.021), 0.03 * k, [box(0, 0, 0, 0.30, 0.36, 0.004, oak, 0.001, "Coin tray")] + [box(q * 0.146, 0, 0, 0.008, 0.36, 0.020, oak, 0.002, "Coin tray rim") for q in (-1, 1)] + [box(0, q * 0.176, 0, 0.30, 0.008, 0.020, oak, 0.002, "Coin tray rim") for q in (-1, 1)])
lathe([(0.0001, 0.003), (0.030, 0.003), (0.046, 0.020), (0.049, 0.021), (0.034, 0.0), (0.0001, 0)], white_in, "Dish", 32, loc=(-7.44, KY + 0.12, F + KH + 0.0006))
for k in range(9):
    a, r = rng.uniform(0, 6), rng.uniform(0.010, 0.018)
    ox, oy = rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012)
    tube([(-7.44 + ox + r * math.cos(t), KY + 0.12 + oy + r * 0.7 * math.sin(t + a), F + KH + 0.0055 + 0.0016 * k + 0.003 * math.sin(2 * t + a)) for t in np.linspace(0, 2 * PI, 20)], 0.0009, (hide, stalk, till_m)[k % 3], "Rubber band", closed=True, res=1)


# ---------------------------------------------------------------- a wall clock, four minutes slow
def wall_clock(x, y, z, face, hh, mm, r=0.155):
    q = (PI / 2, 0, 0)
    ps = [lathe([(r * 1.10, 0.0), (r * 1.13, 0.014), (r * 1.10, 0.038), (r * 1.03, 0.050), (r * 0.985, 0.046), (r * 0.97, 0.034)], ebony, "Clock case", 64, rot=q),
          lathe([(r * 0.985, 0.047), (r * 0.975, 0.0505), (r * 0.962, 0.046)], brass, "Clock bezel", 64, rot=q), disc(r * 0.975, art("clock", rough=0.6), n=64, loc=(0, -0.030, 0)),
          lathe([(r * 0.965, 0.0425), (r * 0.6, 0.0475), (0.0001, 0.049)], pic_glass, "Clock glass", 48, rot=q)]
    ps.append(lathe([(0.006, 0), (0.005, 0.003), (0.0001, 0.004)], brass, "Clock pin", 14, loc=(0, -0.0355, 0), rot=q))
    e = group("Clock", (x, y, z), TURN[face], ps)
    for nm, a, long, w, yy in (("clock.hour", (hh % 12 + mm / 60) * 30, 0.50, 0.0085, -0.0325), ("clock.minute", mm * 6, 0.78, 0.0058, -0.0350)):
        h_ = mesh([(-w * 0.6, 0, -r * 0.14), (w * 0.6, 0, -r * 0.14), (w, 0, r * long * 0.7), (0, 0, r * long), (-w, 0, r * long * 0.7)], [(0, 1, 2, 3, 4)], plastic, nm, loc=(0, yy, 0), rot=(0, math.radians(a), 0))
        h_.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0012
        h_.parent = e
        node(nm, [h_], (x, y, z))


wall_clock(W0 + 0.002, KY - 0.05, F + 2.02, "+x", 11, 4)
use("clock", (W0 + 0.05, KY - 0.05, F + 2.02), (0.14, 0.36, 0.36), "Wall clock", 2.4)
sound("clock", (W0 + 0.05, KY, F + 2.0), "clock", 0.3)

# ---------------------------------------------------------------- north wall: staff pigeonholes
GX, GZ, GW, GH, GD = -6.42, F + 1.02, 1.04, 0.92, 0.29
ch = (GH - 0.03) / 4
box(GX, CN - GD / 2 - 0.004, GZ, GW, GD, 0.016, oak, 0.003, "Pigeonhole floor")
box(GX, CN - GD / 2 - 0.004, GZ + GH - 0.016, GW + 0.04, GD + 0.02, 0.022, oak, 0.005, "Pigeonhole top")
box(GX, CN - 0.008, GZ, GW, 0.008, GH, oak, 0, "Pigeonhole back")
for i in range(5):
    box(GX - GW / 2 + 0.008 + i * (GW - 0.016) / 4, CN - GD / 2 - 0.004, GZ + 0.004, 0.013 if 0 < i < 4 else 0.018, GD - 0.004, GH - 0.01, oak, 0.003, "Pigeonhole side")
for j in range(1, 4):
    box(GX, CN - GD / 2 - 0.002, GZ + j * ch + 0.006, GW - 0.02, GD - 0.012, 0.011, oak, 0.002, "Pigeonhole shelf")
FY = CN - GD - 0.004


def hole(k):
    """Floor centre of pigeonhole k, counted as the labels read."""
    return GX - GW / 2 + 0.008 + (k % 4 + 0.5) * (GW - 0.016) / 4, GZ + (3 - k // 4) * ch + (0.0172 if k // 4 < 3 else 0.0162)


for k in range(16):
    x, z = hole(k)
    if k in (9, 11, 15):
        continue
    crop(panel(x, FY - 0.0022, z - 0.0225, 0.085, 0.0215, art("labels", rough=0.8), name="Name"), k % 4 * 0.25 + 0.012, 1 - (k // 4 + 1) * 0.25 + 0.06, k % 4 * 0.25 + 0.238, 1 - k // 4 * 0.25 - 0.06)
    box(x, FY + 0.0002, z - 0.0240, 0.092, 0.004, 0.0245, brass, 0.0008, "Name holder")


def leaning(k, m_, w, h, tilt=0.0, back=0.10, name="Envelope", lean=0.35):
    x, z = hole(k)
    P = [[(w * (i / 3 - 0.5), 0.004 * math.sin(i * 1.1), h * j / 3) for i in range(4)] for j in range(4)]
    return grid(P, m_, name, (0, 0, 1, 1), 0.0025, loc=(x, FY + back, z + 0.001), rot=(-lean, tilt, 0))


leaning(2, art("pay_maya", rough=0.85), 0.185, 0.085, 0.0, 0.05, "Pay envelope", 0.42)      # the two nobody came for
leaning(3, art("pay_denny", rough=0.85), 0.185, 0.085, 0.03, 0.10, "Pay envelope", 0.5)
use("pay", (hole(2)[0], FY + 0.05, hole(2)[1] + 0.06), (0.22, 0.2, 0.16), "Pay envelopes")
for k, n in ((0, 5), (4, 3), (12, 9), (13, 6), (7, 2), (1, 1)):   # papers
    x, z = hole(k)
    for j in range(n):
        box(x + rng.uniform(-0.012, 0.012), FY + 0.145 + rng.uniform(-0.02, 0.01), z + j * 0.0042, rng.uniform(0.15, 0.20), 0.21, 0.004, (paper, paper, manila)[j % 3], 0.0006, "Papers", rot=(0, 0, rng.uniform(-0.09, 0.09)))
x, z = hole(10)                                              # lost and found: one child's mitten, dark glasses with an arm gone
v, f = ball((0, 0, 0), 0.036, 8, 14, 1.0)
mesh([(a, b * 1.45, max(-0.012, c * 0.42)) for a, b, c in v], f, till_m, "Mitten", 180, loc=(x - 0.04, FY + 0.09, z + 0.013), rot=(0, 0, 0.4))
v, f = ball((0, 0, 0), 0.013, 6, 10, 1.0)
mesh([(a, b * 2.0, max(-0.010, c)) for a, b, c in v], f, till_m, "Mitten", 180, loc=(x - 0.005, FY + 0.080, z + 0.011), rot=(0, 0, -0.7))
lathe([(0.030, 0), (0.033, 0.004), (0.033, 0.026), (0.030, 0.030)], webgrey, "Mitten cuff", 20, loc=(x - 0.062, FY + 0.137, z + 0.014), rot=(PI / 2, 0, 0.4), scale=(1, 0.42, 1))
for q in (-1, 1):
    lathe([(0.0195, -0.0018), (0.022, 0), (0.0195, 0.0018)], plastic, "Glasses", 24, loc=(x + 0.045 + q * 0.024, FY + 0.10, z + 0.022), rot=(PI / 2 - 0.3, 0, 0))
    lathe([(0.0001, 0), (0.0195, 0)], rubber, "Lens", 24, loc=(x + 0.045 + q * 0.024, FY + 0.10, z + 0.022), rot=(PI / 2 - 0.3, 0, 0))
tube([(x + 0.091, FY + 0.10, z + 0.030), (x + 0.090, FY + 0.20, z + 0.018)], 0.0022, plastic, "Glasses arm", res=2)
x, z = hole(6)                                               # an usher's torch
lathe([(0.0001, 0), (0.014, 0.001), (0.015, 0.006), (0.0145, 0.10), (0.0205, 0.125), (0.0215, 0.150), (0.0195, 0.152), (0.0001, 0.146)], steel, "Torch", 26, loc=(x - 0.075, FY + 0.09, z + 0.0215), rot=(PI / 2, 0, PI / 2 + 0.25))
x, z = hole(8)
ticket_roll(x - 0.03, FY + 0.11, z, 0.055, 0, 0.4)
grid([[(0.095 * i, 0.012 * j * j * 0.25, 0.059 * j) for i in (-1, 0, 1)] for j in range(3)], art("note_pay", rough=0.85), "Pay note", (0, 0, 1, 1), 0.0003, loc=(GX - 0.05, FY + 0.05, GZ + GH + 0.007), rot=(-0.20, 0, 0.06))
box(GX - 0.05, FY + 0.115, GZ + GH + 0.006, 0.12, 0.05, 0.075, manila, 0.003, "Card box", rot=(0, 0, 0.06))
place("cardboard_box_01", (-6.70, CN - 0.36, F + 0.01), 1.62, 1.0, wet=0)      # boxes for the move, one still open
place("cardboard_box_01", (-6.18, CN - 0.32, F + 0.01), 0.08, 0.92, wet=0)
place("cardboard_box_01", (-6.66, CN - 0.32, F + 0.355), 0.12, 0.86, wet=0)
place("wooden_broom", (-5.03, CN - 0.12, F + 0.125), 0.1, 1.0, wet=0)

# ---------------------------------------------------------------- south wall: calendar, notice, fuse box, a steel shelf of old account books
pinned("calendar", -6.35, CS + 0.004, F + 1.86, 0.30, 0.433, "+y", 0.01, 0.010)
pinned("note_cash", -5.95, CS + 0.004, F + 1.74, 0.21, 0.27, "+y", -0.02, 0.018, 2)
box(-5.18, CS + 0.055, F + 1.42, 0.30, 0.10, 0.40, green_iron, 0.006, "Fuse box", 3)
box(-5.18, CS + 0.109, F + 1.435, 0.275, 0.010, 0.37, green_iron, 0.004, "Fuse box door")
lathe([(0.0001, 0.012), (0.009, 0.011), (0.010, 0)], brass, "Fuse box catch", 14, loc=(-5.06, CS + 0.114, F + 1.62), rot=(-PI / 2, 0, 0))
for q in (-0.07, 0.02, 0.08):
    tube([(-5.18 + q, CS + 0.03, F + 1.81), (-5.18 + q, CS + 0.03, H - 0.05)], 0.0105, green_iron, "Conduit", res=3)
    for zz in (1.95, 2.45):
        box(-5.18 + q, CS + 0.022, F + zz, 0.034, 0.024, 0.014, iron, 0.003, "Saddle")
for zz in (0.10, 0.44, 0.78):
    box(-6.05, CS + 0.165, F + zz, 1.00, 0.30, 0.018, cabinet, 0.003, "Steel shelf")
for sx in (-1, 1):
    for sy in (0.022, 0.308):
        box(-6.05 + sx * 0.50, CS + sy + 0.01, F, 0.030, 0.030, 0.82, cabinet, 0.003, "Shelf post")


def book(x, y, z, w, h, d, m_, lean=0.0, turn=0.0):
    """An account book on end: boards, a round spine toward -y, the page block set back."""
    ps = [box(0, d / 2, 0.004, w - 0.007, d - 0.012, h - 0.009, paper, 0, "Pages")]
    for q in (-1, 1):
        ps.append(box(q * (w / 2 - 0.0018), d / 2 - 0.001, 0, 0.0036, d - 0.004, h, m_, 0, "Board"))
    band = lambda z0, z1, out, a0, m2, nm: mesh([((w / 2 + out) * math.cos(a), 0.004 - (0.0077 + out) * math.sin(a), zz) for zz in (z0, z1) for a in np.linspace(a0, PI - a0, 9)], [(i, 9 + i, 10 + i, i + 1) for i in range(8)], m2, nm, 180)
    ps.append(band(0, h, -0.0002, 0, m_, "Spine"))
    if w > 0.022:
        ps.append(band(h * 0.66, h * 0.82, 0.0003, 0.35, hide if m_ is not bookcloth[0] else manila, "Spine label"))
        for t in (0.12, 0.62, 0.86):
            ps.append(band(h * t, h * t + 0.0016, 0.0004, 0.05, gilt, "Spine line"))
    return group("Book", (x, y, z), (0, lean, turn), ps)


def books(x0, x1, y, z, seed, turn=PI, tall=(0.24, 0.31), fill=0.86):
    """A run of them along x with gaps, a few leaning on the last."""
    g = random.Random(seed)
    x = x0
    s = -1 if turn == PI else 1
    while x < x1 - 0.05:
        w, h, d = g.uniform(0.018, 0.05), g.uniform(*tall), g.uniform(0.17, 0.21)
        if g.random() >= fill:
            x += g.uniform(0.03, 0.10)
            continue
        lean = g.choice((0.14, 0.20)) if g.random() < 0.13 and x > x0 + 0.05 and x + w + 0.08 < x1 else 0.0
        # leaning: the top rests on the neighbour at left, the foot slides out to the right
        off = h * math.sin(lean)
        book(x + off + w / 2, y, z + math.sin(lean) * w / 2, w, h, d, g.choice(bookcloth), -lean * 1.0 if s > 0 else lean, turn)
        x += off + w * math.cos(lean) + 0.001


books(-6.52, -5.60, CS + 0.275, F + 0.118, 3)
books(-6.52, -5.75, CS + 0.275, F + 0.458, 4)
for k in range(7):
    box(-6.30 + 0.004 * math.sin(k * 2.3), CS + 0.16, F + 0.798 + k * 0.0125, 0.24, 0.21, 0.012, (manila, paper, manila)[k % 3], 0.001, "Folders", rot=(0, 0, 0.06 * math.sin(k * 1.9)))
place("vintage_stapler", (-5.80, CS + 0.17, F + 0.806), 2.6, 1.0, only=("vintage_stapler_top", "vintage_stapler_base", "vintage_stapler_staples"), wet=0.1)
use("stapler", (-5.80, CS + 0.17, F + 0.84), (0.26, 0.2, 0.14), "Stapler")
lathe([(0.0001, 0.0), (0.105, 0.0), (0.110, 0.004), (0.140, 0.300), (0.145, 0.303), (0.140, 0.307), (0.136, 0.302), (0.106, 0.010), (0.0001, 0.008)], cabinet, "Waste bin", 40, loc=(-6.86, 9.25, F))
for k in range(8):
    v, f = ball((0, 0, 0), rng.uniform(0.026, 0.036), 5, 7)
    mesh([tuple(c + rng.uniform(-0.007, 0.007) for c in p) for p in v], f, (paper, paper, stock)[k % 3], "Crumpled", 25, loc=(-6.86 + rng.uniform(-0.06, 0.06), 9.25 + rng.uniform(-0.06, 0.06), F + 0.18 + 0.012 * k))
# hooks by the door: a wooden hanger with nothing on it, and one empty coin bag
box(E0 - 0.012, 9.86, F + 1.70, 0.022, 0.62, 0.075, oak, 0.006, "Hook rail")
for k in range(4):
    y = 9.86 - 0.225 + k * 0.15
    tube([(E0 - 0.022, y, F + 1.755), (E0 - 0.055, y, F + 1.752), (E0 - 0.082, y, F + 1.775), (E0 - 0.086, y, F + 1.792)], 0.005, brass, "Coat hook", res=3)
    tube([(E0 - 0.022, y, F + 1.725), (E0 - 0.045, y, F + 1.712), (E0 - 0.058, y, F + 1.728)], 0.0045, brass, "Coat hook", res=3)
bez([(E0 - 0.066, 9.785, F + 1.768), (E0 - 0.070, 9.776, F + 1.782), (E0 - 0.078, 9.772, F + 1.768), (E0 - 0.078, 9.785, F + 1.745), (E0 - 0.078, 9.785, F + 1.722)], 0.0016, steel, "Hanger hook", 1, 6)
disown(grid([[(E0 - 0.078 + 0.012 * math.cos(b), 9.785 + s * 0.21, F + 1.722 - 0.085 * abs(s) ** 1.3 + 0.008 * math.sin(b)) for b in np.linspace(2 * PI, 0, 9)] for s in np.linspace(-1, 1, 19)], oak, "Hanger"))
bez([(E0 - 0.080, 10.085, F + 1.770), (E0 - 0.072, 10.09, F + 1.60), (E0 - 0.068, 10.085, F + 1.375)], 0.0022, stalk, "Bag string", 1, 8)
coinbag(E0 - 0.068, 10.085, F + 1.215, 0.050, 0.21, 31, (0, 0), PI)

# ================================================================ THE HOUSE MANAGER'S OFFICE
quad([(W0, MS, F), (E0, MS, F), (E0, MN, F), (W0, MN, F)], boards)
quad([(W0, MS, H), (W0, MN, H), (E0, MN, H), (E0, MS, H)], ceiling, "Ceiling")
MY = 4.0
VY0, VY1, VZ0, VZ1 = 3.40, 4.50, 1.10, 2.50
wy = (VY0 + VY1) / 2
walls(W0, MN, W0, MS, "manager", [(MN - VY1, MN - VY0, VZ0, VZ1)])
walls(W0, MS, E0, MS, "manager")
walls(E0, MS, E0, MN, "manager", [(MY - 0.52 - MS, MY + 0.52 - MS, F, F + 2.13)])
walls(E0, MN, W0, MN, "manager")
inside_door(MY, ebony, boards)
switch(E0 - 0.003, MY - 0.74, F + 1.36, "-x", False)
RGX, RGY = -6.22, 3.95
box(RGX, RGY, F, 2.35, 3.0, 0.010, rug, 0.004, "Rug")
for q in (-1, 1):                                            # its fringe, combed by nobody
    bits = []
    for k in range(193):
        x = RGX - 1.16 + k * 0.012
        t = [(x, RGY + q * 1.498, F + 0.007), (x + 0.005, RGY + q * 1.498, F + 0.007), (x + rng.uniform(-0.01, 0.014), RGY + q * (1.545 + rng.uniform(-0.008, 0.008)), F + 0.0016)]
        bits.append((t, [(0, 1, 2) if q > 0 else (2, 1, 0)]))
    soup(bits, stalk, "Fringe")
window(VY0, VY1, VZ0, VZ1, (0.02, 0.05, 0.98, 0.95), ebony)
for q in (-1, 1):
    box(W0 + 0.014, wy + q * (0.55 + 0.045), VZ0 - 0.0, 0.030, 0.10, VZ1 - VZ0 + 0.10, ebony, 0.007, "Window casing")
box(W0 + 0.014, wy, VZ1, 0.030, 1.10 + 0.19, 0.10, ebony, 0.007, "Window casing")

# slatted blind, let down most of the way, one side hung up on its cord
BX_, n = W0 - 0.035, 41
box(BX_, wy, VZ1 - 0.045, 0.045, 1.07, 0.040, slat, 0.004, "Blind head", 3)
for k in range(n):
    z = VZ1 - 0.065 - k * 0.0285
    sl = 0.022 * max(0, (k - 30) / 11)                       # the crooked end
    a = 0.50 + 0.05 * math.sin(k * 1.3)
    P = []
    for i in range(13):
        y = wy - 0.525 + 1.05 * i / 12
        d = -0.026 * math.exp(-((y - wy - 0.22) / 0.06) ** 2) * {17: 1, 18: 0.5}.get(k, 0)   # somebody once looked out here
        P.append([(BX_ + (j / 3 - 0.5) * 0.026 * math.cos(a), y, z + sl * i / 12 + d - (j / 3 - 0.5) * 0.026 * math.sin(a) + 0.0016 * (1 - (2 * j / 3 - 1) ** 2)) for j in range(4)][::-1])
    grid(P, slat, "Slat", (0, 0, 1, 1), 0.0005)
box(BX_, wy, VZ1 - 0.065 - n * 0.0285 - 0.006 + 0.011, 0.026, 1.05, 0.012, slat, 0.003, "Blind foot", rot=(0.0215, 0, 0))
for q in (-0.36, 0.36):
    for x in (-0.013, 0.013):
        tube([(BX_ + x, wy + q, VZ1 - 0.05), (BX_ + x, wy + q, VZ1 - 0.065 - n * 0.0285 + 0.01)], 0.0009, stalk, "Blind tape", res=1)
bez([(BX_ + 0.02, wy + 0.49, VZ1 - 0.05), (BX_ + 0.028, wy + 0.492, 1.9), (BX_ + 0.026, wy + 0.49, 1.42)], 0.0011, stalk, "Blind cord", 1, 8)
lathe([(0.0001, 0.030), (0.003, 0.028), (0.007, 0.006), (0.005, 0.0), (0.0001, 0)], oak, "Cord pull", 14, loc=(BX_ + 0.026, wy + 0.49, 1.39))
use("blinds", (W0 - 0.02, wy, 1.8), (0.16, 1.1, 1.2), "Blinds", 2.0)
sound("rainwindow", (W0 - 0.1, wy, 1.8), "rain.window", 0.6)

# radiator under it
for k in range(12):
    y = wy - 0.385 + k * 0.07
    for x in (0.055, 0.105, 0.155):
        tube([(W0 + x, y, F + 0.13), (W0 + x, y, F + 0.70)], 0.0145, radiator_m, "Radiator", res=2)
    for zz in (0.115, 0.70):
        lathe([(0.0001, -0.031), (0.022, -0.029), (0.028, -0.010), (0.028, 0.010), (0.022, 0.029), (0.0001, 0.031)], radiator_m, "Radiator", 16, loc=(W0 + 0.105, y, F + zz), rot=(PI / 2, 0, 0), scale=(2.6, 1.0, 1.0))
    if k in (0, 11):
        for x in (0.065, 0.145):
            box(W0 + x, y, F, 0.024, 0.030, 0.10, radiator_m, 0.006, "Radiator foot")
tube([(W0 + 0.105, wy + 0.40, F + 0.115), (W0 + 0.105, wy + 0.50, F + 0.115), (W0 + 0.105, wy + 0.505, F + 0.10), (W0 + 0.105, wy + 0.505, F)], 0.011, brass, "Radiator pipe", res=3)
lathe([(0.0001, 0.05), (0.018, 0.047), (0.022, 0.035), (0.016, 0.026), (0.010, 0.02), (0.010, 0)], ebony, "Radiator valve", 20, loc=(W0 + 0.105, wy + 0.505, F + 0.125))
sound("radiator", (W0 + 0.1, wy, F + 0.4), "radiator.tick", 0.25)

# ---------------------------------------------------------------- the desk
QX, QY, QW, QD, QT = -6.62, 3.95, 1.72, 0.84, F + 0.785          # centre, length along y, depth along x, top. It stands on the rug.
R0 = F + 0.010
box(QX, QY, QT - 0.036, QD, QW, 0.036, burr, 0.010, "Desk top", 4)
box(QX, QY, QT - 0.052, QD - 0.03, QW - 0.03, 0.018, ebony, 0.005, "Desk moulding")
for q in (-1, 1):
    y = QY + q * (QW / 2 - 0.255)
    box(QX, y, R0 + 0.085, QD - 0.07, 0.43, QT - 0.05 - R0 - 0.085, walnut, 0.004, "Desk pedestal")
    box(QX, y, R0, QD - 0.045, 0.455, 0.09, ebony, 0.010, "Desk plinth", 3)
    for z0, hh in ((0.115, 0.27), (0.40, 0.155), (0.57, 0.135)):     # drawers, sitter's side
        box(QX - QD / 2 + 0.030, y, R0 + z0, 0.020, 0.385, hh, burr, 0.005, "Desk drawer")
        for p in (-0.07, 0.07):
            tube([(QX - QD / 2 + 0.020, y + p - 0.022, R0 + z0 + hh / 2), (QX - QD / 2 - 0.002, y + p - 0.018, R0 + z0 + hh / 2 - 0.012), (QX - QD / 2 - 0.002, y + p + 0.018, R0 + z0 + hh / 2 - 0.012), (QX - QD / 2 + 0.020, y + p + 0.022, R0 + z0 + hh / 2)], 0.0035, brass, "Desk pull", res=2)
    box(QX + QD / 2 - 0.030, y, R0 + 0.13, 0.014, 0.33, 0.53, burr, 0.007, "Desk panel")     # visitor's side
    for zz in (0.118, 0.660):
        box(QX + QD / 2 - 0.028, y, R0 + zz, 0.018, 0.36, 0.012, ebony, 0.004, "Bead")
    for p in (-0.174, 0.174):
        box(QX + QD / 2 - 0.028, y + p, R0 + 0.118, 0.018, 0.012, 0.554, ebony, 0.004, "Bead")
box(QX + QD / 2 - 0.055, QY, R0 + 0.10, 0.020, QW - 0.90, 0.63, walnut, 0.003, "Desk front")
for k in range(3):
    box(QX + QD / 2 - 0.040, QY - 0.275 + k * 0.275, R0 + 0.15, 0.012, 0.215, 0.50, burr, 0.006, "Desk panel")
box(QX - QD / 2 + 0.035, QY, R0 + 0.62, 0.020, QW - 0.94, 0.10, burr, 0.005, "Kneehole drawer")
box(QX, QY, QT, QD - 0.13, QW - 0.16, 0.0012, bookcloth[1], 0, "Desk leather")            # with a tooled line
for q in (-1, 1):
    box(QX, QY + q * (QW - 0.19) / 2, QT + 0.0012, QD - 0.16, 0.004, 0.0003, gilt, 0, "Tooling")
    box(QX + q * (QD - 0.16) / 2, QY, QT + 0.0012, 0.004, QW - 0.19, 0.0003, gilt, 0, "Tooling")
T = QT + 0.0016
BLX, BLY = QX - 0.150, QY - 0.03                             # the green blotter, square to the sitter's side
panel(BLX, BLY, T + 0.0042, 0.60, 0.36, art("blotter", rough=0.95), "up", "Blotter", yaw=-PI / 2)
box(BLX, BLY, T, 0.364, 0.604, 0.0040, hide, 0.001, "Blotter board")
for q in (-1, 1):
    box(BLX, BLY + q * 0.283, T + 0.0005, 0.370, 0.050, 0.0056, hide, 0.0018, "Blotter bar")


# ---------------------------------------------------------------- the payroll book, turned round to face the door
def ledger(x, y, z, turn):
    """An account book open near its middle. Local x across the spread, y up the page."""
    W_, H_, ps = 0.212, 0.308, []
    for q in (-1, 1):                                        # boards: cloth sides, leather corners, a leather spine
        ps.append(box(q * (W_ / 2 + 0.013), 0, 0, W_ + 0.012, H_ + 0.016, 0.0036, bookcloth[2], 0.0012, "Cover"))
        ps.append(box(q * 0.028, 0, -0.0002, 0.050, H_ + 0.017, 0.0040, hide, 0.0012, "Cover spine"))
        for t in (-1, 1):
            c = [(q * (W_ + 0.0195), t * (H_ / 2 + 0.0083)), (q * (W_ - 0.028), t * (H_ / 2 + 0.0083)), (q * (W_ + 0.0195), t * (H_ / 2 - 0.040))]
            c = c if q * t > 0 else c[::-1]
            ps.append(mesh([(a, b, 0.0041) for a, b in c] + [(a, b, -0.0004) for a, b in c], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], hide, "Cover corner"))
    ps.append(lathe([(0.0125, -H_ / 2 - 0.008), (0.0125, H_ / 2 + 0.008)], hide, "Spine", 20, loc=(0, 0, 0.0055), rot=(PI / 2, 0, 0), scale=(1.3, 0.45, 1)))
    N, M = 26, 7
    g = random.Random(92)
    for q, tall, img in ((-1, 0.0150, "ledger_l"), (1, 0.0215, "ledger_r")):
        layers = 17
        for k in range(layers):
            t = (k + 1) / layers
            last = k == layers - 1
            wj, sk, ph = W_ - 0.0056 * (1 - t) + g.uniform(-0.0007, 0.0007), g.uniform(-0.0006, 0.0006), g.uniform(0, 6)
            P = []
            for j in range(M):
                v = j / (M - 1)
                row = []
                for i in range(N):
                    u = (i / (N - 1)) ** 1.6
                    d = u * wj
                    rise = 1 - math.exp(-d / 0.011)
                    hump = 0.0058 * math.exp(-((d - 0.034) / 0.030) ** 2) * t
                    curl = 0.0045 * (u ** 6) * (v ** 3) * (1 if last and q > 0 else 0.1)
                    row.append((q * (0.0012 + d), sk + H_ * (v - 0.5), 0.0042 + tall * t * rise + hump + curl + (0.0005 * math.sin(v * 5 + ph + u * 3) if last else 0)))
                P.append(row if q > 0 else row[::-1])
            o = grid(P, art(img, rough=0.88) if last else paper, "Page" if last else "Leaf")
            ps.append(o)
            if last:                                         # the page's picture follows the paper: u by true width
                uv = []
                for p in o.data.vertices:
                    a = (abs(p.co.x) - 0.0012) / wj
                    uv.append((a if q > 0 else 1 - a, (p.co.y - sk) / H_ + 0.5))
                own(o, uv)
    ps.append(ribbon(smoothpath([(0.0035, 0.150, 0.018), (0.0045, 0.06, 0.0125), (0.0035, -0.08, 0.0125), (0.006, -0.150, 0.0165), (0.011, -0.172, 0.0075), (0.018, -0.196, 0.0015)], 6), (1, 0, 0), 0.0055, till_m, "Marker", None, 0.0004))
    return group("Payroll book", (x, y, z), turn, ps)


LGX, LGY = QX + 0.215, QY + 0.03
bk = ledger(LGX, LGY, T + 0.0006, PI / 2 + 0.07)
node("payroll", [bk], (LGX, LGY, T))
use("payroll", (LGX, LGY, T + 0.03), (0.34, 0.46, 0.09), "Payroll book, p. 92", 1.7, "rota", "payroll")
PNY = LGY + 0.285                                            # a pen beside it, its cap elsewhere
tube([(LGX - 0.075, PNY, T + 0.0052), (LGX + 0.045, PNY + 0.012, T + 0.0052)], 0.0052, ebony, "Pen", res=4)
lathe([(0.0052, 0), (0.0048, 0.008), (0.0022, 0.020), (0.0006, 0.026)], brass, "Nib", 14, loc=(LGX - 0.075, PNY, T + 0.0052), rot=(0, -PI / 2, 0.1))


# ---------------------------------------------------------------- the lamp: brass, and green glass
def bankers(x, y, z, turn):
    ps = [lathe([(0.0001, 0.0), (0.088, 0.0), (0.092, 0.006), (0.084, 0.014), (0.050, 0.021), (0.022, 0.032), (0.014, 0.050), (0.012, 0.085), (0.017, 0.092), (0.012, 0.099), (0.0105, 0.255), (0.016, 0.262), (0.016, 0.276), (0.0001, 0.284)], brass, "Lamp stand", 48)]
    ps.append(tube(smoothpath([(0, 0, 0.27), (0, -0.012, 0.330), (0, -0.045, 0.372), (0, -0.073, 0.372)], 5), 0.0075, brass, "Lamp neck", res=5))
    a = np.linspace(0.12, PI - 0.12, 17)
    shell = lambda r, s: [[(x_, -0.075 + r * 1.28 * math.cos(t), 0.292 + r * math.sin(t) * s) for t in a] for x_ in np.linspace(-0.132, 0.132, 3)]
    ps.append(grid(shell(0.074, 1.0), greenglass, "Lamp glass"))
    ps.append(grid([r[::-1] for r in shell(0.0705, 0.99)], white_in, "Lamp glass inside"))
    for q in (-1, 1):
        cap = [(q * 0.132, -0.075 + 0.074 * 1.28 * math.cos(t), 0.292 + 0.074 * math.sin(t)) for t in a]
        low = [(q * 0.132, p[1], 0.292 + 0.0088) for p in cap]
        n_ = len(cap)
        o = mesh(cap + low, [(i, i + 1, n_ + i + 1, n_ + i) if q < 0 else (n_ + i, n_ + i + 1, i + 1, i) for i in range(n_ - 1)], greenglass, "Lamp glass end")
        o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.003
        ps.append(o)
    ps.append(tube([(-0.075, -0.075, 0.325), (0.075, -0.075, 0.325)], 0.011, bulb, "Lamp tube", res=4))
    ps.append(lathe([(0.0001, 0.022), (0.008, 0.020), (0.010, 0.012), (0.018, 0.004), (0.020, 0)], brass, "Lamp cap", 24, loc=(0, -0.0725, 0.365)))
    ps.append(tube([(0.035, -0.060, 0.33), (0.036, -0.060, 0.245)], 0.0009, brass, "Pull chain", res=1))
    ps.append(lathe([(0.0001, 0.010), (0.003, 0.009), (0.0045, 0.002), (0.0001, 0)], brass, "Pull", 12, loc=(0.036, -0.060, 0.235)))
    group("Desk lamp", (x, y, z), turn, ps)
    p = Matrix.Rotation(turn, 3, "Z") @ Vector((0, -0.075, 0.300)) + Vector((x, y, z))
    light("point", tuple(p), 2500, 21, "lit", 0.03)


bankers(QX - 0.13, QY + 0.52, T, PI / 2 - 0.35)
light("point", (QX + 0.2, QY + 0.1, F + 1.75), 2550, 8.0, "lit", 0.35)
light("point", (-5.5, 2.9, F + 1.9), 2700, 3.5, "lit", 0.4)
use("desklamp", (QX - 0.08, QY + 0.50, T + 0.2), (0.24, 0.30, 0.42), "Desk lamp")


# ---------------------------------------------------------------- the cassette recorder and its tape
def recorder(x, y, z, turn):
    """A flat portable from the seventies: piano keys in front, a lid with a window, a speaker behind slots."""
    ps = [box(0, 0, 0.004, 0.152, 0.262, 0.050, plastic, 0.009, "Recorder body", 4), box(0, 0.004, 0.034, 0.1535, 0.2636, 0.004, steel, 0.0015, "Recorder band")]
    for k in range(13):
        ps.append(box(0, 0.050 + k * 0.0058, 0.0541, 0.106, 0.0030, 0.0008, rubber, 0, "Speaker slot"))
    ps.append(box(0, 0.0845, 0.0536, 0.122, 0.082, 0.0006, crackle, 0, "Speaker panel"))
    ps.append(box(0, -0.030, 0.0538, 0.112, 0.076, 0.0050, crackle, 0.0025, "Tape lid", 3))
    ps.append(box(0, -0.028, 0.0588, 0.072, 0.028, 0.0003, rubber, 0, "Tape well"))
    for q in (-1, 1):
        ps.append(lathe([(0.0035, 0.0006), (0.0070, 0.0006), (0.0070, 0)], white_in, "Reel", 14, loc=(q * 0.0215, -0.028, 0.0590)))
    ps.append(box(0, -0.028, 0.0600, 0.074, 0.030, 0.0008, case_glass, 0, "Tape window"))
    for k in range(6):
        down = k == 2
        ps.append(box(-0.0525 + k * 0.021, -0.1085, 0.0430 - 0.004 * down, 0.0190, 0.030, 0.0160, steel if k else till_m, 0.003, "Piano key", 3, rot=(0.10 if down else 0.02, 0, 0)))
    ps.append(box(-0.052, -0.080, 0.0540, 0.016, 0.006, 0.0022, till_m, 0.001, "Record light"))
    ps.append(lathe([(0.0001, 0.006), (0.0095, 0.006), (0.0105, 0.004), (0.0105, 0)], steel, "Volume", 24, loc=(0.0755, 0.03, 0.030), rot=(0, PI / 2, 0)))
    ps.append(tube([(-0.060, 0.130, 0.030), (-0.060, 0.158, 0.026), (-0.054, 0.166, 0.024), (0.054, 0.166, 0.024), (0.060, 0.158, 0.026), (0.060, 0.130, 0.030)], 0.0055, plastic, "Recorder handle", res=4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            ps.append(lathe([(0.0001, 0), (0.007, 0), (0.007, 0.005)], rubber, "Foot", 12, loc=(sx * 0.055, sy * 0.10, 0)))
    group("Cassette recorder", (x, y, z), turn, ps)


REX, REY = QX + 0.165, QY - 0.60
recorder(REX, REY, T, PI / 2 - 0.12)
use("recorder", (REX, REY, T + 0.04), (0.30, 0.20, 0.10), "Cassette recorder")


def cassette(x, y, z, turn):
    """100 by 64 millimetres. Both sides are finished, since it goes into the hand."""
    w, h, t = 0.1004, 0.0638, 0.0088
    ps = [box(0, 0, 0, w, h, t, plastic, 0.0016, "Cassette", 3), extr([(-h / 2 - 0.0002, -0.0010), (-h / 2 + 0.0145, -0.0010), (-h / 2 + 0.0145, t + 0.0010), (-h / 2 - 0.0002, t + 0.0010)], -0.034, 0.034, plastic, 0.0008, "Tape head hump", 2)]
    for up in (1, -1):
        flip = 0 if up > 0 else PI
        zz = lambda d: t + d if up > 0 else -d
        lab = panel(0, 0.0065, zz(0.0003), 0.090, 0.0455, art("cassette", rough=0.7), "up", "Tape label")
        lab.rotation_euler = (flip, 0, 0)
        ps.append(lab)
        ps.append(box(0, 0.0015, zz(0.0004) - (0 if up > 0 else 0.0006), 0.048, 0.0130, 0.0006, rubber, 0, "Tape window"))
        for q in (-1, 1):
            ps.append(lathe([(0.0030, 0.0008), (0.0052, 0.0008), (0.0055, 0)], white_in, "Hub", 18, loc=(q * 0.0212, 0.0015, zz(0.0009)), rot=(flip, 0, 0)))
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            ps.append(lathe([(0.0001, 0.0004), (0.0016, 0.0003), (0.0019, 0)], steel, "Tape screw", 8, loc=(sx * 0.0475, sy * 0.0290, zz(0)), rot=(flip, 0, 0)))
    return group("Cassette", (x, y, z), turn, ps)


TPX, TPY = QX + 0.325, QY - 0.375
tp = cassette(TPX, TPY, T + 0.0012, PI / 2 + 0.22)
node("tape", [tp], (TPX, TPY, T))
use("tape", (TPX, TPY, T + 0.01), (0.10, 0.14, 0.05), "Cassette, labelled", 1.6, "ruthTape", "tape", True)
group("Tape case", (QX + 0.215, QY - 0.375, T), PI / 2 - 0.14, [box(0, 0, 0.0, 0.108, 0.069, 0.0014, case_glass, 0, "Tape case"), box(0, 0.034, 0, 0.108, 0.0014, 0.014, case_glass, 0, "Tape case"), box(0, -0.034, 0, 0.108, 0.0014, 0.014, case_glass, 0, "Tape case"),
      box(0, 0, 0.0015, 0.102, 0.063, 0.0002, paper, 0, "Tape card"), panel(0, 0.012, 0.0019, 0.100, 0.016, art("cassette_spine", rough=0.8), "up", "Tape card")])


# ---------------------------------------------------------------- a photograph, on its face
def facedown(x, y, z, turn):
    ps = [box(0, 0, 0.004, 0.170, 0.220, 0.0105, bookcloth[2], 0.0015, "Frame back"), box(0, 0, 0.0005, 0.160, 0.210, 0.003, pic_glass, 0, "Photo glass")]
    for q in (-1, 1):
        ps.append(box(q * 0.088, 0, 0, 0.018, 0.250, 0.0150, gilt, 0.004, "Photo frame", 3))
        ps.append(box(0, q * 0.116, 0, 0.160, 0.018, 0.0150, gilt, 0.004, "Photo frame", 3))
        for t in (-0.055, 0.055):
            ps.append(box(q * 0.076, t, 0.0148, 0.022, 0.007, 0.0010, brass, 0, "Turn clip", rot=(0, 0, 0.3 * q)))
            ps.append(screw(q * 0.083, t, 0.0158, "up", steel, 0.0025))
    ps.append(box(0, -0.020, 0.0145, 0.055, 0.150, 0.0030, bookcloth[2], 0.001, "Strut"))
    ps.append(lathe([(0.0022, -0.026), (0.0022, 0.026)], brass, "Strut hinge", 10, loc=(0, 0.055, 0.0180), rot=(0, PI / 2, 0)))
    group("Photograph", (x, y, z), turn, ps)


facedown(QX - 0.17, QY - 0.60, T, 0.5)
use("photo.facedown", (QX - 0.17, QY - 0.60, T + 0.02), (0.26, 0.28, 0.07), "Photograph, face down")


# ---------------------------------------------------------------- one dried flower in a glass
def dried(x, y, z):
    lathe([(0.0001, 0.0), (0.027, 0.0), (0.0290, 0.002), (0.0350, 0.112), (0.0340, 0.113), (0.033, 0.112), (0.0265, 0.010), (0.026, 0.006), (0.0001, 0.006)], tumbler, "Glass", 40, loc=(x, y, z))
    lathe([(0.0268, 0.0), (0.0272, 0.003)], manila, "Tide mark", 40, loc=(x, y, z + 0.030))
    st = smoothpath([(x + 0.018, y - 0.014, z + 0.008), (x + 0.004, y + 0.006, z + 0.07), (x - 0.014, y + 0.030, z + 0.150), (x - 0.004, y + 0.070, z + 0.215), (x + 0.020, y + 0.102, z + 0.222), (x + 0.038, y + 0.115, z + 0.196)], 6)
    tube(st, 0.0016, stalk, "Stem", res=2)
    g = random.Random(17)
    e = put(None, "Rose", st[-1], (2.5, 0.25, 0.5))
    for ring_, (n_, r, tall, open_) in enumerate(((4, 0.006, 0.026, 0.0), (5, 0.010, 0.028, 0.16), (6, 0.014, 0.027, 0.38), (6, 0.017, 0.023, 0.72))):
        for k in range(n_):
            a = 2 * PI * k / n_ + ring_ * 0.6 + g.uniform(-0.15, 0.15)
            P = []
            for j in range(6):
                v = j / 5
                w_ = 0.0105 * math.sin(PI * (0.18 + 0.72 * v)) * (1 + 0.15 * ring_)
                row = []
                for i in range(5):
                    u = i / 4 * 2 - 1
                    rr = r * (0.35 + 0.65 * math.sin(v * PI * 0.62)) + open_ * 0.018 * v * v + 0.0016 * math.sin(u * 7 + v * 9 + k * 2 + ring_)
                    aa = a + u * w_ / max(rr, 0.004) * 0.8
                    row.append((rr * math.cos(aa), rr * math.sin(aa), v * tall * (1 - 0.25 * open_ * v) + 0.0016 * math.sin(u * 5 + k)))
                P.append(row)
            grid(P, dry, "Petal", thick=0.0004).parent = e
    for k in range(5):
        c, s = math.cos(2 * PI * k / 5), math.sin(2 * PI * k / 5)
        ribbon([(0.004 * c, 0.004 * s, 0), (0.012 * c, 0.012 * s, -0.002), (0.020 * c, 0.020 * s, -0.010)], (-s, c, 0), 0.005, stalk, "Sepal", None, 0.0004).parent = e
    for t, s, a in ((9, 0.036, 0.6), (15, 0.030, 3.4), (19, 0.026, 1.7)):         # leaves gone to paper
        p = Vector(st[t])
        P = []
        for j in range(7):
            v = j / 6
            half = s * 0.30 * math.sin(PI * min(1, v * 0.97 + 0.03)) ** 0.8
            c_ = p + Vector((math.cos(a), math.sin(a), 0)) * s * v + Vector((0, 0, -s * 0.9 * v * v))
            side = Vector((-math.sin(a), math.cos(a), 0))
            P.append([tuple(c_ + side * half * u + Vector((0, 0, 0.35 * half * abs(u) + 0.0015 * math.sin(v * 11 + u * 4)))) for u in (-1, 0, 1)])
        grid(P, stalk, "Dead leaf", thick=0.0004)
    for k in range(7):                                       # what has already come down
        a, r = g.uniform(0, 6.28), g.uniform(0.015, 0.055)
        P = [[(0.008 * u * (1 - 0.3 * v), 0.010 * v, 0.0035 * u * u + 0.003 * v * v) for u in (-1, 0, 1)] for v in (-1, 0, 1)]
        grid(P, dry, "Fallen petal", thick=0.0004, loc=(x + 0.030 + 0.6 * r * math.cos(a), y + 0.095 + r * math.sin(a), z + 0.0008), rot=(0, 0, a))


dried(QX + 0.27, QY + 0.60, T)
use("flower", (QX + 0.28, QY + 0.64, T + 0.12), (0.16, 0.2, 0.26), "Dried flower")


# ---------------------------------------------------------------- the manager's chair and the visitor's
def swivel(x, y, z, turn):
    """A banker's chair in oak: saddle seat, bent arm rail, spindles, an iron spider on castors."""
    ps = []
    N, M = 15, 13
    top, low = [], []
    for j in range(M):
        v = j / (M - 1) * 2 - 1
        rt, rl = [], []
        for i in range(N):
            u = i / (N - 1) * 2 - 1
            k = 0.235 * (1 - 0.10 * max(0, v)) * math.sqrt(max(0.0, 1 - abs(v) ** 5 * 0.55))
            px, py = u * k, v * 0.225
            dish = -0.016 * (1 - u * u) * (1 - (v - 0.15) ** 2) + 0.007 * math.exp(-(u / 0.10) ** 2) * max(0, -v)
            rt.append((px, py, 0.485 + dish - 0.007 * max(abs(u), abs(v)) ** 6))
            rl.append((px * 0.94, py * 0.94, 0.455))
        top.append(rt)
        low.append(rl[::-1])
    rim = [top[0][i] for i in range(N)] + [top[j][-1] for j in range(1, M)] + [top[-1][i] for i in range(N - 2, -1, -1)] + [top[j][0] for j in range(M - 2, -1, -1)]
    under = [(p[0] * 0.94, p[1] * 0.94, 0.455) for p in rim]
    ps += [disown(grid(top, oak, "Seat")), disown(grid(low, oak, "Seat under")), disown(grid([under, rim], oak, "Seat edge"))]
    arm = smoothpath([(-0.235, -0.150, 0.690), (-0.262, -0.02, 0.695), (-0.245, 0.130, 0.705), (-0.150, 0.235, 0.722), (0, 0.268, 0.728), (0.150, 0.235, 0.722), (0.245, 0.130, 0.705), (0.262, -0.02, 0.695), (0.235, -0.150, 0.690)], 7)
    P = []
    for i, p in enumerate(arm):
        d = (Vector(arm[min(len(arm) - 1, i + 1)]) - Vector(arm[max(0, i - 1)])).normalized()
        s = Vector((d.y, -d.x, 0)).normalized()
        e = abs(i / (len(arm) - 1) * 2 - 1)
        w_ = (0.022 + 0.012 * (e > 0.80)) * (0.25 if e == 1 else 1)
        P.append([tuple(Vector(p) + s * w_ * math.cos(t) + Vector((0, 0, 0.0135 * math.sin(t) * (0.4 if e == 1 else 1)))) for t in np.linspace(0, 2 * PI, 11)])
    ps.append(disown(grid(P, oak, "Arm rail")))
    for t in np.linspace(0.07, 0.93, 11):                    # from the seat to the rail
        p = Vector(arm[round(t * (len(arm) - 1))])
        ps.append(tube([(p.x * 0.80, p.y * 0.74, 0.472), tuple(p)], 0.0085, oak, "Spindle", res=3))
    crest = [[(x_, 0.262 - 0.10 * (x_ / 0.19) ** 2 + 0.030 * v + d, 0.735 + 0.150 * v * (1 - 0.16 * (x_ / 0.19) ** 4)) for x_ in np.linspace(-0.19, 0.19, 15)] for v, d in ((0, 0.009), (0.5, 0.009), (0.97, 0.006), (1.0, 0.0), (0.97, -0.006), (0.5, -0.009), (0, -0.009), (0, 0.009))]
    ps.append(disown(grid(crest[::-1], oak, "Crest", smooth=50)))
    ps.append(lathe([(0.0001, 0.14), (0.036, 0.145), (0.042, 0.175), (0.036, 0.20), (0.0165, 0.21), (0.0165, 0.395), (0.024, 0.40), (0.040, 0.425), (0.088, 0.440), (0.085, 0.452), (0.0001, 0.455)], iron, "Chair screw", 24))
    for k in range(4):
        c, s = math.cos(PI / 4 + k * PI / 2), math.sin(PI / 4 + k * PI / 2)
        P = [[(c * r + s * w_ * q, s * r - c * w_ * q, z_ + (h_ if up else 0)) for q, up in ((-1, 0), (1, 0), (1, 1), (-1, 1), (-1, 0))] for r, z_, w_, h_ in ((0.025, 0.150, 0.020, 0.052), (0.10, 0.145, 0.018, 0.046), (0.19, 0.105, 0.016, 0.040), (0.268, 0.058, 0.014, 0.034), (0.290, 0.054, 0.010, 0.022))]
        ps.append(disown(grid(P, oak, "Chair foot", smooth=30)))
        ps.append(tube([(c * 0.272, s * 0.272, 0.022), (c * 0.272, s * 0.272, 0.062)], 0.005, iron, "Castor pin", res=2))
        for q in (-1, 1):
            ps.append(lathe([(0.0001, -0.005), (0.018, -0.0045), (0.0215, -0.002), (0.0215, 0.002), (0.018, 0.0045), (0.0001, 0.005)], iron, "Castor", 20, loc=(c * 0.283 + s * 0.0065 * q, s * 0.283 - c * 0.0065 * q, 0.0215), rot=(PI / 2, 0, PI / 4 + k * PI / 2)))
    ps.append(box(0, -0.01, 0.470, 0.36, 0.34, 0.026, rug, 0.012, "Seat pad", 4))
    group("Swivel chair", (x, y, z), turn, ps)


swivel(-7.27, 3.78, F + 0.004, PI / 2 + 0.38)


def bentwood(x, y, turn):
    """A steam-bent café chair. Front to -y."""
    ps = [lathe([(0.165, 0.440), (0.192, 0.440), (0.202, 0.452), (0.200, 0.466), (0.188, 0.472), (0.165, 0.466), (0.10, 0.460), (0.0001, 0.462)], ebony, "Chair seat", 48)]
    ps.append(lathe([(0.166, 0.4705), (0.10, 0.4648), (0.0001, 0.4665)], hide, "Chair cushion", 48))
    ps.append(lathe([(0.0001, 0.452), (0.17, 0.452)], ebony, "Chair seat under", 32))
    ps.append(lathe([(0.150, 0.246), (0.158, 0.238), (0.166, 0.246), (0.158, 0.254), (0.150, 0.246)], ebony, "Leg hoop", 44))
    for q in (-1, 1):
        ps.append(tube(smoothpath([(q * 0.135, -0.125, 0.445), (q * 0.150, -0.145, 0.25), (q * 0.172, -0.182, 0.0)], 5), 0.0125, ebony, "Chair leg", res=4))
    ps.append(tube(smoothpath([(-0.190, 0.225, 0.0), (-0.158, 0.165, 0.25), (-0.150, 0.150, 0.46), (-0.178, 0.196, 0.66), (-0.165, 0.228, 0.80), (-0.09, 0.250, 0.885), (0, 0.256, 0.905), (0.09, 0.250, 0.885), (0.165, 0.228, 0.80), (0.178, 0.196, 0.66), (0.150, 0.150, 0.46), (0.158, 0.165, 0.25), (0.190, 0.225, 0.0)], 7), 0.0130, ebony, "Chair back", res=4))
    ps.append(tube(smoothpath([(-0.085, 0.166, 0.462), (-0.108, 0.196, 0.62), (-0.095, 0.224, 0.745), (0, 0.240, 0.800), (0.095, 0.224, 0.745), (0.108, 0.196, 0.62), (0.085, 0.166, 0.462)], 7), 0.0095, ebony, "Chair hoop", res=4))
    group("Visitor's chair", (x, y, F), turn, ps)


CHX = -5.60
bentwood(CHX, MS + 0.50, 0.05)                               # drawn up to the wall, as if somebody had been told to look at it
use("chair", (CHX, MS + 0.53, F + 0.5), (0.46, 0.5, 0.95), "Chair, facing the wall")

# ---------------------------------------------------------------- the filing cabinet, its third drawer stuck and racked
AX, AY, AW, AD, AH = -7.40, MS + 0.340, 0.465, 0.62, 1.33
for q in (-1, 1):
    box(AX + q * (AW / 2 - 0.004), AY, F + 0.02, 0.008, AD, AH - 0.02, cabinet, 0.002, "Cabinet side")
box(AX, AY - AD / 2 + 0.004, F + 0.02, AW - 0.01, 0.008, AH - 0.02, cabinet, 0, "Cabinet back")
box(AX, AY, F + AH - 0.004, AW + 0.004, AD + 0.004, 0.022, cabinet, 0.007, "Cabinet top", 3)
box(AX, AY, F, AW - 0.02, AD - 0.03, 0.05, iron, 0.003, "Cabinet base")
FYC, dh_ = AY + AD / 2, 0.312
for k in range(4):
    z0 = F + 0.052 + k * (dh_ + 0.006)
    box(AX, FYC - 0.012, z0 - 0.007, AW - 0.012, 0.022, 0.008, cabinet, 0, "Cabinet rail")
    ps = [box(0, 0, 0, AW - 0.024, 0.020, dh_, cabinet, 0.005, "File drawer front", 3), box(0, 0.0105, dh_ - 0.085, 0.110, 0.003, 0.052, steel, 0.0012, "Card holder"), box(0, 0.0124, dh_ - 0.078, 0.098, 0.0006, 0.038, manila if k % 2 else paper, 0, "Drawer card"),
          tube([(-0.050, 0.008, dh_ - 0.135), (-0.046, 0.030, dh_ - 0.140), (0.046, 0.030, dh_ - 0.140), (0.050, 0.008, dh_ - 0.135)], 0.0055, steel, "File pull", res=3)]
    if k != 2:
        group("File drawer", (AX, FYC + 0.001, z0), 0, ps)
        continue
    ps += [box(q * (AW / 2 - 0.036), -0.27, 0.012, 0.004, 0.53, 0.215, cabinet, 0, "Drawer side") for q in (-1, 1)]
    ps += [box(0, -0.27, 0.010, AW - 0.075, 0.53, 0.004, cabinet, 0, "Drawer bottom"), box(0, -0.535, 0.012, AW - 0.075, 0.004, 0.215, cabinet, 0, "Drawer back")]
    g = random.Random(8)
    for j in range(26):
        t, hh, tab = -0.030 - j * 0.0125, 0.222 + g.uniform(-0.004, 0.004), -0.12 + (j % 5) * 0.06
        ps.append(mesh([(-0.180, t, 0.016), (0.180, t, 0.016), (0.180, t + 0.004, hh), (tab + 0.030, t + 0.004, hh), (tab + 0.026, t + 0.004, hh + 0.013), (tab - 0.026, t + 0.004, hh + 0.013), (tab - 0.030, t + 0.004, hh), (-0.180, t + 0.004, hh)], [(0, 1, 2, 3, 4, 5, 6, 7), (7, 6, 5, 4, 3, 2, 1, 0)], manila, "File"))
    e = group("Stuck drawer", (AX, FYC + 0.062, z0 + 0.0015), (0.012, 0.010, 0.030), ps)
    slide("drawer.stuck", [e], (0, 0.24, 0), "drawer.stuck", "Stuck drawer")
    meta["doors"][-1]["stiff"] = 0.8
lathe([(0.0001, 0.010), (0.007, 0.010), (0.0085, 0.007), (0.0085, 0)], steel, "Cabinet lock", 16, loc=(AX + 0.175, FYC + 0.011, F + AH - 0.055), rot=(-PI / 2, 0, 0))
for k in range(4):
    book(AX - 0.16 + k * 0.062, AY + 0.17, F + AH + 0.0185, 0.058, 0.285, 0.24, (bookcloth[2], bookcloth[0], bookcloth[2], bookcloth[1])[k], 0, PI)
book(AX + 0.145, AY + 0.17, F + AH + 0.0225, 0.040, 0.27, 0.22, bookcloth[0], 0.20, PI)


# ---------------------------------------------------------------- pictures: certificates on the south wall, the plan of the house on the north
def hung(x, y, z, w, h, img, face, tilt=0.0, m=ebony, mount=0.035, label=None, uid=None, b=0.024, reach=1.9):
    ps = [box(0, -0.006, -h / 2 - b * 0.6, w + 1.2 * b, 0.008, h + 1.2 * b, hide, 0, "Picture back")]
    for q in (-1, 1):
        ps.append(box(0, -0.018, q * (h / 2 + b / 2) - b / 2, w + 2 * b, 0.024, b, m, 0.006, "Frame", 3))
        ps.append(box(q * (w / 2 + b / 2), -0.018, -h / 2 - 0.002, b, 0.024, h + 0.004, m, 0.006, "Frame", 3))
    ps.append(panel(0, -0.0115, -h / 2, w, h, paper, name="Mount"))
    ps.append(panel(0, -0.0128, -h / 2 + mount, w - 2 * mount, h - 2 * mount, art(img, rough=0.7), name="Picture " + img))
    ps.append(box(0, -0.0225, -h / 2, w, 0.0016, h, pic_glass, 0, "Picture glass"))
    group("Picture", (x, y, z), (0, tilt, TURN[face]), ps)
    if label:
        n = {"-y": (0, -1), "+y": (0, 1), "+x": (1, 0), "-x": (-1, 0)}[face]
        use(uid, (x + n[0] * 0.03, y + n[1] * 0.03, z), (w + 0.06 if n[1] else 0.12, w + 0.06 if n[0] else 0.12, h + 0.06), label, reach)


hung(-6.76, MS + 0.002, F + 1.70, 0.42, 0.33, "licence1", "+y", 0.008)
hung(-6.24, MS + 0.002, F + 1.66, 0.42, 0.33, "licence2", "+y", -0.014, label="Certificates", uid="licences")
hung(-6.30, MN - 0.002, F + 1.64, 1.02, 0.78, "seating", "-y", 0.006, gilt, 0.05, "Plan of the house", "seatplan", 0.034, 2.2)
faded_ = mat("Unfaded wallpaper", "own_office_paper", 0.62, (0.17, 0.27, 0.19), (0.6, 0.95), normal=0.35, dirt=0.2, stain=0.1)
box(CHX, MS + 0.0004, F + 1.36, 0.32, 0.0008, 0.42, faded_, 0, "Where a picture was")      # what the chair is looking at
tube([(CHX, MS - 0.005, F + 1.805), (CHX, MS + 0.018, F + 1.810)], 0.0015, steel, "Picture nail", res=2)

# ---------------------------------------------------------------- north wall: a low bookcase of the house's own history
SX0, SX1 = -7.10, -5.55
sc = (SX0 + SX1) / 2
for zz in (0.09, 0.44, 0.80):
    box(sc, MN - 0.200, F + zz, SX1 - SX0, 0.30 if zz < 0.8 else 0.34, 0.022, walnut, 0.005, "Bookcase shelf")
for x in (SX0 + 0.011, sc, SX1 - 0.011):
    box(x, MN - 0.200, F, 0.022, 0.30, 0.80, walnut, 0.004, "Bookcase side")
box(sc, MN - 0.050, F + 0.09, SX1 - SX0 - 0.02, 0.010, 0.72, walnut, 0, "Bookcase back")
box(sc, MN - 0.335, F, SX1 - SX0 - 0.02, 0.018, 0.09, ebony, 0.004, "Bookcase foot")
for a, b, z, s in ((SX0 + 0.03, sc - 0.02, 0.112, 11), (sc + 0.02, SX1 - 0.03, 0.112, 12), (SX0 + 0.03, sc - 0.02, 0.462, 13), (sc + 0.02, SX1 - 0.14, 0.462, 14)):
    books(a, b, MN - 0.325, F + z, s, 0, (0.25, 0.315), 0.93)
lathe([(0.0001, 0.0), (0.153, 0.0), (0.160, 0.017), (0.156, 0.016), (0.150, 0.004), (0.0001, 0.004)], brass, "Tray", 48, loc=(-6.78, MN - 0.20, F + 0.8222))    # two glasses turned over
for x, y in ((-6.86, MN - 0.23), (-6.77, MN - 0.15)):
    lathe([(0.030, 0.0), (0.031, 0.001), (0.026, 0.086), (0.0001, 0.088)], tumbler, "Upturned glass", 32, loc=(x, y, F + 0.8264))
lathe([(0.0001, 0.0), (0.040, 0.0), (0.041, 0.006), (0.038, 0.130), (0.030, 0.150), (0.013, 0.168), (0.012, 0.200), (0.015, 0.204), (0.0001, 0.206)], tumbler, "Water bottle", 40, loc=(-6.70, MN - 0.24, F + 0.8264))
for k in range(5):
    box(-5.95 + 0.003 * math.sin(k * 2), MN - 0.20, F + 0.8225 + k * 0.021, 0.21 - 0.004 * (k % 2), 0.27, 0.0205, (bookcloth[0], bookcloth[2], bookcloth[1], bookcloth[2], bookcloth[0])[k], 0.004, "Stacked ledger", rot=(0, 0, 0.07 * math.sin(k * 1.7)))


# ---------------------------------------------------------------- coat stand by the door
def coatstand(x, y):
    ps = [lathe([(0.0001, 0.06), (0.020, 0.062), (0.026, 0.09), (0.017, 0.14), (0.0155, 0.90), (0.022, 0.92), (0.022, 0.95), (0.0145, 0.98), (0.0135, 1.62), (0.024, 1.65), (0.026, 1.69), (0.014, 1.72), (0.018, 1.745), (0.016, 1.775), (0.0001, 1.79)], ebony, "Stand pole", 24)]
    for k in range(4):
        c, s = math.cos(k * PI / 2), math.sin(k * PI / 2)
        r = lambda pts: [(c * u, s * u, z) for u, z in pts]
        ps.append(tube(smoothpath(r(((0.012, 0.37), (0.075, 0.30), (0.155, 0.16), (0.215, 0.045), (0.250, 0.012))), 6), 0.0115, ebony, "Stand foot", res=4))
        ps.append(tube(smoothpath(r(((0.010, 1.50), (0.055, 1.52), (0.105, 1.60), (0.120, 1.70), (0.160, 1.745), (0.182, 1.720))), 6), 0.0095, ebony, "Stand hook", res=4))
        ps.append(lathe([(0.0001, -0.014), (0.010, -0.010), (0.014, 0), (0.010, 0.010), (0.0001, 0.014)], ebony, "Hook end", 14, loc=(c * 0.183, s * 0.183, 1.716)))
        c, s = math.cos(PI / 4 + k * PI / 2), math.sin(PI / 4 + k * PI / 2)
        ps.append(tube([(0.014 * c, 0.014 * s, 0.60), (0.150 * c, 0.150 * s, 0.60)], 0.006, ebony, "Hoop arm", res=3))
    ps.append(tube([(0.150 * math.cos(a), 0.150 * math.sin(a), 0.60) for a in np.linspace(0, 2 * PI, 40, endpoint=False)], 0.008, ebony, "Stand hoop", closed=True, res=3))
    # an usher's pillbox cap, and the long umbrella
    cap = put(None, "Usher's cap", (-0.150, 0, 1.735), (0.25, -0.35, 0))
    for o in (lathe([(0.0001, 0.070), (0.083, 0.060), (0.082, 0.0), (0.085, 0.0), (0.087, 0.058), (0.084, 0.070), (0.076, 0.076), (0.0001, 0.078)], velvet, "Cap", 44), lathe([(0.0862, 0.006), (0.0880, 0.008), (0.0880, 0.024), (0.0862, 0.026)], gilt, "Cap braid", 44), lathe([(0.0001, 0.006), (0.007, 0.004), (0.008, 0)], brass, "Cap button", 14, loc=(0, 0, 0.077))):
        o.parent = cap
    P = []
    for z, r_ in ((0.0, 0.004), (0.06, 0.008), (0.30, 0.024), (0.56, 0.034), (0.60, 0.028), (0.62, 0.010)):
        P.append([(r_ * (1 + 0.28 * abs(math.sin(a * 4 + z * 3))) * math.cos(a), r_ * (1 + 0.28 * abs(math.sin(a * 4 + z * 3))) * math.sin(a), z) for a in np.linspace(0, 2 * PI, 33)])
    um = put(None, "Umbrella", (0.085, 0.055, 0.032), (0.03, 0.03, 0.4))
    for o in (grid(P, webgrey, "Umbrella cloth"), tube([(0, 0, -0.02), (0, 0, 0.74)], 0.0045, steel, "Umbrella shaft", res=3), tube(smoothpath([(0, 0, 0.72), (0, 0, 0.82), (0.012, 0, 0.855), (0.040, 0, 0.862), (0.060, 0, 0.835)], 6), 0.0095, hide, "Umbrella crook", res=4)):
        o.parent = um
    group("Coat stand", (x, y, F), 0.3, ps + [cap, um])


coatstand(-4.98, MN - 0.42)
use("coatstand", (-4.98, MN - 0.42, F + 1.2), (0.4, 0.4, 1.3), "Coat stand")

HY = 5.02                                                    # the small hook where the sun key hung till seven
box(E0 - 0.010, HY, F + 1.46, 0.016, 0.10, 0.13, oak, 0.004, "Key plaque")
lathe([(0.0001, 0.0022), (0.015, 0.002), (0.017, 0)], brass, "Sun disc", 32, loc=(E0 - 0.018, HY, F + 1.555), rot=(0, -PI / 2, 0))
for k in range(12):
    c, s, r = math.cos(k * PI / 6), math.sin(k * PI / 6), 0.027 if k % 2 else 0.024
    tube([(E0 - 0.0186, HY + 0.019 * c, F + 1.555 + 0.019 * s), (E0 - 0.0186, HY + r * c, F + 1.555 + r * s)], 0.0012, brass, "Sun ray", res=1)
tube([(E0 - 0.016, HY, F + 1.505), (E0 - 0.036, HY, F + 1.500), (E0 - 0.046, HY, F + 1.508), (E0 - 0.048, HY, F + 1.520)], 0.0022, brass, "Key hook", res=3)
use("sunhook", (E0 - 0.03, HY, F + 1.52), (0.1, 0.14, 0.18), "Empty key hook")

lathe([(0.0001, -0.036), (0.05, -0.030), (0.075, -0.010), (0.078, 0)], brass, "Ceiling rose", 32, loc=(-6.2, 3.95, H))      # the ceiling bowl, not lit for years
for a in range(3):
    c, s = math.cos(a * 2 * PI / 3), math.sin(a * 2 * PI / 3)
    tube([(-6.2 + 0.04 * c, 3.95 + 0.04 * s, H - 0.02), (-6.2 + 0.160 * c, 3.95 + 0.160 * s, H - 0.29)], 0.0022, brass, "Bowl chain", res=1)
lathe([(0.0001, -0.105), (0.05, -0.100), (0.115, -0.070), (0.160, -0.012), (0.166, 0.0), (0.160, 0.002), (0.112, -0.060), (0.0001, -0.092)], dull, "Glass bowl", 48, loc=(-6.2, 3.95, H - 0.29))
lathe([(0.0001, -0.022), (0.006, -0.018), (0.010, -0.006), (0.008, 0)], brass, "Bowl finial", 16, loc=(-6.2, 3.95, H - 0.392))

# ================================================================ LIGHT
sky((0.10, 0.17, 0.30), 0.05)
light("area", (W0 - 0.20, wy, VZ0 + 0.85), (0.42, 0.60, 1.0), 34, "night", 0.16, aim=(-5.6, 3.9, F + 0.2), size_y=0.5)
light("area", (W0 - 0.19, 7.70, 2.40), (0.42, 0.60, 1.0), 24, "night", 0.5, aim=(-5.9, 9.1, F + 0.3), size_y=0.3)
light("area", (-4.40, 8.2, F + 1.5), (0.55, 0.62, 0.9), 3.0, "night", 0.7, aim=(-7.5, 9.4, F + 1.0), size_y=1.6)      # what is left of the lobby, through each door
light("area", (-4.40, 4.0, F + 1.5), (0.55, 0.62, 0.9), 2.6, "night", 0.7, aim=(-7.0, 4.0, F + 0.8), size_y=1.6)
light("area", (-4.40, 8.2, F + 1.7), 2500, 14, "lit", 0.7, aim=(-7.5, 8.2, F + 0.6), size_y=1.6)
light("area", (-4.40, 4.0, F + 1.7), 2500, 13, "lit", 0.7, aim=(-7.5, 4.0, F + 0.4), size_y=1.6)

# ================================================================ WHERE THE PLAYER CAN GO
walk("cash", [(W0, CS, F), (E0, CS, F), (E0, CY - 0.45, F), (-4.38, CY - 0.45, F), (-4.38, CY + 0.45, F), (E0, CY + 0.45, F), (E0, CN, F), (W0, CN, F)], "tile")
walk("manager", [(W0, MS, F), (E0, MS, F), (E0, MY - 0.45, F), (-4.38, MY - 0.45, F), (-4.38, MY + 0.45, F), (E0, MY + 0.45, F), (E0, MN, F), (W0, MN, F)], "carpet")
spot("cash", (-5.6, 8.2, F), (-7.5, 8.9, 1.3))
spot("nails", (-7.0, 9.95, F), (W0, 10.1, 1.3))
spot("manager", (-5.3, 3.9, F), (-6.6, 3.95, 0.95))
probe((-6.1, 8.7, F + 1.5), (W0, CS, F), (E0, CN, H))
probe((-5.6, 4.6, F + 1.4), (W0, MS, F), (E0, MN, H))

y24, z24 = nail_at(24)
shot("cash", (-4.78, 7.75, F + 1.58), (-7.6, 8.95, F + 1.12), 20)
shot("nails", (W0 + 0.52, y24 - 0.07, z24 + 0.05), (W0 + 0.08, y24 - 0.055, z24 - 0.20), 21, fstop=16)
shot("manager", (-4.80, 3.62, F + 1.58), (-7.2, 4.1, F + 0.98), 20)
shot("ledger", (LGX + 0.27, LGY - 0.02, T + 0.36), (LGX - 0.01, LGY, T + 0.01), 26, fstop=16)
shot("dark", (-4.80, 3.62, F + 1.58), (-7.2, 4.1, F + 0.98), 20, layers={"lit": 0})
shot("darkcash", (-4.78, 7.75, F + 1.58), (-7.6, 8.95, F + 1.12), 20, layers={"lit": 0})
shot("holes", (-6.35, 9.55, F + 1.55), (-6.35, CN, F + 1.35), 26)
shot("southcash", (-5.0, 9.6, F + 1.58), (-6.9, 6.6, F + 0.8), 20)
shot("till", (-6.72, 8.33, F + 1.32), (-7.45, 8.33, F + 0.88), 24)
shot("tape", (TPX + 0.40, TPY - 0.02, T + 0.42), (TPX - 0.10, TPY - 0.02, T), 26, fstop=16)
shot("south", (-5.3, 5.4, F + 1.58), (-6.4, 1.6, F + 0.95), 20)
shot("north", (-5.3, 2.4, F + 1.58), (-6.2, 6.3, F + 0.95), 20)


def one_sheet():
    """Move every small print onto the shared picture (art_offices.sheet_of_prints), and forget the materials nobody used."""
    rects = json.loads((ART / "office_sheet.json").read_text())
    two = {k: mat("Prints " + k, image=ART / "office_sheet.png", rough=r, coat=c, dirt=0.25, stain=0) for k, r, c in (("matt", 0.8, 0.0), ("gloss", 0.33, 0.3))}
    mine = {prints[n].name: (rects[n], two["gloss" if n in ("dial", "flags", "keys", "pass_back", "pass6", "pass11", "pass17", "safe", "charging") else "matt"]) for n in prints if n in rects}
    seen = set()
    for o in C.scene.objects:
        if o.type != "MESH" or o.data.name in seen:
            continue
        seen.add(o.data.name)
        d = o.data
        for i, m in enumerate(d.materials):
            if m and m.name in mine:
                (a, b, c, e), to = mine[m.name]
                lay = d.uv_layers["Tile"].data
                for p in d.polygons:
                    if p.material_index == i:
                        for l in p.loop_indices:
                            u, v = lay[l].uv
                            lay[l].uv = (a + (c - a) * min(1, max(0, u)), b + (e - b) * min(1, max(0, v)))
                d.materials[i] = to
    used = {m.name for o in C.scene.objects if o.type in ("MESH", "CURVE", "FONT") for m in o.data.materials if m}
    for n in list(MATS):
        if n not in used:
            del MATS[n]


shot("safe", (-6.35, 7.25, F + 1.25), (-7.45, 6.85, F + 0.5), 24)
shot("flower", (QX + 0.72, QY + 0.45, T + 0.30), (QX + 0.24, QY + 0.62, T + 0.10), 30, fstop=16)
shot("cap", (-5.30, MN - 1.1, F + 1.75), (-4.98, MN - 0.42, F + 1.55), 24)
shot("chairs", (-5.0, 2.9, F + 1.5), (-5.6, 1.9, F + 0.75), 22)
shot("ring", (W0 + 0.42, RY - 0.05, F + KH + 0.36), (RX, RY - 0.03, F + KH), 28, fstop=16)

one_sheet()
finish()
