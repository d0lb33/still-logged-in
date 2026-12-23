"""Up to the projection booth: three flights of stairs, the landing passage, the booth, and the balcony Maya fell from.
Stairwell x 5.47..7.8, y 6.12..11, z 0.16..10.2. Passage x 2..5.47, y 6..7.4. Booth x -8.2..2, y 5.6..12.4, floor 7.6. Balcony x -10.3..-8.4, y 7.6..10.2.
The screen is north (+y). Pictures come from blender/art_upstairs.py, dropped cloth from blender/art_upstairs_cloth.py."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from kit import *  # noqa: E402,F403
from kit import _under  # noqa: E402

zone("upstairs", layers=("night", "lit", "beam"), exposure=1.25, kelvin_=3700, air=(0.010, 0.012, 0.015), haze=0.012)
rng = random.Random(1982)

import deco  # noqa: E402
import craft as K_  # noqa: E402
from deco import *  # noqa: E402,F403

deco.dress(globals())
G0, F1, F2, FL, TOP = 0.16, 2.64, 5.12, 7.6, 10.2      # ground, two landings, booth floor, ceiling
deco.F, deco.H = FL, TOP
PI = math.pi
XROT, YROT = (0, PI / 2, 0), (-PI / 2, 0, 0)            # turn a lathe to lie along +x, along +y

# ---------------------------------------------------------------- surfaces
def climbed(g):
    """Stairs: a century of feet up the middle of each flight, grey dirt left where nobody treads."""
    x, y, z = g.split(); d = g.min(g.m("ABSOLUTE", g.sub(x, 7.28)), g.m("ABSOLUTE", g.sub(x, 5.99)))
    on = g.fit(g.add(d, g.mul(g.sub(g.noise(3.5, 6, 0.65), 0.5), 0.30)), 0.40, 0.12)
    return g.fit(on, 0, 1, 0.80, 1.22), g.fit(on, 0, 1, 0.06, -0.13)


def paced(g):
    """Booth floor: from the door to the machines and the bench, and now and then to the far door. Varnish gone, boards grey."""
    d = K_.near(g, [[(1.4, 6.6), (0.9, 8.4), (0.85, 11.2), (0.9, 12.2)], [(0.95, 9.2), (-1.3, 10.6), (-1.5, 11.8)], [(0.9, 8.4), (-3.5, 8.9), (-7.2, 9.3)]])
    on = g.fit(g.add(d, g.mul(g.sub(g.noise(1.7, 7, 0.66), 0.5), 0.95)), 0.85, 0.12)
    return g.fit(on, 0, 1, 0.92, 1.36), g.fit(on, 0, 1, -0.05, 0.13)


green = mat("Green gloss brick", "own_upstairs_green", 1.6, (0.028, 0.082, 0.052), (0.10, 0.85), normal=0.9, coat=0.35, dirt=0.55, stain=0.3, stain_scale=0.7, low=0.4)
cream = mat("Cream brick", "own_upstairs_cream", 1.6, (0.36, 0.285, 0.17), (0.3, 0.95), normal=0.9, dirt=0.6, stain=0.42, stain_scale=0.6)
smoke = mat("Smoked brick", "own_upstairs_cream", 1.6, (0.27, 0.205, 0.125), (0.4, 1.0), normal=0.9, dirt=0.65, stain=0.5, stain_scale=0.5)
black_wall = mat("Matt black brick", "own_upstairs_cream", 1.6, (0.040, 0.037, 0.034), (0.42, 1.0), normal=0.9, dirt=0.4, stain=0.3, stain_scale=0.9)
conc = mat("Stair concrete", "concrete_floor_worn_001", 1.3, (0.145, 0.128, 0.104), (0.35, 0.95), normal=1.0, dirt=0.75, wear=0.35, stain=0.62, stain_scale=2.2, paint=climbed)
soffit = mat("Painted soffit", "painted_plaster_wall", 2.0, (0.33, 0.27, 0.17), (0.6, 1.0), normal=0.8, dirt=0.6, stain=0.45, stain_scale=0.7)
iron = mat("Painted iron", None, 1, (0.020, 0.027, 0.024), 0.42, coat=0.25, dirt=0.5, wear=1.4, stain=0.35, stain_scale=5)
rusty = mat("Rust", "rusty_metal_04", 0.8, (0.095, 0.042, 0.022), (0.5, 1.0), normal=1.2, dirt=0.5, stain=0.35, stain_scale=3)
fresh = mat("Fresh rust", "rusty_metal_04", 0.25, (0.46, 0.135, 0.028), (0.55, 1.0), normal=1.4, dirt=0.2, stain=0.45, stain_scale=30)
bare = mat("Bare scrape", None, 1, (0.50, 0.44, 0.36), 0.42, metal=0.35, dirt=0.1, stain=0.45, stain_scale=70)
boards = mat("Booth boards", "old_wooden_floor_02", 2.4, (0.085, 0.046, 0.023), (0.22, 0.8), normal=0.9, coat=0.15, dirt=0.6, stain=0.4, stain_scale=0.9, paint=paced)
oak = mat("Oiled wood", "wood_table_worn", 1.1, (0.155, 0.068, 0.028), (0.22, 0.62), normal=0.7, coat=0.3, grain=True, dirt=0.55, wear=0.5, stain=0.35, stain_scale=3)
grey = mat("Hammered grey", None, 1, (0.040, 0.046, 0.043), 0.36, coat=0.35, dirt=0.55, wear=0.9, stain=0.25, stain_scale=9)
crackle = mat("Crackle black", "leather_red_02", 0.16, (0.020, 0.019, 0.018), (0.25, 0.6), normal=0.35, coat=0.35, dirt=0.5, wear=1.6, stain=0.3, stain_scale=6)
alu = mat("Old aluminium", None, 1, (0.60, 0.51, 0.37), 0.34, metal=1.0, dirt=0.5, wear=0.3, stain=0.4, stain_scale=9)
nickel = mat("Nickel", None, 1, (0.66, 0.62, 0.55), 0.17, metal=1.0, dirt=0.45, stain=0.25, stain_scale=14)
tin = mat("Film can", None, 1, (0.42, 0.385, 0.32), 0.33, metal=1.0, dirt=0.6, wear=0.4, stain=0.55, stain_scale=7)
gold_can = mat("Lacquered can", None, 1, (0.50, 0.30, 0.10), 0.33, metal=0.9, coat=0.2, dirt=0.6, wear=0.5, stain=0.5, stain_scale=7)
wound = mat("Wound film", None, 1, (0.040, 0.031, 0.026), 0.24, coat=0.6, dirt=0.25, stain=0.3, stain_scale=12)
leader = mat("Wound leader", None, 1, (0.17, 0.155, 0.13), 0.22, coat=0.6, dirt=0.25, stain=0.3, stain_scale=12)
strip = mat("Film", image=ART / "upstairs_film.png", rough=0.2, dirt=0, stain=0.1, coat=0.4, cutout=True)
labels = mat("Labels", image=ART / "upstairs_labels.png", rough=0.55, dirt=0, stain=0.15, stain_scale=9)
papers = mat("Papers", image=ART / "upstairs_papers.png", rough=0.85, dirt=0.15, stain=0.15, stain_scale=6)
tapes = mat("Printed tape", image=ART / "upstairs_tape.png", rough=0.4, dirt=0, stain=0.1)
powder = mat("Fingerprint powder", image=ART / "upstairs_powder.png", rough=0.95, dirt=0, stain=0, cutout=True)
chalked = mat("Chalked jamb", image=ART / "upstairs_jamb.png", rough=0.5, dirt=0, stain=0.12, coat=0.1)
dust_sheet = mat("Dust sheet", "poly_wool_herringbone", 0.35, (0.36, 0.33, 0.275), 0.96, normal=0.7, sheen=0.1, dirt=0.55, stain=0.35, stain_scale=1.6, low=0.35)
shirt_cloth = mat("Green shirt", "poly_wool_herringbone", 0.11, (0.050, 0.075, 0.028), 0.92, normal=1.3, sheen=0.08, dirt=0.5, stain=0.15, stain_scale=5)
button = mat("Shirt button", None, 1, (0.30, 0.24, 0.17), 0.25, coat=0.5, dirt=0.3, stain=0)
towel = mat("Rag", "poly_wool_herringbone", 0.25, (0.30, 0.235, 0.15), 0.95, normal=1.0, dirt=0.5, stain=0.55, stain_scale=11)
hemp = mat("Rope", "hessian_230", 0.05, (0.15, 0.10, 0.052), 0.95, normal=1.0, dirt=0.5, stain=0.4, stain_scale=20)
canvas_r = mat("Awning red", "hessian_230", 0.5, (0.115, 0.018, 0.014), 0.7, normal=0.6, coat=0.2, dirt=0.4, stain=0.4, stain_scale=2)
canvas_c = mat("Awning cream", "hessian_230", 0.5, (0.30, 0.25, 0.17), 0.7, normal=0.6, coat=0.2, dirt=0.4, stain=0.4, stain_scale=2)
wet_brick = mat("Wet brick", "factory_brick", 1.7, (0.075, 0.046, 0.034), (0.15, 0.6), normal=1.0, coat=0.45, dirt=0.5, stain=0.45, stain_scale=0.4)
wet_iron = mat("Wet iron", "rusty_metal_04", 0.9, (0.040, 0.032, 0.027), (0.12, 0.6), normal=0.8, coat=0.6, dirt=0.4, wear=0.5, stain=0.3, stain_scale=4)
wet_roof = mat("Wet roof", "asphalt_02", 2.5, (0.022, 0.024, 0.027), (0.05, 0.5), normal=0.8, coat=0.6, dirt=0.3, stain=0.5, stain_scale=0.35)
water = mat("Harbour water", None, 1, (0.006, 0.009, 0.012), 0.16, dirt=0, stain=0.6, stain_scale=0.05)
drop_ = mat("Water drops", None, 1, (0.05, 0.055, 0.06), 0.03, coat=1.0, dirt=0, stain=0)
seat_cloth = mat("Teal plush", "own_velvet", 0.5, (0.026, 0.092, 0.088), 0.85, normal=0.5, sheen=0.3, dirt=0.6, stain=0.45, stain_scale=5)
kraft = mat("Card", None, 1, (0.30, 0.19, 0.095), 0.9, dirt=0.5, wear=0.2, stain=0.3, stain_scale=5)
enamel = mat("White enamel", None, 1, (0.50, 0.47, 0.40), 0.2, coat=0.6, dirt=0.6, wear=0.0, stain=0.35, stain_scale=5)
red_paint = mat("Red paint", None, 1, (0.24, 0.018, 0.012), 0.35, coat=0.4, dirt=0.5, wear=0.7, stain=0.3, stain_scale=5)
amber_glass = glass("Amber glass", (0.95, 0.45, 0.10), 0.2)
old_glass = glass("Booth glass", (0.90, 0.95, 0.93), dirt=0.25)
clear = glass("Head door glass", (0.92, 0.96, 0.95), dirt=0.08)
handled = mat("Rail brass", "own_brass", 0.7, (0.58, 0.36, 0.14), (0.05, 1.0), metal=1.0, normal=1.0, dirt=0.6, wear=0.4, stain=0.3, stain_scale=11)
rain_glass = glass("Rain glass", (0.90, 0.95, 0.96), dirt=0.22, rain=True)
bulb = glow("Lamp bulb", (1.0, 0.56, 0.20), 42, "lit")
shade_in = glow("Shade inside", (1.0, 0.50, 0.17), 1.5, "lit")
weak_bulb = glow("Weak bulb", (1.0, 0.50, 0.18), 3.0, "night")
cage_bulb = glow("Stair bulb", (1.0, 0.62, 0.27), 24, "lit")
arc = glow("Lamphouse light", (0.80, 0.90, 1.0), 11, "beam")
ruby = glow("Ruby window", (1.0, 0.16, 0.03), 5, "beam")
lens_glow = glow("Lens light", (0.93, 0.97, 1.0), 48, "beam")
jewel_r, jewel_g = glow("Red jewel", (1.0, 0.05, 0.02), 5, "beam"), glow("Green jewel", (0.1, 1.0, 0.25), 3, "beam")
battery_red = glow("Battery light", (1.0, 0.05, 0.02), 5, "night")
cam_red = glow("Camera light", (1.0, 0.03, 0.02), 26, "night")
screen_lit = glow("House screen", (0.90, 0.95, 1.0), 0.8, "beam", dynamic="screen")
house_lamp = glow("House sconce", (1.0, 0.45, 0.13), 5, "lit")
town_w, town_c = glow("Town lights", (1.0, 0.56, 0.20), 7, "night"), glow("Harbour lights", (0.75, 0.9, 1.0), 5, "night")
haze_far, haze_near = glow("Far hill", (0.010, 0.0145, 0.023), 1.0, "night"), glow("Near hill", (0.0045, 0.0065, 0.010), 1.0, "night")
phone_lit = glow("Phone screen", (1, 1, 1), 1.0, "night", dynamic="booth.phone")     # the game paints it: App/Screens.swift, Slice/


# ---------------------------------------------------------------- tools
def lite(name, *a, ratio=0.4, **k):
    """A scan with most of its triangles taken out."""
    old = set(C.scene.objects)
    e = place(name, *a, **k)
    for o in list(C.scene.objects):
        if o not in old and o.type == "MESH":
            o.modifiers.new("Fewer", "DECIMATE").ratio = ratio
    return e


def flag(o, **k):
    for a, b in k.items():
        o[a] = b
    return o


def group(make, name="Group", loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Everything make() creates hangs on one empty."""
    old = set(C.scene.objects)
    make()
    e = put(None, name, loc, rot, scale)
    for o in list(C.scene.objects):
        if o not in old and o is not e and o.parent is None:
            o.parent = e
    C.view_layer.update()
    return e


def bar(a, b, w, h, m, bevel=0.0, name="Bar", roll=0.0):
    """A straight bar from a to b, w wide (level), h deep."""
    a, b = Vector(a), Vector(b)
    d = b - a
    q = d.to_track_quat("X", "Z")
    L = d.length
    v = [(x * L / 2, y * w / 2, z * h / 2) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
    o = mesh(v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m, name, loc=(a + b) / 2)
    o.rotation_euler = (q.to_matrix() @ Matrix.Rotation(roll, 3, "X")).to_euler()
    if bevel:
        k = o.modifiers.new("Bevel", "BEVEL")
        k.width, k.segments = min(bevel, w / 2.1, h / 2.1), 2
        o.data.shade_smooth()
        o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return o


def rod(a, b, r, m, name="Rod", sides=8):
    a, b = Vector(a), Vector(b)
    o = lathe([(r, 0), (r, (b - a).length)], m, name, sides, 80, loc=a)
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return o


FLOORS = (7.6,)


def curve(pts, r, m, name="Lead", res=2, steps=6):
    cv = bpy.data.curves.new(name, "CURVE")
    cv.dimensions, cv.bevel_depth, cv.bevel_resolution, cv.resolution_u, cv.use_fill_caps = "3D", r, res, steps, True
    sp = cv.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i_, (b_, p) in enumerate(zip(sp.bezier_points, pts)):    # where it lies on the floor its handles lie flat too, so that it never dips through
        p, a_, c_ = Vector(p), Vector(pts[max(0, i_ - 1)]), Vector(pts[min(len(pts) - 1, i_ + 1)]); t_ = c_ - a_
        lies = any(0 <= p.z - f_ < 0.02 for f_ in FLOORS)
        if not lies:
            b_.co, b_.handle_left_type, b_.handle_right_type = p, "AUTO", "AUTO"; continue
        t_.z = 0; t_.normalize(); b_.handle_left_type = b_.handle_right_type = "FREE"; b_.co, b_.handle_left, b_.handle_right = p, p - t_ * min(0.25, (p - a_).length * 0.33), p + t_ * min(0.25, (c_ - p).length * 0.33)
    cv.materials.append(m)
    return put(cv, name)


def screws(pts, turn, m=None, r=0.005):
    """Round heads on a face. turn: which way the heads look."""
    for p in pts:
        lathe([(r, 0), (r * 0.85, r * 0.45), (0.0001, r * 0.6)], m or steel, "Screw", 8, 180, loc=p, rot=turn)


RECT = {n: json.loads((ART / f"upstairs_{n}.json").read_text()) for n in ("labels", "papers")}
PX = 2048


def aspect(sheet, key):
    r = RECT[sheet][key]
    return (r[3] - r[1]) / (r[2] - r[0])


def slip(key, x, y, z, w, face="-y", sheet="labels", tilt=0.0, name=None, **kw):
    """One picture out of a sheet of many, w wide, standing on x, y, z (or lying flat round it)."""
    h = w * aspect(sheet, key)
    o = panel(x, y, z, w, h, labels if sheet == "labels" else papers, face, name or "Slip " + key, tilt, **kw)
    r = RECT[sheet][key]
    for i, q in enumerate(((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))):
        o.data.uv_layers["Tile"].data[i].uv = q
    return o


def curl(key, x, y, z, w, yaw, sheet="papers", up=0.02, name=None):
    """A sheet of paper lying down whose far edge has lifted."""
    h, n = w * aspect(sheet, key), 7
    r = RECT[sheet][key]
    v, uv, f = [], [], []
    for j in range(n + 1):
        t = j / n
        for i in range(4):
            s = i / 3
            v.append(((s - 0.5) * w, (t - 0.5) * h, 0.0012 + up * max(0, t - 0.35) ** 2 * 2.2 * (0.6 + 0.4 * s)))
            uv.append((r[0] + (r[2] - r[0]) * s, r[1] + (r[3] - r[1]) * t))
    f = [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(n) for i in range(3)]
    o = mesh(v, f, labels if sheet == "labels" else papers, name or "Sheet " + key, 180, loc=(x, y, z), rot=(0, 0, yaw))
    t = o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        t.data[l.index].uv = uv[l.vertex_index]
    o["own"] = True
    return o


def ribbon(pts, across, w, m, u0, u1, long, name="Strip", start=0.0):
    """A flat strip along pts. across: its width direction (one for all, or one each). One repeat of the picture is `long` metres and runs up it."""
    P = [Vector(p) for p in pts]
    A = [Vector(across).normalized()] * len(P) if not isinstance(across[0], (tuple, list, Vector)) else [Vector(a).normalized() for a in across]
    v, f, uv = [], [], []
    s = start
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = (b - a).length
        done = 0.0
        while done < L - 1e-6:                                    # break at every end of the picture
            room = (math.floor(s / long + 1e-6) + 1) * long - s
            step = min(room, L - done)
            p, q = a.lerp(b, done / L), a.lerp(b, (done + step) / L)
            x0, x1 = A[i].lerp(A[i + 1], done / L), A[i].lerp(A[i + 1], (done + step) / L)
            n = len(v)
            v += [p - x0 * w / 2, p + x0 * w / 2, q + x1 * w / 2, q - x1 * w / 2]
            t0 = s / long - math.floor(s / long + 1e-6)
            t1 = t0 + step / long
            uv += [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]
            f.append((n, n + 1, n + 2, n + 3))
            s += step
            done += step
    o = mesh(v, f, m, name)
    t = o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        t.data[l.index].uv = uv[l.vertex_index]
    o["own"] = True
    return o


def film(pts, across=(1, 0, 0), dark=True, name="Film"):
    return ribbon(pts, across, 0.035, strip, 0.5 if dark else 0.0, 1.0 if dark else 0.5, 0.152, name)


def printed(pts, across, row, w=0.075, name="Tape", flip=False):
    """Printed tape: the picture runs along it, so the strip's u and v change places."""
    o = ribbon(pts, across, w, tapes, 0, 1, 0.6, name)
    lay = o.data.uv_layers["Tile"].data
    lo, hi = (0.5, 1.0) if row == "police" else (0.0, 0.5)
    for d in lay:
        u, v_ = d.uv
        d.uv = (v_, lo + (hi - lo) * (u if flip else 1 - u))
    return o


def cut_wall(axis, at, a0, a1, z0, z1, m, holes=(), face=1, name="Wall"):
    """A flat wall across x (axis 'y') or across y (axis 'x') with square holes (a0, a1, z0, z1). face: which way it looks along the axis."""
    A = sorted({a0, a1, *[min(max(v, a0), a1) for h in holes for v in h[:2]]})
    Z = sorted({z0, z1, *[min(max(v, z0), z1) for h in holes for v in h[2:]]})
    v = [((a, at, z) if axis == "y" else (at, a, z)) for z in Z for a in A]
    n, f = len(A), []
    for j in range(len(Z) - 1):
        for i in range(n - 1):
            ca, cz = (A[i] + A[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
            if any(h[0] < ca < h[1] and h[2] < cz < h[3] for h in holes):
                continue
            q = (j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
            f.append(q if (axis == "y") == (face < 0) else q[::-1])
    return mesh(v, f, m, name)


def lining(axis, a0, a1, z0, z1, d0, d1, m, name="Reveal"):
    """The four sides of a hole through a wall."""
    c = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
    v = [((a, d, z) if axis == "y" else (d, a, z)) for d in (d0, d1) for a, z in c]
    return mesh(v, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], m, name)


def surround(axis, a0, a1, z0, z1, at, wide, deep, m, name="Frame", bevel=0.006, sill=True):
    """Four pieces of timber or steel round a hole."""
    def b(ac, z, w, h):
        return box(ac, at, z, w, deep, h, m, bevel, name) if axis == "y" else box(at, ac, z, deep, w, h, m, bevel, name)
    b((a0 + a1) / 2, z1, a1 - a0 + 2 * wide, wide)
    if sill:
        b((a0 + a1) / 2, z0 - wide, a1 - a0 + 2 * wide, wide)
    for a in (a0 - wide / 2, a1 + wide / 2):
        b(a, z0, wide, z1 - z0)


def sheet_glass(x, y, z, w, h, m, face, name):
    """One face only. A thin box of glass goes black from the side: its far face mirrors."""
    if face != "down":
        return panel(x, y, z, w, h, m, face, name)
    return quad([(x - w / 2, y - h / 2, z), (x - w / 2, y + h / 2, z), (x + w / 2, y + h / 2, z), (x + w / 2, y - h / 2, z)], m, name)


def cloth(name):
    d = np.load(ART / f"upstairs_{name}.npz")
    v = d["v"].astype(float)
    f = [tuple(int(i) for i in t) for t in d["f"]]
    return v, f, d


def eased(v, f, times=1, k=0.5):
    """Smooth the sharpest creases a little."""
    near = [[] for _ in v]
    for q in f:
        for i in range(len(q)):
            near[q[i]].append(q[i - 1])
            near[q[i - 1]].append(q[i])
    for _ in range(times):
        v = np.array([v[i] * (1 - k) + v[n].mean(0) * k if n else v[i] for i, n in enumerate(near)])
    return v


# ================================================================ THE STAIRWELL
WX, EX, SY, NY = 5.47, 7.80, 6.12, 11.0
WR, EL = 6.47, 6.80                                      # inner edges of the west and east flights: the well is between
YA, YB = 7.0, 10.0                                       # where flights start and end
RISE, RUN_, STEPS = (F1 - G0) / 13, 0.25, 12


def rise(z0, z1, back=False):
    """Heights of a wall's paint line at y 6, 7, 10, 11."""
    return [z1, z1, z0, z0] if back else [z0, z0, z1, z1]


def slope_wall(at, ys, lo, hi, m, face, name="Stair wall", hole=None):
    """A piece of side wall between two bent lines."""
    v, f = [], []
    for y, a, b in zip(ys, lo, hi):
        v += [(at, y, a), (at, y, b)]
    for i in range(len(ys) - 1):
        if hi[i] - lo[i] < 1e-4 and hi[i + 1] - lo[i + 1] < 1e-4:
            continue
        q = (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
        f.append(q if face > 0 else q[::-1])
    return mesh(v, f, m, name)


def painted_side(at, face, lines, top, cut=None):
    ys = [SY, YA, YB, NY]
    for k, z in enumerate(lines):
        ahead = lines[k + 1] if k + 1 < len(lines) else [top] * 4
        mid = [min(a + 1.12, b) for a, b in zip(z, ahead)]
        slope_wall(at, ys, z, mid, green, face, "Green wall")
        slope_wall(at + face * 0.0015, ys, [m_ - 0.012 for m_ in mid], [min(m_ + 0.012, b) for m_, b in zip(mid, ahead)], iron, face, "Paint line")
        if cut and k == cut[0]:
            y0, y1, z0, z1 = cut[1]                      # a window, always over a level landing
            slope_wall(at, ys[:3], mid[:3], ahead[:3], cream, face, "Cream wall")
            cut_wall("x", at, YB, NY, mid[3], ahead[3], cream, [cut[1]], face, "Cream wall")
        else:
            slope_wall(at, ys, mid, ahead, cream, face, "Cream wall")


SLIT = (10.33, 10.67, 4.0, 6.25)
painted_side(EX, -1, [rise(G0, F1), rise(F2, FL)], TOP, (0, SLIT))
west = [[G0] * 4, rise(F1, F2, True)]
ys = [SY, YA, YB, NY]
painted_side(WX, 1, west, FL)
cut_wall("x", WX, SY, NY, FL, FL + 1.12, green, [(SY, 7.4, FL, TOP)], 1, "Green wall")
cut_wall("x", WX, SY, NY, FL + 1.12, TOP, cream, [(SY, 7.4, FL, FL + 2.3)], 1, "Cream wall")
box(WX + 0.0005, (7.4 + NY) / 2, FL + 1.108, 0.003, NY - 7.4, 0.024, iron, 0, "Paint line")
for z0, z1 in ((G0, F1), (F1, FL), (FL, TOP)):           # north wall
    cut_wall("y", NY, WX, EX, z0, z0 + 1.12, green, (), -1, "Green wall")
    cut_wall("y", NY, WX, EX, z0 + 1.12, z1, cream, (), -1, "Cream wall")
    box((WX + EX) / 2, NY - 0.0005, z0 + 1.108, EX - WX, 0.003, 0.024, iron, 0, "Paint line")
DOOR = (6.10, 7.10, G0, G0 + 2.24)
for z0, z1 in ((G0, F2), (F2, FL), (FL, TOP)):           # south wall, with the lobby door's opening
    cut_wall("y", SY, WX, EX, z0, z0 + 1.12, green, [DOOR], 1, "Green wall")
    cut_wall("y", SY, WX, EX, z0 + 1.12, z1, cream, [DOOR], 1, "Cream wall")
    for a, b in ((WX, DOOR[0] - 0.07), (DOOR[1] + 0.07, EX)) if z0 == G0 else ((WX, EX),):
        box((a + b) / 2, SY + 0.0005, z0 + 1.108, b - a, 0.003, 0.024, iron, 0, "Paint line")
surround("y", DOOR[0], DOOR[1], DOOR[2], DOOR[3], SY + 0.012, 0.07, 0.05, iron, "Stair door frame", 0.004, False)
lining("y", *DOOR, SY - 0.02, SY, iron, "Stair door reveal")

quad([(WX, SY - 0.04, G0), (EX, SY - 0.04, G0), (EX, NY, G0), (WX, NY, G0)], conc, "Stair floor")
# the slit window, high over the first landing
ya, yb, za, zb = SLIT
lining("x", ya, yb, za, zb, EX, EX + 0.30, cream, "Slit reveal")
box(EX + 0.14, (ya + yb) / 2, za - 0.002, 0.32, yb - ya + 0.05, 0.03, conc, 0.004, "Slit sill")
surround("x", ya + 0.02, yb - 0.02, za + 0.05, zb - 0.02, EX + 0.21, 0.02, 0.03, iron, "Slit frame", 0.002)
for zz in np.linspace(za + 0.05, zb - 0.02, 6)[1:-1]:
    box(EX + 0.21, (ya + yb) / 2, zz - 0.007, 0.022, yb - ya - 0.04, 0.014, iron, 0.002, "Slit bar")
sheet_glass(EX + 0.21, (ya + yb) / 2, za + 0.05, yb - ya - 0.04, zb - za - 0.07, rain_glass, "-x", "Slit glass")

# landings, as slabs you can see the edge and the underside of
def slab(x0, x1, y0, y1, z, thick=0.17, m=conc, lip=()):
    o = box((x0 + x1) / 2, (y0 + y1) / 2, z - thick, x1 - x0, y1 - y0, thick, soffit, 0.004, "Slab")
    quad([(x0, y0, z + 0.0012), (x1, y0, z + 0.0012), (x1, y1, z + 0.0012), (x0, y1, z + 0.0012)], m, "Landing")
    for a, b in lip:                                     # iron edge
        bar((*a, z - 0.02), (*b, z - 0.02), 0.012, 0.05, iron, 0.002, "Slab edge")


slab(WX, EX, YB, NY, F1, lip=[((WR, YB - 0.004), (EL, YB - 0.004))])
slab(WX, EX, SY, YA, F2, lip=[((WR, YA + 0.004), (EL, YA + 0.004))])
slab(WX, EX, YB, NY, FL, lip=[((WR, YB - 0.004), (EL, YB - 0.004))])
slab(WX, WR, SY, YB, FL, lip=[((WR + 0.004, SY), (WR + 0.004, YB))])
SKY = (5.95, 7.15, 7.75, 9.35)                           # a rooflight over the well: what light the stairs have when the bulbs are out
for x0, x1, y0, y1 in ((WX, SKY[0], SY, NY), (SKY[1], EX, SY, NY), (SKY[0], SKY[1], SY, SKY[2]), (SKY[0], SKY[1], SKY[3], NY)):
    quad([(x0, y0, TOP), (x0, y1, TOP), (x1, y1, TOP), (x1, y0, TOP)], soffit, "Stair ceiling")
kerb = [(SKY[0], SKY[2]), (SKY[1], SKY[2]), (SKY[1], SKY[3]), (SKY[0], SKY[3])]
mesh([(x, y, z) for z in (TOP, TOP + 0.35) for x, y in kerb], [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], soffit, "Rooflight kerb")
for i in range(5):
    x = SKY[0] + (SKY[1] - SKY[0]) * i / 4
    box(x, (SKY[2] + SKY[3]) / 2, TOP + 0.30, 0.028, SKY[3] - SKY[2], 0.045, iron, 0.003, "Rooflight bar")
for y in (SKY[2], SKY[3]):
    box((SKY[0] + SKY[1]) / 2, y, TOP + 0.29, SKY[1] - SKY[0], 0.05, 0.06, iron, 0.003, "Rooflight bar")
sheet_glass((SKY[0] + SKY[1]) / 2, (SKY[2] + SKY[3]) / 2, TOP + 0.34, SKY[1] - SKY[0], SKY[3] - SKY[2], rain_glass, "down", "Rooflight glass")


def flight(x0, x1, y0, way, z0, well):
    """One flight of thirteen risers. way: +1 climbs north. well: x of the open side."""
    side = 1 if well > (x0 + x1) / 2 else -1
    xs = np.linspace(x0, x1, 11)
    v, f = [], []
    vi, fi = [], []
    for k in range(STEPS):
        zt = z0 + RISE * (k + 1)
        ya_ = y0 + way * RUN_ * k                        # nosing
        yb_ = ya_ + way * RUN_
        n = len(v)
        hollow = rng.uniform(0.006, 0.013)               # a century of the same foot in the same place
        for x in xs:
            u = (x - x0) / (x1 - x0)
            dip = hollow * math.exp(-((u - 0.5 - 0.04 * side) / 0.24) ** 2)
            v += [(x, ya_ - way * 0.020, zt - 0.036), (x, ya_ - way * 0.022, zt - 0.007 - dip), (x, ya_ - way * 0.013, zt - dip * 0.9), (x, ya_ + way * 0.10, zt - dip * 0.55), (x, yb_ + way * 0.004, zt - dip * 0.1),
                  (x, ya_ + way * 0.004, zt - 0.038), (x, ya_ + way * 0.004, zt - RISE)]
        for i in range(10):
            for j in range(4):
                f.append((n + i * 7 + j, n + i * 7 + j + 1, n + i * 7 + 8 + j, n + i * 7 + 7 + j))
            f.append((n + i * 7, n + i * 7 + 7, n + i * 7 + 12, n + i * 7 + 5))
            f.append((n + i * 7 + 5, n + i * 7 + 12, n + i * 7 + 13, n + i * 7 + 6))
        for j in range(3):                               # cast iron nosing, three ribs proud of the concrete
            yy = ya_ - way * (0.014 - j * 0.013)
            m_ = len(vi)
            for x in xs[1:-1]:
                u = (x - x0) / (x1 - x0)
                dip = hollow * math.exp(-((u - 0.5 - 0.04 * side) / 0.24) ** 2) * (0.95 - 0.03 * j)
                vi += [(x, yy - way * 0.004, zt - dip - 0.001), (x, yy - way * 0.003, zt - dip + 0.0022), (x, yy + way * 0.003, zt - dip + 0.0022), (x, yy + way * 0.004, zt - dip - 0.001)]
            for i in range(8):
                for t in range(3):
                    fi.append((m_ + i * 4 + t, m_ + i * 4 + t + 1, m_ + i * 4 + 5 + t, m_ + i * 4 + 4 + t))
    # last riser, up to the landing
    n = len(v)
    yl, zl = y0 + way * RUN_ * STEPS, z0 + RISE * STEPS
    v += [(x0, yl + way * 0.004, zl), (x1, yl + way * 0.004, zl), (x1, yl + way * 0.004, zl + RISE), (x0, yl + way * 0.004, zl + RISE)]
    f.append((n, n + 1, n + 2, n + 3))
    mesh(v, f, conc, "Treads", 50)
    mesh(vi, fi, steel, "Nosing", 50)
    L0, L1 = (y0 - way * 0.02, z0 - 0.02), (yl + way * 0.02, zl + RISE - 0.02)
    # the sloping underside and the iron strings
    a = [(x0, L0[0] + way * 0.16, z0 - 0.02), (x1, L0[0] + way * 0.16, z0 - 0.02), (x1, L1[0], L1[1] - 0.19), (x0, L1[0], L1[1] - 0.19)]
    mesh(a, [(0, 1, 2, 3)], soffit, "Soffit")
    for x in (x0 + 0.008, x1 - 0.008):
        w = 0.016
        s_ = [(x - w / 2, L0[0] - way * 0.03, z0), (x - w / 2, L0[0] - way * 0.03, z0 + 0.13), (x - w / 2, L1[0], L1[1] + 0.13), (x - w / 2, L1[0], L1[1] - 0.20), (x - w / 2, L0[0] + way * 0.16, z0 - 0.03 if z0 > 1 else z0)]
        n_ = len(s_)
        s_ += [(p[0] + w, p[1], p[2]) for p in s_]
        o = mesh(s_, [tuple(range(n_)), tuple(range(2 * n_ - 1, n_ - 1, -1))] + [(i, n_ + i, n_ + (i + 1) % n_, (i + 1) % n_) for i in range(n_)], iron, "String")
    xr = well - side * 0.035
    return xr, L0, L1


def handrail(pts, posts=(), first=True):
    """Iron flat with a brass cap rolled over it."""
    for a, b in zip(pts, pts[1:]):
        bar(a, b, 0.034, 0.012, iron, 0.002, "Rail iron")
    tube([(p[0], p[1], p[2] + 0.010) for p in pts], 0.021, handled, "Brass cap", res=4)


def newel(x, y, z, h=1.10):
    box(x, y, z, 0.052, 0.052, h, iron, 0.004, "Newel")
    box(x, y, z, 0.11, 0.11, 0.014, iron, 0.003, "Newel foot")
    lathe([(0.0001, 0.066), (0.018, 0.062), (0.029, 0.046), (0.031, 0.034), (0.024, 0.018), (0.017, 0.012), (0.034, 0.006), (0.036, 0.0)], handled, "Newel cap", 20, loc=(x, y, z + h))


RH = 0.94
for x0, x1, y0, way, z0, well in ((EL, EX, YA, 1, G0, EL), (WX, WR, YB, -1, F1, WR), (EL, EX, YA, 1, F2, EL)):
    xr, L0, L1 = flight(x0, x1, y0, way, z0, well)
    ye, ze = y0 + way * RUN_ * STEPS, z0 + RISE * 13
    newel(xr, y0 - way * 0.05, z0, 1.13)
    newel(xr, ye + way * 0.05, ze, 1.06)
    lo, hi = (xr, y0 - way * 0.03, z0 + RISE + RH - 0.05), (xr, ye + way * 0.03, ze + RH + 0.02)
    handrail([lo, hi])
    for k in range(STEPS):
        for t in (0.25, 0.75):
            y = y0 + way * RUN_ * (k + t)
            q = (y - lo[1]) / (hi[1] - lo[1])
            if (k * 2 + (t > 0.5)) in (9, 16) and z0 == F1:
                continue                                 # two gone from the middle flight, and a bit of rope where they were
            box(xr, y, z0 + RISE * (k + 1) - 0.01, 0.013, 0.013, lo[2] + (hi[2] - lo[2]) * q - z0 - RISE * (k + 1) + 0.012, iron, 0, "Baluster", rot=(0, 0, rng.uniform(-0.1, 0.1)))
            K_.turned((xr, y, z0 + RISE * (k + 1) - 0.004), (0, 0, 1), [(0.0165, 0), (0.0165, 0.004), (0.0125, 0.010), (0.0100, 0.012)], iron, 10, "Baluster shoe")
    lo2, hi2 = (xr, lo[1], lo[2] - 0.42), (xr, hi[1], hi[2] - 0.42)
    bar(lo2, hi2, 0.012, 0.026, iron, 0, "Mid rail")
# level rails: the gallery at the top, and across the well on each landing
gx = WR - 0.035
for (a, b, z) in (((gx, SY + 0.05), (gx, YB + 0.05), FL), ((WR - 0.035, YB + 0.05), (EL + 0.035, YB + 0.05), FL), ((WR - 0.035, YB + 0.05), (EL + 0.035, YB + 0.05), F1), ((WR - 0.035, YA - 0.05), (EL + 0.035, YA - 0.05), F2)):
    L = math.dist(a, b)
    handrail([(*a, z + RH + 0.05), (*b, z + RH + 0.05)])
    bar((*a, z + 0.12), (*b, z + 0.12), 0.012, 0.03, iron, 0, "Foot rail")
    n = max(2, round(L / 0.125))
    for k in range(1, n):
        x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
        box(x, y, z + 0.12, 0.013, 0.013, RH - 0.07, iron, 0, "Baluster")
    if L > 1:
        for t in (0.02, 0.5):
            newel(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z, 1.03)
curve([(gx - 0.02, YB - 1.42, F1 + 1.75), (gx, YB - 1.6, F1 + 1.66), (gx + 0.01, YB - 1.85, F1 + 1.9)], 0.007, hemp, "Rope mend", 2)

# conduits up the corner, with saddles and a junction box on every floor
for k, (x, r) in enumerate(((EX - 0.05, 0.011), (EX - 0.085, 0.011), (EX - 0.125, 0.016))):
    rod((x, SY + 0.022, G0 + (2.6 if k == 2 else 0)), (x, SY + 0.022, TOP), r, iron if k < 2 else steel, "Conduit", 10)
for zz in np.arange(0.9, 10, 0.85):
    box(EX - 0.075, SY + 0.012, zz, 0.13, 0.026, 0.018, steel, 0.002, "Saddle")
for zz in (G0 + 1.5, F2 + 1.62, FL + 1.55):
    box(EX - 0.08, SY + 0.03, zz, 0.12, 0.055, 0.12, iron, 0.006, "Junction box")
rod((WX + 0.03, NY - 0.03, G0), (WX + 0.03, NY - 0.03, TOP), 0.055, soffit, "Soil pipe", 14)
for zz in (1.1, 3.0, 4.9, 6.8, 8.7):
    lathe([(0.055, -0.05), (0.068, -0.045), (0.068, 0.04), (0.055, 0.045)], soffit, "Pipe collar", 14, loc=(WX + 0.03, NY - 0.03, zz))


def caged(x, y, z, way, lit, layer="lit"):
    """A bulkhead lamp in a wire cage, way: the direction it sticks out along."""
    way = Vector((*way, 0)[:3])
    def make():
        lathe([(0.0001, 0.0), (0.062, 0.0), (0.066, 0.006), (0.066, 0.03), (0.056, 0.036), (0.05, 0.05), (0.0001, 0.05)], iron, "Lamp back", 24, loc=(0, 0, 0))
        lathe([(0.016, 0.05), (0.02, 0.062), (0.034, 0.085), (0.038, 0.105), (0.032, 0.13), (0.018, 0.146), (0.0001, 0.15)], (cage_bulb if layer == "lit" else weak_bulb) if lit else old_glass, "Stair lamp", 18, 180)
        if not lit:
            tube([(-0.006, 0, 0.06), (-0.007, 0, 0.10), (0.007, 0, 0.10), (0.006, 0, 0.06)], 0.0008, wire, "Dead filament", res=1)
        for a in range(0, 180, 45):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            tube([(0.056 * c * q, 0.056 * s * q, h) for q, h in ((1, 0.036), (1.03, 0.09), (0.9, 0.135), (0.5, 0.168), (0, 0.176), (-0.5, 0.168), (-0.9, 0.135), (-1.03, 0.09), (-1, 0.036))], 0.0022, steel, "Cage", res=1)
        for h, r in ((0.09, 0.058), (0.135, 0.051)):
            tube([(r * math.cos(a), r * math.sin(a), h) for a in np.linspace(0, 2 * PI, 20, endpoint=False)], 0.0022, steel, "Cage", True, res=1)
    e = group(make, "Caged lamp", (x, y, z))
    e.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    if lit:
        light("point", (x + way[0] * 0.24, y + way[1] * 0.24, z - 0.02 + way[2] * 0.24), 2750 if layer == "lit" else 2300, 34 * lit, layer, 0.035)
        light("point", (x + way[0] * 0.10, y + way[1] * 0.10, z + way[2] * 0.10), 2700 if layer == "lit" else 2300, 5 * min(1, lit), layer, 0.035)
    return e


caged(6.72, NY - 0.001, F1 + 2.18, (0, -1), 3.4)
caged(6.35, SY + 0.001, F2 + 2.12, (0, 1), 0)
caged(7.45, SY + 0.001, G0 + 2.62, (0, 1), 0.55, "night")        # the emergency lamp over the way out, on its battery
caged(6.72, NY - 0.001, FL + 2.02, (0, -1), 3.0)
for x, z0, z1 in ((6.72, F1 + 2.24, FL - 0.17), (6.72, FL + 2.08, TOP)):
    rod((x, NY - 0.014, z0), (x, NY - 0.014, z1), 0.009, iron, "Conduit", 8)

# the hoist that went in 1982: its doors welded shut, the notice left up
panel(EX - 0.004, 8.35, F2 + 1.92, 0.46, 0.335, pic("upstairs_notice", "Hoist notice", rough=0.45), "-x", "Hoist notice")
box(EX - 0.002, 8.35, F2 + 1.905, 0.003, 0.48, 0.365, rusty, 0, "Notice back")
screws([(EX - 0.004, 8.35 + a * 0.21, F2 + 1.92 + b) for a in (-1, 1) for b in (0.03, 0.305)], (0, -PI / 2, 0), rusty)
use("hoist", (EX - 0.05, 8.35, F2 + 2.09), (0.12, 0.5, 0.4), "Hoist notice", 1.9)
# floor numbers, stencilled once and never repainted
for s, x, y, z, r in (("1", 6.1, NY - 0.002, F1 + 1.42, (PI / 2, 0, 0)), ("2", 5.9, SY + 0.002, F2 + 1.42, (PI / 2, 0, PI)), ("3", 6.1, NY - 0.002, FL + 1.42, (PI / 2, 0, 0))):
    letters(s, 0.30, iron, "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf", loc=(x, y, z), rot=r)

# the fire service taped the latch back at 9:26 and left the roll
fy = SY + 0.041
printed([(DOOR[0] - 0.045, fy, G0 + 0.90), (DOOR[0] - 0.040, fy + 0.001, G0 + 1.20)], (1, 0.05, 0), "fire", 0.07, "Latch tape")
printed([(DOOR[0] - 0.05, fy + 0.002, G0 + 1.13), (DOOR[0] - 0.04, fy + 0.003, G0 + 0.86), (DOOR[0] - 0.03, fy + 0.02, G0 + 0.74), (DOOR[0] - 0.05, fy + 0.045, G0 + 0.66)], (1, -0.12, 0.1), "fire", 0.07, "Latch tape")
printed([(DOOR[0] - 0.10, SY + 0.004, G0 + 1.03), (DOOR[0] - 0.02, fy + 0.004, G0 + 1.035), (DOOR[0] + 0.012, fy + 0.002, G0 + 1.04), (DOOR[0] + 0.018, SY - 0.02, G0 + 1.04)], (0.05, 0, 1), "fire", 0.07, "Latch tape")
lathe([(0.030, 0.0), (0.058, 0.0), (0.060, 0.004), (0.060, 0.066), (0.058, 0.07), (0.030, 0.07), (0.030, 0.0)], red_paint, "Tape roll", 28, 30, loc=(5.98, 6.42, G0))
use("latch", (DOOR[0] - 0.03, SY + 0.05, G0 + 1.0), (0.22, 0.16, 0.5), "Taped latch", 1.5)
# rainwater walked in by the fire crew, and the bottom of the well: what gets dropped down it
use("well", (6.63, 8.5, FL + 0.95), (0.4, 1.6, 0.3), "Down the well", 1.6)
lite("wooden_crate_01", (5.98, 10.35, G0), 0.3, 0.9, wet=0, ratio=0.35)
for k in range(3):
    lathe([(0.0001, 0.0), (0.185, 0.0), (0.188, 0.003), (0.188, 0.037), (0.18, 0.04), (0.0001, 0.038)], rusty, "Dropped can", 28, loc=(5.95 + 0.02 * k, 9.55 + 0.03 * k, G0 + 0.041 * k))
lite("wooden_broom", (6.1, NY - 0.165, G0 + 0.126), 0.2, 1.0, wet=0, ratio=0.35).rotation_euler = (-0.095, 0, 0.2)       # on its bristles, its handle against the wall

# exit sign over the lobby door, seen from every flight
box(6.6, SY + 0.05, G0 + 2.40, 0.36, 0.06, 0.15, plastic, 0.008, "Exit box", 3)
letters("EXIT", 0.095, exit_red, FUT, 0, 0.001, 0, loc=(6.6, SY + 0.0815, G0 + 2.442), rot=(PI / 2, 0, PI))
light("area", (6.6, SY + 0.12, G0 + 2.47), (1.0, 0.06, 0.03), 2.5, "night", 0.3, aim=(6.7, 9.5, G0 + 0.4), size_y=0.12)

# ================================================================ THE LANDING PASSAGE
PX0, PX1, PY0, PY1, PH = 2.0, WX, 6.0, 7.4, FL + 2.3
for y, face in ((PY0, 1), (PY1, -1)):
    cut_wall("y", y, PX0, PX1 + (0 if face < 0 else 0), FL, FL + 1.12, green, (), face, "Green wall")
    cut_wall("y", y, PX0, PX1, FL + 1.12, PH, cream, (), face, "Cream wall")
    box((PX0 + PX1) / 2, y + face * 0.0005, FL + 1.108, PX1 - PX0, 0.003, 0.024, iron, 0, "Paint line")
    box((PX0 + PX1) / 2, y + face * 0.012, FL, PX1 - PX0, 0.024, 0.11, iron, 0.004, "Kerb")
cut_wall("y", SY - 0.0, WX - 0.001, WX, FL, PH, cream, (), 1, "Sliver")
quad([(PX0, PY0, FL + 0.0012), (PX1 + 0.01, PY0, FL + 0.0012), (PX1 + 0.01, PY1, FL + 0.0012), (PX0, PY1, FL + 0.0012)], conc, "Passage floor")
quad([(PX0, PY0, PH), (PX0, PY1, PH), (PX1, PY1, PH), (PX1, PY0, PH)], soffit, "Passage ceiling")
box(WX + 0.0, (SY + PY1) / 2, PH, 0.05, PY1 - SY + 0.1, 0.12, iron, 0.004, "Lintel")
box(WX + 0.0, PY1 + 0.02, FL, 0.05, 0.05, 2.32, iron, 0.004, "Opening edge")
box(WX - 0.01, SY - 0.06, FL, 0.05, 0.13, 2.32, iron, 0.004, "Opening edge")
for y, r in ((PY0 + 0.05, 0.02), (PY0 + 0.105, 0.014)):
    rod((PX0, y, PH - 0.06), (WX + 0.4, y, PH - 0.06), r, iron, "Pipe", 10)
for x in (2.5, 3.6, 4.7):
    box(x, PY0 + 0.07, PH - 0.09, 0.03, 0.15, 0.09, steel, 0.003, "Pipe hanger")
caged(3.75, PY1 - 0.001, FL + 2.05, (0, -1), 0.45)

# mop sink: cast iron, white once
def sink():
    n = 10
    ring_ = lambda w, d, z, r=0.05: [(sx * (w / 2 - r) + r * math.cos(a), sy * (d / 2 - r) + r * math.sin(a), z) for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians(np.linspace(a0, a0 + 90, 5))]
    loops = [ring_(0.46, 0.38, 0.0), ring_(0.56, 0.44, 0.20), ring_(0.62, 0.48, 0.24), ring_(0.63, 0.49, 0.255), ring_(0.61, 0.47, 0.265), ring_(0.54, 0.40, 0.255), ring_(0.50, 0.36, 0.08, 0.07), ring_(0.36, 0.24, 0.055, 0.07), ring_(0.05, 0.05, 0.05, 0.02)]
    N = len(loops[0])
    v = [p for l in loops for p in l]
    f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(len(loops) - 1) for i in range(N)]
    f.append(tuple((len(loops) - 1) * N + i for i in range(N)))
    mesh(v, f, enamel, "Mop sink", 50)
    lathe([(0.0001, 0.003), (0.02, 0.004), (0.026, 0.0)], brass, "Drain", 16, loc=(0, 0, 0.052))
    box(0, 0.235, 0.25, 0.62, 0.02, 0.30, enamel, 0.008, "Splash back", 3)
    for q in (-1, 1):
        lathe([(0.0001, 0.05), (0.012, 0.048), (0.012, 0.0)], brass, "Tap", 12, loc=(q * 0.10, 0.225, 0.62), rot=(PI / 2, 0, 0))
        tube([(q * 0.10 - 0.028, 0.17, 0.62), (q * 0.10 + 0.028, 0.17, 0.62)], 0.006, brass, "Tap handle", res=2)
    tube([(-0.10, 0.20, 0.62), (-0.10, 0.19, 0.605), (0, 0.17, 0.60), (0, 0.02, 0.60), (0, 0.0, 0.59), (0, 0.0, 0.55)], 0.011, brass, "Spout", res=3)
    tube([(0, 0, 0.0), (0, 0, -0.14), (0, 0.08, -0.18), (0, 0.24, -0.18)], 0.022, iron, "Waste", res=3)
    for q in (-1, 1):
        bar((q * 0.24, 0.24, 0.02), (q * 0.24, -0.12, 0.02), 0.03, 0.03, iron, 0.003, "Sink bracket")


group(sink, "Mop sink", (4.65, PY1 - 0.25, FL + 0.32))
use("mopsink", (4.65, PY1 - 0.25, FL + 0.6), (0.66, 0.5, 0.7), "Mop sink")
# a mop, head down in its bucket
mop = []
for k in range(70):
    a, r = rng.uniform(0, 6.28), rng.uniform(0.0, 0.03)
    q = rng.uniform(0.05, 0.115)
    pts = [(r * math.cos(a), r * math.sin(a), 0.30), ((r + q * 0.7) * math.cos(a + 0.2), (r + q * 0.7) * math.sin(a + 0.2), 0.27), (q * 1.05 * math.cos(a + 0.4), q * 1.05 * math.sin(a + 0.4), 0.15), (q * math.cos(a + 0.6), q * math.sin(a + 0.6), 0.03)]
    v, f = [], []
    for i, p in enumerate(pts):
        w = 0.006
        v += [(p[0] - w * math.sin(a), p[1] + w * math.cos(a), p[2]), (p[0] + w * math.sin(a), p[1] - w * math.cos(a), p[2]), (p[0] * 1.06 + 0.004 * math.cos(a), p[1] * 1.06 + 0.004 * math.sin(a), p[2] + 0.004)]
        if i:
            f += [(3 * i - 3 + t, 3 * i - 3 + (t + 1) % 3, 3 * i + (t + 1) % 3, 3 * i + t) for t in range(3)]
    mop.append((v, f))


def mop_():
    soup(mop, towel, "Mop head")
    lathe([(0.0125, 0.29), (0.0125, 1.42), (0.0001, 1.425)], oak, "Mop handle", 12)
    lathe([(0.022, 0.27), (0.024, 0.33), (0.014, 0.36)], steel, "Mop socket", 14)


e = group(mop_, "Mop", (4.14, PY1 - 0.24, FL + 0.03))
e.rotation_euler = (-0.115, 0.05, 0.4)


def pail(x, y, m, name="Pail", s=1.0):
    lathe([(0.0001, 0.006), (0.105 * s, 0.006), (0.108 * s, 0.0), (0.112 * s, 0.004), (0.15 * s, 0.27 * s), (0.156 * s, 0.274 * s), (0.154 * s, 0.281 * s), (0.147 * s, 0.276 * s), (0.106 * s, 0.012), (0.0001, 0.012)], m, name, 32, loc=(x, y, FL))
    for q in (-1, 1):
        box(x + q * 0.148 * s, y, FL + 0.235 * s, 0.012, 0.035, 0.035, m, 0.003, "Ear")
    tube([(x + 0.155 * s * math.cos(a), y + 0.11 * s * math.sin(a) + 0.0, FL + 0.25 * s - 0.10 * s * math.sin(a) * 0.6) for a in np.linspace(0, PI, 16)], 0.003, steel, "Bail", res=2)


pail(4.14, PY1 - 0.23, tin, "Mop pail")
# old one-sheets, rolled, in a bucket that once held popcorn oil
pail(2.95, PY0 + 0.30, gold_can, "Poster bucket", 1.05)


def roll(x, y, z, r, L, m, lean, name="Rolled poster"):
    """Paper rolled on itself: a spiral you can see down the end of."""
    turns, n = 3.3, 40
    v, f = [], []
    for j, zz in enumerate((0, L)):
        for i in range(n + 1):
            t = i / n
            a = t * turns * 2 * PI
            q = r * (0.62 + 0.38 * t)
            v.append((q * math.cos(a), q * math.sin(a), zz + 0.006 * math.sin(a * 0.7 + r * 90) * j))
    f = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
    o = mesh(v, f, m, name, 180, loc=(x, y, z))
    o.rotation_euler = lean
    if m.name.startswith("Poster"):
        t = o.data.uv_layers.new(name="Tile")
        for l in o.data.loops:
            i = l.vertex_index
            t.data[l.index].uv = ((i % (n + 1)) / n, 0.02 + 0.96 * (i > n))
        o["own"] = True
    return o


ferry, winter = pic("upstairs_poster_ferry", "Poster ferry", rough=0.75), pic("upstairs_poster_winter", "Poster winter", rough=0.75)
for k in range(9):
    a = k * 2.4
    q = 0.028 + 0.055 * (k % 4) / 3
    roll(2.95 + q * math.cos(a), PY0 + 0.30 + q * math.sin(a), FL + 0.02, rng.uniform(0.018, 0.032), rng.uniform(0.68, 0.98), [paper, ferry, paper, winter, paper][k % 5], (rng.uniform(-0.13, 0.06), rng.uniform(-0.12, 0.12), rng.uniform(0, 6)))
use("posters", (2.95, PY0 + 0.32, FL + 0.6), (0.42, 0.42, 1.1), "Rolled posters")
# one that was never taken down, its corner gone soft
def pasted(x, y, z, w, h, m, face, name, lift=0.05):
    nx, nz = 8, 12
    v = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            s, t = i / nx, j / nz
            q = max(0, (s + t) - 1.62) / 0.38
            v.append(((s - 0.5) * w - 0.05 * q * q, -0.0015 - lift * q * q * 1.4, t * h - 0.07 * q * q))
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]
    o = mesh(v, f, m, name, 180, loc=(x, y, z), rot=(0, 0, 0 if face == "-y" else PI))
    t = o.data.uv_layers.new(name="Tile")
    for l in o.data.loops:
        i = l.vertex_index
        t.data[l.index].uv = ((i % (nx + 1)) / nx, (i // (nx + 1)) / nz)
    o["own"] = True
    return o


pasted(3.05, PY1 - 0.001, FL + 0.72, 0.69, 1.04, winter, "-y", "Poster on the wall")


# ---------------------------------------------------------------- film cans, used everywhere
_can = {}


def can(x, y, z, r=0.187, h=0.038, m=tin, label=None, at=None, fine=False, turn=None):
    key = (r, h, m.name, fine)
    if key not in _can:
        p = [(r - 0.006, 0.0), (r, 0.003), (r, h * 0.40), (r + 0.0022, h * 0.42), (r + 0.0022, h - 0.004), (r - 0.003, h)]
        p += {True: [(r - 0.013, h - 0.0008), (r - 0.018, h - 0.0035), (r * 0.55, h - 0.0035), (r * 0.52, h - 0.001), (r * 0.2, h - 0.001), (0.0001, h - 0.002)], False: [(r - 0.018, h - 0.003), (0.0001, h - 0.002)], None: []}[fine]
        p = [(r, 0.0), (r, h * 0.42), (r + 0.0022, h * 0.42), (r + 0.0022, h)] if fine is None else p
        _can[key] = lathe(p, m, "Film can", 44 if fine else 20, 34).data
        o = [q for q in C.scene.objects if q.data is _can[key]][0]
    else:
        o = put(_can[key], "Film can")
    o.location, o.rotation_euler = (x, y, z), (0, 0, turn if turn is not None else rng.uniform(0, 6))
    if label is not None:                                # a strip of tape round the lid, written on
        n, w = 7, 0.155
        rr = r + 0.0030
        k = RECT["labels"][label]
        hh = min(h * 0.92, w * aspect("labels", label))
        v, uv = [], []
        for i in range(n + 1):
            a = at + (i / n - 0.5) * w / rr
            for q in (0, 1):
                v.append((x + rr * math.cos(a), y + rr * math.sin(a), z + h * 0.03 + q * hh))
                uv.append((k[0] + (k[2] - k[0]) * i / n, k[1] + (k[3] - k[1]) * q))
        o = mesh(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], labels, "Can label", 180)
        t = o.data.uv_layers.new(name="Tile")
        for l in o.data.loops:
            t.data[l.index].uv = uv[l.vertex_index]
        o["own"] = True


def stack(x, y, z, n, at, first=0, step=1, m=None, r=0.187, wob=0.012, fine=False):
    for k in range(n):
        h = 0.038
        can(x + rng.uniform(-wob, wob), y + rng.uniform(-wob, wob), z + k * (h + 0.0006), r, h, (m or rng.choice([tin, tin, tin, gold_can, rusty])), f"can{(first + k * step) % 24}" if rng.random() < 0.82 else None, at + rng.uniform(-0.35, 0.35), bool(fine) if k == n - 1 else None)


stack(3.72, PY0 + 0.24, FL, 7, PI / 2, 9)
stack(4.16, PY0 + 0.25, FL, 4, PI / 2, 16)

# ================================================================ THE BOOTH
BX0, BX1, BY0, BY1 = -8.2, 2.0, 5.6, 12.4
P1, P2 = 0.0, -2.4                                       # the two machines, on their lens lines
PORT1, PORT2 = (P1 - 0.18, P1 + 0.18, 8.46, 8.80), (P2 - 0.18, P2 + 0.18, 8.46, 8.80)
VIEW, PEEP = (0.62, 1.92, 8.36, 8.98), (-4.95, -4.45, 8.36, 8.86)
DADO = FL + 1.12
BDOOR = (6.25, 7.15, FL, FL + 2.08)
ODOOR = (8.45, 9.35, FL, FL + 2.02)                      # out to the balcony
SASH = (10.12, 11.16, 8.62, 9.86)
front = [PORT1, PORT2, VIEW, PEEP]
cut_wall("y", BY1, BX0, BX1, FL, TOP, black_wall, front, -1, "Front wall")
for a, b, m in ((FL, DADO, green), (DADO, TOP, smoke)):
    cut_wall("y", BY0, BX0, BX1, a, b, m, (), 1, "Back wall")
    cut_wall("x", BX0, BY0, BY1, a, b, m, [ODOOR, SASH], 1, "West wall")
    cut_wall("x", BX1, BY0, BY1, a, b, m, [BDOOR], -1, "East wall")
for (x, y, w, d) in (((BX0 + BX1) / 2, BY0 + 0.0005, BX1 - BX0, 0.003), (BX1 - 0.0005, (BDOOR[1] + 0.09 + BY1) / 2, 0.003, BY1 - BDOOR[1] - 0.09), (BX1 - 0.0005, (BY0 + BDOOR[0] - 0.09) / 2, 0.003, BDOOR[0] - 0.09 - BY0), (BX0 + 0.0005, (BY0 + 8.28) / 2, 0.003, 8.28 - BY0), (BX0 + 0.0005, (9.52 + BY1) / 2, 0.003, BY1 - 9.52)):
    box(x, y, DADO - 0.012, w, d, 0.024, iron, 0, "Paint line")
quad([(BX0, BY0, FL), (BX1, BY0, FL), (BX1, BY1, FL), (BX0, BY1, FL)], boards, "Booth floor")
quad([(BX0, BY0, TOP), (BX0, BY1, TOP), (BX1, BY1, TOP), (BX1, BY0, TOP)], soffit, "Booth ceiling")
for (x, y, w, d) in (((BX0 + BX1) / 2, BY0 + 0.012, BX1 - BX0, 0.024), ((BX0 + BX1) / 2, BY1 - 0.012, BX1 - BX0, 0.024), (BX1 - 0.012, (BDOOR[1] + 0.09 + BY1) / 2, 0.024, BY1 - BDOOR[1] - 0.09), (BX0 + 0.012, (BY0 + 8.28) / 2, 0.024, 8.28 - BY0), (BX0 + 0.012, (9.52 + BY1) / 2, 0.024, BY1 - 9.52)):
    box(x, y, FL, w, d, 0.13, iron, 0.006, "Skirting")
for x in (-6.55, -4.25, -1.2, 1.15):                     # roof joists, riveted
    box(x, (BY0 + BY1) / 2, TOP - 0.20, 0.012, BY1 - BY0, 0.20, iron, 0.002, "Joist web")
    box(x, (BY0 + BY1) / 2, TOP - 0.21, 0.11, BY1 - BY0, 0.014, iron, 0.003, "Joist flange")
    soup([ball((x + q * 0.035, y, TOP - 0.212), 0.010, 3, 6, 0.6) for y in np.arange(BY0 + 0.15, BY1, 0.42) for q in (-1, 1)], iron, "Rivets")

# ---------------------------------------------------------------- the front wall: ports, shutters, the long window onto the house
for (a0, a1, z0, z1), shut in ((PORT1, 0), (PORT2, 1), (PEEP, 0)):
    lining("y", a0, a1, z0, z1, BY1, BY1 + 0.4, black_wall, "Port reveal")
    surround("y", a0, a1, z0, z1, BY1 - 0.008, 0.035, 0.03, iron, "Port frame", 0.003)
    sheet_glass((a0 + a1) / 2, BY1 + 0.20, z0, a1 - a0, z1 - z0, old_glass, "-y", "Port glass")
    w = a1 - a0
    for q in (-1, 1):                                    # guides for the steel fire shutter, its chain and its fusible link
        box((a0 + a1) / 2 + q * (w / 2 + 0.045), BY1 - 0.030, z0 - 0.02, 0.022, 0.03, (z1 - z0) * 2 + 0.06, iron, 0.003, "Shutter guide")
    zs = z0 - 0.01 if shut else z1 + 0.03
    box((a0 + a1) / 2, BY1 - 0.034, zs, w + 0.075, 0.005, z1 - z0 + 0.02, rusty if shut else iron, 0.001, "Shutter")
    box((a0 + a1) / 2, BY1 - 0.044, zs + 0.03, 0.10, 0.018, 0.012, iron, 0.003, "Shutter lip")
    rod(((a0 + a1) / 2, BY1 - 0.040, zs + z1 - z0), ((a0 + a1) / 2, BY1 - 0.040, 9.72), 0.0028, steel, "Shutter wire", 5)
rod((-5.2, BY1 - 0.040, 9.72), (0.55, BY1 - 0.040, 9.72), 0.008, iron, "Shutter line", 8)
for x in (-4.7, P2, P1, -5.2, 0.55):
    lathe([(0.0001, -0.008), (0.024, -0.008), (0.026, -0.004), (0.020, 0), (0.026, 0.004), (0.024, 0.008), (0.0001, 0.008)], brass, "Pulley", 18, loc=(x, BY1 - 0.040, 9.72), rot=(PI / 2, 0, 0))
rod((0.55, BY1 - 0.045, 9.72), (0.55, BY1 - 0.045, 8.75), 0.0028, steel, "Shutter wire", 5)
lathe([(0.0001, 0.0), (0.012, 0.003), (0.016, 0.02), (0.012, 0.05), (0.004, 0.058)], red_paint, "Shutter pull", 14, loc=(0.55, BY1 - 0.045, 8.70))
slip("fire1", -0.62, BY1 - 0.004, 9.05, 0.22, name="Shutter plate")
a0, a1, z0, z1 = VIEW
lining("y", a0, a1, z0, z1, BY1, BY1 + 0.4, oak, "Window reveal")
surround("y", a0, a1, z0, z1, BY1 - 0.014, 0.075, 0.05, oak, "Window frame", 0.010)
surround("y", a0 + 0.018, a1 - 0.018, z0 + 0.018, z1 - 0.018, BY1 + 0.03, 0.018, 0.03, ebony, "Window bead", 0.005)
sheet_glass((a0 + a1) / 2, BY1 + 0.10, z0, a1 - a0, z1 - z0, old_glass, "-y", "Window glass")
box((a0 + a1) / 2, BY1 - 0.045, z0 - 0.095, a1 - a0 + 0.22, 0.09, 0.026, oak, 0.008, "Window sill")
use("window", ((a0 + a1) / 2, BY1, 8.67), (1.3, 0.2, 0.62), "Window onto the house", 2.2, "room")


# ---------------------------------------------------------------- the machine
TILT = math.radians(-10.5)
GATE = Vector((P1, 11.37, 8.845))
HEAD = Matrix.Translation(GATE) @ Matrix.Rotation(TILT, 4, "X")
PATH = [(0, 0.66, 0.150, -1), (0.05, 0.262, 0.010, 1), (0.056, 0.160, 0.0165, -1), (0.0155, 0.196, 0.0155, 1), (0.0135, -0.072, 0.0135, 1), (0.016, -0.128, 0.020, 1), (0.062, -0.128, 0.0165, -1),
        (0.050, -0.232, 0.010, 1), (0.030, -0.335, 0.027, 1), (0.078, -0.345, 0.011, -1), (0.062, -0.418, 0.0165, 1), (0.075, -0.485, 0.009, -1), (0, -0.80, 0.205, -1)]


def belt(cs, step=0.0045):
    """A strip pulled tight round rollers: (y, z, radius, +1 turning left / -1 right)."""
    T = []
    for (y0, z0, r0, s0), (y1, z1, r1, s1) in zip(cs, cs[1:]):
        dy, dz = y1 - y0, z1 - z0
        ph = math.atan2(dz, dy) - math.asin(max(-1, min(1, (s1 * r1 - s0 * r0) / math.hypot(dy, dz))))
        n = (-math.sin(ph), math.cos(ph))
        T.append(((y0 - s0 * r0 * n[0], z0 - s0 * r0 * n[1]), (y1 - s1 * r1 * n[0], z1 - s1 * r1 * n[1])))
    P = []
    for i, (a, b) in enumerate(T):
        if i:
            y, z, r, s = cs[i]
            p = T[i - 1][1]
            a0_, a1_ = math.atan2(p[1] - z, p[0] - y), math.atan2(a[1] - z, a[0] - y)
            d = (a1_ - a0_) * s % (2 * PI)
            d = 0 if d > 6.2 else d
            m = max(1, int(d * r / step))
            P += [(y + r * math.cos(a0_ + s * d * q / m), z + r * math.sin(a0_ + s * d * q / m)) for q in range(m + 1)]
        else:
            P.append(a)
        P.append(b)
    return P


def flange(R, m, holes=6, hub=0.052, name="Flange"):
    """A reel side stamped from sheet: egg-shaped windows, a rolled rim, a raised ring round the hub."""
    from mathutils.geometry import delaunay_2d_cdt
    loops = [[(R * math.cos(a), R * math.sin(a)) for a in np.linspace(0, 2 * PI, 72, endpoint=False)], [(0.013 * math.cos(a), 0.013 * math.sin(a)) for a in np.linspace(0, 2 * PI, 14, endpoint=False)]]
    cut_ = [loops[1]]
    for k in range(holes):
        t = 2 * PI * k / holes
        l = []
        for a in np.linspace(0, 2 * PI, 26, endpoint=False):
            rr = 0.575 * R + 0.265 * R * math.cos(a)
            w = 0.165 * R * (1 + 0.42 * math.cos(a)) * math.sin(a)
            l.append((rr * math.cos(t) - w * math.sin(t), rr * math.sin(t) + w * math.cos(t)))
        cut_.append(l)
        u = t + PI / holes
        cut_.append([(0.81 * R * math.cos(u) + 0.036 * R * math.cos(a), 0.81 * R * math.sin(u) + 0.036 * R * math.sin(a)) for a in np.linspace(0, 2 * PI, 12, endpoint=False)])
        cut_.append([(0.265 * R * math.cos(u) + 0.022 * R * math.cos(a), 0.265 * R * math.sin(u) + 0.022 * R * math.sin(a)) for a in np.linspace(0, 2 * PI, 9, endpoint=False)])
    loops = [loops[0]] + cut_
    vs, es = [], []
    for l in loops:
        n = len(vs)
        vs += [Vector(p) for p in l]
        es += [(n + i, n + (i + 1) % len(l)) for i in range(len(l))]
    out = delaunay_2d_cdt(vs, es, [], 0, 1e-6)
    V, T = out[0], out[2]

    def within(p, l):
        r = False
        for (x0, y0), (x1, y1) in zip(l, l[1:] + l[:1]):
            if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
                r = not r
        return r
    tri = []
    for t in T:
        c = sum((V[i] for i in t), Vector((0, 0))) / 3
        if c.length < R and not any(within(c, l) for l in cut_):
            tri.append(tuple(t))
    n, h = len(V), 0.0009
    v = [(p.x, p.y, -h) for p in V] + [(p.x, p.y, h) for p in V]
    f = [t[::-1] for t in tri] + [tuple(i + n for i in t) for t in tri]
    side = {}
    for t in tri:
        for a, b in zip(t, t[1:] + t[:1]):
            side[(a, b)] = 1
    f += [(a, b, b + n, a + n) for a, b in side if (b, a) not in side]
    a = mesh(v, f, m, name)
    b = lathe([(R - 0.007, -0.0012), (R - 0.001, -0.0042), (R + 0.0035, 0), (R - 0.001, 0.0042), (R - 0.007, 0.0012)], m, name + " rim", 72 if R > 0.2 else 52, 60)
    c = lathe([(hub, 0.0009), (hub - 0.003, 0.0035), (0.030, 0.0042), (0.028, 0.0028), (0.012, 0.0028)], m, name + " boss", 32)
    c2 = lathe([(0.012, -0.0028), (0.028, -0.0028), (0.030, -0.0042), (hub - 0.003, -0.0035), (hub, -0.0009)], m, name + " boss", 32)
    return [a, b, c, c2]


_fl = {}


def reel(R, pack, pm, m=alu, name="Reel", tail=True):
    """A whole reel round the x axis: two sides, the hub, and film wound on it a little unevenly."""
    ps = []
    key = (R, m.name)
    for q in (-1, 1):
        if key not in _fl:
            _fl[key] = [o.data for o in flange(R, m)]
            for o in list(C.scene.objects):
                if o.data in _fl[key]:
                    bpy.data.objects.remove(o)
        for d in _fl[key]:
            ps.append(put(d, name + " side", (q * 0.0215, 0, 0), (0, PI / 2, 0)))
    ps.append(lathe([(0.0365, -0.0205), (0.0365, 0.0205)], ebony, name + " hub", 32, rot=XROT))
    if pack > 0.04:
        prof = [(0.036, -0.0172)]
        n = 8
        for i in range(n):
            r0 = 0.037 + (pack - 0.037) * i / n
            r1 = 0.037 + (pack - 0.037) * (i + 1) / n - 0.0006
            o_ = 0.0172 + rng.uniform(-0.0005, 0.0009)
            prof += [(r0, -o_), (r1, -o_)]
        half = [(r, -x) for r, x in prof[::-1]]
        ps.append(lathe(prof + [(pack, -0.0172), (pack, 0.0172)] + half, pm, name + " film", 44, 30, rot=XROT))
    return ps


def knob(x, y, z, r, L, rot, m=ebony, name="Knob", ribs=14):
    """A hand knob with grooves for wet fingers."""
    v, f = [], []
    n = ribs * 2
    for (q, zz) in ((0.55, 0.0), (0.98, 0.002), (1, 0.18 * L), (1, 0.8 * L), (0.94, 0.96 * L), (0.75, L), (0.0001, L * 1.01)):
        for i in range(n):
            a = 2 * PI * i / n
            k = r * q * (1 - (0.07 if i % 2 and 0.0 < zz < 0.95 * L else 0))
            v.append((k * math.cos(a), k * math.sin(a), zz))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(6) for i in range(n)]
    return mesh(v, f, m, name, 40, loc=(x, y, z), rot=rot)


def toggle(x, y, z, key, up=True, w=None, big=1.0):
    """A bat-handle switch on a face looking +x, and its worn label."""
    lathe([(0.016 * big, 0), (0.016 * big, 0.004), (0.010 * big, 0.006), (0.009 * big, 0.012), (0.0001, 0.013)], nickel, "Switch collar", 18, loc=(x, y, z), rot=XROT)
    a, b = Vector((x + 0.009, y, z)), Vector((x + 0.034 * big, y, z + (0.016 if up else -0.016) * big))
    o = lathe([(0.003 * big, 0), (0.0048 * big, 0.02 * big), (0.0056 * big, 0.028 * big), (0.004 * big, 0.033 * big), (0.0001, 0.034 * big)], nickel, "Switch bat", 12, loc=a)
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    ww = w or 0.0095 * len(key.split("_")[-1]) + 0.018
    slip(key, x + 0.0012, y, z - 0.046 * big, ww, "+x", name="Switch label")


def head_parts():
    """Everything that leans with the lens. y runs down the beam, z up, +x is the side the projectionist stands. The gate is 0, 0, 0."""
    # ---- lamphouse: rolled steel, louvred, hot
    prof = [(-0.215, -0.28), (0.215, -0.28), (0.215, 0.12)] + [(0.215 * math.cos(a), 0.12 + 0.215 * math.sin(a)) for a in np.linspace(0.18, PI - 0.18, 13)] + [(-0.215, 0.12)]
    prof = [(x, z if z < 0.13 else 0.12 + (z - 0.12) * 0.98) for x, z in prof]
    rings = [(-1.02, 0.94), (-1.012, 0.985), (-1.0, 1.0), (-0.70, 1.0), (-0.695, 0.993), (-0.69, 1.0), (-0.26, 1.0), (-0.248, 0.985), (-0.24, 0.94)]
    v = [(x * k, y, 0.03 + (z - 0.03) * k) for y, k in rings for x, z in prof]
    n = len(prof)
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
    f += [tuple(range(n)), tuple(range((len(rings) - 1) * n, len(rings) * n))[::-1]]
    mesh(v, f, crackle, "Lamphouse", 32)
    for y in (-0.985, -0.275):                           # bands and their rivets
        pts = [(x * 1.004, 0.03 + (z - 0.03) * 1.004) for x, z in prof]
        m_ = len(pts)
        vv = [(x, y + d, z) for d in (-0.013, 0.013) for x, z in pts] + [(x * 1.011, y + d, 0.03 + (z - 0.03) * 1.011) for d in (-0.011, 0.011) for x, z in pts]
        ff = [(i, (i + 1) % m_, 2 * m_ + (i + 1) % m_, 2 * m_ + i) for i in range(m_)] + [(2 * m_ + i, 2 * m_ + (i + 1) % m_, 3 * m_ + (i + 1) % m_, 3 * m_ + i) for i in range(m_)] + [(3 * m_ + i, 3 * m_ + (i + 1) % m_, m_ + (i + 1) % m_, m_ + i) for i in range(m_)]
        mesh(vv, ff, grey, "Lamphouse band", 30)
        screws([(0.2185, y, z) for z in np.arange(-0.25, 0.13, 0.06)], XROT, nickel, 0.0052)
    # the door, on two hinges, never quite shut: white light in the gap
    box(0.2175, -0.62, -0.245, 0.010, 0.56, 0.37, crackle, 0.004, "Lamphouse door", 3)
    box(0.2158, -0.3385, -0.243, 0.003, 0.0035, 0.366, arc, 0, "Door gap")
    for y in (-0.88, -0.36):
        for z in (-0.19, 0.05):
            if y < -0.5:
                lathe([(0.0001, 0), (0.0065, 0), (0.0065, 0.055), (0.0001, 0.055)], nickel, "Door hinge", 10, loc=(0.224, y - 0.022, z))
                box(0.2235, y + 0.004, z + 0.006, 0.003, 0.045, 0.043, nickel, 0.001, "Hinge leaf")
    box(0.229, -0.375, -0.085, 0.012, 0.035, 0.055, nickel, 0.004, "Door catch")
    o = bar((0.237, -0.372, -0.058), (0.262, -0.41, -0.058), 0.010, 0.016, nickel, 0.003, "Catch lever")
    knob(0.258, -0.408, -0.058, 0.011, 0.018, XROT)
    for i in range(7):                                   # louvres
        z = -0.215 + i * 0.019
        vv = [(0.2226, y, z) for y in (-0.80, -0.62)] + [(0.2226, y, z + 0.012) for y in (-0.795, -0.625)] + [(0.2315, y, z + 0.001) for y in (-0.795, -0.625)]
        mesh(vv, [(4, 5, 3, 2), (0, 4, 2), (5, 1, 3)], crackle, "Louvre", 20)
        box(0.2228, -0.71, z - 0.0005, 0.0012, 0.165, 0.0022, arc, 0, "Louvre light")
    # the peep window over the arc
    lathe([(0.031, 0.0), (0.034, 0.006), (0.030, 0.011), (0.024, 0.010), (0.023, 0.004)], brass, "Arc window ring", 28, loc=(0.222, -0.50, -0.02), rot=XROT)
    lathe([(0.0001, 0.0045), (0.024, 0.0045)], ruby, "Arc window", 24, loc=(0.222, -0.50, -0.02), rot=XROT)
    slip("hot", 0.2232, -0.715, 0.035, 0.135, "+x")
    slip("num1", 0.2245, -0.44, 0.045, 0.05, "+x")
    # back plate: meters, the old carbon feeds blanked off when it went over to xenon
    box(0, -1.022, -0.24, 0.37, 0.012, 0.46, grey, 0.006, "Back plate", 3)
    for x, k in ((-0.085, "volts"), (0.085, "amps")):
        lathe([(0.0001, 0.0), (0.066, 0.0), (0.068, 0.004), (0.068, 0.018), (0.062, 0.022), (0.057, 0.018), (0.056, 0.012)], ebony, "Meter case", 32, loc=(x, -1.028, 0.09), rot=(PI / 2, 0, 0))
        slip(k, x, -1.0405, 0.05, 0.080, "-y")
        lathe([(0.0001, 0.0165), (0.057, 0.0165)], case_glass, "Meter glass", 28, loc=(x, -1.028, 0.09), rot=(PI / 2, 0, 0))
    for x in (-0.09, 0.09):
        lathe([(0.0001, 0.0), (0.030, 0.0), (0.030, 0.004), (0.0001, 0.005)], nickel, "Blank", 24, loc=(x, -1.028, -0.06), rot=(PI / 2, 0, 0))
        screws([(x + 0.02 * c, -1.032, -0.06 + 0.02 * s) for c, s in ((1, 0), (-0.5, 0.87), (-0.5, -0.87))], (PI / 2, 0, 0), brass, 0.0032)
    slip("xenon", 0, -1.0295, -0.155, 0.13, "-y")
    knob(-0.10, -1.028, -0.19, 0.020, 0.030, (PI / 2, 0, 0))
    slip("sw_fan", -0.10, -1.0295, -0.228, 0.036, "-y")
    lathe([(0.017, 0.0), (0.017, 0.006), (0.012, 0.007), (0.012, 0.018), (0.0001, 0.019)], red_paint, "Strike button", 22, loc=(0.10, -1.028, -0.19), rot=(PI / 2, 0, 0))
    slip("sw_strike", 0.10, -1.0295, -0.228, 0.05, "-y")
    screws([(sx * 0.17, -1.028, z) for sx in (-1, 1) for z in (-0.22, 0.0, 0.20)], (PI / 2, 0, 0), nickel, 0.005)
    # the hood where the flue goes in
    lathe([(0.115, 0.0), (0.112, 0.02), (0.088, 0.055), (0.083, 0.06), (0.083, 0.11)], crackle, "Flue hood", 32, loc=(0, -0.62, 0.325))
    # ---- snout, dowser, shutter
    lathe([(0.0001, 0.0), (0.128, 0.0), (0.128, 0.012), (0.098, 0.02), (0.075, 0.075), (0.070, 0.092), (0.0001, 0.092)], grey, "Snout", 36, loc=(0, -0.242, 0), rot=YROT)
    box(0, -0.140, -0.075, 0.150, 0.022, 0.150, grey, 0.008, "Dowser box", 3)
    bar((0.074, -0.140, 0.05), (0.135, -0.140, 0.075), 0.010, 0.006, nickel, 0.002, "Dowser lever")
    lathe([(0.0001, 0.026), (0.010, 0.022), (0.013, 0.012), (0.009, 0.002), (0.0001, 0)], red_paint, "Dowser knob", 14, loc=(0.133, -0.140, 0.074), rot=(0, 1.2, 0))
    # ---- picture head: a cast back plate, gears behind it, the film side open to the room
    box(-0.043, 0.080, -0.225, 0.016, 0.255, 0.475, grey, 0.007, "Head plate", 3)
    box(-0.115, 0.080, -0.205, 0.128, 0.225, 0.43, grey, 0.030, "Gear case", 5)
    for z0_, z1_ in ((-0.225, -0.024), (0.024, 0.250)):
        box(0.010, -0.044, z0_, 0.094, 0.009, z1_ - z0_, grey, 0.002, "Head back")
    for z0_, z1_ in ((-0.225, -0.052), (0.052, 0.250)):
        box(0.010, 0.204, z0_, 0.094, 0.009, z1_ - z0_, grey, 0.002, "Head front")
    for y0_, y1_ in ((-0.048, 0.026), (0.075, 0.208)):
        box(0.010, (y0_ + y1_) / 2, 0.242, 0.094, y1_ - y0_, 0.009, grey, 0.002, "Head top")
    for y0_, y1_ in ((-0.048, 0.026), (0.075, 0.208)):
        box(0.010, (y0_ + y1_) / 2, -0.226, 0.094, y1_ - y0_, 0.009, grey, 0.002, "Head floor")
    # its glass door, swung right open
    def door_():
        surround("x", 0.02, 0.232, 0.02, 0.440, 0, 0.018, 0.010, grey, "Head door", 0.003)
        sheet_glass(0, 0.126, 0.02, 0.212, 0.42, clear, "+x", "Head door glass")
        knob(0.004, 0.232, 0.22, 0.010, 0.014, XROT, nickel)
    e = group(door_, "Head door", (0.060, 0.210, -0.215))
    e.rotation_euler = (0, 0, math.radians(-100))
    for z in (-0.17, 0.15):
        lathe([(0.0001, 0), (0.005, 0), (0.005, 0.05), (0.0001, 0.05)], nickel, "Head hinge", 10, loc=(0.060, 0.212, z))
    # gate: polished runners, the aperture, a sprung shoe on the lens side
    for (x, z, w, h) in ((0, 0.046, 0.052, 0.075), (0, -0.052, 0.052, 0.044), (-0.019, -0.009, 0.014, 0.056), (0.019, -0.009, 0.014, 0.056)):
        box(x, -0.0075, z if z < 0 else 0.0085, w, 0.010, h if z < 0 else 0.10, nickel, 0.0015, "Trap")
    mesh([(-0.0115, -0.0065, -0.0085), (0.0115, -0.0065, -0.0085), (0.0115, -0.0065, 0.0085), (-0.0115, -0.0065, 0.0085)], [(0, 1, 2, 3)], lens_glow, "Aperture")
    for x in (-0.0155, 0.0155):
        box(x, 0.0055, -0.052, 0.0045, 0.006, 0.135, nickel, 0.001, "Pressure pad")
        for z in (-0.03, 0.055):
            lathe([(0.0035, 0), (0.0035, 0.016), (0.0001, 0.016)], brass, "Pad spring", 8, loc=(x, 0.0085, z), rot=YROT)
    for x in (-0.021, 0.021):
        box(x, 0.022, -0.055, 0.006, 0.010, 0.145, nickel, 0.002, "Gate frame")
    box(0, 0.022, 0.085, 0.048, 0.012, 0.010, nickel, 0.002, "Gate frame")
    bar((0.024, 0.024, 0.088), (0.046, 0.040, 0.110), 0.006, 0.008, nickel, 0.002, "Gate lever")
    knob(0.046, 0.040, 0.106, 0.007, 0.012, XROT, red_paint)
    # sprockets with every tooth, shafts through to the gears, sprung shoes
    teeth = []
    for (y, z, r, n_) in ((0.056, 0.160, 0.0162, 20), (0.0135, -0.072, 0.0132, 16), (0.062, -0.128, 0.0162, 20), (0.062, -0.418, 0.0162, 20)):
        lathe([(0.0001, -0.0205), (r, -0.0205), (r, -0.0115), (r * 0.62, -0.010), (r * 0.62, 0.010), (r, 0.0115), (r, 0.0205), (r * 0.5, 0.0215), (r * 0.45, 0.026), (0.0001, 0.0265)], nickel, "Sprocket", 28, loc=(0, y, z), rot=XROT)
        rod((-0.036, y, z), (0, y, z), 0.005, steel, "Shaft", 10)
        for x in (-0.0141, 0.0141):
            for i in range(n_):
                a = 2 * PI * i / n_
                c, s = math.cos(a), math.sin(a)
                b, w, h = r - 0.0004, 0.0009, 0.0021
                p = [(x + dx * w * 1.2, y + c * b - s * w * dq, z + s * b + c * w * dq) for dx, dq in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                q = [(x + dx * w * 0.7, y + c * (b + h) - s * w * 0.4 * dq, z + s * (b + h) + c * w * 0.4 * dq) for dx, dq in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                teeth.append((p + q, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
    soup(teeth, nickel, "Sprocket teeth", 30)
    for (y, z, r) in ((0.05, 0.262, 0.0098), (0.050, -0.232, 0.0098), (0.078, -0.345, 0.0108), (0.075, -0.485, 0.0088), (0.0905, 0.150, 0.0075), (0.0965, -0.132, 0.0075), (0.030, -0.430, 0.0075)):
        lathe([(0.0001, -0.0205), (r * 1.18, -0.0205), (r * 1.18, -0.0175), (r, -0.0165), (r, 0.0165), (r * 1.18, 0.0175), (r * 1.18, 0.0205), (r * 0.5, 0.021), (r * 0.5, 0.025), (0.0001, 0.0255)], nickel, "Roller", 20, loc=(0, y, z), rot=XROT)
        rod((-0.036, y, z), (0, y, z), 0.0035, steel, "Roller pin", 8)
    for (y, z, y1, z1) in ((0.0905, 0.150, 0.095, 0.195), (0.0965, -0.132, 0.105, -0.09), (0.030, -0.430, 0.012, -0.455)):
        bar((-0.024, y, z), (-0.024, y1, z1), 0.004, 0.010, brass, 0.001, "Shoe arm")
        lathe([(0.0001, 0.018), (0.007, 0.017), (0.0075, 0.0)], brass, "Shoe pivot", 12, loc=(-0.036, y1, z1), rot=XROT)
    # oil: a sight glass, the drip tray, a film of it down the plate
    lathe([(0.0001, 0.006), (0.012, 0.006), (0.016, 0.004), (0.017, 0.0)], brass, "Oil glass ring", 20, loc=(-0.035, 0.150, 0.06), rot=XROT)
    lathe([(0.0001, 0.0075), (0.011, 0.0070)], amber_glass, "Oil glass", 18, loc=(-0.035, 0.150, 0.06), rot=XROT)
    # ---- lens
    lens = [(0.018, 0.030), (0.0305, 0.030), (0.0305, 0.075), (0.0345, 0.078), (0.0345, 0.150), (0.037, 0.153), (0.037, 0.198), (0.0405, 0.202), (0.0405, 0.236), (0.037, 0.240), (0.037, 0.262), (0.0425, 0.266), (0.0435, 0.292), (0.0415, 0.296), (0.039, 0.293), (0.0375, 0.280)]
    lathe(lens, brass, "Lens barrel", 48, 25, rot=YROT)
    knurl = []
    for i in range(48):
        a = 2 * PI * i / 48
        c, s = math.cos(a), math.sin(a)
        p = [(0.0402 * c - q * 0.0014 * s, y, 0.0402 * s + q * 0.0014 * c) for y in (0.206, 0.232) for q in (-1, 1)] + [(0.0424 * c, y, 0.0424 * s) for y in (0.207, 0.231)]
        knurl.append((p, [(0, 4, 5, 2), (1, 3, 5, 4), (0, 1, 4), (2, 5, 3)]))
    soup(knurl, brass, "Lens knurl", 20)
    lathe([(0.0001, 0.284), (0.018, 0.2835), (0.0375, 0.280)], lens_glow, "Lens glass", 36, 180, rot=YROT)
    lathe([(0.0385, 0.118), (0.046, 0.118), (0.048, 0.121), (0.048, 0.143), (0.046, 0.146), (0.0385, 0.146)], grey, "Lens clamp", 36, rot=YROT)
    box(-0.040, 0.215 - 0.083, -0.012, 0.024, 0.030, 0.024, grey, 0.003, "Clamp arm")
    lathe([(0.0001, 0.030), (0.007, 0.029), (0.008, 0.022), (0.0045, 0.020), (0.0045, 0.0)], brass, "Clamp screw", 12, loc=(0, 0.132, 0.046))
    knob(0.058, 0.176, -0.150, 0.017, 0.026, XROT)       # focus and framing, on the front lip where the hand falls
    rod((0.0, 0.176, -0.150), (0.058, 0.176, -0.150), 0.004, steel, "Focus shaft", 8)
    knob(0.058, 0.176, 0.200, 0.020, 0.022, XROT)
    rod((0.0, 0.176, 0.200), (0.058, 0.176, 0.200), 0.004, steel, "Framing shaft", 8)
    # ---- sound head
    box(-0.043, 0.050, -0.475, 0.016, 0.235, 0.245, crackle, 0.006, "Sound plate", 3)
    box(-0.105, 0.050, -0.462, 0.110, 0.205, 0.225, crackle, 0.020, "Sound case", 4)
    for y0_, y1_ in ((-0.066, 0.036), (0.066, 0.166)):
        box(0.004, (y0_ + y1_) / 2, -0.238, 0.082, y1_ - y0_, 0.008, crackle, 0.002, "Sound top")
    for y0_, y1_ in ((-0.066, 0.052), (0.098, 0.166)):
        box(0.004, (y0_ + y1_) / 2, -0.478, 0.082, y1_ - y0_, 0.008, crackle, 0.002, "Sound floor")
    box(0.004, -0.0625, -0.478, 0.082, 0.007, 0.245, crackle, 0.002, "Sound back")
    lathe([(0.0001, -0.0205), (0.0262, -0.0205), (0.0265, -0.018), (0.0262, 0.016), (0.0275, 0.018), (0.0275, 0.021), (0.012, 0.022), (0.010, 0.028), (0.0001, 0.029)], nickel, "Sound drum", 36, loc=(0, 0.030, -0.335), rot=XROT)
    lathe([(0.0001, 0.0), (0.016, 0.0), (0.016, 0.036), (0.012, 0.040), (0.0001, 0.040)], crackle, "Exciter can", 20, loc=(-0.034, -0.030, -0.335), rot=XROT)
    lathe([(0.0001, 0.0415), (0.0085, 0.0412)], ruby, "Exciter lamp", 16, loc=(-0.034, -0.030, -0.335), rot=XROT)
    rod((-0.005, -0.016, -0.335), (-0.005, 0.0015, -0.335), 0.0065, brass, "Slit lens", 12)
    lathe([(0.0001, 0.0), (0.062, 0.0), (0.064, 0.004), (0.064, 0.020), (0.060, 0.024), (0.020, 0.018), (0.016, 0.028), (0.0001, 0.028)], nickel, "Flywheel", 40, loc=(-0.160, 0.030, -0.335), rot=(0, -PI / 2, 0))
    # ---- reel arms: cast, cored out, a spindle and a brake at the end
    for sgn, z0_, zc in ((1, 0.235, 0.66), (-1, -0.468, -0.80)):
        vv = []
        for t in np.linspace(0, 1, 7):
            w = 0.055 * (1 - t) + 0.024 * t + 0.02 * (1 - t) ** 3
            y = 0.030 * (1 - t)
            vv += [(-0.062, y - w, z0_ + (zc - z0_) * t), (-0.062, y + w, z0_ + (zc - z0_) * t), (-0.040, y + w, z0_ + (zc - z0_) * t), (-0.040, y - w, z0_ + (zc - z0_) * t)]
        ff = [(4 * j + i, 4 * j + (i + 1) % 4, 4 * j + 4 + (i + 1) % 4, 4 * j + 4 + i) for j in range(6) for i in range(4)] + [(0, 3, 2, 1), (24, 25, 26, 27)]
        mesh(vv, ff, grey, "Reel arm")
        lathe([(0.0001, -0.075), (0.030, -0.075), (0.034, -0.070), (0.034, -0.032), (0.026, -0.028), (0.0062, -0.0275), (0.0062, 0.034), (0.0040, 0.040), (0.0001, 0.040)], nickel, "Spindle", 24, loc=(0, 0, zc), rot=XROT)
        box(0.046, 0, zc - 0.005, 0.022, 0.0055, 0.010, nickel, 0.001, "Spindle latch")
    # film, all the way through
    film([(0, y, z) for y, z in belt(PATH)], dark=False, name="Threaded film")
    # ---- the bed it all sits on
    box(0, -0.64, -0.325, 0.30, 0.86, 0.045, grey, 0.010, "Bed", 3)
    box(-0.115, -0.05, -0.325, 0.075, 0.36, 0.045, grey, 0.010, "Bed arm", 3)
    box(-0.115, 0.05, -0.30, 0.060, 0.17, 0.10, grey, 0.012, "Head foot", 3)
    for y in (-0.93, -0.36):
        for x in (-0.12, 0.12):
            lathe([(0.0001, 0.05), (0.010, 0.05), (0.010, 0.036), (0.014, 0.034), (0.014, 0.0)], nickel, "Lamphouse bolt", 6, 20, loc=(x, y, -0.325 + 0.045 - 0.034))
    # motor on the far side, with its belt
    lathe([(0.0001, -0.12), (0.050, -0.12), (0.062, -0.108), (0.062, 0.03), (0.050, 0.045), (0.018, 0.05), (0.008, 0.052), (0.008, 0.075)], crackle, "Motor", 28, loc=(-0.215, 0.10, -0.40), rot=XROT)


old = set(C.scene.objects)
machine = group(head_parts, "Projector one", GATE, (TILT, 0, 0))
# moving parts, each on its axle
def at_head(p):
    return HEAD @ Vector(p)


top_at, low_at = at_head((0, 0, 0.66)), at_head((0, 0, -0.80))
for name, at_, pack, pm in (("reel.top", top_at, 0.150, leader), ("reel.bottom", low_at, 0.205, leader)):
    ps = reel(0.272, pack, pm, name="Reel " + name[5:])
    e = gather(ps, "Hub " + name)
    e.location, e.rotation_euler = at_, (rng.uniform(0, 1), 0, 0)
    node(name, [e], at_)
    meta["nodes"][name].update(axis=[1, 0, 0], rpm=-16 if name == "reel.top" else -12)


def blades():
    """Two blades and a hub, seen turning over the top of its guard."""
    R = 0.118
    v, f = [], []
    for k in range(2):
        a0_ = k * PI + 0.35
        arc_ = [(R * math.cos(a), R * math.sin(a)) for a in np.linspace(a0_, a0_ + 1.75, 18)]
        inn = [(0.026 * math.cos(a), 0.026 * math.sin(a)) for a in np.linspace(a0_, a0_ + 1.75, 18)]
        for h in (-0.0007, 0.0007):
            n = len(v)
            v += [(x, h, z) for x, z in arc_ + inn]
            f += [(n + i, n + i + 1, n + 19 + i, n + 18 + i) if h > 0 else (n + 18 + i, n + 19 + i, n + i + 1, n + i) for i in range(17)]
    mesh(v, f, alu, "Shutter blade")
    lathe([(0.0001, -0.012), (0.018, -0.012), (0.028, -0.003), (0.028, 0.003), (0.012, 0.010), (0.0001, 0.011)], nickel, "Shutter hub", 24, rot=YROT)


sh_at = at_head((0, -0.092, 0.118))
e = group(blades, "Shutter", sh_at, (TILT, 0, 0))
node("shutter", [e], sh_at)
ax = HEAD.to_3x3() @ Vector((0, 1, 0))
meta["nodes"]["shutter"].update(axis=list(ax), rpm=1440)


def guard():
    pts = [(0.128 * math.cos(a), -0.092, 0.118 + 0.128 * math.sin(a)) for a in np.linspace(-0.4, PI + 0.4, 24)]
    for d in (-0.016, 0.016):
        tube([(p[0], p[1] + d, p[2]) for p in pts], 0.0032, nickel, "Shutter guard", res=2)
    for i in (2, 7, 12, 16, 21):
        rod((pts[i][0], -0.110, pts[i][2]), (pts[i][0], -0.074, pts[i][2]), 0.0028, nickel, "Shutter guard", 6)
    box(-0.118, -0.092, 0.03, 0.022, 0.030, 0.17, grey, 0.004, "Shutter bracket")
    rod((0, -0.118, 0.118), (0, -0.070, 0.118), 0.006, nickel, "Shutter axle", 10)
    bar((-0.115, -0.112, 0.118), (0, -0.112, 0.118), 0.006, 0.016, grey, 0.001, "Axle arm")


group(guard, "Guard", GATE, (TILT, 0, 0))


def pedestal(px, full=True):
    """The iron it all stands on: a column with a waist, a foot like a sewing machine's, a quadrant to set the angle."""
    v = []
    for z, x, y0_, y1_ in ((0.075, 0.225, 10.05, 10.98), (0.11, 0.215, 10.07, 10.95), (0.17, 0.155, 10.22, 10.86), (0.30, 0.128, 10.30, 10.80), (0.62, 0.122, 10.32, 10.79), (0.78, 0.140, 10.25, 10.86), (0.835, 0.150, 10.20, 10.90)):
        r = 0.045
        for sx, sy, a0_ in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for a in np.radians(np.linspace(a0_, a0_ + 90, 5)):
                v.append((px + sx * (x - r) + r * math.cos(a), (y0_ + y1_) / 2 + sy * ((y1_ - y0_) / 2 - r) + r * math.sin(a), FL + z))
    f = [(j * 20 + i, j * 20 + (i + 1) % 20, j * 20 + 20 + (i + 1) % 20, j * 20 + 20 + i) for j in range(6) for i in range(20)] + [tuple(range(120, 140))]
    mesh(v, f, crackle, "Pedestal", 30)
    box(px, 10.52, FL + 0.035, 0.50, 1.02, 0.045, crackle, 0.014, "Pedestal foot", 4)
    for x in (-0.20, 0.20):
        for y in (10.07, 10.97):
            lathe([(0.032, 0.0), (0.030, 0.008), (0.010, 0.012), (0.010, 0.055), (0.0165, 0.055), (0.0165, 0.066), (0.010, 0.068), (0.0001, 0.070)], nickel, "Levelling foot", 12, 30, loc=(px + x, y, FL + 0.002 + 0.03))
    if not full:
        return
    for s in (-1, 1):                                    # quadrant plates
        v = [(px + s * 0.150, 10.20 + 0.70 * t, FL + z) for t, z in ((0, 0.80), (1, 0.80), (1, 0.915), (0.72, 0.965), (0.25, 1.05), (0, 1.085))]
        v += [(p[0] + s * 0.012, p[1], p[2]) for p in v]
        mesh(v, [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(i, 6 + i, 6 + (i + 1) % 6, (i + 1) % 6) for i in range(6)], grey, "Quadrant")
        for y, z in ((10.30, 0.98), (10.80, 0.875)):
            lathe([(0.0001, 0.020), (0.011, 0.020), (0.013, 0.014), (0.017, 0.012), (0.017, 0.0)], nickel, "Quadrant bolt", 6, 20, loc=(px + s * 0.162, y, FL + z), rot=(0, s * PI / 2, 0))
    x = px + 0.128
    box(x + 0.012, 10.55, FL + 0.36, 0.022, 0.40, 0.36, grey, 0.005, "Switch plate", 3)
    x += 0.0235
    slip("maker", x + 0.0008, 10.55, FL + 0.632, 0.19, "+x")
    for i, (k, up) in enumerate((("sw_motor", 1), ("sw_lamp", 1), ("sw_sound", 0), ("sw_change", 0))):
        toggle(x, 10.415 + i * 0.090, FL + 0.545, k, up, big=1.1, w=0.050 if k != "sw_change" else 0.066)
    for i, m in enumerate((jewel_g, jewel_r)):
        lathe([(0.0105, 0.0), (0.0115, 0.006), (0.0085, 0.008)], nickel, "Jewel ring", 18, loc=(x, 10.415 + i * 0.09, FL + 0.598), rot=XROT)
        lathe([(0.0085, 0.006), (0.006, 0.0125), (0.0001, 0.0145)], m, "Jewel", 16, loc=(x, 10.415 + i * 0.09, FL + 0.598), rot=XROT)
    lathe([(0.026, 0.0), (0.027, 0.006), (0.014, 0.009), (0.013, 0.026), (0.026, 0.030), (0.027, 0.040), (0.020, 0.046), (0.0001, 0.047)], red_paint, "Stop button", 26, loc=(x, 10.68, FL + 0.44), rot=XROT)
    knob(x, 10.46, FL + 0.44, 0.024, 0.026, XROT)
    slip("sw_dowser", x + 0.001, 10.46, FL + 0.388, 0.052, "+x")
    screws([(x, 10.55 + a * 0.185, FL + 0.36 + b) for a in (-1, 1) for b in (0.02, 0.34)], XROT, nickel, 0.0048)
    tube([(x - 0.012, 10.72, FL + 0.37), (x - 0.012, 10.72, FL + 0.10), (x + 0.02, 10.74, FL + 0.05), (x + 0.12, 10.80, FL + 0.014), (x + 0.28, 10.96, FL + 0.012)], 0.008, rubber, "Pedal lead", res=3)
    box(x + 0.32, 11.02, FL, 0.10, 0.17, 0.018, crackle, 0.005, "Pedal base", 3)
    box(x + 0.32, 11.02, FL + 0.024, 0.085, 0.145, 0.010, nickel, 0.003, "Pedal", 3, rot=(0.10, 0, 0))


pedestal(P1)
# trunking to the mains, a flue to the roof
fl = at_head((0, -0.62, 0.42))
fz = fl.z
for a, b in ((fz, fz + 0.50), (fz + 0.49, TOP + 0.01)):
    lathe([(0.079, a), (0.079, b - 0.03), (0.083, b - 0.026), (0.083, b - 0.004), (0.079, b)], tin, "Flue", 28, loc=(fl.x, fl.y, 0))
lathe([(0.079, 0.0), (0.12, -0.004), (0.13, -0.016), (0.079, -0.018)], tin, "Flue collar", 28, loc=(fl.x, fl.y, TOP))
rod((fl.x - 0.10, fl.y, fz + 0.30), (fl.x + 0.105, fl.y, fz + 0.30), 0.004, nickel, "Damper rod", 6)
box(fl.x + 0.11, fl.y, fz + 0.285, 0.006, 0.02, 0.055, nickel, 0.002, "Damper handle")
use("projector", (0.05, 11.1, 8.85), (0.6, 1.3, 1.2), "Projector one", 1.7)
use("gate", (0.05, 11.42, 8.80), (0.16, 0.24, 0.5), "Film gate", 1.3)
sound("loop_projector", (P1, 11.3, 8.8), "loop_projector", 1.0)
# what the lens throws
b0, bd = at_head((0, 0.29, 0)), ax
meta["beam"] = dict(at=list(b0), aim=list(b0 + bd * ((37 - b0.y) / bd.y)), r0=0.030, r1=3.1, layer="beam")
light("spot", at_head((0, 0.30, 0)), (0.90, 0.96, 1.0), 260, "beam", 0.02, aim=at_head((0, 6, 0)), angle=17, blend=0.5)
light("point", at_head((0.09, -0.02, 0.03)), (0.86, 0.94, 1.0), 0.8, "beam", 0.02)        # spill at the gate
light("area", at_head((0.245, -0.71, -0.15)), (0.82, 0.92, 1.0), 3.2, "beam", 0.18, aim=at_head((1.0, -0.75, -0.75)), size_y=0.12)   # louvres
light("point", at_head((0, 0.40, 0.0)), (0.90, 0.96, 1.0), 1.4, "beam", 0.04)
light("area", (P1, BY1 + 0.02, 8.64), (0.9, 0.96, 1.0), 2.5, "beam", 0.3, aim=(P1, 10, 8.9), size_y=0.28)   # the port glass throws a little back

# ---------------------------------------------------------------- the other machine, asleep
v, f, _ = cloth("sheet")
v = eased(v, f, 2, 0.45)
v[:, 0] += P2
v[:, 2] += FL
soft = mesh(v, f, dust_sheet, "Dust sheet", 180).modifiers.new("Soft folds", "SUBSURF")      # coarse folds throw saw-toothed shadows on themselves
soft.levels = soft.render_levels = 1
pedestal(P2, False)
use("projector2", (P2, 11.0, 8.7), (0.9, 1.5, 1.9), "Under the sheet", 1.7)
fl2 = (P2, 10.62)
lathe([(0.079, TOP - 0.85), (0.079, TOP)], tin, "Flue", 24, loc=(*fl2, 0))
lathe([(0.0001, 0), (0.086, 0.0), (0.086, 0.03), (0.079, 0.032)], tin, "Flue cap", 24, loc=(*fl2, TOP - 0.87))


# the rectifier between them, humming
def rectifier():
    box(0, 0, 0.06, 0.52, 0.36, 0.98, grey, 0.012, "Rectifier", 4)
    box(0, 0, 0, 0.48, 0.32, 0.06, iron, 0.004, "Rectifier plinth")
    for i in range(12):
        box(0, -0.182, 0.14 + i * 0.024, 0.36, 0.006, 0.010, iron, 0.002, "Rectifier vent")
    box(0, -0.183, 0.55, 0.44, 0.006, 0.42, crackle, 0.004, "Rectifier panel", 3)
    lathe([(0.0001, 0.0), (0.066, 0.0), (0.068, 0.018), (0.060, 0.022), (0.056, 0.012)], ebony, "Meter case", 28, loc=(-0.10, -0.186, 0.84), rot=(PI / 2, 0, 0))
    slip("amps", -0.10, -0.1985, 0.80, 0.08, "-y")
    knob(0.10, -0.186, 0.84, 0.034, 0.03, (PI / 2, 0, 0))
    for x in (-0.13, 0.0, 0.13):
        lathe([(0.012, 0.0), (0.012, 0.006), (0.009, 0.010), (0.0001, 0.011)], jewel_g if x == 0 else ebony, "Pilot", 14, loc=(x, -0.186, 0.66), rot=(PI / 2, 0, 0))


group(rectifier, "Rectifier", (-1.18, 12.17, FL), (0, 0, 0))
for k in range(3):
    curve([(-1.05 + 0.03 * k, 12.33, FL + 0.9), (-1.0 + 0.04 * k, 12.34, FL + 0.3), (-0.8, 12.3 - 0.05 * k, FL + 0.013), (-0.4, 11.6 - 0.05 * k, FL + 0.013), (-0.22, 10.9 - 0.03 * k, FL + 0.013), (-0.2, 10.6, FL + 0.10)], 0.011, rubber, "Mains lead", 2, 8)
# where feet have stood: rubber matting on the working side
mat_ = mat("Rubber mat", "corrugated_iron", 0.35, (0.020, 0.019, 0.018), 0.75, normal=0.8, dirt=0.5, wear=0.4, stain=0.4, stain_scale=3)
box(0.78, 10.75, FL, 0.62, 1.7, 0.009, mat_, 0.003, "Rubber mat", rot=(0, 0, 0.012))

# ================================================================ THE BENCH, and the one kind light in the building
BT, BXa = FL + 0.86, 1.36                                 # bench top height, front edge
box((BXa + BX1) / 2, 9.50, BT - 0.042, BX1 - BXa, 3.60, 0.042, oak, 0.008, "Bench top", 3)
box(BXa + 0.05, 9.50, BT - 0.15, 0.03, 3.44, 0.108, oak, 0.004, "Bench apron")
for y in (7.78, 9.30, 11.20):
    for x in (BXa + 0.06, BX1 - 0.06):
        box(x, y, FL, 0.07, 0.07, BT - FL - 0.042, oak, 0.006, "Bench leg")
box((BXa + BX1) / 2 + 0.03, 9.50, FL + 0.20, 0.54, 3.40, 0.026, oak, 0.004, "Bench shelf")
stack(1.68, 8.12, FL + 0.226, 5, PI, 0)
stack(1.70, 8.58, FL + 0.226, 8, PI, 5)
stack(1.66, 9.78, FL + 0.226, 3, PI, 14)
lite("cardboard_box_01", (1.68, 10.42, FL + 0.226), 1.6, 0.85, wet=0, ratio=0.1)
lite("metal_tool_chest", (1.68, 11.0, FL + 0.226), -1.5, 0.62, wet=0, ratio=0.4)
# the sill counter that carries on under the window
SZ = FL + 0.72
box(1.27, 12.20, SZ - 0.034, 1.46, 0.40, 0.034, oak, 0.007, "Counter", 3)
for x in (0.62, 1.93):
    box(x, 12.24, FL, 0.05, 0.30, SZ - FL - 0.034, oak, 0.005, "Counter leg")
stack(0.78, 12.17, SZ, 3, -PI / 2, 1, 1, gold_can, 0.150, 0.004, True)
can(1.13, 12.13, SZ + 0.0085, 0.075, 0.022, gold_can, None, None, True)
v, f, _ = cloth("rag")
v = np.array([(-p[0], -p[1], p[2]) for p in v])          # over the counter's front edge
v[:, 2] = np.where(v[:, 1] > 0.004, np.maximum(v[:, 2], 0.0015), v[:, 2])
mesh(v, f, towel, "Rag", 180, loc=(1.05, 12.0, SZ + 0.004), rot=(0, 0, 0.06)).modifiers.new("Thick", "SOLIDIFY").thickness = 0.0025


def rewinder(y, R, pack, pm, geared):
    """A cast post with a spindle; the driven one has a crank and two gears."""
    x = 1.66
    box(x, y, BT, 0.10, 0.14, 0.014, crackle, 0.004, "Rewind foot", 3)
    mesh([(x - 0.022, y - 0.05, BT + 0.012), (x + 0.022, y - 0.05, BT + 0.012), (x + 0.022, y + 0.05, BT + 0.012), (x - 0.022, y + 0.05, BT + 0.012), (x - 0.014, y - 0.018, BT + 0.29), (x + 0.014, y - 0.018, BT + 0.29), (x + 0.014, y + 0.018, BT + 0.29), (x - 0.014, y + 0.018, BT + 0.29)],
         [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], crackle, "Rewind post")
    z = BT + 0.275
    lathe([(0.0001, -0.062), (0.007, -0.062), (0.007, 0.0), (0.020, 0.0), (0.020, 0.045), (0.0001, 0.045)], nickel, "Rewind spindle", 20, loc=(x, y, z), rot=XROT)
    ps = reel(R, pack, pm, name="Bench reel")
    e = gather(ps, "Bench reel")
    e.location, e.rotation_euler = (x - 0.040, y, z), (rng.uniform(0, 1), 0, 0)
    if geared:
        for (yy, zz, r, n) in ((y, z, 0.020, 14), (y + 0.0, z - 0.078, 0.060, 40)):
            vv, ff = [], []
            for xx in (0.022, 0.032):
                vv += [(x + xx, yy + (r + (0.003 if i % 2 else 0)) * math.cos(PI * i / n), zz + (r + (0.003 if i % 2 else 0)) * math.sin(PI * i / n)) for i in range(2 * n)]
            ff = [tuple(range(2 * n))[::-1], tuple(range(2 * n, 4 * n))] + [(i, (i + 1) % (2 * n), 2 * n + (i + 1) % (2 * n), 2 * n + i) for i in range(2 * n)]
            mesh(vv, ff, brass, "Rewind gear")
        rod((x + 0.03, y, z - 0.078), (x + 0.075, y, z - 0.078), 0.007, nickel, "Crank shaft", 10)
        bar((x + 0.072, y, z - 0.078), (x + 0.072, y - 0.085, z - 0.030), 0.006, 0.016, nickel, 0.002, "Crank")
        o = lathe([(0.0001, 0.0), (0.010, 0.0), (0.013, 0.02), (0.012, 0.05), (0.008, 0.058), (0.0001, 0.059)], oak, "Crank handle", 16, loc=(x + 0.075, y - 0.085, z - 0.030), rot=XROT)


rewinder(8.92, 0.190, 0.120, wound, False)
rewinder(10.18, 0.190, 0.066, wound, True)


# splicer: a little cast bed, pins, two hinged clamps and a blade
def splicer():
    box(0, 0, 0, 0.11, 0.24, 0.016, crackle, 0.004, "Splicer base", 3)
    box(0, 0, 0.016, 0.050, 0.21, 0.010, nickel, 0.002, "Splicer bed")
    pins = [ball((x, y, 0.0275), 0.0011, 3, 5) for x in (-0.0141, 0.0141) for y in np.arange(-0.095, 0.1, 0.00475 * 4)]
    soup(pins, nickel, "Splicer pins")
    for s, a in ((-1, 0.0), (1, 1.05)):
        def plate():
            box(-0.032, 0, 0, 0.064, 0.085, 0.006, nickel, 0.002, "Splicer clamp")
            box(-0.068, 0, 0.0, 0.016, 0.02, 0.010, ebony, 0.003, "Clamp tab")
        g = group(plate, "Clamp", (0.034, s * 0.058, 0.031), (0, a, 0))
        rod((0.034, s * 0.058 - 0.046, 0.030), (0.034, s * 0.058 + 0.046, 0.030), 0.004, steel, "Clamp hinge", 8)
    bar((0.046, 0.004, 0.034), (-0.075, 0.004, 0.115), 0.014, 0.010, crackle, 0.002, "Splicer arm")
    bar((0.0, 0.004, 0.055), (0.0 - 0.045, 0.004, 0.085), 0.002, 0.022, nickel, 0, "Splicer blade")
    lathe([(0.0001, 0.02), (0.010, 0.017), (0.012, 0.008), (0.008, 0.0)], red_paint, "Arm knob", 14, loc=(-0.078, 0.004, 0.112))


sx_, sy_ = 1.615, 9.55
group(splicer, "Splicer", (sx_, sy_, BT))
z_ = BT + 0.275
A_ = [(1.62, 8.92 + 0.1185, z_ + 0.019 - 0.045), (1.62, 9.28, BT + 0.085), (1.616, 9.42, BT + 0.0285), (1.615, 9.545, BT + 0.0282)]
film(A_, name="Film on the bench")
B_ = [(1.615, 9.56, BT + 0.0285), (1.616, 9.68, BT + 0.029), (1.62, 9.80, BT + 0.075), (1.62, 9.98, BT + 0.19), (1.62, 10.18 - 0.0655, z_ - 0.010)]
film(B_, name="Film on the bench")
use("splicer", (sx_, sy_, BT + 0.06), (0.2, 0.3, 0.16), "Splicer")


# a loupe left standing on the frame she was looking at
def loupe():
    lathe([(0.0170, 0.0), (0.0200, 0.0), (0.0205, 0.002), (0.0175, 0.016), (0.0170, 0.030), (0.0200, 0.034), (0.0205, 0.046), (0.0185, 0.049), (0.0160, 0.047)], brass, "Loupe", 32)
    lathe([(0.0001, 0.0485), (0.010, 0.0475), (0.0165, 0.0455)], case_glass, "Loupe glass", 24, 180)
    lathe([(0.0165, 0.004), (0.0001, 0.0035)], case_glass, "Loupe glass", 24)
    lathe([(0.0208, 0.038), (0.0214, 0.040), (0.0208, 0.042)], ebony, "Loupe ring", 32)


e = group(loupe, "Loupe", (1.47, 9.36, BT + 0.0022))
node("booth.loupe", [e], (1.47, 9.36, BT))
use("loupe", (1.47, 9.36, BT + 0.03), 0.09, "Loupe", 1.4, node="booth.loupe", lift=True)
film([(1.46, 9.12, BT + 0.0012), (1.465, 9.24, BT + 0.0016), (1.47, 9.36, BT + 0.0014), (1.478, 9.47, BT + 0.004), (1.49, 9.53, BT + 0.016)], (1, -0.03, 0), name="Film under the loupe")
curl("log", 1.50, 10.62, BT, 0.24, -1.72)
curl("note", 1.90, 9.62, BT, 0.075, -1.3, up=0.05)
# scissors, a grease pencil, a roll of splicing tape, a tin of cotton gloves
tube([(1.44, 9.86, BT + 0.004), (1.50, 9.95, BT + 0.004)], 0.004, red_paint, "Grease pencil", res=3)
lathe([(0.019, 0.0), (0.030, 0.0), (0.030, 0.036), (0.019, 0.036), (0.019, 0.0)], amber_glass, "Splicing tape", 28, 30, loc=(1.50, 9.74, BT))
lathe([(0.0135, 0.001), (0.019, 0.001), (0.019, 0.035), (0.0135, 0.035), (0.0135, 0.001)], paper, "Tape core", 24, 30, loc=(1.50, 9.74, BT))
for s in (-1, 1):
    bar((1.455 + s * 0.004, 10.10, BT + 0.004), (1.47 - s * 0.006, 10.22, BT + 0.005), 0.009, 0.0025, nickel, 0, "Scissor blade")
    tube([(1.452 + s * 0.016 + 0.013 * math.cos(a), 10.075 + 0.020 * math.sin(a), BT + 0.005) for a in np.linspace(0, 2 * PI, 16, endpoint=False)], 0.0032, ebony, "Scissor bow", True, res=2)


# the wireless: walnut, cloth front, a dial that still glows when somebody hits it
def wireless():
    box(0, 0, 0.008, 0.17, 0.34, 0.21, walnut, 0.022, "Wireless case", 5)
    for y in (-0.12, 0.12):
        box(0, y, 0, 0.12, 0.03, 0.01, ebony, 0.003, "Wireless foot")
    box(-0.086, 0.065, 0.075, 0.004, 0.17, 0.115, hemp, 0.003, "Wireless cloth")
    for z in (0.10, 0.125, 0.15, 0.172):
        box(-0.089, 0.065, z - 0.004, 0.004, 0.172, 0.005, brass, 0.0015, "Wireless bar")
    slip("dial", -0.0862, 0.0, 0.022, 0.21, "-x")
    sheet_glass(-0.0885, 0.0, 0.019, 0.215, 0.047, case_glass, "-x", "Dial glass")
    for z in (0.10, 0.155):
        knob(-0.086, -0.10, z, 0.020, 0.018, (0, -PI / 2, 0), ebony)
    rod((0.06, 0.13, 0.215), (0.075, 0.30, 0.50), 0.0018, nickel, "Aerial", 6)


group(wireless, "Wireless", (1.82, 8.42, BT), (0, 0, -0.12))
use("radio", (1.80, 8.42, BT + 0.12), (0.24, 0.40, 0.26), "Radio")


# her cassette recorder: silver plastic from the last years anybody made them, and the home tape still in it
silver = mat("Silver plastic", None, 1, (0.21, 0.215, 0.22), 0.34, coat=0.15, dirt=0.55, wear=0.7, stain=0.25, stain_scale=14)
tape_label = mat("Cassette label", image=ART / "upstairs_cassette.png", rough=0.7, dirt=0)
light("point", (1.10, 8.15, FL + 1.75), 2600, 7, "lit", 0.3)


def cassette_recorder():
    """Lying on its back, keys toward -y. 236 wide, 142 deep, 46 high."""
    W, D, H = 0.236, 0.142, 0.046
    box(0, 0, 0.003, W, D, 0.027, plastic, 0.011, "Recorder base", 5)
    box(0, 0.002, 0.024, W - 0.002, D - 0.006, H - 0.024, silver, 0.010, "Recorder shell", 5)
    box(0, 0, 0.0268, W + 0.0012, D + 0.0012, 0.0016, rubber, 0.0006, "Recorder seam")
    # speaker: a dished ring and a field of punched holes
    sx, sy = 0.066, 0.012
    lathe([(0.0405, 0.0), (0.043, 0.0016), (0.0405, 0.0026), (0.0385, 0.0012), (0.0375, -0.0004), (0.0001, 0.0004)], plastic, "Speaker ring", 40, loc=(sx, sy, H))
    holes = []
    for i in range(1, 7):
        for k in range(6 * i):
            a = 2 * PI * k / (6 * i)
            c = (sx + 0.0056 * i * math.cos(a), sy + 0.0056 * i * math.sin(a), H + 0.0008)
            holes.append(([(c[0] + 0.0017 * math.cos(b), c[1] + 0.0017 * math.sin(b), c[2]) for b in np.linspace(0, 2 * PI, 6, endpoint=False)], [tuple(range(6))]))
    soup(holes, rubber, "Speaker holes")
    # the tape: seen through a smoked window in the lid
    tx, ty, z = -0.042, 0.018, H
    box(tx, ty, z - 0.001, 0.122, 0.080, 0.0045, silver, 0.0035, "Tape lid", 3)
    box(tx, ty, z + 0.0032, 0.106, 0.067, 0.0008, plastic, 0.0004, "Tape well")
    box(tx, ty, z + 0.0036, 0.1002, 0.0636, 0.0010, plastic, 0.0004, "Cassette")
    panel(tx, ty + 0.0055, z + 0.0048, 0.0895, 0.0438, tape_label, "up", "Cassette label")
    box(tx, ty + 0.0005, z + 0.0048, 0.062, 0.0145, 0.0004, rubber, 0, "Cassette slot")
    for q, pack in ((-1, 0.0068), (1, 0.0050)):
        lathe([(0.0001, 0.0006), (pack, 0.0006)], wound, "Tape pack", 20, loc=(tx + q * 0.0212, ty + 0.0008, z + 0.0049))
        lathe([(0.0028, 0.0008), (0.0046, 0.0010), (0.0050, 0.0005)], enamel, "Tape hub", 16, loc=(tx + q * 0.0212, ty + 0.0008, z + 0.0050))
        for a in range(6):
            b = a * PI / 3 + q
            box(tx + q * 0.0212 + 0.0024 * math.cos(b), ty + 0.0008 + 0.0024 * math.sin(b), z + 0.0052, 0.0011, 0.0007, 0.0006, enamel, 0, "Hub tooth", rot=(0, 0, b))
    sheet_glass(tx, ty, z + 0.0066, 0.106, 0.067, clear, "up", "Tape window")
    for q in (-1, 1):                                    # the window's frame, with a scoop for a thumbnail
        box(tx + q * 0.0550, ty, z + 0.003, 0.005, 0.074, 0.0042, silver, 0.0014, "Window frame")
        box(tx, ty + q * 0.0355, z + 0.003, 0.114, 0.005, 0.0042, silver, 0.0014, "Window frame")
    box(tx, ty - 0.0415, z + 0.0005, 0.026, 0.0035, 0.0028, plastic, 0.001, "Lid lip")
    # keys: record is the red one; play is down
    for k in range(6):
        down = k == 1
        box(-0.0905 + k * 0.0235, -0.0600, 0.0325 - 0.005 * down, 0.0216, 0.0235, 0.0165, red_paint if k == 0 else plastic, 0.0030, "Piano key", 3, rot=(0.13 if down else 0.03, 0, 0))
    # counter, lamp, microphone, wheel
    box(0.066, -0.0490, H - 0.0008, 0.030, 0.0115, 0.0016, plastic, 0.0005, "Counter")
    for k in range(3):
        box(0.0585 + k * 0.0075, -0.0490, H + 0.0004, 0.0062, 0.0085, 0.0008, enamel, 0.0002, "Counter wheel")
    lathe([(0.0001, 0.0018), (0.0018, 0.0012), (0.0022, 0)], battery_red, "Recorder light", 10, loc=(0.092, -0.049, H))
    for k in range(5):
        box(0.0850 + k * 0.0032, -0.0605, H - 0.0009, 0.0016, 0.010, 0.0012, rubber, 0, "Microphone slot")
    lathe([(0.0001, 0.0045), (0.0110, 0.0045), (0.0120, 0.0035), (0.0120, 0.0)], plastic, "Volume wheel", 26, loc=(W / 2 - 0.0002, 0.012, 0.0270), rot=XROT)
    tube([(-0.105, D / 2 - 0.006, 0.026), (-0.105, D / 2 + 0.020, 0.024), (-0.097, D / 2 + 0.030, 0.023), (0.097, D / 2 + 0.030, 0.023), (0.105, D / 2 + 0.020, 0.024), (0.105, D / 2 - 0.006, 0.026)], 0.0060, plastic, "Recorder handle", res=4)
    for x, y in ((-0.095, -0.055), (0.095, -0.055), (-0.095, 0.055), (0.095, 0.055)):
        lathe([(0.0001, 0.0), (0.006, 0.0), (0.0068, 0.004)], rubber, "Recorder foot", 12, loc=(x, y, 0))


RCX, RCY = 1.505, 8.365
e = group(cassette_recorder, "Cassette recorder", (RCX, RCY, BT), (0, 0, -PI / 2 + 0.16))
node("booth.recorder", [e], (RCX, RCY, BT))
use("recorder", (RCX, RCY, BT + 0.035), (0.24, 0.30, 0.12), "Cassette recorder", 1.6, "five")


# kettle and mug at the door end, where nobody spills on the film
def kettle():
    lathe([(0.0001, 0.0), (0.078, 0.0), (0.090, 0.006), (0.098, 0.03), (0.094, 0.075), (0.070, 0.115), (0.048, 0.126), (0.046, 0.130), (0.050, 0.133), (0.036, 0.142), (0.012, 0.147), (0.009, 0.156), (0.016, 0.164), (0.014, 0.174), (0.0001, 0.177)], enamel, "Kettle", 40)
    v = []
    for t in np.linspace(0, 1, 8):
        c = Vector((0.080 + 0.085 * t, 0, 0.045 + 0.075 * t ** 1.5))
        r = 0.023 - 0.012 * t
        v += [(c.x - r * 0.5 * math.sin(a) * 0.6, r * math.cos(a), c.z + r * math.sin(a)) for a in np.linspace(0, 2 * PI, 14, endpoint=False)]
    mesh(v, [(j * 14 + i, j * 14 + (i + 1) % 14, j * 14 + 14 + (i + 1) % 14, j * 14 + 14 + i) for j in range(7) for i in range(14)], enamel, "Kettle spout", 180)
    tube([(-0.062, 0, 0.115), (-0.070, 0, 0.17), (-0.03, 0, 0.215), (0.03, 0, 0.215), (0.068, 0, 0.17), (0.058, 0, 0.118)], 0.0045, ebony, "Kettle handle", res=3)
    lathe([(0.0125, -0.032), (0.0135, 0.0), (0.0125, 0.032)], oak, "Kettle grip", 14, loc=(0, 0, 0.216), rot=XROT)


group(kettle, "Kettle", (1.76, 7.98, BT + 0.018), (0, 0, 2.5))
lathe([(0.0001, 0.0), (0.10, 0.0), (0.104, 0.006), (0.095, 0.018), (0.0001, 0.018)], crackle, "Hot plate", 32, loc=(1.76, 7.98, BT))
mug_m = mat("Mug glaze", None, 1, (0.055, 0.12, 0.16), 0.18, coat=0.7, dirt=0.4, stain=0.25, stain_scale=18)


def mug():
    lathe([(0.0001, 0.003), (0.030, 0.0), (0.035, 0.004), (0.040, 0.03), (0.041, 0.085), (0.0395, 0.088), (0.037, 0.085), (0.036, 0.03), (0.031, 0.009), (0.0001, 0.008)], mug_m, "Mug", 36)
    lathe([(0.0001, 0.046), (0.0366, 0.046)], wound, "Cold tea", 24)
    tube([(0.038, 0, 0.074), (0.060, 0, 0.070), (0.066, 0, 0.046), (0.056, 0, 0.024), (0.037, 0, 0.022)], 0.0052, mug_m, "Mug handle", res=3)


group(mug, "Mug", (1.46, 8.72, BT), (0, 0, 2.2))
use("mug", (1.46, 8.72, BT + 0.05), 0.12, "Mug, half full")

# gooseneck lamp, bolted to the corner of the bench
LX, LY = 1.80, 11.12
lathe([(0.0001, 0.0), (0.070, 0.0), (0.074, 0.006), (0.066, 0.018), (0.024, 0.026), (0.016, 0.036), (0.012, 0.06)], brass, "Lamp foot", 36, loc=(LX, LY, BT))
neck = [(LX, LY, BT + 0.05), (LX + 0.012, LY + 0.01, BT + 0.35), (LX + 0.008, LY + 0.02, BT + 0.70), (LX - 0.07, LY + 0.01, BT + 0.90), (LX - 0.19, LY - 0.02, BT + 0.93), (LX - 0.275, LY - 0.035, BT + 0.875)]
curve(neck, 0.0075, brass, "Gooseneck", 3, 12)
from mathutils import geometry as _g  # noqa: E402
rings_ = []
for i in range(len(neck) - 1):                            # the ribs of the flexible neck
    for t in np.linspace(0, 1, 16, endpoint=False):
        p = Vector(neck[i]).lerp(Vector(neck[i + 1]), t)
SHADE = Vector((LX - 0.30, LY - 0.04, BT + 0.845))
swing_ = (0.10, 0.42, 0.0)


def shade():
    out = [(0.018, 0.060), (0.024, 0.058), (0.026, 0.030), (0.030, 0.026), (0.034, 0.004), (0.060, -0.010), (0.092, -0.040), (0.108, -0.080), (0.1125, -0.100)]
    lathe(out + [(0.1125, -0.103), (0.1105, -0.102)], brass, "Lamp shade", 44, 50)
    lathe([(0.1105, -0.101), (0.105, -0.080), (0.090, -0.043), (0.058, -0.014), (0.030, 0.0), (0.0001, 0.001)], shade_in, "Shade inside", 40, 180)
    lathe([(0.014, 0.0), (0.016, -0.022), (0.027, -0.042), (0.030, -0.060), (0.024, -0.078), (0.010, -0.088), (0.0001, -0.090)], bulb, "Bulb", 24, 180)
    lathe([(0.0001, 0.0), (0.005, 0.0), (0.005, 0.018), (0.0001, 0.019)], ebony, "Lamp switch", 10, loc=(0.030, 0, 0.040), rot=XROT)


group(shade, "Lamp head", SHADE, swing_)
lp = SHADE + Matrix.Rotation(0.10, 3, "X") @ Matrix.Rotation(0.42, 3, "Y") @ Vector((0, 0, -0.112))
light("spot", lp, 2650, 260, "lit", 0.05, aim=lp + Vector((-0.42, -0.10, -1.0)), angle=138, blend=0.55)
light("point", lp + Vector((-0.10, -0.05, -0.45)), 2550, 46, "lit", 0.30)               # what the bench and the papers throw back up
for x, y, k in ((-3.05, 9.2, 2.6), (-6.55, 9.35, 2.3), (-0.55, 7.9, 1.5)):   # two tired bulkheads on the joists
    zc = TOP - 0.215 if x == -6.55 else TOP - 0.002
    hang = caged(x, y, zc, (0, 0, -1), k)
use("lamp", (SHADE.x, SHADE.y, SHADE.z), 0.28, "Lamp", 1.7)

# trims: every inch she cut out and could not throw away, hung by the first frame
TX, TZ = BX1 - 0.075, FL + 2.02
box(BX1 - 0.013, 9.70, TZ - 0.035, 0.026, 1.75, 0.085, oak, 0.005, "Peg board")
for k in range(15):
    y = 8.90 + k * 0.115
    bar((BX1 - 0.02, y, TZ), (BX1 - 0.105, y, TZ + 0.014), 0.006, 0.006, nickel, 0, "Peg")
    for j in range(rng.choice([1, 1, 2, 2, 3]) if k not in (3, 11) else 0):
        L = rng.uniform(0.30, 0.94)
        x0 = BX1 - 0.045 - j * 0.018 - rng.uniform(0, 0.006)
        sw, tw = rng.uniform(-0.03, 0.03), rng.uniform(-0.5, 0.5)
        pts, acr = [], []
        for i in range(17):
            t = i / 16
            hook = max(0, t - 0.82) / 0.18
            pts.append((x0 - 0.014 * math.sin(t * 5 + k) - 0.030 * hook ** 2 * (1 if j % 2 else -0.6), y + sw * t * t + 0.004 * math.sin(t * 7 + j), TZ + 0.012 - L * (t - 0.055 * hook ** 2)))
            q = tw * t + 0.15 * math.sin(k * 2 + j)
            acr.append((math.sin(q), math.cos(q), 0))
        film(pts, acr, dark=rng.random() < 0.85, name="Trim")
use("trims", (TX - 0.05, 9.70, TZ - 0.42), (0.24, 1.8, 0.95), "Trims on pegs", 1.8, "film")

# corkboard: nothing on it has a face
cork = mat("Cork", "own_cork", 0.24, (0.23, 0.125, 0.056), (0.6, 1.0), normal=1.0, dirt=0.45, stain=0.25, stain_scale=6)
CZ, CY = FL + 1.30, 8.16
box(BX1 - 0.012, CY, CZ, 0.018, 0.96, 0.68, cork, 0.002, "Corkboard")
surround("x", CY - 0.48, CY + 0.48, CZ, CZ + 0.68, BX1 - 0.016, 0.028, 0.030, oak, "Cork frame", 0.004)
xx = BX1 - 0.0225
pins = [("run", 0.155, 0.23, 0.30, -0.03), ("calendar", 0.155, 0.045, 0.36, 0.02), ("ferry", 0.125, 0.40, 0.33, 0.04), ("drawing", 0.165, -0.13, 0.31, -0.05), ("postcard", 0.150, -0.30, 0.46, 0.03), ("rules", 0.150, -0.31, 0.27, -0.02),
        ("list", 0.085, 0.38, 0.10, 0.05), ("ticket", 0.085, 0.22, 0.20, 0.20), ("ticket", 0.085, 0.205, 0.165, -0.12), ("note", 0.080, -0.155, 0.19, 0.06)]
for i, (k, w, dy, dz, a) in enumerate(pins):
    h = w * aspect("papers", k)
    o = slip(k, xx - 0.0008 * (i % 3), CY + dy, CZ + dz, w, "-x", "papers", name="Pinned " + k)
    o.rotation_euler = (Matrix.Rotation(a, 3, "X") @ Matrix.Rotation(-PI / 2, 3, "Z")).to_euler()
    m_ = (Matrix.Rotation(a, 3, "X") @ Vector((0, 0, h - 0.012)))
    lathe([(0.0001, 0.0085), (0.0042, 0.008), (0.0045, 0.0065), (0.0022, 0.004), (0.0032, 0.0)], [red_paint, brass, nickel, ebony][i % 4], "Pin", 10, loc=(xx - 0.002, CY + dy + m_.y, CZ + dz + m_.z), rot=(0, -PI / 2, 0))
use("corkboard", (BX1 - 0.03, CY, CZ + 0.34), (0.1, 0.98, 0.7), "Corkboard", 1.9)


# ---------------------------------------------------------------- the line to the house: a handset, a black button, a red one
def intercom():
    v = [(-0.095, -0.075, 0), (0.095, -0.075, 0), (0.095, 0.075, 0), (-0.095, 0.075, 0), (-0.082, -0.062, 0.030), (0.082, -0.062, 0.030), (0.070, 0.050, 0.075), (-0.070, 0.050, 0.075)]
    o = mesh(v, [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], plastic, "Telephone")
    b = o.modifiers.new("Bevel", "BEVEL"); b.width, b.segments = 0.010, 4
    o.data.shade_smooth(); o.modifiers.new("N", "WEIGHTED_NORMAL")
    n = Vector((0, -0.045, 0.112)).normalized()
    lathe([(0.036, 0.0), (0.038, 0.004), (0.034, 0.010), (0.016, 0.012), (0.014, 0.009), (0.0001, 0.009)], nickel, "Dial", 36, loc=(0, -0.006, 0.054), rot=(0.38, 0, 0))
    soup([ball((0.0265 * math.cos(a), -0.006 + 0.0265 * math.sin(a) * 0.93, 0.0655 + 0.0265 * math.sin(a) * 0.37), 0.0046, 3, 8, 0.25) for a in np.linspace(0.6, 5.6, 10)], ebony, "Dial holes")
    for q in (-1, 1):
        box(q * 0.052, 0.030, 0.070, 0.022, 0.030, 0.022, plastic, 0.005, "Cradle", 3)
    hz = 0.104
    tube([(-0.080, 0.028, hz - 0.004), (-0.055, 0.028, hz + 0.012), (0, 0.028, hz + 0.018), (0.055, 0.028, hz + 0.012), (0.080, 0.028, hz - 0.004)], 0.0105, plastic, "Handset", res=4)
    for q in (-1, 1):
        lathe([(0.0001, 0.0), (0.024, 0.0), (0.026, 0.004), (0.024, 0.018), (0.012, 0.026), (0.0001, 0.027)], plastic, "Handset cup", 24, loc=(q * 0.082, 0.028, hz - 0.022))
    cord = [(-0.105 - 0.05 * t + 0.0055 * math.cos(t * 150), 0.028 - 0.10 * t + 0.02 * math.sin(t * 9), 0.075 * (1 - t) ** 2 + 0.008 + 0.0055 * math.sin(t * 150)) for t in np.linspace(0, 1, 190)]
    tube(cord, 0.0016, rubber, "Handset cord", res=1)


group(intercom, "Telephone", (1.72, 12.20, SZ), (0, 0, -0.25))
slip("ext", 1.69, 12.075, SZ + 0.0010, 0.11, "up", yaw=-0.25)
bx, by = 1.38, 12.13
box(bx, by, SZ, 0.17, 0.105, 0.048, steel, 0.006, "Button box", 3)
btn_k, btn_r = mat("Black button", None, 1, (0.015, 0.015, 0.016), 0.3, coat=0.5, stain=0), mat("Red button", None, 1, (0.26, 0.010, 0.008), 0.3, coat=0.5, stain=0)
for q, m_ in ((-0.040, btn_k), (0.040, btn_r)):
    lathe([(0.0195, 0.0), (0.0205, 0.006), (0.0175, 0.008), (0.0165, 0.004), (0.0162, 0.016), (0.0145, 0.019), (0.0001, 0.0195)], m_, "Button", 28, loc=(bx + q, by + 0.008, SZ + 0.048))
slip("cues", bx - 0.005, by - 0.0535, SZ + 0.020, 0.085, "-y", tilt=0)
slip("cues2", bx + 0.01, by - 0.0535, SZ + 0.003, 0.115, "-y")
curve([(bx + 0.06, by + 0.05, SZ + 0.02), (bx + 0.09, by + 0.13, SZ + 0.006), (bx + 0.05, 12.36, SZ + 0.02), (bx + 0.03, 12.375, SZ - 0.1), (bx + 0.03, 12.37, FL + 0.1)], 0.0045, rubber, "Button lead", 2)
use("booth.buttons", (bx, by, SZ + 0.05), (0.22, 0.16, 0.14), "Two buttons", 1.6, "cues")
use("booth.intercom", (1.72, 12.20, SZ + 0.07), (0.24, 0.2, 0.18), "House telephone", 1.6)


# ---------------------------------------------------------------- the chair, and the shirt on it
def chair():
    """Same numbers as chair_hits() in art_upstairs_cloth.py, so the shirt hangs on real wood."""
    arc_ = [(0.215 * math.sin(a), -0.115 - 0.105 * math.cos(a)) for a in np.linspace(-1.05, 1.05, 28)]
    prof = [(-0.011, 0.775), (0.011, 0.775), (0.0135, 0.80), (0.013, 0.83), (0.0125, 0.86), (0.007, 0.877), (0.0, 0.880), (-0.007, 0.877), (-0.0125, 0.86), (-0.013, 0.83), (-0.0135, 0.80), (-0.011, 0.775)]
    sweep(arc_, prof, oak, "Chair crest", 50, cap=True)
    for a in (-0.92, -0.46, 0, 0.46, 0.92):
        x, y = 0.215 * math.sin(a), -0.115 - 0.105 * math.cos(a)
        lathe([(0.008, 0.0), (0.0125, 0.06), (0.0135, 0.13), (0.010, 0.20), (0.0085, 0.33), (0.008, 0.36)], oak, "Spindle", 12, loc=(x * 0.86, y * 0.86, 0.445), rot=(0.055 * math.cos(a) * 1.2, 0.08 * math.sin(a), 0))
    n, v = 44, []
    rows = [(0.0001, 0.436), (0.09, 0.437), (0.15, 0.444), (0.192, 0.452), (0.208, 0.451), (0.216, 0.440), (0.210, 0.428), (0.18, 0.421), (0.0001, 0.420)]
    for r, z in rows:                                    # a dished seat, with the ridge down the middle
        for i in range(n):
            a = 2 * PI * i / n
            x, y = r * math.cos(a), r * math.sin(a) * 0.98
            ridge = 0.0065 * math.exp(-(x / 0.018) ** 2) * max(0, math.sin(a)) * (0.02 < r < 0.2) if z > 0.43 else 0
            v.append((x, y, z + ridge))
    mesh(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n)], oak, "Chair seat", 50)
    feet = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        a, b = Vector((sx * 0.120, sy * 0.115, 0.425)), Vector((sx * 0.195, sy * 0.185, 0.0))
        o = lathe([(0.0001, 0.0), (0.012, 0.0), (0.014, 0.05), (0.019, 0.17), (0.0165, 0.20), (0.0195, 0.215), (0.017, 0.23), (0.014, 0.36), (0.0125, (a - b).length)], oak, "Chair leg", 14, loc=b)
        o.rotation_euler = (a - b).to_track_quat("Z", "Y").to_euler()
        feet.append((a, b))
    for i, j, t in ((0, 3, 0.52), (1, 2, 0.52), (0, 1, 0.42), (3, 2, 0.42)):
        p, q = feet[i][1].lerp(feet[i][0], t), feet[j][1].lerp(feet[j][0], t)
        m_ = (p + q) / 2
        o = lathe([(0.007, 0), (0.0115, (q - p).length / 2), (0.007, (q - p).length)], oak, "Stretcher", 12, loc=p)
        o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()


def shirt():
    v, f, d = cloth("shirt")
    parts = d["parts"]
    base, W, Hh = [int(q) for q in parts[0]]
    P = eased(v, f, 1, 0.35)
    B = P[:W * Hh].reshape(Hh, W, 3)
    from mathutils import noise
    for j in range(Hh):                                  # creases: they run down from the shoulders and pull toward the chair's rail
        for i in range(W):
            c = B[j, i]
            out_ = np.array([c[0], (c[1] + 0.205), 0.0])
            L = np.linalg.norm(out_) or 1
            t = j / Hh
            a = i * 0.36
            side = (c[0] / 0.215)                         # they lean in from the two ends of the chair's rail
            n1 = 1 - 2.6 * abs(noise.noise(Vector((a * 0.27 + side * t * 1.1, t * 1.5, 0.3))))
            n2 = 1 - 2.6 * abs(noise.noise(Vector((a * 0.62 - side * t * 1.5, t * 2.6, 4.0))))
            n3 = noise.noise(Vector((a * 0.35, t * 7.0, 7.0)))            # and a few across, where it was slept on
            c += out_ / L * (n1 * 0.0105 + n2 * 0.0060 + n3 * 0.0060) * min(1, t * 4)
    P[:W * Hh] = B.reshape(-1, 3)
    o = mesh(P, f, shirt_cloth, "Maya's shirt", 180)
    s = o.modifiers.new("Thick", "SOLIDIFY"); s.thickness, s.offset = 0.0022, 0
    at = lambda i, j: Vector(P[j * W + i])

    def out(i, j):
        a, b = at(min(W - 1, i + 1), j) - at(max(0, i - 1), j), at(i, min(Hh - 1, j + 1)) - at(i, max(0, j - 1))
        n = a.cross(b).normalized()
        c = at(i, j)
        away = Vector((c.x, c.y + 0.205, 0.12 if j < 6 else 0))
        return n if n.dot(away) > 0 else -n

    def patch(i0, i1, j0, j1, lift, name, thick=0.0018):
        vv = [at(i, j) + out(i, j) * lift for j in range(j0, j1 + 1) for i in range(i0, i1 + 1)]
        w = i1 - i0 + 1
        q = mesh(vv, [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(j1 - j0) for i in range(w - 1)], shirt_cloth, name, 180)
        s = q.modifiers.new("Thick", "SOLIDIFY"); s.thickness, s.offset = thick, 0
        return q

    def shirt_button(i, j, lift):
        n = out(i, j)
        o = lathe([(0.0055, 0.0), (0.0055, 0.0015), (0.0045, 0.0022), (0.0001, 0.0016)], button, "Shirt button", 12, loc=at(i, j) + n * lift)
        o.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    patch(0, 2, 2, Hh - 1, 0.0022, "Placket")
    patch(W - 3, W - 1, 2, Hh - 1, 0.0022, "Placket")
    patch(17, W - 18, 2, 8, 0.0014, "Shirt yoke", 0.0014)         # the double piece across the shoulders, and its seam
    patch(0, W - 1, Hh - 2, Hh - 1, 0.0018, "Shirt hem")
    for i0, i1 in ((5, 12), (W - 13, W - 6)):            # breast pockets with flaps, one button each
        patch(i0, i1, 14, 21, 0.0032, "Shirt pocket")
        patch(i0, i1, 13, 16, 0.0056, "Pocket flap")
        shirt_button((i0 + i1) // 2, 15, 0.0070)
    for j in range(6, Hh - 3, 5):
        shirt_button(1, j, 0.0036)
    # collar: a stand, then the fall folded over it and lying on the shoulders, open at the throat
    near = B[:9].reshape(-1, 3)
    cc, rows, cols = Vector((0, -0.205, 0)), [], 45
    for t in np.linspace(0, 1, cols):
        a = math.radians(90 + 14 + 332 * t)
        c, s_ = math.cos(a), math.sin(a)
        fr = max(0, s_) ** 2                              # the points drop and spread at the front
        row = [(0.071 * c, 0.061 * s_, 0.934 - 0.010 * fr), (0.062 * c, 0.052 * s_, 0.966 - 0.014 * fr), (0.0635 * c, 0.0535 * s_, 0.9715 - 0.015 * fr), (0.069 * c, 0.060 * s_, 0.971 - 0.017 * fr), (0.083 * c * (1 + 0.10 * fr), 0.076 * s_, 0.958 - 0.022 * fr), (0.104 * c * (1 + 0.40 * fr), 0.097 * s_ * (1 + 0.12 * fr), 0)]
        row = [cc + Vector(p) for p in row]
        for k, up in ((4, 0.007), (5, 0.0045)):
            q = row[k]
            dd = (near[:, 0] - q.x) ** 2 + (near[:, 1] - q.y) ** 2
            w_ = np.exp(-dd / 0.018 ** 2) + 1e-9
            zs = (near[:, 2] * w_).sum() / w_.sum() + up
            q.z = max(q.z, zs) if k == 4 else zs
        rows.append(row)
    for k in (4, 5):
        zz = np.array([r_[k].z for r_ in rows])
        for _ in range(6):
            zz[1:-1] = (zz[:-2] + 2 * zz[1:-1] + zz[2:]) / 4
        for r_, z in zip(rows, zz):
            r_[k].z = z + (0.004 if k == 5 else 0.002)
    vv = [p for r in rows for p in r]
    q = mesh(vv, [(i * 6 + j, i * 6 + j + 1, i * 6 + 7 + j, i * 6 + 6 + j) for i in range(cols - 1) for j in range(5)], shirt_cloth, "Shirt collar", 180)
    s = q.modifiers.new("Thick", "SOLIDIFY"); s.thickness, s.offset = 0.0028, 0
    body = B.reshape(-1, 3)
    for base, W2, K in parts[1:]:
        base, W2, K = int(base), int(W2), int(K)
        n = W2 - 1
        top = P[base: base + n]
        # the armhole: from the sleeve's head to the nearest cloth of the body, a little full, then tucked under
        rows = [P[base + W2: base + W2 + n], top]
        tgt = np.array([body[np.argmin(((body - p) ** 2).sum(1))] for p in top])
        for _ in range(4):
            tgt = (np.roll(tgt, 1, 0) + tgt * 2 + np.roll(tgt, -1, 0)) / 4
        for t in (0.35, 0.7, 1.0):
            m_ = top * (1 - t) + tgt * t
            m_[:, 2] += 0.010 * math.sin(t * PI)
            rows.append(m_)
        mesh([p for r in rows for p in r], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(4) for i in range(n)], shirt_cloth, "Shoulder seam", 180)
        rows = []                                        # cuffs turned back twice
        for j in (K - 1, K - 2, K - 4, K - 5):
            ring_ = P[base + j * W2: base + j * W2 + n]
            c = ring_.mean(0)
            rows.append([(c + (p - c) * 1.13 + (0, 0, 0.002)) for p in ring_])
        q = mesh([p for r in rows for p in r], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)], shirt_cloth, "Cuff", 180)
        s = q.modifiers.new("Thick", "SOLIDIFY"); s.thickness, s.offset = 0.005, 0


CHX, CHY, CHR = 0.93, 11.42, -0.42
group(lambda: (chair(), shirt()), "Maya's chair", (CHX, CHY, FL), (0, 0, CHR))
use("shirt", (CHX - 0.08, CHY - 0.19, FL + 0.7), (0.5, 0.4, 0.6), "Green shirt", 1.6)
# a film trunk under the counter, as in the photograph on her phone
lite("vintage_suitcase", (0.93, 12.44, FL), 1.45, 1.0, wet=0, ratio=0.35, only=("vintage_suitcase_02",))

# ================================================================ THE WEST END
# steel shelves of prints along the back wall
SX0, SX1, SD = -7.75, -3.75, 0.44
for x in np.linspace(SX0, SX1, 5):
    for y in (BY0 + 0.05, BY0 + SD):
        box(x, y, FL, 0.034, 0.034, 2.12, iron, 0.003, "Shelf post")
for i, z in enumerate((0.10, 0.62, 1.14, 1.66)):
    box((SX0 + SX1) / 2, BY0 + SD / 2 + 0.025, FL + z, SX1 - SX0 + 0.03, SD, 0.024, oak, 0.004, "Print shelf")
    x, k = SX0 + 0.23, i * 6
    while x < SX1 - 0.18:
        q = rng.random()
        n = rng.randint(4, 9) if i else rng.randint(6, 10)
        if q < 0.12:
            x += 0.24
            continue
        if q < 0.80:
            stack(x, BY0 + 0.245, FL + z + 0.024, n, PI / 2, k, 1)
            x += rng.uniform(0.395, 0.42)
        else:                                            # a few stood on edge, leaning
            r = 0.187
            for j in range(4):
                o = lathe([(0.0001, 0.0), (r, 0.0), (r, 0.038), (r - 0.012, 0.0365), (0.0001, 0.036)], rng.choice([tin, gold_can, rusty]), "Film can on edge", 26, 34, loc=(x - 0.12 + j * 0.042, BY0 + 0.245, FL + z + 0.024 + r + 0.003), rot=(0, PI / 2 - 0.07, 0))
            x += 0.36
        k += n
box((SX0 + SX1) / 2, BY0 + SD / 2 + 0.025, FL + 2.10, SX1 - SX0 + 0.03, SD, 0.02, oak, 0.004, "Print shelf")
bar((SX0, BY0 + 0.03, FL + 0.1), (SX0 + 1.0, BY0 + 0.03, FL + 2.08), 0.004, 0.03, iron, 0, "Shelf brace")
bar((SX1, BY0 + 0.03, FL + 0.1), (SX1 - 1.0, BY0 + 0.03, FL + 2.08), 0.004, 0.03, iron, 0, "Shelf brace")
use("cans", ((SX0 + SX1) / 2, BY0 + 0.3, FL + 1.1), (4.0, 0.5, 1.9), "Shelves of prints", 1.8)
lite("vintage_suitcase", (-7.76, BY0 + 0.035, FL + 2.12 + 0.105), 0, 0.95, wet=0, ratio=0.35, only=("vintage_suitcase_02",)).rotation_euler = (PI / 2, 0, PI)    # flat on its side, handle to the front
lite("cardboard_box_01", (-6.4, BY0 + 0.26, FL + 2.122), 1.57, 0.78, wet=0, ratio=0.1)
stack(-4.35, BY0 + 0.26, FL + 2.12, 3, PI / 2, 20)


def stepladder(x, y, z, high=1.72, wide=0.41, foot=0.36):
    """The house stepladder, folded and leaned on the wall between the shelves and the lockers. y: the wall's face. Treads housed in the stiles, a rod under every other one,
    the back frame hinged to a strap, a bit of cord, paint of forty years."""
    old = set(C.scene.objects); rl = random.Random(12); ash = mat("Ladder ash", "wood_table_worn", 0.9, (0.23, 0.145, 0.075), (0.45, 0.9), normal=0.9, grain=True, dirt=0.55, wear=0.7, stain=0.35, stain_scale=6)
    w = wide / 2
    for q in (-1, 1):
        box(q * (w - 0.011), 0.0, 0.0, 0.022, 0.078, high, ash, 0.003, "Ladder stile", 2)                       # climbing side
        box(q * (w - 0.036), -0.056, 0.012, 0.021, 0.030, high - 0.10, ash, 0.003, "Ladder back stile", 2)      # the back frame, folded in behind it
        box(q * (w - 0.011), 0.0, 0.0, 0.0235, 0.080, 0.013, rubber, 0.003, "Ladder shoe", 2)
        box(q * (w - 0.0225), -0.050, high - 0.150, 0.004, 0.026, 0.150, iron, 0.001, "Ladder hinge")
        for zz in (high - 0.135, high - 0.030):
            K_.turned((q * (w + 0.0002), -0.030 if zz < high - 0.1 else 0.012, zz), (q, 0, 0), [(0.0085, 0), (0.0080, 0.0022), (0.0045, 0.0036), (0.0001, 0.0038)], iron, 12, "Ladder rivet")
    n = 6
    for k in range(n):                                       # treads level when it stands open, so they tip a little now
        zz = 0.215 + k * (high - 0.26) / n; dip = rl.uniform(0.000, 0.002)
        o = box(0, 0, 0, wide - 0.030, 0.092, 0.021, ash, 0.004, "Ladder tread", 2); o.location, o.rotation_euler = (0, 0.004, zz - dip), (-0.21, 0, 0)
        if k % 2 == 0:
            K_.limb([(-w - 0.004, 0.004, zz - 0.020), (w + 0.004, 0.004, zz - 0.020)], 0.0030, iron, 8, "Ladder rod")
            for q in (-1, 1):
                K_.turned((q * w, 0.004, zz - 0.020), (q, 0, 0), [(0.0095, 0), (0.0095, 0.0012), (0.0052, 0.0014), (0.0052, 0.0048), (0.0001, 0.0050)], iron, 8, "Ladder nut")
    box(0, 0.006, high - 0.002, wide + 0.030, 0.120, 0.022, ash, 0.004, "Ladder top", 2)
    for zz in (0.17, 0.80, high - 0.23):
        box(0, -0.058, zz, wide - 0.072, 0.016, 0.044, ash, 0.002, "Ladder back rail", 2)
    K_.limb([Vector(p) for p in ((-w + 0.026, -0.030, 0.62), (-w + 0.050, 0.030, 0.50), (-w + 0.075, 0.046, 0.40), (-w + 0.060, 0.030, 0.33), (-w + 0.040, -0.035, 0.40))], 0.0032, hemp, 7, "Ladder cord")
    new = [o for o in C.scene.objects if o not in old]
    e = put(None, "Stepladder", (0, 0, 0)); C.view_layer.update()
    for o in new: o.parent = e
    lean = math.asin((foot - 0.079) / high)                  # its back frame rests on the wall at the top, its shoes stand flat enough on the boards
    e.rotation_euler = (lean, 0, 0.02); e.location = (x, y + foot + 0.002, z + 0.039 * math.sin(lean) + 0.0005)
    return e


stepladder(-3.42, BY0, FL)


def lockers():
    for i in range(3):
        x = i * 0.305
        box(x, 0, 0.08, 0.30, 0.46, 1.72, grey, 0.004, "Locker")
        o = box(x, -0.236, 0.095, 0.286, 0.014, 1.69, grey, 0.004, "Locker door", 3)
        for j in range(5):
            for zz in (0.28, 1.52):
                box(x, -0.2435, zz + j * 0.022, 0.13, 0.004, 0.007, iron, 0.001, "Locker vent")
        box(x + 0.115, -0.248, 0.92, 0.016, 0.012, 0.09, nickel, 0.003, "Locker handle")
        box(x, -0.243, 1.36, 0.075, 0.003, 0.035, brass, 0.001, "Locker card")
    box(0.305, 0.0, 0.0, 0.90, 0.42, 0.08, iron, 0.004, "Locker plinth")


group(lockers, "Lockers", (-2.35, BY0 + 0.25, FL), (0, 0, PI))
# a rail of hooks by the door: an umbrella that dried years ago, two fire buckets
box(-0.35, BY0 + 0.012, FL + 1.62, 1.5, 0.022, 0.09, oak, 0.004, "Hook rail")
for i, x in enumerate((-0.95, -0.55, -0.15, 0.25)):
    tube([(x, BY0 + 0.02, FL + 1.68), (x, BY0 + 0.07, FL + 1.675), (x, BY0 + 0.085, FL + 1.70), (x, BY0 + 0.085, FL + 1.72)], 0.005, brass, "Hook", res=2)
    if i in (0, 1):                                      # red buckets, SAND in one of them
        def bucket():
            lathe([(0.0001, -0.30), (0.03, -0.30), (0.13, 0.0), (0.134, 0.003), (0.128, 0.004), (0.0001, -0.02 if i else -0.04)], red_paint, "Fire bucket", 32)
            tube([(0.13 * math.cos(a), 0.02 * math.sin(a), 0.115 * math.sin(a)) for a in np.linspace(0, PI, 14)], 0.0035, steel, "Bucket bail", res=2)
        group(bucket, "Fire bucket", (x, BY0 + 0.155, FL + 1.70 - 0.115), (0.0, 0, 0))


def umbrella():
    n, v = 32, []
    for z, r in ((0.0, 0.006), (0.05, 0.016), (0.25, 0.026), (0.48, 0.032), (0.55, 0.026), (0.60, 0.010)):
        v += [(r * (1 + 0.28 * math.cos(8 * a + z * 5)) * math.cos(a), r * (1 + 0.28 * math.cos(8 * a + z * 5)) * math.sin(a), z) for a in np.linspace(0, 2 * PI, n, endpoint=False)]
    mesh(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(5) for i in range(n)], gaffer, "Umbrella", 180)
    tube([(0, 0, -0.03), (0, 0, 0.70), (0.0, 0.005, 0.76), (0.0, 0.03, 0.79), (0, 0.058, 0.775), (0, 0.066, 0.745)], 0.0062, oak, "Umbrella stick", res=3)


group(umbrella, "Umbrella", (-0.15, BY0 + 0.085, FL + 1.70 - 0.765), (0, 0, 0.0))
lite("korean_fire_extinguisher_01", (0.72, BY0 + 0.2, FL), PI, 1.0, wet=0, ratio=0.35)
panel(1.35, BY0 + 0.002, FL + 0.98, 0.66, 1.0, ferry, "+y", "Framed one-sheet")
surround("y", 1.02, 1.68, FL + 0.98, FL + 1.98, BY0 + 0.012, 0.030, 0.026, ebony, "Poster frame", 0.005)

# switchboard: slate, copper, and four knife switches, three of them thrown
SWX = -6.25
slate = mat("Slate", "concrete_floor_worn_001", 0.8, (0.021, 0.022, 0.025), (0.30, 0.75), normal=0.7, coat=0.15, dirt=0.4, wear=0.5, stain=0.2, stain_scale=4)
copper = mat("Copper", None, 1, (0.55, 0.22, 0.10), 0.28, metal=1.0, dirt=0.5, wear=0.5, stain=0.45, stain_scale=9)


def board():
    dark_ = mat("Shadow gap", None, 1, (0.006, 0.006, 0.006), 0.9, dirt=0.2, stain=0)
    dial = mat("Dial card", None, 1, (0.80, 0.785, 0.74), 0.55, dirt=0.15, stain=0.08, stain_scale=9)
    porcelain = mat("Porcelain", None, 1, (0.50, 0.47, 0.40), 0.16, coat=0.7, dirt=0.5, stain=0.2, stain_scale=9)
    fibre = mat("Fuse fibre", None, 1, (0.30, 0.055, 0.03), 0.6, dirt=0.4, stain=0.25, stain_scale=30)
    F_, UX, UZ = Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)); face = -0.0175
    box(0, 0, 0, 1.25, 0.035, 1.00, slate, 0.006, "Switchboard", 3)
    K_.mould((0, -0.002, 0.5), UX, UZ, 1.31, 1.06, [(0, -0.02), (0, 0.040), (0.004, 0.044), (0.026, 0.044), (0.030, 0.040), (0.030, 0.012)], iron, "Board frame")   # angle iron, mitred and riveted
    K_.screws([(Vector((a, -0.0458, b)), F_) for a in (-0.64, -0.21, 0.21, 0.64) for b in (-0.015, 1.015)] + [(Vector((a, -0.0458, b)), F_) for a in (-0.64, 0.64) for b in (0.33, 0.67)], 0.0075, iron, dark_, "Frame screws", 4)
    K_.screws([(Vector((a, face, b)), F_) for a in (-0.575, 0.575) for b in (0.05, 0.95)], 0.011, brass, dark_, "Slate bolts", 6)
    def stud(x, z, y=face, r=0.0075):                    # bolt, washer and nut: what holds copper to slate
        K_.turned((x, y, z), F_, [(r * 1.5, 0), (r * 1.5, 0.0015), (r, 0.0018)], brass, 18, "Washer")
        K_.turned((x, y - 0.0016, z), F_, [(r * 1.12, 0), (r * 1.12, 0.0050), (r * 0.95, 0.0058), (r * 0.55, 0.0058), (r * 0.55, 0.0105), (r * 0.40, 0.0115), (0.0001, 0.0115)], brass, 6, "Nut", 20)
    for i in range(4):
        x, on = -0.42 + i * 0.28, i != 2
        K_.pan((x, face, 0.33), UX, UZ, 0.128, 0.285, porcelain, 0.012, 0.010, 0.004, name="Switch base")
        for q in (-0.035, 0.035):
            for z in (0.238, 0.438):                     # each jaw is two springs of folded copper on a foot
                box(x + q, -0.0290, z - 0.017, 0.026, 0.004, 0.034, copper, 0.001, "Jaw foot")
                for w in (-0.0048, 0.0048):
                    box(x + q + w, -0.0425, z - 0.013, 0.0026, 0.026, 0.026, copper, 0.0008, "Knife jaw")
                if z < 0.3:
                    o = rod((x + q - 0.0105, -0.046, z), (x + q + 0.0105, -0.046, z), 0.0036, brass, "Hinge pin", 10)
            box(x + q, face - 0.0035, 0.47, 0.018, 0.006, 0.15, copper, 0.0012, "Busbar")
            stud(x + q, 0.492, face - 0.0065, 0.0055); stud(x + q, 0.602, face - 0.0065, 0.0055)
            a = Vector((x + q, -0.046, 0.238))
            b = a + (Vector((0, -0.004, 0.235)) if on else Vector((0, -0.19, 0.12)))
            bar(a, b, 0.0050, 0.022, copper, 0.001, "Knife blade")
        a = Vector((x, -0.046, 0.238)) + (Vector((0, -0.006, 0.235)) if on else Vector((0, -0.19, 0.12)))
        bar(a - Vector((0.050, 0, 0)), a + Vector((0.050, 0, 0)), 0.016, 0.016, ebony, 0.0025, "Knife bridge")
        way = (Vector((0, -1, 0.3)) if on else Vector((0, -0.6, 0.8))).normalized()
        K_.turned(a + way * 0.006, way, [(0.0125, 0), (0.0125, 0.004), (0.0075, 0.007), (0.0070, 0.014), (0.0105, 0.024), (0.0138, 0.040), (0.0140, 0.054), (0.0115, 0.066), (0.006, 0.0725), (0.0001, 0.0740)], ebony, 24, "Knife handle", 50)
        K_.turned(a + way * 0.0800, way, [(0.0045, -0.001), (0.0040, 0.0012), (0.0001, 0.0018)], brass, 12, "Handle nut")
        for q in (-0.035, 0.035):                        # cartridge fuses in spring clips
            m_ = copper if (i + (q > 0)) % 3 else brass; y = -0.037
            K_.turned((x + q, y, 0.075), UZ, [(0.0001, 0), (0.0095, 0.0004), (0.0102, 0.0015), (0.0102, 0.0205), (0.0095, 0.0216)], m_, 20, "Fuse cap"); K_.turned((x + q, y, 0.0955), UZ, [(0.0090, 0), (0.0090, 0.050)], fibre, 20, "Fuse body")
            K_.turned((x + q, y, 0.1445), UZ, [(0.0095, 0), (0.0102, 0.0010), (0.0102, 0.0200), (0.0095, 0.0211), (0.0001, 0.0215)], m_, 20, "Fuse cap")
            for z in (0.085, 0.154):
                K_.limb([(x + q + 0.0118 * math.cos(t), y - 0.0118 * math.sin(t), z) for t in np.linspace(-0.55, math.pi + 0.55, 12)], [0.0011] * 12, copper, 6, "Fuse clip", squash=1.0); box(x + q, face - 0.004, z - 0.006, 0.016, 0.009, 0.012, copper, 0.001, "Clip foot")
    for x, k in ((-0.30, "volts"), (0.02, "amps"), (0.34, "volts")):
        lathe([(0.0001, 0.0), (0.094, 0.0), (0.094, 0.004), (0.090, 0.007), (0.0885, 0.026), (0.0905, 0.029), (0.0895, 0.033), (0.084, 0.0345), (0.079, 0.0320), (0.0775, 0.0205)], brass, "Board meter", 64, loc=(x, -0.018, 0.80), rot=(PI / 2, 0, 0))
        lathe([(0.0001, 0.0188), (0.0780, 0.0188)], dial, "Meter dial", 48, loc=(x, -0.018, 0.80), rot=(PI / 2, 0, 0))
        slip(k, x, -0.0375, 0.745, 0.112, "-y")
        K_.screws([(Vector((x + 0.0665 * math.cos(t), -0.0372, 0.80 + 0.0665 * math.sin(t))), F_) for t in (math.radians(200), math.radians(340))], 0.0028, brass, dark_, "Dial screws", 3)
        lathe([(0.0001, 0.026), (0.079, 0.026)], case_glass, "Meter glass", 40, loc=(x, -0.018, 0.80), rot=(PI / 2, 0, 0))
    slip("breaker", 0, -0.019, 0.012, 0.30, "-y")


group(board, "Switchboard", (SWX, BY1 - 0.06, FL + 0.92))
for i in range(4):
    x = SWX - 0.42 + i * 0.28
    rod((x, BY1 - 0.04, FL + 1.95), (x, BY1 - 0.04, TOP), 0.014, iron, "Conduit", 10)
box(SWX, BY1 - 0.03, FL + 2.25, 1.1, 0.03, 0.02, steel, 0.002, "Saddle")
use("switchboard", (SWX, BY1 - 0.1, FL + 1.4), (1.3, 0.24, 1.0), "Switchboard", 1.7)

# the stream camera, still looking at an empty house
CMX, CMY = -4.70, 11.98


def streamcam():
    top_z = 1.00
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p0, p1 = Vector((c * 0.028, s * 0.028, top_z - 0.10)), Vector((c * 0.33, s * 0.33, 0.012))
        m_ = p0.lerp(p1, 0.52)
        for d in (-0.011, 0.011):
            rod(p0 + Vector((-s * d, c * d, 0)), m_ + Vector((-s * d, c * d, 0)), 0.0075, plastic, "Tripod leg", 10)
        rod(m_ - (p1 - p0) * 0.05, p1, 0.0085, steel, "Tripod leg", 10)
        box(m_.x, m_.y, m_.z - 0.02, 0.034, 0.034, 0.045, plastic, 0.006, "Leg clamp", rot=(0, 0, math.radians(a)))
        rod((0, 0, 0.46), p0.lerp(p1, 0.55), 0.004, plastic, "Tripod stay", 6)
        lathe([(0.0001, 0), (0.016, 0), (0.014, 0.014), (0.0001, 0.018)], rubber, "Tripod foot", 12, loc=(p1.x, p1.y, 0))
    rod((0, 0, 0.42), (0, 0, top_z), 0.012, steel, "Tripod post", 12)
    lathe([(0.0001, 0.0), (0.034, 0.0), (0.036, 0.004), (0.036, 0.020), (0.026, 0.026), (0.026, 0.05), (0.0001, 0.05)], plastic, "Tripod head", 24, loc=(0, 0, top_z - 0.03))
    tube([(0.02, 0, top_z + 0.01), (0.05, -0.10, top_z - 0.05), (0.06, -0.20, top_z - 0.10)], 0.007, plastic, "Pan handle", res=3)

    def body():
        box(0, 0, 0, 0.075, 0.165, 0.092, plastic, 0.012, "Camera body", 4)
        box(0.0, 0.03, 0.092, 0.028, 0.10, 0.020, plastic, 0.008, "Camera grip", 3)
        for y in (-0.01, 0.075):
            box(0, y, 0.088, 0.014, 0.012, 0.024, plastic, 0.003, "Camera grip")
        lathe([(0.0001, 0.0), (0.036, 0.0), (0.037, 0.010), (0.034, 0.014), (0.034, 0.045), (0.039, 0.048), (0.040, 0.085), (0.036, 0.087), (0.034, 0.070), (0.0001, 0.066)], plastic, "Camera lens", 32, loc=(0, 0.080, 0.050), rot=YROT)
        lathe([(0.0001, 0.0692), (0.030, 0.0675)], old_glass, "Camera glass", 24, loc=(0, 0.080, 0.050), rot=YROT)
        box(0.047, -0.01, 0.016, 0.012, 0.105, 0.066, plastic, 0.004, "Camera screen", 3)
        lathe([(0.0001, 0.0045), (0.0040, 0.003), (0.0045, 0.0)], cam_red, "Camera light", 12, loc=(0.020, -0.0825, 0.078), rot=(PI / 2, 0, 0))
        lathe([(0.0001, 0.0045), (0.0032, 0.003), (0.0036, 0.0)], cam_red, "Camera light", 10, loc=(-0.024, 0.0825, 0.084), rot=YROT)
        lathe([(0.0001, 0.0), (0.012, 0.0), (0.012, 0.012), (0.009, 0.014), (0.0001, 0.014)], rubber, "Eyecup", 16, loc=(-0.012, -0.082, 0.066), rot=(PI / 2, 0, 0))
        slip("can21", -0.0378, 0.0, 0.03, 0.09, "-x")
    group(body, "Camera", (0, -0.02, top_z + 0.022), (-0.10, 0, 0))


group(streamcam, "Stream camera", (CMX, CMY - 0.10, FL), (0, 0, 0))
cy = CMY - 0.12
light("point", (CMX + 0.05, cy - 0.16, FL + 1.12), (1.0, 0.05, 0.03), 0.55, "night", 0.01)
curve([(CMX - 0.03, cy - 0.05, FL + 1.03), (CMX - 0.08, cy - 0.12, FL + 0.8), (CMX - 0.10, cy - 0.05, FL + 0.35), (CMX - 0.35, cy + 0.02, FL + 0.01), (CMX - 0.8, cy + 0.15, FL + 0.008), (SWX + 0.45, BY1 - 0.10, FL + 0.02), (SWX + 0.45, BY1 - 0.05, FL + 0.9)], 0.0042, rubber, "Camera lead", 2, 8)
box(CMX - 0.38, cy + 0.03, FL + 0.004, 0.05, 0.16, 0.007, gaffer, 0.002, "Tape", rot=(0, 0, 0.1))
use("streamcam", (CMX, cy, FL + 1.08), (0.24, 0.36, 0.3), "Stream camera")

# an old armchair for the long reels, a crate for a table
def salvaged():
    """Two seats out of the house, bolted to a pair of planks: cast ends, ply backs, plush gone bald."""
    pitch = 0.56
    for x in (-pitch, 0, pitch):
        v = [(-0.20, 0.0), (0.20, 0.0), (0.19, 0.05), (0.055, 0.09), (0.045, 0.40), (0.10, 0.52), (0.21, 0.575), (0.21, 0.615), (-0.02, 0.625), (-0.12, 0.90), (-0.165, 0.90), (-0.075, 0.55), (-0.045, 0.09), (-0.19, 0.05)]
        n = len(v)
        vv = [(x + d, -y, z + 0.05) for d in (-0.014, 0.014) for y, z in v]
        o = mesh(vv, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], iron, "Seat standard")
        b = o.modifiers.new("Bevel", "BEVEL"); b.width, b.segments = 0.005, 2
        box(x, -0.105, 0.665, 0.058, 0.27, 0.026, oak, 0.011, "Seat arm", 4)
        lathe([(0.0001, 0.004), (0.045, 0.004), (0.052, 0.0)], brass, "Seat roundel", 20, loc=(x + (0.0145 if x > 0 else -0.0145), -0.01, 0.38), rot=(0, PI / 2 if x > 0 else -PI / 2, 0))
    for x, up in ((-pitch / 2, False), (pitch / 2, True)):
        def pad(w, h, d, puff, name):
            nx, nz = 12, 10
            vv = []
            for j in range(nz + 1):
                for i in range(nx + 1):
                    s_, t = 2 * i / nx - 1, 2 * j / nz - 1
                    q = (1 - abs(s_) ** 3.2) * (1 - abs(t) ** 3.2)
                    dent = 0.010 * math.exp(-((s_ / 0.5) ** 2 + (t / 0.5) ** 2))
                    vv.append((s_ * w / 2, -d / 2 - puff * q ** 0.55 + dent, (t + 1) * h / 2))
            W_ = nx + 1
            f = [(j * W_ + i, j * W_ + i + 1, (j + 1) * W_ + i + 1, (j + 1) * W_ + i) for j in range(nz) for i in range(nx)]
            mesh(vv, f, seat_cloth, name, 180)
            box(0, 0, 0, w, d, h, oak, 0.012, name + " board", 3)
        g = group(lambda: pad(0.50, 0.56, 0.030, 0.045, "Seat back"), "Seat back", (x, 0.085, 0.42))
        g.rotation_euler = (-0.27, 0, 0)
        g = group(lambda: pad(0.49, 0.44, 0.045, 0.055, "Seat cushion"), "Seat cushion", (x, 0.030 if up else -0.005, 0.40 if up else 0.445))
        g.rotation_euler = (0.16, 0, PI) if up else (-PI / 2 + 0.07, 0, PI)
    for y in (-0.13, 0.13):
        box(0, y, 0.0, 1.36, 0.14, 0.05, oak, 0.006, "Seat plank")
    for x in (-pitch, 0, pitch):
        for y in (-0.15, 0.15):
            lathe([(0.0001, 0.012), (0.009, 0.012), (0.010, 0.004), (0.016, 0.003), (0.016, 0)], steel, "Seat bolt", 6, 20, loc=(x + 0.03, y, 0.05))


group(salvaged, "Seats from the house", (-6.45, 7.35, FL), (0, 0, PI - 0.55))
use("seats", (-6.45, 7.35, FL + 0.5), (1.3, 0.9, 0.9), "Two old seats", 1.6)
lite("wooden_crate_01", (-5.25, 10.35, FL), 0.3, 0.85, wet=0, ratio=0.35)
stack(-5.27, 10.34, FL + 0.30, 2, -1.2, 11, 1, None, 0.187, 0.01, True)
group(mug, "Mug", (-5.03, 10.26, FL + 0.30), (0, 0, 0.4))
for (x, y, n, s) in ((-3.45, 11.95, 6, 3), (-3.02, 12.08, 3, 12), (-6.95, 11.95, 5, 8)):
    stack(x, y, FL, n, -PI / 2, s)
roll(-3.02, 11.55, FL + 0.030, 0.030, 0.9, paper, (PI / 2, 0, 0.5))

# ---------------------------------------------------------------- the desk by the balcony door
DX0, DX1, DY0, DY1, DZ = BX0, BX0 + 0.62, 9.72, 11.30, FL + 0.76
box((DX0 + DX1) / 2, (DY0 + DY1) / 2, DZ - 0.032, DX1 - DX0, DY1 - DY0, 0.032, oak, 0.007, "Desk top", 3)
gap_ = mat("Shadow gap", None, 1, (0.006, 0.006, 0.006), 0.9, dirt=0.2, stain=0)
for n_, y in enumerate((DY0 + 0.20, DY1 - 0.20)):
    cx_, H_ = (DX0 + DX1) / 2 - 0.01, DZ - FL - 0.082; x1_ = cx_ + 0.27
    box(cx_ - 0.004, y, FL + 0.05, 0.524, 0.346, H_, oak, 0.002, "Desk pedestal")
    box(cx_, y, FL, 0.50, 0.32, 0.05, ebony, 0.004, "Desk plinth")
    for s_ in (-1, 1):                                   # frame and panel sides
        o_ = Vector((cx_, y + s_ * 0.173, FL + 0.05 + H_ / 2)); u_ = Vector((-s_, 0, 0)); zz_ = Vector((0, 0, 1))
        for a_ in (-0.2425, 0.2425):
            K_.pan(o_ + Vector((a_, 0, 0)), u_, zz_, 0.055, H_, oak, 0.001, 0.007, 0.001, name="Desk stile", rings=1, k=2)
        for b_ in (-H_ / 2 + 0.032, H_ / 2 - 0.028):
            K_.pan(o_ + Vector((0, 0, b_)), u_, zz_, 0.429, 0.056 if b_ > 0 else 0.064, oak, 0.001, 0.0068, 0.001, name="Desk rail", rings=1, k=2)
        K_.mould(o_ + Vector((0, 0, 0.002)), u_, zz_, 0.431, H_ - 0.118, [(0, 0.006), (0.002, 0.0062), (0.0055, 0.0035), (0.008, 0.0005)], oak, "Desk bead")
    box(x1_ - 0.012, y, FL + 0.05, 0.012, 0.346, H_, gap_, 0, "Desk shadow")
    for q in (-1, 1):
        box(x1_ - 0.007, y + q * 0.1655, FL + 0.05, 0.016, 0.029, H_, oak, 0.0015, "Desk post")
    for z_ in (0.05, 0.3475, 0.5125, 0.656):
        box(x1_ - 0.007, y, FL + z_, 0.015, 0.302, 0.0145 if z_ > 0.06 else 0.022, oak, 0.001, "Desk divider")
    box(x1_ - 0.007, y, FL + 0.6705, 0.0155, 0.302, 0.0575, oak, 0.001, "Desk apron")
    for i, (z, h) in enumerate(((0.0755, 0.2685), (0.3655, 0.1435), (0.5305, 0.122))):
        out_ = (0.0, 0.004, -0.0015, 0.0025, 0.0, 0.0065)[n_ * 3 + i]        # none of them shuts quite true
        o = box(0, 0, 0, 0.020, 0.2955, h, oak, 0.0025, "Desk drawer", 3); o.location, o.rotation_euler = (x1_ - 0.009 + out_, y, FL + z), ((0.004, -0.003, 0.002, -0.005, 0.003, -0.002)[n_ * 3 + i], 0, 0)
        fx_, zc_ = x1_ + 0.001 + out_, FL + z + h * 0.56   # a pressed brass cup, screwed on at both ends, bright where fingers go under
        prof_ = [(0.0, 0.017), (0.006, 0.0165), (0.013, 0.012), (0.018, 0.003), (0.0185, -0.008), (0.0172, -0.0095)]; W_ = 0.041; vs_ = []; K9 = 14
        for a_ in range(K9 + 1):
            t_ = -1 + 2 * a_ / K9; e_ = max(0.0, 1 - abs(t_) ** 3.2) ** 0.5; vs_ += [(fx_ + d_ * e_, y + t_ * W_, zc_ + (h_ if h_ < 0 else h_ * (0.35 + 0.65 * e_))) for d_, h_ in prof_]
        m9 = len(prof_); o = mesh(vs_, [(a_ * m9 + b_, (a_ + 1) * m9 + b_, (a_ + 1) * m9 + b_ + 1, a_ * m9 + b_ + 1) for a_ in range(K9) for b_ in range(m9 - 1)], handled, "Drawer pull", 60); md = o.modifiers.new("Thick", "SOLIDIFY"); md.thickness = 0.0012
        K_.pan((fx_ - 0.0006, y, zc_ + 0.003), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.106, 0.030, handled, 0.012, 0.0016, 0.0006, name="Pull plate", rings=1)
        K_.screws([((fx_ + 0.0010, y + q * 0.0465, zc_ + 0.003), (1, 0, 0)) for q in (-1, 1)], 0.0036, handled, gap_, "Pull screws", 20 + n_ * 3 + i)
    K_.turned((x1_ - 0.0005, y + 0.10, FL + 0.6195), (1, 0, 0), [(0.0085, 0), (0.0085, 0.0014), (0.0068, 0.0022), (0.0001, 0.0022)], handled, 20, "Desk lock")
box((DX0 + DX1) / 2 - 0.06, (DY0 + DY1) / 2, FL + 0.62, 0.42, 0.80, 0.10, oak, 0.004, "Desk middle")
# the phone, where the list said: near the balcony, screen up, tape still holding its lead
PHX, PHY, PHR = BX0 + 0.40, 9.93, PI / 2 - 0.22
def recorder():
    pw, ph, pt = 0.0725, 0.150, 0.0082
    o = box(0, 0, 0, pw, ph, pt, plastic, 0.0032, "Phone body", 4)
    p = panel(0, 0, pt + 0.0002, pw - 0.006, ph - 0.006, phone_lit, "up", "Phone screen")
    box(0, 0, pt - 0.0004, pw - 0.003, ph - 0.003, 0.0005, ebony, 0, "Phone glass")
    for x, y in ((-0.022, 0.058), (-0.022, 0.040), (-0.006, 0.050)):
        lathe([(0.0001, -0.0015), (0.0058, -0.0015), (0.0068, 0.0)], ebony, "Phone lens", 16, loc=(x, y, 0))
    box(-0.014, 0.049, -0.0009, 0.034, 0.036, 0.001, steel, 0, "Phone lens plate")
    box(pw / 2, 0.022, 0.0028, 0.001, 0.018, 0.0026, steel, 0, "Phone key")
    box(0, -ph / 2, 0.0026, 0.009, 0.0008, 0.0028, rubber, 0, "Phone socket")
    # a crack across the corner of the back, from some other year
    slip("can22", 0.004, -0.022, -0.0008, 0.044, "up").rotation_euler = (PI, 0, 0.1)


e = group(recorder, "Maya's recording phone", (PHX, PHY, DZ + 0.0025), (0, 0, PHR))
node("booth.phone", [e], (PHX, PHY, DZ + 0.006))
use("booth.phone", (PHX, PHY, DZ + 0.02), (0.18, 0.14, 0.08), "Recording phone", 1.6, "rain", node="booth.phone", lift=True)
light("area", (PHX, PHY, DZ + 0.03), (0.75, 0.80, 1.0), 0.45, "night", 0.06, aim=(PHX, PHY + 0.001, DZ + 1), size_y=0.13)
curve([(PHX + 0.073, PHY + 0.016, DZ + 0.0065), (PHX + 0.105, PHY + 0.026, DZ + 0.005), (PHX + 0.118, PHY + 0.070, DZ + 0.003), (PHX + 0.02, PHY + 0.115, DZ + 0.003), (PHX - 0.14, PHY + 0.11, DZ + 0.003), (PHX - 0.24, PHY + 0.16, DZ + 0.003), (BX0 + 0.06, PHY + 0.20, DZ + 0.004), (BX0 + 0.03, PHY + 0.24, DZ - 0.05), (BX0 + 0.03, PHY + 0.24, FL + 0.3)], 0.0018, paper, "Phone lead", 2, 8)
curl("note", BX0 + 0.20, 9.86, DZ, 0.075, 1.40, up=0.04)
curl("log", BX0 + 0.36, 10.33, DZ, 0.21, 1.66, up=0.012)
stack(BX0 + 0.24, 11.06, DZ, 2, 0, 17, 1, None, 0.187, 0.004, True)


# paper evidence bag, stood open and forgotten
def bag():
    w, d, h = 0.17, 0.09, 0.27
    r = RECT["papers"]["bag"]
    v, f, uv = [], [], []
    rows = 9
    for j in range(rows + 1):
        t = j / rows
        pinch = 1 - 0.35 * t ** 2
        cr = lambda a: 0.004 * math.sin(a * 3 + t * 9) * t + 0.0025 * math.sin(a * 7 + t * 23)
        ring_ = [(-w / 2, -d / 2 * pinch), (0, -d / 2 * pinch - 0.003), (w / 2, -d / 2 * pinch), (w / 2 - 0.018 * t, 0), (w / 2, d / 2 * pinch), (0, d / 2 * pinch), (-w / 2, d / 2 * pinch), (-w / 2 + 0.018 * t, 0)]
        v += [(x + cr(i), y + cr(i + 3), h * t + (0.006 * math.sin(i * 2.1) if j == rows else 0)) for i, (x, y) in enumerate(ring_)]
    for j in range(rows):
        for i in range(8):
            f.append((j * 8 + i, j * 8 + (i + 1) % 8, j * 8 + 8 + (i + 1) % 8, j * 8 + 8 + i))
    f.append((7, 6, 5, 4, 3, 2, 1, 0))
    o = mesh(v, f, papers, "Evidence bag")
    t = o.data.uv_layers.new(name="Tile")
    for p in o.data.polygons:
        front_ = p.index < rows * 8 and p.index % 8 in (0, 1)
        for l in p.loop_indices:
            i = o.data.loops[l].vertex_index
            j, k = divmod(i, 8)
            if front_:
                s, q = k / 2, j / rows
            else:
                s, q = 0.03 + 0.05 * (k % 2), 0.02 + 0.14 * j / rows
            t.data[l].uv = (r[0] + (r[2] - r[0]) * s, r[1] + (r[3] - r[1]) * q)
    o["own"] = True
    s = o.modifiers.new("Thick", "SOLIDIFY"); s.thickness = 0.0008


group(bag, "Evidence bag", (BX0 + 0.33, 10.66, DZ + 0.001), (0, 0, PI / 2 + 0.35))
use("evidence", (BX0 + 0.33, 10.66, DZ + 0.13), (0.2, 0.22, 0.28), "Evidence bag")
# sash window over the desk: rain, and the town through it
a0, a1, z0, z1 = SASH
lining("x", a0, a1, z0, z1, BX0, BX0 - 0.2, oak, "Sash reveal")
surround("x", a0, a1, z0, z1, BX0 + 0.012, 0.085, 0.034, iron, "Sash frame", 0.006)
box(BX0 + 0.04, (a0 + a1) / 2, z0 - 0.05, 0.11, a1 - a0 + 0.24, 0.028, oak, 0.007, "Sash sill")
mid = (z0 + z1) / 2
for (zz0, zz1, x) in ((z0, mid + 0.02, BX0 - 0.09), (mid - 0.02, z1, BX0 - 0.13)):
    surround("x", a0 + 0.04, a1 - 0.04, zz0 + 0.04, zz1 - 0.04, x, 0.04, 0.034, iron, "Sash", 0.004)
    box(x, (a0 + a1) / 2, zz0 + 0.04, 0.020, 0.018, zz1 - zz0 - 0.08, iron, 0.003, "Glazing bar")
    sheet_glass(x, (a0 + a1) / 2, zz0 + 0.04, a1 - a0 - 0.08, zz1 - zz0 - 0.08, rain_glass, "+x", "Sash glass")
lite("lightbulb_01", (BX0 + 0.05, 10.28, z0 - 0.022), 0, 1.0, wet=0, ratio=0.3)
use("sash", (BX0, (a0 + a1) / 2, (z0 + z1) / 2), (0.2, 1.0, 1.2), "Rain on the window", 1.8)
sound("loop_rain_glass", (BX0, 10.6, 9.2), "loop_rain_glass", 0.6)

# ---------------------------------------------------------------- the balcony door
JW = 0.16
oy0, oy1, oz0, oz1 = ODOOR
lining("x", oy0, oy1, oz0, oz1, BX0, -8.4, iron, "Door reveal")
for y, art_ in ((oy0 - JW / 2, True), (oy1 + JW / 2, False)):
    box(BX0 + 0.012, y, FL, 0.026, JW, oz1 - FL + JW, iron, 0.005, "Door casing", 3)
box(BX0 + 0.012, (oy0 + oy1) / 2, oz1, 0.026, oy1 - oy0, JW, iron, 0.005, "Door casing", 3)
panel(BX0 + 0.0258, oy0 - JW / 2, FL + 0.62, JW - 0.008, 1.16, chalked, "+x", "Height marks")
use("jamb", (BX0 + 0.03, oy0 - JW / 2, FL + 1.2), (0.12, 0.2, 1.2), "Pencil and chalk marks", 1.5)
box((BX0 - 8.4) / 2, (oy0 + oy1) / 2, FL - 0.01, 0.24, oy1 - oy0 + 0.02, 0.028, conc, 0.006, "Door sill")


def leaf():
    """Heavy boards, ledged and braced, sheathed at the foot. Swollen by a hundred winters. Built from its hinge edge toward +x, inside face to -y."""
    w, h, n = 0.888, 1.985, 6
    bw = w / n
    pw, pz0, pz1 = 0.24, 1.36, 1.72                       # a small wired window
    for i in range(n):
        x = (i + 0.5) * bw
        for (a, b) in (((0.012, pz0), (pz1, h)) if abs(x - w / 2) < pw / 2 else ((0.012, h),)):
            box(x, rng.uniform(-0.0008, 0.0008), a, bw - 0.0022, 0.040, b - a, iron2, 0.0035, "Door board", 2)
    for z in (0.16, 0.98, 1.80):
        box(w / 2, -0.033, z - 0.065, w - 0.03, 0.026, 0.13, iron2, 0.006, "Door ledge", 3)
    for (za, zb) in ((0.225, 0.915),):
        vv = [(0.05, -0.021, za), (0.20, -0.021, za), (w - 0.05, -0.021, zb), (w - 0.20, -0.021, zb)]
        vv += [(p[0], -0.046, p[2]) for p in vv]
        mesh(vv, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], iron2, "Door brace")
    surround("y", w / 2 - pw / 2, w / 2 + pw / 2, pz0, pz1, 0, 0.022, 0.056, iron2, "Pane frame", 0.004)
    sheet_glass(w / 2, 0, pz0, pw, pz1 - pz0, rain_glass, "-y", "Door pane")
    for i in range(1, 11):
        rod((w / 2 - pw / 2 + i * pw / 11, 0, pz0), (w / 2 - pw / 2 + i * pw / 11, 0, pz1), 0.0005, wire, "Pane wire", 3)
    for i in range(1, 17):
        rod((w / 2 - pw / 2, 0, pz0 + i * (pz1 - pz0) / 17), (w / 2 + pw / 2, 0, pz0 + i * (pz1 - pz0) / 17), 0.0005, wire, "Pane wire", 3)
    for z in (0.16, 1.80):                               # strap hinges, hand-forged, inside
        vv = [(0.0, -0.047, z - 0.028), (0.0, -0.047, z + 0.028), (0.44, -0.047, z + 0.014), (0.50, -0.047, z), (0.44, -0.047, z - 0.014)]
        vv += [(p[0], -0.053, p[2]) for p in vv]
        mesh(vv, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, 5 + i, 5 + (i + 1) % 5, (i + 1) % 5) for i in range(5)], rusty, "Strap hinge")
        rod((-0.004, -0.045, z - 0.045), (-0.004, -0.045, z + 0.045), 0.010, rusty, "Hinge pin", 12)
        screws([(x, -0.053, z) for x in (0.06, 0.18, 0.30, 0.42)], (PI / 2, 0, 0), rusty, 0.007)
    # rim lock, latch lever and a drawbolt on the inside; a bare iron pull outside
    lx = w - 0.075
    box(lx, -0.063, 0.98, 0.115, 0.034, 0.15, rusty, 0.005, "Rim lock", 3)
    lathe([(0.015, 0), (0.015, 0.006), (0.008, 0.008), (0.008, 0.024), (0.0001, 0.024)], brass, "Lever rose", 18, loc=(lx, -0.080, 1.075), rot=(PI / 2, 0, 0))
    tube([(lx, -0.100, 1.075), (lx - 0.03, -0.103, 1.078), (lx - 0.105, -0.102, 1.066)], 0.0075, brass, "Lever", res=3)
    box(lx, -0.0815, 1.005, 0.005, 0.002, 0.018, plastic, 0, "Keyhole")
    box(w - 0.10, -0.050, 1.32, 0.15, 0.008, 0.045, rusty, 0.002, "Bolt plate")
    rod((w - 0.19, -0.060, 1.3425), (w - 0.02, -0.060, 1.3425), 0.0075, steel, "Drawbolt", 12)
    rod((w - 0.13, -0.060, 1.3425), (w - 0.13, -0.090, 1.335), 0.005, steel, "Bolt knob", 8)
    for x in (w - 0.155, w - 0.05):
        box(x, -0.059, 1.328, 0.014, 0.020, 0.030, rusty, 0.003, "Bolt staple")
    tube([(lx, 0.02, 0.96), (lx, 0.065, 0.98), (lx, 0.070, 1.06), (lx, 0.065, 1.14), (lx, 0.02, 1.16)], 0.009, wet_iron, "Outside pull", res=3)
    box(w / 2, 0.022, 0.014, w - 0.01, 0.003, 0.34, wet_iron, 0.001, "Kick sheet")
    box(w / 2, -0.0225, 0.016, w - 0.02, 0.003, 0.075, rusty, 0.001, "Inside kick")


iron2 = mat("Door green", "green_metal_rust", 1.1, (0.030, 0.070, 0.048), (0.25, 0.8), normal=1.0, coat=0.25, dirt=0.55, wear=0.9, stain=0.4, stain_scale=3, low=0.6)
C.view_layer.update()
hinge = (-8.30, oy0 + 0.005, FL + 0.016)
e = group(leaf, "Balcony door", hinge, (0, 0, PI / 2))
door("balcony", [e], hinge, 86, (0, 0.89), "door.balcony", "Balcony door", None, "door.balcony", 0.8)
meta["uses"].append(dict(id="door.balcony", center=[BX0, 8.9, FL + 1.1], size=[0.3, 0.95, 1.9], label="Balcony door", reach=1.6, record="plan", node="balcony", lift=False))
slip("shoulder", 0, 0, 0, 0.13, "+x").matrix_world = Matrix.Translation((-8.2785 + 0.0235, 8.86, FL + 1.20)) @ Matrix.Rotation(PI / 2, 4, "Z") @ Matrix.Rotation(-0.05, 4, "Y")
bpy.data.objects["Slip shoulder"]["node"] = "balcony"
sound("loop_rain_door", (-8.3, 8.9, 8.6), "loop_rain_door", 0.7)
# the police: powder by the latch, tape that nobody finished taking down
o = panel(BX0 + 0.0262, oy1 + JW / 2, FL + 0.93, 0.155, 0.27, powder, "+x", "Dusted patch")
o = panel(-8.2305, oy1 - 0.075, FL + 1.0, 0.11, 0.15, powder, "+x", "Dusted patch")
o["node"] = "balcony"
o.location.x = -8.30 + 0.0815
tx = BX0 + 0.030
tp = [(tx, oy1 + 0.150, FL + 1.300), (tx + 0.001, oy1 + 0.10, FL + 1.290), (tx + 0.004, oy1 + 0.02, FL + 1.262), (tx + 0.02, oy1 - 0.03, FL + 1.18), (tx + 0.034, oy1 - 0.05, FL + 1.00), (tx + 0.040, oy1 - 0.055, FL + 0.70), (tx + 0.044, oy1 - 0.05, FL + 0.40), (tx + 0.05, oy1 - 0.06, FL + 0.16), (tx + 0.08, oy1 - 0.09, FL + 0.040), (tx + 0.16, oy1 - 0.17, FL + 0.006), (tx + 0.30, oy1 - 0.27, FL + 0.010), (tx + 0.42, oy1 - 0.25, FL + 0.024), (tx + 0.52, oy1 - 0.16, FL + 0.006), (tx + 0.66, oy1 - 0.12, FL + 0.005)]
ac = [(0, 0.2, 1), (0, 0.24, 1), (0.05, 0.5, 0.86), (0.1, 0.95, 0.35), (0.2, 1, 0.1), (0.5, 0.9, 0), (0.7, 0.7, 0), (0.6, 0.8, 0), (0.5, 0.85, 0.1), (-0.5, 0.8, 0.1), (-0.3, 0.9, 0.35), (0.3, 0.9, 0.3), (0.5, 0.8, 0), (0.1, 1, 0)]
printed(tp, ac, "police", 0.075, "Police tape", True)
use("policetape", (BX0 + 0.1, oy1 + 0.02, FL + 1.1), (0.16, 0.24, 0.6), "Police tape", 1.6)
# rain that came in with her, and was never mopped
pud = [(-7.92 + (0.26 + 0.07 * math.sin(a * 3 + 1) + 0.03 * math.sin(a * 7)) * math.cos(a), 8.86 + (0.40 + 0.09 * math.sin(a * 2) + 0.04 * math.sin(a * 5 + 2)) * math.sin(a), FL + 0.0016) for a in np.linspace(0, 2 * PI, 48, endpoint=False)]
quad(pud, mat("Wet boards", "old_wooden_floor_02", 2.4, (0.030, 0.017, 0.010), 0.06, normal=0.25, coat=1.0, mirror=0.6, dirt=0.3, stain=0.2), "Puddle")

# exit light over the way back to the stairs
frame_ = [box(BX1 - 0.012, y, FL, 0.03, 0.09, 2.17, iron, 0.005, "Booth door casing", 3) for y in (BDOOR[0] - 0.045, BDOOR[1] + 0.045)] + [box(BX1 - 0.012, 6.70, FL + 2.08, 0.03, 1.08, 0.09, iron, 0.005, "Booth door casing", 3)]
lining("x", *BDOOR, BX1 - 0.02, BX1 + 0.12, iron, "Booth door reveal")
for y in (BDOOR[0] - 0.13, BDOOR[1] + 0.12):
    cut_wall("x", BX1 + 0.12, y - 0.13 if y < 6.5 else BDOOR[1], BDOOR[0] if y < 6.5 else 7.40, FL, FL + 1.12, green, (), 1, "Green wall")
    cut_wall("x", BX1 + 0.12, y - 0.13 if y < 6.5 else BDOOR[1], BDOOR[0] if y < 6.5 else 7.40, FL + 1.12, PH, cream, (), 1, "Cream wall")
cut_wall("x", BX1 + 0.12, BDOOR[0], BDOOR[1], BDOOR[3], PH, cream, (), 1, "Cream wall")


def booth_leaf():
    """Sheet steel over timber, with a small wired window: the law, once, for nitrate."""
    w, h = 0.888, 2.055
    wx, wz, ww, wh = w / 2, 1.38, 0.26, 0.34
    for f_ in (-1, 1):
        cut_wall("y", f_ * 0.022, 0.0, w, 0.008, h, iron3, [(wx - ww / 2, wx + ww / 2, wz, wz + wh)], f_, "Booth door face")
        surround("y", wx - ww / 2, wx + ww / 2, wz, wz + wh, f_ * 0.024, 0.020, 0.010, iron, "Booth door window", 0.003)
        rv = [((x, f_ * 0.0225, z)) for z in np.arange(0.06, h, 0.12) for x in (0.025, w - 0.025)] + [(x, f_ * 0.0225, z) for x in np.arange(0.11, w - 0.05, 0.11) for z in (0.035, h - 0.03)]
        soup([ball(p, 0.0065, 3, 6, 0.8) for p in rv], iron3, "Booth door rivets")
        box(w - 0.07, f_ * 0.026, 0.92, 0.055, 0.008, 0.20, brass, 0.002, "Lock plate")
        lathe([(0.012, 0), (0.012, 0.03), (0.0001, 0.03)], brass, "Handle boss", 14, loc=(w - 0.07, f_ * 0.03, 1.06), rot=(-f_ * PI / 2, 0, 0))
        tube([(w - 0.07, f_ * 0.056, 1.06), (w - 0.10, f_ * 0.060, 1.062), (w - 0.175, f_ * 0.058, 1.05)], 0.0085, brass, "Handle", res=3)
    for a, b in (((0, 0, 0.008), (0, 0, h)), ((w, 0, 0.008), (w, 0, h))):
        box(a[0], 0, 0.008, 0.003, 0.044, h - 0.008, iron3, 0, "Booth door edge")
    sheet_glass(wx, 0, wz, ww, wh, old_glass, "-y", "Booth door pane")
    lining("y", wx - ww / 2, wx + ww / 2, wz, wz + wh, -0.022, 0.022, iron, "Window lining")
    panel(wx, -0.0235, 1.80, 0.42, 0.14, pic("upstairs_booth", "Booth sign", rough=0.4), "-y", "Booth sign")
    for z in (0.25, 1.05, 1.82):
        rod((0.0, 0.026, z), (0.0, 0.026, z + 0.10), 0.009, brass, "Booth hinge", 10)


iron3 = mat("Booth door steel", "green_metal_rust", 1.3, (0.020, 0.045, 0.034), (0.25, 0.75), normal=0.6, coat=0.3, dirt=0.5, wear=1.0, low=0.6, stain=0.35, stain_scale=2)
hg = (BX1 + 0.05, BDOOR[0] + 0.005, FL + 0.004)
e = group(booth_leaf, "Booth door", hg, (0, 0, PI / 2))
door("booth", [e], hg, 94, (0, 0.89), "door.booth", "Projection booth", None, "door.office", 0.1)
box(BX1 - 0.05, 6.70, FL + 2.24, 0.06, 0.36, 0.15, plastic, 0.008, "Exit box", 3)
letters("EXIT", 0.095, exit_red, FUT, 0, 0.001, 0, loc=(BX1 - 0.0815, 6.70, FL + 2.282), rot=(PI / 2, 0, -PI / 2))
light("area", (BX1 - 0.13, 6.70, FL + 2.30), (1.0, 0.06, 0.03), 1.3, "night", 0.3, aim=(-2.0, 8.2, FL), size_y=0.12)

# ================================================================ THE BALCONY
QX0, QX1, QY0, QY1, QZ = -10.30, -8.40, 7.60, 10.20, 7.58
XW = -8.40                                               # outside face of the building
cut_wall("x", XW, -1.0, 24.0, 0.1, 10.9, wet_brick, [ODOOR, SASH], -1, "Outside wall")
box(XW - 0.05, 11.5, 10.9, 0.34, 25, 0.12, conc, 0.02, "Coping")
box(XW - 0.03, (SASH[0] + SASH[1]) / 2, SASH[2] - 0.09, 0.12, SASH[1] - SASH[0] + 0.2, 0.09, conc, 0.01, "Outside sill")
box(XW - 0.02, (SASH[0] + SASH[1]) / 2, SASH[3], 0.06, SASH[1] - SASH[0] + 0.24, 0.15, conc, 0.01, "Outside lintel")
box(XW - 0.02, 8.9, ODOOR[3], 0.06, 1.24, 0.17, conc, 0.01, "Outside lintel")
# deck: bars on edge, cross rods, an angle-iron frame, all of it wet
n = int((QY1 - QY0) / 0.034)
bars = []
for k in range(1, n):
    y = QY0 + (QY1 - QY0) * k / n
    j = rng.uniform(-0.0015, 0.0015)
    a = [(QX0 + 0.02, y - 0.0025, QZ - 0.030), (QX1, y - 0.0025, QZ - 0.030), (QX1, y + 0.0025, QZ - 0.030), (QX0 + 0.02, y + 0.0025, QZ - 0.030), (QX0 + 0.02, y - 0.0025, QZ + j), (QX1, y - 0.0025, QZ + j), (QX1, y + 0.0025, QZ + j), (QX0 + 0.02, y + 0.0025, QZ + j)]
    bars.append((a, [(4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (3, 2, 1, 0)]))
soup(bars, wet_iron, "Deck bars", 20)
for x in np.arange(QX0 + 0.12, QX1, 0.145):
    rod((x, QY0, QZ - 0.006), (x, QY1, QZ - 0.006), 0.0045, wet_iron, "Deck rod", 6)
for a, b in (((QX0, QY0), (QX1, QY0)), ((QX0, QY1), (QX1, QY1)), ((QX0, QY0), (QX0, QY1))):
    bar((*a, QZ - 0.03), (*b, QZ - 0.03), 0.045, 0.075, wet_iron, 0.003, "Deck frame")
for y in (QY0 + 0.25, QY1 - 0.25):
    bar((QX0 + 0.05, y, QZ - 0.075), (XW, y, QZ - 0.075), 0.05, 0.06, wet_iron, 0.003, "Bracket")
    bar((QX0 + 0.25, y, QZ - 0.10), (XW, y, 6.5), 0.05, 0.05, wet_iron, 0.003, "Bracket")
    box(XW - 0.012, y, 6.35, 0.024, 0.16, 0.30, wet_iron, 0.004, "Bracket plate")

RT, BEND = QZ + 1.02, 8.70
push = lambda y: 0.150 * math.exp(-((y - BEND) / 0.27) ** 2)
sag = lambda y: 0.050 * math.exp(-((y - BEND) / 0.24) ** 2)
westrail = [(QX0 - push(y), y, RT - sag(y)) for y in np.linspace(QY0, QY1, 44)]
tube([(QX1, QY0, RT), (QX0 + 0.03, QY0, RT), (QX0 + 0.008, QY0 + 0.008, RT)] + westrail[1:-1] + [(QX0 + 0.008, QY1 - 0.008, RT), (QX0 + 0.03, QY1, RT), (QX1, QY1, RT)], 0.0195, wet_iron, "Balcony rail", res=5)
midr = [(QX0 - push(y) * 0.55, y, QZ + 0.55 - sag(y) * 0.4) for y in np.linspace(QY0, QY1, 44)]
for i in range(43):
    bar(midr[i], midr[i + 1], 0.010, 0.026, wet_iron, 0, "Balcony mid rail")
for y in (QY0, QY1):
    bar((QX0, y, QZ + 0.55), (QX1, y, QZ + 0.55), 0.010, 0.026, wet_iron, 0, "Balcony mid rail")
bi = 0
for y in np.arange(QY0 + 0.11, QY1 - 0.05, 0.11):         # the bars, and the one that went
    p = push(y)
    near = abs(y - BEND) < 0.056
    pts = []
    for t in np.linspace(0, 1, 9 if p > 0.004 else 2):
        lean = p * (t ** 1.6) if not near else p * t ** 1.2 + 0.085 * math.sin(t * PI) ** 1.4
        pts.append((QX0 - lean, y + (0.022 * math.sin(t * PI) if near else 0), QZ + (RT - QZ - sag(y)) * t))
    tube(pts, 0.0075, wet_iron, "Bent bar" if near else "Balcony bar", res=2)
for x in np.arange(QX0 + 0.12, QX1 - 0.03, 0.11):
    for y in (QY0, QY1):
        tube([(x, y, QZ), (x, y, RT)], 0.0075, wet_iron, "Balcony bar", res=1)
for x, y in ((QX0, QY0), (QX0, QY1), (QX1 + 0.0 - 0.03, QY0), (QX1 - 0.03, QY1)):
    box(x, y, QZ - 0.06, 0.042, 0.042, 1.075, wet_iron, 0.004, "Balcony post")
# where it gave: paint gone, orange already, and bright metal in the middle of it
for lo_, hi_, a_, w_, r, m_, sd in ((8.45, 8.95, 78, 118, 0.0202, fresh, 1), (8.585, 8.80, 92, 44, 0.0206, bare, 2), (8.63, 8.73, 48, 20, 0.0206, bare, 5)):
    q_ = random.Random(sd)
    n_, k_ = 46, 12
    v = []
    for i in range(n_ + 1):                              # a torn outline, coming to nothing at both ends
        t = i / n_
        y = lo_ + (hi_ - lo_) * t
        half = w_ / 2 * math.sin(PI * t) ** 0.6 * (0.80 + 0.2 * math.sin(i * 0.9 + sd))
        up, dn = half * q_.uniform(0.62, 1.12), half * q_.uniform(0.62, 1.12)
        for k in range(k_ + 1):
            a = math.radians(a_ + (up + dn) * k / k_ - dn + 7 * math.sin(t * 5 + sd))
            v.append((QX0 - push(y) + r * math.cos(a), y, RT - sag(y) + r * math.sin(a)))
    mesh(v, [(i * (k_ + 1) + k, i * (k_ + 1) + k + 1, (i + 1) * (k_ + 1) + k + 1, (i + 1) * (k_ + 1) + k) for i in range(n_) for k in range(k_)], m_, "Scrape", 180)
soup([ball((QX0 - push(y) + rng.uniform(-0.012, 0.012), y, RT - sag(y) - 0.0215), rng.uniform(0.0035, 0.0055), 4, 6, 1.35) for y in np.arange(QY0 + 0.05, QY1, 0.031) if rng.random() < 0.72], drop_, "Hanging drops")
use("rail", (QX0 - 0.05, BEND, RT - 0.08), (0.4, 0.8, 0.5), "Bent rail", 1.7)
# a tail of awning rope, cut through and swinging
kx, ky = QX0, 9.35
for i in range(4):
    tube([(kx + 0.027 * math.cos(a), ky - 0.024 + i * 0.0145 + 0.003 * math.sin(a), RT + 0.027 * math.sin(a)) for a in np.linspace(0, 2 * PI, 16, endpoint=False)], 0.0072, hemp, "Rope turn", True, res=2)
rope = [(kx - 0.027, ky - 0.02, RT), (kx - 0.040, ky - 0.01, RT - 0.10), (kx - 0.036, ky + 0.01, RT - 0.55), (kx - 0.050, ky + 0.03, RT - 1.15), (kx - 0.030, ky + 0.045, RT - 1.72)]
curve(rope, 0.0075, hemp, "Rope end", 2, 10)
for k in range(9):
    a = k * 0.7
    curve([(kx - 0.030, ky + 0.045, RT - 1.70), (kx - 0.030 + 0.012 * math.cos(a), ky + 0.045 + 0.012 * math.sin(a), RT - 1.75), (kx - 0.030 + 0.026 * math.cos(a), ky + 0.045 + 0.026 * math.sin(a), RT - 1.78 - 0.01 * (k % 3))], 0.0018, hemp, "Frayed end", 1, 4)
use("rope", (kx, ky, RT - 0.02), (0.24, 0.24, 0.3), "Cut rope", 1.5)
# the hoist beam that nobody paid to take down
bar((XW, 9.0, 10.05), (-10.6, 9.0, 10.05), 0.10, 0.014, wet_iron, 0.002, "Hoist flange")
bar((XW, 9.0, 9.89), (-10.6, 9.0, 9.89), 0.10, 0.014, wet_iron, 0.002, "Hoist flange")
bar((XW, 9.0, 9.97), (-10.6, 9.0, 9.97), 0.012, 0.15, wet_iron, 0, "Hoist web")
lathe([(0.0001, -0.022), (0.075, -0.022), (0.078, -0.016), (0.060, 0), (0.078, 0.016), (0.075, 0.022), (0.0001, 0.022)], wet_iron, "Hoist wheel", 28, loc=(-10.25, 9.0, 9.76), rot=(PI / 2, 0, 0))
for q in (-1, 1):
    bar((-10.25, 9.0 + q * 0.032, 9.89), (-10.25, 9.0 + q * 0.032, 9.74), 0.05, 0.008, wet_iron, 0.001, "Hoist cheek", PI / 2)
tube([(-10.25 + 0.018 * math.cos(a) + 0.0, 9.0, 9.655 + 0.026 * math.sin(a)) for a in np.linspace(-2.6, 1.7, 14)], 0.007, wet_iron, "Hoist hook", res=3)
caged(XW, 9.72, FL + 1.98, (-1, 0), 0)

# ================================================================ WHAT YOU SEE FROM UP HERE (each hidden when its own zone is loaded)
def glimpse_alley():
    quad([(-13, -2, 0.10), (XW, -2, 0.10), (XW, 26, 0.10), (-13, 26, 0.10)], wet_roof, "Alley ground")
    cut_wall("x", -13.0, -0.4, 19.0, 0.10, 6.0, wet_brick, (), 1, "Alley far wall")
    # the awning, striped, and the hole through it
    fr = lambda x: 3.40 + (x + 11.0) / 2.5 * 0.55
    w = 4.5 / 22
    for i in range(22):
        y0_, y1_ = 6.5 + i * w, 6.5 + (i + 1) * w
        m_ = canvas_r if i % 2 else canvas_c
        ymid = (y0_ + y1_) / 2
        if 8.0 < ymid < 9.5:                              # torn: a stub at the wall, a flap hanging from the bar
            cut_ = -9.0 - 0.35 * abs(math.sin(i * 2.3))
            mesh([(cut_, y0_, fr(cut_) - 0.05), (cut_ + 0.12, y1_, fr(cut_) - 0.02), (-8.5, y1_, 3.95), (-8.5, y0_, 3.95)], [(0, 1, 2, 3)], m_, "Torn awning")
            L = 0.5 + 0.5 * abs(math.sin(i * 1.7))
            mesh([(-10.95, y0_, 3.41), (-10.95, y1_, 3.41), (-10.80 + 0.1 * math.sin(i), y1_ - 0.04, 3.41 - L * 0.5), (-10.72, y0_ + 0.03, 3.41 - L * 0.55), (-10.85, y0_ + 0.06, 3.41 - L), (-10.88, y1_ - 0.07, 3.41 - L * 0.92)], [(0, 1, 2, 3), (3, 2, 5, 4)], m_, "Torn awning")
        else:
            v, f = [], []
            for j in range(6):
                x = -11.0 + 2.5 * j / 5
                s_ = 0.07 * math.sin(j / 5 * PI)
                v += [(x, y0_, fr(x) - s_), (x, y1_, fr(x) - s_)]
            mesh(v, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(5)] + [], m_, "Awning", 180)
            mesh([(-11.0, y0_, 3.40), (-11.0, y1_, 3.40), (-11.0, y1_, 3.22), (-11.0, (y0_ + y1_) / 2, 3.16), (-11.0, y0_, 3.22)], [(0, 1, 2, 3, 4)], m_, "Awning edge")
    rod((-11.0, 6.5, 3.41), (-11.0, 8.05, 3.41), 0.02, wet_iron, "Awning bar", 6)
    rod((-11.0, 9.45, 3.41), (-11.0, 11.0, 3.41), 0.02, wet_iron, "Awning bar", 6)
    rod((-11.0, 9.42, 3.38), (-11.9, 8.9, 0.14), 0.02, wet_iron, "Fallen pole", 6)
    for y in (6.55, 10.95):
        rod((-8.5, y, 3.93), (-11.0, y, 3.41), 0.018, wet_iron, "Awning arm", 6)
        rod((-8.5, y, 3.0), (-10.9, y, 3.40), 0.014, wet_iron, "Awning stay", 6)
    # tape across the alley, bins, a gutter that runs
    for y, z_a, z_b in ((6.0, 1.05, 1.12), (12.2, 1.1, 1.0)):
        printed([(-13 + 4.5 * t, y + 0.05 * math.sin(t * 9), z_a + (z_b - z_a) * t - 0.16 * math.sin(t * PI)) for t in np.linspace(0, 1, 14)], (0, 0.45, 1), "police", 0.11, "Alley tape")
    for x, y, h in ((-12.55, 13.6, 1.1), (-12.5, 14.5, 1.1), (-8.9, 14.2, 0.9)):
        box(x, y, 0.1, 0.62, 0.7, h, wet_iron, 0.04, "Bin", 3)
        box(x, y, 0.1 + h, 0.68, 0.76, 0.06, wet_iron, 0.02, "Bin lid", 3)
    bar((-10.8, -2, 0.103), (-10.8, 26, 0.103), 0.18, 0.004, drop_, 0, "Gutter")
    lathe([(0.0001, 0.05), (0.10, 0.045), (0.16, 0.0), (0.15, -0.01), (0.0001, -0.02)], town_w, "Alley lamp", 20, loc=(-12.80, 11.6, 4.55))
    bar((-13, 11.6, 4.66), (-12.75, 11.6, 4.66), 0.03, 0.03, wet_iron, 0, "Alley lamp arm")


old = set(C.scene.objects)
e = group(glimpse_alley, "Alley from above")
node("glimpse.alley", [e])
al = light("spot", (-12.80, 11.6, 4.50), 2100, 260, "night", 0.12, aim=(-11.6, 9.4, 0.1), angle=125, blend=0.8)

# roofs, the harbour, the ferry, the hill
def roof(x0, x1, y0, y1, z, ridge, along="y", m=wet_roof):
    if along == "y":
        v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), ((x0 + x1) / 2, y0, z + ridge), ((x0 + x1) / 2, y1, z + ridge)]
        f = [(0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (2, 3, 5)]
    else:
        v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, (y0 + y1) / 2, z + ridge), (x1, (y0 + y1) / 2, z + ridge)]
        f = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)]
    mesh(v, f, m, "Roof")
    cut_wall("x", x1, y0, y1, z - 6, z, wet_brick, (), 1, "House front")


def windows(x, spots, m, w=0.8, h=1.1):
    soup([([(x, y - w / 2, z), (x, y + w / 2, z), (x, y + w / 2, z + h), (x, y - w / 2, z + h)], [(0, 1, 2, 3)]) for y, z in spots], m, "Lit windows")


r_ = random.Random(5)
quad([(-24, -0.4, 5.62), (-13, -0.4, 5.62), (-13, 19, 5.62), (-24, 19, 5.62)], wet_roof, "Low roof")
for a, b in (((-13.12, -0.4), (-13.12, 19)), ((-24, -0.4), (-24, 19)), ((-24, 18.9), (-13, 18.9)), ((-24, -0.3), (-13, -0.3))):
    bar((*a, 5.82), (*b, 5.82), 0.24, 0.42, wet_brick, 0, "Parapet")
    bar((*a, 6.04), (*b, 6.04), 0.32, 0.06, conc, 0.01, "Parapet cap")
for i in range(4):                                       # a skylight somebody left a lamp under
    y = 12.2 + i * 0.9
    bar((-18.2, y, 6.0), (-16.6, y, 6.55), 0.05, 0.05, wet_iron, 0, "Skylight bar")
mesh([(-18.2, 12.2, 6.0), (-16.6, 12.2, 6.55), (-16.6, 14.9, 6.55), (-18.2, 14.9, 6.0)], [(0, 1, 2, 3)], glow("Skylight", (1.0, 0.55, 0.22), 0.10, "night"), "Skylight")
for x, y, h in ((-15.2, 4.2, 1.3), (-20.5, 9.5, 1.7), (-22.6, 2.4, 1.2)):
    box(x, y, 5.6, 0.75, 0.55, h, wet_brick, 0.01, "Chimney")
    for q in (-0.18, 0.18):
        lathe([(0.10, 0), (0.085, 0.32), (0.10, 0.36)], conc, "Chimney pot", 10, loc=(x + q, y, 5.6 + h))
cut_wall("y", 19.0, -24, -13.4, 0.1, 12.0, wet_brick, (), -1, "Tall block")
cut_wall("x", -13.4, 19, 34, 0.1, 12.0, wet_brick, (), 1, "Tall block")
panel(-14.2, 18.985, 9.0, 0.9, 1.3, glow("Neighbour's window", (1.0, 0.52, 0.18), 0.9, "night"), "-y", "Neighbour's window")
for k, (x, z) in enumerate(((-15.9, 9.0), (-17.9, 9.0), (-19.9, 9.0), (-21.9, 9.0), (-15.9, 6.4), (-17.9, 6.4), (-19.9, 6.4), (-21.9, 6.4), (-14.2, 6.4))):
    panel(x, 18.985, z, 0.9, 1.3, water, "-y", "Dark window")
    box(x, 18.95, z - 0.12, 1.12, 0.14, 0.12, conc, 0, "Window sill")
    box(x, 18.98, z + 1.3, 1.12, 0.06, 0.20, conc, 0, "Window head")
    box(x, 18.975, z, 0.045, 0.03, 1.3, conc, 0, "Window bar")
    box(x, 18.975, z + 0.68, 0.9, 0.03, 0.045, conc, 0, "Window bar")
box(-18.7, 18.96, 11.85, 10.6, 0.22, 0.22, conc, 0, "Block coping")
rod((-13.75, 18.93, 5.6), (-13.75, 18.93, 11.9), 0.055, wet_iron, "Downpipe", 8)
for q in (0,):
    box(-14.2, 18.97, 9.0, 0.05, 0.03, 1.3, wet_iron, 0, "Neighbour's bar")
    box(-14.2, 18.97, 9.68, 0.9, 0.03, 0.05, wet_iron, 0, "Neighbour's bar")
for i in range(26):                                      # the town going down to the water
    row = i % 5
    x1 = -29 - row * 11 - r_.uniform(0, 4)
    y0 = -46 + (i // 5) * 19 + r_.uniform(-5, 5) + row * 3
    if y0 < 24 and y0 + 9 > 10 and row < 2:
        continue                                         # a gap where the water shows
    d, w, z = r_.uniform(7, 10), r_.uniform(7, 12), 4.2 - row * 1.5 + r_.uniform(-0.8, 0.8)
    roof(x1 - d, x1, y0, y0 + w, z, r_.uniform(1.6, 3.0), "y" if r_.random() < 0.6 else "x")
    windows(x1 + 0.04, [(y0 + 1.4 + k * 2.1, z - 1.9) for k in range(int(w / 2.2)) if r_.random() < 0.34], town_w)
quad([(-700, -420, -6), (-78, -420, -6), (-78, 420, -6), (-700, 420, -6)], water, "Harbour")
for (d0, m_, base, s) in ((-560, haze_far, 26, 3), (-330, haze_near, 9, 8)):
    ys_ = np.linspace(-520, 520, 60)
    top_ = [base * (0.55 + 0.45 * math.sin(y * 0.0075 + s)) + base * 0.22 * math.sin(y * 0.031 + s * 2) + base * 0.08 * math.sin(y * 0.11) for y in ys_]
    if m_ is haze_near:
        top_ = [t * min(1, max(0, (abs(y - 30) - 90) / 120)) for t, y in zip(top_, ys_)]
    v = [(d0, y, -6) for y in ys_] + [(d0, y, max(-5.9, t)) for y, t in zip(ys_, top_)]
    mesh(v, [(i, i + 1, 61 + i, 60 + i) for i in range(59)], m_, "Headland")
specks, cold = [], []
for k in range(330):
    far = r_.random() < 0.5
    x = -555 if far else -325
    y = r_.uniform(-420, 420)
    if not far and abs(y - 30) < 130:
        continue
    z = -5 + abs(r_.gauss(0, 1)) * (11 if far else 5)
    s = (0.55 if far else 0.36) * r_.uniform(0.6, 1.5)
    (specks if r_.random() < 0.78 else cold).append(([(x, y - s, z), (x, y + s, z), (x, y + s, z + 1.6 * s), (x, y - s, z + 1.6 * s)], [(0, 1, 2, 3)]))
for k in range(26):                                      # lamps along the front, and their long reflections
    y = -190 + k * 15 + r_.uniform(-3, 3)
    for z, h, w in ((-3.2, 0.7, 0.35),):
        specks.append(([(-79, y - w, z), (-79, y + w, z), (-79, y + w, z + h), (-79, y - w, z + h)], [(0, 1, 2, 3)]))
fx_, fy_ = -205, 34                                      # the ferry, late
for j in range(2):
    for k in range(15 - 4 * j):
        y = fy_ - 12 + j * 3 + k * 1.75
        specks.append(([(fx_, y, -3.2 + j * 2.4), (fx_, y + 1.0, -3.2 + j * 2.4), (fx_, y + 1.0, -2.1 + j * 2.4), (fx_, y, -2.1 + j * 2.4)], [(0, 1, 2, 3)]))
box(fx_ - 4, fy_, -5.9, 7, 32, 2.0, haze_near, 0, "Ferry")
soup(specks, town_w, "Town lights")
soup(cold, town_c, "Harbour lights")


def far_folds(x0, x1, y, z0, z1, d, n, name):
    m = n * 8
    x = np.linspace(x0, x1, m + 1)
    w = [y + d * math.sin(i / 8 * 2 * PI + 0.7 * math.sin(i * 0.31)) for i in range(m + 1)]
    v = [(a, b, z0) for a, b in zip(x, w)] + [(a, b, z1) for a, b in zip(x, w)]
    mesh(v, [(i, i + 1, m + 2 + i, m + 1 + i) for i in range(m)], velvet, name, 180)


def glimpse_house():
    """Seats and a white screen, seen through old glass."""
    fz_ = lambda y: 0.16 if y < 15 else 0.16 - 1.46 * (y - 15) / 19
    quad([(-9, 12.8, 0.16), (9, 12.8, 0.16), (9, 15, 0.16), (-9, 15, 0.16)], carpet, "House floor")
    quad([(-9, 15, 0.16), (9, 15, 0.16), (9, 38, -1.45), (-9, 38, -1.45)], carpet, "House floor")
    quad([(-9, 12.8, 9), (-9, 38, 9), (9, 38, 9), (9, 12.8, 9)], soffit, "House ceiling")
    for s in (-1, 1):
        cut_wall("x", s * 9, 12.8, 38, -1.5, 9, walnut, (), -s, "House side")
        for y in (17, 22.5, 28):
            box(s * 8.94, y, 2.6, 0.10, 0.22, 0.50, house_lamp, 0.01, "House sconce")
            box(s * 8.96, y, 2.5, 0.14, 0.30, 0.10, gilt, 0.01, "House sconce")
    cut_wall("y", 38, -9, 9, -1.5, 9, black_wall, (), -1, "House end")
    panel(0, 37.0, 1.9, 8.6, 4.5, screen_lit, "-y", "House screen")
    for s in (-1, 1):
        far_folds(s * 4.5, s * 8.6, 36.7, -0.2, 7.4, 0.16, 9, "House curtain")
    far_folds(-8.6, 8.6, 36.6, 6.6, 8.4, 0.14, 20, "House pelmet")
    v, f = [], []
    for j in range(18):
        y = 15.6 + j * 0.98
        for i in range(26):
            x = -7.1 + i * 0.545 + (0.27 if j % 2 else 0)
            if abs(abs(x) - 2.6) < 0.62 or x > 7.3:
                continue
            z = fz_(y)
            n = len(v)
            for q, (dz, hw, dy) in enumerate(((0.55, 0.24, 0.0), (0.82, 0.24, -0.05), (0.92, 0.16, -0.06))):
                v += [(x - hw, y + dy, z + dz), (x + hw, y + dy, z + dz), (x + hw, y + dy + 0.09, z + dz), (x - hw, y + dy + 0.09, z + dz)]
            f += [(n + 4 * q + k, n + 4 * q + (k + 1) % 4, n + 4 * q + 4 + (k + 1) % 4, n + 4 * q + 4 + k) for q in range(2) for k in range(4)] + [(n + 8, n + 9, n + 10, n + 11)]
    mesh(v, f, seat_cloth, "House seats", 60)


e = group(glimpse_house, "House from above")
node("glimpse.house", [e])
light("area", (0, 36.8, 4.1), (0.88, 0.95, 1.0), 420, "beam", 8.4, aim=(0, 20, 1.0), size_y=4.4)
for s in (-1, 1):
    for y in (17, 22.5, 28):
        light("point", (s * 8.6, y, 3.0), 2200, 34, "lit", 0.1)

# ================================================================ LIGHT FROM OUTSIDE
sky((0.050, 0.075, 0.115), 0.20)
light("area", (-13.5, 8.9, 13.0), (0.46, 0.62, 1.0), 900, "night", 5.0, aim=(-9.3, 8.9, QZ), size_y=9.0)      # the low cloud, lit by the town
light("area", (6.55, 8.55, TOP + 0.33), (0.50, 0.68, 1.0), 34, "night", 1.1, aim=(6.6, 8.5, 0), size_y=1.5)
light("area", (-1.25, 11.75, TOP - 0.25), (0.62, 0.76, 1.0), 5.0, "night", 1.9, aim=(-1.25, 12.4, FL + 0.7), size_y=0.3)      # the wall behind the machines, so their outlines hold
light("area", (-5.9, 11.75, TOP - 0.25), (0.62, 0.76, 1.0), 3.0, "night", 1.6, aim=(-5.9, 12.4, FL + 0.7), size_y=0.3)
# the white screen, coming back through the glass
light("area", (1.27, BY1 + 0.08, 8.67), (0.80, 0.90, 1.0), 30, "night", 1.25, aim=(0.2, 8.0, FL + 0.3), size_y=0.58)
light("area", (P1, BY1 + 0.02, 8.64), (0.80, 0.90, 1.0), 22, "night", 0.32, aim=(-0.3, 9.2, 8.2), size_y=0.30)
light("area", (-4.70, BY1 + 0.02, 8.61), (0.80, 0.90, 1.0), 55, "night", 0.46, aim=(-4.1, 8.4, FL), size_y=0.46)
light("area", (EX + 0.9, 10.5, 6.6), (0.50, 0.68, 1.0), 1500, "night", 0.9, aim=(6.0, 10.35, 3.2), size_y=2.4)
light("area", (-9.6, 10.64, 10.3), (0.48, 0.66, 1.0), 700, "night", 1.1, aim=(-5.9, 9.9, 7.7), size_y=1.3)
light("area", (-9.4, 8.9, 9.95), (0.48, 0.66, 1.0), 95, "night", 0.5, aim=(-7.6, 8.88, 8.3), size_y=0.4)
light("sun", (-20, 0, 30), (0.42, 0.58, 1.0), 0.085, "night", 0.35, aim=(-9.0, 9.4, 6.0))

# ================================================================ WHERE YOU CAN WALK, AND HOW IT IS MIRRORED
walk("ground", [(WX, SY - 0.1, G0), (EX, SY - 0.1, G0), (EX, YA, G0), (WR, YA, G0), (WR, NY, G0), (WX, NY, G0)], "pavement")
walk("flight1", [(EL, YA, G0), (EX, YA, G0), (EX, YB, F1), (EL, YB, F1)], "pavement")
walk("landing1", [(WX, YB, F1), (EX, YB, F1), (EX, NY, F1), (WX, NY, F1)], "pavement")
walk("flight2", [(WX, YA, F2), (WR, YA, F2), (WR, YB, F1), (WX, YB, F1)], "pavement")
walk("landing2", [(WX, SY, F2), (EX, SY, F2), (EX, YA, F2), (WX, YA, F2)], "pavement")
walk("flight3", [(EL, YA, F2), (EX, YA, F2), (EX, YB, FL), (EL, YB, FL)], "pavement")
walk("landing3", [(WX, YB, FL), (EX, YB, FL), (EX, NY, FL), (WX, NY, FL)], "pavement")
walk("gallery", [(WX, SY, FL), (WR - 0.05, SY, FL), (WR - 0.05, YB, FL), (WX, YB, FL)], "pavement")
walk("passage", [(BX1 - 0.02, SY, FL), (WX, SY, FL), (WX, PY1, FL), (BX1 - 0.02, PY1, FL)], "pavement")
walk("booth", [(BX0 - 0.02, BY0, FL), (BX1, BY0, FL), (BX1, BY1, FL), (BX0 - 0.02, BY1, FL)], "boards")
walk("balcony", [(QX0, QY0, QZ), (BX0, QY0, QZ), (BX0, QY1, QZ), (QX0, QY1, QZ)], "metal", True)
spot("stairs", (6.5, 6.6, G0), (7.2, 10.5, 2.6))
spot("landing", (5.85, 6.78, FL), (3.0, 6.7, 8.8))
spot("booth", (1.35, 6.75, FL), (-0.6, 11.2, 8.9))
spot("desk", (-7.0, 9.95, FL), (-7.8, 9.95, 8.4))
spot("balcony", (-9.55, 8.9, QZ), (-11.0, 8.75, 6.0))
probe((6.6, 6.7, G0 + 1.5), (WX, SY, G0), (EX, YA + 1.5, F2))
probe((6.6, 10.5, F1 + 1.5), (WX, 8.5, F1), (EX, NY, FL))
probe((0.9, 9.4, FL + 1.4), (-1.8, BY0, FL), (BX1, BY1, TOP))
probe((-6.0, 9.0, FL + 1.4), (BX0, BY0, FL), (-1.8, BY1, TOP))

# ================================================================ PICTURES FOR CHECKING
E15 = 1.6
shot("stairs_up", (6.35, 6.45, G0 + E15), (7.0, 10.6, F1 + 1.25), 19, res=(9, 12))
shot("stairs_down", (6.22, 7.55, FL + E15 + 0.02), (6.78, 9.35, 4.6), 17, res=(9, 12))
shot("landing", (5.85, 6.78, FL + E15), (3.0, 6.7, FL + 1.2), 20)
shot("passage", (5.2, 6.55, FL + E15), (2.0, 6.8, FL + 1.15), 20)
shot("ladder", (-1.9, 8.0, FL + 1.55), (-3.4, 5.6, FL + 0.95), 28)
shot("ladder2", (-3.3, 7.3, FL + 1.5), (-3.42, 5.6, FL + 0.9), 28)
shot("booth", (1.62, 6.62, FL + E15), (-1.6, 11.6, FL + 1.12), 17)
shot("painting", (1.18, 9.75, FL + 1.38), (0.62, 12.4, FL + 1.05), 24, res=(2, 3))
shot("machine", (1.62, 10.05, FL + 1.62), (-0.10, 11.15, FL + 1.12), 18, res=(3, 4))
shot("projector", (1.10, 10.35, FL + 1.52), (-0.05, 11.20, FL + 1.20), 26)
shot("gate", (0.52, 11.12, FL + 1.38), (0.0, 11.42, FL + 1.18), 32, fstop=8)
shot("bench", (0.62, 9.15, FL + 1.58), (1.80, 9.85, FL + 1.05), 21)
shot("recorder", (1.02, 8.28, BT + 0.44), (1.50, 8.37, BT + 0.02), 35)
shot("cork", (0.85, 8.1, FL + 1.6), (2.0, 8.2, FL + 1.55), 28)
shot("chair", (0.25, 10.45, FL + 1.35), (0.95, 11.5, FL + 0.62), 30)
shot("counter", (1.25, 11.35, FL + 1.35), (1.5, 12.2, FL + 0.78), 30)
shot("desk", (-6.45, 8.9, FL + E15), (-8.25, 9.85, FL + 0.95), 20)
shot("phone", (-7.55, 9.62, FL + 1.18), (-7.82, 9.95, DZ), 35)
shot("jamb", (-7.52, 8.30, FL + 1.40), (-8.2, 8.42, FL + 1.18), 28)
shot("west", (-1.6, 8.2, FL + E15), (-8.2, 9.2, FL + 1.1), 20)
shot("back", (-3.9, 10.6, FL + E15), (-4.9, 5.6, FL + 1.0), 18)
shot("balcony", (-9.72, 9.02, QZ + E15), (-10.75, 8.62, 6.6), 18, res=(9, 12))
shot("balcony_out", (-8.75, 8.9, QZ + E15), (-20, 12.0, QZ + 0.55), 20)
shot("rail", (-9.72, 8.95, QZ + 1.45), (-10.38, 8.70, RT - 0.06), 32)
shot("switches", (SWX + 0.25, BY1 - 1.15, FL + 1.55), (SWX, BY1, FL + 1.42), 32)
shot("drawers", (-6.75, 9.35, FL + 1.25), (-7.6, 9.95, FL + 0.45), 32)
shot("dark", (1.62, 6.62, FL + E15), (-1.6, 11.6, FL + 1.12), 17, layers={"lit": 0})
shot("dead", (1.62, 6.62, FL + E15), (-1.6, 11.6, FL + 1.12), 17, layers={"lit": 0, "beam": 0})
shot("dark_stairs", (6.35, 6.45, G0 + E15), (7.0, 10.6, F1 + 1.25), 19, layers={"lit": 0}, res=(9, 12))
shot("dark_west", (-1.6, 8.2, FL + E15), (-8.2, 9.2, FL + 1.1), 20, layers={"lit": 0})

# Two things the game draws itself (light in the dust, rain) are put in for these pictures only, after the scene is saved.
_develop = lib.develop


def develop(path, *a, **k):
    if "Preview beam" not in bpy.data.objects:
        g = Graph("Preview beam")
        x, y, z = g.split(g.node("TexCoord").outputs["Object"])
        d = g.m("SQRT", g.add(g.mul(x, x), g.mul(z, z)))
        R = g.add(0.030, g.mul(y, 0.118))
        core = g.m("POWER", g.m("MAXIMUM", g.sub(1.0, g.m("DIVIDE", d, R)), 0.0), 0.7)
        fall = g.m("DIVIDE", 0.055, g.add(0.05, y))
        dust = g.fit(g.noise(9, 5, 0.6, g.stretch((1, 0.6, 1))), 0.2, 0.8, 0.6, 1.25)
        vol = g.node("Emission", {0: (0.86, 0.93, 1.0), 1: g.mul(g.mul(core, fall), g.mul(dust, 4.0))}, name="Beam").outputs[0]
        g.t.links.new(vol, g.out.inputs["Volume"])
        L = 9.0
        o = lathe([(0.0001, 0), (0.030, 0), (0.030 + L * 0.118, L), (0.0001, L)], g.mat, "Preview beam", 40, 180, rot=(0, 0, 0))
        for v in o.data.vertices:
            v.co = (v.co.x, v.co.z, -v.co.y)
        o.matrix_world = HEAD @ Matrix.Translation((0, 0.292, 0))
        r2 = random.Random(8)
        drops = [streak((r2.uniform(-16, -8.6), r2.uniform(2, 17), r2.uniform(0.2, 12)), r2.uniform(0.22, 0.42), 0.0011, (0.06, 0.03)) for _ in range(9000)]
        drops += [streak((r2.uniform(8.15, 9.6), r2.uniform(9.6, 11.4), r2.uniform(3, 7.5)), r2.uniform(0.2, 0.36), 0.0010) for _ in range(900)]
        soup(drops, lib.lamp("Preview rain", (0.55, 0.70, 1.0), 0.16), "Preview rain")
    on = True
    lay = next((q["layers"] for n_, q in shots_().items() if path.endswith("/" + n_ + ".png")), {})
    bpy.data.objects["Preview beam"].hide_render = lay.get("beam", 1) == 0
    _develop(path, *a, **k)


def shots_():
    import kit
    return kit._shots


lib.develop = develop
C.view_layer.update()
tri = 0
for o in C.scene.objects:                                # lamps are not things to look at
    if o.type == "LIGHT":
        o.visible_camera = False
finish()
print("MATERIALS USED", len({m.name for o in C.scene.objects if o.type == "MESH" for m in o.data.materials}), flush=True)
print("TRIANGLES", sum(max(0, len(p.vertices) - 2) for o in C.scene.objects if o.type == "MESH" and not o.name.startswith("Preview") for p in o.data.polygons), flush=True)
