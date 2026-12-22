"""The Marlow's lobby. x -4.4..7.8, y 0.9..11, floor 0.16. North (+y) is the auditorium; the street is south."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from kit import *  # noqa: E402,F403
from kit import _under  # noqa: E402

zone("lobby", layers=("night", "lit", "booth"), exposure=0.35, kelvin_=3700, air=(0.012, 0.009, 0.007), haze=0.004)
rng = random.Random(26)
F, H = 0.16, 3.76          # floor and ceiling
WEST, EAST, SOUTH, NORTH = -4.4, 7.8, 0.9, 11.0

# ---------------------------------------------------------------- surfaces
terrazzo = mat("Terrazzo", "terrazzo_tiles", 2.2, (0.62, 0.55, 0.48), (0.10, 0.42), normal=0.25, coat=0.35, mirror=1.0, dirt=0.5, stain=0.22)
black_t = mat("Black terrazzo", "terrazzo_tiles", 1.6, (0.055, 0.05, 0.05), (0.10, 0.42), normal=0.25, coat=0.35, mirror=1.0, dirt=0.3)
red_t = mat("Oxblood terrazzo", "terrazzo_tiles", 1.6, (0.27, 0.045, 0.035), (0.10, 0.42), normal=0.25, coat=0.35, mirror=1.0, dirt=0.3)
carpet = mat("Fan carpet", "own_carpet", 1.7, (0.62, 0.55, 0.55), 0.95, normal=1.0, sheen=0.35, stain=0.3, stain_scale=1.4)
walnut = mat("Walnut", "walnut_veneer", 1.5, (0.50, 0.34, 0.25), (0.28, 0.62), normal=0.5, coat=0.45, grain=True, dirt=0.5, wear=0.5, low=0.45)
burr = mat("Cherry", "lacquered_cherry_wood", 1.3, (0.40, 0.19, 0.12), (0.22, 0.5), normal=0.4, coat=0.6, grain=True, dirt=0.45, wear=0.4, low=0.35)
ebony = mat("Ebonised", "walnut_veneer", 1.2, (0.055, 0.042, 0.038), (0.18, 0.5), normal=0.3, coat=0.6, dirt=0.3, wear=0.9, low=0.3)
plaster = mat("Cream plaster", "painted_plaster_wall", 2.4, (0.60, 0.49, 0.36), (0.6, 0.95), normal=0.7, dirt=0.5, stain=0.28, stain_scale=0.6)
ceiling = mat("Ceiling plaster", "painted_plaster_wall", 3.0, (0.52, 0.43, 0.32), (0.7, 1.0), normal=0.5, dirt=0.4, stain=0.3, stain_scale=0.5)
gilt = mat("Gilt", None, 1, (0.62, 0.38, 0.13), 0.36, metal=1.0, dirt=0.6, wear=0.4, stain=0.3, stain_scale=3)
brass = mat("Brass", "metal_plate", 0.6, (0.93, 0.62, 0.27), (0.14, 0.44), metal=1.0, normal=0.12, dirt=0.55, wear=0.5, stain=0.25, stain_scale=4)
bronze = mat("Dark bronze", "metal_plate", 0.6, (0.32, 0.19, 0.10), (0.24, 0.55), metal=1.0, normal=0.15, dirt=0.5, wear=1.3, stain=0.25, stain_scale=4)
steel = mat("Steel", "metal_plate", 0.5, (0.72, 0.71, 0.70), (0.2, 0.5), metal=1.0, normal=0.15, dirt=0.4)
velvet = mat("Curtain velvet", "own_velvet", 0.5, (0.42, 0.018, 0.024), 0.9, normal=0.6, sheen=1.0, dirt=0.75, stain=0.2)
marble = mat("Counter marble", "marble_01", 1.4, (0.26, 0.24, 0.22), (0.08, 0.3), normal=0.2, coat=0.3, dirt=0.35)
plastic = mat("Black plastic", None, 1, (0.018, 0.018, 0.019), 0.42, dirt=0.3, stain=0.2, stain_scale=8)
rubber = mat("Cable", None, 1, (0.012, 0.012, 0.012), 0.6, dirt=0.2, stain=0)
gaffer = mat("Gaffer tape", None, 1, (0.022, 0.021, 0.02), 0.8, dirt=0.3, stain=0.3, stain_scale=12)
paper = mat("Paper", None, 1, (0.72, 0.68, 0.58), 0.9, dirt=0.3, stain=0.12, stain_scale=5)
enamel = mat("Booth enamel", "painted_concrete", 1.5, (0.36, 0.045, 0.035), (0.2, 0.5), normal=0.12, coat=0.5, dirt=0.4, wear=0.7, low=0.4)
cream = mat("Booth cream", "painted_concrete", 1.5, (0.72, 0.62, 0.45), (0.25, 0.5), normal=0.12, coat=0.4, dirt=0.45, wear=0.3, low=0.4)
teal = mat("Booth curtain", "own_velvet", 0.4, (0.022, 0.12, 0.115), 0.92, normal=0.6, sheen=0.8, dirt=0.7)
leather = mat("Red leather", "leather_red_02", 0.7, (0.55, 0.42, 0.4), (0.3, 0.7), normal=0.9, dirt=0.5, wear=0.6)
wire = mat("Chain", None, 1, (0.35, 0.33, 0.3), 0.4, metal=1.0, stain=0.3, stain_scale=20)
faded = mat("Unfaded paint", "painted_plaster_wall", 2.4, (0.80, 0.68, 0.51), (0.7, 0.95), normal=0.6, dirt=0.1, stain=0.1)
pane = glass("Door glass", dirt=0.35, rain=True)
case_glass = glass("Case glass", dirt=0.25)
pic_glass = glass("Picture glass", dirt=0.2)
alabaster = glow("Alabaster", (1.0, 0.55, 0.22), 4.2, "lit")
sconce = glow("Sconce glass", (1.0, 0.52, 0.2), 5.0, "lit")
cove = glow("Cove tube", (1.0, 0.50, 0.19), 9.0, "lit")
exit_red = glow("Exit sign", (1.0, 0.05, 0.02), 5.0, "night")
booth_white = glow("Booth panel", (1.0, 0.86, 0.66), 3.0, "booth")
screen = glow("Sound desk screen", (0.45, 0.62, 1.0), 0.9, "night", dynamic="stream")
tv_screen = glow("Television", (0.5, 0.62, 0.8), 0.7, "night", dynamic="tv")
led_g, led_r = glow("Green light", (0.1, 1.0, 0.25), 6, "night"), glow("Red light", (1.0, 0.04, 0.02), 8, "night")
FUT = "/System/Library/Fonts/Supplemental/Futura.ttc"
pic = lambda n, name=None, **k: mat(name or n, image=ART / (n + ".png"), rough=k.pop("rough", 0.6), dirt=0.0, stain=0.1, **k)


def quad(pts, m, name="Floor"):
    return mesh(pts, [tuple(range(len(pts)))], m, name)


# ---------------------------------------------------------------- floor: terrazzo with a sunburst, divided by brass
P0 = (0.0, 1.0)            # the sunburst rises from the doors
quad([(WEST, SOUTH - 0.2, F), (EAST, SOUTH - 0.2, F), (EAST, NORTH, F), (WEST, NORTH, F)], terrazzo)
z = F + 0.0008
for k in range(12):
    a0, a1 = math.radians(k * 15), math.radians(k * 15 + 7.5)
    r0, r1 = 1.25, 3.35 - 0.35 * (k % 2)
    pts = [(P0[0] + r0 * math.cos(a0), P0[1] + r0 * math.sin(a0), z), (P0[0] + r1 * math.cos(a0), P0[1] + r1 * math.sin(a0), z),
           (P0[0] + r1 * math.cos(a1), P0[1] + r1 * math.sin(a1), z), (P0[0] + r0 * math.cos(a1), P0[1] + r0 * math.sin(a1), z)]
    quad(pts, red_t if k % 2 else black_t, "Ray")
half = [(P0[0] + 1.0 * math.cos(a), P0[1] + 1.0 * math.sin(a), z) for a in np.linspace(0, math.pi, 40)]
quad(half, black_t, "Sun")
for r in (1.0, 1.25, 3.5, 3.62):
    pts = [(P0[0] + r * math.cos(a), P0[1] + r * math.sin(a)) for a in np.linspace(0, math.pi, 64)]
    sweep(pts, [(-0.005, F + 0.0012), (0.005, F + 0.0012)], brass, "Divider")
for y in (4.95, 5.10, 10.75):
    box((WEST + EAST) / 2, y, F - 0.01, EAST - WEST, 0.010, 0.0112, brass, 0, "Divider")
# Two runners of carpet from the desk round to the auditorium doors
RUN = 1.7
for sx in (-1, 1):
    box(sx * 2.6, 8.05, F, RUN, 5.85, 0.009, carpet, 0.003, "Runner")
    for e in (-1, 1):
        box(sx * 2.6 + e * (RUN / 2 + 0.018), 8.05, F, 0.036, 5.9, 0.007, brass, 0.002, "Carpet bar")

# ---------------------------------------------------------------- walls
def wall(x0, y0, x1, y1, gaps=(), dado=2.35, name="Wall", top=H):
    """Panelled wall from one point to another, room on its left hand. gaps: (from, to, head height) along it."""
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


# South: the glass doors to the street. North: into the passage. West: the offices. East: stairs and booth.
wall(-3.42, SOUTH, WEST, SOUTH)
wall(EAST, SOUTH, 3.42, SOUTH)
wall(WEST, SOUTH, WEST, NORTH, [(3.1 - 0.52, 3.1 + 0.52, 2.2), (7.3 - 0.52, 7.3 + 0.52, 2.2)])
wall(EAST, NORTH, WEST, NORTH, [(EAST - 2.6 - 0.98, EAST - 2.6 + 0.98, 2.45), (EAST + 2.6 - 0.98, EAST + 2.6 + 0.98, 2.45)])
wall(5.4, 6.0, 5.4, NORTH)                       # side of the stairwell
wall(EAST, 6.0, 5.4, 6.0, [(1.2 - 0.52, 1.2 + 0.52, 2.2)])
wall(EAST, 6.0, EAST, SOUTH)
for y in (1.35, 6.1, 10.72):
    pilaster(WEST, y, "+x")
for x in (-0.95, 0.95, -4.12, 4.35):
    pilaster(x, NORTH, "-y")
pilaster(5.4, 8.5, "-x")
pilaster(EAST, 5.2, "-x")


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
    light("point", (x + n.x, y + n.y, F + z + n.z), 2350, 7, "lit", 0.09)


for a in ((WEST, 6.1, "+x"), (WEST, 1.35, "+x"), (5.4, 8.5, "-x"), (EAST, 5.2, "-x"), (-4.12, NORTH, "-y"), (4.35, NORTH, "-y")):
    n = {"+x": (0.072, 0), "-x": (-0.072, 0), "-y": (0, -0.072)}[a[2]]
    wall_light(a[0] + n[0], a[1] + n[1], a[2])

# ---------------------------------------------------------------- ceiling: three steps down round a long tray, light in the steps
quad([(WEST, SOUTH - 0.2, H), (WEST, NORTH, H), (EAST, NORTH, H), (EAST, SOUTH - 0.2, H)], ceiling, "Ceiling")
def ring(x0, y0, x1, y1, z0, z1, wide, m, name):
    for (cx, cy, w, d) in (((x0 + x1) / 2, y0 + wide / 2, x1 - x0, wide), ((x0 + x1) / 2, y1 - wide / 2, x1 - x0, wide), (x0 + wide / 2, (y0 + y1) / 2, wide, y1 - y0 - 2 * wide), (x1 - wide / 2, (y0 + y1) / 2, wide, y1 - y0 - 2 * wide)):
        box(cx, cy, z0, w, d, z1 - z0, m, 0.006, name)
ring(WEST, SOUTH - 0.2, EAST, NORTH, F + 3.31, F + 3.35, 0.62, ceiling, "Tray")
ring(WEST + 0.6, SOUTH + 0.4, EAST - 0.6, NORTH - 0.6, F + 3.35, F + 3.385, 0.03, gilt, "Tray lip")
ring(WEST + 0.95, SOUTH + 0.75, EAST - 0.95, NORTH - 0.95, H - 0.09, H, 0.22, ceiling, "Tray 2")
ring(WEST + 1.14, SOUTH + 0.94, EAST - 1.14, NORTH - 1.14, H - 0.10, H - 0.07, 0.03, gilt, "Tray lip")
for (x0, y0, x1, y1) in ((WEST + 0.45, SOUTH + 0.3, EAST - 0.45, SOUTH + 0.3), (WEST + 0.45, NORTH - 0.45, EAST - 0.45, NORTH - 0.45), (WEST + 0.45, SOUTH + 0.3, WEST + 0.45, NORTH - 0.45), (EAST - 0.45, SOUTH + 0.3, EAST - 0.45, NORTH - 0.45)):
    tube([(x0, y0, F + 3.38), (x1, y1, F + 3.38)], 0.012, cove, "Cove tube", res=2)
for k in range(24):                             # sunburst in the tray over the desk
    a = math.radians(k * 15)
    o = box(0, 0, 0, 0.05 if k % 2 else 0.09, 0.012, 1.5 if k % 2 else 1.15, gilt, 0.004, "Ceiling ray")
    o.location, o.rotation_euler = (0.9 + 0.42 * math.cos(a), 5.9 + 0.42 * math.sin(a), H - 0.012), (0, math.pi / 2, a)
for r in (0.40, 0.46):
    lathe([(r - 0.018, H - 0.02), (r, H - 0.034), (r + 0.018, H - 0.02), (r + 0.018, H)], gilt, "Ceiling ring", 64, loc=(0.9, 5.9, 0))


def chandelier(x, y, big=1.0, drop=0.42):
    """Tiers of alabaster in brass hoops, the way the old photographs show them."""
    z = H - drop
    tube([(x, y, z), (x, y, H - 0.03)], 0.011, brass, "Rod", res=3)
    lathe([(0.0001, -0.05), (0.05, -0.045), (0.085, -0.02), (0.09, 0.0)], brass, "Rose", 32, loc=(x, y, H - 0.004))
    for r, z0, h in ((0.40, -0.10, 0.13), (0.29, -0.23, 0.12), (0.18, -0.35, 0.115), (0.085, -0.45, 0.095)):
        r *= big
        lathe([(r * 0.86, z0), (r * 0.97, z0 + 0.012), (r, z0 + 0.03), (r, z0 + h - 0.012), (r * 0.96, z0 + h - 0.012)], alabaster, "Tier", 48, loc=(x, y, z))
        for q in (0.0, h - 0.004):
            lathe([(r * 0.99, z0 + q - 0.008), (r + 0.012, z0 + q - 0.007), (r + 0.014, z0 + q + 0.007), (r * 0.99, z0 + q + 0.008)], brass, "Hoop", 48, loc=(x, y, z))
        for a in range(0, 360, 45):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            tube([(x + c * (r + 0.008), y + s * (r + 0.008), z + z0), (x + c * (r + 0.008), y + s * (r + 0.008), z + z0 + h)], 0.0035, brass, "Strap", res=1)
    lathe([(0.0001, -0.50), (0.012, -0.49), (0.022, -0.47), (0.03, -0.45)], brass, "Finial", 20, loc=(x, y, z))
    light("point", (x, y, z - 0.62 * big), 2450, 55 * big, "lit", 0.16)


chandelier(0.9, 5.9, 1.35, 0.42)
for x, y in ((-2.3, 3.0), (2.6, 3.0), (-2.6, 8.9), (3.2, 8.6)):
    chandelier(x, y, 0.85, 0.38)

# ---------------------------------------------------------------- front doors, the inside of the pair seen from the street
D = 0.75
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


for i, mid in enumerate((-2.12, 0.0, 2.12)):
    door_pair(mid, D, F, 0.962, 2.3, street_leaf, f"front{i}", 96, "door.front" if i == 1 else f"door.front{i}", "Front doors", "door.front", 0.35 if i == 1 else 0, None if i == 1 else "Bolted top and bottom.")
    box(mid, D, F + 2.4, 1.9, 0.01, 0.46, pane, 0, "Transom")
box(0, D, F + 2.31, 6.6, 0.16, 0.08, bronze, 0.01, "Transom rail")
box(0, D, F + 2.87, 6.6, 0.20, 0.10, bronze, 0.01, "Head")
for i in range(4):
    x = -3.18 + i * 2.12
    box(x, D, F, 0.17, 0.22, 2.95, bronze, 0.012, "Mullion")
    for d in (-0.05, 0, 0.05):
        box(x + d, D + 0.115, F + 0.1, 0.022, 0.02, 2.7, brass, 0.006, "Reed")
box(0, D + 0.02, F + 2.96, 7.1, 0.34, H - F - 2.96, plaster, 0, "Over doors")
box(0, D - 0.0, F, 6.4, 0.16, 0.014, brass, 0.005, "Threshold")
for sx in (-1, 1):
    box(sx * 3.34, D + 0.02, F, 0.18, 0.34, 2.96, ebony, 0.01, "Jamb")
# coir mat let into the floor, gritty and wet from three hundred pairs of shoes
coir = mat("Coir mat", "hessian_230", 0.35, (0.16, 0.11, 0.07), 0.98, normal=1.0, stain=0.5, stain_scale=2.0)
box(0, 1.55, F - 0.002, 4.6, 1.0, 0.009, coir, 0.003, "Mat")
ring(-2.33, 1.03, 2.33, 2.07, F, F + 0.007, 0.03, brass, "Mat frame")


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


def tieback(x, y, z, side):
    pts = [(x + side * 0.16 * math.cos(a), y - 0.10 * math.sin(a) - 0.01, z - 0.05 * math.sin(a)) for a in np.linspace(0, math.pi, 22)]
    for d in (0, 0.017):
        tube([(p[0], p[1] - d * 0.3, p[2] - d) for p in pts], 0.011, gilt, "Cord", res=3)
    lathe([(0.0001, 0.0), (0.016, -0.004), (0.024, -0.02), (0.02, -0.035), (0.026, -0.045), (0.03, -0.17), (0.024, -0.175), (0.0001, -0.17)], gilt, "Tassel", 18, loc=(x - side * 0.05, y - 0.115, z - 0.05))


# ---------------------------------------------------------------- doors to the passage: padded, with portholes, between curtains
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


for sx, tag in ((-1, "west"), (1, "east")):
    cx = sx * 2.6
    door_pair(cx, 11.1, F, 0.92, 2.36, porthole_leaf, "stalls_" + tag, -88, "door.stalls." + tag, "Auditorium doors", "door.swing")
    for q in (-1, 1):
        box(cx + q * 0.98, 11.08, F, 0.12, 0.26, 2.52, ebony, 0.012, "Jamb")
        box(cx + q * 0.98, 10.945, F, 0.05, 0.02, 2.52, brass, 0.006, "Jamb strip")
    box(cx, 11.08, F + 2.38, 2.08, 0.26, 0.14, ebony, 0.012, "Head")
    panel(cx, 10.945, F + 2.56, 0.86, 0.186, pic("sign_stalls", "Auditorium sign", rough=0.35), name="Auditorium sign")
    box(cx, 10.955, F + 2.545, 0.90, 0.016, 0.216, brass, 0.004, "Sign frame")
    tube([(cx - 1.38, 10.78, F + 2.82), (cx + 1.38, 10.78, F + 2.82)], 0.021, brass, "Curtain pole", res=6)
    for q in (-1, 1):
        lathe([(0.0001, 0), (0.022, 0.006), (0.034, 0.03), (0.022, 0.055), (0.0001, 0.06)], brass, "Pole end", 24, loc=(cx + q * 1.38, 10.78, F + 2.82), rot=(0, q * math.pi / 2, 0))
        gx = cx + q * 1.22
        drape(cx + q * 0.10, cx + q * 1.32, 10.78, F + 0.02, F + 2.80, 0.042, 9, velvet, "Curtain", (F + 1.12, gx, 0.86), seed=3 + q + sx)
        tieback(gx, 10.72, F + 1.13, -q)
        for k in range(10):
            lathe([(0.026, -0.004), (0.031, 0), (0.026, 0.004)], brass, "Ring", 16, loc=(cx + q * (0.13 + k * 0.128), 10.78, F + 2.82), rot=(0, math.pi / 2, 0))

# ---------------------------------------------------------------- offices and stair door
def flush_leaf(x, y, z, w, h, along, knob_side, m=burr):
    """A solid door in a wall. along: unit (x, y) of the leaf from the hinge. Faces both ways."""
    ps = []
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


for name, y, label, art in (("manager", 4.0, "House manager", "sign_manager"), ("cash", 8.2, "Cash office", "sign_cash")):
    frame(-4.44, y, 0.94, 2.1, "y")
    door("office_" + name, flush_leaf(-4.47, y + 0.46, F, 0.92, 2.09, (0, -1), 1), (-4.47, y + 0.46, F), -92, (0, -0.92), "door." + name, label, None, "door.office")
    panel(WEST + 0.034, y - 0.78, F + 1.62, 0.36, 0.12, pic(art, label + " sign", rough=0.35), "+x", label + " sign")
    box(WEST + 0.03, y - 0.78, F + 1.61, 0.008, 0.38, 0.14, brass, 0.002, "Sign plate")
frame(6.6, 6.04, 0.94, 2.1, "x")
fire_door = mat("Stair door", "painted_concrete", 1.6, (0.12, 0.028, 0.024), (0.3, 0.6), normal=0.15, coat=0.25, dirt=0.4, wear=0.8, low=0.5)
door("stair", flush_leaf(7.06, 6.07, F, 0.92, 2.09, (-1, 0), 1, fire_door), (7.06, 6.07, F), 80, (-0.92, 0), "door.stair", "Projection stairs", None, "door.office", 0.2)
panel(6.6, 5.985, F + 2.3, 0.62, 0.254, pic("sign_projection", "Projection sign", rough=0.35), name="Projection sign")
box(6.6, 5.993, F + 2.285, 0.65, 0.012, 0.284, brass, 0.003, "Sign plate")
# The card reader: a small cheap box screwed onto a beautiful wall.
reader = [box(5.88, 5.965, F + 1.06, 0.078, 0.034, 0.128, plastic, 0.007, "Reader", 4), box(5.88, 5.946, F + 1.15, 0.05, 0.003, 0.007, led_g, 0, "Reader light"), box(5.88, 5.9465, F + 1.078, 0.052, 0.002, 0.055, rubber, 0.003, "Reader pad")]
tube([(5.88, 5.975, F + 1.188), (5.88, 5.975, F + 1.6), (5.90, 5.975, F + 1.66), (5.90, 5.975, F + 2.36)], 0.004, plastic, "Reader wire", res=2)
for zz in (1.3, 1.55, 1.9, 2.2):
    box(5.885, 5.975, F + zz, 0.018, 0.008, 0.006, plastic, 0.001, "Clip")
use("reader", (5.88, 5.94, F + 1.12), (0.2, 0.12, 0.24), "Card reader", record="door")

# ---------------------------------------------------------------- the ticket desk: a half-round island faced in ribbed walnut
DX, DY = 0.0, 7.6
plan = [(DX + 1.55 * math.sin(a) * 1.0, DY - 0.62 * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 72)]
plan = [(DX - 1.55, DY + 0.55)] + plan + [(DX + 1.55, DY + 0.55)]
sweep(plan, [(0.03, F), (0.03, F + 0.12), (0.0, F + 0.13), (0.0, F + 0.96)], burr, "Desk front", 60)
sweep(plan, [(0.034, F + 0.0), (0.040, F + 0.02), (0.040, F + 0.10), (0.034, F + 0.125)], bronze, "Desk plinth", 60)
nrm = offsets(plan)
step = 0
dist = 0.0
for i in range(1, len(plan) - 1):                # half-round staves, each a separate stick of timber
    dist += math.dist(plan[i], plan[i - 1])
walkd, nexts = 0.0, 0.0
fine = []
for i in range(len(plan) - 1):
    a, b = Vector(plan[i]), Vector(plan[i + 1])
    L = (b - a).length
    n_ = max(1, int(L / 0.004))
    for k in range(n_):
        fine.append((a.lerp(b, k / n_), nrm[i].lerp(nrm[i + 1], k / n_)))
acc = 0.0
for k in range(1, len(fine)):
    acc += (fine[k][0] - fine[k - 1][0]).length
    if acc > 0.044:
        acc = 0
        p, n = fine[k]
        long = 0.72 + rng.uniform(-0.001, 0.001)
        o = lathe([(0.0195, 0), (0.0195, long)], burr, "Stave", 9, 180, loc=(p.x + n.x * 0.002, p.y + n.y * 0.002, F + 0.17), rot=(0, 0, rng.uniform(0, 6)))
for zz in (0.145, 0.90, 0.93):
    sweep(plan, [(0.0, F + zz), (0.026, F + zz + 0.002), (0.026, F + zz + 0.013), (0.0, F + zz + 0.015)], brass, "Desk band", 60)
top = [(p[0] + n.x * 0.075, p[1] + n.y * 0.075) for p, n in zip(plan, nrm)]
sweep(top, [(-0.02, F + 0.965), (0.0, F + 0.968), (0.006, F + 0.984), (0.0, F + 1.0), (-0.01, F + 1.004)], marble, "Desk edge", 60)
inner = [(DX + 1.18 * math.sin(a), DY - 0.22 * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 72)]
inner = [(DX - 1.18, DY + 0.625)] + inner + [(DX + 1.18, DY + 0.625)]
topin = [(p[0] - n.x * 0.01, p[1] - n.y * 0.01) for p, n in zip(top, nrm)]
N = len(topin)
mesh([(x, y, F + 1.004) for x, y in topin] + [(x, y, F + 1.004) for x, y in inner], [(i, i + 1, N + i + 1, N + i) for i in range(N - 1)], marble, "Desk top")
sweep(inner[::-1], [(0, F), (0, F + 1.004)], walnut, "Desk inside", 60)
for sx in (-1, 1):
    box(DX + sx * 1.365, DY + 0.6, F, 0.40, 0.03, 0.965, walnut, 0.004, "Desk end")
quad([(DX - 1.15, DY - 0.1, F + 0.52), (DX + 1.15, DY - 0.1, F + 0.52), (DX + 1.15, DY + 0.3, F + 0.52), (DX - 1.15, DY + 0.3, F + 0.52)], walnut, "Desk shelf")
# On it: a brass ticket machine, a spike of stubs, a lamp, the last roll, a bell.
def ticket_machine(x, y, z, r):
    e = put(None, "Ticket machine", (x, y, z), (0, 0, r))
    ps = [box(0, 0, 0, 0.36, 0.26, 0.045, bronze, 0.012, "Machine foot", 4), box(0, 0.02, 0.045, 0.33, 0.21, 0.09, steel, 0.02, "Machine body", 5)]
    for k in range(4):
        ps.append(box(-0.115 + k * 0.077, -0.06, 0.135, 0.058, 0.055, 0.006, brass, 0.002, "Slot plate"))
        ps.append(box(-0.115 + k * 0.077, -0.075, 0.139, 0.044, 0.006, 0.0025, plastic, 0, "Slot"))
        ps.append(lathe([(0.0001, 0.03), (0.011, 0.029), (0.013, 0.022), (0.009, 0.012), (0.005, 0.0)], ebony, "Key", 16, loc=(-0.115 + k * 0.077, 0.03, 0.135)))
    t = box(-0.038, -0.078, 0.139, 0.038, 0.0006, 0.055, paper, 0, "Last ticket")
    t.rotation_euler = (0.35, 0, 0.05)
    for p in ps + [t]:
        p.parent = e
ticket_machine(DX + 0.45, DY - 0.42, F + 1.004, 0.22)
bell = (DX - 0.35, DY - 0.5, F + 1.004)
lathe([(0.0001, 0.0), (0.042, 0.0), (0.045, 0.004), (0.043, 0.012), (0.02, 0.014)], ebony, "Bell foot", 32, loc=bell)
lathe([(0.039, 0.016), (0.0395, 0.018), (0.036, 0.034), (0.024, 0.047), (0.008, 0.052), (0.006, 0.058), (0.0065, 0.062), (0.0001, 0.064)], brass, "Bell", 40, loc=bell)
use("bell", (bell[0], bell[1], bell[2] + 0.03), 0.12, "Bell")
lathe([(0.0001, 0.0), (0.075, 0.0), (0.08, 0.008), (0.06, 0.018), (0.016, 0.03), (0.011, 0.06), (0.011, 0.30), (0.02, 0.31)], brass, "Lamp stand", 40, loc=(DX - 0.95, DY - 0.18, F + 1.004))
shade = glow("Green shade", (0.55, 1.0, 0.45), 0.16, "lit")
sh = [( -0.13, 0.0), (0.13, 0.0)]
prof = [(0.075 * math.cos(a), 0.05 * math.sin(a)) for a in np.linspace(0, math.pi, 18)]
v = [(x, -y_ if False else y_, zz) for x in np.linspace(-0.14, 0.14, 2) for y_, zz in prof]
mesh([(a, b, c) for a, b, c in v], [(i, i + 1, 18 + i + 1, 18 + i) for i in range(17)], shade, "Banker's shade", 180, loc=(DX - 0.95, DY - 0.18, F + 1.30), rot=(0.12, 0, 0.35))
light("point", (DX - 0.95, DY - 0.2, F + 1.29), 2500, 3.2, "lit", 0.03)

# ---------------------------------------------------------------- the snack counter on the west wall, glass-fronted
KX, KY0, KY1 = -3.45, 4.85, 7.35
cy, cl = (KY0 + KY1) / 2, KY1 - KY0
box(KX, cy, F, 0.62, cl, 0.12, ebony, 0.008, "Counter plinth")
box(KX - 0.02, cy, F + 0.12, 0.56, cl - 0.04, 0.42, burr, 0.006, "Counter base")
for k in range(6):
    box(KX + 0.265, KY0 + 0.22 + k * 0.412, F + 0.16, 0.012, 0.36, 0.34, walnut, 0.006, "Counter panel")
box(KX, cy, F + 0.54, 0.60, cl, 0.02, brass, 0.005, "Counter band")
box(KX + 0.285, cy, F + 0.56, 0.007, cl - 0.06, 0.41, case_glass, 0, "Counter front")
for y in (KY0 + 0.015, cy, KY1 - 0.015):
    box(KX + 0.285, y, F + 0.56, 0.03, 0.03, 0.42, brass, 0.006, "Counter post")
box(KX, cy, F + 0.98, 0.68, cl + 0.08, 0.035, marble, 0.012, "Counter top", 4)
box(KX - 0.27, cy, F + 0.56, 0.02, cl - 0.04, 0.42, walnut, 0.003, "Counter back")
for zz in (0.70, 0.84):
    box(KX + 0.02, cy, F + zz, 0.46, cl - 0.1, 0.006, case_glass, 0, "Counter shelf")
tube([(KX + 0.05, KY0 + 0.1, F + 0.965), (KX + 0.05, KY1 - 0.1, F + 0.965)], 0.007, glow("Counter tube", (1.0, 0.7, 0.4), 5.0, "lit"), "Counter tube", res=2)
light("area", (KX + 0.05, cy, F + 0.955), 2700, 5, "lit", 0.05, aim=(KX + 0.05, cy, F), size_y=cl - 0.3)
wraps = [mat("Wrapper " + n, None, 1, c, 0.35, metal=m_, coat=0.4, stain=0.1, dirt=0.4) for n, c, m_ in (("red", (0.45, 0.02, 0.02), 0), ("gold", (0.8, 0.5, 0.15), 0.8), ("blue", (0.03, 0.08, 0.32), 0), ("cream", (0.75, 0.62, 0.42), 0), ("green", (0.03, 0.22, 0.09), 0), ("silver", (0.7, 0.7, 0.72), 0.9))]
for zz in (0.565, 0.707, 0.847):
    y = KY0 + 0.12
    while y < KY1 - 0.15:
        w_, h_ = rng.choice([(0.055, 0.10), (0.09, 0.05), (0.07, 0.085), (0.12, 0.03)])
        if rng.random() < 0.62:                   # closing night: more gaps than sweets
            m_ = rng.choice(wraps)
            for k in range(rng.randint(1, 5)):
                box(KX + 0.21 - k * (0.03 if h_ > 0.05 else 0.06), y + rng.uniform(-0.008, 0.008), F + zz, 0.022 if h_ > 0.05 else 0.05, w_, h_, m_, 0.003, "Sweets", rot=(0, 0, rng.uniform(-0.1, 0.1)))
        y += w_ + rng.uniform(0.03, 0.09)
# The popcorn machine, unplugged, the last of it gone cold.
PX, PY, PZ = KX - 0.02, KY1 - 0.42, F + 1.015
box(PX, PY, PZ, 0.46, 0.56, 0.14, enamel, 0.012, "Popper base")
box(PX, PY, PZ + 0.72, 0.46, 0.56, 0.12, enamel, 0.012, "Popper top")
for sx in (-1, 1):
    for sy in (-1, 1):
        box(PX + sx * 0.215, PY + sy * 0.265, PZ + 0.14, 0.025, 0.025, 0.58, brass, 0.005, "Popper post")
    box(PX + sx * 0.215, PY, PZ + 0.14, 0.005, 0.51, 0.58, case_glass, 0, "Popper glass")
    box(PX, PY + sx * 0.265, PZ + 0.14, 0.41, 0.005, 0.58, case_glass, 0, "Popper glass")
lathe([(0.0001, 0.0), (0.07, 0.0), (0.10, 0.02), (0.105, 0.10), (0.11, 0.105), (0.098, 0.105), (0.095, 0.02)], steel, "Kettle", 32, loc=(PX, PY, PZ + 0.46))
tube([(PX, PY, PZ + 0.565), (PX, PY, PZ + 0.72)], 0.008, steel, "Kettle rod")
corn = mat("Popcorn", None, 1, (0.78, 0.62, 0.36), 0.85, dirt=0.6, stain=0.3, stain_scale=40)
bits = []
for k in range(420):
    a, r = rng.uniform(0, 6.28), rng.random()
    x, y = rng.uniform(-0.19, 0.19), rng.uniform(-0.23, 0.23)
    top_ = 0.13 * max(0.0, 1 - ((x + 0.04) / 0.2) ** 2 - ((y - 0.05) / 0.24) ** 2) + 0.012
    c = (PX + x, PY + y, PZ + 0.145 + top_ * (0.55 + 0.45 * rng.random()))
    s = rng.uniform(0.008, 0.013)
    v, f = ball(c, s, 4, 6, rng.uniform(0.7, 1.1))
    bits.append(([(p[0] + rng.uniform(-0.3, 0.3) * s, p[1] + rng.uniform(-0.3, 0.3) * s, p[2] + rng.uniform(-0.3, 0.3) * s) for p in v], f))
soup(bits, corn, "Popcorn")
panel(PX + 0.232, PY, PZ + 0.735, 0.42, 0.09, pic("sign_booth", "Popper sign", rough=0.4), "+x", "Popper sign") if False else None
use("counter", (KX + 0.1, cy - 0.3, F + 1.0), (0.6, 1.2, 0.35), "Snack counter", record="regulars")
# Shelf behind with cups, and a small television that nobody turned off.
box(WEST + 0.13, cy, F + 1.32, 0.24, cl - 0.3, 0.028, ebony, 0.006, "Back shelf")
for y in (KY0 + 0.35, cy, KY1 - 0.35):
    box(WEST + 0.09, y, F + 1.16, 0.14, 0.02, 0.16, brass, 0.004, "Bracket")
cup = mat("Paper cup", None, 1, (0.55, 0.05, 0.04), 0.6, dirt=0.3)
for k in range(7):
    n = rng.randint(3, 11)
    for j in range(n):
        lathe([(0.027, 0), (0.038, 0.095), (0.040, 0.096), (0.040, 0.10), (0.037, 0.10), (0.026, 0.004)], cup if k % 3 else paper, "Cup", 20, loc=(WEST + 0.13, KY0 + 0.32 + k * 0.105, F + 1.348 + j * 0.0125))
TY = KY1 - 0.62
box(WEST + 0.15, TY, F + 1.348, 0.22, 0.44, 0.35, plastic, 0.018, "Television body", 4)
box(WEST + 0.262, TY - 0.035, F + 1.40, 0.006, 0.32, 0.25, tv_screen, 0.0, "Television screen")
for q in (0.02, 0.27):
    box(WEST + 0.264, TY - 0.035, F + 1.385 + q, 0.012, 0.345, 0.014, bronze, 0.004, "Television bezel")
for zz in (1.62, 1.55):
    lathe([(0.0001, 0.014), (0.014, 0.012), (0.016, 0)], steel, "Television knob", 18, loc=(WEST + 0.262, TY + 0.175, F + zz), rot=(0, math.pi / 2, 0))
for q in (-1, 1):
    tube([(WEST + 0.14, TY, F + 1.70), (WEST + 0.12, TY + q * 0.16, F + 2.02)], 0.0022, steel, "Aerial", res=2)
light("area", (WEST + 0.29, TY - 0.035, F + 1.53), (0.5, 0.65, 1.0), 2.0, "night", 0.3, aim=(0, TY - 0.3, F + 1.2), size_y=0.24)
use("tv", (WEST + 0.2, TY, F + 1.52), (0.3, 0.46, 0.4), "Television", reach=2.4, record="broadcast")
sound("tv", (WEST + 0.3, TY, F + 1.5), "tv", 0.5)

# ---------------------------------------------------------------- the photo wall, between the auditorium doors
WY = NORTH - 0.032
def framed(x, zc, w, h, art, name, tilt=0.0, m=ebony, mount=0.05, record=None, label=None):
    e = put(None, name, (x, WY, zc), (0, tilt, 0))
    b = 0.026
    ps = []
    for q in (-1, 1):
        ps.append(box(0, -0.016, q * (h / 2 + b / 2) - b / 2, w + 2 * b, 0.03, b, m, 0.005, "Frame"))
        ps.append(box(q * (w / 2 + b / 2), -0.016, -h / 2, b, 0.03, h, m, 0.005, "Frame"))
    ps.append(panel(0, -0.008, -h / 2, w, h, paper, name="Mount"))
    ps.append(panel(0, -0.0095, -h / 2 + mount, w - 2 * mount, h - 2 * mount, pic(art, name + " picture", rough=0.5), name=name + " picture"))
    ps.append(box(0, -0.022, -h / 2, w, 0.002, h, pic_glass, 0, "Glass"))
    for p in ps:
        p.parent = e
    if label:
        use(name.lower().replace(" ", "."), (x, WY - 0.03, zc), (w + 0.05, 0.12, h + 0.05), label, 1.9, record)


framed(-0.28, F + 1.62, 0.52, 0.40, "fire_front", "Fire front", 0.012, label="The night of the fire")
framed(0.34, F + 1.56, 0.42, 0.54, "fire_paper", "Fire paper", -0.02, label="Harbor Courier")
framed(-0.28, F + 1.12, 0.34, 0.26, "fire_front", "Small print", -0.03, brass, 0.03)
# A paler patch, a nail, and the caption still pinned under where the picture was.
panel(0.66, WY - 0.0006, F + 0.98, 0.22, 0.22, faded, name="Pale patch")
tube([(0.66, WY + 0.01, F + 1.235), (0.66, WY - 0.02, F + 1.24)], 0.0016, steel, "Nail", res=2)
box(0.66, WY - 0.001, F + 0.93, 0.11, 0.001, 0.026, paper, 0, "Caption")
use("patch", (0.66, WY - 0.02, F + 1.08), (0.28, 0.1, 0.34), "Where a picture hung")
panel(-0.62, WY - 0.004, F + 1.0, 0.15, 0.20, pic("sign_tonight", "Order of the night", rough=0.8), name="Order of the night")
# The convex mirror, high on the pilaster, aimed at the passage.
MX, MZ = 1.42, F + 2.36
prof = [(0.0001, 0.055)] + [(0.20 * math.sin(a), 0.055 - 0.055 * (1 - math.cos(a * 1.0)) / (1 - math.cos(1.25)) * 1.0) for a in np.linspace(0.08, 1.25, 14)]
chrome = mat("Mirror", None, 1, (0.82, 0.83, 0.82), 0.02, metal=1.0, dirt=0, stain=0.05, stain_scale=6)
tilt_ = (math.pi / 2 + 0.38, 0, -0.42)
lathe(prof, chrome, "Convex mirror", 56, 180, loc=(MX, NORTH - 0.17, MZ), rot=tilt_)
lathe([(0.188, -0.012), (0.192, 0.012), (0.205, 0.018), (0.216, 0.008), (0.214, -0.012)], brass, "Mirror rim", 56, loc=(MX, NORTH - 0.17, MZ), rot=tilt_)
tube([(MX, NORTH - 0.15, MZ), (MX, NORTH - 0.03, MZ + 0.02)], 0.012, brass, "Mirror arm")
use("mirror", (MX, NORTH - 0.18, MZ), 0.42, "Convex mirror", 2.6)

# ---------------------------------------------------------------- Sam's sound desk, against the stairwell
SX, SY = 4.88, 7.15
scan_ply = mat("Birch ply", "plywood" if (SCANS / "plywood").exists() else "kitchen_wood", 1.2, (0.55, 0.42, 0.28), (0.45, 0.8), normal=0.4, dirt=0.4, wear=0.3, low=0.2)
box(SX, SY, F + 0.72, 0.72, 1.62, 0.028, scan_ply, 0.004, "Trestle top")
for y in (SY - 0.62, SY + 0.62):
    for q in (-1, 1):
        tube([(SX + q * 0.12, y, F + 0.72), (SX + q * 0.31, y, F + 0.012)], 0.013, plastic, "Trestle leg", res=3)
    tube([(SX - 0.23, y, F + 0.28), (SX + 0.23, y, F + 0.28)], 0.009, plastic, "Trestle bar", res=3)
T = F + 0.748
def mixer(x, y, z, r):
    e = put(None, "Mixer", (x, y, z), (0, 0.0, r))
    ps = [mesh([(-0.24, -0.29, 0), (0.24, -0.29, 0), (0.24, 0.29, 0), (-0.24, 0.29, 0), (-0.24, -0.29, 0.035), (0.24, -0.29, 0.10), (0.24, 0.29, 0.10), (-0.24, 0.29, 0.035)],
               [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], plastic, "Mixer body")]
    top_ = lambda u: 0.035 + (u + 0.24) / 0.48 * 0.065
    ang = -math.atan2(0.065, 0.48)
    caps = [mat("Knob " + n, None, 1, c, 0.5, dirt=0.3, stain=0) for n, c in (("grey", (0.3, 0.3, 0.3)), ("red", (0.5, 0.03, 0.02)), ("blue", (0.04, 0.12, 0.4)))]
    for ch in range(12):
        yy = -0.255 + ch * 0.0425
        for k in range(8):
            u = 0.21 - k * 0.032
            ps.append(lathe([(0.0001, 0.014), (0.0055, 0.013), (0.0065, 0.0)], caps[1 if k == 0 else 2 if k in (3, 4) else 0], "Pot", 10, loc=(u, yy, top_(u)), rot=(0, ang, 0)))
        ps.append(box(-0.13, yy, top_(-0.13) - 0.001, 0.13, 0.004, 0.002, rubber, 0, "Slot", rot=(0, ang, 0)))
        u = -0.09 - rng.uniform(0, 0.08)
        ps.append(box(u, yy, top_(u), 0.022, 0.013, 0.012, paper if ch > 9 else caps[0], 0.002, "Fader", rot=(0, ang, 0)))
    for p in ps:
        p.parent = e
mixer(SX - 0.02, SY + 0.05, T, 0.0)
# laptop, open, still on the stream page
lx, ly = SX + 0.06, SY - 0.55
box(lx, ly, T, 0.235, 0.33, 0.014, steel, 0.005, "Laptop", 3)
box(lx - 0.02, ly, T + 0.0142, 0.10, 0.28, 0.0012, rubber, 0.0, "Keys")
lid = box(0, 0, 0, 0.008, 0.33, 0.225, steel, 0.003, "Laptop lid", 3)
lid.location, lid.rotation_euler = (lx + 0.122, ly, T + 0.012), (0, 0.32, 0)
scr = box(-0.0045, 0, 0.012, 0.001, 0.306, 0.196, screen, 0, "Laptop screen")
scr.parent = lid
light("area", (lx + 0.12, ly, T + 0.13), (0.45, 0.62, 1.0), 1.4, "night", 0.3, aim=(lx - 1, ly, T + 0.5), size_y=0.2)
# the two buttons every station has: black for upstairs, red for the backup
bx, by = SX - 0.24, SY - 0.28
box(bx, by, T, 0.10, 0.16, 0.045, steel, 0.006, "Button box", 3)
btn_k, btn_r = mat("Black button", None, 1, (0.015, 0.015, 0.016), 0.3, coat=0.5, stain=0), mat("Red button", None, 1, (0.55, 0.015, 0.012), 0.3, coat=0.5, stain=0)
for q, m_ in ((-0.036, btn_k), (0.036, btn_r)):
    lathe([(0.0195, 0.0), (0.0205, 0.006), (0.0175, 0.008), (0.0165, 0.004), (0.0162, 0.016), (0.0145, 0.019), (0.0001, 0.0195)], m_, "Button", 28, loc=(bx, by + q, T + 0.045))
use("sound.buttons", (bx, by, T + 0.05), (0.14, 0.2, 0.12), "Two buttons", record="cues")
# headphones, tape, a mug, cables into the floor
hp = [(0.0, 0.082 * math.cos(a), 0.082 * math.sin(a) * 1.15) for a in np.linspace(0, math.pi, 30)]
hx, hy = SX - 0.2, SY + 0.52
tube([(hx + p[2] * 0.96, hy + p[1], T + 0.03 + p[2] * 0.05) for p in hp], 0.006, plastic, "Headband", res=3)
for q in (-1, 1):
    lathe([(0.0001, 0.0), (0.036, 0.0), (0.041, 0.008), (0.039, 0.024), (0.028, 0.03), (0.0001, 0.03)], leather if False else plastic, "Ear cup", 28, loc=(hx - 0.012, hy + q * 0.082, T))
lathe([(0.026, 0.0), (0.054, 0.0), (0.054, 0.048), (0.026, 0.048), (0.026, 0.0)], gaffer, "Tape roll", 40, 30, loc=(SX + 0.23, SY + 0.62, T))
lathe([(0.0001, 0.004), (0.033, 0.0), (0.036, 0.004), (0.038, 0.09), (0.036, 0.092), (0.034, 0.088), (0.033, 0.012), (0.0001, 0.01)], mat("Mug", None, 1, (0.62, 0.58, 0.5), 0.25, coat=0.5, dirt=0.4), "Mug", 36, loc=(SX + 0.22, SY + 0.36, T))
panel(SX + 0.515, SY - 0.42, F + 1.42, 0.24, 0.33, pic("sign_stream", "Live sign", rough=0.85), "-x", "Live sign")
for k in range(6):
    y0 = SY - 0.25 + k * 0.09
    pts = [(SX + 0.24, y0, T + 0.05), (SX + 0.40, y0, T + 0.02), (SX + 0.42, y0 + 0.02, F + 0.4), (SX + 0.36 + k * 0.012, y0 + rng.uniform(-0.1, 0.1), F + 0.01), (SX + 0.30 + k * 0.02, SY + 1.0 + k * 0.03, F + 0.007), (SX + 0.36 + k * 0.014, SY + 2.4, F + 0.007), (SX + 0.38 + k * 0.012, NORTH - 0.02, F + 0.007)]
    cv = bpy.data.curves.new("Lead", "CURVE")
    cv.dimensions, cv.bevel_depth, cv.bevel_resolution, cv.resolution_u = "3D", 0.0042, 2, 8
    sp = cv.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for b_, p in zip(sp.bezier_points, pts):
        b_.co, b_.handle_left_type, b_.handle_right_type = p, "AUTO", "AUTO"
    cv.materials.append(rubber)
    put(cv, "Lead")
for y in (SY + 1.35, SY + 2.3, SY + 3.2):
    box(SX + 0.38, y, F + 0.004, 0.17, 0.05, 0.010, gaffer, 0.003, "Tape", rot=(0, 0, rng.uniform(-0.15, 0.15)))
use("sounddesk", (SX, SY, T + 0.08), (0.7, 1.4, 0.3), "Sam's sound desk")

# ---------------------------------------------------------------- the photo booth
BX, BY = 6.55, 2.55                               # its length lies along x, backed against the east wall
L_, W_, T_ = 2.10, 0.82, 1.98
y0, y1 = BY - W_ / 2, BY + W_ / 2
box(BX, BY, F, L_, W_, 0.09, ebony, 0.01, "Booth plinth")
box(BX, y0 + 0.02, F + 0.09, L_, 0.04, T_ - 0.09, enamel, 0.008, "Booth back")           # far side
box(BX + L_ / 2 - 0.42, BY, F + 0.09, 0.84, W_, T_ - 0.09, enamel, 0.03, "Booth works", 5)   # the machine
box(BX - L_ / 2 + 0.03, BY, F + 0.09, 0.06, W_, T_ - 0.09, enamel, 0.02, "Booth end", 5)
box(BX, BY, F + T_, L_ + 0.05, W_ + 0.05, 0.05, cream, 0.02, "Booth roof", 4)
box(BX - 0.42, BY, F + 0.09, 1.24, W_ - 0.04, 0.02, black_t, 0.0, "Booth floor")
sitx = BX - L_ / 2 + 0.36
for zz in (0.12, 0.15):
    box(BX, y1 + 0.004, F + zz, L_ - 0.1, 0.008, 0.012, brass, 0.003, "Booth line")
# front of the machine: camera glass, lit panels, coin plate, two buttons
fx = BX + L_ / 2 - 0.84
box(fx - 0.004, BY, F + 0.93, 0.008, W_ - 0.12, 0.62, cream, 0.01, "Camera face")
box(fx - 0.011, BY, F + 1.10, 0.008, 0.26, 0.24, glass("Camera glass", (0.08, 0.08, 0.09), 0.1), 0, "Camera glass")
lathe([(0.0001, 0.012), (0.03, 0.01), (0.042, 0.018), (0.045, 0.0)], plastic, "Camera lens", 32, loc=(fx - 0.001, BY, F + 1.22), rot=(0, -math.pi / 2, 0))
for q in (-1, 1):
    box(fx - 0.012, BY + q * 0.24, F + 1.0, 0.01, 0.14, 0.48, booth_white, 0.004, "Booth light")
    box(fx - 0.013, BY + q * 0.24, F + 0.985, 0.012, 0.16, 0.015, steel, 0.003, "Booth light trim")
    box(fx - 0.013, BY + q * 0.24, F + 1.48, 0.012, 0.16, 0.015, steel, 0.003, "Booth light trim")
light("area", (fx - 0.05, BY, F + 1.25), 3600, 10, "booth", 0.5, aim=(sitx, BY, F + 1.0), size_y=0.45)
box(fx - 0.012, BY + 0.02, F + 0.86, 0.02, 0.34, 0.085, steel, 0.005, "Coin plate", 3)
grn = glow("Green button", (0.05, 0.9, 0.25), 2.2, "booth")
lathe([(0.0225, 0.0), (0.024, 0.006), (0.019, 0.009)], steel, "Button ring", 28, loc=(fx - 0.022, BY - 0.08, F + 0.902), rot=(0, -math.pi / 2, 0))
lathe([(0.0185, 0.004), (0.018, 0.013), (0.0145, 0.017), (0.0001, 0.018)], grn, "Green button", 28, loc=(fx - 0.022, BY - 0.08, F + 0.902), rot=(0, -math.pi / 2, 0))
box(fx - 0.024, BY + 0.1, F + 0.88, 0.004, 0.03, 0.045, plastic, 0.001, "Coin slot")
use("booth.button", (fx - 0.03, BY - 0.08, F + 0.9), 0.14, "Green button", 1.7)
# the stool that winds up and down
lathe([(0.0001, 0.0), (0.155, 0.0), (0.165, 0.012), (0.165, 0.04), (0.15, 0.058), (0.0001, 0.064)], leather, "Stool seat", 44, loc=(sitx + 0.05, BY - 0.02, F + 0.50))
lathe([(0.168, 0.008), (0.171, 0.02), (0.168, 0.032)], steel, "Stool rim", 44, loc=(sitx + 0.05, BY - 0.02, F + 0.50))
tube([(sitx + 0.05, BY - 0.02, F + 0.10), (sitx + 0.05, BY - 0.02, F + 0.50)], 0.019, steel, "Stool screw", res=5)
for k in range(30):
    lathe([(0.0195, 0), (0.0215, 0.003), (0.0195, 0.006)], steel, "Thread", 14, loc=(sitx + 0.05, BY - 0.02, F + 0.16 + k * 0.011))
lathe([(0.13, 0), (0.13, 0.012), (0.03, 0.035)], steel, "Stool foot", 36, loc=(sitx + 0.05, BY - 0.02, F + 0.11))
# short curtain over the opening, backdrop behind the stool
tube([(BX - L_ / 2 + 0.05, y1 - 0.02, F + T_ - 0.10), (fx, y1 - 0.02, F + T_ - 0.10)], 0.010, steel, "Booth rail")
drape(BX - L_ / 2 + 0.07, BX - 0.42, y1 - 0.022, F + 0.62, F + T_ - 0.10, 0.022, 8, teal, "Booth curtain", seed=9)
drape_back = drape(-0.36, 0.36, 0, F + 0.4, F + T_ - 0.06, 0.018, 9, teal, "Booth backdrop", seed=11)
drape_back.rotation_euler, drape_back.location = (0, 0, math.pi / 2), (BX - L_ / 2 + 0.095, BY, 0)
# lit header, side sign, the chute where the strips drop
box(BX, y1 + 0.005, F + T_ + 0.05, L_ - 0.1, 0.09, 0.40, cream, 0.02, "Header box", 4)
head_art = mat("Booth header", image=ART / "sign_booth.png", rough=0.4, dirt=0, stain=0, emit=(1.5, "booth"))
panel(BX, y1 + 0.052, F + T_ + 0.09, 1.16, 0.325, head_art, "+y", "Booth header")
for k in range(26):
    lathe([(0.0001, 0.018), (0.009, 0.014), (0.0115, 0.006), (0.008, 0.0)], glow("Booth bulb", (1.0, 0.62, 0.25), 9.0, "booth") if k == 0 else bpy.data.materials["Booth bulb"], "Booth bulb", 12, loc=(BX - 0.88 + k * 0.0704, y1 + 0.052, F + T_ + 0.435 if False else F + T_ + 0.068), rot=(-math.pi / 2, 0, 0)) if abs(k - 12.5) < 13 else None
panel(BX + L_ / 2 - 0.42, y1 + 0.0015, F + 0.62, 0.62, 1.15, pic("sign_booth_side", "Booth side sign", rough=0.35, coat=0.4), "+y", "Booth side sign")
CX_ = fx + 0.1
box(CX_ + 0.03, y1 + 0.006, F + 0.36, 0.15, 0.012, 0.24, steel, 0.004, "Chute plate", 3)
box(CX_ + 0.03, y1 + 0.013, F + 0.39, 0.062, 0.004, 0.18, rubber, 0.0, "Chute slot")
box(CX_ + 0.03, y1 + 0.022, F + 0.375, 0.08, 0.03, 0.012, steel, 0.003, "Chute lip")
use("booth.chute", (CX_ + 0.03, y1 + 0.03, F + 0.48), (0.2, 0.14, 0.3), "Print chute", record="jam")
use("booth", (BX - 0.35, BY, F + 1.1), (1.1, 0.8, 1.6), "Photo booth", 1.9)
# paper props under the bench, as promised in the mail
mous = [(x, 0.012 * math.sin(abs(x) * 52) + 0.010 * math.cos(x * 30)) for x in np.linspace(-0.055, 0.055, 18)]
pv = [(x, q + 0.012, 0) for x, q in mous] + [(x, q - 0.012 * (1 - (abs(x) / 0.06) ** 2), 0) for x, q in mous]
mesh(pv, [(i, 18 + i, 19 + i, i + 1) for i in range(17)], gaffer, "Paper moustache", loc=(sitx + 0.27, BY + 0.14, F + 0.1125), rot=(0, 0, 0.7))
light("point", (BX, y1 + 0.35, F + T_ + 0.25), 2700, 4, "booth", 0.12)
sound("booth", (BX + 0.6, BY, F + 1.0), "booth.hum", 0.35)

# ---------------------------------------------------------------- what the night left behind
# rope posts, one down
def post(x, y, down=None):
    e = put(None, "Rope post", (x, y, F), (0, 0, 0))
    o = lathe([(0.0001, 0.0), (0.155, 0.0), (0.16, 0.008), (0.15, 0.018), (0.06, 0.03), (0.026, 0.05), (0.021, 0.09), (0.021, 0.86), (0.03, 0.87), (0.03, 0.91), (0.024, 0.92), (0.036, 0.94), (0.04, 0.965), (0.032, 0.99), (0.0001, 1.0)], brass, "Rope post", 36)
    o.parent = e
    if down is not None:
        e.rotation_euler, e.location = (0, math.pi / 2 - 0.12, down), (x, y, F + 0.125)
    return e
rp = [(-1.35, 4.75), (0.0, 4.55), (1.35, 4.75)]
for p in rp:
    post(*p)
post(2.35, 4.15, 0.6)
for a, b in zip(rp, rp[1:]):
    pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, F + 0.88 - 0.34 * (1 - (2 * t - 1) ** 2)) for t in np.linspace(0.02, 0.98, 30)]
    tube(pts, 0.017, velvet, "Rope", res=5)
# closing-night board on an easel
ez = put(None, "Easel", (3.95, 3.95, F), (0, 0, -2.45))
for q in (-1, 1):
    tube([(q * 0.30, -0.02, 0), (q * 0.05, 0.10, 1.62)], 0.015, ebony, "Easel leg", res=3).parent = ez
tube([(0, 0.62, 0), (0, 0.10, 1.58)], 0.015, ebony, "Easel leg", res=3).parent = ez
box(0, -0.01, 0.52, 0.62, 0.05, 0.028, ebony, 0.005, "Easel ledge").parent = ez
bd = box(0, 0, 0, 0.60, 0.02, 0.82, ebony, 0.005, "Board")
bd.parent, bd.location, bd.rotation_euler = ez, (0, 0.005, 0.548), (-0.075, 0, 0)
bp = panel(0, -0.0115, 0.03, 0.55, 0.75, pic("sign_tonight", "Closing board", rough=0.4), name="Closing board")
bp.parent = bd
# ticket stubs, petals of confetti, a dropped programme, a lone glove
bits = []
for k in range(150):
    x, y = rng.gauss(0.3, 2.0), rng.gauss(4.4, 2.2)
    if not (WEST + 0.3 < x < 5.2 and 1.3 < y < 10.6) or (abs(x) < 1.7 and 6.8 < y < 8.4) or (x < -3.0 and 4.7 < y < 7.5):
        continue
    a, s = rng.uniform(0, 6.28), rng.uniform(0.006, 0.02)
    lift = 0.0105 if abs(abs(x) - 2.6) < RUN / 2 and y > 5.1 else 0.0016
    q = [(-s, -s * 0.5), (s, -s * 0.5), (s, s * 0.5), (-s, s * 0.5)]
    bits.append(([(x + c * math.cos(a) - d * math.sin(a), y + c * math.sin(a) + d * math.cos(a), F + lift + rng.uniform(0, 0.004)) for c, d in q], [(0, 1, 2, 3)]))
soup(bits[::2], paper, "Stubs")
soup(bits[1::2], wraps[1], "Confetti")
# wet footprints: the last people out, and one set going the other way
wetm = mat("Wet print", None, 1, (0.05, 0.045, 0.04), 0.05, coat=1.0, mirror=1.0, dirt=0, stain=0)
sole = []
for k in range(14):
    t = k / 13
    cx, cy_ = -0.35 + 5.9 * t ** 1.1 + (0.09 if k % 2 else -0.09), 1.7 + 3.4 * t
    a = 1.05 - 0.75 * t
    fade = 1 - 0.55 * t
    for (oy, r1, r2) in ((0.055, 0.044, 0.075), (-0.085, 0.034, 0.042)):
        pts = [(r1 * fade * math.cos(b), oy + r2 * fade * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
        sole.append(([(cx + u * math.sin(a) + v_ * math.cos(a), cy_ - u * math.cos(a) + v_ * math.sin(a), F + 0.0021) for u, v_ in pts], [tuple(range(16))]))
soup(sole, wetm, "Footprints")
# emergency exit sign over the way out, a fire extinguisher, a smoke head
box(0, SOUTH + 0.10, F + 3.02, 0.36, 0.05, 0.15, plastic, 0.008, "Exit box", 3)
letters("EXIT", 0.095, exit_red, FUT, 0, 0.001, 0, loc=(0, SOUTH + 0.127, F + 3.062), rot=(math.pi / 2, 0, math.pi))
light("area", (0, SOUTH + 0.16, F + 3.09), (1.0, 0.06, 0.03), 5.0, "night", 0.3, aim=(0, 4.5, F), size_y=0.12)
place("korean_fire_extinguisher_01", (5.24, 10.72, F), 1.2, 1.0, wet=0.2)

# ---------------------------------------------------------------- light from outside, for when the power goes
sky((0.10, 0.17, 0.30), 0.05)
light("area", (0, -0.9, F + 2.1), (0.45, 0.62, 1.0), 16, "night", 6.0, aim=(0, 3.5, F), size_y=1.6)
light("spot", (-3.2, -6.5, 3.4), 2300, 160, "night", 0.1, aim=(1.4, 4.4, F), angle=52, blend=0.4)

# ---------------------------------------------------------------- where the player can go, and how reflections are taken
walk("lobby", [(WEST, D - 0.4, F), (EAST, D - 0.4, F), (EAST, 6.0, F), (5.4, 6.0, F), (5.4, NORTH + 0.2, F), (WEST, NORTH + 0.2, F)], "terrazzo")
spot("entrance", (0.0, 1.5, F), (0.0, 7.6, 1.6))
spot("photowall", (0.0, 9.9, F), (0.0, NORTH, 1.6))
spot("stairdoor", (6.3, 4.9, F), (6.6, 6.0, 1.4))
spot("booth", (6.0, 3.9, F), (6.4, 2.6, 1.2))
probe((0.0, 3.4, F + 1.5), (WEST, SOUTH, F), (EAST, 5.6, H))
probe((-2.4, 8.4, F + 1.5), (WEST, 5.6, F), (-0.8, NORTH, H))
probe((2.8, 8.2, F + 1.5), (0.8, 5.6, F), (5.4, NORTH, H))
probe((6.3, 4.4, F + 1.4), (5.0, 3.2, F), (EAST, 6.0, H))
mirror_floor(F)

shot("enter", (-0.2, 1.35, F + 1.58), (0.9, 8.0, F + 1.45), 20)
shot("desk", (2.4, 4.3, F + 1.55), (-1.3, 10.2, F + 1.2), 24)
shot("stairs", (2.2, 4.4, F + 1.55), (7.0, 4.6, F + 1.2), 22)
shot("wall", (0.35, 9.35, F + 1.5), (0.05, NORTH, F + 1.4), 24)
shot("counter", (-1.4, 4.4, F + 1.5), (-4.0, 6.8, F + 1.05), 26)
shot("sam", (3.7, 6.1, F + 1.5), (5.0, 7.4, F + 0.8), 28)
shot("dark", (-0.2, 1.35, F + 1.58), (0.9, 8.0, F + 1.45), 20, layers={"lit": 0})
finish()
