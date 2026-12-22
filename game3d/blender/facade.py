"""The kit of buildings for the city. Everything is modelled at the origin: x to the right, the street at -Y, the wall face
on y 0, the house going back to +y, z 0 the pavement. So a block file does

    import facade as F
    with front.at(s):                                  # s: where the LEFT edge of the building stands
        b = F.building(8.2, 12, 4, "italianate", seed=3)
    for x0, x1 in b["bays"]: ...                       # shop bays for shops.py, in the same frame, z 0..3.75, open, y 0..0.30

building(w, d, floors, style, seed, ground=None, bays=None, left=True, right=True, back=True, roof=None, lit=None, corner=None, side_ground="blank", **kw)
    x 0..w, y 0..d. Ground storey 4.0 m, the others 3.3.
    ground     "shops" (open bays and a door to the flats), "doors" (houses), "blank", "arches", "garage". None: what suits the style.
    bays       windows across, None to let the width decide.
    left, right, back   True: that wall can be seen, finish it. A number: a neighbour that high hides the lower part. False: hidden, left out.
    corner     "left", "right", "both": that side is a street too and gets a front of its own; side_ground is its ground.
    roof       "flat", "mansard", "gable" (gable to the street), "ridge" (eaves to the street).
    lit        share of lit windows. None: what suits the style.
    Any entry of STYLES can be given as a keyword: wall, base, trim, frame, door, cornice, side (material names); w, h, sill, bay, rise, win, bars
    (window sizes and kinds); pier, parapet, string, quoins, surround; and chances 0..1: fire (fire escape; True for certain), balcony (1: a long
    one as well), oriel, shutters, dish, porch (a lantern by the door, with its light), hoist (True/False), stoop (its height), roofs (a tuple of what stands on the roof), awkward=False (no odd windows out).
    Returns dict(bays, doors (x of each), roof (height you could stand on), top (highest wall), sides (one dict for each street front:
    x, y, yaw, length, role, bays, doors, windows), path (the street line), footprint, w, d, style).

STYLES
    loft        soot-dark red brick, piers, wide steel windows under flat arches, tank on the roof
    mill        red brick warehouse, round-headed steel windows, iron shutters, wall anchors, hoist beam
    italianate  red brick, tall arched sashes under stone hoods, deep bracketed cornice
    brownstone  row house in brown stone: stoop, moulded surrounds, an oriel, dark cornice; good with roof="mansard"
    stucco      painted stucco, quoins, casements with shutters and iron balconies
    commercial  1920s limestone on granite, piers, three-part windows, green metal spandrels, heavy cornice
    deco        cream stucco, fluted piers, chevron spandrels, stepped skyline
    office60    concrete frame, ribbon windows, coloured panels, plant on the roof
    tenement    buff brick flats, stone lintels, oriels, green metal cornice, fire escape
    harbour     tall narrow clapboard house, slate gable to the street, hoist beam, dormers
    shed        brick to head height, corrugated above, roller doors, low gable with roof lights and vents
Recolour with wall= ("Stucco red", "Stucco blue", "Limestone", "Brick buff", ...), so that no two neighbours match.

corner_building(a, b, angle=90, floors, style, seed, cut=2.6, round_=False, depth=11, ground="shops", side_ground="shops", ends=(True, True), back=True, roof, lit, **kw)
    Fronts of a and b metres measured to the point where the building lines meet, the first along +x from the origin, then turning left; angle is
    the inside corner (90 square, under 60 a flatiron). cut: how far back the corner is taken; round_: a drum instead of a chamfer. The door is in the corner.
    ends: the two far walls, as left/right above. Returns the same dict; use sides[i] (x, y, yaw, bays) to place shops.
curved_building(points, d=11, floors, style, seed, houses=None, ground="doors", ends, back, roof, lit, **kw)
    A terrace along a building line of points (left to right as the street sees it), one house every 7 m or so. A keyword
    given as a list goes round the houses: wall=["Stucco cream", "Stucco blue", "Stucco red"]. Returns a list of dicts.

Parts. Each stands at the origin by itself, or takes a Soup first when used inside a bigger piece. seed= varies it.
window(x, z, w, h, kind, rise, frame, lit, room, depth, bars, dress, open, plain)   kind: sash, casement, french, steel, three, ribbon, fixed. rise: height of
                          the arch in its head. bars "1/1" "2/2" "6/6". dress: curtains, closed, blind, both, bare, slats. No wall: cut the hole with Soup.wall.
door(x, w, h, z, kind, color, frame, depth, lit, transom, step)    kind: panel, glazed, double, steel, plank, loading, roller, garage
porch(x, z, y, out, watts, lit)      stoop(x, w, rise, tread, m, rail)      fire_escape(x, z, floors, w, storey, out, m, drop, flip)       balcony(x, z, w, out, m, rail, kind "iron"/"stone", belly)
shutters(x, z, w, h, m, kind, y)              window_box(x, z, w, y)                                          dormer(x, z, w, h, back, m, roof "gable"/"round", lit, frame, y)
cornice(path, z, kind, m, w, brackets)       kind: bracket, classical, corbel, small, deco, string. path [(x, y)...] or w metres straight; returns its top
parapet(path, z, top, m, cap, thick, w, roof)       downpipe(x, z0, z1, y, m, r, hopper, bend)      cables(x0, x1, z, n, drop)      dish(x, z, y, r, yaw)
aircon(x, z, y, kind "window"/"wall"/"roof")
On roofs, all (x, y, z, ...): chimney(h, w, d, pots, m)  roof_tank(r, h, legs)  skylight(w, d, lit)  vents(n, spread)  penthouse(w, d, h, m, kind box/slope/lift)  aerial(h)
gable_roof(w, d, z, rise, axis "y"/"x", m, trim, over)      mansard(path, z, h, back, m)
Yards: wall_strip(w, h, m, cap, thick, y, gaps, piers, glass_, both)    gate(w, h, x, y, kind iron/timber/sheet/mesh, m, open_, posts)    shed(w, d, h, seed, m, door_)

M(name) gives a material of the kit; BOOK lists them. COUNT holds the triangles made, by reach. Soup is how all this is made: arrays gathered into one
mesh for each material and reach. Use it for your own buildings too: s = F.Soup(seed); s.box(...), s.wall(..., holes), s.sweep(path, profile), s.tube,
s.lathe, s.prism, `with s.turn(x, y, z, yaw)`, `with s.near(60)`, then s.flush("Name")."""
import functools
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

import city as CT
import kit as K
from kit import MATS, glass, mat
from lib import Graph

GROUND, STOREY, BAY = 4.0, 3.3, 3.75     # heights: ground storey, every other storey, top of a shop bay
CLOTH = 60                               # reach of the fine work, and of the finest
FINE, FINEST = 60, 28


# ---------------------------------------------------------------- materials
def _brick(name, scan, tile, color, **kw):
    return mat(name, scan, tile, color, (0.45, 1.0), normal=1.3, dirt=0.45, stain=0.5, stain_scale=0.45, low=0.35, **kw)


BOOK = {
    "Brick soot": lambda n: _brick(n, "brick_wall_006", 2.15, (0.082, 0.042, 0.033)),
    "Brick red": lambda n: _brick(n, "brick_wall_006", 2.15, (0.150, 0.056, 0.036)),
    "Brick buff": lambda n: _brick(n, "factory_brick", 1.05, (0.150, 0.105, 0.068)),
    "Brick common": lambda n: _brick(n, "church_bricks_03", 2.2, (0.088, 0.066, 0.055)),
    "Brownstone": lambda n: mat(n, "concrete_wall_004", 2.2, (0.118, 0.066, 0.043), (0.35, 1.0), normal=1.5, dirt=0.5, wear=0.12, stain=0.45, stain_scale=0.5, low=0.35),
    "Limestone": lambda n: mat(n, "concrete_wall_004", 2.4, (0.245, 0.218, 0.170), (0.35, 1.0), normal=1.5, dirt=0.55, wear=0.1, stain=0.5, stain_scale=0.4, low=0.35),
    "Dressed stone": lambda n: mat(n, "concrete_wall_007", 1.7, (0.205, 0.180, 0.140), (0.35, 1.0), normal=1.4, dirt=0.6, wear=0.2, stain=0.55, stain_scale=0.8),
    "Granite": lambda n: mat(n, "granite_tile", 2.4, (0.062, 0.060, 0.060), (0.08, 0.55), normal=0.5, coat=0.35, dirt=0.4, wear=0.15, stain=0.35, low=0.25),
    "Stucco cream": lambda n: mat(n, "painted_plaster_wall", 2.6, (0.330, 0.275, 0.195), (0.4, 1.0), normal=1.2, dirt=0.5, stain=0.5, stain_scale=0.35, low=0.5),
    "Stucco blue": lambda n: mat(n, "blue_plaster_weathered", 2.8, (0.085, 0.140, 0.150), (0.4, 1.0), normal=1.2, dirt=0.5, stain=0.5, stain_scale=0.35, low=0.5),
    "Stucco red": lambda n: mat(n, "red_plaster_weathered", 2.8, (0.220, 0.095, 0.060), (0.4, 1.0), normal=1.2, dirt=0.5, stain=0.5, stain_scale=0.35, low=0.5),
    "Concrete": lambda n: mat(n, "concrete_wall_007", 2.8, (0.170, 0.165, 0.150), (0.35, 0.95), normal=1.0, dirt=0.5, wear=0.05, stain=0.55, stain_scale=0.4, low=0.35),
    "Clapboard": lambda n: mat(n, "weathered_planks", 3.0, (0.180, 0.195, 0.190), (0.35, 1.0), normal=0.35, dirt=0.5, wear=0.2, stain=0.45, stain_scale=0.5, low=0.4),
    "Corrugated": lambda n: mat(n, "box_profile_metal_sheet", 2.2, (0.085, 0.100, 0.100), (0.25, 0.9), metal=0.25, normal=1.6, dirt=0.45, stain=0.65, stain_scale=0.7, low=0.4),
    "Slate": lambda n: mat(n, "grey_roof_tiles_02", 2.4, (0.050, 0.054, 0.062), (0.12, 0.7), normal=1.7, coat=0.25, dirt=0.4, stain=0.5, stain_scale=0.5),
    "Tar roof": lambda n: mat(n, "tarred_gravel", 2.5, (0.032, 0.033, 0.035), (0.08, 0.8), normal=1.0, coat=0.3, dirt=0.4, stain=0.7, stain_scale=0.3),
    "Paint cream": lambda n: mat(n, "painted_plaster_wall", 1.0, (0.360, 0.325, 0.245), (0.2, 0.7), normal=0.6, coat=0.1, dirt=0.6, wear=-0.25, stain=0.4, stain_scale=2.2),
    "Paint dark": lambda n: mat(n, "painted_plaster_wall", 1.0, (0.022, 0.030, 0.028), (0.15, 0.6), normal=0.6, coat=0.2, dirt=0.4, wear=0.6, stain=0.4, stain_scale=2.2),
    "Paint colour": lambda n: mat(n, "painted_plaster_wall", 1.0, (0.110, 0.022, 0.016), (0.15, 0.6), normal=0.6, coat=0.25, dirt=0.5, wear=0.35, stain=0.4, stain_scale=2.2),
    "Ironwork": lambda n: mat(n, "rusty_metal_04", 0.9, (0.022, 0.019, 0.018), (0.2, 0.75), metal=0.5, normal=0.9, coat=0.2, dirt=0.4, wear=0.5, stain=0.5, stain_scale=2.0),
    "Zinc": lambda n: mat(n, "rusty_metal_sheet", 1.8, (0.120, 0.128, 0.132), (0.2, 0.7), metal=0.7, normal=0.6, dirt=0.5, wear=0.2, stain=0.5, stain_scale=1.2),
    "Verdigris": lambda n: mat(n, "green_metal_rust", 1.6, (0.055, 0.110, 0.088), (0.25, 0.8), metal=0.2, normal=0.8, dirt=0.6, wear=0.2, stain=0.6, stain_scale=1.0),
    "Old timber": lambda n: mat(n, "weathered_planks", 1.6, (0.070, 0.052, 0.038), (0.35, 1.0), normal=1.6, dirt=0.5, wear=0.2, stain=0.4, stain_scale=1.2, low=0.3),
    "Curtain lit": lambda n: mat(n, "hessian_230", 0.32, (1.0, 0.40, 0.075), 0.95, normal=0.4, dirt=0.75, stain=0.35, stain_scale=1.6, emit=(0.9, "night")),
    "Window glass": lambda n: glass(n, (0.90, 0.95, 0.93), dirt=0.12, rough=0.035, rain=True),
}
_WASHED = {"Brick soot", "Brick red", "Brick buff", "Brick common", "Brownstone", "Limestone", "Dressed stone", "Stucco cream", "Stucco blue", "Stucco red", "Concrete", "Clapboard", "Corrugated", "Verdigris"}


def M(name):
    """A material of the kit by name, made the first time it is asked for."""
    if name in MATS:
        return bpy.data.materials[name]
    m = BOOK[name](name)
    if name in _WASHED:
        _weather(m)
    return m


def _weather(m, soot=0.62, wash=0.42):
    """Rain keeps open walls clean and leaves the soot under everything that juts out; below that it runs down in streaks.
    It goes into the same painted-in map as the rest of the wear, so the game needs nothing new."""
    g = Graph.__new__(Graph)
    g.mat, g.t = m, m.node_tree
    g.geo = next(n for n in g.t.nodes if n.type == "NEW_GEOMETRY")
    g.pos = g.geo.outputs["Position"]
    keep = g.t.nodes["VARY"]
    half = keep.inputs[0].links[0].from_node
    was = half.inputs[0].links[0].from_socket
    up = g.node("VectorMath", {0: g.geo.outputs["Normal"], 1: (0, 0, 1.6)}, operation="ADD").outputs[0]
    up = g.node("VectorMath", {0: up}, operation="NORMALIZE").outputs[0]
    over = g.node("AmbientOcclusion", {"Distance": 1.5, "Normal": up}, samples=8).outputs["AO"]
    over = g.fit(over, 0.95, 0.45)
    runs = g.fit(g.noise(1.0, 6, 0.62, g.stretch((5.5, 5.5, 0.32))), 0.36, 0.66)
    fine = g.fit(g.noise(1.0, 5, 0.6, g.stretch((17, 17, 0.7))), 0.42, 0.66)
    a = g.mul(over, g.add(0.55, g.mul(runs, 0.45)))
    b = g.mul(g.mul(runs, fine), wash)
    new = g.mul(was, g.mul(g.sub(1.0, g.mul(a, soot)), g.sub(1.0, b)))
    for n in list(g.t.nodes):
        if n.type == "COMBINE_COLOR" and n != keep and n.inputs[0].links and n.inputs[0].links[0].from_socket == was:
            for i in range(3):
                g.t.links.new(new, n.inputs[i])
    g.t.links.new(new, half.inputs[0])


# ---------------------------------------------------------------- many small parts, one mesh for each material
_PAIR = np.array([(1, 2), (0, 2), (0, 1)])
COUNT = {}                               # triangles made, by reach (0: always drawn)


class Soup:
    """Collects parts as arrays. flush() makes one object for each material and reach. x right, -Y to the street, z up."""

    def __init__(s, seed=0):
        s.parts, s.m, s.bend, s.reach = {}, np.eye(4), None, 0
        s.rng = random.Random(seed)

    # --- where
    def turn(s, x=0.0, y=0.0, z=0.0, yaw=0.0):
        """with s.turn(...): parts land there."""
        return _Turn(s, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"))

    def near(s, metres):
        return _Near(s, metres)

    # --- what
    def add(s, m, v, f, off=None, turn=0, uv=None):
        """v (n, 3), f (m, 4) seen from outside anticlockwise, a triangle ends in -1. off: shift of the scan, None for a random one."""
        v = np.asarray(v, np.float64).reshape(-1, 3)
        f = np.asarray(f, np.int64).reshape(-1, 4)
        if not len(f):
            return
        if uv is None:
            tri = f[:, 3] < 0
            a, b, c, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]], v[np.where(tri, f[:, 0], f[:, 3])]
            n = np.abs(np.cross(c - a, d - b))
            pr = _PAIR[n.argmax(1)]
            p = v[np.where(f < 0, 0, f)]                      # m, 4, 3
            if off is None:
                off = (s.rng.random() * 7, s.rng.random() * 7, s.rng.random() * 7)
            p = p + np.asarray(off)
            uv = np.take_along_axis(p, np.repeat(pr[:, None, :], 4, 1), 2)
            if turn:
                uv = uv[..., ::-1]
            uv = uv / (MATS.get(m, {}).get("tile") or (M(m) and MATS[m].get("tile", 1.0)) or 1.0)
        if s.bend:
            r = s.bend
            a = v[:, 0] / r
            v = np.stack([np.sin(a) * (r - v[:, 1]), r - np.cos(a) * (r - v[:, 1]), v[:, 2]], 1)
        v = v @ s.m[:3, :3].T + s.m[:3, 3]
        s.parts.setdefault((m, s.reach), []).append((v, f, np.asarray(uv, np.float32).reshape(-1, 4, 2)))

    def quad(s, m, a, b, c, d, **k):
        s.add(m, (a, b, c, d), ((0, 1, 2, 3),), **k)

    def box(s, m, x0, x1, y0, y1, z0, z1, skip="", **k):
        """skip: faces nobody sees, of f(ront) k(back) l r t b."""
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        q = dict(f=(0, 1, 5, 4), k=(2, 3, 7, 6), l=(3, 0, 4, 7), r=(1, 2, 6, 5), t=(4, 5, 6, 7), b=(3, 2, 1, 0))
        s.add(m, v, [q[c] for c in q if c not in skip], **k)

    def block(s, m, x0, x1, y0, y1, z0, z1, c=0.012, skip="", **k):
        """A box against the wall behind it with its front edges taken off."""
        v = [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), (x0, y0 + c, z0), (x1, y0 + c, z0), (x1, y0 + c, z1), (x0, y0 + c, z1),
             (x0 + c, y0, z0 + c), (x1 - c, y0, z0 + c), (x1 - c, y0, z1 - c), (x0 + c, y0, z1 - c)]
        f = [(8, 9, 10, 11), (4, 5, 9, 8), (5, 6, 10, 9), (6, 7, 11, 10), (7, 4, 8, 11)]
        f += [q for n, q in dict(b=(0, 1, 5, 4), r=(1, 2, 6, 5), t=(2, 3, 7, 6), l=(3, 0, 4, 7)).items() if n not in skip]
        s.add(m, v, f, **k)

    def prism(s, m, poly, t0, t1, axis="y", ends=True, sides=True, **k):
        """A flat shape pushed out. axis y: poly is (x, z). axis x: poly is (y, z). axis z: poly is (x, y). Any winding."""
        p = [tuple(q) for q in poly]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
        if area < 0:
            p = p[::-1]
        n = len(p)
        put = dict(y=lambda a, b, t: (a, t, b), x=lambda a, b, t: (t, a, b), z=lambda a, b, t: (a, b, t))[axis]
        lo, hi = (t1, t0) if axis == "y" else (t0, t1)        # hi: the end the anticlockwise shape faces
        v = [put(a, b, hi) for a, b in p] + [put(a, b, lo) for a, b in p]
        f = []
        if ends:
            t = [(0, i, i + 1) for i in range(1, n - 1)] if _convex(p) else _tess(p)
            f += [(a, b, c, -1) for a, b, c in t] + ([(a + n, c + n, b + n, -1) for a, b, c in t] if ends == 2 else [])
        if sides:
            f += [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)]
        s.add(m, v, f, **k)

    def flat(s, m, poly, y, **k):
        """A shape (x, z) facing the street."""
        s.prism(m, poly, y, y + 1, sides=False, **k)

    def ring(s, m, outer, inner, y0, y1, out=None, **k):
        """A frame between two closed outlines (x, z), anticlockwise: its front at y0 and its inside back to y1. out: also the outside back to that y."""
        n = len(outer)
        v = [(a, y0, b) for a, b in outer] + [(a, y0, b) for a, b in inner] + [(a, y1, b) for a, b in inner]
        f = []
        for i in range(n):
            j = (i + 1) % n
            f += [(i, j, j + n, i + n), (i + n, j + n, j + 2 * n, i + 2 * n)]
        if out is not None:
            v += [(a, out, b) for a, b in outer]
            f += [((i + 1) % n, i, i + 3 * n, (i + 1) % n + 3 * n) for i in range(n)]
        s.add(m, v, f, **k)

    def reveal(s, m, outline, y0, y1, bottom=True, off=(0, 0, 0)):
        """The sides of a hole in a wall."""
        if s.bend and len(outline) == 4:                       # follow the drum, or a sliver of night shows over the window
            q = np.linspace(0, 1, 5)[:-1]
            (a, c), (b, _), (_, d) = outline[0], outline[1], outline[2]
            outline = ([(a + (b - a) * t, c) for t in q] if bottom else [(a, c)]) + [(b, c)] + [(b + (a - b) * t, d) for t in q] + [(a, d)]
        n = len(outline)
        v = [(a, y0, b) for a, b in outline] + [(a, y1, b) for a, b in outline]
        s.add(m, v, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(0 if bottom else 1, n)], off=off)

    def arch(s, m, pts, t, y0, y1, ends=True, **k):
        """A moulding of thickness t round the outside of an open line of (x, z) that runs right to left over the top."""
        p = np.array(pts, float)
        d = np.gradient(p, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        o = p + np.stack([d[:, 1], -d[:, 0]], 1) * t
        n = len(p)
        v = [(a, y0, b) for a, b in p] + [(a, y0, b) for a, b in o] + [(a, y1, b) for a, b in o] + [(a, y1, b) for a, b in p]
        f = []
        for i in range(n - 1):
            f += [(i + n, i + 1 + n, i + 1, i), (i + 1 + n, i + n, i + 2 * n, i + 1 + 2 * n), (i, i + 1, i + 1 + 3 * n, i + 3 * n)]
        if ends:
            f += [(0, 3 * n, 2 * n, n), (n - 1, 2 * n - 1, 3 * n - 1, 4 * n - 1)]
        s.add(m, v, f, **k)

    def sweep(s, m, path, profile, caps=True, closed=False, turn=0, off=None):
        """A moulding (out, z), bottom to top, along a plan walked left to right as the street sees it."""
        p = [Vector(q[:2]) for q in path]
        n, k = len(p), len(profile)
        out = []
        for i in range(n):
            a = p[(i - 1) % n] if closed or i else p[0]
            b = p[(i + 1) % n] if closed or i < n - 1 else p[-1]
            ns = []
            for u, w in ((a, p[i]), (p[i], b)):
                d = w - u
                if d.length > 1e-6:
                    ns.append(Vector((d.y, -d.x)).normalized())
            t = sum(ns, Vector((0, 0))).normalized()
            out.append(t / max(0.3, t.dot(ns[0])))
        v = [(q.x + o.x * e, q.y + o.y * e, z) for q, o in zip(p, out) for e, z in profile]
        run = [0.0]
        for a, b in zip(p, p[1:] + p[:1]):
            run.append(run[-1] + (b - a).length)
        up = [0.0]
        for a, b in zip(profile, profile[1:]):
            up.append(up[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        off = off if off is not None else (s.rng.random() * 7, s.rng.random() * 7)
        t = MATS.get(m, {}).get("tile") or (M(m) and MATS[m].get("tile", 1.0)) or 1.0
        f, uv = [], []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for h in range(k - 1):
                f.append((i * k + h, j * k + h, j * k + h + 1, i * k + h + 1))
                q = [(run[i], up[h]), (run[i + 1], up[h]), (run[i + 1], up[h + 1]), (run[i], up[h + 1])]
                uv.append([((b + off[1]) / t, (a + off[0]) / t) if turn else ((a + off[0]) / t, (b + off[1]) / t) for a, b in q])
        s.add(m, v, f, uv=uv)
        if caps and not closed:
            ring = [tuple(q) for q in profile]
            if len(ring) > 2:
                tri = _tess(ring)
                for i, start in ((0, True), (n - 1, False)):          # from before the start of the walk, out is to the right
                    s.add(m, v[i * k:i * k + k], [(a, b, c, -1) if start else (a, c, b, -1) for a, b, c in tri])

    def tube(s, m, pts, r, sides=6, caps=False, closed=False, **k):
        p = np.array(pts, float)
        n = len(p)
        d = np.empty_like(p)
        for i in range(n):
            a, b = (p[(i - 1) % n], p[(i + 1) % n]) if closed else (p[max(0, i - 1)], p[min(n - 1, i + 1)])
            d[i] = b - a
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        ref = np.array([0.0, 0, 1]) if abs(d[0, 2]) < 0.9 else np.array([1.0, 0, 0])
        v = []
        for i in range(n):
            a = np.cross(d[i], ref)
            if np.linalg.norm(a) < 1e-3:
                a = np.cross(d[i], (0.3, 1, 0.1))
            a /= np.linalg.norm(a)
            b = np.cross(d[i], a)
            ref = -b
            for q in np.arange(sides) * 2 * math.pi / sides:
                v.append(p[i] + r * (a * math.cos(q) + b * math.sin(q)))
        f = []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for q in range(sides):
                w = (q + 1) % sides
                f.append((i * sides + q, i * sides + w, j * sides + w, j * sides + q))
        if caps:
            f += [(0, w + 1, w, -1) for w in range(1, sides - 1)] + [((n - 1) * sides, (n - 1) * sides + w, (n - 1) * sides + w + 1, -1) for w in range(1, sides - 1)]
        s.add(m, v, f, **k)

    def lathe(s, m, x, y, profile, sides=12, **k):
        """profile (radius, z), bottom to top."""
        a = np.arange(sides) * 2 * math.pi / sides
        v = [(x + r * math.cos(q), y + r * math.sin(q), z) for r, z in profile for q in a]
        f = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(len(profile) - 1) for i in range(sides)]
        s.add(m, v, f, **k)

    def wall(s, m, x0, x1, z0, z1, holes=(), y=0.0, cut=0.0, off=(0, 0, 0), slope=None):
        """A flat wall with holes [(x0, x1, z0, z1, rise)], as few faces as will do. cut: also split every so many metres (to be bent)."""
        xs, zs = {round(x0, 4), round(x1, 4)}, {round(z0, 4), round(z1, 4)}
        hs = [(round(max(h[0], x0), 4), round(min(h[1], x1), 4), round(max(h[2], z0), 4), round(min(h[3], z1), 4), h[4] if len(h) > 4 else 0) for h in holes if h[0] < x1 and h[1] > x0 and h[2] < z1 and h[3] > z0]
        for h in hs:
            xs |= {h[0], h[1]}; zs |= {h[2], h[3]}
        if cut:
            xs |= {round(x, 4) for x in np.linspace(x0, x1, max(2, int((x1 - x0) / cut) + 1))}
        xs, zs = sorted(xs), sorted(zs)
        full = np.ones((len(zs) - 1, len(xs) - 1), bool)
        cx, cz = (np.array(xs[1:]) + xs[:-1]) / 2, (np.array(zs[1:]) + zs[:-1]) / 2
        for h in hs:
            full[np.ix_((cz > h[2]) & (cz < h[3]), (cx > h[0]) & (cx < h[1]))] = False
        v, f = [], []

        def put(a, b, c, d):
            n = len(v)
            v.extend([(a, y, c), (b, y, c), (b, y, d), (a, y, d)]); f.append((n, n + 1, n + 2, n + 3))
        left = full.copy()
        for i in range(len(zs) - 1):
            j = 0
            while j < len(xs) - 1:
                if not left[i, j]:
                    j += 1
                    continue
                e = j + 1
                while not cut and e < len(xs) - 1 and left[i, e]:
                    e += 1
                t = i + 1
                while t < len(zs) - 1 and left[t, j:e].all() and (cut or ((j == 0 or not left[t, j - 1]) and (e == len(xs) - 1 or not left[t, e]))):
                    t += 1
                left[i:t, j:e] = False
                put(xs[j], xs[e], zs[i], zs[t])
                j = e
        for h in hs:
            if h[4] > 0:
                o = _over(h[0], h[1], h[3], h[4])          # right to left
                for a, b in zip(o, o[1:]):
                    n = len(v)
                    v.extend([(b[0], y, b[1]), (a[0], y, a[1]), (a[0], y, h[3]), (b[0], y, h[3])])
                    f.append((n, n + 1, n + 2, n + 3))
        s.add(m, v, f, off=off)

    def pane(s, x, y, z, w, h, room="home", level=1.0, pick=None, sill=0.85, room_w=3.6):
        o = CT.room_pane(x, y, z, w, h, room, pick, level, room_w, sill, rng=s.rng)
        d = o.data
        v = np.empty(12, np.float32); d.vertices.foreach_get("co", v)
        uv = np.empty(8, np.float32); d.uv_layers["Tile"].data.foreach_get("uv", uv)
        bpy.data.objects.remove(o); bpy.data.meshes.remove(d)
        s.add("Rooms", v, ((0, 1, 2, 3),), uv=uv)

    # --- done
    def flush(s, name="Facade"):
        out = []
        for (m, reach), parts in s.parts.items():
            nv = np.cumsum([0] + [len(p[0]) for p in parts])
            v = np.concatenate([p[0] for p in parts]).astype(np.float32)
            f = np.concatenate([np.where(p[1] < 0, -1, p[1] + n) for p, n in zip(parts, nv)])
            uv = np.concatenate([p[2] for p in parts])
            use = f >= 0
            count = use.sum(1)
            d = bpy.data.meshes.new(name)
            d.vertices.add(len(v)); d.vertices.foreach_set("co", v.ravel())
            d.loops.add(int(count.sum())); d.loops.foreach_set("vertex_index", f[use].astype(np.int32))
            d.polygons.add(len(f)); d.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(count)[:-1]]).astype(np.int32))
            d.materials.append(M(m) if m in BOOK else bpy.data.materials[m])
            d.update(calc_edges=True)
            d.uv_layers.new(name="Tile").data.foreach_set("uv", uv[use].ravel())
            d.shade_smooth()
            d.set_sharp_from_angle(angle=math.radians(38))
            o = K.lib.put(d, f"{name} {m}")
            o["own"] = True
            if reach:
                o["reach"] = float(reach)
            COUNT[reach] = COUNT.get(reach, 0) + int((count - 2).sum())
            out.append(o)
        s.parts = {}
        return out


class _Turn:
    def __init__(t, s, m):
        t.s, t.m = s, np.array(m)

    def __enter__(t):
        t.was = t.s.m, t.s.bend
        if t.s.bend:                       # a small thing on a bent wall: stand it on the arc first
            r, (x, y, z) = t.s.bend, t.m[:3, 3]
            a = x / r
            t.m = np.array(Matrix.Translation((math.sin(a) * (r - y), r - math.cos(a) * (r - y), z)) @ Matrix.Rotation(a, 4, "Z")) @ np.block([[t.m[:3, :3], np.zeros((3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]])
            t.s.bend = None
        t.s.m = t.s.m @ t.m
        return t.s

    def __exit__(t, *_):
        t.s.m, t.s.bend = t.was


class _Same:
    def __enter__(n):
        return n

    def __exit__(n, *_):
        pass


_Always = _Same()


class _Near:
    def __init__(n, s, metres):
        n.s, n.metres = s, metres

    def __enter__(n):
        n.was, n.s.reach = n.s.reach, n.metres if not n.s.reach else min(n.metres, n.s.reach)

    def __exit__(n, *_):
        n.s.reach = n.was


def piece(f):
    """Every part can be used two ways: inside a building (first argument a Soup), or by itself, at the origin of whatever `with` it stands in."""
    @functools.wraps(f)
    def g(*a, seed=0, **k):
        if a and isinstance(a[0], Soup):
            return f(*a, **k)
        s = Soup(seed)
        r = f(s, *a, **k)
        s.flush(f.__name__.capitalize().replace("_", " "))
        return r
    return g


def _tess(p):
    """Triangles of a flat shape, all anticlockwise."""
    out = []
    for a, b, c in tessellate_polygon([[Vector((q[0], q[1], 0)) for q in p]]):
        k = _area([p[a], p[b], p[c]])
        if abs(k) > 1e-9:
            out.append((a, b, c) if k > 0 else (a, c, b))
    return out


def _area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def _convex(p):
    n = len(p)
    return all((p[(i + 1) % n][0] - p[i][0]) * (p[(i + 2) % n][1] - p[(i + 1) % n][1]) - (p[(i + 1) % n][1] - p[i][1]) * (p[(i + 2) % n][0] - p[(i + 1) % n][0]) > -1e-7 for i in range(n))


def _over(x0, x1, top, rise, n=None):
    """The curve of an arch, right to left."""
    a = (x1 - x0) / 2
    r = (a * a + rise * rise) / (2 * rise)
    q = math.asin(min(1, a / r)) if rise <= a else math.pi - math.asin(min(1, a / r))
    n = n or (8 if rise > a * 0.6 else 6)
    c = (x0 + x1) / 2
    return [(float(c + r * math.sin(t)), float(top - r + r * math.cos(t))) for t in np.linspace(q, -q, n + 1)]


def _outline(x0, x1, z0, z1, rise=0.0, n=None):
    """Anticlockwise from bottom left."""
    if rise <= 0:
        return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    return [(x0, z0), (x1, z0)] + _over(x0, x1, z1, rise, n)


def _inset(p, d):
    q = np.array(p, float)
    a, b = q - np.roll(q, 1, 0), np.roll(q, -1, 0) - q
    na, nb = (np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9) for e in (a, b))
    m = na + nb
    m /= np.maximum((m * na).sum(1, keepdims=True), 0.4)
    return [tuple(e) for e in q + m * d]


# ---------------------------------------------------------------- what is seen through a window
def _cloth(s, m, x0, x1, z0, z1, y, folds=0.16, deep=0.026):
    n = max(1, round((x1 - x0) / folds)) * 2
    r, ph = s.rng, s.rng.random() * 6
    v = []
    for j, z in enumerate((z0 + r.uniform(0, 0.03), z1)):
        for i in range(n + 1):
            v.append((x0 + (x1 - x0) * i / n, y + deep * math.sin(math.pi * i + ph * 0) * (1 if i % 2 else -1) * (0.6 + 0.4 * math.sin(i * 1.7 + ph)) * (1.0 if j == 0 else 0.7) + deep * (i % 2) * 1.4, z))
    s.add(m, v, [(i, i + 1, i + n + 2, i + n + 1) for i in range(n)])


def _inside(s, x, z, w, h, y, lit, room="home", dress=None):
    """Room, curtains and blinds behind an opening whose glass is at y."""
    r = s.rng
    lit = r.random() < 0.25 if lit is None else lit
    level = (r.choice((0.75, 1.0, 1.0, 1.25, 1.5)) if lit is True else float(lit)) if lit else 0.0
    e = 0.10
    s.pane(x, y + 0.15, z - 0.05, w + 2 * e, h + 0.10, room, level)
    s.quad("Paint cream", (x - w / 2 - e, y - 0.02, z + 0.012), (x + w / 2 + e, y - 0.02, z + 0.012), (x + w / 2 + e, y + 0.152, z + 0.012), (x - w / 2 - e, y + 0.152, z + 0.012))
    m = "Curtain lit" if lit else "Paint cream"
    if dress is None:
        dress = r.choices(("curtains", "closed", "blind", "both", "bare"), (4, 1.6, 3, 1.2, 2.2) if lit else (3, 2.4, 4, 1, 4))[0] if room == "home" else r.choices(("blind", "bare", "slats"), (2, 4, 3))[0]
    if dress in ("curtains", "both"):
        a, b = r.uniform(0.14, 0.3) * w, r.uniform(0.14, 0.3) * w
        _cloth(s, m, x - w / 2 - 0.02, x - w / 2 + a, z, z + h, y + 0.06)
        _cloth(s, m, x + w / 2 - b, x + w / 2 + 0.02, z, z + h, y + 0.06)
    if dress == "closed":
        gap = r.uniform(-0.06, 0.05) + x
        _cloth(s, m, x - w / 2 - 0.02, gap - r.uniform(-0.02, 0.03), z, z + h, y + 0.06, 0.19)
        _cloth(s, m, gap, x + w / 2 + 0.02, z, z + h, y + 0.07, 0.19)
    if dress in ("blind", "both"):
        k, t = r.choice((0.25, 0.35, 0.5, 0.5, 0.62, 0.8)) * h, r.choice((0, 0, 0.012, -0.03, 0.05)) * w
        c = z + h - k
        s.quad(m, (x - w / 2, y + 0.035, c - t), (x + w / 2, y + 0.035, c + t), (x + w / 2, y + 0.035, z + h), (x - w / 2, y + 0.035, z + h))
        if not s.reach:
            with s.near(FINE):
                s.tube("Paint cream", [(x - w / 2, y + 0.03, c - t), (x + w / 2, y + 0.03, c + t)], 0.011, 4)
                s.tube("Paint cream", [(x + t, y + 0.028, c), (x + t, y + 0.028, c - 0.09)], 0.004, 3)
    if dress == "slats":
        k = r.choice((0.3, 0.55, 0.8, 1.0)) * h
        s.quad("Zinc" if not lit else "Curtain lit", (x - w / 2, y + 0.05, z + h - k), (x + w / 2, y + 0.05, z + h - k + r.choice((0, 0, 0.05))), (x + w / 2, y + 0.05, z + h), (x - w / 2, y + 0.05, z + h))


def _glass(s, x0, x1, z0, z1, y, wave=0.005):
    """Old panes never sit quite flat, so each throws the lamps back a little differently."""
    r = s.rng
    s.quad("Window glass", *[(a, y + r.uniform(-wave, wave), b) for a, b in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))])


def _bar(s, m, a, b, y, w=0.020, d=0.016):
    """A glazing bar from a to b (x, z), moulded to a blunt nose."""
    (x0, z0), (x1, z1) = a, b
    n = math.hypot(x1 - x0, z1 - z0)
    if n < 0.03:
        return
    px, pz = -(z1 - z0) / n * w / 2, (x1 - x0) / n * w / 2
    v = []
    for x, z in (a, b):
        v += [(x - px, y + d, z - pz), (x - px * 0.4, y, z - pz * 0.4), (x + px * 0.4, y, z + pz * 0.4), (x + px, y + d, z + pz)]
    s.add(m, v, [(i, i + 4, i + 5, i + 1) for i in range(3)])


@piece
def window(s, x=0.0, z=0.0, w=1.0, h=1.8, kind="sash", rise=0.0, frame="Paint cream", lit=None, room="home", depth=0.16, bars="2/2", dress=None, open=None, plain=False, dark=False):
    y, r = depth, s.rng
    x0, x1, z1 = x - w / 2, x + w / 2, z + h
    if kind == "steel":
        return _steel(s, x0, x1, z, z1, rise, frame, lit, room, y, plain)
    if kind == "three":                                        # a wide light between two narrow ones
        a = w * 0.23
        for c, q, k in ((x0 + a / 2, a, "sash"), (x, w - 2 * a - 0.24, "fixed"), (x1 - a / 2, a, "sash")):
            window(s, c, z, q, h, k, 0, frame, lit, room, depth, "1/1", dress, None, plain)
        for c in (x0 + a + 0.06, x1 - a - 0.06):
            s.box(frame, c - 0.06, c + 0.06, y - 0.05, y + 0.1, z, z1, "ktb")
        return
    if kind == "ribbon":
        return _ribbon(s, x0, x1, z, z1, frame, lit, room, y)
    o = _outline(x0, x1, z, z1, rise)
    fw = 0.055 if kind != "fixed" else 0.05
    i = _inset(o, fw)
    n = len(o)
    if rise or plain:
        s.add(frame, [(a, y, b) for a, b in o] + [(a, y, b) for a, b in i], [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)])
        with s.near(FINE):
            s.reveal(frame, i, y, y + 0.07, off=None)
    else:
        s.ring(frame, o, i, y, y + 0.07)
    a0, a1, c0, c1 = x0 + fw, x1 - fw, z + fw, z1 - fw
    if kind == "sash":
        mid = c0 + (c1 - c0) * (0.5 if rise < w * 0.4 else 0.46)
        up = 0.0
        if open is None:
            open = not plain and r.random() < 0.09
        if open:
            up = r.uniform(0.07, 0.3) if open is True else open
        sw = 0.045
        # upper sash in front, lower one behind it
        top = [(a0, mid - 0.02), (a1, mid - 0.02)] + [q for q in i[2:]]
        low = _outline(a0, a1, c0 + up, mid + 0.025 + up)
        ji = _inset(i, 0.043)
        n = len(i)
        s.add(frame, [(a, y + 0.026, b) for a, b in i] + [(a, y + 0.026, b) for a, b in ji], [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(1 if up else 0, n)])
        s.quad(frame, (a0, y + 0.024, mid - 0.018), (a1, y + 0.024, mid - 0.018), (a1, y + 0.024, mid + 0.024), (a0, y + 0.024, mid + 0.024))
        if up:
            s.quad(frame, (a0, y + 0.052, c0 + up), (a1, y + 0.052, c0 + up), (a1, y + 0.052, c0 + up + 0.072), (a0, y + 0.052, c0 + up + 0.072))
        with s.near(70 if not plain else FINE - 15):
            s.ring(frame, top, _inset(top, sw), y + 0.016, y + 0.045)
            s.ring(frame, low, [(a0 + sw, c0 + up + 0.075), (a1 - sw, c0 + up + 0.075), (a1 - sw, mid - 0.018 + up), (a0 + sw, mid - 0.018 + up)], y + 0.0235, y + 0.078)
        _glass(s, a0 + 0.02, a1 - 0.02, c0 + up + 0.03, mid + up, y + 0.066)
        if rise:
            s.flat("Window glass", _inset(top, 0.02), y + 0.034)
        else:
            _glass(s, a0 + 0.02, a1 - 0.02, mid, c1 - 0.02, y + 0.034)
        if not plain:
            nu, nl = [int(q) for q in bars.split("/")]
            with s.near(70):
                for n, lo, hi, yy in ((nu, mid + 0.025, c1 - 0.045, y + 0.022), (nl, c0 + up + 0.075, mid - 0.018 + up, y + 0.054)):
                    cols = {1: 1, 2: 2, 4: 2, 6: 3, 9: 3}[n]
                    rows = n // cols
                    for q in range(1, cols):
                        c = a0 + sw + (a1 - a0 - 2 * sw) * q / cols
                        _bar(s, frame, (c, lo), (c, hi), yy)
                    for q in range(1, rows):
                        c = lo + (hi - lo) * q / rows
                        _bar(s, frame, (a0 + sw, c), (a1 - sw, c), yy)
            with s.near(FINEST):
                for c in (a0 + 0.02, a1 - 0.02):              # the horns of the upper sash, and the bead that holds both in
                    s.prism(frame, [(c - 0.02, mid - 0.02), (c + 0.02, mid - 0.02), (c + 0.008, mid - 0.075), (c - 0.008, mid - 0.075)], y + 0.02, y + 0.05)
                s.ring(frame, _inset(o, fw - 0.012), _inset(o, fw + 0.004), y - 0.012, y + 0.02, out=y)
                s.box("Ironwork", x - 0.03, x + 0.03, y + 0.045, y + 0.06, mid + 0.026 + up, mid + 0.045 + up, "k")
                for c in (x - w * 0.22, x + w * 0.22):
                    s.box("Ironwork", c - 0.025, c + 0.025, y + 0.038, y + 0.051, c0 + up + 0.02, c0 + up + 0.035, "k")
        gy = y + 0.07
    elif kind in ("casement", "french"):
        t = c1 - max(0.38, h * 0.2) if h > 1.7 and rise < 0.3 else None
        if t:
            s.box(frame, a0, a1, y - 0.012, y + 0.06, t - 0.035, t + 0.035, "klr")
            _glass(s, a0, a1, t + 0.03, c1, y + 0.04)
        hi = t - 0.035 if t else None
        leaves = ((a0, x), (x, a1))
        for q, (b0, b1) in enumerate(leaves):
            if t or not rise:
                p = _outline(b0, b1, c0, hi if t else c1)
            else:                                              # each leaf takes half of the arch
                p = [(b0, c0), (b1, c0)] + ([e for e in i[2:] if e[0] <= x + 1e-6] if q == 0 else [e for e in i[2:] if e[0] >= x - 1e-6])
                p = [(b0, c0), (b1, c0)] + ([(x, c1)] if q == 0 else []) + [e for e in p[2:] if abs(e[0] - x) > 1e-3] + ([(x, c1)] if q else [])
            foot = 0.42 if kind == "french" else 0.0
            n = _inset(p, 0.05)
            if foot:
                n = [(n[0][0], n[0][1] + foot), (n[1][0], n[1][1] + foot)] + n[2:]
            s.ring(frame, p, n, y + 0.012, y + 0.045)
            s.flat("Window glass", _inset(p, 0.02), y + 0.036) if not t and rise else _glass(s, b0 + 0.02, b1 - 0.02, c0 + foot, (hi if t else c1) - 0.02, y + 0.036)
            if not plain:
                with s.near(70):
                    lo, up_ = n[0][1], (hi if t else c1 - rise) - 0.05
                    k = max(2, round((up_ - lo) / 0.42))
                    for j in range(1, k):
                        c = lo + (up_ - lo) * j / k
                        _bar(s, frame, (b0 + 0.05, c), (b1 - 0.05, c), y + 0.018)
                    if foot:
                        s.block(frame, b0 + 0.09, b1 - 0.09, y + 0.002, y + 0.013, c0 + 0.09, c0 + foot - 0.02, 0.01)
                with s.near(FINEST):
                    c = b0 if q == 0 else b1
                    for e in (c0 + 0.2, (hi or c1 - rise) - 0.2):
                        s.tube("Ironwork", [(c, y + 0.006, e - 0.04), (c, y + 0.006, e + 0.04)], 0.008, 5)
        with s.near(FINEST):
            s.tube("Ironwork", [(x + 0.02, y - 0.004, c0 + h * 0.38), (x + 0.02, y - 0.004, c0 + h * 0.38 + 0.12)], 0.007, 5, caps=True)
        gy = y + 0.05
    else:                                                      # fixed
        s.flat("Window glass", _inset(o, 0.02), y + 0.03) if rise else _glass(s, x0, x1, z, z1, y + 0.03)
        gy = y + 0.04
    if dark:
        s.flat("Paint dark", o, gy + 0.05)
    else:
        _inside(s, x, z, w, h, gy, lit, room, dress)


def _steel(s, x0, x1, z0, z1, rise, frame, lit, room, y, plain=False):
    """A factory window: small panes in steel, some renewed, some painted out, a square of them on a pivot."""
    r, w, h = s.rng, x1 - x0, z1 - z0
    o = _outline(x0, x1, z0, z1, rise)
    s.ring(frame, o, _inset(o, 0.035), y, y + 0.05)
    nx, nz = max(2, round(w / 0.42)), max(2, round(h / 0.50))
    px, pz = w / nx, h / nz
    top = lambda x: _under(o, x)
    # stout bars in the shell, thin ones near by
    major = [k for k in range(1, nx) if k % 3 == 0 and nx - k > 1] or [nx // 2]
    for k in major:
        c = x0 + k * px
        s.box(frame, c - 0.022, c + 0.022, y - 0.004, y + 0.04, z0, top(c) - 0.01, "ktb")
    tz = z0 + (nz - max(1, nz // 3)) * pz
    s.box(frame, x0 + 0.02, x1 - 0.02, y - 0.002, y + 0.035, tz - 0.018, tz + 0.018, "klr")
    # a vent of 2 by 2 panes that tips out
    vx, vz = r.randrange(0, nx - 1), min(nz - 2, max(1, nz // 2 - 1))
    tip = r.choice((0, 0, 0, 0.16, 0.3)) if not plain and nz > 3 else 0
    a, b, c, d = x0 + vx * px, x0 + (vx + 2) * px, z0 + vz * pz, z0 + (vz + 2) * pz
    if tip:
        lean = lambda x, z, q=0.0: (x, y - 0.012 - tip * (d - z) + q, z + 0.04 * (d - z) * tip)
        v = [lean(*e) for e in ((a, c), (b, c), (b, d), (a, d))] + [lean(*e) for e in ((a + 0.035, c + 0.035), (b - 0.035, c + 0.035), (b - 0.035, d - 0.035), (a + 0.035, d - 0.035))]
        s.add(frame, v, [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)])
        s.add("Window glass", v[4:], ((0, 1, 2, 3),))
    # glass in pieces, each lying its own way
    cols = [0] + major + [nx]
    for i, j in zip(cols, cols[1:]):
        g0, g1 = x0 + i * px, x0 + j * px
        for lo, hi in ((z0, tz), (tz, z1 - rise)):
            if hi - lo > 0.05:
                _glass(s, g0, g1, lo, hi, y + 0.03, 0.009)
    if rise:
        s.flat("Window glass", _over(x0, x1, z1, rise), y + 0.03)
    for _ in range(0 if plain else r.choice((0, 1, 1, 2, 3))):          # panes that went and were made good
        i, j = r.randrange(nx), r.randrange(nz - 1)
        q0, q1, e0, e1 = x0 + i * px, x0 + (i + 1) * px, z0 + j * pz, min(z0 + (j + 1) * pz, z1 - rise)
        if e1 - e0 > 0.2 and not (tip and a - 0.01 < q0 < b and c - 0.01 < e0 < d):
            s.quad(r.choice(("Paint cream", "Paint dark", "Zinc", "Old timber")), (q0, y + 0.024, e0), (q1, y + 0.024, e0), (q1, y + 0.024, e1), (q0, y + 0.024, e1))
    if not plain:
        with s.near(75):
            for k in range(1, nx):
                if k not in major:
                    c_ = x0 + k * px
                    _bar(s, frame, (c_, z0 + 0.03), (c_, top(c_) - 0.02), y + 0.006, 0.026, 0.02)
            for k in range(1, nz):
                e = z0 + k * pz
                if abs(e - tz) > 0.05 and e < z1 - rise + 0.02:
                    _bar(s, frame, (x0 + 0.03, e), (x1 - 0.03, e), y + 0.008, 0.026, 0.02)
        with s.near(FINEST):
            if tip:
                s.tube("Ironwork", [lean((a + b) / 2, c + 0.02), ((a + b) / 2, y + 0.01, c + 0.05)], 0.007, 4)
            else:
                s.ring(frame, _outline(a, b, c, d), _inset(_outline(a, b, c, d), 0.03), y - 0.012, y + 0.01, out=y + 0.01)
    _inside(s, (x0 + x1) / 2, z0, w, h, y + 0.04, lit, room, None if not plain else "bare")


def _under(o, x):
    """Height of an outline's top above x."""
    p = o[2:]
    if len(p) == 2:
        return p[0][1]
    for (a, b), (c, d) in zip(p, p[1:]):
        if min(a, c) - 1e-6 <= x <= max(a, c) + 1e-6 and abs(a - c) > 1e-9:
            return b + (d - b) * (x - a) / (c - a)
    return max(b for a, b in p)


def _ribbon(s, x0, x1, z0, z1, frame, lit, room, y):
    """An office band: aluminium posts, a hopper under every other light, blinds as each clerk left them."""
    r = s.rng
    n = max(1, round((x1 - x0) / 1.25))
    p = (x1 - x0) / n
    t = z0 + (z1 - z0) * 0.32
    s.box(frame, x0, x1, y - 0.02, y + 0.06, z0, z0 + 0.05, "klrb"); s.box(frame, x0, x1, y - 0.02, y + 0.06, z1 - 0.05, z1, "klrt")
    for i in range(n + 1):
        c = min(max(x0 + i * p, x0 + 0.03), x1 - 0.03)
        s.box(frame, c - 0.03, c + 0.03, y - 0.045, y + 0.06, z0, z1, "ktb")
    on = 0
    for i in range(n):
        a, b = x0 + i * p, x0 + (i + 1) * p
        c = (a + b) / 2
        s.box(frame, a, b, y - 0.01, y + 0.05, t - 0.022, t + 0.022, "klr")
        _glass(s, a, b, t, z1 - 0.04, y + 0.02, 0.003)
        if r.random() < 0.16:
            q = r.uniform(0.05, 0.14)
            v = [(a + 0.05, y, z0 + 0.06), (b - 0.05, y, z0 + 0.06), (b - 0.05, y - q, t - 0.03), (a + 0.05, y - q, t - 0.03)]
            s.add("Window glass", v, ((0, 1, 2, 3),))
            with s.near(FINE):
                for e, f in zip(v, v[1:] + v[:1]):
                    s.tube(frame, [e, f], 0.016, 4)
        else:
            _glass(s, a, b, z0 + 0.04, t, y + 0.02, 0.003)
        if on <= 0:
            now = r.random() < (0.12 if lit is None else float(lit))
            on = r.choice((1, 2, 2, 3))
        on -= 1
        _inside(s, c, z0, p - 0.2, z1 - z0, y + 0.05, r.choice((1.0, 1.25, 1.5)) if now else 0, room, r.choice(("slats", "slats", "bare", "blind", "bare")))
    with s.near(FINEST):
        for i in range(n):
            s.box("Ironwork", x0 + (i + 0.5) * p - 0.04, x0 + (i + 0.5) * p + 0.04, y - 0.03, y - 0.01, t - 0.06, t - 0.045, "k")


# ---------------------------------------------------------------- what goes round a window
def _sill(s, x, z, w, m="Dressed stone", out=0.07, t=0.10, back=0.17, ends=0.07):
    """Sloped to throw the rain off, with a drip under its nose."""
    a, b = x - w / 2 - ends, x + w / 2 + ends
    if s.bend and w > 0.9:
        for i in range(4):
            _sill_piece(s, a + (b - a) * i / 4, a + (b - a) * (i + 1) / 4, z, m, out, t, back)
    else:
        _sill_piece(s, a, b, z, m, out, t, back)


def _sill_piece(s, a, b, z, m, out, t, back):
    v = [(q, y, e) for q in (a, b) for y, e in ((back, z + 0.036), (-out + 0.012, z + 0.007), (-out, z - 0.008), (-out, z - t), (0.0, z - t))]
    s.add(m, v, [(1, 6, 5, 0), (2, 7, 6, 1), (3, 8, 7, 2), (4, 9, 8, 3), (4, 3, 2, 1), (9, 6, 7, 8), (4, 1, 0, -1), (9, 5, 6, -1)])


def _lintel(s, x, z, w, m="Dressed stone", t=0.2, out=0.02, ends=0.10, key=False):
    a, b = x - w / 2 - ends, x + w / 2 + ends
    s.block(m, a, b, -out, 0.05, z, z + t, 0.012)
    if key:
        s.prism(m, [(x - 0.07, z - 0.015), (x + 0.07, z - 0.015), (x + 0.11, z + t + 0.05), (x - 0.11, z + t + 0.05)], -out - 0.035, 0.02)


def _voussoirs(s, x, z, w, rise, m, t=0.22, out=0.007):
    """The bricks or stones of an arch. z: top of the opening. Bricks: one band whose courses run round the arch, as they were laid."""
    if rise <= 0.02:                                           # a flat head: bricks on end
        rise = 0.02
    line = _over(x - w / 2, x + w / 2, z, rise, 24)
    long = sum(math.dist(a, b) for a, b in zip(line, line[1:]))
    c = np.array((x, z - (w * w / 4 + rise * rise) / (2 * rise)))
    if m.startswith("Brick"):
        o = np.array(_over(x - w / 2, x + w / 2, z, rise))
        n = len(o)
        q = o + (o - c) / np.linalg.norm(o - c, axis=1, keepdims=True) * t
        v = [(a, -out, b) for a, b in o] + [(a, -out, b) for a, b in q] + [(a, 0.004, b) for a, b in q] + [(a, 0.0, b) for a, b in o]
        M(m)
        size = MATS[m].get("tile") or 1.0
        u0, v0 = s.rng.random(), s.rng.random()
        U = (u0, u0 + t / size, u0 + (t + out) / size, u0 - out / size)
        f, uv = [], []
        for i in range(n - 1):
            lo, hi = v0 + long * i / (n - 1) / size, v0 + long * (i + 1) / (n - 1) / size
            for a, b, e, g in ((0, 1, U[0], U[1]), (1, 2, U[1], U[2]), (3, 0, U[3], U[0])):
                f.append((i + 1 + a * n, i + a * n, i + b * n, i + 1 + b * n))
                uv.append(((e, hi), (e, lo), (g, lo), (g, hi)))
        s.add(m, v, f, uv=uv)
        return
    n = max(5, int(long / 0.27)) | 1
    o = _over(x - w / 2, x + w / 2, z, rise, n)
    v, f = [], []
    for a, b in zip(o, o[1:]):
        a, b = np.array(a), np.array(b)
        g = (b - a) / np.linalg.norm(b - a) * 0.004
        ua, ub = (a - c) / np.linalg.norm(a - c), (b - c) / np.linalg.norm(b - c)
        k = s.rng.uniform(-0.003, 0.004)
        q = [b - g, a + g, a + g + ua * t, b - g + ub * t]
        e = len(v)
        v += [(p[0], -out - k, p[1]) for p in q] + [(p[0], 0.004, p[1]) for p in q]
        f += [(e, e + 1, e + 2, e + 3)] + [((j + 1) % 4 + e, j + e, j + e + 4, (j + 1) % 4 + e + 4) for j in range(4)]
    s.add(m, v, f)


def _hood(s, x, z, w, rise, m="Dressed stone", t=0.13, out=0.10, key=True, ears=True):
    """A drip mould over an arch or a flat head, on little brackets, with a keystone."""
    a = w / 2 + 0.05
    if rise > 0.05:
        o = _over(x - a, x + a, z + 0.05, rise + 0.05)
        s.arch(m, o, t, -out, 0.0)
        n = Vector((o[0][0] - o[1][0], o[0][1] - o[1][1])).normalized()
        n = Vector((-n.y, n.x)) if -n.y > 0 else Vector((n.y, -n.x))      # square to the end of the arch, outward
        with s.near(FINE):
            s.arch(m, [(p[0], p[1]) for p in o], 0.05, -out - 0.03, -out + 0.01)
        foot, a = o[0][1] + max(0.0, n.y * t) * 0.5 + 0.02, o[0][0] - x + n.x * t / 2
        t_ = 0.0
    else:
        t_ = t
        s.prism(m, [(0.0, z + 0.04), (-out * 0.6, z + 0.04), (-out * 0.7, z + 0.09), (-out * 1.5, z + 0.13), (-out * 1.5, z + 0.18), (0.0, z + 0.22)], x - a - 0.08, x + a + 0.08, "x", ends=2)
        foot = z + 0.04
    for c in (x - a - t_ / 2, x + a + t_ / 2) if ears else ():
        with s.near(FINE):
            s.prism(m, [(0, foot), (-out - 0.02, foot), (-out - 0.02, foot - 0.07), (-out * 0.5, foot - 0.18), (0, foot - 0.26)], c - 0.075, c + 0.075, "x", ends=2)
    if key:
        k = z + (0.02 if rise > 0.05 else 0.0)
        with s.near(FINE + 10):
            s.prism(m, [(x - 0.06, k - 0.03), (x + 0.06, k - 0.03), (x + 0.10, k + t + 0.12), (x - 0.10, k + t + 0.12)], -out - 0.06, 0.0)


def _surround(s, x, z, w, h, m="Dressed stone", t=0.14, out=0.035, rise=0.0):
    o = _outline(x - w / 2, x + w / 2, z, z + h, rise)
    v = _over(x - w / 2, x + w / 2, z + h, rise) if rise else [(x + w / 2, z + h), (x - w / 2, z + h)]
    s.arch(m, [(x + w / 2, z)] + v + [(x - w / 2, z)], t, -out, 0.0) if rise else s.ring_open(m, x, z, w, h, t, out)


def _ring_open(s, m, x, z, w, h, t, out):
    """Architrave on three sides, square at the corners."""
    a, b, c = x - w / 2, x + w / 2, z + h
    s.box(m, a - t, a, -out, 0.0, z, c, "kbt"); s.box(m, b, b + t, -out, 0.0, z, c, "kbt")
    s.box(m, a - t, b + t, -out, 0.0, c, c + t, "k")


Soup.ring_open = _ring_open


@piece
def shutters(s, x=0.0, z=0.0, w=1.0, h=1.8, m="Paint dark", kind="louvre", y=-0.012):
    """A pair folded back against the wall, never quite level with each other."""
    r = s.rng
    for side in (-1, 1):
        if r.random() < 0.06:
            continue                                           # gone
        lw = w / 2 + 0.01
        with s.turn(x + side * (w / 2 + 0.03), y, z + r.uniform(-0.012, 0.012), side * r.uniform(1, 7)):
            a, b = (0, lw) if side > 0 else (-lw, 0)
            o = _outline(a, b, 0, h)
            s.box(m, a, b, -0.032, 0.0, 0.0, h, "kt")
            with s.near(FINEST + 17):
                s.ring(m, o, [(a + 0.055, 0.07), (b - 0.055, 0.07), (b - 0.055, h - 0.06), (a + 0.055, h - 0.06)], -0.052, -0.030, out=-0.03)
                s.box(m, a + 0.05, b - 0.05, -0.050, -0.030, h * 0.45, h * 0.45 + 0.07, "klr")
                if kind == "louvre":
                    n = int(h / 0.10)
                    v, f = [], []
                    for i in range(n):
                        e = 0.075 + i * (h - 0.15) / n
                        k = len(v)
                        v += [(a + 0.05, -0.048, e), (b - 0.05, -0.048, e), (b - 0.05, -0.033, e + 0.078), (a + 0.05, -0.033, e + 0.078)]
                        f.append((k, k + 1, k + 2, k + 3))
                    s.add(m, v, f)
                for e in (0.18, h - 0.2):
                    s.box("Ironwork", a, b * 0.6 if side > 0 else 0, -0.058, -0.052, e, e + 0.03, "k") if side > 0 else s.box("Ironwork", a * 0.6, 0, -0.058, -0.052, e, e + 0.03, "k")
                s.tube("Ironwork", [(b - 0.06 if side > 0 else a + 0.06, -0.045, -0.06), (b - 0.06 if side > 0 else a + 0.06, -0.045, 0.05)], 0.008, 4)


@piece
def window_box(s, x=0.0, z=0.0, w=1.0, y=0.0):
    """A planter on a sill: some of it has lived."""
    r = s.rng
    s.box("Old timber", x - w / 2, x + w / 2, y - 0.24, y - 0.02, z, z + 0.17, "", turn=1)
    v, f = [], []
    for _ in range(int(w * 46)):
        c = np.array((x + r.uniform(-w / 2, w / 2) * 0.95, y - 0.13 + r.uniform(-0.09, 0.09), z + 0.15))
        a, l, q = r.uniform(0, 6.28), r.uniform(0.07, 0.24), r.uniform(0.008, 0.026)
        d = np.array((math.cos(a) * 0.45, math.sin(a) * 0.45 - 0.25, 1.0 if r.random() < 0.7 else 0.1)) * l
        p = np.array((-math.sin(a), math.cos(a), 0)) * q
        k = len(v)
        v += [c - p * 0.4, c + p * 0.4, c + d * 0.6 + p, c + d + (0, 0, -0.3 * l), c + d * 0.6 - p]
        f += [(k, k + 1, k + 2, k + 4), (k + 4, k + 2, k + 3, -1)]
    with s.near(FINE):
        s.add("Verdigris", v, f)


# ---------------------------------------------------------------- doors and steps
@piece
def door(s, x=0.0, w=1.05, h=2.75, z=0.0, kind="panel", color="Paint colour", frame="Paint cream", depth=0.2, lit=None, transom=None, step=0.15):
    """A door in an opening w by h whose wall face is y 0. kind: panel, glazed, double, steel, plank, loading, roller, garage. step: a stone one, 0 for none."""
    r, y = s.rng, depth
    a, b, top = x - w / 2, x + w / 2, z + h
    if kind in ("roller", "garage"):
        s.box("Corrugated", a, b, y, y + 0.04, z, top, "klrtb", turn=1)
        s.box("Ironwork", a, b, y - 0.035, y + 0.02, z, z + 0.09, "k")
        for c in (a, b - 0.07):
            s.box("Ironwork", c, c + 0.07, y - 0.05, y + 0.03, z, top, "kb")
        s.box("Zinc", a, b, y - 0.10, y + 0.1, top - 0.30, top, "kt")
        with s.near(FINEST):
            s.box("Ironwork", x - 0.10, x + 0.10, y - 0.06, y - 0.035, z + 0.03, z + 0.06, "k")
            for c in (a + 0.25, b - 0.25):
                s.box("Ironwork", c - 0.05, c + 0.05, y - 0.055, y - 0.035, z + 0.02, z + 0.11, "k")
        return
    if step:
        s.block("Granite", a - 0.12, b + 0.12, -0.26, y + 0.1, z, z + step, 0.02, "b") if z < 0.05 else s.box("Granite", a, b, 0.0, y + 0.1, z, z + step, "kblr")
    z0 = z + step
    transom = (h > 2.45) if transom is None else transom
    lh = min(h - step - 0.05, 2.12 if kind != "loading" else h - step - 0.05)
    fw = 0.07
    o, i = _outline(a, b, z0, top), None
    s.ring(frame, o, [(a + fw, z0), (b - fw, z0), (b - fw, top - fw), (a + fw, top - fw)], y, y + 0.08)
    if transom and top - fw - (z0 + lh) > 0.18:
        t = z0 + lh
        s.box(frame, a + fw, b - fw, y - 0.02, y + 0.07, t, t + 0.07, "klr")
        _glass(s, a + fw, b - fw, t + 0.05, top - fw, y + 0.04)
        s.pane(x, y + 0.2, t, w, top - t, "stair", 0.0 if lit == 0 else 1.0 if lit or r.random() < 0.35 else 0.0, sill=2.2)
        if w > 1.3:
            s.box(frame, x - 0.02, x + 0.02, y, y + 0.06, t + 0.07, top - fw, "ktb")
        lt = t
    else:
        lt = top - fw
    leaves = [(a + fw, x), (x, b - fw)] if kind in ("double", "loading") or w > 1.5 else [(a + fw, b - fw)]
    for q, (p0, p1) in enumerate(leaves):
        yy = y + 0.035 + (0.004 if q else 0)
        lw = p1 - p0
        if kind in ("glazed", "double"):
            g0, g1 = z0 + 0.86, lt - 0.13
            s.ring(color, _outline(p0, p1, z0, lt), [(p0 + 0.11, g0), (p1 - 0.11, g0), (p1 - 0.11, g1), (p0 + 0.11, g1)], yy, yy + 0.03)
            _glass(s, p0 + 0.1, p1 - 0.1, g0, g1, yy + 0.02)
            s.pane((p0 + p1) / 2, y + 0.24, g0, lw, g1 - g0, "stair", 0.0 if lit == 0 else 0.75 if lit or r.random() < 0.5 else 0.0)
            with s.near(FINE):
                s.block(color, p0 + 0.13, p1 - 0.13, yy - 0.014, yy, z0 + 0.2, g0 - 0.12, 0.012)
        elif kind == "steel":
            s.box(color, p0, p1, yy, yy + 0.04, z0, lt, "klrtb")
            with s.near(FINE):
                s.box("Zinc", p0 + 0.02, p1 - 0.02, yy - 0.004, yy, z0 + 0.02, z0 + 0.26, "k")
                s.box("Zinc", p1 - 0.16, p1 - 0.05, yy - 0.006, yy, z0 + 0.9, z0 + 1.2, "k")
        elif kind in ("plank", "loading"):
            s.box("Old timber" if color == "Old timber" else color, p0 + 0.004, p1 - 0.004, yy, yy + 0.05, z0, lt, "klrtb")
            with s.near(FINE):
                n = max(3, round(lw / 0.14))
                for k in range(n):
                    e = p0 + k * lw / n
                    s.block(color, e + 0.004, e + lw / n - 0.004, yy - 0.014 - r.uniform(0, 0.003), yy, z0 + r.uniform(0.0, 0.025), lt - 0.01, 0.006)
                for e in (z0 + 0.28, (z0 + lt) / 2, lt - 0.3):
                    c0, c1 = (p0, p0 + lw * 0.8) if q == 0 else (p1 - lw * 0.8, p1)
                    s.box("Ironwork", c0, c1, yy - 0.026, yy - 0.012, e, e + 0.055, "k")
        else:
            s.box(color, p0, p1, yy, yy + 0.04, z0, lt, "klrtb")
            with s.near(FINE):
                m = 0.105
                cols = [(p0 + m, (p0 + p1) / 2 - m / 2.4), ((p0 + p1) / 2 + m / 2.4, p1 - m)] if lw > 0.6 else [(p0 + m * 0.8, p1 - m * 0.8)]
                for c0, c1 in cols:
                    for e0, e1 in ((0.10, 0.36), (0.43, 0.80), (0.85, 0.95)):
                        e0, e1 = z0 + e0 * (lt - z0), z0 + e1 * (lt - z0)
                        p = _outline(c0, c1, e0, e1)
                        s.ring(color, p, _inset(p, 0.018), yy - 0.012, yy - 0.001, out=yy)
                        s.block(color, c0 + 0.03, c1 - 0.03, yy - 0.009, yy, e0 + 0.03, e1 - 0.03, 0.008)
        with s.near(FINEST):
            hx = p1 - 0.075 if q == 0 else p0 + 0.075
            if kind not in ("loading",):
                with s.turn(hx, yy, z0 + 0.98):
                    s.tube("Zinc", [(0, 0, 0), (0, -0.045, 0)], 0.012, 6)
                    s.tube("Zinc", [(0, -0.045, 0), (0, -0.055, 0), (0, -0.075, 0)], 0.028, 8, caps=True)
                    s.box("Zinc", -0.022, 0.022, -0.006, 0, -0.14, 0.05, "k")
            if q == 0 and kind in ("panel", "plank"):
                s.box("Zinc", (p0 + p1) / 2 - 0.13, (p0 + p1) / 2 + 0.13, yy - 0.018, yy, z0 + 0.88, z0 + 0.94, "k")
            for e in (z0 + 0.2, z0 + 1.05, lt - 0.2):
                c = p0 if q == 0 else p1
                s.tube("Ironwork", [(c, yy - 0.004, e - 0.05), (c, yy - 0.004, e + 0.05)], 0.009, 5)
    with s.near(FINEST):                                       # bells, one a flat
        n = r.choice((1, 3, 4, 6))
        s.box("Zinc", b + 0.10, b + 0.19, -0.012, 0.0, z0 + 1.15, z0 + 1.2 + n * 0.045, "k")
        for k in range(n):
            s.tube("Paint cream", [(b + 0.165, -0.012, z0 + 1.19 + k * 0.045), (b + 0.165, -0.02, z0 + 1.19 + k * 0.045)], 0.009, 6, caps=True)


def _doorcase(s, x, w, h, m="Dressed stone", kind="hood", z=0.0):
    """Pilasters and something to keep the rain off whoever is hunting for keys."""
    a = w / 2
    for c in (-1, 1):
        q0, q1 = sorted((x + c * (a + 0.02), x + c * (a + 0.24)))
        s.block(m, q0, q1, -0.09, 0.0, z, z + h + 0.02, 0.014, "b")
        s.box(m, q0 - 0.02, q1 + 0.02, -0.12, 0.0, z, z + 0.3, "kb")
        s.box(m, q0 - 0.02, q1 + 0.02, -0.12, 0.0, z + h - 0.10, z + h + 0.02, "k")
        with s.near(FINE):
            s.prism(m, [(0, z + h + 0.02), (-0.12, z + h + 0.02), (-0.16, z + h + 0.12), (-0.30, z + h + 0.30), (0, z + h + 0.30)], q0 + 0.03, q1 - 0.03, "x", ends=2)
    e = a + 0.30
    s.box(m, x - a - 0.24, x + a + 0.24, -0.07, 0.0, z + h + 0.02, z + h + 0.30, "k")
    s.prism(m, [(0, z + h + 0.30), (-0.22, z + h + 0.30), (-0.26, z + h + 0.34), (-0.36, z + h + 0.38), (-0.36, z + h + 0.43), (0, z + h + 0.47)], x - e, x + e, "x", ends=2)
    if kind == "pediment":
        s.prism(m, [(x - e, z + h + 0.44), (x + e, z + h + 0.44), (x, z + h + 0.86)], -0.30, 0.0)
        with s.near(FINE):
            s.prism("Paint dark", [(x - e + 0.3, z + h + 0.49), (x + e - 0.3, z + h + 0.49), (x, z + h + 0.72)], -0.303, -0.29)


@piece
def porch(s, x=0.0, z=2.7, y=0.0, out=0.24, watts=70, lit=True, m="Ironwork"):
    """A small lantern on a bracket by a door, with its light. watts 0 or lit=False: it has been dead for years."""
    s.box(m, x - 0.05, x + 0.05, y - 0.02, y, z - 0.10, z + 0.12, "k")
    s.tube(m, [(x, y - 0.02, z), (x, y - out * 0.5, z + 0.10), (x, y - out, z + 0.07), (x, y - out, z)], 0.011, 4)
    c = y - out
    s.lathe("Curtain lit" if lit else "Paint cream", x, c, [(0.0, z - 0.27), (0.045, z - 0.265), (0.075, z - 0.06)], 6)
    s.lathe(m, x, c, [(0.05, z - 0.075), (0.105, z - 0.065), (0.03, z + 0.01), (0.0, z + 0.03)], 6)
    with s.near(FINEST):
        for i in range(6):
            a = i * math.pi / 3
            s.tube(m, [(x + 0.047 * math.cos(a), c + 0.047 * math.sin(a), z - 0.27), (x + 0.077 * math.cos(a), c + 0.077 * math.sin(a), z - 0.06)], 0.005, 3)
        s.lathe(m, x, c, [(0.0, z - 0.31), (0.018, z - 0.29), (0.05, z - 0.272), (0.05, z - 0.262)], 6)
    if lit and watts:
        p = s.m @ np.array((x, c - 0.02, z - 0.30, 1.0))
        K.light("point", tuple(p[:3]), K.lib.kelvin(2500), watts, "night", 0.05, name="Porch light")


@piece
def stoop(s, x=0.0, w=1.5, rise=0.72, tread=0.29, m="Brownstone", rail="Ironwork"):
    """Steps up to a raised front door. The top step ends at y 0; returns how far it comes out."""
    n = max(2, round(rise / 0.18))
    h = rise / n
    out = n * tread
    for i in range(n):
        top = rise - i * h
        y1, y0 = -i * tread + (0.0 if i else 0.25), -(i + 1) * tread
        s.box(m, x - w / 2, x + w / 2, y0, y1, 0.0, top - 0.045, "ktblr")
        s.block(m, x - w / 2 - 0.0, x + w / 2 + 0.0, y0 - 0.03, y1 + 0.02, top - 0.05, top, 0.012, "lr")
    for c in (-1, 1):
        q0, q1 = sorted((x + c * w / 2, x + c * (w / 2 + 0.17)))
        s.prism(m, [(0.0, 0.0), (0.0, rise + 0.02), (-tread * 0.6, rise + 0.02), (-out + 0.02, h + 0.05), (-out - 0.14, h + 0.05), (-out - 0.14, 0.0)], q0, q1, "x", ends=2)
        e = (q0 + q1) / 2
        rail_ = [(e, -0.04, rise + 0.90), (e, -tread * 0.6, rise + 0.90), (e, -out + 0.02, h + 0.93), (e, -out - 0.08, h + 0.93)]
        s.tube(rail, rail_, 0.021, 6, caps=True)
        s.lathe(rail, e, -out - 0.08, [(0.036, h + 0.03), (0.03, h + 0.12), (0.024, h + 0.2), (0.024, h + 0.93), (0.04, h + 0.95), (0.045, h + 1.0), (0.025, h + 1.05), (0.0, h + 1.07)], 8)
        with s.near(FINE):
            k = int(out / 0.12)
            for i in range(k + 1):
                t = i / k
                yy = -0.06 + (-out + 0.03) * t
                zz = rise + (h + 0.05 - rise) * max(0, min(1, (-yy - tread * 0.6) / (out - tread * 0.6)))
                s.tube(rail, [(e, yy, zz), (e, yy, zz + 0.9)], 0.008, 4)
            s.tube(rail, [(a, b, c_ - 0.78) for a, b, c_ in rail_], 0.011, 4)
    return out


# ---------------------------------------------------------------- along the walls
PROFILES = {
    # (out, z) from the bottom up, z 0 where it starts
    "string": [(0, 0), (0.05, 0.02), (0.06, 0.05), (0.06, 0.13), (0.0, 0.17)],
    "base": [(0.05, 0.0), (0.05, 0.52), (0.0, 0.58)],
    "bracket": [(0, 0), (0.05, 0.0), (0.05, 0.07), (0.02, 0.10), (0.02, 0.56), (0.07, 0.60), (0.09, 0.66), (0.46, 0.72), (0.50, 0.76), (0.50, 0.85), (0.55, 0.90), (0.60, 1.0), (0.60, 1.04), (0.0, 1.13)],
    "classical": [(0, 0), (0.05, 0.02), (0.05, 0.12), (0.02, 0.15), (0.02, 0.50), (0.08, 0.55), (0.12, 0.62), (0.12, 0.72), (0.38, 0.75), (0.40, 0.78), (0.40, 0.90), (0.45, 0.95), (0.50, 1.03), (0.50, 1.07), (0.0, 1.15)],
    "corbel": [(0, 0), (0.035, 0.0), (0.035, 0.15), (0.07, 0.15), (0.07, 0.30), (0.03, 0.31), (0.03, 0.62), (0.10, 0.62), (0.10, 0.70), (0.14, 0.70), (0.14, 0.78), (0.18, 0.78), (0.18, 0.93), (0.0, 0.98)],
    "small": [(0, 0), (0.03, 0.0), (0.05, 0.08), (0.16, 0.13), (0.18, 0.18), (0.18, 0.24), (0.0, 0.29)],
    "deco": [(0, 0), (0.04, 0.0), (0.04, 0.16), (0.08, 0.16), (0.08, 0.30), (0.12, 0.30), (0.12, 0.42), (0.0, 0.46)],
}
HIGH = {k: v[-1][1] for k, v in PROFILES.items()}


def _walk(path, step, start=0.0):
    """Points every so many metres along a plan, with the way out: x, y, yaw."""
    p = [Vector(q[:2]) for q in path]
    for a, b in zip(p, p[1:]):
        l = (b - a).length
        if l < step * 0.6:
            continue
        n = max(1, round((l - start * 2) / step))
        yaw = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        for i in range(n + 1):
            c = a.lerp(b, (start + (l - 2 * start) * i / n) / l)
            yield c.x, c.y, yaw


@piece
def cornice(s, path=None, z=0.0, kind="bracket", m="Paint cream", w=6.0, brackets=0.9):
    """Runs along a plan [(x, y), ...] (left to right as the street sees it), or straight for w metres. Its height is HIGH[kind]."""
    path = path or [(0, 0), (w, 0)]
    s.sweep(m, path, [(a, z + b) for a, b in PROFILES[kind]])
    if kind == "bracket":
        for x, y, yaw in _walk(path, brackets * 2, 0.16):      # big ones carry it, small ones between
            with s.turn(x, y, z, yaw):
                s.prism(m, [(0, 0.02), (-0.07, 0.02), (-0.11, 0.10), (-0.10, 0.22), (-0.18, 0.34), (-0.36, 0.52), (-0.42, 0.62), (-0.42, 0.72), (0, 0.72)], -0.07, 0.07, "x", ends=2)
        with s.near(FINE):
            for x, y, yaw in _walk(path, brackets / 2.0, 0.16):
                with s.turn(x, y, z, yaw):
                    s.prism(m, [(0, 0.46), (-0.05, 0.46), (-0.10, 0.55), (-0.30, 0.64), (-0.34, 0.72), (0, 0.72)], -0.035, 0.035, "x", ends=2)
            ps = list(_walk(path, brackets * 2, 0.16))
            for (x, y, yaw), (x1, y1, yaw1) in zip(ps, ps[1:]):
                if yaw == yaw1 and math.hypot(x1 - x, y1 - y) > 0.6:
                    with s.turn(x, y, z, yaw):
                        l = math.hypot(x1 - x, y1 - y)
                        p = _outline(0.16, l - 0.16, 0.16, 0.50)
                        s.ring(m, p, _inset(p, 0.03), -0.036, -0.02, out=-0.02)
    if kind == "classical":
        with s.near(FINE):
            for x, y, yaw in _walk(path, 0.17, 0.08):
                with s.turn(x, y, z, yaw):
                    s.box(m, -0.05, 0.05, -0.19, -0.11, 0.62, 0.72, "kt")
        for x, y, yaw in _walk(path, 0.62, 0.2):
            with s.turn(x, y, z, yaw):
                s.prism(m, [(-0.1, 0.66), (-0.16, 0.64), (-0.36, 0.70), (-0.37, 0.77), (-0.1, 0.77)], -0.085, 0.085, "x", ends=2)
    if kind == "corbel":
        with s.near(FINE):
            for x, y, yaw in _walk(path, 0.24, 0.10):
                with s.turn(x, y, z, yaw):
                    s.box(m, -0.055, 0.055, -0.095, -0.02, 0.47, 0.62, "kt")
                    s.box(m, -0.055, 0.055, -0.06, -0.02, 0.38, 0.47, "kt")
    return z + HIGH[kind]


@piece
def parapet(s, path=None, z=0.0, top=0.9, m="Brick common", cap="Dressed stone", thick=0.3, w=6.0, roof=None, tiles=False, both=True):
    """A wall round a roof with a coping on it. z: where its face starts, top: its height, roof: the roof's height on the inside."""
    path = path or [(0, 0), (w, 0)]
    roof = z if roof is None else roof
    if top > z:
        s.sweep(m, path, [(0, z), (0, top)], caps=False, off=(0, z))
    if both:
        s.sweep(m, path, [(-thick, top), (-thick, roof)], caps=False)
    s.sweep(cap, path, [(-thick - 0.05, top), (0.05, top), (0.05, top + 0.06), (-thick / 2, top + 0.115), (-thick - 0.05, top + 0.06), (-thick - 0.05, top)])
    for q, e in ((path[0], 0), (path[-1], 1)):
        a, b = (path[0], path[1]) if e == 0 else (path[-2], path[-1])
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        o = Vector((d.y, -d.x))
        p = [(q[0], q[1]), (q[0] - o.x * thick, q[1] - o.y * thick)]
        v = [(*p[0], roof), (*p[1], roof), (*p[1], top), (*p[0], top)]
        s.add(m, v, ((3, 2, 1, 0),) if e == 0 else ((0, 1, 2, 3),))


@piece
def downpipe(s, x=0.0, z0=0.0, z1=8.0, y=0.0, m="Ironwork", r=0.05, hopper=True, bend=0.0):
    """Cast iron, in lengths, with a hopper head and a shoe. bend: steps sideways once."""
    yy = y - r - 0.035
    zb = z0 + (z1 - z0) * s.rng.uniform(0.45, 0.7)
    p = [(x, yy, z1)] + ([(x, yy, zb + 0.2), (x + bend, yy, zb - 0.2)] if bend else []) + [(x + bend, yy, z0 + 0.22), (x + bend, yy - 0.06, z0 + 0.10), (x + bend, yy - 0.14, z0 + 0.05)]
    s.tube(m, p, r, 5)
    if hopper:
        s.prism(m, [(x - 0.05, z1 - 0.04), (x + 0.05, z1 - 0.04), (x + 0.13, z1 + 0.16), (x + 0.13, z1 + 0.30), (x - 0.13, z1 + 0.30), (x - 0.13, z1 + 0.16)], yy - 0.10, y)
    with s.near(FINE):
        z = z0 + 0.5
        while z < z1 - 0.3:
            c = x + (bend if z < zb else 0)
            s.lathe(m, c, yy, [(r, z - 0.05), (r + 0.014, z - 0.045), (r + 0.014, z + 0.035), (r, z + 0.05)], 7)
            s.box(m, c - r - 0.045, c + r + 0.045, y - 0.05, y, z - 0.02, z + 0.02, "k")
            z += 1.83


def _quoins(s, x, z0, z1, side, m="Dressed stone", out=0.03, both=False):
    """Long and short corner stones. side: +1 the building is to the right of x."""
    z, k = z0, 0
    while z < z1 - 0.12:
        h = min(0.40, z1 - z)
        l = 0.46 if k % 2 else 0.28
        a, b = sorted((x - side * (out if both else 0), x + side * l))
        s.box(m, a, b, -out, 0.0, z + 0.006, z + h - 0.006, "kt" + ("" if both else ("l" if side > 0 else "r")))
        z += h; k += 1


def _fallen(s, L, top, holes):
    """Where render has come away: a pale edge of undercoat, and the bricks. Mostly low down, where the wet climbs."""
    r, done = s.rng, []
    for _ in range(40):
        if len(done) >= 2 + L / 4:
            break
        low = r.random() < 0.45
        a, b = r.uniform(0.18, 0.55), r.uniform(0.15, 0.42)
        x, z = r.uniform(0.5, L - 0.5), r.uniform(0.75, 1.3) if low else r.uniform(2.5, top - 0.8)
        if x - a < 0.35 or x + a > L - 0.35 or any(h[0] - 0.2 < x + a and h[1] + 0.2 > x - a and h[2] - 0.15 < z + b and h[3] + 0.1 > z - b for h in holes) or any(abs(x - p) < 1.0 and abs(z - q) < 1.0 for p, q in done):
            continue
        done.append((x, z))
        n = 15
        k = [r.uniform(0.62, 1.0) for _ in range(n)]
        ring = lambda f: [(x + a * f * q * math.cos(6.2832 * i / n), z + b * f * q * math.sin(6.2832 * i / n)) for i, q in enumerate(k)]
        s.flat("Concrete", ring(1.0), -0.0035)
        k = [q * r.uniform(0.72, 0.93) for q in k]
        s.flat("Brick common", ring(1.0), -0.0055)


def _patch(s, x0, x1, z0, z1, m, y=-0.004, course=0.075):
    """Brickwork put back in other bricks, toothed at its edges."""
    r = s.rng
    if x1 - x0 < 0.35:
        return
    v, f, z, k = [], [], z0, 0
    jut = (0, 0, 0.11, 0.22) if x1 - x0 > 1.2 else (0, 0, 0, 0.055)
    while z < z1:
        a, b = x0 + (0.11 if k % 2 else 0.0) + r.choice(jut), x1 - (0.0 if k % 2 else 0.11) - r.choice(jut)
        e = z + course * r.choice((1, 1, 2))
        n = len(v)
        v += [(a, y, z), (b, y, z), (b, y, e), (a, y, e)]
        f.append((n, n + 1, n + 2, n + 3))
        z = e; k += 1
    s.add(m, v, f)


@piece
def balcony(s, x=0.0, z=0.0, w=1.8, out=0.75, m="Dressed stone", rail="Ironwork", kind="iron", belly=True):
    """A stone or iron floor on brackets with a railing. z: its floor."""
    r = s.rng
    a, b = x - w / 2, x + w / 2
    s.prism(m, [(0.02, z - 0.16), (-out + 0.06, z - 0.12), (-out, z - 0.09), (-out, z), (0.02, z + 0.02)], a, b, "x", ends=2)
    for c in ((a + 0.2, b - 0.2) if w < 3 else (a + 0.2, x, b - 0.2)):
        s.prism(m, [(-out * 0.72, z - 0.13), (-out * 0.70, z - 0.22), (-out * 0.36, z - 0.30), (0, z - 0.6), (0, z - 0.13)], c - 0.06, c + 0.06, "x", ends=2)
    q = 0.05
    plan = [(a + q, 0.0), (a + q, -out + q), (b - q, -out + q), (b - q, 0.0)]
    if kind == "stone":
        s.sweep(m, plan, [(0.06, z + 0.82), (0.07, z + 0.86), (0.07, z + 0.92), (-0.07, z + 0.92), (-0.07, z + 0.86), (-0.06, z + 0.82), (0.06, z + 0.82)])
        s.sweep(m, plan, [(0.06, z), (0.06, z + 0.10), (-0.06, z + 0.10), (-0.06, z)])
        for cx, cy in plan[1:3]:
            s.box(m, cx - 0.09, cx + 0.09, cy - 0.09, cy + 0.09, z, z + 0.84, "tb")
        for cx, cy, _ in _walk(plan, 0.21, 0.14):
            s.lathe(m, cx, cy, [(0.045, z + 0.10), (0.03, z + 0.16), (0.055, z + 0.32), (0.05, z + 0.42), (0.026, z + 0.62), (0.032, z + 0.74), (0.045, z + 0.82)], 6)
        return
    s.sweep(rail, plan, [(0.020, z + 0.96), (0.0, z + 1.0), (-0.020, z + 0.96), (0.020, z + 0.96)], caps=False)
    with s.near(FINE + 10):
        s.sweep(rail, plan, [(0.01, z + 0.08), (0.01, z + 0.10), (-0.01, z + 0.10), (-0.01, z + 0.08), (0.01, z + 0.08)], caps=False)
    for cx, cy in plan:
        s.box(rail, cx - 0.014, cx + 0.014, cy - 0.014, cy + 0.014, z, z + 0.98, "b")
    with s.near(FINE):
        for cx, cy, yaw in _walk(plan, 0.115, 0.06):
            with s.turn(cx, cy, z, yaw):
                p = [(0, 0, 0.09), (0, 0, 0.98)]
                if belly:
                    p = [(0, 0, 0.09), (0, -0.07, 0.17), (0, -0.09, 0.30), (0, -0.04, 0.50), (0, 0, 0.66), (0, 0, 0.98)]
                s.tube(rail, p, 0.007, 3)
    if r.random() < 0.5:                                       # somebody lives here
        with s.near(FINE):
            cx = r.uniform(a + 0.3, b - 0.3)
            s.lathe("Stucco red", cx, -out * 0.45, [(0.08, z + 0.01), (0.13, z + 0.22), (0.145, z + 0.23), (0.145, z + 0.27), (0.11, z + 0.27)], 9)
            for _ in range(9):
                t, l = r.uniform(0, 6.28), r.uniform(0.2, 0.5)
                e = np.array((math.cos(t), math.sin(t)))
                p = np.array((-e[1], e[0])) * 0.02
                c = np.array((cx, -out * 0.45))
                s.add("Verdigris", [(*c, z + 0.26), (*(c + e * l * 0.4 + p), z + 0.26 + l * 0.8), (*(c + e * l * 0.8), z + 0.26 + l * 0.9), (*(c + e * l * 0.4 - p), z + 0.26 + l * 0.8)], ((0, 1, 2, 3),))


@piece
def fire_escape(s, x=0.0, z=GROUND + STOREY, floors=3, w=4.4, storey=STOREY, out=1.05, m="Ironwork", drop=True, flip=False):
    """Landings at z, z + storey, ... with stairs between and a drop ladder. x: the middle. The shell has floors, strings and rails; slats, treads and bars come nearer."""
    a, b = x - w / 2, x + w / 2
    hole = 0.62
    for k in range(floors):
        e = z + k * storey - 0.06
        for y0 in (-out, -0.04):
            s.box(m, a, b, y0, y0 + 0.045, e - 0.07, e, "lr")
        for c in (a, (a + b) / 2, b - 0.045):
            s.box(m, c, c + 0.045, -out, 0.0, e - 0.07, e, "k")
            s.tube(m, [(c + 0.02, -out + 0.08, e - 0.05), (c + 0.02, 0.0, e - (0.85 if k else 0.17))], 0.017, 3)      # the lowest ones stay off the shop signs
        # the floor is a grid of flats: a few broad ones far off, all of them close by
        up = (k % 2 == 0) ^ flip
        ha, hb = (a + 0.7, a + 2.9) if up else (b - 2.9, b - 0.7)     # where the stair from below comes through
        for i in range(10):
            y0 = -out + 0.05 + i * (out - 0.09) / 10
            front = y0 < -out + 0.05 + hole
            with s.near(FINE + 15) if i % 2 else _Always:
                for q0, q1 in (((a, ha), (hb, b)) if front and k else ((a, b),)):
                    v = [(q0, y0, e - 0.005), (q1, y0, e - 0.005), (q1, y0 + 0.05, e - 0.005), (q0, y0 + 0.05, e - 0.005)]
                    s.add(m, v, ((0, 1, 2, 3), (3, 2, 1, 0)))
        plan = [(a + 0.02, 0.0), (a + 0.02, -out + 0.02), (b - 0.02, -out + 0.02), (b - 0.02, 0.0)]
        for h in (0.92, 0.5):
            s.tube(m, [(p, q, e + h) for p, q in plan], 0.017 if h > 0.6 else 0.011, 4 if h > 0.6 else 3)
        for cx, cy in ((a + 0.02, -out + 0.02), (x, -out + 0.02), (b - 0.02, -out + 0.02)):
            s.box(m, cx - 0.017, cx + 0.017, cy - 0.017, cy + 0.017, e, e + 0.93, "b")
        with s.near(FINE):
            for cx, cy, _ in _walk(plan, 0.14, 0.09):
                s.tube(m, [(cx, cy, e), (cx, cy, e + 0.92)], 0.007, 3)
        if k:                                                  # stair from the landing below, along the front
            z0, z1 = e - storey, e
            s0, s1 = (hb + 0.35, ha + 0.12) if up else (ha - 0.35, hb - 0.12)
            for y0 in (-out + 0.10, -out + 0.10 + 0.52):
                s.prism(m, [(s0, z0), (s0 + 0.1 * (1 if up else -1), z0), (s1 + 0.1 * (1 if up else -1), z1 - 0.02), (s1, z1 - 0.02)], y0, y0 + 0.012, ends=2)
                s.tube(m, [(s0, y0, z0 + 0.82), (s1, y0, z1 + 0.82)], 0.014, 3)
            with s.near(FINE + 15):
                n = 14
                for i in range(1, n):
                    c, h = s0 + (s1 - s0) * i / n, z0 + (z1 - z0) * i / n
                    s.box(m, c - 0.08, c + 0.10, -out + 0.10, -out + 0.63, h - 0.012, h, "")
    if drop:
        e = z - 0.06
        c = b - 0.45 if not flip else a + 0.45
        lo = 2.9
        for q in (c - 0.2, c + 0.2):
            s.box(m, q - 0.018, q + 0.018, -out - 0.05, -out - 0.03, lo, e + 0.95, "")
        with s.near(FINE + 15):
            n = int((e + 0.9 - lo) / 0.3)
            for i in range(n):
                s.tube(m, [(c - 0.2, -out - 0.04, lo + 0.15 + i * 0.3), (c + 0.2, -out - 0.04, lo + 0.15 + i * 0.3)], 0.010, 4)


@piece
def cables(s, x0=0.0, x1=6.0, z=5.0, n=3, drop=None, m="Paint dark"):
    """Wires stapled along a front by people who have all retired."""
    r = s.rng
    with s.near(FINE):
        for i in range(n):
            pts, x = [], x0
            zz = z + i * 0.035 + r.uniform(-0.01, 0.01)
            while x < x1:
                pts.append((x, -0.014 - i * 0.004, zz))
                l = min(r.uniform(0.7, 1.7), x1 - x)
                pts.append((x + l / 2, -0.016 - i * 0.004, zz - r.uniform(0.005, 0.05)))
                x += l + 1e-4
            pts.append((x1, -0.014 - i * 0.004, zz))
            if drop:
                pts.append((x1 + 0.02, -0.014 - i * 0.004, zz - drop))
            s.tube(m, pts, r.uniform(0.006, 0.011), 4)


@piece
def dish(s, x=0.0, z=0.0, y=0.0, r=0.32, yaw=25, m="Paint cream"):
    """A satellite dish on its arm."""
    with s.turn(x, y, z, yaw):
        s.tube("Ironwork", [(0, 0.0, -0.12), (0, -0.16, -0.10), (0, -0.20, 0.0)], 0.016, 5)
        n = 12
        v, f = [(0, -0.20, 0.0)], []
        for q, d in ((0.5, 0.025), (1.0, 0.09)):
            for i in range(n):
                t = i * 2 * math.pi / n
                v.append((math.cos(t) * r * q, -0.20 - d - math.sin(t) * r * q * 0.35 * -1 * 0.6, math.sin(t) * r * q * 1.05))
        for i in range(n):
            j = (i + 1) % n
            f += [(0, 1 + i, 1 + j, -1), (1 + i, 1 + n + i, 1 + n + j, 1 + j), (0, 1 + j, 1 + i, -1), (1 + j, 1 + n + j, 1 + n + i, 1 + i)]
        s.add(m, v, f)
        s.tube("Ironwork", [(0, -0.22, -r), (0, -0.52, -0.08)], 0.009, 4)
        s.box(m, -0.03, 0.03, -0.60, -0.50, -0.10, -0.03, "")


@piece
def aircon(s, x=0.0, z=0.0, y=0.0, kind="window", w=0.62, h=0.40):
    """kind window: hangs out of a sash, dripping. wall: a split unit on brackets. roof: a big one on legs."""
    r = s.rng
    if kind == "roof":
        w, d, h = 1.5, 0.95, 1.15
        for c in (-w / 2 + 0.1, w / 2 - 0.2):
            s.box("Ironwork", x + c, x + c + 0.1, y - d / 2, y + d / 2, z, z + 0.18, "b")
        s.box("Zinc", x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + 0.18, z + h, "")
        s.lathe("Ironwork", x, y, [(0.36, z + h), (0.36, z + h + 0.12), (0.33, z + h + 0.12), (0.33, z + h + 0.03), (0.0, z + h + 0.03)], 14)
        with s.near(FINE):
            for i in range(16):
                s.box("Paint dark", x - w / 2 + 0.08 + i * (w - 0.2) / 16, x - w / 2 + 0.11 + i * (w - 0.2) / 16, y - d / 2 - 0.012, y - d / 2, z + 0.3, z + h - 0.1, "k")
        return
    out = 0.42 if kind == "window" else 0.34
    s.box("Paint cream" if r.random() < 0.6 else "Zinc", x - w / 2, x + w / 2, y - out, y + 0.12, z, z + h, "k")
    if kind == "wall":
        for c in (x - w / 3, x + w / 3):
            s.prism("Ironwork", [(0, z), (-out, z), (-out, z - 0.03), (-0.03, z - 0.3), (0, z - 0.3)], c - 0.015, c + 0.015, "x", ends=2)
    with s.near(FINE):
        n = 9
        for i in range(n):
            e = z + 0.05 + i * (h - 0.1) / n
            s.box("Paint dark", x - w / 2 + 0.04, x + w / 2 - 0.04, y - out - 0.006, y - out, e, e + 0.014, "k")
        if kind == "wall":
            s.tube("Paint cream", [(x + w / 2, y - 0.1, z + 0.1), (x + w / 2 + 0.12, y - 0.04, z + 0.05), (x + w / 2 + 0.14, y - 0.03, z - 1.2)], 0.018, 5)


# ---------------------------------------------------------------- on the roof
@piece
def chimney(s, x=0.0, y=0.0, z=0.0, h=1.7, w=0.9, d=0.5, pots=3, m="Brick common"):
    s.box(m, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, "tb")
    p = [(x - w / 2, y + d / 2), (x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2)]
    s.sweep(m, p, [(0, z + h - 0.3), (0.04, z + h - 0.3), (0.04, z + h - 0.2), (0.07, z + h - 0.2), (0.07, z + h)], closed=True, caps=False)
    s.box("Dressed stone", x - w / 2 - 0.08, x + w / 2 + 0.08, y - d / 2 - 0.08, y + d / 2 + 0.08, z + h, z + h + 0.07, "b")
    s.sweep("Zinc", p, [(0.10, z - 0.02), (0.02, z + 0.16), (0.0, z + 0.17)], closed=True, caps=False)
    for i in range(pots):
        c = x + (i - (pots - 1) / 2) * (w / max(pots, 1)) * 0.92
        k = s.rng.choice((0.42, 0.5, 0.36, 0.7))
        if s.rng.random() < 0.9:
            s.lathe("Stucco red", c, y, [(0.13, z + h + 0.05), (0.095, z + h + k - 0.08), (0.12, z + h + k - 0.05), (0.12, z + h + k), (0.07, z + h + k - 0.02)], 7)


@piece
def aerial(s, x=0.0, y=0.0, z=0.0, h=1.8):
    r = s.rng
    s.tube("Ironwork", [(x, y, z), (x + r.uniform(-0.05, 0.05), y, z + h)], 0.016, 5, caps=True)
    a = r.uniform(0, 3.14)
    c, q = math.cos(a), math.sin(a)
    s.tube("Ironwork", [(x - c * 0.5, y - q * 0.5, z + h - 0.1), (x + c * 0.5, y + q * 0.5, z + h - 0.1)], 0.008, 4)
    with s.near(FINE):
        for i in range(7):
            t, l = -0.45 + i * 0.15, 0.16 + 0.03 * i
            s.tube("Ironwork", [(x + c * t - q * l, y + q * t + c * l, z + h - 0.1), (x + c * t + q * l, y + q * t - c * l, z + h - 0.1)], 0.005, 3)


@piece
def roof_tank(s, x=0.0, y=0.0, z=0.0, r=1.35, h=2.5, legs=2.2):
    """The cedar barrel on a steel stand."""
    m = "Ironwork"
    e = r * 0.72
    c4 = [(x - e, y - e), (x + e, y - e), (x + e, y + e), (x - e, y + e)]
    for (a, b), (c, d) in zip(c4, c4[1:] + c4[:1]):
        s.box(m, a - 0.05, a + 0.05, b - 0.05, b + 0.05, z, z + legs, "tb")
        s.box(m, a - 0.14, a + 0.14, b - 0.14, b + 0.14, z, z + 0.05, "b")
        s.tube(m, [(a, b, z + 0.15), (c, d, z + legs - 0.15)], 0.018, 4); s.tube(m, [(c, d, z + 0.15), (a, b, z + legs - 0.15)], 0.018, 4)
        s.tube(m, [(a, b, z + legs - 0.06), (c, d, z + legs - 0.06)], 0.07, 4)
    for i in range(5):
        q = -r * 0.9 + i * r * 0.45
        s.box("Old timber", x + q - 0.06, x + q + 0.06, y - r * 0.98, y + r * 0.98, z + legs, z + legs + 0.14, "", turn=1)
    b = z + legs + 0.14
    n = 20
    prof = [(r, b), (r * 0.985, b + h * 0.5), (r * 0.965, b + h)]
    ang = np.arange(n) * 2 * math.pi / n
    v = [(x + q * math.cos(t) * (1 + 0.004 * (i % 3)), y + q * math.sin(t) * (1 + 0.004 * (i % 3)), k) for q, k in prof for i, t in enumerate(ang)]
    f, uv = [], []
    for j in range(2):
        for i in range(n):
            f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
            u0, u1 = i * 2 * math.pi * r / n / 1.6, (i + 1) * 2 * math.pi * r / n / 1.6
            uv.append([(u0, prof[j][1] / 1.6), (u1, prof[j][1] / 1.6), (u1, prof[j + 1][1] / 1.6), (u0, prof[j + 1][1] / 1.6)])
    s.add("Old timber", v, f, uv=uv)
    top = b + h
    s.lathe("Old timber", x, y, [(0, b + 0.001), (r, b)][::-1], 10)
    s.lathe("Tar roof", x, y, [(r * 0.9, top - 0.03), (r + 0.10, top - 0.03), (0.05, top + 0.62), (0.0, top + 0.72)], 14)
    for i, k in enumerate((0.06, 0.16, 0.28, 0.42, 0.6, 0.8)):          # hoops, closer where the weight of water is
        q = r * (1 - 0.035 * k) + 0.012
        with s.near(FINE) if i in (1, 2, 4) else _Always:
            s.lathe(m, x, y, [(q + 0.012, b + h * k + 0.002), (q + 0.012, b + h * k + 0.026)], 18)
    s.tube(m, [(x + 0.2, y, b), (x + 0.2, y, z)], 0.055, 6)
    with s.near(FINE):
        for q in (-0.16, 0.16):
            s.tube(m, [(x + q, y - r - 0.12, z + 0.3), (x + q, y - r - 0.12, top + 0.2)], 0.014, 4)
        for i in range(int((h + legs) / 0.3)):
            s.tube(m, [(x - 0.16, y - r - 0.12, z + 0.5 + i * 0.3), (x + 0.16, y - r - 0.12, z + 0.5 + i * 0.3)], 0.009, 3)


@piece
def skylight(s, x=0.0, y=0.0, z=0.0, w=1.8, d=1.1, lit=False):
    """A glazed lantern on an upstand."""
    a, b, c, e = x - w / 2, x + w / 2, y - d / 2, y + d / 2
    s.box("Zinc", a, b, c, e, z, z + 0.28, "bt")
    t = z + 0.28 + d * 0.32
    v = [(a, c, z + 0.28), (b, c, z + 0.28), (b, e, z + 0.28), (a, e, z + 0.28), (a + d * 0.3, y, t), (b - d * 0.3, y, t)]
    f = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5, -1), (3, 0, 4, -1)]
    if lit:
        s.add("Curtain lit", [(p, q, k - 0.05) for p, q, k in v], f)
    else:
        s.add("Paint dark", [(p, q, k - 0.05) for p, q, k in v], f)
    s.add("Window glass", v, f)
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 4), (3, 4), (1, 5), (2, 5), (4, 5)):
        s.tube("Zinc", [v[i], v[j]], 0.025, 4)
    n = max(2, round(w / 0.5))
    with s.near(FINE):
        for i in range(1, n):
            q = a + w * i / n
            k = min(max(q, a + d * 0.3), b - d * 0.3)
            for yy in (c, e):
                s.tube("Zinc", [(q, yy, z + 0.28), (k, y, t)], 0.013, 4)


@piece
def vents(s, x=0.0, y=0.0, z=0.0, n=3, spread=1.6):
    """Whatever a roof breathes through: cowls, a mushroom, a soil pipe, a goose neck."""
    r = s.rng
    for i in range(n):
        a, b = x + r.uniform(-1, 1) * spread, y + r.uniform(-1, 1) * spread
        k = r.randrange(4)
        if k == 0:
            s.lathe("Zinc", a, b, [(0.16, z), (0.10, z + 0.06), (0.10, z + 0.5), (0.18, z + 0.52), (0.18, z + 0.56), (0.0, z + 0.69)], 7)
        elif k == 1:
            s.tube("Ironwork", [(a, b, z), (a, b, z + r.uniform(0.5, 1.1))], 0.05, 6, caps=True)
        elif k == 2:
            s.tube("Zinc", [(a, b, z), (a, b, z + 0.55), (a + 0.05, b, z + 0.68), (a + 0.17, b, z + 0.72), (a + 0.28, b, z + 0.66), (a + 0.31, b, z + 0.52)], 0.085, 6)
        else:                                                  # a turbine
            s.lathe("Zinc", a, b, [(0.15, z), (0.13, z + 0.3), (0.21, z + 0.36), (0.24, z + 0.50), (0.18, z + 0.63), (0.0, z + 0.68)], 8)
        s.lathe("Tar roof", a, b, [(0.27, z + 0.004), (0.17, z + 0.03)], 6)


@piece
def penthouse(s, x=0.0, y=0.0, z=0.0, w=2.6, d=3.2, h=2.5, m="Brick common", lit=False, kind="box"):
    """The top of the stairs, with the door they smoke behind. kind: box, slope (its roof comes down with the stairs), lift (louvres and a zinc hat)."""
    with s.turn(x - w / 2, y - d / 2, z):
        s.wall(m, 0, w, 0, h, [(w / 2 - 0.45, w / 2 + 0.45, 0, 2.1)])
        s.reveal(m, _outline(w / 2 - 0.45, w / 2 + 0.45, 0, 2.1), 0, 0.12, bottom=False)
        door(s, w / 2, 0.9, 2.1, 0, "steel", "Paint dark", "Paint dark", 0.1, 0, False, 0.12)
        if kind == "slope":
            e, b = d * 0.42, h * 0.38
            for q in (0, w):
                f = ((0, 1, 2, 3), (1, 4, 5, 2))
                s.add(m, [(q, 0, 0), (q, e, 0), (q, e, h), (q, 0, h), (q, d, 0), (q, d, b)], f if q else [g[::-1] for g in f])
            s.quad(m, (w, d, 0), (0, d, 0), (0, d, b), (w, d, b))
            s.box("Tar roof", -0.10, w + 0.10, -0.22, e, h, h + 0.10, "bk")
            s.prism("Tar roof", [(d + 0.1, b - 0.05), (e, h), (e, h + 0.10), (d + 0.1, b + 0.06)], -0.10, w + 0.10, "x", ends=2)
            with s.near(FINE):                                 # a hatch let into the slope
                a0, a1, t0, t1 = w * 0.22, w * 0.78, 0.25, 0.7
                g = lambda t: (e + (d + 0.1 - e) * t, h + 0.115 + (b + 0.06 - h - 0.10) * t)
                s.add("Zinc", [(a0, *g(t0)), (a1, *g(t0)), (a1, *g(t1)), (a0, *g(t1))], ((3, 2, 1, 0),))
        else:
            s.box(m, 0, w, 0, d, 0, h, "ftb")
            s.box("Tar roof" if kind == "box" else "Zinc", -0.12, w + 0.12, -0.25, d + 0.12, h, h + 0.12, "b")
            if kind == "lift":
                s.box("Zinc", w * 0.25, w * 0.75, d * 0.3, d * 0.62, h + 0.12, h + 0.55, "b")
                with s.near(FINE):
                    for k in range(7):
                        a, c = 1.15 + k * 0.13, 0.05
                        s.quad("Zinc", (w + c, d * 0.35, a), (w + c, d * 0.75, a), (w, d * 0.75, a + 0.11), (w, d * 0.35, a + 0.11))
        with s.near(FINE):
            s.box("Zinc", w / 2 + 0.6, w / 2 + 0.78, -0.12, 0.0, 2.0, 2.12, "k")
            s.lathe("Paint cream", w / 2 + 0.69, -0.06, [(0.0, 1.90), (0.05, 1.93), (0.06, 2.0)], 8)


# ---------------------------------------------------------------- pitched roofs
def _slope(s, m, a, b, c, d):
    """One plane of a roof: a, b along the eaves, c, d along the top. The slates follow the slope."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    u = (b - a) / np.linalg.norm(b - a)
    t = MATS.get(m, {}).get("tile") or (M(m) and MATS[m]["tile"])
    off = np.array((s.rng.random() * 5, s.rng.random() * 5))
    up = np.linalg.norm((d - a) - u * ((d - a) @ u))
    uv = [((p - a) @ u, q) for p, q in ((a, 0), (b, 0), (c, up), (d, up))]
    s.add(m, (a, b, c, d), ((0, 1, 2, 3),), uv=(np.array(uv) + off) / t)


def _slipped(s, a, b, c, d, n=10):
    """Slates that have slid, gone, or been put back in lead."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    nrm = np.cross(b - a, d - a); nrm /= np.linalg.norm(nrm)
    r = s.rng
    with s.near(FINE):
        for _ in range(n):
            i, j = r.uniform(0.05, 0.92), r.uniform(0.05, 0.9)
            p = (a + (b - a) * i) * (1 - j) + (d + (c - d) * i) * j
            u, w = (b - a) / np.linalg.norm(b - a), (d - a) / np.linalg.norm(d - a)
            k = r.uniform(-0.12, 0.12)
            u, w = u + w * k, w - u * k
            q = [p, p + u * 0.24, p + u * 0.24 + w * 0.3, p + w * 0.3]
            s.add(r.choice(("Slate", "Slate", "Zinc")), [e + nrm * (0.022 if t < 2 else 0.008) for t, e in enumerate(q)], ((0, 1, 2, 3),))


@piece
def gable_roof(s, w=6.0, d=9.0, z=7.3, rise=3.2, axis="y", m="Slate", trim="Paint cream", over=0.32, gutter=True):
    """A pitched roof over 0..w by 0..d with its eaves at z. axis y: the gable faces the street. axis x: the ridge runs along it."""
    if axis == "x":
        run, long = d, w
        P = lambda along, across, h: (along, across, h)
    else:
        run, long = w, d
        P = lambda along, across, h: (across, along, h)
    k = rise / (run / 2)
    ov, vg = over, (0.22 if axis == "y" else 0.05)
    e, top = z - ov * k, z + rise
    lo, hi = -vg, long + vg
    q = [P(lo, -ov, e + 0.07), P(hi, -ov, e + 0.07), P(hi, run / 2, top + 0.07), P(lo, run / 2, top + 0.07)]
    p = [P(hi, run + ov, e + 0.07), P(lo, run + ov, e + 0.07), P(lo, run / 2, top + 0.07), P(hi, run / 2, top + 0.07)]
    if axis == "y":
        q = [q[1], q[0], q[3], q[2]]; p = [p[1], p[0], p[3], p[2]]
    for t in (q, p):
        _slope(s, m, *t); _slipped(s, *t, n=8)
    for sgn in (0, 1):                                         # fascia, soffit, gutter on both eaves
        f = -ov if not sgn else run + ov
        i = 0.0 if not sgn else run
        a, b = sorted((f, i))
        if axis == "x":
            s.box(trim, lo, hi, a, b, e - 0.10, e + 0.065, "t")
        else:
            s.box(trim, a, b, lo, hi, e - 0.10, e + 0.065, "t")
        if gutter:
            g = f + (-0.06 if not sgn else 0.06)
            s.tube("Ironwork", [P(lo, g, e + 0.02), P(hi, g, e + 0.02)], 0.06, 6, caps=True)
    if axis == "y":                                            # barge boards up both gables
        for yy, th in ((lo - 0.02, 0.04), (hi - 0.02, 0.04)):
            for sgn in (-1, 1):
                x0, xm = (w / 2 + sgn * (w / 2 + ov)), w / 2
                s.prism(trim, [(x0, e - 0.17), (x0, e + 0.09), (xm, top + 0.09), (xm, top - 0.20)], yy, yy + th, ends=2)
        s.quad(trim, (-ov, lo + 0.02, e), (w / 2, lo + 0.02, top), (w / 2, 0.0, top), (-ov, 0.0, e)); s.quad(trim, (w / 2, lo + 0.02, top), (w + ov, lo + 0.02, e), (w + ov, 0.0, e), (w / 2, 0.0, top))
    s.tube("Slate", [P(lo, run / 2, top + 0.07), P(hi, run / 2, top + 0.07)], 0.10, 6, caps=True)
    with s.near(FINE):
        for i in range(int(long / 0.45)):
            t = lo + 0.2 + i * 0.45
            s.tube("Slate", [P(t, run / 2, top + 0.07), P(t + 0.05, run / 2, top + 0.07)], 0.115, 6)
    return top


@piece
def mansard(s, path=None, z=10.0, h=2.7, back=0.95, m="Slate", trim="Dressed stone", w=6.0):
    """A steep slated storey along a street front, standing behind the cornice. Returns the height of its top."""
    path = path or [(0, 0), (w, 0)]
    s.sweep("Zinc", path, [(-0.02, z), (-0.14, z + 0.16)], caps=False)
    s.sweep(m, path, [(-0.14, z + 0.16), (-0.30, z + 0.75), (-back * 0.75, z + h * 0.72), (-back, z + h)], caps=False)
    s.sweep("Zinc", path, [(-back + 0.02, z + h - 0.10), (-back + 0.10, z + h - 0.06), (-back + 0.12, z + h + 0.04), (-back + 0.02, z + h + 0.12), (-back - 0.16, z + h + 0.12), (-back - 0.16, z + h - 0.05)])
    return z + h


@piece
def dormer(s, x=0.0, z=0.0, w=1.05, h=1.5, back=1.6, m="Paint cream", roof="gable", lit=None, frame="Paint cream", y=0.0, cheek="Slate", bars="2/2"):
    """A window standing up through a roof. Its face is at y, its foot at z, and it runs back into the slope."""
    a, b, t = x - w / 2 - 0.16, x + w / 2 + 0.16, z + h + 0.20
    with s.turn(0, y, 0):
        s.wall(m, a, b, z, t, [(x - w / 2, x + w / 2, z + 0.14, z + h, 0)])
        s.reveal(m, _outline(x - w / 2, x + w / 2, z + 0.14, z + h), 0, 0.09)
        window(s, x, z + 0.14, w, h - 0.14, "sash", 0, frame, lit, "home", 0.09, bars)
        _sill(s, x, z + 0.14, w, m, 0.05, 0.06)
        s.box(cheek, a, b, 0.0, back, z, t, "fktb")
        if roof == "gable":
            k = (b - a) * 0.36
            s.prism(m, [(a - 0.08, t), (b + 0.08, t), (x, t + k + 0.04)], -0.03, 0.05)
            _slope(s, "Slate", (a - 0.13, back, t - 0.02), (a - 0.13, -0.12, t - 0.02), (x, -0.12, t + k + 0.05), (x, back, t + k + 0.05))
            _slope(s, "Slate", (b + 0.13, -0.12, t - 0.02), (b + 0.13, back, t - 0.02), (x, back, t + k + 0.05), (x, -0.12, t + k + 0.05))
            for q0, q1 in ((a - 0.13, x), (b + 0.13, x)):
                s.prism(m, [(q0, t - 0.10), (q0, t - 0.01), (q1, t + k + 0.06), (q1, t + k - 0.05)], -0.13, -0.10, ends=2)
        else:
            o = _over(a - 0.07, b + 0.07, t + 0.26, 0.26, 6)
            s.prism(m, [(a - 0.07, t)] + [(b + 0.07, t)] + o[1:-1], -0.05, 0.03)
            v = [(p, yy, q + 0.012) for yy in (-0.10, back) for p, q in o]
            n = len(o)
            s.add("Zinc", v, [(i + 1, i, i + n, i + 1 + n) for i in range(n - 1)])
            s.arch("Zinc", o, 0.04, -0.12, 0.0)


# ---------------------------------------------------------------- walls of other stuff
def _boards(s, m, x0, x1, z0, z1, holes=(), step=0.155, gable=None):
    """Clapboards, every one its own slope and shadow. gable: (x of the ridge, height of the eaves, rise) cuts them to the roof."""
    v, f, under = [], [], []
    cuts = sorted({round(q, 4) for h in holes for q in (h[2], h[3])})
    r = s.rng

    def edge(z):
        if not gable or z <= gable[1]:
            return x0, x1
        t = min(1, (z - gable[1]) / gable[2])
        return x0 + (gable[0] - x0) * t, x1 - (x1 - gable[0]) * t
    n = math.ceil((z1 - z0) / step - 1e-6)
    for i in range(n):
        a, b = z0 + i * step, min(z0 + (i + 1) * step, z1)
        rows = [a] + [c for c in cuts if a + 0.004 < c < b - 0.004] + [b]
        lip = r.uniform(0.024, 0.032)
        for c, d in zip(rows, rows[1:]):
            mid = (c + d) / 2
            gaps = sorted((h[0], h[1]) for h in holes if h[2] < mid < h[3])
            xs, at_ = [], None
            l0, r0 = edge(c); l1, r1 = edge(d)
            cur = (l0, l1)
            for g0, g1 in gaps:
                xs.append((cur, (g0, g0))); cur = (g1, g1)
            xs.append((cur, (r0, r1)))
            yy = lambda q: -lip + (lip - 0.005) * (q - a) / (b - a)
            for (p0, p1), (q0, q1) in xs:
                if q0 - p0 < 0.01:
                    continue
                k = len(v)
                v += [(p0, yy(c), c), (q0, yy(c), c), (q1, yy(d), d), (p1, yy(d), d)]
                f.append((k, k + 1, k + 2, k + 3))
                if c == a:
                    v += [(p0, 0.0, c), (q0, 0.0, c)]
                    under.append((k + 4, k + 5, k + 1, k))
    # a scan of planks, turned so that the grain runs along the boards
    off = [r.random() * 7 for _ in range(3)]
    s.add(m, v, f, off=off, turn=1)
    with s.near(70):                                           # the undersides, which only matter when their shadow can be seen
        s.add(m, v, under, off=off, turn=1)


def _skin(s, c, m, x0, x1, z0, z1, holes, **k):
    if m == "Clapboard":
        _boards(s, m, x0, x1, z0, z1, holes)
    else:
        s.wall(m, x0, x1, z0, z1, holes, cut=0.55 if s.bend else 0, off=c.off, **k)


# ---------------------------------------------------------------- the styles
STYLES = {
    "loft": dict(wall="Brick soot", base="Granite", trim="Dressed stone", frame="Paint dark", door="Paint dark", bay=4.0, win="steel", w=2.9, h=2.25, sill=0.70, rise=0.24, head="arch", top="corbel", parapet=0.55, cap="Dressed stone", pier=(0.62, 0.11), room="office", lit=0.18, roofs=("tank", "vents", "penthouse", "skylight"), fire=0.6),
    "mill": dict(wall="Brick red", base="Granite", trim="Dressed stone", frame="Paint dark", door="Old timber", bay=3.0, win="steel", w=1.5, h=2.0, sill=0.80, rise=0.42, head="arch", top="corbel", parapet=0.35, cap="Dressed stone", room="office", lit=0.15, shutters=0.25, hoist=True, anchors=True, roofs=("skylight", "vents", "chimney"), fire=0.25),
    "italianate": dict(wall="Brick red", base="Dressed stone", trim="Dressed stone", frame="Paint dark", door="Paint colour", bay=1.75, win="sash", bars="2/2", w=0.98, h=2.15, sill=0.55, rise=0.49, head="hood", top="bracket", cornice="Paint cream", parapet=0.2, string=True, room="home", roofs=("chimney", "penthouse", "vents"), fire=0.35),
    "brownstone": dict(wall="Brownstone", base="Brownstone", trim="Brownstone", frame="Paint dark", door="Paint colour", bay=2.0, win="sash", bars="1/1", w=1.05, h=2.05, sill=0.60, head="cap", surround=True, top="bracket", cornice="Paint dark", parapet=0.0, string=True, room="home", stoop=0.72, oriel=0.5, roofs=("chimney", "skylight"), ground="doors"),
    "stucco": dict(wall="Stucco cream", base="Dressed stone", trim="Dressed stone", frame="Paint cream", door="Paint dark", bay=2.3, win="casement", w=1.05, h=1.95, sill=0.45, head="cap", surround=True, top="classical", parapet=0.55, quoins=True, string=True, room="home", balcony=0.6, shutters=0.85, roofs=("chimney", "vents")),
    "commercial": dict(wall="Limestone", base="Granite", trim="Limestone", frame="Paint dark", door="Paint dark", bay=3.9, win="three", w=3.1, h=2.15, sill=0.70, head="none", spandrel="Verdigris", top="classical", parapet=0.9, pier=(0.72, 0.16), room="office", lit=0.12, roofs=("tank", "penthouse", "aircon", "vents")),
    "deco": dict(wall="Stucco cream", base="Granite", trim="Dressed stone", frame="Paint dark", door="Paint dark", bay=2.5, win="steel", w=1.55, h=2.1, sill=0.75, head="none", spandrel="Verdigris", top="deco", parapet=0.8, pier=(0.5, 0.18), room="home", stepped=True, roofs=("penthouse", "aerial", "vents")),
    "office60": dict(wall="Concrete", base="Granite", trim="Concrete", frame="Zinc", door="Paint dark", bay=5.0, win="ribbon", w=4.6, h=1.75, sill=0.95, head="none", spandrel="Stucco blue", top=None, parapet=0.55, room="office", lit=0.10, fins=True, roofs=("aircon", "aircon", "penthouse", "aerial")),
    "tenement": dict(wall="Brick buff", base="Brick soot", trim="Dressed stone", frame="Paint cream", door="Paint colour", bay=2.0, win="sash", bars="2/2", w=0.96, h=1.80, sill=0.72, head="stone", top="bracket", cornice="Verdigris", parapet=0.25, string=True, room="home", oriel=0.55, lit=0.3, roofs=("chimney", "penthouse", "aerial", "vents"), fire=0.7),
    "harbour": dict(wall="Clapboard", base="Dressed stone", trim="Paint cream", frame="Paint cream", door="Paint colour", bay=1.9, win="sash", bars="6/6", w=0.92, h=1.62, sill=0.80, head="board", top=None, parapet=0, room="home", roof="gable", hoist=True, shutters=0.5, roofs=("chimney",), ground="doors"),
    "shed": dict(wall="Corrugated", base="Brick soot", trim="Dressed stone", frame="Paint dark", door="Paint dark", bay=4.2, win="steel", w=2.6, h=1.2, sill=1.0, head="none", top=None, parapet=0, room="office", lit=0.1, roof="gable", roofs=(), ground="garage"),
}


class _Plan:
    """Everything one building is made with."""
    def __init__(c, style, floors, seed, lit, kw):
        c.__dict__.update(dict(bars="2/2", rise=0, room="home", parapet=0.5, cap="Dressed stone", pier=None, string=False, quoins=False, surround=False, spandrel=None, shutters=0, balcony=0, oriel=0, stoop=0, hoist=False,
                               anchors=False, stepped=False, fins=False, fire=0, cornice=None, side="Brick common", roof="flat", ground="shops", roofs=(), awkward=True, dish=0.4, porch=0.6))
        c.__dict__.update(STYLES[style])
        given = {k: v for k, v in kw.items() if v is not None}
        known = set(c.__dict__) | {"side_ground"}
        for k in given:
            if k not in known:
                raise TypeError(f"building: no such thing as {k!r}; there are {sorted(known)}")
        c.__dict__.update(given)
        c.style, c.floors, c.r = style, floors, random.Random(f"{style}{seed}")
        c.lit = lit if lit is not None else STYLES[style].get("lit", 0.25)
        c.cornice = c.cornice or c.trim
        if "side" not in given:                                # nobody buys good bricks for the back
            c.side = c.r.choices(("Brick common", "Brick soot", "Brick buff", "Brick red", "Stucco cream"), (5, 2, 2, 1.5, 1.2))[0] if style not in ("shed", "office60") else {"shed": "Brick soot", "office60": "Concrete"}[style]
        c.off = (c.r.random() * 9, c.r.random() * 9, c.r.random() * 0)
        c.H = GROUND + STOREY * (floors - 1)

    def z(c, k):
        return 0.0 if k <= 0 else GROUND + STOREY * (k - 1)

    def on(c, k=1):
        return c.r.random() < c.lit * (1.25 - 0.55 * k / max(1, c.floors))


def elevation(s, L, c, ground, role="main", bays=None):
    """One street front, 0..L. Returns shop bays and entrances."""
    r, out = c.r, dict(bays=[], doors=[], length=L)
    n = bays or max(1, round((L - 0.5) / c.bay))
    edge = 0.30 if L > 4 else 0.12
    bw = (L - 2 * edge) / n
    mid = [edge + (i + 0.5) * bw for i in range(n)]
    ww = min(c.w, bw - (0.42 if bw > 1.5 else 0.3))
    if c.pier:
        ww = min(ww, bw - c.pier[0] - 0.08)
    top = c.H - 0.05 if c.top else c.H
    # ---- the upper floors: where the windows are
    wins, blind = [], []
    ori = set()
    if c.oriel and role != "corner" and c.floors > 2 and n >= 2 and not s.bend:
        k = [i for i in range(n) if (n < 4 and i == (0 if r.random() < 0.5 else n - 1)) or (n >= 4 and i in (0, n - 1) and r.random() < 0.95)] if r.random() < c.oriel or c.oriel >= 1 else []
        ori = set(k[:2])
    for k in range(1, c.floors):
        h = c.h * (1 - 0.045 * (k - 1)) if c.style not in ("loft", "commercial", "office60", "mill") else c.h
        rise = min(c.rise, ww / 2)
        if c.style == "italianate" and k == 1 and c.floors > 3:
            rise = 0.16
        for i, x in enumerate(mid):
            if i in ori and k < c.floors - (1 if c.floors > 3 else 0):
                continue
            e = dict(x=x, z=c.z(k) + c.sill, w=ww, h=h, rise=rise, k=k, i=i)
            (blind if r.random() < (0.025 if c.awkward and role != "main" else 0.0) else wins).append(e)
    # ---- the ground floor
    holes, g = _ground_floor(s, L, c, ground, role, mid, bw, ww, out)
    gm = c.wall if c.style in ("harbour",) else (c.base if c.style in ("shed", "commercial", "deco") and ground != "blank" else c.wall)
    gz = GROUND if c.style not in ("shed",) else 3.0
    if c.style == "shed":
        gm = c.base
    for h in holes:
        if h[3] > gz:
            gz = GROUND
    _skin(s, c, gm, 0, L, 0, gz, holes)
    up = [(e["x"] - e["w"] / 2, e["x"] + e["w"] / 2, e["z"], e["z"] + e["h"], e["rise"]) for e in wins + blind]
    _skin(s, c, c.wall, 0, L, gz, top, up)
    # ---- windows and what is round them
    deep = 0.11 if c.wall == "Clapboard" else 0.05 if c.style == "shed" else 0.2 if c.style in ("loft", "mill", "commercial") else 0.16
    rm = c.trim if c.wall == "Clapboard" else c.wall if c.wall != "Corrugated" else c.frame
    acs = 0
    for e in wins + blind:
        x, z, w, h, rise = e["x"], e["z"], e["w"], e["h"], e["rise"]
        o = _outline(x - w / 2, x + w / 2, z, z + h, rise)
        s.reveal(rm, o, -0.03 if c.wall == "Clapboard" else 0, deep, off=c.off)
        if e in blind:
            s.flat(c.wall, o, 0.08)
        else:
            on = c.on(e["k"])
            odd = c.awkward and c.win == "sash" and r.random() < 0.05
            window(s, x, z, w, h, "fixed" if odd and rise else "casement" if odd else c.win, rise, "Zinc" if odd else c.frame, on, c.room, deep, c.bars)
        _dress(s, c, e, role)
        # what people hang out of them
        if c.room == "home" and not blind.count(e) and c.win == "sash" and acs < 2 and r.random() < 0.06 and rise < 0.3:
            acs += 1
            aircon(s, x, z + 0.06, 0.05, "window", min(0.62, w - 0.2))
        elif c.room == "home" and r.random() < 0.05 and not c.balcony:
            window_box(s, x, z + 0.01, w * 0.9, 0.05)
    for i in ori:
        _oriel(s, c, mid[i], min(bw - 0.15, 2.5), 1, c.floors - (1 if c.floors > 3 else 0))
    _ornament(s, L, c, ground, role, mid, bw, ww, wins, holes, top)
    out["windows"] = wins
    return out


def _dress(s, c, e, role="main"):
    x, z, w, h, rise, k = e["x"], e["z"], e["w"], e["h"], e["rise"], e["k"]
    r = s.rng
    if c.win == "ribbon":
        _sill(s, x, z, w, "Zinc", 0.05, 0.05, ends=0.0)
        return
    if c.head == "arch":
        with s.near(FINE):
            _voussoirs(s, x, z + h, w, rise, c.wall if c.style == "mill" else "Brick red", 0.23 if w < 2 else 0.30)
        _sill(s, x, z, w, c.trim, 0.06, 0.12)
    elif c.head == "hood":
        _hood(s, x, z + h, w, rise, c.trim)
        _sill(s, x, z, w, c.trim, 0.09, 0.11, ends=0.12)
        for q in (x - w / 2 - 0.02, x + w / 2 + 0.02):
            with s.near(FINE):
                s.prism(c.trim, [(0, z - 0.10), (-0.07, z - 0.10), (-0.05, z - 0.20), (0, z - 0.26)], q - 0.045, q + 0.045, "x", ends=2)
    elif c.head == "stone":
        _lintel(s, x, z + h, w, c.trim, 0.22, 0.025, key=k == 1)
        _sill(s, x, z, w, c.trim)
    elif c.head == "cap":
        _surround(s, x, z, w, h, c.trim, 0.13, 0.035)
        if k == 1:
            s.box(c.trim, x - w / 2 - 0.10, x + w / 2 + 0.10, -0.03, 0, z + h + 0.13, z + h + 0.27, "k")
            s.prism(c.trim, [(0, z + h + 0.26), (-0.09, z + h + 0.27), (-0.18, z + h + 0.34), (-0.18, z + h + 0.39), (0, z + h + 0.43)], x - w / 2 - 0.24, x + w / 2 + 0.24, "x", ends=2)
            if e["i"] % 2 == 0 and c.style == "stucco":
                s.prism(c.trim, [(x - w / 2 - 0.24, z + h + 0.40), (x + w / 2 + 0.24, z + h + 0.40), (x, z + h + 0.66)], -0.16, 0.0)
        _sill(s, x, z, w, c.trim, 0.08, 0.10, ends=0.16)
    elif c.head == "board":
        t = 0.10
        s.ring_open(c.trim, x, z, w, h, t, 0.045)
        s.box(c.trim, x - w / 2 - 0.16, x + w / 2 + 0.16, -0.09, 0, z + h + t, z + h + t + 0.05, "k")
        _sill(s, x, z, w, c.trim, 0.09, 0.06, ends=0.13)
    elif c.style != "shed":
        _sill(s, x, z, w, c.trim, 0.06, 0.10, ends=0.0 if c.pier else 0.05)
    if c.shutters and w < 1.7 and r.random() < c.shutters and s.reach == 0:
        shutters(s, x, z + 0.01, w, h - rise * 0.6, "Paint dark" if c.style != "mill" else "Ironwork", "louvre" if c.style != "mill" else "plate", -0.036 if c.surround or c.quoins else -0.012)


def _ground_floor(s, L, c, ground, role, mid, bw, ww, out):
    """Openings at the pavement and what fills them. Shop bays stay open: shops.py fills them."""
    r, holes = c.r, []
    n = len(mid)
    zb = c.stoop if ground == "doors" and role == "main" else 0.0

    def entry(x, w=1.05, h=2.85, kind=None, z=0.0, case=True):
        k = kind or ("steel" if c.style in ("office60", "shed") else "double" if w > 1.45 else "plank" if c.style == "mill" else "glazed" if r.random() < 0.3 else "panel")
        o = _outline(x - w / 2, x + w / 2, z, z + h)
        holes.append((x - w / 2, x + w / 2, z, z + h, 0))
        s.reveal(c.wall if c.wall not in ("Clapboard", "Corrugated") else c.trim, o, 0, 0.2, bottom=False, off=c.off)
        col = c.door if r.random() < 0.6 else r.choice(("Paint dark", "Paint colour", "Verdigris"))
        door(s, x, w, h, z, k, col, "Paint cream" if col == "Paint dark" and r.random() < 0.5 else "Paint dark", 0.2, None, None, 0.0 if z else 0.15)
        if case and k != "steel":
            _doorcase(s, x, w, h, c.trim, "pediment" if c.style == "stucco" else "hood", z)
        out["doors"].append(dict(x=x, w=w, h=h, z=z))
        if c.porch and r.random() < c.porch:
            side = 1 if x + w / 2 + 0.6 < L else -1
            lz, ly = (z + 2.35, 0.0) if case and k != "steel" else (z + h + 0.42, 0.0)
            porch(s, x + (side * (w / 2 + 0.36) if case and k != "steel" else 0.0), lz if lz < 3.7 else 3.6, ly, 0.24 if case else 0.34, 70 if case else 55, r.random() < 0.85)

    if ground == "shops":
        side = r.random() < 0.5
        ew = 1.0
        door_ = L > 5.0 and role == "main"
        a, b = 0.38, L - 0.38
        if door_:
            x = a + 0.16 + ew / 2 if side else b - 0.16 - ew / 2
            entry(x, ew, 2.9, case=False)
            _lintel(s, x, 2.9, ew, c.trim, 0.2, 0.03)
            if side:
                a += ew + 0.62
            else:
                b -= ew + 0.62
        p = 0.46
        k = max(1, round((b - a) / 4.4))
        w = (b - a - p * (k - 1)) / k
        for i in range(k):
            q0 = a + i * (w + p)
            holes.append((q0, q0 + w, 0.0, BAY, 0))
            s.reveal(c.wall if c.wall not in ("Clapboard",) else c.trim, _outline(q0, q0 + w, 0.0, BAY), 0, 0.30, bottom=False, off=c.off)
            out["bays"].append((round(q0, 3), round(q0 + w, 3)))
    elif ground == "doors":
        doors = {0: [n // 2], 1: [0]}[1 if n < 3 or c.style in ("brownstone", "tenement", "harbour") else 0] if role != "side" else ([n - 1] if L > 6 else [])
        if role == "main" and r.random() < 0.5 and doors == [0]:
            doors = [n - 1]
        if L > 13 and role == "main":
            doors = sorted({n // 4, n - 1 - n // 4})
        wide = 1.5 if c.style in ("commercial", "deco", "office60") else 1.05
        for i in doors:
            entry(mid[i], min(wide, bw - 0.5), 2.85 if not zb else 2.65, z=zb)
            if zb:
                s.box(c.trim, mid[i] - 0.65, mid[i] + 0.65, 0.0, 0.3, 0, zb, "kbt")
                stoop(s, mid[i], min(wide, bw - 0.5) + 0.25, zb, m=c.trim)
        gw = min(ww, 2.4)
        for i, x in enumerate(mid):
            if i in doors:
                continue
            h = 1.95 if gw < 2 else 2.0
            z = 1.05 + zb * 0.75
            rise = min(c.rise, gw / 2) if c.style != "italianate" else 0.16
            e = dict(x=x, z=z, w=gw, h=h, rise=rise, k=0, i=i)
            holes.append((x - gw / 2, x + gw / 2, z, z + h, rise))
            s.reveal(c.wall if c.wall not in ("Clapboard", "Corrugated") else c.trim, _outline(x - gw / 2, x + gw / 2, z, z + h, rise), 0, 0.16, off=c.off)
            window(s, x, z, gw, h, c.win if c.win != "ribbon" else "three", rise, c.frame, c.on(0), c.room, 0.16, c.bars, dress=r.choice(("closed", "curtains", "both", "blind")) if c.room == "home" else None)
            keep = c.shutters
            c.shutters = 0 if c.style != "stucco" else keep
            _dress(s, c, e)
            c.shutters = keep
            if zb and gw < 1.6:                                # the basement looks out at ankles
                holes.append((x - 0.42, x + 0.42, 0.22, 0.86, 0))
                s.reveal(c.wall, _outline(x - 0.42, x + 0.42, 0.22, 0.86), 0, 0.2, off=c.off)
                window(s, x, 0.22, 0.84, 0.64, "fixed", 0, c.frame, c.on(0), c.room, 0.18, dress="closed")
                for q in range(6):
                    s.box("Ironwork", x - 0.36 + q * 0.144 - 0.009, x - 0.36 + q * 0.144 + 0.009, 0.03, 0.048, 0.2, 0.88, "tb") if q % 2 == 0 else None
                with s.near(FINE):
                    for q in (1, 3, 5):
                        s.box("Ironwork", x - 0.36 + q * 0.144 - 0.009, x - 0.36 + q * 0.144 + 0.009, 0.03, 0.048, 0.2, 0.88, "tb")
    elif ground in ("arches", "garage"):
        k = max(1, round((L - 0.6) / 3.9))
        w = (L - 0.7) / k
        for i in range(k):
            x = 0.35 + (i + 0.5) * w
            hw = min(w - 0.8, 3.0)
            if ground == "arches":
                h, rise = 3.45, min(hw / 2, 1.1)
                holes.append((x - hw / 2, x + hw / 2, 0, h, rise))
                o = _outline(x - hw / 2, x + hw / 2, 0, h, rise)
                s.reveal(c.wall if c.wall != "Clapboard" else c.trim, o, 0, 0.45, bottom=False, off=c.off)
                sp = h - rise
                s.box("Paint dark", x - hw / 2, x + hw / 2, 0.40, 0.5, sp - 0.08, sp + 0.06, "klr")
                window(s, x, sp + 0.04, hw, rise - 0.04, "fixed", rise - 0.06, "Paint dark", c.on(0), "office", 0.40, dress="bare")
                if i % 3 == 1 or k == 1:
                    s.turn(0, 0, 0)
                    door(s, x, hw, sp - 0.05, 0, "loading", "Verdigris" if r.random() < 0.5 else "Paint colour", "Paint dark", 0.38, None, False, 0.0)
                    out["doors"].append(dict(x=x, w=hw, h=sp, z=0))
                else:
                    s.box(c.trim, x - hw / 2, x + hw / 2, 0.30, 0.5, 0, 0.7, "kblr")
                    window(s, x, 0.7, hw, sp - 0.75, "steel" if hw > 1.4 else "sash", 0, "Paint dark", c.on(0), "office", 0.40)
                with s.near(FINE):
                    _voussoirs(s, x, h, hw, rise, c.trim if c.wall != "Brick soot" else "Brick red", 0.3)
            else:
                if i % 2 == 0:
                    h = 3.2
                    holes.append((x - hw / 2, x + hw / 2, 0, h, 0))
                    s.reveal(c.base if c.style == "shed" else c.wall, _outline(x - hw / 2, x + hw / 2, 0, h), 0, 0.3, bottom=False)
                    door(s, x, hw, h, 0, "roller", depth=0.22)
                    s.box("Ironwork", x - hw / 2 - 0.2, x + hw / 2 + 0.2, -0.03, 0.0, h, h + 0.22, "k")
                    out["doors"].append(dict(x=x, w=hw, h=h, z=0))
                    for q in (x - hw / 2 - 0.12, x + hw / 2 + 0.12):         # posts that have stopped lorries
                        s.lathe("Paint cream" if r.random() < 0.6 else "Ironwork", q, -0.16, [(0.075, 0), (0.075, 0.95), (0.05, 1.0), (0, 1.01)], 8)
                else:
                    entry(x - hw * 0.28, 0.95, 2.15, "steel", case=False)
                    z = 1.5
                    w2 = min(1.3, hw * 0.5)
                    x2 = x + hw * 0.24
                    holes.append((x2 - w2 / 2, x2 + w2 / 2, z, z + 1.1, 0))
                    s.reveal(c.base if c.style == "shed" else c.wall, _outline(x2 - w2 / 2, x2 + w2 / 2, z, z + 1.1), 0, 0.14)
                    window(s, x2, z, w2, 1.1, "steel", 0, "Paint dark", c.on(0), "office", 0.14)
                    _sill(s, x2, z, w2, c.trim)
    else:                                                      # blank: a door for staff, a vent, a high window or none
        if L > 4:
            x = r.uniform(1.0, L - 1.0)
            entry(x, 0.95, 2.2, "steel", case=False)
            for q in mid:
                if abs(q - x) > 1.4 and r.random() < 0.45:
                    w = min(0.9, ww)
                    holes.append((q - w / 2, q + w / 2, 2.3, 3.1, 0))
                    s.reveal(c.wall if c.wall != "Clapboard" else c.trim, _outline(q - w / 2, q + w / 2, 2.3, 3.1), 0, 0.16, off=c.off)
                    window(s, q, 2.3, w, 0.8, "fixed", 0, c.frame, c.on(0), "office", 0.16, dress="bare")
                    _sill(s, q, 2.3, w, c.trim)
    return holes, None


def _oriel(s, c, x, w, k0, k1, out=0.72):
    """A bay hung on the front from floor k0 up to k1, windows on three sides."""
    z0, z1 = c.z(k0) + 0.10, c.z(k1) - 0.05
    f = 0.42
    plan = [(x - w / 2, 0.0), (x - w / 2 + f, -out), (x + w / 2 - f, -out), (x + w / 2, 0.0)]
    m = c.cornice if c.wall != "Brownstone" else "Brownstone"
    m = "Paint cream" if m == "Dressed stone" else m
    for a, b in zip(plan, plan[1:]):
        l = math.dist(a, b)
        with s.turn(a[0], a[1], 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))):
            ww = l - (0.30 if l < 1.2 else 0.40)
            hs = [(l / 2 - ww / 2, l / 2 + ww / 2, c.z(k) + 0.78, c.z(k) + 0.78 + c.h * 0.95, 0) for k in range(k0, k1)]
            s.wall(m, 0, l, z0, z1, hs)
            for i, h in enumerate(hs):
                s.reveal(m, _outline(*h[:4]), 0, 0.08)
                window(s, l / 2, h[2], ww, h[3] - h[2], "sash", 0, c.frame if c.frame != m else "Paint dark", c.on(k0 + i), c.room, 0.08, c.bars if ww < 1.2 else "1/1")
                with s.near(FINE):
                    p = _outline(0.10, l - 0.10, h[2] - 0.62, h[2] - 0.12)
                    if p[2][0] - p[0][0] > 0.3:
                        s.ring(m, p, _inset(p, 0.03), -0.02, -0.002, out=0.0)
    for k in range(k0, k1):
        s.sweep(m, plan, [(0, c.z(k) + 0.66), (0.06, c.z(k) + 0.70), (0.06, c.z(k) + 0.77), (0, c.z(k) + 0.79)], caps=False)
        s.sweep(m, plan, [(0, c.z(k) + 0.05), (0.04, c.z(k) + 0.06), (0.04, c.z(k) + 0.13), (0, c.z(k) + 0.15)], caps=False)
    s.sweep(m, plan, [(0, z1 - 0.28), (0.04, z1 - 0.26), (0.06, z1 - 0.12), (0.16, z1 - 0.06), (0.18, z1 + 0.02), (0.0, z1 + 0.08)], caps=False)
    # foot: a corbel that narrows into the wall
    s.sweep(m, plan, [(-0.60, z0 - 0.62), (-0.34, z0 - 0.42), (-0.10, z0 - 0.20), (0.05, z0 - 0.08), (0.05, z0), (0, z0 + 0.02)], caps=False)
    # lead or copper on top, running back to the wall
    v = [(p[0], p[1], z1 + 0.07) for p in plan] + [(x - w / 2 + 0.05, 0.02, z1 + 0.50), (x - w / 2 + f, 0.02, z1 + 0.55), (x + w / 2 - f, 0.02, z1 + 0.55), (x + w / 2 - 0.05, 0.02, z1 + 0.50)]
    s.add("Verdigris" if s.rng.random() < 0.6 else "Zinc", v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)])


def _ornament(s, L, c, ground, role, mid, bw, ww, wins, holes, top):
    """What makes one style not another."""
    r = c.r
    n = len(mid)
    lines = [mid[0] - bw / 2 + i * bw for i in range(n + 1)]
    if c.wall.startswith("Stucco") and not s.bend and not c.pier:
        _fallen(s, L, top, [(e["x"] - e["w"] / 2, e["x"] + e["w"] / 2, e["z"], e["z"] + e["h"]) for e in wins] + [h[:4] for h in holes])
    if c.pier:
        pw, po = c.pier
        z0 = GROUND if ground in ("shops", "arches", "garage") else 0.58
        zt = top - (0.0 if c.top else 0.2)
        for i, x in enumerate(lines):
            a, b = max(0.0, x - pw / 2), min(L, x + pw / 2)
            if b - a < 0.05:
                continue
            if s.bend:
                continue
            m = c.wall
            s.box(m, a, b, -po, 0, z0, zt, "kt" if z0 < 1 else "kt", off=c.off)
            if c.style == "deco":                              # fluted, and stepped where they meet the sky
                for q in ((a + b) / 2 - 0.09, (a + b) / 2 + 0.09):
                    if a < q - 0.05 and q + 0.05 < b:
                        s.box(c.trim, q - 0.045, q + 0.045, -po - 0.05, -po, z0 + 0.3, zt, "k")
            elif c.style == "commercial":
                s.box(c.trim, a - (0.03 if a > 0 else 0), b + (0.03 if b < L else 0), -po - 0.03, 0, zt - 0.42, zt - 0.12, "k")
                with s.near(FINE):
                    s.block(c.trim, (a + b) / 2 - 0.16, (a + b) / 2 + 0.16, -po - 0.05, -po, zt - 1.0, zt - 0.5, 0.03)
            elif c.style == "loft":
                s.box(c.trim, a, b, -po - 0.02, 0, z0, z0 + 0.22, "k")
    if c.spandrel and c.win != "ribbon":
        for e in wins:                                         # pressed metal between one window and the next
            z0 = c.z(e["k"]) - (0.30 if e["k"] > 1 else -0.12)
            z1 = e["z"] - 0.10
            a, b = e["x"] - e["w"] / 2, e["x"] + e["w"] / 2
            if s.bend:
                s.wall(c.spandrel, a, b, z0, z1, y=-0.012, cut=0.3)
            else:
                s.box(c.spandrel, a, b, -0.012, 0, z0, z1, "k")
            k = max(1, round((b - a) / 0.8))
            with s.near(FINE):
                for i in range(k):
                    p = _outline(a + (b - a) * i / k + 0.06, a + (b - a) * (i + 1) / k - 0.06, z0 + 0.08, z1 - 0.08)
                    if c.style == "deco":                      # a chevron in each
                        cx, w = (p[0][0] + p[1][0]) / 2, p[1][0] - p[0][0]
                        for q in range(3):
                            zz = z0 + 0.14 + q * 0.17
                            if zz + w * 0.42 < z1:
                                s.prism(c.spandrel, [(cx - w / 2, zz), (cx, zz + w * 0.3), (cx + w / 2, zz), (cx + w / 2, zz + 0.07), (cx, zz + w * 0.3 + 0.07), (cx - w / 2, zz + 0.07)], -0.035, -0.012)
                    else:
                        s.ring(c.spandrel, p, _inset(p, 0.035), -0.034, -0.012, out=-0.012)
                        s.prism(c.spandrel, _inset(p, 0.12), -0.028, -0.012)
    if c.win == "ribbon":
        for k in range(1, c.floors):                           # the edge of each floor, and panels under the glass
            s.box(c.trim, 0, L, -0.10, 0, c.z(k) - 0.18, c.z(k) + 0.12, "klr")
            z0, z1 = c.z(k) + 0.12, c.z(k) + c.sill - 0.05
            for e in [e for e in wins if e["k"] == k]:
                a, b = e["x"] - e["w"] / 2, e["x"] + e["w"] / 2
                q = max(1, round((b - a) / 1.25))
                s.box(c.spandrel, a, b, -0.02, 0, z0, z1, "k")
                with s.near(FINE):
                    for i in range(q + 1):
                        t = a + (b - a) * i / q
                        s.box("Zinc", t - 0.02, t + 0.02, -0.045, 0, z0, z1, "ktb")
        if c.fins:
            for x in lines:
                a, b = max(0, x - 0.16), min(L, x + 0.16)
                s.box(c.trim, a, b, -0.26, 0, 0.0 if ground != "shops" else GROUND - 0.18, c.H + 0.3, "k")
        s.box(c.trim, 0, L, -0.26, 0, c.H - 0.18, c.H + 0.3, "klr")
    if c.quoins and not s.bend:
        _quoins(s, 0, 0.62, top, 1, c.trim); _quoins(s, L, 0.62, top, -1, c.trim)
    if c.wall == "Clapboard":                                  # corner boards and a board at the foot
        for a, b in ((0, 0.13), (L - 0.13, L)):
            s.box(c.trim, a, b, -0.05, 0, 0.45, top, "ktb")
        s.box(c.trim, 0, L, -0.06, 0, GROUND - 0.10, GROUND + 0.10, "klr")
    if c.balcony and role != "side" and not s.bend:
        done = set()
        ks = [k for k in range(1, c.floors)]
        for e in wins:
            if e["k"] == 1 and c.balcony >= 1 and n > 2:
                continue
            if r.random() < c.balcony * (0.75 if e["k"] < 3 else 0.35):
                balcony(s, e["x"], e["z"] - 0.09, min(e["w"] + 0.62, bw - 0.12), 0.5, c.trim, belly=r.random() < 0.6)
        if c.balcony >= 1 and n > 2:
            balcony(s, L / 2, c.z(1) + c.sill - 0.09, min(L - 1.2, bw * (n - 1)), 0.85, c.trim)
    if c.anchors:
        with s.near(FINE + 10):                                # iron stars on the ends of the floor beams
            for k in range(1, c.floors):
                for x in lines[1:-1] if n > 1 else []:
                    p = [(x + math.cos(t) * q, c.z(k) - 0.15 + math.sin(t) * q) for i in range(10) for t, q in [(math.pi / 2 + i * math.pi / 5, 0.20 if i % 2 == 0 else 0.08)]]
                    s.prism("Ironwork", p, -0.035, 0.0)
                    s.lathe("Ironwork", 0, 0, [(0, 0)], 3) if False else None
    if c.hoist and role == "main" and c.style == "mill" and c.floors > 2 and n > 1:
        x = mid[n // 2] if n % 2 else lines[n // 2]
        s.box("Ironwork", x - 0.07, x + 0.07, -1.25, 0.0, top - 0.42, top - 0.22, "k")
        s.lathe("Ironwork", x, -1.1, [(0.0, top - 0.62), (0.09, top - 0.60), (0.09, top - 0.46), (0.0, top - 0.44)], 8)
        with s.near(FINE):
            s.tube("Ironwork", [(x, -1.1, top - 0.6), (x, -1.1, top - 1.9)], 0.008, 4)
            s.tube("Ironwork", [(x, -1.1, top - 1.9), (x + 0.05, -1.1, top - 1.98), (x + 0.03, -1.1, top - 2.08), (x - 0.05, -1.1, top - 2.06)], 0.014, 5)
    if c.fire and role != "corner" and c.floors > 2 and not s.bend and n > 1 and (c.fire is True or r.random() < c.fire * (1 if role == "main" else 0.6)):
        i = r.randrange(0, n - 1)
        x = lines[i + 1]
        w = min(4.6, max(3.7, bw * 1.7))
        x = min(max(x, w / 2 + 0.1), L - w / 2 - 0.1)
        if L > w + 0.2:
            fire_escape(s, x, c.z(1) + 0.10, c.floors - 1, w, flip=r.random() < 0.5)
    # ---- time
    walls = [w for w in ("Brick soot", "Brick red", "Brick buff", "Brick common") if w == c.wall]
    if walls and not s.bend:
        for _ in range(r.choice((0, 1, 1, 2))):
            i, k = r.randrange(n + 1), r.randrange(1, c.floors) if c.floors > 1 else 0
            gap = bw - ww - (0.1 if not c.pier else 9)
            if gap > 0.4 and 0 < i < n:
                z = c.z(k) + r.uniform(0.1, 1.6)
                _patch(s, lines[i] - gap / 2 + 0.05, lines[i] + gap / 2 - 0.05, z, z + r.uniform(0.6, 1.5), r.choice([w for w in ("Brick red", "Brick common", "Brick soot") if w != c.wall]))
    if role != "corner" and c.dish and c.room == "home" and r.random() < c.dish and wins and not s.bend:
        e = r.choice(wins)
        dish(s, e["x"] + e["w"] / 2 + 0.22, e["z"] - 0.3, 0.0, 0.3, r.uniform(-10, 40))
    if not s.bend and not c.pier and c.win != "ribbon" and r.random() < 0.75:
        cables(s, 0.05, L - 0.05, GROUND + 0.19 + r.uniform(0, 0.04), r.choice((2, 3, 4)))
    if role != "corner" and L > 3:
        x = 0.14 if r.random() < 0.5 else L - 0.14
        if c.style != "office60" and not s.bend:
            po = c.pier[1] if c.pier else 0.03
            downpipe(s, x, 0.0, top - 0.5, -po if c.pier else 0.0 if not c.quoins else -0.03)


def _bands(s, path, c, ground):
    """Mouldings that run round every street front without a break."""
    if c.style == "shed":
        s.sweep(c.trim, path, [(0, 2.96), (0.05, 2.98), (0.05, 3.04), (0, 3.08)])
        return
    if ground != "shops" and c.style not in ("office60",):
        for run in _cut(path, c.gaps):
            s.sweep(c.base if c.base != c.wall else c.trim, run, PROFILES["base"], turn=0)
    if c.style == "harbour":
        return
    if c.style not in ("office60",):
        s.sweep(c.trim, path, [(a, GROUND - 0.02 + b) for a, b in PROFILES["string"]])
    if c.string:
        for k in range(2, c.floors):
            s.sweep(c.trim, path, [(a * 0.7, c.z(k) - 0.02 + b * 0.7) for a, b in PROFILES["string"]])


def _cut(path, gaps):
    """The plan without its doorways: gaps are (from, to) along it."""
    p = [Vector(q[:2]) for q in path]
    run = [0.0]
    for a, b in zip(p, p[1:]):
        run.append(run[-1] + (b - a).length)

    def at_(t):
        for i in range(len(p) - 1):
            if t <= run[i + 1] + 1e-6:
                return tuple(p[i].lerp(p[i + 1], (t - run[i]) / max(1e-6, run[i + 1] - run[i])))
        return tuple(p[-1])
    t, out = 0.0, []
    for a, b in sorted(gaps) + [(run[-1], run[-1])]:
        if a - t > 0.03:
            out.append([at_(t)] + [tuple(q) for q, d in zip(p, run) if t + 1e-3 < d < a - 1e-3] + [at_(a)])
        t = max(t, b)
    return out


# ---------------------------------------------------------------- backs and sides
def _party(s, L, c, z0, z1):
    """A wall that was never meant to be seen: flues, the ghost of the house next door, bricks from three yards."""
    r = c.r
    m = c.side
    if z1 - z0 < 0.3:
        return
    wins = []
    if L > 6 and c.r.random() < 0.55:                          # a few small windows somebody was allowed
        x = r.uniform(L * 0.4, L * 0.75)
        for k in range(1, c.floors):
            if c.z(k) + 1.1 > z0 and c.z(k) + 2.4 < z1:
                wins.append((x - 0.38, x + 0.38, c.z(k) + 1.1, c.z(k) + 2.35, 0))
    s.wall(m, 0, L, z0, z1, wins, off=c.off)
    for w in wins:
        s.reveal(m, _outline(*w[:4]), 0, 0.14, off=c.off)
        window(s, (w[0] + w[1]) / 2, w[2], w[1] - w[0], w[3] - w[2], "sash", 0, "Paint cream", c.on(2), "home", 0.14, "1/1", plain=True)
        _sill(s, (w[0] + w[1]) / 2, w[2], w[1] - w[0], "Dressed stone", 0.04, 0.08)
    free = lambda a, b: all(b < w[0] - 0.1 or a > w[1] + 0.1 for w in wins)
    x = L * r.uniform(0.22, 0.32)
    if free(x - 0.8, x + 0.8) and z1 - z0 > 3:                 # chimney breast
        s.box(m, x - 0.75, x + 0.75, -0.22, 0, z0, z1 + 0.2, "k" if z0 > 0.1 else "kb", off=c.off)
        s.box("Dressed stone", x - 0.80, x + 0.80, -0.27, 0.05, z1 + 0.2, z1 + 0.28, "")
        s.prism(m, [(0, z0 - 0.35), (-0.22, z0), (0, z0)], x - 0.75, x + 0.75, "x", ends=2) if z0 > 0.5 else None
    if z1 - z0 > 5 and r.random() < 0.8:                       # where a lower house leaned on this one: its roof line, its plaster
        g = r.uniform(0.35, 0.6) * (z1 - z0) + z0
        a, b = L * 0.42, L * r.uniform(0.8, 0.97)
        if free(a, b):
            q = 0.004
            s.flat("Stucco cream" if m not in ("Stucco cream", "Concrete") else "Concrete" if m != "Concrete" else "Stucco cream", [(a, z0 + (0.0 if z0 > 0.1 else 0.3)), (b, z0 + (0.0 if z0 > 0.1 else 0.3)), (b, g), ((a + b) / 2, g + 1.3), (a, g)], -q)
            s.arch("Zinc", [(b + 0.05, g), ((a + b) / 2, g + 1.38), (a - 0.05, g)], 0.09, -0.05, 0.0)
            if g - z0 > 3.4:
                s.box("Brick soot", (a + b) / 2 - 0.5, (a + b) / 2 + 0.5, -0.02, 0, z0 + (0.4 if z0 < 1 else 0.05), z0 + 1.4, "k")
    for _ in range(3 if m.startswith("Brick") else 1 if m != "Concrete" else 0):
        a = r.uniform(0.2, max(0.3, L - 2.2))
        z = r.uniform(z0 + 0.3, max(z0 + 0.4, z1 - 2))
        if free(a, a + 1.8):
            _patch(s, a, a + r.uniform(0.7, 1.7), z, min(z1 - 0.2, z + r.uniform(0.5, 1.6)), r.choice(("Brick red", "Brick soot", "Brick buff")), -0.0055)
    if z0 < 0.1:
        s.box("Concrete", 0, L, -0.03, 0, 0, 0.35, "klrb")


def _rear(s, L, c, z0, z1):
    """The side the pipes are on."""
    r = c.r
    m = c.side
    n = max(1, round(L / 2.7))
    bw = L / n
    hs, ds = [], []
    stair = r.randrange(n)
    for k in range(c.floors):
        for i in range(n):
            x = (i + 0.5) * bw
            if k == 0:
                if i == stair:
                    ds.append((x - 0.47, x + 0.47, 0, 2.15, 0))
                elif r.random() < 0.6:
                    hs.append((x - 0.5, x + 0.5, 1.5, 2.8, 0))
                continue
            w, h, z = (0.5, 0.42, 0.42)[0], 1.55, c.z(k) + 0.85
            if i == stair:
                w, z = 0.42, c.z(k) - 0.65
            if r.random() < 0.05:
                continue
            hs.append((x - w, x + w, z, z + h, 0.10 if m != "Concrete" else 0))
    hs = [h for h in hs if h[2] > z0 + 0.1 and h[3] < z1 - 0.1]
    ds = ds if z0 < 0.1 else []
    s.wall(m, 0, L, z0, z1, hs + ds, off=c.off)
    for h in hs:
        x, w = (h[0] + h[1]) / 2, h[1] - h[0]
        o = _outline(*h)
        s.reveal(m, o, 0, 0.14, off=c.off)
        if r.random() < 0.06:
            s.flat("Brick red" if r.random() < 0.5 else "Old timber", o, 0.05)
        else:
            window(s, x, h[2], w, h[3] - h[2], "sash", h[4], "Paint cream" if c.frame != "Zinc" else "Paint dark", c.on(max(0, (h[2] - GROUND) / STOREY)), "home" if c.room == "home" else "office", 0.14, "1/1", plain=True)
            if h[2] < 2:
                with s.near(FINE + 10):
                    for q in range(6):
                        s.box("Ironwork", h[0] + 0.05 + q * (w - 0.1) / 5 - 0.008, h[0] + 0.05 + q * (w - 0.1) / 5 + 0.008, 0.02, 0.036, h[2], h[3] - 0.03, "tb")
            elif r.random() < 0.10 and w > 0.9:
                aircon(s, x, h[2] + 0.06, 0.04, "window")
        _sill(s, x, h[2], w, "Dressed stone", 0.05, 0.09)
        with s.near(FINE):
            _voussoirs(s, x, h[3], w, h[4], "Brick red", 0.21) if h[4] else None
    for h in ds:
        x = (h[0] + h[1]) / 2
        s.reveal(m, _outline(*h[:4]), 0, 0.16, bottom=False)
        door(s, x, h[1] - h[0], 2.15, 0, "steel", "Paint dark", "Paint dark", 0.14, 0, False)
    for i in range(1, n):                                      # soil stacks with their branches
        if r.random() < 0.55:
            x = i * bw
            s.tube("Ironwork", [(x, -0.10, z0 + 0.05), (x, -0.10, z1 + 1.0)], 0.055, 5)
            for k in range(1, c.floors):
                if c.z(k) > z0 + 0.3:
                    q = r.choice((-1, 1)) * r.uniform(0.35, 0.7)
                    with s.near(FINE + 15):
                        s.tube("Ironwork", [(x + q, 0.0, c.z(k) + 0.55), (x + q, -0.07, c.z(k) + 0.52), (x + q * 0.4, -0.09, c.z(k) + 0.42), (x, -0.10, c.z(k) + 0.22)], 0.032, 5)
            with s.near(FINE):
                z = z0 + 1
                while z < z1:
                    s.box("Ironwork", x - 0.1, x + 0.1, -0.06, 0, z - 0.02, z + 0.02, "k"); z += 1.8
    downpipe(s, L - 0.2, z0, z1 - 0.2)
    if c.floors > 1 and r.random() < 0.6:
        aircon(s, r.uniform(0.6, L - 0.8), z0 + r.uniform(2.9, 3.2) if z0 < 0.1 else z0 + 0.6, 0, "wall")
    cables(s, 0.1, L - 0.2, max(z0 + 0.4, GROUND - 0.25), 3)
    with s.near(FINE):
        for k in range(1, c.floors):                           # air bricks
            for i in range(n):
                if c.z(k) + 0.3 > z0:
                    s.box("Stucco red", i * bw + 0.35, i * bw + 0.58, -0.006, 0, c.z(k) + 0.22, c.z(k) + 0.37, "k")
    s.box("Concrete", 0, L, -0.03, 0, 0, 0.3, "klrb") if z0 < 0.1 else None


# ---------------------------------------------------------------- a whole building
def _mass(s, street, rest, c, side_ground="blank", bays=None):
    """street: [(p, q, radius or None, role)] walked left to right as seen from outside. rest: [(p, q, kind, from z)] on round the back."""
    path, info, run = [], [], 0.0
    c.gaps = []
    for p, q, rad, role in street:
        d = (q[0] - p[0], q[1] - p[1])
        yaw = math.degrees(math.atan2(d[1], d[0]))
        l = math.hypot(*d)
        g = c.ground if role == "main" else ("doors" if role == "corner" and c.ground == "shops" else c.ground if role == "corner" else side_ground)
        if rad:
            half = math.asin(min(1, l / 2 / rad))
            yaw -= math.degrees(half)
            l = 2 * half * rad
        with s.turn(p[0], p[1], 0, yaw):
            s.bend = rad
            e = elevation(s, l, c, g, role, bays if role == "main" else None)
        e.update(x=p[0], y=p[1], yaw=yaw, role=role, radius=rad, ground=g)
        info.append(e)
        c.gaps += [(run + k["x"] - k["w"] / 2 - 0.02 - (0.14 if k["z"] else 0), run + k["x"] + k["w"] / 2 + 0.02 + (0.14 if k["z"] else 0)) for k in e["doors"]] + [(run + a, run + b) for a, b in e["bays"]]
        pts = [p]
        if rad:
            a0 = math.radians(yaw)
            k = max(3, int(l / 0.45))
            for i in range(1, k):
                a = i * l / k / rad
                x, y = math.sin(a) * rad, rad - math.cos(a) * rad
                pts.append((p[0] + x * math.cos(a0) - y * math.sin(a0), p[1] + x * math.sin(a0) + y * math.cos(a0)))
        path += pts
        run += l
    path.append(street[-1][1])
    _bands(s, path, c, c.ground)
    H = c.H
    roof = H + 0.05
    # ---- the top of the street fronts
    tall = 0.0
    if c.roof in ("gable", "ridge"):
        top = H
    elif c.top:
        z = H - 0.05
        up = cornice(s, path, z, c.top, c.cornice if c.top != "corbel" else c.wall)
        if c.roof == "mansard":
            for e in info:
                with s.turn(e["x"], e["y"], 0, e["yaw"]):
                    s.bend = e["radius"]
                    if e["role"] != "side" or True:
                        for w in {round(w["x"], 3) for w in e["windows"]}:
                            dormer(s, w, up + 0.16, min(1.0, c.w), 1.55, 1.3, c.trim if c.trim != "Dressed stone" else "Paint cream", s.rng.choice(("gable", "round")) if c.style != "brownstone" else "round", c.on(2), c.frame, 0.22, bars=c.bars) if not e["radius"] else None
            top = mansard(s, path, up - 0.10, 2.75, trim=c.trim)
            tall = top - H
            roof = top - 0.02
        else:
            top = up + c.parapet
            parapet(s, path, z, top, c.wall if c.wall not in ("Clapboard",) else c.side, c.cap, 0.3, roof=roof)
            if c.stepped:
                _steps(s, info[0], c, top)
    else:
        top = H + c.parapet
        parapet(s, path, H, top, c.wall if c.wall not in ("Clapboard", "Corrugated") else c.side, c.cap, 0.3, roof=roof)
    # ---- the rest of it
    for p, q, kind, z0 in rest:
        l = math.dist(p, q)
        yaw = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        crown = H + tall + (0.42 if c.roof not in ("gable", "ridge") else 0.0)
        with s.turn(p[0], p[1], 0, yaw):
            if kind == "party":
                _party(s, l, c, z0 if z0 is not None else H, H + tall) if z0 is not None or tall else None
            elif kind == "rear":
                _rear(s, l, c, z0 if z0 is not None else H, H + tall) if z0 is not None or tall else None
        if c.roof not in ("gable", "ridge"):
            parapet(s, [p, q], H + tall if z0 is not None else roof, crown, c.side, "Stucco red" if c.r.random() < 0.3 else "Concrete", 0.26, roof=roof)
            if c.roof == "mansard" and kind == "party":        # the fire wall that stands proud of the slates
                with s.turn(p[0], p[1], 0, yaw):
                    a, b = (0.12, 1.0) if math.dist(p, path[-1]) < 0.01 else (l - 1.0, l - 0.12)
                    s.box(c.side, a, b, 0.0, 0.26, H, crown, "bt")
    foot = path + [q for _, q, _, _ in rest][:-1]
    if c.roof not in ("gable", "ridge"):
        t = _tess(foot)
        s.add("Tar roof", [(x, y, roof) for x, y in foot], [(a, b, d, -1) for a, b, d in t], off=c.off)
        _on_roof(s, foot, roof, c, tall)
    return dict(roof=round(roof, 3), top=round(top, 3), sides=info, bays=info[0]["bays"] if len(info) == 1 else next(e for e in info if e["role"] == "main")["bays"],
                doors=[k["x"] for k in next(e for e in info if e["role"] == "main")["doors"]], path=path, footprint=foot, height=H)


def _steps(s, e, c, top):
    """A deco skyline: the parapet climbs to the middle, with a fan or fins on it."""
    main = e
    L = main["length"]
    if L < 5 or main["radius"]:
        return
    with s.turn(main["x"], main["y"], 0, main["yaw"]):
        m = L / 2
        for w, h in ((L * 0.62, 0.55), (L * 0.40, 1.05), (L * 0.20, 1.6)):
            s.box(c.wall, m - w / 2, m + w / 2, -0.04, 0.34, top - 0.2, top + h, "b", off=c.off)
            s.box(c.trim, m - w / 2 - 0.05, m + w / 2 + 0.05, -0.09, 0.39, top + h, top + h + 0.09, "")
        for i in range(-2, 3):
            s.box(c.trim, m + i * 0.28 - 0.06, m + i * 0.28 + 0.06, -0.16, 0.0, top - 1.2 - (2 - abs(i)) * 0.3, top + 1.75 - abs(i) * 0.32, "k")
        with s.near(FINE):
            for sgn in (-1, 1):
                for i in range(5):
                    a = math.radians(12 + i * 17)
                    x0, z0 = m + sgn * 0.75, top + 0.02
                    p = [(x0 + sgn * math.cos(a) * 0.12, z0 + math.sin(a) * 0.12), (x0 + sgn * math.cos(a - 0.09) * (0.95 - i * 0.05), z0 + math.sin(a - 0.09) * (0.95 - i * 0.05) * 0.9), (x0 + sgn * math.cos(a + 0.09) * (0.95 - i * 0.05), z0 + math.sin(a + 0.09) * (0.95 - i * 0.05) * 0.9)]
                    s.prism(c.trim, p, -0.075, -0.03)


def _on_roof(s, foot, z, c, tall):
    r = c.r
    xs, ys = [p[0] for p in foot], [p[1] for p in foot]
    lo, hi = (min(xs), min(ys)), (max(xs), max(ys))
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    used = []

    def free(rad, tries=40, deep=0.0):
        for _ in range(tries):
            x, y = r.uniform(lo[0] + rad, hi[0] - rad) if hi[0] - lo[0] > 2 * rad else cx, r.uniform(lo[1] + rad + 1.2 + deep, hi[1] - rad) if hi[1] - lo[1] > 2 * rad + 1.3 + deep else cy
            if all(CT.inside((x + a * rad, y + b * rad), foot) for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1))) and all(math.hypot(x - a, y - b) > rad + q for a, b, q in used):
                used.append((x, y, rad))
                return x, y
        return None
    # felt laid over felt, silver paint, slabs to walk on: a roof is a diary
    for _ in range(r.choice((2, 3, 4, 5))):
        a, b = r.uniform(0.8, 2.6), r.uniform(0.8, 4.0)
        x, y, q = r.uniform(lo[0] + 1, hi[0] - 1), r.uniform(lo[1] + 1, hi[1] - 1), r.uniform(-0.05, 0.05)
        p = [(x - a / 2, y - b / 2 + q), (x + a / 2, y - b / 2), (x + a / 2 + q, y + b / 2), (x - a / 2 + q, y + b / 2 - q)]
        if all(CT.inside(e, foot) and min(e[0] - lo[0], hi[0] - e[0], e[1] - lo[1], hi[1] - e[1]) > 0.32 for e in p) and len(foot) == 4:
            s.add(r.choice(("Zinc", "Slate", "Concrete", "Tar roof")), [(*e, z + 0.004 + _ * 0.0015) for e in p], ((0, 1, 2, 3),))
    for what in c.roofs:
        if what == "tank" and c.floors > 3 and r.random() < (0.75 if c.roofs.count("tank") else 0):
            p = free(1.9)
            if p:
                roof_tank(s, *p, z, r.uniform(1.15, 1.45), r.uniform(2.1, 2.7), r.uniform(1.6, 3.0))
        elif what == "penthouse":
            p = free(1.9, deep=1.8)
            if p:
                with s.turn(p[0], p[1], 0, r.choice((0, 90, 180, -90))):
                    penthouse(s, 0, 0, z, r.uniform(2.2, 2.8), r.uniform(2.6, 3.6), r.uniform(2.35, 2.6), c.side if r.random() < 0.7 else r.choice(("Brick common", "Corrugated", "Stucco cream")), kind=r.choice(("box", "slope", "slope", "lift")))
        elif what == "skylight":
            for _ in range(r.choice((1, 2))):
                p = free(1.1)
                if p:
                    skylight(s, *p, z, r.uniform(1.4, 2.0), 1.1, r.random() < 0.3)
        elif what == "chimney":
            for sx in (lo[0] + 0.55, hi[0] - 0.55):
                p = (sx, r.uniform(lo[1] + 2.0, max(lo[1] + 2.1, cy)))
                if CT.inside(p, foot) and all(math.hypot(p[0] - a, p[1] - b) > 0.8 + q for a, b, q in used):
                    used.append((*p, 0.8))
                    with s.turn(p[0], p[1], 0, 90):
                        chimney(s, 0, 0, z, r.uniform(1.4, 2.1), 1.1, 0.5, r.choice((2, 3, 4)), c.side if c.wall != "Brick red" else "Brick red")
        elif what == "aircon":
            p = free(1.0)
            if p:
                aircon(s, p[0], z, p[1], "roof")
        elif what == "aerial":
            p = free(0.4)
            if p:
                aerial(s, *p, z, r.uniform(1.5, 3.5))
        elif what == "vents":
            for _ in range(r.choice((2, 3, 4))):
                p = free(0.35)
                if p:
                    vents(s, *p, z, 1, 0.05)
    with s.near(FINE):                                         # seams in the felt, a pool that never dries
        for _ in range(3):
            p = free(0.6)
            if p:
                q = [(p[0] + math.cos(t) * r.uniform(0.4, 0.9), p[1] + math.sin(t) * r.uniform(0.4, 0.9)) for t in np.linspace(0, 6.28, 9)[:-1]]
                s.add("Tar roof", [(a, b, z + 0.006) for a, b in q], [(0, i, i + 1, -1) for i in range(1, 7)])


def building(w=8.0, d=12.0, floors=4, style="italianate", seed=0, ground=None, bays=None, left=True, right=True, back=True, roof=None, lit=None, corner=None, side_ground="blank", **kw):
    """See the top of the file."""
    c = _Plan(style, floors, seed, lit, {**kw, "ground": ground, "roof": roof})
    s = Soup(f"{style}{seed}")
    from_ = lambda q: 0.0 if q is True else None if q in (False, None) else float(q)
    street = [((0, 0), (w, 0), None, "main")]
    if corner in ("left", "both"):
        street.insert(0, ((0, d), (0, 0), None, "side"))
    if corner in ("right", "both"):
        street.append(((w, 0), (w, d), None, "side"))
    rest = []
    if corner not in ("right", "both"):
        rest.append(((w, 0), (w, d), "party", from_(right)))
    rest.append(((w, d), (0, d), "rear", from_(back)))
    if corner not in ("left", "both"):
        rest.append(((0, d), (0, 0), "party", from_(left)))
    if c.style == "shed" and c.roof == "saw":
        pass
    out = _mass(s, street, rest, c, side_ground, bays)
    if c.roof in ("gable", "ridge"):
        out.update(_pitched(s, w, d, c, from_(left) is not None or corner in ("left", "both"), from_(right) is not None or corner in ("right", "both")))
    s.flush("Facade")
    out.update(w=w, d=d, style=style)
    return out


def _pitched(s, w, d, c, left, right):
    r, H = c.r, c.H
    shed_ = c.style == "shed"
    if c.roof == "gable":
        rise = w / 2 * (0.42 if shed_ else 1.12)
        m = c.wall
        for y, yaw in ((0, 0), (d, 180)):
            with s.turn(0 if yaw == 0 else w, y, 0, yaw):
                front = yaw == 0
                hs = []
                gw, gh = min(0.92, w * 0.2), 1.35
                if not shed_:
                    hs = [(w / 2 - gw / 2, w / 2 + gw / 2, H + 0.55, H + 0.55 + gh, 0)]
                if m == "Clapboard" and front:
                    _boards(s, m, 0, w, H, H + rise - 0.02, hs, gable=(w / 2, H, rise))
                else:
                    mm = m if front or shed_ else c.side
                    if hs:
                        a, b, z0, z1, _ = hs[0]
                        t = lambda z: ((z - H) / rise * w / 2, w - (z - H) / rise * w / 2)
                        s.flat(mm, [(0, H), (w, H), (t(z0)[1], z0), (t(z0)[0], z0)], 0, off=c.off)
                        s.flat(mm, [(t(z0)[0], z0), (a, z0), (a, z1), (t(z1)[0], z1)], 0, off=c.off); s.flat(mm, [(b, z0), (t(z0)[1], z0), (t(z1)[1], z1), (b, z1)], 0, off=c.off)
                        s.flat(mm, [(t(z1)[0], z1), (t(z1)[1], z1), (w / 2, H + rise)], 0, off=c.off)
                    else:
                        s.flat(mm, [(0, H), (w, H), (w / 2, H + rise)], 0, off=c.off)
                for a, b, z0, z1, _ in hs:
                    s.reveal(c.trim, _outline(a, b, z0, z1), -0.03, 0.11)
                    window(s, w / 2, z0, b - a, z1 - z0, "sash" if front else "casement", 0, c.frame, c.on(2), "home", 0.11, c.bars)
                    if front:
                        _dress(s, c, dict(x=w / 2, z=z0, w=b - a, h=z1 - z0, rise=0, k=c.floors, i=0))
                if front and c.hoist and not shed_:            # the beam they brought the cargo up on
                    zz = H + rise - 0.95
                    s.box("Old timber", w / 2 - 0.08, w / 2 + 0.08, -1.05, 0.0, zz, zz + 0.2, "k")
                    s.prism("Old timber", [(0, zz - 0.5), (-0.55, zz), (-0.42, zz), (0, zz - 0.38)], w / 2 - 0.05, w / 2 + 0.05, "x", ends=2)
                    with s.near(FINE):
                        s.lathe("Ironwork", w / 2, -0.92, [(0.0, zz - 0.2), (0.07, zz - 0.18), (0.07, zz - 0.04), (0.0, zz - 0.02)], 8)
                        s.tube("Ironwork", [(w / 2, -0.92, zz - 0.18), (w / 2 + 0.01, -0.92, zz - 1.0)], 0.007, 4)
                if shed_ and front:
                    zz = H + rise * 0.45
                    s.box("Paint dark", w / 2 - 0.6, w / 2 + 0.6, -0.03, 0, zz - 0.4, zz + 0.4, "k")
                    with s.near(FINE):
                        for i in range(8):
                            s.quad("Zinc", (w / 2 - 0.55, -0.05, zz - 0.36 + i * 0.09), (w / 2 + 0.55, -0.05, zz - 0.36 + i * 0.09), (w / 2 + 0.55, -0.032, zz - 0.29 + i * 0.09), (w / 2 - 0.55, -0.032, zz - 0.29 + i * 0.09))
        top = gable_roof(s, w, d, H, rise, "y", "Slate" if not shed_ else "Corrugated", c.trim if not shed_ else "Zinc", 0.28)
        if shed_:
            for i in range(int(d / 4)):                        # roof lights, one patched
                for sgn in (-1, 1):
                    y = 2.2 + i * 4
                    if y > d - 1.5 or r.random() < 0.2:
                        continue
                    k = rise / (w / 2)
                    x0, x1 = w / 2 + sgn * w * 0.14, w / 2 + sgn * w * 0.36
                    z0, z1 = H + rise - abs(x0 - w / 2) * k + 0.10, H + rise - abs(x1 - w / 2) * k + 0.10
                    q = [(x1, y + 0.6 * sgn * -1, z1), (x1, y + 0.6 * sgn, z1), (x0, y + 0.6 * sgn, z0), (x0, y - 0.6 * sgn, z0)]
                    lit_ = r.random() < 0.25
                    s.add("Curtain lit" if lit_ else "Paint dark", [(a, b, e - 0.01) for a, b, e in q], ((0, 1, 2, 3),))
                    s.add("Window glass", q, ((0, 1, 2, 3),))
            for _ in range(3):
                y = r.uniform(1.5, d - 1.5)
                s.lathe("Zinc", w / 2, y, [(0.22, top), (0.18, top + 0.35), (0.32, top + 0.40), (0.36, top + 0.62), (0.2, top + 0.85), (0, top + 0.9)], 12)
        else:
            x = w * r.choice((0.24, 0.76))
            z = H + rise * (1 - abs(x - w / 2) / (w / 2))
            with s.turn(x, d * r.uniform(0.3, 0.6), 0, 90):
                chimney(s, 0, 0, z - 0.4, rise * 0.5 + 1.4, 0.95, 0.5, r.choice((2, 3)), "Brick red")
            for sgn in (-1, 1):                                # a dormer on a slope the street can see
                if r.random() < 0.7 and d > 6:
                    y = d * 0.35 if sgn < 0 else d * 0.5
                    k = rise / (w / 2)
                    face = w * 0.14
                    with s.turn(0 if sgn < 0 else w, y, 0, -90 if sgn < 0 else 90):
                        dormer(s, 0, H + face * k - 0.05, 0.9, 1.35, 1.7, c.trim, "gable", c.on(2), c.frame, face, bars="2/2")
        return dict(roof=round(H, 3), top=round(top, 3))
    # ridge along the street
    rise = min(d / 2 * 0.85, 4.4)
    with s.turn(0, 0, 0):
        top = gable_roof(s, w, d, H, rise, "x", "Slate", c.trim, 0.42)
        for x, yaw, show in ((w, 90, right), (0, -90, left)):
            with s.turn(x, 0 if yaw > 0 else d, 0, yaw):
                s.flat(c.side, [(0, H), (d, H), (d / 2, H + rise)], 0, off=c.off)
                s.box(c.side, d / 2 - 0.8, d / 2 + 0.8, 0.0, 0.5, H + rise * 0.6, H + rise + 1.1, "b", off=c.off)
                s.box("Dressed stone", d / 2 - 0.87, d / 2 + 0.87, -0.06, 0.57, H + rise + 1.1, H + rise + 1.2, "")
                for i in range(4):
                    s.lathe("Stucco red", d / 2 - 0.55 + i * 0.37, 0.25, [(0.12, H + rise + 1.18), (0.09, H + rise + 1.55), (0.12, H + rise + 1.6), (0.12, H + rise + 1.66), (0.07, H + rise + 1.66)], 8)
        n = max(1, round(w / 2.6))
        k = rise / (d / 2)
        for i in range(n):
            if r.random() < 0.85:
                dormer(s, (i + 0.5) * w / n, H + 0.62 * k + 0.05, 0.95, 1.4, 1.9, "Paint cream" if c.trim == "Dressed stone" else c.trim, "gable", c.on(2), c.frame, 0.62, bars=c.bars)
    return dict(roof=round(H, 3), top=round(top, 3))


def corner_building(a=12.0, b=12.0, angle=90.0, floors=5, style="deco", seed=0, cut=2.6, round_=False, depth=11.0, ground="shops", lit=None, ends=(True, True), back=True, side_ground="shops", roof=None, **kw):
    """Two street fronts and the corner between them. See the top of the file."""
    c = _Plan(style, floors, seed, lit, {**kw, "ground": ground, "roof": roof})
    s = Soup(f"corner{style}{seed}")
    t = math.radians(180 - angle)                              # how far the street turns
    A = Vector((0, 0))
    u, v = Vector((1, 0)), Vector((math.cos(t), math.sin(t)))
    X = Vector((a, 0))                                         # where the building lines would meet
    p1, p2, end = X - u * cut, X + v * cut, X + v * b
    if round_:
        rad = cut / math.tan(t / 2) if t > 0.05 else None
        chord = (p2 - p1).length
        rad = chord / 2 / math.sin(t / 2)
        k = max(1, round(t / (math.pi / 2)))
        street = [(tuple(A), tuple(p1), None, "main")]
        ctr = p1 + Vector((0, rad))
        for i in range(k):
            f = lambda q: tuple(ctr + Vector((math.sin(q), -math.cos(q))) * rad)
            street.append((f(t * i / k), f(t * (i + 1) / k), rad, "corner"))
        street.append((tuple(p2), tuple(end), None, "side"))
    else:
        street = [(tuple(A), tuple(p1), None, "main"), (tuple(p1), tuple(p2), None, "corner"), (tuple(p2), tuple(end), None, "side")]
    from_ = lambda q: 0.0 if q is True else None if q in (False, None) else float(q)
    # the back: straight in from each end, or straight across when the block is a wedge
    nb = Vector((-v.y, v.x))
    d = min(depth, b * 0.98, a * 0.98)
    if angle < 60:
        rest = [(tuple(end), tuple(A), "rear", from_(back))]
    else:
        q1 = end + nb * d
        q0 = A + Vector((0, 1)) * d
        # inner corner: where the two backs meet
        k = (q0.y - q1.y) / v.y if abs(v.y) > 1e-6 else 0
        m = q1 + v * k
        rest = [(tuple(end), tuple(q1), "party", from_(ends[1]))]
        if (m - q1).dot(v) < -0.5 and m.x > 0.5:
            rest += [(tuple(q1), tuple(m), "rear", from_(back)), (tuple(m), tuple(q0), "rear", from_(back))]
        else:
            rest += [(tuple(q1), tuple(q0), "rear", from_(back))]
        rest += [(tuple(q0), tuple(A), "party", from_(ends[0]))]
    out = _mass(s, street, rest, c, side_ground)
    s.flush("Facade")
    return out


def curved_building(points, d=11.0, floors=4, style="stucco", seed=0, houses=None, ground="doors", lit=None, ends=(True, True), back=True, roof=None, **kw):
    """A terrace along a curve: points are the building line, left to right as the street sees it. See the top of the file."""
    p = [Vector(q[:2]) for q in points]
    run = [0.0]
    for a, b in zip(p, p[1:]):
        run.append(run[-1] + (b - a).length)
    n = houses or max(1, round(run[-1] / 7.0))
    at_ = lambda t: next(p[i].lerp(p[i + 1], (t - run[i]) / (run[i + 1] - run[i])) for i in range(len(p) - 1) if t <= run[i + 1] + 1e-6)
    q = [at_(run[-1] * i / n) for i in range(n + 1)]
    out = []
    o = K.lib.offsets([tuple(e) for e in q])
    r = random.Random(f"terrace{seed}")
    for i in range(n):
        a, b = q[i], q[i + 1]
        own = {k: v[i % len(v)] if isinstance(v, list) else v for k, v in kw.items()}
        c = _Plan(style, floors, f"{seed}-{i}", lit, {**own, "ground": ground, "roof": roof})
        s = Soup(f"terrace{seed}{i}")
        ia, ib = a - o[i] * d, b - o[i + 1] * d
        from_ = lambda e: 0.0 if e is True else None if e in (False, None) else float(e)
        rest = [(tuple(b), tuple(ib), "party", from_(ends[1]) if i == n - 1 else None), (tuple(ib), tuple(ia), "rear", from_(back)), (tuple(ia), tuple(a), "party", from_(ends[0]) if i == 0 else None)]
        e = _mass(s, [(tuple(a), tuple(b), None, "main")], rest, c)
        s.flush("Facade")
        out.append(e)
    return out


# ---------------------------------------------------------------- yards
@piece
def wall_strip(s, w=6.0, h=2.6, m="Brick common", cap="Dressed stone", thick=0.3, y=0.0, gaps=(), piers=3.2, glass_=False, both=True):
    """A yard wall 0..w along x, its street face at y. gaps: [(x0, x1)] left open for gates. glass_: broken bottles along the top."""
    r = s.rng
    xs = [0.0] + [e for g in sorted(gaps) for e in g] + [w]
    off = (r.random() * 5, 0, 0)
    with s.turn(0, y, 0):
        for a, b in zip(xs[::2], xs[1::2]):
            if b - a < 0.05:
                continue
            s.box(m, a, b, 0, thick, 0, h, "tb" + ("" if both else "k"), off=off)
            s.sweep(cap, [(a, 0), (b, 0)], [(-thick - 0.05, h), (0.05, h), (0.05, h + 0.07), (-thick / 2, h + 0.15), (-thick - 0.05, h + 0.07), (-thick - 0.05, h)])
            n = max(1, round((b - a) / piers))
            for i in range(n + 1):
                x = a + (b - a) * i / n
                p0, p1 = max(a, x - 0.24), min(b, x + 0.24)
                s.box(m, p0, p1, -0.09, thick + (0.09 if both else 0), 0, h + 0.12, "tb", off=off)
                s.box(cap, p0 - 0.05, p1 + 0.05, -0.15, thick + 0.12, h + 0.12, h + 0.21, "")
            for _ in range(int((b - a) / 3)):
                x = r.uniform(a + 0.3, max(a + 0.31, b - 1.5))
                z = r.uniform(0.2, h * 0.5)
                _patch(s, x, min(b - 0.1, x + r.uniform(0.5, 1.2)), z, z + r.uniform(0.3, 0.9), r.choice([q for q in ("Brick red", "Brick soot", "Brick buff") if q != m]))
            if glass_:
                with s.near(FINE):
                    v, f = [], []
                    for _ in range(int((b - a) * 14)):
                        x, t = r.uniform(a, b), r.uniform(0, 3.14)
                        k = len(v)
                        q, g = r.uniform(0.02, 0.05), r.uniform(0.05, 0.14)
                        v += [(x - q * math.cos(t), thick / 2 - q * math.sin(t), h + 0.12), (x + q * math.cos(t), thick / 2 + q * math.sin(t), h + 0.12), (x + r.uniform(-q, q), thick / 2, h + 0.12 + g)]
                        f += [(k, k + 1, k + 2, -1), (k + 1, k, k + 2, -1)]
                    s.add("Window glass", v, f)
    return h


@piece
def gate(s, w=3.2, h=2.5, x=0.0, y=0.12, kind="iron", m=None, open_=0.0, posts=True):
    """A pair of yard gates centred on x. kind: iron (bars), timber, sheet, mesh. open_: degrees each leaf stands open inward."""
    m = m or dict(iron="Ironwork", timber="Old timber", sheet="Corrugated", mesh="Ironwork")[kind]
    r = s.rng
    if posts:
        for q in (x - w / 2 - 0.08, x + w / 2 + 0.08):
            s.box("Ironwork", q - 0.08, q + 0.08, y - 0.08, y + 0.08, 0, h + 0.12, "b")
            s.box("Ironwork", q - 0.10, q + 0.10, y - 0.10, y + 0.10, h + 0.12, h + 0.17, "")
    for sgn in (-1, 1):
        l = w / 2 - 0.02
        with s.turn(x + sgn * w / 2, y, r.uniform(-0.015, 0.0), (-1 if sgn > 0 else 1) * (open_ + r.uniform(0, 1.5))):
            a, b = (0, l) if sgn < 0 else (-l, 0)
            o = _outline(a, b, 0.10, h)
            s.ring("Ironwork" if kind != "timber" else m, o, _inset(o, 0.055 if kind != "timber" else 0.11), -0.025, 0.025, out=0.025)
            s.ring("Ironwork" if kind != "timber" else m, [(p, q) for p, q in o], _inset(o, 0.055), 0.024, 0.025)
            s.box("Ironwork" if kind != "timber" else m, a, b, -0.02, 0.02, 1.05, 1.11, "lr")
            if kind == "iron":
                n = max(3, int(l / 0.13))
                for i in range(1, n):
                    c = a + (b - a) * i / n
                    s.box(m, c - 0.010, c + 0.010, -0.010, 0.010, 0.13, h + (0.14 if i % 2 else 0.06), "b")
                with s.near(FINE):
                    for i in range(1, n):
                        c = a + (b - a) * i / n
                        k = h + (0.14 if i % 2 else 0.06)
                        s.lathe(m, c, 0, [(0.010, k), (0.024, k + 0.03), (0.0, k + 0.11)], 4)
            elif kind == "mesh":
                with s.near(FINE + 15):
                    n = int(l / 0.16)
                    for i in range(-int(h / 0.16), n):
                        p = [(a + i * 0.16, 0.12), (a + i * 0.16 + h, 0.12 + h)]
                        t0, t1 = max(0, (a - p[0][0]) / h), min(1 - 0.12 / h, (b - p[0][0]) / h)
                        if t1 > t0:
                            q0, q1 = [(p[0][0] + h * t, 0.12 + h * t) for t in (t0, t1)]
                            s.tube(m, [(q0[0], 0, q0[1]), (q1[0], 0, q1[1])], 0.0035, 3)
                            s.tube(m, [(a + b - q0[0], 0.004, q0[1]), (a + b - q1[0], 0.004, q1[1])], 0.0035, 3)
            else:
                s.box(m, a + 0.02, b - 0.02, -0.012, 0.012, 0.12, h - 0.02, "lrtb")
                if kind == "timber":
                    with s.near(FINE):
                        n = max(4, round(l / 0.15))
                        for i in range(n):
                            c = a + (b - a) * i / n
                            s.block(m, c + 0.004, c + l / n - 0.004, -0.03, -0.012, 0.11 + r.uniform(0, 0.04), h - 0.02 + r.uniform(-0.02, 0.03), 0.006)
            with s.near(FINE):
                for e in (0.35, h - 0.35):
                    c0, c1 = (0, l * 0.6) if sgn < 0 else (-l * 0.6, 0)
                    s.box("Ironwork", c0, c1, -0.042, -0.028, e, e + 0.05, "k")
    if abs(open_) < 20:                                             # a chain and a lock that costs more than the gate; nothing hangs in an open gateway
        with s.near(FINE):
            s.tube("Zinc", [(x - 0.06, y - 0.05, 1.10), (x, y - 0.07, 1.03), (x + 0.06, y - 0.05, 1.10)], 0.012, 5)
            s.box("Zinc", x - 0.03, x + 0.03, y - 0.09, y - 0.055, 0.93, 1.01, "")


def shed(w=4.0, d=3.0, h=2.5, seed=0, m="Corrugated", door_="plank"):
    """A lean-to for a yard: 0..w, 0..d, higher at the back. Its door faces the street."""
    s = Soup(f"shed{seed}")
    r = s.rng
    k = 0.45
    x = r.uniform(0.7, max(0.75, w - 0.7))
    s.wall(m, 0, w, 0, h, [(x - 0.45, x + 0.45, 0, 2.05, 0)])
    s.reveal("Old timber", _outline(x - 0.45, x + 0.45, 0, 2.05), 0, 0.08, bottom=False)
    door(s, x, 0.9, 2.05, 0, door_, "Old timber", "Old timber", 0.05, 0, False, 0.0)
    for a, yaw, q in (((w, 0), 90, [(0, 0), (d, 0), (d, h + k), (0, h)]), ((0, d), -90, [(0, 0), (d, 0), (d, h), (0, h + k)])):
        with s.turn(a[0], a[1], 0, yaw):
            s.flat(m, q, 0)
    with s.turn(w, d, 0, 180):
        s.flat(m, [(0, 0), (w, 0), (w, h + k), (0, h + k)], 0)
    e = k / d
    s.add("Corrugated", [(-0.15, -0.25, h + 0.03 - 0.25 * e), (w + 0.15, -0.25, h + 0.03 - 0.25 * e), (w + 0.15, d + 0.1, h + k + 0.05), (-0.15, d + 0.1, h + k + 0.05)], ((0, 1, 2, 3), (3, 2, 1, 0)))
    s.box("Old timber", -0.12, w + 0.12, -0.2, -0.16, h - 0.10, h, "")
    with s.near(FINE):
        for _ in range(3):                                     # bricks and a tyre's worth of weight against the wind
            a, b = r.uniform(0.2, w - 0.4), r.uniform(0.3, d - 0.4)
            s.box("Brick red", a, a + 0.22, b, b + 0.11, h + 0.04 + b * e, h + 0.12 + b * e, "b")
    s.flush("Shed")
    return dict(w=w, d=d, top=h + k)
