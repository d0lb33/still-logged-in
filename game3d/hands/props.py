"""What hands hold and wear, as light meshes for the engine: the coat's sleeve, a phone, a key, spectacles, the edge of a shirt. All in metres.
A point: where, which way (w: what it is made of), uv in millimetres (the screen: 0..1), how much light it sees, which bone it follows."""
import numpy as np
from rig import *
KIND = dict(coat=0, knit=1, thread=2, stud=3, phone=4, glass=5, screen=6, lens=7, led=8, key=9, frame=10, clear=11, shirt=12, hole=13, bone=14, plaster=15)
PT = np.dtype([("p", "<f4", 3), ("n", "i1", 3), ("kind", "i1"), ("uv", "<f4", 2), ("more", "u1", 4)]); TAU = 2 * np.pi


def tri(F): F = np.asarray(F); return F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


class Pile:
    def __init__(s): s.v, s.t, s.n = [], [], 0
    def add(s, V, F, kind, uv=None, sharp=None, sky=1.0, flip=False, upper=None, worn=None):
        """sharp: degrees beyond which an edge is an edge; the points there are doubled."""
        V = np.asarray(V, float); T = tri(F); T = T[:, ::-1] if flip else T; c = V[T]; fn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); keep = np.linalg.norm(fn, axis=1) > 1e-16; T, fn = T[keep], fn[keep]
        if sharp is None: N = np.zeros_like(V); [np.add.at(N, T[:, k], fn) for k in range(3)]; N = unit(N + 1e-30); idx = T; P = V; U = np.zeros((len(V), 2)) if uv is None else np.asarray(uv, float); S = np.broadcast_to(sky, len(V))
        else:
            fu = unit(fn); by = [[] for _ in V]; [by[i].append(t) for t, r in enumerate(T) for i in r]; P, N, U, S, idx, seen = [], [], [], [], np.zeros_like(T), {}; sk = np.broadcast_to(sky, len(V))
            for t, r in enumerate(T):
                for k, i in enumerate(r):
                    n = unit(sum(fn[q] for q in by[i] if fu[q] @ fu[t] > np.cos(rad(sharp))) + 1e-30); key = (i, *np.round(n, 2))
                    if key not in seen: seen[key] = len(P); P.append(V[i]); N.append(n); U.append((0, 0) if uv is None else uv[i]); S.append(sk[i])
                    idx[t, k] = seen[key]
            P, N, U, S = map(np.asarray, (P, N, U, S))
        a = np.zeros(len(P), PT); a["p"] = P; a["n"] = np.round(N * 127); a["kind"] = KIND[kind]; a["uv"] = U; a["more"][:, 0] = np.round(np.clip(S, 0, 1) * 255); a["more"][:, 1] = 0 if upper is None else np.round(np.clip(upper, 0, 1) * 255); a["more"][:, 2] = 0 if worn is None else np.round(np.clip(worn, 0, 1) * 255); s.v.append(a); s.t.append(idx + s.n); s.n += len(a); return s
    def done(s): return np.concatenate(s.v), np.concatenate(s.t)


def loft(rows, cap=(False, False)):
    """Rings of points, one after the other."""
    k = len(rows[0]); V = np.concatenate(rows); I = np.arange(len(V)).reshape(-1, k); F = tri(np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4)); e = []
    for c, r, w in ((cap[0], I[0], -1), (cap[1], I[-1], 1)):
        if c: V = np.vstack([V, V[r].mean(0)]); m = len(V) - 1; e.append(np.stack([r, np.roll(r, -1), np.full(k, m)], 1)[:, ::w])
    return V, np.concatenate([F] + e)
def plate(hx, hy, r, z, n=9): a = np.concatenate([np.radians(90 * k + np.linspace(0, 90, n)) for k in range(4)]); s = np.repeat([[1, 1], [-1, 1], [-1, -1], [1, -1]], n, 0); return np.c_[s[:, 0] * (hx - r) + r * np.cos(a), s[:, 1] * (hy - r) + r * np.sin(a), np.full(4 * n, z)]
def round_(r, z, n=24, c=(0, 0)): a = np.linspace(0, TAU, n, endpoint=False); return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(n, z)]


def phone():
    """71.5 x 146.8 x 7.9 mm. Across, up, out of the glass; 0 in the middle."""
    p = Pile(); mm = 0.001; hx, hy, hz, R = 35.75, 73.4, 3.95, 9.8; a = np.linspace(0, np.pi / 2, 6); side = lambda z0, s: [(2.3 * (1 - np.sin(t)), z0 + s * 2.3 * (1 - np.cos(t))) for t in a]
    band = side(-hz, 1) + side(hz, -1)[::-1]; put = lambda V, F, k, **q: p.add(np.asarray(V) * mm, F, k, **q); V, F = loft([plate(hx - i, hy - i, R - i * 0.75, z) for i, z in band]); put(V, F, "phone")
    for s in (1, -1): V, F = loft([plate(hx - i, hy - i, R - i * 0.75, s * z) for i, z in ((2.3, hz), (2.34, hz - 0.16), (2.52, hz - 0.16), (2.56, hz + 0.02), (2.7, hz + 0.05))] + [plate(hx - 2.9, hy - 2.9, R - 2.2, s * (hz + 0.06))], (False, True)); put(V, F, "glass" if s > 0 else "phone", flip=s < 0)
    q = plate(hx - 3.6, hy - 3.6, 6.6, hz + 0.075); V = np.vstack([q, [[0, 0, hz + 0.075]]]); k = len(q); put(V, [(i, (i + 1) % k, k) for i in range(k)], "screen", uv=np.c_[V[:, 0] / (2 * (hx - 3.6)) + 0.5, 0.5 - V[:, 1] / (2 * (hy - 3.6))])
    V, F = loft([round_(1.55, hz + 0.078, c=(0, 62.5)), round_(0.9, hz + 0.079, c=(0, 62.5))], (False, True)); put(V, F, "lens")
    for x, y, l in ((hx - 0.25, 18, 9.5), (-hx + 0.25, 30, 5.2), (-hx + 0.25, 16, 5.2)): s = np.sign(x); b = [np.c_[np.full(20, x + s * o), y + (l + d) * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.5, (1.45 + d) * np.sin(t)] for o, d in ((-0.4, 0), (0.30, 0), (0.44, -0.18)) for t in [np.linspace(0, TAU, 20, endpoint=False)]]; V, F = loft(b, (False, True)); put(V, F, "phone", sharp=40, flip=s < 0)
    cx, cy = 19.0, 55.0; V, F = loft([plate(12.5, 12.5, 6.5, z) * [1, 1, 1] + [cx, cy, 0] if False else np.c_[plate(o, o, 6.5, 0)[:, 0] + cx, plate(o, o, 6.5, 0)[:, 1] + cy, np.full(36, z)] for o, z in ((12.5, -hz + 0.05), (12.5, -hz - 1.0), (12.2, -hz - 1.3), (11.9, -hz - 1.35))], (False, True)); put(V, F, "phone", flip=True)
    for x, y, r in ((cx + 5, cy + 5, 5.2), (cx - 4.6, cy - 5, 5.2)):
        V, F = loft([round_(r, -hz - z, 28, (x, y)) for z in (1.3, 2.1)] + [round_(r - 0.3, -hz - 2.3, 28, (x, y)), round_(r - 0.9, -hz - 2.3, 28, (x, y))]); put(V, F, "phone", sharp=45, flip=True); V, F = loft([round_(r - 0.9, -hz - 2.28, 28, (x, y)), round_(r * 0.45, -hz - 2.24, 28, (x, y))], (False, True)); put(V, F, "lens", flip=True)
    V, F = loft([round_(1.9, -hz - 1.37, 20, (cx - 5, cy + 5)), round_(1.0, -hz - 1.40, 20, (cx - 5, cy + 5))], (False, True)); put(V, F, "led", flip=True)
    for x, w in ((0, 4.4),): V, F = loft([np.c_[x + (w - d) * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.4, np.full(24, -hy + dd), (1.25 - d) * np.sin(t)] for d, dd in ((0, -0.03), (0.25, 0.0)) for t in [np.linspace(0, TAU, 24, endpoint=False)]], (False, True)); put(V, F, "hole", flip=False)
    for x in (-18, -14.5, -11, 11, 14.5, 18): t = np.linspace(0, TAU, 12, endpoint=False); V, F = loft([np.c_[x + r * np.cos(t), np.full(12, -hy + d), r * np.sin(t)] for r, d in ((0.75, -0.03), (0.6, 0.0))], (False, True)); put(V, F, "hole")
    return p.done()


def key():
    """An old cylinder key: bow at 0, blade along +y."""
    p = Pile(); mm = 0.001; from scipy.spatial import Delaunay
    a = np.linspace(0, TAU, 40, endpoint=False); bow = np.c_[12.4 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.85, 11.6 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.85]; hole = np.c_[3.1 * np.cos(a), -5.8 + 2.4 * np.sin(a)]
    def ringed(o, h, z, e): return [np.c_[o * (1 - e / 12), np.full(40, z)], np.c_[o, np.full(40, z - np.sign(z) * e)]]
    top, bot = ringed(bow, hole, 1.15, 0.35), ringed(bow, hole, -1.15, 0.35); hz = [np.c_[hole, np.full(40, z)] for z in (1.15, -1.15)]; V, F = loft([hz[0], top[0], top[1], bot[1], bot[0], hz[1], hz[0]]); p.add(V * mm, F, "key", sharp=35)
    y = np.array([10.5, 15.0, 15.01, 17.5, 19.2, 20.6, 22.2, 24.4, 25.8, 27.4, 29.2, 31.0, 32.6, 34.2, 35.8, 38.5, 41.0]); top_ = np.array([3.6, 3.6, 4.6, 4.6, 3.6, 3.9, 2.6, 2.7, 3.4, 2.2, 2.9, 2.8, 1.8, 2.7, 2.2, 1.7, 0.4]); low = np.array([3.6, 3.6, 4.6, 3.9, 3.9, 3.9, 3.9, 3.9, 3.9, 3.9, 3.9, 3.9, 3.9, 3.9, 3.9, 3.4, 1.4]); rows = [np.array([[-l, yy, -1.0], [t, yy, -1.0 + 0.0], [t + 0.0, yy, 0.55 + 0.4], [0.9, yy, 0.95], [0.5, yy, 0.25], [-0.9, yy, 0.25], [-1.3, yy, 0.95], [-l, yy, 0.95]]) for yy, t, l in zip(y, top_, low)]; V, F = loft(rows, (True, True)); p.add(V * mm, F, "key", sharp=25)
    return p.done()


def tube_along(P, r, n=10):
    P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P), 2) if np.ndim(r) == 1 and len(r) == 2 else (len(P),) if np.ndim(r) < 2 else np.shape(r)); r = np.c_[r, r] if r.ndim == 1 else r; T = unit(np.gradient(P, axis=0)); u = np.array([0, 0, 1.0]); a = np.linspace(0, TAU, n, endpoint=False); rows = []
    for p, t, q in zip(P, T, r): x = unit(np.cross(t, u) + 1e-9); y = np.cross(x, t); rows.append(p + q[0] * np.cos(a)[:, None] * x + q[1] * np.sin(a)[:, None] * y)
    return loft(rows, (True, True))


def sleeve_parts(sleeve, put, who, b, V, d):
    """Only the player's: the clothes of the others are made with their bodies."""
    if PEOPLE[who]["set"] != "player": return {}
    from bake import open_sky; from flesh import tangent; p = Pile(); o = sleeve.make(3, n=100, m=136, long=580.0, wide=PEOPLE[who]["sleeve"]); full = {k: (put(v, k), f, uv) for k, (v, f, uv) in o.items()}
    v, f, uv = full["coat"]; r = v.reshape(-1, 100, 3).copy(); mid = r.mean(1); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]; far = far[-1] - far; k = np.sqrt(np.clip(1 - np.clip(1 - far / 74, 0, 1) ** 2, 0, 1)); r = mid[:, None] + (r - mid[:, None]) * k[:, None, None]; full["coat"] = (r.reshape(-1, 3), f, uv)      # round and closed at the shoulder
    G2 = d["G"][:, ::2, ::2]; F2 = np.stack([G2[:, :-1, :-1], G2[:, :-1, 1:], G2[:, 1:, 1:], G2[:, 1:, :-1]], -1).reshape(-1, 4); bl = [(V, F2)] + [(v, f) for k, (v, f, _) in full.items() if k in ("coat", "knit")]
    for k, (v, f, uv) in full.items():
        if k == "knit": s = v.reshape(60, 480, 3)[::4, ::2]; v = s.reshape(-1, 3); I = np.arange(len(v)).reshape(15, 240); f = np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4); uv = np.asarray(uv).reshape(60, 480, 2)[::4, ::2].reshape(-1, 2)
        f = f[:, ::-1]; c = v[f]; n = np.zeros_like(v); m = np.cross(c[:, 2] - c[:, 0], c[:, 3] - c[:, 1]); [np.add.at(n, f[:, q], m) for q in range(4)]; n = unit(n + 1e-9); sky = open_sky(v, n, bl, 200); p.add(v * 0.001, f, dict(coat="coat", tab="coat", stitch="thread", stud="stud", knit="knit")[k], uv=uv, sky=np.sqrt(sky), upper=(lambda t: t)(np.clip((-((v - d['J'][1]) @ d['R'][0][:, 2]) - 185) / 140, 0, 1)), worn=sleeve.make.ridge if k == "coat" else None)
    return dict(sleeve=p.done(), shoulder=shoulder())


def shoulder(n=72, m=46):
    """The coat from the neck to the armhole, where the sleeve goes in: x outwards, y ahead, z up, 0 in the shoulder joint. The left one is its mirror picture."""
    from sleeve import noise; from scipy.interpolate import PchipInterpolator as Pch; path = [(-0.155, -0.030, 0.082), (-0.105, -0.020, 0.062), (-0.050, -0.008, 0.026), (0, 0, 0)]; ry, rz = (0.062, 0.066, 0.064, 0.0575), (0.036, 0.044, 0.052, 0.0575); t = np.linspace(0, 1, m); k = np.linspace(0, 1, 4); at = lambda q, u: Pch(k, np.asarray(q))(u)
    a = np.linspace(0, TAU, n, endpoint=False); rows, uv = [], []
    for i, u in enumerate(np.r_[t, np.linspace(0, 1, 16)[1:]]):
        cap = i >= m; f = 0.0042 * (np.abs(noise(a / TAU + u * 0.25 + cap * 0.25, np.full(n, (u + cap) * 3.1), 5, 4)) ** 0.8 - 0.7) + 0.0016 * noise(a / TAU, np.full(n, (u + cap) * 9), 6, 9)
        if cap: w = u * np.pi / 2 * 0.999; c = np.array([np.sin(w) * 0.054, 0, 0]); r = np.cos(w) * (0.0575 - f)
        else: c = at(path, u); r = -f
        rows.append(np.c_[np.full(n, c[0]) - 0.35 * (np.sin(a) * (0 if cap else at(rz, u))) * (1 - u) * (not cap), c[1] + np.cos(a) * (r if cap else at(ry, u) + r), c[2] + np.sin(a) * (r if cap else at(rz, u) + r)]); uv.append(np.c_[a / TAU * 250, np.full(n, 470 + 60 * (u + cap))])
    V, F = loft(rows, (False, True)); uv = np.vstack([np.concatenate(uv), [[0, 590]]]); p = Pile(); p.add(V, F, "coat", uv=uv, sky=0.85, worn=0.0); return p.done()


def plaster(d, b=11, half=9.5, n=112, m=33):
    """A cloth plaster round the bone b of the right hand (11: the middle of the middle finger). It is stiff enough to go with the bone. uv: mm round the finger, mm along it."""
    J, R, V = d["J"], d["R"], d["V"]; c = J[b] + 0.50 * (J[b + 1] - J[b]); L = (V - c) @ R[b]; on = d["own"][:, (b - 4) // 3] & (np.abs(L[:, 2]) < half + 5) & (np.hypot(L[:, 0], L[:, 1]) < 16); L = L[on]; a0 = np.arctan2(L[:, 1], L[:, 0]); r0 = np.hypot(L[:, 0], L[:, 1]); turn = lambda t: np.angle(np.exp(1j * t))
    th = np.linspace(0, 2 * np.pi, n, endpoint=False); z = np.linspace(-half, half, m); rad_ = np.zeros((m, n))
    for i in range(m):
        for k in range(n): w = np.exp(-((turn(a0 - th[k]) * 8 / 1.2) ** 2 + ((L[:, 2] - z[i]) / 1.4) ** 2)); rad_[i, k] = (w * r0).sum() / w.sum()
    edge = np.clip((half - np.abs(z)) / 1.1, 0, 1); lap = 0.35 * (turn(th + 0.9) > 0) * (turn(th + 0.9) < 1.1); fold = 0.16 * np.sin(z[:, None] * 2.3 + 1.2 * np.sin(th * 2) + 0.6 * np.sin(th * 5 + 1)) * (0.25 + 0.75 * np.exp(-(turn(th + np.pi / 2) / 1.0) ** 2))[None] * edge[:, None]; pad = 0.40 * np.exp(-(turn(th - np.pi / 2) / 0.75) ** 4)[None] * np.exp(-(z / 6.2) ** 6)[:, None]      # the end lapped over, and the pad under the cloth on the back of the finger
    r = rad_ + (0.10 + 0.34 * edge ** 0.5)[:, None] + lap[None] * edge[:, None] + pad + fold; P = np.stack([r * np.cos(th), r * np.sin(th), np.zeros((m, n)) + z[:, None] + (0.22 * np.sin(th * 7) + 0.15 * np.sin(th * 13 + 2))[None] * (z / half)[:, None] ** 3], -1); under = P[[0, -1]].copy(); k = 1 - 1.1 / np.hypot(under[..., 0], under[..., 1]); under[..., :2] *= k[..., None]; P = np.concatenate([under[:1], P, under[1:]]); uv = np.stack([np.repeat((th * 9)[None], m + 2, 0), np.repeat(np.r_[-half, z, half][:, None], n, 1)], -1); I = np.arange((m + 2) * n).reshape(m + 2, n); F = np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4)
    p = Pile(); p.add((P.reshape(-1, 3) @ R[b].T + c) * 0.001, F, "plaster", uv=uv.reshape(-1, 2)); return p.done()


def goods(): return dict(phone=phone(), key=key())


def bench():
    """Rough stand-ins for what the movements are made for, for the bench only."""
    from see import thing; o = {}
    def one(n, V, F, k, **q): p = Pile(); p.add(np.asarray(V, float) * 0.001, F, k, **q); o["bench_" + n] = p.done()
    for k, m in (("gear", "frame"), ("brake", "frame"), ("crank", "frame"), ("handle", "key"), ("wheel", "frame")): V, F = thing(k); one(k, V, F, m, sharp=40 if k != "wheel" else None)
    box = lambda x0, x1, y0, y1, z0, z1: (np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float), np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]))
    one("door", *box(-420, 420, 0, 40, -900, 900), "shirt", sharp=30); one("desk", *box(-500, 500, -260, 400, -30, 0), "shirt", sharp=30)
    t = np.linspace(0, TAU, 48, endpoint=False); V, F = loft([np.c_[r * np.cos(t), np.full(48, y), r * np.sin(t)] for r, y in ((24, 0), (24, -3), (22.5, -4.5), (13, -4.5), (13, -9), (12, -10))], (False, True)); one("lock", V, F, "key", sharp=30)
    return o
