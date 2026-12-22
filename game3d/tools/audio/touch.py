"""What the things in the Marlow say when somebody touches them. Built by foley.py: python3 tools/audio/foley.py 'touch_*'"""
import numpy as np
import lab as L
from lab import N, T, U, lay


def bell(k):
    """A desk bell: a palm on the plunger, a small brass dome, and a counter under it."""
    f = 2180 * U(0.995, 1.005); dome = [(f, 2.3, 1), (f * 1.0035, 2.0, 0.6), (f * 2.41, 1.1, 0.45), (f * 2.418, 0.9, 0.3), (f * 4.12, 0.5, 0.22), (f * 5.9, 0.25, 0.12)]
    return lay(2.8, (0, L.click(0.05, 700, 3800, 8, 0.01), 0.35), (0.021, L.unit(L.strike(2.7, dome, 0.16, 0.2)), 1), (0.024, L.unit(L.strike(0.25, L.plate(210, 0.5, 14, 0.05, 600), 2.4, 0.3)), 0.12), (0.19, L.click(0.04, 900, 4200, 6, 0.007), 0.14))


def tap(k):
    """An old brass tap: it squeals round, spits, and goes back to dripping."""
    x = lay(2.9, (0.02, L.unit(L.stick(0.34, lambda t: 210 + 260 * t, L.bar(610, 5, 0.08, 3000), 0.2, 0.3, lambda t: np.sin(np.pi * t / 0.34), 0.4)), 0.5), (0.34, L.unit(L.band(L.noise(0.55), 700, 6500, 1) * L.ease(0.55, (0, 0), (0.03, 1), (0.2, 0.25), (0.28, 0.8), (0.55, 0))), 0.55), (0.95, L.unit(L.stick(0.2, lambda t: 420 - 500 * t, L.bar(610, 5, 0.08, 3000), 0.2, 0.3, None, 0.4)), 0.35))
    for at in (1.42, 1.98, 2.62): L.put(x, L.unit(L.bubble(U(900, 1300), 0.012, 0.2)), at, 0.5); L.put(x, L.unit(L.strike(0.3, L.plate(330, 0.7, 18, 0.12, 900), 0.8, 0.3)), at, 0.16)
    return x


def button(k):
    """An arcade button with a good spring: down, and up."""
    return lay(0.4, (0, L.click(0.05, 900, 4600, 9, 0.009), 0.8), (0.003, L.unit(L.strike(0.2, L.plate(310, 0.6, 14, 0.03, 900), 1.1, 0.3)), 0.6), (U(0.13, 0.17), L.click(0.05, 1300, 6200, 8, 0.007), 0.45))


def tins(k):
    """A film can shifted on its shelf: a thin lid, and a reel inside that moves after it."""
    lid = L.plate(270, 0.95, 34, 0.32, 1300, 0.3)
    return lay(1.4, (0, L.unit(L.scrape(0.3, 700, 5200, [(0, 0), (0.05, 1), (0.22, 0.6), (0.3, 0)], 1100)), 0.5), (0.27, L.unit(L.strike(1.0, lid, 0.9, 0.4)), 0.8), (0.34, L.unit(L.strike(0.7, L.plate(150, 0.9, 20, 0.12, 700), 2.2, 0.4)), 0.4), (0.45, L.unit(L.strike(0.6, lid, 0.7, 0.4)), 0.25))


def sheet(k):
    """The edge of a heavy cotton sheet lifted, and let go."""
    return lay(1.5, (0, L.unit(L.cloth(0.7, [(0, 0), (0.12, 0.8), (0.4, 0.5), (0.7, 0)], 1.2)), 0.7), (0.72, L.unit(L.cloth(0.6, [(0, 0), (0.06, 1), (0.25, 0.3), (0.6, 0)], 0.6)), 0.9), (0.74, L.unit(L.low(L.noise(0.3), 220) * np.exp(-T(0.3) * 16)), 0.25))


def shirt(k):
    """A cotton shirt picked up off the back of a chair."""
    return lay(1.0, (0, L.unit(L.cloth(0.9, [(0, 0), (0.1, 0.7), (0.3, 0.3), (0.5, 1), (0.9, 0)], 1.35)), 1), (U(0.1, 0.4), L.click(0.03, 2400, 7000, 5, 0.004), 0.07))


def handset(k):
    """A Bakelite handset off its cradle. The hook clicks up. Nothing on the line. Then it goes back."""
    up = L.unit(L.strike(0.25, L.plate(480, 0.5, 18, 0.03, 1800, 0.3), 0.6, 0.4)); down = L.unit(L.strike(0.35, L.plate(330, 0.5, 22, 0.05, 1300, 0.4), 1.0, 0.4))
    return lay(2.6, (0, up, 0.6), (0.05, L.click(0.05, 1200, 5200, 8, 0.01), 0.5), (0.3, L.unit(L.band(L.noise(1.5), 300, 2600, 1) * L.ease(1.5, (0, 0), (0.08, 1), (1.4, 1), (1.5, 0))), 0.018), (1.95, down, 0.9), (1.98, L.click(0.05, 1200, 5200, 8, 0.01), 0.5), (2.0, L.unit(L.strike(0.55, [(1720, 0.4, 1), (2240, 0.35, 0.7)], 0.3, 0.1)), 0.05))


def wireless(k):
    """The knob of a battery radio: a click, and two stations and a half going by under the hiss."""
    s = 2.6; t = T(s); e = L.ease(s, (0, 0), (0.08, 1), (2.3, 1), (2.42, 0), (s, 0)); hiss = L.band(L.noise(s), 350, 4200, 1); sweep = 700 + 1500 * np.abs(np.sin(2.1 * t + U(0, 2)))
    whistle = np.sin(L.TAU * np.cumsum(sweep) / L.SR) * np.clip(L.low(L.noise(s), 3) * 60, 0, 1); far = L.band(L.noise(s), 500, 1700, 2) * np.clip(L.low(L.noise(s), 5) * 70, 0, 1.3)
    x = (L.unit(hiss) * 0.5 + 0.10 * whistle + L.unit(far) * 0.6) * e
    return np.tanh(lay(s + 0.2, (0, L.click(0.04, 1200, 5200, 7, 0.008), 0.6), (0.02, x, 0.6), (2.42, L.click(0.04, 1100, 4800, 7, 0.008), 0.6)) * 1.3)


def metal(k):
    """A palm on a big warm casting, and the gate door behind it."""
    return lay(0.9, (0, L.unit(L.low(L.strike(0.6, L.plate(118, 0.6, 20, 0.16, 500), 5, 0.3), 900)), 0.8), (0.0, L.unit(L.cloth(0.25, [(0, 0), (0.03, 1), (0.25, 0)], 1.2)), 0.12), (0.4, L.unit(L.strike(0.4, L.bar(690, 5, 0.12, 2600), 0.5, 0.4)), 0.3), (0.41, L.click(0.05, 1500, 6000, 7, 0.008), 0.25))


def splice(k):
    """The splicer: the arm lifts on its spring, and comes down."""
    return lay(0.9, (0, L.unit(L.stick(0.16, lambda t: 260 + 700 * t, L.bar(840, 4, 0.05, 3000), 0.15, 0.25, None, 0.3)), 0.25), (0.42, L.unit(L.strike(0.4, L.bar(520, 6, 0.10, 2400), 0.6, 0.5)), 0.9), (0.423, L.unit(L.strike(0.25, L.plate(260, 0.6, 14, 0.05, 900), 1.3, 0.4)), 0.7))


def film(k):
    """Strips of film on their pegs, stirred with a finger."""
    x = np.zeros(N(1.3))
    for _ in range(46): L.put(x, L.unit(L.strike(0.05, L.loose_modes(1700, 8200, 7, 0.006), U(0.1, 0.25), 0.7)), 0.03 + 1.0 * L.rng.beta(1.5, 2.6), U(0.08, 1) ** 1.7)
    return lay(1.3, (0, x, 0.6), (0, L.unit(L.scrape(0.9, 2200, 9000, [(0, 0), (0.1, 1), (0.4, 0.4), (0.9, 0)], 500)), 0.3))


def mug(k):
    """A mug turned on wood by its handle."""
    clay = [(1240, 0.16, 1), (1980, 0.12, 0.7), (3150, 0.08, 0.5), (4700, 0.05, 0.3)]
    return lay(0.8, (0, L.unit(L.scrape(0.35, 500, 3600, [(0, 0), (0.08, 1), (0.3, 0.6), (0.35, 0)], 800)), 0.3), (0.36, L.unit(L.strike(0.4, clay, 0.5, 0.3)), 0.7), (0.362, L.unit(L.strike(0.3, L.plate(190, 0.6, 12, 0.05, 500), 2.2, 0.3)), 0.4))


def faders(k):
    """A thumb along a row of faders."""
    x = np.zeros(N(0.9))
    for i in range(7): L.put(x, L.click(0.04, 1200, 5600, 7, 0.006), 0.04 + i * 0.095 + U(-0.01, 0.01), U(0.4, 0.9)); L.put(x, L.unit(L.scrape(0.05, 1200, 6000, [(0, 0), (0.02, 1), (0.05, 0)], 700)), 0.02 + i * 0.095, 0.2)
    return x


def pane(k):
    """Two knuckles on glass."""
    g = L.plate(260, 0.7, 26, 0.10, 1500, 0.35); return lay(0.7, (0, L.unit(L.strike(0.3, g, 1.6, 0.3)), 0.9), (U(0.15, 0.19), L.unit(L.strike(0.4, g, 1.7, 0.3)), 0.7))


def frame(k):
    """A picture straightened on its nail."""
    return lay(0.8, (0, L.unit(L.scrape(0.28, 600, 4200, [(0, 0), (0.06, 1), (0.28, 0)], 700)), 0.5), (0.3, L.unit(L.strike(0.35, L.plate(340, 0.7, 16, 0.04, 1200), 1.1, 0.4)), 0.6))


def hollow(k):
    """Something small dropped down three floors of stairs, by the sound of it: a tick on the rail, and the well answering."""
    x = np.pad(L.unit(L.strike(0.5, L.bar(410, 6, 0.4, 2200), 0.8, 0.3)), (0, N(2.6))); ir = L.S.room("cinema").mean(0)[:N(2.6)]
    return 0.8 * L.unit(x) + 0.35 * L.unit(np.convolve(x[:N(0.5)], ir)[:len(x)] if len(x) < 9000 else np.fft.irfft(np.fft.rfft(x, 2 * len(x)) * np.fft.rfft(ir, 2 * len(x)))[:len(x)])


def chalk(k):
    """A thumb down a painted door frame, over chalk."""
    return L.unit(L.scrape(0.7, 1400, 7800, [(0, 0), (0.08, 0.9), (0.3, 0.5), (0.5, 0.8), (0.7, 0)], 1300, 0.2))


def shots(F):
    return {
        "touch_bell": F(bell, "The bell on the box office counter", 2, -12, near=2.0, caption="[Ding.]"), "touch_tap": F(tap, "The tap in the mop sink", 1, -14, near=1.6),
        "touch_button": F(button, "A big button, pressed", 3, -15), "touch_tins": F(tins, "A film can shifted on a shelf", 3, -14), "touch_sheet": F(sheet, "The sheet over projector two", 2, -15), "touch_shirt": F(shirt, "Her shirt", 2, -17),
        "touch_handset": F(handset, "The house telephone, lifted and put back", 1, -13), "touch_wireless": F(wireless, "The radio, between stations", 2, -15), "touch_metal": F(metal, "A palm on the projector", 3, -15), "touch_splice": F(splice, "The splicer", 2, -15),
        "touch_film": F(film, "Trims on their pegs", 3, -17), "touch_mug": F(mug, "A mug turned on the bench", 2, -17), "touch_faders": F(faders, "Faders under a thumb", 2, -18), "touch_glass": F(pane, "Knuckles on a pane", 3, -16), "touch_frame": F(frame, "A picture straightened", 2, -18),
        "touch_well": F(hollow, "A fingernail on the rail, and the stairwell answering", 1, -15, near=2.0), "touch_chalk": F(chalk, "A thumb over chalk marks", 3, -20),
    }
