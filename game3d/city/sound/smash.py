"""What a car sounds like while it folds, and what it knocks down: small pieces, so that the crash itself decides how many there are, how loud and in what order."""
import motor as M
import lab as L
from lab import N, SR, T, U
from saloon import body_hit, crumple, heard, litter, open_air, rattle, shards, sheet
from streets import mono

np = L.np


def crunch(k):
    """One bite: a panel gives way at a crease. Dry, with hardly any ring; the next one follows before it is over."""
    s = (0.34, 0.30, 0.42, 0.36, 0.50, 0.40)[k % 6]
    x = L.lay(s, (0, crumple(s, 5 + k % 3 * 2, 1.25), 1), (0, body_hit(0.25, U(70, 105), 3), 0.45), (0.01, rattle(s - 0.02, 14), 0.10))
    return open_air(heard(np.tanh(1.8 * L.unit(x)), 0.6, 0.9), 0.14, 0.35)


def buckle(k):
    """A whole panel that folds: a boom like a tin roof being stood on, then it pops through."""
    s = 0.95
    f = U(62, 92)
    skin = L.plate(f, U(0.55, 0.8), 40, 0.20, 380, 0.55)
    pop = lambda g: L.unit(L.strike(0.6, [(q * g, t, a) for q, t, a in skin], U(1.4, 2.8), 0.6))
    at = U(0.07, 0.14)
    groan = L.unit(L.stick(0.5, lambda t: 150 * np.exp(-t * 2.4) + 38, L.loose_modes(210, 1700, 20, 0.035, 0.6), 0.45, 0.3, lambda t: float(np.sin(np.pi * min(1, t / 0.42)) ** 0.7) if t < 0.42 else 0.0, 0.6))
    x = L.lay(s, (0, pop(1), 0.8), (at, pop(1.13), 1), (at + U(0.1, 0.2), pop(0.93), 0.45), (0.02, groan, 0.5), (0, crumple(0.6, 6, 0.7), 0.5))
    return open_air(heard(x, 0.6, 0.8), 0.2, 0.5)


def tear(k):
    """Sheet steel parting: a fast zip of spot welds, one after the other, and the edge left singing."""
    s = 0.72
    x = np.zeros(N(s))
    at, gap = 0.004, U(0.020, 0.028)
    while at < 0.42:
        L.put(x, L.unit(L.strike(0.14, L.loose_modes(700, 7000, 12, U(0.010, 0.03), 0.3), 0.22, 0.6)), at, U(0.35, 1) * (1 - at) ** 1.5)
        at += gap * U(0.6, 1.5)
        gap *= 0.97
    rip = L.unit(L.scrape(0.5, 900, 6800, [(0, 0), (0.03, 1), (0.36, 0.6), (0.5, 0)], 1400))
    return open_air(L.lay(s, (0, L.unit(x), 1), (0, rip, 0.55), (0.30, sheet(), 0.25)), 0.16, 0.4, 5000)


def lamp(k):
    """A headlamp: thick glass, the reflector behind it, bits down the bumper."""
    s = 0.95
    pop = L.unit(L.strike(0.12, L.loose_modes(1500, 7600, 18, 0.018, 0.25), 0.25, 0.7))
    bowl = L.unit(L.strike(0.3, L.plate(U(760, 940), 0.9, 12, 0.05, 2600, 0.4), 0.4, 0.4))
    big = np.zeros(N(s))                                   # pieces large enough to be heard one by one
    for _ in range(11):
        L.put(big, L.unit(L.strike(0.2, L.loose_modes(1900, 8500, 5, U(0.02, 0.06), 0.1), 0.15, 0.2)), 0.05 + 0.7 * U(0, 1) ** 1.5, U(0.1, 1) ** 1.5)
    return open_air(L.lay(s, (0, pop, 1), (0.002, bowl, 0.5), (0.004, shards(0.45, 70, 0, 2.2), 0.45), (0.12, shards(0.8, 110, 0, 1.5), 0.25), (0, L.unit(big), 0.45)), 0.16, 0.4, 6500)


def screen(k):
    """Laminated glass: a dull crack that runs, ticking, and does not fall."""
    s = 0.85
    x = L.lay(s, (0, L.unit(L.strike(0.25, L.loose_modes(480, 4200, 24, 0.022, 0.5), 0.45, 0.8)), 1), (0, body_hit(0.3, U(120, 150), 2), 0.5))
    for _ in range(34):
        at = 0.01 + 0.75 * U(0, 1) ** 2.4
        L.put(x, L.click(0.04, 1600, 9000, 6, 0.006, 0.15, 0.7), at, 0.5 * U(0.1, 1) ** 1.6 * (1 - at / s))
    return open_air(x, 0.10, 0.25, 4200)


def debris(k):
    """Trim, glass and flakes of paint coming down again over ten metres of wet road."""
    s = 1.7
    x = np.zeros(N(s))
    for _ in range(9 + 3 * k):                              # a strip or a bracket: lands, lands again
        at, g = 0.02 + 0.9 * U(0, 1) ** 1.4, U(0.2, 1) ** 1.4
        bank = L.loose_modes(U(380, 900), U(3000, 6500), 9, U(0.012, 0.05), 0.35)
        for _ in range(3):
            if at < s - 0.16:
                L.put(x, L.unit(L.strike(0.15, bank, U(0.2, 0.7), 0.4)), at, g)
            at += U(0.05, 0.14); g *= 0.5
    return open_air(L.lay(s, (0, L.unit(x), 1), (0, shards(1.6, 190, 0.0, 1.5), 0.5), (0.05, litter(1.3, [(0, 0), (0.08, 1), (0.5, 0.5), (1.3, 0)], 1500, 8000), 0.16)), 0.2, 0.5, 5000)


def settle(k):
    """Afterwards: hot metal ticks, a panel eases a millimetre and says so."""
    s = 1.5
    x = np.zeros(N(s))
    at = U(0.0, 0.1)
    while at < s - 0.12:
        L.put(x, L.unit(L.strike(0.10, L.loose_modes(1300, 5200, 5, 0.012, 0.3), 0.15, 0.2)), at, U(0.2, 1) ** 1.5)
        at += U(0.12, 0.5)
    ease = L.unit(L.stick(0.7, lambda t: 34 + 22 * t, L.loose_modes(240, 1500, 14, 0.05, 0.5), 0.4, 0.4, lambda t: float(np.sin(np.pi * min(1, t / 0.6))) if t < 0.6 else 0.0, 0.5))
    return open_air(L.lay(s, (0, L.unit(x), 0.7), (U(0.2, 0.5), ease, 0.8)), 0.15, 0.4)


def hiss(k):
    """A split radiator: steam through a slot, water on something hot."""
    s = 4
    jet = L.ring_noise(s, L.bp(1700, 9500, 1), 1)[0] * L.drift(s, 7, 0.7, 1.05)
    body = L.ring_noise(s, L.bp(380, 1500, 1), 1)[0] * L.drift(s, 3, 0.4, 1)
    drops = mono(L.scatter(s, 26, [L.unit(L.high(L.noise(0.05), 3000) * np.exp(-T(0.05) * 70)) for _ in range(12)], lambda: U(0.1, 1) ** 2, ch=1))[: N(s)]
    n = lambda x: x / np.sqrt((x**2).mean())
    return n(jet) + 0.4 * n(body) + 0.35 * n(drops)


def tube(f, life, n=7):
    """How a long steel tube rings when it is struck: the bending of a free bar, far too low at the bottom to hear, so what is heard starts higher."""
    out = []
    for i in range(1, n + 14):
        q = f * ((2 * i + 1) / 3) ** 2
        if 60 < q < 6500:
            for w in (1, U(1.004, 1.012)):
                out.append((q * U(0.995, 1.005), life * (220 / (q + 220)) ** 0.45, 1 / (1 + (q / 900) ** 0.8)))
    return out


def post_hit(k):
    """The bumper finds a street lamp: a dead blow, then eight metres of steel tube swinging, and the lantern rattling at the top."""
    s = 3.2
    ring = L.unit(L.strike(s, tube((7.2, 8.6, 6.3)[k % 3], 3.4), 0.55, 0.3))
    x = L.lay(s, (0, body_hit(0.5, U(46, 56), 4), 0.7), (0, crumple(0.4, 6, 0.8), 0.45), (0.001, ring, 1.15), (0.05, rattle(1.0, 40, 700, 4200), 0.16))
    t = T(s)[: len(x)]
    return open_air(heard(x, 0.6, 0.7) * (1 + 0.22 * np.sin(2 * np.pi * U(4.5, 6.5) * t) * np.exp(-t * 1.2)), 0.22, 0.6)


def post_fall(k):
    """It comes down: the tube along the road, once whole and once more with the head."""
    s = 2.3
    ring = lambda g: L.unit(L.strike(1.6, tube(9.5 * g, 1.7), 0.35, 0.3))
    again = U(0.13, 0.2)
    x = L.lay(s, (0, ring(1), 1), (0, body_hit(0.4, U(75, 95), 3), 0.45), (0.002, L.unit(L.strike(0.3, L.loose_modes(500, 5200, 20, 0.03, 0.35), 0.4, 0.6)), 0.55), (again, ring(1.12), 0.55), (again + U(0.1, 0.16), ring(0.94), 0.26))
    L.put(x, L.unit(L.scrape(0.8, 700, 4500, [(0, 0), (0.06, 1), (0.8, 0)], 800)), again, 0.13)
    return open_air(heard(x, 0.5, 0.6), 0.24, 0.7)


def iron(k):
    """An old cast lamp: no ring to speak of. It snaps like a plate, and the pieces are heavy."""
    s = 1.7
    snap = L.unit(L.strike(0.4, L.loose_modes(320, 3600, 26, 0.035, 0.45), 0.35, 0.8))
    lump = lambda g: L.unit(L.strike(0.5, [(q * g * U(0.97, 1.03), t, a) for q, t, a in ((196, 0.10, 1), (437, 0.09, 0.9), (811, 0.07, 0.7), (1310, 0.05, 0.5), (2150, 0.03, 0.3))], 0.8, 0.5))
    x = L.lay(s, (0, snap, 1), (0, body_hit(0.5, U(48, 58), 4), 0.7), (0.05, lump(1), 0.5), (U(0.28, 0.4), lump(1.2), 0.5), (U(0.6, 0.8), lump(1.5), 0.25), (0.05, rattle(1.3, 50, 600, 3600), 0.18))
    return open_air(heard(x, 0.6, 0.7), 0.22, 0.6)


def jet(k):
    """A broken main: a column of water four metres high, and all of it landing."""
    s = 5
    n = lambda x: x / np.sqrt((x**2).mean())
    up = L.ring_noise(s, L.bp(160, 1400, 1), 1)[0] * L.drift(s, 5, 0.75, 1.1)
    down = L.ring_noise(s, L.bp(900, 7500, 1), 1)[0] * L.drift(s, 8, 0.6, 1.1)
    drops = mono(L.scatter(s, 160, [L.unit(L.drop(U(0.6, 1.2))) for _ in range(40)], lambda: U(0.1, 1) ** 1.6, ch=1))[: N(s)]
    return n(up) + 0.8 * n(down) + 0.4 * n(drops)


def leaves(k):
    """Something heavy goes through a wet bush: twigs whip back, leaves slap, drops come down."""
    s = (0.85, 0.7, 1.0, 0.78)[k % 4]
    rise = U(0.10, 0.2)
    body = L.unit(L.scrape(s, 1100, 7600, [(0, 0), (rise, 1), (s * 0.55, 0.45), (s, 0)], 1900))
    low_ = L.unit(L.scrape(s, 260, 1500, [(0, 0), (rise, 1), (s * 0.45, 0.35), (s, 0)], 700))
    twigs = np.zeros(N(s))
    for _ in range(16):
        at = s * 0.75 * U(0, 1) ** 1.3
        L.put(twigs, L.click(0.05, 900, 5200, 5, 0.007, 0.2, 0.7), at, U(0.15, 1) ** 1.8)
    wet = litter(s, [(0, 0), (rise, 0.6), (s * 0.7, 0.5), (s, 0)], 2600, 9000)
    return open_air(L.lay(s, (0, body, 1), (0, low_, 0.6), (0, L.unit(twigs), 0.35), (0.05, L.unit(wet), 0.18)), 0.08, 0.25, 5200)


C = lambda make, about, caption=None, takes=1, gain=-6, near=3.0, group="car", **kw: dict(make=make, about=about, caption=caption, takes=takes, gain=gain, near=near, group=group, **kw)
SOUNDS = {
    "car_crunch": C(crunch, "One bite of a crash", None, 6, gain=-2, level=-13, near=8.0),
    "car_buckle": C(buckle, "A panel folds and pops through", "[Metal groans.]", 3, gain=-3, level=-13, near=8.0),
    "car_tear": C(tear, "Welds let go one after the other", None, 2, gain=-6, level=-13, near=6.0),
    "car_lamp": C(lamp, "A lamp breaks", "[A lamp breaks.]", 3, gain=-5, level=-13, near=5.0),
    "car_screen": C(screen, "The windscreen cracks and holds", "[The windscreen cracks.]", 2, gain=-6, level=-13, near=4.0),
    "car_debris": C(debris, "Bits come down on the road", None, 3, gain=-7, level=-13, near=5.0),
    "car_settle": C(settle, "Bent metal, cooling", None, 3, gain=-17, near=2.0),
    "car_hiss": C(hiss, "Steam from a split radiator", "[Steam hisses.]", gain=-11, near=2.5, loop=True),
    "post_hit": C(post_hit, "A street lamp is struck", "[A lamp post rings.]", 3, gain=-2, level=-13, near=9.0, group="knock"),
    "post_fall": C(post_fall, "A steel post comes down on the road", "[A post crashes down.]", 3, gain=-2, level=-13, near=9.0, group="knock"),
    "post_iron": C(iron, "Cast iron snaps and falls", "[Iron breaks.]", 2, gain=-2, level=-13, near=9.0, group="knock"),
    "leaves_brush": C(leaves, "Through a wet bush", None, 4, gain=-9, near=2.5, group="knock"),
    "loop_jet": C(jet, "A broken water main", "[Water roars out of the ground.]", gain=-2, near=6.0, group="knock", loop=True),
}
