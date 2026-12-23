"""Jules's phone, Maya's phone in its case, and the holder on the dash. Modelled here, piece by piece, in millimetres.
   Blender --background --disable-autoexec --python phones/make.py -- OUT.bin [PICTURES_FOLDER]
Axes as in Engine/HeldScreen.swift: x right, y up the phone, z out of the glass, 0 in the middle.
Written for each thing: name, counts, then vertices (p, n, uv, kind, sky; 48 bytes) and triangles.
For all but glass, uv.x says how far an edge stands out (it wears there) and uv.y how close it lies to where a hand holds it."""
import bpy, bmesh, math, random, struct, sys, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index("--") + 1:]; OUT = args[0]; PICS = args[1] if len(args) > 1 else None
METAL, BLACK, PICTURE, CASE, PLASTIC, RUBBER, LENS, STEEL, BACK, HOLE, WHITE, PADS = range(12)
HX, HY, HZ, R = 35.75, 73.4, 3.95, 9.8
random.seed(5); bpy.ops.wm.read_factory_settings(use_empty=True)
mats = [bpy.data.materials.new(n) for n in "metal black picture case plastic rubber lens steel back hole white pads".split()]

def outline(hx, hy, r, n=12, e=2.45):
    """A rounded plate whose corners ease into its sides, as cut glass does."""
    r = max(r, 0.05); k = min(1.22 * r, hx, hy); o = []
    for q in range(4):
        sx, sy = (1, 1, -1, -1)[q], (1, -1, -1, 1)[q]; c = []
        for i in range(n + 1):
            a = i / n * math.pi / 2; c.append((sx * (hx - k + k * math.sin(a) ** (2 / e)), sy * (hy - k + k * math.cos(a) ** (2 / e))))
        o += c if q in (0, 2) else c[::-1]
    out = []
    for p in o:
        if not out or math.dist(p, out[-1]) > 1e-4: out.append(p)
    if math.dist(out[0], out[-1]) < 1e-4: out.pop()
    return out[::-1]                                                     # against the clock, seen from the front

class Thing:
    def __init__(s, name): s.name = name; s.parts = []
    def add(s, bm, kind, bevel=0.0, turn=None, cut=(), smooth=32, seg=2):
        me = bpy.data.meshes.new(s.name); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(s.name, me); bpy.context.collection.objects.link(ob)
        for m in mats: me.materials.append(m)
        if isinstance(kind, int):
            for f in me.polygons: f.material_index = kind
        if turn: me.transform(turn)
        for c in cut:
            m = ob.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = c
        if bevel: m = ob.modifiers.new("edge", "BEVEL"); m.width = bevel; m.segments = seg; m.limit_method = "ANGLE"; m.angle_limit = math.radians(35); m.harden_normals = False
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bpy.data.objects.remove(ob)
        ob = bpy.data.objects.new(s.name, ev); bpy.context.collection.objects.link(ob)
        ev.shade_smooth() if hasattr(ev, "shade_smooth") else None; ev.set_sharp_from_angle(angle=math.radians(smooth)); 
        m = ob.modifiers.new("even", "WEIGHTED_NORMAL"); m.keep_sharp = True; m.weight = 80; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = ev      # so that a long flat face stays flat right up to its edge
        s.parts.append(ob); return ob

def loft(hx, hy, r, profile, caps=(True, True), n=12):
    """profile: how far in, how high."""
    bm = bmesh.new(); rings = []
    for i, z in profile: rings.append([bm.verts.new((x, y, z)) for x, y in outline(hx - i, hy - i, r - i * 0.8, n)])
    m = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for j in range(m): bm.faces.new((a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]))
    if caps[0]: bm.faces.new(rings[0][::-1])
    if caps[1]: bm.faces.new(rings[-1])
    return bm
def box(x, y, z, c=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Diagonal((x, y, z, 1)), verts=bm.verts); return bm
def rod(a, b, r, r2=None, n=28):
    a, b = Vector(a), Vector(b); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=(b - a).length)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=bm.verts); return bm
def ball(c, r): bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=r); bmesh.ops.translate(bm, vec=c, verts=bm.verts); return bm
def cutter(bm, turn=None):
    me = bpy.data.meshes.new("cut"); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    for f in me.polygons: f.material_index = HOLE
    if turn: me.transform(turn)
    ob = bpy.data.objects.new("cut", me); bpy.context.collection.objects.link(ob); ob.hide_render = True; return ob
def pill(l, w, d, n=8):                                                  # a slot with round ends, lying in x and y, going down z
    return loft(l, w, min(l, w), [(0, -d), (0, d)], n=n)
def arc(r, a, b, n, cx, cz): return [(cx - r * math.sin(a + (b - a) * i / n), cz + r * math.cos(a + (b - a) * i / n)) for i in range(n + 1)]
SIDE = Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))     # what lies flat now stands out of the right side
FOOT = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))      # and here through the lower edge

def glass(t, hz, lip=0.0):
    """The front: a pane with its edge ground round, black round the picture, a slit to hear by and a small eye."""
    e = 1.9; prof = [(e, hz - 0.35), (e, hz - 0.02), (e + 0.04, hz + 0.06), (e + 0.14, hz + 0.13), (e + 0.32, hz + 0.175), (e + 0.60, hz + 0.19), (3.6, hz + 0.19)]
    slit = cutter(pill(5.2, 0.42, 0.5), Matrix.Translation((0, HY - e - 0.55, hz + 0.2)))
    t.add(loft(HX, HY, R, prof, (False, False), 16), BLACK, smooth=60)
    bm = bmesh.new(); o = outline(HX - 3.6, HY - 3.6, R - 2.9, 16); c = bm.verts.new((0, 0, hz + 0.19)); v = [bm.verts.new((x, y, hz + 0.19)) for x, y in o]
    for i in range(len(v)): bm.faces.new((c, v[i], v[(i + 1) % len(v)]))
    t.add(bm, PICTURE)
    t.add(pill(5.4, 0.36, 0.06), HOLE, turn=Matrix.Translation((0, HY - e - 0.62, hz + 0.15)))
    t.add(rod((0, 62.5, hz + 0.19), (0, 62.5, hz + 0.21), 2.0), BLACK); t.add(rod((0, 62.5, hz + 0.21), (0, 62.5, hz + 0.225), 1.25), LENS)
    bpy.data.objects.remove(slit)

def lens(t, x, y, z, r):
    t.add(rod((x, y, z), (x, y, z - 1.1), r, n=40), METAL, bevel=0.22, seg=3)
    t.add(rod((x, y, z - 1.1), (x, y, z - 1.16), r - 0.75, n=40), BLACK); t.add(rod((x, y, z - 1.16), (x, y, z - 1.2), r * 0.5, n=32), LENS)

def body(t, buttons=True):
    """The frame: one piece of metal with flat sides, its edges broken, and everything that is drilled into it."""
    z = HZ - 0.12; f = 0.62
    prof = [(1.5, -z)] + [(f - f * math.sin(a * math.pi / 8), -z + 0.05 + f - f * math.cos(a * math.pi / 8)) for a in range(5)] + [(0, -1.2), (0, 1.2)] + [(f - f * math.cos(a * math.pi / 8), z - f + f * math.sin(a * math.pi / 8)) for a in range(5)] + [(1.95, z - 0.02), (2.0, z - 0.45)]
    cuts = [cutter(pill(4.45, 1.32, 3.2), FOOT @ Matrix.Translation((0, 0, -HY)))]                          # where the cable goes
    for k in range(6): cuts.append(cutter(rod((11.5 + k * 2.5, -HY - 1, 0), (11.5 + k * 2.5, -HY + 1.6, 0), 0.72, n=16)))
    for k in range(3): cuts.append(cutter(rod((-11.5 - k * 2.5, -HY - 1, 0), (-11.5 - k * 2.5, -HY + 1.6, 0), 0.72, n=16)))
    for x in (-6.9, 6.9): cuts.append(cutter(rod((x, -HY - 1, 0), (x, -HY + 0.5, 0), 0.8, n=6)))             # two little screws
    cuts.append(cutter(rod((9, HY + 1, 0), (9, HY - 1.2, 0), 0.5, n=14)))
    ring = loft(8.6, 1.75, 1.75, [(0, -0.35), (0, 0.35)]); inner = loft(8.45, 1.6, 1.6, [(0, -1), (0, 1)])
    a = cutter(ring, Matrix.Translation((HX, -22, 0)) @ SIDE); b = cutter(inner, Matrix.Translation((HX, -22, 0)) @ SIDE); m = a.modifiers.new("in", "BOOLEAN"); m.object = b; m.solver = "EXACT"; cuts.append(a)      # the little drawer for the card
    for y, l in ((18, 9.8), (-30.0 + 60, 5.5), (16, 5.5)): cuts.append(cutter(pill(1.62, l, 0.55), Matrix.Translation((HX if y == 18 else -HX, y, 0)) @ SIDE))
    ob = t.add(loft(HX, HY, R, prof, (True, True), 16), METAL, cut=cuts, bevel=0.10)
    for c in cuts + [b]: bpy.data.objects.remove(c)
    # plastic let into the metal where the aerial needs it
    for sx in (-1, 1):
        for sy in (-1, 1):
            t.add(box(0.06, 0.5, z - 0.7, (sx * HX - sx * 0.035, sy * 57.5, 0)), PLASTIC); t.add(box(0.5, 0.06, z - 0.7, (sx * 27.2, sy * HY - sy * 0.035, 0)), PLASTIC)
    if buttons:
        for y, l, s in ((18, 9.6, 1), (30, 5.3, -1), (16, 5.3, -1)): t.add(pill(1.42, l, 0.62), METAL, bevel=0.2, seg=3, turn=Matrix.Translation((s * (HX - 0.02), y, 0)) @ SIDE)
    for x in (-6.9, 6.9): t.add(rod((x, -HY + 0.45, 0), (x, -HY + 0.22, 0), 0.72, n=20), STEEL, bevel=0.06)
    # the back
    t.add(loft(HX - 1.5, HY - 1.5, R - 1.2, [(0, -z + 0.2), (0, -z - 0.02), (0.1, -z - 0.09), (0.3, -z - 0.12)], (True, True), 16), BACK, smooth=60)

def jules():
    t = Thing("jules"); body(t); glass(t, HZ)
    zb = -HZ; cx, cy = -20.5, 57.5
    t.add(loft(12.2, 12.6, 6.5, [(0, 0.1), (0, -0.9), (0.12, -1.12), (0.4, -1.2)], (True, True)), BACK, turn=Matrix.Translation((cx, cy, zb)), smooth=50)
    lens(t, cx - 4.6, cy + 4.8, zb - 1.15, 5.0); lens(t, cx + 4.6, cy - 4.8, zb - 1.15, 5.0)
    t.add(rod((cx + 5.6, cy + 6, zb - 1.18), (cx + 5.6, cy + 6, zb - 1.26), 1.9), WHITE, bevel=0.05); return t

def maya():
    t = Thing("maya"); body(t, False); glass(t, HZ)
    # a soft case, thumbed for a couple of years: thicker at the corners, a lip that stands over the glass, its buttons cast in one with it
    ox, oy = HX + 1.7, HY + 1.7; r = 3.1; back = -HZ - 1.6
    prof = [(3.0, back)] + [(r - r * math.sin(a * math.pi / 14), back + r - r * math.cos(a * math.pi / 14)) for a in range(1, 8)] + [(0.0, 0.4), (0.06, HZ - 0.9)] + [(0.06 + 0.95 - 0.95 * math.cos(a * math.pi / 10), HZ + 0.15 + 0.95 * math.sin(a * math.pi / 10)) for a in range(6)] + [(1.75, HZ + 1.02), (2.15, HZ + 0.72), (2.3, HZ + 0.2), (1.72, HZ + 0.12), (1.72, -HZ - 0.1), (3.0, -HZ - 0.1)]
    cuts = [cutter(loft(13.6, 14.0, 7.6, [(0, -4), (0, 4)]), Matrix.Translation((-20.5, 57.5, back))), cutter(pill(6.2, 2.6, 5), FOOT @ Matrix.Translation((0, 0, -oy))), cutter(pill(7.6, 1.15, 5), Matrix.Translation((17.8, 0, 0)) @ FOOT @ Matrix.Translation((0, 0, -oy))), cutter(pill(5.6, 1.15, 5), Matrix.Translation((-14.2, 0, 0)) @ FOOT @ Matrix.Translation((0, 0, -oy))), cutter(rod((9, oy + 2, 0), (9, oy - 3, 0), 1.0, n=16))]
    for k in (0, 1): cuts.append(cutter(pill(1.9, 0.9, 4), Matrix.Translation((ox - 5.6, -oy + 9.5 - k * 0.01, back)) @ Matrix.Rotation(0.9 + k * 0.0, 4, "Z")) if k == 0 else cutter(pill(1.9, 0.9, 4), Matrix.Translation((ox - 9.2, -oy + 5.7, back)) @ Matrix.Rotation(0.7, 4, "Z")))          # for a strap
    for y, l, s in ((18, 10.6, 1), (30, 6.3, -1), (16, 6.3, -1)):                                                 # a groove round each button, so that it gives
        a = cutter(loft(2.35, l, 2.3, [(0, -0.3), (0, 0.3)]), Matrix.Translation((s * ox, y, 0)) @ SIDE); cuts.append(a)
    bm = loft(ox, oy, R + 1.6, prof, (False, False), 16)
    # closed below: the flat of the back, outside and in
    bm.edges.ensure_lookup_table(); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    t.add(bm, CASE, cut=cuts, bevel=0.16)
    for c in cuts: bpy.data.objects.remove(c)
    for y, l, s in ((18, 9.7, 1), (30, 5.4, -1), (16, 5.4, -1)): t.add(loft(1.75, l, 1.7, [(0, -0.35), (0, 0.42), (0.14, 0.62), (0.45, 0.72)], (True, True)), CASE, turn=Matrix.Translation((s * ox, y, 0)) @ (SIDE if s > 0 else Matrix.Rotation(math.pi, 4, "Z") @ SIDE), smooth=50)
    zb = -HZ - 0.1; cx, cy = -20.5, 57.5
    lens(t, cx, cy + 5.6, zb, 4.7); lens(t, cx, cy - 5.6, zb, 4.7); t.add(rod((cx + 7.6, cy, zb), (cx + 7.6, cy, zb - 0.08), 1.7), WHITE, bevel=0.05); return t

def holder():
    """A clamp from a petrol station: two sprung jaws with ribbed pads, two feet, a ball with its ring, a ribbed arm, a round foot stuck to the dash."""
    t = Thing("cradle")
    slots = [cutter(pill(1.1, 13, 6), Matrix.Translation((x, 6, -12))) for x in (-9, -3, 3, 9)]
    t.add(loft(25, 37, 7, [(1.6, -15.4), (0.5, -15.1), (0, -14.2), (0, -9.6), (0.5, -8.6), (1.5, -8.3)], (True, True)), PLASTIC, cut=slots, bevel=0.3)
    for c in slots: bpy.data.objects.remove(c)
    t.add(loft(20.5, 32, 5, [(0, -8.5), (0, -7.0), (0.5, -6.4), (1.2, -6.2)], (True, True)), RUBBER, smooth=50)
    for y in (-27, -21, 21, 27): t.add(loft(15, 0.9, 0.9, [(0, -6.4), (0.1, -6.0), (0.4, -5.8)], (True, True), 6), RUBBER, turn=Matrix.Translation((0, y, 0)), smooth=50)
    for s in (-1, 1):
        t.add(box(8.5, 9, 1.4, (s * 30.5, 4, -12.3)), PLASTIC, bevel=0.5); t.add(box(7.5, 2.0, 0.35, (s * 29.5, 4, -10.75)), STEEL, bevel=0.1)       # what slides out, and the strip it runs on
        jaw = loft(9.8, 17, 4.2, [(0, -1.7), (0, 0.9), (0.4, 1.5), (1.1, 1.7)], (True, True)); T = Matrix.Translation((s * 40.4, 4, -3.4)) @ (SIDE if s > 0 else Matrix.Rotation(math.pi, 4, "Z") @ SIDE)
        t.add(jaw, PLASTIC, turn=T, bevel=0.25)
        for k in range(9): t.add(loft(7.6, 0.72, 0.7, [(0, -0.6), (0.12, 0.25), (0.4, 0.45)], (True, True), 5), PADS, turn=Matrix.Translation((s * 38.35, 4 - 13.6 + k * 3.4, -3.0)) @ (Matrix.Rotation(math.pi, 4, "Z") @ SIDE if s > 0 else SIDE), smooth=50)
        t.add(loft(2.2, 14.6, 1.6, [(0, -1.0), (0, 0.5), (0.3, 0.9), (0.8, 1.05)], (True, True), 6), PLASTIC, turn=Matrix.Translation((s * 38.4, 4, 6.4)), smooth=45)          # the lip that stops it from falling forward
        t.add(box(5.2, 17, 1.2, (s * 14, -55.5, -12.7)), PLASTIC, bevel=0.4); t.add(box(5.2, 1.4, 9.0, (s * 14, -76.4, -4.8)), PLASTIC, bevel=0.5); t.add(box(5.2, 3.4, 1.2, (s * 14, -74.2, 5.6)), PLASTIC, bevel=0.5); t.add(box(4.4, 0.5, 6.2, (s * 14, -74.7, -3.4)), PADS, bevel=0.2)
        for y in (-44.5, 26): t.add(rod((s * (14 if y < 0 else 20), y, -13.6 if y < 0 else -15.0), (s * (14 if y < 0 else 20), y, -14.4 if y < 0 else -15.7), 2.1), STEEL, bevel=0.3)
    t.add(rod((0, -12, -15), (0, -12, -18.5), 12.5, n=40), PLASTIC, bevel=0.6)
    a, b = Vector((0, -12, -18)), Vector((0, -13.4, -27)); d = (b - a).normalized(); ring = rod(a, b, 11.2, 9.6, n=48)
    for k in range(20):                                                                                       # ribs for the fingers that tighten it
        w = k / 20 * 2 * math.pi; bmr = box(0.55, 0.8, 4.0); q = d.to_track_quat("Z", "Y").to_matrix().to_4x4(); t.add(bmr, PLASTIC, bevel=0.25, turn=Matrix.Translation((a + b) / 2) @ q @ Matrix.Rotation(w, 4, "Z") @ Matrix.Translation((10.4, 0, 0)))
    t.add(ring, PLASTIC, bevel=0.5); t.add(ball((0, -14.6, -30.5), 7.4), STEEL, smooth=80)
    p, q = Vector((0, -17, -32)), Vector((0, -72, -45)); t.add(rod(p, q, 5.0, 6.2, n=32), PLASTIC, bevel=0.5)
    for k in range(5): c = p.lerp(q, 0.25 + k * 0.12); u = (q - p).normalized(); t.add(rod(c - u * 0.9, c + u * 0.9, 6.3 + k * 0.12, n=32), PLASTIC, bevel=0.5)
    t.add(ball((0, -74, -45.5), 8.6), PLASTIC, smooth=80); t.add(rod((-10.5, -74, -45.5), (10.5, -74, -45.5), 4.4, n=24), STEEL, bevel=0.6)
    F = Matrix.Translation((0, -92, -45)) @ Matrix(((1, 0, 0, 0), (0, 0.26, 0.966, 0), (0, -0.966, 0.26, 0), (0, 0, 0, 1)))
    prof = [(0, 0), (0, 2.6), (0.7, 3.6), (2.6, 4.6), (7, 7.0), (12, 8.8), (15, 10.8), (17, 15)]; bm = bmesh.new(); rings = [[bm.verts.new(((26 - i) * math.cos(k / 56 * 2 * math.pi), (26 - i) * math.sin(k / 56 * 2 * math.pi), z)) for k in range(56)] for i, z in prof]
    for x, y in zip(rings, rings[1:]):
        for j in range(56): bm.faces.new((x[j], x[(j + 1) % 56], y[(j + 1) % 56], y[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); t.add(bm, PLASTIC, turn=F, smooth=40); t.add(rod((0, 0, -0.9), (0, 0, 0.6), 27, 26.4, n=56), RUBBER, turn=F, bevel=0.3); return t

# ---- what the light and the hand have done to each place
def rays(n):
    o = []
    for i in range(n): z = math.sqrt((i + 0.5) / n); a = i * 2.39996; k = math.sqrt(1 - z * z); o.append(Vector((k * math.cos(a), k * math.sin(a), z)))
    return o
RAYS = rays(40)
def write(t, f):
    V, F, K = [], [], []
    for ob in t.parts:
        b = len(V); V += [v.co.copy() for v in ob.data.vertices]; F += [[b + i for i in p.vertices] for p in ob.data.polygons]
    tree = BVHTree.FromPolygons(V, F, epsilon=0.0); verts, index, tris = {}, [], []; data = []; memo = {}
    def feel(p, n):
        k = (round(p.x, 2), round(p.y, 2), round(p.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1))
        if k in memo: return memo[k]
        q = n.to_track_quat("Z", "Y"); o = p + n * 0.04; i = p - n * 0.04; open_, out = 0.0, 0
        for r in RAYS:
            h = tree.ray_cast(o, q @ r, 14); open_ += 1 if h[0] is None else min(1, h[3] / 14) ** 0.7
            h = tree.ray_cast(i, -(q @ r), 0.9); out += h[0] is not None
        memo[k] = (open_ / len(RAYS), min(1, out / len(RAYS) * 1.6)); return memo[k]
    for ob in t.parts:
        me = ob.data; me.calc_loop_triangles(); no = me.corner_normals
        for tri in me.loop_triangles:
            kind = tri.material_index; ids = []
            for l in tri.loops:
                p = me.vertices[me.loops[l].vertex_index].co; n = Vector(no[l].vector); sky, edge = feel(p, n)
                if kind == PICTURE: uv = (p.x / (2 * 32.15) + 0.5, 0.5 - p.y / (2 * 69.8)); sky = 1
                else: uv = (edge, math.exp(-((abs(p.x) - 36) / 5) ** 2) * math.exp(-((p.y + 18) / 34) ** 2))
                key = (round(p.x, 4), round(p.y, 4), round(p.z, 4), round(n.x, 2), round(n.y, 2), round(n.z, 2), kind)
                if key not in verts: verts[key] = len(data); data.append(struct.pack("<12f", p.x / 1000, p.y / 1000, p.z / 1000, 0, n.x, n.y, n.z, 0, uv[0], uv[1], float(kind), sky))
                ids.append(verts[key])
            if len(set(ids)) == 3: tris.append(ids)
    f.write(struct.pack("<8s2I", t.name.encode(), len(data), len(tris) * 3)); f.write(b"".join(data)); f.write(b"".join(struct.pack("<3I", *q) for q in tris))
    print("MADE", t.name, len(data), "vertices", len(tris), "triangles")

things = [jules(), maya(), holder()]
with open(OUT, "wb") as f:
    f.write(struct.pack("<I", len(things)))
    for t in things: write(t, f)

# ---- to look at, before the game does
if PICS:
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1000, 1000; sc.unit_settings.scale_length = 0.001
    look = {0: ((0.10, 0.105, 0.115), 1, 0.34), 1: ((0.004, 0.004, 0.005), 0, 0.05), 2: ((0.004, 0.004, 0.006), 0, 0.05), 3: ((0.36, 0.17, 0.035), 0, 0.5), 4: ((0.018, 0.018, 0.018), 0, 0.42), 5: ((0.012, 0.012, 0.012), 0, 0.8), 6: ((0.004, 0.004, 0.008), 0, 0.03), 7: ((0.55, 0.54, 0.52), 1, 0.3), 8: ((0.012, 0.016, 0.020), 0, 0.28), 9: ((0.002, 0.002, 0.002), 0, 0.9), 10: ((0.8, 0.75, 0.6), 0, 0.3), 11: ((0.03, 0.03, 0.03), 0, 0.85)}
    for i, m in enumerate(mats): m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; c, me, ro = look[i]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = me; b.inputs["Roughness"].default_value = ro
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.055, 0.07, 1)
    def lamp(p, s, e): l = bpy.data.lights.new("l", "AREA"); l.size = s; l.energy = e; o = bpy.data.objects.new("l", l); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o)
    lamp((-180, 160, 260), 130, 5e6); lamp((260, -60, 90), 60, 3e6); lamp((-60, 120, -260), 150, 4e6); lamp((180, 100, -140), 60, 2e6)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.clip_end = 5000; cam.data.lens = 85; bpy.context.collection.objects.link(cam); sc.camera = cam
    shots = {"jules": [((90, -130, 330), (0, 0, 0)), ((70, 150, 90), (12, 55, 0)), ((60, -200, 60), (0, -66, 0)), ((-120, 150, -290), (0, 5, 0))], "maya": [((90, -130, 330), (0, 0, 0)), ((70, 150, 90), (12, 55, 0)), ((60, -200, 60), (0, -66, 0)), ((-120, 150, -290), (0, 5, 0))], "cradle": [((170, 40, 330), (0, -30, -20)), ((-220, 90, -260), (0, -35, -20))]}
    for t in things:
        for u in things:
            for o in u.parts: o.hide_render = u is not t
        for i, (a, b) in enumerate(shots[t.name]):
            cam.location = a; cam.rotation_euler = (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = os.path.join(PICS, f"{t.name}{i}.png"); bpy.ops.render.render(write_still=True)
