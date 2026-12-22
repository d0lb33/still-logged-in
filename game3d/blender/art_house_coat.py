"""A coat thrown over the back of a seat, cut like a coat and dropped like one. Writes art/house_coat.npz (points in the seat's own frame, triangles, picture coordinates).
Blender -b --factory-startup -P blender/art_house_coat.py -- seat.npz"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

seat = np.load(sys.argv[sys.argv.index("--") + 1])
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
C = bpy.context


def solid(name, v, f):
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in t) for t in f])
    o = bpy.data.objects.new(name, m)
    C.collection.objects.link(o)
    o.modifiers.new("c", "COLLISION")
    o.collision.thickness_outer, o.collision.cloth_friction, o.collision.damping = 0.006, 18, 0.5
    return o


solid("Seat", seat["v"], seat["f"])
solid("Floor", [(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [(0, 1, 2, 3)])

# the pattern, laid flat: x across, y from hem (0) to collar. Right half; the left is its mirror
half = [(0.0, 0.0), (0.29, 0.0), (0.275, 0.30), (0.262, 0.52), (0.275, 0.60),
        (0.355, 0.30), (0.395, 0.08), (0.515, 0.11), (0.485, 0.34), (0.415, 0.62), (0.330, 0.795), (0.235, 0.845), (0.085, 0.895), (0.05, 0.875), (0.0, 0.865)]
OPEN = {(0, 1), (6, 7), (12, 13), (13, 14)}                  # hem, cuff, neck: not sewn
STEP = 0.021
out, sewn = [], []


def run(a, b, is_open):
    n = max(1, round((Vector(b) - Vector(a)).length / STEP))
    for i in range(n):
        out.append(tuple(Vector(a).lerp(Vector(b), i / n)))
        sewn.append(not is_open)


ring = half + [(-x, y) for x, y in half[-2:0:-1]]
n, K = len(ring), len(half)
for i in range(n):
    j = (i + 1) % n
    k = (min(i, j), max(i, j)) if i < K and j < K and not (i == 0 and j == n - 1) else None
    if k is None:
        a, b = (2 * (K - 1) - i) % (2 * (K - 1)), (2 * (K - 1) - j) % (2 * (K - 1))
        k = (min(a, b), max(a, b))
    run(ring[i], ring[j], k in OPEN)
# a vertex is sewn when both edges at it are
seam = [sewn[i] and sewn[i - 1] for i in range(len(out))]
rng = np.random.default_rng(3)
pts = [Vector(p) for p in out]
edge = np.array(out)
for r in range(60):
    for c in range(-30, 31):
        p = np.array(((c + 0.5 * (r % 2)) * STEP, r * STEP * 0.866))
        if np.min(np.hypot(*(edge - p).T)) > STEP * 0.62:
            pts.append(Vector(p + (0 if abs(p[0]) < STEP * 0.6 else 1) * rng.uniform(-0.1, 0.1, 2) * STEP))
m = len(out)
P, _, T, *_ = delaunay_2d_cdt(pts, [(i, (i + 1) % m) for i in range(m)], [], 1, 1e-6)
P = [tuple(p) for p in P]
assert len(P) == len(pts), (len(P), len(pts))
V, F, UV, pic = [], [], [], []
back = {}
for i, (x, y) in enumerate(P):
    back[i] = len(V)
    V.append((x, y, 0.0 if i < m and seam[i] else 0.011))
    UV.append((x, y))
front = {}


def fr(i, side):
    """The two fronts share the seams with the back and part company down the middle, one lapped over the other."""
    if i < m and seam[i]:
        return back[i]
    if (i, side) not in front:
        x, y = P[i]
        front[i, side] = len(V)
        V.append((x, y, -0.011 - (0.006 if side else 0)))
        UV.append((x + 1.3, y))
    return front[i, side]


for t in T:
    a, b, c = t
    F.append((back[a], back[b], back[c]))
    cx = (P[a][0] + P[b][0] + P[c][0]) / 3
    cy = (P[a][1] + P[b][1] + P[c][1]) / 3
    if cy > 0.60 and abs(cx) < 0.10 * (cy - 0.60) / 0.27:       # the V of the lapels
        continue
    s = cx > 0
    F.append((fr(c, s), fr(b, s), fr(a, s)))
# the collar: a band along the neck of the back, already turned down
neck = [i for i in range(m) if P[i][1] > 0.86 and abs(P[i][0]) < 0.086]
neck.sort(key=lambda i: P[i][0])
last = [back[i] for i in neck]
for k, (d, h) in enumerate(((0.012, 0.024), (-0.012, 0.030), (-0.036, 0.030), (-0.060, 0.030))):
    new = []
    for i in neck:
        x, y = P[i]
        new.append(len(V))
        V.append((x * (1 + 0.10 * k), y + d, h))
        UV.append((x, y + 0.03 * (k + 1)))
    for a in range(len(neck) - 1):
        F += [(last[a], last[a + 1], new[a + 1]), (last[a], new[a + 1], new[a])]
    last = new
print("CUT", len(V), len(F))

# thrown face down: the waist lands on the top of the seat back, the skirt in front, the shoulders and sleeves hanging behind
turn = math.radians(9)
co = []
for x, y, z in V:
    y = 0.50 - y                                             # collar to -y, behind
    X, Y = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
    co.append((-X + 0.02, Y - 0.23, 1.075 + z + 0.02 * math.sin(X * 9) * math.cos(Y * 5)))
me = bpy.data.meshes.new("Coat")
me.from_pydata(co, [], F)
coat = bpy.data.objects.new("Coat", me)
C.collection.objects.link(coat)
C.view_layer.objects.active = coat
md = coat.modifiers.new("Cloth", "CLOTH")
s, k = md.settings, md.collision_settings
s.quality, s.mass, s.air_damping = 16, 0.40, 2.5
s.tension_stiffness = s.compression_stiffness = 30
s.shear_stiffness, s.bending_stiffness = 12, 1.8
s.tension_damping = s.compression_damping = s.shear_damping = 12
s.bending_damping = 1.0
k.use_collision, k.collision_quality, k.distance_min, k.friction = True, 5, 0.006, 20
k.use_self_collision, k.self_distance_min, k.self_friction = True, 0.005, 8
md.point_cache.frame_start, md.point_cache.frame_end = 1, 130
C.scene.frame_end = 130
for i in range(1, 131):
    C.scene.frame_set(i)
uvs = coat.data.uv_layers.new(name="Tile")
uvs.data.foreach_set("uv", [c for q in F for k in q for c in UV[k]])
thin = coat.modifiers.new("Thin", "DECIMATE")
thin.ratio = 0.5
d = coat.evaluated_get(C.evaluated_depsgraph_get()).data
v = np.array([p.co for p in d.vertices], np.float32)
F = np.array([p.vertices[:] for p in d.polygons], np.int32)
UV = np.zeros((len(v), 2), np.float32)
for q, l in zip(d.loops, d.uv_layers[0].data):
    UV[q.vertex_index] = l.uv
keep = np.unique(F)                                          # points outside the pattern belong to nothing
now = np.full(len(v), -1, np.int32)
now[keep] = np.arange(len(keep))
v, F, UV = v[keep], now[F], np.array(UV, np.float32)[keep]
print("KEPT", len(v), v.min(0), v.max(0))
np.savez_compressed(Path(__file__).resolve().parents[1] / "art/house_coat.npz", v=v, f=F, uv=UV)
