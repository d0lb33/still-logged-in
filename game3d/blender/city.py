"""The city kit. A block file imports this, opens its block, builds on its lots, and ends with finish().

  Blender -b --factory-startup -P city/blocks/bellrow.py                       builds build/city/bellrow/scene.blend
  SHOT=corner RES=1600 SAMPLES=64 Blender -b --factory-startup -P city/blocks/bellrow.py     also renders that shot
  AROUND=1 ...   also shows the neighbours that have been built, only for looking

block() lays the block's own roads, paint, kerbs, paving, street lamps and drains, and the night sky. Everything in blender/kit.py works here too."""
import json
import math
import os
import random
import sys
from contextlib import contextmanager
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit as K  # noqa: E402
from kit import *  # noqa: E402,F401,F403
from kit import C, MATS, ROOT, SCANS, meta  # noqa: E402

CITY = ROOT / "city"
PLAN = json.loads((CITY / "plan.json").read_text())
G = PLAN["kerb"]                       # height of every pavement and floor by the street
HILL = np.load(CITY / "height.npy")
SODIUM, LANTERN, WHITE = (1.0, 0.50, 0.17), kelvin(2350), (0.80, 0.92, 1.0)          # tall lamps, old lanterns, cold tubes
BLOCK = {}                             # the open block, as the plan has it


def height(x, y):
    """Height of the ground (road level). Add G for pavements and lots."""
    x0, y0 = PLAN["bounds"][:2]
    fx, fy = min(max((x - x0) / 0.5 - 0.5, 0), HILL.shape[1] - 1.001), min(max((y - y0) / 0.5 - 0.5, 0), HILL.shape[0] - 1.001)
    i, j = int(fx), int(fy); a, b = fx - i, fy - j
    return float((HILL[j, i] * (1 - a) + HILL[j, i + 1] * a) * (1 - b) + (HILL[j + 1, i] * (1 - a) + HILL[j + 1, i + 1] * a) * b)


# ---------------------------------------------------------------- where things go
@contextmanager
def at(x, y, z=G, yaw=0.0, scale=1.0):
    """Model at the origin, facing -Y; it all lands at x, y, z turned by yaw degrees. Nests."""
    had = {o.name for o in bpy.data.objects}
    yield
    C.view_layer.update()
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(scale, 4)
    new = [o for o in bpy.data.objects if o.name not in had]
    names = {o.name for o in new}
    for o in new:
        if o.parent is None or o.parent.name not in names:
            o.matrix_world = m @ o.matrix_world
    C.view_layer.update()


@contextmanager
def near(metres):
    """Fine work that is only drawn when the player is within so many metres: glazing bars 70, clutter 45, screws 15. The shell needs none."""
    had = {o.name for o in bpy.data.objects}
    yield
    for o in bpy.data.objects:
        if o.name not in had and "reach" not in o:
            o["reach"] = float(metres)


class Front:
    """One straight side of the lot: s runs 0..length, left to right as you stand in the street looking at it."""
    def __init__(f, q):
        f.a, f.b, f.length, f.yaw, f.road = Vector(q["a"]), Vector(q["b"]), q["length"], q["yaw"], q["road"]

    def point(f, s):
        p = f.a.lerp(f.b, s / f.length)
        return p.x, p.y

    def at(f, s, z=G, back=0.0):
        """with front.at(s): model with x to the right, -Y toward the street, y = 0 on the building line."""
        d = (f.b - f.a).normalized()
        x, y = f.point(s)
        return at(x - d.y * back, y + d.x * back, z, f.yaw)


def fronts(road=None, longer=2.0):
    return [Front(q) for q in BLOCK["fronts"] if q["length"] >= longer and (road is None or q["road"] == road)]


# ---------------------------------------------------------------- the ground
def _wet(name, style, color):
    """What the game draws with its own wet-road shader. Blender only needs a stand-in of the right brightness."""
    if name in MATS:
        return bpy.data.materials[name]
    scan, tile = dict(tar=("asphalt_02", 3.0), slab=("concrete_pavement", 2.7), setts=("own_alley_setts", 5.0))[dict(white="tar", yellow="tar").get(style, style)]
    m = mat(name, scan, tile, color, (0.05, 0.55), coat=0.35, mirror=1.0, dirt=0.0, stain=0.35, stain_scale=0.35)
    MATS[name].update(kind="road", style=style)
    return m


def ground_materials():
    return [_wet("Wet tar", "tar", (0.026, 0.027, 0.029)), _wet("Road paint", "white", (0.15, 0.15, 0.14)), _wet("Road paint yellow", "yellow", (0.15, 0.085, 0.010)), _wet("Street setts", "setts", (0.05, 0.048, 0.046)),
            _wet("Paving", "slab", (0.085, 0.080, 0.075)), mat("Granite kerb", "concrete_wall_007", 1.6, (0.095, 0.092, 0.088), (0.1, 0.6), normal=1.6, coat=0.35, dirt=0.5, wear=0.3, stain=0.4, stain_scale=1.7),
            mat("Wet grass", "leafy_grass", 2.4, (0.018, 0.026, 0.009), (0.3, 0.9), normal=1.5, coat=0.1, dirt=0.2, stain=0.6, stain_scale=0.12), mat("Drain iron", "rusty_metal_04", 0.8, (0.03, 0.026, 0.023), (0.2, 0.6), metal=0.5, coat=0.4)]


def _ground(name):
    q = np.load(CITY / "ground" / f"{name}.npz")
    v, c = q["v"], q["c"]
    co, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3)
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    f, c = f[ok], c[ok]
    mats = ground_materials()
    for i, m in enumerate(mats):
        k = c == i
        if not k.any():
            continue
        used, g = np.unique(f[k], return_inverse=True)
        d = bpy.data.meshes.new("Ground")
        d.from_pydata(co[used].tolist(), [], g.reshape(-1, 3).tolist())
        d.materials.append(m)
        if m.name == "Wet grass":
            d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), bool))
        o = put(d, "Ground " + m.name)
        o["ground"] = True
    return


def yard(material):
    """A floor over every lot of the block at pavement height, under the buildings too: do this first and there are no holes. (Hill and cliff lots have grass already.)"""
    v = np.load(CITY / "ground" / f"{BLOCK['name']}.npz")["yard"]
    if not len(v):
        return None
    co, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    d = bpy.data.meshes.new("Yard")
    d.from_pydata(co.tolist(), [], f.tolist())
    d.materials.append(material)
    return put(d, "Yard")


def _sky():
    """The approved exterior's sky: a moonlit quarter behind cloud, with a soft moon from the south-west over the sea."""
    t = C.scene.world.node_tree
    bg = t.nodes["Background"]
    co, turn = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value = (0, 0, 1.1)
    cloud, grey, power = t.nodes.new("ShaderNodeTexEnvironment"), t.nodes.new("ShaderNodeRGBToBW"), t.nodes.new("ShaderNodeMath")
    cloud.image = bpy.data.images.load(str(SCANS / "kloofendal_overcast_puresky/sky.hdr"), check_existing=True)
    power.operation, power.inputs[1].default_value = "POWER", 3.0
    night = t.nodes.new("ShaderNodeVectorMath")
    night.operation, night.inputs[0].default_value = "SCALE", (0.36, 0.56, 0.74)
    for a, b in ((co.outputs["Generated"], turn.inputs[0]), (turn.outputs[0], cloud.inputs[0]), (cloud.outputs[0], grey.inputs[0]), (grey.outputs[0], power.inputs[0]), (power.outputs[0], night.inputs["Scale"]), (night.outputs[0], bg.inputs[0])):
        t.links.new(a, b)
    bg.inputs[1].default_value = 0.05
    # what the town's own lamps throw back from the cloud and the wet air, strongest near the ground: the same glow the game draws in its sky
    part, fall, e = t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeMath"), t.nodes.new("ShaderNodeMath")
    fall.operation, fall.inputs[1].default_value = "MULTIPLY", -4.2
    fall.use_clamp = False
    e.operation = "EXPONENT"
    up = t.nodes.new("ShaderNodeMath"); up.operation, up.inputs[1].default_value = "MAXIMUM", 0.0
    glow_ = t.nodes.new("ShaderNodeVectorMath"); glow_.operation, glow_.inputs[0].default_value = "SCALE", (0.030, 0.0165, 0.0085)
    town, both = t.nodes.new("ShaderNodeBackground"), t.nodes.new("ShaderNodeAddShader")
    town.inputs[1].default_value = 1.0
    end = next(n for n in t.nodes if n.type == "OUTPUT_WORLD")
    for a, b in ((co.outputs["Generated"], part.inputs[0]), (part.outputs[2], up.inputs[0]), (up.outputs[0], fall.inputs[0]), (fall.outputs[0], e.inputs[0]), (e.outputs[0], glow_.inputs["Scale"]), (glow_.outputs[0], town.inputs[0]), (bg.outputs[0], both.inputs[0]), (town.outputs[0], both.inputs[1]), (both.outputs[0], end.inputs[0])):
        t.links.new(a, b)
    o = light("sun", (0, 0, 60), (0.42, 0.66, 1.0), 0.40, "night", size=0.35, name="Moon")
    o.rotation_euler = Vector((16, 14, -14)).to_track_quat("-Z", "Y").to_euler()


def inside(p, poly):
    r = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            r = not r
    return r


def lamp_light(kind, x, y, z, yaw):
    """The light a street lamp throws. The post itself comes from blender/street.py."""
    a = math.radians(yaw)
    fx, fy = math.sin(a), -math.cos(a)                    # its arm reaches the way it faces, over the road
    if kind == "old":
        light("point", (x, y, z + 3.45), LANTERN, 1900, "night", 0.06, name="Lantern")
    else:
        light("spot", (x + fx * 1.7, y + fy * 1.7, z + 7.35), SODIUM, 11000, "night", 0.14, aim=(x + fx * 2.6, y + fy * 2.6, z), angle=150, blend=0.8, name="Street light")


def block(name, lamps=True, grit=True):
    """Open a block of the plan. Returns it: lots, fronts, box."""
    BLOCK.clear()
    zone("city/" + name, layers=("night",), exposure=0.3, kelvin_=4100, air=(0.010, 0.017, 0.024), haze=0.0045)
    BLOCK.update(next(b for b in PLAN["blocks"] if b["name"] == name))
    meta.update(block=name, label=BLOCK["label"], loose=[], lamps=[], signals=[])
    random.seed(name)
    _sky()
    _ground(name)
    try:
        import street
    except ImportError:
        street = None
    mine = lambda p: inside(p, BLOCK["poly"])
    for l in PLAN["lamps"]:
        x, y, z = l["at"]
        if not mine((x, y)):
            continue
        if lamps:
            with at(x, y, z, l["yaw"]):
                street.lamp(l["kind"]) if street else tube([(0, 0, 0), (0, 0, 3.3 if l["kind"] == "old" else 7.0)], 0.06, mat("Lamp iron", None, 1, (0.02, 0.02, 0.02), 0.4), "Post")
            lamp_light(l["kind"], x, y, z, l["yaw"])
        meta["lamps"].append(dict(at=[x, y, z], yaw=l["yaw"], kind=l["kind"]))
    if street and grit:
        street.ironwork(BLOCK, PLAN)                       # drains, manholes, signals and street names that the plan puts here
    if os.environ.get("AROUND"):
        around(name)
    return BLOCK


def around(name, reach=70.0):
    """The neighbours, as they were last built. They light the block and stand in the picture; they are never saved with it."""
    a = next(b for b in PLAN["blocks"] if b["name"] == name)["box"]
    n = 0
    for b in PLAN["blocks"]:
        q, f = b["box"], ROOT / "build/city" / b["name"] / "scene.blend"
        if b["name"] == name or not f.exists() or q[0] > a[2] + reach or q[2] < a[0] - reach or q[1] > a[3] + reach or q[3] < a[1] - reach:
            continue
        with bpy.data.libraries.load(str(f), link=False) as (src, to):
            to.objects = [o for o in src.objects if not o.startswith(("Backdrop", "Moon", "Camera", "Sheet"))]
        for o in to.objects:
            if o is None or o.type not in ("MESH", "LIGHT", "EMPTY"):
                continue
            C.scene.collection.objects.link(o)
            o.name = "Backdrop " + o.name
            n += 1
    print("around", name, n, "objects", flush=True)


# ---------------------------------------------------------------- windows with rooms behind them
ATLAS = K.ART / "city_rooms.png"       # 8 by 8 pictures of rooms, each seen from in front of an opening 1 wide, 0.75 high, 1 deep
KINDS = dict(home=(0, 32), office=(32, 44), shop=(44, 60), stair=(60, 64))


def room_pane(x, y, z, w, h, kind="home", pick=None, level=1.0, room_w=3.6, sill=0.85, name="Room", rng=random):
    """What is behind a window: a pane facing -Y, bottom centre at x, y, z, that shows a real room in depth as you pass.
    level: 0 unlit .. 1 a lamp on .. 2 bright. Put glass in front of it. For a shop, room_w is the shop's width and sill 0."""
    m = bpy.data.materials.get("Rooms")
    if m is None or "Rooms" not in MATS:
        g = Graph("Rooms")
        u, v = (lambda q: (q.outputs[0], q.outputs[1]))(g.node("SeparateXYZ", {0: g.node("UVMap", uv_map="Tile").outputs[0]}))
        cell, level_ = g.m("FLOOR", u), g.m("FLOOR", v)
        fu, fv = g.sub(u, cell), g.sub(v, level_)
        col, row = g.m("MODULO", cell, 8), g.m("FLOOR", g.mul(cell, 1 / 8))
        uv = g.node("CombineXYZ", {0: g.mul(g.add(col, fu), 1 / 8), 1: g.sub(1.0, g.mul(g.add(row, g.sub(1.0, fv)), 1 / 8))}).outputs[0]
        if ATLAS.exists():
            t = g.node("TexImage", {"Vector": uv}); t.image = bpy.data.images.load(str(ATLAS), check_existing=True); c = t.outputs[0]
        else:
            c = (0.45, 0.28, 0.13)
        g.finish(g.node("Emission", {0: c, 1: g.mul(level_, 0.25)}).outputs[0])
        m = g.mat
        m["layer"] = ""
        MATS["Rooms"] = dict(name="Rooms", kind="rooms", files=dict(color=str(ATLAS)), own=True)
    a, b = KINDS[kind]
    pick = rng.randrange(a, b) if pick is None else a + pick % (b - a)
    n = int(round(max(0, min(7, level * 4))))
    q = w / room_w / 2
    u0, u1 = 0.5 - min(q, 0.499), 0.5 + min(q, 0.499)
    hh = room_w * 0.75
    v0, v1 = max(0.002, sill / hh), min(0.998, (sill + h) / hh)
    o = lib.mesh([(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], [(0, 1, 2, 3)], m, name)
    t = o.data.uv_layers.new(name="Tile")
    for i, (u, v) in enumerate(((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
        t.data[i].uv = (pick + u, n + v)
    o["own"] = True
    return o


# ---------------------------------------------------------------- vehicles and things that can be knocked about
def thing(name, x, y, z=0.0, yaw=0.0, paint=None):
    """A finished thing from things/NAME.py, standing still: a parked car, a boat. It is lit and shadowed with the block. paint: linear colour for its body.
    A vehicle's origin is on the ground under its middle; it faces -Y before turning."""
    f = ROOT / "build/things" / name / "parked.blend"
    key = f"thing {name} {paint}"
    if key not in _things:
        with bpy.data.libraries.load(str(f), link=False) as (src, to):
            to.objects = list(src.objects)
        book = json.loads((f.parent / "parked.json").read_text())
        parts = []
        for o in to.objects:
            if o is None or o.type != "MESH":
                continue
            for i, m in enumerate(o.data.materials):
                base = m.name.split(".")[0] if m.name not in book and m.name[-4:-3] == "." else m.name
                info = dict(book[base]); tag = base
                if paint and base == "Body paint":
                    tag = f"Body paint {paint}"
                    info["color"] = list(paint)
                    if tag not in MATS:
                        m = m.copy(); m.name = tag
                        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                        for l in list(b.inputs["Base Color"].links):
                            m.node_tree.links.remove(l)
                        b.inputs["Base Color"].default_value = (*paint, 1)
                if tag not in MATS:
                    if m.name != tag:
                        m.name = tag
                    MATS[tag] = {**info, "name": tag}
                o.data.materials[i] = bpy.data.materials[tag]
            parts.append((o.data, o.matrix_world.copy()))
        _things[key] = parts
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    out = []
    for d, w in _things[key]:
        o = put(d, "Thing " + name)
        o.matrix_world = m @ w
        o["own"] = True
        out.append(o)
    return out


_things = {}


def loose(kind, x, y, z=None, yaw=0.0):
    """Something light that a car or a boot can send flying: cone, bin, crate, sign, paperbox, chair, barrel, bag. The game draws it and lets it move, so it is not modelled here."""
    meta["loose"].append(dict(kind=kind, at=[x, y, height(x, y) + G if z is None else z], yaw=yaw))


def deck(points):
    """Ground you can walk on that the plan does not have: a pier, a jetty, a landing stage, a floor over water. points: its outline in metres. Its top must be at G.
    What stands on it blocks the way by itself, as everywhere."""
    meta.setdefault("decks", []).append([[float(x), float(y)] for x, y in points])


# ---------------------------------------------------------------- the end of a block file
def finish():
    if not meta["probes"]:
        _probes()
    for o in C.scene.objects:                             # nobody sees the neighbours twice
        if o.name.startswith("Backdrop") and os.environ.get("SAVE", "1") == "1":
            pass
    K.finish()


def _probes():
    """Reflections for whatever drives by: a few places along the block's roads."""
    pts = []
    for q in BLOCK["road"]:
        p = np.array(q["poly"])
        lo, hi = p.min(0), p.max(0)
        for x in np.arange(lo[0] + 4, hi[0], 9):
            for y in np.arange(lo[1] + 4, hi[1], 9):
                if inside((x, y), q["poly"]):
                    pts.append((x, y))
    if not pts:
        p = np.array(BLOCK["poly"]); pts = [tuple(p.mean(0))]
    pts = np.array(pts)
    pick = [pts[np.argmin(((pts - pts.mean(0)) ** 2).sum(1))]]
    while len(pick) < min(6, len(pts)):
        d = np.min([((pts - q) ** 2).sum(1) for q in pick], 0)
        pick.append(pts[d.argmax()])
        if d.max() < 20 ** 2:
            break
    for x, y in pick:
        z = height(x, y)
        probe((x, y, z + 1.5), (x - 24, y - 24, z), (x + 24, y + 24, z + 14))
