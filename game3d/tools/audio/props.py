"""Things Jules touches, things the building does, and the cat."""
import numpy as np

import lab as L
import steps
from doors import panel, groan, squeal, cutlery, links, piezo, D as _D
from lab import N, U, T, lay


def D(make, about, caption=None, takes=1, gain=-10, near=1.5, group="prop", **kw):
    return {**_D(make, about, caption, takes, gain, near), "group": group, **kw}


def hall(x, wet=1.0, dry=0.0, kind="cinema", tail=1.8, dark=5000):
    """Bake distance into a sound that is always far away."""
    ir = L.S.room(kind).mean(0)
    n = len(x) + N(tail)
    y = np.fft.irfft(np.fft.rfft(np.pad(x, (0, n - len(x))), 2 * n) * np.fft.rfft(ir[:n], 2 * n), 2 * n)[:n]
    y = L.low(y, dark, 1) * L.S.adsr(n, 0.0005, 0.6)
    y = wet * L.unit(y)
    y[: len(x)] += dry * L.unit(x)
    return y


# Phone
def buzz_pulse(sec, tin=True):
    """An off-centre weight at 163 turns a second, throwing the phone against a tin."""
    n = N(sec)
    t = T(sec)
    speed = 163 * (1 - 0.55 * np.exp(-t / 0.028)) * (1 + 0.012 * np.sin(L.TAU * 7.3 * t + U(0, 6)))
    speed[t > sec - 0.06] *= np.linspace(1, 0.55, int((t > sec - 0.06).sum()))
    p = np.cumsum(speed) / L.SR
    turn = np.floor(p)
    hits = np.nonzero(np.diff(turn, prepend=0) > 0)[0]
    f = np.zeros(n)
    bounce = 1.0
    for h in hits:
        bounce = np.clip(bounce + U(-0.4, 0.4), 0.15, 1.3)
        w = L.tap(0.004, U(0.18, 0.4), 0.5)
        k = min(len(w), n - h)
        f[h : h + k] += w[:k] * bounce
    e = np.minimum(1, np.minimum(t / 0.02, (sec - t) / 0.05))
    motor = np.sin(L.TAU * p) + 0.55 * np.sin(2 * L.TAU * p + 0.7) + 0.3 * np.sin(3 * L.TAU * p + 2)
    if tin:
        body = [(690, 0.05, 1.0), (1130, 0.07, 0.8), (1740, 0.06, 0.9), (2310, 0.09, 1.1), (3170, 0.07, 0.8), (3870, 0.06, 0.7), (5240, 0.04, 0.5), (7100, 0.03, 0.4)]
    else:
        body = L.plate(190, 0.6, 22, 0.035, 700, 0.4)
    return (L.unit(motor * e) * 0.3 + L.unit(L.modal(f, body)) * 0.75) * e


def phone_buzz(k):
    out = lay(2.0, (0, buzz_pulse(0.5), 1), (0.82, buzz_pulse(0.5), 0.95))
    # Each time it creeps a little and the lid ticks.
    for at in (0.5, 0.53, 1.31, 1.35, 1.44):
        L.put(out, L.unit(L.strike(0.2, L.bar(1180, 5, 0.12, 5000, 0.2), 0.3, 0.4)), at, U(0.12, 0.3))
    return out


def phone_up(k):
    return lay(0.6, (0, L.unit(L.scrape(0.12, 900, 6000, [(0, 0), (0.05, 1), (0.12, 0)], 900)), 0.4), (0.07, L.click(0.05, 900, 5000, 9, 0.012), 0.5), (0.1, L.unit(L.cloth(0.35, [(0, 0), (0.08, 1), (0.35, 0)])), 0.35))


def phone_down(k):
    g = L.unit(L.strike(0.3, L.plate(235, 0.6, 24, 0.045, 1200, 0.35), 0.9, 0.35))
    return lay(0.5, (0, g, 0.9), (U(0.022, 0.034), g, 0.4), (0.0, L.click(0.05, 1500, 6000, 9, 0.01), 0.35), (0.07, L.unit(L.scrape(0.1, 1200, 6000, [(0, 0), (0.02, 1), (0.1, 0)], 700)), 0.1))


# The spoon
def spoon(k):
    """Off the counter, onto tile: bowl first, then the handle, faster and faster, then a spin that dies."""
    f0 = U(505, 540)
    # Bending along the handle, twisting, and the bowl ringing by itself like a little bell.
    metal = L.bar(f0, 7, 0.5, 5200, 0.1, split=0.006) + [(f0 * q, life, a) for q, life, a in ((1.77, 0.3, 0.55), (3.36, 0.3, 0.5), (4.6, 0.24, 0.45), (7.9, 0.2, 0.5), (8.15, 0.18, 0.4), (12.3, 0.12, 0.3))]
    tile = L.plate(1250, 0.9, 12, 0.02, 5000, 0.2)
    out = np.zeros(N(2.2))
    at, gap, g = 0.01, U(0.17, 0.2), 1.0
    side = 0
    while gap > 0.012 and at < 1.6:
        push = L.tap(0.7, U(0.09, 0.2), 0.5)
        # Bowl and handle land on different parts of the wave, so they ring differently.
        tilt = [(f, t60 * U(0.7, 1), a * (abs(np.cos(1.9 * i / 2 + side)) + 0.12)) for i, (f, t60, a) in enumerate(metal)]
        L.put(out, L.unit(L.modal(push, tilt)), at, g)
        L.put(out, L.unit(L.modal(push[: N(0.05)], tile)), at, 0.55 * g)
        at += gap * U(0.8, 1.2)
        gap *= U(0.74, 0.88)
        g *= U(0.74, 0.95)
        side += 1.3
    slide = L.unit(L.modal(L.scrape(0.55, 1500, 9000, [(0, 0), (0.05, 1), (0.3, 0.4), (0.55, 0)], 900) * 0.02, metal))
    L.put(out, slide, max(0.1, at - 0.12), 0.09)
    for i in range(16):   # the last wobble
        L.put(out, L.click(0.04, 2600, 9000, 6, 0.014), at + 0.42 * (1 - 0.88**i) * 1.6, 0.13 * 0.87**i)
    return out


# Seats
def seat(k=0, creak=True, g=1.0):
    """A sprung cinema seat: a groan as the weight comes off, the pan swings up, hits its stop, bounces twice."""
    out = np.zeros(N(1.6))
    if creak:
        L.put(out, groan(0.3, 58, 150, 300, 1.2, 0.1), 0, 0.2)
        L.put(out, squeal(0.26, 300, 520, 850), 0.04, 0.07)
    for at, a in ((0.3, 1), (0.395, 0.34), (0.45, 0.15), (0.485, 0.07)):
        L.put(out, L.unit(L.strike(0.8, L.plate(96, 0.7, 24, 0.16, 330, 0.65), 5 + 2 * (a < 0.5), 0.35)), at, a)
        L.put(out, L.unit(L.strike(0.5, L.bar(318, 6, 0.24, 1700, 0.35), 1.2, 0.4)), at + 0.002, 0.34 * a)
        L.put(out, L.unit(L.low(L.noise(0.1), 420) * np.exp(-T(0.1) * 50)), at, 0.35 * a)
    spring = L.modal(L.tap(1.2, 0.4, 0.4), [(f, 0.35, 1 / (i + 1)) for i, f in enumerate((143, 211, 288, 371, 463, 559))])
    L.put(out, L.unit(spring), 0.3, 0.14)
    return out * g


def seat_down(k):
    return lay(1.3, (0, groan(0.5, 140, 52, 300, 0.9, 0.1), 0.35), (0.1, squeal(0.32, 420, 280, 850), 0.09), (0.42, panel(112, 1, 0.5, 13, 0.12), 0.6), (0.36, L.unit(L.cloth(0.5, [(0, 0), (0.1, 1), (0.5, 0)], 0.7)), 0.4))


def seat_creak(k):
    a, b = ((42, 78), (96, 50), (30, 44), (120, 170))[k % 4]
    return lay(1.0, (0, groan(U(0.45, 0.8), a, b, U(250, 380), 1.0, 0.09), 1), (0.1, L.unit(L.stick(0.4, lambda t: 2.2 * a, L.bar(610, 5, 0.06, 2500), 0.05, 0.3, lambda t: np.sin(np.pi * t / 0.4) ** 2)), 0.14))


# Electricity
def switch(k):
    a = L.unit(L.strike(0.2, L.plate(410, 0.6, 18, 0.028, 1600, 0.25), 0.5, 0.5))
    return lay(0.3, (0, L.click(0.03, 1800, 6000, 7, 0.005), 0.25), (0.024, a, 1), (0.026, L.click(0.05, 1500, 7500, 10, 0.012), 0.6))


def relay(size=1.0):
    return lay(0.5, (0, L.unit(L.strike(0.4, L.plate(128 * size, 0.6, 22, 0.13, 420, 0.5), 2.2, 0.5)), 1), (0.003, L.click(0.06, 1200, 6500, 10, 0.014), 0.4), (0.021, L.unit(L.strike(0.2, L.bar(720 * size, 4, 0.08, 3000), 0.5, 0.4)), 0.3))


def mains(sec, f=120.0, buzz=0.3):
    """Iron at twice the mains, with the burr of a loose lamination."""
    t = T(sec)
    p = L.TAU * f * t
    x = np.sin(p) + 0.6 * np.sin(2 * p + 1) + 0.4 * np.sin(3 * p + 2) + 0.24 * np.sin(4 * p) + 0.2 * np.sin(5 * p + 0.6) + 0.12 * np.sin(7 * p)
    teeth = np.maximum(0, np.sin(p + 0.4)) ** 14
    return x * 0.4 + buzz * L.band(teeth * (1 + 0.5 * L.noise(sec)), 900, 7000)


def breaker(k):
    """A big lever in a steel box, and the hum it was holding up."""
    hum = mains(0.6) * L.ease(0.6, (0, 0), (0.03, 1), (0.34, 1), (0.36, 0), (0.6, 0))
    box = L.unit(L.strike(1.4, L.plate(74, 0.55, 44, 0.42, 520, 0.5), 2.6, 0.5))
    return lay(2.0, (0, L.unit(hum), 0.1), (0.05, L.unit(L.stick(0.26, lambda t: 60 + 260 * t, L.loose_modes(500, 3000, 10, 0.02), 0.1, 0.4)), 0.24), (0.35, box, 1), (0.352, relay(0.8), 0.7),
               (0.36, L.click(0.09, 1500, 9000, 14, 0.03), 0.35), (0.44, box, 0.13))


def lights_die(k):
    """The breaker, then bank after bank going out, each further off, and the ballasts sagging behind them."""
    out = np.zeros(N(6.2))
    L.put(out, hall(breaker(0), 0.28, 1.0, tail=1.6, dark=2600), 0, 1.3)
    far = [(1.05, 1.0), (1.42, 0.86), (1.83, 0.7), (2.3, 0.55), (2.95, 0.42), (3.9, 0.3)]
    for i, (at, g) in enumerate(far):
        L.put(out, hall(relay(1.06 - 0.06 * i), 0.13 + 0.07 * i, 1.0 - 0.14 * i, tail=1.3, dark=5200 - 600 * i), at, g * 0.95)
        s = 0.55
        t = T(s)
        f = 120 * (1 - 0.32 * (t / s) ** 1.5)
        p = L.TAU * np.cumsum(f) / L.SR
        sag = sum(np.sin(q * p + q) / q**0.8 for q in (1, 2, 3, 4, 5, 7, 9)) * np.exp(-t * 7)
        L.put(out, L.unit(sag), at, 0.09 * g)
        for _ in range(int(U(2, 6))):   # tubes ticking as they cool
            L.put(out, L.click(0.04, 3200, 9000, 5, 0.008), at + U(0.2, 1.7), U(0.01, 0.045))
    return out


def torch(k):
    a = L.unit(L.strike(0.12, L.loose_modes(1500, 7200, 12, 0.014, 0.2), 0.3, 0.5))
    b = L.unit(L.strike(0.12, L.bar(980, 4, 0.05, 4000), 0.5, 0.3))
    return lay(0.2, (0, a, 0.45), (0.034 if k == 0 else 0.022, a, 1), (0.034 if k == 0 else 0.022, b, 0.35))


# The projector
def chatter(turn, sec, close=1.0):
    """What a 35 mm gate does 24 times a second: claw in, pull, claw out, and the loop of film slapping after it."""
    out = np.zeros(N(sec))
    n = len(turn)
    parts = {
        "claw": [L.unit(L.strike(0.05, L.loose_modes(900, 5200, 14, 0.009, 0.3), 0.35, 0.6)) for _ in range(6)],
        "pull": [L.unit(L.band(L.noise(0.02), 1500, 8000, 1) * L.ease(0.02, (0, 0), (0.004, 1), (0.02, 0))) for _ in range(8)],
        "out": [L.unit(L.strike(0.04, L.loose_modes(1600, 7500, 10, 0.006), 0.2, 0.6)) for _ in range(6)],
        "slap": [L.unit(L.strike(0.05, L.plate(260, 0.4, 14, 0.02, 900, 0.3), 1.2, 0.5)) for _ in range(6)],
    }
    speed = np.gradient(turn) * L.SR
    for name, phase, g in (("claw", 0.0, 1.0), ("pull", 0.09, 0.5), ("out", 0.31, 0.55), ("slap", 0.52, 0.42), ("claw", 0.72, 0.2)):
        frame = np.floor(turn - phase)
        hits = np.nonzero(np.diff(frame, prepend=frame[0]) > 0)[0]
        for i, h in enumerate(hits):
            v = min(1.0, speed[min(h, n - 1)] / 24)
            b = parts[name][L.rng.integers(0, len(parts[name]))]
            # Sprockets have a rhythm of their own over the frames.
            w = g * v**0.8 * U(0.72, 1.1) * (1.22 if i % 4 == 0 else 1) * close
            L.put(out, b, h / L.SR + U(-0.0006, 0.0006), w)
    return out


def motor(turn, amp):
    p = L.TAU * turn
    x = np.sin(2 * p) + 0.7 * np.sin(4 * p + 1) + 0.5 * np.sin(7 * p + 2) + 0.35 * np.sin(12 * p) + 0.3 * np.sin(17 * p + 0.5)
    x += 0.6 * L.band(L.rng.standard_normal(len(turn)), 180, 900, 1) * (0.7 + 0.3 * np.sin(p))
    return x * amp


def projector_start(k):
    sec = 4.6
    t = T(sec)
    speed = 24 * np.clip((t - 0.32) / 1.5, 0, 1) ** 0.65 * (1 - 0.05 * np.exp(-np.maximum(0, t - 1.9) * 3) * (t > 1.9))
    turn = np.cumsum(speed) / L.SR
    x = L.unit(chatter(turn, sec)) * 0.75 + L.unit(motor(turn, (speed / 24) ** 1.2)) * 0.2
    x += L.unit(L.band(L.noise(sec), 250, 2400, 1) * (speed / 24) ** 2) * 0.12
    x = lay(sec, (0, x, 1), (0.02, relay(1.3), 0.55), (0.3, relay(1.9), 0.3), (2.25, relay(1.1), 0.6), (2.27, L.unit(L.band(L.noise(0.35), 1500, 9000) * np.exp(-T(0.35) * 14)), 0.2))
    return x * L.ease(sec, (0, 1), (4.0, 1), (4.6, 0))


def projector_stop(k):
    sec = 4.4
    t = T(sec)
    speed = 24 * np.exp(-np.maximum(0, t - 0.35) * 1.15) * (t < 3.7)
    speed = np.where(speed < 1.2, 0, speed)
    turn = np.cumsum(speed) / L.SR
    x = L.unit(chatter(turn, sec)) * 0.75 + L.unit(motor(turn, (speed / 24) ** 1.1)) * 0.22
    # The tail of the film flaps round on the reel until that stops as well.
    flap = np.zeros(N(sec))
    at, gap, g = 0.5, 0.16, 1.0
    while at < 4.1:
        L.put(flap, L.unit(L.strike(0.08, L.plate(330, 0.25, 16, 0.025, 1300, 0.2), 0.8, 0.7)), at, g)
        at += gap
        gap *= 1.13
        g *= 0.9
    return lay(sec, (0, x, 1), (0.3, relay(1.2), 0.6), (0, flap, 0.4))


# The photo booth
def flash(k):
    """A capacitor dumped through a xenon tube, then the whine of it filling up again."""
    pop = L.unit(L.strike(0.25, L.plate(150, 0.6, 20, 0.05, 700, 0.3), 0.7, 0.6))
    gas = L.unit(L.band(L.noise(0.09), 1200, 12000, 1) * np.exp(-T(0.09) * 95))
    t = T(1.8)
    f = 1500 + 5200 * (1 - np.exp(-t * 1.5))
    p = L.TAU * np.cumsum(f * (1 + 0.002 * L.S.low(L.noise(1.8), 30))) / L.SR
    whine = (np.sin(p + 0.8 * np.sin(L.TAU * 120 * t)) + 0.3 * np.sin(2 * p) + 0.35 * np.sin(p / 2 + np.sin(L.TAU * 120 * t))) * L.ease(1.8, (0, 0), (0.12, 1), (1.0, 0.5), (1.8, 0)) * (0.6 + 0.4 * np.maximum(0, np.sin(L.TAU * 60 * t)) ** 3) * (1 + 0.25 * L.noise(1.8))
    return lay(1.95, (0, pop, 0.9), (0, gas, 0.8), (0.001, L.click(0.05, 2000, 9000, 10, 0.01), 0.5), (0.05, L.unit(whine), 0.035))


def booth_machine(k):
    """Behind the panel an arm carries wet paper from tank to tank."""
    sec = 7.0
    t = T(sec)
    gear = np.cumsum(9.5 + 1.2 * np.sin(L.TAU * 0.4 * t)) / L.SR
    teeth = np.zeros(N(sec))
    for h in np.nonzero(np.diff(np.floor(gear * 4)) > 0)[0]:
        L.put(teeth, L.click(0.03, 700, 4200, 7, 0.007), h / L.SR, U(0.3, 1))
    run = L.unit(motor(gear * 1.3, 1)) * 0.3 + L.unit(teeth) * 0.42
    run *= L.ease(sec, (0, 0), (0.25, 1), (1.6, 1), (1.75, 0.08), (2.3, 0.08), (2.5, 1), (4.0, 1), (4.15, 0.08), (4.6, 0.08), (4.8, 1), (6.3, 1), (6.6, 0), (7, 0))
    out = lay(sec, (0, run, 0.8), (0.02, relay(1.1), 0.6))
    for at in (1.68, 4.08, 6.42):
        L.put(out, panel(140, 1, 0.5, 4, 0.12), at, 0.7)
        L.put(out, L.unit(L.strike(0.5, L.bar(520, 5, 0.2, 2500), 0.8, 0.4)), at + 0.01, 0.25)
    for at in (2.0, 4.35):
        L.put(out, L.unit(L.squelch(0.5, [(0, 0), (0.08, 1), (0.5, 0)], 1.7, 46)), at, 0.3)
    return out


def print_drop(k):
    return lay(1.1, (0, L.unit(L.scrape(0.34, 900, 6500, [(0, 0), (0.05, 0.6), (0.3, 1), (0.34, 0)], 700)), 0.4), (0.36, L.unit(L.strike(0.3, L.plate(330, 0.3, 18, 0.04, 1400, 0.2), 0.6, 0.7)), 1), (0.41, L.unit(L.strike(0.2, L.plate(420, 0.3, 14, 0.03, 1600, 0.2), 0.5, 0.7)), 0.4), (0.362, L.unit(L.strike(0.5, L.plate(210, 0.8, 18, 0.22, 1300, 0.4), 0.8, 0.3)), 0.3))


# Metal and paper
def keys(k):
    bank = [L.unit(L.strike(0.45, L.bar(U(1500, 3300), 5, 0.24, 9000, 0.1), U(0.08, 0.2), 0.5)) for _ in range(12)]
    out = np.zeros(N(1.3))
    for burst in ((0.0, 9, 0.16), (U(0.25, 0.4), 11, 0.24), (U(0.6, 0.75), 4, 0.2))[: 2 + k % 2]:
        at, count, long = burst
        for _ in range(count):
            L.put(out, bank[L.rng.integers(0, 12)], at + long * L.rng.beta(1.2, 2), U(0.15, 1) ** 1.4)
    return out


def paper_noise(sec, points, stiff=1.0):
    """Crackle: a sheet buckling from one shape to another, many small times."""
    out = 0.16 * L.unit(L.band(L.noise(sec), 1800, 11000, 1) * L.ease(sec, *points))
    e = L.ease(sec, *points)
    count = int(170 * sec * stiff)
    for at in L.rng.uniform(0, sec - 0.02, count):
        n = N(U(0.0008, 0.006))
        g = L.rng.standard_normal(n) * np.hanning(n)
        g = np.convolve(g, np.ones(int(U(1, 5))) / 3, "same")
        L.put(out, g, at, e[N(at)] * U(0.05, 1) ** 2.2)
    return L.high(out, 480 / stiff, 1)


def paper(k):
    long = U(0.45, 0.75)
    return paper_noise(long, [(0, 0), (0.06, 1), (long * 0.4, 0.35), (long * 0.6, 0.8), (long, 0)], 1.1)


def page(k):
    """A stiff ledger page: lifted, bent over, laid flat with the heel of the hand."""
    lift = paper_noise(0.3, [(0, 0), (0.08, 0.5), (0.3, 0.2)], 0.8)
    over = L.unit(L.whoosh(0.34, 300, 2800, [(0, 0), (0.2, 1), (0.34, 0)]))
    return lay(1.15, (0, L.unit(lift), 0.45), (0.2, over, 0.42), (0.3, L.unit(paper_noise(0.28, [(0, 0), (0.12, 1), (0.28, 0)], 0.7)), 0.7), (0.5 + U(-0.03, 0.03), L.unit(L.low(L.noise(0.12), 700) * np.exp(-T(0.12) * 45)), 0.6),
               (0.6, L.unit(L.cloth(0.4, [(0, 0), (0.12, 1), (0.4, 0)], 1.5)), 0.13))


def ring_down(k):
    """One ring, off a finger and onto a wooden table. It lands on its edge, tips, and rolls itself flat."""
    size = (1.0, 1.17, 0.88, 1.06)[k % 4]
    gold = [(2650 * size * q * (1 + s), life, a) for q, life, a in ((1, 0.32, 1), (2.83, 0.2, 0.5), (5.42, 0.09, 0.2)) for s in (-0.004, 0.0035)]
    wood = L.plate(172, 0.5, 26, 0.07, 650, 0.45)
    out = np.zeros(N(1.9))
    # Skin first. It does not want to come over the knuckle.
    L.put(out, L.unit(L.scrape(0.5, 1300, 6500, [(0, 0), (0.2, 0.7), (0.42, 1), (0.5, 0)], 420, 0.5)), 0, 0.045)
    at = 0.62
    hit = L.tap(0.6, 0.22, 0.4)
    L.put(out, L.unit(L.modal(hit, gold)), at, 0.55)
    L.put(out, L.unit(L.modal(L.tap(0.4, 0.8, 0.3), wood)), at, 0.8)
    at += U(0.07, 0.1)
    gap, g = U(0.052, 0.066), 0.4
    while gap > 0.008:
        L.put(out, L.unit(L.modal(L.tap(0.3, 0.2, 0.4), gold)), at, 0.4 * g)
        L.put(out, L.unit(L.modal(L.tap(0.15, 0.6, 0.3), wood)), at, 0.55 * g)
        at += gap
        gap *= 0.86
        g *= 0.88
    return out


def rings(k):
    """All of them. She is not in a hurry."""
    out = np.zeros(N(17.5))
    for i, (at, g) in enumerate(((0.2, 0.9), (4.4, 0.8), (8.1, 0.85), (13.6, 1.0))):
        L.put(out, ring_down(i), at, g)
    for at in (2.6, 6.9, 11.2, 12.1):   # the finger, turning the next one
        L.put(out, L.unit(L.scrape(0.7, 1200, 5200, [(0, 0), (0.3, 1), (0.7, 0)], 300, 0.5)), at, 0.022)
    return out


def approach(k):
    """Somebody comes in out of the rain, walks toward you on terrazzo, and stops."""
    out = np.zeros(N(8.6))
    at, gap = 0.1, 0.62
    count = 11
    for i in range(count):
        near = (i / (count - 1)) ** 1.6
        x = steps.step("terrazzo", True, i % 6)
        dark = 1500 + 11000 * near
        y = hall(L.low(x, dark, 1), 0.75 - 0.5 * near, 0.25 + 0.75 * near, "kitchen", 0.8, dark)
        L.put(out, y, at, 0.16 + 0.84 * near)
        gap = 0.6 + 0.03 * i * (i > 6) + U(-0.02, 0.02)
        at += gap
    L.put(out, steps.step("terrazzo", True, 2), at + 0.05, 0.4)   # the other foot, brought up beside it
    for i in range(7):
        L.put(out, L.bubble(U(900, 2300), U(0.004, 0.009), 0.25), at + 0.7 + 0.12 * i + U(0, 0.1), U(0.04, 0.12) * 0.86**i)
    return out


# Olive
def mew(sec=0.52, base=560, top=880, g=1.0):
    """A small cat asking. Folds, a mouth that opens and shuts, and some air."""
    t = T(sec)
    u = t / sec
    f = base + (top - base) * np.sin(np.pi * u**0.62) ** 0.9 - 70 * u**3
    f = f * (1 + 0.010 * np.sin(L.TAU * 7.5 * t + 1) * u + 0.006 * np.interp(t, np.linspace(0, sec, 24), L.rng.normal(0, 1, 24)))
    p = np.cumsum(f) / L.SR
    src = np.zeros(len(t))
    for q in range(1, 22):
        src += np.sin(L.TAU * q * p + 0.3 * q) / q**0.95 * (f * q < 17000)
    src += 0.12 * L.noise(sec) * (0.4 + 0.6 * ((p % 1) < 0.5))
    # ee, ah, oo
    mouth = np.interp(u, [0, 0.25, 0.55, 1], [0, 0.8, 1, 0.15])
    y = L.S.moving(np.pad(src, 512), lambda q, s: sum(a * np.exp(-0.5 * ((q - c0 - (c1 - c0) * np.interp(s - 512 / L.SR, t, mouth)) / w) ** 2) for c0, c1, w, a in
                   ((750, 1500, 330, 1.0), (3300, 2500, 520, 0.62), (5200, 4700, 800, 0.3), (8600, 8600, 1500, 0.08))) + 0.012, 512)[512:-512]
    return L.unit(y * L.ease(sec, (0, 0), (0.05, 0.75), (sec * 0.45, 1), (sec * 0.8, 0.5), (sec, 0))) * g


def cat_mews(k):
    return lay(1.75, (0, mew(0.56, 540, 850), 0.95), (0.92, mew(0.44, 610, 960), 0.85))


def purr_loop(k):
    """Twenty-five flutters a second, breathing in and out."""
    sec = 7.0
    out = np.zeros(N(sec) + N(0.2))
    t = 0.0
    while t < sec:
        breath = (t % 1.75) / 1.75
        inn = breath < 0.45
        loud = (np.sin(np.pi * breath / 0.45) ** 0.6 if inn else 0.85 * np.sin(np.pi * (breath - 0.45) / 0.55) ** 0.6)
        if loud > 0.05:
            b = L.strike(0.07, [(U(68, 86), 0.05, 0.7), (U(150, 190), 0.035, 0.7), (U(310, 380), 0.02, 0.9), (U(620, 900), 0.012, 1.0), (U(1500, 2400), 0.007, 0.7)], 0.8, 1.2)
            L.put(out, L.unit(b), t, loud * U(0.75, 1.1))
        t += (1 / 26.5 if inn else 1 / 23.5) * U(0.97, 1.03)
    e = np.array([0.5 + 0.5 * np.sin(L.TAU * x / 1.75) for x in T(sec)])
    y = L.fold(out, sec)[0] + 0.012 * L.shape(L.ring_noise(sec, L.hump(700, 1.0), 1), L.bp(250, 2500))[0] * e
    return y


def cat_land(k):
    soft = lambda g: L.unit(L.low(L.noise(0.12), 260) * np.exp(-T(0.12) * 46)) * g
    return lay(0.6, (0, soft(0.6), 1), (0.045, soft(0.9), 1), (0.05, panel(120, 1, 0.3, 14, 0.09), 0.5), (0.1, soft(0.4), 1), (0.02, L.unit(L.cloth(0.2, [(0, 0), (0.05, 1), (0.2, 0)], 1.2)), 0.09), (0.047, L.click(0.03, 2600, 7000, 6, 0.004), 0.06))


# The cake van
def horn(note, sec, volts, wet=0.5):
    """An electric diaphragm: contacts opening and closing, a steel disc, a trumpet full of rain."""
    t = T(sec)
    v = np.asarray(volts(t))
    f = L.S.hz(note) * (0.86 + 0.14 * v) * (1 - 0.09 * np.exp(-t / 0.03)) * (1 + 0.004 * np.interp(t, np.linspace(0, sec, int(sec * 40) + 2), L.rng.normal(0, 1, int(sec * 40) + 2)))
    p = np.cumsum(f) / L.SR
    skip = np.clip(L.low(L.noise(sec), 26) * 16 * (1.05 - v) + 1.05, 0.1, 1)
    # The disc snaps toward the coil and springs back, which is not a sine.
    q = p % 1
    x = np.where(q < 0.34, np.abs(np.sin(np.pi * q / 0.34)) ** 1.5, -0.28 * np.sin(np.pi * (q - 0.34) / 0.66)) * skip
    x = np.diff(x, prepend=0) * 26 + 0.25 * x
    x += 0.25 * L.noise(sec) * (q < 0.12) * (0.4 + (1 - v))
    y = L.modal(x * 0.03, [(1180, 0.012, 1), (1730, 0.01, 0.9), (2480, 0.009, 0.8), (3420, 0.007, 0.5), (620, 0.012, 0.35), (5200, 0.005, 0.5), (4300, 0.005, 0.5)])
    gargle = 1 - wet * 0.45 * np.clip(L.low(L.noise(sec), 34) * 11, 0, 1)
    return L.unit(np.tanh(L.unit(y) * 1.6)) * gargle * np.minimum(1, t / 0.012) * np.minimum(1, (sec - t) / 0.03) * (0.35 + 0.65 * v)


def birthday(k):
    """G G A G C, on a battery that will not last the night."""
    sec = 5.6
    out = np.zeros(N(sec))
    sag = 0.80 - 0.12 * k
    for i, (note, at, long) in enumerate(((67, 0.12, 0.42), (67, 0.68, 0.2), (69, 0.98, 0.68), (67, 1.78, 0.66), (72, 2.6, 1.9 + 0.5 * k))):
        level = sag - 0.05 * i
        fade = 0.62 if i == 4 else 0.12
        x = horn(note, long, lambda t, l=level, d=fade, q=long: np.clip(l - d * (t / q) ** 1.6 + 0.02 * np.sin(31 * t), 0.05, 1))
        L.put(out, x, at, 1)
        L.put(out, L.click(0.04, 900, 5000, 8, 0.01), at - 0.008, 0.16)
        L.put(out, L.click(0.04, 900, 5000, 8, 0.01), at + long, 0.1)
    for _ in range(26):
        L.put(out, L.drop(0.8), U(0, sec - 0.1), U(0.01, 0.05))
    return out


def horn_die(k):
    """It tries again and only gets as far as a click and a groan."""
    x = horn(67, 0.9, lambda t: np.clip(0.42 - 0.4 * (t / 0.9), 0.02, 1), 0.8)
    return lay(1.6, (0, L.click(0.05, 700, 4500, 9, 0.012), 0.3), (0.02, x, 1), (1.0, L.click(0.05, 700, 4500, 9, 0.012), 0.22), (1.22, L.click(0.05, 700, 4500, 9, 0.012), 0.14))


# The building
def pipe_knock(k):
    """Water stops somewhere and the pipe says so all the way down."""
    f = (186, 158, 223)[k % 3]
    modes = L.bar(f, 8, 0.75, 1500, 0.45, 0.02, 0.006)
    out = np.zeros(N(2.6))
    at, g = 0.0, 1.0
    for i in range((3, 2, 4)[k % 3]):
        L.put(out, L.unit(L.strike(1.8, modes, U(1.0, 1.9), 0.25)), at, g)
        L.put(out, L.unit(L.strike(0.5, L.plate(92, 0.6, 14, 0.12, 300), 4, 0.3)), at + 0.003, 0.4 * g)
        at += (0.31, 0.44, 0.19)[k % 3] * U(0.9, 1.15)
        g *= 0.62
    return hall(out, 0.35, 0.8, "cinema", 1.4, 2600)


def seat_far(k):
    return hall(seat(k, k == 1), 1.0, 0.06, "hall", 2.6, 2600)


def door_settle(k):
    x = lay(1.6, (0, L.latch(1.2), 0.3), (0.02, panel(70, 1, 0.9, 10, 0.3), 1), (0.3, groan(0.7, 34, 18, 230), 0.22), (0.95, panel(82, 1, 0.5, 12, 0.2), 0.22))
    return hall(x, 0.4, 0.6, "cinema", 1.5, 1700)


def skylight(k):
    """Rain crossing a skylight in the wind. For a second and a half it walks."""
    out = np.zeros(N(5.0))
    glass = L.plate(240, 0.7, 26, 0.05, 1500, 0.3)
    for i in range(8):
        at = 0.25 + 0.52 * i + U(-0.03, 0.03)
        g = np.sin(np.pi * (i + 0.8) / 8.8)
        for _ in range(int(U(14, 26))):
            L.put(out, L.unit(L.strike(0.08, glass, U(0.2, 0.7), 0.5)), at + abs(L.rng.normal(0, 0.035)), g * U(0.05, 0.6) ** 1.3)
    for _ in range(260):
        L.put(out, L.unit(L.strike(0.05, glass[::3], U(0.2, 0.5), 0.5)), U(0, 4.8), U(0.01, 0.06))
    return hall(out, 0.22, 0.9, "cinema", 1.0, 3400)


def reel_stop(k):
    """A reel left turning: a tick for every spoke, further and further apart, and then not."""
    out = np.zeros(N(6.4))
    at, gap = 0.05, 0.085
    while gap < 1.1 and at < 5.6:
        g = 0.4 + 0.6 * min(1, 0.12 / gap)
        L.put(out, L.unit(L.strike(0.25, L.bar(860, 5, 0.09, 3200, 0.25), 0.4, 0.4)), at, 0.7 * g * U(0.8, 1.1))
        L.put(out, L.click(0.03, 1500, 5000, 7, 0.006), at, 0.5 * g)
        at += gap * U(0.97, 1.03)
        gap *= 1.105
    L.put(out, L.unit(L.strike(0.3, L.bar(860, 5, 0.09, 3200, 0.25), 0.8, 0.4)), at - gap * 0.45, 0.16)   # rocks back
    return hall(out, 0.35, 0.65, "booth", 0.6, 7000)


def settle(k):
    """Old timber letting go of the day's heat."""
    x = lay(0.9, (0, L.unit(L.strike(0.5, L.plate((140, 176, 118)[k % 3], 0.3, 26, 0.09, 800, 0.35), 0.9, 0.6)), 1), (U(0.09, 0.2), L.unit(L.strike(0.4, L.plate(210, 0.3, 20, 0.07, 900, 0.35), 0.7, 0.6)), 0.35), (0.02, groan(0.35, 24, 16, 260), 0.12))
    return hall(x, 0.22, 1.0, "cinema", 0.9, 3000)


def curtain(k):
    """Two hundred pounds of velvet, moved by air from a door."""
    x = L.cloth(3.4, [(0, 0), (0.9, 1), (1.7, 0.35), (2.4, 0.6), (3.4, 0)], 0.42)
    y = lay(3.6, (0, L.unit(x), 1))
    for at in (0.8, 1.05, 2.3):
        L.put(y, links(0.3, lambda t: 22, lambda t: 0.6, 2300), at, 0.035)
    return hall(y, 0.45, 0.6, "cinema", 0.8, 3000)


def chain_stir(k):
    x = lay(1.6, (0, links(0.7, lambda t: 5 + 46 * np.exp(-((t - 0.2) / 0.12) ** 2), lambda t: np.exp(-((t - 0.22) / 0.25) ** 2) + 0.1, 1250), 1), (0.22, L.unit(L.strike(0.7, L.bar(196, 6, 0.4, 1300, 0.4), 2.4, 0.3)), 0.35))
    return hall(x, 0.3, 0.75, "cinema", 0.8, 5000)


def glass_crunch(k):
    out = np.zeros(N(0.7))
    for _ in range(70):
        f = U(2600, 7600)
        L.put(out, L.unit(L.strike(0.12, [(f, 0.05, 1), (f * 1.63, 0.03, 0.6), (f * 2.4, 0.02, 0.4)], U(0.05, 0.15), 0.8)), 0.42 * L.rng.beta(1.3, 2.6), U(0.05, 1) ** 2.4)
    return lay(0.7, (0, out, 0.6), (0, L.unit(L.scrape(0.3, 1500, 9000, [(0, 0), (0.05, 1), (0.3, 0)], 900)), 0.3), (0, L.unit(L.low(L.noise(0.1), 260) * np.exp(-T(0.1) * 50)), 0.3))


def tape_flap(k):
    return paper_noise(0.7, [(0, 0), (0.05, 1), (0.2, 0.3), (0.3, 0.9), (0.45, 0.2), (0.7, 0)], 0.5)


SHOTS = {
    "phone_buzz": D(phone_buzz, "Phone rattling against a tin, two pulses", "[A phone rattles against a tin.]", 1, -10, 1.5),
    "phone_up": D(phone_up, "Phone picked up off the counter", None, 2, -20, 1),
    "phone_down": D(phone_down, "Phone put down on wood", None, 2, -17, 1),
    "spoon_skitter": D(spoon, "A spoon goes off the counter and skitters on tile", "[A spoon skitters across the tile.]", 3, -8, 1.8),
    "cutlery": D(lambda k: cutlery(0.7, 9), "Something metal nudged in a bowl or drawer", None, 2, -18, 1),
    "seat_b14": D(seat, "Seat B14 springs up", "[A seat springs up.]", 1, -7, 3.0),
    "seat_down": D(seat_down, "A seat pushed down and sat in", None, 1, -13),
    "seat_creak": D(seat_creak, "Old seats creaking", None, 4, -17),
    "switch_light": D(switch, "Bakelite light switch", None, 2, -15, 1.2),
    "breaker": D(breaker, "Breaker lever thrown in a steel box", "[A breaker drops.]", 1, -6, 2.5),
    "lights_die": D(lights_die, "Breaker, then six banks of lights going out, each further off", "[The breaker drops. The lights go out, one bank after another.]", 1, -5, 4.0),
    "torch_on": D(lambda k: torch(0), "Torch clicked on", None, 1, -19, 1),
    "torch_off": D(lambda k: torch(1), "Torch clicked off", None, 1, -20, 1),
    "projector_start": D(projector_start, "Projector motor winds up, film catches, lamp strikes", "[A projector starts.]", 1, -10, 2.5),
    "projector_stop": D(projector_stop, "Projector runs down, tail of film flapping", "[The projector runs down.]", 1, -10, 2.5),
    "booth_flash": D(flash, "Photo booth flash and recharge whine", "[A flash goes off.]", 2, -10, 2),
    "booth_mechanism": D(booth_machine, "Photo booth arm working behind the panel, 7 s", "[The photo booth is working.]", 1, -13, 2),
    "print_drop": D(print_drop, "A photo strip drops into the slot", "[Something drops into the slot.]", 1, -13, 1.5),
    "keys": D(keys, "Bunch of keys", None, 3, -16, 1.2),
    "paper": D(paper, "Loose sheet handled", None, 4, -21, 1),
    "page_turn": D(page, "Payroll book page turned", None, 4, -19, 1),
    "ring_down": D(ring_down, "One ring slid off a finger and put on wood", "[A ring, set down on wood.]", 4, -14, 1.5),
    "rings": D(rings, "Four rings, one at a time, 17 s", "[Rings, taken off one at a time.]", 1, -13, 2.0),
    "steps_approach": D(approach, "Rain-soaked footsteps come closer, and stop", "[Wet footsteps come closer. They stop.]", 1, -10, 3.0),
    "cat_mews": D(cat_mews, "Olive: two high mews", "[Two high little mews.]", 1, -12, 1.5),
    "cat_mew": D(lambda k: mew(U(0.4, 0.6), U(520, 640), U(820, 980)), "Olive: one mew", "[Olive mews.]", 3, -13, 1.5),
    "cat_land": D(cat_land, "Olive lands on the floor", None, 2, -20, 1.2),
    "horn_birthday": D(birthday, "Van horn, first five notes of Happy Birthday, wet and tired", "[A van horn plays five notes of Happy Birthday.]", 2, -7, 3.0),
    "horn_die": D(horn_die, "The horn tries once more and fails", "[The horn tries again. It can’t.]", 1, -11, 2.5),
    "glass_crunch": D(glass_crunch, "Broken van glass under a shoe", None, 3, -17, 1.2),
    "tape_flap": D(tape_flap, "Police tape snapping in the wind", None, 3, -21, 1.5),
    "dread_pipe": D(pipe_knock, "Pipe knock travelling down the stairwell", "[A pipe knocks in the wall.]", 3, -17, 4, "dread"),
    "dread_seat": D(seat_far, "A seat springing up far away in the house", "[A seat springs up, somewhere below.]", 2, -19, 5, "dread"),
    "dread_door": D(door_settle, "A door settling into its frame", "[A door settles somewhere in the building.]", 1, -18, 4, "dread"),
    "dread_skylight": D(skylight, "Rain crossing a skylight like footsteps", "[Rain crosses the skylight.]", 1, -22, 4, "dread"),
    "dread_reel": D(reel_stop, "A reel ticking to a stop", "[A reel ticks to a stop.]", 1, -19, 3, "dread"),
    "dread_settle": D(settle, "Timber ticking as the building cools", None, 3, -23, 4, "dread"),
    "dread_curtain": D(curtain, "The house curtain moving its weight", "[The curtain moves.]", 1, -24, 5, "dread"),
    "dread_chain": D(chain_stir, "The passage chain stirring once", "[A chain shifts.]", 1, -21, 2.5, "dread"),
}
