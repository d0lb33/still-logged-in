"""Draws art/city_market.png (nets, notices) and art/city_mole.png (enamel signs, plaque, chart). Run: python3 city/blocks/_mole_art.py
Rows below are (name, x0, y0, x1, y1) in pixels of a 1024 sheet; market.py and mole.py lay them with PLACES."""
from pathlib import Path
import math
import random

HERE = Path(__file__).resolve().parents[2] / "art"
W = 1024
PLACES = dict(
    market=dict(net=(0, 0, 1024, 512), auction=(8, 528, 348, 768), tides=(360, 528, 600, 856), quay=(612, 528, 1012, 768), ice=(8, 784, 348, 1000), scale=(612, 784, 812, 984)),
    mole=dict(danger=(8, 8, 408, 308), swim=(424, 8, 724, 208), plaque=(8, 324, 408, 624), scope=(424, 224, 724, 424), teas=(8, 640, 1016, 840), chart=(424, 440, 1016, 628), steps=(740, 8, 1016, 208), fog=(740, 224, 1016, 424)))


def uv(sheet, name, m=2):
    x0, y0, x1, y1 = PLACES[sheet][name]
    return (x0 + m) / W, 1 - (y1 - m) / W, (x1 - m) / W, 1 - (y0 + m) / W


def main():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import numpy as np
    K = 2
    fonts = "/System/Library/Fonts/Supplemental/"
    F = lambda n, s: ImageFont.truetype(fonts + dict(bold="Futura.ttc", serif="Georgia Bold.ttf", type="Courier New Bold.ttf", cond="DIN Condensed Bold.ttf")[n], int(s * K), **({"index": 2} if n == "bold" else {}))

    def fit(d, box, text, font, fill, size, spacing=1.12):
        x0, y0, x1, y1 = [q * K for q in box]
        rows = text.split("/")
        while size > 5:
            f = F(font, size)
            if max(d.textlength(t, f) for t in rows) < (x1 - x0) * 0.9 and len(rows) * size * K * spacing < (y1 - y0) * 0.92:
                break
            size -= 1
        h = size * K * spacing; y = (y0 + y1) / 2 - h * len(rows) / 2
        for t in rows:
            d.text(((x0 + x1) / 2, y + h / 2), t, font=f, fill=fill, anchor="mm"); y += h

    def plate(d, box, ground, edge, inset=8, r=14):
        x0, y0, x1, y1 = [q * K for q in box]
        d.rectangle((x0, y0, x1, y1), fill=ground)
        d.rounded_rectangle((x0 + inset * K, y0 + inset * K, x1 - inset * K, y1 - inset * K), r * K, outline=edge, width=3 * K)

    def age(im, box, seed, chips=26, rust=(74, 34, 16)):
        """Enamel comes away at the edges and round the screws, and rust runs down from there."""
        r = random.Random(seed); x0, y0, x1, y1 = [q * K for q in box]
        o = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
        spots = [(x, y) for x in (x0 + 18 * K, x1 - 18 * K) for y in (y0 + 18 * K, y1 - 18 * K)]
        for i in range(chips):
            if i < 4:
                x, y = spots[i]
            else:
                x, y = (r.uniform(x0, x1), r.choice((y0, y1))) if r.random() < 0.6 else (r.choice((x0, x1)), r.uniform(y0, y1))
            q = r.uniform(3, 11) * K
            p = [(x + q * r.uniform(0.5, 1.1) * math.cos(a), y + q * r.uniform(0.5, 1.1) * math.sin(a)) for a in np.linspace(0, 6.28, 11)[:-1]]
            d.polygon(p, fill=(*rust, 255))
            for _ in range(3):
                a = x + r.uniform(-q, q) * 0.7; d.line((a, y, a + r.uniform(-3, 3), min(y1, y + r.uniform(20, 90) * K)), fill=(*rust, r.randint(30, 90)), width=r.randint(1, 3) * K)
        o = o.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(0.8)); im.alpha_composite(o, (x0, y0))

    def grain(im, amount=9, seed=1):
        a = np.asarray(im).astype(np.float32); g = np.random.default_rng(seed)
        n = np.asarray(Image.fromarray((g.random((W // 8, W // 8)) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC)).astype(np.float32) / 255 - 0.5
        a[..., :3] *= 1 + n[..., None] * 0.16; a[..., :3] += g.normal(0, amount, a.shape[:2])[..., None]
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))

    # ---- the fish quay
    im = Image.new("RGBA", (W * K, W * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = PLACES["market"]; r = random.Random(4)
    im.paste((22, 62, 54, 0), (0, 0, W * K, 512 * K))
    nx, ny = 46, 26; sx, sy = W * K / nx, 512 * K / ny
    pt = {}
    for j in range(ny + 2):
        for i in range(-1, nx + 2):
            pt[i, j] = ((i + 0.5 * (j % 2)) * sx + r.uniform(-2.5, 2.5), j * sy + r.uniform(-3, 3))
    for j in range(ny + 1):
        for i in range(-1, nx + 1):
            for k in ((i, i + 1) if j % 2 else (i - 1, i)):
                if (k, j + 1) not in pt or r.random() < 0.012:
                    continue
                c = r.uniform(0.7, 1.25); d.line((*pt[i, j], *pt[k, j + 1]), fill=(int(30 * c), int(88 * c), int(74 * c), 255), width=9)
            x, y = pt[i, j]; d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(40, 104, 88, 255))
    d.line((0, 10, W * K, 10), fill=(150, 120, 74, 255), width=20); d.line((0, 512 * K - 12, W * K, 512 * K - 12), fill=(150, 120, 74, 255), width=14)
    plate(d, P["auction"], (26, 52, 40, 255), (206, 190, 150, 255)); fit(d, P["auction"], "AUCTION/5 A.M. DAILY/SUNDAYS EXCEPTED/NO DOGS", "bold", (214, 200, 162, 255), 46); age(im, P["auction"], 1)
    x0, y0, x1, y1 = P["tides"]; d.rectangle([q * K for q in P["tides"]], fill=(206, 198, 176, 255)); fit(d, (x0, y0, x1, y0 + 48), "TIDE TABLE", "serif", (30, 34, 44, 255), 28)
    for i in range(17):
        y = (y0 + 62 + i * 15) * K; h = 1 + (i * 53 + 7) % 720
        d.text(((x0 + 20) * K, y), f"{i + 1:2d}   {(h // 60) % 12 + 1:2d}.{h % 60:02d}   {1.9 + 0.9 * math.sin(i * 0.42):.1f}   {(h // 60 + 6) % 12 + 1:2d}.{(h + 13) % 60:02d}", font=F("type", 13), fill=(40, 42, 50, 255))
    plate(d, P["quay"], (222, 214, 190, 255), (150, 24, 18, 255)); fit(d, P["quay"], "HARBOUR OFFICE/WET ROPES PULL/STAND CLEAR/OF MOORING LINES", "bold", (140, 22, 18, 255), 46); age(im, P["quay"], 2)
    plate(d, P["ice"], (228, 230, 226, 255), (22, 56, 110, 255)); fit(d, P["ice"], "ICE/BY THE BOX/BY THE TON", "bold", (20, 50, 104, 255), 62); age(im, P["ice"], 3)
    x0, y0, x1, y1 = [q * K for q in P["scale"]]; cx, cy, q = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
    d.rectangle((x0, y0, x1, y1), fill=(226, 222, 206, 255))
    for i in range(100):
        a = -math.pi / 2 + i * 2 * math.pi / 100; b = 0.80 if i % 10 == 0 else 0.87
        d.line((cx + q * 0.94 * math.cos(a), cy + q * 0.94 * math.sin(a), cx + q * b * math.cos(a), cy + q * b * math.sin(a)), fill=(30, 30, 30, 255), width=5 if i % 10 == 0 else 2)
        if i % 10 == 0:
            d.text((cx + q * 0.66 * math.cos(a), cy + q * 0.66 * math.sin(a)), str(i), font=F("bold", 17), fill=(30, 30, 30, 255), anchor="mm")
    d.line((cx, cy + q * 0.16, cx, cy - q * 0.76), fill=(150, 20, 16, 255), width=8); d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(40, 40, 40, 255))
    alpha = im.getchannel("A"); im = grain(im, 4); im.putalpha(alpha)
    im = im.resize((W, W), Image.LANCZOS); im.save(HERE / "city_market.png")

    # ---- the mole
    im = Image.new("RGBA", (W * K, W * K), (90, 88, 82, 255)); d = ImageDraw.Draw(im); P = PLACES["mole"]
    plate(d, P["danger"], (224, 216, 194, 255), (158, 22, 16, 255)); fit(d, P["danger"], "DANGER/IN HEAVY SEAS/KEEP OFF THE MOLE", "bold", (150, 20, 16, 255), 60); age(im, P["danger"], 5)
    plate(d, P["swim"], (22, 48, 92, 255), (222, 216, 196, 255)); fit(d, P["swim"], "NO SWIMMING/FROM THE STEPS", "bold", (226, 220, 200, 255), 44); age(im, P["swim"], 6, 18)
    plate(d, P["scope"], (30, 58, 44, 255), (206, 184, 120, 255)); fit(d, P["scope"], "TELESCOPE/25 CENTS/THE VIEW IS EXTRA", "bold", (214, 194, 134, 255), 36); age(im, P["scope"], 7, 14)
    plate(d, P["steps"], (222, 214, 192, 255), (24, 40, 70, 255)); fit(d, P["steps"], "STEPS CLOSED/AT NIGHT", "bold", (24, 40, 74, 255), 40); age(im, P["steps"], 8, 16)
    plate(d, P["fog"], (200, 172, 60, 255), (24, 24, 24, 255)); fit(d, P["fog"], "FOG BELL/RINGS/WITHOUT WARNING", "bold", (24, 24, 24, 255), 40); age(im, P["fog"], 9, 16)
    x0, y0, x1, y1 = [q * K for q in P["plaque"]]; d.rectangle((x0, y0, x1, y1), fill=(48, 60, 44, 255)); d.rectangle((x0 + 16, y0 + 16, x1 - 16, y1 - 16), outline=(132, 112, 62, 255), width=6)
    fit(d, P["plaque"], "THE MOLE/BEGUN 1871 FINISHED 1887/BUILT OF STONE FROM/SIGNAL HILL/BY MEN WHO COULD NOT SWIM", "serif", (156, 134, 78, 255), 40)
    plate(d, P["teas"], (30, 70, 72, 255), (224, 214, 184, 255)); fit(d, P["teas"], "TEAS  ICES  BUCKETS  REGRETS", "bold", (232, 222, 192, 255), 70); age(im, P["teas"], 10, 40)
    x0, y0, x1, y1 = [q * K for q in P["chart"]]; d.rectangle((x0, y0, x1, y1), fill=(190, 196, 180, 255)); r = random.Random(9)
    for k in range(7):
        pts = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * (0.16 + 0.12 * k + 0.05 * math.sin(t * 5 + k) + 0.10 * t)) for t in np.linspace(0, 1, 40)]
        d.line(pts, fill=(70, 100, 120, 255), width=3)
    for _ in range(80):
        d.text((r.uniform(x0 + 20, x1 - 40), r.uniform(y0 + 60, y1 - 30)), str(r.randint(2, 19)), font=F("serif", 9), fill=(60, 70, 84, 255))
    fit(d, (424, 440, 1016, 480), "THE HARBOUR AND ITS APPROACHES", "serif", (40, 44, 54, 255), 22)
    im = grain(im, 4, 3).resize((W, W), Image.LANCZOS); im.save(HERE / "city_mole.png")


if __name__ == "__main__":
    main()
