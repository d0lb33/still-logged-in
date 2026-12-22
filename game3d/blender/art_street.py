"""Pictures for everything that stands in the street: /opt/miniconda3/bin/python3 blender/art_street.py [paint tarp cast sheet leaves]
  scans/own_street_paint   16 kinds of old street paint, 4 by 4, each 1.28 m square (color, rough, normal)
  scans/own_street_cast    8 cast-iron patterns, 4 by 2: covers and plates (color, rough, normal)
  art/street_sheet.png     signs, posters, dials; art/street_sheet.json says where each one is (u0, v0, u1, v1)
  art/street_leaves.png    4 by 4 cutouts: leaves, twigs, ivy, grass, wire"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

ROOT = Path(__file__).resolve().parents[1]
ART, SCANS = ROOT / "art", ROOT / "scans"
rng = np.random.default_rng(77)


def font(name, size, index=0):
    for p in ("/System/Library/Fonts/Supplemental/" + name, "/System/Library/Fonts/" + name):
        if Path(p).exists():
            return ImageFont.truetype(p, size, index=index)
    raise SystemExit("no font " + name)


FUT, DIN, DINC, GILL, BOD, ROCK, TYPE = "Futura.ttc", "DIN Alternate Bold.ttf", "DIN Condensed Bold.ttf", "GillSans.ttc", "Bodoni 72.ttc", "Rockwell.ttc", "AmericanTypewriter.ttc"


def noise(h, w, s, wrap=True):
    a = gaussian_filter(rng.normal(size=(h, w)), s, mode="wrap" if wrap else "nearest")
    return ((a - a.mean()) / a.std()).astype(np.float32)


def cloud(h, w, s, octaves=4):
    a = sum(noise(h, w, max(0.6, s / 2 ** k)) * 0.6 ** k for k in range(octaves))
    return a / a.std()


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normals(height, metre):
    dx = np.gradient(height, axis=1) * metre
    dy = np.gradient(height, axis=0) * metre
    n = np.dstack([-dx, dy, np.ones_like(dx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def save_scan(name, color, height, rough, metre):
    d = SCANS / name
    d.mkdir(exist_ok=True)
    for k, a in (("color", color), ("normal", normals(height, metre)), ("rough", np.repeat(rough[..., None], 3, 2))):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / (k + ".jpg"), quality=95, subsampling=0)
    book = SCANS / "average.json"       # the kit remembers averages; forget ours when it is painted again
    if book.exists():
        k = json.loads(book.read_text())
        k.pop(name + "/color.jpg", None)
        book.write_text(json.dumps(k, indent=1))


# ---------------------------------------------------------------- paint
#        name        colour             chips  rust runs  fade
PAINTS = [("red", (124, 30, 22), 0.9, 0.8, 0.5), ("blue", (30, 46, 76), 0.6, 0.5, 0.5), ("green", (24, 56, 40), 0.6, 0.5, 0.4), ("black", (35, 37, 38), 0.6, 0.6, 0.3),
          ("cream", (200, 190, 164), 0.7, 0.9, 0.5), ("yellow", (180, 132, 38), 0.9, 0.7, 0.5), ("orange", (164, 78, 32), 1.0, 0.9, 0.7), ("grey", (116, 122, 118), 0.4, 0.6, 0.4),
          ("olive", (38, 44, 34), 0.5, 0.4, 0.4), ("burgundy", (84, 18, 24), 0.6, 0.5, 0.4), ("teal", (44, 94, 100), 0.7, 0.6, 0.6), ("flag", (92, 20, 24), 0, 0, 0.4),
          ("white", (184, 184, 178), 0.6, 0.8, 0.4), ("steel", (104, 109, 113), 0.15, 0.5, 0.6), ("brown", (72, 42, 25), 0.8, 0.2, 0.6), ("canvas", (150, 142, 120), 0, 0, 0.5)]


def paint():
    n, metre = 512, 400
    C, H, R = np.zeros((2048, 2048, 3), np.float32), np.zeros((2048, 2048), np.float32), np.zeros((2048, 2048), np.float32)
    for i, (name, col, chips, runs, fade) in enumerate(PAINTS):
        c = np.ones((n, n, 1), np.float32) * np.array(col, np.float32) / 255
        big, fine = cloud(n, n, 60), cloud(n, n, 9)
        chalk = step(big, -0.6, 1.8)[..., None] * 0.22 * fade
        grey = c.mean(2, keepdims=True)
        c = c * (1 - chalk) + (grey * 0.6 + 0.16) * chalk
        c *= (1 + 0.035 * fine + 0.02 * noise(n, n, 0.7))[..., None]
        if name == "steel":                                    # zinc flowers under grime
            pts = rng.uniform(0, n, (900, 2)); yy, xx = np.mgrid[0:n, 0:n]
            from scipy.spatial import cKDTree
            _, k = cKDTree(pts, boxsize=n).query(np.dstack([yy, xx]).reshape(-1, 2) % n)
            c *= (1 + (rng.uniform(-0.10, 0.10, 900)[k].reshape(n, n)))[..., None]
        chip = cloud(n, n, 16, 5) * 0.75 + cloud(n, n, 5, 3) * 0.45
        edge = np.quantile(chip, 1 - 0.028 * chips)
        bare = step(chip, edge, edge + 0.10)
        primer = step(chip, edge - 0.16, edge - 0.06) * (1 - bare)
        rust = np.array([0.30, 0.15, 0.08]) * (1 + 0.28 * cloud(n, n, 6)[..., None]) + np.array([0.05, 0.02, 0.0]) * noise(n, n, 1.2)[..., None]
        c = c * (1 - 0.35 * primer[..., None]) + np.array([0.30, 0.22, 0.18]) * 0.35 * primer[..., None]
        c = c * (1 - bare[..., None]) + np.clip(rust, 0.02, 1) * bare[..., None]
        run = np.zeros((n, n), np.float32)                     # rust that ran down from the chips (rows go down)
        a = bare.copy()
        for k in range(1, 130):
            a = np.roll(a, 1, 0) * 0.972
            run = np.maximum(run, a * np.exp(-k / 60))
        run = gaussian_filter(run, (3, 0.9), mode="wrap") * np.clip(0.6 + 0.5 * noise(n, n, 3), 0, 1.4) * 0.55 * runs
        run = np.clip(run, 0, 0.8)[..., None]
        c = c * (1 - run) + np.array([0.20, 0.095, 0.045]) * run
        dirt = gaussian_filter(rng.normal(size=(n, n)), (40, 2.2), mode="wrap"); dirt /= dirt.std()
        c *= (1 - 0.13 * step(dirt, 0.2, 2.2))[..., None]
        for _ in range(26):                                    # scratches
            x, y, l, t = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(20, 120), rng.uniform(-0.6, 0.6)
            s = np.linspace(0, 1, 260); xs, ys = (x + s * l * math.cos(t)).astype(int) % n, (y + s * l * math.sin(t)).astype(int) % n
            c[ys, xs] = c[ys, xs] * 0.65 + 0.35 * np.array([0.42, 0.40, 0.38])
        h = 0.00005 * noise(n, n, 2.2) + 0.00012 * cloud(n, n, 24) - 0.00035 * step(chip, edge - 0.08, edge + 0.06) + 0.00016 * bare * noise(n, n, 1.4)
        r = np.clip(0.24 + 0.10 * step(big, -0.5, 1.8) + 0.04 * fine + 0.42 * bare + 0.18 * run[..., 0] + (0.12 if name == "steel" else 0), 0.08, 0.95)
        if name in ("flag", "canvas"):                         # these two are cloth: a weave, mould spots, water stains
            yy, xx = np.mgrid[0:n, 0:n]; c = np.ones((n, n, 1), np.float32) * np.array(col, np.float32) / 255
            if name == "canvas":
                k = (step(np.abs((xx / 128) % 1 - 0.5), 0.245, 0.255))[..., None]; c = c * (1 - k) + np.array([0.10, 0.20, 0.155]) * k
            c = c * (1 + 0.07 * cloud(n, n, 50) + 0.03 * noise(n, n, 0.6) + 0.04 * np.sin(xx * np.pi / 2) * np.sin(yy * np.pi / 2))[..., None]
            m = step(cloud(n, n, 22, 5), 1.0, 2.6)[..., None]; c = c * (1 - 0.45 * m) + np.array([0.07, 0.075, 0.06]) * 0.45 * m
            c *= (1 - 0.22 * step(dirt, 0.0, 2.0))[..., None]
            h, r = 0.00018 * (np.sin(xx * np.pi / 2) + np.sin(yy * np.pi / 2)) + 0.0009 * cloud(n, n, 26), np.clip(0.42 + 0.08 * cloud(n, n, 30), 0.2, 0.8)
        y, x = (i // 4) * n, (i % 4) * n
        C[y:y + n, x:x + n], H[y:y + n, x:x + n], R[y:y + n, x:x + n] = c, h, r
    save_scan("own_street_paint", C, H, R, metre)


def tarp():
    """Woven plastic sheeting, 1.5 m, seamless: fold lines, crumples, dirt that gathered in both."""
    n, metre = 1024, 1024 / 1.5
    y, x = np.mgrid[0:n, 0:n] / n
    h = 0.0016 * cloud(n, n, 60, 5) + 0.00004 * (np.sin(x * 2 * np.pi * 256) + np.sin(y * 2 * np.pi * 256))
    k = np.zeros((n, n), np.float32)
    for c in (0.0, 0.25, 0.5, 0.75):                           # it was folded in the shop
        for q in (x, y):
            d = np.abs((q - c + 0.5) % 1 - 0.5); k = np.maximum(k, np.exp(-(d / 0.004) ** 2))
    ridge = np.abs(cloud(n, n, 34, 4)); crease = np.exp(-(ridge / 0.05) ** 2)
    h += 0.0009 * k + 0.0011 * gaussian_filter(crease, 1.5, mode="wrap")
    c = np.ones((n, n, 3), np.float32) * np.array([0.30, 0.36, 0.35])
    c *= (1 + 0.10 * cloud(n, n, 90) + 0.05 * (np.sin(x * 2 * np.pi * 256) * np.sin(y * 2 * np.pi * 256)))[..., None]
    c = c * (1 - 0.30 * np.clip(crease * 0.6 + k * 0.5, 0, 1)[..., None]) * (1 - 0.16 * step(cloud(n, n, 120), 0.0, 2.2)[..., None])
    save_scan("own_street_tarp", c, h.astype(np.float32), np.clip(0.35 + 0.12 * cloud(n, n, 50) + 0.2 * crease, 0.1, 0.9), metre)


# ---------------------------------------------------------------- iron covers
def cast():
    n = 512
    M = 4                                                      # drawn large, then brought down
    names = ["water", "telephone", "power", "sewer", "tread", "bars", "tiles", "rings"]
    C, H, R = np.zeros((1024, 2048, 3), np.float32), np.zeros((1024, 2048), np.float32), np.zeros((1024, 2048), np.float32)
    for i, name in enumerate(names):
        im = Image.new("L", (n * M, n * M), 0); d = ImageDraw.Draw(im); q = n * M; c = q / 2
        ring = lambda r, w, v=255: d.ellipse([c - r * c, c - r * c, c + r * c, c + r * c], outline=v, width=int(w * c))

        def word(text, r, size, start, v=255):                 # letters round the rim
            f = font(DIN, int(size * c)); a = start
            wide = [f.getlength(t) / (r * c) + 0.05 for t in text]
            a -= sum(wide) / 2
            for t, w in zip(text, wide):
                g = Image.new("L", (int(size * c * 1.5),) * 2, 0)
                ImageDraw.Draw(g).text((g.width / 2, g.height / 2), t, font=f, fill=v, anchor="mm")
                m = a + w / 2; a += w
                g = g.rotate(-math.degrees(m) - 0, resample=Image.BICUBIC)
                im.paste(255, (int(c + r * c * math.sin(m) - g.width / 2), int(c - r * c * math.cos(m) - g.height / 2)), g)
        if name == "water":
            ring(0.965, 0.05); ring(0.70, 0.03)
            for k in range(-9, 10):
                pts = [(c + t * c, c + (k * 0.085 + 0.022 * math.sin(t * 17)) * c) for t in np.linspace(-0.66, 0.66, 90) if t * t + (k * 0.085) ** 2 < 0.41]
                if len(pts) > 1:
                    d.line(pts, fill=255, width=int(0.034 * c), joint="curve")
            word("WATER", 0.81, 0.15, 0); word("CITY WORKS", 0.81, 0.12, math.pi)
        elif name == "telephone":
            ring(0.965, 0.05); ring(0.69, 0.03)
            for a in range(-7, 8):
                for b in range(-7, 8):
                    x, y = a * 0.095 + (b % 2) * 0.0475, b * 0.083
                    if x * x + y * y < 0.38:
                        d.regular_polygon((c + x * c, c + y * c, 0.040 * c), 6, fill=255)
            word("TELEPHONE", 0.81, 0.14, 0); word("KEEP DRY", 0.81, 0.12, math.pi)
        elif name == "power":
            ring(0.965, 0.05); ring(0.69, 0.03)
            for k in range(24):
                a = k * math.pi / 12
                d.line([(c + 0.2 * c * math.cos(a), c + 0.2 * c * math.sin(a)), (c + 0.62 * c * math.cos(a), c + 0.62 * c * math.sin(a))], fill=255, width=int(0.045 * c))
            ring(0.17, 0.035); word("ELECTRIC LIGHT", 0.81, 0.13, 0); word("DANGER", 0.81, 0.13, math.pi)
        elif name == "sewer":
            ring(0.965, 0.06)
            for a in range(-9, 10):
                for b in range(-9, 10):
                    x, y = a * 0.1, b * 0.1
                    if x * x + y * y < 0.70:
                        d.rounded_rectangle([c + (x - 0.036) * c, c + (y - 0.036) * c, c + (x + 0.036) * c, c + (y + 0.036) * c], 0.012 * c, fill=255)
        elif name == "tread":                                  # chequer plate: pairs of lozenges, seamless
            for a in range(16):
                for b in range(16):
                    x, y = (a + 0.5) * q / 16, (b + 0.5) * q / 16; s = 1 if (a + b) % 2 else -1
                    for o in (-1, 1):
                        ox, oy = o * 0.012 * c * 1.0, o * s * -0.012 * c
                        u, v = 0.040 * c, 0.040 * c * s
                        d.line([(x - u + ox, y - v + oy), (x + u + ox, y + v + oy)], fill=255, width=int(0.014 * c))
        elif name == "bars":
            for k in range(16):
                d.rectangle([(k + 0.18) * q / 16, 0, (k + 0.72) * q / 16, q], fill=255)
        elif name == "tiles":
            for a in range(8):
                for b in range(8):
                    d.rounded_rectangle([(a + 0.06) * q / 8, (b + 0.06) * q / 8, (a + 0.94) * q / 8, (b + 0.94) * q / 8], 0.02 * c, fill=230)
                    d.ellipse([(a + 0.36) * q / 8, (b + 0.36) * q / 8, (a + 0.64) * q / 8, (b + 0.64) * q / 8], fill=255)
        else:
            for r in np.arange(0.12, 1.0, 0.105):
                ring(r, 0.045)
        if name in ("water", "telephone", "power", "sewer"):   # keyholes
            for s in (-1, 1):
                d.rounded_rectangle([c + (s * 0.86 - 0.022) * c, c - 0.055 * c, c + (s * 0.86 + 0.022) * c, c + 0.055 * c], 0.02 * c, fill=0)
        up = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255
        worn = np.clip(cloud(n, n, 40) * 0.25 + 0.75, 0.35, 1)
        up = gaussian_filter(up, 0.8)
        h = up * 0.0040 * worn + 0.0003 * noise(n, n, 1.6) + 0.0005 * cloud(n, n, 14)
        low = 1 - up
        grime = np.clip(0.55 + 0.35 * cloud(n, n, 22), 0, 1)
        c3 = np.array([0.215, 0.195, 0.180]) * (1 + 0.10 * cloud(n, n, 7)[..., None]) + np.array([0.09, 0.035, 0.0]) * np.clip(cloud(n, n, 30), 0, 2)[..., None] * 0.5
        c3 = c3 * (1 - 0.62 * (low * grime)[..., None]) + np.array([0.27, 0.27, 0.27]) * (up * worn)[..., None] * 0.42
        r = np.clip(0.62 - 0.36 * up * worn + 0.1 * low * grime + 0.04 * noise(n, n, 2), 0.1, 0.95)
        y, x = (i // 4) * n, (i % 4) * n
        C[y:y + n, x:x + n], H[y:y + n, x:x + n], R[y:y + n, x:x + n] = c3, h, r
    save_scan("own_street_cast", C, H, R, 900)


# ---------------------------------------------------------------- signs
def well():
    """Looking down into a basement light well: a frosted window along the wall at the top, its light dying on a damp floor."""
    w, h = 380, 170; y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = x / w, y / h
    pane = np.floor(u * 6); f = (u * 6) % 1
    warm = np.array([1.0, 0.47, 0.13], np.float32); k = np.array([0.95, 1.0, 0.9, 0.35, 0.85, 0.75], np.float32)[pane.astype(int)]
    fall = np.exp(-np.clip(v - 0.26, 0, 1) * 4.2) * (0.35 + 0.65 * gaussian_filter(k, (0, 26)))
    floor = 0.075 * fall * (1 + 0.16 * gaussian_filter(rng.standard_normal((h, w)), 5) * 12 * 0.3 + 0.10 * gaussian_filter(rng.standard_normal((h, w)), 1.2))
    c = floor[..., None] * warm * np.array([0.9, 0.82, 0.75], np.float32) + 0.003
    c *= (1 - 0.6 * np.clip(1 - np.minimum(u, 1 - u) / 0.05, 0, 1))[..., None]                  # side walls in shade
    glassy = (v > 0.03) & (v < 0.22) & (np.abs(f - 0.5) < 0.44)
    g = (0.26 * k * (0.75 + 0.25 * np.sin(np.pi * f)) * (1 + 0.5 * gaussian_filter(rng.standard_normal((h, w)), 6)))[..., None] * warm
    c = np.where(glassy[..., None], g, c); c = np.where(((v <= 0.24) & ~glassy)[..., None], 0.004, c)
    return Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


class Sheet:
    def __init__(s, size=2048):
        s.im, s.size, s.x, s.y, s.row, s.at = Image.new("RGB", (size, size), (20, 20, 20)), size, 4, 4, 0, {}

    def add(s, name, im):
        w, h = im.size
        if s.x + w + 4 > s.size:
            s.x, s.y, s.row = 4, s.y + s.row + 8, 0
        if s.y + h + 4 > s.size:
            raise SystemExit("sheet full at " + name)
        for d in range(4, -1, -1):                             # bleed, so small copies do not pick up the neighbour
            s.im.paste(im.resize((w + 2 * d, h + 2 * d)), (s.x - d, s.y - d))
        s.at[name] = [s.x / s.size, 1 - (s.y + h) / s.size, (s.x + w) / s.size, 1 - s.y / s.size]
        s.x += w + 8; s.row = max(s.row, h)


def aged(im, amount=1.0, rust=0.5, edge=True):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    h, w = a.shape[:2]
    n1, n2 = cloud(h, w, 26), cloud(h, w, 5)
    a = a * (1 - 0.05 * amount * n2[..., None]) * (1 - 0.13 * amount * step(n1, 0.0, 2.0)[..., None])
    st = gaussian_filter(rng.normal(size=(h, w)), (30, 1.4), mode="nearest"); st /= st.std()
    a *= (1 - 0.15 * amount * step(st, 0.4, 2.4))[..., None]
    if rust:
        y, x = np.mgrid[0:h, 0:w]
        e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)).astype(np.float32)
        k = step(cloud(h, w, 7) * 1.0 + (np.exp(-e / 5) * 2.2 if edge else 0), 2.6 - 0.6 * rust, 3.1 - 0.6 * rust)[..., None]
        a = a * (1 - k) + np.array([0.25, 0.12, 0.06]) * (1 + 0.2 * n2[..., None]) * k
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def plate(w, h, bg, fg=None, lines=(), border=None, inset=8, radius=14, wide=5):
    im = Image.new("RGB", (w * 2, h * 2), bg); d = ImageDraw.Draw(im)
    if border:
        d.rounded_rectangle([inset * 2, inset * 2, (w - inset) * 2, (h - inset) * 2], radius * 2, outline=border, width=wide)
    for t, f, size, y, *more in lines:
        col, x = more[0] if more and more[0] else fg, more[1] if len(more) > 1 else w / 2
        idx = more[2] if len(more) > 2 else 0
        g = font(f, size * 2, idx)
        while g.getlength(t) > (w - 2 * inset - 10) * 2:
            size -= 1; g = font(f, size * 2, idx)
        d.text((x * 2, y * 2), t, font=g, fill=col, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


def lens(rgb, n=96):
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r = np.hypot(x, y)
    pat = 0.75 + 0.25 * np.sin(x * 46) * np.sin(y * 46)
    a = np.array(rgb) / 255 * (pat * (1.0 - 0.45 * r ** 2) + 0.35 * np.exp(-((x + 0.3) ** 2 + (y + 0.45) ** 2) / 0.05))[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def figure(kind, n=128):
    im = Image.new("RGB", (n * 4, n * 4), (14, 14, 15)); d = ImageDraw.Draw(im); q = n * 4
    c = (112, 40, 22) if kind == "stand" else (92, 100, 104)
    p = lambda x, y: (x * q, y * q)
    d.ellipse([*p(0.44, 0.12), *p(0.56, 0.24)], fill=c)
    if kind == "stand":
        d.rounded_rectangle([*p(0.41, 0.26), *p(0.59, 0.58)], q * 0.03, fill=c)
        for x in (0.42, 0.51):
            d.rounded_rectangle([*p(x, 0.55), *p(x + 0.07, 0.88)], q * 0.02, fill=c)
        for x in (0.33, 0.61):
            d.rounded_rectangle([*p(x, 0.27), *p(x + 0.06, 0.56)], q * 0.02, fill=c)
    else:
        w = int(q * 0.075)
        for l in (((0.50, 0.28), (0.49, 0.56)), ((0.49, 0.56), (0.62, 0.70), (0.66, 0.88)), ((0.49, 0.56), (0.42, 0.72), (0.32, 0.87)), ((0.50, 0.30), (0.62, 0.42), (0.72, 0.46)), ((0.49, 0.30), (0.38, 0.40), (0.34, 0.52))):
            d.line([p(*k) for k in l], fill=c, width=w, joint="curve")
            for k in l:
                x, y = p(*k); d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)
    return im.resize((n, n), Image.LANCZOS)


def stripes(w, h, a, b, wide, lean=1.0):
    y, x = np.mgrid[0:h * 2, 0:w * 2]
    k = ((x + y * lean) / 2 % (wide * 2) < wide)[..., None]
    return Image.fromarray(np.where(k, np.array(a), np.array(b)).astype(np.uint8)).resize((w, h), Image.LANCZOS)


def poster_ferry(w=400, h=600):
    im = Image.new("RGB", (w * 2, h * 2), (20, 48, 66)); d = ImageDraw.Draw(im)
    for y in range(h * 2):
        t = y / (h * 2)
        d.line([0, y, w * 2, y], fill=tuple(int(a + (b - a) * min(1, t * 1.7)) for a, b in zip((16, 38, 62), (226, 134, 70))))
    d.ellipse([470, 330, 690, 550], fill=(250, 214, 150))
    d.rectangle([0, 640, 800, 1200], fill=(18, 52, 66))
    for k in range(26):
        y = 650 + k * 11 + k * k * 0.35; r = 110 * (1 - k / 40) * rng.uniform(0.5, 1.2)
        d.line([580 - r, y, 580 + r, y], fill=(240, 176, 110), width=4)
    d.polygon([(70, 660), (510, 660), (470, 742), (120, 742)], fill=(236, 226, 204)); d.polygon([(70, 660), (510, 660), (502, 684), (84, 684)], fill=(158, 34, 26))
    d.rectangle([160, 600, 420, 660], fill=(240, 232, 212)); d.rectangle([220, 556, 360, 600], fill=(228, 218, 196)); d.rectangle([262, 486, 316, 560], fill=(158, 34, 26)); d.rectangle([262, 500, 316, 516], fill=(20, 30, 40))
    for x in range(176, 410, 34):
        d.ellipse([x, 620, x + 16, 636], fill=(30, 50, 66))
    f = font(FUT, 108); d.text((400, 130), "LAST BOAT", font=f, fill=(250, 238, 210), anchor="mm"); d.text((400, 232), "11.40 PM", font=font(FUT, 76), fill=(250, 238, 210), anchor="mm")
    d.text((400, 960), "HARBOUR FERRIES", font=font(FUT, 72), fill=(246, 226, 190), anchor="mm"); d.text((400, 1040), "Every night but Christmas", font=font(BOD, 52, 1), fill=(246, 226, 190), anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


def poster_soap(w=400, h=600):
    im = Image.new("RGB", (w * 2, h * 2), (222, 206, 168)); d = ImageDraw.Draw(im)
    for k in range(18):
        a0 = k * 20; d.pieslice([-420, -180, 1220, 1460], a0, a0 + 10, fill=(212, 84, 48))
    d.ellipse([170, 400, 630, 860], fill=(238, 226, 196))
    d.rounded_rectangle([300, 440, 500, 830], 34, fill=(24, 84, 88)); d.rounded_rectangle([346, 380, 454, 450], 14, fill=(30, 34, 40)); d.rectangle([316, 560, 484, 730], fill=(240, 230, 204))
    d.text((400, 620), "NIGHT", font=font(FUT, 44), fill=(180, 40, 28), anchor="mm"); d.text((400, 676), "TONIC", font=font(FUT, 44), fill=(180, 40, 28), anchor="mm")
    d.rectangle([0, 60, 800, 250], fill=(24, 40, 56)); d.text((400, 155), "STILL AWAKE?", font=font(FUT, 100), fill=(244, 232, 204), anchor="mm")
    d.rectangle([0, 980, 800, 1200], fill=(24, 40, 56)); d.text((400, 1050), "PELLOW'S", font=font(ROCK, 84), fill=(244, 206, 130), anchor="mm"); d.text((400, 1130), "for people on the late shift", font=font(BOD, 44, 1), fill=(244, 232, 204), anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


def dial(n=300):
    im = Image.new("RGB", (n * 3, n * 3), (232, 222, 196)); d = ImageDraw.Draw(im); c = n * 1.5
    d.ellipse([12, 12, n * 3 - 12, n * 3 - 12], outline=(26, 26, 26), width=14)
    for k in range(60):
        a = math.radians(k * 6); r0, r1 = (0.80, 0.93) if k % 5 == 0 else (0.88, 0.93)
        d.line([(c + r0 * c * math.sin(a), c - r0 * c * math.cos(a)), (c + r1 * c * math.sin(a), c - r1 * c * math.cos(a))], fill=(24, 24, 24), width=16 if k % 5 == 0 else 6)
    for k, t in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        a = math.radians(k * 30); d.text((c + 0.64 * c * math.sin(a), c - 0.64 * c * math.cos(a)), t, font=font(BOD, 92, 2), fill=(24, 24, 24), anchor="mm")
    return im.resize((n, n), Image.LANCZOS)


def front(w=260, h=340):
    im = Image.new("RGB", (w * 3, h * 3), (208, 200, 178)); d = ImageDraw.Draw(im); ink = (40, 38, 36); W = w * 3
    d.text((W / 2, 62), "The Harbor Courier", font=font(BOD, 78, 2), fill=ink, anchor="mm"); d.line([24, 116, W - 24, 116], fill=ink, width=4)
    d.text((W / 2, 178), "RAIN TO GO ON", font=font(BOD, 88, 2), fill=ink, anchor="mm"); d.text((W / 2, 262), "Harbour wall holds; pumps out on Mill Street", font=font(BOD, 34, 1), fill=ink, anchor="mm")
    d.rectangle([30, 310, 450, 620], fill=(96, 94, 90)); d.rectangle([30, 500, 450, 620], fill=(58, 57, 55))
    for k in range(9):
        d.rectangle([44 + k * 45, 400 + int(rng.uniform(0, 70)), 44 + k * 45 + 38, 520], fill=(44, 43, 42))
    for x0, x1, y0 in ((474, W - 30, 310), (30, 232, 650), (252, 452, 650), (474, W - 30, 650)):
        for y in range(y0, 990 if y0 > 600 else 620, 15):
            d.line([x0, y, x0 + (x1 - x0) * rng.uniform(0.85, 1), y], fill=(104, 100, 92), width=5)
    return im.resize((w, h), Image.LANCZOS)


def sheet():
    s = Sheet()
    P = json.loads((ROOT / "city/plan.json").read_text())["roads"]
    for k, r in P.items():                                     # white letters on dark blue enamel
        s.add("road." + k, aged(plate(396, 84, (18, 38, 74), (232, 230, 220), [(r["label"].upper(), DIN, 46, 44)], (232, 230, 220), 6, 10, 5), 1.0, 0.1))
    s.add("oneway", aged(plate(330, 100, (16, 16, 17), (230, 228, 220), [("ONE WAY", DINC, 62, 54)], (230, 228, 220), 5, 8), 1.0, 0.4))
    for k, c in (("lens.red", (92, 12, 8)), ("lens.amber", (110, 58, 8)), ("lens.green", (8, 74, 50))):
        s.add(k, lens(c))
    s.add("lens.clear", lens((150, 150, 145))); s.add("walk", figure("walk")); s.add("stand", figure("stand"))
    s.add("telephone", plate(420, 84, (232, 230, 214), (22, 40, 74), [("TELEPHONE", FUT, 56, 44)]))
    s.add("stripes", aged(stripes(420, 60, (196, 84, 20), (212, 206, 192), 36), 1.6, 0.4)); s.add("hazard", aged(stripes(420, 40, (196, 150, 24), (22, 22, 22), 28), 1.8, 0.8))
    s.add("bus", aged(plate(200, 300, (22, 66, 62), (236, 230, 208), [("BUS", FUT, 74, 62), ("STOP", FUT, 54, 128), ("7  11  24", DIN, 38, 200, (240, 196, 96)), ("NIGHT BUS N2", DIN, 24, 256)], (236, 230, 208)), 1.0, 0.5))
    t = plate(200, 300, (226, 220, 200), (40, 40, 40), [("LAST BUSES", FUT, 26, 28)])
    d = ImageDraw.Draw(t)
    for r in range(19):
        for c in range(4):
            d.text((14 + c * 47, 50 + r * 12.6), f"{(18 + r // 3 + c // 2) % 24:02d}.{int(rng.integers(0, 12)) * 5:02d}", font=font(DIN, 12), fill=(60, 60, 60))
    s.add("times", aged(t, 1.0, 0.1))
    s.add("parking", aged(plate(170, 250, (222, 220, 208), (150, 24, 18), [("NO", FUT, 46, 40), ("PARKING", FUT, 32, 86), ("11 PM", DIN, 40, 142, (30, 30, 30)), ("TO 6 AM", DIN, 30, 184, (30, 30, 30)), ("TOW AWAY", DIN, 22, 224)], (150, 24, 18)), 1.0, 0.6))
    st = plate(256, 256, (156, 22, 18), (232, 228, 218), [("STOP", DINC, 104, 134)]); d = ImageDraw.Draw(st); k = 256 * 0.2929
    pts = [(k, 9), (256 - k, 9), (247, k), (247, 256 - k), (256 - k, 247), (k, 247), (9, 256 - k), (9, k)]; d.line(pts + [pts[0], pts[1]], fill=(232, 228, 218), width=6)
    s.add("stop", aged(st, 1.0, 0.5))
    s.add("yield", aged(plate(120, 120, (200, 150, 24), (20, 20, 20), [("SLOW", DINC, 44, 62)]), 1.2, 0.7))
    s.add("poster.ferry", aged(poster_ferry(), 0.5, 0)); s.add("poster.tonic", aged(poster_soap(), 0.5, 0))
    s.add("clock", aged(dial(), 0.6, 0.0)); s.add("paper", aged(front(), 0.6, 0))
    s.add("letters", aged(plate(240, 60, (26, 50, 92), (226, 222, 206), [("LETTERS", ROCK, 38, 31)]), 0.8, 0.2, False))
    s.add("collect", aged(plate(120, 160, (222, 216, 196), (40, 40, 44), [("COLLECTED", DIN, 18, 22), ("8.00", DIN, 26, 56), ("13.00", DIN, 26, 86), ("18.30", DIN, 26, 116), ("not Sundays", BOD, 16, 142, None, 60, 1)], (40, 40, 44), 4, 4), 1.0, 0.3))
    k = Image.new("RGB", (240, 320), (150, 152, 150)); d = ImageDraw.Draw(k)
    for r in range(4):
        for c in range(3):
            d.rounded_rectangle([18 + c * 72, 20 + r * 74, 76 + c * 72, 78 + r * 74], 6, fill=(204, 204, 198), outline=(70, 70, 70), width=2); d.text((47 + c * 72, 49 + r * 74), "123456789*0#"[r * 3 + c], font=font(DIN, 38), fill=(24, 24, 24), anchor="mm")
    s.add("keys", aged(k.resize((120, 160), Image.LANCZOS), 1.2, 0.0))
    s.add("dialcard", aged(plate(200, 130, (228, 224, 208), (30, 40, 70), [("LIFT. WAIT FOR TONE.", DIN, 17, 24), ("LOCAL CALL 25c", FUT, 22, 54), ("EMERGENCY 911", FUT, 22, 84, (150, 20, 16)), ("No coin needed", DIN, 14, 110)]), 1.0, 0.0))
    s.add("danger", aged(plate(150, 190, (214, 164, 28), (18, 18, 18), [("DANGER", DINC, 40, 30), ("HIGH VOLTAGE", DINC, 24, 164)], (18, 18, 18), 4, 4), 1.0, 0.6))
    im = Image.open  # noqa
    d = ImageDraw.Draw(s.im); x0, y1 = s.at["danger"][0] * 2048, (1 - s.at["danger"][3]) * 2048
    d.polygon([(x0 + 84, y1 + 52), (x0 + 52, y1 + 104), (x0 + 74, y1 + 104), (x0 + 62, y1 + 146), (x0 + 102, y1 + 88), (x0 + 78, y1 + 88)], fill=(20, 20, 20))
    s.add("meter", aged(plate(110, 140, (206, 200, 182), (30, 30, 30), [("EXPIRED", DINC, 26, 30, (170, 24, 18)), ("0   30   60", DIN, 16, 62), ("25c = 30 MIN", DIN, 14, 104), ("8 AM - 6 PM", DIN, 13, 124)], (30, 30, 30), 3, 3), 0.8, 0.2))
    s.add("litter", aged(plate(220, 120, (24, 56, 40), (224, 216, 190), [("KEEP THE", FUT, 22, 28), ("HARBOUR", FUT, 34, 60), ("CLEAN", FUT, 34, 94)]), 1.2, 0.3, False))
    s.add("fish", aged(plate(300, 110, (118, 88, 58), (42, 26, 18), [("FISH QUAY", ROCK, 46, 38), ("RETURN EMPTY", DIN, 28, 82)]), 2.0, 0.0))
    s.add("closed", aged(plate(300, 130, (190, 82, 20), (22, 20, 18), [("ROAD", DINC, 50, 38), ("WORKS", DINC, 50, 92)], (22, 20, 18), 5, 8), 1.2, 0.5))
    b = plate(270, 400, (24, 28, 26), (222, 216, 200), [("SOUP", TYPE, 58, 70, (232, 210, 150)), ("of the night", TYPE, 24, 116), ("leek & potato", TYPE, 30, 184), ("$2.50", TYPE, 52, 246, (232, 150, 120)), ("COFFEE", TYPE, 40, 316), ("till late", TYPE, 24, 356)])
    a = np.asarray(b, np.float32); m = a.mean(2) > 60; a[m] *= (0.72 + 0.28 * rng.random(m.sum()))[:, None]; a += np.clip(cloud(400, 270, 30), 0, 3)[..., None] * 5
    s.add("chalk", Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5)))
    s.add("bill", aged(plate(150, 210, (196, 180, 140), (40, 30, 30), [("LOST", ROCK, 44, 34), ("GREY CAT", TYPE, 22, 84), ("one white foot", TYPE, 15, 112), ("answers to food", TYPE, 15, 134), ("ask at the diner", TYPE, 15, 180)]), 1.8, 0.0))
    s.add("well", well())
    s.add("plaque", aged(plate(260, 130, (74, 62, 40), (196, 170, 112), [("TO THOSE WHO", BOD, 24, 34), ("DID NOT COME BACK", BOD, 24, 66), ("FROM SEA", BOD, 24, 98)], (150, 126, 80), 5, 3), 0.8, 0))
    s.im.save(ART / "street_sheet.png"); (ART / "street_sheet.json").write_text(json.dumps(s.at, indent=0))
    print("sheet used to", s.y + s.row)


# ---------------------------------------------------------------- cutouts
SS = 3
N = 512
CELLS = ["plane", "plane2", "lime", "twig", "pine", "pine2", "ivy", "ivy2", "hedge", "shrub", "grass", "weeds", "wire", "basket", "fallen", "litter"]


def outline(kind):
    """Leaf shape: a list of points, stem at 0,0, tip at 0,1."""
    if kind == "plane":                                        # five lobes
        p = [(0, 0.12), (0.18, 0.05), (0.46, 0.10), (0.36, 0.26), (0.62, 0.42), (0.40, 0.48), (0.42, 0.62), (0.22, 0.60), (0.12, 0.78), (0, 1.0)]
    elif kind == "ivy":
        p = [(0, 0.10), (0.20, 0.0), (0.44, 0.10), (0.36, 0.34), (0.46, 0.50), (0.20, 0.62), (0, 1.0)]
    elif kind == "lime":
        t = np.linspace(0, 1, 9); p = [(0.40 * math.sin(math.pi * k ** 0.72) ** 0.9, k) for k in t]
    else:
        t = np.linspace(0, 1, 7); p = [(0.24 * math.sin(math.pi * k ** 0.85), k) for k in t]
    return p + [(-x, y) for x, y in p[::-1]]


SHAPES = {k: np.array(outline(k)) for k in ("plane", "ivy", "lime", "long")}


def leaf(d, x, y, size, turn, kind, col, squash=1.0, stem=True, curl=0.0):
    p = SHAPES[kind] * [size * squash, -size]
    p[:, 0] += curl * size * (SHAPES[kind][:, 1] ** 2)
    c, s = math.cos(turn), math.sin(turn)
    w = lambda q: (x + q[0] * c - q[1] * s, y + q[0] * s + q[1] * c)
    f = tuple(int(max(0, min(255, v))) for v in col)
    dark = tuple(int(v * 0.72) for v in f); light = tuple(int(min(255, v * 1.22 + 5)) for v in f)
    half = [w(q) for q in p[: len(p) // 2 + 1]] + [w((curl * size, -size)), w((0, 0))]
    d.polygon([w(q) for q in p], fill=f)
    d.polygon(half, fill=dark if (turn % 6.28) < 3.14 else tuple(int(v * 0.88) for v in f))
    lw = max(1, int(size * 0.022))
    d.line([w((0, 0)), w((curl * size * 0.4, -size * 0.5)), w((curl * size, -size * 0.96))], fill=light, width=lw)
    for t in ((0.25, 0.40, 0.44), (0.42, 0.34, 0.6), (0.6, 0.22, 0.76)):
        for g in (-1, 1):
            d.line([w((curl * size * t[0] ** 2, -size * t[0])), w((g * t[1] * size * 0.85 * squash, -size * t[2]))], fill=light, width=max(1, lw - 1))
    if stem:
        d.line([w((0, 0)), w((size * 0.03, size * 0.22))], fill=(52, 40, 24), width=lw + 1)


def hue(kind, r):
    """Dark, wet, late in the year."""
    pal = dict(plane=[(74, 64, 26), (96, 72, 24), (62, 66, 30), (110, 66, 22), (78, 46, 20), (50, 58, 28)], lime=[(120, 100, 28), (96, 92, 30), (136, 98, 26), (70, 74, 28), (92, 62, 22)],
               ivy=[(28, 48, 24), (22, 40, 22), (38, 56, 28), (30, 44, 26), (60, 44, 28)], hedge=[(26, 42, 20), (32, 50, 24), (20, 34, 18), (46, 52, 26)], shrub=[(34, 48, 26), (44, 54, 28), (62, 50, 26), (26, 40, 24)])[kind]
    c = np.array(pal[r.integers(len(pal))], np.float32)
    return c * r.uniform(0.72, 1.2)


def branch(d, x, y, a, l, w, r, out, depth=0, bend=0.12):
    """A twig that forks. Collects points where leaves hang."""
    n = 7
    for k in range(n):
        x2, y2 = x + math.sin(a) * l / n, y - math.cos(a) * l / n
        d.line([x, y, x2, y2], fill=tuple(int(v * r.uniform(0.85, 1.1)) for v in (46, 38, 30)), width=max(1, int(w * (1 - 0.6 * k / n))))
        x, y = x2, y2; a += r.normal(0, bend)
        if k > 0:
            out.append((x, y, a))
        if depth < 3 and k > 0 and r.random() < 0.72:
            branch(d, x, y, a + r.choice([-1, 1]) * r.uniform(0.45, 0.95), l * r.uniform(0.35, 0.6), w * 0.55, r, out, depth + 1, bend)


def cell(name):
    q = N * SS
    r = np.random.default_rng(sum(map(ord, name)) * 7 + 3)
    im = Image.new("RGBA", (q, q), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if name in ("plane", "plane2", "lime", "twig"):
        tips = []
        for a, l in ((0.0, 0.66), (-0.5, 0.50), (0.52, 0.50)):
            branch(d, q / 2 + a * 20, q * 0.99, a, q * l, q * 0.013, r, tips)
        want = dict(plane=64, plane2=26, lime=120, twig=5)[name]
        size = dict(plane=0.155, plane2=0.15, lime=0.095, twig=0.13)[name]
        for k in r.permutation(len(tips))[:want]:
            x, y, a = tips[k]
            hang = a + r.normal(0, 0.9) + (0.9 if r.random() < 0.5 else -0.9)
            leaf(d, x, y, q * size * r.uniform(0.6, 1.1), hang, "lime" if name == "lime" else "plane", hue("lime" if name == "lime" else "plane", r), r.uniform(0.55, 1.0), True, r.normal(0, 0.12))
    elif name.startswith("pine"):
        def spray(x, y, a, l, dep=0):
            n = int(l / (q * 0.0055))
            for k in range(n):
                t = k / n; x2, y2 = x + math.sin(a) * l * t, y - math.cos(a) * l * t
                for s in (-1, 1):
                    b = a + s * r.uniform(0.5, 1.0); m = q * 0.05 * (1 - 0.55 * t) * r.uniform(0.7, 1.15)
                    g = r.uniform(0.6, 1.25); c = (int(24 * g), int(42 * g), int(28 * g), 255)
                    d.line([x2, y2, x2 + math.sin(b) * m, y2 - math.cos(b) * m], fill=c, width=SS + 1)
                if dep == 0 and k and k % 11 == 0:
                    s = 1 if (k // 11) % 2 else -1
                    spray(x2, y2, a + s * r.uniform(0.6, 0.85), l * 0.52 * (1 - 0.6 * t), 1)
            d.line([x, y, x + math.sin(a) * l, y - math.cos(a) * l], fill=(50, 38, 28, 255), width=SS * 2)
        spray(q / 2, q * 0.99, 0.0, q * 0.92)
        if name == "pine":
            spray(q / 2, q * 0.97, -0.7, q * 0.58); spray(q / 2, q * 0.97, 0.7, q * 0.58)
    elif name in ("ivy", "ivy2", "hedge", "shrub"):
        if name == "shrub":
            tips = []
            for a in (-0.7, -0.35, 0.0, 0.35, 0.7):
                branch(d, q / 2, q * 0.99, a, q * 0.56, q * 0.01, r, tips)
            for k in r.permutation(len(tips))[:240]:
                x, y, a = tips[k]; leaf(d, x, y, q * 0.075 * r.uniform(0.6, 1.2), a + r.normal(0, 1.0), "long", hue("shrub", r) * (0.7 + 0.5 * (1 - y / q)), 1.0, False)
        else:
            m = dict(ivy=520, ivy2=150, hedge=1500)[name]; sz = dict(ivy=0.098, ivy2=0.10, hedge=0.052)[name]
            for k in range(m):
                x, y = r.uniform(0.03, 0.97) * q, r.uniform(0.03, 0.97) * q
                if name == "ivy":
                    e = 0.44 + 0.05 * math.sin(7 * math.atan2(y - q / 2, x - q / 2) + 1)
                    if math.hypot(x / q - 0.5, y / q - 0.5) > e and r.random() < 0.8:
                        continue
                if name == "ivy2" and abs(x / q - 0.5 - 0.14 * math.sin(y / q * 6)) > 0.10 + 0.14 * (1 - y / q) * r.random():
                    continue
                if name == "hedge" and math.hypot(x / q - 0.5, y / q - 0.5) > 0.40 + 0.08 * r.random():
                    continue
                t = k / m
                leaf(d, x, y, q * sz * r.uniform(0.6, 1.15), math.pi + r.normal(0, 0.8 if name != "hedge" else 3), "ivy" if name != "hedge" else "lime", hue("ivy" if name != "hedge" else "hedge", r) * (0.45 + 0.65 * t), r.uniform(0.7, 1.0), False, r.normal(0, 0.1))
            if name == "ivy2":
                pass
    elif name in ("grass", "weeds"):
        for k in range(260 if name == "grass" else 120):
            x = q * (0.5 + r.normal(0, 0.15)); a = (x / q - 0.5) * 2.0 + r.normal(0, 0.25); l = q * r.uniform(0.25, 0.9) * (1 - abs(x / q - 0.5) * 1.1)
            g = r.uniform(0.6, 1.3); c = (np.array([48, 54, 24]) if r.random() < 0.6 else np.array([92, 78, 44])) * g
            pts = [(x, q * 0.995)]; bx, by = x, q * 0.995
            for j in range(8):
                bx += math.sin(a) * l / 8; by -= math.cos(a) * l / 8; a += r.normal(0.06 * np.sign(a), 0.05); pts.append((bx, by))
            for j in range(8):
                d.line([pts[j], pts[j + 1]], fill=(*[int(v) for v in np.clip(c, 0, 255)], 255), width=max(1, int(SS * 2.6 * (1 - j / 9))))
        if name == "weeds":
            for k in range(46):
                x, y = q * (0.5 + r.normal(0, 0.2)), q * r.uniform(0.45, 0.98); leaf(d, x, y, q * 0.14 * r.uniform(0.5, 1), r.normal(0, 1.1), "long", hue("shrub", r) * 1.1, 1.2, False)
    elif name == "wire":                                       # diamond mesh, seamless
        w = int(q * 0.007); s = q / 10
        for k in range(-10, 21):
            for g, c in ((1, (128, 130, 130)), (-1, (104, 106, 106))):
                d.line([k * s, 0 if g > 0 else q, k * s + q, q if g > 0 else 0], fill=(*c, 255), width=w)
    elif name == "basket":
        w = int(q * 0.012)
        for k in range(17):
            d.line([(k + 0.5) * q / 17, 0, (k + 0.5) * q / 17, q], fill=(92, 96, 92, 255), width=w)
        for k in range(9):
            d.line([0, (k + 0.5) * q / 9, q, (k + 0.5) * q / 9], fill=(112, 116, 112, 255), width=w)
    elif name in ("fallen", "litter"):
        n = 34 if name == "fallen" else 12
        for k in range(n):
            a, m = r.uniform(0, 6.28), abs(r.normal(0, 0.19)); x, y = q * (0.5 + m * math.cos(a)), q * (0.5 + m * math.sin(a))
            leaf(d, np.clip(x, q * .12, q * .88), np.clip(y, q * .12, q * .88), q * r.uniform(0.09, 0.16), r.uniform(0, 6.28), r.choice(["plane", "plane", "lime"]), hue("plane", r) * r.uniform(0.55, 1.0), r.uniform(0.6, 1), True, r.normal(0, 0.2))
        if name == "litter":
            for x, y, w, h, a, c in ((0.36, 0.44, 0.24, 0.15, 24, (178, 170, 146)), (0.62, 0.60, 0.13, 0.13, -30, (150, 40, 28))):
                g = Image.new("RGBA", (int(q * w), int(q * h)), (*c, 255)); gd = ImageDraw.Draw(g)
                for j in range(5):
                    gd.line([q * 0.02, q * (0.02 + j * 0.022), q * (w - 0.03), q * (0.02 + j * 0.022)], fill=tuple(int(v * 0.6) for v in c) + (255,), width=SS)
                g = g.rotate(a, expand=True); im.alpha_composite(g, (int(q * x - g.width / 2), int(q * y - g.height / 2)))
    a = np.asarray(im, np.float32) / 255
    al = a[..., 3]
    # colour under the holes comes from the nearest leaf, so edges never go black or white
    k = distance_transform_edt(al < 0.5, return_distances=False, return_indices=True)
    rgb = a[..., :3][k[0], k[1]]
    lit = gaussian_filter(al, q * 0.03)
    if name not in ("wire", "basket"):
        rgb = rgb * (1.12 - 0.38 * np.clip(lit, 0, 1))[..., None]
    rgb = rgb * dict(ivy=1.7, ivy2=1.7, hedge=1.75, shrub=1.3).get(name, 1.0)
    out = np.dstack([rgb, al])
    out = out.reshape(N, SS, N, SS, 4).mean((1, 3))
    return out


def leaves():
    big = np.zeros((2048, 2048, 4), np.float32)
    for i, k in enumerate(CELLS):
        c = cell(k)
        if k not in ("wire", "basket"):                        # keep clear of the neighbours, but not at the foot, where twigs join
            e = np.ones((N, N)); e[:3] = e[:, :3] = e[:, -3:] = 0
            c[..., 3] *= e
        big[(i // 4) * N:(i // 4 + 1) * N, (i % 4) * N:(i % 4 + 1) * N] = c
    a = big[..., 3]; big[..., 3] = np.clip(a * 1.25, 0, 1)
    Image.fromarray((np.clip(big, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(ART / "street_leaves.png")
    (ART / "street_leaves.json").write_text(json.dumps(CELLS))


if __name__ == "__main__":
    for t in sys.argv[1:] or ["paint", "tarp", "cast", "sheet", "leaves"]:
        globals()[t](); print("made", t, flush=True)
