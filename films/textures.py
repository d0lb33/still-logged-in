"""Draw the printed matter used on the 3D props. Run with Python and Pillow."""
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "films/textures"
OUT.mkdir(exist_ok=True)
FONTS = ROOT / "node_modules/@expo-google-fonts/instrument-serif"
SERIF = str(FONTS / "400Regular/InstrumentSerif_400Regular.ttf")
ITALIC = str(FONTS / "400Regular_Italic/InstrumentSerif_400Regular_Italic.ttf")
SUP = "/System/Library/Fonts/Supplemental/"
SANS = "/System/Library/Fonts/SFNS.ttf"
HAND = SUP + "Bradley Hand Bold.ttf"
NARROW = SUP + "Arial Narrow Bold.ttf"


def art(name):
    for ext in (".png", ".jpg"):
        for folder in ("masters", "assets"):
            p = ROOT / folder / (name + ext)
            if p.exists():
                return Image.open(p).convert("RGB")
    raise FileNotFoundError(name)


def cover(im, w, h, x=0.5, y=0.5):
    k = max(w / im.width, h / im.height)
    im = im.resize((math.ceil(im.width * k), math.ceil(im.height * k)), Image.LANCZOS)
    a, b = int((im.width - w) * x), int((im.height - h) * y)
    return im.crop((a, b, a + w, b + h))


def font(path, size, weight=None):
    f = ImageFont.truetype(path, size)
    if weight:
        try:
            f.set_variation_by_name(weight)
        except OSError:
            pass
    return f


def paper(w, h, tone, seed=1, strength=9):
    rng = random.Random(seed)
    im = Image.new("RGB", (w, h), tone)
    small = Image.new("L", (w // 3, h // 3))
    small.putdata([rng.randint(118, 138) for _ in range(small.width * small.height)])
    grain = small.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1))
    tint = Image.merge("RGB", [grain] * 3)
    return ImageChops.add(im, ImageChops.subtract(tint, Image.new("RGB", (w, h), (128,) * 3)), 1 / (strength / 9), 0)


def film_strip():
    # One frame of 35 mm film. The pattern repeats along the strip.
    w, h = 700, 380
    im = Image.new("RGBA", (w, h), (30, 15, 8, 255))
    frame = cover(art("sky"), 500, 330)
    im.paste(frame, (100, 25))
    d = ImageDraw.Draw(im)
    for i in range(4):
        y = i * h / 4 + 24
        for x in (24, w - 24 - 46):
            d.rounded_rectangle((x, y, x + 46, y + 46), 11, fill=(0, 0, 0, 0))
    im.save(OUT / "film.png")


def lock_screen():
    w, h = 900, 1900
    bg = cover(art("booth"), w, h).filter(ImageFilter.GaussianBlur(5))
    bg = Image.blend(bg, Image.new("RGB", (w, h), (34, 24, 52)), 0.35)
    glow = Image.new("RGB", (w, h), (92, 70, 118))
    ramp = Image.linear_gradient("L").resize((w, h))
    bg = Image.composite(glow, bg, ramp.point(lambda v: int(v * 0.42)))
    d = ImageDraw.Draw(bg, "RGBA")
    d.text((w / 2, 285), "Friday, October 2", font=font(SANS, 52, "Semibold"), fill="white", anchor="mm")
    d.text((w / 2, 445), "11:08", font=font(SANS, 250, "Semibold"), fill="white", anchor="mm")
    for i, (app, line, color) in enumerate(
        (
            ("Messages", "New message", (72, 210, 110)),
            ("Loop", "New activity", (242, 104, 128)),
            ("Mail", "New mail", (74, 150, 245)),
        )
    ):
        y = 840 + i * 232
        d.rounded_rectangle((46, y, w - 46, y + 204), 50, fill=(244, 236, 250, 214))
        d.rounded_rectangle((80, y + 42, 200, y + 162), 30, fill=color)
        d.ellipse((116, y + 78, 164, y + 126), fill="white")
        d.text((236, y + 74), app, font=font(SANS, 48, "Bold"), fill=(26, 20, 32), anchor="lm")
        d.text((236, y + 134), line, font=font(SANS, 44, "Regular"), fill=(60, 52, 70), anchor="lm")
        d.text((w - 90, y + 74), "now", font=font(SANS, 38, "Regular"), fill=(96, 88, 106), anchor="rm")
    d.rounded_rectangle((w / 2 - 160, h - 44, w / 2 + 160, h - 32), 6, fill="white")
    bg.save(OUT / "lock.png")


def postcard_back():
    w, h = 1500, 1000
    im = paper(w, h, (240, 226, 200))
    d = ImageDraw.Draw(im, "RGBA")
    ink = (38, 46, 92)
    d.line((w * 0.54, 110, w * 0.54, h - 90), fill=(120, 100, 80), width=4)
    d.text((95, 130), "Dear Nell,", font=font(HAND, 104), fill=ink)
    # Ruled strokes suggest a full message without putting an unread clue on the prop.
    rng = random.Random(19)
    for row in range(6):
        x, y = 100, 330 + row * 92
        while x < 730 - (row == 5) * 330:
            n = rng.randint(3, 8)
            pts, tall = [], [rng.choice((0.7, 0.8, 1, 1.9, 2.3)) for _ in range(n + 1)]
            for i in range(n * 12):
                # Loops lean forward and a few letters reach above the line.
                a, k = i / 12 * 2 * math.pi, tall[i // 12]
                pts.append((x + i * 2.7 - 9 * math.sin(a) + 7 * (1 - math.cos(a)) * k * 0.5, y + 30 - 13 * (1 - math.cos(a)) * k))
            d.line(pts, fill=ink + (225,), width=4, joint="curve")
            x += n * 32.4 + 40
    for i, line in enumerate(("Nell Hart", "", "")):
        y = 520 + i * 120
        d.line((880, y + 60, 1400, y + 60), fill=(120, 100, 80), width=3)
        d.text((900, y + 46), line, font=font(HAND, 84), fill=ink, anchor="ls")
    stamp = cover(art("tideSea"), 200, 250, 0.5, 0.45)
    d.rectangle((1190, 70, 1430, 360), fill=(252, 246, 232))
    for i in range(9):
        for x in (1190, 1430):
            d.ellipse((x - 9, 74 + i * 33, x + 9, 92 + i * 33), fill=(240, 226, 200))
    im.paste(stamp, (1210, 90))
    im.save(OUT / "back.png")


def postmark():
    s = 900
    im = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(im)
    d.ellipse((40, 40, 860, 860), outline=255, width=22)
    d.ellipse((150, 150, 750, 750), outline=255, width=10)
    d.text((450, 325), "FRIDAY", font=font(NARROW, 132), fill=255, anchor="mm")
    d.text((450, 465), "JUN 9", font=font(NARROW, 170), fill=255, anchor="mm")
    d.text((450, 600), "2023", font=font(NARROW, 118), fill=255, anchor="mm")
    for i in range(26):
        a = i / 26 * 2 * math.pi
        x, y = 450 + 354 * math.cos(a), 450 + 354 * math.sin(a)
        d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=255)
    rng = random.Random(4)
    worn = Image.new("L", (150, 150))
    worn.putdata([rng.randint(60, 255) for _ in range(150 * 150)])
    worn = worn.resize((s, s), Image.BICUBIC).point(lambda v: 255 if v > 118 else int(v * 1.7))
    im = ImageChops.multiply(im, worn)
    Image.merge("RGBA", [Image.new("L", (s, s), v) for v in (140, 30, 44)] + [im]).save(OUT / "postmark.png")
    # A rubber stamp is a mirror image of its mark.
    im.transpose(Image.FLIP_LEFT_RIGHT).save(OUT / "stamp-face.png")


def postcards():
    crops = [
        ("tideSea", 0.6, 0.55, "Wish You Were Here"),
        ("tidePool", 0.3, 0.95, "Come On In"),
        ("tidePool", 0.8, 0.1, "Paloma Motor Inn"),
        ("tideSea", 1.0, 0.2, "Sunset Hour"),
        ("outside", 0.5, 0.5, None),
        ("tideSea", 0.8, 0.95, "Greetings"),
    ]
    for i, (name, x, y, words) in enumerate(crops):
        im = paper(1500, 1000, (250, 240, 218), i)
        src = art(name)
        if name == "outside":
            src = art("tideSea").transpose(Image.FLIP_LEFT_RIGHT)
        im.paste(cover(src.crop((0, int(src.height * 0.1), src.width, src.height)), 1400, 900, x, y), (50, 50))
        if words:
            d = ImageDraw.Draw(im)
            f = font(ITALIC, 150 if len(words) < 14 else 128)
            d.text((106, 860), words, font=f, fill=(90, 30, 40), anchor="ls")
            d.text((100, 852), words, font=f, fill=(255, 243, 214), anchor="ls")
        im.save(OUT / f"card{i}.png")


def title_card():
    w, h = 1500, 1000
    im = paper(w, h, (250, 240, 218))
    im.paste(cover(art("tideSea"), 1400, 900, 0.9, 0.42), (50, 50))
    im.save(OUT / "titlecard.png")


def dial():
    w, h = 2400, 520
    im = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(111):
        x = 100 + i * 20
        tall = i % 10 == 0
        d.line((x, 300 if tall else 340, x, 390), fill=(255, 255, 255), width=8 if tall else 4)
    for i, n in enumerate((54, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160)):
        d.text((100 + i * 200, 210), str(n), font=font(NARROW, 130), fill="white", anchor="mm")
    d.text((60, 470), "AM", font=font(NARROW, 74), fill="white", anchor="lm")
    d.text((w - 60, 470), "kHz × 10", font=font(NARROW, 64), fill="white", anchor="rm")
    im.save(OUT / "dial.png")


def vu():
    w, h = 1200, 800
    im = paper(w, h, (246, 224, 172), 8, 5)
    d = ImageDraw.Draw(im)
    cx, cy, r = 600, 850, 600
    d.arc((cx - r, cy - r, cx + r, cy + r), 225, 288, fill=(30, 24, 20), width=9)
    d.arc((cx - r, cy - r, cx + r, cy + r), 288, 315, fill=(190, 30, 26), width=26)
    for i, n in enumerate(("20", "10", "7", "5", "3", "1", "0", "1", "2", "3")):
        a = math.radians(225 + i * 10)
        red = i > 6
        col = (190, 30, 26) if red else (30, 24, 20)
        p = lambda k: (cx + k * math.cos(a), cy + k * math.sin(a))
        d.line((*p(r), *p(r + 40)), fill=col, width=9)
        d.text(p(r + 88), n, font=font(NARROW, 74), fill=col, anchor="mm")
    d.text((600, 560), "VU", font=font(NARROW, 150), fill=(30, 24, 20), anchor="mm")
    im.save(OUT / "vu.png")


for draw in (film_strip, lock_screen, postcard_back, postmark, postcards, title_card, dial, vu):
    draw()
    print("Drew", draw.__name__)
