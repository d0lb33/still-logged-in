"""The second sheet of pictures for the Halden: python3 art/halden_more.py -> art/halden_more.png and .json
Dials lit from behind by a few small bulbs, a wireless scale without its pointer (the pointer is a part that slides), and the paper that gathers in a car. Everything is invented."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter as blur

HERE = Path(__file__).resolve().parent
old, book = Image.open(HERE / "halden_sheet.png").convert("RGBA"), json.loads((HERE / "halden_sheet.json").read_text())["at"]
N = 2048
sheet, at = Image.new("RGBA", (N, N), (0, 0, 0, 0)), {}
r = np.random.default_rng(85)
F = "/System/Library/Fonts/"
def font(k, s):
    for p in {"mono": ("Menlo.ttc", "Courier.ttc"), "sans": ("Supplemental/Arial Narrow.ttf", "Helvetica.ttc"), "bold": ("Supplemental/Arial Narrow Bold.ttf", "HelveticaNeue.ttc"), "hand": ("Supplemental/Bradley Hand Bold.ttf", "Noteworthy.ttc"), "serif": ("Supplemental/Georgia.ttf", "Times.ttc")}[k]:
        try: return ImageFont.truetype(F + p, s)
        except OSError: pass
    raise SystemExit("no font " + k)
def lin(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
def fbm(h, w, s, seed):
    q = np.random.default_rng(seed); a = sum(blur(q.normal(size=(h, w)), max(0.6, s / 2**i)) * s / 2**i * 0.6**i for i in range(5)); return (a - a.mean()) / a.std()


def lay(name, x, y, im):
    """Colour runs on a little past the edge, so nothing dark creeps in when it is seen from afar."""
    w, h = im.size; at[name] = [x, y, w, h]; m = 6
    big = Image.fromarray(np.pad(np.asarray(im.convert("RGBA")), ((m, m), (m, m), (0, 0)), "edge")); sheet.paste(big, (x - m, y - m))


def lit(name, x, y, bulbs, back=0.0, warm=(1.0, 0.70, 0.36), scale=1.0, level=1.0, fix=None):
    """An instrument by night: the bulbs behind it make it uneven, the light creeps out round the figures, and there is dust on the glass."""
    a, b, w, h = book[name]
    im = old.crop((a, b, a + w, b + h)).convert("RGB")
    if scale != 1: im = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
    c = lin(np.asarray(im).astype(float) / 255); h, w = c.shape[:2]
    if fix: c = fix(c)
    yy, xx = np.mgrid[0:h, 0:w]; u, v = xx / w, yy / h
    g = np.full((h, w), 0.30)
    for bx, by, s, k in bulbs: g += k * np.exp(-((u - bx) ** 2 + ((v - by) * h / w) ** 2) / s**2)
    ink = c.max(2, keepdims=True)
    hue = c / np.maximum(ink, 1e-4)
    red, blue = np.clip((hue[..., 0] - hue[..., 1]) * 2.5, 0, 1), np.clip((hue[..., 2] - np.maximum(hue[..., 0], hue[..., 1] * 0.98)) * 4, 0, 1) if name == "heater" else 0
    own = np.maximum(red, blue)[..., None]
    c = (c * own + ink * np.array([1.0, 0.90, 0.72]) * (1 - own)) * g[..., None] * (0.25 + 0.75 * np.array(warm))
    halo = np.dstack([blur(c[..., k], 7 * scale) for k in range(3)]) * 0.35 + np.dstack([blur(c[..., k], 26 * scale) for k in range(3)]) * 0.30
    c = c + halo + back * g[..., None] * np.array([0.030, 0.021, 0.011])
    dust = np.clip(fbm(h, w, 60, 3) * 0.5 + 0.4, 0, 1)[..., None] * np.clip(r.normal(size=(h, w, 1)) - 2.2, 0, 1)
    c = c + 0.010 * dust
    lay(name, x, y, Image.fromarray((srgb(c * level) * 255 + 0.5).astype(np.uint8)))


def paperish(w, h, tone, seed, folds=(), dirt=0.5):
    t = np.ones((h, w, 3)) * lin(np.array(tone) / 255)
    n = fbm(h, w, 90, seed); t *= (1 + 0.05 * n + 0.02 * r.normal(size=(h, w)))[..., None]
    t *= (1 - dirt * 0.25 * np.clip(fbm(h, w, 45, seed + 1) - 0.6, 0, 1))[..., None] * 1.0
    yy, xx = np.mgrid[0:h, 0:w]
    for f, ax in folds:
        d = (yy if ax else xx) - f
        t *= (1 - 0.35 * np.exp(-(d / 2.0) ** 2) + 0.10 * np.exp(-((d - 5) / 3.0) ** 2))[..., None]
    return Image.fromarray((srgb(t) * 255).astype(np.uint8))


def faded(im, ink, seed, k=0.4):
    """Ink that did not take everywhere."""
    a = np.asarray(im).astype(float); m = np.asarray(ink).astype(float)[..., 3:] / 255; c = np.asarray(ink).astype(float)[..., :3]
    h, w = m.shape[:2]; m = m * (1 - k * np.clip(fbm(h, w, 14, seed) * 0.5 + 0.5, 0, 1))[..., None]
    return Image.fromarray((a * (1 - m) + c * m).astype(np.uint8))


# ---- lit things
lit("speedo", 8, 8, [(0.30, 0.18, 0.30, 1.0), (0.74, 0.22, 0.28, 0.75), (0.5, 0.80, 0.22, 0.45)], 0.12)
lit("rev", 664, 8, [(0.27, 0.22, 0.30, 0.65), (0.72, 0.18, 0.30, 1.05), (0.5, 0.80, 0.22, 0.40)], 0.12)
lit("small", 1320, 8, [(0.5, 0.12, 0.35, 0.95), (0.5, 0.85, 0.25, 0.4)], 0.12)
lit("clock", 1696, 8, [(0.30, 0.25, 0.42, 1.0)], 0.10, level=0.8)
def off_pointer(c):                                                          # the red pointer comes off the scale: it is a part now
    w = c.shape[1]; a, b = int(w * 0.525), int(w * 0.575)
    row = c[:, a - 14:a - 2].mean(1, keepdims=True); c = c.copy()
    red = (c[:, a:b, 0] > 2.2 * c[:, a:b, 2]) & (c[:, a:b, 0] > 0.12) & (c[:, a:b, 0] > c[:, a:b, 1] * 1.6)
    q = c[:, a:b]; q[blur(red.astype(float), 1.5) > 0.08] = np.nan
    q[:] = np.where(np.isnan(q), np.broadcast_to(row, q.shape), q); return c
lit("radio", 8, 672, [(0.16, 0.5, 0.16, 0.9), (0.80, 0.5, 0.20, 1.15)], 0.16, (1.0, 0.78, 0.42), fix=off_pointer)
lit("heater", 728, 672, [(0.2, 0.3, 0.3, 0.6), (0.85, 0.4, 0.25, 0.9)], 0.3, level=0.75)
lit("switches", 1168, 672, [(0.12, 0.5, 0.12, 0.8), (0.5, 0.5, 0.14, 0.5), (0.88, 0.5, 0.10, 0.9)], 0.1, level=0.7)
lit("lamps", 1168, 800, [], 0.0, level=0.22)                                  # only a ghost of them until one is needed: the game lights nothing here
# ---- paper
W, H = 250, 620                                                               # a till receipt from an all-night garage
im = paperish(W, H, (226, 222, 210), 11, [(210, 1), (415, 1)]); ink = Image.new("RGBA", (W, H), (60, 52, 78, 0)); d = ImageDraw.Draw(ink); c = (58, 50, 84, 255)
y = 22
for s, k, z in (("HARBOUR FILLING STN", "mono", 18), ("Quay Road  open all night", "mono", 13), ("", "mono", 14), ("REGULAR   8.14 gal", "mono", 16), ("  @ 1.18         9.61", "mono", 16), ("COFFEE LGE        .55", "mono", 16), ("COFFEE LGE        .55", "mono", 16), ("MINTS             .35", "mono", 16), ("BATTERIES D x2   2.10", "mono", 16), ("", "mono", 12), ("TOTAL           13.16", "mono", 17), ("CASH            20.00", "mono", 16), ("CHANGE           6.84", "mono", 16), ("", "mono", 16), ("02:41   PUMP 3", "mono", 15), ("DRIVE CAREFULLY", "mono", 15), ("* * * * * * *", "mono", 15)):
    f = font(k, z); q = d.textlength(s, f); d.text(((W - q) / 2, y), s, c, f); y += z * 1.75
lay("receipt", 8, 960, faded(im, ink, 12, 0.6))
W, H = 330, 620                                                               # the ticket that nobody paid
im = paperish(W, H, (236, 214, 150), 21, [(300, 1)]); ink = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ink); b, bl = (40, 34, 30, 255), (28, 44, 128, 255)
d.rectangle((14, 14, W - 14, 92), fill=(140, 34, 28, 255)); d.text((W / 2, 40), "PARKING", (240, 226, 190, 255), font("bold", 40), anchor="mm"); d.text((W / 2, 74), "NOTICE OF PENALTY", (240, 226, 190, 255), font("bold", 20), anchor="mm")
for i, (a, v) in enumerate((("Vehicle", "4KT 912"), ("Make", "Halden, green"), ("Place", "Bell Street"), ("Time", "11.50 pm"), ("Offence", "Over the line"), ("Amount", "12.00"))):
    y = 118 + i * 62; d.text((20, y), a, b, font("sans", 19)); d.line((20, y + 50, W - 20, y + 50), b, 1); d.text((96 + r.uniform(-4, 8), y + 10 + r.uniform(-4, 3)), v, bl, font("hand", 31))
d.text((20, 502), "Pay at any harbour office within", b, font("sans", 18)); d.text((20, 524), "21 days. Do not post coins.", b, font("sans", 18)); d.text((180, 562), "T. Pell", bl, font("hand", 32))
lay("ticket", 276, 960, faded(im, ink, 22, 0.2))
W, H = 330, 620                                                               # an older one, from the other side of the river
im = paperish(W, H, (188, 200, 206), 25, [(205, 1), (410, 1)]); ink = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ink); b, bl = (40, 34, 30, 255), (28, 44, 128, 255)
d.rectangle((14, 14, W - 14, 92), fill=(34, 52, 92, 255)); d.text((W / 2, 40), "PARKING", (240, 226, 190, 255), font("bold", 40), anchor="mm"); d.text((W / 2, 74), "NOTICE OF PENALTY", (240, 226, 190, 255), font("bold", 20), anchor="mm")
for i, (a, v) in enumerate((("Vehicle", "4KT 912"), ("Make", "Halden, green"), ("Place", "Ferry steps"), ("Time", "3.15 am"), ("Offence", "Meter run out"), ("Amount", "8.00"))):
    y = 118 + i * 62; d.text((20, y), a, b, font("sans", 19)); d.line((20, y + 50, W - 20, y + 50), b, 1); d.text((96 + r.uniform(-4, 8), y + 10 + r.uniform(-4, 3)), v, bl, font("hand", 31))
d.text((20, 502), "Pay at any harbour office within", b, font("sans", 18)); d.text((20, 524), "21 days. Do not post coins.", b, font("sans", 18)); d.text((180, 562), "R. Oake", bl, font("hand", 32))
lay("ticket2", 1420, 1190, faded(im, ink, 26, 0.55))
W, H = 420, 300                                                               # the handbook in the glove box
im = paperish(W, H, (54, 78, 66), 31); ink = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ink); w_ = (222, 212, 180, 255)
d.text((28, 30), "HALDEN 240", w_, font("bold", 54)); d.text((28, 92), "Owner's handbook", w_, font("serif", 30)); d.rectangle((28, 142, W - 28, 145), fill=w_); d.text((28, 246), "Keep this book in the car", w_, font("sans", 20))
d.polygon([(250, 226), (284, 190), (360, 186), (392, 206), (398, 226)], outline=w_, width=4)
lay("book", 620, 960, faded(im, ink, 32, 0.3))
W, H = 380, 130                                                               # what a visor says
im = paperish(W, H, (205, 186, 150), 41); ink = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ink); b = (120, 40, 26, 255)
d.rectangle((6, 6, W - 7, H - 7), outline=b, width=3); d.text((W / 2, 32), "BEFORE YOU START", b, font("bold", 26), anchor="mm")
for i, s in enumerate(("Belts fastened.  Hand brake off.", "Handbook: page 14, starting in the wet.")): d.text((W / 2, 68 + i * 28), s, (60, 44, 34, 255), font("sans", 20), anchor="mm")
lay("notice", 620, 1284, faded(im, ink, 42, 0.3))
W, H = 330, 480                                                               # the pine tree. Alpha is its shape
s = 3; m = Image.new("L", (W * s, H * s), 0); d = ImageDraw.Draw(m); cx = W * s / 2
def tier(y0, y1, w0, w1): d.polygon([(cx - w0, y0), (cx + w0, y0), (cx + w1, y1 - 14 * s), (cx + w1 * 0.93, y1), (cx + w1 * 0.4, y1 - 18 * s), (cx, y1 - 8 * s), (cx - w1 * 0.4, y1 - 18 * s), (cx - w1 * 0.93, y1), (cx - w1, y1 - 14 * s)], fill=255)
tier(34 * s, 170 * s, 9 * s, 70 * s); tier(110 * s, 280 * s, 34 * s, 108 * s); tier(210 * s, 400 * s, 56 * s, 146 * s); d.rectangle((cx - 24 * s, 380 * s, cx + 24 * s, 430 * s), fill=255); d.rounded_rectangle((cx - 74 * s, 412 * s, cx + 74 * s, 466 * s), 10 * s, fill=255); d.ellipse((cx - 22 * s, 8 * s, cx + 22 * s, 52 * s), fill=255); d.ellipse((cx - 8 * s, 18 * s, cx + 8 * s, 34 * s), fill=0)
m = m.resize((W, H), Image.LANCZOS)
im = paperish(W, H, (28, 82, 52), 51, dirt=1.0); a = np.asarray(im).astype(float); e = np.clip(blur(np.asarray(m).astype(float) / 255, 5), 0, 1); a = a * (0.55 + 0.45 * ((e - 0.5) * 2).clip(0, 1))[..., None] + 60 * (1 - ((e - 0.5) * 2).clip(0, 1))[..., None]
im = Image.fromarray(a.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); d.text((W / 2, 326), "PINE", (222, 214, 176), font("bold", 74), anchor="mm"); d.text((W / 2, 440), "Harbour Fresh", (222, 214, 176), font("serif", 21), anchor="mm")
im = im.convert("RGBA"); im.putalpha(m)
lay("pine", 1060, 960, im)
W, H = 300, 130                                                               # a tram ticket off the floor, trodden on
im = paperish(W, H, (198, 170, 162), 61, [(140, 0)], 1.6); ink = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ink); b = (70, 40, 44, 255)
d.text((16, 12), "HARBOUR TRAMWAYS", b, font("bold", 24)); d.text((16, 46), "Single    Zone 2", b, font("sans", 24)); d.text((16, 84), "No. 071663", b, font("mono", 22)); d.ellipse((248, 70, 268, 90), fill=(20, 16, 14, 255))
lay("tram", 620, 1430, faded(im, ink, 62, 0.4))
for i, (name, tone, txt) in enumerate((("coin1", (176, 168, 152), "25"), ("coin2", (150, 84, 48), "1"))):       # money, worn flat
    W = 200; yy, xx = np.mgrid[0:W, 0:W] / (W - 1) * 2 - 1; q = np.hypot(xx, yy); t = Image.new("L", (W, W), 0); d = ImageDraw.Draw(t)
    d.text((100, 92), txt, 255, font("serif", 92), anchor="mm"); d.text((100, 158), "HARBOUR CITY", 255, font("bold", 19), anchor="mm")
    h = blur(np.asarray(t).astype(float) / 255, 1.4) + np.exp(-((q - 0.93) / 0.035) ** 2); gx, gy = np.gradient(h)
    c = lin(np.array(tone) / 255)[None, None] * (1 + 5 * (gx + gy))[..., None] * (1 - 0.35 * np.clip(fbm(W, W, 30, 70 + i), 0, 1.5))[..., None]
    lay(name, 1420 + i * 220, 960, Image.fromarray((srgb(c) * 255).astype(np.uint8)))
# ---- the outside: a headlamp as its lens really shows it, what the road throws up, and the writing on a tyre
W, H = 340, 230
yy, xx = np.mgrid[0:H, 0:W]; x, y = xx / (W - 1) * 2 - 1, 1 - yy / (H - 1) * 2
flute = 19; f = (x + 1) * flute / 2; phi = (f % 1) * 2 - 1; k = np.floor(f); rk = np.random.default_rng(9); each = rk.uniform(0.80, 1.18, flute + 1)[k.astype(int)]
bowl = np.exp(-(x / 0.62) ** 2 - ((y + 0.02) / 0.62) ** 2); wide = np.exp(-(x / 1.15) ** 2 - (y / 1.05) ** 2)
fil = np.exp(-((phi + 0.55 * x) / 0.17) ** 2) * (0.10 + 0.90 * bowl) * each                    # each flute shows the filament once, a little to one side
soft = 0.055 * wide + 0.24 * bowl * np.exp(-((phi + 0.40 * x) / 0.55) ** 2)
low_ = 1 / (1 + np.exp((y + 0.34) * 26)); steps = 0.62 + 0.38 * np.abs(np.sin((y + 0.34) * 24))   # below, the glass is cut in steps that throw the light down
g = (soft + 0.78 * fil) * (1 - low_ * (1 - 0.70 * steps)) * (1 - 0.70 * np.exp(-((np.abs(phi) - 1) / 0.13) ** 2))
g += 0.9 * np.exp(-((x / 0.10) ** 2 + (y / 0.13) ** 2)) * (1 - 0.55 * np.exp(-((x / 0.045) ** 2 + (y / 0.06) ** 2)))   # the bulb behind its little shield
edge = np.clip(np.minimum((1 - np.abs(x)) * W / 2, (1 - np.abs(y)) * H / 2) / 9, 0, 1); g *= 0.25 + 0.75 * edge
g *= 1 - 0.20 * np.clip(fbm(H, W, 40, 90), 0, 1.5) - 0.5 * (r.normal(size=(H, W)) > 3.2)
hue = np.dstack([np.ones((H, W)), 0.66 + 0.20 * np.clip(g, 0, 1), 0.34 + 0.34 * np.clip(g, 0, 1)])      # an old halogen bulb
lay("headlamp", 1060, 1470, Image.fromarray((srgb(np.clip(g, 0, 1)[..., None] * hue) * 255 + 0.5).astype(np.uint8)))
W, H = 1030, 220                                                              # road film: thrown up behind a wheel (left), thinner as it goes back, thick along the foot
yy, xx = np.mgrid[0:H, 0:W]; x, y = xx / (W - 1), 1 - yy / (H - 1)
thick = np.exp(-(x / 0.16)) * np.clip(1.15 - y, 0, 1) * 1.1 + 0.95 * np.exp(-(y / 0.16)) * (0.75 + 0.35 * np.exp(-x / 0.4)) + 0.10 * np.exp(-y / 0.4)
al = np.zeros((H, W)); q = np.random.default_rng(12); im_ = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im_)
for _ in range(26000):
    a_, b_ = q.random(), q.random()
    if q.random() > np.exp(-(a_ / 0.16)) * max(0, 1.15 - b_) * 0.75 + 0.62 * np.exp(-(b_ / 0.15)) + 0.022 * np.exp(-b_ / 0.5): continue
    w_ = q.lognormal(-0.35, 0.55); l_ = w_ * q.uniform(1.0, 2.6); px, py = a_ * W, (1 - b_) * H
    d.ellipse((px - l_, py - w_, px + l_, py + w_), fill=255)
fine_ = fbm(H, W, 26, 91) * 0.35 + fbm(H, W, 6, 92) * 0.30 + thick * 0.95 - 0.86                 # where it has run together into a skin, with bare streaks washed through it
wash = fbm(8, W, 14, 93)[4][None]; fine_ -= 0.35 * np.clip(wash, 0, 2)
al = np.maximum(np.asarray(im_).astype(float) / 255, np.clip(fine_ * 9 + 0.5, 0, 1)); al[:, -2:] = 0; al[:2] = 0
tone = lin(np.array((92, 82, 70)) / 255)[None, None] * (0.72 + 0.25 * fbm(H, W, 40, 94) + 0.10 * q.normal(size=(H, W)))[..., None].clip(0.25, 1.6)
im = Image.fromarray((srgb(tone.clip(0, 1)) * 255).astype(np.uint8)).convert("RGBA"); im.putalpha(Image.fromarray((al * 255).astype(np.uint8))); lay("mud", 8, 1596, im)
W, H = 1960, 84                                                               # half way round a tyre
im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
d.text((70, H / 2), "N O R D V I K", 255, font("bold", 78), anchor="lm"); d.text((560, H / 2 - 16), "ALL WEATHER RADIAL", 255, font("bold", 34), anchor="lm"); d.text((560, H / 2 + 20), "STEEL BELTED  TUBELESS", 255, font("sans", 26), anchor="lm")
d.text((1060, H / 2), "185 R 14", 255, font("bold", 70), anchor="lm"); d.text((1390, H / 2 - 16), "MAX LOAD 1200 LBS", 255, font("sans", 28), anchor="lm"); d.text((1390, H / 2 + 18), "AT 36 PSI COLD", 255, font("sans", 28), anchor="lm")
for i in range(9): d.rectangle((1700 + i * 26, 16, 1712 + i * 26, H - 16), fill=255)
t = np.full((H, W, 3), 62.0) + 10 * fbm(H, W, 30, 95)[..., None]; im2 = Image.fromarray(t.clip(0, 255).astype(np.uint8)).convert("RGBA"); im2.putalpha(im); lay("tyre", 40, 1850, im2)
sheet.save(HERE / "halden_more.png"); (HERE / "halden_more.json").write_text(json.dumps(dict(size=N, at=at), indent=1)); print(list(at))
