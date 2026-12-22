"""Everything the engine needs. hands/export.py WHO [maps] -> packs/city/things/hands_WHO: hands.bin, hands.json, color.ktx, shape.ktx, more.ktx
The mesh is every second point of the sculpt (about 28,000 triangles a hand); what that loses is in the shape map. SMALL=1 also writes half-size pictures."""
import json, os, subprocess, sys, time
from pathlib import Path
from PIL import Image
from scipy.ndimage import gaussian_filter
sys.path.insert(0, str(Path(__file__).parent)); from paint import *; import sleeve; import props
Image.MAX_IMAGE_PIXELS = None


def grid_quads(G): return np.stack([G[:, :-1, :-1], G[:, :-1, 1:], G[:, 1:, 1:], G[:, 1:, :-1]], -1).reshape(-1, 4)


def ring(F, n, k=6):
    """The points round each point, in order, so its way of facing can be worked out from where they are."""
    nxt = [dict() for _ in range(n)]
    for a, b, c, d in F:
        for p, q, r in ((a, b, d), (b, c, a), (c, d, b), (d, a, c)): nxt[p][q] = r
    o = np.zeros((n, k), np.uint32)
    for i, m in enumerate(nxt):
        if not m: o[i] = i; continue
        s = [q for q in m if q not in m.values()]; q = s[0] if s else next(iter(m)); c = [q]
        while len(c) < k and c[-1] in m and m[c[-1]] != c[0]: c.append(m[c[-1]])
        closed = c[-1] in m and m.get(c[-1]) == c[0]; o[i] = (c + [c[0] if closed else c[-1]] * k)[:k]
    return o


def facing(P, r): q = P[r] - P[:, None]; n = np.zeros_like(P); [n.__iadd__(np.cross(q[:, i], q[:, (i + 1) % r.shape[1]])) for i in range(r.shape[1])]; return unit(n + 1e-12)


def feel(P, N, R, th, d, used):
    """How much light comes through, how tightly it curves, and which joint wrinkles it."""
    q = P[R] - P[:, None]; k = np.clip(-2 * (q * N[:, None]).sum(-1) / ((q ** 2).sum(-1) + 1e-9), 0, 1).mean(1)
    for _ in range(4): k = 0.4 * k + 0.6 * k[R].mean(1)
    W, V = d["W"][used], P; best, near = np.zeros(len(P), int), np.zeros(len(P))
    for j in range(5, 19):
        z = (V - d["J"][j]) @ d["R"][j]; w = np.exp(-(z[:, 2] / 9) ** 2) * np.clip((W[:, j] + W[:, PARENT[j]] - 0.5) * 5, 0, 1); m = w > near; best[m], near[m] = j, w[m]
    print("curve", np.percentile(k, [5, 50, 95]).round(3), "through", np.percentile(th, [5, 50, 95]).round(2)); return np.stack([np.clip(th, 0, 1) * 255, np.clip(k * 425, 0, 255), best, near * 255], 1).astype(np.uint8)


def ways(st, T4, P, ids, N, R):
    """At each drawn point, which way the picture's two sides run over the skin, written in the edges to its first two neighbours."""
    Q, a = P[ids], T4; e1, e2 = Q[a[:, 1]] - Q[a[:, 0]], Q[a[:, 2]] - Q[a[:, 0]]; u1, u2 = st[a[:, 1]] - st[a[:, 0]], st[a[:, 2]] - st[a[:, 0]]; det = u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]; tu, tv = (e1 * u2[:, 1:] - e2 * u1[:, 1:]) / det, (e2 * u1[:, :1] - e1 * u2[:, :1]) / det; w = np.linalg.norm(np.cross(e1, e2), axis=1)[:, None]; o = []
    a0, a1 = P[R[ids, 0]] - Q, P[R[ids, 1]] - Q; n = N[ids]; flat = lambda v: v - (v * n).sum(1, keepdims=True) * n; a0, a1 = flat(a0), flat(a1); aa, ab, bb = (a0 * a0).sum(1), (a0 * a1).sum(1), (a1 * a1).sum(1); dd = aa * bb - ab * ab
    for t in (tu, tv): m = np.zeros_like(Q); [np.add.at(m, a[:, k], unit(t) * w) for k in range(3)]; m = unit(flat(m) + 1e-12); x, y = (m * a0).sum(1), (m * a1).sum(1); o.append(np.stack([(x * bb - y * ab) / dd, (y * aa - x * ab) / dd], 1)); o.append(m)
    return np.c_[o[0], o[2]], o[1], o[3]


def maps(who, d, keep, uv, dst, Nk, Tk, Bk):
    """Nk, Tk, Bk: at the drawn points of every sheet (5 x 5), how the engine will face them and lay the picture on them."""
    size = 4096; V, G, F = d["V"], d["G"], d["F"]; Nf = tangent(V, G)[0]; Gk = G[keep]; nq = len(keep)
    def fine(a): o = np.zeros((nq, 9, 9, 3), np.float32); o[:, ::2, ::2] = a; o[:, 1::2, ::2] = (o[:, :-1:2, ::2] + o[:, 2::2, ::2]) / 2; o[:, :, 1::2] = (o[:, :, :-1:2] + o[:, :, 2::2]) / 2; return o
    c = np.concatenate([V[Gk], Nf[Gk], fine(Nk), fine(Tk), fine(Bk)], -1).astype(np.float32); I = np.arange(nq * 81).reshape(nq, 9, 9); at, ids = raster(grid_quads(I), uv.reshape(-1, 2), c.reshape(-1, 15), size); on = (ids >= 0).reshape(size, size); at = at.reshape(size, size, 15); P, nf, nc, tu, tv = at[..., :3], *(unit(at[..., k:k + 3] + 1e-12) for k in (3, 6, 9, 12))
    from scipy.ndimage import binary_erosion; ok = binary_erosion(on, iterations=2)[..., None]; dx, dy = np.gradient(P, axis=1), np.gradient(P, axis=0); dot = lambda a, b: (a * b).sum(-1); E_, F_, G_ = dot(dx, dx), dot(dx, dy), dot(dy, dy); D_ = np.maximum(E_ * G_ - F_ * F_, 1e-9); e, f, g, dd = dot(tu, tu), dot(tu, tv), dot(tv, tv), None; dd = np.maximum(e * g - f * f, 0.05); out = []
    for tag in ("h", "h2"):
        h = np.load(MAPS / f"{who}_{tag}.npy").astype(np.float32); hx, hy = np.gradient(h, axis=1), np.gradient(h, axis=0); grad = ((hx * G_ - hy * F_) / D_)[..., None] * dx + ((hy * E_ - hx * F_) / D_)[..., None] * dy; n = unit(nf - grad * ok); k = dot(n, nc).clip(0.3); q = n / k[..., None] - nc; x, y = dot(q, tu), dot(q, tv); s = np.stack([(x * g - y * f) / dd, (y * e - x * f) / dd], -1) * ok; s[~np.isfinite(s)] = 0; out.append(np.clip(s, -1.6, 1.6).astype(np.float32))
    s = np.concatenate(out, -1); print("slopes", np.abs(s[ok[..., 0]]).mean(0).round(3), "clipped", round(float((np.abs(s[ok[..., 0]]) > 1.55).mean()) * 100, 2), "%")
    load = lambda t: np.asarray(Image.open(MAPS / f"{who}_{t}.png"), np.float32) / 255; more = np.stack([load("rough"), 0.5 * (load("cavity") + load("cavity2")), load("tight"), load("nail")], -1); lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055); half = lambda a: (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) * 0.25; tmp = OUT / "tmp"; tmp.mkdir(exist_ok=True); jobs = []
    def ladder(tag, a, *args, first=0, enc=lambda a: a):
        fs = []
        for i in range(12 - first): p = tmp / f"{who}-{tag}-{i}.png"; b = (np.clip(enc(a), 0, 1) * 255 + 0.5).astype(np.uint8); Image.fromarray(b).save(p, compress_level=1); fs.append(str(p)); a = half(a)
        jobs.append(["xcrun", "TextureConverter", "--build_mips", "--compression_format=ASTC4x4", "--compression_quality=Production", "--wrap_mode=Clamp", *args, f"--output={dst / tag}.ktx", *fs])
    ladder("color", lin(load("color")[..., :3]), "--srgb_format", "--gamma_in=sRGB", "--gamma_out=sRGB", enc=srgb); ladder("shape", s, "--channel_weighting=Linear", enc=lambda a: a / 3.2 + 0.5); ladder("more", half(more), "--channel_weighting=Linear", first=1)
    for j in jobs: r = subprocess.run(j, capture_output=True, text=True); print(Path([a for a in j if a.startswith("--output")][0]).name, r.returncode, (r.stdout + r.stderr)[-300:].strip() if r.returncode else "")


if __name__ == "__main__":
    who = asked(); t0 = time.time(); dst = PACK / f"hands_{who}"; dst.mkdir(parents=True, exist_ok=True); d = dict(np.load(OUT / f"rig_{who}.npz")); b = np.load(OUT / f"bake_{who}.npz"); u = np.load(MAPS / f"{who}_uv.npz"); keep, uv = u["keep"], u["uv"]
    G, V = d["G"][:, ::2, ::2], d["V"]; F = grid_quads(G); used, inv = np.unique(F, return_inverse=True); F = inv.reshape(F.shape); g = np.full(len(V), -1); g[used] = np.arange(len(used)); G = g[G]; P = V[used]; n = len(P); R = ring(F, n)
    N = facing(P, R); sg = np.median((N * tangent(V, d["G"])[0][used]).sum(1)); print("points", n, "facing agrees", round(float(sg), 3)); R = R if sg > 0 else R[:, ::-1]
    thin = np.asarray(Image.open(MAPS / f"{who}_thin.png"), np.float32) / 255
    k = G[keep]; q = uv[:, ::2, ::2]; ids = k.reshape(-1); st = q.reshape(-1, 2).astype(np.float32); key = np.c_[ids, np.round(st * 65535).astype(int)]; _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True); back = back.reshape(k.shape); Q = grid_quads(back); T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    c = V[used][ids[first]][T[:, :]]; tn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); ref = tangent(V, d["G"])[0][used][ids[first]][T[:, 0]]; flip = np.median((tn * ref).sum(1)) < 0; T = T[:, ::-1] if flip else T; c4 = back[:, ::2, ::2]; Q4 = grid_quads(c4); T4 = np.concatenate([Q4[:, [0, 1, 2]], Q4[:, [0, 2, 3]]]); T4 = T4[:, ::-1] if flip else T4
    def order(T):                                                                # neighbours in space are drawn together: kinder to the chip
        m = P[ids[first]][T].mean(1); z = ((m - m.min(0)) / np.ptp(m, axis=0).max() * 63).astype(int); code = sum((((z[:, a] >> i) & 1) << (3 * i + a)) for i in range(6) for a in range(3)); return T[np.argsort(code, kind="stable")]
    T, T4 = order(T), order(T4); tx = (st[first] * [4095, -4095] + [0, 4095]).astype(int).clip(0, 4095); drawn = np.zeros(len(first), np.dtype([("base", "<u4"), ("uv", "<u2", 2), ("way", "<f2", 4)])); sf = st[first].astype(float) * [1, -1] + [0, 1]; way, Tu, Tv = ways(sf, T, P, ids[first], N * np.sign(sg), R); drawn["way"] = way; print("ways", np.abs(way).max().round(1))
    if "maps" in sys.argv: maps(who, d, keep, uv, dst, (N * np.sign(sg))[k], Tu[back], Tv[back])
    elif not (dst / "color.ktx").exists() or (dst / "color.ktx").stat().st_mtime < (MAPS / f"{who}_color.png").stat().st_mtime: print("ATTENTION: the skin was painted after the pictures in this pack were made. Run it again with the word maps")
    drawn["base"] = ids[first]; drawn["uv"] = np.round(np.c_[st[first][:, 0], 1 - st[first][:, 1]].clip(0, 1) * 65535); th = np.zeros(n); th[ids[first]] = thin[tx[:, 1], tx[:, 0]]
    slot, delta, bi, bw = b["slot"][used], b["delta"][used], b["bi"][used], b["bw"][used]; from scipy.spatial import cKDTree
    base = np.zeros(n, np.dtype([("p", "<f4", 3), ("sky", "<f4"), ("bone", "u1", 4), ("weight", "u1", 4), ("ring", "<u4", 6), ("feel", "u1", 4)])); base["feel"] = feel(P, N * np.sign(sg), R, th, d, used); base["p"] = P * 0.001; base["sky"] = b["sky"][used]; base["bone"] = bi; w = np.round(bw * 255).astype(int); w[:, 0] += 255 - w.sum(1); base["weight"] = w; base["ring"] = R
    m = slot.shape[1]; fix = np.zeros(n, np.dtype([("id", "u1", 8), ("d", "<f2", (8, 2, 3))])); fix["id"][:, :m] = slot; fix["d"][:, :m] = delta; left = np.zeros((len(b["names"]), n, 4), np.float16); left[..., :3] = b["left"][:, used]; left[..., 3] = b["dim"][:, used]; left[[str(x) == "press" for x in b["names"]], :, 3] = b["sky"][used]
    clips = np.load(OUT / f"clips_{who}.npz", allow_pickle=True); info = json.loads(str(clips["info"])); grips = json.load(open(OUT / f"grip_{who}.json")); names = [str(x) for x in b["names"]]; frames, table, at = [], [], 0
    for c_ in clips["names"]:
        c_ = str(c_); hs = [clips[f"{c_}_{i}"] for i in range(2) if f"{c_}_{i}" in clips]; m = info[c_]; e = dict(name=c_, first=at, count=len(hs[0]), hands=len(hs), side=m.get("side", "right"), loop=m.get("loop", False), scrub=m.get("scrub", False), a=names.index(m["a"]) if m.get("a") in names else -1, b=names.index(m["b"]) if m.get("b") in names else -1, act=m.get("act", ""), out=m.get("out", 0.42), touch=m.get("touch"), elbow=m.get("elbow"), zoom=m.get("zoom")); table.append(e); frames += [h.astype(np.float32) for h in hs]; at += sum(len(h) for h in hs)
    # the sleeve, made to measure, and what the hands hold
    from still import to_arm; from types import SimpleNamespace as NS; f = NS(V=V, J=d["J"], R=d["R"]); parts = props.sleeve_parts(sleeve, lambda v, k: to_arm(f, v, k), who, b, V, d); shut = np.ones(n)
    if parts:                                                                    # the cuff keeps light from the wrist
        from bake import open_sky; v, t = parts["sleeve"]; near = np.where(P[:, 2] < 40)[0]; me = (V, np.stack([d["G"][:, :-1:2, :-1:2], d["G"][:, :-1:2, 2::2], d["G"][:, 2::2, 2::2], d["G"][:, 2::2, :-1:2]], -1).reshape(-1, 4)); q = np.c_[t, t[:, 2]]; No = N * np.sign(sg); a = open_sky(P[near], No[near], [me]); c = open_sky(P[near], No[near], [me, (v["p"] * 1000.0, q)]); shut[near] = np.clip(c / np.maximum(a, 0.02), 0, 1); print("cuff", shut.min().round(2)); base["sky"] *= shut; left[..., 3] = left[..., 3] * shut
    goods = {**props.goods(), **(props.bench() if PEOPLE[who]['set'] == 'player' else {}), **(dict(plaster=props.plaster(d, PEOPLE[who]['plaster'])) if 'plaster' in PEOPLE[who] else {})}
    vs, ts, runs = [], [], {}; nv = nt = 0
    for nm, (v, t) in {**parts, **goods}.items(): runs[nm] = [nt * 3, len(t) * 3]; vs.append(v); ts.append(t + nv); nv += len(v); nt += len(t)
    arrays = dict(base=base, fix=fix, left=left, drawn=drawn, list=T.astype("<u4"), list4=T4.astype("<u4"), frames=np.concatenate(frames), stuff=np.concatenate(vs), stufflist=np.concatenate(ts).astype("<u4"), thumb=np.asarray(clips["thumb"], np.float32), thumb2=np.asarray(clips["thumb2"], np.float32)); blob, runs_ = b"", {}
    for nm, a in arrays.items(): blob += b"\0" * (-len(blob) % 256); runs_[nm] = dict(at=len(blob), bytes=a.nbytes, count=len(a) if nm not in ("list", "list4", "stufflist") else a.size); blob += a.tobytes()
    (dst / "hands.bin").write_bytes(blob); B = Bends(d["J"], d["R"], dict(zip(DIG, d["tip"]))); rest = [list(map(float, B.rest[q])) for q in DIG]
    json.dump(dict(who=who, points=n, joints=d["J"].tolist(), axes=[r.T.tolist() for r in d["R"]], tips=d["tip"].tolist(), parent=PARENT, rest=rest, half=b["half"].tolist(), full=b["full"].tolist(), grips=names, holds={k: dict(R=A(v["R"]).T.tolist(), at=v["at"]) for k, v in grips.items()}, clips=table, stuff=runs, arrays=runs_, thumbX=[-26.0, 26.0, 5], thumbY=[-52.0, 40.0, 6], wideY=[-62.0, -4.0, 6], read=json.loads(str(clips["read"])) or None, width=41), open(dst / "hands.json", "w"), separators=(",", ":"))
    print("wrote", dst, round(len(blob) / 1e6, 1), "MB;", len(T), "triangles a hand,", len(T4), "cheaper;", {k: v[1] // 3 for k, v in runs.items()}, round(time.time() - t0, 1), "s")
