"""Draws the painted words of the three canal blocks:  /opt/miniconda3/bin/python3 city/blocks/_canal_signs.py
writes art/city_cannery.png, city_westbank.png, city_cannery_quay.png and a .json of named rectangles beside each."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter

ART = Path(__file__).resolve().parents[2] / "art"
F = "/System/Library/Fonts/Supplemental/"
CREAM, WHITE, BLACK, RED, GREEN, OCHRE = (222, 208, 176), (226, 224, 214), (24, 24, 24), (138, 34, 24), (24, 62, 48), (214, 160, 60)
rng = np.random.default_rng(11)


def noise(h, w, s):
    n = gaussian_filter(rng.standard_normal((h, w)), s, mode="wrap")
    return (n - n.min()) / (n.max() - n.min())


def cell(w, h, lines, back=None, wear=0.5, rim=None, spacing=0):
    """lines: (text, font, size, colour, y centre as a share, letter spacing)"""
    im = Image.new("RGBA", (w, h), (*back, 255) if back else (*lines[0][3], 0))
    d = ImageDraw.Draw(im)
    if rim:
        d.rectangle((w * 0.012, w * 0.012, w - 1 - w * 0.012, h - 1 - w * 0.012), outline=(*rim, 255), width=max(2, int(w * 0.008)))
    for t, font, size, col, yy, sp in lines:
        name, ix = font if isinstance(font, tuple) else (font, 0)
        f = ImageFont.truetype(F + name, size, index=ix)
        total = sum(d.textlength(c, font=f) + sp for c in t) - sp
        room = w * (0.92 if back else 0.98)
        if total > room:
            size = int(size * room / total); sp *= room / total
            f = ImageFont.truetype(F + name, size, index=ix); total = sum(d.textlength(c, font=f) + sp for c in t) - sp
        cap = -f.getbbox("H", anchor="ls")[1]
        x = (w - total) / 2
        for c in t:
            d.text((x, yy * h + cap / 2), c, font=f, fill=(*col, 255), anchor="ls"); x += d.textlength(c, font=f) + sp
    a = np.asarray(im).astype(np.float32)
    n = 0.55 * noise(h, w, 3) + 0.45 * noise(h, w, 18)
    fine = noise(h, w, 1.1)
    k = np.clip((n * 0.7 + fine * 0.3 - (0.5 - 0.22 * (1 - wear) * 2)) * 9 + 1.2, 0, 1) if wear > 0.3 else np.ones((h, w))
    if back:                                                       # enamel: it chips to rust, it does not go
        rust = np.array((62, 32, 20), np.float32)
        a[..., :3] = a[..., :3] * k[..., None] + rust * (1 - k[..., None])
        a[..., 3] = 255
    else:
        a[..., 3] *= k
    a[..., :3] *= (0.80 + 0.32 * noise(h, w, 9))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def fish(w, h):
    """The tin's label, painted on the gable: a fish that has heard the news."""
    q = 3
    im = Image.new("RGBA", (w * q, h * q), (*CREAM, 0)); d = ImageDraw.Draw(im)
    W, H = w * q, h * q
    d.ellipse((W * .02, H * .04, W * .98, H * .96), fill=(*RED, 255)); d.ellipse((W * .045, H * .08, W * .955, H * .92), outline=(*CREAM, 255), width=int(H * .014))
    body = [(W * (.20 + .52 * t), H * (.47 - .155 * np.sin(np.pi * t) ** .8)) for t in np.linspace(0, 1, 40)] + [(W * (.72 - .52 * t), H * (.47 + .155 * np.sin(np.pi * t) ** .8)) for t in np.linspace(0, 1, 40)]
    d.polygon(body, fill=(*CREAM, 255))
    d.polygon([(W * .69, H * .47), (W * .82, H * .33), (W * .79, H * .47), (W * .82, H * .61)], fill=(*CREAM, 255))
    d.polygon([(W * .40, H * .33), (W * .52, H * .245), (W * .58, H * .35)], fill=(*CREAM, 255))
    d.ellipse((W * .265, H * .41, W * .295, H * .455), fill=(*RED, 255))
    d.arc((W * .27, H * .36, W * .38, H * .58), 290, 70, fill=(*RED, 255), width=int(H * .012))
    for i in range(3):
        for j in range(4 - i):
            d.arc((W * (.40 + .06 * j + .03 * i), H * (.40 + .05 * i), W * (.45 + .06 * j + .03 * i), H * (.47 + .05 * i)), 280, 80, fill=(*RED, 255), width=int(H * .008))
    f = ImageFont.truetype(F + "Rockwell.ttc", int(H * .115), index=2)
    d.text((W * .5, H * .775), "IN GOOD OIL", font=f, fill=(*CREAM, 255), anchor="mm")
    a = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32)
    n = np.clip((0.6 * noise(h, w, 4) + 0.4 * noise(h, w, 22) - .40) * 8 + .9, 0, 1)
    a[..., 3] *= n; a[..., :3] *= (0.78 + 0.34 * noise(h, w, 12))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def sheet(name, size, high, cells):
    im = Image.new("RGBA", (size, high), (*CREAM, 0)); book = {}
    x = y = row = 0
    for k, c in sorted(cells.items(), key=lambda q: -q[1].size[1]):
        if x + c.size[0] + 8 > size:
            x, y, row = 0, y + row + 8, 0
        assert y + c.size[1] <= high, (name, k)
        im.paste(c, (x + 4, y + 4)); book[k] = [x + 4, y + 4, x + 4 + c.size[0], y + 4 + c.size[1]]
        x += c.size[0] + 8; row = max(row, c.size[1])
    im.save(ART / f"city_{name}.png", optimize=True)
    (ART / f"city_{name}.json").write_text(json.dumps(dict(size=[size, high], cells=book), indent=1))
    print(name, len(book), "words, filled to", y + row)


GILL, ROCK, FUT, COP = ("GillSans.ttc", 1), ("Rockwell.ttc", 2), ("Futura.ttc", 2), ("Copperplate.ttc", 1)
DIN = "DIN Condensed Bold.ttf"
if __name__ == "__main__":
    big = {f"letter {c}": cell(300, 330, [(c, GILL, 330, CREAM, .52, 0)], wear=.75) for c in "MEROW"}
    sheet("cannery", 2048, 1536, {**big,
        "merrow": cell(1600, 190, [("MERROW & DAUGHTERS", ROCK, 142, CREAM, .52, 10)], wear=.72),
        "canners": cell(1300, 130, [("CANNERS OF HONEST FISH", GILL, 104, CREAM, .52, 14)], wear=.8),
        "cold": cell(900, 170, [("COLD STORE", GILL, 150, CREAM, .52, 16)], wear=.72),
        "fish": fish(620, 430),
        "gate": cell(560, 300, [("ALL CARTS", FUT, 74, WHITE, .25, 4), ("REPORT TO", FUT, 74, WHITE, .5, 4), ("THE GATE", FUT, 74, WHITE, .75, 4)], back=GREEN, wear=.45, rim=WHITE),
        "lights": cell(560, 200, [("NO NAKED LIGHTS", FUT, 56, RED, .34, 2), ("NO WHISTLING", FUT, 50, BLACK, .70, 2)], back=WHITE, wear=.45, rim=RED),
        "hoist": cell(420, 220, [("MIND THE", FUT, 66, BLACK, .3, 3), ("HOIST", FUT, 84, BLACK, .68, 4)], back=OCHRE, wear=.45, rim=BLACK),
        "office": cell(520, 130, [("OFFICE", COP, 100, WHITE, .5, 14)], back=BLACK, wear=.4, rim=WHITE),
        "ton": cell(260, 130, [("5 TON", GILL, 90, CREAM, .52, 4)], wear=.7),
        "one": cell(150, 200, [("1", ROCK, 210, CREAM, .5, 0)], wear=.7), "two": cell(150, 200, [("2", ROCK, 210, CREAM, .5, 0)], wear=.7), "three": cell(150, 200, [("3", ROCK, 210, CREAM, .5, 0)], wear=.7),
        "wages": cell(420, 110, [("WAGES THIS WAY", DIN, 84, WHITE, .56, 3)], back=RED, wear=.45),
    })
    sheet("westbank", 2048, 1024, {
        "boatyard": cell(1000, 150, [("SPRAGUE BOATYARD", ROCK, 100, CREAM, .52, 4)], back=GREEN, wear=.4, rim=CREAM),
        "mended": cell(700, 90, [("BOATS MENDED  HULLS TARRED", DIN, 72, CREAM, .56, 3)], back=GREEN, wear=.4),
        "chandler": cell(1000, 120, [("ROPE  LAMPS  TAR  ADVICE", GILL, 78, CREAM, .52, 6)], wear=.62),
        "patience": cell(520, 120, [("PATIENCE", ROCK, 92, OCHRE, .5, 6)], back=RED, wear=.35, rim=OCHRE),
        "slow": cell(560, 120, [("NO HURRY", ROCK, 92, CREAM, .5, 6)], back=GREEN, wear=.35, rim=CREAM),
        "bridge": cell(420, 220, [("CANAL", ROCK, 56, WHITE, .24, 4), ("BRIDGE", ROCK, 56, WHITE, .5, 4), ("No 1", ROCK, 56, WHITE, .77, 4)], back=BLACK, wear=.4, rim=WHITE),
        "mooring": cell(420, 200, [("NO MOORING", FUT, 54, BLACK, .32, 2), ("BY THE BRIDGE", FUT, 46, BLACK, .68, 1)], back=WHITE, wear=.45, rim=BLACK),
        "toll": cell(400, 90, [("TOLL HOUSE", COP, 56, CREAM, .5, 6)], back=BLACK, wear=.4),
        "bait": cell(230, 160, [("LIVE", FUT, 58, RED, .3, 4), ("BAIT", FUT, 58, RED, .7, 4)], back=WHITE, wear=.45),
    })
    sheet("cannery_quay", 2048, 1024, {
        "ship": cell(1000, 150, [("GRUDGING TERN", GILL, 118, WHITE, .52, 8)], wear=.68),
        "crane": cell(260, 260, [("4", ROCK, 280, WHITE, .5, 0)], wear=.7),
        "swl": cell(420, 110, [("LIFTS 5 TONS", DIN, 92, WHITE, .56, 4)], wear=.6),
        "jib": cell(460, 240, [("DO NOT STAND", FUT, 56, BLACK, .3, 1), ("UNDER THE HOOK", FUT, 48, BLACK, .68, 0)], back=OCHRE, wear=.45, rim=BLACK),
        "quay": cell(700, 130, [("CANNERY QUAY", ROCK, 82, WHITE, .5, 6)], back=BLACK, wear=.4, rim=WHITE),
        "case": cell(300, 170, [("MERROW", ROCK, 60, BLACK, .3, 2), ("KEEP DRY", GILL, 48, BLACK, .72, 2)], wear=.6),
        "draught": cell(110, 520, [("14", GILL, 70, WHITE, .08, 0), ("13", GILL, 70, WHITE, .25, 0), ("12", GILL, 70, WHITE, .42, 0), ("11", GILL, 70, WHITE, .59, 0), ("10", GILL, 70, WHITE, .76, 0), ("9", GILL, 70, WHITE, .92, 0)], wear=.6),
    })
