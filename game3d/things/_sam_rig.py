"""Somebody's build and how he sits and stands (Sam unless who=NAME is given, or WHO=NAME in the environment; people/cast/NAME.json, part "clothes", says what is different from Sam): a man's body (Blender's CC0 base mesh, made slighter), a skeleton, and the poses. numpy only; the clothes fall on this.
  Blender -b --factory-startup -P things/_sam_rig.py     works out once how the skin follows the bones -> build/wardrobe/weights.npz
Metres. He faces -Y, his left is +x. Seat: the Halden's own space. Standing: origin on the ground between his feet."""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True
WHO = next((a[4:] for a in sys.argv if a.startswith("who=")), os.environ.get("WHO", "sam")); os.environ["WHO"] = WHO; sys.argv = [a for a in sys.argv if not a.startswith("who=")]
WORK = ROOT / "build/wardrobe" / ("" if WHO == "sam" else WHO); WORK.mkdir(parents=True, exist_ok=True)      # everything in between; Sam's lies at the top because he was first
_cast = Path(os.environ.get("CAST", ROOT / f"people/cast/{WHO}.json")); ME = json.loads(_cast.read_text()).get("clothes", {}) if _cast.exists() else {}


def me(path, default):
    """One of this person's settings, "body.tall" for instance. What is not said is as Sam has it."""
    q = ME
    for k in path.split("."):
        if not isinstance(q, dict) or k not in q: return default
        q = q[k]
    return q


HANDOUT = Path(os.environ.get("HANDS_OUT") or ROOT / "build/hands").resolve()                  # as hands/persons.py has it
HANDS = me("hands", WHO)                                   # whose hands: build/hands/rig_NAME.npz and so on
TALL = me("body.tall", 1.065)                              # the base bodies are 1.68 m (man) and 1.64 m (woman); this makes Sam about 1.80
K = TALL / 1.065                                           # how much bigger than Sam: garments and poses go with it


def V(*a): return np.array(a, float)
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def ramp(x, a, b): return ease((x - a) / (b - a))
def rx(d): a = math.radians(d); c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(d): a = math.radians(d); c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(d): a = math.radians(d); c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def about(k, a): k = unit(np.asarray(k, float)); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def between(a, b): a, b = unit(a), unit(b); v = np.cross(a, b); s = np.linalg.norm(v); return np.eye(3) if s < 1e-9 else about(v, math.atan2(s, a @ b))
def frame(d, h): d = unit(d); h = unit(h - d * (h @ d)); return np.stack([h, np.cross(d, h), d], 1)
def hand(n, back, fingers):
    """A hand's own axes as columns: toward the thumb, out of the back of the hand, along the fingers. n: L or R."""
    t = unit(np.asarray(fingers, float)); b = np.asarray(back, float); b = unit(b - t * (b @ t)); return np.stack([np.cross(b, t) * (-1 if n == "L" else 1), b, t], 1)


# where the joints are in the body as it was modelled
REST = {k: V(*v) * TALL for k, v in dict(pelvis=(0, 0.005, 0.885), waist=(0, 0.020, 0.985), chest=(0, 0.030, 1.165), neck=(0, 0.030, 1.385), skull=(0, 0.000, 1.500), top=(0, -0.02, 1.68),
        clavL=(0.022, -0.020, 1.365), shoulderL=(0.176, 0.012, 1.335), elbowL=(0.284, 0.010, 1.095), wristL=(0.362, -0.066, 0.858), palmL=(0.418, -0.108, 0.770),
        hipL=(0.092, 0.000, 0.865), kneeL=(0.142, 0.010, 0.455), ankleL=(0.170, 0.055, 0.080), toeL=(0.215, -0.070, 0.015)).items() | {k: tuple(q) for k, q in me("body.joints", {}).items()}}
if me("body.base", "male") != "male" and not me("body.joints", None):      # the two base bodies have the same points in the same order: a joint goes where the skin round it went
    _b = np.load(ROOT / "build/people/bodies.npz"); _m, _o = (_b[f"GEO-body_{n}_realistic|V"].astype(float) * TALL for n in ("male", me("body.base", "male")))
    for _k, _q in list(REST.items()): _d = np.linalg.norm(_m - _q, axis=1); _i = np.argsort(_d)[:160]; _w = np.exp(-(_d[_i] / _d[_i].mean()) ** 2); REST[_k] = _q + (_w[:, None] * (_o - _m)[_i]).sum(0) / _w.sum() * ([0, 1, 1] if abs(_q[0]) < 1e-6 else 1)
REST["wristL"] = REST["wristL"] + K * V(0.0163, -0.0012, 0.0073)      # the middle of the wrist as the skin has it: the hands turn about that point
for k in [k for k in REST if k.endswith("L")]: REST[k[:-1] + "R"] = REST[k] * V(-1, 1, 1)
UP, FORE = (float(np.linalg.norm(REST[a] - REST[b])) for a, b in (("elbowL", "shoulderL"), ("wristL", "elbowL"))); THIGH, SHIN = (float(np.linalg.norm(REST[a] - REST[b])) for a, b in (("kneeL", "hipL"), ("ankleL", "kneeL")))
# bone: from, to, which joint it turns about
BONES = dict(pelvis=("pelvis", "waist"), mid=("waist", "chest"), chest=("chest", "neck"), neck=("neck", "skull"), head=("skull", "top"))
for n in "LR": BONES.update({"clav" + n: ("clav" + n, "shoulder" + n), "up" + n: ("shoulder" + n, "elbow" + n), "fore" + n: ("elbow" + n, "mid" + n), "turn" + n: ("mid" + n, "wrist" + n), "hand" + n: ("wrist" + n, "palm" + n), "thigh" + n: ("hip" + n, "knee" + n), "shin" + n: ("knee" + n, "ankle" + n), "foot" + n: ("ankle" + n, "toe" + n)})
for n in "LR": REST["mid" + n] = (REST["elbow" + n] + REST["wrist" + n]) / 2
NAMES = list(BONES)
EYES = V(*me("body.eyes", (0, -0.133, 1.681) if K == 1 and me("body.base", "male") == "male" else tuple(REST["skull"] + K * (V(0, -0.133, 1.681) - V(0, 0, 1.500) * 1.065))))                                 # between the pupils: the origin of the head made in people/
HANDREST = {n: hand(n, (1 * s, -0.12, 0.42), (0.070 * s, -0.045, -0.150)) for n, s in (("L", 1), ("R", -1))}


def _along(P, a, b): d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); return a + t[:, None] * d


def base():
    """His skin, standing with the arms a little out."""
    B = np.load(ROOT / "build/people/bodies.npz"); b = f"GEO-body_{me('body.base', 'male')}_realistic"; P = B[b + "|V"].astype(float) * TALL; F = B[b + "|F"]
    J = REST; x, y, z = P.T; arm = np.zeros(len(P)); Q = P.copy()
    for n, s in (("L", 1), ("R", -1)):                     # slim: thinner arms and legs, a narrower, flatter trunk
        t = (P - J["shoulder" + n]) @ unit(J["elbow" + n] - J["shoulder" + n]); a = ramp(t, -0.01, 0.10) * ramp(s * x, 0.17, 0.215); a *= ramp(np.minimum(np.linalg.norm(P - _along(P, J["shoulder" + n], J["elbow" + n]), axis=1), np.linalg.norm(P - _along(P, J["elbow" + n], J["wrist" + n]), axis=1)), 0.095, 0.080); arm = np.maximum(arm, a); a = a * (1 - ramp((P - J["wrist" + n]) @ unit(J["wrist" + n] - J["elbow" + n]), -0.15, -0.03))
        near = np.where(((P - J["elbow" + n]) @ unit(J["wrist" + n] - J["elbow" + n]) > 0)[:, None], _along(P, J["elbow" + n], J["wrist" + n]), _along(P, J["shoulder" + n], J["elbow" + n])); Q += (a * me("body.arms", 0.15))[:, None] * (near - P)
        l = ramp(z, 0.90, 0.72) * (s * x > 0) * ramp(z, 0.05, 0.14); near = np.where((z < J["knee" + n][2])[:, None], _along(P, J["knee" + n], J["ankle" + n]), _along(P, J["hip" + n], J["knee" + n])); Q += (l * me("body.legs", 0.10))[:, None] * (near - P)
    w = (1 - arm) * ramp(z, 0.72, 0.92) * ramp(z, 1.52, 1.43); near = np.stack([0 * x, np.interp(z, [0.9, 1.05, 1.3, 1.5], [0.005, 0.015, 0.02, 0.03]), z], 1); Q += (w * (me("body.trunk", 0.075) + me("body.waist", 0.05) * np.exp(-((z - 1.02) / 0.12) ** 2)))[:, None] * (near - P); Q[:, 1] += w * 0.055 * (near - P)[:, 1]
    return Q, F


def skeleton_pose(P0, pel, mid, che, nek, hed):
    J, R = dict(pelvis=np.asarray(P0, float)), dict(pelvis=pel, mid=mid, chest=che, neck=nek, head=hed); J["waist"] = J["pelvis"] + pel @ (REST["waist"] - REST["pelvis"]); J["chest"] = J["waist"] + mid @ (REST["chest"] - REST["waist"]); J["neck"] = J["chest"] + che @ (REST["neck"] - REST["chest"]); J["skull"] = J["neck"] + nek @ (REST["skull"] - REST["neck"]); return J, R


def reach(a, c, la, lb, pole):
    """Where the elbow or knee goes."""
    d = c - a; L = np.linalg.norm(d); L1 = min(L, (la + lb) * 0.9995); d = d / L; c = a + d * L1; x = (la * la - lb * lb + L1 * L1) / (2 * L1); h = math.sqrt(max(la * la - x * x, 1e-10)); p = np.asarray(pole, float); p = unit(p - d * (p @ d)); return a + d * x + p * h, c


def limb(J, R, n, kind, end, pole, close, lift=0.0, fwd=0.0):
    """kind arm: end = wrist, close = the hand's frame. leg: end = ankle, close = the foot's turn."""
    if kind == "arm":
        J["clav" + n] = J["chest"] + R["chest"] @ (REST["clav" + n] - REST["chest"]); r = REST["shoulder" + n] - REST["clav" + n]; to = r + V(0, -fwd, lift); R["clav" + n] = R["chest"] @ between(r, to); a, b, c, up, lo = "shoulder", "elbow", "wrist", "up", "fore"; J[a + n] = J["clav" + n] + R["clav" + n] @ r; J[b + n], J[c + n] = reach(J[a + n], np.asarray(end, float), UP, FORE, pole)
    else: a, b, c, up, lo = "hip", "knee", "ankle", "thigh", "shin"; J[a + n] = J["pelvis"] + R["pelvis"] @ (REST[a + n] - REST["pelvis"]); J[b + n], J[c + n] = reach(J[a + n], np.asarray(end, float), THIGH, SHIN, pole)
    d0, e0, d1, e1 = REST[b + n] - REST[a + n], REST[c + n] - REST[b + n], J[b + n] - J[a + n], J[c + n] - J[b + n]; h0, h1 = np.cross(d0, e0), np.cross(d1, e1); R[up + n] = frame(d1, h1) @ frame(d0, h0).T; R[lo + n] = frame(e1, h1) @ frame(e0, h0).T
    if kind == "arm":
        H = close @ HANDREST[n].T; R["hand" + n] = H; k = unit(e1); q = _quat(H @ R[lo + n].T); tw = 2 * math.atan2(q[1:] @ k, q[0]); tw = (tw + math.pi) % (2 * math.pi) - math.pi; R["turn" + n] = about(k, 0.62 * tw) @ R[lo + n]; J["mid" + n] = (J[b + n] + J[c + n]) / 2; J["twist" + n] = math.degrees(tw)
    else: R["foot" + n] = close


def eyes(J, R): return J["skull"] + R["head"] @ (EYES - REST["skull"])


SEATEYES = V(-0.36, 0.19, 1.18)                            # City.seat in Engine/City.swift
_lap = ROOT / f"art/{WHO}_lap.json"                            # how his hands lie in each other, from things/_sam_hands.py
LAP = {n: (np.array(q["turn"]), np.array(q["at"])) for n, q in json.loads(_lap.read_text()).items()} if _lap.exists() else None

_hold = ROOT / f"art/{WHO}_hold.json"                          # the right hand with the phone, as hands/ear_sam.py found it
HOLD = {n: (np.array(q["turn"]), np.array(q["at"])) for n, q in json.loads(_hold.read_text()).items()} if _hold.exists() else {}

_LEG = REST["hipL"][2] / (0.865 * 1.065)                  # how much longer the legs are than Sam's: standing goes with it
FOOT = me("body.foot", _LEG)                              # the size of the boots against Sam's


# Where his hands go while he talks (car space). Each arm: where the back of the hand faces, where the fingers point, the wrist, the way the elbow hangs, shoulder up, shoulder forward, what the fingers do (SHAPES in _sam_moves.py).
def _act(R, L):
    o = [];
    for n, q in (("R", R), ("L", L)): o += [hand(n, q[0], q[1]), V(*q[2]), q[3]]
    return (*o, (R[4], L[4]), (R[5], L[5]))
ACTS = dict(
    talk=(((-0.72, -0.10, 0.55), (0.30, -0.90, 0.20), (-0.500, 0.030, 0.775), (-0.45, 0.45, -0.90), 0.012, 0.022, "easy"), ((0.72, -0.10, 0.55), (-0.26, -0.92, 0.22), (-0.222, 0.015, 0.785), (0.42, 0.45, -0.90), 0.014, 0.026, "easy")),
    high=(((-0.60, -0.30, 0.55), (0.15, -0.60, 0.75), (-0.535, 0.000, 0.925), (-0.40, 0.30, -0.95), 0.020, 0.028, "easy"), ((0.60, -0.35, 0.55), (-0.18, -0.64, 0.72), (-0.188, -0.008, 0.930), (0.38, 0.30, -0.95), 0.022, 0.032, "easy")),
    open=(((-0.82, 0.05, -0.55), (-0.02, -0.97, 0.16), (-0.545, -0.020, 0.750), (-0.35, 0.50, -0.90), 0.018, 0.018, "open"), ((0.82, 0.05, -0.55), (0.06, -0.97, 0.16), (-0.165, -0.035, 0.760), (0.35, 0.50, -0.90), 0.020, 0.022, "open")),
    knee=(((-0.25, -0.22, 0.95), (0.06, -0.97, -0.22), (-0.482, -0.040, 0.750), (-0.60, 0.45, -0.70), 0.010, 0.028, "flat"), ((0.22, -0.22, 0.95), (-0.03, -0.97, -0.22), (-0.250, -0.050, 0.748), (0.55, 0.45, -0.70), 0.012, 0.032, "flat")),
    belt=(((-0.62, -0.74, 0.20), (0.52, 0.32, 0.79), (-0.560, 0.112, 0.880), (-0.45, 0.10, -0.95), 0.016, 0.020, "hook"), ((0.55, -0.62, 0.55), (-0.80, -0.30, 0.42), (-0.245, 0.050, 0.835), (0.45, 0.30, -0.90), 0.016, 0.028, "easy")),
    dash=(((-0.30, 0.35, 0.86), (0.05, -0.90, 0.42), (-0.480, -0.210, 0.852), (-0.55, 0.15, -0.90), 0.018, 0.060, "flat"), ((0.30, 0.35, 0.86), (-0.05, -0.90, 0.42), (-0.235, -0.210, 0.852), (0.50, 0.15, -0.90), 0.020, 0.064, "flat")),
    face=(((-0.65, -0.70, 0.20), (0.42, 0.10, 0.90), (-0.462, 0.040, 1.000), (-0.35, -0.10, -0.95), 0.020, 0.030, "curl"), ((0.70, -0.66, 0.20), (-0.45, 0.10, 0.88), (-0.248, 0.040, 1.000), (0.32, -0.10, -0.95), 0.022, 0.034, "curl")),
    side=(((0.62, 0.78, 0.12), (-0.18, -0.02, 0.98), (-0.660, -0.040, 0.960), (-0.20, 0.30, -0.95), 0.022, 0.016, "flat"), ((0.30, 0.05, 0.92), (0.30, -0.92, 0.05), (-0.120, 0.000, 0.770), (0.45, 0.40, -0.80), 0.018, 0.024, "easy")),
)


# More of them, for the game only: no cloth was tried in them, the sleeves take what the nearest of ACTS taught them. things/_sam_moves.py measures and packs them too.
MORE = dict(
    umbrella=(ACTS["knee"][0], ((0.95, -0.12, 0.12), (-0.12, -0.92, 0.36), (-0.205, 0.000, 0.915), (0.38, 0.35, -0.92), 0.022, 0.030, "hook")),
    wheel=(ACTS["knee"][0], ((0.28, 0.12, 0.95), (0.42, -0.90, 0.12), (-0.185, -0.010, 0.800), (0.42, 0.45, -0.90), 0.014, 0.026, "easy")),
    self=(((-0.40, -0.90, 0.12), (0.88, -0.05, 0.42), (-0.480, 0.075, 0.880), (-0.45, 0.25, -0.92), 0.016, 0.024, "flat"), ((0.40, -0.90, 0.12), (-0.88, -0.05, 0.42), (-0.235, 0.075, 0.880), (0.42, 0.25, -0.92), 0.018, 0.028, "flat")),
)


def place(name, k=0.0):
    """Every joint's place and every bone's turn. seat: k picks the lap position 0, 1, 2."""
    if name == "rest":
        J = dict(REST); return J, {b: np.eye(3) for b in NAMES}
    if name.startswith("seat"):
        way = name[5:] if len(name) > 4 else "a"; br = dict(a=0, b=0, c=0).get(way, 0)
        # sat back in the Halden's seat, a little slumped; the point between his eyes is where the game puts his face, and the head is level: the game turns it
        J, R = skeleton_pose(V(-0.362, 0.245, 0.504), rx(-39.5), rz(1) @ rx(-22.4), rz(2) @ rx(7.8), rz(1) @ rx(10.2), np.eye(3)); d = SEATEYES - eyes(J, R); J = {k: v + d for k, v in J.items()}
        lap = V(-0.360, 0.004, 0.632); lift, fwd = 0.014, 0.024
        if way == "a":                                     # hands together in the lap, the left thumb over the right
            q = LAP; hR, wR, hL, wL = q["R"][0], q["R"][1], q["L"][0], q["L"][1]; pR, pL = (-0.75, 0.55, -0.50), (0.70, 0.60, -0.50)
        elif way == "start":                               # where things/_sam_hands.py begins to look
            hR = hand("R", (-0.55, -0.35, 0.80), (0.70, -0.82, -0.18)); wR = lap + V(-0.085, 0.066, 0.030); hL = hand("L", (0.55, -0.35, 0.80), (-0.78, -0.74, -0.16)); wL = lap + V(0.108, 0.060, 0.040); pR, pL = (-0.75, 0.55, -0.50), (0.70, 0.60, -0.50)
        elif way == "b":                                   # the left hand flat on his knee, the right still in the lap
            hR = hand("R", (-0.50, -0.35, 0.80), (0.62, -0.88, -0.20)); wR = lap + V(-0.075, 0.060, 0.030); hL = hand("L", (0.12, -0.32, 0.95), (-0.10, -0.97, -0.22)); wL = V(-0.252, -0.050, 0.672); pR, pL = (-0.75, 0.55, -0.50), (0.75, 0.55, -0.45)
        else:                                              # cold: both hands drawn in between belly and thighs, elbows tight
            hR = hand("R", (-0.72, -0.50, 0.50), (0.80, -0.50, -0.30)); wR = lap + V(-0.080, 0.105, 0.045); hL = hand("L", (0.70, -0.50, 0.55), (-0.84, -0.48, -0.26)); wL = lap + V(0.090, 0.098, 0.062); pR, pL = (-0.45, 0.80, -0.50), (0.42, 0.85, -0.50); lift = 0.026
        if way in ACTS or way in MORE: hR, wR, pR, hL, wL, pL, lift, fwd = _act(*(ACTS.get(way) or MORE[way]))          # the arm positions his folds are learnt from (acting)
        (lr, ll), (fr, fl) = (lift, fwd) if way in ACTS or way in MORE else ((lift, lift + 0.002), (fwd, fwd + 0.004)); limb(J, R, "R", "arm", wR, pR, hR, lr, fr); limb(J, R, "L", "arm", wL, pL, hL, ll, fl)
        limb(J, R, "L", "leg", V(-0.285, -0.492, 0.3560 - 0.100 * (1 - FOOT)), (0.10, -0.25, 1), rz(1) @ rx(-1.5)); limb(J, R, "R", "leg", V(-0.478, -0.512, 0.3548 - 0.100 * (1 - FOOT)), (-0.16, -0.25, 1), rz(-10) @ rx(-2.5)); return J, R
    look = name == "look"
    # the left leg carries him, the hip pushed out over it; the right foot rests in front and to the side
    J, R = skeleton_pose(V(0.042, 0.010, 0.944) * _LEG, rz(-5) @ ry(-4.5) @ rx(-3), rz(-3) @ ry(-0.5) @ rx(0 if look else 2), rz(-1) @ ry(3.0) @ rx(1 if look else 7), (rz(-2) @ rx(8)) if look else (rz(-4) @ ry(-2) @ rx(22)), (rz(-4) @ rx(-9)) if look else (rz(-6) @ ry(-6) @ rx(16)))
    limb(J, R, "L", "leg", V(0.092, 0.036, 0) * _LEG + V(0, 0, 0.100 * FOOT), (0.10, -1, 0), rz(4)); limb(J, R, "R", "leg", V(-0.128, -0.070, 0) * _LEG + V(0, 0, 0.100 * FOOT), (-0.20, -1, 0), rz(-16))
    hL = hand("L", (1, -0.05, 0.10), (-0.05, -0.22, -1)); wL = J["hipL"] + K * V(0.104, -0.058, 0.090); limb(J, R, "L", "arm", wL, (0.75, 1.0, 0.0), hL, 0.004, 0.0)          # in the pocket
    if name == "lift": hR = hand("R", (-0.6, -0.3, 0.6), (0.10, -0.75, 0.60)); wR = J["chest"] + K * V(-0.400, -0.360, 0.080); limb(J, R, "R", "arm", wR, (-0.65, 0.15, -1), hR, 0.004, 0.02); return J, R   # on the way up
    if look: hR = hand("R", (-0.25, -0.80, -0.50), (0.42, -0.42, 0.80)); wR = J["chest"] + K * V(-0.130, -0.250, -0.085); hR, wR = HOLD.get(name, (hR, wR)); limb(J, R, "R", "arm", wR, (-0.65, 0.45, -1), hR, 0.004, 0.02)
    else: H = R["head"]; wR = eyes(J, R) + H @ (K * V(-0.112, 0.062, -0.125)); hR = hand("R", H @ V(-0.88, -0.30, 0.05), H @ V(0.16, 0.02, 1.0)); hR, wR = HOLD.get(name, (hR, wR)); limb(J, R, "R", "arm", wR, (0.10, -0.30, -1), hR, 0.020, 0.030)      # the elbow hangs in front of his ribs, as it does when a phone is held a long time
    return J, R


def _quat(M):
    q = np.empty(4); t = np.trace(M)
    if t > 0: s = math.sqrt(t + 1) * 2; q[:] = 0.25 * s, (M[2, 1] - M[1, 2]) / s, (M[0, 2] - M[2, 0]) / s, (M[1, 0] - M[0, 1]) / s
    else:
        i = int(np.argmax(np.diag(M))); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(max(1 + M[i, i] - M[j, j] - M[k, k], 1e-12)) * 2; q[0] = (M[k, j] - M[j, k]) / s; q[1 + i] = 0.25 * s; q[1 + j] = (M[j, i] + M[i, j]) / s; q[1 + k] = (M[k, i] + M[i, k]) / s
    return q


def qmul(a, b): w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0); return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)


def bones(J, R):
    """Each bone as a turn and the point it carries: x -> turn @ (x - rest) + now."""
    return {b: (R[b], REST[a], J[a]) for b, (a, _) in BONES.items()}


def skin(P, W, J, R):
    """The skin follows the bones without the joints collapsing (dual quaternions)."""
    B = bones(J, R); q = np.stack([_quat(B[b][0]) for b in NAMES]); ref = q[0]; q = np.where((q @ ref)[:, None] < 0, -q, q); t = np.stack([B[b][2] - B[b][0] @ B[b][1] for b in NAMES]); d = 0.5 * qmul(np.c_[np.zeros(len(t)), t], q)
    for n in "LR":                                          # neighbours in a chain must agree on which way round
        for ch in (("chest", "clav" + n, "up" + n, "fore" + n, "turn" + n, "hand" + n), ("pelvis", "thigh" + n, "shin" + n, "foot" + n)):
            for a, b in zip(ch, ch[1:]):
                i, j = NAMES.index(a), NAMES.index(b)
                if q[i] @ q[j] < 0: q[j] *= -1; d[j] *= -1
    r, e = W @ q, W @ d; l = np.linalg.norm(r, axis=1, keepdims=True); r, e = r / l, e / l; c = r * [1, -1, -1, -1]; tr = 2 * qmul(e, c)[:, 1:]; u = r[:, 1:]; return P + 2 * np.cross(u, np.cross(u, P) + r[:, :1] * P) + tr


def glide(a, b, k):
    """Part way from one pose to another, turning each bone the short way; joints follow the bones."""
    (Ja, Ra), (Jb, Rb) = a, b; R = {}
    for n in NAMES: D = Rb[n] @ Ra[n].T; w = V(D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]); an = math.atan2(np.linalg.norm(w) / 2, (np.trace(D) - 1) / 2); R[n] = (about(w, an * k) if np.linalg.norm(w) > 1e-7 else np.eye(3)) @ Ra[n]
    J = dict(pelvis=Ja["pelvis"] * (1 - k) + Jb["pelvis"] * k); at = lambda p, c, r: J[p] + R[r] @ (REST[c] - REST[p]); J["waist"] = at("pelvis", "waist", "pelvis"); J["chest"] = at("waist", "chest", "mid"); J["neck"] = at("chest", "neck", "chest"); J["skull"] = at("neck", "skull", "neck")
    for n in "LR": J["clav" + n] = at("chest", "clav" + n, "chest"); J["shoulder" + n] = at("clav" + n, "shoulder" + n, "clav" + n); J["elbow" + n] = at("shoulder" + n, "elbow" + n, "up" + n); J["mid" + n] = at("elbow" + n, "mid" + n, "fore" + n); J["wrist" + n] = at("elbow" + n, "wrist" + n, "fore" + n); J["hip" + n] = at("pelvis", "hip" + n, "pelvis"); J["knee" + n] = at("hip" + n, "knee" + n, "thigh" + n); J["ankle" + n] = at("knee" + n, "ankle" + n, "shin" + n)
    return J, R


def weights(): return np.load(WORK / "weights.npz")["W"].astype(float)


if __name__ == "__main__":
    import bpy
    P, F = base(); bpy.ops.wm.read_factory_settings(use_empty=True); d = bpy.data.meshes.new("b"); d.from_pydata(P.tolist(), [], [list(dict.fromkeys(f)) for f in F.tolist()]); o = bpy.data.objects.new("b", d); C = bpy.context; C.scene.collection.objects.link(o)
    a = bpy.data.objects.new("a", bpy.data.armatures.new("a")); C.scene.collection.objects.link(a); C.view_layer.objects.active = a; bpy.ops.object.mode_set(mode="EDIT")
    for b, (s, e) in BONES.items(): q = a.data.edit_bones.new(b); q.head, q.tail = REST[s], REST[e]
    bpy.ops.object.mode_set(mode="OBJECT"); a.select_set(True); o.select_set(True); C.view_layer.objects.active = a; print(bpy.ops.object.parent_set(type="ARMATURE_AUTO")); W = np.zeros((len(P), len(NAMES)))
    for v in d.vertices:
        for g in v.groups: W[v.index, NAMES.index(o.vertex_groups[g.group].name)] = g.weight
    print("no bone", (W.sum(1) < 1e-4).sum()); W[W.sum(1) < 1e-4, 0] = 1; W /= W.sum(1, keepdims=True)
    e = np.unique(np.sort(np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]), 1), axis=0); deg = np.bincount(e.ravel(), minlength=len(P))[:, None]
    for _ in range(6): s = np.zeros_like(W); np.add.at(s, e[:, 0], W[e[:, 1]]); np.add.at(s, e[:, 1], W[e[:, 0]]); W = 0.5 * W + 0.5 * s / deg
    np.savez(WORK / "weights.npz", W=W.astype(np.float32))
    for n in ("rest", *(("seat a", "seat b", "seat c") if LAP else ()), "stand", "look"):
        J, R = place(n); Q = skin(P, W, J, R); print(n, "eyes", eyes(J, R).round(3), "twist", [round(J.get("twist" + s, 0)) for s in "LR"], "miss", [round(float(np.linalg.norm(J["wrist" + s])), 3) for s in "LR"]); np.save(WORK / f"pose_{n.replace(' ', '_')}.npy", Q)
