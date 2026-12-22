"""The Crescent: a bowed terrace of tall houses looking at the sea over railings and stone steps. One of them is empty and has been boarded up
properly. Behind it a mews with lock-ups that runs from Park Road round to Exchange, and a garden that belongs to whoever has a key.
  tools/block.sh -m crescent"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _coast_kit import *  # noqa

b = begin("crescent")
yard(mat("Yard concrete", "concrete_floor_worn_001", 2.6, (0.07, 0.066, 0.06), (0.15, 0.7), coat=0.3, stain=0.5, stain_scale=0.3))
sea = Line(fronts("harbour"))
park, exc = fronts("park")[0], fronts("exchange")[0]
rng = random.Random("crescent")
high = lambda n: 4 + 3.3 * (n - 1)
SET = 2.7                                                       # how far the houses stand back behind their railings

# ---------------------------------------------------------------- the terrace
look = [("Stucco cream", 4), ("Limestone", 4), ("Stucco blue", 4), ("Stucco cream", 5), ("Stucco red", 4), ("Limestone", 4), ("Stucco cream", 4), ("Stucco blue", 5), ("Stucco cream", 4), ("Stucco red", 4)]
EMPTY = 5
W = 7.7
specs = []
for i, (wall, n) in enumerate(look):
    specs.append(dict(w=W, style="stucco", floors=n, seed=200 + i, wall=wall, roof="mansard" if n == 4 else "flat", stoop=0.72, shutters=0, balcony=0, quoins=False, dish=0, bays=3,
                      lit=0.0 if i == EMPTY else 0.42, porch=0 if i == EMPTY else 1, side="Brick common", door=("Paint dark", "Paint colour", "Verdigris")[i % 3], roofs=("chimney", "vents") if n == 5 else ("chimney",)))
row = terrace(sea, 13.0, specs, back=SET, d=10.4, ends=(True, True))
for i, h in enumerate(row):
    w, door = h["w"], h["doors"][0]
    with house(h):
        if i != EMPTY:                                          # one iron balcony the width of the house, as they all had once
            F.balcony(w / 2, 4.36, w - 0.5, 0.62, "Dressed stone", belly=False) if i % 3 != 1 else None
        with at(0, -SET, 0):                                    # railings along the pavement, and back beside the steps
            a, c = door - 0.95, door + 0.95
            iron([(0.04, 0.12), (a, 0.12), (a, SET - 1.25)], seed=i)
            iron([(c, SET - 1.25), (c, 0.12), (w - 0.04, 0.12)], seed=50 + i)
            s = F.Soup(f"front{i}")
            s.box("Dressed stone", a + 0.05, c - 0.05, 0.02, SET - 1.2, 0.0, 0.035, "b")
            s.flush("Path")
        with at(door, 0, 0):
            pass
        if i not in (EMPTY,):
            number(str(3 + 2 * i), door + 1.0 if i % 2 else door - 1.0, 2.32, -0.03, 0.15, "gilt", "black" if h["style"] else None)
        if i in (0, 3, 6, 8):
            with at(w * (0.82 if door < w * 0.6 else 0.18), -1.5, 0.02):
                S.planter("square", "shrub", i)
        if i in (2, 7):
            with at(w * (0.8 if door < w * 0.6 else 0.2), -1.0, 0.0):
                S.shrub(1.2, i)
e = row[EMPTY]                                                  # nobody has lived here for years: ply over every window, sheet steel over the door
with house(e):
    boards(e["windows"] + [dict(x=x, z=1.05 + 0.72 * 0.75, w=1.05, h=1.95) for x in [q for q in {round(q["x"], 2): q["x"] for q in e["windows"]}.values() if abs(q - e["doors"][0]) > 0.6]], 7,
           [(e["doors"][0], 1.05, 2.6, 0.72)])
    with at(e["doors"][0] + 2.2, -SET + 0.02, 0):
        bg = shops.Bag(random.Random(13))                       # an agent's board wired to the railings; it has been there as long as the ply
        bg.box(0, -0.03, 0.42, 0.74, 0.025, 0.52, "chip:cream"); bg.box(0, -0.045, 0.80, 0.74, 0.012, 0.14, "chip:navy")
        shops.type_(bg, "HOUSE", "black", 0, -0.052, 0.67, 0.085); shops.type_(bg, "TO LET", "red", 0, -0.052, 0.53, 0.10); shops.type_(bg, "FIVE FLOORS", "small", 0, -0.052, 0.455, 0.04); shops.type_(bg, "SEA VIEW", "cream", 0, -0.056, 0.835, 0.065)
        with near(60):
            bg.done("To let board")
    with at(1.3, -1.3, 0):
        S.sacks(2, 5)
    number("13", e["doors"][0] + 1.0, 2.32, -0.03, 0.15, "gilt", "black")

# ---------------------------------------------------------------- the two ends and the corner on Park Road
ta = 180 - ((sea.yaw(0, 0.1) - park.yaw) % 360)
with park.at(park.length - 12.2):
    tip = F.corner_building(12.2, 11.5, ta, 5, "stucco", 21, cut=4.6, round_=True, ground="doors", side_ground="doors", wall="Limestone", side="Brick common", lit=0.42, shutters=0, balcony=0, dish=0, porch=1, roofs=("vents",))
tf = corner(park, park.length - 12.2, tip)
cor = next(q for q in tip["sides"] if q["role"] == "corner")
with tf(cor):                                                   # a slated hat on the drum, with a gilt ball to steer by
    rr = cor["radius"]
    with at(0, rr, tip["roof"]):
        s = F.Soup("hat")
        s.lathe("Limestone", 0, 0, [(rr * 0.98, 0.0), (rr * 0.98, 0.9), (rr * 1.04, 0.94), (rr * 1.04, 1.12), (rr * 0.9, 1.16)], 24)
        s.lathe("Slate", 0, 0, [(rr * 1.10, 1.08), (rr * 0.98, 1.5), (rr * 0.80, 2.5), (rr * 0.55, 3.9), (rr * 0.28, 5.4), (0.10, 6.5)], 20)
        s.lathe("Verdigris", 0, 0, [(0.15, 6.35), (0.13, 6.7), (0.05, 6.8), (0.05, 7.1), (0.20, 7.24), (0.24, 7.42), (0.18, 7.6), (0.03, 7.68), (0.02, 8.6), (0.0, 8.62)], 12)
        s.flush("Hat")
        for q in (200, 250, 300):                               # three small round-topped lucarnes
            t = math.radians(q)
            with at(math.cos(t) * rr * 0.78, math.sin(t) * rr * 0.78, 1.35, q + 90):
                F.dormer(0, 0, 0.75, 1.15, 0.9, "Paint cream", "round", q == 250, "Paint cream")
tn = 180 - ((exc.yaw - sea.yaw(sea.length, 0.1)) % 360)
with sea.at(sea.length - 12.0, soft=0.05):
    nor = F.corner_building(12.0, 12.0, tn, 4, "stucco", 22, cut=2.6, ground="doors", side_ground="doors", depth=9.5, wall="Stucco cream", side="Brick common", lit=0.4, ends=(True, True), shutters=0, balcony=0, dish=0, porch=1)
with exc.at(exc.length - 12.0):
    sw = F.corner_building(12.0, 13.0, 90, 4, "loft", 23, cut=2.4, ground="doors", side_ground="shops", wall="Brick red", side="Brick common", lit=0.35, room="home", fire=0, ends=(True, True))
sf = corner(exc, exc.length - 12.0, sw, [("chemist", dict(state="closed", seed=231, sign="painted")), ("bakery", dict(state="shuttered", seed=232, sign="painted"))])

# ---------------------------------------------------------------- Exchange
with exc.at(12.0):
    e1 = F.building(13.9, 10.0, 3, "mill", 24, ground="doors", wall="Brick red", side="Brick common", left=False, right=True, fire=0, lit=0.35, room="home", hoist=False)
with exc.at(30.9):
    e2 = F.building(15.0, 10.0, 3, "deco", 25, ground="doors", wall="Stucco cream", side="Brick common", left=True, right=False, lit=0.35, roofs=("aerial", "vents"))

# ---------------------------------------------------------------- the mews
setts = "Street setts"
lane(sea, 27.5, 92.0, 17.2, 22.6, setts, tail=[(159.6, 192.1), (149.2, 192.1), (149.2, 187.0), (160.0, 187.0)], head=[(202.6, 160.1), (208.6, 160.1)])
ramp(205.6, 156.5, 0, 5.0); ramp(146.0, 189.6, -90, 4.8)
for i, h in enumerate(row):                                     # back yards, each with its gate
    if i == 0:
        continue
    s0_, s1_ = 13.0 + W * i, 13.0 + W * (i + 1)
    p, q = sea.point(s1_, 16.9), sea.point(s0_, 16.9)
    if min(p.y, q.y) < 161.5:
        continue
    l = (q - p).length
    with at(p.x, p.y, G, math.degrees(math.atan2((q - p).y, (q - p).x))):
        F.wall_strip(l, (2.2, 1.9, 2.05)[i % 3], m=("Brick common", "Brick red")[i % 2], gaps=[(l * 0.62, l * 0.62 + 1.0)], piers=3.8, seed=300 + i)
        F.gate(0.96, 1.9, x=l * 0.62 + 0.5, y=0.12, kind="timber", posts=False, seed=i, open_=26 if i == EMPTY else 0)
for k, (s0_, n) in enumerate(((49.0, 4), (63.2, 4), (77.4, 4))):
    with sea.at(s0_, 22.7):
        with at(-n * 3.05 / 2, 0, 0):
            garages(n, 30 + k, w=3.05, d=5.4, lamp_=((2,), (3,), (1,))[k], open_=((), (2,), ())[k], wall=("Brick common", "Brick red", "Brick common")[k])
with sea.at(41.0, 14.6):
    wall_lamp(0, 2.9)
p, q = Vector((208.8, 160.25)), Vector((221.0, 160.25))         # the yard behind the pointed house
with at(p.x, p.y, G):
    F.wall_strip(12.3, 2.3, m="Brick common", gaps=[(3.0, 6.4)], glass_=True, seed=9)
    F.gate(3.3, 2.3, x=4.7, kind="sheet", open_=0, seed=9)
for s_, back in ((36.5, 17.0), (51.5, 17.0), (67.0, 17.0), (82.5, 17.0)):                      # a lamp over some of the yard gates
    with sea.at(s_, back, yaw=180):
        wall_lamp(0, 2.35, cold=False, watts=260)
for s_, w_ in ((52.0, 5.4), (66.5, 6.6)):                         # ivy has the garden side of the lock-ups
    with sea.at(s_, 28.32, yaw=180):
        S.ivy((w_, 2.9, -w_ / 2, 0), int(s_), 0.4)
with sea.at(35.0, 14.2):
    S.crates(4, 3)
with sea.at(56.0, 16.2):
    S.sacks(3, 9)
for s_, k in ((44.0, "bin"), (59.5, "bin"), (72.5, "bag"), (83.0, "crate"), (84.0, "bin")):
    loose(k, *sea.point(s_, 17.6))

# ---------------------------------------------------------------- the garden: grass, a path round a sundial, three trees and one lamp
inner = [tuple(sea.point(s_, 28.4)) for s_ in np.linspace(44.5, 84.0, 9)]
edge = [(162.6, 160.25), (201.9, 160.25), (201.9, 161.2)] + inner + [(162.6, 184.5)]
floor(edge, "Wet grass", 0.05)
cx, cy = 173.5, 170.5
ring = [(cx + 2.9 * math.cos(t), cy + 2.9 * math.sin(t)) for t in np.linspace(0, math.tau, 25)[:-1]]
floor(ring, "Paving", 0.075)
floor([(cx - 0.75, 160.3), (cx + 0.75, 160.3), (cx + 0.75, cy - 2.6), (cx - 0.75, cy - 2.6)], "Paving", 0.07)
floor([(cx + 2.7, cy - 0.7), (194.0, 163.6), (194.4, 164.9), (cx + 2.7, cy + 0.7)], "Paving", 0.07)
with near(35):                                                 # long grass where the mower cannot get, at the foot of the hedges
    S.grass_tufts([(163.72, 162.6, G + 0.05), (163.72, 170.8, G + 0.05)], 0.4, 3); S.grass_tufts([(163.72, 173.4, G + 0.05), (163.72, 182.0, G + 0.05)], 0.4, 4)
    S.grass_tufts([(cx + 1.8, 161.72, G + 0.05), (200.0, 161.72, G + 0.05)], 0.6, 5)
with at(cx, cy, G + 0.07):
    s = F.Soup("sundial")
    s.lathe("Dressed stone", 0, 0, [(0.62, 0), (0.62, 0.12), (0.46, 0.14), (0.46, 0.26), (0.26, 0.32), (0.17, 0.46), (0.21, 0.70), (0.16, 0.96), (0.27, 1.06), (0.34, 1.10), (0.34, 1.17), (0.0, 1.18)], 12)
    s.lathe("Verdigris", 0, 0, [(0.24, 1.18), (0.24, 1.195), (0.0, 1.20)], 16)
    s.prism("Verdigris", [(-0.18, 1.195), (0.16, 1.195), (0.16, 1.42)], -0.008, 0.008, ends=2)
    s.flush("Sundial")
iron([(162.6, 160.3), (cx - 0.85, 160.3)], 1.35, 0.15, 71)
iron([(cx + 0.85, 160.3), (201.9, 160.3), (201.9, 161.4)], 1.35, 0.15, 72)
with at(cx, 160.18, G):
    F.gate(1.64, 1.5, x=0, y=0.12, kind="iron", open_=78, seed=77)
S.hedge([(163.4, 161.3), (cx - 1.3, 161.3)], 1.25, 0.7); S.hedge([(cx + 1.3, 161.3), (200.6, 161.3)], 1.15, 0.7); S.hedge([(163.3, 162.2), (163.3, 171.2)], 1.5, 0.7); S.hedge([(163.3, 172.9), (163.3, 183.0)], 1.4, 0.7)
for x, y, h_, k in ((167.0, 178.0, 9.0, 3), (184.5, 165.8, 8.2, 5)):
    with at(x, y, G + 0.03):
        S.tree(("plane", "lime")[k % 2], h_, k)
for x, y, yaw in ((cx - 3.3, cy + 0.6, -80), (cx + 0.8, cy + 3.4, 187)):
    with at(x, y, G + 0.05, yaw):
        S.bench(1.7, True, None, int(x))
for x, y in ((179.0, 175.0), (171.0, 163.6), (190.0, 162.9), (166.0, 171.0)):
    with at(x, y, G + 0.04):
        S.shrub(rng.uniform(0.9, 1.4), int(x))
with at(177.6, 172.9, G + 0.05):
    S.lamp("old", 1)
light("point", (177.6, 172.9, G + 3.5), LANTERN, 2600, "night", 0.06, name="Garden lamp")

# ---------------------------------------------------------------- the pavements
def walk_(line, s, out, f, yaw=0.0):
    with line.at(s, -out, yaw=yaw):
        f()
for s_ in (21.0, 47.0, 69.0):
    with sea.at(s_, -4.0):
        S.tree("lime" if s_ == 47.0 else "bare", 7.2, int(s_), wall=6.4); S.tree_grate()
walk_(sea, 33.0, 4.05, lambda: S.bench(1.8, True, None, 1), 180)
walk_(sea, 58.5, 4.05, lambda: S.bench(1.8, True, None, 2), 180)
walk_(sea, 61.0, 4.1, lambda: S.bin_cast("green"))
walk_(sea, 88.0, 4.1, lambda: S.mailbox("blue"))
car("coupe", 144.9, 212.0 - 30, 180.8, GREEN)
car("estate", 186.2, 155.48, -89.0, GREY)
car("hatch", 212.0, 155.42, -91.2, RED)
loose("bin", *exc.point(29.6)); loose("sign", *park.point(5.0)); loose("bag", *sea.point(52.0, 1.0))

# ---------------------------------------------------------------- pictures
with at(*to_wall(159.2, 173.6, 90, 3.0), G, 90):                 # the back of the flats, seen through the hedge
    wall_lamp(0, 2.9, cold=True, watts=200)
shot("tip", (253, 142.5, 1.5), (231, 163, 10), 20)
shot("curve", sea.eye(4, 12.5, 1.35), tuple(sea.point(50, 2)) + (6.5,), 22)
shot("curve2", sea.eye(100, 11.5, 1.35), tuple(sea.point(56, 2)) + (6.5,), 24)
shot("walk", sea.eye(38, 1.8, 1.76), tuple(sea.point(60, 2.0)) + (4.0,), 22)
shot("empty", sea.eye(49, 7.5, 1.6), tuple(sea.point(56, 2.7)) + (5.5,), 22)
shot("steps", sea.eye(31, 1.2, 1.7), tuple(sea.point(36.5, 2.6)) + (2.2,), 24)
shot("park", (218, 149, 1.5), (190, 165, 5), 22)
shot("garden", (173.6, 157.6, 1.76), (174.5, 175, 4), 20)
shot("mews", (205.5, 162.5, 1.76), (194, 178, 3), 22)
shot("mews2", tuple(sea.point(84, 20)) + (1.76,), tuple(sea.point(60, 20.4)) + (2.4,), 22)
shot("north", (143, 228, 1.5), (156, 212, 7), 22)
shot("exchange", (140.5, 214, 1.5), (150, 186, 5), 22)
shot("inside", (166.5, 164.0, 1.76), (182, 175, 2.6), 20)
shot("door", sea.eye(57.6, 0.9, 1.7), tuple(sea.point(53.4, 2.7)) + (2.0,), 22)
shot("westend", sea.eye(97.0, 3.0, 1.7), tuple(sea.point(88.0, 4.5)) + (3.2,), 22)
shot("strip", (168.0, 173.5, 1.76), (160.5, 171.6, 1.5), 22)
shot("above", (262, 214, 58), (196, 182, 2), 30)
shot("hill", (150, 268, 42), (180, 190, 2), 28)
shot("top", (191, 188, 110), (191, 188.5, 0), 40)
exec(os.environ.get("EXTRA", ""))
done(high=7.25)
import _lamps; _lamps.night()
finish()
