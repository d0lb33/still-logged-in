"""The Gusset: the wedge between Mill Street and Station Road. A corner bar at the tight end with its name in red down the wall, tenements and
tall brick flats, and an alley right through from Harbour Street to Lantern Street (3.4 m clear all the way) with a yard off it.
  tools/block.sh -m gusset"""
import math
import os
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa
import bpy
import kit as K
import facade as F
import shops
import street as S
import _brick_kit as B

b = block("gusset")
B.neighbours()
mill, har, sta, lan = (fronts(r)[0] for r in ("mill", "harbour", "station", "lantern"))
U, N = (0.6665, 0.7455), (-0.7455, 0.6665)                     # along Station Road, and in from it
st = lambda s, d: (-82.06 + U[0] * s + N[0] * d, U[1] * s + N[1] * d)
YAW = sta.yaw
sf = lambda s, d=0.0, z=G: at(*st(s, d), z, YAW)               # facing Station Road
sb = lambda s, d=0.0, z=G: at(*st(s, d), z, YAW + 180)         # facing the alley from the Station Road side: x runs back toward Harbour Street
high = lambda n: 4 + 3.3 * (n - 1)
rng = random.Random("gusset")

concrete = mat("Yard concrete", "concrete_floor_worn_001", 2.6, (0.066, 0.062, 0.056), (0.12, 0.7), coat=0.35, stain=0.55, stain_scale=0.3)
setts = bpy.data.materials["Street setts"]
A0, A1 = 11.05, 15.1                                           # the alley runs between these two lines
B.floor([([(-92.9, -0.01), (-89.0, -0.01), (-89.0, 6.8), (-85.1, 6.8), st(13, 6.8), st(13, A0), st(62, A0), (-49.4, 53.31), (-54.7, 53.31), st(58.0, A1), st(4, A1), st(0.6, A1), (-92.9, 10.6)], setts)], concrete)

# ---------------------------------------------------------------- the Gusset itself
with har.at(14.8), B.lean():
    bar = F.corner_building(6.94, 13.0, 131.8, 4, "italianate", 5, bay=2.15, cut=2.2, ground="shops", side_ground="shops", ends=(True, high(4)), wall="Brick soot", side="Brick soot", cornice="Paint dark", lit=0.18, dish=0, roofs=("tank", "vents", "chimney"))
with har.at(14.8):
    B.bays(bar, {}, dict(kind="bar", name="THE GUSSET", state="open", seed=1, sign="painted", depth=0))
    e = bar["sides"][1]
    with at(e["x"], e["y"], 0, e["yaw"]):                      # over the door in the corner
        with at(2.0, 0, 0):
            shops.neon_sign("glass", 1.25, 4.45, "teal", y=0.0)
with har.at(14.8 + 4.40):
    B.blade("GUSSET", 1.30, 5.0, "red", "amber")

# ---------------------------------------------------------------- the other corner, and up Mill Street
with mill.at(40.3), B.lean():
    sw = F.corner_building(13.0, 10.9, 90, 4, "italianate", 12, bay=2.15, cut=2.4, ground="doors", side_ground="shops", ends=(high(4), True), wall="Brick red", side="Brick common", cornice="Verdigris", lit=0.12, dish=0)
with mill.at(40.3):
    B.bays(sw, {(2, 0): dict(kind="empty shop", state="empty", seed=4), (2, 1): dict(kind="pawnbroker", state="closed", seed=0)})
with mill.at(26.3), B.lean():
    m1 = F.building(14, 10.9, 4, "mill", 3, ground="arches", left=True, right=high(4), lit=0.06, side="Brick soot")
with mill.at(14.3), B.lean():
    m2 = F.building(12, 10.9, 5, "tenement", 7, bay=2.4, ground="doors", left=high(4), right=high(4), wall="Brick soot", side="Brick soot", lit=0.16, fire=1)
with lan.at(57.39), B.lean():
    nw = F.corner_building(12.0, 14.3, 90, 4, "mill", 9, cut=2.6, ground="shops", side_ground="arches", wall="Brick soot", side="Brick common", ends=(high(4), True), lit=0.08)
with lan.at(57.39):
    B.bays(nw, {(0, 0): dict(kind="hardware", state="shuttered", seed=2), (0, 1): dict(kind="empty shop", state="empty", seed=4)})

# ---------------------------------------------------------------- Lantern Street
with lan.at(30.0), B.lean():
    l1 = F.building(13.7, 11, 4, "tenement", 21, bay=2.4, left=True, right=high(4), wall="Brick red", side="Brick common", lit=0.2, fire=1)
with lan.at(30.0):
    B.bays(l1, {(0, 0): dict(kind="noodle bar", state="open", seed=1, sign="neon"), (0, 1): dict(kind="tailor", state="shuttered", seed=0), (0, 2): dict(kind="empty shop", state="empty", seed=4)})
with lan.at(43.7), B.lean():
    l2 = F.building(13.7, 11, 4, "italianate", 22, bay=2.65, ground="doors", left=True, right=high(4), wall="Brick common", side="Brick soot", lit=0.14, dish=0)

# ---------------------------------------------------------------- Station Road
def row(s, w, floors, style, seed, shop={}, **kw):
    with sta.at(s), B.lean():
        q = F.building(w, 11, floors, style, seed, **kw)
    with sta.at(s):
        B.bays(q, shop)
    return q


s1 = row(13.0, 12.5, 5, "tenement", 31, {(0, 0): dict(kind="laundrette", state="open", seed=1, sign="box"), (0, 1): dict(kind="hardware", state="shuttered", seed=2)}, bay=2.4, left=True, right=high(4), wall="Brick common", side="Brick common", lit=0.2, fire=1)
s2 = row(25.5, 9.5, 4, "italianate", 32, {(0, 0): dict(kind="locksmith", state="closed", seed=0), (0, 1): dict(kind="empty shop", state="empty", seed=5)}, bay=2.15, left=False, right=False, wall="Brick soot", side="Brick soot", lit=0.15, dish=0)
s3 = row(35.0, 6.5, 4, "italianate", 33, {}, bay=2.15, wall="Brick common", ground="doors", cornice="Paint dark", dish=0, stoop=0.5, left=False, right=False, lit=0.2)
s4 = row(41.5, 6.5, 4, "italianate", 34, {}, bay=2.15, wall="Brick red", ground="doors", cornice="Paint dark", dish=0, stoop=0.5, left=False, right=False, lit=0.1, porch=1)
s5 = row(48.0, 9.45, 5, "tenement", 35, {}, bay=2.4, left=high(4), right=True, wall="Brick red", side="Brick soot", lit=0.15, fire=1, ground="doors")
with sta.at(57.49), B.lean():
    ne = F.corner_building(14.0, 15.0, 48.2, 5, "italianate", 41, bay=2.45, cut=2.6, ground="doors", side_ground="shops", wall="Brick soot", side="Brick common", cornice="Verdigris", lit=0.18, dish=0)
with sta.at(57.49):
    B.bays(ne, {(2, 0): dict(kind="corner grocery", state="closed", seed=2), (2, 1): dict(kind="corner grocery", state="shuttered", seed=3, name=""), (2, 2): dict(kind="empty shop", state="empty", seed=5)})
B.report("shells")
for n, q in dict(bar=bar, sw=sw, m1=m1, m2=m2, nw=nw, l1=l1, l2=l2, s1=s1, s2=s2, s3=s3, s4=s4, s5=s5, ne=ne).items():
    print("BAYS", n, "roof", q["roof"], [[(e["role"], round(e["length"], 1))] + [(round(x0, 1), round(x1, 1)) for x0, x1 in e["bays"]] + ["doors"] + [round(k["x"], 1) for k in e["doors"]] for e in q["sides"]])

# ---------------------------------------------------------------- the workshop in the court
with sf(12.0, A1), B.lean():
    wk = F.building(14, 8, 3, "mill", 51, ground="arches", left=True, right=True, lit=0.05, wall="Brick soot", side="Brick soot")
print("BAYS wk", wk["bays"], wk["doors"])

# ---------------------------------------------------------------- the alley: from the mouth on Harbour Street ...
east = lambda x, y, z=G: at(x, y, z, 90)                       # a wall that looks east: x runs north
west = lambda x, y, z=G: at(x, y, z, -90)                      # a wall that looks west: x runs south
with east(-92.9, 0):
    B.well_lamp(6.3, 3.9, "warm", 130, out=0.7)
    with at(6.3, -0.012, 0):
        shops.flyposter_patch(2.6, 1.9, 0.5, seed=3)
    B.meters(8.2, 1.0, 2)
    F.downpipe(10.3, 0, 13.6)
    F.cables(0.2, 10.4, 4.6, 2)
with west(-89.0, 6.8):
    F.downpipe(0.35, 0, 13.6)
    B.tube_lamp(4.6, 3.3, 0.9, 26)
    B.duct(1.6, 3.0, 13.2, 0.42, 0.36)

# ... past the back of the bar, where the kegs go down ...
with near(70):
    with sb(9.6, 6.8):
        B.cellar_doors(1.5, 1.45)
    with sb(12.7, 6.8):
        B.duct(0.55, 2.8, 14.4, 0.52, 0.42)
    B.kegs([(*st(11.1, 7.25), G), (*st(11.55, 7.2), G), (*st(11.3, 7.65), G), (*st(11.3, 7.32), G + 0.48), (*st(5.0, 7.3), G), (*st(5.45, 7.2), G)])
    with at(*st(12.25, 9.2), G, YAW - 90):                         # its back to the tenement
        S.dumpster("green", 0.5)
    with at(*st(12.4, 10.55), G, YAW - 80):
        S.sacks(3, 2)
    with at(-86.3, 7.5, G, 184):
        S.crates(4, 3)
    B.bulb(*st(8.2, 9.0), 3.35, 1.1, 90, shade=True)
    S.cables([(*st(8.2, 6.8), 4.9 + G), (*st(8.2, 9.0), 4.45), (*st(13, 10.4), 5.2)], sag=0.02)

# ... along the backs of Station Road ...
for s, k in ((19.0, 4), (52.5, 4)):
    with sb(s, 11.0), B.lean():
        F.fire_escape(0, 7.3, k - 1, 4.2, out=1.0)
with sb(24.6, 11.0):
    B.meters(0.2, 1.1, 3)
with sb(33.6, 11.0):
    B.duct(0.6, 2.6, 13.4, 0.44, 0.38)
    B.tube_lamp(3.6, 3.1, 1.2, 60)
with sb(45.0, 11.0):
    B.well_lamp(1.0, 3.3, "warm", 170)
    F.aircon(4.0, 2.9, 0, "wall")
with sf(12.0, A1):                                             # the workshop: a lamp over its door
    B.well_lamp(7.0, 3.95, "cold", 170, out=0.75)
for s, z, seed in ((15.5, 6.2, 1), (22.5, 7.4, 2), (24.8, 9.6, 3)):
    with near(90):
        B.laundry((*st(s, 11.0), z + G), (*st(s + 0.3, A1), z + 0.2 + G), seed)
S.cables([(*st(28.5, 11.0), 5.4), (*st(28.7, 13.0), 4.9), (*st(29.0, A1 + 0.2), 2.75)], sag=0.03)
B.bulb(*st(28.7, 13.0), 4.05, 0.85, 80)

# ... beside a yard wall with two ways through it, out to Lantern Street
with sf(26.05, A1):
    F.wall_strip(31.9, 2.5, "Brick common", gaps=[(2.2, 6.0), (18.0, 21.2)], glass_=True)
    F.gate(3.6, 2.4, 4.1, 0.15, "sheet", open_=82)
with lan.at(20.35):
    F.wall_strip(9.6, 2.7, "Brick soot", gaps=[(3.0, 6.6)])
    F.gate(3.4, 2.6, 4.8, 0.15, "iron", open_=74)
with near(70):
    with at(-52.77, 50.6, G, YAW + 78):                             # the niche behind the flatiron
        S.dumpster("green", 0.8)

# ---------------------------------------------------------------- the yard
with east(-64.4, 42.3):                                        # an old advert on the end wall, for whoever comes along Lantern Street
    with at(5.4, 0, 0):
        shops.painted_wall_ad("coal", 6.0, 6.2)
    B.well_lamp(8.6, 3.6, "warm", 120, out=0.7)
with near(80):
    with at(-91.0, 41.9, G, 0):
        F.shed(4.2, 2.6, 2.4, 5)
    with at(-86.0, 33.2):
        S.tree("bare", seed=4, h=8.5)
    with east(-92.9, 28.0):
        S.ivy((5.0, 7.5), seed=2)
        B.tube_lamp(8.0, 3.2, 1.2, 60)
    B.laundry((-92.85, 30.2, 3.0 + G), (-79.9, 38.0, 2.7 + G), 8)
    B.laundry((-92.85, 31.4, 3.0 + G), (-79.6, 39.1, 2.8 + G), 9)
    with at(-79.7, 38.6):
        s = F.Soup("post"); s.box("Old timber", -0.06, 0.06, -0.06, 0.06, 0, 3.2, "b"); s.box("Old timber", -0.05, 0.05, -0.75, 0.75, 2.75, 2.86, ""); s.flush("Line post")
    with at(-72.4, 39.6, G, 28):
        S.skip("orange")
    with at(-78.4, 42.35, G, 0):
        B.well_lamp(0, 3.4, "warm", 110, out=0.6)
    with at(-75.8, 41.4, G, 4):
        S.pallets(5, 2)
    with at(-81.4, 41.6, G, -8):
        S.crates(5, 6)
    with at(-91.6, 21.5, G, 86):                                   # the little yard at the back of Harbour Street
        S.dumpster("blue", 0.9)
    with at(-91.9, 18.4, G, 95):
        S.sacks(4, 7)
    B.bulb(-90.2, 17.6, 3.5, 1.0, 70, shade=True)
    S.cables([(-92.9, 15.0, 5.2), (-90.2, 17.6, 4.65), (*st(12.0, 19), 5.4)], sag=0.03)
    S.grass_tufts([(-92.7, 12.6, G), (-92.7, 25.8, G)], 0.5, 1)
    S.grass_tufts([(-92.7, 26.5, G), (-92.7, 41.0, G)], 0.4, 2)
    S.grass_tufts([(-80.0, 42.1, G), (-66.0, 42.1, G)], 0.5, 3)
    S.puddle_leaves([(*st(rng.uniform(2, 60), rng.uniform(11.4, 14.8)), G) for _ in range(22)] + [(rng.uniform(-92, -80), rng.uniform(34, 41), G) for _ in range(12)], 2)
with at(*st(38.0, 14.6), G, YAW):
    S.steam_vent(stack=False)
meta["steam"] = [[round(q, 2) for q in p] for p in ((*st(38.0, 14.6), G), (-97.5, -6.9, 0.0), (*st(12.4, 6.9), 14.9))]

# ---------------------------------------------------------------- the pavements
with near(80):
    with har.at(12.9, back=-2.9):
        S.hydrant("red")
    with har.at(3.0, back=-3.0):
        S.newspaper_boxes(3, 2)
    with sta.at(30.6, back=-0.35):
        S.sacks(3, 4)
    with sta.at(24.8, back=-2.9):
        S.mailbox("blue")
    with lan.at(25.2, back=-2.4):
        S.cabinet()
    with mill.at(33.5, back=-0.5):
        S.pallets(3, 5)
    for s in (9.0, 22.0):
        with mill.at(s, back=-0.02):
            S.light_well(1.8, 0.85, lit=s > 10)
for t_, name in ((44.5, "sedan"),):
    with near(90):
        thing(name, -80 + U[0] * t_ + N[0] * 5.95, -14.2 + U[1] * t_ + N[1] * 5.95, 0.0, YAW - 90)
loose("bin", *st(27.0, 11.6)); loose("bin", *st(27.7, 11.55)); loose("crate", -87.6, 8.3); loose("barrel", *st(44.6, 16.2)); loose("bag", -53.6, 49.4); loose("cone", -56.0, 51.8)

sound("neon", (-85.0, -1.5, 8.0), "loop_neon", 0.7); sound("bar", (*st(6, 0.5), 2.0), "loop_bar_door", 0.9); sound("drip", (*st(16, 13), 2.0), "loop_drip", 0.6)
sound("pipe", (-92.6, 10.3, 1.0), "loop_downpipe", 0.6); sound("lamp", (*st(31, 11.2), 3.1), "loop_dying_lamp", 0.4)

shot("theatre", (-4, -13, 1.7), (-88, 0, 8), 34)
shot("harbour", (-66, -22, 1.7), (-87, 3, 7), 22)
shot("mouth", (-91.2, -4, 1.7), (-90.2, 14, 3.2), 24)
shot("alley", (*st(12, 13), 1.75), (*st(40, 13), 3), 24)
shot("back", (*st(56, 13), 1.75), (*st(20, 13), 4), 24)
shot("yard", (-74, 33.2, 1.75), (-86, 40, 3.4), 20)
shot("yard2", (-88, 39, 1.75), (-66, 44, 4.5), 20)
shot("backbar", (*st(9.5, 14.6), 1.75), (*st(8.2, 6.8), 2.6), 18)
shot("street", (-73.5, -13, 1.7), (-79, 6, 5), 20)
shot("station", (-38, 28, 1.7), (-70, 13, 6), 22)
shot("lantern", (-44, 63, 1.7), (-80, 53, 6), 22)
shot("mill", (-111, 48, 1.7), (-102, 10, 6), 22)
shot("above", (-60, -50, 75), (-72, 30, 0), 30)
B.report("gusset")
if os.environ.get("BY"):
    exec(open(os.environ["BY"]).read())
import _lamps; _lamps.night()
finish()
