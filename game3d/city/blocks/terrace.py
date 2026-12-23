"""Passage Terrace. East of Marlow Passage: the theatre's own row turns the corner here, and everything behind and beside it is this block's.
A corner bar on Bell Street, flats over shops up to Lantern Street, four small houses on the Passage, and between them all a yard with one way in."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _row_help import *  # noqa: E402,F401,F403
from _row_help import F, S, shops  # noqa: E402

b = block("terrace")
bell, lantern, passage = fronts("bell")[0], fronts("lantern")[0], fronts("passage")[0]
conc = yard_concrete()
floor([(14.9, 0), (15.6, 0), (15.6, 12.02), (14.9, 12.02)], bpy.data.materials["Paving"], G, "Lot walk")
floor([(15.6, 0), (39.8, 0), (39.8, 53.3), (14.9, 53.3), (14.9, 12.02), (15.6, 12.02)], conc, G, "Lot")

# ---------------------------------------------------------------- behind the theatre's row: roof, back, and the end that sticks out over Harbour Street
X0, X1, Y1, ROOF, TOP = 15.62, 34.40, 12.02, 12.36, 12.93
s = F.Soup("row body")
with s.turn(0, 0, G):
    infill(s, 16.36, X1, -2.28, Y1, ROOF, TOP)
    with s.turn(X1, Y1, 0, 180):                           # the back, over the yard
        plain_back(s, X1 - X0, TOP, 3, "Brick common", 3, skip=((0, 5.6), (10.9, 18.8)), doors=((8.4, "steel"),), blind=(12,), lit=0.3, first=0)
    # the end wall, 3 m of it in front of its neighbour, and its corner stones
    with s.turn(X1 + 0.05, -3.09, 0, 90):
        s.wall("Brick common", 0, 3.09, 0, TOP, [])
        s.box("Brick common", 0, 0.05, 0, 0.09, 0, 12.0, "tb")
        for k in range(20):
            w = 0.42 if k % 2 else 0.28
            s.block("Dressed stone", -0.02, w, -0.025, 0.1, 0.05 + k * 0.6, 0.05 + k * 0.6 + 0.56, 0.012, "k")
        s.box("Dressed stone", -0.36, 3.09, -0.06, 0.10, TOP, TOP + 0.08, "b")
        s.prism("Dressed stone", [(-0.02, 11.95), (-0.02, TOP), (-0.36, TOP), (-0.36, TOP - 0.35), (-0.16, TOP - 0.62)], -0.03, 0.09)
        F.downpipe(s, 2.86, 0, 12.0, 0)
    F.chimney(s, 22.0, 5.0, ROOF, 2.1, 1.5, 0.6, 5); F.chimney(s, 29.4, 8.2, ROOF, 1.8, 1.1, 0.6, 3)
    F.penthouse(s, 26.4, 3.4, ROOF, 2.6, 3.2, 2.4, "Brick common", kind="slope"); F.skylight(s, 19.0, 7.4, ROOF, 1.9, 1.2, True)
    F.vents(s, 31.6, 3.0, ROOF, 3, 1.2); F.vents(s, 20.0, 1.6, ROOF, 2, 0.9); F.aerial(s, 29.6, 8.2, ROOF + 1.9, 2.0); F.aerial(s, 24.0, 9.0, ROOF, 2.4)
s.flush("Row body")
with at(X1 + 0.05, -1.75, G, 90):
    shops.painted_wall_ad("tires", w=2.0, z=5.6)


def house(f, at_, w, d, floors, style, seed, deal_=None, **kw):
    """A building on a front, its shops in it."""
    with f.at(at_):
        e = F.building(w, d, floors, style, seed, **kw)
        if deal_:
            deal(e, deal_)
    return e


# ---------------------------------------------------------------- Bell Street, from the harbour up
OPEN, SHUT, DARK, DOWN = "open", "closed", "closed", "shuttered"
D = 11.0
bar = house(bell, 0.0, 12.0, 5.36, 4, "italianate", 31, [("bar", OPEN, dict(sign="neon", depth=0, seed=2)), ("bar", OPEN, dict(sign="letters", seed=2)), ("tailor", SHUT, dict(seed=3)), ("camera shop", DOWN, dict(seed=5))],
            corner="left", side_ground="shops", ground="shops", back=12.9, right=10.6, wall="Brick red", fire=0, oriel=0, balcony=0, lit=0.3)
wash = house(bell, 12.0, 8.0, D, 3, "stucco", 12, [("laundrette", OPEN, dict(sign="box", seed=0)), ("barber", SHUT, dict(seed=1))],
             ground="shops", left=12.9, right=True, wall="Stucco cream", balcony=0, shutters=0.7, lit=0.25)
flats = house(bell, 20.0, 10.5, D, 4, "tenement", 23, [("pawnbroker", SHUT, dict(seed=1)), ("bakery", DOWN, dict(seed=2)), ("empty shop", "empty", dict(seed=1))],
              ground="shops", left=True, right=True, wall="Brick buff", fire=True, oriel=0, lit=0.3)
row3 = house(bell, 30.5, 9.0, D, 3, "italianate", 44, [("bookshop", SHUT, dict(seed=2, awning="green folded")), ("cafe", SHUT, dict(seed=1))],
             ground="shops", left=13.9, right=13.9, wall="Brick soot", fire=0, oriel=0, balcony=0, lit=0.25)
high = house(bell, 39.5, 13.8, D, 4, "commercial", 9, [("bank branch", SHUT, dict(seed=0)), ("hardware", SHUT, dict(seed=1, sign="letters")), ("travel agent", DOWN, dict(seed=2)), ("chemist", OPEN, dict(seed=1))],
             corner="right", side_ground="shops", ground="shops", left=10.6, wall="Brick buff", trim="Limestone", lit=0.14)

# ---------------------------------------------------------------- Lantern Street, and the Passage corner
mid = house(lantern, 11.0, 7.0, 10.0, 3, "italianate", 52, [("florist", SHUT, dict(seed=1)), ("record shop", SHUT, dict(seed=2))],
            ground="shops", left=13.9, right=True, wall="Brick red", oriel=0, balcony=0, fire=0, lit=0.3)
pub = house(lantern, 18.0, 6.9, 10.0, 3, "brownstone", 17, [("bar", OPEN, dict(seed=1, sign="painted", depth=0)), None],
            corner="right", side_ground="blank", ground="shops", left=10.6, stoop=0, oriel=0, wall="Brick common", trim="Limestone", base="Limestone", lit=0.4)

# ---------------------------------------------------------------- the Passage: small houses, and the way into the yard
W = 8.6
h1 = house(passage, 10.0, 6.94, W, 3, "stucco", 61, ground="doors", left=True, right=True, wall="Stucco cream", balcony=0, porch=1.0, lit=0.35)
h2 = house(passage, 16.94, 6.8, W, 2, "italianate", 62, ground="doors", left=10.6, right=True, wall="Brick red", oriel=0, balcony=0, porch=0, fire=0, lit=0.3)
GATE = (23.74, 26.94)
h3 = house(passage, 26.94, 7.0, W, 3, "tenement", 63, ground="doors", left=True, right=True, wall="Brick buff", oriel=0, fire=0, porch=1.0, lit=0.4)
h4 = house(passage, 33.94, 7.3, W, 3, "italianate", 64, ground="doors", left=10.6, right=True, wall="Brick soot", oriel=0, balcony=0, porch=0.0, fire=0, lit=0.3)
with passage.at(0):
    g = F.Soup("way in")
    with g.turn(GATE[0], 0.55, 0):
        L = GATE[1] - GATE[0]
        open_gate(g, L - 0.36, 2.35, L / 2, 0.0, "sheet", "Corrugated", 78, True)
        g.box("Old timber", 0.0, L, -0.09, 0.09, 2.62, 2.86, "")
        g.box("Paint cream", L / 2 - 0.95, L / 2 + 0.95, -0.12, -0.09, 2.63, 2.85, "k")
    g.flush("Way in")
    with at(GATE[0] + 1.6, 0.43, 0), shops.bags("Yard name") as (bg, fine):
        shops.channel(bg, "TERRACE YARD", 0, -0.009, 2.67, 0.14, "chip:black", "black", 0.008)

with passage.at(5.3):                                      # the lamp on the corner house, and the one over the gate
    F.porch(x=0, z=3.35, out=0.46, watts=260)
with passage.at(GATE[0] - 0.55):
    F.porch(x=0, z=3.05, out=0.40, watts=200)

with passage.at(GATE[1], back=3.4), at(0, 0, 0, -90):      # round the corner of the gateway, for whoever puts the bins out
    lamp_wall(0, 3.1, 1100)

# ---------------------------------------------------------------- the yard: x 23.5..28.8, y 12..43.3
YX0, YX1 = 23.52, 28.78
q = F.Soup("yard")
with q.turn(0, 0, G):
    for i in range(3):                                     # washing lines from house to house
        y, z = (17.0, 24.5, 36.5)[i], (7.6, 5.4, 8.2)[i]
        pts = [(YX0 + (YX1 - YX0) * t, y, z - 0.22 * math.sin(math.pi * t)) for t in (0, 0.25, 0.5, 0.75, 1)]
        q.tube("Ironwork", pts, 0.006, 3)
        for j in range(4 + i % 2):
            t = 0.18 + j * 0.15
            x, zz, w, h = YX0 + (YX1 - YX0) * t, z - 0.22 * math.sin(math.pi * t), (0.55, 0.4, 0.62, 0.36, 0.5)[(i + j) % 5], (0.8, 0.55, 1.1, 0.5, 0.75)[(i * 2 + j) % 5]
            m = ("Paint cream", "Stucco cream", "Paint cream", "Paint colour")[(i + j) % 4]
            n = 5
            v = [(x + w * (a / n - 0.5), y + 0.035 * math.sin(a * 1.7 + j) * (1 - e) - 0.01, zz - h * (1 - e) - (0.03 if a in (0, n) and e == 0 else 0)) for e in (1, 0) for a in range(n + 1)]
            q.add(m, v, [(a, a + n + 1, a + n + 2, a + 1) for a in range(n)]); q.add(m, [(p_[0], p_[1] + 0.004, p_[2]) for p_ in v], [(a, a + 1, a + n + 2, a + n + 1) for a in range(n)])
q.flush("Yard lines")
for y, x, yaw, fn in ((14.2, YX1 - 0.75, -90, lambda: S.dumpster("green", False)), (18.0, YX1 - 0.48, -90, lambda: S.sacks(5, 4)), (21.6, YX0 + 0.62, 90, lambda: S.pallets(5, 2)),
                      (33.4, YX0 + 0.55, 90, lambda: S.crates(5, 3)), (41.2, YX1 - 0.8, -90, lambda: S.dumpster("blue", True)), (39.0, YX0 + 0.55, 90, lambda: S.sacks(3, 6))):
    with at(x, y, G, yaw):
        fn()
for x, y in ((27.9, 24.2), (24.3, 14.4)):
    loose("bin", x, y)
loose("crate", 24.5, 31.6); loose("chair", 27.6, 30.2)
with at(YX1, 26.0, G, -90):
    lamp_wall(0, 3.3, 900)
with at(YX0, 36.4, G, 90):
    lamp_wall(0, 3.2, 700)
with at(26.0, Y1, G, 180):
    tube_light(0, 2.65, 1.2, 190)
S.puddle_leaves([(25.4, 19.0, G), (26.8, 28.6, G), (25.0, 38.2, G)], 5)
with near(60):                                             # a gully down the middle of the yard
    box(26.1, 27.6, G - 0.012, 0.34, 0.34, 0.016, bpy.data.materials["Drain iron"], 0.004, name="Yard drain")

# ---------------------------------------------------------------- pavements
for y, back, turn_, fn in ((8.4, 2.72, 180, lambda: S.hydrant("red")), (15.9, 2.55, 180, lambda: S.newspaper_boxes(3, 5)), (26.0, 2.6, 180, lambda: S.bin_wire(0.8, 5)), (34.6, 2.2, 180, lambda: S.bike_rack(1, 8)),
                           (44.4, 2.6, 180, lambda: S.mailbox("blue"))):
    with by(bell, y, back, turn_):
        fn()
with by(bell, 28.1, 0.42):
    S.sacks(3, 7)
for x, back, fn in ((9.0, 2.6, lambda: S.bin_cast("green")), (15.6, 2.62, lambda: S.hydrant("yellow"))):
    with by(lantern, x, back, 180):
        fn()
S.puddle_leaves([(41.6, 13.0, G), (42.3, 31.8, G), (22.0, 55.2, G)], 9)

# ---------------------------------------------------------------- where to look at it from
theatre()
shot("harbour", (30, -15.5, 1.5), (31, 0, 6.0), 20)
shot("corner", (49.0, -13.0, 1.5), (36, 6, 6.0), 20)
shot("bell", (47.0, 3.0, 1.3), (39.8, 30, 7.0), 20)
shot("bellwalk", (41.6, 25.0, 1.76), (40.0, 6.0, 2.8), 20)
shot("belldown", (47.5, 58, 1.5), (38, 36, 6.5), 20)
shot("lantern", (17.0, 64.5, 1.5), (24, 53, 6.0), 18)
shot("passage", (11.4, 14.0, 1.4), (15.2, 32.0, 4.4), 20)
shot("passdown", (11.8, 56.0, 1.6), (15.2, 28, 5.0), 24)
shot("gate", (11.2, 26.0, 1.5), (18, 28.2, 2.4), 24)
shot("yard", (26.4, 41.5, 1.76), (26.0, 16.0, 4.0), 18)
shot("yard2", (24.6, 13.2, 1.76), (27.4, 36, 4.6), 18)
shot("above", (60, -14, 44), (27, 24, 4), 28)
shot("top", (6, 66, 46), (27, 26, 4), 28)
shot("roofs", (27, 26, 62), (27, 26.5, 0), 26)
bpy.context.view_layer.update()
import _lamps; _lamps.night()
close({"Neon pink": "Neon red", "Neon blue": "Neon teal", "Neon green": "Neon teal", "Neon amber": "Neon white", "Concrete": "Limestone", "Corrugated": "Zinc", "Yard bulb": "Lantern mantle", "Verdigris": "Shop paint green", "Slate": "Tar roof"})
