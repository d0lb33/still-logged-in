"""Somebody sitting very still in B14, for the last scene: heavy coat, collar up, a silk scarf over pinned hair. Seen only from behind.
The coat is cut a little too big for the padding inside it and let settle, so its folds are cloth folds. There is no face, and nothing where one would be.
Writes art/house_guest.npz: parts in the seat's own frame (x across, y toward the screen, z up from the row's floor), seat down.
Blender -b --factory-startup -P blender/art_house_guest.py -- seat.npz"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

seat = np.load(sys.argv[sys.argv.index("--") + 1])
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
C = bpy.context
S = C.scene
parts = {}


def obj(name, v, f):
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, t)) for t in f])
    o = bpy.data.objects.new(name, m)
    S.collection.objects.link(o)
    return o


def arrays(o):
    d = o.evaluated_get(C.evaluated_depsgraph_get()).to_mesh()
    d.calc_loop_triangles()
    return np.array([p.co for p in d.vertices], np.float64), np.array([t.vertices[:] for t in d.loop_triangles], np.int32)


def limb(p, q, r0, r1, flat=1.0, n=20):
    """A padded limb: two balls and the skin between them."""
    p, q = Vector(p), Vector(q)
    d = q - p
    M = d.to_track_quat("Z", "X").to_matrix()
    L, v, f = d.length, [], []
    prof = [(r0 * math.cos(a), r0 * math.sin(a)) for a in np.linspace(-math.pi / 2 + 0.05, 0, 6)] + [(r1 * math.cos(a), L + r1 * math.sin(a)) for a in np.linspace(0, math.pi / 2 - 0.05, 6)]
    for r, z in prof:
        v += [tuple(p + M @ Vector((r * math.cos(a), r * math.sin(a) * flat, z))) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    J = len(prof)
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(J - 1) for i in range(n)]
    f += [tuple(range(n))[::-1], tuple(range((J - 1) * n, J * n))]
    return v, f


def ell(c, r, rot=(0, 0, 0)):
    from mathutils import Euler
    M = Euler(rot).to_matrix()
    v, f, J, I = [], [], 14, 24
    for j in range(J + 1):
        t = math.pi * (0.01 + 0.98 * j / J)
        for i in range(I):
            a = 2 * math.pi * i / I
            v.append(tuple(Vector(c) + M @ Vector((r[0] * math.sin(t) * math.cos(a), r[1] * math.sin(t) * math.sin(a), -r[2] * math.cos(t)))))
    f = [(j * I + i, j * I + (i + 1) % I, (j + 1) * I + (i + 1) % I, (j + 1) * I + i) for j in range(J) for i in range(I)] + [tuple(range(I))[::-1], tuple(range(J * I, (J + 1) * I))]
    return v, f


def melt(name, shapes, voxel, smooth):
    """Shapes run together into one skin."""
    v, f = [], []
    for a, b in shapes:
        n = len(v)
        v += a
        f += [tuple(i + n for i in t) for t in b]
    o = obj(name, v, f)
    m = o.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", voxel, True
    m = o.modifiers.new("s", "SMOOTH")
    m.factor, m.iterations = 0.5, smooth
    v, f = arrays(o)
    bpy.data.objects.remove(o)
    return v, f


def thin(v, f, ratio):
    """The same shape with fewer triangles."""
    o = obj("thin", v, f)
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio = ratio
    q = arrays(o)
    bpy.data.objects.remove(o)
    return q


def person(g, lap):
    """g: how much bigger than the body underneath. Weight on the left hip, shoulders a little forward, head a little down."""
    s = [limb((-0.055, 0.075, 0.590), (0.055, 0.075, 0.590), 0.112 + g, 0.112 + g),
         limb((0.0, 0.070, 0.62), (0.003, 0.012, 0.86), 0.120 + g, 0.118 + g),
         limb((-0.075, 0.010, 0.875), (0.080, 0.010, 0.870), 0.098 + g, 0.098 + g),
         limb((-0.148, 0.036, 0.990), (0.152, 0.036, 0.982), 0.054 + g, 0.054 + g),
         limb((-0.060, 0.026, 1.005), (0.060, 0.026, 1.003), 0.060 + g, 0.060 + g)]
    for e, dz in ((-1, 0.004), (1, -0.004)):
        s += [limb((e * 0.168, 0.036, 0.978 + dz), (e * 0.212, 0.075, 0.745 + dz), 0.056 + g, 0.046 + g),
              limb((e * 0.212, 0.075, 0.745 + dz), (e * 0.075, 0.300, 0.640), 0.047 + g, 0.034 + g),
              limb((e * 0.080, 0.100, 0.585), (e * 0.085, 0.500, 0.560), 0.082 + g, 0.064 + g)]
    if lap:                                                   # the skirt of the coat goes straight from knee to knee, and falls
        s += [limb((-0.02, 0.15, 0.575), (-0.02, 0.50, 0.560), 0.080 + g, 0.066 + g), limb((-0.085, 0.545, 0.555), (0.085, 0.545, 0.555), 0.062 + g, 0.062 + g)]
        s += [limb((x, 0.572, 0.54), (x * 1.12, 0.592, 0.24), 0.050 + g, 0.046 + g) for x in (-0.10, -0.03, 0.04, 0.10)]
    return s


def solid(name, v, f, thick=0.004, fr=12):
    o = obj(name, v, f)
    o.modifiers.new("c", "COLLISION")
    o.collision.thickness_outer, o.collision.cloth_friction, o.collision.damping = thick, fr, 0.6
    return o


# ---------------------------------------------------------------- the coat
bv, bf = melt("Body", person(0.0, False), 0.014, 6)
bv, bf = np.array(bv), bf
solid("Body", bv, bf)
sv, sf = seat["v"], seat["f"]
solid("Seat", sv, sf)
cv, cf = melt("Coat", person(0.017, True), 0.0125, 7)
c3 = cv[cf].mean(1)
n3 = np.cross(cv[cf[:, 1]] - cv[cf[:, 0]], cv[cf[:, 2]] - cv[cf[:, 0]])
n3 /= np.linalg.norm(n3, axis=1, keepdims=True) + 1e-12
neck = np.hypot(c3[:, 0], (c3[:, 1] - 0.034) * 0.9) < 0.062
cuff = np.minimum(np.linalg.norm(c3 - [-0.066, 0.315, 0.637], axis=1), np.linalg.norm(c3 - [0.066, 0.315, 0.637], axis=1)) < 0.052
drop = (neck & (c3[:, 2] > 1.0)) | (c3[:, 2] < 0.235) | ((n3[:, 2] < -0.35) & (c3[:, 2] < 0.555) & (c3[:, 1] < 0.50)) | (cuff & (n3 @ np.array([0, 0.9, -0.1]) > 0.55))
cf = cf[~drop]
# keep the one big piece
used = np.unique(cf)
now = np.full(len(cv), -1)
now[used] = np.arange(len(used))
cv, cf = cv[used], now[cf]
bm = bmesh.new()
for p in cv:
    bm.verts.new(p)
bm.verts.ensure_lookup_table()
for t in cf:
    bm.faces.new([bm.verts[i] for i in t])
left, best = set(bm.verts), []
while left:
    seed = left.pop()
    isle, todo = [seed], [seed]
    while todo:
        for e in todo.pop().link_edges:
            for w in e.verts:
                if w in left:
                    left.discard(w)
                    isle.append(w)
                    todo.append(w)
    if len(isle) > len(best):
        best = isle
best = set(best)
bmesh.ops.delete(bm, geom=[w for w in bm.verts if w not in best], context="VERTS")
me = bpy.data.meshes.new("Coat")
bm.to_mesh(me)
edge = {w.index for e in bm.edges if e.is_boundary for w in e.verts}
bm.free()
coat = bpy.data.objects.new("Coat", me)
S.collection.objects.link(coat)
start = np.array([p.co for p in me.vertices])
g = coat.vertex_groups.new(name="Sat on")
for i in edge:                                                # what she is sitting on does not move
    x, y, z = start[i]
    if z < 0.58 and y < 0.46:
        g.add([int(i)], 1.0, "REPLACE")
    elif z > 0.98:
        g.add([int(i)], 0.75, "REPLACE")
C.view_layer.objects.active = coat
md = coat.modifiers.new("Cloth", "CLOTH")
s, k = md.settings, md.collision_settings
s.vertex_group_mass = "Sat on"
s.quality, s.mass, s.air_damping = 12, 0.5, 2.0
s.tension_stiffness = s.compression_stiffness = 25
s.shear_stiffness, s.bending_stiffness = 10, 1.1
s.tension_damping = s.compression_damping = s.shear_damping = 10
s.bending_damping = 1.0
s.shrink_min = -0.075                                         # cut generously: the extra has to go somewhere
k.use_collision, k.collision_quality, k.distance_min, k.friction = True, 4, 0.004, 12
k.use_self_collision, k.self_distance_min, k.self_friction = True, 0.004, 6
md.point_cache.frame_start, md.point_cache.frame_end = 1, 70
S.frame_end = 70
for i in range(1, 71):
    S.frame_set(i)
sub = coat.modifiers.new("s", "SMOOTH")
sub.factor, sub.iterations = 0.45, 4
v, f = arrays(coat)
print("COAT", len(v), len(f), v.min(0).round(3), v.max(0).round(3), "moved", np.linalg.norm(v - start, axis=1).max().round(3))
settled, faces = v.copy(), f
parts["coat"] = ("coat", *thin(v, f, 0.46))
tree = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(map(int, t)) for t in f], all_triangles=True)
old = BVHTree.FromPolygons([tuple(p) for p in start], [tuple(map(int, t)) for t in f], all_triangles=True)


def moved(p):
    """Where a point on the coat as cut ended up."""
    loc, n, i, _ = old.find_nearest(Vector(p))
    a, b, c = (Vector(start[q]) for q in f[i])
    from mathutils.interpolate import poly_3d_calc
    w = poly_3d_calc([a, b, c], loc)
    q = sum((Vector(settled[j]) * u for j, u in zip(f[i], w)), Vector())
    A, B, D = (Vector(settled[j]) for j in f[i])
    return q, (B - A).cross(D - A).normalized()


def cord(pts, r, n=5, lift=0.0, closed=False):
    P = [Vector(p) for p in pts]
    v, f = [], []
    for i, p in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]
        if closed:
            a, b = P[i - 1], P[(i + 1) % len(P)]
        M = (b - a).to_track_quat("Z", "X").to_matrix()
        v += [tuple(p + M @ Vector((r * math.cos(t), r * math.sin(t), 0))) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    J = len(P)
    f = [(j * n + i, j * n + (i + 1) % n, ((j + 1) % J) * n + (i + 1) % n, ((j + 1) % J) * n + i) for j in range(J if closed else J - 1) for i in range(n)]
    return v, f


def soften(P, k=2):
    for _ in range(k):
        P = [P[0]] + [(P[i - 1] + P[i] * 2 + P[i + 1]) / 4 for i in range(1, len(P) - 1)] + [P[-1]]
    return P


seams = []
line = []                                                     # down the middle of the back
for z in np.linspace(1.055, 0.60, 44):
    h = old.ray_cast(Vector((0.002, -0.5, z)), Vector((0, 1, 0)))
    if h[0]:
        line.append(h[0])
seams.append(line)
for e in (-1, 1):                                             # round each armhole
    c, line = Vector((e * 0.150, 0.036, 0.950)), []
    for a in np.linspace(-0.62 * math.pi, 0.80 * math.pi, 40):
        d = Vector((e * 0.10, -math.sin(a + 0.35), math.cos(a + 0.35))).normalized()
        h = old.ray_cast(c + d * 0.25, -d)
        if h[0]:
            line.append(h[0])
    seams.append(line)
sv_, sf_ = [], []
for line in seams:
    got = [moved(p) for p in line]
    a, b = cord(soften([q + n * 0.0001 for q, n in got], 4), 0.0015)
    sf_ += [tuple(i + len(sv_) for i in t) for t in b]
    sv_ += a
parts["seams"] = ("coat", np.array(sv_), sf_)

# ---------------------------------------------------------------- the collar, turned up against the draught
NA, J = 60, 9
v, f = [], []


def collar(u, h, t):
    """u from one front edge (-1) round the back (0) to the other (1); h up the collar; t which side of the cloth."""
    a = u * 2.45
    hgt = 0.104 - 0.030 * abs(u) ** 3 + 0.006 * math.sin(a * 1.7 + 0.6) + 0.003 * math.sin(a * 4.3)
    flare = 0.007 * math.sin(math.pi * h * 0.6) + 0.004 * h ** 2 + 0.0050 * math.sin(a * 3.1 + 1.0) * h + 0.0030 * math.sin(a * 7.0 + h * 2.5) * h
    rx, ry = 0.078 + flare - t, 0.080 + flare * 1.2 - t
    roll = 0.010 * max(0, h - 0.82) / 0.18
    return (rx * math.sin(a) + 0.002, 0.038 - ry * math.cos(a) + 0.030 * h * 0.35 + 0.012 * abs(u) ** 2 * h, 1.012 + hgt * h - 0.010 * abs(math.sin(a)) + 0.016 * (math.cos(a) * -0.5 + 0.5) * 0 - roll * 0.4)


prof = [(h, 0.0) for h in np.linspace(-0.22, 1, J)] + [(1.02, 0.003)] + [(h, 0.0062) for h in np.linspace(1, -0.10, J)]
for h, t in prof:
    v += [collar(-1 + 2 * i / NA, h, t) for i in range(NA + 1)]
W = NA + 1
f = [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(len(prof) - 1) for i in range(NA)]
for i in (0, NA):                                             # close the two front edges
    r = [j * W + i for j in range(len(prof))]
    for j in range(len(prof) // 2):
        q = (r[j], r[j + 1], r[-2 - j], r[-1 - j])
        f.append(q if i else q[::-1])
parts["collar"] = ("coat", np.array(v), f)
for nm, h, rad in (("stitch", 0.90, 0.0011), ("stand", 0.055, 0.0026)):
    a, b = cord([collar(-0.98 + 1.96 * i / 70, h, -0.0008) for i in range(71)], rad, 4)
    parts["collar " + nm] = ("coat", np.array(a), b)

# ---------------------------------------------------------------- the head: a silk square folded cornerwise over pinned hair
HC = Vector((0.004, 0.066, 1.176))
tilt = Matrix.Rotation(math.radians(-9), 3, "X") @ Matrix.Rotation(math.radians(3), 3, "Y") @ Matrix.Rotation(math.radians(4), 3, "Z")
hv, hf = melt("Head", [ell((0, 0.006, 0.012), (0.080, 0.098, 0.096)), ell((0, -0.078, -0.012), (0.050, 0.038, 0.042), (0.3, 0, 0)), limb((0, -0.012, -0.06), (0, -0.018, -0.15), 0.057, 0.055), ell((0, 0.040, -0.062), (0.050, 0.052, 0.055))], 0.0062, 9)
knot = Vector((0, 0.062, -0.122))                              # tied under the chin
cen, nor = [], []
bm = bmesh.new()
for p in hv:
    bm.verts.new(p)
bm.verts.ensure_lookup_table()
for t in hf:
    bm.faces.new([bm.verts[int(i)] for i in t])
bm.normal_update()


def smoothstep(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


new = {}
for w in bm.verts:
    p = w.co.copy()
    d = p - knot
    e = 1 if p.x > 0 else -1
    side = abs(p.x) / 0.08
    fan = math.atan2(d.z, -d.y)                               # everything pulls toward the knot
    far = d.length
    amt = smoothstep(0.035, 0.10, far) * (1 - 0.72 * smoothstep(0.15, 0.225, far)) * smoothstep(0.12, 0.75, side)
    wave = math.sin(fan * 15.0 + 1.1 * math.sin(far * 34 + e) + (0.9 if e > 0 else 0)) + 0.55 * math.sin(fan * 27 + 2.0 + e)
    ridge = (1 - abs(wave) * 0.62) * 0.0085 * amt
    back = smoothstep(0.02, 0.075, -p.y) * smoothstep(0.10, 0.0, abs(p.z + 0.075))
    drape = 0.0042 * back * math.sin(math.atan2(p.x, -p.y) * 9 + p.z * 26)          # gathers under the bun, before the collar
    pleat = 0.0022 * smoothstep(0.02, 0.08, p.z) * math.sin(p.x * 95 + p.y * 40 + 0.8) * smoothstep(0.10, 0.02, abs(p.x))
    new[w] = p + w.normal * (0.004 + ridge + drape + pleat)
for w, p in new.items():
    w.co = p
lean = bpy.data.meshes.new("lean")
bm.to_mesh(lean)
bm.free()
lean.calc_loop_triangles()
hv, hf = thin(np.array([w.co for w in lean.vertices]), [t.vertices[:] for t in lean.loop_triangles], 0.45)
bm = bmesh.new()
for p in hv:
    bm.verts.new(p)
bm.verts.ensure_lookup_table()
for t in hf:
    bm.faces.new([bm.verts[int(i)] for i in t])
cut = [t for t in bm.faces if t.calc_center_median().y > 0.052 + 0.10 * max(0, t.calc_center_median().z - 0.02) and t.calc_center_median().z < 0.088]     # where a face would be: nothing
rim = {w for t in cut for w in t.verts}
bmesh.ops.delete(bm, geom=cut, context="FACES")
bm.verts.ensure_lookup_table()
bm.verts.index_update()
bm.normal_update()
hv = np.array([w.co[:] for w in bm.verts])
hf = [tuple(w.index for w in t.verts) for t in bm.faces]
border = [e for e in bm.edges if e.is_boundary]
# round the opening in order
nxt = {}
for e in border:
    a, b = (w.index for w in e.verts)
    nxt.setdefault(a, []).append(b)
    nxt.setdefault(b, []).append(a)
loop = [max(nxt, key=lambda i: hv[i][2] + hv[i][1])]
while True:
    q = [i for i in nxt[loop[-1]] if i not in loop[-2:] and (i not in loop)]
    if not q:
        break
    loop.append(q[0])
bm.free()
to = lambda p: tuple(HC + tilt @ Vector(p))
parts["scarf"] = ("silk", np.array([to(p) for p in hv]), hf)
# unfolded round the crown, for the print
crown = Vector((0, -0.05, 0.085)).normalized()
ax = Vector((1, 0, 0))
ay = crown.cross(ax)
def unfold(p):
    d = Vector(p) + Vector((0, 0, 0.02))
    n = d.normalized()
    a = math.acos(max(-1, min(1, n.dot(crown))))
    q = Vector((n.dot(ax), n.dot(ay)))
    q = q.normalized() if q.length > 1e-6 else q
    return (0.5 + q.x * a * 0.20, 0.5 + q.y * a * 0.20), q


uv = [unfold(p)[0] for p in hv]
P = [Vector(hv[i]) for i in loop]
for _ in range(4):
    P = [(P[i - 1] + P[i] * 2 + P[(i + 1) % len(P)]) / 4 for i in range(len(P))]
a, b = cord([to(p) for p in P[::2]], 0.0030, 6, closed=True)   # the rolled hem along the fold
parts["scarf hem"] = ("silk", np.array(a), b)
mid = sum(P, Vector()) / len(P)
v = [to(p + (mid - p) * 0.05 + Vector((0, -0.010, 0))) for p in P] + [to(mid + (p - mid) * 0.5 + Vector((0, -0.040, 0))) for p in P] + [to(mid + Vector((0, -0.055, 0)))]
n = len(P)
f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
parts["dark"] = ("dark", np.array(v), f)
a, b = ell(to(knot + Vector((0, 0.010, -0.004))), (0.017, 0.013, 0.012))
parts["knot"] = ("silk", np.array(a), b)

# the corner of the square hangs down behind, over the collar
hbvh = BVHTree.FromPolygons([tuple(p) for p in hv], [tuple(map(int, t)) for t in hf], all_triangles=True)
NS, NH, DROP = 44, 30, 0.235
top, tuv, tdir = [], [], []
for i in range(NS + 1):
    t = -1 + 2 * i / NS
    a = t * 1.50
    h = hbvh.ray_cast(Vector((0.35 * math.sin(a), -0.02 - 0.35 * math.cos(a), -0.012 - 0.030 * abs(t) ** 1.5)), Vector((-math.sin(a), math.cos(a), 0)))
    n = h[1] if h[1].dot(Vector((math.sin(a), -math.cos(a), 0))) > 0 else -h[1]
    top.append(h[0] + n * 0.0012)
    q = unfold(h[0])
    tuv.append(q[0])
    tdir.append(q[1])
sv2, su2 = [], []
for j in range(NH + 1):
    h = j / NH
    for i in range(NS + 1):
        t = -1 + 2 * i / NS
        a = t * 1.50
        reach = DROP * (1 - abs(t) ** 1.15 * 0.93)              # a triangle: long in the middle, nothing at the ears
        p = Vector(to(top[i]))
        out_ = Vector((math.sin(a) * (1 - 0.55 * h), -math.cos(a), 0)).normalized()
        d = reach * h
        k2 = min(d, 0.03)
        sv2.append(tuple(p + out_ * (d * 0.55) + Vector((-math.sin(a) * 0.03 * h * abs(t), 0, -d * 0.84)) + out_ * 0.0025 * math.sin(t * 17 + 1) * h))
        su2.append((tuv[i][0] + tdir[i].x * d * 2.0, tuv[i][1] + tdir[i].y * d * 2.0))
W = NS + 1
sf2 = [(j * W + i, (j + 1) * W + i, (j + 1) * W + i + 1, j * W + i + 1) for j in range(NH) for i in range(NS)]
for o in list(S.objects):
    if o.name != "Coat":
        bpy.data.objects.remove(o)
    else:
        o.hide_viewport = True
v, f = parts["coat"][1:]
solid("Coat done", v, f, 0.0025, 6)
solid("Collar done", parts["collar"][1], parts["collar"][2], 0.0022, 6)
solid("Head done", [to(p) for p in hv], hf, 0.0008, 6)
tail = obj("Tail", sv2, sf2)
g = tail.vertex_groups.new(name="Tied")
g.add(list(range(W)), 1.0, "REPLACE")
g.add([j * W + i for j in range(1, NH + 1) for i in (0, 1, NS - 1, NS)], 1.0, "REPLACE")
C.view_layer.objects.active = tail
md = tail.modifiers.new("Cloth", "CLOTH")
s, k = md.settings, md.collision_settings
s.vertex_group_mass = "Tied"
s.quality, s.mass, s.air_damping = 14, 0.15, 2.0
s.tension_stiffness = s.compression_stiffness = 15
s.shear_stiffness, s.bending_stiffness = 5, 0.08
s.shrink_min = -0.05
k.use_collision, k.collision_quality, k.distance_min, k.friction = True, 5, 0.002, 5
k.use_self_collision, k.self_distance_min = True, 0.002
md.point_cache.frame_start, md.point_cache.frame_end = 1, 90
S.frame_end = 90
for i in range(1, 91):
    S.frame_set(i)
sub = tail.modifiers.new("s", "SMOOTH")
sub.factor, sub.iterations = 0.3, 1
v = np.array([p.co for p in tail.evaluated_get(C.evaluated_depsgraph_get()).data.vertices])
print("TAIL", v.min(0).round(3), v.max(0).round(3))
parts["scarf tail"] = ("silk", v, sf2)
tail_uv = np.array(su2, np.float32)
a, b = cord([Vector(v[NH * W + i]) for i in range(NS + 1)], 0.0017, 5)
parts["tail hem"] = ("silk", np.array(a), b)

# ---------------------------------------------------------------- hands, one in the other, in gloves. Stockings and shoes
g = []
for e in (-1, 1):
    y0, z0 = 0.318, 0.640 + (0.012 if e > 0 else 0)
    g += [limb((e * 0.066, y0, z0), (e * 0.028, y0 + 0.052, z0 - 0.002), 0.026, 0.024, 0.75)]
    for i in range(4):
        b0 = Vector((e * 0.022 - 0.004 * i * e, y0 + 0.040 + 0.013 * i, z0 + 0.004))
        g.append(limb(b0, b0 + Vector((-e * 0.034, 0.010 - 0.004 * i, 0.002)), 0.0085, 0.008))
        g.append(limb(b0 + Vector((-e * 0.034, 0.010 - 0.004 * i, 0.002)), b0 + Vector((-e * 0.052, 0.012 - 0.004 * i, -0.012)), 0.008, 0.007))
    g.append(limb((e * 0.044, y0 + 0.012, z0 + 0.016), (e * 0.012, y0 + 0.034, z0 + 0.024), 0.010, 0.0085))
v, f = thin(*melt("Gloves", g, 0.0048, 3), 0.35)
parts["gloves"] = ("leather", v, f)
for nm, e, dy in (("left", -1, 0.0), ("right", 1, -0.05)):
    v, f = melt("Leg", [limb((e * 0.080, 0.545 + dy * 0.4, 0.40), (e * 0.074, 0.565 + dy, 0.105), 0.050, 0.034)], 0.012, 4)
    v, f = thin(v, f, 0.25)
    parts["leg " + nm] = ("dark", v, f)
    x, y = e * 0.074, 0.565 + dy
    v, f = melt("Shoe", [limb((x, y - 0.018, 0.058), (x, y + 0.020, 0.058), 0.034, 0.036, 1.0), limb((x, y + 0.045, 0.040), (x + e * 0.010, y + 0.150, 0.026), 0.036, 0.030, 1.0), limb((x, y - 0.03, 0.045), (x, y - 0.032, 0.022), 0.022, 0.018)], 0.0075, 3)
    v, f = thin(v, f, 0.32)
    v[:, 2] = np.maximum(v[:, 2], 0.004)
    parts["shoe " + nm] = ("leather", v, f)

out = {}
for i, (nm, (m, v, f)) in enumerate(parts.items()):
    tri = []
    for t in f:
        t = list(map(int, t))
        tri += [(t[0], t[j], t[j + 1]) for j in range(1, len(t) - 1)]
    out[f"v{i}"], out[f"f{i}"] = np.array(v, np.float32), np.array(tri, np.int32)
    print("PART", nm, m, len(tri))
out["tail_uv"] = tail_uv
out["uv"] = np.array(uv, np.float32)
out["names"] = np.array(json.dumps([(nm, m) for nm, (m, _, _) in parts.items()]))
np.savez_compressed(Path(__file__).resolve().parents[1] / "art/house_guest.npz", **out)
