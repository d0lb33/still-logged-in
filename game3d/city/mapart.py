"""The printed night map: warm cream ink on blue-black paper, drawn from the plan.
  /opt/miniconda3/bin/python3 city/mapart.py        writes art/city_map.png (names, landmarks) and art/city_map_clean.png (minimap)
Both are 4 px a metre and north-up. SHEET and CLEAN below are the corners, in metres; `MapSheet` in City/MapViews.swift holds the same numbers."""
import json, math
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch
from matplotlib.path import Path as Curve
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
from shapely import affinity
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import substring, unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PLAN = json.loads((HERE / "plan.json").read_text())
H = np.load(HERE / "height.npy")
PX = 4                                   # pixels a metre
SHEET = (-380, -150, 380, 462)           # x0, y0, x1, y1
CLEAN = (-352, -80, 352, 440)            # the plan's own bounds

SEA, DEEP, LAND_, WALK, LOT, YARD = "#0c1420", "#080e18", "#171d28", "#262a33", "#2f3039", "#20242e"
ROAD, MAIN, EDGE = "#5b5143", "#776850", "#b7a583"
CREAM, SOFT, BLUE, AMBER, RED = "#efe1c6", "#b9ab95", "#5e7f92", "#e3a857", "#c4583f"

poly = lambda q: Polygon(q["poly"], q["holes"])
parts = lambda g: [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if not p.is_empty]
LAND = Polygon(PLAN["land"])
FAR = Polygon([(-420, -27.75)] + [p for p in PLAN["land"][1:-1]] + [(-352, 220), (-420, 166)])     # the shore goes on past the edge of the sheet
_soft = FAR.buffer(-26, quad_segs=24).buffer(26, quad_segs=24)            # the plan's corners, as a draughtsman would round them
FAR = FAR.difference(box(-500, 20, 500, 500).difference(_soft)).difference(box(150, -60, 500, 500).difference(_soft)).union(box(-420, -27.75, 150, 0))
CANAL, POND = Polygon(PLAN["canal"]), Polygon(PLAN["water"])
ROADS = unary_union([poly(q) for q in PLAN["road"]])
LINES = {k: LineString(v["line"]) for k, v in PLAN["roads"].items()}
BIG = {"harbour", "station", "park"}
BLOCK = {b["name"]: b for b in PLAN["blocks"]}
X0, Y0, X1, Y1 = PLAN["bounds"]


# ---------------------------------------------------------------- drawing
class Sheet:
    """A picture whose units are metres. Drawn at twice the size, then brought down."""
    def __init__(s, bounds, k=2):
        s.b, s.k = bounds, k
        w, h = (bounds[2] - bounds[0]) * PX * k, (bounds[3] - bounds[1]) * PX * k
        s.f = plt.figure(figsize=(w / 100, h / 100), dpi=100); s.a = s.f.add_axes([0, 0, 1, 1])
        s.a.set_xlim(bounds[0], bounds[2]); s.a.set_ylim(bounds[1], bounds[3]); s.a.axis("off"); s.f.set_facecolor(SEA)
        s.z = 0

    def pt(s, px):                       # a line's width: finished pixels to points
        return px * s.k * 72 / 100

    def fill(s, g, c, a=1.0):
        s.z += 1
        for p in parts(g):
            if p.geom_type != "Polygon": continue
            v, m = [], []
            for r in [p.exterior, *p.interiors]:
                q = list(r.coords); v += q; m += [Curve.MOVETO] + [Curve.LINETO] * (len(q) - 2) + [Curve.CLOSEPOLY]
            s.a.add_patch(PathPatch(Curve(v, m), fc=c, ec="none", lw=0, alpha=a, zorder=s.z))

    def line(s, g, c, w, a=1.0, dash=None, cap="round"):
        s.z += 1
        rows = []
        for p in parts(g):
            if p.geom_type == "Polygon": rows += [np.array(r.coords) for r in [p.exterior, *p.interiors]]
            elif p.geom_type in ("LineString", "LinearRing"): rows.append(np.array(p.coords))
        s.a.add_collection(LineCollection(rows, colors=c, linewidths=s.pt(w), alpha=a, zorder=s.z, capstyle=cap, joinstyle="round", linestyles=(0, tuple(d / w for d in dash)) if dash else "solid"))

    def shape(s, path, c, a=1.0):
        s.z += 1
        s.a.add_patch(PathPatch(path, fc=c, ec="none", lw=0, alpha=a, zorder=s.z))

    def picture(s):
        s.f.canvas.draw()
        i = Image.fromarray(np.asarray(s.f.canvas.buffer_rgba())[..., :3])
        plt.close(s.f)
        return i.resize((i.width // s.k, i.height // s.k), Image.LANCZOS)


# ---------------------------------------------------------------- letters
class Pen(BasePen):
    def __init__(s, glyphs): super().__init__(glyphs); s.v, s.m = [], []
    def _moveTo(s, p): s.v.append(p); s.m.append(Curve.MOVETO)
    def _lineTo(s, p): s.v.append(p); s.m.append(Curve.LINETO)
    def _curveToOne(s, a, b, c): s.v += [a, b, c]; s.m += [Curve.CURVE4] * 3
    def _qCurveToOne(s, a, b): s.v += [a, b]; s.m += [Curve.CURVE3] * 2
    def _closePath(s): s.v.append((0, 0)); s.m.append(Curve.CLOSEPOLY)


class Face:
    def __init__(s, path, number=-1):
        s.f = TTFont(path, fontNumber=number); s.g = s.f.getGlyphSet(); s.c = s.f.getBestCmap(); s.em = s.f["head"].unitsPerEm
        s.cap = getattr(s.f["OS/2"], "sCapHeight", 0) or s.em * 0.72; s.low = getattr(s.f["OS/2"], "sxHeight", 0) or s.em * 0.45

    def letters(s, text, size, space):
        """Each letter's outline at 0, 0 and how far along it stands. size: metres an em; space: ems between letters."""
        k, x, out = size / s.em, 0.0, []
        for ch in text:
            n = s.c.get(ord(ch), ".notdef"); w = s.g[n].width * k
            p = Pen(s.g); s.g[n].draw(p)
            out.append((Curve(np.array(p.v) * k, p.m) if p.v else None, x, w)); x += w + space * size
        return out, x - space * size

    def along(s, sheet, text, line, size, space, c, a=1.0, at=0.5, rise=None, halo=None, wide=0, flip=None):
        """Sets words along a line, upright for a reader with north at the top."""
        rows, width = s.letters(text, size, space)
        q = line.interpolate(at, normalized=True); q1 = line.interpolate(min(1, at + 0.01), normalized=True); q0 = line.interpolate(max(0, at - 0.01), normalized=True)
        turn = math.degrees(math.atan2(q1.y - q0.y, q1.x - q0.x))
        if (turn > 91 or turn <= -89) if flip is None else flip:
            line, at = LineString(list(line.coords)[::-1]), 1 - at
        start, put = line.length * at - width / 2, []
        if start < 0 or start + width > line.length: print("too long for its street:", text, round(width), round(line.length))
        drop = -(s.cap * size / s.em) / 2 if rise is None else rise
        for p, x, w in rows:
            if p is None: continue
            m = start + x + w / 2; o, u, v = line.interpolate(m), line.interpolate(max(0, m - w * 0.6)), line.interpolate(min(line.length, m + w * 0.6))
            t = math.atan2(v.y - u.y, v.x - u.x)
            put.append(p.transformed(Affine2D().translate(-w / 2, drop).rotate(t).translate(o.x, o.y)))
        s.ink(sheet, put, c, a, halo, wide)
        return width

    def ink(s, sheet, put, c, a, halo, wide):
        if halo:
            sheet.z += 1
            for p in put: sheet.a.add_patch(PathPatch(p, fc=halo, ec=halo, lw=sheet.pt(wide), joinstyle="round", zorder=sheet.z))
        for p in put: sheet.shape(p, c, a)

    def flat(s, sheet, text, x, y, size, space, c, a=1.0, turn=0, halo=None, wide=0, side=0.5):
        rows, width = s.letters(text, size, space)
        t = Affine2D().rotate_deg(turn).translate(x, y)
        s.ink(sheet, [p.transformed(Affine2D().translate(u - width * side, 0) + t) for p, u, w in rows if p is not None], c, a, halo, wide)
        return width


FONTS = ROOT / "Phone/PhoneAssets"
SERIF, ITALIC = Face(FONTS / "InstrumentSerif-Regular.ttf"), Face(FONTS / "InstrumentSerif-Italic.ttf")
CAPS = Face("/System/Library/Fonts/Supplemental/Futura.ttc", 0)


# ---------------------------------------------------------------- the ground, common to both pictures
def paper(sheet, clean):
    f = sheet.fill; l = sheet.line
    frame = box(*sheet.b).buffer(20)
    land = FAR.difference(CANAL)
    f(frame, DEEP)
    for d, c in ((62, "#090f1a"), (40, "#0a121d"), (22, "#0b1520"), (10, "#0e1925")):                # shallows, a shade at a time
        f(land.buffer(d), c)
    f(land, LAND_)
    if not clean:                                                                                      # engraver's water lines
        d = 0.0
        for i in range(9):
            d += 2.2 + i * 1.05
            l(land.buffer(d, quad_segs=24).boundary.intersection(frame).difference(CANAL.buffer(6)), BLUE, 1.15 - i * 0.06, 0.78 * (1 - i / 9.6))
        for i, d in enumerate((2.0, 4.6, 7.6)):
            l(CANAL.intersection(FAR.buffer(2)).buffer(-d).boundary, BLUE, 1.0, 0.6 - i * 0.15)


def relief(clean):
    """The hill, lit from the north-west, as a grey wash. 0.5 is flat."""
    g = gaussian_filter(H, 5)
    dy, dx = np.gradient(g, 0.5)
    s = (-dx * -0.7 + -dy * 0.7) * (1.5 if clean else 2.0)
    return np.clip(0.5 + s, 0, 1)


def hills(sheet, clean):
    xs, ys = X0 + (np.arange(H.shape[1]) + 0.5) * 0.5, Y0 + (np.arange(H.shape[0]) + 0.5) * 0.5
    g = gaussian_filter(H, 3)
    f, a = plt.subplots()
    off = ROADS.buffer(1.0).union(POND.buffer(1.5))
    for v in np.arange(2, 28, 2.0 if not clean else 4.0):
        rows = [LineString(s) for s in a.contour(xs[::3], ys[::3], g[::3, ::3], levels=[v]).allsegs[0] if len(s) > 6]
        if not rows: continue
        g2 = MultiLineString(rows).intersection(LAND.buffer(-1.5)).difference(off)
        g2 = unary_union([p for p in parts(g2) if p.geom_type == "LineString" and p.length > 9])
        heavy = v % 10 == 0
        if not g2.is_empty: sheet.line(g2, SOFT, (1.7 if heavy else 0.9) if not clean else 1.2, (0.62 if heavy else 0.36) if not clean else 0.26)
    plt.close(f)


def built(sheet, clean):
    f, l = sheet.fill, sheet.line
    OPEN = {"park", "hill", "beyond", "cliffs", "mole", "quay", "ferry", "cannery_quay", "market"}
    for k, b in BLOCK.items():
        f(poly(b), WALK if k not in ("beyond", "cliffs", "hill", "gasworks") else "#1b222b")
    for k, b in BLOCK.items():
        for q in b["lot"]:
            p = poly(q)
            if k in ("hill", "beyond", "cliffs"):
                f(p, "#1a2329"); continue
            if k == "park":
                f(p, "#1d2b2b"); continue
            if k in ("mole", "market"):
                f(p, "#22262f"); continue
            deep = 14 if k not in ("depot", "gasworks", "cannery") else 20
            yard = p.buffer(-deep, join_style="mitre")
            houses = p.difference(yard)
            f(p, YARD); f(houses, LOT)
            if clean: continue
            x0, y0, x1, y1 = p.bounds; n = np.arange(x0 - (y1 - y0), x1, 1.9)                         # engraver's hatching over what is built
            l(MultiLineString([[(x, y0), (x + y1 - y0, y1)] for x in n]).intersection(houses), SOFT, 0.8, 0.26, cap="butt")
            rng = np.random.default_rng(len(k) * 31 + int(x1) + 1000)
            walls = []
            for r in b["fronts"]:
                if not r["road"] or r["length"] < 9 or not p.buffer(1).contains(Point(r["a"])): continue
                A, B = np.array(r["a"]), np.array(r["b"]); t = (B - A) / np.linalg.norm(B - A); n_ = np.array([-t[1], t[0]])
                at = rng.uniform(7, 10)
                while at < r["length"] - 6:
                    walls.append([A + t * at + n_ * 0.2, A + t * at + n_ * (deep - 0.2)]); at += rng.choice([6.6, 8.2, 10.4, 13.0])
            if walls: l(MultiLineString(walls).intersection(houses), DEEP, 1.6, 0.9, cap="butt")
            l(yard, DEEP, 1.3, 0.8)
            l(p, SOFT, 1.15, 0.6)
    f(POND, "#0f1f2c")
    l(POND, BLUE, 1.6 if not clean else 1.8, 0.9)
    if not clean:
        for d in (2.2, 5.2, 9): l(POND.buffer(-d), BLUE, 1.0, 0.55 - d * 0.03)


def streets(sheet, clean):
    f, l = sheet.fill, sheet.line
    far = ROADS.union(box(-420, -23.5, -350, -4.9)) if not clean else ROADS
    span = unary_union([box(-226, -24.5, -198, -3.9), box(-226, 142.5, -198, 157.5)])                    # the canal bridges
    if not clean: f(span.difference(ROADS).intersection(CANAL), WALK)
    f(far.buffer(0.55), "#0a0f18")
    f(far, ROAD)
    big = unary_union([LINES[k].buffer(PLAN["roads"][k]["width"] / 2 + 0.4, cap_style="flat") for k in BIG] + [box(-420, -24, -330, -4.5), Point(-290, 150).buffer(6.9), LineString([(134, 225.2), (143.5, 235.8)]).buffer(7, cap_style="flat"), LineString([(142, 236), (153, 232)]).buffer(9.2)])
    f(far.intersection(big), MAIN)
    f(LINES["passage"].buffer(2.35, cap_style="flat").difference(big).difference(LINES["lantern"].buffer(5.5)), "#453f39")
    l(far.boundary.difference(box(-500, -200, sheet.b[0] + 0.5, 600)), EDGE, 1.3 if not clean else 1.6, 0.75 if not clean else 0.42)
    if not clean:
        for r in (LineString([(-225, -24.1), (-199, -24.1)]), LineString([(-225, -4.3), (-199, -4.3)]), LineString([(-225, 142.9), (-199, 142.9)]), LineString([(-225, 157.1), (-199, 157.1)])):
            l(r, CREAM, 2.4, 0.9, cap="butt")
    else:
        for r in (LineString([(-222, -23.8), (-202, -23.8)]), LineString([(-222, -4.6), (-202, -4.6)]), LineString([(-222, 143.2), (-202, 143.2)]), LineString([(-222, 156.8), (-202, 156.8)])):
            l(r, SOFT, 2.4, 0.9, cap="butt")
    shore = FAR.difference(CANAL).boundary.intersection(box(sheet.b[0] + 1, sheet.b[1], sheet.b[2], sheet.b[3]))
    l(shore.difference(ROADS.buffer(1.0)), CREAM, 2.0 if not clean else 2.2, 0.85 if not clean else 0.62)


# ---------------------------------------------------------------- small drawings
class Draw:
    """A little engraving. Its own units: 100 tall, ground at 0, middle at 0. Everything is ink, or paper with an inked edge."""
    def __init__(s, sheet, x, y, tall): s.s, s.x, s.y, s.k = sheet, x, y, tall / 100
    def at(s, g): return affinity.translate(affinity.scale(g, s.k, s.k, origin=(0, 0)), s.x, s.y)
    def ink(s, g, c=CREAM, a=1.0): s.s.fill(s.at(g), c, a)
    def body(s, g, c="#1a2230", w=1.6, e=CREAM): s.s.fill(s.at(g), c); s.s.line(s.at(g), e, w)
    def line(s, *p, c=CREAM, w=1.3, a=1.0): s.s.line(s.at(LineString(p)), c, w, a)
    def dot(s, x, y, r, c=CREAM, a=1.0): s.ink(Point(x, y).buffer(r), c, a)
    def clear(s, g, by=5, c=YARD): s.s.fill(s.at(g).buffer(by * s.k), c)
    def rows(s, x0, x1, y0, y1, nx, ny, w, h, lit=(), c=SOFT):
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny
                s.ink(box(x - w / 2, y - h / 2, x + w / 2, y + h / 2), AMBER if (i, j) in lit else c, 1 if (i, j) in lit else 0.55)


def theatre(d):
    d.clear(box(-52, 0, 52, 70), 6)
    d.body(Polygon([(-46, 0), (-46, 62), (-30, 62), (-30, 70), (-14, 70), (-14, 78), (14, 78), (14, 70), (30, 70), (30, 62), (46, 62), (46, 0)]))
    d.body(Polygon([(-6, 78), (-6, 100), (-3, 106), (3, 106), (6, 100), (6, 78)]))
    for x in (-2.2, 2.2): d.line((x, 79), (x, 101), w=0.8)
    for x in (-39, -33, 33, 39): d.line((x, 4), (x, 57), w=0.8, a=0.7)
    d.body(Polygon([(-46, 34), (-40, 42), (-28, 56), (-20, 60), (20, 60), (28, 56), (40, 42), (46, 34), (46, 28), (-46, 28)]).buffer(1.5), c=RED)
    d.ink(box(-37, 34, 37, 46), CREAM)
    for y in (38, 42): d.line((-37, y), (37, y), c="#5a4a3a", w=0.7)
    for x in np.linspace(-26, 26, 8): d.ink(box(x - 1.7, 36.4, x + 1.7, 43.6), "#2a1c18")
    d.ink(box(-14, 49.5, 14, 54.5), CREAM)
    for x in np.linspace(-44, 44, 19): d.dot(x, 26, 1.35, AMBER)
    for x in (-21, -7, 7, 21): d.body(box(x - 5.4, 0, x + 5.4, 20), c="#3a2a1d", w=1.0); d.line((x, 0), (x, 20), w=0.8)


def lighthouse(d):
    for t in (18, 6, -7, 187, 174, 160):
        a, b = math.radians(t - 1.4), math.radians(t + 3.4)
        for r, q in ((14, 0.42), (34, 0.3), (54, 0.19), (74, 0.1)):
            u = r + 20
            d.ink(Polygon([(r * math.cos(a), 88 + r * math.sin(a)), (u * math.cos(a), 88 + u * math.sin(a)), (u * math.cos(b), 88 + u * math.sin(b)), (r * math.cos(b), 88 + r * math.sin(b))]), AMBER, q)
    d.ink(Point(0, 88).buffer(15), AMBER, 0.25)
    d.body(Polygon([(-34, -3), (-27, 6), (-14, 9), (14, 9), (28, 5), (35, -3)]), c="#2c3038")
    d.body(Polygon([(-15, 8), (-9, 74), (9, 74), (15, 8)]))
    for a, b in ((22, 36), (50, 62)):
        w = lambda y: 15 - 6 * (y - 8) / 66
        d.ink(Polygon([(-w(a), a), (-w(b), b), (w(b), b), (w(a), a)]), RED)
    d.body(box(-13, 74, 13, 78)); d.body(box(-7, 78, 7, 94), c=AMBER); d.line((0, 78), (0, 94), c="#2a1c18", w=1)
    d.body(Polygon([(-9, 94), (0, 105), (9, 94)]), c=RED); d.line((0, 105), (0, 111))
    d.body(box(-3.5, 8, 3.5, 18), c="#10151f", w=1)


def mast(d, house=True):
    w = lambda y: 11 * (1 - (y - 16) / 100)
    d.line((-w(16), 16), (0, 112), w=1.7); d.line((w(16), 16), (0, 112), w=1.7)
    y = 16
    while y < 98:
        n = y + max(5, w(y) * 1.05); d.line((-w(y), y), (w(n), n), w=0.9); d.line((w(y), y), (-w(n), n), w=0.9); d.line((-w(n), n), (w(n), n), w=0.9); y = n
    d.line((0, 108), (0, 126), w=1.8)
    for y in (126, 96, 62): d.dot(0, y, 6.4, RED, 0.28); d.dot(0, y, 3.0, "#ff7a5c")
    for r in (13, 21, 29):
        for m in (0, 180):
            a = [math.radians(m + t) for t in range(-27, 28, 6)]
            d.line(*[(r * math.cos(t), 112 + r * math.sin(t)) for t in a], c=SOFT, w=1.1, a=0.9 - r * 0.018)
    if house:
        d.body(box(-34, 0, 34, 17)); d.rows(-32, 32, 1, 16, 8, 2, 5, 3.6, {(1, 1), (2, 1), (6, 0)})


def ferry(d):
    d.body(Polygon([(-96, 24), (-84, 0), (76, 0), (100, 24)]), c="#28303c")
    d.ink(Polygon([(-91.5, 15), (-88.5, 9), (84.5, 9), (90, 15)]), RED)
    d.body(box(-70, 24, 62, 40)); d.body(box(-50, 40, 46, 54)); d.body(Polygon([(14, 54), (14, 66), (34, 66), (40, 54)]))
    for x in np.linspace(-63, 55, 13): d.ink(box(x - 2.7, 29, x + 2.7, 35), AMBER, 0.95)
    for x in np.linspace(-43, 39, 9): d.dot(x, 47, 2.4, AMBER)
    d.body(Polygon([(-24, 54), (-22, 78), (-4, 78), (-6, 54)]), c=RED); d.ink(box(-22.4, 71, -4.2, 74), CREAM)
    d.line((26, 66), (26, 90)); d.line((-58, 40), (-58, 74)); d.line((26, 88), (-58, 72), w=0.7, a=0.7)
    for i, (x, y, r) in enumerate(((-16, 86, 5), (-25, 93, 7), (-38, 99, 9))): d.ink(Point(x, y).buffer(r), SOFT, 0.34 - i * 0.08)
    for y, o in ((-6, 0), (-12, 14)):
        d.line(*[(x, y + 1.8 * math.sin((x + o) / 7)) for x in range(-104, 106, 3)], c=BLUE, w=1.2, a=0.9)


def bandstand(d):
    d.clear(box(-40, 0, 40, 84), 4, "#1d2b2b")
    d.body(Polygon([(-42, 0), (-42, 6), (-37, 6), (-37, 15), (37, 15), (37, 6), (42, 6), (42, 0)]))
    d.line((-37, 6), (37, 6), w=1)
    for x in (-33, -19, 19, 33, -6, 6): d.line((x, 15), (x, 53), w=1.7)
    for x in np.arange(-33, 34, 4.4): d.line((x, 15), (x, 24), w=0.7)
    d.line((-33, 24), (33, 24), w=1.1)
    d.ink(box(-14, 17, 14, 50), AMBER, 0.2)
    d.body(Polygon([(-43, 52), (-30, 66), (-12, 76), (-5, 86), (5, 86), (12, 76), (30, 66), (43, 52)]), c="#2d3a3a")
    for x in (-24, -9, 9, 24): d.line((x, 53), (x * 0.2, 85), w=0.8, a=0.8)
    for x in np.arange(-38, 39, 9.5): d.line((x - 4.7, 52), (x, 47.5), (x + 4.7, 52), w=1.1)
    d.line((0, 86), (0, 97)); d.dot(0, 98, 2.3)


def bus(d):
    d.clear(box(-70, 0, 70, 60), 5)
    d.body(Polygon([(-68, 8), (-68, 46), (-62, 56), (-50, 60), (52, 60), (62, 54), (68, 34), (70, 22), (70, 8)]), c="#35302c")
    d.ink(Polygon([(-67, 24), (-67, 30), (68, 30), (69.5, 24)]), AMBER, 0.95)
    for x in np.linspace(-53, 34, 7): d.ink(box(x - 5.6, 35, x + 5.6, 50), CREAM, 0.88)
    d.ink(Polygon([(45, 35), (45, 50), (56, 50), (62, 35)]), CREAM, 0.95)
    for x in (-42, 40): d.body(Point(x, 8).buffer(12), c="#0d121b"); d.dot(x, 8, 4.4)
    d.dot(67, 18, 3, AMBER)


def flatiron(d):
    d.clear(box(-30, 0, 34, 108), 4)
    d.body(Polygon([(-8, 0), (-8, 86), (30, 80), (30, 0)])); d.body(Polygon([(-8, 0), (-8, 86), (-24, 82), (-24, 0)]), c="#2d2f37")
    d.body(Polygon([(-27, 82), (-27, 87), (-8, 92), (33, 85), (33, 80), (-8, 86)]))
    d.rows(-5, 28, 8, 76, 4, 6, 4, 7, {(1, 4), (3, 2)}); d.rows(-23, -9, 8, 78, 2, 6, 3.4, 7, {(0, 3)})
    d.body(Point(-8, 101).buffer(14), c=CREAM, e="#0d121b", w=1.4); d.line((-8, 101), (-8, 111), c="#2a1c18", w=2); d.line((-8, 101), (-14.5, 97.5), c="#2a1c18", w=2)


def hotel(d):
    d.clear(box(-36, 0, 36, 90), 5)
    d.body(box(-34, 0, 34, 62)); d.body(box(-22, 62, 22, 84)); d.body(Polygon([(-15, 84), (-9, 93), (9, 93), (15, 84)]))
    d.rows(-31, 31, 17, 60, 7, 4, 4, 6.4, {(1, 2), (4, 0), (5, 3), (2, 3)}); d.rows(-20, 20, 64, 82, 5, 2, 4, 5.6, {(3, 1)})
    d.body(box(-38, 11, 38, 15)); d.ink(box(-7, 0, 7, 11), AMBER)
    d.line((0, 93), (0, 118)); d.ink(Polygon([(0, 118), (20, 113), (0, 107)]), RED)


def cannery(d):
    d.clear(box(-62, 0, 62, 44), 5)
    for i, x in enumerate((-60, -34, -8)): d.body(Polygon([(x, 0), (x, 44), (x + 26, 26), (x + 26, 0)])); d.ink(Polygon([(x + 3, 30), (x + 3, 38), (x + 11, 32.5), (x + 11, 30)]), SOFT, 0.7); d.rows(x + 2, x + 24, 4, 20, 3, 1, 4, 9)
    d.body(Polygon([(26, 0), (29, 104), (41, 104), (44, 0)]), c="#33292a")
    for y in (92, 97): d.line((28.6, y), (41.4, y), c=RED, w=2.2)
    for y in range(10, 88, 9): d.line((26.6, y), (43.4, y), w=0.5, a=0.5)
    d.body(box(27, 103, 43, 107))


def holder(d):                          # the gasworks' great drum in its frame
    d.clear(box(-40, 0, 40, 70), 4, YARD)
    d.body(box(-34, 0, 34, 40), c="#2a2f38"); d.line((-34, 13), (34, 13), w=0.9); d.line((-34, 27), (34, 27), w=0.9)
    for x in (-38, -19, 0, 19, 38): d.line((x, 0), (x, 70), w=1.5)
    for y in (46, 70): d.line((-38, y), (38, y), w=1.4)
    for a in (-38, -19, 0, 19): d.line((a, 46), (a + 19, 70), w=0.8); d.line((a + 19, 46), (a, 70), w=0.8)


def wheel(d):                           # the shut-up funfair
    d.clear(Point(0, 52).buffer(46), 3)
    c = (0, 52)
    for r, w in ((44, 1.6), (38, 0.9)): d.line(*[(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 60)], w=w)
    for i in range(12):
        t = i * math.pi / 6 + 0.12; x, y = c[0] + 44 * math.cos(t), c[1] + 44 * math.sin(t)
        d.line(c, (x, y), w=0.8, a=0.8); d.ink(Polygon([(x - 5, y), (x + 5, y), (x + 3.6, y - 8), (x - 3.6, y - 8)]), RED if i % 2 else CREAM)
    d.line(c, (-24, 0), w=2); d.line(c, (24, 0), w=2); d.line((-32, 0), (32, 0), w=1.6); d.dot(*c, 4)


def arcade(d):
    d.clear(box(-48, 0, 48, 62), 5)
    top = [(38 * math.cos(t), 30 + 32 * math.sin(t)) for t in np.linspace(0, math.pi, 40)]
    d.body(Polygon([(48, 0), (48, 30), *top, (-48, 30), (-48, 0)]))
    d.ink(Polygon([(30 * math.cos(t), 30 + 25 * math.sin(t)) for t in np.linspace(0, math.pi, 40)]), AMBER, 0.3)
    for t in np.linspace(0, math.pi, 9): d.line((30 * math.cos(t), 30 + 25 * math.sin(t)), (9 * math.cos(t), 30 + 7 * math.sin(t)), w=0.9)
    for r, q in ((30, 25), (9, 7)): d.line(*[(r * math.cos(t), 30 + q * math.sin(t)) for t in np.linspace(0, math.pi, 40)], w=1.1)
    d.line((-48, 30), (48, 30)); d.ink(box(-20, 0, 20, 27), AMBER, 0.22)
    for x in (-34, -20, 20, 34): d.line((x, 0), (x, 30), w=1.3)


def cross(d):
    d.clear(box(-44, 0, 44, 58), 4)
    d.body(box(-44, 0, 44, 40)); d.body(Polygon([(-15, 0), (-15, 54), (0, 66), (15, 54), (15, 0)]))
    d.rows(-42, -17, 4, 38, 3, 3, 4, 6, {(0, 1), (2, 2)}); d.rows(17, 42, 4, 38, 3, 3, 4, 6, {(1, 0), (2, 1)})
    d.ink(box(-2.4, 36, 2.4, 54), RED); d.ink(box(-7.5, 42.5, 7.5, 47.5), RED); d.ink(box(-5, 0, 5, 14), AMBER)


def fish(d):
    b = [(-46 + 78 * t, 24 + 17 * math.sin(math.pi * t) ** 0.8) for t in np.linspace(0, 1, 30)] + [(32 - 78 * t, 24 - 17 * math.sin(math.pi * t) ** 0.8) for t in np.linspace(0, 1, 30)]
    d.body(Polygon(b).buffer(0)); d.body(Polygon([(29, 24), (50, 42), (45, 24), (50, 6)])); d.dot(-31, 28, 2.6)
    d.line(*[(-20 + 3 * math.cos(t), 24 + 13 * math.sin(t)) for t in np.linspace(-1.2, 1.2, 12)], w=1.1)
    for x in (-8, 2, 12): d.line(*[(x + 3 * math.cos(t), 24 + 8 * math.sin(t)) for t in np.linspace(-1.1, 1.1, 9)], w=0.8, a=0.7)


def lookout(d):
    d.line((-40, 0), (40, 0), w=1.8)
    for x in (-36, -18, 0, 18, 36): d.line((x, 0), (x, 17), w=1.3)
    d.line((-39, 17), (39, 17), w=1.7); d.line((-39, 9), (39, 9), w=0.9)
    d.line((0, 17), (0, 34), w=2.4); d.body(affinity.rotate(box(-19, 32, 17, 44), 14)); d.body(affinity.rotate(box(17, 33, 23, 47), 14, origin=(0, 38)), c=CREAM)


def tree(sheet, x, y, r):
    sheet.fill(Point(x + 0.4, y - 0.5).buffer(r), "#0d161a", 0.8); sheet.fill(Point(x, y).buffer(r), "#34493f"); sheet.line(Point(x, y).buffer(r), "#7f9683", 0.9, 0.9)
    sheet.line(LineString([(x - r * 0.4, y + r * 0.1), (x - r * 0.1, y + r * 0.45), (x + r * 0.35, y + r * 0.4)]), "#a9b99f", 0.9, 0.8)


def gardens(sheet, clean):
    p = poly(BLOCK["park"]["lot"][0]); mid = Point(-8, 192)
    paths = unary_union([mid.buffer(17).exterior, LineString([(-104, 161), (-60, 178), (-25, 190)]), LineString([(-104, 226), (-60, 210), (-24, 196)]), LineString([(9, 192), (50, 196), (118, 226)]), LineString([(8, 186), (30, 172), (60, 161)]), LineString([(-8, 209), (-8, 227)]), LineString([(-8, 175), (-8, 160)])])
    sheet.fill(paths.buffer(1.3).intersection(p), "#4b4a42" if clean else "#565145")
    if clean: return
    rng = np.random.default_rng(4); put = []
    keep = paths.buffer(3.6).union(mid.buffer(19)).union(box(-92, 185, -32, 203))
    for _ in range(1500):
        x, y, r = rng.uniform(-104, 121), rng.uniform(160, 227), rng.uniform(1.7, 3.0)
        q = Point(x, y)
        if p.buffer(-r - 0.6).contains(q) and not keep.contains(q) and all(math.dist((x, y), o[:2]) > r + o[2] + 0.5 for o in put) and rng.random() < 0.35: put.append((x, y, r))
    for t in put: tree(sheet, *t)


# ---------------------------------------------------------------- words
def names(sheet):
    """Street names lie in the street. Big roads say it more than once; nobody should have to hunt."""
    at = {"harbour": [(LineString([(-60, -14.2), (76, -14.2)]), .5), (LineString([(-372, -14.2), (-226, -14.2)]), .5), (None, 0.752)],
          "lantern": [(LineString([(-108, 62), (-20, 62)]), .5), (LineString([(144, 62), (245, 62)]), .5)],
          "park": [(LineString([(-108, 150), (60, 150)]), .42), (LineString([(146, 150), (244, 150)]), .5), (LineString([(-290, 150), (-224, 150)]), .5)],
          "station": [(LineString([(-71, -4.3), (-18, 55)]), .5), (LineString([(72, 156), (136, 227)]), .5)],
          "bell": [(LineString([(48, -4), (48, 56)]), .5)],
          "exchange": [(LineString([(140, 66), (140, 145)]), .5)],
          "mill": [(LineString([(-112, 67), (-112, 144)]), .5), (LineString([(-112, 157), (-112, 230)]), .5)],
          "ferry": [(LineString([(-176, -4), (-176, 56)]), .5), (LineString([(-176, 157), (-176, 230)]), .5)],
          "cannery": [(LineString([(-290, -4), (-290, 143)]), .5)],
          "upper": [(LineString([(-104, 236), (134, 236)]), .5)],
          "hill": [(None, 0.32), (None, 0.78)]}
    size = {"harbour": 9.6, "station": 7.6, "park": 7.4, "exchange": 6.0}
    for k, rows in at.items():
        for g, t in rows:
            CAPS.along(sheet, PLAN["roads"][k]["label"].upper(), g or LINES[k], size.get(k, 6.6), 0.16 if k != "harbour" else 0.2, CREAM, 1, t)
    CAPS.along(sheet, "MARLOW PASSAGE", LineString([(11.65, -3), (11.65, 56)]), 3.5, 0.14, CREAM, 0.95)

    def place(text, x, y, size=11, turn=0, c=CREAM, face=SERIF, space=0.0, ground=LOT):
        for i, t in enumerate(text.split("\n")): face.flat(sheet, t, x, y - i * size * 0.88, size, space, c, 1, turn, ground, 9)
    place("Theatre Row", -20.5, 3.6, 10.6, ground=LOT)
    place("Passage\nTerrace", 27.6, 30, 9.4, ground=YARD)
    place("The\nFlatiron", 29.4, 80.6, 7.2, ground=LOT)
    place("Bell Street\nmarket", 93.5, 29, 12.5, ground=YARD)
    place("Coast Row", 187, 40.5, 12, ground=LOT)
    place("The Gusset", -79, 24, 11.5, ground=YARD)
    place("Mill Row", -143.5, 23, 11.5, ground=YARD)
    place("Canal side", -192.5, 70, 8.6, 90, ground=YARD)
    place("The old\ncannery", -252.5, 60, 13, ground=YARD)
    place("Bus depot", -336, 66, 13.5, ground=YARD)
    place("The gasworks", -262, 199, 14, ground=YARD)
    place("Printworks", -143.5, 102, 11, ground=YARD)
    place("Bus station", -69, 84, 12, ground=YARD)
    place("Harbor TV", 5, 129.5, 10.6, ground=LOT)
    place("Lantern Arcade", 94, 85.5, 11.4, ground=LOT)
    place("Seaview", 200, 101, 15, ground=YARD)
    place("St Brannoc’s", -143.5, 172.5, 10, ground=LOT)
    place("The gardens", -62, 190, 15.5, ground="#1d2b2b")
    place("The Meridian\nHotel", 114.6, 169.6, 7.0, ground=LOT)
    place("The Crescent", 184, 172.5, 12, ground=LOT)
    place("The cliffs", 216, 268, 14, ground="#1a2329")
    place("Signal Hill", 62, 384, 21, ground="#1a2329")
    CAPS.flat(sheet, "THE LOOKOUT", -100, 398, 4.6, 0.16, SOFT)
    for t, line, s in (("The reservoir", LineString([(-50, 288.4), (-8, 287.4), (34, 288.4)]), 10.5), ("The quay", LineString([(-60, -46), (62, -46)]), 13), ("Ferry pier", LineString([(-200, -46), (-120, -46)]), 13), ("Fish quay", LineString([(76, -46), (150, -45)]), 13),
                       ("Cannery quay", LineString([(-352, -46), (-226, -46)]), 13), ("The mole", LineString([(188, -42), (222, -35), (262, -13)]), 13)):
        ITALIC.along(sheet, t, line, s, 0.02, CREAM, 0.96, halo="#0c1621", wide=8, flip=False)
    ITALIC.along(sheet, "Canal", LineString([(-212, 40), (-212, 104)]), 11, 0.12, "#a9c0c9")
    arc = LineString([(x, -96 - 13 * math.sin((x + 60) / 150 * math.pi)) for x in range(-80, 340, 6)])
    ITALIC.along(sheet, "The Harbour", LineString([(150, -98), (200, -92), (250, -78), (300, -56), (340, -28)]), 25, 0.3, "#9db7c2", 0.95, flip=False)
    ITALIC.along(sheet, "Open sea", LineString([(-372, 268), (-330, 300), (-292, 340), (-262, 388)]), 19, 0.3, "#9db7c2", 0.8, flip=False)


def furniture(sheet):
    """Title, scale, compass, frame."""
    x0, y0, x1, y1 = sheet.b
    f, l = sheet.fill, sheet.line
    X, Y = -254, -108
    SERIF.flat(sheet, "The Harbour and Signal Hill", X, Y, 20.5, 0.0, CREAM)
    CAPS.flat(sheet, "STREET MAP  ·  THE CITY AND ITS WATERFRONT", X, Y - 11, 5.0, 0.2, SOFT)
    l(LineString([(X - 100, Y - 17), (X + 100, Y - 17)]), CREAM, 1.2, 0.7); l(LineString([(X - 100, Y + 20.5), (X + 100, Y + 20.5)]), CREAM, 1.2, 0.7)
    ft = 0.3048
    for i in range(4):                                                                                  # 400 feet
        b = box(X - 61 + i * 100 * ft, Y - 24.5, X - 61 + (i + 1) * 100 * ft, Y - 22.3); f(b, CREAM if i % 2 == 0 else DEEP); l(b, CREAM, 1.0)
    for i in range(5): CAPS.flat(sheet, str(i * 100), X - 61 + i * 100 * ft, Y - 31.2, 4.6, 0.05, SOFT)
    CAPS.flat(sheet, "FEET", X + 74, Y - 25, 4.6, 0.16, SOFT, side=0)
    cx, cy = -8, -104                                                                                   # the rose
    for r, w, a in ((27, 1.0, 0.7), (25.2, 0.7, 0.5), (12, 0.8, 0.55)): l(Point(cx, cy).buffer(r, quad_segs=40), CREAM, w, a)
    for i in range(72): t = math.radians(i * 5); r = 25.2 if i % 2 else 24.0; l(LineString([(cx + r * math.cos(t), cy + r * math.sin(t)), (cx + 27 * math.cos(t), cy + 27 * math.sin(t))]), CREAM, 0.7, 0.5)
    for n, R, w in ((4, 17, 3.4), (0, 24, 4.6)):
        for i in range(4):
            t = math.radians(i * 90 + (45 if n else 0)); u = np.array([math.cos(t), math.sin(t)]); v = np.array([-u[1], u[0]]); c = np.array([cx, cy])
            f(Polygon([c + u * R, c + v * w * 0.72 + u * w * 0.72, c]), DEEP); f(Polygon([c + u * R, c - v * w * 0.72 + u * w * 0.72, c]), CREAM if not n else SOFT)
            l(Polygon([c + u * R, c + v * w * 0.72 + u * w * 0.72, c, c - v * w * 0.72 + u * w * 0.72]), CREAM, 0.9)
    SERIF.flat(sheet, "N", cx, cy + 29.5, 12, 0, CREAM)
    for d, w, a in ((6, 2.4, 0.85), (9, 0.9, 0.7)): l(box(x0 + d, y0 + d, x1 - d, y1 - d), CREAM, w, a)


# ---------------------------------------------------------------- printing
def printed(img, bounds, clean):
    """Relief on the hill, the ink's unevenness, the paper's tooth, the folds."""
    a = np.asarray(img).astype(np.float32); h, w = a.shape[:2]
    s = relief(clean); k = PX * 0.5
    g = zoom(s[::-1], k, order=1)
    full = np.full((h, w), 0.5, np.float32)
    ox, oy = int((X0 - bounds[0]) * PX), int((bounds[3] - Y1) * PX)
    gh, gw = min(g.shape[0], h - max(0, oy)), min(g.shape[1], w - max(0, ox))
    full[oy:oy + gh, ox:ox + gw] = g[:gh, :gw]
    d = (gaussian_filter(full, 3) - 0.5)
    d = np.where(d < 0, d * 0.5, d * 1.25)
    a += d[..., None] * np.array([62, 57, 47], np.float32) * (0.9 if not clean else 0.55)
    if not clean:
        rng = np.random.default_rng(7)
        cloud = gaussian_filter(rng.normal(size=(h // 8, w // 8)), 14); cloud = zoom(cloud / np.abs(cloud).max(), 8, order=1)
        cloud = np.pad(cloud, ((0, max(0, h - cloud.shape[0])), (0, max(0, w - cloud.shape[1]))), mode="edge")[:h, :w]
        a *= 1 + cloud[..., None] * 0.07
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        for c in (0.25, 0.5, 0.75):                                                                     # folded for a coat pocket
            q = (xx - w * c); a += (np.exp(-(q / 1.6) ** 2) * 7 - np.exp(-((q - 5) / 5) ** 2) * 4)[..., None]
        q = yy - h * 0.5; a += (np.exp(-(q / 1.6) ** 2) * 6 - np.exp(-((q - 5) / 5) ** 2) * 4)[..., None]
        a += rng.normal(size=(h, w, 1)).astype(np.float32) * 1.0
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))


def save(img, name):
    a = np.asarray(img).reshape(-1, 3); f = a.astype(int); vivid = a[(f.max(1) - f.min(1) > 60) | ((f[:, 2] - f[:, 0] > 14) & (f.sum(1) > 200))]      # 256 inks, with room kept for the few bright ones
    rng = np.random.default_rng(1); pick = lambda q, n: q[rng.integers(0, len(q), n)]
    show = np.concatenate([pick(a, 160000), pick(vivid, 100000)]) if len(vivid) else pick(a, 260000)
    ink = Image.fromarray(show[:260000 // 500 * 500].reshape(-1, 500, 3)).quantize(256, method=Image.Quantize.MEDIANCUT)
    img = img.quantize(palette=ink, dither=Image.Dither.NONE)
    p = ROOT / "art" / name; img.save(p, optimize=True); print(p.name, img.size, round(p.stat().st_size / 1e6, 2), "MB")


def full():
    s = Sheet(SHEET)
    paper(s, False); built(s, False); gardens(s, False); hills(s, False); streets(s, False)
    for draw, x, y, tall in ((theatre, -13.5, 13.5, 25), (lighthouse, 279, 0, 38), (ferry, -140, -84, 22), (mast, -13, 86, 27), (bandstand, -8, 183.5, 17), (bus, -69, 101, 15), (flatiron, 35.2, 85.6, 10), (hotel, 120.2, 178.5, 16),
                             (cannery, -252.5, 88, 26), (holder, -262, 219, 24), (wheel, 196, 14.5, 22), (arcade, 94, 101, 22), (cross, -143.5, 187, 21), (fish, 113, -70, 19), (lookout, -100, 403, 12)):
        draw(Draw(s, x, y, tall))
    mast(Draw(s, -34, 400, 27), False)
    names(s); furniture(s)
    save(printed(s.picture(), SHEET, False), "city_map.png")


def clean():
    s = Sheet(CLEAN)
    paper(s, True); built(s, True); gardens(s, True); hills(s, True); streets(s, True)
    save(printed(s.picture(), CLEAN, True), "city_map_clean.png")


if __name__ == "__main__":
    import sys
    if "clean" not in sys.argv: full()
    if "full" not in sys.argv: clean()
