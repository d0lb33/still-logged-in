"""Where blender/street.py is looked at. ROW=1 lays the pieces of one row on a lamp-lit pavement:
  ROW=furniture SHOT=a,b SAVE=0 Blender -b --factory-startup -P city/blocks/_street.py        BLOCK=bellrow (the default) without ROW: what the plan puts there"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from city import *  # noqa
import city, street as S
name = os.environ.get("BLOCK", "bellrow")
b = block(name)
meta["name"] = "city/_street"
wall = mat("Stand-in brick", "large_red_bricks", 2.0, (0.10, 0.05, 0.035), (0.4, 0.9), coat=0.15, stain=0.4, stain_scale=0.4)
for f in fronts(longer=3):
    with f.at(f.length / 2):
        box(0, 0.5, 0, f.length, 1, 9, wall, 0, "Wall")
print("signals", len(meta["signals"]))


def tris(label, objs):
    r = {}
    for o in objs:
        if o.type == "MESH":
            k = int(o.get("reach", 0)); r[k] = r.get(k, 0) + S.triangles([o])
    print("TRIS", label, r)


ROWS = dict(
    a=[("hydrant", 1.3), ("bin_wire", 1.2), ("bin_cast", 1.2), ("bench", 2.4), ("bollard", 0.8), ("mailbox", 1.2), ("parking_meter", 0.8), ("newspaper_boxes", 2.2)],
    b=[("kiosk", 2.0), ("bus_stop", 1.2), ("bus_shelter", 4.6), ("clock", 1.6)],
    c=[("bike_rack", 2.6), ("cabinet", 1.8), ("drinking_fountain", 1.2), ("flagpole", 1.2), ("sign_post", 1.0)],
    d=[("statue", 2.6), ("planter", 1.8), ("cafe", 2.4), ("stall", 3.0)],
    e=[("skip", 3.6), ("dumpster", 2.6), ("pallets", 1.8), ("crates", 1.8), ("utility_pole", 1.5)],
    f=[("scaffold", 3.2), ("road_works", 4.5), ("steam_vent", 1.2), ("light_well", 2.0), ("tree_grate", 1.8)],
)
def g_chain(): return S.chain_bollards([(-1.9, 0), (1.9, 0)])
def g_quay(): return S.railing([(-2, 0), (2, 0)], "quay")
def g_area(): return S.railing([(-1.5, 0.9), (-1.5, 0), (1.5, 0), (1.5, 0.9)], "area")
def g_mixed(): return S.trench_strip(3.2) + S.puddle_leaves([(-1, -0.9), (0.2, -0.7), (1.2, 0.8), (0.3, 1.2)]) + S._turned(S.sacks(4), 0, (0.4, 1.6, 0)) + S.bollard("steel")
def g_bike(): return S.bike_rack(2, 3)
for k in ("chain", "quay", "area", "mixed", "bike"):
    setattr(S, k, globals()["g_" + k])
ROWS["g"] = [("chain", 4.2), ("quay", 4.6), ("area", 3.6), ("mixed", 3.6), ("bike", 2.4)]
if os.environ.get("ROW") == "wires":
    ends = []
    for x in (72.0, 92.0, 112.0):
        with at(x, -3.4, G, 90):
            S.utility_pole(x == 92.0)
        ends.append(S.pole_ends(x, -3.4, G, 90))
    for a, b in zip(ends, ends[1:]):
        for p, q in zip(a, b):
            tris("cable", S.cables([p, q]))
    light("area", (88, -12, 9.5), city.SODIUM, 1800, "night", 0.8, (92, -3, 7), name="Look")
    shot("wires", (80, -12, 1.6), (93, -3.4, 6.0), 26); shot("poletop", (86.5, -9.5, 3.2), (92, -3.4, 7.8), 45); shot("polefoot", (90.4, -5.6, 1.6), (92, -3.4, 1.5), 35)
GREEN = [("plane 0", 7, lambda: S.tree("plane", None, 0, wall=2.2)), ("plane 1", 7, lambda: S.tree("plane", 9.0, 1, wall=2.2)), ("lime", 6, lambda: S.tree("lime", None, 0, wall=2.2)), ("bare", 7, lambda: S.tree("bare", None, 2, wall=2.2)), ("pine", 6, lambda: S.tree("pine", None, 1, wall=2.2)),
         ("hedge", 5, lambda: S.hedge([(-2.2, 0), (2.2, 0)])), ("ivy", 4, lambda: S._turned(S.ivy((3.2, 4.5), 1), 0, (0, 2.4, 0))), ("tufts", 3, lambda: S.grass_tufts([(-1.4, 2.35), (1.4, 2.35)]) + S.shrub(1.0, 2))]
row = os.environ.get("ROW")
if row == "green":
    x = 72.0
    for n, w, f in GREEN:
        with at(x + w / 2, -2.4, G):
            tris(n, f())
        t = 9 if w >= 6 else 2.5 if n != "ivy" else 4.5; far = t * 1.05
        shot(n.replace(" ", ""), (x + w / 2 - far * 0.35, -2.4 - far, 1.6), (x + w / 2, -2.4, t * 0.52), 26)
        x += w
    for i in range(4):
        light("area", (74 + i * 11, -10, 6.5), city.SODIUM, 900, "night", 0.6, (76 + i * 11, -2, 3), name="Look")
    shot("trees", (68, -14, 1.6), (92, -2, 4.5), 24)
    shot("leafclose", (72.5, -6.5, 1.7), (75.5, -2.4, 5.0), 40)
elif row in ROWS:                                            # a row on the Harbour Street pavement, between two lamps
    total = sum(w for _, w in ROWS[row]); x = 90.5
    k = 0
    for n, w in ROWS[row]:
        with at(x + w / 2, -2.4, G):
            tris(n, getattr(S, n)())
        tall = dict(statue=4.0, kiosk=2.4, _k=0, bus_stop=3.0, bus_shelter=2.6, clock=4.2, flagpole=5, sign_post=2.5, stall=2.5, utility_pole=9, scaffold=6.5).get(n, 1.0); far = max(w * 0.9 + 1.2, tall * 1.5)
        shot(n, (x + w / 2 - far * 0.42, -2.4 - far, 1.6), (x + w / 2, -2.4, tall * 0.5), 24)
        x += w; k += 1
    for i in range(3):
        light("area", (91 + i * 5, -7.5, 5.0), kelvin(2600), 500, "night", 0.5, (92 + i * 5, -2, 0.4), name="Look")
    light("area", (100, -1, 6), (0.5, 0.75, 1.0), 300, "night", 3, (97, -4, 0), name="Look")
    shot("row", (90.5 + total / 2 - 1.5, -2.4 - total * 0.72, 1.6), (90.5 + total / 2, -2.4, 1.1), 24)
elif name == "bellrow":
    shot("lamp", (84.0, -9.2, 1.6), (87.2, -4.3, 2.2), 24)
    shot("lantern", (85.2, -6.2, 2.2), (86.5, -4.35, 3.4), 50)
    shot("corner", (66, -16.5, 1.6), (50, 0, 2.6), 26)
    shot("signal", (52, -11.5, 1.7), (55.5, -3.6, 2.6), 34)
    shot("drain", (72.0, -6.6, 1.3), (73.5, -5.2, 0), 35)
    shot("tall", (139, 13, 1.6), (134.5, 23.5, 4.6), 22)
    shot("tallhead", (137.5, 20.5, 4.6), (135.0, 23.3, 7.3), 50)
exec(os.environ.get("EXTRA", ""))
finish()
