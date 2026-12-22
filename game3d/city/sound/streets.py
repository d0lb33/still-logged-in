"""The city: six districts in the rain, things you can walk up to, and things you can knock over."""
import numpy as np

import motor as M
import saloon as C
import lab as L
import beds as B
from lab import N, T, U, SR, TAU, hump, bp, lp, hp, norm, shape

mono, bank, soft, wide = B.mono, B.bank, B.soft, B.wide


# Rain, by what it falls on
def on_water(sec, rate=2200):
    """Rain on open harbour: every drop is a bubble too small to hear alone."""
    b = L.scatter(sec, rate, bank(lambda: L.bubble(np.exp(U(np.log(1400), np.log(9500))), U(0.0012, 0.004), U(0.02, 0.2)), 96), lambda: U(0.08, 1) ** 2.8, wide)
    wash = L.ring_noise(sec, lambda f: hump(3600, 0.9)(f) + 0.25 * hump(900, 0.8)(f)) * L.drift(sec, 0.8, 0.8, 1.05)
    return norm(b) + 0.9 * norm(wash)


def on_leaves(sec, rate=900):
    """Soft pats, no edges, and the slow big ones that the tree lets go of."""
    def pat():
        n = 0.03
        return L.unit(L.band(L.noise(n), U(300, 700), U(1500, 4200), 1) * np.exp(-T(n) * U(160, 420)))

    def heavy():
        x = L.strike(0.06, [(U(240, 620), 0.018, 1), (U(700, 1400), 0.01, 0.5)], U(0.8, 1.8), 0.8)
        return L.unit(x) + 0.3 * L.unit(L.band(L.noise(0.06), 900, 4200, 1) * np.exp(-T(0.06) * 160))

    small = L.scatter(sec, rate, bank(pat, 96), lambda: U(0.1, 1) ** 2.6, wide, L.drift(sec, 0.5, 0.45, 1))
    big = L.scatter(sec, 7, bank(heavy, 48), lambda: U(0.2, 1) ** 1.8, wide, L.drift(sec, 0.6, 0.0, 1))
    wash = L.ring_noise(sec, lambda f: hump(1500, 1.1)(f)) * L.drift(sec, 0.5, 0.7, 1.05)
    return norm(small) + 0.45 * norm(big) + 0.8 * norm(wash)


def on_tin(sec, rate=380, f=(210, 265, 330)):
    """Corrugated iron over a yard. Long sheets, bolted at the ends."""
    sheets = [L.plate(q, 0.35, 30, 0.07, 1600, 0.12, 0.03) for q in f]

    def hit():
        x = L.strike(0.13, sheets[L.rng.integers(0, len(sheets))], U(0.2, 0.8), 0.4)
        return L.unit(x)

    x = L.scatter(sec, rate, bank(hit, 96), lambda: U(0.06, 1) ** 2.5, wide, L.drift(sec, 0.6, 0.4, 1))
    run = L.ring_noise(sec, lambda f: hump(1300, 0.9)(f)) * L.drift(sec, 2, 0.6, 1.1)
    return norm(x) + 0.4 * norm(run)


# Far off
def city_wash(sec):
    """Tyres on wet roads, several streets away, never one car."""
    x = L.ring_noise(sec, lambda f: hump(330, 1.0)(f) + 0.12 * hump(1500, 0.6)(f))
    return x * L.drift(sec, 0.25, 0.45, 1.0)


def car_by(sec=9.0, bright=1.0):
    """One car, a street away."""
    x = np.stack([L.noise(sec), L.noise(sec)])
    u = np.abs(T(sec) / sec - 0.45) * 2
    e = np.exp(-(u / 0.33) ** 2) + 0.25 * np.exp(-(u / 0.65) ** 2)
    e = np.clip(e - e[[0, -1]].max(), 0, None)
    pan = np.clip((T(sec) / sec - 0.45) * 2.6, -1, 1)
    y = L.band(x, 240, 1900 * bright, 1) + 0.5 * L.band(x, 60, 200, 1)
    return y * e * np.stack([np.sqrt(0.5 - 0.42 * pan), np.sqrt(0.5 + 0.42 * pan)])


def train(sec=30.0):
    """A goods train on the far side of the works. Four axles a gap, the joints a little uneven, and a horn nobody hears."""
    x = np.zeros((2, N(sec)))
    t = T(sec)
    e = np.interp(t, [0, 7, 12, 20, sec], [0, 0.55, 1, 0.6, 0]) ** 1.5
    roll = L.band(np.stack([L.noise(sec), L.noise(sec)]), 55, 420, 1)
    x += L.unit(roll) * 0.8 * (0.8 + 0.2 * np.sin(TAU * 0.83 * t))
    clack = np.zeros(N(sec))
    at = 0.3
    while at < sec - 0.6:
        for late in (0, 0.115, 0.46, 0.575):
            j = at + late + U(-0.006, 0.006)
            if j < sec - 0.3:
                L.put(clack, L.unit(L.strike(0.25, [(U(150, 175), 0.05, 1), (U(320, 380), 0.04, 0.7), (U(640, 780), 0.03, 0.4)], 1.6, 0.5)), j, U(0.55, 1))
        at += 1.18 + U(-0.012, 0.012)
    x += clack * 0.75
    sing = L.ring_noise(sec, lambda f: hump(1240, 0.05)(f) + 0.6 * hump(1710, 0.04)(f))
    x += 0.10 * L.unit(sing) * L.drift(sec, 0.6, -0.4, 1).clip(0)
    return L.low(x, 1300, 1) * e


def wires(sec, tones=(173, 236, 291, 402, 547, 718)):
    """Wind in guy wires. Each has its own note and none of them agree."""
    out = np.zeros((2, N(sec)))
    gust = L.drift(sec, 0.22, 0.1, 1)
    for i, f in enumerate(tones):
        a = L.drift(sec, 0.28, -0.35, 1.0).clip(0) ** 1.6 * gust
        x = L.ring_noise(sec, hump(f * U(0.98, 1.02), 0.022)) + 0.35 * L.ring_noise(sec, hump(f * 2.01, 0.02))
        pan = (i / (len(tones) - 1) - 0.5) * 1.5
        out += B.two(norm(x) * a * (260 / f) ** 0.5, pan)
    return norm(out)


def buoy():
    f = [(418, 3.4, 1), (421.5, 3.0, 0.5), (836, 2.4, 0.5), (1003, 1.9, 0.6), (1250, 1.3, 0.4), (1672, 0.8, 0.25)]
    return L.unit(L.strike(4.5, f, 0.9, 0.2))


def rope(f=850):
    return L.unit(L.strike(0.7, L.bar(U(0.985, 1.015) * f, 7, 0.32, 3600, 0.35), 0.35, 0.4))


def slap():
    return L.unit(L.shape(L.noise(0.5) * L.ease(0.5, (0, 0), (0.035, 1), (0.5, 0)), bp(150, 1600, 1)))


def extractor(sec, w=23.5, dirt=1.0):
    """A kitchen fan in a greasy duct: blade pass, a belt, air."""
    t = T(sec)
    w = round(w * sec) / sec
    air = L.ring_noise(sec, lambda f: bp(120, 1500, 1)(f) / (f / 300) ** 0.6 * (1 + 1.2 * hump(410, 0.25)(f))) * (1 + 0.13 * dirt * np.sin(TAU * w * t)) * L.drift(sec, 1.2, 0.9, 1.03)
    tones = sum(g * np.sin(TAU * w * q * t + 1.7 * q) for q, g in ((1, 0.35), (6, 1.0), (12, 0.4), (18, 0.2))) * L.drift(sec, 0.8, 0.75, 1)
    belt = shape(L.ring_noise(sec, hump(2100, 0.3), 2) * np.maximum(0, np.sin(TAU * round(w / 2.6 * sec) / sec * t)) ** 8, bp(1100, 5000))
    return norm(air) + 0.3 * B.two(norm(tones)) + 0.06 * dirt * norm(belt)


def downpipe(sec, size=1.0, full=1.0):
    """Cast iron, full of water, with a cracked shoe at the bottom."""
    glug = L.scatter(sec, 70, bank(lambda: L.bubble(np.exp(U(np.log(230), np.log(1700))) / size, U(0.008, 0.026), U(0.05, 0.4)), 90), lambda: U(0.1, 1) ** 1.7, lambda: U(-0.25, 0.25), L.drift(sec, 2.5, 0.35, 1.0))
    column = lambda f: 1 + 2.2 * sum(hump(q / size, 0.07)(f) for q in (190, 385, 575, 960))
    rush = shape(L.ring_noise(sec, lambda f: bp(230 / size, 2600 / size, 1)(f)), column) * L.drift(sec, 7, 0.6, 1.1)
    spill = L.ring_noise(sec, bp(1500, 6500, 1)) * L.drift(sec, 12, 0.4, 1.1)
    return norm(glug) + 0.7 * full * norm(rush) + 0.25 * norm(spill)


# The districts
def harbour_front():
    """The quay. Rain on open water, boats, a bell out past the mole."""
    r = B.Room(76)
    s = r.sec
    r.bed(on_water(s), -20)
    r.bed(B.on_ground(s, 900, 1.0, 0.35), -23)
    r.bed(B.sea(s), -19)
    r.bed(B.wind(s, 240, 5, 0.25), -27)
    heave = L.drift(s, 0.4, 0, 1)
    r.bed(L.scatter(s, 1.5, bank(slap, 20), lambda: U(0.3, 1), lambda: U(-0.8, 0.2), heave), -26, 0, 0.15, "pool")
    r.bed(L.scatter(s, 8, bank(lambda: L.bubble(U(240, 850), U(0.015, 0.05), U(0.1, 0.4)), 30), soft, lambda: U(-0.6, 0.1), heave), -33)
    r.bed(B.on_canvas(s, 130, 1.2), -33, -0.5)          # a boat cover
    for at, lv in ((3.2, -31), (8.1, -35), (15.6, -30), (17.0, -36), (27.9, -32), (39.4, -30), (41.1, -36), (52.7, -33), (61.0, -31), (69.8, -35)):
        r.one(buoy(), at, lv, 0.55, 1.0, "valley", 0.35)
    for f, p, lv, first in ((850, -0.45, -31, 0.7), (690, 0.3, -36, 2.9), (1060, 0.75, -39, 5.3)):   # three masts
        at = first
        while at < s - 1:
            r.one(rope(f), at, lv + U(-7, 2), p, 0.12, "pool")
            at += U(0.36, 0.55) if U(0, 1) < 0.55 else U(1.4, 5.0)
    for at in (12.5, 34.0, 57.3):   # a mooring line taking the strain
        r.one(L.low(L.unit(L.stick(1.1, lambda t: 26 + 20 * np.sin(np.pi * t / 1.1), L.loose_modes(150, 900, 12, 0.06, 0.5), 0.12, 0.6, lambda t: np.sin(np.pi * t / 1.1) ** 1.2)), 1500), at, U(-37, -33), -0.35, 0.2, "pool")
    return r.render()


def oldtown():
    """Brick, slate and iron pipes. Everything runs downhill past your feet."""
    r = B.Room(68)
    s = r.sec
    r.bed(B.on_ground(s, 1300, 0.95, 0.3), -20, 0, 0.12, "pool")
    r.bed(downpipe(s, 1.0), -23, -0.65, 0.12, "pool")
    r.bed(downpipe(s, 1.35, 0.8), -29, 0.7, 0.2, "pool")
    r.bed(B.gutter(s, 60, 1.2), -27, 0.25)
    r.bed(B.hum(s, 119.8, 16, 0.75, 0.4), -34, 0.45, 0.1, "kitchen")   # a sign over a door
    r.bed(city_wash(s), -30)
    r.bed(B.wind(s, 290, 4, 0.2), -35)
    for at, lv in ((14.0, -30), (47.5, -33)):
        r.m.add(L.unit(car_by()) * L.db(lv + 12), at, 1)
    for _ in range(38):   # a sill that drips on a bin lid
        r.one(L.lay(0.5, (0, L.unit(L.strike(0.45, L.plate(330, 0.8, 16, 0.22, 1300, 0.4, 0.004), 0.5, 0.4)), 0.7), (0.003, L.drop(), 0.4)), U(0, s), U(-40, -32), -0.3, 0.2, "pool")
    return r.render()


def market():
    """Bell Street with the shutters down: awnings, fans, tubes, somebody's freezer."""
    r = B.Room(66)
    s = r.sec
    r.bed(B.on_canvas(s, 380, 1.25), -21, -0.25, 0.08, "pool")
    r.bed(B.on_tarp(s, 420), -24, 0.4, 0.08, "pool")
    r.bed(B.on_ground(s, 1100, 0.95, 0.35), -22)
    r.bed(extractor(s, 23.5), -25, 0.65, 0.12, "pool")
    r.bed(extractor(s, 17.8, 0.5), -33, -0.7, 0.2, "pool")
    r.bed(B.hum(s, 119.75, 18, 0.65, 0.45), -31, -0.15, 0.1, "kitchen")
    r.bed(B.hum(s, 120, 14, 0.6, 0.5), -36, 0.35)
    r.bed(B.fridge(s), -34, -0.5)
    r.bed(city_wash(s), -31)
    for at, p in ((11.0, -0.4), (29.5, 0.3), (50.2, -0.1)):   # an awning empties itself
        r.one(L.unit(L.squelch(1.0, [(0, 0), (0.05, 1), (0.3, 0.5), (1.0, 0)], 1.6, 140)), at, -26, p, 0.15, "pool")
    for at in (20.3, 43.8, 44.6):   # a shutter shifting in its rails
        r.one(L.unit(L.strike(0.8, L.plate(96, 0.4, 24, 0.14, 420, 0.4), 1.8, 0.5)), at, U(-37, -34), 0.2, 0.3, "pool")
    return r.render()


def industrial():
    """Sheds, a substation, a fence, and a goods train a mile off."""
    r = B.Room(80)
    s = r.sec
    r.bed(on_tin(s), -23, -0.3, 0.12, "pool")
    r.bed(B.on_ground(s, 1000, 0.9, 0.5), -22)
    r.bed(B.hum(s, 120, 10, 1.0, 0.18), -25, 0.55, 0.05, "pool")
    r.bed(B.hum(s, 60, 5, 0.9, 0.0), -31, 0.55)
    r.bed(B.wind(s, 190, 5, 0.22, 0.12), -26, 0, 0.2, "pool")
    r.bed(downpipe(s, 1.7), -31, -0.8, 0.25, "pool")
    r.m.add(L.unit(train(34)) * L.db(-10), 22.0, 1, 0.15, 0.5, "valley", 0.8)
    r.bed(L.scatter(s, 5, bank(lambda: L.unit(L.strike(0.12, L.loose_modes(1300, 5200, 8, 0.03, 0.2), 0.25, 0.4)), 30), soft, lambda: U(0.2, 0.9), (L.drift(s, 0.3, -0.5, 1)).clip(0)), -40)   # chain link
    for at, lv, p in ((6.4, -31, -0.6), (15.8, -35, 0.7), (63.0, -30, -0.4), (71.5, -36, 0.2)):   # loose sheet
        r.one(L.unit(L.strike(1.6, L.plate(U(58, 82), 0.35, 26, 0.45, 380, 0.45), 3.0, 0.5)), at, lv, p, 0.6, "valley")
    return r.render()


def gardens():
    """Trees between you and all of it. The bandstand has a hole in its gutter."""
    r = B.Room(72)
    s = r.sec
    r.bed(on_leaves(s), -20)
    r.bed(shape(B.on_ground(s, 700, 0.7, 0.6), lp(4200, 1)), -25)
    gust = L.drift(s, 0.25, 0.1, 1)
    r.bed(L.ring_noise(s, lambda f: hump(520, 1.0)(f) + 0.4 * hump(2600, 0.8)(f)) * gust**1.6, -23)   # wind in the crowns
    r.bed(city_wash(s), -28)
    at = 0.8
    while at < s - 0.5:
        r.one(L.lay(0.4, (0, L.bubble(U(620, 780), 0.022, 0.3), 1), (0.0, L.drop(0.7), 0.35), (0.05, L.bubble(U(900, 1200), 0.012, 0.2), 0.35)), at, U(-34, -29), 0.55, 0.2, "pool")
        at += L.rng.choice([0.62, 0.7, 0.95, 1.9]) * U(0.95, 1.05)
    r.bed(B.gutter(s, 30, 1.3), -34, -0.6)
    for at, p in ((9.5, -0.5), (31.0, 0.6), (49.6, 0.1), (64.4, -0.7)):   # a branch gives up its water
        n = 1.4
        x = np.zeros(N(n))
        for _ in range(60):
            L.put(x, L.unit(L.drop(0.6)), U(0, 1) ** 1.5 * (n - 0.1), U(0.1, 1) ** 1.6)
        r.one(L.low(x, 3800), at, -27, p, 0.1, "pool")
    return r.render()


def hill():
    """Above it all. Thin rain, long grass, wire, and the whole city as one low sound."""
    r = B.Room(84)
    s = r.sec
    r.bed(wires(s), -24)
    r.bed(B.wind(s, 230, 6, 0.24, 0.2), -21)
    r.bed(L.ring_noise(s, hump(88, 0.8)) * L.drift(s, 0.3, 0.05, 1) ** 1.5, -23)
    r.bed(shape(on_leaves(s, 700), hp(700, 1)), -24)       # grass
    r.bed(city_wash(s), -25)
    r.bed(B.hum(s, 60, 9, 0.7, 0.12), -38, -0.4)            # the hut under the mast
    for _ in range(9):   # a shackle against the mast
        r.one(L.unit(L.strike(1.2, L.bar(U(505, 520), 7, 0.6, 2600, 0.3), 0.5, 0.3)), U(0, s), U(-41, -34), U(-0.5, -0.2), 0.4, "valley")
    for at, lv in ((26.0, -36), (58.0, -39)):
        r.one(C.disc(0.5, 420, 0.4), at, lv, 0.6, 1.0, "valley", 0.0)   # somebody down there leans on a horn
    return r.render()


# Things with a place
def pipe_loop(k):
    return mono(downpipe(9, 1.0))


def gutter_loop(k):
    """A kerb gutter running into a drain that is nearly full."""
    s = 9
    fall = shape(L.ring_noise(s, bp(260, 2400, 1), 1)[0], lambda f: 1 + 2.5 * hump(330, 0.12)(f) + 1.5 * hump(710, 0.1)(f)) * L.drift(s, 6, 0.6, 1.1)
    return norm(mono(B.gutter(s, 120, 0.9))) + 0.45 * norm(fall)


GENSET = dict(cylinders=1, runners=(0.3,), strength=(1.0,), late=(0.0,), front=0.5, boxes=((0.18, 3.0), (0.12, 2.2)), leak=0.3, tail=0.15, tick=0.4, intake=0.7, block=1.3, valves=1.4, fan=2.0, blades=12, ratio=1.0)


def generator(k):
    """One cylinder on a trolley, governed, hunting a little, all its bolts loose."""
    turn = M.Turn(1800, 105, 0.012)
    x = M.engine(turn, 0.6, GENSET)
    s = turn.n / SR
    frame = shape(L.ring_noise(s, hump(760, 0.5), 1)[0][: turn.n] * np.maximum(0, np.sin(turn.spin(2))) ** 5, bp(350, 3000))
    whine = np.sin(turn.spin(24)) + 0.4 * np.sin(turn.spin(48) + 1)
    return norm(x) + 0.35 * norm(frame) + 0.05 * whine


def transmitter(k):
    """The hut on the hill: big iron, forced air, and a contactor that ticks when it warms."""
    s = 11
    iron = mono(B.hum(s, 60, 20, 0.55, 0.25))
    air = L.ring_noise(s, lambda f: bp(150, 2600, 1)(f) / (f / 400) ** 0.5, 1)[0] * L.drift(s, 1.5, 0.9, 1.03)
    m = L.S.Mix(s, True)
    for at in (2.7, 7.9):
        m.add(L.unit(L.strike(0.2, L.loose_modes(500, 3800, 12, 0.02, 0.4), 0.5, 0.4)), at)
    carrier = np.sin(TAU * round(2875 * s) / s * T(s)) * L.drift(s, 0.4, 0.2, 1)
    return norm(iron) + 0.7 * norm(air) + 0.14 * mono(m.render()) * 4 + 0.03 * carrier


def lighthouse(k):
    """The lamp room: a small motor, a worm gear, two tonnes of glass on rollers. One turn of the lens."""
    s = 10
    t = T(s)
    motor = sum(g * np.sin(TAU * 25 * q * t + q) for q, g in ((1, 0.5), (2, 1), (4, 0.4), (7, 0.25)))
    mesh = np.sin(TAU * 350 * t + 1.2 * np.sin(TAU * 25 * t)) * (1 + 0.4 * np.sin(TAU * 2.5 * t)) + 0.4 * np.sin(TAU * 700 * t)
    rumble = L.ring_noise(s, lambda f: hump(95, 0.6)(f) + 0.3 * hump(480, 0.6)(f), 1)[0] * (0.8 + 0.25 * np.sin(TAU * 0.8 * t))
    m = L.S.Mix(s, True)
    for i in range(8):   # the rollers go over the joint in the track
        m.add(L.unit(L.strike(0.4, [(U(205, 215), 0.12, 1), (520, 0.08, 0.6), (1130, 0.05, 0.4)], 1.5, 0.3)) * U(0.6, 1), 0.4 + i * 1.25)
    wet = shape(mono(B.on_glass(s, 90)), lp(3500, 1))
    return 0.30 * norm(motor) + 0.16 * norm(mesh) + 0.8 * norm(rumble) + 1.3 * mono(m.render()) + 0.22 * norm(wet)


def crockery():
    return L.unit(L.strike(0.35, L.plate(U(1500, 2700), 0.95, 12, U(0.05, 0.14), 4000, 0.3), 0.2, 0.3))


def diner(k):
    """A warm room on the other side of plate glass. Nobody says a word you could swear to."""
    s = 16
    talk = C.voices(s, 13)
    m = L.S.Mix(s, True)
    for _ in range(46):
        m.add(crockery() * U(0.1, 1) ** 1.6, U(0.3, s - 1), 1, 0, 0.4, "kitchen")
    for at in (4.4, 11.9):   # a chair
        m.add(L.unit(L.stick(0.35, lambda t: 120 + 60 * t, L.loose_modes(260, 1300, 9, 0.03, 0.5), 0.1, 0.5, lambda t: np.sin(np.pi * t / 0.35))) * 0.35, at, 1, 0, 0.4, "kitchen")
    grill = L.ring_noise(s, bp(900, 5000, 1), 1)[0] * L.drift(s, 4, 0.5, 1.1)
    fan = L.ring_noise(s, lambda f: hump(240, 0.7)(f), 1)[0]
    room = norm(talk) + 0.5 * norm(mono(m.render())) + 0.16 * norm(grill) + 0.35 * norm(fan)
    return shape(room, lambda f: lp(1000, 1)(f) * (1 + 0.6 * hump(420, 0.5)(f)) + 0.10 * hump(2700, 0.7)(f))


def bar_door(k):
    """Bass through a shut door: a kick, one note leaned on, a crowd. The door hums along."""
    s = 16
    beat = s / 30          # 112 a minute
    m = np.zeros(N(s))
    ring = np.zeros(N(s))
    for i in range(30):
        def wrapped(x, at, g):
            j = (N(at) + np.arange(len(x))) % len(m)
            np.add.at(m, j, x * g)
        t = T(0.42)
        kick = np.sin(TAU * np.cumsum(48 + 62 * np.exp(-t * 34)) / SR) * np.exp(-t * 11) * (1 - np.exp(-t * 700))
        wrapped(kick, i * beat, U(0.92, 1))
        n = T(beat * 0.46)
        note = np.tanh(1.8 * (np.sin(TAU * 55 * n) + 0.4 * np.sin(TAU * 110 * n))) * L.ease(beat * 0.46, (0, 0), (0.012, 1), (beat * 0.36, 0.8), (beat * 0.46, 0))
        wrapped(note, (i + 0.5) * beat, 0.55 * U(0.85, 1))
        if i % 4 != 3:
            wrapped(note[: N(beat * 0.2)] * np.linspace(1, 0, N(beat * 0.2)), (i + 0.25) * beat, 0.35)
    rattle_ = shape(L.ring_noise(s, hump(320, 0.35), 1)[0] * np.maximum(0, M.through(np.abs(m), lambda f: 1 / (1 + 1j * f / 25)).clip(0)) ** 1.5, bp(180, 900))
    talk = shape(C.voices(s, 9, 1, 0.4), lp(420, 1))
    # The top of the bass is what a small speaker can say of it.
    return shape(norm(np.tanh(1.6 * norm(m))), lambda f: lp(330, 1.5)(f) * (0.6 + 1.5 * hump(240, 0.6)(f))) + 0.22 * norm(rattle_) + 0.30 * norm(talk)


FERRY = dict(cylinders=6, runners=(0.9, 0.8, 0.7, 0.7, 0.8, 0.9), strength=(1, 0.96, 1.03, 0.92, 1.0, 0.95), late=(0, 0.002, -0.002, 0.003, -0.001, 0.002),
             front=6.0, boxes=((1.6, 3.5), (0.9, 2.6)), leak=0.03, tail=1.9, tick=0.1, intake=0.3, block=1.1, valves=0.8, fan=1.0, knock=0.8, blades=5, ratio=1.0)


def ferry(k):
    """A slow diesel through a steel hull, cooling water spat over the side."""
    turn = M.Turn(380, 34, 0.006)
    x = M.engine(turn, 0.3, FERRY, rough=0.7)
    s = turn.n / SR
    hull = shape(L.ring_noise(s, lambda f: hump(72, 0.25)(f) + 0.6 * hump(148, 0.2)(f), 1)[0][: turn.n], lp(400)) * (0.8 + 0.3 * np.sin(turn.spin(3)))
    spit = mono(L.scatter(s, 70, bank(lambda: L.bubble(U(350, 1900), U(0.005, 0.02), U(0.1, 0.4)), 60), soft, density=L.drift(s, 1.4, 0, 1), ch=1))[: turn.n]
    wash = L.ring_noise(s, bp(300, 2600, 1), 1)[0][: turn.n] * L.drift(s, 1.2, 0.4, 1)[: turn.n]
    return norm(x) + 0.7 * norm(hull) + 0.25 * norm(spit) + 0.22 * norm(wash)


# Things that go flying
def tumble(sec, piece, hits, gap, die=0.72, close=0.8, first=0.0):
    """Dropped, or hit: it lands, and lands again."""
    x = np.zeros(N(sec))
    at, g = first, 1.0
    for _ in range(hits):
        if at > sec - 0.1:
            break
        L.put(x, piece(), at, g * U(0.75, 1))
        at += gap * U(0.75, 1.25)
        gap *= close
        g *= die
    return x


def outside(make, wet=0.2, tail=0.5, sub=0.7, mid=0.4):
    return lambda k: C.open_air(C.heard(make(k), sub, mid), wet, tail)


def cone(k):
    """Soft plastic, hollow, rolling round its own point."""
    piece = lambda: L.unit(L.strike(0.2, [(U(170, 215), 0.045, 1), (U(330, 420), 0.035, 0.8), (U(640, 800), 0.02, 0.5), (U(1300, 1700), 0.01, 0.25)], 1.8, 0.7))
    x = tumble(1.3, piece, 7, 0.21, 0.70, 0.84)
    L.put(x, L.unit(L.scrape(0.7, 350, 2600, [(0, 0), (0.1, 1), (0.7, 0)], 500)), 0.12, 0.16)
    return x


def bin_(k):
    """A steel litter bin, over and along, and the lid after it."""
    f = (118, 134)[k % 2]
    shell = L.plate(f, 0.8, 34, 0.30, 700, 0.35, 0.02)
    piece = lambda: L.unit(L.modal(L.tap(0.9, U(0.6, 1.3), 0.6), [(q, t * U(0.7, 1), a * U(0.3, 1)) for q, t, a in shell]))
    lid = lambda: L.unit(L.strike(0.6, L.plate(390, 0.95, 16, 0.32, 2500, 0.2), 0.4, 0.4))
    x = tumble(2.3, piece, 6, 0.33, 0.66, 0.80)
    at, gap, g = 0.42, 0.24, 0.42
    while gap > 0.018 and at < 1.9:      # the lid spins down
        L.put(x, lid(), at, g)
        at += gap * U(0.95, 1.05)
        gap *= 0.86
        g *= 0.93
    for _ in range(12):
        L.put(x, L.unit(L.strike(0.1, L.loose_modes(500, 3200, 7, 0.02, 0.4), 0.5, 0.6)), U(0.08, 1.4), 0.16 * U(0.2, 1))
    return x


def crate(k):
    """A fish box: slats, nails, one of them splitting."""
    slat = lambda: L.unit(L.strike(0.25, [(q * U(0.94, 1.06), t, a) for q, t, a in ((190, 0.05, 1), (410, 0.04, 0.9), (770, 0.03, 0.7), (1280, 0.018, 0.5), (2100, 0.01, 0.3))], 0.9, 0.5))
    x = tumble(1.2, lambda: L.lay(0.3, (0, slat(), 1), (U(0.004, 0.02), slat(), 0.6)), 5, 0.23, 0.68, 0.78)
    for _ in range(8 + 5 * k):
        L.put(x, L.click(0.05, 700, 5200, 9, 0.008, 0.3, 0.9), U(0, 0.12), 0.5 * U(0.2, 1))
    L.put(x, slat(), 0.62 + 0.1 * k, 0.22)
    return x


def sign(k):
    """An A-board: two leaves of ply and steel slapping shut, then flat on the pavement."""
    leaf = lambda f: L.unit(L.strike(0.4, L.plate(f, 0.6, 28, 0.10, 520, 0.5), 1.4, 0.5))
    chain = lambda: L.unit(L.strike(0.12, L.bar(U(1900, 2600), 3, 0.05, 6000), 0.2, 0.4))
    x = L.lay(1.15, (0, leaf(165), 0.7), (0.06 + 0.02 * k, leaf(190), 0.55), (0.30, leaf(132), 1), (0.302, L.unit(L.low(L.noise(0.15), 900) * np.exp(-T(0.15) * 45)), 0.5), (0.41, leaf(150), 0.3), (0.49, leaf(150), 0.12))
    L.put(x, L.unit(L.scrape(0.35, 700, 4200, [(0, 0), (0.05, 1), (0.35, 0)], 700)), 0.33, 0.14)
    for i in range(6):
        L.put(x, chain(), 0.05 + 0.09 * i + U(0, 0.04), 0.12)
    return x


def bag(k):
    """A full rubbish bag, wet, with bottles in it."""
    s = 0.95
    thud = L.unit(L.strike(0.35, [(U(75, 95), 0.05, 1), (U(150, 200), 0.04, 0.7), (330, 0.03, 0.3)], 6, 0.7))
    skin = L.cloth(0.6, [(0, 0), (0.012, 1), (0.2, 0.4), (0.6, 0)], 2.0)
    x = L.lay(s, (0, thud, 1), (0, L.unit(skin), 0.55), (0.24, thud, 0.35), (0.24, L.unit(L.cloth(0.4, [(0, 0), (0.02, 1), (0.4, 0)], 2.0)), 0.3))
    for _ in range(5 + 4 * k):
        L.put(x, L.unit(L.strike(0.2, [(U(900, 2600), 0.05, 1), (U(3000, 5200), 0.03, 0.5)], 0.25, 0.3)), U(0.01, 0.4), 0.22 * U(0.2, 1))
    L.put(x, L.unit(L.squelch(0.4, [(0, 0), (0.03, 1), (0.4, 0)], 1.4, 50)), 0.02, 0.25)
    return x


BED = lambda make, lufs, about, caption: dict(make=make, lufs=lufs, about=about, caption=caption, group="bed", kbps=128)
E = lambda make, about, caption=None, gain=-12, near=2.0, **kw: dict(make=make, about=about, caption=caption, gain=gain, near=near, group="emitter", loop=True, **kw)
K = lambda make, about, gain=-8: dict(make=make, about=about, caption=None, gain=gain, near=2.0, group="knock", takes=2)

SOUNDS = {
    "bed_harbour_front": BED(harbour_front, -24, "Rain on open water, halyards, slaps under the quay, a buoy bell", "[Rain on the harbour. A bell, far out.]"),
    "bed_oldtown": BED(oldtown, -25, "Rain between brick walls, iron downpipes, one neon sign, cars a street away", "[Rain. Water runs in the pipes.]"),
    "bed_market": BED(market, -24.5, "Rain on awnings and tarps, extractor fans, neon, a freezer", "[Rain on awnings. A kitchen fan.]"),
    "bed_industrial": BED(industrial, -25, "Rain on corrugated iron, a substation, wind, a goods train far away", "[Rain on tin. A transformer hums.]"),
    "bed_gardens": BED(gardens, -27, "Rain in leaves, a dripping bandstand, wind in the crowns, the city far off", "[Rain in the trees.]"),
    "bed_hill": BED(hill, -26, "Wind in wires and long grass, thin rain, the whole city below", "[Wind sings in the wires.]"),
    "loop_downpipe": E(pipe_loop, "A cast-iron downpipe letting go", "[Water pours from a pipe.]", -5),
    "loop_gutter": E(gutter_loop, "A gutter running into a full drain", None, -7),
    "loop_generator": E(generator, "A trolley generator", "[A generator runs.]", -3, 3.0),
    "loop_transmitter": E(transmitter, "The transmitter hut", "[The transmitter hums.]", -6, 3.0),
    "loop_lighthouse": E(lighthouse, "The lighthouse lamp turning on its rollers. One turn is 10 s", "[A motor turns the great lamp.]", -5, 3.0),
    "loop_diner": E(diner, "A diner through its window: murmur and plates, no words", "[Talk and plates behind glass.]", -4, 2.5),
    "loop_bar_door": E(bar_door, "Bass and a crowd behind a shut door", "[Music thuds behind a door.]", -4, 2.5),
    "loop_ferry": E(ferry, "The ferry's engine at the pier", "[The ferry’s engine turns over.]", -5, 8.0),
    "knock_cone": K(outside(cone), "A traffic cone goes over", -4),
    "knock_bin": K(outside(bin_), "A steel bin goes over, lid and all", -4),
    "knock_crate": K(outside(crate), "A fish box breaks", -5),
    "knock_sign": K(outside(sign), "An A-board falls flat", -4),
    "knock_bag": K(outside(bag), "A rubbish bag, with bottles in it", -6),
}

# The stage needs a place for each bed. Nothing in the open has a cause of its own yet.
ZONES = {
    "harbour_front": dict(bed="bed_harbour_front", reverb="mediumRoom", wet=-20, blend=0.03, causes=[]),
    "oldtown": dict(bed="bed_oldtown", reverb="mediumRoom", wet=-8, blend=0.10, causes=[]),
    "market": dict(bed="bed_market", reverb="mediumRoom", wet=-10, blend=0.09, causes=[]),
    "industrial": dict(bed="bed_industrial", reverb="mediumHall", wet=-14, blend=0.08, causes=[]),
    "gardens": dict(bed="bed_gardens", reverb="mediumRoom", wet=-26, blend=0.02, causes=[]),
    "hill": dict(bed="bed_hill", reverb="mediumRoom", wet=-30, blend=0.01, causes=[]),
}
