"""Turn a finished room into what the game loads: light sheets, surface maps, reflections, geometry.
  Blender -b build/ROOM/scene.blend -P blender/bake.py -- [size 4096] [samples 256] [what: mesh,light,vary,unique,probes,sky]
Writes build/ROOM/raw/* and build/ROOM/room.mesh, room.json. pack.py squeezes them."""
import bpy, bmesh, json, math, struct, sys, time
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SIZE = int(args[0]) if args else 4096
SAMPLES = int(args[1]) if len(args) > 1 else 256
WHAT = args[2].split(",") if len(args) > 2 else ["mesh", "nav", "lut", "light", "vary", "unique", "probes"]
C, S = bpy.context, bpy.context.scene
OUT = Path(bpy.data.filepath).parent
RAW = OUT / "raw"
RAW.mkdir(exist_ok=True)
META, MATS = json.loads(S["meta"]), json.loads(S["mats"])
LAYERS = META["layers"]
S.frame_set(1)
STAND_IN = ("Backdrop", "Water ropes")     # lights the room, but the game has the real thing
LATER = {"guest", "spoon", "key.front"}     # parts that come later or move away for good: they leave no shadow behind
for o in S.objects:
    if o.get("node") in LATER:
        o.hide_render = True

prefs = C.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "METAL"
prefs.kernel_optimization_level = "OFF"
c = S.cycles
S.render.engine = "CYCLES"
c.device, c.use_adaptive_sampling, c.adaptive_threshold, c.use_light_tree = "GPU", True, 0.01, True
c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = 12, 8, 4, 24, 5
c.use_denoising = False
c.caustics_reflective = c.caustics_refractive = False


# ---------------------------------------------------------------- light layers
emitters = []
for m in bpy.data.materials:
    for n in (m.node_tree.nodes if m.node_tree else []):
        k = "Emission Strength" if n.type == "BSDF_PRINCIPLED" else "Strength" if n.type == "EMISSION" else None
        if k and not n.inputs[k].is_linked and n.inputs[k].default_value > 0:
            emitters.append((n.inputs[k], n.inputs[k].default_value, m.get("layer") or LAYERS[0]))
lights = [o for o in S.objects if o.type == "LIGHT"]
sky_socket = S.world.node_tree.nodes["Background"].inputs[1]
SKY = sky_socket.default_value


def only(layer):
    for socket, v, l in emitters:
        socket.default_value = v if l == layer else 0.0
    for o in lights:
        o.hide_render = (o.get("layer") or LAYERS[0]) != layer
    sky_socket.default_value = SKY if layer == LAYERS[0] else 0.0


# ---------------------------------------------------------------- one mesh for the room's light sheet
def kind(m):
    return MATS.get(m.name, {}).get("kind", "solid")


def gather():
    """Copies of everything solid, joined, cut into pieces that pack, unwrapped once for light."""
    if "Sheet" in bpy.data.objects:
        return bpy.data.objects["Sheet"]
    vs, fs, mi, tile, nid, sm, base, names, nodes = [], [], [], [], [], [], 0, [], [""]
    index = {}
    norms = []
    for o in S.objects:
        if o.type != "MESH" or not o.data.polygons or o.name.startswith(STAND_IN):
            continue
        d = o.data
        d.calc_loop_triangles()
        w = np.array(o.matrix_world, np.float32)
        n = len(d.vertices)
        co = np.empty(n * 3, np.float32)
        d.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
        t = np.empty(len(d.loop_triangles) * 3, np.int32)
        d.loop_triangles.foreach_get("loops", t)
        lv = np.empty(len(d.loops), np.int32)
        d.loops.foreach_get("vertex_index", lv)
        ln = np.empty(len(d.loops) * 3, np.float32)
        d.corner_normals.foreach_get("vector", ln)
        it = np.linalg.inv(w[:3, :3])
        ln = ln.reshape(-1, 3) @ it
        ln /= np.maximum(np.linalg.norm(ln, axis=1, keepdims=True), 1e-9)
        uv = np.zeros(len(d.loops) * 2, np.float32)
        lay = d.uv_layers.get("Tile")
        if lay:
            lay.data.foreach_get("uv", uv)
        ti = np.empty(len(d.loop_triangles), np.int32)
        d.loop_triangles.foreach_get("material_index", ti)
        slot = []
        for m in d.materials:
            slot.append(index.setdefault(m.name, len(index)))
        if np.linalg.det(w[:3, :3]) < 0:
            t = t.reshape(-1, 3)[:, ::-1].ravel()
        node = o.get("node", "")
        if node not in nodes:
            nodes.append(node)
        vs.append(co)
        fs.append(lv[t].reshape(-1, 3) + base)
        mi.append(np.array(slot)[np.clip(ti, 0, len(slot) - 1)])
        tile.append(uv.reshape(-1, 2)[t])
        norms.append(ln[t])
        nid.append(np.full(len(ti), nodes.index(node), np.int32))
        base += n
    v, f, mi, tile, nid, norms = np.concatenate(vs), np.concatenate(fs), np.concatenate(mi), np.concatenate(tile), np.concatenate(nid), np.concatenate(norms)
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    ok = area > 1e-9
    k3 = np.repeat(ok, 3)
    f, mi, nid, tile, norms = f[ok], mi[ok], nid[ok], tile[k3], norms[k3]
    d = bpy.data.meshes.new("Sheet")
    d.vertices.add(len(v)); d.vertices.foreach_set("co", v.ravel())
    d.loops.add(len(f) * 3); d.loops.foreach_set("vertex_index", f.ravel())
    d.polygons.add(len(f)); d.polygons.foreach_set("loop_start", np.arange(len(f)) * 3)
    d.update(calc_edges=True)
    for i, name in enumerate(sorted(index, key=index.get)):
        d.materials.append(bpy.data.materials[name])
    d.polygons.foreach_set("material_index", mi.astype(np.int32))
    d.uv_layers.new(name="Tile").data.foreach_set("uv", tile.astype(np.float32).ravel())
    a = d.attributes.new("node", "INT", "FACE"); a.data.foreach_set("value", nid)
    a = d.attributes.new("shade", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", norms.astype(np.float32).ravel())
    d["nodes"] = json.dumps(nodes)
    o = bpy.data.objects.new("Sheet", d)
    S.collection.objects.link(o)
    print("joined", len(f), "triangles,", round(float(area.sum())), "m2", flush=True)
    hidden(o)
    cut(o)
    unwrap(o)
    return o


def hidden(o):
    """Faces nobody can ever see: look outward from everywhere the player can stand, then ask again for each face that was missed."""
    from mathutils.bvhtree import BVHTree
    d = o.data
    n = len(d.polygons)
    v = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    f = np.empty(n * 3, np.int32); d.loops.foreach_get("vertex_index", f); f = f.reshape(-1, 3)
    mi = np.empty(n, np.int32); d.polygons.foreach_get("material_index", mi)
    clear = np.array([kind(m) == "glass" for m in d.materials])[mi]
    later = [i for i, k in enumerate(json.loads(d["nodes"])) if k in LATER]
    who = np.empty(n, np.int32); d.attributes["node"].data.foreach_get("value", who)
    keep = np.flatnonzero(~clear & ~np.isin(who, later))      # what is not there yet hides nothing
    tree = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(t) for t in f[keep]], all_triangles=True)
    rng = np.random.default_rng(3)
    eyes = []
    for w in META["walks"]:
        p = np.array(w["points"], float)
        lo, hi = p.min(0), p.max(0)
        for _ in range(4000):
            q = rng.uniform(lo[:2], hi[:2])
            if inside(q, p[:, :2]):
                z = height(q, p)
                e = Vector((q[0], q[1], z + rng.choice([0.5, 1.0, 1.55, 1.75])))
                if tree.find_nearest(e, 0.12)[0] is None and all((e - x).length > 0.55 for x in eyes[-400:]):
                    eyes.append(e)
        # through doors: a person just outside the room looks in too
    eyes = eyes[:: max(1, len(eyes) // 160)]
    print("eyes", len(eyes), flush=True)
    seen = np.zeros(n, bool)
    seen[clear] = True
    dirs = rng.normal(size=(9000, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    dirs = [Vector(x) for x in dirs]
    fore, aft = np.zeros(n, np.int32), np.zeros(n, np.int32)          # looked at from the front, and from behind
    for e in eyes:
        for x in dirs:
            _, facing, h, _ = tree.ray_cast(e, x)
            if h is not None:
                seen[keep[h]] = True
                (fore if facing.dot(x) < 0 else aft)[keep[h]] += 1
    print("seen by looking", round(100 * seen.mean()), "%", flush=True)
    tri = v[f]
    cen = tri.mean(1)
    nor = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-12)
    ev = np.array([tuple(e) for e in eyes])
    movable = np.empty(n, np.int32); d.attributes["node"].data.foreach_get("value", movable)
    seen |= movable > 0          # doors open and things get lifted: keep every side
    for i in np.flatnonzero(~seen):
        to = ev - cen[i]
        dist = np.linalg.norm(to, axis=1)
        order = np.argsort(dist)
        front = order[(to[order] @ nor[i]) > 0][:14]
        both = np.concatenate([front, order[(to[order] @ nor[i]) <= 0][:4]]).astype(int)
        for j in both:
            u = Vector(to[j] / dist[j])
            hit = False
            for p in (cen[i], cen[i] * 0.3 + tri[i, 0] * 0.7, cen[i] * 0.3 + tri[i, 1] * 0.7, cen[i] * 0.3 + tri[i, 2] * 0.7):
                if tree.ray_cast(Vector(p) + u * 0.0015, u, dist[j])[0] is None:
                    hit = True
                    break
            if hit:
                seen[i] = True
                (fore if j in front else aft)[i] += 1
                break
    # Light is gathered just off the surface, so parts modelled inside out would gather it in the dark. Turn them round.
    lab = np.arange(len(v))
    while True:
        low = lab[f].min(1)
        new = lab.copy(); np.minimum.at(new, f.ravel(), np.repeat(low, 3)); new = new[new]
        if (new == lab).all():
            break
        lab = new
    # A thin shell, like the sink, can be glimpsed from behind and be right all the same: only turn what is hardly ever seen from the front.
    count = lambda w: np.bincount(lab[f[:, 0]], weights=np.minimum(w, 40), minlength=len(v))[lab[f[:, 0]]]
    turn = count(aft) > 6 * count(fore)
    # A door is seen from the next room as well, and its back can be glimpsed through its own window. Leave the open sheets on
    # it alone, and turn a closed part of it only if it is truly inside out.
    names_ = json.loads(d["nodes"])
    leaf = np.isin(who, [names_.index(x["name"]) for x in META["doors"] if not x.get("slide") and x["name"] in names_])
    if leaf.any():
        g = lab[f[:, 0]]
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        _, back_, many = np.unique(e, axis=0, return_inverse=True, return_counts=True)
        loose = np.bincount(np.tile(g, 3), weights=many[back_.ravel()] != 2, minlength=len(v))[g] > 0
        t0 = tri - v[g][:, None]
        size = np.bincount(g, weights=np.einsum("ij,ij->i", t0[:, 0], np.cross(t0[:, 1], t0[:, 2])), minlength=len(v))[g]
        turn = np.where(leaf, ~loose & (size < 0), turn)
    print("turned", int(turn.sum()), "triangles the right way out", flush=True)
    bm = bmesh.new(); bm.from_mesh(d); bm.faces.ensure_lookup_table()
    shade = bm.loops.layers.float_vector["shade"]
    back = [bm.faces[i] for i in np.flatnonzero(turn)]
    for q in back:
        for l in q.loops:
            l[shade] = -l[shade]
    bmesh.ops.reverse_faces(bm, faces=back)
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(~seen)], context="FACES")
    bm.to_mesh(d); bm.free()
    print("kept", len(d.polygons), "of", n, flush=True)


def away(cen):
    """How far each point is from anywhere a person can stand."""
    pts = []
    for w in META["walks"]:
        p = np.array(w["points"], float)
        for a, b in zip(p, np.roll(p, -1, 0)):
            pts += [a + (b - a) * t for t in np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 0.8)), endpoint=False)]
        lo, hi = p.min(0), p.max(0)
        for x in np.arange(lo[0], hi[0], 0.8):
            for y in np.arange(lo[1], hi[1], 0.8):
                if inside((x, y), p[:, :2]):
                    pts.append((x, y, height((x, y), p)))
    pts = np.array(pts)
    pts[:, 2] += 1.2
    pts = pts[:: max(1, len(pts) // 700)].astype(np.float32)
    cen = np.asarray(cen, np.float32)
    return np.concatenate([np.sqrt(((cen[i:i + 4000, None] - pts[None]) ** 2).sum(2).min(1)) for i in range(0, len(cen), 4000)])


def cut(o):
    d = o.data
    feet = np.concatenate([np.array(w["points"], float) for w in META["walks"]])
    bm = bmesh.new(); bm.from_mesh(d)
    for axis in range(3):
        co = [v.co[axis] for v in bm.verts]
        step = 2.7
        lo, hi = feet[:, axis].min() - 12, feet[:, axis].max() + 12
        ts = list(np.arange(math.ceil(max(min(co), lo) / step) * step + 0.017, min(max(co), hi), step))
        for end, way_ in ((max(ts) if ts else hi, 1), (min(ts) if ts else lo, -1)):      # farther off, ever larger pieces
            t, k = end, step
            while min(co) < t + way_ * k * 1.6 < max(co):
                k *= 1.6
                t += way_ * k
                ts.append(t)
        for t in ts:
            way = Vector((0, 0, 0)); way[axis] = 1
            big = [f for f in bm.faces if min(v.co[axis] for v in f.verts) < t - 0.3 and max(v.co[axis] for v in f.verts) > t + 0.3]
            if not big:
                continue
            geom = big + list({e for f in big for e in f.edges}) + list({v for f in big for v in f.verts})
            r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=way * t, plane_no=way, dist=1e-5)
            bmesh.ops.split_edges(bm, edges=[e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(d); bm.free()


def thrift(m):
    """Things you cannot get near need less of the sheet: shrink each island by how far off it is."""
    n = len(m.polygons)
    f = np.empty(n * 3, np.int32); m.loops.foreach_get("vertex_index", f)
    uv = np.empty(n * 6, np.float32); m.uv_layers["Light"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    far = away(v[f.reshape(-1, 3)].mean(1))
    key = np.stack([f, np.round(uv[:, 0] * 2e5).astype(np.int64), np.round(uv[:, 1] * 2e5).astype(np.int64)], 1)
    _, c = np.unique(key, axis=0, return_inverse=True); c = c.reshape(-1, 3)
    lab = np.arange(c.max() + 1)
    while True:
        low = lab[c].min(1)
        new = lab.copy(); np.minimum.at(new, c.ravel(), np.repeat(low, 3)); new = new[new]
        if (new == lab).all():
            break
        lab = new
    isle = lab[c[:, 0]]
    near = np.full(len(lab), 1e9); np.minimum.at(near, isle, far)
    k = np.clip(5.0 / np.maximum(near[isle], 1e-3), 0.004, 1.0)
    m.uv_layers["Light"].data.foreach_set("uv", (uv * np.repeat(k, 3)[:, None]).astype(np.float32).ravel())
    print("far off", int((k < 0.999).sum()), "triangles, least", round(float(k.min()), 3), flush=True)


def unwrap(o):
    m = o.data
    lay = m.uv_layers.new(name="Light")
    m.uv_layers.active = lay
    for x in C.selected_objects:
        x.select_set(False)
    o.select_set(True)
    C.view_layer.objects.active = o
    t = time.time()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0004, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    thrift(m)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.00035, shape_method="CONVEX")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(m.loops) * 2, np.float32); m.uv_layers["Light"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    used = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2
    tri = np.array([p.area for p in m.polygons]); mine = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
    cen = np.empty(len(m.polygons) * 3, np.float32); m.polygons.foreach_get("center", cen)
    close = away(cen.reshape(-1, 3)) < 4
    area, used = tri[close].sum(), used
    print("unwrapped in", round(time.time() - t), "s, uses", round(100 * float(used)), "%,", round(math.sqrt(float(mine[close].sum()) / area) * SIZE), "texels a metre close by", flush=True)


def inside(q, poly):
    x, y = q
    r = False
    for (x0, y0), (x1, y1) in zip(poly, np.roll(poly, -1, 0)):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            r = not r
    return r


def height(q, p):
    a, b, k = p[0], p[1], None
    for k in p[2:]:
        n = np.cross(b - a, k - a)
        if abs(n[2]) > 1e-6:
            return a[2] - (n[0] * (q[0] - a[0]) + n[1] * (q[1] - a[1])) / n[2]
    return a[2]


def nav():
    """Where feet can go: for each floor, a grid of how far the nearest thing at body height is."""
    CELL, REACH = 0.05, 0.64
    moving = {d["name"] for d in META["doors"]} | {u["node"] for u in META["uses"] if u.get("lift")}
    pts = []
    rng = np.random.default_rng(1)
    for o in S.objects:
        if o.type != "MESH" or o.get("node") in moving or o.get("node") in LATER or o.name.startswith(("Sheet",) + STAND_IN):
            continue
        d = o.data
        d.calc_loop_triangles()
        v = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", v)
        w = np.array(o.matrix_world, np.float32)
        v = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
        t = np.empty(len(d.loop_triangles) * 3, np.int32); d.loop_triangles.foreach_get("vertices", t)
        q = v[t].reshape(-1, 3, 3)
        a = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2
        k = np.minimum(np.ceil(a / (0.02 * 0.02)).astype(int) + 1, 400000)
        i = np.repeat(np.arange(len(q)), k)
        r = rng.random((len(i), 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]
        pts.append((q[i, 0] + (q[i, 1] - q[i, 0]) * r[:, :1] + (q[i, 2] - q[i, 0]) * r[:, 1:]).astype(np.float32))
        pts.append(v)
    pts = np.concatenate(pts)
    blob, head = b"", []
    for w in META["walks"]:
        p = np.array(w["points"], float)
        lo, hi = p.min(0)[:2], p.max(0)[:2]
        lo = lo - CELL
        nx, ny = (np.ceil((hi - lo) / CELL).astype(int) + 2)
        X, Y = lo[0] + (np.arange(nx) + 0.5) * CELL, lo[1] + (np.arange(ny) + 0.5) * CELL
        near = [(a, b) for a in (-0.03, 0.03) for b in (-0.03, 0.03)]          # a little over the line, so floors that meet leave no crack
        ok = np.array([[any(inside((x + a, y + b), p[:, :2]) for a, b in near) for x in X] for y in Y])
        z0, zx, zy = height((0, 0), p), height((1, 0), p), height((0, 1), p)
        plane = [float(zx - z0), float(zy - z0), float(z0)]
        rel = pts[:, 2] - (plane[0] * pts[:, 0] + plane[1] * pts[:, 1] + plane[2])
        slope = math.hypot(plane[0], plane[1])
        k = (rel > (0.30 if slope > 0.05 else 0.16)) & (rel < 1.72)      # steps are not obstacles on a stair
        for other in META["walks"]:                                       # nor is the foot of a stair a wall to the landing it rises from
            q = np.array(other["points"], float)
            o0, ox, oy = height((0, 0), q), height((1, 0), q), height((0, 1), q)
            if other is w or math.hypot(ox - o0, oy - o0) < 0.05:
                continue
            a, b = q.min(0)[:2] - 0.06, q.max(0)[:2] + 0.06
            up = pts[:, 2] - (o0 + (ox - o0) * pts[:, 0] + (oy - o0) * pts[:, 1])
            k &= ~((pts[:, 0] > a[0]) & (pts[:, 0] < b[0]) & (pts[:, 1] > a[1]) & (pts[:, 1] < b[1]) & (up > -0.6) & (up < 0.30) & (np.abs(rel - up) < 0.36))
        g = np.floor((pts[k, :2] - lo) / CELL).astype(int)
        g = g[(g[:, 0] >= 0) & (g[:, 1] >= 0) & (g[:, 0] < nx) & (g[:, 1] < ny)]
        solid = ~ok
        edge = solid.copy()
        solid = np.zeros_like(ok); solid[g[:, 1], g[:, 0]] = True
        R = int(REACH / CELL) + 1
        far = np.full(ok.shape, REACH)
        pad = np.pad(solid, R)
        for dy in range(-R, R + 1):
            for dx in range(-R, R + 1):
                dist = max(0.0, math.hypot(dx, dy) * CELL - CELL / 2)
                if dist < REACH:
                    m = pad[R + dy:R + dy + ny, R + dx:R + dx + nx]
                    far = np.where(m, np.minimum(far, dist), far)
        if w["name"].startswith("row"):
            far = np.where(far > 0.05, np.minimum(REACH, far + 0.10), far)      # between seats you go sideways
        far[edge] = -1
        data = np.where(edge, 0, 1 + np.round(np.clip(far, 0, REACH) / REACH * 254)).astype(np.uint8)
        head.append(dict(name=w["name"], surface=w["surface"], wet=w["wet"], x=float(lo[0]), y=float(lo[1]), cell=CELL, w=int(nx), h=int(ny), plane=plane, at=len(blob), reach=REACH))
        blob += data.tobytes()
        print("walk", w["name"], nx, "x", ny, "open", round(100 * float((far > 0.24).mean())), "%", flush=True)
        try:
            i = bpy.data.images.new("nav", int(nx), int(ny)); a = np.ones((ny, nx, 4), np.float32); a[..., :3] = (data / 255.0)[..., None]
            i.pixels.foreach_set(a.ravel()); i.filepath_raw, i.file_format = str(OUT / f"nav-{w['name']}.png"), "PNG"; i.save()
        except RuntimeError as e:
            print(e)
    (OUT / "nav.bin").write_bytes(blob)
    (OUT / "nav.json").write_text(json.dumps(head))


if "nav" in WHAT:
    nav()
sheet = gather()
sheet.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "sheet.blend"), compress=False) if "mesh" in WHAT else None


if "lut" in WHAT:                                       # Blender's film response for this room's exposure and white balance
    K = 48
    v = 2.0 ** (-11.0 + 17.0 * np.arange(K) / (K - 1)); v[0] = 0
    px = np.ones((K, K * K, 4), np.float32)
    px[..., 0], px[..., 1], px[..., 2] = np.tile(v, K)[None, :], v[:, None], np.repeat(v, K)[None, :]
    i = bpy.data.images.new("lut", K * K, K, float_buffer=True); i.pixels.foreach_set(px.ravel())
    S.render.image_settings.file_format, S.render.image_settings.color_depth = "PNG", "16"
    i.save_render(str(RAW / "lut.png"), scene=S)

# ---------------------------------------------------------------- painting onto the sheet
def painter(name, build):
    """A copy of the sheet, lifted half a millimetre, that no light ray can see, wearing one plain material."""
    d = sheet.data.copy()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    end = t.nodes.new("ShaderNodeOutputMaterial")
    im = t.nodes.new("ShaderNodeTexImage")
    im.name = "BAKE"
    build(t, end)
    t.nodes.active = im
    im.select = True
    glassy = np.array([kind(x) == "glass" for x in d.materials])
    mi = np.empty(len(d.polygons), np.int32); d.polygons.foreach_get("material_index", mi)
    d.materials.clear()
    d.materials.append(m)
    d.polygons.foreach_set("material_index", np.zeros(len(d.polygons), np.int32))
    no = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("normal", no)
    co = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", co)
    d.vertices.foreach_set("co", co + no * 0.0006)
    o = bpy.data.objects.new(name, d)
    S.collection.objects.link(o)
    for k in ("camera", "diffuse", "glossy", "transmission", "volume_scatter", "shadow"):
        setattr(o, "visible_" + k, False)
    return o, im


def bake(o, im, size, kind_, passes, samples, margin=4):
    t = time.time()
    pic = bpy.data.images.new("sheet", size, size, float_buffer=True, alpha=True)
    pic.colorspace_settings.name = "Non-Color"
    im.image = pic
    for x in C.selected_objects:
        x.select_set(False)
    o.hide_render = False
    o.select_set(True)
    C.view_layer.objects.active = o
    o.data.uv_layers.active = o.data.uv_layers["Light"] if "Light" in o.data.uv_layers else o.data.uv_layers[0]
    c.samples = samples
    S.render.bake.use_selected_to_active = False
    kw = dict(pass_filter=passes) if passes else {}
    bpy.ops.object.bake(type=kind_, use_clear=True, margin=margin, margin_type="EXTEND", **kw)
    a = np.empty(size * size * 4, np.float32)
    pic.pixels.foreach_get(a)
    im.image = None
    bpy.data.images.remove(pic)
    o.hide_render = True
    return a.reshape(size, size, 4), round(time.time() - t, 1)


def write(a, path):
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.dstack([a, np.ones((h, w), np.float32)])
    i = bpy.data.images.new("out", w, h, float_buffer=True, alpha=True)
    i.colorspace_settings.name = "Non-Color"
    i.pixels.foreach_set(a.astype(np.float32).ravel())
    i.filepath_raw, i.file_format = str(path), "OPEN_EXR"
    i.save()
    bpy.data.images.remove(i)


def clean(a, normal=None):
    """Open Image Denoise through the compositor."""
    h, w = a.shape[:2]
    write(a, RAW / "_noisy.exr")
    tree = bpy.data.node_groups.new("Clean", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    dn, end = tree.nodes.new("CompositorNodeDenoise"), tree.nodes.new("NodeGroupOutput")
    got = []
    for name, p in (("Image", RAW / "_noisy.exr"), ("Normal", normal)):
        if p:
            n = tree.nodes.new("CompositorNodeImage")
            n.image = bpy.data.images.load(str(p), check_existing=False)
            n.image.colorspace_settings.name = "Non-Color"
            got.append(n.image)
            tree.links.new(n.outputs["Image"], dn.inputs[name])
    tree.links.new(dn.outputs[0], end.inputs[0])
    shown = [o for o in S.objects if not o.hide_render]
    for o in shown:
        o.hide_render = True
    if not S.camera:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); S.collection.objects.link(cam); S.camera = cam
    S.compositing_node_group, S.render.use_compositing = tree, True
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = w, h, 100
    S.render.image_settings.file_format, S.render.image_settings.color_depth = "OPEN_EXR", "32"
    S.render.filepath = str(RAW / "_clean.exr")
    S.render.engine = "BLENDER_WORKBENCH"
    bpy.ops.render.render(write_still=True)
    S.render.engine = "CYCLES"
    S.compositing_node_group = None
    for o in shown:
        o.hide_render = False
    bpy.data.node_groups.remove(tree)
    for i in got:
        bpy.data.images.remove(i)
    return load(RAW / "_clean.exr")


def load(p):
    i = bpy.data.images.load(str(p), check_existing=False)
    i.colorspace_settings.name = "Non-Color"
    a = np.empty(i.size[0] * i.size[1] * 4, np.float32)
    i.pixels.foreach_get(a)
    w, h = i.size
    bpy.data.images.remove(i)
    return a.reshape(h, w, 4)


def lum(a):
    return a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11


if "light" in WHAT:
    def plain(t, end):
        b = t.nodes.new("ShaderNodeBsdfDiffuse")
        b.inputs[0].default_value = (1, 1, 1, 1)
        t.links.new(b.outputs[0], end.inputs[0])

    def flat(t, end):
        """World normal as a picture: a guide for the denoiser, and the frame for light direction."""
        g = t.nodes.new("ShaderNodeNewGeometry")
        e = t.nodes.new("ShaderNodeEmission")
        m = t.nodes.new("ShaderNodeVectorMath"); m.operation = "MULTIPLY_ADD"
        m.inputs[1].default_value, m.inputs[2].default_value = (0.5,) * 3, (0.5,) * 3
        t.links.new(g.outputs["Normal"], m.inputs[0])
        t.links.new(m.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], end.inputs[0])

    def leaning(axis):
        """The same white, its face leaning toward one world axis."""
        def build(t, end):
            g = t.nodes.new("ShaderNodeNewGeometry")
            a = t.nodes.new("ShaderNodeVectorMath"); a.operation = "DOT_PRODUCT"
            v = [0, 0, 0]; v[axis] = 1
            a.inputs[1].default_value = v
            t.links.new(g.outputs["Normal"], a.inputs[0])
            s = t.nodes.new("ShaderNodeMath"); s.operation = "SIGN"
            t.links.new(a.outputs["Value"], s.inputs[0])
            up = t.nodes.new("ShaderNodeMath"); up.operation = "ADD"; up.inputs[1].default_value = 0.5
            t.links.new(s.outputs[0], up.inputs[0])
            sg = t.nodes.new("ShaderNodeMath"); sg.operation = "SIGN"
            t.links.new(up.outputs[0], sg.inputs[0])
            k = t.nodes.new("ShaderNodeVectorMath"); k.operation = "SCALE"
            k.inputs[0].default_value = [x * LEAN for x in v]
            t.links.new(sg.outputs[0], k.inputs["Scale"])
            p = t.nodes.new("ShaderNodeVectorMath"); p.operation = "ADD"
            t.links.new(g.outputs["Normal"], p.inputs[0]); t.links.new(k.outputs[0], p.inputs[1])
            n = t.nodes.new("ShaderNodeVectorMath"); n.operation = "NORMALIZE"
            t.links.new(p.outputs[0], n.inputs[0])
            b = t.nodes.new("ShaderNodeBsdfDiffuse"); b.inputs[0].default_value = (1, 1, 1, 1)
            t.links.new(n.outputs[0], b.inputs["Normal"])
            t.links.new(b.outputs[0], end.inputs[0])
        return build
    LEAN = 0.75
    half = SIZE // 2
    o, im = painter("Normals", flat)
    big, _ = bake(o, im, SIZE, "EMIT", None, 1)
    write(big[..., :3], RAW / "normal.exr")
    small, _ = bake(o, im, half, "EMIT", None, 1)
    write(small[..., :3], RAW / "normal-half.exr")
    N = small[..., :3] * 2 - 1
    white, wim = painter("White", plain)
    leans = [painter(f"Lean {k}", leaning(k)) for k in range(3)]
    dl = {"DIRECT", "INDIRECT"}
    for layer in LAYERS:
        only(layer)
        a, t = bake(white, wim, SIZE, "DIFFUSE", dl, SAMPLES)
        full = clean(a[..., :3], RAW / "normal.exr")
        write(full[..., :3], RAW / f"light-{layer}.exr")
        a, t0 = bake(white, wim, half, "DIFFUSE", dl, SAMPLES)
        E = [lum(clean(a[..., :3], RAW / "normal-half.exr"))]
        for lo, lim in leans:
            a, t1 = bake(lo, lim, half, "DIFFUSE", dl, SAMPLES)
            E.append(lum(clean(a[..., :3], RAW / "normal-half.exr")))
        # E(n) = A (1 + n.v). Four looks at each spot give v, the way the light leans, by least squares.
        sg = np.where(N >= -0.0, 1.0, -1.0)
        rows = [N]
        for k in range(3):
            q = N.copy(); q[..., k] += sg[..., k] * LEAN
            rows.append(q / np.maximum(np.linalg.norm(q, axis=2, keepdims=True), 1e-6))
        M = np.stack(rows, 2).reshape(-1, 4, 3)
        R = np.stack(E, 2).reshape(-1, 4) / np.maximum(E[0].reshape(-1, 1), 1e-6) - 1     # E_i/E_0 - 1 = (n_i - n_0).v'
        D = M[:, 1:] - M[:, :1]
        ata = np.einsum("nij,nik->njk", D, D) + np.eye(3) * 0.03
        n0 = M[:, 0]
        prior = n0 * 0.45                                                                 # light mostly arrives from the front
        atb = np.einsum("nij,ni->nj", D, R[:, 1:]) + prior * 0.03
        w = np.linalg.solve(ata, atb[..., None])[..., 0]                                  # v' = v / (1 + n0.v)
        L = np.linalg.norm(w, axis=1, keepdims=True)
        w = w / np.maximum(1.0, L)
        write((w * 0.5 + 0.5).reshape(half, half, 3), RAW / f"way-{layer}.exr")
        print("light", layer, t, "s, direction", round(t0 + t1 * 3), "s", flush=True)
    for x in [o, white] + [q for q, _ in leans]:
        bpy.data.objects.remove(x)


# ---------------------------------------------------------------- age and dirt, one picture for the room
def rewire(m, build):
    """Swap a material's output for a flat emission while something is painted. Returns a function that puts it back."""
    t = m.node_tree
    end = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    was = [l.from_socket for l in end.inputs[0].links]
    e = t.nodes.new("ShaderNodeEmission")
    build(t, e)
    t.links.new(e.outputs[0], end.inputs[0])

    def back():
        t.nodes.remove(e)
        if was:
            t.links.new(was[0], end.inputs[0])
    return back


def on_sheet(o, pic_node="BAKE"):
    ims = []
    for m in o.data.materials:
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.name = pic_node
        for x in m.node_tree.nodes:
            x.select = False
        n.select = True
        m.node_tree.nodes.active = n
        ims.append(n)
    return ims


class Many:
    """Stand-in for one image node when an object wears many materials."""
    def __init__(self, nodes): self.__dict__["nodes"] = nodes
    def __setattr__(self, k, v):
        for n in self.nodes:
            setattr(n, k, v)


if "vary" in WHAT:
    size = SIZE // 2
    ims = Many(on_sheet(sheet))
    backs = []
    for m in sheet.data.materials:
        k = m.node_tree.nodes.get("VARY")
        backs.append(rewire(m, (lambda t, e, k=k: t.links.new(k.outputs[0], e.inputs[0])) if k else (lambda t, e: setattr(e.inputs[0], "default_value", (0.5, 0.5, 0, 1)))))
    # The sheet stands in for everything here. Left in place, the originals lie on top of it and shadow every spot at random.
    twins = [o for o in S.objects if o.type == "MESH" and o != sheet and not o.hide_render]
    for o in twins:
        o.hide_render = True
    a, t = bake(sheet, ims, size, "EMIT", None, 48)
    for o in twins:
        o.hide_render = False
    for b in backs:
        b()
    for n in ims.nodes:
        n.id_data.nodes.remove(n)
    write(a[..., :3], RAW / "vary.exr")
    print("vary", t, "s", flush=True)


# ---------------------------------------------------------------- hand-painted hero materials get pictures of their own
if "unique" in WHAT:
    for name, info in MATS.items():
        if not info.get("unique") or name not in bpy.data.materials:
            continue
        m = bpy.data.materials[name]
        objs = [o for o in S.objects if o.type == "MESH" and m.name in [x.name for x in o.data.materials]]
        # their faces on the sheet, unwrapped again into this material's own picture
        d = sheet.data
        slot = [x.name for x in d.materials].index(name) if name in [x.name for x in d.materials] else -1
        if slot < 0:
            continue
        for x in C.selected_objects:
            x.select_set(False)
        sheet.hide_render = False
        sheet.select_set(True)
        C.view_layer.objects.active = sheet
        d.uv_layers.active = d.uv_layers["Tile"]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="DESELECT")
        sheet.active_material_index = slot
        bpy.ops.object.material_slot_select()
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002)
        bpy.ops.object.mode_set(mode="OBJECT")
        area = sum(p.area for p in d.polygons if p.material_index == slot)
        size = int(2 ** min(11, max(7, round(math.log2(max(1.0, math.sqrt(area * 1.6) * info["texels"]))))))
        one = d.copy()
        bm = bmesh.new(); bm.from_mesh(one)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != slot], context="FACES")
        bm.to_mesh(one); bm.free()
        one.uv_layers.remove(one.uv_layers["Light"])
        no = np.empty(len(one.vertices) * 3, np.float32); one.vertices.foreach_get("normal", no)
        co = np.empty(len(one.vertices) * 3, np.float32); one.vertices.foreach_get("co", co)
        one.vertices.foreach_set("co", co + no * 0.0006)      # clear of its twin, which would shadow it
        o = bpy.data.objects.new("Hero", one); S.collection.objects.link(o)
        sheet.hide_render = True
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        im = m.node_tree.nodes.new("ShaderNodeTexImage")
        for x in m.node_tree.nodes:
            x.select = False
        im.select = True; m.node_tree.nodes.active = im
        out = {}
        for part, key in (("color", "Base Color"), ("rough", "Roughness"), ("metal", "Metallic")):
            s = p.inputs[key]

            def build(t, e, s=s):
                if s.links:
                    t.links.new(s.links[0].from_socket, e.inputs[0])
                else:
                    v = s.default_value
                    e.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
            back = rewire(m, build)
            a, t = bake(o, im, size, "EMIT", None, 24)
            back()
            out[part] = a
        a, _ = bake(o, im, size, "NORMAL", None, 24)
        safe = "".join(ch if ch.isalnum() else "_" for ch in name)
        write(out["color"][..., :3], RAW / f"u-{safe}-color.exr")
        write(np.dstack([a[..., 0], a[..., 1], out["rough"][..., 0], out["metal"][..., 0]]), RAW / f"u-{safe}-shape.exr")
        m.node_tree.nodes.remove(im)
        bpy.data.objects.remove(o)
        print("hero", name, size, flush=True)

# ---------------------------------------------------------------- what polished things reflect
if "probes" in WHAT:
    cam = bpy.data.cameras.new("Probe")
    po = bpy.data.objects.new("Probe", cam); S.collection.objects.link(po)
    cam.type, cam.panorama_type = "PANO", "EQUIRECTANGULAR"
    cam.clip_start = 0.01
    po.rotation_euler = (math.pi / 2, 0, 0)
    S.camera = po
    c.samples, c.use_denoising = 192, True
    c.denoiser = "OPENIMAGEDENOISE"
    S.render.image_settings.file_format, S.render.image_settings.color_depth = "OPEN_EXR", "16"
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1024, 512, 100
    for layer in LAYERS:
        only(layer)
        for i, p in enumerate(META["probes"]):
            po.location = p["at"]
            S.render.filepath = str(RAW / f"probe-{i}-{layer}.exr")
            bpy.ops.render.render(write_still=True)
    c.use_denoising = False
    print("probes", len(META["probes"]), flush=True)

# ---------------------------------------------------------------- geometry
if "mesh" in WHAT or "unique" in WHAT:
    m = sheet.data
    n = len(m.polygons)
    get = lambda src, key, k, ty=np.float32: (lambda b: (src.foreach_get(key, b), b)[1])(np.empty(k, ty))
    lv = get(m.loops, "vertex_index", n * 3, np.int32)
    co = get(m.vertices, "co", len(m.vertices) * 3).reshape(-1, 3)[lv]
    no = get(m.attributes["shade"].data, "vector", n * 9).reshape(-1, 3)
    u0 = get(m.uv_layers["Tile"].data, "uv", n * 6).reshape(-1, 2)
    u1 = get(m.uv_layers["Light"].data, "uv", n * 6).reshape(-1, 2)
    mi = get(m.polygons, "material_index", n, np.int32)
    nd = get(m.attributes["node"].data, "value", n, np.int32)
    nodes = json.loads(m["nodes"])
    names = [x.name for x in m.materials]
    # shading normals that the cuts blended may have lost their length
    ln = np.linalg.norm(no, axis=1, keepdims=True)
    tri = co.reshape(-1, 3, 3)
    g = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)
    no = np.where(ln > 0.2, no / np.maximum(ln, 1e-6), np.repeat(g, 3, 0))
    # nearest box of reflections for each corner, chosen by face so nothing smears
    cen = tri.mean(1)
    best = np.zeros(n, np.int32)
    score = np.full(n, 1e9)
    for i, p in enumerate(META["probes"]):
        lo, hi = np.array(p["lo"]), np.array(p["hi"])
        out = np.linalg.norm(np.maximum(np.maximum(lo - cen, cen - hi), 0), axis=1) + 0.02 * np.linalg.norm(cen - np.array(p["at"]), axis=1)
        k = out < score
        best[k], score[k] = i, out[k]
    # shift each face's scan so the numbers stay small
    shift = np.repeat(np.floor(u0.reshape(-1, 3, 2).min(1)), 3, 0)
    tiled = np.array([not (MATS.get(x, {}).get("own") or MATS.get(x, {}).get("unique") or MATS.get(x, {}).get("scanned")) for x in names])[mi]
    u0 = np.where(np.repeat(tiled, 3)[:, None], u0 - shift, u0)
    rec = np.zeros(n * 3, dtype=[("p", "<f4", 3), ("n", "i1", 4), ("t", "<f4", 2), ("l", "<u2", 2)])
    rec["p"], rec["t"] = co, u0
    rec["n"][:, :3], rec["n"][:, 3] = np.clip(np.round(no * 127), -127, 127), np.repeat(best, 3)
    rec["l"] = np.clip(np.round(u1 * 65535), 0, 65535)
    size = 5.0 * 2 ** np.floor(np.log2(np.maximum(1, away(cen) / 10.0)))          # what is far off is drawn in bigger lumps
    cell = np.floor(cen / size[:, None]).astype(int)
    size = size.astype(int)
    order = np.lexsort((cell[:, 2], cell[:, 1], cell[:, 0], size, mi, nd))
    key = np.stack([nd, mi, size, cell[:, 0], cell[:, 1], cell[:, 2]], 1)[order]
    tri_rec = rec.reshape(-1, 3)[order].reshape(-1)
    u, inv = np.unique(tri_rec, return_inverse=True)
    idx = inv.reshape(-1)
    first = np.full(len(u), -1, np.int64)
    uq, fi = np.unique(idx, return_index=True)
    first[uq[np.argsort(fi)]] = np.arange(len(uq))
    vb = u[np.argsort(first)]
    ib = first[idx].astype("<u4")
    edges = np.flatnonzero(np.any(key[1:] != key[:-1], 1)) + 1
    starts = np.concatenate([[0], edges, [n]])
    parts = []
    p3 = vb["p"][ib].reshape(-1, 3, 3)
    for a, b in zip(starts[:-1], starts[1:]):
        q = p3[a:b].reshape(-1, 3)
        parts.append(dict(node=nodes[key[a, 0]], mat=names[key[a, 1]], first=int(a * 3), count=int((b - a) * 3), lo=[round(float(v), 3) for v in q.min(0)], hi=[round(float(v), 3) for v in q.max(0)]))
    (OUT / "room.mesh").write_bytes(struct.pack("<II", len(vb), len(ib)) + vb.tobytes() + ib.tobytes())
    json.dump(dict(meta=META, mats=MATS, parts=parts), open(OUT / "room.json", "w"))
    print("mesh", len(vb), "vertices", n, "triangles", len(parts), "parts", round((OUT / "room.mesh").stat().st_size / 1e6, 1), "MB", flush=True)
for p in ("_noisy.exr", "_clean.exr"):
    (RAW / p).unlink(missing_ok=True)
print("DONE", flush=True)
