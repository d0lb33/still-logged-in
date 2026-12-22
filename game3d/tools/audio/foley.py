"""Hands, coats, breath, feet and glass: the small sounds that sit under the voices.

    /opt/miniconda3/bin/python3 tools/audio/foley.py [names]     (a name can end in *)
    /opt/miniconda3/bin/python3 tools/audio/foley.py --book      only puts the entries of score, city and foley back

Files go to audio/foley. build.py rewrites Engine/sounds.json from its own list, so run this with --book after it.
Inside the car everything passes through `cabin`, the same few early echoes that voices.py gives Sam and Jules, so
that a sleeve and the man in it are in one place."""
import fcntl, fnmatch, json, multiprocessing as mp, sys
from pathlib import Path
import numpy as np
import lab as L
import steps
from lab import N, T, U, SR, TAU, db, hump, bp, lp, hp, norm, shape

READY = ("step_setts", "step_setts_wet", "step_puddle", "step_concrete", "phone_shift")
BOOK = L.GAME / "Engine/sounds.json"; MADE = Path(__file__).with_name("made.json"); LIFT = 4


def book(new):
    """Adds or replaces entries of ours, never anybody else's, one writer at a time."""
    with open(L.GAME / "build/score/made.lock", "w") as gate:
        fcntl.flock(gate, fcntl.LOCK_EX)
        kept = json.loads(MADE.read_text()) if MADE.exists() else {}
        for n, e in new.items(): kept.setdefault("zones" if "bed" in e else "sounds", {})[n] = e
        MADE.write_text(json.dumps(kept, indent=0, sort_keys=True, ensure_ascii=False) + "\n")
        b = json.loads(BOOK.read_text())
        for part in ("sounds", "zones"):
            for n, e in kept.get(part, {}).items():
                old = b[part].get(n)
                if old and part == "sounds" and "/" not in old["files"][0]: raise SystemExit(f"{n} is somebody else's sound")
                b[part][n] = e
        t = BOOK.with_suffix(".new"); t.write_text(json.dumps(b, indent=1, ensure_ascii=False) + "\n"); t.replace(BOOK)


# ---------------------------------------------------------------- the inside of the car
def cabin(x, near=1.0):
    """Glass close by, cloth everywhere, no tail. The same taps as `place` in voices.py."""
    y = np.pad(np.asarray(x, float), (0, N(0.03))); o = y.copy()
    for ms, g, cut in ((2.1, 0.20, 5200), (3.7, -0.15, 4200), (5.9, 0.12, 3200), (9.3, -0.08, 2400), (14.5, 0.05, 1700)): d = int(ms * SR / 1000); o[d:] += near * g * L.low(y, cut, 1)[:-d]
    return o


def fold_(sec, points, dark=1.0, wet=0.0):
    x = L.unit(L.cloth(sec, points, dark))
    if wet: x = x * (1 - 0.4 * wet) + wet * 0.55 * L.unit(L.squelch(sec, points, 1.5, 34))
    return x


def creak(sec, a, b, body, g=1.0, jitter=0.14):
    return g * L.unit(L.stick(sec, lambda t: a + (b - a) * t / sec, body, jitter, 0.45, lambda t: max(0, np.sin(np.pi * t / sec)) ** 1.3, 0.35))


def cloth_sam(k):
    """A soaked wool coat: heavy, slow, and it lets go of a little water."""
    s = U(0.55, 1.1); a = U(0.1, 0.25) * s; pts = [(0, 0), (a, 1), (s * 0.55, U(0.15, 0.4)), (s * U(0.65, 0.8), U(0.4, 0.8)), (s, 0)]
    return cabin(L.lay(s + 0.1, (0, fold_(s, pts, 0.72, 0.55), 1), (U(0.05, 0.2), fold_(s * 0.7, [(0, 0), (0.08, 1), (s * 0.7, 0)], 0.45), 0.5)))


def cloth_jules(k):
    """A dry cotton jacket. Quick, thin."""
    s = U(0.3, 0.7); return cabin(L.lay(s + 0.05, (0, fold_(s, [(0, 0), (U(0.03, 0.1), 1), (s * 0.5, U(0.2, 0.5)), (s, 0)], 1.35), 1), (U(0.02, 0.1), fold_(s * 0.6, [(0, 0), (0.05, 1), (s * 0.6, 0)], 2.2), 0.25)))


def seat_shift(k):
    """An old vinyl seat with a man's weight going from one side of it to the other."""
    s = U(1.0, 1.7); vinyl = L.loose_modes(260, 1500, 12, 0.028, 0.6); spring = L.bar(U(150, 210), 5, 0.35, 1500, 0.7, 0.06)
    x = L.lay(s, (0, fold_(s * 0.8, [(0, 0), (0.15, 1), (s * 0.4, 0.35), (s * 0.8, 0)], 0.6, 0.35), 0.55), (U(0.05, 0.2), creak(U(0.3, 0.6), U(40, 70), U(90, 150), vinyl), 0.42), (s * 0.5, creak(U(0.2, 0.45), U(110, 160), U(50, 80), vinyl), 0.26))
    L.put(x, L.unit(L.low(L.noise(0.25), 210, 2) * L.ease(0.25, (0, 0), (0.05, 1), (0.25, 0))), U(0.08, 0.25), 0.4)
    for _ in range(1 + k % 3): L.put(x, L.unit(L.strike(0.5, spring, 1.5, 0.3)), U(0.1, s * 0.6), 0.10 * U(0.4, 1))
    return cabin(x)


def wet_sleeve(k):
    """The heel of a wet hand down a wet sleeve, and what comes out of it."""
    s = U(0.6, 0.95); x = L.lay(s + 0.35, (0, L.unit(L.squelch(s, [(0, 0), (0.1, 0.7), (s * 0.6, 1), (s, 0)], 1.25, 70)), 0.8), (0, fold_(s, [(0, 0), (0.12, 1), (s, 0)], 0.8), 0.6))
    for _ in range(int(U(2, 6))): L.put(x, L.lay(0.08, (0, L.drop(0.6), 0.8), (0.002, L.bubble(U(500, 1300), 0.008, 0.2), 0.5)), U(s * 0.5, s + 0.2), U(0.08, 0.25))
    return cabin(x)


# Breath. Air through a narrowing: two bands that move apart as the mouth opens, no voice in it.
def air(sec, points, lo=(420, 900), hi=(1500, 2600), shake=0.0, nose=False):
    t = T(sec); n = len(t); e = L.ease(sec, *points); w = L.noise(sec); u = np.linspace(0, 1, n)
    a, b = L.S.moving(w[None], lambda q, s: np.exp(-0.5 * (np.log2(np.maximum(q, 1) / (lo[0] + (lo[1] - lo[0]) * s / sec)) / 0.55) ** 2))[0], L.S.moving(w[None], lambda q, s: np.exp(-0.5 * (np.log2(np.maximum(q, 1) / (hi[0] + (hi[1] - hi[0]) * s / sec)) / 0.42) ** 2))[0]
    y = (norm(a) + (0.5 if nose else 0.8) * norm(b) + 0.22 * norm(L.band(w, 3800, 8200, 1))) * e
    if shake: f = U(7.5, 10); y *= 1 - shake * (0.5 + 0.5 * np.sin(TAU * f * t + 3 * np.sin(2.1 * t))) * np.interp(u, [0, 0.3, 1], [0.3, 1, 0.8])
    return y * (1 + 0.12 * np.interp(u, np.linspace(0, 1, 9), L.rng.normal(0, 1, 9)))


BREATH = dict(sam=((330, 640), (1250, 2100)), jules=((430, 820), (1650, 2700)))
def breath(who, kind):
    lo, hi = BREATH[who]
    def make(k):
        if kind == "in": s = U(0.7, 1.2); return cabin(air(s, [(0, 0), (s * 0.7, 1), (s * 0.93, 0.5), (s, 0)], lo, hi))
        if kind == "out": s = U(1.1, 1.9); return cabin(air(s, [(0, 0), (0.09, 1), (s * 0.45, 0.45), (s, 0)], lo[::-1], hi[::-1]))
        if kind == "nose": s = U(0.9, 1.5); return cabin(air(s, [(0, 0), (0.18, 1), (s * 0.5, 0.5), (s, 0)], (lo[0] * 1.7, lo[1] * 1.5), (hi[0] * 1.5, hi[1] * 1.5), nose=True))
        if kind == "shaky": s = U(1.6, 2.4); return cabin(L.lay(s + 0.7, (0, air(0.62, [(0, 0), (0.42, 1), (0.62, 0)], lo, hi, 0.5), 0.75), (0.68, air(s, [(0, 0), (0.12, 1), (s * 0.5, 0.5), (s, 0)], lo[::-1], hi[::-1], 0.62), 1)))
        s = 0.42; return cabin(L.lay(s, (0, air(0.34, [(0, 0), (0.12, 1), (0.28, 0.7), (0.34, 0)], (900, 1500), (2600, 4200), nose=True), 1), (0.05, L.unit(L.squelch(0.25, [(0, 0), (0.1, 1), (0.25, 0)], 0.6, 22)), 0.16)))     # a sniff
    return make


def swallow(k): return cabin(L.lay(0.5, (0, L.unit(L.strike(0.12, [(U(260, 340), 0.03, 1), (U(700, 900), 0.015, 0.4)], 5, 0.4)), 0.8), (0.11, L.unit(L.squelch(0.16, [(0, 0), (0.04, 1), (0.16, 0)], 1.6, 16)), 0.5), (0.24, L.unit(L.strike(0.1, [(U(190, 240), 0.03, 1), (560, 0.015, 0.4)], 5, 0.4)), 0.5)))


# Small things
def hinge(f): return L.unit(L.strike(0.12, L.loose_modes(f, f * 2.6, 6, 0.012, 0.2), 0.15, 0.4))


def glasses(kind):
    def make(k):
        frame = lambda g=1: L.unit(L.strike(0.14, L.loose_modes(900, 5200, 9, 0.014, 0.3), 0.2, 0.5)) * g
        if kind == "off": return cabin(L.lay(1.1, (0, fold_(0.45, [(0, 0), (0.2, 1), (0.45, 0)], 0.8, 0.4), 0.5), (0.22, L.unit(L.scrape(0.10, 1200, 6000, [(0, 0), (0.04, 1), (0.10, 0)], 400)), 0.14), (0.32, frame(), 0.35), (U(0.55, 0.62), hinge(1500), 0.65), (U(0.74, 0.82), hinge(1700), 0.55), (0.78, frame(), 0.2)))
        if kind == "on": return cabin(L.lay(0.9, (0, hinge(1600), 0.5), (0.14, hinge(1500), 0.45), (0.3, fold_(0.4, [(0, 0), (0.18, 1), (0.4, 0)], 0.8, 0.4), 0.45), (0.5, L.unit(L.scrape(0.12, 1100, 5200, [(0, 0), (0.05, 1), (0.12, 0)], 400)), 0.16), (0.6, frame(), 0.22)))
        s = 1.9; x = np.zeros(N(s)); at = 0.05      # wiped on a shirt tail that is no drier than they are
        while at < s - 0.35:
            d = U(0.16, 0.26); L.put(x, L.unit(L.cloth(d, [(0, 0), (d * 0.5, 1), (d, 0)], 1.5)), at, U(0.45, 0.8))
            if U(0, 1) < 0.35: L.put(x, creak(d * 0.7, U(620, 800), U(850, 1150), L.loose_modes(1300, 4200, 8, 0.012, 0.3), 1, 0.05), at + 0.03, 0.10)
            at += d * U(0.85, 1.1)
        L.put(x, frame(), s - 0.3, 0.25); return cabin(x)
    return make


def phone_shift(k):
    """Glass and aluminium turned over in a hand."""
    s = 0.6; return L.lay(s, (0, L.unit(L.scrape(U(0.1, 0.25), 700, 4800, [(0, 0), (0.05, 1), (0.1, 0)], 600)), 0.35), (U(0.03, 0.1), L.click(0.05, 700, 3600, 9, 0.010, 0.5, 0.5), U(0.25, 0.5)), (0.04, fold_(0.4, [(0, 0), (0.08, 1), (0.4, 0)], 1.2), 0.35), (U(0.18, 0.4), L.click(0.05, 900, 4200, 7, 0.008, 0.4, 0.5), U(0.1, 0.3)))


def phone_thumb(k): return L.lay(0.16, (0, L.unit(L.strike(0.08, L.plate(U(700, 820), 0.5, 12, 0.012, 2600, 0.4), 2.4, 0.3)), 1), (0.004, L.unit(L.low(L.noise(0.03), 1500) * np.exp(-T(0.03) * 160)), 0.3), (0.05, L.unit(L.scrape(0.09, 1500, 7000, [(0, 0), (0.02, 1), (0.09, 0)], 300)), 0.06 if k % 2 else 0.02))
def phone_lap(k): return cabin(L.lay(0.45, (0, L.unit(L.low(L.noise(0.12), 420) * np.exp(-T(0.12) * 48)), 1), (0.0, fold_(0.3, [(0, 0), (0.015, 1), (0.3, 0)], 0.7), 0.5), (0.01, L.click(0.04, 600, 2400, 6, 0.010, 0.8, 0.4), 0.25)))
def hand_wheel(k):
    """Ten to two, and then not: a palm sliding on stitched leather."""
    s = U(0.35, 0.7); return cabin(L.lay(s + 0.1, (0, L.unit(L.scrape(s, 350, 2900, [(0, 0), (0.06, 1), (s * 0.7, 0.5), (s, 0)], 700)), 0.7), (U(0.05, 0.15), creak(s * 0.6, U(50, 80), U(90, 130), L.loose_modes(300, 1400, 9, 0.02, 0.5)), 0.22), (s, L.unit(L.low(L.noise(0.07), 700) * np.exp(-T(0.07) * 70)), 0.4)))
def hand_knee(k):
    s = U(0.7, 1.2); x = np.zeros(N(s + 0.1)); at = 0.0
    for q in range(2 + k % 2): d = U(0.25, 0.38); L.put(x, fold_(d, [(0, 0), (d * 0.4, 1), (d, 0)], 0.85, 0.35), at, U(0.6, 1)); at += d * 0.95
    return cabin(x)


def key_pocket(k):
    """One key on a ring with a paper tag, found by feel."""
    bank = [L.unit(L.strike(0.4, L.bar(U(1700, 3600), 5, 0.16, 9000, 0.1), U(0.1, 0.2), 0.5)) for _ in range(6)]; x = L.lay(1.1, (0, fold_(0.7, [(0, 0), (0.15, 1), (0.4, 0.5), (0.7, 0)], 1.2), 0.7))
    for _ in range(5 + k): L.put(x, bank[L.rng.integers(0, 6)], 0.2 + 0.6 * L.rng.beta(1.4, 1.6), U(0.08, 0.5))
    return x


def key_miss(k):
    """The key on the plate, twice, before the hole."""
    tick = lambda: L.unit(L.strike(0.2, L.bar(U(1200, 2100), 5, 0.07, 6000, 0.2), 0.25, 0.5)); x = L.lay(1.0, (0.02, tick(), 0.6), (0.03, L.unit(L.scrape(0.16, 1500, 7000, [(0, 0), (0.05, 1), (0.16, 0)], 900)), 0.2), (U(0.25, 0.35), tick(), 0.5), (0.45, L.unit(L.scrape(0.22, 1300, 6500, [(0, 0), (0.1, 1), (0.22, 0)], 1200)), 0.4))
    for q in range(5): L.put(x, L.click(0.04, 1900, 6000, 6, 0.007), 0.47 + q * 0.037 + U(0, 0.006), U(0.3, 0.6))      # five pins
    return x


def door_shoulder(k):
    """Lift, and push. Swollen wood in a painted frame."""
    wood = L.plate(U(92, 104), 0.45, 34, 0.09, 420, 0.7); s = 0.95; pane = L.plate(520, 0.7, 16, 0.10, 2400, 0.25)
    return L.lay(s, (0, fold_(0.3, [(0, 0), (0.1, 1), (0.3, 0)], 0.9), 0.35), (0.10, L.unit(L.strike(0.5, wood, 7, 0.4)), 1), (0.12, L.unit(L.strike(0.4, pane, 1.2, 0.4)), 0.16), (0.16, creak(0.42, U(26, 40), U(55, 85), L.plate(210, 0.35, 20, 0.05, 900, 0.4)), 0.42), (0.56 + 0.03 * k, L.unit(L.strike(0.3, wood, 3, 0.4)), 0.5 if k % 2 else 0.2))


def door_palm(k): return L.lay(0.5, (0, L.unit(L.strike(0.35, L.plate(U(118, 150), 0.45, 26, 0.06, 420, 0.7), 5, 0.3)), 1), (0.02, L.unit(L.scrape(0.2, 400, 2600, [(0, 0), (0.05, 1), (0.2, 0)], 500)), 0.16))


# The other door, the window, the blades, the roof
def pass_open(k):
    import saloon as C
    s = 1.35; return C.open_air(L.lay(s, (0, L.unit(L.strike(0.15, L.loose_modes(620, 3400, 10, 0.02, 0.5), 0.6, 0.4)), 0.4), (0.07, L.unit(L.latch(1.4)), 0.7), (0.12, L.unit(L.band(L.noise(0.2), 260, 2000, 1) * L.ease(0.2, (0, 0), (0.04, 1), (0.2, 0))), 0.3), (0.28, creak(0.7, U(70, 90), U(130, 170), L.loose_modes(380, 1900, 9, 0.05, 0.6)), 0.2), (1.02, L.unit(L.strike(0.3, [(U(82, 98), 0.07, 1), (310, 0.04, 0.6), (760, 0.03, 0.4)], 2.4, 0.4)), 0.4)), 0.15, 0.3)


def pass_close(hard):
    def make(k):
        import saloon as C
        if hard: return C.door_close(k)
        s = 0.8; return C.open_air(C.heard(L.lay(s, (0, L.unit(L.latch(1.5)), 0.7), (0.012, C.body_hit(0.4, 70, 7), 0.55), (0.02, L.unit(L.low(L.noise(0.12), 900) * np.exp(-T(0.12) * 50)), 0.3), (0.16, L.unit(L.latch(1.7)), 0.35))), 0.18, 0.35)      # pushed to, by somebody who is sorry
    return make


def window(up):
    """A tired motor, felt channels, and the glass seating at the top."""
    def make(k):
        s = 2.3; t = T(s); f = (182 if up else 214) * (1 - 0.10 * np.exp(-t * 14)) * (1 + 0.012 * np.interp(t, np.linspace(0, s, 14), L.rng.normal(0, 1, 14))) * (1 - (0.22 if up else 0) * np.clip((t - 1.9) / 0.25, 0, 1)); p = TAU * np.cumsum(f) / SR; e = L.ease(s, (0, 0), (0.03, 1), (2.06, 1), (2.12, 0), (s, 0))
        motor = sum(g * np.sin(q * p + q) for q, g in ((1, 1), (2, 0.55), (3, 0.6), (4, 0.3), (6, 0.35), (9, 0.2), (14, 0.10))) * (1 + 0.1 * np.sin(p / 7)); felt_ = L.band(L.noise(s), 500, 3800, 1) * (0.6 + 0.4 * np.interp(t, np.linspace(0, s, 40), L.rng.uniform(0, 1, 40)))
        rub = L.stick(s, lambda u: 210 + 40 * np.sin(3 * u), L.loose_modes(700, 2600, 9, 0.012, 0.4), 0.2, 0.5, lambda u: max(0, np.sin(np.pi * min(1, u / 2.1))) ** 3 * 0.7, 0.4)
        return cabin(L.lay(s, (0, L.unit(motor) * e, 0.30), (0, L.unit(felt_ * e), 0.30), (0, L.unit(rub), 0.10), (0.0, L.click(0.05, 700, 3200, 8, 0.01), 0.35), (2.08, L.unit(L.strike(0.18, [(U(120, 150), 0.05, 1), (420, 0.03, 0.5)], 3, 0.3)), 0.8 if up else 0.4), (2.14, L.click(0.05, 700, 3000, 8, 0.01), 0.25)))
    return make


def outside_loop(k):
    """The other side of the glass: rain on the road an arm's length away, and on the sill. Bring it up as the window goes down."""
    import beds as B
    s = 13; near = L.scatter(s, 900, B.bank(lambda: L.drop(U(0.7, 1.2)), 96), lambda: U(0.08, 1) ** 2.8, ch=1); sill = L.scatter(s, 26, B.bank(lambda: L.unit(L.strike(0.06, L.plate(330, 0.7, 14, 0.035, 1200, 0.3), U(0.3, 1), 0.5)), 40), lambda: U(0.1, 1) ** 2, ch=1); wash = L.ring_noise(s, lambda f: bp(240, 7600, 1)(f) / (f / 1000) ** 0.45, 1)[0] * L.drift(s, 1.2, 0.8, 1.05)
    return norm(near[0]) * 0.7 + 0.28 * norm(sill[0]) + 0.75 * norm(wash)


SWEEP = 0.58        # one stroke of Roam.wipe at its ordinary pace; play it at 0.58 / the stroke's real length


def blade(kind, back):
    """One stroke, in step with the blade on screen: the noise of rubber follows its speed, the lip folds over where it turns."""
    def make(k):
        s = SWEEP + 0.16; t = T(s); go = lambda u: np.sin(np.pi * np.clip(u / SWEEP, 0, 1)); v = go(t); dry = kind == "dry"
        p = TAU * np.cumsum(132 - 20 * v + 7 * back) / SR; motor = sum(g * np.sin(q * p + q) for q, g in ((1, 0.7), (2, 0.7), (3, 0.6), (5, 0.3), (8, 0.22), (13, 0.12))) * (0.55 + 0.45 * v) * L.ease(s, (0, 0), (0.02, 1), (SWEEP, 1), (s, 0))
        # Water pushed ahead of the blade: a hiss that opens with speed and thickens toward the end of the stroke.
        sheet = L.S.moving(L.noise(s)[None], lambda q, u: 1 / (1 + (900 / np.maximum(q, 1)) ** 2) / (1 + (q / (1500 + 5200 * go(u))) ** 2))[0] * v ** 1.3 * (0.5 + 0.5 * np.clip(t / SWEEP, 0, 1)) * (0.7 + 0.3 * np.interp(t, np.linspace(0, s, 26), L.rng.uniform(0, 1, 26)))
        # Rubber letting go and catching: hundreds of times a second at speed, a stutter near the ends. It is worse on the way back.
        rub = L.stick(s, lambda u: 60 + (420 if dry else 260) * float(go(u)) + U(-14, 14), L.loose_modes(420, 2300, 13, 0.016, 0.5) + L.plate(310, 0.7, 14, 0.03, 1500, 0.4), 0.16, 0.4, lambda u: float(go(u)) ** (0.8 if dry else 1.6) * (1.25 if back else 0.8), 0.5)
        flip = L.lay(0.16, (0, L.unit(L.strike(0.15, [(U(125, 150), 0.045, 1), (U(380, 430), 0.03, 0.6), (980, 0.015, 0.3)], 2, 0.3)), 1), (0.012, L.unit(L.band(L.noise(0.05), 600, 3200, 1) * np.exp(-T(0.05) * 90)), 0.5))
        x = L.lay(s, (0, L.unit(motor), 0.055), (0, L.unit(sheet), 0.22 if dry else 0.5), (0, L.unit(rub), 0.42 if dry else 0.16), (SWEEP - 0.012, flip, 0.36 if back else 0.42))
        if dry and back: L.put(x, creak(0.26, 700, 1050, L.loose_modes(1500, 3900, 7, 0.010, 0.2), 0.10, 0.04), 0.13)
        return cabin(x, 0.7)
    return make


def blade_start(k): return cabin(L.lay(0.6, (0, L.click(0.05, 600, 2800, 9, 0.012, 0.5, 0.4), 0.8), (0.05, L.unit(L.strike(0.2, L.loose_modes(300, 1600, 8, 0.03, 0.5), 1.4, 0.4)), 0.35), (0.09, creak(0.4, 45, 210, L.loose_modes(420, 2000, 9, 0.02, 0.5)), 0.4)))


def roof_run(k):
    """Water that has been sitting on the roof finds the gutter, runs the length of the door and lets go."""
    s = U(1.6, 2.6); t = T(s); e = L.ease(s, (0, 0), (0.25, 0.8), (s * 0.5, 1), (s, 0)); run = shape(L.band(L.noise(s), 380, 4200, 1), lambda f: 1 + 1.6 * hump(620, 0.25)(f)) * e * (0.6 + 0.4 * np.interp(t, np.linspace(0, s, int(s * 22)), L.rng.uniform(0, 1, int(s * 22)))); x = L.lay(s + 0.3, (0, L.unit(run), 0.4))
    for _ in range(int(46 * s)): at = s * L.rng.beta(1.6, 1.5); L.put(x, L.bubble(U(500, 2300), U(0.003, 0.012), U(0.05, 0.3)), at, 0.16 * U(0.1, 1) ** 1.6)
    for _ in range(9): L.put(x, L.unit(L.strike(0.08, L.plate(U(150, 260), 0.7, 14, 0.04, 900, 0.4), U(0.5, 1.3), 0.4)), s * L.rng.beta(2.4, 1.3), 0.2 * U(0.2, 1))
    return cabin(L.low(x, 5200, 1))


def roof_slide(k):
    """Braking: the whole sheet of it comes forward over the edge of the roof and down the glass."""
    s = 1.3; x = L.lay(s, (0, L.unit(L.band(L.noise(0.5), 160, 1500, 1) * L.ease(0.5, (0, 0), (0.3, 1), (0.5, 0))), 0.45), (0.3, L.unit(L.band(L.noise(0.9), 420, 5200, 1) * L.ease(0.9, (0, 0), (0.06, 1), (0.3, 0.4), (0.9, 0))), 0.8), (0.33, L.unit(L.squelch(0.8, [(0, 0), (0.05, 1), (0.8, 0)], 1.4, 120)), 0.6)); return cabin(L.low(x, 6000, 1))


def belt(on):
    def make(k):
        reel = L.unit(L.scrape(0.55, 500, 3600, [(0, 0), (0.1, 1), (0.45, 0.8), (0.55, 0)], 1500)); snap = L.lay(0.2, (0, L.unit(L.latch(0.9)), 1), (0.018, L.click(0.05, 900, 4200, 8, 0.012), 0.5))
        return cabin(L.lay(1.3, (0, reel, 0.35), (0.72 + 0.05 * k, L.unit(L.scrape(0.08, 1200, 5000, [(0, 0), (0.05, 1), (0.08, 0)], 700)), 0.25), (0.86 + 0.05 * k, snap, 1)) if on else L.lay(1.1, (0, snap, 0.9), (0.1, reel[::-1], 0.35), (0.66, L.unit(L.strike(0.15, L.plate(330, 0.6, 14, 0.03, 1500, 0.3), 0.8, 0.4)), 0.4)))
    return make


# ---------------------------------------------------------------- feet
def ground(kind):
    """More floors, in the form steps.floor uses."""
    if kind in ("asphalt", "pavement", "terrazzo", "carpet", "boards", "metal", "tile"): return steps.floor(kind)
    return dict(grass=(L.plate(60, 0.8, 7, 0.05, 110, 1.2), 9, 0.7, 0.0, (700, 5200), 0.5), gravel=(L.plate(82, 0.8, 8, 0.04, 160, 1.0), 4, 0.45, 0.25, (900, 7600), 0.7), setts=(L.plate(134, 0.8, 16, 0.05, 420, 0.7), 1.5, 0.5, 0.75, (1300, 7400), 0.35), concrete=(L.plate(150, 0.7, 18, 0.06, 560, 0.6), 1.6, 0.45, 0.7, (1500, 8000), 0.28), mud=(L.plate(56, 0.8, 7, 0.06, 100, 1.2), 11, 0.8, 0.0, (300, 2000), 0.2), sand=(L.plate(58, 0.8, 6, 0.045, 100, 1.2), 10, 0.55, 0.0, (1500, 8800), 0.75))[kind]


def tread(kind, wet, how="walk"):
    """Heel, roll, toe. No two alike: weight, pace, the angle of the foot, and what happened to be under it."""
    def make(k):
        modes, width, thud, clack, grit, gravel = ground(kind); run = how == "run"; gap = U(0.055, 0.085) if run else U(0.08, 0.15); x = np.zeros(N(0.7)); heel, toe = (U(0.5, 0.8), U(0.9, 1.2)) if run else (U(0.8, 1.15), U(0.35, 0.75)); turn = U(0.85, 1.18)
        for at, g, w in ((0.004, heel, width), (0.004 + gap, toe, width * U(1.3, 1.8))):
            L.put(x, L.unit(L.modal(L.tap(0.5, w, 0.35, 1.6), [(f * turn, q, a * U(0.6, 1.2)) for f, q, a in modes])), at, thud * g); L.put(x, L.unit(L.low(L.noise(0.09), U(260, 400), 2) * np.exp(-T(0.09) * U(48, 75))), at, 0.3 * g * thud)
            if clack: L.put(x, L.unit(L.strike(0.07, L.loose_modes(600 * turn, 5000, 18, 0.011, 0.35), w * 0.34, 0.5)), at, clack * g * U(0.55, 1.15))
        L.put(x, L.unit(L.scrape(gap + 0.12, *grit, [(0, 0.5), (0.012, 1), (gap * 0.6, U(0.2, 0.5)), (gap + 0.015, U(0.5, 0.9)), (gap + 0.12, 0)], 1500, 0.15)), 0.002, gravel * U(0.6, 1.2))
        if kind in ("gravel", "sand"):
            for _ in range(int(U(26, 60) * (1 if kind == "gravel" else 0.4))): L.put(x, L.click(0.03, 1100, 6200, 5, U(0.003, 0.009), 0.2, 0.7), 0.004 + (gap + 0.12) * L.rng.beta(1.2, 1.8), 0.4 * U(0.08, 1) ** 2)
        if kind == "grass":
            L.put(x, L.unit(L.cloth(0.3, [(0, 0), (0.02, 1), (gap, 0.4), (gap + 0.05, 0.8), (0.3, 0)], 1.6)), 0, 0.5)
        if kind == "mud" or (kind == "grass" and wet): L.put(x, L.unit(L.squelch(0.42, [(0, 0), (0.03, 0.9), (gap + 0.05, 0.6), (0.24, 1), (0.42, 0)], 1.9 if kind == "mud" else 1.5, 80)), 0.004, 0.9 if kind == "mud" else 0.35)
        if wet and kind not in ("mud",):
            if kind in ("asphalt", "pavement", "setts", "concrete", "gravel"):
                L.put(x, L.unit(L.band(L.noise(0.16), 700, 7200, 1) * L.ease(0.16, (0, 0), (0.007, 1), (0.03, 0.4), (0.16, 0))), 0.006, U(0.2, 0.45))
                for _ in range(int(U(8, 26))): at = 0.02 + 0.3 * L.rng.beta(1.3, 3.2); L.put(x, L.drop(U(0.7, 1.2)), at, U(0.03, 0.18) * (1.3 - at * 2))
            L.put(x, L.unit(L.squelch(0.13, [(0, 0), (0.08, 1), (0.13, 0)], 0.8, 40)), gap + U(0.15, 0.22), U(0.06, 0.16))
        if not wet and kind in ("asphalt", "pavement", "setts", "concrete") and U(0, 1) < 0.4: L.put(x, L.click(0.03, 1500, 6500, 5, 0.004, 0.2, 0.8), U(0.03, 0.2), U(0.1, 0.25))      # a grain of something
        return x
    return make


def puddle(k):
    """Over the welt: a clap, a crown, and the shoe coming out full."""
    x = tread("pavement", False)(k) * 0.35; x = np.pad(x, (0, N(0.45))); L.put(x, L.unit(L.band(L.noise(0.3), 260, 5200, 1) * L.ease(0.3, (0, 0), (0.012, 1), (0.08, 0.35), (0.3, 0))), 0.0, 0.9); L.put(x, L.unit(L.squelch(0.5, [(0, 0), (0.05, 0.6), (0.25, 1), (0.5, 0)], 1.7, 90)), 0.05, 0.5)
    for _ in range(40): at = 0.05 + 0.75 * L.rng.beta(1.3, 2.2); L.put(x, L.drop(U(0.6, 1.1)) if U(0, 1) < 0.6 else L.bubble(U(400, 1700), U(0.004, 0.014), 0.3), at, 0.22 * U(0.1, 1) ** 1.5 * (1 - at))
    return x


def scuff(kind, wet):
    """Turning on the spot, or stopping."""
    def make(k):
        modes, width, thud, clack, grit, gravel = ground(kind); s = U(0.2, 0.42); x = L.lay(s + 0.25, (0, L.unit(L.scrape(s, *grit, [(0, 0), (s * 0.3, 1), (s * 0.7, U(0.3, 0.8)), (s, 0)], 1300, 0.2)), 0.8), (s * 0.85, L.unit(L.strike(0.2, modes, width * 1.4, 0.4)), 0.4 * thud))
        if wet: L.put(x, L.unit(L.squelch(s, [(0, 0), (s * 0.4, 1), (s, 0)], 1.0, 40)), 0.01, 0.4)
        if wet and kind in ("terrazzo", "tile") and k % 2: f = U(760, 1150); L.put(x, steps.rubber(U(0.06, 0.12), f, f * U(1.1, 1.3)), s * 0.4, 0.16)
        return x
    return make


F = lambda make, about, takes=4, gain=-14, level=-20, near=1.2, caption=None, group="foley", loop=False: dict(make=make, about=about, takes=takes, gain=gain, level=level, near=near, caption=caption, group=group, loop=loop)
SHOTS = {
    "cloth_sam": F(cloth_sam, "Sam moves: a soaked wool coat, in the car", 7, -18), "cloth_jules": F(cloth_jules, "Jules moves: a cotton jacket, in the car", 7, -20), "seat_shift": F(seat_shift, "Weight moving on the passenger seat", 6, -17),
    "wet_sleeve": F(wet_sleeve, "A wet sleeve wiped or wrung", 4, -17), "hand_wheel": F(hand_wheel, "Jules's hands on the wheel", 5, -20), "hand_knee": F(hand_knee, "Sam's hands on his wet knees", 4, -19),
    "breath_sam_in": F(breath("sam", "in"), "Sam breathes in, before a line", 5, -22), "breath_sam_out": F(breath("sam", "out"), "Sam breathes out", 5, -21), "breath_sam_nose": F(breath("sam", "nose"), "Sam, through his nose", 4, -24), "breath_sam_shaky": F(breath("sam", "shaky"), "Sam, not quite holding it", 4, -19), "breath_sam_sniff": F(breath("sam", "sniff"), "Sam sniffs", 3, -21),
    "breath_jules_in": F(breath("jules", "in"), "Jules breathes in", 5, -23), "breath_jules_out": F(breath("jules", "out"), "Jules breathes out", 5, -22), "breath_jules_shaky": F(breath("jules", "shaky"), "Jules, on the stairs", 4, -20), "swallow": F(swallow, "Somebody swallows", 3, -24),
    "glasses_off": F(glasses("off"), "Glasses taken off and folded", 3, -17), "glasses_on": F(glasses("on"), "Glasses put back on", 3, -18), "glasses_wipe": F(glasses("wipe"), "Glasses wiped on a wet shirt", 3, -19),
    "phone_shift": F(phone_shift, "A phone turned over in the hand", 6, -17), "phone_thumb": F(phone_thumb, "A thumb on glass", 6, -21), "phone_lap": F(phone_lap, "A phone put down in a lap", 3, -16),
    "key_pocket": F(key_pocket, "One key on a ring, found by feel", 4, -14), "key_miss": F(key_miss, "A key on the plate, then in", 3, -13), "door_shoulder": F(door_shoulder, "Lift and push: a shoulder to swollen wood", 4, -9, -18), "door_palm": F(door_palm, "A palm on a wooden door", 4, -13),
    "pass_door_open": F(pass_open, "The passenger door opens", 2, -9, -18, 1.5), "pass_door_close": F(pass_close(True), "The passenger door shuts", 2, -7, -18, 2, "[The passenger door shuts.]"), "pass_door_soft": F(pass_close(False), "The passenger door is pushed to, gently", 2, -11, -18, 1.5),
    "window_down": F(window(False), "The window motor, down, 2.1 s", 1, -14), "window_up": F(window(True), "The window motor, up, 2.1 s, and the glass seating", 1, -14), "belt_on": F(belt(True), "A seat belt", 2, -14), "belt_off": F(belt(False), "A seat belt let go", 2, -14),
    "car_wipe_out": F(blade("wet", False), "The blades go up: one stroke on wet glass, 0.58 s", 5, -8), "car_wipe_back": F(blade("wet", True), "The blades come back, 0.58 s", 5, -8), "car_wipe_dry_out": F(blade("dry", False), "The same, on glass that is nearly dry", 3, -9), "car_wipe_dry_back": F(blade("dry", True), "The same, coming back, with a squeak", 3, -9), "car_wipe_start": F(blade_start, "The stalk, and the blades unsticking", 2, -15),
    "roof_run": F(roof_run, "Water runs off the roof", 5, -19), "roof_slide": F(roof_slide, "Braking: the water on the roof comes down the windscreen", 3, -14),
    "car_outside": F(outside_loop, "What an open window lets in: 13 s loop", 1, -12, loop=True, caption="[Rain, close, through the open window.]"),
    "step_puddle": F(puddle, "A foot in a puddle", 8, -9, group="step"),
}
for f, g, about in (("asphalt_dry", -14, "Dry asphalt, under a bridge or an awning"), ("pavement_dry", -13, "Dry pavement"), ("setts_dry", -13, "Dry stone setts")): SHOTS["step_" + f] = F(tread(f[:-4], False), about, 8, g, group="step")
for f, g, about in (("setts", -11, "Wet stone setts"), ("concrete", -12, "Concrete steps"), ("gravel", -11, "Gravel"), ("grass", -14, "Grass"), ("mud", -13, "Mud"), ("sand", -14, "Wet sand")):
    SHOTS["step_" + f] = F(tread(f, f in ("setts",)), about, 8, g, group="step")
    if f not in ("setts", "mud", "sand"): SHOTS[f"step_{f}_wet"] = F(tread(f, True), about + ", soaked", 8, g, group="step")
SHOTS["step_setts_wet"] = F(tread("setts", True), "Wet stone setts, shoe full of rain", 8, -11, group="step")
for f in ("boards", "terrazzo", "carpet", "pavement", "metal"): SHOTS["scuff_" + f] = F(scuff(f, f in ("terrazzo", "pavement")), f"Turning or stopping on {f}", 4, -16, group="step")
for f in ("asphalt", "pavement"): SHOTS["run_" + f] = F(tread(f, True, "run"), f"Running on wet {f}", 8, -7, group="step")
SHOTS.update(__import__("touch").shots(F))      # the things in the rooms


def shots_make(job):
    """One take of one sound. Shared with city.py."""
    where, name, k, s = job; L.seed(f"{name}/{k}"); x = np.asarray(s["make"](k), float); path = L.AUDIO / where / (f"{name}_{k + 1}.caf" if s["takes"] > 1 else f"{name}.caf")
    if s["loop"]:
        x = shape(x[None], lambda f: hp(40)(f) * lp(15000, 3)(f))[0]; x *= db(s["level"] - L.level50(np.concatenate([x, x[:SR]]))); w = np.concatenate([x[-8192:], x, x[:8192]]); x = L.S.limit(np.stack([w, w]), -2.5)[0][8192:-8192]
    else: x = L.master_shot(x, s["level"], floor=45, fade=0.03)
    L.write(path, x); return where, name, k, len(x) / SR


def job(a): return shots_make((a[0], a[1], a[2], (SHOTS if a[0] == "foley" else __import__("city").SHOTS)[a[1]]))


def entries(where, done, shots):
    out = {}
    for name in {d[1] for d in done}:
        s = shots[name]; files = [f"{where}/{name}_{k + 1}.caf" for k in range(s["takes"])] if s["takes"] > 1 else [f"{where}/{name}.caf"]
        e = dict(file=files[0], files=files, kind=s["group"], gain=s["gain"] + LIFT, loop=s["loop"], stream=False, near=s["near"], about=s["about"], seconds=round(max(d[3] for d in done if d[1] == name), 3))
        if not s["loop"] and name not in READY: e["seconds"] = max(1.25, e["seconds"])      # SoundStage reads everything under 1.2 s when it starts; most of these can wait until a scene asks for them
        if s["caption"]: e["caption"] = s["caption"]
        out[name] = e
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(L.GAME / "city/sound")); (L.AUDIO / "foley").mkdir(exist_ok=True)
    if "--book" in sys.argv: book({}); print("entries put back"); sys.exit()
    import foley as me
    want = [n for n in me.SHOTS if any(fnmatch.fnmatch(n, a) for a in sys.argv[1:] or ["*"])]
    with mp.Pool(20) as pool: done = pool.map(me.job, [("foley", n, k) for n in want for k in range(me.SHOTS[n]["takes"])], 1)
    me.book(me.entries("foley", done, me.SHOTS)); print(len(done), "files,", round(sum(f.stat().st_size for f in (L.AUDIO / "foley").iterdir()) / 1e6, 1), "MB")
