"""From the kept light of each room (build/rooms_atlas/cell_NN.npy) to art/city_rooms.png: exposure, white, a soft shoulder.

  python3 city/rooms_develop.py               the atlas
  python3 city/rooms_develop.py test 3 9      build/rooms_atlas/test.png: cells seen square on, from 45 degrees to the left, and from the street below"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/rooms_atlas"
CELL = 512
WHITE = 5400     # lamps of this kelvin come out white; the city's own white is 4100, so rooms look a step cooler there than in the picture


def kelvin(k):
    t = k / 100
    r = 1 if t <= 66 else min(1, 1.292936 * (t - 60) ** -0.1332)
    g = min(1, max(0, 0.3900815 * math.log(t) - 0.6318414)) if t <= 66 else 1.1298908 * (t - 60) ** -0.0755
    b = 1 if t >= 66 else 0 if t <= 19 else 0.5432067 * math.log(t - 10) - 1.1962540
    return np.array([max(0, c) ** 2.2 for c in (r, g, b)])


def srgb(a):
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - 0.055)


def develop(a, key):
    g = 1 / kelvin(WHITE)
    a = a.astype(np.float32) * (g / g[1]) * np.array([1.0, 0.96, 1.0])
    l = a @ np.array([0.2126, 0.7152, 0.0722])
    walls = l[40:360]                                   # ceiling, walls, the tops of the furniture
    a = a * key / np.percentile(walls, 62)
    a = np.maximum(a, 0) + 0.0012 * np.array([0.8, 0.9, 1.1])   # a little air, so that dark corners are dark and not holes
    l = (a @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    a = l + (a - l) * 0.92
    fx, fy = np.meshgrid(np.fft.rfftfreq(a.shape[1]), np.fft.fftfreq(a.shape[0]))       # the glow a lens puts round a lamp
    d2 = fx * fx + fy * fy
    halo = np.stack([np.fft.irfft2(np.fft.rfft2(np.minimum(a[..., c], 6)) * sum(w * np.exp(-2 * (math.pi * r) ** 2 * d2) for r, w in ((3, 0.5), (12, 0.5))), s=a.shape[:2]) for c in range(3)], -1)
    a = np.maximum(a * 0.95 + halo * 0.05, 0)
    k = 0.45
    a = np.where(a > k, k + (1 - k) * (1 - np.exp(-(a - k) / (1 - k) * 0.8)), a)
    a = srgb(np.clip(a, 0, 1))
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")          # a touch of sharpness
    return np.clip(a + 0.25 * (a - (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4), 0, 1)


def atlas():
    notes = json.loads((OUT / "rooms.json").read_text())
    big = np.zeros((8 * CELL, 8 * CELL, 3), np.float32)
    for i, n in enumerate(notes):
        f = OUT / f"cell_{i:02d}.npy"
        if not f.exists():
            print("missing", i)
            continue
        a = develop(np.load(f), n["key"])
        if a.shape[0] != CELL:
            a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((CELL, CELL), Image.LANCZOS), np.float32) / 255
        r, c = divmod(i, 8)
        big[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = a
    big = big * 255 + np.random.default_rng(1).uniform(-0.5, 0.5, big.shape)
    im = Image.fromarray(np.clip(big + 0.5, 0, 255).astype(np.uint8))
    im.save(ROOT / "art/city_rooms.tmp.png")
    (ROOT / "art/city_rooms.tmp.png").replace(ROOT / "art/city_rooms.png")     # others are reading it
    im.resize((2048, 2048), Image.BOX).save(OUT / "small.png")
    print("atlas done")


def look(big, cell, px, yaw, pitch, w=1.0, h=0.75, u0=0.0, v0=0.0):
    """The box lookup the game does: a flat window, one eye direction for every pixel nearly (a far eye), the ray followed to a wall."""
    n, m = px, int(px * h / w)
    x, z = np.meshgrid((np.arange(n) + 0.5) / n * w + u0, 0.75 - v0 - (np.arange(m) + 0.5) / m * h)     # on the opening, metres of a room 1 wide
    far = 4.0
    eye = np.array([0.5 + far * math.sin(-yaw) * math.cos(pitch), -far * math.cos(yaw) * math.cos(pitch), 0.375 - far * math.sin(pitch)])
    d = np.stack([x - eye[0], 0 - eye[1] + 0 * x, z - eye[2]], -1)
    t = np.full(x.shape, 1e9)
    for k, p, lo, hi in ((0, x, 0, 1), (1, 0 * x, None, 1), (2, z, 0, 0.75)):
        q = d[..., k]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.minimum(t, np.where(q > 1e-6, (hi - p) / q, np.where((q < -1e-6) & (lo is not None), ((lo or 0) - p) / q, 1e9)))
    hx, hy, hz = x + d[..., 0] * t, d[..., 1] * t, z + d[..., 2] * t
    s = 1 / (1 + hy)                                     # the picture was taken from 1 in front
    u, v = 0.5 + (hx - 0.5) * s, 0.5 + (hz - 0.375) * s / 0.75
    r, c = divmod(cell, 8)
    a, b = np.clip(u * CELL - 0.5, 0, CELL - 1.001), np.clip((1 - v) * CELL - 0.5, 0, CELL - 1.001)
    i, j = a.astype(int), b.astype(int)
    fa, fb = (a - i)[..., None], (b - j)[..., None]
    q = big[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL].astype(np.float32)
    return (q[j, i] * (1 - fa) + q[j, i + 1] * fa) * (1 - fb) + (q[j + 1, i] * (1 - fa) + q[j + 1, i + 1] * fa) * fb


def test(cells, name="test"):
    big = np.asarray(Image.open(ROOT / "art/city_rooms.png").convert("RGB"))
    rows = []
    for c in cells:
        a = [look(big, c, 640, 0, 0), look(big, c, 640, math.radians(45), 0), look(big, c, 640, math.radians(20), math.radians(40))]
        a.append(look(big, c, 640, math.radians(-30), math.radians(25), 0.36, 0.42, 0.32, 0.08)[:480])       # a real window, 1.3 by 1.5 m
        a = [np.pad(q, ((0, 480 - q.shape[0]), (0, 8), (0, 0))) for q in a]
        rows.append(np.pad(np.concatenate(a, 1), ((0, 8), (0, 0), (0, 0))))
    Image.fromarray(np.concatenate(rows).astype(np.uint8)).save(OUT / f"{name}.png")
    print(OUT / f"{name}.png")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test([int(x) for x in sys.argv[2:]] or [0, 32])
    else:
        atlas()
