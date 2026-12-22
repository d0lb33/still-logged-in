"""Pictures and woven patterns made for the rooms: python3 art.py [name...]. Writes art/*.png and scans/own_*/"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
ART, SCANS, OLD = ROOT / "art", ROOT / "scans", ROOT.parent / "assets"
F = "/System/Library/Fonts/Supplemental/"
rng = np.random.default_rng(1926)


def font(name, size, index=0):
    return ImageFont.truetype(F + name, size, index=index)


def noise(h, w, s, wrap=True):
    a = gaussian_filter(rng.normal(size=(h, w)), s, mode="wrap" if wrap else "reflect")
    return a / a.std()


def scan(name, color, height, rough, depth=6.0):
    """color 0..1 linear-looking sRGB, height 0..1: saved like a scanned surface."""
    d = SCANS / ("own_" + name)
    d.mkdir(exist_ok=True)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * depth
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * depth
    n = np.dstack([-dx, dy, np.ones_like(dx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    for k, a in (("color", color), ("normal", n * 0.5 + 0.5), ("rough", np.repeat(rough[..., None], 3, 2)), ("height", np.repeat(height[..., None], 3, 2))):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / (k + ".jpg"), quality=94)


def carpet():
    """Fans in rows, half a step apart, as in the auditorium picture. One tile is 4 fans wide and 8 half-rows tall."""
    N = 2048
    S = N * 2
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    w = S / 4
    r = w / 2
    for row in range(-1, 10):
        for col in range(-1, 6):
            cx, cy = (col + (row % 2) * 0.5) * w, row * w / 2 + w / 2
            d.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=22)
            for q, t in ((0.985, 26), (0.9, 12)):
                d.arc([cx - r * q, cy - r * q, cx + r * q, cy + r * q], 180, 360, fill=235, width=t)
            for k in range(9):
                a = np.radians(180 + 14 + k * 19)
                ca, sa = np.cos(a), np.sin(a)
                lo, hi = 0.2 * r, 0.82 * r
                for g in range(12):
                    f = g / 11
                    q = lo + (hi - lo) * f
                    h = 3 + 25 * f
                    d.ellipse([cx + ca * q - h, cy + sa * q - h, cx + ca * q + h, cy + sa * q + h], fill=235)
            d.pieslice([cx - r * 0.13, cy - r * 0.13, cx + r * 0.13, cy + r * 0.13], 180, 360, fill=235)
    m = np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255
    y, x = np.mgrid[0:N, 0:N]
    tuft = (np.sin(x * 2 * np.pi * 256 / N) * np.sin(y * 2 * np.pi * 256 / N + (x // 8 % 2) * np.pi)) * 0.5 + 0.5
    fuzz = noise(N, N, 1.1)
    worn = np.clip(noise(N, N, 90) * 0.5 + 0.5, 0, 1)
    m = np.clip(m + fuzz * 0.10 * (m > 0.08), 0, 1)
    ground, thread = np.array([0.40, 0.045, 0.065]), np.array([0.66, 0.30, 0.20])
    c = ground * (1 - m[..., None]) + thread * m[..., None]
    c = c * (0.70 + 0.34 * tuft[..., None] + 0.07 * fuzz[..., None]) * (0.92 + 0.14 * worn[..., None])
    scan("carpet", c, 0.45 * tuft + 0.18 * m + 0.05 * fuzz, np.full((N, N), 0.93), 5)


def velvet():
    """Curtain and seat cloth: short pile, crushed here and there."""
    N = 1024
    f, big = noise(N, N, 0.8), noise(N, N, 38)
    crush = noise(N, N, (30, 5))
    v = 0.62 + 0.05 * f + 0.05 * big + 0.05 * crush
    scan("velvet", np.repeat(v[..., None], 3, 2), 0.5 + 0.09 * f, np.clip(0.85 + 0.05 * big, 0, 1), 3)


def plate(name, w, h, lines, back=(24, 20, 17), ink=(214, 178, 110), border=True):
    """An engraved or enamelled sign. lines: (text, font, size, y)."""
    im = Image.new("RGB", (w, h), back)
    d = ImageDraw.Draw(im)
    if border:
        for i, t in ((18, 5), (30, 2)):
            d.rectangle([i, i, w - i, h - i], outline=ink, width=t)
    for text, f, size, y in lines:
        ff = font(f, size)
        gap = size * 0.09
        total = sum(ff.getlength(c) + gap for c in text) - gap
        x = (w - total) / 2
        for c in text:
            d.text((x, y), c, font=ff, fill=ink)
            x += ff.getlength(c) + gap
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(im, np.float32)
    a *= (1 + 0.05 * noise(h, w, 14, False) + 0.02 * noise(h, w, 1, False))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ART / (name + ".png"))


def signs():
    plate("sign_projection", 1024, 420, [("PROJECTION", "Futura.ttc", 104, 92), ("STAFF ONLY  •  CARD REQUIRED", "Futura.ttc", 40, 262)])
    plate("sign_cash", 900, 300, [("CASH OFFICE", "Futura.ttc", 92, 88)])
    plate("sign_manager", 900, 300, [("HOUSE MANAGER", "Futura.ttc", 78, 96)])
    plate("sign_stalls", 1200, 260, [("AUDITORIUM", "Futura.ttc", 100, 66)])
    plate("sign_booth", 1500, 420, [("PHOTOGRAPHS", "Futura.ttc", 150, 58), ("FOUR FOR A DOLLAR", "Futura.ttc", 70, 270)], (238, 214, 168), (120, 18, 16))
    plate("sign_booth_side", 700, 1300, [("4", "Bodoni 72.ttc", 620, 60), ("POSES", "Futura.ttc", 116, 760), ("WAIT OUTSIDE", "Futura.ttc", 50, 960), ("FOR YOUR PICTURES", "Futura.ttc", 50, 1034)], (120, 18, 16), (240, 212, 160))
    plate("sign_tonight", 1100, 1500, [("CLOSING NIGHT", "Futura.ttc", 84, 130), ("7:00   DOORS", "Futura.ttc", 62, 420), ("7:45   FEATURE", "Futura.ttc", 62, 540), ("9:17   HOUSE LIGHTS", "Futura.ttc", 62, 660), ("9:19   FOR INEZ", "Futura.ttc", 62, 780), ("9:25   LAST DANCE", "Futura.ttc", 62, 900), ("THANK YOU  1926 TO TONIGHT", "Futura.ttc", 42, 1260)])
    plate("sign_stream", 800, 1100, [("WE ARE", "Futura.ttc", 90, 200), ("LIVE", "Futura.ttc", 230, 330), ("TALK SOFTLY", "Futura.ttc", 60, 720), ("AT THE SOUND DESK", "Futura.ttc", 48, 810)], (232, 226, 210), (40, 34, 32))


def old_print(im, name, size, burn=0.0):
    """Make a picture look like a silver print that has hung in a lobby for eighteen years."""
    im = ImageOps.fit(im.convert("L"), size)
    a = np.asarray(im, np.float32) / 255
    h, w = a.shape
    a = np.clip((a - 0.04) * 1.12, 0, 1) ** 0.95
    a += 0.028 * noise(h, w, 0.9, False)
    y, x = np.mgrid[0:h, 0:w]
    a *= 1 - 0.35 * (((x / w - 0.5) ** 2 + (y / h - 0.5) ** 2) * 2) ** 1.4
    lo, hi = np.array([0.075, 0.062, 0.055]), np.array([0.86, 0.81, 0.70])
    c = lo + (hi - lo) * np.clip(a, 0, 1)[..., None]
    m = int(w * 0.045)
    out = np.ones((h + 2 * m, w + 2 * m, 3)) * np.array([0.84, 0.80, 0.70])
    out[m:m + h, m:m + w] = c
    out *= (1 + 0.02 * noise(*out.shape[:2], 30, False))[..., None]
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(ART / (name + ".png"))


def smoke(a, where, amount, dark=False):
    h, w = a.shape
    s = sum(noise(h, w, k, False) * k ** 0.6 for k in (6, 16, 40, 90))
    s = np.clip(s / s.std() * 0.35 + 0.6, 0, 1) * where * amount
    return a * (1 - s) + (0.05 if dark else 0.62) * s


def fire():
    """The three pictures Jules could not walk past. Nobody is in them."""
    f = Image.open(ROOT / "build" / "fire_raw.png").convert("L")   # blender/fire_photo.py
    a = np.asarray(f, np.float32) / 255
    h, w = a.shape
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w]).reshape(2, 1, 1)
    door = np.exp(-((x - 0.46) ** 2) / 0.012 - ((y - 0.70) ** 2) / 0.012)
    a = a * (1 - 0.75 * np.clip(door * (1 + 0.3 * noise(h, w, 24, False)), 0, 1))   # soot above the doors
    a = smoke(a, np.exp(-((x - 0.5 - 0.25 * (0.6 - y)) ** 2) / (0.006 + 0.05 * np.clip(0.75 - y, 0, 1))) * np.clip((0.72 - y) * 3, 0, 1), 0.85)
    old_print(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), "fire_front", (1200, 900))
    W, H = 1300, 1700
    im = Image.new("RGB", (W, H), (206, 194, 164))
    d = ImageDraw.Draw(im)
    ink = (38, 34, 32)
    d.text((W / 2, 70), "The Harbor Courier", font=font("Bodoni 72.ttc", 118), fill=ink, anchor="mt")
    d.line([60, 215, W - 60, 215], fill=ink, width=3)
    d.text((W / 2, 262), "USHER, 17, DIES", font=font("Bodoni 72.ttc", 142, 2), fill=ink, anchor="mt")
    d.text((W / 2, 420), "IN MARLOW FIRE", font=font("Bodoni 72.ttc", 142, 2), fill=ink, anchor="mt")
    d.text((W / 2, 590), "Side exit was chained shut", font=font("Bodoni 72.ttc", 66, 1), fill=ink, anchor="mt")
    pic = ImageOps.fit(Image.open(ART / "fire_front.png").convert("RGB").crop((60, 60, 1200, 900)), (W - 480, 560))
    im.paste(pic, (60, 710))
    for col, (x0, y0, y1) in enumerate(((W - 380, 710, 1640), (60, 1310, 1640), (60 + 420, 1310, 1640))):
        yy = y0
        while yy < y1:
            d.line([x0, yy, x0 + (320 if col == 0 else 380) * rng.uniform(0.86, 1), yy], fill=(92, 85, 76), width=6)
            yy += 17 if rng.random() > 0.08 else 34
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), np.float32)
    a *= (1 + 0.05 * noise(H, W, 60, False) + 0.03 * noise(H, W, 1, False))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ART / "fire_paper.png")


if __name__ == "__main__":
    todo = sys.argv[1:] or ["carpet", "velvet", "signs", "fire"]
    for t in todo:
        globals()[t]()
        print("made", t)
