"""Bell Street market. A steel diner on the corner, neon one sign behind the other, lanterns over the wet road; quiet offices on
Exchange Street; behind it all a service yard, in by the gate on Harbour Street and out by the alley to Lantern Street."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa: E402,F401,F403
import facade as F, shops, street as S  # noqa: E402
import _bell_kit as B  # noqa: E402
from _bell_diner import diner  # noqa: E402

b = block("bellrow")
B.own_names()
yard(bpy.data.materials["Street setts"])        # the yard is cobbled; the same floor runs on under the houses
bell, harbour, exchange, lantern = (fronts(r)[0] for r in ("bell", "harbour", "exchange", "lantern"))
ROOFS = ("chimney", "tank")                # what shows over a parapet from the street; pipes and fans would only cost

# ---------------------------------------------------------------- Bell Street, from the corner of Harbour Street up to Lantern Street
with at(56.2, 0.0):
    had = set(bpy.data.objects); diner(); B.told("diner", had)
B.house(bell, 36.3, 8.0, 12, 3, "italianate", 11, [("bar", dict(name="THE LOW TIDE", state="open", seed=0))], left=False, right=4.0, wall="Brick red", fire=0, roofs=ROOFS)
B.house(bell, 30.7, 5.6, 12, 3, "harbour", 5, [("noodle bar", dict(state="open", seed=1))], left=False, right=False, ground="shops", shutters=0)
B.house(bell, 19.1, 11.6, 12, 4, "loft", 7, [("record shop", dict(state="open", sign="neon", seed=2)), ("laundrette", dict(state="open", sign="box", seed=2))], left=7.3, right=10.0, fire=True, roofs=ROOFS)
B.house(bell, 12.5, 6.6, 12, 2, "stucco", 4, [("pawnbroker", dict(state="closed", sign="painted", seed=2))], left=False, right=False, wall="Stucco red", balcony=0, roofs=ROOFS)
B.corner(lantern, 64.6, 10.0, 12.5, 3, "loft", 3, [("corner grocery", dict(state="shuttered", seed=1))],
         [("corner grocery", dict(name="BELL STREET GREENS", state="closed", seed=2, awning="green")), ("fishmonger", dict(state="shuttered", seed=1, awning="navy"))], cut=2.4, depth=12, wall="Brick buff", ends=(False, False), fire=0, roofs=ROOFS)

# ---------------------------------------------------------------- Harbour Street, west to east
B.house(harbour, 15.0, 8.4, 12, 4, "tenement", 6, [("liquor store", dict(state="open", sign="box", seed=1))], left=4.0, right=7.3, fire=0, roofs=ROOFS)
B.house(harbour, 23.4, 8.0, 12, 2, "deco", 2, [("empty shop", dict(name="TIDY & SONS", state="empty", seed=1))], left=False, right=True, backs=True, wall="Stucco blue", roofs=ROOFS)
B.house(harbour, 35.8, 12.2, 12, 4, "commercial", 3, [("travel agent", dict(state="open", seed=1)), ("hardware", dict(state="shuttered", seed=0))], left=True, right=10.6, low=-1, roofs=ROOFS)
B.house(harbour, 48.0, 9.4, 12, 3, "mill", 9, [("laundrette", dict(name="HARBOUR LINEN", state="shuttered", seed=1)), ("locksmith", dict(state="closed", seed=1))], left=False, right=False, wall="Brick soot", roofs=ROOFS)
B.corner(harbour, 57.4, 17.2, 15.0, 5, "office60", 6, cut=2.4, depth=12, ends=(10.6, 13.9), lit=0.08, ground="doors", side_ground="doors", roofs=ROOFS)

# ---------------------------------------------------------------- Exchange Street, south to north
B.house(exchange, 15.0, 10.5, 12, 4, "deco", 8, [], left=False, right=False, ground="doors", wall="Limestone", spandrel="Limestone", roofs=ROOFS)
B.house(exchange, 25.5, 12.0, 12, 3, "loft", 12, [], left=False, right=False, ground="arches", wall="Brick red", fire=0, roofs=ROOFS)
B.corner(exchange, 37.5, 15.5, 12.5, 3, "deco", 5, [],
         [("bookshop", dict(state="shuttered", seed=1)), ("fishmonger", dict(name="COLD CUTS", state="closed", seed=3))], cut=2.4, depth=12, ends=(False, 10.6), ground="doors", side_ground="shops", roofs=ROOFS)

# ---------------------------------------------------------------- Lantern Street, east to west
B.house(lantern, 12.5, 8.5, 12, 3, "stucco", 9, [("florist", dict(state="shuttered", seed=1))], left=False, right=False, wall="Stucco blue", balcony=0, shutters=0.4, roofs=ROOFS)
B.house(lantern, 21.0, 8.0, 12, 3, "italianate", 14, [("locksmith", dict(state="open", seed=0, sign="neon"))], left=False, right=True, backs=True, wall="Brick buff", fire=0, roofs=ROOFS)
B.house(lantern, 31.6, 12.4, 12, 3, "mill", 4, [("noodle bar", dict(name="THE EARLY LOAF", state="closed", seed=0)), ("hardware", dict(state="shuttered", seed=3))], left=True, right=7.3, low=-1, roofs=ROOFS)
B.house(lantern, 44.0, 9.5, 12, 2, "commercial", 8, [("fishmonger", dict(state="open", seed=0)), ("travel agent", dict(state="shuttered", seed=1))], left=False, right=False, low=-1, spandrel="Limestone", cornice="Limestone", roofs=ROOFS)
B.house(lantern, 53.5, 11.1, 12, 3, "deco", 5, [("camera shop", dict(state="shuttered", seed=1)), ("empty shop", dict(name="BUTTONS", state="empty", seed=0))], left=7.3, right=False, spandrel="Limestone", roofs=ROOFS)

# ---------------------------------------------------------------- the yard and what stands round it
B.wing(68.2, 84.0, 12.0, 41.3, 4.6, 1, "Brick common", "e", 3, {"e": [(2.6, 5.6, 0, 3.0, "door:loading"), (7.6, 9.8, 1.5, 2.8, "lit"), (12.2, 13.2, 0, 2.2, "door:steel"), (15.6, 19.0, 0, 3.1, "door:roller"), (21.6, 23.8, 1.5, 2.8, "win")]})
B.wing(68.2, 71.2, 9.0, 12.0, 4.6, 2, "Brick common", "", 0)
B.wing(104.0, 118.8, 12.0, 41.3, 5.4, 3, "Brick soot", "w", 3, {"w": [(2.0, 4.2, 2.2, 3.6, "win"), (6.4, 7.4, 0, 2.2, "door:steel"), (10.2, 12.4, 2.2, 3.6, "lit"), (15.0, 18.2, 0, 3.2, "door:roller"), (22.6, 24.8, 2.2, 3.6, "win")]})

# ---------------------------------------------------------------- signs over the pavement, one behind the other
def on(front, s, z=0.0):
    return front.at(s, G + z)


with on(bell, 44.05): shops.hotel_sign("BAR", 0.60, z=4.5, color="red")
with on(bell, 36.45): shops.hotel_sign("ROOMS", 0.46, z=5.2, color="amber", dead=(1,))
with on(bell, 33.9): shops.lanterns(4, 2.7, 2.72)
with on(bell, 30.9): shops.neon_sign("bowl", 0.95, 4.55)
with on(bell, 25.0): shops.hotel_sign("WASH", 0.55, z=4.45, color="teal")
with on(bell, 19.3): shops.box_sign("RECORDS", 1.2, 0.42, 3.0, "warm", "red", hang=True)
with on(bell, 12.75): shops.hotel_sign("PAWN", 0.42, z=4.3, color="pink", dead=(3,))
with on(harbour, 23.2): shops.hotel_sign("HOTEL", 0.52, z=4.9, color="red", tag="box.rooms")
with on(harbour, 47.8): shops.clock_sign(z=3.5)
with on(lantern, 53.3): shops.blade_sign("FISH", z=2.95, shape="oval", paint="navy", lit=True)
with on(lantern, 29.0 - 0.2): shops.blade_sign("COATS", z=3.0, paint="oxblood")

B.string((56.2, 38.55, 6.8), (39.8, 39.15, 6.6), 7, seed=1)
B.string((56.09, 30.3, 6.6), (39.8, 30.0, 6.6), 8, seed=2)
B.string((56.19, 19.0, 6.6), (39.8, 19.5, 6.6), 7, seed=3)
B.string((56.2, 11.25, 6.6), (39.8, 11.65, 6.6), 8, seed=4)

# ---------------------------------------------------------------- on the pavements
with near(70):
    for i, s_ in enumerate((5.3, 9.9)):                                    # the greengrocers' stalls, sheeted till the morning
        with bell.at(s_, back=-0.86): S.stall("green" if i else "canvas", i)
    with bell.at(3.35, back=-0.40): S.crates(5, 2)
    with bell.at(12.9, back=-0.42): S.sacks(3, 1)
    with bell.at(15.4, back=-2.85): S.hydrant()
    with bell.at(36.0, back=-2.85): S.bin_cast("green")
    with bell.at(4.6, back=-2.75): S.bus_stop()
    with harbour.at(16.2, back=-3.9): S.mailbox("blue")
    with harbour.at(4.6, back=-4.0): S.bus_stop()
    with harbour.at(41.0, back=-3.7): S.bin_cast("black")
    with exchange.at(3.8, back=-2.75): S.bus_stop()
    with exchange.at(31.0, back=-0.42): S.cabinet(1.25, "grey")
    with lantern.at(4.8, back=-2.75): S.bus_stop()
    with lantern.at(37.8, back=-0.5): S.crates(4, 5)

# ---------------------------------------------------------------- in the yard
with near(60):
    with at(85.0, 28.8, G, 90): S.dumpster("green", 0.7)
    with at(85.0, 31.3, G, 93): S.dumpster("blue", 0.2)
    with at(85.0, 19.6, G, 90): S.pallets(4, 3)
    with at(102.9, 34.2, G, -90): S.crates(5, 7)
    with at(103.2, 21.2, G, -90): S.sacks(4, 6)
    with at(101.9, 26.0, G, 90): S.steam_vent()
with near(80), at(93.4, 41.3, G): F.fire_escape(0.0, F.GROUND + F.STOREY, 2, 4.4, F.STOREY, 1.05, "Ironwork", True)
B.tube_light(84.0, 16.1, G + 3.35, 90, 1.5, 1300)
B.tube_light(104.0, 24.7, G + 3.5, -90, 1.2, 1000)
B.tube_light(99.0, 41.3, G + 3.4, 0, 0.9, 700)
with harbour.at(33.6, back=0.35): F.gate(4.2, 2.9, kind="iron", open_=62)
with lantern.at(30.3, back=0.35): F.gate(2.3, 2.4, kind="iron", open_=78)

shot("bell_s", (47.0, -9.0, 1.4), (55.0, 16.0, 4.6), 24)
shot("corner", (44.0, -11.0, 1.6), (62.0, 6.0, 3.4), 24)
shot("bell_n", (49.5, 57.0, 1.4), (53.5, 25.0, 3.8), 24)
shot("pave", (54.0, 27.0, 1.76), (56.0, 8.0, 3.2), 22)
shot("inside", (58.6, 1.2, 1.76), (68.0, 4.6, 1.5), 20)
shot("harbour", (72.0, -13.0, 1.4), (100.0, 1.0, 5.0), 22)
shot("exchange", (143.0, -8.0, 1.4), (131.0, 26.0, 6.0), 22)
shot("lantern", (128.0, 62.5, 1.4), (92.0, 53.0, 4.6), 22)
shot("yard", (91.0, 9.0, 1.76), (93.0, 34.0, 3.2), 20)
shot("yard2", (100.5, 43.0, 1.76), (88.0, 18.0, 2.6), 20)
shot("mid", (45.5, 45.0, 1.4), (55.5, 30.0, 4.4), 20)
shot("front", (43.0, 24.0, 1.76), (56.2, 25.0, 4.0), 18)
shot("stalls", (52.9, 40.5, 1.76), (56.6, 47.5, 1.5), 22)
shot("alley", (99.0, 57.5, 1.76), (98.6, 30.0, 2.2), 24)
shot("gate", (89.6, -6.5, 1.5), (90.6, 20.0, 2.4), 26)
shot("exch2", (136.5, 47.0, 1.4), (130.0, 12.0, 4.2), 22)
shot("over", (93.0, -30.0, 62.0), (93.0, 25.0, 0.0), 32)
shot("overn", (93.0, 110.0, 62.0), (93.0, 27.0, 0.0), 32)
B.flat_iron()
B.far_off()
B.forty()
B.lofty()
B.lofty(11.0, 61.0)
B.crevices()
B.whole(B.WALLS + ("Diner", "Wing", "Roof sign"))
B.held([(56.2, 38.55, 6.8, 1), (56.2, 30.3, 6.6, 1), (56.2, 19.0, 6.6, 1), (56.2, 11.25, 6.6, 1)])
B.report()
if "WHO" in __import__('os').environ:
    from collections import Counter
    c = Counter(); q = Counter()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH': c[(o.data.name, o.get('reach', 0))] += B.tris([o]); q[(o.data.name, o.get('reach', 0))] += 1
    for k, v in c.most_common(70): print('WHO', k, q[k], v)
import _lamps; _lamps.night()
finish()
