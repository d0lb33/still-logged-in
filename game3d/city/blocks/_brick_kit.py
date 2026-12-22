"""What the old brick quarter needs and the shared kits do not have: gusset, millrow and print use this.

  import _brick_kit as B
  with B.lean(): F.building(...)          the same building with what nobody can make out taken away: screws ten metres up, bars far off
  B.floor([(outline, material)...], rest) a floor over the whole lot, in as many surfaces as you like
  B.bays(b, {(0, 0): dict(kind="bar", ...)})      shops in the bays of a building
Parts stand at the origin like the kit's own: x right, -Y to the street, z up."""
import math
import random
import sys
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402

import city as CT  # noqa: E402
import facade as F  # noqa: E402
import kit as K  # noqa: E402
import shops  # noqa: E402
import street as S  # noqa: E402
from city import G, PLAN, at, glow, light, near, put  # noqa: E402

COLD, WARM, TUNGSTEN = (0.72, 0.90, 1.0), (1.0, 0.62, 0.30), (1.0, 0.48, 0.16)
ID = "Ironwork"
GAIN = 15.0                                                     # one knob for every lamp in this file


def m(short):
    """A street-kit material by its short name, made if need be, as a name for Soup."""
    return S.M(short).name


# ---------------------------------------------------------------- counting, and leaving out what nobody can see
def tris(objs=None):
    by = {}
    for o in objs if objs is not None else bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop"):
            k = int(o.get("reach", 0)); by[k] = by.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    return by


def pictures():
    """The parked things look for their sheet one folder too high (it comes out magenta): show them where it is."""
    for i in bpy.data.images:
        f = K.ART / Path(i.filepath.replace("\\", "/")).name
        if i.filepath and not Path(bpy.path.abspath(i.filepath)).exists() and f.exists():
            i.filepath = str(f); i.reload()


def report(label):
    pictures()
    for o in bpy.data.objects:                                 # gratings and covers in the road come without a reach: nobody can make them out past 60 m
        if o.type == "MESH" and o.name.startswith(("Street drain", "Street cover", "Street plate")) and not o.get("reach", 0):
            o["reach"] = 60.0
    b = tris(); used = {s.name for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Backdrop") for s in o.data.materials if s}
    print("COUNT", label, "always", b.get(0, 0), "all", sum(b.values()), "materials", len(used), dict(sorted(b.items())), flush=True)
    print("MATERIALS", sorted(used), flush=True)


def _lots(d):
    """Which loose piece each face belongs to, and the size and foot of every piece."""
    n = len(d.vertices)
    e = np.empty(len(d.edges) * 2, np.int32); d.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    lab = np.arange(n)
    while True:
        low = lab[e].min(1); new = lab.copy()
        np.minimum.at(new, e.ravel(), np.repeat(low, 2)); new = new[new]
        if (new == lab).all():
            break
        lab = new
    co = np.empty(n * 3, np.float32); d.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9)
    np.minimum.at(lo, lab, co); np.maximum.at(hi, lab, co)
    first = np.empty(len(d.polygons), np.int32); d.polygons.foreach_get("loop_start", first)
    v = np.empty(len(d.loops), np.int32); d.loops.foreach_get("vertex_index", v)
    f = lab[v[first]]
    many = np.bincount(f, minlength=n)
    return f, np.sort(hi - lo, axis=1), lo[:, 2], many


def _keep(o, mask):
    """A copy of o's mesh with only these faces."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(~mask)], context="FACES")
    d = bpy.data.meshes.new(o.data.name); bm.to_mesh(d); bm.free()
    for q in o.data.materials:
        d.materials.append(q)
    return d


def _part(o, mask, reach):
    """Take these faces out of o into a mesh of their own that is only drawn within reach."""
    if mask.all():
        o["reach"] = float(reach)
        return
    q = put(_keep(o, mask), o.name); q["own"] = True; q["reach"] = float(reach)
    q.matrix_world = o.matrix_world.copy()
    o.data = _keep(o, ~mask)


@contextmanager
def lean(top=11.5):
    """The same building, but what nobody can make out is left away. Small and thin pieces of the shell are drawn from 75 m, sills, hoods and
    window frames from 110 m; screws and mouldings high over the street are gone; above the first floor every other bar of a fire escape."""
    had = {o.name for o in bpy.data.objects}
    yield
    for o in [q for q in bpy.data.objects if q.name not in had and q.type == "MESH" and q.data.users == 1 and not q.name.startswith("Room")]:
        r = o.get("reach", 0)
        f, size, foot, many = _lots(o.data)
        if not len(f):
            continue
        a, b, c = size[f, 0], size[f, 1], size[f, 2]
        z, n = foot[f], many[f]
        if not r:
            tiny = (n >= 3) & ((c < 0.42) | ((b < 0.055) & (c < 1.4)))
            slim = (n >= 4) & ~tiny & (a < 0.16) & (b < 1.15) & (c < 2.3)
            if slim.any():
                if tiny.any() and not (tiny | slim).all():
                    _part(o, slim, 110)
                    f, size, foot, many = _lots(o.data)
                    a, b, c, n = size[f, 0], size[f, 1], size[f, 2], many[f]
                    _part(o, (n >= 3) & ((c < 0.42) | ((b < 0.055) & (c < 1.4))), 75)
                else:
                    _part(o, tiny | slim, 110)
            elif tiny.any():
                _part(o, tiny, 75)
            continue
        if r <= 30:
            gone = ((z > 6.5) & (c < 2.4)) | ((z > 4.2) & (c < 0.2))
        else:
            rank = np.unique(f, return_inverse=True)[1]
            gone = ((z > 6.8) & (c < 0.36)) | ((z > 4.2) & (c < 0.17)) | ((z > top) & (c < 1.35) & (r <= 60)) | ((z > 4.2) & (b < 0.05) & (c > 0.6) & (c < 1.2) & (rank % 2 == 0) & (r == 60)) | ((b < 0.2) & (c > 5) & (rank % 3 != 0) & (o.data.materials[0].name == "Paint dark"))    # and one wire in three
        if gone.all():
            bpy.data.objects.remove(o)
        elif gone.any():
            o.data = _keep(o, ~gone)


# ---------------------------------------------------------------- floors
def floor(zones, rest):
    """The whole lot at pavement height: zones [(outline, material)], everything else in `rest`. No holes and no two floors on top of each other."""
    lot = [[tuple(p) for p in q["poly"]] for q in CT.BLOCK["lot"]]
    v, e = [], []
    for poly in lot + [z[0] for z in zones]:
        n = len(v); v += [Vector(p[:2]) for p in poly]; e += [(n + i, n + (i + 1) % len(poly)) for i in range(len(poly))]
    co, _, f, *_ = delaunay_2d_cdt(v, e, [], 0, 1e-4)
    by = {}
    for t in f:
        c = sum((co[i] for i in t), Vector((0, 0))) / 3
        if not any(CT.inside(c, p) for p in lot):
            continue
        k = next((q for p, q in zones if CT.inside(c, p)), rest)
        by.setdefault(k.name, []).append(t)
    for name, ts in by.items():
        d = bpy.data.meshes.new("Yard"); d.from_pydata([(p.x, p.y, 0) for p in co], [], [tuple(t) for t in ts])
        d.materials.append(bpy.data.materials[name]); d.validate()
        for p in d.polygons:
            if p.normal.z < 0:
                p.flip()
        put(d, "Yard " + name, (0, 0, G))


# ---------------------------------------------------------------- shops into bays
def bays(b, plan, other=None):
    """plan {(side, bay): dict(kind=..., state=..., ...)}. other: what fills the bays nobody named."""
    for i, e in enumerate(b["sides"]):
        for k, (x0, x1) in enumerate(e["bays"]):
            q = plan.get((i, k), other)
            if q is None:
                print("EMPTY BAY", i, k, x1 - x0); continue
            q = dict(q)
            with at(e["x"], e["y"], 0, e["yaw"]), at((x0 + x1) / 2, 0, 0):
                shops.shopfront(x1 - x0, q.pop("kind"), **q)


# ---------------------------------------------------------------- lamps
def well_lamp(x=0.0, z=3.0, kind="cold", watts=120, lit=True, y=0.0, out=0.55):
    """An enamel shade on a bent pipe, as over any back door."""
    s = F.Soup(f"lamp{x}{z}")
    g = m({"cold": "cold", "warm": "mantle"}[kind] if lit else "rubber")
    s.box(ID, x - 0.05, x + 0.05, y - 0.03, y, z - 0.10, z + 0.10, "k")
    s.tube(ID, [(x, y - 0.02, z), (x, y - 0.10, z + 0.14), (x, y - out * 0.6, z + 0.22), (x, y - out, z + 0.12), (x, y - out, z - 0.02)], 0.014, 5)
    s.lathe("Verdigris", x, y - out, [(0.20, z - 0.16), (0.185, z - 0.10), (0.06, z - 0.04), (0.045, z + 0.02), (0.0, z + 0.03)], 12)
    s.lathe("Paint cream", x, y - out, [(0.0, z - 0.045), (0.06, z - 0.05), (0.18, z - 0.11), (0.195, z - 0.16)], 12)
    s.lathe(g, x, y - out, [(0.0, z - 0.20), (0.035, z - 0.185), (0.045, z - 0.14), (0.02, z - 0.07)], 8)
    s.flush("Yard lamp")
    if lit:
        light("spot", (x, y - out, z - 0.20), COLD if kind == "cold" else TUNGSTEN, watts * GAIN, "night", 0.05, aim=(x, y - out - 0.25, 0), angle=140, blend=0.7, name="Yard lamp")


def tube_lamp(x=0.0, z=3.4, w=1.2, watts=60, y=0.0, lit=True):
    """A cold tube in a tin trough on the wall."""
    s = F.Soup(f"tube{x}{z}")
    s.box("Zinc", x - w / 2 - 0.05, x + w / 2 + 0.05, y - 0.16, y, z, z + 0.07, "k")
    s.prism("Zinc", [(y - 0.16, z), (y - 0.22, z - 0.05), (y - 0.215, z - 0.05), (y - 0.15, z + 0.002)], x - w / 2 - 0.05, x + w / 2 + 0.05, "x", ends=2)
    s.tube(m("cold") if lit else m("rubber"), [(x - w / 2, y - 0.09, z - 0.03), (x + w / 2, y - 0.09, z - 0.03)], 0.016, 6)
    for q in (-1, 1):
        s.box("Zinc", x + q * w / 2 - 0.02, x + q * w / 2 + 0.02, y - 0.115, y - 0.065, z - 0.055, z, "t")
    s.tube(ID, [(x + w / 2 - 0.1, y - 0.03, z + 0.07), (x + w / 2 - 0.1, y - 0.03, z + 0.8)], 0.012, 4)
    s.flush("Tube lamp")
    if lit:
        light("area", (x, y - 0.12, z - 0.07), COLD, watts * GAIN * 0.6, "night", w, aim=(x, y - 0.9, 0), size_y=0.08, name="Tube lamp")


def bulb(x, y, z, drop=0.8, watts=70, color=TUNGSTEN, shade=False):
    """A bare bulb on its flex, z the bulb."""
    s = F.Soup(f"bulb{x}{y}")
    s.tube(m("rubber"), [(x, y, z + 0.09), (x + 0.01, y, z + drop * 0.5), (x, y, z + drop)], 0.006, 4)
    s.lathe(m("rubber"), x, y, [(0.0, z + 0.02), (0.022, z + 0.02), (0.020, z + 0.09), (0.0, z + 0.10)], 7)
    s.lathe(m("mantle"), x, y, [(0.0, z - 0.075), (0.028, z - 0.062), (0.036, z - 0.035), (0.026, z), (0.013, z + 0.025)], 8)
    if shade:
        s.lathe("Verdigris", x, y, [(0.21, z - 0.03), (0.19, z + 0.02), (0.05, z + 0.09), (0.0, z + 0.10)], 14)
        s.lathe("Paint cream", x, y, [(0.0, z + 0.085), (0.045, z + 0.08), (0.185, z + 0.012), (0.205, z - 0.03)], 14)
    s.flush("Bulb")
    if shade:
        light("spot", (x, y, z - 0.09), color, watts * GAIN, "night", 0.05, aim=(x, y, z - 2), angle=145, blend=0.7, name="Bulb")
    else:
        light("point", (x, y, z - 0.10), color, watts * GAIN, "night", 0.04, name="Bulb")


def flood(p, aim, color=TUNGSTEN, watts=160, angle=62):
    """A works floodlight on a short post, p its foot, thrown at a wall. City metres."""
    p, a = Vector(p), Vector(aim); d = a - p; yaw = math.degrees(math.atan2(d.x, -d.y)); up = math.atan2(d.z - 0.5, math.hypot(d.x, d.y))
    s = F.Soup(f"flood{p.x}{p.y}")
    with at(p.x, p.y, p.z, yaw):
        s.tube(ID, [(0, 0, 0), (0, 0, 0.34)], 0.025, 6); s.box(ID, -0.16, 0.16, -0.10, 0.10, 0, 0.02, "b")
        c, n = math.cos(up), math.sin(up)
        q = lambda x, y, z: (x, y * c + z * n, 0.5 - y * n + z * c)
        f = [q(x, -0.09, z) for x, z in ((-0.24, -0.17), (0.24, -0.17), (0.24, 0.17), (-0.24, 0.17))]; k = [q(x, 0.13, z) for x, z in ((-0.13, -0.10), (0.13, -0.10), (0.13, 0.10), (-0.13, 0.10))]
        s.add("Verdigris", f + k, [(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4), (4, 7, 6, 5)])
        s.add(m("mantle"), [q(x, -0.075, z) for x, z in ((-0.21, -0.14), (0.21, -0.14), (0.21, 0.14), (-0.21, 0.14))], ((0, 1, 2, 3),))
        s.flush("Floodlight")
        w = Vector(q(0, -0.16, 0))
        light("spot", tuple(w), color, watts * GAIN, "night", 0.12, aim=tuple(w + Vector((0, -c, n)) * 5), angle=angle, blend=0.8, name="Floodlight")


# ---------------------------------------------------------------- the big neon blade
def blade(text, h=1.2, z=4.6, color="red", edge="amber", out=0.35, dead=(), r=0.030, crown=True, paint="oxblood"):
    """A tall sign standing out from a wall, a letter to a line, meant to be read from three streets away. Letters glow in their troughs, tubes over them."""
    n, w = len(text), h * 1.30
    tall = n * h * 1.17 + h * 0.62
    cy = -(out + w / 2)
    with shops.bags("Blade", fine=70) as (b, fine):
        b.box(0, cy, z, 0.34, w, tall, paint)
        for q in (z - 0.02, z + tall - 0.04):
            b.box(0, cy, q, 0.44, w + 0.10, 0.08, "steel")
        if crown:                                              # three steps, as on everything in this town that was once new
            for i, k in enumerate((0.74, 0.48, 0.22)):
                b.box(0, cy, z + tall + 0.04 + i * 0.22, 0.30 - 0.06 * i, w * k, 0.22, paint); b.box(0, cy, z + tall + 0.225 + i * 0.22, 0.34 - 0.06 * i, w * k + 0.05, 0.035, "steel")
        for s in (90, -90):
            with b.at(0, cy, 0, s), fine.at(0, cy, 0, s):
                for i, c in enumerate(text.upper()):
                    q = z + tall - h * 0.36 - (i + 1) * h * 1.17 + h * 0.17
                    on = i not in dead
                    shops.channel(b, c, 0, -0.205, q, h, "glow:red" if on and color == "red" else "chip:cream", "steel", 0.035, fit=w * 0.80)
                    shops.neon(b, fine, c, 0, -0.255, q + h * 0.06, h * 0.88, color, dead=() if on else (0,), back=0.05, r=r, fit=w * 0.72)
                for x in (-w / 2 + 0.07, w / 2 - 0.07):
                    b.tube([(x, -0.17, z + 0.10), (x, -0.205, z + 0.10), (x, -0.205, z + tall - 0.10), (x, -0.17, z + tall - 0.10)], r * 0.75, "neon." + edge, 5)
        for q in np.linspace(z + 0.4, z + tall - 0.4, 4):
            b.box(0, -out / 2, q, 0.09, out, 0.09, "steel"); fine.box(0, -0.012, q - 0.11, 0.26, 0.024, 0.31, "steel", 0.006)
        for sx in (-1, 1):
            b.rod((sx * 0.9, -0.02, z + tall * 0.94), (0, cy, z + tall + 0.02), 0.011, "steel", 4)
    for s in (-1, 1):
        for q in (0.14, 0.5, 0.86):
            shops.ball(s * 0.75, cy - 0.05, z + tall * q, color, 20 * n * h, 0.5, "Blade light")
    return z + tall


# ---------------------------------------------------------------- yards
def cloth(s, mat_, x, z, w, h, sway=0.0, seed=0):
    """A wet thing pegged to a line: both sides of it, heavy at the hem."""
    r = random.Random(seed); n, k = 7, 4
    ph, v = r.uniform(0, 6), []
    for j in range(k + 1):
        t = j / k
        for i in range(n + 1):
            u = i / n
            v.append((x - w / 2 + w * u * (1 - 0.05 * t) + 0.02 * t, sway * t * t + 0.035 * t * math.sin(u * 9 + ph) + 0.012 * math.sin(u * 23 + ph), z - h * t - 0.02 * math.sin(u * math.pi) * (1 - t)))
    f = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(k) for i in range(n)]
    s.add(mat_, v, f); s.add(mat_, [(a, b + 0.006, c) for a, b, c in v], [q[::-1] for q in f])


def laundry(p, q, seed=0, things=None, sag=0.05):
    """A line from p to q with what somebody forgot when the rain came. things: widths, heights and materials; None: a few by seed. Call it outside at()."""
    p, q = Vector(p), Vector(q); d = q - p; L = math.hypot(d.x, d.y); r = random.Random(seed)
    s = F.Soup(f"laundry{seed}")
    drop = lambda t: -4 * sag * L * t * (1 - t)
    with s.turn(p.x, p.y, p.z, math.degrees(math.atan2(d.y, d.x))):
        s.tube(m("rubber"), [(L * t, 0, d.z * t + drop(t)) for t in np.linspace(0, 1, 9)], 0.007, 3)
        if things is None:
            things = [(r.choice((0.9, 1.25, 0.45, 0.42, 0.6)), 0, r.choice(("Paint cream", "Paint cream", "Stucco red", "Paint cream", "Paint dark"))) for _ in range(max(2, int(L / 1.4)))]
        x = r.uniform(0.4, 0.9)
        for i, (w, h, c) in enumerate(things):
            if x + w > L - 0.3:
                break
            t = (x + w / 2) / L
            cloth(s, c, x + w / 2, d.z * t + drop(t) + 0.01, w, h or (1.35 if w > 0.8 else r.uniform(0.6, 0.95)), r.uniform(-0.12, 0.12), seed * 11 + i)
            with s.near(28):
                for e in (x + 0.05, x + w - 0.05):
                    s.box("Old timber", e - 0.008, e + 0.008, -0.012, 0.018, d.z * t + drop(t) - 0.05, d.z * t + drop(t) + 0.035, "")
            x += w + r.choice((0.06, 0.12, 0.5, 0.9))
    s.flush("Laundry")


def duct(x=0.0, z0=2.6, z1=15.0, w=0.46, out=0.42, hood=True):
    """A kitchen's extract going up a back wall: tin boxes flanged together, greasy at the joints, a cowl at the top."""
    s = F.Soup(f"duct{x}{z1}")
    s.box("Zinc", x - w / 2, x + w / 2, -0.08 - out, -0.08, z0 + 0.3, z1, "tb")
    s.prism("Zinc", [(-0.0, z0 - 0.15), (-0.0, z0 + 0.35), (-0.08, z0 + 0.35), (-0.08 - out, z0 + 0.3), (-0.08 - out, z0 + 0.12)], x - w / 2, x + w / 2, "x", ends=2)
    z = z0 + 1.2
    while z < z1 - 0.4:
        s.box("Zinc", x - w / 2 - 0.03, x + w / 2 + 0.03, -0.11 - out, -0.05, z, z + 0.05, "")
        s.box(ID, x - w / 2 - 0.07, x + w / 2 + 0.07, -0.05, 0.0, z + 0.55, z + 0.60, "k")
        z += 1.35
    if hood:
        s.tube("Zinc", [(x, -0.08 - out / 2, z1 - 0.05), (x, -0.08 - out / 2, z1 + 0.35), (x, -0.25 - out / 2, z1 + 0.62), (x, -0.62 - out / 2, z1 + 0.66)], w * 0.42, 8)
    s.flush("Duct")


def keg(s, x, y, z=0.0, m_="Zinc"):
    p = [(0.17, 0.0), (0.185, 0.03), (0.17, 0.07), (0.195, 0.12), (0.20, 0.17), (0.196, 0.24), (0.20, 0.31), (0.195, 0.36), (0.17, 0.41), (0.185, 0.45), (0.17, 0.48), (0.155, 0.45), (0.0, 0.44)]
    s.lathe(m_, x, y, [(a, z + b) for a, b in p], 12)


def kegs(spots, m_="Zinc"):
    s = F.Soup("kegs")
    for x, y, z in spots:
        keg(s, x, y, z, m_)
    s.flush("Kegs")


def cellar_doors(w=1.5, d=1.5, h=0.75):
    """Two iron flaps on brick cheeks where the barrels go down; the wall is at y 0, they slope away from it to -d."""
    s = F.Soup("cellar")
    for q in (-1, 1):
        a, b = sorted((q * w / 2, q * (w / 2 + 0.22)))
        s.prism("Brick soot", [(0, 0), (0, h), (-0.1, h), (-d, 0.18), (-d, 0)], a, b, "x", ends=2)
        s.prism("Dressed stone", [(0, h), (0, h + 0.07), (-0.12, h + 0.07), (-d - 0.05, 0.24), (-d - 0.05, 0.17), (-0.1, h)], a - 0.03, b + 0.03, "x", ends=2)
    s.box("Dressed stone", -w / 2, w / 2, -d - 0.03, -d + 0.12, 0, 0.17, "b")
    e = lambda t, up=0.0: (-0.06 - (d - 0.12) * t, h - 0.02 - (h - 0.20) * t + up)
    for q in (-1, 1):
        a, b = sorted((q * 0.008, q * (w / 2 - 0.01)))
        s.add("Zinc", [(a, *e(1)), (b, *e(1)), (b, *e(0)), (a, *e(0))], ((0, 1, 2, 3),))
        with s.near(45):
            for t in (0.03, 0.34, 0.66, 0.97):
                s.add(ID, [(a, *e(t + 0.02, 0.006)), (b, *e(t + 0.02, 0.006)), (b, *e(t - 0.02, 0.006)), (a, *e(t - 0.02, 0.006))], ((0, 1, 2, 3),))
            s.tube(ID, [(q * 0.12, *e(0.62, 0.01)), (q * 0.12, *e(0.60, 0.06)), (q * 0.12, *e(0.52, 0.06)), (q * 0.12, *e(0.50, 0.01))], 0.010, 5)
    s.flush("Cellar doors")


def meters(x=0.0, z=1.2, n=3):
    """Gas and electric boxes on a back wall, with the pipes that feed them."""
    s = F.Soup(f"meters{x}")
    r = s.rng
    q = x
    for i in range(n):
        w, h, d = r.choice(((0.34, 0.46, 0.18), (0.28, 0.36, 0.15), (0.5, 0.62, 0.2)))
        z0 = z + r.uniform(-0.12, 0.12)
        s.block(r.choice(("Zinc", "Verdigris", "Zinc")), q, q + w, -d, 0, z0, z0 + h, 0.012)
        s.tube(ID, [(q + w / 2, -0.06, z0 + h), (q + w / 2, -0.06, z + 1.5 + 0.12 * i), (q + w / 2 + 0.9, -0.06, z + 1.5 + 0.12 * i)], 0.018, 5)
        s.tube(ID, [(q + w / 2, -0.06, z0), (q + w / 2, -0.06, 0.0)], 0.022, 5)
        with s.near(28):
            s.box("Paint cream", q + 0.06, q + w - 0.06, -d - 0.004, -d, z0 + h * 0.55, z0 + h * 0.8, "k")
        q += w + r.uniform(0.05, 0.16)
    s.flush("Meters")


# ---------------------------------------------------------------- docks
def dock(L, h=1.05, d=2.0, steps="left", bumpers=()):
    """A loading platform against a wall at y 0, reaching to -d. bumpers: x of each lorry place. steps at one end."""
    s = F.Soup(f"dock{L}")
    st, ru = m("stone"), m("rubber")
    s.box(st, 0, L, -d, 0, 0, h, "kb")
    s.box(ID, 0, L, -d - 0.012, -d + 0.12, h - 0.16, h + 0.006, "kb")
    n = 6
    side = -1 if steps == "left" else 1
    if steps:
        x0 = 0 if side < 0 else L
        for i in range(n):
            a, b = sorted((x0 + side * i * 0.28, x0 + side * (i + 1) * 0.28))
            s.box(st, a, b, -1.15, 0, 0, h * (n - i) / (n + 1), "kb")
        z = lambda i: h * (n - i) / (n + 1)
        s.tube(ID, [(x0, -1.12, h + 0.9), (x0 + side * n * 0.28, -1.12, 0.95)], 0.02, 5)
        for i in (0, 3, 5):
            s.tube(ID, [(x0 + side * (i * 0.28 + 0.14), -1.12, z(i)), (x0 + side * (i * 0.28 + 0.14), -1.12, z(i) + 0.95)], 0.017, 5)
    for x in bumpers:
        for q in (-0.75, 0.75):
            s.block(ru, x + q - 0.13, x + q + 0.13, -d - 0.13, -d, h - 0.55, h - 0.08, 0.02)
        s.box("Zinc", x - 0.8, x + 0.8, -d - 0.02, -d + 0.45, h + 0.006, h + 0.022, "b")
    s.flush("Dock")


def canopy(L, out=2.8, z=4.4, m_="Corrugated", rods=3, fall=0.25):
    """A tin roof over a dock, hung from the wall on rods."""
    s = F.Soup(f"canopy{L}{z}")
    up = lambda y: z + fall * (-y / out)                       # climbs outward, so the rain runs back to the gutter
    a, b = (0.0, up(0)), (-out, up(-out))
    v = [(0, a[0], a[1]), (L, a[0], a[1]), (L, b[0], b[1]), (0, b[0], b[1])]
    s.add(m_, v, ((0, 1, 2, 3),)); s.add(m_, [(x, y, q + 0.02) for x, y, q in v], ((3, 2, 1, 0),))
    s.box(ID, -0.03, L + 0.03, -out - 0.05, -out + 0.02, b[1] - 0.14, b[1] + 0.05, "")
    s.box("Zinc", 0, L, -0.16, -0.01, a[1] - 0.12, a[1] - 0.01, "kt")
    n = rods
    for i in range(n):
        x = 0.35 + (L - 0.7) * i / max(1, n - 1)
        s.tube(ID, [(x, 0.0, z + 1.7), (x, -out + 0.15, b[1] + 0.03)], 0.016, 5)
        s.prism(ID, [(0, a[1] - 0.16), (0, a[1] - 0.02), (-out + 0.03, b[1] - 0.02), (-out + 0.03, b[1] - 0.10)], x - 0.035, x + 0.035, "x", ends=2)
        s.box(ID, x - 0.10, x + 0.10, -0.03, 0, z + 1.55, z + 1.85, "k")
    s.flush("Canopy")


def roller(s, x, w, h, z=0.0, up=0.0, y=0.0, color="Corrugated"):
    """A roller door in front of a wall face, in its own steel frame. up: how far it stands open, 0..1; what is behind an open one is yours."""
    a, b = x - w / 2, x + w / 2
    for q in (a - 0.12, b):
        s.box(ID, q, q + 0.12, y - 0.10, y + 0.02, z, z + h + 0.1, "kb")
    s.box("Zinc", a - 0.16, b + 0.16, y - 0.36, y + 0.0, z + h, z + h + 0.42, "k")
    e = z + h * up
    s.box(color, a, b, y - 0.06, y - 0.02, e, z + h, "tlr", turn=1)
    s.box(ID, a, b, y - 0.08, y, e, e + 0.09, "")


# ---------------------------------------------------------------- the works: a front of big steel windows, which the kit's styles do not reach
def bigwindow(s, x, z, w, h, y=0.22, rise=0.0, frame="Paint dark", pane=0.46, vent=True, room=None):
    """A factory light w by h. room None: nothing behind it, so model the room; otherwise as facade.window's lit (0..2)."""
    r = s.rng
    x0, x1, z1 = x - w / 2, x + w / 2, z + h
    o = F._outline(x0, x1, z, z1, rise)
    s.ring(frame, o, F._inset(o, 0.045), y, y + 0.06)
    nx, nz = max(3, round(w / pane)), max(3, round(h / (pane * 1.15)))
    px, pz = w / nx, h / nz
    big = [k for k in range(1, nx) if k % 3 == 0 and nx - k > 1]
    tops = lambda q: F._under(o, q) if rise else z1
    for k in big:
        c = x0 + k * px
        s.box(frame, c - 0.028, c + 0.028, y - 0.006, y + 0.05, z, tops(c) - 0.01, "ktb")
    rows = [k for k in range(1, nz) if k % 3 == 0 and nz - k > 1]
    for k in rows:
        s.box(frame, x0 + 0.02, x1 - 0.02, y - 0.003, y + 0.045, z + k * pz - 0.022, z + k * pz + 0.022, "klr")
    cols, lots = [0] + big + [nx], [0] + rows + [nz]
    for i, j in zip(cols, cols[1:]):
        for a, b in zip(lots, lots[1:]):
            F._glass(s, x0 + i * px, x0 + j * px, z + a * pz, min(z + b * pz, z1 - rise), y + 0.035, 0.010)
    if rise:
        s.flat("Window glass", F._over(x0, x1, z1, rise), y + 0.035)
    with s.near(75):
        for k in range(1, nx):
            if k not in big:
                c = x0 + k * px; F._bar(s, frame, (c, z + 0.03), (c, tops(c) - 0.02), y + 0.006, 0.026, 0.022)
        for k in range(1, nz):
            if k not in rows and z + k * pz < z1 - rise + 0.02:
                F._bar(s, frame, (x0 + 0.03, z + k * pz), (x1 - 0.03, z + k * pz), y + 0.009, 0.026, 0.022)
    for _ in range(r.choice((0, 1, 1, 2, 3))):
        i, j = r.randrange(nx), r.randrange(max(1, nz - 2))
        s.quad(r.choice(("Paint cream", "Paint dark", "Zinc", "Old timber")), (x0 + i * px, y + 0.026, z + j * pz), (x0 + (i + 1) * px, y + 0.026, z + j * pz), (x0 + (i + 1) * px, y + 0.026, z + (j + 1) * pz), (x0 + i * px, y + 0.026, z + (j + 1) * pz))
    if vent and big:
        i, j = r.choice([0] + big[:-1]), (rows[0] if rows else 1)
        tip = r.choice((0, 0, 0.14, 0.26)); a, b, c, d = x0 + i * px, x0 + min(nx, i + 3) * px, z + j * pz, z + min(nz, j + 2) * pz
        if tip:
            q = lambda u, t: (u, y - 0.014 - tip * (d - t), t + 0.04 * (d - t) * tip)
            v = [q(a, c), q(b, c), q(b, d), q(a, d), q(a + 0.04, c + 0.04), q(b - 0.04, c + 0.04), q(b - 0.04, d - 0.04), q(a + 0.04, d - 0.04)]
            s.add(frame, v, [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)]); s.add("Window glass", v[4:], ((0, 1, 2, 3),))
    if room is not None:
        F._inside(s, x, z, w, h, y + 0.05, room, "office", r.choice(("bare", "bare", "blind", "slats")))


def works(s, L, storeys, bays, wall="Brick soot", trim="Dressed stone", pier=(0.8, 0.16), top=None, base=0.0, basem="Granite", holes=(), arches="Brick red", pierm=None):
    """One front of a works, 0..L. storeys: dicts of z0, z1, w, h, sill, rise, lit (a list, one a bay: None real room behind, or 0..2), skip (bays without a window).
    holes: more openings (x0, x1, z0, z1). Returns the middles of the bays."""
    n = bays; bw = L / n; mid = [(i + 0.5) * bw for i in range(n)]
    off = (s.rng.random() * 5, s.rng.random() * 5, 0)
    for q in storeys:
        w, h, sill, rise = min(q["w"], bw - pier[0] - 0.1), q["h"], q["z0"] + q["sill"], q.get("rise", 0.0)
        skip, deep = q.get("skip", ()), q.get("deep", 0.24)
        hs = [(x - w / 2, x + w / 2, sill, sill + h, rise) for i, x in enumerate(mid) if i not in skip] + [tuple(e) + (0,) * (5 - len(e)) for e in holes if e[2] >= q["z0"] - 0.01 and e[3] <= q["z1"] + 0.01]
        s.wall(wall, 0, L, q["z0"], q["z1"], hs, off=off)
        for i, x in enumerate(mid):
            if i in skip:
                continue
            o = F._outline(x - w / 2, x + w / 2, sill, sill + h, rise)
            s.reveal(wall, o, 0, deep, off=off)
            lit = q["lit"][i % len(q["lit"])] if isinstance(q["lit"], (list, tuple)) else q["lit"]
            bigwindow(s, x, sill, w, h, deep - 0.02, rise, room=lit, pane=q.get("pane", 0.46))
            F._sill(s, x, sill, w, trim, 0.08, 0.14)
            if rise:
                with s.near(60):
                    F._voussoirs(s, x, sill + h, w, rise, arches, 0.32)
            elif q.get("lintel", True):
                s.block(trim, x - w / 2 - 0.12, x + w / 2 + 0.12, -0.03, 0.05, sill + h, sill + h + 0.26, 0.014)
    z0, z1 = storeys[0]["z0"], top or storeys[-1]["z1"]
    if pier[1]:
        half = pier[0] / 2
        for i in range(n + 1):
            x = min(max(i * bw, half), L - half)
            over = [e[3] + 0.3 for e in holes if e[0] < x + half and e[1] > x - half and e[2] < z0 + 1]
            zz = max(over) if over else z0
            s.box(pierm or wall, x - half, x + half, -pier[1], 0, zz, z1, "kt" + ("" if over else "b"), off=off)
            s.prism(trim, [(0, z1 - 0.02), (-pier[1] - 0.04, z1 - 0.02), (-pier[1] - 0.04, z1 + 0.10), (0, z1 + 0.30)], x - half - 0.04, x + half + 0.04, "x", ends=2)
            if base and not over:
                s.box(basem, x - half - 0.03, x + half + 0.03, -pier[1] - 0.04, 0, z0, z0 + base, "kb")
    return mid


def coping(s, path, z, h=0.8, wall="Brick soot", roof=None, cap="Dressed stone", thick=0.32):
    """A parapet along a path as the street sees it (left to right)."""
    F.parapet(s, path, z, z + h, wall, cap, thick, roof=roof if roof is not None else z)


def stack(x, y, h=30.0, r=1.7, m_="Brick red", band="Dressed stone", z=0.0, sides=18):
    """A works chimney: square foot, round shaft, a crown with iron hoops, a ladder up it."""
    s = F.Soup("stack")
    b = r * 1.35
    s.box(m_, x - b, x + b, y - b, y + b, z, z + 5.0, "tb")
    s.box(band, x - b - 0.12, x + b + 0.12, y - b - 0.12, y + b + 0.12, z + 5.0, z + 5.35, "")
    F.M(m_); t = K.MATS[m_]["tile"]
    a = np.arange(sides) * 2 * math.pi / sides
    prof = [(r, 5.35), (r * 0.93, 5.35 + (h - 9) * 0.35), (r * 0.86, 5.35 + (h - 9) * 0.7), (r * 0.80, h - 2.6)]
    v = [(x + q * math.cos(k), y + q * math.sin(k), z + e) for q, e in prof for k in a]
    f, uv = [], []
    for j in range(len(prof) - 1):
        for i in range(sides):
            f.append((j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i))
            u0, u1 = [2 * math.pi * r * 0.9 * k / sides / t for k in (i, i + 1)]
            uv.append([(u0, prof[j][1] / t), (u1, prof[j][1] / t), (u1, prof[j + 1][1] / t), (u0, prof[j + 1][1] / t)])
    s.add(m_, v, f, uv=uv)
    q = r * 0.80
    s.lathe(band, x, y, [(q, z + h - 2.62), (q + 0.16, z + h - 2.5), (q + 0.16, z + h - 2.25), (q + 0.02, z + h - 2.15)], sides)
    s.lathe("Brick soot", x, y, [(q + 0.02, z + h - 2.16), (q + 0.06, z + h - 0.9), (q + 0.26, z + h - 0.55), (q + 0.26, z + h - 0.12), (q + 0.12, z + h), (q - 0.22, z + h), (q - 0.22, z + h - 1.2)], sides)
    thick = lambda e: r + (q - r) * (e - 5.35) / (h - 2.6 - 5.35)
    for e in (8.5, 12, 16, 20, 24):
        if e < h - 3:
            k = thick(e)
            s.lathe(ID, x, y, [(k + 0.012, z + e), (k + 0.03, z + e + 0.01), (k + 0.03, z + e + 0.09), (k + 0.012, z + e + 0.10)], sides)
    with s.near(90):
        for q_ in (-0.2, 0.2):
            s.tube(ID, [(x + q_, y - r - 0.16, z + 5.4), (x + q_, y - q - 0.16, z + h - 0.6)], 0.016, 4)
        for i in range(int((h - 6) / 0.42)):
            e = 5.6 + i * 0.42; k = thick(min(e, h - 2.6))
            s.tube(ID, [(x - 0.2, y - k - 0.16, z + e), (x + 0.2, y - k - 0.16, z + e)], 0.010, 3)
    s.flush("Works chimney")
    return h


def neighbours():
    """The blocks around this one come finished, and bring materials whose names this block may want for itself: put those out of the way."""
    for o in bpy.data.objects:
        if o.name.startswith("Backdrop"):
            o["own"] = True
    for q in list(bpy.data.materials):
        if q.name not in K.MATS and not q.name.startswith("~") and q.users:
            q.name = "Backdrop " + q.name
