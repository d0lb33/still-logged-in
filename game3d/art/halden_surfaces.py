"""Surfaces for the inside of the Halden, made from nothing: python3 art/halden_surfaces.py [NAME...]
Writes art/halden_NAME/color.jpg, normal.jpg, rough.jpg. Every one repeats without a seam. The colour pictures are nearly grey: the material gives the colour.
Heights are in millimetres and the pictures know how big they are, so the bumps are as steep as the real ones."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parent
N = 1024
r = np.random.default_rng(240)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
G = lambda a, s: gaussian_filter(a, s, mode="wrap")


def noise(s, seed=None):
    q = np.random.default_rng(seed) if seed is not None else r
    a = G(q.normal(size=(N, N)), s); return (a - a.mean()) / a.std()


def fbm(s, n=5, k=0.55, seed=1):
    a = sum(noise(max(0.6, s / 2**i), seed + i) * k**i for i in range(n)); return a / a.std()


def cells(n, seed, warp=0.0, k=2, stretch=(1, 1), jitter=1.0):
    """Distances to the nearest points, and which is nearest."""
    q = np.random.default_rng(seed)
    if jitter < 1:                                       # nearly in rows
        m = int(round(n**0.5)); g = np.stack(np.meshgrid(np.arange(m), np.arange(m)), -1).reshape(-1, 2) + 0.5
        p = ((g + q.uniform(-0.5, 0.5, g.shape) * jitter) * N / m) % N
    else:
        p = q.uniform(0, N, (n, 2))
    x, y = xx + warp * noise(18, seed + 5), yy + warp * noise(18, seed + 6)
    t = cKDTree(p, boxsize=N)
    d, i = t.query(np.stack([x % N, y % N], -1).reshape(-1, 2), k=k)
    return d.reshape(N, N, k), i.reshape(N, N, k)


def save(name, size, height, color, rough, tint=None):
    """size: metres across. height: mm. color: brightness about 1. rough: 0..1."""
    px = size * 1000 / N
    gx, gy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * px), (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * px)
    n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    c = np.clip(color, 0.02, 3); c = c[..., None] if c.ndim == 2 else c
    c = c * (np.array(tint, float) if tint is not None else np.ones(3))
    c = c / c.mean() * 0.36
    c = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, 1) ** (1 / 2.4) - 0.055)
    d = OUT / f"halden_{name}"; d.mkdir(exist_ok=True)
    for f, a in (("color", c), ("normal", n * 0.5 + 0.5), ("rough", np.repeat(rough[..., None], 3, 2))):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / (f + ".jpg"), quality=95, subsampling=0)
    print(name, "slope", round(float(np.hypot(gx, gy).mean()), 3), flush=True)


def vinyl(name, size, grain, deep, seed, crease=0.0):
    """Pressed to look like hide: little cushions with sharp valleys, no two alike, run together here and there."""
    n = int((size * 1000 / grain) ** 2)
    d, i = cells(n, seed, 5.0, 3)
    e = (d[..., 1] - d[..., 0]) / (N * grain / size / 1000)
    big, _ = cells(n // 9, seed + 9, 14.0)
    e2 = (big[..., 1] - big[..., 0]) / (N * grain / size / 1000)
    top = 1 - np.exp(-e / 0.22)
    size_ = np.random.default_rng(seed + 2).uniform(0.6, 1.1, n)[i[..., 0]]
    h = deep * (top * size_ + 0.55 * (1 - np.exp(-e2 / 0.28)))
    if crease:                                           # long shallow folds, all more or less one way
        a = np.abs(noise(22, seed + 30) + 0.7 * noise(9, seed + 31))
        h = h - deep * crease * np.exp(-(a / 0.06) ** 2)
    h = G(h, 0.8) + deep * 0.05 * noise(1.0, seed + 3)
    v = 1 - top
    dust = np.clip(fbm(120, 4, 0.6, seed + 40) * 0.5 + 0.5, 0, 1)
    c = 1.0 - 0.42 * v + 0.55 * v * dust * v + 0.05 * fbm(40, 4, 0.6, seed + 4)
    q = 0.36 + 0.40 * v + 0.07 * fbm(30, 5, 0.6, seed + 50) + 0.10 * dust
    save(name, size, h, c, np.clip(q, 0, 1))


def cloth():
    """Seat cloth of 1984: a flat tweed. Two yarns in the warp, one dark and one light, a slubby weft over and under two at a time."""
    size, m = 0.10, 96
    p = N / m
    wob = 0.9 * noise(30, 7); X, Y = (xx + wob) / p, (yy + 0.9 * noise(30, 8)) / p
    i, j = np.floor(X).astype(int) % m, np.floor(Y).astype(int) % m
    u, v = X % 1, Y % 1
    turn = np.where((j // 12) % 2 == 0, i + j, i - j)                # the twill goes one way, then back
    over = (turn % 4) < 2                                            # warp on top here
    q = np.random.default_rng(11)
    fat_w, fat_f = q.uniform(0.82, 1.1, m)[i], q.uniform(0.74, 1.15, m)[j] * (1 + 0.10 * noise(14, 12))
    warp = np.sqrt(np.clip(1 - ((u - 0.5) / 0.52) ** 2, 0, 1)) * fat_w
    weft = np.sqrt(np.clip(1 - ((v - 0.5) / 0.52) ** 2, 0, 1)) * fat_f
    ph = (turn % 4 + (v if True else 0)) / 4
    lift = 0.5 + 0.5 * np.cos(2 * np.pi * ((np.where((j // 12) % 2 == 0, X + Y, X - Y) % 4) / 4 - 0.25))
    h = np.where(over, warp * (0.55 + 0.45 * lift), weft * (1.0 - 0.45 * lift))
    ply = np.where(over, np.sin((Y * 5.0 + u * 2.5) * 2 * np.pi), np.sin((X * 5.0 + v * 2.5) * 2 * np.pi))
    h = h + 0.10 * ply + 0.05 * noise(0.8, 15)
    fuzz = np.clip(noise(1.1, 16) - 1.7, 0, 1.5)
    light = np.array([0.72, 1.18, 0.86, 1.32])[(i // 2) % 4]
    slub = q.uniform(0.80, 1.18, m)[j]
    c = np.where(over, light, 0.80 * slub) * (0.45 + 0.62 * np.clip(h, 0, 1.1)) * (1 + 0.05 * noise(2, 17)) + 0.25 * fuzz
    stripe = np.exp(-(((xx / N * 4) % 1 - 0.5) / 0.035) ** 2)          # a rust-coloured line every inch
    rgb = np.dstack([c * (1 + 0.60 * stripe), c * (1 - 0.18 * stripe), c * (1 - 0.35 * stripe)])
    save("cloth", size, 0.30 * G(h, 0.7), rgb, np.clip(0.88 - 0.12 * h, 0, 1))


def liner():
    """Headlining: brushed knit stuck to foam, with rows of pinholes, a bit of nap and the grey of twelve winters' breath."""
    size, m = 0.12, 24
    p = N / m
    X, Y = xx / p, yy / p
    X = X + 0.5 * (np.floor(Y).astype(int) % 2)
    d = np.hypot(X % 1 - 0.5, Y % 1 - 0.5) * p
    hole = np.exp(-(d / 5.0) ** 4)
    nap = fbm(1.8, 3, 0.7, 21) * 0.5 + 0.5 * G(noise(1.0, 23), (0.3, 3))
    h = 0.05 * nap - 0.45 * G(hole, 1.2)
    c = 1 + 0.07 * nap - 0.72 * hole + 0.06 * fbm(120, 4, 0.6, 25)
    save("liner", size, G(h, 0.6), c, np.clip(0.93 + 0.03 * nap, 0, 1))


def carpet():
    """Cut pile, trodden this way and that, with sand in it."""
    size = 0.16
    d, i = cells(int((160 / 2.1) ** 2), 31, 3.0, 2)
    p = N / 160 * 2.1
    b = np.clip(1 - d[..., 0] / p / 0.75, 0, 1)
    q = np.random.default_rng(32); k = len(np.unique(i[..., 0])); hi = q.uniform(0.4, 1.2, int((160 / 2.1) ** 2))[i[..., 0]]
    h = b**0.6 * hi + 0.18 * noise(0.9, 33)
    tread = 0.5 + 0.25 * fbm(90, 3, 0.6, 34)
    c = (0.35 + 0.85 * h) * (0.8 + 0.4 * tread) * (1 + 0.12 * noise(1.2, 35))
    dg, ig = cells(1500, 36, 0, 2)                                    # grit
    s = np.random.default_rng(37).uniform(0.2, 1, 1500)[ig[..., 0]]
    grit = np.clip(1 - dg[..., 0] / (3.6 * s**2 + 0.6), 0, 1) * (np.clip(fbm(100, 3, 0.6, 38), 0, 1.4))
    grit = np.clip(grit * 2.5, 0, 1)
    rgb = np.dstack([c * (1 - grit) + grit * v for v in (2.7, 2.3, 1.75)])
    save("carpet", size, 1.4 * G(h, 1.0) + 0.5 * grit, rgb, np.clip(0.94 - 0.35 * grit, 0, 1))


def rubber():
    """Moulded rubber, chalky with age: a fine pebble, tiny cracks, dried puddles."""
    size = 0.12
    d, _ = cells(int((120 / 1.0) ** 2), 41, 2.0, 2)
    e = (d[..., 1] - d[..., 0]) / (N / 120)
    h = 0.05 * (1 - np.exp(-e / 0.3)) + 0.012 * noise(0.8, 42)
    a = np.abs(noise(12, 43) + 0.6 * noise(5, 44)); crack = np.exp(-(a / 0.022) ** 2) * (noise(70, 45) > 0.55)
    chalk = np.clip(fbm(80, 5, 0.62, 46) * 0.5 + 0.35, 0, 1)
    ring = np.exp(-((fbm(110, 3, 0.5, 47) - 0.6) / 0.05) ** 2)
    c = 0.75 + 0.9 * chalk**2 + 0.12 * ring - 0.5 * crack
    save("rubber", size, h - 0.12 * G(crack, 0.8), c, np.clip(0.55 + 0.25 * chalk + 0.12 * ring, 0, 1))


def plastic():
    """Hard mouldings: the fine sparkle of an etched tool, polished by sleeves, with hair scratches and dust."""
    size = 0.12
    h = 0.018 * np.clip(noise(1.6, 51) + 0.6 * noise(0.9, 52), -1.5, 2.2)
    sc = np.zeros((N, N)); q = np.random.default_rng(53)
    for _ in range(46):
        x, y, a, l = *q.uniform(0, N, 2), q.normal(0.3, 0.7), q.uniform(40, 330)
        t = np.linspace(0, 1, int(l * 1.6)); k = q.uniform(-0.3, 0.3)
        px, py = x + np.cos(a + k * t) * l * t, y + np.sin(a + k * t) * l * t
        np.add.at(sc, (py.astype(int) % N, px.astype(int) % N), q.uniform(0.3, 1) * np.sin(np.pi * t) ** 0.5)
    sc = np.clip(G(sc, 0.7) * 2.2, 0, 1)
    wipe = np.clip(fbm(130, 5, 0.6, 54) * 0.5 + 0.5, 0, 1)
    speck = np.clip(noise(0.9, 55) - 2.6, 0, 1) * wipe
    c = 1 + 0.10 * noise(1.6, 51) + 0.9 * sc + 0.35 * wipe + 2.0 * speck
    save("plastic", size, h - 0.02 * sc, c, np.clip(0.46 + 0.20 * wipe - 0.10 * sc + 0.04 * noise(3, 56) + 0.3 * speck, 0, 1))


def hide():
    """The wheel's leather: fine grain, worn flat and greasy in the open, pores and old wrinkles where it folds."""
    size = 0.10
    d, i = cells(int((100 / 0.9) ** 2), 61, 4.0, 3)
    e = (d[..., 1] - d[..., 0]) / (N / 100 * 0.9)
    worn = np.clip(fbm(70, 5, 0.6, 62) * 0.45 + 0.5, 0, 1)
    a = np.abs(noise(16, 63) + 0.8 * noise(7, 64)); fold = np.exp(-(a / 0.05) ** 2)
    v = np.exp(-e / 0.22)
    h = -0.055 * v * (1 - 0.75 * worn) - 0.07 * fold * (1 - 0.5 * worn) + 0.006 * noise(0.9, 65)
    c = 1 - 0.30 * v + 0.28 * worn - 0.25 * fold
    save("hide", size, G(h, 0.8), c, np.clip(0.62 - 0.36 * worn + 0.25 * v + 0.10 * fold, 0, 1))


def webbing():
    """Seat belt: herringbone of flat yarn, 46 mm across the picture's width twice over, frayed a little."""
    size, m = 0.092, 88
    p = N / m
    X, Y = xx / p, (yy + 0.8 * noise(20, 71)) / p
    i = np.floor(X).astype(int)
    tri = np.abs(((X / 11) % 2) - 1) * 11                              # the ribs run in a zigzag
    s = (Y * 1.0 + tri * 1.35) % 2.0
    rib = np.sqrt(np.clip(1 - (s - 1) ** 2, 0, 1))
    u = X % 1; yarn = np.sqrt(np.clip(1 - ((u - 0.5) / 0.55) ** 2, 0, 1))
    h = 0.6 * rib + 0.4 * yarn + 0.06 * noise(0.8, 72)
    c = (0.5 + 0.5 * h) * (1 + 0.08 * fbm(60, 4, 0.6, 73)) + 0.35 * np.clip(noise(0.9, 74) - 2.2, 0, 1)
    save("webbing", size, 0.22 * G(h, 0.7), c, np.clip(0.62 - 0.16 * h + 0.06 * fbm(40, 4, 0.6, 75), 0, 1))


def foam():
    """What shows where the skin has split."""
    d, _ = cells(9000, 81, 3.0, 2)
    h = np.clip(d[..., 0] / 9, 0, 1)
    save("foam", 0.05, -0.8 * (1 - h) ** 2, 0.4 + 0.8 * h + 0.1 * noise(1, 82), np.full((N, N), 0.95))


def paper():
    f = G(noise(0.8, 91), (0.4, 1.6)) + 0.5 * noise(3, 92)
    save("paper", 0.12, 0.012 * f, 1 + 0.03 * f + 0.05 * fbm(90, 4, 0.6, 93), np.clip(0.78 + 0.03 * f, 0, 1))


ALL = dict(vinyl=lambda: vinyl("vinyl", 0.12, 1.25, 0.13, 101), skin=lambda: vinyl("skin", 0.12, 0.95, 0.10, 131, 0.8), cloth=cloth, liner=liner, carpet=carpet, rubber=rubber, plastic=plastic, hide=hide, webbing=webbing, foam=foam, paper=paper)
for n in sys.argv[1:] or ALL:
    ALL[n]()
