"""Two lobby posters for the Marlow, drawn here so no game photo gives anything away. python3 poster.py"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = "/System/Library/Fonts/Supplemental/Futura.ttc"
W, H = 1040, 1590


def sheet(name, paper, ink, hot, title, foot, seed):
    im = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(im)
    cx, cy = W / 2, 760
    for k in range(-14, 15):
        if k % 2:
            a, b = math.radians(-90 + k * 6.6 - 3.3), math.radians(-90 + k * 6.6 + 3.3)
            d.polygon([(cx, cy), (cx + 1500 * math.cos(a), cy + 1500 * math.sin(a)), (cx + 1500 * math.cos(b), cy + 1500 * math.sin(b))], fill=hot)
    d.ellipse((cx - 210, cy - 210, cx + 210, cy + 210), fill=paper)
    d.ellipse((cx - 180, cy - 180, cx + 180, cy + 180), fill=ink)
    for k in range(5):  # a film reel
        a = math.radians(-90 + 72 * k)
        x, y = cx + 105 * math.cos(a), cy + 105 * math.sin(a)
        d.ellipse((x - 42, y - 42, x + 42, y + 42), fill=paper)
    d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=paper)
    d.rectangle((0, cy + 215, W, H), fill=ink)
    y = cy + 270
    for line in title:
        size = 190
        while ImageFont.truetype(FONT, size, 2).getlength(line) > W - 130:
            size -= 4
        f = ImageFont.truetype(FONT, size, 2)
        d.text((cx, y), line, font=f, fill=paper, anchor="mt")
        y += size * 1.02
    d.rectangle((90, H - 125, W - 90, H - 119), fill=hot)
    d.text((cx, H - 95), foot, font=ImageFont.truetype(FONT, 42), fill=paper, anchor="mt")
    d.rectangle((26, 26, W - 27, H - 27), outline=paper, width=7)
    r = random.Random(seed)
    age = Image.new("L", (W // 8, H // 8))
    age.putdata([r.randint(150, 255) for _ in range((W // 8) * (H // 8))])
    age = age.filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BICUBIC)
    im = Image.composite(im, Image.new("RGB", (W, H), (70, 45, 25)), age.point(lambda v: min(255, int(v * 1.18))))
    im.filter(ImageFilter.GaussianBlur(0.7)).save(Path(__file__).parent / "art" / name)


sheet("poster_left.png", (226, 200, 150), (24, 30, 38), (176, 40, 28), ["THE LAST", "SHOWING"], "ONE NIGHT ONLY", 1)
sheet("poster_right.png", (228, 206, 164), (92, 14, 16), (206, 128, 42), ["FAREWELL", "MATINEE"], "ALL SEATS ONE PRICE", 2)
