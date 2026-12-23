"""Paints everybody's clothes (somebody's own colours: "dye" in their description) on their own paper patterns: seams, stitches, puckers, wear, rain. /opt/miniconda3/bin/python3 people/coat_paint.py [CUT ...]
-> art/people/CUT_{color,rough,height}.png, one for every coat and pair of trousers in _j_cut.py, (4096; height 16 bit, mm / 4 + 0.5). sheet(cut) says where each piece lies on the picture; the game's mesh uses the same sheet."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
from scipy.spatial import cKDTree
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "cloth")]
ART = Path(__file__).resolve().parents[1] / "art/people"; N = 4096
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def ramp(x, a, b): return ease((x - a) / (b - a))
def bell(x, c, w): return np.exp(-((x - c) / w) ** 2)
def noise(n, size, seed, k=4, stretch=(1, 1)):
    """Smooth noise over the whole sheet, about 0..1; size in pixels."""
    r = np.random.default_rng(seed); o = np.zeros((n, n), np.float32); w = 0
    for i in range(k):
        a = [max(3, int(n / (size / 2**i * s)) + 3) for s in stretch]; g = r.random(a).astype(np.float32); z = zoom(g, [(n + 2) / (q - 2) for q in a], order=3)[:n, :n]; o += z * 0.55**i; w += 0.55**i
    o /= w; return np.clip((o - o.mean()) / (o.std() * 5) + 0.5, 0, 1)


def sheet(cut, gap=0.012):
    """Shelf packing. -> side of the sheet in metres, and for each piece what to add to its (u, v)."""
    box = [(p, cut.paper[cut.piece == i].min(0), cut.paper[cut.piece == i].max(0)) for i, p in enumerate(cut.names)]
    for side in np.arange(1.0, 3.0, 0.02):
        x = y = gap; high = 0; at = {}; ok = True
        for p, lo, hi in sorted(box, key=lambda b: -(b[2] - b[1])[1]):
            w, h = hi - lo
            if x + w + gap > side: x = gap; y += high + gap; high = 0
            if y + h + gap > side: ok = False; break
            at[p] = np.array([x, y]) - lo; x += w + gap; high = max(high, h)
        if ok: return float(side), at


def uvs(cut): side, at = sheet(cut); return (cut.paper + np.array([at[cut.names[i]] for i in range(len(cut.names))])[cut.piece]) / side


def layers(cut, seams, free, lines=()):
    """For every pixel: which piece, its own (u, v), how far to the nearest sewn edge and free edge, and how far along that edge."""
    side, at = sheet(cut); px = side / N; pid = np.full((N, N), -1, np.int8); U = np.zeros((N, N, 2), np.float32); ds, df, al = (np.full((N, N), 9.0, np.float32) for _ in range(3)); from matplotlib.path import Path as Poly
    for i, p in enumerate(cut.names):
        E = cut.P[p]; ring = np.vstack([c[:-1] for c in E.values()]); lo, hi = ring.min(0) - 0.004, ring.max(0) + 0.004; a, b = np.floor((lo + at[p]) / px).astype(int), np.ceil((hi + at[p]) / px).astype(int); gx, gy = np.meshgrid(np.arange(a[0], b[0]), np.arange(a[1], b[1])); q = (np.stack([gx.ravel(), gy.ravel()], 1) + 0.5) * px - at[p]; inn = Poly(ring).contains_points(q, radius=0.0); inn |= cKDTree(np.vstack([even(c, 0.001) for c in E.values()])).query(q)[0] < 0.004; q = q[inn]; Y, X = gy.ravel()[inn], gx.ravel()[inn]; pid[Y, X] = i; U[Y, X] = q
        for kind, out in ((seams, ds), (free, df)):
            C = [even(c, 0.001) for e, c in E.items() if f"{p}.{e}" in kind]
            if not C: continue
            L = np.concatenate([np.arange(len(c)) * 0.001 + 3 * j for j, c in enumerate(C)]); d, k = cKDTree(np.vstack(C)).query(q); out[Y, X] = d; m = d < 0.06; al[Y[m], X[m]] = L[k[m]]
    return side, pid, U, ds, df, al


def even(c, h): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t = np.arange(0, s[-1] + h, h); return np.stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])], 1)
def save(name, C, R, H):
    s = lambda x: np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - 0.055); f = lambda x: Image.fromarray(x).transpose(Image.FLIP_TOP_BOTTOM); f((s(C.clip(0, 1)) * 255 + 0.5).astype(np.uint8)).save(ART / f"{name}_color.png"); f((R.clip(0, 1) * 255).astype(np.uint8)).save(ART / f"{name}_rough.png"); f(((H / 4 + 0.5).clip(0, 1) * 65535).astype(np.uint16)).save(ART / f"{name}_height.png"); print(name, "height mm", H.min().round(2), H.max().round(2))


def stitch(d, al, at, long=0.0036, wide=0.0006): return bell(d, at, wide) * (np.sin(al * 2 * np.pi / long) > -0.35)


def parka(cut):
    sew = {e for s in cut.S for e in s}; every = {f"{p}.{e}" for p in cut.P for e in cut.P[p]}; side, pid, U, ds, df, al = layers(cut, sew, every - sew); n = lambda s, seed, **q: noise(N, s / side * N, seed, **q); on = pid >= 0; u, v = U[..., 0], U[..., 1]; is_ = lambda *p: np.isin(pid, [cut.names.index(x) for x in p]); body, back, front, sl, cf, hd = is_("frontL", "frontR", "back"), is_("back"), is_("frontL", "frontR"), is_("sleeveL", "sleeveR"), is_("cuffL", "cuffR"), is_("hoodL", "hoodR", "hoodM")
    H = np.zeros((N, N), np.float32); st = np.zeros_like(H); fold = np.zeros_like(H); big, mid, fine = n(0.30, 1), n(0.05, 2), n(0.008, 3)
    wob = np.sin(al * 2 * np.pi / 0.013 + 9 * mid) * 0.6 + np.sin(al * 2 * np.pi / 0.0072 + 12 * big) * 0.4                          # the pull of the thread
    H += 0.55 * ramp(ds, 0.0100, 0.0092) - 0.75 * bell(ds, 0, 0.0011) + 0.42 * wob * np.exp(-((ds - 0.005) / 0.009) ** 2); st = np.maximum(st, np.maximum(stitch(ds, al, 0.0026), stitch(ds, al, 0.0082)))
    hem = np.where(front & (np.abs(u) < 0.05) | cf, 0.0065, 0.024); H += 0.65 * ramp(df, hem + 0.001, hem) - 0.4 * bell(df, 0.0, 0.0015) + 0.40 * wob * bell(df, hem, 0.010); st = np.maximum(st, stitch(df, al, hem - 0.0022))
    def run(d, along, two=True, gather=0.0, up=0.5):                                                                             # a stitched line somewhere inside a piece
        nonlocal H, st, fold
        w = np.sin(along * 2 * np.pi / 0.011 + 8 * mid) * 0.5 + np.sin(along * 2 * np.pi / 0.019 + 7 * big) * 0.5; m = on & (np.abs(d) < 0.03); fold = np.maximum(fold, m * bell(d, 0, 0.0016)); H += m * (-0.6 * bell(d, 0, 0.0010) + up * ramp(d, 0.0002, 0.0012) * ramp(d, 0.0098, 0.0090) + (0.35 + gather) * w * bell(d, 0.004, 0.012)); st = np.maximum(st, m * stitch(d, along, 0.0026)); two and (st := np.maximum(st, m * stitch(d, along, 0.0080)))
    run(np.where(back, -(v + 0.165 + 0.05 * u**2 * 4), 9), u); run(np.where(front, -(v + 0.150), 9), u)
    ch = np.where(body, v + 0.430, 9); m = np.abs(ch) < 0.05; w = np.sin(u * 2 * np.pi / 0.0125 + 6 * mid) * 0.6 + np.sin(u * 2 * np.pi / 0.021 + 9 * big) * 0.4; H += m * (0.8 * ramp(np.abs(ch), 0.0135, 0.0120) + 0.9 * w * bell(np.abs(ch), 0.012, 0.016)); st = np.maximum(st, m * stitch(np.abs(ch), u, 0.0115))
    fl = is_("frontL"); pl = np.where(front, np.abs(u) * 1.0, 9); sgn = np.where(fl, u, -u); H += front * 0.6 * ramp(sgn, 0.0345, 0.0335) * ramp(0.10 - 0 * v, 0, 1); st = np.maximum(st, front * stitch(sgn, v, 0.0315) * (sgn > 0))
    pu = np.abs(u) - 0.165; bag = np.where(front, np.maximum(np.abs(pu) - 0.082, np.maximum(v + 0.505, -(v + 0.725))), 9); flap = np.where(front, np.maximum(np.abs(pu) - 0.086, np.maximum(v + 0.488, -(v + 0.553 + 0.010 * (1 - np.abs(pu) / 0.086)))), 9)                              # two plain pockets
    H += 0.9 * ramp(bag, 0.0006, -0.0009); st = np.maximum(st, front * stitch(-bag, u + v, 0.0030)); H += 1.5 * ramp(flap, 0.0006, -0.0012) * (flap < 1); st = np.maximum(st * ~((flap < 0) & front), front * stitch(-flap, u + v, 0.0050))
    H += on * (0.10 * (fine - 0.5) + 0.55 * (n(0.022, 6, stretch=(1.6, 1)) - 0.5) + 0.5 * (mid - 0.5))
    crack = 1 - np.abs(n(0.018, 11, k=3) - 0.5) * 2; crack = ramp(crack, 0.93, 1.0) * ramp(big, 0.35, 0.65); H -= 0.12 * crack                       # wax broken along old creases
    # colour: waxed cotton, faded and darker by turns
    C = np.stack([0.083 + 0 * H, 0.080 + 0 * H, 0.043 + 0 * H], -1); C *= (0.72 + 0.56 * big)[..., None] * (0.86 + 0.28 * mid)[..., None] * (0.93 + 0.14 * fine)[..., None]
    wear = np.maximum(np.exp(-ds / 0.0035), 0) * 0.45 * ramp(fine, 0.35, 0.65) + np.exp(-df / 0.005) * 0.8 * ramp(fine, 0.25, 0.6) + 0.35 * ramp(H, 0.9, 1.6) + 0.35 * crack; wear = wear.clip(0, 1); C = C * (1 - wear)[..., None] + np.array([0.150, 0.138, 0.085]) * wear[..., None]
    grime = np.maximum(ramp(df, 0.05, 0.005) * cf, 0.5 * ramp(-v - 0.62 + 0.10 * (mid - 0.5), 0, 0.16) * body) * ramp(mid, 0.2, 0.7); C *= (1 - 0.45 * grime)[..., None]; C *= (1 - 0.75 * np.maximum(bell(ds, 0, 0.0017), fold))[..., None] * (1 - 0.22 * np.maximum(np.exp(-ds / 0.012), bell(np.abs(ch), 0.014, 0.004) * m))[..., None]; C *= (1 - 0.45 * np.maximum(bell(bag, 0.0008, 0.0014), bell(flap, 0.0012, 0.0024)) * front)[..., None]
    streak = n(0.012, 21, k=3, stretch=(9, 1)); wet = np.zeros_like(H); wet = np.where(body, ramp(v + 0.05 * streak + 0.14 * (big - 0.5) + 0.07 * (mid - 0.5), -0.66, -0.06), wet); wet = np.where(body, np.maximum(wet, 0.75 * ramp(-v + 0.03 * (streak - 0.5) + 0.05 * (mid - 0.5), 0.66, 0.82)), wet); wet = np.where(sl, np.maximum(ramp(v + 0.05 * streak + 0.07 * (mid - 0.5) + 0.5 * (0.10 - np.abs(u)), -0.50, -0.02), 0.6 * ramp(-v + 0.03 * streak, 0.52, 0.64)), wet);          # it soaks in from above and from the hem and has no fringe: it has rained for hours
    au_ = np.abs(u); wet = np.where(body, wet * (1 - 0.92 * ramp(au_ + 0.05 * (big - 0.5), 0.185, 0.262) * ramp(v + 0.06 * (streak - 0.5), -0.62, -0.34)), wet); wet = np.where(sl, wet * (1 - 0.90 * ramp(au_ + 0.04 * (big - 0.5), 0.105, 0.175)), wet); wet = np.where(hd, 1.0, wet); wet = np.where(cf, 0.8, wet); wet = np.clip(wet + 0.05 * ramp(streak, 0.58, 0.76), 0, 1)
    C *= (1 - 0.60 * wet ** 0.8)[..., None] * np.stack([1 + 0 * wet, 1 - 0.02 * wet, 1 + 0.06 * wet], -1); C = C * (1 - 0.85 * st)[..., None] + np.array([0.150, 0.130, 0.070]) * ((0.85 * st) * (1 - 0.35 * wet))[..., None]; H += 0.30 * st - 0.22 * bell(ds, 0.0026, 0.0014) * (1 - st) * 0.6
    R = 0.66 + 0.10 * (mid - 0.5) - wet * (0.13 + 0.12 * ramp(n(0.006, 51, k=3, stretch=(14, 1)), 0.60, 0.72) + 0.10 * (fine - 0.5)) + 0.12 * wear          # wet: mostly soaked cloth, with narrow runs that shine
    save("parka", np.where(on[..., None], C, [0.06, 0.06, 0.035]), R, H * on)


def jeans(cut):
    sew = {e for s in cut.S for e in s}; every = {f"{p}.{e}" for p in cut.P for e in cut.P[p]}; side, pid, U, ds, df, al = layers(cut, sew, every - sew); n = lambda s, seed, **q: noise(N, s / side * N, seed, **q); on = pid >= 0; u, v = U[..., 0], U[..., 1]; big, mid, fine = n(0.35, 31), n(0.04, 32), n(0.006, 33); slub = n(0.010, 34, k=2, stretch=(6, 0.35)); back = np.isin(pid, [cut.names.index(p) for p in ("backL", "backR")]); au = np.abs(u)
    wob = np.sin(al * 2 * np.pi / 0.012 + 9 * mid); H = 0.6 * ramp(ds, 0.0095, 0.0087) - 0.8 * bell(ds, 0, 0.0011) + 0.45 * wob * bell(ds, 0.005, 0.009) + 0.8 * ramp(df, 0.0160, 0.0150) + 0.55 * wob * bell(df, 0.014, 0.010); st = np.maximum(np.maximum(stitch(ds, al, 0.0025), stitch(ds, al, 0.0080)), stitch(df, al, 0.0135)); H += on * (0.12 * (slub - 0.5) + 0.4 * (mid - 0.5))
    pk = np.maximum(np.abs(au - 0.135) - 0.072, np.maximum(-(v + 0.075), v + 0.225 + 0.35 * np.maximum(0, np.abs(au - 0.135) - 0) * -0.35)); pk = np.where(back & (v < -0.02) & (v > -0.30), np.maximum(np.abs(au - 0.140) - 0.070, np.maximum(v + 0.085, -(v + 0.215 + 0.020 * (1 - np.abs(au - 0.140) / 0.070)))), 9); H += 0.9 * ramp(pk, 0.0005, -0.0008); st = np.maximum(st, np.maximum(stitch(-pk, au + v, 0.0025), stitch(-pk, au + v, 0.0082)))
    C = np.stack([0.026 + 0 * H, 0.034 + 0 * H, 0.055 + 0 * H], -1); fade = 0.30 * bell(au, 0.105, 0.055) * bell(v, -0.38, 0.24) + 0.22 * back * bell(au, 0.13, 0.07) * bell(v, -0.16, 0.10) + 0.16 * bell(v, -0.52, 0.05) * bell(au, 0.10, 0.05) * ramp(np.sin(v * 2 * np.pi / 0.022 + 5 * mid), -0.2, 0.9); C = C * (0.75 + 0.5 * big)[..., None] * (0.80 + 0.4 * slub)[..., None]; k = (fade * (0.5 + 0.7 * fine)).clip(0, 1)[..., None]; C = C * (1 - k) + np.array([0.095, 0.115, 0.145]) * k; e = (np.exp(-ds / 0.004) * 0.5 + np.exp(-df / 0.005) * 0.8 + 0.5 * bell(pk, 0, 0.003)) * ramp(fine, 0.3, 0.6); C = C * (1 - e.clip(0, 1))[..., None] + np.array([0.115, 0.135, 0.165]) * e.clip(0, 1)[..., None]
    streak = n(0.015, 41, k=3, stretch=(6, 1)); wet = np.clip(np.maximum(ramp(-v + 0.05 * (streak - 0.5) + 0.14 * (big - 0.5) + 0.08 * (mid - 0.5), 0.30, 0.74), 0.45 * ramp(big + 0.3 * (mid - 0.5), 0.35, 0.70)) + 0.25 * bell(au, 0.105, 0.05) * ramp(-v, 0.2, 0.5), 0, 1); mud = ramp(-v + 0.10 * (mid - 0.5), 0.86, 0.97) * ramp(fine, 0.35, 0.7) * 0.5; C *= (1 - 0.66 * wet)[..., None]; C = C * (1 - mud)[..., None] + np.array([0.035, 0.028, 0.020]) * mud[..., None]; C = C * (1 - 0.8 * st)[..., None] + np.array([0.20, 0.110, 0.035]) * (0.8 * st * (1 - 0.4 * wet))[..., None]; H += 0.3 * st
    R = 0.80 - 0.42 * wet + 0.05 * (mid - 0.5); save("jeans", np.where(on[..., None], C, [0.03, 0.045, 0.08]), R, H * on)


# the plainer cloths. cloth: its colour, how rough it is dry, how much the rain darkens it
CLOTH = dict(overshirt=((0.060, 0.060, 0.062), 0.88, 0.40), blouson=((0.090, 0.082, 0.066), 0.60, 0.45), wool=((0.070, 0.068, 0.066), 0.92, 0.42), hoodie=((0.110, 0.108, 0.106), 0.94, 0.55), chinos=((0.110, 0.092, 0.066), 0.84, 0.55), suit=((0.040, 0.041, 0.046), 0.80, 0.40))
def plain(cut):
    """Seams pressed open or stitched over, a zip or buttons, ribs, pockets, the weave, and where the rain has soaked it."""
    import _j_cut as K
    k = cut.kind; base, dry, dark = CLOTH[k]; sew = {e for s in cut.S for e in s}; every = {f"{p}.{e}" for p in cut.P for e in cut.P[p]}; side, pid, U, ds, df, al = layers(cut, sew, every - sew); n = lambda s, seed, **q: noise(N, s / side * N, seed, **q); on = pid >= 0; u, v = U[..., 0], U[..., 1]; au = np.abs(u); is_ = lambda *p: np.isin(pid, [cut.names.index(x) for x in p if x in cut.names]); big, mid, fine = n(0.30, 61), n(0.045, 62), n(0.007, 63); H = np.zeros((N, N), np.float32); st = np.zeros_like(H); C = np.zeros((N, N, 3), np.float32) + np.array(base, np.float32); shade = np.ones_like(H); R = np.full_like(H, dry); wob = np.sin(al * 2 * np.pi / 0.014 + 9 * mid) * 0.6 + np.sin(al * 2 * np.pi / 0.0085 + 12 * big) * 0.4; px = side / N
    coat = k in ("blouson", "wool", "hoodie", "overshirt"); body, front, back = is_("frontL", "frontR", "back"), is_("frontL", "frontR"), is_("back", "backL", "backR"); sl, cf, hd, col = is_("sleeveL", "sleeveR"), is_("cuffL", "cuffR"), is_("hoodL", "hoodR", "hoodM"), is_("collar"); hem = K.HEM[k] if coat else -1.010; yy, xx = np.mgrid[0:N, 0:N] * px
    rib = np.zeros_like(H)
    def patch(d, up, line=0.0030, stitched=True):            # a piece sewn on: d < 0 inside
        nonlocal H, st, shade
        H += up * ramp(d, 0.0006, -0.0010); shade *= 1 - 0.45 * bell(d, 0.0012, 0.0022) * (d < 9)
        if stitched: st = np.maximum(st, stitch(-d, u + v, line) * (d < 0.001))
    if k == "blouson":
        H += 0.45 * ramp(ds, 0.0080, 0.0072) - 0.7 * bell(ds, 0, 0.0011) + 0.40 * wob * np.exp(-((ds - 0.004) / 0.008) ** 2); st = np.maximum(st, stitch(ds, al, 0.0060)); rib = np.maximum(cf * 1.0, body * (v < hem + 0.052)) + 0.0 * col
        yoke = np.where(back, -(v + 0.150 + 0.10 * u**2), 9); H += (np.abs(yoke) < 0.02) * (-0.6 * bell(yoke, 0, 0.001) + 0.4 * ramp(yoke, 0.0002, 0.001) * ramp(yoke, 0.008, 0.007)); st = np.maximum(st, back * stitch(yoke, u, 0.0055)); s_ = (au - 0.115) * 0.94 + (v + 0.470) * 0.34; t_ = -(au - 0.115) * 0.34 + (v + 0.470) * 0.94; d = np.where(front, np.maximum(np.abs(s_) - 0.011, np.abs(t_) - 0.080), 9); patch(d, 0.8)          # slanting pockets with a welt
        H += 0.10 * np.sin((xx + yy) * 2 * np.pi / 0.0011) + 0.45 * (n(0.020, 64, stretch=(1.6, 1)) - 0.5) + 0.4 * (mid - 0.5)
    elif k == "overshirt":                                   # felled seams, a stitched placket, two pockets let into the side seams, a brushed twill
        H += 0.45 * ramp(ds, 0.0090, 0.0082) - 0.7 * bell(ds, 0, 0.0011) + 0.35 * wob * np.exp(-((ds - 0.004) / 0.008) ** 2) + 0.4 * ramp(df, 0.0200, 0.0190); st = np.maximum(st, np.maximum(stitch(ds, al, 0.0025), stitch(ds, al, 0.0078))); st = np.maximum(st, stitch(df, al, 0.0180))
        pl = is_("frontL") * ramp(np.abs(u - 0.001), 0.0185, 0.0178); H += 0.8 * pl; st = np.maximum(st, is_("frontL") * stitch(np.abs(u - 0.001), v, 0.0160)); yoke = np.where(back, -(v + 0.120), 9); H += (np.abs(yoke) < 0.02) * 0.4 * ramp(yoke, 0.0002, 0.001) * ramp(yoke, 0.009, 0.008); st = np.maximum(st, back * stitch(yoke, u, 0.0060)); d = np.where(front, np.maximum(np.abs((au - 0.205) * 0.96 + (v + 0.520) * 0.28) - 0.008, np.abs((v + 0.520) * 0.96 - (au - 0.205) * 0.28) - 0.075), 9); patch(d, 0.8)
        for vv in POPPERS: r = np.hypot(np.where(is_("frontL"), u - 0.001, 9), v - vv); shade *= 1 - 0.35 * bell(r, 0.0095, 0.003); H -= 0.4 * bell(r, 0.0085, 0.004)
        H += 0.12 * np.sin((xx + 1.6 * yy) * 2 * np.pi / 0.0015) + 0.35 * (n(0.0035, 72, k=3) - 0.5) + 0.45 * (mid - 0.5); shade *= 0.90 + 0.20 * n(0.0035, 73, k=3)
    elif k == "wool":
        H += -0.55 * bell(ds, 0, 0.0014) + 0.30 * wob * np.exp(-((ds - 0.006) / 0.012) ** 2) + 0.5 * ramp(df, 0.030, 0.026) - 0.3 * bell(df, 0.0, 0.002); st = np.maximum(st, 0.35 * stitch(df, al, 0.0060)); d = np.where(front, np.maximum(np.abs(au - 0.170) - 0.082, np.abs(v + 0.560 + 0.05 * (au - 0.17)) - 0.030), 9); patch(d, 1.6, stitched=False); d = np.where(is_("frontL"), np.maximum(np.abs(u - 0.120) - 0.052, np.abs(v + 0.250) - 0.012), 9); patch(d, 0.8, stitched=False)
        nap = n(0.0035, 65, k=3); fleck = n(0.0018, 66, k=1); H += 0.45 * (nap - 0.5) + 0.7 * (mid - 0.5) + 0.25 * (n(0.012, 67) - 0.5); tw = np.sin((np.where((xx / 0.013) % 2 < 1, xx, -xx) + yy) * 2 * np.pi / 0.0024); shade *= 1 + 0.10 * tw * ramp(px, 0.0012, 0.0004) + 0.30 * (nap - 0.5); C += np.array([0.09, 0.09, 0.09]) * (ramp(fleck, 0.80, 0.95) * 0.35)[..., None]
        for vv in WOOLB: r = np.hypot(np.where(is_("frontL"), u - 0.004, 9), v - vv); shade *= 1 - 0.4 * bell(r, 0.016, 0.005); H -= 0.5 * bell(r, 0.006, 0.010)          # the cloth is drawn in under each button
    elif k == "hoodie":
        H += -0.6 * bell(ds, 0, 0.0012) + 0.30 * ramp(ds, 0.0068, 0.0060) + 0.35 * wob * np.exp(-((ds - 0.004) / 0.008) ** 2); st = np.maximum(st, 0.6 * np.maximum(stitch(ds, al, 0.0028), stitch(ds, al, 0.0064))); rib = np.maximum(cf * 1.0, body * (v < hem + 0.062)); H += 0.5 * hd * ramp(df, 0.026, 0.024); st = np.maximum(st, 0.6 * hd * stitch(df, al, 0.0240)); d = np.where(front, np.maximum(np.maximum(au - 0.185, 0.018 - au), np.maximum(-(v + 0.622), np.maximum(v + 0.420, (au - 0.120) * 0.80 + (v + 0.470) * 0.60))), 9); patch(d, 1.1, 0.0035)
        knit = np.sin(xx * 2 * np.pi / 0.0016) * np.sin(yy * 2 * np.pi / 0.0022 + 2.5 * np.abs(np.sin(xx * np.pi / 0.0016))); H += 0.12 * knit + 0.5 * (mid - 0.5) + 0.3 * (n(0.014, 68) - 0.5); melange = n(0.004, 69, k=2, stretch=(2.2, 0.8)); shade *= 0.80 + 0.40 * melange
    else:
        wide = 0.0085 if k == "chinos" else 0.0; H += -0.7 * bell(ds, 0, 0.0011) + 0.35 * wob * np.exp(-((ds - 0.004) / 0.009) ** 2)
        if wide: H += 0.45 * ramp(ds, wide, wide - 0.0008); st = np.maximum(st, 0.7 * stitch(ds, al, 0.0068)); 
        st = np.maximum(st, (0.6 if wide else 0.0) * stitch(df, al, 0.030)); H += 0.5 * ramp(df, 0.033, 0.031); d = np.where(back & (v < -0.02), np.maximum(np.abs(au - 0.140) - 0.066, np.abs(v + 0.105) - 0.006), 9); patch(d, 0.7, stitched=False)
        if k == "suit": cr = np.where(front, au - 0.090, au - 0.100); H += 1.3 * bell(cr, 0, 0.0022) * ramp(-v, 0.12, 0.30); shade *= 1 + 0.10 * bell(cr, 0, 0.003); stripe = np.sin(xx * 2 * np.pi / 0.0032) * 0.03 + 0.10 * (n(0.0028, 71, k=2, stretch=(4, 0.5)) - 0.5); shade *= 1 + stripe; bag = 0.7 * bell(v, -0.52, 0.06) * bell(au, 0.09, 0.05); H += bag * np.sin(v * 2 * np.pi / 0.030 + 5 * mid) * 0.5
        else: H += 0.11 * np.sin((xx + 1.7 * yy) * 2 * np.pi / 0.0016) + 0.6 * bell(v, -0.52, 0.06) * np.sin(v * 2 * np.pi / 0.024 + 6 * mid) * bell(au, 0.09, 0.06); shade *= 1 + 0.16 * bell(au, 0.10, 0.05) * bell(v, -0.40, 0.22)
        H += on * 0.45 * (mid - 0.5)
    if rib.any(): w = np.sin(u * 2 * np.pi / 0.0050); H = np.where(rib > 0, 0.85 * w + 0.3 * (mid - 0.5) - 0.8 * bell(ds, 0, 0.0015), H); shade = np.where(rib > 0, (0.78 + 0.22 * ramp(w, -0.8, 0.5)) * (0.9 + 0.2 * mid), shade); st = np.where(rib > 0, 0, st); edge = np.abs(v - (hem + (0.052 if k == "blouson" else 0.062))); shade *= 1 - 0.4 * body * bell(edge, 0, 0.0016); H -= 0.6 * body * bell(edge, 0, 0.0014)
    if k in ("blouson", "hoodie"):                           # the zip: his left edge carries it; tape, then teeth
        z = is_("frontL") & (v < -0.090); t_ = np.sin(v * 2 * np.pi / 0.0050); tape = z * ramp(np.abs(u + 0.001), 0.0100, 0.0094); teeth = z * ramp(np.abs(u + 0.001), 0.0032, 0.0026); H = H * (1 - tape) + tape * (-0.3 + 0.0 * H) + teeth * (0.9 + 0.5 * t_); st = st * (1 - tape); st = np.maximum(st, z * stitch(np.abs(u + 0.001), v, 0.0125)); C = C * (1 - tape)[..., None] + np.array([0.020, 0.020, 0.021]) * tape[..., None]; metal = teeth * ramp(t_, -0.4, 0.3); C = C * (1 - metal)[..., None] + np.array([0.18, 0.17, 0.15]) * metal[..., None]; R = np.where(metal > 0.5, 0.35, R)
    C *= (shade * (0.80 + 0.40 * big) * (0.88 + 0.24 * mid) * (0.94 + 0.12 * fine))[..., None]; e = ((np.exp(-ds / 0.003) * 0.25 + np.exp(-df / 0.004) * 0.45) * ramp(fine, 0.3, 0.65)).clip(0, 1); C = C * (1 - e)[..., None] + C * 1.5 * e[..., None]; C *= (1 - 0.45 * bell(ds, 0, 0.0014))[..., None]
    # rain: soaked on the shoulders, the hood and the outside of the arms; trousers from below
    streak = n(0.013, 81, k=3, stretch=(8, 1)); w = np.zeros_like(H)
    if coat: w = np.where(body, ramp(v + 0.05 * streak + 0.14 * (big - 0.5) + 0.07 * (mid - 0.5), -0.62, -0.03) * (1 - 0.85 * ramp(au + 0.05 * (big - 0.5), 0.19, 0.27) * ramp(v, -0.62, -0.34)), w); w = np.where(body, np.maximum(w, 0.7 * ramp(-v + 0.03 * (streak - 0.5) + 0.05 * (mid - 0.5), -hem - 0.14, -hem)), w); w = np.where(sl, np.maximum(ramp(v + 0.05 * streak + 0.07 * (mid - 0.5) + 0.5 * (0.10 - au), -0.48, -0.02), 0.6 * ramp(-v + 0.03 * streak, 0.52, 0.64)) * (1 - 0.85 * ramp(au, 0.105, 0.175)), w); w = np.where(hd | col, 0.95, w); w = np.where(cf, 0.75, w)
    else: w = np.maximum(ramp(-v + 0.05 * (streak - 0.5) + 0.14 * (big - 0.5) + 0.08 * (mid - 0.5), 0.34, 0.78), 0.4 * ramp(big + 0.3 * (mid - 0.5), 0.38, 0.72)); mud = ramp(-v + 0.10 * (mid - 0.5), 0.88, 0.98) * ramp(fine, 0.35, 0.7) * 0.4; C = C * (1 - mud)[..., None] + np.array([0.035, 0.028, 0.020]) * mud[..., None]
    w = np.clip(w + 0.05 * ramp(streak, 0.58, 0.76), 0, 1); C *= (1 - dark * w**0.8)[..., None]; C = C * (1 - 0.6 * st)[..., None] + (np.array(base) * 1.6)[None, None] * (0.6 * st * (1 - 0.4 * w))[..., None]; H += 0.25 * st; metal_ = R < 0.4
    wetr = dict(overshirt=0.16, blouson=0.30, wool=0.16, hoodie=0.16, chinos=0.28, suit=0.24)[k]; R = np.where(metal_, R, R - wetr * w * (0.80 + 0.35 * ramp(n(0.006, 91, k=3, stretch=(14, 1)), 0.60, 0.72)) + 0.05 * (mid - 0.5)); save(k, np.where(on[..., None], C, np.array(base) * 0.7), R, H * on); print(k, "average colour", C[on].mean(0).round(4))
POPPERS = (-0.165, -0.260, -0.355, -0.450, -0.545, -0.640)               # the shirt-jacket's
WOOLB = (-0.140, -0.265, -0.390, -0.515, -0.640)                          # where the coat's buttons are


if __name__ == "__main__":
    import _j_cut as K
    want = sys.argv[1:] or [*K.COATS, *K.LEGS]
    for k in want: c = K.Cut("jacket" if k in K.COATS else "trousers", 0.012, kind=k); print(k, "sheet", sheet(c)[0], "m,", round(N / sheet(c)[0] / 1000, 2), "pixels a mm"); dict(parka=parka, jeans=jeans).get(k, plain)(c)
