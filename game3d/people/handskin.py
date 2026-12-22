"""Skin maps for the hands, 4096 x 4096, from the shape. people/handskin.py [NAME] -> art/people/NAME_hand_{color,rough,thick,height}.png. Same tools and same people as skin.py."""
import sys, time
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); from skin import ART, OUT, PEOPLE, A, Field, ease, f32, fill, raster, srgb; import hand as H


def make(name="hero", size=4096):
    t0 = time.time(); me = PEOPLE[name]; H.use(name if name in H.WHO else "hero"); d = np.load(OUT / f"hand_{name if name in H.WHO else 'hero'}.npz"); at, i_ = raster(d["FT"], d["UV"], np.hstack([d["VU"], d["TU"]]), size, size); on = i_ >= 0; P = at[:, :3]; back = ease((at[:, 3] + 0.25) / 0.7); thumb, digit = at[:, 4], at[:, 5]; S = Field(P, on); sd = me["seed"] + 50; rng = np.random.default_rng(sd); age = me["age"]; ag = 0.4 + age; R_ = me["red"]; z = P[:, 2]; pad = 1 - back
    # ---- where things are
    J = lambda n, q, th=90, up=0.0: H.G[n].on(q, H.rad(th), up)
    knob = sum(S.spot(J(n, H.G[n].J[1]), (8.5, 7, 9), False) for n in H.NAMES) + 0.8 * sum(S.spot(J(n, H.G[n].J[2]), (7, 5, 5.5), False) for n in H.NAMES) + 0.8 * sum(S.spot(H.G[n].at + [0, 11, 0], (8, 8, 9), False) for n in H.LONG)
    tips = sum(S.spot(J(n, H.G[n].L - 7, 270), (8, 9, 10), False) for n in H.NAMES); heel = S.spot((25, -20, 30), (13, 12, 24), False) + S.spot((-25, -18, 28), (10, 10, 24), False) + 0.9 * sum(S.spot(H.G[n].at + [0, -14, 3], (8, 7, 7), False) for n in H.LONG)
    # ---- lines: the deep folds again, sharper; then the crumple over each joint
    ln, am, wd = [], [], []
    for L, a, w in H.lines(): k = H.smooth_line(L, 26); ln.append(k); am.append(a * 0.42); wd.append(w * 0.45)
    for n in H.NAMES:
        g = H.G[n]; k = g.f["w"] / 9.8
        for j, m_, reach, deep in ((g.J[1], 7, 6.0, 0.30), (g.J[2], 5, 3.2, 0.20)):
            for t in np.linspace(-1, 1, m_):
                th = np.linspace(H.rad(34), H.rad(146), 9); q = j + t * reach * k + 1.6 * np.sign(t) * np.cos((th - np.pi / 2) * 1.6) * (abs(t) > 0.1) + rng.normal(0, 0.28, 9); ln.append(H.smooth_line(g.on(q, th + rng.uniform(-0.12, 0.12)), 26)); am.append(-deep * ag * rng.uniform(0.6, 1.2)); wd.append(rng.uniform(0.32, 0.5) * k)
        for _ in range(16): th0 = H.rad(rng.uniform(200, 340)); q0 = rng.uniform(g.f["web"] + 4, g.L - 14) if n != "thumb" else rng.uniform(40, g.L - 14); th = th0 + np.linspace(-0.35, 0.35, 5); ln.append(H.smooth_line(g.on(q0 + rng.normal(0, 0.5, 5) + np.linspace(-1, 1, 5) * rng.uniform(-3, 3), th), 26)); am.append(-0.055); wd.append(0.22)
    pal = lambda p, s: H.palm(A([(x - H.MID(z_)) / H.HALF(z_) for x, z_ in p]), np.full(len(p), s), A([z_ for _, z_ in p], float))
    for _ in range(46):                                                                          # small lines all over the palm
        x0, z0, a = rng.uniform(-30, 30), rng.uniform(8, 84), rng.normal(0.4, 0.8); l = rng.uniform(4, 13); q = [(np.clip(x0 + l * t * np.cos(a), -36, 36), z0 + l * t * np.sin(a) + rng.normal(0, 0.5)) for t in np.linspace(-1, 1, 5)]; ln.append(H.smooth_line(pal(q, -1), 26)); am.append(-rng.uniform(0.03, 0.08)); wd.append(rng.uniform(0.22, 0.4))
    for _ in range(34): x0, z0 = rng.uniform(-28, 28), rng.uniform(-14, 6); q = [(x0 + 9 * t, z0 + rng.normal(0, 0.4)) for t in np.linspace(-1, 1, 5)]; ln.append(H.smooth_line(pal(q, 1), 26)); am.append(-0.05 * ag); wd.append(0.35)
    from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d; VU = d['VU'][np.unique(d['FT'])]; tr = cKDTree(VU); ln = [gaussian_filter1d(VU[tr.query(k)[1]], 1.0, axis=0, mode='nearest') for k in ln]
    cut = S.strokes(ln, am, wd); vein = S.strokes([H.smooth_line(v, 26) for v in H.vein_lines()], [1.0] * len(H.VEINS), [2.2] * len(H.VEINS)) * H.ME['vein'] * (back > 0.4)
    # ---- height: small diamonds on the back, ridges on the pads
    ps = 1.10 + 0.25 * S.noise(0.05, sd, 2) + 0.35 * knob.clip(0, 1); c1 = S.cells(ps, sd + 1); c2 = S.cells(ps * 0.48, sd + 2); c3 = S.cells(ps * 2.1, sd + 3); net = lambda c, w: 1 - ease((c[:, 1] - c[:, 0]) / w)
    warp = S.noise(0.06, sd + 4, 2); g_ = H.NAMES; swirl = 0
    ridge = 0.0
    for n in H.NAMES:                                                                            # finger prints: arches round a point on each pad
        g = H.G[n]; C, X, Y, Z = g.frame(g.L - 9); q = (P - C) @ np.stack([X, Y, Z], 1); r = np.sqrt((q[:, 0] * 1.25) ** 2 + (np.maximum(q[:, 2], -30) * (0.75 + 0.25 * (q[:, 2] > 0))) ** 2) + 1.6 * S.noise(0.12, sd + 5, 2); near = ease((17 - np.abs(q[:, 2])) / 5) * ease((13 * g.f["w"] / 9.8 - np.abs(q[:, 0])) / 2) * (digit > 0.5) * (np.abs(q[:, 1]) < 16); ridge = ridge + near * np.sin(2 * np.pi * r / 0.52)
    flow = z * 0.55 + P[:, 0] * 0.8 + 9 * warp; ridge = np.where(np.abs(ridge) > 1e-3, ridge, 0.7 * np.sin(2 * np.pi * flow / 0.55))
    h_back = -0.060 * net(c1, 0.22) - 0.040 * net(c2, 0.26) - 0.030 * net(c3, 0.16) * ag - 0.05 * np.exp(-(c1[:, 0] / 0.2) ** 2) * (c1[:, 2] > 0.75) + 0.05 * S.noise(0.35, sd + 6, 3); h_pad = 0.020 * ridge + 0.05 * S.noise(0.30, sd + 7, 3) - 0.018 * net(c2, 0.2)
    h = h_back * back * (1 + 0.6 * knob.clip(0, 1)) + h_pad * pad + cut * (0.85 + 0.4 * S.noise(0.6, sd + 8, 2))
    # ---- colour
    C = np.tile(A(me["skin"], f32), (S.n, 1)); tint = lambda m, k: C.__imul__((1 + np.asarray(m, f32)[:, None] * (A(k, f32) - 1)).astype(f32)); dk = me["dark"]
    patch = S.noise(0.05, sd + 9, 3); blot = S.noise(0.20, sd + 10, 4); fleck = S.noise(0.9, sd + 11, 3); tint(back, (0.90, 0.88, 0.87)); C = C * (1 - pad[:, None] * dk) + A([0.42, 0.24, 0.17], f32) * pad[:, None] * dk; tint(pad, (1.03, 0.92, 0.90))
    tint(np.clip(0.5 + 0.8 * patch, 0, 1), (1.05, 0.95, 0.93)); tint(np.clip(0.5 + 0.9 * blot, 0, 1), (1.04, 0.88, 0.86)); tint(np.clip(fleck, 0, 1), (0.96, 0.92, 0.92))
    tint(np.clip(0.75 * knob * back * R_ * (0.8 + 0.4 * blot), 0, 1.1), (1.0, 0.72, 0.68)); tint(np.clip((0.8 * tips + 0.4 * heel) * pad * (0.85 + 0.6 * blot) * R_, 0, 1.0), (1.02, 0.74, 0.70)); tint(np.clip(vein, 0, 1) * 0.55 * (1 - dk), (0.80, 0.90, 0.95)); tint(np.clip(-cut * 4.5, 0, 1), (0.88, 0.70, 0.66)); tint(back * net(c1, 0.25) * 0.5, (0.93, 0.88, 0.87))
    fr = S.cells(5.0, sd + 12); tint(ease(np.clip(1 - fr[:, 0] / (0.10 + 0.13 * fr[:, 2]), 0, 1) * 1.6) * back * (0.25 + me["freckle"]) * (fr[:, 2] > 0.55), (0.72, 0.58, 0.47))
    # ---- gloss, light through
    rough = 0.50 + 0.04 * fleck + 0.05 * S.noise(0.2, sd + 13, 3) + 0.05 * net(c1, 0.2) * back - 0.05 * pad - 0.06 * knob.clip(0, 1) * back; thin = np.clip(0.35 * digit + 0.35 * tips + 0.4 * S.spot((38, -4, 58), (10, 10, 12), False), 0, 1)
    sh = (size, size); m = on.reshape(sh); im = fill(C.reshape(size, size, 3), m); ro = fill(rough.reshape(sh), m); tk = fill(thin.reshape(sh), m); H_ = fill(h.reshape(sh), m).astype(f32)
    # ---- nails: pink bed, pale moon, white edge, fine ridges along
    for i, n in enumerate(H.NAMES):
        px = size / H.SHEET; x0, y0 = H.NAIL_AT(i); a, b = np.meshgrid((np.arange(int(17 * px)) / px - 1) / 15, (np.arange(int(22 * px)) / px - 1) / 20); w = Field(np.stack([a.ravel() * 9, b.ravel() * 12 + 40 * i, 0 * a.ravel()], 1), np.ones(a.size, bool)); n1 = w.noise(0.7, sd + 20 + i, 3).reshape(a.shape); lg = Field(np.stack([a.ravel() * 60, b.ravel() * 1.2 + 9 * i, 0 * a.ravel()], 1), np.ones(a.size, bool)).noise(0.6, sd + 30, 3).reshape(a.shape)
        c = np.tile(A([0.60, 0.315, 0.235], f32) * (1 - 0.45 * dk), (*a.shape, 1)) * (1 + 0.08 * n1[..., None]); u = 2 * a - 1; moon = ease((0.24 - 0.18 * u**2 - b + 0.02 * n1) / 0.06) * (0.8 if n in ("thumb", "index", "middle") else 0.35); edge = ease((b - 0.895 + 0.09 * u**2 + 0.012 * n1) / 0.03); c = c * (1 - 0.45 * moon[..., None]) + A([0.68, 0.46, 0.38], f32) * 0.45 * moon[..., None]; pink = ease((b - 0.72) / 0.1) * (1 - edge); c *= 1 + pink[..., None] * (A([0.95, 0.80, 0.78], f32) - 1); c = c * (1 - edge[..., None]) + A([0.62, 0.52, 0.42], f32) * edge[..., None]; rim = ease((np.abs(u) - 0.86) / 0.12) + ease((0.05 - b) / 0.05); c *= 1 - 0.22 * rim.clip(0, 1)[..., None]
        y1 = size - int((y0 - 1) * px); x1 = int((x0 - 1) * px); sl = np.s_[y1 - a.shape[0]:y1, x1:x1 + a.shape[1]]; im[sl] = c[::-1]; ro[sl] = (0.37 + 0.05 * n1 + 0.04 * lg)[::-1]; H_[sl] = (0.014 * lg + 0.012 * n1)[::-1]; tk[sl] = 0.3
    save = lambda a, tag: Image.fromarray(a).save(ART / f"{name}_hand_{tag}.png", compress_level=3); u8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    save(u8(srgb(im)), "color"); save(u8(ro), "rough"); save(u8(tk), "thick"); np.save(OUT / f"{name}_hand_height.npy", H_); save((np.clip(H_ + 0.5, 0, 1) * 65535).astype(np.uint16), "height"); print(name, "hand height", round(float(H_.min()), 3), round(float(H_.max()), 3), round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    for n in sys.argv[1:] or ["hero"]: make(n)
