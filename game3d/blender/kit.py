"""The room kit. A room file imports this, models with it, names what can be used, and ends with finish().

  Blender -b --factory-startup -P rooms/lobby.py                      builds build/lobby/scene.blend
  SHOT=door RES=1600 SAMPLES=96 Blender -b --factory-startup -P rooms/lobby.py    also renders that shot to build/lobby/door.png

Everything in films/look/lib.py is here too: box, sweep, lathe, tube, letters, soup, Graph, kit (import a scan), place."""
import hashlib
import json
import math
import os
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "films" / "look"))
import lib  # noqa: E402
from lib import *  # noqa: E402,F401,F403
from lib import C, Graph, put  # noqa: E402

SCANS = lib.SCANS = ROOT / "scans"
ART = ROOT / "art"
meta = {}
MATS = {}      # engine materials by name
_shots = {}


def zone(name, layers=("night", "lit"), exposure=0.3, kelvin_=4100, air=(0.01, 0.012, 0.016), haze=0.0):
    """Start a room. Layers are the lights the game can fade separately, at most three. The first is what is left when the power is off."""
    lib.fresh()
    MATS.clear()
    meta.clear()
    meta.update(name=name, layers=list(layers), exposure=exposure, kelvin=kelvin_, air=air, haze=haze, doors=[], uses=[], spots={}, sounds=[], probes=[], walks=[], mirrors=[], blocks=[])
    C.scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0


# ---------------------------------------------------------------- materials the game can draw exactly as Blender does
def average(path):
    """Mean linear colour of a picture, remembered beside the scans."""
    book = SCANS / "average.json"
    known = json.loads(book.read_text()) if book.exists() else {}
    k = str(Path(path).relative_to(SCANS))
    if k not in known:
        i = bpy.data.images.load(str(path), check_existing=False)
        i.scale(64, 64)
        a = np.empty(64 * 64 * 4, np.float32)
        i.pixels.foreach_get(a)
        bpy.data.images.remove(i)
        a = a.reshape(-1, 4)[:, :3]
        known[k] = [float(v) for v in np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean(0)]
        book.write_text(json.dumps(known, indent=1))
    return known[k]


def mat(name, scan=None, tile=1.0, color=None, rough=(0.0, 1.0), metal=0.0, normal=1.0, coat=0.0, sheen=0.0, mirror=0.0,
        dirt=0.35, wear=0.0, stain=0.15, stain_scale=0.8, low=0.0, turn=0, grain=False, image=None, emit=None, cutout=False, gain=1.0, paint=None):
    """A surface.
    scan      a folder in scans/ (color, rough, normal). None: plain colour.
    tile      how many metres one repeat of the scan covers.
    color     what the finished surface averages to, linear (soot 0.02, walnut 0.10, brick 0.2, cream paint 0.55). None keeps the scan's own.
    rough     (lo, hi) remaps the scan's roughness; a single number sets it.
    coat      lacquer or varnish over the top. sheen: cloth. mirror: polished floor that shows a live reflection (0..1).
    dirt      dark in the corners. wear: bright along edges. stain: broad unevenness. low: scuffs near the ground.
    turn      quarter turns of the scan. grain=True lays the scan along the longest side of each part.
    image     a picture file whose own UVs are used (see panel). emit=(power, layer) makes it glow with its colour or picture.
    paint     a function of the Graph that gives (brightness, change of roughness) from the place in the room: where people walk, lean and push."""
    if name in MATS:
        return bpy.data.materials[name]
    g = Graph(name)
    uv = g.node("UVMap", uv_map="Tile").outputs[0]
    lo, hi = rough if isinstance(rough, (tuple, list)) else (rough, rough)
    files = {}
    if scan:
        d = SCANS / scan
        for k in ("color", "rough", "normal"):
            if (d / (k + ".jpg")).exists():
                files[k] = str(d / (k + ".jpg"))
    if image:
        files["color"] = str(image)
    if scan and color and "color" in files:
        color = tuple(min(6.0, c / max(m, 0.004)) for c, m in zip(color, average(files["color"])))
    color = color or (1, 1, 1)
    base = color

    def tex(k):
        n = g.node("TexImage", {"Vector": uv})
        n.image = bpy.data.images.load(files[k], check_existing=True)
        if k != "color":
            n.image.colorspace_settings.name = "Non-Color"
        if image:
            n.extension = "EXTEND"
        return n
    alpha = None
    if "color" in files:
        n = tex("color")
        base = g.mix(1.0, n.outputs[0], tuple(c * gain for c in color), "MULTIPLY")
        alpha = n.outputs[1] if cutout else None
    r = g.add(lo, g.mul(tex("rough").outputs[0], hi - lo)) if "rough" in files else (lo + hi) / 2
    n = g.node("NormalMap", {"Strength": normal, "Color": tex("normal").outputs[0]}, uv_map="Tile").outputs[0] if "normal" in files else None
    # What time does: baked into one map for the whole room, so it never repeats.
    m, dr = 1.0, 0.0
    if stain:
        s = g.fit(g.noise(stain_scale, 7, 0.62), 0.3, 0.72)
        m = g.sub(1.0, g.mul(s, stain))
        dr = g.mul(g.sub(g.noise(stain_scale * 2.3, 6), 0.5), stain * 0.8)
    if dirt:
        a = g.fit(g.cavity(0.22), 0.25, 0.95)
        a = g.add(g.mul(a, dirt), 1 - dirt)
        m = g.mul(m, a) if stain else a
    if low:
        z = g.split()[2]
        k = g.mul(g.fit(z, 0.75, 0.1), g.fit(g.noise(6, 8, 0.7, g.stretch((1, 1, 0.35))), 0.42, 0.62))
        m = g.mul(m, g.sub(1.0, g.mul(k, low)))
    if wear:
        e = g.mul(g.edge(0.012), g.fit(g.noise(9, 7, 0.7), 0.35, 0.6))
        m = g.add(m, g.mul(e, wear))
        dr = g.sub(dr, g.mul(e, 0.15 * wear)) if not isinstance(dr, float) else g.mul(e, -0.15 * wear)
    if paint:
        pm, pd = paint(g)
        m, dr = g.mul(m, pm), g.add(dr, pd)
    vary = not isinstance(m, float)
    if vary:
        gm = g.node("CombineColor", {0: m, 1: m, 2: m}).outputs[0]
        base = g.mix(1.0, base, gm, "MULTIPLY")
        if not isinstance(dr, float):
            r = g.m("ADD", r, dr, clamp=True)
        keep = g.node("CombineColor", {0: g.mul(m, 0.5), 1: g.m("ADD", 0.5, g.mul(dr, 1.0) if not isinstance(dr, float) else 0.0), 2: 0.0})
        keep.name = "VARY"
    kw = dict(Base_Color=base, Roughness=r, Metallic=metal, Normal=n, Coat_Weight=coat, Coat_Roughness=0.08, Sheen_Weight=sheen)
    if emit:
        kw.update(Emission_Color=base, Emission_Strength=emit[0])
    if alpha is not None:
        kw["Alpha"] = alpha
    g.surface(**kw)
    g.mat["layer"] = emit[1] if emit else ""
    MATS[name] = dict(name=name, kind="cut" if cutout else "solid", files=files, tile=tile, color=[c * gain for c in color], rough=[lo, hi], metal=metal, normal=normal, coat=coat, sheen=sheen,
                      mirror=mirror, turn=turn, grain=grain, own=bool(image), vary=vary, emit=[emit[0], emit[1]] if emit else None)
    return g.mat


def glow(name, color, power, layer="lit", dynamic=None):
    """A thing that shines: a bulb, a tube, a lit screen. dynamic names a picture the game paints there (tv, screen, booth)."""
    if name in MATS:
        return bpy.data.materials[name]
    m = lib.lamp(name, color, power)
    m["layer"] = layer
    MATS[name] = dict(name=name, kind="glow", color=[c * power for c in color], layer=layer, dynamic=dynamic)
    return m


def glass(name, tint=(0.95, 0.97, 0.96), dirt=0.15, rough=0.03, rain=False):
    """Thin glass: see through it, with reflections on top. rain=True lets the game run water down it."""
    if name in MATS:
        return bpy.data.materials[name]
    g = Graph(name)
    f = g.node("Fresnel", {0: 1.5}).outputs[0]
    clear = g.node("BsdfTransparent", {0: tint}).outputs[0]
    shine = g.node("BsdfGlossy", {1: rough}).outputs[0]
    s = g.node("MixShader", {0: f, 1: clear, 2: shine}).outputs[0]
    if dirt:
        film = g.node("BsdfDiffuse", {0: (0.3, 0.29, 0.26)}).outputs[0]
        s = g.node("MixShader", {0: g.mul(g.fit(g.noise(3.5, 8, 0.7), 0.4, 0.75), dirt * 0.35), 1: s, 2: film}).outputs[0]
    m = g.finish(s)
    m["layer"] = ""
    MATS[name] = dict(name=name, kind="glass", color=list(tint), rough=[rough, rough], dirt=dirt, rain=rain)
    return m


def unique(m, texels=600, layer=""):
    """Any Principled material made freely with Graph. It is painted into its own picture at `texels` a metre. For things worth looking at closely."""
    m["layer"], m["texels"] = layer, texels
    MATS[m.name] = dict(name=m.name, kind="solid", unique=True, texels=texels, layer=layer)
    return m


# ---------------------------------------------------------------- pieces
def panel(x, y, z, w, h, m, face="-y", name="Panel", tilt=0.0, thick=0.0, **kw):
    """A flat picture, bottom centre at x, y, z, facing -y, +y, -x, +x or up. Its UVs run 0..1 across it."""
    turns = {"-y": 0, "+x": math.pi / 2, "+y": math.pi, "-x": -math.pi / 2}
    v = [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)]
    if face == "up":
        v = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    o = lib.mesh(v, [(0, 1, 2, 3)], m, name, loc=(x, y, z), rot=(tilt, 0, kw.pop("yaw", 0) if face == "up" else turns[face]), **kw)
    t = o.data.uv_layers.new(name="Tile")
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        t.data[i].uv = q
    o["own"] = True
    return o


def light(kind, loc, color, watts, layer, size=0.1, aim=None, angle=60, blend=0.6, size_y=None, name=None):
    """kind: point, spot, area, sun. color: kelvin number or (r, g, b)."""
    d = bpy.data.lights.new(name or "Light " + layer, kind.upper())
    d.energy = watts
    d.color = lib.kelvin(color) if isinstance(color, (int, float)) else color
    if kind == "area":
        d.shape, d.size, d.size_y = "RECTANGLE", size, size_y or size
    elif kind == "sun":
        d.angle = size
    else:
        d.shadow_soft_size = size
    if kind == "spot":
        d.spot_size, d.spot_blend = math.radians(angle), blend
    o = put(d, d.name, loc)
    if aim is not None:
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o["layer"] = layer
    o.visible_glossy = False   # the lamp you model is what shows in a polished surface, not this
    return o


def behind(x, y, z, out, w, h, lamps, depth=2.4):
    """What the far side of a door sees. The room next door is baked by itself, so without this the back of every
    shared door comes out black. (x, y, z): middle of the opening, on the floor. out: "-x", "+x", "-y", "+y", away from
    this room. lamps: [(kelvin or colour, watts, layer)]. The box only exists for the bake."""
    n = {"-x": (-1, 0), "+x": (1, 0), "-y": (0, -1), "+y": (0, 1)}[out]
    s = (-n[1], n[0])
    m = bpy.data.materials.get("Backdrop wall")
    if m is None:
        m = bpy.data.materials.new("Backdrop wall")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.38, 0.28, 0.20, 1), 0.9
    p = lambda a, b, c: (x + n[0] * a + s[0] * b, y + n[1] * a + s[1] * b, z + c)
    q, a0, t = w / 2 + 0.35, 0.05, h + 0.35
    v = [p(a, b, c) for a in (a0, depth) for b in (-q, q) for c in (-0.02, t)]
    o = lib.mesh(v, [(0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (4, 5, 7, 6)], m, "Backdrop")
    o.name = "Backdrop behind"
    o.data.uv_layers.new(name="Tile")
    for color, watts, layer in lamps:
        light("area", p(depth * 0.72, 0, h * 0.86), color, watts, layer, 0.9, aim=p(0, 0, h * 0.42), size_y=0.7)


def sky(color, power=1.0):
    """Light from outside, in the first layer."""
    b = C.scene.world.node_tree.nodes["Background"]
    b.inputs[0].default_value, b.inputs[1].default_value = (*color, 1), power


def gather(objects, name):
    """Put several parts on one empty so they move together."""
    e = put(None, name)
    C.view_layer.update()
    for o in objects:
        if o.parent is None:
            o.parent = e
    return e


# ---------------------------------------------------------------- what the player can do
def _under(o):
    return [o] + [c for k in o.children for c in _under(k)]


def node(name, objects, pivot=(0, 0, 0)):
    """Parts the game moves as one, about pivot. Model them in their resting place."""
    for o in objects:
        for c in _under(o):
            c["node"] = name
    meta.setdefault("nodes", {})[name] = dict(pivot=list(pivot))
    return name


def door(name, objects, hinge, open_, width, use=None, label="Open", locked=None, sound="door.office", stiff=0.0, partner=None, swing=(0, 0, 1)):
    """A door leaf. hinge: a point on the hinge line. open_: degrees when open, signed about `swing`. width: direction and length of the closed leaf from the hinge, as (dx, dy)."""
    node(name, objects, hinge)
    meta["doors"].append(dict(name=name, hinge=list(hinge), open=open_, width=list(width), use=use or name, label=label, locked=locked, sound=sound, stiff=stiff, partner=partner, axis=list(swing)))


def slide(name, objects, by, use=None, label="Open", sound="drawer"):
    """A drawer or anything that slides by a vector."""
    node(name, objects)
    meta["doors"].append(dict(name=name, slide=list(by), use=use or name, label=label, sound=sound, hinge=[0, 0, 0], open=0, width=[0, 0], locked=None, stiff=0, partner=None))


def use(id, center, size, label, reach=1.6, record=None, node=None, lift=False):
    """Something the player can touch. center and size give an upright box. lift=True: node comes up into the hand to be turned over."""
    meta["uses"].append(dict(id=id, center=list(center), size=list(size) if not isinstance(size, (int, float)) else [size] * 3, label=label, reach=reach, record=record, node=node, lift=lift))


def walk(name, points, surface="terrazzo", wet=False):
    """Floor the player can stand on: a flat polygon of (x, y, z), sloping if need be. Furniture on it is found by itself."""
    meta["walks"].append(dict(name=name, points=[list(p) for p in points], surface=surface, wet=wet))


def spot(name, at, look):
    """A named place to stand: feet position and what the eyes look at."""
    meta["spots"][name] = dict(at=list(at), look=list(look))


def sound(id, at, name, volume=1.0):
    meta["sounds"].append(dict(id=id, at=list(at), sound=name, volume=volume))


def probe(at, lo, hi):
    """Where reflections are taken from, and the box of walls they come from."""
    meta["probes"].append(dict(at=list(at), lo=list(lo), hi=list(hi)))


def mirror_floor(z):
    """Height of the polished floor that shows a live reflection. One a room."""
    meta["mirrors"] = [z]


def shot(name, eye, aim, lens=24, layers=None, res=(16, 9), fstop=11.0):
    """A camera for checking the look. layers: {"night": 1, "lit": 0} to see the room with some lights out."""
    _shots[name] = dict(eye=eye, aim=aim, lens=lens, layers=layers or {}, res=res, fstop=fstop)


# ---------------------------------------------------------------- the end of a room file
def _seed(s):
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)


def _tile(o, d):
    """Lay the scan on every face from the side it faces, in metres."""
    n = len(d.loops)
    co = np.empty(len(d.vertices) * 3, np.float32)
    d.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) * np.array(o.matrix_world.to_scale(), np.float32)
    vi = np.empty(n, np.int32)
    d.loops.foreach_get("vertex_index", vi)
    pn = np.empty(len(d.polygons) * 3, np.float32)
    d.polygons.foreach_get("normal", pn)
    pn = np.abs(pn.reshape(-1, 3))
    total, mi = np.empty(len(d.polygons), np.int32), np.empty(len(d.polygons), np.int32)
    d.polygons.foreach_get("loop_total", total)
    d.polygons.foreach_get("material_index", mi)
    face = np.repeat(np.arange(len(d.polygons)), total)
    axis = pn.argmax(1)[face]
    p = co[vi]
    size = np.ptp(co, axis=0) if len(co) else np.ones(3)
    rng = np.random.default_rng(_seed(o.name + str([round(v, 2) for v in o.matrix_world.translation])))
    flat = np.allclose(o.matrix_world.to_euler(), 0, atol=1e-4) and size.max() > 2.5
    shift = np.array(o.matrix_world.translation, np.float32) if flat else rng.uniform(0, 9, 3).astype(np.float32)
    p = p + shift
    uv = np.zeros((n, 2), np.float32)
    pairs = {0: (1, 2), 1: (0, 2), 2: (0, 1)}
    slots = [MATS.get(m.name, {}) if m else {} for m in d.materials] or [{}]
    m_of = mi[face]
    for s, info in enumerate(slots):
        t = info.get("tile", 1.0) or 1.0
        for a, (u, v) in pairs.items():
            k = (m_of == s) & (axis == a)
            if not k.any():
                continue
            q = p[k][:, (u, v)]
            swap = info.get("turn", 0) % 2 == 1
            if info.get("grain"):
                swap ^= size[u] < size[v]   # scans of timber run up the picture
            uv[k] = (q[:, ::-1] if swap else q) / t
    lay = d.uv_layers.get("Tile") or d.uv_layers.new(name="Tile")
    lay.data.foreach_set("uv", uv.ravel())


def finish():
    out = ROOT / "build" / meta["name"]
    out.mkdir(parents=True, exist_ok=True)
    C.view_layer.update()
    for o in list(bpy.data.objects):   # curves and lettering become meshes; modifiers are applied
        if o.name not in C.scene.objects:
            continue
        if o.type in ("CURVE", "FONT"):
            if o.type == "FONT":
                o.data.resolution_u, o.data.bevel_resolution = min(o.data.resolution_u, 6), min(o.data.bevel_resolution, 2)
            else:
                o.data.bevel_resolution = min(o.data.bevel_resolution, 3)
    C.view_layer.update()
    deps = C.evaluated_depsgraph_get()
    done = {}
    for o in list(C.scene.objects):
        if o.type not in ("MESH", "CURVE", "FONT"):
            continue
        key = o.data.name if o.type == "MESH" and not o.modifiers else None
        if key and key in done:
            o.data = done[key]
            continue
        d = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
        if not d.materials:
            raise SystemExit("no material on " + o.name)
        for m in d.materials:
            if m.name not in MATS:   # a scanned model's own material
                MATS[m.name] = dict(name=m.name, kind="solid", scanned=True)
                m["layer"] = m.get("layer", "")
        if not o.get("own"):
            if any(MATS[m.name].get("scanned") for m in d.materials):
                d.uv_layers[0].name = "Tile"
                for l in list(d.uv_layers)[1:]:
                    d.uv_layers.remove(l)
            else:
                _tile(o, d)
        if key:
            done[key] = d
        if o.type == "MESH":
            o.modifiers.clear()
            o.data = d
        else:
            q = put(d, o.name)
            q.matrix_world = o.matrix_world.copy()
            for k in o.keys():
                q[k] = o[k]
            bpy.data.objects.remove(o)
    s = C.scene
    lib.setup(1600, 900, int(os.environ.get("SAMPLES", 96)), 100, meta["exposure"])
    s.view_settings.use_white_balance = True
    s.view_settings.white_balance_temperature, s.view_settings.white_balance_tint = meta["kelvin"], 10
    faces = sum(len(o.data.polygons) for o in s.objects if o.type == "MESH")
    s["meta"], s["mats"] = json.dumps(meta), json.dumps(MATS)
    (out / "meta.json").write_text(json.dumps(dict(meta=meta, mats=MATS), indent=1))
    if os.environ.get("SAVE", "1") == "1":
        bpy.ops.file.make_paths_absolute()
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "scene.blend"), compress=False)
    print("ROOM", meta["name"], len(s.objects), "objects", faces, "faces", len(MATS), "materials", flush=True)
    for name in [x for x in os.environ.get("SHOT", "").split(",") if x]:
        q = _shots[name]
        w = int(os.environ.get("RES", 1280))
        a, b = q["res"]
        s.render.resolution_x, s.render.resolution_y = (w, round(w * b / a)) if a >= b else (round(w * a / b), w)
        dim(q["layers"])
        lib.camera(q["eye"], q["aim"], q["lens"], q["fstop"], level=False)
        s.camera.data.clip_start = 0.02
        lib.develop(str(out / (name + ".png")), 0.06, 0.01, 0.2)


_emit = {}


def dim(levels):
    """Fade light layers for a picture. Unnamed layers stay as built."""
    for m in bpy.data.materials:
        l = m.get("layer")
        if not l or not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            k = "Emission Strength" if n.type == "BSDF_PRINCIPLED" else "Strength" if n.type == "EMISSION" else None
            if k and not n.inputs[k].is_linked:
                v = _emit.setdefault((m.name, n.name), n.inputs[k].default_value)
                n.inputs[k].default_value = v * levels.get(l, 1.0)
    for o in C.scene.objects:
        if o.type == "LIGHT":
            v = _emit.setdefault(o.name, o.data.energy)
            o.data.energy = v * levels.get(o.get("layer"), 1.0)
    b = C.scene.world.node_tree.nodes["Background"].inputs[1]
    b.default_value = _emit.setdefault("sky", b.default_value) * levels.get(meta["layers"][0], 1.0)
