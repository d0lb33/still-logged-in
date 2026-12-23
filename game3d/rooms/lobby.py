"""The Marlow's lobby. x -4.4..7.8, y 0.9..11, floor 0.16. North (+y) is the auditorium; the street is south."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from kit import *  # noqa: E402,F403
from kit import _under  # noqa: E402

zone("lobby", layers=("night", "lit", "booth"), exposure=0.35, kelvin_=3500, air=(0.012, 0.009, 0.007), haze=0.004)
rng = random.Random(26)
F, H = 0.16, 3.76          # floor and ceiling
WEST, EAST, SOUTH, NORTH = -4.4, 7.8, 0.9, 11.0

import deco  # noqa: E402
from deco import *  # noqa: E402,F403

import craft as K_  # noqa: E402
from craft import *  # noqa: E402,F403

def walked(g):
    """In from the street, then round the desk to both doors, to the sweets and to the stairs. Ground dull there; still polished where nobody goes."""
    d = K_.near(g, [[(0, 0.9), (0, 3.4), (-2.3, 5.2)], [(0, 3.4), (2.3, 5.2)], [(0.4, 2.8), (4.6, 4.7), (6.6, 5.8)], [(3.2, 4.0), (5.7, 2.7), (6.3, 2.3)], [(-1.6, 4.7), (-2.9, 5.7), (-2.95, 7.4)]])
    on = g.fit(g.add(d, g.mul(g.sub(g.noise(1.3, 5, 0.6), 0.5), 0.9)), 1.15, 0.25)
    return g.fit(on, 0, 1, 1.05, 0.90), g.fit(on, 0, 1, -0.07, 0.07)


def handled_(g):
    """The booth: shoes at the bottom, bags and coats at the hip, fingers by the curtain, sun from the doors on the upper half."""
    x, y, z = g.split(); up = g.sub(z, F); here = g.fit(x, 5.0, 5.2)
    streak = g.noise(6.5, 9, 0.78, g.stretch((1, 1, 11))); blot = g.noise(26, 4, 0.55); big = g.noise(5, 5, 0.6)
    shoe = g.mul(g.mul(g.fit(up, 0.52, 0.16), g.fit(streak, 0.46, 0.60)), here)
    hip = g.mul(g.mul(g.mul(g.fit(up, 0.66, 0.84), g.fit(up, 1.42, 1.14)), g.fit(g.noise(7.0, 9, 0.80, g.stretch((1, 1, 22))), 0.50, 0.62)), here)
    hand = g.mul(g.mul(g.mul(g.fit(y, y1 - 0.24, y1 - 0.04), g.mul(g.fit(up, 0.95, 1.15), g.fit(up, 1.70, 1.45))), g.fit(blot, 0.42, 0.60)), here)
    sun = g.mul(g.mul(g.fit(up, 0.9, 1.8), g.fit(big, 0.25, 0.8)), here)
    light_ = g.add(g.sub(g.sub(g.add(1.0, g.mul(sun, 0.30)), g.mul(shoe, 0.55)), g.mul(hand, 0.32)), g.mul(hip, 0.34))
    return light_, g.add(g.add(g.mul(shoe, 0.22), g.mul(hip, 0.20)), g.add(g.mul(hand, 0.16), g.mul(sun, 0.10)))


def pushed(g):
    """Doors: the hide is rubbed dull and dark round the brass plates, and scuffed at the foot."""
    x, _, z = g.split(); up = g.sub(z, F); a = g.m("ABSOLUTE", g.sub(g.m("ABSOLUTE", x), 2.6)); n_ = g.sub(g.noise(7, 6, 0.6), 0.5)
    r = g.m("SQRT", g.add(g.m("POWER", g.mul(a, 1.0), 2), g.m("POWER", g.mul(g.sub(up, 1.28), 0.62), 2)))
    on = g.fit(g.add(r, g.mul(n_, 0.30)), 0.46, 0.14); foot = g.mul(g.fit(up, 0.75, 0.35), g.fit(g.noise(9, 8, 0.7), 0.44, 0.62))
    return g.sub(g.sub(1.0, g.mul(on, 0.30)), g.mul(foot, 0.22)), g.add(g.mul(on, 0.16), g.mul(foot, 0.12))


BX, BY = 6.678, 1.382                             # the booth: its back to the front wall, its end to the east wall, 4 cm clear of the skirting both ways
y1 = BY + 0.41                                            # the front of the booth
K_.metals(walked)                # brass, marble and terrazzo with a surface of their own; dress() keeps what is already there
panel_wood = mat("Cherry", "rosewood_veneer1", 1.5, (0.135, 0.050, 0.022), (0.12, 0.62), normal=0.7, coat=0.55, dirt=0.45, wear=0.3, low=0.35)
# Alabaster is stone: with the power off it is still pale, and takes what light there is.
mat("Alabaster", None, 1, (0.86, 0.50, 0.23), 0.34, coat=0.35, dirt=0.35, stain=0.25, stain_scale=7, emit=(1.75, "lit"))
mat("Sconce glass", None, 1, (0.88, 0.52, 0.25), 0.22, coat=0.4, dirt=0.35, stain=0.2, stain_scale=9, emit=(2.3, "lit"))
mat("Red leather", "leather_red_02", 0.7, (0.135, 0.013, 0.011), (0.50, 0.88), normal=0.9, coat=0.0, dirt=0.75, wear=0.5, stain=0.22, stain_scale=3, paint=pushed)
deco.dress(globals())
burr = panel_wood
ribs = mat("Desk ribs", "walnut_veneer", 1.5, (0.105, 0.042, 0.019), (0.2, 0.6), normal=0.6, coat=0.45, grain=True, dirt=0.65, wear=0.6, low=0.4)
# ---------------------------------------------------------------- surfaces
enamel = mat("Booth enamel", "own_enamel", 1.0, (0.29, 0.020, 0.014), (0.02, 1.0), normal=1.0, coat=0.45, dirt=0.5, wear=0.35, low=0.45, stain=0.08, stain_scale=2.5, paint=handled_)
cream = mat("Booth cream", "own_enamel", 1.0, (0.60, 0.46, 0.27), (0.04, 1.0), normal=1.0, coat=0.4, dirt=0.5, wear=0.2, low=0.4, stain=0.2, stain_scale=2.5)
teal = mat("Booth curtain", "own_velour", 0.5, (0.010, 0.058, 0.053), 0.95, normal=0.5, sheen=0.12, dirt=0, stain=0)
chrome_ = mat("Stainless", "own_enamel", 0.55, (0.60, 0.59, 0.57), (0.0, 0.85), metal=1.0, normal=0.8, dirt=0.5, wear=0.2, low=0.3, stain=0.15, stain_scale=5)
gap = mat("Shadow gap", None, 1, (0.006, 0.006, 0.006), 0.9, dirt=0.2, stain=0)
crinkle = mat("Crinkle black", "own_crinkle", 0.35, (0.022, 0.022, 0.023), (0.1, 1.0), normal=1.0, dirt=0.35, wear=0.5, stain=0.2, stain_scale=6)
ropecloth = mat("Rope velvet", "own_nap", 0.45, (0.26, 0.010, 0.012), 0.86, normal=0.8, sheen=0.45, dirt=0.4, stain=0.25, stain_scale=9)
faded = mat("Unfaded paint", "walnut_veneer", 1.5, (0.26, 0.12, 0.055), (0.3, 0.6), normal=0.4, coat=0.4, dirt=0.1, stain=0.1)
booth_white = glow("Booth panel", (1.0, 0.70, 0.42), 2.4, "booth")
screen = mat("Sound desk screen", image=ART / "lobby_laptop.png", rough=0.22, dirt=0, stain=0, emit=(0.8, "night"))      # art_lobby.py: locked, with a note of Sam's
tv_screen = glow("Television", (0.5, 0.62, 0.8), 0.7, "night", dynamic="tv")
led_g, led_r = glow("Green light", (0.1, 1.0, 0.25), 6, "night"), glow("Red light", (1.0, 0.04, 0.02), 8, "night")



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
# South: the glass doors to the street. North: into the passage. West: the offices. East: stairs and booth.
panelled(deco, WEST, SOUTH, -3.42, SOUTH)
panelled(deco, 3.42, SOUTH, EAST, SOUTH)
panelled(deco, WEST, NORTH, WEST, SOUTH, [(2.8 - 0.52, 2.8 + 0.52, 2.2), (7.0 - 0.52, 7.0 + 0.52, 2.2)])
panelled(deco, EAST, NORTH, WEST, NORTH, [(EAST - 2.6 - 0.98, EAST - 2.6 + 0.98, 2.45), (EAST + 2.6 - 0.98, EAST + 2.6 + 0.98, 2.45)])
panelled(deco, 5.4, 6.0, 5.4, NORTH)                       # side of the stairwell
panelled(deco, EAST, 6.0, 5.4, 6.0, [(1.2 - 0.52, 1.2 + 0.52, 2.2)])
panelled(deco, EAST, SOUTH, EAST, 6.0)
for y in (1.35, 6.1, 10.72):
    pilaster(WEST, y, "+x")
for x in (-0.95, 0.95, -4.12, 4.35):
    pilaster(x, NORTH, "-y")
pilaster(5.4, 8.5, "-x")
pilaster(EAST, 5.2, "-x")


for a in ((WEST, 6.1, "+x"), (WEST, 1.35, "+x"), (5.4, 8.5, "-x"), (EAST, 5.2, "-x"), (-4.12, NORTH, "-y"), (4.35, NORTH, "-y")):
    n = {"+x": (0.072, 0), "-x": (-0.072, 0), "-y": (0, -0.072)}[a[2]]
    wall_light(a[0] + n[0], a[1] + n[1], a[2])

# ---------------------------------------------------------------- ceiling: three steps down round a long tray, light in the steps
quad([(WEST, SOUTH - 0.2, H), (WEST, NORTH, H), (EAST, NORTH, H), (EAST, SOUTH - 0.2, H)], ceiling, "Ceiling")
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


chandelier(0.9, 5.9, 1.35, 0.42)
for x, y, on in ((-2.3, 3.0, 0), (2.6, 3.0, 1), (-2.6, 8.9, 1), (3.2, 8.6, 0)):   # two have gone and nobody will be replacing them
    chandelier(x, y, 0.85, 0.38, on)

# ---------------------------------------------------------------- front doors, the inside of the pair seen from the street
D = 0.75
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
coir = mat("Coir mat", "hessian_230", 0.35, (0.085, 0.052, 0.028), 0.98, normal=1.0, stain=0.5, stain_scale=2.0)
box(0, 1.55, F - 0.002, 4.6, 1.0, 0.009, coir, 0.003, "Mat")
ring(-2.33, 1.03, 2.33, 2.07, F, F + 0.007, 0.03, brass, "Mat frame")


# ---------------------------------------------------------------- doors to the passage: padded, with portholes, between curtains
for sx, tag in ((-1, "west"), (1, "east")):
    cx = sx * 2.6
    door_pair(cx, 11.1, F, 0.92, 2.36, lambda *a: swing_leaf(deco, gap, *a), "stalls_" + tag, -88, "door.stalls." + tag, "Auditorium doors", "door.swing")
    for q in (-1, 1):
        box(cx + q * 0.98, 11.08, F, 0.12, 0.26, 2.52, ebony, 0.012, "Jamb")
        box(cx + q * 0.98, 10.945, F, 0.05, 0.02, 2.52, brass, 0.006, "Jamb strip")
    box(cx, 11.08, F + 2.38, 2.08, 0.26, 0.14, ebony, 0.012, "Head")
    panel(cx, 10.945, F + 2.90, 0.86, 0.186, pic("sign_stalls", "Auditorium sign", rough=0.35), name="Auditorium sign")
    box(cx, 10.955, F + 2.885, 0.90, 0.016, 0.216, brass, 0.004, "Sign frame"); [box(cx + q * 0.36, 10.982, F + 2.96, 0.030, 0.050, 0.05, brass, 0.002, "Sign bracket") for q in (-1, 1)]
    tube([(cx - 1.38, 10.78, F + 2.82), (cx + 1.38, 10.78, F + 2.82)], 0.021, brass, "Curtain pole", res=6)
    for q in (-1, 1):
        lathe([(0.0001, 0), (0.022, 0.006), (0.034, 0.03), (0.022, 0.055), (0.0001, 0.06)], brass, "Pole end", 24, loc=(cx + q * 1.38, 10.78, F + 2.82), rot=(0, q * math.pi / 2, 0))
        gx = cx + q * 1.22
        drape(cx + q * 0.36, cx + q * 1.34, 10.78, F + 0.02, F + 2.80, 0.042, 9, velvet, "Curtain", (F + 1.12, gx, 0.86), seed=3 + q + sx)
        tieback(gx, 10.72, F + 1.13, -q, NORTH - 0.03)
        for k in range(10):
            lathe([(0.026, -0.004), (0.031, 0), (0.026, 0.004)], brass, "Ring", 16, loc=(cx + q * (0.38 + k * 0.104), 10.78, F + 2.82), rot=(0, math.pi / 2, 0))

# ---------------------------------------------------------------- offices and stair door
for name, y, label, art in (("manager", 4.0, "House manager", "sign_manager"), ("cash", 8.2, "Cash office", "sign_cash")):
    frame(-4.44, y, 0.94, 2.1, "y")
    door("office_" + name, leaf(deco, -4.47, y + 0.46, F, 0.92, 2.09, (0, -1), walnut, gap, False, burr), (-4.47, y + 0.46, F), -92, (0, -0.92), "door." + name, label, None, "door.office")
    panel(WEST + 0.034, y - 0.78, F + 1.62, 0.36, 0.12, pic(art, label + " sign", rough=0.35), "+x", label + " sign")
    box(WEST + 0.03, y - 0.78, F + 1.61, 0.008, 0.38, 0.14, brass, 0.002, "Sign plate")
frame(6.6, 6.04, 0.94, 2.1, "x")
fire_door = mat("Stair door", "own_enamel", 0.9, (0.10, 0.012, 0.010), (0.18, 1.0), normal=1.6, coat=0.3, dirt=0.45, wear=0.8, low=0.5, stain=0.10, stain_scale=2)
door("stair", leaf(deco, 7.06, 6.07, F, 0.92, 2.09, (-1, 0), fire_door, gap), (7.06, 6.07, F), 80, (-0.92, 0), "door.stair", "Projection stairs", None, "door.office", 0.2)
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
sweep(plan, [(0.03, F), (0.03, F + 0.12), (0.0, F + 0.13), (0.0, F + 0.96)], ribs, "Desk front", 60)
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
        o = lathe([(0.0195, 0), (0.0195, long)], ribs, "Stave", 12, 180, loc=(p.x + n.x * 0.002, p.y + n.y * 0.002, F + 0.17), rot=(0, 0, rng.uniform(0, 6)))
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
    ps = [pan((0, 0, 0), X, Y, 0.37, 0.27, bronze, 0.022, 0.030, 0.008, name="Machine foot"), pan((0, 0.0, 0.030), X, Y, 0.35, 0.25, bronze, 0.018, 0.012, 0.004, name="Machine step"),
          pan((0, 0.015, 0.042), X, Y, 0.335, 0.215, chrome_, 0.022, 0.093, 0.012, 0.0006, 3, "Machine body", 8)]
    for q in (-1, 1):                                      # it stands on rubber, and is screwed shut at the sides
        for f in (-1, 1):
            ps.append(lathe([(0.014, -0.0005), (0.016, 0.004), (0.013, 0.006)], rubber, "Machine rubber", 16, loc=(q * 0.16, f * 0.11, 0)))
    T0 = 0.1352
    ps += screwed_plate((0, -0.062, T0), X, Y, 0.318, 0.056, brass, gap, 0.006, "Slot plate", 0.0024, 0.009, 5, 0.0030)
    for k in range(4):
        u = -0.115 + k * 0.077
        ps.append(mould((u, -0.069, T0 + 0.0024), X, Y, 0.052, 0.012, [(0, 0), (0.0008, 0.0022), (0.0026, 0.0026), (0.0036, 0.0)], chrome_, "Slot lip"))
        ps.append(box(u, -0.069, T0 + 0.0022, 0.045, 0.0052, 0.0006, gap, 0, "Slot"))
        ps.append(turned((u, 0.03, T0), Z, [(0.0145, 0), (0.0145, 0.002), (0.011, 0.004), (0.006, 0.0045), (0.006, 0.016), (0.0135, 0.019), (0.0150, 0.0215), (0.0150, 0.025), (0.0138, 0.0265), (0.0128, 0.0262)], chrome_, 28, "Key ring"))
        ps.append(turned((u, 0.03, T0 + 0.0258), Z, [(0.0129, 0.0), (0.009, 0.0016), (0.0001, 0.0022)], cream if k < 3 else enamel, 28, "Key"))
    ps.append(turned((0.1755, 0.03, 0.095), X, [(0.016, -0.008), (0.016, 0.004), (0.010, 0.007), (0.010, 0.016), (0.0001, 0.017)], brass, 24, "Crank boss"))
    ps.append(limb([(0.186, 0.03, 0.095), (0.190, 0.036, 0.082), (0.191, 0.052, 0.050), (0.191, 0.058, 0.040)], [0.0055, 0.005, 0.0045, 0.0050], brass, 12, "Crank"))
    ps.append(turned((0.1905, 0.058, 0.040), X, [(0.0045, 0), (0.0085, 0.004), (0.0105, 0.014), (0.0095, 0.028), (0.006, 0.034), (0.0001, 0.035)], ebony, 20, "Crank handle"))
    t = []                                                  # the last ticket, torn off crooked, curling back on itself
    for i in range(9):
        a = i / 8; t += [(-0.038 - 0.019, -0.069 - 0.012 * a - 0.020 * a * a, T0 + 0.002 + 0.060 * a - 0.014 * a ** 3), (-0.038 + 0.019, -0.069 - 0.010 * a - 0.020 * a * a, T0 + 0.002 + 0.060 * a - 0.014 * a ** 3 + (0.0035 if i == 8 else 0))]
    ps.append(mesh(t, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(8)], paper, "Last ticket", smooth=180))
    for p in ps:
        p.parent = e
ticket_machine(DX + 0.45, DY - 0.42, F + 1.004, 0.22)
bell = (DX - 0.35, DY - 0.5, F + 1.004)
lathe([(0.0001, 0.0), (0.042, 0.0), (0.045, 0.004), (0.043, 0.012), (0.02, 0.014)], ebony, "Bell foot", 32, loc=bell)
lathe([(0.039, 0.016), (0.0395, 0.018), (0.036, 0.034), (0.024, 0.047), (0.008, 0.052), (0.006, 0.058), (0.0065, 0.062), (0.0001, 0.064)], brass, "Bell", 40, loc=bell)
use("bell", (bell[0], bell[1], bell[2] + 0.03), 0.12, "Bell")
# A banker's lamp: green glass cased in white, held by the brass ears at its ends.
green_ = mat("Green shade", None, 1, (0.012, 0.150, 0.050), 0.10, coat=0.8, dirt=0.25, stain=0.12, stain_scale=9, emit=(1.0, "lit"))
milk = mat("Opal lining", None, 1, (0.80, 0.80, 0.68), 0.35, coat=0.3, dirt=0.2, stain=0.08, emit=(0.55, "lit"))
le = put(None, "Banker's lamp", (DX - 0.95, DY - 0.18, F + 1.004), (0, 0, 0.35)); lp = []
def cased(off, m, nm, flip):
    v, f, Nx, Na = [], [], 14, 20
    for i in range(Nx + 1):
        t = -1 + 2 * i / Nx; x = t * (0.132 - off); k = 1 - 0.10 * abs(t) ** 6
        for j in range(Na + 1):
            a = math.radians(-12 + 176 * j / Na); v.append((x, (0.074 - off) * k * math.cos(a) - 0.006, (0.056 - off) * k * math.sin(a) + 0.008 * math.cos(a)))
    for i in range(Nx):
        for j in range(Na):
            q = (i * (Na + 1) + j, (i + 1) * (Na + 1) + j, (i + 1) * (Na + 1) + j + 1, i * (Na + 1) + j + 1); f.append(q if flip else q[::-1])
    for i in (0, Nx):                                      # closed ends, bent down in one piece
        b = i * (Na + 1); f.append(tuple(b + j for j in range(Na + 1)))
    o = mesh(v, f, m, nm, smooth=60); o.location, o.rotation_euler = (0, -0.012, 0.302), (0.12, 0, 0); return o
lp += [cased(0.0, green_, "Banker's shade", False), cased(0.0042, milk, "Shade lining", True)]
lp.append(lathe([(0.0001, 0.0), (0.082, 0.0), (0.086, 0.003), (0.086, 0.009), (0.083, 0.0125), (0.078, 0.014), (0.076, 0.018), (0.062, 0.0225), (0.040, 0.028), (0.024, 0.036), (0.0165, 0.048), (0.0155, 0.056), (0.0195, 0.060), (0.0195, 0.066), (0.012, 0.070), (0.0095, 0.080), (0.0092, 0.236), (0.0135, 0.241), (0.0165, 0.250), (0.0135, 0.259), (0.0095, 0.262), (0.0095, 0.276), (0.0001, 0.277)], brass, "Lamp stand", 44))
lp.append(limb([(-0.139, -0.012, 0.302), (-0.139, 0.012, 0.281), (-0.132, 0.020, 0.268), (-0.08, 0.012, 0.262), (0, 0, 0.260), (0.08, 0.012, 0.262), (0.132, 0.020, 0.268), (0.139, 0.012, 0.281), (0.139, -0.012, 0.302)], 0.0045, brass, 10, "Lamp yoke"))
for q in (-1, 1):
    lp.append(turned((q * 0.133, -0.012, 0.302), (q, 0, 0), [(0.012, -0.002), (0.012, 0.0015), (0.0085, 0.004), (0.0065, 0.010), (0.0085, 0.012), (0.0095, 0.017), (0.006, 0.021), (0.0001, 0.022)], brass, 18, "Shade nut"))
lp.append(limb([(-0.02, -0.02, 0.292), (0.02, -0.02, 0.292)], 0.013, brass, 14, "Lamp holder"))
for k in range(17):                                        # the chain is a string of little balls
    v, f = ball((0.030, -0.036 - 0.002 * math.sin(k * 0.4), 0.286 - k * 0.0050), 0.0019 if k < 16 else 0.0052, 5, 7); lp.append(mesh(v, f, brass, "Pull chain", smooth=180))
lp.append(limb([(-0.03, 0.060, 0.012), (-0.05, 0.10, 0.0035), (-0.03, 0.19, 0.0032), (0.05, 0.24, 0.0032), (0.07, 0.30, 0.0032)], 0.0032, rubber, 8, "Lamp flex"))
for o in lp:
    o.parent = le
light("point", (DX - 0.95, DY - 0.2, F + 1.29), 2500, 3.2, "lit", 0.03)

# ---------------------------------------------------------------- the snack counter on the west wall, glass-fronted
KX, KY0, KY1 = -3.45, 4.85, 7.35
cy, cl = (KY0 + KY1) / 2, KY1 - KY0
box(KX, cy, F, 0.62, cl, 0.12, ebony, 0.008, "Counter plinth")
box(KX - 0.02, cy, F + 0.12, 0.54, cl - 0.04, 0.42, walnut, 0.004, "Counter base")
fz, fh = F + 0.33, 0.40                                    # framed panels, front and both ends, like the walls
nP = 5; pw = (cl - 0.04) / nP
for k in range(nP):
    c = Vector((KX + 0.2505, KY0 + 0.02 + (k + 0.5) * pw, fz)); mould(c, Y, Z, pw - 0.05, fh - 0.07, BOLECTION, ebony, "Counter moulding"); veneer(c + X * -0.004, Y, Z, X, pw - 0.10, fh - 0.12, burr, 1.5, f"counter {k}")
for q in (-1, 1):
    c = Vector((KX - 0.02, cy + q * (cl / 2 - 0.0195), fz)); u = X * -q
    mould(c, u, Z, 0.50, fh - 0.07, BOLECTION, ebony, "Counter moulding"); veneer(c - Y * q * 0.004, u, Z, Y * q, 0.45, fh - 0.12, burr, 1.5, f"counter end {q}")
box(KX, cy, F + 0.54, 0.60, cl, 0.022, brass, 0.005, "Counter band", 3)
box(KX + 0.285, cy, F + 0.56, 0.007, cl - 0.06, 0.41, case_glass, 0, "Counter front")
for q in (-1, 1):
    box(KX, cy + q * (cl / 2 - 0.012), F + 0.56, 0.54, 0.006, 0.41, case_glass, 0, "Counter end glass")
for y in (KY0 + 0.015, cy, KY1 - 0.015):
    box(KX + 0.285, y, F + 0.562, 0.026, 0.026, 0.416, brass, 0.004, "Counter post", 3)
    screws([((KX + 0.2985, y, F + zz), (1, 0, 0)) for zz in (0.585, 0.955)], 0.0042, brass, gap, "Counter screws", int(y * 10))
for q in (-1, 1):
    box(KX - 0.262, cy + q * (cl / 2 - 0.015), F + 0.562, 0.026, 0.026, 0.416, brass, 0.004, "Counter post", 3)
sweep([(KX - 0.33, KY0 - 0.04), (KX + 0.335, KY0 - 0.04), (KX + 0.34, KY0 - 0.035), (KX + 0.34, KY1 + 0.035), (KX + 0.335, KY1 + 0.04), (KX - 0.33, KY1 + 0.04)], [(-0.05, F + 0.979), (-0.006, F + 0.979), (-0.002, F + 0.982), (0.0, F + 0.988), (0.0, F + 0.996), (-0.003, F + 0.999), (-0.003, F + 1.004), (-0.007, F + 1.012), (-0.014, F + 1.015)], marble, "Counter edge", 40)
quad([(KX - 0.335, KY0 - 0.026, F + 1.015), (KX + 0.326, KY0 - 0.026, F + 1.015), (KX + 0.326, KY1 + 0.026, F + 1.015), (KX - 0.335, KY1 + 0.026, F + 1.015)], marble, "Counter top")
quad([(KX - 0.33, KY0 - 0.03, F + 0.980), (KX - 0.33, KY1 + 0.03, F + 0.980), (KX + 0.33, KY1 + 0.03, F + 0.980), (KX + 0.33, KY0 - 0.03, F + 0.980)], ebony, "Counter underside")
box(KX - 0.27, cy, F + 0.56, 0.02, cl - 0.04, 0.42, walnut, 0.003, "Counter back")
greenedge = mat("Glass edge", None, 1, (0.10, 0.30, 0.22), 0.12, coat=0.6, dirt=0.2)
for zz in (0.70, 0.84):
    box(KX + 0.02, cy, F + zz, 0.46, cl - 0.1, 0.006, case_glass, 0, "Counter shelf")
    box(KX + 0.2506, cy, F + zz + 0.0003, 0.0012, cl - 0.1, 0.0054, greenedge, 0, "Shelf edge")
    for y in (KY0 + 0.07, cy - 0.03, cy + 0.03, KY1 - 0.07):
        for x_ in (KX - 0.19, KX + 0.235):
            turned((x_, y, F + zz - 0.012), Z, [(0.0001, 0), (0.004, 0.001), (0.0052, 0.004), (0.0052, 0.0115), (0.0001, 0.012)], brass, 12, "Shelf pin")
tube([(KX + 0.05, KY0 + 0.1, F + 0.965), (KX + 0.05, KY1 - 0.1, F + 0.965)], 0.007, glow("Counter tube", (1.0, 0.7, 0.4), 5.0, "lit"), "Counter tube", res=2)
light("area", (KX + 0.05, cy, F + 0.955), 2700, 5, "lit", 0.05, aim=(KX + 0.05, cy, F), size_y=cl - 0.3)
wraps = [mat("Wrapper " + n, None, 1, c, 0.35, metal=m_, coat=0.4, stain=0.1, dirt=0.4) for n, c, m_ in (("red", (0.45, 0.02, 0.02), 0), ("gold", (0.8, 0.5, 0.15), 0.8))]
printed = mat("Sweet boxes", image=ART / "lobby_sweets.png", rough=0.32, coat=0.35, dirt=0.25, stain=0.1, stain_scale=9)     # art_lobby.py: every name on them is invented
sw = random.Random(8); packs_ = []                         # (corners, face, picture corners) of everything in the case, one mesh
def cell(i): return ((10 + i % 5 * 408) / 2048, 1 - (10 + i // 5 * 648 + 640) / 2048, 400 / 2048, 640 / 2048)
def bar_(i): return ((8 + i % 4 * 512) / 2048, 1 - (1312 + i // 4 * 256 + 240) / 2048, 496 / 2048, 240 / 2048)
def carton(M, w, d, h, art, flap=0.0):
    """A folded carton standing on z 0, its picture on the +x side. The other sides carry on its ground colour; the top is a tuck flap with a line of shadow."""
    a, b, p, q = art; g = 0.0009; v, f, t = [], [], []
    def face_(pts, uv):
        n = len(v); v.extend(M @ Vector(k) for k in pts); f.append(tuple(range(n, n + len(pts)))); t.extend(uv)
    F4 = [(a, b), (a + p, b), (a + p, b + q), (a, b + q)]; side = [(a + p * 0.955, b + q * 0.02), (a + p * 0.995, b + q * 0.02), (a + p * 0.995, b + q * 0.9), (a + p * 0.955, b + q * 0.9)]; top_ = [(a + p * 0.02, b + q * 0.004), (a + p * 0.9, b + q * 0.004), (a + p * 0.9, b + q * 0.02), (a + p * 0.02, b + q * 0.02)]
    bow = 0.0012
    face_([(d / 2, -w / 2 + g, 0), (d / 2 + bow, 0, 0), (d / 2 + bow, 0, h - g), (d / 2, -w / 2 + g, h - g)], [F4[0], (a + p / 2, b), (a + p / 2, b + q), F4[3]]); face_([(d / 2 + bow, 0, 0), (d / 2, w / 2 - g, 0), (d / 2, w / 2 - g, h - g), (d / 2 + bow, 0, h - g)], [(a + p / 2, b), F4[1], F4[2], (a + p / 2, b + q)])
    face_([(-d / 2, w / 2 - g, 0), (-d / 2, -w / 2 + g, 0), (-d / 2, -w / 2 + g, h - g), (-d / 2, w / 2 - g, h - g)], F4)
    face_([(d / 2 - g, w / 2, 0), (-d / 2 + g, w / 2, 0), (-d / 2 + g, w / 2, h - g), (d / 2 - g, w / 2, h - g)], side); face_([(-d / 2 + g, -w / 2, 0), (d / 2 - g, -w / 2, 0), (d / 2 - g, -w / 2, h - g), (-d / 2 + g, -w / 2, h - g)], side)
    for sy in (-1, 1):                                     # the four upright folds
        for sx in (-1, 1):
            k = [(sx * d / 2, sy * (w / 2 - g), 0), (sx * (d / 2 - g), sy * w / 2, 0), (sx * (d / 2 - g), sy * w / 2, h - g), (sx * d / 2, sy * (w / 2 - g), h - g)]; face_(k if sx * sy > 0 else k[::-1], side)
    face_([(d / 2, -w / 2 + g, h - g), (d / 2, w / 2 - g, h - g), (d / 2 - g, w / 2 - g, h), (d / 2 - g, -w / 2 + g, h)], top_)
    face_([(d / 2 - g, -w / 2 + g, h), (d / 2 - g, w / 2 - g, h), (-d / 2 + g, w / 2 - g, h + flap), (-d / 2 + g, -w / 2 + g, h + flap)], top_)
    packs_.append((v, f, t))
def wrapped(M, w, d, h, art):
    """A bar in paper: lying on its back, a puffed sleeve with a crimped fin at each end. w along y, d along x."""
    a, b, p, q = art; v, f, t = [], [], []; Ny, sec = 10, 8
    for i in range(Ny + 1):
        y = -0.5 + i / Ny; e = min(1.0, (0.5 - abs(y)) * 9); fin = i in (0, Ny)
        for k in range(sec):
            c = 2 * math.pi * k / sec; x_ = math.copysign(abs(math.cos(c)) ** 0.5, math.cos(c)); z_ = math.copysign(abs(math.sin(c)) ** 0.6, math.sin(c)); H_ = h * (0.06 if fin else 0.35 + 0.65 * e)
            v.append(M @ Vector((d / 2 * x_ * (1.03 if fin else 1), w * y, h / 2 + z_ * H_ / 2 + (0.0008 * math.sin(i * 5 + k) if not fin else 0)))); t.append((a + p * (i / Ny), b + q * (0.5 - 0.5 * x_)))
    f = [(i * sec + k, i * sec + (k + 1) % sec, (i + 1) * sec + (k + 1) % sec, (i + 1) * sec + k)[::-1] for i in range(Ny) for k in range(sec)]
    packs_.append((v, f, None if False else [t[j] for q_ in f for j in q_]))
for zz, tall in ((0.5625, 0.118), (0.7065, 0.112), (0.8465, 0.108)):
    y, last = KY0 + 0.11, -1
    while y < KY1 - 0.13:
        lying = sw.random() < 0.38
        w_ = 0.128 if lying else 0.074
        if abs(y + w_ / 2 - cy) < w_ / 2 + 0.02:            # not behind the middle post
            y = cy + 0.03; continue
        if sw.random() < 0.70:                               # closing night: there are gaps
            i = sw.randrange(8 if lying else 10); i = (i + 1) % (8 if lying else 10) if i == last else i; last = i; n_ = sw.randint(1, 5); hh = tall * sw.uniform(0.93, 1.0)
            for k in range(n_):
                tilt = sw.gauss(0, 0.035)
                if lying:                                    # bars in a card tray, overlapping like tiles
                    M = Matrix.Translation((KX + 0.195 - k * 0.050, y + w_ / 2 + sw.uniform(-0.003, 0.003), F + zz + 0.0005 + 0.009 * (k > 0))) @ Matrix.Rotation(tilt, 4, "Z") @ Matrix.Rotation(-0.14 if k else 0.0, 4, "Y"); wrapped(M, 0.120, 0.052, 0.011, bar_(i))
                elif k == n_ - 1 and n_ > 2 and sw.random() < 0.5:      # the last has fallen on its back
                    M = Matrix.Translation((KX + 0.205 - k * 0.0262 - 0.012, y + w_ / 2, F + zz + 0.0115)) @ Matrix.Rotation(tilt * 2, 4, "Z") @ Matrix.Rotation(-math.pi / 2, 4, "Y"); carton(M, 0.070, 0.022, hh, cell(i))
                else:
                    M = Matrix.Translation((KX + 0.205 - k * 0.0262, y + w_ / 2 + sw.uniform(-0.003, 0.003), F + zz)) @ Matrix.Rotation(tilt, 4, "Z"); carton(M, 0.070, 0.022, hh, cell(i), 0.004 if sw.random() < 0.2 else 0)
        y += w_ + sw.uniform(0.012, 0.045)
vs_, fs_, ts_ = [], [], []
for v, f, t in packs_:
    n = len(vs_); vs_ += v; fs_ += [tuple(j + n for j in q) for q in f]; ts_ += t
sweets_ = mesh(vs_, fs_, printed, "Sweets", smooth=35); lay = sweets_.data.uv_layers.new(name="Tile"); lay.data.foreach_set("uv", np.array(ts_, np.float32).ravel()); sweets_["own"] = True
# The popcorn machine, unplugged, the last of it gone cold.
PX, PY, PZ = KX - 0.02, KY1 - 0.42, F + 1.015
def coved(z0, z1, m, name, top=None, r=0.035, over=0.0, crown=0.0):
    """A pressed steel tray with round corners, about PX, PY."""
    p = outline(0.46 + 2 * over, 0.56 + 2 * over, r, 7); K = len(p); e = 0.006
    rows = [(1.0, z0), (1.0, z1 - e), (1 - 0.35 * e / 0.23, z1 - 0.3 * e), (1 - e / 0.23, z1)] + ([(0.80, z1 + crown * 0.55), (0.55, z1 + crown * 0.88), (0.25, z1 + crown)] if crown else [])
    v = [(PX + x * k, PY + y * k, z) for k, z in rows for x, y in p]; n = len(rows)
    f = [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for j in range(n - 1) for i in range(K)] + [tuple((n - 1) * K + i for i in range(K)), tuple(range(K))[::-1]]
    return mesh(v, f, m, name, smooth=50)
for sx in (-1, 1):
    for sy in (-1, 1):
        turned((PX + sx * 0.18, PY + sy * 0.23, PZ - 0.0005), Z, [(0.020, 0), (0.021, 0.004), (0.014, 0.012), (0.012, 0.020)], rubber, 20, "Popper foot")
coved(PZ + 0.016, PZ + 0.030, chrome_, "Popper trim", over=0.004)
coved(PZ + 0.030, PZ + 0.128, enamel, "Popper base")
coved(PZ + 0.128, PZ + 0.140, chrome_, "Popper sill", over=0.003)
coved(PZ + 0.720, PZ + 0.732, chrome_, "Popper trim", over=0.003)
coved(PZ + 0.732, PZ + 0.812, enamel, "Popper top")
coved(PZ + 0.812, PZ + 0.822, chrome_, "Popper trim", over=0.004)
coved(PZ + 0.822, PZ + 0.832, enamel, "Popper lid", over=-0.02, crown=0.030)
for sx in (-1, 1):
    for sy in (-1, 1):
        cx_, cy_ = PX + sx * 0.213, PY + sy * 0.263         # corner posts are angle section, rounded outside
        q = [(math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)]; pts = [(cx_ + sx * (0.017 * u - 0.004), cy_ + sy * (0.017 * v_ - 0.004)) for u, v_ in q]
        pts = [(cx_ - sx * 0.022, pts[-1][1])] + pts[::-1] + [(pts[0][0], cy_ - sy * 0.022)]
        ins = [(cx_ - sx * 0.022, cy_ + sy * 0.010), (cx_ + sx * 0.010, cy_ + sy * 0.010), (cx_ + sx * 0.010, cy_ - sy * 0.022)]
        poly = pts + ins[::-1]; K = len(poly); mesh([(x, y, z_) for z_ in (PZ + 0.139, PZ + 0.721) for x, y in poly], [(i, (i + 1) % K, K + (i + 1) % K, K + i) for i in range(K)], chrome_, "Popper post", smooth=40)
        screws([((cx_ + sx * 0.0132, cy_ - sy * 0.010, PZ + zz), (sx, 0, 0)) for zz in (0.155, 0.705)], 0.0036, chrome_, gap, "Popper screws", int(sx + 2 * sy + 5))
    box(PX + sx * 0.215, PY, PZ + 0.14, 0.005, 0.51, 0.58, case_glass, 0, "Popper glass")
    box(PX, PY + sx * 0.265, PZ + 0.14, 0.41, 0.005, 0.58, case_glass, 0, "Popper glass")
hz = PZ + 0.44                                             # its doors are on the side of whoever serves
for sy in (-1, 1):
    box(PX - 0.222, PY + sy * 0.006, PZ + 0.142, 0.008, 0.010, 0.576, chrome_, 0.002, "Popper door edge")
    limb([(PX - 0.226, PY + sy * 0.022, hz - 0.05), (PX - 0.244, PY + sy * 0.022, hz - 0.045), (PX - 0.246, PY + sy * 0.022, hz), (PX - 0.244, PY + sy * 0.022, hz + 0.045), (PX - 0.226, PY + sy * 0.022, hz + 0.05)], 0.0045, chrome_, 10, "Popper handle")
turned((PX, PY, PZ + 0.46), Z, [(0.0001, 0.0), (0.060, 0.0), (0.084, 0.006), (0.098, 0.022), (0.102, 0.045), (0.102, 0.098), (0.107, 0.102), (0.1085, 0.106), (0.106, 0.110), (0.099, 0.109), (0.0975, 0.100), (0.0970, 0.030), (0.06, 0.010), (0.0001, 0.008)], chrome_, 48, "Kettle")
for q in (-1, 1):                                          # two half lids, one left up
    a = np.linspace(-math.pi / 2, math.pi / 2, 20); v = [(0, 0.098 * math.sin(t), 0.0) for t in a] + [(0.098 * math.cos(t), 0.098 * math.sin(t), 0.0) for t in a]
    o = mesh([(x, y, z_ + 0.0) for x, y, z_ in v], [(i, 20 + i, 21 + i, i + 1) for i in range(19)], chrome_, "Kettle lid"); th = o.modifiers.new("Thick", "SOLIDIFY"); th.thickness = 0.0015
    o.location, o.rotation_euler = (PX, PY, PZ + 0.572), (0, -0.95 if q > 0 else 0.0, 0 if q > 0 else math.pi)
limb([(PX, PY, PZ + 0.565), (PX, PY, PZ + 0.722)], 0.007, chrome_, 14, "Kettle rod")
for sy in (-1, 1):
    limb([(PX, PY + sy * 0.103, PZ + 0.52), (PX, PY + sy * 0.125, PZ + 0.525), (PX, PY + sy * 0.128, PZ + 0.56), (PX, PY + sy * 0.128, PZ + 0.722)], 0.006, chrome_, 10, "Kettle hanger")
limb([(PX - 0.02, PY + 0.10, PZ + 0.50), (PX - 0.05, PY + 0.16, PZ + 0.50), (PX - 0.05, PY + 0.22, PZ + 0.60), (PX - 0.04, PY + 0.20, PZ + 0.722)], 0.0045, rubber, 8, "Kettle flex")
turned((PX + 0.06, PY - 0.16, PZ + 0.722), (0, 0, -1), [(0.016, 0), (0.018, 0.012), (0.034, 0.030), (0.036, 0.046), (0.028, 0.050), (0.0001, 0.052)], steel, 24, "Heat lamp")
corn = mat("Popcorn", None, 1, (0.90, 0.76, 0.46), 0.75, dirt=0.35, stain=0.12, stain_scale=70)
husk = mat("Popcorn hull", None, 1, (0.36, 0.15, 0.035), 0.4, coat=0.4, dirt=0.4, stain=0.2, stain_scale=70)
pk = random.Random(41)
def kernel(k):
    """A popped kernel: four or five lobes burst out of one brown hull."""
    vs, fs, ms = [], [], []; n = pk.randint(3, 5)
    for j in range(n + 1):
        a = j * 2 * math.pi / n + pk.uniform(-0.5, 0.5); q = 0.62 if j < n else 0.0; r = pk.uniform(0.52, 0.78) if j < n else 0.62
        v, f = ball((q * math.cos(a), q * math.sin(a), pk.uniform(-0.05, 0.30) + (0.40 if j == n else 0)), r, 3, 7, pk.uniform(0.85, 1.0)); f = [t for t in f]
        v = [(x + pk.uniform(-1, 1) * 0.045, y + pk.uniform(-1, 1) * 0.045, z_ + pk.uniform(-1, 1) * 0.045) for x, y, z_ in v]
        fs += [tuple(i + len(vs) for i in t) for t in f]; vs += v; ms += [0] * len(f)
    v, f = ball((0, 0, -0.35), 0.38, 3, 5, 0.6); fs += [tuple(i + len(vs) for i in t) for t in f]; vs += v; ms += [1] * len(f)
    return vs, fs, ms
kinds_ = [kernel(k) for k in range(12)]; V_, F_, M_ = [], [], []
heap = lambda x, y: 0.115 * math.exp(-((x + 0.05) / 0.112) ** 2 - ((y - 0.07) / 0.125) ** 2) + 0.030 * math.exp(-((x - 0.12) / 0.08) ** 2 - ((y + 0.16) / 0.09) ** 2) + 0.004
for k in range(560):                                       # it has run down into a heap in one corner, with strays; only the skin of the heap is there
    x, y = (pk.gauss(-0.05, 0.088), pk.gauss(0.07, 0.10)) if pk.random() < 0.7 else (pk.uniform(-0.195, 0.195), pk.uniform(-0.245, 0.245)); top_ = heap(x, y)
    if abs(x) > 0.195 or abs(y) > 0.245 or len(V_) > 31000:
        continue
    if top_ < 0.014 and pk.random() < 0.72:
        continue
    s_ = pk.uniform(0.0115, 0.0165); q = Matrix.Translation((PX + x, PY + y, PZ + 0.1405 + max(s_ * 0.6, top_ - s_ * 0.5 + pk.uniform(-0.004, 0.004)))) @ Matrix.Rotation(pk.uniform(0, 6.3), 4, "Z") @ Matrix.Rotation(pk.uniform(0, 6.3), 4, "X") @ Matrix.Scale(s_, 4)
    v, f, m_ = pk.choice(kinds_); n = len(V_); V_ += [q @ Vector(p_) for p_ in v]; F_ += [tuple(i + n for i in t) for t in f]; M_ += m_
under = [(PX + x, PY + y, PZ + 0.1405 + max(0.0, heap(x, y) - 0.021)) for x in np.linspace(-0.2, 0.2, 17) for y in np.linspace(-0.25, 0.25, 21)]
mesh(under, [(i * 21 + j, (i + 1) * 21 + j, (i + 1) * 21 + j + 1, i * 21 + j + 1) for i in range(16) for j in range(20)], mat("Popcorn below", None, 1, (0.40, 0.29, 0.14), 0.85, dirt=0.5, stain=0.3, stain_scale=60), "Popcorn below", smooth=180)
po = mesh(V_, F_, corn, "Popcorn", smooth=180); po.data.materials.append(husk); po.data.polygons.foreach_set("material_index", M_)
sc = turned((PX + 0.10, PY - 0.13, PZ + 0.150), Vector((0.2, 1, 0.12)), [(0.030, 0), (0.036, 0.05), (0.034, 0.10)], chrome_, 24, "Popcorn scoop"); sc.scale = (1, 0.6, 1)
limb([(PX + 0.10, PY - 0.13, PZ + 0.152), (PX + 0.092, PY - 0.17, PZ + 0.156), (PX + 0.082, PY - 0.215, PZ + 0.158)], [0.007, 0.0085, 0.008], ebony, 12, "Scoop handle")
panel(PX + 0.232, PY, PZ + 0.735, 0.42, 0.09, pic("sign_booth", "Popper sign", rough=0.4), "+x", "Popper sign") if False else None
use("counter", (KX + 0.1, cy - 0.3, F + 1.0), (0.6, 1.2, 0.35), "Snack counter", record="regulars")
# Shelf behind with cups, and a small television that nobody turned off.
box(WEST + 0.13, cy, F + 1.32, 0.24, cl - 0.3, 0.028, ebony, 0.006, "Back shelf")
for y in (KY0 + 0.35, cy, KY1 - 0.35):
    limb([(WEST + 0.030, y, F + 1.150), (WEST + 0.050, y, F + 1.165), (WEST + 0.085, y, F + 1.215), (WEST + 0.110, y, F + 1.262), (WEST + 0.150, y, F + 1.292), (WEST + 0.215, y, F + 1.310)], [0.007, 0.0075, 0.008, 0.008, 0.007, 0.006], brass, 12, "Bracket"); screwed_plate((WEST + 0.0185, y, F + 1.225), Y, Z, 0.034, 0.17, brass, gap, 0.008, "Bracket plate", 0.004, 0.010, int(y * 9))
cup = mat("Paper cup", None, 1, (0.50, 0.035, 0.028), 0.55, coat=0.15, dirt=0.35)
def cups(x, y, z, n, r_):
    """Striped paper cups, one in another: rolled lip, a seam down the side, never quite straight."""
    S_, a0 = 20, r_.uniform(0, 6.28); w_, lean_ = r_.uniform(0, 6.28), abs(r_.gauss(0, 0.0011)); v, f, m_, lx, ly = [], [], [], 0.0, 0.0
    for j in range(n):
        lx += r_.gauss(0, 0.0005) + lean_ * math.cos(w_); ly += r_.gauss(0, 0.0005) + lean_ * math.sin(w_); z0 = z + j * 0.0125; last = j == n - 1
        prof = [(0.0385, 0.0815 if j else 0.0), (0.0392, 0.0945), (0.0408, 0.0958), (0.0416, 0.0975), (0.0408, 0.0994), (0.0392, 0.0996), (0.0378, 0.0980)] + ([(0.0265, 0.006), (0.0001, 0.005)] if last else [(0.036, 0.086)])
        if not j: prof[0] = (0.0275, 0.0)
        b = len(v)
        for r, h in prof: v += [(x + lx + r * math.cos(a0 + 2 * math.pi * i / S_), y + ly + r * math.sin(a0 + 2 * math.pi * i / S_), z0 + h) for i in range(S_)]
        for q in range(len(prof) - 1):
            for i in range(S_): f.append((b + q * S_ + i, b + q * S_ + (i + 1) % S_, b + (q + 1) * S_ + (i + 1) % S_, b + (q + 1) * S_ + i)); m_.append(1 if q == 0 and i // 2 % 2 else 0)
    o = mesh(v, f, paper, "Cups", smooth=50); o.data.materials.append(cup); o.data.polygons.foreach_set("material_index", m_)
cr = random.Random(12)
for k in range(7):
    cups(WEST + 0.13 + cr.uniform(-0.01, 0.012), KY0 + 0.32 + k * 0.105 + cr.uniform(-0.006, 0.006), F + 1.348, cr.randint(3, 11), cr)
TY = KY1 - 0.62
box(WEST + 0.147, TY, F + 1.354, 0.214, 0.44, 0.344, walnut, 0.022, "Television body", 4)
for q in (-1, 1):
    turned((WEST + 0.23, TY + q * 0.18, F + 1.348), Z, [(0.011, 0), (0.011, 0.007)], rubber, 14, "Television foot")
box(WEST + 0.262, TY - 0.035, F + 1.40, 0.006, 0.32, 0.25, tv_screen, 0.0, "Television screen")
sc_ = Vector((WEST + 0.2535, TY - 0.035, F + 1.525))
pan((WEST + 0.2535, TY + 0.176, F + 1.525), Y, Z, 0.075, 0.300, crinkle, 0.010, 0.004, 0.002, name="Television panel")
o_, i_ = outline(0.350, 0.300, 0.026, 6), outline(0.306, 0.236, 0.030, 6); K = len(o_); rows_ = [(o_, 0.0), (o_, 0.010), (o_, 0.0125), (i_, 0.0165), (i_, 0.0060)]
mesh([sc_ + Y * x + Z * z_ + X * d_ for (pp, d_) in rows_ for x, z_ in pp], [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for j in range(4) for i in range(K)], crinkle, "Television surround", smooth=35)
mould(sc_ + X * 0.010, Y, Z, 0.356, 0.306, [(0, 0), (0, 0.003), (0.0025, 0.0045), (0.005, 0.003), (0.005, 0.0)], brass, "Television trim")
for zz in (1.62, 1.55):
    turned((WEST + 0.2575, TY + 0.176, F + zz), X, [(0.0225, 0), (0.0225, 0.003), (0.017, 0.0045), (0.0155, 0.006), (0.0148, 0.016), (0.0135, 0.018), (0.0001, 0.0184)], chrome_, 30, "Television knob")
    box(WEST + 0.2763, TY + 0.176, F + zz + 0.004, 0.0008, 0.0018, 0.010, gap, 0, "Knob mark")
for k in range(9):
    box(WEST + 0.2582, TY + 0.176, F + 1.400 + k * 0.0105, 0.0012, 0.052, 0.0042, gap, 0, "Speaker slot")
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
scan_ply = mat("Birch ply", "walnut_veneer", 1.7, (0.40, 0.27, 0.14), (0.40, 0.75), normal=0.4, grain=True, dirt=0.4, wear=0.3, low=0.2)
box(SX, SY, F + 0.72, 0.72, 1.62, 0.028, scan_ply, 0.004, "Trestle top")
for y in (SY - 0.62, SY + 0.62):
    for q in (-1, 1):
        tube([(SX + q * 0.12, y, F + 0.72), (SX + q * 0.31, y, F + 0.012)], 0.013, plastic, "Trestle leg", res=3)
    tube([(SX - 0.23, y, F + 0.28), (SX + 0.23, y, F + 0.28)], 0.009, plastic, "Trestle bar", res=3)
T = F + 0.748
def mixer(x, y, z, r):
    """Twelve channels and two masters in a folded steel tray between wooden cheeks. Everything on it can be turned or pushed, so nothing lines up."""
    e = put(None, "Mixer", (x, y, z), (0, 0.0, r)); e.scale = (1, 0.93, 1); g = random.Random(77)
    W2, D2 = 0.24, 0.29; top_ = lambda u: 0.035 + (u + W2) / 0.48 * 0.065; ang = -math.atan2(0.065, 0.48); n = Vector((-0.065, 0, 0.48)).normalized(); s_ = Vector((0.48, 0, 0.065)).normalized()
    at = lambda u, v, o=0.0: Vector((u, v, top_(u))) + n * o
    ps = [mesh([(-W2, -D2, 0.004), (W2, -D2, 0.004), (W2, D2, 0.004), (-W2, D2, 0.004), (-W2, -D2, 0.0335), (W2, -D2, 0.0985), (W2, D2, 0.0985), (-W2, D2, 0.0335)], [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], crinkle, "Mixer body"),
          pan(Vector((0, 0, 0.0665)), s_, Y, 0.482, 2 * D2, crinkle, 0.004, 0.001, 0.0016, name="Mixer top", rings=2)]
    for q in (-1, 1):                                      # oiled cheeks, rounded where hands rest
        pr = [(-0.252, 0.0), (0.250, 0.0), (0.252, 0.004), (0.252, 0.104), (0.246, 0.112), (0.236, 0.1135), (-0.236, 0.0495), (-0.249, 0.044), (-0.254, 0.034), (-0.254, 0.003)]
        v = [(a, q * (D2 + o), b) for o in (0.0005, 0.017) for a, b in pr]; K = len(pr); f = [tuple(range(K)), tuple(range(K, 2 * K))[::-1]] + [(i, K + i, K + (i + 1) % K, (i + 1) % K) for i in range(K)]
        o = mesh(v, f if q < 0 else [t[::-1] for t in f], walnut, "Mixer cheek", smooth=30); m_ = o.modifiers.new("Edge", "BEVEL"); m_.width, m_.segments = 0.0022, 2; ps.append(o)
    for a in (-0.2, 0.2):
        for b in (-0.25, 0.25):
            ps.append(turned((a, b, 0.0002), Z, [(0.009, 0), (0.0095, 0.002), (0.007, 0.004)], rubber, 14, "Mixer foot"))
    caps = [mat("Knob " + n_, None, 1, c, 0.42, dirt=0.35, stain=0) for n_, c in (("grey", (0.17, 0.17, 0.175)), ("red", (0.42, 0.025, 0.02)), ("blue", (0.035, 0.10, 0.32)))]
    white, pots, lines_, slots = mat("Knob line", None, 1, (0.70, 0.69, 0.64), 0.5, dirt=0.2, stain=0), [], [], []
    def knob(u, v, m, r=0.0062, h=0.0115):
        c, K = at(u, v, 0.001), 14; t0 = g.gauss(0, 1.0); pr = ((1.12, 0), (1.12, 0.0008), (0.98, 0.0016), (0.86, h * 0.92), (0.76, h)); a_ = [2 * math.pi * i / K for i in range(K)]
        vs = [c + (s_ * math.cos(b) + Y * math.sin(b)) * r * k * (1 + (0.05 if i % 2 and j == 2 else 0)) + n * z_ for j, (k, z_) in enumerate(pr) for i, b in enumerate(a_)] + [c + n * h]
        pots.append((vs, [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for j in range(4) for i in range(K)] + [(4 * K + i, 4 * K + (i + 1) % K, 5 * K) for i in range(K)], m))
        d = s_ * math.cos(t0) + Y * math.sin(t0); w_ = n.cross(d) * 0.0005; p0, p1 = c + d * r * 0.12 + n * (h + 0.0003), c + d * r * 0.80 + n * (h + 0.0003); lines_.append(([p0 - w_, p1 - w_, p1 + w_, p0 + w_], [(0, 1, 2, 3)], white))
    def flat(u, v, du, dv, m, o=0.0014):
        c = at(u, v, o); slots.append(([c + s_ * a * du / 2 + Y * b * dv / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], m))
    def fader(u, v, m):
        c, pr = at(u, v, 0.0045), ((-0.0125, 0), (-0.0115, 0.0085), (-0.0035, 0.0100), (0, 0.0072), (0.0035, 0.0100), (0.0115, 0.0085), (0.0125, 0)); K = len(pr)
        pots.append(([c + s_ * a + Y * b * 0.0058 + n * z_ for b in (-1, 1) for a, z_ in pr], [(i, i + 1, K + i + 1, K + i) for i in range(K - 1)] + [tuple(range(K))[::-1], tuple(range(K, 2 * K))], m))
        lines_.append(([c + s_ * a * 0.0007 + Y * b * 0.0056 + n * 0.0076 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], white)); flat(u, v, 0.004, 0.0015, chrome_, 0.0042)
    for ch in range(13):
        yy = -0.262 + ch * 0.0400 + (0.012 if ch == 12 else 0)
        for k in range(8 if ch < 12 else 4):
            knob(0.205 - k * 0.0305, yy, caps[1 if k == 0 else 2 if k in (3, 4) else 0])
        flat(-0.140, yy, 0.128, 0.0030, gap)
        for k in range(9): flat(-0.198 + k * 0.0145, yy + 0.0088, 0.0007, 0.0050 if k % 4 == 0 else 0.0030, white, 0.0012)
        fader(-0.105 - g.uniform(0, 0.080), yy, paper if ch > 9 else caps[0])
        flat(-0.052, yy, 0.0062, 0.0092, caps[1] if ch in (3, 7) else caps[0], 0.0030)
        if ch: flat(0.0, yy - 0.0200 - (0.006 if ch == 12 else 0), 0.440, 0.0006, caps[0], 0.0011)
    tape_ = [at(-0.224, -0.272, 0.0013), at(-0.211, -0.271, 0.0013), at(-0.2115, 0.205, 0.0013), at(-0.2235, 0.209, 0.0013)]; slots.append((tape_, [(0, 1, 2, 3)], paper))      # a strip of tape along the faders, nothing written on it
    ps += [join(pots, "Mixer knobs"), join(lines_, "Mixer lines"), join(slots, "Mixer marks"), screws([(at(a, b, 0.001), n) for a in (-0.230, 0.230) for b in (-0.280, 0, 0.280)], 0.0032, chrome_, gap, "Mixer screws", 3)]
    for k in range(6):                                      # plugs in the back, where the leads go in
        ps.append(turned((W2, -0.30 + k * 0.09 + 0.0, 0.048), X, [(0.0125, -0.002), (0.0125, 0.002), (0.0088, 0.0025), (0.0088, 0.022), (0.0060, 0.030), (0.0045, 0.040), (0.0001, 0.041)], chrome_, 18, "Plug")) if abs(-0.30 + k * 0.09) < 0.28 else None
    ps = [p for p in ps if p]
    for p in ps:
        p.parent = e
mixer(SX - 0.02, SY + 0.10, T, 0.0)
# laptop, open and locked
lx, ly = SX + 0.06, SY - 0.55
box(lx, ly, T, 0.235, 0.33, 0.014, steel, 0.005, "Laptop", 3)
box(lx - 0.02, ly, T + 0.0142, 0.10, 0.28, 0.0012, rubber, 0.0, "Keys")
lid = box(0, 0, 0, 0.008, 0.33, 0.225, steel, 0.003, "Laptop lid", 3)
lid.location, lid.rotation_euler = (lx + 0.122, ly, T + 0.012), (0, 0.32, 0)
scr = panel(-0.0050, 0, 0.012, 0.306, 0.196, screen, "-x", "Laptop screen")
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
lathe([(0.0001, 0.004), (0.033, 0.0), (0.036, 0.004), (0.038, 0.09), (0.036, 0.092), (0.034, 0.088), (0.033, 0.012), (0.0001, 0.01)], mat("Mug", None, 1, (0.62, 0.58, 0.5), 0.25, coat=0.5, dirt=0.4), "Mug", 36, loc=(SX + 0.22, SY + 0.455, T))
panel(SX + 0.515, SY - 0.42, F + 1.42, 0.24, 0.33, pic("sign_stream", "Live sign", rough=0.85), "-x", "Live sign")
for k in range(6):
    y0 = SY - 0.25 + k * 0.09
    pts = [(SX + 0.24, y0, T + 0.05), (SX + 0.40, y0, T + 0.02), (SX + 0.42, y0 + 0.02, F + 0.4), (SX + 0.36 + k * 0.012, y0 + rng.uniform(-0.1, 0.1), F + 0.01), (SX + 0.30 + k * 0.02, SY + 1.0 + k * 0.03, F + 0.007), (SX + 0.36 + k * 0.014, SY + 2.4, F + 0.007), (SX + 0.38 + k * 0.012, NORTH - 0.02, F + 0.007)]
    cv = bpy.data.curves.new("Lead", "CURVE")
    cv.dimensions, cv.bevel_depth, cv.bevel_resolution, cv.resolution_u = "3D", 0.0042, 2, 8
    sp = cv.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i_, (b_, p) in enumerate(zip(sp.bezier_points, pts)):       # handles lie flat where it lies on the floor, so that it never dips through
        p, a_, c_ = Vector(p), Vector(pts[max(0, i_ - 1)]), Vector(pts[min(len(pts) - 1, i_ + 1)]); t_ = (c_ - a_); t_.normalize(); t_.z = 0 if p.z < F + 0.02 else t_.z
        b_.handle_left_type = b_.handle_right_type = "FREE"; b_.co, b_.handle_left, b_.handle_right = p, p - t_ * (p - a_).length * 0.33, p + t_ * (c_ - p).length * 0.33
    cv.materials.append(rubber)
    put(cv, "Lead")
for y in (SY + 1.35, SY + 2.3, SY + 3.2):
    box(SX + 0.38, y, F + 0.004, 0.17, 0.05, 0.010, gaffer, 0.003, "Tape", rot=(0, 0, rng.uniform(-0.15, 0.15)))
use("sounddesk", (SX, SY, T + 0.08), (0.7, 1.4, 0.3), "Sam's sound desk")

# ---------------------------------------------------------------- the photo booth
# BX, BY are at the top, with the marks people leave on it. Its length lies along x, in the corner by the front wall.
L_, W_, T_ = 2.10, 0.82, 1.98
y0, y1 = BY - W_ / 2, BY + W_ / 2
box(BX, BY, F, L_, W_, 0.09, ebony, 0.01, "Booth plinth")
box(BX, y0 + 0.02, F + 0.09, L_, 0.04, T_ - 0.09, enamel, 0.008, "Booth back")           # far side
box(BX + L_ / 2 - 0.42, BY, F + 0.09, 0.84, W_, T_ - 0.09, enamel, 0.03, "Booth works", 5)   # the machine
box(BX - L_ / 2 + 0.03, BY, F + 0.09, 0.06, W_, T_ - 0.09, enamel, 0.02, "Booth end", 5)
box(BX, BY, F + T_, L_ + 0.05, W_ + 0.05, 0.05, cream, 0.02, "Booth roof", 4)
# It is a steel frame with sheets screwed to it: end and back get panels, gaps, a band with speed lines, and a door for whoever empties it.
ex, xb = BX - L_ / 2, BX + L_ / 2
def sheet(c, u, w, z0, z1, m=enamel, seed=1, wave=0.0009, screw=True):
    c = Vector((c[0], c[1], F + (z0 + z1) / 2)); u = Vector(u); n = u.cross(Z); h = z1 - z0
    box(c.x, c.y, F + z0 - 0.003, (w + 0.006) if abs(u.x) else 0.0016, (w + 0.006) if abs(u.y) else 0.0016, h + 0.006, gap, 0, "Panel gap")
    pan(c, u, Z, w, h, m, 0.012, 0.0065, 0.004, wave, seed, "Booth sheet", 6)
    if screw:
        ys = [c.z - h / 2 + 0.028 + (h - 0.056) * i / max(1, round(h / 0.34)) for i in range(max(1, round(h / 0.34)) + 1)]
        screws([(c + u * q * (w / 2 - 0.024) + Z * (z_ - c.z) + n * 0.0062, n) for q in (-1, 1) for z_ in ys], 0.0062, chrome_, gap, "Booth screws", seed)
sheet((ex, BY), -Y, W_ - 0.060, 0.170, 0.905, seed=1)
sheet((ex, BY), -Y, W_ - 0.060, 1.095, 1.945, seed=2)
maker = mat("Maker's plate", image=ART / "lobby_plate.png", rough=0.34, metal=0.85, dirt=0.4, stain=0.2, stain_scale=20)
box(ex - 0.0072, BY - 0.20, F + 0.796, 0.0016, 0.112, 0.057, brass, 0.0006, "Plate back")
panel(ex - 0.0082, BY - 0.20, F + 0.797, 0.110, 0.055, maker, "-x", "Maker's plate")
screws([((ex - 0.0082, BY - 0.20 + a * 0.0500, F + 0.8245 + b * 0.0228), (-1, 0, 0)) for a in (-1, 1) for b in (-1, 1)], 0.0026, brass, gap, "Plate screws", 13)
pan((ex, BY, F + 1.0), -Y, Z, W_ - 0.040, 0.150, cream, 0.004, 0.0065, 0.003, 0.0004, 21, "Booth band", 4)
for zz, r_ in ((0.925, 0.007), (0.965, 0.0045), (1.0, 0.0045), (1.035, 0.0045), (1.075, 0.007)):      # bright trim, bent round the corner in one length
    d_ = 0.0070; R_ = 0.020; arc = [(ex - d_ + R_ - R_ * math.cos(a), y0 - d_ + R_ - R_ * math.sin(a), F + zz) for a in np.linspace(0, math.pi / 2, 7)]
    limb([(ex - d_, y1 - 0.022, F + zz)] + arc + [(ex + 0.10, y0 - d_, F + zz)], r_, chrome_, 10, "Speed line")
for zz, h_ in ((0.095, 0.060), (1.952, 0.024)):              # kick strip and top strip, stainless
    pan((ex, BY, F + zz + h_ / 2), -Y, Z, W_ - 0.02, h_, chrome_, 0.003, 0.0055, 0.002, 0.0004, 31, "Booth strip", 3)
# its cable comes out behind, runs along the skirting and up to a socket
sk = (ex - 0.215, SOUTH + 0.0345, F + 0.265)
box(sk[0], sk[1] + 0.004, sk[2] - 0.060, 0.076, 0.009, 0.120, cream, 0.004, "Socket plate", 3); screws([((sk[0], sk[1] + 0.0088, sk[2] + q * 0.048), (0, 1, 0)) for q in (-1, 1)], 0.0032, brass, gap, "Socket screws", 17)
box(sk[0], sk[1] + 0.022, sk[2] - 0.022, 0.034, 0.028, 0.040, rubber, 0.006, "Plug", 4)
limb([Vector(q) for q in ((ex + 0.12, y0 - 0.012, F + 0.11), (ex + 0.06, y0 - 0.016, F + 0.045), (ex - 0.01, y0 - 0.020, F + 0.010), (ex - 0.07, y0 - 0.004, F + 0.0062), (ex - 0.13, y0 + 0.012, F + 0.0062), (ex - 0.185, y0 + 0.006, F + 0.018), (ex - 0.210, y0 - 0.002, F + 0.070), (sk[0], sk[1] + 0.028, F + 0.150), (sk[0], sk[1] + 0.024, sk[2] - 0.020))], 0.0048, rubber, 10, "Booth cable")
limb([(ex + 0.35, y0 - 0.02, F + 0.128), (ex + 0.36, y0 - 0.05, F + 0.10), (ex + 0.40, y0 - 0.075, F + 0.02), (ex + 0.55, y0 - 0.075, F + 0.0065), (ex + 1.1, y0 - 0.05, F + 0.0065), (xb - 0.02, y0 - 0.05, F + 0.0065)], 0.0060, rubber, 10, "Booth cable")
box(BX - 0.42, BY, F + 0.09, 1.24, W_ - 0.04, 0.02, rubber, 0.0, "Booth floor")
sitx = BX - L_ / 2 + 0.36
for zz in (0.12, 0.15):
    box(BX, y1 + 0.004, F + zz, L_ - 0.1, 0.008, 0.012, brass, 0.003, "Booth line")
# front of the machine: camera glass, lit panels, coin plate, two buttons
fx = BX + L_ / 2 - 0.84
box(fx - 0.004, BY, F + 0.93, 0.008, W_ - 0.12, 0.62, cream, 0.01, "Camera face")
screws([((fx - 0.0082, BY + q * 0.33, F + zz), (-1, 0, 0)) for q in (-1, 1) for zz in (0.955, 1.24, 1.525)], 0.0055, chrome_, gap, "Face screws", 4)
mould((fx - 0.0085, BY, F + 1.22), -Y, Z, 0.290, 0.270, [(0, 0), (0, 0.006), (0.003, 0.009), (0.011, 0.009), (0.015, 0.006), (0.015, 0)], chrome_, "Camera trim")
screws([((fx - 0.0222, BY + 0.02 + q * 0.155, F + zz), (-1, 0, 0)) for q in (-1, 1) for zz in (0.873, 0.932)], 0.0045, chrome_, gap, "Coin screws", 5)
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
head_art = mat("Booth header", image=ART / "sign_booth.png", rough=0.4, dirt=0, stain=0, emit=(1.0, "booth"))
panel(BX, y1 + 0.052, F + T_ + 0.09, 1.16, 0.325, head_art, "+y", "Booth header")
for k in range(26):
    lathe([(0.0001, 0.018), (0.009, 0.014), (0.0115, 0.006), (0.008, 0.0)], glow("Booth bulb", (1.0, 0.62, 0.25), 9.0, "booth") if k == 0 else bpy.data.materials["Booth bulb"], "Booth bulb", 12, loc=(BX - 0.88 + k * 0.0704, y1 + 0.052, F + T_ + 0.435 if False else F + T_ + 0.068), rot=(-math.pi / 2, 0, 0)) if abs(k - 12.5) < 13 else None
mould((xb - 0.42, y1 + 0.0004, F + 1.195), -X, Z, 0.648, 1.178, BEAD, chrome_, "Sign trim")
CX_0 = fx + 0.13
screws([((CX_0 + a * 0.066, y1 + 0.0122, F + zz), (0, 1, 0)) for a in (-1, 1) for zz in (0.370, 0.590)], 0.0040, chrome_, gap, "Chute screws", 9)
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
light("point", (BX, y1 + 0.35, F + T_ + 0.25), 2500, 6, "booth", 0.12)
sound("booth", (BX + 0.6, BY, F + 1.0), "booth.hum", 0.35)

# ---------------------------------------------------------------- what the night left behind
# rope posts, one down
def post(x, y, down=None, spin=0.0):
    e = put(None, "Rope post", (x, y, F), (0, 0, 0))
    o = lathe([(0.0001, 0.0), (0.150, 0.0), (0.157, 0.002), (0.160, 0.007), (0.160, 0.014), (0.156, 0.018), (0.151, 0.019), (0.149, 0.0225), (0.135, 0.0275), (0.105, 0.034), (0.070, 0.042), (0.048, 0.052), (0.036, 0.066), (0.0315, 0.078), (0.0315, 0.084), (0.0275, 0.086), (0.0275, 0.093), (0.0225, 0.096),
               (0.0215, 0.104), (0.0212, 0.30), (0.0215, 0.835), (0.0245, 0.839), (0.0245, 0.846), (0.029, 0.850), (0.030, 0.860), (0.030, 0.884), (0.029, 0.894), (0.0245, 0.898), (0.0245, 0.904), (0.020, 0.908), (0.0195, 0.916), (0.0255, 0.922), (0.034, 0.934), (0.0385, 0.950), (0.0385, 0.962), (0.034, 0.979), (0.0245, 0.991), (0.012, 0.9985), (0.0001, 1.0)], brass, "Rope post", 48)
    ps = [o]
    foot = lathe([(0.150, 0.0), (0.1585, -0.001), (0.1615, 0.0025), (0.1605, 0.0075), (0.158, 0.008)], rubber, "Rubber foot", 48)
    ps.append(foot)
    for k in range(4):                                     # four eyes round the collar, for ropes to hook into
        c = Vector((math.cos(k * math.pi / 2), math.sin(k * math.pi / 2), 0)); t = Vector((-c.y, c.x, 0))
        ps.append(limb([c * (0.0385 - 0.0115 * math.cos(q)) + Z * 0.872 + (t * 0.0105 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 17)], 0.0026, brass, 8, "Eye"))
    ps.append(turned((0.0302, 0.0, 0.856), (1, 0, 0), [(0.0045, -0.002), (0.0045, 0.0012), (0.003, 0.0022), (0.0001, 0.0024)], brass, 12, "Set screw"))
    for q in ps:
        q.parent = e
    if down is not None:                                   # it lies on the rim of its foot and on its knob
        lean = math.asin((0.161 - 0.0387) / 0.956)
        e.rotation_euler, e.location = (0, math.pi / 2 + lean, down), (x, y, F + 0.161 * math.cos(lean) + 0.001)
    else:
        e.rotation_euler = (0, 0, spin)
    return e
rp = [(-1.35, 4.75), (0.0, 4.55), (1.35, 4.75)]
for p, q in zip(rp, (-0.147, 0.0, 0.147)):
    post(*p, spin=q)
post(2.35, 4.15, 0.6)
for i, (a, b) in enumerate(zip(rp, rp[1:])):                # hooked into the eyes that face each other, not run through the posts
    t = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized() * 0.050
    rope((a[0] + t.x, a[1] + t.y, F + 0.866), (b[0] - t.x, b[1] - t.y, F + 0.866), 0.335 + 0.02 * i, 0.0185, ropecloth, brass, seed=4 + i)
# closing-night board on an easel
ez = put(None, "Easel", (-3.35, 2.35, F), (0, 0, 0.75))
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
    side_ = 1 if k % 2 else -1; fwd = [(0.0, 0.128), (0.022, 0.121), (0.036, 0.100), (0.043, 0.066), (0.041, 0.036), (0.033, 0.006), (0.028, -0.022), (-0.020, -0.022), (-0.024, 0.006), (-0.032, 0.036), (-0.036, 0.066), (-0.033, 0.098), (-0.020, 0.120)]
    heel_ = [(0.029, -0.052), (0.032, -0.080), (0.030, -0.108), (0.018, -0.126), (0.0, -0.131), (-0.018, -0.126), (-0.030, -0.108), (-0.032, -0.080), (-0.029, -0.052)]
    def span(poly, v_):                                     # how wide the sole is at this height
        us = [a_[0] + (b_[0] - a_[0]) * (v_ - a_[1]) / (b_[1] - a_[1]) for a_, b_ in zip(poly, poly[1:] + poly[:1]) if (a_[1] - v_) * (b_[1] - v_) <= 0 and a_[1] != b_[1]]
        return min(us), max(us)
    for poly, lo_, hi_, count_ in ((fwd, -0.0215, 0.1265, 13), (heel_, -0.1295, -0.0525, 6)):
        for j in range(count_):                              # the tread leaves bars of water
            v0_, v1_ = lo_ + (hi_ - lo_) * (j + 0.10) / count_, lo_ + (hi_ - lo_) * (j + 0.86) / count_; (a0_, b0_), (a1_, b1_) = span(poly, v0_), span(poly, v1_); m0 = (v0_ + v1_) / 2
            pts = [(side_ * u_ * fade, v_ * fade) for u_, v_ in ((a0_, v0_), ((a0_ + b0_) / 2, v0_ - 0.003), (b0_, v0_), (b1_, v1_), ((a1_ + b1_) / 2, v1_ - 0.003), (a1_, v1_))]
            pts = pts if side_ > 0 else pts[::-1]
            sole.append(([(cx + u * math.sin(a) + v_ * math.cos(a), cy_ - u * math.cos(a) + v_ * math.sin(a), F + 0.0021) for u, v_ in pts], [tuple(range(6))]))
soup(sole, wetm, "Footprints")
# emergency exit sign over the way out, a fire extinguisher, a smoke head
box(0, SOUTH + 0.10, F + 3.02, 0.36, 0.05, 0.15, plastic, 0.008, "Exit box", 3); box(0, SOUTH + 0.050, F + 3.055, 0.12, 0.070, 0.08, plastic, 0.004, "Exit bracket", 2)
letters("EXIT", 0.095, exit_red, FUT, 0, 0.001, 0, loc=(0, SOUTH + 0.127, F + 3.062), rot=(math.pi / 2, 0, math.pi))
light("area", (0, SOUTH + 0.16, F + 3.09), (1.0, 0.06, 0.03), 5.0, "night", 0.3, aim=(0, 4.5, F), size_y=0.12)
place("korean_fire_extinguisher_01", (5.065, 10.675, F), 1.2, 1.0, wet=0.2)

# ---------------------------------------------------------------- light from outside, for when the power goes
sky((0.10, 0.17, 0.30), 0.16)
light("area", (0, -0.9, F + 2.1), (0.45, 0.62, 1.0), 95, "night", 6.0, aim=(0, 3.5, F), size_y=1.6)
light("spot", (-3.2, -6.5, 3.4), 2300, 900, "night", 0.1, aim=(1.4, 4.4, F), angle=52, blend=0.4)

# ---------------------------------------------------------------- the rooms behind the doors, for the doors' backs
for x in (-2.6, 2.6):
    behind(x, NORTH, F, "+y", 1.84, 2.2, [(2600, 9, "lit"), ((0.48, 0.62, 1.0), 0.5, "night")], 1.55)
behind(-4.47, 4.0, F, "-x", 0.92, 2.1, [(2500, 3.5, "lit"), ((0.48, 0.62, 1.0), 1.6, "night")])
behind(-4.47, 8.2, F, "-x", 0.92, 2.1, [(2600, 8, "lit"), ((0.48, 0.62, 1.0), 0.7, "night")])
behind(6.6, 6.07, F, "+y", 0.92, 2.1, [(2600, 7, "lit"), ((0.48, 0.62, 1.0), 0.4, "night")])

# ---------------------------------------------------------------- where the player can go, and how reflections are taken
walk("lobby", [(WEST, D - 0.4, F), (EAST, D - 0.4, F), (EAST, 6.0, F), (5.4, 6.0, F), (5.4, NORTH + 0.2, F), (WEST, NORTH + 0.2, F)], "terrazzo")
spot("entrance", (0.0, 1.5, F), (0.0, 7.6, 1.6))
spot("photowall", (0.0, 9.9, F), (0.0, NORTH, 1.6))
spot("stairdoor", (6.3, 4.9, F), (6.6, 6.0, 1.4))
spot("booth", (6.13, 2.73, F), (6.53, 1.43, 1.2))
probe((0.0, 3.4, F + 1.5), (WEST, SOUTH, F), (EAST, 5.6, H))
probe((-2.4, 8.4, F + 1.5), (WEST, 5.6, F), (-0.8, NORTH, H))
probe((2.8, 8.2, F + 1.5), (0.8, 5.6, F), (5.4, NORTH, H))
probe((6.3, 4.4, F + 1.4), (5.0, 1.85, F), (EAST, 6.0, H))
mirror_floor(F)

shot("enter", (-0.2, 1.35, F + 1.58), (0.9, 8.0, F + 1.45), 20)
shot("desk", (2.4, 4.3, F + 1.55), (-1.3, 10.2, F + 1.2), 24)
shot("stairs", (2.2, 4.4, F + 1.55), (7.0, 4.6, F + 1.2), 22)
shot("wall", (0.35, 9.35, F + 1.5), (0.05, NORTH, F + 1.4), 24)
shot("counter", (-1.4, 4.4, F + 1.5), (-4.0, 6.8, F + 1.05), 26)
shot("sam", (3.7, 6.1, F + 1.5), (5.0, 7.4, F + 0.8), 28)
shot("photobooth", (4.9, 4.2, F + 1.5), (6.75, 1.5, F + 1.2), 24)
shot("cloth", (6.3, 3.0, F + 1.5), (6.4, 1.8, F + 1.2), 28)
shot("boothend", (4.1, 2.3, F + 1.5), (5.8, 1.25, F + 0.95), 24)
shot("corner", (-0.2, 1.6, F + 1.58), (6.6, 2.2, F + 1.2), 24)
shot("mix", (4.1, 6.9, F + 1.35), (4.9, 7.15, F + 0.75), 30)
shot("posts", (0.9, 3.3, F + 1.35), (0.9, 4.6, F + 0.5), 26)
shot("doors", (-1.6, 8.9, F + 1.5), (-2.7, 11.1, F + 1.3), 24)
shot("doors2", (-3.3, 9.6, F + 1.45), (-2.5, 11.1, F + 1.2), 32)
shot("dark", (-0.2, 1.35, F + 1.58), (0.9, 8.0, F + 1.45), 20, layers={"lit": 0})
for o in C.scene.objects:                                   # cloth needs its folds, not every thread of them; and what is small or turned on a lathe is as round with fewer sides
    k_ = {"Curtain": 0.52, "Booth curtain": 0.45, "Booth backdrop": 0.35, "Popcorn": 0.75, "Cups": 0.7, "Rope post": 0.6, "Mixer knobs": 0.5, "Hoop": 0.6, "Buttons": 0.6, "Padding": 0.8}.get(o.name.split(".")[0])
    if k_ and o.type == "MESH":
        o.modifiers.new("Lighter", "DECIMATE").ratio = k_
finish()
