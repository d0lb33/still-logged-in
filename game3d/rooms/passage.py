"""The passage between the Marlow's lobby and its auditorium. x -8.45..7.8, y 11.2..12.6, floor 0.16, ceiling 3.2.
The lobby's doors (y 11.1) are in lobby.py; the side exit's leaves, frame and transom (x -8.53) are in alley.py. The pairs into the house (y 12.7) are here."""
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from kit import *  # noqa: E402,F403

zone("passage", layers=("night", "lit"), exposure=1.15, kelvin_=3700, air=(0.010, 0.010, 0.011), haze=0.004)
import deco  # noqa: E402
from deco import *  # noqa: E402,F403

F, H = 0.16, 3.2
deco.F, deco.H = F, H
deco.dress(globals())
pic_glass, rubber = case_glass, plastic
rng = random.Random(2008)
PI = math.pi
XW, XE, YS, YN = -8.45, 7.8, 11.2, 12.6                      # west (the exit's frame), east, lobby side, house side
DOORS, GAP = (-2.6, 2.6), 1.04                               # the pairs, and half the hole each stands in

# ---------------------------------------------------------------- surfaces
cream = mat("Passage cream", "painted_plaster_wall", 2.2, (0.45, 0.365, 0.235), (0.5, 0.85), normal=0.8, dirt=0.6, stain=0.34, stain_scale=0.9)
smoked = mat("Smoked ceiling", "painted_plaster_wall", 2.6, (0.33, 0.265, 0.17), (0.6, 0.95), normal=0.7, dirt=0.5, stain=0.5, stain_scale=0.7)
burnt = [mat("Scorched wall " + s, "own_passage_scorch_" + s, 1.0, None, (0.0, 1.0), normal=1.0, dirt=0.45, stain=0.08) for s in ("north", "south")]
walked = mat("Walked carpet", "own_passage_carpet", 1.0, (0.095, 0.034, 0.026), (0.0, 1.0), normal=1.0, sheen=0.15, dirt=0.5, stain=0.25, stain_scale=0.8)
dado = mat("Oxblood boards", "painted_wooden_cabinet", 1.4, (0.130, 0.037, 0.027), (0.22, 0.5), normal=0.5, coat=0.35, dirt=0.6, wear=0.7, low=0.45, stain=0.3, stain_scale=1.5)
trim = mat("Oxblood trim", None, 1, (0.105, 0.026, 0.020), 0.32, coat=0.35, dirt=0.5, wear=0.8, low=0.4, stain=0.25, stain_scale=6)
pipe = mat("Painted pipe", None, 1, (0.30, 0.245, 0.16), 0.45, coat=0.2, dirt=0.7, wear=0.5, stain=0.35, stain_scale=4)
redpipe = mat("Sprinkler red", None, 1, (0.20, 0.026, 0.016), 0.42, coat=0.2, dirt=0.6, wear=0.8, stain=0.35, stain_scale=5)
lagging = mat("Lagging", "hessian_230", 0.5, (0.33, 0.28, 0.19), (0.7, 1.0), normal=0.9, dirt=0.7, stain=0.4, stain_scale=3)
iron = mat("Grey iron", None, 1, (0.055, 0.056, 0.054), 0.48, metal=0.5, dirt=0.5, wear=1.0, stain=0.3, stain_scale=8)
rusted = mat("Old chain", None, 1, (0.050, 0.034, 0.024), 0.62, metal=0.65, dirt=0.4, wear=1.4, stain=0.5, stain_scale=40)
zinc = mat("New link", None, 1, (0.62, 0.64, 0.66), 0.24, metal=1.0, dirt=0.2, stain=0.08, stain_scale=60)
ladder_m = mat("Ladder wood", "wood_table_worn", 0.9, (0.20, 0.115, 0.055), (0.45, 0.85), normal=0.8, grain=True, dirt=0.5, wear=0.6, stain=0.3)
ply = mat("Chair ply", "walnut_veneer", 0.9, (0.21, 0.098, 0.040), (0.22, 0.5), normal=0.4, coat=0.35, grain=True, dirt=0.4, wear=0.7)
hosecloth = mat("Hose canvas", "own_passage_hose", 1.0, None, (0.0, 1.0), normal=0.9, dirt=0.5, stain=0.2)
hosered = mat("Hose rubber", None, 1, (0.23, 0.022, 0.016), 0.42, coat=0.25, dirt=0.5, stain=0.25, stain_scale=12)
plaque_m = mat("Plaque", "own_passage_plaque", 1.0, None, (0.12, 1.0), metal=0.72, normal=1.0, dirt=0.15, stain=0.0)
mirror_m = mat("Convex mirror", None, 1, (0.88, 0.89, 0.90), 0.025, metal=1.0, dirt=0.0, stain=0.0)
petal = mat("Marigold", None, 1, (0.85, 0.27, 0.012), 0.7, dirt=0.55, stain=0.25, stain_scale=90)
white_p = mat("Daisy", None, 1, (0.78, 0.76, 0.70), 0.7, dirt=0.35, stain=0.1, stain_scale=60)
leaf = mat("Leaf", None, 1, (0.045, 0.110, 0.022), 0.55, dirt=0.4, stain=0.35, stain_scale=70)
wax = mat("Candle wax", None, 1, (0.72, 0.68, 0.58), 0.42, coat=0.2, dirt=0.2, stain=0.12, stain_scale=50)
jar_glass = glass("Jam jar", (0.99, 1.0, 0.99), 0.0)
jar_water = glass("Jar water", (0.90, 0.95, 0.90), 0.0, 0.01)
lamp_on = glow("Passage lamp", (1.0, 0.60, 0.28), 7, "lit")
lamp_ill = glow("Failing lamp", (1.0, 0.42, 0.13), 1.5, "lit")
lamp_off = mat("Dead lamp", None, 1, (0.30, 0.28, 0.23), 0.35, coat=0.6, dirt=0.5, stain=0.4, stain_scale=20)
SIGNS = ART / "passage_signs.png"
signs = mat("Passage signs", image=SIGNS, rough=0.5, dirt=0.3, stain=0)
exit_lit = mat("Exit box", image=SIGNS, rough=0.3, dirt=0, stain=0, emit=(1.6, "night"))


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



def sign(x, y, z, w, face, cell, m=signs, board=None):
    """A printed panel cut from the one picture. cell: x, y, w, h in its 2048 pixels."""
    cx, cy, cw, ch = cell
    h = w * ch / cw
    q = {"-y": (0, -1), "+y": (0, 1), "+x": (1, 0), "-x": (-1, 0)}[face]
    if board:
        t = board
        box(x + q[0] * t / 2, y + q[1] * t / 2, z - 0.002, t if q[0] else w + 0.004, t if q[1] else w + 0.004, h + 0.004, steel, 0.0015, "Sign plate")
        x, y = x + q[0] * (t + 0.0006), y + q[1] * (t + 0.0006)
    return crop(panel(x, y, z, w, h, m, face, "Sign"), cx / 2048 + 0.001, 1 - (cy + ch) / 2048 + 0.001, (cx + cw) / 2048 - 0.001, 1 - cy / 2048 - 0.001)


def flat(x0, x1, z0, z1, y, m, name="Wall"):
    """A piece of a long wall: the house side (y 12.6) looks south, the lobby side north."""
    p = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    return quad(p if y > 12 else p[::-1], m, name)


# ---------------------------------------------------------------- the shell
o = quad([(XW, YS - 0.02, F), (XE, YS - 0.02, F), (XE, YN, F), (XW, YN, F)], walked, "Carpet")
own(o, [((v.co.x + 9) / 4.25, (v.co.y - YS) / (YN - YS)) for v in o.data.vertices])
for cx in DOORS:                                             # it runs on under the house doors to a brass bar
    o = quad([(cx - GAP, YN, F), (cx + GAP, YN, F), (cx + GAP, 12.83, F), (cx - GAP, 12.83, F)], walked, "Carpet")
    own(o, [((v.co.x + 9) / 4.25, 0.02 + (v.co.y - YN) / 1.4) for v in o.data.vertices])
    for y in (YS + 0.012, 12.815):
        box(cx, y, F - 0.002, 2 * GAP - 0.09, 0.045, 0.007, brass, 0.003, "Door bar")
        for k in range(5):
            screw(cx - 0.8 + k * 0.4, y, F + 0.0045, "up", steel, 0.004)
quad([(XW, YN, H), (XE, YN, H), (XE, YS, H), (XW, YS, H)], smoked, "Ceiling")
BURN = -5.85                                                 # where the wall that burned meets the wall that did not
RAIL = F + 1.18
SPANS = ((XW, BURN), (BURN, DOORS[0] - GAP), (DOORS[0] + GAP, DOORS[1] - GAP), (DOORS[1] + GAP, XE))
for y, s in ((YN, 1), (YS, -1)):
    o = flat(XW, BURN, F, H, y, burnt[0 if s > 0 else 1], "Burned wall")
    u = lambda v: (v.co.x - XW) / (BURN - XW)
    own(o, [(u(v) if s > 0 else 1 - u(v), (v.co.z - F) / (H - F)) for v in o.data.vertices])
    for x0, x1 in SPANS[1:]:
        flat(x0, x1, F, H, y, cream)
    top = F + 2.52
    for cx in DOORS:
        flat(cx - GAP, cx + GAP, top, H, y, cream)


def boarding(x0, x1, y, z0, z1):
    """Beaded boards, 92 mm, each a hair proud or shy of the last. One mesh."""
    s = 1 if y > 12 else -1
    n = max(1, round((x1 - x0) / 0.092))
    w = (x1 - x0) / n
    prof = []
    for k in range(n):
        a, d = x0 + k * w, 0.014 + rng.uniform(-0.0012, 0.0012)
        prof += [(a + 0.0008, 0.006), (a + 0.004, d), (a + w - 0.016, d), (a + w - 0.0145, d - 0.005), (a + w - 0.012, d - 0.001), (a + w - 0.008, d + 0.0015), (a + w - 0.004, d - 0.001), (a + w - 0.0015, 0.006)]
    v = [(px, y - s * pd, z) for z in (z0, z1) for px, pd in prof]
    N = len(prof)
    return mesh(v, [(i, i + 1, N + i + 1, N + i) if s > 0 else (N + i, N + i + 1, i + 1, i) for i in range(N - 1)], dado, "Boarding", smooth=30)


for y in (YN, YS):
    s = 1 if y > 12 else -1
    for i, (x0, x1) in enumerate(SPANS):
        a = x0 + (0.125 if i in (2, 3) else 0)               # clear of the door casings
        b = x1 - (0.125 if i in (1, 2) else 0)
        w, c = b - a, (a + b) / 2
        if i:
            boarding(a, b, y, F + 0.14, RAIL)
            box(c, y - s * 0.017, RAIL - 0.006, w, 0.034, 0.030, trim, 0.008, "Dado rail", 3)
            box(c, y - s * 0.010, RAIL - 0.030, w, 0.020, 0.026, trim, 0.006, "Dado rail")
            box(c, y - s * 0.013, F, w, 0.026, 0.15, trim, 0.007, "Skirting", 3)
        else:                                                # plain square skirting on the mended part, bought later
            box(c, y - s * 0.009, F, w, 0.018, 0.115, trim, 0.003, "New skirting")
    box((XW + XE) / 2, y - s * 0.018, H - 0.055, XE - XW, 0.036, 0.056, smoked, 0.014, "Cornice", 3)
    # the strut and the conduit that hide the join
    box(BURN, y - s * 0.014, F, 0.050, 0.028, H - F - 0.05, trim, 0.005, "Join strip")
    # casings round each pair
    for cx in DOORS:
        for q in (-1, 1):
            box(cx + q * (GAP + 0.045), y - s * 0.014, F, 0.13, 0.030, 2.60, trim, 0.009, "Casing", 3)
            box(cx + q * (GAP + 0.095), y - s * 0.024, F, 0.030, 0.026, 2.64, trim, 0.008, "Casing edge", 3)
            box(cx + q * (GAP + 0.045), y - s * 0.018, F, 0.142, 0.040, 0.20, trim, 0.008, "Casing block")
        box(cx, y - s * 0.014, F + 2.50, 2 * GAP + 0.22, 0.030, 0.13, trim, 0.009, "Casing", 3)
        box(cx, y - s * 0.026, F + 2.61, 2 * GAP + 0.27, 0.052, 0.034, trim, 0.009, "Casing cap", 3)
# the lobby's own frames are only finished on the lobby's side: line the holes from here
for cx in DOORS:
    for q in (-1, 1):
        box(cx + q * 0.987, 11.184, F, 0.128, 0.066, 2.53, trim, 0.004, "Lobby door lining")
    box(cx, 11.184, F + 2.378, 2.10, 0.066, 0.152, trim, 0.004, "Lobby door lining")
# east end: a blind wall
quad([(XE, YN, F), (XE, YS, F), (XE, YS, H), (XE, YN, H)], cream, "Wall")
# west: the exit's own frame fills the end up to 2.98; over it, wall, and a bead to close the gap
quad([(XW, YS, 2.98), (XW, YN, 2.98), (XW, YN, H), (XW, YS, H)], cream, "Wall")
for y in (YS + 0.009, YN - 0.009):
    box(XW + 0.012, y, F, 0.026, 0.018, 2.83, trim, 0.004, "Frame bead")
box(XW + 0.012, (YS + YN) / 2, 2.965, 0.026, YN - YS, 0.022, trim, 0.004, "Frame bead")
box(XW + 0.02, (YS + YN) / 2, F - 0.004, 0.06, YN - YS - 0.04, 0.008, brass, 0.003, "Exit bar")

# ---------------------------------------------------------------- the pairs into the house
for cx, n in zip(DOORS, ("west", "east")):
    for q in (-1, 1):
        box(cx + q * 0.98, 12.70, F, 0.116, 0.26, 2.52, trim, 0.005, "House door jamb")
    box(cx, 12.70, F + 2.38, 2 * 0.98 + 0.116, 0.26, 0.14, trim, 0.005, "House door head")
    door_pair(cx, 12.7, F, 0.92, 2.36, porthole_leaf, "house_" + n, 88, "door.house." + n, "Auditorium doors", "door.swing")
    sign(cx, YN - 0.030, F + 2.522, 0.34, "-y", (420, 700, 900, 230))


# ================================================================ PIPES
def run(pts, r, m, name="Pipe", res=4):
    return tube(pts, r, m, name, res=res)


def bend(a, b, c, r=0.07, n=5):
    """Corner b rounded off between a and c."""
    a, b, c = Vector(a), Vector(b), Vector(c)
    p, q = b + (a - b).normalized() * r, b + (c - b).normalized() * r
    return [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q) for t in np.linspace(0, 1, n)]


def piped(pts, r, m, name="Pipe", corner=0.07, res=4):
    path = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        path += bend(a, b, c, corner)
    return run(path + [pts[-1]], r, m, name, res)


def collar(p, axis, r, m, long=0.045, fat=1.32):
    """A threaded coupling: eight flats and a rolled lip."""
    rot = {"x": (0, PI / 2, 0), "y": (PI / 2, 0, 0), "z": (0, 0, 0)}[axis]
    return lathe([(r, -long / 2), (r * fat, -long / 2), (r * fat, -long / 2 + 0.008), (r * fat * 0.94, -long / 2 + 0.010), (r * fat * 0.94, long / 2 - 0.010), (r * fat, long / 2 - 0.008), (r * fat, long / 2), (r, long / 2)], m, "Coupling", 16, 40, loc=p, rot=rot)


def flange(p, axis, r, m):
    rot = {"x": (0, PI / 2, 0), "y": (PI / 2, 0, 0), "z": (0, 0, 0)}[axis]
    lathe([(r, -0.022), (r * 1.25, -0.020), (r * 1.3, -0.012), (r * 2.0, -0.012), (r * 2.0, -0.001), (r * 1.96, 0), (r * 2.0, 0.001), (r * 2.0, 0.012), (r * 1.3, 0.012), (r * 1.25, 0.020), (r, 0.022)], m, "Flange", 28, 35, loc=p, rot=rot)
    for k in range(6):
        a = k * PI / 3 + 0.3
        u, v = r * 1.64 * math.cos(a), r * 1.64 * math.sin(a)
        for s in (-0.017, 0.017):
            c = {"x": (p[0] + s, p[1] + u, p[2] + v), "y": (p[0] + u, p[1] + s, p[2] + v), "z": (p[0] + u, p[1] + v, p[2] + s)}[axis]
            lathe([(0.0001, -0.005), (0.0085, -0.005), (0.0085, 0.005), (0.0001, 0.005)], iron, "Bolt", 6, 20, loc=c, rot=rot)


def hanger(x, y, z, r):
    """A strap from the ceiling round a pipe that runs along x."""
    ribbon([(x, y + (r + 0.002) * math.sin(a), z - (r + 0.002) * math.cos(a)) for a in np.linspace(-2.6, 2.6, 15)], (1, 0, 0), 0.026, iron, "Pipe strap", None, 0.002)
    tube([(x, y, z + r), (x, y, H)], 0.005, iron, "Pipe rod", res=2)
    lathe([(0.0001, -0.012), (0.018, -0.011), (0.021, 0)], iron, "Rod plate", 16, loc=(x, y, H))


Z1, Y1 = 3.035, 12.30                                        # the sprinkler main, red, with a head every three metres
run([(XW + 0.28, Y1, Z1), (XE, Y1, Z1)], 0.030, redpipe, "Sprinkler main", 5)
lathe([(0.030, -0.02), (0.040, -0.018), (0.040, 0.012), (0.026, 0.026), (0.0001, 0.030)][::-1], redpipe, "Pipe cap", 20, loc=(XW + 0.28, Y1, Z1), rot=(0, -PI / 2, 0))
for x in np.arange(-6.9, 7.6, 3.05):
    collar((x, Y1, Z1), "x", 0.030, redpipe, 0.085)
    lathe([(0.016, 0.0), (0.016, -0.030), (0.0001, -0.030)][::-1], redpipe, "Drop", 14, loc=(x, Y1, Z1 - 0.026))
    lathe([(0.0001, -0.052), (0.023, -0.052), (0.024, -0.0505), (0.0001, -0.049)], brass, "Deflector", 20, loc=(x, Y1, Z1 - 0.030))
    for q in (-1, 1):
        tube([(x + q * 0.007, Y1, Z1 - 0.055), (x + q * 0.013, Y1, Z1 - 0.066), (x + q * 0.003, Y1, Z1 - 0.080)], 0.0022, brass, "Sprinkler arm", res=2)
    lathe([(0.0001, -0.012), (0.0035, -0.010), (0.0035, 0.010), (0.0001, 0.012)], hosered, "Sprinkler bulb", 8, loc=(x, Y1, Z1 - 0.067))
for x in (-7.6, -5.4, -3.2, -1.0, 1.3, 3.5, 5.6, 7.3):
    hanger(x, Y1, Z1, 0.030)
# heating: flow lagged, return bare; both turn down the wall where the fire stopped
PX = BURN + 0.16
piped([(XE, 11.36, 3.02), (PX, 11.36, 3.02), (PX, 11.265, 3.02 - 0.0), (PX, 11.265, F)], 0.021, pipe, "Return pipe", 0.05)
for x0, x1 in ((-5.2, -3.35), (-3.30, -0.65), (-0.60, 2.1), (2.16, 4.7)):       # lagging in lengths, sagging, tied with wire
    n = 14
    P = [[(x0 + (x1 - x0) * i / n, 11.50 + (0.046 + 0.003 * math.sin(i * 2.7 + k * 1.3)) * math.cos(a), 3.03 + (0.046 + 0.003 * math.cos(i * 1.9 + k)) * math.sin(a)) for k, a in enumerate(np.linspace(0, 2 * PI, 15))] for i in range(n + 1)]
    disown(grid([r[::-1] for r in P], lagging, "Lagging"))
    for i in range(1, 6):
        x = x0 + (x1 - x0) * i / 6
        tube([(x + 0.004 * math.sin(a * 2), 11.50 + 0.0492 * math.cos(a), 3.03 + 0.0492 * math.sin(a)) for a in np.linspace(0, 2 * PI, 18, endpoint=False)], 0.0012, steel, "Lagging wire", closed=True, res=1)
piped([(XE, 11.50, 3.03), (PX + 0.13, 11.50, 3.03), (PX + 0.13, 11.275, 3.03), (PX + 0.13, 11.275, F)], 0.026, pipe, "Flow pipe", 0.07)
for z in (0.75, 1.95, 2.72):
    collar((PX + 0.13, 11.275, z), "z", 0.026, pipe)
    collar((PX, 11.265, z - 0.13), "z", 0.021, pipe, 0.038)
    box(PX + 0.065, 11.212, z + 0.18, 0.20, 0.022, 0.030, iron, 0.004, "Pipe clip")
flange((PX + 0.13, 11.275, 1.46), "z", 0.026, pipe)
lathe([(0.026, -0.06), (0.036, -0.05), (0.040, 0), (0.036, 0.05), (0.026, 0.06)], brass, "Valve body", 20, loc=(PX + 0.13, 11.275, 1.62))        # and a wheel nobody has turned since
tube([(PX + 0.13, 11.275, 1.62), (PX + 0.13, 11.395, 1.62)], 0.010, brass, "Valve stem", res=3)
tube([(PX + 0.13 + 0.052 * math.cos(a), 11.385, 1.62 + 0.052 * math.sin(a)) for a in np.linspace(0, 2 * PI, 24, endpoint=False)], 0.0065, hosered, "Valve wheel", closed=True, res=3)
for a in (0.4, 0.4 + 2 * PI / 3, 0.4 + 4 * PI / 3):
    tube([(PX + 0.13, 11.385, 1.62), (PX + 0.13 + 0.050 * math.cos(a), 11.385, 1.62 + 0.050 * math.sin(a))], 0.0045, hosered, "Valve spoke", res=2)
hangs = [-4.6, -2.2, 0.4, 3.0, 5.4, 7.2]
for x in hangs:
    box(x, 11.43, 2.955, 0.030, 0.24, 0.006, iron, 0.001, "Pipe tray")
    for y in (11.315, 11.555):
        tube([(x, y, 2.955), (x, y, H)], 0.004, iron, "Tray rod", res=2)


# ================================================================ LIGHTS
def bulkhead(x, y, z, face, m, state, bent=False):
    """An iron ship's light: oval back, ribbed glass, three bars and a hoop."""
    ps = []
    ov = lambda s, d: [(s * 0.082 * math.cos(a), -d, s * 0.125 * math.sin(a)) for a in np.linspace(0, 2 * PI, 33)]
    ps.append(disown(grid([ov(1.0, 0.0), ov(1.06, 0.004), ov(1.06, 0.030), ov(1.0, 0.040), ov(0.90, 0.042), ov(0.88, 0.036)][::-1], iron, "Lamp back", smooth=40)))
    rib = [ov(0.88, 0.036), ov(0.87, 0.055), ov(0.80, 0.076), ov(0.62, 0.090), ov(0.34, 0.097), ov(0.001, 0.099)]
    for j in range(1, 5):
        rib[j] = [(p[0] * (1 + 0.022 * (i % 2)), p[1] - 0.0015 * (i % 2), p[2] * (1 + 0.022 * (i % 2))) for i, p in enumerate(rib[j])]
    ps.append(disown(grid(rib[::-1], m, "Lamp lens")))
    k = 0.93
    ps.append(tube([(p[0] * k / 0.9, -0.044, p[2] * k / 0.9) for p in ov(0.9, 0)][:-1], 0.0042, iron, "Lamp ring", closed=True, res=3))
    for q in (-0.040, 0, 0.040):
        h = 0.125 * 0.93 * math.sqrt(1 - (q / 0.079) ** 2)
        dz = 0.012 if bent and q > 0 else 0
        ps.append(tube(smoothpath([(q, -0.044, -h), (q, -0.088, -h * 0.72), (q + dz, -0.107, 0), (q, -0.088, h * 0.72), (q, -0.044, h)], 4), 0.0036, iron, "Lamp bar", res=2))
    for q in (-1, 1):
        ps.append(lathe([(0.0001, 0.008), (0.006, 0.006), (0.007, 0)], brass, "Lamp screw", 10, loc=(0, -0.040, q * 0.121), rot=(PI / 2, 0, 0)))
    ps.append(lathe([(0.013, 0.0), (0.016, 0.004), (0.016, 0.030), (0.013, 0.034)], iron, "Gland", 16, loc=(0, -0.018, 0.128)))
    group("Bulkhead " + state, (x, y, z), TURN[face], ps)
    s = 1 if face == "-y" else -1
    piped([(x, y - s * 0.018, z + 0.15), (x, y - s * 0.018, H - 0.12)], 0.0095, iron, "Lamp conduit", res=3)
    lathe([(0.0001, 0.034), (0.034, 0.032), (0.038, 0.026), (0.038, 0)], iron, "Junction", 24, loc=(x, y, H - 0.10), rot=(PI / 2 * s, 0, 0))


LZ = F + 2.22
bulkhead(-0.35, YN, LZ, "-y", lamp_on, "working")
light("point", (-0.35, YN - 0.16, LZ), 2650, 58, "lit", 0.07, name="passage.lamp")
light("point", (4.9, 11.9, 2.6), 2600, 15, "lit", 0.4)
light("point", (-4.7, 11.9, 2.7), 2600, 8, "lit", 0.4)
light("point", (-7.5, 11.9, 2.5), 2500, 12, "lit", 0.4)
light("point", (-0.35, 11.9, 2.75), 2600, 11, "lit", 0.35)
bulkhead(-7.10, YS, LZ, "+y", lamp_ill, "failing", True)
light("point", (-7.10, YS + 0.16, LZ), 2150, 15.0, "lit", 0.07, name="passage.dying")
bulkhead(5.55, YN, LZ, "-y", lamp_off, "dead")
use("bulkhead", (-7.10, YS + 0.05, LZ), (0.26, 0.24, 0.34), "Failing lamp", 2.2)
sound("dying", (-7.10, YS + 0.1, LZ), "lamp.flicker", 0.45)
sound("pipes", (PX, 11.4, 2.4), "pipe.tick", 0.25)
sound("alleyrain", (XW, 11.9, 2.0), "rain.door", 0.5)
for y0 in (YN,):                                             # cable clipped along between the lamps, sagging where a clip has gone
    pts = [(-0.31, y0 - 0.012, H - 0.10)]
    for k in range(1, 15):
        x = -0.35 + k * 0.42
        pts.append((x, y0 - 0.012, H - 0.085 - (0.030 if k % 5 == 3 else 0.0) - 0.004 * math.sin(k * 2)))
    bez(pts[:15], 0.0042, plastic, "Cable", 1, 3)

# the way out, lit: a red box over the frame, on its own battery
box(XW + 0.052, 11.9, 3.012, 0.090, 0.330, 0.150, iron, 0.006, "Exit box", 3)
sign(XW + 0.0985, 11.9, 3.022, 0.300, "+x", (0, 0, 1024, 420), exit_lit)
light("area", (XW + 0.115, 11.9, 3.085), (1.0, 0.07, 0.03), 1.6, "night", 0.28, aim=(-7.0, 11.9, 1.4), size_y=0.10, name="exit.sign")


# ================================================================ THE WEST END
PLX, PLZ = -7.80, 1.60
box(PLX, YN - 0.0025, PLZ - 0.037, 0.300, 0.005, 0.074, brass, 0.0012, "Plaque edge", 3)
panel(PLX, YN - 0.0052, PLZ - 0.0360, 0.2980, 0.0720, plaque_m, "-y", "Plaque")
for q in (-1, 1):
    for r in (-1, 1):
        screw(PLX + q * 0.1385, YN - 0.0053, PLZ + r * 0.0265, "-y", brass, 0.0036)
use("plaque", (PLX, YN - 0.03, PLZ), (0.32, 0.08, 0.10), "Brass plaque", 1.7)
SZ = 1.315                                                   # a shelf somebody put up under it with a level and good screws
box(PLX, YN - 0.062, SZ - 0.018, 0.42, 0.124, 0.018, ply, 0.004, "Shelf", 3)
for q in (-0.15, 0.15):
    extr([(YN - 0.001, SZ - 0.018), (YN - 0.100, SZ - 0.018), (YN - 0.092, SZ - 0.030), (YN - 0.018, SZ - 0.105), (YN - 0.001, SZ - 0.115)], PLX + q - 0.008, PLX + q + 0.008, ply, 0.002, "Shelf bracket", 2)


def flowers(x, y, z):
    """A jam jar, washed; water to the shoulder; marigolds and daisies bought today."""
    lathe([(0.0001, 0.0), (0.030, 0.0), (0.034, 0.004), (0.0345, 0.082), (0.031, 0.092), (0.029, 0.095), (0.029, 0.112), (0.0305, 0.1135), (0.028, 0.1135), (0.0275, 0.110)], jar_glass, "Jar", 40, loc=(x, y, z))
    for h_ in (0.099, 0.104, 0.109):
        lathe([(0.0290, -0.0014), (0.0303, 0.0), (0.0290, 0.0014)], jar_glass, "Jar thread", 32, loc=(x, y, z + h_))
    lathe([(0.0325, 0.0015), (0.0315, 0.0), (0.0001, 0.0)][::-1], jar_water, "Jar water", 32, loc=(x, y, z + 0.0785))
    g = random.Random(1991)
    heads = [("m", 0.00, 0.215, 0.028), ("m", 1.55, 0.170, 0.026), ("m", 3.6, 0.185, 0.0245), ("m", 5.2, 0.150, 0.022), ("d", 0.8, 0.205, 0.020), ("d", 2.5, 0.232, 0.019), ("d", 4.4, 0.212, 0.020), ("d", 5.9, 0.186, 0.018), ("d", 3.0, 0.148, 0.018)]
    for i, (kind, a, h_, r) in enumerate(heads):
        out = 0.012 if i == 0 else 0.050 + 0.016 * math.sin(i * 2.1)
        ax = Vector((math.cos(a), math.sin(a) * 0.62 - 0.25, 0))
        tip = Vector((x, y - 0.004, z + h_)) + ax * out
        foot = Vector((x, y, z + 0.010)) - ax * 0.018
        rim = Vector((x, y, z + 0.112)) + ax * 0.018
        st = smoothpath([tuple(foot), tuple(rim), tuple((rim + tip) / 2 + Vector((0, 0, 0.008))), tuple(tip)], 5)
        tube(st, 0.0016 if kind == "m" else 0.0011, leaf, "Stem", res=2)
        d = (Vector(st[-1]) - Vector(st[-4])).normalized() + Vector((0, -0.55, 0.15))
        q = d.normalized().to_track_quat("Z", "Y").to_euler()
        e = put(None, "Head", tuple(tip), tuple(q))
        bits = []
        if kind == "m":                                      # frilled petals, ring over ring, folding inward
            for k, (n, rad, tilt, up) in enumerate(((13, 1.0, 0.10, 0.000), (12, 0.86, 0.38, 0.003), (11, 0.70, 0.66, 0.006), (9, 0.52, 0.95, 0.009), (7, 0.34, 1.20, 0.011), (5, 0.18, 1.40, 0.012))):
                for j in range(n):
                    b = 2 * PI * (j + 0.5 * (k % 2)) / n + g.uniform(-0.1, 0.1)
                    c, s = math.cos(b), math.sin(b)
                    L, W = r * rad * g.uniform(0.92, 1.08), r * 0.36
                    t = tilt + g.uniform(-0.1, 0.1)
                    v = []
                    for vv in (0.12, 0.6, 1.0):
                        for uu in (-1, -0.33, 0.33, 1):
                            rr = L * vv
                            fr = 0.0022 * math.sin(uu * 7 + j) * vv
                            px, pz = rr * math.cos(t), up + rr * math.sin(t) * 0.75 + fr - 0.004 * vv * vv * (1 - tilt / 1.4)
                            wy = W * uu * (0.35 + 0.65 * vv)
                            v.append((px * c - wy * s, px * s + wy * c, pz))
                    f = [(m_ * 4 + u_, m_ * 4 + u_ + 1, m_ * 4 + u_ + 5, m_ * 4 + u_ + 4) for m_ in range(2) for u_ in range(3)]
                    bits.append((v, f))
            o = soup(bits, petal, "Marigold", 60)
            o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0003
            o.parent = e
            lathe([(0.0001, -0.014), (0.004, -0.013), (0.0085, -0.004), (0.0095, 0.002), (0.006, 0.003)], leaf, "Calyx", 12).parent = e
        else:
            for j in range(17):
                b = 2 * PI * j / 17 + g.uniform(-0.05, 0.05)
                c, s = math.cos(b), math.sin(b)
                L, W, dz = r * g.uniform(0.9, 1.05), r * 0.135, g.uniform(-0.003, 0.001)
                v = []
                for vv in (0.22, 0.6, 0.92, 1.0):
                    for uu in (-1, 0, 1):
                        wy = W * uu * (0.55 + 0.6 * math.sin(vv * 2.2)) * (0.55 if vv == 1 else 1)
                        v.append((L * vv * c - wy * s, L * vv * s + wy * c, 0.001 + dz * vv + 0.0012 * abs(uu)))
                bits.append((v, [(m_ * 3 + u_, m_ * 3 + u_ + 1, m_ * 3 + u_ + 4, m_ * 3 + u_ + 3) for m_ in range(3) for u_ in range(2)]))
            o = soup(bits, white_p, "Daisy", 60)
            o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0003
            o.parent = e
            lathe([(r * 0.30, 0.0005), (r * 0.27, 0.0035), (r * 0.14, 0.0050), (0.0001, 0.0045)], petal, "Daisy eye", 14).parent = e
            lathe([(0.0001, -0.005), (0.003, -0.004), (0.0045, 0.0)], leaf, "Calyx", 8).parent = e
    for i in range(11):                                      # leaves, up through the collar and over the rim
        a, L, h_ = i * 2.4, g.uniform(0.045, 0.075), g.uniform(0.105, 0.150)
        c, s = math.cos(a), math.sin(a) * 0.7
        P = []
        for j in range(6):
            t = j / 5
            w = L * 0.17 * math.sin(PI * min(1, 0.06 + t * 0.94)) ** 0.8
            m_ = Vector((x + c * (0.014 + L * t), y + s * (0.014 + L * t) - 0.004, z + h_ + L * (0.75 * t - 0.85 * t * t)))
            sd = Vector((-s, c, 0)).normalized()
            P.append([tuple(m_ + sd * w * u + Vector((0, 0, abs(u) * w * 0.4 + 0.0012 * math.sin(j * 3 + u * 2)))) for u in (-1, 0, 1)])
        disown(grid(P, leaf, "Leaf", thick=0.0004))


flowers(PLX - 0.115, YN - 0.066, SZ)
use("flowers", (PLX - 0.115, YN - 0.07, SZ + 0.13), (0.18, 0.18, 0.28), "Fresh flowers")


def tealight(x, y, z, rot=(0, 0, 0), burned=0.5, wick=0.004):
    e = put(None, "Tea light", (x, y, z), rot)
    top = 0.0125 - 0.006 * burned
    for o in (lathe([(0.0001, 0.0), (0.0180, 0.0), (0.0190, 0.001), (0.0192, 0.0140), (0.0186, 0.0140), (0.0184, 0.0015), (0.0001, 0.0012)], steel, "Tea light tin", 28),
              lathe([(0.0183, top + 0.0012), (0.0160, top), (0.005, top - 0.0012), (0.0001, top - 0.0008)], wax, "Tea light wax", 24),
              tube([(0, 0, top - 0.001), (0.0006, 0.0002, top + wick * 0.6), (0.0016, 0.0006, top + wick)], 0.0007, plastic, "Wick", res=1)):
        o.parent = e


CUX, CUY = PLX + 0.085, YN - 0.062
lathe([(0.0001, 0.004), (0.0260, 0.004), (0.0268, 0.0), (0.0280, 0.0), (0.0385, 0.086), (0.0400, 0.0875), (0.0390, 0.0895), (0.0375, 0.0880), (0.0272, 0.008), (0.0001, 0.0075)], paper, "Paper cup", 40, loc=(CUX, CUY, SZ))
for dx, dy, dz, r in ((0.002, 0.004, 0.012, (0.1, 0.05, 0)), (-0.004, -0.003, 0.028, (-0.35, 0.2, 0.4)), (0.006, 0.004, 0.046, (0.30, -0.35, 1.2)), (-0.008, -0.004, 0.064, (0.42, 0.45, 0.3))):
    tealight(CUX + dx, CUY + dy, SZ + dz, r, 0.8, 0.003)
tealight(PLX - 0.010, YN - 0.050, SZ, burned=0.95, wick=0.0025)
tealight(PLX + 0.158, YN - 0.078, SZ, (0, 0, 1.0), 0.75, 0.004)
use("tealights", (CUX, CUY, SZ + 0.05), (0.13, 0.13, 0.13), "Tea lights, out")

# the chain on its hook, and the notice over it
HX, HZ = -7.98, 1.50
box(HX, YS + 0.004, HZ - 0.035, 0.045, 0.008, 0.11, iron, 0.004, "Hook plate", 3)
for q in (-0.022, 0.062):
    screw(HX, YS + 0.0082, HZ + q, "+y", steel, 0.005)
tube(smoothpath([(HX, YS + 0.008, HZ + 0.020), (HX, YS + 0.040, HZ + 0.008), (HX, YS + 0.062, HZ + 0.012), (HX, YS + 0.074, HZ + 0.036)], 5), 0.0055, iron, "Hook", res=4)


def chain(x, y, z):
    """Forty welded links in a loop over the hook, their ends shut in a padlock. One link is newer than the others."""
    ll, lw, r = 0.0375, 0.0235, 0.0033                       # outside length and width, wire
    drop, half = 0.44, 0.026
    path = smoothpath([(0.004, 0, -drop), (half * 0.95, 0.004, -drop * 0.72), (half * 1.1, 0.002, -drop * 0.35), (half * 0.72, 0.0, -0.045), (0.010, 0.0, -0.002), (-0.010, 0.0, -0.002), (-half * 0.72, 0.0, -0.045), (-half * 1.2, 0.002, -drop * 0.35), (-half * 0.9, 0.006, -drop * 0.70), (-0.004, 0, -drop + 0.004)], 40)
    P = [Vector(p) for p in path]
    s = [0.0]
    for a, b in zip(P, P[1:]):
        s.append(s[-1] + (b - a).length)
    pitch = ll - 2 * r - 0.0004
    n = int(s[-1] // pitch)
    at = lambda q: (lambda i: P[i].lerp(P[i + 1], (q - s[i]) / max(1e-9, s[i + 1] - s[i])))(min(len(P) - 2, max(0, int(np.searchsorted(s, q)) - 1)))
    ps = []
    for k in range(n):
        q = (k + 0.5) * s[-1] / n
        c, d = at(q), (at(min(s[-1], q + 0.006)) - at(max(0, q - 0.006))).normalized()
        side = d.cross(Vector((0, 1, 0))).normalized()
        nrm = side.cross(d)
        t = 0.785 + (PI / 2 if k % 2 else 0) + 0.10 * math.sin(k * 1.9)
        w = side * math.cos(t) + nrm * math.sin(t)
        a, b = ll / 2 - lw / 2, lw / 2 - r
        ring_ = [c + d * (a + b * math.sin(u)) + w * b * math.cos(u) for u in np.linspace(0, PI, 8)] + [c - d * (a + b * math.sin(u)) - w * b * math.cos(u) for u in np.linspace(0, PI, 8)]
        ps.append(tube([tuple(p) for p in ring_], r, zinc if k == 10 else rusted, "Link", closed=True, res=2))
    # the padlock, brass, its shackle through the two end links
    zz = -drop - 0.052
    ps.append(box(0, 0, zz, 0.044, 0.018, 0.036, brass, 0.0035, "Padlock", 4))
    for k in range(5):
        ps.append(box(0, 0, zz + 0.0055 + k * 0.006, 0.0446, 0.0186, 0.0007, iron, 0, "Padlock seam"))
    ps.append(tube(smoothpath([(-0.0145, 0, zz + 0.034), (-0.0145, 0, zz + 0.050), (-0.0095, 0, zz + 0.0605), (0, 0, zz + 0.0645), (0.0095, 0, zz + 0.0605), (0.0145, 0, zz + 0.050), (0.0145, 0, zz + 0.034)], 4), 0.0037, steel, "Shackle", res=4))
    ps.append(lathe([(0.0001, 0.0012), (0.0050, 0.0010), (0.0056, 0)], steel, "Keyway", 14, loc=(0, 0, zz - 0.0002), rot=(PI, 0, 0)))
    return group("Chain", (x, y, z), (0, 0, 0.12), ps)


ch = chain(HX, YS + 0.050, HZ + 0.022)
node("chain", [ch], (HX, YS + 0.050, HZ + 0.016))
use("chain", (HX, YS + 0.05, HZ - 0.23), (0.14, 0.12, 0.58), "Chain and padlock", 1.6, None, "chain", True)
sign(-7.42, YS, 1.52, 0.38, "+y", (1024, 320, 1024, 360), board=0.004)
for q in (-1, 1):
    for r in (0.012, 0.122):
        screw(-7.42 + q * 0.178, YS + 0.0048, 1.52 + r, "+y", steel, 0.0036)
use("notice", (-7.42, YS + 0.02, 1.59), (0.40, 0.08, 0.16), "Door notice")
use("bars", (XW + 0.02, 11.9, 1.125), (0.14, 1.10, 0.20), "Push bars", 1.6, "incident")
use("scorch", (-7.0, YN - 0.02, 1.95), (0.9, 0.08, 0.5), "Marks under the paint", 1.8)

# ---------------------------------------------------------------- the convex mirror at the corner by the lobby doors
MX, MY_, MZ = -3.95, 12.36, 2.50
desk, way = Vector((0, 8.0, 1.76)) - Vector((MX, MY_, MZ)), Vector((-8.4, 11.9, 1.15)) - Vector((MX, MY_, MZ))
nrm = (desk.normalized() + way.normalized()).normalized()
R, D = 0.21, 0.050
SR = (R * R + D * D) / (2 * D)
cap = [(SR * math.sin(a), SR * math.cos(a) - (SR - D)) for a in np.linspace(math.asin(R / SR), 0.0002, 18)]
turn = nrm.to_track_quat("Z", "Y").to_euler()
e = put(None, "Convex mirror", (MX, MY_, MZ), tuple(turn))
for o in (lathe(cap, mirror_m, "Mirror face", 64, 180), lathe([(R - 0.004, 0.004), (R + 0.002, 0.009), (R + 0.012, 0.006), (R + 0.014, -0.006), (R + 0.004, -0.014), (R - 0.02, -0.012)][::-1], plastic, "Mirror rim", 64), lathe([(R, -0.011), (R * 0.6, -0.022), (0.03, -0.028), (0.03, -0.045), (0.0001, -0.046)][::-1], iron, "Mirror back", 40)):
    o.parent = e
C.view_layer.update()
b = e.matrix_world @ Vector((0, 0, -0.045))
tube([tuple(b), (MX + 0.01, YN - 0.012, MZ + 0.055)], 0.009, iron, "Mirror arm", res=3)
v, f = ball(tuple(b), 0.017, 8, 14)
mesh(v, f, iron, "Mirror joint", smooth=180)
box(MX + 0.01, YN - 0.006, MZ + 0.005, 0.07, 0.012, 0.10, iron, 0.004, "Mirror plate", 3)
for q in (-0.022, 0.022):
    for r in (0.018, 0.092):
        screw(MX + 0.01 + q, YN - 0.0122, MZ + r, "-y", steel, 0.005)
use("mirror", (MX, MY_, MZ), (0.46, 0.34, 0.46), "Convex mirror", 2.4)

# ================================================================ THE LONG MIDDLE
# hose reel
RX, RZ = -4.86, 1.32
q = (PI / 2, 0, 0)
box(RX, YN - 0.012, RZ - 0.16, 0.16, 0.024, 0.32, hosered, 0.006, "Reel bracket", 3)
lathe([(0.0001, 0.215), (0.020, 0.214), (0.024, 0.208), (0.024, 0)], iron, "Reel axle", 20, loc=(RX, YN, RZ), rot=q)
for d in (0.045, 0.190):
    lathe([(0.060, -0.0015), (0.265, -0.0015), (0.272, -0.006), (0.278, -0.002), (0.276, 0.004), (0.268, 0.0035), (0.060, 0.0025)], hosered, "Reel disc", 56, loc=(RX, YN - d, RZ), rot=q)
    lathe([(0.026, 0.010), (0.060, 0.006), (0.066, 0)], hosered, "Reel hub", 28, loc=(RX, YN - d, RZ), rot=q)
    for k in range(6):                                       # pressed ribs
        a = k * PI / 3 + 0.2
        tube([(RX + 0.075 * math.cos(a), YN - d - 0.001, RZ + 0.075 * math.sin(a)), (RX + 0.245 * math.cos(a), YN - d - 0.001, RZ + 0.245 * math.sin(a))], 0.007, hosered, "Reel rib", res=2)
for j in range(6):
    for i in range(5):
        rr, d = 0.115 + 0.0235 * j, 0.066 + 0.0255 * i + 0.012 * (j % 2) * (1 if i < 4 else 0.3)
        tube([(RX + (rr + 0.0012 * math.sin(a * 3 + j + i)) * math.cos(a), YN - d, RZ + rr * math.sin(a)) for a in np.linspace(0, 2 * PI, 34, endpoint=False)], 0.0122, plastic, "Reel hose", closed=True, res=2)
tail = smoothpath([(RX + 0.236, YN - 0.12, RZ + 0.02), (RX + 0.243, YN - 0.125, RZ - 0.12), (RX + 0.235, YN - 0.13, RZ - 0.34), (RX + 0.170, YN - 0.12, RZ - 0.47), (RX + 0.075, YN - 0.09, RZ - 0.44), (RX + 0.050, YN - 0.06, RZ - 0.34)], 7)
tube(tail, 0.0122, plastic, "Reel hose", res=3)
lathe([(0.0135, 0.0), (0.0165, 0.004), (0.0165, 0.030), (0.0135, 0.036), (0.0125, 0.070), (0.0190, 0.076), (0.0190, 0.092), (0.0105, 0.100), (0.0075, 0.150), (0.0092, 0.156), (0.0070, 0.158)], brass, "Nozzle", 24, loc=(RX + 0.049, YN - 0.0590, RZ - 0.345), rot=(0.12, -0.10, 0))
box(RX + 0.045, YN - 0.028, RZ - 0.265, 0.05, 0.056, 0.022, iron, 0.004, "Nozzle clip")
piped([(RX - 0.02, YN - 0.10, RZ), (RX - 0.02, YN - 0.035, RZ), (RX - 0.38, YN - 0.035, RZ), (RX - 0.38, YN - 0.035, Z1 - 0.02), (RX - 0.38, Y1 + 0.02, Z1)], 0.0125, redpipe, "Reel feed", 0.045)
collar((RX - 0.38, YN - 0.035, 1.9), "z", 0.0125, redpipe, 0.04)
sign(RX, YN, 1.72, 0.34, "-y", (0, 440, 1000, 190), board=0.003)
tube([(RX - 0.09, YN - 0.200, RZ - 0.02), (RX - 0.098, YN - 0.200, RZ - 0.14)], 0.0008, steel, "Tag string", res=1)
o = sign(RX - 0.098, YN - 0.2000, RZ - 0.255, 0.10, "-y", (0, 700, 400, 460))
use("hosereel", (RX, YN - 0.12, RZ), (0.6, 0.26, 0.6), "Fire hose")


# folded chairs, stacked against the boards
def folded(x, y, z, lean, turn, k):
    """A steel folding chair shut flat: the long front frame, the short back one, a pressed back and a ply seat folded up between."""
    ps, w, h = [], 0.44, 0.985
    fr_ = [(-w / 2 + 0.012, 0, 0.0), (-w / 2 + 0.012, 0, h - 0.06), (-w / 2 + 0.030, 0, h - 0.018), (-w / 2 + 0.07, 0, h), (w / 2 - 0.07, 0, h), (w / 2 - 0.030, 0, h - 0.018), (w / 2 - 0.012, 0, h - 0.06), (w / 2 - 0.012, 0, 0)]
    ps.append(tube(fr_, 0.0105, iron, "Chair frame", res=3))
    b = [(-w / 2 + 0.036, 0.017, 0.012), (-w / 2 + 0.036, 0.017, 0.56), (-w / 2 + 0.055, 0.017, 0.585), (w / 2 - 0.055, 0.017, 0.585), (w / 2 - 0.036, 0.017, 0.56), (w / 2 - 0.036, 0.017, 0.012)]
    ps.append(tube(b, 0.0095, iron, "Chair back legs", res=3))
    for zz, yy in ((0.20, 0), (0.16, 0.017)):
        ps.append(tube([(-w / 2 + 0.03, yy, zz), (w / 2 - 0.03, yy, zz)], 0.007, iron, "Chair stretcher", res=2))
    P = [[(u * (w / 2 - 0.018), -0.004 + 0.012 * (1 - u * u) + 0.004 * math.cos(v * 3), 0.735 + 0.19 * v) for u in np.linspace(-1, 1, 11)] for v in (0, 0.03, 0.5, 0.97, 1)]
    o = disown(grid(P, ply, "Chair back", thick=0.009))
    ps.append(o)
    ps.append(box(0, 0.008, 0.245, w - 0.085, 0.013, 0.385, ply, 0.006, "Chair seat", 3))
    for q in (-1, 1):
        for zz in (0.0,):
            ps.append(lathe([(0.0125, 0), (0.0125, 0.022), (0.0001, 0.024)], plastic, "Chair foot", 12, loc=(q * (w / 2 - 0.012), 0, -0.003)))
        ps.append(lathe([(0.0001, 0.006), (0.006, 0.005), (0.007, 0)], steel, "Chair rivet", 10, loc=(q * (w / 2 - 0.012), -0.010, 0.60), rot=(PI / 2, 0, 0)))
        for u in (-1, 1):
            ps.append(lathe([(0.0001, 0.002), (0.005, 0.0015), (0.006, 0)], steel, "Chair rivet", 8, loc=(q * (w / 2 - 0.05), 0.002, 0.83 + u * 0.05), rot=(PI / 2, 0, 0)))
    group("Folded chair", (x, y, z), (-lean, 0, turn), ps)


for k in range(7):
    folded(0.72 + 0.022 * math.sin(k * 2.3), YN - 0.245 - 0.042 * k, F + 0.004, 0.205 + 0.006 * math.sin(k * 1.7), 0.025 * math.sin(k * 3.1), k)
folded(1.18, YN - 0.27, F + 0.004, 0.235, -0.10, 9)
sign(0.80, YN - 0.0015, 1.62, 0.30, "-y", (420, 950, 900, 150))
use("chairs", (0.80, YN - 0.3, F + 0.5), (0.9, 0.55, 1.0), "Folded chairs")

# a ladder on its brackets, along the lobby wall
LY_, L0, L1 = YS + 0.115, -1.34, 1.30
for i, zz in enumerate((1.56, 1.93)):
    box((L0 + L1) / 2, LY_, zz - 0.030, L1 - L0, 0.026, 0.062, ladder_m, 0.006, "Ladder rail", 3)
    for x in (L0 + 0.02, L1 - 0.02):
        box(x, LY_, zz - 0.032, 0.030, 0.029, 0.066, iron, 0.002, "Ladder shoe")
for k in range(9):
    x = L0 + 0.16 + k * 0.29
    lathe([(0.011, 0.0), (0.0155, 0.05), (0.0160, 0.18), (0.0155, 0.31), (0.011, 0.36)], ladder_m, "Rung", 14, loc=(x, LY_, 1.565), rot=(0, 0, k * 1.1))
for x in (-0.92, 0.88):
    box(x, YS + 0.004, 1.44, 0.040, 0.010, 0.62, iron, 0.003, "Ladder bracket")
    for zz in (1.524, 1.894):
        tube([(x, YS + 0.008, zz), (x, YS + 0.150, zz), (x, YS + 0.158, zz + 0.008), (x, YS + 0.158, zz + 0.040)], 0.0065, iron, "Ladder arm", res=3)
    for zz in (1.47, 1.72, 2.03):
        screw(x, YS + 0.0092, zz, "+y", steel, 0.006)
use("ladder", (0, LY_, 1.74), (2.6, 0.18, 0.5), "Ladder")

# canvas hose racked in folds under its valve
VX, VZ = 4.52, 1.74
piped([(VX, Y1, Z1), (VX, YN - 0.075, Z1), (VX, YN - 0.075, VZ)], 0.026, redpipe, "Riser", 0.06, 5)
collar((VX, YN - 0.075, 2.35), "z", 0.026, redpipe, 0.06)
lathe([(0.026, 0.05), (0.036, 0.045), (0.042, 0.015), (0.042, -0.02), (0.034, -0.045), (0.0001, -0.052)][::-1], brass, "Hose valve", 24, loc=(VX, YN - 0.075, VZ))
tube([(VX, YN - 0.075, VZ), (VX, YN - 0.165, VZ)], 0.011, brass, "Valve stem", res=3)
tube([(VX + 0.050 * math.cos(a), YN - 0.160, VZ + 0.050 * math.sin(a)) for a in np.linspace(0, 2 * PI, 24, endpoint=False)], 0.0062, hosered, "Valve wheel", closed=True, res=3)
for a in (0.2, 0.2 + PI / 2, 0.2 + PI, 0.2 + 1.5 * PI):
    tube([(VX, YN - 0.160, VZ), (VX + 0.049 * math.cos(a), YN - 0.160, VZ + 0.049 * math.sin(a))], 0.0045, hosered, "Valve spoke", res=2)
lathe([(0.030, 0.0), (0.036, 0.004), (0.036, 0.026), (0.030, 0.032), (0.028, 0.060)], brass, "Hose coupling", 24, loc=(VX + 0.034, YN - 0.075, VZ - 0.006), rot=(0, PI / 2, 0))
RK = VZ + 0.005
folds, st = [(VX + 0.095, 0, VZ - 0.006), (VX + 0.120, 0, VZ - 0.004)], 0.033
for k in range(11):
    x = VX + 0.150 + k * st
    low = 1.17 + 0.030 * math.sin(k * 2.6) + 0.016 * math.sin(k * 5.1)
    sw = 0.011 * math.sin(k * 3.7)
    folds += [(x - st * 0.30, 0, RK + 0.004), (x, 0, RK + 0.012), (x + st * 0.16, 0, RK - 0.03), (x + st * 0.20, 0, (RK + low) / 2), (x + st * 0.24 + sw, 0, low + 0.03), (x + st * 0.48 + sw, 0, low), (x + st * 0.70 + sw, 0, low + 0.03), (x + st * 0.74, 0, (RK + low) / 2)] if k < 10 else [(x - st * 0.30, 0, RK + 0.004), (x, 0, RK + 0.012), (x + st * 0.5, 0, RK - 0.05), (x + st * 0.6, 0, RK - 0.22)]
path = smoothpath([(a, YN - 0.085, c) for a, _, c in folds], 4)
Lh = sum((Vector(b_) - Vector(a_)).length for a_, b_ in zip(path, path[1:]))
P = [[(p[0], p[1] + w_ * 0.034, p[2]) for w_ in (-1, -0.33, 0.33, 1)] for p in path]
s_, uv = 0.0, []
for i, p in enumerate(path):
    s_ += (Vector(p) - Vector(path[i - 1])).length if i else 0
    uv += [(s_ / 0.13, 0.5 + w_ / 2) for w_ in (-1, -0.33, 0.33, 1)]
o = grid(P, hosecloth, "Canvas hose")
own(o, uv)
o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0055
box(VX + 0.150 + 5 * st, YN - 0.047, RK - 0.030, 12.5 * st, 0.006, 0.040, hosered, 0.002, "Hose rack")
for k in range(11):
    tube([(VX + 0.150 + k * st, YN - 0.047, RK + 0.004), (VX + 0.150 + k * st, YN - 0.125, RK + 0.004)], 0.0042, iron, "Rack pin", res=2)
box(VX + 0.150 + 5 * st, YN - 0.024, RK - 0.05, 0.05, 0.048, 0.09, iron, 0.004, "Rack bracket")
lathe([(0.0001, 0), (0.024, 0.0), (0.027, 0.004), (0.027, 0.034), (0.020, 0.040), (0.013, 0.150), (0.016, 0.156), (0.016, 0.168), (0.012, 0.170)][::-1], brass, "Branch pipe", 24, loc=(VX + 0.150 + 10.6 * st, YN - 0.085, RK - 0.20), rot=(PI, 0, 0))
use("hoserack", (VX + 0.3, YN - 0.09, 1.46), (0.5, 0.24, 0.7), "Canvas hose")

# ---------------------------------------------------------------- the east end, where things are put that nobody has a place for
def stanchion(x, y, lean=0.0):
    ps = [lathe([(0.0001, 0.0), (0.155, 0.0), (0.158, 0.008), (0.150, 0.016), (0.060, 0.036), (0.030, 0.052), (0.021, 0.075), (0.019, 0.090), (0.019, 0.890), (0.026, 0.900), (0.030, 0.912), (0.026, 0.926), (0.020, 0.934), (0.024, 0.950), (0.030, 0.968), (0.024, 0.988), (0.0001, 0.996)], brass, "Rope post", 32)]
    for a in (0.3, 0.3 + PI / 2, 0.3 + PI, 0.3 + 1.5 * PI):
        ps.append(tube([(0.024 * math.cos(a), 0.024 * math.sin(a), 0.905), (0.042 * math.cos(a), 0.042 * math.sin(a), 0.903), (0.046 * math.cos(a), 0.046 * math.sin(a), 0.918)], 0.003, brass, "Rope ring", res=2))
    group("Rope post", (x, y, F), (lean, 0, x * 3), ps)


for x, y in ((6.62, 11.42), (6.98, 11.40), (7.33, 11.44)):
    stanchion(x, y)
for (a, b, s_) in (((6.66, 11.43), (6.94, 11.41), 0.34), ((7.02, 11.41), (7.29, 11.44), 0.30)):
    pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 0.02 * math.sin(PI * t), F + 0.905 - s_ * 4 * t * (1 - t)) for t in np.linspace(0, 1, 17)]
    tube(pts[1:-1], 0.017, velvet, "Rope", res=5)
    for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        tube([p, q, tuple(Vector(q) + (Vector(q) - Vector(p)) * 0.6)], 0.0195, brass, "Rope end", res=4)
use("ropes", (6.98, 11.42, F + 0.7), (1.0, 0.3, 0.8), "Rope posts")


def roll(x, y, turn, lean, h=1.42):
    """What was left of the carpet in 1987, rolled face in, tied with sash cord."""
    N, turns = 110, 5.4
    P = []
    for zz in np.linspace(0, h, 7):
        P.append([((0.030 + 0.0165 * a / (2 * PI) + 0.0016 * math.sin(a * 2.3 + zz * 4)) * math.cos(a), (0.030 + 0.0165 * a / (2 * PI) + 0.0016 * math.sin(a * 2.3 + zz * 4)) * math.sin(a), zz) for a in np.linspace(0, turns * 2 * PI, N)])
    o = disown(grid(P, lagging, "Carpet roll", thick=0.009))
    r_ = 0.030 + 0.0165 * turns + 0.004
    ps = [o] + [tube([(r_ * math.cos(a), r_ * math.sin(a), zz + 0.004 * math.sin(a)) for a in np.linspace(0, 2 * PI, 28, endpoint=False)], 0.0035, cream, "Sash cord", closed=True, res=2) for zz in (0.34, 1.08)]
    group("Carpet roll", (x, y, F), (lean, 0.05, turn), ps)


roll(7.60, 12.36, 0.4, -0.075)
roll(7.36, 12.40, 1.4, -0.085, 1.18)
# a stage flat with its face to the wall
FX = XE - 0.03
flat_ = []
W_, HH = 1.02, 2.12
for q in (-1, 1):
    flat_.append(box(q * (W_ / 2 - 0.035), 0, 0, 0.070, 0.022, HH, ladder_m, 0.003, "Flat stile"))
for zz in (0.0, HH / 2 - 0.035, HH - 0.07):
    flat_.append(box(0, 0, zz, W_ - 0.14, 0.022, 0.070, ladder_m, 0.003, "Flat rail"))
flat_.append(box(0, 0.0135, 0.003, W_ - 0.004, 0.0018, HH - 0.006, lagging, 0, "Flat canvas"))
flat_.append(tube([(-W_ / 2 + 0.05, -0.012, 0.07), (W_ / 2 - 0.05, -0.012, HH / 2 - 0.03)], 0.012, ladder_m, "Flat brace", res=2))
group("Stage flat", (XE - 0.235, 11.86, F), (-0.10, 0, -PI / 2), flat_)
place("cardboard_box_01", (6.30, YN - 0.30, F + 0.01), 0.12, 0.95, wet=0)
place("cardboard_box_01", (6.34, YN - 0.31, F + 0.335), 1.70, 0.80, wet=0)
for x, z in ((-2.05, F), (4.3, F)):                          # tape over the places where the carpet gave up
    for k in range(3):
        box(x + 0.05 * k, 11.93 + 0.02 * (k % 2), F + 0.0004 + 0.0004 * k, 0.050, 0.44 - 0.05 * k, 0.0007, gaffer, 0, "Floor tape", rot=(0, 0, 0.03 * (k - 1)))
box(-2.6 + GAP + 0.32, YS + 0.012, F + 1.32, 0.080, 0.024, 0.118, cream, 0.006, "Switch box", 3)      # and a switch by the doors
lathe([(0.0001, 0.014), (0.006, 0.012), (0.005, 0)], plastic, "Dolly", 10, loc=(-2.6 + GAP + 0.32, YS + 0.024, F + 1.38), rot=(-PI / 2 + 0.5, 0, 0))

# ================================================================ LIGHT FROM OUTSIDE
sky((0.10, 0.16, 0.30), 0.03)
light("area", (XW + 0.03, 11.9, 2.66), (0.42, 0.60, 1.0), 9, "night", 1.15, aim=(-6.2, 11.9, F + 0.1), size_y=0.44)      # rain light through the wired glass over the exit
for cx in DOORS:
    for q in (-1, 1):                                        # the lobby, through its portholes, and what gets under the doors
        light("area", (cx + q * 0.46, YS - 0.06, F + 1.52), 2450, 10, "lit", 0.28, aim=(cx + q * 0.46, YN, F + 0.75), size_y=0.28)
        light("area", (cx + q * 0.46, YS - 0.06, F + 1.52), (0.50, 0.62, 1.0), 0.45, "night", 0.28, aim=(cx + q * 0.46, YN, F + 0.75), size_y=0.28)
light("area", (3.0, 11.9, 3.10), (0.48, 0.60, 0.95), 0.9, "night", 1.2, aim=(3.2, 11.9, F), size_y=0.6)

# ================================================================ WHERE THE PLAYER CAN GO
pts = [(-8.5, YS + 0.02, F)]
for cx in DOORS:
    pts += [(cx - 0.90, YS + 0.02, F), (cx - 0.90, 11.10, F), (cx + 0.90, 11.10, F), (cx + 0.90, YS + 0.02, F)]
pts += [(XE, YS + 0.02, F), (XE, YN - 0.02, F)]
for cx in DOORS[::-1]:
    pts += [(cx + 0.90, YN - 0.02, F), (cx + 0.90, 12.83, F), (cx - 0.90, 12.83, F), (cx - 0.90, YN - 0.02, F)]
pts += [(-8.5, YN - 0.02, F)]
walk("passage", pts, "carpet")
spot("exit", (-7.45, 11.9, F), (-8.45, 11.9, 1.15))
spot("west", (-4.3, 11.9, F), (-8.45, 11.9, 1.4))
spot("middle", (-0.6, 11.85, F), (-8.45, 11.95, 1.45))
spot("east", (3.4, 11.9, F), (7.8, 11.95, 1.35))
probe((-6.9, 11.9, F + 1.5), (XW, YS, F), (BURN, YN, H))
probe((-4.2, 11.9, F + 1.7), (BURN, YS, F), (-1.5, YN, H))
probe((0.0, 11.8, F + 1.5), (-1.5, YS, F), (3.6, YN, H))
probe((5.6, 11.9, F + 1.5), (3.6, YS, F), (XE, YN, H))

shot("west", (-4.10, 11.78, F + 1.58), (-8.45, 11.98, F + 1.22), 20)
shot("exit", (-6.75, 11.86, F + 1.58), (-8.45, 11.90, F + 1.20), 21)
shot("plaque", (PLX + 0.10, YN - 0.60, PLZ + 0.06), (PLX + 0.005, YN - 0.05, PLZ - 0.09), 26, fstop=11)
shot("east", (-0.95, 11.72, F + 1.58), (7.8, 12.0, F + 1.12), 20)
shot("dark", (-4.10, 11.78, F + 1.58), (-8.45, 11.98, F + 1.22), 20, layers={"lit": 0})
shot("chain", (HX + 0.14, YS + 0.62, HZ + 0.0), (HX, YS + 0.05, HZ - 0.20), 22, fstop=11)
shot("reel", (-4.55, 11.35, F + 1.5), (-4.86, YN, F + 1.15), 24)
shot("rack", (4.60, 11.45, F + 1.5), (4.72, YN, F + 1.30), 26)
shot("chairs", (-0.60, 11.45, F + 1.5), (0.85, YN - 0.2, F + 0.65), 22)
shot("middle", (2.9, 12.1, F + 1.58), (-8.4, 11.85, F + 1.25), 22)
shot("mirror", (-4.6, 11.45, F + 1.7), (MX, MY_, MZ), 32)
shot("desk", (0.0, 8.0, 1.76), (MX, MY_, MZ), 100)
shot("end", (5.0, 11.75, F + 1.58), (7.8, 11.95, F + 0.85), 20)

if os.environ.get("PREVIEW"):                                # to look at only: the neighbours' doors in their holes. Never saved.
    assert os.environ.get("SAVE") == "0"
    want = {"alley": ("exit.l", "exit.r", "exit.frame"), "lobby" if os.environ["PREVIEW"] == "1" else "-": ("stalls_west.l", "stalls_west.r", "stalls_east.l", "stalls_east.r")}
    for room, names in want.items():
        if room == "-":
            continue
        with bpy.data.libraries.load(str(ROOT / "build" / room / "scene.blend")) as (a, b):
            b.objects = a.objects
        for o in b.objects:
            if o is not None and o.get("node") in names and o.name.split(".")[0] != "Passage dark":
                C.scene.collection.objects.link(o)
                k = o.parent
                while k is not None and k.name not in C.scene.objects:
                    C.scene.collection.objects.link(k)
                    k = k.parent
for x in (-2.6, 2.6):                                        # the auditorium, for the backs of its doors
    behind(x, 12.7, F, "+y", 1.84, 2.2, [(2500, 5, "lit"), ((0.48, 0.62, 1.0), 0.6, "night")])
used = {m.name for o in C.scene.objects if o.type in ("MESH", "CURVE", "FONT") for m in o.data.materials if m}
for n in list(MATS):
    if n not in used:
        del MATS[n]
finish()
