"""Does everything stand where it could stand? Looks through a modelled room or city block for
  through   a thing that goes more than 1 cm through a wall, floor, ceiling, or another thing
  floats    a thing that touches nothing that leads to the building
  off wall  something on the floor, flat side 5 to 150 cm from the wall it seems to belong against
  Blender -b build/ROOM/scene.blend -P tools/stands.py          (tools/stands.sh does all of them)
Writes build/stands/NAME.json. What has been looked at and is right is in tools/stands.json with the reason; anything else is news, and fails."""
import json, math, sys, time
from collections import defaultdict
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = Path(__file__).resolve().parents[1]; C = bpy.context; t0 = time.time()
src = Path(bpy.data.filepath).parent; CITY = src.parent.name == "city"; NAME = ("city/" if CITY else "") + src.name
S = 0.05 if CITY else 0.018                                      # how near counts as touching
STUFF = ("light", "mote", "beam", "dust", "glow", "rain", "shaft", "sky", "backdrop", "behind")
C.view_layer.update(); deps = C.evaluated_depsgraph_get()


def root(o):
    while o.parent: o = o.parent
    return o


tris, who, names, roots, kinds = [], [], [], [], []
index = {}
for o in C.scene.objects:
    if o.type != "MESH" or not len(o.data.polygons): continue
    d = o.evaluated_get(deps).to_mesh(); d.calc_loop_triangles(); n = len(d.loop_triangles)
    v = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", v); t = np.empty(n * 3, np.int32); d.loop_triangles.foreach_get("vertices", t)
    m = np.array(o.matrix_world, np.float64); v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; q = v[t].reshape(-1, 3, 3)
    if np.linalg.det(m[:3, :3]) < 0: q = q[:, ::-1]
    o.evaluated_get(deps).to_mesh_clear(); r = root(o); solid = r is not o                        # stands on an empty: a scan or a group, one thing by itself
    if CITY and not solid and n > 3000: pass
    index[o.name] = len(names); names.append(o.name); roots.append(r.name if solid else o.name); kinds.append(solid); tris.append(q); who.append(np.full(len(q), len(names) - 1))
T, W = np.concatenate(tris), np.concatenate(who); lo, hi = np.array([q.min((0, 1)) for q in tris]), np.array([q.max((0, 1)) for q in tris]); size = hi - lo
area = np.array([np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum() / 2 for q in tris]); big = np.sort(size, 1)
base = np.array([n.split(".")[0] for n in names]); MAT = [((o.data.materials[0].name if o.data.materials and o.data.materials[0] else "")) for o in (C.scene.objects[n] for n in names)]
flatly = np.array([(np.abs(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])).max(1).sum() / max(1e-9, np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum())) for q in tris])
shell = np.array([not k for k in kinds]) & (((big[:, 1] > 1.9) & (big[:, 2] > 2.4) & (flatly > 0.85)) | (big[:, 2] > (30 if CITY else 1e9)))
# ---- what touches what
def dots(q, k, s):
    e, d = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; L = np.sqrt(np.maximum(np.maximum((e * e).sum(1), (d * d).sum(1)), ((e - d) ** 2).sum(1))); n = np.minimum(np.ceil(L / s).astype(int) + 1, 700)
    for m in np.unique(n):
        i = np.nonzero(n == m)[0]; a, b = np.meshgrid(np.arange(m + 1), np.arange(m + 1), indexing="ij"); u = (a + b) <= m; g = np.stack([a[u], b[u]], 1).astype(np.float32) / m
        for c in range(0, len(i), max(1, 4_000_000 // len(g))):
            j = i[c:c + max(1, 4_000_000 // len(g))]; yield (q[j, None, 0] + e[j, None] * g[None, :, :1] + d[j, None] * g[None, :, 1:]).reshape(-1, 3), np.repeat(k[j], len(g))


par = list(range(len(names)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
def union(a, b): par[find(a)] = find(b)
org = lo.min(0) - 1; D = np.ceil((hi.max(0) + 1 - org) / S).astype(np.int64); keep = []
for p, k in dots(T, W, S * 0.7):
    c = np.floor((p - org) / S).astype(np.int64); key = (c[:, 2] * D[1] + c[:, 1]) * D[0] + c[:, 0]; keep.append(np.unique(key * len(names) + k))
keep = np.unique(np.concatenate(keep)); cell, obj = keep // len(names), (keep % len(names)).astype(int); pairs = set()
def link(ca, oa, cb, ob):
    i = np.searchsorted(ca, cb); ok = i < len(ca); ok[ok] = ca[i[ok]] == cb[ok]; x, y = oa[i[ok]], ob[ok]; k = x != y; pairs.update(map(int, np.unique(np.minimum(x[k], y[k]).astype(np.int64) * len(names) + np.maximum(x[k], y[k]))))
first = np.r_[True, cell[1:] != cell[:-1]]; uc, uo = cell[first], obj[first]; last = np.r_[cell[1:] != cell[:-1], True]; vc, vo = cell[last], obj[last]
same = np.nonzero(cell[1:] == cell[:-1])[0]; k = obj[same] != obj[same + 1]; pairs.update(map(int, np.unique(np.minimum(obj[same], obj[same + 1])[k].astype(np.int64) * len(names) + np.maximum(obj[same], obj[same + 1])[k])))
for dx, dy, dz in [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) > (0, 0, 0)]:
    link(uc, uo, cell + (dz * D[1] + dy) * D[0] + dx, obj)
pairs = [(p // len(names), p % len(names)) for p in pairs]; group = defaultdict(list)
for i, r in enumerate(roots): group[r].append(i)
for g in group.values():
    for i in g[1:]: union(g[0], i)
loose = None
for a, b in pairs:
    if not shell[a] and not shell[b]: union(a, b)
things = defaultdict(list)
for i in range(len(names)):
    if not shell[i]: things[find(i)].append(i)
held = {find(a if not shell[a] else b) for a, b in pairs if shell[a] != shell[b]}
news = []
def label(ids):
    b = defaultdict(float)
    for i in ids: b[roots[i].split(".")[0] if kinds[i] else base[i]] += area[i]
    return " + ".join(sorted(b, key=b.get, reverse=True)[:3])
def say(kind, ids, how, more=""):
    a, b = lo[ids].min(0), hi[ids].max(0); c = (a + b) / 2; n = label(ids)
    news.append(dict(kind=kind, name=n, at=[round(float(x), 2) for x in c], size=[round(float(x), 2) for x in b - a], by=how, more=more))


behind = np.array([any(w in n.lower() for w in ("behind", "backdrop", "curtain", "drape")) for n in names]); SHELL = (shell & (area > 3) & ~behind)[W]; of = W[SHELL]; far = BVHTree.FromPolygons(T[SHELL].reshape(-1, 3).tolist(), np.arange(SHELL.sum() * 3).reshape(-1, 3).tolist()) if SHELL.any() else None
# ---- hanging in the air
kd_all = {}
for g, ids in things.items():
    if sum(area[i] for i in ids) < 0.0004: continue
    if g in held or any(w in label(ids).lower() for w in STUFF): continue
    if big[ids][:, 2].max() < 0.03 and not CITY: continue
    say("floats", ids, 0)
# ---- through walls and floors, for what stands on its own
BUILT = ("wall", "reveal", "sill", "casing", "jamb", "head", "floor", "landing", "slab", "soffit", "coping", "parapet", " cap", "skirting", "mould", "bead", "architrave", "lining", "cornice", "tray", "ceiling", "opening", "glass", "chimney", "ground", "ridge", "roof", "gutter", "step", "tread", "nosing", "string", "beam", "joist", "column", "pier", "brick", "stone", "arch", "carpet", "terrace", "kerb", "pavement", "panel", "from above", "lintel", "board floor", "frame", "side", "pipe", "conduit", "hinge", "bracket", "socket", "trim", "band")
def through_shell(ids):
    q = np.concatenate([tris[i] for i in ids]); p = np.concatenate([x for x, _ in dots(q, np.zeros(len(q), int), max(0.02, float((q.max((0, 1)) - q.min((0, 1))).max()) / 60))]); p = p[np.random.default_rng(0).permutation(len(p))[:6000]]; deep, n = 0.0, 0; where = None; front = 0; hit = 0; q_ = BVHTree.FromPolygons(q.reshape(-1, 3).tolist(), np.arange(len(q) * 3).reshape(-1, 3).tolist()).overlap(far)
    if not q_: return 0, 0, None, 0, ''
    cut = {int(of[j]) for _, j in q_}
    for x in p:
        h, no, j, d = far.find_nearest(Vector(x), 0.6)
        if h is None: front += 1; continue
        s = (Vector(x) - h).dot(no)
        if CITY and no.z > 0.7 and s > -0.4: front += 1; continue      # posts stand in their holes
        if abs(s) < d * 0.98 or int(of[j]) not in cut: front += 1; continue                    # past the edge of it
        if s < -0.01:
            n += 1
            if -s > deep: deep, where, hit = -s, x, int(of[j])
        else: front += 1
    return deep, n / len(p), where, front, names[hit]
own = [ids for r, ids in group.items() if kinds[ids[0]]] + [[i] for i in range(len(names)) if not kinds[i] and not shell[i] and big[i, 2] > 0.25 and big[i, 1] > 0.12]
if CITY: own = [ids for ids in own if len(ids) > 1 or (names[ids[0]].startswith(('Street ', 'Lamp', 'Bench', 'Bin', 'Crate', 'Board')) and big[ids[0], 2] < 6)]
if far:
    for ids in own:
        if not kinds[ids[0]] and any(w in names[ids[0]].lower() for w in BUILT): continue
        deep, part, where, front, what = through_shell(ids)
        if deep > 0.012 and front and 0.002 < part < 0.97: say("through", ids, round(deep, 3), f"{what.split(chr(46))[0]}, {part:.0%} of it, at {[round(float(v), 2) for v in where]}")
# ---- through each other: whatever stands on its own, against everything else
trees = {}
def tree(i):
    if i not in trees: trees[i] = BVHTree.FromPolygons(tris[i].reshape(-1, 3).tolist(), np.arange(len(tris[i]) * 3).reshape(-1, 3).tolist())
    return trees[i]
def inside(b, x):
    """Inside a closed thing: from three sides, an odd number of walls between here and outside."""
    yes = 0
    for d in ((0.31, 0.17, 0.93), (-0.62, 0.74, 0.21), (0.55, -0.42, -0.72)):
        d = Vector(d).normalized(); p = Vector(x); n = 0
        for _ in range(64):
            h, no, _, L = b.ray_cast(p, d)
            if h is None: break
            n += 1; p = h + d * 1e-4
        yes += n % 2
    return yes >= 3
if not CITY:
    solid = [ids for r, ids in group.items() if kinds[ids[0]]]
    for ids in solid:
        a, b = lo[ids].min(0), hi[ids].max(0)
        near = [i for i in range(len(names)) if i not in ids and not shell[i] and (lo[i] < b - 0.01).all() and (hi[i] > a + 0.01).all() and big[i, 2] > 0.05]
        worst = {}
        for i in near:
            for j in ids:
                if not ((lo[i] < hi[j]).all() and (hi[i] > lo[j]).all()) or not tree(j).overlap(tree(i)): continue
                for x, y in ((j, i), (i, j)):
                    p = np.unique(np.concatenate([z for z, _ in dots(tris[x], np.zeros(len(tris[x]), int), 0.02)]).round(4), axis=0); p = p[((p > lo[y] + 0.008) & (p < hi[y] - 0.008)).all(1)]
                    p = p[np.random.default_rng(0).permutation(len(p))[:400]]
                    for z in p:
                        d = tree(y).find_nearest(Vector(z))[3]
                        if d > max(0.012, worst.get(roots[i], (0,))[0]) and inside(tree(y), z): worst[roots[i]] = (d, z)
        for r, (d, z) in worst.items():
            if kinds[index.get(r, 0)] and r in group and r < roots[ids[0]] and any(n["kind"] == "through" and r.split(".")[0] in n["name"] and roots[ids[0]].split(".")[0] in n["more"] for n in news): continue
            say("through", ids, round(d, 3), f"{r.split('.')[0]}, at {[round(float(v), 2) for v in z]}")
# ---- stands off its wall
if not CITY and far:
    for g, ids in things.items():
        a, b = lo[ids].min(0), hi[ids].max(0); s = b - a
        if s[2] < 0.45 or max(s[:2]) < 0.35 or max(s[:2]) > 4: continue
        h, no, _, d = far.ray_cast(Vector(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2] + 0.05)), Vector((0, 0, -1)), 0.12)
        if h is None: continue
        q = np.concatenate([tris[i] for i in ids]).reshape(-1, 3)[:, :2]; best = None
        for w in np.arange(0, 90, 3):
            c_, s_ = math.cos(math.radians(w)), math.sin(math.radians(w)); u = q @ np.array([[c_, -s_], [s_, c_]]); e = np.ptp(u, axis=0)
            if best is None or e[0] * e[1] < best[0] - 1e-4: best = (e[0] * e[1], w, u.min(0), u.max(0))
        _, w, m0, m1 = best; R = np.array([[math.cos(math.radians(w)), math.sin(math.radians(w))], [-math.sin(math.radians(w)), math.cos(math.radians(w))]]); gaps = []
        for ax in (0, 1):
            for sg in (-1, 1):
                n = np.zeros(2); n[ax] = sg; hits = []
                for f in (0.2, 0.5, 0.8):
                    p = np.empty(2); p[ax] = m0[ax] if sg < 0 else m1[ax]; p[1 - ax] = m0[1 - ax] + (m1 - m0)[1 - ax] * f; pw, nw = p @ np.linalg.inv(np.array([[math.cos(math.radians(w)), -math.sin(math.radians(w))], [math.sin(math.radians(w)), math.cos(math.radians(w))]])), n @ np.linalg.inv(np.array([[math.cos(math.radians(w)), -math.sin(math.radians(w))], [math.sin(math.radians(w)), math.cos(math.radians(w))]]))
                    for z in (a[2] + 0.35 * s[2], a[2] + 0.75 * s[2]):
                        h, no, _, d = far.ray_cast(Vector((*pw, z)) - Vector((*nw, 0)) * 0.02, Vector((*nw, 0)), 1.7)
                        if h is not None and abs(no.z) < 0.2 and abs(no.x * nw[0] + no.y * nw[1]) > 0.97: hits.append(d - 0.02)
                if len(hits) >= 5: gaps.append((float(np.median(hits)), float((m1 - m0)[1 - ax])))
        if gaps and min(gaps)[0] > 0.05 and min(gaps)[0] < 1.5: say("off wall", ids, round(min(gaps)[0], 2))
known = json.loads((ROOT / "tools/stands.json").read_text()) if (ROOT / "tools/stands.json").exists() else {}
def fine(n):
    for k in known.get(NAME, []) + known.get("*", []):
        if k["kind"] == n["kind"] and k["name"] in n["name"] and (k.get("with", "") in n["more"]) and ("at" not in k or max(abs(p - q) for p, q in zip(k["at"], n["at"])) < 0.35) and n["by"] <= k.get("most", 9): return k["why"]
bad = [n for n in news if not fine(n)]; out = ROOT / "build/stands"; out.mkdir(exist_ok=True)
(out / (NAME.replace("/", "-") + ".json")).write_text(json.dumps(dict(room=NAME, scene=(src / "scene.blend").stat().st_mtime, news=bad, known=len(news) - len(bad)), indent=0))
print("SHELL", " ".join(sorted(set(map(str, base[shell]))))[:900])
many = defaultdict(list)
for n in sorted(bad, key=lambda n: (n["kind"], -n["by"], -max(n["size"]))): many[n["kind"], n["name"], n["more"].split(" at ")[0].split(",")[0]].append(n)
for g in many.values(): n = g[0]; print(f"x{len(g)}" if len(g) > 1 else "", end=" ") or print("STANDS", NAME, n["kind"], n["name"], "at", n["at"], "size", n["size"], "by", n["by"], n["more"])
print("STANDS-SUM", NAME, len(names), "objects", len(things), "things", len(bad), "to look at", len(news) - len(bad), "known", round(time.time() - t0), "s", flush=True)
