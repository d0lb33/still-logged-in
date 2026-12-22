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

deco.dress(globals())
# ---------------------------------------------------------------- surfaces
enamel = mat("Booth enamel", None, 1, (0.30, 0.018, 0.013), 0.28, coat=0.7, dirt=0.45, wear=0.5, low=0.45, stain=0.22, stain_scale=2.5)
cream = mat("Booth cream", None, 1, (0.62, 0.48, 0.28), 0.32, coat=0.5, dirt=0.45, wear=0.2, low=0.4, stain=0.18, stain_scale=2.5)
teal = mat("Booth curtain", "own_velvet", 0.4, (0.010, 0.060, 0.055), 0.92, normal=0.6, sheen=0.3, dirt=0.7)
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
wall(WEST, SOUTH, -3.42, SOUTH)
wall(3.42, SOUTH, EAST, SOUTH)
wall(WEST, NORTH, WEST, SOUTH, [(2.8 - 0.52, 2.8 + 0.52, 2.2), (7.0 - 0.52, 7.0 + 0.52, 2.2)])
wall(EAST, NORTH, WEST, NORTH, [(EAST - 2.6 - 0.98, EAST - 2.6 + 0.98, 2.45), (EAST + 2.6 - 0.98, EAST + 2.6 + 0.98, 2.45)])
wall(5.4, 6.0, 5.4, NORTH)                       # side of the stairwell
wall(EAST, 6.0, 5.4, 6.0, [(1.2 - 0.52, 1.2 + 0.52, 2.2)])
wall(EAST, SOUTH, EAST, 6.0)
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
    door_pair(cx, 11.1, F, 0.92, 2.36, porthole_leaf, "stalls_" + tag, -88, "door.stalls." + tag, "Auditorium doors", "door.swing")
    for q in (-1, 1):
        box(cx + q * 0.98, 11.08, F, 0.12, 0.26, 2.52, ebony, 0.012, "Jamb")
        box(cx + q * 0.98, 10.945, F, 0.05, 0.02, 2.52, brass, 0.006, "Jamb strip")
    box(cx, 11.08, F + 2.38, 2.08, 0.26, 0.14, ebony, 0.012, "Head")
    panel(cx, 10.945, F + 2.90, 0.86, 0.186, pic("sign_stalls", "Auditorium sign", rough=0.35), name="Auditorium sign")
    box(cx, 10.955, F + 2.885, 0.90, 0.016, 0.216, brass, 0.004, "Sign frame")
    tube([(cx - 1.38, 10.78, F + 2.82), (cx + 1.38, 10.78, F + 2.82)], 0.021, brass, "Curtain pole", res=6)
    for q in (-1, 1):
        lathe([(0.0001, 0), (0.022, 0.006), (0.034, 0.03), (0.022, 0.055), (0.0001, 0.06)], brass, "Pole end", 24, loc=(cx + q * 1.38, 10.78, F + 2.82), rot=(0, q * math.pi / 2, 0))
        gx = cx + q * 1.22
        drape(cx + q * 0.36, cx + q * 1.34, 10.78, F + 0.02, F + 2.80, 0.042, 9, velvet, "Curtain", (F + 1.12, gx, 0.86), seed=3 + q + sx)
        tieback(gx, 10.72, F + 1.13, -q)
        for k in range(10):
            lathe([(0.026, -0.004), (0.031, 0), (0.026, 0.004)], brass, "Ring", 16, loc=(cx + q * (0.38 + k * 0.104), 10.78, F + 2.82), rot=(0, math.pi / 2, 0))

# ---------------------------------------------------------------- offices and stair door
for name, y, label, art in (("manager", 4.0, "House manager", "sign_manager"), ("cash", 8.2, "Cash office", "sign_cash")):
    frame(-4.44, y, 0.94, 2.1, "y")
    door("office_" + name, flush_leaf(-4.47, y + 0.46, F, 0.92, 2.09, (0, -1), 1), (-4.47, y + 0.46, F), -92, (0, -0.92), "door." + name, label, None, "door.office")
    panel(WEST + 0.034, y - 0.78, F + 1.62, 0.36, 0.12, pic(art, label + " sign", rough=0.35), "+x", label + " sign")
    box(WEST + 0.03, y - 0.78, F + 1.61, 0.008, 0.38, 0.14, brass, 0.002, "Sign plate")
frame(6.6, 6.04, 0.94, 2.1, "x")
fire_door = mat("Stair door", None, 1, (0.10, 0.012, 0.010), 0.38, coat=0.3, dirt=0.45, wear=0.8, low=0.5, stain=0.25, stain_scale=2)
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
shade = glow("Green shade", (0.22, 1.0, 0.10), 0.13, "lit")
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
scan_ply = mat("Birch ply", "kitchen_wood", 1.2, (0.42, 0.27, 0.13), (0.45, 0.8), normal=0.4, dirt=0.4, wear=0.3, low=0.2)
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
head_art = mat("Booth header", image=ART / "sign_booth.png", rough=0.4, dirt=0, stain=0, emit=(1.0, "booth"))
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
light("point", (BX, y1 + 0.35, F + T_ + 0.25), 2500, 6, "booth", 0.12)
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
shot("photobooth", (4.9, 5.4, F + 1.5), (6.7, 2.7, F + 1.2), 24)
shot("dark", (-0.2, 1.35, F + 1.58), (0.9, 8.0, F + 1.45), 20, layers={"lit": 0})
finish()
