"""Olive. A sitting black cat, sculpted as a distance field, then skinned, then given a short coat of flat tapered locks.

She faces -y with her paws at the origin side; z 0 is what she sits on. sculpt() returns plain arrays, kept in build/kitchen beside a hash of this file."""
import hashlib
import math
from pathlib import Path

import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve()
KEEP = HERE.parents[1] / "build" / "kitchen"

HEAD_AT = Vector((-0.004, -0.044, 0.300))
HEAD_TURN = (math.radians(4), math.radians(-3), math.radians(-16))     # pitch (down is +), roll, yaw
EYE = (0.0186, -0.0355, 0.0035)
EYE_R = 0.0118


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def ell(p, c, r, rot=None):
    q = p - np.float32(c)
    if rot is not None:
        q = q @ np.float32(Euler(rot).to_matrix())
    r = np.float32(r)
    a = np.sqrt(((q / r) ** 2).sum(-1))
    b = np.sqrt(((q / (r * r)) ** 2).sum(-1))
    return a * (a - 1) / np.maximum(b, 1e-6)


def cone(p, a, b, ra, rb):
    a, b = np.float32(a), np.float32(b)
    d = b - a
    t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    return np.sqrt(((p - a - t[..., None] * d) ** 2).sum(-1)) - (ra + (rb - ra) * t)


TAIL = [(0.035, 0.146, 0.045, 0.019), (0.078, 0.148, 0.023, 0.0175), (0.120, 0.110, 0.0175, 0.0165), (0.137, 0.052, 0.0165, 0.016), (0.129, -0.010, 0.0155, 0.0152), (0.104, -0.062, 0.0150, 0.0145),
        (0.064, -0.096, 0.0145, 0.0138), (0.018, -0.109, 0.0135, 0.0128), (-0.022, -0.108, 0.013, 0.0112), (-0.045, -0.101, 0.0125, 0.0080)]


def spline(pts, n=6):
    pts = [np.array(p) for p in pts]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out + [pts[-1]]


TAIL_S = spline(TAIL, 4)


def body(p):
    d = ell(p, (0, 0.082, 0.088), (0.077, 0.080, 0.086))                                  # rump
    d = smin(d, cone(p, (0, 0.066, 0.115), (0, 0.004, 0.195), 0.073, 0.060), 0.03)         # back up to the shoulders
    d = smin(d, ell(p, (0, -0.012, 0.188), (0.056, 0.052, 0.076), (0.10, 0, 0)), 0.03)     # chest
    d = smin(d, cone(p, (0, 0.002, 0.225), HEAD_AT + Vector((0, 0.022, -0.012)), 0.052, 0.044), 0.028)
    for s in (-1, 1):
        d = smin(d, ell(p, (s * 0.040, 0.002, 0.178), (0.026, 0.040, 0.058), (0.25, 0, 0)), 0.022)       # shoulder blade
        d = smin(d, ell(p, (s * 0.066, 0.046, 0.072), (0.036, 0.074, 0.070), (0.18, 0, s * -0.12)), 0.016)   # thigh
        leg = cone(p, (s * 0.037, -0.022, 0.165), (s * 0.034, -0.030, 0.095), 0.030, 0.0215)
        leg = smin(leg, cone(p, (s * 0.034, -0.030, 0.095), (s * 0.0285, -0.050, 0.030), 0.0215, 0.0158), 0.012)
        paw = ell(p, (s * 0.0285, -0.064, 0.0165), (0.0190, 0.0250, 0.0165))
        for t in (-1.5, -0.5, 0.5, 1.5):
            paw = smin(paw, ell(p, (s * 0.0285 + t * 0.0088, -0.079 + abs(t) * 0.0032, 0.0122), (0.0058, 0.0100, 0.0108)), 0.0035)
        d = smin(d, smin(leg, paw, 0.012), 0.010)
        hind = cone(p, (s * 0.082, 0.030, 0.018), (s * 0.078, -0.030, 0.0155), 0.020, 0.0175)
        for t in (-1.5, -0.5, 0.5, 1.5):
            hind = smin(hind, ell(p, (s * 0.078 + t * 0.0088, -0.045 + abs(t) * 0.003, 0.0118), (0.0058, 0.0105, 0.0102)), 0.0035)
        d = smin(d, hind, 0.010)
    t = None
    for a, b in zip(TAIL_S, TAIL_S[1:]):
        c = cone(p, a[:3], b[:3], a[3], b[3])
        t = c if t is None else np.minimum(t, c)
    d = smin(d, t, 0.007)
    return smax(d, -(p[..., 2] - 0.0005), 0.004)                                           # flat where she sits


def head_frame():
    return Matrix.Translation(HEAD_AT) @ Euler(HEAD_TURN, "XYZ").to_matrix().to_4x4()


HEAD_M = head_frame()
R = np.float32(HEAD_M.to_3x3())


def to_head(p):
    return (p - np.float32(HEAD_AT)) @ R


def from_head(q):
    return q @ R.T + np.float32(HEAD_AT)


def head(q):
    d = ell(q, (0, 0.010, 0.006), (0.0465, 0.047, 0.040))
    d = smin(d, ell(q, (0, -0.012, 0.018), (0.030, 0.026, 0.022)), 0.014)                 # forehead
    for s in (-1, 1):
        d = smin(d, ell(q, (s * 0.0290, -0.006, -0.012), (0.0245, 0.0290, 0.0225)), 0.014)   # cheek
        d = smin(d, ell(q, (s * 0.0200, -0.0330, -0.0090), (0.0130, 0.0100, 0.0085)), 0.010)   # under the eye
        d = smin(d, ell(q, (s * 0.0180, -0.0300, 0.0145), (0.0125, 0.0110, 0.0070), (0, s * 0.25, 0)), 0.009)   # brow
    d = smin(d, cone(q, (0, -0.022, 0.0105), (0, -0.0500, -0.0030), 0.0172, 0.0098), 0.010)   # bridge
    d = smin(d, ell(q, (0, -0.0340, -0.0140), (0.0195, 0.0210, 0.0130)), 0.010)
    for s in (-1, 1):
        d = smin(d, ell(q, (s * 0.0096, -0.0485, -0.0128), (0.0122, 0.0118, 0.0090), (0, 0, s * -0.25)), 0.0035)   # whisker pad
    d = smin(d, ell(q, (0, -0.0440, -0.0235), (0.0098, 0.0100, 0.0070)), 0.0035)           # chin
    d = smax(d, -cone(q, (0, -0.0600, -0.0110), (0, -0.0590, -0.0175), 0.0009, 0.0007), 0.0012)   # the line under the nose
    for s in (-1, 1):
        e = np.float32((s * EYE[0], EYE[1], EYE[2]))
        d = smin(d, ell(q, e, (0.0136, 0.0129, 0.0130)), 0.009)                             # lids stand a little proud of the skull
        v = q - e
        a = -0.03 * s                                                                       # outer corner sits higher
        x, z = v[..., 0] * math.cos(a) - v[..., 2] * math.sin(a), v[..., 0] * math.sin(a) + v[..., 2] * math.cos(a)
        w = np.clip(1 - (x / 0.0117) ** 2, 0, 1)
        gap = np.maximum(z - 0.0036 * w ** 0.75 + 0.0002, -0.0074 * w ** 0.68 - z)            # half-lidded: the top lid is lower than it could be
        cut = np.maximum(gap, v[..., 1] + 0.003)
        cut = np.maximum(cut, np.abs(x) - 0.0117)
        d = smax(d, -cut, 0.0012)
        d = np.maximum(d, -(np.sqrt((v ** 2).sum(-1)) - (EYE_R - 0.0004)))
        # ear: a leaf of skin rolled into three quarters of a cone, open forward and a little out
        base, tip = np.float32((s * 0.0265, 0.0080, 0.0270)), np.float32((s * 0.0415, 0.0080, 0.0800))
        ax = tip - base
        h = np.linalg.norm(ax)
        ax /= h
        out = np.float32((s * 0.50, -0.86, 0.0))
        out -= ax * (out @ ax)
        out /= np.linalg.norm(out)
        side = np.cross(ax, out)
        r = q - base
        t = np.clip((r @ ax) / h, -0.4, 1.0)
        u, o = r @ side, r @ out
        prof = 0.0212 * np.clip(1 - np.clip(t, 0, 1), 0, 1) ** 0.70 * np.clip(1 + 1.6 * np.minimum(t, 0), 0.3, 1) + 0.0011
        bend = 0.0030 * np.sin(np.clip(t, 0, 1) * math.pi)
        outer = (np.sqrt((u / 1.0) ** 2 + ((o + bend) / 0.72) ** 2) - prof) * 0.72
        outer = np.maximum(outer, (r @ ax) - h)
        inner = (np.sqrt((u / 1.0) ** 2 + ((o + bend - 0.0085 - 0.004 * (1 - np.clip(t, 0, 1))) / 0.86) ** 2) - np.maximum(prof - 0.0016, 0.0001)) * 0.8
        inner = np.maximum(inner, -(r @ ax) + 0.004)
        ear = smax(outer, -inner, 0.0012)
        ear = np.maximum(ear, -(r @ ax) - 0.008)
        d = smin(d, ear, 0.0045)
    return d


def nose(q):
    d = ell(q, (0, -0.0585, -0.0048), (0.0056, 0.0036, 0.0036))
    d = smin(d, ell(q, (0, -0.0580, -0.0078), (0.0026, 0.0030, 0.0028)), 0.002)
    for s in (-1, 1):
        d = smax(d, -ell(q, (s * 0.0036, -0.0612, -0.0060), (0.0014, 0.0022, 0.0011), (0, 0, s * 0.5)), 0.0008)
    return d


def total(p):
    b = body(p)
    near = (np.abs(p - np.float32(HEAD_AT)).max(-1) < 0.125)
    if near.any():
        h = head(to_head(p[near]))
        b[near] = smin(b[near], h, 0.016)
    return b


def grid(f, lo, hi, step):
    import openvdb as vdb
    lo, hi = np.array(lo), np.array(hi)
    n = np.ceil((hi - lo) / step).astype(int) + 1
    out = np.empty(n, np.float32)
    y, z = np.meshgrid(np.arange(n[1]), np.arange(n[2]), indexing="ij")
    for i0 in range(0, n[0], 24):
        i = np.arange(i0, min(n[0], i0 + 24))
        p = np.empty((len(i), n[1], n[2], 3), np.float32)
        p[..., 0], p[..., 1], p[..., 2] = (lo[0] + i * step)[:, None, None], lo[1] + y * step, lo[2] + z * step
        out[i0:i0 + len(i)] = f(p.reshape(-1, 3)).reshape(p.shape[:3])
    band = 3 * step
    g = vdb.FloatGrid(band)
    g.copyFromArray(np.clip(out, -band, band))
    pts, tris, quads = g.convertToPolygons(0.0, 0.0)
    f_ = [tuple(int(k) for k in q[::-1]) for q in quads] + [tuple(int(k) for k in q[::-1]) for q in tris]
    return pts * step + lo, f_


def slope(f, p, e=0.0004):
    n = np.stack([f(p + np.float32(d) * e) - f(p - np.float32(d) * e) for d in np.eye(3)], -1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def flow(p):
    """Which way the coat lies, and how long it is there."""
    q = to_head(p)
    n = len(p)
    v = np.zeros((n, 3), np.float32)
    # body: down and back; a parting over the chest
    v[:] = (0, 0.35, -1)
    chest = np.clip((0.02 - p[:, 1]) / 0.03, 0, 1) * np.clip((p[:, 2] - 0.09) / 0.05, 0, 1)
    v += chest[:, None] * np.float32((0, -0.45, -0.2))
    v[:, 0] += np.sign(p[:, 0]) * 0.22 * chest
    long = 0.0080 + 0.0052 * chest
    legs = np.clip((0.12 - p[:, 2]) / 0.05, 0, 1) * np.clip((0.0 - p[:, 1]) / 0.02, 0, 1)
    v[legs > 0.5] = (0, 0.05, -1)
    long = long * (1 - 0.62 * legs)
    paws = (p[:, 2] < 0.032) & (p[:, 1] < 0.03)
    v[paws] = (0, -1, -0.15)
    long[paws] = 0.0034
    rump = np.clip((p[:, 1] - 0.03) / 0.05, 0, 1) * np.clip((0.10 - p[:, 2]) / 0.05, 0, 1) * ~paws
    v += rump[:, None] * np.float32((0, 0.7, 0.35))
    # tail
    best, way = np.full(n, 9.0, np.float32), np.zeros((n, 3), np.float32)
    for a, b in zip(TAIL_S, TAIL_S[1:]):
        c = cone(p, a[:3], b[:3], a[3], b[3])
        k = c < best
        best[k] = c[k]
        w = b[:3] - a[:3]
        way[k] = w / np.linalg.norm(w)
    t = best < 0.0035
    v[t], long[t] = way[t], 0.0135
    # head: away from the nose, back over the skull; short on the face, long at the cheeks
    m = (np.abs(q).max(1) < 0.095) & (p[:, 2] > HEAD_AT.z - 0.045)
    face = q[m]
    back = face - np.float32((0, -0.062, -0.004))
    away = np.linalg.norm(back, axis=1)
    vh = back / np.maximum(away[:, None], 1e-6)
    ear = face[:, 2] > 0.034 + 0.10 * np.clip(0.02 - np.abs(face[:, 0]), 0, 1)
    vh[ear] = np.float32((0, 0.1, 1.0))
    lh = 0.0018 + 0.0068 * np.clip((away - 0.022) / 0.045, 0, 1)
    cheek = np.clip((np.abs(face[:, 0]) - 0.026) / 0.012, 0, 1) * np.clip((0.012 - face[:, 2]) / 0.02, 0, 1)
    lh += 0.006 * cheek
    vh[:, 2] -= 0.8 * cheek
    lh[ear] = 0.0030
    blend = np.clip((q[m][:, 2] + 0.045) / 0.02, 0, 1)
    v[m] = v[m] / np.linalg.norm(v[m], axis=1, keepdims=True) * (1 - blend[:, None]) + (vh @ R.T) * blend[:, None]
    long[m] = long[m] * (1 - blend) + lh * blend
    return v, long, m


def locks(v, f, count, seed=5):
    """Flat tapered locks lying along the coat, a little lifted. Three triangles each at most."""
    rng = np.random.default_rng(seed)
    tri = np.array([t for q in f for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))[:len(q) - 2]])
    a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    mid = ((a + b + c) / 3).astype(np.float32)
    dirs, long, inhead = flow(mid)
    want = area * np.clip(0.0105 / long, 0.6, 3.0) ** 1.35                                  # short hair needs more of it
    want[mid[:, 2] < 0.004] = 0
    k = rng.choice(len(tri), count, p=want / want.sum())
    r1, r2 = np.sqrt(rng.random(count)), rng.random(count)
    p = (a[k] * (1 - r1)[:, None] + b[k] * (r1 * (1 - r2))[:, None] + c[k] * (r1 * r2)[:, None]).astype(np.float32)
    dirs, long, inhead = flow(p)
    n = slope(total, p)
    q = to_head(p)
    keep = np.ones(count, bool)
    for s in (-1, 1):                                                                      # nothing over the eyes or the nose
        keep &= np.linalg.norm((q - np.float32((s * EYE[0], EYE[1] - 0.007, EYE[2]))) / np.float32((1.25, 1, 1)), axis=1) > 0.0118
    keep &= np.linalg.norm(q - np.float32((0, -0.0600, -0.0060)), axis=1) > 0.0085
    keep &= ~((n[:, 2] < -0.6) & (p[:, 2] < 0.03))
    p, dirs, long, n = p[keep], dirs[keep], long[keep], n[keep]
    d = dirs - n * (dirs * n).sum(1, keepdims=True)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    side = np.cross(n, d)
    m = len(p)
    turn = rng.normal(0, 0.20, m)[:, None]
    # clumping: neighbours lean the same way
    wave = np.sin(p @ np.float32((210, 130, 170)) + 2 * np.sin(p @ np.float32((90, -160, 60))))[:, None] * 0.20
    d2 = d * np.cos(turn + wave) + side * np.sin(turn + wave)
    s2 = np.cross(n, d2)
    L = (long * rng.uniform(0.65, 1.35, m))[:, None]
    lift = rng.uniform(0.06, 0.24, m)[:, None]
    wide = np.clip(L * 0.085, 0.00045, 0.00090) * rng.uniform(0.8, 1.3, m)[:, None]
    root = p - n * 0.0004
    midp = p + d2 * L * 0.5 + n * L * lift * 0.62
    tip = p + d2 * L * 0.98 + n * L * lift * 0.80 + s2 * L * rng.normal(0, 0.10, m)[:, None]
    vv = np.stack([root - s2 * wide, root + s2 * wide, midp + s2 * wide * 0.8, midp - s2 * wide * 0.8, tip], 1).reshape(-1, 3)
    i = np.arange(m)[:, None] * 5
    return vv, np.concatenate([i + 0, i + 1, i + 2, i + 3], 1), np.concatenate([i + 3, i + 2, i + 4], 1)


def sculpt(count=26000):
    tag = hashlib.md5(HERE.read_bytes() + str(count).encode()).hexdigest()[:12]
    file = KEEP / f"cat_{tag}.npz"
    if file.exists():
        z = np.load(file, allow_pickle=True)
        return {k: z[k] for k in z.files}
    KEEP.mkdir(parents=True, exist_ok=True)
    cut = HEAD_AT.z - 0.030
    bv, bf = grid(lambda p: np.maximum(total(p), p[:, 2] - cut - 0.002), (-0.13, -0.135, -0.004), (0.175, 0.195, cut + 0.012), 0.0024)
    hv, hf = grid(lambda p: np.maximum(total(p), cut - p[:, 2]), (-0.085, -0.135, cut - 0.004), (0.085, 0.06, 0.41), 0.0009)
    nv, nf = grid(lambda p: nose(to_head(p)), (-0.05, -0.13, 0.27), (0.03, -0.08, 0.32), 0.00045)
    dv, df = grid(total, (-0.13, -0.135, -0.004), (0.175, 0.195, 0.41), 0.0024)
    bf = [q for q in bf if min(bv[list(q), 2]) < cut + 0.0008]                             # open ends where the two skins meet
    hf = [q for q in hf if max(hv[list(q), 2]) > cut + 0.0003]
    fv, fq, ft = locks(dv, df, count)
    out = dict(body_v=bv, body_f=np.array(bf, object), head_v=hv, head_f=np.array(hf, object), nose_v=nv, nose_f=np.array(nf, object), fur_v=fv, fur_q=fq, fur_t=ft)
    for old in KEEP.glob("cat_*.npz"):
        old.unlink()
    np.savez(file, **out)
    return out


def olive(at, turn, skin, coat, eye, nose_, whisker, mesh, tube, tris=(9000, 17000), count=26000):
    """Put her in the scene. mesh and tube come from the kit. Returns her parts."""
    s = sculpt(count)
    M = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")
    parts = []
    for key, m, faces in (("body", skin, tris[0]), ("head", skin, tris[1]), ("nose", nose_, 700)):
        f = [tuple(int(i) for i in q) for q in s[key + "_f"]]
        o = mesh(s[key + "_v"], f, m, "Olive " + key, smooth=180)
        d = o.modifiers.new("Lighter", "DECIMATE")
        d.ratio = min(1.0, faces / (2 * len(f)))
        parts.append(o)
    parts.append(mesh(s["fur_v"], [tuple(int(i) for i in q) for q in s["fur_q"]] + [tuple(int(i) for i in q) for q in s["fur_t"]], coat, "Olive coat", smooth=180))
    for sx in (-1, 1):
        e = Vector((sx * EYE[0], EYE[1], EYE[2]))
        look = Matrix.Translation(HEAD_M @ e) @ Euler(HEAD_TURN, "XYZ").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(sx * 3), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")
        # the ball, pole toward -y, so the iris is rings of the mesh; UVs carry the picture of the eye
        N, K, v, f, uv = 32, 14, [], [], []
        for j in range(K + 1):
            a = 1.75 * j / K
            r = EYE_R * (1 + 0.035 * max(0, 1 - (a / 0.75) ** 2))
            for i in range(N):
                b = 2 * math.pi * i / N
                v.append((r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), r * math.cos(a)))
        f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(K) for i in range(N)]
        f = [q[::-1] if False else (q[0], q[3], q[2], q[1]) for q in f]
        o = mesh(v, f, eye, "Olive eye", smooth=180)
        t = o.data.uv_layers.new(name="Tile")
        for l in o.data.loops:
            p = o.data.vertices[l.vertex_index].co
            t.data[l.index].uv = (0.5 + p.x / EYE_R * 0.5, 0.5 + p.y / EYE_R * 0.5)
        o["own"] = True
        o.matrix_world = look
        parts.append(o)
    rng = np.random.default_rng(3)
    for sx in (-1, 1):
        for i in range(11):
            row, k = divmod(i, 4)
            p = np.array((sx * (0.0085 + k * 0.0026), -0.0560 + k * 0.0030, -0.0098 - row * 0.0030))
            L = rng.uniform(0.038, 0.066) * (0.75 if row == 2 else 1)
            d = np.array((sx * 0.95, -0.12 + 0.16 * k, 0.24 - row * 0.26 + rng.normal(0, 0.05)))
            d /= np.linalg.norm(d)
            pts = [HEAD_M @ Vector(p + d * L * t + np.array((0, 0.010, -0.016)) * t * t) for t in np.linspace(0, 1, 5)]
            parts.append(tube(pts, 0.00015, whisker, "Olive whisker", res=0))
        for k in range(3):
            p = np.array((sx * (0.016 + k * 0.004), -0.031, 0.0215))
            d = np.array((sx * (0.25 + 0.3 * k), -0.35, 0.85))
            pts = [HEAD_M @ Vector(p + d * 0.030 * t + np.array((sx * 0.008, 0.010, -0.002)) * t * t) for t in np.linspace(0, 1, 4)]
            parts.append(tube(pts, 0.00013, whisker, "Olive brow", res=0))
    for o in parts:
        o.matrix_world = M @ o.matrix_world
    return parts
