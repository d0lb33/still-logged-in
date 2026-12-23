"""A FaceKit head for the phone. /opt/miniconda3/bin/python3 people_export/face.py NAME [IN] [OUT] [skip=maps] [shirt=off]
Who the person is stands in people/cast/NAME.json (see people/guide/face.md). A beard, stubble, glasses, folds and rain are used when the person has them.
Reads NAME_kit, _hair, _cast and the skin pictures from IN (default build/people and art/people), writes OUT (default build/faces/NAME): face.bin, face.json and the skin as KTX with every size in it.

The game bends the small mesh of 24,000 points and makes the fine one from it with fixed weights, so the fine normals are right for any mixture of shapes."""
import ctypes, json, subprocess, sys, time
from pathlib import Path
import numpy as np, scipy.sparse as sp
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from scipy.spatial import cKDTree
Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[1]; HERE = Path(__file__).parent; f32 = np.float32
sys.path.insert(0, str(ROOT / "people"))
K = np.array([1, -1, 1])                                               # their space has y forward; ours has the face looking along -y
from describe import person
opt = [a for a in sys.argv[1:] if "=" not in a]; NAME = opt[0] if opt else sys.exit("whose? face.py NAME"); IN = Path(opt[1]) if len(opt) > 1 else None; OUT = Path(opt[2]) if len(opt) > 2 else ROOT / "build/faces" / NAME
me = person(NAME)
skip = [a.split("=")[1] for a in sys.argv if a.startswith("skip=")]
src = lambda n: (IN or (ROOT / "build/people")) / n
art = lambda n: IN / n if IN and (IN / n).exists() else ROOT / "art/people" / n
OUT.mkdir(parents=True, exist_ok=True); TMP = ROOT / "build/faces/tmp"; TMP.mkdir(parents=True, exist_ok=True)
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))
t0 = time.time()
def say(*a): print(f"{time.time() - t0:6.1f}", *a, flush=True)


def clib(name):
    so = TMP / f"{name}.dylib"; c = HERE / f"{name}.c"
    if not so.exists() or so.stat().st_mtime < c.stat().st_mtime: subprocess.run(["clang", "-O3", "-ffast-math", "-fblocks", "-shared", "-o", str(so), str(c)], check=True)
    return ctypes.CDLL(str(so))
P_ = lambda a: a.ctypes.data_as(ctypes.c_void_p)


# ---------------------------------------------------------------- Catmull-Clark as a table of weights (same order of points as people/head.py)
def finer(F, n):
    m = len(F); e = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2); ue, inv, cnt = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); E = len(ue); inner = cnt == 2
    M = lambda r, c, v, s: sp.csr_matrix((np.broadcast_to(v, np.shape(r)).ravel(), (np.ravel(r), np.ravel(c))), s)
    fc = M(np.repeat(np.arange(m), 4), F.ravel(), 0.25, (m, n)); mid = M(np.repeat(np.arange(E), 2), ue.ravel(), 0.5, (E, n)); fe = M(inv, np.repeat(np.arange(m), 4), 1.0, (E, m)) @ fc; D = sp.diags
    ep = D(inner * 1.0) @ (mid * 0.5 + fe * 0.25) + D(~inner * 1.0) @ mid
    val = np.maximum(np.bincount(ue.ravel(), minlength=n), 1).astype(float); fn = np.maximum(np.bincount(F.ravel(), minlength=n), 1); Fs = M(F.ravel(), np.repeat(np.arange(m), 4), 1.0, (n, m)) @ fc; Es = M(ue.ravel(), np.repeat(np.arange(E), 2), 1.0, (n, E)) @ mid
    vp = D(1 / (fn * val)) @ Fs + D(2 / val**2) @ Es + D((val - 3) / val) @ sp.identity(n)
    be = ue[~inner]; b = np.zeros(n, bool); b[be.ravel()] = True; bc = np.maximum(np.bincount(be.ravel(), minlength=n), 1); Bm = M(np.repeat(np.arange(len(be)), 2), be.ravel(), 0.5, (len(be), n)); Bs = M(be.ravel(), np.repeat(np.arange(len(be)), 2), 1.0, (n, len(be))) @ Bm
    vp = D(~b * 1.0) @ vp + D(b * 0.5) @ (sp.identity(n) + D(1 / bc) @ Bs)
    ei = inv.reshape(m, 4) + n; fi = np.arange(m) + n + E; Q = np.stack([np.stack([F[:, i], ei[:, i], fi, ei[:, i - 1]], 1) for i in range(4)], 1).reshape(-1, 4)
    return sp.vstack([vp, ep, fc]).tocsr(), Q


def tris(Q): t = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); return t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); o = np.zeros_like(V)
    for k in range(4): np.add.at(o, F[:, k], n)
    return unit(o)


def part(F, V, UV=None, FT=None, level=1, twice=True):
    """Points of the drawn mesh as weights on the small one: place, and the two directions along the skin. Two directions, not a normal: their cross product is the normal, however the face is pulled."""
    ids, inv = np.unique(F, return_inverse=True); f = inv.reshape(F.shape); S = sp.identity(len(ids), format="csr"); uv = UV; ft = FT; n = len(ids)
    for _ in range(level):
        s, f = finer(f, S.shape[0]); S = s @ S
        if UV is not None: su, ft = finer(ft, len(uv)); uv = su @ uv
    m = S.shape[0]; Sf, ff = S, f
    if twice: s, ff = finer(f, m); Sf = s @ S                            # one step finer still, to be close to the smooth surface
    X = Sf @ V[ids]; N = -normals(X, ff)[:m]                      # their quads run the other way round
    # the drawn corners: a point is there twice where the picture is cut
    if UV is not None: c, ci = np.unique(np.stack([f.ravel(), ft.ravel()], 1), axis=0, return_inverse=True); q = ci.reshape(f.shape); vi, uvs = c[:, 0], uv[c[:, 1]]
    else: vi = np.arange(m); q = f; uvs = np.zeros((m, 2))
    # which way the picture's u runs at each corner
    if UV is not None:
        d1, d2 = X[f[:, 2]] - X[f[:, 0]], X[f[:, 3]] - X[f[:, 1]]; a1, a2 = uvs[q[:, 2]] - uvs[q[:, 0]], uvs[q[:, 3]] - uvs[q[:, 1]]; det = a1[:, 0] * a2[:, 1] - a1[:, 1] * a2[:, 0]; det = np.where(np.abs(det) < 1e-14, 1e-14, det); pu = (d1 * a2[:, 1:] - d2 * a1[:, 1:]) / det[:, None]; pv = (-d1 * a2[:, :1] + d2 * a1[:, :1]) / det[:, None]; T, W = np.zeros((len(vi), 3)), np.zeros((len(vi), 3)); ar = np.linalg.norm(np.cross(d1, d2), axis=1)[:, None]
        for k in range(4): np.add.at(T, q[:, k], unit(pu) * ar); np.add.at(W, q[:, k], unit(pv) * ar)
    else: T = np.tile([1.0, 0.03, 0.02], (len(vi), 1)); W = None
    n_ = N[vi]; T = T - n_ * (T * n_).sum(1)[:, None]; bad = np.linalg.norm(T, axis=1) < 1e-9; T[bad] = np.cross(n_[bad], [0.3, 0.8, 0.5]); T = unit(T); B = np.cross(n_, T); hand = np.ones(len(vi)) if W is None else np.where((B * W).sum(1) < 0, -1.0, 1.0)
    # slope of the surface along T and B, from the ring of neighbours, as weights
    pr = np.concatenate([np.stack([ff[:, a], ff[:, b]], 1) for a in range(4) for b in range(4) if a != b]); pr = np.unique(pr[pr[:, 0] != pr[:, 1]], axis=0); pr = pr[pr[:, 0] < m]; R = sp.csr_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), (m, X.shape[0])); deg = np.diff(R.indptr)[vi]; r = np.repeat(np.arange(len(vi)), deg); st = R.indptr[vi]; j = R.indices[np.repeat(st, deg) + np.arange(deg.sum()) - np.repeat(np.cumsum(deg) - deg, deg)]
    d = X[j] - X[vi[r]]; w = 1 / ((d**2).sum(1) + 1e-9); a, b = (d * T[r]).sum(1), (d * B[r]).sum(1); A = lambda v: np.bincount(r, v, len(vi)); aa, ab, bb = A(w * a * a), A(w * a * b), A(w * b * b); k_ = 1e-4 * (aa + bb); aa, bb = aa + k_, bb + k_; dt = aa * bb - ab**2
    ga, gb = w * (bb[r] * a - ab[r] * b) / dt[r], w * (aa[r] * b - ab[r] * a) / dt[r]; base = Sf[vi]
    def slope(g): return (sp.csr_matrix((g, (r, j)), (len(vi), X.shape[0])) - sp.csr_matrix((A(g), (np.arange(len(vi)), vi)), (len(vi), X.shape[0]))) @ Sf
    return dict(ids=ids, S=base, Da=slope(ga), Db=slope(gb), quads=q, uv=uvs, P=X[vi], N=n_, T=T, hand=hand)


def tones(kind, r):
    """The engine gives a hair 0.1 + r^3 of the head's colour, r its own random number: right for dark hair, where a few catch the light. Somebody can say more. hair.grey: this share of them is light and the rest dark, so hair.colour is the colour of the light ones. hair.even, 0 to 1: how much alike they are (blond, white). beard.grey and brows.grey: the same for these alone. Returns the numbers, and how light the whole coat is."""
    of = {"beard": "beard", "stub": "beard", "brow": "brows"}.get(kind, "hair"); grey = me(f"{of}.grey", me("hair.grey")); even = me("hair.even", 0.0)
    if grey is None and not even: return r, 0.0
    q = r / 65535.0; lum = float(np.mean(me("hair.colour", [0.03, 0.012, 0.005])))
    if grey is None: q = 1 - (1 - q) * (1 - 0.6 * even); return np.round(q * 65535).astype(r.dtype), min(1.0, even * lum)
    light = np.random.default_rng(17).random(len(q)) < grey; q = np.where(light, 0.80 + 0.20 * q, 0.62 * q); return np.round(q * 65535).astype(r.dtype), min(1.0, grey * lum)


def main():
    need = [src(f"{NAME}_{k}.npz") for k in ("kit", "cast")] + [art(f"{NAME}{t}_{k}.png") for t in ("", "_neck") for k in ("thick",) + (() if "maps" in skip else ("color", "rough"))] + [art(f"eye_{me('eyes.colour', 'dark')}.png")]; gone = [str(p.name) for p in need if not p.exists()]
    if gone: raise SystemExit(f"{NAME} is not ready to be packed. Missing: {', '.join(gone)}. people/face.sh {NAME} makes them.")
    kit = np.load(src(f"{NAME}_kit.npz")); V, F, E, FT, UVs, names = kit["V"].astype(float), kit["F"], kit["E"], kit["FT"], kit["T"].astype(float), [str(n) for n in kit["names"]]; X6 = kit["X"]
    cast = np.load(src(f"{NAME}_cast.npz")); blob, table, meta = [], {}, dict(name=NAME)
    def put(name, a):
        a = np.ascontiguousarray(a); at = sum(len(b) for b in blob); table[name] = dict(at=at, count=int(a.shape[0]), stride=int(a.nbytes // max(1, a.shape[0]))); b = a.tobytes(); blob.append(b + b"\0" * (-len(b) % 256)); say(f"  {name:10s} {a.shape} {a.dtype} {a.nbytes / 1e6:.2f} MB")
    # ---- the parts
    gum = F[14034:17006]; c = V[gum].mean(1); arch = 7.5 - 0.050 * np.abs(c[:, 0]) ** 2; r = V[gum].mean(1); per = 7.5 - 0.050 * np.abs(V[gum][..., 0]) ** 2.0; tong = (c[:, 2] < -60) & (c[:, 1] < per.mean(1)) & (np.abs(c[:, 0]) < 19) & (c[:, 2] > -92)
    skin = part(F[:11144], V, UVs, FT[:11144], 1); neck = np.zeros(len(skin["quads"]), bool); neck[9230 * 4:] = True; say("skin", len(skin["P"]), "points", len(skin["quads"]) * 2, "triangles")
    ps = [("skin", skin)] + [(n, part(f, V, None, None, l)) for n, f, l in (("mouth", F[11144:13226], 0), ("socket", F[13226:14034], 0), ("gum", gum[~tong], 0), ("tongue", gum[tong], 1), ("teeth", F[17006:21496], 1), ("tear", F[24692:25018], 1))]
    cage = np.unique(np.concatenate([p["ids"] for _, p in ps])); where = np.full(len(V), -1); where[cage] = np.arange(len(cage)); say("cage", len(cage))
    # the table of weights: for each drawn point, a run of (which small point, weight for place, for the slope along T, along B)
    idx, wts, posed, draws, at, tri = [], [], [], {}, 0, []
    from collections import OrderedDict
    rest = OrderedDict((k, []) for k in ("P", "N", "T", "hand", "uv", "kind"))
    for kind, (n, p) in enumerate(ps):
        A_ = p["S"].tocsr(); G = (abs(A_) + abs(p["Da"]) + abs(p["Db"])).tocsr(); G.sort_indices(); rows = np.repeat(np.arange(G.shape[0]), np.diff(G.indptr)); cols = G.indices
        val = lambda M: np.asarray(M.tocsr()[rows, cols]).ravel(); w3 = np.stack([val(A_), val(p["Da"]), val(p["Db"])], 1); keep = (np.abs(w3[:, 0]) > 2e-4) | (np.abs(w3[:, 1:]).max(1) > 5e-4); rows, cols, w3 = rows[keep], cols[keep], w3[keep]
        s = np.bincount(rows, w3[:, 0], G.shape[0]); w3[:, 0] /= s[rows]; one = np.bincount(rows, minlength=G.shape[0])
        for k in (1, 2): w3[:, k] -= (np.bincount(rows, w3[:, k], G.shape[0]) / one)[rows]
        idx.append(where[p["ids"][cols]]); wts.append(w3); posed.append(one)
        T3 = tris(p["quads"])
        if n == "skin":
            q = p["quads"]; a, b = tris(q[~neck]), tris(q[neck])
            # skin under the shirt is left out: what lies more than 11 mm below the collar's edge, all the way round. Real clothes sit lower than the bust's own shirt, so for somebody who wears them nearly all of the neck stays
            hem = 60 if me("wear.collar", "bust") == "body" else 11
            TV, TF = cast["tee_V"].astype(float), cast["tee_F"]; ed, times = np.unique(np.sort(np.concatenate([TF[:, [i, (i + 1) % TF.shape[1]]] for i in range(TF.shape[1])]), 1), axis=0, return_counts=True); ed = ed[times == 1]
            from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
            _, lab = connected_components(coo_matrix((np.ones(len(ed)), (ed[:, 0], ed[:, 1])), (len(TV),) * 2)); loops = [np.unique(ed[lab[ed[:, 0]] == k]) for k in np.unique(lab[ed[:, 0]])]; rim = TV[max(loops, key=lambda u: TV[u, 2].mean())]; mid = (rim.min(0) + rim.max(0)) / 2
            turn_ = lambda v: np.arctan2(v[:, 0] - mid[0], v[:, 1] - mid[1]); o_ = np.argsort(turn_(rim)); rt, rz = turn_(rim)[o_], rim[o_, 2]; edge_ = np.interp(turn_(p["P"]), rt, rz, period=2 * np.pi); far_ = np.hypot(*(p["P"] - mid)[:, :2].T) - np.interp(turn_(p["P"]), rt, np.hypot(*(rim - mid)[:, :2].T)[o_], period=2 * np.pi); low = (p["P"][:, 2] < edge_ - 4.5) | (far_ > 1) & (p["P"][:, 2] < edge_); under = p["P"][:, 2] < edge_ - hem; say("under the shirt", len(loops), "edges,", int(under[b].all(1).sum()), "of", len(b), "triangles left out"); b = b[~under[b].all(1)]; hid_ = low[b].all(1); b = np.concatenate([b[~hid_], b[hid_]]); meta["bust"] = int(3 * (~hid_).sum())          # bust: as much of the neck as the bust's own shirt leaves in sight; the rest comes after it
        if n == "skin": draws["skin"] = [3 * sum(len(t) for t in tri), 3 * len(a)]; tri.append(a + at); draws["neck"] = [3 * sum(len(t) for t in tri), 3 * len(b)]; tri.append(b + at)
        else: draws[n] = [3 * sum(len(t) for t in tri), 3 * len(T3)]; tri.append(T3 + at)
        for k in ("P", "N", "T", "hand", "uv"): rest[k].append(p[k])
        rest["kind"].append(np.full(len(p["P"]), kind)); meta.setdefault("ranges", {})[n] = [at, len(p["P"])]; at += len(p["P"])
    R = {k: np.concatenate(v) for k, v in rest.items()}; counts = np.concatenate(posed); start = np.r_[0, np.cumsum(counts)]; idx, wts, tri = np.concatenate(idx), np.concatenate(wts), np.concatenate(tri)
    assert len(cage) < 65536; say("weights", len(idx), "a point", round(len(idx) / at, 1))
    st = np.zeros(len(idx), np.dtype([("i", "<u2"), ("w", "<f2", 3)])); st["i"] = idx; st["w"] = wts; put("stencil", st); put("starts", start.astype(np.uint32)); put("index", tri.astype(np.uint32))
    # ---- shapes: for each small point, the shapes that move it
    D = E[:, cage] * K * 0.001; big = np.linalg.norm(D, axis=2) > 1.0e-5; sh, pt = np.nonzero(big); o = np.lexsort((sh, pt)); sh, pt = sh[o], pt[o]; dl = np.zeros(len(sh), np.dtype([("d", "<i2", 3), ("s", "<u2")])); q = 5e-2 / 32767; assert np.abs(D).max() < 5e-2, np.abs(D).max(); dl["d"] = np.round(D[sh, pt] / q); dl["s"] = sh; put("shape", dl); put("shapes", np.searchsorted(pt, np.arange(len(cage) + 1)).astype(np.uint32)); meta["shapes"] = names
    C = V[cage] * K * 0.001; z, f = V[cage][:, 2], V[cage][:, 1]; jw = ease((z + 168) / 85); put("cage", np.c_[C, jw].astype(f32)); meta["pivot"] = [0.0, 0.078, -0.105]                                # as in build/lips/show.py
    # ---- soft shade: what every point sees of the space round it
    L = clib("vis"); nd = 256; i = np.arange(nd) + 0.5; ph = np.arccos(1 - 2 * i / nd); th = np.pi * (1 + 5**0.5) * i; dirs = np.ascontiguousarray(np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1), f32)       # their space, y forward
    hide_t, hide_v, o_ = [], [], 0
    fi = tris(cast["face_F"]); ne = tris(cast["neck_F"]); hide_v = [cast["face_V"]]; hide_t = [fi, ne]
    if "shirt=off" not in sys.argv and me("wear.collar", "bust") == "bust": hide_v.append(cast["tee_V"]); hide_t.append(tris(cast["tee_F"]) + len(cast["face_V"]))      # collar = "body": somebody whose body brings a collar of its own; the bust's would leave a black band on the neck
    from eye import shapes; import eye as EY
    balls = []
    for q in "LR": x, y, z_, r = cast["eye" + q]; EY.R = r - 0.15; (vi, fi_), (vo, fo) = EY.shapes(48); balls.append((vo, fo, np.array([x, y, z_]), r)); hide_t.append(tris(fo) + sum(len(v) for v in hide_v)); hide_v.append(vo + [x, y, z_])
    hv, ht = np.ascontiguousarray(np.concatenate(hide_v), f32), np.ascontiguousarray(np.concatenate(hide_t), np.int32)
    def see(P, N, lift=0.5): P, N = np.ascontiguousarray(P, f32), np.ascontiguousarray(N, f32); o = np.zeros((len(P), nd), np.uint8); L.seen(P_(hv), len(hv), P_(ht), len(ht), P_(P), P_(N), len(P), P_(dirs), nd, ctypes.c_float(lift), P_(o)); return o.astype(f32)
    mm = lambda s: s * 1000 * K; strands = {k: mm(cast["s_" + k]) for k in ("hair", "beard", "stub", "brow", "lash", "loose") if "s_" + k in cast.files}; say("hair kinds", *strands); cell = 1.5; allp = np.concatenate([strands[k].reshape(-1, 3) for k in ("hair", "beard", "brow") if k in strands]); lo = allp.min(0) - 3; size = np.ceil((allp.max(0) + 3 - lo) / cell).astype(np.int32); grid = np.zeros(tuple(size), f32)
    for k, dia in (("hair", 0.077), ("beard", 0.082), ("brow", 0.058)):
        if k not in strands: continue
        s = strands[k]; ln = np.linalg.norm(np.diff(s, axis=1), axis=2); m = (s[:, 1:] + s[:, :-1]) / 2; g = np.floor((m - lo) / cell).astype(int).reshape(-1, 3); np.add.at(grid, (g[:, 0], g[:, 1], g[:, 2]), (ln * dia).ravel() / cell**3 * 0.75)
    def thick(P, first): P = np.ascontiguousarray(P, f32); o = np.zeros((len(P), nd), f32); L.through(P_(np.ascontiguousarray(grid)), P_(size), P_(np.ascontiguousarray(lo, f32)), ctypes.c_float(cell), P_(P), len(P), P_(dirs), nd, ctypes.c_float(first), P_(o)); return o
    d3 = dirs * K; Y = np.stack([0.282095 * np.ones(nd), 0.488603 * d3[:, 1], 0.488603 * d3[:, 2], 0.488603 * d3[:, 0], 1.092548 * d3[:, 0] * d3[:, 1], 1.092548 * d3[:, 1] * d3[:, 2], 0.315392 * (3 * d3[:, 2] ** 2 - 1), 1.092548 * d3[:, 0] * d3[:, 2], 0.546274 * (d3[:, 0] ** 2 - d3[:, 1] ** 2)], 1)
    ns = meta["ranges"]["skin"][1]; o_ = np.arange(at); Vis = np.ones((at, nd), f32); Vis[:ns] = see(R["P"][:ns], R["N"][:ns]) * np.exp(-thick(R["P"][:ns] + R["N"][:ns] * 0.3, 0.9)); cosl = np.maximum(R["N"] @ dirs.T, 0); tr = 4 * np.pi / nd * (Vis * cosl / np.pi) @ Y; ao = 4 * np.pi / nd * (Vis * cosl).sum(1) / np.pi; say("shade", ao[:ns].min().round(2), ao[:ns].max().round(2))
    # ---- what never changes about a drawn point
    from numpy.lib import recfunctions as rfn
    lip, wet, hid = [np.concatenate([(p["S"] @ X6[p["ids"], k]) for _, p in ps]) for k in (3, 4, 5)]
    thin_ = {}
    for t, off in (("", 0), ("_neck", 1)): thin_[off] = np.asarray(Image.open(art(f"{NAME}{t}_thick.png")).convert("L"), f32) / 255
    def look(im, uv): h, w = im.shape; return im[np.clip(((1 - uv[:, 1]) * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]
    isneck = np.zeros(at, bool); isneck[np.unique(skin["quads"][neck])] = True; uv = R["uv"].copy(); uv[isneck, 0] -= 1; thin = np.where(isneck, look(thin_[1], uv), look(thin_[0], uv)); thin[ns:] = 0
    fx = np.zeros(at, np.dtype([("uv", "<f4", 2), ("sh", "<f2", 9), ("more", "u1", 4), ("hand", "i1", 2)])); fx["uv"] = np.c_[uv[:, 0], 1 - uv[:, 1]]; fx["sh"] = tr; fx["more"] = np.clip(np.stack([thin, wet, hid, ao], 1) * 255 + 0.5, 0, 255); tau = np.zeros(at)                                                      # how thick the hair stands right over the skin, which no shadow picture is fine enough for
    for k in np.arange(0.4, 4.0, 0.4): g = np.floor((R["P"][:ns] + R["N"][:ns] * k - lo) / cell).astype(int).clip(0, size - 1); tau[:ns] += grid[g[:, 0], g[:, 1], g[:, 2]] * 0.4
    say("under hair", np.percentile(1 - np.exp(-tau[:ns]), [50, 75, 90, 99]).round(2)); fx["hand"] = np.stack([np.round(127 * (1 - np.exp(-tau))), np.where(isneck, 1, 0)], 1)
    if "teeth_C" in cast: a, n_ = meta["ranges"]["teeth"]; fx["more"][a:a + n_, :3] = np.clip(np.sqrt(np.clip(cast["teeth_C"][cKDTree(cast["teeth_V"]).query(R["P"][a:a + n_])[1]], 0, 1)) * 255 + 0.5, 0, 255)      # each tooth's own colour, as a root
    put("fixed", fx)             # hand: mirrored too
    # ---- eyes: the clear skin over the ball, in the eye's own space
    ev, et = [], []
    for vo, fo, c_, r in balls: et.append(tris(fo) + sum(len(v) for v in ev)); ev.append(np.c_[vo * K * 0.001, np.zeros(len(vo))])
    put("ball", np.concatenate(ev).astype(f32)); t = np.concatenate(et); put("ballindex", t.astype(np.uint32)); meta["balls"] = [dict(at=(c_ * K * 0.001).tolist(), r=r * 0.001, count=len(vo), first=int(k * len(vo))) for k, (vo, fo, c_, r) in enumerate(balls)]; meta["iris"] = dict(R=(balls[0][3] - 0.15) * 0.001, iris=EY.IRIS * 0.001, pupil=EY.PUPIL * 0.001, span=EY.SPAN * 0.001)
    # the lids' own lips, which the eye measures its shade and its water line from
    lid = []
    for k, (vo, fo, c_, r) in enumerate(balls):
        P = R["P"][:ns]; d = np.linalg.norm(P - c_, axis=1); m = np.where((d > r - 0.6) & (d < r + 1.6) & (P[:, 1] > c_[1] + 2) & (np.abs(P[:, 0] - c_[0]) < 17))[0]; mid = np.array([np.median(P[m][np.abs(P[m, 0] - x) < 2.5][:, 2]) if (np.abs(P[m, 0] - x) < 2.5).any() else 0 for x in P[m, 0]]); up = P[m, 2] > mid
        for u in (True, False):
            q = m[up == u]; bins = np.digitize(P[q, 0], np.linspace(P[m, 0].min(), P[m, 0].max(), 49)); pick = [q[bins == b][np.argmin((P[q[bins == b], 2]) * (1 if u else -1))] for b in range(1, 49) if (bins == b).any()]; pick = (pick * 48)[:48] if len(pick) < 48 else pick[:48]; lid.append(sorted(pick, key=lambda i: P[i, 0]))
    put("lids", np.array(lid, np.uint32).ravel()); say("lids", [np.round(R["P"][l][::12], 1).tolist() for l in lid[:2]])
    # the ring of the lips, which the teeth see the world through
    from facekit import LM
    sk = cKDTree(R["P"][:ns]); ring = [int(sk.query(V[LM[i]])[1]) for i in range(60, 68)]; put("lips", np.array(ring, np.uint32)); say("lip ring", R["P"][ring].round(1).tolist())
    # ---- hair: fewer strands, thicker, in patches so that the far side can be left out; each lies in the frame of the skin under its root
    rng = np.random.default_rng(3); face = R["P"][:ns]; bone = np.stack([R["T"][:ns], np.cross(R["N"][:ns], R["T"][:ns]), R["N"][:ns]], 1); q5 = 0.03 / 32767; groups, points, roots = [], [], []
    KINDS = dict(hair=(80000, 12, 0.045, 0.032), beard=(26300, 10, 0.052, 0.030), stub=(4500, 3, 0.038, 0.024), brow=(9999, 7, 0.048, 0.010), lash=(9999, 8, 0.050, 0.006), loose=(9999, 30, 0.036, 0.012))
    if me("hair.style") == "locks": KINDS["hair"] = (999999, 30, 0.045, 0.032)          # long hair needs them all, and more points
    KINDS = {k: (me(f"hair.strands.{k}", v[0]), me(f"hair.points.{k}", v[1]), me(f"hair.root.{k}", v[2]), me(f"hair.tip.{k}", v[3])) for k, v in KINDS.items()}      # how many, points each, half as thick at the root and at the tip in mm
    from scipy.cluster.vq import kmeans2
    for kind, (n, (take, k, r0, r1)) in enumerate(KINDS.items()):       # `kind` is a place in the engine's own list, so somebody without a beard leaves a gap and nothing moves up
        if n not in strands: continue
        s = strands[n]; full = len(s); s = s[rng.permutation(full)[:take]]; g = s.shape[1]; w = np.linspace(0, g - 1, k); i = np.minimum(w.astype(int), g - 2); u = (w - i)[None, :, None]; s = s[:, i] * (1 - u) + s[:, i + 1] * u; root = sk.query(s[:, 0])[1]
        near = np.einsum("nij,nkj->nki", bone[root], s - face[root][:, None]); reach = max(30.0, float(np.ceil(np.abs(near).max() / 10) * 10)); q5 = reach * 0.001 / 32767
        N_ = R["N"][root]; v = see(s.reshape(-1, 3), np.repeat(N_, k, 0), 0.7) if n != "stub" else np.ones((len(s) * k, nd), f32); tau = thick(s.reshape(-1, 3), 1.0 if n in ("hair", "beard") else 1.6); coat = tones(n, np.zeros(1, np.uint32))[1]; v = v * np.exp(-tau * (0.8 * (1 - 0.6 * coat) if coat else 0.8)); sh4 = 4 * np.pi / nd * v @ Y[:, :4] / np.array([3.545, 2.047, 2.047, 2.047]); sh4 = sh4.reshape(len(s), k, 4)          # 1 and up to 1 for an open sky
        ncl = {"hair": 72, "beard": 28}.get(n, 2); lab = kmeans2(s[:, 0] + N_ * 12, ncl, seed=1, minit="++")[1]; o = np.argsort(lab, kind="stable"); s, near, root, sh4, lab, N_ = s[o], near[o], root[o], sh4[o], lab[o], N_[o]
        for c_ in range(ncl):
            m = np.where(lab == c_)[0]
            if len(m) == 0: continue
            ax = unit(N_[m].mean(0)); mid = s[m].reshape(-1, 3).mean(0); groups.append(dict(kind=kind, first=int(sum(len(x) for x in roots) + m[0]), count=len(m), points=int(sum(len(x) for x in points) + m[0] * k), axis=(ax * K).tolist(), spread=float((N_[m] @ ax).min()), at=(mid * K * 0.001).tolist(), r=float(np.linalg.norm(s[m].reshape(-1, 3) - mid, axis=1).max() * 0.001)))
        pp = np.zeros(len(s) * k, np.dtype([("p", "<i2", 3), ("t", "<u2"), ("sh", "i1", 4)])); pp["p"] = np.round(near.reshape(-1, 3) * 0.001 / q5); pp["t"] = np.tile(np.linspace(0, 65535, k), len(s)); pp["sh"] = np.clip(np.round(sh4.reshape(-1, 4) * 127), -127, 127); rr = np.zeros(len(s), np.dtype([("v", "<u4"), ("rnd", "<u4")])); rr["v"] = root; rr["rnd"] = rng.integers(0, 2**32, len(s), dtype=np.uint64); low16 = rr["rnd"] & 0xffff; rr["rnd"] = (rr["rnd"] & 0xffff0000) | tones(n, low16)[0]          # light hair lets light through to the next: the coat is not as dark inside
        points.append(pp); roots.append(rr); meta.setdefault("hair", {})[n] = dict(points=k, strands=len(s), full=full, r=[r0 * 0.001, r1 * 0.001], **({} if reach == 30 else dict(reach=reach * 0.001))); say("  hair", n, len(s), "x", k)
    # points of different kinds have their own run lengths: `points` counts from the start of the whole list
    put("strand", np.concatenate(points)); put("root", np.concatenate(roots)); meta["groups"] = groups
    # ---- things that are stiff: glasses on the head, the shirt on the body
    sv, si, m_ = [], [], 0; meta["stiff"] = {}
    for k, n in enumerate(("wire", "tip", "pad", "lens", "tee")):
        if n != "tee" and f"g_{n}_V" not in cast.files: continue
        g = "tee" if n == "tee" else "g_" + n; v, f = cast[g + "_V"].astype(float), cast[g + "_F"].copy()
        if n == "lens": q = v[f].mean(1)[:, 0] < 0; f[q] = f[q][:, ::-1]
        no = normals(v, f)
        if n == "tee" and "hair" in strands and strands["hair"][..., 2].min() < v[:, 2].max():          # hair falls over it: the cloth, which is only a stand-in, gives way
            if (no * (v - v.mean(0)) * [1, 1, 0]).sum(1).mean() < 0: no = -no
            hp = strands["hair"][:, 2:].reshape(-1, 3); hp = hp[hp[:, 2] < v[:, 2].max() + 5]; sink = np.zeros(len(v))
            for i, near_ in enumerate(cKDTree(hp).query_ball_point(v, 12.0)):
                if near_: q_ = hp[near_] - v[i]; h_ = q_ @ no[i]; h_ = h_[np.linalg.norm(q_ - h_[:, None] * no[i], axis=1) < 5]; sink[i] = np.clip(2.0 - h_.min(), 0, 12) if len(h_) else 0
            from scipy.ndimage import gaussian_filter as gf, maximum_filter as mf; ring_ = sink.reshape(-1, 192); ring_ = gf(mf(ring_, (1, 5), mode=("nearest", "wrap")), (0.8, 3), mode=("nearest", "wrap")); ring_ *= ease((np.arange(len(ring_)) - 5.0) / 4.0)[:, None]; sink = ring_.ravel(); d_, j_ = sk.query(v); sink = np.minimum(sink, np.maximum(((v - face[j_]) * R["N"][j_]).sum(1) - 0.6, 0))          # the collar itself stays where it is
            v = v - no * sink[:, None]; no = normals(v, f)
        if n == "lens" and no[:, 1].mean() < 0: no = -no
        if n == "tee" and (no * (v - v.mean(0)) * [1, 1, 0]).sum(1).mean() < 0: no = -no
        if n in ("wire", "tip", "pad"):                                 # outwards: away from the middle of the tube round each point
            near = cKDTree(v).query(v, k=24)[1]; no = no * np.where((no * (v - v[near].mean(1))).sum(1).sum() < 0, -1, 1)
        x = np.zeros(len(v), np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("t", "<f2", 2)])); x["p"] = v * K * 0.001; x["n"][:, :3] = np.round(no * K * 127); x["n"][:, 3] = k
        if n == "lens": c = np.array([np.sign(v[:, 0]) * 34.2, v[:, 0] * 0 - 4.2]).T; x["t"] = v[:, [0, 2]] - c
        t = tris(f)[:, [0, 2, 1]]; meta["stiff"][n] = [3 * sum(len(a) for a in si), 3 * len(t)]; si.append(t + m_); sv.append(x); m_ += len(v)
    put("stiff", np.concatenate(sv)); put("stiffindex", np.concatenate(si).astype(np.uint32))
    # ---- the rain on the face, from people/wet.py: standing drops, drops that hang in the hair, and the tracks of those that ran
    import os
    wz = np.load(src(f"{NAME}_wet.npz")) if src(f"{NAME}_wet.npz").exists() else None; st3 = tri[:draws["skin"][1] // 3]; fr = lambda v, d: np.einsum("nij,nj->ni", bone[v], d)
    dt = np.dtype([("v", "<u4"), ("p", "<f4", 3), ("r", "<f4", 3), ("up", "<f4", 3)]); dr = np.zeros(0, dt); run, ri = np.zeros(0, np.dtype([("v", "<u4"), ("p", "<f4", 3), ("n", "<f4", 3)])), np.zeros((0, 3), np.uint32)
    if wz is not None:
        from scipy.sparse.csgraph import connected_components
        both = []
        for n in ("drop", "hang"):
            V_, F_, A_ = wz[n + "_V"].astype(float), wz[n + "_F"], wz[n + "_at"]; e = np.r_[F_[:, :2], F_[:, 1:3], F_[:, 2:4]]; c_, lb = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V_), len(V_))), False); one = np.zeros(c_, dt); cnt = np.bincount(lb); av = lambda a: np.stack([np.bincount(lb, a[:, k], c_) for k in range(3)], 1) / cnt[:, None]
            mid, base = av(V_), av(A_.astype(float)); v = sk.query(base)[1]; d = V_ - mid[lb]; q = fr(v[lb], d); ext = np.stack([np.maximum.reduceat(np.abs(q[np.argsort(lb, kind="stable"), k]), np.r_[0, np.cumsum(cnt)[:-1]]) for k in range(3)], 1)
            one["v"] = v; one["p"] = fr(v, mid - face[v]) * 0.001; one["r"] = ext * 0.001; one["up"] = fr(v, np.tile([0.0, 0, 1], (c_, 1))); both.append(one[np.argsort(-ext.max(1))])
        dr = np.concatenate(both); meta["wet"] = [len(both[0]), len(both[1])]
        V_, F_ = wz["run_V"].astype(float), wz["run_F"]; v = sk.query(wz["run_at"])[1]; no = normals(V_, F_); no *= np.sign((no * R["N"][v]).sum(1).mean()); run = np.zeros(len(V_), run.dtype); run["v"] = v; run["p"] = fr(v, V_ - face[v]) * 0.001; run["n"] = fr(v, no); ri = tris(F_).astype(np.uint32)
        say("wet", meta["wet"], np.percentile(dr["r"].max(1) * 1000, [5, 50, 95]).round(2), "mm; tracks", len(V_))
    put("drop", dr); put("run", run); put("runindex", ri)
    calm = {a + s: v for a, v in me("rest", {}).items() if a.startswith(("eyeBlink", "eyeSquint", "brow", "cheek")) for s in (("",) if a in names else ("_L", "_R"))}
    if calm: meta["rest"] = calm          # how somebody's face hangs when nothing moves it; the gaze and the mouth are left to the voice
    if me("hair.colour"): meta["dye"] = [*me("hair.colour"), me("hair.gloss", 0.38)]          # what the engine colours the hair with; without it, black
    meta.update(points=at, cage=len(cage), draws=draws, arrays=table); (OUT / "face.bin").write_bytes(b"".join(blob)); say("face.bin", round((OUT / "face.bin").stat().st_size / 1e6, 1), "MB")
    # ---- the skin's pictures
    pics = {}
    if "maps" not in skip:
        from skin import raster
        B3 = np.cross(R["N"], R["T"]); up1 = lambda a: a.reshape(-1, a.shape[-1])
        def half(a): return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) * 0.25
        def slopes(h, w, q, uvq):
            """mm of height -> how steeply it climbs along the skin's own two directions."""
            t = tris(q); at_, i = raster(t, uvq, np.hstack([R["P"], R["N"], R["T"]])[:ns].astype(f32), w, w); on = (i >= 0).reshape(w, w); A_ = at_.reshape(w, w, 9); P, N, T = A_[..., :3], unit(A_[..., 3:6]), A_[..., 6:]; T = unit(T - N * (T * N).sum(-1, keepdims=True)); B = np.cross(N, T); g = lambda a, ax: np.gradient(a, axis=ax); Px, Py = g(P, 1), g(P, 0); X, Y_ = np.cross(Py, N), np.cross(N, Px); det = (N * np.cross(Px, Py)).sum(-1); safe = np.where(np.abs(det) < 1e-7, 1, det); out = []
            from scipy.ndimage import binary_erosion
            good = binary_erosion(on, iterations=2)
            for one in h: G = (X * g(one, 1)[..., None] + Y_ * g(one, 0)[..., None]) / safe[..., None]; s = np.stack([(G * T).sum(-1), (G * B).sum(-1)], -1); s[~good | (np.abs(det) < 1e-7)] = 0; out.append(np.clip(s, -2.5, 2.5).astype(f32))
            return out, on
        jobs = []
        def ladder(tag, levels, *args):
            fs = []
            for k, a in enumerate(levels): p = TMP / f"{NAME}-{tag}-{k}.png"; Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, compress_level=1); fs.append(str(p))
            jobs.append(["xcrun", "TextureConverter", "--build_mips", "--compression_format=ASTC4x4", "--compression_quality=Production", "--wrap_mode=Clamp", *args, f"--output={OUT / tag}.ktx", *fs]); pics[tag] = len(levels)
        lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
        for tag, qs in (("skin", skin["quads"][~neck]), ("neck", skin["quads"][neck])):
            nm = NAME + ("" if tag == "skin" else "_neck"); uvq = R["uv"][:ns] - [0.0 if tag == "skin" else 1.0, 0.0]; h = np.load(src(f"{nm}_height.npy")) if src(f"{nm}_height.npy").exists() else np.asarray(Image.open(art(f"{nm}_height.png")), f32) / 65535 - 0.5
            size_ = 4096 if tag == "skin" else 2048
            if size_ < h.shape[0]: h = half(h)
            (s,), on = slopes([h], size_, qs, uvq); ro = np.asarray(Image.open(art(f"{nm}_rough.png")).convert("L"), f32) / 255; co = lin(np.asarray(Image.open(art(f"{nm}_color.png")).convert("RGB"), f32) / 255)
            if size_ < ro.shape[0]: ro, co = half(ro), half(co)
            say(tag, "steepness", np.abs(s[on]).mean().round(3), "rough", ro[on].mean().round(3)); ss, a4, L_c, L_s = (s**2).sum(-1), ro**4, [], []
            while True:                                                 # smaller copies: what the bumps can no longer show becomes gloss that is less sharp
                var = np.maximum(ss - (s**2).sum(-1), 0); L_c.append(srgb(co)); nn = s / np.sqrt(1 + (s**2).sum(-1, keepdims=True)); L_s.append(np.dstack([nn * 0.5 + 0.5, np.minimum(a4 + np.minimum(var, 0.25), 1) ** 0.25]))
                if len(s) <= 4: break
                s, ss, a4, co = half(s), half(ss), half(a4), half(co)
            ladder(tag + "-c", L_c, "--srgb_format", "--gamma_in=sRGB", "--gamma_out=sRGB"); ladder(tag + "-s", L_s, "--channel_weighting=Linear")
            if tag == "skin":
                cr = [art(f"{NAME}_crease_{k}.png") for k in ("brow", "frown", "eye", "mouth")]
                if all(p.exists() for p in cr):
                    hs = [np.asarray(Image.open(p), f32) / 65535 - 0.5 for p in cr]; hs = [half(a) if len(a) == 4096 else a for a in hs]; ss4, _ = slopes(hs, 2048, qs, uvq)
                    for k, (a, b) in enumerate(((0, 1), (2, 3))):
                        m = np.dstack([ss4[a], ss4[b]]); L4 = []
                        while True:
                            L4.append(m * 0.4 + 0.5)
                            if len(m) <= 4: break
                            m = half(m)
                        ladder(f"crease{k}", L4, "--channel_weighting=Linear", "--alpha_mode=Preserve")
        im = lin(np.asarray(Image.open(art(f"eye_{me('eyes.colour', 'dark')}.png")).convert("RGB"), f32) / 255); L_e = []
        if me("eyes.lower"):                                            # the clear skin gathers the light from above on the lower half of the iris: without it pale eyes look dark from two metres
            n_ = len(im); yy, xx = (np.mgrid[0:n_, 0:n_] + 0.5) / n_ * 2 * EY.SPAN - EY.SPAN; r_ = np.hypot(xx, yy); iris_ = ease((r_ - EY.PUPIL + 0.05) / 0.4) * ease((EY.IRIS + 0.1 - r_) / 0.7); im = im * (1 + me("eyes.lower") * (0.25 + 0.75 * ease((yy + 1.5) / 5.0)) * iris_)[..., None].astype(f32)
        while True:
            L_e.append(srgb(im))
            if len(im) <= 4: break
            im = half(im)
        ladder("eye", L_e, "--srgb_format", "--gamma_in=sRGB", "--gamma_out=sRGB")
        for j, r_ in zip(jobs, ThreadPoolExecutor(3).map(lambda j: subprocess.run(j, capture_output=True, text=True), jobs)): say(Path([x for x in j if x.startswith("--output")][0][9:]).name, "ok" if r_.returncode == 0 else (r_.stdout + r_.stderr)[-400:])
    meta["pictures"] = [p.stem for p in sorted(OUT.glob("*.ktx"))]; (OUT / "face.json").write_text(json.dumps(meta, separators=(",", ":"))); say("done", round(sum(f.stat().st_size for f in OUT.iterdir()) / 1e6, 1), "MB")


if __name__ == "__main__": main()
