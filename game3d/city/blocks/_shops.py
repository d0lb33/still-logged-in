"""A plain wall with bays, for looking at the shop kit. Never saved over a real block.
  SAVE=0 SET=a SHOT=road,left RES=1400 SAMPLES=48 Blender -b --factory-startup -P city/blocks/_shops.py"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from city import *  # noqa: E402,F401,F403
import city  # noqa: E402
import shops  # noqa: E402

os.environ["SAVE"] = "0"
block("bellrow")
meta["name"] = "city/_shops"
brick = mat("Test brick", "factory_brick", 2.4, (0.13, 0.062, 0.042), (0.35, 0.9), dirt=0.4, stain=0.4)
f = fronts("bell")[0] if fronts("bell") else max(fronts(), key=lambda q: q.length)
print("front", f.road, f.length, f.yaw)
SETS = dict(
    a=[(5.0, "diner", dict(state="open", sign="neon")), (3.4, "bookshop", dict(state="closed", awning="green")), (4.6, "liquor store", dict(state="open", sign="box")), (3.0, "tailor", dict(state="shuttered")), (4.4, "florist", dict(state="open", awning="red")), (3.6, "pawnbroker", dict(state="closed"))],
    b=[(5.4, "bar", dict(state="open")), (4.2, "laundrette", dict(state="open", sign="box")), (3.6, "noodle bar", dict(state="open", sign="painted")), (3.6, "empty shop", dict(state="empty")), (4.6, "record shop", dict(state="open", sign="neon")), (4.0, "bookshop", dict(state="open", seed=1))],
    c=[(4.6, "chemist", dict(state="open")), (3.6, "locksmith", dict(state="closed", sign="neon")), (4.4, "corner grocery", dict(state="open", awning="green")), (4.4, "bank branch", dict(state="closed", sign="letters")), (3.4, "barber", dict(state="open")), (4.0, "travel agent", dict(state="closed"))],
    d=[(4.4, "bakery", dict(state="closed", awning="navy torn")), (3.8, "cafe", dict(state="open", seed=1)), (4.4, "hardware", dict(state="closed")), (4.0, "fishmonger", dict(state="open")), (3.8, "camera shop", dict(state="open", sign="letters")), (3.6, "tailor", dict(state="open"))],
    e=[(2.4, "locksmith", dict(state="open", seed=0)), (7.0, "hardware", dict(state="shuttered", seed=0)), (3.0, "empty shop", dict(state="empty", seed=1)), (5.2, "corner grocery", dict(state="shuttered", seed=1, sign="box", awning="orange")), (6.4, "diner", dict(state="open", seed=1, sign="letters")), (4.0, "bookshop", dict(state="shuttered", seed=2, sign="letters"))])
which = os.environ.get("SET", "a")
s, P, H = 4.0, 0.7, 9.0
spots, n0 = [], 0
for i, (w, kind, kw) in enumerate(SETS[which]):
    before = set(bpy.data.objects)
    with f.at(s + P + w / 2):
        kw.setdefault("seed", i)
        shops.shopfront(w, kind, **kw)
    C.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    t = lambda q: sum(len(p.vertices) - 2 for o in q for p in o.data.polygons)
    print("SHOP", kind, w, kw.get("state"), "shell", t([o for o in new if "reach" not in o]), "fine", t([o for o in new if "reach" in o]), len(new), "objects", flush=True)
    with f.at(s + P / 2):
        box(0, 0.15, 0, P, 0.30, 3.75, brick, 0)
    spots.append((s + P + w / 2, w))
    s += P + w
with f.at(s + P / 2):
    box(0, 0.15, 0, P, 0.30, 3.75, brick, 0)
with f.at((4 + s + P) / 2):
    box(0, 0.15, 3.75, s + P - 4, 0.30, H - 3.75, brick, 0)
    box(0, 4.4, 0, s + P - 4, 0.2, H, brick, 0)
with f.at(4 + (s - 4) / 2):
    box(0, 2.3, 3.75, s + P - 4, 4.0, 0.1, brick, 0)
if which == "a":
    with f.at(4.35): shops.blade_sign("BOOKS", paint="green")
    with f.at(9.9): shops.hotel_sign("HOTEL", dead=(3,), tag="box.rooms")
    with f.at(14.2): shops.box_sign("LIQUOR", 1.3, 0.55, 2.75, "warm", "red", hang=True)
    with f.at(18.5): shops.painted_wall_ad("soap", 4.0, 5.0)
    with f.at(26): shops.neon_sign("moon", 1.0, 4.6)
elif which == "b":
    with f.at(4.35): shops.neon_sign("BAR", 0.5, 4.3, "red", dead=(1,))
    with f.at(15.4): shops.lanterns(5, 3.4, 2.75)
    with f.at(19.6): shops.flyposter_patch(0.68, 2.2, 0.3)
    with f.at(26): shops.painted_wall_ad("tires", 4.6, 4.8)
elif which == "c":
    with f.at(4.35): shops.pharmacy_cross()
    with f.at(18.6): shops.clock_sign()
    with f.at(13.8): shops.theatre_poster("freight", 0.5, 1.1)
    with f.at(23.4): shops.neon_sign("ROOMS/BY NIGHT", 0.45, 4.6, "teal")
elif which == "e":
    with f.at(4.35), at(0, -2.6, 0.0): shops.parking_sign("parking")
    with f.at(7.45): shops.parking_sign("deliveries", post=False)
    with f.at(12), at(0, 0, 0.6): shops.lot_sign(z=4.0)
    with f.at(19): shops.painted_wall_ad("coal", 3.6, 4.6)
    with f.at(24): shops.painted_wall_ad("soap", 4.0, 4.6)
    with f.at(15.1): shops.poster_board(["pier"], 0.6, 1.1)
    with f.at(19.0), at(0, -1.2, 0): shops.menu_board("chalk0", 0.6, stand=True)
    with f.at(33.2), at(0, 0, 0): shops.pharmacy_cross()
else:
    with f.at(13.4): shops.blade_sign("FISH", z=2.9, shape="oval", paint="navy", lit=True)
    with f.at(8.9): shops.menu_board("chalk1", 0.5, 1.2)
    with f.at(18), at(0, 0.6, H): shops.roof_sign("HARBOUR", 1.3, "amber", dead=(4,))


def world(s_, y, z):
    """A point in the front's own frame."""
    d = (f.b - f.a).normalized(); x0, y0 = f.point(s_)
    return (x0 - d.y * y, y0 + d.x * y, G + z)


mid = (4 + s + P) / 2
for i, (c, z, d, side) in enumerate(dict(a=[(4.35, 3.2, 2.6, 2.2), (9.9, 5.6, 5.0, 4.0), (26, 5.1, 3.0, 0.4), (14.2, 3.0, 2.2, 1.6)], b=[(4.35, 4.5, 2.6, 0.5), (15.4, 2.7, 1.6, 0.6), (19.6, 1.3, 1.8, 0.3), (26, 6.2, 6.0, 0.5)],
                                         c=[(4.35, 3.4, 2.4, 1.8), (18.6, 3.8, 2.4, 1.8), (13.8, 1.7, 1.6, 0.2), (23.2, 1.9, 1.4, 0.5)], d=[(13.4, 3.2, 2.2, 1.8), (8.9, 1.5, 1.6, 0.4), (18, 10.6, 7.0, 1.5), (6, 2.6, 2.4, 0.0)],
                                         e=[(4.35, 1.9, 4.4, 0.5), (12, 5.0, 5.0, 0.5), (19, 1.0, 3.4, 1.4), (15.1, 1.7, 1.6, 0.3)])[which]):
    shot(f"s{i}", world(c + side, -d, max(1.5, z - 1.2)), world(c, -0.4 if side > 1 else 0, z), 26, res=(4, 3))
shot("road", world(mid, -13.5, 1.5), world(mid, 0, 3.0), 24, res=(21, 9))
shot("left", world(5.5, -4.2, 1.6), world(14, 0, 2.1), 24)
shot("right", world(s - 4, -4.2, 1.6), world(s - 13, 0, 2.1), 24)
for i, (c, w) in enumerate(spots):
    shot(f"u{i}", world(c - 1, -7.5, 1.6), world(c, 0, 5.4), 24, res=(4, 3))
    shot(f"f{i}", world(c, -4.6, 1.6), world(c, 0, 1.95), 26, res=(4, 3))
    shot(f"n{i}", world(c - w * 0.2, -0.75, 1.55), world(c + 0.1, 0.35, 1.45), 24, res=(4, 3))
    shot(f"d{i}", world(c + w * 0.35, -1.1, 1.5), world(c - w * 0.25, 0.4, 1.35), 24, res=(4, 3))
if which == "c":
    shot("cross", world(6.0, -1.9, 2.6), world(4.35, -0.5, 3.4), 40, res=(4, 3))
finish()
