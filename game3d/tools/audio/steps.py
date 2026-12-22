"""Footsteps. A heel, the roll of the foot, a toe, and whatever the floor has to say about it."""
import numpy as np

import lab as L
from lab import N, U, T

FLOORS = "asphalt pavement terrazzo carpet boards metal tile".split()


def floor(kind):
    """(modes of the floor, heel contact ms, thud level, tap level, grit band, grit level)"""
    if kind == "asphalt":
        return L.plate(88, 0.8, 9, 0.055, 200, 0.9), 2.6, 0.55, 0.42, (900, 7000), 0.6
    if kind == "pavement":
        return L.plate(118, 0.7, 14, 0.06, 320, 0.7), 2.0, 0.5, 0.6, (1300, 7600), 0.4
    if kind == "terrazzo":
        return L.plate(165, 0.6, 26, 0.09, 700, 0.5), 1.1, 0.4, 0.95, (2200, 9000), 0.14
    if kind == "carpet":
        return L.plate(66, 0.7, 8, 0.075, 130, 1.1), 7, 0.85, 0.12, (500, 3200), 0.34
    if kind == "boards":
        return L.plate(82, 0.34, 30, 0.2, 260, 0.55), 2.0, 0.75, 0.8, (900, 5200), 0.17
    if kind == "metal":
        return L.plate(128, 0.27, 46, 0.62, 900, 0.32), 1.1, 0.75, 0.6, (1800, 8000), 0.13
    return L.plate(210, 0.9, 24, 0.055, 900, 0.45), 0.9, 0.35, 1.0, (2400, 9000), 0.1


def rubber(sec, f0, f1):
    """A wet sole catching on a polished floor."""
    a, b = f0, f1
    body = [(f0 * k, 0.018, 1 / k**0.8) for k in (1, 2, 3, 4, 5)] + L.loose_modes(1500, 5200, 6, 0.008)
    x = L.stick(sec, lambda t: a + (b - a) * (t / sec) ** 0.7 + 40 * np.sin(90 * t), body, 0.02, 0.2, lambda t: np.sin(np.pi * min(1, t / sec)) ** 1.5, 0.12)
    return L.unit(x)


def step(kind, wet, k):
    modes, width, thud, clack, grit, gravel = floor(kind)
    sec = 0.95 if kind == "metal" else 0.6
    gap = U(0.085, 0.125)
    heel, toe = U(0.9, 1.1), U(0.42, 0.68)
    out = np.zeros(N(sec))
    for at, g, w in ((0.004, heel, width), (0.004 + gap, toe, width * 1.5)):
        hit = L.modal(L.tap(sec, w, 0.35, 1.6), modes)
        L.put(out, L.unit(hit), at, thud * g)
        if clack:
            sole = L.strike(0.07, L.loose_modes(*dict(boards=(420, 2600), carpet=(300, 1100), asphalt=(480, 3800)).get(kind, (650, 5200)), 18, 0.012, 0.35), w * 0.32, 0.5)
            L.put(out, L.unit(sole), at, clack * g * U(0.75, 1.15))
        # The sole gives before the floor does.
        L.put(out, L.unit(L.low(L.noise(0.09), 340, 2) * np.exp(-T(0.09) * 62)), at, 0.3 * g * thud)
    # The roll between them.
    roll = L.scrape(gap + 0.12, *grit, [(0, 0.5), (0.012, 1), (gap * 0.6, 0.35), (gap + 0.015, 0.75), (gap + 0.12, 0)], 1500, 0.15)
    L.put(out, L.unit(roll), 0.002, gravel)
    if kind in ("asphalt", "pavement"):
        # Standing water: a flat slap, then the crown of drops coming back down.
        slap = L.band(L.noise(0.16), 700, 7800, 1) * L.ease(0.16, (0, 0), (0.007, 1), (0.03, 0.4), (0.16, 0))
        L.put(out, L.unit(slap), 0.006, 0.5 if kind == "asphalt" else 0.36)
        L.put(out, L.unit(slap[::-1] * np.linspace(0, 1, len(slap)) ** 2), gap + 0.0, 0.1)
        for _ in range(int(U(16, 30))):
            at = 0.02 + 0.3 * L.rng.beta(1.3, 3.2)
            L.put(out, L.drop(U(0.7, 1.2)), at, U(0.03, 0.2) * (1.3 - at * 2))
        for _ in range(int(U(3, 7))):
            L.put(out, L.bubble(U(700, 2400), U(0.002, 0.006), 0.12), U(0.03, 0.2), U(0.02, 0.09))
    if kind == "carpet":
        L.put(out, L.unit(L.cloth(0.26, [(0, 0), (0.02, 1), (0.09, 0.35), (gap + 0.03, 0.7), (0.26, 0)], 0.8)), 0, 0.15)
        if k == 3:   # a board under the carpet
            L.put(out, L.unit(L.stick(0.2, lambda t: 26 + 60 * t, L.plate(170, 0.3, 14, 0.05, 700), 0.25, 0.6)), 0.09, 0.08)
    if kind == "boards" and k in (1, 4):
        rate = U(24, 48)
        L.put(out, L.unit(L.stick(0.3, lambda t: rate * (1 + 1.4 * t), L.plate(230, 0.3, 20, 0.05, 900, 0.3), 0.2, 0.5, lambda t: np.sin(np.pi * t / 0.3))), 0.1, 0.2)
    if kind == "metal":
        # The tread rings, the handrail answers and a loose bolt ticks.
        L.put(out, L.unit(L.strike(0.8, L.bar(U(300, 330), 6, 0.7, 2600, 0.5), 2.2, 0.2)), 0.012, 0.2)
        for _ in range(3):
            L.put(out, L.click(0.05, 2600, 8000, 6, 0.012), U(0.01, 0.1), U(0.02, 0.09))
    if wet:
        size = 1.25 if kind in ("asphalt", "carpet") else 1.0
        L.put(out, L.unit(L.squelch(0.3, [(0, 0), (0.02, 0.8), (0.07, 0.35), (gap + 0.03, 1), (0.3, 0)], size)), 0.004, 0.3 if kind != "carpet" else 0.24)
        # The sole peeling off again.
        L.put(out, L.unit(L.squelch(0.13, [(0, 0), (0.08, 1), (0.13, 0)], 0.8, 40)), gap + U(0.17, 0.21), 0.14)
        if kind in ("terrazzo", "tile") and k in (1, 4, 5):
            f = U(820, 1250)
            L.put(out, rubber(U(0.05, 0.1), f, f * U(1.1, 1.35)), gap + U(0.05, 0.09), 0.17)
    return out


NAMES = dict(asphalt="Wet asphalt", pavement="Wet pavement", terrazzo="Lobby terrazzo", carpet="Carpet", boards="Wooden boards", metal="Metal stair", tile="Kitchen tile")
GAINS = dict(asphalt=-10, pavement=-10, terrazzo=-12, carpet=-17, boards=-12, metal=-12, tile=-14)

SHOTS = {
    f"step_{f}{'_wet' if w else ''}": dict(make=lambda k, f=f, w=w: step(f, w, k), takes=6, gain=GAINS[f], near=1.5, group="step", about=NAMES[f] + (", shoe full of rain" if w else ""), level=-20)
    for f in FLOORS for w in (False, True)
}
