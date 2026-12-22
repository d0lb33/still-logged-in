"""The block of the Lantern Arcade: the covered walk from Bell Street to Exchange Street, a department store on the corner of Bell and
Lantern Street, a bank on Exchange Street, and flats over shops all round."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city import *  # noqa: E402,F401,F403
import facade as F, shops, street as S  # noqa: E402
import _bell_kit as B, _bell_arcade as A  # noqa: E402

b = block("arcade")
B.own_names()
yard(bpy.data.materials["Street setts"])
bell, lantern, exchange, park, station = (fronts(r)[0] for r in ("bell", "lantern", "exchange", "park", "station"))
ROOFS = ("chimney", "tank")

# ---------------------------------------------------------------- the arcade
had = set(bpy.data.objects)
with bell.at(121.643 - A.Y): A.front(0)
with exchange.at(A.Y - 70.7): A.front(1)
B.told("two fronts", had); had = set(bpy.data.objects)
A.inside()
B.told("arcade inside", had)

# ---------------------------------------------------------------- Station Road and Bell Street, north to south
B.corner(station, 12.0, 12.49, 12.0, 3, "loft", 7, [("bar", dict(name="THE LAST TRAM", state="shuttered", seed=2)), ("travel agent", dict(name="STATION TOURS", state="open", seed=1))],
         [("locksmith", dict(state="open", sign="neon", seed=0)), ("tailor", dict(state="shuttered", seed=2))], angle=138.2, cut=2.4, depth=11, wall="Brick red", ends=(False, False), fire=0, roofs=ROOFS)
B.house(bell, 12.0, 12.14, 12, 3, "loft", 9, [("bookshop", dict(state="open", seed=1)), ("camera shop", dict(state="shuttered", seed=0, awning="navy"))], left=False, right=False, wall="Brick buff", fire=0, roofs=ROOFS)
B.corner(bell, 37.14, 13.8, 13.0, 4, "deco", 2, [("hardware", dict(name="MERRIDEW", state="open", sign="letters", seed=0)), ("travel agent", dict(name="MERRIDEW", state="open", sign="letters", seed=1))],
         [("travel agent", dict(name="MERRIDEW", state="closed", sign="letters", seed=2)), ("travel agent", dict(name="MERRIDEW", state="shuttered", sign="letters", seed=2))], cut=3.0, round_=True, depth=12, wall="Limestone", spandrel="Limestone", ends=(False, 7.3), lit=0.12, roofs=ROOFS)

# ---------------------------------------------------------------- Lantern Street, west to east
B.house(lantern, 13.0, 12.0, 12, 3, "mill", 6, [("record shop", dict(name="SECOND SPIN", state="closed", seed=1)), ("laundrette", dict(name="STEAM & PRESS", state="shuttered", seed=0))], left=False, right=False, wall="Brick red", roofs=ROOFS)
B.house(lantern, 25.0, 9.0, 12, 4, "tenement", 3, [("corner grocery", dict(state="shuttered", seed=0, awning="green")), ("empty shop", dict(name="", state="empty", seed=0))], left=10.6, right=10.6, fire=0, roofs=ROOFS)
B.house(lantern, 34.0, 11.0, 12, 3, "deco", 8, [("pawnbroker", dict(name="LANTERN LOANS", state="shuttered", seed=1)), ("fishmonger", dict(name="THE CORNER FRY", state="open", seed=2, sign="neon"))], left=False, right=False, wall="Stucco blue", roofs=ROOFS)
B.house(lantern, 45.0, 15.6, 12, 4, "office60", 4, [], left=10.6, right=10.6, ground="doors", roofs=ROOFS)
B.corner(lantern, 60.6, 14.0, 13.8, 3, "loft", 11, [("hardware", dict(state="shuttered", seed=1)), ("empty shop", dict(name="", state="empty", seed=2))], [("travel agent", dict(state="shuttered", seed=2)), None], cut=2.4, depth=12, wall="Brick soot", ends=(False, False), fire=0, roofs=ROOFS)

# ---------------------------------------------------------------- Exchange Street, south to north
B.house(exchange, 26.8, 13.2, 12, 4, "commercial", 6, [], left=False, right=False, ground="doors", roofs=ROOFS)
B.house(exchange, 40.0, 13.2, 12, 3, "mill", 8, [], left=10.6, right=False, ground="doors", wall="Brick buff", roofs=ROOFS)
B.corner(exchange, 53.2, 16.0, 14.0, 3, "commercial", 9, [("bank branch", dict(state="shuttered", sign="letters", seed=0)), ("empty shop", dict(name="", state="empty", seed=1))],
         [("bank branch", dict(state="shuttered", sign="letters", seed=0)), None], cut=2.8, depth=12, ends=(10.6, False), fire=0, roofs=ROOFS)

# ---------------------------------------------------------------- Park Street, east to west
B.house(park, 14.0, 10.0, 12, 3, "brownstone", 5, [], left=False, right=False, ground="doors", roofs=ROOFS)
B.house(park, 24.0, 12.0, 12, 3, "loft", 13, [], left=10.6, right=10.6, ground="doors", wall="Brick red", fire=0, roofs=ROOFS)
B.house(park, 36.0, 10.0, 12, 3, "brownstone", 7, [], left=False, right=False, ground="doors", roofs=ROOFS)
B.corner(park, 46.0, 12.28, 12.0, 3, "deco", 3, [("florist", dict(state="shuttered", seed=2)), ("travel agent", dict(name="NIGHT MAIL", state="open", seed=0))], [("barber", dict(state="shuttered", seed=1)), None], angle=131.8, cut=2.4, depth=11, wall="Stucco red", ends=(False, False), roofs=ROOFS)

# ---------------------------------------------------------------- what fills the middle: nobody can walk in, it is seen from the hill
B.wing(69.5, 93.0, 97.6, 128.0, 4.8, 21, "Brick buff", "", 3)
B.wing(93.0, 118.8, 97.6, 128.0, 6.0, 22, "Brick buff", "w", 3)
B.wing(69.5, 118.8, 82.6, 84.5, 4.2, 23, "Brick buff", "", 0)

# ---------------------------------------------------------------- signs, strings, pavements
B.string((56.2, 76.2, 6.6), (39.8, 76.0, 6.6), 7, seed=5)
B.string((56.07, 84.7, 6.6), (39.8, 84.0, 6.6), 8, seed=6)
with bell.at(12.3): shops.hotel_sign("BOOKS", 0.42, z=4.5, color="teal")
with bell.at(43.9): shops.hotel_sign("STORE", 0.55, z=5.0, color="pink")
with lantern.at(33.8): shops.hotel_sign("FRY", 0.5, z=4.6, color="amber")
with lantern.at(24.8): shops.blade_sign("DISCS", z=3.0, shape="round", paint="oxblood")
with park.at(23.8): shops.clock_sign(z=3.5)
with near(70):
    with bell.at(12.0, back=-2.75): S.bus_stop()
    with bell.at(22.6, back=-2.82): S.bin_cast("green")
    with bell.at(39.6, back=-2.82): S.mailbox("blue")
    with lantern.at(4.6, back=-2.75): S.bus_stop()
    with exchange.at(5.2, back=-2.75): S.bus_stop()
    with park.at(20.0, back=-2.85): S.bin_cast("black")

shot("front", (47.5, 91.5, 1.5), (56.2, 91.0, 6.2), 16)
shot("street", (49.0, 108.0, 1.4), (55.5, 86.0, 4.6), 22)
shot("walk", (58.0, 90.2, 1.76), (80.0, 91.2, 2.8), 20)
shot("mid", (88.0, 89.4, 1.76), (98.0, 91.8, 3.0), 18)
shot("shops", (81.0, 90.0, 1.76), (84.2, 93.4, 1.9), 20)
shot("exch", (142.5, 82.0, 1.4), (130.8, 93.0, 5.6), 20)
shot("store", (48.0, 62.0, 1.5), (58.0, 76.0, 5.4), 20)
shot("lantern", (90.0, 61.5, 1.4), (112.0, 71.0, 4.6), 22)
shot("park", (118.0, 151.0, 1.4), (96.0, 139.0, 5.2), 22)
shot("station", (58.0, 138.0, 1.4), (66.0, 128.0, 4.6), 20)
shot("over", (93.0, 48.0, 58.0), (93.0, 100.0, 0.0), 30)
B.thin_out(("Street signal head", "Street hydrant", "Street sacks"), 0.55)
B.flat_iron()
B.far_off()
B.forty()
B.lofty()
B.lofty(9.0, 61.0)
B.crevices()
B.whole(B.WALLS + ("Arcade", "Wing"))
B.held([(56.2, y, 6.6, 1) for y in (76.2, 84.7)])
B.report()
import _lamps; _lamps.night()
finish()
