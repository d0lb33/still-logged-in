"""Sam's boots: worn leather lace-ups, made on a last. One boot in its own space: x to the outside, y toward the toe, z up, 0 on the ground under the ankle. Metres.
boot(n, m) -> pieces {name: dict(V, F, UV, H)}; H is what the surface does that the coarse mesh does not show (metres, out along the normal), sampled by the painter.
Blender -b --factory-startup -P things/_sam_boots.py -- OUT.png    looks at one"""
import sys
import numpy as np

sys.dont_write_bytecode = True
SIZE = 1.0                                                 # 1 is Sam's; things/_sam_drape.py sets it for others
ANKLE = 0.100                                              # the ankle joint is this far off the ground
TOE = np.array([[-1.0, 0.0]])


def cr(x, xs, ys):                                         # a smooth curve through points
    from numpy import interp
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); d = np.diff(ys) / np.diff(xs); m = np.r_[d[0], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / (d[:-1] + d[1:] + 1e-18), 0), d[-1]]; i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2); h = xs[i + 1] - xs[i]; t = np.clip((x - xs[i]) / h, 0, 1); return (2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * m[i] + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * h * m[i + 1]


def ramp(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def noise(x, y, s, seed=0):
    r = np.random.default_rng(seed).random((256, 256)); i, j = np.floor(x / s).astype(int), np.floor(y / s).astype(int); a, b = x / s - i, y / s - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); g = lambda p, q: r[p % 256, q % 256]; return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b - 0.5


BACK, FRONT = -0.074, 0.222
def outline(a, off=0.0):
    """The edge of the last seen from above. a: 0 at the heel, round the outside, pi at the toe, round the inside."""
    k = (1 - np.cos(a)) / 2; y = BACK + (FRONT - BACK) * k; s = np.clip(k, 0, 1); end = np.sqrt(np.clip(1 - np.clip((s - 0.74) / 0.26, 0, 1) ** 2.3, 0, 1)) * np.sqrt(np.clip(1 - np.clip((0.13 - s) / 0.13, 0, 1) ** 2.2, 0, 1)); out = cr(s, [0, .15, .3, .5, .68, .84, 1], [.031, .0325, .0325, .0390, .0480, .0475, .0400]) * end; inn = cr(s, [0, .15, .3, .45, .66, .84, 1], [.0295, .0300, .0275, .0300, .0410, .0395, .0340]) * end; x = np.where(np.sin(a) >= 0, out, -inn); p = np.stack([x + 0.004 * ramp(s, 0.55, 1) * -1, y], -1)
    if np.ndim(off) or off:
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; n = np.stack([t[:, 1], -t[:, 0]], 1) * (1 if np.sum(p * np.stack([t[:, 1], -t[:, 0]], 1)) > 0 else -1); p = p + n * (np.asarray(off)[:, None] if np.ndim(off) else off)
    return p


def upper_at(a, t):
    """The leather's middle surface. t: 0 at the welt, 1 at the top edge."""
    yf = cr(t, [0, .10, .22, .36, .50, .62, .74, .86, 1], [.2215, .216, .198, .162, .118, .078, .047, .034, .031]); zf = cr(t, [0, .10, .22, .36, .50, .62, .74, .86, 1], [.024, .042, .058, .068, .082, .101, .126, .150, .176]); yb = cr(t, [0, .2, .4, .6, .8, 1], [-.0735, -.0775, -.0765, -.0690, -.0635, -.0645]); zb = cr(t, [0, .2, .4, .6, .8, 1], [.024, .046, .072, .102, .136, .170]); k = (1 - np.cos(a)) / 2; y = yb + (yf - yb) * k
    w0 = outline(a)[..., 0]; b = 1 + 0.045 * np.sin(np.pi * np.clip(t / 0.35, 0, 1)); sx = np.where(np.sin(a) >= 0, 1, -1); ell = np.sqrt(np.clip(1 - (2 * k - 1) ** 2, 0, 1)); half = cr(t, [0, .3, .5, .7, 1], [.045, .043, .0385, .0365, .0395]); off = -0.004 * ramp(k, 0.55, 1); w = np.abs(w0 - off) * b * (1 - ramp(t, 0.05, 0.62)) + ell * half * ramp(t, 0.05, 0.62)
    s = ramp(k, 0.0, 1.0); z = zb + (zf - zb) * (0.35 * k + 0.65 * s ** 1.5); x = sx * w + off * (1 - ramp(t, 0.1, 0.6)); return np.stack([x, y, z], -1)


def upper(n, m):
    a = np.linspace(0, 2 * np.pi, n, endpoint=True); t = np.linspace(0, 1, m); A, T = np.meshgrid(a, t); P = upper_at(A, T); U = np.stack([A / (2 * np.pi), T], -1); i = np.arange(n * m).reshape(m, n); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); return P, U, F, A, T


def leather(P, A, T):
    """The pieces the upper is sewn from, their edges, stitches and creases, as a height; and which piece is where."""
    x, y, z = np.moveaxis(P, -1, 0); h = np.zeros_like(x); piece = np.zeros_like(x); st = np.zeros_like(x); mid = np.abs(x + 0.003 * ramp(y, 0, 0.15))
    def lay(d, thick, row, tag, rows=2):                  # d: metres inside the edge of a piece laid on top
        nonlocal h, piece, st
        h += thick * ramp(d, -0.0004, 0.0007); piece = np.where(d > 0, tag, piece)
        for r in range(rows): q = 0.0024 + r * 0.0022; near = np.exp(-((d - q) / 0.00042) ** 2); dash = (np.mod(row / 0.0031, 1) < 0.74); h += near * (np.where(dash, 0.00042, -0.00035)); st = np.maximum(st, near * dash)
        h -= 0.00035 * np.exp(-((d + 0.0006) / 0.0006) ** 2)
    cap = y - (0.163 - 9.0 * np.minimum(mid, 0.05) ** 2 + 0.0); lay(cap, 0.0013, x + z, 1)                                                                          # toe cap
    q = (0.118 - 0.62 * np.clip(0.066 - z, -1, 1) * 1.3) - y - 0.010 * ramp(z, 0.05, 0.02) + 0 * x; q = np.minimum(q, (z - 0.030) * 0.9 + (0.10 - y) * 0.55); lay(q, 0.0014, y + z, 2)      # quarters over the vamp
    c = np.minimum(-0.020 - y - 0.25 * (z - 0.05), 0.098 - z - 0.35 * (y + 0.07)); lay(c, 0.0013, y - z, 3)                                                                        # heel counter
    bs = 0.0085 - np.abs(x) + 0 * y; bs = np.where(y < -0.045, bs, -1); lay(bs, 0.0011, z, 4)                                                                                     # back strap
    # the opening: tongue lies lower, the facings either side
    top = ramp(T, 0.50, 0.53); slot = 0.0105 + 0.004 * ramp(z, 0.09, 0.17); front = (np.cos(A) < -0.2); g = np.where(front, slot - mid, -1.0) ; g = np.minimum(g, (T - 0.50) * 0.19); h -= 0.0040 * ramp(g, -0.0002, 0.0010); piece = np.where(g > 0, 5, piece); near = np.exp(-((g + 0.0028) / 0.00042) ** 2) * front; dash = np.mod(z / 0.0031, 1) < 0.74; h += near * np.where(dash, 0.0004, -0.0003); st = np.maximum(st, near * dash)
    col = T - 0.955; h += 0.0016 * ramp(col, 0, 0.018) * (1 - (g > 0)); h += 0.0014 * np.exp(-((T - 0.935) / 0.02) ** 2)                                                            # rolled top edge
    # creases where the foot bends, and the leather's own unevenness
    f = ramp(z, 0.040, 0.062) * np.exp(-((y - 0.125) / 0.026) ** 2); w = y + 0.010 * noise(x, y, 0.02, 3) + 1.6 * x * x; h += f * 0.0014 * (0.65 + 1.1 * noise(x, y, 0.013, 9)) * (np.abs(np.sin(w * 2 * np.pi / 0.0165)) ** 0.6 - 0.7) ; f = np.exp(-((z - 0.108) / 0.022) ** 2) * (np.abs(x) > 0.012) * ramp(y, -0.055, 0.0); w = z + 0.35 * y + 0.016 * noise(x + y, z, 0.026, 5); h += f * 0.0011 * np.clip(0.55 + 2.0 * noise(y, z, 0.021, 11), 0, 1.4) * (np.abs(np.sin(w * 2 * np.pi / 0.021)) ** 0.7 - 0.7)
    h += 0.0011 * noise(x * 1.3 + y, z + y * 0.4, 0.017, 1) + 0.0005 * noise(x + y, z - x, 0.006, 2); return h, piece, st, g


def normals(P): u = np.gradient(P, axis=1); v = np.gradient(P, axis=0); u[:, 0] = u[:, -1] = (P[:, 1] - P[:, -2]) / 2; n = np.cross(u, v); return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-15)


def tube(C, r, k, flat=1.0, side=None):
    C = np.asarray(C, float); t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; s = np.cross(t, side if side is not None else [0, 0.02, 1.0]); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-12; b = np.cross(s, t); a = np.arange(k + 1) / k * 2 * np.pi; r = np.broadcast_to(r, len(C)); V = C[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s[:, None] + flat * np.sin(a)[None, :, None] * b[:, None]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; U = np.stack(np.broadcast_arrays(L[:, None], a[None] / (2 * np.pi)), -1); i = np.arange(V[..., 0].size).reshape(len(C), k + 1); F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); return V.reshape(-1, 3), U.reshape(-1, 2), F


def laces(fine=1):
    """Holes up both facings, the lace crossing between them, a bow whose ends hang down wet."""
    T = np.linspace(0.535, 0.915, 6); at = []
    for t in T:
        a = np.linspace(np.pi * 0.5, np.pi * 1.5, 1201); p = upper_at(a, np.full_like(a, t)); mid = p[:, 0] + 0.003 * ramp(p[:, 1], 0, 0.15); e = 0.0105 + 0.004 * ramp(p[:, 2], 0.09, 0.17) + 0.0068; n = np.array([0, 0.6, 0.8]); q = []
        for s in (1, -1): i = np.argmin(np.abs(mid - s * e)); g = p[i]; d = np.cross(p[min(i + 3, 1200)] - p[i - 3], upper_at(a[i:i + 1], np.array([t + 0.01]))[0] - g); d /= np.linalg.norm(d); d *= np.sign(d @ [0, 0.5, 0.8]); q.append((g + d * 0.0012, d))
        at.append(q)
    ey, V, U, F, base = [], [], [], [], 0
    def put(l, v, u, f): l.append((v, u, f))
    L = []
    for r in at:
        for g, d in r:                                     # brass eyelets
            s = np.cross(d, [1, 0, 0.1]); s /= np.linalg.norm(s); b = np.cross(d, s); k = np.arange(17) / 16 * 2 * np.pi; put(ey, *tube(g + d * 0.0004 + 0.0027 * (np.cos(k)[:, None] * s + np.sin(k)[:, None] * b), 0.0009, 8, side=d))
    def run(A, B, da, db, up): t = np.linspace(0, 1, 9 * fine + 1)[:, None]; m = (da + db) / 2; C = A * (1 - t) + B * t + m * (0.0012 + up * np.sin(np.pi * t)); C[0] -= da * 0.004; C[-1] -= db * 0.004; return C
    for i in range(5):
        (l0, dl0), (r0, dr0) = at[i]; (l1, dl1), (r1, dr1) = at[i + 1]; put(L, *tube(run(l0, r1, dl0, dr1, 0.0034), 0.0021, 8, 0.62)); put(L, *tube(run(r0, l1, dr0, dl1, 0.0018), 0.0021, 8, 0.62))
    (l0, d0), (r0, d1) = at[0]; put(L, *tube(run(l0, r0, d0, d1, 0.0016), 0.0021, 8, 0.62)); (l, dl), (r, dr) = at[-1]; k = (l + r) / 2 + (dl + dr) / 2 * 0.0065; f = (dl + dr) / 2
    put(L, *tube(run(l, k, dl, f, 0.002), 0.0021, 8, 0.62)); put(L, *tube(run(r, k, dr, f, 0.002), 0.0021, 8, 0.62)); a = np.linspace(0, 2 * np.pi, 15); put(L, *tube(k + 0.0028 * np.stack([np.cos(a) * 0.9, 0 * a, np.sin(a)], 1), 0.0024, 8, 0.8, side=[0, 1, 0]))
    for s in (1, -1):                                       # loops and ends, dragged down by the water in them
        t = np.linspace(0, 1, 15)[:, None]; tip = k + np.array([s * 0.036, 0.016, -0.030]); c1 = k + np.array([s * 0.020, 0.010, 0.010]); c2 = k + np.array([s * 0.022, 0.016, -0.022]); put(L, *tube(np.vstack([(1 - t) ** 2 * k + 2 * t * (1 - t) * c1 + t * t * tip, ((1 - t) ** 2 * tip + 2 * t * (1 - t) * c2 + t * t * k)[1:]]), 0.0019, 8, 0.6)); e = k + np.array([s * 0.029, 0.034, -0.062]); put(L, *tube((1 - t) ** 2 * k + 2 * t * (1 - t) * (k + np.array([s * 0.016, 0.026, -0.006])) + t * t * e, np.r_[np.full(12, 0.0019), 0.0014, 0.0014, 0.0014], 8, 0.7))
    def one(l):
        V, U, F, b = [], [], [], 0
        for v, u, f in l: V.append(v); U.append(u); F.append(f + b); b += len(v)
        return np.vstack(V), np.vstack(U), np.vstack(F)
    return one(L), one(ey)


def sole(n):
    a = np.linspace(0, 2 * np.pi, n, endpoint=True); base = outline(a[:-1]); s = (base[:, 1] - BACK) / (FRONT - BACK); spring = 0.010 * ramp(s, 0.72, 1.0) ** 1.5; heel = 1 - ramp(s, 0.300, 0.315); arch = 0.0165 * (1 - heel) * (1 - ramp(s, 0.33, 0.52)); rings, vs = [], []
    lug = np.where(np.mod(np.r_[0, np.cumsum(np.linalg.norm(np.diff(base, axis=0), axis=1))] / 0.0145, 1) < 0.62, 1.0, 0.0) * (1 - ramp(np.abs(s - 0.42), 0.12, 0.05) * (s < 0.55))
    for off, z, lu in ((-0.010, 0.0255, 0), (0.0010, 0.0252, 0), (0.0036, 0.0246, 0), (0.0045, 0.0232, 0), (0.0045, 0.0206, 0), (0.0036, 0.0196, 0), (0.0036, 0.0192, 0), (0.0042, 0.0186, 0), (0.0044, 0.0120, 0), (0.0044, 0.0085, 0), (0.0036, 0.0076, 1), (0.0036, 0.0010, 1), (0.0022, 0.0, 1), (-0.012, 0.0, 0)):
        q = outline(a[:-1], off - 0.0026 * (1 - lug) if lu else off) ; hz = 0.0195 + arch * 0; zz = np.where(z < 0.0195, 0.0195 - (0.0195 - z) * np.where(heel > 0.5, 1, 1), z); lift = np.where(z < 0.019, arch * np.clip((0.0195 - z) / 0.0195, 0, 1), 0); rings.append(np.c_[q, zz + spring + lift]); vs.append(z)
    R = np.stack([np.vstack([r, r[:1]]) for r in rings]); U = np.stack(np.broadcast_arrays(a[None] / (2 * np.pi), (np.arange(len(rings)) / (len(rings) - 1))[:, None]), -1); i = np.arange(R[..., 0].size).reshape(len(rings), n); F = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4); b = len(R) - 1
    # underside: a strip across from outside to inside
    j = np.arange(1, (n - 1) // 2); F = np.vstack([F, np.stack([i[b, j], i[b, n - 1 - j], i[b, np.minimum(n - 1 - j + 0, n - 1) - 1], i[b, j + 1]], -1)]); return R.reshape(-1, 3), U.reshape(-1, 2), F


def boot(n=96, m=40, fine=True):
    P, U, F, A, T = upper(n, m); h, piece, st, g = leather(P, A, T); N = normals(P); Q = P + N * (h[..., None] if fine else (np.clip(-0.004 * ramp(g, -0.0002, 0.001), -1, 0) + 0.0012)[..., None]); r = Q[-1]; inn = np.stack([r + [0, 0, 0.0012], r - N[-1] * 0.0035 + [0, 0, 0.0008], r - N[-1] * 0.0055 - [0, 0, 0.004], r - N[-1] * 0.0065 - [0, 0, 0.030]])
    X = np.concatenate([Q, inn]); UU = np.concatenate([U, np.stack([np.stack([U[-1, :, 0], np.full(n, 1 + 0.004 * (k + 1))], -1) for k in range(4)])]); i = np.arange(X[..., 0].size).reshape(m + 4, n); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); (lv, lu, lf), (ev, eu, ef) = laces(2 if fine else 1); sv, su, sf = sole(241 if fine else 121)
    fix = lambda V, F: F if np.sum(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * (V[F].mean(1) - [0, 0.04, 0.07])) > 0 else F[:, ::-1]
    return dict(upper=dict(V=X.reshape(-1, 3), F=fix(X.reshape(-1, 3), F), UV=UU.reshape(-1, 2)), lace=dict(V=lv, F=lf, UV=lu), eyelet=dict(V=ev, F=ef, UV=eu), sole=dict(V=sv, F=fix(sv, sf), UV=su))


def on(V, n, J, R, REST):
    """One boot's points put on foot n of the posed skeleton."""
    d = REST["toe" + n] - REST["ankle" + n]; d = d * [1, 1, 0]; d /= np.linalg.norm(d); d = d + np.array([0.10 if n == "L" else -0.10, 0, 0]) * -1; d /= np.linalg.norm(d); o = np.cross(d, [0, 0, 1.0]) * (-1 if n == "L" else 1); o *= np.sign(o[0]) * (1 if n == "L" else -1); M = np.stack([o, d, [0, 0, 1.0]], 1); return (((V - [0, 0, ANKLE]) * SIZE) @ M.T) @ R["foot" + n].T + J["ankle" + n]


if __name__ == "__main__":
    import bpy, math
    from mathutils import Vector
    B = boot(700, 420); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; col = dict(upper=(.09, .045, .022, 1), lace=(.05, .035, .025, 1), eyelet=(.4, .28, .12, 1), sole=(.03, .024, .02, 1))
    for n, p in B.items(): d = bpy.data.meshes.new(n); d.from_pydata(p["V"].tolist(), [], p["F"].tolist()); d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), bool)); o = bpy.data.objects.new(n, d); S.collection.objects.link(o); m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs[0].default_value = col[n]; b.inputs["Roughness"].default_value = 0.38 if n == "upper" else 0.6; b.inputs["Metallic"].default_value = float(n == "eyelet"); d.materials.append(m)
    f = bpy.data.meshes.new("f"); f.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); S.collection.objects.link(bpy.data.objects.new("f", f)); w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.3, .32, .36, 1)
    for p, e, s in (((-.5, .5, .6), 9, .25), ((.6, -.2, .5), 6, .3)): l = bpy.data.lights.new("l", "AREA"); l.energy, l.size = e, s; o = bpy.data.objects.new("l", l); o.location = p; o.rotation_euler = (Vector((0, .07, .08)) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)
    S.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices(); [setattr(d, "use", d.type == "METAL") for d in pr.devices]; S.cycles.device, S.cycles.samples, S.cycles.use_denoising = "GPU", 64, True; S.render.resolution_x = S.render.resolution_y = 1000; c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(c); S.camera = c; c.data.lens = 60; out = sys.argv[-1]
    for i, p in enumerate(((.45, .55, .32), (-.55, .10, .20))): c.location = p; c.rotation_euler = (Vector((0, .06, .08)) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = out.replace(".png", f"_{i}.png"); bpy.ops.render.render(write_still=True)
