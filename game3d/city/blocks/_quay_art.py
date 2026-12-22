"""Painted boards, notices and small textures for the two waterfront blocks: /opt/miniconda3/bin/python3 city/blocks/_quay_art.py [quay] [ferry]
Writes art/city_quay.png and art/city_ferry.png, 2048 square. Both come with a cut-out layer (alpha) for nets and gulls' mess.
place(sheet, name) gives a picture's corner values (u0, v0, u1, v1); it is worked out from the lists below, so nothing else has to be kept in step."""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CELLS = dict(
    quay=[("bakery", 1600, 172), ("ring", 1360, 56), ("board", 860, 626), ("menu", 400, 620), ("tides", 400, 430), ("gauge", 90, 600), ("net", 448, 448), ("plaice", 900, 158), ("fry", 480, 180), ("master", 700, 156), ("ferry", 800, 170),
          ("n_patience", 640, 110), ("n_stubborn", 640, 110), ("n_second", 640, 110), ("n_margin", 640, 110), ("r_8", 250, 96), ("r_41", 250, 96), ("r_117", 250, 96), ("save", 440, 120), ("closed", 260, 176), ("fresh", 440, 170), ("vale", 200, 76), ("shut", 300, 200), ("knock", 300, 200),
          ("deep", 380, 250), ("slip", 300, 180), ("paper", 420, 210), ("netstore", 640, 130), ("c_rope", 128, 128), ("c_netgreen", 200, 200), ("c_netrust", 200, 200), ("c_rubber", 64, 64), ("c_bread", 128, 128), ("c_brass", 64, 64), ("c_trap", 64, 64), ("c_dark", 64, 64), ("c_float", 96, 96), ("c_fish", 256, 128)],
    ferry=[("route", 900, 504), ("timetable", 700, 940), ("fares", 330, 440), ("boats", 1100, 170), ("company", 1100, 130), ("tickets", 640, 150), ("taxis", 420, 150), ("name", 900, 130), ("port", 640, 90), ("waiting", 700, 130), ("gone", 360, 230), ("noentry", 400, 170), ("vests", 420, 110), ("ladies", 340, 96), ("gents", 340, 96),
           ("crew", 340, 96), ("pax", 420, 150), ("ring", 1360, 56), ("save", 440, 120), ("deep", 380, 250), ("view", 220, 150), ("gate", 260, 130), ("floor", 400, 400), ("teak", 400, 240), ("mess", 400, 400), ("ticketrow", 400, 130), ("clockface", 330, 330), ("c_rope", 128, 128), ("c_rubber", 64, 64), ("c_dark", 64, 64), ("c_seat", 200, 200),
           ("c_brass", 64, 64), ("c_deckgreen", 256, 256), ("c_funnel", 128, 128)])




def _fit(cells, pad=6, W=2044):
    """Each as high up as it will go, in whichever order wastes least."""
    best = None
    for key in (lambda c: (-c[2], -c[1]), lambda c: (-c[1], -c[2]), lambda c: -c[1] * c[2], lambda c: -max(c[1], 2 * c[2]), lambda c: -(c[1] + c[2]), lambda c: -max(c[1], c[2]), lambda c: (-(c[2] // 150), -c[1])):
        sky, out, low = [0] * (W // 4), {}, 0
        for n, w, h in sorted(cells, key=key):
            k = -(-(w + pad) // 4)
            y, i = min((max(sky[i:i + k]), i) for i in range(len(sky) - k + 1))
            sky[i:i + k] = [y + h + pad] * k
            out[n] = (i * 4 + 4, y + 4, w, h); low = max(low, y + h + 4)
        if best is None or low < best[0]:
            best = low, out
    assert best[0] <= 2046, ("no room", best[0])
    return best[1]


WHERE = {k: _fit(v) for k, v in CELLS.items()}


def place(sheet, name, inset=2):
    x, y, w, h = WHERE[sheet][name]
    return (x + inset) / 2048, 1 - (y + h - inset) / 2048, (x + w - inset) / 2048, 1 - (y + inset) / 2048


if __name__ == "__main__":
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    sys.path.insert(0, str(ROOT / "art"))
    import quay_art as A
    from quay_art import CREAM, FUT, HAND, INK, NAVY, RED, SERIF, TYPE, aged, middle, noise, soft, step
    A.rng = np.random.default_rng(77)
    PAPER, TEAL, GILT = (232, 226, 208), (22, 66, 70), (214, 184, 110)
    pic = lambda a: Image.fromarray((np.asarray(a).clip(0, 1) * 255).astype(np.uint8))

    def plate(w, h, ground, lines, border=None, chips=0.5, dirt=0.5, width=6):
        """lines: (text, font, colour, y share, spacing)"""
        im = Image.new("RGB", (w, h), ground); d = ImageDraw.Draw(im)
        if border:
            d.rectangle([8, 8, w - 9, h - 9], outline=border, width=width)
        room = w - (64 if border else 40)
        for t, f, c, y, sp in lines:
            wide = f.getlength(t) + sp * (len(t) - 1)
            if wide > room:
                f, sp = f.font_variant(size=int(f.size * room / wide)), sp * room / wide
            middle(d, w / 2, h * y, t, f, c, sp)
        return aged(im, chips, dirt)

    def flat(w, h, c, grain=0.05, broad=0.12):
        return pic(np.ones((h, w, 3)) * np.array(c) * (1 + grain * noise(h, w, 1.2) + broad * soft(h, w, max(8, w / 5)))[..., None])

    def rope(w, h):
        y, x = np.mgrid[0:h, 0:w]
        s = 0.5 + 0.5 * np.sin((x + y * 0.9) * 2 * math.pi / 21.3)
        return pic((np.array([0.50, 0.42, 0.28]) * (0.55 + 0.45 * s)[..., None]) * (1 + 0.10 * noise(h, w, 1.0) + 0.1 * soft(h, w, 40))[..., None])

    def heap(w, h, c):
        """Wet net lying in folds: strands seen on strands."""
        a = np.zeros((h, w)); g = np.random.default_rng(5)
        y, x = np.mgrid[0:h, 0:w].astype(float)
        for k in range(7):
            t, p = g.uniform(0, math.pi), g.uniform(9, 14)
            u = x * math.cos(t) + y * math.sin(t) + 7 * soft(h, w, 40); v = -x * math.sin(t) + y * math.cos(t) + 7 * soft(h, w, 40)
            line = np.maximum(1 - np.abs((u / p) % 1 - 0.5) * p / 1.1, 1 - np.abs((v / p) % 1 - 0.5) * p / 1.1).clip(0, 1)
            a = np.maximum(a * 0.80, line * (0.5 + 0.08 * k))
        return pic(np.array(c) * (0.13 + 0.95 * a)[..., None] * (1 + 0.25 * soft(h, w, 50))[..., None])

    def ring(w, h):
        a = np.ones((h, w, 3)) * np.array([0.86, 0.83, 0.75]); x = np.arange(w) / w
        for k in range(4):
            a[:, (x > 0.088 + 0.25 * k) & (x < 0.162 + 0.25 * k)] = (0.72, 0.13, 0.07)
        return aged(pic(a), 0.5, 0.5)

    def save(w, h):
        return plate(w, h, (236, 232, 220), [("FOR LIFE SAVING", FUT(38), RED, 0.33, 2), ("PUT IT BACK", FUT(34), NAVY, 0.70, 2)], chips=0.6, dirt=0.6)

    def deep(w, h):
        return plate(w, h, (226, 178, 40), [("DANGER", FUT(66), (16, 16, 16), 0.27, 5), ("DEEP WATER", FUT(46), (16, 16, 16), 0.56, 3), ("and it is cold", TYPE(28), (16, 16, 16), 0.80, 0)], (16, 16, 16), 0.8, 0.7)

    def board(w, h):
        """The town noticeboard, with the city's own spelling."""
        def tides(d, im):
            w, h = im.size
            middle(d, w / 2, 44, "TIDES THIS WEEK", FUT(33), INK, 2); d.line([30, 70, w - 30, 70], fill=INK, width=3)
            for i, (day, a, b) in enumerate((("MON", "4:10", "4:36"), ("TUE", "5:02", "5:27"), ("WED", "5:49", "6:15"), ("THU", "6:38", "7:01"), ("FRI", "7:24", "- -"))):
                for x, t in ((34, day), (190, a), (310, b)):
                    d.text((x, 90 + i * 40), t, font=TYPE(25, 1 if x == 34 else 0), fill=INK)
            middle(d, w / 2, 308, "high water, a.m. and p.m.", TYPE(18), INK)
        A.tides = tides
        old = A.middle
        A.middle = lambda d, x, y, s, f, fill, spacing=0: old(d, x, y, s.replace("HARBORMASTER", "HARBOUR MASTER").replace("HARBOR", "HARBOUR"), f, fill, spacing * (0.4 if "HARBOR" in s else 1))
        had = A.ART; A.ART = Path(sys.argv[0]).resolve().parent.parent.parent / "build/city/log"
        A.board(); im = Image.open(A.ART / "quay_board.png").convert("RGB"); (A.ART / "quay_board.png").unlink()
        A.ART, A.middle = had, old
        return im.resize((w, h), Image.LANCZOS)

    def old_sign(box):
        return lambda w, h: Image.open(ROOT / "art/quay_signs.png").convert("RGB").crop(box).resize((w, h), Image.LANCZOS)

    def menu(w, h):
        im = Image.new("RGB", (w, h), (22, 24, 24)); d = ImageDraw.Draw(im)
        middle(d, w / 2, 48, "TONIGHT", FUT(46), GILT, 6); d.line([40, 84, w - 40, 84], fill=GILT, width=3)
        for i, (a, b) in enumerate((("Cod", "$7"), ("Haddock", "$7.50"), ("The other fish", "$6"), ("Chips", "$3"), ("Chips, large", "$4"), ("Chips, too many", "$5"), ("Peas, mushy", "$2"), ("Peas, not", "$2"), ("Pickled egg", "$1"), ("Gull insurance", "$1"))):
            d.text((36, 108 + i * 44), a, font=HAND(32), fill=(226, 222, 206)); d.text((w - 36, 108 + i * 44), b, font=HAND(32), fill=(232, 196, 110), anchor="ra")
        middle(d, w / 2, h - 36, "no refunds to birds", HAND(28), (200, 120, 100))
        return aged(im, 0.0, 0.35)

    def tideboard(w, h):
        im = Image.new("RGB", (w, h), (24, 40, 36)); d = ImageDraw.Draw(im); d.rectangle([7, 7, w - 8, h - 8], outline=(200, 190, 160), width=5)
        for y, t, f, c in ((52, "HIGH WATER", FUT(40), GILT), (112, "7.24", HAND(58), PAPER), (176, "LOW WATER", FUT(40), GILT), (236, "1.05", HAND(58), PAPER), (300, "WIND", FUT(40), GILT), (356, "yes", HAND(50), PAPER)):
            middle(d, w / 2, y, t, f, c, 3 if f == FUT(40) else 0)
        return aged(im, 0.3, 0.4)

    def gauge(w, h):
        im = Image.new("RGB", (w, h), (226, 222, 206)); d = ImageDraw.Draw(im)
        for k in range(18):
            y = h - 40 * (k + 1)
            d.rectangle([0, y, w * (0.55 if k % 2 else 0.3), y + 20], fill=(20, 20, 20))
            if k % 2:
                d.text((w - 8, y + 10), str(k // 2 + 1), font=FUT(36), fill=(20, 20, 20), anchor="rm")
        a = np.asarray(aged(im, 0.8, 0.8), float) / 255
        g = np.linspace(0, 1, h)[:, None, None] ** 2.2                       # weed climbs it
        return pic(a * (1 - 0.8 * g) + np.array([0.09, 0.12, 0.05]) * 0.8 * g)

    def paper(w, h):
        y, x = np.mgrid[0:h, 0:w].astype(float)
        s = 0.5 + 0.5 * np.sin(x / w * 2 * math.pi * 14)
        a = np.array([0.80, 0.62, 0.34]) * (0.86 + 0.14 * step(s, 0.35, 0.65))[..., None]
        return aged(pic(a), 0, 0.3)

    def fish(w, h):
        im = Image.new("RGB", (w, h), (196, 204, 206)); d = ImageDraw.Draw(im); g = np.random.default_rng(3)
        for k in range(60):
            x, y, l, t = g.uniform(0, w), g.uniform(0, h), g.uniform(34, 56), g.uniform(-0.5, 0.5)
            q = [(x + l * u * math.cos(t) - l * v * math.sin(t), y + l * u * math.sin(t) + l * v * math.cos(t)) for u, v in ((-0.5, 0), (-0.2, 0.13), (0.2, 0.09), (0.36, 0.02), (0.5, 0.11), (0.5, -0.11), (0.36, -0.02), (0.2, -0.09), (-0.2, -0.13))]
            c = int(g.uniform(120, 190)); d.polygon(q, fill=(c, c + 8, c + 12), outline=(60, 70, 78)); d.ellipse([q[0][0] + 5, q[0][1] - 2, q[0][0] + 9, q[0][1] + 2], fill=(20, 20, 20))
        return im

    # ---- ferry
    def timetable(w, h):
        im = Image.new("RGB", (w, h), (236, 230, 212)); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, w, 150], fill=NAVY); middle(d, w / 2, 56, "HARBOUR FERRIES", FUT(56), (240, 236, 224), 4); middle(d, w / 2, 114, "WINTER TIMETABLE", FUT(32, 0), GILT, 6)
        for x, t in ((40, "LEAVES TOWN"), (270, "THE POINT"), (490, "FAR SIDE")):
            d.text((x, 176), t, font=FUT(27), fill=NAVY)
        rows = [("6.10", "6.35", "7.00"), ("7.20", "7.45", "8.10"), ("8.30", "8.55", "- -"), ("11.00", "11.25", "11.50"), ("1.30", "1.55", "2.20"), ("4.00", "4.25", "4.50"), ("5.10", "5.35", "- -"), ("6.20", "6.45", "7.10"), ("8.00", "8.25", "8.50"), ("10.10", "10.35", "- -"), ("11.40", "LAST BOAT", "")]
        for i, r in enumerate(rows):
            y = 226 + i * 54
            if i % 2 == 0:
                d.rectangle([24, y - 4, w - 24, y + 46], fill=(214, 218, 214))
            for x, t in zip((50, 280, 500), r):
                d.text((x, y), t, font=FUT(32) if "L" in t else TYPE(34, 1), fill=RED if "L" in t else INK)
        for i, t in enumerate(("Not in fog. Not in a gale. Not if the captain says no.", "Dogs free. Bicycles 50c. Gulls at own risk.")):
            middle(d, w / 2, 852 + i * 38, t, TYPE(22), INK)
        return aged(im, 0.25, 0.45)

    def route(w, h):
        """The harbour as the company would like you to think of it: for the waiting-room wall."""
        im = Image.new("RGB", (w, h), (40, 92, 100)); d = ImageDraw.Draw(im); land = (214, 190, 130)
        for k in range(26):
            y = 30 + k * 21; d.line([(x, y + 3 * math.sin(x / 26 + k)) for x in range(0, w, 8)], fill=(50, 106, 114), width=2)
        d.polygon([(0, 0), (w, 0), (w, 70), (w * 0.86, 120), (w * 0.62, 96), (w * 0.40, 128), (w * 0.18, 92), (0, 130)], fill=land)
        d.polygon([(0, h), (0, h * 0.80), (w * 0.2, h * 0.72), (w * 0.36, h * 0.84), (w * 0.6, h * 0.76), (w * 0.8, h * 0.88), (w, h * 0.82), (w, h)], fill=land)
        for a, b in (((w * 0.40, 130), (w * 0.23, h * 0.72)), ((w * 0.40, 130), (w * 0.62, h * 0.76))):
            for t in np.arange(0.03, 0.97, 0.06):
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(240, 232, 210))
        for x, y, t in ((w * 0.40, 60, "TOWN"), (w * 0.21, h * 0.86, "THE POINT"), (w * 0.64, h * 0.89, "FAR SIDE")):
            middle(d, x, y, t, FUT(38), NAVY, 4)
        x, y = w * 0.50, h * 0.46
        d.polygon([(x - 70, y), (x + 76, y), (x + 60, y + 30), (x - 58, y + 30)], fill=RED); d.rectangle([x - 44, y - 24, x + 44, y], fill=(240, 236, 220)); d.rectangle([x - 6, y - 58, x + 14, y - 24], fill=RED); d.rectangle([x - 6, y - 58, x + 14, y - 48], fill=INK)
        middle(d, w * 0.80, h * 0.30, "25 MINUTES", FUT(40), (240, 232, 210), 3); middle(d, w * 0.80, h * 0.40, "weather permitting", SERIF(34), (240, 232, 210))
        return aged(im, 0.0, 0.25)

    def fares(w, h):
        im = Image.new("RGB", (w, h), (24, 32, 48)); d = ImageDraw.Draw(im); d.rectangle([6, 6, w - 7, h - 7], outline=GILT, width=4); middle(d, w / 2, 48, "FARES", FUT(46), GILT, 6)
        for i, (a, b) in enumerate((("Single", "$3"), ("Return", "$5"), ("Child", "$1"), ("Piano", "ask"), ("Regret", "free"))):
            d.text((34, 100 + i * 58), a, font=FUT(34, 0), fill=PAPER); d.text((w - 34, 100 + i * 58), b, font=FUT(34), fill=GILT, anchor="ra")
        return aged(im, 0.2, 0.3)

    def tiles(w, h):
        y, x = np.mgrid[0:h, 0:w]; n = 8; s = w / n
        k = ((x // s) + (y // s)) % 2
        a = np.where(k[..., None] > 0, np.array([0.62, 0.55, 0.42]), np.array([0.13, 0.065, 0.055]))
        cell = np.random.default_rng(4).uniform(-0.10, 0.10, (n, n))[(y // s).astype(int) % n, (x // s).astype(int) % n]
        gap = (np.minimum(x % s, y % s) < 2)
        a = a * (1 + cell + 0.04 * noise(h, w, 1.5) - 0.18 * step(soft(h, w, 70), 0.3, 2))[..., None]
        a[gap] *= 0.4
        return pic(a)

    def teak(w, h):
        y, x = np.mgrid[0:h, 0:w].astype(float); p = h / 6
        i = (y // p).astype(int); g = np.random.default_rng(9)
        tone = g.uniform(0.8, 1.15, 6)[i]; grain = np.stack([noise(int(p) + 1, w, (0.7, 14)) for _ in range(6)])[i, (y % p).astype(int), x.astype(int)]
        a = np.array([0.33, 0.185, 0.085]) * (tone * (1 + 0.13 * grain))[..., None]
        a[(y % p) < 2.5] = (0.03, 0.02, 0.015)
        return pic(a)

    def seat(w, h):
        y, x = np.mgrid[0:h, 0:w].astype(float)
        a = np.array([0.36, 0.075, 0.05]) * (1 + 0.05 * noise(h, w, 1.2) + 0.12 * soft(h, w, 30))[..., None]
        c = np.zeros((h, w)); g = np.random.default_rng(2)
        for _ in range(26):
            t = g.uniform(0, math.pi); q = (x - g.uniform(0, w)) * math.sin(t) - (y - g.uniform(0, h)) * math.cos(t); c = np.maximum(c, np.exp(-(q / 0.9) ** 2) * g.uniform(0.1, 0.5) * (soft(h, w, 24) > 0.2))
        return pic(a * (1 - 0.4 * c)[..., None])

    def clockface(w, h):
        im = Image.new("RGB", (w, h), (244, 234, 206)); d = ImageDraw.Draw(im); c = w / 2; r = c - 8
        d.ellipse([c - r, c - r, c + r, c + r], outline=INK, width=6)
        for k in range(60):
            a = k * math.pi / 30; q = 0.80 if k % 5 == 0 else 0.90
            d.line([c + r * q * math.sin(a), c - r * q * math.cos(a), c + r * 0.95 * math.sin(a), c - r * 0.95 * math.cos(a)], fill=INK, width=12 if k % 15 == 0 else 8 if k % 5 == 0 else 2)
        return im

    def cut_net(w, h):
        """A curtain of net, meshes square on the diagonal, that repeats left to right."""
        y, x = np.mgrid[0:h, 0:w].astype(float); p = w / 16
        yy = y + 3 * soft(h, w, 60)
        u, v = ((x + yy) / p) % 1, ((x - yy) / p) % 1
        l = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * p
        knot = np.hypot(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * p
        a = ((l < 2.6) | (knot < 5.0)).astype(float)
        g = np.random.default_rng(8)
        for _ in range(5):                                     # where something bigger got out
            cx, cy, r = g.uniform(0, w), g.uniform(h * 0.2, h), g.uniform(24, 52)
            a[np.hypot(x - cx, (y - cy) * 0.7) < r * (1 + 0.2 * np.sin(np.arctan2(y - cy, x - cx) * 5))] = 0
        c = pic(np.ones((h, w, 3)) * np.array([0.13, 0.30, 0.24]) * (1 + 0.2 * soft(h, w, 40))[..., None]).convert("RGBA")
        c.putalpha(pic(a)); return c

    def mess(w, h):
        """What gulls think of it all."""
        a, g = np.zeros((h, w)), np.random.default_rng(21); y, x = np.mgrid[0:h, 0:w].astype(float)
        for _ in range(34):
            cx, cy, r = w / 2 + g.normal(0, w * 0.17), h / 2 + g.normal(0, h * 0.17), g.uniform(4, 20)
            t = np.arctan2(y - cy, x - cx); q = np.hypot(x - cx, y - cy)
            a = np.maximum(a, (q < r * (1 + 0.35 * np.sin(t * g.integers(3, 9) + g.uniform(0, 6)) + 0.2 * np.sin(t * 13))).astype(float))
        c = pic(np.ones((h, w, 3)) * np.array([0.74, 0.74, 0.68]) * (0.85 + 0.12 * soft(h, w, 12) + 0.05 * noise(h, w, 1))[..., None]).convert("RGBA")
        a *= (np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) > 4)
        c.putalpha(pic(a)); return c

    name = lambda t, g, c=(232, 224, 200), s=78, sp=9: lambda w, h: plate(w, h, g, [(t, SERIF(s), c, 0.52, sp)], chips=0.4, dirt=0.4)
    reg = lambda t: lambda w, h: plate(w, h, (18, 20, 22), [(t, FUT(66), (230, 226, 210), 0.52, 6)], chips=0.6, dirt=0.5)
    wc = lambda t: lambda w, h: plate(w, h, (30, 40, 56), [(t, FUT(44), GILT, 0.52, 4)], GILT, 0.1, 0.2, 3)

    def ferry_board(w, h):
        im = Image.new("RGB", (w, h), (228, 222, 204)); d = ImageDraw.Draw(im); d.rectangle([0, 0, w - 1, h - 1], outline=NAVY, width=13)
        middle(d, w * 0.41, h * 0.51, "FERRY", FUT(126), NAVY, 18)
        x, y = w * 0.80, h * 0.5
        d.rectangle([x - 34, y - 11, x + 50, y + 11], fill=NAVY); d.polygon([(x + 40, y - 40), (x + 94, y), (x + 40, y + 40)], fill=NAVY)
        return aged(im, 0.7, 0.6)

    PAINT = dict(
        quay=dict(bakery=old_sign((0, 0, 2048, 220)), ring=ring, board=board, menu=menu, tides=tideboard, gauge=gauge, net=cut_net,
                  plaice=lambda w, h: plate(w, h, (26, 58, 72), [("THE PLAICE HOLDER", FUT(92), (236, 214, 150), 0.52, 8)], (236, 214, 150), 0.6, 0.5), fry=lambda w, h: plate(w, h, (150, 34, 28), [("FISH & CHIPS", FUT(62), (240, 232, 210), 0.38, 3), ("since the last one burned down", SERIF(28), (240, 232, 210), 0.74, 0)], (240, 232, 210), 0.6, 0.5),
                  master=lambda w, h: plate(w, h, (228, 222, 204), [("HARBOUR MASTER", FUT(76), NAVY, 0.52, 4)], NAVY, 0.6, 0.6), ferry=ferry_board,
                  n_patience=name("PATIENCE", (16, 44, 38)), n_stubborn=name("STUBBORN", (96, 26, 22)), n_second=name("SECOND WIND", (24, 40, 70), s=68, sp=5), n_margin=name("MARGIN OF ERROR", (30, 32, 34), s=58, sp=3), r_8=reg("HB 8"), r_41=reg("HB 41"), r_117=reg("HB 117"), save=save,
                  closed=old_sign((0, 630, 400, 900)), fresh=old_sign((840, 630, 1540, 900)), vale=old_sign((420, 630, 820, 780)),
                  shut=lambda w, h: plate(w, h, (240, 234, 218), [("SHUT", FUT(80), RED, 0.36, 8), ("try the chowder place", HAND(27), (28, 44, 96), 0.76, 0)], RED, 0, 0.3), knock=lambda w, h: plate(w, h, (232, 228, 212), [("KNOCK", FUT(60), NAVY, 0.30, 5), ("then knock again,", HAND(30), INK, 0.62, 0), ("he is deaf", HAND(30), INK, 0.80, 0)], None, 0.1, 0.4),
                  deep=deep, slip=lambda w, h: plate(w, h, (226, 178, 40), [("SLIPPERY", FUT(50), (16, 16, 16), 0.34, 3), ("WHEN WET", FUT(44), (16, 16, 16), 0.68, 3)], None, 0.8, 0.7), paper=paper,
                  netstore=lambda w, h: plate(w, h, (22, 30, 28), [("NET STORE  No. 3", FUT(62), (206, 196, 168), 0.52, 3)], None, 0.9, 0.8), c_rope=rope, c_netgreen=lambda w, h: heap(w, h, (0.16, 0.36, 0.28)), c_netrust=lambda w, h: heap(w, h, (0.60, 0.25, 0.12)), c_rubber=lambda w, h: flat(w, h, (0.11, 0.11, 0.115)),
                  c_bread=lambda w, h: flat(w, h, (0.60, 0.40, 0.21), 0.08, 0.2), c_brass=lambda w, h: flat(w, h, (0.72, 0.54, 0.27)), c_trap=lambda w, h: flat(w, h, (0.42, 0.38, 0.16)), c_dark=lambda w, h: flat(w, h, (0.055, 0.055, 0.06)), c_float=lambda w, h: flat(w, h, (0.80, 0.34, 0.12)), c_fish=fish),
        ferry=dict(route=route, timetable=timetable, fares=fares, boats=lambda w, h: plate(w, h, NAVY, [("TO THE BOATS", FUT(104), (240, 232, 210), 0.52, 14)], GILT, 0.4, 0.4), company=lambda w, h: plate(w, h, (26, 36, 60), [("HARBOUR FERRY COMPANY", FUT(68), GILT, 0.52, 8)], None, 0.3, 0.4),
                   tickets=lambda w, h: plate(w, h, (122, 26, 26), [("TICKETS", FUT(96), (240, 226, 190), 0.52, 14)], (240, 226, 190), 0.4, 0.4), taxis=lambda w, h: plate(w, h, (228, 180, 44), [("TAXIS", FUT(94), (18, 18, 18), 0.52, 10)], (18, 18, 18), 0.5, 0.5),
                   name=name("KITTIWAKE", (232, 226, 208), NAVY, 100, 20), port=name("HARBOUR FERRY COMPANY", (22, 30, 46), GILT, 44, 3), waiting=lambda w, h: plate(w, h, NAVY, [("WAITING ROOM", FUT(74), (240, 232, 210), 0.52, 6)], None, 0.3, 0.3),
                   gone=lambda w, h: plate(w, h, (240, 234, 218), [("LAST BOAT", FUT(52), RED, 0.28, 3), ("HAS GONE", FUT(52), RED, 0.54, 3), ("probably", HAND(34), (28, 44, 96), 0.82, 0)], RED, 0, 0.25), noentry=lambda w, h: plate(w, h, (236, 232, 220), [("CREW ONLY", FUT(56), RED, 0.34, 4), ("yes, you too", TYPE(28), INK, 0.72, 0)], RED, 0.5, 0.5),
                   vests=lambda w, h: plate(w, h, (232, 228, 212), [("LIFEJACKETS", FUT(52), RED, 0.52, 4)], RED, 0.4, 0.4, 4), ladies=wc("LADIES"), gents=wc("GENTLEMEN"), crew=wc("OFFICE"), pax=lambda w, h: plate(w, h, (232, 228, 212), [("180 PASSENGERS", FUT(44), NAVY, 0.34, 2), ("or 12 with bicycles", TYPE(26), INK, 0.70, 0)], NAVY, 0.2, 0.4, 4),
                   ring=ring, save=save, deep=deep, view=lambda w, h: plate(w, h, (34, 60, 48), [("THE VIEW", FUT(34), PAPER, 0.32, 2), ("25c", FUT(44), GILT, 0.68, 2)], PAPER, 0.3, 0.4, 3), gate=lambda w, h: plate(w, h, (232, 228, 212), [("GATE", FUT(38), NAVY, 0.28, 4), ("1", FUT(56), NAVY, 0.68, 0)], NAVY, 0.4, 0.4, 4),
                   floor=tiles, teak=teak, mess=mess, ticketrow=lambda w, h: plate(w, h, (220, 210, 184), [("PLEASE QUEUE", FUT(38), INK, 0.33, 3), ("all of you, in one line", TYPE(24), INK, 0.70, 0)], None, 0, 0.3), clockface=clockface, c_rope=rope, c_rubber=lambda w, h: flat(w, h, (0.11, 0.11, 0.115)), c_dark=lambda w, h: flat(w, h, (0.055, 0.055, 0.06)), c_seat=seat,
                   c_brass=lambda w, h: flat(w, h, (0.72, 0.54, 0.27)), c_deckgreen=lambda w, h: aged(flat(w, h, (0.17, 0.27, 0.23), 0.08, 0.15), 0.6, 0.4), c_funnel=lambda w, h: aged(flat(w, h, (0.62, 0.14, 0.09)), 0.3, 0.5)))
    for sheet in sys.argv[1:] or list(CELLS):
        im = Image.new("RGBA", (2048, 2048), (40, 38, 34, 255))
        for n, (x, y, w, h) in WHERE[sheet].items():
            p = PAINT[sheet][n](w, h).convert("RGBA")
            assert p.size == (w, h), (n, p.size)
            im.paste(p, (x, y))
        im.save(ROOT / f"art/city_{sheet}.png")
        print(sheet, len(WHERE[sheet]), "pictures")
