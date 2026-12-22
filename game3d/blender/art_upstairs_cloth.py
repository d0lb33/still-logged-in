"""Cloth for the booth, dropped once and kept: a dust sheet over the second projector, Maya's shirt round the back of a chair, a rag over a bench edge.
  Blender -b --factory-startup -P blender/art_upstairs_cloth.py -- [sheet] [shirt] [rag]
Writes art/upstairs_NAME.npz (corners, faces, and for the shirt which grid each came from). rooms/upstairs.py reads them."""
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "films" / "look"))
import bpy  # noqa: E402
import lib  # noqa: E402
from lib import C, mesh, box, lathe, tube, lamp  # noqa: E402

rng = np.random.default_rng(7)


def solid(o, grip=80.0, out=0.006):
    C.view_layer.update()
    m = o.modifiers.new("Hit", "COLLISION")
    o.collision.thickness_outer, o.collision.cloth_friction = out, grip
    return o


def drop(o, frames, pin=None, bend=0.6, stiff=15, mass=0.3, grow=0.0, self_=True, near=0.006, steps=9, air=1.0):
    m = o.modifiers.new("Cloth", "CLOTH")
    s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.air_damping = steps, mass, air
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness, s.bending_stiffness = stiff * 0.5, bend
    s.shrink_min = -grow
    if pin:
        g = o.vertex_groups.new(name="Pin")
        for i, w in pin.items():
            g.add([i], w, "REPLACE")
        s.vertex_group_mass = "Pin"
    c.use_collision, c.distance_min, c.collision_quality = True, near, 4
    c.use_self_collision, c.self_distance_min = self_, near * 0.7
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    C.scene.frame_end = frames
    for f in range(1, frames + 1):
        C.scene.frame_set(f)
    e = o.evaluated_get(C.evaluated_depsgraph_get())
    d = e.to_mesh()
    v = np.array([tuple(o.matrix_world @ q.co) for q in d.vertices])
    f = np.array([tuple(p.vertices) for p in d.polygons])
    print(o.name, len(v), "corners", v.min(0).round(2), v.max(0).round(2), flush=True)
    return v, f


def grid(nu, nv, f):
    v = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    return v, [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]


def look(name, v, f, eye, aim):
    """A quick grey picture of it."""
    for o in list(bpy.data.objects):
        if o.modifiers.get("Cloth"):
            bpy.data.objects.remove(o)
    g = lib.Graph("grey")
    g.surface(Base_Color=(0.5, 0.5, 0.5), Roughness=0.8)
    for o in bpy.data.objects:
        o.data.materials.clear()
        o.data.materials.append(g.mat)
    mesh([tuple(p) for p in v], [tuple(int(i) for i in t) for t in f], g.mat, name, smooth=180)
    C.scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.15
    d = bpy.data.lights.new("L", "AREA"); d.energy, d.size = 60, 0.6
    o = lib.put(d, "L", (eye[0] + 1.4, eye[1] - 0.4, eye[2] + 1.0))
    o.rotation_euler = (lib.Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    lib.setup(900, 900, 48, 100, 0.5)
    lib.camera(eye, aim, 40, 11, level=False)
    C.scene.render.filepath = str(ROOT / "build" / "upstairs" / f"cloth_{name}.png")
    bpy.ops.render.render(write_still=True)


def sheet():
    """Metres from the floor under the second projector's lens axis: x across, y as in the room."""
    lib.fresh()
    m = lamp("m", (1, 1, 1), 1)
    hits = [box(0, 10.62, 0.86, 0.46, 0.84, 0.74, m, 0.03), box(-0.05, 11.32, 0.80, 0.26, 0.44, 0.62, m, 0.02), box(0, 10.6, 0.0, 0.40, 0.72, 0.9, m, 0.03), box(0, 11.68, 1.14, 0.12, 0.3, 0.12, m, 0.03),
            box(0, 10.35, 0.0, 0.56, 0.2, 0.06, m, 0.01), box(-0.12, 11.3, 1.4, 0.05, 0.05, 0.5, m, 0.01)]
    for z, y, r in ((1.90, 11.49, 0.27), (0.48, 11.23, 0.27)):
        hits.append(lathe([(0.001, -0.035), (r, -0.035), (r + 0.004, 0), (r, 0.035), (0.001, 0.035)], m, sides=40, loc=(0, y, z), rot=(0, math.pi / 2, 0)))
    hits.append(mesh([(-4, 7, 0), (4, 7, 0), (4, 15, 0), (-4, 15, 0)], [(0, 1, 2, 3)], m))
    for o in hits:
        solid(o)
    W, L = 3.5, 3.05
    v, f = grid(80, 70, lambda a, b: ((a - 0.5) * W + 0.10, 11.02 + (b - 0.5) * L - 0.18, 2.195 + 0.012 * math.sin(a * 19 + b * 5) + 0.01 * math.sin(b * 23)))
    v = [(x * math.cos(0.09) - (y - 11) * math.sin(0.09), 11 + x * math.sin(0.09) + (y - 11) * math.cos(0.09), z) for x, y, z in v]
    v, f = drop(mesh(v, f, m, "Dust sheet"), 150, {i: 1.0 for i, p in enumerate(v) if abs(p[0]) < 0.05 and abs(p[1] - 11.49) < 0.07}, bend=0.9, stiff=18, mass=0.45, near=0.012)
    np.savez(ROOT / "art" / "upstairs_sheet.npz", v=v, f=f)
    look("sheet", v, f, (2.6, 8.6, 1.7), (0, 11.2, 1.1))


def chair_hits(m):
    """The parts of the chair in rooms/upstairs.py that cloth can touch. The seat is centred on 0, 0 and faces +y."""
    out = []
    arc_ = [(0.215 * math.sin(a), -0.115 - 0.105 * math.cos(a)) for a in np.linspace(-1.05, 1.05, 24)]
    n = lib.offsets(arc_)
    prof = [(-0.011, 0.775), (0.011, 0.775), (0.013, 0.83), (0.011, 0.872), (0.0, 0.88), (-0.011, 0.872), (-0.013, 0.83), (-0.011, 0.775)]
    out.append(lib.sweep(arc_, prof, m, "Crest", cap=True))
    for a in (-0.92, -0.46, 0, 0.46, 0.92):
        x, y = 0.215 * math.sin(a), -0.115 - 0.105 * math.cos(a)
        t = lathe([(0.011, 0.45), (0.011, 0.80)], m, sides=12)
        t.location = (x * 0.94, y + 0.02, 0)
        out.append(t)
    out.append(lathe([(0.001, 0.425), (0.205, 0.425), (0.215, 0.44), (0.205, 0.455), (0.001, 0.448)], m, "Seat", sides=48))
    out.append(mesh([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [(0, 1, 2, 3)], m))
    return out


def shirt():
    """Body, then two sleeves, each a grid. The body starts at one edge of the open front and goes round behind the chair back to the other."""
    lib.fresh()
    m = lamp("m", (1, 1, 1), 1)
    for o in chair_hits(m):
        solid(o, 80, 0.005)
    NU, NV = 76, 40
    cy = -0.205

    def body(u, v):
        a = math.radians(90 + 12) + u * math.radians(336)          # open at the front, +y
        k = v / 0.22
        if v < 0.22:                                               # yoke and shoulders
            q = k ** 0.8
            rx, ry, z = 0.072 + 0.170 * q, 0.062 + 0.030 * q, 0.945 - 0.062 * k ** 1.5
        else:
            s = (v - 0.22) / 0.78
            rx, ry, z = 0.242 - 0.012 * s, 0.092 + 0.02 * s, 0.883 - 0.64 * s
        c, s_ = math.cos(a), math.sin(a)
        p = 0.62 if v > 0.1 else 1.0
        x, y = rx * abs(c) ** p * (1 if c > 0 else -1), ry * abs(s_) ** 0.8 * (1 if s_ > 0 else -1)
        x, y = x, cy + y
        if s_ > 0.05 and z < 0.50:                                 # the tails of the front lie along the seat
            over = 0.50 - z
            y, z = y + over * 0.92, 0.50 + 0.02 * math.sin(over * 30)
        return x, y + 0.004 * math.sin(u * 60 + v * 9), z
    v, f = grid(NU, NV, body)
    pin = {}
    for j in range(NV + 1):
        w = 1.0 if j / NV < 0.16 else max(0.0, 1 - (j / NV - 0.16) / 0.10)
        if w > 0:
            for i in range(NU + 1):
                pin[j * (NU + 1) + i] = w
    parts = [(0, NU + 1, NV + 1)]
    SU, SV = 22, 26
    for sx in (-1, 1):
        base = len(v)

        def sleeve(u, t):
            a = u * 2 * math.pi
            r = 0.080 - 0.022 * t
            bend_ = 0.02 * math.sin(t * 3)
            lean = min(1, t * 4)
            return (sx * (0.215 + 0.045 * lean + 0.02 * t) + r * 0.72 * math.cos(a) * (0.6 + 0.4 * lean), cy + 0.0 + r * math.sin(a) + bend_, 0.872 - 0.50 * t - 0.035 * (1 - lean) * (sx * math.cos(a) * 0.9 + 0.2))
        vv, ff = grid(SU, SV, sleeve)
        # close the tube: last column is the first
        n = SU + 1
        ff = [tuple(q - SU if q % n == SU else q for q in t) for t in ff]
        v += vv
        f += [tuple(q + base for q in t) for t in ff]
        for i in range(2 * n):
            pin[base + i] = 1.0 if i < n else 0.7
        parts.append((base, n, SV + 1))
    v, f = drop(mesh(v, f, m, "Shirt"), 110, pin, bend=0.35, stiff=12, mass=0.22, grow=0.07, near=0.004, steps=12)
    for base, n, k in parts:
        q = v[base:base + n * k]
        print("part", q.min(0).round(2), q.max(0).round(2), flush=True)
    for base, n, k in parts[1:]:                                   # loose seam corners go back to their twins
        for j in range(k):
            v[base + j * n + n - 1] = v[base + j * n]
    np.savez(ROOT / "art" / "upstairs_shirt.npz", v=v, f=f, parts=np.array(parts))
    look("shirt", v, f, (0.7, 1.1, 1.1), (0, -0.1, 0.6))


def rag():
    """Over the front edge of a bench whose top is z 0 and whose edge is y 0 (bench toward -y)."""
    lib.fresh()
    m = lamp("m", (1, 1, 1), 1)
    solid(box(0, -0.4, -0.04, 2, 0.8, 0.04, m, 0.006), 80, 0.003)
    v, f = grid(34, 26, lambda a, b: ((a - 0.5) * 0.44 + 0.05 * (b - 0.5), (b - 0.42) * 0.36 + 0.03 * math.sin(a * 5), 0.012 + 0.004 * math.sin(a * 17 + b * 4) + 0.003 * math.sin(b * 13)))
    v, f = drop(mesh(v, f, m, "Rag"), 90, {i: 0.8 for i, p in enumerate(v) if p[1] < -0.09}, bend=0.25, stiff=10, mass=0.2, near=0.003, grow=0.05)
    np.savez(ROOT / "art" / "upstairs_rag.npz", v=v, f=f)
    look("rag", v, f, (0.3, 0.8, 0.4), (0, 0, -0.05))


for t in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["sheet", "shirt", "rag"]):
    globals()[t]()
