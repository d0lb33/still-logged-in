"""Doors, drawers and locks."""
import numpy as np

import lab as L
from lab import N, U, T, lay


def panel(f, g=1.0, sec=1.1, width=7, life=0.3):
    """The leaf of a door hitting its frame: weight first, then the panel, then the frame."""
    a = L.unit(L.strike(sec, L.plate(f, 0.45, 34, life, 230, 0.75), width, 0.4))
    b = L.unit(L.low(L.noise(0.3), 170) * np.exp(-T(0.3) * 22))
    c = L.unit(L.strike(0.3, L.plate(f * 3.1, 0.5, 26, 0.07, 700, 0.4), width * 0.35, 0.5))
    return lay(sec, (0, a, g), (0, b, 0.55 * g), (0.002, c, 0.3 * g))


def pane(sec=0.7, count=5, spread=0.16, f=520):
    """Loose glass buzzing in old putty."""
    modes = L.plate(f, 0.7, 22, 0.12, 2600, 0.25)
    out = np.zeros(N(sec))
    at, g = 0.0, 1.0
    for _ in range(count):
        L.put(out, L.unit(L.strike(0.3, modes, U(0.25, 0.5), 0.6)), at, g)
        at += U(0.4, 1) * spread / count * 1.6
        g *= U(0.55, 0.8)
    return L.unit(out)


def groan(sec, a, b, body=190, g=0.6, jitter=0.16):
    """A hinge or swollen wood taking the strain."""
    modes = L.plate(body, 0.35, 26, 0.07, 900, 0.15)
    return L.unit(L.stick(sec, lambda t: a * (b / a) ** (t / sec), modes, jitter, 0.45, lambda t: np.sin(np.pi * min(1, t / sec)) ** g, 0.3))


def squeal(sec, a, b, body=700):
    modes = L.loose_modes(body, body * 5, 9, 0.03, 0.3)
    return L.unit(L.stick(sec, lambda t: a + (b - a) * np.sin(np.pi * 0.62 * t / sec) + 14 * np.sin(23 * t), modes, 0.035, 0.22, lambda t: np.sin(np.pi * t / sec) ** 1.3, 0.2))


def front_stuck(k):
    out = lay(1.1, (0.02, panel(74, 1, 0.8, 6), 0.7), (0.03, pane(0.6, 6, 0.3), 0.34), (0.0, L.latch(1.2), 0.25))
    for at, g in ((0.2, 0.5), (0.34, 0.24)):
        L.put(out, panel(80, 1, 0.6, 5), at + U(-0.02, 0.02), g)
        L.put(out, pane(0.4, 4, 0.15), at + 0.01, 0.22 * g)
    return out


def front_open(k):
    # Lift, push. The swollen foot of the door drags on the sill, then all at once it doesn't.
    drag = L.scrape(0.75, 180, 2600, [(0, 0), (0.1, 0.4), (0.55, 1), (0.6, 0.25), (0.75, 0)], 500)
    sweep = L.scrape(1.1, 300, 3800, [(0, 0), (0.06, 1), (0.7, 0.45), (1.1, 0)], 420)
    return lay(2.9, (0.02, L.latch(1.3), 0.5), (0.22, groan(0.62, 22, 74, 150), 0.42), (0.2, L.unit(drag), 0.24),
               (0.8, panel(62, 1, 1.0, 5), 0.95), (0.81, pane(0.9, 9, 0.5), 0.4), (0.84, L.unit(sweep), 0.09),
               (1.0, groan(1.25, 92, 34, 260, 0.8), 0.2), (0.86, L.unit(L.whoosh(1.5, 60, 320, [(0, 0), (0.25, 1), (1.5, 0)])), 0.1),
               (2.32, panel(95, 1, 0.5, 9), 0.13))


def front_close(k):
    return lay(2.6, (0, groan(0.8, 38, 82, 260, 0.8), 0.16), (0.1, L.unit(L.whoosh(0.85, 60, 600, [(0, 0), (0.7, 1), (0.85, 0)])), 0.16),
               (0.78, L.unit(L.scrape(0.16, 250, 3000, [(0, 0), (0.1, 1), (0.16, 0)], 600)), 0.25), (0.93, panel(54, 1, 1.4, 8, 0.42), 1),
               (0.94, pane(0.9, 8, 0.45), 0.4), (0.965, L.latch(1.4), 0.42), (1.16, panel(60, 1, 0.8, 9), 0.17))


def bar_push(k):
    """Brass, worn smooth. The bar goes in against its spring and two bolts come out of the floor and the head."""
    tube = L.unit(L.strike(0.9, L.bar(212, 7, 0.5, 1500, 0.4), 2.4, 0.3))
    spring = L.unit(L.stick(0.12, lambda t: 190 + 900 * t, L.loose_modes(1400, 5200, 8, 0.02), 0.05, 0.2))
    return lay(1.1, (0.01, L.click(0.05, 500, 3000, 9, 0.01), 0.3), (0.015, spring, 0.1), (0.1, tube, 0.62), (0.1, L.latch(1.7), 0.75), (0.128, L.latch(1.1), 0.5),
               (0.11, panel(92, 1, 0.5, 5), 0.35))


def bar_release(k):
    tube = L.unit(L.strike(0.8, L.bar(212, 7, 0.45, 1500, 0.4), 1.8, 0.4))
    return lay(0.9, (0.01, L.latch(1.5), 0.6), (0.02, tube, 0.55), (0.075, tube, 0.2), (0.12, tube, 0.09))


def swing(k):
    """Two leaves with felt along the edges. They pass each other a few times before they rest."""
    out = np.zeros(N(5.4))
    L.put(out, panel(88, 1, 0.5, 14), 0.02, 0.3)
    L.put(out, groan(0.9, 48, 105, 330, 1.1), 0.05, 0.13)
    at, g = 0.0, 1.0
    for i in range(6):
        long = 0.62 if i else 0.95
        L.put(out, L.unit(L.whoosh(long, 70, 380, [(0, 0), (long * 0.45, 1), (long, 0)])), at, 0.42 * g)
        L.put(out, L.unit(L.scrape(0.22, 300, 2400, [(0, 0), (0.05, 1), (0.1, 0.4), (0.14, 0.9), (0.22, 0)], 420, 0.2)), at + long * 0.36, 0.42 * g)
        if i:
            L.put(out, L.unit(L.low(L.noise(0.14), 200) * np.exp(-T(0.14) * 34)), at + long * 0.45, 0.32 * g)
            L.put(out, squeal(0.24, 240, 330), at + 0.12, 0.045 * g)
        at += long + 0.12
        g *= 0.62
    return out


def piezo(f, sec):
    """A small ceramic disc in a plastic box."""
    t = T(sec)
    e = np.minimum(1, t / 0.002) * np.minimum(1, (sec - t) / 0.004)
    x = np.sign(np.sin(L.TAU * f * t)) * 0.6 + np.sin(L.TAU * f * t)
    x += 0.5 * np.sin(3 * L.TAU * f * t + 0.6) + 0.22 * np.sin(5 * L.TAU * f * t) + 0.08 * L.noise(sec)
    return L.unit(L.high(x, 1200, 1) * e)


def card(k):
    return lay(0.16, (0, L.unit(L.strike(0.12, L.plate(620, 0.6, 18, 0.028, 2500, 0.3), 0.7, 0.4)), 1), (0.004, L.unit(L.strike(0.12, L.plate(240, 0.7, 9, 0.03, 700), 1.8, 0.2)), 0.5))


def card_dead(k):
    # Plastic on plastic. The reader wakes, thinks, and does not open. No light, no tone.
    return lay(0.95, (0, card(0), 1), (0.19, L.click(0.03, 2600, 7000, 5, 0.006), 0.13), (0.52, L.unit(L.strike(0.2, L.loose_modes(320, 2400, 8, 0.02, 0.6), 1.4, 0.3)), 0.16))


def card_accept(k):
    bolt = L.unit(L.strike(0.5, L.bar(410, 6, 0.16, 1500, 0.4), 1.1, 0.5))
    buzz = L.unit(L.stick(0.42, lambda t: 120, L.loose_modes(300, 2600, 9, 0.02, 0.4), 0.01, 0.6, lambda t: min(1, t * 30), 0.1))
    return lay(1.25, (0, card(0), 0.8), (0.15, piezo(2090, 0.07), 0.2), (0.25, piezo(2790, 0.11), 0.2), (0.4, bolt, 0.7), (0.41, L.latch(1.3), 0.55), (0.43, buzz, 0.14), (0.86, L.latch(1.1), 0.3))


def knob(sec=0.26):
    return lay(sec, (0, L.unit(L.stick(0.09, lambda t: 130 + 600 * t, L.loose_modes(900, 4200, 9, 0.014), 0.1, 0.25)), 0.35), (0.09, L.latch(0.95), 0.9))


def office_open(k):
    return lay(1.7, (0, knob(), 0.75), (0.2, panel(118, 1, 0.5, 6), 0.32), (0.26, squeal(0.75, 170, 300, 620), 0.085), (0.24, groan(1.0, 56, 28, 340, 0.9), 0.17),
               (0.22, L.unit(L.whoosh(0.9, 90, 300, [(0, 0), (0.2, 1), (0.9, 0)])), 0.05))


def office_close(k):
    return lay(1.3, (0, groan(0.45, 30, 62, 340), 0.1), (0.42, panel(112, 1, 0.7, 5, 0.2), 0.9), (0.445, L.latch(1.0), 0.7), (0.43, pane(0.4, 5, 0.18, 760), 0.13))


def shoulder():
    """Coat, bone and a door that has swollen with rain."""
    coat = L.unit(L.cloth(0.28, [(0, 0), (0.05, 1), (0.28, 0)], 0.8))
    return lay(1.0, (0, coat, 0.22), (0.045, panel(68, 1, 0.9, 11, 0.24), 1), (0.05, L.unit(L.strike(0.3, L.loose_modes(300, 1900, 10, 0.03, 0.6), 1.6, 0.5)), 0.2))


def balcony_stick(k):
    return lay(1.2, (0, shoulder(), 1), (0.09, groan(0.3, 70, 26, 210), 0.3), (0.06, pane(0.5, 5, 0.22), 0.2))


def rain_burst(sec, points):
    x = L.scatter(sec, 700, [L.drop() for _ in range(48)], lambda: U(0.1, 1) ** 2, ch=1)[0]
    x += 0.5 * x.std() * L.band(L.noise(sec), 700, 6500, 1)
    return L.unit(x * L.ease(sec, *points))


def balcony_open(k):
    return lay(3.2, (0, shoulder(), 0.95), (0.07, groan(0.34, 34, 96, 210), 0.42), (0.4, panel(74, 1, 0.8, 4, 0.2), 0.7), (0.4, L.unit(L.scrape(0.6, 250, 3400, [(0, 0), (0.03, 1), (0.6, 0)], 500)), 0.22),
               (0.46, squeal(0.8, 210, 420, 640), 0.1), (0.41, pane(0.6, 7, 0.35), 0.22), (0.38, rain_burst(2.7, [(0, 0), (0.35, 1), (1.3, 0.7), (2.7, 0)]), 0.36),
               (0.4, L.unit(L.whoosh(2.4, 80, 900, [(0, 0), (0.4, 1), (2.4, 0)])), 0.2), (1.1, panel(105, 1, 0.5, 8), 0.2))


def balcony_close(k):
    return lay(2.0, (0, rain_burst(0.75, [(0, 0), (0.05, 1), (0.5, 0.6), (0.62, 0), (0.75, 0)]), 0.22), (0.05, squeal(0.45, 380, 240, 640), 0.09),
               (0.55, L.unit(L.scrape(0.12, 300, 3000, [(0, 0), (0.09, 1), (0.12, 0)], 700)), 0.25), (0.62, panel(66, 1, 1.1, 6, 0.28), 1), (0.64, pane(0.7, 7, 0.35), 0.28), (0.66, L.latch(1.2), 0.4))


def links(sec, rate, g=lambda t: 1.0, f=1500):
    """Chain. Every link is a small bent bar and no two are the same."""
    bank = [L.unit(L.strike(0.2, L.bar(U(f * 0.75, f * 1.5), 5, 0.1, 6500, 0.15), U(0.12, 0.4), 0.6)) for _ in range(14)]
    out = np.zeros(N(sec) + N(0.2))
    t = 0.0
    while t < sec:
        L.put(out, bank[L.rng.integers(0, 14)], t, g(t) * U(0.12, 1) ** 1.6)
        t += L.rng.exponential(1 / max(1, rate(t)))
    return out


def chain_rattle(k):
    out = np.zeros(N(2.4))
    for i, (at, g) in enumerate(((0.02, 1), (0.34, 0.8), (0.62, 0.95), (1.0, 0.45))):
        at += U(-0.03, 0.03) if i else 0
        L.put(out, L.unit(L.strike(0.8, L.bar(196, 7, 0.4, 1400, 0.4), 2.2, 0.4)), at, 0.42 * g)
        L.put(out, panel(84, 1, 0.7, 5), at + 0.004, 0.62 * g)
        L.put(out, links(0.42, lambda t: 95 * np.exp(-t * 6), lambda t: np.exp(-t * 4)), at + 0.008, 0.34 * g)
    L.put(out, links(1.0, lambda t: 24 * np.exp(-t * 2.4), lambda t: np.exp(-t * 3)), 1.15, 0.2)
    return out


def runner(sec, points, f=240):
    """A wooden drawer on wooden runners."""
    x = L.scrape(sec, 220, 2600, points, 380)
    body = L.modal(x * 0.05, L.plate(f, 0.5, 18, 0.05, 900, 0.3))
    return L.unit(L.unit(x) * 0.4 + L.unit(body))


def cutlery(sec, count, g=1.0):
    out = np.zeros(N(sec))
    for _ in range(count):
        L.put(out, L.unit(L.strike(0.35, L.bar(U(620, 1500), 6, 0.2, 5200, 0.25), U(0.15, 0.4), 0.4)), sec * 0.7 * L.rng.beta(1, 2.4), U(0.1, 1) ** 2 * g)
    return out


def drawer_open(k):
    return lay(1.05, (0, runner(0.55, [(0, 0), (0.05, 1), (0.4, 0.6), (0.55, 0)]), 0.55), (0.46, panel(150, 1, 0.4, 5, 0.12), 0.55), (0.05, cutlery(0.9, 22), 0.2))


def drawer_close(k):
    return lay(0.9, (0, runner(0.36, [(0, 0), (0.05, 0.7), (0.3, 1), (0.36, 0)]), 0.5), (0.33, panel(132, 1, 0.5, 4, 0.14), 0.95), (0.33, cutlery(0.55, 20), 0.26))


def cupboard_open(k):
    return lay(0.8, (0, L.unit(L.strike(0.2, L.loose_modes(700, 3000, 9, 0.016, 0.3), 0.6, 0.4)), 0.5), (0.006, panel(210, 1, 0.4, 4, 0.09), 0.6), (0.07, squeal(0.5, 260, 420, 800), 0.13), (0.06, groan(0.5, 70, 34, 420), 0.1))


def cupboard_close(k):
    return lay(0.6, (0, squeal(0.2, 340, 260, 800), 0.06), (0.17, panel(188, 1, 0.4, 3, 0.1), 1), (0.215, panel(205, 1, 0.3, 4, 0.08), 0.22), (0.178, L.unit(L.strike(0.25, L.plate(900, 0.8, 14, 0.12, 4000), 0.4, 0.3)), 0.12))


def bottles(sec, count):
    out = np.zeros(N(sec))
    for _ in range(count):
        f = U(1500, 3100)
        L.put(out, L.unit(L.strike(0.4, [(f * q, 0.16 / q**0.4, U(0.3, 1) / q) for q in (1, 1.52, 2.31, 3.4, 4.6)], U(0.2, 0.4), 0.2)), sec * 0.55 * L.rng.beta(1, 2), U(0.15, 1) ** 1.5)
    return out


def fridge_open(k):
    # The magnet lets go along the seal, then the bottles in the door.
    seal = L.unit(L.low(L.high(L.noise(0.16), 120), 1500) * L.ease(0.16, (0, 0), (0.035, 1), (0.06, 0.4), (0.16, 0)))
    return lay(1.3, (0, seal, 0.75), (0.01, L.unit(L.strike(0.4, L.plate(98, 0.5, 14, 0.1, 300), 6, 0.3)), 0.5), (0.08, bottles(0.8, 11), 0.26), (0.05, L.unit(L.whoosh(0.7, 100, 400, [(0, 0), (0.12, 1), (0.7, 0)])), 0.05))


def fridge_close(k):
    return lay(1.1, (0, L.unit(L.whoosh(0.2, 90, 800, [(0, 0), (0.17, 1), (0.2, 0)])), 0.15), (0.17, L.unit(L.strike(0.6, L.plate(84, 0.5, 18, 0.13, 260, 0.8), 9, 0.4)), 1), (0.185, bottles(0.7, 14), 0.32),
               (0.2, L.unit(L.low(L.noise(0.12), 900) * L.ease(0.12, (0, 1), (0.12, 0))), 0.2))


def fire_open(k):
    return lay(2.4, (0, L.latch(1.6), 0.7), (0.04, L.unit(L.strike(1.2, L.plate(96, 0.45, 40, 0.5, 700, 0.45), 4, 0.4)), 0.45), (0.1, squeal(1.3, 150, 260, 520), 0.09),
               (0.12, groan(1.5, 40, 22, 200, 0.9), 0.17), (0.1, L.unit(L.whoosh(1.6, 60, 260, [(0, 0), (0.4, 1), (1.6, 0)])), 0.08))


def fire_close(k):
    return lay(2.6, (0, L.unit(L.whoosh(0.7, 60, 500, [(0, 0), (0.62, 1), (0.7, 0)])), 0.12), (0.68, L.unit(L.strike(1.8, L.plate(58, 0.45, 50, 0.9, 420, 0.6), 6, 0.5)), 1), (0.7, L.latch(1.8), 0.6), (0.705, panel(50, 1, 1.2, 8, 0.4), 0.5))


def lock_key(k):
    """Brass key, old wafer lock. In, seated, half a turn, over."""
    pins = np.zeros(N(0.4))
    for i in range(6):
        L.put(pins, L.click(0.04, 2200, 8200, 8, 0.01), 0.035 * i + U(0, 0.008), U(0.4, 1))
    turn = L.unit(L.stick(0.3, lambda t: 70 + 420 * t, L.loose_modes(900, 4600, 10, 0.02, 0.2), 0.15, 0.25))
    bolt = L.unit(L.strike(0.5, L.plate(260, 0.5, 20, 0.12, 900, 0.4), 1.6, 0.5))
    return lay(1.9, (0, L.unit(L.scrape(0.24, 1800, 9000, [(0, 0), (0.03, 1), (0.2, 0.7), (0.24, 0)], 700)), 0.16), (0.02, pins, 0.42), (0.27, L.latch(0.7), 0.4),
               (0.72, turn, 0.26), (1.02, bolt, 0.95), (1.02, L.latch(1.25), 0.8), (1.09, panel(104, 1, 0.4, 5), 0.25), (1.3, L.click(0.05, 2000, 7000, 8, 0.02), 0.14))


D = lambda make, about, caption=None, takes=1, gain=-8, near=2.0: dict(make=make, takes=takes, gain=gain, near=near, group="door", about=about, caption=caption)
SHOTS = {
    "door_front_stuck": D(front_stuck, "Front door refuses: a shove, glass rattling, no give", "[The door jumps in its frame. It does not open.]", 2, -7),
    "door_front_open": D(front_open, "Front door sticks, is lifted, gives and swings", "[The front door sticks, then gives.]", 2, -6, 2.5),
    "door_front_close": D(front_close, "Front door falls shut, latch, loose panes", "[The front door shuts behind you.]", 1, -5, 2.5),
    "door_bar_push": D(bar_push, "Brass push bar pressed in, bolts withdraw", None, 2, -9),
    "door_bar_release": D(bar_release, "Push bar springs back out", None, 1, -11),
    "door_swing": D(swing, "Double swing door with felt edges, settling over five seconds", None, 2, -13),
    "door_card_dead": D(card_dead, "Card on the reader, nothing", "[The reader ticks. Nothing opens.]", 1, -14, 1.2),
    "door_card_accept": D(card_accept, "Card accepted, two small tones, strike plate buzzes open", "[Two tones. The lock lets go.]", 1, -11, 1.5),
    "door_office_open": D(office_open, "Office door, knob and dry hinge", None, 2, -11),
    "door_office_close": D(office_close, "Office door closes, pane trembles", None, 2, -10),
    "door_balcony_stick": D(balcony_stick, "Shoulder against the swollen balcony door, no give", "[The balcony door is stuck.]", 2, -7),
    "door_balcony_open": D(balcony_open, "Shoulder again, it gives, the rain comes in", "[The door sticks, then gives way. Rain gets loud.]", 1, -5, 2.5),
    "door_balcony_close": D(balcony_close, "Balcony door pulled to, rain cut off", None, 1, -7),
    "door_chain_rattle": D(chain_rattle, "Push bars shaken against a chain", "[Push bars rattle against a chain.]", 3, -7, 2.5),
    "door_fire_open": D(fire_open, "Steel stair or side-exit door opens", None, 1, -9),
    "door_fire_close": D(fire_close, "Steel door closes, long and low", "[A steel door closes.]", 1, -6, 3.0),
    "lock_key": D(lock_key, "Brass key in the front lock, half a turn, over", "[The key turns.]", 1, -13, 1.2),
    "drawer_open": D(drawer_open, "Wooden drawer with things in it", None, 2, -13, 1.2),
    "drawer_close": D(drawer_close, "The same drawer pushed in", None, 2, -12, 1.2),
    "cupboard_open": D(cupboard_open, "Kitchen cupboard, magnet catch, small hinge", None, 2, -14, 1.2),
    "cupboard_close": D(cupboard_close, "Kitchen cupboard closes", None, 2, -13, 1.2),
    "fridge_open": D(fridge_open, "Fridge seal lets go, bottles in the door", None, 1, -13, 1.2),
    "fridge_close": D(fridge_close, "Fridge shuts, bottles settle", None, 1, -12, 1.2),
}
