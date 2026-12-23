"""The grass of the hill, art/city_turf.png (2048 x 1024), twelve tufts, each half a metre wide.  /opt/miniconda3/bin/python3 city/blocks/_turf_art.py
From below: four of short wet turf (0.25 m), four with more straw in them (0.25 m), four of grass left to stand (0.5 m). city/sow.py puts it on the ground.
Its colour averages to that of the ground it grows from (Rough grass), dark at the foot and paler at the tips."""
import random
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt
ROOT = Path(__file__).resolve().parents[2]
W, S = 2048, 2
GREEN, STRAW = [(58, 66, 36), (50, 60, 32), (66, 70, 40), (44, 54, 30)], [(92, 86, 54), (80, 74, 44), (104, 98, 64)]


def tuft(seed, h, n, tall, straw, w, lean):
    """One tuft half a metre wide: thick in the middle, thin at the sides, the feet not in one line. Each blade bends, tapers, is dark below and pale above. Drawn from back to front."""
    r = random.Random(seed); X = 512; im = Image.new("RGBA", (X * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(n):
        g = max(-2.3, min(2.3, r.gauss(0, 1))); back = 1 - k / n; side = abs(g) / 2.3; x, y = X * S * (0.5 + 0.17 * g), h * S * (1.01 - 0.16 * r.random() ** 1.5 * (0.4 + side))
        a = r.gauss(0, lean) + 0.30 * g; L = h * S * tall * r.betavariate(3.2, 2.0) * (1 - 0.45 * side) * (1.0 if r.random() < 0.94 else 1.2); L = min(L, y * 0.97)
        b = r.gauss(0, 0.8) + a * 0.9; c = np.array(r.choice(STRAW if r.random() < straw else GREEN), float) * r.uniform(0.70, 1.28) * (1 - 0.35 * back); m = 7; ww = w * S * r.uniform(0.6, 1.3)
        p = [(x, y)]; t = a
        for i in range(m):
            x += np.sin(t) * L / m; y -= np.cos(t) * L / m; t += b / m; p.append((min(max(x, 4), X * S - 4), y))
        for i in range(m):
            u = (i + 0.5) / m; q = tuple(int(v) for v in np.clip(c * (0.34 + 0.86 * u ** 0.8), 0, 255)); w0, w1 = ww * (1 - (i / m) ** 1.6), ww * (1 - ((i + 1) / m) ** 1.6) + 0.6
            (x0, y0), (x1, y1) = p[i], p[i + 1]; d.polygon([(x0 - w0, y0), (x0 + w0, y0), (x1 + w1, y1), (x1 - w1, y1)], fill=(*q, 255))
    a = np.asarray(im.resize((X, h), Image.BOX), np.float32); q = np.asarray(im, np.float32).reshape(h, S, X, S, 4); f = (q[..., :3] * q[..., 3:]).sum((1, 3)) / np.maximum(q[..., 3:].sum((1, 3)), 1)
    i = distance_transform_edt(a[..., 3] < 60, return_distances=False, return_indices=True)
    return np.dstack([f[i[0], i[1]], a[..., 3]])


if __name__ == "__main__":
    row = lambda h, n, tall, straw, w, lean, s0: np.concatenate([tuft(s0 + i, h, n, tall, straw * (0.6 + 0.27 * i), w, lean) for i in range(4)], 1)
    out = np.concatenate([row(512, 210, 0.94, 0.62, 4.6, 0.20, 40), row(256, 210, 0.92, 0.45, 3.8, 0.34, 50), row(256, 230, 0.90, 0.13, 4.0, 0.34, 60)])
    lin = lambda c: (c / 255) ** 2.2
    for y0, y1 in ((0, 512), (512, 768), (768, 1024)):
        k = out[y0:y1, :, 3] > 127; print("covers", round(float(k.mean()), 2), "average, linear", lin(out[y0:y1, :, :3][k]).mean(0).round(4))
    Image.fromarray(np.uint8(np.clip(out, 0, 255)), "RGBA").save(ROOT / "art/city_turf.png", optimize=True)
