#!/usr/bin/env python3
"""build/content/city.font: the letters and little pictures of the maps.

Three alphabets (sans, a heavier sans, the serif) and every sign, as white masks
on one sheet. The signs of the places are read from the native game's own
drawings in game3d/city/MapViews.swift. On Apple systems src/hud.cpp puts the
system's letters in the places of the two sans alphabets.

  'SGN1', u32 width, height, count, then per cell 8 floats: x y w h (pixels), the pen's
  place in the cell, its step, and the size it was drawn at; then width*height bytes.
"""
import math
import re
import struct
from pathlib import Path

import matplotlib
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT.parent/'game3d'
SIDE = 2048
FINE = 4                                                    # drawn this much larger first
EXTRA = '’'

# In the language of CityGlyph.art, on the same 24-point square, with a Q for
# a curve: x y, control x y, x y. The order is that of `Sign` in src/hud.cpp.
CAR = 'P 2 15.2 2.4 12.6 6 11.2 9 7.4 14.6 7.2 18.4 10.8 21.6 12 22.2 15.4 21.4 16.4 2.8 16.4; '
OWN = [
    ('left', 'S 2.4 19.5 19.5 19.5 9.4 5.5 9.4; S 2.4 9.6 4.6 4.8 9.4 9.6 14.2'),
    ('right', 'S 2.4 4.5 19.5 4.5 9.4 18.5 9.4; S 2.4 14.4 4.6 19.2 9.4 14.4 14.2'),
    ('up', 'S 2.4 12 21 12 4; S 2.4 6.2 9.6 12 3.6 17.8 9.6'),
    ('round', 'A 2.4 12 9 5.6 180 360; S 2.4 17.6 9 17.6 20; S 2.4 12.8 15.6 17.6 20.4 22.4 15.6; S 2.4 6.4 9 6.4 14'),
    ('there', 'O 12 7.4 4.6; -O 12 7.4 1.7; S 1.9 12 11 12 18; A 1.8 12 18 7 -52 232'),
    ('close', 'S 1.9 5.4 5.4 18.6 18.6; S 1.9 18.6 5.4 5.4 18.6'),
    ('back', 'S 2.6 15 4 7.4 12 15 20'),
    ('car', CAR + '-O 7 16.4 3.1; -O 17.2 16.4 3.1; O 7 16.4 2.1; O 17.2 16.4 2.1'),
    ('saloon', 'S 1.5 2.2 15.8 2.4 12.8 6 11.6 9 7.8 14.8 7.6 18.4 11.2 21.4 12.4 22 15.8 20.4 15.8; S 1.5 4 15.8 2.2 15.8; '
               'S 1.5 10 15.8 14.2 15.8; O 7 16 3; -O 7 16 1.5; O 17.4 16 3; -O 17.4 16 1.5'),
    ('disc', 'O 12 12 12'),
    ('glow', ''), ('arrow', ''), ('arrow.edge', ''), ('pin', ''), ('pin.edge', ''), ('pip', ''), ('pip.edge', ''),
    ('white', 'R -4 -4 32 32'),
]


def curve(a, c, b, n=24):
    return [((1-t)**2*a[0] + 2*t*(1-t)*c[0] + t*t*b[0], (1-t)**2*a[1] + 2*t*(1-t)*c[1] + t*t*b[1])
            for t in (i/n for i in range(n + 1))]


def arc(x, y, r, a, b, n=64):
    return [(x + r*math.cos(a + (b-a)*i/n), y + r*math.sin(a + (b-a)*i/n)) for i in range(n + 1)]


class Pen:
    """A square of 32 points, the 24 of the drawing in its middle."""
    def __init__(self, cell):
        self.k = cell*FINE/32
        self.cell = cell
        self.image = Image.new('L', (cell*FINE, cell*FINE))
        self.draw = ImageDraw.Draw(self.image)

    def at(self, p):
        return [((x + 4)*self.k, (y + 4)*self.k) for x, y in p]

    def fill(self, p, ink=255):
        self.draw.polygon(self.at(p), fill=ink)

    def oval(self, x0, y0, x1, y1, ink=255):
        (a, b), (c, d) = self.at([(x0, y0), (x1, y1)])
        self.draw.ellipse((a, b, c, d), fill=ink)

    def stroke(self, p, width, ink=255):
        q, r = self.at(p), width*self.k/2
        for (ax, ay), (bx, by) in zip(q, q[1:]):
            n = max(1e-6, math.hypot(bx-ax, by-ay))
            x, y = (by-ay)/n*r, (ax-bx)/n*r
            self.draw.polygon([(ax+x, ay+y), (bx+x, by+y), (bx-x, by-y), (ax-x, ay-y)], fill=ink)
        for x, y in q:
            self.draw.ellipse((x-r, y-r, x+r, y+r), fill=ink)

    def art(self, words):
        for part in filter(None, words.split('; ')):
            ink = 0 if part[0] == '-' else 255
            kind, *n = part.lstrip('-').split()
            n = [float(v) for v in n]
            pairs = list(zip(n[1::2], n[2::2]))
            if kind == 'R':
                self.fill([(n[0], n[1]), (n[0]+n[2], n[1]), (n[0]+n[2], n[1]+n[3]), (n[0], n[1]+n[3])], ink)
            elif kind == 'B':
                (a, b), (c, d) = self.at([(n[0], n[1]), (n[0]+n[2], n[1]+n[3])])
                self.draw.rounded_rectangle((a, b, c, d), n[4]*self.k, fill=ink)
            elif kind == 'O':
                self.oval(n[0]-n[2], n[1]-n[2], n[0]+n[2], n[1]+n[2], ink)
            elif kind == 'E':
                self.oval(n[0], n[1], n[0]+n[2], n[1]+n[3], ink)
            elif kind == 'P':
                self.fill(list(zip(n[::2], n[1::2])), ink)
            elif kind == 'S':
                self.stroke(pairs, n[0], ink)
            elif kind == 'A':
                self.stroke(arc(n[1], n[2], n[3], math.radians(n[4]), math.radians(n[5])), n[0], ink)
            elif kind == 'W':
                self.stroke([(x, n[1] + 1.5*math.sin(x)) for x in (2.5 + i*.475 for i in range(41))], n[0], ink)
            else:
                raise ValueError(f'Unknown stroke in {words}')

    def done(self):
        return self.image.resize((self.cell, self.cell), Image.BOX)


def special(name, cell):
    """CityInk.arrow, CityInk.pin and MiniMap.pip: a body, and the dark edge under or over it."""
    pen = Pen(cell)
    kind, _, edge = name.partition('.')
    if kind == 'glow':                                      # a shadow with no edge at all
        k = cell
        out = Image.new('L', (k, k))
        out.putdata([int(255*max(0., 1 - math.hypot(x + .5 - k/2, y + .5 - k/2)/(k*.375))**1.6) for y in range(k) for x in range(k)])
        return out
    if kind == 'arrow':
        shape = [(12, 2.4)] + curve((20, 20.6), (12, 13.6), (4, 20.6))
        if not edge:
            pen.fill(shape)
            return pen.done()
        pen.fill(shape)
        pen.stroke(shape + shape[:1], 3.4)
        halo = pen.image.filter(ImageFilter.GaussianBlur(1.5*pen.k)).point(lambda v: int(v*.8))
        pen.image = ImageChops.lighter(pen.image, halo)
        return pen.done()
    if kind == 'pin':                                       # 38 high; the point is at the bottom middle
        u, w = 24/38, 38*.76
        R = w/2 - 1.2
        m, a, b = (w/2, R + 1.2), .84*math.pi, 2.16*math.pi
        shape = arc(*m, R, a, b)
        shape += curve(shape[-1], (w/2 + R*.42, 38*.76), (w/2, 36.6)) + curve((w/2, 36.6), (w/2 - R*.42, 38*.76), shape[0])
        line, dot = 1.8, R*.36
    else:                                                   # 18 by 24, looking up
        u, w = 1, 18
        m = (9, 12)
        shape = [(9, .8), (13.8, 8)] + arc(9, 12, 6.2, -.69, math.pi + .69)
        line, dot = 1.6, 0
    move = lambda p: [((x - w/2)*u + 12, y*u) for x, y in p]
    if not edge:
        pen.fill(move(shape))
        return pen.done()
    pen.stroke(move(shape + shape[:1]), line*u)
    if dot:
        pen.oval(12 - dot*u, (m[1] - dot)*u, 12 + dot*u, (m[1] + dot)*u)
    return pen.done()


def main():
    faces = Path(matplotlib.get_data_path())/'fonts/ttf'
    alphabets = [(faces/'DejaVuSans.ttf', 56, 80, 84), (faces/'DejaVuSans-Bold.ttf', 56, 80, 84),
                 (GAME/'Phone/PhoneAssets/InstrumentSerif-Regular.ttf', 104, 112, 144)]
    sheet, cells = Image.new('L', (SIDE, SIDE)), []
    x = y = tall = 0

    def place(w, h):
        nonlocal x, y, tall
        if x + w > SIDE:
            x, y, tall = 0, y + tall, 0
        if y + h > SIDE:
            raise ValueError('The sheet is full')
        at = (x, y)
        x += w
        tall = max(tall, h)
        return at

    for path, size, wide, high in alphabets:
        font = ImageFont.truetype(str(path), size)
        for ch in [chr(c) for c in range(32, 127)] + [EXTRA]:
            step = font.getlength(ch)
            w = max(24, min(wide, math.ceil(step) + 20)) if path != alphabets[2][0] else max(32, math.ceil(step) + 24)
            w = wide if path != alphabets[2][0] else w      # the system's letters are other widths: leave them room
            ax, ay = place(w, high)
            pen, base = 10, round(high*.72)
            cell = Image.new('L', (w, high))
            ImageDraw.Draw(cell).text((pen, base), ch, font=font, fill=255, anchor='ls')
            sheet.paste(cell, (ax, ay))
            cells.append((ax, ay, w, high, pen, base, step, size))
    art = dict(re.findall(r'^\s+\.(\w+): "(.+)",$', (GAME/'city/MapViews.swift').read_text(), re.M))
    kinds = 'theatre quay ferry tower lookout hotel bus lighthouse cannery hospital gardens clock arcade market fair water fish'.split()
    if set(kinds) != set(art):
        raise ValueError('The places have other signs now')
    for name, words in [(k, art[k]) for k in kinds] + OWN:
        cell = 128
        if words:
            pen = Pen(cell)
            pen.art(words)
            image = pen.done()
        else:
            image = special(name, cell)
        ax, ay = place(cell, cell)
        sheet.paste(image, (ax, ay))
        cells.append((ax, ay, cell, cell, 0, 0, 0, 0))
    out = ROOT/'build/content/city.font'
    high = (y + tall + 15)//16*16
    sheet = sheet.crop((0, 0, SIDE, high))
    out.write_bytes(struct.pack('<4s3I', b'SGN1', SIDE, high, len(cells)) + b''.join(struct.pack('<8f', *c) for c in cells) + sheet.tobytes())
    print(f'city.font: {len(cells)} cells, {high} rows, {out.stat().st_size//1024} KB')
    return sheet


if __name__ == '__main__':
    import sys
    picture = main()
    if len(sys.argv) > 1:
        picture.save(sys.argv[1])
