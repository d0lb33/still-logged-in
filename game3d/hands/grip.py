"""Find how a hand holds a thing: joints, cupping of the palm and the thing's place, until the pads rest on it and nothing sinks in. hands/grip.py WHO [names] -> build/hands/grip_WHO.json
All in the right hand's own millimetres (x to the thumb, y out of the back, z to the fingertips)."""
import json, sys
from pathlib import Path
from scipy.optimize import least_squares
sys.path.insert(0, str(Path(__file__).parent)); from rig import *


def box(P, half, r=3.0): q = np.abs(P) - (A(half) - r); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
def slate(P, half, r, e):
    """A phone: a plate whose outline is rounded by r and whose edge is rounded by e."""
    q = np.abs(P[:, :2]) - (A(half[:2]) - r); d = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r; w = np.stack([d + e, np.abs(P[:, 2]) - half[2] + e], 1); return np.linalg.norm(np.maximum(w, 0), axis=1) + np.minimum(w.max(1), 0) - e
def rod(P, a, b, r): a, b = A(a, float), A(b, float); t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(P - a - t[:, None] * (b - a), axis=1) - r
def ring(P, R, r): return np.hypot(np.hypot(P[:, 0], P[:, 1]) - R, P[:, 2]) - r
def turned(P, prof):
    """A turned shape about z: prof [(radius, height)] from bottom to top, outside. Signed distance to the closed outline."""
    p = np.stack([np.hypot(P[:, 0], P[:, 1]), P[:, 2]], 1); q = A(prof, float); q = np.vstack([[0, q[0, 1]], q, [0, q[-1, 1]]]); d = np.full(len(p), 1e9); inside = np.zeros(len(p), bool)
    for a, b in zip(q[:-1], q[1:]):
        t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a) + 1e-9), 0, 1); d = np.minimum(d, np.linalg.norm(p - a - t[:, None] * (b - a), axis=1)); c = (a[1] > p[:, 1]) != (b[1] > p[:, 1]); inside ^= c & (p[:, 0] < a[0] + (p[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) * (b[0] - a[0]))
    return np.where(inside, -d, d)


PHONE = (35.75, 73.4, 3.95); KNOB = [(9, -26), (13.5, -18), (19.5, -2), (21.5, 12), (19.5, 22.5), (14, 26.2)]; CRANK = [(8, 18), (8, 19), (10.5, 26), (11.5, 40), (9, 46)]
def key(P): return np.minimum(np.maximum(np.hypot(P[:, 0], P[:, 1]) - 12.5, np.abs(P[:, 2]) - 1.2), box(P - A([0, 28, 0]), (3.5, 20, 1.1), 0.8))
SDF = dict(phone=lambda P: slate(P, PHONE, 9.8, 2.6), key=key, wheel=lambda P: ring(P, 187.0, 14.2), wall=lambda P: P[:, 2], knob=lambda P: turned(P, KNOB), crank=lambda P: turned(P, CRANK), brake=lambda P: rod(P, (0, 0, -66), (0, 0, 66), 14.4), bar=lambda P: rod(P, (0, 0, -90), (0, 0, 90), 9.5), none=lambda P: np.full(len(P), 99.0))


class Grip:
    ORDER = [(d, i) for d in DIG[1:] for i in range(4)] + [("thumb", i) for i in range(5)] + [("cup", 0)]
    LO = dict(index=(-20, 0, -6, -12), middle=(-20, 0, -6, -9), ring=(-20, 0, -6, -13), little=(-20, 0, -6, -26), thumb=(-42, -45, -30, -12, -18), cup=(-4,))
    HI = dict(index=(90, 108, 72, 16), middle=(92, 108, 72, 9), ring=(94, 108, 72, 8), little=(94, 105, 74, 6), thumb=(38, 45, 45, 58, 78), cup=(18,))
    def __init__(s, who):
        d = np.load(OUT / f"rig_{who}.npz"); s.who = who; s.V, s.J, s.R, s.W, s.G, s.F = d["V"], d["J"], d["R"], d["W"], d["G"], d["F"]; s.tip = dict(zip(DIG, d["tip"])); s.B = Bends(s.J, s.R, s.tip); s.own = d["own"]; s.N = tangent(s.V, s.G)[0]
        use = np.zeros(len(s.V), bool); use[s.G[:, ::4, ::4].ravel()] = True; use &= s.V[:, 2] > -15; s.i = np.where(use)[0]; s.soft = np.where(s.N[s.i, 1] < -0.2, 1.3, 0.25); s.rad = {}
        for k, d in enumerate(DIG):
            for j in range(3): b = FIRST[d] + j; q = s.V[s.own[:, k]] - s.J[b]; e = (s.J[b + 1] if j < 2 else s.tip[d]) - s.J[b]; t = q @ s.R[b][:, 2] / np.linalg.norm(e); r = np.linalg.norm(q - (q @ s.R[b][:, 2])[:, None] * s.R[b][:, 2], axis=1)[np.abs(t - (0.8 if j == 0 else 0.5)) < 0.15]; s.rad.setdefault(d, []).append(float(np.median(r)) if len(r) else 11.0)
    def mark(s, name):
        """A place on the skin. "index.tip" its pad, "index.mid" the middle segment's, "index.root" the first's; ".side" the side to the thumb, ".far" the other side; "palm:x,z" the palm."""
        if name.startswith("palm:"): x, z = map(float, name[5:].split(",")); on = s.N[:, 1] < -0.3; k = np.where(on & ~s.own.any(1))[0]; return k[np.argmin(np.hypot(s.V[k, 0] - x, s.V[k, 2] - z))]
        d, p = name.split(".", 1); seg, _, side = p.partition("."); j = dict(root=0, mid=1, tip=2)[seg]; b = FIRST[d] + j; e = s.J[b + 1] if j < 2 else s.tip[d]; a = s.J[b] + (e - s.J[b]) * (0.55 if j < 2 else 0.60); v = dict(side=s.R[b][:, 0], far=-s.R[b][:, 0]).get(side, -s.R[b][:, 1]); q = s.V - a; t = q @ v; r = np.linalg.norm(q - t[:, None] * v, axis=1); r[(t < 0) | (t > 22)] = 99; return int(np.argmin(r))
    def fingers(s, x): o = {}; [o.setdefault(d, []).append(float(v)) for (d, _), v in zip(s.ORDER, x)]; cup = o.pop("cup")[0]; return o, cup
    def place(s, x, idx): T, ang = s.B(*s.fingers(x)); M, t = world(s.J, T); return skin(s.V[idx], s.W[idx], M, t), M, t, T, ang
    def solve(s, thing, rest, turn_, at, touch=(), near=(), free=(1.0, 1.0), seeds=1, stiff=1.0, tight=()):
        """touch: [(mark, gap mm, weight)], near: [(mark, place on the thing, weight)]. rest: joints to stay close to; turn_ (3 x 3), at: the thing to begin with; free: how far it may turn and move."""
        sdf = SDF[thing] if isinstance(thing, str) else thing; x0 = A([*[v for d in DIG[1:] for v in rest[d]], *rest["thumb"], rest.get("cup", 4)], float); lo, hi = [np.concatenate([Q[d] for d in DIG[1:]] + [Q["thumb"], Q["cup"]]).astype(float) for Q in (s.LO, s.HI)]; sc = np.concatenate([np.tile([24, 26, 16, 5], 4), [16, 16, 14, 16, 20], [7]]); marks = [s.mark(m) for m, *_ in touch] + [s.mark(m) for m, *_ in near]; idx = np.concatenate([s.i, A(marks, int)]).astype(int); n = len(s.i); fold = 0.6
        x0 = np.concatenate([x0, np.zeros(6)]); lo = np.concatenate([lo, [-0.9 * free[0]] * 3, [-40 * free[1]] * 3]) - 1e-6; hi = np.concatenate([hi, [0.9 * free[0]] * 3, [40 * free[1]] * 3]) + 1e-6; sc = np.concatenate([sc, [0.30 * free[0] + 1e-9] * 3, [14 * free[1] + 1e-9] * 3]); R0 = A(turn_, float); at = A(at, float)
        def frame(x): w = x[22:25]; a = np.linalg.norm(w); return (about(w, a) if a > 1e-9 else np.eye(3)) @ R0, at + x[25:28]
        def res(x):
            P, M, t, _, _ = s.place(x[:22], idx); R, p = frame(x); L = (P - p) @ R; d = sdf(L); o = [np.minimum(d[:n] + s.soft, 0) * 1.6]
            o.append([w * (d[n + i] - g) for i, (_, g, w) in enumerate(touch)]); k = n + len(touch); o += [w * 0.22 * (L[k + i] - A(q, float))[~np.isnan(A(q, float))] for i, (_, q, w) in enumerate(near)]
            f = x[:16].reshape(4, 4); o.append((f[:, 2] - fold * f[:, 1] - 2) / 9 * stiff); o.append((x - x0) / sc * stiff); o.append(np.diff(f[:, 0]) / 30 * stiff); o.append(s.apart(M, t)); return np.concatenate([np.asarray(q, float) for q in o])
        best = None
        for k in range(seeds):
            z = np.clip(x0 + np.random.default_rng(k).normal(0, 0.4, 28) * sc * (k > 0), lo + 1e-5, hi - 1e-5); r = least_squares(res, z, bounds=(lo, hi), x_scale=sc, max_nfev=60, diff_step=1e-4)
            if best is None or r.cost < best.cost: best = r
        x = best.x; P, *_ = s.place(x[:22], idx); R, p = frame(x); d = sdf((P - p) @ R); f, cup = s.fingers(x[:22]); print("  cost", round(best.cost, 2), "deepest", round(float((d[:n]).min()), 1), "touch", {m: round(float(d[n + i]), 1) for i, (m, *_) in enumerate(touch)}, {k: np.round(v).astype(int).tolist() for k, v in f.items()}, "cup", round(cup, 1)); return dict(fingers=f, cup=cup, R=R.tolist(), at=p.tolist())
    def apart(s, M, t):
        """Neighbouring digits must not go through each other."""
        o = []; at = lambda j, p: M[j] @ p + t[j]; E = {d: [at(FIRST[d] + j, s.J[FIRST[d] + j]) for j in range(3)] + [at(FIRST[d] + 2, s.tip[d] - s.R[FIRST[d] + 2][:, 2] * 7)] for d in DIG}
        for a, b in (("index", "middle"), ("middle", "ring"), ("ring", "little"), ("thumb", "index"), ("thumb", "middle")):
            for i in range(3):
                for j in range(3):
                    if i + j == 0: continue
                    p = E[a][i] + np.linspace(0.15 if i else 0.6, 1, 5)[:, None] * (E[a][i + 1] - E[a][i]); q0, q1 = E[b][j], E[b][j + 1]; u = np.clip(((p - q0) @ (q1 - q0)) / ((q1 - q0) @ (q1 - q0)), 0, 1); d = np.linalg.norm(p - q0 - u[:, None] * (q1 - q0), axis=1); o.append(np.minimum(d - (s.rad[a][i] + s.rad[b][j]) * 0.93, 0) * 0.8)
        return np.concatenate(o)


def face(a, lean=0.0):
    """A phone lying along the palm: its top turned a degrees towards the thumb, its right edge lifted by lean."""
    c, k = np.cos(rad(a)), np.sin(rad(a)); R = A([[c, k, 0], [0, 0, -1], [-k, c, 0]]); return R @ about((0, 1, 0), rad(lean))


def everything(who, only=()):
    """With hands/grips_WHO.json there, those are the holds the game uses: they are taken as they are, and only grips asked for by name are found afresh."""
    path, agreed = OUT / f"grip_{who}.json", Path(__file__).with_name(f"grips_{who}.json")
    if agreed.exists() and (not only or not path.exists()):
        path.write_text(agreed.read_text())
        if not only: print("taken from", agreed.name); return
    g = Grip(who); print({d: np.round(r, 1).tolist() for d, r in g.rad.items()}); o = json.load(open(path)) if path.exists() else {}; K = np.nan; stands = PEOPLE[who]["set"] == "stands"; only = only or (("ear", "phone") if stands else ()); x, y, z = np.eye(3); want = lambda n: (not only or n in only) and not print(n)
    ph = dict(index=(30, 40, 22, 6), middle=(38, 52, 28, 0), ring=(42, 56, 30, -4), little=(44, 54, 30, -10), thumb=(4, 12, 6, 12, 14), cup=8)
    if want("phone") and not stands:
        q = dict(index=(26, 40, 22, 6), middle=(30, 50, 28, 0), ring=(34, 54, 30, -4), little=(40, 54, 30, -9), thumb=(-6, 22, 6, 10, 14), cup=10)
        o["phone"] = g.solve("phone", q, face(40, -24), (2, -42, 88), touch=[("middle.tip", -0.6, 1.5), ("ring.tip", -0.6, 1.5), ("little.tip", -0.6, 1.2), ("index.tip", -0.4, 0.8), ("palm:24,34", -0.8, 0.8)],
            near=[("index.tip", (-36, 34, K), 0.8), ("middle.tip", (-37, 12, 1), 0.9), ("ring.tip", (-37, -9, 1), 0.9), ("little.tip", (-37, -30, 1), 0.8), ("thumb.tip", (12, 4, 11), 1.4), ("palm:24,34", (30, -50, K), 0.6)], seeds=6, free=(0.9, 1.1))
    if stands and want("ear"):                                             # held at the ear by its edges: fingertips along the far one, the thumb along the near one
        q = dict(index=(26, 40, 24, 2), middle=(32, 50, 30, 0), ring=(38, 54, 32, -3), little=(46, 50, 30, -8), thumb=(2, 26, 0, 12, 8), cup=8)
        o["ear"] = g.solve("phone", q, face(22, 0), (2, -44, 100), touch=[("index.tip", -0.6, 1.6), ("middle.tip", -0.8, 1.6), ("ring.tip", -0.8, 1.6), ("little.tip", -0.6, 1.3), ("thumb.tip", -0.8, 1.6), ("palm:24,34", -0.6, 0.9)], near=[("thumb.tip", (37, 18, 0), 1.0), ("index.tip", (-37, 40, -2), 0.9), ("middle.tip", (-37, 16, 0), 0.9), ("ring.tip", (-37, -8, 0), 0.9), ("little.tip", (-37, -30, 0), 0.8)], seeds=8, free=(1.0, 1.2))
    elif want("ear"): o["ear"] = g.solve("phone", ph, face(16, 0), (4, -34, 92), touch=[("index.tip", -0.6, 1.2), ("middle.tip", -0.8, 1.5), ("ring.tip", -0.8, 1.5), ("little.tip", -0.6, 1.0), ("thumb.tip", -0.8, 1.5)], near=[("thumb.tip", (36.5, 14, 0), 1.2), ("index.tip", (-35, 38, -2), 1.2), ("middle.tip", (-37, 14, 0), 1.2), ("ring.tip", (-37, -8, 0), 1.2), ("little.tip", (-37, -28, 0), 1.0)], seeds=3)
    if stands and want("phone"):                                            # lowered to read: the same hold, the thumb over the glass
        w = o["ear"]; q = dict(w["fingers"], cup=w["cup"]); q["thumb"] = (4, 30, -14, 24, 14)
        o["phone"] = g.solve("phone", q, A(w["R"]), A(w["at"]), touch=[("index.tip", -0.6, 1.4), ("middle.tip", -0.8, 1.6), ("ring.tip", -0.8, 1.6), ("little.tip", -0.6, 1.3), ("palm:24,34", -0.6, 0.9), ("thumb.tip", 4.0, 1.2)], near=[("index.tip", (-37, 40, -2), 0.7), ("middle.tip", (-37, 16, 0), 0.8), ("ring.tip", (-37, -8, 0), 0.8), ("little.tip", (-37, -30, 0), 0.7), ("thumb.tip", (16, 16, 8), 1.4)], seeds=5, free=(0.5, 0.7), stiff=1.6)
    if want("key"): o["key"] = g.solve("key", dict(index=(48, 62, 34, 4), middle=(60, 74, 40, 0), ring=(66, 78, 42, -3), little=(68, 74, 42, -6), thumb=(6, 16, 10, 14, 18), cup=6), np.stack([y, z, x], 1), (28, -46, 96), touch=[("thumb.tip", -0.7, 2), ("index.mid.side", -0.4, 2)], near=[("thumb.tip", (0, -1, 2), 1.6), ("index.mid.side", (0, -2, -2), 1.6)], seeds=5, free=(1.8, 1.6))
    if want("wheel"): o["wheel"] = g.solve("wheel", dict(index=(56, 66, 36, 5), middle=(60, 68, 38, 0), ring=(62, 68, 38, -4), little=(60, 64, 36, -9), thumb=(6, -4, 0, 10, 14), cup=6), np.stack([x, -y, -z], 1), (0, -28 - 187, 80), touch=[("index.tip", -0.6, 1), ("middle.tip", -0.6, 1.2), ("ring.tip", -0.6, 1.2), ("little.tip", -0.6, 1), ("index.mid", -0.4, 0.8), ("middle.mid", -0.4, 0.8), ("ring.mid", -0.4, 0.8), ("little.mid", -0.4, 0.8), ("palm:12,78", -0.6, 1.2), ("palm:-16,76", -0.6, 1.2), ("thumb.tip", -0.5, 1.2)], seeds=3, free=(0.7, 0.8))
    if want("wall"): o["wall"] = g.solve("wall", dict(index=(-8, 8, 4, 9), middle=(-8, 8, 4, 0), ring=(-8, 8, 4, -6), little=(-8, 8, 4, -16), thumb=(-6, 16, 0, 2, 0), cup=0), np.stack([x, -z, y], 1), (0, -17, 60), touch=[(d + ".tip", -0.8, 1.2) for d in DIG] + [("palm:-14,24", -1.0, 1.2), ("palm:22,40", -1.0, 1.2), ("palm:-10,78", -0.6, 1.0), ("palm:14,80", -0.6, 1.0)], free=(0.5, 0.6))
    if want("handle"): o["handle"] = g.solve("bar", dict(index=(58, 74, 42, 4), middle=(64, 78, 44, 0), ring=(66, 78, 44, -3), little=(64, 74, 42, -7), thumb=(4, 4, 6, 22, 24), cup=8), np.stack([-z, y, x], 1), (4, -22, 86), touch=[(d + ".tip", -0.6, 1.1) for d in DIG] + [(d + ".mid", -0.4, 0.8) for d in DIG[1:]] + [("palm:12,82", -0.6, 1.0), ("palm:-14,80", -0.6, 1.0)], seeds=3, free=(0.6, 0.8))
    if want("brake"): o["brake"] = g.solve("brake", dict(index=(52, 64, 36, 4), middle=(58, 68, 38, 0), ring=(62, 70, 38, -3), little=(62, 66, 36, -7), thumb=(4, 0, 6, 16, 18), cup=8), np.stack([-z, y, x], 1), (2, -26, 82), touch=[(d + ".tip", -0.6, 1.1) for d in DIG[1:]] + [(d + ".mid", -0.4, 0.8) for d in DIG[1:]] + [("palm:12,80", -0.6, 1.0), ("palm:-14,78", -0.6, 1.0)], near=[("thumb.tip", (0, 14, 58), 0.6)], seeds=3, free=(0.6, 0.8))
    if want("gear"): o["gear"] = g.solve("knob", dict(index=(40, 46, 22, 10), middle=(44, 50, 24, 2), ring=(46, 50, 24, -5), little=(44, 46, 24, -12), thumb=(-6, 14, 8, 16, 20), cup=12), np.stack([x, -z, y], 1), (4, -44, 78), touch=[(d + ".tip", -0.6, 1.2) for d in DIG] + [("palm:0,72", -0.8, 1.4), ("palm:0,55", 0, 0.6)], seeds=3, free=(0.7, 0.9))
    if want("crank"): o["crank"] = g.solve("crank", dict(index=(46, 58, 30, 4), middle=(56, 66, 34, 0), ring=(62, 72, 38, -3), little=(62, 70, 36, -7), thumb=(2, 6, 8, 18, 22), cup=8), np.stack([x, -z, y], 1), (22, -66, 96), touch=[("thumb.tip", -0.8, 2), ("index.tip", -0.7, 1.6), ("middle.tip", -0.6, 1.4)], near=[("thumb.tip", (K, K, 33), 1.0), ("index.tip", (K, K, 33), 1.0)], seeds=5, free=(1.4, 1.4))
    if want("pick"):                                                              # off a desk by its right edge: thumb on the glass, two fingers under it
        zh = unit(A([-0.85, 0.5, 0.0])); yh = A([0.3, 0.5, -0.8]); yh = unit(yh - zh * (yh @ zh)); R = np.stack([np.cross(yh, zh), yh, zh]); q = dict(index=(30, 30, 14, 4), middle=(32, 34, 16, 0), ring=(38, 40, 20, -4), little=(46, 46, 24, -9), thumb=(16, 14, 8, 10, 12), cup=8); x0 = A([*[v for d in DIG[1:] for v in q[d]], *q["thumb"], 8], float); m = [g.mark(k) for k in ("index.tip", "middle.tip", "thumb.tip")]; tp = g.place(x0, A(m))[0]; print(np.round(tp)); at = (tp[0] + tp[1]) / 2 - R @ A([20, 6, -4.5])
        o["pick"] = g.solve("phone", q, R, at, touch=[("thumb.tip", -0.8, 2.0), ("index.tip", -0.7, 1.8), ("middle.tip", -0.7, 1.8), ("ring.tip", -0.4, 0.8)], near=[("thumb.tip", (23, 6, 4), 1.6), ("index.tip", (19, 15, -4), 1.6), ("middle.tip", (19, -4, -4), 1.6), ("ring.tip", (23, -22, -4), 0.8)], seeds=6, free=(1.0, 1.2))
    if want("side"):                                                              # one of two hands on a phone held sideways: its foot in the web of the thumb, the thumb over the glass, the fingers fanned behind it. The other hand is the mirror picture. Starts from the best of 24 tries
        q = dict(index=(66.505, 3.218, 2.884, 5.444), middle=(63.07, 0.003, -3.481, -0.059), ring=(59.621, -0.0, -5.854, -0.421), little=(63.037, 25.394, 14.718, -2.311), thumb=(10.053, 40.177, -21.697, 24.133, 78.0), cup=10.71)
        o["side"] = g.solve("phone", q, A([[0.718, -0.694, 0.045], [-0.298, -0.366, -0.881], [0.628, 0.62, -0.47]]), (-10.825, -86.828, 108.557), touch=[("index.tip", -0.6, 1.5), ("middle.tip", -0.7, 1.5), ("ring.tip", -0.7, 1.5), ("little.tip", -0.6, 1.4), ("palm:28,60", -0.8, 1.6), ("thumb.tip", 3.5, 1.2)], near=[("thumb.tip", (-14, -63, 7.5), 4.0), ("palm:28,60", (K, -73.4, K), 1.2)], free=(0.1, 0.2), stiff=1.3)
    json.dump(o, open(path, "w"), indent=1)


if __name__ == "__main__": everything(asked(), sys.argv[2:])
