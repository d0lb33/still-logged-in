"""Paints the parka and the jeans everybody wears (somebody's own colours: "dye" in their description) on their own paper patterns: seams, stitches, puckers, wear, rain. /opt/miniconda3/bin/python3 people/coat_paint.py
-> art/people/{parka,jeans}_{color,rough,height}.png (4096; height 16 bit, mm / 4 + 0.5). sheet(cut) says where each piece lies on the picture; the game's mesh uses the same sheet."""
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
    H = np.zeros((N, N), np.float32); st = np.zeros_like(H); big, mid, fine = n(0.30, 1), n(0.05, 2), n(0.008, 3)
    wob = np.sin(al * 2 * np.pi / 0.013 + 9 * mid) * 0.6 + np.sin(al * 2 * np.pi / 0.0072 + 12 * big) * 0.4                          # the pull of the thread
    H += 0.55 * ramp(ds, 0.0100, 0.0092) - 0.75 * bell(ds, 0, 0.0011) + 0.42 * wob * np.exp(-((ds - 0.005) / 0.009) ** 2); st = np.maximum(st, np.maximum(stitch(ds, al, 0.0026), stitch(ds, al, 0.0082)))
    hem = np.where(front & (np.abs(u) < 0.05) | cf, 0.0065, 0.024); H += 0.65 * ramp(df, hem + 0.001, hem) - 0.4 * bell(df, 0.0, 0.0015) + 0.40 * wob * bell(df, hem, 0.010); st = np.maximum(st, stitch(df, al, hem - 0.0022))
    def run(d, along, two=True, gather=0.0, up=0.5):                                                                             # a stitched line somewhere inside a piece
        nonlocal H, st
        w = np.sin(along * 2 * np.pi / 0.011 + 8 * mid) * 0.5 + np.sin(along * 2 * np.pi / 0.019 + 7 * big) * 0.5; m = on & (np.abs(d) < 0.03); H += m * (-0.6 * bell(d, 0, 0.0010) + up * ramp(d, 0.0002, 0.0012) * ramp(d, 0.0098, 0.0090) + (0.35 + gather) * w * bell(d, 0.004, 0.012)); st = np.maximum(st, m * stitch(d, along, 0.0026)); two and (st := np.maximum(st, m * stitch(d, along, 0.0080)))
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
    grime = np.maximum(ramp(df, 0.05, 0.005) * cf, 0.5 * ramp(-v - 0.62 + 0.10 * (mid - 0.5), 0, 0.16) * body) * ramp(mid, 0.2, 0.7); C *= (1 - 0.45 * grime)[..., None]; C *= (1 - 0.5 * bell(ds, 0, 0.0014))[..., None]; C *= (1 - 0.45 * np.maximum(bell(bag, 0.0008, 0.0014), bell(flap, 0.0012, 0.0024)) * front)[..., None]
    streak = n(0.012, 21, k=3, stretch=(9, 1)); wet = np.zeros_like(H); wet = np.where(body, ramp(v + 0.26 * streak + 0.16 * (big - 0.5), -0.44, -0.04), wet); wet = np.where(body, np.maximum(wet, 0.8 * ramp(-v + 0.16 * (streak - 0.5), 0.68, 0.80)), wet); wet = np.where(sl, np.maximum(ramp(v + 0.22 * streak + 0.6 * (0.10 - np.abs(u)), -0.34, -0.02), 0.6 * ramp(-v + 0.1 * streak, 0.56, 0.64)), wet); au_ = np.abs(u); wet = np.where(body, wet * (1 - 0.92 * ramp(au_ + 0.05 * (big - 0.5), 0.185, 0.262) * ramp(v + 0.06 * (streak - 0.5), -0.62, -0.34)), wet); wet = np.where(sl, wet * (1 - 0.90 * ramp(au_ + 0.04 * (big - 0.5), 0.105, 0.175)), wet); wet = np.where(hd, 1.0, wet); wet = np.where(cf, 0.8, wet); wet = np.clip(wet + 0.18 * ramp(streak, 0.58, 0.76), 0, 1)
    C *= (1 - 0.66 * wet ** 0.8)[..., None] * np.stack([1 + 0 * wet, 1 - 0.02 * wet, 1 + 0.06 * wet], -1); C = C * (1 - 0.85 * st)[..., None] + np.array([0.150, 0.130, 0.070]) * ((0.85 * st) * (1 - 0.35 * wet))[..., None]; H += 0.30 * st - 0.22 * bell(ds, 0.0026, 0.0014) * (1 - st) * 0.6
    R = 0.66 + 0.10 * (mid - 0.5) - wet * (0.13 + 0.26 * ramp(n(0.016, 51, k=3, stretch=(5, 1)), 0.50, 0.66) + 0.10 * (fine - 0.5)) + 0.12 * wear          # wet: mostly soaked cloth, with narrow runs that shine; save("parka", np.where(on[..., None], C, [0.06, 0.06, 0.035]), R, H * on)


def jeans(cut):
    sew = {e for s in cut.S for e in s}; every = {f"{p}.{e}" for p in cut.P for e in cut.P[p]}; side, pid, U, ds, df, al = layers(cut, sew, every - sew); n = lambda s, seed, **q: noise(N, s / side * N, seed, **q); on = pid >= 0; u, v = U[..., 0], U[..., 1]; big, mid, fine = n(0.35, 31), n(0.04, 32), n(0.006, 33); slub = n(0.010, 34, k=2, stretch=(6, 0.35)); back = np.isin(pid, [cut.names.index(p) for p in ("backL", "backR")]); au = np.abs(u)
    wob = np.sin(al * 2 * np.pi / 0.012 + 9 * mid); H = 0.6 * ramp(ds, 0.0095, 0.0087) - 0.8 * bell(ds, 0, 0.0011) + 0.45 * wob * bell(ds, 0.005, 0.009) + 0.8 * ramp(df, 0.0160, 0.0150) + 0.55 * wob * bell(df, 0.014, 0.010); st = np.maximum(np.maximum(stitch(ds, al, 0.0025), stitch(ds, al, 0.0080)), stitch(df, al, 0.0135)); H += on * (0.12 * (slub - 0.5) + 0.4 * (mid - 0.5))
    pk = np.maximum(np.abs(au - 0.135) - 0.072, np.maximum(-(v + 0.075), v + 0.225 + 0.35 * np.maximum(0, np.abs(au - 0.135) - 0) * -0.35)); pk = np.where(back & (v < -0.02) & (v > -0.30), np.maximum(np.abs(au - 0.140) - 0.070, np.maximum(v + 0.085, -(v + 0.215 + 0.020 * (1 - np.abs(au - 0.140) / 0.070)))), 9); H += 0.9 * ramp(pk, 0.0005, -0.0008); st = np.maximum(st, np.maximum(stitch(-pk, au + v, 0.0025), stitch(-pk, au + v, 0.0082)))
    C = np.stack([0.026 + 0 * H, 0.034 + 0 * H, 0.055 + 0 * H], -1); fade = 0.30 * bell(au, 0.105, 0.055) * bell(v, -0.38, 0.24) + 0.22 * back * bell(au, 0.13, 0.07) * bell(v, -0.16, 0.10) + 0.16 * bell(v, -0.52, 0.05) * bell(au, 0.10, 0.05) * ramp(np.sin(v * 2 * np.pi / 0.022 + 5 * mid), -0.2, 0.9); C = C * (0.75 + 0.5 * big)[..., None] * (0.80 + 0.4 * slub)[..., None]; k = (fade * (0.5 + 0.7 * fine)).clip(0, 1)[..., None]; C = C * (1 - k) + np.array([0.095, 0.115, 0.145]) * k; e = (np.exp(-ds / 0.004) * 0.5 + np.exp(-df / 0.005) * 0.8 + 0.5 * bell(pk, 0, 0.003)) * ramp(fine, 0.3, 0.6); C = C * (1 - e.clip(0, 1))[..., None] + np.array([0.115, 0.135, 0.165]) * e.clip(0, 1)[..., None]
    streak = n(0.015, 41, k=3, stretch=(6, 1)); wet = np.clip(np.maximum(ramp(-v + 0.22 * (streak - 0.5) + 0.12 * (big - 0.5), 0.42, 0.62), 0.55 * ramp(big, 0.45, 0.60)) + 0.25 * bell(au, 0.105, 0.05) * ramp(-v, 0.2, 0.5), 0, 1); mud = ramp(-v + 0.10 * (mid - 0.5), 0.86, 0.97) * ramp(fine, 0.35, 0.7) * 0.5; C *= (1 - 0.66 * wet)[..., None]; C = C * (1 - mud)[..., None] + np.array([0.035, 0.028, 0.020]) * mud[..., None]; C = C * (1 - 0.8 * st)[..., None] + np.array([0.20, 0.110, 0.035]) * (0.8 * st * (1 - 0.4 * wet))[..., None]; H += 0.3 * st
    R = 0.80 - 0.42 * wet + 0.05 * (mid - 0.5); save("jeans", np.where(on[..., None], C, [0.03, 0.045, 0.08]), R, H * on)


if __name__ == "__main__":
    import _j_cut as K
    for g, f in (("jacket", parka), ("trousers", jeans)): c = K.Cut(g, 0.012); print(g, "sheet", sheet(c)[0], "m,", round(N / sheet(c)[0] / 1000, 2), "pixels a mm"); f(c)
