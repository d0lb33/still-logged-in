"""Maya's kitchen, eleven at night. x 0..5.2, y 0..4.4, floor 0, ceiling 2.7. The sink window is in the +y wall, the way out in the +x wall.

Interiors behind closed doors carry a node of their own, so the baker keeps faces nobody can see until a door opens.
PART=cat,phone,... builds only those pieces while trying things."""
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403
import kit  # noqa: E402
from deco import drape, quad  # noqa: E402
import _kitchen_cat as cat  # noqa: E402

zone("kitchen", layers=("night", "lit", "film"), exposure=0.72, kelvin_=3900, air=(0.010, 0.010, 0.012), haze=0.002)
rng = random.Random(1108)
W, D, H = 5.2, 4.4, 2.7
TOP = 0.905                                       # worktop
ONLY = [p for p in os.environ.get("PART", "").split(",") if p]
part = lambda n: not ONLY or n in ONLY  # noqa: E731
PAPERS, TINS = (json.loads((ART / f"kitchen_{n}.json").read_text()) for n in ("papers", "tins"))

# ---------------------------------------------------------------- surfaces
wallp = mat("Kitchen plaster", "painted_plaster_wall", 2.2, (0.44, 0.40, 0.31), (0.55, 0.9), normal=0.8, dirt=0.5, stain=0.26, stain_scale=0.8)
ceil = mat("Kitchen ceiling", "painted_plaster_wall", 2.6, (0.46, 0.43, 0.35), (0.7, 1.0), normal=0.6, dirt=0.45, stain=0.34, stain_scale=0.7)
boards = mat("Matchboard", None, 1, (0.125, 0.165, 0.140), 0.42, coat=0.15, dirt=0.65, wear=0.7, low=0.4, stain=0.2, stain_scale=2)
paint = mat("Cupboard paint", None, 1, (0.175, 0.230, 0.200), 0.36, coat=0.25, dirt=0.6, wear=0.7, low=0.4, stain=0.16, stain_scale=2.5)
tiles = mat("Wall tiles", "own_kitchen_tile", 0.8, (0.115, 0.185, 0.165), (0.06, 0.9), normal=0.9, coat=0.4, dirt=0.5, stain=0.15)
stone = mat("Worktop", "own_kitchen_counter", 1.25, (0.215, 0.180, 0.105), (0.16, 0.62), normal=0.7, coat=0.12, dirt=0.5, stain=0.16, stain_scale=3)
floor = mat("Kitchen floor", "floor_tiles_06", 1.24, (0.20, 0.17, 0.135), (0.10, 0.62), normal=0.7, coat=0.2, mirror=0.35, dirt=0.55, low=0.0, stain=0.28, stain_scale=1.4)
dark = mat("Window wood", "walnut_veneer", 1.1, (0.050, 0.026, 0.015), (0.2, 0.55), normal=0.5, coat=0.4, grain=True, dirt=0.4, wear=0.9, stain=0.2)
oak = mat("Table wood", "wood_table_worn", 1.0, (0.150, 0.066, 0.028), (0.14, 0.5), normal=0.8, coat=0.45, dirt=0.4, wear=0.4, stain=0.2, stain_scale=3)
chairw = mat("Chair wood", "walnut_veneer", 0.9, (0.105, 0.046, 0.021), (0.2, 0.5), normal=0.5, coat=0.4, grain=True, dirt=0.4, wear=0.9)
pale = mat("Beech", "kitchen_wood", 0.7, (0.36, 0.22, 0.105), (0.4, 0.75), normal=0.6, grain=True, dirt=0.4, wear=0.2, stain=0.25, stain_scale=9)
silver = mat("Spoon silver", None, 1, (0.80, 0.78, 0.73), 0.44, metal=0.85, dirt=0.4, wear=0.2, stain=0.35, stain_scale=30)
brass = mat("Brass", None, 1, (0.78, 0.46, 0.16), 0.22, metal=1.0, dirt=0.5, wear=0.25, stain=0.42, stain_scale=9)
steel = mat("Steel", None, 1, (0.62, 0.61, 0.58), 0.30, metal=1.0, dirt=0.35, stain=0.25, stain_scale=14)
iron = mat("Iron", None, 1, (0.040, 0.036, 0.033), 0.5, metal=0.6, dirt=0.4, wear=1.4, stain=0.4, stain_scale=18)
enamel = mat("Enamel", None, 1, (0.56, 0.52, 0.42), 0.16, coat=0.7, dirt=0.55, wear=0.0, low=0.25, stain=0.12, stain_scale=3)
black = mat("Black plastic", None, 1, (0.016, 0.016, 0.017), 0.38, dirt=0.3, stain=0.2, stain_scale=9)
cream = mat("Cream glaze", None, 1, (0.60, 0.53, 0.40), 0.14, coat=0.7, dirt=0.4, stain=0.12, stain_scale=8)
blue = mat("Blue glaze", None, 1, (0.022, 0.060, 0.120), 0.12, coat=0.9, dirt=0.4, wear=1.3, stain=0.5, stain_scale=22)
clay = mat("Terracotta", None, 1, (0.33, 0.125, 0.055), 0.85, dirt=0.4, wear=0.3, stain=0.35, stain_scale=11)
soil = mat("Soil", None, 1, (0.020, 0.013, 0.009), 0.95, stain=0.5, stain_scale=40)
leaf = mat("Leaf", None, 1, (0.038, 0.115, 0.022), 0.38, coat=0.25, dirt=0.4, stain=0.4, stain_scale=16)
paper = mat("Paper", None, 1, (0.66, 0.60, 0.48), 0.9, dirt=0.3, stain=0.12, stain_scale=6)
pages = mat("Pinned paper", image=ART / "kitchen_papers.png", rough=0.7, dirt=0.25, stain=0.08)
litho = mat("Printed tin", image=ART / "kitchen_tins.png", rough=0.30, coat=0.35, dirt=0.35, stain=0.1)
knitm = mat("Green knit", "own_kitchen_knit", 0.13, (0.032, 0.060, 0.018), 0.95, normal=1.0, sheen=0.35, dirt=0.6, stain=0.1)
oilskin = mat("Oilskin", None, 1, (0.40, 0.205, 0.028), 0.24, coat=0.75, dirt=0.55, stain=0.22, stain_scale=7)
linen = mat("Linen", "hessian_230", 0.16, (0.50, 0.44, 0.33), 0.95, normal=0.5, sheen=0.2, dirt=0.5, stain=0.12)
check = mat("Rust towel", "own_kitchen_knit", 0.045, (0.21, 0.046, 0.018), 0.95, normal=1.0, sheen=0.35, dirt=0.5, stain=0.12)
terry = mat("Cream towel", "own_kitchen_knit", 0.045, (0.48, 0.42, 0.32), 0.95, normal=1.0, sheen=0.35, dirt=0.5, stain=0.12)
canm = mat("Film can", None, 1, (0.30, 0.31, 0.31), 0.34, metal=1.0, dirt=0.5, wear=0.7, stain=0.5, stain_scale=9)
cloths = [mat("Book " + n, "hessian_230", 0.10, c, 0.8, normal=0.25, dirt=0.4, wear=0.7, stain=0.2, stain_scale=9) for n, c in (("oxblood", (0.105, 0.018, 0.014)), ("navy", (0.018, 0.035, 0.062)), ("moss", (0.045, 0.062, 0.028)), ("buff", (0.33, 0.24, 0.13)))]
hide = mat("Tag leather", "brown_leather", 0.12, (0.115, 0.026, 0.014), (0.25, 0.6), normal=0.8, coat=0.3, dirt=0.4, wear=1.2)
soup_m = mat("Soup", None, 1, (0.33, 0.225, 0.070), 0.12, coat=0.6, dirt=0.4, stain=0.45, stain_scale=45)
phone_edge = mat("Phone edge", None, 1, (0.32, 0.32, 0.32), 0.28, metal=1.0, dirt=0.3, wear=1.2, stain=0.3, stain_scale=30)
phone_black = mat("Phone glass", None, 1, (0.008, 0.008, 0.009), 0.05, coat=1.0, dirt=0.2, stain=0.15, stain_scale=20)
harbour = mat("Harbour", image=ART / "kitchen_harbour.png", rough=1.0, dirt=0, stain=0, emit=(0.75, "night"))
fur = mat("Olive skin", None, 1, (0.0180, 0.0160, 0.0150), 0.6, dirt=0.35, stain=0.2)
coat_ = mat("Olive coat", None, 1, (0.0250, 0.0225, 0.0210), 0.48, sheen=0.08, dirt=0.45, stain=0.3, stain_scale=30)
eyem = mat("Olive eyes", image=ART / "kitchen_eye.png", rough=0.06, coat=1.0, dirt=0.0, stain=0.0)
nosem = mat("Olive nose", None, 1, (0.018, 0.012, 0.011), 0.35, dirt=0.3, stain=0)
whisk = mat("Olive whiskers", None, 1, (0.16, 0.15, 0.14), 0.35, dirt=0, stain=0)
tapem = mat("Masking tape", image=ART / "kitchen_tape.png", rough=0.8, dirt=0.15, stain=0.05)
lidm = mat("Lid writing", image=ART / "kitchen_lid.png", rough=0.7, dirt=0.1, stain=0.05)
pane = glass("Window glass", dirt=0.22, rain=True)
clear = glass("Clear glass", (0.93, 0.96, 0.94), dirt=0.10)
frost = mat("Hall glass", image=ART / "kitchen_hall.png", rough=0.12, coat=0.6, dirt=0.1, stain=0.0, emit=(0.42, "night"))
bulb = glow("Lamp bulb", (1.0, 0.56, 0.20), 34.0, "lit")
fridge_bulb = glow("Fridge light", (1.0, 0.80, 0.52), 9.0, "lit")
pilot = glow("Pilot flame", (0.18, 0.42, 1.0), 6.0, "night")
screen = glow("Phone screen", (0.42, 0.55, 0.95), 0.75, "night", dynamic="phone")
film = glow("Birthday film", (1.0, 0.60, 0.26), 1.5, "film", dynamic="film")
beam = glow("Projector lens", (1.0, 0.80, 0.50), 30.0, "film")


# ---------------------------------------------------------------- tools
def small(*a, **k):
    k.setdefault("segments", 1)
    return box(*a, **k)


def M(x, y, z, rx=0.0, ry=0.0, rz=0.0):
    from mathutils import Euler
    return Matrix.Translation((x, y, z)) @ Euler((rx, ry, rz)).to_matrix().to_4x4()


def move(objects, m):
    C.view_layer.update()
    for o in objects:
        if o.parent is None:
            o.matrix_world = m @ o.matrix_world
    return objects


def uvs(o, uv):
    """Give a mesh its own UVs, one pair a corner, and keep them."""
    t = o.data.uv_layers.new(name="Tile")
    t.data.foreach_set("uv", [c for p in uv for c in p])
    o["own"] = True
    return o


def sheet(rect, w, h, m, name, at, nx=6, ny=2, bend=0.0, curl=0.0, back=True):
    """A piece of paper facing -y, centred. bend bows it side to side, curl lifts its lower edge."""
    x0, y0, x1, y1 = rect
    f = lambda u, v: (w * (u - 0.5), -bend * (1 - (2 * u - 1) ** 2) - curl * (1 - v) ** 2, h * (v - 0.5))
    v = [f(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    q = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    uv = [(x0 + (x1 - x0) * (k % (nx + 1)) / nx, y0 + (y1 - y0) * (k // (nx + 1)) / ny) for p in q for k in p]
    out = [uvs(mesh(v, q, m, name, smooth=60), uv)]
    if back:
        out.append(mesh([(a, b + 0.0004, c) for a, b, c in v], [p[::-1] for p in q], paper, name + " back", smooth=60))
    return move(out, at)


def wrap(rect, r, z0, z1, m, name, at, a0=0.0, a1=2 * math.pi, n=40, r1=None):
    """A printed band round a tin, reading left to right from outside."""
    x0, y0, x1, y1 = rect
    r1 = r if r1 is None else r1
    v = [(q * math.cos(a), q * math.sin(a), z) for q, z in ((r, z0), (r1, z1)) for a in np.linspace(a0, a1, n + 1)]
    f = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
    uv = [(x0 + (x1 - x0) * (k % (n + 1)) / n, y0 if k <= n else y1) for p in f for k in p]
    return move([uvs(mesh(v, f, m, name, smooth=180), uv)], at)[0]


def disc(rect, r, z, m, name, at, n=48):
    x0, y0, x1, y1 = rect
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    o = mesh([(r * math.cos(b), r * math.sin(b), z) for b in a], [tuple(range(n))], m, name)
    return move([uvs(o, [(x0 + (x1 - x0) * (0.5 + 0.5 * math.cos(b)), y0 + (y1 - y0) * (0.5 + 0.5 * math.sin(b))) for b in a])], at)[0]


def rod(a, b, profile, m, name, sides=14):
    """Something turned on a lathe, from a to b. profile: (0..1 along, radius)."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    o = lathe([(max(r, 0.0001), t * L) for t, r in profile], m, name, sides, 50)
    o.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
    return o


def curve(pts, r, m, name, res=3, closed=False, steps=6):
    """A smooth wire through points; r may vary along it."""
    rs = r if isinstance(r, (list, tuple)) else [r] * len(pts)
    p4 = [(*p, q) for p, q in zip(pts, rs)]
    if closed:
        p4 = [p4[-1]] + p4 + p4[:2]
        s = cat.spline(p4, steps)[steps:-steps]
    else:
        s = cat.spline(p4, steps)
    base = max(rs)
    o = tube([tuple(q[:3]) for q in s], base, m, name, closed=closed, res=res)
    for sp, q in zip(o.data.splines[0].points, s):
        sp.radius = q[3] / base
    return o


def loft(rings, m, name, caps=(True, True), smooth=40):
    """Skin over closed rings of equal length. Outside when rings run anticlockwise seen from the last one."""
    n = len(rings[0])
    v = [p for r in rings for p in r]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)]
    if caps[0]:
        f.append(tuple(range(n))[::-1])
    if caps[1]:
        f.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    return mesh(v, f, m, name, smooth=smooth)


def slab(w, h, r, n=6):
    """Rounded rectangle outline, anticlockwise, centred."""
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        out += [(cx + r * math.cos(math.radians(a0 + k * 90 / n)), cy + r * math.sin(math.radians(a0 + k * 90 / n))) for k in range(n + 1)]
    return out


def screw(x, y, z, face, m=steel, r=0.0035):
    rot = {"-y": (math.pi / 2, 0, 0), "+y": (-math.pi / 2, 0, 0), "-x": (0, -math.pi / 2, 0), "+x": (0, math.pi / 2, 0)}[face]
    return lathe([(r, 0.0), (r * 0.8, r * 0.4), (0.0001, r * 0.55)], m, "Screw", 8, loc=(x, y, z), rot=rot)


def settle(o, hard, frames=45, pin=None, thick=0.004, mass=0.25, stiff=6.0, bend=0.4, self_=True, wind=0.0):
    """Let cloth fall on things, once, and keep the shape."""
    s = C.scene
    cols = []
    for h in hard:
        if h.type == "MESH":
            c = h.modifiers.new("Hard", "COLLISION")
            h.collision.thickness_outer, h.collision.cloth_friction = 0.004, 18
            cols.append((h, c))
    m = o.modifiers.new("Cloth", "CLOTH")
    q = m.settings
    q.quality, q.mass, q.tension_stiffness, q.compression_stiffness, q.shear_stiffness, q.bending_stiffness, q.air_damping = 8, mass, stiff * 3, stiff * 3, stiff, bend, 2.0
    k = m.collision_settings
    k.collision_quality, k.distance_min, k.use_self_collision, k.self_distance_min = 4, 0.004, self_, 0.004
    if pin:
        g = o.vertex_groups.new(name="Pin")
        g.add(pin, 1.0, "REPLACE")
        q.vertex_group_mass = "Pin"
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    s.frame_start, s.frame_end = 1, frames
    for f in range(1, frames + 1):
        s.frame_set(f)
    deps = C.evaluated_depsgraph_get()
    d = bpy.data.meshes.new_from_object(o.evaluated_get(deps), depsgraph=deps)
    o.modifiers.clear()
    o.vertex_groups.clear()
    o.data = d
    for h, c in cols:
        h.modifiers.remove(c)
    s.frame_set(1)
    d.shade_smooth()
    if thick:
        t = o.modifiers.new("Thick", "SOLIDIFY")
        t.thickness, t.offset = thick, 0
    return o


def grid_cloth(inside, x0, x1, y0, y1, step, z, m, name):
    """Flat cloth cut to a pattern: inside(x, y) says where there is cloth."""
    xs, ys = np.arange(x0, x1 + 1e-6, step), np.arange(y0, y1 + 1e-6, step)
    idx, v, f = {}, [], []

    def at(i, j):
        if (i, j) not in idx:
            idx[i, j] = len(v)
            v.append((float(xs[i]), float(ys[j]), z))
        return idx[i, j]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            if inside((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2):
                f.append((at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)))
    return mesh(v, f, m, name, smooth=180)


# ---------------------------------------------------------------- the shell
WX0, WX1, WZ0, WZ1, GY = 1.0, 2.95, 1.135, 2.24, 4.72         # window opening, and where the glass is
DY0, DY1, DH = 0.56, 1.44, 2.04                               # hall door in the +x wall


def shell():
    quad([(0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)], floor, "Kitchen floor")
    quad([(0, 0, H), (0, D, H), (W, D, H), (W, 0, H)], ceil, "Kitchen ceiling")
    box(W / 2, -0.05, 0, W + 0.2, 0.1, H, wallp, 0, "Wall south")
    box(-0.05, D / 2, 0, 0.1, D, H, wallp, 0, "Wall west")
    T = 0.42                                                   # thick old harbour wall, the window set deep in it
    for x0, x1, z0, z1 in ((-0.1, WX0, 0, H), (WX1, W + 0.1, 0, H), (WX0, WX1, 0, WZ0 - 0.03), (WX0, WX1, WZ1, H)):
        box((x0 + x1) / 2, D + T / 2, z0, x1 - x0, T, z1 - z0, wallp, 0, "Wall north")
    for y0, y1, z0, z1 in ((0, DY0, 0, H), (DY1, D, 0, H), (DY0, DY1, DH, H)):
        box(W + 0.06, (y0 + y1) / 2, z0, 0.12, y1 - y0, z1 - z0, wallp, 0, "Wall east")
    # matchboarding to dado height: tongue, groove, bead
    n = 0.088

    def dado(a, b, z1=0.98):
        L = math.dist(a, b)
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        out = (-d[1], d[0])
        k = max(1, round(L / n))
        w = L / k
        pts = []
        for i in range(k):
            s = i * w
            for t, o in ((0.0, 0.004), (0.0035, 0.004), (0.0045, 0.0125), (0.008, 0.0145), (0.0115, 0.0125), (0.0125, 0.0105), (0.0145, 0.0135), (w - 0.001, 0.0135)):
                pts.append((s + t, o))
        v = [(a[0] + d[0] * s + out[0] * o, a[1] + d[1] * s + out[1] * o, z) for z in (0.10, z1) for s, o in pts]
        q = len(pts)
        mesh(v, [(i, i + 1, q + i + 1, q + i) for i in range(q - 1)], boards, "Matchboard", smooth=30)
        rot = math.atan2(d[1], d[0])
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for z, h, o in ((0.0, 0.115, 0.022), (z1, 0.022, 0.034), (z1 - 0.022, 0.022, 0.022)):
            box(c[0] + out[0] * o / 2, c[1] + out[1] * o / 2, z, L, o, h, boards, 0.005, "Dado rail" if z else "Skirting", rot=(0, 0, rot))
    dado((0, D), (0, 0))
    dado((0, 0), (W, 0))
    dado((W, 0), (W, DY0 - 0.09))
    dado((W, DY1 + 0.09), (W, D))
    # picture rail, a crack in the ceiling nobody fixed, a pull-cord switch gone yellow
    for (x, y, w, d) in ((W / 2, 0.011, W, 0.022), (0.011, D / 2, 0.022, D), (W - 0.011, D / 2, 0.022, D), (W / 2, D - 0.011, W, 0.022)):
        box(x, y, 2.36, w, d, 0.035, wallp, 0.008, "Picture rail")
    pts, x, y = [], 0.7, 3.9
    crack = []
    for k in range(34):
        a = -0.75 + rng.uniform(-0.8, 0.8)
        x2, y2 = x + 0.08 * math.cos(a), y + 0.08 * math.sin(a)
        w = 0.0012 * (1 - k / 40)
        crack.append(([(x - w, y - w, H - 0.0006), (x2 - w, y2 - w, H - 0.0006), (x2 + w, y2 + w, H - 0.0006), (x + w, y + w, H - 0.0006)], [(0, 1, 2, 3)]))
        x, y = x2, y2
    soup(crack, iron, "Ceiling crack")
    # the pendant over the table, off
    px, py = 1.80, 1.80
    lathe([(0.0001, -0.03), (0.03, -0.028), (0.045, -0.012), (0.048, 0.0)], cream, "Ceiling rose", 24, loc=(px, py, H))
    tube([(px, py, H - 0.02), (px + 0.004, py, 2.12)], 0.0028, black, "Pendant flex", res=2)
    z = 1.93
    lathe([(0.185, 0.0), (0.187, 0.003), (0.17, 0.035), (0.11, 0.095), (0.045, 0.135), (0.032, 0.15), (0.03, 0.185), (0.012, 0.20), (0.0001, 0.202)], enamel, "Pendant shade", 44, loc=(px, py, z))
    lathe([(0.030, 0.142), (0.044, 0.130), (0.108, 0.090), (0.167, 0.031), (0.183, 0.0), (0.185, 0.0)], cream, "Pendant lining", 44, loc=(px, py, z))
    lathe([(0.0001, 0.045), (0.018, 0.049), (0.029, 0.066), (0.030, 0.082), (0.018, 0.112), (0.014, 0.135)], cream, "Dead bulb", 20, loc=(px, py, z))
    # switch by the door, sockets above the worktop
    small(W - 0.006, DY1 + 0.24, 1.22, 0.012, 0.085, 0.085, cream, 0.004, "Switch plate")
    small(W - 0.016, DY1 + 0.24, 1.252, 0.012, 0.012, 0.022, cream, 0.003, "Switch", rot=(0, 0.25, 0))


def window():
    w, zm = WX1 - WX0, (WZ0 + WZ1) / 2
    cx = (WX0 + WX1) / 2
    box(cx, (4.352 + GY + 0.03) / 2, WZ0 - 0.032, w + 0.10, GY + 0.03 - 4.352, 0.034, dark, 0.010, "Sill", 4)
    small(cx, D - 0.010, WZ0 - 0.072, w + 0.04, 0.02, 0.042, dark, 0.005, "Sill apron")
    # painted reveals
    for x, s in ((WX0, 1), (WX1, -1)):
        small(x + s * 0.004, (D + GY) / 2, WZ0, 0.008, GY - D, WZ1 - WZ0, boards, 0.0, "Reveal")
        small(x - s * 0.045, D - 0.011, WZ0 - 0.03, 0.09, 0.022, WZ1 - WZ0 + 0.12, dark, 0.006, "Architrave")
    small(cx, (D + GY) / 2, WZ1 - 0.008, w, GY - D, 0.008, boards, 0, "Reveal head")
    small(cx, D - 0.013, WZ1, w + 0.18, 0.026, 0.09, dark, 0.006, "Architrave")
    # frame, a wide light and two casements
    y = GY
    for x in (WX0 + 0.024, WX1 - 0.024):
        small(x, y, WZ0, 0.048, 0.08, WZ1 - WZ0, dark, 0.006, "Window frame")
    small(cx, y, WZ1 - 0.048, w, 0.08, 0.048, dark, 0.006, "Window frame")
    small(cx, y, WZ0, w, 0.085, 0.045, dark, 0.006, "Window frame")
    mull = (WX0 + 1.22,)
    for x in mull:
        small(x, y, WZ0, 0.058, 0.09, WZ1 - WZ0, dark, 0.008, "Mullion")
    lights = [(WX0 + 0.048, mull[0] - 0.029), (mull[0] + 0.029, WX1 - 0.048)]
    for k, (a, b) in enumerate(lights):
        z0, z1 = WZ0 + 0.045, WZ1 - 0.048
        for x in (a + 0.021, b - 0.021):
            small(x, y - 0.006, z0, 0.042, 0.045, z1 - z0, dark, 0.006, "Sash stile")
        for zz in (z0, z1 - 0.042):
            small((a + b) / 2, y - 0.006, zz, b - a, 0.045, 0.042, dark, 0.006, "Sash rail")
        bar = z1 - 0.30
        small((a + b) / 2, y - 0.008, bar, b - a - 0.08, 0.030, 0.020, dark, 0.006, "Glazing bar")
        if k == 0:
            small((a + b) / 2, y - 0.008, bar + 0.02, 0.020, 0.030, z1 - 0.042 - bar - 0.02, dark, 0.006, "Glazing bar")
        box((a + b) / 2, y, z0 + 0.03, b - a - 0.06, 0.004, z1 - z0 - 0.06, pane, 0, "Window pane")
    # brass: a cockspur on the right-hand casement, a stay along the sill
    hx, hz = mull[0] + 0.050, 1.62
    small(hx, y - 0.033, hz - 0.05, 0.022, 0.008, 0.10, brass, 0.003, "Catch plate")
    curve([(hx, y - 0.040, hz), (hx + 0.002, y - 0.060, hz - 0.012), (hx + 0.004, y - 0.066, hz - 0.055), (hx + 0.004, y - 0.060, hz - 0.105)], [0.007, 0.0065, 0.0055, 0.0075], brass, "Catch")
    curve([(mull[0] + 0.13, y - 0.040, WZ0 + 0.066), (mull[0] + 0.24, y - 0.046, WZ0 + 0.068), (mull[0] + 0.40, y - 0.044, WZ0 + 0.066), (mull[0] + 0.43, y - 0.050, WZ0 + 0.069)], [0.004, 0.004, 0.004, 0.0065], brass, "Stay")
    small(mull[0] + 0.27, y - 0.040, WZ0 + 0.046, 0.05, 0.02, 0.012, brass, 0.003, "Stay pin")
    # breath on the cold glass: beads along the bottom and in the corners, a few that ran
    bits = []
    for (a, b) in lights:
        for k in range(330):
            u = rng.random()
            x = a + 0.045 + (b - a - 0.09) * u
            corner = min(abs(x - a), abs(x - b))
            z = WZ0 + 0.09 + abs(rng.gauss(0, 0.045 + 0.10 * math.exp(-corner / 0.10)))
            r = rng.uniform(0.0008, 0.0024) * (1.35 if z < WZ0 + 0.12 else 1)
            t = 1.0 if rng.random() < 0.9 else rng.uniform(1.5, 3.2)
            ring_ = [(x + r * math.cos(q), y - 0.0024, z + r * t * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 7, endpoint=False)]
            bits.append((ring_ + [(x, y - 0.0024 - r * 0.7, z - r * 0.15 * t)], [(i, 7, (i + 1) % 7) for i in range(7)]))
    soup(bits, clear, "Condensation")
    # the harbour, and the road and railing between
    panel(2.0, 10.6, 1.52 - 0.40 * 8.6, 18.6, 8.6, harbour, name="Harbour")
    quad([(-5, GY + 0.12, -3.2), (9, GY + 0.12, -3.2), (9, 10.6, -3.2), (-5, 10.6, -3.2)], iron, "Road below")
    small(cx, GY + 0.09, WZ0 - 0.06, w + 0.1, 0.18, 0.03, iron, 0.01, "Outside sill")


# ---------------------------------------------------------------- the run of cupboards under the window
CX0, CX1, CY0 = 0.03, 3.46, 3.80                               # carcass front at y 3.80
SX, SY = 2.62, 4.10                                           # sink centre
SW, SD = 0.52, 0.38


def cup_pull(x, y, z):
    v, f = [], []
    n = 12
    for j, (r, o) in enumerate(((0.040, 0.0), (0.040, 0.006), (0.036, 0.016), (0.026, 0.023), (0.010, 0.026))):
        for i in range(n + 1):
            a = math.pi * i / n
            v.append((x + r * math.cos(a) * 1.05, y - o, z + r * math.sin(a) * 0.62))
    f = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(4) for i in range(n)]
    o = mesh(v, f, brass, "Cup pull", smooth=60)
    s = o.modifiers.new("Thick", "SOLIDIFY")
    s.thickness = 0.0016
    return [o, small(x, y - 0.001, z - 0.004, 0.098, 0.003, 0.008, brass, 0.001, "Pull plate"), screw(x - 0.044, y - 0.002, z, "-y", brass, 0.003), screw(x + 0.044, y - 0.002, z, "-y", brass, 0.003)]


def knob(x, y, z, face="-y", m=brass, k=1.0):
    rot = {"-y": (math.pi / 2, 0, 0), "+y": (-math.pi / 2, 0, 0), "-x": (0, -math.pi / 2, 0), "+x": (0, math.pi / 2, 0)}[face]
    return lathe([(0.011 * k, 0), (0.010 * k, 0.003), (0.0055 * k, 0.007), (0.0055 * k, 0.014), (0.013 * k, 0.019), (0.0155 * k, 0.024), (0.013 * k, 0.029), (0.0001, 0.031)], m, "Knob", 20, loc=(x, y, z), rot=rot)


def front(x0, x1, z0, z1, y, m=paint, rail=0.055, name="Cupboard door", inset=True):
    """A framed door or drawer front, facing -y, its face at y."""
    w, h, cx = x1 - x0, z1 - z0, (x0 + x1) / 2
    ps = [box(x0 + rail / 2, y + 0.011, z0, rail, 0.022, h, m, 0.004, name), box(x1 - rail / 2, y + 0.011, z0, rail, 0.022, h, m, 0.004, name)]
    ps += [box(cx, y + 0.0112, z, w - 2 * rail, 0.0216, rail, m, 0.004, name) for z in (z0, z1 - rail)]
    ps.append(small(cx, y + 0.015, z0 + rail - 0.005, w - 2 * rail + 0.01, 0.009, h - 2 * rail + 0.01, m, 0, name + " panel"))
    return ps


def worktop():
    # stone in four pieces round the sink, with a worn front edge
    y0, y1 = 3.765, D
    yf, yb = SY - SD / 2, SY + SD / 2
    prof = [(0, TOP - 0.040), (0.004, TOP - 0.041), (0.0, TOP - 0.036), (-0.0015, TOP - 0.012), (0.001, TOP - 0.004), (0.006, TOP - 0.0008), (0.016, TOP)]
    n = 90
    xs = np.linspace(CX0 - 0.03, CX1 + 0.025, n)
    v = [(float(x), y0 + o + (0.0012 * math.sin(x * 9) + 0.0010 * math.sin(x * 47) if k < 6 else 0), z) for k, (o, z) in enumerate(prof) for x in xs]
    mesh(v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n - 1)], stone, "Worktop edge", smooth=60)
    a, b, yy = CX0 - 0.03, CX1 + 0.025, y0 + 0.016
    x0, x1 = SX - SW / 2, SX + SW / 2                          # one mesh, so the stone runs on across the joins
    v = [(x, y, TOP) for q in (((a, yy), (b, yy), (b, yf), (a, yf)), ((a, yb), (b, yb), (b, y1), (a, y1)), ((a, yf), (x0, yf), (x0, yb), (a, yb)), ((x1, yf), (b, yf), (b, yb), (x1, yb))) for x, y in q]
    mesh(v, [(k, k + 1, k + 2, k + 3) for k in range(0, 16, 4)], stone, "Worktop")
    quad([(b, y0, TOP - 0.04), (b, y1, TOP - 0.04), (b, y1, TOP), (b, y0 + 0.01, TOP)], stone, "Worktop end")
    quad([(a, y0 + 0.004, TOP - 0.041), (a, CY0 + 0.03, TOP - 0.041), (b, CY0 + 0.03, TOP - 0.041), (b, y0 + 0.004, TOP - 0.041)], stone, "Worktop under")
    # butler sink, a chip in the front lip, drainer grooves cut to its right
    rings = []
    for w, d, z, r in ((SW + 0.020, SD + 0.020, TOP - 0.028, 0.03), (SW + 0.020, SD + 0.020, TOP + 0.004, 0.03), (SW + 0.010, SD + 0.010, TOP + 0.010, 0.03), (SW - 0.018, SD - 0.018, TOP + 0.008, 0.035), (SW - 0.032, SD - 0.032, TOP - 0.004, 0.04), (SW - 0.046, SD - 0.046, TOP - 0.17, 0.05), (SW - 0.08, SD - 0.08, TOP - 0.195, 0.06), (0.10, 0.10, TOP - 0.203, 0.049)):
        rings.append([(SX + x, SY + y, z) for x, y in slab(w, d, r, 5)])
    loft(rings, enamel, "Sink", (False, True), 60)
    lathe([(0.032, 0.002), (0.030, 0.004), (0.022, 0.001), (0.0001, 0.0)], steel, "Drain", 24, loc=(SX, SY, TOP - 0.202))
    for k in range(5):
        small(SX + SW / 2 + 0.045 + k * 0.020, SY - 0.02, TOP - 0.0009, 0.006, 0.30, 0.0014, dark, 0.0006, "Drainer groove")
    # bridge tap: two pillars, a crosspiece, a high neck that drips
    ty = SY + SD / 2 + 0.050
    for s in (-1, 1):
        x = SX + s * 0.075
        lathe([(0.026, 0), (0.026, 0.004), (0.016, 0.010), (0.013, 0.02), (0.013, 0.062), (0.017, 0.066), (0.017, 0.078), (0.013, 0.084), (0.010, 0.090), (0.010, 0.104), (0.0001, 0.107)], brass, "Tap pillar", 24, loc=(x, ty, TOP))
        for a in (0.4, 0.4 + math.pi / 2):
            tube([(x - 0.028 * math.cos(a), ty - 0.028 * math.sin(a), TOP + 0.108), (x + 0.028 * math.cos(a), ty + 0.028 * math.sin(a), TOP + 0.108)], 0.0055, brass, "Tap handle", res=3)
        lathe([(0.0095, 0), (0.0095, 0.004), (0.0001, 0.006)], cream, "Tap button", 16, loc=(x, ty, TOP + 0.113))
    tube([(SX - 0.075, ty, TOP + 0.068), (SX + 0.075, ty, TOP + 0.068)], 0.0085, brass, "Tap bridge", res=4)
    curve([(SX, ty, TOP + 0.064), (SX, ty, TOP + 0.20), (SX, ty - 0.022, TOP + 0.268), (SX, ty - 0.075, TOP + 0.290), (SX, ty - 0.125, TOP + 0.262), (SX, ty - 0.140, TOP + 0.205)], 0.0088, brass, "Tap neck", res=5)
    lathe([(0.0115, 0), (0.0115, 0.018), (0.009, 0.020)], brass, "Tap nose", 18, loc=(SX, ty - 0.140, TOP + 0.190))
    sound("tap", (SX, ty - 0.14, TOP), "loop_drip", 0.35)


def cupboards():
    y = CY0
    small((CX0 + CX1) / 2, y + 0.07, 0, CX1 - CX0, 0.05, 0.10, dark, 0, "Toe kick")
    small((CX0 + CX1) / 2, y + 0.29, 0.10, CX1 - CX0, 0.56, 0.02, pale, 0, "Carcass floor")
    small(CX1 - 0.011, y + 0.30, 0.0, 0.022, 0.60, TOP - 0.041, paint, 0.003, "Carcass end")
    # face frame
    cols = [CX0, 0.52, 1.01, 1.50, 1.99, 2.26, 2.98, CX1]
    for x in cols:
        box(min(max(x, CX0 + 0.018), CX1 - 0.018), y + 0.011, 0.10, 0.036, 0.022, TOP - 0.141, paint, 0.003, "Stile", 1)
    small((CX0 + CX1) / 2, y + 0.0115, TOP - 0.075, CX1 - CX0, 0.021, 0.034, paint, 0.003, "Top rail")
    small((CX0 + CX1) / 2, y + 0.0115, 0.10, CX1 - CX0, 0.021, 0.030, paint, 0.003, "Bottom rail")
    small((CX0 + 2.26) / 2, y + 0.0115, 0.665, 2.26 - CX0, 0.021, 0.024, paint, 0.003, "Drawer rail")
    small((2.98 + CX1) / 2, y + 0.0115, 0.665, CX1 - 2.98, 0.021, 0.024, paint, 0.003, "Drawer rail")
    fy = y - 0.004
    for k in (0, 1, 2, 3, 6):
        a, b = cols[k] + 0.021, cols[k + 1] - 0.021
        if k == 2:
            continue
        ps = front(a, b, 0.134, 0.661, fy)
        ps.append(knob(b - 0.03 if k % 2 == 0 else a + 0.03, fy, 0.60))
        if k == 6:                                              # by the stove: pans, a bag of flour
            door("cupboard.pans", ps, (a, fy, 0.134), -96, (b - a, 0), "cupboard.pans", "Cupboard", None, "cupboard_open")
            ins = [small((a + b) / 2, y + 0.32, 0.40, b - a + 0.04, 0.44, 0.016, pale, 0, "Shelf"), small((a + b) / 2, y + 0.55, 0.12, b - a + 0.06, 0.01, 0.55, dark, 0, "Cupboard back")]
            for q, (px, r, h) in enumerate(((3.13, 0.10, 0.09), (3.33, 0.085, 0.12))):
                ins.append(lathe([(0.0001, 0.0), (r - 0.01, 0.0), (r, 0.012), (r, h), (r + 0.004, h + 0.002), (r - 0.003, h), (r - 0.003, 0.012), (0.0001, 0.006)], enamel if q else canm, "Pan", 28, loc=(px, y + 0.22 + q * 0.03, 0.121)))
                ins.append(curve([(px + 0.02, y + 0.22 - r + q * 0.03, 0.121 + h * 0.8), (px + 0.03, y + 0.15 - r, 0.13 + h * 0.85)], 0.008, black, "Pan handle"))
            ins.append(lathe([(0.0001, 0), (0.055, 0), (0.06, 0.01), (0.06, 0.17), (0.05, 0.19), (0.0001, 0.195)], paper, "Flour", 18, loc=(3.18, y + 0.24, 0.417)))
            node("cupboard.pans.inside", ins)
    # drawers
    for k in (0, 1, 2, 3, 6):
        a, b = cols[k] + 0.021, cols[k + 1] - 0.021
        z0, z1 = 0.692, TOP - 0.078
        ps = front(a, b, z0, z1, fy, rail=0.028, name="Drawer")
        ps += cup_pull((a + b) / 2, fy, (z0 + z1) / 2 - 0.008)
        ps += [small((a + b) / 2, fy + 0.25, z0 + 0.012, b - a - 0.03, 0.46, 0.008, pale, 0, "Drawer floor")] + [small(x, fy + 0.25, z0 + 0.012, 0.010, 0.46, 0.075, pale, 0, "Drawer side") for x in (a + 0.012, b - 0.012)] + [small((a + b) / 2, fy + 0.475, z0 + 0.012, b - a - 0.03, 0.010, 0.075, pale, 0, "Drawer back")]
        if k == 1:                                              # string, candles, a torch battery, spoons: the one nobody shuts
            for q in range(4):
                ps.append(rod((a + 0.06 + q * 0.030, fy + 0.10, z0 + 0.028), (a + 0.065 + q * 0.030, fy + 0.27, z0 + 0.028), [(0, 0.0001), (0.01, 0.009), (0.97, 0.009), (1, 0.003)], cream, "Candle", 10))
            ps.append(small(b - 0.10, fy + 0.18, z0 + 0.021, 0.09, 0.14, 0.022, cloths[0], 0.003, "Matches box"))
            slide("drawer.odds", move(ps, Matrix.Translation((0, -0.05, 0))), (0, -0.24, 0), "drawer.odds", "Drawer", "drawer_open")
            use("drawer.odds", ((a + b) / 2, fy - 0.03, (z0 + z1) / 2), (b - a, 0.14, 0.13), "Drawer", 1.4)
        else:
            C.view_layer.update()
    # the third space has no door: baking trays on edge, a scrubbing brush
    a, b = cols[2] + 0.02, cols[3] - 0.02
    small((a + b) / 2, y + 0.50, 0.12, b - a + 0.04, 0.01, 0.54, dark, 0, "Open back")
    for x in (a - 0.008, b + 0.008):
        small(x, y + 0.27, 0.12, 0.012, 0.48, 0.55, pale, 0, "Open side")
    for k in range(5):
        o = small(0, 0, 0, 0.006, 0.34, 0.24 + 0.05 * (k % 3), canm if k % 2 else iron, 0.002, "Tray")
        o.location, o.rotation_euler = (a + 0.05 + k * 0.032, y + 0.24 + 0.01 * (k % 2), 0.121), (0, 0.06 + 0.02 * k, 0)
    basket(b - 0.125, y + 0.25, 0.121, 0.105, 0.15)
    # Under the sink, a curtain on a wire. Somebody hemmed it by hand.
    a, b = 2.26 + 0.02, 2.98 - 0.02
    tube([(a, y - 0.004, 0.812), (b, y - 0.004, 0.812)], 0.0022, brass, "Curtain wire", res=2)
    cur = drape(a + 0.005, b - 0.005, y - 0.002, 0.075, 0.818, 0.013, 7, linen, "Sink curtain", seed=6)
    thin = cur.modifiers.new("Fewer", "DECIMATE")
    thin.ratio = 0.28
    cur.modifiers.move(len(cur.modifiers) - 1, 0)
    cur.data.materials[0] = linen


def splashback():
    # tiles behind the worktop, up to the sill, round to the stove
    for x0, x1, z1 in ((0, WX0 - 0.092, 1.46), (WX0 - 0.092, WX1 + 0.092, WZ0 - 0.074), (WX1 + 0.092, 4.46, 1.70)):
        small((x0 + x1) / 2, D - 0.006, TOP - 0.002, x1 - x0, 0.012, z1 - TOP, tiles, 0.002, "Splashback")
    small(0.006, (3.77 + D) / 2, TOP - 0.002, 0.012, D - 3.77, 1.46 - TOP, tiles, 0.002, "Splashback")
    for x0, x1, z1 in ((0, WX0 - 0.092, 1.46), (WX1 + 0.092, 3.46, 1.70)):
        small((x0 + x1) / 2, D - 0.009, z1 - 0.0, x1 - x0, 0.018, 0.018, dark, 0.005, "Tile edge")


# ---------------------------------------------------------------- things on the counter
LX, LY = 1.235, 4.115


def lamp_():
    """The brass lamp from the painting. The one warm thing in the room."""
    z = TOP
    lathe([(0.0001, 0.0), (0.088, 0.0), (0.091, 0.003), (0.091, 0.012), (0.087, 0.018), (0.083, 0.020), (0.084, 0.026), (0.078, 0.036), (0.060, 0.050), (0.040, 0.066), (0.027, 0.083), (0.0215, 0.098), (0.0215, 0.104), (0.026, 0.107), (0.026, 0.113), (0.0205, 0.117)], brass, "Lamp foot", 56, loc=(LX, LY, z))
    lathe([(0.0205, 0.117), (0.0165, 0.121), (0.0160, 0.200), (0.0195, 0.204), (0.0195, 0.211), (0.0150, 0.215), (0.0120, 0.222), (0.0165, 0.232), (0.0175, 0.242), (0.0130, 0.252), (0.0100, 0.262), (0.0100, 0.330)], brass, "Lamp column", 40, loc=(LX, LY, z))
    head = M(LX, LY, z + 0.318, math.radians(17), math.radians(11), 0)     # tipped toward the room and the cat
    R = 0.138
    out = [(R + 0.002, -0.0010), (R + 0.0040, 0.0015), (R + 0.002, 0.004)] + [(R * math.cos(a) ** 0.86, 0.004 + 0.112 * math.sin(a)) for a in np.linspace(0.02, 1.36, 14)] + [(0.026, 0.117), (0.0245, 0.128), (0.014, 0.133), (0.009, 0.137), (0.0095, 0.143), (0.006, 0.150), (0.0001, 0.152)]
    ps = [lathe(out, brass, "Lamp shade", 64)]
    inn = [(0.022, 0.112)] + [(R * math.cos(a) ** 0.86 - 0.002, 0.002 + 0.110 * math.sin(a)) for a in np.linspace(1.36, 0.02, 12)] + [(R + 0.002, -0.0010)]
    ps.append(lathe(inn, cream, "Shade lining", 64))
    ps.append(lathe([(0.0125, 0.108), (0.0125, 0.052), (0.0145, 0.050), (0.0145, 0.044), (0.010, 0.042)][::-1], black, "Lamp holder", 20))
    ps.append(lathe([(0.0001, -0.022), (0.012, -0.020), (0.0215, -0.010), (0.0235, 0.004), (0.018, 0.022), (0.0115, 0.038), (0.0110, 0.046)], bulb, "Lamp bulb", 24))
    for s in (-1, 1):                                          # the fork that lets it tilt
        ps.append(curve([(s * 0.004, 0, 0.012), (s * 0.026, 0, 0.026), (s * 0.028, 0, 0.060), (s * 0.017, 0, 0.100)], 0.0028, brass, "Lamp fork", res=3))
    move(ps, head)
    bulb_at = head @ Vector((0, 0, -0.030))
    light("point", tuple(bulb_at), 2350, 34, "lit", 0.024)
    light("point", (LX + 0.25, LY - 0.42, TOP + 0.62), 2250, 9, "lit", 0.34)              # what the worktop, tiles and brass throw back
    light("area", (1.65, 2.90, 2.66), 2400, 21, "lit", 1.9, aim=(1.66, 2.88, 0.0), size_y=1.9)            # and what the ceiling makes of it
    light("area", (2.35, 2.35, 2.05), 2400, 12, "lit", 1.1, aim=(4.3, 4.3, 1.45), size_y=1.0)
    curve([(LX + 0.03, LY + 0.075, TOP + 0.004), (LX - 0.02, LY + 0.16, TOP + 0.003), (LX - 0.14, LY + 0.20, TOP + 0.003), (LX - 0.24, LY + 0.24, TOP + 0.004), (LX - 0.27, D - 0.022, TOP + 0.06), (LX - 0.27, D - 0.022, TOP + 0.19)], 0.0026, cloths[3], "Lamp flex", res=2)
    small(LX - 0.27, D - 0.018, TOP + 0.17, 0.10, 0.012, 0.09, cream, 0.004, "Socket")
    small(LX - 0.27, D - 0.032, TOP + 0.185, 0.042, 0.022, 0.045, black, 0.005, "Plug")
    use("lamp", (LX, LY, TOP + 0.24), (0.28, 0.28, 0.46), "Lamp", 1.4)


PX, PY = 1.875, 4.035


def phone_():
    """The old one. It leans on the cat food, screen to the room."""
    w, h, t = 0.075, 0.160, 0.0088
    ps = []
    rings = []
    for k, z in ((-0.0016, -t / 2), (0, -t / 2 + 0.0013), (0, t / 2 - 0.0013), (-0.0014, t / 2 - 0.0002)):
        rings.append([(x, y, z) for x, y in slab(w + 2 * k, h + 2 * k, 0.0105 + k, 7)])
    ps.append(loft(rings, phone_edge, "Phone band", (False, False), 50))
    ps.append(mesh([(x, y, t / 2) for x, y in slab(w - 0.0028, h - 0.0028, 0.0091, 7)], [tuple(range(32))], phone_black, "Phone front"))
    ps.append(mesh([(x, y, -t / 2) for x, y in slab(w - 0.0032, h - 0.0032, 0.0089, 7)], [tuple(range(32))[::-1]], phone_black, "Phone back"))
    sw, sh = 0.0678, 0.1469
    out = slab(sw, sh, 0.0062, 6)
    s = mesh([(x, y, t / 2 + 0.00015) for x, y in out], [tuple(range(len(out)))], screen, "Phone screen")
    ps.append(uvs(s, [(x / sw + 0.5, y / sh + 0.5) for x, y in out]))
    ps.append(small(0, h / 2 - 0.0041, t / 2 - 0.0002, 0.011, 0.0011, 0.0005, black, 0.0002, "Earpiece"))
    ps.append(lathe([(0.0001, 0.0003), (0.0030, 0.0003), (0.0040, 0.0009), (0.0046, 0.0009), (0.0050, 0.0)], phone_edge, "Camera ring", 20, loc=(0.0245, h / 2 - 0.014, -t / 2), rot=(math.pi, 0, 0)))
    ps.append(lathe([(0.0001, 0.0002), (0.0021, 0.0002), (0.0024, 0.0)], cream, "Flash", 12, loc=(0.0140, h / 2 - 0.014, -t / 2), rot=(math.pi, 0, 0)))
    for y, l_ in ((0.045, 0.009), (0.030, 0.009)):
        ps.append(small(-w / 2 - 0.0002, y, -0.0012, 0.0012, l_, 0.0026, phone_edge, 0.0005, "Volume"))
    ps.append(small(-w / 2 - 0.0002, 0.058, -0.0012, 0.0010, 0.005, 0.0026, phone_edge, 0.0004, "Mute"))
    ps.append(small(w / 2 + 0.0002, 0.040, -0.0014, 0.0012, 0.012, 0.0030, phone_edge, 0.0005, "Power"))
    ps.append(small(0, -h / 2 - 0.0001, -0.0014, 0.0085, 0.0008, 0.0028, black, 0.0006, "Port"))
    # cracks from the top left corner
    lines = []
    for a, L in ((-0.5, 0.034), (-0.95, 0.052), (-1.35, 0.024)):
        x, y = -w / 2 + 0.006, h / 2 - 0.007
        for k in range(6):
            b = a + rng.uniform(-0.35, 0.35)
            x2, y2 = x + L / 6 * math.cos(b), y + L / 6 * math.sin(b)
            q = 0.00013 * (1 - k / 7)
            lines.append(([(x, y - q, t / 2 + 0.0003), (x2, y2 - q, t / 2 + 0.0003), (x2, y2 + q, t / 2 + 0.0003), (x, y + q, t / 2 + 0.0003)], [(0, 1, 2, 3)]))
            x, y = x2, y2
    ps.append(soup(lines, whisk, "Phone crack"))
    lean = math.radians(63)
    base = M(PX, PY, TOP + 0.0004, 0, 0, math.radians(7)) @ M(0, 0, 0, lean) @ Matrix.Translation((0, h / 2, t / 2 - 0.0004))
    move(ps, base)
    node("phone", ps, tuple(base.translation))
    c = base @ Vector((0, 0, 0.05))
    use("phone", tuple(base.translation), (0.14, 0.14, 0.19), "Maya’s old phone", 1.8, "mom", "phone", True)
    light("area", tuple(base @ Vector((0, 0, t / 2 + 0.004))), (0.42, 0.56, 1.0), 0.16, "night", 0.062, aim=tuple(base @ Vector((0, 0, 1))), size_y=0.14)
    sound("phone", tuple(base.translation), "phone_buzz", 0.8)
    # What the game paints here; for our own pictures, the lock screen.
    art = ART / "kitchen_phone.png"
    if art.exists():
        n = screen.node_tree
        i = n.nodes.new("ShaderNodeTexImage")
        i.image = bpy.data.images.load(str(art))
        u = n.nodes.new("ShaderNodeUVMap")
        u.uv_map = "Tile"
        n.links.new(u.outputs[0], i.inputs[0])
        n.links.new(i.outputs[0], next(x for x in n.nodes if x.type == "EMISSION").inputs[0])


def catfood(at, turn, m_tape=True):
    """A tin of cat food. Its front has a sitting cat on it; the strip of tape is on the side away from you."""
    r, h = 0.0425, 0.062
    ps = [lathe([(0.0001, 0.0022), (r - 0.0045, 0.0022), (r - 0.0030, 0.0), (r + 0.0006, 0.0), (r + 0.0011, 0.0014), (r + 0.0002, 0.0030), (r - 0.0002, 0.0034), (r - 0.0002, h - 0.0034), (r + 0.0002, h - 0.0030), (r + 0.0011, h - 0.0014), (r + 0.0006, h), (r - 0.0030, h), (r - 0.0045, h - 0.0024), (r - 0.0110, h - 0.0024), (r - 0.0120, h - 0.0018), (r - 0.0130, h - 0.0024), (0.0001, h - 0.0024)], steel, "Cat food tin", 48)]
    ps.append(wrap(TINS["catfood"], r + 0.0001, 0.0042, h - 0.0042, litho, "Cat food label", Matrix.Identity(4), n=48))
    # ring pull
    ps.append(curve([(0.0115 * math.cos(a), 0.012 + 0.0085 * math.sin(a), h - 0.0006) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)], 0.0011, steel, "Ring pull", res=2, closed=True, steps=3))
    ps.append(small(0, 0.0235, h - 0.0022, 0.008, 0.012, 0.0014, steel, 0.0006, "Pull tab"))
    # the tape, wound a little crooked, one end folded under
    n, a0 = 18, math.radians(270 - 74)
    a1 = math.radians(270 + 74)
    v, uv, f = [], [], []
    for j in (0, 1):
        for i in range(n + 1):
            t = i / n
            a = a0 + (a1 - a0) * t
            q = r + 0.0007 + (0.0012 * max(0, (t - 0.94) / 0.06) ** 2) + 0.00012 * math.sin(i * 2.3 + j)
            v.append((q * math.cos(a), q * math.sin(a), 0.0145 + 0.0315 * j + 0.0026 * (t - 0.5)))
    f = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
    ps.append(uvs(mesh(v, f, tapem, "Tape", smooth=180), [((k % (n + 1)) / n, k // (n + 1)) for p in f for k in p]))
    return move(ps, at @ Matrix.Rotation(turn, 4, "Z"))


def tin_():
    x, y = PX + 0.012, PY + 0.093
    # label front is at -90 degrees when turn is 0, where the tape sits; turned half round, the tape faces the wall tiles
    ps = catfood(Matrix.Translation((x, y, TOP + 0.0003)), math.radians(180 + 12))
    node("tin", ps, (x, y, TOP + 0.031))
    use("tin", (x + 0.03, y, TOP + 0.035), (0.09, 0.09, 0.08), "Olive’s dinner", 1.3, None, "tin", True)
    return ps


def bowl_():
    bx, by = 1.585, 4.075
    lathe([(0.0001, 0.003), (0.034, 0.003), (0.036, 0.0), (0.042, 0.0), (0.043, 0.007), (0.060, 0.017), (0.074, 0.034), (0.0795, 0.054), (0.0800, 0.061), (0.0785, 0.0635), (0.0755, 0.0615), (0.0735, 0.050), (0.066, 0.033), (0.050, 0.020), (0.030, 0.0145), (0.0001, 0.0135)], blue, "Blue bowl", 64, loc=(bx, by, TOP))
    ring_ = [(0.0001, 0.0212)] + [(0.047 * k / 6, 0.0212 + 0.0004 * math.sin(k)) for k in range(1, 7)] + [(0.0505, 0.0222)]
    o = lathe(ring_, soup_m, "Last of the soup", 40, loc=(bx, by, TOP))
    o.data.flip_normals()
    bits = []                                                  # leek and thyme, and a tide mark where it was fuller
    for k in range(26):
        a, r = rng.uniform(0, 6.28), 0.044 * math.sqrt(rng.random())
        s = rng.uniform(0.0015, 0.0036)
        b = rng.uniform(0, 3.14)
        x, y = bx + r * math.cos(a), by + r * math.sin(a)
        bits.append(([(x - s * math.cos(b) - 0.0008, y - s * math.sin(b), TOP + 0.0216), (x + s * math.cos(b), y + s * math.sin(b) - 0.0008, TOP + 0.0216), (x + s * math.cos(b) + 0.0008, y + s * math.sin(b), TOP + 0.0224), (x - s * math.cos(b), y - s * math.sin(b) + 0.0008, TOP + 0.0224)], [(0, 1, 2, 3)]))
    soup(bits, leaf, "Leek")
    mark = []
    for k in range(60):
        a = 2 * math.pi * k / 60
        h = 0.0025 + 0.0022 * math.sin(k * 0.9) * math.sin(k * 0.37)
        r0, r1 = 0.0625, 0.0655
        mark.append(([(bx + r0 * math.cos(a), by + r0 * math.sin(a), TOP + 0.0312), (bx + r0 * math.cos(a + 0.105), by + r0 * math.sin(a + 0.105), TOP + 0.0312), (bx + (r1 + h) * math.cos(a + 0.105), by + (r1 + h) * math.sin(a + 0.105), TOP + 0.0345 + h), (bx + (r1 + h) * math.cos(a), by + (r1 + h) * math.sin(a), TOP + 0.0345 + h)], [(3, 2, 1, 0)]))
    soup(mark, soup_m, "Tide mark")
    use("bowl", (bx, by, TOP + 0.035), (0.17, 0.17, 0.09), "Soup", 1.4, "diet")


def spoon_mesh(m, name="Spoon"):
    """A soup spoon lying bowl up along +x, handle to -x. Pressed from sheet, thick enough to hold."""
    L = 0.176
    sec = []
    n = 44
    for i in range(n + 1):
        t = i / n
        x = -0.108 + L * t
        if t > 0.66:                                           # the bowl
            u = (t - 0.66) / 0.34
            w = max(0.0036 * (1 - u), 0.0205 * (1 - abs(2 * u - 1) ** 2.3) ** 0.5 * min(1, 0.45 + u * 1.5))
            dip = -0.0078 * math.sin(math.pi * u) ** 0.8
            z0 = 0.0085 - 0.0018 * u
        else:
            u = t / 0.66
            w = (0.0030 + 0.0052 * math.exp(-(max(0, u - 0.10) / 0.22) ** 2)) * min(1, (u + 0.012) / 0.10) ** 0.5
            dip = 0.0
            z0 = 0.0036 + 0.0090 * math.sin(math.pi * min(1, u * 0.62 + 0.05)) * u + 0.0015 * (1 - u) ** 3
        sec.append((x, max(w, 0.0006), dip, z0))
    K = 9
    top_, bot = [], []
    for x, w, dip, z0 in sec:
        for j in range(K):
            s = j / (K - 1) * 2 - 1
            z = z0 + dip * (1 - s * s) + (0.0006 * (1 - s * s) if dip == 0 else 0)
            top_.append((x, w * s, z))
            bot.append((x, w * s, z - 0.0013 * (1 - 0.5 * abs(s)) - 0.0002))
    N = len(sec)
    f = [(i * K + j, (i + 1) * K + j, (i + 1) * K + j + 1, i * K + j + 1) for i in range(N - 1) for j in range(K - 1)]
    o = N * K
    f += [(o + i * K + j, o + i * K + j + 1, o + (i + 1) * K + j + 1, o + (i + 1) * K + j) for i in range(N - 1) for j in range(K - 1)]
    for i in range(N - 1):
        f += [(i * K, o + i * K, o + (i + 1) * K, (i + 1) * K), (i * K + K - 1, (i + 1) * K + K - 1, o + (i + 1) * K + K - 1, o + i * K + K - 1)]
    f += [tuple(range(K)) + tuple(range(o + K - 1, o - 1, -1)), tuple(range((N - 1) * K + K - 1, (N - 1) * K - 1, -1)) + tuple(range(o + (N - 1) * K, o + N * K))]
    return mesh(top_ + bot, f, m, name, smooth=55)


def spoon_():
    x, y = 1.690, 3.812                                        # its bowl hangs a finger's width over the edge
    ps = [spoon_mesh(silver)]
    ps.append(lathe([(0.0001, 0.0002), (0.0060, 0.0002), (0.0082, 0.0)][::-1], soup_m, "Soup in spoon", 18, loc=(0.040, 0.001, 0.0021)))
    ps[1].data.flip_normals()
    move(ps, M(x, y, TOP + 0.0002, 0, 0, math.radians(-62)))
    node("spoon", ps, (x, y, TOP + 0.004))
    use("spoon", (x + 0.01, y - 0.01, TOP + 0.02), (0.13, 0.19, 0.08), "Spoon", 1.4, "take", "spoon")
    # the ring it left
    drops = []
    for cx, cy, r in ((1.655, 3.90, 0.004), (1.640, 3.93, 0.0028), (1.668, 3.872, 0.0022), (1.70, 3.90, 0.0016)):
        a = np.linspace(0, 2 * math.pi, 12, endpoint=False)
        drops.append(([(cx + r * math.cos(b) * (1 + 0.12 * math.sin(3 * b)), cy + r * math.sin(b), TOP + 0.0004) for b in a] + [(cx, cy, TOP + 0.0009)], [(i, (i + 1) % 12, 12) for i in range(12)]))
    soup(drops, soup_m, "Drips")


def key_flat(m, L=0.052):
    """A modern door key, flat, bow at the origin, blade along -y."""
    out = [(0.0045, -0.011), (0.0045, -0.013)]
    y = -0.013
    cuts = [0.0008, 0.0028, 0.0012, 0.0034, 0.0020, 0.0009]
    for c in cuts:
        out += [(0.0045 - c, y - 0.0022), (0.0045 - c, y - 0.0040)]
        y -= 0.0055
    out += [(0.0030, -L), (0.0, -L - 0.003), (-0.0040, -L), (-0.0045, -0.013), (-0.0045, -0.011)]
    bow = [(0.0118 * math.cos(a) * 1.02, 0.0115 * math.sin(a)) for a in np.linspace(math.radians(-112), math.radians(-428), 26)]
    ring_ = out + bow
    lo, hi = [(x, y, 0) for x, y in ring_], [(x, y, 0.0021) for x, y in ring_]
    k = len(ring_)
    hole = [(0.0032 * math.cos(a), 0.0048 + 0.0032 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    o = mesh(lo + hi, [tuple(range(k))] + [tuple(range(k, 2 * k))[::-1]] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], m, "Key", smooth=30)
    bm = o.modifiers.new("Edge", "BEVEL")
    bm.width, bm.segments = 0.0003, 1
    h = mesh([(x, y, 0.0022) for x, y in hole], [tuple(range(14))], black, "Key hole")
    g = small(0, -0.030, 0.0021, 0.0016, 0.034, 0.00012, iron, 0, "Key groove")
    return [o, h, g]


def keys_():
    x, y = 1.405, 3.900
    ps = []
    a = move(key_flat(brass), M(x + 0.028, y + 0.008, TOP + 0.0004, 0, 0, math.radians(28)))
    b = move(key_flat(steel, 0.047), M(x + 0.030, y + 0.010, TOP + 0.0030, 0.02, 0.03, math.radians(66)))
    ps += a + b
    for dz in (0, 0.0016):
        ps.append(curve([(x + 0.018 + 0.0145 * math.cos(q), y + 0.014 + 0.0145 * math.sin(q), TOP + 0.0042 + dz + 0.0028 * math.sin(q - 0.6)) for q in np.linspace(0, 2 * math.pi, 12, endpoint=False)], 0.0009, steel, "Key ring", res=2, closed=True, steps=4))
    # leather tag, stitched, corners rounded by a pocket
    rings = [[(px, py, z) for px, py in slab(0.026 + 2 * q, 0.066 + 2 * q, 0.009 + q, 6)] for q, z in ((-0.001, 0.0), (0, 0.001), (0.0002, 0.0022), (-0.0012, 0.0036))]
    t = [loft(rings, hide, "Leather tag", (True, True), 60)]
    st = []
    for px, py in slab(0.0205, 0.0605, 0.0068, 5)[::1]:
        st.append(small(px, py, 0.0034, 0.0007, 0.0020, 0.0006, linen, 0, "Stitch", rot=(0, 0, math.atan2(py, px * 2.4) + math.pi / 2)))
    t += st
    t.append(lathe([(0.0032, 0), (0.0032, 0.0006), (0.0018, 0.0006), (0.0018, 0)], brass, "Eyelet", 14, loc=(0, 0.0265, 0.0033)))
    ps += move(t, M(x - 0.020, y - 0.018, TOP + 0.0004, 0, 0, math.radians(-52)))
    node("keys", ps, (x, y, TOP + 0.004))
    use("keys", (x, y, TOP + 0.015), (0.13, 0.12, 0.05), "House keys", 1.3, None, "keys", True)


# ---------------------------------------------------------------- Olive
def olive():
    at, turn = Vector((2.215, 4.520, WZ0 + 0.0025)), math.radians(-14)
    ps = cat.olive(at, turn, fur, coat_, eyem, nosem, whisk, mesh, tube, tris=(8000, 13000), count=17000)
    node("cat", ps, tuple(at))
    use("cat", (at.x, at.y - 0.02, at.z + 0.18), (0.24, 0.26, 0.40), "Olive", 1.6)
    sound("purr", (at.x, at.y, at.z + 0.2), "loop_purr", 0.25)


def cat_corner():
    """Where she eats: a mat, two dishes, and a dry biscuit she has carried off."""
    x, y = 0.56, 3.50
    rings = [[(x + a, y + b, z) for a, b in slab(0.46 + q, 0.28 + q, 0.03, 5)] for q, z in ((0, 0.0005), (0, 0.003), (-0.006, 0.0045))]
    loft(rings, cloths[1], "Cat mat", (False, True), 40)
    for k, (dx, m, r) in enumerate(((-0.105, cream, 0.066), (0.105, blue, 0.060))):
        prof = [(r + 0.008, 0), (r + 0.010, 0.004), (r, 0.038), (r - 0.004, 0.041), (r - 0.008, 0.038), (r - 0.012, 0.012), (0.0001, 0.010)]
        lathe(prof, m, "Cat dish", 40, loc=(x + dx, y, 0.0045))
    lathe([(0.0001, 0.031), (0.049, 0.031)][::-1], clear, "Water", 32, loc=(x + 0.105, y, 0.0045))
    bits = []
    for k in range(40):                                        # she ate the jelly and left the rest
        a, r = rng.uniform(1.0, 4.2), 0.034 + 0.018 * rng.random()
        v, f = ball((x - 0.105 + r * math.cos(a), y + r * math.sin(a), 0.018 + 0.010 * rng.random()), rng.uniform(0.004, 0.008), 4, 6, 0.7)
        bits.append((v, f))
    soup(bits, hide, "Leftovers")
    dry = []
    for px, py in ((0.86, 3.42), (0.93, 3.51), (0.30, 3.30), (1.34, 3.33)):
        dry.append(ball((px, py, 0.004), 0.005, 4, 7, 0.7))
    soup(dry, pale, "Dry biscuit")
    use("dish", (x, y, 0.05), (0.46, 0.30, 0.14), "Olive’s dishes", 1.7, "diet")


# ---------------------------------------------------------------- the hook with the Marlow's key
KX, KY, KZ = W - 0.012, 2.02, 1.52


def hooks():
    box(W - 0.010, KY, KZ - 0.030, 0.020, 0.34, 0.066, dark, 0.006, "Hook rail", 3)
    for y in (KY - 0.145, KY + 0.145):
        screw(W - 0.020, y, KZ + 0.003, "-x", brass)
    for y in (KY - 0.095, KY, KY + 0.095):
        lathe([(0.013, 0), (0.013, 0.002), (0.0045, 0.005), (0.004, 0.006)], brass, "Hook plate", 18, loc=(W - 0.020, y, KZ), rot=(0, -math.pi / 2, 0))
        curve([(W - 0.024, y, KZ), (W - 0.043, y, KZ - 0.004), (W - 0.049, y, KZ - 0.017), (W - 0.043, y, KZ - 0.029), (W - 0.049, y, KZ - 0.034)][:4] + [(W - 0.052, y, KZ - 0.027), (W - 0.062, y, KZ - 0.018), (W - 0.066, y, KZ - 0.004)], [0.0032, 0.0032, 0.0034, 0.0034, 0.0032, 0.003, 0.0042], brass, "Hook", res=4)
    # a bicycle-lock key and a whistle on the others
    o = move(key_flat(steel, 0.034), M(W - 0.0475, KY + 0.0945, KZ - 0.0385, math.pi / 2, 0, -math.pi / 2 + 0.2))
    tube([(W - 0.047, KY - 0.095, KZ - 0.0285), (W - 0.044, KY - 0.090, KZ - 0.12), (W - 0.040, KY - 0.098, KZ - 0.225)], 0.0014, cloths[0], "Lanyard", res=1)
    tube([(W - 0.047, KY - 0.095, KZ - 0.0285), (W - 0.043, KY - 0.103, KZ - 0.12), (W - 0.040, KY - 0.098, KZ - 0.225)], 0.0014, cloths[0], "Lanyard", res=1)
    small(W - 0.038, KY - 0.098, KZ - 0.262, 0.014, 0.018, 0.038, steel, 0.005, "Whistle")
    # The Marlow's front key: iron, as long as a hand, bow worn bright. It hangs flat to the wall, bow on the hook.
    hang = M(W - 0.0480, KY + 0.001, KZ - 0.0300, math.radians(2.0), 0, 0)
    ps = []
    bow = []
    for a in np.linspace(0, 2 * math.pi, 18, endpoint=False):  # a kidney-shaped bow in the y-z plane, origin at the inside top
        r = 1 - 0.10 * math.cos(2 * a) - 0.13 * max(0, math.cos(a + math.pi)) ** 6
        bow.append((0, 0.0195 * r * math.sin(a), -0.0165 + 0.0168 * r * math.cos(a) + 0.0014))
    ps.append(curve(bow, 0.0033, iron, "Key bow", res=5, closed=True, steps=3))
    ps.append(lathe([(0.0001, 0), (0.0055, -0.001), (0.0066, -0.004), (0.0052, -0.0065), (0.0072, -0.0090), (0.0052, -0.0115), (0.0060, -0.0140), (0.0045, -0.0165), (0.0043, -0.078), (0.0050, -0.079), (0.0050, -0.081), (0.0043, -0.082), (0.0043, -0.0885), (0.0030, -0.0905), (0.0024, -0.0870), (0.0001, -0.0870)][::-1], iron, "Key stem", 20, loc=(0, 0, -0.0305)))
    bit = [(0.003, 0), (0.0235, 0), (0.0235, -0.0055), (0.0165, -0.0055), (0.0165, -0.0078), (0.0235, -0.0078), (0.0235, -0.0128), (0.0140, -0.0128), (0.0140, -0.0148), (0.0235, -0.0148), (0.0235, -0.0205), (0.003, -0.0205)]
    zb = -0.0305 - 0.0555
    n = len(bit)
    b = mesh([(s * 0.0022, u, zb + w_) for s in (-1, 1) for u, w_ in bit], [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], iron, "Key bit", smooth=30)
    e = b.modifiers.new("Edge", "BEVEL")
    e.width, e.segments = 0.0006, 2
    ps.append(b)
    move(ps, hang)
    # paper tag on string, tied through the bow, turned to the room
    tw, th = 0.082, 0.0436
    tag_at = M(W - 0.0545, KY - 0.012, KZ - 0.112, 0, 0, 0) @ M(0, 0, 0, math.radians(4), 0, math.radians(-90 + 5)) @ M(0, 0, 0, 0, math.radians(-7), 0)
    tag = sheet(PAPERS["tag"], tw, th, pages, "Key tag", tag_at, nx=10, bend=0.0016, back=False)
    bk = sheet(PAPERS["tagback"], tw, th, pages, "Key tag back", tag_at @ Matrix.Translation((0, 0.0007, 0)) @ Matrix.Rotation(math.pi, 4, "Z"), nx=10, bend=-0.0016, back=False)
    ps += tag + bk
    hole = tag_at @ Vector((-tw / 2 + 0.0080, -0.0012, 0.0))
    top_ = Vector((W - 0.0480, KY + 0.006, KZ - 0.060))
    for d in (0.0022, -0.0022):
        ps.append(curve([tuple(hole), tuple(hole.lerp(top_, 0.5) + Vector((-0.004 + d, d * 1.5, 0.004))), tuple(top_ + Vector((-0.0040, d, 0.0))), tuple(top_ + Vector((0.0040, d, -0.001))), tuple(top_ + Vector((0, -d, 0.004)))], 0.00062, linen, "Tag string", res=1))
    node("key.front", ps, (W - 0.048, KY, KZ - 0.080))
    use("key.front", (W - 0.06, KY - 0.005, KZ - 0.085), (0.13, 0.17, 0.20), "Key to the Marlow", 1.6, None, "key.front", True)


# ---------------------------------------------------------------- the stove and what is above it
OX, OY = 3.795, 4.075                                         # cooker centre; 0.60 wide


def stove():
    w, y0, y1, z1 = 0.60, 3.785, 4.375, 0.900
    x0, x1 = OX - w / 2, OX + w / 2
    for x in (x0 + 0.05, x1 - 0.05):
        for y in (y0 + 0.06, y1 - 0.06):
            lathe([(0.018, 0), (0.020, 0.006), (0.013, 0.012), (0.013, 0.085)], iron, "Cooker foot", 14, loc=(x, y, 0))
    box(OX, (y0 + y1) / 2 + 0.012, 0.085, w, y1 - y0 - 0.024, z1 - 0.115, enamel, 0.014, "Cooker body", 3)
    # hob: a shallow pressed tray with a raised lip
    rings = [[(OX + a, OY + b, z) for a, b in slab(w - q, y1 - y0 - q, 0.022, 5)] for q, z in ((-0.004, z1 - 0.030), (-0.004, z1 - 0.004), (0.004, z1 + 0.002), (0.022, z1), (0.034, z1 - 0.012))]
    loft(rings, enamel, "Hob", (False, True), 50)
    zb = z1 - 0.012
    for i, (bx, by, r) in enumerate(((-0.145, -0.135, 0.038), (0.145, -0.135, 0.030), (-0.145, 0.120, 0.030), (0.145, 0.120, 0.046))):
        cx, cy = OX + bx, OY + by
        lathe([(r + 0.028, 0.0), (r + 0.026, 0.0015), (r + 0.008, 0.0), (r + 0.004, 0.004)], steel, "Burner dish", 28, loc=(cx, cy, zb + 0.0005))
        lathe([(r * 0.75, 0.002), (r * 0.80, 0.012), (r, 0.014), (r, 0.020), (r * 0.86, 0.023), (0.0001, 0.024)], iron, "Burner", 28, loc=(cx, cy, zb))
        for k in range(4):                                     # pan supports
            a = math.pi / 4 + k * math.pi / 2
            c, s = math.cos(a), math.sin(a)
            curve([(cx + c * 0.105, cy + s * 0.105, zb + 0.003), (cx + c * 0.102, cy + s * 0.102, zb + 0.030), (cx + c * 0.085, cy + s * 0.085, zb + 0.034), (cx + c * 0.022, cy + s * 0.022, zb + 0.034)], 0.0036, iron, "Pan support", res=2, steps=3)
        curve([(cx + 0.106 * math.cos(a), cy + 0.106 * math.sin(a), zb + 0.0035) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], 0.0032, iron, "Support ring", res=1, closed=True, steps=2)
    # control panel, five knobs, a clock that has always said twelve
    box(OX, y0 - 0.004, 0.795, w - 0.01, 0.032, 0.080, enamel, 0.010, "Control panel", 3)
    for k, x in enumerate((-0.235, -0.165, -0.095, 0.095, 0.165, 0.235)):
        a = (0, 0, 0.9, 0, 0, 0)[k]
        lathe([(0.0215, 0), (0.0215, 0.003), (0.0175, 0.005), (0.0165, 0.017), (0.0150, 0.020), (0.0001, 0.0205)], black, "Cooker knob", 24, loc=(OX + x, y0 - 0.020, 0.835), rot=(math.pi / 2, 0, 0))
        small(OX + x - 0.007 * math.sin(a), y0 - 0.0405, 0.835 + 0.003, 0.0022, 0.0012, 0.011, cream, 0.0004, "Knob line", rot=(0, a, 0))
    lathe([(0.032, 0), (0.032, 0.004), (0.028, 0.006), (0.0275, 0.003)], steel, "Timer ring", 28, loc=(OX, y0 - 0.019, 0.835), rot=(math.pi / 2, 0, 0))
    lathe([(0.0275, 0.003), (0.0001, 0.003)], cream, "Timer face", 28, loc=(OX, y0 - 0.019, 0.835), rot=(math.pi / 2, 0, 0))
    small(OX, y0 - 0.0232, 0.835, 0.002, 0.0008, 0.021, black, 0, "Timer hand")
    # oven door with a dark window and a towel rail for a handle
    dy = y0 - 0.004
    box(OX, dy, 0.215, w - 0.012, 0.030, 0.565, enamel, 0.012, "Oven door", 3)
    box(OX, dy - 0.0145, 0.345, 0.34, 0.004, 0.24, black, 0.012, "Oven window", 3)
    small(OX, dy - 0.0165, 0.352, 0.325, 0.002, 0.226, phone_black, 0.008, "Oven glass")
    for s in (-1, 1):
        rod((OX + s * 0.235, dy - 0.014, 0.715), (OX + s * 0.235, dy - 0.052, 0.715), [(0, 0.011), (0.1, 0.011), (0.25, 0.007), (1, 0.007)], steel, "Handle post", 14)
    rail = lathe([(0.0001, -0.262), (0.008, -0.260), (0.0085, -0.25), (0.0085, 0.25), (0.008, 0.260), (0.0001, 0.262)], steel, "Oven rail", 16, loc=(OX, dy - 0.052, 0.715), rot=(0, math.pi / 2, 0))
    box(OX, dy + 0.002, 0.098, w - 0.012, 0.022, 0.108, enamel, 0.010, "Warming drawer", 3)
    small(OX, dy - 0.014, 0.170, 0.16, 0.014, 0.010, steel, 0.004, "Drawer pull")
    # splash panel at the back
    box(OX, y1 - 0.010, z1 - 0.01, w, 0.022, 0.13, enamel, 0.010, "Cooker back", 3)
    # tea towel, dropped over the rail
    ps = grid_cloth(lambda x, y: True, OX - 0.15, OX + 0.11, dy - 0.052 - 0.21, dy - 0.052 + 0.17, 0.013, 0.745, linen, "Tea towel")
    ps.rotation_euler = (0, 0, 0)
    wallb = box(OX, dy + 0.02, 0.1, 0.7, 0.066, 0.75, enamel, 0, "Stop")
    settle(ps, [rail, wallb], 60, thick=0.0022, stiff=5, bend=0.12)
    bpy.data.objects.remove(wallb)
    kettle(OX - 0.145, OY - 0.135, zb + 0.0375)
    pot(OX + 0.145, OY + 0.120, zb + 0.0375)
    use("kettle", (OX - 0.145, OY - 0.135, z1 + 0.12), (0.24, 0.22, 0.24), "Kettle", 1.4)
    use("pot", (OX + 0.145, OY + 0.120, z1 + 0.08), (0.26, 0.24, 0.18), "Mom’s soup", 1.5, "diet")


def kettle(x, y, z):
    e = []
    r = 0.098
    e.append(lathe([(0.0001, 0.001), (r - 0.010, 0.0), (r - 0.002, 0.003), (r + 0.002, 0.010), (r, 0.022), (r - 0.012, 0.060), (r - 0.030, 0.098), (r - 0.044, 0.116), (r - 0.050, 0.119), (0.044, 0.121)], enamel, "Kettle", 48))
    e.append(lathe([(0.0465, 0.119), (0.0470, 0.123), (0.040, 0.130), (0.020, 0.137), (0.0001, 0.139)], enamel, "Kettle lid", 36))
    e.append(lathe([(0.0055, 0.137), (0.0055, 0.144), (0.0115, 0.150), (0.0125, 0.157), (0.0085, 0.163), (0.0001, 0.165)], black, "Lid knob", 18))
    e.append(lathe([(r + 0.0022, 0.0068), (r + 0.0034, 0.010), (r + 0.0022, 0.0132)], black, "Kettle line", 48))
    e.append(curve([(0.075, 0, 0.050), (0.105, 0, 0.070), (0.125, 0, 0.098), (0.146, 0, 0.118)], [0.021, 0.0165, 0.0120, 0.0095], enamel, "Kettle spout", res=5))
    for s in (-1, 1):
        e.append(rod((s * 0.050, 0, 0.112), (s * 0.058, 0, 0.140), [(0, 0.006), (1, 0.005)], steel, "Handle ear", 10))
    e.append(curve([(-0.058, 0, 0.136), (-0.066, 0, 0.176), (-0.042, 0, 0.212), (0, 0, 0.224), (0.042, 0, 0.212), (0.066, 0, 0.176), (0.058, 0, 0.136)], [0.0035, 0.0035, 0.0045, 0.0045, 0.0045, 0.0035, 0.0035], steel, "Kettle handle", res=3))
    e.append(curve([(-0.036, 0, 0.2155), (0, 0, 0.2245), (0.036, 0, 0.2155)], [0.0095, 0.0105, 0.0095], pale, "Handle grip", res=5))
    move(e, M(x, y, z, 0, 0, math.radians(-128)))


def pot(x, y, z):
    r, h = 0.105, 0.115
    e = [lathe([(0.0001, 0.0), (r - 0.012, 0.0), (r - 0.002, 0.008), (r, 0.018), (r, h - 0.002), (r + 0.004, h), (r + 0.003, h + 0.003), (r - 0.002, h + 0.002), (r - 0.0035, h - 0.004), (r - 0.0035, 0.02), (0.0001, 0.010)], canm, "Soup pot", 44)]
    e.append(lathe([(0.0001, 0.045), (r - 0.004, 0.045)][::-1], soup_m, "Soup", 36))
    e.append(lathe([(r + 0.0035, h + 0.002), (r + 0.004, h + 0.005), (r - 0.012, h + 0.011), (0.05, h + 0.022), (0.0001, h + 0.026)], canm, "Pot lid", 40, loc=(0.030, 0.0, 0.004), rot=(0, -0.10, 0)))
    e.append(lathe([(0.006, 0.0), (0.006, 0.008), (0.014, 0.014), (0.014, 0.020), (0.0001, 0.024)], black, "Pot knob", 18, loc=(0.030 - 0.010, 0, h + 0.028), rot=(0, -0.10, 0)))
    for s in (-1, 1):
        e.append(curve([(s * (r - 0.002), -0.030, h - 0.022), (s * (r + 0.026), -0.026, h - 0.018), (s * (r + 0.026), 0.026, h - 0.018), (s * (r - 0.002), 0.030, h - 0.022)], 0.0055, black, "Pot ear", res=3))
    e.append(curve([(-r + 0.030, 0.012, 0.055), (-r + 0.004, 0.006, h + 0.004), (-r - 0.075, -0.012, h + 0.080), (-r - 0.090, -0.016, h + 0.088)], [0.004, 0.004, 0.0065, 0.004], pale, "Spoon in the pot", res=3))
    move(e, M(x, y, z, 0, 0, 0.5))


def bluetin():
    """Round, blue, dented. Something small slides about inside it."""
    x, y, z = 3.665, 4.265, 1.757
    r, h = 0.088, 0.066
    ps = [lathe([(0.0001, 0.0015), (r - 0.004, 0.0015), (r - 0.002, 0.0), (r, 0.0008), (r, 0.0020)], canm, "Blue tin base", 56)]
    ps.append(wrap(TINS["blueside"], r, 0.0018, h - 0.018, litho, "Blue tin side", Matrix.Identity(4), n=56))
    lx = r + 0.0014
    ps.append(lathe([(r, h - 0.0185), (lx, h - 0.0185), (lx + 0.0004, h - 0.017), (lx, h - 0.0155)], canm, "Lid roll", 56))
    ps.append(wrap([TINS["blueside"][0], TINS["blueside"][1] + 0.002, TINS["blueside"][0] + 0.02, TINS["blueside"][1] + 0.006], lx, h - 0.0155, h - 0.003, litho, "Blue tin lid side", Matrix.Identity(4), n=56))
    ps.append(lathe([(lx, h - 0.003), (lx - 0.0008, h - 0.0008), (lx - 0.003, h)], cloths[1], "Lid shoulder", 56))
    b = TINS["bluelid"]
    ps.append(disc(b, lx - 0.003, h, litho, "Blue tin lid", Matrix.Identity(4), 56))
    at = M(x, y + 0.075, z + lx * math.cos(0.16) + 0.001, math.pi / 2 - 0.16, 0, 0) @ M(0, 0, 0, 0, 0, 0.12)          # on its edge at the back of the shelf, lid to the room
    move(ps, at)
    c = tuple(at @ Vector((0, 0, h / 2)))
    node("tin.blue", ps, c)
    use("tin.blue", c, (0.20, 0.12, 0.20), "Blue tin", 1.7, "bird", "tin.blue", True)


def cabinet():
    """The wall cupboard over the stove, glazed, so the blue can be seen from the door."""
    x0, x1, y0, z0, z1 = 3.47, 4.43, 4.10, 1.735, 2.335
    cx, w, d = (x0 + x1) / 2, x1 - x0, D - y0
    ins = []
    for x in (x0 + 0.011, x1 - 0.011):
        ins.append(small(x, y0 + d / 2, z0, 0.022, d, z1 - z0, paint, 0.003, "Cabinet side"))
    for z in (z0, z1 - 0.022):
        ins.append(small(cx, y0 + d / 2, z, w, d, 0.022, paint, 0.003, "Cabinet board"))
    ins.append(small(cx, D - 0.006, z0, w, 0.010, z1 - z0, enamel, 0, "Cabinet back"))
    ins.append(small(cx, y0 + d / 2 + 0.01, z0 + 0.300, w - 0.04, d - 0.03, 0.016, paint, 0.002, "Cabinet shelf"))
    box(cx, y0 + d / 2 - 0.012, z1, w + 0.05, d + 0.024, 0.030, paint, 0.010, "Cabinet cornice", 3)
    zs = z0 + 0.022
    # low shelf: the tin, tea, a jug; high shelf: glasses, plates, the good cups
    ins.append(lathe([(0.0001, 0), (0.040, 0), (0.041, 0.002), (0.041, 0.095), (0.0425, 0.096), (0.0425, 0.112), (0.040, 0.115), (0.0001, 0.115)], canm, "Tea tin", 32, loc=(3.90, 4.27, zs)))
    ins.append(wrap(TINS["tea"], 0.0414, 0.003, 0.094, litho, "Tea label", M(3.90, 4.27, zs, 0, 0, -2.5), n=32))
    ins += jug(4.05, 4.26, zs, 0.6)
    for k in range(4):
        gx = 4.21 + (k % 2) * 0.085
        ins.append(lathe([(0.0001, 0.004), (0.026, 0.004), (0.028, 0.0), (0.030, 0.002), (0.034, 0.098), (0.0325, 0.099), (0.0285, 0.010), (0.0001, 0.010)], clear, "Tumbler", 32, 80, loc=(gx, 4.22 + 0.085 * (k // 2), zs)))
    zt = z0 + 0.316
    for k in range(6):
        ins.append(lathe([(0.0001, 0.0), (0.055, 0.0), (0.060, 0.003), (0.098, 0.012), (0.100, 0.014), (0.097, 0.0145), (0.060, 0.006), (0.0001, 0.005)], cream if k != 3 else blue, "Plate", 36, loc=(3.63 + rng.uniform(-0.002, 0.002), 4.26, zt + k * 0.0066)))
    for k in range(3):
        lathe_at = (3.84 + k * 0.12, 4.23 + 0.035 * (k % 2), zt)
        ins += cup(*lathe_at, 0.6 + k)
    for k in range(4):
        ins.append(lathe([(0.030, 0.0), (0.032, 0.004), (0.062, 0.030), (0.070, 0.048), (0.067, 0.049), (0.058, 0.032), (0.028, 0.008), (0.0001, 0.007)], blue if k < 3 else cream, "Bowl", 32, loc=(4.28, 4.26, zt + k * 0.0125)))
    node("cupboard.tin.inside", ins)
    mid = cx
    for s, a, b in ((-1, x0 + 0.004, mid - 0.0015), (1, mid + 0.0015, x1 - 0.004)):
        q, y, rail = [], y0 - 0.020, 0.050
        for x in (a + rail / 2, b - rail / 2):
            q.append(box(x, y + 0.010, z0 + 0.004, rail, 0.020, z1 - z0 - 0.008, paint, 0.004, "Glazed door"))
        for z in (z0 + 0.004, z1 - 0.004 - rail):
            q.append(box((a + b) / 2, y + 0.0102, z, b - a - 2 * rail, 0.0196, rail, paint, 0.004, "Glazed door"))
        q.append(small((a + b) / 2, y + 0.0102, z0 + 0.300, b - a - 2 * rail, 0.014, 0.014, paint, 0.003, "Glazed bar"))
        q.append(box((a + b) / 2, y + 0.012, z0 + rail, b - a - 2 * rail + 0.01, 0.003, z1 - z0 - 2 * rail, clear, 0, "Cabinet glass"))
        q.append(knob(b - 0.024 if s < 0 else a + 0.024, y, z0 + 0.16, k=0.8))
        hx = a if s < 0 else b
        for z in (z0 + 0.09, z1 - 0.12):
            q.append(tube([(hx, y - 0.002, z), (hx, y - 0.002, z + 0.05)], 0.0045, brass, "Hinge", res=2))
        door("cupboard.tin." + ("l" if s < 0 else "r"), q, (hx, y, z0), -104 if s < 0 else 104, ((b - a) * -s, 0), "cupboard.tin", "Cupboard", None, "cupboard_open", partner="cupboard.tin." + ("r" if s < 0 else "l"))
    use("cupboard.tin", (cx, y0 - 0.02, (z0 + z1) / 2), (w, 0.10, z1 - z0), "Cupboard", 1.7)
    # rail with hooks under it: ladle, slice, whisk, a sieve
    tube([(x0 + 0.03, D - 0.045, 1.63), (x1 - 0.03, D - 0.045, 1.63)], 0.005, steel, "Utensil rail", res=3)
    for x in (x0 + 0.08, x1 - 0.08):
        tube([(x, D - 0.012, 1.63), (x, D - 0.045, 1.63)], 0.004, steel, "Rail arm", res=2)

    def hang(x, L, m=steel):
        curve([(x, D - 0.045, 1.636), (x, D - 0.051, 1.632), (x, D - 0.050, 1.612), (x, D - 0.045, 1.604)], 0.0014, steel, "S hook", res=1, steps=3)
        return rod((x, D - 0.045, 1.606), (x, D - 0.043, 1.606 - L), [(0, 0.0045), (0.35, 0.0052), (0.5, 0.0030), (1, 0.0028)], m, "Utensil handle", 10)
    hang(3.58, 0.24)
    v, f = ball((0, 0, 0), 0.040, 8, 20)
    ld = mesh([(p[0], p[1], p[2]) for p in v if p[2] <= 0.006], [q for q in f if max(q) < sum(1 for p in v if p[2] <= 0.006)], steel, "Ladle bowl", smooth=180, loc=(3.58, D - 0.062, 1.348), rot=(0.9, 0, 0))
    ld.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0015
    hang(3.70, 0.21, pale)
    small(3.70, D - 0.043, 1.31, 0.062, 0.004, 0.095, pale, 0.002, "Slice")
    hang(3.98, 0.12, pale)
    for k in range(7):
        a = math.pi * k / 7
        curve([(3.98, D - 0.043, 1.49), (3.98 + 0.026 * math.cos(a), D - 0.050 + 0.018 * math.sin(a), 1.43), (3.98 + 0.030 * math.cos(a), D - 0.050 + 0.020 * math.sin(a), 1.385), (3.98, D - 0.047, 1.345), (3.98 - 0.030 * math.cos(a), D - 0.050 - 0.012 * math.sin(a), 1.385), (3.98 - 0.026 * math.cos(a), D - 0.050 - 0.010 * math.sin(a), 1.43), (3.98, D - 0.043, 1.49)], 0.0009, steel, "Whisk wire", res=0, steps=3)
    hang(4.20, 0.05, steel)
    lathe([(0.070, 0.0), (0.072, 0.002), (0.070, 0.004)], steel, "Sieve rim", 32, loc=(4.20, D - 0.030, 1.485), rot=(math.pi / 2, 0, 0))
    lathe([(0.069, 0.0), (0.060, 0.010), (0.035, 0.016), (0.0001, 0.018)], canm, "Sieve", 28, loc=(4.20, D - 0.032, 1.485), rot=(math.pi / 2, 0, 0))


def cup(x, y, z, turn=0.0, m=None, saucer=False):
    m = m or cream
    e = []
    if saucer:
        e.append(lathe([(0.0001, 0.002), (0.026, 0.002), (0.028, 0.0), (0.032, 0.0), (0.050, 0.008), (0.072, 0.015), (0.0735, 0.017), (0.071, 0.0175), (0.048, 0.011), (0.030, 0.005), (0.0001, 0.0045)], m, "Saucer", 40))
    b = 0.0045 if saucer else 0
    e.append(lathe([(0.0001, b + 0.003), (0.019, b + 0.003), (0.020, b), (0.024, b), (0.025, b + 0.005), (0.036, b + 0.022), (0.0415, b + 0.048), (0.0425, b + 0.066), (0.0415, b + 0.0672), (0.0400, b + 0.066), (0.0390, b + 0.048), (0.033, b + 0.022), (0.018, b + 0.009), (0.0001, b + 0.008)], m, "Cup", 36))
    e.append(curve([(0.0400, 0, b + 0.054), (0.0600, 0, b + 0.057), (0.0665, 0, b + 0.044), (0.0580, 0, b + 0.029), (0.0370, 0, b + 0.024)], [0.0034, 0.0032, 0.0030, 0.0030, 0.0036], m, "Cup handle", res=3))
    e.append(lathe([(0.0427, b + 0.0605), (0.0430, b + 0.0615), (0.0428, b + 0.0625)], cloths[1], "Cup line", 36))
    return move(e, M(x, y, z, 0, 0, turn))


def pots_by_stove():
    """The narrow bit of worktop between stove and fridge."""
    small(4.285, D - 0.300, 0.0, 0.33, 0.58, TOP - 0.040, paint, 0.004, "Filler unit")
    ps = front(4.125, 4.445, 0.134, TOP - 0.08, 3.795)
    ps.append(knob(4.42, 3.795, 0.62))
    box(4.285, D - 0.315, TOP - 0.040, 0.345, 0.63, 0.040, stone, 0.006, "Worktop end piece", 3)
    x, y = 4.225, 4.245                                        # crock of wooden spoons, as in the painting
    lathe([(0.0001, 0.0), (0.052, 0.0), (0.055, 0.004), (0.055, 0.140), (0.058, 0.146), (0.057, 0.151), (0.053, 0.150), (0.050, 0.142), (0.050, 0.01), (0.0001, 0.008)], cream, "Spoon crock", 44, loc=(x, y, TOP))
    for k, (a, L, kind) in enumerate(((0.3, 0.30, 0), (1.6, 0.27, 1), (2.7, 0.31, 0), (4.0, 0.26, 2), (5.1, 0.29, 1), (5.9, 0.24, 0))):
        c, s = math.cos(a), math.sin(a)
        p0, p1 = Vector((x - c * 0.030, y - s * 0.030, TOP + 0.012)), Vector((x + c * 0.075, y + s * 0.060, TOP + L * 0.80))
        rod(p0, p1, [(0, 0.0050), (0.9, 0.0045), (1, 0.0062)], pale if k % 3 else oak, "Wooden spoon", 9)
        d = (p1 - p0).normalized()
        q = p1 + d * 0.028
        if kind == 1:
            o = small(0, 0, -0.035, 0.046, 0.0055, 0.075, pale, 0.0025, "Spatula")
            o.matrix_world = Matrix.Translation(q) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(k, 4, "Z")
        else:
            v, f = ball((0, 0, 0), 0.026, 7, 14, 1.35)
            o = mesh([(p[0], p[1] * 0.28 + 0.10 * abs(p[0]) , p[2]) for p in v], f, pale if k % 3 else oak, "Spoon head", smooth=180)
            o.matrix_world = Matrix.Translation(q) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(k * 1.3, 4, "Z")
    cup(4.345, 4.12, TOP, 2.3, blue)
    box(4.345, D - 0.040, TOP, 0.17, 0.018, 0.27, pale, 0.012, "Chopping board", 3).rotation_euler = (-0.075, 0, 0)
    lathe([(0.0001, 0), (0.030, 0), (0.0325, 0.004), (0.0325, 0.082), (0.026, 0.092), (0.026, 0.098)], clear, "Salt jar", 24, loc=(4.19, 4.08, TOP))
    lathe([(0.0275, 0.092), (0.0275, 0.108), (0.0001, 0.110)], canm, "Salt lid", 24, loc=(4.19, 4.08, TOP))
    lathe([(0.0001, 0.004), (0.0305, 0.004), (0.0305, 0.050), (0.0001, 0.054)], cream, "Salt", 24, loc=(4.19, 4.08, TOP))


# ---------------------------------------------------------------- the fridge
FX0, FX1, FY0, FZ1 = 4.505, 5.115, 3.800, 1.60


def fridge():
    cx, w = (FX0 + FX1) / 2, FX1 - FX0
    body = []
    t = 0.045
    yb = D - 0.03
    for x in (FX0 + t / 2, FX1 - t / 2):
        box(x, (FY0 + yb) / 2, 0.06, t, yb - FY0, FZ1 - 0.06, enamel, 0.018, "Fridge side", 4)
    ins = [small(x, (FY0 + yb) / 2, 0.14, 0.004, yb - FY0 - 0.02, FZ1 - 0.22, cream, 0, "Fridge lining") for x in (FX0 + t + 0.001, FX1 - t - 0.001)]
    box(cx, (FY0 + yb) / 2, FZ1 - 0.075, w, yb - FY0, 0.075, enamel, 0.030, "Fridge top", 5)
    box(cx, (FY0 + yb) / 2, 0.06, w - 0.01, yb - FY0, 0.08, enamel, 0.008, "Fridge foot", 2)
    box(cx, yb - 0.02, 0.10, w - 0.01, 0.04, FZ1 - 0.13, enamel, 0.004, "Fridge back", 1)
    ins.append(small(cx, yb - 0.043, 0.14, w - 2 * t, 0.004, FZ1 - 0.22, cream, 0, "Fridge lining"))
    ins += [small(cx, (FY0 + yb) / 2 - 0.01, 0.139, w - 2 * t, yb - FY0 - 0.06, 0.004, cream, 0, "Fridge lining"), small(cx, (FY0 + yb) / 2 - 0.01, FZ1 - 0.080, w - 2 * t, yb - FY0 - 0.06, 0.004, cream, 0, "Fridge lining")]
    for s in (-1, 1):
        small(cx + s * 0.24, FY0 + 0.05, 0, 0.04, 0.04, 0.062, black, 0.004, "Fridge leg")
    # wire shelves
    for z in (0.44, 0.74, 1.04, 1.30):
        ins += [tube([(FX0 + t + 0.006, y, z), (FX1 - t - 0.006, y, z)], 0.0026, steel, "Shelf wire", res=1) for y in np.linspace(FY0 + 0.05, yb - 0.06, 11)]
        ins += [tube([(x, FY0 + 0.05, z - 0.004), (x, yb - 0.06, z - 0.004)], 0.0030, steel, "Shelf wire", res=1) for x in (FX0 + t + 0.03, cx, FX1 - t - 0.03)]
    zz = 1.0435
    # Milk. Behind it, a mug with a saucer over it.
    mk = [lathe([(0.0001, 0.002), (0.034, 0.002), (0.038, 0.006), (0.038, 0.130), (0.030, 0.165), (0.0175, 0.190), (0.0165, 0.215), (0.019, 0.218), (0.019, 0.226), (0.016, 0.227)], clear, "Milk bottle", 28, loc=(4.70, FY0 + 0.14, zz)),
          lathe([(0.0340, 0.0035), (0.0385, 0.007), (0.0385, 0.130), (0.0345, 0.148), (0.0001, 0.1485)], cream, "Milk", 28, loc=(4.70, FY0 + 0.14, zz)),
          lathe([(0.0195, 0.219), (0.0200, 0.222), (0.0195, 0.230), (0.0001, 0.231)], cloths[0], "Milk cap", 20, loc=(4.70, FY0 + 0.14, zz))]
    slide("milk", mk, (0.13, -0.02, 0), "milk", "Milk", "cutlery")
    use("milk", (4.70, FY0 + 0.14, zz + 0.11), (0.09, 0.09, 0.24), "Milk", 1.3)
    ins += cup(4.70, FY0 + 0.275, zz, -0.8, blue)
    ins.append(lathe([(0.071, 0.0), (0.0735, 0.0015), (0.050, 0.009), (0.030, 0.014), (0.028, 0.018), (0.0001, 0.017)], cream, "Saucer lid", 36, loc=(4.70, FY0 + 0.275, zz + 0.0665)))
    use("mug", (4.70, FY0 + 0.275, zz + 0.05), (0.13, 0.10, 0.11), "A mug, for you", 1.4, "diet")
    ins.append(lathe([(0.0001, 0), (0.06, 0), (0.075, 0.03), (0.078, 0.06), (0.074, 0.06), (0.056, 0.006), (0.0001, 0.005)], cream, "Leftovers bowl", 32, loc=(4.92, FY0 + 0.22, zz)))
    ins.append(lathe([(0.0785, 0.058), (0.0785, 0.062), (0.0001, 0.064)], canm, "Foil", 32, loc=(4.92, FY0 + 0.22, zz)))
    lemons = [ball((4.66 + 0.055 * k, FY0 + 0.18 + 0.03 * (k % 2), 0.7435 + 0.028), 0.027, 8, 12, 1.0) for k in range(3)]
    ins.append(soup(lemons, oilskin, "Lemons"))
    for k, m in enumerate((cloths[0], cloths[3], cloths[2])):
        ins.append(lathe([(0.0001, 0), (0.030, 0), (0.032, 0.004), (0.032, 0.075), (0.027, 0.085)], clear, "Jar", 20, loc=(4.84 + 0.07 * k, FY0 + 0.24 - 0.02 * k, 0.7435)))
        ins.append(lathe([(0.0001, 0.003), (0.030, 0.004), (0.030, 0.060 - 0.014 * k), (0.0001, 0.061 - 0.014 * k)], m, "Jam", 20, loc=(4.84 + 0.07 * k, FY0 + 0.24 - 0.02 * k, 0.7435)))
        ins.append(lathe([(0.0290, 0.084), (0.0290, 0.098), (0.0001, 0.099)], canm if k else brass, "Jar lid", 20, loc=(4.84 + 0.07 * k, FY0 + 0.24 - 0.02 * k, 0.7435)))
    ins.append(small(cx, FY0 + 0.24, 0.15, w - 0.14, 0.36, 0.17, clear, 0, "Crisper"))
    greens = []
    for k in range(16):
        v, f = ball((cx + rng.uniform(-0.17, 0.17), FY0 + 0.14 + rng.uniform(0, 0.2), 0.19 + rng.uniform(0, 0.06)), rng.uniform(0.028, 0.045), 5, 8, 0.8)
        greens.append(([(p[0] + rng.uniform(-0.006, 0.006), p[1] + rng.uniform(-0.006, 0.006), p[2]) for p in v], f))
    ins.append(soup(greens, leaf, "Greens"))
    ins.append(lathe([(0.0001, -0.022), (0.013, -0.018), (0.015, -0.006), (0.010, 0.004)], fridge_bulb, "Fridge bulb", 16, loc=(cx, yb - 0.09, FZ1 - 0.090)))
    light("point", (cx, FY0 + 0.26, FZ1 - 0.13), 3000, 2.6, "lit", 0.02)
    node("fridge.inside", ins)
    # the door: one pressed sheet, round at every edge, a chrome handle that latches
    dw, dh, dz = w, FZ1 - 0.155, 0.145
    rings = []
    for q, y in ((0.0, FY0 - 0.004), (0.0, FY0 - 0.034), (-0.004, FY0 - 0.046), (-0.012, FY0 - 0.055), (-0.026, FY0 - 0.060), (-0.075, FY0 - 0.0632)):
        rings.append([(cx - a, y, dz + dh / 2 + b) for a, b in slab(dw + 2 * q, dh + 2 * q, max(0.006, 0.045 + q), 7)])
    ps = [loft(rings, enamel, "Fridge door", (True, True), 60)]
    ps.append(box(cx, FY0 - 0.003, dz + 0.02, dw - 0.05, 0.010, dh - 0.04, black, 0.004, "Door seal", 1))
    ps.append(small(cx, FY0 + 0.003, dz + 0.05, dw - 2 * t - 0.03, 0.012, dh - 0.10, cream, 0.004, "Door lining"))
    for z in (0.32, 0.80, 1.22):
        ps.append(small(cx, FY0 + 0.040, z, dw - 2 * t - 0.05, 0.070, 0.012, cream, 0.003, "Door shelf"))
        ps.append(tube([(FX0 + t + 0.04, FY0 + 0.012, z + 0.07), (FX0 + t + 0.04, FY0 + 0.074, z + 0.07), (FX1 - t - 0.04, FY0 + 0.074, z + 0.07), (FX1 - t - 0.04, FY0 + 0.012, z + 0.07)], 0.003, steel, "Door rail", res=2))
    for k in range(5):
        v, f = ball((4.62 + k * 0.05, FY0 + 0.036, 1.232 + 0.024), 0.020, 7, 10, 1.25)
        ps.append(mesh(v, f, cream if k % 2 else enamel, "Egg", smooth=180))
    ps.append(lathe([(0.0001, 0), (0.028, 0), (0.030, 0.004), (0.030, 0.14), (0.013, 0.19), (0.013, 0.235), (0.015, 0.236), (0.015, 0.25), (0.0001, 0.251)], cloths[2], "Wine", 22, loc=(4.98, FY0 + 0.040, 0.332)))
    hz = 0.98
    ps.append(box(FX0 + 0.055, FY0 - 0.066, hz - 0.055, 0.030, 0.012, 0.13, steel, 0.005, "Latch plate", 3))
    ps.append(curve([(FX0 + 0.055, FY0 - 0.072, hz + 0.045), (FX0 + 0.055, FY0 - 0.100, hz + 0.036), (FX0 + 0.057, FY0 - 0.108, hz + 0.004), (FX0 + 0.060, FY0 - 0.104, hz - 0.055), (FX0 + 0.062, FY0 - 0.094, hz - 0.095)], [0.010, 0.0105, 0.0095, 0.0085, 0.0070], steel, "Fridge handle", res=5))
    fy = FY0 - 0.0648

    def stick(name, x, z, w_, h_, a=0.0, curl=0.006, mags=1):
        q = sheet(PAPERS[name], w_, h_, pages, "Fridge " + name, M(x, fy - 0.0012, z, 0, a, 0), 6, 4, 0.0008, curl)
        for k in range(mags):
            mx = x + (0 if mags == 1 else (-1 if k == 0 else 1) * w_ * 0.36)
            col = (cloths[0], blue, brass, black, leaf)[(len(name) + k) % 5]
            q.append(lathe([(0.0088, 0), (0.0092, 0.002), (0.0088, 0.0050), (0.0070, 0.0064), (0.0001, 0.0068)], col, "Magnet", 20, loc=(mx, fy - 0.0016, z + h_ * 0.5 - 0.004), rot=(math.pi / 2, 0, 0)))
        return q
    ps += stick("ferry", 4.66, 1.335, 0.105, 0.153, -0.02)
    ps += stick("photo_ferry", 4.845, 1.400, 0.120, 0.090, 0.05)
    ps += stick("october", 5.000, 1.330, 0.120, 0.156, 0.015, mags=2)
    ps += stick("photo_light", 4.800, 1.275, 0.118, 0.088, -0.07)
    ps += stick("list", 4.93, 1.075, 0.088, 0.147, 0.04, 0.014)
    ps += stick("photo_marlow", 4.765, 1.130, 0.120, 0.090, 0.03)
    ps += stick("film", 4.83, 0.965, 0.205, 0.035, -0.10, 0.004, 2)
    ps += stick("photo_harbour", 5.005, 0.905, 0.110, 0.082, -0.04)
    ps += stick("recipe", 4.80, 0.860, 0.130, 0.082, 0.02, 0.010)
    door("fridge", ps, (FX1 - 0.004, FY0 - 0.03, 0.15), 91, (-(w - 0.008), 0), "fridge", "Fridge", None, "fridge_open", 0.15)
    use("fridge", (FX0 + 0.07, FY0 - 0.09, hz), (0.20, 0.14, 0.40), "Fridge", 1.6)
    use("fridge.pictures", (4.83, FY0 - 0.08, 1.15), (0.44, 0.10, 0.62), "Things she kept", 1.6)
    sound("fridge", (cx, D - 0.2, 0.4), "loop_fridge", 0.5)
    # on top: a small radio, a basket of onions
    z = FZ1
    box(4.70, 4.10, z, 0.27, 0.10, 0.165, cloths[0], 0.018, "Radio", 4)
    box(4.655, 4.047, z + 0.022, 0.150, 0.004, 0.120, cream, 0.008, "Radio cloth", 3)
    for k in range(9):
        small(4.655, 4.0435, z + 0.034 + k * 0.0115, 0.136, 0.003, 0.0035, brass, 0.0008, "Radio slat")
    lathe([(0.026, 0), (0.026, 0.004), (0.022, 0.010), (0.0001, 0.011)], cream, "Radio dial", 28, loc=(4.785, 4.050, z + 0.105), rot=(math.pi / 2, 0, 0))
    lathe([(0.009, 0), (0.009, 0.010), (0.0001, 0.011)], brass, "Radio knob", 16, loc=(4.785, 4.050, z + 0.045), rot=(math.pi / 2, 0, 0))
    curve([(4.60, 4.10, z + 0.163), (4.60, 4.10, z + 0.192), (4.70, 4.10, z + 0.200), (4.80, 4.10, z + 0.192), (4.80, 4.10, z + 0.163)], 0.005, hide, "Radio strap", res=2)
    tube([(4.815, 4.13, z + 0.16), (4.90, 4.18, z + 0.46)], 0.0018, steel, "Aerial", res=1)
    basket(4.985, 4.12, z, 0.110, 0.095)
    onions = [ball((4.985 + 0.05 * math.cos(a), 4.12 + 0.05 * math.sin(a), z + 0.075 + 0.02 * (k % 2)), 0.031, 8, 12, 0.92) for k, a in enumerate((0.2, 1.7, 3.1, 4.6))]
    soup(onions, cloths[3], "Onions", 180)


def basket(x, y, z, r, h):
    """A round wire basket, the kind eggs came home in."""
    for k, t in enumerate((0.0, 0.33, 0.66, 1.0)):
        q = r * (0.72 + 0.28 * t)
        curve([(x + q * math.cos(a), y + q * math.sin(a), z + 0.003 + (h - 0.005) * t) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], 0.0030 if t == 1 else 0.0017, steel, "Basket ring", res=1, closed=True, steps=2)
    for k in range(18):
        a = 2 * math.pi * k / 18
        c, q = math.cos(a), math.sin(a)
        tube([(x, y, z + 0.0035), (x + c * r * 0.72, y + q * r * 0.72, z + 0.0035), (x + c * r, y + q * r, z + h)], 0.0013, steel, "Basket wire", res=0)


def jug(x, y, z, turn):
    e = [lathe([(0.0001, 0.003), (0.036, 0.003), (0.038, 0.0), (0.041, 0.003), (0.056, 0.035), (0.060, 0.065), (0.052, 0.105), (0.042, 0.135), (0.045, 0.165), (0.050, 0.178), (0.047, 0.178), (0.039, 0.140), (0.050, 0.100), (0.056, 0.065), (0.040, 0.012), (0.0001, 0.008)], cream, "Jug", 32)]
    for v in e[0].data.vertices:                               # pulled into a lip by a thumb
        k = max(0, (v.co.z - 0.145) / 0.033) * max(0, v.co.x / 0.05) ** 5
        v.co.x += 0.016 * k
        v.co.z += 0.007 * k
    e.append(curve([(-0.042, 0, 0.150), (-0.078, 0, 0.158), (-0.094, 0, 0.115), (-0.080, 0, 0.066), (-0.056, 0, 0.050)], [0.0058, 0.0055, 0.0050, 0.0052, 0.0060], cream, "Jug handle", res=3))
    e += [lathe([(0.0605, 0.060), (0.0612, 0.063), (0.0605, 0.066)], blue, "Jug line", 32), lathe([(0.0585, 0.050), (0.0592, 0.052), (0.0588, 0.054)], blue, "Jug line", 32)]
    return move(e, M(x, y, z, 0, 0, turn))


def boot(x, y, turn, k):
    """A wellington. Toe toward +x. One leans on the other."""
    rings = []
    for px, z, a, b in ((0.030, 0.000, 0.128, 0.044), (0.030, 0.014, 0.131, 0.047), (0.029, 0.018, 0.127, 0.044), (0.026, 0.045, 0.118, 0.043), (0.002, 0.072, 0.088, 0.041), (-0.034, 0.095, 0.056, 0.041), (-0.046, 0.125, 0.049, 0.041), (-0.046, 0.180, 0.050, 0.044), (-0.044, 0.250, 0.056, 0.051), (-0.042, 0.310, 0.060, 0.056), (-0.042, 0.318, 0.062, 0.058), (-0.042, 0.330, 0.062, 0.058), (-0.042, 0.331, 0.057, 0.053), (-0.044, 0.250, 0.052, 0.047), (-0.046, 0.130, 0.044, 0.036)):
        ring_ = []
        for t in np.linspace(0, 2 * math.pi, 22, endpoint=False):
            c, q = math.cos(t), math.sin(t)
            n = 0.80 if z < 0.05 else 1.0
            crease = 0.0025 * math.sin(z * 260 + 2 * c) if 0.08 < z < 0.17 else 0
            ring_.append((px + (a + crease) * math.copysign(abs(c) ** n, c), (b * (1 - 0.12 * (c < 0) * (z < 0.05)) + crease) * math.copysign(abs(q) ** n, q), z))
        rings.append(ring_)
    e = [loft(rings, cloths[2], "Boot", (True, True), 60)]
    e.append(small(-0.042, -0.058 if k else 0.058, 0.285, 0.022, 0.004, 0.012, steel, 0.002, "Boot buckle"))
    move(e, M(x, y, 0, 0.045 * (1 if k else -0.2), 0, turn))


def cine_camera(x, y, z, turn):
    """Her clockwork sixteen-millimetre camera: turret of three lenses, a winding key, worn leather."""
    e = [box(0, 0.0, 0, 0.066, 0.115, 0.170, hide, 0.012, "Camera body", 4), small(0, 0.0, 0.004, 0.0675, 0.092, 0.006, steel, 0.002, "Camera trim"), small(0, 0.0, 0.158, 0.0675, 0.092, 0.005, steel, 0.002, "Camera trim")]
    e.append(box(0, -0.060, 0.058, 0.060, 0.012, 0.094, steel, 0.005, "Camera face", 3))
    c = (0.0, -0.066, 0.104)
    e.append(lathe([(0.030, 0), (0.030, 0.004), (0.027, 0.006), (0.0001, 0.006)], canm, "Turret", 32, loc=c, rot=(math.pi / 2, 0, 0)))
    for a, L in ((1.57, 0.044), (3.66, 0.026), (5.76, 0.030)):
        q = (c[0] + 0.0165 * math.cos(a), c[1] - 0.005, c[2] + 0.0165 * math.sin(a))
        e.append(lathe([(0.0095, 0), (0.0095, L * 0.35), (0.0118, L * 0.40), (0.0118, L * 0.70), (0.0105, L * 0.74), (0.0125, L), (0.0105, L), (0.0085, L * 0.90)], black, "Lens", 20, loc=q, rot=(math.pi / 2, 0, 0)))
        e.append(lathe([(0.0088, L * 0.90), (0.005, L * 0.93), (0.0001, L * 0.94)], phone_black, "Lens glass", 16, loc=q, rot=(math.pi / 2, 0, 0)))
        e.append(lathe([(0.0119, L * 0.50), (0.0123, L * 0.52), (0.0123, L * 0.58), (0.0119, L * 0.60)], steel, "Lens ring", 20, loc=q, rot=(math.pi / 2, 0, 0)))
    e.append(lathe([(0.022, 0), (0.022, 0.003), (0.008, 0.005), (0.006, 0.012), (0.0001, 0.013)], steel, "Winder plate", 24, loc=(0.033, 0.012, 0.075), rot=(0, math.pi / 2, 0)))
    e.append(small(0.047, 0.012, 0.050, 0.004, 0.012, 0.052, steel, 0.0018, "Winding key", rot=(0.5, 0, 0)))
    e.append(rod((0.020, -0.066, 0.176), (0.020, 0.056, 0.176), [(0, 0.0001), (0, 0.0085), (0.08, 0.0085), (0.12, 0.0068), (0.9, 0.0068), (0.92, 0.009), (1, 0.009), (1, 0.0001)], canm, "Viewfinder", 16))
    e.append(curve([(-0.012, 0.050, 0.166), (-0.012, 0.045, 0.192), (-0.012, 0.0, 0.200), (-0.012, -0.045, 0.192), (-0.012, -0.050, 0.166)], 0.0048, hide, "Camera strap", res=2))
    move(e, M(x, y, z, 0, 0, turn))


# ---------------------------------------------------------------- shelves, plants
def heart(L, w, fold=0.25, droop=0.25):
    """One pothos leaf: root at 0, pointing +x, lying in x-y, folded along its rib."""
    pts = [(0.0, 0.0), (-0.10, 0.30), (0.06, 0.48), (0.32, 0.50), (0.62, 0.33), (0.86, 0.12), (1.0, 0.0)]
    v = [(p * L, 0.0, -droop * L * max(0, p) ** 2) for p, _ in ((0, 0), (0.06, 0), (0.32, 0), (0.62, 0), (0.86, 0), (1.0, 0))]
    n = len(v)
    f = []
    for s in (1, -1):
        b = len(v)
        side = [(p * L, s * q * w, fold * q * w - droop * L * max(0, p) ** 2) for p, q in pts[1:6]]
        v += side
        m = [(0, b, b + 1, 1), (1, b + 1, b + 2, 2), (2, b + 2, b + 3, 3), (3, b + 3, b + 4, 4)]
        f += [q if s < 0 else q[::-1] for q in m]
        f.append((4, b + 4, 5) if s < 0 else (5, b + 4, 4))
    return v, f


def lay_leaf(at, way, L, w, up=(0, 0, 1), roll=0.0, droop=0.25):
    v, f = heart(L, w, 0.25, droop)
    d = Vector(way).normalized()
    u = Vector(up)
    s = u.cross(d)
    s = s.normalized() if s.length > 1e-3 else Vector((1, 0, 0))
    n = d.cross(s).normalized()
    s, n = s * math.cos(roll) + n * math.sin(roll), n * math.cos(roll) - s * math.sin(roll)
    a = Vector(at)
    return [tuple(a + d * p[0] + s * p[1] + n * p[2]) for p in v], f


def pothos(x, y, z, vines, seed=2, room=-1):
    r = random.Random(seed)
    leaves, spare = [], []
    lathe([(0.0001, 0.0), (0.052, 0.0), (0.054, 0.003), (0.070, 0.105), (0.078, 0.107), (0.079, 0.128), (0.074, 0.130), (0.070, 0.112), (0.0001, 0.108)], clay, "Plant pot", 36, loc=(x, y, z))
    lathe([(0.0001, 0.114), (0.068, 0.110)][::-1], soil, "Plant soil", 24, loc=(x, y, z))
    top_ = Vector((x, y, z + 0.115))
    for way, L in vines:
        d = Vector((*way, 0)).normalized()
        pts = [top_, top_ + d * 0.05 + Vector((0, 0, 0.045)), top_ + d * 0.105 + Vector((0, 0, 0.01))]
        p = pts[-1].copy()
        n = int(L / 0.055)
        for k in range(n):
            p = p + Vector((d.x * 0.006 + r.uniform(-0.013, 0.013), d.y * 0.004 + r.uniform(-0.010, 0.010), -0.055))
            p.y = min(p.y, D - 0.045) if room < 0 else max(p.y, 0.32)
            p.x = max(p.x, 0.045)
            pts.append(p.copy())
        curve([tuple(q) for q in pts], [0.0024] * 2 + [0.0018] * (len(pts) - 2), leaf, "Vine", res=1, steps=2)
        for k, q in enumerate(pts[1:]):
            for s in ((-1, 1) if k < 2 else ((1,) if k % 2 else (-1,))):
                a = r.uniform(-0.7, 0.7) + (math.pi if s < 0 else 0)
                w_ = Vector((math.cos(a), room * (abs(math.sin(a)) + 0.25), -0.55 + r.uniform(-0.3, 0.35)))
                size = r.uniform(0.045, 0.075) * (1 - 0.35 * k / (n + 2))
                stem = q + w_.normalized() * 0.018
                (leaves).append(lay_leaf(stem, w_, size, size * 0.92, (0, room * 0.6, 0.8), r.uniform(-0.4, 0.4), r.uniform(0.1, 0.45)))
    for k in range(18):                                        # the crown
        a = r.uniform(0, 6.28)
        w_ = Vector((math.cos(a), math.sin(a), r.uniform(0.1, 0.9)))
        leaves.append(lay_leaf(top_ + w_ * 0.03 + Vector((0, 0, 0.012)), w_, r.uniform(0.05, 0.075), 0.055, (0, 0, 1), r.uniform(-0.3, 0.3)))
    o = soup(leaves, leaf, "Leaves", 60)
    o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0005


def corner_shelves():
    """Left of the window: two boards on iron brackets, mugs on hooks, and the plant that has been winning."""
    for z, x1 in ((1.62, 0.86), (2.02, 0.86)):
        box(x1 / 2 + 0.005, D - 0.112, z, x1 - 0.01, 0.200, 0.024, dark, 0.004, "Corner shelf")
        for x in (0.14, 0.72):
            curve([(x, D - 0.004, z - 0.12), (x, D - 0.030, z - 0.075), (x, D - 0.110, z - 0.028), (x, D - 0.180, z - 0.006)], 0.0052, iron, "Bracket", res=2)
            small(x, D - 0.004, z - 0.14, 0.018, 0.006, 0.14, iron, 0.002, "Bracket plate")
            small(x, D - 0.095, z - 0.006, 0.016, 0.18, 0.006, iron, 0.002, "Bracket arm")
    z = 1.644
    for k, (x, r, h, m, fill) in enumerate(((0.085, 0.044, 0.150, pale, 0.7), (0.185, 0.040, 0.120, cloths[3], 0.55), (0.280, 0.046, 0.165, cloths[0], 0.35), (0.385, 0.038, 0.105, soup_m, 0.8))):
        yy = D - 0.105 + 0.01 * (k % 2)
        lathe([(0.0001, 0.003), (r - 0.004, 0.003), (r - 0.002, 0), (r, 0.004), (r, h - 0.012), (r - 0.007, h), (r - 0.007, h + 0.004)], clear, "Store jar", 28, loc=(x, yy, z))
        lathe([(0.0001, 0.005), (r - 0.0025, 0.005), (r - 0.0025, (h - 0.02) * fill), (0.0001, (h - 0.02) * fill + 0.004)], m, "Jar contents", 28, loc=(x, yy, z))
        lathe([(r - 0.003, h + 0.001), (r - 0.002, h + 0.020), (r - 0.006, h + 0.023), (0.0001, h + 0.024)], (canm, pale, brass, canm)[k], "Jar lid", 28, loc=(x, yy, z))
    lean = 0
    for k, (bw, bh, m) in enumerate(((0.030, 0.205, cloths[2]), (0.022, 0.190, cloths[0]), (0.038, 0.215, cloths[3]), (0.018, 0.180, cloths[1]))):   # cookbooks
        x = 0.475 + lean
        lean += bw + 0.003
        book(x + bw / 2, D - 0.100, z, bw, 0.145, bh, m, 0.0)
    pothos(0.735, D - 0.115, 2.044, (((-0.2, -1), 0.50), ((0.6, -1), 0.80), ((1, -0.35), 0.44), ((-1, -0.5), 0.34)))
    # plates on edge up top and a stack of enamel
    for k in range(3):
        lathe([(0.0001, 0.0), (0.060, 0.0), (0.066, 0.003), (0.118, 0.014), (0.121, 0.017), (0.116, 0.0175), (0.064, 0.007), (0.0001, 0.006)], (blue, cream, cream)[k], "Big plate", 40, loc=(0.16 + k * 0.022, D - 0.055 - k * 0.014, 2.044 + 0.121), rot=(math.pi / 2 - 0.17, 0, 0.05 * k))
    lathe([(0.0001, 0.0), (0.045, 0.0), (0.050, 0.004), (0.062, 0.085), (0.066, 0.088), (0.062, 0.089), (0.047, 0.006), (0.0001, 0.005)], enamel, "Enamel mug", 32, loc=(0.42, D - 0.11, 2.044))
    # mugs hanging below the lower board
    for k, x in enumerate((0.22, 0.34, 0.46, 0.58)):
        curve([(x, D - 0.120, 1.622), (x, D - 0.120, 1.604), (x, D - 0.110, 1.594), (x, D - 0.100, 1.602)], 0.0016, brass, "Cup hook", res=1, steps=3)
        if k == 2:
            continue                                           # Jules has that one
        c = cup(0, 0, 0, 0, (cream, blue, cream, cream)[k])
        move(c, M(x, D - 0.110, 1.5995, 0, 0, math.radians(90 + 18 * (k - 1))) @ M(0, 0, 0, 0, math.radians(-98), 0) @ Matrix.Translation((-0.0655, 0, -0.044)))


def book(x, y, z, w, d, h, m, tilt=0.0, spine=None, turn=0.0):
    """Boards, a rounded spine, pages set back from the edge. Spine toward -y."""
    ps = [small(s * (w / 2 - 0.0012), 0, 0, 0.0024, d, h, m, 0.0008, "Book board") for s in (-1, 1)]
    ps.append(small(0, 0.002, 0.003, w - 0.005, d - 0.010, h - 0.006, paper, 0, "Pages"))
    n = 6
    arc_ = [(-w / 2 * math.cos(math.pi * k / n), -d / 2 - 0.0035 * math.sin(math.pi * k / n)) for k in range(n + 1)]
    ps.append(mesh([(a, b, zz) for zz in (0, h) for a, b in arc_], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], m, "Book spine", smooth=60))
    if spine is not None:
        x0, y0, x1, y1 = PAPERS["spines"]
        k = 7 - spine
        a, b = y0 + (y1 - y0) * k / 8, y0 + (y1 - y0) * (k + 1) / 8
        v = [(p[0] * 1.0, p[1] - 0.0004, zz) for zz in (0.0, h) for p in arc_]
        f = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
        uv = [(x0 + (x1 - x0) * (1 - j // (n + 1)), a + (b - a) * (j % (n + 1)) / n) for q in f for j in q]
        ps.append(uvs(mesh(v, f, pages, "Spine print", smooth=60), uv))
    return move(ps, M(x, y, z, 0, tilt, turn))


def can(x, y, z, r, h, k, rot=(0, 0, 0), stand=False):
    """A 16 mm film can: pressed lid with a raised ring, a paper label."""
    lx = r + 0.0015
    ps = [lathe([(0.0001, 0.0), (r - 0.002, 0.0), (r, 0.002), (r, h * 0.45)], canm, "Can base", 30),
          lathe([(lx, h * 0.40), (lx, h - 0.0022), (lx - 0.0022, h), (r * 0.80, h), (r * 0.77, h + 0.0016), (r * 0.71, h)], canm, "Can lid", 30)]
    x0, y0, x1, y1 = TINS["cans"]
    c, q = k % 4, k // 4
    rect = (x0 + (x1 - x0) * c / 4, y1 - (y1 - y0) * (q + 1) / 2, x0 + (x1 - x0) * (c + 1) / 4, y1 - (y1 - y0) * q / 2)
    ps.append(mesh([(r * 0.71 * math.cos(a), r * 0.71 * math.sin(a), h) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)], [tuple(range(30))], canm, "Can top"))
    if stand:                                                  # label on the face, when it stands on edge or lies on top
        w_ = r * 0.95
        ps.append(uvs(mesh([(-w_ / 2, -w_ * 0.3, h + 0.0006), (w_ / 2, -w_ * 0.3, h + 0.0006), (w_ / 2, w_ * 0.3, h + 0.0006), (-w_ / 2, w_ * 0.3, h + 0.0006)], [(0, 1, 2, 3)], litho, "Can label"), [(rect[0], rect[1]), (rect[2], rect[1]), (rect[2], rect[3]), (rect[0], rect[3])]))
    elif h > 0.017:
        a = 0.040 / r
        ps.append(wrap((rect[0], rect[1] + (rect[3] - rect[1]) * 0.42, rect[2], rect[3] - (rect[3] - rect[1]) * 0.08), lx + 0.0005, h * 0.47, h - 0.0025, litho, "Can label", Matrix.Identity(4), -math.pi / 2 - a, -math.pi / 2 + a, 8))
    return move(ps, M(x, y, z, *rot))


def film_shelf():
    """Against the south wall: her cans, her books, the splicer, a camera."""
    x0, x1, d = 3.02, 4.30, 0.27
    cx, w, ztop = (x0 + x1) / 2, x1 - x0, 1.62
    for x in (x0 + 0.012, x1 - 0.012, cx + 0.10):
        box(x, d / 2 + 0.015, 0.0, 0.024, d - 0.01, ztop - (0 if x != cx + 0.10 else 0.024), dark, 0.004, "Bookcase side")
    zs = [0.07, 0.42, 0.80, 1.18, ztop - 0.024]
    for z in zs:
        box(cx, d / 2 + 0.015, z, w - 0.02 if z < 1.5 else w + 0.03, d if z < 1.5 else d + 0.02, 0.024, dark, 0.004, "Bookcase shelf")
    small(cx, 0.038, 0.08, w - 0.03, 0.008, ztop - 0.1, dark, 0, "Bookcase back")
    k = 0
    fy = 0.150
    left, right = (x0 + 0.03, cx + 0.085), (cx + 0.118, x1 - 0.03)
    # cans lying in stacks
    for (a, b), z, n, r in ((left, zs[0], 8, 0.128), (right, zs[0], 6, 0.118), (left, zs[2], 7, 0.100), (right, zs[1], 9, 0.090)):
        x = a + r + 0.012
        zz = z + 0.024
        while x + r < b + 0.006:
            top_ = zz
            for q in range(max(2, n - rng.randint(0, 3))):
                h = rng.choice((0.018, 0.022, 0.030))
                if top_ + h > zz + 0.30:
                    break
                rr = r - rng.choice((0, 0, 0.006, 0.014))
                can(x + rng.uniform(-0.006, 0.006), fy + rng.uniform(-0.004, 0.004), top_, rr, h, k % 8, (0, 0, math.pi + rng.uniform(-0.25, 0.25)))
                top_ += h + 0.0004
                k += 1
            x += 2 * r + 0.012
    # cans standing like records
    x = left[0] + 0.012
    while x < left[1] - 0.10:
        can(x, fy - 0.01, zs[1] + 0.024 + 0.125, 0.125, 0.026, k % 8, (0, math.pi / 2, 0.0))
        k += 1
        x += 0.0285
    # books
    def row(a, b, z, seed, spines=()):
        r = random.Random(seed)
        x, s = a, list(spines)
        while x < b - 0.05:
            bw, bh, bd = r.uniform(0.018, 0.042), r.uniform(0.17, 0.25), r.uniform(0.13, 0.17)
            sp = s.pop(0) if s else None
            if sp is not None:
                bw = 0.034
            book(x + bw / 2, 0.055 + 0.17 / 2 + (0.17 - bd) / 2 * 0 + 0.012, z, bw, bd, bh, r.choice(cloths), 0, sp, math.pi)
            x += bw + 0.0015
        return x
    row(right[0], right[1] - 0.05, zs[2] + 0.024, 3, (0, 2, 3, 1, 5))
    xx = row(left[0], left[0] + 0.36, zs[3] + 0.024, 5, (6, 4, 7))
    book(xx + 0.035, 0.150, zs[3] + 0.026, 0.026, 0.15, 0.22, cloths[0], -0.20, None, math.pi)
    # splicer, a spare reel, a camera
    cine_camera(right[0] + 0.13, 0.155, zs[3] + 0.024, math.pi + 0.30)
    reel(right[0] + 0.36, 0.115, zs[3] + 0.024 + 0.089, 0.089, (math.pi / 2 - 0.13, 0, 0.1))
    # on top: can with its label up, lamp-black jar, trailing thing in a cup
    can(x0 + 0.20, 0.15, ztop, 0.128, 0.022, 7, (0, 0, math.pi + 0.2), True)
    can(x0 + 0.205, 0.15, ztop + 0.0236, 0.100, 0.022, 2, (0, 0, math.pi - 0.15), True)
    pothos(x1 - 0.20, 0.155, ztop, (((1, 0.5), 0.40), ((-0.5, 1), 0.30), ((0.4, 1), 0.52)), 5, 1)
    use("film.shelf", (cx, 0.2, 0.95), (w, 0.36, 1.3), "Her films", 1.6)


def reel(x, y, z, r, rot):
    """A metal reel: two spoked faces, a hub, film wound a third full."""
    ps = []
    for s in (-1, 1):
        zz = s * 0.0085
        ps.append(lathe([(r - 0.006, zz - 0.0006), (r, zz - 0.0004), (r, zz + 0.0004), (r - 0.006, zz + 0.0006), (r - 0.006, zz - 0.0006)], canm, "Reel rim", 48, 60))
        ps.append(lathe([(0.004, zz - 0.0006), (r * 0.36, zz - 0.0006), (r * 0.36, zz + 0.0006), (0.004, zz + 0.0006)], canm, "Reel hub face", 28, 60))
        for k in range(5):
            a = k * 2 * math.pi / 5
            c, q = math.cos(a), math.sin(a)
            w0, w1 = 0.010, 0.013
            p = [(c * r * 0.30 - q * w0, q * r * 0.30 + c * w0), (c * r * 0.30 + q * w0, q * r * 0.30 - c * w0), (c * (r - 0.004) + q * w1, q * (r - 0.004) - c * w1), (c * (r - 0.004) - q * w1, q * (r - 0.004) + c * w1)]
            ps.append(mesh([(*b, zz + 0.0005) for b in p] + [(*b, zz - 0.0005) for b in p], [(3, 2, 1, 0), (4, 5, 6, 7)], canm, "Reel spoke"))
    ps.append(lathe([(0.004, -0.008), (r * 0.62, -0.008), (r * 0.62, 0.008), (0.004, 0.008)], phone_black, "Wound film", 40, 60))
    return move(ps, M(x, y, z, *rot))


# ---------------------------------------------------------------- the linen cupboard
QX0, QX1, QD, QZ = 1.62, 2.52, 0.50, 2.12


def folded(x, y, z, w, d, h, m, name="Folded towel", seed=0):
    """A towel folded in three, its rounded fold to the front."""
    r = random.Random(seed)
    prof = []
    t = h / 3
    for k in range(3):                                         # the front: three soft lips
        prof += [(-d / 2 + 0.010 - 0.012 * math.sin(math.pi * q), k * t + t * q) for q in (0.04, 0.2, 0.5, 0.8, 0.96)]
    prof += [(-d / 2 + 0.030, h), (d / 2 - 0.02, h - 0.002), (d / 2, h * 0.5), (d / 2 - 0.02, 0.001), (-d / 2 + 0.03, 0.0)]
    n, rings = 11, []
    ph = r.uniform(0, 6)
    for i in range(n):
        u = i / (n - 1) * 2 - 1
        e = max(0, abs(u) - 0.93) / 0.07
        rings.append([(x + u * w / 2, y + a + 0.003 * math.sin(3 * u + ph) - (0.004 * e if a < 0 else 0), z + b * (1 - 0.10 * e) + (0.0025 * math.sin(4 * u + ph) if b > h * 0.9 else 0)) for a, b in prof])
    o = loft([list(q) for q in rings], m, name, (True, True), 70)
    o.data.flip_normals()
    return o


def nighttin(x, y, z):
    """Oblong, oxblood and cream, rust at the corners. The writing is on its lid, under the flannel."""
    w, d, h = 0.270, 0.185, 0.085
    ps = []
    plan = slab(w, d, 0.022, 5)
    n = len(plan)
    per = [0.0]
    for i in range(n):
        per.append(per[-1] + math.dist(plan[i], plan[(i + 1) % n]))
    x0, y0, x1, y1 = TINS["nightside"]

    def band(k, z0, z1, v0, v1, name):
        pl = slab(w + 2 * k, d + 2 * k, 0.022 + k, 5)
        v = [(*p, zz) for zz in (z0, z1) for p in pl]
        f, uv = [], []
        for i in range(n):
            j = (i + 1) % n
            f.append((i, j, n + j, n + i))
            a, b = x0 + (x1 - x0) * per[i] / per[-1], x0 + (x1 - x0) * per[i + 1] / per[-1]
            va, vb = y0 + (y1 - y0) * v0, y0 + (y1 - y0) * v1
            uv += [(a, va), (b, va), (b, vb), (a, vb)]
        return uvs(mesh(v, f, litho, name, smooth=50), uv)
    ps.append(band(0, 0.002, h - 0.020, 0.0, 1.0, "Night tin side"))
    ps.append(mesh([(*p, 0.002) for p in slab(w - 0.004, d - 0.004, 0.020, 5)], [tuple(range(n))[::-1]], canm, "Night tin floor"))
    ps.append(loft([[(*p, zz) for p in slab(w + 2 * q, d + 2 * q, 0.022 + q, 5)] for q, zz in ((-0.003, 0.0), (0.0006, 0.0), (0.0006, 0.0022))], canm, "Night tin foot", (False, False)))
    ps.append(band(0.0016, h - 0.021, h - 0.002, 0.02, 0.07, "Night lid side"))
    ps.append(loft([[(*p, zz) for p in slab(w + 2 * q, d + 2 * q, 0.022 + q, 5)] for q, zz in ((0.0016, h - 0.002), (0.0008, h - 0.0005), (-0.003, h))], canm, "Night lid edge", (False, False)))
    top_ = slab(w - 0.006, d - 0.006, 0.019, 5)
    a0, b0, a1, b1 = TINS["nightlid"]
    ps.append(uvs(mesh([(*p, h) for p in top_], [tuple(range(n))], litho, "Night lid"), [(a0 + (a1 - a0) * (p[0] / (w - 0.006) + 0.5), b0 + (b1 - b0) * (p[1] / (d - 0.006) + 0.5)) for p in top_]))
    lw, lh = 0.150, 0.0525                                     # her strip of paper, stuck across the middle
    ps.append(uvs(mesh([(-lw / 2, -lh / 2 - 0.004, h + 0.0005), (lw / 2, -lh / 2 - 0.006, h + 0.0005), (lw / 2, lh / 2 - 0.006, h + 0.0005), (-lw / 2, lh / 2 - 0.004, h + 0.0005)], [(0, 1, 2, 3)], lidm, "Night writing"), [(0, 0), (1, 0), (1, 1), (0, 1)]))
    move(ps, M(x, y, z, 0, 0, math.radians(4)))
    node("tin.night", ps, (x, y, z + h / 2))


def linen_cupboard():
    x0, x1, d, z1 = QX0, QX1, QD, QZ
    cx, w = (x0 + x1) / 2, x1 - x0
    ins = []
    for x in (x0 + 0.014, x1 - 0.014):
        box(x, d / 2 + 0.01, 0, 0.028, d - 0.02, z1, paint, 0.004, "Linen side")
    ins += [small(x, d / 2 + 0.01, 0.12, 0.004, d - 0.05, z1 - 0.16, enamel, 0, "Linen lining") for x in (x0 + 0.030, x1 - 0.030)]
    ins.append(small(cx, 0.041, 0.10, w - 0.05, 0.010, z1 - 0.12, enamel, 0, "Linen back"))
    box(cx, d / 2 + 0.01, z1 - 0.028, w, d - 0.02, 0.028, paint, 0.004, "Linen top")
    box(cx, d / 2 + 0.015, z1, w + 0.07, d + 0.05, 0.022, paint, 0.007, "Linen cornice", 3)
    box(cx, d / 2 + 0.013, z1 + 0.022, w + 0.10, d + 0.07, 0.020, paint, 0.008, "Linen cornice", 3)
    box(cx, d / 2 + 0.005, 0.0, w + 0.012, d + 0.01, 0.10, paint, 0.006, "Linen plinth", 2)
    zs = (0.10, 0.52, 0.93, 1.33, 1.72)
    for z in zs:
        ins.append(small(cx, d / 2 + 0.02, z, w - 0.06, d - 0.06, 0.020, enamel, 0.002, "Linen shelf"))
    # stacks. The shelf at chest height is the one that matters: two piles of towels stand in front of a tin.
    pal = (terry, check, linen, cloths[1], terry)
    for z, seed in ((zs[0], 1), (zs[1], 2), (zs[3], 4)):
        for sx in (-0.20, 0.20):
            zz = z + 0.020
            for k in range(rng.randint(3, 5)):
                h = rng.uniform(0.040, 0.058)
                ins.append(folded(cx + sx + rng.uniform(-0.008, 0.008), 0.27 + rng.uniform(-0.01, 0.01), zz, 0.36, 0.34, h, pal[(k * 2 + seed + int(sx > 0)) % 5], seed=seed * 10 + k))
                zz += h * 0.97
    z = zs[2] + 0.020
    front_ = []
    for sx in (-0.205, 0.205):
        zz = z
        for k in range(5):
            h = (0.050, 0.046, 0.054, 0.044, 0.050)[k]
            front_.append(folded(cx + sx + rng.uniform(-0.006, 0.006), 0.355, zz, 0.375, 0.170, h, (check, terry, terry, cloths[1], linen)[(k + int(sx > 0) * 2) % 5], "Spare towel", 60 + k + int(sx > 0) * 9))
            zz += h * 0.97
    nighttin(cx + 0.03, 0.150, z)
    front_.append(folded(cx + 0.03, 0.150, z + 0.0862, 0.30, 0.205, 0.022, linen, "Flannel", 77))
    slide("towels", front_, (0.0, 0.62, -0.55), "towels", "Spare towels", "tape_flap")
    use("towels", (cx, 0.36, z + 0.12), (0.80, 0.20, 0.26), "Spare towels", 1.5)
    use("tin.night", (cx + 0.03, 0.150, z + 0.045), (0.28, 0.20, 0.11), "Biscuit tin", 1.6, "tincan", "tin.night", True)
    # top shelf: a sewing box, a hot-water bottle, a roll of brown paper
    ins.append(box(cx - 0.18, 0.26, zs[4] + 0.02, 0.30, 0.22, 0.13, cloths[0], 0.008, "Sewing box", 2))
    ins.append(small(cx - 0.18, 0.148, zs[4] + 0.080, 0.03, 0.006, 0.024, brass, 0.002, "Sewing clasp"))
    ins.append(rod((cx + 0.05, 0.22, zs[4] + 0.050), (cx + 0.38, 0.27, zs[4] + 0.050), [(0, 0.0001), (0, 0.028), (1, 0.028), (1, 0.0001)], pale, "Brown paper", 20))
    node("linen.inside", ins)
    # two doors, panelled, the left never quite shuts
    for s, a, b in ((-1, x0 + 0.003, cx - 0.0015), (1, cx + 0.0015, x1 - 0.003)):
        y = d + 0.022
        ps = []
        ps = front_back(a, b, 0.108, z1 - 0.034, y)
        ps.append(knob(b - 0.030 if s < 0 else a + 0.030, y, 1.06, "+y", cream, 1.15))
        hx = a if s < 0 else b
        for z in (0.30, 1.05, 1.80):
            ps.append(tube([(hx, y + 0.003, z), (hx, y + 0.003, z + 0.07)], 0.0055, brass, "Hinge", res=2))
        door("linen." + ("l" if s < 0 else "r"), ps, (hx, y - 0.01, 0.1), 108 if s < 0 else -108, ((b - a) * -s, 0), "linen", "Linen cupboard", None, "cupboard_open", partner="linen." + ("r" if s < 0 else "l"))
    use("linen", (cx, d + 0.04, 1.05), (w, 0.12, 1.1), "Linen cupboard", 1.7)


def front_back(a, b, z0, z1, y, rail=0.070):
    """Tall framed door facing +y, face at y, with a middle rail."""
    w, cx = b - a, (a + b) / 2
    ps = [box(x, y - 0.011, z0, rail, 0.022, z1 - z0, paint, 0.004, "Linen door") for x in (a + rail / 2, b - rail / 2)]
    mid = z0 + (z1 - z0) * 0.46
    for z in (z0, mid, z1 - rail):
        ps.append(box(cx, y - 0.0112, z, w - 2 * rail, 0.0216, rail, paint, 0.004, "Linen door"))
    for lo, hi in ((z0 + rail, mid), (mid + rail, z1 - rail)):
        ps.append(small(cx, y - 0.014, lo - 0.004, w - 2 * rail + 0.01, 0.009, hi - lo + 0.008, paint, 0, "Linen panel"))
        ps += [small(cx, y - 0.0075, zz, w - 2 * rail, 0.005, 0.007, paint, 0.002, "Linen bead") for zz in (lo, hi - 0.007)]
        ps += [small(xx, y - 0.0075, lo, 0.007, 0.005, hi - lo, paint, 0.002, "Linen bead") for xx in (a + rail + 0.0035, b - rail - 0.0035)]
    return ps


# ---------------------------------------------------------------- table and chairs
TX, TY, TR, TZ = 1.72, 1.80, 0.52, 0.742


def table():
    n = 72
    e = [(0.0001, TZ), (TR - 0.004, TZ), (TR + 0.000, TZ - 0.003), (TR + 0.003, TZ - 0.010), (TR - 0.002, TZ - 0.022), (TR - 0.014, TZ - 0.028), (TR - 0.030, TZ - 0.030), (0.0001, TZ - 0.030)]
    lathe(e[::-1], oak, "Table top", n, 45, loc=(TX, TY, 0))
    lathe([(0.10, TZ - 0.060), (0.10, TZ - 0.030), (0.0001, TZ - 0.030)][::1], oak, "Table block", 28, loc=(TX, TY, 0))
    lathe([(0.0001, 0.150), (0.036, 0.150), (0.052, 0.170), (0.056, 0.200), (0.044, 0.235), (0.030, 0.265), (0.028, 0.285), (0.036, 0.300), (0.036, 0.312), (0.027, 0.330), (0.034, 0.42), (0.046, 0.52), (0.043, 0.57), (0.033, 0.610), (0.042, 0.622), (0.042, 0.640), (0.060, 0.682)], oak, "Table column", 40, loc=(TX, TY, 0))
    for k in range(3):                                         # three cabriole feet
        a = math.radians(38 + 120 * k)
        c, s = math.cos(a), math.sin(a)
        prof = [(0.030, 0.215, 0.030, 0.024), (0.110, 0.205, 0.028, 0.021), (0.205, 0.130, 0.024, 0.019), (0.300, 0.058, 0.021, 0.019), (0.375, 0.028, 0.022, 0.022), (0.400, 0.024, 0.014, 0.020)]
        pr = cat.spline(prof, 4)
        rings = []
        for i, q in enumerate(pr):
            q0, q1 = pr[max(0, i - 1)], pr[min(len(pr) - 1, i + 1)]
            t = Vector((q1[0] - q0[0], q1[1] - q0[1])).normalized()
            rings.append([(TX + c * (q[0] - t.y * q[2] * v_) - s * q[3] * u, TY + s * (q[0] - t.y * q[2] * v_) + c * q[3] * u, max(0.0, q[1] + t.x * q[2] * v_)) for u, v_ in [(math.cos(b), math.sin(b)) for b in np.linspace(0, 2 * math.pi, 12, endpoint=False)]])
        loft(rings, oak, "Table foot", (True, True), 60)
    z = TZ + 0.0003
    # One clean place, laid for someone coming in from work.
    px, py = TX + 0.02, TY + 0.31
    lathe([(0.0001, 0.003), (0.034, 0.003), (0.036, 0.0), (0.042, 0.0), (0.043, 0.007), (0.060, 0.017), (0.074, 0.034), (0.0795, 0.054), (0.0800, 0.061), (0.0785, 0.0635), (0.0755, 0.0615), (0.0735, 0.050), (0.066, 0.033), (0.050, 0.020), (0.030, 0.0145), (0.0001, 0.0135)], blue, "Clean bowl", 56, loc=(px, py, z))
    move([spoon_mesh(silver, "Clean spoon")], M(px - 0.125, py - 0.01, z + 0.0065, 0, 0, math.radians(94)))
    folded(px - 0.125, py, z, 0.062, 0.20, 0.0065, check, "Napkin", 5)
    use("place", (px - 0.03, py, z + 0.04), (0.30, 0.22, 0.10), "A place laid for her", 1.5)
    # a cup gone cold, the splicing block and a tail of film
    cup(TX - 0.24, TY - 0.10, z, 2.2, cream, True)
    lathe([(0.0001, 0.048), (0.0385, 0.048)][::-1], dark, "Cold tea", 28, loc=(TX - 0.24, TY - 0.10, z))
    bx, by, br = TX + 0.18, TY - 0.10, 0.45
    e = [box(0, 0, 0, 0.150, 0.052, 0.014, canm, 0.003, "Splicer", 2), box(0, 0.010, 0.014, 0.146, 0.0170, 0.0012, steel, 0.0004, "Splicer channel", 1), small(0.0, 0.010, 0.0150, 0.0012, 0.030, 0.0012, iron, 0, "Splicer slot"), box(-0.052, -0.018, 0.014, 0.022, 0.010, 0.008, brass, 0.002, "Splicer catch"), box(0.052, -0.018, 0.014, 0.022, 0.010, 0.008, brass, 0.002, "Splicer catch")]
    e += [lathe([(0.0032, 0), (0.0032, 0.004), (0.0026, 0.005), (0.0001, 0.005)], steel, "Splicer pin", 10, loc=(q, 0.0185, 0.014)) for q in (-0.05, -0.03, 0.03, 0.05)]
    move(e, M(bx, by, z, 0, 0, br))
    filmstrip(bx, by, br, z)
    # tape dispenser roll, a grease pencil, a loupe
    lathe([(0.013, 0.0), (0.024, 0.0), (0.024, 0.0125), (0.013, 0.0125), (0.013, 0.0)], pale, "Splicing tape", 30, 30, loc=(TX + 0.30, TY + 0.06, z))
    rod((TX + 0.09, TY - 0.24, z + 0.0042), (TX + 0.225, TY - 0.265, z + 0.0042), [(0, 0.0042), (0.86, 0.0042), (0.985, 0.0012), (1, 0.0003)], cloths[0], "Grease pencil", 6)
    lathe([(0.017, 0.0), (0.0175, 0.018), (0.0140, 0.024), (0.0140, 0.032), (0.0125, 0.033)], black, "Loupe", 26, loc=(TX - 0.02, TY - 0.27, z))
    lathe([(0.0125, 0.029), (0.007, 0.0305), (0.0001, 0.031)], phone_black, "Loupe glass", 20, loc=(TX - 0.02, TY - 0.27, z))
    use("splicer", (bx, by, z + 0.03), (0.22, 0.16, 0.09), "Splicing block", 1.5)


def filmstrip(bx, by, br, z):
    """Sixteen millimetre film, on edge, curling away from the block across the table."""
    pts = []
    c, s = math.cos(br), math.sin(br)
    ox, oy = bx - s * 0.010, by + c * 0.010
    p = [(ox + c * 0.055, oy + s * 0.055), (ox + c * 0.12, oy + s * 0.12), (ox + c * 0.17, oy + s * 0.10)]
    raw = [(0.075 * c + ox, 0.075 * s + oy, 0.0163, 0.0), (0.105 * c + ox, 0.105 * s + oy, 0.0200, 0.25), (0.150 * c + ox - 0.010, 0.150 * s + oy, 0.0110, 1.1), (ox + 0.150, oy + 0.150, 0.0083, 1.5), (ox + 0.100, oy + 0.205, 0.0082, 1.57), (ox + 0.030, oy + 0.200, 0.0082, 1.57), (ox + 0.012, oy + 0.140, 0.0082, 1.57), (ox + 0.060, oy + 0.110, 0.0082, 1.57), (ox + 0.092, oy + 0.140, 0.0082, 1.57), (ox + 0.070, oy + 0.170, 0.0082, 1.57), (ox + 0.045, oy + 0.158, 0.0082, 1.57)]
    line = cat.spline(raw, 7)
    v = []
    for i, q in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        t = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        n = Vector((-t.y, t.x, 0))
        w = n * math.cos(q[3]) * 0.008 + Vector((0, 0, 0.008 * math.sin(q[3])))
        m = Vector((q[0], q[1], z + q[2]))
        v += [tuple(m - w), tuple(m + w)]
    k = len(line)
    x0, y0, x1, y1 = PAPERS["film"]
    L = [0.0]
    for i in range(1, k):
        L.append(L[-1] + math.dist(line[i][:3], line[i - 1][:3]))
    f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(k - 1)]
    u = lambda i: x0 + (x1 - x0) * ((L[i] / 0.094) % 1.0)  # noqa: E731
    uv = []
    for i in range(k - 1):
        a, b = u(i), u(i + 1)
        if b < a:
            b = x1
        uv += [(a, y0), (b, y0), (b, y1), (a, y1)]
    o = uvs(mesh(v, f, pages, "Film", smooth=60), uv)
    o2 = mesh([(p[0], p[1], p[2]) for p in v], [q[::-1] for q in f], phone_black, "Film back", smooth=60)
    no = o2.modifiers.new("Off", "SOLIDIFY")
    no.thickness, no.offset = 0.00015, 1


def chair(x, y, turn, m=None):
    """Bow-back kitchen chair: saddled seat, turned legs, seven sticks. Origin on the floor, sitter faces -y."""
    m = m or chairw
    ps = []
    N, K = 40, 7
    plan = [(0.205 * math.copysign(abs(math.cos(a)) ** 0.78, math.cos(a)), 0.195 * math.copysign(abs(math.sin(a)) ** 0.80, math.sin(a)) - 0.005) for a in np.linspace(0, 2 * math.pi, N, endpoint=False)]
    dish = lambda px, py: 0.0125 * max(0, 1 - (abs(px) / 0.17) ** 2.4) * max(0, 1 - ((py - 0.02) / 0.165) ** 4) - 0.006 * math.exp(-(px / 0.03) ** 2) * max(0, min(1, (-py + 0.02) / 0.15))  # noqa: E731
    rings = [[(px * 0.90, py * 0.90, 0.418) for px, py in plan], [(px * 0.985, py * 0.985, 0.430) for px, py in plan], [(px, py, 0.441) for px, py in plan], [(px * 0.985, py * 0.985, 0.449) for px, py in plan]]
    for k in range(1, K):
        q = 0.985 * (1 - k / K) ** 0.9
        rings.append([(px * q, py * q, 0.450 - dish(px * q, py * q)) for px, py in plan])
    ps.append(loft(rings, m, "Chair seat", (True, True), 50))
    leg = [(0, 0.009), (0.02, 0.0115), (0.12, 0.0125), (0.30, 0.0185), (0.36, 0.0205), (0.385, 0.0145), (0.40, 0.0190), (0.415, 0.0150), (0.55, 0.0165), (0.80, 0.0150), (1.0, 0.0105)]
    foot, head = {}, {}
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        a, b = Vector((sx * 0.200, sy * 0.195 + 0.005, 0.0)), Vector((sx * 0.140, sy * 0.125, 0.428))
        foot[i], head[i] = a, b
        ps.append(rod(a, b, leg, m, "Chair leg", 14))
    at = lambda i, t: foot[i].lerp(head[i], t)  # noqa: E731
    st = [(0, 0.006), (0.3, 0.0088), (0.5, 0.0115), (0.7, 0.0088), (1, 0.006)]
    for i, j in ((0, 3), (1, 2)):
        ps.append(rod(at(i, 0.34), at(j, 0.34), st, m, "Stretcher", 10))
    ps.append(rod((at(0, 0.34) + at(3, 0.34)) / 2, (at(1, 0.34) + at(2, 0.34)) / 2, st, m, "Stretcher", 10))
    lean = 0.20
    P = lambda u, z: Vector((u, 0.140 + (z - 0.45) * lean + 0.03 * (1 - (u / 0.2) ** 2), z))  # noqa: E731
    bow = [P(-0.168, 0.440), P(-0.182, 0.56), P(-0.183, 0.70), P(-0.160, 0.825), P(-0.095, 0.895), P(0, 0.915), P(0.095, 0.895), P(0.160, 0.825), P(0.183, 0.70), P(0.182, 0.56), P(0.168, 0.440)]
    ps.append(curve([tuple(q) for q in bow], [0.0105, 0.0112, 0.0118, 0.0125, 0.0130, 0.0132, 0.0130, 0.0125, 0.0118, 0.0112, 0.0105], m, "Chair bow", res=4))
    for k in range(7):
        u = -0.126 + k * 0.042
        zt = 0.912 - 0.55 * (abs(u) ** 2) * 2.0 - 0.9 * abs(u) ** 3 * 6
        ps.append(rod(P(u * 0.92, 0.440), P(u * 1.10, zt), [(0, 0.0055), (0.35, 0.0078), (0.7, 0.0060), (1, 0.0046)], m, "Chair stick", 9))
    return move(ps, M(x, y, 0, 0, 0, turn))


def chairs():
    a = chair(TX - 0.05, TY + 0.80, math.radians(4))                       # Maya's side: tucked nearly in
    b = chair(TX + 0.62, TY - 0.36, math.radians(62))                      # Jules's: pushed back, turned to the window
    # The cardigan, hung on the chair as if she had only gone to the door: shoulders on the bow, fronts open, sleeves empty.
    at = M(TX - 0.05, TY + 0.80, 0, 0, 0, math.radians(4))
    e, top_, L, N = [], 0.932, 0.455, 110
    rings = []
    gap = lambda f: 0.10 + 0.34 * math.exp(-f / 0.07) + 0.10 * f / L                       # noqa: E731
    for k in range(34):
        f = L * k / 33
        t = f / L
        yc = 0.166 + (top_ - f - 0.45) * 0.20 + 0.004                          # follows the lean of the back
        w = 0.055 + 0.140 * min(1, f / 0.075) ** 0.5 + 0.022 * t - 0.012 * (t > 0.90)
        d = 0.020 + 0.018 * min(1, f / 0.05) + 0.024 * t
        ring_ = []
        for a in np.linspace(-math.pi / 2 + gap(f), 1.5 * math.pi - gap(f), N):
            c, q = math.cos(a), math.sin(a)                                    # q < 0 is the front, toward the table
            amp = 0.0085 * min(1, f / 0.16) * (1 - 0.6 * (t > 0.90))
            wave = amp * math.sin(9 * a + 1.3 * math.sin(2 * a) + 1.1 * t) + 0.4 * amp * math.sin(19 * a + 4 * t)
            pull = 0.004 * math.exp(-((f - 0.09) / 0.06) ** 2) * math.sin(13 * a + 55 * f)
            ring_.append(((w + 0.3 * wave) * math.copysign(abs(c) ** 0.80, c), yc + (d + wave + pull) * q - 0.018 * t * max(0, -q), top_ - f - 0.060 * abs(c) ** 2.2 * min(1, f / 0.05) * (1 - 0.8 * t) + 0.007 * t * math.sin(2 * a)))
        rings.append(ring_)
    v = [p for q in rings for p in q]
    body = mesh(v, [(j * N + i, (j + 1) * N + i, (j + 1) * N + i + 1, j * N + i + 1) for j in range(33) for i in range(N - 1)], knitm, "Cardigan", smooth=180)
    body.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0048
    e.append(body)
    for side in (0, N - 1):                                                    # button bands, and a row of wooden buttons on the left one
        e.append(curve([(q[side][0], q[side][1] - 0.001, q[side][2]) for q in rings[::3]], 0.0062, knitm, "Cardigan band", res=2, steps=2))
    for k in range(5, 31, 5):
        q = rings[k][3]
        e.append(lathe([(0.0068, 0), (0.0072, 0.0014), (0.0050, 0.0026), (0.0001, 0.0022)], chairw, "Cardigan button", 14, loc=(q[0], q[1] - 0.0055, q[2]), rot=(math.pi / 2, 0, 0)))
    e.append(curve([(q[0], q[1], q[2]) for q in rings[-1][::9]], 0.0060, knitm, "Cardigan hem", res=2, steps=2))
    e.append(curve([(q[0] * 0.98, q[1], q[2] + 0.002) for q in rings[0][::9]], 0.0060, knitm, "Cardigan collar", res=2, steps=2))
    for q in (-1, 1):
        y0 = 0.166 + 0.42 * 0.20
        line = cat.spline([(q * 0.150, y0 + 0.004, top_ - 0.070, 0.040), (q * 0.200, y0 + 0.004, top_ - 0.125, 0.046), (q * 0.222, y0 - 0.012, top_ - 0.235, 0.041), (q * 0.226, y0 - 0.030, top_ - 0.345, 0.037), (q * 0.219, y0 - 0.046, top_ - 0.450, 0.033), (q * 0.215, y0 - 0.052, top_ - 0.505, 0.029)], 7)
        rr = []
        for k, c in enumerate(line):
            t = k / (len(line) - 1)
            crush = 0.0052 * math.exp(-((t - 0.55) / 0.20) ** 2) + 0.0035 * math.exp(-((t - 0.88) / 0.06) ** 2)
            rr.append([(c[0] + q * (c[3] * 0.85 + crush * math.sin(3 * a + 40 * t)) * math.cos(a), c[1] + (c[3] + crush * math.sin(4 * a + 34 * t + q)) * math.sin(a), c[2] + 0.6 * crush * math.sin(2 * a + 44 * t)) for a in np.linspace(0, 2 * math.pi, 26, endpoint=False)])
        o = loft(rr if q > 0 else [b[::-1] for b in rr], knitm, "Cardigan sleeve", (True, False), 180)
        o.data.flip_normals()
        o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0040
        e.append(o)
    move(e, at)
    use("cardigan", (TX - 0.06, TY + 1.06, 0.72), (0.50, 0.30, 0.46), "Her cardigan", 1.5)


def mesh_of(o):
    C.view_layer.update()
    deps = C.evaluated_depsgraph_get()
    d = bpy.data.meshes.new_from_object(o.evaluated_get(deps), depsgraph=deps)
    d.transform(o.matrix_world)
    r = [tuple(v.co) for v in d.vertices], [tuple(p.vertices) for p in d.polygons]
    bpy.data.meshes.remove(d)
    return r


# ---------------------------------------------------------------- the way out, and what hangs by it
def hall_door():
    y0, y1, h = DY0, DY1, DH
    cy, w = (y0 + y1) / 2, y1 - y0
    for y, s in ((y0, -1), (y1, 1)):
        box(W + 0.055, y - s * 0.009, 0, 0.13, 0.018, h, dark, 0.004, "Door lining", 2)
        for k, (o, t) in enumerate(((0.086, 0.020), (0.060, 0.028))):
            box(W - t / 2, y + s * (0.004 + o / 2), 0, t, o, h + 0.004 + o, dark, 0.006, "Door casing", 3)
    for o, t in ((0.086, 0.020), (0.060, 0.028)):
        box(W - t / 2, cy, h + 0.004, t, w + 0.008 + 2 * o - 0.002, o, dark, 0.006, "Door casing", 3)
    box(W + 0.055, cy, h - 0.018, 0.13, w, 0.018, dark, 0.004, "Door lining", 2)
    small(W + 0.03, cy, 0, 0.16, w - 0.036, 0.012, dark, 0.005, "Threshold")
    # leaf: hinged at y1, opens into the room; reeded glass above, panel below
    a, b, x, t = y0 + 0.021, y1 - 0.021, W + 0.018, 0.038
    lw, st, zb = b - a, 0.105, 0.016
    ps = []
    for y in (a + st / 2, b - st / 2):
        ps.append(box(x, y, zb, t, st, h - 0.040, paint, 0.004, "Hall door"))
    for z, q in ((zb, 0.20), (0.86, 0.13), (h - 0.024 - 0.115, 0.115)):
        ps.append(box(x, (a + b) / 2, z, t - 0.0008, lw - 2 * st, q, paint, 0.004, "Hall door"))
    pw = lw - 2 * st
    ps.append(box(x, (a + b) / 2, 0.21, 0.014, pw + 0.01, 0.66, paint, 0, "Hall panel", 1))
    ps.append(box(x, (a + b) / 2, 0.26, 0.026, pw - 0.09, 0.55, paint, 0.008, "Hall panel field", 2))
    z0, z1 = 0.99, h - 0.139
    n = 46                                                     # reeded glass: ribs you cannot see through, with the hall lamp behind
    pts = [(x - 0.004 - 0.0026 * abs(math.sin(i / 4 * math.pi)), a + st + pw * i / (n * 4)) for i in range(n * 4 + 1)]
    k = len(pts)
    f = [(i, k + i, k + i + 1, i + 1) for i in range(k - 1)]
    ps.append(uvs(mesh([(p[0], p[1], z) for z in (z0 - 0.004, z1 + 0.004) for p in pts], f, frost, "Hall glass", smooth=80), [(1 - (j % k) / (k - 1), j // k) for q in f for j in q]))
    ps.append(panel(x + 0.004, (a + b) / 2, z0 - 0.004, pw, z1 - z0 + 0.008, frost, "+x", "Hall glass back"))
    for s in (-1, 1):
        for z in (z0, z1 - 0.012):
            ps.append(small(x + s * 0.0145, (a + b) / 2, z, 0.010, pw, 0.012, paint, 0.003, "Glass bead"))
        for y in (a + st + 0.006, b - st - 0.006):
            ps.append(small(x + s * 0.0145, y, z0, 0.010, 0.012, z1 - z0, paint, 0.003, "Glass bead"))
    ky = a + 0.055
    for s, f in ((-1, "-x"), (1, "+x")):
        fx = x + s * t / 2
        ps.append(box(fx + s * 0.002, ky, 0.905, 0.004, 0.046, 0.20, brass, 0.0015, "Lock plate", 2))
        ps.append(lathe([(0.020, 0.0), (0.020, 0.003), (0.011, 0.007), (0.0095, 0.022), (0.013, 0.030), (0.0245, 0.040), (0.0275, 0.050), (0.0245, 0.061), (0.012, 0.067), (0.0001, 0.068)], brass, "Door knob", 32, loc=(fx + s * 0.004, ky, 1.050), rot=(0, s * math.pi / 2, 0)))
        ps.append(small(fx + s * 0.0044, ky, 0.946, 0.0012, 0.0045, 0.015, black, 0, "Keyhole"))
        ps.append(lathe([(0.0055, 0), (0.0052, 0.0008), (0.0001, 0.0010)], black, "Keyhole", 12, loc=(fx + s * 0.0040, ky, 0.963), rot=(0, s * math.pi / 2, 0)))
    for z in (0.18, 1.02, 1.80):
        ps.append(tube([(W - 0.004, y1 - 0.018, z), (W - 0.004, y1 - 0.018, z + 0.09)], 0.0065, brass, "Hinge", res=3))
    ps.append(small(x - t / 2 - 0.002, ky + 0.004, 1.42, 0.022, 0.09, 0.026, brass, 0.003, "Night bolt"))
    door("hall", ps, (W - 0.004, y1 - 0.018, 0), 95, (0, -(lw)), "door.hall", "Out to the street", None, "door.office", 0.0)
    use("door.hall", (W - 0.03, cy, 1.05), (0.16, w, 0.7), "Out to the street", 1.7)
    # beyond it: a yard and a half of stair-head, a lamp with a dirty shade
    hall = [box(W + 1.25, cy, 0, 0.05, 1.9, H, wallp, 0, "Hall wall", 1), quad([(W + 0.11, cy - 0.9, 0), (W + 1.25, cy - 0.9, 0), (W + 1.25, cy + 0.9, 0), (W + 0.11, cy + 0.9, 0)], floor, "Hall floor"),
            quad([(W + 0.11, cy - 0.9, 2.5), (W + 0.11, cy + 0.9, 2.5), (W + 1.25, cy + 0.9, 2.5), (W + 1.25, cy - 0.9, 2.5)], ceil, "Hall ceiling")]
    hall += [box(W + 0.68, cy + s * 0.9, 0, 1.2, 0.05, 2.5, wallp, 0, "Hall side", 1) for s in (-1, 1)]
    hall += [box(W + 1.215, cy, 0, 0.022, 1.8, 0.95, boards, 0.004, "Hall dado", 1), small(W + 1.21, cy, 0.95, 0.034, 1.8, 0.026, dark, 0.005, "Hall rail")]
    hall.append(lathe([(0.0001, -0.010), (0.055, -0.004), (0.085, 0.030), (0.092, 0.065), (0.088, 0.066)], glow("Hall lamp", (1.0, 0.58, 0.26), 1.6, "night"), "Hall lamp", 28, loc=(W + 1.17, cy - 0.35, 1.86)))
    hall.append(small(W + 1.215, cy - 0.35, 1.80, 0.02, 0.06, 0.12, brass, 0.004, "Hall bracket"))
    node("hall.beyond", hall)
    light("point", (W + 1.02, cy - 0.35, 1.90), 2300, 5, "night", 0.05)
    light("area", (W - 0.035, cy, 1.45), 2350, 7, "night", 0.60, aim=(2.0, cy + 0.6, 0.2), size_y=0.85)


def coat_hook():
    y, z = 2.72, 1.78
    box(W - 0.011, y + 0.06, z - 0.045, 0.022, 0.62, 0.090, dark, 0.007, "Coat rail", 3)
    for q in (y - 0.16, y, y + 0.16, y + 0.30):
        small(W - 0.024, q, z - 0.030, 0.004, 0.024, 0.062, brass, 0.002, "Coat plate")
        curve([(W - 0.026, q, z + 0.010), (W - 0.056, q, z + 0.004), (W - 0.078, q, z + 0.020), (W - 0.086, q, z + 0.046)], [0.0048, 0.0046, 0.0046, 0.0072], brass, "Coat hook", res=4)
        curve([(W - 0.026, q, z - 0.018), (W - 0.046, q, z - 0.030), (W - 0.054, q, z - 0.018), (W - 0.055, q, z - 0.006)], [0.0044, 0.0042, 0.0042, 0.0062], brass, "Coat hook", res=3)
    # Jules's raincoat, still dripping. It hangs by the loop at its neck, so the shoulders slope and the front falls in folds.
    hx, top_ = W - 0.078, z - 0.012
    L, N = 0.86, 120
    rings = []
    for k in range(30):
        t = k / 29
        fall = t * L
        w = 0.052 + 0.158 * min(1, fall / 0.15) ** 0.62 + 0.050 * t            # half width: neck, shoulder, hem
        d = 0.026 + 0.034 * min(1, fall / 0.12) + 0.026 * t                    # half depth
        ring_ = []
        for a in np.linspace(0, 2 * math.pi, N, endpoint=False):
            c, q = math.cos(a), math.sin(a)                                    # c along y, q toward the wall
            f = 0.020 * min(1, fall / 0.30) ** 1.3 * (0.55 + 0.45 * math.sin(3 * a + 1.0))
            wave = f * math.sin(11 * a + 0.9 * math.sin(2 * a) + 0.8 * t) + 0.35 * f * math.sin(23 * a + 3 * t)
            pull = 0.006 * math.exp(-((fall - 0.10) / 0.07) ** 2) * math.sin(17 * a + 40 * fall)       # creases running down from the hook
            px = hx - 0.020 + (d + wave + pull) * q
            py = y + (w + 0.35 * wave) * math.copysign(abs(c) ** 0.86, c) + 0.012 * t * math.sin(2.2 * t + 0.5)
            pz = top_ - fall - 0.055 * abs(c) ** 1.6 * min(1, fall / 0.08) * (1 - 0.55 * t) + 0.010 * t * math.sin(2 * a + 0.4) - (0.012 * math.exp(-((a - 1.5 * math.pi) / 0.12) ** 2) * t)
            ring_.append((min(px, W - 0.026), py, pz))
        rings.append(ring_)
    body = loft([q[::-1] for q in rings], oilskin, "Raincoat", (False, False), 60)
    body.data.flip_normals()
    body.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0018
    for q in (-1, 1):                                          # sleeves, empty, a little bent
        path = [(hx - 0.022, y + q * 0.165, top_ - 0.100, 0.052), (hx - 0.030, y + q * 0.218, top_ - 0.190, 0.056), (hx - 0.042, y + q * 0.240, top_ - 0.330, 0.052), (hx - 0.058, y + q * 0.243, top_ - 0.470, 0.049), (hx - 0.074, y + q * 0.236, top_ - 0.610, 0.051)]
        line = cat.spline(path, 7)
        rr = []
        for k, c in enumerate(line):
            t = k / (len(line) - 1)
            crush = 0.0065 * math.exp(-((t - 0.52) / 0.16) ** 2)
            rr.append([(min(W - 0.024, c[0] + (c[3] * 0.72 + crush * math.sin(5 * a + 34 * t) + 0.004 * math.sin(3 * a + 5 * t)) * math.sin(a)), c[1] + q * (c[3] + crush * math.sin(4 * a + 30 * t + q) + 0.004 * math.sin(4 * a + 2)) * math.cos(a), c[2] + 0.5 * crush * math.sin(2 * a + 38 * t)) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)])
        o = loft(rr if q > 0 else [e[::-1] for e in rr], oilskin, "Raincoat sleeve", (True, False), 60)
        o.data.flip_normals()
        o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0018
        o = curve([(line[-1][0] + 0.036 * math.sin(a), line[-1][1] + 0.050 * math.cos(a), line[-1][2] + 0.030) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], 0.0020, oilskin, "Cuff seam", res=1, closed=True, steps=2)
    # the hood has fallen forward, open side up, like a pocket
    rr = []
    for k in range(9):
        t = k / 8
        w = 0.060 + 0.052 * math.sin(math.pi * min(1, 0.15 + 0.75 * t))
        d = 0.018 + 0.030 * math.sin(math.pi * min(1, 0.10 + 0.80 * t))
        rr.append([(hx - 0.034 - 0.018 * math.sin(math.pi * t) + d * math.sin(a), y + (w + 0.004 * math.sin(5 * a + 4 * t)) * math.cos(a), top_ + 0.010 - 0.155 * t - 0.020 * math.cos(a) ** 2 * (1 - t) + 0.006 * math.sin(3 * a + 3 * t) + (0.016 * math.sin(a) * (1 - t))) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)])
    o = loft([q[::-1] for q in rr], oilskin, "Raincoat hood", (False, True), 70)
    o.data.flip_normals()
    o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0018
    # storm flap with its poppers, pocket flaps
    front_x = lambda f: hx - 0.020 - (0.060 + 0.026 * f / L) - 0.010                      # noqa: E731
    for k in range(5):
        f = 0.215 + k * 0.125
        lathe([(0.0075, 0), (0.0078, 0.0015), (0.0055, 0.0032), (0.0001, 0.0036)], brass, "Popper", 14, loc=(front_x(f) - 0.004, y + 0.026, top_ - f), rot=(0, -math.pi / 2, 0))
    curve([(hx + 0.006, y - 0.020, top_ - 0.010), (hx + 0.002, y - 0.010, top_ + 0.022), (hx - 0.002, y, z + 0.0245), (hx + 0.002, y + 0.010, top_ + 0.022), (hx + 0.006, y + 0.020, top_ - 0.010)], 0.0022, black, "Coat loop", res=2)
    # beads of rain that have not made up their minds, and a pool on the tiles
    wet = mat("Puddle", None, 1, (0.030, 0.026, 0.021), 0.03, coat=1.0, mirror=1.0, dirt=0, stain=0)
    r = random.Random(4)
    pools = []
    for cx, cy, rad in ((W - 0.24, y - 0.02, 0.125), (W - 0.42, y + 0.10, 0.045), (W - 0.36, y - 0.18, 0.030), (W - 0.50, y - 0.06, 0.016), (W - 0.66, y - 0.42, 0.020), (W - 0.72, y - 0.55, 0.012)):
        ph = [r.uniform(0, 6.28) for _ in range(3)]
        n = 34
        pools.append(([(cx + rad * (1 + 0.20 * math.sin(2 * a + ph[0]) + 0.12 * math.sin(3 * a + ph[1]) + 0.05 * math.sin(7 * a + ph[2])) * math.cos(a), cy + rad * (1 + 0.20 * math.sin(2 * a + ph[0]) + 0.12 * math.sin(3 * a + ph[1]) + 0.05 * math.sin(7 * a + ph[2])) * math.sin(a), 0.0012) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], [tuple(range(n))]))
    soup(pools, wet, "Puddle")
    use("coat", (W - 0.12, y, 1.35), (0.26, 0.50, 0.95), "Your coat", 1.5)
    # an umbrella and boots nobody has moved since spring
    for k, (bx, by, a) in enumerate(((W - 0.150, y - 0.60, 0.12), (W - 0.165, y - 0.46, -0.10))):
        boot(bx, by, math.pi + a, k)
    ux, uy = W - 0.075, y + 0.300
    e = [rod((0, 0, 0.0), (0, 0, 0.86), [(0, 0.002), (0.02, 0.005), (0.06, 0.006), (1.0, 0.0055)], steel, "Umbrella stick", 10),
         curve([(0, 0, 0.84), (0, 0, 0.90), (0.022, 0, 0.935), (0.050, 0, 0.925), (0.058, 0, 0.892)], 0.0095, pale, "Umbrella crook", res=4)]
    fold = [[((0.012 + q * (1 + 0.28 * math.cos(8 * a))) * math.cos(a), (0.012 + q * (1 + 0.28 * math.cos(8 * a))) * math.sin(a), zz) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)] for q, zz in ((-0.006, 0.06), (0.006, 0.12), (0.020, 0.40), (0.026, 0.60), (0.016, 0.66), (0.002, 0.70))]
    e.append(loft(fold, cloths[1], "Umbrella", (True, True), 60))
    move(e, M(ux, uy, z - 0.905, 0, 0, 2.6))


# ---------------------------------------------------------------- south and west walls
def radiator():
    """Cast iron, painted too many times, with Olive's old towel over it."""
    x0, y, n = 0.36, 0.135, 13
    hard = []
    for k in range(n):
        x = x0 + k * 0.058
        for dy in (-0.045, 0.045):
            rings = []
            for z, a, b in ((0.10, 0.012, 0.018), (0.13, 0.024, 0.026), (0.16, 0.020, 0.024), (0.60, 0.020, 0.024), (0.64, 0.024, 0.026), (0.675, 0.018, 0.020)):
                rings.append([(x + a * math.cos(q), y + dy + b * math.sin(q), z) for q in np.linspace(0, 2 * math.pi, 10, endpoint=False)])
            loft(rings, cream, "Radiator column", (True, True), 60)
        for z in (0.135, 0.625):
            small(x, y, z - 0.018, 0.046, 0.13, 0.036, cream, 0.014, "Radiator link", segments=2)
        hard.append(box(x, y, 0.10, 0.05, 0.142, 0.578, cream, 0.02, "Stop", 2))
    for x in (x0, x0 + (n - 1) * 0.058):
        for dy in (-0.05, 0.05):
            rod((x, y + dy, 0), (x, y + dy, 0.12), [(0, 0.018), (0.15, 0.012), (1, 0.016)], cream, "Radiator foot", 10)
    xe = x0 + n * 0.058
    tube([(xe - 0.03, y, 0.135), (xe + 0.045, y, 0.135)], 0.011, brass, "Radiator tail", res=3)
    lathe([(0.016, 0), (0.016, 0.028), (0.020, 0.032), (0.022, 0.060), (0.017, 0.066), (0.0001, 0.067)], black, "Radiator valve", 18, loc=(xe + 0.045, y, 0.125))
    tube([(xe + 0.045, y, 0.0), (xe + 0.045, y, 0.13)], 0.009, brass, "Radiator pipe", res=3)
    g = grid_cloth(lambda a, b: True, x0 + 0.13, x0 + 0.55, y - 0.24, y + 0.30, 0.0155, 0.715, terry, "Olive's towel")
    g.rotation_euler = (0, 0, 0)
    wallb = box(1.0, 0.0, 0, 2, 0.05, 1.2, wallp, 0, "Stop")
    settle(g, hard + [wallb], 60, thick=0.006, stiff=5, bend=0.9, mass=0.4)
    for o in hard + [wallb]:
        bpy.data.objects.remove(o)
    use("towel", (x0 + 0.34, y + 0.07, 0.56), (0.46, 0.20, 0.36), "Olive’s old towel", 1.6, "diet")
    # above it, a poster she took home when they changed the frames
    f = mat("Poster", image=ART / "kitchen_poster.png", rough=0.45, dirt=0.1, stain=0.08)
    px, pw, ph, pz = 0.80, 0.56, 0.80, 1.16
    panel(px, 0.020, pz, pw, ph, f, "+y", "Poster")
    for s in (-1, 1):
        box(px + s * (pw / 2 + 0.013), 0.020, pz - 0.026, 0.026, 0.028, ph + 0.052, dark, 0.005, "Poster frame", 2)
    for z in (pz - 0.026, pz + ph):
        box(px, 0.020, z, pw, 0.028, 0.026, dark, 0.005, "Poster frame", 2)


def clock():
    """Over the worktop, right of the window. Eight minutes past eleven."""
    x, z, r = 3.245, 1.965, 0.118
    y = D
    lathe([(r + 0.014, 0.0), (r + 0.018, 0.006), (r + 0.016, 0.022), (r + 0.006, 0.034), (r - 0.002, 0.036), (r - 0.005, 0.026)], brass, "Clock case", 56, loc=(x, y, z), rot=(math.pi / 2, 0, 0))
    disc(PAPERS["clock"], r - 0.003, 0.024, pages, "Clock face", M(x, y, z, math.pi / 2), 48)
    for ang, L, w, o in ((11 + 8 / 60, 0.058, 0.0062, 0.0268), (8 / 5, 0.088, 0.0044, 0.0284)):
        a = ang / 12 * 2 * math.pi
        e = mesh([(-w / 2, -0.016, 0), (w / 2, -0.016, 0), (w * 0.35, L * 0.92, 0), (0, L, 0), (-w * 0.35, L * 0.92, 0)], [(0, 1, 2, 3, 4)], black, "Clock hand")
        move([e], M(x, y - o, z, math.pi / 2) @ Matrix.Rotation(-a, 4, "Z"))
    lathe([(0.0055, 0.0), (0.005, 0.003), (0.0001, 0.004)], brass, "Clock boss", 14, loc=(x, y - 0.0286, z), rot=(math.pi / 2, 0, 0))
    lathe([(r - 0.002, 0.034), (r * 0.6, 0.0385), (0.0001, 0.040)], clear, "Clock glass", 40, loc=(x, y, z), rot=(math.pi / 2, 0, 0))
    sound("clock", (x, y - 0.05, z), "loop_clock", 0.4)
    use("clock", (x, y - 0.03, z), (0.28, 0.12, 0.28), "Clock", 2.2)


def sill_plants():
    """Thyme that Olive sits on, a jade plant, a jar with a cutting in it."""
    r = random.Random(8)
    z = WZ0 + 0.0025
    # jade, right-hand end
    x, y = 2.785, 4.555
    lathe([(0.0001, 0.0), (0.044, 0.0), (0.046, 0.003), (0.058, 0.082), (0.064, 0.084), (0.065, 0.100), (0.060, 0.102), (0.057, 0.088), (0.0001, 0.084)], clay, "Jade pot", 32, loc=(x, y, z))
    lathe([(0.0001, 0.090), (0.056, 0.086)][::-1], soil, "Jade soil", 20, loc=(x, y, z))
    pads = []

    def branch(p, d, L, w, deep):
        q = p + d * L
        rod(p, q, [(0, w), (1, w * 0.78)], mat_stem, "Jade stem", 8)
        if deep == 0:
            for k in range(6):
                a = k * 1.9 + r.uniform(-0.3, 0.3)
                e = (Vector((math.cos(a), math.sin(a), r.uniform(0.2, 0.9)))).normalized()
                v, f = ball((0, 0, 0), 0.5, 4, 8)
                Q = e.to_track_quat("X", "Z").to_matrix()
                s = r.uniform(0.022, 0.032)
                c = q + e * s * 0.55 - d * 0.012 * (k // 2)
                pads.append(([tuple(c + Q @ Vector((t[0] * s * 1.15, t[1] * s * 0.80, t[2] * s * 0.26))) for t in v], f))
            return
        for k in range(2 + (deep > 1)):
            e = (d * 0.8 + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0.0, 0.8))) * 0.75).normalized()
            branch(q, e, L * r.uniform(0.65, 0.9), w * 0.68, deep - 1)
    mat_stem = pale
    branch(Vector((x, y, z + 0.085)), Vector((0.06, -0.04, 1)).normalized(), 0.055, 0.0085, 2)
    soup(pads, leaf, "Jade leaves", 180)
    # thyme, left, flattened on one side by a cat
    x, y = 1.115, 4.575
    lathe([(0.0001, 0.0), (0.040, 0.0), (0.042, 0.003), (0.052, 0.074), (0.057, 0.076), (0.058, 0.090), (0.053, 0.092), (0.051, 0.079), (0.0001, 0.076)], clay, "Thyme pot", 28, loc=(x, y, z))
    lathe([(0.0001, 0.082), (0.050, 0.078)][::-1], soil, "Thyme soil", 18, loc=(x, y, z))
    lv = []
    for k in range(34):
        a, q = r.uniform(0, 6.28), 0.040 * math.sqrt(r.random())
        d = Vector((math.cos(a) * 0.55 + 0.30, math.sin(a) * 0.45 - 0.12, r.uniform(0.35, 1.0))).normalized()
        p = Vector((x + q * math.cos(a), y + q * math.sin(a), z + 0.079))
        L = r.uniform(0.05, 0.10)
        e = p + d * L + Vector((0, 0, -0.012))
        tube([tuple(p), tuple(p.lerp(e, 0.5) + Vector((0, 0, 0.005))), tuple(e)], 0.0006, pale, "Thyme stem", res=0)
        for j in range(9):
            t = 0.2 + 0.8 * j / 8
            c = p.lerp(e, t) + Vector((0, 0, 0.005 * math.sin(math.pi * t)))
            for s in (-1, 1):
                w = Vector((-d.y * s + r.uniform(-0.3, 0.3), d.x * s + r.uniform(-0.3, 0.3), 0.45)).normalized() * 0.0052
                n = w.cross(d).normalized() * 0.0017
                lv.append(([tuple(c), tuple(c + w * 0.55 + n), tuple(c + w), tuple(c + w * 0.55 - n)], [(0, 1, 2, 3)]))
    soup(lv, leaf, "Thyme", 180)
    # a cutting rooting in a jam jar
    x, y = 1.435, 4.612
    lathe([(0.0001, 0.003), (0.029, 0.003), (0.031, 0.0), (0.033, 0.004), (0.033, 0.074), (0.028, 0.084), (0.028, 0.096), (0.030, 0.097)], clear, "Cutting jar", 28, loc=(x, y, z))
    lathe([(0.0001, 0.0525), (0.0315, 0.0525)][::-1], clear, "Jar water", 24, loc=(x, y, z))
    lv = []
    for k, (a, L) in enumerate(((0.4, 0.17), (2.4, 0.13), (4.4, 0.15))):
        d = Vector((math.cos(a) * 0.35, math.sin(a) * 0.22 - 0.1, 1)).normalized()
        p, e = Vector((x, y, z + 0.012)), Vector((x, y, z + 0.012)) + d * L
        curve([tuple(p), tuple(p.lerp(e, 0.5) - Vector((d.x, d.y, 0)) * 0.010), tuple(e)], 0.0016, leaf, "Cutting", res=1, steps=3)
        for j in range(3):
            w = Vector((math.cos(a + j * 2.2), math.sin(a + j * 2.2) - 0.2, 0.25))
            lv.append(lay_leaf(p.lerp(e, 0.72 + 0.14 * j), w, 0.055, 0.048, (0, 0, 1), 0, 0.35))
    soup(lv, leaf, "Cutting leaves", 60).modifiers.new("Thick", "SOLIDIFY").thickness = 0.0005


def loose():
    """What is left lying about: a rag rug, a dish cloth, soap, a match, crumbs."""
    # rag rug by the sink: rows of plaited rag
    x0, x1, y0, n = 1.62, 2.62, 3.10, 17
    cols = (cloths[0], linen, cloths[1], cloths[3], check, linen, cloths[2])
    r = random.Random(12)
    rows = {}
    for k in range(n):
        y = y0 + k * 0.0285
        pts = [(x0 + (x1 - x0) * i / 30 + r.uniform(-0.003, 0.003), y + 0.004 * math.sin(i * 0.4 + 1) + 0.002 * math.sin(i * 1.9 + k), 0.0068) for i in range(31)]
        v, f = [], []
        N = 7
        for i, p in enumerate(pts):
            w = 0.0150 + 0.0016 * math.sin(i * 2.4 + k * 1.7)
            v += [(p[0], p[1] + w * math.cos(a), max(0.0006, p[2] + 0.0062 * math.sin(a))) for a in np.linspace(0.0, math.pi, N)]
        f = [(i * N + j, i * N + j + 1, (i + 1) * N + j + 1, (i + 1) * N + j) for i in range(30) for j in range(N - 1)]
        rows.setdefault(r.randrange(len(cols)), []).append((v, f))
    for c, bits in rows.items():
        soup(bits, cols[c], "Rag rug", 180)
    # soap in a dish, a brush, washing-up on the rack: one plate, one glass
    z = TOP
    x, y = SX + 0.36, SY + 0.235
    lathe([(0.0001, 0.004), (0.030, 0.004), (0.044, 0.012), (0.046, 0.013), (0.031, 0.0), (0.0001, 0.0)][::-1], cream, "Soap dish", 28, loc=(x - 0.03, y, z))
    box(x - 0.03, y, z + 0.0055, 0.056, 0.036, 0.014, cream, 0.007, "Soap", 3, rot=(0, 0, 0.3))
    rx = SX + 0.44
    for k in range(9):
        curve([(rx - 0.11 + k * 0.026, SY - 0.15, z + 0.012), (rx - 0.11 + k * 0.026, SY - 0.05, z + 0.012), (rx - 0.11 + k * 0.026, SY + 0.02, z + 0.085), (rx - 0.11 + k * 0.026, SY + 0.09, z + 0.012), (rx - 0.11 + k * 0.026, SY + 0.14, z + 0.012)], 0.0019, steel, "Rack wire", res=1, steps=3)
    for yy in (SY - 0.15, SY + 0.14):
        tube([(rx - 0.115, yy, z + 0.010), (rx + 0.105, yy, z + 0.010)], 0.0026, steel, "Rack rail", res=1)
        for s in (-0.10, 0.09):
            lathe([(0.005, 0), (0.005, 0.010)], black, "Rack foot", 8, loc=(rx + s, yy, z))
    lathe([(0.0001, 0.0), (0.055, 0.0), (0.060, 0.003), (0.098, 0.012), (0.100, 0.014), (0.097, 0.0145), (0.060, 0.006), (0.0001, 0.005)], cream, "Washed plate", 40, loc=(rx - 0.020, SY + 0.010, z + 0.112), rot=(0, math.pi / 2 + 0.10, 0))
    lathe([(0.034, 0.0), (0.0325, 0.001), (0.0285, 0.088), (0.0001, 0.090), (0.0001, 0.094), (0.030, 0.095), (0.034, 0.002)][::1], clear, "Washed glass", 22, loc=(rx + 0.055, SY - 0.09, z + 0.015))
    # dish cloth slung over the tap side of the sink
    g = grid_cloth(lambda a, b: True, SX - 0.20, SX - 0.02, SY - SD / 2 - 0.12, SY - SD / 2 + 0.13, 0.0125, z + 0.035, check, "Dish cloth")
    stop = [box(SX - 0.1, SY - SD / 2 - 0.010, z - 0.2, 0.5, 0.040, 0.21, stone, 0.004, "Stop", 2), box(SX - 0.1, SY - SD / 2 - 0.12, z - 0.1, 0.5, 0.24, 0.1005, stone, 0, "Stop")]
    settle(g, stop, 45, thick=0.002, stiff=4, bend=0.12)
    for o in stop:
        bpy.data.objects.remove(o)
    # recipe card and receipt by the stove; a pen
    sheet(PAPERS["receipt"], 0.052, 0.090, pages, "Receipt", M(3.24, 4.02, z + 0.0016, -math.pi / 2, 0, 0.5) , 4, 6, 0.0, 0.010)
    crumbs = []
    for k in range(70):
        a, b = r.gauss(1.62, 0.13), r.gauss(3.92, 0.06)
        if 3.79 < b < 4.0:
            crumbs.append(ball((a, b, z + 0.0008), r.uniform(0.0005, 0.0014), 3, 5, 0.7))
    soup(crumbs, pale, "Crumbs")


# ---------------------------------------------------------------- the birthday film, much later
PWX, PWY, PWZ, PW, PH = 0.0, 1.86, 1.17, 1.46, 1.095


def projection():
    """A picture on the bare wall, additive: black light adds nothing, so the plaster shows until the film runs."""
    o = panel(PWX + 0.0016, PWY, PWZ, PW, PH, film, "+x", "Birthday film")
    n = film.node_tree
    e, end = next(x for x in n.nodes if x.type == "EMISSION"), next(x for x in n.nodes if x.type == "OUTPUT_MATERIAL")
    t, a = n.nodes.new("ShaderNodeBsdfTransparent"), n.nodes.new("ShaderNodeAddShader")
    n.links.new(e.outputs[0], a.inputs[0])
    n.links.new(t.outputs[0], a.inputs[1])
    n.links.new(a.outputs[0], end.inputs[0])
    kit.MATS["Birthday film"]["additive"] = True
    art = ART / "kitchen_film.png"
    if art.exists():
        i = n.nodes.new("ShaderNodeTexImage")
        i.image = bpy.data.images.load(str(art))
        u = n.nodes.new("ShaderNodeUVMap")
        u.uv_map = "Tile"
        n.links.new(u.outputs[0], i.inputs[0])
        n.links.new(i.outputs[0], e.inputs[0])
    o.visible_shadow = False
    # what the wall gives back, and what leaks from the lamp house
    light("area", (PWX + 0.05, PWY, PWZ + PH / 2), (1.0, 0.62, 0.30), 9.0, "film", PW, aim=(2, PWY, PWZ + PH / 2 - 0.25), size_y=PH)
    light("point", (TX + 0.10, TY + 0.02, TZ + 0.13), 2500, 0.35, "film", 0.03)


def outside_light():
    sky((0.09, 0.17, 0.32), 0.05)
    cx = (WX0 + WX1) / 2
    light("area", (cx, GY + 0.45, 1.95), (0.40, 0.60, 1.0), 54, "night", 2.1, aim=(cx - 0.1, 2.0, 0.55), size_y=1.2)     # wet sky
    light("area", (cx, 3.72, 1.95), (0.42, 0.60, 1.0), 20, "night", 1.85, aim=(cx + 0.45, 1.3, 0.0), size_y=0.8)          # the same, let out past the deep reveal
    light("spot", (4.6, 9.4, 4.6), (1.0, 0.46, 0.14), 260, "night", 0.12, aim=(1.35, 3.1, 0.35), angle=30, blend=0.5)      # a harbour lamp, a long way off


# ---------------------------------------------------------------- build
def run(name, *fs):
    if part(name):
        for f in fs:
            f()


run("shell", shell, window, outside_light)
run("units", worktop, cupboards, splashback)
run("lamp", lamp_)
run("phone", phone_, tin_)
run("bowl", bowl_, spoon_, keys_)
run("cat", olive)
run("dish", cat_corner)
run("hooks", hooks)
run("stove", stove, pots_by_stove)
run("cabinet", cabinet, bluetin)
run("fridge", fridge)
run("corner", corner_shelves)
run("films", film_shelf)
run("linen", linen_cupboard)
run("table", table, chairs)
run("door", hall_door)
run("coat", coat_hook)
run("walls", radiator, clock)
run("plants", sill_plants)
run("loose", loose)
run("film", projection)

# ---------------------------------------------------------------- where the player goes
walk("kitchen", [(0.02, 0.02, 0), (W - 0.02, 0.02, 0), (W - 0.02, DY0 + 0.02, 0), (W + 0.10, DY0 + 0.02, 0), (W + 0.10, DY1 - 0.02, 0), (W - 0.02, DY1 - 0.02, 0), (W - 0.02, D, 0), (0.02, D, 0)], "tile")
spot("wake", (1.80, 3.38, 0), (1.86, 4.05, 1.02))
spot("door", (4.55, 1.00, 0), (1.8, 3.4, 1.1))
spot("table", (2.35, 2.45, 0), (1.72, 1.80, 0.8))
spot("cat", (2.05, 3.42, 0), (2.21, 4.50, 1.36))
spot("film", (3.05, 1.90, 0), (0.0, 1.86, 1.6))
sound("rain", ((WX0 + WX1) / 2, GY, 1.7), "loop_rain_glass", 0.7)
probe((2.0, 2.9, 1.45), (0, 1.6, 0), (3.5, D, H))
probe((4.0, 2.4, 1.45), (2.6, 0, 0), (W, D, H))
probe((1.5, 1.0, 1.45), (0, 0, 0), (3.2, 2.4, H))
mirror_floor(0)

shot("wake", (1.80, 3.33, 1.56), (1.84, 4.06, 1.03), 23)
shot("room", (4.75, 0.86, 1.58), (1.75, 3.60, 1.12), 20)
shot("table", (2.85, 2.95, 1.50), (1.55, 1.70, 0.78), 26)
shot("cat", (1.98, 3.90, 1.44), (2.21, 4.50, 1.335), 38)
shot("key", (4.72, 1.88, 1.50), (5.16, 2.02, 1.43), 34)
shot("stove", (3.55, 2.75, 1.58), (4.12, 4.20, 1.18), 24)
shot("dark", (4.75, 0.86, 1.58), (1.75, 3.60, 1.12), 20, layers={"lit": 0, "film": 0})
shot("film", (3.35, 2.95, 1.55), (0.30, 1.70, 1.35), 24, layers={"lit": 0, "film": 1})
# closer, for our own eyes
shot("phone", (1.80, 3.66, 1.18), (1.80, 4.08, 0.955), 32)
shot("window", (2.0, 2.4, 1.6), (1.95, 4.5, 1.5), 22)
shot("west", (4.4, 2.3, 1.6), (0.3, 1.9, 1.25), 20)
shot("south", (1.9, 3.7, 1.6), (2.9, 0.2, 1.1), 20)
shot("east", (2.6, 1.6, 1.6), (5.2, 2.2, 1.2), 22)
shot("fridge", (4.55, 2.95, 1.45), (4.85, 3.85, 1.15), 28)
shot("bowlup", (1.52, 3.62, 1.22), (1.60, 3.98, 0.91), 34)
shot("coat", (4.0, 2.5, 1.5), (5.15, 2.75, 1.15), 28)
shot("cabinet", (3.75, 3.35, 1.72), (3.85, 4.25, 1.88), 30)
shot("films", (3.65, 1.35, 1.25), (3.65, 0.1, 0.98), 26)
shot("chair", (2.35, 3.35, 1.25), (1.67, 2.62, 0.66), 32)
shot("dish", (1.35, 2.70, 1.35), (0.45, 3.70, 0.45), 26)
shot("splicer", (1.45, 1.10, 1.22), (1.84, 1.80, 0.75), 34)
shot("shelf", (0.95, 3.10, 1.60), (0.45, 4.30, 1.72), 28)
shot("linen", (2.10, 1.55, 1.45), (2.07, 0.20, 1.00), 26)
for q in kit._shots.values():
    q["layers"].setdefault("film", 0)
if os.environ.get("OPEN"):                                    # for our own pictures: every door and drawer open, towels moved
    C.view_layer.update()
    for q in kit.meta["doors"]:
        if q["name"] == "towels" and os.environ["OPEN"] == "doors":
            continue
        by = Matrix.Translation(q["slide"]) if "slide" in q else Matrix.Translation(q["hinge"]) @ Matrix.Rotation(math.radians(q["open"]), 4, Vector(q["axis"])) @ Matrix.Translation([-c for c in q["hinge"]])
        for o in list(C.scene.objects):
            if o.get("node") == q["name"] and not (o.parent and o.parent.get("node") == q["name"]):
                o.matrix_world = by @ o.matrix_world
finish()
