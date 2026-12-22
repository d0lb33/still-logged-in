"""The one sheet of pictures every vehicle shares: python3 blender/art_traffic.py. Writes art/traffic_sheet.png and traffic_sheet.json (name: x0, y0, x1, y1 in UV, y up).

Plates, badges, lettering, lens patterns, grilles, and patches of plain second colours (a two-tone taxi needs no material of its own)."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

ART = Path(__file__).resolve().parents[1] / "art"
F = "/System/Library/Fonts/Supplemental/"
S = 2048
rng = np.random.default_rng(77)
sheet = Image.new("RGB", (S, S), (20, 20, 20))
book, shelf = {}, [6, 6, 0]            # next x, y, height of the row


def font(name, size, index=0):
    for p in (F + name, "/System/Library/Fonts/" + name):
        if Path(p).exists():
            return ImageFont.truetype(p, size, index=index)
    raise SystemExit("no font " + name)


def put(name, im):
    """Onto the next free place, its edge colours carried 5 px outward so small sizes do not bleed."""
    w, h = im.size
    if shelf[0] + w + 6 > S:
        shelf[0], shelf[1], shelf[2] = 6, shelf[1] + shelf[2] + 12, 0
    x, y = shelf[0], shelf[1]
    assert y + h + 6 <= S, name
    a = np.pad(np.asarray(im.convert("RGB")), ((5, 5), (5, 5), (0, 0)), mode="edge")
    sheet.paste(Image.fromarray(a), (x - 5, y - 5))
    book[name] = [(x + 0.5) / S, 1 - (y + h - 0.5) / S, (x + w - 0.5) / S, 1 - (y + 0.5) / S]
    shelf[0] += w + 12
    shelf[2] = max(shelf[2], h)


def grime(im, amount=0.25, low=0.3, scale=9):
    """Road film: thicker toward the foot, gathered in blotches."""
    a = np.asarray(im.convert("RGB")).astype(float) / 255
    h, w = a.shape[:2]
    n = gaussian_filter(rng.normal(size=(h, w)), scale)
    n = (n - n.min()) / np.ptp(n)
    k = np.clip(amount * n + low * np.linspace(0, 1, h)[:, None] ** 2.5, 0, 0.9)[..., None]
    a = a * (1 - k) + np.array([0.16, 0.145, 0.12]) * k
    a += rng.normal(0, 0.012, (h, w, 1))
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def text(size, body, f, ink, ground=None, spacing=0, dy=0, squeeze=1.0):
    """Lettering fitted to the middle of a patch, drawn four times larger and brought down."""
    w, h = size[0] * 4, size[1] * 4
    t = Image.new("L", (int(w / squeeze), h), 0)
    d = ImageDraw.Draw(t)
    f = ImageFont.truetype(f.path, f.size * 4, index=f.index)
    widths = [d.textlength(c, font=f) + spacing * 4 for c in body]
    room = t.width * 0.88 / sum(widths)
    if room < 1:                                    # too long: narrower letters, not smaller ones
        return text(size, body, ImageFont.truetype(f.path, f.size // 4, index=f.index), ink, ground, spacing, dy, squeeze * room)
    x = (t.width - sum(widths) + spacing * 4) / 2
    top, bottom = d.textbbox((0, 0), body, font=f)[1::2]
    for c, q in zip(body, widths):
        d.text((x, (h - top - bottom) / 2 + dy * 4), c, font=f, fill=255)
        x += q
    t = t.resize(size, Image.LANCZOS)
    im = Image.new("RGB", size, ground) if not isinstance(ground, Image.Image) else ground.copy()
    im.paste(Image.new("RGB", size, ink), (0, 0), t)
    return im


# ---------------------------------------------------------------- plates: made-up numbers, raised figures, two bolts
def plate(number, back, ink, band=None):
    w, h = 316, 156
    im = Image.new("RGB", (w, h), back)
    d = ImageDraw.Draw(im)
    if band:
        d.rectangle((0, 0, w, 34), fill=band)
    f = font("DIN Condensed Bold.ttf", 116)
    t = text((w, h), number, f, (255, 255, 255), (0, 0, 0), 5, 16)
    m = np.asarray(t.convert("L")).astype(float) / 255
    a = np.asarray(im).astype(float) / 255
    a = a * (1 - m[..., None]) + np.array(ink) / 255 * m[..., None]
    g = gaussian_filter(m, 1.6)                                         # pressed metal: lit from above
    a += np.clip((np.roll(g, -2, 0) - np.roll(g, 2, 0)), -1, 1)[..., None] * 0.28
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    if band:
        im.paste(text((180, 26), "HARBOUR", font("Futura.ttc", 21), back, band, 5), (68, 5))
    d.rounded_rectangle((3, 3, w - 4, h - 4), 12, outline=ink, width=3)
    for x in (40, w - 40):
        d.ellipse((x - 7, 11, x + 7, 25), fill=(66, 62, 56)); d.ellipse((x - 4, 13, x + 2, 19), fill=(120, 115, 104))
    return grime(im, 0.30, 0.45)


for i, n in enumerate(("417 HKR", "J82 0MT", "903 VLE", "KP4 116", "258 RNA", "T19 743")):
    put(f"plate{i}", plate(n, (214, 208, 186), (24, 44, 78), (24, 44, 78)))
put("plate_taxi", plate("TX 2207", (206, 160, 44), (22, 20, 18)))
put("plate_police", plate("HP 034", (206, 206, 200), (28, 28, 30)))
put("plate_bus", plate("B 1109", (206, 206, 200), (28, 60, 40)))
put("plate_lorry", plate("52 710C", (206, 160, 44), (22, 20, 18)))


# ---------------------------------------------------------------- lenses. One picture carries what a lens does to its bulb: bright middle, ribs, a dark rim
def lens(w, h, color, across=16, bands=1, core=0.55, base=0.30, rim=5, round_=False):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    u, v = (x + 0.5) / w, (y + 0.5) / h
    rib = 0.5 + 0.5 * np.cos(2 * math.pi * x / across)
    k = np.zeros((h, w))
    for i in range(bands):
        cx = (i + 0.5) / bands
        k += np.exp(-(((u - cx) * bands / 0.42) ** 2 + ((v - 0.5) / 0.42) ** 2))
    l = base + core * k
    l *= 0.62 + 0.38 * rib ** 0.7
    l *= 0.94 + 0.06 * np.cos(2 * math.pi * y / 22)
    if round_:
        q = np.hypot(u - 0.5, v - 0.5) * 2
        l *= 1 - 0.8 * np.clip((q - 0.90) / 0.08, 0, 1)
    else:
        e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
        l *= 0.35 + 0.65 * np.clip(e / rim, 0, 1)
    a = np.clip(l, 0, 1)[..., None] * np.array(color)
    a = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - 0.055)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


put("lens_head", lens(256, 160, (0.92, 0.90, 0.82), 14, 1, 0.9, 0.16))
put("lens_round", lens(200, 200, (0.92, 0.90, 0.82), 14, 1, 0.9, 0.16, round_=True))
put("lens_clear", lens(128, 96, (0.62, 0.63, 0.62), 10, 1, 0.4, 0.35))
put("lens_red", lens(192, 128, (0.62, 0.012, 0.006), 12, 1, 0.8, 0.30))
put("lens_red2", lens(256, 96, (0.62, 0.012, 0.006), 8, 3, 0.8, 0.26))
put("lens_amber", lens(128, 128, (0.85, 0.17, 0.004), 10, 1, 0.75, 0.28))
put("lens_blue", lens(192, 96, (0.02, 0.09, 0.80), 12, 2, 0.8, 0.30))
put("lens_flash", lens(192, 96, (0.80, 0.014, 0.010), 12, 2, 0.8, 0.30))
put("cat_eye", grime(lens(96, 48, (0.42, 0.008, 0.005), 6, 1, 0.3, 0.5), 0.2, 0.2))


# ---------------------------------------------------------------- plain second colours, not quite plain
def patch(rgb, w=160, h=160, amount=0.16, low=0.0):
    return grime(Image.new("RGB", (w, h), rgb), amount, low, 16)


for n, c in dict(red=(92, 14, 16), cream=(206, 192, 158), white=(196, 198, 194), navy=(20, 28, 48), green=(24, 58, 46), grey=(112, 114, 112), rust=(92, 54, 34), tan=(134, 104, 74), black=(18, 18, 19)).items():
    put("c_" + n, patch(c, 112, 112))


# ---------------------------------------------------------------- things that light up: signs and boards. Black is off
def board(body, w, h, size, ink=(255, 176, 40), route=None):
    """A blind: letters printed on a roll, lit from behind."""
    im = Image.new("RGB", (w, h), (7, 7, 6))
    f = font("DIN Condensed Bold.ttf", size)
    if route:
        q = int(h * 1.0)
        im.paste(text((w - q, h), body, f, ink, (7, 7, 6), 4, 3), (q, 0))
        im.paste(text((q, h), route, font("DIN Condensed Bold.ttf", int(size * 1.12)), ink, (7, 7, 6), 0, 3), (0, 0))
        ImageDraw.Draw(im).rectangle((q - 3, 0, q, h), fill=(1, 1, 1))
    else:
        im.paste(text((w, h), body, f, ink, (7, 7, 6), 2, 3), (0, 0))
    a = np.asarray(im).astype(float)
    x = np.linspace(-1, 1, w)[None, :, None]
    a *= 0.80 + 0.20 * np.cos(x * 9) ** 2                               # three tubes behind
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


put("board_front", board("HARBOUR ST", 760, 132, 118, (255, 214, 120), "9"))
put("board_nine", board("9", 160, 132, 128, (255, 214, 120)))
taxi = Image.new("RGB", (300, 96), (255, 222, 150))
taxi = text((300, 96), "TAXI", font("Futura.ttc", 72, 2), (110, 8, 8), taxi, 14, 2)
put("taxi_sign", taxi)
warm = np.ones((64, 256, 3)) * np.array([255, 226, 176]) * (0.80 + 0.20 * np.cos(np.linspace(-1.4, 1.4, 256)))[None, :, None]
put("light_warm", Image.fromarray(warm.astype(np.uint8)))
fall = np.linspace(0.74, 0.30, 64)[:, None, None]                          # a lit wall: bright under the tubes, dimmer at the sill
put("light_dim", Image.fromarray((np.ones((64, 128, 3)) * np.array([255, 214, 150]) * fall).astype(np.uint8)))
put("light_dash", Image.new("RGB", (32, 32), (12, 26, 18)))


# ---------------------------------------------------------------- lettering on bodies
put("fish_quay", grime(text((900, 250), "FISH QUAY", font("Futura.ttc", 150, 4), (24, 52, 92), Image.new("RGB", (900, 250), (183, 185, 181)), 12, 2), 0.0, 0.0, 22))
put("ice", grime(text((420, 250), "ICE", font("Futura.ttc", 210, 4), (150, 22, 24), Image.new("RGB", (420, 250), (183, 185, 181)), 14, 4), 0.0, 0.0, 22))
put("police", grime(text((620, 132), "POLICE", font("Futura.ttc", 108, 4), (20, 28, 48), Image.new("RGB", (620, 132), (196, 198, 194)), 14, 1), 0.12, 0.0))
put("unit", grime(text((180, 100), "34", font("Futura.ttc", 84, 4), (196, 198, 194), Image.new("RGB", (180, 100), (20, 28, 48)), 4, 1), 0.12, 0.0))
put("transit", grime(text((900, 96), "HARBOUR TRANSIT", font("Futura.ttc", 62, 2), (206, 192, 158), Image.new("RGB", (900, 96), (92, 14, 16)), 10, 1), 0.10, 0.0))
put("fleet", grime(text((160, 80), "2207", font("Futura.ttc", 52, 2), (206, 192, 158), Image.new("RGB", (160, 80), (92, 14, 16)), 3, 1), 0.12, 0.0))
put("fare", grime(text((420, 90), "HARBOUR CABS", font("Futura.ttc", 46, 2), (92, 14, 16), Image.new("RGB", (420, 90), (206, 192, 158)), 4, 1), 0.12, 0.0))

# makes and models that do not exist
for n, b in dict(b_sedan="CORRAN 1.8", b_hatch="PIPIT", b_estate="WAYLAND GL", b_taxi="OSTREL", b_coupe="VESPERINE", b_pickup="DRAYMAN", b_van="TENDER 20", b_bus="HALCYARD", b_lorry="HOLLIN 75", b_police="CORRAN V6").items():
    put(n, text((260, 40), b, font("Futura.ttc", 27, 0), (206, 206, 200), (12, 12, 13), 5, 0))


# ---------------------------------------------------------------- grilles, for the far-away copies and deep behind the bars
def grille(w, h, step, upright=False):
    a = np.zeros((h, w, 3))
    x = np.arange(w) if upright else np.arange(h)
    p = (x % step) / step
    l = np.where(p < 0.38, 0.30 * np.abs(np.sin(p / 0.38 * math.pi)) ** 0.6, 0.015)
    a += (l[None, :, None] if upright else l[:, None, None])
    a = np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
    return grime(Image.fromarray((a * 255).astype(np.uint8)), 0.2, 0.2)


put("grille_h", grille(320, 96, 12))
put("grille_v", grille(320, 96, 10, True))
seat = np.zeros((128, 128, 3)) + np.array([62, 24, 22])
for i in range(0, 128, 16):
    seat[:, i:i + 3] = (84, 60, 32); seat[(i + 8) % 128, :] = (28, 30, 40)
put("moquette", grime(Image.fromarray(seat.astype(np.uint8)), 0.3, 0.0))
ad = text((640, 150), "THE MARLOW  ·  FAREWELL SEASON", font("Futura.ttc", 36, 2), (226, 206, 160), (70, 12, 16), 3, 0)
ImageDraw.Draw(ad).rectangle((6, 6, 633, 143), outline=(190, 150, 80), width=3)
put("advert", grime(ad, 0.2, 0.1))

sheet.save(ART / "traffic_sheet.png")
(ART / "traffic_sheet.json").write_text(json.dumps(book, indent=1))
print(len(book), "pictures, used down to", shelf[1] + shelf[2], "of", S)
