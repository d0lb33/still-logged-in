"""Roads, paint, kerbs, paving and hillsides for every block, from the plan.
  /opt/miniconda3/bin/python3 city/ground.py [BLOCK ...]     writes city/ground/BLOCK.npz (needs city/plan.json, height.npy)
Each surface is a list of triangles with a class: tar, white, yellow, setts, slab, kerb, grass, iron."""
import json, math, sys
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "plan.json").read_text())
H = np.load(HERE / "height.npy")
X0, Y0, X1, Y1 = P["bounds"]
OUT = HERE / "ground"; OUT.mkdir(exist_ok=True)
KERB, WIDE = P["kerb"], 0.30
poly = lambda q: Polygon(q["poly"], q["holes"])
ROAD = unary_union([poly(q) for q in P["road"]])
CANAL = Polygon(P["canal"])
lines = {k: LineString(v["line"]) for k, v in P["roads"].items()}
flat = lambda g: [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.geom_type == "Polygon" and p.area > 1e-4]


def height(x, y):
    fx, fy = np.clip((np.asarray(x) - X0) / 0.5 - 0.5, 0, H.shape[1] - 1.001), np.clip((np.asarray(y) - Y0) / 0.5 - 0.5, 0, H.shape[0] - 1.001)
    i, j = fx.astype(int), fy.astype(int); a, b = fx - i, fy - j
    return (H[j, i] * (1 - a) + H[j, i + 1] * a) * (1 - b) + (H[j + 1, i] * (1 - a) + H[j + 1, i + 1] * a) * b


# ---------------------------------------------------------------- paint
def ribbon(l, a, b, off, w):
    if b - a < 0.2:
        return None
    s = substring(l, a, b)
    if b - a < 1:                                                                          # stop lines are straight, whatever the road does
        s = LineString([s.coords[0], s.coords[-1]])
    return (s.parallel_offset(abs(off), "left" if off > 0 else "right") if abs(off) > 1e-6 else s).buffer(w / 2, cap_style="flat")


white, yellow, stops = [], [], []
clear = {}                                          # where each road runs free of crossings
for k, l in lines.items():
    others = unary_union([lines[o].buffer(P["roads"][o]["width"] / 2, cap_style="flat") for o in lines if o not in (k,)])
    runs = l.difference(others.buffer(2.2))
    runs = [g for g in (runs.geoms if hasattr(runs, "geoms") else [runs]) if g.length > 14]
    clear[k] = []
    w = P["roads"][k]["width"]
    if k == "passage":
        continue
    for r in runs:
        a, b = sorted((l.project(Point(r.coords[0])), l.project(Point(r.coords[-1]))))
        clear[k].append((a, b))
        big_a, big_b = a > 4, b < l.length - 4
        cross = k not in ("hill",)
        for at, on, way in ((a, big_a or k in ("bell", "station", "exchange", "mill", "ferry", "cannery"), 1), (b, big_b or k in ("bell", "station", "exchange", "mill", "ferry", "upper", "park", "lantern"), -1)):
            if not on or not cross or at in (0,) and k in ("harbour",):
                continue
            c0, c1 = at + way * 0.8, at + way * 3.6                                            # zebra bars, then a stop line
            n = int((w - 1.0) / 0.95)
            for i in range(n):
                off = -(n - 1) * 0.475 + i * 0.95
                white.append(ribbon(l, min(c0, c1), max(c0, c1), off, 0.46))
            s0, s1 = at + way * 4.8, at + way * 5.15
            side = -1 if way < 0 else 1                                                         # traffic keeps right: it arrives on its own right-hand side
            off = side * w / 4
            white.append(ribbon(l, min(s0, s1), max(s0, s1), off, w / 2 - 0.5))
            stops.append(dict(road=k, s=round(at + way * 5.6, 2), way=-way))
        a2, b2 = a + 5.4, b - 5.4
        if b2 - a2 < 6:
            continue
        if k == "harbour":
            yellow += [ribbon(l, a2, b2, 0.11, 0.11), ribbon(l, a2, b2, -0.11, 0.11)]
            t = a2
            while t < b2 - 3:
                white += [ribbon(l, t, t + 3, 4.0, 0.11), ribbon(l, t, t + 3, -4.0, 0.11)]; t += 9
            white += [ribbon(l, a2, b2, 7.2, 0.1), ribbon(l, a2, b2, -7.2, 0.1)]
        elif k == "hill":
            yellow += [ribbon(l, a2, b2, 0.1, 0.1), ribbon(l, a2, b2, -0.1, 0.1)]
            white += [ribbon(l, a2, b2, w / 2 - 0.45, 0.11), ribbon(l, a2, b2, -(w / 2 - 0.45), 0.11)]
        else:
            t = a2
            while t < b2 - 2.5:
                yellow.append(ribbon(l, t, t + 2.7, 0, 0.12)); t += 7.5
            if w >= 11.5:
                e = w / 2 - 2.25                                                              # parking bays along both sides
                for sgn in (1, -1):
                    white.append(ribbon(l, a2 + 2, b2 - 2, sgn * e, 0.09))
                    t = a2 + 2
                    while t < b2 - 2:
                        white.append(ribbon(l, t, t + 0.09, sgn * (w / 2 - 1.15), 2.1)); t += 6
white = unary_union([g for g in white if g is not None]).intersection(ROAD.buffer(-0.05))
yellow = unary_union([g for g in yellow if g is not None]).intersection(ROAD.buffer(-0.05)).difference(white)
setts_zone = unary_union([lines["passage"].buffer(2.35, cap_style="flat").intersection(box(0, -4.9, 20, 56.5)), box(-352, -23.5, -224, -20.5)])


# ---------------------------------------------------------------- triangles
class Skin:
    def __init__(s): s.v, s.c, s.n = [], [], 0
    def tri(s, p, c): s.v.append(p); s.c.append(np.full(len(p) // 3, c, np.int8))


CLASS = ["tar", "white", "yellow", "setts", "slab", "kerb", "grass", "iron"]


def lay(skin, g, c, z, step):
    """Fill a flat shape with well-shaped triangles no bigger than step, on the ground plus z."""
    for p in flat(g):
        x0, y0, x1, y1 = p.bounds
        for i in range(math.floor(x0 / step), math.ceil(x1 / step)):
            strip = p.intersection(box(i * step, y0 - 1, (i + 1) * step, y1 + 1))
            if strip.is_empty:
                continue
            for j in range(math.floor(y0 / step), math.ceil(y1 / step)):
                for q in flat(strip.intersection(box(i * step, j * step, (i + 1) * step, (j + 1) * step))):
                    for t in shapely.constrained_delaunay_triangles(q).geoms:
                        a = np.array(t.exterior.coords[:3])
                        if t.area < 1e-5:
                            continue
                        if not t.exterior.is_ccw:
                            a = a[::-1]
                        skin.tri(np.column_stack([a, height(a[:, 0], a[:, 1]) + z]), CLASS.index(c))


def stones(skin, ring, rng):
    """Granite kerbs, one by one: a top, a rounded shoulder and a face, with a hair of a gap between."""
    l = LineString(list(ring) + [ring[0]])
    t = 0.0
    while t < l.length - 0.05:
        n = min(rng.uniform(0.84, 1.0), l.length - t)
        a, b = l.interpolate(t + 0.004), l.interpolate(t + n - 0.004)
        t += n
        d = np.array([b.x - a.x, b.y - a.y]); m = np.linalg.norm(d)
        if m < 0.03 or CANAL.distance(a) < 0.01:
            continue
        o = np.array([d[1], -d[0]]) / m                                    # ring runs with the block on its left: out is to the right
        lift = rng.uniform(-0.006, 0.006)
        prof = [(-WIDE, KERB + 0.002), (-0.035, KERB + lift), (-0.008, KERB - 0.012 + lift), (0.0, KERB - 0.045 + lift), (0.012, -0.03)]
        A = [np.array([a.x + o[0] * u, a.y + o[1] * u, h]) for u, h in prof]; B = [np.array([b.x + o[0] * u, b.y + o[1] * u, h]) for u, h in prof]
        for q in (A, B):
            for p in q:
                p[2] += float(height(p[0], p[1]))
        for i in range(len(prof) - 1):
            skin.tri(np.array([A[i + 1], B[i + 1], B[i], A[i + 1], B[i], A[i]]), CLASS.index("kerb"))


want = sys.argv[1:]
total = 0
for b in P["blocks"]:
    k = b["name"]
    if want and k not in want:
        continue
    skin, rng = Skin(), np.random.default_rng(sum(map(ord, k)))
    steep = k in ("hill", "beyond", "cliffs", "gasworks")
    road = unary_union([poly(q) for q in b["road"]]) if b["road"] else Polygon()
    step = 6.0
    for g, s in (((road.intersection(box(-400, -100, 400, 240)), step), (road.intersection(box(-400, 240, 400, 500)), 2.0)) if steep else ((road, step),)):
        s_ = g.intersection(setts_zone)
        lay(skin, g.difference(setts_zone).difference(white).difference(yellow), "tar", 0, s)
        lay(skin, g.difference(setts_zone).intersection(white), "white", 0, s)
        lay(skin, g.difference(setts_zone).intersection(yellow), "yellow", 0, s)
        lay(skin, s_, "setts", 0, s)
    me = Polygon(b["poly"], b["holes"])
    edge = ROAD.buffer(WIDE).intersection(me)
    pave = unary_union([poly(q) for q in b["pavement"]]) if b["pavement"] else Polygon()
    wet = Polygon(P["water"])
    for g, s in ((pave.difference(edge).intersection(box(-400, -100, 400, 243)), 6.0), (pave.difference(edge).intersection(box(-400, 243, 400, 500)), 2.0)):
        lay(skin, g, "slab", KERB, s)
    if steep:
        lots = unary_union([poly(q) for q in b["lot"]]).difference(wet)
        lots = lots if k != "gasworks" else lots.intersection(box(-400, 243, 0, 500))
        lay(skin, lots, "grass", KERB, 3.0)
    m = me.boundary.intersection(ROAD.buffer(0.02))
    from shapely.ops import linemerge
    m = linemerge(m) if m.geom_type == "MultiLineString" else m
    ccw = me.exterior.is_ccw
    for g in (m.geoms if hasattr(m, "geoms") else [m]):
        if g.geom_type != "LineString" or g.length < 0.3:
            continue
        c = list(g.coords)
        q = g.interpolate(g.length / 2); r = g.interpolate(min(g.length, g.length / 2 + 0.05)); d = (r.x - q.x, r.y - q.y)
        if not ROAD.contains(Point(q.x + d[1] * 2, q.y - d[0] * 2)):
            c = c[::-1]
        if c[0] == c[-1]:
            c = c[:-1]; stones(skin, c, rng)
        else:
            stones_open = LineString(c); ring = list(stones_open.coords)
            l = stones_open; t = 0.0
            n0 = len(skin.v)                                               # an open run: same stones, without the closing side
            stones(skin, ring, rng)
            keep = [i for i in range(n0, len(skin.v)) if stones_open.distance(Point(*skin.v[i].mean(0)[:2])) < 0.4]
            skin.v = skin.v[:n0] + [skin.v[i] for i in keep]; skin.c = skin.c[:n0] + [skin.c[i] for i in keep]
    v = np.concatenate(skin.v).astype(np.float32); c = np.concatenate(skin.c)
    yard = Skin()                                                              # the lots as one floor, for the block's builder to pave or grass
    if not steep or k == "gasworks":
        rest = unary_union([poly(q) for q in b["lot"]]) if b["lot"] else Polygon()
        lay(yard, rest.intersection(box(-400, -100, 400, 243)), "slab", KERB, 6.0)
    np.savez_compressed(OUT / f"{k}.npz", v=v, c=c, yard=np.concatenate(yard.v).astype(np.float32) if yard.v else np.zeros((0, 3), np.float32))
    total += len(c)
    print(f"{k:14}{len(c):7} triangles", {n: int((c == i).sum()) for i, n in enumerate(CLASS) if (c == i).any()}, flush=True)
P["stops"] = stops
if not want:
    (HERE / "plan.json").write_text(json.dumps(P))
print("in all", total)
