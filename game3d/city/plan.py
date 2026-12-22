"""The city's plan: roads, kerbs, blocks, hill, lamps, crossings, lanes. Everything else is built on what this writes.
  /opt/miniconda3/bin/python3 city/plan.py      writes city/plan.json, city/height.npy and city/plan.png
Metres, Z up. The Marlow stands at 0, 0 facing -Y; the sea is to the south and east; the hill is to the north."""
import json, math
from pathlib import Path
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, MultiPolygon, box
from shapely.ops import unary_union, nearest_points, substring

HERE = Path(__file__).resolve().parent
KERB = 0.16
R = lambda *p: [tuple(map(float, q)) for q in p]
# name: (label, kerb-to-kerb width, lanes each way, points, smooth, speed km/h)
ROADS = {
    "harbour":  ("Harbour Street", 18.6, 2, R((-332, -14.2), (-70, -14.2), (70, -14.2), (138, -14.2), (176, -11), (212, 2), (242, 28), (260, 62), (266, 100), (262, 134), (250, 163), (226, 192), (190, 217), (150, 233)), True, 50),
    "lantern":  ("Lantern Street", 11.0, 1, R((-176, 62), (257, 62)), False, 40),
    "park":     ("Park Street", 13.0, 1, R((-290, 150), (250, 150)), False, 50),
    "station":  ("Station Road", 14.0, 1, R((-80, -14.2), (141, 233)), False, 50),
    "bell":     ("Bell Street", 10.0, 1, R((48, -14.2), (48, 128)), False, 40),
    "exchange": ("Exchange Street", 12.0, 1, R((140, -14.2), (140, 233)), False, 50),
    "mill":     ("Mill Street", 10.0, 1, R((-112, -14.2), (-112, 236)), False, 40),
    "ferry":    ("Ferry Road", 12.0, 1, R((-176, -14.2), (-176, 236)), False, 50),
    "cannery":  ("Cannery Road", 11.0, 1, R((-290, -14.2), (-290, 150)), False, 50),
    "upper":    ("Reservoir Road", 11.0, 1, R((-176, 236), (141, 236)), False, 50),
    "hill":     ("Signal Hill", 9.5, 1, R((141, 236), (168, 262), (180, 296), (168, 330), (128, 350), (74, 348), (22, 340), (-28, 352), (-68, 384), (-112, 384), (-146, 352), (-156, 314), (-170, 276), (-176, 236)), True, 50),
    "passage":  ("Marlow Passage", 4.7, 0, R((11.65, -14.2), (11.65, 62)), False, 20),
}
CANAL = box(-222, -60, -202, 176)
LAND = Polygon(R((-352, -27.75), (150, -27.75), (190, -24), (226, -10), (258, 18), (278, 56), (285, 100), (281, 142), (268, 178), (262, 260), (232, 330), (180, 400), (60, 440), (-120, 440), (-220, 400), (-252, 300), (-352, 220)))
# Blocks are named by a point inside them.
NAMES = {   # the enclosed ones
    "marlow": (0, 20), "bellrow": (95, 25), "coastrow": (200, 34), "gusset": (-60, 40), "millrow": (-144, 25),
    "westbank": (-192, 60), "cannery": (-256, 60), 
    "print": (-144, 106), "station": (-75, 106), "terrace": (28, 25), "flatiron": (32, 85), "arcade": (95, 106), "seaview": (200, 106),
    "hospital": (-144, 193), "park": (-60, 193), "hotel": (105, 170), "crescent": (195, 180), "hill": (0, 290),
}
LABEL = dict(marlow="Theatre Row", terrace="Passage Terrace", flatiron="The Flatiron", bellrow="Bell Street market", coastrow="Coast Row", gusset="The Gusset", millrow="Mill Row", westbank="Canal side", cannery="The old cannery",
             cannery_quay="Cannery quay", depot="Bus depot", gasworks="The gasworks", print="Printworks", station="Bus station", tv="Harbor TV", arcade="Lantern Arcade", seaview="Seaview", hospital="St Brannoc's", park="The gardens",
             hotel="The Meridian Hotel", crescent="The Crescent", hill="The reservoir", beyond="Signal Hill", cliffs="The cliffs", quay="The quay", ferry="Ferry pier", market="Fish quay", mole="The mole")


def chaikin(p, n=4):
    p = np.array(p, float)
    for _ in range(n):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        q.append(p[-1]); q[1:2] = [] if len(q) > 3 else q[1:2]; p = np.array(q)
    return p


lines = {}
for k, (label, w, n, p, smooth, v) in ROADS.items():
    lines[k] = LineString(chaikin(p) if smooth else p)
paved = {k: lines[k].buffer(ROADS[k][1] / 2, cap_style="flat", quad_segs=16) for k in lines}
paved["harbour"] = paved["harbour"].union(box(-352, -23.5, -330, -4.9))
road = unary_union(list(paved.values()))
road = road.buffer(5.0, quad_segs=10).buffer(-5.0, quad_segs=10)      # rounded corners
road = road.union(Point(-290, 150).buffer(6)).intersection(LAND.buffer(0))
marlowside = box(9.3, -4.9, 14.0, 50)                                   # the approved street keeps its square corners here
road = road.difference(box(6, -4.9, 9.3, 2)).difference(box(14.0, -4.9, 20, 2)).union(marlowside)
road = road.simplify(0.01)

# pavement beside each road; the building line runs along its far side
WALKS = dict(harbour=4.9, station=4.0, park=3.6, hill=1.6, passage=0.9)
wide = unary_union([lines[k].buffer(ROADS[k][1] / 2 + WALKS.get(k, 3.2), cap_style="flat", join_style="mitre") for k in lines]).union(box(-352, -30, -330, 0)).union(Point(-290, 150).buffer(9))
lots = LAND.difference(wide).difference(CANAL.buffer(2.5, join_style="mitre"))
OUTER = [("cannery_quay", box(-400, -90, -212, -15)), ("ferry", box(-212, -90, -62, -15)), ("quay", box(-62, -90, 62, -15)), ("market", box(62, -90, 172, -15)), ("mole", box(172, -90, 500, 112)),
         ("cliffs", box(150, 112, 500, 300)), ("depot", box(-400, -15, -285, 153)), ("gasworks", box(-400, 144, -170, 300)), ("beyond", box(-400, 230, 500, 460))]
blocks = {}
rest = LAND.difference(road).difference(CANAL)
for g in rest.geoms:
    if g.area < 60:
        continue
    names = [k for k, p in NAMES.items() if g.buffer(0.1).contains(Point(p))]
    if g.area > 60000 or g.representative_point().y < -20:
        left = g
        for k, b in OUTER:
            blocks.setdefault(k, []).append(left.intersection(b)); left = left.difference(b)
        if left.area > 10:
            print("not given to anybody:", round(left.area), left.bounds)
    elif names == ["station"]:
        blocks["station"], blocks["tv"] = [g.intersection(box(-200, 0, -34, 200))], [g.intersection(box(-34, 0, 100, 200))]
    else:
        blocks[names[0] if names else f"unnamed_{len(blocks)}"] = [g]
blocks = {k: unary_union(v) for k, v in blocks.items()}
for k, g in blocks.items():
    if hasattr(g, "geoms"):
        blocks[k] = max((p for p in g.geoms if p.geom_type == "Polygon"), key=lambda p: p.area)
order = list(blocks)
# every bit of road belongs to the block it touches, out to the middle of the road
from shapely.ops import polygonize
cutters = [road.boundary] + list(lines.values())
cutters += [LineString(p) for p in ([(150, 233), (141, 233), (141, 236)], [(140, 233), (141, 233)], [(-290, 150), (-306, 160)], [(-360, -14.2), (-332, -14.2)], [(-190, 300), (-150, 300)], [(172, 300), (200, 300)], [(-190, 236), (-176, 236)], [(141, 236), (160, 236.5), (175, 250)])]
cutters += [LineString([(x, -40), (x, {-212: 2, 172: -9}.get(x, -14.1))]) for x in (-212, -62, 62, 172)] + [LineString([(-212, 140), (-212, 170)]), LineString([(248, 150), (264, 150)]), LineString([(255, 62), (268, 62)]), LineString([(150, 112), (300, 112)]), LineString([(-34, 55), (-34, 160)])]
pieces = [p for p in polygonize(unary_union(cutters)) if road.buffer(0.01).contains(p.representative_point())]
owned = {k: [] for k in blocks}
for p in pieces:
    touch = {k: p.boundary.intersection(g.buffer(0.05)).length for k, g in blocks.items()}
    k = max(touch, key=touch.get)
    owned[k if touch[k] > 0.3 else min(blocks, key=lambda q: blocks[q].distance(p.representative_point()))].append(p)

# ---------------------------------------------------------------- the hill
CELL = 0.5
X0, Y0, X1, Y1 = -352, -80, 352, 440
nx, ny = int((X1 - X0) / CELL), int((Y1 - Y0) / CELL)
gx, gy = np.meshgrid(X0 + (np.arange(nx) + 0.5) * CELL, Y0 + (np.arange(ny) + 0.5) * CELL)
s = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


def wild(x, y):
    """The hill before anyone cut a road into it."""
    h = 27 * s(246, 420, y) * np.exp(-(((x + 40) / 190) ** 2)) + 7 * s(250, 330, y) * np.exp(-(((x - 120) / 60) ** 2))
    return h


def along(line, step=2.0):
    n = max(2, int(line.length / step))
    return np.array([line.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)])


hp = along(lines["hill"])
hz = wild(hp[:, 0], hp[:, 1])
hz[:14] *= np.linspace(0, 1, 14) ** 2; hz[-14:] *= np.linspace(1, 0, 14) ** 2
k = np.hanning(81); k /= k.sum()
for _ in range(3):
    hz = np.convolve(np.pad(hz, 40, mode="edge"), k, "valid")
ends = np.minimum(np.arange(len(hz)), np.arange(len(hz))[::-1])
hz *= s(3, 26, ends)
from scipy.spatial import cKDTree
tree = cKDTree(hp)
sel = gy > 240
d, i = tree.query(np.stack([gx[sel], gy[sel]], 1), k=6)
wt = 1 / np.maximum(d, 0.3) ** 3
zr = (hz[i] * wt).sum(1) / wt.sum(1)
w = s(7.5, 26, d[:, 0])
H = np.zeros_like(gx)
H[sel] = zr * (1 - w) + wild(gx[sel], gy[sel]) * w
pond = np.sqrt(((gx + 8) / 62) ** 2 + ((gy - 291) / 24) ** 2)
H = np.where(sel, H * s(0.95, 1.35, pond) + (1 - s(0.95, 1.35, pond)) * 9.0, H)
WATER = affinity.scale(Point(-8, 291).buffer(1, quad_segs=48), 56, 19)
H = np.where(gy < 246, 0, H * s(241.5, 252, gy))
from scipy.ndimage import gaussian_filter
H = np.where(gy < 242.5, 0, gaussian_filter(H, 3.2) * s(242.5, 249, gy))              # no steps a wheel could feel
np.save(HERE / "height.npy", H.astype(np.float32))


def ground(x, y):
    i, j = int((x - X0) / CELL), int((y - Y0) / CELL)
    return float(H[np.clip(j, 0, ny - 1), np.clip(i, 0, nx - 1)])


g = np.abs(np.gradient(hz, 2.0))
print("hill road", round(lines["hill"].length), "m, top", round(hz.max(), 1), "steepest", round(100 * g.max(), 1), "%")

# ---------------------------------------------------------------- crossroads, lanes, lamps
major = [k for k in ROADS if k != "passage"]
pts = []
for a in range(len(lines)):
    for b in range(a + 1, len(lines)):
        ka, kb = list(lines)[a], list(lines)[b]
        q = lines[ka].intersection(lines[kb])
        for g in ([q] if q.geom_type == "Point" else list(getattr(q, "geoms", []))):
            if g.geom_type == "Point":
                pts.append(([g.x, g.y], {ka, kb}))
        for u, v in ((ka, kb), (kb, ka)):
            for e in (lines[u].coords[0], lines[u].coords[-1]):
                if lines[v].distance(Point(e)) < 11:
                    q = lines[v].interpolate(lines[v].project(Point(e)))
                    pts.append(([q.x, q.y], {ka, kb}))
nodes = []
for p, r in pts:
    for n in nodes:
        if math.dist(n["at"], p) < 14:
            n["roads"] |= r; break
    else:
        nodes.append(dict(at=p, roads=set(r)))
edges = []
for k, l in lines.items():
    here = sorted((l.project(Point(n["at"])), i) for i, n in enumerate(nodes) if k in n["roads"])
    if k == "harbour":
        nodes.append(dict(at=[-326, -14.2], roads={k}, end=True)); here = [(6.0, len(nodes) - 1)] + here
    for (s0, a), (s1, b) in zip(here[:-1], here[1:]):
        if s1 - s0 < 8:
            continue
        q = along(substring(l, s0, s1), 6 if ROADS[k][4] else 30)
        q[0], q[-1] = nodes[a]["at"], nodes[b]["at"]
        edges.append(dict(road=k, a=a, b=b, width=ROADS[k][1], lanes=ROADS[k][2], speed=ROADS[k][5], points=[[round(float(x), 2), round(float(y), 2), round(ground(x, y), 2)] for x, y in q]))
degree = [sum(e["a"] == i or e["b"] == i for e in edges if e["road"] != "passage") for i in range(len(nodes))]
for i, n in enumerate(nodes):
    big = {"harbour", "park", "station", "exchange", "ferry", "bell", "lantern", "mill"} & n["roads"]
    n["signals"] = degree[i] >= 3 and len(big) >= 2 and "hill" not in n["roads"]
near = unary_union([Point(n["at"]).buffer(max(ROADS[r][1] for r in n["roads"]) * 0.9 + 3) for n in nodes])
KEEP = box(-40, -5, 40, 12)          # the approved street has its own lamps here
lamps = []
for k in major:
    l, w = lines[k], ROADS[k][1]
    gap = {"harbour": 27, "hill": 38}.get(k, 25)
    n = int(l.length / gap)
    for i in range(n):
        t = (i + 0.5) * gap
        sides = (1, -1) if k == "harbour" else ((1,) if i % 2 else (-1,))
        for side in sides:
            o = l.interpolate(t); q = l.interpolate(t + 0.5)
            dx, dy = q.x - o.x, q.y - o.y; m = math.hypot(dx, dy); dx, dy = dx / m, dy / m
            x, y = o.x - dy * side * (w / 2 + 0.55), o.y + dx * side * (w / 2 + 0.55)
            p = Point(x, y)
            if near.contains(o) and road.distance(p) < 0.4 or road.contains(p) or KEEP.contains(p) or CANAL.buffer(1).contains(p) or not LAND.contains(p):
                continue
            if any(math.dist(p.coords[0], a["at"][:2]) < 11 for a in lamps):
                continue
            lamps.append(dict(at=[round(x, 2), round(y, 2), round(ground(x, y) + KERB, 2)], yaw=round(math.degrees(math.atan2(dy * side, -dx * side)) % 360, 1), road=k,
                              kind="old" if k in ("harbour", "lantern", "bell") else "tall"))
print(len(nodes), "crossroads", len(edges), "stretches", len(lamps), "lamps", round(sum(LineString(e["points"]).length for e in edges)), "m of road")

ring = lambda p: [[round(x, 3), round(y, 3)] for x, y in p.exterior.coords[:-1]]
holes = lambda p: [[[round(x, 3), round(y, 3)] for x, y in h.coords[:-1]] for h in p.interiors]
flat = lambda g: [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.geom_type == "Polygon" and p.area > 4]
out = []
for k, g in blocks.items():
    lot = [p.simplify(0.35) for p in flat(lots.intersection(g.buffer(0.01, join_style="mitre")))]
    fronts = []
    for p in lot:
        q = list(p.exterior.coords)
        if p.exterior.is_ccw is False:
            q = q[::-1]
        for a, b in zip(q[:-1], q[1:]):
            m, l = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b)
            n = ((b[1] - a[1]) / l, -(b[0] - a[0]) / l)              # outward
            away = min(lines, key=lambda r: lines[r].distance(Point(m)) - ROADS[r][1] / 2)
            gap = lines[away].distance(Point(m)) - ROADS[away][1] / 2
            facing = gap < 9 and road.distance(Point(m[0] + n[0] * 1.5, m[1] + n[1] * 1.5)) < gap
            if l > 2:
                fronts.append(dict(a=[round(v, 3) for v in a], b=[round(v, 3) for v in b], length=round(l, 2), yaw=round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 3), road=away if facing else None))
    ped = g.difference(lots.buffer(0.01))
    out.append(dict(name=k, label=LABEL[k], poly=ring(g), holes=holes(g), area=round(g.area), box=[round(v, 1) for v in g.bounds],
                    lot=[dict(poly=ring(p), holes=holes(p)) for p in lot], fronts=fronts,
                    pavement=[dict(poly=ring(p), holes=holes(p)) for p in flat(ped)], road=[dict(poly=ring(p), holes=holes(p)) for u in [unary_union(owned[k])] for p in flat(u)]))
polys = lambda g: [dict(poly=ring(p), holes=[[[round(x, 3), round(y, 3)] for x, y in h.coords[:-1]] for h in p.interiors]) for p in (g.geoms if isinstance(g, MultiPolygon) else [g])]
json.dump(dict(bounds=[X0, Y0, X1, Y1], cell=CELL, kerb=KERB, blocks=out, road=polys(road), land=ring(LAND), canal=ring(CANAL), water=ring(WATER), waterz=8.2,
               roads={k: dict(label=v[0], width=v[1], lanes=v[2], speed=v[5], line=[[round(x, 2), round(y, 2)] for x, y in (lines[k].simplify(0.05).coords)]) for k, v in ROADS.items()},
               nodes=[dict(at=[round(v, 2) for v in n["at"]], roads=sorted(n["roads"]), signals=bool(n.get("signals"))) for n in nodes], edges=edges, lamps=lamps), open(HERE / "plan.json", "w"))
for b in sorted(out, key=lambda b: -b["area"]):
    print(f'{b["name"]:14}{b["area"]:7} m2  road {round(sum(Polygon(p["poly"], p["holes"]).area for p in b["road"])):6}  {b["box"]}  fronts', " ".join(f'{f["road"]}:{f["length"]:.0f}' for f in b["fronts"] if f["road"] and f["length"] > 6))

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
f, a = plt.subplots(figsize=(17, 13)); a.set_facecolor("#1b2a33")
a.fill(*LAND.exterior.xy, "#3d4a40")
for b in out:
    a.fill(*zip(*b["poly"]), "#c9bfa8", ec="#333"); c = Polygon(b["poly"]).representative_point(); a.text(c.x, c.y, b["name"], ha="center", fontsize=9)
cm = plt.cm.tab20
for i, b in enumerate(out):
    for p in b["road"]: a.fill(*zip(*p["poly"]), color=cm(i % 20), alpha=0.6, lw=0)
    for p in b["lot"]: a.fill(*zip(*p["poly"]), "#a89c84", ec="#555", lw=0.5)
for b in out:
    c = Polygon(b["poly"]).representative_point(); a.text(c.x, c.y, b["name"], ha="center", fontsize=9)

a.fill(*CANAL.exterior.xy, "#1b2a33"); a.fill(*WATER.exterior.xy, "#1b2a33")
a.contour(gx[::4, ::4], gy[::4, ::4], H[::4, ::4], levels=range(2, 36, 4), colors="k", linewidths=0.5)
for l in lamps: a.plot(*l["at"][:2], ".", c="orange", ms=3)
for i, n in enumerate(nodes): a.plot(*n["at"], "o", c="red" if n.get("signals") else "cyan", ms=5)
a.plot([-9, 9, 9, -9, -9], [0, 0, 40, 40, 0], "r"); a.set_aspect("equal"); a.set_xlim(X0, X1); a.set_ylim(Y0, Y1); f.tight_layout(); f.savefig(HERE / "plan.png", dpi=80)
