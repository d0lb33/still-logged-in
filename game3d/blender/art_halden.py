"""Pictures for the Halden: python3 blender/art_halden.py. Writes art/halden_sheet.png (one sheet for all of it), and art/halden_sheet.json, which says where each picture is on it."""
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
F = Path("/System/Library/Fonts/Supplemental")
N = 2048
sheet = Image.new("RGBA", (N, N), (0, 0, 0, 0))
book = {}
rng = random.Random(4912)
nr = np.random.default_rng(4912)


def font(name, size, index=0):
    p = F / name
    return ImageFont.truetype(str(p if p.exists() else Path("/System/Library/Fonts") / name), int(size), index=index)


DIN, DINC, FUT, GILL, COP = "DIN Alternate Bold.ttf", "DIN Condensed Bold.ttf", "Futura.ttc", "GillSans.ttc", "Copperplate.ttc"


def put(name, im, x, y):
    sheet.paste(im, (x, y))
    book[name] = [x, y, im.width, im.height]


def text(d, xy, s, f, fill, anchor="mm", gap=0, **kw):
    if not gap:
        d.text(xy, s, font=f, fill=fill, anchor=anchor, **kw)
        return
    w = sum(d.textlength(c, font=f) + gap for c in s) - gap
    x = xy[0] - (w / 2 if anchor[0] == "m" else w if anchor[0] == "r" else 0)
    for c in s:
        d.text((x, xy[1]), c, font=f, fill=fill, anchor="l" + anchor[1], **kw)
        x += d.textlength(c, font=f) + gap


def noise(h, w, s):
    a = gaussian_filter(nr.normal(size=(h, w)), s, mode="reflect")
    return a / a.std()


def age(im, grime=0.25, spots=0.0, fade=0.0, warm=(0.62, 0.52, 0.38)):
    a = np.asarray(im.convert("RGBA")).astype(float) / 255
    h, w = a.shape[:2]
    k = np.clip(0.5 + 0.30 * noise(h, w, w / 14) + 0.22 * noise(h, w, w / 60), 0, 1)
    e = np.minimum(np.minimum(np.arange(w)[None], np.arange(w)[None, ::-1]) / w, np.minimum(np.arange(h)[:, None], np.arange(h)[::-1, None]) / h)
    k = np.clip(k * 0.8 + np.exp(-e / 0.05) * 0.5, 0, 1)[..., None] * grime
    c = a[..., :3]
    if fade:
        c = c * (1 - fade) + np.array([0.80, 0.77, 0.70]) * fade
    c = c * (1 - k) + c * np.array(warm) * k
    if spots:
        s = np.clip(noise(h, w, 2.2) - 2.1, 0, 1)[..., None] * spots
        c = c * (1 - s) + np.array([0.25, 0.14, 0.07]) * s
    a[..., :3] = c
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


# ---------------------------------------------------------------- number plate: three, then a space, then three; pressed
def plate():
    W, H = 640, 320
    im = Image.new("RGBA", (W, H), (214, 208, 188, 255))
    d = ImageDraw.Draw(im)
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0)); b = ImageDraw.Draw(band)          # a pale line of water along the foot
    for k in range(3):
        b.line([(x, 268 + k * 11 + 5 * math.sin(x / 34 + k * 1.3)) for x in range(0, W + 4, 4)], fill=(62, 98, 118, 120), width=4)
    im.alpha_composite(band)
    ink = (22, 56, 48, 255)
    m = Image.new("L", (W, H), 0); q = ImageDraw.Draw(m)
    text(q, (W / 2, 166), "4KT 912", font(DINC, 214), 255, gap=5)
    lit, shade = ImageChops.offset(m.filter(ImageFilter.GaussianBlur(3)), -4, -4), ImageChops.offset(m.filter(ImageFilter.GaussianBlur(3)), 5, 5)
    im.paste((236, 232, 214, 255), mask=lit); im.paste((150, 144, 126, 255), mask=shade); im.paste(ink, mask=m)
    text(d, (W / 2, 36), "HARBOUR COUNTY", font(DIN, 34), ink, gap=7)
    for x in (92, W - 92):
        for y in (34,):
            d.ellipse((x - 15, y - 11, x + 15, y + 11), fill=(70, 66, 58, 255)); d.ellipse((x - 11, y - 9, x + 9, y + 7), fill=(150, 146, 138, 255))
    d.rounded_rectangle((5, 5, W - 6, H - 6), 26, outline=ink, width=5)
    d.rectangle((548, 236, 612, 288), fill=(176, 70, 40, 255)); text(d, (580, 263), "85", font(DIN, 40), (240, 230, 205, 255))
    return age(im, 0.55, 0.9)


# ---------------------------------------------------------------- stickers and badges
def sticker():
    W, H = 640, 176
    im = Image.new("RGBA", (W, H), (16, 46, 74, 255))
    d = ImageDraw.Draw(im)
    for i in range(9):
        a = math.radians(-64 + i * 16)
        d.polygon([(92, 122), (92 + 400 * math.sin(a - 0.055), 122 - 400 * math.cos(a - 0.055)), (92 + 400 * math.sin(a + 0.055), 122 - 400 * math.cos(a + 0.055))], fill=(30, 74, 104, 255))
    d.rectangle((186, 0, W, H), fill=(16, 46, 74, 255))
    d.polygon([(76, 150), (108, 150), (102, 72), (82, 72)], fill=(236, 222, 186, 255)); d.rectangle((78, 56, 106, 70), fill=(240, 160, 50, 255)); d.polygon([(76, 56), (108, 56), (92, 40)], fill=(190, 60, 40, 255))
    for y in (94, 118):
        d.rectangle((79, y, 105, y + 11), fill=(190, 60, 40, 255))
    text(d, (200, 62), "HARBOUR LIGHT", font(FUT, 47, 2), (240, 228, 196, 255), "lm", 0)
    text(d, (202, 122), "98.6", font(FUT, 56, 2), (240, 160, 50, 255), "lm")
    text(d, (362, 112), "THE ALL-NIGHT", font(DIN, 27), (240, 228, 196, 255), "lm", 2)
    text(d, (362, 140), "WIRELESS", font(DIN, 27), (240, 228, 196, 255), "lm", 2)
    a = np.asarray(age(im, 0.35, 0.3, 0.34)).copy()
    s = np.clip(noise(H, W, 5) * 0.5 + noise(H, W, 1.2) * 0.5 - 1.55, 0, 0.3) / 0.3            # sun and car washes have had some of it
    a[..., :3] = a[..., :3] * (1 - s[..., None]) + np.array([172, 168, 156]) * s[..., None]
    a[:, :, 3] = 255
    a = Image.fromarray(a)
    ImageDraw.Draw(a).polygon([(W, 0), (W - 58, 0), (W - 40, 16), (W - 22, 20), (W - 12, 44), (W, 50)], fill=(0, 0, 0, 0))
    return a


def permit():
    W, H = 200, 130
    im = Image.new("RGBA", (W, H), (226, 214, 176, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 30), fill=(120, 40, 46, 255)); text(d, (W / 2, 16), "RESIDENT", font(DIN, 22), (240, 230, 205, 255), gap=3)
    text(d, (56, 76), "B7", font(DINC, 76), (30, 30, 34, 255)); text(d, (146, 58), "BELL STREET", font(DIN, 13), (30, 30, 34, 255)); text(d, (146, 78), "NIGHTS", font(DIN, 18), (120, 40, 46, 255))
    text(d, (146, 100), "4KT 912", font(DIN, 17), (30, 30, 34, 255)); d.line((104, 112, 188, 112), fill=(60, 60, 60, 255), width=1)
    return age(im, 0.3, 0, 0.12)


def metal(m, base=(196, 194, 188)):
    """Raised bright letters: light above, shade below."""
    W, H = m.size
    a = np.asarray(m).astype(float) / 255
    g = np.linspace(1.15, 0.62, H)[:, None]
    b = gaussian_filter(a, 2.0)
    e = np.roll(b, 2, 0) - np.roll(b, -2, 0)
    c = np.clip(np.array(base)[None, None] * (g * (1 - 1.1 * e) + 0.02 * noise(H, W, 1.5))[..., None], 0, 255)
    return Image.fromarray(np.dstack([c, a * 255]).astype(np.uint8))


def badge(s, W, H, size, face=FUT, index=1, gap=10, slant=0.0):
    m = Image.new("L", (W, H), 0)
    text(ImageDraw.Draw(m), (W / 2, H / 2), s, font(face, size, index), 255, gap=gap)
    if slant:
        m = m.transform((W, H), Image.AFFINE, (1, slant, -slant * H / 2, 0, 1, 0), Image.BICUBIC)
    return metal(m)


def emblem():
    """A harbour lamp over two waves, in dark enamel."""
    S = 180
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = [(90 + 88 * math.cos(math.radians(a)), 90 + 88 * math.sin(math.radians(a))) for a in range(22, 382, 45)]
    d.polygon(c, fill=(196, 192, 184, 255)); q = [(90 + (x - 90) * 0.88, 90 + (y - 90) * 0.88) for x, y in c]; d.polygon(q, fill=(14, 34, 44, 255))
    k = (214, 208, 192, 255)
    d.polygon([(70, 84), (110, 84), (104, 44), (76, 44)], outline=k, width=6); d.rectangle((66, 84, 114, 92), fill=k); d.polygon([(72, 44), (108, 44), (90, 26)], fill=k); d.ellipse((82, 54, 98, 76), fill=(236, 170, 60, 255))
    for j in range(2):
        d.line([(x, 112 + j * 18 + 6 * math.sin((x - 34) / 9.0)) for x in range(36, 146, 2)], fill=k, width=6)
    return im


# ---------------------------------------------------------------- the instruments. Ivory on black, lit from behind through green
IV, GR, RD = (232, 226, 196), (150, 196, 150), (226, 82, 44)


def ring(S):
    im = Image.new("RGBA", (S * 2, S * 2), (7, 8, 8, 255))
    return im, ImageDraw.Draw(im)


def tick(d, S, deg, r0, r1, w, c):
    a = math.radians(deg)
    d.line([(S + r0 * S * math.cos(a), S - r0 * S * math.sin(a)), (S + r1 * S * math.cos(a), S - r1 * S * math.sin(a))], fill=c, width=int(w))


def dial(S, top_, labels, unit, a0=225.0, sweep=270.0, minor=2, red=None, extra=None):
    """Zero at a0 degrees (lower left), running clockwise over sweep."""
    im, d = ring(S)
    n = len(labels)
    if red:
        d.arc((S * 0.09, S * 0.09, S * 1.91, S * 1.91), 360 - (a0 - sweep * red[0]), 360 - (a0 - sweep * red[1]), fill=RD + (255,), width=int(S * 0.045))
    for i in range((n - 1) * minor * 5 + 1):
        t = i / ((n - 1) * minor * 5)
        big, mid = i % (minor * 5) == 0, i % 5 == 0
        tick(d, S, a0 - sweep * t, 0.90, 0.76 if big else 0.81 if mid else 0.86, S * (0.020 if big else 0.013 if mid else 0.006), IV + (255,))
    for i, l in enumerate(labels):
        a = math.radians(a0 - sweep * i / (n - 1))
        text(d, (S + 0.60 * S * math.cos(a), S - 0.60 * S * math.sin(a)), l, font(DIN, S * 0.165), IV + (255,))
    text(d, (S, S * 0.62), unit, font(DIN, S * 0.085), GR + (255,))
    if extra:
        extra(d, S)
    return im.resize((S, S), Image.LANCZOS)


def odo(d, S):
    x0, y0 = S * 0.72, S * 1.30
    for i, c in enumerate("187304"):
        x = x0 + i * S * 0.094
        last = i == 5
        d.rectangle((x, y0, x + S * 0.088, y0 + S * 0.135), fill=(205, 198, 170, 255) if last else (24, 24, 24, 255), outline=(60, 60, 56, 255))
        text(d, (x + S * 0.044, y0 + S * 0.069 + (4 if last else 0)), c, font(DIN, S * 0.115), (24, 24, 24, 255) if last else IV + (255,))


def small():
    S = 360
    im, d = ring(S)
    for a0, a1, name, lo, hi, red in ((150, 30, "FUEL", "E", "F", 0), (210, 330, "TEMP", "C", "H", 1)):
        up_ = a0 < 180
        for i in range(9):
            t = i / 8
            c = RD if (red and t > 0.8) or (not red and t < 0.13) else IV
            tick(d, S, a0 + (a1 - a0) * t, 0.86, 0.74 if i % 4 == 0 else 0.80, S * (0.024 if i % 4 == 0 else 0.012), c + (255,))
        y = S * (0.72 if up_ else 1.30)
        text(d, (S, y), name, font(DIN, S * 0.12), GR + (255,))
        text(d, (S * 0.42, S * (0.76 if up_ else 1.25)), lo, font(DIN, S * 0.15), IV + (255,)); text(d, (S * 1.58, S * (0.76 if up_ else 1.25)), hi, font(DIN, S * 0.15), (RD if red else IV) + (255,))
    return im.resize((S, S), Image.LANCZOS)


def clock():
    S = 340
    im, d = ring(S)
    for i in range(60):
        big = i % 5 == 0
        tick(d, S, 90 - i * 6, 0.90, 0.72 if i % 15 == 0 else 0.78 if big else 0.86, S * (0.034 if i % 15 == 0 else 0.022 if big else 0.008), IV + (255,))
    for h, l in ((12, "12"), (3, "3"), (6, "6"), (9, "9")):
        a = math.radians(90 - h * 30); text(d, (S + 0.54 * S * math.cos(a), S - 0.54 * S * math.sin(a)), l, font(DIN, S * 0.21), IV + (255,))
    text(d, (S, S * 0.72), "QUARTZ", font(DIN, S * 0.07), GR + (255,))
    for deg, r, w in ((90 - (2 + 47 / 60) * 30, 0.50, 0.050), (90 - 47 * 6, 0.74, 0.036)):      # it has said thirteen minutes to three for as long as anyone remembers
        tick(d, S, deg, -0.12, r, S * w, (240, 236, 220, 255))
    d.ellipse((S * 0.94, S * 0.94, S * 1.06, S * 1.06), fill=(60, 60, 58, 255))
    return im.resize((S, S), Image.LANCZOS)


def radio():
    W, H = 700, 120
    im = Image.new("RGBA", (W, H), (5, 5, 5, 255)); d = ImageDraw.Draw(im)
    g = np.zeros((H, W, 4), np.uint8); yy, xx = np.mgrid[0:H, 0:W]
    k = np.exp(-((xx - 180) / 210) ** 2) + np.exp(-((xx - 540) / 210) ** 2)
    g[..., :3] = (np.array([70, 88, 52])[None, None] * np.clip(k, 0.2, 1)[..., None]); g[..., 3] = 255
    im = Image.fromarray(g); d = ImageDraw.Draw(im)
    for j, (y, name, ls) in enumerate(((34, "FM", ["88", "92", "96", "100", "104", "108"]), (90, "AM", ["53", "60", "80", "100", "130", "160"]))):
        text(d, (32, y), name, font(DIN, 26), (240, 200, 120, 255))
        for i, l in enumerate(ls):
            text(d, (96 + i * 112, y), l, font(DIN, 30), (246, 238, 200, 255))
    for i in range(57):
        x = 96 + i * 10; d.line((x, 56, x, 70 if i % 5 else 76), fill=(246, 238, 200, 255), width=2)
    d.line((392, 8, 392, 112), fill=(255, 90, 40, 255), width=6)
    return im


def heater():
    W, H = 420, 160
    im = Image.new("RGBA", (W, H), (5, 5, 5, 255)); d = ImageDraw.Draw(im)
    for y in (46, 112):
        for i in range(40):
            t = i / 39; c = (int(60 + 170 * t), int(96 - 20 * t), int(170 - 130 * t), 255)
            if y == 46:
                d.rectangle((60 + i * 7.6, y - 24, 60 + i * 7.6 + 8, y - 17), fill=c)
        d.rounded_rectangle((56, y - 6, 370, y + 6), 6, fill=(3, 3, 3, 255))
    d.line((26, 26, 26, 62), fill=(110, 150, 220, 255), width=4)
    for a in range(0, 180, 60):
        r = math.radians(a); d.line((26 - 15 * math.cos(r), 46 - 15 * math.sin(r), 26 + 15 * math.cos(r), 46 + 15 * math.sin(r)), fill=(110, 150, 220, 255), width=4)
    for i in range(3):
        d.line([(388 + i * 9 + 3 * math.sin(y / 4), y) for y in range(32, 60)], fill=(226, 90, 60, 255), width=4)
    for i, l in enumerate(("OFF", "FEET", "FACE", "GLASS")):
        text(d, (72 + i * 94, 88), l, font(DIN, 19), IV + (255,))
    text(d, (W / 2, 142), "HEAT", font(DIN, 18), GR + (255,), gap=5)
    return im


def lamps_():
    W, H = 520, 90
    im = Image.new("RGBA", (W, H), (9, 9, 9, 255)); d = ImageDraw.Draw(im)
    cols = [(210, 60, 40), (230, 150, 40), (90, 190, 90), (80, 130, 230), (210, 60, 40)]
    for i, c in enumerate(cols):
        x = 10 + i * 102
        d.rounded_rectangle((x, 12, x + 92, 78), 8, fill=tuple(int(v * 0.13) for v in c) + (255,), outline=(40, 40, 40, 255), width=2)
        k = tuple(int(v * 0.52) for v in c) + (255,); cx, cy = x + 46, 45
        if i == 0:                                                # oil can
            d.polygon([(cx - 22, cy - 2), (cx + 10, cy - 2), (cx + 24, cy - 14), (cx + 12, cy + 14), (cx - 22, cy + 14)], fill=k)
        elif i == 1:                                              # battery
            d.rectangle((cx - 22, cy - 10, cx + 22, cy + 14), outline=k, width=4); d.rectangle((cx - 16, cy - 16, cx - 6, cy - 10), fill=k); d.rectangle((cx + 6, cy - 16, cx + 16, cy - 10), fill=k)
        elif i == 2:                                              # turning
            d.polygon([(cx - 26, cy), (cx - 10, cy - 14), (cx - 10, cy + 14)], fill=k); d.polygon([(cx + 26, cy), (cx + 10, cy - 14), (cx + 10, cy + 14)], fill=k); d.rectangle((cx - 10, cy - 5, cx + 10, cy + 5), fill=k)
        elif i == 3:                                              # main beam
            d.pieslice((cx - 4, cy - 16, cx + 28, cy + 16), -90, 90, fill=k)
            for j in range(4):
                d.line((cx - 24, cy - 12 + j * 8, cx + 2, cy - 12 + j * 8), fill=k, width=4)
        else:                                                     # hand brake
            d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), outline=k, width=4); text(d, (cx, cy), "P", font(DIN, 26), k)
    return im


def cassette():
    W, H = 420, 270
    im = Image.new("RGBA", (W, H), (32, 30, 30, 255)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((26, 22, W - 26, 190), 12, fill=(222, 210, 176, 255)); d.rectangle((26, 60, W - 26, 76), fill=(180, 66, 44, 255)); d.rectangle((26, 80, W - 26, 88), fill=(214, 150, 50, 255))
    text(d, (W / 2, 42), "for driving home", font("Bradley Hand Bold.ttf", 34), (30, 34, 60, 255))
    d.rounded_rectangle((104, 98, W - 104, 162), 30, fill=(20, 20, 20, 255))
    for x in (150, W - 150):
        d.ellipse((x - 24, 106, x + 24, 154), fill=(205, 200, 186, 255)); d.ellipse((x - 13, 117, x + 13, 143), fill=(12, 12, 12, 255))
    text(d, (52, 130), "A", font(DIN, 40), (40, 40, 40, 255)); text(d, (368, 128), "60", font(DIN, 30), (40, 40, 40, 255))
    d.polygon([(90, H), (110, 206), (W - 110, 206), (W - 90, H)], fill=(24, 22, 22, 255))
    return age(im, 0.25)


def paper_map():
    """The city itself, folded to a page. Drawn from the real plan."""
    W, H = 900, 740
    p = Image.open(ROOT / "city/plan.png").convert("L")
    k = max(W / p.width, H / p.height) * 1.12
    p = p.resize((int(p.width * k), int(p.height * k)), Image.LANCZOS)
    x, y = (p.width - W) // 2, (p.height - H) // 2
    p = np.asarray(p.crop((x, y, x + W, y + H))).astype(float) / 255
    lo, hi = np.percentile(p, (4, 96)); p = np.clip((p - lo) / (hi - lo), 0, 1); q = gaussian_filter(p, 14); e = np.clip((p - q) * 3.0, -1, 1)
    a = np.array([206, 214, 196])[None, None] * (1 - p[..., None]) + np.array([240, 230, 200])[None, None] * p[..., None]
    a = np.clip(a + e[..., None] * np.array([-70, -62, -44]), 0, 255)
    im = Image.fromarray(np.dstack([a, np.full((H, W), 255)]).astype(np.uint8)); d = ImageDraw.Draw(im)
    for i in range(1, 6):
        d.line((i * W / 6, 0, i * W / 6, H), fill=(150, 156, 140, 90), width=1)
    for i in range(1, 5):
        d.line((0, i * H / 5, W, i * H / 5), fill=(150, 156, 140, 90), width=1)
    d.rectangle((18, 18, 330, 92), fill=(120, 40, 46, 255)); text(d, (174, 44), "HARBOUR & DISTRICTS", font(DIN, 26), (240, 230, 205, 255)); text(d, (174, 74), "WITH ALL NIGHT BUSES", font(DIN, 18), (240, 230, 205, 255))
    im = np.asarray(age(im, 0.35, 0.2)).astype(float)
    for i in range(1, 4):                                         # folds
        x = int(i * W / 4); im[:, x - 2:x + 2, :3] *= 0.80; im[:, x + 2:x + 5, :3] = np.minimum(255, im[:, x + 2:x + 5, :3] * 1.08)
    im[H // 2 - 2:H // 2 + 2, :, :3] *= 0.8
    return Image.fromarray(im.astype(np.uint8))


def cup():
    W, H = 640, 240
    im = Image.new("RGBA", (W, H), (226, 216, 194, 255)); d = ImageDraw.Draw(im)
    d.rectangle((0, 150, W, 168), fill=(150, 84, 48, 255)); d.rectangle((0, 174, W, 180), fill=(150, 84, 48, 255))
    for x in (160, 480):
        text(d, (x, 66), "Bell Street", font("Brush Script.ttf", 66), (110, 52, 34, 255)); text(d, (x, 116), "BAKERY", font(COP, 36, 1), (110, 52, 34, 255), gap=6); text(d, (x, 208), "bread from four in the morning", font(GILL, 20), (110, 52, 34, 255))
    return age(im, 0.25, 0.3)


# ---------------------------------------------------------------- what the years did, laid over the paint
def rust():
    W, H = 560, 480
    n = noise(H, W, 26) * 0.55 + noise(H, W, 9) * 0.35 + noise(H, W, 3) * 0.22
    yy, xx = np.mgrid[0:H, 0:W]
    m = n - 2.6 * (((xx - W / 2) / (W * 0.5)) ** 2 + ((yy - H / 2) / (H * 0.5)) ** 2) + 0.75
    a = np.clip((m - 0.30) / 0.10, 0, 1)
    c = np.array([74, 34, 16])[None, None] * (1 + 0.28 * noise(H, W, 4) + 0.20 * noise(H, W, 1.2))[..., None]
    c = np.where((m > 0.85)[..., None], c * 0.45, c)
    edge = np.clip(1 - np.abs(m - 0.33) / 0.05, 0, 1)[..., None]
    c = c * (1 - edge * 0.7) + np.array([128, 118, 98]) * edge * 0.7
    return Image.fromarray(np.dstack([np.clip(c, 0, 255), a * 255]).astype(np.uint8))


def scratch():
    W, H = 620, 580
    im = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def run(x, y, a, n, w, c, wild=0.02, gap=0.12):
        for i in range(n):
            x1, y1 = x + 14 * math.cos(a), y + 14 * math.sin(a)
            if rng.random() > gap:
                d.line((x, y, x1, y1), fill=c, width=max(1, int(w * rng.uniform(0.6, 1.3))))
            x, y = x1, y1; a += rng.gauss(0, wild)
    for k in range(3):                                            # the long one: a gatepost
        run(60 + k * 34, 150 + k * 17, 0.03 + 0.01 * k, 76 - k * 12, (7, 4, 2)[k], ((186, 182, 170, 255), (160, 158, 150, 255), (150, 150, 144, 255))[k], 0.012, 0.05 + 0.1 * k)
    for k in range(26):                                           # shopping, keys, a dog
        run(rng.uniform(60, 1100), rng.uniform(420, 720), rng.uniform(-0.5, 0.5), rng.randint(4, 16), rng.uniform(1, 2.6), (150, 156, 148, 255), 0.05, 0.2)
    for k in range(90):                                           # stone chips
        x, y, r = rng.uniform(30, W * 2 - 30), rng.uniform(800, 1130), rng.uniform(1.6, 5.5) ** 1.0
        d.ellipse((x - r, y - r * rng.uniform(0.6, 1), x + r, y + r), fill=(156, 150, 138, 255) if rng.random() < 0.6 else (84, 44, 26, 255))
    return im.resize((W, H), Image.LANCZOS)


def knob():
    S = 160
    im = Image.new("RGBA", (S, S), (5, 5, 5, 255)); d = ImageDraw.Draw(im); k = IV + (255,)
    for x in (44, 80, 116):
        d.line((x, 48, x, 112), fill=k, width=4)
    d.line((44, 80, 116, 80), fill=k, width=4)
    for (x, y), c in zip(((44, 32), (44, 128), (80, 32), (80, 128), (116, 32), (116, 128)), "12345R"):
        text(d, (x, y), c, font(DIN, 25), k)
    return im


def switches():
    W, H = 540, 110
    im = Image.new("RGBA", (W, H), (5, 5, 5, 255)); d = ImageDraw.Draw(im)
    for i, l in enumerate(("LAMPS", "FOG", "GLASS", "HAZARD", "CIGAR")):
        text(d, (54 + i * 108, 88), l, font(DIN, 19), IV + (255,))
    return im


put("plate", plate(), 0, 0)
put("sticker", sticker(), 656, 0)
put("permit", permit(), 656, 190)
put("name", badge("HALDEN", 416, 110, 72, FUT, 0, 18), 880, 190)
put("n240", badge("240", 260, 110, 84, FUT, 2, 8, 0.18), 1310, 0)
put("emblem", emblem(), 1310, 120)
put("speedo", dial(640, 120, [str(v) for v in range(0, 121, 20)], "MPH", extra=odo), 0, 340)
put("rev", dial(640, 7, [str(v) for v in range(8)], "RPM x 1000", minor=1, red=(6 / 7, 1.0)), 656, 340)
put("small", small(), 1310, 340)
put("clock", clock(), 1690, 340)
put("radio", radio(), 0, 1000)
put("heater", heater(), 0, 1130)
put("lamps", lamps_(), 440, 1130)
put("cassette", cassette(), 980, 1000)
put("map", paper_map(), 0, 1300)
put("cup", cup(), 920, 1300)
put("rust", rust(), 920, 1560)
put("scratch", scratch(), 1420, 710)
put("knob", knob(), 1500, 1600)
put("switches", switches(), 1500, 1780)
# colour runs on under the clear parts, so an edge never shows black
a = np.asarray(sheet).astype(float)
w = a[..., 3:] / 255
blur = np.stack([gaussian_filter(a[..., i] * w[..., 0], 6) for i in range(3)], -1) / np.maximum(gaussian_filter(w[..., 0], 6), 1e-3)[..., None]
a[..., :3] = np.where(w > 0.02, a[..., :3], blur)
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ROOT / "art/halden_sheet.png")
(ROOT / "art/halden_sheet.json").write_text(json.dumps(dict(size=N, at=book), indent=1))
