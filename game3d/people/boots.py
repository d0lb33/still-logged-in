"""What people have on their feet: boots (plain brown leather lace-ups, worn, with a stitched welt and a cleated rubber sole), trainers, and black leather shoes. /opt/miniconda3/bin/python3 people/boots.py -> build/people/{boots,trainers,shoes}.npz
Low ones have the same points as the boots; above their edge it is the sock.
Left boot, metres, 0 at the ankle joint, toes to -Y, x outward (his or her left). The right one is the mirror image. Parts: name|V, name|F (quads), name|C (colour per point), name|R (roughness per point)."""
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parents[1] / "build/people"; FLOOR = -0.108
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def ramp(x, a, b): return ease((x - a) / (b - a))
def bell(x, c, w): return np.exp(-((x - c) / w) ** 2)
def grid(n, m, close=True):
    I = np.arange(n * m).reshape(n, m); J = np.roll(I, -1, 1) if close else I[:, 1:]; I = I if close else I[:, :-1]; return np.stack([I[:-1], J[:-1], J[1:], I[1:]], -1).reshape(-1, 4)
def noise(P, size, seed, k=3):
    r = np.random.default_rng(seed); o = 0
    for i in range(k):
        s = size / 2**i; q = P / s; b = np.floor(q).astype(int); f = q - b; f = f * f * (3 - 2 * f); T = r.random((32, 32, 32)); h = lambda a, b_, c: T[a % 32, b_ % 32, c % 32]; x, y, z = b.T; u, v, w = f.T
        o = o + ((h(x, y, z) * (1 - u) + h(x + 1, y, z) * u) * (1 - v) + (h(x, y + 1, z) * (1 - u) + h(x + 1, y + 1, z) * u) * v) * (1 - w) * 0.5**i + ((h(x, y, z + 1) * (1 - u) + h(x + 1, y, z + 1) * u) * (1 - v) + (h(x, y + 1, z + 1) * (1 - u) + h(x + 1, y + 1, z + 1) * u) * v) * w * 0.5**i
    return o / (2 - 0.5 ** (k - 1))


HEEL, TOE = 0.070, -0.212
def outline(t, front=TOE, back=HEEL, wide=1.0, round_=1.0):
    """Round the foot as seen from above: t 0..1 from the back of the heel, along the outside, to the toe and home along the inside."""
    a = 2 * np.pi * t; s = (1 - np.cos(a)) / 2; y = back + (front - back) * s; out = np.sin(a) >= 0; f = (y - HEEL) / (TOE - HEEL)
    w = np.interp(f, [0, .06, .15, .3, .45, .6, .74, .86, .95, 1], [0, .0225, .032, .0335, .034, .042, .0475, .043, .029, 0] if True else 0); wi = np.interp(f, [0, .06, .15, .3, .45, .6, .74, .86, .95, 1], [0, .0225, .0315, .030, .0285, .036, .0435, .043, .032, 0]); e = np.abs(np.sin(a)) ** 0.9
    return y, np.where(out, 1, -1) * np.where(out, w, wi) * wide


def stand(V, J, R, n):
    """The boot on a person's foot: turned out as the foot is, the sole bent at the ball when the heel is up."""
    s = 1 if n == "L" else -1; a = np.radians(18.8 * s); F = R["foot" + n] @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); an = np.arcsin(np.clip(-(F @ np.array([0, -1.0, 0]))[2], 0, 1)) * 0.92
    X = np.asarray(V, float) * [s, 1, 1]; k = ramp(-X[:, 1], 0.095, 0.145) * an; py, pz = -0.112, -0.095; y, z = X[:, 1] - py, X[:, 2] - pz; X[:, 1], X[:, 2] = py + y * np.cos(k) + z * np.sin(k), pz - y * np.sin(k) + z * np.cos(k); return X @ F.T + J["ankle" + n]


def make(kind="boots"):
    low_, soft = kind != "boots", kind == "trainers"; o = {}; n, m = 150, 220; t = np.arange(m) / m
    # how high the leather stands at each place, from the welt up over the toes, up the instep and round the ankle
    z = np.r_[np.linspace(0, 1, 40) ** 1.0 * 0.030, 0.030 + np.linspace(0, 1, n - 40 + 1)[1:] * 0.135]; X = np.zeros((n, m, 3)); zz = np.zeros((n, m)); Fr = np.zeros((n, m))
    for i, h in enumerate(z):
        fr = np.interp(h, [0, .012, .024, .034, .041, .046, .052, .062, .078, .100, .125, .165], [TOE + .004, TOE + .002, TOE + .008, TOE + .022, TOE + .044, TOE + .070, TOE + .098, TOE + .124, TOE + .146, TOE + .163, TOE + .168, TOE + .166]); bk = HEEL - .004 - .006 * ramp(h, .03, .08) - .005 * ramp(h, .08, .13) + 0.002 * bell(h, .02, .012)
        a = 2 * np.pi * t; s = (1 - np.cos(a)) / 2; y = bk + (fr - bk) * s; f = (y - HEEL) / (TOE - HEEL); w, wi = np.interp(f, [0, .03, .08, .2, .3, .45, .6, .74, .86, .95, 1], [.012, .021, .029, .0325, .033, .034, .041, .046, .042, .030, .012]), np.interp(f, [0, .03, .08, .2, .3, .45, .6, .74, .86, .95, 1], [.012, .021, .029, .0315, .030, .0285, .035, .042, .042, .031, .012])
        end = np.sqrt(np.clip(1 - (2 * s - 1) ** 2, 0, 1)); round_ = np.clip(end * 1.9, 0, 1) ** 0.75; W = np.where(np.sin(a) >= 0, w, wi) * round_; up = ramp(h, .018, .150); shaft = 0.041 * end ** 0.85; W = W * (1 - up) + shaft * up; W *= 1 + .03 * bell(h, .010, .012) - .07 * ramp(h, .022, .046) * ramp(f, .45, .7); X[i] = np.stack([np.where(np.sin(a) >= 0, 1, -1) * W + .004 * ramp(f, .5, 1), y, np.full(m, FLOOR + .027 + h)], 1); Fr[i] = f; zz[i] = h
    edge = .060 + .012 * ramp(X[..., 1], .02, .06) + .030 * ramp(-X[..., 1], .000, .052); sock = ramp(zz, edge - .0008, edge + .0016) if low_ else np.zeros((n, m))
    if low_: mid = X[..., 1].mean(1, keepdims=True); X[..., 0] *= 1 - .15 * sock; X[..., 1] = mid + (X[..., 1] - mid) * (1 - .11 * sock) + .002 * sock
    # the outside: pieces of leather lying over one another, creases where it bends, a soft collar
    P = X.reshape(-1, 3); du = np.roll(X, -1, 1) - np.roll(X, 1, 1); dv = np.gradient(X, axis=0); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12; N *= np.sign((N[:, :, :2] * (X[:, :, :2] - X[:, :, :2].mean(1, keepdims=True))).sum(2).mean()); d = np.zeros((n, m)); y = X[..., 1]; h = zz; side = np.abs(X[..., 0]); line = np.full((n, m), 9.0)
    counter = ramp(y - (.018 - .25 * (h - .02)), 0, .0012) * ramp(.062 - h + .10 * (y - .03), 0, .0012); cap = ramp(-(y + .150), 0, .0012); quarter = ramp(y + .058 + .55 * np.maximum(h - .045, 0) * 0, 0, .0014); stay = ramp(.0105 - side, 0, .0010) * (y > .02); d += .0011 * counter + .0010 * cap + .0012 * quarter * (h > .008) + .0012 * stay
    if soft: d *= .55
    for e in (y - (.018 - .25 * (h - .02)) - .0032, -(y + .150) - .003, y + .058 - .0032, y + .058 - .0062): line = np.minimum(line, np.abs(e))
    d -= .0004 * bell(line, 0, .0006); bend = bell(y, -.108, .022) * ramp(h, .020, .036); d += -.0021 * bend * (.5 + .5 * np.sin((y + .10 * h + .9 * (noise(P, .02, 4).reshape(n, m) - .5) * .01) * 2 * np.pi / .0105)) ** 2; ank = bell(h, .072, .014) * ramp(.03 - y, -.06, .02); d -= .0016 * ank * (.5 + .5 * np.sin(h * 2 * np.pi / .012 + 8 * y)) ; d += .0024 * ramp(h, .146, .154) * ramp(.166, h, h + .004) + .0004 * (noise(P, .004, 7).reshape(n, m) - .5) + .0016 * (noise(P, .03, 9).reshape(n, m) - .5); 
    if low_: d = d * (1 - sock) + sock * .0004 * np.sin(np.arange(m) * 2 * np.pi / 4)[None] + .0022 * bell(zz, edge - .0035, .0040) * (1 - sock)          # a soft edge, then the ribs of the sock
    V = X + N * d[..., None]
    inn = np.stack([V[-1] - N[-1] * .0035 + [0, 0, .001], V[-1] - N[-1] * .0060 - [0, 0, .004], V[-1] - N[-1] * .008 - [0, 0, .030]]); V = np.concatenate([V, inn]); Q = V.reshape(-1, 3); g = noise(Q, .010, 3) * .6 + noise(Q, .05, 5) * .4; f = np.r_[Fr.ravel(), np.zeros(3 * m)]; hh = np.r_[zz.ravel(), np.full(3 * m, .165)]; ed = np.r_[line.ravel(), np.full(3 * m, 9)]
    scuff = np.clip(ramp(f, .86, 1.0) * ramp(hh, .036, .006) + .7 * ramp(f, .10, .02) * ramp(hh, .050, .010), 0, 1) * ramp(noise(Q, .012, 21), .42, .72); soak = ramp(hh + .02 * (g - .5), .052, .020); C = np.array([.060, .030, .0145]) * (.65 + .7 * g)[:, None]; C = C * (1 - .50 * soak)[:, None]; C = C * (1 - scuff * .7)[:, None] + np.array([.115, .075, .046]) * (scuff * .7)[:, None]; C *= (1 - .55 * bell(ed, 0, .0010))[:, None]; C[-3 * m:] *= .3
    st = np.r_[(bell(line, 0, .0006) * (np.sin(Fr * 1500 + zz * 1700) > -.35)).ravel(), np.zeros(3 * m)]; C = C * (1 - st)[:, None] + np.array([.16, .11, .065]) * st[:, None] * .8; rough_ = .42 - .20 * soak + .16 * scuff; sk_ = np.r_[sock.ravel(), np.full(3 * m, float(low_))]
    if low_:
        own = np.array([.40, .39, .37] if soft else [.0125, .0115, .0115]) * (.82 + .36 * g)[:, None]; own *= (1 - (.42 if soft else .15) * soak)[:, None] * (1 - .5 * bell(ed, 0, .0010))[:, None]; own = own * (1 - st)[:, None] + np.array([.5, .49, .46] if soft else [.03, .028, .026]) * st[:, None]
        if soft: dirt = ramp(hh, .030, .004) * ramp(noise(Q, .014, 23), .35, .7) * .6; own = own * (1 - dirt)[:, None] + np.array([.055, .046, .036]) * dirt[:, None]
        C = own * (1 - sk_)[:, None] + np.array([.035, .035, .040]) * (.7 + .6 * g)[:, None] * sk_[:, None]; rough_ = (np.full(len(Q), .72) - .12 * soak if soft else .30 - .06 * soak + .14 * scuff) * (1 - sk_) + .9 * sk_
    o["upper|V"], o["upper|F"], o["upper|C"], o["upper|R"] = Q, grid(n + 3, m), C, rough_
    # sole: a welt with stitches, a rubber edge with grooves, a heel, cleats
    m2 = 520; t2 = np.arange(m2) / m2; prof = [(.0262, -.004), (.0275, .0000), (.0275, .0052), (.0262, .0064), (.0240, .0066), (.0232, .0056), (.0222, .0066), (.0140, .0072), (.0130, .0060), (.0118, .0070), (.0075, .0072), (.0066, .0066)]; rows = []; prof = [(.0280, -.004), (.0305, .0004), (.0305, .0030), (.0285, .0046), (.0240, .0056), (.0200, .0058), (.0195, .0050), (.0185, .0058), (.0140, .0060), (.0100, .0058), (.0060, .0052), (.0036, .0042)] if soft else prof; a = 2 * np.pi * t2; s = (1 - np.cos(a)) / 2
    y0 = HEEL - .006 + (TOE + .006 - HEEL + .006) * s; f = (y0 - HEEL) / (TOE - HEEL); end = np.sqrt(np.clip(1 - (2 * s - 1) ** 2, 0, 1)); r_ = np.clip(end * 1.9, 0, 1) ** .75; w = np.where(np.sin(a) >= 0, np.interp(f, [0, .03, .08, .2, .3, .45, .6, .74, .86, .95, 1], [.012, .021, .029, .0325, .033, .034, .041, .046, .042, .030, .012]), -np.interp(f, [0, .03, .08, .2, .3, .45, .6, .74, .86, .95, 1], [.012, .021, .029, .0315, .030, .0285, .035, .042, .042, .031, .012])) * r_; base = np.stack([w + .004 * ramp(f, .5, 1), y0], 1); tg = np.roll(base, -1, 0) - np.roll(base, 1, 0); nn = np.stack([tg[:, 1], -tg[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None]; nn *= np.sign((nn * (base - base.mean(0))).sum()); arch = bell(f, .40, .075); per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(base, axis=0), axis=1))]; lug = np.clip(np.sin(per * 2 * np.pi / .0150) * 4, -1, 1) * .5 + .5; lug = lug if kind == "boots" else np.ones(m2); arch = arch * (.25 if soft else 1.0); spring = .010 * ramp(f, .80, 1.0) + .002 * ramp(f, .08, 0)
    for zz_, out_ in prof: rows.append(np.c_[base + nn * out_ * (1 - .15 * arch)[:, None], np.full(m2, FLOOR + zz_) + spring * (1 - zz_ / .03)])
    cut = (.0066 * (1 - lug) + .011 * arch)[:, None]; low = np.c_[base + nn * .0060, FLOOR + cut[:, 0] + spring]; low2 = np.c_[base + nn * -.004, FLOOR + cut[:, 0] + spring]; rows += [low, low2, np.c_[base + nn * -.007, FLOOR + .0070 + spring + .004 * arch]]
    for k in (.6, .3, .02): rows.append(np.c_[(base - [0, -.06]) * [k, k] + [0, -.06] - 0 * base, FLOOR + .0070 + spring * k])
    S = np.stack(rows); q = S.reshape(-1, 3); g = noise(q, .02, 14); C = np.array([.018, .015, .013]) * (.6 + .8 * g)[:, None]; C[:4 * m2] = np.array([.052, .032, .018]) * (.6 + .7 * g[:4 * m2])[:, None]; mud = ramp(noise(q, .018, 31), .55, .75) * .5; C[4 * m2:] = C[4 * m2:] * (1 - mud[4 * m2:, None]) + np.array([.050, .042, .034]) * mud[4 * m2:, None]; stw = (np.sin(per * 2 * np.pi / .0042) > -.2) * 1.0; C[1 * m2:3 * m2] = C[1 * m2:3 * m2] * (1 - .6 * np.tile(stw, 2)[:, None]) + np.array([.20, .15, .10]) * .6 * np.tile(stw, 2)[:, None]; 
    if soft: dirt = (ramp(q[:, 2] - FLOOR, .016, .003) * .5 + .5 * mud) * ramp(noise(q, .012, 33), .25, .7); C = np.array([.44, .43, .40]) * (.8 + .4 * g)[:, None] * (1 - dirt)[:, None] + np.array([.06, .052, .042]) * dirt[:, None]
    elif low_: C = np.array([.010, .0095, .009]) * (.7 + .6 * g)[:, None]
    o["sole|V"], o["sole|F"], o["sole|C"], o["sole|R"] = q, grid(len(S), m2), C, np.full(len(q), .5)
    # laces and pull loop
    def rope(path, r, k=8):
        p = np.asarray(path, float); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T, [0.3, .5, .8]); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(T, u); a = np.linspace(0, 2 * np.pi, k, endpoint=False); return (p[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None])).reshape(-1, 3), grid(len(p), k)
    Vs, Fs, b = [], [], 0; at = lambda h_, x_: V[int(np.searchsorted(z, h_))][np.where(np.sin(2 * np.pi * t) * np.sign(x_) >= 0)[0]]
    def spot(h_, x_): r = at(h_, x_ if x_ else 1); r = r[r[:, 1] < .0]; return r[np.argmin(np.abs(np.abs(r[:, 0]) - abs(x_)))] 
    eye = [(h_, s_ * .0125) for h_ in np.linspace(.046 if low_ else .050, .082 if low_ else .150, 7) for s_ in (1, -1)]; E = [spot(h_, x_) for h_, x_ in eye]
    for i in range(0, 14, 2):
        for a_, b_ in ((E[i], E[i + 1]),) + (((E[i], E[i + 3]), (E[i + 1], E[i + 2])) if i < 12 else ()):
            q = np.linspace(0, 1, 14)[:, None]; p = a_ * (1 - q) + b_ * q; p[:, 1] -= .0022 + .0034 * np.sin(np.pi * q[:, 0]); r, g_ = rope(p, .0016); Vs.append(r); Fs.append(g_ + b); b += len(r)
    top = (E[12] + E[13]) / 2 - [0, .004, 0]
    for s_ in (1, -1):
        q = np.linspace(0, 1, 40); lo = np.stack([s_ * (.034 * np.sin(np.pi * q) * (1 - .15 * q)), -.012 * np.sin(np.pi * q) - .003, -.030 * np.sin(np.pi * q * .95) ** 1 * (q ** .5)], 1) + top; r, g_ = rope(lo, .0015); Vs.append(r); Fs.append(g_ + b); b += len(r); lo = np.stack([s_ * .020 * q, -.008 * np.sin(np.pi * q * .7) - .003, -.052 * q ** 1.3], 1) + top; r, g_ = rope(lo, .0015); Vs.append(r); Fs.append(g_ + b); b += len(r)
    q = np.vstack(Vs); o["lace|V"], o["lace|F"], o["lace|C"], o["lace|R"] = q, np.vstack(Fs), np.tile([.42, .41, .38] if soft else [.012, .012, .012] if low_ else [.030, .020, .013], (len(q), 1)), np.full(len(q), .6)
    ht = V[int(np.searchsorted(z, .070)) if low_ else n - 1][0]; q = np.linspace(0, np.pi, 24); path = np.stack([0 * q, ht[1] + .0015 + .004 * np.sin(q) - .0050 * (1 - np.cos(q)) * .5, ht[2] - .014 + .030 * np.sin(q)], 1); wdt = np.linspace(-.0055, .0055, 5); L = np.concatenate([np.stack([path + [w_, .0008 * k, 0] for w_ in wdt], 1) for k in (1,)]).reshape(-1, 3); o["loop|V"], o["loop|F"], o["loop|C"], o["loop|R"] = L, grid(24, 5, False), np.tile([.045, .028, .016], (len(L), 1)), np.full(len(L), .55)
    
    if low_: o["loop|V"] = o["loop|V"] * [.9, 1, .6] + [0, 0 if soft else -.012, .4 * ht[2] - (0 if soft else .020)]; o["loop|C"] = np.tile([.40, .39, .37] if soft else [.012, .012, .012], (len(L), 1))
    np.savez(OUT / f"{kind}.npz", **{k: (v.astype(np.int32) if k[-1] == "F" else v.astype(np.float32)) for k, v in o.items()}); print({k: v.shape for k, v in o.items() if k[-1] in "VF"}, "box", o["sole|V"].min(0).round(3), o["upper|V"].max(0).round(3))


if __name__ == "__main__": [make(k) for k in ("boots", "trainers", "shoes")]
