"""Skin maps for a head, 4096 x 4096, made from its shape: no photographs. /opt/miniconda3/bin/python3 people/skin.py [NAME]
Works in millimetres on the surface, so a pore is the size of a pore wherever the picture is stretched. Writes art/people/NAME_{color,rough,thick,height}.png."""
import ctypes, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); from head import A, ease, smooth_line, unit; from describe import ART, OUT, ROOT, SHARED, person as described
f32 = np.float32


class Everyone(dict):
    """The five below are skins for the crowd. Anybody else is described in people/cast/NAME.json, under head.skin."""
    def __missing__(s, name): me = described(name); s[name] = dict(dict(skin=(0.45, 0.27, 0.18), red=0.7, age=0.3, stubble=0.0, freckle=0.1, dark=0.0, seed=1), **{k: v for k, v in me("skin", {}).items() if not k.startswith("_")}); s[name].setdefault("name", name); return s[name]


PEOPLE = Everyone(
    hero=dict(skin=(0.530, 0.330, 0.245), red=1.0, age=0.55, stubble=0.8, freckle=0.25, dark=0.0, seed=5),
    pale=dict(skin=(0.640, 0.400, 0.300), red=1.15, age=0.25, stubble=0.0, freckle=1.0, dark=0.0, seed=11),
    olive=dict(skin=(0.450, 0.250, 0.150), red=0.75, age=0.35, stubble=0.5, freckle=0.1, dark=0.15, seed=12),
    brown=dict(skin=(0.235, 0.110, 0.058), red=0.45, age=0.45, stubble=0.35, freckle=0.0, dark=0.35, seed=13),
    deep=dict(skin=(0.100, 0.042, 0.022), red=0.25, age=0.6, stubble=0.3, freckle=0.0, dark=0.5, seed=14))


def lib():
    so, src = SHARED / "skin.dylib", Path(__file__).with_name("skin.c")
    if not so.exists() or so.stat().st_mtime < src.stat().st_mtime: OUT.mkdir(parents=True, exist_ok=True); subprocess.run(["clang", "-O3", "-ffast-math", "-fblocks", "-shared", "-o", str(so), str(src)], check=True)
    return ctypes.CDLL(str(so))


L = lib()


def ptr(a): assert a.flags.c_contiguous; return a.ctypes.data_as(ctypes.c_void_p)


def raster(F, uv, attr, w, h):
    T = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]).astype(np.int32) if F.shape[1] == 4 else F.astype(np.int32)
    o = np.zeros((h * w, attr.shape[1]), f32); i = np.full(h * w, -1, np.int32); T, q, a = np.ascontiguousarray(T), np.ascontiguousarray(uv * [w, -h] + [0, h], f32), np.ascontiguousarray(attr, f32); L.raster(ptr(T), len(T), ptr(q), ptr(a), attr.shape[1], w, h, ptr(o), ptr(i)); return o, i


class Field:
    """Where every texel lies in space, and tools to paint there."""
    def __init__(s, P, on): s.P, s.on, s.n = np.ascontiguousarray(P, f32), np.ascontiguousarray(on, np.uint8), len(P)
    def noise(s, scale, seed=0, octaves=3): o = np.zeros(s.n, f32); L.noise(ptr(s.P), ctypes.c_float(scale), ptr(s.on), ctypes.c_long(s.n), seed, octaves, ptr(o)); return o
    def cells(s, size, seed=0, jitter=0.95):
        k = np.broadcast_to(np.asarray(1 / size, f32), (s.n,)).copy(); o = np.zeros((s.n, 3), f32); L.cells(ptr(s.P), ptr(k), ptr(s.on), ctypes.c_long(s.n), seed, ctypes.c_float(jitter), ptr(o)); return o
    def strokes(s, lines, amps, wides):
        X = np.vstack(lines).astype(f32); S = np.concatenate([[0], np.cumsum([len(l) for l in lines])]).astype(np.int32); a, w = A(amps, f32), A(wides, f32); o = np.zeros(s.n, f32); L.strokes(ptr(s.P), ptr(s.on), ctypes.c_long(s.n), ptr(X), ptr(S), len(lines), ptr(a), ptr(w), ptr(o)); return o
    def spot(s, c, r, mirror=True):
        q = np.stack([np.abs(s.P[:, 0]) if mirror else s.P[:, 0], s.P[:, 1], s.P[:, 2]], 1) - A(c, f32); q /= np.broadcast_to(A(r, f32), (3,)); return np.exp(-(q**2).sum(1))


def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def fill(img, on, n=24):
    """Let colours run a little past the edge of each piece, so smaller copies do not pick up the empty ground."""
    from scipy.ndimage import distance_transform_edt
    i = distance_transform_edt(~on, return_distances=False, return_indices=True); return img[tuple(i)]


def make(name="hero", size=4096, head=None):
    head = head or ("head.npz" if (OUT / f"{name}_head.npz").exists() is False else f"{name}_head.npz"); t0 = time.time(); me = PEOPLE[name.replace("_neck", "")]; d = np.load(OUT / head); at, id_ = raster(d["FT"], d["UV"], np.hstack([d["VU"], d["TU"]]), size, size)
    on = id_ >= 0; P, lip, wet, hid = at[:, :3], at[:, 3], at[:, 4], np.clip(at[:, 5], 0, 1); S = Field(P, on); sd = me["seed"]; rng = np.random.default_rng(sd); x = np.abs(P[:, 0]); f, z = P[:, 1], P[:, 2]; age = me["age"]
    k_ = lambda n, v: float(me.get(n, v)); lipm = ease((lip - 0.28 + 0.10 * S.noise(0.5, sd + 1, 3)) / 0.5); face = ease((f + 70) / 40)
    # ---- where things are
    nose = np.clip(S.spot((0, 27, -33), (12, 11, 10)) + S.spot((14, 12, -36), (6, 10, 8)) + 0.6 * S.spot((0, 15, -18), (9, 12, 14)), 0, 1.1)
    cheek = np.clip(0.8 * S.spot((38, 0, -29), (20, 20, 17)) + 0.5 * S.spot((52, -18, -32), (16, 22, 20)), 0, 1); chin = S.spot((0, 10, -92), (16, 14, 11)); brow = S.spot((0, 11, 42), (52, 24, 26)); under = S.spot((29, -1, -9.5), (12, 9, 4.2)); lid = S.spot((31, 0, 7.5), (14, 9, 4.6)); ear = ease((x - 72.5) / 5) * (f < -58) * (z > -50) * (z < 30)
    beard = np.clip(ease((-46 - z) / 7) * ease((z + 128) / 16) * ease((f + 82) / 22) + S.spot((14, 10, -49), (13, 8, 6)), 0, 1) * (1 - lipm); beard *= 1 - 0.9 * np.clip(S.spot((36, 0, -42), (13, 20, 13)), 0, 1); beard *= 1 - 0.75 * S.spot((0, 14, -47), (3.6, 6, 7)); beard *= 1 - 0.6 * S.spot((10, 8, -76), (8, 8, 5))
    side = ease((x - 62) / 6) * ease((14 - z) / 6) * ease((z + 40) / 8) * ease((-46 - f) / 6) * ease((f + 76) / 5); beard = np.maximum(beard, 0.9 * side)
    # ---- height, in mm
    big = 1.0 * nose + 0.75 * cheek + 0.45 * chin + 0.35 * brow
    ps = 0.62 + 0.42 * big + 0.12 * S.noise(0.08, sd + 2, 2); c1 = S.cells(ps, sd + 3); c2 = S.cells(ps * 0.55, sd + 4); c3 = S.cells(0.30, sd + 5); c4 = S.cells(1.7, sd + 6)
    pore = np.exp(-(c1[:, 0] / 0.27) ** 2) * ease((c1[:, 2] - 0.25) / 0.5); fine = np.exp(-(c2[:, 0] / 0.30) ** 2) * (c2[:, 2] > 0.35)
    net = 1 - ease((c2[:, 1] - c2[:, 0]) / 0.26); net3 = 1 - ease((c3[:, 1] - c3[:, 0]) / 0.24); net1 = 1 - ease((c1[:, 1] - c1[:, 0]) / 0.20)
    lump = S.noise(0.42, sd + 7, 3); soft = S.noise(0.11, sd + 8, 2)
    h = -pore * (0.040 + 0.085 * big) * k_("pores", 1) - fine * 0.026 - net * 0.020 - net1 * 0.018 - net3 * 0.009 + lump * (0.020 + 0.022 * age) + soft * 0.10 + S.noise(3.0, sd + 9, 2) * 0.005
    # lines
    from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d
    VU = d['VU'][np.unique(d['FT'])]; tree = cKDTree(VU); ln, am, wd = [], [], []
    def line(P_, a, w, both=True, wob=0.5):
        for q in ((1, -1) if both else (1,)):
            k = smooth_line(A(P_, float) + rng.normal(0, wob, (len(P_), 3)) * [0.5, 0.2, 1], 26) * A([q, 1, 1]); k = VU[tree.query(k)[1]]; k = gaussian_filter1d(k, 1.0, axis=0, mode='nearest'); ln.append(k); am.append(a * rng.uniform(0.75, 1.25)); wd.append(w)
    ag = (0.35 + age) * k_("lines", 1); who = name.replace("_neck", ""); mine = described(who) if who == me.get("name") else (lambda k, v=None: v); old = float(me.get("old", mine("shape.age", 0.0)))          # old: what years do to skin besides the lines everybody has. It follows the shape unless head.skin.old says otherwise
    for k, zz in enumerate((33, 41, 49.5, 58)):                                                                  # forehead
        for a_, b_ in ((-44, -4), (-22, 26), (8, 44)):
            xs = np.linspace(a_ + rng.uniform(-6, 6), b_ + rng.uniform(-6, 6), 7); line([(q, 11 - (q / 17.5) ** 2 * 1.45, zz + 2.4 * np.cos(q / 15) - 1.5) for q in xs], -0.10 * ag, 0.55, False, 0.8); 
    line([(5.5, 13, 13), (6.2, 13, 19), (7.6, 12.6, 26)], -0.16 * ag, 0.7); line([(1.5, 9, 5.5), (6, 6, 5), (10, 3, 3)], -0.10 * ag, 0.5)
    for a_ in (-34, -14, 6, 22, 38): u = np.radians(a_); r = np.linspace(0, 1, 6); line([(47.6 + 13 * t * np.cos(u), -9.5 - 12 * t, 0.6 + 14 * t * np.sin(u) - 2.0 * t * t) for t in r], -0.13 * ag, 0.42)                # crow's feet
    for k in range(4): line([(18.5 + k * 1.2, -2.4, -7 - k * 1.9), (25, 0.4, -10.4 - k * 1.8), (33, 0.6, -10.6 - k * 2.0), (42, -3, -7.6 - k * 2.4)], -0.075 * ag, 0.34)                                                     # under the eye
    for k in range(3): line([(20, -2, 4.0 + k * 1.3), (31, 0, 6.6 + k * 1.1), (43, -4, 4.4 + k * 1.2)], -0.05 * ag, 0.28)
    line([(18.6, 7, -38), (24, 8, -47), (28, 4, -56), (30.5, 0, -66)], -0.20 * ag * k_("smile_line", 1), 0.7); line([(27, 2, -64), (29, 0, -70), (30, -2, -78)], -0.12 * ag, 0.6)
    for zz in (-128, -141, -157): line([(q, -47 - (q / 14) ** 2, zz + 3 * np.cos(q / 22)) for q in np.linspace(-46, 46, 9)], -0.17 * ag, 0.8, False, 0.8)
    if old:
        ol = old * k_("lines", 1)
        for a_, l_ in ((-46, 20), (-26, 24), (-6, 25), (12, 23), (30, 19)): u = np.radians(a_); line([(46.5 + l_ * t * np.cos(u), -9 - 0.95 * l_ * t, 0.6 + l_ * t * np.sin(u) - 3.0 * t * t) for t in np.linspace(0, 1, 7)], -0.24 * ol, 0.6)          # crow's feet run on into the temple
        line([(16, 4, -9), (21, 0, -15.0), (29, 0.6, -18.4), (38, -1, -17.8), (46, -6, -13.5)], -0.16 * ol, 0.9); line([(18, -2, -8.5), (25, 0.4, -14.2), (34, 0, -14.6), (43, -4, -10.5)], -0.10 * ol, 0.45)                                              # the bag's lower edge
        line([(16.5, 9, -36), (19.5, 9, -41), (25, 7, -50), (30, 3, -59), (32.5, 0, -66)], -0.20 * ol * k_("smile_line", 1), 1.5); line([(31.5, 1, -69), (33.2, 0, -76), (33, 0, -86), (30.5, 2, -94)], -0.15 * ol, 1.4)                                    # past the mouth and down to the jaw
        for q in np.linspace(-21, 21, 15): line([(q * 1.10, 13 - (q / 14) ** 2, -50.5 + 0.03 * q * q * -1), (q * 1.03, 14 - (q / 14) ** 2, -54.5 - 0.004 * q * q), (q, 13.5 - (q / 14) ** 2, -58.5 - 0.004 * q * q)], -0.085 * ol * rng.uniform(0.3, 1.3), 0.42, False, 0.4)          # up from the lip
        for zz in (-119, -134, -149): line([(q, -45 - (q / 14) ** 2, zz + 4 * np.cos(q / 22)) for q in np.linspace(-50, 50, 9)], -0.16 * ol, 0.9, False, 1.4)
        for a_, b_, zz in ((-46, 46, 37), (-40, 44, 45.5), (-34, 30, 54)): line([(q, 11 - (q / 17.5) ** 2 * 1.45, zz + 2.4 * np.cos(q / 15) - 1.5) for q in np.linspace(a_, b_, 9)], -0.10 * ol, 0.7, False, 1.1)
    cut = S.strokes(ln, am, wd); zl = -63 + 0.3; away = np.abs(z - zl); q = Field(np.stack([P[:, 0] * (1 - 0.014 * away) * 1.0, f * 0, z * 0.10], 1), on); c_ = q.noise(1.15, sd + 30, 2); crack = np.exp(-(c_ / 0.075) ** 2) * (0.5 + 0.5 * S.noise(0.35, sd + 31, 2)) * lipm * ease(away / 1.6); q2 = q.noise(0.42, sd + 32, 2); furrow = np.exp(-(q2 / 0.09) ** 2) * lipm
    crack, furrow = crack * k_("cracks", 1), furrow * k_("cracks", 1); h += -0.075 * crack - 0.13 * furrow * ease(away / 2.5) + 0.03 * S.noise(1.1, sd + 33, 2) * lipm; h += cut * (0.8 + 0.35 * S.noise(0.6, sd + 10, 2)); h = h * (1 - 0.55 * lipm * (cut == 0)) * (1 - 0.8 * np.clip(wet, 0, 1))
    if old:                                                                                                      # thin dry skin folds into a fine net: across the cheek one way, round the eye and on the neck another
        wan = (S.noise(0.16, sd + 57, 2) * 1.6 + S.noise(0.42, sd + 58, 2) * 0.55).astype(f32)          # no fold runs straight
        web = lambda d, s_, w_, k: np.exp(-(Field(np.stack([(P @ A(d[0], f32) + wan) * s_, (P @ A(d[1], f32)) * s_ * 0.22, f * 0.02], 1), on).noise(1.0, sd + 50 + k, 2) / w_) ** 2)
        P_, sgn = P, np.sign(P[:, 0]); P = np.stack([x, f, z], 1); ck = np.clip(S.spot((44, -8, -46), (20, 26, 26)) + 0.8 * S.spot((52, -18, -14), (14, 18, 18)) + 0.7 * S.spot((30, 0, -16), (17, 14, 8)), 0, 1); nk = ease((-104 - z) / 14)
        ck = np.clip(ck + 0.45 * ease((f + 45) / 30) * ease((-34 - z) / 10), 0, 1); hi = ease((z - 22) / 14) * (1 - ease((z - 72) / 14)); eye_ = np.clip(S.spot((29, 0, -11), (17, 12, 7)) + S.spot((50, -10, -2), (9, 14, 13)), 0, 1)
        net_ = ck * (web(((0.90, 0, 0.44), (-0.44, 0, 0.90)), 0.62, 0.16, 0) + 0.35 * web(((0.35, 0, -0.94), (0.94, 0, 0.35)), 0.50, 0.15, 1)) + nk * (0.9 * web(((0.10, 0, 1.0), (1.0, 0, -0.10)), 0.55, 0.20, 2) + 0.6 * web(((0.8, 0, 0.6), (-0.6, 0, 0.8)), 0.45, 0.16, 3)) + eye_ * 0.9 * web(((0.12, 0, 1.0), (1.0, 0, -0.12)), 0.85, 0.20, 4) + hi * 0.55 * web(((0.05, 0, 1.0), (1.0, 0, -0.05)), 0.42, 0.13, 5)
        fold = ck * (web(((0.93, 0, 0.36), (-0.36, 0, 0.93)), 0.24, 0.13, 6) + 0.2 * web(((0.62, 0, -0.78), (0.78, 0, 0.62)), 0.20, 0.10, 7)) + nk * 1.1 * web(((0.06, 0, 1.0), (1.0, 0, -0.06)), 0.20, 0.13, 8) + eye_ * 0.7 * web(((0.10, 0, 1.0), (1.0, 0, -0.10)), 0.40, 0.14, 9); P = P_
        net_ = net_ * np.clip(0.75 + 0.5 * S.noise(0.12, sd + 55, 2), 0.2, 1.3) * (1 - lipm) * (1 - np.clip(wet, 0, 1)); fold = fold * np.clip(0.55 + 0.9 * S.noise(0.07, sd + 56, 2), 0, 1.4) * (1 - lipm) * (1 - np.clip(wet, 0, 1)); h = h - old * k_("lines", 1) * (0.085 * net_ + 0.17 * fold) + 0.05 * old * soft
    # ---- colour, light in the skin
    C = np.tile(A(me["skin"], f32), (S.n, 1)); R_ = me["red"]
    tint = lambda m, k: C.__imul__((1 + np.asarray(m, f32)[:, None] * (A(k, f32) - 1)).astype(f32))
    patch = S.noise(0.055, sd + 11, 3); blot = S.noise(0.22, sd + 12, 4); fleck = S.noise(0.9, sd + 13, 3); patch, blot = patch * k_("blotch", 1), blot * k_("blotch", 1)
    tint(np.clip(0.5 + 0.7 * patch, 0, 1), (1.05, 0.95, 0.92)); tint(np.clip(0.5 + 0.8 * blot, 0, 1), (1.03, 0.90, 0.88)); tint(np.clip(fleck, 0, 1), (0.97, 0.93, 0.93)); tint(np.clip(-fleck, 0, 1), (1.02, 1.04, 1.03))
    warm = R_ * np.clip(0.70 * nose + 0.50 * cheek * (0.9 + 0.35 * blot) + 0.45 * chin + 0.8 * ear + 0.7 * S.spot((12, 9, -44), (8, 7, 4)) + 0.25 * S.spot((0, 9, 12), (12, 8, 9)), 0, 1.25); tint(warm, (1.0, 0.78, 0.76)); tint(brow, (1.0, 1.02, 0.94))
    if k_("tired", 0):                                                                                           # blood stands under the thin skin round the eyes: bluer and darker, most in the inner corner
        ring = np.clip(1.0 * S.spot((26, 0, -10.5), (13, 9, 5.5)) + 0.9 * S.spot((16.5, 3, -4), (5, 7, 7)) + 0.6 * S.spot((30, 0, 8), (16, 9, 6)), 0, 1); tint(ring * k_("tired", 0), (0.80, 0.78, 0.88))
    if k_("sallow", 0):                                                                                          # no blood in the cheeks' lower half, round the mouth and along the jaw: yellower, a little grey
        low = np.clip(ease((-44 - z) / 16) * ease((f + 75) / 35) + 0.5 * brow, 0, 1) * (1 - np.clip(nose, 0, 1)) * (1 - 0.8 * chin); tint(low * k_("sallow", 0), (0.93, 0.985, 0.90))
    tint(under, (0.86, 0.74, 0.80)); tint(lid, (0.95, 0.80, 0.78)); tint(ease((-104 - z) / 20) * ease((f + 90) / 30), (0.97, 0.95, 0.92)); tint(ease((-26 - f) / 60) * (1 - ear), (0.97, 0.96, 0.95))
    tint(pore * (0.35 + big) * k_("pores", 1), (0.80, 0.74, 0.74)); tint(net * 0.5, (0.95, 0.92, 0.91)); tint(np.clip(-cut * 4, 0, 1) * (1 - lipm), (0.84, 0.72, 0.70)); tint(np.clip(me["dark"] * (0.6 * brow + under + lid), 0, 1), (0.80, 0.76, 0.76))
    c5 = S.cells(4.2, sd + 14); veins = np.exp(-(np.abs(S.noise(0.5, sd + 15, 3)) / 0.035) ** 2); tint(veins * np.clip(nose * 0.5 + cheek * 0.6, 0, 1) * 0.45 * R_, (1.0, 0.70, 0.68))              # little vessels
    fr = np.clip(1 - c5[:, 0] / (0.10 + 0.16 * c5[:, 2]), 0, 1); tint(ease(fr * 1.6) * me["freckle"] * np.clip(cheek + nose + 0.5 * brow, 0, 1) * (c5[:, 2] > 0.35), (0.74, 0.58, 0.46)); c6 = S.cells(2.1, sd + 16); tint(ease(np.clip(1 - c6[:, 0] / 0.17, 0, 1) * 1.5) * me["freckle"] * np.clip(cheek + nose, 0, 1) * (c6[:, 2] > 0.55), (0.80, 0.66, 0.55))
    if old:                                                                                                      # spots the sun has left, lighter places between them, and less blood in the skin
        c7 = S.cells(9.5, sd + 60); rad = (0.05 + 0.17 * c7[:, 2]) * (1 + 0.35 * S.noise(0.9, sd + 61, 3)); sun = np.clip(brow + S.spot((56, -22, 18), (14, 26, 22)) + S.spot((48, -8, -26), (18, 24, 18)) + 0.9 * ear + 0.8 * ease((z - 55) / 15), 0, 1); tint(old * 0.62 * sun * ease((rad - c7[:, 0]) / 0.05) * (c7[:, 2] > 0.42), (0.74, 0.60, 0.48)); tint(old * np.clip(-patch, 0, 1) * 0.5, (1.05, 1.05, 1.06)); tint(old * 0.45 * face, (0.985, 1.0, 0.96)); tint(old * np.clip(net_ * 0.35 + fold * 0.5, 0, 1), (0.92, 0.86, 0.85))
        th = np.exp(-(np.abs(S.noise(0.62, sd + 62, 3)) / 0.03) ** 2); tint(th * np.clip(cheek * 0.9 + 0.6 * nose, 0, 1) * 0.5 * old * R_, (1.02, 0.66, 0.66))
    for _ in range(int(5 + 8 * age)):                                                                            # moles, a spot or two
        k = rng.integers(S.n)
        while not (on[k] and hid[k] < 0.1 and lipm[k] < 0.1 and f[k] > -60): k = rng.integers(S.n)
        r = rng.uniform(0.35, 1.0); q = np.exp(-(((P - P[k]) ** 2).sum(1) / r**2) ** 1.6); red = rng.random() < 0.35; tint(q * (0.7 if red else 0.85), (1.0, 0.58, 0.55) if red else (0.42, 0.26, 0.20)); h += q * r * 0.10
    lc = A(me.get("lips", [0.78, 0.60, 0.65])) * (1 if me["dark"] < 0.3 else 0.8); lipc = C * lc.astype(f32) * (0.92 + 0.16 * S.noise(0.7, sd + 17, 3))[:, None]; lipc *= (1 - 0.18 * crack - 0.12 * furrow)[:, None]; inner = np.clip(1 - np.abs(z + 63.3) / (8.5 * np.clip(1 - (x / 27) ** 2, 0, 1) + 0.5), 0, 1); lipk = lipm * (1 - k_("lip_soft", 0) * (1 - ease(inner * 1.9 + 0.12 * fleck))); C = C * (1 - lipk[:, None]) + lipc * lipk[:, None]; tint(np.clip(ease((0.3 - np.abs(lip - 0.28)) / 0.3) * (1 - lipm), 0, 1) * 0.25 * (1 - k_("lip_soft", 0)), (1.05, 1.06, 1.06))
    w = np.clip(wet, 0, 1)[:, None]; wc = A([0.50, 0.20, 0.17], f32) * (1 - 0.62 * min(1, me['dark'] / 0.35)); C = C * (1 - w) + wc * w
    # ---- stubble: dots where a hair is about to come out, over a cool shade
    if me["stubble"]:
        s1 = S.cells(0.78, sd + 18, 1.0); s2 = S.cells(0.95, sd + 19, 1.0); m = me["stubble"] * beard; tint(m * 0.75, (0.80, 0.86, 0.94))
        dots = np.maximum(np.exp(-(s1[:, 0] * 0.78 / 0.085) ** 2), np.exp(-(s2[:, 0] * 0.95 / 0.085) ** 2)); grey_ = float(mine("beard.grey", mine("hair.grey", 0.0))); white_ = np.where(s1[:, 2] < grey_, 1.0, 0.0) if grey_ else 0; tint(np.clip(dots * 1.4, 0, 1) * m, (0.22, 0.22, 0.25)) if not grey_ else (tint(np.clip(dots * 1.4, 0, 1) * m * (1 - white_), (0.22, 0.22, 0.25)), tint(np.clip(dots * 1.4, 0, 1) * m * white_ * 0.6, (1.25, 1.35, 1.5))); h += dots * m * 0.02
    hs = described(who)("hair", {}) if who == me.get("name") else {}
    if hs.get("style") == "coils":                                                                                          # what shows between the hairs: scalp and jaw darkened by the roots
        from coils import beard_place; from hair import scalp
        q = np.where(on)[0]; rootd = np.zeros(S.n, f32); rootd[q] = np.maximum(0.95 * scalp(P[q], hs["line"], 12.0) ** 1.1, (0.55 if described(who)("beard.full") else 0.0) * beard_place(P[q])); s3 = S.cells(0.55, sd + 41, 1.0); grain = np.exp(-(s3[:, 0] * 0.55 / 0.16) ** 2); rootd = rootd * (0.72 + 0.28 * grain) * (1 + 0.15 * S.noise(0.5, sd + 42, 3)); C = C * (1 - rootd.clip(0, 1))[:, None] + A([0.011, 0.008, 0.007], f32) * rootd.clip(0, 1)[:, None]
    if hs.get("style") == "locks":                                                                       # the scalp under wet hair, shaded by its roots
        from hair import scalp
        q = np.where(on)[0]; rootd = np.zeros(S.n, f32); rootd[q] = hs.get("roots", 0.72) * scalp(P[q], hs["line"], 9.0) ** 1.2; rootd *= 0.8 + 0.25 * S.noise(0.6, sd + 42, 3); C = C * (1 - rootd.clip(0, 1))[:, None] + A(hs.get("root_colour", [0.050, 0.030, 0.020]), f32) * rootd.clip(0, 1)[:, None]
    if k_("contrast", 1) != 1: b_ = A(me["skin"], f32); q = np.clip(C / b_, 0.05, 3); C = (C * (1 - (1 - lipk[:, None]) * (1 - w)) + b_ * q ** k_("contrast", 1) * (1 - lipk[:, None]) * (1 - w)).astype(f32)          # spots, vessels, folds and patches stand out more against the skin
    if k_("calm", 0): C = C + (C @ A([0.30, 0.59, 0.11], f32)[:, None] - C) * k_("calm", 0) * (1 - 0.3 * lipk[:, None]) * (1 - w)          # less colour in it: a warm lamp brings its own
    C *= (1 - 0.85 * hid ** k_("hidden", 1.5))[:, None]
    # ---- gloss
    oil = np.clip(0.9 * nose + 0.55 * brow + 0.45 * chin + 0.25 * cheek, 0, 1); rough = 0.50 - 0.13 * oil + 0.05 * S.noise(0.25, sd + 20, 3) + 0.04 * fleck + 0.10 * pore + 0.04 * net + k_("grain", 0) * (0.35 + 0.65 * oil) * (0.055 * S.noise(1.0, sd + 63, 2) + 0.16 * pore); rough = rough * (1 - lipm) + (0.38 + 0.08 * fleck) * lipm; rough = rough * (1 - w[:, 0]) + 0.12 * w[:, 0]
    # ---- how much light comes through: rim of the ear, wings of the nose, lids, lips
    thin = np.clip(ear * 0.85 + S.spot((15.5, 12, -37), (3.6, 7, 6)) * 0.55 * k_("thin_nose", 1) + lid * 0.35 + lipm * 0.25 + S.spot((0, 20, -40), (3, 8, 4)) * 0.35 * k_("thin_nose", 1), 0, 1)
    sh = (size, size); m = on.reshape(sh); ART.mkdir(parents=True, exist_ok=True)
    save = lambda a, tag: Image.fromarray(a).save(ART / f"{name}_{tag}.png", compress_level=3)
    save((srgb(fill(C.reshape(size, size, 3), m)) * 255 + 0.5).astype(np.uint8), "color"); save((np.clip(fill(rough.reshape(sh), m), 0, 1) * 255 + 0.5).astype(np.uint8), "rough"); save((fill(thin.reshape(sh), m) * 255 + 0.5).astype(np.uint8), "thick")
    H_ = fill(h.reshape(sh), m); np.save(OUT / f"{name}_height.npy", H_.astype(f32)); save((np.clip(H_ + 0.5, 0, 1) * 65535).astype(np.uint16), "height"); print(name, "height", round(float(h.min()), 3), round(float(h.max()), 3), round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    for n in sys.argv[1:] or ["hero"]: make(n)
