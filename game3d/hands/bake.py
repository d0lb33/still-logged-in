"""Works out what bending and gripping do to the skin, once, for the engine. hands/bake.py WHO [grip,grip: only those again] -> build/hands/bake_WHO.npz
  joints: for each joint, how the skin differs from plain bone-following at a half bend and a full one
  grips:  what is left over in each grip, with the pads pressed flat, and how much light each point still sees (with the thing there)"""
import ctypes, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from flesh import *; from grip import Grip, SDF; from see import thing
f32 = np.float32; C = np.ascontiguousarray
# (name, degrees of the half and the full bend, joint of the finger)
KEYS = dict(knuckle=(45, 90), middle=(50, 100), end=(38, 74)); THUMB = dict(middle=(25, 50), end=(34, 68))
WRIST = (("flex", (1, 0, 0), 50), ("extend", (1, 0, 0), -50))


ROOT = (("across", 0, 32), ("across", 0, -32), ("away", 1, 38), ("away", 1, -26), ("roll", 2, 36), ("roll", 2, -36))        # the thumb's root; joints 21..26


def lib():
    p = Path(__file__).with_name("vis.c"); o = OUT / "vis.dylib"
    if not o.exists() or o.stat().st_mtime < p.stat().st_mtime: subprocess.run(["clang", "-O3", "-ffast-math", "-shared", "-o", str(o), str(p)], check=True)
    return ctypes.CDLL(str(o))


def open_sky(P, N, blockers, nd=320):
    """How much of the light from all round reaches each point, 0..1."""
    L = lib(); i = np.arange(nd) + 0.5; ph = np.arccos(1 - 2 * i / nd); th = np.pi * (1 + 5 ** 0.5) * i; D = C(np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1), f32); V, T, at = [], [], 0; mid = P.mean(0)
    for v, q in blockers: V.append(v); T.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) + at); at += len(v)
    V, T = C(np.vstack(V) - mid, f32), C(np.vstack(T), np.int32); o = np.zeros((len(P), nd), np.uint8); ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p); p, n = C(P - mid, f32), C(N, f32); L.seen(ptr(V), len(V), ptr(T), len(T), ptr(p), ptr(n), len(p), ptr(D), nd, ctypes.c_float(1.2), ptr(o)); w = np.clip(N @ D.T, 0, 1); return (w * o).sum(1) / w.sum(1)


def four(W):
    """The four bones that count at each point."""
    i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w = w / w.sum(1, keepdims=True); full = np.zeros_like(W); np.put_along_axis(full, i, w, 1); return i, w, full


def share(f):
    """Which finger's bending a point's change belongs to: near one finger it is that one's, between two it is shared."""
    d = np.stack([np.min([np.linalg.norm(f.V - a - np.clip(((f.V - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a), axis=1) for a, b in zip([f.J[FIRST[q] + j] for j in range(3)], [f.J[FIRST[q] + 1], f.J[FIRST[q] + 2], f.tip[q]])], 0) for q in DIG], 1)
    if True: d[:, 0] = np.where(f.own[:, 0], 0, d[:, 0])
    for k in range(5): d[f.own[:, k], :] += 60; d[f.own[:, k], k] = 0
    s = np.exp(-(d - d.min(1, keepdims=True)) / 5.0); return s / s.sum(1, keepdims=True)


if __name__ == "__main__":
    who = asked(); names = sys.argv[2].split(",") if len(sys.argv) > 2 else None; f = Flesh(who); bi, bw, f.W = four(f.W); S = share(f); n = len(f.V); t0 = time.time(); D = {}; rest = Bends(f.J, f.R, f.tip); import json
    old = dict(np.load(OUT / f"bake_{who}.npz", allow_pickle=True)) if names else None                       # with names: only those grips again
    if old: slot, delta = old["slot"], old["delta"]
    else:
        # one kind of joint at a time, every finger at once
        for kind, j in (("knuckle", 0), ("middle", 1), ("end", 2)):
            for half in (0, 1):
                T = np.tile(np.eye(3), (19, 1, 1)); ang = np.zeros(19)
                for q in DIG[1:]: b = FIRST[q] + j; a = KEYS[kind][half]; T[b] = turn(f.R[b], a - rest.rest[q][j]); ang[b] = a
                if j: b = 4 + j; a = THUMB[kind][half]; T[b] = turn(f.R[b], a - rest.rest["thumb"][2 + j]); ang[b] = a
                O = f.solve(T, ang=ang, its=32); d = f.bind(O, f.M, f.t)
                for k, q in enumerate(DIG):
                    if q == "thumb" and not j: continue
                    D[(FIRST[q] + j, half)] = d * S[:, k:k + 1]
                print(kind, half, round(time.time() - t0), "s", flush=True)
        for i, (nm, ax, a) in enumerate(WRIST): T = np.tile(np.eye(3), (19, 1, 1)); T[1] = about(ax, rad(a)); O = f.solve(T, ang=np.zeros(19), its=32); d = f.bind(O, f.M, f.t); D[(19 + i, 0)] = d * 0.5; D[(19 + i, 1)] = d; print(nm, flush=True)
        for i, (nm, c, a) in enumerate(ROOT): T = np.tile(np.eye(3), (19, 1, 1)); T[4] = about(f.R[4][:, c], rad(a)); O = f.solve(T, ang=np.zeros(19), its=32); d = f.bind(O, f.M, f.t); D[(21 + i, 0)] = d * 0.5; D[(21 + i, 1)] = d; print(nm, a, flush=True)
        ids = sorted({k for k, _ in D}); mag = np.stack([np.maximum(np.linalg.norm(D[k, 0], axis=1), np.linalg.norm(D[k, 1], axis=1)) for k in ids], 1); pick = np.argsort(-mag, 1)[:, :8]; print("left out", np.sort(mag, 1)[:, :-8].max().round(3), "mm at most"); SA = np.stack([np.stack([D[k, h] for k in ids]) for h in (0, 1)], 1); slot = np.stack([A(ids)[pick[:, c]] for c in range(8)], 1); delta = np.stack([SA[pick[:, c], :, np.arange(n)] for c in range(8)], 1)      # [n, 8, 2, 3]
    full = np.zeros(27)
    for j in range(3):
        for q in DIG: full[FIRST[q] + j] = (KEYS if q != "thumb" else dict(knuckle=(1, 1), **THUMB))[("knuckle", "middle", "end")[j]][1]
    full[19] = full[20] = 50; full[21:] = [abs(a) for _, _, a in ROOT]; half = full * 0.5; half[[FIRST[q] + 2 for q in DIG[1:]]] = 38
    def joints(ang):
        """The joints' own share of a pose: ang [21] degrees."""
        a = ang[slot]; h, e = half[slot], full[slot]; lo = np.clip(a / h, 0, 1); hi = np.clip((a - h) / (e - h), 0, 1.15); w0, w1 = lo * (1 - hi) * (a > 0), hi; w0 = np.where(a <= h, np.clip(a / h, 0, None), 1 - hi); return (delta[:, :, 0] * w0[..., None] + delta[:, :, 1] * w1[..., None]).sum(1)
    every = lambda ang, q: np.r_[ang, 0, 0, [max(0, q["fingers"]["thumb"][c] * np.sign(a)) for _, c, a in ROOT]]
    G2 = f.G[:, ::2, ::2]; F2 = np.stack([G2[:, :-1, :-1], G2[:, :-1, 1:], G2[:, 1:, 1:], G2[:, 1:, :-1]], -1).reshape(-1, 4); N0 = f.N; o = dict(slot=slot, delta=delta, half=half, full=full, bi=bi, bw=bw, sky=open_sky(f.V, N0, [(f.V, F2)]))
    J = json.load(open(OUT / f"grip_{who}.json")); grips = names or list(J); left, sky = [], []
    # flat hand first: what light is lost when the fingers only close is worked out in the engine from the grips' own
    for g in grips:
        q = J[g]; O, T, ang = f.hold(g, q, its=40); a = every(ang, q); d = f.bind(O, f.M, f.t) - joints(a); left.append(d); N = tangent(O, f.G)[0]; bl = [(O, F2)]
        if g != "none": v, e = thing(g); bl.append((v @ A(q["R"]).T + A(q["at"]), e))
        sky.append(open_sky(O, N, bl)); print(g, "left over", np.linalg.norm(d, axis=1).max().round(2), "sky", sky[-1].mean().round(2), round(time.time() - t0), "s", flush=True)
    if PEOPLE[who]["set"] == "player" and not old:                                             # the thumb's pad on the glass
        q = J["phone"]; th = dict(q["fingers"]); g = f.gr; import thumb; x = thumb.touch(g, q, (0.0, 0.0), 0.0); O, T, ang = f.hold("phone", dict(q, fingers=x), its=40); d = f.bind(O, f.M, f.t) - joints(every(ang, dict(fingers=x))); d *= (f.W[:, 6] + 0.3 * f.W[:, 5]).clip(0, 1)[:, None]; left.append(d); sky.append(sky[grips.index("phone")]); grips = grips + ["press"]; print("press", np.linalg.norm(d, axis=1).max().round(2))
    if old:
        keep = [str(n) for n in old["names"]]; L, K = [], []
        for n in keep + [g for g in grips if g not in keep]: m = grips.index(n) if n in names else -1; L.append(left[m] if m >= 0 else old["left"][keep.index(n)]); K.append(sky[m] if m >= 0 else old["dim"][keep.index(n)])
        grips, left, sky = keep + [g for g in grips if g not in keep and g in names], L, K
    o.update(names=grips, left=np.stack(left), dim=np.stack(sky)); np.savez(OUT / f"bake_{who}.npz", **o); print("baked", who, round(time.time() - t0), "s")
