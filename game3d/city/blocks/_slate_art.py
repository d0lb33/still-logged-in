"""The two faces of the pavement board by the theatre doors, art/city_slate.png (1024 x 768): a slate that has stood in the rain since the afternoon.  /opt/miniconda3/bin/python3 city/blocks/_slate_art.py
What it sells is what the bar inside sells. city/slate.py puts it on the board."""
import random, sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates
ROOT = Path(__file__).resolve().parents[2]; F = "/System/Library/Fonts/"
W, H, S = 512, 768, 2
sign = lambda s: ImageFont.truetype(F + "Supplemental/SignPainter.ttc", s, index=1); chalk = lambda s: ImageFont.truetype(F + "Supplemental/Chalkduster.ttf", s)


def fog(rng, sy, sx):
    a = gaussian_filter(rng.standard_normal((H * S, W * S)).astype(np.float32), (sy, sx)); return a / a.std()


def face(seed, lines, wet):
    """lines: (text, font, height, x, y, colour). wet: how far up the rain has taken the chalk."""
    rng = np.random.default_rng(seed); r = random.Random(seed); y, x = np.mgrid[0:H * S, 0:W * S].astype(np.float32); y /= H * S; x /= W * S
    slate = np.array([25, 26, 27], np.float32) * (1 + 0.10 * fog(rng, 60, 90) + 0.05 * fog(rng, 2, 2))[..., None]
    old = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(old)                     # wiped with a sleeve, many times: broad arcs of dust, and last week's words under them
    for k in range(26):
        cx, cy, R = r.uniform(-0.2, 1.2) * W * S, r.uniform(0.2, 1.5) * H * S, r.uniform(0.3, 0.9) * W * S; a = r.uniform(190, 290); d.arc([cx - R, cy - R, cx + R, cy + R], a, a + r.uniform(20, 70), fill=r.randrange(40, 120), width=r.randrange(30, 90))
    dust = gaussian_filter(np.asarray(old, np.float32), 14) / 255 * np.clip(0.6 + 0.4 * fog(rng, 1.2, 9), 0, 2)
    im = Image.new("RGB", (W * S, H * S), (0, 0, 0)); d = ImageDraw.Draw(im)
    for t, f, s, px, py, c in lines:
        d.text((px * S, py * S), t, font=f(s * S), fill=c, anchor="mm")
    word = np.asarray(im, np.float32) / 255; grain = np.clip(0.75 + 0.5 * fog(rng, 1.0, 1.0) * 0.6 + 0.25 * fog(rng, 5, 5), 0, 1.15)[..., None]
    runs = np.clip(fog(rng, 240, 7) * 0.9 - 0.45, 0, 1) * np.clip((y - wet) * 4, 0, 1)     # water has run down through it and carried the chalk along
    drag = sum(np.roll(word, k * 9, 0) * 0.86 ** k for k in range(1, 22)) / 7
    keep = np.clip(1 - 1.0 * runs - 0.55 * np.clip((y - wet) * 1.6, 0, 1) * np.clip(0.5 + 0.6 * fog(rng, 40, 26), 0, 1), 0.06, 1)[..., None]
    out = slate + 255 * (word * grain * keep * 0.80 + drag * (runs[..., None] * 0.42 + 0.05)) + (np.array([150, 146, 136]) * 0.16) * dust[..., None] * (1 - runs[..., None])
    drops = np.clip(fog(rng, 1.6, 1.4) - 3.1, 0, 1)[..., None] * 60; out += drops
    edge = np.minimum(np.minimum(x, 1 - x) * W, np.minimum(y, 1 - y) * H); out *= np.clip(0.55 + edge / 26, 0, 1)[..., None] * (1.10 - 0.42 * y)[..., None]     # shade under the frame; the lamps are above
    return np.clip(out, 0, 255).reshape(H, S, W, S, 3).mean((1, 3))


WHITE, GOLD, ROSE = (226, 222, 208), (238, 194, 96), (232, 138, 118)
a = face(3, [("Today", sign, 118, 256, 108, GOLD), ("~", chalk, 40, 256, 186, WHITE), ("Popcorn", chalk, 52, 250, 262, WHITE), ("Night Bars", chalk, 46, 262, 346, WHITE), ("Orange Cream", chalk, 40, 250, 424, ROSE), ("Hot tea", chalk, 52, 258, 508, WHITE), ("at the counter", sign, 62, 260, 624, GOLD)], 0.52)
b = face(8, [("Popcorn", chalk, 58, 250, 226, WHITE), ("Hot tea", chalk, 58, 262, 330, WHITE), ("inside", sign, 104, 258, 480, GOLD)], 0.40)
Image.fromarray(np.uint8(np.concatenate([a, b], 1)), "RGB").save(ROOT / "art/city_slate.png", optimize=True)
