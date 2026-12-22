"""The painted wall on the back of the theatre: python3 city/blocks/_row_art.py. Writes art/city_marlow.png, 2048 by 1024, with alpha: lead paint a lifetime old, gone wherever the brick has spat it off."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
W, H = 2048, 1024
rng = np.random.default_rng(8)


def font(size, heavy=True):
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Futura.ttc", size, index=4 if heavy else 0)


def noise(cells, seed):
    g = np.random.default_rng(seed).random((max(2, H // cells), max(2, W // cells)))
    return np.asarray(Image.fromarray((g * 255).astype("uint8")).resize((W, H), Image.BICUBIC), float) / 255


def line(d, text, y, size, colour, spread=0, width=None):
    f = font(size)
    ws = [d.textlength(c, font=f) for c in text]
    gap = spread if width is None else (width - sum(ws)) / (len(text) - 1)
    x = (W - sum(ws) - gap * (len(text) - 1)) / 2
    for c, w in zip(text, ws):
        d.text((x, y), c, font=f, fill=colour, anchor="ls")
        x += w + gap


im = Image.new("RGB", (W, H), (34, 40, 52))
d = ImageDraw.Draw(im)
d.rectangle([26, 26, W - 27, H - 27], outline=(196, 178, 134), width=12)
d.rectangle([52, 52, W - 53, H - 53], outline=(196, 178, 134), width=4)
line(d, "MARLOW", 500, 400, (222, 204, 160), width=1780)
d.rectangle([140, 560, W - 141, 574], fill=(150, 44, 34))
line(d, "PICTURE HOUSE", 740, 172, (222, 204, 160), width=1700)
line(d, "TWICE  NIGHTLY    ALWAYS  DRY", 900, 92, (178, 92, 62), width=1500)
rgb = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)), float)
big, mid, small = noise(190, 1), noise(38, 2), noise(9, 3)
rgb *= (0.62 + 0.5 * mid)[..., None]
yy, xx = np.mgrid[0:H, 0:W]
run = noise(24, 5)[:1].repeat(H, 0) * (yy / H)                # rain has carried it down
rgb = rgb * (1 - 0.25 * run)[..., None]
# the courses show through: a joint every 75 mm of a wall 10.4 m wide
px = W / 10.4
row = (yy / (0.075 * px)) % 1
half = (np.floor(yy / (0.075 * px)) % 2) * 0.5
col = (xx / (0.225 * px) + half) % 1
joint = (row < 0.15) | (col < 0.05)
keep = 0.40 * big + 0.34 * mid + 0.30 * small
wear = keep - 0.36 - 0.16 * joint - 0.10 * (np.abs(yy / H - 0.5) * 2) ** 3 - 0.09 * run
a = np.clip(wear * 7.0 + 0.30, 0, 1) * 0.94
out = np.dstack([np.clip(rgb, 0, 255), a * 255]).astype("uint8")
Image.fromarray(out, "RGBA").save(ROOT / "art/city_marlow.png")
print("art/city_marlow.png", round(float((a > 0.5).mean()), 2))
