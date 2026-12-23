"""The car: a tired carburetted 2.3 litre saloon from the early eighties, and what happens to it."""
import numpy as np

import motor as M
import lab as L
import beds as B
from lab import N, T, U, SR, TAU, hump, bp, lp, hp, norm, shape

mono = B.mono
SPEEDS = {"idle": (820, 28), "1500": (1500, 50), "2500": (2500, 84), "3500": (3500, 116), "4800": (4800, 160)}


# The engine
def loop(speed, on):
    rpm, cycles = SPEEDS[speed]

    def make(k):
        turn = M.Turn(rpm, cycles, 0.013 if rpm < 1000 else 0.004)
        load = (0.55 if rpm < 1000 else 0.92) if on else 0.05
        return M.engine(turn, load, rough=1.35 if rpm < 1000 else 1.0, pops=0.0 if on or rpm < 2000 else 0.035)
    return make


def start(k):
    """Pinion, four slow compressions, two that nearly take, then it catches, flares and comes down to a lumpy idle."""
    s = 3.3
    t = T(s)
    caught = 1.12
    crank = 185 - 60 * np.exp(-t * 7) + 14 * np.sin(TAU * 6.1 * t)
    rpm = np.interp(t, [0, 0.08, caught, caught + 0.10, caught + 0.34, caught + 0.62, caught + 1.2, s], [40, 150, 200, 720, 1520, 1380, 930, 850])
    rpm = np.where(t < caught, np.maximum(40, crank), rpm)
    fire = np.interp(t, [0, 0.62, 0.66, 0.74, 0.8, caught, caught + 0.05, caught + 0.4, caught + 0.9, s], [0, 0, 0.5, 0.5, 0, 0.1, 1, 0.8, 0.3, 0.15])
    motor = M.engine(M.Turn(rpm), fire, rough=2.0) * np.interp(t, [0, 0.05, 0.6, caught, caught + 0.06, s], [0.05, 0.12, 0.2, 0.3, 1, 0.75])
    # The starter: teeth on the ring gear, dragged down at every compression.
    squeeze = 0.5 + 0.5 * np.sin(TAU * np.cumsum(crank) / 60 * 2 / SR)
    speed = crank * (1.12 - 0.24 * squeeze)
    p = TAU * np.cumsum(speed / 60 * 132) / SR
    gear = np.sin(p + 0.8 * np.sin(p / 11)) + 0.55 * np.sin(2 * p + 1) + 0.35 * np.sin(3 * p) + 0.2 * np.sin(5 * p + 2)
    gear = L.band(gear + 0.9 * L.noise(s) * (0.4 + 0.6 * np.sin(p) ** 2), 260, 4200, 1) * (0.55 + 0.6 * squeeze)
    spin = np.interp(t, [0, 0.03, 0.07, caught + 0.05, caught + 0.13, caught + 0.42, s], [0, 0, 1, 1, 0.5, 0, 0])
    clunk = L.unit(L.strike(0.3, L.loose_modes(240, 2600, 16, 0.045, 0.6), 0.6, 0.4))
    out = motor / (np.abs(motor[N(caught) :]).max()) + 0.34 * gear / np.abs(gear).max() * spin
    return L.lay(s, (0, out * L.ease(s, (0, 1), (s - 0.8, 1), (s, 0)), 1), (0.012, clunk, 0.55), (caught + 0.1, clunk, 0.18))


CAUGHT = 1.12


def stop(k):
    """Key off: three last turns, a shudder through the mounts, and the exhaust ticking."""
    s = 2.1
    t = T(s)
    rpm = np.interp(t, [0, 0.06, 0.55, 0.72, s], [840, 830, 240, 30, 25])
    a = M.engine(M.Turn(rpm), np.interp(t, [0, 0.03, 0.06, s], [0.2, 0.2, 0, 0]), rough=1.8)
    a = a / np.abs(a).max() * np.interp(t, [0, 0.05, 0.12, 0.6, 0.75, s], [1, 1, 0.55, 0.35, 0, 0])
    shake = sum(L.lay(s, (at, L.unit(L.strike(0.3, [(U(34, 60), 0.12, 1), (U(120, 260), 0.07, 0.6), (U(500, 900), 0.03, 0.3)], 4, 0.3)), g)) for at, g in ((0.58, 0.45), (0.68, 0.6), (0.79, 0.25)))
    pings = sum(L.lay(s, (at, L.unit(L.strike(0.2, L.bar(U(2100, 3300), 3, 0.05, 6000), 0.15, 0.2)), g)) for at, g in ((1.13, 0.05), (1.42, 0.035), (1.78, 0.045)))
    return a + shake + pings


def gear(k):
    """Synchro, gate, and the slack in the driveline taking up."""
    s = 0.42
    lever = L.unit(L.strike(0.2, L.loose_modes(310, 3400, 18, 0.028, 0.7), 0.7, 0.4))
    gate = L.unit(L.strike(0.2, L.loose_modes(700, 4800, 12, 0.014, 0.4), 0.35, 0.4))
    clonk = L.unit(L.strike(0.3, [(U(70, 90), 0.09, 1), (U(140, 190), 0.07, 0.8), (U(330, 420), 0.05, 0.5), (U(760, 950), 0.03, 0.3)], 2.2, 0.3))
    slide = L.unit(L.scrape(0.09, 900, 4200, [(0, 0), (0.05, 1), (0.09, 0)]))
    return in_shell(heard(L.lay(s, (0, slide, 0.08), (U(0.01, 0.02), gate, 0.3), (0.075 + U(0, 0.02), lever, 0.7), (0.15 + U(0, 0.02), clonk, 0.9))))


def pop(k):
    """Unburnt fuel lighting in the pipe on the overrun."""
    s = 0.3
    x = np.zeros(N(s))
    for at in ([0.002], [0.002, 0.031], [0.002, 0.024, 0.071], [0.002, 0.05])[k % 4]:
        i = N(at)
        t = np.arange(len(x) - i) / SR
        x[i:] += U(0.5, 1) * (t / 0.0006) * np.exp(1 - t / 0.0006) + 0.5 * L.rng.standard_normal(len(t)) * np.exp(-t * 260)
    H = lambda f: M.pipe(2.15, 480, 0.55)(f) * (M.box(0.47, 3.6)(f) + 0.25 * lp(3000, 1)(f)) * M.pipe(0.98, 400, 0.55)(f) * M.mouth()(f)
    return M.through(x, H, False)


# The road
def tyres(fast):
    """Four tyres pressing water out of the road. Slow, you hear it tear; fast, it is one long hiss with the car's own boom in it."""
    def make(k):
        s = 8 if fast else 9
        hiss = L.ring_noise(s, lambda f: bp(900 if fast else 700, 7800 if fast else 5200, 1)(f) * (1 + 0.8 * hump(2300 if fast else 1500, 0.7)(f)), 1)[0]
        hiss = hiss * L.drift(s, 9, 0.75, 1.1) * L.drift(s, 1.3, 0.8, 1.05)
        roar = L.ring_noise(s, lambda f: hump(210, 0.55)(f) + 0.5 * hump(95, 0.4)(f) + 0.35 * hump(820, 0.6)(f), 1)[0] * L.drift(s, 6, 0.8, 1.1)
        # Tread blocks letting go of the film.
        tear = mono(L.scatter(s, 900 if fast else 420, B.bank(lambda: L.drop(U(0.7, 1.2)), 64), lambda: U(0.1, 1) ** 2.4, ch=1))
        arch = mono(L.scatter(s, 60 if fast else 26, B.bank(lambda: L.unit(L.strike(0.05, L.loose_modes(280, 1500, 8, 0.016, 0.5), 0.6, 0.6)), 40), lambda: U(0.1, 1) ** 2.6, ch=1))
        return norm(hiss) + (0.75 if fast else 0.5) * norm(roar) + (0.35 if fast else 0.6) * norm(tear) + (0.22 if fast else 0.3) * norm(arch)
    return make


def setts(k):
    """Stone setts at about 30 km/h. Each axle finds every stone, and the trim answers."""
    s = 8
    n = N(s)
    f = np.zeros(n)
    steps = 520
    for axle, late in ((1.0, 0.0), (0.85, 0.37)):
        at = (np.arange(steps) + late + L.rng.normal(0, 0.16, steps)) / steps * n
        for a in at:
            w = int(U(70, 210))
            i = (int(a) + np.arange(w)) % n
            f[i] += axle * U(0.25, 1.3) * np.hanning(w) / w * 100
    H = M.modes_ir([(q * U(0.97, 1.03), life, g * L.rng.choice([-1, 1])) for q, life, g in
                    ((38, 0.10, 0.8), (57, 0.09, 1), (84, 0.08, 1), (121, 0.06, 0.9), (168, 0.05, 0.8), (236, 0.05, 0.6), (330, 0.04, 0.45), (510, 0.03, 0.3), (790, 0.02, 0.2))], 0.3)
    body = M.convolve(f, H, True)
    slap = L.ring_noise(s, bp(300, 2600, 1), 1)[0] * np.maximum(0, M.through(np.abs(f), lambda q: 1 / (1 + 1j * q / 160))) ** 0.8
    trim = mono(L.scatter(s, 34, B.bank(lambda: L.unit(L.strike(0.09, L.loose_modes(900, 5200, 9, 0.018, 0.2), 0.3, 0.5)), 30), lambda: U(0.05, 1) ** 2.6, ch=1))
    water = L.ring_noise(s, bp(1200, 6500, 1), 1)[0] * L.drift(s, 14, 0.4, 1.2)
    return norm(heard(body, 0.55, 1.2, True)) + 0.42 * norm(slap) + 0.10 * norm(trim) + 0.13 * norm(water)


def skid(k):
    """Locked wheels on a wet road: mostly water, with the rubber finding a grip and losing it underneath."""
    s = 6
    grip = L.drift(s, 3.5, 0, 1)
    out = np.zeros(N(s))
    for f, w, g in ((385, 0.06, 0.9), (612, 0.035, 1), (655, 0.03, 0.8), (930, 0.05, 0.5), (1290, 0.05, 0.35)):
        x = L.ring_noise(s, hump(f, w), 1)[0]
        out += norm(x * L.drift(s, 5, -0.3, 1).clip(0)) * g
    judder = 1 + 0.5 * np.sin(np.cumsum(TAU * (24 + 10 * (grip - 0.5))) / SR) * np.minimum(1, np.minimum(T(s), s - T(s)) * 20)
    hiss = L.ring_noise(s, lambda f: bp(900, 8200, 1)(f) * (1 + hump(3200, 0.6)(f)), 1)[0] * L.drift(s, 11, 0.7, 1.1)
    low_ = L.ring_noise(s, hump(170, 0.6), 1)[0] * L.drift(s, 7, 0.5, 1.1)
    return norm(hiss) + 0.62 * norm(out * judder) * (0.35 + 0.65 * grip) + 0.6 * norm(low_)


def squeal(k):
    """Brakes, lightly on: a glazed pad singing, not steadily."""
    s = 5
    t = T(s)
    y = np.zeros(N(s))
    wob = L.drift(s, 5, -1, 1)
    for f, g in ((2310, 1), (4620, 0.28), (3870, 0.22), (1490, 0.12)):
        p = TAU * (round(f * s) / s * t) + 2.2 * wob * f / 2310
        y += g * np.sin(p + U(0, 6)) * L.drift(s, 3, 0.4, 1)
    rub = L.ring_noise(s, bp(700, 5200, 1), 1)[0] * (0.7 + 0.3 * np.sin(TAU * round(6.2 * s) / s * t))
    return norm(y * (1 + 0.25 * L.ring_noise(s, bp(20, 120), 1)[0])) + 0.30 * norm(rub)


# Knocks
def heard(x, sub=0.45, mid=1.1, wrap=False):
    """A phone cannot play the bottom of a blow, and an ear works it out from the middle. So: less of one, more of the other."""
    return M.through(x, lambda f: 1 - (1 - sub) * lp(95, 1)(f) + mid * hump(430, 0.9)(f), wrap)


def open_air(x, wet=0.2, tail=0.55, dark=3200):
    """What a street does to a knock: the ground, a wall, another wall, and a little left over."""
    r = np.random.default_rng(int(tail * 1000))
    n = N(tail)
    t = np.arange(n) / SR
    ir = L.band(r.standard_normal(n), 160, dark, 1) * np.exp(-t * 6.9 / tail) * (1 - np.exp(-t * 90)) * 0.10
    for at, g in ((0.0027, 0.55), (0.013, 0.4), (0.024, -0.34), (0.041, 0.26), (0.066, -0.2), (0.098, 0.13)):
        ir[N(at)] += g
    ir[-N(0.05) :] *= np.linspace(1, 0, N(0.05))
    m = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m) * wet
    y[: len(x)] += x
    return y


def in_shell(x, wet=0.3):
    """The inside of a car is a small upholstered drum."""
    return open_air(x, wet, 0.16, 1500)


def litter(sec, points, lo=900, hi=7000, grains=260):
    """Small stuff skating to a stop, too much of it to count."""
    return L.unit(L.scrape(sec, lo, hi, points, grains, 0.06))


def body_hit(sec, low_, wide, dull=0.7):
    """The whole shell, struck once. Everyone inside feels the bottom of it."""
    f = [(low_ * q * U(0.96, 1.04), 0.16 / q**0.5, 1 / q**dull) for q in (1, 1.6, 2.3, 3.4, 4.9, 7.2, 10.5)]
    return L.unit(L.strike(sec, f, wide, 0.35))


def rattle(sec, count, lo=900, hi=6000, first=0.01):
    x = np.zeros(N(sec))
    for _ in range(count):
        L.put(x, L.unit(L.strike(0.09, L.loose_modes(lo, hi, 8, 0.02, 0.2), 0.25, 0.5)), first + (sec - 0.12) * U(0, 1) ** 2.2, U(0.1, 1) ** 2)
    return x


def kerb(k):
    s = 0.62
    second = U(0.13, 0.2)
    tyre = lambda: L.unit(L.strike(0.3, [(U(58, 72), 0.07, 1), (U(105, 135), 0.05, 0.8), (U(210, 270), 0.04, 0.7), (U(480, 640), 0.02, 0.35)], 3.2, 0.5))
    rim = L.unit(L.strike(0.2, L.bar(U(520, 700), 5, 0.05, 2500), 0.4, 0.3))
    return in_shell(heard(L.lay(s, (0, tyre(), 0.9), (0.003, rim, 0.13 + 0.1 * k), (0.01, body_hit(0.4, U(40, 48), 5), 0.7), (second, tyre(), 0.55), (second + 0.01, body_hit(0.35, U(44, 52), 6), 0.4), (0.03, rattle(0.5, 26), 0.16))))


def thump(k):
    """The dampers at the end of their travel."""
    s = 0.55
    return in_shell(heard(L.lay(s, (0, body_hit(0.5, U(36, 43), 7), 1), (0.006, L.unit(L.strike(0.2, L.loose_modes(160, 900, 14, 0.04, 0.9), 1.6, 0.5)), 0.5), (0.09 + 0.02 * k, body_hit(0.4, U(48, 56), 8), 0.4), (0.03, rattle(0.45, 20 + 4 * k), 0.13))))


def sheet():
    """A panel being hit and bent: it rings, but the bend has already spoiled the ring."""
    return L.unit(L.strike(0.5, L.plate(U(75, 210), U(0.4, 0.8), 34, U(0.08, 0.22), 420, 0.42), U(0.5, 1.6), 0.7))


def crumple(sec, count, bite=1.0):
    x = np.zeros(N(sec))
    span = sec * 0.42
    for _ in range(count):
        at = span * U(0, 1) ** 1.7
        L.put(x, sheet(), at, U(0.15, 1) ** 1.6 * np.exp(-at / span * 1.4))
    for _ in range(int(count * 2.2)):   # creases letting go
        at = span * U(0, 1) ** 1.4
        L.put(x, L.click(0.05, 900, 6500, 8, 0.009, 0.3, 0.8), at, 0.35 * bite * U(0.1, 1) ** 1.8)
    tear = L.stick(sec, lambda t: 240 * np.exp(-t * 3) + 60, L.loose_modes(380, 3600, 22, 0.02, 0.4), 0.5, 0.3, lambda t: max(0.0, np.sin(np.pi * min(1, t / span)) if t < span else 0), 0.6)
    return L.unit(x) + 0.32 * bite * L.unit(tear)


def shards(sec, count, first=0.02, power=1.8):
    """Toughened glass goes to gravel."""
    x = np.zeros(N(sec))
    pool = [L.unit(L.strike(0.12, L.loose_modes(2600, 12500, 7, U(0.008, 0.03), 0.1), 0.12, 0.35)) for _ in range(40)]
    for _ in range(count):
        L.put(x, pool[L.rng.integers(0, 40)], first + (sec - first - 0.13) * U(0, 1) ** power, U(0.05, 1) ** 2.2)
    return L.unit(x)


def crash_light(k):
    s = 1.05
    bumper = L.unit(L.strike(0.4, L.loose_modes(120, 1100, 20, 0.05, 0.7), 1.5, 0.6))
    x = L.lay(s, (0, body_hit(0.5, U(50, 62), 4), 0.9), (0.002, bumper, 0.8), (0.004, crumple(0.6, 9 + 2 * k, 0.8), 0.7), (0.05, rattle(0.9, 60), 0.2), (0.06, shards(0.8, 60 + 30 * k), 0.12 + 0.04 * k), (0.04, litter(0.7, [(0, 0), (0.05, 1), (0.7, 0)]), 0.10))
    return open_air(heard(x, 0.6, 0.8), 0.22)


def crash_heavy(k):
    s = 2.3
    wall = np.tanh(2.2 * body_hit(0.9, U(31, 38), 6, 0.5))
    blast = L.unit(L.low(L.noise(0.5), 700) * np.exp(-T(0.5) * 13))
    after = [(U(0.5, 0.75), sheet(), 0.22), (U(0.85, 1.2), L.unit(L.strike(0.6, L.bar(U(420, 620), 6, 0.22, 2600), 0.4, 0.3)), 0.16), (U(1.2, 1.6), L.unit(L.strike(0.5, L.bar(U(700, 900), 6, 0.16, 3000), 0.3, 0.3)), 0.09)]
    x = L.lay(s, (0, wall, 1), (0, blast, 0.6), (0.003, crumple(1.3, 26 + 5 * k, 1.1), 1.05), (0.05, body_hit(0.8, U(42, 50), 8), 0.5), (0.05, shards(2.0, 420, 0.02, 2.4), 0.30), (0.12, rattle(1.8, 130), 0.25), (0.08, litter(1.7, [(0, 0), (0.06, 1), (0.5, 0.45), (1.7, 0)]), 0.20), *after)
    x = heard(x, 0.6, 0.7)
    return open_air(np.tanh(1.5 * x / np.abs(x).max()), 0.26, 0.8)


def scrape(k):
    """Door along a wall."""
    s = 5
    turn = L.drift(s, 4, 0, 1)
    body = L.loose_modes(320, 4200, 30, 0.03, 0.35)
    gap = 150
    f = np.zeros(N(s))
    at = 0.0
    while at < len(f):
        i = int(at)
        f[i % len(f)] += U(0.1, 1) ** 1.6
        at += gap * U(0.3, 1.9) * (1.4 - 0.7 * turn[i])
    sing = M.convolve(f, M.modes_ir(body, 0.2), True)
    grit = L.ring_noise(s, bp(900, 7000, 1), 1)[0] * (0.35 + np.abs(L.ring_noise(s, bp(30, 260), 1)[0]))
    boom = L.ring_noise(s, hump(150, 0.6), 1)[0] * L.drift(s, 9, 0.4, 1.2)
    return norm(sing) * (0.6 + 0.5 * turn) + 0.6 * norm(grit) + 0.45 * norm(boom)


def glass(k):
    """A side window: the crack, all of it at once, then the floor."""
    s = 1.5
    crack = L.unit(L.strike(0.2, L.loose_modes(1100, 9000, 26, 0.02, 0.2), 0.2, 0.8))
    burst = L.unit(L.high(L.noise(0.25), 2600) * np.exp(-T(0.25) * 26))
    return open_air(L.lay(s, (0, crack, 1), (0.004, burst, 0.35), (0.006, shards(0.5, 260, 0.0, 2.0), 0.7), (0.20, shards(1.25, 420, 0.0, 1.7), 0.5), (0.2, litter(0.9, [(0, 0), (0.05, 1), (0.9, 0)], 3000, 12000), 0.10)), 0.2, 0.5, 6000)


def splash(k):
    """A puddle through one wheel: the punch, the sheet of water, then what comes down again."""
    big = (0.7, 0.85, 1.0, 1.25)[k % 4]
    s = 0.95 + 0.25 * big
    punch = L.unit(L.strike(0.3, [(U(70, 95), 0.07, 1), (U(180, 260), 0.05, 0.7)], 5, 0.6))
    sheet_ = L.band(L.noise(s), 420 / big, 7600, 1) * L.ease(s, (0, 0), (0.018, 1), (0.13 * big, 0.62), (0.34 * big, 0.2), (s, 0))
    sheet_ *= np.interp(np.arange(N(s)), np.linspace(0, N(s), int(s * 60)), L.rng.uniform(0.5, 1.2, int(s * 60)))
    arch = L.unit(L.band(L.noise(0.4), 180, 900, 1) * L.ease(0.4, (0, 0), (0.03, 1), (0.4, 0)))
    x = L.lay(s, (0, punch, 0.55), (0, L.unit(sheet_), 1), (0.012, arch, 0.6))
    for _ in range(int(170 * big)):
        at = 0.07 + (s - 0.12) * U(0, 1) ** 1.4
        L.put(x, L.unit(L.drop(U(0.6, 1.1))), at, 0.20 * U(0.1, 1) ** 1.8 * (1 - at / s) ** 0.7)
    for _ in range(26):
        at = 0.05 + (s - 0.2) * U(0, 1)
        L.put(x, L.bubble(U(320, 1500), U(0.006, 0.02), U(0.1, 0.4)), at, 0.16 * U(0.1, 1) ** 1.5 * (1 - at / s))
    return x


# Hands
def door_open(k):
    s = 1.05
    handle = L.unit(L.strike(0.15, L.loose_modes(700, 3800, 10, 0.02, 0.5), 0.5, 0.4))
    seal = L.unit(L.band(L.noise(0.16), 300, 2400, 1) * L.ease(0.16, (0, 0), (0.03, 1), (0.16, 0)))
    creak = L.unit(L.stick(0.55, lambda t: 95 + 70 * np.sin(np.pi * t / 0.55), L.loose_modes(420, 2100, 9, 0.05, 0.6), 0.10, 0.5, lambda t: np.sin(np.pi * t / 0.55), 0.25))
    check = L.unit(L.strike(0.3, [(U(88, 110), 0.07, 1), (330, 0.04, 0.6), (820, 0.03, 0.4)], 2, 0.4))
    return open_air(L.lay(s, (0, handle, 0.4), (0.055, L.unit(L.latch(1.3)), 0.75), (0.10, seal, 0.22), (0.24, creak, 0.13), (0.82, check, 0.35)), 0.2, 0.35)


def door_close(k):
    """Heavy, a little hollow, with the glass loose in its channel."""
    s = 0.75
    skin = L.unit(L.strike(0.4, L.plate(118, 0.75, 26, 0.10, 380, 0.7), 1.6, 0.5))
    return open_air(heard(L.lay(s, (0, L.unit(L.latch(1.5)), 0.5), (0.012, body_hit(0.5, 62, 5), 1), (0.012, skin, 0.6), (0.016, L.unit(L.low(L.noise(0.12), 1300) * np.exp(-T(0.12) * 60)), 0.4), (0.045, rattle(0.35, 12, 1200, 4200), 0.16), (0.075, L.unit(L.latch(1.7)), 0.18))), 0.22, 0.4)


def handbrake(k):
    s = 0.72
    x = np.zeros(N(s))
    at = 0.02
    for i in range(7):
        L.put(x, L.unit(L.strike(0.09, [(q * (1 + 0.02 * i), life, g) for q, life, g in ((980, 0.018, 0.7), (1730, 0.014, 1), (2900, 0.01, 0.8), (4600, 0.006, 0.5))], 0.25, 0.4)), at, 0.55 + 0.07 * i)
        at += 0.045 + 0.007 * i
    cable = L.unit(L.stick(0.4, lambda t: 60 + 160 * t, L.loose_modes(240, 900, 8, 0.04, 0.6), 0.15, 0.6, lambda t: t / 0.4))
    return in_shell(L.lay(s, (0, x, 1), (0.05, cable, 0.13), (at + 0.03, L.unit(L.strike(0.2, L.loose_modes(180, 1500, 12, 0.03, 0.7), 1, 0.4)), 0.35)))


def tick(up):
    def make(k):
        f = ((1850, 0.010, 1), (3300, 0.006, 0.8), (5400, 0.004, 0.4), (720, 0.016, 0.4)) if up else ((1420, 0.012, 1), (2650, 0.007, 0.7), (4300, 0.004, 0.3), (560, 0.02, 0.5))
        r = lambda g, at: (at, L.unit(L.strike(0.07, f, 0.18, 0.4)), g)
        return L.lay(0.09, r(1, 0), r(0.3, 0.0031 if up else 0.0044))
    return make


def wiper(back):
    """Perished rubber over wet glass, a motor that notices the load, and a knock where it turns."""
    def make(k):
        s = 0.72
        t = T(s)
        go = np.sin(np.pi * np.clip(t / 0.66, 0, 1)) ** 0.7
        p = TAU * np.cumsum(148 - 26 * go + (6 if back else 0)) / SR
        motor = sum(g * np.sin(q * p + q) for q, g in ((1, 1), (2, 0.6), (3, 0.5), (5, 0.25), (8, 0.18))) * (0.6 + 0.4 * go)
        water = L.band(L.noise(s), 700, 5200, 1) * go**1.5 * (0.55 + 0.45 * np.interp(t, np.linspace(0, s, 34), L.rng.uniform(0, 1, 34)))
        rub = L.stick(s, lambda u: 150 + 130 * np.sin(np.pi * min(1, u / 0.66)) * (1 if back else 0.8), L.loose_modes(480, 1900, 10, 0.02, 0.5), 0.22, 0.6, lambda u: max(0, np.sin(np.pi * min(1, u / 0.66))) ** 2, 0.4)
        knock = L.unit(L.strike(0.12, [(U(130, 160), 0.04, 1), (410, 0.03, 0.6), (980, 0.015, 0.3)], 1.6, 0.3))
        e = L.ease(s, (0, 0.0), (0.03, 1), (0.66, 1), (s, 0))
        return L.lay(s, (0, 0.035 * L.unit(motor) * e, 1), (0, L.unit(water), 0.42), (0, L.unit(rub), 0.20 if back else 0.12), (0.615, knock, 0.5 if back else 0.38))
    return make


# Horns
def disc(sec, f, rasp=1.0, sag=0.0, on=0.0, off=0.06):
    """A diaphragm slapping its stop. All edge, and a trumpet that likes 2 to 3 kHz."""
    t = T(sec)
    drift_ = 1 - 0.018 * np.exp(-t * 28) - sag * t + 0.0012 * np.interp(t, np.linspace(0, sec, 30), L.rng.normal(0, 1, 30))
    p = np.cumsum(f * drift_) / SR + U(0, 1)
    q = p % 1
    buzz = np.where(q < 0.34, np.sin(np.pi * q / 0.34) ** 3, -0.22) + 0.25 * rasp * np.where(q < 0.09, 1.0, 0.0)
    x = L.high(buzz, 180)
    y = 0.45 * x + 1.5 * L.S.ring(x, 2350, 2.2) + 0.8 * L.S.ring(x, 3500, 3) + 0.5 * L.S.ring(x, 980, 2)
    return L.low(y, 7500) * (1 - np.exp(-t * 190)) * L.ease(sec, (0, 1), (max(0.01, sec - off), 1), (sec, 0))


def horn_ours(sec=0.85, rel=0.09):
    """Two tones a bad third apart. The low one has water in it."""
    t = T(sec)
    a = disc(sec, 409, 0.7, off=rel)
    b = disc(sec, 497, 1.5, 0.004, off=rel) * (0.8 + 0.2 * np.sin(TAU * 23 * t + 2 * np.sin(TAU * 3 * t)))
    return a + 0.85 * b


def horn(k):
    return space(horn_ours(), "street", 0.45)


def horn_hold(k):
    """The same, for leaning on it. Whole periods of both tones, so it can go round."""
    s = 2.0
    t = np.arange(N(s)) / SR
    out = np.zeros(N(s))
    for f, r, g in ((409, 0.7, 1), (497, 1.5, 0.85)):
        f = round(f * s) / s
        q = (f * t) % 1
        x = np.where(q < 0.34, np.sin(np.pi * q / 0.34) ** 3, -0.22) + 0.25 * r * np.where(q < 0.09, 1.0, 0.0)
        out += g * x * (1 + 0.10 * L.drift(s, 9, -1, 1))
    H = lambda f: (hp(180, 1)(f) * lp(7500, 2)(f)) * (0.45 + 1.5 * hump(2350, 0.45)(f) + 0.8 * hump(3500, 0.35)(f) + 0.5 * hump(980, 0.5)(f))
    return shape(out, H) + 0.004 * norm(L.ring_noise(s, bp(800, 5000), 1)[0])


def space(x, kind="street", wet=0.35, tail=0.9):
    """A street: two walls, wet ground, and the far end of it."""
    r = np.random.default_rng(len(kind))
    ir = np.zeros(N(tail))
    for at, g in ((0.0032, 0.5), (0.021, 0.42), (0.034, -0.33), (0.052, 0.28), (0.077, 0.2), (0.113, -0.16), (0.171, 0.1)):
        ir[N(at)] = g
    t = np.arange(len(ir)) / SR
    ir += L.low(r.standard_normal(len(ir)), 2400) * np.exp(-t * 7) * (1 - np.exp(-t * 60)) * 0.035
    y = np.convolve(np.pad(x, (0, 1)), [1])[: len(x)]
    n = len(x) + len(ir)
    e = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
    e[: len(x)] += y / max(wet, 1e-3)
    e[-N(0.1) :] *= np.linspace(1, 0, N(0.1))
    return e * wet


def horn_small(k):
    x = disc(0.34, 523, 0.5, off=0.05)
    return space(L.lay(0.75, (0, x, 1), (0.42, disc(0.26, 523, 0.5, off=0.05), 0.95)), "small", 0.5)


def horn_truck(k):
    """Air, through two long trumpets that take a moment to speak."""
    s = 1.25
    t = T(s)
    y = 0
    for f, g in ((233, 1), (294, 0.9), (349, 0.5)):
        p = TAU * np.cumsum(f * (1 - 0.05 * np.exp(-t * 16) - 0.03 * np.clip((t - 1.05) / 0.2, 0, 1))) / SR
        y = y + g * sum(np.sin(q * p + q * q) / q**0.75 * (1 + 0.7 * np.exp(-((q * f - 900) / 500) ** 2)) for q in range(1, 18))
    air = L.band(L.noise(s), 900, 5200, 1)
    e = L.ease(s, (0, 0), (0.06, 1), (1.05, 1), (1.2, 0.0), (s, 0))
    return space(L.low(L.unit(y) + 0.05 * air, 4600) * e, "truck!", 0.5, 1.2)


# Inside
def roof(k):
    """Rain on a steel roof with a thin lining under it. The pressed ribs give it three or four voices."""
    s = 10
    skins = [L.plate(q, 0.7, 26, 0.055, 900, 0.35, 0.03) for q in (142, 176, 205, 255)]

    def hit():
        x = L.strike(0.11, skins[L.rng.integers(0, 4)], U(0.25, 1.3), 0.45)
        return L.unit(x) + 0.16 * L.unit(L.high(L.noise(0.11), 1800) * np.exp(-T(0.11) * 330))

    near = L.scatter(s, 210, B.bank(hit, 90), lambda: U(0.06, 1) ** 2.5, density=L.drift(s, 0.8, 0.45, 1.0), ch=1)
    wash = L.ring_noise(s, lambda f: hump(420, 1.0)(f) + 0.35 * hump(1700, 0.9)(f), 1)[0] * L.drift(s, 3, 0.7, 1.1)
    screen = mono(B.on_glass(s, 80))
    return norm(mono(near)) + 0.55 * norm(wash) + 0.28 * norm(screen)


def heater(k):
    """The fan behind the dash, one bearing going."""
    s = 6
    t = T(s)
    w = round(38 * s) / s
    air = L.ring_noise(s, lambda f: bp(180, 2600, 1)(f) / (f / 400) ** 0.55 * (1 + 0.8 * hump(640, 0.3)(f)), 1)[0] * L.drift(s, 1.5, 0.88, 1.03)
    blades = sum(g * np.sin(TAU * w * q * t + q) for q, g in ((1, 0.35), (2, 0.25), (9, 1.0), (18, 0.35))) * L.drift(s, 1, 0.75, 1)
    tick_ = mono(L.scatter(s, 6, B.bank(lambda: L.click(0.04, 1500, 5200, 6, 0.006), 20), lambda: U(0.2, 1) ** 2, density=L.drift(s, 0.6, -0.5, 1).clip(0), ch=1))
    return norm(air) + 0.24 * norm(blades) + 0.06 * norm(tick_)


def voices(sec, people, seedy=1.0, high_=0.35):
    """Talk with nothing in it: breath groups and syllables, vowels that never settle on a word."""
    n = N(sec)
    out = np.zeros(n + N(6))
    for _ in range(people):
        base = U(92, 135) if U(0, 1) > high_ else U(165, 225)
        at = U(0, 2)
        while at < sec:
            long = U(0.7, 2.6)
            t = T(long)
            knots = max(3, int(long * U(4.0, 5.6)))
            x = np.linspace(0, 1, len(t))
            pitch = base * 2 ** (np.interp(x, np.linspace(0, 1, knots), L.rng.normal(0, 0.10, knots)) - 0.16 * x)
            p = np.cumsum(pitch) / SR % 1
            src = np.where(p < 0.55, np.sin(np.pi * p / 0.55) ** 2, 0) - 0.27
            beat = np.interp(x * knots, np.arange(knots * 2 + 1) / 2, np.where(np.arange(knots * 2 + 1) % 2, L.rng.uniform(0.35, 1, knots * 2 + 1), L.rng.uniform(0, 0.12, knots * 2 + 1)))
            y = np.zeros(len(t))
            vow = np.interp(x * knots, np.arange(knots), L.rng.uniform(0, 1, knots))
            for lo, hi, q, g in ((330, 700, 5, 1.0), (900, 1900, 7, 0.5), (2350, 2650, 9, 0.18)):
                a, b = L.S.ring(src, lo, q), L.S.ring(src, hi, q)
                y += g * (a * (1 - vow) + b * vow)
            puff = L.band(L.noise(long), 1500, 5000, 1) * np.interp(x * knots, np.arange(knots * 4 + 1) / 4, L.rng.uniform(0, 1, knots * 4 + 1) ** 6) * 0.05
            y = (y + puff * y.std() * 6) * np.convolve(beat, np.ones(900) / 900, "same") * L.ease(long, (0, 0), (0.06, 1), (long - 0.12, 0.8), (long, 0))
            i = N(at)
            out[i : i + len(y)] += y[: len(out) - i] * U(0.35, 1) * seedy
            at += long + U(0.25, 2.4)
    return norm(L.fold(out, sec)[0])


def radio(k):
    """Between two stations: hiss, a whistle that wanders, somebody talking who cannot be understood."""
    s = 14
    t = T(s)
    fade = L.drift(s, 0.45, 0, 1)
    snow = L.ring_noise(s, lambda f: bp(260, 4200, 1)(f) / (f / 1000) ** 0.3, 1)[0] * L.drift(s, 5, 0.75, 1.1)
    p = L.drift(s, 0.35, -1, 1)
    whistle = np.sin(TAU * 1180 * t + 260 * p + 9 * L.drift(s, 1.7, -1, 1)) * L.drift(s, 0.5, -0.4, 1).clip(0)
    talk = shape(voices(s, 1, 1, 0.0), bp(380, 1500, 2))
    talk = np.tanh(2 * talk) * (fade**1.5)
    grit = mono(L.scatter(s, 9, B.bank(lambda: L.click(0.03, 700, 4200, 6, 0.004, 0.2, 1), 30), lambda: U(0.05, 1) ** 2.5, ch=1))
    y = norm(snow) * (0.9 - 0.45 * fade) + 0.09 * norm(whistle) + 0.42 * norm(talk) + 0.14 * norm(grit)
    small = lambda f: hp(260, 2)(f) * lp(4600, 2)(f) * (1 + 0.8 * hump(1300, 0.4)(f))   # a four inch speaker in a door
    y = shape(y, small)
    return np.tanh(0.6 * y)


# Other people
def passing(k):
    """A family car at a steady 45, heard from the pavement. The game does the going past."""
    s = 7
    rpm = 1950
    cycles = 113
    turn = M.Turn(rpm, cycles, 0.004)
    motor = M.engine(turn, 0.4, dict(strength=(1, 0.97, 1.02, 0.95), leak=0.05, tick=0.1, late=(0, 0.002, -0.001, 0.001), valves=0.6))
    road = np.resize(tyres(True)(0), 8 * SR)[: turn.n]
    x = np.linspace(0, 1, N(0.3))     # the tyre noise is longer: join it to itself
    long = tyres(True)(0)
    road = long[: turn.n].copy()
    road[: len(x)] = road[: len(x)] * np.sin(x * np.pi / 2) + long[turn.n : turn.n + len(x)] * np.cos(x * np.pi / 2)
    spray = L.ring_noise(turn.n / SR, bp(2200, 9000, 1), 1)[0]
    return 0.55 * norm(motor) + norm(road) + 0.35 * norm(np.resize(spray, turn.n))


BUS = dict(cylinders=6, runners=(0.5, 0.42, 0.35, 0.35, 0.42, 0.5), strength=(1, 0.94, 1.05, 0.9, 1.02, 0.97), late=(0, 0.003, -0.002, 0.002, -0.003, 0.001),
           front=3.4, boxes=((0.9, 4.0), (0.6, 3.0)), leak=0.05, tail=0.9, tick=0.25, intake=0.35, block=1.9, valves=1.3, fan=1.8, knock=1.0, blades=8, ratio=1.0)


def bus(k):
    """Eleven litres of diesel at a stop, panels answering it."""
    turn = M.Turn(560, 32, 0.008)
    x = M.engine(turn, 0.35, BUS, rough=0.8)
    s = turn.n / SR
    panel = shape(L.ring_noise(s, hump(230, 0.4), 1)[0][: turn.n] * np.maximum(0, np.sin(turn.spin(3))) ** 4, bp(120, 900))
    air = L.ring_noise(s, bp(900, 5000, 1), 1)[0][: turn.n]
    return norm(x) + 0.28 * norm(panel) + 0.07 * norm(air)


def siren(k):
    """A long way off, round several corners. It never arrives."""
    s = 19.2
    t = T(s)
    wail = 0.5 - 0.5 * np.cos(TAU * t / 4.8)
    f = 610 + 640 * wail**0.8
    f *= round((f.mean() * s)) / (f.mean() * s)
    p = TAU * np.cumsum(f) / SR
    y = np.sin(p) + 0.5 * np.sin(3 * p) / 1.5 + 0.2 * np.sin(5 * p)
    m = L.S.Mix(s, True)
    m.add(y * L.drift(s, 0.5, 0.35, 1), 0, 0.25, 0, 1.0, "valley")
    y = mono(m.render())
    return shape(y, lambda f: bp(420, 1500, 1)(f)) + 0.0


C = lambda make, about, caption=None, takes=1, gain=-8, near=2.0, group="car", **kw: dict(make=make, about=about, caption=caption, takes=takes, gain=gain, near=near, group=group, **kw)
R = lambda make, about, caption=None, gain=-10, near=2.0, group="car", **kw: dict(make=make, about=about, caption=caption, gain=gain, near=near, group=group, loop=True, **kw)

SOUNDS = {
    "car_idle_on": R(loop("idle", True), "Our engine, 820 rpm, clutch biting. 28 whole cycles", gain=-7.5, near=2.5),
    "car_idle_off": R(loop("idle", False), "Our engine, 820 rpm, ticking over. 28 whole cycles", "[An old engine idles, not quite evenly.]", gain=-10, near=2.5),
    "car_1500_on": R(loop("1500", True), "1500 rpm, pulling. 50 whole cycles", gain=-7, near=2.5),
    "car_1500_off": R(loop("1500", False), "1500 rpm, throttle shut. 50 whole cycles", gain=-8.5, near=2.5),
    "car_2500_on": R(loop("2500", True), "2500 rpm, pulling. 84 whole cycles", gain=-5.5, near=2.5),
    "car_2500_off": R(loop("2500", False), "2500 rpm, throttle shut, burbling. 84 whole cycles", gain=-7.5, near=2.5),
    "car_3500_on": R(loop("3500", True), "3500 rpm, pulling. 116 whole cycles", gain=-4.5, near=2.5),
    "car_3500_off": R(loop("3500", False), "3500 rpm, throttle shut, burbling. 116 whole cycles", gain=-9, near=2.5),
    "car_4800_on": R(loop("4800", True), "4800 rpm, pulling. 160 whole cycles", gain=-3.5, near=2.5),
    "car_4800_off": R(loop("4800", False), "4800 rpm, throttle shut. 160 whole cycles", gain=-8, near=2.5),
    "car_start": C(start, "Starter, four compressions, it catches at 1.12 s and settles", "[The engine turns over, then catches.]", gain=-8, near=2.5),
    "car_stop": C(stop, "Key off, a shudder, the exhaust ticking", "[The engine shudders and stops.]", gain=-10, near=2.5),
    "car_gear": C(gear, "Gear lever and the slack in the driveline", takes=3, gain=-14),
    "car_pop": C(pop, "Overrun pops in the exhaust", takes=4, gain=-10, near=2.5),
    "car_tyre_slow": R(tyres(False), "Tyres on wet asphalt, about 25 km/h", gain=-14),
    "car_tyre_fast": R(tyres(True), "Tyres on wet asphalt, about 70 km/h", gain=-11),
    "car_setts": R(setts, "Wheels over wet stone setts, about 30 km/h", gain=-8),
    "car_skid": R(skid, "Locked wheels on a wet road", "[Tyres slide on the wet road.]", gain=-7),
    "car_squeal": R(squeal, "Glazed brake pads, lightly on", gain=-24),
    "car_kerb": C(kerb, "A wheel up a kerb", takes=3, gain=-6),
    "car_thump": C(thump, "Suspension at the end of its travel", takes=3, gain=-8),
    "car_crash_light": C(crash_light, "Bumper and a panel", "[Metal crunches.]", 3, gain=-4, near=7.0),
    "car_crash_heavy": C(crash_heavy, "The front of the car", "[A heavy crash. Glass falls.]", 3, gain=-2, near=10.0, level=-14),
    "car_scrape": R(scrape, "Door along a wall", "[Metal scrapes.]", gain=-9),
    "car_glass": C(glass, "A side window goes", "[A window breaks.]", gain=-6, near=5.0),
    "car_splash": C(splash, "A wheel through a puddle", takes=4, gain=-8),
    "car_door_open": C(door_open, "Our car door opens", gain=-12, near=1.5),
    "car_door_close": C(door_close, "Our car door shuts", "[A car door shuts.]", gain=-8, near=2.0),
    "car_handbrake": C(handbrake, "Handbrake ratchet", gain=-11, near=1.2),
    "car_indicator_tick": C(tick(True), "Indicator relay in", gain=-13, near=1.0),
    "car_indicator_tock": C(tick(False), "Indicator relay out", gain=-14, near=1.0),
    "car_wiper_out": C(wiper(False), "Wipers, one sweep out", gain=-19, near=1.5),
    "car_wiper_back": C(wiper(True), "Wipers, one sweep back, with the knock", gain=-18, near=1.5),
    "car_horn": C(horn, "Our horn, one tone sour", "[Our horn.]", gain=-4, near=4.0),
    "car_horn_hold": R(horn_hold, "Our horn, leaned on", gain=-5, near=4.0),
    "car_roof_rain": R(roof, "Rain on the car roof, from inside", "[Rain drums on the roof.]", gain=-12, near=1.5),
    "car_heater": R(heater, "Heater fan", gain=-24, near=1.0),
    "car_radio": R(radio, "Radio between stations: hiss, a whistle, nobody you can understand", "[The radio, between stations.]", gain=-20, near=1.0),
    "horn_small": C(horn_small, "Someone else's horn, twice", "[A car horn, twice.]", gain=-5, near=5.0, group="traffic"),
    "horn_truck": C(horn_truck, "A lorry's air horns", "[A lorry sounds its horn.]", gain=-1, near=8.0, group="traffic"),
    "traffic_pass": R(passing, "Another car on a wet road, steady, for PassingCars", gain=-1.5, near=3.0, group="traffic"),
    "traffic_bus": R(bus, "A diesel bus standing at a stop", "[A bus idles.]", gain=-4, near=3.5, group="traffic"),
    "siren_far": R(siren, "A siren several streets away", "[A siren, far off.]", gain=-8, near=20.0, group="traffic"),
}
