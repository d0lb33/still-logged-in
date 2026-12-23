"""Everything that stands in the street.

    import street as S
    with at(x, y, G, yaw): S.hydrant()

Every piece is modelled at the origin, on z 0, its front facing -Y, and returns a list of objects. With yaw 0 it looks at -Y; put it
against the kerb facing the pavement, or against a wall facing the road. A second copy uses the first one's meshes. city.block() already
calls lamp() and ironwork(): do not call those in a block. x by y by z below is the size in metres.

ON THE PAVEMENT
  hydrant(colour)  0.4 0.4 0.76     bin_wire(full, seed)  0.55 0.55 0.8    bin_cast(colour)  0.6 0.65 1.1    mailbox(colour)  0.55 0.55 1.2
  bench(w, back, colour, seed)  w 0.65 0.85     drinking_fountain()  0.6 0.8 1.0      parking_meter(two)     clock(h, (hour, minute))
  bollard("iron" | "steel" | "stone")           chain_bollards(points, step)           railing(points, "quay" | "area" | "pipe")
  newspaper_boxes(n, seed)  0.5 a box           paper_box(colour, taken)               bus_stop()   bus_shelter(posters)  3.8 1.7 2.7
  kiosk(colour, light_)  1.0 1.0 2.45, lit     sign_post("parking" | "stop" | "yield" | "oneway", h)         cabinet(w, colour)  1.3 0.5 1.35
  bike_rack(bikes, seed)  2.0 1.8 with one   bicycle(colour, bag) lying along x             planter("square" | "round", plant, seed)    flagpole(h)  8 m
  cafe(chairs, seed)  0.7 1.5, two chairs tipped on the table for the night     cafe_table()   cafe_chair(colour)
  stall(colour, seed)  2.7 2.0 2.4, sheeted     statue()  the lamp keeper, 2.0 square, 4.1 high               tree_grate(w)
  steam_vent(stack)        light_well(w, d, lit): the wall is at y 0, the well reaches to y -d
WORK AND RUBBISH
  skip(colour, full)  3.75 2.0 1.55      dumpster(colour, shut)  2.1 1.1 1.4      sacks(n, seed)     pallets(n, seed)    crates(n, seed)
  scaffold(w, h, sheeting, seed): the wall is at y 0.75      barrier(w, lamp_)  road_works(L, W, lamps)  4.4 2.2: on the road, clear of a lane
  trench_strip(L, w, seed): a mended trench along x, on the road or the pavement
OVERHEAD
  utility_pole(transformer, h), its crossarm along x. Wires go up outside at(), in the block's metres:
      A, B = S.pole_ends(x1, y1, G, yaw), S.pole_ends(x2, y2, G, yaw)
      for a, b in zip(A, B): S.cables([a, b])
GREEN (cards cut out of art/street_leaves.png; no hair)
  tree("plane" | "lime" | "bare" | "pine", h, seed, leaves, wall)  a full-grown crown reaches 3.5 to 5 m from the trunk. On a pavement
      give wall= the metres to the building behind it (+Y), which keeps the crown off the facade; stand it in a tree_grate.
      Leaves start at 2.8 m or higher, but a pine at 2 m: pines are for the park and the cliffs
  hedge(points, h, w)   shrub(h, seed)   ivy((w, h) or (w, h, x, z), seed, bare) on a wall at y 0    grass_tufts(points, every, seed)
  puddle_leaves(points, seed)
LIGHT THINGS that can be knocked over are built by things/*.py from cone, bin_wire, crate, board, paper_box, cafe_chair, barrel and bag:
in a block say loose(kind, x, y) for those, not these functions.

Points are (x, y) or (x, y, z) in the frame you are in. Keep 1.5 m of every pavement open, and doors and zebras clear.
Lights that come with a piece: lamp, bus_shelter, kiosk, statue, road_works (two small amber ones).
Paint colours: PAINTS. Pictures: the keys of art/street_sheet.json, laid with pic(). Both come from blender/art_street.py.
"""
import json
import math
import random
from contextlib import contextmanager

import bpy
import numpy as np
from mathutils import Matrix, Vector

import kit as K
import lib
from kit import ART, C, MATS, SCANS, glass, glow, kelvin, light, mat, meta, panel
from lib import box, lathe, mesh, put, sweep, tube

HERE_ART = ART / "street_sheet.json"
SHEET = json.loads(HERE_ART.read_text())
CELLS = json.loads((ART / "street_leaves.json").read_text())
PAINTS = ["red", "blue", "green", "black", "cream", "yellow", "orange", "grey", "olive", "burgundy", "teal", "flag", "white", "steel", "brown", "canvas"]
CASTS = ["water", "telephone", "power", "sewer", "tread", "bars", "tiles", "rings"]


# ---------------------------------------------------------------- materials: made once, by name
def M(name):
    """A street material by its short name."""
    return dict(
        iron=lambda: _tag("paint", "black"),                   # old cast iron under many coats of black
        zinc=lambda: mat("Street steel", "rusty_metal_sheet", 1.4, (0.13, 0.135, 0.14), (0.2, 0.6), metal=0.5, normal=0.6, coat=0.25, dirt=0.45, stain=0.4, stain_scale=1.6, low=0.3),
        drain=lambda: mat("Drain iron", "rusty_metal_04", 0.8, (0.03, 0.026, 0.023), (0.2, 0.6), metal=0.5, coat=0.4),
        paint=lambda: mat("Street paint", "own_street_paint", 1.0, None, (0.0, 1.0), normal=1.0, coat=0.4, dirt=0.45, wear=0.0, stain=0.35, stain_scale=1.4, low=0.3),
        cast=lambda: mat("Street cast", "own_street_cast", 1.0, None, (0.0, 0.9), metal=0.45, normal=1.0, coat=0.35, dirt=0.3, stain=0.3, stain_scale=1.2),
        sheet=lambda: mat("Street sheet", color=(0.9, 0.9, 0.9), rough=0.32, image=ART / "street_sheet.png", coat=0.3, dirt=0.25, stain=0.2),
        lit=lambda: mat("Street sheet lit", color=(1, 1, 1), rough=0.3, image=ART / "street_sheet.png", dirt=0, stain=0, emit=(1.7, "night")),
        leaf=lambda: mat("Street leaves", color=(0.8, 0.8, 0.8), rough=0.58, image=ART / "street_leaves.png", cutout=True, coat=0.0, dirt=0.0, stain=0.35, stain_scale=0.7),
        glass=lambda: glass("Street glass", (0.95, 0.96, 0.95), dirt=0.2, rain=True),
        lantern=lambda: glass("Lantern glass", (0.97, 0.96, 0.92), dirt=0.05, rain=True),
        mantle=lambda: glow("Lantern mantle", kelvin(2350), 90, "night"),
        sodium=lambda: glow("Street sodium", (1.0, 0.50, 0.17), 15, "night"),
        cold=lambda: glow("Street cold tube", (0.72, 0.90, 1.0), 16, "night"),
        amber=lambda: glow("Street amber", (1.0, 0.36, 0.04), 9, "night"),
        wood=lambda: mat("Street timber", "weathered_planks", 1.6, (0.085, 0.060, 0.042), (0.25, 0.8), normal=1.0, coat=0.3, dirt=0.5, wear=0.3, stain=0.45, stain_scale=1.3, grain=True, turn=1),
        stone=lambda: mat("Street concrete", "concrete_wall_007", 1.8, (0.12, 0.115, 0.105), (0.25, 0.85), normal=1.3, coat=0.2, dirt=0.55, wear=0.25, stain=0.5, stain_scale=0.9, low=0.4),
        cloth=lambda: mat("Street sheeting", "own_street_tarp", 1.5, (0.050, 0.075, 0.072), (0.05, 0.6), normal=1.2, coat=0.45, dirt=0.4, stain=0.5, stain_scale=1.1),
        bronze=lambda: mat("Street bronze", "concrete_wall_007", 0.9, (0.050, 0.075, 0.060), (0.2, 0.6), metal=0.55, normal=0.7, coat=0.35, dirt=0.5, wear=0.6, stain=0.6, stain_scale=2.6),
        rubber=lambda: mat("Street rubber", None, 1.0, (0.012, 0.012, 0.013), 0.42, coat=0.2, dirt=0.3, stain=0.3),
        bark=lambda: mat("Street bark", "bark_platanus", 1.5, (0.075, 0.066, 0.052), (0.2, 0.85), normal=1.3, coat=0.25, dirt=0.4, stain=0.4, stain_scale=0.8),
        rough_bark=lambda: mat("Street bark dark", "bark_brown_02", 1.1, (0.040, 0.030, 0.022), (0.25, 0.9), normal=1.5, coat=0.2, dirt=0.4, stain=0.4, stain_scale=0.8),
        earth=lambda: mat("Street earth", "brown_mud_leaves_01", 1.6, (0.034, 0.025, 0.017), (0.15, 0.8), normal=1.4, coat=0.3, dirt=0.3, stain=0.4),
    )[name]()


def _tag(kind, cell):
    n = f"~{kind}:{cell}"
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    return m


def P(colour): return _tag("paint", colour)          # old street paint: PAINTS
def I(pattern): return _tag("cast", pattern)          # cast iron pattern: CASTS
def pic(x, y, z, w, h, name, face="-y", lit=False, **kw): return panel(x, y, z, w, h, _tag("lit" if lit else "sheet", name), face, **kw)


# ---------------------------------------------------------------- one mesh for each finished piece, used again and again
_book = {}


@contextmanager
def fine(metres):
    n0 = len(C.scene.collection.objects)
    yield
    for o in C.scene.collection.objects[n0:]:
        if "reach" not in o:
            o["reach"] = float(metres)


def _uv(co, no, tag, seed):
    """Lay a part on its square of an atlas, from the side each face looks at, streaks running down."""
    kind, cell = tag[1:].split(":")
    n, i, span = (4, PAINTS.index(cell), 1.28) if kind == "paint" else (4, CASTS.index(cell), 0.57)
    rows = 4 if kind == "paint" else 2
    rng = random.Random(seed)
    uv = np.zeros((len(co), 2), np.float32)
    ax = np.abs(no).argmax(1)
    for a, (u, v) in {0: (1, 2), 1: (0, 2), 2: (0, 1)}.items():
        k = ax == a
        if not k.any():
            continue
        q = co[k][:, (u, v)]
        lo, hi = co[:, (u, v)].min(0), co[:, (u, v)].max(0)
        s = np.maximum((hi - lo) / span, 1e-4)
        f = np.full(2, min(1.0, float((0.92 / s).min())))
        room = 0.96 - np.minimum(s * f, 0.92) - 0.02
        off = np.array([0.02 + rng.random() * max(0, room[0]), 0.02 + rng.random() * max(0, room[1])])
        uv[k] = (q - lo) / span * f + off
    uv[:, 0] = (i % n + uv[:, 0]) / n
    uv[:, 1] = 1 - (i // n + 1 - uv[:, 1]) / rows
    return uv


def _cell(uv, tag):
    """0..1 across a panel becomes that picture's place in its sheet."""
    kind, cell = tag[1:].split(":")
    if kind in ("sheet", "lit"):
        a = SHEET[cell]
    elif kind == "leaf":
        i = CELLS.index(cell); e = 0.002; a = (i % 4 / 4 + e, 1 - (i // 4 + 1) / 4 + e, (i % 4 + 1) / 4 - e, 1 - (i // 4) / 4 - e)
    else:
        n, rows = 4, 4 if kind == "paint" else 2
        i = (PAINTS if kind == "paint" else CASTS).index(cell); a = (i % n / n, 1 - (i // n + 1) / rows, (i % n + 1) / n, 1 - (i // n) / rows)
    return np.array([a[0], a[1]]) + uv * np.array([a[2] - a[0], a[3] - a[1]])


def cast(key, build, name=None):
    """Run build() once; its parts become one mesh for each reach. After that the same meshes are placed again."""
    key = "Street " + str(key)
    kept = _book.get(key)
    if not kept or any(bpy.data.meshes.get(n) is None for n, _ in kept):
        kept = _book[key] = _join(key, build)
    out = []
    for n, reach in kept:
        o = put(bpy.data.meshes[n], name or key)
        o["own"] = True
        if reach:
            o["reach"] = reach
        out.append(o)
    return out


def _join(key, build):
    n0 = len(C.scene.collection.objects)
    build()
    new = list(C.scene.collection.objects[n0:])
    C.view_layer.update()
    deps = C.evaluated_depsgraph_get()
    piles = {}
    for num, o in enumerate(new):
        if o.type not in ("MESH", "CURVE"):
            continue
        d = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
        tags = [m.name if m else "" for m in d.materials]
        if not o.get("own") and any(not t.startswith("~") for t in tags):
            K._tile(o, d)
        w = np.array(o.matrix_world, np.float32)
        nv, nl, np_ = len(d.vertices), len(d.loops), len(d.polygons)
        co = np.empty(nv * 3, np.float32); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
        lv = np.empty(nl, np.int32); d.loops.foreach_get("vertex_index", lv)
        tot = np.empty(np_, np.int32); d.polygons.foreach_get("loop_total", tot)
        mi = np.empty(np_, np.int32); d.polygons.foreach_get("material_index", mi)
        it = np.linalg.inv(w[:3, :3])
        ln = np.empty(nl * 3, np.float32); d.corner_normals.foreach_get("vector", ln); ln = ln.reshape(-1, 3) @ it; ln /= np.maximum(np.linalg.norm(ln, axis=1, keepdims=True), 1e-9)
        pn = np.empty(np_ * 3, np.float32); d.polygons.foreach_get("normal", pn); pn = pn.reshape(-1, 3) @ it
        lay = d.uv_layers.get("Tile")
        uv = np.zeros(nl * 2, np.float32)
        if lay:
            lay.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2).copy()
        face = np.repeat(np.arange(np_), tot)
        for s, t in enumerate(tags):
            if not t.startswith("~"):
                continue
            k = mi[face] == s
            if not k.any():
                continue
            uv[k] = _cell(uv[k], t) if o.get("own") else _uv(co[lv[k]], pn[face[k]], t, key + str(num))
        real = [t[1:].split(":")[0] if t.startswith("~") else t for t in tags]
        q = piles.setdefault(float(o.get("reach", 0)), dict(co=[], lv=[], tot=[], mi=[], ln=[], uv=[], mats=[], base=0))
        slot = []
        for t, r in zip(tags, real):
            m = M(r) if t.startswith("~") else bpy.data.materials[t]
            if m.name not in q["mats"]:
                q["mats"].append(m.name)
            slot.append(q["mats"].index(m.name))
        q["co"].append(co); q["lv"].append(lv + q["base"]); q["tot"].append(tot); q["mi"].append(np.array(slot, np.int32)[mi]); q["ln"].append(ln); q["uv"].append(uv)
        q["base"] += nv
        bpy.data.meshes.remove(d)
    for o in new:
        if o.type in ("MESH", "CURVE"):
            data = o.data
            bpy.data.objects.remove(o)
            if data.users == 0:
                (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.curves).remove(data)
    out = []
    for reach, q in sorted(piles.items()):
        d = bpy.data.meshes.new(f"{key} {int(reach)}")
        co, lv, tot = np.concatenate(q["co"]), np.concatenate(q["lv"]), np.concatenate(q["tot"])
        d.vertices.add(len(co)); d.vertices.foreach_set("co", co.ravel())
        d.loops.add(len(lv)); d.loops.foreach_set("vertex_index", lv)
        d.polygons.add(len(tot)); d.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(tot)[:-1]]).astype(np.int32))
        for m in q["mats"]:
            d.materials.append(bpy.data.materials[m])
        d.polygons.foreach_set("material_index", np.concatenate(q["mi"]).astype(np.int32))
        d.uv_layers.new(name="Tile").data.foreach_set("uv", np.concatenate(q["uv"]).astype(np.float32).ravel())
        d.update(calc_edges=True)
        d.polygons.foreach_set("use_smooth", np.ones(len(tot), bool))
        d.normals_split_custom_set(np.concatenate(q["ln"]).tolist())
        d.update()
        out.append((d.name, reach))
    return out


def triangles(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == "MESH")


# ---------------------------------------------------------------- cheap shapes
def bx(x, y, z, w, d, h, m, bevel=0.006, **kw):
    return box(x, y, z, w, d, h, m, bevel, segments=1, **kw)


def rod(points, r, m, sides=6, r1=None, caps=True, name="Rod", smooth=60):
    """A round bar through points; r may be one radius, or one for each point."""
    pts = [Vector(p) for p in points]
    rs = list(r) if isinstance(r, (list, tuple, np.ndarray)) else [r + ((r1 if r1 is not None else r) - r) * i / max(1, len(pts) - 1) for i in range(len(pts))]
    v, f = _limb(pts, rs, sides, caps)
    return mesh(v, f, m, name, smooth=smooth)


def _limb(pts, rs, sides, caps=True):
    v, f = [], []
    t = (pts[1] - pts[0]).normalized()
    side = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))).normalized()
    for i, p in enumerate(pts):
        a = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        a = a.normalized() if a.length > 1e-9 else t
        side = (side - a * side.dot(a)).normalized(); up = a.cross(side)
        c = 1.0
        if 0 < i < len(pts) - 1:                               # keep its width round corners
            c = 1 / max(0.5, (pts[i + 1] - p).normalized().dot(a))
        for k in range(sides):
            b = 2 * math.pi * k / sides + math.pi / sides
            v.append(p + side * (math.cos(b) * rs[i] * c) + up * (math.sin(b) * rs[i] * c))
    for i in range(len(pts) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            f.append((a, b, b + sides, a + sides))
    if caps:
        f.append(tuple(range(sides))[::-1]); f.append(tuple((len(pts) - 1) * sides + k for k in range(sides)))
    return v, f


def turned(profile, m, sides=16, flutes=0, deep=0.12, between=None, loc=(0, 0, 0), name="Turned", smooth=45, cap=True):
    """Turned iron. flutes: grooves cut between two heights (sides should be twice the flutes)."""
    v, n = [], sides
    for r, z in profile:
        cut = flutes and (between is None or between[0] <= z <= between[1])
        for k in range(n):
            a = 2 * math.pi * k / n
            q = r * (1 - deep * (k % 2)) if cut else r
            v.append((q * math.cos(a) + loc[0], q * math.sin(a) + loc[1], z + loc[2]))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]
    if cap:
        f.append(tuple((len(profile) - 1) * n + i for i in range(n)))
    return mesh(v, f, m, name, smooth=smooth)


def prism(poly, z0, z1, m, name="Prism", smooth=30, top=1.0):
    """An upright solid with any outline. top scales the upper outline."""
    n = len(poly)
    v = [(x, y, z0) for x, y in poly] + [(x * top, y * top, z1) for x, y in poly]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    return mesh(v, f, m, name, smooth=smooth)


def bolt(x, y, z, r, m, axis="z", h=0.008):
    e = {"z": (0, 0, h), "-y": (0, -h, 0), "x": (h, 0, 0), "-x": (-h, 0, 0), "+y": (0, h, 0)}[axis]
    return rod([(x, y, z), (x + e[0], y + e[1], z + e[2])], r, m, 6, smooth=20)


# ---------------------------------------------------------------- lamps
def lamp(kind="old", pick=None):
    """old: a cast-iron lantern, light at 0, 0, 3.45. tall: a steel road light with a curved arm toward -Y, light at 0, -1.7, 7.35. The lights themselves are city.lamp_light's."""
    n = 3 if kind == "old" else 2
    pick = random.randrange(n) if pick is None else pick % n
    return cast(f"lamp {kind} {pick}", lambda: (_old if kind == "old" else _tall)(pick), "Lamp")


def _old(pick):
    iron = M("iron")
    oct_ = [(0.19 * math.cos(math.radians(22.5 + 45 * k)), 0.19 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    prism(oct_, -0.03, 0.07, iron, top=0.985); prism([(x * 0.86, y * 0.86) for x, y in oct_], 0.07, 0.13, iron, top=0.93)
    # pedestal, waisted bell, rings, tapering fluted shaft
    turned([(0.150, 0.13), (0.158, 0.15), (0.158, 0.175), (0.118, 0.20), (0.104, 0.24), (0.106, 0.42), (0.116, 0.58), (0.112, 0.66), (0.082, 0.735), (0.070, 0.76), (0.088, 0.775), (0.092, 0.80), (0.088, 0.825), (0.062, 0.845)], iron, 16, 8, 0.10, (0.23, 0.67))
    turned([(0.058, 0.845), (0.056, 0.90), (0.051, 1.6), (0.045, 2.3), (0.041, 2.70)], iron, 16, 8, 0.13)
    turned([(0.041, 2.70), (0.062, 2.715), (0.066, 2.735), (0.062, 2.755), (0.040, 2.775), (0.036, 2.83), (0.040, 2.90), (0.054, 2.925), (0.057, 2.945), (0.050, 2.965), (0.030, 2.985), (0.028, 3.06), (0.046, 3.085), (0.052, 3.105), (0.05, 3.118)], iron, 10)
    turned([(0.056, 1.00), (0.068, 1.025), (0.068, 1.045), (0.054, 1.065)], iron, 10)
    if pick != 1:                                              # ladder bar
        rod([(-0.30, 0, 2.80), (0.30, 0, 2.80)], 0.013, iron, 6)
        for s in (-1, 1):
            v, f = lib.ball((s * 0.31, 0, 2.80), 0.026, 4, 6); mesh(v, f, iron, "Ball", smooth=60)
    # frog: four curved arms carrying the lantern
    for k in range(4):
        a = math.radians(45 + 90 * k); c, s = math.cos(a), math.sin(a)
        rod([(c * r, s * r, z) for r, z in ((0.03, 2.99), (0.085, 3.02), (0.125, 3.075), (0.150, 3.15))], 0.0115, iron, 4)
    lo, hi, z0, z1 = 0.118, 0.205, 3.15, 3.70                  # half widths of the glass, below and above
    sq = lambda w: [(-w, -w), (w, -w), (w, w), (-w, w)]
    prism(sq(lo + 0.016), z0 - 0.014, z0 + 0.016, iron, smooth=None)
    for x, y in sq(1):                                         # corner bars, one bar up the middle of nothing: these had single panes
        rod([(x * lo, y * lo, z0), (x * hi, y * hi, z1)], 0.0105, iron, 4)
    w = hi + 0.018
    for a, b in zip(sq(1), sq(1)[1:] + sq(1)[:1]):
        rod([(a[0] * w, a[1] * w, z1 + 0.004), (b[0] * w, b[1] * w, z1 + 0.004)], 0.016, iron, 4, caps=False)
        g = 0.004
        mesh([(a[0] * (lo - g), a[1] * (lo - g), z0 + 0.016), (b[0] * (lo - g), b[1] * (lo - g), z0 + 0.016), (b[0] * (hi - g), b[1] * (hi - g), z1), (a[0] * (hi - g), a[1] * (hi - g), z1)], [(0, 1, 2, 3)], M("lantern"), "Pane")
    # roof: a low copper-iron hip, a vented neck, a cap and a finial
    v = [(x * (w + 0.022), y * (w + 0.022), z1 + 0.012) for x, y in sq(1)] + [(x * 0.135, y * 0.135, z1 + 0.115) for x, y in sq(1)] + [(x * 0.072, y * 0.072, z1 + 0.165) for x, y in sq(1)]
    mesh(v, [(i + 4 * j, (i + 1) % 4 + 4 * j, (i + 1) % 4 + 4 + 4 * j, i + 4 + 4 * j) for j in range(2) for i in range(4)] + [(3, 2, 1, 0)], iron, "Hood", smooth=20)
    turned([(0.066, 3.865), (0.066, 3.925), (0.098, 3.932), (0.096, 3.945), (0.060, 3.985), (0.024, 4.005), (0.016, 4.03), (0.030, 4.05), (0.032, 4.065), (0.018, 4.09), (0.004, 4.135)] if pick != 2 else [(0.066, 3.865), (0.066, 3.925), (0.098, 3.932), (0.096, 3.945), (0.060, 3.985), (0.024, 4.005), (0.012, 4.02)], iron, 8)
    # burner and mantles, all below the light
    rod([(0, 0, 3.12), (0, 0, 3.235)], 0.014, M("zinc"), 6); turned([(0.012, 3.225), (0.040, 3.235), (0.044, 3.25), (0.012, 3.262)], M("zinc"), 8)
    turned([(0.010, 3.262), (0.020, 3.275), (0.024, 3.30), (0.022, 3.335), (0.014, 3.362), (0.004, 3.374)], M("mantle"), 8, name="Mantle")
    with fine(40):
        for x, y in sq(1):                                     # small balls on the corners, thumbscrews, a maker's band
            v, f = lib.ball((x * (w + 0.008), y * (w + 0.008), z1 + 0.032), 0.013, 4, 6); mesh(v, f, iron, "Ball", smooth=60)
        for k in range(8):
            a = math.radians(45 * k); bolt(0.166 * math.cos(a), 0.166 * math.sin(a), 0.066, 0.010, iron)
        for k in range(8):                                     # vents round the neck
            a = math.radians(45 * k + 22); rod([(0.068 * math.cos(a), 0.068 * math.sin(a), 3.878), (0.068 * math.cos(a), 0.068 * math.sin(a), 3.915)], 0.006, M("rubber"), 4)
        bx(0, -0.105, 0.34, 0.10, 0.02, 0.20, iron, 0.006); bolt(0.03, -0.116, 0.44, 0.008, M("zinc"), "-y")   # service door
        if pick == 2:
            pic(0, -0.062, 1.45, 0.11, 0.155, "bill"); rod([(-0.06, 0.0, 1.62), (0.0, -0.058, 1.612), (0.06, 0.0, 1.62)], 0.004, M("zinc"), 4)
        if pick == 1:
            rod([(0.052 * math.cos(a), 0.052 * math.sin(a), 1.9) for a in np.linspace(0, 6.283, 9)], 0.004, M("zinc"), 4, caps=False); rod([(0.052 * math.cos(a), 0.052 * math.sin(a), 1.95) for a in np.linspace(0, 6.283, 9)], 0.004, M("zinc"), 4, caps=False)


def _tall(pick):
    zinc = M("zinc") if pick == 0 else P("grey")
    r8 = lambda r: [(r * math.cos(math.radians(22.5 + 45 * k)), r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    prism(r8(0.135), -0.03, 0.02, zinc)                        # base plate, wide base with its door, then the tapering shaft
    turned([(0.112, 0.02), (0.108, 1.22), (0.080, 1.34), (0.076, 1.40), (0.052, 6.05)], zinc, 10, smooth=30)
    turned([(0.058, 6.02), (0.062, 6.04), (0.062, 6.12), (0.050, 6.14)], zinc, 10)
    # the arm: straight on up, then over in one long bend
    arc = [(0, 0, 6.05), (0, -0.01, 6.45), (0, -0.07, 6.78), (0, -0.20, 7.06), (0, -0.40, 7.26), (0, -0.66, 7.385), (0, -0.95, 7.445), (0, -1.28, 7.47)]
    rod(arc, [0.045, 0.043, 0.041, 0.039, 0.037, 0.035, 0.033, 0.031], zinc, 8)
    # the lamp head: an aluminium canopy like an upturned boat, a shallow bowl under it
    n, rows = 12, []
    for t, w, h in ((0.0, 0.055, 0.040), (0.10, 0.085, 0.062), (0.30, 0.135, 0.088), (0.55, 0.158, 0.098), (0.80, 0.145, 0.085), (0.94, 0.100, 0.056), (1.0, 0.045, 0.022)):
        y = -1.24 - 0.84 * t
        rows.append([(w * math.cos(a), y, 7.425 + h * math.sin(a)) for a in np.linspace(0, math.pi, n // 2 + 1)])
    k = len(rows[0])
    v = [p for r in rows for p in r]
    f = [(j * k + i, (j + 1) * k + i, (j + 1) * k + i + 1, j * k + i + 1) for j in range(len(rows) - 1) for i in range(k - 1)] + [tuple(range(k)), tuple((len(rows) - 1) * k + i for i in range(k))[::-1]]
    mesh(v, f, P("grey"), "Canopy", smooth=50)
    rim = [(w * s, -1.24 - 0.84 * t) for s, seq in ((1, 1), (-1, -1)) for t, w in [(0.0, 0.055), (0.10, 0.085), (0.30, 0.135), (0.55, 0.158), (0.80, 0.145), (0.94, 0.100), (1.0, 0.045)][::seq]]
    prism(rim, 7.408, 7.428, P("grey"), "Rim", smooth=None)
    bowl = [(x * 0.80, (y + 1.72) * 0.74 - 1.72) for x, y in rim]
    prism([(x, y + 1.72) for x, y in bowl][::-1], 0, 0.028, M("sodium"), "Bowl", smooth=40, top=1.0).location = (0, -1.72, 7.384)
    with fine(40):
        bx(0, -0.112, 0.42, 0.12, 0.014, 0.52, zinc, 0.004); bolt(0, -0.119, 0.50, 0.010, M("rubber"), "-y"); bolt(0, -0.119, 0.86, 0.010, M("rubber"), "-y")
        for x, y in ((-0.095, -0.095), (0.095, -0.095), (0.095, 0.095), (-0.095, 0.095)):
            bolt(x, y, 0.018, 0.013, zinc, h=0.024)
        rod([(0, -1.20, 7.47), (0, -1.34, 7.47)], 0.040, zinc, 8)
        turned([(0.020, 7.515), (0.022, 7.545), (0.018, 7.56)], M("rubber"), 8, loc=(0, -1.50, 0))      # daylight switch
        if pick == 1:
            pic(0, -0.083, 1.60, 0.12, 0.168, "bill")
            for z in (4.2, 4.26):
                rod([(0.064 * math.cos(a), 0.064 * math.sin(a), z) for a in np.linspace(0, 6.283, 9)], 0.004, M("zinc"), 4, caps=False)


# ---------------------------------------------------------------- what the plan puts here: drains, covers, names, signals
def _in(p, poly):
    r = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            r = not r
    return r


def _on(p, shapes):
    return any(_in(p, q["poly"]) and not any(_in(p, h) for h in q["holes"]) for q in shapes)


def _runs(block, PLAN):
    """The block's kerbs: lists of (x, y, out x, out y, distance along), a point every half metre or so, the road on the out side."""
    out = []
    for ring in [block["poly"]] + block["holes"]:
        p = np.array(ring + ring[:1], float)
        seg = np.linalg.norm(np.diff(p, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
        run, area = [], 0.5 * np.sum(p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1])
        sign = 1 if area > 0 else -1
        for t in np.arange(0.25, s[-1], 0.5):
            i = min(np.searchsorted(s, t, "right") - 1, len(seg) - 1)
            d = (p[i + 1] - p[i]) / max(seg[i], 1e-9); q = p[i] + d * (t - s[i]); n = np.array([d[1], -d[0]]) * sign
            if _on(tuple(q + n * 0.6), PLAN["road"]):
                run.append((q[0], q[1], n[0], n[1], t))
            elif run:
                out.append(run); run = []
        if run:
            out.append(run)
    return [r for r in out if len(r) > 6]


def _nearest(line, x, y):
    """Distance to a road's line, how far along it that is, and its direction there."""
    p = np.array(line, float); a, d = p[:-1], np.diff(p, axis=0); L = np.linalg.norm(d, axis=1); u = d / np.maximum(L, 1e-9)[:, None]
    t = np.clip(((np.array([x, y]) - a) * u).sum(1), 0, L); q = a + u * t[:, None]
    k = np.linalg.norm(q - [x, y], axis=1); i = int(k.argmin())
    return float(k[i]), float(np.concatenate([[0], np.cumsum(L)])[i] + t[i]), u[i]


def _along(line, s):
    p = np.array(line, float); L = np.linalg.norm(np.diff(p, axis=0), axis=1); c = np.concatenate([[0], np.cumsum(L)])
    if s < -1e-6 or s > c[-1] + 1e-6:
        return None
    i = min(max(np.searchsorted(c, s, "right") - 1, 0), len(L) - 1)
    return p[i] + (p[i + 1] - p[i]) * (s - c[i]) / max(L[i], 1e-9)


def _arms(node, PLAN):
    """Roads leaving a crossing: (road, unit vector away from it), anticlockwise."""
    n, out = np.array(node["at"], float), []
    for r in node["roads"]:
        line = PLAN["roads"][r]["line"]; _, s, _ = _nearest(line, *n)
        for way in (1, -1):
            q = _along(line, s + way * 16)
            if q is not None:
                a = q - n; out.append((r, a / np.linalg.norm(a)))
    return sorted(out, key=lambda a: math.atan2(a[1][1], a[1][0]))


def _corners(PLAN):
    """For every crossing, where posts go: (node index, x, y, inward x, inward y, sector, arm index it is beside or None, owner block name)."""
    if "corners" in _plan:
        return _plan["corners"]
    kerbs = [(b["name"], r) for b in PLAN["blocks"] for r in _runs(b, PLAN)]
    every = np.array([(q[0], q[1], q[2], q[3], i) for i, (_, r) in enumerate(kerbs) for q in r])
    out = []
    for i, node in enumerate(PLAN["nodes"]):
        n, arms = np.array(node["at"]), _arms(node, PLAN)
        if len(arms) < 3:
            continue
        d = every[:, :2] - n; far = np.linalg.norm(d, axis=1); ang = np.arctan2(d[:, 1], d[:, 0])
        for k, (road, u) in enumerate(arms):
            a0 = math.atan2(u[1], u[0]); v = arms[(k + 1) % len(arms)][1]; wide = (math.atan2(v[1], v[0]) - a0) % (2 * math.pi)
            rel = (ang - a0) % (2 * math.pi)
            ok = (far < 40) & (rel > 0.02) & (rel < wide - 0.02)
            if not ok.any():
                continue
            if wide < math.radians(155):                       # a real corner: one post at its nose
                j = np.flatnonzero(ok)[far[ok].argmin()]
                near = np.flatnonzero(ok & (np.linalg.norm(every[:, :2] - every[j, :2], axis=1) < 1.6))
                j = near[len(near) // 2] if len(near) else j
                out.append((i, *every[j, :4], k, None, kerbs[int(every[j, 4])][0]))
            else:                                              # the straight side of a T: a post beside each crossing
                cross = [r for r, w in arms if abs(w @ u) < 0.95]
                gap = max([PLAN["roads"][r]["width"] for r in cross] or [8]) / 2 + 2.0
                for b, w in ((k, u), ((k + 1) % len(arms), v)):
                    side = np.array([-w[1], w[0]]) * (1 if b == k else -1)
                    want = n + w * gap + side * PLAN["roads"][arms[b][0]]["width"] / 2
                    q = np.linalg.norm(every[:, :2] - want, axis=1); q[~ok] = 1e9; j = int(q.argmin())
                    if q[j] < 5:
                        out.append((i, *every[j, :4], k, b, kerbs[int(every[j, 4])][0]))
    _plan["corners"] = out
    return out


_plan = {}


def _ground(x, y):
    import city
    return city.height(x, y)


def _at(x, y, z, yaw):
    import city
    return city.at(x, y, z, yaw)


def _yaw(dx, dy):
    """Degrees that turn -Y to look along dx, dy."""
    return math.degrees(math.atan2(dx, -dy))


def ironwork(BLOCK, PLAN):
    """Drains, covers, street names and signals for the block just opened. Nothing of it stands on a zebra or in a doorway."""
    G, rng = PLAN["kerb"], random.Random("iron " + BLOCK["name"])
    roads, me = PLAN["roads"], BLOCK["name"]
    crossings = []                                             # (road, distance along it, half the crossing)
    for node in PLAN["nodes"]:
        for r in node["roads"]:
            others = [o for o in node["roads"] if o != r]
            if others:
                crossings.append((r, _nearest(roads[r]["line"], *node["at"])[1], max(roads[o]["width"] for o in others) / 2))

    def road_at(x, y):
        k = min(roads, key=lambda r: _nearest(roads[r]["line"], x, y)[0] / roads[r]["width"])
        return k, _nearest(roads[k]["line"], x, y)

    def busy(k, s, extra=7.2):
        return any(r == k and abs(s - c) < w + extra for r, c, w in crossings)
    lamps = [l["at"] for l in PLAN["lamps"]]
    clear = lambda x, y, d: all((l[0] - x) ** 2 + (l[1] - y) ** 2 > d * d for l in lamps)

    for run in _runs(BLOCK, PLAN):                             # drains at the kerb
        t = rng.uniform(5, 11)
        while t < run[-1][4] - run[0][4] - 1:
            x, y, nx, ny, _ = min(run, key=lambda q: abs(q[4] - run[0][4] - t))
            k, (_, s, u) = road_at(x + nx, y + ny)
            if busy(k, s) or abs(u[0] * nx + u[1] * ny) > 0.12:
                t += 1.5; continue
            px, py = x + nx * 0.235, y + ny * 0.235
            with _at(px, py, _ground(px, py), _yaw(nx, ny)):
                drain()
            t += rng.uniform(19, 25)
        t = rng.uniform(8, 20)                                 # small covers in the pavement
        while t < run[-1][4] - run[0][4] - 1:
            x, y, nx, ny, _ = min(run, key=lambda q: abs(q[4] - run[0][4] - t))
            d = rng.uniform(1.0, 1.5); px, py = x - nx * d, y - ny * d
            if _on((px, py), BLOCK["pavement"]) and _on((px - nx * 0.6, py - ny * 0.6), BLOCK["pavement"]) and clear(px, py, 1.0) and _ground(px, py) < 0.5:
                with _at(px, py, _ground(px, py) + G, _yaw(nx, ny)):
                    rng.choice([lambda: plate(0.62, 0.46), lambda: plate(0.62, 0.62, "tiles"), lambda: manhole("water", 0.13), lambda: plate(0.30, 0.30, "tiles"), lambda: manhole("rings", 0.16)])()
            t += rng.uniform(17, 34)
    for k, r in roads.items():                                 # manholes, off the wheel tracks
        s, end = rng.uniform(6, 16), sum(math.dist(a, b) for a, b in zip(r["line"], r["line"][1:]))
        while s < end:
            p = _along(r["line"], s); _, _, u = _nearest(r["line"], *p); w = r["width"]
            off = rng.choice([-1, 1]) * (rng.uniform(0.9, 1.3) if w < 9 else rng.uniform(0.17, 0.27) * w) * (0.2 if k == "passage" else 1)
            x, y = p[0] - u[1] * off, p[1] + u[0] * off
            if _on((x, y), BLOCK["road"]) and _on((x + 0.5, y), BLOCK["road"]) and _on((x - 0.5, y), BLOCK["road"]) and not busy(k, s, 6.6):
                a, b = _ground(x + 0.4, y) - _ground(x - 0.4, y), _ground(x, y + 0.4) - _ground(x, y - 0.4)
                with _at(x, y, _ground(x, y), rng.uniform(0, 360)):
                    os_ = manhole(rng.choice(["water", "telephone", "power", "sewer", "sewer"]), rng.choice([0.30, 0.32, 0.34]))
                if abs(a) + abs(b) > 0.004:                    # lie with the slope
                    q = Vector((-a / 0.8, -b / 0.8, 1)).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
                    for o in os_:
                        t = o.matrix_world.translation.copy(); o.matrix_world = Matrix.Translation(t) @ q @ Matrix.Translation(-t) @ o.matrix_world
            s += rng.uniform(24, 40)
    for i, x, y, nx, ny, k, beside, owner in _corners(PLAN):
        if owner != me:
            continue
        node = PLAN["nodes"][i]; arms = _arms(node, PLAN); n = np.array(node["at"])
        px, py = x - nx * 0.55, y - ny * 0.55
        z = _ground(px, py) + G
        named = beside is None and (px - n[0]) * (py - n[1]) > 0 or (beside is None and len(arms) == 3 and all((c[1] - n[0]) * (c[2] - n[1]) <= 0 for c in _corners(PLAN) if c[0] == i and c[6] is None))
        if node["signals"]:
            _corner_signals(BLOCK, PLAN, i, node, arms, k, beside, px, py, z)
            if named:
                nx2, ny2 = -ny, nx
                px, py = px - nx * 0.25 + nx2 * 1.1, py - ny * 0.25 + ny2 * 1.1
        if named:
            rs = list(dict.fromkeys(r for r, _ in arms))
            pairs = [(r, next(u for q, u in arms if q == r)) for r in (arms[k][0], arms[(k + 1) % len(arms)][0])]
            if pairs[0][0] == pairs[1][0]:
                pairs = [(r, next(u for q, u in arms if q == r)) for r in rs[:2]]
            with _at(px, py, _ground(px, py) + G, 0):
                names([(r, math.degrees(math.atan2(u[1], u[0]))) for r, u in pairs])


def _corner_signals(BLOCK, PLAN, i, node, arms, k, beside, px, py, z):
    """One post. It speaks to the traffic that has it on its right: the road beside it, and the road it stands beyond."""
    n, roads = np.array(node["at"]), PLAN["roads"]
    m = len(arms); ang = [math.atan2(a[1][1], a[1][0]) for a in arms]
    wide = (ang[(k + 1) % m] - ang[k]) % (2 * math.pi)
    heads, reach = [], []
    for j, (road, u) in enumerate(arms):
        near_right = j == k
        rel = (ang[j] + math.radians(135) - ang[k]) % (2 * math.pi)
        far_right = rel < wide
        if beside is not None:                                 # a T's straight side has two posts: share them out
            near_right = near_right and beside == k
            stem = abs(u @ arms[k][1]) < 0.9
            far_right = far_right and ((beside == k) if stem else (beside != k and j == k))
        if near_right or far_right:
            heads.append((road, u))
        if far_right and roads[road]["width"] >= 13:
            reach.append((road, u))
    zebras = []
    for a, sign in ((k, -1), ((k + 1) % m, 1)):
        if beside is None or beside == a:
            u = arms[a][1]; zebras.append(np.array([-u[1], u[0]]) * sign)
    seen, turnto = [], []
    for road, u in heads:
        if all(u @ q < 0.94 for _, q in seen):
            seen.append((road, u))
    mast = None
    if reach:
        road, u = reach[0]; right = np.array([-u[1], u[0]])
        d, _, _ = _nearest(roads[road]["line"], px, py)
        L = d - roads[road]["width"] / 4
        if L > 2.2 and _on((px - right[0] * min(L, 6.5), py - right[1] * min(L, 6.5)), PLAN["road"]):
            mast = (road, u, -right, min(L, 6.5))
    with _at(px, py, z, 0):
        signal_post([_yaw(*u) for _, u in seen], [_yaw(*q) for q in zebras], (_yaw(*mast[2]), _yaw(*mast[1]), mast[3]) if mast else None)
    lamps = [(road, u, *_head_at(_yaw(*u)), 3.10) for road, u in seen]
    if mast:
        road, u, d, L = mast
        lamps.append((road, u, d[0] * L + u[0] * 0.30, d[1] * L + u[1] * 0.30, 6.02))
    for road, u, x, y, h in lamps:
        meta["signals"].append({"at": [round(float(px + x), 3), round(float(py + y), 3), round(float(z + h), 3)], "face": [round(float(u[0]), 4), round(float(u[1]), 4)], "road": road, "node": i, "step": -0.33, "r": 0.10})


def _head_at(yaw):
    """Middle of the red lens of a head on a post, from the post's foot."""
    a = math.radians(yaw)
    return math.sin(a) * 0.335, -math.cos(a) * 0.335


def _turned(objs, yaw=0.0, loc=(0, 0, 0)):
    C.view_layer.update()
    w = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    for o in objs:
        o.matrix_world = w @ o.matrix_world
    return objs


def signal_post(faces, zebras=(), mast=None):
    """A post with signal heads looking along `faces` (degrees, -Y before turning), pedestrian heads along `zebras`, and maybe a mast: (yaw of the arm, yaw its head looks, length)."""
    out = cast("signal post tall" if mast else "signal post", lambda: _signal_post(bool(mast)))
    for y in faces:
        out += _turned(cast("signal head", _signal_head), y, (*_head_at(y), 3.10))
    for y in zebras:
        out += _turned(cast("signal walk", _signal_walk), y, (0, 0, 2.05))
    if zebras:
        out += _turned(cast("signal button", _signal_button), zebras[0], (0, 0, 1.05))
    if mast:
        yaw, look, L = mast
        q = round(L * 2) / 2
        a = cast(f"signal arm {q}", lambda: _signal_arm(q))
        for o in a:
            o.scale = (1, L / q, 1)
        out += _turned(a, yaw)
        r, s = math.radians(yaw), math.radians(look)
        out += _turned(cast("signal head hung", lambda: _signal_head(True)), look, (math.sin(r) * L + math.sin(s) * 0.30, -math.cos(r) * L - math.cos(s) * 0.30, 6.02))
    return out


def _signal_post(tall):
    zinc = M("zinc")
    if tall:
        turned([(0.17, -0.03), (0.17, 0.03), (0.115, 0.04), (0.110, 0.6), (0.085, 6.35), (0.088, 6.36), (0.05, 6.42)], zinc, 12, smooth=30)
        with fine(40):
            for a in range(4):
                b = math.radians(45 + 90 * a); bolt(0.142 * math.cos(b), 0.142 * math.sin(b), 0.03, 0.016, zinc, h=0.03)
            bx(0, 0.108, 0.35, 0.12, 0.02, 0.3, zinc)
    else:
        turned([(0.15, -0.03), (0.15, 0.02), (0.125, 0.06), (0.085, 0.24), (0.070, 0.30), (0.056, 0.32), (0.056, 3.36), (0.066, 3.37), (0.066, 3.40), (0.02, 3.43)], P("olive"), 12, smooth=35)
        with fine(40):
            for a in range(4):
                b = math.radians(45 + 90 * a); bolt(0.128 * math.cos(b), 0.128 * math.sin(b), 0.02, 0.013, zinc, h=0.02)


def _signal_head(hung=False):
    """Origin at the middle of the red lens, looking -Y."""
    c, w, d = P("olive" if hung else "yellow"), 0.285, 0.17
    for i in range(3):
        z = -0.33 * i
        bx(0, 0.02 + d / 2, z - 0.160, w, d, 0.320, c, 0.022)                                         # three cast boxes
        turned([(0.128, 0), (0.128, 0.018), (0.112, 0.026), (0.106, 0.004)], c, 16, name="Bezel", smooth=30).rotation_euler = (math.pi / 2, 0, 0)
        bpy.context.scene.collection.objects[-1].location = (0, 0.024, z)
        dome = lib.mesh([(0, -0.012, 0)] + [(0.104 * r * math.cos(a), -0.012 * (1 - r * r), 0.104 * r * math.sin(a)) for r in (0.6, 1.0) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)],
                        [(0, 1 + k, 1 + (k + 1) % 14) for k in range(14)] + [(1 + k, 15 + k, 15 + (k + 1) % 14, 1 + (k + 1) % 14) for k in range(14)], _tag("sheet", ("lens.red", "lens.amber", "lens.green")[i]), "Lens", smooth=180, loc=(0, 0.014, z))
        t = dome.data.uv_layers.new(name="Tile")
        for l in dome.data.loops:
            p = dome.data.vertices[l.vertex_index].co; t.data[l.index].uv = (0.5 + p.x / 0.22, 0.5 + p.z / 0.22)
        dome["own"] = True
        # hood: a tunnel, longer above than below
        n, v = 12, []
        for a in np.linspace(math.radians(-38), math.radians(218), n):
            out = 0.075 + 0.125 * (0.5 + 0.5 * math.sin(a)) ** 0.8
            v += [(0.122 * math.cos(a), 0.012, 0.122 * math.sin(a) + z), (0.122 * math.cos(a), -out, 0.122 * math.sin(a) * 0.97 + z - 0.006)]
        lib.mesh(v, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n - 1)], P("black"), "Hood", smooth=60)
    x, y, zt, zb = 0.235, 0.075, 0.245, -0.905                                                         # back plate with a dull white edge
    q = [(-x, zb), (x, zb), (x, zt), (-x, zt)]
    lib.mesh([(a, y, b) for a, b in q] + [(a, y + 0.004, b) for a, b in q], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], P("black"), "Back plate")
    for a, b, ww, hh in ((0, zt - 0.03, 2 * x, 0.03), (0, zb, 2 * x, 0.03), (-x + 0.015, zb, 0.03, zt - zb), (x - 0.015, zb, 0.03, zt - zb)):
        lib.mesh([(a - ww / 2, y - 0.0015, b), (a + ww / 2, y - 0.0015, b), (a + ww / 2, y - 0.0015, b + hh), (a - ww / 2, y - 0.0015, b + hh)], [(0, 1, 2, 3)], P("cream"), "Edge")
    if hung:
        rod([(0, 0.19, -0.33), (0, 0.30, -0.33)], 0.03, M("zinc"), 6)
    else:
        for z in (0.05, -0.71):
            rod([(0, 0.16, z), (0, 0.34, z)], 0.020, M("zinc"), 6)
    with fine(40):
        for i in range(3):
            for s in (-1, 1):
                bx(s * 0.148, 0.045, -0.33 * i - 0.03, 0.016, 0.03, 0.06, M("zinc"), 0.004)
        if not hung:
            for z in (0.05, -0.71):
                rod([(0.063 * math.cos(a), 0.335 + 0.063 * math.sin(a), z) for a in np.linspace(0, 6.283, 9)], 0.012, M("zinc"), 4, caps=False)


def _signal_walk():
    bx(0, -0.175, 0, 0.27, 0.15, 0.29, P("yellow"), 0.018)
    bx(0, -0.175, -0.30, 0.27, 0.15, 0.29, P("yellow"), 0.018)
    pic(0, -0.2525, 0.03, 0.215, 0.215, "stand"); pic(0, -0.2525, -0.27, 0.215, 0.215, "walk")
    for z in (0.262, -0.038):
        lib.mesh([(-0.125, -0.25, z), (0.125, -0.25, z), (0.125, -0.38, z - 0.012), (-0.125, -0.38, z - 0.012), (-0.125, -0.25, z - 0.20), (0.125, -0.25, z - 0.20)], [(0, 1, 2, 3), (0, 3, 4), (1, 5, 2)], P("black"), "Visor")
    rod([(0, -0.10, 0.0), (0, 0, 0.0)], 0.022, M("zinc"), 6)


def _signal_button():
    bx(0, -0.075, 0, 0.085, 0.05, 0.14, P("yellow"), 0.012); turned([(0.024, 0), (0.024, 0.012), (0.018, 0.018)], M("zinc"), 10, smooth=30).matrix_world = Matrix.Translation((0, -0.099, 0.05)) @ Matrix.Rotation(math.pi / 2, 4, "X")


def _signal_arm(L):
    """A mast arm toward -Y at 6.02, rising a little."""
    zinc = M("zinc")
    rod([(0, 0.0, 5.55), (0, -0.35, 5.66), (0, -L * 0.5, 5.70), (0, -L - 0.25, 5.69)], [0.062, 0.056, 0.046, 0.036], zinc, 8)
    rod([(0, 0.0, 6.30), (0, -L * 0.45, 5.735)], 0.011, zinc, 4)
    turned([(0.098, 5.47), (0.112, 5.48), (0.112, 5.63), (0.098, 5.64)], zinc, 12, smooth=30)
    with fine(40):
        rod([(0, -L, 5.55), (0, -L, 5.80)], 0.028, zinc, 6)
        for z in (5.5, 5.61):
            bolt(0.06, -0.098, z, 0.012, zinc, "-y", 0.02); bolt(-0.06, -0.098, z, 0.012, zinc, "-y", 0.02)


def names(roads):
    """Street names on a post. roads: [(road key, yaw)]: each plate stands out from the post along +X turned by yaw, and reads from both sides."""
    out = cast("name post", lambda: (turned([(0.055, -0.02), (0.055, 0.03), (0.034, 0.05), (0.030, 2.62), (0.036, 2.63), (0.036, 2.66), (0.012, 2.70)], P("black"), 10, smooth=35)))
    for i, (r, yaw) in enumerate(roads[:2]):
        out += _turned(cast("name " + r, lambda: _name(r)), yaw, (0, 0, 2.40 - 0.235 * i))
    return out


def _name(r):
    w, h, x = 0.94, 0.20, 0.52
    bx(x, 0, 0, w, 0.010, h, P("black"), 0.003)
    pic(x, -0.0065, 0.004, w - 0.008, h - 0.008, "road." + r); pic(x, 0.0065, 0.004, w - 0.008, h - 0.008, "road." + r, "+y")
    turned([(0.040, 0.0), (0.042, 0.004), (0.042, h - 0.004), (0.040, h)], P("black"), 10, smooth=35)


def drain():
    """A road drain: origin at its middle on the road, the kerb behind it at y 0.235."""
    def build():
        iron, w, d = M("drain"), 0.62, 0.43
        lib.mesh([(-w / 2, -d / 2, 0.003), (w / 2, -d / 2, 0.003), (w / 2, d / 2, 0.003), (-w / 2, d / 2, 0.003)], [(0, 1, 2, 3)], M("rubber"), "Hole")
        for a, b, c, e in ((0, -d / 2, w + 0.05, 0.05), (0, d / 2, w + 0.05, 0.05), (-w / 2, 0, 0.05, d), (w / 2, 0, 0.05, d)):
            bx(a, b, -0.02, c, e, 0.032, iron, 0.005)
        for k in range(9):
            x = -w / 2 + 0.064 + k * (w - 0.128) / 8
            bx(x, 0, 0.001, 0.028, d - 0.05, 0.010, iron, 0.004)
        bx(0, 0, 0.001, w - 0.05, 0.026, 0.0095, iron, 0.003)
        with fine(30):
            leaves_on(0.02, -0.04, 0.0125, 0.42, "fallen", 1)
    return cast("drain", build)


def manhole(pattern="sewer", r=0.32):
    def build():
        iron, n = M("drain"), 28
        ring = lambda q, z: [(q * math.cos(a), q * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        v = ring(r + 0.055, -0.004) + ring(r + 0.050, 0.007) + ring(r + 0.012, 0.009) + ring(r + 0.008, 0.002)
        lib.mesh(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)], iron, "Frame", smooth=50)
        d = lib.mesh([(0, 0, 0.0085)] + ring(r, 0.0065) + ring(r + 0.006, 0.0015), [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)], I(pattern), "Cover", smooth=50)
        t = d.data.uv_layers.new(name="Tile")
        for l in d.data.loops:
            p = d.data.vertices[l.vertex_index].co; t.data[l.index].uv = (0.5 + p.x / r / 2 * 0.985, 0.5 + p.y / r / 2 * 0.985)
        d["own"] = True
    return cast(f"cover {pattern} {r}", build)


def plate(w=0.62, d=0.46, pattern="tread"):
    """A small oblong cover for a pavement, or w 1.8, d 1.2 for a trench plate."""
    def build():
        fr = M("drain"); z = 0.004
        for a, b, c, e in ((0, -d / 2 - 0.012, w + 0.05, 0.024), (0, d / 2 + 0.012, w + 0.05, 0.024), (-w / 2 - 0.012, 0, 0.024, d), (w / 2 + 0.012, 0, 0.024, d)):
            bx(a, b, -0.01, c, e, 0.0145, fr, 0.003)
        nx, ny = max(1, round(w / 0.57)), max(1, round(d / 0.57))
        for i in range(nx):
            for j in range(ny):
                q = panel(-w / 2 + (i + 0.5) * w / nx, -d / 2 + (j + 0.5) * d / ny, z, w / nx, d / ny, I(pattern), "up")
                for l in q.data.uv_layers["Tile"].data:
                    l.uv = (l.uv[0] * min(1, w / nx / 0.57), l.uv[1] * min(1, d / ny / 0.57))
        with fine(30):
            for s in (-1, 1):
                bx(s * (w / 2 - 0.05), 0, 0.003, 0.02, 0.05, 0.0025, M("rubber"), 0)
    return cast(f"plate {w} {d} {pattern}", build)


def leaves_on(x=0, y=0, z=0.004, size=0.5, cell="fallen", seed=0):
    """Wet leaves lying flat."""
    q = panel(x, y, z, size, size, _tag("leaf", cell), "up", yaw=random.Random(seed).uniform(0, 6.28))
    return q


# ---------------------------------------------------------------- more shapes
def strap(pts, w, t, m, x=0.0, name="Strap", smooth=40):
    """A flat bar bent in the y, z plane: pts are (y, z), w wide across x, t thick."""
    p = [Vector(q) for q in pts]; v = []
    for i, q in enumerate(p):
        a = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); n = Vector((-a.y, a.x)) * t / 2
        for s, e in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            r = q + n * e; v.append((x + s * w / 2, r.x, r.y))
    f = [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for i in range(len(p) - 1) for k in range(4)] + [(3, 2, 1, 0), tuple(4 * (len(p) - 1) + k for k in range(4))]
    return mesh(v, f, m, name, smooth=smooth)


def grid(fn, nu, nv, m, name="Cloth", smooth=70):
    """A sheet: fn(u, v) gives x, y, z for u, v in 0..1."""
    v = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    return mesh(v, f, m, name, smooth=smooth)


def hoop(r, z, t, m, sides=4, n=16, loc=(0, 0)):
    return rod([(loc[0] + r * math.cos(a), loc[1] + r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, n + 1)], t, m, sides, caps=False)


def lie(o, axis="-y", loc=(0, 0, 0)):
    """Turn something made about z so its top looks along -y, +x, -x or +y."""
    r = {"-y": Matrix.Rotation(math.pi / 2, 4, "X"), "+y": Matrix.Rotation(-math.pi / 2, 4, "X"), "+x": Matrix.Rotation(math.pi / 2, 4, "Y"), "-x": Matrix.Rotation(-math.pi / 2, 4, "Y")}[axis]
    o.matrix_world = Matrix.Translation(loc) @ r @ o.matrix_world
    return o


def quad(p, m, uv=((0, 0), (1, 0), (1, 1), (0, 1)), name="Card"):
    o = lib.mesh(p, [(0, 1, 2, 3)], m, name)
    t = o.data.uv_layers.new(name="Tile")
    for i, q in enumerate(uv):
        t.data[i].uv = q
    o["own"] = True
    return o


def cards(quads, cell, name="Leaves"):
    """Many cutout cards in one go. quads: 4 points each, foot of the picture first."""
    v = [p for q in quads for p in q]
    o = lib.mesh(v, [tuple(range(4 * i, 4 * i + 4)) for i in range(len(quads))], _tag("leaf", cell), name)
    t = o.data.uv_layers.new(name="Tile")
    t.data.foreach_set("uv", np.tile(np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32), len(quads)))
    o["own"] = True
    return o


# ---------------------------------------------------------------- small street furniture
def hydrant(colour="red"):
    def build():
        c, cap = P(colour), P("cream" if colour == "red" else "steel")
        turned([(0.165, -0.02), (0.165, 0.022), (0.161, 0.030), (0.114, 0.034), (0.109, 0.044), (0.106, 0.062), (0.101, 0.085), (0.098, 0.10)], c, 28, smooth=35)
        turned([(0.098, 0.10), (0.0955, 0.20), (0.095, 0.30), (0.096, 0.43)], c, 28, smooth=35)
        turned([(0.096, 0.43), (0.104, 0.442), (0.138, 0.447), (0.142, 0.451), (0.142, 0.472), (0.139, 0.476)], c, 28, smooth=35, cap=False)       # two flanges, a dark line of gasket between
        turned([(0.134, 0.474), (0.134, 0.482)], M("rubber"), 28, cap=False)
        turned([(0.139, 0.480), (0.142, 0.484), (0.142, 0.500), (0.138, 0.505), (0.120, 0.508), (0.117, 0.520), (0.116, 0.54), (0.114, 0.565), (0.107, 0.600), (0.095, 0.632), (0.078, 0.660), (0.056, 0.682), (0.038, 0.692), (0.036, 0.713), (0.032, 0.717)], c, 28, smooth=38)
        for k in range(6):                                     # ribs over the bonnet
            a = math.radians(60 * k + 7); rod([(r * math.cos(a), r * math.sin(a), z) for r, z in ((0.1155, 0.532), (0.112, 0.578), (0.094, 0.636), (0.064, 0.679), (0.040, 0.694))], (0.0055, 0.0065, 0.0065, 0.006, 0.005), c, 4)
        turned([(0.025, 0.712), (0.022, 0.750), (0.017, 0.757)], c, 5, smooth=20)
        for r0, z1, ax, zc, n in ((0.072, 0.0, "-y", 0.345, 24), (0.048, -0.012, "+x", 0.375, 20), (0.048, -0.012, "-x", 0.375, 20)):
            k = r0 / 0.072
            lie(turned([(r0 * 1.16, 0.07 + z1 * 0.5), (r0 * 1.03, 0.092 + z1), (r0 * 0.95, 0.125 + z1), (r0 * 1.10, 0.130 + z1), (r0 * 1.12, 0.134 + z1), (r0 * 1.12, 0.146 + z1)], c, n, smooth=40), ax, (0, 0, zc))
            lie(turned([(r0 * 1.02, 0.146 + z1), (r0 * 1.05, 0.149 + z1), (r0 * 1.05, 0.172 + z1), (r0 * 0.98, 0.180 + z1), (r0 * 0.80, 0.187 + z1), (r0 * 0.40, 0.191 + z1), (r0 * 0.37, 0.194 + z1)], cap, n, smooth=40), ax, (0, 0, zc))
            lie(turned([(0.0175 * k ** 0.4, 0.190 + z1), (0.0165 * k ** 0.4, 0.213 + z1), (0.012, 0.217 + z1)], cap, 5, smooth=20), ax, (0, 0, zc))
        with fine(30):
            for k in range(8):
                a = math.radians(45 * k + 22)
                for r, z, q, h in ((0.137, 0.029, 0.0125, 0.013), (0.128, 0.504, 0.0105, 0.012), (0.128, 0.448, 0.0095, -0.012)):
                    x, y = r * math.cos(a), r * math.sin(a); bolt(x, y, z, q, c, h=h); bolt(x, y, z + h, q * 0.55, c, h=0.006 if h > 0 else -0.006)
            for ax, zc, r0, z1 in (("-y", 0.345, 0.072, 0.0), ("+x", 0.375, 0.048, -0.012), ("-x", 0.375, 0.048, -0.012)):      # lugs a spanner takes
                for k in range(3):
                    a = 2.1 * k + 0.5; q = r0 * 1.10
                    lie(bx(q * math.cos(a), q * math.sin(a), 0.152 + z1, 0.012, 0.012, 0.016, cap, 0.002), ax, (0, 0, zc))
            for s in (-1, 1):                                  # chains hold the caps, in links
                pts = [(s * 0.150, -0.030, 0.345), (s * 0.158, -0.052, 0.305), (s * 0.140, -0.082, 0.270), (s * 0.105, -0.098, 0.262), (s * 0.078, -0.100, 0.285)]
                for i, (a, b) in enumerate(zip(pts, pts[1:])):
                    for t in (0.0, 0.5):
                        u, w = Vector(a).lerp(Vector(b), t), Vector(a).lerp(Vector(b), t + 0.56); m_ = (u + w) / 2; d = (w - u).cross(Vector((0, 0, 1)) if (i * 2 + int(t * 2)) % 2 else Vector((1, 1, 0))).normalized() * 0.0055
                        rod([u, m_ + d, w, m_ - d, u], 0.0021, M("zinc"), 3, caps=False)
    return cast("hydrant " + colour, build)


def bin_wire(full=0.8, seed=0):
    def build():
        rng = random.Random(seed); c = P("green")
        r0, r1, h, n = 0.20, 0.265, 0.80, 16
        for rr, z, t in ((r1, h, 0.012), (r0 + 0.004, 0.055, 0.010), ((r0 + r1) / 2 + 0.003, 0.42, 0.007)):
            hoop(rr, z, t, c, 5)
        for a, b in zip(range(n), range(1, n + 1)):            # the basket itself: wire picture on sixteen flats
            p = lambda k, r, z: (r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)
            quad([p(a, r0, 0.05), p(b, r0, 0.05), p(b, r1, h), p(a, r1, h)], _tag("leaf", "basket"), ((0.0 + (a % 3) / 3.4, 0), (0.29 + (a % 3) / 3.4, 0), (0.29 + (a % 3) / 3.4, 1), (0.0 + (a % 3) / 3.4, 1)))
        turned([(0.185, 0.02), (0.185, 0.05), (0.02, 0.055)], c, 12); turned([(0.05, 0), (0.05, 0.03)], c, 8)
        top = 0.12 + 0.62 * full                               # black sack, slumped
        def sack(u, v):
            a = 2 * math.pi * u; z = 0.07 + (top - 0.07) * v; r = (r0 + (r1 - r0) * z / h) * 0.95 - 0.012 * abs(math.sin(a * 4 + 5 * v + seed)) * (0.3 + v)
            return (r * math.cos(a), r * math.sin(a), z)
        grid(sack, 14, 4, M("rubber"), "Sack")
        mesh([(0, 0, top + 0.02)] + [sack(k / 14, 1) for k in range(14)], [(0, 1 + k, 1 + (k + 1) % 14) for k in range(14)], M("rubber"), "Sack", smooth=70)
        for k in range(3):
            q = leaves_on(rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), top + 0.025 + 0.025 * k, 0.36, "litter", seed + k); q.rotation_euler.x = rng.uniform(-0.35, 0.35); q.rotation_euler.y = rng.uniform(-0.3, 0.3)
        with fine(30):
            turned([(0.030, top + 0.02), (0.036, top + 0.13), (0.034, top + 0.132), (0.01, top + 0.03)], P("cream"), 10, loc=(0.09, -0.05, 0))
            turned([(0.037, top + 0.128), (0.038, top + 0.138), (0.03, top + 0.143)], P("white"), 10, loc=(0.09, -0.05, 0))
            pic(0, -0.262, 0.56, 0.20, 0.11, "litter", tilt=-0.08)
    return cast(f"bin wire {full} {seed}", build)


def bin_cast(colour="green"):
    """A fluted iron litter bin with a hood and two mouths."""
    def build():
        c = P(colour)
        turned([(0.24, -0.01), (0.25, 0.0), (0.25, 0.035), (0.222, 0.06)], c, 20); turned([(0.222, 0.06), (0.236, 0.45), (0.240, 0.70)], c, 28, 14, 0.055)
        turned([(0.240, 0.70), (0.262, 0.712), (0.266, 0.735), (0.250, 0.755), (0.236, 0.76), (0.10, 0.73)], c, 20)
        for k in range(4):
            a = math.radians(45 + 90 * k); w = math.radians(17)
            v = [(0.232 * math.cos(b), 0.232 * math.sin(b), z) for z in (0.745, 0.93) for b in (a - w, a, a + w)]
            mesh(v, [(0, 1, 4, 3), (1, 2, 5, 4)], c, "Post", smooth=40)
        turned([(0.226, 0.93), (0.262, 0.925), (0.264, 0.945), (0.235, 0.985), (0.17, 1.03), (0.085, 1.06), (0.03, 1.07), (0.035, 1.09), (0.02, 1.108), (0.004, 1.112)], c, 20)
        turned([(0.21, 0.74), (0.21, 0.93)], M("rubber"), 14)
        with fine(30):
            pic(0, -0.244, 0.36, 0.19, 0.105, "litter", tilt=0.0)
            bolt(0.0, -0.243, 0.60, 0.010, M("zinc"), "-y")
            leaves_on(0.16, -0.20, 0.006, 0.34, "litter", 4)
    return cast("bin cast " + colour, build)


def bench(w=1.8, back=True, colour=None, seed=0):
    """Cast-iron ends, timber slats that have dried apart."""
    def build():
        rng = random.Random(seed); iron, wood = M("iron"), P(colour) if colour else M("wood")
        ends = (-w / 2 + 0.16, w / 2 - 0.16) if w < 2.2 else (-w / 2 + 0.16, 0, w / 2 - 0.16)
        for x in ends:
            strap([(-0.245, 0.0), (-0.262, 0.03), (-0.235, 0.18), (-0.228, 0.33), (-0.245, 0.405)], 0.045, 0.030, iron, x)          # front leg, s-curved
            strap([(0.275, 0.0), (0.285, 0.03), (0.235, 0.17), (0.195, 0.30), (0.205, 0.42)] + ([(0.24, 0.56), (0.29, 0.74), (0.315, 0.86)] if back else []), 0.045, 0.032, iron, x)
            strap([(-0.262, 0.408), (-0.12, 0.392), (0.06, 0.388), (0.205, 0.405)], 0.045, 0.026, iron, x)
            strap([(-0.235, 0.18), (-0.10, 0.255), (0.08, 0.255), (0.235, 0.17)], 0.028, 0.018, iron, x)
            if back:                                           # arm, rolled over at the front
                strap([(0.265, 0.62), (0.08, 0.645), (-0.12, 0.645), (-0.235, 0.62), (-0.262, 0.58), (-0.240, 0.548), (-0.212, 0.560)], 0.050, 0.020, iron, x); strap([(-0.215, 0.62), (-0.205, 0.52), (-0.24, 0.41)], 0.030, 0.018, iron, x)
            for y in (-0.25, 0.28):
                bx(x, y, -0.005, 0.085, 0.075, 0.016, iron, 0.004)
        slats = [(-0.225, 0.424, 0.0), (-0.132, 0.411, 0.0), (-0.038, 0.404, 0.0), (0.056, 0.404, 0.0), (0.150, 0.411, 0.0)] + ([(0.232, 0.545, 1.33), (0.262, 0.655, 1.31), (0.290, 0.765, 1.29)] if back else [])
        for y, z, a in slats:
            o = bx(rng.uniform(-0.004, 0.004), 0, -0.016, w + rng.uniform(-0.01, 0.01), 0.080, 0.032, wood, 0.007, name="Slat")
            o.matrix_world = Matrix.Translation((0, y - (0.03 if a else 0), z)) @ Matrix.Rotation(a + rng.uniform(-0.02, 0.02), 4, "X")
        with fine(25):
            for x in ends:
                for y, z, a in slats:
                    if a:
                        bolt(x, y - 0.048, z, 0.008, M("zinc"), "-y", 0.004)
                    else:
                        bolt(x, y, z + 0.015, 0.008, M("zinc"), h=0.004)
                bolt(x, -0.25, 0.010, 0.010, M("zinc"))
    return cast(f"bench {w} {back} {colour} {seed}", build)


def bollard(kind="iron"):
    """iron: old cannon shape. steel: plain with a white band. stone: a worn granite post."""
    def build():
        if kind == "iron":
            c = M("iron")
            turned([(0.115, -0.03), (0.115, 0.05), (0.10, 0.065), (0.082, 0.09), (0.078, 0.14), (0.074, 0.45), (0.066, 0.72), (0.078, 0.735), (0.082, 0.755), (0.076, 0.775), (0.056, 0.79), (0.052, 0.815), (0.074, 0.84), (0.085, 0.875), (0.076, 0.915), (0.048, 0.945), (0.012, 0.957)], c, 14)
            hoop(0.082, 0.30, 0.008, c, 4, 14)
        elif kind == "steel":
            turned([(0.0575, -0.02), (0.057, 0.94), (0.050, 0.965), (0.025, 0.98)], M("zinc"), 12); turned([(0.0585, 0.76), (0.0585, 0.86)], P("white"), 12); turned([(0.0585, 0.70), (0.0585, 0.755)], P("red"), 12)
            turned([(0.085, 0.0), (0.083, 0.010), (0.060, 0.012)], M("zinc"), 12)
        else:
            rng = random.Random(5); n, v, rows = 10, [], ((0.0, 0.150), (0.10, 0.146), (0.45, 0.132), (0.72, 0.118), (0.80, 0.098), (0.835, 0.055))
            for z, r in rows:
                for k in range(n):
                    a = 2 * math.pi * k / n; q = r * (1 + rng.uniform(-0.03, 0.03)); v.append((q * math.cos(a), q * math.sin(a), z - 0.03 + rng.uniform(-0.006, 0.006)))
            mesh(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n)] + [tuple((len(rows) - 1) * n + i for i in range(n))], M("stone"), "Stone", smooth=50)
    return cast("bollard " + kind, build)


def _span(objs, a, b, L):
    """Stand a unit made along x from 0 to L between two points, stretched to fit."""
    a, b = Vector(a), Vector(b); d = b - a
    m = Matrix.Translation(a) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z") @ Matrix(((d.xy.length / L, 0, 0, 0), (0, 1, 0, 0), (d.z / L, 0, 1, 0), (0, 0, 0, 1)))
    for o in objs:
        o.matrix_world = m
    return objs


def _pts(points, z=0.0):
    return [Vector((p[0], p[1], p[2] if len(p) > 2 else z)) for p in points]


def _divide(points, step):
    """Posts along a line, evenly, one on every bend."""
    out, p = [], _pts(points)
    for a, b in zip(p, p[1:]):
        n = max(1, round((b - a).length / step)); out += [a.lerp(b, i / n) for i in range(n)]
    return out + [p[-1]]


def chain_bollards(points, step=1.9):
    """Iron bollards along a line of (x, y[, z]) with sagging chain between."""
    def chain():
        L, sag = 1.9, 0.17
        at_ = lambda t: Vector((L * t, 0, 0.70 - 4 * sag * t * (1 - t)))
        rod([at_(t) for t in np.linspace(0, 1, 9)], 0.007, M("iron"), 3)
        with fine(25):
            n = 40
            for k in range(n):
                p, q = at_((k - 0.12) / n) if k else at_(0), at_(min(1, (k + 1.12) / n)); c, d = (p + q) / 2, (q - p).normalized()
                side = Vector((0, 1, 0)) if k % 2 else d.cross(Vector((0, 1, 0)))
                l, w = (q - p).length / 2, 0.016
                pts = [c - d * l, c - d * l * 0.5 + side * w, c + d * l * 0.5 + side * w, c + d * l, c + d * l * 0.5 - side * w, c - d * l * 0.5 - side * w, c - d * l]
                rod(pts, 0.0055, M("iron"), 3, caps=False)
    pts = _divide(points, step); out = []
    for p in pts:
        out += _turned(bollard("iron"), random.uniform(0, 360), p)
    for a, b in zip(pts, pts[1:]):
        out += _span(cast("chain", chain), a, b, 1.9)
    return out


def railing(points, kind="quay"):
    """points: (x, y[, z]) along the foot. quay: posts and three rails, 1.05 m. area: spear bars round a basement, 1.0 m. pipe: plain tube, 1.05 m."""
    step = dict(quay=2.0, area=1.5, pipe=1.8)[kind]; iron = M("iron")
    def post():
        if kind == "quay":
            turned([(0.085, -0.02), (0.085, 0.02), (0.055, 0.045), (0.040, 0.07), (0.036, 0.40), (0.046, 0.42), (0.046, 0.46), (0.034, 0.48), (0.032, 0.80), (0.044, 0.815), (0.044, 0.865), (0.030, 0.88), (0.028, 0.98), (0.042, 1.00), (0.050, 1.035), (0.042, 1.07), (0.012, 1.088)], iron, 10)
            with fine(30):
                for k in range(3):
                    a = math.radians(120 * k + 30); bolt(0.068 * math.cos(a), 0.068 * math.sin(a), 0.018, 0.009, M("zinc"))
        elif kind == "area":
            bx(0, 0, -0.03, 0.036, 0.036, 1.02, iron, 0.004); turned([(0.012, 0.985), (0.028, 1.0), (0.032, 1.03), (0.022, 1.06), (0.010, 1.075), (0.014, 1.09), (0.002, 1.135)], iron, 8)
        else:
            rod([(0, 0, -0.02), (0, 0, 1.05)], 0.024, M("zinc"), 8); turned([(0.055, 0.0), (0.055, 0.008), (0.026, 0.012)], M("zinc"), 10)
    def rails():
        L = step
        if kind == "quay":
            for z, r in ((1.0 - 0.015, 0.024), (0.84, 0.016), (0.44, 0.016)):
                rod([(0, 0, z), (L, 0, z)], r, iron, 6, caps=False)
        elif kind == "pipe":
            for z in (1.05, 0.55):
                rod([(0, 0, z), (L, 0, z)], 0.024, M("zinc"), 8, caps=False)
        else:
            for z in (0.10, 0.86):
                bx(L / 2, 0, z, L, 0.034, 0.010, iron, 0)
            n = round(L / 0.125)
            for k in range(1, n):
                x = k * L / n; r = 0.0085
                rod([(x, 0, 0.0), (x, 0, 0.90)], r, iron, 4, caps=False)
                v = [(x + a * 0.015, b * 0.006, 0.93) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))] + [(x, 0, 1.0), (x, 0, 0.885)]
                mesh(v, [(i, (i + 1) % 4, 4) for i in range(4)] + [((i + 1) % 4, i, 5) for i in range(4)], iron, "Spear")
    pts = _divide(points, step); out = []
    closed = (pts[0] - pts[-1]).length < 0.05
    for i, p in enumerate(pts[:-1] if closed else pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)] if i else pts[1] - pts[0]
        out += _turned(cast("rail post " + kind, post), math.degrees(math.atan2(d.y, d.x)), p)
    for a, b in zip(pts, pts[1:]):
        out += _span(cast("rail " + kind, rails), a, b, step)
    return out


def bus_shelter(posters=("poster.ferry", "poster.tonic"), light_=True):
    """3.4 m long, open toward -Y, a lit poster box at its right end that shines both ways."""
    def build():
        c, zinc = P("green"), M("zinc"); W, D, H = 3.4, 1.35, 2.42
        X = (-W / 2, -W / 6, W / 6, W / 2)
        for x in X:
            bx(x, D / 2, -0.02, 0.07, 0.07, H, c, 0.008)
        bx(-W / 2, -D / 2 + 0.25, -0.02, 0.07, 0.07, H, c, 0.008)
        for z in (0.34, 1.98, H - 0.10):
            bx(0, D / 2, z, W, 0.05, 0.06, c, 0.006)
        for a, b in zip(X, X[1:]):
            quad([(a + 0.035, D / 2, 0.40), (b - 0.035, D / 2, 0.40), (b - 0.035, D / 2, 1.98), (a + 0.035, D / 2, 1.98)], M("glass"))
        quad([(-W / 2, D / 2 - 0.04, 0.40), (-W / 2, -D / 2 + 0.29, 0.40), (-W / 2, -D / 2 + 0.29, 1.98), (-W / 2, D / 2 - 0.04, 1.98)], M("glass"))
        for z in (0.34, 1.98):
            bx(-W / 2, 0.125, z, 0.05, D - 0.25, 0.06, c, 0.006)
        # roof: a shallow barrel, a gutter lip, ribs beneath
        n = 9; sec = [(-D / 2 - 0.18 + (D + 0.30) * i / (n - 1), H + 0.02 + 0.17 * math.sin(math.pi * (0.12 + 0.80 * i / (n - 1)))) for i in range(n)]
        for dz, k in ((0.0, 1), (0.035, -1)):
            mesh([(s * (W / 2 + 0.16), y, z + dz) for y, z in sec for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::k] for i in range(n - 1)], c, "Roof", smooth=60)
        for y, z in (sec[0], sec[-1]):
            bx(0, y, z - 0.02, W + 0.34, 0.035, 0.08, c, 0.008)
        for s in (-1, 1):
            strap([(y, z + 0.015) for y, z in sec], 0.03, 0.07, c, s * (W / 2 + 0.16))
        for x in X:
            strap([(y, z - 0.03) for y, z in sec[1:]], 0.04, 0.05, c, x)
        # seat
        for k in range(3):
            bx(-0.35, D / 2 - 0.40 + k * 0.105, 0.45, 2.3, 0.09, 0.03, M("wood"), 0.006)
        for x in (-1.35, 0.65):
            strap([(D / 2 - 0.45, 0.435), (D / 2 - 0.05, 0.435), (D / 2 - 0.02, 0.30)], 0.05, 0.02, c, x)
        # poster box
        px = W / 2; bx(px, -0.10, 0.28, 0.17, 1.24, 1.86, c, 0.012); bx(px, -0.62, -0.02, 0.09, 0.09, 0.32, c, 0.006); bx(px, 0.42, -0.02, 0.09, 0.09, 0.32, c, 0.006)
        pic(px + 0.088, -0.10, 0.36, 1.08, 1.66, posters[0], "+x", True); pic(px - 0.088, -0.10, 0.36, 1.08, 1.66, posters[1], "-x", True)
        rod([(-0.9, 0.05, H + 0.055), (0.9, 0.05, H + 0.055)], 0.019, M("cold"), 6, name="Tube"); bx(0, 0.05, H + 0.078, 1.95, 0.09, 0.05, P("white"), 0.006)
        with fine(35):
            for s in (1, -1):
                for a, b, w, h in ((-0.10, 0.335, 1.16, 0.035), (-0.10, 2.02, 1.16, 0.035), (-0.655, 0.335, 0.035, 1.72), (0.455, 0.335, 0.035, 1.72)):
                    bx(px + s * 0.09, a, b, 0.018, w, h, zinc, 0.003)
            pic(-W / 6, D / 2 - 0.028, 1.15, 0.30, 0.45, "times"); bx(-W / 6, D / 2 - 0.013, 1.13, 0.34, 0.02, 0.49, zinc, 0.004); pic(0.95, D / 2 - 0.004, 1.02, 0.15, 0.21, "bill", tilt=0.0)
            for x in X:
                bx(x, D / 2, -0.005, 0.15, 0.15, 0.014, c, 0.003)
            leaves_on(-1.2, 0.35, 0.006, 0.5, "litter", 2); leaves_on(1.2, 0.45, 0.006, 0.55, "fallen", 9)
            rod([(W / 2 + 0.10, D / 2 + 0.06, H), (W / 2 + 0.10, D / 2 + 0.06, 0.08), (W / 2 + 0.10, D / 2 + 0.14, 0.03)], 0.022, zinc, 6)
    out = cast("shelter " + posters[0] + posters[1], build)
    if light_:
        out.append(light("area", (0, 0.05, 2.44), (0.72, 0.90, 1.0), 60, "night", 1.8, (0, 0.05, 0), size_y=0.05, name="Shelter tube"))
        out.append(light("area", (1.83, -0.10, 1.2), (1.0, 0.86, 0.70), 26, "night", 1.0, (4, -0.10, 1.0), size_y=1.5, name="Poster light"))
        out.append(light("area", (1.57, -0.10, 1.2), (1.0, 0.86, 0.70), 20, "night", 1.0, (-2, -0.10, 1.0), size_y=1.5, name="Poster light"))
    return out


def bus_stop():
    def build():
        c = P("black")
        turned([(0.10, -0.02), (0.10, 0.015), (0.045, 0.05), (0.032, 0.08), (0.030, 2.95), (0.036, 2.96), (0.03, 2.99), (0.006, 3.0)], c, 10)
        bx(0.255, 0, 2.18, 0.42, 0.022, 0.64, c, 0.006); pic(0.255, -0.0125, 2.20, 0.40, 0.60, "bus"); pic(0.255, 0.0125, 2.20, 0.40, 0.60, "bus", "+y")
        bx(0, -0.052, 1.20, 0.27, 0.035, 0.40, P("steel"), 0.006); pic(0, -0.0705, 1.215, 0.24, 0.36, "times")
        with fine(30):
            for z in (2.25, 2.72):
                hoop(0.036, z, 0.008, M("zinc"), 4, 10)
            hoop(0.034, 1.30, 0.007, M("zinc"), 4, 10); hoop(0.034, 1.52, 0.007, M("zinc"), 4, 10)
    return cast("bus stop", build)


def sign_post(name="parking", h=2.5):
    """A thin steel post with one of the sheet's signs: parking, stop, yield, oneway."""
    def build():
        rod([(0, 0, -0.02), (0, 0, h)], 0.026, M("zinc"), 8)
        a = SHEET[name]; w = dict(parking=0.31, stop=0.66, oneway=0.75).get(name, 0.45); g = w * (a[3] - a[1]) / (a[2] - a[0])
        if name == "stop":
            q = 0.2929 * w / 2 * 2; o = [(-w / 2 + q, 0), (w / 2 - q, 0), (w / 2, q), (w / 2, w - q), (w / 2 - q, w), (-w / 2 + q, w), (-w / 2, w - q), (-w / 2, q)]
            for y, m, s in ((-0.032, _tag("sheet", "stop"), 1), (-0.029, M("zinc"), -1)):
                b = lib.mesh([(x, y, h - w + z - 0.02) for x, z in o], [tuple(range(8))[::s]], m, "Sign"); t = b.data.uv_layers.new(name="Tile")
                for l in b.data.loops:
                    p = b.data.vertices[l.vertex_index].co; t.data[l.index].uv = (0.5 + p.x / w, (p.z - (h - w - 0.02)) / w)
                b["own"] = s > 0
        else:
            bx(0, -0.030, h - g - 0.02, w, 0.004, g, M("zinc"), 0); pic(0, -0.0325, h - g - 0.02, w, g, name)
        with fine(25):
            for z in (h - g * 0.8, h - g * 0.2):
                hoop(0.030, z, 0.006, M("zinc"), 4, 8); bolt(0, -0.034, z, 0.007, M("zinc"), "-y", 0.004)
    return cast(f"sign {name} {h}", build)


def kiosk(colour="teal", light_=True):
    """A telephone kiosk, its door toward -Y, lit cold from the ceiling."""
    def build():
        c, W, H = P(colour), 0.92, 2.32; h = W / 2
        bx(0, 0, -0.02, W + 0.06, W + 0.06, 0.09, M("stone"), 0.012); bx(0, 0, 0.068, W - 0.10, W - 0.10, 0.008, M("rubber"), 0)
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            bx(x * (h - 0.035), y * (h - 0.035), 0.07, 0.07, 0.07, H - 0.07, c, 0.010)
        sides = [(0, (0, -1)), (90, (1, 0)), (180, (0, 1)), (-90, (-1, 0))]
        for yaw, _ in sides:                                   # each side: kick plate, rails, six panes in thin bars
            n0 = len(C.scene.collection.objects)
            back = yaw == 180
            bx(0, -h + 0.025, 0.07, W - 0.14, 0.025, 0.42 if not back else H - 0.30, c, 0.006)
            if not back:
                quad([(-h + 0.07, -h + 0.030, 0.49), (h - 0.07, -h + 0.030, 0.49), (h - 0.07, -h + 0.030, 1.96), (-h + 0.07, -h + 0.030, 1.96)], M("glass"))
                for z in (0.49, 0.97, 1.46, 1.94):
                    bx(0, -h + 0.026, z, W - 0.14, 0.022, 0.026, c, 0.004)
                bx(0, -h + 0.026, 0.49, 0.024, 0.020, 1.46, c, 0.004)
            bx(0, -h + 0.02, 2.00, W + 0.02, 0.05, 0.25, c, 0.008)
            pic(0, -h - 0.0065, 2.045, 0.78, 0.156, "telephone", lit=True)
            _turned(list(C.scene.collection.objects[n0:]), yaw)
        roof = [(-h - 0.05, -h - 0.05), (h + 0.05, -h - 0.05), (h + 0.05, h + 0.05), (-h - 0.05, h + 0.05)]
        prism(roof, 2.25, 2.30, c, smooth=20); prism(roof, 2.30, 2.40, c, smooth=20, top=0.80); prism([(x * 0.8, y * 0.8) for x, y in roof], 2.40, 2.45, c, smooth=20, top=0.55)
        bx(0, 0, 2.20, W - 0.12, W - 0.12, 0.02, P("cream"), 0); bx(0, 0.10, 2.165, 0.42, 0.10, 0.034, M("cold"), 0.006, name="Tube")
        # the telephone on the back wall
        y = h - 0.065
        bx(0.05, y - 0.06, 1.02, 0.24, 0.12, 0.46, P("black"), 0.016); bx(-0.22, y - 0.05, 0.98, 0.10, 0.10, 0.02, c, 0.004)
        bx(0, y - 0.13, 0.88, 0.62, 0.26, 0.022, M("zinc"), 0.005)
        with fine(22):
            pic(0.085, y - 0.121, 1.21, 0.105, 0.14, "keys"); pic(0.05, y - 0.121, 1.385, 0.17, 0.08, "dialcard"); pic(-0.24, y - 0.007, 1.42, 0.22, 0.143, "dialcard"); pic(0.27, y - 0.007, 1.25, 0.12, 0.17, "bill")
            bx(0.05, y - 0.125, 1.07, 0.10, 0.012, 0.055, M("zinc"), 0.003); bx(0.13, y - 0.124, 1.165, 0.035, 0.010, 0.012, M("rubber"), 0)
            for z in (1.18, 1.36):                             # handset
                lie(turned([(0.018, 0), (0.030, 0.012), (0.032, 0.035), (0.022, 0.045)], M("rubber"), 10), "-y", (-0.035, y - 0.125, z))
            strap([(y - 0.150, 1.16), (y - 0.166, 1.20), (y - 0.170, 1.27), (y - 0.166, 1.34), (y - 0.150, 1.38)], 0.028, 0.022, M("rubber"), -0.035)
            t = np.linspace(0, 1, 60); rod([(-0.035 - 0.10 * math.sin(math.pi * k) + 0.007 * math.cos(k * 120), y - 0.15 + 0.007 * math.sin(k * 120), 1.15 - 0.26 * math.sin(math.pi * k) - 0.02 * k) for k in t], 0.0035, M("zinc"), 3)
            bx(-0.20, y - 0.13, 0.902, 0.21, 0.16, 0.05, P("cream"), 0.006); bx(-0.17, y - 0.14, 0.952, 0.20, 0.15, 0.03, P("yellow"), 0.005)
            leaves_on(0.1, -0.15, 0.078, 0.5, "litter", 3)
            rod([(h - 0.12, -h - 0.02, 1.05), (h - 0.12, -h - 0.045, 1.08), (h - 0.12, -h - 0.045, 1.26), (h - 0.12, -h - 0.02, 1.29)], 0.009, M("zinc"), 5)
            for z in (0.55, 1.2, 1.85):
                rod([(-h + 0.055, -h + 0.008, z), (-h + 0.055, -h + 0.008, z + 0.09)], 0.010, M("zinc"), 5)
    out = cast("kiosk " + colour, build)
    if light_:
        out.append(light("point", (0, 0.0, 2.08), (0.72, 0.90, 1.0), 55, "night", 0.09, name="Kiosk tube"))
    return out


def mailbox(colour="blue"):
    def build():
        c = P(colour); w, d = 0.52, 0.50; F = -d / 2
        for x in (-1, 1):
            for y in (-1, 1):                                  # folded angle legs on feet bolted down
                X, Y = x * (w / 2 - 0.012), y * (d / 2 - 0.012)
                bx(X - x * 0.020, Y, -0.004, 0.046, 0.006, 0.20, c, 0.001); bx(X, Y - y * 0.020, -0.004, 0.006, 0.046, 0.20, c, 0.001)
                bx(X - x * 0.022, Y - y * 0.022, -0.006, 0.085, 0.085, 0.012, c, 0.002)
        def outline(o):                                        # the side seen flat: square below, half a drum above
            r = d / 2 + o; return [(-r, 0.17 - o), (r, 0.17 - o)] + [(r * math.cos(a), 0.90 + (0.27 + o) * math.sin(a)) for a in np.linspace(0, math.pi, 25)]
        sec = outline(0); k = len(sec); v = [(s * w / 2, y, z) for s in (-1, 1) for y, z in sec]
        mesh(v, [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], c, "Box", smooth=35)
        for s in (-1, 1):                                      # the ends are caps folded over the drum: a rounded lip standing proud all round
            rings = [outline(o) for o in (-0.030, -0.004, 0.005, 0.007, 0.005, 0.0)]; xs = [0.0015, 0.0015, 0.0, -0.004, -0.016, -0.0165]
            v = [(s * (w / 2 + x), y, z) for r, x in zip(rings, xs) for y, z in r]
            q = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(5) for i in range(k)]
            mesh(v, q if s < 0 else [f[::-1] for f in q], c, "Lip", smooth=50)
            # a pressed panel in each side stiffens it
            pts = [(-0.185, 0.235), (0.185, 0.235), (0.185, 0.88)] + [(0.185 * math.cos(a), 0.88 + 0.19 * math.sin(a)) for a in np.linspace(0.15, math.pi - 0.15, 9)] + [(-0.185, 0.88), (-0.185, 0.235)]
            rod([(s * (w / 2 + 0.0005), y, z) for y, z in pts], 0.0042, c, 4, caps=False)
        # the hatch: its own curved sheet, 3 mm of dark round it, a rolled lower edge and a wide pull
        def on(a, o): return ((d / 2 + o) * math.cos(a), 0.90 + (0.27 + o) * math.sin(a))
        A = np.linspace(math.radians(100), math.radians(158), 12); hw = w / 2 - 0.045
        strap([on(a, 0.0012) for a in np.linspace(A[0] - 0.02, A[-1] + 0.02, 12)], 2 * hw + 0.010, 0.0015, M("zinc"), 0)
        strap([on(a, 0.0055) for a in A], 2 * hw, 0.007, c, 0)
        y, z = on(A[-1], 0.010); rod([(-hw, y, z), (hw, y, z)], 0.0085, c, 8)
        y, z = on(A[0], 0.006); rod([(-hw, y, z), (hw, y, z)], 0.0065, M("zinc"), 6)                # its hinge
        y, z = on(A[-3], 0.009); y1, z1 = on(A[-3], 0.045); g = 0.155
        rod([(-g, y, z), (-g, y1 + 0.008, z1), (-g + 0.012, y1, z1 - 0.002), (g - 0.012, y1, z1 - 0.002), (g, y1 + 0.008, z1), (g, y, z)], 0.0095, M("zinc"), 8)
        # the door the postman opens: proud of the front, edges folded back
        bx(0, F - 0.0005, 0.235, w - 0.082, 0.004, 0.518, M("zinc"), 0); bx(0, F - 0.005, 0.24, w - 0.09, 0.011, 0.508, c, 0.004)
        rod([(-0.185, F - 0.0105, 0.275), (0.185, F - 0.0105, 0.275), (0.185, F - 0.0105, 0.715), (-0.185, F - 0.0105, 0.715), (-0.185, F - 0.0105, 0.275)], 0.0032, c, 4, caps=False)
        pic(0, F - 0.0032, 0.795, 0.40, 0.10, "letters")
        with fine(30):
            pic(-0.0, F - 0.0125, 0.50, 0.135, 0.18, "collect")
            for a, b, ww, hh in ((0, 0.493, 0.150, 0.007), (0, 0.680, 0.150, 0.007), (-0.0715, 0.50, 0.007, 0.18), (0.0715, 0.50, 0.007, 0.18)):
                bx(a, F - 0.013, b, ww, 0.006, hh, M("zinc"), 0.0015)
            for x in (-0.0715, 0.0715):
                for z in (0.4965, 0.6835): bolt(x, F - 0.016, z, 0.0030, M("zinc"), "-y", 0.0015)
            lie(turned([(0.0165, 0), (0.0160, 0.004), (0.0120, 0.0062), (0.0115, 0.005)], M("zinc"), 14, smooth=30), "-y", (0.158, F - 0.0105, 0.50))
            bx(0.158, F - 0.0162, 0.4945, 0.0022, 0.002, 0.011, M("zinc"), 0)
            for z in (0.29, 0.47, 0.65):                       # three knuckles of hinge
                for t in (0, 0.021, 0.042): rod([(-w / 2 + 0.040, F - 0.0075, z + t), (-w / 2 + 0.040, F - 0.0075, z + t + 0.0195)], 0.0070, M("zinc"), 8)
            for s in (-1, 1):                                  # rivets round each cap
                for a in np.linspace(0.12, math.pi - 0.12, 9):
                    y, z = on(a, -0.018); bolt(s * (w / 2 + 0.001), y, z, 0.0052, M("zinc"), "x" if s > 0 else "-x", 0.003)
                for z in (0.22, 0.36, 0.50, 0.64, 0.78):
                    for y in (-1, 1): bolt(s * (w / 2 + 0.001), y * (d / 2 - 0.018), z, 0.0052, M("zinc"), "x" if s > 0 else "-x", 0.003)
                for y in (-1, 1): bolt(s * (w / 2 + 0.006), y * (d / 2 + 0.006), 0.004, 0.009, M("zinc"), "z", 0.009)
    return cast("mailbox " + colour, build)


def paper_box(colour="red", taken=False):
    """One newspaper box. The row is newspaper_boxes()."""
    def build():
        c, Z, R = P(colour), M("zinc"), M("rubber"); w, d = 0.44, 0.40; F = -d / 2
        bx(0, 0, -0.01, 0.30, 0.30, 0.018, Z, 0.004); bx(0, 0, 0.0, 0.09, 0.09, 0.36, Z, 0.008)
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):        # gussets, welded
            p = [(0.044, 0.006), (0.105, 0.006), (0.044, 0.085)]; t = 0.003
            v = [(a * r - b * s * t, b * r + a * s * t, z) for s in (-1, 1) for r, z in p]; mesh(v, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], Z, "Gusset")
        # the case in one folded outline: straight front, sloping shoulder, housing, a roof that falls to the back
        def side(o): return [(F - o, 0.35 - o), (-F + o, 0.35 - o), (-F + o, 1.105 + o), (-F - 0.012 + o, 1.117 + o), (-0.076 - o, 1.128 + o), (-0.090 - o, 1.118 + o), (-0.094 - o, 1.045 + o * 0.3), (F + 0.012 - o, 0.925 + o), (F - o, 0.910 + o)]
        k = 9; v = [(s * w / 2, y, z) for s in (-1, 1) for y, z in side(0)]
        mesh(v, [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], c, "Case", smooth=32)
        for s in (-1, 1):                                      # folded edge all round each side
            rod([(s * (w / 2 - 0.003), y, z) for y, z in side(0.0005) + side(0.0005)[:1]], 0.0062, c, 6, caps=False)
            rod([(s * (w / 2 + 0.0005), y, z) for y, z in ((-0.145, 0.42), (0.145, 0.42), (0.145, 0.83), (-0.145, 0.83), (-0.145, 0.42))], 0.0038, c, 4, caps=False)
        strap([(-F + 0.004, 1.112), (-0.075, 1.1335), (-0.105, 1.133), (-0.112, 1.126)], w + 0.016, 0.004, c, 0)                                  # rain lip
        if taken: bx(0, F + 0.002, 0.45, 0.31, 0.01, 0.40, R, 0)
        else: pic(0, F - 0.004, 0.45, 0.31, 0.40, "paper")
        quad([(-0.165, F - 0.0075, 0.44), (0.165, F - 0.0075, 0.44), (0.165, F - 0.0075, 0.86), (-0.165, F - 0.0075, 0.86)], M("glass"))
        # the door: a frame of folded sheet with rounded corners, inside it the seal
        def frame(hw, z0, z1, r, n=5):
            out = []
            for x, z, a in ((hw - r, z0 + r, -90), (hw - r, z1 - r, 0), (-hw + r, z1 - r, 90), (-hw + r, z0 + r, 180)):
                out += [(x + r * math.cos(math.radians(a + 90 * i / n)), z + r * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
            return out
        rings = [(frame(0.194, 0.402, 0.894, 0.014), F - 0.001), (frame(0.194, 0.402, 0.894, 0.014), F - 0.014), (frame(0.191, 0.405, 0.891, 0.012), F - 0.0165), (frame(0.162, 0.440, 0.862, 0.022), F - 0.0165), (frame(0.159, 0.443, 0.859, 0.020), F - 0.0145), (frame(0.158, 0.444, 0.858, 0.020), F - 0.006)]
        n = len(rings[0][0]); v = [(x, y, z) for r, y in rings for x, z in r]
        mesh(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(5) for i in range(n)], c, "Door", smooth=35)
        rod([(x, F - 0.0085, z) for x, z in rings[4][0] + rings[4][0][:1]], 0.0030, R, 4, caps=False)
        rod([(-0.085, F - 0.014, 0.878), (-0.085, F - 0.040, 0.880), (-0.074, F - 0.050, 0.880), (0.074, F - 0.050, 0.880), (0.085, F - 0.040, 0.880), (0.085, F - 0.014, 0.878)], 0.0075, Z, 8)
        with fine(25):
            y = -0.095                                         # the works: a plate with a slot, a window for the price, a return button and cup
            bx(0.085, y - 0.0015, 1.050, 0.150, 0.004, 0.066, Z, 0.0015); bx(0.118, y - 0.004, 1.071, 0.0032, 0.004, 0.027, R, 0)
            bx(0.118, y - 0.0045, 1.066, 0.018, 0.003, 0.037, Z, 0.001); bx(0.118, y - 0.0065, 1.071, 0.0032, 0.0015, 0.027, R, 0)
            lie(turned([(0.0120, 0), (0.0120, 0.006), (0.0085, 0.009), (0.0080, 0.007)], Z, 12, smooth=30), "-y", (0.072, y - 0.003, 1.086))
            bx(-0.085, y - 0.001, 1.050, 0.085, 0.003, 0.050, Z, 0.001); bx(-0.085, y - 0.003, 1.055, 0.070, 0.002, 0.038, R, 0)
            for x in (0.016, 0.154):
                for z in (1.056, 1.110): bolt(x, y - 0.0035, z, 0.0034, Z, "-y", 0.0018)
            for x in (-0.145, 0.105):                          # the door hangs on its lower edge
                for t in (0, 0.0145, 0.029): rod([(x + t, F - 0.010, 0.398), (x + t + 0.0135, F - 0.010, 0.398)], 0.0062, Z, 7)
            for a in (-1, 1):
                for b in (-1, 1): bolt(a * 0.12, b * 0.12, 0.008, 0.011, Z, h=0.009); bolt(a * 0.12, b * 0.12, 0.017, 0.0055, Z, h=0.008)
            for s in (-1, 1):
                for yy, z in ((-0.17, 0.375), (0.17, 0.375), (0.17, 0.90), (-0.17, 0.885), (0.17, 1.08), (-0.065, 1.09)): bolt(s * w / 2, yy, z, 0.0048, Z, "x" if s > 0 else "-x", 0.0026)
    return cast(f"paper box {colour} {taken}", build)


def newspaper_boxes(n=3, seed=0):
    rng = random.Random(seed); out = []; cols = rng.sample(["red", "teal", "yellow", "white", "blue"], min(n, 5))
    for i in range(n):
        out += _turned(paper_box(cols[i % 5], rng.random() < 0.3), rng.uniform(-6, 6), ((i - (n - 1) / 2) * 0.51 + rng.uniform(-0.02, 0.02), rng.uniform(-0.03, 0.03), 0))
    return out


def parking_meter(two=False):
    def build():
        c, Z, R = P("steel"), M("zinc"), M("rubber")
        turned([(0.062, -0.02), (0.062, 0.010), (0.058, 0.015), (0.038, 0.022), (0.034, 0.045), (0.0305, 0.055), (0.0300, 0.30), (0.0300, 1.045), (0.0335, 1.050), (0.0345, 1.058), (0.0345, 1.078), (0.0400, 1.084), (0.0400, 1.104)], c, 20, smooth=35)
        if two:
            rod([(-0.128, 0, 1.092), (0.128, 0, 1.092)], 0.0215, c, 10)
        for x in ((-0.10, 0.10) if two else (0,)):
            turned([(0.036, 1.080), (0.036, 1.104), (0.046, 1.112)], c, 16, loc=(x, 0, 0), smooth=35)
            sec = [(0.050, 0.004), (0.066, 0.012), (0.073, 0.030), (0.077, 0.080), (0.080, 0.115), (0.089, 0.150), (0.0925, 0.172)] + [(0.0925 * math.cos(a), 0.175 + 0.106 * math.sin(a)) for a in np.linspace(0.12, math.pi - 0.12, 17)]
            sec += [(-a, b) for a, b in sec[:7][::-1]]; k = len(sec); cx, cz = 0, 0.15
            # a casting, not a slab: the edge is rolled right round, front and back
            rings = [(0.80, -0.0505), (0.90, -0.0500), (0.955, -0.0465), (0.988, -0.0390), (1.0, -0.0280), (1.0, -0.0045), (0.988, -0.0030), (0.988, 0.0000), (1.0, 0.0015), (1.0, 0.0300), (0.985, 0.0430), (0.93, 0.0520), (0.78, 0.0560)]
            v = [(x + a * f, y, 1.10 + cz + (b - cz) * f) for f, y in rings for a, b in sec]; m_ = len(rings)
            mesh(v, [tuple(range(k)), tuple((m_ - 1) * k + i for i in range(k))[::-1]] + [(j * k + i, (j + 1) * k + i, (j + 1) * k + (i + 1) % k, j * k + (i + 1) % k) for j in range(m_ - 1) for i in range(k)], c, "Head", smooth=42)
            pic(x, -0.0520, 1.245, 0.118, 0.105, "meter")
            g = lambda t: (0.066 * math.cos(t), 0.0 + 0.072 * math.sin(t))                                  # window: a bent pane in a raised lip
            lip = [(-0.066, 1.205), (0.066, 1.205)] + [(g(t)[0], 1.300 + g(t)[1]) for t in np.linspace(0, math.pi, 13)] + [(-0.066, 1.205)]
            rod([(x + a, -0.0510, b) for a, b in lip], 0.0050, c, 6, caps=False)
            strap([(-0.0535, 1.207), (-0.0640, 1.232), (-0.0690, 1.262), (-0.0700, 1.295), (-0.0660, 1.330), (-0.0560, 1.362)], 0.118, 0.003, M("glass"), x)
            with fine(25):
                lie(turned([(0.0225, 0), (0.0225, 0.004), (0.0190, 0.007), (0.0150, 0.009), (0.0140, 0.016), (0.0110, 0.018)], Z, 16, smooth=30), "-y", (x - 0.018, -0.0490, 1.158))
                bx(x - 0.018, -0.0700, 1.1545, 0.040, 0.008, 0.0075, Z, 0.002)                          # the handle you turn
                bx(x + 0.036, -0.0510, 1.140, 0.020, 0.005, 0.040, Z, 0.0015); bx(x + 0.036, -0.0540, 1.147, 0.0032, 0.002, 0.026, R, 0)
                lie(turned([(0.0145, 0), (0.0140, 0.004), (0.0090, 0.006), (0.0085, 0.004)], Z, 12, smooth=30), "+y", (x, 0.0550, 1.165))
                for a in (-1, 1): bolt(x + a * 0.060, 0.0480, 1.125, 0.0048, Z, "+y", 0.004)
    return cast(f"meter {two}", build)


def bicycle(colour="teal", bag=True):
    """A roadster, wheels in line with x, its handlebars at +x, standing upright on z 0."""
    def build():
        c, z_, R = P(colour), M("zinc"), 0.335; rub = M("rubber"); A, B = (-0.52, 0), (0.53, 0)
        for wx in (A[0], B[0]):
            ring = lambda r, t, m, s: rod([(wx + r * math.cos(a), 0, R + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)], t, m, s, caps=False)
            ring(R - 0.018, 0.018, rub, 6); ring(R - 0.042, 0.009, z_, 4)
            lie(turned([(0.020, -0.05), (0.020, 0.05)], z_, 8), "-y", (wx, 0, R))
            strap_ = [(wx + 0.362 * math.cos(a), R + 0.362 * math.sin(a)) for a in np.linspace(math.radians(20 if wx < 0 else 35), math.radians(200 if wx < 0 else 175), 10)]
            v = [(x, s * 0.023, z) for x, z in strap_ for s in (-1, 1)]; mesh(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(9)], z_ if colour in ("cream", "burgundy") else c, "Mudguard", smooth=60)
        bb, st, hd, hb = (-0.09, 0, 0.28), (-0.235, 0, 0.80), (0.335, 0, 0.88), (0.375, 0, 0.73)
        for a, b, r in ((bb, st, 0.0155), (st, (0.340, 0, 0.855), 0.014), (bb, hb, 0.0165), (hb, (0.322, 0, 0.93), 0.018)):
            rod([a, b], r, c, 6)
        for s in (-1, 1):
            rod([(-0.09, s * 0.02, 0.28), (A[0], s * 0.055, R)], 0.009, c, 5); rod([(-0.23, s * 0.016, 0.77), (A[0], s * 0.055, R)], 0.008, c, 5); rod([(0.38, s * 0.045, 0.715), (0.43, s * 0.05, 0.52), (B[0], s * 0.052, R)], [0.012, 0.011, 0.008], c, 5)
        rod([st, (-0.262, 0, 0.90)], 0.012, z_, 6); rod([(0.322, 0, 0.93), (0.312, 0, 1.00)], 0.012, z_, 6)
        rod([(0.17, -0.27, 0.975), (0.24, -0.255, 1.0), (0.315, -0.15, 1.02), (0.345, 0, 1.0), (0.315, 0.15, 1.02), (0.24, 0.255, 1.0), (0.17, 0.27, 0.975)], 0.011, z_, 6)
        for s in (-1, 1):
            rod([(0.255, s * 0.26, 1.003), (0.155, s * 0.272, 0.970)], 0.016, rub, 6)
        lie(turned([(0.088, -0.004), (0.092, 0), (0.088, 0.004)], z_, 16), "-y", (-0.09, -0.045, 0.28))
        rod([(-0.09, -0.052, 0.355), (A[0], -0.052, R + 0.034)], 0.0045, rub, 4); rod([(-0.09, -0.052, 0.20), (A[0], -0.052, R - 0.034)], 0.0045, rub, 4)
        for s, a in ((-1, -0.6), (1, 2.54)):
            e = (-0.09 + 0.165 * math.cos(a), s * 0.062, 0.28 + 0.165 * math.sin(a)); rod([(-0.09, s * 0.05, 0.28), e], 0.010, z_, 5); bx(e[0], s * 0.115, e[2] - 0.012, 0.085, 0.085, 0.022, rub, 0.004)
        def seat(u, v):                                        # saddle, or a carrier bag tied over it
            a = 2 * math.pi * u; t = v; x = -0.27 + math.cos(a) * 0.135; wid = 0.078 * (1 - 0.55 * max(0, math.cos(a))); k = (1 - t) ** 0.5
            return (-0.27 + (x + 0.27) * k, math.sin(a) * wid * k, 0.905 + 0.055 * t ** 0.6 + (0.006 * math.sin(a * 5) if bag else 0))
        grid(seat, 14, 4, P("white") if bag else rub, "Saddle")
        rod([(-0.52, 0.0, R + 0.37), (-0.24, 0.0, R + 0.37)], 0.006, z_, 4); bx(-0.42, 0, R + 0.372, 0.34, 0.12, 0.008, z_, 0.002)
        for s in (-1, 1):
            rod([(-0.56, s * 0.05, R + 0.37), (A[0], s * 0.058, R)], 0.005, z_, 4)
        rod([(0.362, 0, 0.90), (0.42, 0, 0.90)], 0.028, z_, 8)
        with fine(22):
            for wx in (A[0], B[0]):
                for k in range(14):
                    a = 2 * math.pi * k / 14; b = a + (0.5 if k % 2 else -0.5); s = 1 if k % 4 < 2 else -1
                    rod([(wx + 0.018 * math.cos(b), s * 0.03, R + 0.018 * math.sin(b)), (wx + 0.292 * math.cos(a), 0, R + 0.292 * math.sin(a))], 0.0014, z_, 3, caps=False)
            rod([(0.30, 0.20, 1.015), (0.37, 0.10, 0.94), (0.36, 0.02, 0.80)], 0.0035, rub, 3)
            bolt(-0.60, 0, R + 0.33, 0.018, P("red"), "-x", 0.02)
    return cast(f"bicycle {colour} {bag}", build)


def bike_rack(bikes=1, seed=0):
    """Three steel hoops across y, with wet bicycles leaning on them."""
    def build():
        for x in (-0.8, 0, 0.8):
            a = np.linspace(0, math.pi, 9)
            rod([(x, -0.36, -0.02)] + [(x, -0.36 * math.cos(k), 0.55 + 0.26 * math.sin(k)) for k in a] + [(x, 0.36, -0.02)], 0.024, M("zinc"), 8)
            for y in (-0.36, 0.36):
                turned([(0.055, 0.0), (0.054, 0.008), (0.026, 0.012)], M("zinc"), 10, loc=(x, y, 0))
    out, rng = cast("bike rack", build), random.Random(seed)
    for i in range(bikes):
        o = bicycle(rng.choice(["teal", "black", "burgundy", "cream"]), rng.random() < 0.5)
        x = (-0.8, 0.8, 0)[i % 3]; s = rng.choice([-1, 1]); C.view_layer.update()
        m = Matrix.Translation((x + s * 0.06, rng.uniform(-0.08, 0.08), 0)) @ Matrix.Rotation(math.radians(90 + rng.uniform(-4, 4)), 4, "Z") @ Matrix.Rotation(math.radians(5.5) * s * -1, 4, "X")
        for q in o:
            q.matrix_world = m @ q.matrix_world
        out += o
    return out


def cabinet(w=1.25, colour="grey"):
    """Electrical cabinet on a plinth."""
    def build():
        c, d, h = P(colour), 0.42, 1.28
        bx(0, 0, -0.02, w + 0.06, d + 0.06, 0.12, M("stone"), 0.012); bx(0, 0.0, 0.10, w, d, h - 0.10, c, 0.012)
        prism([(-w / 2 - 0.03, -d / 2 - 0.035), (w / 2 + 0.03, -d / 2 - 0.035), (w / 2 + 0.03, d / 2 + 0.03), (-w / 2 - 0.03, d / 2 + 0.03)], h, h + 0.03, c); prism([(-w / 2 - 0.02, -d / 2 - 0.02), (w / 2 + 0.02, -d / 2 - 0.02), (w / 2 + 0.02, d / 2 + 0.02), (-w / 2 - 0.02, d / 2 + 0.02)], h + 0.03, h + 0.065, c, top=0.93)
        n = 2 if w < 1.5 else 3
        for i in range(n):
            x = -w / 2 + (i + 0.5) * w / n; dw = w / n - 0.035
            bx(x, -d / 2 - 0.004, 0.14, dw, 0.016, h - 0.19, c, 0.005)
            with fine(30):
                for k in range(6):
                    o = bx(x, -d / 2 - 0.016, 0.98 + k * 0.034, dw * 0.55, 0.014, 0.016, c, 0.002); o.rotation_euler.x = 0.5
                rod([(x + dw * 0.38, -d / 2 - 0.016, 0.66), (x + dw * 0.38, -d / 2 - 0.045, 0.67), (x + dw * 0.38, -d / 2 - 0.045, 0.76), (x + dw * 0.38, -d / 2 - 0.016, 0.77)], 0.006, M("zinc"), 5)
                for z in (0.22, 0.62, 1.06):
                    rod([(x - dw / 2 - 0.008, -d / 2 - 0.012, z), (x - dw / 2 - 0.008, -d / 2 - 0.012, z + 0.07)], 0.008, M("zinc"), 5)
        pic(-w / 4 if n == 2 else 0, -d / 2 - 0.0135, 0.62, 0.15, 0.19, "danger")
        with fine(30):
            pic(w / 4 - 0.05, -d / 2 - 0.0135, 0.50, 0.15, 0.21, "bill"); pic(w / 4 + 0.05, -d / 2 - 0.0140, 0.42, 0.13, 0.18, "bill", tilt=0.0)
    return cast(f"cabinet {w} {colour}", build)


def flagpole(h=8.0):
    def build():
        turned([(0.20, -0.02), (0.20, 0.05), (0.13, 0.10), (0.085, 0.16), (0.075, 0.20)], M("stone"), 14); turned([(0.062, 0.15), (0.058, h * 0.5), (0.032, h), (0.045, h + 0.005), (0.045, h + 0.02), (0.02, h + 0.03)], P("white"), 10)
        v, f = lib.ball((0, 0, h + 0.075), 0.055, 6, 10); mesh(v, f, M("bronze"), "Ball", smooth=60)
        def flag(u, v):                                        # hanging wet and heavy
            fold = 0.055 * math.sin(u * 15) * (0.35 + 0.65 * (1 - v)); return (0.05 + u * (0.42 - 0.12 * (1 - v)) + 0.02 * math.sin(v * 9), fold + 0.02 * math.sin(v * 5 + u * 3), h - 0.15 - 0.55 * u ** 0.8 - (1 - v) * 1.15)
        grid(flag, 16, 8, P("flag"), "Flag")
        with fine(40):
            rod([(0.07, -0.05, h - 0.1), (0.085, -0.055, h / 2), (0.075, -0.05, 1.2)], 0.004, M("rubber"), 3); bx(0, -0.066, 1.15, 0.02, 0.03, 0.16, M("zinc"), 0.004)
    return cast(f"flagpole {h}", build)


def clock(h=3.6, time=(11, 8)):
    """A town clock on an iron post, two lit faces (-Y and +Y)."""
    def build():
        iron = M("iron")
        turned([(0.24, -0.02), (0.24, 0.05), (0.20, 0.08), (0.20, 0.14), (0.15, 0.18), (0.135, 0.24)], iron, 12); turned([(0.135, 0.24), (0.120, 0.70), (0.125, 0.92)], iron, 16, 8, 0.10)
        turned([(0.125, 0.92), (0.155, 0.95), (0.155, 0.99), (0.09, 1.04), (0.075, 1.10), (0.088, 1.13), (0.070, 1.16), (0.060, h * 0.62), (0.048, h - 0.72), (0.075, h - 0.70), (0.082, h - 0.66), (0.050, h - 0.60), (0.050, h - 0.55), (0.105, h - 0.50), (0.12, h - 0.44)], iron, 14)
        R, zc = 0.40, h
        lie(turned([(R - 0.03, -0.13), (R + 0.02, -0.125), (R + 0.035, -0.10), (R + 0.012, -0.075), (R + 0.012, 0.075), (R + 0.035, 0.10), (R + 0.02, 0.125), (R - 0.03, 0.13)], iron, 28, cap=False), "-y", (0, 0, zc))
        for s, face in ((-1, "-y"), (1, "+y")):
            n = 24; b = lib.mesh([(0, 0, 0)] + [(R * math.cos(a) * 0.95, 0, R * math.sin(a) * 0.95) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)], _tag("lit", "clock"), "Face", loc=(0, s * 0.118, zc))
            t = b.data.uv_layers.new(name="Tile")
            for l in b.data.loops:
                p = b.data.vertices[l.vertex_index].co; t.data[l.index].uv = (0.5 - s * p.x / R / 2, 0.5 + p.z / R / 2)
            b["own"] = True
            hh, mm = time; hour, minute = math.radians((hh % 12 + mm / 60) * 30), math.radians(mm * 6)
            for a, l, w in ((hour, 0.215, 0.026), (minute, 0.315, 0.017)):
                u, v = Vector((-s * math.sin(a), 0, math.cos(a))), Vector((-s * math.cos(a), 0, -math.sin(a))); o, y = Vector((0, s * (0.130 if l < 0.3 else 0.136), zc)), Vector((0, s * 0.004, 0))
                mesh([o - u * 0.06 - v * w * 0.5, o - u * 0.06 + v * w * 0.5, o + u * l * 0.8 + v * w * 0.7, o + u * l, o + u * l * 0.8 - v * w * 0.7], [(0, 1, 2, 3, 4)], M("rubber"), "Hand")
            lie(turned([(0.022, 0), (0.022, 0.012), (0.01, 0.016)], M("bronze"), 10), face, (0, s * 0.125, zc))
        turned([(0.10, R - 0.01), (0.11, R + 0.05), (0.06, R + 0.09), (0.03, R + 0.12), (0.045, R + 0.155), (0.03, R + 0.19), (0.006, R + 0.27)], iron, 10, loc=(0, 0, zc))
        for s in (-1, 1):                                      # scrolls under the drum
            rod([(s * 0.05, 0, h - 0.62), (s * 0.16, 0, h - 0.60), (s * 0.24, 0, h - 0.52), (s * 0.26, 0, h - 0.42), (s * 0.22, 0, h - 0.40), (s * 0.20, 0, h - 0.46)], [0.014, 0.014, 0.013, 0.012, 0.010, 0.008], iron, 5)
    return cast(f"clock {h} {time}", build)


def drinking_fountain():
    def build():
        st, br = M("stone"), M("bronze")
        turned([(0.27, -0.02), (0.27, 0.10), (0.235, 0.12), (0.16, 0.16), (0.13, 0.22), (0.12, 0.55), (0.135, 0.62), (0.19, 0.70), (0.265, 0.77), (0.285, 0.82), (0.285, 0.865), (0.255, 0.87), (0.20, 0.835), (0.10, 0.815), (0.0, 0.81)], st, 20)
        turned([(0.035, 0.81), (0.03, 0.86), (0.05, 0.875), (0.055, 0.90), (0.028, 0.93), (0.022, 0.97), (0.012, 0.985)], br, 12)
        rod([(0, 0, 0.93), (0, -0.05, 0.95), (0, -0.08, 0.94)], 0.010, br, 6)
        bx(0, -0.118, 0.33, 0.13, 0.02, 0.13, br, 0.005); bolt(0, -0.128, 0.395, 0.018, br, "-y", 0.02); bx(0, -0.36, -0.01, 0.42, 0.26, 0.09, st, 0.016)
        leaves_on(0.10, -0.06, 0.842, 0.18, "fallen", 3)
    return cast("fountain", build)


# ---------------------------------------------------------------- larger things
def planter(kind="square", plant="shrub", seed=0):
    def build():
        if kind == "square":
            for x, y, w, d in ((0, -0.42, 0.92, 0.08), (0, 0.42, 0.92, 0.08), (-0.42, 0, 0.08, 0.78), (0.42, 0, 0.08, 0.78)):
                bx(x, y, 0, w, d, 0.52, M("stone"), 0.012)
            for x, y, w, d in ((0, -0.42, 1.0, 0.14), (0, 0.42, 1.0, 0.14), (-0.42, 0, 0.14, 0.72), (0.42, 0, 0.14, 0.72)):
                bx(x, y, 0.50, w, d, 0.075, M("stone"), 0.014)
            grid(lambda u, v: ((u - 0.5) * 0.78, (v - 0.5) * 0.78, 0.50 + 0.03 * math.sin(u * 7 + seed) * math.cos(v * 6)), 5, 5, M("earth"), "Earth")
        else:
            turned([(0.24, 0), (0.25, 0.04), (0.29, 0.06), (0.36, 0.50), (0.42, 0.53), (0.42, 0.60), (0.37, 0.61), (0.36, 0.55), (0.0, 0.54)], M("stone"), 18)
    out = cast(f"planter {kind} {seed}", build)
    if plant:
        out += _turned(shrub(0.95, seed), 40 * seed, (0, 0, 0.52))
    return out


def cafe_table():
    def build():
        c = M("iron")
        turned([(0.02, 0.012), (0.24, 0.0), (0.245, 0.012), (0.10, 0.05), (0.035, 0.075), (0.024, 0.11), (0.030, 0.36), (0.022, 0.40), (0.022, 0.66), (0.06, 0.70), (0.12, 0.712)], c, 12)
        turned([(0.02, 0.710), (0.335, 0.712), (0.345, 0.720), (0.345, 0.735), (0.335, 0.741), (0.0, 0.741)], P("black"), 22, smooth=30)
        with fine(25):
            turned([(0.045, 0.741), (0.048, 0.765), (0.044, 0.767), (0.02, 0.746)], P("white"), 10, loc=(0.10, -0.06, 0)); leaves_on(-0.10, 0.06, 0.745, 0.22, "fallen", 6)
    return cast("cafe table", build)


def cafe_chair(colour="green"):
    """A slatted folding chair, facing -Y."""
    def build():
        c, w = P(colour), P("brown")
        for s in (-1, 1):
            x = s * 0.20
            rod([(x, 0.24, 0.0), (x, -0.06, 0.40), (x, -0.20, 0.445)], 0.010, c, 5); rod([(x * 0.94, -0.23, 0.0), (x * 0.94, 0.12, 0.44), (x * 0.94, 0.21, 0.64), (x * 0.94, 0.255, 0.86)], 0.010, c, 5)
        for y in (-0.19, -0.115, -0.04, 0.035, 0.11):
            bx(0, y, 0.448, 0.42, 0.062, 0.016, w, 0.004)
        for y, z in ((0.205, 0.61), (0.232, 0.70), (0.258, 0.79)):
            o = bx(0, y, z, 0.40, 0.014, 0.062, w, 0.004); o.rotation_euler.x = -0.28
        rod([(-0.19, -0.16, 0.10), (0.19, -0.16, 0.10)], 0.007, c, 5); rod([(-0.20, 0.17, 0.10), (0.20, 0.17, 0.10)], 0.007, c, 5)
    return cast("cafe chair " + colour, build)


def cafe(chairs=2, seed=0):
    """A table with its chairs tipped against it for the night."""
    rng = random.Random(seed); out = cafe_table()
    for i in range(chairs):
        o = cafe_chair(rng.choice(["green", "burgundy"])); C.view_layer.update()
        if i < 2:                                              # tipped forward on its front feet, seat under the top, back on the rim
            m = Matrix.Rotation(math.radians(180 * i + 20 * seed + rng.uniform(-4, 4)), 4, "Z") @ Matrix.Translation((0, -0.318, 0)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.radians(32), 4, "X") @ Matrix.Translation((0, 0.23, 0))
        else:                                                  # any more stand to one side
            m = Matrix.Rotation(math.radians(90 + 180 * (i % 2) + 20 * seed + rng.uniform(-20, 20)), 4, "Z") @ Matrix.Translation((0, -0.78, 0)) @ Matrix.Rotation(math.pi + rng.uniform(-0.4, 0.4), 4, "Z")
        for q in o:
            q.matrix_world = m @ q.matrix_world
        out += o
    return out


def skip(colour="orange", full=True):
    """A builder's skip, 3.6 by 1.7."""
    def build():
        c = P(colour); L, W, H, l, w = 1.80, 0.86, 1.18, 1.05, 0.74
        lo, hi = [(-l, -w), (l, -w), (l, w), (-l, w)], [(-L, -W), (L, -W), (L, W), (-L, W)]
        for k, off in ((1, 0.0), (-1, 0.03)):                  # outer skin, inner skin
            v = [(x - math.copysign(off, x), y - math.copysign(off, y), 0.10 + off) for x, y in lo] + [(x - math.copysign(off, x), y - math.copysign(off, y), H) for x, y in hi]
            mesh(v, [((i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4))[::k] for i in range(4)] + [(3, 2, 1, 0)[::k]], c, "Skin", smooth=20)
        for a, b, ww, dd in ((0, -W, 2 * L + 0.10, 0.09), (0, W, 2 * L + 0.10, 0.09), (-L, 0, 0.09, 2 * W), (L, 0, 0.09, 2 * W)):
            bx(a, b, H - 0.045, ww, dd, 0.085, c, 0.012)
        for s in (-1, 1):
            for x in (-0.95, -0.32, 0.32, 0.95):               # ribs
                o = 1 if x > 0 else -1; rod([(x * 0.98, s * (w + 0.02), 0.12), (x, s * (W + 0.015), H - 0.05)], 0.032, c, 4)
            bx(0, s * (w + 0.02), 0.08, 2 * l + 0.1, 0.07, 0.09, c, 0.010)
            for x in (-0.72, 0.72):                            # lifting pins
                rod([(x, s * (W - 0.02), 0.86), (x, s * (W + 0.14), 0.86)], 0.032, c, 8); rod([(x, s * (W + 0.13), 0.86), (x, s * (W + 0.155), 0.86)], 0.050, c, 8)
        for x in (-0.8, 0.8):
            bx(x, 0, -0.01, 0.12, 1.5, 0.12, M("wood"), 0.010)
        for s, f in ((-1, "-y"), (1, "+y")):                   # reflective strip between the middle ribs, on the slope
            q = pic(0, 0, -0.035, 0.54, 0.07, "hazard", f); C.view_layer.update()
            q.matrix_world = Matrix.Translation((0, s * (w + (W - w) * (0.90 - 0.10) / (H - 0.10) + 0.006), 0.90)) @ Matrix.Rotation(-s * math.atan2(W - w, H - 0.10), 4, "X") @ q.matrix_world
        if full:
            rng = random.Random(3)
            grid(lambda u, v: ((u - 0.5) * 3.35, (v - 0.5) * 1.60, 0.86 + 0.34 * math.sin(math.pi * u) * math.sin(math.pi * v) + 0.07 * math.sin(u * 17) * math.cos(v * 11 + u * 5)), 12, 7, M("earth"), "Rubble", smooth=40)
            for _ in range(26):
                x, y = rng.uniform(-1.4, 1.4), rng.uniform(-0.62, 0.62); z = 0.88 + 0.32 * math.sin(math.pi * (x / 3.35 + 0.5)) * math.sin(math.pi * (y / 1.6 + 0.5))
                o = bx(0, 0, -0.05, rng.uniform(0.10, 0.30), rng.uniform(0.08, 0.2), rng.uniform(0.06, 0.12), M("stone"), 0.010); o.location = (x, y, z); o.rotation_euler = (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 3))
            for k in range(6):
                x, y = rng.uniform(-1, 1), rng.uniform(-0.4, 0.4); o = bx(0, 0, 0, rng.uniform(1.2, 2.1), rng.uniform(0.07, 0.16), 0.03, M("wood"), 0.004); o.location = (x, y, 1.18 + 0.03 * k); o.rotation_euler = (rng.uniform(-0.2, 0.2), rng.uniform(-0.28, 0.28), rng.uniform(-0.7, 0.7))
            def tarp_(u, v):
                x, y = 0.55 + u * 1.32, (v - 0.5) * 2.0; e = abs(y) > 0.86; z = 1.24 + 0.17 * math.sin(math.pi * v) * (1 - u * 0.7) + 0.03 * math.sin(u * 13 + v * 9)
                return (x, max(-0.93, min(0.93, y)), z - max(0, abs(y) - 0.86) * 3.2 + 0.02 * math.sin(u * 20))
            grid(tarp_, 12, 12, M("cloth"), "Sheet")
    return cast(f"skip {colour} {full}", build)


def dumpster(colour="green", shut=0.7):
    """A shop's wheeled bin, 1.85 wide, 1.3 high, its lids toward -Y."""
    def build():
        c = P(colour); w = 0.92
        sec = [(-0.42, 0.16), (0.46, 0.16), (0.50, 1.28), (-0.50, 1.02), (-0.50, 0.62)]; k = len(sec)
        v = [(s * w, y, z) for s in (-1, 1) for y, z in sec]
        mesh(v, [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k) if i != 2], c, "Bin", smooth=20)
        for s in (-1, 1):
            for x in (-0.6, -0.2, 0.2, 0.6):
                if s < 0:
                    bx(x, -0.485, 0.22, 0.05, 0.05, 0.74, c, 0.006)
            bx(s * (w + 0.045), 0, 0.62, 0.09, 0.80, 0.12, c, 0.010); bx(s * (w + 0.09), 0, 0.64, 0.02, 0.62, 0.08, M("rubber"), 0.004)
            strap([(-0.52, 1.02), (0.52, 1.285)], 0.06, 0.05, c, s * w)
        bx(0, -0.52, 0.97, 2 * w + 0.06, 0.06, 0.07, c, 0.008); bx(0, 0.51, 1.235, 2 * w + 0.06, 0.06, 0.07, c, 0.008)
        for i, x in enumerate((-w / 2, w / 2)):                # two plastic lids, one not quite shut
            lift = 0.0 if i == 0 else 1 - shut
            a = math.atan2(0.265, 1.02) + lift * 0.9
            o = bx(0, 0, 0, w - 0.03, 1.10, 0.035, M("rubber"), 0.010); o.matrix_world = Matrix.Translation((x, 0.51, 1.315)) @ Matrix.Rotation(a, 4, "X") @ Matrix.Translation((0, -0.55, 0))
            for dx in (-0.25, 0, 0.25):
                o = bx(0, 0, 0.033, 0.05, 0.95, 0.018, M("rubber"), 0.006); o.matrix_world = Matrix.Translation((x + dx, 0.51, 1.315)) @ Matrix.Rotation(a, 4, "X") @ Matrix.Translation((0, -0.55, 0)) @ o.matrix_world
        rod([(-w, 0.53, 1.325), (w, 0.53, 1.325)], 0.014, M("zinc"), 6)
        for x in (-0.75, 0.75):
            for y in (-0.33, 0.36):
                lie(turned([(0.03, -0.024), (0.066, -0.024), (0.070, -0.012), (0.070, 0.012), (0.066, 0.024), (0.03, 0.024)], M("rubber"), 12), "+x", (x, y, 0.070)); bx(x, y, 0.12, 0.09, 0.09, 0.045, M("zinc"), 0.004)
                for s in (-1, 1):
                    bx(x + s * 0.034, y, 0.05, 0.006, 0.05, 0.08, M("zinc"), 0)
        rng = random.Random(4)
        for k, (x, y, z, r) in enumerate(((0.46, 0.05, 1.08, 0.24), (0.70, -0.18, 1.02, 0.20))):
            _sack(x, y, z - 0.12, r, k)
        with fine(30):
            pic(-0.42, -0.5005, 0.70, 0.40, 0.20, "litter"); pic(0.42, -0.5005, 0.68, 0.15, 0.21, "bill")
    return cast(f"dumpster {colour} {shut}", build)


def _sack(x, y, z, r, seed, m=None):
    """A tied rubbish sack."""
    rng = random.Random(seed); n, v, rows = 18, [], ((0.0, 0.60), (0.03, 0.88), (0.16, 0.99), (0.34, 1.02), (0.52, 0.95), (0.68, 0.80), (0.82, 0.56), (0.93, 0.27), (1.0, 0.10), (1.07, 0.13), (1.20, 0.24))
    ph = [rng.uniform(0, 6) for _ in range(5)]
    for j, (t, q) in enumerate(rows):
        for k in range(n):
            a = 2 * math.pi * k / n; pull = max(0, t - 0.35)      # pleats gather toward the knot; what is inside pushes out below
            w = r * q * (1 + 0.09 * math.sin(2 * a + ph[0]) + 0.06 * math.sin(3 * a + ph[1] + t * 4) + (0.20 * pull + 0.035) * (1 if k % 2 else -1) * (0.6 + 0.4 * math.sin(a * 2 + ph[2])) + rng.uniform(-0.035, 0.035) * (0 < j < 8))
            v.append((x + w * math.cos(a) + 0.16 * r * t * math.cos(ph[3]), y + w * math.sin(a) * 0.92 + 0.16 * r * t * math.sin(ph[3]), z + r * 1.5 * t * (1 + (0.03 * math.sin(3 * a + ph[4]) if 0 < j < 7 else 0))))
    return mesh(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n)] + [tuple(range(n))[::-1]], m or M("rubber"), "Sack", smooth=42)


def sacks(n=3, seed=0):
    """Rubbish put out for the morning."""
    def build():
        rng = random.Random(seed)
        for i in range(n):
            a = 2.4 * i + seed; _sack(0.34 * math.cos(a) * (i > 0), 0.30 * math.sin(a) * (i > 0), 0, rng.uniform(0.24, 0.32), seed * 7 + i)
        leaves_on(0.4, -0.35, 0.006, 0.4, "litter", seed)
    return cast(f"sacks {n} {seed}", build)


def _pallet(z=0.0, turn=0.0, seed=0, dx=0.0, dy=0.0):
    rng = random.Random(seed); n0 = len(C.scene.collection.objects); m = M("wood")
    for y in (-0.35, -0.175, 0, 0.175, 0.35):
        bx(rng.uniform(-0.005, 0.005), y, 0.122, 1.2, 0.10 if abs(y) != 0.175 else 0.08, 0.022, m, 0)
    for x in (-0.55, 0, 0.55):
        bx(x, 0, 0.10, 0.10, 0.80, 0.022, m, 0)
        for y in (-0.35, 0, 0.35):
            bx(x, y, 0.022, 0.10, 0.10, 0.078, m, 0)
    for y in (-0.35, 0, 0.35):
        bx(0, y, 0.0, 1.2, 0.10, 0.022, m, 0)
    _turned(list(C.scene.collection.objects[n0:]), turn, (dx, dy, z))


def pallets(n=4, seed=0):
    def build():
        rng = random.Random(seed)
        for i in range(n):
            _pallet(i * 0.145, rng.uniform(-5, 5), seed * 9 + i, rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03))
        n0 = len(C.scene.collection.objects); _pallet(0, 0, seed + 77)          # one stood against the pile
        m = Matrix.Translation((0.05, -0.56, 0.02)) @ Matrix.Rotation(math.radians(78), 4, "X") @ Matrix.Translation((0, 0.40, 0)); C.view_layer.update()
        for o in C.scene.collection.objects[n0:]:
            o.matrix_world = m @ o.matrix_world
    return cast(f"pallets {n} {seed}", build)


def _crate(w=0.60, d=0.42, h=0.34, open_=True, stamp=True):
    m = M("wood"); t = 0.014; k = 3
    bx(0, 0, 0, w - 0.03, d - 0.03, 0.014, m, 0)
    for i in range(k):
        z = 0.012 + i * (h - 0.012) / k; hh = (h - 0.012) / k - 0.012
        for s in (-1, 1):
            bx(0, s * (d / 2 - t / 2), z, w, t, hh, m, 0); bx(s * (w / 2 - t / 2), 0, z, t, d - 2 * t, hh, m, 0)
    for x in (-1, 1):
        for y in (-1, 1):
            bx(x * (w / 2 - 0.032), y * (d / 2 - 0.028), 0.01, 0.036, 0.028, h - 0.004, m, 0)
    if not open_:
        for i in range(4):
            bx(0, -d / 2 + (i + 0.5) * d / 4, h, w, d / 4 - 0.008, 0.014, m, 0)
    if stamp:
        pic(0, -d / 2 - 0.0015, 0.012 + (h - 0.012) / k, w * 0.52, (h - 0.012) / k - 0.012, "fish"); pic(0, d / 2 + 0.0015, 0.012 + (h - 0.012) / k, w * 0.52, (h - 0.012) / k - 0.012, "fish", "+y")


def crates(n=5, seed=0):
    def build():
        rng = random.Random(seed); at_ = [(0, 0, 0), (0.66, 0.05, 0), (0.05, 0.02, 0.36), (0.68, 0.03, 0.36), (0.34, 0.0, 0.72), (-0.64, 0.1, 0), (0.0, -0.52, 0)]
        for i, (x, y, z) in enumerate(at_[:n]):
            n0 = len(C.scene.collection.objects); _crate(open_=i in (n - 1,) or z == 0 and i > 4, stamp=i % 2 == 0)
            _turned(list(C.scene.collection.objects[n0:]), rng.uniform(-7, 7), (x - 0.33, y, z))
    return cast(f"crates {n} {seed}", build)


POLE = dict(h=9.0, wires=[(-1.0, 0, 8.62), (-0.55, 0, 8.62), (0.55, 0, 8.62), (1.0, 0, 8.62), (0.0, -0.14, 6.7)])


def utility_pole(transformer=True, h=9.0):
    """A tarred timber pole with a crossarm along x. Wires tie to POLE["wires"] (turn them with it); S.pole_ends(x, y, z, yaw) does that."""
    def build():
        w, z_ = M("wood"), M("zinc")
        turned([(0.165, -0.05), (0.160, 0.5), (0.140, h * 0.55), (0.110, h - 0.02), (0.075, h)], M("wood"), 10)
        for z in (h - 0.55, h - 1.15):
            bx(0, -0.135, z, 2.3 if z > h - 1 else 1.5, 0.10, 0.12, w, 0.008)
            for s in (-1, 1):
                rod([(s * 0.62, -0.135, z), (0, -0.115, z - 0.55)], 0.013, z_, 4)
        for x, y, z in POLE["wires"][:4]:
            turned([(0.012, h - 0.43), (0.012, h - 0.39), (0.045, h - 0.385), (0.034, h - 0.36), (0.050, h - 0.345), (0.030, h - 0.31), (0.030, h - 0.29), (0.012, h - 0.28)], P("brown"), 8, loc=(x, -0.135, 0))
        if transformer:
            turned([(0.20, h - 2.45), (0.225, h - 2.42), (0.225, h - 1.60), (0.235, h - 1.59), (0.235, h - 1.55), (0.10, h - 1.50), (0.0, h - 1.49)], P("grey"), 16, loc=(0, 0.42, 0))
            for z in (h - 2.3, h - 1.7):
                bx(0, 0.19, z, 0.10, 0.18, 0.06, z_, 0.004)
            for x in (-0.09, 0.09):
                turned([(0.028, h - 1.52), (0.040, h - 1.46), (0.026, h - 1.42), (0.038, h - 1.37), (0.02, h - 1.30)], P("brown"), 8, loc=(x, 0.38, 0)); rod([(x, 0.38, h - 1.30), (x * 3, 0.15, h - 0.9), (x * 6, -0.135, h - 0.36)], 0.006, M("rubber"), 3)
            with fine(40):
                for k in range(10):
                    a = math.radians(36 * k); b = (0.232 * math.cos(a), 0.42 + 0.232 * math.sin(a)); bx(*b, h - 2.35, 0.012, 0.012, 0.66, P("grey"), 0)
        rod([(0.10, -0.13, 0.05), (0.095, -0.115, 3.0), (0.08, -0.10, h - 1.3)], 0.022, z_, 5)
        bx(0, -0.20, 6.55, 0.30, 0.14, 0.38, P("grey"), 0.01)
        with fine(35):
            for k in range(14):
                s = 1 if k % 2 else -1; z = 2.6 + k * 0.38; rod([(s * 0.12, 0, z), (s * 0.27, 0, z), (s * 0.27, 0, z + 0.03)], 0.009, z_, 4)
            hoop(0.165, 1.9, 0.004, z_, 4, 12); pic(0, -0.168, 1.5, 0.15, 0.21, "bill"); pic(0.0, -0.1665, 2.2, 0.13, 0.165, "danger")
            for z in (0.4, 1.1, 1.8, 2.5):
                hoop(0.024, z, 0.005, z_, 3, 8, (0.099, -0.127))
    return cast(f"pole {transformer} {h}", build)


def pole_ends(x, y, z=None, yaw=0.0):
    """Where the wires of a utility_pole standing at x, y, z tie on, in the city's own metres."""
    r = math.radians(yaw); z = _ground(x, y) + 0.16 if z is None else z
    return [(x + math.cos(r) * a - math.sin(r) * b, y + math.sin(r) * a + math.cos(r) * b, z + c) for a, b, c in POLE["wires"]]


def cables(points, sag=0.035, r=0.011, twist=False):
    """A wire hung from point to point. sag: how far it drops, as a part of the span. Call it outside at(), or use the block's own metres."""
    p = _pts(points); out = []
    for a, b in zip(p, p[1:]):
        L = (b - a).length; n = max(5, min(12, int(L / 2.5)))
        pts = [a.lerp(b, t) - Vector((0, 0, 4 * sag * L * t * (1 - t))) for t in np.linspace(0, 1, n + 1)]
        o = rod(pts, r, M("rubber"), 3, caps=False, name="Street wire"); out.append(o)
        if twist:
            d = (b - a).normalized().cross(Vector((0, 0, 1))) * r * 2.4
            out.append(rod([q + d * (1 if i % 2 else -1) + Vector((0, 0, r)) for i, q in enumerate(pts)], r, M("rubber"), 3, caps=False, name="Street wire"))
    return out


def scaffold(w=2.4, h=6.3, sheeting=True, seed=0):
    """One bay against a wall: the wall is at y 0.75, the pavement stays open underneath. h: about the height of its top deck (6.3 is three decks). Stand bays side by side at x += w."""
    lifts = max(1, int(h / 2.05)); top = 2.35 + (lifts - 1) * 2.0
    def build():
        z_, rng = P("steel"), random.Random(seed); y0, y1, r = -0.62, 0.58, 0.024
        for x in (-w / 2, w / 2):
            for y in (y0, y1):
                rod([(x + rng.uniform(-0.01, 0.01), y, 0.03), (x, y, top + rng.uniform(1.12, 1.45))], r, z_, 7); bx(x, y, -0.005, 0.15, 0.15, 0.010, M("zinc"), 0); bx(x, y, -0.02, 0.45, 0.22, 0.035, M("wood"), 0.004)
        for k in range(1, lifts + 1):
            z = 2.35 + (k - 1) * 2.0
            for y in (y0, y1):
                rod([(-w / 2 - 0.12, y - 0.05, z), (w / 2 + 0.12, y - 0.05, z)], r, z_, 7)
                if y == y0:
                    for g in (0.5, 1.0):
                        rod([(-w / 2 - 0.1, y - 0.05, z + g), (w / 2 + 0.1, y - 0.05, z + g)], r, z_, 7)
            for x in (-w / 2 + 0.08, 0, w / 2 - 0.08):
                rod([(x, y0 - 0.16, z + 0.05), (x, y1 + 0.13, z + 0.05)], r, z_, 7)
            for i in range(5):
                bx(rng.uniform(-0.05, 0.05), y0 + 0.12 + i * 0.235, z + 0.075, w + 0.10, 0.222, 0.038, M("wood"), 0.004)
            bx(0, y0 + 0.02, z + 0.115, w, 0.032, 0.16, M("wood"), 0.004)
        for k in range(lifts):
            z = 0.3 + k * 2.0; s = 1 if (k + seed) % 2 else -1
            rod([(-s * w / 2, y0 + 0.05, z), (s * w / 2, y0 + 0.05, z + 2.0)], r, z_, 7)
        with fine(30):
            for k in range(1, lifts + 1):
                z = 2.35 + (k - 1) * 2.0
                for x in (-w / 2, w / 2):
                    for y in (y0, y1):
                        bx(x, y - 0.025, z - 0.035, 0.075, 0.11, 0.07, M("zinc"), 0.008); bolt(x + 0.035, y - 0.06, z, 0.010, M("zinc"), "x", 0.03)
            for s in (-1, 1):
                q = pic(s * w / 2, y0 - 0.027, 1.2, 0.10, 0.36, "hazard")
        if sheeting:                                           # debris sheet, tied at the lifts, blown in between
            z0, z1 = 2.5, top + 1.0; nv = lifts * 5
            def f(u, v):
                x = (u - 0.5) * (w + 0.04); z = z0 + (z1 - z0) * v; b = abs(math.sin(math.pi * v * lifts)) * (0.4 + 0.6 * abs(math.sin(math.pi * u * 2)))
                return (x, y0 - 0.20 - 0.13 * b * (1 if (int(v * lifts) + seed) % 2 else -0.35) - 0.018 * math.sin(u * 31 + v * 7), z + 0.03 * math.sin(u * 9) * (v < 0.02))
            grid(f, 16, nv, M("cloth"), "Sheet")
    return cast(f"scaffold {w} {h} {sheeting} {seed}", build)


def barrier(w=1.9, lamp_=True):
    """A plank barrier on two A-frames, an amber lamp on top."""
    def build():
        for x in (-w / 2 + 0.22, w / 2 - 0.22):
            for s in (-1, 1):
                rod([(x, s * 0.30, 0.0), (x, s * 0.02, 1.02)], 0.019, P("steel"), 4)
            rod([(x, -0.20, 0.36), (x, 0.20, 0.36)], 0.012, P("steel"), 4)
        for z in (0.80, 0.46):
            y = -0.075 if z > 0.6 else -0.165
            bx(0, y, z, w, 0.026, 0.19, P("white"), 0.004)
            for s, f in ((-1, "-y"), (1, "+y")):
                pic(-w / 4, y + s * 0.0145, z + 0.005, w / 2, 0.18, "stripes", f); pic(w / 4, y + s * 0.0145, z + 0.005, w / 2, 0.18, "stripes", f)
        if lamp_:
            for x in (-w / 2 + 0.22,):
                bx(x, -0.02, 1.02, 0.17, 0.10, 0.10, P("yellow"), 0.010); lie(turned([(0.075, -0.035), (0.092, -0.030), (0.092, 0.030), (0.075, 0.035)], P("yellow"), 14), "-y", (x, -0.02, 1.205))
                for s, a in ((1, "-y"), (-1, "+y")):
                    lie(turned([(0.078, 0.030), (0.070, 0.045), (0.035, 0.055), (0.0, 0.057)], M("amber"), 12), a, (x, -0.02, 1.205))
    out = cast(f"barrier {w} {lamp_}", build)
    return out


def road_works(L=3.6, W=1.5, lamps=True):
    """A hole somebody will finish on Monday: L by W on the road, barriers all round, a plate over the trench, spoil, a coil of duct."""
    def build():
        plate_ = [(-L * 0.30, 0.02), (L * 0.18, -0.05)]
        for i, (x, y) in enumerate(plate_):
            n0 = len(C.scene.collection.objects); bx(0, 0, 0.006, 1.5, 1.05, 0.022, M("drain"), 0.004)
            for a in (-0.5, 0, 0.5):
                for b in (-0.27, 0.27):
                    q = panel(a, b, 0.0290, 0.49, 0.52, I("tread"), "up")
            _turned(list(C.scene.collection.objects[n0:]), (-3, 4)[i], (x, y, 0.024 * i))
        def spoil(u, v):                                       # a heap in rings, steep on the side it was thrown from
            q, a_ = 1 - v, 2 * math.pi * u; w = 1 + 0.12 * math.sin(2 * a_ + 1) + 0.07 * math.sin(5 * a_)
            return (L * 0.36 + 0.56 * q * w * math.cos(a_), 0.15 + 0.50 * q * w * math.sin(a_), -0.012 + 0.36 * (1 - q) ** 0.9 * (1 + 0.10 * math.sin(3 * a_ + q * 6)) + (0.018 * math.sin(a_ * 7 + q * 21) if 0 < v < 1 else 0))
        grid(spoil, 18, 7, M("earth"), "Spoil", smooth=60)
        a = np.linspace(0, 2 * math.pi * 3, 40); rod([(-L * 0.10 + (0.36 + 0.02 * math.sin(k * 2.3)) * math.cos(k), 0.42 + (0.30 + 0.02 * math.cos(k * 1.7)) * math.sin(k) * 0.8, 0.075 + 0.020 * k / 2) for k in a], 0.028, P("orange"), 5)
        rod([(L * 0.36, 0.15, 0.30), (L * 0.42, -0.25, 1.10)], 0.017, M("wood"), 6)            # a shovel left standing in it
        strap([(-0.22, 1.08), (-0.27, 1.17)], 0.12, 0.02, M("wood"), L * 0.42)
    out = cast(f"road works {L} {W}", build)
    for y, yaw in ((-W / 2, 0), (W / 2, 180)):
        n = max(1, round(L / 2.0))
        for i in range(n):
            out += _turned(barrier(L / n - 0.06, lamps and i % 2 == 0), yaw + (2 if i % 2 else -2), (-L / 2 + (i + 0.5) * L / n, y, 0))
    for x, yaw in ((-L / 2 - 0.1, -90), (L / 2 + 0.1, 90)):
        out += _turned(barrier(W - 0.1, lamps), yaw, (x, 0, 0))
    if lamps:
        for x in (-L / 2 - 0.1, L / 2 + 0.1):
            out.append(light("point", (x, -0.35 if x < 0 else 0.35, 1.36), (1.0, 0.36, 0.04), 9, "night", 0.05, name="Works lamp"))
    return out


def stall(colour="green", seed=0):
    """A market stall shut for the night: frame up, canopy on, goods sheeted and roped. 2.4 by 1.5."""
    def build():
        z_, rng = P("steel"), random.Random(seed); w, d = 2.4, 1.4
        P4 = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        for x, y in P4:
            rod([(x, y, 0), (x, y, 2.10 if y < 0 else 2.35)], 0.019, z_, 7); turned([(0.045, 0), (0.045, 0.008), (0.02, 0.01)], z_, 8, loc=(x, y, 0))
        for (a, b), (c, e) in zip(P4, P4[1:] + P4[:1]):
            z0, z1 = [2.10 if q < 0 else 2.35 for q in (b, e)]; rod([(a, b, z0 - 0.02), (c, e, z1 - 0.02)], 0.017, z_, 7); rod([(a, b, 0.72), (c, e, 0.72)], 0.015, z_, 6)
        def roof(u, v):
            x, y = (u - 0.5) * (w + 0.30), -d / 2 - 0.28 + v * (d + 0.42); s = 0.045 * math.sin(math.pi * u * 2) ** 2 * (0.4 + 0.6 * math.sin(math.pi * v))
            return (x, y, 2.125 + 0.178 * (y + d / 2) - s + 0.012 * math.sin(u * 23 + v * 5))
        grid(roof, 16, 6, P("canvas"), "Canopy")
        n = 24; v = []                                         # scalloped edge
        for i in range(n + 1):
            u = i / n; x, y, z = roof(u, 0); v += [(x, y, z), (x, y - 0.008, z - 0.17 - 0.035 * abs(math.sin(math.pi * u * 8)))]
        mesh(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], P("canvas"), "Valance", smooth=60)
        bx(0, 0, 0.72, w, d - 0.06, 0.03, M("wood"), 0.004)
        lumps = [(-0.78, 0.10, 0.30, 0.24, 0.34), (-0.18, 0.12, 0.27, 0.27, 0.20), (0.36, 0.14, 0.22, 0.22, 0.42), (0.84, 0.05, 0.26, 0.30, 0.24)]
        def cover(u, v):                                       # sheet pulled tight over boxes and scales, falling past the counter's edge
            x, y = (u - 0.5) * 2.9, (v - 0.5) * 2.0; ex, ey = max(0, abs(x) - w / 2 - 0.05), max(0, abs(y) - d / 2 - 0.04); f = ex + ey
            top = 0.775 + max(0.0, *(hh * max(0, 1 - max(0, abs(x - a) - p) / 0.10) * max(0, 1 - max(0, abs(y - b) - q) / 0.14) for a, b, p, q, hh in lumps))
            k = min(1, f * 6)
            return (max(-w / 2 - 0.07, min(w / 2 + 0.07, x)) + (0.02 * math.sin(y * 19) if ex else 0), max(-d / 2 - 0.06, min(d / 2 + 0.06, y)) + (0.026 * math.sin(x * 14 + seed) if ey else 0), top * (1 - k) + 0.77 * k - f * 1.35)
        grid(cover, 26, 16, M("cloth"), "Cover", smooth=50)
        for i in (9, 18):                                      # ropes, lying in the cloth's own rows
            rod([Vector(cover(i / 26, j / 16)) + Vector((0, -0.006 if j < 4 else 0.006 if j > 12 else 0, 0.006)) for j in range(1, 16)], 0.008, P("cream"), 4)
        for i, (x, y) in enumerate(((-0.75, 0.05), (-0.10, 0.10), (0.6, 0.0))):
            n0 = len(C.scene.collection.objects); _crate(open_=True, stamp=i != 1); _turned(list(C.scene.collection.objects[n0:]), rng.uniform(-8, 8), (x, y, 0.0))
        with fine(30):
            leaves_on(0.3, -0.75, 0.006, 0.55, "litter", seed); leaves_on(-0.9, -0.6, 0.006, 0.5, "fallen", seed)
    return cast(f"stall {colour} {seed}", build)


def statue():
    """The harbour's fisherman, in oilskins with a lantern held up, on a granite plinth. His hat hides his face. 4.0 m in all."""
    def build():
        st, br = M("stone"), M("bronze")
        for w, z, h in ((2.0, -0.02, 0.18), (1.6, 0.16, 0.16)):
            bx(0, 0, z, w, w, h, st, 0.02)
        prism([(-0.55, -0.55), (0.55, -0.55), (0.55, 0.55), (-0.55, 0.55)], 0.32, 1.52, st, smooth=20, top=0.92); bx(0, 0, 0.32, 1.26, 1.26, 0.12, st, 0.03); bx(0, 0, 1.50, 1.20, 1.20, 0.07, st, 0.02); bx(0, 0, 1.57, 1.08, 1.08, 0.08, st, 0.03)
        pic(0, -0.541, 0.80, 0.70, 0.35, "plaque", tilt=-0.037)
        z0 = 1.65; prism([(0.40 * math.cos(a) * (1 + 0.08 * math.sin(3 * a)), 0.36 * math.sin(a)) for a in np.linspace(0, 6.283, 14, endpoint=False)], z0, z0 + 0.07, br, top=0.95)
        z0 += 0.06
        for s in (-1, 1):                                      # sea boots
            x = s * 0.125; y = -0.03 if s < 0 else 0.05
            v, f = _limb([Vector(p) for p in ((x, y, z0), (x, y, z0 + 0.10), (x, y, z0 + 0.42), (x * 0.9, y * 0.5, z0 + 0.70))], [0.085, 0.072, 0.092, 0.10], 10); mesh(v, f, br, "Boot", smooth=70)
            v, f = lib.ball((x * 1.06, y - 0.085, z0 + 0.035), 0.075, 6, 10, 0.62); mesh([(a, (b - y) * 1.45 + y, c) for a, b, c in v], f, br, "Foot", smooth=70)
        # the long coat: rings of an ellipse, folds that open out toward the hem, a belt, a cape over the shoulders
        def coat(a, z, rows=((0.44, 0.285, 0.240, 1.0), (0.48, 0.283, 0.238, 1.0), (0.62, 0.265, 0.215, 1.0), (0.80, 0.240, 0.188, 0.85), (0.98, 0.212, 0.162, 0.6), (1.04, 0.196, 0.150, 0.35), (1.10, 0.200, 0.152, 0.4), (1.25, 0.222, 0.166, 0.35), (1.40, 0.226, 0.160, 0.2), (1.50, 0.190, 0.138, 0.1), (1.57, 0.115, 0.105, 0.0), (1.62, 0.088, 0.090, 0.0))):
            j = max(0, min(len(rows) - 2, sum(z >= q[0] for q in rows) - 1)); (za, xa, ya, ka), (zb, xb, yb, kb) = rows[j], rows[j + 1]; t = max(0, min(1, (z - za) / (zb - za))); rx, ry, k = xa + (xb - xa) * t, ya + (yb - ya) * t, ka + (kb - ka) * t
            q = 1 + k * (0.075 * abs(math.sin(4.5 * a + 0.6)) ** 0.7 - 0.045 + 0.045 * math.sin(9 * a + 2 + z * 2.5) + 0.03 * math.sin(14 * a + z * 5)); sweep_ = 0.05 * max(0, 0.9 - z) * k      # wind from his right
            return (rx * q * math.cos(a) + sweep_, ry * q * math.sin(a) - 0.02 * max(0, z - 1.0), z0 + z)
        n, zs = 40, (0.44, 0.48, 0.62, 0.80, 0.98, 1.04, 1.10, 1.25, 1.40, 1.50, 1.57, 1.62)
        def rings(v, k):
            return [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k - 1) for i in range(n)]
        v = [coat(2 * math.pi * i / n, z) for z in zs for i in range(n)]; mesh(v, rings(v, len(zs)) + [tuple(range(n))[::-1]], br, "Coat", smooth=80)
        rod([Vector(coat(a, 1.04)) * 1.0 + Vector((0.012 * math.cos(a), 0.012 * math.sin(a), 0)) for a in np.linspace(0, 2 * math.pi, 25)], 0.017, br, 6, caps=False)
        v = []                                                 # cape: a short skirt from the collar over the shoulders
        for z, x, y, k in ((1.24, 0.292, 0.205, 1.0), (1.26, 0.294, 0.207, 1.0), (1.36, 0.276, 0.190, 0.7), (1.46, 0.232, 0.162, 0.4), (1.54, 0.158, 0.128, 0.15), (1.585, 0.108, 0.108, 0.0), (1.66, 0.118, 0.120, 0.0), (1.655, 0.095, 0.098, 0.0)):
            for i in range(n):
                a = 2 * math.pi * i / n; q = 1 + k * (0.05 * math.sin(7 * a + 1) + 0.028 * math.sin(12 * a)); v.append((x * q * math.cos(a), y * q * math.sin(a) - 0.015, z0 + z + 0.018 * k * math.sin(3 * a + 2)))
        mesh(v, rings(v, 8), br, "Cape", smooth=80)
        front = math.radians(-97); q = [Vector(coat(front, z)) + Vector((0, -0.006, 0)) for z in (0.45, 0.62, 0.80, 0.98, 1.10, 1.24)]
        mesh([p + Vector((s_, abs(s_) * 0.10, 0)) for p in q for s_ in (-0.024, 0.0, 0.024)], [(3 * i + k, 3 * i + k + 1, 3 * i + 4 + k, 3 * i + 3 + k) for i in range(5) for k in (0, 1)], br, "Placket", smooth=50)
        for z in (0.70, 0.88, 1.17):
            p = Vector(coat(front, z)); lie(turned([(0.014, 0), (0.014, 0.006), (0.008, 0.010)], br, 8), "-y", (p.x, p.y - 0.006, p.z))
        # arms: the right one raised with a lantern, the left on an oar; the sleeves crease at the elbow and end in turned cuffs
        def arm(ctrl, seed):
            p = [Vector(q) + Vector((0, 0, z0)) for q in ctrl]; pts, rs = [], []
            for i in range(17):
                t = i / 16 * (len(p) - 1); j = min(int(t), len(p) - 2); f_ = t - j; a, b = p[j], p[j + 1]; ta, tb = (p[min(j + 1, len(p) - 1)] - p[max(j - 1, 0)]) / 2, (p[min(j + 2, len(p) - 1)] - p[j]) / 2
                h0, h1, h2, h3 = 2 * f_ ** 3 - 3 * f_ ** 2 + 1, f_ ** 3 - 2 * f_ ** 2 + f_, -2 * f_ ** 3 + 3 * f_ ** 2, f_ ** 3 - f_ ** 2; pts.append(a * h0 + ta * h1 + b * h2 + tb * h3)
                u = i / 16; rs.append((0.094 - 0.030 * u) * (1 + 0.07 * math.sin(i * 2.4 + seed) * math.exp(-((u - 0.5) / 0.3) ** 2)) + (0.010 if i >= 15 else 0))
            v, f = _limb(pts, rs, 12); v = [Vector(q) + (pts[k // 12] - Vector(q)) * 0.10 * math.sin(k % 12 * 1.57 + k // 12) for k, q in enumerate(v)]; mesh(v, f, br, "Sleeve", smooth=70); return pts[-1], (pts[-1] - pts[-3]).normalized()
        def fist(c, bar):
            """A hand closed round a bar."""
            c, bar = Vector(c), Vector(bar).normalized(); out_ = Vector((0, -1, 0)); out_ = (out_ - bar * out_.dot(bar)).normalized(); s_ = bar.cross(out_)
            v, f = lib.ball((0, 0, 0), 1, 6, 10); mesh([c + bar * a * 0.046 + out_ * (b * 0.030 + 0.012) + s_ * d_ * 0.040 for a, b, d_ in v], f, br, "Palm", smooth=80)
            for k in range(4):
                w = bar * (0.036 - 0.024 * k); rod([c + w + s_ * 0.030 + out_ * 0.012, c + w + s_ * 0.036 + out_ * 0.040, c + w + s_ * 0.004 + out_ * 0.054, c + w - s_ * 0.026 + out_ * 0.040], [0.012, 0.0125, 0.012, 0.010], br, 6)
            rod([c - s_ * 0.03 + bar * 0.02, c - s_ * 0.036 + bar * 0.045 + out_ * 0.03, c - s_ * 0.008 + bar * 0.052 + out_ * 0.05], [0.014, 0.0125, 0.010], br, 6)
        e, d = arm([(0.13, 0.0, 1.44), (0.30, -0.06, 1.33), (0.43, -0.20, 1.50), (0.452, -0.29, 1.73)], 1); fist(e + d * 0.045, (1, 0, 0)); HL = e + d * 0.045
        e, d = arm([(-0.13, 0.0, 1.44), (-0.29, 0.03, 1.27), (-0.37, -0.10, 1.09), (-0.385, -0.235, 1.07)], 4); fist(e + d * 0.045, (0.02, 0.02, 1)); HO = e + d * 0.045
        up = Vector((0.022, 0.022, 1)); foot = HO - up * (HO.z - z0) + Vector((0, -0.02, 0)); foot.y -= 0.0; o = HO + Vector((0, -0.026, 0)); rod([o - up * (o.z - z0), o + up * 0.72], 0.020, br, 8)
        t = o + up * 0.70; v = [(a, b, c) for a, b, c in ((-0.022, 0, 0), (0.022, 0, 0), (0.075, 0.008, 0.16), (0.070, 0.016, 0.56), (0, 0.018, 0.60), (-0.070, 0.016, 0.56), (-0.075, 0.008, 0.16))]
        mesh([(t.x + x, t.y + y - 0.012, t.z + z) for x, y, z in v] + [(t.x + x, t.y + y + 0.012, t.z + z) for x, y, z in v], [tuple(range(7)), tuple(range(7, 14))[::-1]] + [(i, 7 + i, 7 + (i + 1) % 7, (i + 1) % 7) for i in range(7)], br, "Blade", smooth=40); rod([t, t + up * 0.5], [0.022, 0.012], br, 6)
        # head bowed into the shadow of his sou'wester: a nose, a full beard
        v, f = lib.ball((0, -0.045, z0 + 1.71), 0.096, 8, 12, 1.2); mesh(v, f, br, "Head", smooth=80)
        rod([(0, -0.130, z0 + 1.745), (0, -0.160, z0 + 1.695), (0, -0.140, z0 + 1.680)], [0.012, 0.021, 0.014], br, 7)
        n2, v = 16, []
        for j, (z, r_) in enumerate(((1.695, 0.088), (1.655, 0.096), (1.60, 0.088), (1.54, 0.062), (1.485, 0.022))):
            for i in range(n2):
                a = 2 * math.pi * i / n2; q = r_ * (1 + 0.10 * (1 if i % 2 else -1) * min(1, j / 2)); v.append((q * math.cos(a), -0.072 - 0.016 * j + q * 0.72 * math.sin(a), z0 + z + 0.012 * math.sin(i * 2.1)))
        mesh(v, [(j * n2 + i, j * n2 + (i + 1) % n2, (j + 1) * n2 + (i + 1) % n2, (j + 1) * n2 + i) for j in range(4) for i in range(n2)] + [tuple(4 * n2 + i for i in range(n2))], br, "Beard", smooth=50)
        n3, v = 24, []
        for z, r_, back in ((1.655, 0.200, 0.12), (1.668, 0.203, 0.12), (1.715, 0.150, 0.05), (1.750, 0.119, 0.0), (1.762, 0.121, 0.0), (1.770, 0.114, 0.0), (1.83, 0.106, 0.0), (1.875, 0.080, 0.0), (1.895, 0.030, 0.0)):
            for i in range(n3):
                a = 2 * math.pi * i / n3; b_ = max(0, math.sin(a)); fr = max(0, -math.sin(a)); wob = 0.010 * math.sin(3 * a + 1) if back > 0.1 else 0
                v.append((r_ * math.cos(a), r_ * math.sin(a) + back * b_ - 0.045, z0 + z - 0.10 * b_ * (back > 0.1) + wob - 0.012 * fr * (back > 0.1)))
        mesh(v, [(j * n3 + i, j * n3 + (i + 1) % n3, (j + 1) * n3 + (i + 1) % n3, (j + 1) * n3 + i) for j in range(8) for i in range(n3)] + [tuple(8 * n3 + i for i in range(n3))], br, "Hat", smooth=60)
        # his lantern
        x, y = HL.x, HL.y - 0.026; z = HL.z - 0.30
        rod([(x - 0.050, y, z + 0.10), (x - 0.056, y, z + 0.24), (x - 0.05, y, z + 0.30), (x + 0.05, y, z + 0.30), (x + 0.056, y, z + 0.24), (x + 0.050, y, z + 0.10)], 0.006, br, 5); turned([(0.062, -0.10), (0.066, -0.07), (0.045, -0.06)], br, 10, loc=(x, y, z)); turned([(0.045, 0.06), (0.066, 0.075), (0.04, 0.115), (0.025, 0.13)], br, 10, loc=(x, y, z)); turned([(0.044, -0.06), (0.052, 0.0), (0.044, 0.06)], M("lantern"), 10, loc=(x, y, z)); turned([(0.012, -0.05), (0.020, -0.02), (0.006, 0.03)], M("mantle"), 6, loc=(x, y, z))
        for k in range(4):
            a = math.radians(45 + 90 * k); rod([(x + 0.054 * math.cos(a), y + 0.054 * math.sin(a), z - 0.065), (x + 0.054 * math.cos(a), y + 0.054 * math.sin(a), z + 0.07)], 0.005, br, 4)
    out = cast("statue", build)
    out.append(light("point", (0.45, -0.46, 3.10), kelvin(2350), 45, "night", 0.05, name="Statue lantern"))
    return out


def tree_grate(w=1.3):
    """Iron grate round a tree: a square of four quarters, rings of slots, the hole in the middle 0.5 across."""
    def build():
        ir = M("drain")
        panel(0, 0, 0.002, w, w, M("earth"), "up")["own"] = False
        for a, b, c, d in ((0, -w / 2, w + 0.06, 0.06), (0, w / 2, w + 0.06, 0.06), (-w / 2, 0, 0.06, w - 0.06), (w / 2, 0, 0.06, w - 0.06)):
            bx(a, b, -0.01, c, d, 0.026, ir, 0.004)
        for r in (0.26, 0.34, 0.42, 0.50, 0.58):
            n = 28; v = [((r + q) * math.cos(a), (r + q) * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, n, endpoint=False) for q, z in ((-0.019, 0.004), (-0.019, 0.014), (0.019, 0.014), (0.019, 0.004))]
            mesh(v, [(4 * i + k, 4 * i + k + 1, 4 * ((i + 1) % n) + k + 1, 4 * ((i + 1) % n) + k) for i in range(n) for k in range(3)], ir, "Ring", smooth=40)
        for k in range(16):
            a = 2 * math.pi * k / 16; s = min(1 / max(abs(math.cos(a)), 1e-6), 1 / max(abs(math.sin(a)), 1e-6)) * (w / 2 - 0.02)
            rod([(0.25 * math.cos(a), 0.25 * math.sin(a), 0.005), (s * math.cos(a), s * math.sin(a), 0.005)], 0.012, ir, 4, caps=False)
        leaves_on(0.30, -0.25, 0.017, 0.6, "fallen", 2); leaves_on(-0.35, 0.3, 0.017, 0.5, "fallen", 5)
    return cast(f"grate {w}", build)


def puddle_leaves(points, seed=0):
    """Sparse wet leaves and litter on the ground at (x, y[, z]) places, flat, each its own turn and size. Points in the frame you are in, z of the ground there."""
    rng, out = random.Random(seed), []
    for p in _pts(points):
        n = rng.randrange(6); cell = "litter" if n == 5 else "fallen"; q = rng.uniform(0.35, 0.8)
        o = cast(f"leaves {n}", lambda: leaves_on(0, 0, 0.0055, 1.0, cell, n))
        for k in o:
            k["reach"] = 45.0; k.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(q, 4) @ Matrix.Translation((0, 0, 0.0055 * (1 / q - 1)))
        out += o
    return out


def _sandbag(x, y, turn, seed=0):
    """A small filled bag lying down: flat underneath, plump on top, pinched at its two sewn ends."""
    v, f = lib.ball((0, 0, 0), 1, 7, 14); q = []
    for a, b, c in v:
        e = abs(a); w = 1 - 0.30 * e ** 4; z = (0.062 + 0.052 * c * w + 0.006 * math.sin(a * 5 + b * 4 + seed)) if c > -0.35 else 0.0
        a, b = math.copysign(e ** 0.72, a) * 0.20, math.copysign(abs(b) ** 0.8, b) * 0.115 * w; q.append((x + a * math.cos(turn) - b * math.sin(turn), y + a * math.sin(turn) + b * math.cos(turn), z))
    return mesh(q, f, M("cloth"), "Sandbag", smooth=80)


def steam_vent(stack=True):
    """A utility company's vent over a hot pipe: an iron cover, and the striped chimney they stand on it. Steam is the game's (meta["steam"])."""
    def build():
        n = 28
        for o in manhole("rings", 0.36):
            pass
        if stack:
            turned([(0.40, 0.005), (0.40, 0.03), (0.33, 0.06), (0.30, 0.10), (0.215, 0.62), (0.20, 0.70)], P("orange"), 18)
            for i in range(5):
                turned([(0.20, 0.70 + i * 0.32), (0.20, 1.02 + i * 0.32)], P("white" if i % 2 == 0 else "orange"), 18)
            turned([(0.20, 2.30), (0.215, 2.30), (0.215, 2.34), (0.19, 2.34), (0.19, 2.0), (0.0, 2.0)], M("rubber"), 18)
            for k in range(3):
                a = math.radians(120 * k); _sandbag(0.44 * math.cos(a), 0.44 * math.sin(a), a + 1.3, k)
    return cast(f"steam {stack}", build)


def light_well(w=1.8, d=0.9, lit=True):
    """A basement window well at the foot of a wall (the wall at y 0, the well reaching to y -d): stone kerb, iron grille, a light left on below."""
    def build():
        st, ir = M("stone"), M("iron")
        for a, b, c, e in ((0, -d + 0.07, w, 0.14), (-w / 2 + 0.07, -d / 2, 0.14, d), (w / 2 - 0.07, -d / 2, 0.14, d)):
            bx(a, b, -0.02, c, e, 0.17, st, 0.016)
        if lit:                                                # a picture of the depth below: window, damp floor
            pic(0, -d / 2 + 0.06, 0.004, w - 0.24, d - 0.12, "well", "up", lit=True)
        else:
            mesh([(-w / 2 + 0.12, -d + 0.12, 0.004), (w / 2 - 0.12, -d + 0.12, 0.004), (w / 2 - 0.12, 0, 0.004), (-w / 2 + 0.12, 0, 0.004)], [(0, 1, 2, 3)], M("rubber"), "Below")
        n = int((w - 0.28) / 0.07)
        for i in range(n):
            bx(-w / 2 + 0.14 + (i + 0.5) * (w - 0.28) / n, -d / 2 + 0.06, 0.105, 0.012, d - 0.12, 0.030, ir, 0)
        for y in (-d + 0.30, -d / 2 + 0.1, -0.16):
            rod([(-w / 2 + 0.13, y, 0.115), (w / 2 - 0.13, y, 0.115)], 0.008, ir, 4)
        with fine(25):
            leaves_on(-w * 0.2, -d * 0.4, 0.139, 0.45, "fallen", 3)
    return cast(f"well {w} {d} {lit}", build)


def trench_strip(L=6.0, w=0.7, seed=0):
    """A mended trench along x: newer tar a finger proud, wavy edges, a bitumen seam run round it."""
    def build():
        import city
        rng = random.Random(seed); n = int(L / 0.35); tar = city._wet("Wet tar", "tar", (0.026, 0.027, 0.029))
        e = [[(-L / 2 + L * i / n, s * (w / 2 + rng.uniform(-0.025, 0.025))) for i in range(n + 1)] for s in (-1, 1)]
        v = [(x, y, 0.008) for k in e for x, y in k] ; mesh(v, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], tar, "Patch")
        for s, k in zip((-1, 1), e):
            q = [(x, y + s * a, z) for x, y in k for a, z in ((-0.016, 0.0088), (0.0, 0.0105), (0.018 + 0.006 * math.sin(x * 9), 0.0005))]
            mesh(q, [(3 * i + j, 3 * i + 3 + j, 3 * i + 4 + j, 3 * i + 1 + j) for i in range(n) for j in range(2)], M("rubber"), "Seam", smooth=80)
        for x in (-L / 2, L / 2):
            bx(x, 0, -0.005, 0.06, w + 0.05, 0.015, M("rubber"), 0.004)
    return cast(f"trench {L} {w} {seed}", build)


# ---------------------------------------------------------------- light things: things/*.py finish these, a block says loose(kind, x, y)
def cone():
    def build():
        o, w = P("orange"), P("white")
        n = 4; bx(0, 0, 0.0, 0.40, 0.40, 0.035, M("rubber"), 0.010)
        turned([(0.150, 0.030), (0.150, 0.045), (0.132, 0.055), (0.106, 0.22)], o, 18, cap=False); turned([(0.1075, 0.22), (0.082, 0.38)], w, 18, cap=False)
        turned([(0.0805, 0.38), (0.064, 0.48)], o, 18, cap=False); turned([(0.0655, 0.48), (0.050, 0.575)], w, 18, cap=False); turned([(0.0485, 0.575), (0.030, 0.69), (0.032, 0.70), (0.026, 0.71), (0.022, 0.70), (0.022, 0.60)], o, 18)
    return cast("cone", build)


def crate():
    return cast("crate", lambda: _crate(0.60, 0.42, 0.34, False, True))


def barrel(colour="teal"):
    def build():
        c = P(colour)
        turned([(0.280, 0.0), (0.292, 0.004), (0.292, 0.022), (0.284, 0.028), (0.284, 0.275), (0.296, 0.290), (0.296, 0.300), (0.284, 0.315), (0.284, 0.565), (0.296, 0.580), (0.296, 0.590), (0.284, 0.605), (0.284, 0.852), (0.292, 0.858), (0.292, 0.876), (0.280, 0.880), (0.272, 0.866), (0.0, 0.864)], c, 22)
        turned([(0.034, 0.864), (0.034, 0.878), (0.022, 0.882)], M("zinc"), 8, loc=(0.17, 0.08, 0)); turned([(0.020, 0.864), (0.020, 0.876), (0.012, 0.879)], M("zinc"), 8, loc=(-0.19, -0.06, 0))
        mesh([(0.27 * math.cos(a), 0.27 * math.sin(a), 0.001) for a in np.linspace(0, 6.283, 16, endpoint=False)], [tuple(range(16))[::-1]], c, "Foot")
    return cast("barrel " + colour, build)


def bag():
    return cast("bag", lambda: (_sack(0, 0, 0, 0.29, 5), rod([(0.05 * math.cos(a) + 0.034 * 0.3, 0.05 * math.sin(a), 0.445) for a in np.linspace(0, 6.283, 9)], 0.006, P("red"), 3, caps=False)) and None)


def board(name="chalk"):
    """A folding pavement sign, painted on both leaves."""
    def build():
        w, h, a = 0.62, 1.02, 0.21
        for s in (-1, 1):
            n0 = len(C.scene.collection.objects); f = "-y"
            for x in (-w / 2 + 0.022, w / 2 - 0.022):
                bx(x, 0, 0, 0.044, 0.026, h, P("brown"), 0.004)
            for z, t in ((0.13, 0.05), (h - 0.055, 0.055)):
                bx(0, 0, z, w - 0.088, 0.024, t, P("brown"), 0.004)
            bx(0, 0.002, 0.175, w - 0.084, 0.010, h - 0.225, P("black"), 0); pic(0, -0.0045, 0.18, w - 0.09, h - 0.24, name)
            m = Matrix.Rotation(0 if s < 0 else math.pi, 4, "Z") @ Matrix.Translation((0, -h * math.sin(a) - 0.012, 0)) @ Matrix.Rotation(-a, 4, "X"); C.view_layer.update()
            for o in C.scene.collection.objects[n0:]:
                o.matrix_world = m @ o.matrix_world
        zt = h * math.cos(a)
        for x in (-0.2, 0.2):
            rod([(x - 0.03, 0, zt - 0.004), (x + 0.03, 0, zt - 0.004)], 0.010, M("zinc"), 6)
            rod([(x * 1.35, -0.135, 0.42), (x * 1.35, 0, 0.385), (x * 1.35, 0.135, 0.42)], 0.004, M("zinc"), 3)
    return cast("board " + name, build)


# ---------------------------------------------------------------- green things
def shrub(h=1.0, seed=0):
    """A bush of cards standing on z 0."""
    def build():
        rng, q = random.Random(seed % 5), []
        for i in range(11):
            a = 2.4 * i + rng.uniform(-0.4, 0.4); r = 0.10 * (i > 2); w, k = 0.62 * rng.uniform(0.75, 1.1), rng.uniform(0.75, 1.05); lean = 0.10 + 0.045 * i
            f, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); p = f * r; up = (Vector((0, 0, 1)) + f * lean).normalized() * k
            q.append((p - s * w / 2, p + s * w / 2, p + s * w / 2 + up, p - s * w / 2 + up))
        cards(q, "shrub")
    out = cast(f"shrub {seed % 5}", build)
    C.view_layer.update()
    for o in out:
        o.matrix_world = o.matrix_world @ Matrix.Scale(h, 4)
    return out


def _grow(rng, p, d, L, r0, r1, n, wander=0.12, rise=0.0):
    """A limb: points and radii."""
    p, d, pts = Vector(p), Vector(d).normalized(), [Vector(p)]
    for i in range(n):
        d = (d + Vector((rng.gauss(0, wander), rng.gauss(0, wander), rng.gauss(0, wander) + rise / n))).normalized(); p = p + d * L / n; pts.append(p.copy())
    return pts, [r0 + (r1 - r0) * (i / n) ** 0.8 for i in range(n + 1)]


def _spray(rng, p, d, size, wide=0.9):
    """A card with its foot at p, growing along d, turned any way round."""
    d = Vector(d).normalized(); a = d.cross(Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))).normalized() * size * wide / 2
    p = Vector(p) - d * size * 0.06; u = d * size
    return (p - a, p + a, p + a + u, p - a + u)


HEIGHTS = dict(plane=10.5, lime=9.0, bare=9.5, pine=12.0)


def tree(kind="plane", h=None, seed=0, leaves=None, wall=None):
    """plane: broad, mottled bark. lime: egg-shaped, yellow. bare: nothing left. pine. h: height in metres.
    leaves: 0 none .. 1 all still on (0.45 for a plane, 0.6 for a lime). Four shapes of each; turn and scale them too.
    wall: metres to a building behind it, on the +Y side. The crown is grown flat on that side and stays clear of it."""
    pick = seed % 4; full = dict(plane=0.45, lime=0.6, bare=0.0, pine=1.0)[kind] if leaves is None else leaves
    k = (h or HEIGHTS[kind]) / HEIGHTS[kind]; d = None if wall is None else round((wall - 0.15) / k, 1)
    def build():
        n0 = len(C.scene.collection.objects)
        (_pine if kind == "pine" else _broad)(kind, pick, round(full, 1))
        if d:
            t, lim = min(0.5, d * 0.3), max(0.3, d)
            for o in C.scene.collection.objects[n0:]:
                for v in o.data.vertices:
                    if v.co.y > t:
                        v.co.y = t + (lim - t) * (1 - math.exp(-(v.co.y - t) / (lim - t)))
    out = cast(f"tree {kind} {pick} {round(full, 1)} {d}", build)
    C.view_layer.update()
    for o in out:
        o.matrix_world = o.matrix_world @ Matrix.Rotation(0 if d else seed * 2.1, 4, "Z") @ Matrix.Scale(k, 4)
    return out


def _broad(kind, seed, full):
    rng = random.Random(f"{kind}{seed}"); H = HEIGHTS[kind]; bark = M("bark") if kind != "lime" else M("rough_bark")
    limbs, twigs, sets = [], [], {"plane": [], "plane2": [], "lime": [], "twig": []}
    r = 0.20 if kind != "lime" else 0.165
    fork = 3.3 if kind != "lime" else 2.8
    # trunk: roots that spread, a lean, a leader that wanders up into the crown
    lean = Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 1))
    low, _ = _grow(rng, (0, 0, -0.06), lean, fork, r, r, 5, 0.03)
    top, _ = _grow(rng, low[-1], (low[-1] - low[-2]), H * 0.80 - fork, r, r, 6, 0.13, 0.25)
    pts = [low[0], low[0].lerp(low[1], 0.18), low[0].lerp(low[1], 0.5)] + low[1:] + top[1:]; n = len(pts)
    rs = [r * 1.75, r * 1.32, r * 1.10] + [r * (1.0 - 0.05 * i) for i in range(5)] + [r * (0.70 - 0.105 * i) for i in range(6)]
    v, f = _limb(pts, rs, 10, True)
    for i in range(20):                                        # uneven foot
        v[i] = v[i] + Vector((v[i].x, v[i].y, 0)) * (0.16 * math.sin(i * 1.9 + seed) if i < 10 else 0.07 * math.sin(i * 1.9 + seed))
    mesh(v, f, bark, "Trunk", smooth=75)
    trunk = pts
    def on(t):
        q = t * (len(trunk) - 1); i = min(int(q), len(trunk) - 2); return trunk[i].lerp(trunk[i + 1], q - i)
    count = 8 if kind != "lime" else 10; a = rng.uniform(0, 6)
    def tips(p, d, size, dense):
        """What hangs at the end of a twig."""
        for _ in range(dense):
            e = (Vector(d).normalized() + Vector((rng.gauss(0, 0.42), rng.gauss(0, 0.42), rng.gauss(0.05, 0.35)))).normalized()
            if rng.random() < full:
                c = "lime" if kind == "lime" else ("plane" if rng.random() < 0.45 * full + 0.25 else "plane2")
            else:
                c = "twig"
            sets[c].append(_spray(rng, p, e, size * rng.uniform(0.8, 1.2)))
    for i in range(count):
        t = i / (count - 1); a += 2.39996 + rng.uniform(-0.3, 0.3)
        z = (fork - 0.35) + (H * 0.70 - fork) * t; p = min((on(q / 60) for q in range(61)), key=lambda q: abs(q.z - z))
        tilt = (0.55 + 0.45 * t) if kind != "lime" else (0.75 + 0.5 * t); L = (H * 0.40 * (1 - 0.45 * t)) * rng.uniform(0.85, 1.12) if kind != "lime" else H * (0.24 + 0.10 * math.sin(math.pi * min(1, t + 0.15))) * rng.uniform(0.9, 1.1)
        d = Vector((math.cos(a), math.sin(a), tilt)); q, rr = _grow(rng, p, d, L, r * (0.50 - 0.22 * t), 0.022, 6, 0.13, 0.35); limbs.append((q, rr, 6))
        for k in (2, 3, 4, 5, 6):                              # branches off the limb
            for s in ((-1, 1) if k in (3, 5) else (rng.choice((-1, 1)),)):
                e = (q[k] - q[k - 1]).normalized(); side = e.cross(Vector((0, 0, 1))).normalized() * s; dd = (e * 0.75 + side * rng.uniform(0.6, 1.0) + Vector((0, 0, rng.uniform(-0.1, 0.45)))) if k < 6 else e
                l2 = L * rng.uniform(0.26, 0.40) * (1.1 - 0.08 * k); q2, r2 = _grow(rng, q[k], dd, l2, rr[k] * 0.62, 0.011, 3, 0.17, 0.2); limbs.append((q2, r2, 4))
                tips(q2[-1], q2[-1] - q2[-2], 1.25 if kind != "lime" else 1.0, 2); tips(q2[2], q2[2] - q2[0], 1.15 if kind != "lime" else 0.95, 1)
                for m_ in range(3 if kind != "lime" else 2):
                    g = rng.randrange(1, 4); dd2 = (q2[g] - q2[g - 1]).normalized() + Vector((rng.gauss(0, 0.6), rng.gauss(0, 0.6), rng.gauss(0.1, 0.4))); twigs.append(_grow(rng, q2[g], dd2, rng.uniform(0.5, 0.95), 0.009, 0.003, 2, 0.15))
    e = trunk[-1]; tips(e, e - trunk[-2], 1.3, 4)
    soup_ = lambda items, sides, name: _soup([_limb(q, rr, s or sides, False) for q, rr, *o in items for s in [o[0] if o else sides]], bark, name)
    soup_(limbs, 5, "Limbs")
    with fine(50):
        soup_(twigs, 3, "Twigs")
    for c, q in sets.items():
        if q:
            cards(q, c)


def _soup(pieces, m, name):
    v, f = [], []
    for a, b in pieces:
        n = len(v); v += a; f += [tuple(i + n for i in q) for q in b]
    return mesh(v, f, m, name, smooth=80)


def _pine(kind, seed, full):
    rng = random.Random(f"pine{seed}"); H = HEIGHTS["pine"]; bark = M("rough_bark"); limbs, twigs, big, small = [], [], [], []
    pts, _ = _grow(rng, (0, 0, -0.06), (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 1), H, 1, 1, 9, 0.02, 0.1); rs = [0.24] + [0.165 * (1 - i / 9.3) + 0.012 for i in range(1, 10)]
    v, f = _limb(pts, rs, 9); mesh(v, f, bark, "Trunk", smooth=75)
    at_ = lambda z: min((pts[i].lerp(pts[i + 1], k / 8) for i in range(9) for k in range(8)), key=lambda q: abs(q.z - z))
    z, a = 2.5, rng.uniform(0, 6)
    while z < H - 0.5:
        reach = min(2.9, (H - z) * 0.36 + 0.25) * (1 if z > 3.4 else 0.75); n = 5 if z < H * 0.75 else 4
        for i in range(n):
            a += 2 * math.pi / n + rng.uniform(-0.25, 0.25); L = reach * rng.uniform(0.7, 1.12)
            if rng.random() < (0.22 if z < 4.5 else 0.05):     # lost branches leave a stub
                twigs.append(_grow(rng, at_(z), (math.cos(a), math.sin(a), 0.1), 0.35, 0.02, 0.012, 2, 0.1)); continue
            q, rr = _grow(rng, at_(z), (math.cos(a), math.sin(a), 0.20 if z > H * 0.6 else -0.05), L, 0.030 * (0.5 + L / 4), 0.007, 4, 0.05, 0.12); limbs.append((q, rr))
            for k in range(1, 5):                              # flat sprays along it, drooping a little
                d = (q[k] - q[k - 1]).normalized(); s = d.cross(Vector((0, 0, 1))).normalized(); w = min(1.25, 0.45 + L * 0.36) * (1.1 - 0.12 * k)
                for g in (-1, 1):
                    e = (d * 0.8 + s * g * 0.75 + Vector((0, 0, rng.uniform(-0.28, 0.05)))).normalized(); b = (s * 0.75 - d * g * 0.8 + Vector((0, 0, rng.uniform(-0.25, 0.25)))).normalized() * w * 0.42; p = q[k] - e * 0.05
                    (big if k < 3 else small).append((p - b, p + b, p + b + e * w, p - b + e * w))
            d = (q[-1] - q[-2]).normalized(); big.append(_spray(rng, q[-1] - d * 0.25, d, min(1.0, 0.4 + L * 0.3), 0.8))
        z += 0.52 + 0.012 * (H - z) + rng.uniform(-0.08, 0.08)
    for k in range(5):
        small.append(_spray(rng, pts[-1] - Vector((0, 0, 0.55)), (math.cos(k * 1.26) * 0.35, math.sin(k * 1.26) * 0.35, 1), 0.75, 0.8))
    _soup([_limb(q, rr, 4, False) for q, rr in limbs], bark, "Limbs")
    with fine(50):
        if twigs:
            _soup([_limb(q, rr, 4, True) for q, rr in twigs], bark, "Stubs")
    cards(big, "pine"); cards(small, "pine2")


def hedge(points, h=1.1, w=0.62):
    """A clipped hedge along (x, y[, z]) points."""
    def unit(seed):
        rng, L, q = random.Random(seed), 1.6, []
        bx(L / 2, 0, 0.12, L, 0.36, 0.74, M("rubber"), 0)          # the dark inside
        for s in (-1, 1):
            for i in range(4):
                for j in range(3):
                    c = Vector((L * (i + 0.5) / 4 + rng.uniform(-0.06, 0.06), s * (0.27 + rng.uniform(-0.02, 0.045)), 0.20 + j * 0.34 + rng.uniform(-0.04, 0.04))); a, b = 0.36, 0.32
                    u, v = Vector((1, rng.uniform(-0.18, 0.18), rng.uniform(-0.15, 0.15))) * a, Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.20, 0.20) - 0.02 * s, 1)) * b; q.append((c - u - v, c + u - v, c + u + v, c - u + v))
        for i in range(5):
            for j in (-1, 1):
                c = Vector((L * (i + 0.5) / 5, j * 0.14 + rng.uniform(-0.03, 0.03), 1.02 + rng.uniform(-0.03, 0.035))); u, v = Vector((0.32, 0, rng.uniform(-0.09, 0.09))), Vector((0, 0.24, rng.uniform(-0.12, 0.12))); q.append((c - u - v, c + u - v, c + u + v, c - u + v))
        cards(q, "hedge", "Hedge")
    pts, out = _divide(points, 1.6), []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        o = _span(cast(f"hedge {i % 3}", lambda: unit(i % 3)), a, b, 1.6)
        for k in o:
            k.matrix_world = k.matrix_world @ Matrix.Diagonal((1, w / 0.62, h / 1.08, 1))
        out += o
    for e, a in ((pts[0], pts[1]), (pts[-1], pts[-2])):        # close the ends
        yaw = math.degrees(math.atan2((e - a).y, (e - a).x)) + 90
        out += _turned(cast("hedge end", lambda: cards([(Vector((-0.34, -0.01, 0.02 + k * 0.36)), Vector((0.34, -0.03, 0.02 + k * 0.36)), Vector((0.32, 0.05, 0.70 + k * 0.36)), Vector((-0.32, 0.04, 0.70 + k * 0.36))) for k in range(2)], "hedge", "Hedge")), yaw, e)
    return out


def ivy(area=(3.0, 4.0), seed=0, bare=0.35):
    """Ivy up a wall standing at y 0, facing -Y: area is (width, height), or (width, height, x, z) to start elsewhere. bare: how ragged it is."""
    w, h, *o = area; x0, z0 = (o + [0, 0])[:2]
    def build():
        rng, q, thin = random.Random(seed), [], []
        cols = max(2, round(w / 0.42)); tops = [h * min(1, max(0.16, (1 - bare * abs(rng.gauss(0.3, 0.7))) * (1 - 0.75 * bare * 2 * abs((i + 0.5) / cols * 2 - 1) ** 2.5))) for i in range(cols)]
        for i in range(cols):
            z = 0.0
            while z < tops[i]:
                e = z / tops[i]; s = rng.uniform(0.27, 0.36); c = Vector((-w / 2 + (i + 0.5) * w / cols + rng.uniform(-0.1, 0.1), -0.035 - rng.uniform(0, 0.05) * (1.4 - e), z + s * 0.8)); t = rng.uniform(-0.5, 0.5)
                u, v = Vector((math.cos(t), rng.uniform(-0.10, 0.10), math.sin(t))) * s, Vector((-math.sin(t), rng.uniform(-0.14, 0.02), math.cos(t))) * s
                if 0 < i < cols - 1 and rng.random() < 0.10 or i in (0, cols - 1) and rng.random() < 0.3:
                    z += s; continue                           # gaps
                (thin if e > 0.72 or i in (0, cols - 1) and rng.random() < 0.6 else q).append((c - u - v, c + u - v, c + u + v, c - u + v)); z += s * rng.uniform(1.0, 1.4)
        if q: cards(q, "ivy", "Ivy")
        if thin: cards(thin, "ivy2", "Ivy")
        with fine(35):
            for i in range(0, cols, 2):
                x = -w / 2 + (i + 0.5) * w / cols; rod([(x + 0.07 * math.sin(k * 1.7 + i), -0.012, tops[i] * k / 7) for k in range(8)], 0.011, M("rough_bark"), 3, r1=0.004)
    return _turned(cast(f"ivy {w} {h} {seed} {bare}", build), 0, (x0, 0, z0))


def grass_tufts(points, every=0.45, seed=0, z=0.0):
    """Tufts and weeds along a line of (x, y[, z]), where a wall, a kerb or a fence meets the ground."""
    rng, out = random.Random(seed), []
    def tuft(k):
        r, q = random.Random(k), []
        for i in range(3):
            a = math.pi * i / 3 + r.uniform(-0.3, 0.3); s = Vector((math.cos(a), math.sin(a), 0)) * 0.20; u = Vector((r.uniform(-0.06, 0.06), r.uniform(-0.06, 0.06), r.uniform(0.28, 0.40))); q.append((-s, s, s + u, -s + u))
        cards(q, "grass" if k < 3 else "weeds", "Tuft")
    for a, b in zip(_pts(points, z), _pts(points, z)[1:]):
        L = (b - a).length; t = rng.uniform(0, every)
        while t < L:
            k = rng.randrange(5); p = a.lerp(b, t / L) + Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), -0.01)); C.view_layer.update()
            for o in cast(f"tuft {k}", lambda: tuft(k)):
                o["reach"] = 45.0; o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, "Z") @ Matrix.Scale(rng.uniform(0.45, 1.05), 4); out.append(o)
            t += every * rng.uniform(0.4, 1.9)
    return out
