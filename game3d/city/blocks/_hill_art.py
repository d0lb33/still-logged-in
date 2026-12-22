"""The one picture sheet of the three hill blocks, art/city_hill.png (2048).
  1. Blender -b --factory-startup -P city/blocks/_hill_art.py            photographs a wood of our own firs into build/city/_hill/
  2. /opt/miniconda3/bin/python3 city/blocks/_hill_art.py                draws the rest and lays out the sheet; the cells are in _hill_kit.CELL"""
import math
import random
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "build/city/_hill"; WORK.mkdir(parents=True, exist_ok=True)
try:
    import bpy
except ImportError:
    bpy = None

if bpy:
    sys.path[:0] = [str(ROOT / "blender"), str(ROOT / "city/blocks")]
    from city import *  # noqa
    import lib, _hill_kit as H
    zone("city/_hill"); s = C.scene
    b = s.world.node_tree.nodes["Background"]; b.inputs[0].default_value, b.inputs[1].default_value = (1, 1, 1, 1), 1.15
    for n in range(2):
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        r = random.Random(n + 3)
        for row in range(4):
            for i in range(-1, 8):
                x = -12 + i * 3.5 + r.uniform(-1.1, 1.1) + row * 0.9; h = r.uniform(7.0, 11.4) - row * 0.2
                for w in (-24, 0, 24):                              # the same trees again on both sides, so the strip meets itself
                    if -17 < x + w < 17:
                        H.stand(("fir", (i + row) % 5), H.fir_((i + row) % 5), x + w, row * 2.2, -0.2, i * 1.3 + row, h / 12)
        lib.setup(1024, 512, 96, 100, 0.0); s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.render.film_transparent = True
        s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.use_denoising = 1, 0, False
        f = s.render.image_settings; f.file_format, f.color_mode, f.color_depth = "PNG", "RGBA", "8"
        d = bpy.data.cameras.new("c"); d.type, d.ortho_scale, d.clip_end = "ORTHO", 24, 300; o = put(d, "c", (0, -60, 6), (math.pi / 2, 0, 0)); s.camera = o
        s.render.filepath = str(WORK / f"wood{n}.png"); bpy.ops.render.render(write_still=True)
    sys.exit()

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter
sys.path.insert(0, str(ROOT / "city/blocks"))
CELL = eval("dict(" + (ROOT / "city/blocks/_hill_kit.py").read_text().split("CELL = dict(")[1].split("\n\n")[0])
N = 2048
sheet = np.zeros((N, N, 4), np.float32)
FONTS = "/System/Library/Fonts/Supplemental/"
font = lambda n, s: ImageFont.truetype(FONTS + dict(f="Futura.ttc", g="GillSans.ttc", b="Baskerville.ttc", d="DIN Condensed Bold.ttf")[n], s)


def fog(h, w, s, seed):
    r = np.random.default_rng(seed); a = np.zeros((h, w), np.float32)
    for k, g in ((1, 1), (2, 0.6), (4, 0.4), (8, 0.25)):
        q = gaussian_filter(r.normal(size=(h, w)), s / k, mode="wrap"); a += g * q / q.std()
    return a / 1.3


def lay(name, im, bleed=True):
    u0, v0, u1, v1 = CELL[name]; x0, x1, y0, y1 = round(u0 * N), round(u1 * N), round((1 - v1) * N), round((1 - v0) * N)
    im = im.convert("RGBA").resize((x1 - x0, y1 - y0), Image.LANCZOS); a = np.asarray(im, np.float32) / 255
    if bleed and a[..., 3].min() < 0.5:                             # colour runs on under the holes, so that no edge goes pale
        i = distance_transform_edt(a[..., 3] < 0.6, return_distances=False, return_indices=True); a = np.dstack([a[..., :3][i[0], i[1]], a[..., 3]])
    sheet[y0:y1, x0:x1] = a


def bracken(seed):
    r = random.Random(seed); im = Image.new("RGBA", (2048, 1024), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(34):
        x, a = 1024 + r.gauss(0, 300), r.gauss(0, 0.62); y, L = 1024, r.uniform(560, 930); c = r.choice([(74, 48, 27), (60, 41, 25), (84, 57, 32), (52, 48, 25), (54, 35, 22)]); q = r.uniform(0.65, 1.1); c = tuple(int(v * q) for v in c)
        n = 26; bend = r.uniform(0.4, 1.3) * (1 if a > 0 else -1)
        for i in range(n):
            t = i / n; x1, y1 = x + math.sin(a) * L / n, y - math.cos(a) * L / n
            d.line([x, y, x1, y1], fill=(*c, 255), width=max(2, int(9 * (1 - t))))
            if t > 0.22:
                w = 190 * math.sin(math.pi * min(1, (t - 0.16) * 1.05)) ** 0.7 * (1 - 0.45 * t)
                for s in (-1, 1):
                    b = a + s * r.uniform(1.05, 1.35); ex, ey = x1 + math.sin(b) * w, y1 - math.cos(b) * w + w * 0.22; px, py = math.cos(b) * 11, math.sin(b) * 11
                    d.polygon([(x1 - px, y1 - py), (x1 + px, y1 + py), (ex, ey)], fill=(*c, 255))
                    for j in range(1, 6):
                        u = j / 6; mx, my = x1 + (ex - x1) * u, y1 + (ey - y1) * u; z = 26 * (1 - u) + 6
                        d.polygon([(mx - px * 3 * (1 - u) - z * .3, my - z * .6), (mx + 5, my), (mx + px * 3 * (1 - u) + z * .3, my + z * .6)], fill=(*[int(v * 0.86) for v in c], 255))
            x, y, a = x1, y1, a + bend / n
    return im


def blades(seed, n, cols, wide, tall, w):
    r = random.Random(seed); im = Image.new("RGBA", (2048, 1024), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(n):
        x, y, a = 1024 + r.gauss(0, wide), 1030, r.gauss(0, 0.34); a += (x - 1024) / 1500; L = r.uniform(0.45, 1) * tall; c = r.choice(cols); q = r.uniform(0.55, 1.15); c = tuple(int(v * q) for v in c); p = [(x, y)]; b = r.gauss(0, 1.0) + (x - 1024) / 700
        for i in range(12):
            x += math.sin(a) * L / 12; y -= math.cos(a) * L / 12; a += b / 12; p.append((x, y))
        o = [(px - w * (1 - i / 12.5), py) for i, (px, py) in enumerate(p)] + [(px + w * (1 - i / 12.5), py) for i, (px, py) in enumerate(p)][::-1]; d.polygon(o, fill=(*c, 255))
    return im


def gorse():
    r = random.Random(8); im = Image.new("RGBA", (1536, 1536), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(60):
        a = r.gauss(0, 0.6); d.line([768 + r.gauss(0, 60), 1536, 768 + math.sin(a) * 760, 1536 - math.cos(a) * 900], fill=(38, 30, 22, 255), width=9)
    for k in range(1500):
        u, t = r.gauss(0, 0.42), r.random() ** 0.7; edge = math.sqrt(max(0, 1 - min(1, abs(u)) ** 2.2)) * (0.70 + 0.17 * math.sin(u * 9 + 1) + 0.13 * math.sin(u * 23)); x, y = 768 + u * 660, 1500 - t * edge * 1330
        a = r.gauss(u * 0.9, 0.5); q = 0.45 + 0.75 * t * r.uniform(0.7, 1.2); c = [int(v * q) for v in r.choice([(44, 62, 30), (36, 54, 30), (58, 66, 32), (62, 52, 30)])]; L = r.uniform(70, 150)
        for j in range(11):
            b = a + r.uniform(-1.0, 1.0); s = j / 11; bx, by = x + math.sin(a) * L * s, y - math.cos(a) * L * s
            d.line([bx, by, bx + math.sin(b) * 34, by - math.cos(b) * 34], fill=(*c, 255), width=5)
        d.line([x, y, x + math.sin(a) * L, y - math.cos(a) * L], fill=(*c, 255), width=7)
        if r.random() < 0.035:
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(176, 132, 26, 255))
    return im


def ragged(scan, seed, dark):
    a = np.asarray(Image.open(ROOT / f"scans/{scan}/color.jpg").convert("RGB").resize((512, 512)), np.float32) * dark; y, x = np.mgrid[-1:1:512j, -1:1:512j]
    f = 0.62 - np.sqrt(x * x + y * y) + 0.13 * fog(512, 512, 40, seed) + 0.10 * fog(512, 512, 5, seed + 1); f *= 1; edge = np.maximum(abs(x), abs(y)) > 0.97
    return Image.fromarray(np.dstack([np.clip(a, 0, 255), np.where((f > 0) & ~edge, 255, 0)]).astype(np.uint8), "RGBA")


def plate(w, h, back, rim=None, seed=0, r=0.05):
    im = Image.new("RGB", (w, h), back); d = ImageDraw.Draw(im)
    if rim:
        k = int(min(w, h) * 0.035); d.rounded_rectangle([k, k, w - k, h - k], int(min(w, h) * r), outline=rim, width=max(3, k // 2))
    return im, d


def say(d, xy, t, f, fill, anchor="mm", wide=None):
    if wide:
        while d.textlength(t, font=f) > wide:
            f = f.font_variant(size=f.size - 2)
    d.text(xy, t, font=f, fill=fill, anchor=anchor)


def aged(im, seed, rust=0.5):
    a = np.asarray(im.convert("RGB"), np.float32); h, w = a.shape[:2]; n = fog(h, w, w / 14, seed); m = fog(h, w, w / 90, seed + 5)
    a *= (1 - 0.10 * np.clip(n, 0, 2))[..., None]; run = gaussian_filter(np.random.default_rng(seed).normal(size=(1, w)), (0, 2.0)); run = np.repeat(run / run.std(), h, 0) * np.linspace(0.2, 1, h)[:, None]
    a *= (1 - 0.07 * np.clip(run, 0, 2))[..., None]; y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) / min(w, h)
    k = np.clip((m + n * 0.6 - 2.1 - e * 6 * (1 - rust) + rust * 0.4) * 2.5, 0, 1)[..., None]; a = a * (1 - k) + np.array([74, 38, 20]) * (0.8 + 0.25 * m[..., None]) * k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


for i in range(2):
    im = Image.open(WORK / f"wood{i}.png"); a = np.asarray(im, np.float32).copy(); a[..., :3] *= 0.9; a[..., 3] = np.where(a[..., 3] > 110, 255, 0); a[-26:, :, 3] = 255; lay(("wood", "wood2")[i], Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"))
lay("bracken", bracken(1)); lay("bracken2", bracken(5)); lay("gorse", gorse())
lay("long", blades(3, 520, [(74, 70, 38), (92, 84, 46), (58, 62, 32), (110, 96, 56)], 330, 980, 7)); lay("reeds", blades(4, 230, [(84, 78, 44), (66, 72, 38), (104, 90, 54)], 400, 1150, 8))
lay("litter", ragged("forest_leaves_03", 1, 0.62)); lay("mud", ragged("brown_mud_leaves_01", 7, 0.42))
# water sliding down the steps of the dam
h, w = 1024, 512; q = np.random.default_rng(3); a = gaussian_filter(q.normal(size=(h, w)), (60, 2.2), mode="wrap"); a /= a.std(); b = gaussian_filter(q.normal(size=(h, w)), (16, 1.2), mode="wrap"); b /= b.std(); c = np.clip(0.42 + 0.17 * a + 0.12 * b, 0.05, 1)[..., None]
lay("foam", Image.fromarray(np.clip(np.array([176, 196, 200]) * c + np.array([14, 20, 22]), 0, 255).astype(np.uint8)))
# the brass table on the terrace: what can be seen from here
im, d = plate(1536, 512, (92, 74, 40), (52, 40, 20)); ink = (30, 22, 10); r = random.Random(2); d.line([60, 330, 1476, 330], fill=ink, width=4); x = 70
while x < 1470:
    q = r.randrange(16, 58); k = r.randrange(18, 92) if 200 < x < 1240 else r.randrange(4, 22); d.rectangle([x, 330 - k, x + q, 330], outline=ink, width=3)
    for j in range(8, k - 6, 12):
        d.line([x + 6, 330 - j, x + q - 6, 330 - j], fill=ink, width=1)
    x += q
for x, t, k in ((150, "Cannery", 96), (420, "St Brannoc's", 122), (660, "Harbor TV", 176), (850, "The Marlow", 112), (1110, "The Meridian", 150), (1400, "Lighthouse", 116)):
    d.line([x, 330 - k, x, 322], fill=ink, width=3); say(d, (x, 330 - k - 22), t, font("b", 36), ink)
say(d, (768, 74), "THE CITY FROM SIGNAL HILL", font("f", 58), ink); say(d, (768, 420), "Set up by public subscription for all who watch for ships", font("b", 40), ink); lay("view", aged(im, 3, 0.0), False)
im, d = plate(1024, 1024, (22, 52, 44), (214, 204, 170)); cr = (222, 212, 180); say(d, (512, 170), "SIGNAL HILL", font("f", 120), cr, wide=860); d.line([190, 262, 834, 262], fill=cr, width=6)
for y, t, k in ((350, "PUBLIC LOOKOUT", 74), (470, "Telescopes 25 cents", 58), (556, "Reservoir walk  6 min", 58), (642, "Upper Street by the steps  12 min", 58), (770, "Gates are not locked at night.", 50), (840, "The Parks Office asks that you", 50), (900, "take your litter home.", 50)):
    say(d, (512, y), t, font("g" if k < 70 else "f", k), cr, wide=860)
lay("board", aged(im, 4, 0.25), False)
im, d = plate(512, 512, (214, 208, 190), (150, 28, 20)); say(d, (256, 120), "DANGER", font("f", 96), (160, 28, 20)); say(d, (256, 250), "DEEP COLD", font("f", 70), (24, 24, 24)); say(d, (256, 330), "WATER", font("f", 70), (24, 24, 24)); say(d, (256, 425), "No swimming. No fishing.", font("g", 36), (24, 24, 24)); lay("deep", aged(im, 5), False)
im, d = plate(512, 512, (218, 170, 30), (20, 18, 14)); say(d, (256, 118), "CLIFF", font("f", 104), (20, 18, 14)); say(d, (256, 218), "EDGE", font("f", 104), (20, 18, 14)); d.polygon([(60, 330), (250, 330), (262, 372), (246, 400), (270, 460), (60, 460)], fill=(20, 18, 14)); d.ellipse([318, 300, 352, 334], fill=(20, 18, 14)); d.line([334, 336, 356, 398], fill=(20, 18, 14), width=20); d.line([340, 350, 300, 372], fill=(20, 18, 14), width=11); d.line([340, 350, 388, 340], fill=(20, 18, 14), width=11); d.line([356, 398, 330, 444], fill=(20, 18, 14), width=13); d.line([356, 398, 398, 428], fill=(20, 18, 14), width=13); lay("edge", aged(im, 6, 0.6), False)


def diamond():
    im, d = plate(512, 512, (214, 162, 24), (20, 18, 14)); return im, d


im, d = diamond(); k = (20, 18, 14); d.polygon([(70, 440), (70, 120), (150, 130), (176, 220), (250, 270), (262, 360), (330, 440)], fill=k)
for x, y, q in ((250, 170, 30), (330, 250, 38), (390, 360, 26), (300, 110, 18)): d.regular_polygon((x, y, q), 6, q, fill=k)
lay("rocks", aged(im, 7, 0.5), False)
im, d = diamond(); d.line([(170, 440), (170, 300), (190, 240), (250, 210), (310, 190), (330, 140)], fill=k, width=40, joint="curve"); d.polygon([(330, 60), (270, 160), (392, 160)], fill=k); lay("bend", aged(im, 8, 0.4), False)
im, d = plate(512, 512, (220, 214, 196), (20, 20, 20)); d.polygon([(290, 60), (190, 210), (250, 210), (214, 330), (330, 170), (268, 170)], fill=(190, 40, 20)); say(d, (256, 372), "DANGER", font("f", 74), (20, 20, 20)); say(d, (256, 444), "HIGH VOLTAGE", font("f", 50), (20, 20, 20)); lay("volts", aged(im, 9), False)
im, d = plate(1024, 256, (28, 40, 58), (206, 196, 164)); say(d, (512, 100), "WATERWORKS LODGE", font("f", 88), (218, 208, 176), wide=900); say(d, (512, 188), "City Water Board     Keeper: ring twice", font("g", 48), (218, 208, 176)); lay("lodge", aged(im, 10, 0.2), False)
im, d = plate(512, 512, (24, 22, 20), (190, 156, 84)); go = (206, 172, 98); say(d, (256, 96), "THE CHAPEL", font("b", 66), go); say(d, (256, 160), "of the Lamp", font("b", 54), go)
for y, t in ((250, "Sundays  8 and 11"), (306, "Storm nights: the door is open"), (362, "and the lamp is lit"), (430, "for those still at sea")): say(d, (256, y), t, font("b", 38), go, wide=430)
lay("chapel", aged(im, 11, 0.0), False)
im, d = plate(512, 512, (160, 156, 142), (40, 40, 40)); say(d, (256, 110), "25c", font("f", 150), (150, 24, 18)); say(d, (256, 260), "TURN HANDLE", font("f", 54), (30, 30, 30)); say(d, (256, 330), "LOOK FOR 3 MINUTES", font("f", 40), (30, 30, 30)); say(d, (256, 420), "No coins returned", font("g", 38), (30, 30, 30)); lay("hours", aged(im, 12, 0.3), False)
im, d = plate(512, 512, (212, 206, 188), (24, 44, 76)); say(d, (256, 104), "TRANSMITTER", font("f", 62), (24, 44, 76)); say(d, (256, 172), "No. 2", font("f", 62), (24, 44, 76)); say(d, (256, 270), "Authorised staff only", font("g", 44), (30, 30, 30)); say(d, (256, 330), "beyond this gate", font("g", 44), (30, 30, 30)); say(d, (256, 420), "Faults: ring the station", font("g", 36), (30, 30, 30)); lay("mast", aged(im, 13), False)
im, d = plate(1024, 512, (22, 60, 40), (222, 218, 200)); say(d, (512, 130), "COAST ROAD", font("f", 110), (226, 222, 204)); say(d, (512, 250), "Slippery when wet", font("g", 66), (226, 222, 204)); say(d, (512, 330), "Waves may cross the barrier", font("g", 60), (226, 222, 204)); say(d, (512, 420), "in an easterly", font("g", 60), (226, 222, 204)); lay("coast", aged(im, 14, 0.4), False)
im, d = plate(256, 512, (226, 222, 208)); 
for j in range(33):
    y = 500 - j * 15; d.line([0, y, 90 if j % 5 == 0 else 48, y], fill=(20, 20, 20), width=4)
    if j % 5 == 0: say(d, (170, y), str(j // 5 + 1), font("f", 46), (20, 20, 20))
lay("fir", aged(im, 15, 0.4), False)
im, d = plate(512, 512, (60, 46, 26)); lay("dial", aged(im, 16, 0.1), False)
Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(ROOT / "art/city_hill.png", optimize=True)
print("art/city_hill.png")

# the boulders' own picture, greyer and darker (salt water and soot), with the light and shade of its relief painted in: art/city_cliffs.png
d = ROOT / "scans/rock_moss_set_01/textures"; a = np.asarray(Image.open(d / "rock_moss_set_01_diff_2k.jpg").convert("RGB").resize((1024, 1024), Image.LANCZOS), np.float32) / 255; n = np.asarray(Image.open(d / "rock_moss_set_01_nor_gl_2k.jpg").convert("RGB").resize((1024, 1024), Image.LANCZOS), np.float32) / 127.5 - 1
g = a.mean(2, keepdims=True); green = np.clip((a[..., 1:2] - a[..., 0:1]) * 9, 0, 1); a = g + (a - g) * (0.42 + 0.5 * green); hollow = np.clip(1.25 * np.clip(n[..., 2:3], 0, 1) ** 2.2 + 0.35 * n[..., 1:2], 0.28, 1.3)
Image.fromarray((np.clip(a * hollow * np.array([0.80, 0.79, 0.77]), 0, 1) * 255).astype(np.uint8)).save(ROOT / "art/city_cliffs.png", optimize=True); print("art/city_cliffs.png")
