"""A street of every kind of building in blender/facade.py, for looking at. Never part of the game.

  SAVE=0 SHOT=road,pavement RES=1600 SAMPLES=64 Blender -b --factory-startup -P city/blocks/_facades.py
  ROW=2 shows the second half of the styles. PLAIN=1 leaves the fine work out, as the game draws it far off."""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from city import *  # noqa: E402,F401,F403
import facade as F  # noqa: E402
import street  # noqa: E402
try:
    import shops  # noqa: E402
except Exception as e:
    print("no shops today:", e)
    shops = None


def fill(w, i):
    """A shop in a bay; a plain lit room when the shop kit is in pieces."""
    if shops and os.environ.get("SHOPS", "1") == "1":
        try:
            shops.shopfront(w, list(shops.KINDS)[i % len(shops.KINDS)], state=("open", "open", "closed", "shuttered")[i % 4], seed=i)
            return
        except Exception as e:
            print("shop", i, repr(e))
    room_pane(0, 0.9, 0.0, w, 3.75, "shop", None, 1.0, w, 0.0)
    panel(0, 0.25, 0.5, w, 3.2, F.M("Window glass"))
    box(0, 0.25, 0.0, w, 0.06, 0.5, F.M("Paint dark"), bevel=0)

t0 = time.time()
block("bellrow")
meta["name"] = "city/_facades"
ROW = os.environ.get("ROW", "1")
f = fronts("bell")[0] if ROW == "1" else fronts("exchange")[0]
rows = {
    "1": [("italianate", 7.4, 4, {}), ("loft", 12.4, 5, {}), ("stucco", 7.2, 4, dict(ground="doors")), ("tenement", 8.2, 5, {}), ("commercial", 12.2, 6, {})],
    "2": [("harbour", 5.6, 3, {}), ("brownstone", 6.4, 4, {}), ("brownstone", 6.2, 4, dict(roof="mansard", wall="Limestone", trim="Limestone")), ("mill", 9.4, 4, dict(ground="arches")), ("office60", 15.4, 5, {}), ("shed", 9.0, 2, {})],
}.get(ROW, [])
if ROW == "3":                                             # corners, a flatiron, a crescent, a yard
    def put_shops(b):
        for i, e in enumerate(b["sides"]):
            for k, (x0, x1) in enumerate(e["bays"]):
                with at(e["x"], e["y"], 0, e["yaw"]):
                    with at((x0 + x1) / 2, 0, 0):
                        fill(x1 - x0, i * 3 + k * 4)
    box(93, 27, 0.02, 75, 53, 0.14, bpy.data.materials["Paving"], bevel=0, name="Yard")
    for n, (x, y, fn) in enumerate((
            (60, 8, lambda: F.corner_building(13, 12, 90, 5, "deco", 2, cut=3.0, round_=True)),
            (82, 8, lambda: F.corner_building(18, 18, 48, 6, "commercial", 4, cut=2.4, ground="shops")),
            (110, 8, lambda: F.corner_building(12, 13, 90, 4, "italianate", 5, cut=2.2, wall="Brick buff", cornice="Verdigris")),
            (62, 36, lambda: F.curved_building([(0, 0), (6.5, 1.6), (12.6, 4.4), (18.2, 8.2)], 10, 4, "stucco", 3, wall=["Stucco cream", "Stucco red", "Stucco blue"])),
            (88, 36, lambda: F.building(8, 9, 3, "tenement", 8, "shops", corner="right", side_ground="doors", roof="ridge", wall="Stucco red")))):
        F.COUNT.clear()
        t = time.time()
        with at(x, y):
            b = fn()
            for q in b if isinstance(b, list) else [b]:
                put_shops(q)
        print("PIECE", n, F.COUNT, f"{time.time() - t:.1f} s", flush=True)
    with at(100, 40):
        F.wall_strip(12, 2.6, gaps=[(4, 7.2)], glass_=True, seed=2)
        with at(5.6, 0, 0):
            F.gate(3.2, 2.5, kind="iron", open_=12)
        with at(1, 3, 0):
            F.shed(3.4, 2.6, seed=1)
    with at(114, 40):
        F.wall_strip(12, 2.2, m="Brick soot", gaps=[(3, 6.2), (8, 11)], seed=3)
        with at(4.6, 0, 0):
            F.gate(3.2, 2.2, kind="timber")
        with at(9.5, 0, 0):
            F.gate(3.0, 2.2, kind="mesh")
    for x, y in ((58, 4), (74, 4.5), (79, 16), (97, 4), (108, 4), (124, 6), (126, 18), (68, 32), (80, 36), (92, 31), (104, 35), (118, 35), (72, 4)):
        with at(x, y):
            street.lamp("old")
        light("point", (x, y, G + 3.45), LANTERN, 1900, "night", 0.06, name="Lantern")
for l in PLAN["lamps"]:                                    # the lamps over the road, which belong to the neighbours
    x, y, z = l["at"]
    if not inside((x, y), BLOCK["poly"]) and BLOCK["box"][0] - 25 < x < BLOCK["box"][2] + 25 and BLOCK["box"][1] - 5 < y < BLOCK["box"][3] + 5:
        lamp_light(l["kind"], x, y, z, l["yaw"])
for i in range(4):                                       # and enough lanterns to judge every front by
    with f.at(5 + i * 14.5):
        with at(0, -2.75, 0):
            street.lamp("old")
        light("point", (0, -2.75, 3.45), LANTERN, 1900, "night", 0.06, name="Lantern")
only = os.environ.get("ONLY")
s, prev = 0.0, None
for i, (style, w, n, kw) in enumerate(rows):
    nxt = rows[i + 1] if i + 1 < len(rows) else None
    if not only or style in only.split(","):
        h = lambda q: 4 + 3.3 * (q[2] - 1)
        side = lambda q: True if q is None or only else (h(q) if h(q) < h((0, 0, n)) else False)
        F.COUNT.clear()
        t = time.time()
        with f.at(s):
            r = F.building(w, 11.0, n, style, i + 3, left=side(prev), right=side(nxt), **kw)
        shell, fine = F.COUNT.get(0, 0), sum(v for k, v in F.COUNT.items() if k)
        print(f"BUILDING {style:12} {w} m {n} floors: shell {shell}, fine {fine}, {time.time() - t:.1f} s, bays {r['bays']}, doors {r['doors']}, top {r['top']}", flush=True)
        for k, (a, b) in enumerate(r["bays"]):
            with f.at(s):
                with at((a + b) / 2, 0, 0):
                    fill(b - a, i * 5 + k * 3 + int(ROW))
    prev = (style, w, n)
    s += w
if os.environ.get("PLAIN"):
    for o in list(bpy.data.objects):
        if "reach" in o:
            bpy.data.objects.remove(o)


def P(s, out, z):
    """A place in front of the row: s along it, out from the wall."""
    x, y = f.point(min(max(s, 0), f.length))
    d = (f.b - f.a).normalized()
    if s > f.length:
        x, y = x + d.x * (s - f.length), y + d.y * (s - f.length)
    if s < 0:
        x, y = x + d.x * s, y + d.y * s
    return x + d.y * out, y - d.x * out, z


L = s or 40
shot("road", P(-6, 12.5, 1.5), P(20, 0, 7.5), 22)
shot("road2", P(L + 5, 12.0, 1.5), P(L - 24, 0, 8), 22)
shot("front", P(L / 2, 34, 9), P(L / 2, 0, 8.5), 28, res=(21, 9))
shot("pavement", P(-1, 2.2, 1.76), P(14, 0.6, 4.4), 22)
shot("pavement2", P(L * 0.55, 2.6, 1.76), P(L * 0.55 + 12, 0.2, 4.6), 22)
shot("above", P(-14, 26, 42), P(L * 0.5, -5, 12), 32)
shot("back", P(L + 4, -34, 14), P(L * 0.5, -10, 7), 26)
shot("window", P(3.2, 2.0, 6.0), P(2.2, 0, 6.2), 30, res=(4, 5))
shot("window2", P(24.5, 2.4, 6.0), P(23.0, 0, 6.3), 30, res=(4, 5))
shot("window3", P(12.0, 2.4, 6.0), P(13.5, 0, 6.3), 30, res=(4, 5))
shot("corner", (80, -4, 1.8), (69, 11, 8), 20)
shot("iron", (107, -2, 1.8), (96, 12, 9.5), 20)
shot("corner3", (130, -3, 1.8), (119, 13, 7), 20)
shot("crescent", (85, 29, 1.8), (72, 42, 6), 20)
shot("yard", (112, 31, 1.8), (109, 42, 2.2), 20)
shot("over", (92, -30, 44), (92, 22, 4), 30)
shot("day", P(L / 2, 34, 9), P(L / 2, 0, 8.5), 28, res=(21, 9))
if os.environ.get("DAY"):                                  # plain light, to judge the modelling by
    C.scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    for l in list(C.scene.world.node_tree.nodes["Background"].inputs[0].links):
        C.scene.world.node_tree.links.remove(l)
    C.scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.85, 1.0, 1)
    C.scene.world.node_tree.nodes["Background"].inputs[1].default_value = 2.2
    q = light("sun", (0, 0, 60), (1.0, 0.86, 0.7), 9, "night", size=0.02, name="Sun")
    d_ = (f.b - f.a).normalized()
    q.rotation_euler = Vector((d_.x * 0.8 - d_.y * 0.8, d_.y * 0.8 + d_.x * 0.8, -0.9)).to_track_quat("-Z", "Y").to_euler()
print(f"MODEL TIME {time.time() - t0:.1f} s", flush=True)
finish()
