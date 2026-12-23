"""New models of street furniture put where the old ones stand, in the finished blocks, without baking them again. The light on each new corner is that of the nearest place on the old one.
  /opt/miniconda3/bin/python3 city/restand.py OUT OLD.npz NEW.npz [BLOCK...]     writes changed blocks to OUT/BLOCK (room.mesh, room.json); nothing in packs/city is touched. and OUT/uproot.json and .bin. Afterwards tools/see.sh
OLD and NEW: "model|material|reach" -> corners (place, normal, tile), three to a triangle. What the old one had no part for gets one of its own, behind the others."""
import json, sys, shutil
import numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
HERE = Path(__file__).resolve().parents[1]; PACK = HERE / "packs/city"
OUT, OLD, NEW = Path(sys.argv[1]), np.load(sys.argv[2]), np.load(sys.argv[3])
POSTS = json.loads((PACK / "uproot.json").read_text()); TRI = np.fromfile(PACK / "uproot.bin", "<u4")
V = np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("uv", "<f4", 2), ("l", "<u2", 2)])


def model(z, name):
    return {tuple(k.split("|")[1:]): z[k] for k in z.files if k.split("|")[0] == name}


def dots(tris, per=0.012, most=9000):
    """Points spread over triangles, always the same ones."""
    r = np.random.default_rng(1); a = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) + 1e-9
    n = int(min(most, max(600, a.sum() / 2 / per ** 2))); k = r.choice(len(tris), n, p=a / a.sum()); u, v = r.random((2, n)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    return tris[k, 0] + (tris[k, 1] - tris[k, 0]) * u[:, None] + (tris[k, 2] - tris[k, 0]) * v[:, None], k


def turn(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def lay(old, here, tell):
    """How the old model was turned and stood: tries every way round, settles the best few, and lets tell(R, t) (how well the pictures on it agree) choose between those that fit alike.
    Faces nobody can see were taken out of the pack, so what counts is that everything that IS there lies on the old model. old, here: triangles."""
    a, _ = dots(old, most=40000); b, _ = dots(here, most=2500); model_ = cKDTree(a); full, _ = dots(here, most=6000); top = full[:, 2].max(); mid = lambda x: (x[:, :2].min(0) + x[:, :2].max(0)) / 2; tries = []
    for w in np.arange(0, 360, 6):
        R = turn(np.radians(w)); q = a @ R.T; t = np.append(mid(full) - mid(q), top - q[:, 2].max()); tries.append((np.minimum(model_.query((b - t) @ R)[0], 0.05).mean(), w, R, t))
    tries.sort(key=lambda x: x[0]); some = []
    for x in tries:
        if all(min(abs(x[1] - y[1]), 360 - abs(x[1] - y[1])) > 20 for y in some): some.append(x)
        if len(some) == 5: break
    done = []
    for _, w, R, t in some:
        for _ in range(40):
            d, i = model_.query((b - t) @ R); k = d < max(0.004, np.quantile(d, 0.8)); P, Q = a[i[k]], b[k]; pc, qc = P.mean(0), Q.mean(0); H = (P - pc)[:, :2].T @ (Q - qc)[:, :2]; R = turn(np.arctan2(H[0, 1] - H[1, 0], H[0, 0] + H[1, 1])); t = qc - R @ pc
        d = model_.query((full - t) @ R)[0]; done.append((float(np.quantile(d, 0.95)), R, t))
    least = min(x[0] for x in done); alike = [x for x in done if x[0] < least + 0.004]; e, R, t = max(alike, key=lambda x: tell(x[1], x[2])[0]); return R, t, e


def closest(p, T):
    """The nearest place on each of the triangles T (n, k, 3, 3) to p (n, 3): how far, and the shares of its corners."""
    a, b, c = T[..., 0, :], T[..., 1, :], T[..., 2, :]; p = p[:, None]; e0, e1, e2 = b - a, c - a, p - a; dot = lambda x, y: (x * y).sum(-1)
    d00, d01, d11, d20, d21 = dot(e0, e0), dot(e0, e1), dot(e1, e1), dot(e2, e0), dot(e2, e1); D = np.maximum(d00 * d11 - d01 * d01, 1e-14); v, w = (d11 * d20 - d01 * d21) / D, (d00 * d21 - d01 * d20) / D
    best = np.stack([1 - v - w, v, w], -1); bad = (best < 0).any(-1); far = np.where(bad, np.inf, dot(p - (best[..., None] * T).sum(-2), p - (best[..., None] * T).sum(-2)))
    for i, j in ((0, 1), (1, 2), (2, 0)):
        x, y = T[..., i, :], T[..., j, :]; s = np.clip(dot(p - x, y - x) / np.maximum(dot(y - x, y - x), 1e-14), 0, 1); h = x + (y - x) * s[..., None]; g = dot(p - h, p - h); k = g < far
        far = np.where(k, g, far); W = np.zeros(best.shape); W[..., i], W[..., j] = 1 - s, s; best = np.where(k[..., None], W, best)
    return far, best


def groups(n, pairs):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    pairs = np.array(pairs).reshape(-1, 2); return connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), (n, n)), False)[1]


def joined(keys, fits=None):
    """Triangles with an edge in common (keys: n, 3 numbers of corners); fits(i, j) may forbid it."""
    e = np.sort(np.concatenate([keys[:, [0, 1]], keys[:, [1, 2]], keys[:, [2, 0]]]), axis=1); f = np.tile(np.arange(len(keys)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; k = (e[1:] == e[:-1]).all(1); q = np.stack([f[1:][k], f[:-1][k]], 1)
    return groups(len(keys), q[fits(q[:, 0], q[:, 1])] if fits is not None and len(q) else q)


def lit(p, n, v, t):
    """Light sheet place and probe for new corners, from the old triangles t of the vertices v. Every flat face takes ONE island of the old light, the one that lies nearest and looks the same way, so that no seam runs
    through a face and no corner strays across the sheet to another island."""
    T = v["p"][t].astype(float); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(N, axis=1); N /= np.maximum(A[:, None], 1e-12)
    number = lambda a: np.unique(a, axis=0, return_inverse=True)[1].ravel().reshape(-1, 3)
    isle = joined(number(np.concatenate([np.round(v["p"][t].reshape(-1, 3).astype(float) * 5000), v["l"][t].reshape(-1, 2)], 1)))
    P = p.reshape(-1, 3, 3); M = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); big = np.linalg.norm(M, axis=1); M /= np.maximum(big[:, None], 1e-12)
    face = joined(number(np.round(p * 5000)), lambda i, j: (M[i] * M[j]).sum(1) > 0.9986); L, pr = np.zeros((len(p), 2)), np.zeros(len(p), np.int8)
    room = np.bincount(isle, A); fine = A > 1e-9
    for f in range(face.max() + 1):
        k = np.nonzero(face == f)[0]; m = (M[k] * big[k, None]).sum(0); m /= max(np.linalg.norm(m), 1e-12); x = P[k]; at = np.concatenate([x.mean(1), (x * 0.8 + x.mean(1, keepdims=True) * 0.2).reshape(-1, 3)]); w = np.concatenate([big[k], np.repeat(big[k] / 3, 3)]) + 1e-9
        if len(at) > 160: c = np.random.default_rng(0).choice(len(at), 160, p=w / w.sum()); at, w = at[c], np.ones(160)
        d = np.concatenate([np.sqrt(closest(at[i:i + 64], np.broadcast_to(T, (len(at[i:i + 64]),) + T.shape))[0]) for i in range(0, len(at), 64)]) + 0.12 * (1 - N @ m) + 9 * ~fine
        cost = np.array([(d[:, isle == g].min(1) * w).sum() / w.sum() for g in range(isle.max() + 1)]) + 0.004 * (room < 0.15 * big[k].sum())          # a crumb of light is no light for a wall
        g = np.nonzero(isle == cost.argmin())[0]; c = (k[:, None] * 3 + np.arange(3)).ravel(); far, share = closest(p[c], np.broadcast_to(T[g], (len(c), len(g), 3, 3))); far = far + 1e-3 * (1 - N[g] @ m); h = far.argmin(1); share = share[np.arange(len(c)), h] * 0.97 + 0.01
        L[c] = (v["l"][t[g[h]]].astype(float) * share[..., None]).sum(1); pr[c] = v["n"][t[g[h], 0], 3]
    return np.clip(np.round(L), 0, 65535).astype("<u2"), pr


def outward(B):
    """Closed bodies that were modelled inside out are turned round, as the baking does it."""
    keys = list(B); q = np.concatenate([B[k] for k in keys]).reshape(-1, 3, 8).copy(); P = q[..., :3].astype(float); isle = joined(np.unique(np.round(P.reshape(-1, 3) * 20000), axis=0, return_inverse=True)[1].ravel().reshape(-1, 3)); g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    for i in range(isle.max() + 1):
        k = isle == i; c = P[k].mean((0, 1)); vol = ((P[k].mean(1) - c) * g[k]).sum() / 6; size = np.linalg.norm(g[k], axis=1).sum() / 2
        if vol < -0.002 * size ** 1.5: q[k] = q[k][:, ::-1]; u = q[k]; u[..., 3:6] *= -1; q[k] = u
    q = q.reshape(-1, 8); at = np.cumsum([0] + [len(B[k]) for k in keys]); return {k: q[a:b] for k, a, b in zip(keys, at[:-1], at[1:])}


def weld(a):
    u, i = np.unique(a.view(np.dtype((np.void, a.dtype.itemsize))), return_inverse=True); return u.view(a.dtype), i.ravel()


only, total, sure = sys.argv[4:], 0, []
MATS = {k: m for f in sorted((PACK / "tiles").glob("*/room.json")) for k, m in json.loads(f.read_text())["mats"].items()}
LISTS = [TRI[o["first"]:o["first"] + o["count"]] for o in POSTS]                           # what falls when it is knocked over: handed on, so that nothing changes hands
OLD_PAPER = np.concatenate([a[:, 0] for a in model(OLD, "paper teal False").values()])              # how wide one is
for block in sorted({o["block"] for o in POSTS if o["kind"] in ("box", "papers", "meter", "hydrant")}):
    if only and block not in only: continue
    d = PACK / "tiles" / block; j = json.loads((d / "room.json").read_text()); b = (d / "room.mesh").read_bytes(); nv, ni = map(int, np.frombuffer(b, "<u4", 2)); v = np.frombuffer(b, V, nv, 8).copy(); idx = np.frombuffer(b, "<u4", ni, 8 + nv * 28).reshape(-1, 3).copy(); tail = b[8 + nv * 28 + ni * 4:]
    part = np.zeros(len(idx), int)
    for i, q in enumerate(j["parts"]): part[q["first"] // 3:(q["first"] + q["count"]) // 3] = i
    gone = np.zeros(len(idx), bool); more, whose = {}, {}; own = np.full(len(idx), -1)
    for a, o in enumerate(POSTS):
        if o["block"] == block: own[TRI[o["first"]:o["first"] + o["count"]].astype(int)] = a
    extra = []; base = nv
    uvcell = lambda k: tuple(np.floor(v["uv"][idx[k]].mean((0, 1)) * 4).astype(int))
    for a_, o in enumerate(POSTS):
        if o["block"] != block or o["kind"] not in ("box", "papers", "meter", "hydrant"): continue
        mine = TRI[o["first"]:o["first"] + o["count"]].astype(int); sets = [mine]
        mats = np.array([j["parts"][part[k]]["mat"] for k in mine]); mid = v["p"][idx[mine]].mean(1)
        if o["kind"] == "papers":                               # a row: one box to each foot plate
            x = v["p"][idx[mine]].reshape(-1, 3)[:, :2].astype(float); w = np.linalg.eigh(np.cov(x.T))[1]; along = min(w.T, key=lambda e: abs(np.ptp(x @ e) % 0.5 - np.ptp(OLD_PAPER)) if np.ptp(x @ e) > 0.8 else 9) if max(np.ptp(x @ e) for e in w.T) > 0.8 else None
            if along is not None: q = x @ along; n = round((np.ptp(q) - np.ptp(OLD_PAPER)) / 0.5) + 1; edge = q.min() + (np.ptp(q) - (n - 1) * 0.5) / 2 + 0.25 + 0.5 * np.arange(n - 1); near = np.digitize(mid[:, :2] @ along, edge); sets = [mine[near == k] for k in range(n)]
        for s in sets:
            m = np.array([j["parts"][part[k]]["mat"] for k in s]); T = v["p"][idx[s]].astype(float); painted = s[m == "Street paint"]; c = np.unique(np.floor(v["uv"][idx[painted]].mean(1) * 4).astype(int), axis=0, return_counts=True); u = c[0][c[1].argmax()]; K = ["red", "blue", "green", "black", "cream", "yellow", "orange", "grey", "olive", "burgundy", "teal", "flag", "white", "steel", "brown", "canvas"]
            tries = [K[int(u[0]) % 4 + 4 * (3 - int(u[1]) % 4)], K[int(u[0]) % 4 + 4 * (int(u[1]) % 4)]]
            names = {"box": ["mailbox %s"], "hydrant": ["hydrant %s"], "meter": ["meter True", "meter False"], "papers": ["paper %s False", "paper %s True"]}[o["kind"]]; got = []
            for col in dict.fromkeys(tries):
                for n in names:
                    n = n % col if "%" in n else n; A = model(OLD, n); tri = np.concatenate(list(A.values()))[:, :3].reshape(-1, 3, 3).astype(float); got.append((abs(len(tri) - len(s)), n, A, tri))
            least = min(g[0] for g in got); found = []; pd = v[idx[painted].reshape(-1)]; tree = cKDTree(np.concatenate([pd["p"], pd["n"][:, :3] / 127 * 0.02], 1))
            for off, n, A, tri in (g for g in got if g[0] <= least + 12):                                    # the same shape in two colours: the one whose pictures agree
                a = A[("Street paint", "0")]

                def tell(R, t):
                    """How well the tile picture agrees, and whether it runs the other way up in the pack."""
                    e, i = tree.query(np.concatenate([a[:, :3] @ R.T + t, a[:, 3:6] @ R.T * 0.02], 1)); ok = e < 0.004
                    if not ok.any(): return 0.0, False
                    same = np.abs(pd["uv"][i] - a[:, 6:8]).max(1) < 0.003; flip = np.abs(pd["uv"][i] - np.stack([a[:, 6], 1 - a[:, 7]], 1)).max(1) < 0.003; return float(max(flip[ok].mean(), same[ok].mean())), bool(flip[ok].mean() > same[ok].mean())
                R, t, err = lay(tri, T, tell); found.append((tell(R, t), n, R, t, err))
            (agree, flipped), n, R, t, err = max(found, key=lambda f: f[0][0])
            if err > 0.015 or agree < 0.5: print(f"{block:16} {n:20} at {t.round(2)} LEFT AS IT IS: fits {err * 1000:.1f} mm, tile agrees {agree:.2f}"); continue
            sure.append(err)
            have = {}
            for k in s: q = j["parts"][part[k]]; have.setdefault((q["mat"], int(q["reach"])), part[k])
            into = lambda mt, r: next((have[c] for c in ((mt, r), ("Ironwork", r), ("Street steel", r)) if c in have and (c[0] == mt or mt == "Street steel")), None)
            B = outward(model(NEW, n)); far = max((c[1] for c in have if c[0] == "Street paint"), default=0); added = 0; lost = []
            for (mt, r), q in B.items():
                r = int(r) or far; g = into(mt, r)                                    # the pack ends big things somewhere too
                if g is None: g = next((x for x in (into(mt, y) for y in sorted({c[1] for c in have}, key=lambda y: abs(y - r))) if x is not None), None)
                if g is None or r != int(j["parts"][g]["reach"]):                       # the old one had nothing of it: a part of its own, behind the others
                    g = len(j["parts"]); j["parts"].append(dict(reach=r, node="", mat=mt, first=0, count=0, lo=[1e9] * 3, hi=[-1e9] * 3)); have[(mt, r)] = g
                    if mt not in j["mats"]: j["mats"][mt] = MATS[mt]; lost.append(mt)
                p = q[:, :3].astype(float) @ R.T + t; no = q[:, 3:6].astype(float) @ R.T; l, pr = lit(p, no, v, idx[s]); w = np.zeros(len(q), V); w["p"] = p; w["n"][:, :3] = np.clip(np.round(no * 127), -127, 127); w["n"][:, 3] = pr; w["uv"] = q[:, 6:8] if not flipped else np.stack([q[:, 6], 1 - q[:, 7]], 1); w["l"] = l
                w, i = weld(w); extra.append(w); more.setdefault(g, []).append(i.reshape(-1, 3) + base); whose.setdefault(g, []).append(np.full(len(q) // 3, a_)); base += len(w); added += len(q) // 3
            gone[s] = True; print(f"{block:16} {n:20} at {t.round(2)} fits {err * 1000:.1f} mm, count off {least}, tile agrees {agree:.2f}{' flipped' if flipped else ''}, {len(s)} -> {added}", f"new here {lost}" if lost else "", flush=True)
    keep, mine = [], []; first = 0; old_sum = len(idx)
    for i, q in enumerate(j["parts"]):
        k = np.nonzero((part == i) & ~gone)[0]; w = np.concatenate([idx[k]] + more.get(i, [])).astype("<u4"); q["first"] = first; q["count"] = len(w) * 3; first += len(w) * 3; keep.append(w); mine.append(np.concatenate([own[k]] + whose.get(i, [])))
    allv = np.concatenate([v] + extra); idx = np.concatenate(keep); used = np.zeros(len(allv), bool); used[idx] = True; new = np.cumsum(used) - 1; idx = new[idx].astype("<u4"); allv = allv[used]
    for q in j["parts"]:
        x = allv["p"][idx.reshape(-1)[q["first"]:q["first"] + q["count"]]]
        if len(x): q["lo"] = [min(a, round(float(b), 3)) for a, b in zip(q["lo"], x.min(0) - 0.001)]; q["hi"] = [max(a, round(float(b), 3)) for a, b in zip(q["hi"], x.max(0) + 0.001)]
    o = OUT / block; o.mkdir(parents=True, exist_ok=True); (o / "room.mesh").write_bytes(np.array([len(allv), idx.size], "<u4").tobytes() + allv.tobytes() + idx.tobytes() + tail); (o / "room.json").write_text(json.dumps(j, separators=(",", ":")))
    total += len(idx) - old_sum; mine = np.concatenate(mine)
    for a, x in enumerate(POSTS):
        if x["block"] == block: LISTS[a] = np.nonzero(mine == a)[0].astype("<u4")
    print(f"{block}: {old_sum} -> {len(idx)} triangles, {len(b) / 1e6:.2f} -> {(o / 'room.mesh').stat().st_size / 1e6:.2f} MB, tail {len(tail)}")
print("triangles added", total, "worst fit mm", max(sure) * 1000)
n = 0
for o, l in zip(POSTS, LISTS): o["first"], o["count"] = n, len(l); n += len(l)
(OUT / "uproot.json").write_text(json.dumps(POSTS, separators=(",", ":"))); (OUT / "uproot.bin").write_bytes(np.concatenate(LISTS).astype("<u4").tobytes())
