"""Ocean Park, shut until Easter: a big wheel, gallopers under canvas, a helter-skelter and a ghost train behind an arch of dead bulbs; on the corner
the one part that never closes, an amusement hall with its front open to the rain. Behind it the Tide Motel with a court to park in, and flats.
  tools/block.sh -m seaview"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _coast_fair import *  # noqa

b = begin("seaview")
yard(mat("Yard concrete", "concrete_floor_worn_001", 2.6, (0.07, 0.066, 0.06), (0.15, 0.7), coat=0.3, stain=0.5, stain_scale=0.3))
sea = Line(fronts("harbour"))
park, exc, lan = fronts("park")[0], fronts("exchange")[0], fronts("lantern")[0]
rng = random.Random("seaview")
high = lambda n: 4 + 3.3 * (n - 1)
Lx = lambda x: x - 149.2                                        # metres along Lantern Street from its corner


def wall_to(a, b_, h=2.1, m="Brick common", gaps=(), seed=0, **kw):
    d = Vector(b_) - Vector(a)
    with at(a[0], a[1], G, math.degrees(math.atan2(d.y, d.x))):
        F.wall_strip(d.length, h, m=m, gaps=gaps, seed=seed, **kw)


# ================================================================ the flats
with exc.at(exc.length - 12.0):
    sw = F.corner_building(12.0, 14.0, 90, 4, "tenement", 41, cut=2.4, ground="doors", side_ground="shops", wall="Brick red", side="Brick common", lit=0.35, fire=0, dish=0, ends=(True, True))
corner(exc, exc.length - 12.0, sw, [("corner grocery", dict(state="open", seed=411, sign="painted", awning="green", depth=0)), ("tailor", dict(state="shuttered", seed=412)), ("empty shop", dict(state="empty", seed=413))])
with lan.at(14.2):
    l1 = F.building(13.6, 10.0, 3, "office60", 42, ground="shops", spandrel="Stucco blue", side="Brick common", left=False, right=False, lit=0.35, room="home", roofs=("aerial", "vents"))
for i, (x0, x1) in enumerate(l1["bays"]):
    with lan.at(14.2 + (x0 + x1) / 2):
        shops.shopfront(x1 - x0, ("empty shop", "cafe", "laundrette")[i % 3], state=("shuttered", "closed", "shuttered")[i % 3], seed=420 + i, sign=("painted", "letters", "box")[i % 3])
with lan.at(27.8):
    l2 = F.building(13.2, 10.0, 4, "mill", 43, ground="doors", wall="Brick red", side="Brick common", left=high(3), right=True, lit=0.35, room="home", fire=0, hoist=False)
with park.at(park.length - 13.0):
    nw = F.corner_building(13.0, 12.0, 90, 4, "stucco", 44, cut=2.6, ground="doors", side_ground="doors", wall="Stucco red", side="Brick common", lit=0.35, dish=0, balcony=0, shutters=0, ends=(True, True), porch=1)
with park.at(park.length - 13.0 - 14.0):
    p1 = F.building(14.0, 10.0, 3, "deco", 45, ground="doors", wall="Stucco cream", side="Brick common", left=True, right=False, lit=0.35, roofs=("aerial", "vents"))
with park.at(park.length - 27.0 - 13.6):
    p2 = F.building(13.6, 10.0, 4, "loft", 46, ground="doors", wall="Brick red", side="Brick common", left=True, right=high(3), lit=0.3, room="home", fire=0)


# ================================================================ the Tide Motel
def motel(n, lit=(), seed=0, w=4.1, d=6.2, stair=None, gap=None):
    """n rooms side by side and n over them: a door, a wide window, a cooler under it. The upper ones open on a gallery with a thin steel rail."""
    s = F.Soup(f"motel{seed}")
    r, W, H, T = s.rng, n * w, 2.85, 1.45
    wall, trim = "Stucco cream", "Verdigris"
    for k in range(2):
        z = 0.12 + k * H
        holes = []
        for i in range(n):
            holes += [(i * w + 0.45, i * w + 1.37, z, z + 2.08, 0), (i * w + 1.75, i * w + 3.72, z + 0.82, z + 2.08, 0)]
        s.wall(wall, 0, W, z - (0.12 if not k else 0), z + H, holes)
        for i in range(n):
            q0, q1 = holes[2 * i], holes[2 * i + 1]
            for q in (q0, q1):
                s.reveal(wall, F._outline(*q[:4]), 0, 0.14)
            F.door(s, i * w + 0.91, 0.92, 2.08, z, kind="panel", color="Paint colour", frame="Paint cream", depth=0.09, step=0, lit=False)
            on = (i + k * n) in lit
            F.window(s, i * w + 2.735, z + 0.82, 1.97, 1.26, kind="fixed", frame="Paint cream", lit=on, depth=0.10, plain=True)
            s.box("Zinc", i * w + 2.35, i * w + 3.10, -0.16, 0.02, z + 0.30, z + 0.68, "k")
            s.box("Dressed stone", i * w + 1.68, i * w + 3.79, -0.05, 0.05, z + 0.76, z + 0.82, "k")
            with s.near(40):
                for j in range(5):
                    s.box("Paint dark", i * w + 2.38, i * w + 3.07, -0.168, -0.16, z + 0.34 + j * 0.06, z + 0.365 + j * 0.06, "ktb")
                s.lathe("Shop brass" if "Shop brass" in MATS else "Zinc", i * w + 1.26, 0.02, [(0.0, z + 0.98), (0.03, z + 0.99), (0.03, z + 1.03), (0.0, z + 1.04)], 6)
                s.box("Paint cream", i * w + 0.80, i * w + 1.02, 0.055, 0.08, z + 1.52, z + 1.68, "k")
    for q in range(n + 1):                                       # posts, slab, roof
        x = min(max(q * w, 0.06), W - 0.06)
        if q % 2 == 0 or q == n:
            s.box("Ironwork", x - 0.045, x + 0.045, -T + 0.02, -T + 0.11, 0, 2 * H + 0.1, "tb")
    s.box("Dressed stone", -0.05, W + 0.05, -T, 0.02, H - 0.06, H + 0.12, "k")
    s.box(trim, -0.06, W + 0.06, -T - 0.03, -T, H - 0.08, H + 0.14, "k")
    s.box("Dressed stone", 0, W, -T, 0.0, 0.0, 0.12, "kb")
    s.box(trim, -0.35, W + 0.35, -T - 0.35, -T - 0.31, 2 * H + 0.10, 2 * H + 0.42, "")
    s.box("Tar roof", -0.35, W + 0.35, -T - 0.31, d + 0.25, 2 * H + 0.12, 2 * H + 0.34, "")
    s.box("Paint cream", -0.3, W + 0.3, -T - 0.3, 0.0, 2 * H + 0.09, 2 * H + 0.12, "tk")
    gaps = [gap] if gap else []
    x = 0.05
    runs = []
    for g in gaps:
        runs.append((x, g[0])); x = g[1]
    runs.append((x, W - 0.05))
    for a, c in runs:
        if c - a < 0.2:
            continue
        for z in (0.22, 1.05):
            s.box("Ironwork", a, c, -T + 0.03, -T + 0.07, H + 0.12 + z - 0.02, H + 0.12 + z + 0.02, "lr")
        m = int((c - a) / 0.14)
        with s.near(50):
            for i in range(m + 1):
                xx = a + (c - a) * i / m
                s.box("Ironwork", xx - 0.007, xx + 0.007, -T + 0.043, -T + 0.057, H + 0.34, H + 1.17, "tb")
    for x, sg in ((0.0, "l"), (W, "r")):                          # ends, back
        s.add(wall, [(x, 0, 0), (x, d, 0), (x, d, 2 * H + 0.12), (x, 0, 2 * H + 0.12)], [(0, 3, 2, 1) if sg == "l" else (0, 1, 2, 3)])
    hb = [(i * w + 2.6, i * w + 3.2, z + 1.5, z + 1.95, 0) for i in range(n) for z in (0.12, 0.12 + H)]
    with s.turn(W, d, 0, 180):
        s.wall("Brick common", 0, W, 0, 2 * H + 0.12, [(W - q[1], W - q[0], q[2], q[3], 0) for q in hb])
        for q in hb:
            x0, x1 = W - q[1], W - q[0]
            s.reveal("Brick common", F._outline(x0, x1, q[2], q[3]), 0, 0.12)
            s.flat("Curtain lit" if r.random() < 0.2 else "Paint dark", F._outline(x0, x1, q[2], q[3]), 0.12)
        with s.near(60):
            for i in range(n):
                s.tube("Zinc", [(i * w + 2.0, -0.07, 0.0), (i * w + 2.0, -0.07, 2 * H)], 0.045, 5)
    s.flush("Motel")
    for i in range(n):                                           # a lamp by every other door
        for k in range(2):
            x, z = i * w + 1.56, 0.12 + k * H + 1.86
            box(x, -0.06, z, 0.12, 0.10, 0.17, glow("Shop art warm bulb", (1.0, 0.62, 0.30), 14, "night"), 0, "Door lamp")
            if (i + k) % 2 == 0:
                light("point", (x, -0.45, z + 0.05), (1.0, 0.60, 0.30), 95, "night", 0.1, name="Door light")
    bag = BAG(r)
    for i in range(n):
        for k in range(2):
            shops.type_(bag, str((k + 1) * 100 + seed * 10 + i + 1), "black", i * w + 0.91, 0.05, 0.12 + k * H + 1.555, 0.10)
    with near(35):
        bag.done("Room numbers")
    return W


def steps_up(H=2.97, w=1.15, run=0.29):
    """An outside stair, along +x from the ground to H, its near string at y 0."""
    s = F.Soup("motel stair")
    n = round(H / 0.175); rise = H / n
    for y in (0.0, w):
        s.prism("Ironwork", [(0, 0), (0.25, 0), (n * run, H - 0.22), (n * run, H), (n * run - 0.1, H), (0, 0.12)], y - 0.02, y + 0.02, ends=2)
        s.tube("Ironwork", [(0.1, y, 0.0), (0.1, y, 1.0), (n * run, y, H + 0.95), (n * run, y, H)], 0.022, 5)
        with s.near(50):
            for i in range(1, n):
                s.tube("Ironwork", [(i * run, y, i * rise), (i * run, y, i * rise + 0.92)], 0.008, 3)
    for i in range(n):
        s.box("Concrete", i * run, i * run + run + 0.02, 0.02, w - 0.02, (i + 1) * rise - 0.05, (i + 1) * rise, "")
    s.flush("Stair")
    return n * run


NX, NY = 153.0, 114.6                                           # the north wing looks south, the east wing looks west
with at(NX, NY, G):
    motel(8, lit=(1, 4, 10, 13, 14), seed=0, gap=(0.0, 1.25))
with at(191.4, 113.0, G, -90):
    motel(6, lit=(0, 3, 8), seed=1)
with at(NX + 32.85, NY, G):                               # the corner between the wings: ice, a passage, a slab over it
    s = F.Soup("motel corner")
    s.wall("Stucco cream", 0, 5.45, 0, 5.82, [(2.2, 3.4, 0, 2.3, 0)]); s.reveal("Stucco cream", F._outline(2.2, 3.4, 0, 2.3), 0, 0.3)
    s.flat("Paint dark", F._outline(2.2, 3.4, 0, 2.3), 0.3)
    s.box("Tar roof", -0.05, 5.45, -1.45, 6.45, 5.82, 6.04, ""); s.box("Dressed stone", 0.0, 5.45, -1.45, 0.0, 2.79, 2.97, "k")
    s.add("Brick common", [(5.45, 0, 0), (5.45, 6.2, 0), (5.45, 6.2, 5.9), (5.45, 0, 5.9)], [(0, 1, 2, 3)]); s.add("Brick common", [(5.45, 6.2, 0), (0, 6.2, 0), (0, 6.2, 5.9), (5.45, 6.2, 5.9)], [(0, 1, 2, 3)])
    s.flush("Motel")
    bg = BAG(random.Random(9))                                  # the ice machine
    bg.box(1.1, -0.42, 0.12, 1.25, 0.72, 1.85, "chip:silver", 0.03); bg.box(1.1, -0.79, 1.45, 1.1, 0.03, 0.42, "glow:cold"); shops.type_(bg, "ICE", "red", 1.1, -0.81, 1.53, 0.26); bg.box(1.1, -0.80, 0.75, 0.9, 0.04, 0.5, "chip:charcoal", 0.01)
    bg.done("Ice machine")
    light("area", (1.1, -0.95, 1.65), (0.72, 0.90, 1.0), 120, "night", 1.0, (1.1, -3, 0.2), size_y=0.4, name="Ice light")
    sound("ice", (1.1, -0.6, 1.2), "loop_fridge", 0.5)
with at(NX + 6.2, NY - 1.55, G, 180):                          # the stair, against the gallery at the street end
    steps_up()
with at(149.35, 113.9, G):                                      # the office: glass on two sides, the light always on
    s = F.Soup("office")
    s.wall("Stucco cream", 0, 3.5, 0, 3.3, [(0.35, 2.05, 0.75, 2.45, 0), (2.3, 3.2, 0, 2.45, 0)])
    F.window(s, 1.2, 0.75, 1.7, 1.7, kind="fixed", lit=True, room="office", depth=0.08, plain=True); F.door(s, 2.75, 0.9, 2.45, 0, kind="glazed", color="Verdigris", depth=0.08, lit=True, step=0)
    with s.turn(0, 6.9, 0, -90):
        s.wall("Stucco cream", 0, 6.9, 0, 3.3, [(4.4, 6.5, 0.75, 2.45, 0)]); F.window(s, 5.45, 0.75, 2.1, 1.7, kind="fixed", lit=True, room="office", depth=0.08, plain=True)
    s.add("Stucco cream", [(3.5, 6.9, 0), (0, 6.9, 0), (0, 6.9, 3.3), (3.5, 6.9, 3.3)], [(0, 1, 2, 3)])
    s.box("Stucco cream", 3.42, 3.66, 0.01, 0.72, 0, 3.3, "")      # the return between the office and the first room
    s.box("Tar roof", -0.1, 3.6, -1.3, 6.95, 3.3, 3.5, ""); s.box("Verdigris", -0.13, 3.63, -1.35, -1.3, 3.24, 3.56, "")
    s.flush("Office")
    shops.neon_sign("OFFICE", 0.24, 2.68, "teal", y=-0.03)
    light("area", (1.8, -0.6, 3.2), (1.0, 0.78, 0.52), 260, "night", 2.4, (1.8, -1.2, 0), size_y=0.8, name="Office light")
with at(194.6, 88.4, G):                                        # the blind end of the east wing, over the way through to the rides
    wall_lamp(0, 3.0, cold=False, watts=220)
# the court
floor([(149.2, 84.6), (189.8, 84.6), (189.8, 113.0), (149.2, 113.0)], "Wet tar", 0.02)
ramp(146.0, 103.4, -90, 6.4)
s = F.Soup("bays")                                              # parking bays, their lines half gone
for i in range(9):
    x = 158.0 + i * 3.0
    s.box("Road paint", x - 0.05, x + 0.05, 107.9, 112.6, 0.021 + G, 0.027 + G, "b")
for i in range(8):
    y = 87.0 + i * 3.0
    s.box("Road paint", 184.4, 189.2, y - 0.05, y + 0.05, 0.021 + G, 0.027 + G, "b")
s.flush("Bays")
wall_to((149.45, 98.6), (149.45, 84.6), 0.8, "Dressed stone", seed=3)
wall_to((149.3, 84.45), (191.2, 84.45), 2.0, "Brick common", seed=4)
wall_to((149.45, 110.4), (149.45, 108.2), 0.8, "Dressed stone", seed=5)
with at(151.0, 95.0, G, 0):                                     # the sign on its two posts, read from up and down Exchange
    for x in (-1.1, 1.1):
        box(x, 0, 0, 0.16, 0.16, 7.6, F.M("Ironwork"), 0, "Motel sign post")
    for yaw in (0, 180):
        with at(0, 0, 0, yaw):
            with at(0, -0.12, 0):
                shops.neon_sign("TIDE", 0.95, 6.05, "teal", dead=()); shops.neon_sign("MOTEL", 0.52, 5.0, "pink", dead=(3,) if yaw else ())
                shops.neon_sign("VACANCY", 0.26, 4.15, "red")
sound("motel_sign", (151, 95, 5.5), "loop_neon", 0.6)
S.hedge([(150.2, 97.6), (150.2, 86.0)], 0.9, 0.7)
for i, (x, y, yaw, n, c) in enumerate(((162.6, 110.4, 1.5, "pickup", CREAM), (186.7, 91.5, 90.7, "estate", RED))):
    car(n, x, y, yaw, c, G)
with at(188.0, 106.0, G, 90):
    S.dumpster("green", 0.5)
with at(170.0, 85.2, G, 180):
    wall_lamp(0, 1.7)
with at(178.0, 95.0, G, 0):
    S.lamp("tall", 1)
light("spot", (178.0, 93.3, G + 7.3), (1.0, 0.62, 0.30), 11000, "night", 0.14, aim=(177.5, 92.4, 0), angle=150, blend=0.7, name="Court lamp")


# ================================================================ the hall on the corner, open all night
def hall():
    A, B = Vector((224.0, 70.7)), Vector((246.19, 70.7))
    Q = sea.point(16.2, 0.05)
    d = (Q - B).normalized(); back = 84.2
    P = [A, B, B + d * ((back - B.y) / d.y), Vector((224.0, back))]
    bag, fine = BAG(random.Random(7)), BAG(random.Random(8))
    s = F.Soup("hall")
    top, head = 5.7, 3.25
    fronts_ = [(A, 0.0, (B - A).length, 5), (B, math.degrees(math.atan2(d.y, d.x)), (P[2] - B).length, 3)]
    shut = {(0, 0), (0, 1), (1, 2)}
    for k, (o, yaw, L, n) in enumerate(fronts_):
        with s.turn(o.x, o.y, G, yaw):
            a = 0.0 if k == 0 else 1.6
            e = L - 1.6 if k == 0 else L
            w = (e - a) / n
            s.box("Stucco cream", a, e, 0.0, 0.42, head, top, "b"); s.box("Paint cream", a, e, 0.02, 0.42, head - 0.02, head, "tk")
            for zz, hh, oo in ((top - 0.02, 0.16, 0.16), (top - 0.30, 0.10, 0.08), (head + 0.05, 0.12, 0.07)):
                s.box("Verdigris", a, e, -oo, 0.44, zz, zz + hh, "k")
            for i in range(n + 1):                               # tiled piers, fluted above
                x = a + i * w; q0, q1 = max(a, x - 0.26), min(e, x + 0.26)
                s.box("Verdigris", q0, q1, -0.05, 0.42, 0, 0.5, "b"); s.box("Paint cream", q0, q1, -0.03, 0.42, 0.5, head, "tb")
                s.box("Verdigris", q0 + 0.08, q1 - 0.08, -0.10, 0.0, head + 0.2, top + 0.75, "k")
            for i in range(n):
                x0, x1 = a + i * w + 0.26, a + (i + 1) * w - 0.26
                if (k, i) in shut:
                    with at(o.x, o.y, G, yaw):
                        t1, t2 = BAG(random.Random(k * 9 + i)), BAG(random.Random(k * 9 + i + 1))
                        shops.shutter(t1, t2, x0, x1, 0.0, head - 0.35, 0.16, ("chip:teal", "chip:grey")[i % 2], random.Random(i), True)
                        t1.done("Hall shutter")
                        with near(45):
                            t2.done("Hall shutter fine")
                    s.box("Paint dark", x0, x1, 0.12, 0.42, head - 0.36, head, "k")
                    s.box("Paint dark", x0, x1, 0.30, 0.34, 0, head, "f")
        # the canopy over the pavement, bulbs in rows under it, nearly all of them working: this is what the bulbs next door were like once
        with at(o.x, o.y, G, yaw):
            z0 = head + 0.02
            with s.turn(o.x, o.y, G, yaw):
                s.box("Paint dark", a, e, -1.35, 0.0, z0 + 0.0, z0 + 0.06, "k"); s.box("Paint colour", a - 0.02, e + 0.02, -1.42, -1.35, z0 - 0.06, z0 + 0.34, "")
                s.box("Zinc", a, e, -1.36, 0.0, z0 + 0.22, z0 + 0.25, "k")
            m = int((e - a) / 0.62)
            pts = [(a + 0.3 + (e - a - 0.6) * i / (m - 1), y, z0 - 0.05) for y in (-1.1, -0.4) for i in range(m)]
            r_ = random.Random(k)
            bulbs(pts, lit=[i for i in range(len(pts)) if r_.random() < 0.62], r=0.055)
            pts = [(a + 0.1 + (e - a - 0.2) * i / (m * 2 - 1), -1.46, z0 + 0.14) for i in range(m * 2)]
            bulbs(pts, lit=[i for i in range(len(pts)) if r_.random() < 0.55], r=0.045)
            for i in range(n):
                light("area", (a + (i + 0.5) * w, -0.75, z0 - 0.12), (1.0, 0.62, 0.30), 170, "night", w * 0.8, (a + (i + 0.5) * w, -0.9, 0), size_y=0.9, name="Canopy light")
            with at((a + e) / 2, -0.12, 0):
                shops.neon_sign("AMUSEMENTS", 0.82 if k == 0 else 0.62, 4.02 if k == 0 else 4.15, "pink", dead=(4,) if k else ())
    # the corner: a drum with fins, a star on top
    cx, cy = B.x - 1.35, B.y + 1.55
    with s.turn(cx, cy, G):
        s.lathe("Stucco cream", 0, 0, [(1.75, head + 0.0), (1.75, 6.6), (1.55, 6.65), (1.55, 7.6), (1.30, 7.65), (1.30, 8.6), (0.0, 8.62)], 24)
        for z, q in ((head - 0.02, 1.82), (6.55, 1.86), (7.55, 1.66), (8.5, 1.42)):
            s.lathe("Verdigris", 0, 0, [(q - 0.12, z), (q, z), (q, z + 0.14), (q - 0.3, z + 0.15)], 24)
        s.lathe("Paint cream", 0, 0, [(0.30, 0), (0.30, head)], 12); s.lathe("Verdigris", 0, 0, [(0.36, 0), (0.36, 0.5), (0.30, 0.55)], 12)
        s.lathe("Paint dark", 0, 0, [(0, head), (1.75, head + 0.01)], 24)
    with at(cx, cy, G, 38):
        bag, inner = BAG(random.Random(7)), bag
        for z, q in ((6.85, 1.60), (7.1, 1.60), (7.85, 1.35), (8.1, 1.35)):
            bag.tube([(q * C_(t), q * S_(t), z) for t in np.linspace(math.radians(180), math.radians(360), 15)], 0.028, "neon.pink" if z in (6.85, 7.85) else "neon.teal", 5)
        # a flat star on a pole: ten points, outline of tube
        st = [((1.35 if k % 2 == 0 else 0.56) * C_(math.pi / 2 + math.pi * k / 5), 10.35 + (1.35 if k % 2 == 0 else 0.56) * S_(math.pi / 2 + math.pi * k / 5)) for k in range(10)]
        bag.plate(st, -0.09, 0.09, "chip:oxblood", back=True); bag.rod((0, 0, 8.6), (0, 0, 9.7), 0.09, "chip:charcoal", 6)
        for y in (-0.15, 0.15):
            bag.tube([(x * 0.86, y, 10.35 + (z - 10.35) * 0.86) for x, z in st], 0.03, "neon.amber", 5, closed=True)
        bulbs([(x * 0.55, -0.13, 10.35 + (z - 10.35) * 0.55) for x, z in st], lit=(0, 1, 3, 4, 6, 7, 8), r=0.06)
        bag.done("Hall tower"); bag = inner
        shops.throw(0, -1.2, 10.2, "amber", 120, 1.2)
        shops.ball(0, -2.4, 7.4, "pink", 160)
    light("area", (cx, cy, G + head - 0.05), (1.0, 0.45, 0.62), 260, "night", 1.6, (cx + 0.4, cy - 0.6, 0), size_y=1.6, name="Corner light")
    # inside
    with s.turn(0, 0, 0):
        poly = [(p.x, p.y) for p in P]
    floor(poly, "Paint colour", 0.035, "Hall floor")
    e0, e1 = Vector((B.x - 1.7, B.y)), B + d * 1.7                 # ceiling and roof stop inside the drum, not at the corner it hides
    for m_, z_, y_, up in (("Paint dark", 3.62, back, False), ("Tar roof", 5.45, 86.4, True)):
        far_ = P[2].x + d.x * (y_ - back) / d.y
        v = [(224.0, 70.72, G + z_), (e0.x, e0.y + 0.02, G + z_), (e1.x - 0.02, e1.y, G + z_), (far_ - 0.03, y_, G + z_), (224.0, y_, G + z_)]
        s.add(m_, v, [(0, 1, 2, -1), (0, 2, 3, 4)] if up else [(2, 1, 0, -1), (4, 3, 2, 0)])
    s.add("Verdigris", [(224.02, 70.9, G), (224.02, back, G), (224.02, back, G + 3.62), (224.02, 70.9, G + 3.62)], [(0, 3, 2, 1)][::1])
    s.add("Verdigris", [(224.0, back, G), (P[2].x, back, G), (P[2].x, back, G + 3.62), (224.0, back, G + 3.62)], [(0, 1, 2, 3)])
    with s.turn(P[2].x + 0.02, 86.45, G, 180):                    # the back, as the fair sees it
        W = P[2].x - 224.0
        s.wall("Stucco cream", 0, W, 0, 5.7, [(3.0, 4.1, 0, 2.2, 0)]); F.door(s, 3.55, 1.1, 2.2, 0, kind="steel", color="Paint dark", step=0)
    x2 = P[2].x + d.x * (86.4 - back) / d.y
    s.add("Stucco cream", [(P[2].x, back, G), (x2, 86.45, G), (x2, 86.45, G + 5.7), (P[2].x, back, G + 5.7)], [(0, 1, 2, 3)])
    s.add("Brick common", [(223.98, 86.45, G), (223.98, 70.7, G), (223.98, 70.7, G + 5.7), (223.98, 86.45, G + 5.7)], [(0, 1, 2, 3)])
    for x, y in ((229.5, 77.6), (235.0, 77.6), (240.5, 77.6)):
        s.lathe("Paint cream", x, y, [(0.20, G), (0.20, G + 3.62)], 10); s.lathe("Verdigris", x, y, [(0.24, G), (0.24, G + 0.4), (0.20, G + 0.42)], 10)
    s.flush("Hall")
    # tubes along the ceiling, and the light they make
    for y, c, col in ((73.2, "pink", (1.0, 0.25, 0.55)), (76.4, "teal", (0.2, 0.9, 0.85)), (80.6, "pink", (1.0, 0.25, 0.55))):
        bag.rod((225.0, y, G + 3.52), (244.6, y, G + 3.52), 0.03, "neon." + c, 5)
        for x in (229.0, 235.0, 241.0):
            light("area", (x, y, G + 3.42), col, 260, "night", 4.6, (x, y - 0.6, 0), size_y=0.3, name="Hall tube")
    for x in (227, 232.3, 237.8, 243):
        light("point", (x, 78.6, G + 3.0), (1.0, 0.72, 0.42), 230, "night", 0.3, name="Hall lamp")
    r = random.Random(12)
    row = lambda x, y, yaw, kind: put.append((x, y, yaw, kind))
    put = []
    for i in range(18):
        row(225.0 + i * 1.08, back - 0.80, 0, ("video", "video", "bandit", "video", "falls", "video")[i % 6])
    for i in range(12):
        row(224.9, 74.2 + i * 0.78, -270, "video" if i % 3 else "bandit")
    for i in range(11):
        if i in (3, 4, 8):
            continue
        row(230.6 + i * 0.95, 76.95, 0, ("bandit", "video")[i % 2]); row(230.6 + i * 0.95, 78.25, 180, ("video", "bandit")[i % 2])
    for x, y, yaw in ((236.2, 72.6, 12), (243.4, 74.6, -60), (244.6, 79.6, 70)):
        row(x, y, yaw, "claw")
    m = BAG(r)
    for x, y, yaw, kind in put:
        with m.at(x, y, G + 0.035, yaw + r.uniform(-1.5, 1.5)):
            machine(m, kind, r)
    with m.at(241.5, 82.6, G + 0.035):                            # the change box, nobody in it
        m.box(0, 0.7, 0, 2.6, 1.5, 1.05, "chip:walnut"); m.box(0, 0.7, 2.25, 2.7, 1.6, 0.35, "glow:amber"); shops.type_(m, "CHANGE", "black", 0, -0.115, 2.31, 0.22)
        for x in (-1.27, 1.27):
            m.box(x, -0.02, 1.05, 0.06, 0.06, 1.2, "chip:gold")
    with near(80):
        m.done("Machines")
    bag.done("Hall signs")
    sound("hall", (237, 75, 2), "loop_diner", 0.5); sound("hall_neon", (244.5, 72, 4), "loop_neon", 0.7)


hall()

# ================================================================ the dodgems, boarded up along Lantern Street
def dodgems(W=26.6, D=13.6):
    s = F.Soup("dodgems")
    b_, fine = BAG(random.Random(3)), BAG(random.Random(4))
    n, h = 6, 3.6
    w = W / n
    k = 12
    prof = [(D * i / k, h + 0.35 + 2.3 * math.sin(math.pi * i / k) ** 0.8) for i in range(k + 1)]
    for i in range(k):                                          # a barrel roof of sheet
        (y0, z0), (y1, z1) = prof[i], prof[i + 1]
        s.add("Corrugated", [(0, y0 - (0.25 if i == 0 else 0), z0), (W, y0 - (0.25 if i == 0 else 0), z0), (W, y1, z1), (0, y1, z1)], [(0, 1, 2, 3)])
    for x, f in ((0.0, -1), (W, 1)):
        for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
            s.add("Corrugated", [(x, y0, 0), (x, y1, 0), (x, y1, z1), (x, y0, z0)], [(0, 3, 2, 1) if f < 0 else (0, 1, 2, 3)])
    with s.turn(W, D, 0, 180):
        s.wall("Old timber", 0, W, 0, h + 0.36, [(W / 2 - 1.5, W / 2 + 1.5, 0, 2.6, 0)]); F.door(s, W / 2, 3.0, 2.6, 0, kind="double", color="Paint colour", step=0)
    s.wall("Old timber", 0, W, 0, h + 0.36, [])
    s.box("Dressed stone", 0, W, -0.08, 0.02, 0, 0.35, "k")
    for i in range(n + 1):
        x = min(max(i * w, 0.12), W - 0.12)
        s.box("Paint cream", x - 0.12, x + 0.12, -0.12, 0.02, 0.35, h + 0.3, "kb")
    for i in range(n):                                          # panels between the posts, each a colour that was bright once
        c = ("Paint colour", "Verdigris", "Stucco cream")[i % 3]
        s.box(c, i * w + 0.18, (i + 1) * w - 0.18, -0.05, 0.0, 0.42, 2.7, "k")
        with s.near(45):
            for q in range(1, 9):
                s.box("Paint dark", i * w + 0.18 + (w - 0.36) * q / 9 - 0.006, i * w + 0.18 + (w - 0.36) * q / 9 + 0.006, -0.053, -0.05, 0.42, 2.7, "ktb")
            s.box("Zinc", i * w + 0.18, (i + 1) * w - 0.18, -0.09, -0.05, 1.55, 1.61, "k")
    s.flush("Dodgems")
    b_.plate([(1.6, 3.0), (W - 1.6, 3.0), (W - 1.6, 4.5), (W * 0.68, 4.7), (W * 0.60, 5.5), (W * 0.40, 5.5), (W * 0.32, 4.7), (1.6, 4.5)], -0.30, -0.14, "chip:navy", back=True)
    for i, c in enumerate("DODGEMS"):
        shops.type_(b_, c, "cream", W / 2 + (i - 3) * 1.55, -0.315, 3.42 + 0.5 * math.cos((i - 3) * 0.42), 1.05)
    for q in (0.17, 0.83):
        shops.type_(b_, "ALL NEW CARS", "red", W * q, -0.315, 3.55, 0.36)
    for x in np.linspace(2.4, W - 2.4, 9):
        b_.rod((x, -0.14, 4.0), (x, 1.2, 4.4), 0.03, "chip:charcoal", 4)
    b_.done("Dodgems sign")
    edge = [(x, -0.34, 2.96) for x in np.linspace(1.7, W - 1.7, 34)] + [(x, -0.34, 4.55) for x in np.linspace(1.7, W * 0.31, 9)] + [(x, -0.34, 5.54) for x in np.linspace(W * 0.4, W * 0.6, 9)] + [(x, -0.34, 4.55) for x in np.linspace(W * 0.69, W - 1.7, 9)]
    bulbs(edge, lit=(4, 11, 12, 27, 38, 47, 55), r=0.055)
    for x in (W * 0.34, W * 0.66):
        with at(x, 0, 0):
            light("point", (0, -0.9, 3.0), (1.0, 0.55, 0.25), 60, "night", 0.1, name="Dodgem lamp")
    with at(3.6 * w, -0.06, 0):
        shops.flyposter_patch(3.4, 1.8, 0.6, 4)
    with at(1.5 * w, -0.06, 0):
        shops.poster_board(["poster.pier", "poster.brass", "poster.wrestling"], 2.7, 1.5, 0.85, 3)


with lan.at(Lx(197.2)):
    dodgems()
with lan.at(Lx(190.5)):                                         # the back way in, beside the flats
    F.wall_strip(6.4, 2.4, m="Brick common", gaps=[(1.3, 5.1)], seed=11)
    F.gate(3.7, 2.4, x=3.2, y=0.12, kind="sheet", open_=64, seed=12)

# ================================================================ Ocean Park
floor([(197.0, 88.0), (224.0, 88.0), (224.0, 86.6), tuple(sea.point(16.6, 0.4)), tuple(sea.point(24, 0.4)), tuple(sea.point(34, 0.4)), tuple(sea.point(45, 0.4)), tuple(sea.point(60, 0.4)), (243.6, 139.4), (197.0, 139.4)], "Wet tar", 0.02)
AS = 33.4                                                       # how far round the bend the arch stands
with sea.at(AS, 0.95):
    arch()
sound("arch", tuple(sea.point(AS, 1)) + (5,), "loop_dying_lamp", 0.7)
CX, CY = 233.6, 104.6
with at(CX, CY, G + 0.02, 69):
    carousel()
sound("canvas", (CX, CY, 3), "loop_canvas", 0.8)
with at(212.5, 100.5, G + 0.02, 78):
    wheel(lit=(2, 7, 8, 13, 19, 20, 26, 31, 33, 38))
sound("wheel", (212.5, 100.5, 11), "loop_halyard", 0.6)
with at(238.2, 129.6, G + 0.02, 70):
    helter()
with at(209.0, 133.0, G + 0.02):
    ghost()
for i, (x, y, yaw, c) in enumerate(((227.2, 89.2, 180, "red"), (231.2, 89.1, 181, "teal"), (235.2, 89.3, 179, "mustard"), (239.3, 89.2, 180.5, "oxblood"), (202.6, 122.0, 90, "teal"), (202.5, 117.9, 91, "red"), (202.6, 113.8, 89, "navy"), (225.2, 121.6, -14, "oxblood"))):
    with at(x, y, G + 0.02, yaw):
        booth(GAMES[i], c, 3.4 + 0.2 * (i % 3), 2.3, i)
with at(*sea.point(AS + 7.6, 3.6), G + 0.02, sea.yaw(AS) - 50):
    ticket()
# railings along the front: tall, spiked, painted green under the salt
def fence(a, b_, h=1.95):
    k = max(1, round((b_ - a) / 6))
    pts = [tuple(sea.point(a + (b_ - a) * i / k, 0.18)) for i in range(k + 1)]
    with at(0, 0, G):
        iron(pts, h, 0.17, int(a), reach=42, stays=2.0)
fence(16.7, AS - 5.4); fence(AS + 5.4, 66.0)
with at(0, 0, G):
    iron([(243.3, 139.72), (224.6, 139.72)], 1.95, 0.17, 91, reach=42, stays=2.0)
with park.at(244.12 - 208.6):                                   # a fence of sheet along Park Road, and the lorry gate
    F.wall_strip(11.6, 2.4, m="Corrugated", cap="Old timber", gaps=[(5.6, 9.8)], piers=2.4, thick=0.12, seed=21)
    F.gate(4.1, 2.4, x=7.7, y=0.10, kind="sheet", open_=71, seed=22)
wall_to((197.05, 84.9), (197.05, 121.0), 2.5, "Corrugated", gaps=[(0.5, 2.3)], seed=23, thick=0.12, cap="Old timber")
wall_to((197.05, 121.0), (197.05, 139.6), 2.5, "Corrugated", seed=24, thick=0.12, cap="Old timber")
with park.at(244.12 - 224.2):                                   # the back of the ghost train: painted boards along the pavement
    s = F.Soup("ghost back"); s.box("Old timber", 0, 15.4, 0, 0.12, 0, 4.4, "k"); s.box("Dressed stone", 0, 15.4, -0.05, 0.02, 0, 0.3, "k")
    for i in range(7):
        s.box("Paint dark", i * 2.55, i * 2.55 + 0.1, -0.05, 0.0, 0.3, 4.4, "k")
    s.flush("Ghost back")
    bg = BAG(random.Random(5)); shops.type_(bg, "OCEAN PARK", "cream", 7.7, -0.02, 2.2, 1.15); shops.type_(bg, "RIDES   SHOWS   SEA AIR", "red", 7.7, -0.02, 1.45, 0.42); bg.done("Ghost back sign")
    with at(12.4, -0.03, 0):
        shops.flyposter_patch(2.6, 1.6, 0.4, 9)
# strings of bulbs from the arch to the rides: nearly all dead, and the wind has had some of them
def string(p, q, sag=0.06, lit=(), step=0.75, r=0.05):
    p, q = Vector(p), Vector(q); L = (q - p).length; n = max(3, int(L / step))
    pts = [p.lerp(q, i / n) - Vector((0, 0, 4 * sag * L * (i / n) * (1 - i / n))) for i in range(n + 1)]
    S.cables([tuple(p), tuple(q)], sag, 0.012)
    bulbs([(a.x, a.y, a.z - 0.07) for a in pts[1:-1]], lit=lit, r=r)
def mast(x, y, h=5.2):
    s = F.Soup(f"mast{x}")
    s.lathe("Ironwork", x, y, [(0.16, G), (0.16, G + 0.25), (0.06, G + 0.32), (0.05, h), (0.11, h + 0.04), (0.0, h + 0.18)], 8)
    s.flush("Mast")
    return (x, y, h)
la, ra = sea.point(AS - 4.3, 1.0), sea.point(AS + 4.3, 1.0)
ma, mb, mc, md, me = mast(240.2, 95.6), mast(240.6, 113.4), mast(226.4, 95.0), mast(226.0, 114.4), mast(220.6, 107.2)
for i, (p, q) in enumerate((((la.x, la.y, 5.9), ma), ((ra.x, ra.y, 5.9), mb), (ma, mc), (mb, md), (mc, me), (md, me), (mb, (238.2, 128.5, 6.6)), (md, (216.5, 132.9, 6.6)))):
    string(p, q, 0.055, lit=((3,), (6, 7), (4,), (10,), (), (5,), (8,), (2, 13))[i])
for x, y, w_ in ((236.5, 95.2, 120), (233, 113.8, 150), (222, 124, 170), (240.4, 121, 150), (206, 112, 110)):
    light("point", (x, y, 4.2), (1.0, 0.56, 0.26), w_ * 2.2, "night", 0.12, name="String lamp")
# things left about
for x, y, yaw, f in ((200.6, 127.4, 0, lambda: S.pallets(4, 3)), (206.4, 135.0, 0, lambda: S.crates(5, 7)), (222.6, 112.5, 30, lambda: S.bench(1.8, True, None, 5))):
    with at(x, y, G + 0.02, yaw):
        f()
with at(200.6, 96.0, G + 0.02, 90):
    S.stall("green", 3)
for x, y, k in ((236.0, 111.4, "barrel"), (224.4, 119.0, "bin"), (228.0, 92.6, "chair"), (229.2, 93.0, "chair"), (241.6, 98.4, "sign"), (208.0, 118.0, "crate"), (218.2, 127.0, "bin")):
    loose(k, x, y)

# ================================================================ the pavements
def walk_(line, s, out, f, yaw=0.0):
    with line.at(s, -out, yaw=yaw):
        f()
ll, pk, ex = Line([lan]), Line([park]), Line([exc])
walk_(sea, 9.5, 4.1, lambda: S.bin_cast("green"))
walk_(sea, 22.5, 4.0, lambda: S.bench(1.8, True, None, 1), 180)
walk_(sea, 52.0, 4.1, lambda: S.bin_wire(0.8, 4))
for s_ in (38.0, 57.0):
    with sea.at(s_, -4.0):
        S.tree("bare", 6.6, int(s_)); S.tree_grate()
walk_(ll, 73.0, 2.72, lambda: S.newspaper_boxes(3, 4))
walk_(ex, 22.0, 2.7, lambda: S.mailbox("blue"))
walk_(pk, 47.0, 2.72, lambda: S.bin_wire(0.7, 5))
car("hatch", 180.6, 144.6, 89.0, GREY)
loose("bin", *exc.point(15.0)); loose("bag", *lan.point(26.8)); loose("bin", *lan.point(27.4)); loose("sign", *sea.point(12.0, -1.4))

# ================================================================ pictures
shot("arch", sea.eye(AS, 14, 1.5), tuple(sea.point(AS, 4)) + (6.4,), 22)
shot("corner", (256.5, 62.5, 1.5), (242, 76, 3.6), 24)
shot("drive", (246.0, 47.0, 1.35), (247.5, 104, 8.5), 24)
shot("drum", (251.5, 64.5, 1.7), (245, 72.4, 5.6), 28)
shot("drive2", sea.eye(82, 11.0, 1.35), tuple(sea.point(38, 4)) + (6.0,), 24)
shot("gate", sea.eye(AS + 2.6, -5.5, 1.76), (226, 103, 5.2), 18)
shot("gallop", (CX + 8.6, CY - 6.4, 1.76), (CX, CY, 2.7), 26)
shot("inside", (234.4, 73.2, 1.76), (229, 82, 1.7), 20)
shot("rides", (222.0, 97.0, 1.76), (236, 129, 6.0), 20)
shot("wheel", (228.0, 96.0, 1.76), (212, 101, 9.6), 18)
shot("motel", (143.0, 97.0, 1.5), (175, 108, 3.4), 20)
shot("court", (157.0, 92.0, 1.76), (184, 110, 2.8), 20)
shot("lantern", (190, 63.4, 1.5), (218, 72, 4), 22)
shot("park", (226, 147.6, 1.5), (208, 134, 6), 20)
shot("park2", (258, 150.0, 1.5), (234, 124, 7), 24)
shot("exchange", (140.5, 142.5, 1.5), (151, 118, 5), 22)
shot("back", (194.2, 66.2, 1.6), (194.6, 80, 2.0), 22)
shot("gap", (194.2, 82.6, 1.76), (206, 92.5, 3.4), 20)
shot("lorry", (201.2, 146.2, 1.6), (208, 118, 4.0), 22)
shot("rear", (174.0, 82.8, 1.76), (161, 81.6, 2.6), 20)
shot("above", (286, 78, 56), (216, 106, 2), 28)
shot("top", (199, 105.5, 125), (199, 106, 0), 40)
exec(os.environ.get("EXTRA", ""))
done(high=6.6)
import _lamps; _lamps.night()
finish()
