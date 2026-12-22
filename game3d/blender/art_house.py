"""Pictures for the auditorium: python3 blender/art_house.py [name...]. Writes art/house_*.png"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from art import ART, font, noise, scan  # noqa: E402

HAND = "Bradley Hand Bold.ttf"
rng = np.random.default_rng(14)


def save(a, name):
    a = np.asarray(a, np.float32)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ART / ("house_" + name + ".png"))


def spaced(d, cx, y, text, f, size, ink, gap=0.09, index=0):
    ff = font(f, size, index)
    g = size * gap
    x = cx - (sum(ff.getlength(c) + g for c in text) - g) / 2
    for c in text:
        d.text((x, y), c, font=ff, fill=ink)
        x += ff.getlength(c) + g


def brushed(w, h, base, amount=0.07):
    s = np.repeat(rng.normal(size=(h, 1)), w, 1) * 0.5 + noise(h, w, (0.6, 14), False) * 0.7
    blot = noise(h, w, 30, False)
    return np.array(base)[None, None] * (1 + amount * s + 0.06 * blot)[..., None]


def plates():
    """Seat numbers 1 to 24, then row letters: 8 across, 5 down, 256 px a cell. Black wax in engraved brass."""
    W, H, S = 2048, 1280, 256
    a = brushed(W, H, (196, 146, 72))
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    names = [str(k) for k in range(1, 25)] + list("ABCDEFGHJKLMN")
    for i, t in enumerate(names):
        cx, cy = (i % 8 + 0.5) * S, (i // 8 + 0.5) * S
        d.text((cx, cy + 4), t, font=font("Futura.ttc", 150 if len(t) == 1 else 132), fill=255, anchor="mm")
        d.ellipse([cx - 112, cy - 112, cx + 112, cy + 112], outline=150, width=6)
    k = np.asarray(m.filter(ImageFilter.GaussianBlur(1.6)), np.float32)[..., None] / 255
    wear = np.clip(0.93 + 0.12 * noise(H, W, 9, False), 0.6, 1)[..., None]
    a = a * (1 - k * wear) + np.array([26, 19, 12]) * k * wear
    lip = np.roll(k, (3, 3), (0, 1))
    save(a + 40 * np.clip(lip - k, 0, 1), "plates")


def b14():
    W, H = 1000, 460
    a = brushed(W, H, (206, 156, 80), 0.08)
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([26, 26, W - 26, H - 26], 40, outline=220, width=7)
    d.rounded_rectangle([42, 42, W - 42, H - 42], 28, outline=130, width=3)
    spaced(d, W / 2, 84, "B14", "Futura.ttc", 260, 255, 0.10)
    k = np.asarray(m.filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255
    y, x = np.mgrid[0:H, 0:W]
    rub = np.exp(-((x / W - 0.42) ** 2 / 0.05 + (y / H - 0.55) ** 2 / 0.12))[..., None]   # polished by one thumb
    a = a * (1 + 0.16 * rub)
    k = k * (1 - 0.35 * rub * np.clip(0.5 + 0.5 * noise(H, W, 16, False), 0, 1)[..., None])
    save(a * (1 - k) + np.array([28, 20, 12]) * k, "b14")


def glass():
    """Lit alabaster: white hot low down where the lamp sits, honey at the tips, veined."""
    W, H = 256, 512
    y, x = np.mgrid[0:H, 0:W] / np.array([H, W]).reshape(2, 1, 1)
    v = 1 - y
    hot = np.exp(-((v - 0.30) / 0.30) ** 2)
    edge = 1 - 0.35 * (np.abs(x - 0.5) * 2) ** 3
    vein = 1 + 0.10 * noise(H, W, (22, 5), False) + 0.05 * noise(H, W, 2, False)
    k = np.clip((0.30 + 0.70 * hot) * edge * vein, 0, 1)
    save(np.dstack([255 * k ** 0.45, 255 * 0.86 * k ** 0.80, 255 * 0.66 * k ** 1.45]), "glass")


def velvet():
    """Seat plush: short pile stroked in soft patches, no streaks. Writes scans/own_plush."""
    N = 1024
    f, mid, big = noise(N, N, 0.9), noise(N, N, (10, 7)), noise(N, N, 60)
    hand = np.tanh(noise(N, N, (34, 22)) * 1.6)             # where a sleeve has pushed the pile the other way
    v = 0.60 + 0.030 * f + 0.012 * mid + 0.022 * big + 0.030 * hand
    scan("plush", np.repeat(v[..., None], 3, 2), 0.5 + 0.09 * f + 0.02 * mid, np.clip(0.84 + 0.04 * hand, 0, 1), 3)


def cover():
    W, H = 900, 1300
    im = Image.new("RGB", (W, H), (120, 20, 18))
    d = ImageDraw.Draw(im)
    gold, cream = (222, 178, 98), (240, 222, 184)
    cx, cy = W / 2, 760
    for k in range(19):
        a0, a1 = np.radians(180 + k * 180 / 19 + 1.6), np.radians(180 + (k + 1) * 180 / 19 - 1.6)
        r = 560 if k % 2 else 640
        d.polygon([(cx + q * np.cos(a), cy + q * np.sin(a)) for q, a in ((110, a0), (r, a0), (r, a1), (110, a1))], fill=gold if k % 2 else cream)
    d.rectangle([0, cy, W, H], fill=(28, 20, 18))
    d.pieslice([cx - 92, cy - 92, cx + 92, cy + 92], 180, 360, fill=cream)
    spaced(d, cx, 820, "THE MARLOW", "Futura.ttc", 98, gold, 0.06)
    spaced(d, cx, 960, "CLOSING NIGHT", "Futura.ttc", 56, cream, 0.14)
    spaced(d, cx, 1060, "FRIDAY, OCTOBER 2", "Futura.ttc", 36, cream, 0.14)
    spaced(d, cx, 1180, "1926", "Futura.ttc", 36, gold, 0.4)
    for i, w in ((24, 6), (40, 2)):
        d.rectangle([i, i, W - i, H - i], outline=gold, width=w)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32)
    fold = np.ones((H, W))
    fold[:, :30] = 0.86
    save(a * (fold * (1 + 0.03 * noise(H, W, 40, False) + 0.02 * noise(H, W, 1, False)))[..., None], "programme")


def inside():
    """The open middle of the programme: the evening, in the words of the running order."""
    W, H = 1800, 1300
    im = Image.new("RGB", (W, H), (226, 212, 180))
    d = ImageDraw.Draw(im)
    ink, red = (44, 34, 30), (120, 20, 18)
    spaced(d, 450, 130, "TONIGHT", "Futura.ttc", 84, red, 0.12)
    for i, (t, s) in enumerate((("7:00", "Doors"), ("7:45", "The feature"), ("9:19", "For Inez"), ("9:25", "Last dance"))):
        d.text((190, 330 + i * 130), t, font=font("Futura.ttc", 58), fill=ink)
        d.text((390, 330 + i * 130), s, font=font("Bodoni 72.ttc", 64), fill=ink)
    d.line([160, 950, 740, 950], fill=red, width=4)
    spaced(d, 450, 1000, "312 SEATS", "Futura.ttc", 50, ink, 0.14)
    spaced(d, 1350, 130, "THANK YOU", "Futura.ttc", 84, red, 0.12)
    for i, t in enumerate(("for the first kisses,", "the borrowed coats,", "the crying in the dark", "and the popcorn on the floor.", "", "Take a seat home with you.", "Bring your own spanner.")):
        d.text((1350, 340 + i * 88), t, font=font("Bodoni 72.ttc", 60, 1), fill=ink, anchor="mt")
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32)
    x = np.arange(W) / W
    a = a * (1 - 0.30 * np.exp(-((x - 0.5) / 0.018) ** 2))[None, :, None]
    save(a * (1 + 0.03 * noise(H, W, 60, False) + 0.012 * noise(H, W, 1, False))[..., None], "inside")


def board():
    """Face of the lighting desk: engraved scales, a strip of white tape written on by hand."""
    W, H = 2048, 1024
    im = Image.new("RGB", (W, H), (46, 46, 48))
    d = ImageDraw.Draw(im)
    pale = (190, 188, 180)
    X = [150 + i * 112 for i in range(12)]
    names = ["AISLE L", "AISLE R", "FANS L", "FANS R", "BOX 1", "BOX 2", "COVE", "OVAL", "BIG 1", "FOOTS", "TABS", "EXIT*"]
    for bank, y0 in ((0, 70), (1, 545)):
        for i, x in enumerate(X):
            for k in range(11):
                y = y0 + 40 + k * 28
                d.line([x - 34, y, x - (12 if k % 5 else 4), y], fill=pale, width=3 if k % 5 == 0 else 2)
                if k % 5 == 0:
                    d.text((x - 40, y), str(10 - k), font=font("Futura.ttc", 20), fill=pale, anchor="rm")
            d.rectangle([x - 5, y0 + 34, x + 5, y0 + 326], fill=(10, 10, 11))
        d.rounded_rectangle([92, y0 - 18, 1450, y0 + 344], 14, outline=(120, 118, 112), width=3)
        d.text((106, y0 - 48), "PRESET " + "AB"[bank], font=font("Futura.ttc", 24), fill=pale)
    d.rectangle([92, 436, 1450, 494], fill=(222, 216, 200))
    for x, t in zip(X, names):
        d.text((x, 465 + rng.uniform(-3, 3)), t, font=font(HAND, 23), fill=(24, 30, 74), anchor="mm")
    for i, t in enumerate(("A", "B", "HOUSE")):
        x = 1560 + i * 130
        for k in range(11):
            y = 120 + k * 34
            d.line([x - 44, y, x - (16 if k % 5 else 4), y], fill=pale, width=3 if k % 5 == 0 else 2)
        d.rectangle([x - 6, 112, x + 6, 468], fill=(10, 10, 11))
        d.text((x, 80), t, font=font("Futura.ttc", 30), fill=pale, anchor="mm")
    d.rounded_rectangle([1510, 560, 1980, 960], 16, outline=(120, 118, 112), width=3)
    d.text((1745, 600), "UPSTAIRS", font=font("Futura.ttc", 30), fill=pale, anchor="mm")
    for x, t in ((1630, "MIC"), (1860, "SPARE")):
        d.text((x, 905), t, font=font("Futura.ttc", 30), fill=pale, anchor="mm")
    d.rectangle([1520, 505, 1970, 548], fill=(222, 216, 200))
    d.text((1745, 527), "first one wins. don't race me", font=font(HAND, 30), fill=(120, 16, 16), anchor="mm")
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.7)), np.float32)
    save(a * (1 + 0.05 * noise(H, W, 30, False) + 0.03 * noise(H, W, 1, False))[..., None], "board")


def ribbon():
    """The wreath. They spelled her name with an S. Somebody has put that right with a marker."""
    W, H = 1600, 300
    base = np.ones((H, W, 3)) * np.array([198, 186, 160])
    base *= (1 + 0.03 * np.sin(np.arange(H) * 1.3)[:, None] + 0.03 * noise(H, W, (2, 30), False))[..., None]
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for y in (22, H - 22):
        d.line([0, y, W, y], fill=(170, 130, 60), width=8)
    f = font("Bodoni 72.ttc", 170, 0)
    x = 470
    for c in "INES":
        d.text((x, 54), c, font=f, fill=(150, 104, 36))
        x0, x = x, x + f.getlength(c) + 34
    p = [(x0 - 4, 84), (x0 + 118, 78), (x0 - 2, 222), (x0 + 128, 214)]
    for j in range(3):
        q = [(a + rng.uniform(-4, 4), b + rng.uniform(-4, 4)) for a, b in p]
        d.line(q, fill=(16, 14, 16), width=20, joint="curve")
        for a, b in q:
            d.ellipse([a - 10, b - 10, a + 10, b + 10], fill=(16, 14, 16))
    save(im.filter(ImageFilter.GaussianBlur(0.8)), "ribbon")


def label():
    W, H = 512, 200
    a = np.ones((H, W, 3)) * np.array([206, 196, 172])
    y, x = np.mgrid[0:H, 0:W]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).text((W / 2, H / 2), "I. REYES", font=font("Bodoni 72.ttc", 92, 1), fill=255, anchor="mm")
    k = np.asarray(m, np.float32)[..., None] / 255 * (0.75 + 0.25 * np.sign(np.sin(y * 1.6 + x * 0.8)))[..., None]
    a = a * (1 - k) + np.array([112, 24, 26]) * k
    save(a * (0.93 + 0.05 * np.sin(x * 1.5) * np.sin(y * 1.5) + 0.05 * noise(H, W, 20, False))[..., None], "label")


def cards():
    """Two staff cards for the tray: neither opens the projection stairs."""
    W, H = 1000, 640
    im = Image.new("RGB", (W * 2, H), (232, 226, 212))
    d = ImageDraw.Draw(im)
    for i, (n, r, c) in enumerate((("DENNY", "USHER", (128, 26, 22)), ("K. REYES", "HOUSE MANAGER", (34, 74, 66)))):
        x = i * W
        d.rectangle([x, 0, x + W, 150], fill=c)
        spaced(d, x + W / 2, 40, "THE MARLOW", "Futura.ttc", 64, (238, 222, 184), 0.12)
        d.text((x + 80, 250), n, font=font("Futura.ttc", 110), fill=(36, 32, 30))
        d.text((x + 80, 400), r, font=font("Futura.ttc", 50), fill=c)
        d.text((x + 80, 520), "STAFF. HAND IN AT CLOSE.", font=font("Futura.ttc", 34), fill=(96, 90, 84))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.7)), np.float32)
    save(a * (1 + 0.03 * noise(H, W * 2, 30, False))[..., None], "cards")


def tray():
    W, H = 1000, 160
    im = Image.new("RGB", (W, H), (214, 206, 186))
    ImageDraw.Draw(im).text((W / 2, H / 2), "ALL KEYS IN HERE. YES, YOURS.", font=font(HAND, 58), fill=(24, 30, 74), anchor="mm")
    save(np.asarray(im, np.float32) * (1 + 0.05 * noise(H, W, 14, False))[..., None], "tray")


def tub():
    """Popcorn tub, wrapped once round."""
    W, H = 1024, 512
    s = (np.arange(W) // 64) % 2
    a = np.where(s[None, :, None] == 0, np.array([168, 26, 22]), np.array([232, 218, 188])) * np.ones((H, 1, 1))
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    for cx in (256, 768):
        d.ellipse([cx - 110, 150, cx + 110, 370], fill=(232, 218, 188), outline=(168, 26, 22), width=8)
        spaced(d, cx, 228, "MARLOW", "Futura.ttc", 36, (168, 26, 22), 0.05)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), np.float32)
    save(a * (1 - 0.35 * np.clip(noise(H, W, 40) - 0.7, 0, 1)[..., None]), "tub")


def speech():
    """A typed sheet. Too small to read."""
    W, H = 900, 1200
    im = Image.new("RGB", (W, H), (230, 224, 206))
    d = ImageDraw.Draw(im)
    d.text((110, 90), "For Inez", font=font("Bodoni 72.ttc", 74, 1), fill=(38, 34, 34))
    y = 230
    for n in (4, 6, 5, 3):
        for k in range(n):
            x, end = 110, W - (120 if k < n - 1 else 420)
            while x < end:
                w = int(rng.integers(26, 96))
                d.rounded_rectangle([x, y, max(x + 12, min(x + w, end)), y + 12], 5, fill=(74, 70, 68))
                x += w + 16
            y += 36
        y += 42
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), np.float32)
    save(a * (1 + 0.02 * noise(H, W, 60, False))[..., None], "speech")


def silk():
    """The headscarf: old ivory silk with a small printed scallop, washed until the ink went quiet. Repeats."""
    N, R = 1024, 32
    im = Image.new("RGB", (N, N), (188, 176, 152))
    d = ImageDraw.Draw(im)
    for j in range(-2, 2 * N // R + 3):                       # scallops, each over the last
        for i in range(-1, N // (2 * R) + 2):
            x, y = i * 2 * R + (R if j % 2 else 0), j * R // 2 + R
            for k, c in ((1.0, (112, 104, 98)), (0.93, (188, 176, 152)), (0.62, (124, 122, 118)), (0.55, (188, 176, 152)), (0.22, (132, 92, 74))):
                r = R * k
                d.pieslice((x - r, y - r, x + r, y + r), 180, 360, fill=c)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.9)), np.float32)
    y, x = np.mgrid[0:N, 0:N]
    a *= (0.97 + 0.03 * np.sin(x * math.pi / 2) * np.sin(y * math.pi / 2))[..., None]
    save(a, "silk")


PAPERS = dict(programme=(0, 0, 700, 1010), inside=(712, 0, 1336, 964), speech=(0, 1022, 760, 1013), cards=(772, 976, 1276, 408), ribbon=(772, 1396, 1276, 239), tray=(772, 1647, 900, 144), label=(1684, 1647, 364, 142))


def papers():
    """Everything printed or written in the room on one sheet, so it costs one surface. PAPERS says where: x, y, wide, high."""
    im = Image.new("RGB", (2048, 2048), (214, 204, 178))
    for n, (x, y, w, h) in PAPERS.items():
        im.paste(Image.open(ART / f"house_{n}.png").convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
    im.save(ART / "house_papers.png")
    for n in PAPERS:
        (ART / f"house_{n}.png").unlink()


if __name__ == "__main__":
    for t in sys.argv[1:] or ["plates", "b14", "glass", "velvet", "cover", "inside", "board", "ribbon", "label", "cards", "tray", "tub", "speech", "papers", "silk"]:
        globals()[t]()
        print("made", t)
