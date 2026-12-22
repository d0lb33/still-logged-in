"""Furniture, papers and lamps for the pictures of rooms behind the city's windows (see rooms_atlas.py).

Everything against a wall is built in that wall's own frame: x to the right as you face it, -y into the room, z up.
Nobody can walk in, so parts are only as fine as 512 pixels a room can show."""
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
import kit as K  # noqa: E402
import lib  # noqa: E402
from lib import C, Graph, box, lathe, mesh, put, sweep, tube  # noqa: E402

pi = math.pi
S = dict(W=3.6, D=3.6, H=2.7)     # the room being built
R = random.Random(1)


def lin(c):
    """'#rrggbb' or a linear tuple."""
    if not isinstance(c, str):
        return tuple(c)
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)


# ---------------------------------------------------------------- pictures made here
def image(name, a):
    """A numpy picture, rows from the top, 0..1 as shown on screen."""
    h, w = a.shape[:2]
    i = bpy.data.images.new(name, w, h)
    p = np.ones((h, w, 4), np.float32)
    p[..., :3] = np.clip(a[::-1], 0, 1)
    i.pixels.foreach_set(p.ravel())
    i.update()
    i.pack()
    return i


_scan = {}


def scan_image(name, part="color", turn=0, grey=False):
    k = (name, part, turn, grey)
    if k not in _scan:
        i = bpy.data.images.load(str(K.SCANS / name / (part + ".jpg")), check_existing=True)
        w, h = i.size
        a = np.empty(w * h * 4, np.float32)
        i.pixels.foreach_get(a)
        a = a.reshape(h, w, 4)[..., :3]
        n = max(1, w // 1024)
        a = a[: h // n * n, : w // n * n].reshape(h // n, n, w // n, n, 3).mean((1, 3))
        if grey:        # only its weave; the colour comes from the paint box
            a = np.repeat((a @ np.array([0.3, 0.6, 0.1], np.float32))[..., None], 3, 2)
        l = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).reshape(-1, 3).mean(0)
        if turn:
            a = np.rot90(a)
        j = image(f"{name} {part} {turn} {grey}", a[::-1])
        if part != "color":
            j.colorspace_settings.name = "Non-Color"
        bpy.data.images.remove(i)
        _scan[k] = (j, [float(x) for x in l])
    return _scan[k]


def _grid(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x / w, y / h


def _mix(a, b, t):
    return a * (1 - t[..., None]) + np.array(b, np.float32) * t[..., None]


def _hex(c):
    return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def _soft(d, w=0.02):
    return np.clip(0.5 - d / w, 0, 1)


def paper_image(kind, a, b, c=None, n=384):
    """One repeat of a wallpaper, cloth or lino."""
    a, b, c = _hex(a), _hex(b), _hex(c or b)
    x, y = _grid(n, n)
    o = np.zeros((n, n, 3), np.float32) + a
    wrap = lambda u: (u + 0.5) % 1 - 0.5
    if kind == "stripe":
        o = _mix(o, b, _soft(np.abs(wrap(x * 4)) - 0.22, 0.04))
        o = _mix(o, c, _soft(np.abs(wrap(x * 4 + 0.5)) - 0.03, 0.03))
    elif kind == "sprig":
        for px, py, s in ((0.25, 0.25, 1), (0.75, 0.75, -1)):
            u, v = wrap(x - px), wrap(y - py)
            o = _mix(o, c, _soft(np.abs(u - 0.05 * s * np.sin(v * 14)) - 0.008 + 9 * (np.abs(v) > 0.17), 0.012))
            for k in range(5):
                an = k * 2 * pi / 5
                o = _mix(o, b, _soft(np.hypot(u - 0.06 * math.cos(an), v + 0.1 - 0.06 * math.sin(an)) - 0.05, 0.015))
            o = _mix(o, a, _soft(np.hypot(u, v + 0.1) - 0.026, 0.015))
            for q in (-0.05, 0.05, 0.12):
                o = _mix(o, c, _soft(np.hypot((u - 0.05 * s) * 0.8, (v - q) * 2) - 0.045, 0.015))
    elif kind == "damask":
        for px, py in ((0.25, 0.25), (0.75, 0.75), (0.25, 1.25), (0.75, -0.25)):
            u, v = np.abs(wrap(x - px)), wrap(y - py) * 1.0
            r = 0.15 * np.sqrt(np.clip(1 - (v / 0.25) ** 2, 0, 1)) * (0.75 + 0.35 * np.cos(v * 40))
            o = _mix(o, b, _soft(u - r, 0.02) * 0.9)
            o = _mix(o, a, _soft(np.abs(u - r * 0.55) - 0.012, 0.015) * (np.abs(v) < 0.2))
    elif kind == "circles":     # the seventies
        for px, py in ((0.25, 0.25), (0.75, 0.75)):
            d = np.hypot(wrap(x - px), wrap(y - py))
            for r, q in ((0.24, b), (0.18, c), (0.11, a), (0.06, b)):
                o = _mix(o, q, _soft(d - r, 0.015))
    elif kind == "trellis":
        for s in (1, -1):
            o = _mix(o, b, _soft(np.abs(wrap(2 * x + s * 2 * y)) - 0.045, 0.03))
        o = _mix(o, c, _soft(np.hypot(wrap(2 * x), wrap(2 * y)) - 0.12, 0.04))
    elif kind == "atom":        # the fifties
        rr = random.Random(4)
        for k in range(9):
            px, py, an, q = rr.random(), rr.random(), rr.random() * pi, (b, c)[k % 2]
            u, v = wrap(x - px), wrap(y - py)
            for t in range(3):
                w = an + t * pi / 3
                o = _mix(o, q, _soft(np.abs(u * math.cos(w) + v * math.sin(w)) - 0.004 + 9 * (np.hypot(u, v) > 0.085), 0.008))
                for e in (-1, 1):
                    o = _mix(o, q, _soft(np.hypot(u + e * 0.085 * math.sin(w), v - e * 0.085 * math.cos(w)) - 0.014, 0.01))
    elif kind == "dots":
        for px, py in ((0.25, 0.25), (0.75, 0.75)):
            o = _mix(o, b, _soft(np.hypot(wrap(x - px), wrap(y - py)) - 0.09, 0.02))
    elif kind == "check":
        o = _mix(o, b, ((np.floor(x * 2) + np.floor(y * 2)) % 2).astype(np.float32))
    elif kind == "gingham":
        o = _mix(o, b, 0.5 * (wrap(x * 4) > 0) + 0.5 * (wrap(y * 4) > 0))
    elif kind == "tile":        # square glazed tiles with grout, four each way
        rr = np.random.default_rng(2)
        k = rr.uniform(0.9, 1.04, (4, 4))
        o = o * np.kron(k, np.ones((n // 4, n // 4)))[..., None]
        o = _mix(o, b, np.maximum(_soft(np.abs(wrap(x * 4)) - 0.02, 0.02), _soft(np.abs(wrap(y * 4)) - 0.02, 0.02)))
    elif kind == "brick":       # metro tiles
        s = np.floor(y * 8) % 2 * 0.5
        o = _mix(o, b, np.maximum(_soft(np.abs(wrap(x * 4 + s)) - 0.012, 0.015), _soft(np.abs(wrap(y * 8)) - 0.025, 0.03)))
    elif kind == "tongue":      # boards
        o = _mix(o, b, _soft(np.abs(wrap(x * 6)) - 0.03, 0.05))
    return o


def art_image(seed):
    """Something to hang on a wall: sea, hills, flowers, shapes. No words."""
    r = np.random.default_rng(seed)
    w, h = 240, 180
    x, y = _grid(w, h)
    kind = 6 + seed % 2 if seed > 39 else seed % 6
    wob = lambda f, p: sum(np.sin(x * f * k + p * k * 1.7) / k for k in (1, 2, 3.3))
    if kind == 0:       # sea with a sail
        o = _mix(np.zeros((h, w, 3)) + _hex("#c9b994"), _hex("#7d95a0"), np.clip(1 - y * 1.7, 0, 1))
        sea = 0.55 + 0.004 * wob(30, seed)
        o = _mix(o, _hex("#2e5560"), _soft(sea - y, 0.01))
        o += ((y > 0.55) * np.sin(y * 160 + 3 * wob(9, 2)) * 0.05)[..., None]
        for px, s in ((0.35, 0.3), (0.7, 0.14)):
            t = (y - (0.6 - s)) / s
            o = _mix(o, _hex("#efe6d0"), ((t > 0) & (t < 1) & (x > px) & (x < px + s * 0.4 * t)).astype(np.float32))
            o = _mix(o, _hex("#5b2a20"), ((np.abs(y - 0.615) < 0.018) & (np.abs(x - px - 0.03) < s * 0.4)).astype(np.float32))
    elif kind == 1:     # hills
        o = _mix(np.zeros((h, w, 3)) + _hex("#e0c48e"), _hex("#8d9fa6"), np.clip(1 - y * 2, 0, 1))
        for i, c in enumerate(("#7f8d84", "#66774f", "#4e5a35", "#32391f")):
            o = _mix(o, _hex(c), _soft(0.35 + i * 0.15 + 0.05 * wob(4 + i * 2, seed + i) - y, 0.012))
    elif kind == 2:     # flowers in a jug
        o = np.zeros((h, w, 3)) + _hex("#4a3a2c") * (1.2 - 0.6 * np.hypot(x - 0.4, y - 0.4))[..., None]
        o = _mix(o, _hex("#8a6a45"), _soft(0.8 - y, 0.01))
        o = _mix(o, _hex("#c8cdd0"), _soft(np.hypot((x - 0.5) * 1.6, (y - 0.74)) - 0.14, 0.02))
        for k in range(26):
            a, q = r.uniform(0, 2 * pi), r.uniform(0, 0.25)
            c = _hex(("#c8433a", "#e3b04b", "#e9d9c8", "#a34d6d", "#47603a")[k % 5])
            o = _mix(o, c, _soft(np.hypot((x - 0.5 - q * math.cos(a)) * 1.33, y - 0.36 - q * math.sin(a)) - r.uniform(0.03, 0.06), 0.02))
    elif kind == 3:     # shapes, 1955
        o = np.zeros((h, w, 3)) + _hex("#e6dcc3")
        for k in range(9):
            c = _hex(("#c4532d", "#2f5d62", "#d9a441", "#2b2a28", "#7b8f6a")[r.integers(5)])
            px, py, q, an = r.uniform(0.15, 0.85), r.uniform(0.15, 0.85), r.uniform(0.05, 0.2), r.uniform(0, pi)
            u, v = (x - px) * 1.33 * math.cos(an) + (y - py) * math.sin(an), -(x - px) * 1.33 * math.sin(an) + (y - py) * math.cos(an)
            d = np.hypot(u, v) - q if k % 2 else np.maximum(np.abs(u) - q, np.abs(v) - q * 0.35)
            o = _mix(o, c, _soft(d, 0.01) * 0.92)
    elif kind == 4:     # a harbour chart: land, water, soundings
        o = np.zeros((h, w, 3)) + _hex("#cfd8cf")
        f = 0.5 + 0.16 * wob(5, seed) * 0.6 + 0.3 * (y - 0.5)
        for q in (0.12, 0.08, 0.04):
            o = _mix(o, _hex("#9fb9bd") * (1 + q), _soft(np.abs(x - f - q) - 0.003, 0.006))
        o = _mix(o, _hex("#d9c48f"), _soft(x - f, 0.01))
        o = _mix(o, _hex("#5a5347"), np.maximum(_soft(np.abs((x * 6) % 1 - 0.5) - 0.004, 0.01), _soft(np.abs((y * 5) % 1 - 0.5) - 0.004, 0.01)) * 0.4)
    elif kind == 6:     # a bill: rays behind a ship's funnel, no words
        an = np.arctan2(y - 0.75, (x - 0.5) * 1.33)
        a, b = (("#c9502c", "#e3b85c"), ("#2f5a6a", "#d9cfae"), ("#7a2a30", "#e0a878"))[seed % 3]
        o = _mix(np.zeros((h, w, 3)) + _hex(a), _hex(b), (np.sin(an * 22) > 0).astype(np.float32))
        o = _mix(o, _hex("#1f2326"), ((y > 0.75) | ((np.abs(x - 0.5) < 0.1) & (y > 0.35)) | ((np.abs(x - 0.5) < 0.3) & (y > 0.62))).astype(np.float32))
        o = _mix(o, _hex("#c9402c"), ((np.abs(x - 0.5) < 0.1) & (y > 0.42) & (y < 0.52)).astype(np.float32))
        o = _mix(o, _hex("#e6dcc0"), ((y > 0.83) & (y < 0.93) & (np.abs(x - 0.5) < 0.4)).astype(np.float32))
    elif kind == 7:     # a town at night
        o = _mix(np.zeros((h, w, 3)) + _hex("#1c2f4a"), _hex("#d98a4a"), np.clip(y * 1.2 - 0.3, 0, 1))
        for k in range(16):
            px, hh, q = r.uniform(-0.05, 1), r.uniform(0.2, 0.65), r.uniform(0.05, 0.12)
            m = (x > px) & (x < px + q) & (y > 1 - hh)
            o = _mix(o, _hex("#141a26"), m.astype(np.float32)); o = _mix(o, _hex("#e8c46a"), (m & (np.sin(x * 330) > 0.5) & (np.sin(y * 190) > 0.4) & (np.sin(x * 97 + y * 61 + k) > 0.2)).astype(np.float32))
    else:               # an old photograph: trees and a lane
        o = np.zeros((h, w, 3)) + _hex("#b9a988") * (1.1 - 0.5 * y)[..., None]
        for k in range(7):
            px, s = r.uniform(0, 1), r.uniform(0.12, 0.26)
            o = _mix(o, _hex("#4c4030"), _soft(np.hypot((x - px) * 1.3, y - 0.45) - s * (1 + 0.1 * wob(50, k)), 0.03) * 0.8)
        o = _mix(o, _hex("#8f7d5e"), _soft(0.62 - y, 0.03) * 0.8)
        o = _mix(o, _hex("#c9b892"), _soft(np.abs(x - 0.5) - 0.35 * (y - 0.6), 0.02) * (y > 0.62))
    return np.asarray(o, np.float32) * (0.94 + 0.06 * r.random((h, w, 1), np.float32))


def rug_image(seed):
    """0-3 woven rugs, each its own drawing; 4 a round seventies one; 5-7 stripes, rag, border."""
    r = np.random.default_rng(seed)
    p = [("#6b1f1c", "#c9a35c", "#1f2b3a"), ("#2b3d4a", "#c7b48a", "#8a3a2a"), ("#7a5a2e", "#d8c49a", "#3a2416"), ("#c9bda0", "#8c4a32", "#4c5a4a"), ("#b5562a", "#e0a648", "#4a2a1a"),
         ("#5a6b5c", "#cbbf9c", "#8a4a34"), ("#8a7a68", "#b9a88c", "#5a4a4a"), ("#9a8a6a", "#4a3a30", "#c9bda0")][seed % 8]
    a, b, c = (_hex(q) for q in p)
    n = 300
    x, y = _grid(n, n)
    e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    o = np.zeros((n, n, 3), np.float32) + a
    k = seed % 8
    tri = lambda t: np.abs((t % 1) - 0.5) * 2
    band = lambda q, lo, hi: _mix(o, q, ((e > lo) & (e < hi)).astype(np.float32))
    if k == 4:
        for j in range(5):
            o = _mix(o, (b, c, a)[j % 3], _soft(np.hypot(x - 0.5, y - 0.5) - 0.45 + j * 0.09, 0.01))
    elif k in (0, 3):       # a medallion in a field of small flowers
        d = np.hypot((x - 0.5) * 1.5, y - 0.5) * (1 + 0.06 * np.cos(np.arctan2(y - 0.5, (x - 0.5) * 1.5) * 16))
        o = _mix(o, b, _soft(np.hypot(tri(x * 9) - 0.5, tri(y * 9) - 0.5) - 0.16, 0.1) * 0.6)
        for t, q in ((0.33, c), (0.3, b), (0.285, c), (0.2, a), (0.17, b), (0.15, a), (0.07, b)):
            o = _mix(o, q, _soft(d - t, 0.012))
        cn = np.hypot(np.minimum(x, 1 - x) * 1.4, np.minimum(y, 1 - y))
        o = _mix(o, c, _soft(cn - 0.32, 0.012)); o = _mix(o, b, _soft(np.abs(cn - 0.3) - 0.006, 0.01))
        o = band(c, 0, 0.12); o = band(b, 0.015, 0.024); o = band(b, 0.1, 0.112)
        o = _mix(o, a, _soft(np.hypot(tri(x * 16) - 0.5, tri(y * 16) - 0.5) - 0.3, 0.15) * ((e > 0.03) & (e < 0.095)))
    elif k == 1:            # rows of stepped diamonds
        u, v = np.floor(tri(x * 4) * 7) / 7, np.floor(tri(y * 5) * 7) / 7
        o = _mix(o, b, ((u + v) < 0.75).astype(np.float32)); o = _mix(o, c, ((u + v) < 0.55).astype(np.float32)); o = _mix(o, a, ((u + v) < 0.25).astype(np.float32))
        o = band(b, 0, 0.09); o = band(c, 0.02, 0.07); o = _mix(o, a, ((tri(x * 20) + tri(y * 20) < 0.8) & (e > 0.025) & (e < 0.065)).astype(np.float32))
    elif k == 2:            # zigzags
        t = (y * 9 + tri(x * 6) * 0.8) % 3
        o = _mix(o, b, (t < 1).astype(np.float32)); o = _mix(o, c, ((t > 1.8) & (t < 2.4)).astype(np.float32)); o = band(c, 0, 0.05)
    elif k == 5:
        o = _mix(o, b, (np.abs(x - 0.5) > 0.36).astype(np.float32) * (np.abs(x - 0.5) < 0.42)); o = _mix(o, c, (tri(x * 10) < 0.18).astype(np.float32) * (np.abs(x - 0.5) < 0.34))
    elif k == 6:            # rags
        t = r.random((60, 12, 1)); q = np.kron(t[..., 0], np.ones((5, 25)))
        o = _mix(o, b, (q > 0.5).astype(np.float32) * 0.9); o = _mix(o, c, (q > 0.8).astype(np.float32))
    else:
        o = band(b, 0.06, 0.075); o = band(b, 0.1, 0.106); o = _mix(o, c, _soft(np.hypot(tri(x * 5) - 0.5, tri(y * 5) - 0.5) - 0.07, 0.05) * (e > 0.13))
    return o * (0.82 + 0.18 * r.random((n, n, 1), np.float32)) * (1 - 0.12 * _soft(np.hypot(x - 0.4, y - 0.6) - 0.3, 0.3))[..., None]


# ---------------------------------------------------------------- surfaces
_m = {}


def surf(name, color=None, rough=0.6, scan=None, tile=1.0, img=None, turn=0, metal=0.0, dirt=0.45, stain=0.22, bump=0.25, coat=0.0, sheen=0.0, uv=False, through=0.0, grey=False):
    """Any surface. Pictures are laid from the side each face looks, in metres, so nothing needs unwrapping."""
    if name in _m:
        return _m[name]
    g = Graph(name)
    col = lin(color) if color is not None else None
    v = g.node("TexCoord").outputs["UV" if uv else "Object"]
    base, r, n = col, rough, None
    if scan or img is not None:
        if scan:
            i, mean = scan_image(scan, "color", turn, grey)
            k = tuple(min(6, c / max(m, 0.004)) for c, m in zip(col, mean)) if col else (1, 1, 1)
        else:
            i, k = image(name, img) if isinstance(img, np.ndarray) else img, col or (1, 1, 1)
        q = v if uv else g.node("Mapping", {"Vector": v, "Scale": (1 / tile,) * 3}).outputs[0]
        t = g.node("TexImage", {"Vector": q})
        t.image = i
        if uv:
            t.extension = "EXTEND"
        else:
            t.projection, t.projection_blend = "BOX", 0.05
        base = g.mix(1.0, t.outputs[0], k, "MULTIPLY")
        if bump and scan:
            n = g.bump(g.node("RGBToBW", {0: t.outputs[0]}).outputs[0], 0.01 * bump)
            r = g.add(rough - 0.08, g.mul(g.node("RGBToBW", {0: t.outputs[0]}).outputs[0], 0.16))
    w = 1.0
    if stain:
        w = g.sub(1.0, g.mul(g.fit(g.noise(1.1, 6, 0.62), 0.35, 0.75), stain))
    if dirt:
        a = g.add(g.mul(g.fit(g.cavity(0.25), 0.2, 0.95), dirt), 1 - dirt)
        w = g.mul(w, a) if stain else a
    if stain or dirt:
        base = g.mix(1.0, base, g.node("CombineColor", {0: w, 1: w, 2: w}).outputs[0], "MULTIPLY")
    if through:
        d = g.node("BsdfDiffuse", {0: base}).outputs[0]
        t = g.node("BsdfTranslucent", {0: base}).outputs[0]
        _m[name] = g.finish(g.node("MixShader", {0: through, 1: d, 2: t}).outputs[0])
    else:
        _m[name] = g.surface(Base_Color=base, Roughness=r, Metallic=metal, Normal=n, Coat_Weight=coat, Coat_Roughness=0.1, Sheen_Weight=sheen)
    return _m[name]


def paint(c, rough=0.45, **kw):
    return surf(f"paint {c} {rough}", c, rough, **kw)


def cloth(c, through=0.0):
    return surf(f"cloth {c} {through}", c, 0.9, scan="hessian_230", tile=0.25, sheen=0.3, through=through, bump=0.6)


def printed(kind, a, b, c=None, tile=0.4, rough=0.75, through=0.0, **kw):
    n = f"print {kind} {a} {b} {c} {tile} {through}"
    return _m.get(n) or surf(n, None, rough, img=paper_image(kind, a, b, c), tile=tile, through=through, **kw)


WOODS = dict(oak=("wood_table_worn", "#8a6238", 1.2), walnut=("walnut_veneer", "#5b3b22", 1.0), mahogany=("lacquered_cherry_wood", "#5e2a18", 1.0), pine=("kitchen_wood", "#b88b55", 1.2),
             teak=("rosewood_veneer1", "#7d4a26", 1.0), black=("dark_paneled_wood", "#2a1c14", 1.2))


def wood(kind="oak", turn=0, gloss=0.35):
    s, c, t = WOODS[kind]
    return surf(f"wood {kind} {turn}", c, gloss, scan=s, tile=t, turn=turn, coat=0.25)


def brass(): return surf("brass", (0.55, 0.36, 0.13), 0.28, metal=1.0, stain=0.3)
def steel(): return surf("steel", (0.5, 0.5, 0.49), 0.3, metal=1.0, stain=0.2)
def iron(): return surf("iron", (0.025, 0.024, 0.023), 0.5, stain=0.2)
def white(): return surf("enamel", "#d9d5c8", 0.2, coat=0.4)


def glow(k, power, name=None):
    n = f"glow {k} {power}"
    if n not in _m:
        _m[n] = lib.lamp(n, lib.kelvin(k) if not isinstance(k, tuple) else k, power)
    return _m[n]


def pane():
    """Thin glass in front of a cabinet: mostly clear with a sheen."""
    if "pane" not in _m:
        g = Graph("pane")
        f = g.m("MULTIPLY", g.node("Fresnel", {0: 1.5}).outputs[0], 1.4)
        _m["pane"] = g.finish(g.node("MixShader", {0: f, 1: g.node("BsdfTransparent", {0: (0.93, 0.96, 0.94)}).outputs[0], 2: g.node("BsdfGlossy", {1: 0.04}).outputs[0]}).outputs[0])
    return _m["pane"]


def tint(kind="matt"):
    """Takes its colour from the shape: books, tins, bottles, all in one mesh."""
    n = "tint " + kind
    if n not in _m:
        g = Graph(n)
        a = g.node("Attribute", attribute_name="Col")
        a.attribute_name = "Col"
        c = a.outputs["Color"]
        w = g.add(g.mul(g.fit(g.cavity(0.08), 0.1, 0.9), 0.6), 0.4)
        c2 = g.mix(1.0, c, g.node("CombineColor", {0: w, 1: w, 2: w}).outputs[0], "MULTIPLY")
        if kind == "glass":
            s = g.node("MixShader", {0: 0.45, 1: g.node("BsdfDiffuse", {0: c}).outputs[0], 2: g.node("BsdfTranslucent", {0: c}).outputs[0]}).outputs[0]
            _m[n] = g.finish(g.node("MixShader", {0: g.add(0.08, g.node("Fresnel", {0: 1.5}).outputs[0]), 1: s, 2: g.node("BsdfGlossy", {1: 0.08}).outputs[0]}).outputs[0])
        else:
            _m[n] = g.surface(Base_Color=c2, Roughness=dict(matt=0.7, satin=0.35, gloss=0.12)[kind], Coat_Weight=0.5 if kind == "gloss" else 0.0, Metallic=0.0)
    return _m[n]


# ---------------------------------------------------------------- many small coloured shapes in one mesh
class Bits:
    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def _add(self, v, f, c):
        n = len(self.v)
        self.v += v
        self.f += [tuple(i + n for i in q) for q in f]
        self.c += [lin(c)] * len(f)

    def box(self, x, y, z, w, d, h, c, yaw=0.0, lean=0.0):
        """Centred in x and y, standing on z. lean tips it sideways."""
        cy, sy, cl, sl = math.cos(yaw), math.sin(yaw), math.cos(lean), math.sin(lean)
        v = []
        for k in (0, 1):
            for b in (-1, 1):
                for a in (-1, 1):
                    px, py, pz = a * w / 2, b * d / 2, k * h
                    px, pz = px * cl + pz * sl, pz * cl - px * sl
                    v.append((x + px * cy - py * sy, y + px * sy + py * cy, z + pz))
        self._add(v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], c)

    def turn(self, x, y, z, prof, c, s=1.0, sides=14, axis="z"):
        """prof is [(radius, height, colour or None)]."""
        for i in range(len(prof) - 1):
            v = []
            for r, h, *_ in prof[i:i + 2]:
                for a in np.linspace(0, 2 * pi, sides, endpoint=False):
                    p = (r * s * math.cos(a), r * s * math.sin(a), h * s)
                    p = p if axis == "z" else (p[0], -p[2], p[1]) if axis == "-y" else (p[2], p[0], p[1])
                    v.append((x + p[0], y + p[1], z + p[2]))
            q = prof[i + 1][2] if len(prof[i + 1]) > 2 and prof[i + 1][2] else c
            self._add(v, [(j, (j + 1) % sides, sides + (j + 1) % sides, sides + j) for j in range(sides)], q)

    def blob(self, x, y, z, w, d, h, c, e=1.0, yaw=0.0, sides=14, rings=8):
        """A pillow (e small) to an egg (e 1), centred."""
        v, f = blob_mesh(w, d, h, e, sides, rings)
        a, b = math.cos(yaw), math.sin(yaw)
        self._add([(x + p[0] * a - p[1] * b, y + p[0] * b + p[1] * a, z + p[2]) for p in v], f, c)

    def done(self, kind="satin", name="Things", smooth=35):
        d = bpy.data.meshes.new(name)
        d.from_pydata(self.v, [], self.f)
        d.materials.append(tint(kind) if isinstance(kind, str) else kind)
        a = d.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        n = [len(p.vertices) for p in d.polygons]
        c = np.ones((sum(n), 4), np.float32)
        c[:, :3] = np.repeat(np.array(self.c, np.float32), n, axis=0)
        a.data.foreach_set("color", c.ravel())
        d.update()
        d.shade_smooth()
        d.set_sharp_from_angle(angle=math.radians(smooth))
        return put(d, name)


def blob_mesh(w, d, h, e=0.3, sides=28, rings=16, rough=0.0, seed=0):
    r = np.random.default_rng(seed)
    p = lambda t, q: math.copysign(abs(t) ** q, t)
    v = []
    for j in range(rings + 1):
        a = -pi / 2 + pi * j / rings
        for i in range(sides):
            b = 2 * pi * i / sides
            k = 1 + (rough * r.normal() if rough else 0)
            v.append((w / 2 * p(math.cos(a), e) * p(math.cos(b), e) * k, d / 2 * p(math.cos(a), e) * p(math.sin(b), e) * k, h / 2 * p(math.sin(a), e) * k))
    f = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(rings) for i in range(sides)]
    return v, f


def soft(x, y, z, w, d, h, m, e=0.28, rot=(0, 0, 0), name="Cushion"):
    """Stuffed: standing on z."""
    v, f = blob_mesh(w, d, h, e, 40, 22)
    return mesh(v, f, m, name, smooth=180, loc=(x, y, z + h / 2), rot=rot)


# ---------------------------------------------------------------- where things stand
class against:
    """with against("left", 1.2): ...  the origin is on the floor at that wall, 1.2 m from the front (from the middle for "back")."""

    def __init__(self, wall="back", s=0.0, z=0.0, gap=0.0, yaw=0.0):
        self.wall, self.s, self.z, self.gap, self.yaw = wall, s, z, gap, yaw

    def __enter__(self):
        self.before = set(C.scene.objects)

    def __exit__(self, *a):
        W, D, s, g = S["W"], S["D"], self.s, self.gap
        loc, t = {"back": ((s, D - g, self.z), 0), "left": ((-W / 2 + g, s, self.z), pi / 2), "right": ((W / 2 - g, s, self.z), -pi / 2), "free": ((*s, self.z) if self.wall == "free" else None, 0)}[self.wall]
        e = put(None, "At " + self.wall, loc, (0, 0, t + self.yaw))
        for o in list(C.scene.objects):
            if o not in self.before and o.parent is None and o is not e:
                o.parent = e


def quad(p, m, name="Wall", **kw):
    return mesh(p, [(0, 1, 2, 3)], m, name, **kw)


def pic(x, y, z, w, h, img, name="Picture", rough=0.6, up=False):
    """A flat picture facing the room, bottom centre at x, y, z."""
    m = surf("pic " + img.name, None, rough, img=img, uv=True, dirt=0, stain=0)
    v = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)] if up else [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)]
    o = quad(v, m, name, loc=(x, y, z))
    t = o.data.uv_layers.new(name="UVMap")
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        t.data[i].uv = q
    return o


def shell(wall, floor, ceil=None, trim=None, back=None, left=None, right=None, cornice=0.09, skirt=0.14, rail=None, dado=None, W=3.6):
    """The box: walls, floor, ceiling and the mouldings round them. dado=(material, height). An unseen front wall throws light back."""
    S.update(W=W, D=W, H=W * 0.75)
    D, H, a = W, W * 0.75, W / 2
    ceil, trim = ceil or surf("ceiling", "#d8d0bf", 0.85, dirt=0.5, stain=0.3), trim or surf("trim", "#cfc6b2", 0.4)
    o = -0.12 * W       # the room goes on a little way in front of the opening, so that what stands at the opening is lit
    quad([(-a, o, 0), (a, o, 0), (a, D, 0), (-a, D, 0)], floor, "Floor")
    quad([(-a, o, H), (-a, D, H), (a, D, H), (a, o, H)], ceil, "Ceiling")
    quad([(-a, D, 0), (a, D, 0), (a, D, H), (-a, D, H)], back or wall, "Back")
    quad([(-a, o, 0), (-a, D, 0), (-a, D, H), (-a, o, H)], left or wall, "Left")
    quad([(a, D, 0), (a, o, 0), (a, o, H), (a, D, H)], right or wall, "Right")
    f = quad([(a, o, 0), (-a, o, 0), (-a, o, H), (a, o, H)], paint("#8a8070", dirt=0, stain=0), "Front")
    f.visible_camera = False
    n = quad([(a * 0.45, o + 0.01, H * 0.32), (-a * 0.45, o + 0.01, H * 0.32), (-a * 0.45, o + 0.01, H * 0.85), (a * 0.45, o + 0.01, H * 0.85)], surf("night glass", (0.004, 0.006, 0.01), 0.06, dirt=0, stain=0), "Front window")
    n.visible_camera = n.visible_diffuse = False      # what the mirrors see
    details(trim)
    path = [(-a, o), (-a, D), (a, D), (a, o)]
    k = W / 3.6
    if skirt:
        sweep(path, [(0.0, 0), (0.018, 0), (0.018, skirt * 0.8 * k), (0.012, skirt * 0.86 * k), (0.012, skirt * 0.94 * k), (0.0, skirt * k)], trim, "Skirting")
    if cornice:
        c = cornice * k
        sweep(path, [(0, H - c), (c * 0.15, H - c), (c * 0.2, H - c * 0.8), (c * 0.45, H - c * 0.55), (c * 0.75, H - c * 0.3), (c * 0.85, H - c * 0.12), (c, H - c * 0.1), (c, H)], trim, "Cornice")
    if rail:
        sweep(path, [(0, rail), (0.02, rail + 0.01), (0.026, rail + 0.03), (0.012, rail + 0.05), (0, rail + 0.055)], trim, "Picture rail")
    if dado:
        m, h = dado
        sweep(path, [(0.008, 0.0), (0.008, h)], m, "Dado")
        sweep(path, [(0.008, h), (0.03, h + 0.005), (0.03, h + 0.035), (0.0, h + 0.05)], trim, "Dado rail")


def details(trim):
    """Switch, sockets, a vent: every room has them."""
    r = random.Random(len(C.scene.objects) * 7 + int(S["W"] * 10) + R.randrange(99))
    b = Bits()
    W, D, H = S["W"], S["D"], S["H"]
    b.box(W / 2 - 0.006, 0.55, 1.25, 0.012, 0.08, 0.12, "#d2c8ac"); b.box(W / 2 - 0.016, 0.55, 1.3, 0.012, 0.018, 0.03, "#5a4a34")
    for x in (r.uniform(-0.4, -0.2) * W, r.uniform(0.2, 0.4) * W):
        b.box(x, D - 0.006, 0.22, 0.14, 0.012, 0.085, "#d2c8ac")
    x, side = r.uniform(0.35, 0.8) * D, r.choice((-1, 1))
    for i in range(6):
        b.box(side * (W / 2 - 0.006), x, H - 0.34 + i * 0.022, 0.012, 0.22, 0.014, "#a79c82")
    b.done()


def rose(x, y, r=0.32, m=None):
    """A plaster rose on the ceiling."""
    m = m or surf("trim", "#cfc6b2", 0.4)
    H = S["H"]
    lathe([(r, 0), (r, -0.012), (r * 0.93, -0.024), (r * 0.86, -0.012), (r * 0.6, -0.014), (r * 0.52, -0.035), (r * 0.42, -0.02), (r * 0.25, -0.03), (r * 0.18, -0.05), (0, -0.055)], m, "Ceiling rose", 44, loc=(x, y, H))
    b = Bits()
    for i in range(16):
        a = i * pi / 8
        b.blob(x + r * 0.73 * math.cos(a), y + r * 0.73 * math.sin(a), H - 0.012, r * 0.2, r * 0.12, 0.03, "#cfc6b2", 0.9, a, 10, 6)
    b.done("matt")


def beams(m, n=4, w=0.12, h=0.14):
    for i in range(n):
        box(0, S["D"] * (i + 0.6) / n, S["H"] - h, S["W"], w, h, m, 0.012, "Beam")


def raised(m, h, wide=0.62, z0=0.16, walls=("back", "left", "right"), lift=0.022):
    """Panelling made the joiner's way: rails and stiles, and a fielded panel in each opening."""
    for w in walls:
        L = S["W"] if w == "back" else S["D"]
        with against(w, 0.0 if w == "back" else L / 2):
            n = round(L / wide); q = L / n
            rows = [(z0, z0 + 0.62), (z0 + 0.72, h)] if h > 1.4 else [(z0, h)]
            box(0, -0.004, 0, L, 0.008, h + 0.08, m, 0, "Panel ground")
            for lo, hi in rows:
                for i in range(n):
                    px = -L / 2 + q * (i + 0.5)
                    box(px, -0.013, lo + 0.05, q - 0.17, 0.02, hi - lo - 0.1, m, 0.016, "Field", 1)
            for z in {z0 - 0.05, h, *(lo - 0.1 + 0.0 for lo, hi in rows[1:])}:
                box(0, -lift / 2, z, L, lift, 0.1, m, 0.005, "Rail")
            for i in range(n + 1):
                box(-L / 2 + q * i, -lift / 2, 0, 0.09, lift, h + 0.05, m, 0.005, "Stile")


def barrel(x, y, z=0.0, r=0.29, h=0.86, lying=False):
    """Staves and iron hoops."""
    pr = [(r * (0.8 + 0.2 * math.sin(pi * t)), h * t) for t in np.linspace(0, 1, 13)]
    kw = dict(loc=(x, y - (0 if not lying else h / 2), z + r), rot=(-pi / 2, 0, 0)) if lying else dict(loc=(x, y, z))
    lathe([(r * 0.74, 0.03)] + pr + [(r * 0.76, h), (r * 0.76, h - 0.03), (0, h - 0.03)], wood("oak", 1), "Barrel", 28, **kw)
    if lying:
        lathe([(0, 0.03), (r * 0.76, 0.03)], wood("oak"), "Barrel head", 28, **kw)
    for t in (0.04, 0.2, 0.36, 0.64, 0.8, 0.96):
        q = r * (0.8 + 0.2 * math.sin(pi * t)) + 0.004
        lathe([(q, h * t - 0.02), (q + 0.002, h * t), (q, h * t + 0.02)], surf("hoop", (0.05, 0.045, 0.04), 0.45, metal=0.7), "Hoop", 28, **kw)


def mug(x, y, z, c="#c9c0a8"):
    b = Bits(); b.turn(x, y, z, [(0, 0), (0.036, 0), (0.039, 0.09), (0.034, 0.088), (0.033, 0.07), (0, 0.07)], c, 1, 16); b.turn(x + 0.045, y, z + 0.045, [(0.026, -0.006), (0.026, 0.006)], c, 1, 12, "-y"); b.done("gloss")


def newspaper(x, y, z, yaw=0.2):
    b = Bits()
    b.box(x, y, z, 0.3, 0.4, 0.012, "#d3cbb4", yaw)
    for i in range(7):
        b.box(x - 0.02 * math.sin(yaw) * i, y + 0.14 - i * 0.045, z + 0.0125, 0.24, 0.02, 0.0006, "#8f897a", yaw)
    b.done("matt")


def slippers(x, y, c="#6a2f28", yaw=0.2):
    b = Bits()
    for s in (-1, 1):
        b.blob(x + s * 0.06, y, 0.04, 0.095, 0.26, 0.05, c, 0.8, yaw * s); b.blob(x + s * 0.06, y - 0.05, 0.06, 0.1, 0.13, 0.08, c, 0.8, yaw * s)
    b.done("matt")


def basket(x, y, h=0.3, r=0.13, c="#6b5a40"):
    b = Bits(); b.turn(x, y, 0, [(0, 0.01), (r * 0.8, 0), (r, h), (r - 0.008, h), (r * 0.75, 0.03), (0, 0.03)], c, 1, 18)
    for i in range(4):
        b.blob(x + R.uniform(-0.05, 0.05), y + R.uniform(-0.05, 0.05), h * 0.8 + R.uniform(-0.03, 0.03), 0.1, 0.1, 0.08, "#d9d2bc", 0.7, i, 8, 5)
    b.done("matt")


# ---------------------------------------------------------------- lamps
def point(x, y, z, k, watts, r=0.035):
    return K.light("point", (x, y, z), k, watts, "lit", r)


def shade_mat(c):
    return surf("shade " + c, c, 0.9, scan="hessian_230", tile=0.3, through=0.6, dirt=0, stain=0.1, bump=0)


def shade(x, y, z, r0, r1, h, c="#e8d3a8", sides=40):
    """A cloth or paper shade: bottom radius r0, top r1."""
    m = shade_mat(c)
    lathe([(r0, 0), (r0 + (r1 - r0) * 0.5, h * 0.5), (r1, h)], m, "Shade", sides, loc=(x, y, z))
    for r, q in ((r0, 0), (r1, h)):
        lathe([(r + 0.003, q - 0.006), (r + 0.004, q + 0.006), (r - 0.002, q + 0.006)], brass(), "Shade rim", sides, loc=(x, y, z))


def table_lamp(x, y, z, k=2600, watts=14, body="#6f8f8a", c="#ead2a0", s=1.0, stick=False):
    prof = [(0, 0), (0.07, 0), (0.07, 0.015), (0.02, 0.03), (0.012, 0.06), (0.012, 0.24), (0.018, 0.25), (0.006, 0.27)] if stick else \
           [(0, 0), (0.05, 0), (0.055, 0.012), (0.045, 0.02), (0.075, 0.07), (0.085, 0.12), (0.06, 0.19), (0.025, 0.225), (0.012, 0.25), (0.008, 0.28)]
    lathe([(r * s, q * s) for r, q in prof], brass() if stick else surf("glaze " + body, body, 0.15, coat=0.6), "Lamp", 28, loc=(x, y, z))
    shade(x, y, z + 0.27 * s, 0.17 * s, 0.1 * s, 0.21 * s, c)
    point(x, y, z + 0.36 * s, k, watts)


def floor_lamp(x, y, k=2600, watts=26, h=1.6, c="#e6c890", m=None):
    lathe([(0, 0), (0.14, 0), (0.14, 0.02), (0.03, 0.04), (0.014, 0.07), (0.014, h * 0.5), (0.02, h * 0.51), (0.014, h * 0.52), (0.012, h - 0.2)], m or brass(), "Standard lamp", 24, loc=(x, y, 0))
    shade(x, y, h - 0.25, 0.23, 0.13, 0.27, c)
    point(x, y, h - 0.12, k, watts)


def pendant(x, y, k=2700, watts=45, drop=0.55, r=0.2, c="#e9d9b4", kind="cone", shadow=True):
    H = S["H"]
    lathe([(0, 0), (0.05, 0), (0.045, -0.02), (0.01, -0.035)], white(), "Rose", 20, loc=(x, y, H))
    tube([(x, y, H), (x, y, H - drop + 0.1)], 0.004, iron(), "Flex", res=2)
    if kind == "cone":
        shade(x, y, H - drop - 0.05, r, r * 0.5, r * 0.8, c)
    elif kind == "drum":
        shade(x, y, H - drop - 0.05, r, r, r * 0.8, c)
    elif kind == "globe":
        o = lathe([(0.001, -r * 0.9)] + [(r * 0.9 * math.cos(a), r * 0.9 * math.sin(a)) for a in np.linspace(-1.5, 1.35, 16)], shade_mat("#f4ead6"), "Globe", 32, loc=(x, y, H - drop + 0.02))
        o.visible_shadow = False
    elif kind == "enamel":
        o = lathe([(r, 0), (r * 0.98, 0.02), (r * 0.6, r * 0.42), (0.05, r * 0.6), (0.03, r * 0.8), (0.001, r * 0.85)], surf("enamel " + c, c, 0.2, coat=0.5, dirt=0), "Shade", 36, loc=(x, y, H - drop - 0.02))
        o.visible_shadow = shadow
        bulb(x, y, H - drop - 0.01, k, 0)
    point(x, y, H - drop + (0.02 if kind != "enamel" else -0.03), k, watts, 0.04)


def bulb(x, y, z, k=2500, watts=40, s=1.0, flex=False):
    """A bare bulb, hanging: z is the middle of the glass."""
    o = lathe([(0.001, -0.035), (0.018, -0.031), (0.03, -0.012), (0.03, 0.006), (0.02, 0.03), (0.013, 0.045), (0.013, 0.05)], glow(k, 22), "Bulb", 18, loc=(x, y, z), scale=s)
    o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
    lathe([(0.015, 0.045), (0.018, 0.05), (0.018, 0.09), (0.008, 0.1)], iron(), "Holder", 14, loc=(x, y, z), scale=s)
    if flex:
        tube([(x, y, z + 0.09), (x + 0.004, y, (z + S["H"]) / 2), (x, y, S["H"])], 0.0035, iron(), "Flex", res=2)
        lathe([(0, 0), (0.045, 0), (0.04, -0.02), (0.008, -0.03)], white(), "Rose", 18, loc=(x, y, S["H"]))
    if watts:
        point(x, y, z, k, watts, 0.03 * s)


def ceiling_bowl(x, y, k=2700, watts=45, r=0.17):
    """Glass close to the ceiling."""
    H = S["H"]
    lathe([(r * 1.04, 0), (r * 1.04, -0.02), (r * 0.98, -0.03)], brass(), "Bowl ring", 36, loc=(x, y, H))
    lathe([(r, -0.02), (r * 0.94, -0.055), (r * 0.7, -0.095), (r * 0.35, -0.115), (0.001, -0.12)], shade_mat("#f6eeda"), "Bowl", 36, loc=(x, y, H))
    point(x, y, H - 0.06, k, watts * 0.7, 0.03)
    point(x, y, H - 0.17, k, watts * 0.4, 0.09)


def sconce(x, z, k=2500, watts=9, c="#f0dcae"):
    """On a wall, in the wall's frame."""
    lathe([(0.0, 0), (0.05, 0), (0.045, 0.012), (0.0, 0.02)], brass(), "Plate", 20, loc=(x, 0, z), rot=(pi / 2, 0, 0))
    tube([(x, -0.015, z), (x, -0.07, z - 0.03), (x, -0.1, z), (x, -0.1, z + 0.03)], 0.006, brass(), "Arm", res=3)
    shade(x, -0.1, z + 0.03, 0.07, 0.045, 0.1, c, 24)
    point(x, -0.1, z + 0.08, k, watts, 0.02)


def tube_light(x, y, long=1.2, k=4300, watts=36, along="x", on=True, drop=0.0):
    """A fluorescent batten on the ceiling."""
    H = S["H"] - drop
    w, d = (long, 0.09) if along == "x" else (0.09, long)
    box(x, y, H - 0.055, w + 0.04, d + (0.04 if along == "y" else 0), 0.055, white(), 0.008, "Batten")
    a, b = ((x - long / 2, y), (x + long / 2, y)) if along == "x" else ((x, y - long / 2), (x, y + long / 2))
    o = tube([(*a, H - 0.078), (*b, H - 0.078)], 0.016, glow(k, 9) if on else paint("#b9bab4"), "Tube", res=3)
    for q in (a, b):
        box(q[0], q[1], H - 0.1, 0.03, 0.03, 0.05, white(), 0.004, "Cap")
    if drop:
        for q in (a, b):
            tube([(q[0], q[1], H), (q[0], q[1], S["H"])], 0.005, iron(), "Chain", res=2)
    if on:
        o.visible_diffuse = False
        l = K.light("area", (x, y, H - 0.1), k, watts, "lit", long if along == "x" else 0.05, size_y=0.05 if along == "x" else long)
        point(x, y, H - 0.14, k, watts * 0.25, 0.1)


# ---------------------------------------------------------------- hung on a wall (the wall's frame)
_art = {}


def picture(x, z, w, h, seed=0, frame=None, mount=True):
    m = frame or wood(("walnut", "oak", "black")[seed % 3])
    t = 0.022 + 0.012 * (seed % 3)
    for a, b, c, d in ((x, z + h - t, w, t), (x, z, w, t)):
        box(a, -0.014, b, c, 0.028, d, m, 0.004, "Frame")
    for s in (-1, 1):
        box(x + s * (w / 2 - t / 2), -0.014, z, t, 0.028, h, m, 0.004, "Frame")
    if seed not in _art:
        _art[seed] = image(f"art {seed}", art_image(seed))
    q = 0.0
    if mount and seed % 3 != 2:
        q = min(w, h) * 0.12
        box(x, -0.005, z + t, w - 2 * t, 0.006, h - 2 * t, paint("#d8d0bb", 0.8, stain=0.1), 0, "Mount")
    pic(x, -0.0095, z + t + q, w - 2 * t - 2 * q, h - 2 * t - 2 * q, _art[seed])


def poster(x, z, w, h, seed):
    if seed not in _art:
        _art[seed] = image(f"art {seed}", art_image(seed))
    o = pic(x, -0.004, z, w, h, _art[seed], "Poster")
    o.rotation_euler[1] = R.uniform(-0.012, 0.012)


def mirror(x, z, w, h, m=None, round_=False):
    g = surf("mirror", (0.8, 0.8, 0.79), 0.03, metal=1.0, dirt=0, stain=0.15)
    if round_:
        lathe([(0, 0.012), (w / 2, 0.012)], g, "Mirror", 40, loc=(x, 0, z), rot=(pi / 2, 0, 0))
        lathe([(w / 2 - 0.01, 0.012), (w / 2, 0.024), (w / 2 + 0.02, 0.012), (w / 2 + 0.02, 0)], m or brass(), "Mirror rim", 40, loc=(x, 0, z), rot=(pi / 2, 0, 0))
    else:
        box(x, -0.01, z - 0.02, w + 0.05, 0.02, h + 0.05, m or wood("mahogany"), 0.006, "Mirror frame")
        box(x, -0.0215, z + 0.005, w, 0.003, h, g, 0.001, "Mirror")


def clock(x, z, r=0.14, m=None):
    lathe([(r, 0), (r, 0.03), (r * 0.94, 0.04), (r * 0.9, 0.032)], m or wood("black"), "Clock", 36, loc=(x, 0, z), rot=(pi / 2, 0, 0))
    lathe([(0, 0.03), (r * 0.92, 0.03)], paint("#e6e0cf", 0.4, stain=0), "Face", 36, loc=(x, 0, z), rot=(pi / 2, 0, 0))
    b = Bits()
    for i in range(12):
        a = i * pi / 6
        b.box(x + r * 0.78 * math.sin(a), -0.032, z + r * 0.78 * math.cos(a) - 0.006, 0.006, 0.002, 0.014, "#1a1815")
    b.box(x, -0.034, z, 0.007, 0.002, r * 0.7, "#1a1815", lean=2.1)
    b.box(x, -0.034, z, 0.01, 0.002, r * 0.5, "#1a1815", lean=-0.9)
    b.done()


def door(x, m=None, w=0.78, h=2.0, trim=None, panels=((0.14, 0.78), (0.96, 1.86)), glazed=False, knob=1, ajar=False):
    m, trim = m or surf("door", "#b9ad92", 0.35), trim or surf("trim", "#cfc6b2", 0.4)
    before = set(C.scene.objects)
    box(x, 0.016, 0, w + 0.18, 0.03, h + 0.09, trim, 0, "Door lining")      # stands clear of any rail on the wall
    for s in (-1, 1):
        box(x + s * (w / 2 + 0.045), -0.016, 0, 0.09, 0.032, h + 0.09, trim, 0.008, "Architrave")
    box(x, -0.017, h + 0.002, w + 0.18, 0.034, 0.09, trim, 0.008, "Architrave")
    box(x, -0.006, 0.006, w, 0.012, h - 0.004, m, 0.002, "Door")
    q = 0.1
    for a, b in ((-w / 2 + q / 2, q), (w / 2 - q / 2, q), (0, q * 0.8)):
        box(x + a, -0.014, 0.006, b, 0.016, h - 0.01, m, 0.004, "Stile")
    zs = [0.006] + [z for p in panels for z in p] + [h]
    for i in range(0, len(zs), 2):
        lo, hi = (zs[i], zs[i + 1])
        hi = min(hi, h) if i + 2 < len(zs) else h - 0.004
        box(x, -0.0138, lo if i == 0 else lo, w - 0.02, 0.016, max(0.05, hi - lo) if i == 0 or i + 2 >= len(zs) else hi - lo, m, 0.004, "Rail")
    if glazed:
        box(x, -0.012, 1.15, w - 0.2, 0.016, h - 1.3, surf("frosted", "#6a7f86", 0.25, dirt=0), 0.002, "Glass")
    lathe([(0.0, 0), (0.024, 0), (0.02, 0.012), (0.01, 0.02), (0.01, 0.035), (0.026, 0.045), (0.028, 0.06), (0.018, 0.072), (0, 0.074)], brass(), "Knob", 18, loc=(x + knob * (w / 2 - 0.055), -0.02, 1.0), rot=(pi / 2, 0, 0))
    for o in set(C.scene.objects) - before:
        o.location.y -= 0.03


def night_window(x, z, w, h, trim=None, bars=(2, 2), k=(0.02, 0.05, 0.10), sill=True):
    """A window in a back wall: the dark yard behind, faintly blue."""
    trim = trim or surf("trim", "#cfc6b2", 0.4)
    quad([(x - w / 2, -0.004, z), (x + w / 2, -0.004, z), (x + w / 2, -0.004, z + h), (x - w / 2, -0.004, z + h)], surf("night glass", (0.004, 0.006, 0.01), 0.06, dirt=0, stain=0, coat=1.0), "Night")
    q = quad([(x - w / 2, -0.005, z), (x + w / 2, -0.005, z), (x + w / 2, -0.005, z + h), (x - w / 2, -0.005, z + h)], sky_glass(), "Sky")
    for s in (-1, 1):
        box(x + s * (w / 2 + 0.035), -0.02, z - 0.03, 0.08, 0.04, h + 0.1, trim, 0.008, "Casing")
    box(x, -0.02, z + h - 0.01, w + 0.16, 0.045, 0.08, trim, 0.008, "Casing")
    if sill:
        box(x, -0.05, z - 0.04, w + 0.2, 0.1, 0.035, trim, 0.008, "Sill")
    for i in range(1, bars[0]):
        box(x - w / 2 + w * i / bars[0], -0.012, z, 0.025, 0.02, h, trim, 0.004, "Bar")
    for i in range(1, bars[1]):
        box(x, -0.014, z + h * i / bars[1] - 0.015, w, 0.026, 0.032, trim, 0.004, "Bar")


def sky_glass():
    if "sky glass" not in _m:
        g = Graph("sky glass")
        z = g.split(g.node("TexCoord").outputs["Generated"])[2]
        c = g.mix(g.fit(z, 0.0, 1.0), (0.011, 0.010, 0.009), (0.004, 0.007, 0.011))
        e = g.node("Emission", {0: c, 1: 0.45}).outputs[0]
        _m["sky glass"] = g.finish(g.node("AddShader", {0: e, 1: g.node("MixShader", {0: 0.05, 1: g.node("BsdfTransparent", {0: (0, 0, 0)}).outputs[0], 2: g.node("BsdfGlossy", {1: 0.05}).outputs[0]}).outputs[0]}).outputs[0])
    return _m["sky glass"]


def curtain(x0, x1, z0, z1, m, deep=0.05, folds=None, seed=0, rod=True):
    """Hanging cloth between x0 and x1 on a wall."""
    r = np.random.default_rng(seed)
    w = x1 - x0
    folds = folds or max(3, int(w / 0.085))
    n, rows = folds * 10, 10
    ph = np.cumsum(r.uniform(0.7, 1.3, n + 1)); ph = ph / ph[-1] * folds * 2 * pi
    v = []
    for j in range(rows + 1):
        t = j / rows
        for i in range(n + 1):
            u = i / n
            a = deep * (0.55 + 0.45 * (1 - t)) * (1 + 0.3 * math.sin(i * 0.31 + seed))
            v.append((x0 + w * u + 0.012 * math.sin(ph[i] * 0.5 + t * 2), -deep - 0.012 + a * math.sin(ph[i]) + 0.01 * math.sin(3 * u + 5 * t), z0 + (z1 - z0) * t))
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(rows) for i in range(n)]
    mesh(v, f, m, "Curtain", smooth=180)
    if rod:
        tube([(x0 - 0.05, -deep, z1 + 0.012), (x1 + 0.05, -deep, z1 + 0.012)], 0.011, brass(), "Rod", res=3)


def drapes(m, wide=0.62, top=None, seed=0, low=0.05, walls=("left", "right")):
    """Curtains half drawn: they hang on the side walls just inside the window."""
    H = S["H"]
    for i, w in enumerate(walls):
        with against(w, 0):
            a, b = (0.06, wide) if w == "left" else (-wide, -0.06)
            curtain(a, b, low, top or H - 0.22, m, 0.055, seed=seed + i)


def radiator(x, w=0.7, h=0.6, z=0.12, m=None):
    m = m or surf("radiator", "#c9c0ab", 0.35)
    n = int(w / 0.06)
    for i in range(n):
        box(x - w / 2 + 0.03 + i * 0.06, -0.085, z, 0.05, 0.11, h, m, 0.022, "Radiator", 3)
    tube([(x + w / 2, -0.08, z + 0.05), (x + w / 2 + 0.06, -0.08, z + 0.05), (x + w / 2 + 0.06, -0.08, 0)], 0.012, m, "Pipe", res=3)


def coats(x, z=1.65, n=4, cols=("#3a3f45", "#6b4a2c", "#27312b", "#7a2f28", "#8a7f68"), w=0.8):
    box(x, -0.012, z, w, 0.024, 0.1, wood("oak", 1), 0.006, "Coat rail")
    for i in range(n):
        px = x - w / 2 + w * (i + 0.5) / n
        tube([(px, -0.02, z + 0.05), (px, -0.07, z + 0.04), (px, -0.08, z + 0.075)], 0.006, brass(), "Hook", res=2)
        if i < len(cols) and cols[i]:
            h = R.uniform(0.75, 1.1)
            v, f = [], []
            for j in range(9):
                t = j / 8
                for a in range(20):
                    b = 2 * pi * a / 20
                    r = (0.05 + 0.1 * min(1, t * 3.5)) * (1 + 0.12 * math.sin(5 * b + i) * t) + 0.03 * t
                    v.append((px + r * 1.05 * math.cos(b), -0.085 + 0.065 * math.sin(b) * (0.6 + 0.5 * t), z + 0.06 - h * t))
            f = [(j * 20 + a, j * 20 + (a + 1) % 20, (j + 1) * 20 + (a + 1) % 20, (j + 1) * 20 + a) for j in range(8) for a in range(20)]
            mesh(v, f, cloth(cols[i]), "Coat", smooth=180)


# ---------------------------------------------------------------- furniture (the wall's frame, back at y 0)
def cabinet(x, w, h, d, m, doors=2, drawers=0, z=0.0, legs=0.0, top=None, knob=None, y=0.0, drawer_h=0.16, rows=1, over=0.015):
    """Carcass, plinth or legs, drawers on top, doors below, each a leaf with a shadow gap."""
    knob = knob or brass()
    a = z + legs
    if legs:
        for sx in (-1, 1):
            for sy in (0.06, d - 0.06):
                lathe([(0.012, 0), (0.02, legs)], m, "Leg", 12, loc=(x + sx * (w / 2 - 0.07), y - sy, z))
    elif z == 0:
        box(x, y - d / 2 + 0.02, 0, w - 0.02, d - 0.04, 0.07, iron(), 0, "Plinth")
        a = 0.06
    t = z + h
    box(x, y - d / 2, a, w, d, t - a - 0.022, m, 0.005, "Carcass")
    box(x, y - d / 2 - over / 2, t - 0.024, w + over * 2, d + over, 0.024, top or m, 0.006, "Top")
    dz = drawer_h * (1 if drawers else 0)
    f = y - d
    rows_ = rows if drawers else 0
    for r in range(rows_):
        for i in range(drawers):
            q = w / drawers
            px = x - w / 2 + q * (i + 0.5)
            box(px, f - 0.008, t - 0.035 - dz * (r + 1), q - 0.014, 0.018, dz - 0.01, m, 0.005, "Drawer")
            for k in ((-0.25, 0.25) if q > 0.6 else (0,)):
                lathe([(0.006, 0), (0.006, 0.014), (0.015, 0.02), (0.012, 0.03), (0, 0.032)], knob, "Knob", 12, loc=(px + k * q, f - 0.017, t - 0.035 - dz * (r + 0.55)), rot=(pi / 2, 0, 0))
    lo, hi = a + 0.012, t - 0.035 - dz * rows_
    if doors and hi - lo > 0.1:
        for i in range(doors):
            q = w / doors
            px = x - w / 2 + q * (i + 0.5)
            box(px, f - 0.008, lo, q - 0.012, 0.018, hi - lo - 0.008, m, 0.005, "Leaf")
            box(px, f - 0.019, lo + 0.06, q - 0.13, 0.008, hi - lo - 0.13, m, 0.006, "Leaf panel")
            s = 1 if i % 2 == 0 else -1
            if doors == 1:
                s = 1
            lathe([(0.006, 0), (0.006, 0.014), (0.015, 0.02), (0.012, 0.03), (0, 0.032)], knob, "Knob", 12, loc=(px + s * (q / 2 - 0.045), f - 0.017, lo + (hi - lo) * 0.62), rot=(pi / 2, 0, 0))


BOOKS = ["#5a2320", "#26384a", "#3b4a31", "#7a5b33", "#b09a6c", "#8c3b2a", "#2b2622", "#c4b48f", "#4e6670", "#6e4a5a", "#a7702f", "#d2c7ac", "#3f2a1d", "#91302b"]


def books(b, x0, x1, y, z, h=0.24, deep=0.17, rng=None, cols=BOOKS, full=0.95):
    """A row of books, some leaning, some lying."""
    r = rng or R
    x = x0
    while x < x1 - 0.02:
        if r.random() > full:
            x += r.uniform(0.05, 0.16)
            continue
        if r.random() < 0.06 and x1 - x > 0.25:
            q = z
            for _ in range(r.randint(2, 4)):
                t = r.uniform(0.02, 0.04)
                b.box(x + 0.11, y, q, r.uniform(0.18, 0.22), deep * 0.8, t, r.choice(cols), r.uniform(-0.1, 0.1))
                q += t
            x += 0.23
            continue
        t, hh = r.uniform(0.014, 0.045), h * r.uniform(0.62, 0.98)
        if x + t > x1:
            break
        c = r.choice(cols)
        l = 0.16 if r.random() < 0.05 else 0
        b.box(x + t / 2, y + r.uniform(-0.012, 0.012), z, t, deep * r.uniform(0.8, 1), hh, c, lean=-l)
        if r.random() < 0.5:
            b.box(x + t / 2, y - deep / 2 - 0.003 + 0.004, z + hh * 0.72, t * 1.02, 0.03, hh * 0.08, "#c9a95e" if r.random() < 0.6 else "#e0d8c0", lean=-l)
        x += t + 0.001 + (0.03 if l else 0)


BOTTLE = [(0, 0), (0.037, 0), (0.038, 0.01), (0.038, 0.17), (0.033, 0.195), (0.014, 0.235), (0.013, 0.28), (0.016, 0.283), (0.015, 0.3), (0, 0.302)]
JAR = [(0, 0), (0.045, 0), (0.047, 0.01), (0.047, 0.11), (0.038, 0.125), (0.04, 0.13), (0.041, 0.155), (0, 0.158)]
TIN = [(0, 0), (0.038, 0), (0.038, 0.105), (0.034, 0.107), (0.0, 0.105)]
VASE = [(0, 0), (0.04, 0), (0.06, 0.05), (0.07, 0.1), (0.05, 0.16), (0.03, 0.2), (0.04, 0.23), (0.03, 0.225)]
PLATE_COLS = ["#d8d3c4", "#cdd6d8", "#d9c9a0", "#a9c0c4", "#c7886a"]
TINS = ["#a8322a", "#d6a83c", "#3e6b4a", "#2f4f7a", "#d8d0b8", "#c5672d", "#7b2a3c", "#5f8fa0", "#e3d9b8", "#2a2a28"]


def row(b, kind, x0, x1, y, z, h, cols=None, rng=None, deep=0.2, gaps=0.08):
    """Stock on a shelf."""
    r = rng or R
    x = x0
    if kind == "books":
        return books(b, x0, x1, y, z, h, deep, r, cols or BOOKS, 1 - gaps)
    while x < x1 - 0.03:
        if r.random() < gaps:
            x += r.uniform(0.05, 0.12)
            continue
        c = r.choice(cols or TINS)
        run = r.randint(2, 6)      # the same thing several times, as shops do
        if kind == "bottles":
            s = r.uniform(0.75, 1.05) * min(1, h / 0.3)
            for _ in range(run):
                if x + 0.08 * s > x1: break
                for dy in (0.0, 0.08):
                    b.turn(x + 0.04 * s, y - deep / 2 + 0.05 + dy, z, [(p, q, None if not (0.05 < q < 0.15) else None) for p, q in BOTTLE], c, s, 12)
                    b.turn(x + 0.04 * s, y - deep / 2 + 0.05 + dy, z, [(0.039, 0.05), (0.0392, 0.13)], r.choice(["#dcd2b2", "#cdbb8a", "#e6e0d0"]), s, 12)
                x += 0.084 * s
        elif kind == "jars":
            s = r.uniform(0.8, 1.2) * min(1, h / 0.17)
            for _ in range(run):
                if x + 0.1 * s > x1: break
                b.turn(x + 0.05 * s, y - deep / 2 + 0.06, z, [(p, q, "#4a3a2a" if q > 0.128 else None) for p, q in JAR], c, s, 14)
                x += 0.102 * s
        elif kind == "tins":
            s = r.uniform(0.85, 1.25)
            for _ in range(run):
                if x + 0.08 * s > x1: break
                for k in range(max(1, min(3, int(h / (0.108 * s))))):
                    b.turn(x + 0.04 * s, y - deep / 2 + 0.045, z + k * 0.106 * s, [(p, q, "#b9b6ab" if q < 0.004 or q > 0.105 else None) for p, q in TIN], c, s, 14)
                    b.turn(x + 0.04 * s, y - deep / 2 + 0.045, z + k * 0.106 * s, [(0.0385, 0.035), (0.0386, 0.075)], "#e2d8bc", s, 14)
                x += 0.08 * s
        elif kind == "boxes":
            w, hh = r.uniform(0.07, 0.2), h * r.uniform(0.45, 0.95)
            for _ in range(min(run, 4)):
                if x + w > x1: break
                k = 1 if hh > h * 0.5 else 2
                for j in range(k):
                    b.box(x + w / 2, y - r.uniform(0, 0.02), z + j * hh, w - 0.004, deep * 0.9, hh - 0.002, c)
                    b.box(x + w / 2, y - deep * 0.45 - 0.022, z + j * hh + hh * 0.3, w * 0.6, 0.003, hh * 0.35, "#e2d8bc" if r.random() < 0.7 else r.choice(TINS))
                x += w
        elif kind == "shoebox":
            w = 0.3
            if x + w > x1: break
            for j in range(int(h / 0.115)):
                b.box(x + w / 2, y, z + j * 0.113, w - 0.01, deep * 0.95, 0.11, r.choice(cols or TINS), r.uniform(-0.03, 0.03))
                b.box(x + w / 2, y - deep * 0.48, z + j * 0.113 + 0.02, 0.1, 0.004, 0.05, "#e6e0cf")
            x += w + 0.01
        elif kind == "plates":
            for _ in range(run):
                if x + 0.2 > x1: break
                b.turn(x + 0.1, y + 0.02, z + 0.1, [(0, 0), (0.06, 0.0), (0.095, 0.014)], c, 1, 24, "-y")
                b.turn(x + 0.1, y + 0.018, z + 0.1, [(0.075, 0.009), (0.09, 0.0165)], r.choice(["#3f5f88", "#a5483a", "#d8d3c4"]), 1, 24, "-y")
                x += 0.205
        elif kind == "cups":
            for _ in range(run):
                if x + 0.09 > x1: break
                b.turn(x + 0.045, y - 0.02, z, [(0, 0), (0.022, 0), (0.036, 0.03), (0.04, 0.065), (0.036, 0.063)], c, 1, 14)
                x += 0.095
        elif kind == "folds":
            w = r.uniform(0.24, 0.34)
            if x + w > x1: break
            q = z
            while q < z + h * 0.85:
                t = r.uniform(0.025, 0.05)
                b.blob(x + w / 2, y, q + t / 2, w * r.uniform(0.93, 1), deep * 0.95, t, r.choice(cols or BOOKS), 0.25)
                q += t
            x += w + 0.02
        elif kind == "loaves":
            for _ in range(run):
                if x + 0.15 > x1: break
                b.blob(x + 0.07, y - 0.02, z + 0.055, 0.13, deep * 1.1, 0.12, r.choice(["#b5742f", "#9a5a22", "#c98d45", "#7c4419"]), 0.7)
                x += 0.145
        elif kind == "vases":
            s = r.uniform(0.7, 1.2) * min(1, h / 0.25)
            if x + 0.14 * s > x1: break
            b.turn(x + 0.075 * s, y, z, VASE, c, s, 18)
            x += r.uniform(0.17, 0.3) * s
        elif kind == "radios":
            w, hh = r.uniform(0.3, 0.46), min(h * 0.92, r.uniform(0.2, 0.32))
            if x + w > x1: break
            radio(b, x + w / 2, y, z, w, 0.18, hh, r)
            x += w + 0.03
        elif kind == "sleeves":
            for _ in range(run):
                if x + 0.32 > x1: break
                b.box(x + 0.155, y, z, 0.31, 0.012, 0.31, r.choice(TINS + BOOKS))
                b.turn(x + 0.155, y - 0.007, z + r.uniform(0.12, 0.2), [(0, 0.001), (r.uniform(0.05, 0.11), 0.001)], r.choice(TINS), 1, 20, "-y")
                x += 0.32
        else:
            raise KeyError(kind)


def radio(b, x, y, z, w, d, h, r=R):
    c = r.choice(["#4a2a18", "#6b4326", "#d8cba8", "#7a2a24", "#2f2a26", "#5d7a70"])
    b.box(x, y, z, w, d, h, c)
    b.box(x - w * 0.17, y - d / 2 - 0.002, z + h * 0.15, w * 0.52, 0.004, h * 0.7, "#b99b62")
    for i in range(5):
        b.box(x - w * 0.17, y - d / 2 - 0.005, z + h * (0.22 + 0.12 * i), w * 0.5, 0.004, h * 0.03, c)
    b.box(x + w * 0.28, y - d / 2 - 0.002, z + h * 0.5, w * 0.3, 0.004, h * 0.32, "#e6d59a")
    for s in (0.2, 0.36):
        b.turn(x + w * s, y - d / 2, z + h * 0.25, [(0.018, 0), (0.016, 0.018), (0, 0.018)], "#d6c6a0", 1, 14, "-y")


def shelves(x, w, h, d, m, n=5, z=0.0, fill="books", y=0.0, back=None, cols=None, open_=False, seed=1, gaps=0.08, base=0.0, kind="satin"):
    """An open bookcase or shop fitting. fill: one kind or a list, one a shelf from the bottom."""
    r = random.Random(seed)
    if not open_:
        for s in (-1, 1):
            box(x + s * (w / 2 - 0.011), y - d / 2, z, 0.022, d, h, m, 0.003, "Side")
        box(x, y - 0.006, z, w - 0.02, 0.01, h, back or m, 0, "Shelf back")
        box(x, y - d / 2 - 0.006, z + h - 0.02, w + 0.03, d + 0.02, 0.03, m, 0.006, "Shelf top")
    q0 = z + (0.08 if z == 0 and not open_ else 0.0) + base
    step = (z + h - q0 - (0 if open_ else 0.02)) / n
    b = Bits()
    for i in range(n):
        q = q0 + i * step
        box(x, y - d / 2 - 0.002, q - 0.02, w - (0.0 if open_ else 0.044), d - 0.012, 0.022, m, 0.003, "Shelf")
        if open_:
            for s in (-1, 1):
                box(x + s * (w / 2 - 0.12), y - d * 0.4, q - 0.12, 0.02, d * 0.75, 0.1, m, 0.004, "Bracket")
        k = fill if not fill or isinstance(fill, str) else fill[i % len(fill)]
        if k:
            row(b, k, x - w / 2 + 0.035, x + w / 2 - 0.035, y - d / 2, q + 0.003, step - 0.035, cols, r, d * 0.8, gaps)
    if b.v:
        b.done(kind)


def bed(x, w=1.35, l=1.95, m=None, cover=None, sheet="#d9d2bf", head=0.55, z=0.42, pillows=2, seed=0, foot=0.1, turned=True):
    """Head against the wall."""
    m, cover = m or wood("walnut"), cover or cloth("#5a6b74")
    box(x, -0.025, 0.12, w + 0.08, 0.05, z + head, m, 0.02, "Headboard", 3)
    for s in (-1, 1):
        box(x + s * (w / 2 + 0.0), -l / 2, 0.18, 0.035, l, 0.16, m, 0.006, "Bed side")
        for y in (-0.1, -l + 0.05):
            box(x + s * (w / 2 - 0.03), y, 0, 0.06, 0.06, 0.2, m, 0.008, "Bed leg")
    box(x, -l, 0.12, w + 0.06, 0.04, 0.2 + foot, m, 0.012, "Footboard")
    soft(x, -l / 2 - 0.02, 0.24, w - 0.03, l - 0.08, z - 0.22, paint(sheet, 0.9), 0.14, name="Mattress")
    for i in range(pillows):
        soft(x + (i - (pillows - 1) / 2) * min(0.62, w / max(pillows, 1)), -0.27, z - 0.02, 0.58, 0.38, 0.15, paint("#e3ddcd", 0.9), 0.45, rot=(0.25, 0, R.uniform(-0.06, 0.06)), name="Pillow")
    blanket(x, -0.52, w, l - 0.55, z, cover, seed=seed)
    if turned:
        soft(x, -0.56, z - 0.005, w + 0.06, 0.2, 0.05, paint(sheet, 0.9), 0.35, name="Turned sheet")


def blanket(x, y, w, l, z, m, drop=0.27, seed=0, both=True):
    """Lies on the bed from y toward the foot and hangs over the edges."""
    r = np.random.default_rng(seed)
    px, py = r.uniform(0, 6, 5), r.uniform(0, 6, 5)
    nx, ny = 56, 60
    v = []
    for j in range(ny + 1):
        t = j / ny * (l + drop * 0.5)
        for i in range(nx + 1):
            u = -w / 2 - drop + (w + 2 * drop) * i / nx
            over = max(0, abs(u) - w / 2)
            fo = max(0, t - l)
            wr = sum(math.sin(u * (5 + 3 * k) + t * (4 - k * 2.3) + px[k]) * math.sin(t * (3 + 2 * k) + py[k]) for k in range(4)) * 0.008
            edge = 0.02 + 0.018 * math.sin(t * 22 + px[0]) * min(1, over / 0.1)
            fx = math.copysign(min(abs(u), w / 2) + (edge if over else 0) * min(1, over / 0.04 if over else 0), u)
            v.append((x + fx, y - min(t, l) - (0.02 + 0.012 * math.sin(u * 20)) * min(1, fo * 20), z + 0.055 + wr - 0.9 * over - 0.9 * fo - 0.012 * (abs(u) / w * 2) ** 4))
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    mesh(v, f, m, "Blanket", smooth=180)


def daybed(x, l=1.9, w=0.85, m=None, cover=None, z=0.42, seed=0):
    """A single bed along the wall, pillow at the right-hand end."""
    m, cover = m or wood("oak"), cover or cloth("#7a4636")
    for s in (-1, 1):
        box(x + s * l / 2, -w / 2, 0, 0.04, w, z + (0.4 if s > 0 else 0.22), m, 0.012, "Bed end")
    box(x, -w + 0.02, 0.18, l, 0.03, 0.14, m, 0.005, "Bed side")
    soft(x, -w / 2, 0.24, l - 0.05, w - 0.04, z - 0.22, paint("#d9d2bf", 0.9), 0.14, name="Mattress")
    soft(x + l / 2 - 0.27, -w / 2, z - 0.02, 0.4, 0.6, 0.15, paint("#e3ddcd", 0.9), 0.45, name="Pillow")
    e = put(None, "Turn", (x + l / 2 - 0.5, -w / 2, 0), (0, 0, -pi / 2))
    before = set(C.scene.objects)
    blanket(0, 0, w - 0.02, l - 0.56, z, cover, 0.25, seed)
    for o in set(C.scene.objects) - before:
        o.parent = e


def sofa(x, w=1.7, m=None, d=0.82, seat=0.42, back=0.8, legs=0.1, seats=2, pillows=(), wm=None):
    m = m or cloth("#5d6b52")
    for sx in (-1, 1):
        for y in (-0.1, -d + 0.07):
            lathe([(0.012, 0), (0.022, legs)], wm or wood("walnut"), "Leg", 12, loc=(x + sx * (w / 2 - 0.08), y, 0))
        soft(x + sx * (w / 2 - 0.09), -d / 2, legs, 0.18, d - 0.02, seat + 0.17 - legs, m, 0.2, name="Arm")
    soft(x, -d / 2 - 0.02, legs, w - 0.1, d - 0.06, 0.2, m, 0.14, name="Sofa base")
    soft(x, -0.13, legs + 0.05, w - 0.12, 0.24, back - legs - 0.05, m, 0.2, name="Sofa back")
    q = (w - 0.36) / seats
    for i in range(seats):
        px = x - (w - 0.36) / 2 + q * (i + 0.5)
        soft(px, -d / 2 - 0.08, seat - 0.15, q - 0.01, d - 0.26, 0.18, m, 0.22, name="Seat")
        soft(px, -0.27, seat, q - 0.015, 0.18, back - seat - 0.02, m, 0.3, rot=(-0.16, 0, 0), name="Back cushion")
    for i, c in enumerate(pillows):
        s = (-1, 1, 0)[i % 3]
        soft(x + s * (w / 2 - 0.36), -0.42, seat + 0.02, 0.38, 0.14, 0.36, c, 0.5, rot=(-0.35, 0.1 * s, 0.12 * s), name="Scatter cushion")


def armchair(x, m=None, w=0.78, **kw):
    sofa(x, w, m, seats=1, **kw)


def table(x, w, d, h=0.74, m=None, y=None, leg=0.045, cloth_=None):
    m = m or wood("oak")
    y = -d / 2 - 0.03 if y is None else y
    box(x, y, h - 0.03, w, d, 0.03, m, 0.006, "Table top")
    box(x, y, h - 0.11, w - 0.1, d - 0.1, 0.08, m, 0.003, "Apron")
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(x + sx * (w / 2 - leg), y + sy * (d / 2 - leg), 0, leg, leg, h - 0.03, m, 0.006, "Table leg")
    if cloth_:
        v, f = [], []
        box(x, y, h - 0.002, w + 0.03, d + 0.03, 0.006, cloth_, 0.002, "Tablecloth")
        for s, a, b in ((0, w + 0.03, d + 0.03),):
            p = [(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2), (-a / 2, -b / 2)]
            pts = []
            for (x0, y0), (x1, y1) in zip(p, p[1:]):
                n = 24
                pts += [(x + x0 + (x1 - x0) * i / n, y + y0 + (y1 - y0) * i / n) for i in range(n)]
            pts.append(pts[0])
            v = [(px + (px - x) * 0.03 * k * math.sin(i * 0.9), py + (py - y) * 0.05 * k * math.sin(i * 0.9), h - 0.2 * k) for k in (0, 0.5, 1) for i, (px, py) in enumerate(pts)]
            n = len(pts)
            mesh(v, [(k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i) for k in range(2) for i in range(n - 1)], cloth_, "Cloth edge", smooth=180)


def rug(x, y, w, d, seed=0, yaw=0.0):
    k = f"rug {seed}"
    if k not in _art:
        _art[k] = image(k, rug_image(seed))
    o = pic(x, y, 0.012, w, d, _art[k], "Rug", 0.95, up=True)
    o.rotation_euler[2] = yaw
    e = box(0, 0, 0, w + 0.01, d + 0.01, 0.0115, cloth("#7a6a50"), 0.003, "Rug edge")
    e.location, e.rotation_euler = (x, y, 0), (0, 0, yaw)


def fireplace(x, m=None, w=1.25, h=1.12, fire=2000, watts=8, tiles=None, gas=False):
    m = m or surf("mantel", "#b9ad98", 0.4)
    ow, oh = 0.52, 0.62
    for s in (-1, 1):
        box(x + s * (ow / 2 + (w - ow) / 4), -0.06, 0, (w - ow) / 2 - 0.0, 0.12, h - 0.08, m, 0.01, "Jamb")
        box(x + s * (ow / 2 + 0.05), -0.066, 0, 0.09, 0.13, oh + 0.05, tiles or paint("#3d5a55", 0.15), 0.004, "Tiles")
    box(x, -0.06, oh, w, 0.12, h - oh - 0.08, m, 0.01, "Lintel")
    box(x, -0.09, h - 0.08, w + 0.14, 0.2, 0.035, m, 0.01, "Shelf")
    box(x, -0.08, h - 0.115, w + 0.06, 0.16, 0.04, m, 0.012, "Moulding")
    box(x, -0.008, 0, ow, 0.012, oh, surf("soot", (0.006, 0.005, 0.005), 0.9), 0, "Firebrick")
    box(x, -0.23, 0, w * 0.95, 0.36, 0.025, tiles or paint("#3d5a55", 0.15), 0.004, "Hearth")
    if gas:
        for i in range(5):
            box(x - 0.16 + i * 0.08, -0.05, 0.12, 0.06, 0.03, 0.34, glow(1900, 2.4), 0.008, "Radiant")
        box(x, -0.07, 0.05, 0.5, 0.07, 0.07, brass(), 0.01, "Fire front")
        box(x, -0.07, 0.47, 0.5, 0.07, 0.05, brass(), 0.01, "Fire front")
    else:
        b, g = Bits(), Bits()
        for i in range(34):
            (g if i % 3 == 0 else b).blob(x + R.uniform(-0.2, 0.2), -0.07 + R.uniform(-0.035, 0.02), 0.1 + R.uniform(0, 0.14), 0.07, 0.06, 0.055, "#120d0a", 0.7, R.random() * 3)
        b.done("matt")
        o = g.done(glow(1500, 5), "Embers")
        for i in range(6):
            tube([(x - 0.22 + i * 0.088, -0.12, 0.05), (x - 0.22 + i * 0.088, -0.12, 0.2)], 0.007, iron(), "Grate", res=2)
        for q in (0.06, 0.2):
            tube([(x - 0.24, -0.12, q), (x + 0.24, -0.12, q)], 0.008, iron(), "Grate", res=2)
    if watts:
        K.light("area", (x, -0.16, 0.25), fire, watts, "lit", 0.4, aim=(x, -1.2, 0.1), size_y=0.25)


def television(x, y, z, k=(0.35, 0.6, 1.0), watts=9, w=0.62, m=None, legs=0.0, on=True):
    """A set that is on: the picture is only light."""
    m = m or wood("teak")
    h = w * 0.72
    box(x, y, z, w, 0.4, h, m, 0.015, "Television")
    f = y - 0.2
    box(x - w * 0.09, f - 0.004, z + h * 0.1, w * 0.74, 0.02, h * 0.8, paint("#2a2723", 0.4), 0.02, "Mask")
    if "tv" not in _m:
        g = Graph("tv")
        t = g.node("TexCoord").outputs["Generated"]
        n = g.fit(g.noise(3.2, 2, 0.4, t), 0.35, 0.65)
        c = g.mix(n, (0.12, 0.2, 0.42), (0.55, 0.75, 1.0))
        _m["tv"] = g.finish(g.node("Emission", {0: c, 1: 1.0}).outputs[0])
    v, fc = blob_mesh(w * 0.66, 0.05, h * 0.68, 0.22, 36, 18)
    mesh(v, fc, _m["tv"] if on else surf("dead screen", (0.01, 0.013, 0.012), 0.05, dirt=0), "Screen", smooth=180, loc=(x - w * 0.09, f - 0.01, z + h * 0.5))
    b = Bits()
    for i in range(2):
        b.turn(x + w * 0.39, f - 0.002, z + h * (0.75 - 0.2 * i), [(0.026, 0), (0.024, 0.02), (0, 0.022)], "#c9c2ae", 1, 16, "-y")
    for i in range(5):
        b.box(x + w * 0.39, f - 0.003, z + h * (0.14 + 0.06 * i), w * 0.13, 0.004, 0.012, "#a99b7a")
    b.done()
    if legs:
        for s in (-1, 1):
            for q in (0.1, -0.12):
                lathe([(0.009, -legs), (0.016, 0)], m, "Leg", 10, loc=(x + s * (w / 2 - 0.08), y + q, z))
    if on:
        K.light("area", (x - w * 0.09, f - 0.06, z + h * 0.5), k, watts, "lit", w * 0.6, aim=(x - w * 0.09, f - 2, z + h * 0.6), size_y=h * 0.6)


def piano(x, m=None):
    m = m or wood("black", gloss=0.15)
    box(x, -0.17, 0, 1.4, 0.34, 1.2, m, 0.01, "Piano")
    box(x, -0.3, 0.6, 1.4, 0.32, 0.12, m, 0.012, "Key bed")
    box(x, -0.18, 1.2, 1.46, 0.4, 0.03, m, 0.01, "Lid")
    for s in (-1, 1):
        box(x + s * 0.66, -0.4, 0, 0.07, 0.07, 0.6, m, 0.012, "Piano leg")
    b = Bits()
    b.box(x, -0.4, 0.72, 1.2, 0.13, 0.012, "#e0d8c4")
    for i in range(36):
        if i % 7 not in (2, 6):
            b.box(x - 0.58 + i * 0.033, -0.375, 0.73, 0.014, 0.08, 0.012, "#12100e")
    b.box(x, -0.36, 0.95, 0.34, 0.01, 0.24, "#e6dfca"); b.box(x + 0.001, -0.366, 0.96, 0.004, 0.004, 0.22, "#5a5040")
    b.done()


# ---------------------------------------------------------------- kitchens
def kitchen_run(x, w, m=None, top=None, d=0.55, h=0.88, sink=None, units=None, tiles=None, tile_h=0.55, wall_units=True, wall_m=None):
    m, top = m or paint("#a9b8a2", 0.35), top or surf("counter", "#b7a98c", 0.3)
    n = units or max(1, round(w / 0.5))
    for i in range(n):
        q = w / n
        px = x - w / 2 + q * (i + 0.5)
        cabinet(px, q - 0.004, h - 0.03, d, m, 1 if q < 0.6 else 2, 1, over=0, knob=steel())
    box(x, -d / 2 - 0.01, h - 0.03, w + 0.01, d + 0.03, 0.035, top, 0.008, "Worktop")
    if tiles:
        box(x, -0.005, h, w, 0.01, tile_h, tiles, 0, "Splashback")
    if sink is not None:
        s = steel()
        box(sink, -d / 2, h - 0.004, 0.5, 0.4, 0.014, white(), 0.006, "Sink rim")
        box(sink, -d / 2, h + 0.0105, 0.42, 0.32, 0.002, surf("sink bowl", "#77756c", 0.2), 0, "Bowl")
        tube([(sink, -0.06, h), (sink, -0.06, h + 0.22), (sink, -0.1, h + 0.27), (sink, -0.18, h + 0.26), (sink, -0.2, h + 0.2)], 0.012, s, "Tap", res=3)
        for q in (-0.09, 0.09):
            lathe([(0.012, 0), (0.012, 0.05), (0.026, 0.055), (0.02, 0.07), (0, 0.072)], s, "Tap head", 10, loc=(sink + q, -0.06, h))
        b = Bits()
        for i in range(5):
            b.turn(sink + 0.32 + i * 0.03, -d / 2, h + 0.1, [(0, 0), (0.06, 0.0), (0.09, 0.012)], R.choice(PLATE_COLS), 1, 20, "x")
        b.done("gloss")
    if wall_units:
        cabinet(x, w, 0.62, 0.3, wall_m or m, max(2, round(w / 0.45)), 0, z=1.5, knob=steel())


def fridge(x, w=0.6, h=1.45, d=0.6, c="#d8d2c0"):
    m = surf("fridge " + c, c, 0.18, coat=0.5)
    box(x, -d / 2, 0.06, w, d, h - 0.06, m, 0.05, "Fridge", 5)
    box(x, -d - 0.012, 0.12, w - 0.02, 0.03, h - 0.2, m, 0.025, "Fridge door", 4)
    box(x - w / 2 + 0.07, -d - 0.045, h * 0.55, 0.03, 0.04, 0.26, steel(), 0.012, "Handle", 3)
    box(x, -d / 2, 0, w - 0.08, d - 0.1, 0.07, iron(), 0, "Feet")


def pans(x, z, n=4):
    """Hung in a row by size."""
    tube([(x - n * 0.13, -0.05, z), (x + n * 0.13, -0.05, z)], 0.007, iron(), "Pan rail", res=2)
    b = Bits()
    for i in range(n):
        r = 0.12 - 0.014 * i
        px = x - n * 0.12 + 0.13 + i * 0.24
        b.turn(px, -0.02, z - 0.17 - r, [(0, 0.05), (r * 0.9, 0.05), (r, 0.0)], ("#8a4a22", "#33312e", "#a89f8c")[i % 3], 1, 22, "-y")
        b.box(px, -0.04, z - 0.18, 0.02, 0.008, 0.18, "#2a2826")
    b.done("satin")


def airer(x, y, along=1.5):
    """Washing hung from the ceiling on a wooden rack."""
    H = S["H"]
    b = []
    for i in range(4):
        tube([(x - along / 2, y - 0.21 + i * 0.14, H - 0.22), (x + along / 2, y - 0.21 + i * 0.14, H - 0.22)], 0.012, wood("pine"), "Airer", res=2)
    for s in (-1, 1):
        box(x + s * along * 0.42, y, H - 0.24, 0.02, 0.5, 0.04, iron(), 0.004, "Airer end")
        tube([(x + s * along * 0.42, y, H - 0.2), (x + s * along * 0.42, y, H)], 0.003, iron(), "Cord", res=1)
    for i, c in enumerate(("#d6cfbd", "#7d95a0", "#c7a08a", "#d9d2bf")):
        px = x - along * 0.33 + i * along * 0.22
        w, h = 0.26, R.uniform(0.2, 0.34)
        n = 12
        v = [(px - w / 2 + w * u / n, y - 0.21 + (i % 4) * 0.14 + 0.012 * math.sin(u * 1.7 + i) * t - 0.014, H - 0.21 - h * t) for t in (0, 0.5, 1) for u in range(n + 1)]
        mesh(v, [(k * (n + 1) + u, k * (n + 1) + u + 1, (k + 1) * (n + 1) + u + 1, (k + 1) * (n + 1) + u) for k in range(2) for u in range(n)], cloth(c, 0.3), "Washing", smooth=180)


# ---------------------------------------------------------------- offices
def cabinet_steel(x, n=4, w=0.46, c="#6d7466", d=0.6, open_=None):
    m = surf("filing " + c, c, 0.4)
    h = 0.08 + n * 0.31
    box(x, -d / 2, 0.0, w, d, h, m, 0.008, "Filing cabinet")
    for i in range(n):
        o = 0.18 if i == open_ else 0
        box(x, -d - 0.008 - o / 2, 0.07 + i * 0.31, w - 0.03, 0.02 + o, 0.29, m, 0.006, "File drawer")
        box(x, -d - 0.022 - o, 0.07 + i * 0.31 + 0.17, 0.12, 0.012, 0.022, steel(), 0.004, "Pull")
        box(x, -d - 0.02 - o, 0.07 + i * 0.31 + 0.215, 0.09, 0.004, 0.035, paint("#e0d9c3", 0.7), 0.001, "Card")
    return h


def desk(x, w=1.3, d=0.68, m=None, h=0.75, y=None, top=None):
    m = m or wood("oak")
    y = -d / 2 - 0.05 if y is None else y
    box(x, y, h - 0.03, w, d, 0.03, top or m, 0.006, "Desk top")
    for s in (-1, 1):
        box(x + s * (w / 2 - 0.2), y, 0.05, 0.36, d - 0.06, h - 0.08, m, 0.005, "Pedestal")
        for i in range(3):
            box(x + s * (w / 2 - 0.2), y - d / 2 + 0.02, 0.09 + i * 0.2, 0.33, 0.02, 0.185, m, 0.006, "Desk drawer")
            box(x + s * (w / 2 - 0.2), y - d / 2, 0.19 + i * 0.2, 0.1, 0.015, 0.014, brass(), 0.003, "Pull")
    box(x, y + d / 2 - 0.05, 0.3, w - 0.6, 0.02, h - 0.33, m, 0, "Modesty")


def papers(x, y, z, n=6, spread=0.25, seed=0):
    r, b = random.Random(seed), Bits()
    for i in range(n):
        q = r.choice((0.002, 0.002, 0.02, 0.05))
        b.box(x + r.uniform(-spread, spread), y + r.uniform(-0.1, 0.1), z, 0.21, 0.29, q + 0.0008 * i, r.choice(["#e2dbc6", "#d9d2bc", "#e8e2d2", "#d9c58a", "#c9d2cc"]), r.uniform(-0.4, 0.4))
    b.done("matt")


def typewriter(x, y, z, c="#2f3a38"):
    b = Bits()
    b.box(x, y, z, 0.34, 0.32, 0.07, c); b.box(x, y + 0.07, z + 0.07, 0.32, 0.16, 0.07, c)
    b.turn(x - 0.19, y + 0.1, z + 0.16, [(0, 0), (0.02, 0), (0.02, 0.38), (0, 0.38)], "#1a1918", 1, 14, "x")
    b.box(x, y + 0.115, z + 0.16, 0.21, 0.004, 0.17, "#e8e2d2")
    for r_ in range(4):
        for i in range(10):
            b.box(x - 0.125 + i * 0.027 + r_ * 0.006, y - 0.13 + r_ * 0.03, z + 0.07 + r_ * 0.008, 0.017, 0.017, 0.008, "#d9d0ba")
    b.done("satin")


def phone(x, y, z, c="#171513"):
    b = Bits()
    b.box(x, y, z, 0.16, 0.18, 0.06, c); b.box(x, y + 0.02, z + 0.06, 0.1, 0.09, 0.04, c)
    b.box(x, y + 0.03, z + 0.1, 0.23, 0.04, 0.03, c)
    for s in (-1, 1):
        b.blob(x + s * 0.1, y + 0.03, z + 0.095, 0.06, 0.06, 0.05, c)
    b.turn(x, y - 0.05, z + 0.055, [(0.042, 0), (0.04, 0.02), (0, 0.022)], "#cfc7b2", 1, 18)
    b.done("gloss")


def pinboard(x, z, w, h, seed=0, m=None, n=16, cols=("#e4ddc8", "#d9cfa8", "#cfd8d4", "#e0b8a0", "#e9e4d6", "#c9b06a")):
    box(x, -0.01, z, w, 0.02, h, m or surf("cork", "#9a7446", 0.9), 0.003, "Board")
    for s in (-1, 1):
        box(x + s * w / 2, -0.014, z - 0.012, 0.024, 0.03, h + 0.024, wood("oak", 1), 0.004, "Board edge")
        box(x, -0.014, z + (h if s > 0 else 0) - 0.012, w, 0.03, 0.024, wood("oak"), 0.004, "Board edge")
    r, b = random.Random(seed), Bits()
    for i in range(n):
        pw, ph = r.choice(((0.15, 0.21), (0.21, 0.15), (0.1, 0.1), (0.21, 0.29), (0.07, 0.12)))
        if ph > h - 0.08: ph = h - 0.1
        px, pz = x + r.uniform(-1, 1) * (w / 2 - pw / 2 - 0.03), z + 0.03 + r.random() * (h - ph - 0.06)
        b.box(px, -0.0215 - i * 0.0004, pz, pw, 0.0004, ph, r.choice(cols), lean=r.uniform(-0.05, 0.05))
        b.blob(px, -0.03, pz + ph - 0.015, 0.012, 0.012, 0.012, r.choice(["#b5302a", "#2f5f8a", "#d9b23c"]), 1, 0, 6, 4)
        for k in range(int(ph / 0.03) - 2):     # lines of writing too small to read
            b.box(px - pw * 0.05, -0.0222 - i * 0.0004, pz + ph - 0.05 - k * 0.024, pw * r.uniform(0.5, 0.75), 0.0003, 0.005, "#8b8574")
    b.done("matt")


def blind(x, z0, z1, w, m=None, tilt=0.6, step=0.05):
    m = m or paint("#c9c3b0", 0.4)
    n = int((z1 - z0) / step)
    for i in range(n):
        box(x, -0.04, z0 + i * step, w, 0.045, 0.002, m, 0, "Slat", rot=(tilt, 0, 0))
    box(x, -0.04, z1, w + 0.02, 0.05, 0.04, m, 0.004, "Blind head")


def swivel(x, y, c="#3c4a3a", yaw=0.0):
    e = put(None, "Chair", (x, y, 0), (0, 0, yaw))
    before = set(C.scene.objects)
    m = cloth(c)
    for i in range(5):
        a = i * 2 * pi / 5
        tube([(0, 0, 0.1), (0.26 * math.cos(a), 0.26 * math.sin(a), 0.05)], 0.014, steel(), "Foot", res=2)
        box(0.26 * math.cos(a), 0.26 * math.sin(a), 0, 0.04, 0.04, 0.05, iron(), 0.01, "Castor")
    tube([(0, 0, 0.08), (0, 0, 0.44)], 0.02, steel(), "Stem", res=3)
    soft(0, 0, 0.42, 0.44, 0.42, 0.08, m, 0.35)
    soft(0, 0.2, 0.62, 0.4, 0.07, 0.32, m, 0.4)
    tube([(0, 0.1, 0.44), (0, 0.24, 0.46), (0, 0.25, 0.75)], 0.012, steel(), "Stem", res=2)
    for o in set(C.scene.objects) - before:
        if o.parent is None:
            o.parent = e


# ---------------------------------------------------------------- shops
def counter(x, w, d=0.6, h=0.95, y=-0.35, m=None, top=None, glass_=False, fill=None, seed=0, light=None):
    m = m or wood("mahogany")
    if glass_:
        box(x, y, 0.0, w, d, 0.4, m, 0.008, "Counter base")
        for s in (-1, 1):
            for q in (-1, 1):
                box(x + s * (w / 2 - 0.012), y + q * (d / 2 - 0.012), 0.4, 0.024, 0.024, h - 0.4, brass(), 0.003, "Counter post")
        box(x, y, h - 0.02, w, d, 0.024, top or brass(), 0.004, "Counter top")
        for q in (0.42, 0.67):
            box(x, y, q, w - 0.05, d - 0.05, 0.01, pane() if q > 0.5 else m, 0, "Counter shelf")
            if fill:
                b = Bits()
                row(b, fill, x - w / 2 + 0.05, x + w / 2 - 0.05, y - d * 0.1, q + 0.012, 0.2, None, random.Random(seed + int(q * 9)), d * 0.5)
                b.done()
        quad([(x - w / 2, y - d / 2, 0.4), (x + w / 2, y - d / 2, 0.4), (x + w / 2, y - d / 2, h - 0.02), (x - w / 2, y - d / 2, h - 0.02)], pane(), "Counter glass")
        if light:
            K.light("area", (x, y - d * 0.3, h - 0.04), light, 5, "lit", w * 0.9, size_y=0.05)
    else:
        box(x, y, 0.06, w, d, h - 0.1, m, 0.008, "Counter")
        n = max(1, round(w / 0.55))
        for i in range(n):
            q = w / n
            box(x - w / 2 + q * (i + 0.5), y - d / 2 - 0.006, 0.16, q - 0.1, 0.016, h - 0.34, m, 0.008, "Counter panel")
        box(x, y - 0.01, 0, w + 0.02, d + 0.03, 0.09, m, 0.008, "Counter foot")
        box(x, y - 0.01, h - 0.04, w + 0.05, d + 0.07, 0.04, top or m, 0.01, "Counter top")


def till(x, y, z, s=0.9):
    K.place("CashRegister_01", (x, y, z), 0, s, wet=0)


def dress(x, y, c="#7a2f38", h=1.5, skirt=0.3, m=None, stand=True, seed=0, sleeve=False):
    """A dress on a form, standing."""
    m = m or cloth(c)
    r = np.random.default_rng(seed)
    prof = [(0.055, 1.0, 0), (0.09, 0.985, 0), (0.17, 0.95, 0), (0.155, 0.85, 0.01), (0.165, 0.79, 0.01), (0.12, 0.68, 0.02), (0.15, 0.6, 0.04), (0.18 + skirt * 0.25, 0.48, 0.1), (0.18 + skirt * 0.5, 0.36, 0.15), (0.18 + skirt * 0.75, 0.24, 0.18)]
    n, k = 60, 9 + int(r.integers(5))
    v = []
    for q, t, a in prof:
        for i in range(n):
            b = 2 * pi * i / n
            u = q * (1 + a * math.sin(k * b + seed) + a * 0.4 * math.sin(2.3 * k * b))
            v.append((x + u * math.cos(b), y + u * 0.7 * math.sin(b), t * h))
    f = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(len(prof) - 1) for i in range(n)]
    mesh(v, f, m, "Dress", smooth=180)
    lathe([(0.055, 0), (0.05, 0.05), (0.03, 0.07), (0.012, 0.085), (0.014, 0.1), (0, 0.11)], wood("pine"), "Neck", 16, loc=(x, y, h))
    if stand:
        lathe([(0, 0), (0.17, 0), (0.17, 0.015), (0.03, 0.035), (0.014, 0.06), (0.014, h * 0.5)], wood("black"), "Stand", 20, loc=(x, y, 0))
    if sleeve:
        for s in (-1, 1):
            soft(x + s * 0.19, y, h * 0.72, 0.1, 0.11, h * 0.24, m, 0.6, rot=(0, -0.25 * s, 0), name="Sleeve")


def washer(x, w=0.62, h=0.95, d=0.65, c="#cfd3cc", on=False):
    m = surf("washer " + c, c, 0.2, coat=0.4)
    box(x, -d / 2, 0, w, d, h, m, 0.02, "Washing machine", 3)
    box(x, -d - 0.004, h - 0.15, w - 0.04, 0.015, 0.12, paint("#6f8f9a", 0.3), 0.004, "Controls")
    lathe([(0.2, 0), (0.2, 0.03), (0.17, 0.045), (0.14, 0.03), (0.14, 0.01)], steel(), "Porthole", 32, loc=(x, -d, h * 0.45), rot=(pi / 2, 0, 0))
    lathe([(0, 0.035), (0.07, 0.03), (0.14, 0.012)], surf("porthole", (0.012, 0.016, 0.02), 0.05, coat=1), "Porthole glass", 28, loc=(x, -d, h * 0.45), rot=(pi / 2, 0, 0))
    b = Bits()
    for i in range(3):
        b.turn(x - 0.2 + i * 0.09, -d - 0.01, h - 0.09, [(0.022, 0), (0.02, 0.02), (0, 0.02)], "#e2dccb", 1, 14, "-y")
    b.box(x + 0.18, -d - 0.013, h - 0.11, 0.1, 0.004, 0.05, "#c8502e" if on else "#2a2a28")
    b.done("satin")


def barber_chair(x, y, c="#6a1f1c", yaw=0.0):
    e = put(None, "Barber chair", (x, y, 0), (0, 0, yaw))
    before = set(C.scene.objects)
    m = surf("leather " + c, c, 0.35, scan="brown_leather", tile=0.6)
    lathe([(0, 0), (0.3, 0), (0.29, 0.03), (0.1, 0.07), (0.07, 0.1), (0.07, 0.4), (0.2, 0.44)], steel(), "Pedestal", 32)
    soft(0, 0, 0.42, 0.56, 0.54, 0.17, m, 0.25)
    soft(0, 0.28, 0.55, 0.52, 0.15, 0.6, m, 0.25, rot=(-0.15, 0, 0))
    soft(0, 0.35, 1.17, 0.28, 0.1, 0.17, m, 0.4)
    for s in (-1, 1):
        soft(s * 0.31, 0, 0.72, 0.09, 0.46, 0.07, m, 0.3)
        tube([(s * 0.31, -0.18, 0.5), (s * 0.31, -0.18, 0.74)], 0.016, steel(), "Arm post", res=2)
        tube([(s * 0.31, 0.18, 0.5), (s * 0.31, 0.18, 0.74)], 0.016, steel(), "Arm post", res=2)
    box(0, -0.45, 0.2, 0.42, 0.14, 0.03, steel(), 0.008, "Footrest")
    tube([(0, -0.2, 0.45), (0, -0.45, 0.22)], 0.018, steel(), "Footrest arm", res=2)
    for o in set(C.scene.objects) - before:
        if o.parent is None:
            o.parent = e


def bucket_flowers(b, g, x, y, z, cols, r=R, s=1.0):
    b.turn(x, y, z, [(0, 0.005), (0.09, 0), (0.12, 0.24), (0.115, 0.24), (0.1, 0.2), (0, 0.2)], r.choice(["#8b8f8c", "#5d6b62", "#7a7f80"]), s, 18)
    c = r.choice(cols)
    for i in range(26):
        a, q = r.uniform(0, 2 * pi), r.uniform(0, 0.19) * s
        h = z + s * r.uniform(0.36, 0.56) - q * 0.35
        g.blob(x + q * math.cos(a), y + q * math.sin(a), h, 0.075 * s, 0.075 * s, 0.055 * s, c if r.random() < 0.8 else "#e9e2d0", 1, 0, 8, 5)
    for i in range(16):
        a, q = r.uniform(0, 2 * pi), r.uniform(0.02, 0.17) * s
        g.box(x + q * math.cos(a), y + q * math.sin(a), z + 0.2 * s, 0.018, 0.018, 0.22 * s, "#3d5a30", r.random() * 3, r.uniform(-0.3, 0.3))


# ---------------------------------------------------------------- stairs (the wall's frame: they climb to the right)
def flight(x0, n, rise, run, w, m, tread=None, z=0.0, closed=True, rail=True, rail_m=None, bal_m=None, every=1, side=None, carpet=None):
    tread = tread or m
    for i in range(n):
        px = x0 + run * (i + 0.5)
        lo = 0 if closed else z + i * rise - 0.12
        box(px, -w / 2, max(0, lo), run + 0.002, w, z + (i + 1) * rise - max(0, lo) - 0.03, m, 0, "Riser")
        box(px - 0.012, -w / 2 - 0.01, z + (i + 1) * rise - 0.032, run + 0.03, w + 0.02, 0.032, tread, 0.008, "Tread")
        if carpet:
            box(px - 0.014, -w / 2, z + (i + 1) * rise - 0.001, run + 0.036, w * 0.62, 0.008, carpet, 0.003, "Stair carpet")
    if side:
        v = [(x0, -w - 0.012, 0), (x0 + run * n, -w - 0.012, 0), (x0 + run * n, -w - 0.012, z + n * rise - 0.05), (x0, -w - 0.012, z - 0.05 if z else 0.0)]
        mesh(v, [(0, 1, 2, 3)], side, "Spandrel")
    if rail:
        rm, bm = rail_m or wood("mahogany"), bal_m or surf("trim", "#cfc6b2", 0.4)
        y = -w + 0.04
        for i in range(0, n, every):
            for q in ((0.25, 0.75) if every == 1 else (0.5,)):
                px = x0 + run * (i + q)
                za = z + (i + 1) * rise
                lathe([(0.012, 0), (0.012, 0.1), (0.018, 0.13), (0.01, 0.2), (0.016, 0.5), (0.011, 0.8 + rise * (q - 0.5))], bm, "Baluster", 8, loc=(px, y, za))
        a = Vector((x0 - run * 0.3, y, z + 0.92 + rise * 0.2)); b = Vector((x0 + run * n, y, z + n * rise + 0.86 + rise * 0.5))
        tube([a, b], 0.03, rm, "Handrail", res=4)
        lathe([(0.045, 0), (0.045, 0.2), (0.03, 0.24), (0.035, 0.5), (0.028, 0.75), (0.045, 0.8), (0.045, 0.98), (0.03, 1.0), (0.045, 1.04), (0.03, 1.09), (0, 1.1)], rm, "Newel", 16, loc=(x0 - run * 0.3, y, z))
