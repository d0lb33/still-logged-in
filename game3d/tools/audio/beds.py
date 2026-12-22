"""Rooms, weather and dread. Every one of these is a ring: the end runs into the start."""
import numpy as np

import doors
import lab as L
import props
from lab import N, U, T, hump, bp, lp, hp, norm, shape


def two(x, pan=0.0):
    return L.S.stereo(np.asarray(x).reshape(-1) if np.ndim(x) == 2 and np.shape(x)[0] == 1 else x, pan)


class Room:
    """A looped mix. Levels are relative; the master sets how loud the whole is."""

    def __init__(self, sec):
        self.sec = sec
        self.m = L.S.Mix(sec, True)

    def bed(self, x, level, pan=0.0, wet=0.0, to="cinema"):
        """Continuous sound, by its RMS in dB."""
        x = x * (L.db(level) / (x.std() + 1e-12))
        self.m.add(two(x, pan), 0, 1, 0, wet, to)

    def one(self, x, at, level, pan=0.0, wet=0.0, to="cinema", dry=1.0):
        """A single event, by its loudest 50 ms in dB."""
        self.m.add(x * L.db(level - L.level50(x)), at, 1, pan, wet, to, dry)

    def render(self):
        return self.m.render()


def air(sec, centre, octaves=1.2, tilt=0.0, ch=2):
    """Room tone: decorrelated, slowly breathing."""
    x = L.ring_noise(sec, lambda f: hump(centre, octaves, tilt)(f) + 0.012 * (centre / f) ** 1.3 * (f > centre), ch)
    return x * L.drift(sec, 0.22, 0.72, 1.0)


def bank(make, count=64):
    return [make() for _ in range(count)]


def soft():
    return U(0.12, 1) ** 2.2


def wide():
    return U(-0.95, 0.95)


# Rain, by what it falls on
def on_ground(sec, rate=2600, bright=1.0, wash=0.5):
    """Open rain. Near drops you could count, over a hiss made of all the others."""
    near = L.scatter(sec, rate, bank(lambda: L.drop(bright), 96), lambda: U(0.1, 1) ** 3.2, wide)
    plips = L.scatter(sec, rate * 0.02, bank(lambda: L.bubble(U(700, 3400), U(0.003, 0.009), U(0.1, 0.35)), 48), lambda: U(0.2, 1) ** 2, wide)
    far = L.ring_noise(sec, lambda f: bp(260, 5200 * bright, 1)(f) / (f / 1000) ** 0.32)
    far = far * L.drift(sec, 1.2, 0.8, 1.05)
    return norm(near) * (1 - wash) + norm(plips) * 0.2 + norm(far) * wash


def on_glass(sec, rate=230):
    pane = L.plate(410, 0.75, 34, 0.045, 2200, 0.12)

    def hit():
        w = U(0.16, 0.7)
        x = L.strike(0.07, pane, w, 0.35)
        return L.unit(x) + 0.35 * L.unit(L.high(L.noise(0.07), 2500) * np.exp(-T(0.07) * 420))

    drops = L.scatter(sec, rate, bank(hit, 72), lambda: U(0.06, 1) ** 2.6, wide, L.drift(sec, 0.4, 0.45, 1.0))
    # Water finding its way down the outside.
    run = L.ring_noise(sec, lambda f: bp(1100, 6800, 2)(f) / (f / 1000) ** 0.5) * L.drift(sec, 7, 0.55, 1.1)
    return norm(drops) + 0.2 * norm(run)


def on_canvas(sec, rate=420, tight=1.0):
    """A drum skin, slack and soaked."""
    def hit():
        f = U(130, 330) * tight
        x = L.strike(0.12, [(f * q, 0.05 / q**0.6, U(0.4, 1) / q**0.7) for q in (1, 1.59, 2.14, 2.65, 3.6, 4.9)], U(0.6, 1.9), 0.7)
        return L.unit(x) + 0.3 * L.unit(L.band(L.noise(0.12), 900, 5200, 1) * np.exp(-T(0.12) * 190))

    return norm(L.scatter(sec, rate, bank(hit, 72), lambda: U(0.08, 1) ** 2.2, wide, L.drift(sec, 0.7, 0.35, 1.0)))


def on_tarp(sec, rate=520):
    def hit():
        n = 0.03
        x = L.band(L.noise(n), U(1200, 2600), U(5200, 9500), 1) * np.exp(-T(n) * U(180, 420))
        return L.unit(x) + 0.35 * L.unit(L.strike(n, [(U(420, 900), 0.02, 1)], 0.8, 0.5))

    return norm(L.scatter(sec, rate, bank(hit, 72), lambda: U(0.08, 1) ** 2.4, wide, L.drift(sec, 0.9, 0.3, 1.0)))


def gutter(sec, rate=95, size=1.0):
    """A downpipe letting go into the road: bubbles in every size, and the rush that carries them."""
    b = L.scatter(sec, rate, bank(lambda: L.bubble(np.exp(U(np.log(260), np.log(2300))) / size, U(0.006, 0.022), U(0.05, 0.4)), 90), lambda: U(0.1, 1) ** 1.7, lambda: U(-0.3, 0.3), L.drift(sec, 3, 0.35, 1.0))
    rush = L.ring_noise(sec, lambda f: bp(380 / size, 3200 / size, 1)(f)) * L.drift(sec, 9, 0.6, 1.1)
    return norm(b) + 0.42 * norm(rush)


def through_wall(x, edge, slope=2):
    return shape(x, lp(edge, slope))


def sea(sec):
    """A harbour a few streets down. Long, uneven swells with the top taken off."""
    x = L.ring_noise(sec, lambda f: bp(60, 420, 1)(f) / (f / 100) ** 0.6)
    e = np.zeros(N(sec))
    at = 0.0
    starts = np.cumsum(np.r_[0.5, L.rng.uniform(6.2, 10.5, 20)])
    for s in starts[starts < sec - 2]:
        long = U(7, 10)
        u = T(long) / long
        w = np.sin(np.pi * u**0.72) ** 2 * U(0.6, 1)
        i = np.arange(N(s), N(s) + len(w)) % len(e)
        e[i] += w
    return x * (0.25 + e)


def wind(sec, centre, count=5, slow=0.35, width=0.13):
    """Air through a gap. The pitch wanders because the loudest of several gaps keeps changing."""
    out = np.zeros((2, N(sec)))
    for k in range(count):
        f = centre * 2 ** (-0.75 + 1.5 * k / max(1, count - 1) + U(-0.08, 0.08))
        x = L.ring_noise(sec, hump(f, width))
        out += x * L.drift(sec, slow, -0.35, 1.0).clip(0) ** 1.6 * (centre / f) ** 0.4
    broad = L.ring_noise(sec, hump(centre * 0.8, 1.0)) * L.drift(sec, slow, 0.1, 1.0) ** 1.5
    return norm(out) + 0.55 * norm(broad)


# Machines
def hum(sec, f=120.0, count=14, roll=1.0, burr=0.2, wobble=0.12):
    """Transformer iron: harmonics that breathe separately, and a burr on the peaks."""
    x = np.zeros((2, N(sec)))
    f = round(f * sec) / sec
    for k in range(1, count + 1):
        a = U(0.5, 1) / k**roll * (1 if k % 2 else 0.8)
        p = L.TAU * f * k * T(sec) + U(0, 6)
        x[0] += a * np.sin(p) * L.drift(sec, 0.6, 1 - wobble, 1)
        x[1] += a * np.sin(p + U(-0.9, 0.9)) * L.drift(sec, 0.6, 1 - wobble, 1)
    teeth = np.maximum(0, np.sin(L.TAU * f * T(sec) + 0.4)) ** 18
    rough = shape(L.ring_noise(sec, np.ones_like) * teeth, bp(1300, 7500))
    return norm(x) + burr * norm(rough) * L.drift(sec, 2.5, 0.3, 1.0)


def fridge(sec):
    """An old compressor: a hum with a limp, a rattle in the back plate, liquid in the pipes."""
    t = T(sec)
    a = hum(sec, 118.4, 9, 1.25, 0.05)
    limp = 1 + 0.16 * np.sin(L.TAU * round(1.7 * sec) / sec * t)
    low_ = L.tone(sec, 59.2) + 0.4 * L.tone(sec, 29.6)
    plate = shape(L.ring_noise(sec, hump(860, 0.35)) * np.maximum(0, L.tone(sec, 59.2, 0)) ** 6, bp(400, 2600))
    drip = L.scatter(sec, 5, bank(lambda: L.bubble(U(300, 900), U(0.01, 0.03), 0.2), 30), soft, lambda: 0, L.drift(sec, 0.3, -1.6, 1).clip(0))
    return norm(a) * limp + 0.45 * norm(low_) + 0.16 * norm(plate) + 0.14 * norm(drip)


def clock(sec, body=1.0, count=None):
    """A kitchen quartz clock. The hand jumps, overshoots and shivers."""
    def tick(k):
        a = L.strike(0.12, [(q * body, 0.018 / (q / 1500) ** 0.4, g) for q, g in ((940, 0.6), (1720, 0.8), (2650, 1), (3890, 0.7), (5600, 0.35))], 0.25 if k else 0.32, 0.4)
        b = L.strike(0.12, [(q * body * 1.06, 0.012, g) for q, g in ((1310, 0.5), (2950, 0.8), (4700, 0.5))], 0.22, 0.4)
        return L.lay(0.14, (0, L.unit(a), 1), (0.012 + 0.002 * k, L.unit(b), 0.5), (0.031, L.unit(b), 0.16))
    out = np.zeros(N(sec))
    for s in range(int(sec)):
        L.put(out, tick(s % 2), s + 0.21 + U(-0.0012, 0.0012), U(0.85, 1) * (1 if s % 2 else 0.8))
    return out


def running(sec, close=1.0):
    """A projector at speed, for as long as you like. A whole number of frames fits the loop."""
    turn = 24 * T(sec)
    x = props.chatter(np.concatenate([turn, turn[: N(0.1)] + 24 * sec]), sec + 0.1)
    y = x[: N(sec)]
    y[: N(0.05)] = x[N(sec) : N(sec) + N(0.05)] * np.linspace(1, 0, N(0.05)) + y[: N(0.05)] * np.linspace(0, 1, N(0.05))
    return y


# The places
def kitchen():
    r = Room(40)
    s = r.sec
    r.bed(on_glass(s, 110), -24, 0.12, 0.10, "kitchen")
    r.bed(through_wall(on_ground(s, 900, 0.8, 0.75), 700, 1), -27)
    r.bed(fridge(s), -23, -0.55, 0.06, "kitchen")
    r.bed(air(s, 150, 0.7), -32)
    r.m.add(clock(s) * L.db(-1), 0, 1, 0.5, 0.5, "kitchen")
    r.one(props.settle(1), 27.3, -33, -0.3)
    return r.render()


def street():
    r = Room(48)
    s = r.sec
    r.bed(on_ground(s, 1500, 1.0, 0.3), -18)
    r.bed(gutter(s), -22, -0.6)
    r.bed(gutter(s, 40, 1.5), -31, 0.75, 0.2, "valley")
    r.bed(sea(s), -21)
    r.bed(wind(s, 260, 4, 0.2), -32)
    # The canopy over the doors, a few steps ahead.
    r.bed(on_canvas(s, 200, 1.5), -31, 0.2)
    return r.render()


def alley():
    r = Room(48)
    s = r.sec
    r.bed(on_canvas(s, 330), -20, 0.25, 0.10, "pool")
    r.bed(on_tarp(s, 430), -23, -0.45, 0.10, "pool")
    r.bed(through_wall(on_ground(s, 1700, 0.9, 0.6), 3800, 1), -22, 0, 0.12, "pool")
    r.bed(wind(s, 330, 5, 0.25, 0.1), -25, 0.1, 0.3, "pool")
    # Off the pole, into an empty bin. Not quite regular.
    at = 1.2
    while at < s - 0.6:
        tin = L.strike(0.9, L.plate(U(268, 276), 0.85, 18, 0.5, 1500, 0.45, 0.004), U(0.5, 0.9), 0.4)
        r.one(L.lay(1.0, (0, L.unit(tin), 0.8), (0.004, L.bubble(U(780, 1100), 0.014, 0.35), 0.5), (0.02, L.drop(), 0.3)), at, U(-16, -11), -0.7, 0.3, "pool")
        at += L.rng.choice([1.15, 1.45, 1.9, 2.6]) * U(0.94, 1.06)
    # Now and then the torn edge empties itself.
    for at, p in ((9.0, 0.35), (25.5, 0.2), (39.2, 0.45)):
        r.one(L.unit(L.squelch(0.9, [(0, 0), (0.05, 1), (0.25, 0.5), (0.9, 0)], 1.5, 130)), at, -22, p, 0.25, "pool")
    return r.render()


def lobby():
    r = Room(48)
    s = r.sec
    r.bed(through_wall(on_ground(s, 1500, 0.9, 0.6), 380, 1), -31, -0.1, 0.5, "cinema")
    r.bed(hum(s, 119.7, 18, 0.6, 0.35), -25, 0.35, 0.25, "kitchen")
    r.bed(air(s, 95, 0.8), -26)
    for at, k, p, lv in ((6.4, 0, 0.6, -30), (19.1, 1, -0.7, -34), (33.8, 2, 0.1, -29), (41.5, 1, 0.8, -37)):
        r.one(props.settle(k), at, lv, p, 0.5)
    r.one(L.low(doors.groan(0.9, 20, 12, 160), 1200), 34.3, -38, 0.15, 1.0)
    return r.render()


def offices():
    r = Room(36)
    s = r.sec
    r.bed(air(s, 120, 0.7), -29)
    r.bed(through_wall(on_ground(s, 900, 0.8, 0.8), 330, 1), -34, -0.5)
    r.bed(hum(s, 120, 8, 1.3, 0.1), -39, 0.2)
    r.m.add(clock(s, 0.72) * L.db(-9), 0, 1, -0.35, 0.22, "booth")
    r.one(props.settle(2), 13.6, -33, 0.6, 0.2, "booth")
    for i, at in enumerate((23.0, 23.55, 24.4)):   # a radiator
        r.one(L.unit(L.strike(0.5, L.bar(930, 5, 0.16, 3000), 0.4, 0.3)), at, -31 - 3 * i, 0.7, 0.3, "booth")
    return r.render()


def passage():
    r = Room(44)
    s = r.sec
    r.bed(air(s, 62, 0.6), -24)
    r.bed(air(s, 190, 0.45), -35)
    r.bed(wind(s, 175, 3, 0.15, 0.09), -34, -0.7)   # under the side door
    r.bed(through_wall(on_ground(s, 600, 0.7, 0.8), 380, 1), -38, -0.8)
    r.one(props.chain_stir(0), 29.2, -25, -0.65, 0.3)
    return r.render()


def house():
    r = Room(48)
    s = r.sec
    r.bed(air(s, 52, 0.7), -22)
    r.bed(air(s, 120, 0.5), -30, 0, 0.6, "hall")
    # Three thick panes and thirty metres between you and the gate.
    r.bed(shape(running(s), bp(380, 2600, 2)), -25, 0.05, 0.3, "hall")
    r.bed(shape(hum(s, 48, 8, 0.8, 0.0), lp(400)), -38, 0, 0.6, "hall")
    r.bed(through_wall(on_ground(s, 600, 0.7, 0.8), 260, 1), -39, 0, 0.5, "hall")
    r.one(L.low(props.curtain(0), 1400), 15.5, -32, 0.1, 0.4, "hall")
    r.one(props.settle(0), 31.0, -35, -0.8, 1.0, "hall")
    r.one(L.low(props.curtain(0), 1100), 38.0, -36, -0.25, 0.5, "hall")
    return r.render()


def stairs():
    r = Room(40)
    s = r.sec
    # The shaft picks out its own notes from whatever air is moving.
    for f, lv, p in ((58, -25, 0), (93, -29, 0.2), (131, -32, -0.3), (187, -37, 0.1)):
        r.bed(L.ring_noise(s, hump(f, 0.09)) * L.drift(s, 0.3, 0.4, 1), lv, p)
    r.bed(air(s, 200, 0.6), -36)
    r.bed(through_wall(on_ground(s, 700, 0.8, 0.7), 500, 1), -39, 0.5, 0.4, "pool")
    # Water running down inside the wall, then not.
    flow = np.interp(T(s), [0, 8, 10.5, 19, 21.5, s], [0, 0, 1, 0.9, 0, 0])
    pipe = shape(L.ring_noise(s, lambda f: 1 / f**0.4) * L.drift(s, 11, 0.5, 1.1), lambda f: sum(np.exp(-0.5 * (np.log2(f / c) / w) ** 2) * g for c, w, g in ((410, 0.1, 1), (760, 0.12, 0.8), (1240, 0.1, 0.7), (2150, 0.16, 0.4))))
    r.bed(pipe * flow, -33, 0.7, 0.35, "pool")
    for at, lv in ((22.6, -29), (24.1, -33), (26.4, -35), (30.9, -38)):
        r.one(L.unit(L.strike(0.6, L.bar(U(740, 900), 5, 0.2, 2600), 0.35, 0.3)), at, lv, 0.7, 0.4, "pool")
    return r.render()


def booth():
    r = Room(40)
    s = r.sec
    run = running(s)
    r.bed(run, -20, 0.2, 0.35, "booth")
    turn = L.TAU * T(s)
    fan = L.ring_noise(s, lambda f: bp(140, 1500, 1)(f) / (f / 300) ** 0.5) * (1 + 0.12 * np.sin(turn * 29) + 0.05 * np.sin(turn * 87))
    r.bed(fan, -23, -0.35)
    r.bed(hum(s, 116, 7, 0.9, 0.0), -31, -0.35)
    r.bed(hum(s, 120, 12, 0.8, 0.35), -34, 0.3)   # the lamp supply
    drive = sum(np.sin(turn * f + i) * g for i, (f, g) in enumerate(((48, 1), (96, 0.6), (168, 0.4), (288, 0.3), (408, 0.22))))
    r.bed(np.stack([drive, np.roll(drive, 60)]), -29, 0.15)
    # The take-up reel is a little out of true.
    reel = L.scatter(s, 14, bank(lambda: L.unit(L.scrape(0.05, 1200, 6000, [(0, 0), (0.02, 1), (0.05, 0)])), 20), soft, lambda: 0.6)
    r.bed(reel * np.maximum(0, np.sin(turn * 0.75)) ** 3, -37)
    r.bed(through_wall(on_ground(s, 600, 0.8, 0.8), 600, 1), -36, -0.8)
    return r.render()


def flap():
    """Wet canvas filling and emptying."""
    long = U(0.18, 0.4)
    body = L.low(L.noise(long), U(260, 520), 2) * L.ease(long, (0, 0), (long * 0.2, 1), (long, 0))
    snap = L.band(L.noise(0.06), 700, 3400, 1) * np.exp(-T(0.06) * 80)
    return L.lay(long + 0.08, (0, L.unit(body), 1), (long * U(0.15, 0.4), L.unit(snap), U(0.1, 0.4)))


def balcony():
    r = Room(48)
    s = r.sec
    r.bed(shape(on_ground(s, 1500, 1.0, 0.68), lambda f: hp(240, 1)(f) * lp(5200, 1)(f)), -20)
    r.bed(wind(s, 210, 5, 0.3, 0.2), -22)
    gust = L.drift(s, 0.35, 0, 1)
    r.bed(L.ring_noise(s, hump(95, 0.9)) * gust**1.5, -24)
    r.bed(sea(s), -26, 0.3)
    # Canvas, a storey and a half below, when the wind gets under it.
    r.bed(through_wall(L.scatter(s, 5.0, bank(flap, 24), lambda: U(0.3, 1), lambda: U(-0.35, 0.1), (gust - 0.35).clip(0) * 1.6), 1800, 1), -25, 0, 0.35, "pool")
    r.bed(through_wall(on_canvas(s, 260), 1500, 1), -28, -0.2, 0.3, "pool")
    for _ in range(26):   # the rail
        r.one(L.unit(L.strike(0.5, L.bar(U(690, 730), 5, 0.3, 3000, 0.3), 0.3, 0.4)), U(0, s), U(-46, -36), U(0.1, 0.6))
    return r.render()


# Dread. Nothing here has a tune, and nothing in it jumps.
def pressure():
    """The building leaning on you: low bands that lean against one another."""
    s = 48
    out = np.zeros((2, N(s)))
    for f, g in ((41, 1), (47.5, 0.9), (61, 0.7), (88, 0.6), (126, 0.55), (203, 0.42), (287, 0.3), (411, 0.16)):
        out += norm(L.ring_noise(s, hump(f, 0.045))) * L.drift(s, 0.16, 0.05, 1) ** 1.4 * g
    out += 0.07 * norm(L.ring_noise(s, hump(560, 0.6))) * L.drift(s, 0.2, 0, 1) ** 2
    return out


def bowed():
    """A steel plate, a long bow and no intention of finding a note."""
    s = 44
    out = np.zeros((2, N(s)))
    for f in (163, 219, 298, 377, 512, 683, 871, 1190, 1547, 2090):
        f *= U(0.98, 1.02)
        x = L.ring_noise(s, hump(f, 0.012 + 0.006 * U(0, 1)))
        grit = 1 + 0.55 * L.ring_noise(s, bp(8, 45), 1)[0]
        out += norm(x * np.clip(grit, 0, 3)) * L.drift(s, 0.2, -0.3, 1).clip(0) ** 1.5 * (300 / f) ** 0.55
    hair = shape(L.ring_noise(s, np.ones_like) * np.clip(L.ring_noise(s, bp(20, 140), 1)[0], 0, 4), bp(1400, 6200))
    return norm(out) + 0.075 * norm(hair) * L.drift(s, 0.25, 0, 1)


def nerve():
    """Hair-thin and unsteady, like a wire in wind. It trembles faster when it is louder."""
    s = 46
    t = T(s)
    out = np.zeros((2, N(s)))
    for f in (1730, 1871, 2240, 2398, 3120, 3307, 4480):
        x = norm(L.ring_noise(s, hump(f * U(0.99, 1.01), 0.009)))
        rate = round(U(5.2, 8.6) * s) / s
        shake = 0.62 + 0.38 * np.sin(L.TAU * rate * t + 1.4 * np.sin(L.TAU * round(0.21 * s) / s * t + U(0, 6)))
        out += x * shake * L.drift(s, 0.24, -0.45, 1).clip(0) ** 1.3 * (2000 / f) ** 0.8
    breath = L.ring_noise(s, hump(430, 0.9)) * L.drift(s, 0.3, -0.5, 1).clip(0) ** 1.5
    low_ = norm(L.ring_noise(s, hump(74, 0.05))) * L.drift(s, 0.2, 0.2, 1)
    return norm(out) + 0.1 * norm(breath) + 0.5 * low_


B = lambda make, lufs, about, caption=None, group="bed", kbps=128: dict(make=make, lufs=lufs, about=about, caption=caption, group=group, kbps=kbps)
LONG = {
    "bed_kitchen": B(kitchen, -30, "Rain on the sink window, an old fridge, a clock", "[Rain on the window. A clock.]"),
    "bed_street": B(street, -24, "Open rain, gutters, the harbour far off", "[Heavy rain.]"),
    "bed_alley": B(alley, -25, "Rain on torn canvas and tarp, a drip in a metal bin, wind in the gap", "[Rain on torn canvas. A drip in a metal bin.]"),
    "bed_lobby": B(lobby, -31, "Rain behind doors, the neon's transformer, a building settling", "[Neon hums. The rain is a long way back.]"),
    "bed_offices": B(offices, -32, "Close and dry, a wall clock, a radiator", "[A wall clock.]"),
    "bed_passage": B(passage, -37, "Low air, and a chain that stirs once", "[Almost nothing.]"),
    "bed_house": B(house, -33, "A huge dead room, the projector leaking through its ports, the curtain", "[A huge, dead room. A projector, somewhere behind you.]"),
    "bed_stairs": B(stairs, -34, "A narrow shaft, water in the pipes", "[Water in the pipes.]"),
    "bed_booth": B(booth, -26, "Projector running: gate, fan, lamp", "[A projector runs.]"),
    "bed_balcony": B(balcony, -25, "Rain and height, wind, canvas moving below", "[Wind and rain. Canvas flaps, a long way down.]"),
    "dread_pressure": B(pressure, -32, "Dread 1: low bands leaning on each other", None, "layer", 112),
    "dread_bowed": B(bowed, -34, "Dread 2: bowed steel that never finds a note", None, "layer", 112),
    "dread_nerve": B(nerve, -38, "Dread 3: a thin trembling wire", None, "layer", 112),
}


# Single sources you can walk up to
def mono(x):
    return np.asarray(x).mean(0) if np.ndim(x) == 2 else x


def drip(k):
    s = 15
    out = np.zeros((1, N(s)))
    m = L.S.Mix(s, True)
    for at in (0.4, 2.1, 3.3, 5.6, 7.0, 8.2, 10.9, 12.3, 13.4):
        tin = L.strike(0.9, L.plate(U(268, 276), 0.85, 18, 0.5, 1500, 0.45, 0.004), U(0.5, 0.9), 0.4)
        m.add(L.lay(1.0, (0, L.unit(tin), 0.8), (0.004, L.bubble(U(780, 1100), 0.014, 0.35), 0.5), (0.02, L.drop(), 0.3)) * U(0.4, 1), at)
    return mono(m.render())


def buzzing(k):
    x = props.phone_buzz(0)
    return L.fold(np.pad(x, (0, N(3.4) - len(x))), 3.4)[0]


def horn_alarm(k):
    x = props.birthday(0)
    return L.fold(np.pad(x, (0, max(0, N(6.4) - len(x)))), 6.4)[0]


def canvas(k):
    s = 12
    gust = L.drift(s, 0.5, 0, 1)
    f = L.scatter(s, 6, bank(flap, 24), lambda: U(0.3, 1), density=(gust - 0.2).clip(0) * 1.4, ch=1)
    return mono(norm(f) + 0.5 * norm(L.scatter(s, 200, bank(lambda: L.drop(0.6), 40), soft, ch=1)))


def tv(k):
    """A set left on after the programme ended."""
    s = 8
    snow = L.ring_noise(s, lambda f: bp(300, 5200, 1)(f), 1)[0] * L.drift(s, 6, 0.8, 1)
    return norm(snow) * 0.5 + 0.35 * norm(mono(hum(s, 120, 10, 0.8, 0.2)))


def harbour(k):
    """Water working under the quay: a slow heave, slaps against stone, air let go."""
    s = 16
    heave = L.drift(s, 0.45, 0, 1)
    low_ = norm(mono(L.ring_noise(s, lambda f: bp(90, 700, 1)(f)))) * (0.25 + heave**2)
    slap = L.scatter(s, 1.6, bank(lambda: L.unit(L.shape(L.noise(0.35) * L.ease(0.35, (0, 0), (0.03, 1), (0.35, 0)), bp(180, 1500, 1))), 16), lambda: U(0.3, 1), density=heave, ch=1)
    air = L.scatter(s, 9, bank(lambda: L.bubble(U(260, 900), U(0.015, 0.05), U(0.1, 0.4)), 30), soft, density=heave, ch=1)
    return 0.7 * low_ + 0.5 * norm(mono(slap)) + 0.3 * norm(mono(air))


def halyard(k):
    """A rope knocking on a hollow mast. The wind keeps the time, badly."""
    s = 14
    m = L.S.Mix(s, True)
    at = 0.3
    while at < s - 0.5:
        hit = L.strike(0.7, L.bar(U(840, 860), 7, 0.32, 3600, 0.35), 0.35, 0.4)
        m.add(L.unit(hit) * U(0.25, 1), at)
        at += U(0.34, 0.5) if U(0, 1) < 0.62 else U(0.9, 2.1)
    return mono(m.render())


def bell(k):
    """The channel buoy. Four clappers, no hurry."""
    s = 27
    m = L.S.Mix(s, True)
    for at in (0.8, 4.9, 6.1, 11.4, 16.2, 17.1, 22.6):
        f = [(418, 3.4, 1), (421.5, 3.0, 0.5), (836, 2.4, 0.5), (1003, 1.9, 0.6), (1250, 1.3, 0.4), (1672, 0.8, 0.25), (2230, 0.4, 0.14)]
        m.add(L.unit(L.strike(4.0, f, 0.8, 0.2)) * U(0.4, 1), at)
    return mono(m.render())


def pipe(k):
    """An old heating pipe cooling: a tick, two more, a long nothing, now and then a knock far along it."""
    s = 17
    m = L.S.Mix(s, True)
    for at, big in ((0.6, 0), (0.95, 0), (1.9, 0), (5.2, 0), (5.38, 0), (8.8, 1), (9.6, 0), (12.1, 0), (12.9, 0), (13.15, 0), (15.7, 0)):
        f = [(q * U(0.98, 1.02), t, g) for q, t, g in (((310, 0.30, 1), (742, 0.2, 0.6), (1390, 0.09, 0.3)) if big else ((1180, 0.05, 0.6), (2460, 0.03, 1), (4100, 0.014, 0.5)))]
        m.add(L.unit(L.strike(0.8 if big else 0.25, f, 0.6 if big else 0.25, 0.4)) * U(0.3, 1), at)
    return mono(m.render())


def dying_lamp(k):
    """A fluorescent tube that keeps trying: the choke hums, the starter ticks, the tube catches and drops."""
    s = 13
    buzz = mono(hum(s, 119.75, 16, 0.6, 0.5))
    t = np.arange(buzz.size) / buzz.size * s
    on = np.full(buzz.size, 0.35)
    m = L.S.Mix(s, True)
    for at, held in ((0.5, 1.9), (2.9, 0.12), (3.2, 0.2), (3.7, 2.6), (7.4, 0.1), (7.6, 0.15), (8.1, 3.4), (12.2, 0.1)):
        on[(t >= at) & (t < at + held)] = 1.0
        m.add(L.unit(L.strike(0.1, [(2900, 0.012, 1), (5200, 0.007, 0.7), (1500, 0.02, 0.4)], 0.2, 0.4)) * U(0.4, 1), at)
    w = 441
    on = np.convolve(np.pad(on, w, mode="wrap"), np.ones(w) / w, "same")[w:-w]
    return norm(buzz) * on * 0.7 + 0.35 * mono(m.render()).reshape(buzz.shape)


E = lambda make, about, caption=None, gain=-14, near=1.5: dict(make=make, about=about, caption=caption, gain=gain, near=near, group="emitter", loop=True)
LOOPS = {
    "loop_projector": E(lambda k: norm(running(8)) * 0.8 + 0.4 * norm(mono(L.ring_noise(8, lambda f: bp(140, 1500, 1)(f) / (f / 300) ** 0.5))), "Projector running, one source, for standing beside it", "[A projector runs.]", -12, 2.0),
    "loop_neon": E(lambda k: mono(hum(8, 119.75, 18, 0.7, 0.45)), "Neon transformer, close", "[Neon hums.]", -21, 1.2),
    "loop_fridge": E(lambda k: mono(fridge(10)), "The fridge, if you put your ear to it", None, -24, 1.0),
    "loop_clock": E(lambda k: clock(8), "Wall clock", None, -20, 1.0),
    "loop_rain_glass": E(lambda k: mono(on_glass(12, 160)), "Rain on one window", None, -20, 1.5),
    "loop_rain_door": E(lambda k: mono(on_ground(12, 1100, 0.9, 0.55)), "Rain through an open door", "[Rain, through the open door.]", -16, 2.0),
    "loop_drip": E(drip, "Drip into a metal bin", "[A drip in a metal bin.]", -16, 1.5),
    "loop_canvas": E(canvas, "The torn awning flapping", None, -16, 2.0),
    "loop_harbour": E(harbour, "Water under the quay", None, -17, 2.5),
    "loop_halyard": E(halyard, "A rope knocking on a mast", None, -24, 3.0),
    "loop_bell": E(bell, "A channel buoy, a long way out", "[A buoy bell, far out.]", -22, 9.0),
    "loop_pipe": E(pipe, "A heating pipe ticking as it cools", None, -26, 1.5),
    "loop_dying_lamp": E(dying_lamp, "A fluorescent tube that keeps failing", "[A failing lamp ticks and buzzes.]", -22, 1.5),
    "loop_tv": E(tv, "Lobby television after the programme", None, -17, 1.5),
    "loop_phone_buzz": E(buzzing, "Phone rattling against a tin until it is answered", "[A phone rattles against a tin.]", -10, 1.5),
    "loop_horn": E(horn_alarm, "The van's five notes, again and again", "[A van horn plays five notes of Happy Birthday.]", -7, 3.0),
    "loop_purr": E(props.purr_loop, "Olive purring", "[Olive purrs.]", -21, 0.8),
}
