#!/usr/bin/env python3
"""The two phones as things, and the pictures and large letters of their pages.

Usage: tools/cook_phone.py [/path/to/game3d]
Writes build/content/phone.bin, read by src/phone.inl (the meshes of
phones/make.py) and phone.art, read by src/story_ui.cpp.
"""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'build/input/game3d'
PHONE = GAME / 'packs/marlow/phone'
OUT = ROOT / 'build/content'
FACES = Path(matplotlib.get_data_path()) / 'fonts/ttf'
W, H = 172, 373.4                       # the glass in points
CHARS = ''.join(chr(i) for i in range(32, 127)) + '’‘“”–—…·•éÉàñ'


def write(name, data):
    scratch = OUT / (name + '.tmp')
    scratch.write_bytes(data)
    scratch.replace(OUT / name)
    print(f'{name}: {len(data):,} bytes')


def meshes():
    raw, at, out = (PHONE / 'held.bin').read_bytes(), 4, bytearray(b'JPH1')
    count, = struct.unpack_from('<I', raw)
    found = {}
    for _ in range(count):
        name = raw[at:at + 8].split(b'\0')[0].decode()
        v, i = struct.unpack_from('<2I', raw, at + 8)
        at += 16
        # p, 0, n, 0, uv, kind, sky: the two blanks are Swift's own padding
        p = np.frombuffer(raw, '<f4', v * 12, at).reshape(-1, 12)
        at += v * 48
        ids = np.frombuffer(raw, '<u4', i, at)
        at += i * 4
        assert ids.max() < v and i % 3 == 0 and np.isfinite(p).all()
        found[name] = p[:, [0, 1, 2, 4, 5, 6, 8, 9, 10, 11]], ids
    assert at == len(raw)
    for name in ('jules', 'maya', 'cradle'):
        v, i = found[name]
        out += struct.pack('<2I', len(v), len(i)) + v.astype('<f4').tobytes() + i.astype('<u4').tobytes()
        print(f'  {name}: {len(v):,} points, {len(i) // 3:,} triangles')
    write('phone.bin', bytes(out))


def picture(name):
    with tempfile.TemporaryDirectory() as d:
        png = Path(d) / 'a.png'
        subprocess.run(['sips', '-s', 'format', 'png', PHONE / f'{name}.heic', '--out', png], stdout=subprocess.DEVNULL, check=True)
        return ImageOps.exif_transpose(Image.open(png)).convert('RGBA')


def cut(im, w, h, focus=(.5, .5), zoom=1.0):
    """What a frame of w by h shows of a picture that fills it."""
    k = max(w / im.width, h / im.height)
    pw, ph = im.width * k, im.height * k
    x, y = (pw - w) * focus[0], (ph - h) * focus[1]
    if zoom != 1:
        x, y, w, h = x + w * (1 - 1 / zoom) / 2, y + h * (1 - 1 / zoom) / 2, w / zoom, h / zoom
    return (max(0, x / k), max(0, y / k), min(im.width, (x + w) / k), min(im.height, (y + h) / k))


# Signs, drawn where the heavy face has room: from the middle, one is the height of the letters beside them.
SIGNS = 'call hang receiver dial person reels speaker wheel chat backspace play next previous'.split()


def sign(name):
    k = 16 * 52                         # dots to one, sixteen times the sheet
    im = Image.new('L', (64 * 16, 80 * 16))
    pen = ImageDraw.Draw(im)
    X = lambda x, y: (512 + x * k, 640 + y * k)

    def disk(x, y, r, ry=None, on=255):
        pen.ellipse([*X(x - r, y - (ry or r)), *X(x + r, y + (ry or r))], fill=on)

    def way(points, w, on=255):         # a stroke with round ends; w may change along it
        for i in range(len(points) - 1):
            (a, b), (c, d) = points[i:i + 2]
            n = max(2, int(np.hypot(c - a, d - b) * k / 6))
            for t in np.linspace(0, 1, n):
                r = (w[i] + (w[i + 1] - w[i]) * t if isinstance(w, list) else w) / 2
                disk(a + (c - a) * t, b + (d - b) * t, r, on=on)

    def bend(a, b, c, n=24):
        return [tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * b[i] + t * t * c[i] for i in (0, 1)) for t in np.linspace(0, 1, n)]

    def poly(points, r=0.0, on=255):
        pen.polygon([X(*p) for p in points], fill=on)
        if r:
            way([*points, points[0]], 2 * r, on)

    def handset(turn, size, at=(0, 0)):
        # the ear above, the mouth below, the bow to the lower left
        q, u = np.cos(turn) * size, np.sin(turn) * size
        P = lambda x, y: (at[0] + x * q - y * u, at[1] + x * u + y * q)
        bow = bend((-.255, -.24), (-.225, .225), (.24, .255))
        way([P(*p) for p in bow], [(.155 + .05 * np.sin(np.pi * i / 23)) * size for i in range(24)])
        for s in (0, 1):
            pad = [(-.345, -.30), (-.28, -.345), (-.235, -.335), (-.155, -.19), (-.17, -.14), (-.25, -.07), (-.33, -.09)]
            poly([P(*(p if not s else (-p[1], -p[0]))) for p in pad], .05 * size)

    if name == 'call':
        handset(0, 1.0)
    elif name == 'hang':
        handset(np.radians(135), 1.0, (0, .05))
    elif name == 'receiver':            # an old one, lying across, on the app
        bow = [(14 / 44 * np.cos(a), 7 / 44 + 14 / 44 * np.sin(a)) for a in np.radians(np.linspace(205, 335, 40))]
        way(bow, 5.4 / 44)
        for s in (-1, 1):
            a = s * np.radians(14)
            q, u = np.cos(a), np.sin(a)
            hx, hy, r = 5 / 44, 4 / 44, 2.6 / 44
            poly([(s * 12.4 / 44 + x * q - y * u, 4.6 / 44 + x * u + y * q) for x, y in ((-hx + r, -hy + r), (hx - r, -hy + r), (hx - r, hy - r), (-hx + r, hy - r))], r)
    elif name == 'dial':
        disk(0, 0, .443)
        way([(0, -.27), (0, .015), (-.2, .015)], .075, 0)
    elif name == 'person':
        disk(0, -.215, .172, .185)
        way([(-.325, .335), (.325, .335)], .09)
        pen.chord([*X(-.37, .045), *X(.37, .66)], 180, 360, fill=255)
        poly([(-.3, .3), (.3, .3), (.3, .335), (-.3, .335)])
    elif name == 'reels':
        for s in (-1, 1):
            disk(s * .312, 0, .236)
            disk(s * .312, 0, .170, on=0)
        way([(-.312, .203), (.312, .203)], .066)
    elif name == 'speaker':
        poly([(-.42, -.11), (-.27, -.11), (-.1, -.26), (-.1, .26), (-.27, .11), (-.42, .11)], .035)
        for r in (.17, .31, .45):
            way([(-.08 + r * np.cos(a), r * np.sin(a)) for a in np.radians(np.linspace(-40, 40, 24))], .07)
    elif name == 'wheel':
        disk(0, 0, .47)
        disk(0, 0, .385, on=0)
        way([(-.4, -.03), (.4, -.03)], .075)
        way([(0, 0), (0, .4)], .075)
        disk(0, 0, .13)
    elif name == 'chat':
        n = np.linspace(0, 2 * np.pi, 120)
        poly([(.44 * np.sign(np.cos(a)) * abs(np.cos(a)) ** .85, -.045 + .33 * np.sign(np.sin(a)) * abs(np.sin(a)) ** .85) for a in n])
        poly([(-.33, .12), (-.36, .34), (-.1, .2)], .02)
    elif name == 'backspace':
        way([(-.4, 0), (-.16, -.27), (.38, -.27), (.38, .27), (-.16, .27), (-.4, 0)], .08)
        way([(-.02, -.1), (.18, .1)], .08)
        way([(-.02, .1), (.18, -.1)], .08)
    elif name == 'play':
        poly([(-.27, -.35), (.37, 0), (-.27, .35)], .05)
    elif name in ('next', 'previous'):
        s = 1 if name == 'next' else -1
        poly([(s * -.4, -.3), (s * .17, 0), (s * -.4, .3)], .045)
        way([(s * .35, -.27), (s * .35, .27)], .16)
    return im.resize((64, 80), Image.Resampling.LANCZOS)


def art():
    # Letters: a true bold, and the numbers of a large clock.
    sheet = Image.new('L', (2048, 512))
    ink = ImageDraw.Draw(sheet)
    bold = FACES / 'DejaVuSans-Bold.ttf'
    face = ImageFont.truetype(str(bold), 52)
    for n, c in enumerate(CHARS):
        ink.text((n % 32 * 64 + 5, n // 32 * 80 + 55), c, fill=255, font=face, anchor='ls')
    for n, name in enumerate(SIGNS, len(CHARS)):
        sheet.paste(sign(name), (n % 32 * 64, n // 32 * 80))
    heavy = [face.getlength(c) for c in CHARS] + [0] * (128 - len(CHARS))
    big = ImageFont.truetype(str(bold), 210)
    for n, c in enumerate('0123456789:'):
        ink.text((n * 180 + 8, 320 + 170), c, fill=255, font=big, anchor='ls')
    clock = [big.getlength(c) for c in '0123456789:']

    # The album: src/story_ui.cpp has the same places (Rect album[]).
    album = Image.new('RGBA', (2048, 1536), (0, 0, 0, 255))
    pics = {n: picture(n) for n in ('birthday', 'park', 'maya', 'sam')}
    L = Image.Resampling.LANCZOS
    for i, (name, focus) in enumerate((('birthday', (.5, .5)), ('park', (.42, .4)))):
        im = pics[name]
        album.paste(im.resize((704, 1528), L, box=cut(im, W, H, focus)), (4 + i * 712, 4))
        # The home screen has the same picture out of focus: forty dots high, drawn large.
        small = im.copy()
        small.thumbnail((40, 40), L)
        blur = small.resize((160, 347), Image.Resampling.BILINEAR, box=cut(small, W, H, zoom=1.12))
        album.paste(blur, (1428 + i * 168, 1000))
    for i, name in enumerate(('maya', 'sam')):
        im = pics[name]
        side = min(im.size)
        x, y = (im.width - side) / 2, (im.height - side) / 2
        album.paste(im.resize((488, 488), L, box=(x, y, x + side, y + side)), (1428, 4 + i * 496))
    write('phone.art', struct.pack('<139f', *heavy, *clock) + sheet.tobytes() + album.tobytes())


meshes()
art()
