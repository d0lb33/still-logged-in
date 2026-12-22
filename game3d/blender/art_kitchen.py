"""Pictures and surfaces for Maya's kitchen: python3 art_kitchen.py [name...]. Writes art/kitchen_*.png and scans/own_kitchen_*/"""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy.ndimage import gaussian_filter, zoom

ROOT = Path(__file__).resolve().parents[1]
ART, SCANS, OLD = ROOT / "art", ROOT / "scans", ROOT.parent / "assets"
F = "/System/Library/Fonts/Supplemental/"
rng = np.random.default_rng(1108)
HAND = "Bradley Hand Bold.ttf"


def font(name, size, index=0):
    p = Path(F + name)
    return ImageFont.truetype(str(p if p.exists() else Path("/System/Library/Fonts") / name), size, index=index)


def noise(h, w, s, wrap=True):
    a = gaussian_filter(rng.normal(size=(h, w)), s, mode="wrap" if wrap else "reflect")
    return a / a.std()


def scan(name, color, height, rough, depth=6.0):
    d = SCANS / ("own_kitchen_" + name)
    d.mkdir(exist_ok=True)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * depth
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * depth
    n = np.dstack([-dx, dy, np.ones_like(dx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    for k, a in (("color", color), ("normal", n * 0.5 + 0.5), ("rough", np.repeat(rough[..., None], 3, 2)), ("height", np.repeat(height[..., None], 3, 2))):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / (k + ".jpg"), quality=95)


def hand(im, text, x, y, size, ink=(30, 32, 48), wild=1.0, f=HAND, gap=1.0):
    """Handwriting: every letter sits a little differently from the last."""
    ff = font(f, size)
    x0 = x
    for line in text.split("\n"):
        x = x0
        drift = 0.0
        for c in line:
            drift += rng.normal(0, size * 0.006 * wild)
            g = Image.new("L", (size * 2, size * 2), 0)
            ImageDraw.Draw(g).text((size * 0.5, size * 0.3), c, font=ff, fill=255)
            g = g.rotate(rng.normal(0, 2.6 * wild), Image.BICUBIC, center=(size, size))
            im.paste(Image.new("RGB", g.size, ink), (int(x - size * 0.5), int(y - size * 0.3 + drift + rng.normal(0, size * 0.018 * wild))), g.point(lambda v: int(v * 0.92)))
            x += ff.getlength(c) * gap * (1 + rng.normal(0, 0.03 * wild))
        y += int(size * 1.16)
    return x


def aged(im, amount=0.05, coarse=30):
    a = np.asarray(im.convert("RGB"), np.float32)
    h, w = a.shape[:2]
    a = a * (1 + 0.5 * amount * noise(h, w, coarse * 1.6, False) + 0.012 * noise(h, w, 0.8, False))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- surfaces
def tile():
    """Hand-made wall tiles, 8 by 8, no two the same green. One picture is 0.8 m."""
    N, k = 2048, 8
    s = N // k
    c, h, r = np.zeros((N, N, 3)), np.zeros((N, N)), np.zeros((N, N))
    y, x = np.mgrid[0:s, 0:s] / (s - 1) * 2 - 1
    for j in range(k):
        for i in range(k):
            wob = 0.012 * np.sin(y * 2 + rng.uniform(0, 6)) + rng.uniform(-0.006, 0.006)
            ex, ey = np.abs(x + wob) / 0.968, np.abs(y + 0.012 * np.sin(x * 2 + rng.uniform(0, 6))) / 0.968
            q = np.maximum(ex, ey) + 0.05 * np.clip(ex + ey - 1.86, 0, 1) * 6
            inside = np.clip((1.0 - q) / 0.012, 0, 1)
            pillow = np.clip((1.0 - q) / 0.10, 0, 1) ** 0.5
            lump = gaussian_filter(rng.normal(size=(s, s)), 34, mode="reflect")
            lump /= lump.std()
            pool = np.clip((q - 0.80) / 0.2, 0, 1)
            tone = 1 + rng.normal(0, 0.085)
            hue = rng.normal(0, 0.022)
            base = np.array([0.36 + hue, 0.49, 0.47 - hue]) * tone
            g = base[None, None] * (1 + 0.035 * lump[..., None]) * (1 - 0.28 * pool[..., None])
            g += (0.12 * np.clip((q - 0.955) / 0.03, 0, 1) * inside)[..., None]                 # glaze breaks pale on the edge
            speck = gaussian_filter((rng.random((s, s)) > 0.9994).astype(float), 1.3) * 9
            g *= 1 - np.clip(speck, 0, 0.7)[..., None]
            grout = np.array([0.40, 0.37, 0.33])
            v = g * inside[..., None] + grout * (1 - inside[..., None])
            a, b = j * s, i * s
            c[a:a + s, b:b + s] = v
            tx, ty = rng.normal(0, 0.05, 2)
            h[a:a + s, b:b + s] = 0.15 + inside * (0.35 * pillow + 0.035 * lump + 0.25 + tx * x + ty * y)
            r[a:a + s, b:b + s] = 0.10 + 0.8 * (1 - inside) + 0.03 * np.abs(lump)
    c *= (1 + 0.03 * noise(N, N, 1.2) * (r[..., ] > 0.5))[..., None]
    c = np.where((r > 0.5)[..., None], c * (1 + 0.14 * noise(N, N, 60))[..., None], c)
    scan("tile", c, gaussian_filter(h, 1.4, mode="wrap"), r, 9)


def counter():
    """An old stone worktop: warm grey, worn through its polish in brown islands. One picture is 1.2 m."""
    N = 2048
    big, mid, small, fine = noise(N, N, 90), noise(N, N, 22), noise(N, N, 6), noise(N, N, 1.3)
    f = 0.42 * big + 0.55 * mid + 0.36 * small + 0.10 * fine
    isle = np.clip((f - 0.85) / 0.85, 0, 1) * 0.30
    halo = np.clip((f - 0.38) / 0.5, 0, 1)
    vein = np.exp(-(np.abs(noise(N, N, 46) + 0.12 * small) / 0.022) ** 1.2)
    base = np.array([0.57, 0.50, 0.41])[None, None] * (1 + 0.05 * big + 0.045 * mid + 0.035 * fine)[..., None]
    c = base * (1 - 0.12 * halo[..., None]) + np.array([0.03, 0.0, -0.02]) * halo[..., None]
    c = c * (1 - isle[..., None]) + np.array([0.27, 0.165, 0.11]) * (1 + 0.14 * small + 0.10 * fine)[..., None] * isle[..., None]
    c = c * (1 - 0.22 * vein[..., None])
    chips = np.clip((noise(N, N, 3.2) - 2.55) / 0.3, 0, 1)
    c = c * (1 - 0.55 * chips[..., None])
    scan("counter", c, 0.55 - 0.16 * isle - 0.2 * chips + 0.018 * fine, 0.30 + 0.40 * isle + 0.10 * halo + 0.03 * fine, 5)


def knit():
    """Stocking stitch: columns of Vs with fuzz. One picture is 24 stitches across."""
    N, n = 1536, 24
    w = N / n
    y, x = np.mgrid[0:N, 0:N].astype(np.float64)
    u = (x / w) % 1 - 0.5
    rows = 32
    v = y / (N / rows)
    leg = np.sign(u)
    phase = (v + np.abs(u) * 1.55 + 0.06 * noise(N, N, 40)) % 1
    across = 1 - (np.abs(np.abs(u) - 0.25) / 0.25) ** 2.2
    along = np.sin(np.pi * phase) ** 0.7
    h = np.clip(across, 0, 1) ** 0.6 * (0.35 + 0.65 * along)
    ply = np.sin((phase * 2 + np.abs(u) * 9) * 2 * np.pi) * 0.5 + 0.5
    h = h * (0.86 + 0.14 * ply) + 0.022 * noise(N, N, 1.0)
    stitch = zoom(rng.normal(size=(rows, n)), (N / rows, N / n), order=0)[:N, :N]
    c = np.array([0.55, 0.55, 0.55])[None, None] * (0.38 + 0.70 * np.clip(h, 0, 1) + 0.03 * stitch + 0.03 * noise(N, N, 1.2))[..., None]
    scan("knit", c, h, np.full((N, N), 0.93), 8)


# ---------------------------------------------------------------- pictures
def bokeh(im, x, y, r, col, a):
    h, w = im.shape[:2]
    x0, x1, y0, y1 = int(max(0, x - r - 3)), int(min(w, x + r + 3)), int(max(0, y - r - 3)), int(min(h, y + r + 3))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    q = np.hypot(xx - x, yy - y) / r
    m = np.clip((1 - q) * r / 2.2, 0, 1) * (0.72 + 0.28 * np.clip(q, 0, 1) ** 4)
    im[y0:y1, x0:x1] += (m * a)[..., None] * np.array(col)


def harbour():
    """What is outside: the harbour across the road at eleven at night, out of focus and wet."""
    W, H = 2048, 1024
    y, x = np.mgrid[0:H, 0:W] / np.array([H, W]).reshape(2, 1, 1)
    sea = 0.60
    sky = np.array([0.007, 0.018, 0.036])[None, None] * (0.55 + 1.5 * np.clip(y / sea, 0, 1) ** 1.6)[..., None]
    cloud = gaussian_filter(rng.normal(size=(H, W)), (36, 120))
    cloud /= cloud.std()
    im = sky * (1 + 0.20 * cloud)[..., None] + np.array([0.030, 0.018, 0.008]) * (np.exp(-((y - sea) / 0.13) ** 2) * np.exp(-((x - 0.62) / 0.3) ** 2))[..., None]
    water = np.array([0.008, 0.019, 0.034])[None, None] * (1.25 - 0.6 * np.clip((y - sea) / (1 - sea), 0, 1))[..., None]
    im = np.where((y > sea)[..., None], water, im)
    line = lambda s, a, k: a * sum(np.sin(np.linspace(0, 1, W) * f * 6.283 + p) / f for f, p in zip((1.3, 2.9, 6.1, 13), rng.uniform(0, 6, 4))) + k
    for amp, base, col in ((0.045, 0.505, (0.008, 0.017, 0.030)), (0.022, 0.555, (0.0045, 0.0095, 0.017))):
        top = line(0, amp, base)
        im = np.where(((y > top[None]) & (y < sea))[..., None], np.array(col), im)
    town = np.zeros((H, W))
    xx = 0
    while xx < W:
        w = int(rng.uniform(26, 84))
        t = (sea - rng.uniform(0.018, 0.075)) * H
        if rng.random() < 0.86:
            town[int(t):int(sea * H), xx:xx + w] = 1
        xx += w
    town = gaussian_filter(town, 3.5)
    im = im * (1 - town[..., None]) + np.array([0.0035, 0.0065, 0.0115]) * town[..., None]
    im = np.stack([gaussian_filter(im[..., k], 4) for k in range(3)], -1)
    warm, white, red, green = (1.0, 0.47, 0.13), (0.85, 0.92, 1.0), (1.0, 0.07, 0.03), (0.15, 1.0, 0.45)
    lights = []
    for _ in range(46):
        px = rng.uniform(0.0, 1.0) * W
        lights.append((px, (sea - rng.uniform(0.004, 0.055)) * H, rng.uniform(4, 9), warm if rng.random() < 0.72 else white, rng.uniform(0.10, 0.55)))
    for px in (0.12, 0.27, 0.385, 0.52, 0.66, 0.79, 0.93):                      # the harbour lamps, nearer
        lights.append((px * W + rng.uniform(-60, 60), (sea - 0.050 + rng.uniform(-0.022, 0.018)) * H, rng.uniform(9, 19), warm, rng.uniform(0.6, 2.2)))
    lights += [(0.455 * W, (sea + 0.012) * H, 10, green, 0.55), (0.60 * W, (sea - 0.008) * H, 9, red, 0.9), (0.845 * W, 0.46 * H, 7, red, 0.55)]
    for k in range(13):                                                          # the last ferry, tied up
        lights.append((0.70 * W + k * 14, (sea - 0.016) * H, 5.2, (1.0, 0.74, 0.42), 0.45))
        if 2 < k < 11:
            lights.append((0.70 * W + k * 14, (sea - 0.034) * H, 4.6, (1.0, 0.74, 0.42), 0.32))
    ripple = noise(H, W, (1.6, 26), False)
    for px, py, r, col, a in lights:
        bokeh(im, px, py, r, col, a)
        fall = np.exp(-np.clip(y - sea, 0, 1) / 0.17) * (y > sea + 0.004)
        wob = (x * W - px + 5 * noise(H, 1, 7, False)) / (r * 1.15)
        im += (np.exp(-wob ** 2) * fall * a * 0.42 * np.clip(0.55 + 0.6 * ripple, 0, 2))[..., None] * np.array(col)
    glowy = np.stack([gaussian_filter(np.minimum(im[..., k], 1.5), 34) for k in range(3)], -1)   # the light the rain catches
    im = im + glowy * 0.55
    # shoreline and road close by: a railing and wet asphalt
    near = np.clip((y - 0.90) / 0.05, 0, 1)[..., None]
    im = im * (1 - 0.86 * near) + np.array([0.014, 0.011, 0.010]) * near
    im = np.stack([gaussian_filter(im[..., k], 1.4) for k in range(3)], -1)
    s = np.where(im <= 0.0031308, im * 12.92, 1.055 * np.clip(im, 1e-6, None) ** (1 / 2.4) - 0.055)
    s += rng.uniform(-0.5, 0.5, s.shape) / 255
    Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)).save(ART / "kitchen_harbour.png")


PAPERS = {}   # name: rectangle on the sheet, used by rooms/kitchen.py


def place_photo(kind, w=520, h=380):
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w]).reshape(2, 1, 1)
    if kind == "ferry":
        a = np.array([0.93, 0.66, 0.44]) * (1 - y[..., None]) * 0.5 + np.array([0.86, 0.72, 0.62]) * y[..., None] + 0.12
        sea = y > 0.62
        a[sea] = (np.array([0.42, 0.50, 0.55]) * (1.1 - 0.5 * (y[sea][:, None] - 0.62)) + 0.05 * noise(h, w, (1, 12), False)[sea][:, None])
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        d.polygon([(0, 226), (120, 214), (190, 224), (520, 230), (520, 238), (0, 238)], fill=(96, 98, 112))
        d.polygon([(214, 226), (420, 226), (400, 256), (236, 256)], fill=(52, 58, 66))
        d.rectangle([240, 202, 396, 226], fill=(232, 224, 208)); d.rectangle([276, 182, 352, 202], fill=(222, 212, 196)); d.rectangle([318, 158, 336, 182], fill=(150, 44, 34))
        for k in range(11):
            d.rectangle([248 + k * 13, 208, 255 + k * 13, 217], fill=(70, 72, 80))
    elif kind == "light":
        a = np.array([0.50, 0.66, 0.78]) * (1.12 - 0.35 * y[..., None]) + 0.05 * noise(h, w, (14, 60), False)[..., None]
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        d.polygon([(0, 300), (130, 270), (260, 252), (420, 280), (520, 300), (520, 380), (0, 380)], fill=(92, 96, 74))
        d.polygon([(262, 256), (270, 110), (304, 110), (312, 256)], fill=(236, 232, 224))
        for q in (0.25, 0.62):
            d.polygon([(263 + 7 * (1 - q), 256 - 146 * q), (265 + 7 * (1 - q), 256 - 146 * q - 30), (309 - 6 * q, 256 - 146 * q - 30), (311 - 6 * q, 256 - 146 * q)], fill=(170, 52, 40))
        d.rectangle([264, 100, 310, 110], fill=(40, 40, 44)); d.rectangle([273, 78, 301, 100], fill=(238, 220, 160)); d.polygon([(270, 78), (304, 78), (287, 58)], fill=(40, 40, 44))
        d.rectangle([330, 236, 392, 264], fill=(230, 224, 214)); d.polygon([(324, 238), (398, 238), (361, 214)], fill=(110, 60, 50))
    elif kind == "marlow":
        im = ImageOps.fit(Image.open(OLD / "night.png").convert("RGB").crop((760, 0, 1536, 560)), (w, h))
        im = Image.fromarray(np.clip(np.asarray(im, np.float32) * 1.15 + 10, 0, 255).astype(np.uint8))
        im.paste(im.crop((0, 0, w, h)).filter(ImageFilter.GaussianBlur(3.2)), (0, 0))
    else:
        im = ImageOps.fit(Image.open(OLD / "inside.png").convert("RGB").crop((1200, 60, 1536, 330)), (w, h))
        im = Image.fromarray(np.clip(np.asarray(im.filter(ImageFilter.GaussianBlur(2.0)), np.float32) * 1.5 + 14, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.GaussianBlur(1.1))
    out = Image.new("RGB", (w + 44, h + 44), (236, 230, 216))
    a = np.asarray(im, np.float32) * 0.86 + 18
    out.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (22, 22))
    return out


def papers():
    W = 2048
    sheet = Image.new("RGB", (W, W), (226, 219, 203))
    at = {}

    def lay(name, im, x, y):
        sheet.paste(im, (x, y))
        at[name] = [x / W, 1 - (y + im.height) / W, (x + im.width) / W, 1 - y / W]

    # The key's tag. The words are Maya's.
    tag = Image.new("RGB", (640, 340), (214, 190, 146))
    d = ImageDraw.Draw(tag)
    for q, t in ((14, 3),):
        d.rounded_rectangle([q, q, 640 - q, 340 - q], 30, outline=(168, 138, 96), width=t)
    d.ellipse([34, 142, 90, 198], fill=(178, 58, 44)); d.ellipse([48, 156, 76, 184], fill=(60, 46, 34))
    hand(tag, "FRONT.\nSTICKS.\nLIFT AND PUSH.", 112, 44, 66, (34, 30, 44), 1.2, gap=0.97)
    lay("tag", aged(tag, 0.06, 26), 0, 0)
    back = Image.new("RGB", (640, 340), (210, 186, 142))
    d = ImageDraw.Draw(back)
    d.ellipse([550, 142, 606, 198], fill=(178, 58, 44)); d.ellipse([564, 156, 592, 184], fill=(60, 46, 34))
    lay("tagback", aged(back, 0.08, 20), 0, 350)

    # Ferry times
    f = Image.new("RGB", (520, 760), (232, 224, 200))
    d = ImageDraw.Draw(f)
    d.rectangle([0, 0, 520, 130], fill=(26, 58, 84))
    d.text((30, 18), "HARBOR FERRY", font=font("Futura.ttc", 54), fill=(236, 226, 200)); d.text((32, 82), "AUTUMN TIMES   SEPT 8 TO NOV 30", font=font("Futura.ttc", 22), fill=(222, 206, 170))
    ff = font("Futura.ttc", 25)
    for k, (a, b, c) in enumerate((("6:10", "6:52", "Exc. Sun"), ("7:25", "8:07", ""), ("8:40", "9:22", ""), ("10:15", "10:57", ""), ("12:00", "12:42", ""), ("1:45", "2:27", ""), ("3:30", "4:12", ""), ("5:05", "5:47", ""), ("6:35", "7:17", ""), ("8:20", "9:02", ""), ("10:30", "11:12", "Fri, Sat"))):
        yy = 196 + k * 45
        if k % 2:
            d.rectangle([18, yy - 6, 502, yy + 36], fill=(218, 210, 184))
        for q, t in ((44, a), (200, b), (356, c)):
            d.text((q, yy), t, font=ff, fill=(34, 42, 52))
    d.text((44, 148), "Leaves", font=font("Futura.ttc", 22), fill=(120, 40, 30)); d.text((200, 148), "Arrives", font=font("Futura.ttc", 22), fill=(120, 40, 30))
    for w_ in range(3):
        d.ellipse([190 - w_, 636 - w_, 290 + w_, 686 + w_], outline=(40, 60, 130))
    d.text((44, 712), "Dogs travel free.  Cats at the captain’s discretion.", font=font("Futura.ttc", 18), fill=(60, 60, 60))
    lay("ferry", aged(f, 0.05, 40), 660, 0)

    # Shopping list
    s = Image.new("RGB", (420, 700), (238, 232, 212))
    d = ImageDraw.Draw(s)
    for k in range(14):
        d.line([0, 74 + k * 46, 420, 74 + k * 46], fill=(168, 186, 200), width=2)
    items = ["Milk", "Bread, the good one", "Lamp oil (booth)", "Splicing tape", "Cat food. WET.", "Vinegar", "Tulips", "Birthday candles", "23. so, two boxes"]
    for k, t in enumerate(items):
        hand(s, t, 30, 34 + k * 46 * 1.35, 40, (36, 44, 92), 1.1)
        if k in (0, 1, 3, 4, 7):
            d.line([24, 60 + k * 62, 40 + len(t) * 18, 54 + k * 62 + rng.uniform(-5, 5)], fill=(36, 44, 92), width=4)
    lay("list", aged(s, 0.04, 40), 1190, 0)

    # October, one square ringed
    c = Image.new("RGB", (430, 560), (240, 234, 220))
    d = ImageDraw.Draw(c)
    d.rectangle([0, 0, 430, 96], fill=(142, 40, 30)); d.text((28, 16), "OCTOBER", font=font("Futura.ttc", 58), fill=(244, 232, 208))
    for k, t in enumerate("SMTWTFS"):
        d.text((26 + k * 57, 112), t, font=font("Futura.ttc", 26), fill=(142, 40, 30))
    for n in range(1, 32):
        q = n + 3
        d.text((22 + (q % 7) * 57, 160 + (q // 7) * 74), str(n), font=font("Futura.ttc", 26), fill=(50, 46, 44))
    px, py = 22 + 5 * 57, 160
    for k in range(3):
        d.ellipse([px - 16 - k, py - 12 + k, px + 34 + k * 2, py + 42 + k], outline=(180, 30, 30), width=3)
    hand(c, "last reel!", 250, 206, 34, (170, 30, 30))
    lay("october", aged(c, 0.03, 40), 1620, 0)

    # Pictures of places
    x = 0
    for k in ("ferry", "light", "marlow", "harbour"):
        im = place_photo(k, 440, 320)
        lay("photo_" + k, im, x, 780)
        x += 494
    # A strip of film held up to the light: six frames of the sea coming in
    st = Image.new("RGB", (1000, 170), (26, 14, 8))
    d = ImageDraw.Draw(st)
    for k in range(32):
        for yy in (9, 147):
            d.rounded_rectangle([6 + k * 31.4, yy, 23 + k * 31.4, yy + 14], 3, fill=(206, 196, 176))
    for k in range(6):
        yy, xx = np.mgrid[0:112, 0:152] / np.array([112, 152]).reshape(2, 1, 1)
        a = np.array([0.72, 0.42, 0.18]) * (1.1 - 0.7 * yy[..., None]) * np.where(yy > 0.55, 0.62, 1)[..., None]
        a += 0.16 * np.exp(-((yy - 0.62 - 0.03 * k - 0.03 * np.sin(xx * 9 + k)) / 0.02) ** 2)[..., None]
        st.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), (14 + k * 164, 29))
    lay("film", st, 0, 1160)

    # The clock's face
    K = 560
    im = Image.new("RGB", (K, K), (232, 222, 196))
    d = ImageDraw.Draw(im)
    for k in range(60):
        a = np.radians(k * 6)
        r0 = 0.415 if k % 5 else 0.395
        d.line([K / 2 + K * r0 * np.sin(a), K / 2 - K * r0 * np.cos(a), K / 2 + K * 0.445 * np.sin(a), K / 2 - K * 0.445 * np.cos(a)], fill=(38, 34, 30), width=3 if k % 5 else 8)
    ff = font("Futura.ttc", 58)
    for n in range(1, 13):
        a = np.radians(n * 30)
        d.text((K / 2 + K * 0.325 * np.sin(a), K / 2 - K * 0.325 * np.cos(a)), str(n), font=ff, fill=(38, 34, 30), anchor="mm")
    d.text((K / 2, K * 0.68), "MERIDIAN", font=font("Futura.ttc", 20), fill=(90, 70, 56), anchor="mm")
    lay("clock", aged(im, 0.05, 60), 0, 1350)

    # A card, a receipt, a recipe
    r = Image.new("RGB", (600, 380), (240, 232, 210))
    d = ImageDraw.Draw(r)
    d.line([0, 78, 600, 78], fill=(200, 90, 80), width=3)
    for k in range(6):
        d.line([0, 126 + k * 46, 600, 126 + k * 46], fill=(170, 186, 200), width=2)
    hand(r, "Potato + leek", 30, 18, 50, (40, 40, 60))
    hand(r, "4 leeks. More butter than you think.\nThyme from the sill if Olive\nhasn’t sat on it. Low heat, one reel.\n(20 min.) Don’t answer the phone.", 30, 92, 36, (40, 40, 60), gap=0.96)
    lay("recipe", aged(r, 0.05, 40), 580, 1350)
    g = Image.new("RGB", (300, 520), (236, 234, 228))
    d = ImageDraw.Draw(g)
    d.text((150, 34), "HARBOR", font=font("Futura.ttc", 40), fill=(60, 60, 64), anchor="mm"); d.text((150, 70), "GROCERY", font=font("Futura.ttc", 26), fill=(60, 60, 64), anchor="mm")
    for k in range(13):
        d.rectangle([24, 112 + k * 27, 24 + int(rng.uniform(70, 150)), 121 + k * 27], fill=(120, 120, 124)); d.rectangle([226, 112 + k * 27, 274, 121 + k * 27], fill=(120, 120, 124))
    lay("receipt", aged(g, 0.03, 30), 1200, 1350)
    # Spines and covers
    sp = Image.new("RGB", (520, 640), (40, 34, 30))
    d = ImageDraw.Draw(sp)
    titles = [("THE STANDARD PROJECTIONIST", (92, 24, 20), (222, 188, 120)), ("SPLICING & REPAIR", (24, 44, 56), (214, 200, 170)), ("TIDE TABLES", (206, 190, 150), (40, 44, 60)), ("A FIELD GUIDE TO SEABIRDS", (52, 70, 44), (226, 214, 180)),
              ("SOUPS", (184, 96, 36), (246, 232, 204)), ("LIGHT", (22, 20, 20), (220, 214, 204)), ("CARE OF THE OLDER CAT", (70, 40, 66), (228, 204, 190)), ("ELECTRICITY FOR LADIES", (150, 130, 96), (50, 34, 28))]
    for k, (t, b, i) in enumerate(titles):
        d.rectangle([0, k * 80, 520, k * 80 + 80], fill=b)
        for q in (14, 24, 490, 500):
            d.line([q, k * 80, q, k * 80 + 80], fill=i, width=2)
        size = 40
        while font("Futura.ttc", size).getlength(t) > 430:
            size -= 2
        d.text((258, k * 80 + 40), t, font=font("Futura.ttc", size), fill=i, anchor="mm")
    lay("spines", aged(sp, 0.07, 14), 1520, 1350)
    sheet.save(ART / "kitchen_papers.png")
    import json
    (ART / "kitchen_papers.json").write_text(json.dumps(at, indent=1))


def tins():
    W = 2048
    sheet = Image.new("RGB", (W, W), (150, 140, 120))
    at = {}

    def lay(name, im, x, y):
        sheet.paste(im, (x, y))
        at[name] = [x / W, 1 - (y + im.height) / W, (x + im.width) / W, 1 - y / W]
    # Cat food, all the way round. The side that shows has a cat on it.
    w, h = 1600, 300
    im = Image.new("RGB", (w, h), (198, 196, 184))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 26], fill=(40, 62, 78)); d.rectangle([0, h - 26, w, h], fill=(40, 62, 78))
    for ox in (0, 800):
        d.rectangle([ox + 500, 26, ox + 800, h - 26], fill=(58, 86, 104))
        x, y = ox + 330, 236                              # a sitting cat
        k = (22, 24, 28)
        d.ellipse([x - 52, y - 92, x + 46, y + 14], fill=k); d.ellipse([x - 34, y - 150, x + 26, y - 40], fill=k); d.ellipse([x - 38, y - 186, x + 30, y - 124], fill=k)
        d.polygon([(x - 36, y - 156), (x - 32, y - 202), (x - 8, y - 180)], fill=k); d.polygon([(x + 28, y - 156), (x + 24, y - 202), (x + 0, y - 180)], fill=k)
        d.arc([x + 10, y - 60, x + 96, y + 14], 300, 130, fill=k, width=15)
        d.text((ox + 24, 44), "MACKEREL", font=font("Futura.ttc", 27), fill=(40, 62, 78)); d.text((ox + 25, 78), "in jelly", font=font("Futura.ttc", 21), fill=(90, 84, 78))
        d.text((ox + 650, 104), "CAPTAIN’S", font=font("Futura.ttc", 46), fill=(232, 222, 196), anchor="mm"); d.text((ox + 650, 160), "TABLE", font=font("Futura.ttc", 62), fill=(232, 222, 196), anchor="mm"); d.text((ox + 650, 214), "FOR CATS", font=font("Futura.ttc", 26), fill=(222, 170, 92), anchor="mm")
    lay("catfood", aged(im, 0.05, 40), 0, 0)
    # The blue tin: a lid with a swallow over waves, a band of stars round the side
    K = 900
    im = Image.new("RGB", (K, K), (34, 88, 158))
    d = ImageDraw.Draw(im)
    gold = (204, 172, 104)
    for q, t in ((14, 6), (34, 2), (150, 3)):
        d.ellipse([q, q, K - q, K - q], outline=gold, width=t)
    for k in range(48):
        a = np.radians(k * 7.5)
        cx, cy = K / 2 + (K / 2 - 92) * np.cos(a), K / 2 + (K / 2 - 92) * np.sin(a)
        rr = 13 if k % 2 else 26
        d.polygon([(cx + rr * np.cos(b) * (1 if i % 2 == 0 else 0.36), cy + rr * np.sin(b) * (1 if i % 2 == 0 else 0.36)) for i, b in enumerate(np.linspace(a, a + 2 * np.pi, 9)[:-1])], fill=gold if k % 2 else (226, 218, 196))
    d.text((K / 2, 262), "FINE BUTTER", font=font("Futura.ttc", 54), fill=(232, 222, 196), anchor="mm"); d.text((K / 2, 334), "BISCUITS", font=font("Futura.ttc", 82), fill=(232, 222, 196), anchor="mm")
    for r_ in range(4):                                   # rows of waves, no bird: that would be telling
        for k in range(-1, 9):
            x0 = 230 + k * 62 + (31 if r_ % 2 else 0)
            if (x0 + 31 - K / 2) ** 2 + (450 + r_ * 44 - K / 2) ** 2 < 262 ** 2:
                d.arc([x0, 430 + r_ * 44, x0 + 62, 492 + r_ * 44], 180, 360, fill=(120, 160, 196), width=8)
    a = np.asarray(aged(im, 0.05, 40), np.float32)
    m = np.clip((noise(K, K, 5, False) - 2.2) / 0.3, 0, 1)[..., None]                       # chips down to the metal
    y, x = np.mgrid[0:K, 0:K]
    edge = np.clip((np.hypot(x - K / 2, y - K / 2) / (K / 2) - 0.93) / 0.06, 0, 1) * np.clip(noise(K, K, 8, False) - 1.0, 0, 1)
    m = np.maximum(m, edge[..., None])
    lay("bluelid", Image.fromarray(np.clip(a * (1 - m) + np.array([120, 106, 92]) * m, 0, 255).astype(np.uint8)), 0, 330)
    w, h = 2048, 150
    im = Image.new("RGB", (w, h), (34, 88, 158))
    d = ImageDraw.Draw(im)
    d.line([0, 12, w, 12], fill=gold, width=4); d.line([0, h - 12, w, h - 12], fill=gold, width=4)
    for k in range(32):
        d.text((32 + k * 64, h / 2), "✶" if False else "•", font=font("Futura.ttc", 44), fill=gold, anchor="mm")
    for k in range(4):
        d.rectangle([k * 512 + 96, 30, k * 512 + 416, h - 30], fill=(34, 88, 158)); d.text((k * 512 + 256, h / 2), "FINE BUTTER BISCUITS", font=font("Futura.ttc", 28), fill=(232, 222, 196), anchor="mm")
    lay("blueside", aged(im, 0.06, 20), 0, 1250)
    # The other tin: oblong, cream and oxblood, much older, bought for a Christmas nobody remembers
    w, h = 1080, 740
    im = Image.new("RGB", (w, h), (204, 182, 138))
    d = ImageDraw.Draw(im)
    ox = (112, 26, 22)
    d.rectangle([0, 0, w, h], outline=ox, width=52); d.rectangle([66, 66, w - 66, h - 66], outline=ox, width=5)
    for cx, cy in ((66, 66), (w - 66, 66), (66, h - 66), (w - 66, h - 66)):
        d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=ox); d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], outline=(204, 182, 138), width=4)
    d.text((w / 2, 150), "ASSORTED", font=font("Didot.ttc", 72), fill=ox, anchor="mm"); d.text((w / 2, h - 150), "FOR THE HOLIDAYS", font=font("Didot.ttc", 40), fill=ox, anchor="mm")
    for k in range(9):                                    # holly
        x0 = 200 + k * 85
        d.ellipse([x0 - 24, h - 236, x0 + 24, h - 214], fill=(52, 78, 48)); d.ellipse([x0 - 8, h - 232, x0 + 8, h - 216], fill=ox)
    lay("nightlid", aged(im, 0.08, 24), 940, 330)
    im = Image.new("RGB", (2048, 170), (112, 26, 22))
    d = ImageDraw.Draw(im)
    d.line([0, 14, 2048, 14], fill=(204, 182, 138), width=4); d.line([0, 156, 2048, 156], fill=(204, 182, 138), width=4)
    for k in range(24):
        x0 = k * 85.3 + 42
        d.polygon([(x0 - 30, 85), (x0, 40), (x0 + 30, 85), (x0, 130)], outline=(204, 182, 138), width=4); d.ellipse([x0 - 8, 77, x0 + 8, 93], fill=(204, 182, 138))
    lay("nightside", aged(im, 0.09, 16), 0, 1420)
    # Tea, and film-can labels
    im = Image.new("RGB", (900, 330), (54, 76, 58))
    d = ImageDraw.Draw(im)
    for q in (0, 450):
        d.rectangle([q + 90, 60, q + 360, 270], fill=(222, 208, 170)); d.text((q + 225, 135), "TEA", font=font("Didot.ttc", 90), fill=(54, 60, 50), anchor="mm"); d.text((q + 225, 218), "LOOSE LEAF", font=font("Futura.ttc", 26), fill=(120, 60, 40), anchor="mm")
    lay("tea", aged(im, 0.06, 20), 0, 1610)
    names = ["HARBOR AT DAWN", "TRAILERS ’98", "OLIVE, SLEEPING", "RAIN / WINDOWS", "FERRY  REEL 2", "SCRAPS. KEEP.", "LEADER, BLACK", "THE LONG GRASS"]
    im = Image.new("RGB", (1100, 330), (226, 218, 196))
    for k, t in enumerate(names):
        c = Image.new("RGB", (275, 165), (232, 224, 204) if k % 3 else (222, 204, 160))
        dd = ImageDraw.Draw(c)
        dd.rectangle([6, 6, 269, 159], outline=(150, 60, 46), width=3)
        parts = t.split("  ") if "  " in t else [t]
        words = t.split(" ")
        half = (len(words) + 1) // 2
        hand(c, " ".join(words[:half]) + "\n" + " ".join(words[half:]), 24, 34, 42, (40, 36, 60), gap=0.92)
        im.paste(c, ((k % 4) * 275, (k // 4) * 165))
    lay("cans", aged(im, 0.05, 20), 930, 1610)
    sheet.save(ART / "kitchen_tins.png")
    import json
    (ART / "kitchen_tins.json").write_text(json.dumps(at, indent=1))


def tape():
    """The strip of masking tape on the cat-food tin. Nobody reads this until the last chapter."""
    W, H = 1330, 380
    im = Image.new("RGB", (W, H), (216, 192, 138))
    a = np.asarray(im, np.float32)
    crepe = noise(H, W, (14, 1.6), False)
    a = a * (1 + 0.035 * crepe + 0.03 * noise(H, W, 40, False))[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    hand(im, "If you want to talk to him,\nI’ll be right beside you.\nPromise.", 60, 26, 98, (28, 26, 40), 1.1)
    im.filter(ImageFilter.GaussianBlur(0.7)).save(ART / "kitchen_tape.png")


def lid():
    """Written straight on the lid of the night-shift tin."""
    im = Image.new("RGB", (1200, 420), (222, 206, 168))
    a = np.asarray(im, np.float32) * (1 + 0.04 * noise(420, 1200, 30, False) + 0.015 * noise(420, 1200, 1, False))[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    hand(im, "For Jules.\nWatch all the way to\nthe end this time.", 60, 34, 100, (30, 28, 46), 1.1)
    im.save(ART / "kitchen_lid.png")


def eye():
    """A cat's eye, straight on. The middle of the picture is the front of the ball."""
    N = 512
    y, x = np.mgrid[0:N, 0:N] / N * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    fib = gaussian_filter(rng.normal(size=(720, 64)), (1.2, 14), mode="wrap")
    fib /= fib.std()
    f = fib[((a + np.pi) / (2 * np.pi) * 719).astype(int), np.clip(r / 0.9 * 63, 0, 63).astype(int)]
    amber, gold, green = np.array([0.80, 0.46, 0.07]), np.array([0.86, 0.66, 0.16]), np.array([0.50, 0.52, 0.12])
    t, u = np.clip((r - 0.2) / 0.6, 0, 1)[..., None], np.clip((r - 0.55) / 0.3, 0, 1)[..., None] * 0.5
    c = (green * (1 - t) + gold * t) * (1 - u) + amber * u
    c *= (0.78 + 0.16 * f)[..., None]
    c *= (1 - np.clip((r - 0.76) / 0.10, 0, 1) ** 1.5 * 0.93)[..., None]
    c = c * np.clip(((np.abs(x) / 0.33) ** 1.8 + (np.abs(y) / 0.62) ** 2.1 - 0.94) / 0.12, 0, 1)[..., None] + 0.004
    c[r > 0.88] = [0.03, 0.018, 0.015]
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - 0.055)
    Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)).save(ART / "kitchen_eye.png")


def phone():
    """The lock screen, only for our own pictures: the game paints the real one."""
    w, h = 720, 1560
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    t = (y / h)[..., None]
    a = np.array([16, 26, 58], np.float32) * (1 - t) + np.array([92, 88, 118], np.float32) * t
    a += 26 * np.exp(-(((x - 420) / 300) ** 2 + ((y - 1050) / 220) ** 2))[..., None] * np.array([1.0, 0.75, 0.5])
    a += noise(h, w, 80, False)[..., None] * 5
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.text((w / 2, 210), "Friday, October 2", font=font("HelveticaNeue.ttc", 40), fill=(226, 230, 244), anchor="mm")
    d.text((w / 2, 350), "11:08", font=font("HelveticaNeue.ttc", 210, 7), fill=(240, 243, 252), anchor="mm")
    d.rounded_rectangle([34, 640, w - 34, 830], 34, fill=(206, 210, 226))
    d.rounded_rectangle([60, 672, 118, 730], 14, fill=(66, 150, 92))
    d.text((140, 701), "MESSAGES", font=font("HelveticaNeue.ttc", 28), fill=(84, 88, 104), anchor="lm"); d.text((w - 62, 701), "now", font=font("HelveticaNeue.ttc", 28), fill=(84, 88, 104), anchor="rm")
    d.text((62, 778), "Mom", font=font("HelveticaNeue.ttc", 44, 1), fill=(20, 22, 30), anchor="lm")
    d.rounded_rectangle([w / 2 - 120, h - 34, w / 2 + 120, h - 24], 5, fill=(225, 228, 240))
    im.save(ART / "kitchen_phone.png")


def hall():
    """The reeded glass in the hall door: a lamp, a rail and a dark stair, each smeared into ribs."""
    w, h, n = 1104, 1480, 46
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = x / w, y / h
    rib = (u * n) % 1.0
    look = (np.floor(u * n) + 0.5) / n + (rib - 0.5) * 0.42                # each rib is its own small lens
    g = lambda a, b, c, d: np.exp(-(((look - a) / b) ** 2 + ((v - c) / d) ** 2))  # noqa: E731
    lum = 0.050 + 0.95 * g(0.36, 0.085, 0.20, 0.085) + 0.26 * g(0.38, 0.30, 0.26, 0.30) + 0.05 * np.clip(1 - v, 0, 1)
    lum *= 1 - 0.55 / (1 + np.exp(-(v - 0.64) * 60))                         # dado and stair below
    lum *= 1 - 0.75 / (1 + np.exp((0.80 - look) * 40))                       # the turn of the wall
    lum *= 0.62 + 0.38 * np.sin(np.pi * rib) ** 0.7
    lum *= 1 + 0.05 * noise(h, w, 2.2, False)
    c = np.dstack([lum * 1.0, lum * 0.56 + 0.05 * lum ** 2, lum * 0.24 + 0.05 * lum ** 2])
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - 0.055)
    Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)).save(ART / "kitchen_hall.png")


def poster():
    """A framed one-sheet for a film that never was: a boat, a moon, a lit window."""
    w, h = 1120, 1600
    K = 2
    im = Image.new("RGB", (w * K, h * K), (222, 204, 164))
    d = ImageDraw.Draw(im)
    s = lambda *q: [v * K for v in q]  # noqa: E731
    d.rectangle(s(56, 56, w - 56, 1180), fill=(24, 58, 70))
    d.ellipse(s(610, 150, 930, 470), fill=(226, 152, 62))
    for k in range(9):
        y = 720 + k * 52
        r = random.Random(k)
        pts = [(56, y)] + [(56 + i * 28, y + 13 * np.sin(i * 0.55 + k * 1.7) + r.uniform(-2, 2)) for i in range(1, 36)] + [(w - 56, y), (w - 56, 1180), (56, 1180)]
        c = (18 + k * 3, 50 - k * 3, 62 - k * 4)
        d.polygon([(a * K, b * K) for a, b in pts], fill=c)
        for i in range(7 - k // 2):
            x = 770 + r.uniform(-130, 130) * (0.4 + k * 0.09)
            q = r.uniform(24, 80)
            d.line(s(x - q, y + 24, x + q, y + 24), fill=(226, 152, 62), width=7 * K)
    d.polygon([(a * K, b * K) for a, b in ((250, 742), (610, 742), (560, 826), (300, 826))], fill=(136, 38, 28))
    d.polygon([(a * K, b * K) for a, b in ((418, 726), (418, 330), (238, 700))], fill=(228, 212, 176))
    d.polygon([(a * K, b * K) for a, b in ((436, 726), (436, 392), (570, 700))], fill=(206, 184, 142))
    d.line(s(427, 300, 427, 744), fill=(40, 24, 18), width=11 * K)
    d.text((w * K / 2, 1290 * K), "THE LATE BOAT", font=font("Futura.ttc", 122 * K, 4), fill=(136, 38, 28), anchor="mm")
    d.text((w * K / 2, 1402 * K), "THE LAST SAILING IS AT ELEVEN", font=font("Futura.ttc", 36 * K), fill=(36, 44, 48), anchor="mm")
    d.line(s(96, 1458, w - 96, 1458), fill=(36, 44, 48), width=3 * K)
    d.text((w * K / 2, 1506 * K), "A MERIDIAN PICTURE   IN COLOR", font=font("Futura.ttc", 28 * K), fill=(36, 44, 48), anchor="mm")
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    a *= (1 + 0.05 * noise(h, w, 3, False)[..., None] + 0.05 * noise(h, w, 120, False)[..., None])
    a = np.clip(a, 0, 255)
    for q in (w // 2, ):                                       # it was folded once
        a[:, q - 2:q + 2] = a[:, q - 2:q + 2] * 0.8 + 45
    for q in (h // 4, h // 2, 3 * h // 4):
        a[q - 2:q + 2] = a[q - 2:q + 2] * 0.8 + 45
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ART / "kitchen_poster.png")


def film():
    """One frame of home movie, for our own pictures only: a cake, candles, a window. Nobody in it."""
    w, h = 1200, 900
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.zeros((h, w, 3), np.float32)
    a[:] = (0.20, 0.10, 0.045)
    a += np.exp(-(((x - 600) / 430) ** 2 + ((y - 420) / 300) ** 2))[..., None] * np.array([0.55, 0.30, 0.11])
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([800, 110, 1050, 400], fill=(150, 142, 118)); d.rectangle([918, 110, 930, 400], fill=(70, 40, 22)); d.rectangle([800, 250, 1050, 260], fill=(70, 40, 22))
    for k in range(12):                                        # a paper chain
        cx = 60 + k * 100
        cy = 90 + 60 * np.sin(np.pi * k / 11)
        d.ellipse([cx - 34, cy - 24, cx + 34, cy + 24], outline=((190, 70, 40), (210, 170, 70), (90, 110, 80))[k % 3], width=11)
    d.polygon([(0, 690), (w, 650), (w, h), (0, h)], fill=(168, 128, 82))
    d.ellipse([300, 640, 900, 800], fill=(196, 178, 140))
    d.rectangle([370, 540, 830, 710], fill=(206, 164, 112)); d.ellipse([370, 650, 830, 765], fill=(206, 164, 112)); d.ellipse([370, 485, 830, 600], fill=(236, 210, 166))
    r = random.Random(4)
    for k in range(5):
        t = np.pi * 2 * k / 5 + 0.2
        cx, cy = 600 + 175 * np.cos(t), 540 + 34 * np.sin(t)
        d.rectangle([cx - 6, cy - 84, cx + 6, cy], fill=((200, 90, 60), (226, 200, 130), (120, 140, 110))[k % 3])
    im = im.filter(ImageFilter.GaussianBlur(4))
    a = np.asarray(im).astype(np.float32) / 255
    for k in range(5):
        t = np.pi * 2 * k / 5 + 0.2
        cx, cy = 600 + 175 * np.cos(t), 540 + 34 * np.sin(t) - 104
        a += np.exp(-(((x - cx) / 9) ** 2 + ((y - cy) / 19) ** 2))[..., None] * np.array([1.0, 0.85, 0.5])
        a += np.exp(-(((x - cx) / 90) ** 2 + ((y - cy) / 100) ** 2))[..., None] * np.array([0.10, 0.055, 0.018])
    edge = np.clip(np.minimum(np.minimum(x, w - x) / 26, np.minimum(y, h - y) / 26), 0, 1)
    vig = np.exp(-(((x - w / 2) / 700) ** 2 + ((y - h / 2) / 560) ** 2))
    a *= (edge * vig * (1 + 0.10 * noise(h, w, 1.2, False)))[..., None]
    for k in range(3):
        a[:, r.randrange(100, 1100)] *= 1.35
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(ART / "kitchen_film.png")


ALL = [tile, counter, knit, harbour, papers, tins, tape, lid, eye, phone, hall, poster, film]
if __name__ == "__main__":
    for f in ALL:
        if len(sys.argv) == 1 or f.__name__ in sys.argv[1:]:
            rng = np.random.default_rng(1108)
            f()
            print("made", f.__name__, flush=True)
