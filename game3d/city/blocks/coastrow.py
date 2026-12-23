"""Coast Row: hotels, boarding houses and front gardens round the long bend of Harbour Street, a corner pub, an ice-cream parlour that has
shut for the winter, flats and shops on Lantern Street and Exchange, and a back lane with lock-ups that a car can cut through three ways.
  tools/block.sh -m coastrow"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _coast_kit import *  # noqa

b = begin("coastrow")
yard(mat("Yard concrete", "concrete_floor_worn_001", 2.6, (0.07, 0.066, 0.06), (0.15, 0.7), coat=0.3, stain=0.5, stain_scale=0.3))
sea = Line(fronts("harbour"))
lan, exc = fronts("lantern")[0], fronts("exchange")[0]
rng = random.Random("coastrow")
high = lambda n: 4 + 3.3 * (n - 1)

# ---------------------------------------------------------------- the corner pub
s0 = exc.length - 13.4
a = 180 - ((sea.yaw(0, 0.1) - exc.yaw) % 360)
with exc.at(s0):
    pub = F.corner_building(13.4, 12.4, a, 3, "stucco", 4, cut=2.6, ground="doors", side_ground="shops", ends=(True, True), wall="Stucco blue", side="Brick common", lit=0.45, dish=0, balcony=0, shutters=0)
pf = corner(exc, s0, pub, [("bar", dict(name="THE HALF FATHOM", state="open", seed=5, sign="painted", depth=0)), ("bar", dict(name="ALES & STOUT", state="shuttered", seed=8))])
with pf(pub["sides"][1]):
    with at(1.85, 0, 0):
        shops.neon_sign("anchor", 1.15, 4.75)
    with at(0.15, 0, 0):
        shops.blade_sign("HALF/FATHOM", z=4.4, w=1.0, h=1.15, out=1.3, shape="shield", lit=True, paint="navy")
sound("pub", (152.5, 3.5, 2.0), "loop_bar_door", 0.8)

# ---------------------------------------------------------------- round the bend: two narrow hotels, three boarding houses, the lane, the Spindrift
small = terrace(sea, 12.6, [dict(w=7.4, style="stucco", floors=4, seed=11, wall="Stucco red", lit=0.3, balcony=0.35, shutters=0.5, side="Brick common", dish=0), dict(w=8.2, style="stucco", floors=4, seed=12, wall="Stucco cream", lit=0.25, balcony=0.2, shutters=0, side="Brick common", dish=0)], ends=(high(3), True), d=11)
with house(small[0], small[0]["w"] - 0.75):
    shops.hotel_sign("ROOMS", 0.52, 4.6, "teal", dead=(2,), tag="box.rooms")
with house(small[1], small[1]["w"] / 2):
    with at(0, 0, 0):
        shops.box_sign("THE PELICAN PRIVATE HOTEL", 4.4, 0.46, 3.32, "warm", "script")
with house(small[1], 1.35, -0.02):
    shops.neon_sign("VACANCY", 0.24, 1.45, "red", y=0.0)

gable = []
for i, (s, w, n, wall, seed) in enumerate(((29.4, 5.3, 3, "Clapboard", 21), (35.9, 5.1, 2, "Stucco red", 22), (42.0, 4.9, 3, "Clapboard", 23), (80.3, 6.0, 3, "Clapboard", 24), (88.0, 6.2, 3, "Stucco blue", 25))):
    back = 3.0
    with sea.at(s + w / 2, back):
        with at(-w / 2, 0, 0):
            h = F.building(w, 8.6 if s < 60 else 7.6, n, "harbour", seed, wall=wall, lit=0.35, door=("Paint colour", "Verdigris", "Paint dark")[i % 3], side="Clapboard" if wall == "Clapboard" else "Brick common", porch=1, hoist=i in (2, 3), dish=0.3, shutters=0)
    with sea.at(s + w / 2, 0):
        with at(-w / 2 - 0.45, 0, 0):
            garden(w + 0.9, back, h["doors"][0] + 0.45, seed, wall="Brick common" if i % 2 else "Dressed stone", hedge_=i != 1)
    gable.append((s, w, h))
with sea.at(29.4 + 5.3 - 0.9, 3.0):
    shops.blade_sign("ROOMS", z=3.0, w=0.85, h=0.42, out=0.95, lit=True, paint="cream", style="script")
with sea.at(42.0 + 1.1, 3.0):
    shops.neon_sign("NO/VACANCY", 0.2, 1.35, "amber", dead=())
with sea.at(80.3 + 3.9, 3.0):
    shops.blade_sign("BED &/BREAKFAST", z=3.1, w=1.05, h=0.62, out=1.15, lit=False, paint="navy")

spin = terrace(sea, 52.0, [dict(w=8.0, style="stucco", floors=4, seed=31, wall="Stucco cream", balcony=0, shutters=0, lit=0.3, side="Brick common", dish=0), dict(w=8.2, style="stucco", floors=4, seed=32, wall="Stucco cream", balcony=0, shutters=0, lit=0.35, side="Brick common", dish=0)], d=11)
with house(spin[0], spin[0]["w"] - 0.05):                      # the name across both halves, over a canopy
    shops.hotel_sign("SPINDRIFT", 0.60, 5.75, "red", dead=(6,))
p0, p1 = sea.point(52.0, 0), sea.point(52.0, 11.0)
with at(*p0.lerp(p1, 0.29), G, math.degrees(math.atan2(-(p1 - p0).y, -(p1 - p0).x))):    # what the end wall used to say
    shops.painted_wall_ad("soap", 4.6, 5.2)
for h in spin:                                                  # one long iron balcony each, to look at the weather from
    with house(h):
        F.balcony(h["w"] / 2, 4.36, h["w"] - 1.3, 0.9, "Dressed stone")
for h in spin:
    with house(h, h["doors"][0]):                               # a canopy on two posts, scalloped, with the lamps under it
        s = F.Soup(h["yaw"])
        s.box("Paint dark", -1.35, 1.35, -2.1, 0, 3.16, 3.30, "")
        s.box("Zinc", -1.42, 1.42, -2.17, 0, 3.30, 3.34, "")
        for x in (-1.22, 1.22):
            s.lathe("Ironwork", x, -1.98, [(0.09, 0), (0.09, 0.06), (0.045, 0.14), (0.04, 2.9), (0.08, 3.02), (0.10, 3.16)], 8)
        with s.near(60):
            for i in range(15):
                a_ = -1.35 + i * 0.193
                s.prism("Paint colour" if i % 2 else "Paint cream", [(a_ - 0.095, 3.18), (a_ + 0.095, 3.18), (a_ + 0.095, 3.02), (a_, 2.96), (a_ - 0.095, 3.02)], -2.13, -2.115, ends=2)
        s.flush("Canopy")
        bulbs([(-0.9 + 0.6 * i, -0.7 - 0.8 * j, 3.12) for i in range(4) for j in range(2)], lit=(1, 2, 4, 7), r=0.05)
        light("area", (0, -1.1, 3.08), (1.0, 0.6, 0.28), 190, "night", 1.8, (0, -1.2, 0), size_y=1.2, name="Canopy light")

# ---------------------------------------------------------------- the ice-cream parlour, shut since September
with sea.at(73.7, 0.6, soft=0.5):
    with at(-4.9, 0, 0):
        ice = F.building(9.6, 8.0, 1, "deco", 6, ground="shops", wall="Stucco cream", base="Stucco cream", roofs=("vents",), side="Brick common", lit=0)
        for i, (x0, x1) in enumerate(ice["bays"]):
            with at((x0 + x1) / 2, 0, 0):
                shops.shopfront(x1 - x0, "cafe", name=("THE COLD SPOON", "ICES")[i % 2], state="shuttered", seed=40 + i, sign="letters", awning=(None, "teal folded")[i % 2])
        cx, cy, z0 = 4.8, 1.55, ice["top"] - 0.2
    bag = shops.Bag(random.Random(5))
    with at(-0.1, 1.9, 0):                                      # a cone four metres high: rolled wafer, three scoops, a flake
        R, H0, z1 = 0.95, z0 + 1.5, z0 + 4.1
        bag.lathe([(0.05, H0), (0.10, H0 + 0.06), (R, z1), (R + 0.10, z1 + 0.05), (R + 0.10, z1 + 0.30), (R - 0.05, z1 + 0.32)], 0, 0, 0, "chip:tan", 20, 50)
        for k, (x, y, z, r, c) in enumerate(((-0.42, -0.12, z1 + 0.62, 0.74, "chip:pink"), (0.46, 0.04, z1 + 0.60, 0.72, "chip:cream"), (0.02, 0.0, z1 + 1.42, 0.70, "chip:mint"))):
            n = 9
            bag.lathe([(r * 0.86, -r * 0.55), (r * 1.10, -r * 0.42), (r * 1.06, -r * 0.24)] + [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 1.45, n)] + [(0, r)], x, y, z, c, 16, 70)
        with bag.at(0.42, 0, z1 + 1.55, 0, 0, 22):
            bag.lathe([(0.0, 0), (0.10, 0.0), (0.10, 1.05), (0.0, 1.08)], 0, 0, 0, "chip:brown", 8, 40)
        bag.box(0, 0.0, z0 - 0.5, 0.16, 0.16, 2.3, "chip:charcoal")
        bag.box(0, 0.0, z0 - 0.62, 1.5, 1.5, 0.12, "chip:charcoal")
        for a_ in (40, 140, 220, 320):
            t = math.radians(a_)
            bag.rod((math.cos(t) * R * 0.75, math.sin(t) * R * 0.75, z0 + 3.5), (math.cos(t) * 1.7, math.sin(t) * 1.3, z0 - 0.45), 0.016, "chip:charcoal", 4)
        bag.done("Cone")
        fine = shops.Bag(random.Random(6))
        for k in range(14):                                     # the wafer's lattice
            for sgn in (-1, 1):
                p = []
                for t in np.linspace(0, 1, 7):
                    q = k * math.tau / 14 + sgn * t * 0.9; r = 0.10 + (R - 0.10) * t + 0.006
                    p.append((r * math.cos(q), r * math.sin(q), H0 + 0.06 + (z1 - H0 - 0.06) * t))
                fine.tube(p, 0.016, "chip:rust", 3)
        with near(70):
            fine.done("Cone wafer")
        bulbs([((R + 0.17) * math.cos(t), (R + 0.17) * math.sin(t), z1 + 0.18) for t in np.linspace(0, math.tau, 19)[:-1]], lit=(11, 14), r=0.05)
        light("spot", (0.2, -2.4, z0 + 0.1), (1.0, 0.72, 0.45), 650, "night", 0.08, aim=(0, 0, z1 + 0.6), angle=62, blend=0.6, name="Cone light")
        box(0.2, -2.35, z0 - 0.02, 0.22, 0.18, 0.16, F.M("Ironwork"), 0.01, "Flood")

# ---------------------------------------------------------------- the Gannet, on the point where Lantern Street meets the sea road
ta = 180 - ((lan.yaw - sea.yaw(sea.length, 0.1)) % 360)
with sea.at(sea.length - 13.0, soft=0.05):
    gan = F.corner_building(13.0, 14.5, ta, 6, "deco", 7, cut=4.6, round_=True, ground="doors", side_ground="shops", wall="Stucco cream", lit=0.32, ends=(True, True), roofs=("penthouse", "vents"), side="Brick common")
gx, gy = sea.point(sea.length - 13.0, 0, 0.05); gyaw = sea.yaw(sea.length - 13.0, 0.05)
def gframe(e):
    q = math.radians(gyaw)
    return at(gx + e["x"] * math.cos(q) - e["y"] * math.sin(q), gy + e["x"] * math.sin(q) + e["y"] * math.cos(q), G, gyaw + e["yaw"])
fill(gan, gframe, [("cafe", dict(name="GANNET TEA ROOM", state="shuttered", seed=51, sign="painted")), ("empty shop", dict(name="RESIDENTS", state="shuttered", seed=52, sign="letters"))])
main = next(e for e in gan["sides"] if e["role"] == "main")
with gframe(main):
    with at(3.7, 0.9, gan["roof"] + 0.95):
        shops.roof_sign("GANNET", 1.5, "red", 1.5, dead=(3,))
    with at(8.0, 0, 0):
        shops.hotel_sign("HOTEL", 0.66, 5.0, "amber", tag="box.rooms")
cor = [e for e in gan["sides"] if e["role"] == "corner"][0]
with gframe(cor):                                              # a glazed lookout on top of the drum, one lamp left on in it
    ln, rr = cor["length"], cor["radius"]
    t = ln / rr / 2
    cx, cy = math.sin(t) * 0, rr
    with at(math.sin(0) * 0, rr, gan["roof"]):
        s = F.Soup("lookout")
        n = 16
        ring = lambda r, z: [(r * math.cos(q), r * math.sin(q), z) for q in np.linspace(0, math.tau, n, endpoint=False)]
        s.lathe("Stucco cream", 0, 0, [(rr * 0.92, 0), (rr * 0.92, 1.55), (rr * 0.98, 1.6), (rr * 0.98, 1.8), (rr * 0.80, 1.86)], 24)
        s.lathe("Curtain lit", 0, 0, [(rr * 0.55, 1.9), (rr * 0.55, 3.1)], 12)
        s.lathe("Window glass", 0, 0, [(rr * 0.76, 1.86), (rr * 0.76, 3.2)], 12)
        for q in np.linspace(0, math.tau, 12, endpoint=False):
            s.box("Paint dark", rr * 0.78 * math.cos(q) - 0.045, rr * 0.78 * math.cos(q) + 0.045, rr * 0.78 * math.sin(q) - 0.045, rr * 0.78 * math.sin(q) + 0.045, 1.84, 3.24, "tb")
        s.lathe("Verdigris", 0, 0, [(rr * 0.80, 3.18), (rr * 1.02, 3.22), (rr * 1.02, 3.34), (rr * 0.86, 3.62), (rr * 0.55, 4.05), (rr * 0.20, 4.35), (0.10, 4.45), (0.07, 5.0), (0.16, 5.12), (0.07, 5.25), (0.03, 7.0), (0.0, 7.02)], 20)
        s.flush("Lookout")
        light("point", (0, 0, 2.6), (1.0, 0.55, 0.22), 160, "night", 0.3, name="Lookout lamp")

with gframe(cor):                                              # the way in: a half-round canopy on the drum, every other bulb still willing
    mid_ = ln / 2; a_ = mid_ / rr
    with at(math.sin(a_) * rr, rr - math.cos(a_) * rr, 0, math.degrees(a_)):
        s = F.Soup("gannet canopy")
        arc_ = [(1.75 * math.cos(q), -1.5 * math.sin(q) + 0.25) for q in np.linspace(0, math.pi, 13)]
        arc_ = arc_[::-1]
        s.prism("Paint dark", arc_, 3.22, 3.46, "z", ends=2)
        s.sweep("Zinc", arc_, [(0.0, 3.20), (0.05, 3.20), (0.05, 3.27), (0.02, 3.30), (0.02, 3.38), (0.05, 3.41), (0.05, 3.48), (0.0, 3.48)], caps=False)
        for sg in (-1, 1):
            s.tube("Ironwork", [(sg * 0.9, 0.1, 4.7), (sg * 1.1, -0.95, 3.46)], 0.018, 5)
        s.flush("Canopy")
        ps = [(x * 0.82, (y - 0.25) * 0.82 + 0.1, 3.17) for x, y in arc_[1:-1]]
        bulbs(ps, lit=(1, 2, 4, 5, 6, 8, 9), r=0.05)
        light("area", (0, -0.7, 3.12), (1.0, 0.6, 0.28), 330, "night", 1.6, (0, -1.4, 0), size_y=1.0, name="Canopy light")

# ---------------------------------------------------------------- Lantern Street
with lan.at(24.6):
    t1 = F.building(10.4, 10.0, 4, "office60", 61, ground="shops", spandrel="Stucco red", side="Brick common", lit=0.3, room="home")
for i, (x0, x1) in enumerate(t1["bays"]):
    with lan.at(24.6 + (x0 + x1) / 2):
        shops.shopfront(x1 - x0, ("empty shop", "corner grocery")[i % 2], state=("empty", "shuttered")[i % 2], seed=60 + i)
with lan.at(40.6):
    t2 = F.building(9.4, 10.5, 3, "stucco", 62, ground="shops", wall="Stucco red", side="Brick common", balcony=0, shutters=0.4)
for i, (x0, x1) in enumerate(t2["bays"]):
    with lan.at(40.6 + (x0 + x1) / 2):
        shops.shopfront(x1 - x0, ("corner grocery", "cafe")[i % 2], state="shuttered", seed=64 + i, awning=("green", None)[i % 2])
with lan.at(51.2):
    F.building(6.0, 10.0, 2, "harbour", 63, wall="Clapboard", side="Clapboard", lit=0.5, porch=1, hoist=False, shutters=0)
with lan.at(58.4):
    r3 = F.building(18.4, 10.5, 3, "office60", 66, ground="doors", spandrel="Stucco blue", side="Brick common", right=False, lit=0.35, room="home", roofs=("aerial", "vents"))
with lan.at(76.8):
    nw = F.corner_building(13.31, 12.0, 90, 3, "loft", 8, cut=2.4, wall="Brick red", side="Brick common", ends=(True, high(3)), ground="shops", side_ground="doors", lit=0.3, room="home", fire=0)
nf = corner(lan, 76.8, nw, [("laundrette", dict(name="HARBOUR WASH", state="open", seed=71, sign="box", depth=0)), ("empty shop", dict(state="closed", seed=72))])

# ---------------------------------------------------------------- Exchange
with exc.at(12.0):
    e1 = F.building(8.3, 11.0, 3, "stucco", 81, ground="doors", wall="Stucco blue", side="Brick common", left=False, right=True, balcony=0, shutters=0.4)
with exc.at(25.3):
    e2 = F.building(13.53, 10.0, 3, "mill", 82, ground="shops", wall="Brick red", side="Brick common", left=True, right=False, fire=0, lit=0.3, room="home")
for i, (x0, x1) in enumerate(e2["bays"]):
    with exc.at(25.3 + (x0 + x1) / 2):
        shops.shopfront(x1 - x0, ("empty shop", "laundrette", "empty shop")[i % 3], state=("empty", "closed", "shuttered")[i % 3], seed=83 + i, sign="painted")

# ---------------------------------------------------------------- the back lane: in from Exchange, out to the sea road or to Lantern Street
setts = "Street setts"
floor([(149.2, 28.0), (149.2, 33.0), (199.0, 33.0), (199.0, 53.3), (204.0, 53.3), (204.0, 32.0), (202.0, 28.4), (191.6, 28.0), (198.7, 13.4), (194.6, 11.3), (186.6, 28.0)], setts, 0.02)
for x, y, yaw, w in ((146.0, 30.5, -90, 4.6), (201.5, 56.5, 180, 4.6)):
    ramp(x, y, yaw, w)
p = sea.point(49.3, -4.92); ramp(p.x, p.y, sea.yaw(49.3), 4.2)
with at(162.2, 27.9, G, 180):
    with at(-24.8, 0, 0):
        garages(8, 1, lamp_=(2, 6), open_=(5,), wall="Brick common")
with at(161.4, 33.1, G, 0):
    garages(6, 2, lamp_=(3,), wall="Brick red")
with at(182.4, 33.3, G, 0):
    garages(3, 3, lamp_=(1,), wall="Brick common", open_=(1,))
# yard walls behind the houses
def wall_to(a, b, h=2.1, m="Brick common", gaps=(), seed=0, **kw):
    d = Vector(b) - Vector(a)
    with at(a[0], a[1], G, math.degrees(math.atan2(d.y, d.x))):
        F.wall_strip(d.length, h, m=m, gaps=gaps, seed=seed, **kw)
wall_to((186.9, 27.4), (193.4, 14.2), 2.2, gaps=[(3.2, 4.3)], seed=2)
wall_to((198.9, 35.0), (198.9, 42.6), 2.2, "Brick red", seed=3)
wall_to((204.2, 43.2), (204.2, 33.6), 2.0, seed=4, gaps=[(4.0, 5.1)])
for a_, b_ in (((160.4, 33.2), (160.4, 41.2)), ((192.2, 33.4), (198.8, 35.0))):
    wall_to(a_, b_, 1.9, seed=int(a_[0]))
# the Gannet's kitchen yard on Lantern Street
with lan.at(14.6):
    F.wall_strip(9.9, 2.3, m="Brick common", gaps=[(3.2, 6.8)], glass_=True, seed=5)
    F.gate(3.5, 2.3, x=5.0, kind="mesh", open_=62, seed=6)
wall_to((214.6, 43.4), (224.6, 47.0), 2.1, seed=7)

# things left in the lane
for x, y, yaw, f in ((204.99, 36.6, 90, lambda: S.pallets(3, 5)), (154.4, 28.9, 180, lambda: S.cabinet(1.2, "green"))):
    with at(x, y, G, yaw):
        f()
for x, y, k in ((170.4, 32.3, "bin"), (171.1, 32.4, "bin"), (190.2, 30.8, "crate"), (201.0, 47.2, "bag"), (177.0, 28.6, "bin")):
    loose(k, x, y)
car("van", 208.9, 39.6, 184, CREAM, G)
A = [S.pole_ends(x, y, G, yaw) for x, y, yaw in ((160.8, 28.9, 90), (187.4, 28.9, 80), (204.4, 41.0, 10))]
for x, y, yaw, t in ((160.8, 28.9, 90, False), (187.4, 28.9, 80, False), (204.4, 41.0, 10, False)):
    with at(x, y, G, yaw):
        S.utility_pole(t)
for p, q in zip(A, A[1:]):
    for u, v in zip(p, q):
        S.cables([u, v])
for x, y, yaw, cold in ((198.7, 45.5, 90, True), (155.4, 33.0, 0, False), (204.3, 50.0, -90, False)):
    x, y = to_wall(x, y, yaw, 3.0)
    with at(x, y, G, yaw):
        wall_lamp(0, 2.9, cold=cold, watts=420)

# ---------------------------------------------------------------- the pavements
def walk_(line, s, out, f, yaw=0.0):
    with line.at(s, -out, yaw=yaw):
        f()
for s, wl in ((40.0, 6.6), (90.5, 6.6)):
    with sea.at(s, -4.05):
        S.tree(("plane", "bare")[int(s) % 3 == 0], 7.4, int(s), wall=wl); S.tree_grate()
walk_(sea, 33.5, 4.15, lambda: S.bin_cast("green"))
walk_(sea, 36.2, 4.1, lambda: S.bench(1.8, True, None, 3), 180)
walk_(sea, 79.0, 4.15, lambda: S.bin_wire(0.9, 3))
walk_(sea, 99.5, 4.2, lambda: S.sign_post("parking"))
walk_(sea, 71.4, 0.75, lambda: S.cafe(2, 4))
le = Line([exc]); ll = Line([lan])
walk_(le, 16.0, 2.75, lambda: S.mailbox("blue"))
walk_(le, 38.0, 2.7, lambda: S.bin_wire(0.6, 7))
walk_(ll, 28.0, 2.75, lambda: S.bin_wire(1.0, 8))
loose("cone", *sea.point(51.6, -3.4)); loose("sign", *sea.point(17.4, -1.0)); loose("bin", *sea.point(47.0, -0.6)); loose("chair", *sea.point(76.6, -0.8))
for y, n, c in ((8.5, "sedan", NAVY),):    # Exchange, facing north
    car(n, 144.93 + rng.uniform(-0.05, 0.05), y, 180 + rng.uniform(-1.5, 1.5), c)

# ---------------------------------------------------------------- pictures
with at(*to_wall(168.4, 22.2, 0, 2.35), G):                      # the yard behind the pub: one lamp on the back of the lock-ups
    wall_lamp(0, 2.2, cold=False, watts=1000)
shot("pub", (142.5, -10.5, 1.5), (156, 6, 4.2), 24)
shot("bend", sea.eye(-2, 11.5, 1.35), tuple(sea.point(40, 0)) + (6,), 24)
shot("bend2", sea.eye(36, 11.5, 1.35), tuple(sea.point(74, -1)) + (6.5,), 24)
shot("bend3", sea.eye(108, 13, 1.35), tuple(sea.point(72, 0)) + (6,), 24)
shot("walk1", sea.eye(26, 2.4, 1.76), tuple(sea.point(43, 0.5)) + (3.4,), 22)
shot("walk2", sea.eye(80, 3.4, 1.76), tuple(sea.point(63, 1)) + (4.6,), 22)
shot("point", (250.5, 60.5, 1.5), (234, 47, 9), 22)
shot("cone", sea.eye(66, 7.5, 1.6), tuple(sea.point(74.5, 1.5)) + (4.4,), 28)
shot("lantern", (222, 60.4, 1.5), (196, 53, 5), 22)
shot("lantern2", (143, 62, 1.5), (166, 52, 6), 22)
shot("lane", (151.5, 30.6, 1.76), (175, 30, 2.4), 22)
shot("lane2", (201.6, 50, 1.76), (196, 28, 3), 20)
shot("exchange", (140.5, 48, 1.5), (149.5, 24, 5), 22)
shot("pubback", (166.5, 19.5, 1.76), (159.0, 13.2, 2.6), 20)
shot("gardens", sea.eye(33.5, 1.8, 1.7), tuple(sea.point(38.0, 1.5)) + (1.1,), 24)
shot("above", (252, -34, 62), (192, 28, 2), 30)
shot("above2", (150, 100, 58), (192, 28, 2), 28)
shot("top", (195, 26, 120), (195, 26.5, 0), 40)
exec(os.environ.get("EXTRA", ""))
done(high=6.1)
import _lamps; _lamps.night()
finish()
