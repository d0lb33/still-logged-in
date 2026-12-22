"""The movements. hands/anim.py WHO -> build/hands/clips_WHO.npz; the engine plays them at 60 a second.
Everything is written for the right hand; the left is its mirror picture. Each frame of a hand:
  eye: where the hand's root would be seen from the eye (x right, y ahead, z up, metres; and its turn), thing: where it would be on the thing (the thing's own axes), on: 0 the first, 1 the second
  22 joints in degrees (index, middle, ring, little: knuckle, middle, end, sideways; thumb: across, away, roll, knuckle, end; cup), a, b: how much of grip A's and grip B's pressed skin
  own: whether the thing is in the hand (its place then follows from the grip); act: what the thing does (key's turn, lever's lift, degrees or 0..1)
The forearm is not here: it runs from an elbow that the engine finds."""
import json, sys
from pathlib import Path
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Q
sys.path.insert(0, str(Path(__file__).parent)); from rig import *; from grip import Grip; import thumb
FPS = 60; X, Y, Z = np.eye(3); rot = lambda ax, d: about(ax, rad(d)); cols = lambda *c: np.stack([A(v, float) for v in c], 1); ORDER = Grip.ORDER; LATE = dict(index=0.045, middle=0.028, ring=0.012, little=0.0, thumb=0.020, cup=0.0)


def vec(f, cup): return A([v for d in DIG[1:] for v in f[d]] + list(f["thumb"]) + [cup], float)


class Hand:
    def __init__(s, dur): s.dur = dur; s.root = {"eye": [], "thing": []}; s.on = []; s.f = []; s.w = [[], []]; s.own = []; s.act = []; s.still = []


class Clips:
    def __init__(s, who):
        s.who = who; s.g = Grip(who); s.grip = json.load(open(OUT / f"grip_{who}.json")); s.out = {}
        s.soft = dict(index=(14, 26, 14, 2), middle=(18, 30, 16, 0), ring=(22, 32, 17, -4), little=(26, 30, 15, -9), thumb=(2, 8, 5, 14, 16)); s.open_ = dict(index=(2, 20, 9, 4), middle=(5, 24, 11, 0), ring=(9, 25, 12, -4), little=(12, 22, 10, -10), thumb=(0, 20, 2, 10, 8))
    def pose(s, n, **k):
        """A grip's joints, or a named loose hand; k changes single fingers. ease: that much looser."""
        if n in ("soft", "open"): f, cup = dict(s.soft if n == "soft" else s.open_), 4
        else: f, cup = dict(s.grip[n]["fingers"]), s.grip[n]["cup"]
        e = k.pop("ease", 0); f.update({d: v for d, v in k.items() if d in DIG}); v = vec(f, k.get("cup", cup))
        if e: v[[0, 4, 8, 12]] -= 14 * e; v[[1, 5, 9, 13]] -= 20 * e; v[[2, 6, 10, 14]] -= 9 * e; v[17] += 12 * e; v[19] -= 6 * e
        return v
    def by(s, n, R, p):
        """The hand's root when it holds grip n's thing at (R, p metres)."""
        q = s.grip[n]; Rg, pg = A(q["R"]), A(q["at"]); H = A(R) @ Rg.T; return H, A(p, float) - H @ pg * 0.001
    def held(s, n, H, p): q = s.grip[n]; return H @ A(q["R"]), p + H @ A(q["at"]) * 0.001


def track(keys, n, smooth=2.2, width=None):
    """Keys (seconds, value) -> a value a frame, without corners."""
    t = np.arange(n) / FPS; keys = sorted(keys, key=lambda k: k[0]); T = A([k[0] for k in keys], float); V = A([np.atleast_1d(k[1]) for k in keys], float)
    if len(T) == 1: return np.repeat(V, n, 0)
    keep = np.r_[True, np.diff(T) > 1e-4]; v = PchipInterpolator(T[keep], V[keep], axis=0)(np.clip(t, T[0], T[-1])); return gaussian_filter1d(v, smooth, axis=0, mode="nearest") if smooth else v


def turns(keys, n, smooth=2.6):
    q = A([Q.from_matrix(k[1]).as_quat() for k in keys])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0: q[i] *= -1
    return unit(track([(k[0], v) for k, v in zip(keys, q)], n, smooth))


def hum(n, seed, size, slow=0.9, loop=False):
    """Life: nothing alive is quite still."""
    r = np.random.default_rng(seed); t = np.arange(n) / FPS; o = np.zeros((n, size)); L = n / FPS
    for k in range(6): f = slow * (0.4 + 0.45 * k); f = max(1, round(f * L)) / L if loop else f; o += np.sin(2 * np.pi * f * t[:, None] + r.uniform(0, 6.28, size)) * r.normal(0, 1, size) / (1 + k)
    return o * 0.45


def finish(c, h, seed=1, loop=False, life=1.0):
    n = int(round(h.dur * FPS)) + (0 if loop else 1); o = np.zeros((n, 41), np.float32); act = track(h.act or [(0, 0)], n, 1.5)[:, 0]; on = track(h.on or [(0, 0)], n, 2.0)[:, 0].clip(0, 1); still = track(h.still or [(0, 1.0)], n, 3)[:, 0]
    for k, at in (("eye", 0), ("thing", 7)):
        K = h.root[k] or [(0, np.eye(3), np.zeros(3))]; o[:, at:at + 3] = track([(t, p) for t, _, p in K], n, 2.6) + hum(n, seed + at, 3, loop=loop) * 0.0007 * life * (still if k == "eye" else still * 0.15)[:, None]; o[:, at + 3:at + 7] = turns([(t, R) for t, R, _ in K], n)
        w = hum(n, seed + at + 3, 3, loop=loop) * 0.0035 * life * (still if k == "eye" else still * 0.1)[:, None]; o[:, at + 3:at + 7] = (Q.from_rotvec(w) * Q.from_quat(o[:, at + 3:at + 7])).as_quat()
    o[:, 14] = on; F = np.zeros((n, 22)); G = sorted(h.f, key=lambda k: k[0])
    for i, (d, j) in enumerate(ORDER):                                                                 # each finger comes in its own time, and its end after its root
        F[:, i] = track([(t + (LATE[d] * lag if 0 < t < h.dur else 0) + (0.012 * (j in (1, 2)) if d != "thumb" and 0 < t < h.dur else 0), v[i]) for t, v, lag in [(k + (1.0,))[:3] for k in G]], n, 2.4)[:, 0]
    F += hum(n, seed + 40, 22, 0.7, loop) * 0.45 * life * still[:, None]; o[:, 15:37] = F
    for i in (0, 1): o[:, 37 + i] = track(h.w[i] or [(0, 0)], n, 2.0)[:, 0].clip(0, 1)
    o[:, 39] = track(h.own or [(0, 0)], n, 0)[:, 0].clip(0, 1); o[:, 40] = act; return o


# ---- places seen from the eye
HOLD_R = rot(X, -14) @ rot(Z, -4) @ cols(X, Z, -Y); HOLD_AT = A([0.015, 0.338, -0.080])                # the phone, to read
EAR_R = rot(X, -34) @ rot(Z, 8) @ cols((0, 1, 0), (0, 0, 1), (1, 0, 0)) @ np.diag([-1, 1, -1.0]); EAR_AT = A([0.083, 0.004, -0.052])
TORCH_R = rot(Z, 7) @ rot(X, 4) @ cols(X, Z, -Y); TORCH_AT = A([0.125, 0.365, -0.150])
LOW = A([0.17, 0.24, -0.34])                                                                            # out of the picture, by the pocket


def all_jules(c):
    o = c.out; S = c.pose; put = lambda n, h, **k: o.__setitem__(n, dict(hands=h, **k))
    hold = c.by("phone", HOLD_R, HOLD_AT); low = c.by("phone", rot(Z, -30) @ rot(X, 38) @ HOLD_R, LOW); hover = lambda x, y, k: vec(thumb.touch(c.g, c.grip["phone"], (x, y), k), c.grip["phone"]["cup"]); home = hover(8, -8, 9.0)
    # ---- phone up from the pocket, settle, and hold
    h = Hand(1.05); mid = c.by("phone", rot(Z, -12) @ rot(X, 14) @ HOLD_R, (0.075, 0.31, -0.24)); over = c.by("phone", rot(X, -3) @ HOLD_R, HOLD_AT + A([-0.002, 0.004, 0.007])); h.root["eye"] = [(0, *low), (0.28, *mid), (0.66, *over), (0.98, *hold)]; h.f = [(0, S("phone", ease=0.12)), (0.45, S("phone", ease=0.18)), (0.80, S("phone")), (1.0, home)]; h.w[0] = [(0, 0.6), (0.7, 0.8), (0.85, 1)]; h.own = [(0, 1)]; put("phone_up", [finish(c, h, 1)], a="phone")
    h = Hand(1.05); h.root["eye"] = [(0, *hold), (0.12, *over), (0.55, *mid), (1.0, *low)]; h.f = [(0, home), (0.25, S("phone")), (1.0, S("phone", ease=0.1))]; h.w[0] = [(0, 1)]; h.own = [(0, 1)]; put("phone_down", [finish(c, h, 2)], a="phone")
    h = Hand(6.0); h.root["eye"] = [(0, *hold)]; h.f = [(0, home)]; h.w[0] = [(0, 1)]; h.own = [(0, 1)]; put("phone_hold", [finish(c, h, 3, loop=True)], a="phone", loop=True)
    # ---- four taps, and a drag to the left and back
    spots = [(20, 12), (-10, 14), (-14, -22), (14, -40)]; keys, t = [(0, home)], 0.12
    for x, y in spots: keys += [(t + 0.20, hover(x, y, 8.0), 0), (t + 0.245, hover(x, y, 8.0), 0), (t + 0.315, hover(x, y, 0), 0), (t + 0.375, hover(x, y, 0), 0), (t + 0.46, hover(x, y, 7.0), 0)]; t += 0.60
    h = Hand(t + 0.35); h.root["eye"] = [(0, *hold)] + [k for i, (x, y) in enumerate(spots) for k in [(0.12 + i * 0.6 + 0.29, *hold), (0.12 + i * 0.6 + 0.34, *c.by("phone", rot(X, 0.5 * np.sign(y)) @ HOLD_R @ rot(Y, 0.35 * np.sign(x)), HOLD_AT + A([0, 0.0010, -0.0004]))), (0.12 + i * 0.6 + 0.45, *hold)]]; h.f = keys + [(t + 0.3, home, 0)]; h.w = [[(0, 1)], [(0, 0)] + [k for i in range(4) for k in ((0.12 + i * 0.6 + 0.29, 0), (0.12 + i * 0.6 + 0.325, 1), (0.12 + i * 0.6 + 0.38, 1), (0.12 + i * 0.6 + 0.43, 0))]]; h.own = [(0, 1)]; put("phone_taps", [finish(c, h, 4)], a="phone", b="press")
    h = Hand(2.1); path = [(0.0, home), (0.22, hover(24, -12, 7), 0), (0.32, hover(24, -12, 0), 0)] + [(0.40 + 0.055 * i, hover(24 - 40 * ease(i / 9), -12 + 5 * np.sin(i / 9 * np.pi), 0), 0) for i in range(10)] + [(0.99, hover(-16, -12, 6), 0), (1.18, hover(-14, -14, 7), 0), (1.28, hover(-14, -14, 0), 0)] + [(1.33 + 0.05 * i, hover(-14 + 36 * ease(i / 8), -14 + 4 * np.sin(i / 8 * np.pi), 0), 0) for i in range(9)] + [(1.84, hover(22, -14, 6), 0), (2.1, home, 0)]; h.root["eye"] = [(0, *hold)]; h.f = path; h.w = [[(0, 1)], [(0.28, 0), (0.34, 1), (0.90, 1), (0.96, 0), (1.24, 0), (1.30, 1), (1.74, 1), (1.80, 0)]]; h.own = [(0, 1)]; put("phone_drag", [finish(c, h, 5)], a="phone", b="press")
    # ---- to the right ear, and back
    ear = c.by("ear", EAR_R, EAR_AT); m1 = c.by("phone", rot(Z, -26) @ rot(X, 4) @ HOLD_R, (0.075, 0.285, -0.075)); m2 = c.by("ear", rot(Z, -62) @ rot(X, -14) @ HOLD_R, (0.125, 0.165, -0.058)); h = Hand(1.35); h.root["eye"] = [(0, *hold), (0.34, *m1), (0.74, *m2), (1.18, *ear), (1.35, *ear)]; h.f = [(0, home), (0.18, S("phone", ease=0.05)), (0.55, 0.5 * S("phone", ease=0.35) + 0.5 * S("ear", ease=0.25)), (0.95, S("ear"))]; h.w = [[(0, 1), (0.28, 1), (0.5, 0)], [(0.7, 0), (0.95, 1)]]; h.own = [(0, 1)]; put("phone_to_ear", [finish(c, h, 6)], a="phone", b="ear")
    h = Hand(1.30); h.root["eye"] = [(0, *ear), (0.14, *c.by("ear", EAR_R, EAR_AT + A([0.012, 0.01, 0]))), (0.55, *m2), (0.92, *m1), (1.22, *hold)]; h.f = [(0, S("ear")), (0.35, S("ear")), (0.75, 0.5 * S("phone", ease=0.35) + 0.5 * S("ear", ease=0.25)), (1.10, S("phone")), (1.26, home)]; h.w = [[(0.8, 0), (1.05, 1)], [(0, 1), (0.4, 1), (0.6, 0)]]; h.own = [(0, 1)]; put("phone_from_ear", [finish(c, h, 7)], a="phone", b="ear")
    h = Hand(5.0); h.root["eye"] = [(0, *ear)]; h.f = [(0, S("ear"))]; h.w[0] = [(0, 1)]; h.own = [(0, 1)]; put("ear_hold", [finish(c, h, 8, loop=True)], a="ear", loop=True)
    # ---- as a torch: the lamp is on its back, so its face looks at us
    tor = c.by("phone", TORCH_R, TORCH_AT); side = S("phone", thumb=thumb.touch(c.g, c.grip["phone"], (27, 18), 1.0)["thumb"]); h = Hand(0.85); h.root["eye"] = [(0, *hold), (0.42, *c.by("phone", rot(Z, 4) @ rot(X, -6) @ HOLD_R, (0.085, 0.36, -0.105))), (0.80, *tor)]; h.f = [(0, home), (0.5, side)]; h.w[0] = [(0, 1)]; h.own = [(0, 1)]; put("torch_up", [finish(c, h, 9)], a="phone")
    h = Hand(6.0); h.root["eye"] = [(0, *tor)]; h.f = [(0, side)]; h.w[0] = [(0, 1)]; h.own = [(0, 1)]; put("torch_hold", [finish(c, h, 10, loop=True, life=1.7)], a="phone", loop=True)
    h = Hand(0.85); h.root["eye"] = [(0, *tor), (0.42, *c.by("phone", rot(Z, 4) @ rot(X, -6) @ HOLD_R, (0.085, 0.36, -0.105))), (0.80, *hold)]; h.f = [(0, side), (0.35, side), (0.75, home)]; h.w[0] = [(0, 1)]; h.own = [(0, 1)]; put("torch_down", [finish(c, h, 11)], a="phone")
    # ---- a key into a lock: the lock's face at 0, y into the door, z up
    K0 = cols(Z, Y, -X); k_low = c.by("key", rot(X, -20) @ rot(Y, -20) @ K0, (0.17, 0.20, -0.36)); near = c.by("key", rot(X, 3) @ rot(Z, -4) @ K0, (0.10, 0.33, -0.17)); K = lambda y, a=0, dx=0, dz=0, tilt=0: c.by("key", rot(Y, a) @ rot(X, tilt) @ K0, (dx, y, dz)); IN = -0.0500             # the shoulder of the bow stops 2 mm short
    h = Hand(3.0); h.root["eye"] = [(0, *k_low), (0.42, *near), (3.0, *k_low)]; h.root["thing"] = [(0, *K(-0.13, 0, 0.02, 0.01, 6)), (0.62, *K(-0.075, 0, 0.004, 0.003, 4)), (0.80, *K(-0.0515 - 0.0, 0, 0.0016, -0.001, 1)), (0.92, *K(-0.0505, 0, 0, 0, 0)), (1.02, *K(-0.0490, 0, 0, 0, 0)), (1.24, *K(-0.0155, 0)), (1.40, *K(-0.0145, 0)), (1.50, *K(-0.0145, 3)), (1.78, *K(-0.0145, 88)), (1.92, *K(-0.0145, 90)), (2.16, *K(-0.0145, 2)), (2.26, *K(-0.0145, 0)), (2.50, *K(-0.052, 0)), (2.72, *K(-0.13, 0, 0.03, -0.02, 6))]; h.on = [(0.18, 0), (0.62, 1), (2.42, 1), (2.9, 0)]; h.f = [(0, S("key"))]; h.w[0] = [(0, 1)]; h.own = [(0, 1)]; h.act = [(1.42, 0), (1.78, 88), (1.92, 90), (2.16, 2), (2.26, 0)]; h.still = [(0, 1), (0.8, 0.8), (0.95, 0.1), (2.3, 0.1), (2.6, 1)]; put("key_turn", [finish(c, h, 12)], a="key", act="degrees the key has turned")
    # ---- a heavy door, flat hand: its face at 0, y into the door
    W0 = cols(-X, -Z, -Y); w_low = c.by("wall", rot(X, -38) @ rot(Y, 6) @ W0, (0.20, 0.20, -0.48)); w_mid = c.by("wall", rot(X, -14) @ W0, (0.14, 0.36, -0.20)); W = lambda y, z=0, t=0, r=8, x=0: c.by("wall", rot(X, t) @ rot(Y, r) @ W0, (x, y, z)); g0 = S("wall"); lift = S("wall", index=(-2, 20, 10, 8), middle=(0, 22, 11, 0), ring=(1, 23, 11, -5), little=(2, 20, 9, -13), thumb=(-2, 16, 0, 10, 8)); press = S("wall", index=(-14, 5, 3, 10), middle=(-15, 3, 2, 0), ring=(-14, 3, 2, -7), little=(-11, 0, 0, -18))
    h = Hand(2.3); h.root["eye"] = [(0, *w_low), (0.34, *w_mid), (1.75, *w_mid), (2.25, *w_low)]; h.root["thing"] = [(0, *W(-0.10, -0.01, -10)), (0.46, *W(-0.012, 0, -7)), (0.56, *W(0, 0, -1)), (0.66, *W(0.0005, -0.001, 0)), (1.62, *W(0.0005, -0.004, 0)), (1.76, *W(-0.004, -0.004, -6)), (2.0, *W(-0.09, -0.02, -14))]; h.on = [(0.12, 0), (0.44, 1), (1.72, 1), (2.15, 0)]; h.f = [(0, S("soft")), (0.34, lift), (0.50, lift), (0.62, g0), (0.80, press), (1.45, press), (1.66, g0), (1.80, lift), (2.2, S("soft"))]; h.w[0] = [(0.52, 0), (0.70, 1), (1.62, 1), (1.72, 0)]; h.act = [(0.62, 0), (0.80, 0.015), (1.05, 0.13), (1.35, 0.52), (1.66, 1.0)]; h.still = [(0, 1), (0.5, 0.3), (1.6, 0.5), (1.9, 1)]; put("door_push", [finish(c, h, 13)], a="wall", act="0..1 how far the door has gone")
    # ---- a brass bar handle, along x: lift it, then pull. The lever turns about a line 0.05 behind it
    H0 = cols(-Z, Y, X); q = c.grip["handle"]; HR = cols(Z, -X, -Y); hb = lambda y, z, t=0: (lambda H: (H, A([0, y, z], float) - H @ A(q["at"]) * 0.001))(rot(X, t) @ cols(-X, Z, Y)); h_low = c.by("wall", rot(X, 40) @ W0 @ np.eye(3), (0.2, 0.2, -0.45)); h_low = (rot(X, -25) @ cols(-X, Z, Y), A([0.20, 0.12, -0.46])); h_mid = (rot(X, 4) @ cols(-X, Z, Y), A([0.12, 0.22, -0.20])); arc = lambda a: (-0.05 + 0.05 * np.cos(rad(a)) + 0.0, 0.05 * np.sin(rad(a)))
    h = Hand(2.6); hh = lambda y, z, a: hb(y, z, a); h.root["eye"] = [(0, *h_low), (0.36, *h_mid), (2.1, *h_mid), (2.55, *h_low)]; h.root["thing"] = [(0, *hb(-0.10, 0.05, 10)), (0.50, *hb(-0.012, 0.022, 8)), (0.66, *hb(0, 0, 2)), (0.82, *hb(0, 0, 0)), (1.12, *hb(0.0047, 0.0212, -8)), (1.22, *hb(0.0061, 0.024, -9)), (1.92, *hb(0.0061, 0.024, -9)), (2.02, *hb(-0.006, 0.030, -4)), (2.3, *hb(-0.11, 0.05, 8))]; h.on = [(0.12, 0), (0.48, 1), (2.0, 1), (2.45, 0)]; h.f = [(0, S("soft")), (0.38, S("handle", ease=1.9)), (0.56, S("handle", ease=1.4)), (0.74, S("handle")), (1.90, S("handle")), (2.06, S("handle", ease=1.5)), (2.5, S("soft"))]; h.w[0] = [(0.62, 0), (0.80, 1), (1.88, 1), (1.98, 0)]; h.act = [(0.86, 0), (1.12, 0.9), (1.20, 1), (1.30, 1.02), (1.90, 2.0)]; h.still = [(0, 1), (0.6, 0.2), (1.9, 0.3), (2.2, 1)]; put("handle_pull", [finish(c, h, 14)], a="handle", act="0..1 lifts the lever, 1..2 pulls the door")
    # ---- the wheel: hub at 0, x to the driver's right, y up it, z to the driver. One frame a degree, -120 (left) .. 120 (right)
    h = Hand(4.0); n = 241; rows = []
    for side in (1, -1):
        rr = np.zeros((n, 41), np.float32); base = 32 if side > 0 else 32; e = np.linspace(-120, 120, n) * side                    # the left hand is its mirror picture: its wheel turns the other way
        for i, a in enumerate(e):
            up = ease((abs(a) - 45) / 75); roll = -10 * up * np.sign(a); f = S("wheel", ease=0.10 * up * (a > 0) + 0.02); f[17] += 6 * up * (a < 0); Rz = rot(Z, base + 90 - a); q = c.grip["wheel"]; Rg, pg = A(q["R"]), A(q["at"]); Hr = Rg.T; p0 = -Rg.T @ pg * 0.001; rim = A([0, -0.187, 0]); r2 = rot(X, roll); rr[i, 7:10] = Rz @ (rim + r2 @ (p0 - rim)); rr[i, 10:14] = Q.from_matrix(Rz @ r2 @ Hr).as_quat(); rr[i, 15:37] = f; rr[i, 37] = 1; rr[i, 14] = 1; rr[i, 40] = a * side
        rr[:, 10:14] *= np.where(np.r_[1, np.cumprod(np.sign((rr[1:, 10:14] * rr[:-1, 10:14]).sum(1)))][:, None] < 0, -1, 1); rows.append(rr)
    put("steer", rows, a="wheel", scrub=True, act="degrees of the wheel; frame = degrees + 120")
    # ---- gear: the knob's middle at 0 in neutral, y ahead, z up. ---- hand brake: along y through the middle of its grip, tip at +y
    G0 = rot(Z, 172); c.grip["gear_"] = q = dict(c.grip["gear"]); gk = lambda y, z=0, t=0, r=0: c.by("gear", rot(X, t) @ rot(Z, r) @ G0, (0, y, z)); start = (rot(X, 6) @ rot(Z, 12) @ c.by("gear", G0, (0, 0, 0))[0], A([0.02, -0.10, 0.10]))
    h = Hand(1.7); h.root["thing"] = [(0, *start), (0.34, *gk(-0.004, 0.020, 4, 6)), (0.46, *gk(0, 0.0, 0)), (0.56, *gk(0, 0, 0)), (0.80, *gk(0.030, -0.003, -5)), (0.88, *gk(0.032, -0.0035, -5)), (1.06, *gk(0.032, -0.0035, -5)), (1.22, *gk(0.02, 0.02, 0, 4)), (1.65, *start)]; h.on = [(0, 1)]; h.f = [(0, S("soft")), (0.26, S("gear", ease=1.1)), (0.46, S("gear")), (1.02, S("gear")), (1.20, S("gear", ease=1.0)), (1.65, S("soft"))]; h.w[0] = [(0.36, 0), (0.50, 1), (1.0, 1), (1.12, 0)]; h.act = [(0.56, 0), (0.80, 1), (0.88, 1.06), (1.02, 1)]; h.still = [(0, 1), (0.4, 0.2), (1.1, 0.3), (1.3, 1)]; put("gear_push", [finish(c, h, 15)], a="gear", act="0 neutral, 1 pushed ahead (9 degrees)")
    B0 = cols((0, 0, -1), X, (0, 1, 0)); B0 = rot(Y, 212) @ cols(X, -Z, Y); bk = lambda a, dy=0, dz=0, t=0: (lambda P: c.by("brake", rot(X, -a) @ rot(X, t) @ rot(Y, 0) @ B0, P))(A([0, 0.0 - 0.198 + 0.198 * np.cos(rad(a)) + dy, -0.198 * np.sin(rad(a)) + dz])); st = (rot(X, 6) @ bk(0)[0], A([0.02, -0.16, 0.10]))
    h = Hand(1.9); h.root["thing"] = [(0, *st), (0.36, *bk(0, -0.01, 0.026, 6)), (0.52, *bk(0)), (0.66, *bk(-1.5)), (0.74, *bk(-1.5)), (1.14, *bk(17)), (1.26, *bk(17)), (1.42, *bk(17, -0.01, 0.03, 8)), (1.86, *st)]; h.on = [(0, 1)]; tb = S("brake"); tb2 = tb.copy(); tb2[19] += 10; tb2[20] += 14; h.f = [(0, S("soft")), (0.30, S("brake", ease=1.4)), (0.52, tb), (0.66, tb), (0.74, tb2), (1.12, tb2), (1.24, tb), (1.40, S("brake", ease=1.3)), (1.86, S("soft"))]; h.w[0] = [(0.42, 0), (0.56, 1), (1.22, 1), (1.32, 0)]; h.act = [(0.52, 0), (0.66, -1.5), (0.74, -1.5), (1.14, 17), (1.26, 17)]; h.still = [(0, 1), (0.5, 0.1), (1.3, 0.2), (1.5, 1)]; put("brake_down", [finish(c, h, 16)], a="brake", act="degrees it is let down, as halden.py counts them")
    # ---- winding a window down: the winder's middle at 0, z out of the door, its arm along x at 0 degrees, knob at 0.103. For the left hand the picture is mirrored
    wind = lambda a, dz=0, lag=0: (lambda P: c.by("crank", rot(Z, -45 + 18 * np.sin(rad(a + 40)) + lag) @ rot(X, 7 * np.cos(rad(a))) @ np.eye(3), P))(A([0.103 * np.cos(rad(a)), 0.103 * np.sin(rad(a)), dz]))
    n0, turns_ = 0.62, 1150.0; tt = np.linspace(0, 1, 97); a = 34 + turns_ * (0.72 * tt + 0.28 * ease(tt)) + 9 * np.sin(2 * np.pi * tt * 3.2 + 0.6) * np.sin(np.pi * tt); h = Hand(4.2); D = 2.9; Rs = [(rot(Z, -45 + 18 * np.sin(rad(v + 40))) @ rot(X, 7 * np.cos(rad(v))), v) for v in a]; first = c.by("crank", Rs[0][0], (0.103 * np.cos(rad(a[0])), 0.103 * np.sin(rad(a[0])), 0.03)); away = (first[0], first[1] + A([-0.02, -0.03, 0.13])); lastp = c.by("crank", Rs[-1][0], (0.103 * np.cos(rad(a[-1])), 0.103 * np.sin(rad(a[-1])), 0.03)); gone = (lastp[0], lastp[1] + A([0.0, -0.04, 0.14]))
    h.root["thing"] = [(0, *away), (0.42, *first)] + [(n0 + D * u, *wind(v)) for u, v in zip(tt, a)] + [(n0 + D + 0.22, *lastp), (4.15, *gone)]; h.on = [(0, 1)]; h.f = [(0, S("soft")), (0.36, S("crank", ease=0.9)), (n0, S("crank")), (n0 + D, S("crank")), (n0 + D + 0.18, S("crank", ease=0.9)), (4.15, S("soft"))]; h.w[0] = [(0.45, 0), (n0, 1), (n0 + D, 1), (n0 + D + 0.1, 0)]; h.act = [(n0 + D * u, v - 34) for u, v in zip(tt, a)]; h.still = [(0, 1), (0.6, 0.1), (3.5, 0.1), (3.8, 1)]; put("window_down", [finish(c, h, 17)], a="crank", act="degrees the winder has turned (0..1150)", side="left", out=0.0)
    # ---- a phone picked up from a desk: it lies face up, middle of its back at 0, y ahead, z up
    LEFT = A([-0.03575, 0, -0.00395]); lie = rot(Z, 12)
    def pk(t, dx=0, dz=0, k="pick"):                                              # tipped up by its right edge, the left one stays on the desk
        return c.by(k, lie @ rot(Y, -t), lie @ (A([dx, 0, 0.00395]) + LEFT - rot(Y, -t) @ LEFT) + A([0, 0, dz]))
    up = rot(X, 24) @ rot(Z, 4) @ rot(Y, -14) @ rot(X, 40); p_low = (pk(24)[0], A([0.24, 0.12, -0.42])); lift_e = c.by("pick", rot(X, 34) @ rot(Z, 10) @ rot(Y, -30), (0.055, 0.37, -0.30)); mid_e = c.by("pick", up, (0.05, 0.352, -0.20)); mid_p = c.by("phone", up, (0.05, 0.352, -0.20)); n1 = c.by("phone", rot(X, 6) @ rot(Z, -5) @ HOLD_R, (0.03, 0.34, -0.115)); mix = (Q.concatenate([Q.from_matrix(mid_e[0]), Q.from_matrix(mid_p[0])]).mean().as_matrix(), 0.5 * (mid_e[1] + mid_p[1]))
    h = Hand(2.2); h.root["eye"] = [(0, *p_low), (0.95, *lift_e), (1.22, *mix), (1.62, *n1), (2.05, *hold)]; h.root["thing"] = [(0, *pk(26, 0.10, 0.05)), (0.40, *pk(24, 0.032, 0.012)), (0.58, *pk(20, 0.004, 0.002)), (0.68, *pk(21)), (0.82, *pk(38, 0, 0.012)), (1.2, *pk(50, 0, 0.10))]; h.on = [(0.10, 0), (0.40, 1), (0.80, 1), (1.12, 0)]; h.f = [(0, S("soft")), (0.38, S("pick", ease=0.6)), (0.62, S("pick")), (1.00, S("pick")), (1.25, 0.5 * S("pick", ease=0.15) + 0.5 * S("phone", ease=0.35)), (1.62, S("phone")), (2.05, home)]; h.w = [[(0.52, 0), (0.64, 1), (1.02, 1), (1.32, 0)], [(1.10, 0), (1.50, 1)]]; h.own = [(0, 0), (0.55, 0), (0.70, 1), (2.2, 1)]; h.still = [(0, 1), (0.5, 0.2), (0.85, 0.2), (1.2, 1)]; put("phone_pick", [finish(c, h, 18)], a="pick", b="phone")


if __name__ == "__main__":
    who = (sys.argv[1:] or ["jules"])[0]; c = Clips(who)
    if who == "jules": all_jules(c); c.thumb = thumb.table(c.g, c.grip["phone"])
    else: import anim_sam; anim_sam.all_sam(c); c.thumb = np.zeros((2, 6, 5, 5))
    np.savez(OUT / f"clips_{who}.npz", names=list(c.out), info=json.dumps({k: {a: b for a, b in v.items() if a != "hands"} for k, v in c.out.items()}), thumb=c.thumb, **{f"{k}_{i}": h for k, v in c.out.items() for i, h in enumerate(v["hands"])}); print({k: [h.shape[0] for h in v["hands"]] for k, v in c.out.items()})
