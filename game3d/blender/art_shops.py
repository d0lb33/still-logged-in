"""Three painted sheets for the shop kit: python3 blender/art_shops.py [paint] [lit] [cut]

  art/shops_paint.png   things that light falls on: posters, goods, awning cloth, floors, cards, a clock face, colour chips
  art/shops_lit.png     things that shine: sign boxes, menus over a counter, bar shelves, machine fronts
  art/shops_cut.png     things with a cut edge: the sign painter's alphabets, stickers, ghost adverts, torn paper
  art/shops_sheet.json  where everything is: {"paint": {name: [u0, v0, u1, v1, wide/high]}, ..., "type": {style: glyphs}}

Every name on every sheet is invented."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "art"
F = "/System/Library/Fonts/Supplemental/"
N = 2048
rng = np.random.default_rng(1911)
BOOK = ART / "shops_sheet.json"


def font(name, size, index=0):
    for p in (F + name, "/System/Library/Fonts/" + name):
        if Path(p).exists():
            return ImageFont.truetype(p, int(size), index=index)
    raise SystemExit("no font " + name)


FUT = lambda s, i=2: font("Futura.ttc", s, i)              # 0 medium, 2 bold, 3 condensed, 4 condensed extra bold
BOD = lambda s, i=2: font("Bodoni 72.ttc", s, i)
CLA = lambda s, i=5: font("SuperClarendon.ttc", s, i)
SCR = lambda s, i=1: font("SignPainter.ttc", s, i)
GIL = lambda s, i=1: font("GillSans.ttc", s, i)
TYP = lambda s, i=0: font("AmericanTypewriter.ttc", s, i)
DIN = lambda s: font("DIN Condensed Bold.ttf", s)
PHO = lambda s, i=0: font("Phosphate.ttc", s, i)
HAND = lambda s: font("Bradley Hand Bold.ttf", s)
CHALK = lambda s: font("Chalkduster.ttf", s)
COP = lambda s, i=2: font("Copperplate.ttc", s, i)
ROC = lambda s, i=2: font("Rockwell.ttc", s, i)


def noise(h, w, s):
    a = gaussian_filter(rng.normal(size=(h, w)), s, mode="reflect")
    return a / (a.std() + 1e-9)


def aged(im, amount=0.3, runs=0.4):
    """Years of weather over a painted thing: blotches, runs from the top edge, dirt gathered at the rim."""
    a = np.asarray(im.convert("RGB"), np.float32)
    h, w = a.shape[:2]
    m = 1 + amount * (0.09 * noise(h, w, max(6, w / 14)) + 0.05 * noise(h, w, 1.0) - 0.05)
    m += amount * runs * 0.22 * np.clip(noise(h, w, (h / 5, 1.6)), -2, 0.4)
    y, x = np.mgrid[0:h, 0:w]
    rim = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / max(4, min(h, w) * 0.06)
    m *= 1 - amount * 0.45 * np.exp(-rim)
    a *= m[..., None]
    a = a * (1 - 0.1 * amount) + np.array([96, 84, 66]) * 0.1 * amount
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


class Sheet:
    """Shelves: tallest first, left to right, with a little of each picture's own edge spread round it."""
    def __init__(s, mode="RGB", back=(60, 52, 44), pad=5):
        s.items, s.mode, s.back, s.pad = [], mode, back, pad

    def add(s, name, im):
        s.items.append((name, im.convert(s.mode)))
        return im

    def lay(s, path):
        out, where, p = Image.new(s.mode, (N, N), s.back), {}, s.pad
        spaces = [(0, 0, N, N)]
        for name, im in sorted(s.items, key=lambda q: (-q[1].height, -q[1].width)):
            w, h = im.width + 2 * p, im.height + 2 * p
            fits = [r for r in spaces if r[2] >= w and r[3] >= h]
            if not fits:
                raise SystemExit(f"{path.name}: no room for {name} {im.size}")
            r = min(fits, key=lambda r: (r[3] - h, r[2] - w))
            spaces.remove(r)
            x, y, rw, rh = r
            spaces += [q for q in ((x + w, y, rw - w, h), (x, y + h, rw, rh - h)) if q[2] > 8 and q[3] > 8]
            a = np.pad(np.asarray(im), ((p, p), (p, p), (0, 0)), mode="edge")
            out.paste(Image.fromarray(a), (x, y))
            where[name] = [round((x + p) / N, 6), round(1 - (y + p + im.height) / N, 6), round((x + p + im.width) / N, 6), round(1 - (y + p) / N, 6), round(im.width / im.height, 4)]
        out.save(path)
        free = sum(q[2] * q[3] for q in spaces) / N / N
        print(path.name, len(where), "pictures,", round(100 * free), "% free")
        return where


def centre(d, x, y, text, f, fill, gap=0.0):
    """Text about x with its top at y, letter-spaced by gap (a share of the size)."""
    g = f.size * gap
    if not g:
        d.text((x, y), text, font=f, fill=fill, anchor="ma")
        return
    w = sum(f.getlength(c) for c in text) + g * (len(text) - 1)
    q = x - w / 2
    for c in text:
        d.text((q, y), c, font=f, fill=fill)
        q += f.getlength(c) + g


def fitted(maker, text, width, size, gap=0.0):
    f = maker(size)
    while f.getlength(text) + f.size * gap * len(text) > width and size > 8:
        size -= 1
        f = maker(size)
    return f


def big(w, h, back, k=2):
    im = Image.new("RGB", (w * k, h * k), back)
    return im, ImageDraw.Draw(im), k


def small(im, k=2):
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


def shade(w, h, a, b, power=1.0):
    t = np.linspace(0, 1, h)[:, None, None] ** power
    c = np.array(a, np.float32) * (1 - t) + np.array(b, np.float32) * t
    return Image.fromarray(np.broadcast_to(c, (h, w, 3)).astype(np.uint8).copy())


# ---------------------------------------------------------------- paint
CHIPS = dict(white=(226, 222, 210), cream=(222, 206, 168), ivory=(200, 188, 156), yellow=(214, 164, 44), mustard=(168, 118, 34), orange=(196, 88, 28), red=(168, 28, 22), oxblood=(84, 20, 20),
             pink=(204, 128, 128), brown=(92, 58, 34), walnut=(62, 36, 22), tan=(164, 128, 86), green=(38, 92, 56), bottle=(20, 52, 38), mint=(140, 180, 154), teal=(28, 104, 106), navy=(24, 36, 66),
             sky=(120, 156, 176), grey=(120, 118, 112), charcoal=(46, 46, 48), black=(20, 19, 19), gold=(190, 144, 62), silver=(170, 172, 174), leather=(112, 44, 28), rust=(120, 60, 30), plum=(70, 34, 60), steel=(92, 98, 104), bread=(176, 118, 60))


def posters(s):
    W, H = 240, 360

    def new(back):
        return big(W, H, back)

    def done(name, im, age=0.35):
        s.add(name, aged(small(im), age, 0.2))

    # a lighthouse with a beam
    im, d, k = new((22, 40, 66))
    im.paste(shade(W * k, 230 * k, (16, 26, 50), (54, 92, 112)), (0, 0))
    d.polygon([(300, 170), (0, 60), (0, 250)], fill=(224, 190, 104))
    d.polygon([(300, 170), (480, 120), (480, 226)], fill=(120, 132, 116))
    d.polygon([(278, 200), (328, 200), (350, 470), (256, 470)], fill=(226, 216, 190))
    for q in (250, 340, 430):
        d.polygon([(274 - (q - 200) * 0.07, q), (332 + (q - 200) * 0.07, q), (334 + (q - 160) * 0.07, q + 40), (272 - (q - 160) * 0.07, q + 40)], fill=(168, 40, 30))
    d.rectangle([276, 142, 330, 200], fill=(30, 30, 34)); d.rectangle([286, 154, 320, 190], fill=(250, 224, 150)); d.polygon([(270, 142), (336, 142), (303, 108)], fill=(168, 40, 30))
    d.polygon([(0, 440), (180, 452), (400, 440), (480, 460), (480, 560), (0, 560)], fill=(14, 26, 34))
    d.rectangle([0, 520, 480, 720], fill=(226, 214, 184))
    centre(d, 240, 532, "THE LONG PIER", fitted(FUT, "THE LONG PIER", 430, 70, 0.02), (150, 34, 26), 0.02)
    centre(d, 240, 606, "a picture in three storms", BOD(34, 1), (40, 40, 46))
    centre(d, 240, 666, "STARTS WHEN IT STARTS", FUT(22, 0), (40, 40, 46), 0.12)
    done("poster.pier", im)
    # a train at night
    im, d, k = new((190, 84, 34))
    for i in range(14):
        a = math.radians(180 + i * 180 / 13)
        b = math.radians(180 + (i + 0.5) * 180 / 13)
        d.polygon([(240, 400), (240 + 700 * math.cos(a), 400 + 700 * math.sin(a)), (240 + 700 * math.cos(b), 400 + 700 * math.sin(b))], fill=(222, 150, 62))
    d.ellipse([110, 180, 370, 440], fill=(24, 24, 28)); d.ellipse([136, 206, 344, 414], fill=(54, 54, 60)); d.ellipse([196, 262, 284, 350], fill=(250, 232, 176))
    d.polygon([(90, 440), (390, 440), (450, 520), (30, 520)], fill=(24, 24, 28)); d.rectangle([80, 420, 400, 446], fill=(150, 30, 24))
    d.rectangle([0, 520, 480, 720], fill=(24, 24, 28))
    centre(d, 240, 536, "SLOW FREIGHT", fitted(DIN, "SLOW FREIGHT", 440, 104), (240, 212, 150))
    centre(d, 240, 640, "It gets there. Then what?", TYP(28, 0), (222, 150, 62))
    done("poster.freight", im)
    # brass band
    im, d, k = new((228, 214, 180))
    d.rectangle([18, 18, 462, 702], outline=(30, 48, 44), width=8)
    centre(d, 240, 44, "WINTER GARDENS", fitted(FUT, "WINTER GARDENS", 400, 44, 0.03), (30, 48, 44), 0.03)
    centre(d, 240, 98, "Saturday Nights", SCR(74), (168, 40, 30))
    d.ellipse([110, 210, 370, 470], fill=(30, 48, 44)); d.ellipse([136, 236, 344, 444], fill=(196, 146, 56)); d.ellipse([176, 276, 304, 404], fill=(30, 48, 44)); d.ellipse([206, 306, 274, 374], fill=(196, 146, 56))
    d.line([(344, 340), (420, 340), (420, 230)], fill=(196, 146, 56), width=22)
    centre(d, 240, 486, "THE NINE O'CLOCK BRASS", fitted(FUT, "THE NINE O'CLOCK BRASS", 420, 52), (30, 48, 44))
    centre(d, 240, 546, "play mostly in time", BOD(34, 1), (30, 48, 44))
    centre(d, 240, 612, "ADMIT ONE  $4", FUT(42), (168, 40, 30), 0.05)
    done("poster.brass", im)
    # wrestling
    im, d, k = new((214, 172, 60))
    centre(d, 240, 22, "WRESTLING", fitted(DIN, "WRESTLING", 450, 150), (150, 24, 20))
    centre(d, 240, 160, "AT THE ICE HOUSE, FRIDAY", GIL(28), (26, 24, 24))
    d.rectangle([20, 206, 460, 214], fill=(26, 24, 24))
    centre(d, 240, 222, "THE HALIBUT", fitted(DIN, "THE HALIBUT", 430, 118), (26, 24, 24))
    centre(d, 240, 330, "versus", SCR(64), (150, 24, 20))
    centre(d, 240, 400, "TINY MORRIS", fitted(DIN, "TINY MORRIS", 430, 118), (26, 24, 24))
    d.rectangle([20, 516, 460, 524], fill=(26, 24, 24))
    centre(d, 240, 536, "three falls or until", GIL(30, 2), (26, 24, 24)); centre(d, 240, 572, "somebody's bus goes", GIL(30, 2), (26, 24, 24))
    d.rectangle([0, 630, 480, 720], fill=(150, 24, 20)); centre(d, 240, 646, "RINGSIDE $6", DIN(74), (240, 214, 140))
    done("poster.wrestling", im)
    # jazz trio, cut paper
    im, d, k = new((22, 84, 88))
    d.rectangle([40, 60, 250, 420], fill=(226, 206, 150)); d.rectangle([200, 180, 440, 500], fill=(200, 70, 40)); d.rectangle([90, 330, 320, 560], fill=(20, 26, 36))
    for i in range(9):
        d.rectangle([104 + i * 24, 350, 122 + i * 24, 540], fill=(232, 224, 200))
        if i % 7 not in (2, 6):
            d.rectangle([118 + i * 24, 350, 132 + i * 24, 460], fill=(20, 26, 36))
    d.ellipse([290, 210, 410, 330], fill=(226, 206, 150)); d.ellipse([335, 255, 365, 285], fill=(20, 26, 36))
    centre(d, 240, 590, "LEFT HAND ONLY", fitted(FUT, "LEFT HAND ONLY", 440, 60), (232, 224, 200))
    centre(d, 240, 660, "a trio, thursdays, downstairs", GIL(26, 0), (226, 206, 150))
    done("poster.jazz", im)
    # play
    im, d, k = new((196, 188, 172))
    d.polygon([(60, 90), (420, 60), (440, 440), (40, 470)], fill=(46, 40, 60))
    d.polygon([(190, 120), (300, 112), (306, 440), (184, 448)], fill=(214, 190, 120)); d.ellipse([276, 280, 290, 294], fill=(46, 40, 60))
    d.polygon([(184, 448), (306, 440), (400, 520), (90, 530)], fill=(214, 190, 120))
    centre(d, 240, 540, "A Slight Draught", fitted(lambda z: BOD(z, 1), "A Slight Draught", 430, 80), (46, 40, 60))
    centre(d, 240, 626, "a comedy with one door", GIL(28, 2), (46, 40, 60)); centre(d, 240, 666, "THE CELLAR PLAYERS  $5", GIL(26), (150, 40, 34))
    done("poster.draught", im)
    # vote
    im, d, k = new((222, 216, 202))
    d.rectangle([0, 0, 480, 250], fill=(28, 44, 86)); d.rectangle([0, 520, 480, 720], fill=(162, 30, 28))
    centre(d, 240, 24, "VOTE", DIN(260), (230, 224, 206)); centre(d, 240, 262, "NO", DIN(300), (162, 30, 28))
    centre(d, 240, 540, "ON MEASURE 7", fitted(DIN, "ON MEASURE 7", 430, 110), (230, 224, 206)); centre(d, 240, 650, "keep the gulls where they are", GIL(26, 2), (230, 224, 206))
    done("poster.vote", im, 0.5)
    # lost umbrella
    im, d, k = new((226, 224, 214))
    centre(d, 240, 36, "LOST", DIN(230), (26, 26, 28))
    d.pieslice([90, 230, 390, 530], 180, 360, fill=(26, 26, 28)); d.rectangle([236, 380, 244, 520], fill=(26, 26, 28)); d.arc([204, 496, 244, 540], 0, 180, fill=(26, 26, 28), width=8)
    centre(d, 240, 560, "one black umbrella", TYP(38, 2), (26, 26, 28)); centre(d, 240, 612, "on the only dry day", TYP(32), (26, 26, 28)); centre(d, 240, 660, "ask at the ferry office", TYP(28), (26, 26, 28))
    done("poster.lost", im, 0.55)


def goods(s):
    def strip(w, h, back):
        return big(w, h, back)

    # books: two shelves of spines
    for n, tones in (("books1", ((96, 34, 28), (34, 58, 50), (38, 46, 76), (150, 112, 60), (70, 48, 32), (28, 28, 30), (120, 88, 54), (164, 150, 118))), ("books2", ((180, 60, 36), (214, 190, 130), (44, 92, 98), (200, 150, 50), (60, 60, 64), (150, 44, 60), (90, 110, 70), (220, 214, 196)))):
        im, d, k = strip(900, 104, (14, 11, 9))
        x = 4
        while x < 1790:
            w, h = int(rng.integers(16, 44)), int(rng.integers(140, 200))
            c = np.array(tones[rng.integers(len(tones))]) * rng.uniform(0.6, 1.1)
            lean = 0
            if rng.random() < 0.05:
                x += int(rng.integers(20, 60)); continue
            top = 208 - h
            for q in range(w):                                    # round spine
                v = 0.55 + 0.55 * math.sin(math.pi * (q + 0.5) / w)
                d.line([(x + q, top), (x + q, 207)], fill=tuple(int(min(255, z * v)) for z in c))
            ink = (206, 172, 96) if c.mean() < 105 else (50, 34, 26)
            for t in (0.1, 0.16, 0.82):
                d.line([(x + 2, top + h * t), (x + w - 3, top + h * t)], fill=ink, width=2)
            if w > 22:
                d.rectangle([x + w * 0.3, top + h * 0.26, x + w * 0.7, top + h * 0.7], fill=ink if rng.random() < 0.35 else tuple(int(z * 0.85) for z in c))
            x += w + 1
        s.add(n, aged(small(im), 0.2, 0))
    # record sleeves
    pal = [(190, 60, 34), (226, 200, 140), (24, 92, 96), (30, 34, 50), (210, 150, 40), (150, 38, 60), (90, 120, 100), (228, 224, 210), (60, 40, 80), (200, 120, 120)]
    im, d, k = strip(480, 360, (14, 12, 12))
    titles = ("LOW WATER", "MONO", "Slow Hands", "RAIN 2", "NO ENCORE", "Dear Harbour", "FLAT CHAMPAGNE", "9 PM", "GULLS", "Second Best", "TIN ROOF", "HUM")
    for i in range(12):
        x, y = (i % 4) * 240, (i // 4) * 240
        a, b, c = (pal[j] for j in rng.permutation(len(pal))[:3])
        d.rectangle([x + 3, y + 3, x + 236, y + 236], fill=a)
        t = i % 6
        if t == 0:
            d.ellipse([x + 50, y + 60, x + 190, y + 200], fill=b); d.ellipse([x + 90, y + 100, x + 150, y + 160], fill=c)
        elif t == 1:
            for j in range(7):
                d.rectangle([x + 3, y + 70 + j * 24, x + 236, y + 70 + j * 24 + 4 + j * 2], fill=b)
        elif t == 2:
            d.polygon([(x + 20, y + 220), (x + 120, y + 70), (x + 220, y + 220)], fill=b); d.polygon([(x + 70, y + 220), (x + 120, y + 140), (x + 170, y + 220)], fill=c)
        elif t == 3:
            d.rectangle([x + 3, y + 130, x + 236, y + 236], fill=b); d.ellipse([x + 140, y + 70, x + 200, y + 130], fill=c)
        elif t == 4:
            for j in range(5):
                d.rectangle([x + 30 + j * 38, y + 210 - j * 26, x + 60 + j * 38, y + 220], fill=(b, c)[j % 2])
        else:
            for j in range(6):
                d.arc([x + 20 + j * 14, y + 70 + j * 12, x + 220 - j * 14, y + 260 - j * 12], 180, 360, fill=b, width=7)
        ink = b if sum(b) > sum(a) + 90 or sum(a) > sum(b) + 90 else (236, 230, 214)
        d.text((x + 18, y + 16), titles[i], font=fitted((FUT, DIN, SCR)[i % 3], titles[i], 200, 46), fill=ink)
    s.add("sleeves", aged(small(im), 0.18, 0))
    # bottles, tins, jars, boxes on a shelf: 512 wide = 1.6 m
    def shelf(name, what, h, back, light=0.0):
        im, d, k = strip(512, h, back)
        x, H = 6, h * 2
        while x < 1010:
            c = np.array(what[1][rng.integers(len(what[1]))]) * rng.uniform(0.7, 1.15)
            if what[0] == "bottle":
                w, t = int(rng.integers(30, 44)), H * rng.uniform(0.66, 0.94)
                top, neck = H - t, H - t * 0.62
                for q in range(w):
                    u = (q + 0.5) / w
                    v = 0.4 + 0.5 * math.sin(math.pi * u) + (0.9 if 0.16 < u < 0.26 else 0) + (0.25 if 0.8 < u < 0.9 else 0)
                    f = tuple(int(min(255, z * v)) for z in c)
                    d.line([(x + q, neck + 14 * abs(u - 0.5) ** 2 * 4), (x + q, H)], fill=f)
                    if 0.34 < u < 0.66:
                        d.line([(x + q, top), (x + q, neck + 6)], fill=f)
                d.rectangle([x + w * 0.32, top - 4, x + w * 0.68, top + 12], fill=(40, 26, 22) if rng.random() < 0.6 else (180, 140, 60))
                d.rectangle([x + 2, H - t * 0.44, x + w - 3, H - t * 0.14], fill=[(222, 208, 170), (30, 28, 30), (150, 34, 28), (200, 150, 60)][rng.integers(4)])
                d.line([(x + 6, H - t * 0.34), (x + w - 8, H - t * 0.34)], fill=(60, 44, 36), width=3)
                x += w + int(rng.integers(3, 9))
            else:
                w, t = int(rng.integers(34, 76)) if what[0] == "box" else 50, H * (rng.uniform(0.5, 0.92) if what[0] == "box" else 0.72)
                rows = 1 if what[0] != "tin" else rng.integers(1, 3)
                for r in range(rows):
                    hh = t / rows * (0.95 if rows == 2 else 0.8)
                    y0, y1 = H - hh * (r + 1), H - hh * r - 2
                    for q in range(w):
                        u = (q + 0.5) / w
                        v = 1.0 if what[0] == "box" else 0.45 + 0.6 * math.sin(math.pi * u) + (0.4 if 0.2 < u < 0.3 else 0)
                        d.line([(x + q, y0), (x + q, y1)], fill=tuple(int(min(255, z * v)) for z in c))
                    lab = (228, 216, 184) if c.mean() < 120 else (60, 34, 30)
                    if what[0] == "jar":
                        d.rectangle([x, y0, x + w - 1, y0 + 14], fill=(120, 112, 96)); d.rectangle([x + 8, y0 + 44, x + w - 9, y1 - 18], fill=(222, 210, 178)); d.line([(x + 14, y0 + 60), (x + w - 15, y0 + 60)], fill=(60, 44, 36), width=4)
                    else:
                        m = rng.random()
                        if m < 0.4:
                            d.ellipse([x + w * 0.2, y0 + hh * 0.3, x + w * 0.8, y0 + hh * 0.3 + w * 0.6], fill=lab)
                        else:
                            d.rectangle([x + 4, y0 + hh * 0.2, x + w - 5, y0 + hh * 0.5], fill=lab)
                        d.line([(x + 6, y1 - hh * 0.2), (x + w - 7, y1 - hh * 0.2)], fill=lab, width=3)
                x += w + int(rng.integers(1, 5))
        a = small(im)
        return s.add(name, aged(a, 0.25, 0)) if s else a
    shelf("bottles", ("bottle", ((60, 34, 16), (24, 62, 36), (110, 60, 18), (150, 150, 138), (30, 34, 28), (130, 40, 20))), 132, (16, 12, 10))
    shelf("tins", ("tin", ((168, 34, 26), (210, 160, 50), (34, 80, 60), (30, 50, 96), (220, 206, 170), (190, 90, 34))), 110, (18, 15, 13))
    shelf("jars", ("jar", ((104, 66, 30), (150, 130, 90), (70, 90, 60), (130, 44, 30), (180, 160, 110))), 112, (18, 15, 13))
    shelf("boxes", ("box", ((190, 60, 40), (222, 206, 160), (40, 84, 110), (70, 110, 70), (210, 150, 50), (120, 40, 60), (200, 200, 190))), 116, (18, 15, 13))
    # tools on a board; keys on hooks
    im, d, k = strip(400, 250, (116, 88, 56))
    for y in range(14, 500, 26):
        for x in range(14, 800, 26):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(52, 38, 24))
    iron, wood = (60, 62, 66), (150, 60, 28)
    for i in range(4):
        x = 60 + i * 56
        d.rectangle([x - 6, 60, x + 6, 200 - i * 14], fill=wood); d.rectangle([x - 26, 36, x + 22, 62], fill=iron); d.polygon([(x - 26, 36), (x - 44, 62), (x - 26, 58)], fill=iron)
    for i in range(6):
        x = 310 + i * 34; h = 150 - i * 14
        d.rectangle([x - 5, 40, x + 5, 40 + h], fill=iron); d.ellipse([x - 13, 26, x + 13, 54], fill=iron); d.ellipse([x - 6, 32, x + 6, 48], fill=(116, 88, 56)); d.ellipse([x - 12, 30 + h, x + 12, 56 + h], fill=iron)
    for i in range(3):
        x, y = 560 + i * 74, 60
        d.polygon([(x, y), (x + 40, y), (x + 8, y + 170), (x, y + 170)], fill=(150, 150, 148)); d.rectangle([x - 4, y - 34, x + 44, y], fill=wood)
    for i in range(9):
        x = 60 + i * 40
        d.rectangle([x - 6, 260, x + 6, 310], fill=[(170, 40, 28), (190, 150, 40), (40, 80, 60)][i % 3]); d.rectangle([x - 3, 310, x + 3, 380 + (i % 4) * 14], fill=(140, 140, 140))
    for i in range(5):
        x, y = 470 + i * 64, 350
        d.ellipse([x - 28, y - 28, x + 28, y + 28], outline=(40, 38, 36), width=9 + i % 2 * 4)
    s.add("tools", aged(small(im), 0.3, 0))
    im, d, k = strip(300, 200, (40, 26, 18))
    for r in range(5):
        for c in range(18):
            x, y = 24 + c * 32, 22 + r * 76
            t = [(196, 156, 70), (176, 176, 172), (150, 116, 56), (110, 108, 104)][rng.integers(4)]
            d.ellipse([x - 9, y, x + 9, y + 20], outline=t, width=5); d.rectangle([x - 2, y + 20, x + 3, y + 56], fill=t)
            for q in range(3):
                d.rectangle([x + 3, y + 36 + q * 7, x + 5 + rng.integers(2, 6), y + 39 + q * 7], fill=t)
    s.add("keys", aged(small(im), 0.15, 0))
    # cloth on the bolt, magazines, watches
    im, d, k = strip(300, 110, (20, 16, 14))
    for i, c in enumerate(((44, 44, 50), (90, 84, 74), (36, 46, 66), (110, 92, 66), (60, 40, 36), (52, 58, 50), (130, 126, 118))):
        x = 6 + i * 84
        for q in range(80):
            v = 0.35 + 0.8 * math.sin(math.pi * (q + 0.5) / 80)
            d.line([(x + q, 10), (x + q, 218)], fill=tuple(int(z * v) for z in c))
        for y in range(10, 218, 6 if i % 2 else 12):
            d.line([(x, y), (x + 80, y)], fill=tuple(int(z * 0.55) for z in c), width=1)
    s.add("bolts", aged(small(im), 0.15, 0))
    im, d, k = strip(260, 130, (18, 26, 46))
    for i in range(24):
        x, y = 40 + (i % 8) * 62, 44 + (i // 8) * 80
        g = (206, 164, 74) if rng.random() < 0.7 else (190, 192, 196)
        if i % 3 == 0:
            d.rectangle([x - 6, y - 36, x + 6, y + 36], fill=(60, 34, 22)); d.ellipse([x - 17, y - 17, x + 17, y + 17], fill=g); d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=(232, 226, 208)); d.line([(x, y), (x, y - 9)], fill=(20, 20, 20), width=2); d.line([(x, y), (x + 7, y + 3)], fill=(20, 20, 20), width=2)
        elif i % 3 == 1:
            d.ellipse([x - 14, y - 12, x + 14, y + 16], outline=g, width=5); d.polygon([(x - 7, y - 14), (x + 7, y - 14), (x, y - 4)], fill=(210, 230, 236))
        else:
            d.arc([x - 24, y - 34, x + 24, y + 20], 10, 170, fill=g, width=4); d.ellipse([x - 7, y + 16, x + 7, y + 30], fill=(150, 30, 34) if i % 2 else (210, 230, 236))
        d.rectangle([x + 12, y + 20, x + 30, y + 30], fill=(228, 222, 204))
    s.add("jewels", aged(small(im), 0.1, 0))
    # travel posters
    for i, (name, line, sky_, sun, land) in enumerate((("ELSEWHERE", "sun most days", (236, 160, 84), (246, 220, 150), (120, 50, 40)), ("FARTHER", "by night boat", (28, 60, 100), (230, 226, 200), (12, 24, 40)), ("PALMS", "three kinds", (110, 180, 176), (240, 230, 180), (24, 84, 70)))):
        im, d, k = big(160, 230, sky_)
        d.ellipse([180, 60, 290, 170], fill=sun)
        if i == 0:
            d.polygon([(0, 260), (90, 180), (170, 250), (240, 200), (320, 270), (320, 350), (0, 350)], fill=land); d.rectangle([0, 300, 320, 350], fill=(210, 120, 60))
        elif i == 1:
            d.rectangle([0, 230, 320, 350], fill=land); d.polygon([(60, 230), (260, 230), (236, 270), (84, 270)], fill=(200, 60, 40)); d.rectangle([110, 190, 220, 230], fill=(226, 220, 200)); d.rectangle([150, 150, 176, 190], fill=(200, 60, 40))
        else:
            for q in range(3):
                x = 60 + q * 90
                d.line([(x, 340), (x + 10, 170 + q * 20)], fill=land, width=10)
                for a in range(0, 360, 45):
                    d.line([(x + 10, 170 + q * 20), (x + 10 + 50 * math.cos(math.radians(a)), 180 + q * 20 + 30 * math.sin(math.radians(a)))], fill=land, width=9)
            d.rectangle([0, 320, 320, 350], fill=(222, 196, 130))
        d.rectangle([0, 350, 320, 460], fill=(232, 224, 204))
        centre(d, 160, 358, name, fitted(FUT, name, 290, 56), land); centre(d, 160, 418, line, GIL(28, 2), land)
        s.add(f"travel{i}", aged(small(im), 0.2, 0))


def cards(s):
    ink, red = (30, 26, 26), (158, 30, 24)
    hours = (("HOURS", ("Mon  9 to 6", "Tue  9 to 6", "Wed  9 to 1", "Thu  9 to 6", "Fri  9 to 7", "Sat  10 to 4", "Sun  no")),
             ("OPEN", ("most days", "about 9 or 10", "occasionally 7", "CLOSED", "about 5:30 or 6", "occasionally 4", "or 11:30")),
             ("NIGHT HOURS", ("6 pm to 2 am", "every night", "", "Knock if", "the light", "is on", "")))
    for i, (head, rows) in enumerate(hours):
        im, d, k = big(110, 150, ((226, 216, 190), (30, 42, 40), (120, 24, 20))[i])
        c = (ink, (222, 206, 160), (232, 214, 170))[i]
        d.rectangle([8, 8, 211, 291], outline=c, width=3)
        centre(d, 110, 20, head, fitted(FUT, head, 180, 40), c, 0.02)
        for j, r in enumerate(rows):
            centre(d, 110, 76 + j * 29, r, GIL(24, 1 if r == "CLOSED" else 0), c)
        s.add(f"hours{i}", aged(small(im), 0.3, 0))
    for name, t, a, b in (("card.open", "OPEN", (30, 84, 56), (232, 224, 200)), ("card.closed", "CLOSED", (150, 26, 22), (232, 224, 200))):
        im, d, k = big(130, 66, a)
        d.rectangle([8, 8, 251, 123], outline=b, width=4)
        centre(d, 130, 16, "SORRY, WE ARE" if t == "CLOSED" else "COME IN, WE ARE", GIL(20), b, 0.08); centre(d, 130, 40, t, DIN(88), b, 0.03)
        s.add(name, aged(small(im), 0.25, 0))
    for i, rows in enumerate((("Back in", "5 minutes", "(Tuesday)"), ("NO CREDIT", "NO CHECKS", "NO, REALLY"), ("PLEASE", "LIFT DOOR", "THEN PULL"))):
        im, d, k = big(110, 80, ((230, 224, 200), (226, 196, 80), (228, 226, 218))[i])
        for j, r in enumerate(rows):
            centre(d, 110, 14 + j * 46, r, fitted(HAND if i != 1 else DIN, r, 200, 46), ink if j < 2 else red)
        s.add(f"note{i}", aged(small(im), 0.25, 0))
    im, d, k = big(320, 220, (232, 226, 208))
    d.rectangle([0, 0, 640, 110], fill=red)
    centre(d, 320, 6, "FOR LEASE", fitted(DIN, "FOR LEASE", 600, 122), (236, 228, 206), 0.03)
    for j, (t, f) in enumerate((("SHOP AND BASEMENT", FUT(46)), ("Dry. Nearly.", BOD(54, 1)), ("Gannet & Rowe, Agents", GIL(40)), ("555-0143", DIN(92)))):
        centre(d, 320, (124, 184, 250, 304)[j], t, f, (ink, ink, ink, red)[j])
    s.add("lease", aged(small(im), 0.45, 0.6))
    im, d, k = big(420, 70, (226, 190, 60))
    centre(d, 420, 6, "EVERYTHING MUST GO", fitted(DIN, "EVERYTHING MUST GO", 800, 100), red, 0.02); centre(d, 420, 98, "AGAIN", FUT(34), ink, 0.4)
    s.add("banner.go", aged(small(im), 0.4, 0.5))
    # parking and kerb signs
    for name, back, c, rows in (("parking", (222, 220, 210), (150, 24, 20), (("NO", 120), ("PARKING", 80), ("6 PM TO 6 AM", 44), ("EXCEPT BOATS", 44))),
                                ("tow", (222, 220, 210), (150, 24, 20), (("TOW", 104), ("AWAY", 88), ("ZONE", 88), ("WE MEAN IT", 40))),
                                ("deliveries", (24, 74, 56), (226, 220, 200), (("DELIVERIES", 64), ("RING ONCE", 64), ("THEN WAIT", 64), ("7 TO 11", 80)))):
        im, d, k = big(130, 190, back)
        d.rounded_rectangle([8, 8, 251, 371], 14, outline=c, width=6)
        y = 24
        for t, z in rows:
            f = fitted(DIN, t, 220, z); centre(d, 130, y, t, f, c); y += f.size * 0.9 + 12
        s.add("sign." + name, aged(small(im), 0.35, 0.6))
    im, d, k = big(300, 110, (24, 60, 110))
    d.rounded_rectangle([10, 14, 206, 206], 20, fill=(230, 226, 212)); centre(d, 108, 4, "P", FUT(190), (24, 60, 110))
    centre(d, 400, 24, "PARKING", fitted(FUT, "PARKING", 350, 84), (230, 226, 212)); centre(d, 400, 124, "$2 ALL NIGHT", fitted(FUT, "$2 ALL NIGHT", 340, 54), (236, 196, 90))
    s.add("sign.lot", aged(small(im), 0.35, 0.5))
    # clock
    im, d, k = big(230, 230, (228, 220, 196))
    d.ellipse([6, 6, 453, 453], outline=(26, 24, 24), width=8)
    for i in range(60):
        a = i * math.pi / 30
        r = 196 if i % 5 else 184
        d.line([(230 + r * math.sin(a), 230 - r * math.cos(a)), (230 + 212 * math.sin(a), 230 - 212 * math.cos(a))], fill=(26, 24, 24), width=3 if i % 5 else 9)
    for i in range(1, 13):
        a = i * math.pi / 6
        d.text((230 + 152 * math.sin(a), 230 - 152 * math.cos(a)), str(i), font=FUT(46), fill=(26, 24, 24), anchor="mm")
    s.add("clock", aged(small(im), 0.25, 0))
    # menus: chalk and card
    chalk = (218, 214, 200)
    for i, (head, rows, foot) in enumerate((("Today", (("Chowder", "$6"), ("Chowder, small", "$4"), ("Not chowder", "$7"), ("Pie", "$4"), ("Second pie", "$3")), "coffee till we stop"),
                                            ("Coffee", (("Black", "$2"), ("White", "$2.50"), ("Long", "$3"), ("Very long", "$3.50"), ("Toast", "$2")), "yes, it is always raining"),
                                            ("Noodles", (("No. 1  Eel", "$9"), ("No. 2  Pork", "$8"), ("No. 3  Greens", "$7"), ("No. 4  Ask", "$?"), ("Egg on top", "$1")), "slurp"))):
        im, d, k = big(180, 270, (26, 30, 30))
        im = Image.fromarray(np.clip(np.asarray(im, np.float32) + 9 * noise(540, 360, (4, 40))[..., None], 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        centre(d, 180, 22, head, SCR(96), ((236, 190, 90), chalk, (228, 130, 110))[i])
        d.line([(40, 128), (320, 124)], fill=chalk, width=4)
        for j, (a, b) in enumerate(rows):
            d.text((34, 150 + j * 58), a, font=CHALK(26), fill=chalk); d.text((328, 150 + j * 58), b, font=CHALK(26), fill=(236, 190, 90), anchor="ra")
        centre(d, 180, 474, foot, fitted(HAND, foot, 310, 40), chalk)
        s.add(f"chalk{i}", aged(small(im), 0.2, 0))
    im, d, k = big(150, 210, (230, 220, 194))
    d.rectangle([12, 12, 288, 408], outline=(120, 30, 26), width=4)
    centre(d, 150, 26, "Bill of Fare", BOD(50, 1), (120, 30, 26))
    for j in range(11):
        y = 104 + j * 26
        d.line([(34, y), (34 + rng.integers(90, 170), y)], fill=(70, 58, 50), width=5); d.line([(240, y), (268, y)], fill=(70, 58, 50), width=5)
    s.add("menu.card", aged(small(im), 0.3, 0))
    im, d, k = big(150, 110, (34, 32, 30))                       # price tickets
    for i, t in enumerate(("$2", "$5", "99¢", "$14", "$40", "3 for $1")):
        x, y = 6 + (i % 3) * 98, 6 + (i // 3) * 106
        d.rectangle([x, y, x + 90, y + 98], fill=((232, 224, 200), (230, 194, 70), (232, 224, 200))[i % 3]); centre(d, x + 45, y + 18, t, fitted(DIN, t, 80, 64), (150, 26, 22))
    s.add("tickets", small(im))
    # newspaper for the windows of dead shops
    im, d, k = big(220, 300, (188, 178, 150))
    centre(d, 220, 14, "The Evening Tide", BOD(56), (44, 40, 38)); d.line([(16, 84), (424, 84)], fill=(44, 40, 38), width=3)
    centre(d, 220, 94, "RAIN EXPECTED", fitted(BOD, "RAIN EXPECTED", 400, 62), (44, 40, 38)); d.rectangle([20, 176, 206, 320], fill=(110, 102, 90))
    for c in range(2):
        for y in range(176 if c else 334, 580, 13):
            d.line([(20 + c * 204, y), (20 + c * 204 + rng.integers(150, 188), y)], fill=(106, 98, 86), width=5)
    s.add("newspaper", aged(small(im), 0.6, 0.2))
    # shop floor and awning cloth
    for name, a, b in (("floor.black", (196, 188, 168), (34, 32, 32)), ("floor.red", (200, 190, 166), (120, 32, 26)), ("floor.green", (176, 180, 150), (52, 86, 68))):
        im, d, k = big(200, 200, a)
        for i in range(8):
            for j in range(8):
                c = np.array(a if (i + j) % 2 else b) * rng.uniform(0.86, 1.08)
                d.rectangle([i * 50, j * 50, i * 50 + 48, j * 50 + 48], fill=tuple(int(min(255, z)) for z in c))
        s.add(name, aged(small(im), 0.25, 0))
    im, d, k = big(200, 200, (70, 44, 28))
    for i in range(8):
        c = np.array((104, 68, 42)) * rng.uniform(0.7, 1.15); d.rectangle([0, i * 50, 400, i * 50 + 47], fill=tuple(int(z) for z in c))
        x = int(rng.integers(0, 400)); d.line([(x, i * 50), (x, i * 50 + 47)], fill=(40, 24, 16), width=3)
    a = np.asarray(im, np.float32) * (1 + 0.09 * noise(400, 400, (1, 26)))[..., None]
    s.add("floor.boards", aged(small(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))), 0.25, 0))
    for name, a, b, nn in (("cloth.green", (28, 74, 52), (206, 196, 164), 10), ("cloth.red", (142, 28, 24), (208, 198, 168), 10), ("cloth.navy", (24, 38, 74), (204, 198, 178), 8), ("cloth.black", (30, 30, 32), (198, 186, 150), 12), ("cloth.plum", (92, 24, 30), (84, 20, 26), 8), ("cloth.teal", (22, 80, 84), (18, 70, 74), 8), ("cloth.orange", (184, 92, 34), (170, 80, 28), 8)):
        im, d, k = big(320, 120, a)
        for i in range(0, nn * 2, 2):
            d.rectangle([i * 640 / nn / 2, 0, (i + 1) * 640 / nn / 2, 240], fill=b)
        a_ = np.asarray(im, np.float32) * (1 + 0.05 * noise(240, 640, 0.8) + 0.10 * np.clip(noise(240, 640, (60, 3)), -2, 0.3) + 0.08 * noise(240, 640, 26))[..., None]
        y = np.linspace(0, 1, 240)[:, None, None]
        a_ *= 1 - 0.28 * y ** 3                                  # wet and green along the bottom
        s.add(name, small(Image.fromarray(np.clip(a_, 0, 255).astype(np.uint8))))
    lin = lambda c: tuple(255 * (12.92 * v if v < 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055) for v in c)
    for n, c in dict(green=(0.022, 0.075, 0.042), oxblood=(0.115, 0.014, 0.012), navy=(0.016, 0.030, 0.075), black=(0.017, 0.016, 0.016), cream=(0.42, 0.35, 0.22)).items():
        a = np.array(lin(c), np.float32) * (1 + 0.05 * noise(40, 330, (9, 1.2)) + 0.05 * noise(40, 330, 14) + 0.02 * noise(40, 330, 0.8))[..., None]
        s.add("board." + n, Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    for n, c in CHIPS.items():                                   # colour chips: brushed, not flat
        a = np.array(c, np.float32) * (1 + 0.05 * noise(44, 44, (1.2, 9)) + 0.03 * noise(44, 44, 1))[..., None]
        s.add("chip." + n, Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))


def paint():
    s = Sheet()
    posters(s); goods(s); cards(s)
    return s.lay(ART / "shops_paint.png")


# ---------------------------------------------------------------- lit
def tubes(w, h, color, across=True, gap=0.5, age=0.25):
    """Opal plastic with fluorescent tubes behind it: bright bands, one end tired, dead flies along the bottom."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (y / h, x / w) if across else (x / w, y / h)
    n = max(1, round((h if across else w) / (110 * gap * 2)))
    band = 0.84 + 0.16 * np.cos((u * n - 0.5) * 2 * np.pi)
    end = 1 - 0.45 * np.exp(-np.minimum(v, 1 - v) / 0.035)
    old = 1 + age * 0.25 * noise(h, w, w / 6)
    a = np.array(color, np.float32) * (band * end * old)[..., None]
    a *= (1 - age * 0.5 * np.clip(noise(h, w, (h / 4, 2)) - 1, 0, 1.5) * 0.4)[..., None]
    for _ in range(int(w * h / 9000)):
        px, py = rng.integers(3, w - 3), int(h - 3 - abs(rng.normal(0, h * 0.02)))
        a[max(0, py - 1):py + 1, px - 1:px + 2] *= 0.35
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def lit():
    s = Sheet(back=(0, 0, 0))
    warm, cold, amber = (255, 226, 176), (214, 236, 255), (255, 176, 74)
    for name, c in (("opal.warm", warm), ("opal.cold", cold), ("opal.amber", amber), ("opal.red", (214, 34, 22)), ("opal.green", (56, 176, 96)), ("opal.teal", (40, 170, 170)), ("opal.blue", (60, 110, 220))):
        s.add(name, tubes(420, 110, c))
    s.add("opal.tall", tubes(110, 420, warm, False))
    s.add("opal.tallcold", tubes(110, 420, cold, False))
    # the board over a noodle counter, and the diner's
    im = tubes(840, 180, (255, 240, 214)); d = ImageDraw.Draw(im)
    for i, (n, t, p, c) in enumerate((("1", "EEL", "$9", (70, 36, 20)), ("2", "PORK", "$8", (150, 60, 34)), ("3", "GREENS", "$7", (60, 110, 40)), ("4", "ASK", "$?", (90, 80, 70)), ("5", "PRAWN", "$10", (214, 90, 50)), ("6", "PLAIN", "$5", (214, 180, 110)))):
        x = 8 + i * 139
        d.rectangle([x, 8, x + 130, 172], outline=(150, 26, 20), width=3)
        d.ellipse([x + 18, 40, x + 112, 104], fill=(150, 26, 20)); d.ellipse([x + 25, 44, x + 105, 92], fill=(214, 160, 84))
        for q in range(7):
            d.arc([x + 30 + q * 5, 50 + q % 3 * 5, x + 80 + q * 3, 84 + q % 2 * 5], 10 + q * 30, 220 + q * 30, fill=(250, 226, 160), width=3)
        for q in range(4):
            a, b = x + 44 + rng.integers(0, 40), 54 + rng.integers(0, 24); d.ellipse([a, b, a + 14, b + 9], fill=c)
        d.text((x + 8, 8), n, font=FUT(26), fill=(150, 26, 20)); d.text((x + 8, 128), t, font=fitted(DIN, t, 66, 40), fill=(40, 26, 22)); d.text((x + 124, 128), p, font=DIN(40), fill=(150, 26, 20), anchor="ra")
    s.add("menu.noodle", im)
    im = tubes(840, 150, (255, 226, 176)); d = ImageDraw.Draw(im)
    rows = ((("EGGS ANY WAY", "$4"), ("EGGS OUR WAY", "$3"), ("HOT CAKES", "$4")), (("PATTY MELT", "$6"), ("CLUB, LESS ONE", "$5"), ("CHOWDER", "$5")), (("PIE", "$3"), ("PIE, WARM", "$3.50"), ("COFFEE", "$1")))
    for c, col in enumerate(rows):
        for r, (a, b) in enumerate(col):
            d.text((24 + c * 276, 14 + r * 42), a, font=fitted(DIN, a, 176, 42), fill=(40, 24, 20)); d.text((256 + c * 276, 14 + r * 42), b, font=DIN(42), fill=(160, 30, 22), anchor="ra")
        if c:
            d.line([(4 + c * 276, 8), (4 + c * 276, 142)], fill=(160, 30, 22), width=3)
    s.add("menu.diner", im)
    # the back bar: bottles against a lit glass, each colour burning
    H, W = 200, 720
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.array((255, 170, 78), np.float32) * (0.30 + 0.62 * np.exp(-((y - 96) % 100 / 60)))[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for base in (98, 196):
        q = 4
        while q < W - 26:
            w, h = int(rng.integers(15, 24)), int(rng.integers(58, 84)); c = np.array([(236, 120, 24), (90, 170, 60), (250, 200, 120), (200, 50, 20), (250, 236, 210), (120, 60, 20), (60, 150, 160)][rng.integers(7)], np.float32)
            for i in range(w):
                u = (i + 0.5) / w; v = 0.35 + 0.65 * math.sin(math.pi * u) ** 0.7
                f = tuple(int(z * v) for z in c); d.line([(q + i, base - h * 0.62), (q + i, base)], fill=f)
                if 0.33 < u < 0.67:
                    d.line([(q + i, base - h), (q + i, base - h * 0.6)], fill=f)
            d.rectangle([q + 1, base - h * 0.44, q + w - 2, base - h * 0.14], fill=(40, 26, 18) if rng.random() < 0.5 else (190, 160, 110))
            d.rectangle([q + w * 0.3, base - h - 3, q + w * 0.7, base - h + 4], fill=(20, 14, 10))
            q += w + int(rng.integers(2, 7))
        d.rectangle([0, base, W, base + 4], fill=(30, 16, 8))
    s.add("backbar", im)
    # fridge of drinks
    im, d, k = big(150, 300, (190, 214, 226))
    for r in range(5):
        base = 116 + r * 118; q = 8
        d.rectangle([0, base, 300, base + 6], fill=(120, 134, 140))
        c = [(190, 40, 30), (220, 150, 40), (50, 130, 70), (230, 230, 226), (110, 60, 30), (40, 80, 150)][rng.integers(6)]
        while q < 270:
            if rng.random() < 0.3:
                c = [(190, 40, 30), (220, 150, 40), (50, 130, 70), (230, 230, 226), (110, 60, 30), (40, 80, 150)][rng.integers(6)]
            if rng.random() > 0.08:
                for i in range(24):
                    v = 0.45 + 0.6 * math.sin(math.pi * (i + 0.5) / 24); f = tuple(int(min(255, z * v)) for z in c)
                    d.line([(q + i, base - 62), (q + i, base)], fill=f)
                    if 7 < i < 17:
                        d.line([(q + i, base - 88), (q + i, base - 58)], fill=f)
                d.rectangle([q + 2, base - 44, q + 21, base - 16], fill=(236, 230, 214))
            q += 29
    s.add("fridge", small(im))
    # washing machine and dryer fronts are modelled; this is the lit panel over them
    im = tubes(420, 70, (230, 240, 250)); d = ImageDraw.Draw(im)
    for i in range(6):
        d.text((12 + i * 68, 8), str(i + 1), font=FUT(40), fill=(24, 60, 110)); d.text((38 + i * 68, 24), "$1.25", font=DIN(17), fill=(160, 30, 22))
    s.add("panel.wash", im)
    # jukebox, clock, sign words that light from behind
    im, d, k = big(150, 220, (30, 10, 8))
    d.rounded_rectangle([6, 6, 294, 460], 140, fill=(255, 150, 40)); d.rounded_rectangle([34, 36, 266, 460], 116, fill=(190, 24, 30)); d.rounded_rectangle([60, 64, 240, 460], 90, fill=(255, 214, 140))
    for i in range(6):
        d.rectangle([76, 170 + i * 26, 224, 190 + i * 26], fill=(250, 244, 226)); d.line([(84, 180 + i * 26), (84 + rng.integers(60, 130), 180 + i * 26)], fill=(60, 30, 30), width=5)
    d.rectangle([40, 336, 260, 440], fill=(50, 14, 10))
    for i in range(10):
        d.rectangle([50 + i * 21, 346, 58 + i * 21, 430], fill=(255, 170, 60))
    s.add("jukebox", small(im))
    im, d, k = big(230, 230, (255, 232, 184))
    for i in range(60):
        a = i * math.pi / 30; r = 200 if i % 5 else 176
        d.line([(230 + r * math.sin(a), 230 - r * math.cos(a)), (230 + 214 * math.sin(a), 230 - 214 * math.cos(a))], fill=(26, 20, 18), width=3 if i % 5 else 10)
    for i, t in ((12, "12"), (3, "3"), (6, "6"), (9, "9")):
        a = i * math.pi / 6; d.text((230 + 140 * math.sin(a), 230 - 140 * math.cos(a)), t, font=FUT(64), fill=(26, 20, 18), anchor="mm")
    s.add("clock.lit", small(im))
    im = tubes(300, 230, (255, 236, 200)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 300, 74], fill=(170, 26, 20)); centre(d, 150, 8, "OPEN LATE", fitted(DIN, "OPEN LATE", 270, 70), (255, 240, 210))
    centre(d, 150, 84, "COLD BEER", fitted(DIN, "COLD BEER", 270, 80), (24, 50, 110)); centre(d, 150, 156, "WARM ADVICE", fitted(DIN, "WARM ADVICE", 270, 70), (170, 26, 20))
    s.add("box.liquor", im)
    im = tubes(300, 230, (225, 240, 255)); d = ImageDraw.Draw(im)
    centre(d, 150, 14, "WASH", fitted(FUT, "WASH", 270, 84), (24, 60, 120)); centre(d, 150, 106, "$1.25", FUT(60), (170, 26, 20)); centre(d, 150, 172, "dry it and see", SCR(48), (24, 60, 120))
    s.add("box.wash", im)
    im = tubes(200, 200, (225, 240, 255)); d = ImageDraw.Draw(im)
    centre(d, 100, 10, "CASH", DIN(96), (24, 60, 110)); centre(d, 100, 104, "MACHINE", DIN(56), (24, 60, 110)); centre(d, 100, 160, "sometimes", GIL(26, 2), (170, 26, 20))
    s.add("box.cash", im)
    im = tubes(200, 300, (255, 232, 190)); d = ImageDraw.Draw(im)
    centre(d, 100, 14, "ROOMS", fitted(FUT, "ROOMS", 180, 60), (120, 24, 20)); centre(d, 100, 92, "$38", FUT(76), (30, 26, 26)); centre(d, 100, 190, "HOT WATER", fitted(DIN, "HOT WATER", 180, 50), (120, 24, 20)); centre(d, 100, 244, "most mornings", GIL(26, 2), (30, 26, 26))
    s.add("box.rooms", im)
    # paper lantern, lamp shade, dark television
    y, x = np.mgrid[0:140, 0:140].astype(np.float32)
    a = np.array((255, 74, 30), np.float32) * (0.45 + 0.55 * np.exp(-((y - 76) / 60) ** 2))[..., None] * (1 - 0.25 * (y % 12 < 2))[..., None]
    s.add("lantern", Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    a = np.array((255, 196, 110), np.float32) * (0.5 + 0.5 * (y / 140))[..., None]
    s.add("shade", Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    im = shade(180, 130, (40, 70, 110), (90, 130, 160)); d = ImageDraw.Draw(im); d.ellipse([110, 20, 150, 60], fill=(220, 226, 220)); d.rectangle([0, 92, 180, 130], fill=(26, 40, 60))
    s.add("tv", im)
    for n, c in dict(white=(255, 236, 206), cold=(214, 236, 255), amber=(255, 170, 70), red=(255, 40, 24), green=(60, 255, 130), blue=(70, 130, 255), black=(4, 4, 4)).items():
        s.add("chip." + n, Image.new("RGB", (30, 30), c))
    return s.lay(ART / "shops_lit.png")


# ---------------------------------------------------------------- cut
CAPS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789&'.,-/$!"
LOW = "abcdefghijklmnopqrstuvwxyz"
STYLES = dict(                                             # maker, cap height in px, characters, ink, shade, shade offset
    gilt=(lambda z: COP(z, 2), 82, CAPS, (214, 168, 78), (18, 14, 12), (0.055, 0.055)),
    block=(lambda z: FUT(z, 4), 84, CAPS, (232, 218, 182), (20, 16, 16), (0.06, 0.05)),
    cream=(lambda z: FUT(z, 2), 78, CAPS, (228, 212, 172), None, None),
    slab=(lambda z: CLA(z, 7), 78, CAPS, (150, 26, 20), (34, 20, 16), (0.05, 0.05)),
    black=(lambda z: FUT(z, 4), 84, CAPS, (18, 14, 14), None, None),
    red=(lambda z: DIN(z), 84, CAPS, (164, 22, 16), None, None),
    script=(lambda z: SCR(z, 1), 78, CAPS + LOW, (236, 222, 186), None, None),
    inline=(lambda z: PHO(z, 0), 82, CAPS, (222, 172, 80), None, None),
    leaf=(lambda z: COP(z, 2), 40, CAPS, (210, 170, 84), (20, 16, 14), (0.05, 0.05)),
    small=(lambda z: GIL(z, 1), 36, CAPS + LOW, (226, 220, 204), None, None))


def solidify(rgb, a):
    """Carry the ink's colour out past its edge, and soften the edge evenly, so a hard cut at one half stays smooth."""
    i = distance_transform_edt(a < 0.5, return_distances=False, return_indices=True)
    rgb = rgb[i[0], i[1]]
    d = distance_transform_edt(a >= 0.5) - distance_transform_edt(a < 0.5)
    return np.dstack([np.clip(rgb, 0, 255), np.clip(0.5 + d / 5.0, 0, 1) * 255]).astype(np.uint8)


def alphabet(s, style):
    make, cap, chars, ink, dark, off = STYLES[style]
    K = 3
    f = make(100)
    top = f.getbbox("H", anchor="ls")[1]
    f = make(round(100 * cap * K / -top))
    top = -f.getbbox("H", anchor="ls")[1]                 # cap height in the drawing
    out = {}
    for c in chars:
        x0, y0, x1, y1 = f.getbbox(c, anchor="ls")
        m = 4 * K
        sx, sy = (round(off[0] * top), round(off[1] * top)) if off else (0, 0)
        w, h = x1 - x0 + 2 * m + sx, y1 - y0 + 2 * m + sy
        face = Image.new("L", (w, h), 0); ImageDraw.Draw(face).text((m - x0, m - y0), c, font=f, fill=255, anchor="ls")
        F_ = np.asarray(face, np.float32) / 255
        lit_ = np.array(ink, np.float32) * (1 + 0.10 * noise(h, w, (1.5, 14)) * (0.6 if style in ("black", "red") else 1.0))[..., None]
        if style == "gilt" or style == "leaf" or style == "inline":     # leaf: laid in squares, brightest at the top
            lit_ *= (1.12 - 0.34 * np.linspace(0, 1, h))[:, None, None]
        rgb, a = lit_, F_
        if dark:
            S_ = np.zeros_like(F_)
            for t in np.linspace(0, 1, 6):
                S_ = np.maximum(S_, np.roll(np.roll(F_, round(sy * t), 0), round(sx * t), 1))
            rgb = np.array(dark, np.float32) * (1 - F_[..., None]) + lit_ * F_[..., None]
            a = np.maximum(F_, S_)
        if style not in ("small", "leaf"):                # flakes that have come away
            hole = noise(h, w, 2.2 * K) + 0.6 * noise(h, w, 0.8 * K)
            a = np.where(hole > 3.25, 0, a)
        q = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), "RGBA").resize((max(2, w // K), max(2, h // K)), Image.BOX)
        b = np.asarray(q, np.float32)
        s.add(f"{style}:{c}", Image.fromarray(solidify(b[..., :3], b[..., 3] / 255), "RGBA"))
        out[c] = [round((x0 - m) / top, 4), round(-(y1 + m + sy) / top, 4), round(w / top, 4), round(h / top, 4), round(f.getlength(c) / top, 4)]
    kern = {}
    for a in chars:
        for b in chars:
            k = (f.getlength(a + b) - f.getlength(a) - f.getlength(b)) / top
            if abs(k) > 0.004:
                kern[a + b] = round(k, 4)
    return dict(glyphs=out, kern=kern)


def ghost(name, s, w, h, draw, seed_scale=1.0):
    """An advert painted on brick long ago: what the weather left of it."""
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); draw(ImageDraw.Draw(im), w * 2, h * 2)
    b = np.asarray(im.resize((w, h), Image.BOX), np.float32)
    y, x = np.mgrid[0:h, 0:w]
    m = w / 4.6                                            # pixels in a metre: courses of 75 mm, bricks of 225
    row = np.floor(y / (0.075 * m)); mortar = (np.minimum(y % (0.075 * m), (0.075 * m) - y % (0.075 * m)) < 0.0055 * m) | (np.abs((x + (row % 2) * 0.1125 * m) % (0.225 * m)) < 0.010 * m)
    each = rng.random((int(row.max()) + 2, int(w / (0.225 * m)) + 3))[row.astype(int), ((x + (row % 2) * 0.1125 * m) // (0.225 * m)).astype(int)]
    edge = np.clip(1 - np.minimum.reduce([x, y, w - x, h - y]) / (0.10 * w), 0, 1)
    worn = 0.9 * edge + 0.75 * noise(h, w, 34 * seed_scale) + 0.6 * noise(h, w, 5) + 0.35 * noise(h, w, (12, 1.5)) + 2.6 * (each > 0.86) + 1.1 * mortar
    a = np.where(worn > 0.95, 0, b[..., 3] / 255)
    rgb = b[..., :3] * (0.66 + 0.10 * noise(h, w, 9) + 0.12 * (each - 0.5))[..., None]
    s.add(name, Image.fromarray(solidify(rgb, gaussian_filter(a, 0.5)), "RGBA"))


def cutouts(s):
    cream, red, blue, black = (206, 190, 150, 255), (138, 40, 30, 255), (34, 56, 84, 255), (24, 22, 22, 255)

    def soap(d, w, h):
        d.rectangle([0, 0, w, h], fill=blue); d.rectangle([20, 20, w - 20, h - 20], outline=cream, width=14)
        centre(d, w / 2, 60, "BRINE & SON'S", FUT(92), cream, 0.05)
        centre(d, w / 2, 226, "SEA SOAP", fitted(CLA, "SEA SOAP", w * 0.86, 260), cream)
        d.rectangle([60, 480, w - 60, 590], fill=red); centre(d, w / 2, 492, "WASHES MOST THINGS", fitted(FUT, "WASHES MOST THINGS", w * 0.82, 84), cream)
        centre(d, w / 2, 620, "Sold everywhere there is a shop", SCR(80), cream)

    def tyres(d, w, h):
        d.rectangle([0, 0, w, h], fill=cream); d.ellipse([w * 0.52, 90, w * 0.52 + 560, 650], fill=black); d.ellipse([w * 0.52 + 120, 210, w * 0.52 + 440, 530], fill=cream); d.ellipse([w * 0.52 + 200, 290, w * 0.52 + 360, 450], fill=red)
        d.text((50, 44), "GULL", font=fitted(DIN, "GULL", w * 0.42, 320), fill=red); d.text((50, 340), "TIRES", font=fitted(DIN, "TIRES", w * 0.42, 300), fill=black)
        d.text((50, 630), "GRIP. MOSTLY.", font=fitted(FUT, "GRIP. MOSTLY.", w * 0.42, 74), fill=black)

    def coal(d, w, h):
        d.rectangle([0, 0, w, h], fill=black); d.polygon([(w / 2, 40), (w - 60, 260), (60, 260)], fill=red); centre(d, w / 2, 130, "OTIS PLUMB", FUT(96), cream)
        centre(d, w / 2, 290, "COAL", fitted(DIN, "COAL", w * 0.8, 420), cream); centre(d, w / 2, 610, "ICE IN SUMMER", FUT(90), cream, 0.04)
    ghost("ghost.soap", s, 460, 380, soap); ghost("ghost.tires", s, 500, 370, tyres); ghost("ghost.coal", s, 380, 370, coal)
    # stickers and door plates
    def tag(name, w, h, draw):
        im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); draw(ImageDraw.Draw(im)); b = np.asarray(im.resize((w, h), Image.BOX), np.float32); s.add(name, Image.fromarray(solidify(b[..., :3], b[..., 3] / 255), "RGBA"))

    def st1(d): d.ellipse([4, 4, 155, 155], fill=(200, 160, 40, 255)); d.ellipse([16, 16, 143, 143], outline=black, width=4); centre(d, 80, 34, "HARBOUR", GIL(24), black); centre(d, 80, 60, "GUARD", FUT(34), black); centre(d, 80, 104, "we drive by", GIL(18, 2), black)
    def st2(d): d.rounded_rectangle([4, 4, 195, 115], 14, fill=(226, 220, 204, 255)); d.rectangle([4, 24, 195, 48], fill=blue); centre(d, 100, 56, "CASH BEST", FUT(30), black); centre(d, 100, 88, "cards if we must", GIL(18, 2), black)
    def st3(d): d.rounded_rectangle([4, 4, 155, 75], 8, fill=(24, 74, 56, 255)); centre(d, 80, 12, "PUSH", FUT(46), (226, 220, 204, 255), 0.05)
    def st4(d): d.rounded_rectangle([4, 4, 155, 75], 8, fill=(140, 28, 24, 255)); centre(d, 80, 12, "PULL", FUT(46), (226, 220, 204, 255), 0.05)
    def st5(d): d.polygon([(100, 4), (195, 170), (4, 170)], fill=(220, 180, 40, 255)); centre(d, 100, 62, "GUARD", FUT(26), black); centre(d, 100, 92, "GOOSE", FUT(32), black); centre(d, 100, 132, "on premises", GIL(20), black)
    tag("sticker.guard", 80, 80, st1); tag("sticker.cash", 100, 60, st2); tag("sticker.push", 80, 40, st3); tag("sticker.pull", 80, 40, st4); tag("sticker.goose", 100, 88, st5)
    # torn posters: what is left after somebody pulled
    for i, (c, t) in enumerate((((206, 196, 170), "GRAND RE"), ((196, 84, 40), "TONIG"), ((214, 180, 70), "FINAL W"))):
        w, h = 200, 230
        im = Image.new("RGB", (w * 2, h * 2), c); d = ImageDraw.Draw(im); d.text((14, 20), t, font=DIN(120), fill=(34, 30, 30)); d.rectangle([14, 160, 380, 300], fill=((60, 90, 100), (30, 28, 34), (150, 34, 28))[i]); d.text((14, 320), "one night on", font=GIL(44), fill=(34, 30, 30))
        b = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32)
        y, x = np.mgrid[0:h, 0:w]
        n = 0.16 * noise(h, w, 22) + 0.03 * noise(h, w, 3)
        keep = [(x / w + n < 0.75 + 0.3 * (y / h < 0.4)) & (y / h + n > 0.03), (y / h * 0.8 + x / w * 0.5 + n < 0.85), (np.abs(x / w - 0.5) + n < 0.36) | (y / h + n < 0.3)][i]
        rim = distance_transform_edt(keep) < 3.5
        b = np.where(rim[..., None], (224, 218, 204), b) * (1 + 0.06 * noise(h, w, 12))[..., None]      # white core of torn paper
        s.add(f"torn{i}", Image.fromarray(solidify(b, keep.astype(np.float32)), "RGBA"))
    # tags on shutters
    for i, (t, c) in enumerate((("moth", (40, 120, 130)), ("NOPE", (30, 28, 30)), ("eel 4", (150, 40, 70)), ("dry?", (196, 192, 180)))):
        w, h = 190, 90
        im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = fitted(lambda z: font("MarkerFelt.ttc", z, 1), t, 350, 150)
        d.text((190, 90), t, font=f, fill=c + (255,), anchor="mm")
        d.line([(20, 160), (120, 150), (360, 166)], fill=c + (255,), width=7)
        for _ in range(5):
            x, y = rng.integers(50, 330), rng.integers(100, 130); d.line([(x, y), (x, y + rng.integers(14, 46))], fill=c + (255,), width=5)
        b = np.asarray(im.rotate((3, -4, 6, 2)[i], Image.BICUBIC).resize((w, h), Image.BOX), np.float32)
        s.add(f"tag{i}", Image.fromarray(solidify(b[..., :3], b[..., 3] / 255), "RGBA"))
    # whitewash wiped over the glass of a dead shop
    w, h = 330, 220
    y, x = np.mgrid[0:h, 0:w]
    a = np.zeros((h, w))
    for row in range(4):                                   # an arm going round and round, a rag nearly dry at the end of each pass
        for col in range(9):
            cx, cy, r, t = (col + 0.5) * w / 9 + rng.uniform(-6, 6), (row + 0.5) * h / 4 + rng.uniform(-6, 6), rng.uniform(22, 34), rng.uniform(7, 12)
            dx, dy = x - cx, (y - cy) * 1.1; d_, th = np.hypot(dx, dy), np.arctan2(dy, dx); start = rng.uniform(-3.1, 3.1)
            turn = ((th - start) / (2 * np.pi)) % 1.0
            band = np.clip(1.6 - np.abs(d_ - r * (0.86 + 0.24 * turn)) / t * 1.6, 0, 1) * (1.05 - 0.55 * turn)
            a = np.maximum(a, band * (0.88 + 0.16 * np.sin(d_ * 2.1 + row)))
    a = np.clip(a * 1.05 - 0.08 + 0.05 * noise(h, w, 2.0), 0, 1)
    b = np.array((186, 184, 172), np.float32) * (0.9 + 0.1 * noise(h, w, 3))[..., None]
    s.add("whitewash", Image.fromarray(solidify(b, gaussian_filter(np.clip(a, 0, 1), 0.7)), "RGBA"))
    # leaves and petals for the florist, a gull, a hand
    for n, c in (("leaf", (44, 84, 40)), ("bloom", (190, 50, 60)), ("bloom2", (226, 200, 120)), ("bloom3", (206, 190, 200))):
        w = 70; im = Image.new("RGBA", (w * 4, w * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im); k = w * 2
        for a in np.arange(0, 360, 51 if n != "leaf" else 72):
            r = math.radians(a + rng.uniform(-9, 9)); q = [(k + math.cos(r + t) * k * u, k + math.sin(r + t) * k * u) for t, u in ((0, 0.05), (0.42, 0.55), (0.25, 0.86), (0, 0.97), (-0.25, 0.86), (-0.42, 0.55))]
            v = rng.uniform(0.7, 1.2); d.polygon(q, fill=tuple(int(min(255, z * v)) for z in c) + (255,)); d.line([(k, k), q[3]], fill=tuple(int(z * 0.6) for z in c) + (255,), width=4)
        if n != "leaf":
            d.ellipse([k - 26, k - 26, k + 26, k + 26], fill=(120, 80, 20, 255))
        b = np.asarray(im.resize((w, w), Image.BOX), np.float32); s.add(n, Image.fromarray(solidify(b[..., :3], b[..., 3] / 255), "RGBA"))


def cut():
    s = Sheet("RGBA", (0, 0, 0, 0), 2)
    type_ = {k: alphabet(s, k) for k in STYLES}
    cutouts(s)
    where = s.lay(ART / "shops_cut.png")
    for k, t in type_.items():
        for c, g in t["glyphs"].items():
            t["glyphs"][c] = where.pop(f"{k}:{c}")[:4] + g
    return where, type_


if __name__ == "__main__":
    todo = sys.argv[1:] or ["paint", "lit", "cut"]
    book = json.loads(BOOK.read_text()) if BOOK.exists() else {}
    for t in todo:
        if t == "cut":
            book["cut"], book["type"] = cut()
        else:
            book[t] = globals()[t]()
    BOOK.write_text(json.dumps(book))
