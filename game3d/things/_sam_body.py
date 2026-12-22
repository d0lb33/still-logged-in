"""How Sam sits and stands: skeleton, a body for the cloth to lie on, and the cut of his clothes before they fall. Used by things/_sam_cloth.py inside Blender (numpy only).
Metres, origin on the ground (seat: the Halden's own origin), faces -Y, his left is +x."""
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "things"))
from walkers import V, cone, egg, ease, ik, join, ramp, rx, ry, rz, solid, unit  # noqa: E402

UP, FORE = 0.290, 0.262
THIGH, SHIN = 0.440, 0.420


def spine(P, k, pel, mid, che, nek, hed):
    """P the middle of the pelvis; then each piece's turn."""
    J, R = dict(pelvis=P), dict(pelvis=pel, mid=mid, chest=che, neck=nek, head=hed)
    J["waist"] = P + pel @ V(0, 0, 0.10) * k; J["chest"] = J["waist"] + mid @ V(0, 0, 0.21) * k; J["neck"] = J["chest"] + che @ V(0, 0.018, 0.205) * k; J["skull"] = J["neck"] + nek @ V(0, 0, 0.078) * k
    return J, R


HEAD0 = V(0, 0.092, -0.085)                              # the head turns about this place in its own mesh: the middle of the neck, under the skull


def on_head(J, R, p): return J["skull"] + (np.asarray(p, float) - HEAD0) @ R["head"].T


def arm(J, R, n, wrist, pole, lift=0.0, fwd=0.0):
    s = 1 if n == "L" else -1
    J["shoulder" + n] = J["chest"] + R["chest"] @ V(s * 0.182, -0.012 - fwd, 0.142 + lift)
    J["elbow" + n], J["wrist" + n] = ik(J["shoulder" + n], np.asarray(wrist, float), UP, FORE, np.asarray(pole, float))


def leg(J, R, n, ankle, pole, foot):
    s = 1 if n == "L" else -1
    J["hip" + n] = J["pelvis"] + R["pelvis"] @ V(s * 0.09, 0, -0.035)
    J["knee" + n], J["ankle" + n] = ik(J["hip" + n], np.asarray(ankle, float), THIGH, SHIN, np.asarray(pole, float)); R["foot" + n] = foot


def hand(thumb, back, fingers): t = unit(np.asarray(fingers, float)); b = np.asarray(back, float); b = unit(b - t * (b @ t)); x = np.cross(b, t); return np.stack([x * (1 if x @ np.asarray(thumb, float) > 0 else -1), b, t], 1)


PARTS = np.load(ROOT / "art/sam_standin_parts.npz")
def from_phone(kind, M, at):
    """Where the hand is when the phone it holds is at M, at."""
    R, a = PARTS[f"phone_{kind}_R"], PARTS[f"phone_{kind}_at"]; H = M @ R.T; return H, at - H @ a


PH = [0.80, 1.10, 0.40, 0.30, (-0.30, -0.60, -1), -0.050, 0.066, 0.0]       # how the phone lies along the cheek; where the elbow points
def place(name):
    if name == "rest":                                    # how the clothes are cut: arms and legs a little out
        J, R = spine(V(0, 0, 0.978), 1.0, *[np.eye(3)] * 5)
        for n, s in (("L", 1), ("R", -1)):
            a = math.radians(46); sh = J["chest"] + V(s * 0.182, 0, 0.142); d = V(s * math.sin(a), 0, -math.cos(a)); J["shoulder" + n], J["elbow" + n], J["wrist" + n] = sh, sh + d * UP, sh + d * (UP + FORE)
            h = J["pelvis"] + V(s * 0.09, 0, -0.035); d = unit(V(s * 0.07, 0, -1)); J["hip" + n], J["knee" + n], J["ankle" + n] = h, h + d * THIGH, h + d * (THIGH + SHIN); R["foot" + n] = np.eye(3)
        return J, R, {}
    if name == "seat":
        J, R = spine(V(-0.362, 0.168, 0.560), 0.95, rx(-24), rz(2) @ rx(-9), rz(5) @ ry(1.5) @ rx(12), rz(4) @ rx(24), rz(4) @ rx(9))
        lap = V(-0.355, -0.075, 0.690)
        hR = hand((1, 0, 0), (-0.22, -0.10, 1), (0.52, -1, -0.16)); hL = hand((-1, 0, 0), (0.30, -0.05, 1), (-0.72, -1, -0.10))
        wR, wL = lap + V(-0.105, 0.072, 0.034), lap + V(0.118, 0.066, 0.046)
        arm(J, R, "R", wR, (-0.75, 0.75, -0.45), fwd=0.030); arm(J, R, "L", wL, (0.62, 0.85, -0.45), fwd=0.034)
        leg(J, R, "L", V(-0.268, -0.500, 0.357), (0.10, -0.3, 1), rz(8) @ rx(-4)); leg(J, R, "R", V(-0.475, -0.585, 0.357), (-0.14, -0.3, 1), rz(-10) @ rx(-10))
        held = dict(R=("lap", hR, wR), L=("lap2", hL, wL)); phone = (hand((1, 0, 0), (0.62, -1, -0.07), (0, 0.06, -1)), lap + V(0.012, 0.004, -0.004))
        return J, R, dict(hands=held, phone=phone)
    # standing: the left leg carries him, the right rests in front
    look = name == "look"
    J, R = spine(V(0.046, 0.014, 0.990), 1.0, rz(-4) @ ry(-4.5) @ rx(-3), rz(-2) @ rx(-1 if look else 3), rz(0) @ ry(2.5) @ rx(1 if look else 7), rx(9 if look else 20), (ry(0) @ rx(-3)) if look else (rz(-3) @ ry(-5) @ rx(17)))
    leg(J, R, "L", V(0.085, 0.030, 0.098), (0.12, -1, 0), rz(10)); leg(J, R, "R", V(-0.115, -0.060, 0.098), (-0.18, -1, 0), rz(-20))
    if not look:
        X, Y, Z = R["head"].T
        X, Y, Z = R["head"] @ V(1, 0, 0), R["head"] @ V(0, 1, 0), R["head"] @ V(0, 0, 1)
        y = unit(Z * PH[0] + Y * PH[1] + X * PH[2]); z = unit(X * 0.985 + Y * PH[3]); z = unit(z - y * (z @ y)); M = np.stack([np.cross(y, z), y, z], 1)
        at = on_head(J, R, (-0.0945, 0.088, -0.004)) - y * PH[6]; hR, wR = from_phone("ear", M, at)
        arm(J, R, "R", wR, PH[4], lift=PH[7], fwd=PH[5])
        e = J["elbowR"]; hL = hand((0, -1, 0.3), (0.10, -0.42, -1), (-1, 0.02, 0.24)); wL = e + V(0.098, -0.004, -0.046)
        arm(J, R, "L", wL, (0.75, 0.15, -1), fwd=0.034); held = dict(R=("ear", hR, wR), L=("cup", hL, wL))
    else:
        y = unit(V(0.10, -0.62, 0.78)); z = V(0.12, 0.80, 0.60); z = unit(z - y * (z @ y)); M = np.stack([np.cross(y, z), y, z], 1); at = V(-0.075, -0.262, 1.205); hR, wR = from_phone("hold", M, at)
        arm(J, R, "R", wR, (-0.62, 0.35, -1), fwd=0.01); wL = J["chest"] + V(0.262, -0.055, -0.372); hL = hand((-0.2, -1, 0), (1, -0.25, 0), (-0.05, -0.16, -1)); arm(J, R, "L", wL, (0.4, 1, -0.2)); held = dict(R=("hold", hR, wR), L=("lap2", hL, wL))
    return J, R, dict(hands=held, phone=(M, at))


# ---------------------------------------------------------------- the body the cloth lies on
def trunk(J, R, p, g=0.0):
    c, P_, C_, M_ = J["chest"], R["pelvis"], R["chest"], R["mid"]; k = 0.045
    d = cone(p, J["pelvis"] + P_ @ V(-0.07, 0, 0), J["pelvis"] + P_ @ V(0.07, 0, 0), 0.108 + g, 0.108 + g)
    for s in (1, -1): d = join(d, cone(p, J["pelvis"] + P_ @ V(s * 0.068, 0.034, -0.075), J["pelvis"] + P_ @ V(s * 0.068, 0.030, -0.02), 0.096 + g, 0.09 + g), k)
    d = join(d, cone(p, J["waist"] + M_ @ V(-0.052, -0.004, 0.02), J["waist"] + M_ @ V(0.052, -0.004, 0.02), 0.104 + g, 0.104 + g), k)
    d = join(d, cone(p, c + C_ @ V(-0.082, -0.004, 0.02), c + C_ @ V(0.082, -0.004, 0.02), 0.116 + g, 0.116 + g), k)
    d = join(d, cone(p, c + C_ @ V(-0.08, 0.030, 0.095), c + C_ @ V(0.08, 0.030, 0.095), 0.088 + g, 0.088 + g), k)
    for n in "LR": d = join(d, cone(p, J["neck"] + C_ @ V(0, -0.002, -0.032), J["shoulder" + n] * 0.92 + c * 0.08 + C_ @ V(0, 0.008, 0.008), 0.058 + g, 0.047 + g), 0.03)
    return d


def arms(J, p, n, g=0.0, cuff=0.0):
    e = J["elbow" + n]; return join(cone(p, J["shoulder" + n], e, 0.057 + g, 0.044 + g), cone(p, e, J["wrist" + n], 0.044 + g, 0.031 + g + cuff), 0.02)


def legs(J, p, n, g=0.0, hem=0.0):
    k = J["knee" + n]; return join(cone(p, J["hip" + n], k, 0.090 + g, 0.060 + g), cone(p, k, J["ankle" + n], 0.060 + g, 0.046 + g + hem), 0.025)


def neck(J, R, p, g=0.0): return cone(p, J["neck"] - R["chest"] @ V(0, 0, 0.05), J["skull"] - R["neck"] @ V(0, 0, 0.012), 0.050 + g, 0.047 + g)


SEAT = lambda p: np.minimum((p - V(-0.36, 0.10, 0.4465)) @ V(0, math.sin(math.radians(11)), math.cos(math.radians(11))), (p - V(-0.36, 0.366, 0.68)) @ V(0, -math.cos(math.radians(20.5)), math.sin(math.radians(20.5))))


def body(name, sleeves=True):
    J, R, more = place(name)
    def f(p):
        d = trunk(J, R, p)
        for n in "LR":
            d = join(d, arms(J, p, n) if sleeves else cone(p, J["shoulder" + n], J["shoulder" + n] * 0.75 + J["elbow" + n] * 0.25, 0.057, 0.054), 0.02); d = join(d, legs(J, p, n), 0.03)
        d = join(d, neck(J, R, p), 0.02)
        return np.maximum(d, 0.012 - SEAT(p)) if name == "seat" else d
    a = np.array([q for q in J.values()]); P, T, N = solid(f, a.min(0) - 0.16, a.max(0) + 0.14, 0.010); return P, T


# ---------------------------------------------------------------- clothes as cut
RJ, RR, _ = place("rest")
def jacket():
    c = RJ["chest"]
    def f(p):
        d = trunk(RJ, RR, p, 0.026)
        d = join(d, cone(p, V(-0.085, 0.004, 0.86), V(-0.095, 0.006, 1.32), 0.128, 0.130), 0.05); d = join(d, cone(p, V(0.085, 0.004, 0.86), V(0.095, 0.006, 1.32), 0.128, 0.130), 0.05); d = join(d, cone(p, V(0, 0.004, 0.86), V(0, 0.006, 1.30), 0.133, 0.133), 0.03)
        for n in "LR": d = join(d, arms(RJ, p, n, 0.021, -0.006), 0.045)
        return d
    P, T, N = solid(f, V(-0.68, -0.20, 0.80), V(0.68, 0.22, 1.58), 0.0098)
    keep = P[:, 2] > 0.868 + 0.012 * np.cos(P[:, 0] * 9)
    for s, n in ((1, "L"), (-1, "R")): d = unit(RJ["wrist" + n] - RJ["elbow" + n]); keep &= (P - RJ["wrist" + n]) @ d < 0.004
    nk = RJ["neck"]; q = P - nk; keep &= ~((np.hypot(q[:, 0] / 0.076, (q[:, 1] + 0.012) / 0.080) < 1) & (q[:, 2] > -0.10))           # the neck
    open_ = np.interp(P[:, 2], [1.20, 1.23, 1.42, 1.60], [0, 0.007, 0.056, 0.075]); keep &= ~((np.abs(P[:, 0]) < open_) & (P[:, 1] < -0.02))   # open at the throat
    return trim(P, T, keep)


def jeans():
    def f(p):
        d = trunk(RJ, RR, p, 0.010); d = np.maximum(d, p[..., 2] - 1.08)
        for n in "LR": d = join(d, legs(RJ, p, n, 0.014, 0.018), 0.025)
        return d
    P, T, N = solid(f, V(-0.34, -0.20, 0.03), V(0.34, 0.24, 1.10), 0.0110); return trim(P, T, (P[:, 2] < 1.045) & (P[:, 2] > 0.062))


def shirt():
    def f(p): return join(trunk(RJ, RR, p, 0.004), neck(RJ, RR, p, 0.010), 0.035)
    P, T, N = solid(f, V(-0.16, -0.20, 1.10), V(0.16, 0.16, 1.62), 0.006)
    q = P - RJ["neck"]; ring = q[:, 2] - 0.006 - 0.42 * (q[:, 1] + 0.01); return (*trim(P, T, (ring < 0) & ((np.abs(P[:, 0]) < 0.135) & (P[:, 1] < -0.03) | (q[:, 2] > -0.06)) & (P[:, 2] > 1.13)),)


def trim(P, T, keep):
    T = T[keep[T].all(1)]; n = len(P)                      # the biggest piece only
    lab = np.arange(n)
    while True:
        m = lab[T].min(1); new = lab.copy()
        for k in range(3): np.minimum.at(new, T[:, k], m)
        new = new[new]
        if (new == lab).all(): break
        lab = new
    r = lab[T[:, 0]]; big = np.bincount(r).argmax(); T = T[r == big]; i, j = np.unique(T, return_inverse=True); return P[i], j.reshape(-1, 3)


# ---------------------------------------------------------------- moving cloth from how it was cut to how he sits
def frame(d, h): d = unit(d); h = unit(h - d * (h @ d)); return np.stack([h, np.cross(d, h), d], 1)


def weights(P):
    """How much each point follows each piece: pelvis mid chest neck, then upper, fore, thigh, shin for L, R."""
    W = np.zeros((len(P), 12)); J = RJ; tr = trunk(J, RR, P)
    A = np.stack([arms(J, P, n) for n in "LR"], 1); L = np.stack([legs(J, P, n) for n in "LR"], 1); w = np.ones(len(P))
    for i, n in enumerate("LR"):
        s = 1 if n == "L" else -1; sh, e, wr = J["shoulder" + n], J["elbow" + n], J["wrist" + n]; d = unit(e - sh); t = (P - sh) @ d
        a = ramp(t, -0.035, 0.085) * ramp(s * P[:, 0], 0.12, 0.20) * (P[:, 2] > 0.95); b = ramp(t, UP - 0.05, UP + 0.05); W[:, 4 + i], W[:, 6 + i] = a * (1 - b), a * b; w = w - a
    side = ramp(P[:, 0], -0.035, 0.035); low = ramp(P[:, 2], 1.000, 0.880) * w
    for i, n in enumerate("LR"):
        t = (P - J["hip" + n]) @ unit(J["knee" + n] - J["hip" + n]); b = ramp(t, THIGH - 0.06, THIGH + 0.06); a = low * (side if n == "L" else 1 - side); W[:, 8 + i], W[:, 10 + i] = a * (1 - b), a * b
    w = w - low; z = P[:, 2]; m = ramp(z, 1.02, 1.14); c = ramp(z, 1.22, 1.36); k = ramp(z, 1.50, 1.60); W[:, 0], W[:, 1], W[:, 2], W[:, 3] = w * (1 - m), w * m * (1 - c), w * c * (1 - k), w * c * k; return W


def move(P, J, R):
    W = weights(P); O = np.zeros_like(P); K = []
    for q, r in (("pelvis", "pelvis"), ("waist", "mid"), ("chest", "chest"), ("neck", "neck")): K.append((RJ[q], np.eye(3), J[q], R[r]))
    for a, b, c, rest in (("shoulder", "elbow", "wrist", V(0, -1, 0)), ("hip", "knee", "ankle", V(0, 1, 0))):
        up, lo = [], []
        for n in "LR":
            d0, d1, e1 = RJ[b + n] - RJ[a + n], unit(J[b + n] - J[a + n]), unit(J[c + n] - J[b + n]); h0 = np.cross(d0, rest); h1 = np.cross(d1, e1)
            if np.linalg.norm(h1) < 0.25: h1 = np.cross(d1, R["chest" if a == "shoulder" else "foot" + n] @ rest)
            up.append((RJ[a + n], frame(d0, h0), J[a + n], frame(d1, h1))); lo.append((RJ[b + n], frame(d0, h0), J[b + n], frame(e1, h1)))
        K += up + lo
    for i, (p0, r0, p1, r1) in enumerate(K): O += W[:, i:i + 1] * ((P - p0) @ (r1 @ r0.T).T + p1)
    return O


if __name__ == "__main__":
    for n in ("rest", "seat", "stand", "look"):
        J, R, m = place(n); print(n, {k: v.round(3).tolist() for k, v in J.items()})
        if n != "rest": print("   eye", on_head(J, R, (0, 0, 0)).round(3), "top", on_head(J, R, (0, 0.08, 0.128)).round(3), {k: round(float(np.degrees(np.arccos(np.clip(m["hands"][k][1][:, 2] @ unit(J["wrist" + k] - J["elbow" + k]), -1, 1)))), 0) for k in "LR"}, "miss", {k: round(float(np.linalg.norm(m["hands"][k][2] - J["wrist" + k])), 3) for k in "LR"})
    for f in (jacket, jeans, shirt): P, T = f(); print(f.__name__, len(P), len(T))
