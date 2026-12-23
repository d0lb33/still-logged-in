"""Writes the animals for the engine: packs/city/life/{cat,gull}.beast and the cat's coats.
  Blender -b --factory-startup -P life/pack.py -- cat|gull|all
A .beast: 'BEST', length of the JSON, the JSON (bones, weights of detail), then points of 32 bytes and triangles of 3 x uint32. Read by Engine/Life.swift."""
import sys, json, struct, math
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np, bpy
from shape import *
OUT = HERE.parent / "packs/city/life"; OUT.mkdir(parents=True, exist_ok=True); STEP = 1 / 16000
SKIN, EYE, WHISKER, FEATHER, FOLDED, HORN, LOCK = 0, 1, 2, 3, 4, 5, 6           # what a point belongs to: mirrors Life.metal


def octa(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); e = n[:, :2].copy(); m = n[:, 2] < 0
    e[m] = (1 - np.abs(n[m][:, 1::-1])) * np.where(n[m][:, :2] >= 0, 1, -1); return e


def unocta(e): n = np.stack([e[:, 0], e[:, 1], 1 - np.abs(e).sum(1)], 1); m = n[:, 2] < 0; n[m, :2] = (1 - np.abs(n[m][:, 1::-1])) * np.where(n[m][:, :2] >= 0, 1, -1); return n / np.linalg.norm(n, axis=1, keepdims=True)


def points(p, n, lie, c, hair, uv, b, w, open_, mat):
    N = len(p); d = np.zeros(N, np.dtype([("p", "<i2", 3), ("n", "<i2", 2), ("l", "i1", 2), ("c", "u1", 4), ("uv", "<u2", 2), ("b", "u1", 4), ("w", "u1", 4), ("o", "u1"), ("m", "u1"), ("x", "<u2")])); assert d.dtype.itemsize == 32
    d["p"] = np.round(p / STEP); d["n"] = np.round(octa(n) * 32767); d["l"] = np.round(octa(lie) * 127); d["c"][:, :3] = np.round(np.sqrt(np.clip(c, 0, 1)) * 255); d["c"][:, 3] = np.round(np.clip(hair / 0.02, 0, 1) * 255)
    d["uv"] = np.round(np.clip(uv, 0, 1) * 65535); d["b"] = b; d["w"] = w; d["o"] = np.round(np.clip(open_, 0, 1) * 255); d["m"] = mat; return d


def tris(q): q = np.asarray(q); t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if q.shape[1] == 4 else q; return t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]


def fix(d, n, o):
    """How far a point goes in another pose (its own space at rest), its normal and its share of sky there: 12 bytes, after the triangles, pose by pose."""
    e = np.zeros(len(d), np.dtype([("d", "<i2", 3), ("n", "<i2", 2), ("o", "u1"), ("x", "u1")])); e["d"] = np.round(np.clip(d, -2, 2) / STEP); e["n"] = np.round(octa(n) * 32767); e["o"] = np.round(np.clip(o, 0, 1) * 255); return e


def write(name, S, levels, more={}, fixes=None):
    """levels: [{part: [(points, triangles) ...]}]: the parts of each level of detail."""
    P, I, np_, ni, L = [], [], 0, 0, []
    for lv in levels:
        o = {}
        for part, list_ in lv.items():
            first, base = ni, np_
            for d, t, *z in list_:
                if fixes is not None: [fixes[k].append(z[0][k] if z else fix(np.zeros((len(d), 3)), unocta(d["n"] / 32767), d["o"] / 255)) for k in range(len(fixes))]
                P.append(d); I.append(t.astype(np.uint32) + np_); np_ += len(d); ni += len(t) * 3
            o[part] = [first, ni - first]
        L.append(o)
    j = json.dumps(dict(bones=S.names, parent=S.parent, at=[[round(float(x), 5) for x in a] for a in S.at], levels=L, points=np_, indices=ni, **more)).encode(); j += b" " * (-len(j) % 4)
    (OUT / f"{name}.beast").write_bytes(b"BEST" + struct.pack("<I", len(j)) + j + np.concatenate(P).tobytes() + np.concatenate(I).tobytes() + b"".join(np.concatenate(k).tobytes() for k in fixes or [])); print("WROTE", name, np_, "points", [{k: v[1] // 3 for k, v in o.items()} for o in L], round((OUT / f"{name}.beast").stat().st_size / 1e6, 2), "MB")


def fewer(v, q, ratio, keep):
    """Blender's own collapse; keep: 0...1 for each point, how much it should be spared."""
    m = bpy.data.meshes.new("d"); m.from_pydata(v.tolist(), [], q.tolist()); o = bpy.data.objects.new("d", m); bpy.context.collection.objects.link(o); g = o.vertex_groups.new(name="k"); k = np.round(keep * 10).astype(int)
    for i in range(11): g.add(np.nonzero(k == i)[0].tolist(), i / 10, "REPLACE")
    d = o.modifiers.new("d", "DECIMATE"); d.ratio = ratio; d.use_collapse_triangulate = True; d.vertex_group = "k"; d.invert_vertex_group = True; d.vertex_group_factor = 2.2
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; V = np.array([x.co for x in e.vertices]); T = np.array([list(p.vertices) for p in e.polygons]); bpy.data.objects.remove(o); return V, T


def unwrap(v, t):
    m = bpy.data.meshes.new("u"); m.from_pydata(v.tolist(), [], t.tolist()); o = bpy.data.objects.new("u", m); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.004, area_weight=0.3, scale_to_bounds=False); bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(m.loops) * 2); m.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); lv = np.array([l.vertex_index for l in m.loops]); T = np.array([list(p.loop_indices) for p in m.polygons]); bpy.data.objects.remove(o)
    key = np.concatenate([lv[:, None], np.round(uv * 65535).astype(int)], 1); u, inv_ = np.unique(key, axis=0, return_inverse=True); return u[:, 0], u[:, 1:] / 65535, inv_.reshape(-1)[T]


def sheet(v, uv, t, side):
    """Where on the animal every dot of the sheet lies."""
    P = np.zeros((side, side, 3)); on = np.zeros((side, side), bool); U = uv * side - 0.5
    for a, b, c in t:
        A, B, C = U[a], U[b], U[c]; lo = np.maximum(np.floor(np.minimum(np.minimum(A, B), C) - 1), 0).astype(int); hi = np.minimum(np.ceil(np.maximum(np.maximum(A, B), C) + 1), side - 1).astype(int); den = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
        if abs(den) < 1e-9: continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); u = ((x - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (y - A[1])) / den; w = ((B[0] - A[0]) * (y - A[1]) - (x - A[0]) * (B[1] - A[1])) / den; m = (u > -0.08) & (w > -0.08) & (u + w < 1.08)
        P[y[m], x[m]] = v[a] + u[m][:, None] * (v[b] - v[a]) + w[m][:, None] * (v[c] - v[a]); on[y[m], x[m]] = True
    return P, on


def spread(img, on, n=6):
    for _ in range(n):
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            s, o = np.roll(img, d, (0, 1)), np.roll(on, d, (0, 1)); m = o & ~on; img[m] = s[m]; on = on | m
    return img


def png(path, a):
    h, w = a.shape[:2]; i = bpy.data.images.new(path.name, w, h, alpha=True); i.alpha_mode = "CHANNEL_PACKED"; i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set((a.astype(np.float32) / 255).ravel()); i.filepath_raw = str(path); i.file_format = "PNG"; i.save(); bpy.data.images.remove(i)


def cat():
    import cat as K
    S = K.S; f, v, q = K.skin(); print("skin", len(v)); y, z = v[:, 1], v[:, 2]
    head = np.clip(step(-0.150, -0.185, y) * step(0.235, 0.245, z), 0, 1); feet = step(0.035, 0.02, z); eyes = np.minimum(*[np.linalg.norm(v - K.E * (s, 1, 1), axis=1) for s in (1, -1)]); keep = np.clip(0.25 + 0.35 * head + 0.3 * feet + 0.4 * step(0.022, 0.012, eyes) * head, 0, 1)
    levels, side = [], 1024; R = K.poses(str(HERE.parents[1] / "tool/poses")); KEYS = ("sit", "crouch")
    for k, ratio in enumerate((0.085, 0.026, 0.008)):
        V, T = fewer(v, q, ratio, keep); V -= f.normal(V) * f.at(V)[:, None]
        if k == 0: src, uv, T = unwrap(V, T); V = V[src]; first = (V, uv)
        else:
            from mathutils.kdtree import KDTree                      # the lighter ones borrow their places on the sheet; close enough from three metres on, and no seam is seen from there
            src, uv, T = unwrap(V, T); V = V[src]
        n = f.normal(V); c, hair = K.coat(V, n); W = K.flesh(V); b, w = four(W); lie = K.lie(V, n); o = f.open(V, n)
        Z = [K.settle(f, V, n, T, b, w, R, p) for p in KEYS]; print("level", k, "points", len(V), "moved, mm:", [(p, round(float(np.linalg.norm(z[0], axis=1).mean() * 1000), 1), round(float(np.linalg.norm(z[0], axis=1).max() * 1000), 1)) for p, z in zip(KEYS, Z)])
        parts = {"skin": [(points(V, n, lie, c, hair, uv, b, w, o, SKIN), T, [fix(z[0], z[1], z[2]) for z in Z])]}
        if k == 0:
            pick, bw_, root, rn, path, L, ruv = K.locks(f, V, n, T, uv); m = len(root); qs = (root[:, None] + path).reshape(-1, 3); tan = np.gradient(path, axis=1).reshape(-1, 3); tan /= np.linalg.norm(tan, axis=1, keepdims=True); near = T[pick, bw_.argmax(1)]; two = np.repeat(np.arange(m * 5), 2); who = two // 5
            d = points(qs[two], rn[who], tan[two], np.full((m * 10, 3), 0.5), np.random.default_rng(3).uniform(0.0036, 0.0078, m)[who], ruv[who], b[near][who], w[near][who], o[near][who], LOCK); d["x"] = np.tile([0, 1], m * 5) | (np.tile(np.repeat(np.arange(5) * 31, 2), m) << 1) | (np.round(np.clip(L / 0.03, 0, 1) * 255).astype(int)[who] << 8)
            Zl = []
            for z in Z:
                turn = np.stack([between(rn[i], z[1][near[i]]) for i in range(m)]); moved = np.stack([rot(turn[i], path[i]) for i in range(m)]); Zl.append(fix(((moved - path) + z[0][near][:, None]).reshape(-1, 3)[two], z[1][near][who], z[2][near][who]))
            j = np.arange(m * 5).reshape(m, 5)[:, :-1].ravel() * 2; parts["locks"] = [(d, np.concatenate([np.stack([j, j + 1, j + 3], 1), np.stack([j, j + 3, j + 2], 1)]), Zl)]
        if k == 0:
            P, on = sheet(V, uv, T, side); area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1).sum() / 2; a, b_, c_ = uv[T[:, 0]], uv[T[:, 1]], uv[T[:, 2]]; ua = np.abs((b_ - a)[:, 0] * (c_ - a)[:, 1] - (b_ - a)[:, 1] * (c_ - a)[:, 0]).sum() / 2; metre = math.sqrt(area / ua); print("sheet: one side is", round(metre, 3), "m; used", round(ua, 2))
            Q = P[on]; N = f.normal(Q)
            for kind in ("tabby", "ginger"):
                col, h = K.coat(Q, N, kind); img = np.zeros((side, side, 4)); img[on] = np.concatenate([np.sqrt(np.clip(col, 0, 1)) * 255, np.clip(h / 0.02, 0, 1)[:, None] * 255], 1); png(OUT / f"coat-{kind}.png", np.round(spread(img, on.copy())))
        E = []
        for s, bone in ((1, "eye.l"), (-1, "eye.r")):
            at = K.E * (s, 1, 1); nr, ns = ((9, 20), (6, 12), (3, 8))[k]; d, qq = [], []
            for i in range(nr):
                t = (math.pi / 2) * 1.05 * i / (nr - 1)
                for j in range(ns): a = 2 * math.pi * j / ns; d.append((math.sin(t) * math.cos(a), -math.cos(t), math.sin(t) * math.sin(a)))
                if i: qq += [[(i - 1) * ns + j, (i - 1) * ns + (j + 1) % ns, i * ns + (j + 1) % ns, i * ns + j] for j in range(ns)]
            d = np.array(d); look = quat((0, 0, 1), s * 0.14); flat = d; d = rot(look, d); p = at + d * K.ER; bw = np.zeros((len(d), 4), np.uint8); bb = bw.copy(); bb[:, 0] = S[bone]; bw[:, 0] = 255
            c = np.tile(K.srgb("a9a13c"), (len(d), 1)); E.append((points(p, d, d, c, np.zeros(len(d)), flat[:, [0, 2]] * 0.5 + 0.5, bb, bw, np.ones(len(d)), EYE), tris(qq)[:, ::-1] if False else tris(qq)))
        parts["eyes"] = E
        if k == 0:
            rng = np.random.default_rng(4); H = []
            def hair_(a, d, L, sag, bone, r):
                n = 9; t = np.linspace(0, 1, n)[:, None]; d = np.array(d, float) / np.linalg.norm(d); p = np.array(a) + d * L * t + np.array([0, 0.25 * sag, -sag]) * t * t; g = np.gradient(p, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); p2, g2 = np.repeat(p, 2, 0), np.repeat(g, 2, 0); u = np.stack([np.tile([0., 1.], n), np.repeat(t[:, 0], 2)], 1); bb = np.zeros((n * 2, 4), np.uint8); bb[:, 0] = S[bone]; bw = np.zeros((n * 2, 4), np.uint8); bw[:, 0] = 255
                H.append((points(p2, g2, g2, np.tile(K.srgb("a9a49a") * 0.8, (n * 2, 1)), np.full(n * 2, r), u, bb, bw, np.ones(n * 2), WHISKER), tris([[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n - 1)])))
            for s in (1, -1):
                for row in range(3):
                    for i in range(4): a = np.array([s * (0.0105 + 0.0019 * i), -0.2415 + 0.0034 * i, 0.2640 - 0.0026 * row]); a = a - f.normal(a[None])[0] * f.at(a[None])[0]; hair_(a, (s, -0.30 + 0.22 * i + rng.uniform(-.06, .06), 0.22 - 0.22 * row + rng.uniform(-.06, .06)), rng.uniform(0.045, 0.066) * (1 - 0.1 * abs(row - 1)), rng.uniform(0.004, 0.012), "head", 0.00013)
                for i in range(3): hair_((s * 0.0165, -0.2235, 0.2955), (s * (0.35 + 0.2 * i), -0.5, 1), 0.024 + 0.004 * i, -0.002, "head", 0.00011)
                for i in range(34): u_ = rng.uniform(0, 1); a = np.array([s * (0.0145 + 0.0085 * u_ + rng.uniform(-.001, .001)), -0.1915 + 0.002 * u_, 0.3015 + 0.017 * u_ * rng.uniform(0.3, 1)]); hair_(a, (s * rng.uniform(0.2, 1.1), -0.50 + rng.uniform(-.2, .2), rng.uniform(0.35, 1.1)), rng.uniform(0.008, 0.017), 0.001, f"ear.{'l' if s > 0 else 'r'}", 0.00010)
            parts["whiskers"] = H
        levels.append(parts)
    write("cat", S, levels, dict(sheet=round(metre, 4), eye=[float(x) for x in K.E], round=K.ER, poses=list(KEYS), head=K.HEAD), fixes=[[] for _ in KEYS])


def gull():
    import gull as G; S = G.S; levels = []
    for k, fine in enumerate((1.5, 2.8)):
        g = G.build(fine); feather = np.zeros(len(g["v"]), bool); feather[np.abs(g["uv"]).sum(1) > 0] = True; parts = {}
        mat = np.full(len(g["v"]), SKIN); mat[feather] = FEATHER; hard = np.isclose(g["c"], G.BILL, atol=0.02).all(1) | np.isclose(g["c"], G.LEG, atol=0.02).all(1) | np.isclose(g["c"], G.RED, atol=0.01).all(1); mat[hard] = HORN
        for kind in (1, 3): mat[np.unique(g["q"][g["kind"] == kind])] = {1: FOLDED, 3: EYE}[kind]
        uv = g["uv"] * (4, 2) + (0.5, 0); uv[mat == EYE] = 0.5; lie = np.tile([0, 1.0, -0.2], (len(mat), 1))
        d = points(g["v"], g["n"], lie, g["c"], np.zeros(len(mat)), uv, g["b"], g["w"], g["o"], mat)
        for part, kinds in (("always", (0, 3)), ("shut", (1,)), ("spread", (2,))):
            q = g["q"][np.isin(g["kind"], kinds)]; used, i = np.unique(q, return_inverse=True); parts[part] = [(d[used], tris(i.reshape(q.shape)))]
        levels.append(parts)
    write("gull", S, levels)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); what = sys.argv[-1]
    if what in ("gull", "all"): gull()
    if what in ("cat", "all"): cat()
