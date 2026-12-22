"""Pictures for the bus station and Harbor TV. Drawn with:  python3 city/blocks/_civic_art.py
Writes art/city_station.png and art/city_tv.png. The blocks read the cells below: x, y, w, h in pixels from the top left of a 2048 sheet."""
from pathlib import Path

N = 2048
STATION = dict(
    board=(0, 0, 1400, 600), dial=(1408, 0, 600, 600),
    map=(0, 608, 620, 460), times0=(628, 608, 300, 420), times1=(936, 608, 300, 420), times2=(1244, 608, 300, 420),
    drinks=(1552, 608, 240, 480), sweets=(1800, 608, 240, 480),
    tickets=(0, 1100, 620, 120), luggage=(628, 1100, 620, 120), phones=(1256, 1100, 620, 120),
    lastbus=(0, 1230, 620, 120), noentry=(628, 1230, 300, 160), busesonly=(936, 1230, 620, 160), wayout=(1564, 1230, 380, 120),
    parcels=(0, 1360, 620, 130), transit=(0, 1500, 900, 150), enquiries=(910, 1400, 460, 110), closed=(1380, 1400, 280, 110), garage=(910, 1520, 900, 130),
    taxi=(1670, 1360, 280, 150), lockers=(0, 1660, 384, 384), poster0=(400, 1660, 256, 384), poster1=(664, 1660, 256, 384), poster2=(928, 1660, 256, 384), smoke=(1192, 1660, 240, 120), scale=(1192, 1790, 160, 160), kiosk=(1440, 1810, 600, 110),
    **{f"bay{i + 1}": (1440 + (i % 4) * 150, 1660 + 0, 140, 140) for i in range(4)}, bay5=(1360, 1930, 114, 114), bay6=(1480, 1930, 114, 114), bay7=(1600, 1930, 114, 114), bay8=(1720, 1930, 114, 114))
TV = dict(
    **{f"scr{i}": ((i % 5) * 408, (i // 5) * 308, 400, 300) for i in range(10)},
    logo=(0, 620, 700, 700), logolit=(708, 620, 700, 700), livery=(0, 1330, 1400, 300), livery2=(0, 1640, 1024, 200),
    onair=(1416, 620, 300, 110), studio1=(1416, 740, 300, 110), studio2=(1416, 860, 300, 110), reception=(1416, 980, 620, 90), quiet=(1724, 620, 312, 110), visitors=(1724, 740, 312, 110), deliveries=(1724, 860, 312, 110),
    danger=(1416, 1080, 200, 240), staff=(1624, 1080, 412, 110), slow=(1624, 1200, 200, 200), gatehouse=(1832, 1200, 204, 110), height=(1416, 1410, 620, 90),
    show0=(1032, 1640, 260, 390), show1=(1300, 1640, 260, 390), show2=(1568, 1640, 260, 390), wordmark=(0, 1850, 1024, 190), office=(1836, 1510, 200, 300), cards=(1416, 1510, 400, 120), rack=(1836, 1820, 200, 220))


def rect(sheet, name):
    x, y, w, h = (STATION if sheet == "station" else TV)[name]
    return (x + 1) / N, 1 - (y + h - 1) / N, (x + w - 1) / N, 1 - (y + 1) / N, w / h


if __name__ == "__main__":
    import math
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    from scipy.ndimage import gaussian_filter
    ART = Path(__file__).resolve().parents[2] / "art"
    FD = "/System/Library/Fonts/Supplemental/"
    rng = np.random.default_rng(1108)
    fu = lambda s, i=0: ImageFont.truetype(FD + "Futura.ttc", s, index=i)
    din = lambda s: ImageFont.truetype(FD + "DIN Condensed Bold.ttf", s)
    alt = lambda s: ImageFont.truetype(FD + "DIN Alternate Bold.ttf", s)

    def cell(w, h, c): im = Image.new("RGB", (w, h), c); return im, ImageDraw.Draw(im)

    def mid(d, x, y, t, f, c, a="mm"):
        b = d.textbbox((0, 0), "H" if any(q.isalpha() for q in t) else t, font=f, anchor="ls")       # centred on its capitals
        d.text((x, y - (b[1] + b[3]) / 2), t, font=f, fill=c, anchor=a[0] + "s")

    def fit(d, box, t, make, c, pad=0.86):
        x, y, w, h = box; s = int(h * 1.2)
        while s > 8:
            b = d.textbbox((0, 0), t, font=make(s))
            if b[2] - b[0] <= w * pad and b[3] - b[1] <= h * 0.72: break
            s -= 2
        mid(d, x + w / 2, y + h / 2, t, make(s), c)

    def age(im, k=0.10, spots=0.0):
        a = np.asarray(im).astype(np.float32) / 255
        h, w = a.shape[:2]
        n = gaussian_filter(rng.normal(size=(h, w)), max(3, w / 30)); n /= n.std() + 1e-6
        q = gaussian_filter(rng.normal(size=(h, w)), 1.2); q /= q.std() + 1e-6
        y, x = np.mgrid[0:h, 0:w]
        e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / max(8, min(w, h) * 0.12)
        m = (1 + k * 0.35 * n + k * 0.2 * q) * (1 - k * 1.6 * np.exp(-e * 3))
        if spots:
            m *= 1 - spots * (q > 2.4)
        return Image.fromarray((np.clip(a * m[..., None], 0, 1) * 255).astype(np.uint8))

    def opal(im, k=0.35):
        """Tubes behind the face: brighter bars, darker ends."""
        a = np.asarray(im).astype(np.float32) / 255; h, w = a.shape[:2]
        y, x = np.mgrid[0:h, 0:w]; x = x / w; y = y / h
        m = 1 - k * (np.clip(np.abs(x - 0.5) * 2, 0, 1) ** 4) - k * 0.6 * np.abs(y - 0.5) * 2
        return Image.fromarray((np.clip(a * m[..., None], 0, 1) * 255).astype(np.uint8))

    def tracked(d, x, y, t, f, c, gap):
        for ch in t:
            d.text((x, y), ch, font=f, fill=c, anchor="ls"); x += d.textlength(ch, font=f) + gap
        return x
    CREAM, INK, GREEN, RED, NAVY, GOLD = (232, 218, 184), (20, 22, 24), (22, 66, 50), (168, 34, 26), (20, 38, 66), (214, 164, 70)
    # ------------------------------------------------------------------ the station
    S = Image.new("RGB", (N, N), (30, 30, 30))
    def put(n, im, table=STATION, sheet=None):
        x, y, w, h = table[n]; (sheet or S).paste(im.resize((w, h), Image.LANCZOS) if im.size != (w, h) else im, (x, y))
    im, d = cell(1400, 600, (14, 15, 16))
    d.rectangle((0, 0, 1400, 74), fill=(26, 60, 48)); mid(d, 30, 40, "DEPARTURES", din(64), CREAM, "lm"); mid(d, 1370, 40, "11:08", din(64), (255, 214, 120), "rm")
    cols = ((24, "TIME"), (222, "LINE"), (316, "TO"), (850, "BAY"), (930, "REMARKS"))
    for x, t in cols: d.text((x, 80), t, font=din(30), fill=(150, 150, 140))
    rows = [("11.10", "9", "HARBOUR STREET", "2", "BOARDING"), ("11.15", "4", "SIGNAL HILL", "4", "ON TIME"), ("11.20", "17", "ST BRANNOC'S", "1", "LATE"), ("11.25", "2", "COAST ROW", "3", "ON TIME"), ("11.40", "31", "ALDERWICK", "5", "ON TIME"),
            ("11.55", "9", "THE MOLE", "2", "IF DRY"), ("12.10", "44", "PORT SELBY", "4", "NIGHT COACH"), ("12.40", "9", "FERRY PIER", "2", "LAST BUS")]
    for i, r in enumerate(rows):
        y = 116 + i * 60
        for (x0, _), t, wide in zip(cols, r, (176, 71, 526, 36, 456)):
            n = int(wide / 35)
            for k in range(n):
                X = x0 + k * 35
                d.rectangle((X, y, X + 31, y + 50), fill=(30, 31, 33)); d.line((X, y + 25, X + 31, y + 25), fill=(8, 8, 9), width=2)
                if k < len(t): mid(d, X + 16, y + 29, t[k], din(48), (250, 226, 150) if x0 != 930 else (250, 170, 90) if t[0] in "BL" else (225, 225, 215))
                d.line((X, y + 25, X + 31, y + 25), fill=(14, 14, 15), width=1)
    put("board", im)
    im, d = cell(600, 600, (250, 236, 200))
    for i in range(60):
        a = i * math.pi / 30; q = i % 5 == 0; r0, r1 = (206 if q else 262), 282; w = 26 if q else 6
        c, s_ = math.sin(a), -math.cos(a); nx, ny = -s_, c
        d.polygon([(300 + c * r0 + nx * w / 2 * (0.7 if q else 1), 300 + s_ * r0 + ny * w / 2 * (0.7 if q else 1)), (300 + c * r1 + nx * w / 2, 300 + s_ * r1 + ny * w / 2), (300 + c * r1 - nx * w / 2, 300 + s_ * r1 - ny * w / 2), (300 + c * r0 - nx * w / 2 * (0.7 if q else 1), 300 + s_ * r0 - ny * w / 2 * (0.7 if q else 1))], fill=(26, 24, 22))
    d.ellipse((8, 8, 592, 592), outline=(26, 24, 22), width=8); d.ellipse((150, 150, 450, 450), outline=(120, 100, 70), width=3)
    a = np.asarray(im).astype(np.float32); y, x = np.mgrid[0:600, 0:600]; r = np.hypot(x - 300, y - 300) / 300
    a *= (1.03 - 0.26 * r ** 2)[..., None]; put("dial", age(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 0.06))
    im, d = cell(620, 460, (224, 218, 196)); d.rectangle((0, 0, 620, 56), fill=GREEN); mid(d, 16, 30, "HARBOUR TRANSIT  NIGHT LINES", din(42), CREAM, "lm")
    d.polygon([(0, 460), (0, 400), (150, 392), (330, 396), (470, 370), (560, 300), (590, 180), (620, 150), (620, 460)], fill=(120, 158, 168))
    for c, pts in (((178, 40, 30), [(20, 372), (330, 372), (460, 340), (540, 270), (560, 170), (480, 100), (250, 84)]), ((30, 90, 150), [(60, 120), (60, 372)]), ((30, 90, 150), [(60, 250), (420, 250), (540, 270)]), ((210, 140, 30), [(180, 372), (420, 100), (470, 78)]), ((40, 120, 70), [(180, 84), (180, 372)]), ((40, 120, 70), [(180, 180), (430, 180), (430, 340)])):
        d.line(pts, fill=c, width=9, joint="curve")
        for p in pts: d.ellipse((p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9), fill="white", outline=INK, width=3)
    for (x, y), t in (((200, 236), "BUS STATION"), ((330, 392), "FERRY PIER"), ((470, 200), "THE MOLE"), ((262, 98), "RESERVOIR"), ((80, 130), "GASWORKS"), ((250, 160), "THE GARDENS")): d.text((x, y), t, font=din(24), fill=INK)
    put("map", age(im, 0.12))
    for k in range(3):
        im, d = cell(300, 420, (236, 230, 210)); d.rectangle((0, 0, 300, 62), fill=(GREEN, NAVY, RED)[k]); mid(d, 150, 34, ("LINE 9", "LINES 2 & 4", "COACHES")[k], din(50), CREAM)
        for c in range(5):
            for r in range(17): d.text((18 + c * 55, 78 + r * 19), f"{(5 + r) % 24 or 24}.{int(rng.integers(0, 12)) * 5:02d}", font=din(19), fill=INK if r < 14 else (150, 40, 30))
        d.line((14, 404, 286, 404), fill=INK, width=2); put(f"times{k}", age(im, 0.12))
    for n, c, t, items in (("drinks", (120, 24, 20), "HOT DRINKS", ("TEA", "COFFEE", "COCOA", "SOUP", "MORE SOUP")), ("sweets", (24, 60, 92), "SWEETS", ("MINTS", "BARLEY", "TOFFEE", "NUTS", "RAISINS"))):
        im, d = cell(240, 480, c); d.rounded_rectangle((16, 14, 224, 96), 14, fill=(255, 236, 190)); fit(d, (16, 14, 208, 82), t, din, c)
        for i, q in enumerate(items):
            y = 116 + i * 46; d.rounded_rectangle((20, y, 150, y + 36), 5, fill=(250, 228, 176)); mid(d, 28, y + 20, q, din(26), INK, "lm"); d.ellipse((182, y + 6, 206, y + 30), fill=(230, 226, 214), outline=(60, 50, 40), width=3)
        d.rectangle((30, 366, 210, 450), fill=(16, 14, 14)); d.rectangle((30, 366, 210, 376), fill=(170, 165, 150)); put(n, im)
    for n, t, c, k in (("tickets", "TICKETS", CREAM, GREEN), ("luggage", "LEFT LUGGAGE", CREAM, GREEN), ("phones", "TELEPHONES", CREAM, GREEN), ("lastbus", "LAST BUS  12.40", INK, (255, 206, 96)), ("wayout", "WAY OUT", CREAM, (150, 28, 22)), ("parcels", "PARCELS OFFICE", CREAM, NAVY), ("enquiries", "ENQUIRIES", CREAM, GREEN), ("closed", "CLOSED", RED, CREAM), ("kiosk", "PAPERS  SWEETS  UMBRELLAS", (60, 20, 12), (255, 214, 140)), ("taxi", "TAXIS", INK, (250, 190, 40))):
        w, h = STATION[n][2:]; im, d = cell(w, h, k); d.rectangle((5, 5, w - 6, h - 6), outline=c, width=3); fit(d, (0, 0, w, h), t, din, c); put(n, opal(age(im, 0.05), 0.25))
    im, d = cell(300, 160, (225, 222, 212)); d.rectangle((0, 0, 300, 160), outline=RED, width=10); mid(d, 150, 56, "NO ENTRY", din(62), RED); mid(d, 150, 112, "EXCEPT BUSES", din(42), INK); put("noentry", age(im, 0.12, 0.3))
    im, d = cell(620, 160, (24, 62, 46)); d.rectangle((6, 6, 613, 153), outline=CREAM, width=4); mid(d, 310, 58, "BUSES ONLY", din(84), CREAM); mid(d, 310, 120, "WALK BEHIND THE YELLOW LINE", din(34), GOLD); put("busesonly", age(im, 0.12, 0.3))
    im, d = cell(900, 150, (226, 214, 180)); d.rectangle((0, 112, 900, 122), fill=GREEN); d.rectangle((0, 128, 900, 132), fill=GREEN); tracked(d, 150, 88, "HARBOUR TRANSIT", fu(62, 2), GREEN, 2)
    d.ellipse((30, 16, 118, 104), outline=GREEN, width=9); d.line((74, 24, 74, 96), fill=GREEN, width=6); d.line((38, 60, 110, 60), fill=GREEN, width=6); put("transit", age(im, 0.10, 0.2))
    im, d = cell(900, 130, (54, 56, 52)); fit(d, (0, 0, 900, 130), "BUS GARAGE   SOUND HORN", din, CREAM); put("garage", age(im, 0.2, 0.4))
    im, d = cell(384, 384, (70, 92, 88)); k = 0
    for r in range(4):
        for c in range(4):
            x, y = c * 96, r * 96; g = int(rng.integers(-9, 9)); d.rectangle((x + 3, y + 3, x + 92, y + 92), fill=(74 + g, 98 + g, 92 + g), outline=(28, 36, 34), width=2)
            d.ellipse((x + 14, y + 40, x + 30, y + 56), fill=(190, 176, 130), outline=(40, 36, 28), width=2); k += 1; d.rounded_rectangle((x + 40, y + 12, x + 78, y + 36), 4, fill=(226, 218, 196)); mid(d, x + 59, y + 26, str(100 + k), din(22), INK)
            for q in range(3): d.line((x + 42, y + 64 + q * 7, x + 78, y + 64 + q * 7), fill=(30, 40, 38), width=3)
    put("lockers", age(im, 0.12, 0.2))
    def poster(k):
        im, d = cell(256, 384, ((236, 196, 120), (24, 50, 78), (198, 84, 44))[k])
        if k == 0:
            for i in range(9): d.polygon([(128, 250), (128 + 420 * math.cos(math.pi + i * math.pi / 8.5), 250 + 420 * math.sin(math.pi + i * math.pi / 8.5)), (128 + 420 * math.cos(math.pi + (i + 0.5) * math.pi / 8.5), 250 + 420 * math.sin(math.pi + (i + 0.5) * math.pi / 8.5))], fill=(244, 214, 150))
            d.polygon([(0, 250), (70, 190), (120, 232), (180, 170), (256, 240), (256, 300), (0, 300)], fill=(60, 96, 84)); d.rectangle((0, 292, 256, 384), fill=GREEN); mid(d, 128, 318, "SIGNAL HILL", din(44), CREAM); mid(d, 128, 356, "BY THE No 4 BUS", din(28), GOLD)
        elif k == 1:
            d.ellipse((150, 36, 210, 96), fill=(240, 228, 190)); d.polygon([(96, 230), (108, 90), (128, 90), (140, 230)], fill=(230, 226, 214)); d.rectangle((102, 70, 134, 92), fill=(230, 60, 40)); d.polygon([(118, 80), (256, 40), (256, 118)], fill=(120, 140, 130))
            for i in range(6): d.arc((-40 + i * 50, 226 + i % 2 * 8, 40 + i * 50, 286), 200, 340, fill=(120, 170, 180), width=5)
            mid(d, 128, 308, "THE MOLE", din(56), CREAM); mid(d, 128, 352, "BRING A COAT", din(32), GOLD)
        else:
            d.rounded_rectangle((26, 90, 230, 190), 22, fill=CREAM); d.rectangle((26, 146, 230, 178), fill=GREEN)
            for i in range(5): d.rounded_rectangle((40 + i * 36, 104, 68 + i * 36, 138), 4, fill=NAVY)
            for x in (74, 182): d.ellipse((x - 18, 170, x + 18, 206), fill=INK)
            mid(d, 128, 44, "WHY WALK?", din(56), CREAM); mid(d, 128, 270, "THE NIGHT BUS", din(46), CREAM); mid(d, 128, 320, "IT IS WARM", din(36), (250, 220, 150)); mid(d, 128, 354, "AND IT IS DRY", din(36), (250, 220, 150))
        return age(im, 0.14, 0.2)
    for k in range(3): put(f"poster{k}", poster(k))
    im, d = cell(240, 120, CREAM); d.rectangle((4, 4, 235, 115), outline=RED, width=5); mid(d, 120, 40, "NO SMOKING", din(42), RED); mid(d, 120, 84, "NO SPITTING", din(36), INK); put("smoke", age(im, 0.15))
    im, d = cell(160, 160, (240, 232, 206)); d.ellipse((8, 8, 152, 152), outline=INK, width=6); d.line((80, 80, 116, 36), fill=RED, width=6); mid(d, 80, 116, "YOUR WEIGHT", din(18), INK); put("scale", im)
    for i in range(8):
        w = STATION[f"bay{i + 1}"][2]; im, d = cell(w, w, (18, 60, 44)); d.ellipse((5, 5, w - 6, w - 6), fill=(255, 238, 196)); mid(d, w / 2, w / 2 + 5, str(i + 1), fu(int(w * 0.66), 2), (18, 44, 34)); put(f"bay{i + 1}", im)
    S.save(ART / "city_station.png")
    # ------------------------------------------------------------------ Harbor TV
    T = Image.new("RGB", (N, N), (24, 26, 28))
    P = lambda n, im: put(n, im, TV, T)
    TEAL, ORNG, WHT = (12, 116, 122), (236, 104, 34), (238, 236, 226)

    def tube(im, k=0.10):
        a = np.asarray(im.resize((400, 300))).astype(np.float32); y, x = np.mgrid[0:300, 0:400]
        a = gaussian_filter(a, (0.6, 1.0, 0)); a *= (0.90 + 0.10 * np.sin(y * math.pi * 2 / 3))[..., None]
        v = 1 - 0.55 * (np.abs(x / 200 - 1) ** 5 + np.abs(y / 150 - 1) ** 5); a = a * np.clip(v, 0, 1)[..., None] + rng.normal(size=(300, 400, 1)) * 5
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

    def mark(d, cx, cy, r, c1, c2):
        """The station's own mark: a mast throwing rings over water."""
        for i, q in enumerate((1.0, 0.74, 0.48)): d.arc((cx - r * q, cy - r * q, cx + r * q, cy + r * q), 200, 340, fill=c2, width=max(2, int(r * 0.11)))
        d.polygon([(cx - r * 0.20, cy + r * 0.62), (cx, cy - r * 0.14), (cx + r * 0.20, cy + r * 0.62)], fill=c1)
        for i in range(2):
            y = cy + r * (0.74 + i * 0.17); pts = [(cx - r * 0.95 + r * 1.9 * k / 40, y + math.sin(k / 40 * math.pi * 6) * r * 0.05) for k in range(41)]; d.line(pts, fill=c1, width=max(2, int(r * 0.075)))
    # 0 test card
    im, d = cell(400, 300, (90, 92, 94))
    for i in range(0, 401, 25): d.line((i, 0, i, 300), fill=(200, 200, 200), width=1)
    for i in range(0, 301, 25): d.line((0, i, 400, i), fill=(200, 200, 200), width=1)
    d.ellipse((70, 20, 330, 280), fill=(210, 210, 205))
    for i, c in enumerate(((230, 226, 30), (30, 210, 210), (40, 200, 60), (200, 50, 190), (210, 40, 36), (40, 50, 200))): d.rectangle((88 + i * 37, 70, 125 + i * 37, 128), fill=c)
    for i in range(8): d.rectangle((88 + i * 28, 172, 116 + i * 28, 208), fill=(i * 34,) * 3)
    d.rectangle((110, 134, 290, 166), fill=INK); mid(d, 200, 152, "HARBOR TV", din(34), "white"); mark(d, 200, 238, 26, INK, INK); P("scr0", tube(im))
    # 1 weather
    im, d = cell(400, 300, (26, 74, 120)); d.polygon([(0, 0), (400, 0), (400, 60), (330, 120), (270, 128), (240, 190), (130, 206), (0, 190)], fill=(60, 130, 74)); mid(d, 14, 24, "TOMORROW", din(38), "white", "lm")
    for x, y in ((80, 90), (190, 110), (300, 70), (320, 200)):
        d.ellipse((x - 26, y - 14, x + 6, y + 14), fill=(225, 230, 236)); d.ellipse((x - 10, y - 22, x + 26, y + 14), fill=(225, 230, 236))
        for q in (-14, 2, 18): d.line((x + q, y + 20, x + q - 6, y + 38), fill=(140, 200, 240), width=4)
    mid(d, 200, 266, "RAIN, THEN RAIN", din(46), (250, 220, 90)); P("scr1", tube(im))
    # 2 skyline title
    im, d = cell(400, 300, (16, 20, 46)); x = 0
    while x < 400: w, h = int(rng.integers(24, 56)), int(rng.integers(50, 150)); d.rectangle((x, 230 - h, x + w, 300), fill=(8, 10, 20)); [d.rectangle((x + a, 230 - h + b, x + a + 4, 236 - h + b), fill=(250, 200, 90)) for a in range(6, w - 6, 11) for b in range(8, h, 15) if rng.random() < 0.4]; x += w + 2
    mid(d, 200, 60, "HARBOR", fu(60, 2), WHT); mid(d, 200, 112, "TONIGHT", fu(44, 2), ORNG); P("scr2", tube(im))
    # 3 countdown clock
    im, d = cell(400, 300, (40, 42, 46)); d.ellipse((90, 40, 310, 260), fill=(16, 17, 20), outline=(220, 220, 215), width=6)
    for i in range(12): a = i * math.pi / 6; d.line((200 + 90 * math.sin(a), 150 - 90 * math.cos(a), 200 + 102 * math.sin(a), 150 - 102 * math.cos(a)), fill="white", width=6)
    d.pieslice((116, 66, 284, 234), -90, 150, fill=(70, 74, 82)); d.line((200, 150, 200 + 80 * math.cos(math.radians(150)), 150 + 80 * math.sin(math.radians(150))), fill=ORNG, width=7); P("scr3", tube(im))
    # 4 sea
    im, d = cell(400, 300, (60, 72, 96)); d.rectangle((0, 170, 400, 300), fill=(22, 44, 64)); d.ellipse((250, 40, 300, 90), fill=(236, 230, 210))
    for i in range(60): x, y = rng.integers(200, 350), rng.integers(172, 300); d.line((int(x), int(y), int(x) + int(rng.integers(8, 34)), int(y)), fill=(200, 200, 180), width=2)
    d.polygon([(60, 190), (80, 210), (170, 210), (190, 190)], fill=(10, 14, 20)); d.line((120, 190, 120, 100), fill=(10, 14, 20), width=4); P("scr4", tube(im))
    # 5 bars
    im, d = cell(400, 300, (0, 0, 0)); [d.rectangle((i * 58, 0, i * 58 + 58, 220), fill=c) for i, c in enumerate(((200, 200, 200), (200, 200, 20), (20, 200, 200), (20, 200, 30), (200, 30, 200), (200, 24, 24), (30, 30, 200)))]; [d.rectangle((i * 80, 220, i * 80 + 80, 300), fill=(20 + i * 50,) * 3) for i in range(5)]; P("scr5", tube(im))
    # 6 snow
    a = np.clip(rng.normal(size=(300, 400)) * 60 + 90, 0, 255); im = Image.fromarray(np.dstack([a * 0.9, a * 0.96, a]).astype(np.uint8)); P("scr6", tube(im))
    # 7 close-down card
    im, d = cell(400, 300, TEAL); mark(d, 200, 110, 74, WHT, ORNG); mid(d, 200, 238, "STAY WITH US", din(54), WHT); P("scr7", tube(im))
    # 8 film: rain on a window
    im, d = cell(400, 300, (18, 28, 44)); [d.ellipse((x - r, y - r, x + r, y + r), fill=c) for x, y, r, c in ((80, 90, 34, (180, 110, 50)), (190, 130, 46, (200, 70, 50)), (310, 80, 38, (90, 140, 170)), (260, 210, 50, (190, 140, 70)))]; im = im.filter(ImageFilter.GaussianBlur(10)); d = ImageDraw.Draw(im)
    for _ in range(90): x, y = rng.integers(0, 400), rng.integers(0, 300); d.line((int(x), int(y), int(x) + 1, int(y) + int(rng.integers(6, 40))), fill=(170, 190, 200), width=1)
    P("scr8", tube(im))
    # 9 programme list
    im, d = cell(400, 300, (30, 24, 60)); mid(d, 200, 36, "LATER", fu(40, 2), ORNG)
    for i, (t, q) in enumerate((("11.15", "THE LATE WEATHER"), ("11.30", "BARNACLE & SON"), ("12.00", "ORGAN MUSIC"), ("12.30", "CLOSEDOWN"))): mid(d, 26, 92 + i * 50, t, din(38), GOLD, "lm"); mid(d, 124, 92 + i * 50, q, din(38), WHT, "lm")
    P("scr9", tube(im))
    for n, bg, c1, c2 in (("logo", (186, 176, 150), (22, 62, 74), (190, 74, 30)), ("logolit", (12, 92, 100), (255, 250, 235), (255, 140, 50))):
        im, d = cell(700, 700, bg); mark(d, 350, 300, 250, c1, c2); w = sum(d.textlength(c, font=fu(96, 2)) + 6 for c in "HARBOR TV"); tracked(d, 350 - w / 2, 650, "HARBOR TV", fu(96, 2), c1, 6); P(n, age(im, 0.12 if n == "logo" else 0.03, 0.25 if n == "logo" else 0))
    im, d = cell(1400, 300, (226, 222, 208)); d.polygon([(0, 190), (1400, 190), (1400, 236), (0, 236)], fill=TEAL); d.polygon([(0, 246), (1400, 246), (1400, 264), (0, 264)], fill=ORNG); mark(d, 130, 92, 82, (22, 62, 74), ORNG); tracked(d, 270, 122, "HARBOR TV", fu(104, 2), (22, 62, 74), 10); d.text((280, 140), "OUTSIDE BROADCAST", font=din(46), fill=(60, 60, 56)); mid(d, 1340, 110, "2", fu(120, 2), ORNG); P("livery", age(im, 0.10, 0.2))
    im, d = cell(1024, 200, (226, 222, 208)); d.rectangle((0, 150, 1024, 176), fill=ORNG); mark(d, 100, 72, 62, (22, 62, 74), ORNG); tracked(d, 200, 112, "HARBOR TV", fu(88, 2), (22, 62, 74), 8); d.text((842, 60), "NEWS UNIT", font=din(48), fill=(60, 60, 56)); P("livery2", age(im, 0.10, 0.2))
    im, d = cell(1024, 190, (16, 40, 46)); w = sum(d.textlength(c, font=fu(130, 2)) + 16 for c in "HARBOR TV"); tracked(d, 512 - w / 2, 142, "HARBOR TV", fu(130, 2), WHT, 16); P("wordmark", im)
    for n, t, c, k in (("onair", "ON AIR", (255, 240, 220), (196, 18, 12)), ("studio1", "STUDIO ONE", INK, (244, 236, 214)), ("studio2", "STUDIO TWO", INK, (244, 236, 214)), ("reception", "RECEPTION", WHT, TEAL), ("quiet", "QUIET PLEASE", (255, 240, 220), (170, 80, 12)), ("visitors", "VISITORS", WHT, TEAL), ("deliveries", "SCENERY DOCK", INK, (240, 190, 50)), ("staff", "STAFF CARS ONLY", WHT, NAVY), ("gatehouse", "REPORT HERE", INK, (244, 236, 214)), ("height", "HEADROOM 3.4", INK, (240, 190, 50)), ("cards", "SLOW  DISHES", INK, (240, 190, 50))):
        w, h = TV[n][2:]; im, d = cell(w, h, k); d.rectangle((4, 4, w - 5, h - 5), outline=c, width=3); fit(d, (0, 0, w, h), t, din, c, 0.88); P(n, age(im, 0.06))
    im, d = cell(200, 240, (236, 186, 40)); d.polygon([(100, 20), (186, 166), (14, 166)], outline=INK, fill=(236, 186, 40), width=10); d.polygon([(108, 54), (78, 112), (100, 112), (88, 152), (126, 98), (104, 98)], fill=INK); mid(d, 100, 204, "DANGER", din(52), INK); P("danger", age(im, 0.15, 0.3))
    im, d = cell(200, 200, WHT); d.ellipse((6, 6, 194, 194), outline=RED, width=18); mid(d, 100, 108, "10", fu(96, 2), INK); P("slow", age(im, 0.12))
    for k in range(3):
        im, d = cell(260, 390, ((18, 60, 70), (214, 120, 40), (40, 30, 70))[k])
        if k == 0:
            mid(d, 130, 50, "THE LATE", din(60), WHT); mid(d, 130, 104, "WEATHER", din(60), WHT); d.ellipse((60, 160, 150, 240), fill=(210, 220, 224)); d.ellipse((104, 140, 206, 240), fill=(210, 220, 224)); [d.line((x, 256, x - 14, 300), fill=(120, 190, 220), width=7) for x in (90, 126, 162, 198)]; mid(d, 130, 350, "NIGHTLY 11.15", din(38), GOLD)
        elif k == 1:
            mid(d, 130, 48, "BARNACLE", din(62), INK); mid(d, 130, 100, "& SON", din(54), INK); d.polygon([(40, 300), (90, 150), (170, 150), (220, 300)], fill=(240, 226, 190)); [d.line((130, 150, 130 + q, 300), fill=(120, 80, 50), width=6) for q in (-56, -20, 20, 56)]; d.ellipse((96, 138, 164, 172), fill=(60, 40, 40)); mid(d, 130, 348, "MORE BAD LUCK AT SEA", din(30), INK)
        else:
            [d.rounded_rectangle((36 + i * 28, 130 + abs(3 - i) * 22, 56 + i * 28, 290), 8, fill=(220, 190, 110)) for i in range(7)]; mid(d, 130, 50, "ORGAN", din(66), WHT); mid(d, 130, 104, "MUSIC", din(66), WHT); mid(d, 130, 340, "UNTIL CLOSEDOWN", din(36), GOLD)
        P(f"show{k}", age(im, 0.10))
    im, d = cell(200, 300, (30, 32, 34)); [d.rectangle((14, 14 + i * 28, 186, 36 + i * 28), fill=(52, 54, 56)) for i in range(10)]; [d.text((20, 14 + i * 28), t, font=din(20), fill=CREAM) for i, t in enumerate(("5  STUDIO GALLERY", "4  NEWS ROOM", "4  WEATHER", "3  FILM LIBRARY", "3  CUTTING ROOMS", "2  WARDROBE", "2  MAKE-UP", "1  ACCOUNTS", "1  CANTEEN", "G  RECEPTION"))]; P("office", im)
    im, d = cell(200, 220, (26, 28, 30))
    for i in range(8):
        d.rectangle((8, 8 + i * 26, 192, 30 + i * 26), fill=(58, 60, 62)); [d.ellipse((16 + k * 14, 14 + i * 26, 24 + k * 14, 22 + i * 26), fill=((60, 220, 90), (240, 160, 40), (220, 50, 40), (70, 74, 78))[int(rng.choice(4, p=(0.35, 0.2, 0.1, 0.35)))]) for k in range(12)]
    P("rack", im)
    T.save(ART / "city_tv.png")
    print("drawn")
