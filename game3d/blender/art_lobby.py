"""Pictures for the lobby of the Marlow: python3 art_lobby.py [name...]. Writes art/lobby_*.png"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from art import ART

SANS = "/System/Library/Fonts/HelveticaNeue.ttc"                # 0 regular, 10 medium, 7 light
face = lambda size, index=0: ImageFont.truetype(SANS, size, index=index)


def laptop():
    """Sam's laptop on the sound desk, locked. The screen is 306 by 196 mm: 1600 pixels across is sharp from a hand away."""
    W, H = 1600, 1024
    y, x = np.mgrid[0:H, 0:W].astype(float)
    x, y = x / W, y / H
    # the wallpaper it came with: long folds, nearly black at this time of night
    f = 0.5 + 0.5 * np.sin(5.2 * x + 3.1 * y + 1.3 * np.sin(2.6 * x - 1.7 * y))
    g = 0.5 + 0.5 * np.sin(3.4 * x - 4.6 * y + 1.8 * np.sin(1.9 * x + 2.2 * y) + 1.0)
    im = np.stack([14 + 16 * f + 8 * g, 24 + 24 * f + 16 * g, 46 + 42 * f + 22 * g], 2)
    im *= (1 - 0.45 * np.clip(np.hypot((x - 0.5) * 1.1, y - 0.45), 0, 1) ** 1.6)[..., None]
    im += np.random.default_rng(7).normal(0, 0.8, im.shape)       # no bands in the dark
    im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    white, soft = (232, 238, 248, 255), (198, 210, 230, 255)
    d.text((W / 2, 232), "11:14", font=face(236, 7), fill=white, anchor="mm")
    # his message, on a card
    d.rounded_rectangle((330, 428, W - 330, 650), 30, fill=(8, 12, 24, 170), outline=(150, 170, 205, 60), width=2)
    d.text((W / 2, 500), "Please leave the lid open.", font=face(74, 10), fill=white, anchor="mm")
    d.text((W / 2, 590), "S.", font=face(66, 10), fill=soft, anchor="mm")
    # who is asked for a password
    d.ellipse((W / 2 - 46, 706, W / 2 + 46, 798), fill=(70, 88, 122, 255))
    d.text((W / 2, 753), "SD", font=face(40, 10), fill=white, anchor="mm")
    d.text((W / 2, 834), "Sound desk", font=face(38, 10), fill=soft, anchor="mm")
    d.rounded_rectangle((W / 2 - 190, 868, W / 2 + 190, 926), 29, fill=(8, 12, 24, 150), outline=(150, 170, 205, 90), width=2)
    d.text((W / 2 - 162, 897), "Password", font=face(30), fill=(150, 165, 192, 255), anchor="lm")
    # plugged in, and full
    d.rounded_rectangle((W - 126, 38, W - 62, 68), 8, outline=soft, width=3)
    d.rounded_rectangle((W - 120, 44, W - 68, 62), 4, fill=soft)
    d.rectangle((W - 60, 47, W - 55, 59), fill=soft)
    d.text((W - 140, 53), "100%", font=face(30), fill=soft, anchor="rm")
    im.save(ART / "lobby_laptop.png")


# ---------------------------------------------------------------- what is left in the glass counter. All invented.
SUP = "/System/Library/Fonts/Supplemental/"
BOXES = [("TOFFEE", "BELLS", "#a3271d", "#f2dfae", "Futura.ttc", 4, "bells"), ("LEMON", "STARS", "#e0b52c", "#5b1d16", "Futura.ttc", 4, "stars"), ("MINT", "MOONS", "#1f5b46", "#eadfbd", "Didot.ttc", 2, "moons"),
         ("CHERRY", "WHEELS", "#ead9b4", "#9c1f22", "Rockwell.ttc", 2, "wheels"), ("SALTED", "NUTS", "#27406b", "#efe3c4", "Futura.ttc", 4, "dots"), ("COCOA", "BUTTONS", "#4a2a1c", "#e9c27a", "Rockwell.ttc", 2, "dots"),
         ("BARLEY", "DROPS", "#d9782b", "#fbf0d2", "Didot.ttc", 2, "drops"), ("PLUM", "JELLIES", "#5a2550", "#f0c9b8", "Futura.ttc", 4, "drops"), ("GINGER", "SNAPS", "#f0e4c6", "#a5531c", "Rockwell.ttc", 2, "wheels"), ("HONEY", "PUFFS", "#8fb0ae", "#7a2a1c", "Futura.ttc", 4, "stars")]
BARS = [("NIGHT BAR", "#17213d", "#d9b45e"), ("ALMOND CREAM", "#efe2c2", "#8c1f1c"), ("MALTED MILK", "#b5332a", "#f6e8c6"), ("ORANGE CREAM", "#e08a2a", "#4b1a12"), ("RUM & RAISIN", "#5b2030", "#e7cf9a"), ("SEA SALT", "#4d7f8c", "#f4ead0"), ("DARK SEVENTY", "#241812", "#c8a366"), ("NOUGAT", "#d9c7e0", "#5a2f63")]


def sweets():
    """Ten boxes (five across, two rows, each 400 by 640), then eight bars (four across, two rows, 512 by 256), then the plain card the insides are made of."""
    S = 2; W = 2048 * S; im = Image.new("RGB", (W, W), "#b9a684"); d = ImageDraw.Draw(im); r = np.random.default_rng(5)

    def shape(kind, x, y, q, c, turn=0.0):
        if kind == "dots": d.ellipse((x - q, y - q, x + q, y + q), fill=c)
        elif kind == "stars":
            d.polygon([(x + (q if k % 2 == 0 else q * 0.42) * np.sin(turn + k * np.pi / 5), y - (q if k % 2 == 0 else q * 0.42) * np.cos(turn + k * np.pi / 5)) for k in range(10)], fill=c)
        elif kind == "wheels":
            d.ellipse((x - q, y - q, x + q, y + q), outline=c, width=int(q * 0.22))
            for k in range(6): d.line((x, y, x + q * np.cos(turn + k * np.pi / 3), y + q * np.sin(turn + k * np.pi / 3)), fill=c, width=int(q * 0.14))
        elif kind == "drops": d.ellipse((x - q * 0.7, y - q * 0.35, x + q * 0.7, y + q), fill=c); d.polygon([(x - q * 0.62, y + q * 0.1), (x + q * 0.62, y + q * 0.1), (x, y - q * 1.1)], fill=c)
        elif kind == "moons": d.pieslice((x - q, y - q, x + q, y + q), 60 + turn * 30, 240 + turn * 30, fill=c)
        elif kind == "bells": d.pieslice((x - q * 0.8, y - q, x + q * 0.8, y + q), 180, 360, fill=c); d.polygon([(x - q * 0.8, y - 1), (x + q * 0.8, y - 1), (x + q, y + q * 0.6), (x - q, y + q * 0.6)], fill=c); d.ellipse((x - q * 0.22, y + q * 0.5, x + q * 0.22, y + q * 0.95), fill=c)

    def fit(text, font_, index, wide, most):
        q = most
        while ImageFont.truetype(SUP + font_, q, index=index).getlength(text) > wide: q -= 4
        return ImageFont.truetype(SUP + font_, q, index=index)
    for i, (a, b, ground, ink, f, index, kind) in enumerate(BOXES):
        w, h = 400 * S, 640 * S; x0, y0 = 10 * S + i % 5 * 408 * S, 10 * S + i // 5 * 648 * S; cx = x0 + w / 2
        d.rectangle((x0, y0, x0 + w, y0 + h), fill=ground)
        for k in range(5): d.line((x0 + (22 + k * 0) * S, y0 + (24 + k * 9) * S, x0 + w - 22 * S, y0 + (24 + k * 9) * S), fill=ink, width=2 * S)
        fa = fit(a, f, index, w * 0.80, 100 * S); d.text((cx, y0 + 128 * S), a, font=fa, fill=ink, anchor="mm"); d.text((cx, y0 + 210 * S), b, font=fit(b, f, index, w * 0.80, 100 * S), fill=ink, anchor="mm")
        d.ellipse((cx - 150 * S, y0 + 270 * S, cx + 150 * S, y0 + 570 * S), fill=ink)
        for k in range(9):
            t, R = k * 2.4 + i, 0 if k == 0 else 62 * S if k < 4 else 108 * S
            shape(kind, cx + R * np.cos(t), y0 + 420 * S + R * np.sin(t), (25 if k else 34) * S, ground, t)
        d.text((cx, y0 + 604 * S), "QUAYSIDE SWEET CO.   4 OZ.", font=ImageFont.truetype(SUP + "Futura.ttc", 17 * S, index=0), fill=ink, anchor="mm")
    for i, (a, ground, ink) in enumerate(BARS):
        w, h = 496 * S, 240 * S; x0, y0 = 8 * S + i % 4 * 512 * S, 1312 * S + i // 4 * 256 * S
        d.rectangle((x0, y0, x0 + w, y0 + h), fill=ground)
        for k in range(9): d.polygon([(x0 + w * 0.5, y0 + h), (x0 + w * (k / 9 - 0.02), y0), (x0 + w * (k / 9 + 0.03), y0)], fill=tuple(int(v * 0.9 + q * 0.1) for v, q in zip(im.getpixel((x0 + 4, y0 + 4)), Image.new("RGB", (1, 1), ink).getpixel((0, 0)))))
        d.rectangle((x0 + 40 * S, y0 + 66 * S, x0 + w - 40 * S, y0 + h - 60 * S), fill=ground, outline=ink, width=4 * S)
        d.text((x0 + w / 2, y0 + h / 2 + 2 * S), a, font=fit(a, "Futura.ttc", 4, w * 0.70, 64 * S), fill=ink, anchor="mm")
        d.text((x0 + w / 2, y0 + h - 34 * S), "QUAYSIDE SWEET CO.", font=ImageFont.truetype(SUP + "Futura.ttc", 16 * S, index=0), fill=ink, anchor="mm")
    a = np.asarray(im, float)                                        # printed on cheap card, in register most of the time, and years in a lit case
    grain = r.normal(0, 3.5, a.shape[:2])[..., None]
    a = np.dstack([np.roll(a[..., 0], 2, 1), a[..., 1], a[..., 2]]) * 0.93 + 10 + grain
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((2048, 2048), Image.LANCZOS).save(ART / "lobby_sweets.png")


def plate():
    """The maker's plate of the photo booth: etched brass, black in the letters. The firm is invented."""
    S = 2; im = Image.new("RGB", (640 * S, 320 * S), "#b9954f"); d = ImageDraw.Draw(im); ink = "#1c150d"
    d.rounded_rectangle((14 * S, 14 * S, 626 * S, 306 * S), 18 * S, outline=ink, width=4 * S)
    for y, t, f, q, i in ((74, "TIDEWATER", "Futura.ttc", 62, 4), (132, "AUTOMATIC MACHINE CO.", "Futura.ttc", 34, 0), (206, "PHOTOGRAPHIC BOOTH   MODEL 4", "Futura.ttc", 24, 0), (256, "115 VOLTS   60 CYCLES", "Futura.ttc", 24, 0)):
        d.text((320 * S, y * S), t, font=ImageFont.truetype(SUP + f, q * S, index=i), fill=ink, anchor="mm")
    d.line((90 * S, 168 * S, 550 * S, 168 * S), fill=ink, width=2 * S)
    a = np.asarray(im, float); r = np.random.default_rng(4); a *= (1 + 0.05 * r.normal(size=(a.shape[0], 1)).repeat(a.shape[1], 1))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((640, 320), Image.LANCZOS).save(ART / "lobby_plate.png")


if __name__ == "__main__":
    for t in sys.argv[1:] or ["laptop", "sweets", "plate"]:
        globals()[t]()
