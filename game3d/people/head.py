"""The head: a quad cage laid over an anatomical surface, loops round eyes, mouth and nostrils, then subdivided and sculpted.

Working space here is millimetres: x to the person's left, f forward, z up; 0 is between the pupils at the front of the cornea.
Out: x = x, y = -f, z = z, in metres (see save()). Every count is a multiple of 4, so taking each 2nd or 4th line gives the lighter versions."""
import numpy as np

A = np.array


def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def spline(xs, ys, x):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(xs, ys, axis=0)(np.clip(x, xs[0], xs[-1]))


# ---------------------------------------------------------------- one person's measures
FACE = dict(
    eye=(31.8, -13.0, 0.0), ball=12.0, mouth_z=-63.0, mouth_w=25.5, seed=3)

C0 = A([0, -72.0, -15.0])

# the skull and what lies over it, without nose, lips and lids: x, f, z on the left half
LAND = A([
    # midline
    (0, -85, 113), (0, -42, 109), (0, -14, 93), (0, 0, 75), (0, 7, 58), (0, 10, 43), (0, 11.5, 31), (0, 12.0, 20), (0, 7.5, 8), (0, 5, -8), (0, 6, -25),
    (0, 11, -42), (0, 12.0, -52), (0, 10.5, -63), (0, 7.5, -75), (0, 7, -81), (0, 10.5, -92), (0, 7, -102), (0, -4, -109), (0, -22, -110), (0, -42, -107),
    (0, -130, 103), (0, -161, 74), (0, -176, 38), (0, -178, 10), (0, -168, -24), (0, -152, -48),
    # z 92
    (22, -16, 91), (40, -28, 89), (55, -48, 87), (62, -75, 88), (60, -105, 88), (46, -135, 85), (22, -152, 86),
    # z 74
    (18, -2, 74), (35, -9, 73), (52, -23, 71), (64, -45, 70), (71, -72, 70), (71, -102, 70), (61, -135, 68), (37, -157, 70),
    # z 50
    (15, 7.5, 50), (30, 4, 50), (45, -5, 50), (57, -20, 49), (66, -40, 49), (72, -64, 48), (75, -92, 48), (73, -117, 48), (61, -146, 46), (36, -169, 45),
    # z 30
    (14, 10.8, 31), (28, 8.5, 31), (41, 2.5, 31), (52, -8.5, 30), (59, -21, 30), (64, -36, 29), (69, -56, 28), (74, -86, 28), (75, -106, 28), (66, -140, 26), (44, -165, 24),
    # brow ridge
    (10, 12.0, 19), (21, 11.6, 19), (33, 9.0, 20), (43, 3.2, 19), (50.5, -5, 15), (57, -19, 16), (61.5, -35, 16), (67, -55, 14),
    # round the orbit
    (13, 0.6, 6), (18, 3.4, 11.5), (31, 4.6, 13), (43, -0.6, 11), (51.5, -11.6, 0), (47, -9.4, 1), (39, -4.6, 0), (45, -5.6, -10), (56, -20, 0), (61.5, -36, 1), (66, -55, 1), (69.5, -76, 2), (72, -96, 3), (70, -120, 0), (61, -144, -2), (42, -164, -2),
    (13, 0.0, -5), (20, -0.8, -12), (31, -0.2, -13.5), (42, -4.0, -11), (48, -7.6, -8),
    # cheek
    (17, 6.0, -22), (29, 4.2, -23), (40, 1.4, -23), (48.5, -4.6, -21), (56.3, -16, -16), (61.5, -32, -12), (65.5, -52, -11), (68, -72, -10),
    (21, 7.5, -36), (31, 4.2, -36), (41, -1.4, -36), (50, -11.4, -34), (57, -25.5, -31), (60.5, -46, -30), (64, -64, -29), (66, -80, -28),
    (14, 10.2, -50), (24, 5.6, -50), (34, 0.2, -50), (44, -9, -49), (52, -22.4, -48), (57, -41, -47), (60, -60, -46), (62, -77, -45),
    (14, 8.2, -64), (24, 3.0, -64), (32, -4.2, -64), (41, -15, -64), (48.5, -29, -63), (53.5, -46, -62), (57, -62, -61), (58.5, -77, -60),
    (12, 5.4, -79), (22, 0.6, -79), (31, -8.0, -79), (39, -20, -79), (45.5, -34, -78), (50.5, -50, -77), (54, -66, -76), (54, -80, -76),
    (11, 7.6, -93), (20, 1.0, -93), (28, -9.6, -93), (36, -23, -93), (42.5, -38, -91), (47, -54, -87),
    (13, -3, -107), (23, -13, -103), (32, -27, -98.5),
    (14, -26, -109), (24, -36, -106), (33, -50, -101), (41, -66, -95),
    # behind and below the ear
    (66, -98, -28), (63, -118, -36), (56, -96, -62), (50, -134, -42), (28, -152, -46)], float)


class Star:
    """Radius from C0 as a smooth function of direction, through the landmarks."""
    def __init__(s, P, soft=2e-4):
        M = P[P[:, 0] > 0] * A([-1, 1, 1]); P = np.vstack([P, M])
        d = P - C0; s.r0 = np.linalg.norm(d, axis=1); s.u = d / s.r0[:, None]
        n = len(P); K = s.k(s.u, s.u) + soft * np.eye(n)
        L = np.hstack([np.ones((n, 1)), s.u]); m = np.block([[K, L], [L.T, np.zeros((4, 4))]])
        s.w = np.linalg.solve(m, np.concatenate([s.r0, np.zeros(4)]))

    @staticmethod
    def k(a, b): r2 = np.maximum(((a[:, None] - b[None]) ** 2).sum(-1), 1e-16); return 0.5 * r2 * np.log(r2)

    def __call__(s, u): return s.k(u, s.u) @ s.w[:-4] + s.w[-4] + u @ s.w[-3:]


def smin(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)


def ellipsoid(p, c, r, turn=None):
    q = p - A(c, float)
    if turn is not None: q = q @ turn
    r = A(r, float); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r**2, axis=-1); return k0 * (k0 - 1) / (k1 + 1e-9)


def roundcone(p, a, b, ra, rb):
    a, b = A(a, float), A(b, float); d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)


def rot(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); i, j = {"x": (1, 2), "f": (2, 0), "z": (0, 1)}[ax]; m = np.eye(3); m[i, i] = m[j, j] = c; m[i, j], m[j, i] = -s, s; return m


class Flesh:
    """Distance to head, neck and nose together."""
    def __init__(s, land=LAND): s.star = Star(land)

    def neck(s, p):
        z = p[:, 2]; t = np.clip((-95 - z) / 95, 0, 1.2)
        cf = -92 - 6 * t; a = 50.5 + 2.5 * t + 26 * np.clip(t - 0.66, 0, 1) ** 1.5 * 2.4; b = 46.5 + 2.5 * t
        q = np.stack([p[:, 0] / a, (p[:, 1] - cf) / b], 1); r = np.linalg.norm(q, axis=1)
        d = (r - 1) * np.minimum(a, b)
        return -smin(-d, -(z + 52), 16)

    def nose(s, p):
        q = p * A([1, 1, 1]); q[:, 0] = np.abs(q[:, 0])
        n = roundcone(q, (0, 0.6, 8), (0, 5.6, -10), 7.4, 9.0)                         # the bones
        n = smin(n, roundcone(q, (0, 5.6, -10), (0, 14.6, -29), 9.0, 9.6), 3)            # cartilage
        n = smin(n, ellipsoid(q, (3.9, 19.4, -32.6), (7.4, 9.0, 8.0)), 3.0)              # the two domes of the tip
        n = smin(n, ellipsoid(q, (12.6, 10.2, -36.0), (5.6, 9.6, 7.6), rot("z", 14)), 2.6)  # wing
        n = smin(n, roundcone(q, (0, 21.0, -38.6), (0, 10.5, -42.6), 3.3, 4.0), 2.2)     # columella
        return n

    def __call__(s, p):
        d = p - C0; r = np.linalg.norm(d, axis=1); h = (r - s.star(d / r[:, None])) * 0.9
        h = smin(h, s.neck(p), 13)
        return smin(h, s.nose(p), 3.2 + 6.5 * ease((p[:, 2] + 30) / 16))

    def hit(s, o, d, far=170.0):
        """From outside inward along each ray, so the outermost skin is found."""
        t = np.full(len(o), far)
        for _ in range(90):
            g = s(o + d * t[:, None]); t = t - 0.72 * g
            if np.abs(g).max() < 0.004: break
        return o + d * t[:, None]


# ---------------------------------------------------------------- the cage
H = 52                                        # columns from the middle of the face to the middle of the back
XS = [0, 2, 4, 6, 8, 10, 12, 14.2, 16.6, 19.2, 22, 25, 28, 31, 34, 37, 40, 43, 46.2, 50, 54]    # where the first columns cross the face
ROWS = [  # height at the front, at the side, at the back
    (93, 93, 92), (84.5, 87, 84), (76.5, 80, 76), (69, 73, 68), (62, 66, 60), (55, 59, 52), (48.5, 52, 45), (42.5, 46, 38), (37, 40, 31), (31.8, 35, 24.5), (27, 30, 18), (22.4, 25.5, 12),
    (18, 21, 6), (14.2, 17, 1), (10.5, 13, -4), (6.8, 9, -9), (3, 5, -13.5), (-0.8, 1, -18), (-4.6, -3, -22), (-8.4, -7, -26), (-12.4, -11, -30), (-16.6, -15, -34), (-20.8, -19, -38),
    (-24.8, -23, -42), (-28.6, -27, -46), (-32.2, -31, -50), (-35.6, -35, -54), (-38.6, -39, -58), (-41.2, -43, -62), (-43.8, -47, -66), (-47, -51, -70), (-51, -55, -74), (-55.4, -59, -78),
    (-59.8, -63, -82), (-64.2, -66.5, -86), (-68.6, -70, -90), (-73, -73.5, -94), (-77.4, -77, -98), (-81.8, -80.5, -102), (-86.4, -84, -106), (-91, -87.5, -110), (-95.6, -91, -114), (-100.4, -94.5, -118),
    (-105, -98, -122), (-109, -101.5, -126)]
UNDER = [(-6, -111), (-14, -112), (-23, -112), (-32, -111.5), (-40.5, -112)]      # below the chin: f, z. then the neck
NECK = [-117, -124, -132, -141, -151, -162, -174]
ROUND = [47.5, 54, 60.5, 67, 74, 81, 87, 90, 93, 96, 99, 102, 105, 108, 111, 115, 119, 123, 127, 131, 135, 139, 143.5, 148, 152.5, 157, 161, 165, 169, 173, 176.5, 180]   # the rest, in degrees
EYE_C, EYE_R = (6, 20), (13, 21)              # columns and rows of the hole the lids fill
MOU_C, MOU_R = 14, (30, 40)
NOS_C, NOS_R = (2, 6), (26, 28)
EAR_C, EAR_R = (27, 35), (16, 28)


def angle_of(j, h):
    return h


def grid(fl):
    """(rows, 2H+1, 3): column 0 is the back, H the front, 2H the back again (the person's left is +)."""
    R = len(ROWS) + len(UNDER) + len(NECK); half = np.zeros((R, H + 1, 3))
    th = np.zeros(H + 1); n = len(XS)
    th[:n] = np.arctan2(XS, np.sqrt(np.maximum(82.0**2 - 0.45 * A(XS) ** 2, 1)))
    th[n:] = np.radians(ROUND)
    w_side = np.sin(np.minimum(th, np.pi / 2)) ** 2; back = th > np.pi / 2; wb = np.where(back, np.cos(th) ** 2, 0); wf = np.where(back, 0, np.cos(th) ** 2); ws = 1 - wb - wf
    for j in range(R):
        if j < len(ROWS):
            z = ROWS[j][0] * wf + ROWS[j][1] * ws + ROWS[j][2] * wb
            o = np.tile(C0, (H + 1, 1)); rad = np.full(H + 1, 84.0)
            for _ in range(7):
                d = unit(np.stack([rad * np.sin(th), rad * np.cos(th), z - C0[2]], 1)); p = fl.hit(o, d); rad = np.maximum(np.hypot(p[:, 0], p[:, 1] - C0[1]), 5)
        else:
            i = j - len(ROWS); o = np.zeros((H + 1, 3)); m = len(UNDER)
            t = min((i + 1) / m, 1.0); of = C0[1] + (-94 - C0[1]) * ease(t)
            if i < m:
                zf, zs, zb = UNDER[i][1], -101.5 - 3.6 * (i + 1), -126 - 3.5 * (i + 1); oz = C0[2] + (-100 - C0[2]) * t
                fz = UNDER[i]
                o[:] = (0, of, oz); z = zf * wf + zs * ws + zb * wb
                e = np.arctan2(fz[1] - oz, fz[0] - of); es = np.arctan2(zs - oz, 55.0); eb = np.arctan2(zb - oz, 52.0); e = e * wf + es * ws + eb * wb
                d = np.stack([np.cos(e) * np.sin(th), np.cos(e) * np.cos(th), np.sin(e)], 1)
            else:
                k = i - m; zf = NECK[k]; zs = zf - 6 + 0.8 * k; zb = zf - 28 + 3.5 * k; z = zf * wf + zs * ws + zb * wb
                o = np.stack([0 * z, 0 * z - 94 - 0.05 * (-z - 100), z], 1); d = np.stack([np.sin(th), np.cos(th), 0 * th], 1)
            p = fl.hit(o, d)
        half[j] = p
    left = half; right = half * A([-1, 1, 1])
    return np.concatenate([right[:, ::-1], left[:, 1:]], 1)


def coons(top, bottom, left, right):
    m, n = len(top) - 1, len(left) - 1; u = np.linspace(0, 1, m + 1)[None, :, None]; v = np.linspace(0, 1, n + 1)[:, None, None]
    S = (1 - v) * top[None] + v * bottom[None] + (1 - u) * left[:, None] + u * right[:, None]
    return S - ((1 - u) * (1 - v) * top[0] + u * (1 - v) * top[-1] + (1 - u) * v * bottom[0] + u * v * bottom[-1])


class Mesh:
    def __init__(s): s.V, s.F, s.tag = [], [], []
    def add(s, P, tag=""): k = len(s.V); s.V += [tuple(p) for p in np.asarray(P).reshape(-1, 3)]; s.tag += [tag] * (len(s.V) - k); return np.arange(k, len(s.V)).reshape(np.asarray(P).shape[:-1])
    def quads(s, I, keep=lambda j, i: True):
        for j in range(I.shape[0] - 1):
            for i in range(I.shape[1] - 1):
                if keep(j, i): s.F.append((I[j, i], I[j + 1, i], I[j + 1, i + 1], I[j, i + 1]))
    def ring(s, a, b):
        """a: outer loop, b: inner loop, same length and direction (anticlockwise seen from outside)."""
        n = len(a)
        for i in range(n): s.F.append((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))


def hole(I, r, c):
    """Indices round a rectangular hole, starting top left (seen from the front, the person's right), going down first: anticlockwise from outside."""
    r0, r1 = r; c0, c1 = c
    return np.concatenate([I[r0:r1, c0], I[r1, c0:c1], I[r1:r0:-1, c1], I[r0, c1:c0:-1]])


def loft(curves, ts):
    """Rows of points through control loops (k, n, 3) at parameters ts, smooth across the loops."""
    from scipy.interpolate import CubicSpline
    K = np.asarray(curves); k = np.arange(len(K)); return CubicSpline(k, K, axis=0, bc_type="natural")(ts)


# ---------------------------------------------------------------- lids
UP = A([(-15, -1.6), (-12.6, 0.2), (-9, 2.1), (-5, 3.4), (-1, 3.9), (3.2, 3.8), (7.4, 3.0), (10.6, 1.8), (12.9, 0.5)])
LOW = A([(-15, -1.6), (-12, -2.8), (-8, -4.0), (-3, -4.9), (2, -5.15), (6.6, -4.5), (10.2, -2.5), (12.9, 0.5)])
CREASE_UP = A([(-17.4, -1.0, -5.0), (-15.8, 2.6, -4.4), (-11.5, 5.6, -3.2), (-6, 7.5, -2.4), (0, 8.2, -2.3), (6, 7.8, -3.1), (11, 6.0, -5.0), (14.8, 3.4, -7.6), (16.8, 0.2, -9.9)])
CREASE_LOW = A([(-17.4, -1.0, -5.0), (-15, -5.2, -4.8), (-10, -8.6, -3.6), (-4, -10.6, -2.7), (2, -11.0, -2.8), (8, -9.8, -3.9), (13, -6.0, -7.4), (16.8, 0.2, -9.9)])


def along(P, u, bend=0.35):
    """Points along a polyline-spline by a parameter that gathers toward both ends."""
    from scipy.interpolate import PchipInterpolator, CubicSpline
    P = np.asarray(P, float); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); l /= l[-1]
    t = (1 - bend) * u + bend * (0.5 - 0.5 * np.cos(np.pi * u)); return CubicSpline(l, P, axis=0)(t)


def lids(fl, B, face):
    """Rings from the hole's edge B (n, 3) in to the back of the lids, for the person's left eye."""
    E_ = A(face["eye"]); n = len(B); half = n // 2; k0 = (EYE_R[1] - EYE_R[0]) // 2
    k = (np.arange(n) - k0) % n; low = k <= half; u = np.where(low, k / half, (n - k) / half)      # 0 at the nose, 1 at the temple
    m = np.where(low[:, None], along(LOW, u), along(UP, u)); c = np.where(low[:, None], along(CREASE_LOW, u, 0.2), along(CREASE_UP, u, 0.2))
    back = spline([-15, -12.5, -9, -5, 0, 5, 9, 11.3, 12.9], [-6.9, -7.6, -5.9, -2.6, -1.4, -2.6, -5.9, -9.3, -11.3], m[:, 0]) - E_[1]      # depth from the ball's middle
    post = np.stack([m[:, 0], back, m[:, 1]], 1); r = np.linalg.norm(post, axis=1, keepdims=True)
    post = post * np.maximum(1, 12.12 / r); side = np.where(low, -1.0, 1.0); edge = np.sin(np.pi * u) ** 0.6
    out = unit(post)
    ant = post + out * (0.5 + 1.15 * edge)[:, None] + np.stack([0 * u, 0 * u, side * 0.35 * edge], 1)
    mid = (post + ant) / 2 + out * 0.12
    cr = np.stack([c[:, 0], c[:, 2] - E_[1], c[:, 1]], 1)
    dirn = lambda f, lift: (lambda q: unit(q) * ((1 - f) * np.linalg.norm(ant, axis=1) + f * np.linalg.norm(cr, axis=1) + lift * edge)[:, None])((1 - f) * ant + f * cr)
    in_ = post * A([1, 1, 1]) + np.stack([0 * u, -3.0 * edge - 0.5, side * 3.6 * edge], 1); in_ = unit(in_) * np.maximum(12.15, np.linalg.norm(in_, axis=1))[:, None]; e_ = ease((edge - 0.30) / 0.30)[:, None]; in_ = in_ * e_ + unit(post * A([1, 1, 0.8])) * 11.98 * (1 - e_)
    b = B - E_
    nz = unit(b - cr)
    fold = np.where(low, 0.15, 1.0) * edge
    f1 = cr + (b - cr) * 0.13 + A([0, 1, 0]) * (2.1 * fold)[:, None] + np.stack([0 * u, 0 * u, -1.0 * fold], 1)
    f2 = cr + (b - cr) * 0.42 + A([0, 1, 0]) * (2.3 * fold)[:, None]
    f3 = cr + (b - cr) * 0.72 + A([0, 1, 0]) * (1.1 * fold)[:, None]
    rings = [f3, f2, f1, cr, dirn(0.80, 0.25), dirn(0.45, 0.45), dirn(0.16, 0.25), ant, mid, post, (post + in_) / 2, in_]
    return [q + E_ for q in rings]


# ---------------------------------------------------------------- lips
def lips(fl, B, face):
    S, Z = face["mouth_w"], face["mouth_z"]; n = len(B); half = n // 2; k0 = (MOU_R[1] - MOU_R[0]) // 2
    k = (np.arange(n) - k0) % n; low = k <= half; u = np.where(low, k / half, (n - k) / half); s = S * ((2 * u - 1) * 0.45 - 0.55 * np.cos(np.pi * u))
    a = np.abs(s); q = a / S; side = np.where(low, -1.0, 1.0)
    line = spline([0, 3.5, 9, 18, 23, 25.5], [-0.5, -0.1, 0.45, 0.0, -0.45, -0.6], a) + Z
    hu = spline([0, 2, 4.6, 10, 17, 22, 25.5], [6.2, 6.6, 7.4, 6.4, 4.2, 2.1, 0.35], a); hl = spline([0, 8, 15, 21, 25.5], [8.2, 8.3, 6.6, 3.3, 0.35], a)
    h = np.where(low, hl, hu); full = np.sqrt(np.clip(1 - q**3.2, 0, 1)); arch = -(s**2) / (2 * 38.0) - 1.6 * q**6
    def at(t, f, dz=0.0):                         # t of the lip's height out from the line, f forward there, dz beyond it
        return np.stack([s * (1 + 0.012 * np.maximum(t, 0)) + np.sign(s) * q**8 * (0.55 * max(t, 0) + 0.85 * abs(dz)), arch + f, line + side * (h * t + dz)], 1)
    pick = lambda up, lo: np.where(low, lo, up)
    F0 = 11.0
    edge_f = lambda up, lo: F0 + pick(up, lo) * full
    rings = [at(1.0, edge_f(2.6, -1.7), 3.6), at(1.0, edge_f(3.75, -0.35), 1.2), at(1.0, edge_f(3.9, 0.35)), at(0.82, edge_f(4.95, 2.5)), at(0.56, edge_f(5.15, 3.9)), at(0.30, edge_f(4.3, 3.7)), at(0.10, edge_f(2.3, 2.1)),
             at(0.0, F0 - 0.2 + 0 * s), at(0.0, F0 - 2.4 + 0 * s, 0.05), at(0.0, F0 - 6.0 + 0 * s, 1.2), at(0.0, F0 - 9.0 + 0 * s, 4.0)]
    R1 = rings[0]; g = R1.copy(); g[:, 1] = 60; g = fl.hit(g, np.tile(A([0, 1.0, 0]), (n, 1)), 0.0); R1[:, 1] = g[:, 1] + np.where(low, 0.0, 0.9) * full; outs = []
    for t in (0.70, 0.36):
        p = R1 + (B - R1) * t; g = p.copy(); g[:, 1] = 60; g = fl.hit(g, np.tile(A([0, 1.0, 0]), (n, 1)), 0.0); p[:, 1] += (g[:, 1] - p[:, 1]) * (0.35 + 0.6 * t); outs.append(p)
    return outs + rings


# ---------------------------------------------------------------- nostrils: an outline on the underside of the nose
def nostril_edge(fl, n, h_):
    """Loop for the person's left, in hole order: starts front-inner (toward the tip), down (back) the inner side, across, up the outer side."""
    k = np.arange(n); a = 2 * np.pi * (k + 0.5 * 0 - h_ / 2) / n                      # 0: middle of the inner side
    c, long_, wide, t = A([7.4, 13.0]), 5.6, 2.9, np.radians(24)
    x, y = -np.cos(a) * wide, -np.sin(a) * long_; x = x * (1 + 0.25 * -y / long_)
    p = np.stack([c[0] + x * np.cos(t) - y * np.sin(t), c[1] + x * np.sin(t) + y * np.cos(t)], 1)
    o = np.stack([p[:, 0], p[:, 1], np.full(n, -80.0)], 1); return fl.hit(o, np.tile(A([0, 0, 1.0]), (n, 1)), 0.0 * k) if False else up(fl, o)


def up(fl, o):
    o = o.copy(); o[:, 2] = -47.5
    for _ in range(120): o[:, 2] += 0.6 * fl.nose(o)
    return o


def nostril(B):
    c = B.mean(0); q = B - c
    c2 = c + A([0.2, 0.0, 0.2])
    in1 = c2 + q * 0.80 + A([0, 0, 0.5]); in2 = c2 + q * 0.70 + A([-0.2, -0.8, 3.0]); in3 = c2 + q * 0.62 + A([-0.6, -3.0, 7.5]); in4 = c2 + q * 0.4 + A([-1.0, -6.0, 11])
    return [in1, in2, in3, in4]


# ---------------------------------------------------------------- the ear
RIM = A([(-9.5, 10), (-9.6, 5), (-10.4, 0), (-10.6, -5), (-10, -10), (-8.8, -15), (-7.4, -20), (-6.2, -24.5), (-3.8, -28.6), (0.4, -30.8), (5.4, -29.8), (10, -26), (14, -20.4), (18.6, -13), (22, -4.6), (24, 5), (23.7, 14.6), (20.6, 23), (14.6, 29), (7.6, 31.4), (0.8, 30), (-5, 25), (-8.4, 17.6)])   # closed: down the front, round the lobe, up the back
HELIX = [(3.4, 1.2), (-2.6, 3.4), (-6.0, 7.6), (-6.9, 13), (-5.6, 19.6), (-1.8, 25), (4, 28), (10.4, 27.4), (16.4, 23.4), (20, 15.6), (20.8, 6), (19, -3.4), (15.6, -11.6), (12, -17.6)]
ANTI = [(1.4, -12.6), (6.6, -12.4), (10.4, -8.4), (12.4, -1.6), (12.4, 5.6), (10.0, 12)]
CRUS_UP, CRUS_LOW = [(10.6, 10.4), (7.0, 16.4), (3.6, 21)], [(11, 9), (5.6, 11.2), (-1.4, 11.2)]


def seg(P, L):
    """Distance from 2-D points to a rounded line, and how far along it (0..1)."""
    L = A(L, float); l = np.linalg.norm(np.diff(L, axis=0), axis=1); c = np.concatenate([[0], np.cumsum(l)]); best, at = np.full(len(P), 1e9), np.zeros(len(P))
    for a, b, l0, d0 in zip(L, L[1:], c, l):
        t = np.clip(((P - a) @ (b - a)) / d0**2, 0, 1); d = np.linalg.norm(P - a - t[:, None] * (b - a), axis=1); k = d < best; best[k] = d[k]; at[k] = (l0 + t * d0)[k] / c[-1]
    return best, at


def smooth_line(L, n=40):
    from scipy.interpolate import CubicSpline
    L = A(L, float); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]); return CubicSpline(l, L)(np.linspace(0, l[-1], n))


def pinna(P):
    """Height of the ear's front out of its plane, at (back, up) in mm."""
    x, y = P[:, 0], P[:, 1]; g = lambda d, w: np.exp(-(d / w) ** 2)
    w = 1.2 + 0.0 * x
    bowl = np.linalg.norm((P - (2.4, -3.0)) / (9.2, 9.4), axis=1); w -= 9.0 * (1 - ease((bowl - 0.35) / 0.72))                       # concha
    cym = np.linalg.norm((P - (3.0, 7.0)) / (6.6, 3.8), axis=1); w -= 6.0 * (1 - ease((cym - 0.3) / 0.8))                         # the hollow above it
    d, t = seg(P, smooth_line(HELIX)); w += 5.4 * g(d, 2.7) * ease(t / 0.16 + 0.15) * (1 - 0.75 * ease((t - 0.80) / 0.2))
    d2, t2 = seg(P, smooth_line(ANTI)); w += 6.2 * g(d2, 3.7) * (1 - 0.35 * ease((t2 - 0.6) / 0.4)) * (0.62 + 0.38 * ease(t2 / 0.3))
    d3, t3 = seg(P, smooth_line(CRUS_UP)); w += 3.0 * g(d3, 3.6) * (1 - 0.7 * t3); d4, t4 = seg(P, smooth_line(CRUS_LOW)); w += 3.4 * g(d4, 2.0) * (1 - 0.55 * t4)
    w -= 2.0 * g(seg(P, smooth_line([(17.4, 14), (17.2, 4), (15, -6)]))[0], 2.2)                                                # scapha, the groove under the rim
    w += 7.0 * g(np.linalg.norm((P - (-6.8, -5.2)) / (1.0, 1.55), axis=1), 3.3)                                                # tragus
    w += 3.0 * g(np.linalg.norm(P - (1.6, -13.0), axis=1), 3.2) - 3.4 * g(np.linalg.norm(P - (-3.6, -12.4), axis=1), 2.6)            # antitragus, notch
    w -= 6.0 * g(np.linalg.norm(P - (-3.0, -4.4), axis=1), 3.2)                                                                # toward the canal
    w += 1.6 * g(np.linalg.norm((P - (2.4, -23.4)) / (1.3, 1.0), axis=1), 6.0)                                                 # lobe
    return w


EAR_AT = A([73.6, -85.0, -11.0])


def ear_frame():
    s_, t_ = np.radians(24), np.radians(9)
    p = A([np.sin(s_), -np.cos(s_), 0]); p = p + 0; q = unit(A([-0.10, -np.sin(t_), np.cos(t_)])); p = unit(p - q * (p @ q)); w = -np.cross(p, q); w = w * np.sign(w[0]); return p, q, w


def ear3(P, w):
    p, q, n = ear_frame(); return EAR_AT + P[:, :1] * p + P[:, 1:2] * q + np.asarray(w)[:, None] * n


def ear_loop(fl, n):
    """Where the ear leaves the head, in hole order, and the rim point that belongs to each."""
    from scipy.interpolate import CubicSpline
    h_ = EAR_R[1] - EAR_R[0]; C = np.vstack([RIM, RIM[:1]]); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); cs = CubicSpline(l, C, bc_type="periodic")
    k = np.arange(n); lf = l[7]; rim = cs(np.where(k <= h_, lf * k / h_, lf + (l[-1] - lf) * (k - h_) / (n - h_)))
    free = np.where(k <= h_, 0.0, np.sin(np.pi * np.clip((k - h_) / (n - h_), 0, 1)) ** 0.45); free[1:h_] = 0
    root = [(-10.4, 9.5), (-10.6, 0), (-11, -8), (-9.6, -16), (-7.6, -23), (-3, -24), (1.5, -20), (4.4, -12), (5.6, -2), (5.2, 8), (2.6, 14.6), (-3.4, 16.6), (-8.4, 14)]
    Rr = np.vstack([root, root[:1]]); m = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Rr, axis=0), axis=1))]); rs = CubicSpline(m, Rr, bc_type="periodic"); mf = m[4]
    a = rs(np.where(k <= h_, mf * k / h_, mf + (m[-1] - mf) * (k - h_) / (n - h_)))
    q = ear3(a, np.zeros(n)); q[:, 0] = 125
    for _ in range(200): q[:, 0] -= 0.7 * fl(q)
    return q, rim, free


def ear_rings(fl, B, rim, free):
    """Rings with six columns: x f z, then where on the ear (back, up) and the height they stand for; the seventh says how much of the ear's own shape applies."""
    n = len(B); cc = A([1.2, -3.0]); f = free[:, None]; rows = []
    wr = pinna(rim * 0.985); thick = 3.3
    rb = ear3(rim * 0.965, wr - thick); r0 = ear3(rim, wr - 1.5)
    e0 = ear3(rim * 0.93 + cc * 0.07, pinna(rim * 0.93 + cc * 0.07))
    full = lambda P, xy, w, m: np.concatenate([P, xy, w[:, None], m[:, None]], 1); z = np.zeros(n)
    front = lambda t: B + (e0 - B) * t
    rows.append(full((1 - f) * front(0.25) + f * (B * 0.5 + rb * 0.5 + (ear3(rim, wr - 6)[:, :] - r0) * 0.12), rim, z, z))
    rows.append(full((1 - f) * front(0.5) + f * rb, rim, z, z)); rows.append(full((1 - f) * front(0.78) + f * r0, rim, z, z))
    for s in (0.93, 0.85, 0.76, 0.67, 0.57, 0.46, 0.35, 0.23, 0.12):
        P = rim * s + cc * (1 - s); w = pinna(P); rows.append(full(ear3(P, w), P, w, np.full(n, ease((0.95 - s) / 0.12) if s < 0.9 else 0.35)))
    return rows


# ---------------------------------------------------------------- everything joined
def settle(fl, m, I, cut):
    """Put the nostril and ear loops on their outlines and let the grid round them spread out, staying on the skin."""
    V = A(m.V); fixed = np.zeros(len(V), bool); near = np.full(len(V), 99)
    for r, c, name in cut:
        ix = hole(I, r, c)
        if name[:3] not in ("nos", "ear"): fixed[ix] = True; continue
        n = len(ix); lx = hole(I, r, (H + NOS_C[0], H + NOS_C[1])) if name[:3] == "nos" else hole(I, r, (H + EAR_C[0], H + EAR_C[1])); BL = V[lx].copy()
        T = nostril_edge(fl, n, r[1] - r[0]) if name[:3] == "nos" else ear_loop(fl, n)[0]
        if name[-1] == "L": m.new = getattr(m, "new", {}); m.new[name[:3]] = (BL, T); V[ix] = T
        else: BL, T = m.new[name[:3]]; o = np.linalg.norm(BL[None] * A([-1, 1, 1]) - V[ix][:, None], axis=2).argmin(1); V[ix] = T[o] * A([-1, 1, 1])
        fixed[ix] = True; near[ix] = 0
    W = 2 * H; nb = [[] for _ in V]
    for j in range(I.shape[0]):
        for i in range(W):
            a = I[j, i]
            for b in ([I[j, (i + 1) % W]] + ([I[j + 1, i]] if j + 1 < I.shape[0] else [])): nb[a].append(b); nb[b].append(a)
    for d in range(7):
        for a in np.where(near == d)[0]:
            for b in nb[a]: near[b] = min(near[b], d + 1)
    inside = np.zeros(len(V), bool)
    for r, c, name in cut: inside[I[r[0] + 1:r[1], c[0] + 1:c[1]].ravel()] = True
    mv = np.where((near > 0) & (near <= 7) & ~fixed & ~inside)[0]; k = (1 - (near[mv] - 1) / 7.5)[:, None]; mid = np.abs(V[mv, 0]) < 1e-6
    for _ in range(40):
        T = A([V[[b for b in nb[a] if not inside[b]]].mean(0) for a in mv]); V[mv] += (T - V[mv]) * 0.6 * k; V[mv[mid], 0] = 0
        for _ in range(3):
            P = V[mv]; e = 0.05; g = fl(P); G = np.stack([(fl(P + e * np.eye(3)[a]) - g) / e for a in range(3)], 1); V[mv] = P - 0.8 * (g / np.maximum((G**2).sum(1), 0.2))[:, None] * G; V[mv[mid], 0] = 0
    m.V = [tuple(p) for p in V]


def unwrap(m, I, loops):
    """Texture places in 0..1 (v up). The face gets most of the picture; the crown has its own small square, hidden by hair. Every ring sits inside its hole, so there is one seam, down the back."""
    V = A(m.V); W = 2 * H; R = I.shape[0]; face = I[14:44]; P = V[face]; dx = np.linalg.norm(np.diff(P, axis=1), axis=2); dx = np.median(dx, 0)
    c = np.abs(np.arange(W) + 0.5 - H); d = np.where(c < 21, 1.0, np.where(c < 36, 1.0 - 0.36 * ease((c - 21) / 6), 0.64 - 0.34 * ease((c - 36) / 5))); smooth = np.arange(W + 1)
    u = np.concatenate([[0], np.cumsum(np.maximum(dx, 1.4) * d)]); u = 0.004 + 0.992 * u / u[-1]
    cols = I[:, H - 22:H + 23:2]; dz = np.median(np.linalg.norm(np.diff(V[cols], axis=0), axis=2), 1); j = np.arange(R - 1); a = len(ROWS)
    g = np.where(j < 7, 0.45 + 0.55 * ease(j / 7), np.where(j < a, 1.0, 1.0 - 0.45 * ease((j - a + 1) / 6))); v = np.concatenate([[0], np.cumsum(np.clip(dz, 1.4, 9) * g)]); v = 0.9 - 0.896 * v / v[-1]
    UV = np.zeros((len(V), 2)); done = {}
    for i in range(W): UV[I[:, i]] = np.stack([np.full(R, u[i]), v], 1)
    for name, L in loops.items():
        B = UV[L[0]]; mid = B.mean(0); T = A([V[q] for q in L]); s = np.concatenate([np.zeros((1, len(B))), np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=2), 0)]); f = s / s[-1:]
        lo, hi = B.min(0), B.max(0); keep = dict(eye=0.10, mou=0.05, nos=0.12, ear=0.06)[name[:3]]
        if name[:3] == "eye": a_ = V[L[9]]; q = np.stack([a_[:, 0], a_[:, 2]], 1); X0 = V[L[0]]; x0 = np.stack([X0[:, 0], X0[:, 2]], 1); inner = lo + (q - x0.min(0)) / (x0.max(0) - x0.min(0)) * (hi - lo); inner = inner.mean(0) + (inner - inner.mean(0)) * 0.55
        elif name == "mouth": a_ = V[L[9]]; q = np.stack([a_[:, 0], a_[:, 2]], 1); X0 = V[L[0]]; x0 = np.stack([X0[:, 0], X0[:, 2]], 1); inner = lo + (q - x0.min(0)) / (x0.max(0) - x0.min(0)) * (hi - lo); inner = inner.mean(0) + (inner - inner.mean(0)) * A([0.8, 0.0]) + (B - mid) * 0.05
        else: inner = mid + (B - mid) * keep
        for g_, q in enumerate(L[1:], 1): UV[q] = B + (inner - B) * (f[g_] * 0.97)[:, None]
        if name[:3] in ("nos", "ear"): UV[max(L[-1]) + 1] = mid
    F_ = A(m.F); ft = F_.copy(); crown = A([t == "crown" for t in m.tag]); row0 = np.zeros(len(V), bool); row0[I[0]] = True
    extra = [];
    back = np.zeros(len(V), bool); back[I[:, 0]] = True; right = np.zeros(len(V), bool); right[I[:, W - 1]] = True; seam = {}
    for k in I[:, 0]: seam[k] = len(V) + len(extra); extra.append((u[-1], UV[k, 1]))
    f = right[F_].any(1) & back[F_].any(1) & ~crown[F_].any(1); ft[f] = np.vectorize(lambda k: seam.get(k, k))(F_[f])
    capf = np.zeros(len(F_), bool); capf[-24 * (W // 2 - 24):] = True; K = {}; X = V[np.unique(F_[capf])]
    for k in np.unique(F_[capf]): K[k] = len(V) + len(extra); q = V[k]; extra.append((0.012 + 0.085 * (q[0] + 66) / 132, 0.908 + 0.085 * (q[1] + 165) / 175))
    ft[capf] = np.vectorize(K.get)(F_[capf]); m.uv, m.ft = np.vstack([UV, A(extra)]), ft


def build(face=FACE, fl=None):
    fl = fl or Flesh(); G = grid(fl); m = Mesh(); R = G.shape[0]; loops = {}
    I = m.add(G[:, :-1]); I = np.concatenate([I, I[:, :1]], 1)                      # the back seam is one line
    cut = [(EYE_R, (H + EYE_C[0], H + EYE_C[1]), "eyeL"), (EYE_R, (H - EYE_C[1], H - EYE_C[0]), "eyeR"), (MOU_R, (H - MOU_C, H + MOU_C), "mouth"),
           (EAR_R, (H + EAR_C[0], H + EAR_C[1]), "earL"), (EAR_R, (H - EAR_C[1], H - EAR_C[0]), "earR"), (NOS_R, (H + NOS_C[0], H + NOS_C[1]), "nosL"), (NOS_R, (H - NOS_C[1], H - NOS_C[0]), "nosR")]
    m.quads(I, lambda j, i: not any(r[0] <= j < r[1] and c[0] <= i < c[1] for r, c, _ in cut))
    V = lambda ix: A([m.V[k] for k in ix]); loops = {}
    settle(fl, m, I, cut)
    m.T = {}; m.I = I
    m.X = {}                                       # ear places, by vertex
    for r, c, name in cut:
        ix = hole(I, r, c); B = V(ix); n = len(B); mirror = name[-1] == "R"
        if mirror:                                # the same loop on the left, and which of its points each of ours reflects
            lx = hole(I, r, (2 * H - c[1], 2 * H - c[0])); BL = V(lx); o = np.linalg.norm(BL[None] * A([-1, 1, 1]) - B[:, None], axis=2).argmin(1)
        if name[:3] == "eye":
            if name == "eyeL": rings = lids(fl, B, face)
            else: rings = [q[o] * A([-1, 1, 1]) for q in lids(fl, BL, face)]
        elif name[:3] == "ear":
            _, rim, free = ear_loop(fl, n); rings = ear_rings(fl, BL if mirror else B, rim, free)
            if mirror: rings = [q[o] * A([-1, 1, 1, 1, 1, 1, 1]) for q in rings]
        elif name == "mouth": rings = lips(fl, B, face)
        else: rings = nostril(B)
        prev = ix; loops[name] = [ix]
        for q in rings:
            a = m.add(q[:, :3], name)
            if q.shape[1] > 3: m.X.update({k: q[i, 3:] for i, k in enumerate(a)})
            m.ring(prev, a); prev = a; loops[name].append(a)
        for g_, q in enumerate(loops[name]):                                          # what the skin is there: lip, wet edge of the lid, out of sight
            v = [0, 0, 0]
            if name == "mouth": v[0] = 1.0 if g_ >= 6 else (0.5 if g_ == 5 else 0); v[2] = 1.0 if g_ >= 12 else 0
            if name[:3] == "eye": v[1] = [0, 1, 1, 1][max(0, min(3, g_ - 8))] if g_ >= 8 else 0; v[2] = 1.0 if g_ >= 11 else 0
            if name[:3] == "nos": v[2] = max(0, (g_ - 1) / 3)
            for i_, k in enumerate(q):
                m.T[k] = v
                if name[:3] == "eye" and g_ >= 11:
                    e_ = np.sin(np.pi * abs(((i_ - (EYE_R[1] - EYE_R[0]) // 2) % len(q)) / (len(q) // 2) - 1 + (0 if True else 0))) if False else 1
                    y_ = abs(m.V[k][2]); m.T[k] = [0, 1, 1.0 if y_ > 4.2 else 0.0]

        if name[:3] in ("nos", "ear"):
            c_ = m.add(V(prev).mean(0)[None], name)[0]; n = len(prev)
            for i in range(0, n, 2): m.F.append((prev[i], prev[(i + 1) % n], prev[(i + 2) % n], c_))
    # the crown
    L = lambda a, b: A([I[0, k % (2 * H)] for k in range(a, b + (1 if b > a else -1), 1 if b > a else -1)])
    q = 12; front = L(H - q, H + q); right = L(H - q, q); left = L(H + q, 2 * H - q); back = A([I[0, k % (2 * H)] for k in range(q, -q - 1, -1)])
    S = coons(V(back), V(front), V(right[::-1]), V(left[::-1]))
    d = unit(S - C0); P = fl.hit(np.tile(C0, (d[..., 0].size, 1)), d.reshape(-1, 3)).reshape(S.shape)
    K = np.zeros(P.shape[:2], int); K[1:-1, 1:-1] = m.add(P[1:-1, 1:-1], "crown"); K[0], K[-1], K[:, 0], K[:, -1] = back, front, right[::-1], left[::-1]
    m.quads(K)
    # soften where one way of drawing meets another
    V_, F_ = A(m.V), A(m.F); w = np.zeros(len(V_))
    for name, L_ in loops.items():
        if name[:3] == "eye": w[L_[0]] = 0.8; w[L_[1]] = 0.6; w[L_[2]] = 0.25
        if name == "mouth": w[L_[0]] = 0.9; w[L_[1]] = 0.9; w[L_[2]] = 0.8; w[L_[3]] = 0.45; w[L_[4]] = 0.12
        if name[:3] == "nos": w[L_[0]] = 0.5; w[L_[1]] = 0.4
        if name[:3] == "ear": w[L_[0]] = 0.6; w[L_[1]] = 0.5; w[L_[2]] = 0.2
    a = len(ROWS); w[I[a - 2:a + len(UNDER) + 3]] = 0.8; w[I[a - 3]] = 0.4
    for r, c, name in cut:
        if name[:3] == "eye": w[I[r[0] - 1:r[1] + 2, c[0] - 1].ravel()] = 0.4; w[I[r[0] - 1:r[1] + 2, c[1] + 1].ravel()] = 0.5; w[I[r[0] - 1, c[0]:c[1]]] = 0.5; w[I[r[1] + 1, c[0]:c[1]]] = 0.5
        if name == "mouth": w[I[r[0] - 1, c[0]:c[1] + 1]] = 0.5; w[I[r[1] + 1, c[0]:c[1] + 1]] = 0.5; w[I[r[0]:r[1] + 1, c[0] - 1]] = 0.5; w[I[r[0]:r[1] + 1, c[1] + 1]] = 0.5
    e = np.unique(np.sort(np.stack([F_, np.roll(F_, -1, 1)], 2).reshape(-1, 2), 1), axis=0)
    for _ in range(9):
        s_ = np.zeros_like(V_); c_ = np.zeros(len(V_)); np.add.at(s_, e[:, 0], V_[e[:, 1]]); np.add.at(s_, e[:, 1], V_[e[:, 0]]); np.add.at(c_, e.ravel(), 1); V_ += (s_ / np.maximum(c_, 1)[:, None] - V_) * (0.6 * w)[:, None]
    m.V = [tuple(p) for p in V_]
    unwrap(m, I, loops); return m, I, loops, fl


# ---------------------------------------------------------------- Catmull-Clark
def subdivide(V, F, UV=None):
    """V (n, k), F (m, 4). Returns finer V, F. Open edges keep their line."""
    V = np.asarray(V, float); F = np.asarray(F); n, m = len(V), len(F); fc = V[F].mean(1)
    e = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2); es = np.sort(e, 1); ue, inv, cnt = np.unique(es, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); E = len(ue)
    mid = V[ue].mean(1); s = np.zeros((E, V.shape[1])); np.add.at(s, inv, np.repeat(fc, 4, 0)); inner = cnt == 2
    ep = np.where(inner[:, None], (V[ue].sum(1) + s) / 4, mid)
    val = np.zeros(n); np.add.at(val, ue.ravel(), 1); Fs = np.zeros_like(V); fcnt = np.zeros(n); np.add.at(Fs, F.ravel(), np.repeat(fc, 4, 0)); np.add.at(fcnt, F.ravel(), 1)
    Es = np.zeros_like(V); np.add.at(Es, ue.ravel(), np.repeat(mid, 2, 0))
    vp = (Fs / np.maximum(fcnt, 1)[:, None] + 2 * Es / np.maximum(val, 1)[:, None] + (val - 3)[:, None] * V) / np.maximum(val, 1)[:, None]
    be = ue[~inner]; b = np.zeros(n, bool); b[be.ravel()] = True; Bs = np.zeros_like(V); bc = np.zeros(n); np.add.at(Bs, be.ravel(), np.repeat(V[be].mean(1), 2, 0)); np.add.at(bc, be.ravel(), 1)
    vp = np.where(b[:, None], 0.5 * V + 0.5 * Bs / np.maximum(bc, 1)[:, None], vp)
    ei = inv.reshape(m, 4) + n; fi = np.arange(m) + n + E
    Q = np.stack([np.stack([F[:, i], ei[:, i], fi, ei[:, i - 1]], 1) for i in range(4)], 1).reshape(-1, 4)
    return np.vstack([vp, ep, fc]), Q


def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); o = np.zeros_like(V)
    for k in range(4): np.add.at(o, F[:, k], n)
    return unit(o)


def out(V): return np.asarray(V)[:, :3] * A([1, -1, 1]) * 0.001


def stroke(V, N, line, amp, wide, taper=True):
    """Push along the skin near a line (person's left, mirrored). amp in mm, + out."""
    L = smooth_line(line, 30); q = V * A([1, 1, 1]); q = np.stack([np.abs(V[:, 0]), V[:, 1], V[:, 2]], 1); box = ((q > L.min(0) - 3 * wide) & (q < L.max(0) + 3 * wide)).all(1); i = np.where(box)[0]
    if len(i) == 0: return np.zeros(len(V))
    d, t = seg(q[i], L); o = np.zeros(len(V)); o[i] = amp * np.exp(-(d / wide) ** 2) * (np.sin(np.pi * np.clip(t, 0.0, 1)) ** 2 if taper else 1); return o


def features(V, F):
    """The creases and planes that come from muscle and use. V in mm, finely divided."""
    N = -normals(V, F); d = np.zeros(len(V)); s = lambda *a, **k: stroke(V, N, *a, **k)
    d += s([(17.4, 5, -43.5), (19.2, 5.5, -38), (18.0, 7.5, -31), (14.4, 11, -27.4)], -1.5, 1.7)                 # behind and over the wing of the nose
    d += s([(20, 6, -40), (24.5, 7, -47), (28, 4, -55), (30.5, 0, -66), (31, -3, -74)], -1.0, 3.2) + s([(24, 8, -30), (29, 7, -38), (34, 4, -48), (37, -1, -60)], 1.2, 8)       # nasolabial
    d += s([(26.6, 2, -62.6), (28.6, 0, -65), (28.4, -1, -70)], -0.7, 1.8)                                       # corner of the mouth
    d += s([(2.9, 13, -44), (3.4, 14, -49), (4.4, 15, -55)], 0.7, 2.2) + s([(0, 13, -42), (0, 13.5, -49), (0, 14.5, -55)], -0.8, 2.6)      # philtrum
    d += s([(18, -2, -7), (22, -0.5, -13.5), (29, 0, -17.5), (38, -1.5, -19)], -0.6, 2.6)                          # tear trough
    d += s([(0, -46, -122), (0, -45, -130), (0, -46, -138)], 3.6, 9) + s([(56, -96, -62), (50, -84, -95), (38, -66, -128), (18, -54, -166)], 2.6, 9) + s([(12, -50, -118), (17, -50, -135), (12, -52, -160)], -1.6, 9)     # larynx, the long muscle of the neck
    d += s([(40, 0, -30), (45, -10, -46), (47, -20, -60)], -0.9, 9)
    d += s([(48.5, -9, -1), (52, -12, -2), (55, -15, -4)], -0.22, 0.8)
    return V + N * d[:, None]


def corners(V, F, FT, T, n):
    VU, TU = np.zeros((n, 3)), np.zeros((n, 3)); VU[FT.ravel()] = V[F.ravel()]; TU[FT.ravel()] = T[F.ravel()]; return dict(VU=VU, TU=TU)


def refine(m, levels=2):
    X = np.zeros((len(m.V), 7))
    for k, v in m.X.items(): X[k, :4] = v
    for k, v in m.T.items(): X[k, 4:] = v
    V, F = np.hstack([A(m.V), X]), A(m.F); UV, FT = m.uv, m.ft
    for _ in range(levels): V, F = subdivide(V, F); UV, FT = subdivide(UV, FT)
    m.fine = (V[:, 7:10], UV, FT)
    P = V[:, :3].copy(); k = V[:, 6] > 0.02; w = pinna(V[k, 3:5]) - V[k, 5]; nn = ear_frame()[2]; P[k] += (w * np.clip(V[k, 6], 0, 1))[:, None] * nn * np.stack([np.sign(P[k, 0]), 1 + 0 * w, 1 + 0 * w], 1)
    return P, F


if __name__ == "__main__":
    import sys, time
    from pathlib import Path
    t = time.time(); m, I, loops, fl = build(); print("cage", len(m.V), len(m.F), round(time.time() - t, 1), "s")
    V, F = refine(m, 3); V = features(V, F); T_, UV, FT = m.fine
    P = Path(__file__).resolve().parents[1] / "build/people"; P.mkdir(exist_ok=True, parents=True); np.savez(P / "clay.npz", V=out(V), F=F); np.savez(P / "head.npz", V=out(V), F=F, UV=UV, FT=FT, T=T_, **corners(V, F, FT, T_, len(UV))); print("fine", len(V), len(F), round(time.time() - t, 1))
