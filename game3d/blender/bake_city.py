"""Turn a finished city block, or a thing that moves about the city, into what the game loads.
  Blender -b build/city/NAME/scene.blend -P blender/bake_city.py -- [size 4096] [samples 160] [what]
what: mesh,lut,light,vary,unique,probes,cubes,far,solid. Writes build/city/NAME/raw/*, room.mesh, room.json, far.mesh, cubes.npz, solid.npz. pack_city.py squeezes them.
The neighbours that have been built stand round the block while it is baked. A thing (build/things/NAME) is baked under a plain white sky: only how open each spot is."""
import bpy, bmesh, json, math, struct, sys, time
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SIZE = int(args[0]) if args else 4096
SAMPLES = int(args[1]) if len(args) > 1 else 160
C, S = bpy.context, bpy.context.scene
OUT = Path(bpy.data.filepath).parent
RAW = OUT / "raw"
RAW.mkdir(exist_ok=True)
META, MATS = json.loads(S["meta"]), json.loads(S["mats"])
THING = "thing" in META
WHAT = args[2].split(",") if len(args) > 2 else ["mesh", "lut", "light", "vary", "unique", "probes"] + ([] if THING else ["cubes", "far", "solid"])
LAYERS = META["layers"]
S.frame_set(1)
STAND_IN = ("Backdrop", "Cubes")
ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "city/plan.json").read_text())
HILL = np.load(ROOT / "city/height.npy")
for q_ in sorted((ROOT / "build/city").glob("*/raise.npz")):            # ground a block has piled up on the city's own
    q_ = np.load(q_); HILL = HILL.copy(); HILL[q_["j"], q_["i"]] += q_["z"]
BX, BY = PLAN["bounds"][:2]
BLOCK = None if THING else next(b for b in PLAN["blocks"] if b["name"] == META["block"])


def height(x, y):
    fx, fy = np.clip((np.asarray(x, float) - BX) / 0.5 - 0.5, 0, HILL.shape[1] - 1.001), np.clip((np.asarray(y, float) - BY) / 0.5 - 0.5, 0, HILL.shape[0] - 1.001)
    i, j = fx.astype(int), fy.astype(int); a, b = fx - i, fy - j
    return (HILL[j, i] * (1 - a) + HILL[j, i + 1] * a) * (1 - b) + (HILL[j + 1, i] * (1 - a) + HILL[j + 1, i + 1] * a) * b


def within(P, poly):
    """Which of the points lie inside a polygon."""
    q = np.asarray(poly, float); r = np.zeros(len(P), bool)
    for (x0, y0), (x1, y1) in zip(q, np.roll(q, -1, 0)):
        k = (y0 > P[:, 1]) != (y1 > P[:, 1])
        if k.any():
            r[k] ^= P[k, 0] < (x1 - x0) * (P[k, 1] - y0) / (y1 - y0) + x0
    return r


def shape(P, s):
    r = within(P, s["poly"])
    for h in s["holes"]:
        r &= ~within(P, h)
    return r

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
if not THING:                                            # the neighbours' walls, lamps and windows
    import city
    city.around(META["block"], 60.0)
    if BLOCK["box"][0] < 75 and BLOCK["box"][2] > -75 and BLOCK["box"][1] < 85:
        import marlow
        marlow.stand()
for i in bpy.data.images:                                # a borrowed car can bring a path that starts from its own file
    p = Path(bpy.path.abspath(i.filepath)) if i.source == "FILE" and i.filepath and not i.packed_file else None
    if p and not p.exists():
        own = ROOT / "art" / p.name
        if own.exists():
            i.filepath = str(own); i.reload()
        print("picture", p.name, "found in art" if own.exists() else "MISSING", flush=True)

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
    if THING:                                           # a white sky and nothing else
        for socket, v, l in emitters:
            socket.default_value = 0.0
        for o in lights:
            o.hide_render = True
        bg = S.world.node_tree.nodes["Background"]
        for l in list(bg.inputs[0].links):
            S.world.node_tree.links.remove(l)
        bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), 1.0
        return
    for socket, v, l in emitters:
        socket.default_value = v if l == layer else 0.0
    for o in lights:
        o.hide_render = (o.get("layer") or LAYERS[0]) != layer
    sky_socket.default_value = SKY if layer == LAYERS[0] else 0.0


def kind(m):
    return MATS.get(m.name, {}).get("kind", "solid")


def gather():
    """Copies of everything solid, joined, cut into pieces that pack, unwrapped once for light."""
    if "Sheet" in bpy.data.objects:
        return bpy.data.objects["Sheet"]
    vs, fs, mi, tile, nid, rid, base, nodes = [], [], [], [], [], [], 0, [""]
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
        rid.append(np.full(len(ti), float(o.get("reach", 0)), np.float32))
        base += n
    v, f, mi, tile, nid, norms = np.concatenate(vs), np.concatenate(fs), np.concatenate(mi), np.concatenate(tile), np.concatenate(nid), np.concatenate(norms)
    rid = np.concatenate(rid)
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    ok = area > 1e-9
    k3 = np.repeat(ok, 3)
    f, mi, nid, tile, norms, rid = f[ok], mi[ok], nid[ok], tile[k3], norms[k3], rid[ok]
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
    a = d.attributes.new("reach", "FLOAT", "FACE"); a.data.foreach_set("value", rid)
    a = d.attributes.new("shade", "FLOAT_VECTOR", "CORNER"); a.data.foreach_set("vector", norms.astype(np.float32).ravel())
    d["nodes"] = json.dumps(nodes)
    o = bpy.data.objects.new("Sheet", d)
    S.collection.objects.link(o)
    print("joined", len(f), "triangles,", round(float(area.sum())), "m2", flush=True)
    hidden(o)
    cut(o)
    unwrap(o)
    return o



def arrays(d):
    n = len(d.polygons)
    v = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", v)
    f = np.empty(n * 3, np.int32); d.loops.foreach_get("vertex_index", f)
    mi = np.empty(n, np.int32); d.polygons.foreach_get("material_index", mi)
    return v.reshape(-1, 3), f.reshape(-1, 3), mi


def street_points(step, reach=70.0):
    """Places people and cars can be, on roads and pavements near this block."""
    x0, y0, x1, y1 = BLOCK["box"]
    gx, gy = np.meshgrid(np.arange(x0 - reach, x1 + reach, step), np.arange(y0 - reach, y1 + reach, step))
    P = np.stack([gx.ravel(), gy.ravel()], 1)
    k = np.zeros(len(P), bool)
    for q in PLAN["road"]:
        k |= shape(P, q)
    for b in PLAN["blocks"]:
        a = b["box"]
        if a[0] < x1 + reach and a[2] > x0 - reach and a[1] < y1 + reach and a[3] > y0 - reach:
            for q in b["pavement"]:
                k |= shape(P, q)
    P = P[k]
    return np.column_stack([P, height(P[:, 0], P[:, 1])])


YARDS = np.zeros((0, 3))


def box_away(P):
    """How far each place is from the block's own box."""
    x0, y0, x1, y1 = BLOCK["box"]
    return np.hypot(np.maximum(np.maximum(x0 - P[:, 0], P[:, 0] - x1), 0), np.maximum(np.maximum(y0 - P[:, 1], P[:, 1] - y1), 0))


def walkable(full):
    """Yards, alleys, courts, arcades, piers: every metre of the lots somebody can walk to from the pavement. full: everything solid, glass too."""
    x0, y0, x1, y1 = BLOCK["box"]
    decks = [dict(poly=[tuple(p) for p in q], holes=[]) for q in META.get("decks", [])]
    for q in decks:
        a = np.array(q["poly"]); x0, y0, x1, y1 = min(x0, a[:, 0].min()), min(y0, a[:, 1].min()), max(x1, a[:, 0].max()), max(y1, a[:, 1].max())
    gx, gy = np.meshgrid(np.arange(math.floor(x0) + 0.5, x1), np.arange(math.floor(y0) + 0.5, y1))
    P = np.stack([gx.ravel(), gy.ravel()], 1)
    pave, lot = np.zeros(len(P), bool), np.zeros(len(P), bool)
    for q in BLOCK["pavement"] + BLOCK["road"]:
        pave |= shape(P, q)
    for q in BLOCK["lot"] + decks:
        lot |= shape(P, q)
    z, w = height(P[:, 0], P[:, 1]), gx.shape[1]
    go, was, todo = (pave | lot), pave.copy(), list(np.flatnonzero(pave))
    while todo:
        i = todo.pop()
        for j in ((i + 1) if (i + 1) % w else -1, (i - 1) if i % w else -1, i + w, i - w):
            if j < 0 or j >= len(P) or was[j] or not go[j]:
                continue
            for h in (0.6, 1.3):
                a, b = Vector((*P[i], z[i] + h)), Vector((*P[j], z[j] + h))
                l = (b - a).length
                if full.ray_cast(a, (b - a) / l, l + 0.15)[0] is not None:
                    break
            else:
                was[j] = True; todo.append(j)
    k = was & lot & ~pave
    print("yards", int(k.sum()), "m2 can be walked", flush=True)
    return np.column_stack([P[k], z[k]])


def components(f, n):
    lab = np.arange(n)
    while True:
        low = lab[f].min(1)
        new = lab.copy(); np.minimum.at(new, f.ravel(), np.repeat(low, 3)); new = new[new]
        if (new == lab).all():
            return lab
        lab = new


def hidden(o):
    """Faces that can be seen from no road, no pavement, not from the hill, and not in a puddle."""
    d = o.data
    v, f, mi = arrays(d)
    n = len(f)
    clear = np.array([kind(m) == "glass" for m in d.materials])[mi]
    ground = np.array([kind(m) == "road" for m in d.materials])[mi]
    who = np.empty(n, np.int32); d.attributes["node"].data.foreach_get("value", who)
    tri = v[f]; cen = tri.mean(1)
    nor = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-12)
    keep = np.flatnonzero(~clear)
    pts = [tuple(p) for p in v]
    tree = BVHTree.FromPolygons(pts, [tuple(t) for t in f[keep]], all_triangles=True)
    above = BVHTree.FromPolygons(pts, [tuple(t) for t in f[np.flatnonzero(~clear & ~ground)]], all_triangles=True)
    rng = np.random.default_rng(3)
    if not THING:
        global YARDS
        YARDS = walkable(BVHTree.FromPolygons(pts, [tuple(t) for t in f[np.flatnonzero(~ground)]], all_triangles=True))
    if THING:
        a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        eyes = np.array([(r * math.cos(t), r * math.sin(t), z) for r, z in ((3.2, 0.7), (4.2, 1.7), (7, 3.0), (6, 9)) for t in a] + [(0.36, 0.18, 1.18), (0.30, 0.0, 1.22), (0.42, 0.35, 1.25), (0, 0.2, 1.2), (-0.3, 0.1, 1.2), (0.36, 0.5, 1.1)])
        low = eyes[:40] * (1, 1, -1)
    else:
        p = street_points(6.0)
        p = p + np.column_stack([rng.uniform(-2, 2, (len(p), 2)), np.zeros(len(p))])
        if len(YARDS):                                       # one place in every 3 m square, as it stands: no wandering into walls
            _, i = np.unique(np.floor(YARDS[:, :2] / 3.0).astype(int), axis=0, return_index=True)
            p = np.concatenate([p, YARDS[i]])
        hill = np.array([(x, y, z) for e in PLAN["edges"] if e["road"] == "hill" for x, y, z in e["points"]][::6], float) + (0, 0, 2.2)
        eyes = np.concatenate([p + (0, 0, 1.6), p + (0, 0, 3.0)])
        low = p * (1, 1, -1) - (0, 0, 1.6)
    print("eyes", len(eyes), flush=True)
    seen = clear.copy() | (ground & (nor[:, 2] > 0))
    fore, aft = np.zeros(n, np.int32), np.zeros(n, np.int32)
    size = np.sqrt(np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2)

    def ask(todo, E, T, near, more):
        """For each face, look back at a few eyes: the nearest on its bright side, others at random."""
        ok = np.zeros(len(todo), bool)
        for a in range(0, len(todo), 2000):
            i = todo[a:a + 2000]
            to = E[None] - cen[i][:, None]
            dist = np.linalg.norm(to, axis=2)
            side = np.einsum("nek,nk->ne", to, nor[i])
            rank = np.where(side > 0.02 * dist, dist, 1e9)
            o1 = np.argsort(rank, axis=1)[:, :near * 3:3]
            o2 = rng.integers(0, len(E), (len(i), more))
            o3 = np.argsort(np.where(side < 0, dist, 1e9), axis=1)[:, :2]
            for j, q in enumerate(i):
                for e in list(o1[j]) + list(o2[j]) + list(o3[j]):
                    s = side[j, e]
                    if abs(s) < 1e-6:
                        continue
                    u = Vector(to[j, e] / dist[j, e])
                    for b in range(2):
                        w = rng.dirichlet((1, 1, 1)) if b else (1 / 3,) * 3
                        p0 = Vector(tri[q, 0] * w[0] + tri[q, 1] * w[1] + tri[q, 2] * w[2])
                        if T.ray_cast(p0 + u * 0.002, u, dist[j, e])[0] is None:
                            (fore if s > 0 else aft)[q] += 1
                            ok[a + j] = ok[a + j] or True
                            break
                    if ok[a + j] and fore[q] + aft[q] >= 2:
                        break
        return todo[ok]
    t = time.time()
    seen[ask(np.flatnonzero(~seen), eyes, tree, 7, 5)] = True
    if THING:
        # A big face mostly behind a bumper or a number plate still shows at a corner: two looks at it miss that, and then there is a hole. So look at all of it.
        for i in np.flatnonzero(~seen & (who == 0) & (size > 0.004)):
            to = eyes - cen[i]; front = np.flatnonzero(np.abs(to @ nor[i]) > 0.02 * np.linalg.norm(to, axis=1))
            if not len(front):
                continue
            for _ in range(int(np.clip((size[i] / 0.015) ** 2, 12, 160))):
                w, e = rng.dirichlet((1, 1, 1)), eyes[front[rng.integers(0, len(front), 6)]]
                p0 = w @ tri[i]
                for q in e:
                    u = q - p0; l = np.linalg.norm(u); u /= l
                    if tree.ray_cast(Vector(p0 + u * 0.002), Vector(u), l)[0] is None:
                        seen[i] = True
                        (fore if nor[i] @ u > 0 else aft)[i] += 1
                        break
                if seen[i]:
                    break
    under = np.flatnonzero(~seen & (nor[:, 2] < -0.3) & (cen[:, 2] > 0.1))
    if len(under):
        seen[ask(under, low, above, 5, 2)] = True
    if not THING:
        rest = np.flatnonzero(~seen & (size > 0.12))
        if len(rest):
            seen[ask(rest, hill, tree, 3, 2)] = True
    def look(E, T, idx, rays, lo, hi, tell=False):
        """Out from where people stand, every way they can turn their heads: whatever they see stays. Finds the big wall that ask() misses
        when a sill or a pier hides it from the few eyes it tried. idx: which face is which in T. Returns how much of what was hit had been missed."""
        new = hit = 0
        q = rng.integers(0, len(E), rays)
        yaw, pitch = rng.uniform(-math.pi, math.pi, rays), rng.uniform(lo, hi, rays)
        U = np.column_stack([np.cos(pitch) * np.sin(yaw), np.cos(pitch) * np.cos(yaw), np.sin(pitch)])
        P = E[q] + (np.column_stack([rng.uniform(-1, 1, (rays, 2)), rng.uniform(-0.35, 0.3, rays)]) if not THING else 0)
        cast = T.ray_cast
        for p, u in zip(P.tolist(), U.tolist()):
            i = cast(p, u, 160)[2]
            if i is None:
                continue
            i = idx[i]; hit += 1
            if seen[i]:
                continue
            new += 1
            if not tell:
                seen[i] = True
                (fore if nor[i] @ u < 0 else aft)[i] += 1
        return new / max(hit, 1)
    if not THING:
        near = street_points(2.0)
        near = np.concatenate([near[box_away(near) < 45], YARDS]) + (0, 0, 1.6)
        look(near, tree, keep, 8_000_000, -0.6, 1.25)
        look(np.concatenate([eyes, hill]), tree, keep, 500_000, -0.7, 0.9)
        print("still missing", round(100 * look(near, tree, keep, 300_000, -0.6, 1.25, tell=True), 3), "% of what a walker sees", flush=True)
    print("looked in", round(time.time() - t), "s", flush=True)
    seen |= who > 0
    lab = components(f, len(v))
    count = lambda w: np.bincount(lab[f[:, 0]], weights=np.minimum(w, 4), minlength=len(v))[lab[f[:, 0]]]
    turn = (count(aft) > 5 * count(fore)) & (who == 0)
    bm = bmesh.new(); bm.from_mesh(d); bm.faces.ensure_lookup_table()
    shade = bm.loops.layers.float_vector["shade"]
    back = [bm.faces[i] for i in np.flatnonzero(turn & seen)]
    for q in back:
        for l in q.loops:
            l[shade] = -l[shade]
    bmesh.ops.reverse_faces(bm, faces=back)
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(~seen)], context="FACES")
    bm.to_mesh(d); bm.free()
    print("turned", len(back), "kept", len(d.polygons), "of", n, flush=True)


CELL = 16.0


def cut(o):
    """Big faces are cut where the drawing cells meet, so what is out of the picture is not drawn."""
    d = o.data
    if THING:
        return
    bm = bmesh.new(); bm.from_mesh(d)
    for axis in (0, 1):
        co = [v.co[axis] for v in bm.verts]
        for t in np.arange(math.ceil(min(co) / CELL) * CELL, max(co), CELL):
            t = float(t) + 0.011
            big = [f for f in bm.faces if min(v.co[axis] for v in f.verts) < t - 3.0 and max(v.co[axis] for v in f.verts) > t + 3.0]
            if not big:
                continue
            geom = big + list({e for f in big for e in f.edges}) + list({v for f in big for v in f.verts})
            way = Vector((0, 0, 0)); way[axis] = 1
            r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=way * t, plane_no=way, dist=1e-5)
            bmesh.ops.split_edges(bm, edges=[e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(d); bm.free()


def away(cen):
    """How far each point is from anywhere the player can be."""
    if THING:
        return np.full(len(cen), 1.0)
    from mathutils.kdtree import KDTree
    p = street_points(3.0, 30.0)
    p = np.concatenate([p, YARDS[::3]])
    k = KDTree(len(p))
    for i, q in enumerate(p):
        k.insert((q[0], q[1], q[2] + 1.6), i)
    k.balance()
    return np.array([k.find(q)[2] for q in cen])


def thrift(m):
    """The light sheet goes where the player can come close. Lamps, window pictures and glass need almost none."""
    v, f, mi = arrays(m)
    n = len(f)
    uv = np.empty(n * 6, np.float32); m.uv_layers["Light"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    c = np.stack([f.ravel(), np.round(uv[:, 0] * 2e5).astype(np.int64), np.round(uv[:, 1] * 2e5).astype(np.int64)], 1)
    _, c = np.unique(c, axis=0, return_inverse=True); c = c.reshape(-1, 3)
    isle = components(c, c.max() + 1)[c[:, 0]]
    far = away(v[f].mean(1))
    near = np.full(c.max() + 1, 1e9); np.minimum.at(near, isle, far)
    k = np.clip(7.0 / np.maximum(near[isle], 1e-3), 0.10, 1.0)
    what = np.array([kind(x) for x in m.materials])[mi]
    r = np.empty(n, np.float32); m.attributes["reach"].data.foreach_get("value", r)
    k = np.where(np.isin(what, ("glow", "rooms", "film")), 0.02, np.where(what == "glass", 0.15 if not THING else 0.4, k * np.where((r > 0) & (r < 31), 0.7, 1.0)))
    if THING:
        ins = np.isin(isle, [])
    m.uv_layers["Light"].data.foreach_set("uv", (uv * np.repeat(k, 3)[:, None]).astype(np.float32).ravel())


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
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0003, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    thrift(m)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.0003, shape_method="CONVEX")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(m.loops) * 2, np.float32); m.uv_layers["Light"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    mine = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
    area = np.array([p.area for p in m.polygons])
    k = np.array([kind(x) == "road" for x in m.materials])[arrays(m)[2]] if not THING else area > 0
    print("unwrapped in", round(time.time() - t), "s, uses", round(100 * float(mine.sum())), "%,", round(math.sqrt(float(mine[k].sum() / area[k].sum())) * SIZE), "texels a metre on the ground", flush=True)


sheet = gather()
sheet.hide_render = True
if "mesh" in WHAT:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "sheet.blend"), compress=False, copy=True)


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

# ---------------------------------------------------------------- light for whatever moves through: small white cubes hung in the air
STEP = 6.0
if "cubes" in WHAT:
    x0, y0, x1, y1 = BLOCK["box"]
    gx, gy = np.meshgrid(np.arange(math.floor(x0 / STEP) - 2, math.ceil(x1 / STEP) + 3), np.arange(math.floor(y0 / STEP) - 2, math.ceil(y1 / STEP) + 3))
    I = np.stack([gx.ravel(), gy.ravel()], 1)
    P = I * STEP
    k = within(P, BLOCK["poly"])
    for q in BLOCK["road"]:
        k |= shape(P, q)
    I, P = I[k], P[k]
    z = height(P[:, 0], P[:, 1])
    faces = [((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, -1, 0), (0, 0, 1)), ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), ((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (-1, 0, 0), (0, 1, 0))]
    side = 8
    n = len(P) * 12
    across = 512 // side
    tall = 512 if n <= across * across else 1024
    across = tall // side
    V, F, U = [], [], []
    for i, (x, y) in enumerate(P):
        for h, up in enumerate((0.7, 2.6)):
            for j, (a, b, c_) in enumerate(faces):
                q = i * 12 + h * 6 + j
                o_ = np.array((x, y, z[i] + up)) + np.array(a) * 0.07
                b, c_ = np.array(b) * 0.07, np.array(c_) * 0.07
                F.append(tuple(range(len(V), len(V) + 4)))
                V += [tuple(o_ - b - c_), tuple(o_ + b - c_), tuple(o_ + b + c_), tuple(o_ - b + c_)]
                u, w = q % across, q // across
                U += [((u + s) / across, (w + t) / across) for s, t in ((0.02, 0.02), (0.98, 0.02), (0.98, 0.98), (0.02, 0.98))]
    d = bpy.data.meshes.new("Cubes"); d.from_pydata(V, [], F)
    d.uv_layers.new(name="Light").data.foreach_set("uv", np.array(U, np.float32).ravel())
    m = bpy.data.materials.new("Cube white"); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    b, e, im = t.nodes.new("ShaderNodeBsdfDiffuse"), t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeTexImage")
    b.inputs[0].default_value = (1, 1, 1, 1); t.links.new(b.outputs[0], e.inputs[0]); t.nodes.active = im; im.select = True
    d.materials.append(m)
    o = bpy.data.objects.new("Cubes", d); S.collection.objects.link(o)
    for k in ("camera", "diffuse", "glossy", "transmission", "volume_scatter", "shadow"):
        setattr(o, "visible_" + k, False)
    a, t = bake(o, im, tall, "DIFFUSE", {"DIRECT", "INDIRECT"}, 1024, 0)
    q = np.arange(n); r = np.zeros((n, 3), np.float32)
    for i in q:
        u, w = (i % across) * side, (i // across) * side
        r[i] = np.median(a[w + 2:w + side - 2, u + 2:u + side - 2, :3].reshape(-1, 3), axis=0)
    assert r.max() > 0, "no light in the air"
    np.savez_compressed(OUT / "cubes.npz", at=I.astype(np.int16), light=r.reshape(-1, 2, 6, 3))
    bpy.data.objects.remove(o)
    print("cubes", len(P), t, "s", flush=True)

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
    rc = get(m.attributes["reach"].data, "value", n)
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
    tiled = np.array([not (MATS.get(x, {}).get("own") or MATS.get(x, {}).get("kind") == "rooms" or MATS.get(x, {}).get("unique") or MATS.get(x, {}).get("scanned")) for x in names])[mi]
    u0 = np.where(np.repeat(tiled, 3)[:, None], u0 - shift, u0)
    if len(u0) and not THING:
        u0 = np.clip(u0, -4000, 4000)
    rec = np.zeros(n * 3, dtype=[("p", "<f4", 3), ("n", "i1", 4), ("t", "<f4", 2), ("l", "<u2", 2)])
    rec["p"], rec["t"] = co, u0
    rec["n"][:, :3], rec["n"][:, 3] = np.clip(np.round(no * 127), -127, 127), np.repeat(best, 3)
    rec["l"] = np.clip(np.round(u1 * 65535), 0, 65535)
    cell = np.floor(cen[:, :2] / CELL).astype(int) if not THING else np.zeros((n, 2), int)
    reach = rc.astype(int)
    order = np.lexsort((cell[:, 1], cell[:, 0], reach, mi, nd))
    key = np.stack([nd, mi, reach, cell[:, 0], cell[:, 1]], 1)[order]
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
        parts.append(dict(reach=int(key[a, 2]), node=nodes[key[a, 0]], mat=names[key[a, 1]], first=int(a * 3), count=int((b - a) * 3), lo=[round(float(v), 3) for v in q.min(0)], hi=[round(float(v), 3) for v in q.max(0)]))
    (OUT / "room.mesh").write_bytes(struct.pack("<II", len(vb), len(ib)) + vb.tobytes() + ib.tobytes())
    json.dump(dict(meta=META, mats=MATS, parts=parts), open(OUT / "room.json", "w"))
    print("mesh", len(vb), "vertices", n, "triangles", len(parts), "parts", round((OUT / "room.mesh").stat().st_size / 1e6, 1), "MB", flush=True)

# ---------------------------------------------------------------- the block from far away: one light mesh wearing its finished picture
if "far" in WHAT:
    v, f, mi = arrays(sheet.data)
    r = np.empty(len(f), np.float32); sheet.data.attributes["reach"].data.foreach_get("value", r)
    what = np.array([kind(x) for x in sheet.data.materials])[mi]
    lab = components(f, len(v))[f[:, 0]]
    lo, hi = np.full((len(v), 3), 1e9), np.full((len(v), 3), -1e9)
    np.minimum.at(lo, lab, v[f].min(1)); np.maximum.at(hi, lab, v[f].max(1))
    big = np.sort(hi[lab] - lo[lab], axis=1)
    take = (what != "glass") & (what != "road") & ((r == 0) & ((big[:, 2] > 1.1) & (big[:, 1] > 0.5)) | (np.isin(what, ("glow", "rooms")) & (big[:, 2] > 0.35)))
    d = sheet.data.copy()
    bm = bmesh.new(); bm.from_mesh(d); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(~take)], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts, edges=bm.edges, delimit={"MATERIAL"})
    bmesh.ops.triangulate(bm, faces=bm.faces)
    if not len(bm.faces):                                  # nothing here stands up: a speck, so the file is there
        bmesh.ops.create_circle(bm, cap_ends=True, radius=0.01, segments=3, matrix=Matrix.Translation((*np.mean(BLOCK["poly"], 0), -5)))
    bm.to_mesh(d); bm.free()
    o = bpy.data.objects.new("Backdrop far", d); S.collection.objects.link(o)
    want = 14000
    if len(d.polygons) > want:
        q = o.modifiers.new("Less", "DECIMATE"); q.ratio = want / len(d.polygons)
        e = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = d = e
    while d.uv_layers:
        d.uv_layers.remove(d.uv_layers[0])
    tl = d.uv_layers.new(name="Light")
    for x in C.selected_objects:
        x.select_set(False)
    o.select_set(True); C.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.002)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.0015, shape_method="CONVEX")
    bpy.ops.object.mode_set(mode="OBJECT")
    # what each spot of it looks like: taken from the real thing close by, colour times light, by looking a hand's breadth out and in
    o.data.materials.clear()
    m = bpy.data.materials.new("Far"); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    e, im = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeTexImage"); t.nodes.active = im; im.select = True
    b = t.nodes.new("ShaderNodeBsdfDiffuse"); t.links.new(b.outputs[0], e.inputs[0])
    o.data.materials.append(m)
    pic = bpy.data.images.new("far", 1024, 1024, float_buffer=True, alpha=True); pic.colorspace_settings.name = "Non-Color"; im.image = pic
    for x in C.selected_objects:
        x.select_set(False)
    src = sheet.data.copy()
    bm = bmesh.new(); bm.from_mesh(src); bm.faces.ensure_lookup_table()
    gl = [i for i in range(len(bm.faces)) if what[i] == "glass" or what[i] == "road"]
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in gl], context="FACES"); bm.to_mesh(src); bm.free()
    so = bpy.data.objects.new("Backdrop source", src); S.collection.objects.link(so)
    shown = [x for x in S.objects if x.type == "MESH" and not x.hide_render and not x.name.startswith("Backdrop")]
    for x in shown:
        x.hide_render = True
    for k in ("shadow",):
        setattr(o, "visible_" + k, False)
    for k in ("camera", "diffuse", "glossy", "transmission", "volume_scatter", "shadow"):
        setattr(o, "visible_" + k, False)
    so.select_set(True); o.select_set(True); C.view_layer.objects.active = o
    b_ = S.render.bake
    b_.use_selected_to_active, b_.cage_extrusion, b_.max_ray_distance, b_.margin = True, 0.25, 0.6, 3
    c.samples = 96
    t0 = time.time()
    bpy.ops.object.bake(type="COMBINED", pass_filter={"DIRECT", "INDIRECT", "DIFFUSE", "EMIT"}, use_clear=True, margin=3, use_selected_to_active=True, cage_extrusion=0.25, max_ray_distance=0.6)
    b_.use_selected_to_active = False
    a = np.empty(1024 * 1024 * 4, np.float32); pic.pixels.foreach_get(a)
    assert a.max() > 0.01 or len(o.data.polygons) < 4, "no light on the far picture"
    write(clean(a.reshape(1024, 1024, 4)[..., :3])[..., :3], RAW / "far.exr")
    v, f, _ = arrays(o.data)
    uv = np.empty(len(f) * 6, np.float32); o.data.uv_layers["Light"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    rec = np.zeros(len(f) * 3, dtype=[("p", "<f4", 3), ("l", "<u2", 2)])
    rec["p"], rec["l"] = v[f.ravel()], np.clip(np.round(uv * 65535), 0, 65535)
    u, inv = np.unique(rec, return_inverse=True)
    (OUT / "far.mesh").write_bytes(struct.pack("<II", len(u), len(inv)) + u.tobytes() + inv.astype("<u4").tobytes())
    print("far", len(f), "triangles", round(time.time() - t0), "s", flush=True)
    for x in shown:
        x.hide_render = False
    bpy.data.objects.remove(o); bpy.data.objects.remove(so)

# ---------------------------------------------------------------- what is solid at bumper and at shoulder height
if "solid" in WHAT:
    v, f, mi = arrays(sheet.data)
    what = np.array([kind(x) for x in sheet.data.materials])[mi]
    q = v[f[~np.isin(what, ("road",))]]
    lo, hi = q[:, :, 2].min(1), q[:, :, 2].max(1)
    ce = q.mean(1); g = height(ce[:, 0], ce[:, 1])
    q = q[(hi > g + 0.36) & (lo < g + 1.75)]
    a = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2
    rng = np.random.default_rng(2)
    n = np.minimum(np.ceil(a / 0.004).astype(int) + 2, 200000)
    i = np.repeat(np.arange(len(q)), n)
    r = rng.random((len(i), 2)); k = r.sum(1) > 1; r[k] = 1 - r[k]
    p = np.concatenate([q[i, 0] + (q[i, 1] - q[i, 0]) * r[:, :1] + (q[i, 2] - q[i, 0]) * r[:, 1:], q.reshape(-1, 3)])
    z = p[:, 2] - height(p[:, 0], p[:, 1])
    p = p[(z > 0.36) & (z < 1.75)]
    ij = np.unique(np.floor(p[:, :2] / 0.125).astype(np.int32), axis=0)
    np.savez_compressed(OUT / "solid.npz", cells=ij)
    print("solid", len(ij), "cells", flush=True)

# ---------------------------------------------------------------- what polished things reflect
if "probes" in WHAT and not THING:
    cam = bpy.data.cameras.new("Probe")
    po = bpy.data.objects.new("Probe", cam); S.collection.objects.link(po)
    cam.type, cam.panorama_type = "PANO", "EQUIRECTANGULAR"
    cam.clip_start = 0.01
    po.rotation_euler = (math.pi / 2, 0, 0)
    S.camera = po
    c.samples, c.use_denoising = 96, True
    c.denoiser = "OPENIMAGEDENOISE"
    S.render.image_settings.file_format, S.render.image_settings.color_depth = "OPEN_EXR", "16"
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 512, 256, 100
    for layer in LAYERS:
        only(layer)
        for i, p in enumerate(META["probes"]):
            po.location = p["at"]
            S.render.filepath = str(RAW / f"probe-{i}-{layer}.exr")
            bpy.ops.render.render(write_still=True)
    c.use_denoising = False
    print("probes", len(META["probes"]), flush=True)      # last of all: any bake after a round picture comes out black

for p in ("_noisy.exr", "_clean.exr"):
    (RAW / p).unlink(missing_ok=True)
print("DONE", flush=True)
