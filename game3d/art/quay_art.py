"""Pictures and the water surface for the quay: python3 art/quay_art.py [name...]. Writes art/quay_*.png and art/quay_water/"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

ART = Path(__file__).resolve().parent
F = "/System/Library/Fonts/Supplemental/"
rng = np.random.default_rng(1108)


def font(name, size, index=0):
    for p in (F + name, "/System/Library/Fonts/" + name):
        if Path(p).exists():
            return ImageFont.truetype(p, size, index=index)
    raise SystemExit("no font " + name)


FUT = lambda s, i=2: font("Futura.ttc", s, i)
TYPE = lambda s, i=0: font("AmericanTypewriter.ttc", s, i and 2)
HAND = lambda s: font("Bradley Hand Bold.ttf", s)
SERIF = lambda s, i=0: font("Baskerville.ttc", s, i)


def noise(h, w, s):
    a = gaussian_filter(rng.normal(size=(h, w)), s, mode="wrap")
    return ((a - a.mean()) / a.std()).astype(np.float32)


def soft(h, w, s):
    """Broad noise, made small and blown up."""
    k = max(1, int(s / 4))
    a = noise(h // k + 2, w // k + 2, s / k)
    return np.asarray(Image.fromarray(a).resize((w, h), Image.BICUBIC))


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def water():
    """Harbour water, 14 m square, repeating: wind ripples over a slack swell, from a directional spectrum."""
    N, T = 2048, 14.0
    k = np.fft.fftfreq(N, T / N) * 2 * np.pi
    kx, ky = np.meshgrid(k, k)
    q = np.hypot(kx, ky) + 1e-6
    wind = np.array([0.45, 0.89])
    along = (kx * wind[0] + ky * wind[1]) / q
    spread = 0.30 + 0.70 * np.abs(along) ** 3
    amp = np.exp(-(3.2 / q) ** 2) * q ** -2.05 * np.exp(-(q / 60) ** 2) * np.sqrt(spread)
    h = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * amp).real
    # cat's-paws: the wind touches some patches and leaves others slack
    paws = 0.45 + 0.75 * step(noise(N, N, 150), -0.9, 1.1)
    fine = np.fft.ifft2(np.fft.fft2(h) * (q > 9)).real
    h = (h - fine) + fine * paws * 1.35
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)), (np.roll(h, -1, 0) - np.roll(h, 1, 0))
    g = 0.105 / math.sqrt(float((dx ** 2 + dy ** 2).mean()) / 2)
    n = np.dstack([-dx * g, dy * g, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    d = ART / "quay_water"
    d.mkdir(exist_ok=True)
    Image.fromarray((n * 127.5 + 128).clip(0, 255).astype(np.uint8)).save(d / "normal.jpg", quality=96, subsampling=0)
    r = np.clip(0.30 + 0.25 * paws + 0.05 * noise(N, N, 5), 0, 1)
    Image.fromarray((np.repeat(r[..., None], 3, 2) * 255).astype(np.uint8)).save(d / "rough.jpg", quality=92)


def print_on(w, h, paper, draw, ink_wear=0.35, creases=2, damp=0.5):
    """Ink on paper that has been out in the weather. draw(d) paints on a white sheet of w x h."""
    im = Image.new("RGB", (w, h), (255, 255, 255))
    draw(ImageDraw.Draw(im), im)
    a = np.asarray(im, np.float32) / 255
    wear = step(noise(h, w, 1.4) + soft(h, w, 30), 1.1, 3.2)[..., None] * ink_wear
    a = a * (1 - wear) + wear
    a = a * np.array(paper) * (1 + 0.018 * noise(h, w, 1.2) + 0.03 * soft(h, w, 40))[..., None]
    for _ in range(creases):
        x0, y0, t = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, math.pi)
        y, x = np.mgrid[0:h, 0:w]
        s = (x - x0) * math.sin(t) - (y - y0) * math.cos(t) + 5 * soft(h, w, 60)
        a *= (1 - 0.14 * np.exp(-(s / 1.4) ** 2) + 0.05 * np.exp(-((s - 3) / 2.5) ** 2))[..., None]
    wet = step(soft(h, w, 70) + np.linspace(-0.6, 1.4, h)[:, None], 0.5, 1.6)[..., None] * damp
    a *= 1 - wet * np.array([0.30, 0.33, 0.38])
    rim = np.minimum(np.minimum(np.arange(w)[None, :], w - 1 - np.arange(w)[None, :]), np.minimum(np.arange(h)[:, None], h - 1 - np.arange(h)[:, None]))
    a *= (0.80 + 0.20 * step(rim + 5 * noise(h, w, 9), 0, 24))[..., None]
    return Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8))


def middle(d, x, y, s, f, fill, spacing=0):
    if not spacing:
        d.text((x, y), s, font=f, fill=fill, anchor="mm")
        return
    w = sum(d.textlength(c, font=f) + spacing for c in s) - spacing
    x -= w / 2
    for c in s:
        d.text((x, y), c, font=f, fill=fill, anchor="lm")
        x += d.textlength(c, font=f) + spacing


RED, NAVY, INK, CREAM = (176, 30, 32), (26, 36, 60), (34, 30, 28), (238, 226, 200)


def bill(d, im):
    """The Marlow's own bill for its last night."""
    w, h = im.size
    d.rectangle([0, 0, w, h], fill=CREAM)
    cx, cy = w / 2, h * 0.375
    for k in range(17):
        a0, a1 = math.pi + math.pi * (k + 0.06) / 17, math.pi + math.pi * (k + 0.56) / 17
        r = w * 0.9
        d.polygon([(cx + 60 * math.cos(a0), cy + 60 * math.sin(a0)), (cx + r * math.cos(a0), cy + r * math.sin(a0)), (cx + r * math.cos(a1), cy + r * math.sin(a1)), (cx + 60 * math.cos(a1), cy + 60 * math.sin(a1))], fill=RED)
    d.rectangle([0, cy, w, h], fill=CREAM)
    r = 74
    d.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=NAVY)
    for a in (-150, -90, -30):
        x, y = cx + 44 * math.cos(math.radians(a)), cy + 44 * math.sin(math.radians(a))
        d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=CREAM)
    d.rectangle([36, cy + 10, w - 36, cy + 18], fill=NAVY)
    middle(d, cx, h * 0.445, "THE MARLOW", FUT(86), NAVY, 5)
    middle(d, cx, h * 0.515, "ON THE HARBOR SINCE 1926", FUT(27, 0), NAVY, 5)
    d.rectangle([36, h * 0.553, w - 36, h * 0.695], fill=RED)
    middle(d, cx, h * 0.590, "THE LAST", FUT(68), CREAM, 7)
    middle(d, cx, h * 0.655, "SHOWING", FUT(76), CREAM, 7)
    middle(d, cx, h * 0.735, "FRIDAY, OCTOBER 2", FUT(44), NAVY, 3)
    middle(d, cx, h * 0.783, "Doors 7:00    Feature 7:45", FUT(33, 0), INK, 1)
    middle(d, cx, h * 0.826, "One night only. Then we turn the lights off.", FUT(25, 0), INK, 0)
    d.line([80, h * 0.862, w - 80, h * 0.862], fill=NAVY, width=3)
    middle(d, cx, h * 0.892, "Bring your old ticket stubs", FUT(27, 0), NAVY, 1)
    middle(d, cx, h * 0.922, "EVERY SEAT $5", FUT(31), RED, 3)


def ferry(d, im):
    w, h = im.size
    d.rectangle([0, 0, w, 100], fill=NAVY)
    middle(d, w / 2, 52, "HARBOR FERRY", FUT(47), (240, 236, 224), 4)
    middle(d, w / 2, 132, "FALL TIMETABLE   MON TO SAT", FUT(23, 0), INK, 1)
    rows = [("6:10", "6:35"), ("7:20", "7:45"), ("8:30", "8:55"), ("11:00", "11:25"), ("1:30", "1:55"), ("4:00", "4:25"), ("5:10", "5:35"), ("6:20", "6:45"), ("8:00", "8:25"), ("9:40", "LAST BOAT")]
    d.text((70, 164), "LEAVES TOWN", font=FUT(21), fill=NAVY)
    d.text((290, 164), "LEAVES POINT", font=FUT(21), fill=NAVY)
    for i, (a, b) in enumerate(rows):
        y = 200 + i * 38
        if i % 2 == 0:
            d.rectangle([40, y - 2, w - 40, y + 34], fill=(226, 230, 232))
        d.text((80, y), a, font=TYPE(27, 1), fill=INK)
        d.text((300, y), b, font=TYPE(27, 1) if i < 9 else FUT(24), fill=RED if i == 9 else INK)
    middle(d, w / 2, 612, "Not in fog. Not in a gale. Ask Walt.", TYPE(20), INK)


def tides(d, im):
    w, h = im.size
    middle(d, w / 2, 44, "TIDES THIS WEEK", FUT(33), INK, 2)
    d.line([30, 70, w - 30, 70], fill=INK, width=3)
    for i, (day, a, b) in enumerate((("WED 30", "8:52", "9:14"), ("THU  1", "9:31", "9:55"), ("FRI  2", "10:12", "10:38"), ("SAT  3", "10:55", "11:24"), ("SUN  4", "11:41", "- -"))):
        y = 90 + i * 40
        d.text((34, y), day, font=TYPE(25, 1), fill=INK)
        d.text((190, y), a, font=TYPE(25), fill=INK)
        d.text((310, y), b, font=TYPE(25), fill=INK)
    middle(d, w / 2, 308, "high water, a.m. and p.m.", TYPE(18), INK)


def loaf(d, im):
    w, h = im.size
    for i, (s, z) in enumerate((("BAKERY SHUTS", 50), ("AT 4 ON FRIDAY", 50), ("we are all going", 42), ("to the pictures", 42), ("bread again Sat. 7 am", 34))):
        middle(d, w / 2 + rng.uniform(-6, 6), 52 + i * 62, s, HAND(z), (28, 44, 96))


def glove(d, im):
    w, h = im.size
    middle(d, w / 2, 42, "FOUND", TYPE(44, 1), INK)
    middle(d, w / 2, 98, "one grey mitten, left,", TYPE(23), INK)
    middle(d, w / 2, 130, "by the ferry slip.", TYPE(23), INK)
    middle(d, w / 2, 176, "Ask at the ice house.", TYPE(23), INK)


def moor(d, im):
    w, h = im.size
    d.rectangle([10, 10, w - 10, h - 10], outline=RED, width=7)
    middle(d, w / 2, 58, "HARBORMASTER", FUT(33), RED, 3)
    middle(d, w / 2, 112, "NO MOORING AT THE SLIP", FUT(27), INK, 1)
    middle(d, w / 2, 148, "NIGHT OR DAY", FUT(27), INK, 1)
    middle(d, w / 2, 198, "Railings are old. Please don't lean.", FUT(20, 0), INK)


def choir(d, im):
    w, h = im.size
    d.rectangle([0, 0, w, h], fill=(236, 206, 120))
    middle(d, w / 2, 50, "TOWN CHOIR", SERIF(52, 1 if False else 0), INK)
    middle(d, w / 2, 104, "needs basses", SERIF(36), INK)
    middle(d, w / 2, 148, "any basses at all", SERIF(28), INK)
    for k in range(9):
        x = k * w / 9
        d.line([x, h - 96, x, h], fill=(90, 80, 60), width=2)
        if k not in (2, 5):
            t = Image.new("L", (90, 26), 0)
            ImageDraw.Draw(t).text((4, 2), "choir Tues", font=TYPE(15), fill=255)
            t = t.rotate(90, expand=True)
            im.paste(INK, (int(x + 12), h - 94), t)
        else:
            d.rectangle([x + 2, h - 95, x + w / 9 - 2, h], fill=(255, 255, 255))


def board():
    """The town noticeboard behind its glass: 1.40 x 1.02 m, green baize."""
    W, H = 2048, 1492
    base = np.array([0.105, 0.165, 0.125]) * (1 + 0.10 * noise(H, W, 1.1) + 0.12 * soft(H, W, 60) + 0.05 * soft(H, W, 14))[..., None]
    fade = np.linspace(1.12, 0.86, H)[:, None, None]
    im = Image.fromarray(((base * fade).clip(0, 1) * 255).astype(np.uint8))

    def pin(paper, x, y, turn, pins=((0.5, 0.04),)):
        nonlocal im
        p = paper.convert("RGBA").rotate(turn, expand=True, resample=Image.BICUBIC)
        s = Image.new("L", im.size, 0)
        s.paste(p.split()[3].point(lambda v: int(v * 0.62)), (int(x + 9), int(y + 13)))
        im = Image.composite(Image.new("RGB", im.size, (8, 12, 10)), im, s.filter(ImageFilter.GaussianBlur(9)))
        im.paste(p, (int(x), int(y)), p)
        d = ImageDraw.Draw(im)
        for u, v in pins:
            X, Y = x + p.width * u, y + p.height * v
            d.ellipse([X - 4, Y - 1, X + 13, Y + 16], fill=(20, 18, 16))
            d.ellipse([X - 9, Y - 9, X + 9, Y + 9], fill=(172, 128, 58))
            d.ellipse([X - 5, Y - 6, X + 2, Y + 1], fill=(244, 214, 150))

    four = ((0.05, 0.035), (0.95, 0.035), (0.05, 0.965), (0.95, 0.965))
    pin(print_on(760, 1180, (0.96, 0.94, 0.88), bill, 0.30, 3, 0.35), 640, 150, 0.7, four)
    pin(print_on(520, 640, (0.93, 0.93, 0.90), ferry, 0.2, 1, 0.4), 78, 110, -1.1, ((0.05, 0.03), (0.95, 0.03)))
    pin(print_on(440, 340, (0.90, 0.88, 0.78), tides, 0.15, 1, 0.5), 110, 800, 1.6)
    pin(print_on(470, 370, (0.95, 0.93, 0.86), loaf, 0.05, 2, 0.45), 1490, 120, 2.2, ((0.5, 0.05),))
    pin(print_on(470, 240, (0.97, 0.96, 0.93), moor, 0.2, 1, 0.5), 1500, 540, -0.9, ((0.04, 0.08), (0.96, 0.08)))
    pin(print_on(400, 220, (0.86, 0.90, 0.92), glove, 0.1, 1, 0.6), 1560, 1150, 2.6)
    pin(print_on(420, 300, (0.95, 0.90, 0.72), choir, 0.1, 1, 0.3), 1490, 818, -2.4)
    pin(print_on(420, 210, (0.80, 0.72, 0.60), lambda d, i: middle(d, 210, 100, "ROOM TO LET", TYPE(40, 1), (120, 110, 95)), 0.9, 2, 0.8), 130, 1180, -3.0)
    a = np.asarray(im, np.float32) / 255
    y, x = np.mgrid[0:H, 0:W]
    e = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    a *= (0.55 + 0.45 * step(e, 0, 110))[..., None]                 # the frame's own shade
    Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).save(ART / "quay_board.png")


def aged(im, chips=0.5, dirt=0.4, seed=0):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    h, w = a.shape[:2]
    run = gaussian_filter(rng.normal(size=(h, w)), (60, 2.5), mode="wrap")
    a *= (1 - dirt * 0.6 * step(run / run.std(), 0.2, 2.4))[..., None]
    a *= (1 + 0.05 * soft(h, w, 50) + 0.03 * noise(h, w, 1.3))[..., None]
    c = step(noise(h, w, 2.2) + 0.9 * soft(h, w, 26), 3.1 - chips, 3.3 - chips)[..., None] * (chips > 0)
    return Image.fromarray(((a * (1 - c) + c * np.array([0.10, 0.085, 0.07])).clip(0, 1) * 255).astype(np.uint8))


def signs():
    """One picture for every painted board. Rows from the top, 2048 across: see SIGNS in rooms/quay.py."""
    W, H = 2048, 1536
    im = Image.new("RGB", (W, H), (0, 0, 0))

    def gilt(size, text, f, ground, spacing, line=True, at=0.5):
        w, h = size
        b = Image.new("RGB", size, ground)
        m = Image.new("L", size, 0)
        d = ImageDraw.Draw(m)
        middle(d, w / 2, h * at, text, f, 255, spacing)
        shade = ImageChops.offset(m, 5, 5)
        b.paste((8, 8, 8), (0, 0), shade)
        g = (0.72 + 0.10 * soft(h, w, 24) + 0.05 * noise(h, w, 1.5))[..., None] * np.array([1.0, 0.76, 0.36])
        b.paste(Image.fromarray((g.clip(0, 1) * 255).astype(np.uint8)), (0, 0), m)
        if line:
            ImageDraw.Draw(b).rectangle([14, 14, w - 15, h - 15], outline=(168, 128, 62), width=4)
        return b
    # row 0: the bakery's fascia, 4.10 x 0.44 m
    im.paste(aged(gilt((2048, 220), "BAKERY", FUT(150, 2), (20, 38, 32), 58), 0.35), (0, 0))
    # row 1: ferry board 1.7 x 0.36; ice house sign, long, painted on brick (cut from its own ground)
    f = Image.new("RGB", (944, 200), (228, 222, 204))
    d = ImageDraw.Draw(f)
    d.rectangle([0, 0, 943, 199], outline=NAVY, width=14)
    middle(d, 472, 102, "FERRY", FUT(140), NAVY, 26)
    im.paste(aged(f, 0.7, 0.6), (0, 240))
    b = Image.new("RGB", (1064, 200), (18, 20, 24))
    middle(ImageDraw.Draw(b), 532, 102, "ICE AND COLD STORAGE", FUT(66), (176, 168, 146), 4)
    im.paste(aged(b, 0.8, 0.8), (984, 240))
    # row 2: boat's name, twice as sharp as it needs to be; port of the harbour; lifebuoy board; street name
    b = Image.new("RGB", (900, 150), (16, 44, 38))
    middle(ImageDraw.Draw(b), 450, 76, "PATIENCE", SERIF(112), (232, 224, 200), 16)
    im.paste(aged(b, 0.4, 0.4), (0, 460))
    b = Image.new("RGB", (560, 150), (20, 52, 92))
    d = ImageDraw.Draw(b)
    d.rectangle([8, 8, 551, 141], outline=(230, 230, 224), width=5)
    middle(d, 280, 76, "HARBOR ST", FUT(70), (236, 236, 230), 6)
    im.paste(aged(b, 0.3, 0.5), (920, 460))
    b = Image.new("RGB", (548, 150), (236, 232, 220))
    middle(ImageDraw.Draw(b), 274, 50, "FOR LIFE SAVING", FUT(44), RED, 3)
    middle(ImageDraw.Draw(b), 274, 104, "PUT IT BACK", FUT(40), NAVY, 3)
    im.paste(aged(b, 0.6, 0.6), (1500, 460))
    # row 3: door cards and small plates
    b = Image.new("RGB", (400, 270), (240, 234, 218))
    d = ImageDraw.Draw(b)
    d.rectangle([12, 12, 387, 257], outline=RED, width=6)
    middle(d, 200, 104, "CLOSED", FUT(76), RED, 6)
    middle(d, 200, 190, "bread again at 7", HAND(42), (28, 44, 96))
    im.paste(aged(b, 0.0, 0.2), (0, 630))
    b = Image.new("RGB", (400, 150), (236, 226, 200))
    d = ImageDraw.Draw(b)
    middle(d, 200, 52, "VALE", TYPE(58, 1), INK)
    middle(d, 200, 110, "top floor, ring twice", HAND(34), (28, 44, 96))
    im.paste(aged(b, 0.0, 0.5), (420, 630))
    b = Image.new("RGB", (700, 270), (18, 20, 20))
    middle(ImageDraw.Draw(b), 350, 90, "FRESH DAILY", FUT(70), (214, 184, 110), 5)
    middle(ImageDraw.Draw(b), 350, 185, "BREAD  ROLLS  CAKES", FUT(48, 0), (214, 184, 110), 3)
    im.paste(aged(b, 0.2, 0.2), (840, 630))
    b = Image.new("RGB", (460, 270), (226, 178, 40))
    d = ImageDraw.Draw(b)
    middle(d, 230, 90, "SLIPPERY", FUT(74), (16, 16, 16), 4)
    middle(d, 230, 184, "WHEN WET", FUT(66), (16, 16, 16), 4)
    im.paste(aged(b, 0.8, 0.7), (1560, 630))
    # row 4: the lifebuoy round its ring, unrolled: four red bands on white. 2048 x 128
    a = np.ones((128, 2048, 3), np.float32) * np.array([0.86, 0.83, 0.75])
    x = np.arange(2048)
    for k in range(4):
        q = (x > 180 + 512 * k) & (x < 332 + 512 * k)
        a[:, q] = np.array([0.72, 0.13, 0.07])
    im.paste(aged(Image.fromarray((a * 255).astype(np.uint8)), 0.5, 0.5), (0, 920))
    # row 5: wallpaper for the lit room upstairs, 2048 x 440
    y, x = np.mgrid[0:440, 0:2048].astype(np.float32)
    s = 0.5 + 0.5 * np.sin(x / 2048 * 2 * np.pi * 36)
    a = np.array([0.80, 0.62, 0.34]) * (0.86 + 0.14 * step(s, 0.35, 0.65))[..., None]
    for k in range(36):
        for j in range(5):
            cx, cy = (k + 0.5) * 2048 / 36, j * 98 + (49 if k % 2 else 0) + 20
            r = np.hypot(x - cx, (y - cy) * 0.8)
            a = a * (1 - 0.35 * np.exp(-((r - 11) / 4) ** 2))[..., None]
    im.paste(aged(Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)), 0.0, 0.3), (0, 1070))
    im.save(ART / "quay_signs.png")


def paint():
    """Outdoor gloss paint put on with a brush, many coats deep: fine strokes upright, a few hairs and pin blisters. 0.5 m a tile."""
    n = 1024
    q = np.random.default_rng(31)
    base = q.standard_normal((n, n))
    f = lambda sy, sx: (lambda a: a / a.std())(gaussian_filter(base if sx < 2 else q.standard_normal((n, n)), (sy, sx), mode="wrap"))
    h = 0.55 * f(70, 1.6) + 0.5 * f(110, 4.5) + 0.35 * f(16, 14) + 0.10 * f(1.2, 1.2)
    for _ in range(34):                    # blisters
        y, x, r = q.integers(0, n), q.integers(0, n), q.uniform(2.5, 6)
        yy, xx = np.ogrid[:n, :n]
        d = np.hypot((yy - y + n / 2) % n - n / 2, (xx - x + n / 2) % n - n / 2)
        h += 2.2 * np.exp(-(d / r) ** 2)
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    v = np.dstack((-gx * 0.42, gy * 0.42, np.ones((n, n))))
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    out = ART / "quay_paint"
    out.mkdir(exist_ok=True)
    Image.fromarray(((v * 0.5 + 0.5) * 255).round().astype(np.uint8)).save(out / "normal.jpg", quality=95)
    k = 0.42 + 0.10 * f(50, 2.5) + 0.12 * f(40, 40)
    Image.fromarray((k.clip(0, 1) * 255).astype(np.uint8)).save(out / "rough.jpg", quality=95)


if __name__ == "__main__":
    for n in sys.argv[1:] or ("water", "board", "signs", "paint"):
        globals()[n]()
        print(n)
