"""What the three hill blocks (hill, beyond, cliffs) share: ground that follows the hill, paths, steps, walls that climb,
crash barriers, firs and wind-bent pines, rocks, signs. Everything here is in the city's own metres; ground heights come from city.height."""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

import city as CT
import facade as F
import kit as K
import lib
import street as S
from city import G, PLAN, height, inside
from kit import ART, C, MATS, glow, light, mat, meta, put

SHEET = ART / "city_hill.png"
# cells of the sheet: u0, v0, u1, v1 (v up), written by _hill_art.py
CELL = dict(wood=(0.0, 0.75, 0.5, 1.0), wood2=(0.5, 0.75, 1.0, 1.0),
            bracken=(0.0, 0.625, 0.25, 0.75), bracken2=(0.25, 0.625, 0.5, 0.75), gorse=(0.5, 0.5, 0.75, 0.75), long=(0.75, 0.625, 1.0, 0.75), reeds=(0.75, 0.5, 1.0, 0.625),
            litter=(0.0, 0.375, 0.25, 0.625), mud=(0.25, 0.375, 0.5, 0.625),
            foam=(0.0, 0.125, 0.125, 0.375), view=(0.125, 0.25, 0.5, 0.375), board=(0.5, 0.25, 0.75, 0.5), deep=(0.75, 0.375, 0.875, 0.5), edge=(0.875, 0.375, 1.0, 0.5), rocks=(0.75, 0.25, 0.875, 0.375), volts=(0.875, 0.25, 1.0, 0.375),
            lodge=(0.125, 0.1875, 0.375, 0.25), chapel=(0.125, 0.0625, 0.25, 0.1875), hours=(0.25, 0.0625, 0.375, 0.1875), mast=(0.375, 0.125, 0.5, 0.25), bend=(0.375, 0.0, 0.5, 0.125), coast=(0.5, 0.125, 0.75, 0.25), dial=(0.75, 0.125, 0.875, 0.25), fir=(0.875, 0.0, 1.0, 0.25))


# ---------------------------------------------------------------- materials
def M(n):
    if n in MATS or n in F.BOOK:
        return F.M(n)
    return {
        "Rough grass": lambda: mat(n, "withered_grass", 2.3, (0.033, 0.037, 0.016), (0.3, 0.95), normal=1.6, coat=0.08, dirt=0.1, stain=0.65, stain_scale=0.16),
        "Leaf litter": lambda: mat(n, "forest_leaves_03", 2.3, (0.028, 0.024, 0.013), (0.45, 0.98), normal=1.2, coat=0.0, dirt=0.15, stain=0.5, stain_scale=0.3),
        "Path gravel": lambda: mat(n, "gravel_floor_02", 1.7, (0.082, 0.076, 0.066), (0.15, 0.8), normal=1.5, coat=0.35, dirt=0.3, stain=0.6, stain_scale=0.35),
        "Dam stone": lambda: _washed(mat(n, "sandstone_blocks_05", 3.4, (0.118, 0.106, 0.086), (0.3, 1.0), normal=1.7, coat=0.15, dirt=0.5, wear=0.1, stain=0.55, stain_scale=0.35, low=0.2)),
        "Rubble wall": lambda: _washed(mat(n, "rock_wall_08", 2.3, (0.082, 0.077, 0.070), (0.25, 0.95), normal=1.7, coat=0.2, dirt=0.4, wear=0.1, stain=0.5, stain_scale=0.4, low=0.2)),
        "Whitewash": lambda: _washed(mat(n, "rock_wall_08", 2.3, (0.300, 0.285, 0.250), (0.35, 0.95), normal=1.1, coat=0.15, dirt=0.4, wear=0.1, stain=0.5, stain_scale=0.4, low=0.3)),
        "Cliff stone": lambda: mat(n, color=(1, 1, 1), rough=0.72, image=ART / "city_cliffs.png", coat=0.12, dirt=0.45, stain=0.55, stain_scale=0.35),
        "Headland rock": lambda: mat(n, "gravel_floor_02", 3.4, (0.060, 0.055, 0.047), (0.2, 0.9), normal=2.4, coat=0.25, dirt=0.5, stain=0.7, stain_scale=0.3),
        "Reservoir water": lambda: mat(n, None, 1.0, (0.0025, 0.0042, 0.0048), 0.05, coat=1.0, dirt=0.0, stain=0.0),
        "Pine heart": lambda: mat(n, "leafy_grass", 1.2, (0.0075, 0.0115, 0.0070), (0.5, 1.0), normal=2.0, dirt=0.3, stain=0.5, stain_scale=0.8),
        "Hill cards": lambda: mat(n, color=(1, 1, 1), rough=0.62, image=SHEET, cutout=True, coat=0.0, dirt=0.0, stain=0.35, stain_scale=0.5),
        "Hill signs": lambda: mat(n, color=(1, 1, 1), rough=0.38, image=SHEET, coat=0.3, dirt=0.2, stain=0.25, stain_scale=1.5),
        "Mast lamp": lambda: glow(n, (1.0, 0.045, 0.02), 26, "night"),
        "Warm bulb": lambda: glow(n, (1.0, 0.56, 0.22), 14, "night"),
        "Lit room": lambda: glow(n, (1.0, 0.44, 0.12), 0.42, "night"),
    }[n]()


def _washed(m):
    F._weather(m)
    return m


def _name(m):
    """Makes sure of a material, and gives its real name."""
    if m == "Iron":
        m = "Ironwork"
    if m == "Steel":
        m = S.M("zinc").name
    if m in ("Street timber", "Street concrete"):
        S.M("wood" if m == "Street timber" else "stone")
    if m not in MATS:
        M(m)
    return m


class Soup(F.Soup):
    """The kit's soup, which also knows the materials here."""
    def add(s, m, *a, **k):
        return F.Soup.add(s, _name(m), *a, **k)

    def sweep(s, m, *a, **k):
        return F.Soup.sweep(s, _name(m), *a, **k)

    def picture(s, cell, a, b, c, d, m="Hill signs"):
        """A cell of the sheet on four corners, anticlockwise from its bottom left."""
        u0, v0, u1, v1 = CELL[cell]; e = 0.0008
        s.add(m, (a, b, c, d), ((0, 1, 2, 3),), uv=((u0 + e, v0 + e), (u1 - e, v0 + e), (u1 - e, v1 - e), (u0 + e, v1 - e)))

    def run(s, m, path, profile, closed=False, caps=True, turn=0, off=None, keep=False):
        """A moulding (out, up) carried along a path in space. Out is to the right of the walk. keep: scan heights stay level (walls)."""
        p = [Vector(q) for q in path]; n, k = len(p), len(profile); outs = []
        for i in range(n):
            a = p[(i - 1) % n] if closed or i else p[0]; b = p[(i + 1) % n] if closed or i < n - 1 else p[-1]; ns = []
            for u, w in ((a, p[i]), (p[i], b)):
                d = (w - u).xy
                if d.length > 1e-6:
                    ns.append(Vector((d.y, -d.x)).normalized())
            t = sum(ns, Vector((0, 0))).normalized(); outs.append(t / max(0.4, t.dot(ns[0])))
        v = [(q.x + o.x * e, q.y + o.y * e, q.z + z) for q, o in zip(p, outs) for e, z in profile]
        far, up = [0.0], [0.0]
        for a, b in zip(p, p[1:] + p[:1]):
            far.append(far[-1] + (b - a).length)
        for a, b in zip(profile, profile[1:]):
            up.append(up[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        off = off or (s.rng.random() * 7, s.rng.random() * 7); m = _name(m); t = MATS[m].get("tile") or 1.0
        f, uv = [], []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for h in range(k - 1):
                f.append((i * k + h, j * k + h, j * k + h + 1, i * k + h + 1))
                zs = (p[i].z, p[j].z) if keep else (0, 0)
                q = [(far[i], up[h] + zs[0]), (far[i + 1], up[h] + zs[1]), (far[i + 1], up[h + 1] + zs[1]), (far[i], up[h + 1] + zs[0])]
                uv.append([((b + off[1]) / t, (a + off[0]) / t) if turn else ((a + off[0]) / t, (b + off[1]) / t) for a, b in q])
        s.add(m, v, f, uv=uv)
        if caps and not closed and k > 2:
            tri = F._tess([tuple(q) for q in profile])
            for i, start in ((0, True), (n - 1, False)):
                s.add(m, v[i * k:i * k + k], [(a, b, c, -1) if start else (a, c, b, -1) for a, b, c in tri])


def works(objs, name="Works"):
    """Keep these whole: the bake throws away what cannot be seen from a road or a pavement, but on these lots people walk everywhere."""
    objs = [o for o in (objs if isinstance(objs, (list, tuple)) else [objs]) if isinstance(o, bpy.types.Object)]
    for o in objs:
        o["node"] = name
    meta.setdefault("nodes", {}).setdefault(name, dict(pivot=[0, 0, 0]))
    return objs


# ---------------------------------------------------------------- lines and distances
def line(points, step=1.5, smooth=0):
    """A path through points, a point every so many metres. smooth: how often its corners are cut."""
    p = [Vector(q[:2]) for q in points]
    for _ in range(smooth):
        q = [p[0]]
        for a, b in zip(p, p[1:]):
            q += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        p = q + [p[-1]]
    out, left = [p[0]], 0.0
    for a, b in zip(p, p[1:]):
        L = (b - a).length; n = max(1, round(L / step)) if not smooth else 0
        if smooth:
            t = step - left
            while t < L:
                out.append(a.lerp(b, t / L)); t += step
            left = L - (t - step)
        else:
            out += [a.lerp(b, i / n) for i in range(1, n + 1)]
    if (out[-1] - p[-1]).length > 0.05:
        if (out[-1] - p[-1]).length < step * 0.5 and len(out) > 2:
            out[-1] = p[-1]
        else:
            out.append(p[-1])
    return [(q.x, q.y) for q in out]


def beside(points, d):
    """The same line, d metres to its right."""
    return [(x + o.x * d, y + o.y * d) for (x, y), o in zip(points, lib.offsets(points))]


def band(points, w):
    """The outline of a path w wide."""
    return beside(points, w / 2) + beside(points, -w / 2)[::-1]


def on_ground(points, up=0.0):
    return [(x, y, height(x, y) + G + up) for x, y in points]


def far_from(P, rings):
    """Distance from each point to the nearest of some closed outlines."""
    P = np.asarray(P, float); d = np.full(len(P), 1e9)
    for r in rings:
        a = np.asarray(r, float); b = np.roll(a, -1, 0); ab = b - a; L = np.maximum((ab ** 2).sum(1), 1e-9)
        for i in range(0, len(P), 4000):
            q = P[i:i + 4000, None] - a[None]; t = np.clip((q * ab).sum(2) / L, 0, 1)
            d[i:i + 4000] = np.minimum(d[i:i + 4000], np.linalg.norm(q - ab * t[..., None], axis=2).min(1))
    return d


def within(P, poly):
    q = np.asarray(poly, float); P = np.asarray(P, float); r = np.zeros(len(P), bool)
    for (x0, y0), (x1, y1) in zip(q, np.roll(q, -1, 0)):
        k = (y0 > P[:, 1]) != (y1 > P[:, 1])
        if k.any():
            r[k] ^= P[k, 0] < (x1 - x0) * (P[k, 1] - y0) / (y1 - y0) + x0
    return r


ROADS = [q["poly"] for q in PLAN["road"]] + [h for q in PLAN["road"] for h in q["holes"]]


def noise(x, y, s, seed=0):
    """Smooth and cheap, -1..1."""
    from mathutils import noise as N
    return N.noise((x / s + seed * 17.3, y / s - seed * 9.1, seed * 3.7))


# ---------------------------------------------------------------- the ground
def bench(P, lot, paths):
    """A path is cut level across the slope: metres to add so that both its sides lie as high as its middle. The block's own rim never moves."""
    P = np.asarray(P, float); out = np.zeros(len(P)); rim_ = np.clip(far_from(P, [lot]) / 2.5, 0, 1)
    for p, w in paths:
        a = np.asarray(p[:-1], float); ab = np.asarray(p[1:], float) - a; q = P[:, None] - a[None]
        t = np.clip((q * ab).sum(2) / np.maximum((ab ** 2).sum(1), 1e-9), 0, 1); foot = a[None] + ab * t[..., None]; d = np.linalg.norm(P[:, None] - foot, axis=2); k = d.argmin(1)
        for i in np.flatnonzero((d.min(1) < w / 2 + 0.12) & (out == 0)):
            out[i] = (height(*foot[i, k[i]]) - height(*P[i])) * rim_[i]
    return out


def lip(v, z, f, names, name):
    """On bends the plan's lots stop a hand's breadth short of the pavement. There the ground runs on, just under the slabs, until it meets them."""
    from mathutils.bvhtree import BVHTree
    vs, fs = [], []
    for o in C.scene.objects:
        if o.type == "MESH" and o.name.startswith("Ground ") and "paint" not in o.name:
            n = len(vs); vs += [o.matrix_world @ q.co for q in o.data.vertices]; fs += [[n + i for i in p.vertices] for p in o.data.polygons]
    if not fs:
        return 0
    tree = BVHTree.FromPolygons(vs, fs); count = {}
    for k, q in enumerate(f):
        for a, b in ((q[0], q[1]), (q[1], q[2]), (q[2], q[0])):
            count.setdefault((min(a, b), max(a, b)), []).append((a, b, k))
    s = Soup(1); n = 0
    for es in count.values():
        if len(es) > 1:
            continue
        a, b, k = es[0]; A, B = Vector((*v[a], z[a])), Vector((*v[b], z[b])); gap = 0.0
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            q = tree.find_nearest(A.lerp(B, t), 0.6)[0]
            if q is not None and abs(q.z - A.lerp(B, t).z) < 0.06:
                gap = max(gap, (q - A.lerp(B, t)).to_2d().length)
        if gap < 0.004:
            continue
        d = (B - A).normalized(); o = Vector((d.y, -d.x, 0)) * (gap + 0.05); e = d * 0.04; dz = Vector((0, 0, -0.012))
        s.add("Rough grass" if names[k] in ("Paving", "Path gravel") else names[k], [tuple(A), tuple(A - e + o + dz), tuple(B + e + o + dz), tuple(B)], ((0, 1, 2, 3),)); n += 2
    if n:
        s.flush(f"{name} lip")
    print("lip", n, "triangles")
    return n


def terrain(lot, holes=(), regions=(), lift=None, soft=None, base="Rough grass", step=4.0, name="Hillside", fine=None, near=None):
    """Replaces the plan's plain grass. regions: (material, outline, up) in order of importance: paths, paved bays, beds.
    soft(P, near) -> array of material names or None for the loose ground. lift(P) -> metres added (only where nobody can walk).
    It meets kerbs, pavements and the next block exactly: its rim is the plan's own outline."""
    for o in list(C.scene.objects):
        if o.name.startswith("Ground Wet grass"):
            bpy.data.objects.remove(o)
    rings = [np.asarray(lot, float)] + [np.asarray(h, float) for h in holes]
    pts, edges = [], []

    def ring(r, s):
        n0 = len(pts); r = [tuple(q) for q in r]
        for a, b in zip(r, r[1:] + r[:1]):
            L = math.dist(a, b); n = max(1, math.ceil(L / s - 0.01))
            pts.extend((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n))
        n1 = len(pts); edges.extend((i, i + 1 if i + 1 < n1 else n0) for i in range(n0, n1))
    ring(lot, 2.0)
    for h in holes:
        ring(h, 2.0)
    for m, o, u in regions:
        ring(o, 1.6)
    box_ = np.asarray(lot); lo, hi = box_.min(0), box_.max(0)
    rng = np.random.default_rng(5)
    g = []
    for s, a, b in ((1.7, 0.7, 7.0), (step * 0.66, 7.0, 22.0), (step, 22.0, 1e9)):          # finer by the road
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0], s), np.arange(lo[1], hi[1], s * 0.87))
        gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * s / 2
        P = np.stack([gx.ravel(), gy.ravel()], 1); P = P + rng.uniform(-0.16, 0.16, P.shape) * s
        P = P[within(P, lot)]
        for h in holes:
            P = P[~within(P, h)]
        d = far_from(P, ROADS); P = P[(d >= a) & (d < b)]
        g.append(P[~within(P, fine[0])] if fine else P)
    if fine:                                                       # rock wants smaller facets
        s = fine[1]; q = np.asarray(fine[0]); gx, gy = np.meshgrid(np.arange(q[:, 0].min(), q[:, 0].max(), s), np.arange(q[:, 1].min(), q[:, 1].max(), s * 0.87)); gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * s / 2
        P = np.stack([gx.ravel(), gy.ravel()], 1); P = P + rng.uniform(-0.22, 0.22, P.shape) * s; g.append(P[within(P, fine[0]) & within(P, lot)])
    if near is not None:                                            # small facets round these places, so that what lies there can have a frayed edge
        P = np.concatenate(g); s, r0, r1 = 0.75, near[1], near[2]; o = np.asarray(near[0], float); dist = lambda q: np.min(np.linalg.norm(q[:, None] - o[None], axis=2), 1)
        P = P[dist(P) > r1]; gx, gy = np.meshgrid(np.arange(-r1, r1 + s, s), np.arange(-r1, r1 + s, s * 0.87)); gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * s / 2; one = np.stack([gx.ravel(), gy.ravel()], 1)
        Q = np.concatenate([c + one for c in np.round(o / s) * s]); Q = Q[np.unique(np.round(Q / (s * 0.45)).astype(int), axis=0, return_index=True)[1]]; q = dist(Q); Q = Q[(q < r1) & ((q > r0) | (rng.random(len(Q)) < 0.3))]
        Q = Q + rng.uniform(-0.24, 0.24, Q.shape) * s; Q = Q[within(Q, lot)]
        for h in holes: Q = Q[~within(Q, h)]
        g = [P, Q]
    P = np.concatenate(g)
    d = far_from(P, rings + [np.asarray(o, float) for _, o, _ in regions]); P = P[d > 0.75]
    allp = [Vector(q) for q in pts] + [Vector(q) for q in P.tolist()]
    v, _, f, *_ = delaunay_2d_cdt(allp, edges, [], 0, 1e-4)
    v = np.array([tuple(q) for q in v]); f = np.array([q for q in f if len(q) == 3])
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    turn = np.cross(b - a, c - a) < 0; f[turn] = f[turn][:, ::-1]
    cen = v[f].mean(1); ok = within(cen, lot) & (np.abs(np.cross(b - a, c - a)) > 1e-5)
    for h in holes:
        ok &= ~within(cen, h)
    f, cen = f[ok], cen[ok]
    z = np.array([height(x, y) for x, y in v]) + G
    edge = far_from(v, rings + [np.asarray(o, float) for _, o, _ in regions])
    away = far_from(v, ROADS)
    rough = np.array([noise(x, y, 3.1) * 0.6 + noise(x, y, 1.3, 2) * 0.4 for x, y in v])
    z += rough * np.clip(edge / 3, 0, 1) * np.where(away > 9, 0.10, 0.045)
    if lift is not None:
        z += lift(v)
    names = np.full(len(f), base, object)
    if soft is not None:
        soft(cen, far_from(cen, ROADS), names)
    for m, o, u in reversed(regions):
        k = within(cen, o); names[k] = m
        if u:
            z[np.unique(f[k])] += u
    # true normals first, then cut into drawing cells, so that no seam shows
    co = np.column_stack([v, z]); t = co[f]; fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); vn = np.zeros_like(co)
    for i in range(3):
        np.add.at(vn, f[:, i], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
    cell = np.floor(cen / 16.0).astype(int); total, out = 0, []
    for m in sorted(set(names)):
        k = names == m; q = f[k]
        key = np.stack([q.ravel(), np.repeat(cell[k][:, 0], 3), np.repeat(cell[k][:, 1], 3)], 1)
        u, inv = np.unique(key, axis=0, return_inverse=True)
        e = bpy.data.meshes.new(name); e.from_pydata(co[u[:, 0]].tolist(), [], inv.reshape(-1, 3).tolist()); e.materials.append(M(m)); e.shade_smooth()
        c3 = co[q]; uv = c3[..., :2].copy()
        if m == "Headland rock":                                   # steep faces take the scan from the side
            nn = np.abs(np.cross(c3[:, 1] - c3[:, 0], c3[:, 2] - c3[:, 0])); steep = nn[:, 2] < 0.75 * np.linalg.norm(nn, axis=1); ax = np.where(nn[:, 0] > nn[:, 1], 1, 0)
            uv[steep] = np.stack([np.take_along_axis(c3[steep], ax[steep][:, None, None].repeat(3, 1), 2)[..., 0], c3[steep][..., 2]], 2)
        e.uv_layers.new(name="Tile").data.foreach_set("uv", (uv / MATS[m]["tile"]).astype(np.float32).ravel())
        if m == "Headland rock":
            e.set_sharp_from_angle(angle=math.radians(24))
        else:
            e.normals_split_custom_set_from_vertices(vn[u[:, 0]].tolist())
        o = put(e, f"{name} {m}"); o["own"] = True; total += len(q); out.append(o)
    total += lip(v, z, f, names, name)
    print("terrain", total, "triangles", {m: int((names == m).sum()) for m in sorted(set(names))}, flush=True)
    return out


def steps(s, path, w, m="Dressed stone", rise=0.16, side="Rubble wall"):
    """Stone steps wherever a path climbs too steeply to walk: treads lie level, a little out of the slope, so that feet meet them. path: closely spaced."""
    n, L = 0, [0.0]
    for a, b in zip(path, path[1:]):
        L.append(L[-1] + math.dist(a, b))
    zs = np.interp(np.arange(0, L[-1], 0.05), L, [height(x, y) for x, y in path]); xs = np.interp(np.arange(0, L[-1], 0.05), L, [p[0] for p in path]); ys = np.interp(np.arange(0, L[-1], 0.05), L, [p[1] for p in path])
    last, i0 = zs[0], 0
    up = 1 if zs[-1] > zs[0] else -1
    for i in range(1, len(zs)):
        if (zs[i] - last) * up >= rise:
            run = (i - i0) * 0.05
            if run < 0.16 / 0.13:
                a, b = (i0, i) if up > 0 else (i, i0); d = Vector((xs[b] - xs[a], ys[b] - ys[a])); l = max(d.length, 0.05); top = (zs[a] + zs[b]) / 2 + G + 0.03 + s.rng.uniform(-0.008, 0.008)
                with s.turn(xs[a], ys[a], 0, math.degrees(math.atan2(d.y, d.x)) - 90):
                    s.block(m, -w / 2, w / 2, -0.03, l + 0.10, top - rise - 0.42, top, 0.014, "blr")
                n += 1
            last, i0 = zs[i], i
    return n


# ---------------------------------------------------------------- walls and rails that climb with the ground
def climb(s, points, h=0.9, thick=0.42, m="Rubble wall", cap="Dressed stone", z=None, deep=0.6, over=0.05, ch=0.11, closed=False, rough=True):
    """A stone wall along a line. h may be a function of the distance walked. z(x, y): its foot. The coping is of separate stones."""
    foot = z or (lambda x, y: height(x, y) + G)
    p = list(points); L = [0.0]
    for a, b in zip(p, p[1:]):
        L.append(L[-1] + math.dist(a, b))
    H_ = h if callable(h) else (lambda t: h)
    tops = [(x, y, foot(x, y) + H_(t)) for (x, y), t in zip(p, L)]
    t = thick / 2
    hs = max(H_(q) for q in L)
    prof = [(t, -hs - deep), (t, 0.0), (-t, 0.0), (-t, -hs - deep)]
    s.run(m, tops, prof, closed=closed, keep=True, caps=not closed)
    k = t + over; s.run(cap, tops, [(k, -0.005), (k, ch * 0.72), (k - 0.05, ch), (-k + 0.05, ch), (-k, ch * 0.72), (-k, -0.005), (k, -0.005)], closed=closed, caps=not closed)
    return tops


def pier(s, x, y, z, w=0.62, h=1.35, m="Dam stone", cap="Dressed stone", ball=False, yaw=0):
    with s.turn(x, y, z, yaw):
        a = w / 2; s.box(m, -a, a, -a, a, -0.7, h, "tb")
        s.sweep(cap, [(-a, a), (-a, -a), (a, -a), (a, a)], [(0, h - 0.02), (0.07, h), (0.07, h + 0.10), (0.02, h + 0.15), (-a, h + 0.15 + w * 0.32)], closed=True, caps=False)
        s.sweep(cap, [(-a, a), (-a, -a), (a, -a), (a, a)], [(0.05, -0.3), (0.05, 0.26), (0.0, 0.30)], closed=True, caps=False)
        if ball:
            r = w * 0.26; z0 = h + 0.10 + w * 0.32
            s.lathe(cap, 0, 0, [(r * 0.55, z0 - 0.05), (r * 0.5, z0 + 0.05)] + [(r * math.sin(q), z0 + 0.05 + r - r * math.cos(q)) for q in np.linspace(0.5, math.pi - 0.02, 7)], 10)


def rail(s, points, h=1.05, step=2.4, m="Ironwork", z=None, bars=True, closed=False):
    """Iron railing along a line, light enough to run a long way: posts and two rails always, thin bars near by."""
    foot = z or (lambda x, y: height(x, y) + G)
    L = [0.0]; p = list(points) + ([points[0]] if closed else [])
    for a, b in zip(p, p[1:]):
        L.append(L[-1] + math.dist(a, b))
    n = max(1, round(L[-1] / step)); q = np.linspace(0, L[-1], n + 1); X, Y = np.interp(q, L, [a[0] for a in p]), np.interp(q, L, [a[1] for a in p])
    P = [(float(x), float(y), foot(float(x), float(y))) for x, y in zip(X, Y)]
    for (x, y, zz) in (P[:-1] if closed else P):
        s.box(m, x - 0.022, x + 0.022, y - 0.022, y + 0.022, zz - 0.15, zz + h, "tb")
        with s.near(60):
            s.lathe(m, x, y, [(0.016, zz + h - 0.01), (0.040, zz + h + 0.02), (0.044, zz + h + 0.05), (0.028, zz + h + 0.085), (0.0, zz + h + 0.10)], 6)
    for u, r in ((h - 0.05, 0.022), (0.14, 0.016)):
        s.run(m, [(a, b, c + u) for a, b, c in P], [(r, -r), (r, r), (-r, r), (-r, -r), (r, -r)], caps=False)
    if bars:
        with s.near(40):
            for a, b in zip(P, P[1:]):
                d = Vector(b) - Vector(a); k = max(1, round(d.length / 0.16))
                for i in range(1, k):
                    c = Vector(a) + d * i / k; r = 0.007
                    v = [(c.x + e, c.y + g, c.z + u) for u in (0.14, h - 0.05) for e, g in ((-r, -r), (r, -r), (r, r), (-r, r))]
                    s.add(m, v, [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)])


BEAM = [(0.0, 0.0), (0.028, 0.035), (0.075, 0.055), (0.075, 0.095), (0.028, 0.125), (0.018, 0.155), (0.028, 0.185), (0.075, 0.215), (0.075, 0.255), (0.028, 0.275), (0.0, 0.31)]


def barrier(s, points, side=1, step=2.6, z=None, ends=(True, True)):
    """A steel crash barrier. Its beam faces the right of the walk (side 1) or the left (-1). The ends dive into the ground."""
    foot = z or (lambda x, y: height(x, y) + G)
    p = line(points, step); P = [(x, y, foot(x, y)) for x, y in p]
    if side < 0:
        P = P[::-1]
    n = len(P); top = []
    for i, (x, y, zz) in enumerate(P):
        k = 1.0
        if ends[0] and i < 2: k = (0.0, 0.62)[i]
        if ends[1] and i > n - 3: k = min(k, (0.0, 0.62)[n - 1 - i])
        top.append((x, y, zz + 0.44 * k - 0.30 * (1 - k)))
    s.run("Steel", top, [(a + 0.075, b) for a, b in BEAM], caps=False); s.run("Steel", top, [(a + 0.072, b) for a, b in BEAM[::-1]], caps=False)
    o = lib.offsets([q[:2] for q in P])
    for i, (x, y, zz) in enumerate(P):
        if (ends[0] and i < 1) or (ends[1] and i > n - 2):
            continue
        a = math.degrees(math.atan2(-o[i].x, o[i].y)) + s.rng.uniform(-2, 2)
        with s.turn(x, y, zz, a):                              # local +y is the traffic side
            s.box("Steel", -0.045, 0.045, -0.075, 0.065, -0.4, 0.73, "b"); 
            with s.near(28):
                s.box("Steel", -0.018, 0.018, 0.10, 0.125, 0.575, 0.61, "k")
    return P


# ---------------------------------------------------------------- green
_book = {}


def _made(key, build):
    """One mesh for each material and reach, made once and then placed again."""
    if key not in _book:
        s = Soup(hash(key) % 1000 if not isinstance(key, tuple) else sum(map(ord, str(key))))
        build(s); objs = s.flush("Green"); _book[key] = []
        for o in objs:
            _book[key].append((o.data, o.get("reach", 0))); bpy.data.objects.remove(o)
    return _book[key]


def stand(key, build, x, y, z, yaw=0.0, k=1.0, lean=(0.0, 0.0), reach=None):
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(lean[0], 4, "X") @ Matrix.Rotation(lean[1], 4, "Y") @ Matrix.Rotation(yaw, 4, "Z") @ (Matrix.Scale(k, 4) if isinstance(k, (int, float)) else Matrix.Diagonal((*k, 1)))
    out = []
    for d, r in _made(key, build):
        o = put(d, "Green"); o.matrix_world = m; o["own"] = True
        if r or reach:
            o["reach"] = float(min(r or 1e9, reach or 1e9))
        out.append(o)
    return out


def _leafuv(cell):
    i = S.CELLS.index(cell); e = 0.003
    return (i % 4 / 4 + e, 1 - (i // 4 + 1) / 4 + e, (i % 4 + 1) / 4 - e, 1 - (i // 4) / 4 - e)


def leaf(s, cell, a, b, c, d):
    """A card of the street kit's leaf sheet; a, b its foot."""
    n = "Street leaves"
    if n not in MATS:
        S.M("leaf")
    u0, v0, u1, v1 = _leafuv(cell); s.add(n, (a, b, c, d), ((0, 1, 2, 3),), uv=((u0, v0), (u1, v0), (u1, v1), (u0, v1)))


GREEN = 170                              # beyond this only the dark heart of a tree is drawn


def _bark():
    S.M("rough_bark"); return "Street bark dark"


def fir_(seed):
    """12 m. Drooping boughs hung in whorls round a dark heart that keeps the night out."""
    def build(s):
        r = random.Random(seed); H = 12.0; tilt = (r.uniform(-0.1, 0.1), r.uniform(-0.1, 0.1))
        s.tube(_bark(), [(0, 0, -0.5), (0.02, 0, 0.3), (tilt[0], tilt[1], 5), (tilt[0], tilt[1], 11.4)], 0.13, 6)
        s.lathe(_bark(), 0, 0, [(0.30, -0.4), (0.2, 0.1), (0.14, 0.9)], 7)
        R = lambda z: 0.16 + (H - z) * (0.235 + 0.02 * (seed % 3))
        zs = [1.5]
        while zs[-1] < H - 1.0:
            zs.append(zs[-1] + 0.50 + 0.022 * (H - zs[-1]))
        heart = []                                                 # a ragged stack of cones
        n = 8
        for j in range(4):
            z0 = 1.7 + j * 2.45; heart += [(R(z0) * 0.27, z0), (R(z0 + 2.6) * 0.17, z0 + 2.5)]
        heart.append((0.03, H - 0.7)); v = []
        for j, (q, z) in enumerate(heart):
            for i in range(n):
                a = 2 * math.pi * (i + 0.5 * (j // 2 % 2)) / n; e = q * (r.uniform(1.15, 1.75) if (i + j // 2) % 2 and j % 2 == 0 else r.uniform(0.6, 0.95)); v.append((math.cos(a) * e + tilt[0] * z / 5, math.sin(a) * e + tilt[1] * z / 5, z + r.uniform(-0.25, 0.25)))
        s.add("Pine heart", v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(heart) - 1) for i in range(n)])
        with s.near(GREEN):
            a = r.uniform(0, 6)
            for z in zs:
                q = R(z); k = 9 if z < 6 else 7 if z < 9.5 else 5
                for i in range(k):
                    a += 2 * math.pi / k + r.uniform(-0.22, 0.22)
                    if r.random() < 0.07 and z < 5:
                        continue
                    L = q * r.uniform(0.82, 1.15); d = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-d.y, d.x, 0)); drop = (-0.42 if z < 8 else -0.12) + r.uniform(-0.12, 0.12)
                    p = Vector((tilt[0], tilt[1], z + 0.15)) + d * 0.05; e = (d + Vector((0, 0, drop))).normalized(); w = min(1.5, 0.55 + L * 0.42)
                    roll = r.choice((-1, 1)) * r.uniform(0.55, 1.05); b = (side * math.cos(roll) + Vector((0, 0, 1)) * math.sin(roll)).normalized() * w / 2
                    leaf(s, "pine" if r.random() < 0.7 else "pine2", p - b, p + b, p + b + e * L * 1.12, p - b + e * L * 1.12)
                    if i % 2 and L > 0.7:                          # a short bough over it, hanging the other way, fills the gap by the trunk
                        b2 = (side * math.cos(roll) - Vector((0, 0, 1)) * math.sin(roll)).normalized() * w * 0.42; q2 = p + Vector((0, 0, 0.22)); leaf(s, "pine", q2 - b2, q2 + b2, q2 + b2 + e * L * 0.72, q2 - b2 + e * L * 0.72)
            for i in range(3):
                b = Vector((math.cos(i * 1.05), math.sin(i * 1.05), 0)) * 0.40; p = Vector((tilt[0], tilt[1], H - 1.35)); leaf(s, "pine2", p - b, p + b, p + b + Vector((0, 0, 1.4)), p - b + Vector((0, 0, 1.4)))
    return build


def fir(x, y, h=10.0, seed=0, z=None, reach=None):
    r = random.Random(f"{x:.2f}{y:.2f}")
    return stand(("fir", seed % 5), fir_(seed % 5), x, y, (height(x, y) + G if z is None else z) - 0.05, r.uniform(0, 6.3), (h / 12 * r.uniform(0.92, 1.1),) * 2 + (h / 12,), (r.uniform(-0.03, 0.03), r.uniform(-0.03, 0.03)), reach)


def pine_(seed, bent):
    """A shore pine, 8 m: a bare leaning trunk and flat pads of needles, all swept one way (toward +x) if bent."""
    def build(s):
        r = random.Random(seed * 7 + 1); w = bent; bark = _bark(); H = 8.0
        p, d, pts = Vector((0, 0, -0.4)), Vector((0.10 + 0.35 * w, r.uniform(-0.1, 0.1), 1)).normalized(), []
        for i in range(8):
            pts.append(p.copy()); d = (d + Vector((0.16 * w + r.gauss(0, 0.10), r.gauss(0, 0.10), 0.02))).normalized(); p = p + d * (H * 0.98 / 7)
        rs = [0.30, 0.22, 0.19, 0.17, 0.14, 0.11, 0.08, 0.04]
        v, f = S._limb(pts, rs, 8, False); s.add(bark, v, f)
        def pad(c, q):
            """One cloud of needles: a dark lens and cards standing out of it."""
            n = 7; tw = r.uniform(0, 1); lens = [(math.cos(2 * math.pi * (i + tw) / n) * q * r.uniform(0.45, 0.68), math.sin(2 * math.pi * (i + tw) / n) * q * r.uniform(0.45, 0.68), r.uniform(-0.06, 0.06) * q) for i in range(n)]
            vv = [(0, 0, 0.26 * q)] + lens + [(0, 0, -0.10 * q)]
            s.add("Pine heart", [tuple(c + Vector(t)) for t in vv], [(0, 1 + i, 1 + (i + 1) % n, -1) for i in range(n)] + [(n + 1, 1 + (i + 1) % n, 1 + i, -1) for i in range(n)])
            with s.near(GREEN):
                k = max(9, int(11 * q))
                for i in range(k):
                    a = 2.39996 * i + r.uniform(-0.3, 0.3); e = Vector((math.cos(a) + 0.35 * w, math.sin(a), r.uniform(0.10, 0.75))).normalized(); o = Vector((math.cos(a), math.sin(a), 0)) * q * r.uniform(0.05, 0.42) + Vector((0, 0, r.uniform(-0.05, 0.16) * q)); L = r.uniform(0.62, 0.95) * min(q, 1.5)
                    b = e.cross(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 0.6)))).normalized() * L * 0.46
                    leaf(s, "pine" if r.random() < 0.8 else "pine2", c + o - b, c + o + b, c + o + b + e * L, c + o - b + e * L)
        a = r.uniform(0, 6)
        for i in range(3, 8):
            for j in range(2 if i < 7 else 1):
                a += 2.4 + r.uniform(-0.4, 0.4); q0 = pts[i]; d = Vector((math.cos(a) + 0.9 * w, math.sin(a) * (1 - 0.3 * w), 0.30)).normalized(); L = (2.6 - 0.28 * (i - 3)) * r.uniform(0.75, 1.15) * (1 if i < 7 else 0.3)
                mid = q0 + d * L * 0.55 + Vector((0, 0, r.uniform(-0.15, 0.1))); end = q0 + d * L + Vector((0, 0, 0.25))
                v, f = S._limb([q0, mid, end], [rs[i] * 0.55, rs[i] * 0.38, 0.03], 5, False); s.add(bark, v, f)
                pad(end, r.uniform(1.15, 1.65) * (1 - 0.05 * (i - 3)))
                if r.random() < 0.55:
                    pad(mid + Vector((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), 0.28)), r.uniform(0.8, 1.1))
    return build


def pine(x, y, h=8.0, seed=0, bent=0.0, wind=0.0, z=None, reach=None):
    """wind: the way it is blown, radians from +x."""
    r = random.Random(f"{x:.2f}{y:.2f}")
    return stand(("pine", seed % 4, bent), pine_(seed % 4, bent), x, y, (height(x, y) + G if z is None else z) - 0.05, wind + r.uniform(-0.35, 0.35) if bent else r.uniform(0, 6.3), h / 8 * r.uniform(0.95, 1.05), reach=reach)


def clump(x, y, kind="bracken", k=1.0, z=None, reach=90, seed=None):
    """Crossed cards low to the ground: bracken, gorse, long (tussocks), reeds."""
    r = random.Random(f"{x:.2f}{y:.2f}"); n = r.randrange(4)
    size = dict(bracken=(1.7, 0.85), gorse=(2.3, 1.35), long=(1.35, 0.68), reeds=(1.5, 0.95), turf=(1.25, 0.24))[kind]
    def build(s):
        q = random.Random(n)
        if kind in ("long", "turf"):                                 # a tussock: blades leaning out from the middle all round, so that from above it is grass too and not crossed cards
            m, w, h = (8, 0.90, 0.72) if kind == "long" else (6, 0.74, 0.36)
            for i in range(m):
                a = 2 * math.pi * i / m * (1 if i % 2 else 2.4) + q.uniform(-0.35, 0.35); out = Vector((math.cos(a), math.sin(a), 0)); b = Vector((-out.y, out.x, 0)) * w / 2 * q.uniform(0.7, 1.15)
                t = q.uniform(0.0, 0.25) if i % 2 == 0 else q.uniform(0.4, 0.8)          # every other one nearly upright
                u = (out * math.sin(t) + Vector((0, 0, math.cos(t)))) * h * q.uniform(0.75, 1.15); o = out * q.uniform(-0.05, 0.05) - Vector((0, 0, 0.10 if kind == "long" else 0.07))
                s.picture("long", o - b, o + b, o + b + u, o - b + u, "Hill cards")
            return
        for i in range(3 if kind != "gorse" else 4):
            a = math.pi * i / (3 if kind != "gorse" else 4) + q.uniform(-0.2, 0.2); b = Vector((math.cos(a), math.sin(a), 0)) * size[0] / 2; o = Vector((-b.y, b.x, 0)) * q.uniform(-0.35, 0.35); u = Vector((q.uniform(-0.15, 0.15), q.uniform(-0.15, 0.15), size[1] * q.uniform(0.85, 1.1)))
            c = "long" if kind == "turf" else kind if kind != "bracken" or q.random() < 0.5 else "bracken2"
            s.picture(c, o - b, o + b, o + b + u, o - b + u, "Hill cards")
    return stand(("clump", kind, n), build, x, y, (height(x, y) + G if z is None else z) - 0.06, r.uniform(0, 6.3), k * r.uniform(0.8, 1.2), reach=reach)


def wood(s, points, h=11.0, m="Hill cards"):
    """A far row of trees along a line: a picture of our own firs, seen from the right of the walk."""
    L = 0.0
    for i, (a, b) in enumerate(zip(points, points[1:])):
        d = math.dist(a, b); w = h * 2.0; e = L / w; c = "wood" if int(e) % 2 == 0 else "wood2"; u0, v0, u1, v1 = CELL[c]; f0 = e % 1; f1 = min(1.0, f0 + d / w)
        za, zb = height(*a) - 0.7, height(*b) - 0.7
        q = [(*b, zb), (*a, za), (*a, za + h), (*b, zb + h)]           # seen from the right of the walk
        uv = [(u0 + (u1 - u0) * f, v) for f, v in ((f1, v0 + 0.002), (f0, v0 + 0.002), (f0, v1 - 0.002), (f1, v1 - 0.002))]
        s.add(m, [q[1], q[0], q[3], q[2]], ((0, 1, 2, 3),), uv=[uv[1], uv[0], uv[3], uv[2]])
        L += d


# ---------------------------------------------------------------- rock
_rocks = {}


def rock(i, x, y, z, size=2.0, yaw=0.0, tilt=(0.0, 0.0), faces=420, reach=None, flat=1.0):
    """One of six scanned boulders, cut down to so many triangles. size: its longest side in metres."""
    key = (i % 6, faces)
    if key not in _rocks:
        name = f"rock_moss_set_01_rock0{i % 6 + 1}"; src = lib.kit("rock_moss_set_01")[name]
        o = put(src.data.copy(), "Rock"); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = src.matrix_basis.to_quaternion(); o.scale = src.scale
        q = o.modifiers.new("Less", "DECIMATE"); q.ratio = faces / len(src.data.polygons); C.view_layer.update()
        d = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get())); d.transform(o.matrix_world); bpy.data.objects.remove(o)
        co = np.array([v.co for v in d.vertices]); lo, hi = co.min(0), co.max(0); d.transform(Matrix.Scale(1 / max(hi - lo), 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
        d.materials.clear(); d.materials.append(M("Cliff stone")); d.uv_layers[0].name = "Tile"
        k = np.empty(len(d.loops) * 2, np.float32); d.uv_layers[0].data.foreach_get("uv", k); k = k.reshape(-1, 2); print("rock uv", key, k.min(0), k.max(0))
        for q in d.polygons:                                       # back into the picture: the scan's own repeats
            i = list(q.loop_indices); k[i] -= np.floor(k[i].mean(0))
        d.uv_layers[0].data.foreach_set("uv", k.ravel())
        d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(50)); d.name = f"Rock {key}"
        _rocks[key] = d
    o = put(_rocks[key], "Rock"); o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt[0], 4, "X") @ Matrix.Rotation(tilt[1], 4, "Y") @ Matrix.Diagonal((size, size, size * flat, 1))
    o["own"] = True
    if reach:
        o["reach"] = float(reach)
    return o


# ---------------------------------------------------------------- lamps, signs, sundries
def lantern(x, y, yaw=0.0, z=None, watts=1.0):
    """An old iron lantern of the street's, off the plan: on a path, a terrace, a dam."""
    z = height(x, y) + G if z is None else z
    with CT.at(x, y, z, yaw):
        q = S.lamp("old")
    for o in q:
        o["reach"] = 160.0
    CT.lamp_light("old", x, y, z, yaw); meta["lamps"].append(dict(at=[x, y, z], yaw=yaw, kind="old"))
    works(q)


def sign(s, cell, x, y, yaw, w=0.6, h=0.6, up=1.7, z=None, posts=1):
    """A steel plate on one post or two. up: the height of its middle."""
    z = height(x, y) + G if z is None else z
    with s.turn(x, y, z, yaw):
        for a in ((0,) if posts == 1 else (-w * 0.38, w * 0.38)):
            s.tube("Steel", [(a, 0.03, -0.3), (a, 0.03, up + h / 2 + 0.03)], 0.028, 6)
        a, b, c = w / 2, up - h / 2, up + h / 2
        s.picture(cell, (-a, -0.012, b), (a, -0.012, b), (a, -0.012, c), (-a, -0.012, c)); s.box("Steel", -a, a, -0.011, 0.004, b, c, "f")


def table(objects):
    """Triangles by reach, for the budget."""
    r = {}
    for o in C.scene.objects:
        if o.type in ("MESH", "CURVE", "FONT") and not o.name.startswith("Backdrop"):
            k = int(o.get("reach", 0)); d = o.data
            n = sum(len(p.vertices) - 2 for p in d.polygons) if o.type == "MESH" and not o.modifiers else 60
            r[k] = r.get(k, 0) + n
    return r


def swap(**names):
    """One material for another, all through the block: fewer to load."""
    names = {k.replace("_", " "): v for k, v in names.items()}
    for d in {o.data for o in C.scene.objects if o.type == "MESH" and not o.name.startswith("Backdrop")}:
        for i, m in enumerate(d.materials):
            if m and m.name in names:
                d.materials[i] = bpy.data.materials[_name(names[m.name])]
    for k in names:
        MATS.pop(k, None)


def report():
    for o in C.scene.objects:                                      # the road's ironwork is flat and small: nobody sees it from far off
        if o.type == "MESH" and not o.get("reach"):
            if o.name.startswith(("Street drain", "Street cover", "Street plate")):
                o["reach"] = 40.0
            elif o.name.startswith(("Street bench", "Street bin", "Path steps", "Rock")):
                o["reach"] = 110.0
            elif o.name.startswith(("Street wall Ironwork", "Terrace Ironwork", "Valve tower Ironwork", "Lodge Ironwork")):
                o["reach"] = 130.0
            elif o.name.startswith("Green") and o.data.materials[0].name == "Street bark dark":
                o["reach"] = 130.0
    if os.environ.get("DAY"):                                      # to look at shapes only
        light("sun", (0, 0, 100), (1, 0.95, 0.88), float(os.environ["DAY"]), "night", 0.03, aim=(60, 90, 20), name="Look")
    print("MATERIALS", sorted(m.name for m in bpy.data.materials if m.users), flush=True)
    r = table(None); print("BUDGET no reach", r.get(0, 0), "in all", sum(r.values()), "by reach", dict(sorted(r.items())), "materials", len(MATS), flush=True)
    by = {}
    for o in C.scene.objects:
        if o.type == "MESH" and not o.name.startswith("Backdrop"):
            k = o.name.split(".")[0] + ("" if o.get("reach") else " *"); by[k] = by.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print("BIGGEST", sorted(by.items(), key=lambda q: -q[1])[:14], "\nBIGGEST ALWAYS", sorted(((k, v) for k, v in by.items() if k[-1] == "*"), key=lambda q: -q[1])[:34], flush=True)
