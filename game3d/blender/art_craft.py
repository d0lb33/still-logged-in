"""Surfaces of our own, authored at 4096 px and laid in metres: /opt/miniconda3/bin/python3 blender/art_craft.py [NAME...]
scans/own_NAME/{color,rough,normal}.jpg. Every one of them repeats without a seam. Colour maps are near white where the material's own colour does the work."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
HERE = Path(__file__).resolve().parents[1]
N = 4096


def field(rng, lo, hi, slope=1.0, stretch=(1.0, 1.0)):
    """Seamless noise with features between lo and hi periods across the picture. stretch: how much longer they are in x and in y."""
    f = np.fft.rfft2(rng.standard_normal((N, N)).astype(np.float32))
    fy, fx = np.fft.fftfreq(N, 1 / N)[:, None], np.fft.rfftfreq(N, 1 / N)[None]
    r = np.hypot(fx * stretch[0], fy * stretch[1])
    k = np.where((r >= lo) & (r <= hi), np.maximum(r, 1e-6) ** -slope, 0)
    a = np.fft.irfft2(f * k, s=(N, N)).astype(np.float32)
    a -= a.mean()
    return a / a.std()


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def bumps(h, deep):
    """Height (in units of one pixel's width) to a normal map, green up."""
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * deep / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * deep / 2
    n = np.dstack([-dx, dy, np.ones_like(h)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def lines(rng, count, long, wide=1.0, bend=0.0, turn=None):
    """Scratches: thin strokes that run over the edges and come back on the other side."""
    a = np.zeros((N, N), np.float32)
    for _ in range(count):
        t = rng.uniform(0, 2 * np.pi) if turn is None else rng.normal(turn, 0.12)
        L = int(long * rng.uniform(0.2, 1.0)); s = np.arange(L)
        th = t + bend * rng.uniform(-1, 1) * s / max(1, L)
        x, y = rng.uniform(0, N) + np.cumsum(np.cos(th)), rng.uniform(0, N) + np.cumsum(np.sin(th))
        fade = np.sin(np.pi * (s + 0.5) / L) ** 0.5 * rng.uniform(0.25, 1.0)
        np.maximum.at(a, (y.astype(int) % N, x.astype(int) % N), fade.astype(np.float32))
    return np.clip(gaussian_filter(a, wide, mode="wrap") * wide * 2.6, 0, 1)


def save(name, color, rough, normal):
    d = HERE / "scans" / ("own_" + name); d.mkdir(parents=True, exist_ok=True)
    for k, a in (("color", color), ("rough", rough), ("normal", normal)):
        a = np.broadcast_to(a[..., None], (N, N, 3)) if a.ndim == 2 else a
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / (k + ".jpg"), quality=95, subsampling=0)
    b = HERE / "scans/average.json"
    if b.exists():                                             # the kit remembers what a picture averages to: this one is new
        import json
        j = json.loads(b.read_text()); j.pop(f"own_{name}/color.jpg", None); b.write_text(json.dumps(j, indent=1))
    print("own_" + name, flush=True)


def enamel():
    """Stoved enamel on sheet steel, a metre of it: orange peel, hairline scratches from sleeves and cloths, a few chips gone brown, greasy hands."""
    r = np.random.default_rng(3)
    peel = field(r, 200, 520, 0.4)
    broad, hand = field(r, 2, 30, 1.6), field(r, 5, 60, 1.2)
    fine, deep = lines(r, 1500, 900, 0.8, 0.5), lines(r, 60, 700, 1.3, 0.3)
    p = r.uniform(0, N, (22, 2)); size = r.gamma(1.4, 4.0, 22) + 2
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); chip = np.zeros((N, N), np.float32); rag = field(r, 40, 500, 0.9)
    for (cx, cy), s in zip(p, size):
        R = int(s * 3 + 8); ix, iy = (np.arange(-R, R + 1) + int(cx)) % N, (np.arange(-R, R + 1) + int(cy)) % N
        q = np.hypot(*np.meshgrid(np.arange(-R, R + 1), np.arange(-R, R + 1)))
        g = np.ix_(iy, ix); chip[g] = np.maximum(chip[g], step(-(q - s * (1 + 0.35 * rag[g])), -1.5, 1.5))
    rim = np.clip(gaussian_filter(chip, 5, mode="wrap") * 1.6 - chip, 0, 1)
    c = np.ones((N, N, 3), np.float32) * (0.95 + 0.012 * broad.clip(-2, 2))[..., None]
    c *= (1 - 0.10 * fine - 0.22 * deep - 0.35 * rim)[..., None]
    steel = np.array([0.40, 0.27, 0.20], np.float32) * (0.8 + 0.25 * rag.clip(-1, 1))[..., None]
    c = c * (1 - chip[..., None]) + steel * chip[..., None]
    rough = 0.26 + 0.014 * hand.clip(-1.5, 2.5) + 0.025 * step(hand, 0.2, 3.2) + 0.22 * fine + 0.3 * deep + 0.5 * chip
    h = peel * 0.35 - 1.6 * deep - 0.35 * fine - gaussian_filter(chip, 1.2, mode="wrap") * 7 + broad * 2
    save("enamel", c, rough, bumps(h, 0.32))


def brass():
    """Lacquered brass that has been polished for ninety years: fine round scratches, brown where the lacquer has let the air in, prints of fingers."""
    r = np.random.default_rng(7)
    grime, cloud, spot = field(r, 6, 200, 1.7), field(r, 3, 20, 1.6), field(r, 60, 700, 0.7)
    polish, deep = lines(r, 5200, 500, 0.7, 0.25), lines(r, 90, 420, 1.2, 0.4)
    tarn = 0.34 * step(cloud * 0.7 + grime * 0.6, -0.2, 2.4); fox = step(spot + 0.4 * grime, 2.1, 2.9)
    c = np.ones((N, N, 3), np.float32) * (0.93 + 0.03 * grime.clip(-2, 2))[..., None]
    c = c * (1 - tarn[..., None] * (1 - np.array([0.62, 0.50, 0.40]))) * (1 - fox[..., None] * (1 - np.array([0.36, 0.26, 0.22])))
    c *= (1 + 0.06 * polish - 0.10 * deep)[..., None]
    rough = 0.22 + 0.025 * cloud.clip(-1.5, 2) + 0.20 * tarn + 0.30 * fox + 0.10 * polish + 0.16 * deep
    save("brass", c, rough, bumps(-0.5 * polish - 1.6 * deep + 0.5 * spot * fox - 0.9 * fox, 0.30))


def chips(seed, tones, matrix, cement, many=26000, name="terrazzo", size=(5, 34), dull=False):
    """Poured terrazzo, 1.2 m: marble chips of every size in coloured cement, ground flat and polished."""
    r = np.random.default_rng(seed); p, s = [], []
    big = r.random(many) ** 3.2                                                  # few large, many small
    pts = r.uniform(0, N, (many, 2)); rad = size[0] + size[1] * big
    t = cKDTree(pts, boxsize=N)
    yy, xx = np.mgrid[0:N, 0:N]; warp = field(r, 40, 400, 1.0) * 3.0; warp2 = field(r, 40, 400, 1.0) * 3.0
    q = np.stack([(xx + warp).ravel() % N, (yy + warp2).ravel() % N], 1)
    best, who = np.full(N * N, 1e9, np.float32), np.zeros(N * N, np.int32)
    ang, squash = r.uniform(0, np.pi, many), r.uniform(0.55, 1.0, many)
    d, i = t.query(q, k=7, workers=-1)
    for k in range(7):
        j = i[:, k]; v = q - pts[j]; v -= N * np.round(v / N)
        a, b = v[:, 0] * np.cos(ang[j]) + v[:, 1] * np.sin(ang[j]), -v[:, 0] * np.sin(ang[j]) + v[:, 1] * np.cos(ang[j])
        a, b = np.abs(a), np.abs(b) / squash[j]
        e = (np.maximum(np.maximum(a, b), (a + b) * 0.76) - rad[j]).astype(np.float32)      # broken stone has corners
        m = e < best; best[m], who[m] = e[m], j[m]
    best, who = best.reshape(N, N), who.reshape(N, N)
    stone = step(-best, -0.8, 0.8)
    tones = np.array(tones, np.float32); pick = tones[r.integers(0, len(tones), many)] * r.uniform(0.82, 1.12, (many, 1)).astype(np.float32)
    vein = field(r, 60, 900, 0.8); sand = field(r, 500, 1900, 0.2); cloud = field(r, 2, 20, 1.5)
    c = pick[who] * (1 + 0.05 * vein)[..., None]
    c = c * stone[..., None] + np.array(cement, np.float32) * (1 + 0.09 * sand + 0.05 * cloud)[..., None] * (1 - stone[..., None])
    pit = step(field(r, 200, 1200, 0.6), 3.0, 3.5); scr = lines(r, 700, 900, 0.8, 0.3)
    c *= (1 - 0.6 * pit)[..., None]
    rough = 0.28 + 0.05 * (1 - stone) + 0.03 * cloud.clip(-2, 2) + 0.10 * scr + 0.4 * pit
    if dull:                                                 # not ground flat: every grain stands a little differently, and holes between them
        up = r.uniform(-1, 1, many).astype(np.float32)[who] * stone; save(name, c ** (1 / 2.2), 0.80 + 0.10 * (1 - stone) + 0.05 * vein, bumps(gaussian_filter(up * 2.2 - 3.5 * (1 - stone) - 5 * pit, 1.4, mode='wrap') + 0.4 * vein, 0.35)); return
    save(name, c ** (1 / 2.2), rough, bumps(-0.35 * (1 - stone) - 3 * pit - 0.25 * scr, 0.30))


def terrazzo(): chips(5, [(0.76, 0.68, 0.55), (0.62, 0.48, 0.33), (0.82, 0.77, 0.68), (0.54, 0.35, 0.26), (0.43, 0.43, 0.38), (0.72, 0.60, 0.44)], None, (0.60, 0.50, 0.385), many=62000, size=(3, 17))
def terrazzo_black(): chips(6, [(0.07, 0.07, 0.075), (0.045, 0.045, 0.05), (0.17, 0.16, 0.15), (0.10, 0.095, 0.095), (0.05, 0.06, 0.055)], None, (0.030, 0.029, 0.030), many=62000, name="terrazzo_black", size=(3, 17))
def terrazzo_red(): chips(8, [(0.33, 0.060, 0.045), (0.22, 0.03, 0.025), (0.40, 0.18, 0.14), (0.13, 0.025, 0.02), (0.38, 0.10, 0.075)], None, (0.19, 0.030, 0.023), many=62000, name="terrazzo_red", size=(3, 17))
def cork(): chips(9, [(0.50, 0.30, 0.145), (0.46, 0.27, 0.125), (0.54, 0.33, 0.165), (0.41, 0.23, 0.105), (0.48, 0.285, 0.135), (0.30, 0.155, 0.07), (0.51, 0.31, 0.15)], None, (0.38, 0.215, 0.10), many=9500, name="cork", size=(17, 30), dull=True)


def marble():
    """Black marble with gold in it, one slab of 1.6 m: no joints."""
    r = np.random.default_rng(11)
    cloud, crys = field(r, 2, 60, 1.5), field(r, 300, 1500, 0.4)
    a, b, c_ = field(r, 2, 300, 2.05), field(r, 2, 300, 2.0), field(r, 3, 400, 1.95)
    v1 = np.exp(-(np.abs(a) / (0.010 + 0.022 * step(cloud, -1, 2))) ** 0.8) * step(b, -0.4, 1.1)               # veins run where a noise crosses nothing
    v2 = np.exp(-(np.abs(b - 0.2) / 0.012) ** 0.9) * step(c_, 0.0, 1.3) * 0.7
    v3 = np.exp(-(np.abs(c_) / 0.008) ** 0.9) * 0.28
    c = np.array([0.020, 0.018, 0.018]) * (1 + 0.35 * cloud.clip(-2, 2) + 0.12 * crys)[..., None]
    for v, k in ((v1, (0.52, 0.36, 0.17)), (v2, (0.62, 0.56, 0.47)), (v3, (0.30, 0.27, 0.24))):
        c = c * (1 - v[..., None]) + np.array(k) * v[..., None]
    ring_, scr = np.zeros((N, N), np.float32), lines(r, 900, 800, 0.8, 0.4)
    for _ in range(5):                                          # where cups stood
        x, y, R = *r.uniform(0, N, 2), r.uniform(85, 105); yy, xx = np.mgrid[0:N, 0:N]
        d = np.hypot((xx - x + N / 2) % N - N / 2, (yy - y + N / 2) % N - N / 2); ring_ = np.maximum(ring_, np.exp(-((d - R) / 4) ** 2) * r.uniform(0.4, 1))
    rough = 0.16 + 0.05 * cloud.clip(-1.5, 2) + 0.12 * scr + 0.25 * ring_ * (0.6 + 0.4 * crys.clip(-1, 1)) + 0.05 * v1
    save("marble_black", c.clip(0, 1) ** (1 / 2.2), rough, bumps(-0.3 * scr - 0.5 * v1, 0.25))


def nap():
    """Velvet pressed by hands: the pile lies this way and that."""
    r = np.random.default_rng(13)
    lay, pile, warp = field(r, 4, 90, 1.2), field(r, 700, 1900, 0.0, (1, 0.35)), field(r, 90, 500, 0.8)
    c = 0.74 + 0.10 * lay.clip(-2, 2) + 0.05 * pile + 0.04 * warp
    save("nap", c, 0.9 - 0.06 * lay.clip(-2, 2), bumps(0.7 * pile + 1.4 * warp + 6 * gaussian_filter(lay, 6, mode="wrap"), 0.35))


def velour():
    """Curtain velvet that hangs and is not sat on: a short even pile, brushed downwards by hands, no clouds in it. The folds do the rest."""
    r = np.random.default_rng(29)
    pile, brushed = field(r, 420, 1900, 0.0, (1, 0.45)), field(r, 40, 520, 0.5, (1, 14))
    save("velour", 0.86 + 0.030 * pile + 0.022 * brushed.clip(-2, 2), 0.92 - 0.015 * brushed.clip(-2, 2), bumps(0.55 * pile + 0.25 * brushed, 0.35))


def crinkle():
    """Crinkle-finish black paint, as on instruments: hard little wrinkles, worn smooth on top."""
    r = np.random.default_rng(17)
    a, b = field(r, 120, 420, 0.7), field(r, 120, 420, 0.7)
    h = 1 - np.minimum(np.abs(a), np.abs(b)).clip(0, 0.6) / 0.6; wear, dust = field(r, 3, 40, 1.4), field(r, 5, 200, 1.0)
    top = step(h, 0.75, 1.0) * step(wear, 0.3, 1.8)
    c = 0.75 + 0.20 * top + 0.10 * (1 - h) * step(dust, -0.2, 1.4)
    save("crinkle", c, 0.62 - 0.26 * top + 0.05 * dust.clip(-1, 1), bumps(h * 3.2, 0.42))


ALL = dict(enamel=enamel, brass=brass, terrazzo=terrazzo, terrazzo_black=terrazzo_black, terrazzo_red=terrazzo_red, cork=cork, marble=marble, nap=nap, crinkle=crinkle, velour=velour)
if __name__ == "__main__":
    from multiprocessing import get_context
    want = sys.argv[1:] or list(ALL)
    ps = [get_context("spawn").Process(target=ALL[w]) for w in want]
    [p.start() for p in ps]; [p.join() for p in ps]
    sys.exit(any(p.exitcode for p in ps))
