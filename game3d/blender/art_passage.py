"""Painted surfaces for the passage behind the lobby: python3 art_passage.py [name...]. Writes art/passage_*.png and scans/own_passage_*/"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates

from art import ART, SCANS, font, noise
from art_offices import ink, layer, scanned, sheet

rng = np.random.default_rng(2008)
srgb = lambda c: np.where(np.asarray(c) <= 0.0031308, np.asarray(c) * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)
linear = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def surface(name, color, height, rough, depth=4.0, wrap=False, normal=None):
    """color is linear. height in units where depth makes a slope; wrap: it repeats sideways."""
    d = SCANS / ("own_passage_" + name)
    d.mkdir(exist_ok=True)
    h = np.pad(height, ((1, 1), (1, 1)), mode="wrap" if wrap else "edge")
    gx, gy = (h[1:-1, 2:] - h[1:-1, :-2]) / 2 * depth, (h[2:, 1:-1] - h[:-2, 1:-1]) / 2 * depth
    n = np.dstack([-gx, gy, np.ones_like(gx)])
    if normal is not None:
        n[..., :2] += (normal[..., :2] - 0.5) * 2
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    for k, a in (("color", srgb(np.clip(color, 0, 1))), ("normal", n * 0.5 + 0.5), ("rough", np.repeat(rough[..., None], 3, 2))):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / (k + ".jpg"), quality=93)
    print("scan", name, color.shape[1], color.shape[0])


def loop(a, n):
    """Make the last n columns run into the first."""
    t = np.linspace(0, 1, n)[None, :]
    t = t[..., None] if a.ndim == 3 else t
    out = a[:, :-n].copy()
    out[:, :n] = a[:, :n] * t + a[:, -n:] * (1 - t)
    return out


def carpet():
    """4.25 m of the lobby's carpet run the length of the passage, walked down to the jute. Repeats end to end."""
    W, H, X = 3072, 1012, 400                               # 723 px a metre
    c = linear(np.asarray(Image.open(SCANS / "own_carpet/color.jpg").convert("RGB").resize((1229, 1229), Image.LANCZOS), np.float32) / 255)
    pile = np.asarray(Image.open(SCANS / "own_carpet/height.jpg").convert("L").resize((1229, 1229), Image.LANCZOS), np.float32) / 255
    c = np.tile(c, (1, 3, 1))[100:100 + H, :W]
    pile = np.tile(pile, (1, 3))[100:100 + H, :W]
    N = lambda s: loop(noise(H, W + X, s, False), X)
    y = np.linspace(-1, 1, H)[:, None] + 0.10 * N(260)
    path = np.exp(-(np.abs(y + 0.04) / 0.50) ** 2.6)          # where everybody walks
    wear = np.clip(path * (0.80 + 0.30 * N(150)) + 0.16 * N(30) * path, 0, 1)
    c = c * (0.80 - 0.52 * wear[..., None]) + c.mean(2, keepdims=True) * np.array([1.0, 0.74, 0.58]) * (0.20 + 0.52 * wear[..., None])      # rubbed, then grey
    xx, yy = np.meshgrid(np.arange(W), np.arange(H))
    warp = 0.5 + 0.5 * np.sin(xx * 2 * np.pi * 768 / W)
    weft = 0.5 + 0.5 * np.sin(yy * 2 * np.pi / 4.4)
    jute = (0.16 + 0.10 * warp * weft)[..., None] * np.array([1.0, 0.74, 0.44]) * (1 + 0.25 * N(12))[..., None]
    bare = smooth(0.80, 1.12, wear + 0.10 * N((9, 26)) + 0.11 * N(3.2)) * 0.92
    c = c * (1 - bare[..., None]) + jute * bare[..., None]
    grime = np.clip(1 - 0.28 * smooth(0.2, 1.6, N(90) + 0.4 * N(25)) - 0.12 * path, 0.4, 1)
    c *= grime[..., None]
    edge = np.exp(-np.minimum(np.arange(H), H - 1 - np.arange(H))[:, None] / 26.0)
    dust = np.clip(edge * (0.8 + 0.6 * N(9)), 0, 1) * 0.45                 # fluff along the skirting
    c = c * (1 - dust[..., None]) + np.array([0.12, 0.10, 0.085]) * dust[..., None]
    for _ in range(9):                                       # spilt drinks and old gum
        px, py, r = rng.uniform(60, W - 60), rng.uniform(80, H - 80), rng.uniform(14, 70)
        d = np.hypot(xx - px, (yy - py) * 1.15) / r + 0.18 * N(18)
        s = smooth(1.05, 0.9, d) * 0.22 + 0.25 * np.exp(-((d - 1) / 0.05) ** 2)
        c *= 1 - s[..., None]
    for _ in range(26):
        px, py, r = rng.uniform(20, W - 20), rng.uniform(60, H - 60), rng.uniform(4, 8)
        s = smooth(1.1, 0.8, np.hypot(xx - px, yy - py) / r)
        c = c * (1 - s[..., None]) + np.array([0.022, 0.020, 0.020]) * s[..., None]
    h = pile * (1 - 0.6 * wear) * (1 - bare) + bare * (0.25 * warp * weft - 0.35) + 0.12 * N(3) * (1 - bare)
    surface("carpet", c, h, np.full((H, W), 0.96), 2.2, True)


def scorched(side):
    """2.6 m of wall by 3.04, the west end at the left. A metre of new plaster, a seam, then old wall that was only painted over."""
    k = 760
    W, H = int(2.6 * k), int(3.04 * k)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) / k
    y = 3.04 - y                                             # metres up from the floor
    base = linear(scanned("painted_plaster_wall", "color", W, H, 2.2, 2.6))
    base = base / base.mean((0, 1)) * np.array([0.47, 0.385, 0.25])
    nrm = scanned("painted_plaster_wall", "normal", W, H, 2.2, 2.6)
    wob = 0.10 * noise(H, W, 170, False) + 0.045 * noise(H, W, 46, False) + 0.012 * noise(H, W, 9, False)
    # the seam climbs in steps, the way a hawk and trowel leave it
    line = 1.02 + 0.16 * np.sin(y * 2.1 + 0.6 + side) + 0.06 * np.tanh(3.5 * np.sin(y * 5.3 + side)) + wob * 0.8
    new = smooth(0.004, -0.004, x - line)
    lip = np.exp(-((x - line) / 0.007) ** 2)
    crack = np.exp(-(np.abs(x - line - 0.006 + 0.004 * noise(H, W, 14, False)) / 0.0016)) * smooth(-0.2, 0.7, noise(H, W, 120, False) + 0.3)
    # soot: tongues that leaned east with the draught, then climbed and spread under the ceiling
    fx, fy = x + 0.24 * noise(H, W, 210, False) * 0.6 + 0.07 * noise(H, W, 60, False), y
    tongue = np.zeros_like(x)
    for q in range(8):
        root, lean, tall, wide = 0.35 + 0.27 * q + rng.uniform(-0.08, 0.08), rng.uniform(0.03, 0.16), rng.uniform(1.2, 2.9) * (1.08 - 0.09 * q), rng.uniform(0.15, 0.30)
        c = root + lean * fy + 0.06 * np.sin(fy * 3.1 + q * 2)
        w = wide * (0.55 + 0.75 * np.clip(fy / tall, 0, 1)) + 0.02
        tongue = np.maximum(tongue, np.exp(-((fx - c) / w) ** 2) * smooth(tall + 0.25, tall - 0.75, fy) * rng.uniform(0.7, 1.0))
    cloud = smooth(2.05, 3.0, y + 0.22 * noise(H, W, 150, False) + 0.08 * noise(H, W, 40, False)) * smooth(2.55, 1.35, x)
    soot = np.clip(np.maximum(tongue, cloud * 0.95) * smooth(2.6, 1.75, x + 0.12 * noise(H, W, 130, False)), 0, 1)
    soot = np.clip(soot * (0.86 + 0.22 * noise(H, W, 26, False)), 0, 1)
    soot = 0.55 * soot + 0.45 * gaussian_filter(soot, 34)     # smoke has no hard edges; the paint over it does the softening
    halo = np.exp(-((soot - 0.17) / 0.055) ** 2) * smooth(-0.3, 1.0, noise(H, W, 90, False))      # tar creeps to the edge of the damp and stops in a brown line
    show = soot * (1 - 0.74 * new)
    roll = 0.75 + 0.25 * smooth(-0.6, 0.6, noise(H, W, (240, 24), False))     # the roller held more paint in some passes
    show = np.clip(show * roll, 0, 1)
    c = base * 1.12 * (1 - 0.88 * show[..., None] * np.array([0.90, 1.0, 1.06])) * (1 - 0.17 * (halo * (1 - 0.8 * new))[..., None] * np.array([0.35, 0.85, 1.5]))
    c = c * (1 - new[..., None]) + (c * 0.35 + 0.65 * c.mean((0, 1)) * np.array([1.05, 1.04, 1.0]) * 1.12) * new[..., None]
    c *= 1 - 0.38 * (crack * (0.4 + show))[..., None]
    c *= (1 - 0.30 * np.exp(-y / 0.16) * (0.8 + 0.4 * noise(H, W, 40, False)))[..., None]       # mop line
    for _ in range(5):                                       # drips of the hurried coat
        px, py, L = rng.uniform(1.15, 2.4), rng.uniform(0.9, 2.4), rng.uniform(0.05, 0.22)
        s = np.exp(-((x - px) / 0.0028) ** 2) * (y < py) * (y > py - L)
        c *= (1 + 0.10 * s)[..., None]
        crack = np.maximum(crack, -0.0 * s)
    # blisters in the old paint, thickest in the soot
    b = np.zeros((H, W), np.float32)
    n = 0
    while n < 430:
        px, py = rng.integers(20, W - 20), rng.integers(20, H - 20)
        if rng.random() > soot[py, px] ** 1.5 * (1 - new[py, px]):
            continue
        r = rng.uniform(4, 17) * (0.7 + 0.8 * rng.random() ** 3)
        R = int(r + 3)
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
        d = np.hypot(xx * rng.uniform(0.75, 1.2), yy) / r
        y0, y1, x0, x1 = max(0, py - R), min(H, py + R + 1), max(0, px - R), min(W, px + R + 1)
        dome = np.sqrt(np.clip(1 - d * d, 0, 1)) * r / 12
        if rng.random() < 0.13:                              # burst: a crater with a rim
            dome = np.exp(-((d - 0.85) / 0.16) ** 2) * r / 22
            spot = np.clip(1 - d, 0, 1)[y0 - py + R:y1 - py + R, x0 - px + R:x1 - px + R]
            c[y0:y1, x0:x1] *= (1 - 0.38 * np.minimum(1, spot * 2.5))[..., None]
        b[y0:y1, x0:x1] = np.maximum(b[y0:y1, x0:x1], dome[y0 - py + R:y1 - py + R, x0 - px + R:x1 - px + R])
        n += 1
    h = b * 3.2 + new * 1.2 + lip * 1.0 - crack * 3.2 + 1.6 * gaussian_filter(noise(H, W, 34, False), 3) * new * 0.3
    nrm[..., :2] = 0.5 + (nrm[..., :2] - 0.5) * (1 - 0.72 * new)[..., None]    # new plaster is flat
    rough = np.clip(0.60 + 0.16 * show + 0.05 * noise(H, W, 20, False) - 0.10 * new, 0, 1)
    if side:                                                 # the south wall is seen the other way round: west at the right
        c, h, rough, nrm = c[:, ::-1], h[:, ::-1], rough[:, ::-1], nrm[:, ::-1].copy()
        nrm[..., 0] = 1 - nrm[..., 0]
    surface("scorch_" + ("south" if side else "north"), c, h, rough, 0.75, normal=nrm)


def scorch():
    scorched(0)
    scorched(1)


def plaque():
    """300 by 74 mm. Cut letters filled with black wax, a cut line round, and a bright field somebody rubs with a cloth."""
    W, H = 2048, 505
    im = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(im)
    t, f = "INEZ REYES, 1991 TO 2008", font("Copperplate.ttc", 214, 0)
    gap = 26
    w = sum(f.getlength(ch) + gap for ch in t) - gap
    q = W - w / 2
    for ch in t:
        d.text((q, H + 8), ch, font=f, fill=255, anchor="lm")
        q += f.getlength(ch) + gap
    for i, g in ((62, 7), (84, 3)):
        d.rounded_rectangle([i, i, W * 2 - i, H * 2 - i], 34, outline=255, width=g)
    cut = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
    cut = gaussian_filter(cut, 0.7)
    a = np.array([0.80, 0.555, 0.15]) * np.ones((H, W, 3))
    swirl = noise(H, W, (3, 160), False) * 0.5 + noise(H, W, (160, 3), False) * 0.25
    y, x = np.mgrid[0:H, 0:W]
    edge = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    near = gaussian_filter(cut, 9)                           # polish left in the letters' corners
    a *= (1 + 0.035 * swirl)[..., None]
    a *= (1 - 0.40 * np.clip(near * 2.0 - 0.05, 0, 1) * (1 - cut) * (0.6 + 0.4 * noise(H, W, 7, False)))[..., None]
    a *= 1 - (0.42 * np.exp(-edge / 16.0))[..., None] * np.array([0.7, 1, 1.4])
    a = a * (1 - 0.95 * cut[..., None]) + np.array([0.013, 0.011, 0.010]) * 0.95 * cut[..., None]
    r = 0.17 + 0.05 * np.abs(swirl) + 0.35 * near + 0.45 * cut + 0.25 * np.exp(-edge / 14.0)
    surface("plaque", a, -gaussian_filter(cut, 1.2) * 3 + 0.10 * swirl, r, 0.8)


def signs():
    """One picture for every printed thing here. Cells are cut out in passage.py by the same boxes."""
    W, H = 2048, 2048
    out = np.zeros((H, W, 3))
    f = lambda s, i=2: font("Futura.ttc", s, i)

    def cell(x, y, w, h, paper, col, draw, edge=0.08):
        a = sheet(w, h, paper, 0.02, 0.006, edge)
        im, d = layer(a)
        draw(d, w, h)
        a = ink(a, im, col, 0.94, 0.05)
        out[y:y + h, x:x + w] = a
    # 0: EXIT for the lit box (red glass, letters clear)
    cell(0, 0, 1024, 420, (200, 16, 10), (255, 238, 224), lambda d, w, h: d.text((w / 2, h / 2 + 6), "EXIT", font=f(300), fill=255, anchor="mm"), 0.25)

    def push(d, w, h):
        d.text((w / 2, 90), "PUSH BAR", font=f(118), fill=255, anchor="mm")
        d.text((w / 2, 205), "TO OPEN", font=f(118), fill=255, anchor="mm")
    cell(1024, 0, 1024, 300, (28, 74, 50), (236, 232, 214), push)

    def keep(d, w, h):
        d.rectangle([16, 16, w - 16, h - 16], outline=255, width=7)
        d.text((w / 2, 95), "THIS DOOR STAYS", font=f(82), fill=255, anchor="mm")
        d.text((w / 2, 190), "UNLOCKED", font=f(104), fill=255, anchor="mm")
        d.text((w / 2, 290), "whenever anyone is in the building", font=f(42, 0), fill=255, anchor="mm")
    cell(1024, 320, 1024, 360, (236, 230, 208), (150, 24, 20), keep)

    def hose(d, w, h):
        d.text((w / 2, h / 2), "FIRE HOSE", font=f(120), fill=255, anchor="mm")
    cell(0, 440, 1000, 190, (168, 26, 20), (240, 234, 216), hose)

    def test(d, w, h):                                       # inspection tag: last signed this month
        g = font("Courier New Bold.ttf", 34)
        d.text((w / 2, 60), "HOSE TESTED", font=f(52), fill=255, anchor="mm")
        for i, t in enumerate(("MAR   K.R.", "JUN   K.R.", "SEP   K.R.", "OCT   K.R.")):
            d.line([30, 178 + i * 74, w - 30, 178 + i * 74], fill=150, width=2)
            d.text((44, 134 + i * 74), t, font=g, fill=255)
    cell(0, 700, 400, 460, (214, 190, 120), (40, 36, 40), test, 0.2)

    def quiet(d, w, h):
        d.text((w / 2, 74), "QUIET PLEASE", font=font("Bodoni 72.ttc", 104, 2), fill=255, anchor="mm")
        d.text((w / 2, 168), "The picture has started", font=font("Bodoni 72.ttc", 58, 1), fill=255, anchor="mm")
    cell(420, 700, 900, 230, (30, 26, 26), (214, 178, 104), quiet)

    def ends(d, w, h):
        d.text((w / 2, h / 2), "CHAIRS   ROW N", font=f(74), fill=255, anchor="mm")
    cell(420, 950, 900, 150, (226, 218, 190), (36, 34, 40), ends)
    a = out
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(ART / "passage_signs.png")
    print("art signs")


def tiles():
    """Hose jacket: woven canvas, a red thread down it. 0.12 m of hose by its flat width; repeats along."""
    W, H = 512, 256
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    k = 0.5 + 0.5 * np.sin(x * 2 * np.pi * 32 / W + np.pi * (np.floor(y / 8) % 2))
    c = np.array([0.40, 0.34, 0.235]) * (0.62 + 0.42 * k)[..., None] * (1 + 0.12 * loop(noise(H, W + 60, 24, False), 60))[..., None]
    red = np.exp(-((y - H / 2) / 9) ** 4)
    c = c * (1 - red[..., None]) + np.array([0.24, 0.022, 0.016]) * (0.6 + 0.5 * k)[..., None] * red[..., None]
    surface("hose", c, k, np.full((H, W), 0.92), 3, True)


if __name__ == "__main__":
    for t in sys.argv[1:] or ["carpet", "scorch", "plaque", "signs", "tiles"]:
        globals()[t]()
