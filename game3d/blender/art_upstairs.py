"""Pictures for the stairs, the booth and the balcony: python3 art_upstairs.py [name...]. Writes art/upstairs_* and scans/own_upstairs_*"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

import art
from art import ART, SCANS, F, noise

rng = np.random.default_rng(1982)
SYS = "/System/Library/Fonts/"
FONTS = dict(hand=(F + "Bradley Hand Bold.ttf", 0), note=(SYS + "Noteworthy.ttc", 1), marker=(SYS + "MarkerFelt.ttc", 0), sign=(F + "SignPainter.ttc", 0), futura=(F + "Futura.ttc", 0), cond=(F + "DIN Condensed Bold.ttf", 0),
             type=(F + "AmericanTypewriter.ttc", 0), chalk=(F + "Chalkduster.ttf", 0), kid=(F + "Chalkboard.ttc", 0), gill=(F + "GillSans.ttc", 0), courier=(F + "Courier New Bold.ttf", 0), rock=(F + "Rockwell.ttc", 0), bodoni=(F + "Bodoni 72.ttc", 0), sans=(SYS + "HelveticaNeue.ttc", 0), sansb=(SYS + "HelveticaNeue.ttc", 1))


def font(k, size):
    return ImageFont.truetype(FONTS[k][0], int(size), index=FONTS[k][1])


def lin(path):
    a = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def save_scan(name, c, r, base):
    d = SCANS / ("own_upstairs_" + name)
    d.mkdir(exist_ok=True)
    Image.fromarray((srgb(c) * 255 + 0.5).astype(np.uint8)).save(d / "color.jpg", quality=93)
    Image.fromarray((np.clip(np.repeat(r[..., None], 3, 2), 0, 1) * 255).astype(np.uint8)).save(d / "rough.jpg", quality=92)
    for k in ("normal", "height"):
        (d / (k + ".jpg")).write_bytes((SCANS / base / (k + ".jpg")).read_bytes())


def brick():
    """Painted brick, twice: cream that has yellowed, and green gloss knocked back to the cream and the brick under it."""
    c = lin(SCANS / "painted_brick" / "color.jpg")
    h = np.asarray(Image.open(SCANS / "painted_brick" / "height.jpg").convert("L"), np.float32) / 255
    N = c.shape[0]
    lum = c @ np.array([0.2, 0.5, 0.3])
    joint = np.clip((0.16 - lum) / 0.12, 0, 1)[..., None]          # where the mortar never took the paint
    body = np.clip(lum / np.median(lum), 0.55, 1.3)[..., None]
    f = lambda s: noise(N, N, s)
    chip = f(46) * 0.75 + f(13) * 0.55 + f(3.2) * 0.32 + (h - gaussian_filter(h, 14, mode="wrap")) * 9
    brickc = np.array([0.17, 0.055, 0.03]) * (0.75 + 0.25 * f(5)[..., None] * 0.6 + 0.2)
    dust = np.array([0.045, 0.038, 0.03])
    run = np.clip(gaussian_filter(rng.normal(size=(N, N)), (170, 3), mode="wrap") * 60, -1.5, 1.5)
    cream = np.array([0.60, 0.50, 0.33]) * body ** 0.7 * (1 + 0.04 * f(60)[..., None] + 0.03 * run[..., None])
    bare = np.clip((chip - 2.15) * 7, 0, 1)[..., None]
    cr = cream * (1 - bare) + brickc * bare
    cr = cr * (1 - joint * 0.8) + dust * joint * 0.8
    save_scan("cream", cr, 0.62 + 0.06 * f(8) + 0.25 * bare[..., 0], "painted_brick")
    green = np.array([0.018, 0.085, 0.052]) * body ** 0.5 * (1 + 0.07 * f(50)[..., None])
    under = np.clip((chip - 1.18) * 9, 0, 1)[..., None]
    deep = np.clip((chip - 1.62) * 9, 0, 1)[..., None]
    lip = np.clip(1 - np.abs(chip - 1.16) * 9, 0, 1)[..., None]     # the bright broken edge of the gloss
    g = green * (1 - under) + cream * 0.72 * under
    g = g * (1 - deep) + brickc * deep
    g = g + lip * 0.035
    g = g * (1 - joint * 0.55) + dust * joint * 0.55
    save_scan("green", g, 0.17 + 0.05 * f(18) + 0.5 * under[..., 0] + 0.15 * joint[..., 0], "painted_brick")


# ---------------------------------------------------------------- sheets of small paper things
def aged(im, amount=0.05, blot=0.06):
    a = np.asarray(im.convert("RGB"), np.float32)
    h, w = a.shape[:2]
    m = 1 + amount * noise(h, w, 0.8, False) * 0.5 + blot * noise(h, w, max(6, w // 7), False)
    e = np.minimum.reduce([np.linspace(0, 1, w)[None].repeat(h, 0), np.linspace(1, 0, w)[None].repeat(h, 0), np.linspace(0, 1, h)[:, None].repeat(w, 1), np.linspace(1, 0, h)[:, None].repeat(w, 1)])
    m *= 0.86 + 0.14 * np.clip(e * 12, 0, 1)
    return Image.fromarray(np.clip(a * m[..., None] * np.array([1, 0.985, 0.95]), 0, 255).astype(np.uint8))


def sheet(name, parts, W=2048, H=2048, pad=6):
    """Pack pictures into one, tallest first. Writes the picture and where each went (u0, v0, u1, v1 from the bottom left)."""
    im = Image.new("RGB", (W, H), (60, 55, 48))
    x = y = row = pad
    where = {}
    x, y, row = pad, pad, 0
    for k, p in sorted(parts.items(), key=lambda kv: -kv[1].height):
        if x + p.width + pad > W:
            x, y, row = pad, y + row + pad, 0
        if y + p.height > H:
            raise SystemExit(f"{name} is full at {k}")
        im.paste(p.convert("RGB"), (x, y))
        where[k] = [(x + 1) / W, 1 - (y + p.height - 1) / H, (x + p.width - 1) / W, 1 - (y + 1) / H]
        x += p.width + pad
        row = max(row, p.height)
    im.save(ART / f"upstairs_{name}.png")
    (ART / f"upstairs_{name}.json").write_text(json.dumps(where, indent=1))
    print(name, "used", round(100 * (y + row) / H), "%")


def text(d, xy, s, f, fill, anchor="la", jig=0.0):
    if not jig:
        return d.text(xy, s, font=f, fill=fill, anchor=anchor)
    x, y = xy
    for c in s:
        d.text((x, y + rng.normal(0, jig)), c, font=f, fill=fill, anchor=anchor)
        x += f.getlength(c) * (1 + rng.normal(0, 0.02))


INK, BLUE, RED, PENCIL = (28, 26, 30), (32, 44, 110), (150, 28, 24), (78, 76, 74)


def tape_label(s, k="marker", size=54, w=460, h=92, back=(214, 196, 152), ink=INK, sub=None):
    im = Image.new("RGB", (w, h), back)
    d = ImageDraw.Draw(im)
    for i in range(0, w, 5):
        d.line([i, 0, i, h], fill=tuple(int(c * (0.965 + 0.05 * rng.random())) for c in back))
    f = font(k, size)
    while f.getlength(s) > w - 34 and f.size > 14:
        f = font(k, f.size - 2)
    text(d, (18, h * (0.36 if sub else 0.5)), s, f, ink, "lm", 1.2)
    if sub:
        text(d, (18, h * 0.77), sub, font("hand", size * 0.52), PENCIL, "lm", 0.8)
    return aged(im)


def plate_(lines, w, h, back=(18, 18, 18), ink=(214, 206, 186), k="futura", wear=0.5, border=True):
    """Engraved label off a machine, rubbed by a thumb for forty years."""
    im = Image.new("RGB", (w, h), back)
    d = ImageDraw.Draw(im)
    if border:
        d.rounded_rectangle([5, 5, w - 6, h - 6], 9, outline=ink, width=3)
    for s, size, y in lines:
        f = font(k, size)
        gap = size * 0.07
        t = sum(f.getlength(c) + gap for c in s) - gap
        x = (w - t) / 2
        for c in s:
            d.text((x, y), c, font=f, fill=ink)
            x += f.getlength(c) + gap
    a = np.asarray(im, np.float32)
    m = np.clip(noise(h, w, 9, False) * 0.5 + noise(h, w, 2, False) * 0.25 + 0.75, 1 - wear, 1)[..., None]
    b = np.array(back, np.float32)
    return Image.fromarray(np.clip(b + (a - b) * m + 5 * noise(h, w, 1.2, False)[..., None], 0, 255).astype(np.uint8))


def gauge(unit, top, needle, w=320):
    im = Image.new("RGB", (w, w), (226, 216, 186))
    d = ImageDraw.Draw(im)
    c, cy, r = w / 2, w * 0.66, w * 0.40
    for i in range(21):
        a = math.radians(150 - i * 6)
        q = r * (0.86 if i % 5 else 0.78)
        d.line([c + q * math.cos(a), cy - q * math.sin(a), c + r * math.cos(a), cy - r * math.sin(a)], fill=INK, width=5 if i % 5 == 0 else 3)
        if i % 5 == 0:
            d.text((c + r * 1.14 * math.cos(a), cy - r * 1.14 * math.sin(a)), str(int(top * i / 20)), font=font("futura", 25), fill=INK, anchor="mm")
    a = math.radians(150 - needle * 120)
    d.line([c, cy, c + r * 0.95 * math.cos(a), cy - r * 0.95 * math.sin(a)], fill=(140, 20, 14), width=5)
    d.ellipse([c - 13, cy - 13, c + 13, cy + 13], fill=INK)
    d.text((c, cy + 48), unit, font=font("futura", 34), fill=INK, anchor="mm")
    return aged(im, 0.03, 0.05)


def labels():
    p = {}
    cans = [("WHITE LEADER", "marker", "clean it first"), ("The Last Ferry   R1", "hand", None), ("The Last Ferry   R2", "hand", None), ("The Last Ferry   R3", "hand", "splice at 8 min"), ("The Last Ferry   R4", "hand", None), ("The Last Ferry   R5", "hand", "sticky"),
            ("TRAILERS A to F", "sign", None), ("TRAILERS G to M", "sign", None), ("INTERMISSION", "futura", "popcorn one, not the hot dog one"), ("Regatta 1961", "note", None), ("KIDS MATINEE", "marker", None), ("Cartoons (loud)", "marker", None),
            ("BAD SPLICES", "marker", "sorry"), ("DO NOT LEND", "marker", None), ("Winter Light   R1", "note", None), ("Winter Light   R2", "note", "scratch, left side"), ("Winter Light   R3", "note", None), ("COUNTDOWNS", "sign", None),
            ("House rules, 1958", "type", None), ("Snow, 40 sec", "hand", "nobody ever asks"), ("CHANGEOVERS", "futura", None), ("SPARE", "marker", None), ("Harbor newsreel", "type", "vinegar!"), ("Goodnight slide", "hand", None)]
    for i, (s, k, sub) in enumerate(cans):
        p[f"can{i}"] = tape_label(s, k, 50 if k != "sign" else 60, 460, 96, [(214, 196, 152), (226, 218, 196), (206, 184, 128), (222, 214, 200)][i % 4], [INK, BLUE, INK, RED][(i * 7) % 4], sub)
    p["maker"] = plate_([("MERIDIAN", 74, 26), ("PROJECTOR  No. 6", 36, 116), ("KEEP GATE CLEAN", 24, 168)], 560, 210, (52, 40, 22), (222, 184, 110), wear=0.3)
    for k, s in (("motor", "MOTOR"), ("lamp", "LAMP"), ("sound", "SOUND"), ("change", "CHANGEOVER"), ("dowser", "DOWSER"), ("focus", "FOCUS"), ("frame", "FRAMING"), ("strike", "STRIKE"), ("fan", "FAN")):
        p["sw_" + k] = plate_([(s, 40, 14)], int(60 + 34 * len(s)), 74)
    p["volts"], p["amps"] = gauge("VOLTS", 50, 0.56), gauge("AMPERES", 100, 0.71)
    p["xenon"] = plate_([("XENON  2 kW", 52, 20), ("CONVERTED 1994", 32, 88)], 420, 140, (170, 26, 20), (240, 234, 222), "cond", 0.25, False)
    p["hot"] = plate_([("HOT", 74, 14), ("LAMP UNDER PRESSURE.  VISOR ON.", 25, 98)], 470, 144, (226, 178, 30), (20, 18, 16), "cond", 0.35)
    p["num1"], p["num2"] = plate_([("1", 150, 6)], 170, 190, (150, 26, 20), (238, 226, 200)), plate_([("2", 150, 6)], 170, 190, (150, 26, 20), (238, 226, 200))
    im = Image.new("RGB", (760, 150), (232, 206, 140))            # wireless dial
    d = ImageDraw.Draw(im)
    for row, (n, a, b) in enumerate((("FM", 88, 108), ("AM", 540, 1600))):
        y = 44 + row * 58
        d.text((16, y), n, font=font("futura", 28), fill=RED, anchor="lm")
        for i in range(51):
            x = 90 + i * 13
            d.line([x, y + 8, x, y + (22 if i % 5 == 0 else 15)], fill=INK, width=2)
            if i % 10 == 0:
                d.text((x, y - 8), str(round(a + (b - a) * i / 50)), font=font("futura", 22), fill=INK, anchor="mm")
    d.line([417, 6, 417, 144], fill=(190, 20, 14), width=5)
    p["dial"] = aged(im, 0.02, 0.03)
    p["cues"] = tape_label("BLACK  upstairs mic", "marker", 44, 420, 84, (232, 226, 206))
    p["cues2"] = tape_label("RED  spare.  Cut it when they clap", "marker", 44, 620, 84, (232, 226, 206), RED)
    p["ext"] = tape_label("Lobby 1    Stage 2    Office 3", "type", 34, 520, 74, (236, 230, 212))
    p["shoulder"] = tape_label("door sticks. left shoulder.", "hand", 52, 560, 92, (232, 208, 120), BLUE)
    p["fire1"] = plate_([("PORT SHUTTERS", 48, 18), ("PULL IN CASE OF FIRE", 34, 84)], 480, 140, (150, 26, 20), (238, 230, 214), wear=0.3)
    p["breaker"] = plate_([("BOOTH SUPPLY   208 V", 36, 16), ("MAIN    ARC 1    ARC 2    FANS    LIGHTS", 24, 70)], 640, 112, (30, 30, 30), (220, 212, 190))
    p["reel"] = tape_label("HEADS OUT", "marker", 44, 280, 70, (232, 226, 206))
    im = Image.new("RGB", (330, 330), (206, 184, 128))             # film-can lid paper, round
    d = ImageDraw.Draw(im)
    d.ellipse([8, 8, 322, 322], outline=RED, width=5)
    d.text((165, 86), "SAFETY FILM", font=font("futura", 34), fill=RED, anchor="mm")
    for y in (140, 184, 228):
        d.line([56, y, 274, y], fill=(120, 90, 60), width=2)
    text(d, (64, 122), "Winter Light", font("hand", 36), INK, "lm")
    text(d, (64, 166), "3 of 3   tails", font("hand", 34), INK, "lm")
    p["lid"] = aged(im)
    sheet("labels", p)


def paper_(w, h, back=(232, 226, 208)):
    im = Image.new("RGB", (w, h), back)
    return im, ImageDraw.Draw(im)


def papers():
    p = {}
    im, d = paper_(560, 760)                                       # canon: Sam's run of show
    text(d, (40, 44), "RUN OF SHOW   TONIGHT", font("type", 36), INK)
    for i, s in enumerate(("7:00   Doors", "7:45   Feature", "9:17   White leader.", "         House lights on Maya's call", "9:19   Inez tribute", "9:25   Last dance")):
        text(d, (40, 126 + i * 50), s, font("type", 28), INK)
    d.line([36, 270, 420, 262], fill=BLUE, width=5)
    text(d, (330, 116), "deep breath", font("hand", 40), BLUE, jig=1)
    text(d, (40, 470), "Black for the upstairs mic.", font("type", 26), INK)
    text(d, (40, 510), "Red for the backup if the line dies.", font("type", 26), INK)
    text(d, (40, 550), "First press locks the other two out.", font("type", 26), INK)
    d.ellipse([360, 600, 500, 735], outline=(168, 128, 84), width=7)  # a mug stood here
    p["run"] = aged(im)
    im, d = paper_(520, 600, (236, 232, 222))                      # October
    d.rectangle([0, 0, 520, 96], fill=(120, 24, 20))
    text(d, (260, 48), "OCTOBER 2026", font("futura", 46), (240, 230, 210), "mm")
    for i, s in enumerate("SMTWTFS"):
        text(d, (50 + i * 70, 128), s, font("futura", 26), RED, "mm")
    for n in range(1, 32):
        c, r = (n + 3) % 7, (n + 3) // 7
        x, y = 50 + c * 70, 180 + r * 84
        text(d, (x, y), str(n), font("futura", 32), INK, "mm")
        if n < 2:
            d.line([x - 22, y - 22, x + 22, y + 22], fill=PENCIL, width=4)
    d.ellipse([50 + 5 * 70 - 34, 146, 50 + 5 * 70 + 34, 214], outline=RED, width=5)
    text(d, (356, 226), "last one", font("hand", 32), RED, "mm")
    d.ellipse([50 + 70 - 34, 230, 50 + 70 + 34, 298], outline=BLUE, width=5)
    text(d, (120, 314), "PIER 7am. socks", font("hand", 30), BLUE, "mm")
    p["calendar"] = aged(im)
    im, d = paper_(470, 620, (206, 222, 214))                      # ferry times
    text(d, (235, 54), "HARBOR FERRY", font("gill", 46), (24, 66, 84), "mm")
    text(d, (235, 100), "FALL AND WINTER", font("gill", 24), (24, 66, 84), "mm")
    for i in range(11):
        y = 146 + i * 40
        d.line([34, y + 32, 436, y + 32], fill=(150, 176, 170), width=2)
        for j, x in enumerate((44, 176, 308)):
            h_ = 6 + i + j * 0
            text(d, (x, y), f"{(h_ - 1) % 12 + 1}:{(5, 25, 50)[j]:02d}", font("type", 26), INK)
    d.rounded_rectangle([170, 140, 268, 178], 12, outline=RED, width=4)
    p["ferry"] = aged(im)
    im, d = paper_(520, 360, (238, 230, 208))                      # union rules
    text(d, (30, 24), "UNION RULES", font("marker", 50), INK, jig=1)
    for i, s in enumerate(("1. Wash the film first.", "2. No soup near the gate.", "3. Never look down when they clap.", "4. Last one out says goodnight to it.")):
        text(d, (30, 104 + i * 58), s, font("hand", 28), BLUE, jig=1)
    p["rules"] = aged(im)
    im, d = paper_(600, 420, (150, 190, 214))                      # postcard of the harbour
    for y in range(420):
        t = y / 420
        d.line([0, y, 600, y], fill=(int(238 - 60 * t), int(190 - 20 * t), int(150 + 40 * t)) if y < 230 else (int(60 - 20 * (t - 0.55)), int(104 - 60 * (t - 0.55)), int(122 - 60 * (t - 0.55))))
    d.polygon([(0, 230), (60, 178), (150, 150), (240, 188), (330, 206), (420, 170), (520, 140), (600, 176), (600, 236), (0, 236)], fill=(88, 92, 110))
    for i in range(26):
        x = 40 + i * 21 + rng.integers(-6, 6)
        h_ = rng.integers(14, 34)
        d.rectangle([x, 232 - h_, x + 17, 232], fill=tuple(int(v) for v in rng.integers(150, 236, 3)))
        d.polygon([(x - 2, 232 - h_), (x + 8, 222 - h_), (x + 19, 232 - h_)], fill=(132, 60, 48))
    d.polygon([(300, 286), (470, 286), (452, 312), (316, 312)], fill=(236, 232, 224))
    d.rectangle([330, 262, 440, 286], fill=(224, 218, 206)); d.rectangle([380, 240, 398, 262], fill=(170, 40, 30))
    for i in range(80):
        x, y = rng.integers(0, 600), rng.integers(240, 400)
        d.line([x, y, x + rng.integers(8, 34), y], fill=(150, 170, 176), width=1)
    d.rectangle([0, 0, 599, 419], outline=(240, 236, 226), width=16)
    text(d, (300, 380), "Greetings from the end of the line", font("sign", 38), (246, 240, 226), "mm")
    p["postcard"] = aged(im)
    im, d = paper_(520, 600, (240, 236, 224))                      # a child's cat, with a projector
    crayon = lambda pts, c, w=9: [d.line([(x + rng.normal(0, 1.6), y + rng.normal(0, 1.6)) for x, y in pts], fill=c, width=int(w + rng.integers(-1, 2)), joint="curve") for _ in range(2)]
    circ = lambda x, y, r, n=26: [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 6.4, n)]
    G, O = (74, 96, 50), (214, 120, 40)
    crayon([(60, 470), (60, 330), (210, 330), (210, 470), (60, 470)], (60, 60, 66)); crayon(circ(100, 262, 52), (60, 60, 66)); crayon(circ(196, 278, 42), (60, 60, 66)); crayon(circ(236, 400, 24), (60, 60, 66))
    for k in range(-3, 4):
        crayon([(266, 400 + k * 6), (470, 400 + k * 34)], (240, 196, 50), 7)
    crayon(circ(360, 520, 44), G); crayon(circ(306, 488, 26), G); crayon([(288, 470), (286, 448), (302, 464)], G); crayon([(312, 462), (324, 444), (326, 470)], G); crayon([(404, 520), (450, 500), (466, 460)], G)
    text(d, (40, 40), "OLIVE WATCHES THE MOOVIE", font("kid", 30), O, jig=3)
    p["drawing"] = aged(im)
    im, d = paper_(420, 200, (190, 66, 40))                        # one ticket
    d.rectangle([14, 14, 405, 185], outline=(240, 214, 160), width=4)
    text(d, (210, 66), "THE MARLOW", font("futura", 44), (244, 220, 168), "mm")
    text(d, (210, 128), "ADMIT ONE", font("futura", 34), (244, 220, 168), "mm")
    p["ticket"] = aged(im)
    im, d = paper_(700, 960, (170, 132, 88))                       # paper evidence bag, front
    d.rectangle([60, 250, 640, 700], fill=(222, 206, 172), outline=INK, width=4)
    text(d, (350, 296), "EVIDENCE", font("cond", 64), INK, "mm")
    for i, s in enumerate(("ITEM", "FOUND AT", "DATE / TIME", "OFFICER", "SEALED BY")):
        y = 352 + i * 64
        text(d, (84, y), s, font("sans", 26), INK)
        d.line([270, y + 34, 616, y + 34], fill=INK, width=2)
    text(d, (282, 414), "Balcony rail", font("hand", 38), BLUE)
    text(d, (282, 478), "10/2   10:05 pm", font("hand", 38), BLUE)
    p["bag"] = aged(im, 0.09, 0.05)
    im, d = paper_(420, 420, (244, 226, 120))                      # a yellow note
    for i, s in enumerate(("one whole reel", "phone on desk", "door open a crack", "for the rain")):
        text(d, (36, 60 + i * 78), s, font("hand", 46), INK, jig=1.5)
    p["note"] = aged(im, 0.03, 0.04)
    im, d = paper_(620, 420, (238, 232, 214))                      # the timing book, open
    for i in range(12):
        d.line([20, 40 + i * 32, 600, 40 + i * 32], fill=(150, 170, 190), width=2)
    d.line([110, 0, 110, 420], fill=(190, 90, 90), width=2)
    for i, (a, b) in enumerate((("9/27", "Winter Light. 61 in. Mrs Wu cried"), ("9/28", "dark"), ("9/30", "Regatta for the school. 88"), ("10/1", "tests. gate cleaned. lens cleaned"), ("10/2", "The Last Ferry. all of them"))):
        text(d, (24, 66 + i * 64), a, font("hand", 32), INK, "lm", 1)
        text(d, (126, 66 + i * 64), b, font("hand", 32), BLUE, "lm", 1)
    p["log"] = aged(im)
    im, d = paper_(300, 420, (236, 232, 224))                      # a strip of torn page with a phone list
    for i, s in enumerate(("bulb man", "ferry office", "Nora, tapes", "Mrs Wu", "pizza")):
        text(d, (24, 34 + i * 72), s, font("hand", 34), INK, jig=1)
        d.line([24, 86 + i * 72, 270, 84 + i * 72], fill=(180, 176, 168), width=2)
    p["list"] = aged(im)
    sheet("papers", {k: v.resize((int(v.width * 0.86), int(v.height * 0.86)), Image.LANCZOS) for k, v in p.items()})


def jamb():
    """Bottle-green gloss with two children in chalk up it. 0.16 m wide, 0.62 to 1.78 m above the floor."""
    W, H = 290, 2100
    f = lambda s, a=1: noise(H, W, s, False)
    a = np.ones((H, W, 3), np.float32) * np.array([30, 52, 42]) * (1 + 0.05 * f(26) + 0.05 * gaussian_filter(rng.normal(size=(H, W)), (60, 1.2)) * 40 + 0.02 * f(1))[..., None]
    chip = f(16) * 0.7 + f(4) * 0.5 + 0.9 * np.abs(np.linspace(-1, 1, W))[None] ** 6
    k = np.clip((chip - 1.75) * 6, 0, 1)[..., None]
    a = a * (1 - k) + np.array([168, 140, 100]) * k
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    chalk = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(chalk)
    y_ = lambda m: H - (m - 0.62) / 1.16 * H
    white, yellow, graph = (226, 224, 212), (232, 196, 104), (150, 156, 156)
    marks = [("J", 0.86, 2005, 0), ("J", 0.93, 2006, 0), ("J", 1.00, 2007, 0), ("J", 1.075, 2008, 0), ("J", 1.21, 2010, 1), ("J", 1.345, 2012, 1), ("J", 1.47, 2014, 1), ("J", 1.60, 2016, 1),
             ("M", 1.035, 2003, 0), ("M", 1.10, 2004, 0), ("M", 1.16, 2005, 0), ("M", 1.225, 2006, 0), ("M", 1.29, 2007, 0), ("M", 1.352, 2008, 0), ("M", 1.475, 2010, 1), ("M", 1.60, 2012, 1), ("M", 1.665, 2014, 1)]
    for who, m, year, later in marks:
        y = y_(m)
        left = who == "M"
        c = (white if left else yellow)
        x0, x1 = (12, 140) if left else (150, 280)
        s = rng.uniform(-3, 3)
        for t in range(3 if later else 2):
            d.line([(x0 + rng.normal(0, 3), y + rng.normal(0, 1.5)), (x1 + rng.normal(0, 4), y + s + rng.normal(0, 1.5))], fill=(*c, 235), width=5 if later else 4)
        ff = font("chalk" if later else "hand", 33 if later else 32)
        if left:
            text(d, (x0, y - 22), "M", font("chalk" if later else "hand", 40), (*c, 245), "lm", 1)
            text(d, (x0 + 40, y - 20), str(year) if later else "'" + str(year)[2:], ff, (*c, 225), "lm", 1.5)
        else:
            text(d, (x0 + 4, y - 22), "J", font("chalk" if later else "hand", 40), (*c, 245), "lm", 1)
            text(d, (x0 + 34, y - 20), str(year) if later else "'" + str(year)[2:], ff, (*c, 225), "lm", 1.5)
            # Her sister wrote the day under every one of them. It is the day that matters, so it is the biggest thing on the wood.
            for q in range(2):                                    # gone over twice, as one does with chalk
                text(d, (x0 + 6 + q, y + 34 + q), "9/28", font("chalk" if later else "hand", 47 if later else 50), (*c, 255), "lm", 1)
        d.line([(x0 + 4, y + 4), (x1 - 20, y + s + 5)], fill=(*graph, 120), width=2)
    al = np.asarray(chalk, np.float32)
    grit = np.clip(0.62 + 0.42 * noise(H, W, 0.9, False) + 0.18 * noise(H, W, 7, False), 0, 1)
    A = gaussian_filter(al[..., 3] / 255, 0.7) * grit * 0.92
    haze = gaussian_filter(al[..., 3] / 255, 9) * 0.16
    col = gaussian_filter(al[..., :3], (0.6, 0.6, 0))
    col = np.where(al[..., 3:] > 0, al[..., :3], 215)
    base = np.asarray(im, np.float32)
    out = base * (1 - haze[..., None]) + 205 * haze[..., None]
    out = out * (1 - A[..., None]) + col * A[..., None]
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(ART / "upstairs_jamb.png")


def film():
    """Eight frames of 35 mm in each half: clear leader on the left, a dark print on the right. Holes are holes."""
    s = 9                                                        # pixels a millimetre
    w, h = 35 * s, 152 * s
    out = Image.new("RGBA", (2 * w, h), (0, 0, 0, 0))
    for side in range(2):
        im = Image.new("RGBA", (w, h), (176, 170, 150, 255) if side == 0 else (46, 24, 12, 255))
        d = ImageDraw.Draw(im)
        for k in range(8):
            y = k * 19 * s
            if side == 1:
                g = Image.new("RGB", (21 * s, 15 * s))
                q = ImageDraw.Draw(g)
                for yy in range(15 * s):
                    t = yy / (15 * s)
                    q.line([0, yy, 21 * s, yy], fill=(int(150 - 90 * t), int(92 - 60 * t), int(44 - 30 * t)))
                q.rectangle([0, 9 * s, 21 * s, 15 * s], fill=(38, 22, 12))
                x = (4 + k * 0.6) * s
                q.polygon([(x, 9.4 * s), (x + 9 * s, 9.4 * s), (x + 8 * s, 11 * s), (x + s, 11 * s)], fill=(20, 11, 6))
                q.rectangle([x + 2 * s, 7.4 * s, x + 7 * s, 9.4 * s], fill=(24, 13, 7)); q.rectangle([x + 4.4 * s, 5 * s, x + 5.6 * s, 7.4 * s], fill=(24, 13, 7))
                q.ellipse([15 * s, 2 * s, 17.4 * s, 4.4 * s], fill=(226, 176, 100))
                im.paste(g.filter(ImageFilter.GaussianBlur(1.6)), (int(7.2 * s), y + 2 * s))
            for j in range(4):
                yy = y + (j * 4.75 + 1.4) * s
                for x in (2.0, 30.2):
                    d.rounded_rectangle([x * s, yy, (x + 2.8) * s, yy + 1.98 * s], 4, fill=(0, 0, 0, 0))
        a = np.asarray(im, np.float32).copy()
        a[..., :3] *= (1 + 0.05 * noise(h, w, 20, False) + 0.03 * noise(h, w, 0.8, False))[..., None]
        for _ in range(14 if side else 30):
            x = rng.integers(8 * s, 27 * s)
            a[:, x, :3] *= 1.25 if side else 0.86
        out.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), (side * w, 0))
    out.save(ART / "upstairs_film.png")


def tape():
    """Two printed tapes, one above the other: police on top, fire service below. Each row is 0.6 m long, 0.075 m wide."""
    W, H = 1600, 400
    im = Image.new("RGB", (W, H), (222, 176, 22))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 200, W, 400], fill=(168, 26, 18))
    text(d, (60, 100), "POLICE LINE   DO NOT CROSS", font("cond", 150), (18, 17, 15), "lm")
    text(d, (60, 304), "FIRE SERVICE   KEEP OPEN", font("cond", 150), (238, 232, 220), "lm")
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.7)), np.float32)
    a *= (1 + 0.05 * noise(H, W, (60, 5), False) + 0.02 * noise(H, W, 1, False))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ART / "upstairs_tape.png")


def powder():
    """Black fingerprint powder brushed round a latch, four fingers and a thumb in it."""
    N = 900
    y, x = np.mgrid[0:N, 0:N] / N - 0.5
    r = np.hypot(x * 1.15, y * 0.8) + 0.035 * noise(N, N, 40, False)
    t = np.arctan2(y, x)
    brush = 0.5 + 0.5 * np.sin(t * 37 + 5 * np.sin(r * 14) + 1.2 * noise(N, N, 30, False))
    a = np.clip((0.43 - r) * 3.4, 0, 0.62) * (0.55 + 0.45 * brush) * (1 + 0.3 * noise(N, N, 9, False))
    for cx, cy, rot, s in ((-0.13, -0.16, 0.3, 1), (-0.02, -0.20, 0.1, 1.05), (0.09, -0.17, -0.1, 1), (0.18, -0.10, -0.3, 0.85), (-0.20, 0.10, 1.0, 1.15)):
        u = (x - cx) * math.cos(rot) + (y - cy) * math.sin(rot)
        v = -(x - cx) * math.sin(rot) + (y - cy) * math.cos(rot)
        q = np.hypot(u / 0.036, v / 0.052) / s
        ridge = 0.5 + 0.5 * np.sin(np.hypot(u * 1.25, (v + 0.012)) * 1500 / s + 1.8 * noise(N, N, 24, False))
        k = np.clip((1 - q) * 5, 0, 1)
        a = a * (1 - k * 0.8) + k * ridge * 0.85
    a = np.clip(a, 0, 0.9) * np.clip(0.75 + 0.35 * noise(N, N, 1.0, False), 0, 1)
    e = np.clip(np.minimum(0.5 - np.abs(x), 0.5 - np.abs(y)) * 14, 0, 1)
    out = np.zeros((N, N, 4), np.uint8)
    out[..., :3] = (26, 25, 26)
    out[..., 3] = (np.clip(a * e, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(out).save(ART / "upstairs_powder.png")


def rusted(im, amount=1.0, seed=3):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    e = np.minimum.reduce([x / w, 1 - x / w, y / w, (h - y) / w])
    n = noise(h, w, 34, False) * 0.6 + noise(h, w, 9, False) * 0.45 + noise(h, w, 2.4, False) * 0.25
    for cx, cy in ((0.05, 0.08), (0.95, 0.08), (0.05, 0.92), (0.95, 0.92)):
        q = np.hypot(x - cx * w, (y - cy * h)) / w
        n += np.clip(0.12 - q, 0, 1) * 14
        n += np.clip(0.02 - np.abs(x - cx * w) / w, 0, 1) * 40 * np.clip((y - cy * h) / h, 0, 1) * np.clip(0.5 - (y - cy * h) / h, 0, 1)
    k = np.clip((n * amount - 1.05 + np.clip(0.05 - e, 0, 1) * 26) * 3.2, 0, 1)[..., None]
    rust = np.array([0.36, 0.17, 0.075]) * (0.8 + 0.28 * noise(h, w, 5, False) + 0.12 * noise(h, w, 1.2, False))[..., None]
    halo = np.clip(gaussian_filter(k[..., 0], 11) * 0.8, 0, 1)[..., None]
    a = a * (1 - halo * np.array([0.25, 0.42, 0.55])) * (1 + 0.04 * noise(h, w, 60, False))[..., None]
    return Image.fromarray((np.clip(a * (1 - k) + rust * k, 0, 1) * 255).astype(np.uint8))


def notice():
    W, H = 1100, 800
    im = Image.new("RGB", (W, H), (214, 204, 176))
    d = ImageDraw.Draw(im)
    d.rectangle([22, 22, W - 22, H - 22], outline=(140, 26, 20), width=12)
    d.rectangle([22, 22, W - 22, 190], fill=(140, 26, 20))
    text(d, (W / 2, 108), "HOIST", font("futura", 130), (226, 216, 190), "mm")
    text(d, (W / 2, 290), "TAKEN OUT OF SERVICE", font("futura", 62), (30, 26, 24), "mm")
    text(d, (W / 2, 470), "1982", font("futura", 230), (30, 26, 24), "mm")
    text(d, (W / 2, 650), "ALL FILM CARRIED BY HAND", font("futura", 50), (30, 26, 24), "mm")
    text(d, (W / 2, 716), "MIND YOUR BACK", font("futura", 40), (30, 26, 24), "mm")
    rusted(im, 1.0).save(ART / "upstairs_notice.png")
    im = Image.new("RGB", (900, 300), (28, 60, 46))
    d = ImageDraw.Draw(im)
    text(d, (450, 150), "BOOTH  •  KNOCK", font("futura", 92), (222, 206, 160), "mm")
    rusted(im, 0.7).save(ART / "upstairs_booth.png")


def posters():
    W, H = 1080, 1640
    im = Image.new("RGB", (W, H))                                 # a night crossing
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(14 + 60 * t), int(40 + 60 * t), int(62 + 40 * t)))
    d.ellipse([330, 250, 990, 910], fill=(236, 196, 120))
    for i in range(7):
        y = 1010 + i * 58
        d.polygon([(0, y + 24)] + [(x, y + 18 * math.sin(x / 70 + i * 1.3)) for x in range(0, W + 20, 20)] + [(W, H), (0, H)], fill=(int(24 - i * 2), int(74 - i * 8), int(92 - i * 9)))
        if i == 1:
            d.polygon([(200, 1030), (860, 1030), (800, 1130), (270, 1130)], fill=(24, 20, 22)); d.rectangle([300, 930, 760, 1032], fill=(230, 218, 190)); d.rectangle([380, 850, 660, 932], fill=(214, 200, 170)); d.polygon([(500, 640), (590, 640), (610, 852), (490, 852)], fill=(176, 40, 28))
            for x in range(330, 750, 52):
                d.rectangle([x, 965, x + 26, 995], fill=(250, 190, 80))
    for i in range(9):
        d.ellipse([540 + i * 44, 560 - i * 34, 640 + i * 62, 650 - i * 26], fill=(52 + i * 3, 74 + i * 3, 88 + i * 2))
    text(d, (W / 2, 128), "THE LAST FERRY", font("futura", 118), (240, 222, 176), "mm")
    text(d, (W / 2, 1500), "ONE WAY HOME", font("futura", 64), (240, 222, 176), "mm")
    def fold(im):
        a = np.asarray(im, np.float32)
        h, w = a.shape[:2]
        m = np.ones((h, w), np.float32)
        for k in (0.25, 0.5, 0.75):
            q = np.abs(np.arange(h) / h - k) * h
            m += (np.exp(-(q / 2.2) ** 2) * 0.55 - np.exp(-(q / 14) ** 2) * 0.12)[:, None] * np.clip(0.6 + 0.4 * noise(h, w, 9, False), 0, 1.4)
        q = np.abs(np.arange(w) / w - 0.5) * w
        m += (np.exp(-(q / 2.2) ** 2) * 0.5 - np.exp(-(q / 14) ** 2) * 0.10)[None]
        a = a * m[..., None] * (1 + 0.05 * noise(h, w, 70, False) + 0.02 * noise(h, w, 1, False))[..., None]
        a = a * 0.86 + np.array([34, 28, 18])
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    fold(im).save(ART / "upstairs_poster_ferry.png")
    im = Image.new("RGB", (W, H), (206, 196, 172))                 # winter light
    d = ImageDraw.Draw(im)
    for i in range(24):
        a = math.radians(180 + i * 7.8)
        b = math.radians(180 + i * 7.8 + 3.9)
        d.polygon([(540, 1180), (540 + 1500 * math.cos(a), 1180 + 1500 * math.sin(a)), (540 + 1500 * math.cos(b), 1180 + 1500 * math.sin(b))], fill=(196, 74, 40))
    d.ellipse([360, 1000, 720, 1360], fill=(238, 214, 150))
    d.rectangle([0, 1180, W, H], fill=(30, 40, 52))
    for x, h_ in ((60, 260), (170, 420), (300, 200), (690, 330), (820, 520), (950, 280)):
        d.polygon([(x, 1200), (x + 46, 1200 - h_), (x + 92, 1200)], fill=(24, 32, 42))
    d.rectangle([420, 1090, 660, 1190], fill=(22, 26, 32)); d.polygon([(396, 1092), (540, 1000), (684, 1092)], fill=(226, 222, 212)); d.rectangle([510, 1120, 560, 1160], fill=(250, 200, 90))
    text(d, (W / 2, 1340), "WINTER", font("futura", 190), (238, 226, 196), "mm")
    text(d, (W / 2, 1500), "LIGHT", font("futura", 190), (238, 226, 196), "mm")
    fold(im).save(ART / "upstairs_poster_winter.png")


def phone():
    """Maya's own recorder, still where she left it: canon title and time, and nothing of what it heard."""
    W, H = 600, 1290
    im = Image.new("RGB", (W, H), (6, 6, 9))
    d = ImageDraw.Draw(im)
    text(d, (52, 44), "11:42", font("sansb", 34), (235, 235, 240))
    d.rounded_rectangle([490, 46, 546, 72], 7, outline=(180, 180, 186), width=3); d.rectangle([495, 51, 502, 67], fill=(224, 58, 48))
    text(d, (W / 2, 218), "Room tone • booth", font("sansb", 48), (240, 240, 244), "mm")
    text(d, (W / 2, 278), "Fri 9:04 PM", font("sans", 32), (150, 150, 158), "mm")
    n = 74
    for i in range(n):
        x = 40 + i * (W - 80) / n
        a = 12 + 26 * abs(math.sin(i * 0.9) * math.sin(i * 0.37 + 1)) + 10 * rng.random()
        if i > 60:
            a = 4
        d.line([x, 560 - a, x, 560 + a], fill=(214, 62, 52) if i <= 60 else (70, 70, 76), width=4)
    text(d, (W / 2, 760), "Storage full", font("sansb", 40), (240, 240, 244), "mm")
    text(d, (W / 2, 816), "Recording stopped and saved", font("sans", 30), (150, 150, 158), "mm")
    d.ellipse([W / 2 - 62, 980, W / 2 + 62, 1104], outline=(200, 200, 206), width=7); d.rounded_rectangle([W / 2 - 40, 1002, W / 2 + 40, 1082], 40, fill=(200, 48, 40))
    d.rounded_rectangle([200, 1248, 400, 1256], 4, fill=(120, 120, 126))
    im.save(ART / "upstairs_phone.png")


def cassette():
    """The label on the tape in her recorder. It says where and when, and nothing else."""
    W, H = 900, 440
    im = Image.new("RGB", (W, H), (222, 212, 186)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 64], fill=(152, 66, 44)); d.rectangle([0, 72, W, 84], fill=(206, 142, 62)); d.rectangle([0, 92, W, 98], fill=(86, 110, 98))
    text(d, (40, 32), "A", font("cond", 50), (232, 222, 196), "lm")
    text(d, (W - 40, 32), "60", font("cond", 46), (232, 222, 196), "rm")
    text(d, (92, 146), "home, 2008", font("marker", 84), (34, 38, 66), "lm", 1.2)
    d.line([40, 210, W - 40, 212], fill=(150, 140, 118), width=3)
    aged(im).save(ART / "upstairs_cassette.png")


if __name__ == "__main__":
    for t in sys.argv[1:] or ["brick", "labels", "papers", "jamb", "film", "tape", "powder", "notice", "posters", "phone", "cassette"]:
        globals()[t]()
        print("made", t)
