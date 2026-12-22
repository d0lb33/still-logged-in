"""Surfaces and signs for the service alley: python3 art_alley.py [name...]. Writes art/alley_*.png and scans/own_alley_*/"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, zoom

ROOT = Path(__file__).resolve().parents[1]
ART, SCANS = ROOT / "art", ROOT / "scans"
F = "/System/Library/Fonts/Supplemental/"
rng = np.random.default_rng(912)


def font(name, size, index=0):
    for p in (F + name, "/System/Library/Fonts/" + name):
        if Path(p).exists():
            return ImageFont.truetype(p, size, index=index)
    raise SystemExit("no font " + name)


def noise(h, w, s):
    """Repeating noise with unit spread, s pixels across."""
    k = max(1, int(s / 6))
    while k > 1 and (h % k or w % k):
        k -= 1
    a = gaussian_filter(rng.normal(size=(h // k, w // k)), s / k, mode="wrap")
    if k > 1:
        a = zoom(np.pad(a, 3, mode="wrap"), k, order=1, grid_mode=True, mode="nearest")[3 * k:-3 * k, 3 * k:-3 * k]
        a = gaussian_filter(a, k * 0.7, mode="wrap")
    return ((a - a.mean()) / a.std()).astype(np.float32)


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def save(name, color, height, rough, metre):
    """color sRGB 0..1, height in metres, metre = pixels in a metre."""
    d = SCANS / ("own_alley_" + name)
    d.mkdir(exist_ok=True)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2 * metre
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2 * metre
    n = np.dstack([-dx, dy, np.ones_like(dx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    for k, a in (("color", color), ("normal", n * 0.5 + 0.5), ("rough", np.repeat(rough[..., None], 3, 2))):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / (k + ".jpg"), quality=95, subsampling=0)


def setts():
    """Granite setts, five metres square: every stone its own size, height and tilt, with rain standing wherever they have sunk."""
    N, T, rows = 4096, 5.0, 38
    m = N / T
    y, x = (np.mgrid[0:N, 0:N].astype(np.float32) + 0.5) / m
    x = x + 0.0012 * noise(N, N, 45) + 0.012 * noise(N, N, 420)
    y = y + 0.0010 * noise(N, N, 40) + 0.014 * noise(N, N, 500)
    x, y = x % T, y % T
    rh = T / rows
    r = np.minimum((y / rh).astype(int), rows - 1)
    sd, tilt, up, hue, light = (np.zeros((N, N), np.float32) for _ in range(5))
    for k in range(rows):
        w = rng.uniform(0.13, 0.25, 40)
        w = w[: int(np.searchsorted(np.cumsum(w), T))]
        w *= T / w.sum()
        cut = np.concatenate([[0], np.cumsum(w)])
        q = r == k
        xs = (x[q] + 0.077 * k) % T
        n = len(w)
        c = np.clip(np.searchsorted(cut, xs, side="right") - 1, 0, n - 1)
        hx = w[c] / 2 - rng.uniform(0.003, 0.008, n)[c]
        hy = rh / 2 - rng.uniform(0.003, 0.008, n)[c]
        px, py = xs - (cut[c] + w[c] / 2), y[q] - (k + 0.5) * rh
        rad = rng.uniform(0.012, 0.030, n)[c]
        ax, ay = np.abs(px) - hx + rad, np.abs(py) - hy + rad
        sd[q] = np.hypot(np.maximum(ax, 0), np.maximum(ay, 0)) + np.minimum(np.maximum(ax, ay), 0) - rad
        tilt[q] = px * rng.normal(0, 0.022, n)[c] + py * rng.normal(0, 0.03, n)[c]
        up[q] = rng.normal(0, 0.0012, n)[c] - 0.006 * (rng.random(n) < 0.03)[c]
        hue[q], light[q] = rng.normal(0, 1, n)[c], rng.normal(0, 1, n)[c]
    sd += 0.0011 * noise(N, N, 9)
    face = np.clip(-sd / 0.024, 0, 1)
    dome = 1 - (1 - face) ** 2.6
    grit, pits, lump = noise(N, N, 1.3), noise(N, N, 4), noise(N, N, 22)
    h = dome * 0.011 + (tilt + up + lump * 0.0005 + np.minimum(pits, 0.4) * 0.0003 + grit * 0.00006) * step(face, 0, 0.7)
    h += (1 - step(face, 0, 0.3)) * (noise(N, N, 14) * 0.0009 + noise(N, N, 3) * 0.0004)
    # where it stands: broad hollows, and every joint
    broad = noise(N, N, 430) * 0.72 + noise(N, N, 150) * 0.40 + noise(N, N, 60) * 0.1
    level = 0.0070 + 0.0062 * broad
    deep = level - h
    pool = step(deep, -0.0004, 0.0008)
    top = gaussian_filter(np.where(deep > 0, level, h), 0.9, mode="wrap")
    # under water the only slope left is the skin of it
    skin = gaussian_filter(level, 30, mode="wrap") * 0.15
    top = np.where(deep > 0.0004, skin + (top - level), top - level + skin)
    speck = noise(N, N, 1.6)
    tone = 0.066 * np.exp(0.26 * light + 0.12 * speck + 0.08 * lump)
    c = tone[..., None] * np.array([1.02, 0.98, 0.93])
    c = c * (1 + hue[..., None] * np.array([0.10, 0.02, -0.08]))
    c = np.where((speck > 1.75)[..., None], c * 1.7, c)
    c = np.where((speck < -1.8)[..., None], c * 0.45, c)
    joint = 1 - step(face, 0.05, 0.42)
    moss = step(noise(N, N, 160) + 0.5 * noise(N, N, 20), 0.55, 1.5) * joint
    c = c * (1 - joint[..., None]) + joint[..., None] * np.array([0.022, 0.019, 0.015]) * (1 + 0.25 * grit[..., None])
    c = c * (1 - moss[..., None]) + moss[..., None] * np.array([0.030, 0.045, 0.012]) * (1 + 0.3 * pits[..., None])
    grime = step(noise(N, N, 240) + 0.4 * noise(N, N, 50), 0.1, 1.6)
    c = c * (1 - 0.42 * grime[..., None]) * (1 - 0.50 * pool)[..., None]
    silt = step(deep, 0.002, 0.012)[..., None]
    c = c * (1 - 0.75 * silt) + 0.75 * silt * np.array([0.022, 0.018, 0.014])
    film = np.clip(0.22 + 0.04 * noise(N, N, 9) + 0.05 * noise(N, N, 70) + 0.04 * light, 0.10, 0.45) + 0.08 * joint
    save("setts", srgb(c), top, film * (1 - pool) + 0.018 * pool, m * 0.85)


def canvas():
    """Awning canvas: two metres square, broad stripes gone the colour of tea, mildew, a seam."""
    N, T = 2048, 2.0
    m = N / T
    y, x = (np.mgrid[0:N, 0:N].astype(np.float32) + 0.5) / m
    s = (x + 0.0006 * noise(N, N, 5) + 0.004 * noise(N, N, 200)) % 0.5
    red = step(s, 0.0, 0.0025) * (1 - step(s, 0.25, 0.2525))
    weave = np.sin(2 * np.pi * x * 512 / T) * np.sin(2 * np.pi * y * 512 / T)
    slub = noise(N, N, 1) * 0.5 + noise(N, N, 3) * 0.5
    a, b = np.array([0.22, 0.035, 0.030]), np.array([0.44, 0.37, 0.25])
    c = b * (1 - red[..., None]) + a * red[..., None]
    fade = step(noise(N, N, 260), -1, 1.4)[..., None]
    c = c * (0.75 + 0.35 * fade) + 0.02 * fade
    mould = step(noise(N, N, 90) + 0.7 * noise(N, N, 14), 0.9, 2.4)[..., None]
    c = c * (1 - 0.75 * mould) + 0.75 * mould * np.array([0.03, 0.034, 0.022])
    run = gaussian_filter(rng.normal(size=(N, N)), (190, 5), mode="wrap")
    drip = step(run / run.std(), 0.6, 2.4)[..., None]
    c *= 1 - 0.45 * drip
    c *= 1 + 0.10 * weave[..., None] + 0.08 * slub[..., None]
    seam = np.exp(-((x % 1.0 - 0.5) / 0.004) ** 2)
    c *= (1 - 0.35 * np.exp(-((x % 1.0 - 0.514) / 0.003) ** 2))[..., None]
    save("canvas", srgb(c), 0.0002 * weave + 0.0002 * slub + 0.0012 * seam + 0.001 * noise(N, N, 60), np.clip(0.55 + 0.1 * noise(N, N, 80) - 0.2 * drip[..., 0], 0.2, 0.9), m)


def ticking():
    """Mattress ticking, soaked and long past saving."""
    N = 2048
    y, x = (np.mgrid[0:N, 0:N].astype(np.float32) + 0.5) / N
    s = (x + 0.0006 * noise(N, N, 4)) % 0.0625
    band = np.zeros((N, N))
    for at, w in ((0.012, 0.0035), (0.0175, 0.0008), (0.0065, 0.0008), (0.043, 0.0014), (0.047, 0.0008)):
        band = np.maximum(band, 1 - step(np.abs(s - at), w * 0.8, w * 1.1))
    weave = np.sin(2 * np.pi * (x + y) * 420) * 0.5
    c = np.array([0.27, 0.235, 0.175]) * (1 - band[..., None]) + np.array([0.045, 0.06, 0.10]) * band[..., None]
    c = c * (1 + 0.08 * weave[..., None] + 0.05 * noise(N, N, 1)[..., None])
    n = noise(N, N, 170) + 0.35 * noise(N, N, 40)
    for lo, hi, k in ((-0.6, 1.2, (0.66, 0.56, 0.42)), (0.50, 0.62, (0.86, 0.78, 0.66)), (0.6, 2.4, (0.62, 0.54, 0.44))):
        c = c * (1 - step(n, lo, hi)[..., None] * (1 - np.array(k)))
    save("ticking", srgb(c), 0.0001 * weave + 0.001 * noise(N, N, 26), np.clip(0.62 - 0.25 * step(n, 0.2, 1.2), 0, 1), N)


def card():
    """Corrugated board after two hours of rain: flutes showing through, print running, a strip of parcel tape."""
    N = 2048
    im = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(im)
    f = font("Futura.ttc", 120, 2)
    d.text((520, 420), "THIS WAY UP", font=f, fill=255, anchor="mm")
    for x in (250, 790):
        d.polygon([(x, 90), (x + 70, 180), (x + 28, 180), (x + 28, 300), (x - 28, 300), (x - 28, 180), (x - 70, 180)], fill=255)
    d.text((1450, 1300), "POPPING CORN", font=font("Futura.ttc", 150, 2), fill=255, anchor="mm")
    d.text((1450, 1450), "50 LB NET", font=font("Futura.ttc", 90, 0), fill=255, anchor="mm")
    d.rectangle([880, 1150, 2020, 1540], outline=255, width=12)
    ink = gaussian_filter(np.asarray(im, np.float32) / 255, 1.5) * step(noise(N, N, 6) + noise(N, N, 60), 1.6, -0.4) * 0.75
    y, x = (np.mgrid[0:N, 0:N].astype(np.float32) + 0.5) / N
    flute = np.sin(2 * np.pi * x * 150)
    fibre = gaussian_filter(rng.normal(size=(N, N)), (1.2, 5), mode="wrap")
    fibre /= fibre.std()
    wet = step(noise(N, N, 210) + 0.5 * noise(N, N, 45), -1.1, 0.5)[..., None]
    c = np.array([0.215, 0.130, 0.068]) * (1 + 0.07 * fibre + 0.035 * flute)[..., None]
    c = c * (1 - 0.62 * wet)
    c = c * (1 - ink[..., None]) + ink[..., None] * np.array([0.018, 0.020, 0.030])
    peel = step(noise(N, N, 75) + 0.3 * noise(N, N, 9), 1.75, 1.85)
    c = c * (1 - peel[..., None]) + peel[..., None] * np.array([0.085, 0.050, 0.026]) * (1 + 0.45 * flute)[..., None]
    strip = (np.abs(y - 0.455 + 0.002 * noise(N, N, 200)) < 0.026)[..., None]
    c = np.where(strip, c * 0.7 + np.array([0.05, 0.028, 0.012]), c)
    h = 0.00010 * flute * (0.35 + 1.6 * peel) + 0.00004 * fibre + 0.0012 * noise(N, N, 60) - 0.0006 * peel
    save("card", srgb(c), h, np.clip(0.75 - 0.45 * wet[..., 0] - 0.12 * strip[..., 0], 0.15, 1), N)


def ghost():
    """The sign on the flank, painted before anybody here was born. Three brick scans wide and high (4.8 m), so its courses meet the wall round it."""
    S, reps = 1024, 3
    N = S * reps
    src = SCANS / "brick_wall_10"
    pic = {k: np.asarray(Image.open(src / (k + ".jpg")).convert("RGB").resize((S, S), Image.LANCZOS), np.float32) / 255 for k in ("color", "normal", "rough")}
    flip = {k: np.tile(v[:, ::-1], (reps, reps, 1)).copy() for k, v in pic.items()}
    flip["normal"][..., 0] = 1 - flip["normal"][..., 0]
    brick = lin(flip["color"])
    brick *= np.array([0.105, 0.070, 0.052]) / brick.reshape(-1, 3).mean(0)
    im, paint = Image.new("RGB", (N, N), (0, 0, 0)), Image.new("L", (N, N), 0)
    d, p = ImageDraw.Draw(im), ImageDraw.Draw(paint)
    box = [150, 210, N - 150, N - 210]
    d.rectangle(box, fill=(26, 38, 52)), p.rectangle(box, fill=235)
    cream, red, gold = (214, 196, 158), (150, 40, 30), (190, 138, 60)
    for k, w in ((46, 16), (84, 6)):
        d.rectangle([box[0] + k, box[1] + k, box[2] - k, box[3] - k], outline=cream, width=w)

    def line(s, cy, size, fill, ix=2, space=0):
        t = font("Futura.ttc", size, ix)
        ws = [d.textlength(ch, font=t) + space for ch in s]
        x = (N - sum(ws) + space) / 2
        for ch, w in zip(s, ws):
            d.text((x, cy), ch, font=t, fill=fill, anchor="lm")
            x += w
    cx, cy = N // 2, 1180          # rising sun over the name, as on the lobby floor
    for k in range(13):
        a0, a1 = np.radians(180 + k * 180 / 13 + 2.5), np.radians(180 + (k + 1) * 180 / 13 - 2.5)
        R = 700 if k % 2 == 0 else 600
        d.polygon([(cx + q * np.cos(a), cy + q * np.sin(a)) for q, a in ((250, a0), (R, a0), (R, a1), (250, a1))], fill=red if k % 2 else gold)
    d.pieslice([cx - 215, cy - 215, cx + 215, cy + 215], 180, 360, fill=gold)
    line("THE", 1100, 120, (26, 38, 52), space=30)
    line("MARLOW", 1440, 455, cream, space=26)
    d.rectangle([420, 1735, N - 420, 1749], fill=gold)
    line("TALKING PICTURES", 1900, 205, cream, space=16)
    line("COOL AS THE SEA", 2175, 190, gold, space=14)
    line("MATINEES DAILY", 2425, 150, cream, space=20)
    line("ALL SEATS 25\u00a2", 2640, 130, cream, space=20)
    pc, mk = lin(np.asarray(im, np.float32) / 255), np.asarray(paint, np.float32) / 255
    # what ninety winters leave: gone from the brick faces, thicker in the joints, streaked, washed out from the top
    grey = gaussian_filter(flip["color"].mean(2), 1)
    grey = (grey - grey.mean()) / grey.std()
    yy = np.linspace(0, 1, N)[:, None]
    streak = gaussian_filter(rng.normal(size=(N, N)), (150, 4), mode="wrap")
    lost = noise(N, N, 260) * 0.55 + noise(N, N, 60) * 0.45 + noise(N, N, 10) * 0.32 + noise(N, N, 2.5) * 0.22 + 0.25 * grey
    lost = lost + 0.35 * streak / streak.std() + 0.7 * step(yy, 0.45, 0.0) - 0.3
    keep = (mk * (1 - step(lost, -1.0, 1.15)) * 0.85)[..., None]
    old = brick * (1 - keep) + (pc * 0.62 + 0.03) * (0.62 + 0.4 * brick / brick.mean()) * keep
    d_ = SCANS / "own_alley_ghost"
    d_.mkdir(exist_ok=True)
    for k, a in (("color", srgb(old)), ("normal", flip["normal"]), ("rough", flip["rough"] * (1 - 0.12 * keep))):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d_ / (k + ".jpg"), quality=94)


CREAM = (0.60, 0.47, 0.30)   # linear: the van's paint, matched in rooms/alley_van.py


def van():
    """The side of the van, by a sign painter who was paid in cake. 1.98 m by 0.66 m."""
    W, H, k = 2048, 683, 2
    im = Image.new("RGB", (W * k, H * k), tuple(int(v * 255 + 0.5) for v in srgb(np.array(CREAM))))
    d = ImageDraw.Draw(im)
    pink, dark, blue = (168, 58, 74), (74, 24, 32), (62, 104, 112)

    def spaced(s, x, y, f, fill, gap):
        for ch in s:
            d.text((x, y), ch, font=f, fill=fill, anchor="lm")
            x += d.textlength(ch, font=f) + gap
        return x
    big, cap = font("SignPainter.ttc", 330 * k), font("Futura.ttc", 150 * k, 2)
    for o, fill, f2 in ((9, (104, 66, 46), (120, 82, 58)), (0, pink, dark)):
        d.text(((440 + o) * k, (215 + o) * k), "MICK\u2019S", font=big, fill=fill, anchor="mm")
        spaced("CAKE RUN", (860 + o * 0.7) * k, (240 + o * 0.7) * k, cap, f2, 9 * k)
    d.line([(110 * k, 432 * k), (1690 * k, 432 * k)], fill=pink, width=7 * k)
    d.line([(110 * k, 447 * k), (1690 * k, 447 * k)], fill=dark, width=2 * k)
    spaced("BIRTHDAYS   \u2022   WEDDINGS   \u2022   SORRY I FORGOT", 130 * k, 530 * k, font("Futura.ttc", 58 * k, 0), blue, 4 * k)
    x0, y0 = 1845 * k, 440 * k
    top = y0
    for w, h, f in ((230, 92, pink), (164, 78, (226, 178, 168)), (100, 64, pink)):
        top -= h * k
        d.rounded_rectangle([x0 - w * k // 2, top, x0 + w * k // 2, top + h * k], 12 * k, fill=f, outline=dark, width=4 * k)
        n = round(w / 26)
        for q in range(n):
            c = x0 - w * k / 2 + (q + 0.5) * w * k / n
            r = w * k / n / 2
            d.pieslice([c - r, top - r * 0.6, c + r, top + r * 1.6], 0, 180, fill=(238, 222, 196))
    d.rectangle([x0 - 5 * k, top - 58 * k, x0 + 5 * k, top - 2 * k], fill=blue)
    d.polygon([(x0, top - 100 * k), (x0 - 11 * k, top - 72 * k), (x0, top - 58 * k), (x0 + 11 * k, top - 72 * k)], fill=(206, 130, 40))
    im = im.resize((W, H), Image.LANCZOS)
    a = lin(np.asarray(im, np.float32) / 255)
    base = np.array(CREAM)
    letter = np.clip(np.abs(a - base).sum(2) * 6, 0, 1)
    worn = step(noise(H, W, 3) * 0.6 + noise(H, W, 18) * 0.7 + noise(H, W, 90) * 0.5, 1.5, 2.0) * letter
    crack = step(np.abs(noise(H, W, 5)), 0.05, 0.0) * letter * 0.3
    q = np.clip(worn * 0.85 + crack, 0, 1)[..., None]
    a = a * (1 - q) + base * 0.92 * q
    run = gaussian_filter(rng.normal(size=(H, W)), (110, 3), mode="reflect")
    a *= 1 - 0.13 * step(run / run.std(), 0.6, 2.4)[..., None]
    Image.fromarray((srgb(a) * 255 + 0.5).astype(np.uint8)).save(ART / "alley_van.png")


def tape():
    """Police tape, one metre to the repeat."""
    W, H = 2048, 154
    im = Image.new("RGB", (W * 2, H * 2), (222, 176, 22))
    d = ImageDraw.Draw(im)
    d.text((W, H + 4), "POLICE LINE   DO NOT CROSS", font=font("Arial Black.ttf", 190), fill=(16, 15, 14), anchor="mm")
    for x in (60, W * 2 - 210):
        for q in range(2):
            o = x + q * 74
            d.polygon([(o, 40), (o + 36, 40), (o + 72, H), (o + 36, H * 2 - 40), (o, H * 2 - 40), (o + 36, H)], fill=(16, 15, 14))
    a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
    rub = step(noise(H, W, 2) + noise(H, W, 14), 1.6, 2.4)[..., None]
    a = a * (1 - 0.3 * rub) + 0.3 * rub * np.array([0.75, 0.62, 0.2])
    a *= 1 - 0.10 * step(noise(H, W, 40), 0, 1.6)[..., None]
    save("tape", a, 0.0004 * noise(H, W, 14), np.full((H, W), 0.25), 1000)


def weather(im, k, rust=False):
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    h, w = a.shape[:2]
    a = a * (1 - 0.18 * k * step(noise(h, w, 50), -0.5, 1.8)[..., None])
    chips = step(noise(h, w, 2.2) * 0.5 + noise(h, w, 16), 1.7, 2.0)[..., None] * k * 0.85
    a = a * (1 - chips) + chips * (np.array([0.24, 0.13, 0.08]) if rust else np.array([0.45, 0.42, 0.36]))
    if rust:
        run = gaussian_filter(rng.normal(size=(h, w)), (60, 3))
        a *= 1 - 0.35 * step(run / run.std(), 0.8, 2.2)[..., None] * np.array([0.6, 0.9, 1.0])
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def small():
    """Little printed things."""
    for n in (1, 2):
        im = Image.new("RGB", (420, 560), (226, 178, 20))
        d = ImageDraw.Draw(im)
        d.text((210, 235), str(n), font=font("Arial Black.ttf", 360), fill=(14, 13, 12), anchor="mm")
        d.rectangle([24, 452, 396, 536], fill=(236, 232, 220))
        for k in range(16):
            d.rectangle([36 + k * 22, 462, 47 + k * 22, 492 if k % 5 else 506], fill=(14, 13, 12))
        d.text((210, 520), "CM", font=font("Arial Bold.ttf", 24), fill=(14, 13, 12), anchor="mm")
        weather(im, 0.35).save(ART / f"alley_marker{n}.png")
    im = Image.new("RGB", (900, 300), (196, 186, 160))
    d = ImageDraw.Draw(im)
    d.rectangle([14, 14, 886, 286], outline=(130, 24, 18), width=10)
    d.text((450, 105), "EXIT DOORS", font=font("Futura.ttc", 108, 2), fill=(130, 24, 18), anchor="mm")
    d.text((450, 212), "KEEP CLEAR AT ALL TIMES", font=font("Futura.ttc", 54, 0), fill=(28, 24, 22), anchor="mm")
    weather(im, 1.0, rust=True).save(ART / "alley_exit.png")
    im = Image.new("RGB", (620, 310), (206, 206, 196))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 610, 300], 26, outline=(24, 50, 96), width=8)
    d.text((310, 165), "CAKE 9", font=font("DIN Condensed Bold.ttf", 226), fill=(24, 50, 96), anchor="mm")
    weather(im, 0.8).save(ART / "alley_plate.png")
    im = Image.new("RGB", (900, 900), (232, 224, 208))   # bakery box lid, an order slip taped on
    d = ImageDraw.Draw(im)
    d.ellipse([190, 170, 710, 690], outline=(190, 74, 92), width=10)
    d.text((450, 400), "Mick\u2019s", font=font("SignPainter.ttc", 210), fill=(190, 74, 92), anchor="mm")
    d.text((450, 525), "CAKE RUN", font=font("Futura.ttc", 56, 2), fill=(74, 24, 32), anchor="mm")
    d.rectangle([540, 640, 860, 860], fill=(244, 238, 196))
    for k, s in enumerate(("1 choc, no writing", "1 candle", "after ten is fine")):
        d.text((556, 700 + k * 52), s, font=font("Bradley Hand Bold.ttf", 34), fill=(30, 38, 70), anchor="lm")
    d.rectangle([640, 622, 760, 656], fill=(214, 200, 150))
    weather(im, 0.15).save(ART / "alley_box.png")
    im = Image.new("RGB", (640, 440), (30, 52, 40))
    d = ImageDraw.Draw(im)
    d.rectangle([14, 14, 626, 426], outline=(206, 198, 170), width=7)
    d.text((320, 105), "NO DUMPING", font=font("Futura.ttc", 74, 2), fill=(206, 198, 170), anchor="mm")
    d.text((320, 215), "NO PARKING", font=font("Futura.ttc", 74, 2), fill=(206, 198, 170), anchor="mm")
    d.text((320, 325), "THIS MEANS YOU, MICK", font=font("Bradley Hand Bold.ttf", 46), fill=(226, 220, 200), anchor="mm")
    weather(im, 0.8, rust=True).save(ART / "alley_dumping.png")


def poster():
    """What is left of a one-sheet after twenty years behind broken glass. No film anybody ever saw."""
    W, H = 1040, 1590
    im = Image.new("RGB", (W, H), (198, 176, 132))
    d = ImageDraw.Draw(im)
    d.rectangle([40, 40, W - 40, H - 40], fill=(28, 62, 70))
    for k in range(18):
        a0, a1 = np.radians(180 + k * 10), np.radians(185 + k * 10)
        d.polygon([(W / 2, 980), (W / 2 + 480 * np.cos(a0), 980 + 900 * np.sin(a0)), (W / 2 + 480 * np.cos(a1), 980 + 900 * np.sin(a1))], fill=(40, 84, 88))
    d.ellipse([W / 2 - 190, 520, W / 2 + 190, 900], fill=(214, 170, 84))
    d.rectangle([40, 980, W - 40, 1120], fill=(16, 34, 42))
    d.polygon([(660, 980), (690, 640), (750, 640), (780, 980)], fill=(206, 190, 152))
    d.rectangle([682, 590, 758, 640], fill=(120, 34, 26))
    d.polygon([(675, 590), (720, 545), (765, 590)], fill=(120, 34, 26))
    d.polygon([(220, 1010), (400, 1010), (370, 1060), (250, 1060)], fill=(120, 34, 26))
    d.polygon([(300, 1000), (300, 800), (390, 1000)], fill=(206, 190, 152))
    d.text((W / 2, 1215), "THE LAST", font=font("Futura.ttc", 130, 2), fill=(214, 196, 150), anchor="mm")
    d.text((W / 2, 1355), "FERRY", font=font("Futura.ttc", 210, 2), fill=(200, 92, 52), anchor="mm")
    d.text((W / 2, 1495), "HELD OVER  \u2022  SECOND WEEK", font=font("Futura.ttc", 48, 0), fill=(214, 196, 150), anchor="mm")
    a = np.asarray(im, np.float32) / 255 * 0.62 + np.array([0.72, 0.70, 0.60]) * 0.20
    n = noise(H, W, 120) + 0.5 * noise(H, W, 25)
    a = a * (1 - step(n, 0.3, 1.4)[..., None] * np.array([0.25, 0.4, 0.55]))
    a *= 1 - 0.3 * step(np.abs(n - 0.62), 0.05, 0.0)[..., None]
    yy, xx = np.mgrid[0:H, 0:W] / H
    tear = xx * 1.15 - yy * 1.35 + 0.05 * noise(H, W, 40) + 0.015 * noise(H, W, 7)
    strip = np.abs(xx - 0.16 - 0.10 * yy + 0.012 * noise(H, W, 30) + 0.004 * noise(H, W, 5)) - 0.035 * step(yy, 0.35, 0.9)
    gone = np.maximum(step(tear, 0.28, 0.285), step(-strip, 0.0, 0.003) * (yy > 0.36))[..., None]
    lip = np.maximum(step(tear, 0.262, 0.27), step(-strip, -0.008, -0.004) * (yy > 0.35))[..., None]
    a = a * (1 - lip) + lip * np.array([0.74, 0.70, 0.60])
    a = a * (1 - gone) + gone * np.array([0.23, 0.19, 0.14]) * (1 + 0.16 * noise(H, W, 5) + 0.14 * noise(H, W, 60))[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(ART / "alley_poster.png")


ALL = dict(setts=setts, canvas=canvas, ticking=ticking, card=card, ghost=ghost, van=van, tape=tape, small=small, poster=poster)
if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        ALL[n]()
        print(n, flush=True)
