"""Pictures for the far west: signs and lit faces (art/city_depot.png), and everything cut out: wire mesh, lettering, weeds (art/city_gasworks.png).
  python3 city/blocks/_west_art.py
Blocks import only the places: UV[name] = (sheet, u0, v0, u1, v1, wide / high)."""
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIZE = 2048
#        name            w     h      in pixels, laid on shelves in this order
SOLID = [("price", 420, 800), ("pump", 260, 440), ("vend", 260, 440), ("noadmit", 330, 230), ("danger", 330, 230), ("deep", 330, 230), ("hours", 330, 200), ("ice", 260, 200), ("visitors", 330, 200),
         ("fascia", 1400, 100), ("kiosk", 1400, 104), ("freight", 1400, 170), ("gasco", 1400, 150), ("headroom", 1400, 130),
         ("weigh", 560, 170), ("dockest", 700, 250), ("tires", 700, 170), ("gauge", 90, 640), ("board", 560, 360), ("clock", 256, 256),
         ("n1", 120, 120), ("n2", 120, 120), ("n3", 120, 120), ("n4", 120, 120), ("n5", 120, 120), ("n6", 120, 120), ("n7", 120, 120), ("n8", 120, 120), ("n9", 120, 120),
         ("tube", 60, 60), ("sodium", 60, 60), ("red", 60, 60), ("green", 60, 60), ("amber", 60, 60), ("dim", 60, 60), ("warm", 60, 60), ("rust", 60, 60), ("face", 60, 60)]
CUT = [("mesh", 1024, 820), ("barb", 1024, 60), ("kitti", 900, 150), ("orla", 700, 150), ("moyne", 820, 150), ("code1", 420, 110), ("code2", 420, 110), ("code3", 420, 110), ("co", 1200, 130),
       ("road1", 760, 90), ("weed0", 256, 256), ("weed1", 256, 256), ("weed2", 256, 256), ("weed3", 256, 256), ("hz", 900, 60), ("keep", 900, 110), ("ton", 420, 110), ("star", 220, 220)]


def shelves(items, pad=8):
    """Tallest first, each where it sits lowest."""
    sky, out = [0] * (SIZE // 4), {}
    for n, w, h in sorted(items, key=lambda q: (-q[2], -q[1], q[0])):
        k = (w + pad + 3) // 4
        y, i = min((max(sky[i:i + k]), i) for i in range(len(sky) - k + 1))
        assert y + h + pad <= SIZE, "sheet full at " + n
        sky[i:i + k] = [y + h + pad] * k
        out[n] = (i * 4 + 2, y + 2, w, h)
    return out


PLACE = dict(solid=shelves(SOLID), cut=shelves(CUT))
UV = {n: (s, (x + .5) / SIZE, 1 - (y + h - .5) / SIZE, (x + w - .5) / SIZE, 1 - (y + .5) / SIZE, w / h) for s, q in PLACE.items() for n, (x, y, w, h) in q.items()}


def main():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    from scipy.ndimage import gaussian_filter
    rng = np.random.default_rng(41)

    def font(name, size, index=0):
        for p in ("/System/Library/Fonts/Supplemental/" + name, "/System/Library/Fonts/" + name):
            if Path(p).exists():
                return ImageFont.truetype(p, size, index=index)
        raise SystemExit("no font " + name)
    FUT, DIN, DINC, GILL, ROCK = "Futura.ttc", "DIN Alternate Bold.ttf", "DIN Condensed Bold.ttf", "GillSans.ttc", "Rockwell.ttc"

    def words(d, box, text, f, fill, size, track=0, stretch=False):
        """Text in the middle of a box, made smaller until it fits."""
        x0, y0, x1, y1 = box
        name, idx = f if isinstance(f, tuple) else (f, 0)
        while True:
            t = font(name, size, idx)
            w = sum(d.textlength(c, font=t) + track for c in text) - track
            if w <= x1 - x0 or size < 8:
                break
            size -= 2
        a, b = t.getbbox("H")[1], t.getbbox("H")[3]
        x, y = (x0 + x1 - w) / 2, (y0 + y1 - (b - a)) / 2 - a
        for c in text:
            d.text((x, y), c, font=t, fill=fill); x += d.textlength(c, font=t) + track

    def cloud(h, w, s, n=4):
        a = sum(gaussian_filter(rng.normal(size=(h, w)), max(.6, s / 2 ** k)) / max(1e-6, gaussian_filter(rng.normal(size=(h, w)), max(.6, s / 2 ** k)).std()) * .6 ** k for k in range(n))
        return a / a.std()

    def age(im, much=1.0):
        """Weather: rust that creeps in from the edge, chips, rain streaks, soot."""
        a = np.asarray(im.convert("RGB")).astype(np.float32) / 255
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)).astype(np.float32)
        c = cloud(h, w, 14)
        r = np.clip((c * 5 + 6 * much - e) / 3, 0, 1) + np.clip((c - (2.75 - .35 * much)) * 5, 0, 1)
        r = np.clip(r, 0, 1)
        run = r.copy(); acc = r.copy()
        for k in range(1, min(90, h)):
            acc = np.roll(acc, 1, 0) * .965; acc[0] = 0; run = np.maximum(run, acc * .7)
        run = gaussian_filter(run, (2, .8))[..., None] * .55 * much
        rust = np.array([.30, .15, .08]) * (1 + .25 * cloud(h, w, 5)[..., None])
        a = a * (1 - run) + np.array([.24, .12, .06]) * run
        a = a * (1 - r[..., None]) + rust * r[..., None]
        s = gaussian_filter(rng.normal(size=(h, w)), (min(40, h / 3), 1.6)); s /= s.std()
        a *= (1 - .10 * much * np.clip(s, 0, 2))[..., None] * (1 + .05 * cloud(h, w, 40))[..., None]
        return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

    sheet = Image.new("RGB", (SIZE, SIZE), (20, 20, 20))

    def put(name, im):
        x, y, w, h = PLACE["solid"][name]
        assert im.size == (w, h), name
        sheet.paste(im, (x, y))

    def blank(name, c):
        _, _, w, h = PLACE["solid"][name]
        im = Image.new("RGB", (w, h), c)
        return im, ImageDraw.Draw(im), w, h

    def pelican(d, cx, cy, s, body, bill, eye):
        """A sitting pelican from a few strokes."""
        P = lambda *q: [(cx + a * s, cy + b * s) for a, b in q]
        d.polygon(P((-.95, .28), (-.55, -.08), (-.1, -.12), (.18, -.55), (.12, -.82), (.30, -.98), (.50, -.90), (.52, -.62), (.40, -.30), (.42, .10), (.15, .48), (-.40, .55), (-.75, .42)), fill=body)
        d.polygon(P((.48, -.88), (1.22, -.52), (1.12, -.40), (.80, -.28), (.56, -.44), (.48, -.62)), fill=bill)
        d.ellipse((cx + .33 * s, cy - .86 * s, cx + .41 * s, cy - .78 * s), fill=eye)
        d.line(P((-.70, .20), (-.20, .16), (.10, .02)), fill=eye, width=max(2, int(s * .04)))
        for x in (-.18, .02):
            d.line(P((x, .5), (x, .78), (x + .14, .80)), fill=bill, width=max(2, int(s * .05)))

    # --- the gas station
    im, d, w, h = blank("price", (206, 198, 174))
    d.rectangle((0, 0, w, 250), fill=(20, 64, 74)); pelican(d, w * .44, 118, 104, (214, 206, 182), (214, 122, 34), (20, 64, 74))
    d.rectangle((0, 250, w, 326), fill=(176, 84, 24)); words(d, (20, 254, w - 20, 324), "PELICAN", (FUT, 2), (222, 214, 190), 74, 5)
    for i, (n, a) in enumerate((("REGULAR", "1.19"), ("SUPER", "1.34"), ("DIESEL", "1.09"))):
        y = 340 + i * 150
        d.text((26, y + 2), n, font=font(DIN, 34), fill=(60, 56, 50))
        t = font(DINC, 128); d.rectangle((22, y + 40, w - 22, y + 138), fill=(30, 28, 27))
        d.text((60, y + 40), a, font=t, fill=(214, 200, 164)); d.text((w - 120, y + 42), "9", font=font(DINC, 62), fill=(214, 200, 164)); d.line((w - 124, y + 98, w - 88, y + 98), fill=(214, 200, 164), width=3)
    put("price", age(im, .25))
    im, d, w, h = blank("fascia", (20, 64, 74))
    d.rectangle((0, h - 22, w, h), fill=(176, 84, 24)); d.rectangle((0, h - 30, w, h - 24), fill=(206, 198, 174))
    for q in (.20, .72):
        words(d, (w * q - 40, 4, w * q + 330, h - 32), "PELICAN", (FUT, 2), (214, 206, 182), 62, 8); pelican(d, w * q - 76, 38, 34, (214, 206, 182), (214, 122, 34), (20, 64, 74))
    put("fascia", age(im, .3))
    im, d, w, h = blank("kiosk", (200, 190, 166))
    d.rectangle((0, h - 14, w, h), fill=(176, 84, 24)); words(d, (30, 4, w - 30, h - 16), "COFFEE   ICE   OIL   MAPS   SAD FLOWERS", (FUT, 2), (24, 60, 68), 58, 3)
    put("kiosk", age(im, .4))
    im, d, w, h = blank("pump", (196, 188, 166))
    d.rectangle((0, 0, w, 66), fill=(20, 64, 74)); words(d, (14, 4, w - 14, 62), "PELICAN", (FUT, 2), (210, 202, 180), 40, 3)
    d.rectangle((22, 82, w - 22, 250), fill=(16, 16, 17))
    for i, (n, v) in enumerate((("SALE $", "07.31"), ("GALLONS", "6.143"), ("PRICE", "1.19"))):
        y = 90 + i * 53
        d.text((32, y + 14), n, font=font(DIN, 17), fill=(170, 160, 130))
        for k, c in enumerate(v):
            d.rectangle((118 + k * 23, y, 138 + k * 23, y + 42), fill=(206, 198, 172)); d.text((121 + k * 23, y - 1), c, font=font(DINC, 44), fill=(24, 22, 20))
    d.rectangle((22, 266, w - 22, 330), fill=(176, 84, 24)); words(d, (30, 268, w - 30, 328), "REGULAR", (FUT, 2), (222, 214, 190), 40, 2)
    d.text((26, 344), "PAY INSIDE AFTER 10 PM", font=font(DIN, 18), fill=(50, 46, 42)); d.text((26, 368), "DO NOT DRIVE OFF WITH", font=font(DIN, 18), fill=(50, 46, 42)); d.text((26, 392), "THE HOSE.  AGAIN.", font=font(DIN, 18), fill=(150, 40, 26))
    put("pump", age(im, .5))
    im, d, w, h = blank("hours", (24, 24, 26))
    words(d, (12, 8, w - 12, 96), "OPEN", (FUT, 2), (236, 70, 40), 96, 8); words(d, (12, 104, w - 12, 184), "ALL NIGHT", (FUT, 2), (60, 170, 190), 60, 3)
    put("hours", im)
    im, d, w, h = blank("ice", (150, 176, 186))
    words(d, (10, 10, w - 10, 140), "ICE", (FUT, 2), (24, 60, 96), 130, 6); d.rectangle((0, 146, w, h), fill=(24, 60, 96)); words(d, (8, 150, w - 8, h - 4), "BLOCK & BAG", DIN, (190, 200, 204), 34)
    for k in range(9):
        d.polygon([(k * 30, 0), (k * 30 + 28, 0), (k * 30 + 14, int(12 + 16 * rng.random()))], fill=(212, 222, 226))
    put("ice", age(im, .4))
    im, d, w, h = blank("vend", (120, 20, 18))
    words(d, (10, 12, w - 10, 92), "COLD POP", (ROCK, 2), (222, 206, 170), 60)
    for i in range(6):
        c = [(206, 120, 30), (40, 110, 70), (190, 180, 150), (140, 30, 60), (40, 80, 130), (200, 170, 50)][i]
        y = 112 + i * 42; d.rectangle((30, y, w - 84, y + 34), fill=c); words(d, (34, y, w - 88, y + 34), ["ORANGE", "LIME", "CREAM", "CHERRY", "PLUM", "GINGER"][i], DIN, (24, 22, 20) if i in (2, 5) else (226, 214, 184), 24); d.rectangle((w - 70, y + 6, w - 40, y + 28), fill=(196, 190, 170))
    d.rectangle((30, 376, w - 84, 424), fill=(18, 16, 16)); d.text((w - 74, 380), "25¢", font=font(DIN, 26), fill=(222, 206, 170))
    put("vend", age(im, .2))
    # --- the depot
    im, d, w, h = blank("freight", (30, 54, 46))
    d.rectangle((10, 10, w - 10, h - 10), outline=(186, 176, 146), width=5); words(d, (40, 20, w - 40, 112), "SALT & TIDEWAY  FREIGHT", (FUT, 2), (200, 190, 160), 90, 8); words(d, (60, 112, w - 60, 156), "GOODS IN  .  GOODS OUT  .  GOODS LEFT IN THE RAIN", GILL, (186, 176, 146), 34, 2)
    put("freight", age(im, 1.1))
    im, d, w, h = blank("tires", (196, 160, 60))
    words(d, (20, 8, w - 20, 108), "TIRES  BRAKES", (FUT, 2), (30, 26, 24), 92, 3); words(d, (20, 112, w - 20, 160), "IF IT SQUEALS, STOP HERE", DIN, (120, 30, 22), 42)
    put("tires", age(im, 1.0))
    im, d, w, h = blank("headroom", (190, 186, 172))
    for k in range(-2, 40):
        x = k * 70
        if x < 330 or x > w - 400:
            d.polygon([(x, h), (x + 35, h), (x + 35 + h * .6, 0), (x + h * .6, 0)], fill=(24, 22, 22))
    for a, b in ((-400, 0), (330, w - 330)):
        pass
    d.rectangle((340, 0, w - 340, h), fill=(196, 192, 178)); words(d, (356, 8, w - 356, h - 8), "LOW BRIDGE  16'-6\"", DIN, (150, 26, 20), 96, 3)
    put("headroom", age(im, .9))
    im, d, w, h = blank("dockest", (150, 30, 24))
    d.rectangle((8, 8, w - 8, h - 8), outline=(214, 206, 186), width=6); words(d, (30, 18, w - 30, 100), "RAILWAY DOCK", (FUT, 2), (218, 210, 190), 74, 4); words(d, (30, 104, w - 30, 170), "NO THROUGH ROAD", DIN, (218, 210, 190), 62, 3); words(d, (30, 176, w - 30, 236), "PASSES SHOWN AT ALL TIMES", GILL, (218, 210, 190), 36, 2)
    put("dockest", age(im, .9))
    im, d, w, h = blank("weigh", (188, 184, 168))
    d.rectangle((6, 6, w - 6, h - 6), outline=(30, 30, 34), width=4); words(d, (20, 12, w - 20, 98), "WEIGHBRIDGE", (FUT, 2), (30, 30, 34), 72, 3); words(d, (20, 102, w - 20, 158), "STOP.  DRIVER STAYS ABOARD.", DIN, (150, 30, 24), 38)
    put("weigh", age(im, .8))
    for i in range(9):
        im, d, w, h = blank(f"n{i + 1}", (184, 140, 44) if i % 2 else (190, 184, 164)); words(d, (8, 8, w - 8, h - 8), str(i + 1), (FUT, 2), (24, 22, 22), 104); put(f"n{i + 1}", age(im, .8))
    im, d, w, h = blank("board", (30, 34, 34))                 # what stands on the bays tonight
    d.text((20, 12), "BAY   LOAD", font=font(DIN, 34), fill=(200, 194, 176)); d.text((330, 12), "FOR", font=font(DIN, 34), fill=(200, 194, 176))
    for i, (a, b) in enumerate((("1  ICE", "FISH QUAY"), ("2  FOLDING CHAIRS", "FERRY"), ("4  ONE PIANO", "NOT SAYING"), ("5  LAMP GLASS", "THE MOLE"), ("7  TURNIPS", "MARKET"), ("9  LOST", "SEE BAY 4"))):
        d.text((26, 62 + i * 47), a, font=font("Chalkboard.ttc", 30), fill=(196, 196, 188)); d.text((330, 62 + i * 47), b, font=font("Chalkboard.ttc", 30), fill=(196, 196, 188))
    put("board", age(im, .1))
    # --- the gasworks
    im, d, w, h = blank("gasco", (32, 34, 44))
    d.rectangle((9, 9, w - 9, h - 9), outline=(196, 168, 96), width=4); words(d, (40, 14, w - 40, h - 14), "HARBOUR GAS LIGHT & COKE COMPANY", ("Bodoni 72.ttc", 1), (206, 180, 110), 84, 4)
    put("gasco", age(im, .7))
    im, d, w, h = blank("danger", (190, 184, 166)); d.rectangle((0, 0, w, 82), fill=(150, 26, 20)); words(d, (10, 4, w - 10, 78), "DANGER", (FUT, 2), (220, 212, 192), 70, 2)
    words(d, (12, 90, w - 12, 150), "GAS UNDER PRESSURE", DIN, (28, 26, 26), 40); words(d, (12, 156, w - 12, 216), "NO NAKED LIGHTS", DIN, (28, 26, 26), 44); put("danger", age(im, 1.0))
    im, d, w, h = blank("noadmit", (24, 56, 88)); d.rectangle((7, 7, w - 7, h - 7), outline=(206, 200, 182), width=4)
    for i, t in enumerate(("NO ADMITTANCE", "EXCEPT ON", "COMPANY BUSINESS")):
        words(d, (18, 16 + i * 66, w - 18, 82 + i * 66), t, DIN, (208, 202, 184), 46)
    put("noadmit", age(im, .9))
    im, d, w, h = blank("deep", (190, 154, 44)); d.rectangle((7, 7, w - 7, h - 7), outline=(26, 24, 24), width=5)
    for i, t in enumerate(("DEEP WATER", "STEEP SIDES", "NO SWIMMING")):
        words(d, (20, 16 + i * 66, w - 20, 82 + i * 66), t, DIN, (26, 24, 24), 48)
    put("deep", age(im, .9))
    im, d, w, h = blank("visitors", (188, 184, 168)); words(d, (10, 10, w - 10, 70), "ALL VISITORS", DIN, (30, 30, 34), 46); words(d, (10, 70, w - 10, 130), "REPORT TO THE", DIN, (30, 30, 34), 42); words(d, (10, 130, w - 10, 190), "WEIGHBRIDGE", DIN, (150, 30, 24), 46); put("visitors", age(im, .8))
    im, d, w, h = blank("gauge", (190, 186, 172))
    for k in range(41):
        y = h - 12 - k * 15.4; d.line((0, y, 40 if k % 5 == 0 else 22, y), fill=(20, 20, 20), width=4 if k % 5 == 0 else 2)
        if k % 5 == 0:
            d.text((44, y - 18), str(k), font=font(DINC, 38), fill=(20, 20, 20))
    put("gauge", age(im, .8))
    im, d, w, h = blank("clock", (206, 200, 180)); d.rectangle((0, 0, w, h), fill=(24, 24, 24)); d.ellipse((6, 6, w - 6, h - 6), fill=(214, 206, 184), outline=(30, 28, 28), width=8)
    for k in range(12):
        a = k * math.pi / 6; d.line([(w / 2 + math.sin(a) * q, h / 2 - math.cos(a) * q) for q in (92, 110)], fill=(24, 22, 22), width=8 if k % 3 == 0 else 4)
    for a, l, t in ((math.radians(337), 62, 9), (math.radians(48), 92, 6)):
        d.line([(w / 2 - math.sin(a) * 14, h / 2 + math.cos(a) * 14), (w / 2 + math.sin(a) * l, h / 2 - math.cos(a) * l)], fill=(24, 22, 22), width=t)
    put("clock", im)
    for n, c in dict(tube=(232, 246, 255), sodium=(255, 188, 100), red=(255, 26, 14), green=(20, 220, 90), amber=(255, 130, 20), dim=(84, 92, 96), warm=(255, 206, 140), rust=(84, 44, 26), face=(120, 122, 110)).items():
        put(n, blank(n, c)[0])
    sheet.save(ROOT / "art/city_depot.png")

    # ------------------------------------------------ cut out
    cut = np.zeros((SIZE, SIZE, 4), np.uint8); cut[..., :3] = 60

    def lay(name, rgb, a):
        x, y, w, h = PLACE["cut"][name]; cut[y:y + h, x:x + w, :3] = np.clip(rgb, 0, 255); cut[y:y + h, x:x + w, 3] = np.clip(a, 0, 1) * 255
    x, y, w, h = PLACE["cut"]["mesh"]                          # 2.5 by 2.0 m of wire, 78 mm diamonds
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    p = w / 32.0
    m = np.zeros((h, w)); lit = np.zeros((h, w))
    for s in (1, -1):
        q = (xx + s * yy + 2.0 * np.sin(yy / 90)) / p; dd = np.abs(q - np.round(q)) * p / math.sqrt(2)
        k = np.clip(2.5 - dd, 0, 1); m = np.maximum(m, k); lit = np.maximum(lit, k * (1 - dd / 4))
    tint = (0.75 + .25 * cloud(h, w, 30) * .5)[..., None] * np.array([128, 132, 130]) * (.6 + .4 * lit[..., None])
    ru = np.clip(cloud(h, w, 22) - .9, 0, 1)[..., None]; lay("mesh", tint * (1 - ru) + np.array([92, 50, 30]) * ru, m)
    x, y, w, h = PLACE["cut"]["barb"]; im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    pts = [(i, 30 + 3 * math.sin(i / 9)) for i in range(0, w, 3)]; d.line(pts, fill=255, width=4); d.line([(a, 60 - b) for a, b in pts], fill=255, width=4)
    for i in range(24, w, 48):
        d.line([(i - 13, 14), (i + 13, 46)], fill=255, width=4); d.line([(i + 13, 14), (i - 13, 46)], fill=255, width=4)
    lay("barb", np.ones((h, w, 1)) * np.array([104, 102, 96]), np.asarray(im) / 255.)

    def paintwork(name, texts, colour, f=(FUT, 2), size=120, track=6, worn=.55):
        """Letters painted on iron or brick, half gone."""
        x, y, w, h = PLACE["cut"][name]; im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
        for t, box in texts:
            words(d, box, t, f, 255, size, track)
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(.7))) / 255.
        c = cloud(h, w, 10, 5); a = a * np.clip((2.1 - worn - c) * 3, 0, 1)
        lay(name, np.array(colour) * (1 + .07 * cloud(h, w, 18))[..., None], a)
    paintwork("kitti", [("KITTIWAKE LINE", (10, 8, 890, 142))], (196, 190, 172))
    paintwork("orla", [("ORLA SOUND", (10, 8, 690, 142))], (200, 176, 120), (ROCK, 2))
    paintwork("moyne", [("MOYNE & WICK", (10, 8, 810, 142))], (186, 188, 184), (GILL, 1))
    for i, (a, b) in enumerate((("KTWU 417 203 8", "22G1"), ("ORSU 90 146 5", "42G1"), ("MWCU 338 012 2", "22G1"))):
        paintwork(f"code{i + 1}", [(a, (8, 4, 412, 56)), (b, (220, 56, 412, 106))], (196, 192, 178), DIN, 48, 1, .3)
    paintwork("co", [("SALT & TIDEWAY  FREIGHT", (10, 6, 1190, 124))], (170, 158, 128), worn=.9)
    paintwork("road1", [("S & T  20817", (10, 6, 750, 84))], (186, 178, 156), DIN, 80, 3, .5)
    paintwork("keep", [("KEEP CLEAR", (10, 6, 890, 104))], (190, 152, 48), DIN, 110, 14, .6)
    paintwork("ton", [("LOAD 40 TONS", (8, 4, 412, 56)), ("LT WT 41200", (8, 56, 412, 106))], (178, 172, 152), DIN, 46, 1, .4)
    x, y, w, h = PLACE["cut"]["hz"]; im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for k in range(-2, 20):
        d.polygon([(k * 52, h), (k * 52 + 26, h), (k * 52 + 62, 0), (k * 52 + 36, 0)], fill=255)
    c = cloud(h, w, 10, 5); lay("hz", np.ones((h, w, 1)) * np.array([184, 140, 40]), np.asarray(im) / 255. * np.clip((1.6 - c) * 3, 0, 1))
    x, y, w, h = PLACE["cut"]["star"]; im = Image.new("RGB", (w, h), (170, 160, 130)); d = ImageDraw.Draw(im); pelican(d, w * .44, h * .55, w * .42, (190, 182, 160), (190, 100, 30), (40, 40, 40))
    k = Image.new("RGB", (w, h), (1, 2, 3)); d = ImageDraw.Draw(k); pelican(d, w * .44, h * .55, w * .42, (190, 182, 160), (190, 100, 30), (40, 40, 40)); lay("star", np.asarray(k), (np.asarray(k).sum(2) > 10) * 1.)
    for i in range(4):                                         # dead grass, dock, thistle, bramble
        x, y, w, h = PLACE["cut"][f"weed{i}"]; im = Image.new("RGBA", (w * 2, h * 2), (52, 50, 30, 0)); d = ImageDraw.Draw(im)
        for _ in range([70, 34, 26, 40][i]):
            a, l = rng.normal(0, [.32, .5, .28, .75][i]), rng.uniform(.4, .97) * h * 2 * [1, .8, 1, .7][i]; x0 = w + rng.normal(0, w * .28)
            pts = [(x0 + math.sin(a * t) * l * t * .9, h * 2 - l * t * (1 - .25 * abs(a) * t)) for t in np.linspace(0, 1, 9)]
            g = rng.uniform(.6, 1.2); col = tuple(int(v * g) for v in [(96, 88, 50), (58, 66, 30), (74, 70, 48), (44, 50, 28)][i]) + (255,)
            d.line(pts, fill=col, width=int(rng.integers(4, 8)))
            if i:
                for q in pts[2:]:
                    r = rng.uniform(8, 22); b = rng.uniform(-1, 1); d.polygon([q, (q[0] + r * b * 2, q[1] - r), (q[0] + r * b * 3, q[1] + r * .3), (q[0] + r * b, q[1] + r * .5)], fill=col)
        q = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32); lay(f"weed{i}", q[..., :3], q[..., 3] / 255)
    Image.fromarray(cut, "RGBA").save(ROOT / "art/city_gasworks.png")


if __name__ == "__main__":
    main()
