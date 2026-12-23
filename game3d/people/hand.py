"""One adult hand and wrist, made in millimetres. /opt/miniconda3/bin/python3 people/hand.py -> build/people/hand.npz, hand_clay.npz
x towards the thumb, y out of the back of the hand, z towards the fingertips, origin at the middle of the wrist. As it stands it is a RIGHT hand; the left
hand is the same with x turned over.
Fingers are tubes of 12 round, each sharing its web with the next; the palm is a tube of 36; the thumb grows from a hole in its side."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); from head import A, ease, seg, smooth_line, subdivide, unit
from scipy.interpolate import PchipInterpolator as Curve
OUT = Path(__file__).resolve().parents[1] / "build/people"
rad = np.radians


def about(ax, a):
    x, y, z = unit(A(ax, float)); c, s = np.cos(a), np.sin(a); K = A([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * K + (1 - c) * K @ K


# name: knuckle, spread (towards thumb +), roll, bone lengths, resting bend at each joint, half width at the middle joint, where the web is
FING = dict(
    index=dict(at=(26.5, 3.0, 85.0), spread=4, roll=-7, bone=(43, 25.5, 23.5), bend=(7, 12, 7), w=9.6, web=24.5),
    middle=dict(at=(4.5, 5.2, 88.0), spread=0.5, roll=-1, bone=(47.5, 29.5, 24.5), bend=(9, 14, 8), w=9.8, web=26.0),
    ring=dict(at=(-16.5, 3.4, 83.0), spread=-4, roll=5, bone=(44, 28, 24.5), bend=(11, 15, 8), w=9.2, web=25.0),
    little=dict(at=(-35.0, -1.2, 74.5), spread=-12, roll=12, bone=(34, 20.5, 21.5), bend=(12, 14, 7), w=8.0, web=22.0),
    thumb=dict(at=(24.0, -11.0, 17.0), spread=0, roll=0, bone=(43, 32.0, 29.0), bend=(0, 6, 3), w=10.6, web=0))
NAMES = list(FING); LONG = NAMES[:4]
# how one person's hands differ: size, finger thickness, wrist, raised veins and cords, how far the nail runs past its bed (mm), how deep folds are
WHO = dict(hero=dict(long=1.06, size=1.0, slim=1.0, wrist=1.0, vein=1.0, cord=1.0, nail=0.8, fold=1.0),
           jules=dict(long=1.13, size=0.955, slim=0.93, wrist=0.92, vein=0.22, cord=0.42, nail=0.6, fold=0.75),
           sam=dict(long=1.08, size=1.03, slim=1.03, wrist=1.02, vein=0.75, cord=0.9, nail=0.4, fold=0.9)); ME = dict(WHO["hero"])
TH = rad(A([48, 69, 90, 111, 132, 180, 226, 248, 270, 292, 314, 360.0]))         # round a finger: 0 thumb side, 90 back, 180 far side, 270 pad


class Finger:
    def __init__(s, n):
        s.n = n; f = s.f = FING[n]; s.L = sum(f["bone"]); s.J = np.cumsum((0,) + f["bone"]); s.at = A(f["at"], float)
        if n == "thumb": d = unit(A([0.63, -0.33, 0.72])); back = unit(A([0.60, 0.74, 0.0])); back = unit(back - d * (back @ d)); s.R0 = np.stack([np.cross(back, d), back, d], 1)
        else: s.R0 = about((0, 1, 0), rad(f["spread"])) @ about((0, 0, 1), rad(f["roll"]))
        k = f["w"] / 9.8 * ME["slim"]; lg = ME.get('long', 1.0) if n != 'thumb' else 1 + (ME.get('long', 1.0) - 1) * 0.5; bone = (f['bone'][0], f['bone'][1] * lg, f['bone'][2] * lg); s.bone = bone; s.L = sum(bone); s.J = np.cumsum((0,) + bone); a, b, c = bone; j = s.J; e = s.L; t = n == "thumb"
        q = [0, 0.32 * a, 0.62 * a, a, a + 0.5 * b, a + b, a + b + 0.42 * c, a + b + 0.70 * c, e]
        s.w = Curve(q, A([11.4, 10.3, 9.5, 10.5, 8.7, 9.1, 8.2, 7.5, 6.4]) * k if not t else A([15, 14, 10.6, 11.2, 9.7, 10.6, 10.8, 9.9, 7.6]))
        s.up = Curve(q, A([10.4, 9.5, 8.7, 10.1, 7.6, 7.7, 6.4, 5.7, 4.9]) * k if not t else A([12, 11.5, 9.6, 10.2, 8.2, 8.0, 7.0, 6.0, 5.0]))
        s.dn = Curve(q, A([11, 10.6, 10.6, 8.8, 9.4, 7.5, 8.9, 8.3, 6.0]) * k if not t else A([16, 15, 11.5, 9.8, 10.6, 9.0, 11.0, 9.6, 6.2]))

    def frame(s, q):
        """Middle line, and the axes there (sideways, back, along), bending softly at each joint. q in mm from the knuckle."""
        g = np.linspace(-20, s.L + 6, 400); ang = sum(rad(b) * ease((g - j + 6) / 12) for b, j in zip(s.f["bend"], s.J)); d = np.stack([0 * g, -np.sin(ang), np.cos(ang)], 1); p = np.cumsum(d, 0) * (g[1] - g[0]); p -= A([np.interp(0, g, p[:, c]) for c in range(3)])
        q = np.asarray(q, float); a = np.interp(q, g, ang); P = np.stack([np.interp(q, g, p[:, c]) for c in range(3)], -1); O = np.zeros_like(a)
        return s.at + P @ s.R0.T, np.stack([O + 1, O, O], -1) @ s.R0.T, np.stack([O, np.cos(a), np.sin(a)], -1) @ s.R0.T, np.stack([O, -np.sin(a), np.cos(a)], -1) @ s.R0.T

    def on(s, q, th, grow=0.0):
        """A place on the skin: q mm from the knuckle, th round it."""
        q, th = np.broadcast_arrays(np.asarray(q, float), np.asarray(th, float)); r = 8.2 * (s.f["w"] / 9.8) * ME["slim"]; over = np.clip((q - (s.L - r)) / r, 0, 0.9999); sh = np.sqrt(1 - over**2.3); q_ = np.minimum(q, s.L)
        c, S_ = np.cos(th), np.sin(th); n = 2.25; k = (np.abs(c) ** n + np.abs(S_) ** n) ** (-1 / n); P, X, Y, _ = s.frame(q_)
        h = np.where(S_ > 0, s.up(q_), s.dn(q_)); drop = -1.6 * over**2; return P + X * ((s.w(q_) + grow) * k * c * sh)[..., None] + Y * (((h + grow) * k * S_) * sh + drop)[..., None]


G = {n: Finger(n) for n in NAMES}
def use(name):
    ME.update(WHO[name])
    for n in NAMES: G[n].__init__(n)


def bump(x, z, cx, cz, sx, sz, tilt=0.0):
    c, s = np.cos(rad(tilt)), np.sin(rad(tilt)); a, b = (x - cx) * c + (z - cz) * s, -(x - cx) * s + (z - cz) * c; return np.exp(-(a / sx) ** 2 - (b / sz) ** 2)


HALF = Curve([-90, -45, -12, 0, 14, 40, 66, 84, 108], [33, 30, 27.5, 28.5, 32, 37.5, 41.0, 42.0, 40.5]); MID = Curve([-90, 0, 14, 40, 84, 108], [0, 0, -0.5, -2.5, -4.5, -5.0])
TOP = Curve([-90, -45, 0, 14, 40, 70, 84, 108], [24, 21.5, 18.5, 16.5, 15.0, 15.2, 14.6, 10]); LOW = Curve([-90, -45, 0, 14, 40, 70, 90, 108], [-24, -21, -17.5, -14.5, -11.0, -10.5, -11.5, -9])


def palm(u, side, z):
    """side +1 the back, -1 the palm. u -1 little-finger edge .. 1 thumb edge."""
    x = MID(z) + u * HALF(z) * (1 + (ME["wrist"] - 1) * ease((40 - z) / 40)); arch = -0.0042 * (x - 6) ** 2 * ease(z / 60); r = (1 - np.abs(u) ** 2.7).clip(0) ** (1 / 2.3)
    t = TOP(z) - 1.0; b = LOW(z) + 1.0
    for n, a in zip(LONG, (4.2, 5.0, 4.0, 2.6)): c = G[n].at; t = t + a * bump(x, z, c[0], c[2] - 1, 7.4, 9.5) + 0.7 * bump(x, z, c[0] * 0.80 + 1, c[2] - 32, 3.4, 26, 5 * c[0] / 26); b = b - 2.6 * bump(x, z, c[0], c[2] + 3, 8.5, 9)
    t = t + 3.0 * bump(x, z, 26, 52, 9, 17, -18) - 1.4 * bump(x, z, 15, 60, 4, 16) + 2.6 * bump(x, z, -27, -6, 6.5, 8)                  # flesh between thumb and first finger; the end of the ulna
    b = b - 11.5 * bump(x, z, 25, 34, 14, 25, -24) - 7.5 * bump(x, z, -25, 30, 11, 27, 4) - 1.6 * bump(x, z, 4, -14, 3.0, 24) - 1.0 * bump(x, z, 10, -16, 2.2, 22)      # thumb and little-finger pads; wrist tendons
    y0 = -1.5 + arch * 0.8; return np.stack([x, np.where(side > 0, y0 + (t + arch - y0) * r, y0 + (b + arch * 0.5 - y0) * r), z + 0 * x], -1)


class Mesh:
    def __init__(m): m.V, m.F, m.uv, m.ft, m.tag = [], [], [], [], []
    def v(m, p, tag): m.V.append(A(p, float)); m.tag.append(tag); return len(m.V) - 1
    def t(m, p): m.uv.append(A(p, float)); return len(m.uv) - 1
    def f(m, a, b): m.F.append(list(a)); m.ft.append(list(b))


COLS = 36; SHEET = 292.0             # mm across the picture
def ring_of(n):                       # which of the 36 round the palm belong to each finger's ring
    i = LONG.index(n); return [i * 4 + k for k in range(5)], [18 + (3 - i) * 4 + k for k in range(5)]


def build():
    m = Mesh(); end = {}
    # rings where the fingers begin; neighbours share the web between them
    base = {}
    for n in LONG:
        g = G[n]; q = g.f["web"] - 5.0 * np.sin(TH); base[n] = g.on(q, TH, 0.4)
    for a, b in zip(LONG, LONG[1:]):
        for ka, kb, z in ((4, 0, -1.5), (5, 11, 0.5), (6, 10, 0.5)): p = 0.5 * (base[a][ka] + base[b][kb]); p[2] += z; base[a][ka] = base[b][kb] = p
        up, mi, lo = base[a][4], base[a][5], base[a][6]
        for ka, kb, w in ((4, 0, 0.42), (6, 10, 0.34)): p = base[a][ka] * (1 - w) + mi * w; base[a][ka] = base[b][kb] = p
    ringP = np.zeros((COLS, 3))
    for n in LONG:
        t, b = ring_of(n); ringP[t] = base[n][:5]; ringP[b] = base[n][6:11]
    ringP[17] = base["little"][5]; ringP[35] = base["index"][11]
    # ---- palm and wrist
    ROWS = A([-88, -64, -42, -24, -10, 0, 9, 18, 27, 36, 45, 54, 63, 72, 81, 90.0]); side = np.where(np.arange(COLS) < 17, 1, -1); side[17] = side[35] = 1
    ue = ((ringP[:, 0] - MID(98)) / HALF(98)).clip(-0.985, 0.985); ue[17], ue[35] = -1, 1; ids = np.zeros((len(ROWS) + 1, COLS), int)
    even = np.zeros(COLS); th = np.r_[np.linspace(24, 156, 17), 180, np.linspace(204, 336, 17), 360]; even = np.cos(rad(th)) ; even = np.sign(even) * np.abs(even) ** 0.86
    for r, z in enumerate(ROWS):
        w = ease((z - 10) / 70); u = even * (1 - w) + ue * w; far = ease((z - 40) / 50); zz = z + far * (ringP[:, 2] - 101) * 0.75; P = palm(u, side, zz)
        k = ease((z - 66) / 34) * 0.9; P = P * (1 - k * 0.45) [..., None] + (ringP + (P - ringP) * [1, 1, 1]) * 0 + 0 if False else P
        for c in range(COLS): ids[r, c] = m.v(P[c], ("palm", r, c))
    for c in range(COLS): ids[-1, c] = m.v(ringP[c], ("palm", len(ROWS), c))
    X = A(m.V)[ids]; wid = np.linalg.norm(np.roll(X[8], -1, 0) - X[8], axis=1); wid = np.roll(wid, 0); U = np.zeros(COLS + 1); st = 17                                  # the seam: along the little-finger edge
    order = [(st + i) % COLS for i in range(COLS + 1)]; U = np.concatenate([[0], np.cumsum(wid[order[:-1]])]); U = U / U[-1] * 196 + 3; high = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X.mean(1), axis=0), axis=1))]); high = high / high[-1] * 182 + 3
    tid = {(r, i): m.t((U[i], high[r])) for r in range(len(ROWS) + 1) for i in range(COLS + 1)}
    HR, HC = (8, 11), [33, 34, 35, 0]                                                          # the thumb's hole: rows 8..11, three columns round the edge
    for r in range(len(ROWS)):
        for i in range(COLS):
            c, d = order[i], order[i + 1]
            if HR[0] <= r < HR[1] and c in HC[:-1]: continue
            m.f((ids[r, c], ids[r, d], ids[r + 1, d], ids[r + 1, c]), (tid[r, i], tid[r, i + 1], tid[r + 1, i + 1], tid[r + 1, i]))
    # ---- a tube from a ring of 12
    def tube(n, first, qs, at, size):
        g = G[n]; rings = [first]; w0 = g.f["web"]
        for q in qs: a = 5.0 * (1 - ease((q - w0 - 2) / 30)) * (n != "thumb"); P = g.on(q - a * np.sin(TH), TH); rings.append([m.v(P[k], (n, float(q), k)) for k in range(12)])
        P = A(m.V)[A(rings)]; s0 = 5; o = [(s0 + i) % 12 for i in range(13)]; L_ = np.linalg.norm(np.roll(P[len(P) // 2], -1, 0) - P[len(P) // 2], axis=1)[o[:-1]]; u = np.concatenate([[0], np.cumsum(L_)]); u = u / u[-1] * size[0] + at[0]; h = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); h = h / h[-1] * size[1] + at[1]
        t = {(r, i): m.t((u[i], h[r])) for r in range(len(rings)) for i in range(13)}
        for r in range(len(rings) - 1):
            for i in range(12): c, d = o[i], o[i + 1]; m.f((rings[r][c], rings[r][d], rings[r + 1][d], rings[r + 1][c]), (t[r, i], t[r, i + 1], t[r + 1, i + 1], t[r + 1, i]))
        R = rings[-1]; pt = A(m.V)[R]; f = g.frame(g.L)[3]; mid = {}                              # the very tip: a patch 4 by 2
        grid = np.zeros((3, 5), int); grid[0] = R[0:5]; grid[1, 4] = R[5]; grid[2] = R[6:11][::-1]; grid[1, 0] = R[11]
        for c in (1, 2, 3): p = 0.5 * (m.V[grid[0, c]] + m.V[grid[2, c]]); grid[1, c] = m.v(p + f * (1.5 if c == 2 else 1.1), (n, g.L, 20 + c))
        cx, cy = u[0] + size[0] / 2, h[-1] + 8.5; c0 = pt.mean(0); ax = unit(pt[11] - pt[5]); up = unit(pt[2] - pt[8]); tg = {(r, c): m.t((cx + (m.V[grid[r, c]] - c0) @ ax, cy + (m.V[grid[r, c]] - c0) @ up)) for r in range(3) for c in range(5)}
        for r in range(2):
            for c in range(4): m.f((grid[r, c], grid[r + 1, c], grid[r + 1, c + 1], grid[r, c + 1]), (tg[r, c], tg[r + 1, c], tg[r + 1, c + 1], tg[r, c + 1]))
    for i, n in enumerate(LONG):
        g = G[n]; t, b = ring_of(n); first = [0] * 12; first[:5] = [ids[-1, c] for c in t]; first[6:11] = [ids[-1, c] for c in b]
        a_, b_ = g.J[1], g.J[2]; w = g.f["web"]; qs = [w + 0.5 * (a_ - 6 - w), a_ - 6, a_ - 2, a_ + 2, a_ + 6, (a_ + b_) / 2, b_ - 5, b_ - 1.5, b_ + 2.5, b_ + 7, g.L - 9, g.L - 5, g.L - 2.2, g.L - 0.8]
        end[n] = (first, qs, i)
    web = {}
    for a, b in zip(LONG, LONG[1:]): web[a, b] = m.v(base[a][5], (a, G[a].f["web"], 5))
    for n in LONG:
        first, qs, i = end[n]; first[5] = ids[-1, 17] if n == "little" else web[n, LONG[i + 1]]; first[11] = ids[-1, 35] if n == "index" else web[LONG[i - 1], n]; tube(n, first, qs, (4 + i * 72, 189), (66, 84 * (G[n].L - G[n].f["web"]) / 76))
    # ---- thumb: the loop round the hole, turned to suit
    loop = [ids[HR[0], c] for c in HC] + [ids[r, HC[-1]] for r in range(HR[0] + 1, HR[1])] + [ids[HR[1], c] for c in HC[::-1]] + [ids[r, HC[0]] for r in range(HR[1] - 1, HR[0], -1)]
    g = G["thumb"]; q1 = 27.0; P = g.on(q1, TH); best = min(((np.linalg.norm(A(m.V)[[L_[(s + k) % 12] for k in range(12)]] - P, axis=1).sum(), L_, s) for L_ in (loop, loop[::-1]) for s in range(12)), key=lambda t: t[0]); first = [best[1][(best[2] + k) % 12] for k in range(12)]
    a_, b_ = g.J[1], g.J[2]; tube("thumb", first, [q1 + 5, a_ - 6, a_ - 1.5, a_ + 3, a_ + 9, a_ + 17, b_ - 6, b_ - 1.5, b_ + 3, b_ + 8, g.L - 12, g.L - 7, g.L - 3, g.L - 1.0], (212, 60), (72, 88))
    used, inv = np.unique(A(m.F), return_inverse=True); new = np.full(len(m.V), -1); new[used] = np.arange(len(used)); first = [int(new[i]) for i in first]
    m.V, m.F, m.uv, m.ft, m.tag = A(m.V)[used], inv.reshape(-1, 4), A(m.uv) / SHEET, A(m.ft), [m.tag[i] for i in used]; fair(m, first); flip = np.cross(m.V[m.F[:, 2]] - m.V[m.F[:, 0]], m.V[m.F[:, 3]] - m.V[m.F[:, 1]])
    return m


def fair(m, thumb):
    """Let the webs, the root of the thumb and the knuckle row settle into one skin."""
    e = np.sort(np.stack([m.F, np.roll(m.F, -1, 1)], 2).reshape(-1, 2), 1); e = np.unique(e, axis=0); n = len(m.V); w = np.zeros(n); w[thumb] = 1; tag = m.tag
    for i, t in enumerate(tag):
        if t[0] == "palm" and t[1] == 16: w[i] = 0.55
        elif t[0] == "palm" and t[1] == 15: w[i] = 0.5
        elif t[0] == "palm" and t[1] == 14: w[i] = 0.3
        elif t[0] in LONG and t[1] <= G[t[0]].f["web"] + 0.1: w[i] = 0.4
    for _ in range(3): a = w.copy(); np.maximum.at(a, e[:, 0], w[e[:, 1]] * 0.72); np.maximum.at(a, e[:, 1], w[e[:, 0]] * 0.72) if _ < 2 else None; keep = A([t[0] == "palm" or t[0] == "thumb" for t in tag]); w = np.where(keep, a, w)
    deg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]
    for i in range(14):
        k = 0.55 if i % 2 == 0 else -0.45; s = np.zeros((n, 3)); np.add.at(s, e[:, 0], m.V[e[:, 1]]); np.add.at(s, e[:, 1], m.V[e[:, 0]]); m.V = m.V + (k * w)[:, None] * (s / deg - m.V)


def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); o = np.zeros_like(V)
    for k in range(4): np.add.at(o, F[:, k], n)
    return unit(o)


def push(V, N, line, amp, wide, taper=True):
    L = smooth_line(line, 30); i = np.where(((V > L.min(0) - 3 * wide) & (V < L.max(0) + 3 * wide)).all(1))[0]; o = np.zeros(len(V))
    if len(i): d, t = seg(V[i], L); o[i] = amp * np.exp(-(d / wide) ** 2) * (np.sin(np.pi * np.clip(t, 0, 1)) ** 2 if taper else 1)
    return o


def nail(n):
    """Where the nail sits on this finger: its root, its end, half its spread round the finger."""
    g = G[n]; c = g.bone[2]; return g.L - (0.56 * c if n != "thumb" else 0.62 * c), g.L - 3.4 + min(ME['nail'], 0.8) * 0.8, rad(47)


def lines():
    """Folds: (points, depth mm, width mm). The deep ones; the skin adds the fine ones."""
    o = []; P = lambda p, s: palm(A([(x - MID(z)) / HALF(z) for x, z in p]), A(s), A([z for _, z in p], float))
    for n in NAMES:
        g = G[n]; pad = np.linspace(rad(196), rad(344), 9); arc = lambda q, a, w, b=0.0: o.append((g.on(q + b * np.cos(pad * 2), pad), a, w))
        if n != "thumb": arc(g.f["web"] + 4.5, -0.75, 1.0, 0.8); arc(g.J[1] - 1.6, -0.75, 0.9, 0.5); arc(g.J[1] + 1.4, -0.65, 0.8, -0.5); arc(g.J[2], -0.7, 0.9, 0.4)
        else: arc(g.J[1] - 2, -0.5, 1.0, 0.6); arc(g.J[1] + 2.4, -0.45, 0.9); arc(g.J[2] - 0.4, -0.75, 1.0, 0.4)
    big = [(P([(-39, 68), (-26, 71), (-10, 73), (4, 78), (13, 88)], -1), -0.95, 1.5), (P([(35, 68), (22, 67), (6, 61), (-10, 54), (-24, 47)], -1), -0.85, 1.4), (P([(34, 66), (22, 61), (12, 48), (7, 32), (7, 16), (9, 7)], -1), -1.1, 1.6), (P([(-24, 0.5), (-10, 2.5), (8, 2), (24, 0)], -1), -0.6, 0.9), (P([(-24, -6), (-8, -5), (10, -5.5), (24, -7)], -1), -0.4, 0.9)]
    for L, a, w in big:
        k = smooth_line(L, 33); n = 5
        for i in range(n): c = k[max(0, i * 32 // (n + 1) - 1): (i + 2) * 32 // (n + 1) + 1]; o.append((c, a * (0.8 if i in (0, n - 1) else 1.0), w))
    return [(L, a * ME["fold"], w) for L, a, w in o]


VEINS = [[(-26, 70), (-27, 56), (-22, 44), (-24, 30), (-20, 14), (-22, -4), (-18, -30)], [(-6, 72), (-9, 58), (-6, 48), (-12, 38), (-22, 32)], [(16, 74), (14, 60), (9, 50), (-2, 45), (-7, 47)], [(34, 58), (30, 44), (24, 32), (26, 16), (22, 0), (24, -24), (20, -50)], [(14, 58), (20, 46), (25, 36)], [(-20, 12), (-8, 4), (6, 2), (20, -4)], [(4, 0), (2, -20), (6, -44), (0, -70)]]


def vein_lines(): return [palm(A([(x - MID(z)) / HALF(z) for x, z in v]), np.ones(len(v)), A([z for _, z in v], float)) for v in VEINS]


def features(V, F):
    N = normals(V, F); d = np.zeros(len(V))
    for L, a, w in lines(): d += push(V, N, L, a, w)
    for n, s in zip(LONG, (-1, -0.2, 0.6, 1.4)):                                                 # cords to the fingers, and the hollows beside the knuckles
        c = G[n].at; q = [(c[0] * (1 - t) + (5 + 0.22 * c[0]) * t, c[2] - 8 - t * 74) for t in np.linspace(0, 1, 7)]; L = palm(A([(x - MID(z)) / HALF(z) for x, z in q]), np.ones(7), A([z for _, z in q])); d += push(V, N, L, 1.0 * ME['cord'], 2.9)
    for L, a, w in zip(vein_lines(), (0.55, 0.40, 0.45, 0.50, 0.30, 0.22, 0.30), (2.0, 1.7, 1.7, 2.0, 1.6, 1.5, 1.7)): d += push(V, N, L, a * ME['vein'], w) * (N[:, 1] > 0)
    for a, b in zip(LONG, LONG[1:]): c = 0.5 * (G[a].at + G[b].at); L = palm(A([(c[0] - MID(z)) / HALF(z) for z in (c[2] + 6, c[2] - 2, c[2] - 12)]), np.ones(3), A([c[2] + 6, c[2] - 2, c[2] - 12])); d += push(V, N, L, -1.0, 6)
    for n in NAMES:                                                                              # the nail's bed, and the folds round it
        g = G[n]; r, e, sp = nail(n); k = g.f["w"] / 9.8 * ME["slim"]; near = np.where(np.linalg.norm(V - g.on(0.5 * (r + e), rad(90)), axis=1) < 13 * k + 3)[0]; C, X, Y, Z = g.frame(0.5 * (r + e)); q = (V[near] - C) @ np.stack([X, Y, Z], 1); up = q[:, 1] > 0; s = 0.5 * (r + e) + q[:, 2]; th = np.arctan2(q[:, 1], q[:, 0]) - np.pi / 2
        a = np.abs(th) / sp; b = (s - r) / (e - r); inside = np.minimum((1 - a) * sp * 8 * k, (s - r - 1.6 * a**2.5)); d[near] += up * (-0.42 * ease((inside + 0.1) / 0.6) + 0.42 * np.exp(-((inside + 0.75) / 0.62) ** 2) * ease((e - 0.5 - s) / 3))
    return V + N * d[:, None]


def plate(n, nu=9, nv=9):
    """The nail itself: a curved plate with a free edge. Returns points, faces, picture places (0..1 across and along)."""
    g = G[n]; r, e, sp = nail(n); u = np.linspace(-1, 1, nu); v = np.linspace(-0.10, 1.0, nv); a, b = np.meshgrid(u, v); root = r + 1.6 * np.abs(a) ** 2.5 * (1 - b); q = root + (e + ME["nail"] - 2.2 * np.abs(a) ** 2.2 - root) * b; mid = 0.62 * r + 0.38 * e
    k = g.f["w"] / 9.8 * ME["slim"]; th = np.pi / 2 - a * sp; Y = g.frame(mid)[2]; S_ = g.on(np.minimum(q, e), th); Zt = g.on(np.full_like(q, e), th) - g.on(np.full_like(q, e - 1.2), th); Zt = unit(Zt) * [1, 1, 1]; S_ = S_ + Zt * np.maximum(q - e, 0)[..., None]
    P = S_ + Y * (0.05 + 0.30 * b.clip(0, 1) ** 2 + 0.75 * (1 - np.abs(a) ** 2) - 0.55 * np.abs(a) ** 7 * (1 - 0.7 * b.clip(0, 1) ** 3) - 0.9 * np.maximum(0.06 - b, 0) * 6)[..., None]; low = P - Y * 0.42; V = np.vstack([P.reshape(-1, 3), low.reshape(-1, 3)]); I = np.arange(nu * nv).reshape(nv, nu); o = nu * nv
    F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); lip = np.stack([I[-1, :-1], I[-1, 1:], I[-1, 1:] + o, I[-1, :-1] + o], 1); return V, np.vstack([F, F[:, ::-1] + o, lip]), np.tile(np.stack([(a + 1) / 2, b.clip(0, 1)], -1).reshape(-1, 2), (2, 1))


# ---------------------------------------------------------------- bones: 0 hand, then three a digit in the order of NAMES
def frames0():
    o = [(np.zeros(3), np.eye(3))]
    for n in NAMES:
        for j in range(3): C, X, Y, Z = G[n].frame(G[n].J[j]); o.append((C, np.stack([X, Y, Z], 1)))
    return o


def weights(V, tag, F):
    """tag: for each point, how much it belongs to each digit [n, 5], from the mesh. Returns [n, 16]."""
    W = np.zeros((len(V), 16)); a = np.zeros((len(V), 5)); fr = frames0()
    for i, n in enumerate(NAMES):
        C, R = fr[1 + 3 * i]; q = (V - C) @ R
        a[:, i] = ease((q[:, 2] + 10) / 20) * np.exp(-(np.maximum(np.abs(q[:, 0]) - 6, 0) / 5) ** 2) if n != "thumb" else ease((q[:, 2] + 2) / 26) * np.exp(-(np.maximum(np.hypot(q[:, 0], q[:, 1]) - 15, 0) / 9) ** 2)
        a[:, i] = np.maximum(a[:, i] * (tag.sum(1) < 0.5) , ease(tag[:, i] * 1.0) * (a[:, i] if n == "thumb" else 1) if n == "thumb" else tag[:, i])
    e = np.sort(np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2), 1); e = np.unique(e, axis=0); deg = np.bincount(e.ravel(), minlength=len(V))[:, None]; free = np.ones(len(V))
    for i, n in enumerate(NAMES): C, R = fr[1 + 3 * i]; free *= 1 - (tag[:, i] > 0.5) * ease((((V - C) @ R)[:, 2] - (22 if n != "thumb" else 34)) / 12)
    for _ in range(5): s = np.zeros_like(a); np.add.at(s, e[:, 0], a[e[:, 1]]); np.add.at(s, e[:, 1], a[e[:, 0]]); a = a + 0.6 * free[:, None] * (s / deg - a)
    tot = a.sum(1); a = a / np.maximum(tot, 1)[:, None]; W[:, 0] = 1 - a.sum(1)
    for i, n in enumerate(NAMES):
        k = [ease((((V - fr[1 + 3 * i + j][0]) @ fr[1 + 3 * i + j][1])[:, 2] + 6.5) / 13) for j in (1, 2)]; W[:, 1 + 3 * i] = a[:, i] * (1 - k[0]); W[:, 2 + 3 * i] = a[:, i] * k[0] * (1 - k[1]); W[:, 3 + 3 * i] = a[:, i] * k[0] * k[1]
    return W


def pose(V, W, bend, spread={}, thumb=(0, 0, 0)):
    """bend: degrees at each joint of each digit, on top of how it rests. thumb: turns of its root about x, y, z."""
    fr = frames0(); O = np.zeros_like(V) + W[:, :1] * V
    for i, n in enumerate(NAMES):
        T, t = np.eye(3), np.zeros(3); b = bend.get(n, (0, 0, 0))
        for j in range(3):
            C, R = fr[1 + 3 * i + j]; c = T @ C + t; M = about(R[:, 0], rad(b[j]))
            if j == 0: M = about((0, 1, 0), rad(spread.get(n, 0))) @ M if n != "thumb" else about((1, 0, 0), rad(thumb[0])) @ about((0, 1, 0), rad(thumb[1])) @ about((0, 0, 1), rad(thumb[2])) @ M
            T = T @ M if j else M; t = c - T @ C; w = W[:, 1 + 3 * i + j][:, None]; O += w * (V @ T.T + t)
    return O


# a hand nobody thinks of, hanging: the model's own rest is bent already, so there is little to add; left and right never quite alike. LOOSE[n] -> bend, spread as a share of how the fingers stand apart, turn of the thumb's root
LOOSE = dict(L=(dict(index=(10, 22, 10), middle=(13, 25, 12), ring=(16, 28, 13), little=(18, 29, 14), thumb=(8, 12, 14)), 1.15, (-12, -40, 0)), R=(dict(index=(13, 26, 12), middle=(15, 28, 13), ring=(18, 30, 14), little=(20, 31, 15), thumb=(10, 16, 16)), 1.15, (-10, -38, 0)))
REST = dict(index=(14, 18, 8), middle=(20, 24, 11), ring=(25, 28, 13), little=(28, 28, 13), thumb=(0, 12, 10))
HOLD = dict(index=(34, 62, 34), middle=(38, 64, 34), ring=(42, 64, 34), little=(46, 62, 32), thumb=(10, 16, 26))          # round a handle
GRIP = dict(index=(48, 62, 30), middle=(54, 64, 32), ring=(58, 64, 32), little=(60, 62, 30), thumb=(0, 22, 28))


NAIL_AT = lambda i: (212 + (i % 4) * 17.5, 4 + (i // 4) * 24)            # mm on the sheet, 15 by 20 each
def out(V): return np.asarray(V)[:, :3] * 0.001


def everything(levels=3):
    m = build(); V, F = m.V, m.F; UV, FT = m.uv, m.ft
    for _ in range(levels): V, F = subdivide(V, F); UV, FT = subdivide(UV, FT)
    tn = A([[t[0] == 'thumb', t[0] != 'palm'] + [t[0] == q for q in NAMES] for t in m.tag], float); f_ = m.F; m.W = weights(m.V, tn[:, 2:], m.F); tn = np.hstack([tn, m.W])
    for _ in range(levels): tn, f_ = subdivide(tn, f_)
    m.fine = tn; V = features(V, F); nv, nf, nt, nn = [], [], [], 0
    for i, n in enumerate(NAMES): p, f, t = plate(n, 17, 17); a = NAIL_AT(i); nv.append(p); nf.append(f + nn); nt.append((t * [15, 20] + a) / SHEET); nn += len(p)
    return m, V, F, UV, FT, np.vstack(nv), np.vstack(nf), np.vstack(nt)


if __name__ == "__main__":
    who = (sys.argv[1:] or ["hero"])[0]; use(who); SZ = ME["size"]
    m, V, F, UV, FT, nv, nf, nt = everything(); VU = np.zeros((len(UV), 3)); VU[FT.ravel()] = V[F.ravel()]; N = normals(V, F); back = N[:, 1] * (1 - m.fine[:, 0]) + (N @ G['thumb'].R0[:, 1]) * m.fine[:, 0]; TU = np.zeros((len(UV), 3)); TU[FT.ravel()] = np.column_stack([back, m.fine[:, :2]])[F.ravel()]; np.savez(OUT / f"hand_{who}.npz", V=V, F=F, UV=UV, FT=FT, VU=VU, TU=TU, W=m.fine[:, 7:], CW=m.W, NW=np.repeat(np.eye(16)[[3, 6, 9, 12, 15]], len(nv) // 5, 0), NV=nv, NF=nf, NT=nt, CV=m.V, CF=m.F, CUV=m.uv, CFT=m.ft); d = np.load(OUT / f"hand_{who}.npz"); o = {}
    for k, (b, th, sp, off, turn) in dict(a=(REST, (0, 0, 0), {}, (-75, 0, 0), 180), b=(GRIP, (-20, -30, 40), {}, (75, 0, 0), 150)).items():
        R = about((0, 0, 1), rad(turn)); o["V_" + k] = out(pose(V, d["W"], b, sp, th) @ R.T + off); o["F_" + k] = F; o["V_n" + k] = out(pose(nv, d["NW"], b, sp, th) @ R.T + off); o["F_n" + k] = nf
    np.savez(OUT / f"hand_{who}_clay.npz", **o); print("cage", len(m.V), len(m.F), "fine", len(V), len(F), "size", V.min(0).round(), V.max(0).round())
    # two hands for the pictures: one seen from its back, one closed. Dark cuffs hide where the arm is cut
    cu = np.linspace(0, 2 * np.pi, 97)[:-1]; prof = [(-90, 1.02), (-90, 1.22), (-70, 1.24), (-50, 1.25), (-40, 1.26), (-37, 1.24), (-36, 1.19), (-38, 1.13), (-60, 1.09)]; ring = np.array([[(MID(z) + HALF(z) * f * np.cos(t) * (1 + 0.012 * np.sin(3 * t + z / 9)), 24 * f * np.sin(t) * (1 + 0.012 * np.cos(5 * t + z / 7)), z + 1.2 * np.sin(2 * t)) for t in cu] for z, f in prof]); I = np.arange(len(prof) * 96).reshape(-1, 96); cf = np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 4); d = np.load(OUT / f"hand_{who}.npz"); o = dict(names=["a", "b"], F=F[:, ::-1], UV=UV, FT=FT[:, ::-1], NF=nf, NT=nt, CF=cf)
    for k, (b, th, off, turn, lean) in dict(a=(REST, (0, 0, 0), (-62, 0, 0), 172, 8), b=(GRIP, (-18, -26, 30), (62, 0, 0), 12, -6)).items():
        R = about((0, 1, 0), rad(lean)) @ about((0, 0, 1), rad(turn)); f = lambda v: out(v @ R.T + off); o["V_" + k] = f(pose(V, d["W"], b, {}, th)); o["N_" + k] = f(pose(nv, d["NW"], b, {}, th)); o["C_" + k] = f(ring.reshape(-1, 3))
    np.savez(OUT / f"hand_{who}_pair.npz", **o)
