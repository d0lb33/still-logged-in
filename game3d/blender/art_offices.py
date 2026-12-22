"""Paper, paint and printed things for the two offices: python3 art_offices.py [name...]. Writes art/office_*.png and scans/own_office_*/"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from scipy.ndimage import gaussian_filter, map_coordinates

from art import ART, SCANS, font, noise

rng = np.random.default_rng(1961)
HAND, SCRIPT, SAVOYE = "Bradley Hand Bold.ttf", "SnellRoundhand.ttc", "Savoye LET.ttc"


# ---------------------------------------------------------------- tools
def sheet(w, h, color, blotch=0.03, fibre=0.012, edge=0.10):
    """Old paper: colour 0..255, browner toward its edges."""
    y, x = np.mgrid[0:h, 0:w]
    d = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) / min(w, h)
    a = np.ones((h, w, 3)) * np.array(color) / 255
    a *= (1 + blotch * noise(h, w, min(w, h) / 9, False) + fibre * noise(h, w, 1.1, False))[..., None]
    a *= 1 - edge * np.exp(-d / 0.05)[..., None] * np.array([0.6, 0.9, 1.3])
    return a


def ink(a, mask, color, strength=0.92, skip=0.12):
    """Lay a drawn mask (PIL L image) into the paper the way a pen does: darker where it paused, thin where it ran."""
    m = np.asarray(mask, np.float32) / 255
    h, w = m.shape
    m = m * np.clip(1 - skip + skip * noise(h, w, 9, False), 0.25, 1.15) * strength
    return a * (1 - m[..., None]) + np.array(color) / 255 * m[..., None]


def layer(a):
    im = Image.new("L", (a.shape[1], a.shape[0]), 0)
    return im, ImageDraw.Draw(im)


def write(im, text, x, y, f, wobble=0.03, lean=0.0, gap=1.0):
    """Handwriting: every letter sits a little differently."""
    s = f.size
    base = 0.0
    for c in text:
        base += rng.normal(0, wobble * s * 0.35)
        base *= 0.8
        q = Image.new("L", (int(s * 2.2), int(s * 2.4)), 0)
        ImageDraw.Draw(q).text((s * 0.5, s * 0.5), c, font=f, fill=255)
        q = q.rotate(rng.normal(0, 25 * wobble) + lean, Image.BICUBIC, center=(s, s * 1.4))
        im.paste(255, (int(x - s * 0.5), int(y - s * 0.5 + base)), q)
        x += f.getlength(c) * gap + rng.normal(0, wobble * s * 0.2)
    return x


def stroke(d, pts, width, wob=1.5):
    p = [(x + rng.normal(0, wob), y + rng.normal(0, wob)) for x, y in pts]
    d.line(p, fill=255, width=width, joint="curve")


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(ART / ("office_" + name + ".png"))
    print("art", name, a.shape[1], a.shape[0])


def surface(name, color, height, rough, depth=4.0):
    d = SCANS / ("own_office_" + name)
    d.mkdir(exist_ok=True)
    gx, gy = np.gradient(height, axis=1) * depth, np.gradient(height, axis=0) * depth
    n = np.dstack([-gx, gy, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    for k, a in (("color", color), ("normal", n * 0.5 + 0.5), ("rough", np.repeat(rough[..., None], 3, 2))):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / (k + ".jpg"), quality=94)
    print("scan", name, color.shape[1], color.shape[0])


def scanned(name, part, w, h, metres, wide):
    """A piece of a real scan at the size it has in life."""
    im = Image.open(SCANS / name / (part + ".jpg")).convert("RGB")
    k = w / wide * metres
    im = im.resize((int(k), int(k)), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    return np.tile(a, (h // a.shape[0] + 1, w // a.shape[1] + 1, 1))[:h, :w].copy()


def dents(w, h, count, long=60):
    """Scratches as a height map, 0 or below."""
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y, a, l = rng.uniform(0, w), rng.uniform(0, h), rng.normal(0, 0.7), rng.exponential(long)
        d.line([x, y, x + l * np.cos(a), y + l * np.sin(a)], fill=int(rng.uniform(60, 255)), width=int(rng.integers(1, 3)))
    return np.asarray(im, np.float32) / 255


# ---------------------------------------------------------------- the ledger
def ruled(right):
    W, H = 1400, 2048
    a = sheet(W, H, (232, 224, 198), 0.02, 0.012, 0.16)
    im, d = layer(a)                               # faint blue lines
    for y in range(330, H - 90, 62):
        d.line([40, y, W - 40, y], fill=150, width=2)
    a = ink(a, im, (92, 128, 156), 0.6, 0.1)
    im, d = layer(a)                               # red money columns, as an account book has
    xs = (190, 205, 1010, 1090, 1180, 1190, 1290) if not right else (110, 210, 225, 1010, 1090, 1180, 1190, 1290)
    for x in xs:
        d.line([x, 250, x, H - 60], fill=170, width=2)
    d.line([40, 250, W - 40, 250], fill=200, width=4)
    d.line([40, 262, W - 40, 262], fill=200, width=2)
    a = ink(a, im, (170, 60, 56), 0.6, 0.1)
    im, d = layer(a)
    d.text((W / 2, 118), "THE MARLOW  •  PAYROLL", font=font("Bodoni 72.ttc", 52), fill=255, anchor="mm")
    d.text((W - 150 if right else 150, 116), "92", font=font("Bodoni 72.ttc", 86), fill=255, anchor="mm")
    for x, t in ((600, "NAME"), (1050, "HRS"), (1135, "$"), (1240, "¢")):
        d.text((x, 214), t, font=font("Bodoni 72.ttc", 30), fill=220, anchor="mm")
    return ink(a, im, (40, 40, 44), 0.86), W, H


def ledger():
    """Page 92, both sides of the fold, word for word as the record has it."""
    blue, black = (28, 34, 92), (26, 24, 28)
    cap, hand = font("Bodoni 72.ttc", 50, 2), font(SCRIPT, 78, 0)
    a, W, H = ruled(False)
    im, d = layer(a)
    write(im, "Oct 2, 2008  •  duty sheet", 245, 302, font(SCRIPT, 80, 0), 0.02)
    a = ink(a, im, black)
    row = lambda k: 516 + k * 124
    im, d = layer(a)
    d.text((240, row(0)), "DOOR LEAD", font=cap, fill=255)
    write(im, "Matinee", 240, row(1) - 24, hand, 0.02)
    write(im, "Daniel Vale", 590, row(1) - 24, hand, 0.02)
    write(im, "Evening", 240, row(2) - 24, hand, 0.02)
    e = write(im, "Daniel Vale", 590, row(2) - 24, hand, 0.02)
    a = ink(a, im, blue)
    im, d = layer(a)                               # crossed out with one steady ruled line, then once more by hand
    stroke(d, [(575, row(2) + 34), (e + 18, row(2) + 28)], 7, 1)
    stroke(d, [(585, row(2) + 48), (740, row(2) + 38), (e + 8, row(2) + 42)], 4, 3)
    write(im, "Correction", 240, row(3) - 24, hand, 0.03)
    write(im, "Ruth Vale, 7 to close", 590, row(3) - 24, font(SCRIPT, 78, 0), 0.03, 0, 0.96)
    a = ink(a, im, black, 0.96)
    save(bend(a, 0.35), "ledger_l")
    a, W, H = ruled(True)
    im, d = layer(a)
    d.text((260, row(0)), "PROJECTION", font=cap, fill=255)
    write(im, "Evening", 260, row(1) - 24, hand, 0.02)
    write(im, "Daniel Vale,", 580, row(1) - 24, hand, 0.02)
    write(im, "covering for Len", 580, row(2) - 24, hand, 0.02)
    d.text((260, row(4)), "TRAINEE", font=cap, fill=255)
    write(im, "Evening", 260, row(5) - 24, hand, 0.02)
    write(im, "I. Reyes  •  shadow door lead", 520, row(5) - 24, font(SCRIPT, 74, 0), 0.02, 0, 0.93)
    a = ink(a, im, blue)
    im, d = layer(a)
    write(im, "Change signed by R. Vale and D. Vale", 260, row(7) - 24, font(SCRIPT, 72, 0), 0.03, 0, 0.93)
    write(im, "at 6:50.  No overtime.", 260, row(8) - 24, font(SCRIPT, 72, 0), 0.03, 0, 0.96)
    write(im, "R. Vale", 330, row(9) + 20, font(SAVOYE, 150), 0.02, 4)
    a = ink(a, im, black, 0.96)
    im, d = layer(a)
    write(im, "D. Vale", 830, row(9) + 10, font("Brush Script.ttf", 118), 0.03, 7, 0.92)
    a = ink(a, im, blue, 0.95)
    # a cup stood here once, years ago
    y, x = np.mgrid[0:H, 0:W]
    r = np.hypot(x - 1130, y - 1790) + 5 * noise(H, W, 30, False)
    a *= 1 - (0.13 * np.exp(-((r - 200) / 9) ** 2) + 0.03 * (r < 200))[..., None] * np.array([0.5, 0.9, 1.4])
    save(bend(a, 0.6), "ledger_r")


def bend(a, px):
    """Tiny waviness so ruled lines are not from a machine."""
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dy = px * 2 * noise(h, w, 120, False)
    return np.dstack([map_coordinates(a[..., c], [y + dy, x], order=1, mode="nearest") for c in range(3)])


# ---------------------------------------------------------------- the keys corner of the cash office
def nailboard():
    """Two rows of numbers brushed on by hand in 1961, and the arcs that swinging passes have rubbed into the paint."""
    W, H, wide = 2048, 912, 0.92
    wood = scanned("kitchen_wood", "color", W, H, 0.9, wide).transpose(0, 1, 2)
    base = np.array([0.20, 0.27, 0.23]) * (0.86 + 0.5 * wood.mean(2, keepdims=True))
    hgt = 0.35 * wood.mean(2)
    k = W / wide
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    rub = np.zeros((H, W), np.float32)
    y, x = np.mgrid[0:H, 0:W]
    f = font("GillSans.ttc", 74, 1)
    for i in range(24):
        cx, cy = W * (0.06 + (i % 12) * 0.08), H * (0.27 if i < 12 else 0.70)
        t = str(i + 1)
        q = Image.new("L", (240, 160), 0)
        ImageDraw.Draw(q).text((120, 80), t, font=f, fill=255, anchor="mm")
        q = q.rotate(rng.normal(0, 2.5), Image.BICUBIC)
        im.paste(255, (int(cx - 120), int(cy - 160)), q)
        busy = {7: 1.0, 23: 1.5, 5: 0.9, 10: 0.7}.get(i, rng.uniform(0.1, 0.55))
        r, a = np.hypot(x - cx, y - cy), np.arctan2(x - cx, y - cy)
        for rr in (0.045, 0.062, 0.115, 0.150):
            rub += busy * 0.95 * np.exp(-((r - rr * k * rng.uniform(0.94, 1.06)) / rng.uniform(4, 11)) ** 2) * np.exp(-(a / rng.uniform(0.2, 0.42)) ** 2)
        rub += busy * 0.9 * np.exp(-(r / 16) ** 2)
    rub = np.clip(rub * (0.65 + 0.35 * noise(H, W, 5, False)), 0, 1)
    paint = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255
    paint *= np.clip(0.9 + 0.16 * noise(H, W, (2, 16), False), 0, 1) * (1 - 0.75 * rub)
    under = wood * np.array([0.72, 0.50, 0.33]) * 1.25
    c = base * (1 - rub[..., None]) + under * rub[..., None]
    c = c * (1 - paint[..., None]) + np.array([0.80, 0.74, 0.58]) * paint[..., None]
    e = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    chip = np.clip((noise(H, W, 7, False) * 0.6 + 1.3 - e / 7), 0, 1)
    c = c * (1 - chip[..., None]) + under * chip[..., None]
    c *= (1 + 0.05 * noise(H, W, 60, False))[..., None]
    surface("nailboard", c, gaussian_filter(hgt + 0.25 * paint - 0.2 * rub - 0.2 * chip, 0.8), np.clip(0.46 + 0.2 * rub + 0.04 * noise(H, W, 20, False), 0, 1), 5)


def cashtop():
    """The top of the ticket cupboard under the board: sixty years of cups, one ring from tonight, still wet."""
    W, H, wide = 2048, 1024, 0.98
    k = W / wide
    c = scanned("wood_table_worn", "color", W, H, 1.1, wide) * np.array([1.22, 1.16, 1.05])
    r_ = scanned("wood_table_worn", "rough", W, H, 1.1, wide).mean(2)
    s = dents(W, H, 420, 50)
    old = noise(H, W, 60, False)
    c *= (1 + 0.06 * old - 0.16 * s)[..., None]
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    for cx, cy, rr, amt in ((420, 610, 0.041, 0.16), (505, 560, 0.041, 0.10), (1190, 760, 0.036, 0.12), (900, 250, 0.047, 0.08)):   # dry old rings: pale, bloomed varnish
        r = np.hypot(x - cx, y - cy) + 2.5 * noise(H, W, 14, False)
        c += (amt * np.exp(-((r - rr * k) / 6) ** 2) * np.clip(0.7 + 0.5 * noise(H, W, 30, False), 0, 1.2))[..., None] * np.array([1, 0.92, 0.8])
    rough = np.clip(0.34 + 0.45 * (r_ - r_.mean()) + 0.16 * s + 0.03 * old, 0.12, 0.9)
    # tonight's: under nail 24. x along the board, y toward the room
    cx, cy = W * RING[0], H * RING[1]
    n1, n2 = noise(H, W, 26, False), noise(H, W, 7, False)
    r = np.hypot((x - cx), (y - cy) * 1.05) + 4.0 * n1 + 1.1 * n2
    R = 0.0265 * k
    a = np.arctan2(y - cy, x - cx)
    thick = 6.5 + 4.0 * np.cos(a - 0.9) + 1.5 * np.sin(3 * a)
    band = np.clip(1.25 * np.exp(-(np.abs(r - R) / thick) ** 2.6), 0, 1)
    soak = np.clip(np.exp(-(np.maximum(np.abs(r - R) - 5, 0) / 9) ** 1.6), 0, 1)
    pool = np.clip(1.4 - np.hypot(x - cx - 10, (y - cy) * 1.2) / (0.0075 * k) + 0.2 * n2, 0, 1)
    for dx, dy, q in ((0.041, 0.017, 0.0032), (-0.037, 0.026, 0.0022), (0.012, 0.050, 0.0038), (0.052, -0.012, 0.0016), (-0.020, -0.040, 0.0018), (0.024, 0.066, 0.0014)):
        band = np.maximum(band, np.clip(2.2 - 1.4 * np.hypot(x - cx - dx * k, y - cy - dy * k) / (q * k), 0, 1))
    wet = np.clip(np.maximum(band, pool * 0.9), 0, 1)
    damp = np.clip(np.maximum(soak * 0.55, wet), 0, 1)
    c = c * (1 - 0.66 * damp[..., None] * np.array([0.92, 1.0, 1.06]))
    rough = rough * (1 - wet) + 0.03 * wet
    hgt = scanned("wood_table_worn", "normal", W, H, 1.1, wide)[..., 1] * 0.5
    surface("cashtop", c, gaussian_filter(hgt * (1 - wet) - 0.3 * s * (1 - wet) + 0.9 * gaussian_filter(wet, 2.5), 0.7), rough, 5)


RING = (0.913, 0.133)   # where the wet pass hung, as a fraction of the cupboard top; offices.py uses the same


def passes():
    W, H = 700, 1080
    def card(back, top, lines, number, name):
        a = np.ones((H, W, 3)) * np.array(back) / 255
        im = Image.fromarray((a * 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 210], fill=top)
        d.text((W / 2, 108), "THE MARLOW", font=font("Futura.ttc", 74, 2), fill=(236, 226, 200), anchor="mm")
        for k in range(9):                                  # the house fan
            t = np.radians(200 + k * 17.5)
            d.line([W / 2, 470, W / 2 + 190 * np.cos(t), 470 + 190 * np.sin(t)], fill=(236, 226, 200), width=13)
        d.pieslice([W / 2 - 44, 426, W / 2 + 44, 514], 180, 360, fill=(236, 226, 200))
        if number:
            d.text((W / 2, 660), number, font=font("Futura.ttc", 250, 2), fill=(240, 234, 216), anchor="mm")
        for i, t in enumerate(lines):
            d.text((W / 2, 850 + i * 74), t, font=font("Futura.ttc", 58 if i == 0 else 40), fill=(236, 226, 200), anchor="mm")
        a = np.asarray(im, np.float32) / 255
        s = dents(W, H, 260, 45)
        a = a * (1 - 0.0 * s[..., None]) + 0.10 * s[..., None]
        a *= (1 + 0.03 * noise(H, W, 50, False))[..., None]
        save(a, name)
    card((22, 66, 140), (12, 36, 84), ("PROJECTION", "TAP IN  •  TAP OUT"), "24", "pass24")
    for n in ("6", "11", "17"):
        card((112, 112, 108), (62, 62, 60), ("FRONT OF HOUSE", "RETURN TO CASH OFFICE"), n, "pass" + n)
    a = np.ones((H, W, 3)) * np.array([228, 226, 218]) / 255
    a[90:250] = np.array([34, 30, 30]) / 255
    im, d = layer(a)
    for i, t in enumerate(("Property of the Marlow.", "Give it back before you go home.", "", "If found, post in any mailbox.", "We'll pay the stamp.")):
        d.text((60, 330 + i * 60), t, font=font("Futura.ttc", 38), fill=255)
    for x in range(70, 620, 9):
        if rng.random() > 0.4:
            d.rectangle([x, 830, x + int(rng.integers(2, 7)), 960], fill=255)
    d.text((W / 2, 1000), "0024 1961 08", font=font("Courier New Bold.ttf", 40), fill=255, anchor="mm")
    a = ink(a, im, (40, 40, 44), 0.9, 0.05)
    q = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))          # embossed label tape, stuck on crooked
    t = Image.new("RGB", (330, 84), (30, 30, 34))
    ImageDraw.Draw(t).text((165, 42), "SPARE", font=font("DIN Alternate Bold.ttf", 66), fill=(226, 226, 222), anchor="mm")
    m = Image.new("L", t.size, 255)
    q.paste(t.rotate(4, expand=True, resample=Image.BICUBIC), (190, 660), m.rotate(4, expand=True))
    a = np.asarray(q, np.float32) / 255
    save(a * (1 - 0.08 * dents(W, H, 200, 60))[..., None], "pass_back")


# ---------------------------------------------------------------- clock, calendar, notices
def clock():
    N = 1400
    a = sheet(N, N, (226, 216, 186), 0.03, 0.006, 0.0)
    y, x = np.mgrid[0:N, 0:N]
    r = np.hypot(x - N / 2, y - N / 2) / (N / 2)
    a *= 1 - 0.22 * np.clip((r - 0.7) / 0.3, 0, 1)[..., None] ** 2 * np.array([0.7, 1, 1.4])
    im, d = layer(a)
    for m in range(60):
        t = np.radians(m * 6)
        q0, q1 = (0.86, 0.95) if m % 5 == 0 else (0.915, 0.95)
        d.line([N / 2 * (1 + q0 * np.sin(t)), N / 2 * (1 - q0 * np.cos(t)), N / 2 * (1 + q1 * np.sin(t)), N / 2 * (1 - q1 * np.cos(t))], fill=255, width=15 if m % 5 == 0 else 5)
    for h in range(1, 13):
        t = np.radians(h * 30)
        d.text((N / 2 * (1 + 0.70 * np.sin(t)), N / 2 * (1 - 0.70 * np.cos(t))), str(h), font=font("Futura.ttc", 150), fill=255, anchor="mm")
    d.text((N / 2, N * 0.335), "MERIDIAN", font=font("Futura.ttc", 38), fill=230, anchor="mm")
    d.text((N / 2, N * 0.665), "ELECTRIC", font=font("Futura.ttc", 26), fill=200, anchor="mm")
    save(ink(a, im, (30, 28, 28), 0.93, 0.04), "clock")


def calendar():
    W, H = 900, 1300
    a = sheet(W, H, (236, 230, 212), 0.015, 0.008, 0.05)
    im, d = layer(a)
    d.text((W / 2, 520), "OCTOBER", font=font("Futura.ttc", 88, 2), fill=255, anchor="mm")
    for i, t in enumerate("SMTWTFS"):
        d.text((108 + i * 114, 620), t, font=font("Futura.ttc", 38, 2), fill=230, anchor="mm")
    for n in range(1, 32):                                  # the first was a Thursday
        c = n + 3
        d.text((108 + c % 7 * 114, 700 + c // 7 * 112), str(n), font=font("Futura.ttc", 52), fill=255, anchor="mm")
    a = ink(a, im, (40, 36, 36), 0.9, 0.04)
    im, d = layer(a)
    cx, cy = 108 + 5 * 114, 700
    stroke(d, [(cx + 52 * np.cos(t), cy + 46 * np.sin(t)) for t in np.linspace(0.3, 6.9, 40)], 7, 1.2)
    write(im, "last one", 430, 735, font(HAND, 40), 0.03)
    a = ink(a, im, (170, 24, 22), 0.9)
    pic = ImageOps.fit(Image.open(ART / "fire_front.png").convert("L").crop((60, 60, 1200, 900)), (W - 100, 410))
    y, x = np.mgrid[0:410, 0:W - 100]                       # the upper half: a harbour at evening, printed in two inks
    sea = np.zeros((410, W - 100))
    sea = 0.75 - 0.35 * y / 410 + 0.05 * noise(410, W - 100, (3, 60), False)
    sea[y > 250] = (0.36 + 0.10 * noise(410, W - 100, (2, 26), False))[y > 250]
    hill = 250 - 40 * np.exp(-((x - 200) / 150) ** 2) - 24 * np.exp(-((x - 520) / 220) ** 2)
    sea[(y > hill) & (y <= 250)] = 0.22
    for bx, bh in ((300, 90), (430, 130), (640, 70)):
        sea[(np.abs(x - bx) < 3) & (y > 262 - bh) & (y < 266)] = 0.12
        sea[(np.abs(x - bx) < 38 - (y - 258) * 1.2) & (y > 258) & (y < 274)] = 0.10
    c = np.array([0.16, 0.22, 0.30]) + (np.array([0.93, 0.76, 0.56]) - np.array([0.16, 0.22, 0.30])) * np.clip(sea, 0, 1)[..., None]
    a[50:460, 50:W - 50] = c
    save(a, "calendar")


def notices():
    def typed(name, w, h, color, lines, f="Courier New Bold.ttf", size=40, x=70, y=90, step=1.6, col=(34, 32, 36), hand=None):
        a = sheet(w, h, color, 0.02, 0.01, 0.08)
        im, d = layer(a)
        for i, t in enumerate(lines):
            d.text((x + rng.normal(0, 1), y + i * size * step), t, font=font(f, size), fill=int(rng.uniform(215, 255)))
        a = ink(a, im, col, 0.88, 0.14)
        if hand:
            for t, hx, hy, s, c in hand:
                im, d = layer(a)
                write(im, t, hx, hy, font(HAND, s), 0.03, 2)
                a = ink(a, im, c, 0.92)
        save(a, name)
    typed("note_cash", 900, 1160, (238, 230, 206), ["CASHING UP", "", "1. Lock the door.", "2. Count the float first.", "3. Bag the notes. Weigh the coin.", "4. Two people sign. Always two.", "5. Lights. Heater. Door."],
          hand=(("and stop taking my pens", 150, 800, 54, (24, 40, 110)), ("- K.", 640, 880, 60, (24, 40, 110))))
    typed("note_keys", 900, 640, (240, 214, 120), [""], hand=(("KEYS go in the tray", 70, 90, 76, (28, 26, 30)), ("under my light board.", 70, 200, 76, (28, 26, 30)), ("I have to sign for the lot.", 70, 310, 70, (28, 26, 30)), ("Kit", 560, 440, 92, (28, 26, 30))))
    typed("note_pay", 900, 560, (244, 240, 230), [""], hand=(("Pay envelopes. Last ones.", 60, 90, 72, (150, 22, 22)), ("Take the stapler too", 60, 230, 66, (28, 26, 30)), ("if you want it.", 60, 320, 66, (28, 26, 30))))
    typed("tillslip", 420, 1500, (242, 238, 226), ["   THE MARLOW", "   CLOSING  Z", "", "ADULT      188", "CHILD       41", "SENIOR      63", "FREE        19", "", "HOUSE      311", "", "SWEETS", "POPCORN", "", "  THANK YOU", "", "NO SALE", "NO SALE", "NO SALE"], size=38, x=36, y=70, step=1.75, col=(70, 50, 110))
    typed("tape", 420, 1500, (242, 238, 226), ["      4.00 +", "      4.00 +", "     12.50 +", "      7.25 +", "     18.00 +", "      4.00 +", "     49.75 S", "", "     49.75 +", "    311.00 +", "      1.00 -", "    359.75 *", "", "    359.75 +", "      0.00 *", "      0.00 *"], size=42, x=40, y=60, step=1.85, col=(60, 40, 90))


def tickets():
    """One repeat of roll tickets: two tickets, perforations between."""
    W, H = 1200, 560
    a = sheet(W, H, (214, 96, 66), 0.015, 0.02, 0.0)
    im, d = layer(a)
    for k in range(2):
        x0 = k * W / 2
        d.rectangle([x0 + 26, 26, x0 + W / 2 - 26, H - 26], outline=255, width=6)
        d.text((x0 + W / 4, 96), "THE MARLOW", font=font("Futura.ttc", 62, 2), fill=255, anchor="mm")
        d.text((x0 + W / 4, 250), "ADMIT", font=font("Bodoni 72.ttc", 130, 2), fill=255, anchor="mm")
        d.text((x0 + W / 4, 376), "ONE", font=font("Bodoni 72.ttc", 130, 2), fill=255, anchor="mm")
        d.text((x0 + W / 4, 484), "19260%d" % (71 + k), font=font("Courier New Bold.ttf", 52), fill=255, anchor="mm")
        for y in range(8, H, 28):
            d.ellipse([x0 - 6, y, x0 + 6, y + 13], fill=255)
    a = ink(a, im, (54, 14, 12), 0.88, 0.1)
    surface("tickets", a, 0.2 * noise(H, W, 1.2), np.full((H, W), 0.85), 1)


def labels():
    """Names under the pigeonholes. Some have been peeled off; some were never anybody."""
    W, H = 2048, 1024
    a = np.ones((H, W, 3)) * 0.2
    names = ["Kit", "Sam", "Maya", "Denny", "Ruth", "Len", "Usher 1", "Usher 2", "Sweets", "", "Lost & found", "", "Post", "Rota", "Float", ""]
    for i, n in enumerate(names):
        x, y = i % 4 * 512, i // 4 * 256
        c = sheet(512, 256, (232, 224, 200) if n not in ("Len",) else (206, 186, 140), 0.02, 0.01, 0.12)
        if n:
            im, d = layer(c)
            f = font(HAND, 118 if len(n) < 7 else 72)
            write(im, n, 256 - f.getlength(n) / 2, 70 if len(n) < 7 else 92, f, 0.03)
            c = ink(c, im, (28, 28, 34) if n != "Len" else (96, 78, 60), 0.93)
        else:
            c *= 0.80 + 0.06 * noise(256, 512, 16, False)[..., None]
        a[y:y + 256, x:x + 512] = c
    save(a, "labels")
    for n in ("MAYA", "DENNY"):
        c = sheet(1000, 460, (206, 172, 112), 0.03, 0.02, 0.1)
        im, d = layer(c)
        d.text((60, 50), "PAY", font=font("Futura.ttc", 40), fill=230)
        d.line([60, 330, 940, 330], fill=170, width=3)
        d.text((60, 346), "WEEK ENDING  OCT 2", font=font("Futura.ttc", 34), fill=220)
        c = ink(c, im, (70, 50, 34), 0.85)
        im, d = layer(c)
        write(im, n.title() if n != "MAYA" else "Maya V.", 260, 170, font(HAND, 130), 0.03, 2)
        save(ink(c, im, (24, 30, 88), 0.94), "pay_" + n.lower())


def seating():
    """The framed plan: rows A to N with no I, 24 seats a row about one centre aisle, as the house is built (rooms/house.py)."""
    W, H = 2000, 1500
    a = sheet(W, H, (214, 202, 168), 0.03, 0.01, 0.10)
    im, d = layer(a)
    f = lambda s, i=0: font("Bodoni 72.ttc", s, i)
    d.rectangle([60, 60, W - 60, H - 60], outline=255, width=5)
    d.rectangle([78, 78, W - 78, H - 78], outline=220, width=2)
    d.text((W / 2, 150), "THE MARLOW", font=f(104, 2), fill=255, anchor="mm")
    d.text((W / 2, 232), "Plan of the House  •  1926", font=f(44, 1), fill=230, anchor="mm")
    d.rounded_rectangle([W / 2 - 430, H - 168, W / 2 + 430, H - 116], 12, outline=255, width=5)
    d.text((W / 2, H - 143), "SCREEN", font=f(36, 2), fill=255, anchor="mm")
    fill = Image.new("L", (W, H), 0)
    df = ImageDraw.Draw(fill)
    for r, name in enumerate("ABCDEFGHJKLMN"):               # A nearest the screen; the ends of a row bend toward it
        y0 = H - 290 - r * 72
        bend = lambda x: ((x - W / 2) / 760) ** 2 * 58
        for s in range(24):
            k = s - 11.5
            x = W / 2 + k * 55 + (52 if k > 0 else -52)
            y = y0 + bend(x)
            d.rounded_rectangle([x - 21, y - 20, x + 21, y + 20], 8, outline=230, width=3)
            df.rounded_rectangle([x - 19, y - 18, x + 19, y + 18], 7, fill=150)
            d.text((x, y), str(s + 1), font=f(21), fill=200, anchor="mm")
        for x in (W / 2 - 790, W / 2, W / 2 + 790):
            d.text((x, y0 + bend(x)), name, font=f(36), fill=235, anchor="mm")
    a = ink(a, fill, (150, 44, 36), 0.55, 0.3)
    a = ink(a, im, (44, 36, 32), 0.9, 0.08)
    save(a, "seating")


def licences():
    for name, head, sub, body, color, seal in (
            ("licence1", "Harbor County", "LICENSE FOR PUBLIC ENTERTAINMENT", ("The premises known as THE MARLOW", "are approved for the exhibition of", "moving pictures.   Capacity 312."), (224, 214, 180), (150, 30, 24)),
            ("licence2", "Office of the Fire Marshal", "CERTIFICATE OF INSPECTION", ("All exits to remain unlocked and", "unobstructed whenever the public", "is admitted.   Issued June 2009."), (206, 214, 200), (26, 60, 110))):
        W, H = 1300, 1000
        a = sheet(W, H, color, 0.025, 0.01, 0.1)
        im, d = layer(a)
        for i, t in ((44, 8), (62, 2), (70, 2)):
            d.rectangle([i, i, W - i, H - i], outline=230, width=t)
        d.text((W / 2, 190), head, font=font("Bodoni 72.ttc", 96, 1), fill=255, anchor="mm")
        d.text((W / 2, 300), sub, font=font("Bodoni 72.ttc", 50, 2), fill=255, anchor="mm")
        d.line([W / 2 - 200, 356, W / 2 + 200, 356], fill=220, width=3)
        for i, t in enumerate(body):
            d.text((W / 2, 440 + i * 72), t, font=font("Bodoni 72.ttc", 50), fill=245, anchor="mm")
        d.line([720, 830, 1160, 830], fill=200, width=2)
        a = ink(a, im, (46, 40, 36), 0.9, 0.07)
        im, d = layer(a)
        write(im, "T. H. Oakes" if name == "licence1" else "A. Quill", 760, 716, font(SAVOYE, 128), 0.02, 3)
        a = ink(a, im, (24, 28, 74), 0.92)
        y, x = np.mgrid[0:H, 0:W]
        t = np.arctan2(y - 800, x - 290)
        r = np.hypot(x - 290, y - 800) / (1 + 0.05 * np.sign(np.sin(t * 28)))
        k = np.clip((104 - r) / 3, 0, 1)
        c = np.array(seal) / 255 * (1 + 0.25 * np.sin(r / 8))[..., None]
        a = a * (1 - k[..., None]) + c * k[..., None]
        save(a, name)


def cassette():
    W, H = 1000, 640
    a = np.ones((H, W, 3)) * np.array([222, 214, 196]) / 255
    a *= (1 + 0.02 * noise(H, W, 40, False))[..., None]
    a[0:70] = np.array([176, 48, 36]) / 255
    a[88:104] = np.array([210, 138, 44]) / 255
    a[H - 80:] = np.array([176, 48, 36]) / 255
    im, d = layer(a)
    for y in (190, 262):
        d.line([60, y, W - 60, y], fill=130, width=2)
    a = ink(a, im, (60, 60, 70), 0.6)
    im, d = layer(a)
    write(im, "Coast Radio  •  Oct 2, 2018", 70, 116, font(HAND, 64), 0.03)
    write(im, "Ten years on", 70, 192, font(HAND, 64), 0.03)
    a = ink(a, im, (22, 24, 40), 0.94)
    save(a, "cassette")
    W, H = 1000, 160                                       # the spine card of its case
    a = sheet(W, H, (232, 226, 208), 0.02, 0.01, 0.06)
    im, d = layer(a)
    write(im, "Ten years on", 60, 34, font(HAND, 74), 0.03)
    save(ink(a, im, (22, 24, 40), 0.94), "cassette_spine")


def machines():
    """Small printed plates: the till, the adding machine keys, the safe."""
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (226, 220, 200))
    d = ImageDraw.Draw(im)
    for i in range(16):                                     # key tops: 1 to 9, then words
        x, y = i % 4 * 256, i // 4 * 256
        t = [str(k) for k in range(1, 10)] + ["00", "+", "−", "S", "*", "NO SALE", "CASH"]
        dark = i in (3, 4, 5) or i > 8
        d.rectangle([x, y, x + 256, y + 256], fill=(228, 222, 204) if not dark else (40, 44, 44) if i < 14 else (128, 28, 22))
        d.text((x + 128, y + 128), t[i], font=font("Futura.ttc", 150 if len(t[i]) < 3 else 52 if len(t[i]) < 5 else 36, 2), fill=(30, 28, 28) if not dark else (232, 226, 208), anchor="mm")
    im.save(ART / "office_keys.png")
    W, H = 1200, 420                                        # figures that stand up in the till's window
    a = np.ones((H, W, 3)) * 0.02
    for i, (t, c) in enumerate((("NO", (168, 30, 24)), ("SALE", (168, 30, 24)), ("0", (240, 234, 214)), ("00", (240, 234, 214)))):
        q = sheet(270, 330, c, 0.02, 0.01, 0.05)
        m, dd = layer(q)
        dd.text((135, 165), t, font=font("Futura.ttc", {"NO": 140, "SALE": 88, "0": 230, "00": 170}[t], 2), fill=255, anchor="mm")
        a[45:375, 20 + i * 296:290 + i * 296] = ink(q, m, (24, 22, 24) if i > 1 else (240, 230, 210), 0.95, 0.02)
    save(a, "flags")
    W, H = 1000, 420
    a = np.ones((H, W, 3)) * np.array([200, 158, 84]) / 255 * (1 + 0.05 * noise(H, W, (2, 90), False))[..., None]
    im, d = layer(a)
    d.rounded_rectangle([20, 20, W - 20, H - 20], 26, outline=255, width=8)
    d.text((W / 2, 120), "PORTER & LANE", font=font("Bodoni 72.ttc", 92, 2), fill=255, anchor="mm")
    d.text((W / 2, 226), "FIRE RESISTING SAFES", font=font("Futura.ttc", 48), fill=255, anchor="mm")
    d.text((W / 2, 320), "No. 1926", font=font("Bodoni 72.ttc", 60, 1), fill=255, anchor="mm")
    save(ink(a, im, (44, 28, 16), 0.9, 0.05), "safe")
    a = np.ones((512, 512, 3)) * np.array([0.05, 0.05, 0.05])   # combination dial, 0 to 95
    im, d = layer(a)
    for k in range(100):
        t = np.radians(k * 3.6)
        q = 0.78 if k % 10 == 0 else 0.84 if k % 5 == 0 else 0.89
        d.line([256 + 256 * q * np.sin(t), 256 - 256 * q * np.cos(t), 256 + 243 * np.sin(t), 256 - 243 * np.cos(t)], fill=255, width=4 if k % 10 == 0 else 2)
        if k % 10 == 0:
            q_ = Image.new("L", (90, 60), 0)
            ImageDraw.Draw(q_).text((45, 30), str(k), font=font("Futura.ttc", 38), fill=255, anchor="mm")
            q_ = q_.rotate(-k * 3.6, expand=True, resample=Image.BICUBIC)
            im.paste(255, (int(256 + 170 * np.sin(t) - q_.width / 2), int(256 - 170 * np.cos(t) - q_.height / 2)), q_)
    save(ink(a, im, (232, 228, 214), 0.95, 0.03), "dial")
    a = np.ones((240, 420, 3)) * np.array([0.03, 0.05, 0.045])  # payment terminal, asleep on its charger
    im, d = layer(a)
    d.text((210, 78), "CHARGING", font=font("DIN Alternate Bold.ttf", 54), fill=255, anchor="mm")
    d.rounded_rectangle([110, 130, 300, 196], 8, outline=255, width=6)
    d.rectangle([302, 150, 314, 176], fill=255)
    d.rectangle([120, 140, 262, 186], fill=255)
    save(ink(a, im, (110, 240, 170), 0.95, 0.0), "charging")


def canvas():
    """Coin bag cloth with the stencil every bag has."""
    W, H = 1024, 1024
    c = scanned("hessian_230", "color", W, H, 0.16, 0.5)
    c = c.mean(2, keepdims=True) * np.array([1.15, 1.06, 0.86]) * 1.15
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    d.text((W / 2, 560), "THE MARLOW", font=font("Futura.ttc", 38, 2), fill=255, anchor="mm")
    d.text((W / 2, 622), "COIN", font=font("Futura.ttc", 56, 2), fill=255, anchor="mm")
    m = np.asarray(im, np.float32) / 255 * np.clip(0.62 + 0.35 * noise(H, W, 4, False), 0, 1)
    c = c * (1 - 0.85 * m[..., None])
    c *= (1 + 0.07 * noise(H, W, 70, False))[..., None]
    c[int(H * 0.80):] *= np.linspace(1, 0.62, H - int(H * 0.80))[:, None, None]
    hgt = scanned("hessian_230", "color", W, H, 0.16, 0.5).mean(2)
    surface("canvas", c, hgt, np.full((H, W), 0.95), 4)


# ---------------------------------------------------------------- the manager's room
def paper():
    """Wallpaper hung in 1961: fans on pale green, a hand high. Tiles both ways."""
    N = 1536
    S = N * 2
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    w = S / 3
    for row in range(-1, 5):
        for col in range(-1, 5):
            cx, cy = (col + (row % 2) * 0.5) * w, row * w / 2 + w * 0.46
            for k in range(7):
                t = np.radians(-90 - 66 + k * 22)
                q = 0.40 * w * (1 - 0.05 * abs(k - 3))
                tip, l, r = (cx + q * np.cos(t), cy + q * np.sin(t)), t - 0.13, t + 0.13
                m = 0.30 * w
                d.polygon([(cx, cy), (cx + m * np.cos(l), cy + m * np.sin(l)), tip, (cx + m * np.cos(r), cy + m * np.sin(r))], outline=235, width=7)
                d.line([cx, cy, *tip], fill=170, width=4)
            d.pieslice([cx - 34, cy - 34, cx + 34, cy + 34], 180, 360, fill=235)
            d.line([cx, cy, cx, cy + w * 0.10], fill=235, width=6)
    m = np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255
    m = m * np.clip(0.8 + 0.18 * noise(N, N, 6), 0, 1)
    ground, line = np.array([0.52, 0.56, 0.50]), np.array([0.68, 0.64, 0.47])
    c = ground * (1 - m[..., None]) + line * m[..., None]
    fib = noise(N, N, (1, 7))
    c *= (1 + 0.025 * fib + 0.02 * noise(N, N, 90))[..., None]
    surface("paper", c, 0.12 * m + 0.02 * fib, np.clip(0.82 - 0.25 * m, 0, 1), 6)


def blotter():
    """Green blotting paper: the backs of a thousand signatures, nothing readable, in reverse."""
    W, H = 1700, 1150
    a = sheet(W, H, (44, 78, 58), 0.05, 0.03, 0.0)
    y, x = np.mgrid[0:H, 0:W]
    fade = np.exp(-((x - W * 0.5) ** 2 / (0.10 * W * W) + (y - H * 0.62) ** 2 / (0.10 * H * H)))
    a *= (1 + 0.20 * fade)[..., None]
    for k in range(46):
        im = Image.new("L", (W, H), 0)
        s = "".join(rng.choice(list("aeimnorstluvwdhc"), int(rng.integers(5, 22))))
        cx, cy = rng.normal(W * 0.5, W * 0.17), rng.normal(H * 0.6, H * 0.17)
        write(im, s, cx - 200, cy, font(SCRIPT, int(rng.integers(44, 80))), 0.03)
        im = ImageOps.mirror(im).rotate(rng.normal(0, 7), Image.BICUBIC)
        m = np.asarray(im, np.float32) / 255 * np.clip(0.25 + 0.5 * noise(H, W, 22, False), 0, 0.75) * rng.uniform(0.4, 1)
        a = a * (1 - m[..., None]) + np.array([0.03, 0.04, 0.10]) * m[..., None]
    for k in range(26):
        cx, cy, r = rng.uniform(0, W), rng.uniform(0, H), rng.exponential(9) + 3
        m = np.clip(1.6 - np.hypot(x - cx, y - cy) / r + 0.2 * noise(H, W, 6, False), 0, 1) * 0.85
        a = a * (1 - m[..., None]) + np.array([0.02, 0.03, 0.08]) * m[..., None]
    save(a, "blotter")


def alley():
    """What the wet window shows: a brick wall across an alley, one lamp, far out of focus."""
    W, H = 1100, 1400
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 0.11 + 0.07 * np.exp(-((x - 760) / 330) ** 2 - ((y - 420) / 420) ** 2)
    a = v[..., None] * np.array([0.42, 0.62, 1.0])
    a *= (1 + 0.10 * noise(H, W, 40, False))[..., None]
    a[(x > 40) & (x < 330) & (y > 820)] *= 0.35            # a dark doorway
    lamp = np.exp(-np.hypot(x - 800, y - 330) / 46)
    a += np.clip(1.6 - np.hypot(x - 800, y - 330) / 40, 0, 1)[..., None] * np.array([1.0, 0.62, 0.26]) * 0.9 + lamp[..., None] * np.array([0.5, 0.3, 0.12])
    a += np.clip(1.3 - np.hypot(x - 250, y - 640) / 26, 0, 1)[..., None] * np.array([0.7, 0.10, 0.06]) * 0.5
    a = np.dstack([gaussian_filter(a[..., c], 16) for c in range(3)])
    drops = np.zeros((H, W), np.float32)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for k in range(1500):                                   # drops: each a small lens, bright below
        r = rng.exponential(3.0) + 1.2
        cx, cy = rng.uniform(0, W), rng.uniform(0, H)
        d.ellipse([cx - r, cy - r * 1.15, cx + r, cy + r * 1.15], fill=int(rng.uniform(70, 200)))
    for k in range(26):                                     # and runs
        px, py = rng.uniform(0, W), rng.uniform(-100, H * 0.6)
        pts = [(px, py)]
        for _ in range(int(rng.integers(5, 26))):
            px += rng.normal(0, 3)
            py += 22
            pts.append((px, py))
        d.line(pts, fill=120, width=int(rng.integers(3, 7)))
        d.ellipse([px - 7, py - 8, px + 7, py + 10], fill=200)
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)), np.float32) / 255
    g = np.gradient(gaussian_filter(m, 1.2), axis=0)
    a = a * (1 - 0.45 * m[..., None]) + np.roll(a, 260, 0) * 0.65 * m[..., None]
    a += np.clip(-g * 2.2, 0, 1)[..., None] * np.array([0.30, 0.42, 0.62])
    save(np.clip(a, 0, 1) ** (1 / 2.0), "alley")


def webbing():
    """Flat woven strap for the lanyards: ribs in a chevron, a selvedge down each side. Repeats along its length."""
    N = 256
    y, x = np.mgrid[0:N, 0:N] / N
    q = np.abs(x - 0.5) * 2
    rib = 0.5 + 0.5 * np.sin(2 * np.pi * (8 * y + 3.0 * q))
    thread = 0.5 + 0.5 * np.cos(2 * np.pi * 22 * x)
    h = 0.75 * rib ** 0.7 + 0.25 * thread
    h = np.where(q > 0.86, 0.75 + 0.25 * np.sin(2 * np.pi * 24 * y), h)
    c = (0.42 + 0.58 * h)[..., None] * np.ones(3) * 0.7
    surface("webbing", c, h, np.full((N, N), 0.85), 3)


def shade():
    """The green lamp glass with its tube alight behind it: bright in a band, sinking to bottle green at the ends and the edges."""
    v, u = np.mgrid[0:256, 0:256] / 255.0
    k = np.exp(-((u - 0.5) / 0.30) ** 2) * np.exp(-(np.abs(v - 0.5) / 0.44) ** 4) * (0.93 + 0.07 * gaussian_filter(np.random.default_rng(3).normal(0, 1, (256, 256)), 6) * 12)
    a = np.array([0.020, 0.10, 0.018]) * (0.35 + 0.9 * k[..., None]) + np.array([0.42, 0.50, 0.015]) * (np.clip(k, 0, 1) ** 3)[..., None]
    save(np.clip(a, 0, 1) ** (1 / 2.2), "shade")


SHEET = {"seating": 0.66, "labels": 0.45, "clock": 0.75, "blotter": 0.5, "licence1": 0.8, "licence2": 0.8, "calendar": 0.95, "note_cash": 0.8, "note_pay": 0.8, "note_keys": 0.8, "pay_maya": 0.7, "pay_denny": 0.7, "cassette": 1, "cassette_spine": 1,
         "charging": 0.8, "dial": 0.8, "flags": 0.8, "keys": 0.75, "pass6": 0.6, "pass11": 0.6, "pass17": 0.6, "pass_back": 0.8, "safe": 0.7, "tape": 0.8, "tillslip": 0.8}


def sheet_of_prints():
    """Every small print on one picture, so the room is one material and not twenty-five. Rectangles go to art/office_sheet.json."""
    import json
    S, P = 4096, 10
    todo = []
    for n, k in SHEET.items():
        i = Image.open(ART / f"office_{n}.png").convert("RGB")
        todo.append((n, i.resize((round(i.width * k), round(i.height * k)), Image.LANCZOS)))
    todo.sort(key=lambda t: -t[1].height)
    out, rects = Image.new("RGB", (S, S)), {}
    x = y = tall = 0
    for n, i in todo:
        w, h = i.size
        if x + w + 2 * P > S:
            x, y, tall = 0, y + tall, 0
        tall = max(tall, h + 2 * P)
        assert y + h + 2 * P <= S, (n, y, h)
        out.paste(Image.fromarray(np.pad(np.asarray(i), ((P, P), (P, P), (0, 0)), mode="edge")), (x, y))
        rects[n] = [(x + P) / S, 1 - (y + P + h) / S, (x + P + w) / S, 1 - (y + P) / S]
        x += w + 2 * P
    out.save(ART / "office_sheet.png")
    (ART / "office_sheet.json").write_text(json.dumps(rects, indent=1))
    print("sheet used", (y + tall) / S)


if __name__ == "__main__":
    todo = sys.argv[1:] or ["ledger", "nailboard", "cashtop", "passes", "clock", "calendar", "notices", "tickets", "labels", "seating", "licences", "cassette", "machines", "canvas", "paper", "blotter", "alley", "webbing", "shade", "sheet_of_prints"]
    for t in todo:
        globals()[t]()
